"""Live demonstration for the presentation.

    python -m orbit.demo                 all three configurations
    python -m orbit.demo pqc             one configuration

Everything shown is produced by the running testbed at that moment: a real
handshake, real measurements, and real attacks against a live server.
"""
import sys
from pathlib import Path

from orbit.attacks import SCENARIOS, run_scenario
from orbit.configs import CONFIGS, CryptoConfig
from orbit.gateway import Gateway
from orbit.instrument import Instrument
from orbit.pki import build_pki
from orbit.server import AcquisitionServer

BOLD, DIM, GREEN, RED, YELLOW, RESET = "\033[1m", "\033[2m", "\033[32m", "\033[31m", "\033[33m", "\033[0m"


def run(cfg: CryptoConfig, pki_root: Path, measurements: int = 5) -> int:
    print(f"\n{BOLD}=== {cfg.label} ==={RESET}\n{DIM}{cfg.summary}{RESET}")
    instrument = Instrument("detector-01", seed=1)

    print(f"\n{BOLD}1. Secure session{RESET}")
    with AcquisitionServer(cfg, pki_root) as server, Gateway(cfg, pki_root, "127.0.0.1", server.port) as gateway:
        info, timings = gateway.info, gateway.timings
        print(f"   protocol        {info['version']}, {info['cipher']}")
        print(f"   key exchange    {info['group']}")
        print(f"   server proved its identity with   {info['server_sigalg']}")
        print(f"   device proved its identity with   {info['client_sigalg']}")
        print(f"   session ready after {timings.session_ready_ms:.1f} ms "
              f"(TLS handshake {timings.tls_handshake_ms:.1f} ms)")

        print(f"\n{BOLD}2. Measurements from detector-01{RESET}")
        for _ in range(measurements):
            record = instrument.next()
            verdict = gateway.send(record)
            readings = record["measurements"]
            print(f"   #{record['sequence_number']:<3} {readings['voltage']:.3f} V  {readings['temperature']:.2f} °C  "
                  f"{readings['detector_count']} counts   ->  {GREEN}{verdict['status']}{RESET} "
                  f"in {gateway.last_latency_ms:.2f} ms")

    print(f"\n{BOLD}3. Attacks against the live server{RESET}")
    as_predicted = True
    for name, (_, title, defence, _) in SCENARIOS.items():
        result = run_scenario(name, cfg, pki_root)
        if result.defended is not result.expected_defended:
            as_predicted = False
            outcome = f"{RED}NOT AS PREDICTED{RESET}"
        elif result.defended:
            outcome = f"{GREEN}BLOCKED{RESET}"
        else:
            outcome = f"{YELLOW}SUCCEEDED{RESET} (expected: this run has the defence switched off)"
        print(f"   {title}\n      {outcome}\n      {DIM}defence: {defence}\n      evidence: {result.evidence}{RESET}")
    return 0 if as_predicted else 1


def main() -> int:
    chosen = sys.argv[1:] or list(CONFIGS)
    unknown = [name for name in chosen if name not in CONFIGS]
    if unknown:
        print(f"unknown configuration {unknown}; choose from {list(CONFIGS)}")
        return 2
    pki_root = Path("pki")
    if not (pki_root / "ml-dsa-65" / "root.crt").exists():
        build_pki(pki_root)
    codes = [run(CONFIGS[name], pki_root) for name in chosen]
    print(f"\nFigures from the full measurement run: results/figures/   Tables: results/processed/summary.md")
    return max(codes)


if __name__ == "__main__":
    raise SystemExit(main())
