"""Test PKI: who is allowed to be a device or the server.

ML-KEM and ECDH only establish a secret; they do not say *who* is on the other
end. Identity comes from certificates. For each signature algorithm this builds

    root CA  ->  issuing CA  ->  server, detector-01, detector-02

plus a separate "rogue" hierarchy the real endpoints do not trust, used by the
impersonation tests. Endpoints send leaf + issuing CA on the wire and hold the
root as their trust anchor, as in an ordinary two-tier PKI.

Keys and certificates are created with the OpenSSL command line so every step
can be reproduced and inspected by hand.
"""
import subprocess
from pathlib import Path
from typing import NamedTuple

KEYGEN_ARGS = {
    "ecdsa-p256": ["-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256"],
    "ml-dsa-65": ["-algorithm", "ML-DSA-65"],
}
CERT_ALGS = tuple(KEYGEN_ARGS)

CA_EXT = "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n"
ISSUING_EXT = ("basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n"
               "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n")
SERVER_EXT = ("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
              "extendedKeyUsage=serverAuth\nsubjectAltName=DNS:acquisition-server\n")
DEVICE_EXT = ("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
              "extendedKeyUsage=clientAuth\n")

# name -> (which hierarchy signs it, common name, extensions)
LEAVES = {
    "server": ("real", "acquisition-server", SERVER_EXT),
    "detector-01": ("real", "detector-01", DEVICE_EXT),
    "detector-02": ("real", "detector-02", DEVICE_EXT),
    "rogue-server": ("rogue", "acquisition-server", SERVER_EXT),     # claims the server's name
    "rogue-detector-01": ("rogue", "detector-01", DEVICE_EXT),       # claims a real device's name
}


class Identity(NamedTuple):
    chain: Path   # leaf certificate followed by its issuing CA
    key: Path     # leaf private key


def identity(root: Path, cert_alg: str, name: str) -> Identity:
    d = Path(root) / cert_alg
    return Identity(d / f"{name}-chain.crt", d / f"{name}.key")


def trust_anchor(root: Path, cert_alg: str) -> Path:
    return Path(root) / cert_alg / "root.crt"


def _openssl(*args: str) -> None:
    subprocess.run(("openssl", *args), check=True, capture_output=True, text=True)


def _keygen(alg: str, key: Path) -> None:
    _openssl("genpkey", *KEYGEN_ARGS[alg], "-out", str(key))
    key.chmod(0o600)


def _self_signed_root(d: Path, alg: str, name: str, cn: str) -> None:
    _keygen(alg, d / f"{name}.key")
    conf = d / f"{name}.cnf"
    conf.write_text(f"[req]\ndistinguished_name=dn\nprompt=no\nx509_extensions=ext\n[dn]\nCN={cn}\n[ext]\n{CA_EXT}")
    _openssl("req", "-x509", "-new", "-key", str(d / f"{name}.key"), "-config", str(conf),
             "-days", "365", "-out", str(d / f"{name}.crt"))


def _issue(d: Path, alg: str, name: str, cn: str, ext: str, ca: str) -> None:
    _keygen(alg, d / f"{name}.key")
    conf = d / f"{name}.cnf"
    conf.write_text(f"[req]\ndistinguished_name=dn\nprompt=no\n[dn]\nCN={cn}\n")
    extfile = d / f"{name}.ext"
    extfile.write_text(ext)
    _openssl("req", "-new", "-key", str(d / f"{name}.key"), "-config", str(conf), "-out", str(d / f"{name}.csr"))
    _openssl("x509", "-req", "-in", str(d / f"{name}.csr"), "-CA", str(d / f"{ca}.crt"),
             "-CAkey", str(d / f"{ca}.key"), "-CAcreateserial", "-days", "365",
             "-extfile", str(extfile), "-out", str(d / f"{name}.crt"))


def build_pki(root: Path, cert_algs: tuple[str, ...] = CERT_ALGS) -> None:
    for alg in cert_algs:
        d = Path(root) / alg
        d.mkdir(parents=True, exist_ok=True)
        hierarchies = {"real": ("root", "issuing", "ORBIT Lab"), "rogue": ("rogue-root", "rogue-issuing", "Rogue")}
        for root_name, issuing_name, org in hierarchies.values():
            _self_signed_root(d, alg, root_name, f"{org} Root CA")
            _issue(d, alg, issuing_name, f"{org} Issuing CA", ISSUING_EXT, ca=root_name)
        for name, (hierarchy, cn, ext) in LEAVES.items():
            issuing_name = hierarchies[hierarchy][1]
            _issue(d, alg, name, cn, ext, ca=issuing_name)
            chain = (d / f"{name}.crt").read_text() + (d / f"{issuing_name}.crt").read_text()
            (d / f"{name}-chain.crt").write_text(chain)


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1] if len(sys.argv) > 1 else "pki")
    build_pki(target)
    print(f"PKI written to {target}/ for: {', '.join(CERT_ALGS)}")
