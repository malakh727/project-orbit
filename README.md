# Project ORBIT

**Evaluating post-quantum and hybrid cryptography for secure scientific data acquisition.**

A small, reproducible testbed. A simulated scientific instrument sends measurements to a remote acquisition
server over mutually authenticated TLS 1.3, under three cryptographic configurations, and the testbed
measures what each one costs and checks what each one protects against.

| Configuration | Key establishment | Authentication | Data protection |
| --- | --- | --- | --- |
| Classical | X25519 (ECDHE) | ECDSA P-256 | AES-256-GCM |
| Post-quantum | ML-KEM-768 (FIPS 203) | ML-DSA-65 (FIPS 204) | AES-256-GCM |
| Hybrid | X25519MLKEM768 | ECDSA P-256 | AES-256-GCM |

All cryptography is standard TLS 1.3 from OpenSSL 3.5, used through Python's `ssl` module. Nothing is
hand-rolled, including the hybrid key combination.

## Quick start

Requires Docker. Everything runs inside one container.

```bash
./run.sh build      # once: Python 3.15 + OpenSSL 3.5 image
./run.sh gate       # which algorithms and TLS groups really work in this environment
./run.sh test       # 200+ unit and integration tests
./run.sh demo       # live: session set-up, measurements, seven attacks, per configuration
./run.sh bench      # full measurement run (about 15 minutes), raw CSVs into results/raw/
./run.sh trace      # packet-level timeline of one session set-up per configuration
./run.sh analyze    # figures into results/figures/, tables into results/processed/summary.md
./run.sh example    # one record before encryption, on the wire and after decryption (results/processed/record_example.md)
```

`./run.sh bench --quick` runs every experiment with a handful of repetitions in under a minute.

## Where things are

| Path | What it is |
| --- | --- |
| `orbit/instrument.py` | Simulated instrument: measurement records of an exact size |
| `orbit/configs.py` | The three configurations (key-exchange group + certificate type) |
| `orbit/pki.py` | Test certificate hierarchy, real and rogue, built with the OpenSSL CLI |
| `orbit/channel.py` | TLS 1.3 contexts and the in-memory handshake used for byte and CPU counts |
| `orbit/gateway.py`, `orbit/server.py` | Device side and server side of the link |
| `orbit/framing.py`, `orbit/replay.py` | Message framing; receiver-side replay protection |
| `orbit/proxy.py`, `orbit/attacks.py` | On-path attacker and the seven attack scenarios |
| `orbit/netem.py` | Emulated link: MTU, delay, loss, TCP initial window |
| `orbit/bench.py`, `orbit/primitives.py` | Experiments; per-algorithm micro-benchmarks |
| `orbit/analysis.py` | Raw CSVs to figures and summary tables |
| `orbit/demo.py` | Live demonstration |
| `docs/feasibility.md` | What the environment supports and the decisions that follow |
| `docs/methodology.md` | Design, experiment plan, statistics, limitations |
| `docs/findings.md` | What the measurements show |
| `docs/literature-verified.md` | Reference check against primary sources |
| `results/raw/` | One CSV row per observation, plus `environment.json` |
| `results/figures/`, `results/processed/summary.md` | Generated from `results/raw/` |
| `paper/` | The research paper (`research-paper.pdf`), its diagrams, the script that builds it and the contribution statement |
| `slides/` | The presentation (19 slides, PowerPoint, built from the HTML talk), the live demo script, and `talk-html/`: the source of the animated HTML talk (19 slides, with drawings and charts) |

## Reproducing the results

The image pins Python, OpenSSL and every Python package (`Dockerfile`, `requirements.txt`). Private keys are
generated locally into `pki/` and are never committed. Timing results depend on the machine; byte counts,
round-trip counts and attack outcomes do not.
