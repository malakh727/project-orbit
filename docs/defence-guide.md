# Understanding and defending the project

For the project owner. The code was written with AI assistance; this guide is the shortest path to being
able to explain every part of it yourself. Numbers quoted here come from `results/processed/summary.md`.

## 1. Reading order (about 2.5 hours)

| Step | Read / run | Minutes | What to take from it |
| --- | --- | --- | --- |
| 1 | `README.md`, `docs/feasibility.md` | 15 | What exists, and why it runs only in the container |
| 2 | `docs/methodology.md` | 20 | The design and every measurement rule |
| 3 | `./run.sh demo` | 10 | The whole story live: session, measurements, seven attacks |
| 4 | `orbit/configs.py`, `orbit/channel.py` | 20 | A configuration is two choices: key-exchange group and certificate type. Everything else is identical |
| 5 | `orbit/pki.py` | 10 | Root CA → issuing CA → server/devices, plus a rogue hierarchy |
| 6 | `orbit/instrument.py`, `orbit/framing.py`, `orbit/replay.py` | 15 | Record format, message framing, the replay rule (10 lines) |
| 7 | `orbit/server.py`, `orbit/gateway.py` | 25 | The three server checks in `_judge`; why the gateway waits for READY |
| 8 | `orbit/proxy.py`, `orbit/attacks.py` | 20 | How the attacker modifies and re-sends records without any key |
| 9 | `orbit/netem.py`, `./run.sh trace` | 15 | Why loopback is forced to MTU 1500; the packet timeline of one handshake |
| 10 | `orbit/bench.py`, `orbit/analysis.py` | 25 | One row per observation; median and quartiles; nothing filtered |
| 11 | `docs/findings.md`, `results/figures/` | 15 | What the measurements show |

The tests in `tests/` read as a specification. `tests/test_channel.py` and `tests/test_attacks.py` are the
two worth reading in full.

## 2. Ten statements you should be able to make without notes

1. All three configurations are standard TLS 1.3 from OpenSSL 3.5 with mutual authentication and
   AES-256-GCM. They differ only in the key-exchange group and the certificate signature algorithm.
2. I did not implement any cryptographic algorithm or any hybrid combiner. I built the testbed, the
   application protocol on top of TLS, the attack scenarios and the measurements.
3. ML-KEM establishes a shared secret; ML-DSA proves identity; AES-GCM protects the data. One does not
   replace another.
4. The post-quantum handshake is about 13 times larger than the classical one (31.7 kB against 2.5 kB),
   and almost all of that is authentication: each ML-DSA-65 certificate is about 5.6 kB.
5. The hybrid handshake is about twice the classical size and costs almost no extra time, because it
   adds only the ML-KEM key share and ciphertext and keeps ECDSA certificates.
6. On a 50 ms round-trip link the post-quantum session takes 100 ms longer to set up. That is two extra
   network round trips, caused by TCP's initial window of 10 packets, not by computation.
7. Raising the initial window to 30 packets removes almost all of that penalty.
8. Compute cost is small on this hardware: about 2 ms per side for a post-quantum handshake against
   0.7 ms classical.
9. TLS stops tampering and on-the-wire replay. It does not stop a valid old measurement being submitted
   again in a new session; the server's sequence-number check does, and the control run proves it.
10. The results come from one laptop with an emulated link and software endpoints. Byte counts and
    round-trip counts transfer to other hardware; absolute compute times do not.

## 3. Questions an examiner may ask

**Why is the post-quantum handshake so much larger?**
An ML-DSA-65 public key is 1,952 bytes and a signature 3,309 bytes, against 65 and about 72 for ECDSA
P-256. With mutual authentication each side sends two certificates and one handshake signature, about
14.4 kB per direction. ML-KEM-768 adds only 1,184 bytes one way and 1,088 the other.

**Why exactly 100 ms more on the 50 ms link?**
TCP may send 10 packets (about 14.5 kB) before it must wait for acknowledgements (RFC 6928). The server's
flight is 15.9 kB and needs 12 packets. The device's reply is 14.4 kB and leaves in 11 packets because not
all of them are full. Each therefore waits one round trip. `results/raw/handshake_packets.csv` shows it
packet by packet, and the `wan-iw30` profile shows the penalty disappearing.

**Why is post-quantum bulk transfer slightly faster on the 50 ms link? Is the cipher faster?**
No. The cipher is the same AES-256-GCM in all three. TCP starts every connection with a window of 10
packets and opens it as data is acknowledged. The large post-quantum handshake has already opened it to 20
packets by the time the session is ready (`results/raw/cwnd_after_setup.csv`), so the bulk transfer that
follows needs about one round trip less. It is a side effect of the transport, not a benefit of the
algorithms.

**Why is hybrid almost free, and what does it protect?**
It adds one lattice key share to a normal X25519 exchange, which still fits in the initial window. It
protects confidentiality against "record now, decrypt later": the session key is safe if either X25519
or ML-KEM holds. Authentication stays classical, which is acceptable for now because a signature only has
to resist attackers at the moment of the handshake; it cannot be broken retroactively.

**Why not a hybrid signature too?**
OpenSSL 3.5 has no composite signature for TLS. Inventing one would violate the project's rule against
home-made constructions. This is stated as a limitation.

**Why is AES-256-GCM kept in the post-quantum configuration?**
Shor's algorithm breaks RSA and elliptic curves but not symmetric ciphers. Grover's algorithm at most
halves the effective key length, so AES-256 keeps about 128-bit security.

**What are ML-KEM and ML-DSA based on?**
Lattice problems: ML-KEM on Module Learning With Errors, ML-DSA on Module-LWE and Module Short Integer
Solution. KEM flow: the receiver publishes an encapsulation key; the sender encapsulates, producing a
ciphertext and a secret; the receiver decapsulates the same secret.

**Why does TLS not prevent replay across sessions?**
TLS numbers the records of one connection and mixes that number into the AES-GCM nonce, so a record
copied within the connection fails authentication. A new connection has new keys and starts counting
again. If a valid sender submits an old measurement again, every TLS check passes. Freshness of the
*measurement* has to be checked by the application.

**How do you know the tampering test is real and not staged?**
The proxy has no keys. It flips one bit in an encrypted record in transit; the server's OpenSSL rejects
the record and sends a `bad_record_mac` alert, and the measurement never reaches the application. The
same code path serves normal traffic. Tests in `tests/test_channel.py` were checked by removing each
protection and confirming the test then fails.

**Why the median and not the mean?**
On a lossy link a single lost packet costs a retransmission timeout of 200 ms to more than a second.
A few such cases drag the mean far from the typical value; the median and the share of slow attempts
describe the distribution honestly.

**Why these parameter sets? Are the configurations equally strong?**
ML-KEM-768 and ML-DSA-65 are NIST category 3, and X25519MLKEM768 is the hybrid group deployed in practice.
X25519 and P-256 are about 128-bit classical. They are not security-level matched; this is a stated
limitation and a comparison of what is deployed rather than of equal strengths.

**How is a device's identity bound to its data?**
The server takes the device name from the certificate that authenticated the session and rejects any
record whose `device_id` differs. A certificate from an untrusted CA never gets a session at all.

**What would change on a real instrument?**
Compute times grow by orders of magnitude on a microcontroller and memory becomes a constraint. Message
sizes and round-trip counts stay the same, so the network findings carry over; the compute findings are
optimistic.

**What is new here compared with the literature?**
The headline results (overhead concentrated in the handshake, small on clean links) are already
established; see `docs/literature-verified.md`. This project is a controlled three-way comparison with
mutual authentication on the standardised algorithms, with set-up and steady state measured separately,
a packet-level explanation and mitigation of the extra round trips, and attack tests with a control,
framed for instrument-to-server traffic. It is a confirmation and a reproducible testbed, not a discovery.
