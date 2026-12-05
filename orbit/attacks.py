"""Attack scenarios, executed for real against a running server.

Each scenario returns what the attacker did, which mechanism was expected to
stop it, and the evidence the server (or device) produced. Nothing here is
simulated by setting a flag: a rejected attack is rejected by the same code
path that serves normal traffic.

Run all of them:  python -m orbit.attacks [pki_dir] [output.csv]
"""
import csv
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

from orbit.configs import CONFIGS, CryptoConfig
from orbit.gateway import ConnectionLost, ConnectionRejected, Gateway
from orbit.instrument import Instrument
from orbit.proxy import AttackerProxy
from orbit.server import AcquisitionServer

HOST = "127.0.0.1"


@dataclass
class AttackResult:
    attack: str
    config: str
    title: str
    defence: str             # the mechanism expected to stop the attack
    expected_defended: bool  # what the design predicts
    defended: bool           # what actually happened
    evidence: str            # what the receiving side reported


def _events(server: AcquisitionServer, kind: str) -> list[dict]:
    return [e for e in server.events if e["event"] == kind]


def _record_layer_evidence(server: AcquisitionServer, alert: str) -> str:
    rejected = _events(server, "record_rejected")
    reason = rejected[0]["reason"] if rejected else "no rejection logged"
    return f"server error: {reason}; TLS alert sent to device: {alert}; stored {server.accepted}"


def tamper_in_transit(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """An on-path attacker flips one bit of an encrypted measurement."""
    inst = Instrument("detector-01", seed=1)
    with AcquisitionServer(cfg, pki) as server, AttackerProxy(HOST, server.port) as proxy:
        gw = Gateway(cfg, pki, HOST, proxy.port)
        gw.connect()
        gw.send(inst.next())                      # 1: delivered untouched
        proxy.tamper_with_next_record()
        alert = "none"
        try:
            gw.send(inst.next())                  # 2: modified on the wire
        except ConnectionLost as exc:
            alert = str(exc)
        gw.close()
        server.wait_for_connections_to_end()
        defended = (alert != "none" and bool(_events(server, "record_rejected"))
                    and ("detector-01", 2) not in server.accepted)
        evidence = _record_layer_evidence(server, alert)
    return defended, evidence


def replay_tls_record(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """An on-path attacker captures an encrypted measurement and sends it a second time."""
    inst = Instrument("detector-01", seed=1)
    with AcquisitionServer(cfg, pki) as server, AttackerProxy(HOST, server.port) as proxy:
        gw = Gateway(cfg, pki, HOST, proxy.port)
        gw.connect()
        gw.send(inst.next())
        proxy.replay_next_record()
        gw.send(inst.next())                      # 2: delivered, then delivered again by the attacker
        server.wait_for_connections_to_end()      # the copy makes the server drop the session
        alert = "none"
        try:
            gw.send(inst.next())                  # the device finds out on its next exchange
        except ConnectionLost as exc:
            alert = str(exc)
        gw.close()
        defended = (alert != "none" and bool(_events(server, "record_rejected"))
                    and server.accepted.count(("detector-01", 2)) == 1)
        evidence = _record_layer_evidence(server, alert)
    return defended, evidence


def _replay_measurement(cfg: CryptoConfig, pki: Path, replay_protection: bool) -> tuple[bool, str]:
    inst = Instrument("detector-01", seed=1)
    old = inst.next()
    with AcquisitionServer(cfg, pki, replay_protection=replay_protection) as server:
        with Gateway(cfg, pki, HOST, server.port) as gw:
            gw.send(old)
            gw.send(inst.next())
        with Gateway(cfg, pki, HOST, server.port) as gw:   # fresh, fully valid session
            verdict = gw.send(old)["status"]
        copies = server.accepted.count(("detector-01", 1))
    return verdict == "replay" and copies == 1, f"server verdict: {verdict}; measurement 1 stored {copies} time(s)"


def replay_measurement(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """A valid old measurement is submitted again later, inside a new authenticated session."""
    return _replay_measurement(cfg, pki, replay_protection=True)


def replay_measurement_unprotected(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """Control: the same replay with the server's replay guard switched off."""
    return _replay_measurement(cfg, pki, replay_protection=False)


def impersonate_device(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """An attacker presents a certificate naming detector-01, issued by a CA the lab does not trust."""
    with AcquisitionServer(cfg, pki) as server:
        try:
            Gateway(cfg, pki, HOST, server.port, identity="rogue-detector-01").connect()
            refused = False
        except ConnectionRejected:
            refused = True
        server.wait_for_connections_to_end()
        rejected = _events(server, "handshake_rejected")
        defended = refused and bool(rejected) and not server.accepted
        evidence = f"server: {rejected[0]['reason'] if rejected else 'no rejection logged'}"
    return defended, evidence


def impersonate_server(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """An attacker runs a fake acquisition server to collect measurements."""
    with AcquisitionServer(cfg, pki, identity="rogue-server") as fake:
        try:
            with Gateway(cfg, pki, HOST, fake.port) as gw:
                gw.send(Instrument("detector-01", seed=1).next())
            refused, why = False, "device sent data to the fake server"
        except ConnectionRejected as exc:
            refused, why = True, str(exc)
        defended = refused and not fake.accepted
    return defended, f"device: {why}"


def spoof_device_id(cfg: CryptoConfig, pki: Path) -> tuple[bool, str]:
    """A genuine but different device (detector-02) labels its data as coming from detector-01."""
    with AcquisitionServer(cfg, pki) as server:
        with Gateway(cfg, pki, HOST, server.port, identity="detector-02") as gw:
            verdict = gw.send(Instrument("detector-01", seed=1).next())["status"]
        defended = verdict == "identity_mismatch" and not server.accepted
    return defended, f"server verdict: {verdict}"


# name -> (function, title, defence, expected_defended)
SCENARIOS: dict[str, tuple[Callable, str, str, bool]] = {
    "tamper_in_transit": (tamper_in_transit, "Measurement modified in transit",
                          "AES-256-GCM record authentication (TLS 1.3)", True),
    "replay_tls_record": (replay_tls_record, "Encrypted record re-sent on the wire",
                          "TLS 1.3 per-record sequence number in the AEAD nonce", True),
    "replay_measurement": (replay_measurement, "Old measurement resubmitted in a new session",
                           "Application sequence numbers + server replay guard", True),
    "replay_measurement_unprotected": (replay_measurement_unprotected,
                                       "Same replay, server replay guard switched off (control)",
                                       "None: TLS alone does not provide freshness across sessions", False),
    "impersonate_device": (impersonate_device, "Device certificate from an untrusted CA",
                           "Mutual TLS: certificate chain validation by the server", True),
    "impersonate_server": (impersonate_server, "Fake acquisition server",
                           "Server certificate validation by the device", True),
    "spoof_device_id": (spoof_device_id, "Authenticated device claims another device's ID",
                        "Server binds device_id to the certificate identity", True),
}


def run_scenario(name: str, cfg: CryptoConfig, pki_root: Path) -> AttackResult:
    function, title, defence, expected = SCENARIOS[name]
    defended, evidence = function(cfg, Path(pki_root))
    return AttackResult(name, cfg.name, title, defence, expected, defended, evidence)


def run_all(pki_root: Path, configs: dict[str, CryptoConfig] = CONFIGS) -> list[AttackResult]:
    return [run_scenario(name, cfg, pki_root) for cfg in configs.values() for name in SCENARIOS]


def main() -> int:
    pki_root = Path(sys.argv[1] if len(sys.argv) > 1 else "pki")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "results/raw/attacks.csv")
    results = run_all(pki_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(results[0])))
        writer.writeheader()
        writer.writerows(asdict(r) for r in results)
    for r in results:
        mark = "as predicted" if r.defended is r.expected_defended else "UNEXPECTED"
        print(f"{r.config:10s} {r.attack:32s} {'blocked ' if r.defended else 'SUCCEEDS'}  [{mark}]  {r.evidence}")
    print(f"\n{len(results)} runs written to {out}")
    return 0 if all(r.defended is r.expected_defended for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
