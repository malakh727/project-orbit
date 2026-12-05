# Feasibility gate: what this environment can really run

Checked on 5 Dec 2026 with `./run.sh gate` (script: `scripts/feasibility_gate.py`). The gate performs real
mutually authenticated TLS 1.3 handshakes and reports what was negotiated; nothing below is assumed from
documentation.

## Result: all three configurations are available, with no home-made cryptography

| Configuration | Requested group | Negotiated group | Signature scheme (both sides) | Cipher suite | Gate |
| --- | --- | --- | --- | --- | --- |
| Classical | X25519 | x25519 | ecdsa_secp256r1_sha256 | TLS_AES_256_GCM_SHA384 | pass |
| Post-quantum | MLKEM768 | MLKEM768 | mldsa65 | TLS_AES_256_GCM_SHA384 | pass |
| Hybrid | X25519MLKEM768 | X25519MLKEM768 | ecdsa_secp256r1_sha256 | TLS_AES_256_GCM_SHA384 | pass |
| Hybrid + PQ auth (extra) | X25519MLKEM768 | X25519MLKEM768 | mldsa65 | TLS_AES_256_GCM_SHA384 | pass |

## Environment

| Item | Value |
| --- | --- |
| Host | Ubuntu 22.04, OpenSSL 3.0.2, Python 3.10: **no ML-KEM or ML-DSA**, so the host cannot run the project directly |
| Container image | `python:3.15-slim` (Debian 13) |
| Python | 3.15.2 |
| OpenSSL | 3.5.9 (29 Sep 2026), default provider only |
| Docker VM kernel | 5.15.49-linuxkit, TCP congestion control `cubic` |
| KEMs available | ML-KEM-512, ML-KEM-768, ML-KEM-1024, X25519 |
| Signatures available | ML-DSA-44, ML-DSA-65, ML-DSA-87 (plus the classical ones) |
| Post-quantum and hybrid TLS groups | MLKEM512, MLKEM768, MLKEM1024, SecP256r1MLKEM768, X25519MLKEM768, SecP384r1MLKEM1024 |
| `cryptography` package | 51.0.1, has `mlkem` and `mldsa` modules (used for the per-algorithm micro-benchmarks) |
| Network emulation | `tc netem` works on the container's loopback with `--cap-add NET_ADMIN` |

## Decisions that follow from the gate

1. **Everything runs in one container.** OpenSSL 3.5 is the first release with ML-KEM, ML-DSA and the
   X25519MLKEM768 hybrid group built in, so no extra provider (oqs-provider, liboqs) is needed.
2. **Python 3.15 is required, not just OpenSSL 3.5.** The 3.13 and 3.14 images ship the same OpenSSL but
   their `ssl` module cannot select a key-exchange group or report the negotiated one. 3.15 adds
   `SSLContext.set_groups()`, `SSLSocket.group()`, `client_sigalg()` and `server_sigalg()`, which is what
   lets the testbed pin each configuration and verify it was actually used.
3. **The hybrid configuration is hybrid key establishment with classical certificates.** X25519MLKEM768 is
   a standard TLS group implemented by OpenSSL; the combination of the two secrets is done inside the TLS
   key schedule, not by project code. OpenSSL 3.5 offers no hybrid (composite) signature for TLS, so
   "hybrid authentication" is not evaluated. This matches how hybrid TLS is deployed today: protect
   confidentiality against record-now-decrypt-later first, keep classical signatures for now.
4. **A fourth configuration exists but is outside the three-way comparison.** Hybrid key establishment
   with ML-DSA-65 certificates (`hybrid-pqauth` in `orbit/configs.py`) separates the cost of post-quantum
   authentication from the cost of post-quantum key establishment. It is not run by default.
5. **Parameter sets.** ML-KEM-768 and ML-DSA-65 (NIST category 3) against X25519 and ECDSA P-256 (about
   128-bit classical security). These are the commonly deployed choices rather than a security-level
   match; this is stated as a limitation in `docs/methodology.md`.
