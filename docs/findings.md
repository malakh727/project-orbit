# Findings

What the measurements of 5 December 2026 show, question by question. Every number is taken from
`results/processed/summary.md`, which is generated from the rows in `results/raw/`. Times are medians;
ranges are the 25th to 75th percentile. The method is in `docs/methodology.md`.

One machine (AMD Ryzen 7 4800H laptop, Docker Desktop VM), Python 3.15.2, OpenSSL 3.5.9, an emulated
link. Byte counts, round-trip counts and attack outcomes do not depend on the machine. Absolute times do.

## Short answer

1. The cost of post-quantum cryptography is in **setting up the session**, and it is mostly **size**: the
   post-quantum handshake is 12.7 times larger than the classical one, the hybrid one 1.9 times.
2. On a link with delay, that size becomes **two extra network round trips**: 257 ms against 157 ms on a
   50 ms link. The cause is TCP's initial window of 10 packets, not computation. Raising the window to 30
   packets brings post-quantum set-up to 161 ms.
3. **Hybrid costs almost nothing**: at most 0.6 ms more set-up time than classical on every link.
4. **After set-up there is no measurable difference**: per-message latency is the same in all three
   configurations at every measurement size, because all three protect data with the same AES-256-GCM.
5. All seven attack scenarios ended as predicted in all three configurations. TLS alone does **not** stop
   an old measurement being submitted again in a new session; the server's sequence check does.

## 1. Session establishment (RQ1)

### Size

| | Device → server | Server → device | Total | × classical |
| --- | --- | --- | --- | --- |
| Classical | 1,137 B | 1,355 B | 2,492 B | 1.0 |
| Post-quantum | 15,782 B | 15,899 B | 31,681 B | 12.7 |
| Hybrid | 2,313 B | 2,443 B | 4,756 B | 1.9 |

Figure: `results/figures/fig1_handshake_cost.png`.

Almost all of the post-quantum growth is authentication. With mutual authentication each side sends two
ML-DSA-65 certificates (11,105 B) and one handshake signature (3,309 B): 14.4 kB of the roughly 15.8 kB
in each direction. The matching ECDSA P-256 chain is 856 B. Key establishment adds little: an ML-KEM-768
key is 1,184 B and a ciphertext 1,088 B, which accounts for the growth of the hybrid handshake (1,176 B and
1,088 B).

### Compute

Processor time for one handshake, measured without any network (n = 300 per configuration):

| | Device | Server | × classical |
| --- | --- | --- | --- |
| Classical | 0.67 ms | 0.61 ms | 1.0 |
| Post-quantum | 2.04 ms (1.79–2.48) | 1.81 ms (1.54–2.29) | 3.0 |
| Hybrid | 0.79 ms | 0.68 ms | 1.2 / 1.1 |

Measured in isolation, ML-KEM-768 is no slower than X25519 (encapsulate 0.023 ms and decapsulate 0.033 ms,
against 0.032 ms for an X25519 agreement). ML-DSA-65 signing takes 0.23 ms against 0.03 ms for ECDSA, with
a wide spread (0.15–0.34 ms), which is expected because signing retries internally a varying number of
times. Verification is close: 0.085 ms against 0.065 ms.

The individual operations explain only part of the 1.3 ms difference per side. The rest was not broken
down. Handling certificates and messages that are thirteen times larger is the likely source, but this
testbed did not verify that.

### Time over a link

Time from the first TCP packet until the server has confirmed the device's identity. A new connection and
a full handshake every time. No connection failed in any configuration.

| Link | Classical | Post-quantum | Hybrid | n each |
| --- | --- | --- | --- | --- |
| Local | 3.1 ms | 6.1 ms | 3.2 ms | 100 |
| 50 ms round trip | 157.2 ms | 257.5 ms | 157.7 ms | 50 |
| 50 ms round trip, 1% loss | 157.4 ms | 257.5 ms | 157.8 ms | 150 |
| 50 ms round trip, initial window 30 | 157.2 ms | 160.9 ms | 157.8 ms | 50 |

Figure: `results/figures/fig2_session_setup.png`.

Classical and hybrid need three round trips. Post-quantum needs five. The packet capture in
`results/raw/handshake_packets.csv` shows why:

- The server's reply is 15,899 B, which is 12 packets. TCP may send 10 packets before it must wait for an
  acknowledgement (RFC 6928). Ten packets (13,934 B) leave at once; the last two (1,965 B) leave one round
  trip later.
- The device's reply is 14,389 B, 11 packets. Ten leave at once (13,872 B); the last one (517 B) leaves one
  round trip later.

Both directions overflow because authentication is mutual. With the initial window raised to 30 packets
on both ends, each reply leaves in one burst and the session is ready after 160.9 ms. The remaining
3.7 ms over classical is compute and transmission time. `results/figures/fig5_handshake_timeline.png`
draws the four captured set-ups side by side.

## 2. Data transfer inside a session (RQ2)

### Latency of one acknowledged measurement

| Link | Size | Classical | Post-quantum | Hybrid |
| --- | --- | --- | --- | --- |
| Local | 256 B | 0.14 ms | 0.14 ms | 0.14 ms |
| Local | 4 kB | 0.16 ms | 0.17 ms | 0.15 ms |
| Local | 64 kB | 0.51 ms | 0.51 ms | 0.48 ms |
| 50 ms round trip | 256 B | 51.33 ms | 51.26 ms | 51.26 ms |
| 50 ms round trip | 4 kB | 51.21 ms | 51.18 ms | 51.15 ms |
| 50 ms round trip | 64 kB | 51.70 ms | 51.61 ms | 51.65 ms |
| 50 ms, 1% loss | 256 B | 51.41 ms | 51.39 ms | 51.43 ms |
| 50 ms, 1% loss | 4 kB | 51.35 ms | 51.27 ms | 51.33 ms |
| 50 ms, 1% loss | 64 kB | 102.93 ms | 102.35 ms | 102.63 ms |

n = 600 per cell on the local link, 300 on the others. Figure: `results/figures/fig3_latency.png`.

The differences between configurations are far smaller than the spread within each one. This is the
expected result: once the session exists, every configuration protects data with the same AES-256-GCM
keys of the same length. Measured on its own, AES-256-GCM encrypts a 4 kB measurement in 6.8 µs and
decrypts it in 6.7 µs (3.9 and 3.6 µs for 256 B; 48.7 and 49.0 µs for 64 kB; n = 300), so the cipher is a
small part of the 0.16 ms a 4 kB measurement takes on the local link. On the lossy link a 64 kB measurement takes two round trips instead of one in
all three configurations, which is a property of the link, not of the cryptography.

### Bulk throughput

Figure: `results/figures/fig4_throughput.png`. The results do not show a throughput penalty for
post-quantum or hybrid, but they need care:

- **Local link** (n = 20): 151.5 / 151.9 / 153.3 Mbit/s at 256 B. At 4 kB and 64 kB the medians differ by up
  to 14% but in no consistent direction (hybrid lowest at 4 kB, post-quantum lowest at 64 kB) and the
  ranges are wide (post-quantum at 64 kB: 1,198–3,275 Mbit/s). This is run-to-run variation on a shared
  laptop processor.
- **50 ms link** (n = 10): post-quantum is slightly *faster* at 4 kB (40.6 Mbit/s against 36.0 classical).
  The 2 MiB transfer takes about one round trip less. The reason is TCP, not cryptography: when the session
  becomes ready, the post-quantum connection already has a congestion window of 20 packets and the
  classical one 10 (`results/raw/cwnd_after_setup.csv`, identical in all 10 repetitions), because the large
  handshake has already opened the window. Hybrid lies between the two (39.3 Mbit/s) with a window of 10,
  which the window does not explain; with 10 repetitions no conclusion is drawn from it.
- **Lossy link** (n = 10): 4.5 to 13.7 Mbit/s with ranges that overlap in every cell. Loss decides the
  result, and ten repetitions cannot separate the configurations.

## 3. Workload and network conditions (RQ3)

**Session length decides whether the set-up cost matters.** Extra total time of a post-quantum session
compared with a classical one, for N acknowledged 4 kB measurements:

| Link | N = 1 | N = 10 | N = 100 | N = 1000 |
| --- | --- | --- | --- | --- |
| Local | +89.5% | +62.6% | +15.6% | +1.8% |
| 50 ms round trip | +48.1% | +15.0% | +1.9% | +0.2% |

Hybrid is at most +3.1% (local link, one measurement) and at most +0.2% on the 50 ms link. An instrument
that reconnects for every reading pays the full penalty every time; one that keeps its session open pays
it once.

**Link delay** turns the size difference into time: 3 ms on the local link, 100 ms on the 50 ms link.

**Measurement size** does not change the comparison at any of the three sizes tested.

**Packet loss of 1%** does not change the medians. It adds a tail that looks alike in all three: the
slowest set-ups took 1.2 to 1.3 s in every configuration. The share of set-ups slower than 1.25 times the
median was 8% classical, 10% post-quantum and 4% hybrid. With 150 attempts each, the uncertainty on these
shares is about ±4 percentage points, so this experiment **cannot say** whether the larger post-quantum
handshake suffers more from loss. Higher loss rates were not tested.

**Memory.** Keeping a session open costs 70 kB classical, 200 kB post-quantum and 89 kB hybrid, both ends
together, in this Python and OpenSSL stack (500 open sessions, n = 5 processes).

**Many devices at once.** N devices start a new session at the same moment, as after a power cut. Time
until every one of them has a ready session (`results/figures/fig6_concurrent_setup.png`; n = 10 storms
per point on the local link, 5 on the 50 ms link; no connection failed):

| Devices | Local: classical | Local: post-quantum | Local: hybrid | 50 ms: classical | 50 ms: post-quantum | 50 ms: hybrid |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2.3 ms | 4.6 ms | 2.7 ms | 157.1 ms | 257.2 ms | 157.7 ms |
| 10 | 6.1 ms | 12.9 ms | 5.6 ms | 162.9 ms | 263.0 ms | 164.1 ms |
| 25 | 15.6 ms | 41.7 ms | 16.0 ms | 172.4 ms | 275.4 ms | 172.0 ms |
| 50 | 40.8 ms | 69.1 ms | 37.5 ms | 191.9 ms | 299.5 ms | 192.6 ms |
| 100 | 69.2 ms | 116.6 ms | 70.8 ms | 205.1 ms | 321.7 ms | 206.9 ms |

Post-quantum takes about 1.7 times as long as classical for 100 devices on the local link, where compute
decides. On the 50 ms link the gap stays near the two extra round trips (about 100 to 117 ms) at every
size. Hybrid follows classical throughout. Both ends run on one laptop and all simulated devices share one
test certificate, so these are relative figures, not the capacity of a real server.

**Not tested:** the sending rate was not varied on its own, and no more than 100 devices were tried.

## 4. Security properties (RQ4)

Each scenario was run against a live server once per configuration: 21 runs, all as predicted
(`results/raw/attacks.csv`).

| Attack | Outcome in all three | What stopped it |
| --- | --- | --- |
| Measurement modified in transit | Blocked | AES-256-GCM record authentication |
| Encrypted record re-sent on the wire | Blocked | TLS record sequence number |
| Old measurement resubmitted in a new session | Blocked | Server's per-device sequence check |
| The same, with the server check switched off (control) | **Succeeded** | Nothing: TLS gives no freshness across sessions |
| Device certificate from an untrusted authority | Blocked | Certificate validation by the server |
| Fake acquisition server | Blocked | Certificate validation by the device |
| Authenticated device claims another device's ID | Blocked | Identity taken from the certificate, not from the data |

The control run is the important one. It shows that the replay protection comes from the application
check and would be missing without it.

What these tests show and what they do not:

- They show that each defence is present and working in each configuration. They are functional tests,
  not proofs.
- They do **not** show resistance to a quantum computer. That is a property of the algorithms and cannot
  be tested here. The difference between the configurations on this point is by analysis: classical is
  exposed to "record now, decrypt later"; hybrid protects the session keys as long as either X25519 or
  ML-KEM holds, but its certificates are still classical; post-quantum replaces both.
- Side channels, compromised devices, denial of service and certificate revocation were out of scope.

## 5. The hypotheses written down before the experiments

| Hypothesis from the plan | Result |
| --- | --- |
| Post-quantum and hybrid add communication overhead | **Supported** for set-up: 12.7× and 1.9× the classical handshake bytes |
| The overhead shows in session establishment more than in data transfer | **Supported**: +100 ms set-up on the 50 ms link, no measurable difference per message |
| The impact varies with payload size, sending frequency and network conditions | **Partly.** It varies strongly with link delay, session length and TCP's initial window. It does not vary with payload size. The effect of 1% loss is inconclusive |
| Authenticated encryption and authentication reject tampering; replay needs extra handling | **Supported**, including the control run |

## 6. How this relates to published work

These results confirm known effects on the final standards. They are not new discoveries. Details and
sources are in `docs/literature-verified.md`.

- Sikeridis et al. (NDSS 2020) showed that a certificate chain larger than TCP's initial window costs an
  extra round trip. Here both directions overflow because authentication is mutual, so the cost is two.
- Kampanakis and Childs-Klein (MADWeb 2024) showed that the relative slowdown shrinks as a connection
  carries more data. They simulated ML-DSA certificates with enlarged RSA ones and did not test mutual
  authentication. Section 3 shows the same shrinking with real ML-DSA-65 certificates on both sides.
- Paquin et al. (PQCrypto 2020) found that on links with at most 1% loss the median handshake time is
  governed by computation rather than size, and that loss starts to matter above 3–5%. Here 1% loss also
  left the medians unchanged. Unlike their result, size did govern the median on the 50 ms link. They
  tested earlier, smaller parameter sets with server authentication only.
- Doynov et al. (IEEE CSCN 2026) report about 2.9 times the classical processor cost for mutual TLS with
  ML-DSA-65 on OpenSSL. This testbed measures 3.0 times. Only the abstract of that paper was read, and it
  is the closest existing work.

What this project adds is narrower: one controlled comparison of the three configurations with mutual
authentication on the standardised algorithms in stock OpenSSL, set-up and steady state measured
separately, a packet-level explanation of the extra round trips with a measured fix, and attack tests
with a control, all for instrument-to-server traffic.

## 7. What these results cannot tell you

- **Performance on real instrument hardware.** A microcontroller would be orders of magnitude slower and
  short of memory. Sizes and round-trip counts carry over; compute times here are optimistic.
- **Behaviour on a real network.** Delay and loss were emulated on one machine.
- **Whether the configurations are equally strong.** ML-KEM-768 and ML-DSA-65 are NIST category 3; X25519
  and P-256 are about 128-bit classical. This compares what is deployed, not equal strengths.
- **More than 100 devices at once**, energy use, and loss rates above 1%.

The full list of limitations is in `docs/methodology.md`, section 7.
