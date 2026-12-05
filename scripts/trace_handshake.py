#!/usr/bin/env python3
"""Packet-level timeline of one session set-up per configuration.

Captures every TCP packet of a single connection on the emulated link and
writes one row per packet. This is the evidence for *why* a handshake takes
the number of round trips it does: it shows which flights fit into TCP's
initial congestion window and which had to wait for acknowledgements.

    python scripts/trace_handshake.py [pki_dir] [output.csv]

It also records the congestion window the device's TCP connection has at the
moment the session is ready (next to the packet file, as cwnd_after_setup.csv),
which explains why bulk transfer in a post-quantum session does not start slower.

Needs CAP_NET_ADMIN (netem) and CAP_NET_RAW (packet capture).
"""
import csv
import socket
import struct
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orbit import netem  # noqa: E402
from orbit.configs import CONFIGS  # noqa: E402
from orbit.gateway import Gateway  # noqa: E402
from orbit.pki import build_pki  # noqa: E402
from orbit.server import AcquisitionServer  # noqa: E402

PACKET_OUTGOING = 4      # on loopback every packet is seen twice; keep the copy taken as it leaves the queue
ETH_P_ALL, ETH_P_IP, IPPROTO_TCP = 0x0003, 0x0800, 6
PROFILES = ("wan", "wan-iw30")


def capture(port: int, stop: threading.Event, packets: list) -> None:
    sniffer = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(ETH_P_ALL))
    sniffer.bind((netem.DEVICE, 0))
    sniffer.settimeout(0.1)
    while not stop.is_set():
        try:
            data, address = sniffer.recvfrom(65535)
        except TimeoutError:
            continue
        if address[1] != ETH_P_IP or address[2] != PACKET_OUTGOING or data[9] != IPPROTO_TCP:
            continue
        ip_header = (data[0] & 0x0F) * 4
        source_port, dest_port = struct.unpack("!HH", data[ip_header:ip_header + 4])
        if port not in (source_port, dest_port):
            continue
        tcp_header = (data[ip_header + 12] >> 4) * 4
        flags = data[ip_header + 13]
        payload = struct.unpack("!H", data[2:4])[0] - ip_header - tcp_header
        packets.append((time.perf_counter(), "device->server" if dest_port == port else "server->device", payload,
                        "".join(name for bit, name in ((0x02, "SYN"), (0x01, "FIN"), (0x04, "RST")) if flags & bit)))
    sniffer.close()


def trace(cfg, pki: Path, profile) -> list[dict]:
    with netem.network(profile), AcquisitionServer(cfg, pki) as server:
        with Gateway(cfg, pki, "127.0.0.1", server.port):
            pass   # warm-up connection, not captured
        time.sleep(0.3)
        stop, packets = threading.Event(), []
        sniffer = threading.Thread(target=capture, args=(server.port, stop, packets))
        sniffer.start()
        time.sleep(0.2)
        gateway = Gateway(cfg, pki, "127.0.0.1", server.port)
        timings = gateway.connect()
        time.sleep(0.15)   # let the last acknowledgements through before closing
        stop.set()
        sniffer.join()
        gateway.close()
    first = packets[0][0]
    return [{"config": cfg.name, "profile": profile.name, "session_ready_ms": round(timings.session_ready_ms, 1),
             "t_ms": round((t - first) * 1e3, 1), "direction": direction, "payload_bytes": payload, "flags": flags}
            for t, direction, payload, flags in packets]


def windows_after_setup(pki: Path, profile, reps: int = 10) -> list[dict]:
    """TCP congestion window (segments) of the device's connection when the session is ready."""
    rows = []
    with netem.network(profile):
        for cfg in CONFIGS.values():
            with AcquisitionServer(cfg, pki) as server:
                for rep in range(reps):
                    with Gateway(cfg, pki, "127.0.0.1", server.port) as gateway:
                        rows.append({"config": cfg.name, "profile": profile.name, "rep": rep,
                                     "cwnd_segments": gateway.info["congestion_window"]})
    return rows


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarise(rows: list[dict]) -> None:
    """Print bursts: packets sent by one side within 5 ms of each other."""
    bursts: list[list] = []
    for row in rows:
        if bursts and bursts[-1][1] == row["direction"] and row["t_ms"] - bursts[-1][0] < 5:
            bursts[-1][2].append(row)
        else:
            bursts.append([row["t_ms"], row["direction"], [row]])
    for start, direction, items in bursts:
        data = [r["payload_bytes"] for r in items if r["payload_bytes"]]
        flags = " ".join(r["flags"] for r in items if r["flags"])
        print(f"    t={start:6.1f} ms  {direction}  {len(data):2d} data packets, {sum(data):6d} bytes  "
              f"{len(items) - len(data)} bare ACK/control {flags}")


def main() -> int:
    pki = Path(sys.argv[1] if len(sys.argv) > 1 else "pki")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "results/raw/handshake_packets.csv")
    if not (pki / "ml-dsa-65" / "root.crt").exists():
        build_pki(pki)
    all_rows = []
    for profile_name in PROFILES:
        for cfg in CONFIGS.values():
            rows = trace(cfg, pki, netem.PROFILES[profile_name])
            print(f"\n{cfg.label} on '{profile_name}': session ready after {rows[0]['session_ready_ms']} ms")
            summarise(rows)
            all_rows += rows
    write_csv(all_rows, out)
    print(f"\n{len(all_rows)} packets written to {out}")

    windows = [row for name in PROFILES for row in windows_after_setup(pki, netem.PROFILES[name])]
    print("\nCongestion window when the session is ready (segments, every repetition):")
    for name in PROFILES:
        for cfg in CONFIGS.values():
            values = sorted({r["cwnd_segments"] for r in windows if r["config"] == cfg.name and r["profile"] == name})
            print(f"    {cfg.label:13s} on '{name}': {values}")
    write_csv(windows, out.with_name("cwnd_after_setup.csv"))
    print(f"{len(windows)} rows written to {out.with_name('cwnd_after_setup.csv')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
