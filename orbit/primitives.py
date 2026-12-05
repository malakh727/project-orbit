"""Micro-benchmarks of the individual algorithms, outside any protocol.

Uses the `cryptography` library (which calls the same OpenSSL-family code) to
time each operation on its own and to measure the size of every object that
has to be sent or stored. These numbers explain the handshake results: the
handshake cost is the sum of these operations plus the network round trips.
"""
import base64
from pathlib import Path
from time import perf_counter_ns

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, mldsa, mlkem, x25519
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from orbit.pki import identity

# Roughly what a TLS 1.3 CertificateVerify signs: 64 spaces, a context string and a SHA-384 transcript hash.
MESSAGE = b" " * 64 + b"TLS 1.3, client CertificateVerify\x00" + bytes(48)
CERT_ALG_LABEL = {"ecdsa-p256": "ECDSA P-256", "ml-dsa-65": "ML-DSA-65"}


def _operations() -> dict[tuple[str, str], object]:
    x_a, x_b = x25519.X25519PrivateKey.generate(), x25519.X25519PrivateKey.generate()
    kem = mlkem.MLKEM768PrivateKey.generate()
    _, kem_ct = kem.public_key().encapsulate()
    ecdsa = ec.generate_private_key(ec.SECP256R1())
    ecdsa_sig = ecdsa.sign(MESSAGE, ec.ECDSA(hashes.SHA256()))
    dsa = mldsa.MLDSA65PrivateKey.generate()
    dsa_sig = dsa.sign(MESSAGE)
    return {
        ("X25519", "keygen"): x25519.X25519PrivateKey.generate,
        ("X25519", "key agreement"): lambda: x_a.exchange(x_b.public_key()),
        ("ML-KEM-768", "keygen"): mlkem.MLKEM768PrivateKey.generate,
        ("ML-KEM-768", "encapsulate"): kem.public_key().encapsulate,
        ("ML-KEM-768", "decapsulate"): lambda: kem.decapsulate(kem_ct),
        ("ECDSA P-256", "keygen"): lambda: ec.generate_private_key(ec.SECP256R1()),
        ("ECDSA P-256", "sign"): lambda: ecdsa.sign(MESSAGE, ec.ECDSA(hashes.SHA256())),
        ("ECDSA P-256", "verify"): lambda: ecdsa.public_key().verify(ecdsa_sig, MESSAGE, ec.ECDSA(hashes.SHA256())),
        ("ML-DSA-65", "keygen"): mldsa.MLDSA65PrivateKey.generate,
        ("ML-DSA-65", "sign"): lambda: dsa.sign(MESSAGE),
        ("ML-DSA-65", "verify"): lambda: dsa.public_key().verify(dsa_sig, MESSAGE),
    }


def measure_primitives(reps: int = 300) -> list[dict]:
    rows = []
    operations = _operations()
    for operation in operations.values():
        operation()   # warm-up, not recorded
    for rep in range(reps):   # interleaved so slow drift hits every operation equally
        for (algorithm, name), operation in operations.items():
            start = perf_counter_ns()
            operation()
            rows.append({"algorithm": algorithm, "operation": name, "rep": rep,
                         "ms": (perf_counter_ns() - start) / 1e6})
    return rows


def object_sizes() -> list[dict]:
    x = x25519.X25519PrivateKey.generate()
    kem = mlkem.MLKEM768PrivateKey.generate()
    kem_secret, kem_ct = kem.public_key().encapsulate()
    ecdsa = ec.generate_private_key(ec.SECP256R1())
    dsa = mldsa.MLDSA65PrivateKey.generate()
    sizes = {
        ("X25519", "public key"): len(x.public_key().public_bytes_raw()),
        ("X25519", "shared secret"): len(x.exchange(x25519.X25519PrivateKey.generate().public_key())),
        ("ML-KEM-768", "public key"): len(kem.public_key().public_bytes_raw()),
        ("ML-KEM-768", "ciphertext"): len(kem_ct),
        ("ML-KEM-768", "shared secret"): len(kem_secret),
        ("ECDSA P-256", "public key"): len(ecdsa.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)),
        ("ECDSA P-256", "signature"): len(ecdsa.sign(MESSAGE, ec.ECDSA(hashes.SHA256()))),
        ("ML-DSA-65", "public key"): len(dsa.public_key().public_bytes_raw()),
        ("ML-DSA-65", "signature"): len(dsa.sign(MESSAGE)),
    }
    return [{"algorithm": a, "object": o, "bytes": n} for (a, o), n in sizes.items()]


def _der_lengths(pem_path: Path) -> list[int]:
    blocks = pem_path.read_text().split("-----END CERTIFICATE-----")
    return [len(base64.b64decode(b.split("-----BEGIN CERTIFICATE-----")[1])) for b in blocks if "BEGIN" in b]


def certificate_sizes(pki_root: Path) -> list[dict]:
    rows = []
    for cert_alg, label in CERT_ALG_LABEL.items():
        leaf, issuing = _der_lengths(identity(pki_root, cert_alg, "detector-01").chain)
        rows += [{"algorithm": label, "object": "device certificate", "bytes": leaf},
                 {"algorithm": label, "object": "issuing CA certificate", "bytes": issuing},
                 {"algorithm": label, "object": "certificate chain sent", "bytes": leaf + issuing}]
    return rows
