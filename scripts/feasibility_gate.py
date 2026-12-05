#!/usr/bin/env python3
"""Feasibility gate for Project ORBIT.

Answers one question with evidence instead of assumptions: which key-exchange
groups and signature algorithms can this environment really negotiate in a
mutually authenticated TLS 1.3 handshake?

Run inside the project container:  python scripts/feasibility_gate.py
"""
import json
import platform
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
from pathlib import Path


def sh(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def newkey_args(alg: str) -> list[str]:
    if alg == "ecdsa-p256":
        return ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256"]
    return ["-newkey", alg]


def make_pki(root: Path, alg: str) -> dict[str, Path]:
    """One CA plus a server and a device certificate, all using `alg`."""
    d = root / alg
    d.mkdir(parents=True)
    sh("openssl", "req", "-x509", *newkey_args(alg), "-nodes", "-days", "30",
       "-keyout", str(d / "ca.key"), "-out", str(d / "ca.crt"), "-subj", "/CN=ORBIT Gate CA")
    for name, cn in (("server", "localhost"), ("device", "detector-01")):
        sh("openssl", "req", "-new", *newkey_args(alg), "-nodes",
           "-keyout", str(d / f"{name}.key"), "-out", str(d / f"{name}.csr"), "-subj", f"/CN={cn}")
        ext = d / f"{name}.ext"
        ext.write_text("subjectAltName=DNS:localhost,IP:127.0.0.1\n")
        sh("openssl", "x509", "-req", "-in", str(d / f"{name}.csr"), "-CA", str(d / "ca.crt"),
           "-CAkey", str(d / "ca.key"), "-CAcreateserial", "-days", "30",
           "-extfile", str(ext), "-out", str(d / f"{name}.crt"))
    return {k: d / k for k in ("ca.crt", "server.crt", "server.key", "device.crt", "device.key")}


def contexts(group: str, pki: dict[str, Path]) -> tuple[ssl.SSLContext, ssl.SSLContext]:
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    for ctx in (server, client):
        ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_3
        ctx.load_verify_locations(str(pki["ca.crt"]))
        ctx.set_groups(group)
    server.load_cert_chain(str(pki["server.crt"]), str(pki["server.key"]))
    server.verify_mode = ssl.CERT_REQUIRED          # mutual TLS: the device must authenticate
    client.load_cert_chain(str(pki["device.crt"]), str(pki["device.key"]))
    return server, client


def socket_handshake(group: str, pki: dict[str, Path]) -> dict:
    sctx, cctx = contexts(group, pki)
    listener = socket.create_server(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    seen: dict = {}

    def serve() -> None:
        raw, _ = listener.accept()
        with sctx.wrap_socket(raw, server_side=True) as tls:
            seen["peer"] = tls.getpeercert()["subject"][0][0][1]
            seen["client_sigalg"] = tls.client_sigalg()
            tls.sendall(tls.recv(16))

    t = threading.Thread(target=serve)
    t.start()
    with socket.create_connection(("127.0.0.1", port)) as raw:
        with cctx.wrap_socket(raw, server_hostname="localhost") as tls:
            tls.sendall(b"ping")
            echoed = tls.recv(16)
            out = {"version": tls.version(), "cipher": tls.cipher()[0], "group": tls.group(),
                   "server_sigalg": tls.server_sigalg(), "echo_ok": echoed == b"ping"}
    t.join()
    listener.close()
    return out | seen


CONFIGS = [  # label, TLS group, certificate algorithm
    ("classical", "X25519", "ecdsa-p256"),
    ("post-quantum", "MLKEM768", "ML-DSA-65"),
    ("hybrid", "X25519MLKEM768", "ecdsa-p256"),
    ("hybrid+pq-auth", "X25519MLKEM768", "ML-DSA-65"),
]


def main() -> int:
    report: dict = {
        "python": sys.version.split()[0],
        "openssl": ssl.OPENSSL_VERSION,
        "platform": platform.platform(),
        "kem_algorithms": sorted({l.split("@")[0].strip() for l in sh("openssl", "list", "-kem-algorithms").splitlines()
                                  if "KEM" in l.upper() or "X25519" in l.upper()}),
        "mldsa_signatures": sorted({l.split("@")[0].strip() for l in sh("openssl", "list", "-signature-algorithms").splitlines()
                                    if "ML-DSA" in l.upper()}),
        "tls_groups": sh("openssl", "list", "-tls-groups").strip().split(":"),
        "configs": {},
    }
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        pkis: dict[str, dict[str, Path]] = {}
        for label, group, cert_alg in CONFIGS:
            try:
                pki = pkis.get(cert_alg) or pkis.setdefault(cert_alg, make_pki(Path(tmp), cert_alg))
                res = socket_handshake(group, pki)
                res["pass"] = res["group"].lower() == group.lower() and res["version"] == "TLSv1.3" and res["echo_ok"]
            except Exception as exc:  # the gate must report failures, not hide them
                res = {"pass": False, "error": f"{type(exc).__name__}: {exc}"}
            ok &= res["pass"]
            report["configs"][label] = {"requested_group": group, "cert_alg": cert_alg} | res
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
