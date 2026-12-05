"""Performance experiments. Every number in the paper comes from a CSV written here.

    python -m orbit.bench                 full run, raw results into results/raw/
    python -m orbit.bench --quick         a few repetitions of everything (smoke test)
    python -m orbit.bench --only handshake_network latency

Method, common to all experiments:
  * The server runs as a separate process; the gateway is this process. They
    talk over the emulated link set up by netem.py.
  * Session set-up and data transfer are measured by different experiments, so
    a one-off handshake cost is never mixed into a per-message figure.
  * Within each repetition the configurations are visited in a shuffled order,
    so slow drift (CPU frequency, background load) affects all of them equally.
  * One unrecorded warm-up per configuration precedes the measurements.
  * Nothing is averaged or filtered here: one row per observation.
"""
import argparse
import csv
import json
import platform
import random
import resource
import ssl
import statistics
import subprocess
import sys
import threading
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from orbit import attacks, netem, primitives
from orbit.channel import handshake_in_memory
from orbit.configs import CONFIGS, EXTRA_CONFIGS, CryptoConfig
from orbit.gateway import ConnectionLost, ConnectionRejected, Gateway
from orbit.instrument import Instrument, encode
from orbit.netem import PROFILES, NetworkProfile
from orbit.pki import build_pki

HOST = "127.0.0.1"
REPO_ROOT = Path(__file__).resolve().parent.parent
PAYLOAD_SIZES = (256, 4096, 65536)


class ServerProcess:
    """An acquisition server in its own Python process, on a free port."""

    def __init__(self, cfg: CryptoConfig, pki_root: Path) -> None:
        self._command = [sys.executable, "-m", "orbit.server", cfg.name, str(Path(pki_root).resolve())]
        self.port = 0

    def __enter__(self) -> "ServerProcess":
        self._process = subprocess.Popen(self._command, cwd=REPO_ROOT, stdout=subprocess.PIPE, text=True)
        line = self._process.stdout.readline()
        if not line.startswith("LISTENING"):
            raise RuntimeError(f"server did not start: {line!r}")
        self.port = int(line.split()[1])
        return self

    def __exit__(self, *exc) -> None:
        self._process.terminate()
        self._process.wait(timeout=10)
        self._process.stdout.close()


@contextmanager
def _servers(configs: dict[str, CryptoConfig], pki_root: Path):
    with ExitStack() as stack:
        yield {name: stack.enter_context(ServerProcess(cfg, pki_root)).port for name, cfg in configs.items()}


class Workload:
    """Pre-encoded measurements for one device. Sequence numbers are never reused,
    so the server's replay guard accepts every message of every repetition."""

    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        self._next_sequence = 1

    def payloads(self, size: int, count: int) -> list[bytes]:
        inst = Instrument(self.device_id, seed=size, payload_bytes=size, first_sequence=self._next_sequence)
        self._next_sequence += count
        return [encode(inst.next()) for _ in range(count)]


def _order(configs: dict[str, CryptoConfig], rep: int, seed: int) -> list[str]:
    names = list(configs)
    random.Random(f"{seed}:{rep}").shuffle(names)
    return names


def _warm_up(configs: dict[str, CryptoConfig], pki_root: Path, ports: dict[str, int]) -> None:
    for name, cfg in configs.items():
        with Gateway(cfg, pki_root, HOST, ports[name]):
            pass


# ---- experiments ---------------------------------------------------------
def measure_handshake_compute(configs: dict[str, CryptoConfig], pki_root: Path, reps: int, seed: int = 0) -> list[dict]:
    """Handshake bytes and CPU time per side, in memory: the cost of the cryptography alone."""
    for cfg in configs.values():
        handshake_in_memory(cfg, pki_root)
    rows = []
    for rep in range(reps):
        for name in _order(configs, rep, seed):
            trace = handshake_in_memory(configs[name], pki_root)
            rows.append({"config": name, "rep": rep,
                         "client_to_server_bytes": trace.client_to_server_bytes,
                         "server_to_client_bytes": trace.server_to_client_bytes,
                         "client_cpu_ms": trace.client_cpu_ms, "server_cpu_ms": trace.server_cpu_ms,
                         "flights": "/".join(f"{who[0]}{n}" for who, n in trace.flights)})
    return rows


def measure_handshake_network(configs: dict[str, CryptoConfig], pki_root: Path, profile: NetworkProfile,
                              reps: int, seed: int = 0) -> list[dict]:
    """Time to establish a session over the emulated link. A new TCP connection and a full handshake every time."""
    rows = []
    with netem.network(profile), _servers(configs, pki_root) as ports:
        _warm_up(configs, pki_root, ports)
        for rep in range(reps):
            for name in _order(configs, rep, seed):
                row = {"config": name, "profile": profile.name, "rep": rep}
                gw = Gateway(configs[name], pki_root, HOST, ports[name])
                try:
                    row |= asdict(gw.connect()) | {"group": gw.info["group"], "error": ""}
                except ConnectionRejected as exc:
                    row |= {"tcp_connect_ms": "", "tls_handshake_ms": "", "session_ready_ms": "", "group": "",
                            "error": str(exc)}
                finally:
                    gw.close()
                rows.append(row)
    return rows


def measure_latency(configs: dict[str, CryptoConfig], pki_root: Path, profile: NetworkProfile,
                    payload_sizes: tuple[int, ...], sessions: int, messages: int, seed: int = 0) -> list[dict]:
    """Per-message latency inside an established session: send one measurement, wait for the server's verdict."""
    rows = []
    workloads = {name: Workload("detector-01") for name in configs}
    with netem.network(profile), _servers(configs, pki_root) as ports:
        _warm_up(configs, pki_root, ports)
        for session in range(sessions):
            for name in _order(configs, session, seed):
                for size in payload_sizes:
                    payloads = workloads[name].payloads(size, messages)
                    base = {"config": name, "profile": profile.name, "payload_bytes": size, "session": session}
                    try:
                        with Gateway(configs[name], pki_root, HOST, ports[name]) as gw:
                            for index, payload in enumerate(payloads):
                                status = gw.send_raw(payload)["status"]
                                rows.append(base | {"msg_index": index, "latency_ms": gw.last_latency_ms,
                                                    "status": status})
                    except (ConnectionRejected, ConnectionLost) as exc:
                        rows.append(base | {"msg_index": -1, "latency_ms": "", "status": f"error: {exc}"})
    return rows


def measure_throughput(configs: dict[str, CryptoConfig], pki_root: Path, profile: NetworkProfile,
                       payload_sizes: tuple[int, ...], reps: int, total_bytes: int, seed: int = 0) -> list[dict]:
    """Bulk transfer inside an established session: send `total_bytes` of measurements back to back."""
    rows = []
    workloads = {name: Workload("detector-01") for name in configs}
    with netem.network(profile), _servers(configs, pki_root) as ports:
        _warm_up(configs, pki_root, ports)
        for rep in range(reps):
            for name in _order(configs, rep, seed):
                for size in payload_sizes:
                    payloads = workloads[name].payloads(size, total_bytes // size)
                    row = {"config": name, "profile": profile.name, "payload_bytes": size, "rep": rep,
                           "messages": len(payloads)}
                    try:
                        with Gateway(configs[name], pki_root, HOST, ports[name]) as gw:
                            start = perf_counter()
                            summary = gw.stream(payloads)
                            seconds = perf_counter() - start
                        row |= {"delivered_bytes": summary["bytes"], "accepted": summary["accepted"],
                                "seconds": seconds, "mbit_per_s": summary["bytes"] * 8 / seconds / 1e6,
                                "msgs_per_s": summary["accepted"] / seconds, "error": ""}
                    except (ConnectionRejected, ConnectionLost) as exc:
                        row |= {"delivered_bytes": 0, "accepted": 0, "seconds": "", "mbit_per_s": "",
                                "msgs_per_s": "", "error": str(exc)}
                    rows.append(row)
    return rows


def measure_concurrent_setup(configs: dict[str, CryptoConfig], pki_root: Path, profile: NetworkProfile,
                             device_counts: tuple[int, ...], reps: int, seed: int = 0) -> list[dict]:
    """Many devices connect at the same moment, as after a power cut or a server restart.
    One row per storm: the time until every device has a ready session, and the median per device.
    All simulated devices use the same test certificate."""
    rows = []
    with netem.network(profile), _servers(configs, pki_root) as ports:
        _warm_up(configs, pki_root, ports)
        for rep in range(reps):
            for name in _order(configs, rep, seed):
                for devices in device_counts:
                    gateways = [Gateway(configs[name], pki_root, HOST, ports[name]) for _ in range(devices)]
                    ready_at: list[float | None] = [None] * devices
                    start_line = threading.Barrier(devices + 1)

                    def connect(index: int) -> None:
                        start_line.wait()
                        try:
                            gateways[index].connect()
                            ready_at[index] = perf_counter()
                        except ConnectionRejected:
                            pass

                    threads = [threading.Thread(target=connect, args=(i,)) for i in range(devices)]
                    for thread in threads:
                        thread.start()
                    start_line.wait()                     # every device is waiting: release them together
                    start = perf_counter()
                    for thread in threads:
                        thread.join()
                    for gateway in gateways:
                        gateway.close()
                    times = [(t - start) * 1e3 for t in ready_at if t is not None]
                    failed = devices - len(times)
                    rows.append({"config": name, "profile": profile.name, "devices": devices, "rep": rep,
                                 "all_ready_ms": max(times) if not failed else "",
                                 "median_ready_ms": statistics.median(times) if times else "", "failed": failed})
    return rows


def measure_resources(configs: dict[str, CryptoConfig], pki_root: Path, sessions: int, reps: int) -> list[dict]:
    """Memory held by open sessions. A fresh process opens `sessions` in-memory sessions (device and
    server end each) and keeps them all alive; the growth in resident memory divided by the number of
    sessions is the per-session state, which is what limits how many instruments one server can hold."""
    rows = []
    for rep in range(reps):
        for name in configs:
            out = subprocess.run([sys.executable, "-m", "orbit.bench", "--probe-resources", name,
                                  str(Path(pki_root).resolve()), str(sessions)],
                                 cwd=REPO_ROOT, check=True, capture_output=True, text=True).stdout
            rows.append({"config": name, "rep": rep, "sessions": sessions} | json.loads(out))
    return rows


def _resident_kb() -> int:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    raise RuntimeError("VmRSS not found")


def _probe_resources(config_name: str, pki_root: str, sessions: int) -> None:
    import gc

    from orbit.channel import client_context, server_context

    cfg = (CONFIGS | EXTRA_CONFIGS)[config_name]
    contexts = (client_context(cfg, Path(pki_root)), server_context(cfg, Path(pki_root)))
    handshake_in_memory(cfg, Path(pki_root), contexts=contexts)      # warm-up: one-off allocations happen here
    gc.collect()
    baseline = _resident_kb()
    held = [handshake_in_memory(cfg, Path(pki_root), contexts=contexts).endpoints for _ in range(sessions)]
    gc.collect()
    with_sessions = _resident_kb()
    print(json.dumps({"rss_baseline_kb": baseline, "rss_with_sessions_kb": with_sessions,
                      "kb_per_session": (with_sessions - baseline) / len(held),
                      "peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


# ---- output --------------------------------------------------------------
def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def environment() -> dict:
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), "unknown")
    return {"timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(), "openssl": ssl.OPENSSL_VERSION,
            "kernel": platform.release(), "machine": platform.machine(), "cpu": cpu,
            "tcp_congestion_control": Path("/proc/sys/net/ipv4/tcp_congestion_control").read_text().strip(),
            "configs": {n: asdict(c) for n, c in CONFIGS.items()},
            "profiles": {n: asdict(p) for n, p in PROFILES.items()}}


@dataclass
class Plan:
    compute_reps: int = 300
    primitive_reps: int = 300
    handshake_reps: dict = field(default_factory=lambda: {"lan": 100, "wan": 50, "lossy": 150, "wan-iw30": 50})
    latency_sessions: dict = field(default_factory=lambda: {"lan": 30, "wan": 15, "lossy": 15})
    latency_messages: int = 20
    throughput_reps: dict = field(default_factory=lambda: {"lan": 20, "wan": 10, "lossy": 10})
    throughput_bytes: dict = field(default_factory=lambda: {"lan": 4 << 20, "wan": 2 << 20, "lossy": 1 << 19})
    resource_sessions: int = 500
    resource_reps: int = 5
    concurrent_devices: tuple = (1, 10, 25, 50, 100)
    concurrent_reps: dict = field(default_factory=lambda: {"lan": 10, "wan": 5})


QUICK = Plan(compute_reps=5, primitive_reps=5, handshake_reps={"lan": 3, "wan": 2, "lossy": 2, "wan-iw30": 2},
             latency_sessions={"lan": 2, "wan": 1, "lossy": 1}, latency_messages=3,
             throughput_reps={"lan": 1, "wan": 1, "lossy": 1},
             throughput_bytes={"lan": 1 << 18, "wan": 1 << 17, "lossy": 1 << 17},
             resource_sessions=20, resource_reps=1, concurrent_devices=(1, 5), concurrent_reps={"lan": 1})

EXPERIMENTS = ("handshake_compute", "primitives", "record_protection", "resources", "attacks",
               "handshake_network", "latency", "throughput", "concurrent_setup")


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--probe-resources":
        _probe_resources(sys.argv[2], sys.argv[3], int(sys.argv[4]))
        return 0
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pki", default="pki", type=Path)
    parser.add_argument("--out", default="results/raw", type=Path)
    parser.add_argument("--quick", action="store_true", help="a few repetitions only")
    parser.add_argument("--profiles", nargs="+", default=list(PROFILES), choices=list(PROFILES))
    parser.add_argument("--only", nargs="+", default=list(EXPERIMENTS), choices=EXPERIMENTS)
    args = parser.parse_args()
    plan = QUICK if args.quick else Plan()
    if not (args.pki / "ml-dsa-65" / "root.crt").exists():
        build_pki(args.pki)
    profiles = [PROFILES[p] for p in args.profiles]
    started = perf_counter()

    def run(name: str, produce) -> None:
        if name not in args.only:
            return
        t = perf_counter()
        rows = produce()
        write_csv(args.out / f"{name}.csv", rows)
        print(f"[{perf_counter() - started:7.1f}s] {name}: {len(rows)} rows in {perf_counter() - t:.1f}s", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "environment.json").write_text(json.dumps(
        environment() | {"plan": asdict(plan), "quick": args.quick, "profiles_run": args.profiles}, indent=2))
    run("handshake_compute", lambda: measure_handshake_compute(CONFIGS, args.pki, plan.compute_reps))
    run("primitives", lambda: primitives.measure_primitives(plan.primitive_reps))
    if "primitives" in args.only:
        write_csv(args.out / "sizes.csv", primitives.object_sizes() + primitives.certificate_sizes(args.pki))
    run("record_protection", lambda: primitives.measure_record_protection(plan.primitive_reps, PAYLOAD_SIZES))
    run("resources", lambda: measure_resources(CONFIGS, args.pki, plan.resource_sessions, plan.resource_reps))
    run("attacks", lambda: [asdict(r) for r in attacks.run_all(args.pki)])
    # A profile takes part in an experiment only if the plan gives it a repetition count there.
    run("handshake_network", lambda: [row for p in profiles if p.name in plan.handshake_reps
                                      for row in measure_handshake_network(
                                          CONFIGS, args.pki, p, plan.handshake_reps[p.name])])
    run("latency", lambda: [row for p in profiles if p.name in plan.latency_sessions
                            for row in measure_latency(CONFIGS, args.pki, p, PAYLOAD_SIZES,
                                                       plan.latency_sessions[p.name], plan.latency_messages)])
    run("throughput", lambda: [row for p in profiles if p.name in plan.throughput_reps
                               for row in measure_throughput(CONFIGS, args.pki, p, PAYLOAD_SIZES,
                                                             plan.throughput_reps[p.name],
                                                             plan.throughput_bytes[p.name])])
    run("concurrent_setup", lambda: [row for p in profiles if p.name in plan.concurrent_reps
                                     for row in measure_concurrent_setup(CONFIGS, args.pki, p, plan.concurrent_devices,
                                                                         plan.concurrent_reps[p.name])])
    print(f"done in {perf_counter() - started:.1f}s, results in {args.out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
