"""The cryptographic configurations under comparison.

All of them are standard TLS 1.3 as implemented by OpenSSL 3.5; nothing here is a
home-made construction. A configuration is fully described by two choices:

  * the key-exchange group  -> how the session secret is established
  * the certificate type    -> how the two ends authenticate each other

Bulk data protection is the same everywhere (AES-256-GCM), so differences in the
results come from key establishment and authentication only.
"""
from dataclasses import dataclass

CIPHERSUITE = "TLS_AES_256_GCM_SHA384"


@dataclass(frozen=True)
class CryptoConfig:
    name: str        # key used in result files
    label: str       # name used in figures and tables
    tls_group: str   # TLS 1.3 named group for key establishment
    cert_alg: str    # which PKI the certificates come from (see pki.py)
    sigalg: str      # TLS signature scheme both sides are expected to use
    summary: str


CONFIGS: dict[str, CryptoConfig] = {
    "classical": CryptoConfig(
        "classical", "Classical", "X25519", "ecdsa-p256", "ecdsa_secp256r1_sha256",
        "ECDHE over Curve25519, ECDSA P-256 certificates. Today's baseline; broken by Shor's algorithm."),
    "pqc": CryptoConfig(
        "pqc", "Post-quantum", "MLKEM768", "ml-dsa-65", "mldsa65",
        "ML-KEM-768 (FIPS 203) key establishment, ML-DSA-65 (FIPS 204) certificates. No classical algorithm."),
    "hybrid": CryptoConfig(
        "hybrid", "Hybrid", "X25519MLKEM768", "ecdsa-p256", "ecdsa_secp256r1_sha256",
        "X25519MLKEM768 hybrid key establishment, ECDSA P-256 certificates. The migration profile deployed "
        "today: confidentiality survives if either X25519 or ML-KEM holds; authentication is still classical."),
}

# Not part of the three-way comparison. Separates the cost of post-quantum
# authentication from the cost of post-quantum key establishment.
EXTRA_CONFIGS: dict[str, CryptoConfig] = {
    "hybrid-pqauth": CryptoConfig(
        "hybrid-pqauth", "Hybrid + PQ auth", "X25519MLKEM768", "ml-dsa-65", "mldsa65",
        "X25519MLKEM768 hybrid key establishment with ML-DSA-65 certificates."),
}

ALL_CONFIGS = CONFIGS | EXTRA_CONFIGS
