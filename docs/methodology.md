# Methodology

How the testbed is built and how every number is obtained. This is the source for the paper's design,
methodology and limitations sections.

## 1. System under test

```
instrument simulator ──> acquisition gateway ══ TLS 1.3 (mutual auth) ══> acquisition server
   orbit/instrument.py      orbit/gateway.py         orbit/channel.py         orbit/server.py
                                    │                                              │
                                    └──────────── emulated link: orbit/netem.py ───┘
```

- **Instrument** (`instrument.py`): produces JSON measurement records with `device_id`, a strictly
  increasing `sequence_number`, a UTC timestamp and four synthetic readings. A `waveform` field pads each
  record to an exact size (256 B, 4 kB or 64 kB). The values model traffic, not a real experiment.
- **Gateway** (`gateway.py`): opens the session and sends records, timing each stage.
- **Server** (`server.py`): authenticates the device, then checks every record before storing it.
- **Framing** (`framing.py`): 1-byte type + 4-byte length + payload, with a 1 MiB limit checked before
  any payload is read.

## 2. Cryptographic configurations

| | Key establishment | Authentication (both directions) | Records |
| --- | --- | --- | --- |
| Classical | X25519 | ECDSA P-256 certificates | AES-256-GCM |
| Post-quantum | ML-KEM-768 (FIPS 203) | ML-DSA-65 certificates (FIPS 204) | AES-256-GCM |
| Hybrid | X25519MLKEM768 | ECDSA P-256 certificates | AES-256-GCM |

All three are plain TLS 1.3 from OpenSSL 3.5. Settings applied to every configuration (`channel.py`), each
covered by a test that fails if the setting is removed:

- TLS 1.3 only; one cipher suite (`TLS_AES_256_GCM_SHA384`); exactly one key-exchange group, so nothing
  can be negotiated down.
- Mutual authentication: the server requires a device certificate; the device verifies the server's
  certificate and name.
- Session tickets disabled, so every connection is a full handshake.

**PKI** (`pki.py`): per signature algorithm, root CA → issuing CA → server and device certificates. Each end
sends its leaf and the issuing CA certificate and holds the root as trust anchor. A separate "rogue"
hierarchy that the real endpoints do not trust is used for the impersonation tests.

## 3. What the server enforces

1. **Authentication** at the handshake: no certificate from the trusted CA, no session.
2. **Identity binding**: the `device_id` inside a record must equal the certificate's common name.
3. **Freshness** (`replay.py`): a record is accepted only if its sequence number is higher than every
   number already accepted from that device. This state outlives a session.
4. **Integrity** is enforced below the application by the AES-GCM record layer.

## 4. Emulated link

Both ends run in one container and talk over loopback, shaped by `netem.py`:

- MTU 1500 and segmentation offload off, so TCP sends Ethernet-sized packets. Without this, loopback's
  64 kB packets would hide the effect of large handshake messages completely.
- `tc netem` adds a fixed one-way delay and independent random loss in each direction.

| Profile | One-way delay | Loss | TCP initial window |
| --- | --- | --- | --- |
| `lan` | 0 | 0 | 10 segments (Linux default) |
| `wan` | 25 ms (50 ms round trip) | 0 | 10 |
| `lossy` | 25 ms | 1% | 10 |
| `wan-iw30` | 25 ms | 0 | 30 (mitigation experiment, session set-up only) |

## 5. Experiments

| Experiment (CSV in `results/raw/`) | What one row is | Repetitions |
| --- | --- | --- |
| `handshake_compute` | One in-memory handshake: bytes each way, CPU time per side | 300 per configuration |
| `handshake_network` | One new TCP connection + full handshake over the link | 100 (`lan`), 50 (`wan`), 150 (`lossy`), 50 (`wan-iw30`) per configuration |
| `latency` | One measurement sent and acknowledged in an open session | 20 messages × 30 / 15 / 15 sessions (`lan` / `wan` / `lossy`), per configuration and size |
| `throughput` | One bulk transfer in an open session | 20 × 4 MiB (`lan`), 10 × 2 MiB (`wan`), 10 × 512 KiB (`lossy`), per configuration and size |
| `primitives`, `sizes` | One keygen / encapsulate / sign / verify call; object sizes | 300 per operation |
| `record_protection` | One AES-256-GCM encryption or decryption of a measurement, outside TLS | 300 per size and operation |
| `resources` | A fresh process that keeps 500 in-memory sessions open: growth in resident memory per session | 5 processes per configuration |
| `concurrent_setup` | One storm: N devices (1, 10, 25, 50, 100) start a session at the same moment | 10 (`lan`), 5 (`wan`) per configuration and N |
| `attacks` | One attack executed against a live server | 7 scenarios × 3 configurations |
| `handshake_packets` | One captured TCP packet of a session set-up | 1 session per configuration, `wan` and `wan-iw30` |
| `cwnd_after_setup` | TCP congestion window of the device's connection when the session is ready | 10 per configuration, `wan` and `wan-iw30` |

Rules applied in every timing experiment (`bench.py`):

- The server is a separate process; the gateway is the measuring process.
- **Session set-up and data transfer are measured by different experiments**, so a one-off handshake cost
  is never mixed into a per-message number.
- Configurations are visited in a shuffled order inside each repetition, so slow drift affects all equally.
- One unrecorded warm-up connection per configuration.
- `TCP_NODELAY` is set on both ends. Raw rows are written unfiltered; failed attempts are kept and counted.

Statistics (`analysis.py`): median as the central value, 25th-75th percentile as spread, 95th percentile
and `n` reported alongside. No outlier removal.

## 6. Attack scenarios

| Scenario | What the attacker does | Expected defence |
| --- | --- | --- |
| `tamper_in_transit` | On-path proxy flips one bit of an encrypted record | AES-GCM tag check in the record layer |
| `replay_tls_record` | On-path proxy delivers a captured record twice | TLS 1.3 record sequence number in the AEAD nonce |
| `replay_measurement` | A valid old record is submitted again in a new authenticated session | Server replay guard |
| `replay_measurement_unprotected` | Same, with the replay guard switched off (control) | None: the attack is expected to succeed |
| `impersonate_device` | Certificate naming `detector-01` from an untrusted CA | Certificate validation by the server |
| `impersonate_server` | Fake server with a certificate from an untrusted CA | Certificate validation by the device |
| `spoof_device_id` | Genuine `detector-02` labels its data as `detector-01` | Identity binding |

The on-path attacker (`proxy.py`) is a TCP relay that parses TLS record boundaries. It has no keys.

## 7. Limitations (state these in the paper)

- **One machine, emulated link.** Delay and loss come from `netem` on loopback, not from a real network.
  The Docker Desktop VM adds scheduling noise; CPU frequency scaling was not controlled.
- **Not security-level matched.** ML-KEM-768 / ML-DSA-65 (NIST category 3) are compared with X25519 /
  P-256 (about 128-bit classical security). They were chosen because they are the commonly deployed
  parameter sets.
- **"Hybrid" covers key establishment only.** Authentication in the hybrid configuration is classical.
- **Software on a laptop-class CPU**, not instrument hardware. Absolute compute times would be much larger
  on a microcontroller; no energy measurement.
- **Python endpoints.** Per-message latency and throughput include Python framing and JSON handling, which
  is identical across configurations but caps absolute throughput.
- **Synthetic traffic.** The many-devices experiment goes up to 100 devices only, with both ends on one
  machine and every simulated device using the same test certificate.
- **Replay guard assumes the device never reuses a sequence number**, including across restarts.
- **Out of scope:** side channels, compromised endpoints, denial of service, certificate revocation,
  correctness of OpenSSL's ML-KEM / ML-DSA implementations.
