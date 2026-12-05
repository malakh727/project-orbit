# Project ORBIT

**Evaluating post-quantum and hybrid cryptography for secure scientific data acquisition.**

A small, reproducible testbed: a simulated scientific instrument sends measurements to a remote
acquisition server over mutually authenticated TLS 1.3, under three cryptographic configurations.

| Configuration | Key establishment | Authentication | Data protection |
| --- | --- | --- | --- |
| Classical | X25519 (ECDHE) | ECDSA P-256 | AES-256-GCM |
| Post-quantum | ML-KEM-768 (FIPS 203) | ML-DSA-65 (FIPS 204) | AES-256-GCM |
| Hybrid | X25519MLKEM768 | ECDSA P-256 | AES-256-GCM |

All cryptography comes from OpenSSL 3.5 through Python's `ssl` module. Nothing is hand-rolled.

## Quick start

Requires Docker. Everything runs inside one container so results are reproducible.

```bash
./run.sh build    # build the image (Python 3.15, OpenSSL 3.5)
./run.sh gate     # feasibility gate: which algorithms and groups really work here
./run.sh test     # unit and integration tests
```

Work in progress: see `docs/` for the experiment plan and status.
