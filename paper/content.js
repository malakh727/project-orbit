// Text of the research paper, in document order. Rendered to Word by build_paper.js.
//
// Inline markup:  **bold**  *italic*  `code`  ^{superscript}  _{subscript}
//                 [@key] or [@key1;@key2] = citation (numbered in order of first use)
//                 {{text}} = something the author still has to fill in (highlighted in the document)
//
// Every measured number below is taken from results/processed/summary.md.

const title = "Post-Quantum and Hybrid TLS 1.3 for Scientific Data Acquisition: " +
  "Cost, Scalability and Attack Resistance of a Mutually Authenticated Link";

const authorLines = [
  "Malak Hasan Mansour",
  "Advanced Cryptographic Systems  ·  Major Research Project, Track D  ·  December 2026",
];

const abstract =
  "Measurements sent by scientific instruments can stay valuable for longer than today's public-key cryptography " +
  "is expected to stay secure, so traffic recorded now may be decrypted once a large quantum computer exists. " +
  "This paper evaluates what it costs to protect an instrument-to-server link with the NIST post-quantum " +
  "standards ML-KEM-768 and ML-DSA-65. A reproducible testbed sends simulated measurements over mutually " +
  "authenticated TLS 1.3 in three configurations (classical, hybrid and fully post-quantum), using only the " +
  "standard algorithms of OpenSSL 3.5 plus two application-level checks that TLS does not provide. The " +
  "post-quantum handshake is 12.7 times larger than the classical one. On a link with a 50 ms round trip it needs " +
  "two extra round trips (257 ms against 157 ms), because both certificate flights exceed TCP's initial window; " +
  "raising that window to 30 segments brings it to 161 ms. The hybrid configuration adds at most 0.6 ms to " +
  "session set-up, and after set-up the latency is the same in all three. Seven attack scenarios, " +
  "including a control, ended as predicted in every configuration. The results support hybrid key establishment " +
  "now, and transport tuning before post-quantum authentication.";

const keywords = "post-quantum cryptography, ML-KEM, ML-DSA, hybrid key exchange, TLS 1.3, mutual authentication, " +
  "data acquisition";

const blocks = [
  // ------------------------------------------------------------------ 1
  { h1: "1. Introduction" },
  { p: "Public-key cryptography protects almost every network link in use today. Its security rests on the hardness " +
       "of factoring and of discrete logarithms, and Shor's algorithm solves both in polynomial time on a " +
       "sufficiently large quantum computer [@shor]. No such computer exists yet. For long-lived data the threat " +
       "is practical already, because an attacker can record encrypted traffic today and decrypt it later " +
       "[@mosca]." },
  { p: "In August 2024 NIST published the replacements, ML-KEM for key establishment [@fips203] and " +
       "ML-DSA for digital signatures [@fips204]. TLS 1.3 [@rfc9846] can combine a classical and a post-quantum key " +
       "exchange in one hybrid group [@rfc9954;@rfc10024], and OpenSSL has shipped these algorithms since version " +
       "3.5 [@openssl35]." },
  { p: "Scientific data acquisition is one setting where the question matters and few measurements exist. Instruments " +
       "such as detectors, telescopes and sensor arrays send measurements to an acquisition server, often over " +
       "long links. The origin and integrity of every record matter for the validity of the science, the data can " +
       "stay sensitive for years, and both ends are machines that must authenticate each other. Adoption is still " +
       "low. A 2024 study of a national supercomputing centre found no post-quantum cryptography in its TLS traffic " +
       "[@sowa]." },
  { p: "This paper asks what it costs to protect such a link with the new standards, and where the cost is paid. " +
       "Its contributions are:" },
  { bullets: [
    "A secure acquisition channel: mutually authenticated TLS 1.3 with standard algorithms only, plus identity " +
      "binding and cross-session replay protection, which TLS does not provide.",
    "A reproducible testbed that runs the channel in three configurations (classical, hybrid, fully post-quantum) " +
      "that differ only in the key-exchange group and the certificate algorithm.",
    "Measurements that separate session set-up from data transfer and cover link delay, packet loss, session " +
      "length and up to 100 devices connecting at once, with a packet-level explanation of the main penalty and a " +
      "measured remedy.",
    "Seven attack scenarios run against the live system in every configuration, including a control.",
  ] },
  { p: "The effects reported here have been observed before in web settings (Section 3). What this paper adds is " +
       "a controlled confirmation on the final standards, for an instrument-style workload with mutual " +
       "authentication." },

  // ------------------------------------------------------------------ 2
  { h1: "2. Problem Statement" },
  { p: "An operator of an acquisition link who wants protection against a future quantum computer faces three " +
       "practical problems." },
  { numbered: [
    "**Size.** An ML-DSA-65 signature is 3,309 bytes and its public key 1,952 bytes, against about 72 and 65 bytes " +
      "for ECDSA P-256. With mutual authentication both sides send certificate chains, so the growth is paid twice.",
    "**Unknown cost for this traffic pattern.** Published measurements mostly concern web traffic with " +
      "server-only authentication. On an instrument link both ends authenticate, records are small and frequent, " +
      "sessions may be long-lived or re-established after every outage, and many devices may reconnect at once.",
    "**Threats that the channel alone does not cover.** TLS does not stop a valid old measurement from being " +
      "submitted again in a new session, nor an authenticated device from labelling its data with another " +
      "device's name.",
  ] },
  { p: "The paper answers four questions. RQ1: how do the three configurations compare in session establishment? " +
       "RQ2: how does the configuration affect the transfer of measurements? RQ3: how do link conditions, session " +
       "length and the number of devices change the trade-off? RQ4: which attacks does the design stop, and what " +
       "remains open?" },

  // ------------------------------------------------------------------ 3
  { h1: "3. Literature Review" },
  { p: "**Post-quantum TLS performance.** Paquin et al. [@paquin] emulated links with different delays and loss " +
       "rates and found that with at most 1% loss the median handshake time is governed by computation, while loss " +
       "above 3–5% penalises algorithms whose messages span many packets. Sikeridis et al. [@sikeridis] showed that " +
       "a certificate chain larger than TCP's initial congestion window costs an extra round trip. Kampanakis and " +
       "Childs-Klein [@kampanakis] showed that the relative slowdown shrinks as a connection carries more data; " +
       "their ML-DSA chains were simulated with enlarged RSA certificates, and mutual authentication was not " +
       "tested. Souvatzidaki and Limniotis [@souvatzidaki] measured classical, post-quantum and hybrid key exchange " +
       "under loss of up to 12%, without varying delay. Two 2026 studies use the standardised algorithms in recent " +
       "OpenSSL: Dubetskyy and Cano [@dubetskyy] report a hybrid overhead of about 1% in time to first byte, and " +
       "Doynov et al. [@doynov] deploy mutual TLS with ML-DSA-65 certificates on both peers and report about 2.9 " +
       "times the classical processor cost." },
  { p: "**Constrained and industrial systems.** Bürstinghaus-Steinbach et al. [@burstinghaus] integrated Kyber and " +
       "SPHINCS+ into TLS 1.2 on embedded boards and found the server handshake dominated by SPHINCS+ signing. " +
       "Paul et al. [@paul] integrated post-quantum algorithms into the OPC UA handshake on Raspberry Pi devices; " +
       "their post-quantum variant was faster than the baseline because the baseline was RSA-2048. Iqbal et al. " +
       "[@iqbal] report that for IoT telemetry on an ESP32 client the overhead is concentrated in the handshake." },
  { p: "**Scientific infrastructure.** Sowa et al. [@sowa] measured adoption only. At a supercomputing centre, " +
       "0.029% of SSH connections used a post-quantum key exchange and no TLS connection did." },
  { p: "**Research gap.** Table 1 summarises the closest studies. To the author's knowledge, no single published " +
       "study combines the three configurations with mutual authentication on the standardised algorithms, " +
       "reports session set-up and data transfer separately, explains the extra round trips at packet level and " +
       "measures a remedy, and tests attacks on the same system. The closest, Doynov et al. [@doynov], studies " +
       "mutual TLS with the same algorithms from an operational angle; its abstract reports handshake time on a " +
       "loopback link only. None addresses scientific instruments." },
  { table: {
    caption: "Closest related work and its limits for the question of this paper",
    widths: [1500, 1900, 1900, 760, 1150, 2150],
    head: ["Study", "Protocol and setting", "Post-quantum algorithms", "Mutual auth.", "Network varied",
           "Limit for this question"],
    rows: [
      ["Paquin et al. [@paquin]", "TLS 1.3, web; emulated link", "Round-2 candidates, level 1", "No", "Delay, loss",
       "Pre-standard algorithms; server authentication only"],
      ["Sikeridis et al. [@sikeridis]", "TLS 1.3, web; Internet paths", "Round-2 signatures; classical key exchange",
       "No", "Real paths", "Signatures only; pre-standard algorithms"],
      ["Kampanakis and Childs-Klein [@kampanakis]", "TLS 1.3, web and cloud; emulated link",
       "ML-KEM-768 hybrid; ML-DSA simulated by enlarged RSA chains", "No", "Delay, loss, bandwidth",
       "No real ML-DSA certificates; data sent by the server only"],
      ["Doynov et al. [@doynov]", "Mutual TLS 1.3 gateway; OpenSSL 3.6", "X25519MLKEM768, ML-DSA-65", "Yes",
       "Loopback reported", "Operational focus; loopback timing"],
      ["Paul et al. [@paul]", "OPC UA; Raspberry Pi, local network", "Kyber, Dilithium, Falcon (pre-standard)", "Yes",
       "No", "Not TLS; RSA-2048 baseline"],
      ["**This work**", "Mutual TLS 1.3; instrument records", "ML-KEM-768, ML-DSA-65, X25519MLKEM768", "Yes",
       "Delay, loss, initial window", "One machine; emulated link"],
    ],
    note: "The entry for Doynov et al. [@doynov] is based on the abstract of that paper.",
  } },

  // ------------------------------------------------------------------ 4
  { h1: "4. Proposed Solution" },
  { p: "The proposed solution is a secure acquisition channel, called ORBIT, and a staged way of moving it to " +
       "post-quantum cryptography. It contains no new cryptographic algorithm, by design. Every primitive is a " +
       "standard one from an established library. Fig. 1 shows the system. A gateway at the instrument opens one " +
       "TLS 1.3 session to the acquisition server and sends numbered measurement records. The design has four " +
       "parts." },
  { figure: { file: "paper/figures/architecture.png", widthIn: 6.3,
              caption: "The ORBIT acquisition channel and where each protection sits." } },
  { numbered: [
    "**A fixed, mutually authenticated TLS 1.3 channel.** Only TLS 1.3 with the single cipher suite " +
      "TLS_AES_256_GCM_SHA384 and exactly one key-exchange group is enabled, so an attacker has nothing to downgrade to. " +
      "The server requires a device certificate, and the device verifies the server's certificate and name. " +
      "Certificates come from a two-level hierarchy (root authority, issuing authority, devices and server).",
    "**Identity binding.** The server takes the device name from the certificate that authenticated the session " +
      "and rejects any record whose `device_id` field differs.",
    "**Freshness across sessions.** Each device numbers its measurements. The server accepts a record only if its " +
      "number is higher than every number already accepted from that device, and keeps this state between " +
      "sessions.",
    "**Three interchangeable configurations** (Table 2). They differ only in the key-exchange group and the " +
      "certificate algorithm, so any difference in the measurements is caused by those two choices.",
  ] },
  { table: {
    caption: "The three configurations of the channel",
    widths: [1500, 1900, 2200, 1560, 2200],
    head: ["Configuration", "Key establishment", "Authentication (both directions)", "Record protection", "Role in this paper"],
    rows: [
      ["Classical", "X25519", "ECDSA P-256 certificates", "AES-256-GCM", "Existing approach: today's practice"],
      ["Post-quantum", "ML-KEM-768", "ML-DSA-65 certificates", "AES-256-GCM", "Existing approach: full replacement"],
      ["Hybrid", "X25519MLKEM768", "ECDSA P-256 certificates", "AES-256-GCM", "Proposed first stage"],
    ],
  } },
  { p: "**Staged migration.** The proposal has two stages. Stage 1 switches key establishment to the hybrid " +
       "group, which protects recorded traffic against later decryption as long as either X25519 or ML-KEM " +
       "remains secure. The hybrid group is already offered by default in OpenSSL 3.5 [@openssl35]; the " +
       "contribution here is its evaluation for this setting and the staged plan. Stage 2 replaces the " +
       "certificates with ML-DSA ones, together with two transport measures that the measurements show to be " +
       "necessary: keep sessions open instead of reconnecting for every reading, and raise TCP's initial window " +
       "so that a certificate flight leaves in one burst. Stage 1 was tested directly. Stage 2 was approximated " +
       "by the fully post-quantum configuration, which uses the same certificates but ML-KEM-768 alone for key " +
       "establishment. The exact combination of hybrid key establishment and ML-DSA certificates was not " +
       "measured. In the terms of the project brief this is a novel application (standard post-quantum " +
       "cryptography deployed and evaluated for instrument data acquisition) combined with problem solving (the " +
       "extra round trips of post-quantum mutual authentication are traced to their cause and removed on the " +
       "tested link)." },

  { h1: "5. Methodology" },
  { h2: "5.1 Cryptographic foundations" },
  { p: "**Classical key establishment.** In X25519 the two sides exchange *a*·*G* and *b*·*G* for secret scalars " +
       "*a* and *b* and a fixed curve point *G*, and both compute *K* = *a*·(*b*·*G*) = *b*·(*a*·*G*). Recovering " +
       "*a* from *a*·*G* is the elliptic-curve discrete logarithm problem, which Shor's algorithm solves [@shor]." },
  { p: "**ML-KEM-768** [@fips203] is based on the Module Learning With Errors problem over the ring " +
       "*R*_{q} = Z_{q}[*X*]/(*X*^{256} + 1) with *q* = 3329. The private key is a vector **s** of three small " +
       "polynomials, and the public key is the pair (**A**, **t**) with" },
  { eq: "**t** = **A**·**s** + **e**", number: 1 },
  { p: "where **A** is a public 3 × 3 matrix over *R*_{q} and **e** is a small error vector. Finding **s** from " +
       "(**A**, **t**) is believed to be hard for quantum computers as well. To encapsulate, the sender picks small " +
       "**r**, **e**_{1} and *e*_{2} and encodes a random message *m*:" },
  { eq: "**u** = **A**^{T}·**r** + **e**_{1},        *v* = **t**^{T}·**r** + *e*_{2} + ⌈*q*/2⌋·*m*", number: 2 },
  { p: "The receiver computes *v* − **s**^{T}·**u**, which equals ⌈*q*/2⌋·*m* plus a small error, and rounds to " +
       "recover *m*. The 32-byte shared secret is derived by hashing *m* with a hash of the public key, and a " +
       "re-encryption check protects against chosen-ciphertext attacks." },
  { p: "**ML-DSA-65** [@fips204] is a signature scheme of the Fiat–Shamir-with-aborts type over a similar ring with " +
       "*q* = 8,380,417. The public key contains **t** = **A**·**s**_{1} + **s**_{2}. The signer commits to a random " +
       "masking vector **y**, derives a challenge *c* from the message and the commitment, and outputs " +
       "**z** = **y** + *c*·**s**_{1} only if **z** stays within a bound that hides **s**_{1}; otherwise it starts " +
       "again. This retry loop is why signing time varies (Section 6.1)." },
  { p: "**Hybrid key establishment.** With the group X25519MLKEM768 both exchanges run in the same handshake " +
       "messages, and the TLS key schedule receives the concatenation of the two secrets [@rfc10024]:" },
  { eq: "*K* = *K*_{ML-KEM} ‖ *K*_{X25519}", number: 3 },
  { p: "The session keys are derived from *K*, with the aim that they stay secret as long as at least one of the " +
       "two exchanges remains unbroken [@rfc9954]. **Record protection** is AES-256-GCM [@sp80038d] in all three " +
       "configurations. Each record is encrypted under a nonce that includes the record's sequence number and " +
       "carries a 16-byte tag, so a modified, reordered or repeated record fails the tag check [@rfc9846]." },

  { h2: "5.2 Cost model" },
  { p: "A new session needs three round trips: one for TCP, one for the hello messages and the server's flight, " +
       "and one for the device's flight and the server's confirmation. TCP may send only *W* packets, 10 by " +
       "default [@rfc6928], before it must wait for an acknowledgement, so a flight that needs more than *W* " +
       "packets costs one more round trip:" },
  { eq: "*T*_{setup} ≈ (3 + *x*_{s} + *x*_{d})·RTT + *T*_{compute}", number: 4 },
  { p: "where *x*_{s} (server) and *x*_{d} (device) are 1 if that side's flight needs more than *W* packets and 0 " +
       "otherwise. A session that sends *N* measurements, each taking *T*_{msg}, lasts *T*_{setup} + " +
       "*N*·*T*_{msg}, so the set-up penalty relative to the classical configuration shrinks with session length:" },
  { eq: "overhead(*N*) = Δ*T*_{setup} / (*T*_{setup, classical} + *N*·*T*_{msg})", number: 5 },

  { h2: "5.3 Implementation and experiments" },
  { p: "The testbed is written in Python 3.15 on OpenSSL 3.5.9 and runs in one Docker container, so that it can be " +
       "reproduced exactly. Python's `ssl` module selects the key-exchange group and reports the negotiated " +
       "algorithms; no cryptography is implemented by hand. Measurement records are JSON objects padded to 256 B, " +
       "4 kB or 64 kB. The server confirms the session after it has verified the device certificate and " +
       "acknowledges every measurement (Fig. 2). Session resumption is disabled, so every connection is a full " +
       "handshake. As an example, the record `{\"device_id\":\"detector-01\",…}` (256 bytes) leaves the device " +
       "in the post-quantum configuration as one 278-byte TLS record " +
       "that starts `17 03 03 01 11 d5 a7 d9 8b …` and ends with a 16-byte authentication tag. No part of the " +
       "record is readable in it, and the server decrypts it to the identical 256 bytes. The source code, the raw " +
       "results and this example in full are in the public repository at " +
       "https://github.com/malakh727/project-orbit on GitHub." },
  { figure: { file: "paper/figures/server_checks.png", widthIn: 6.5,
              caption: "What the server does with a connection and with each record. After a rejected record the " +
                       "session stays open." } },
  { p: "**Emulated link.** Both ends talk over the container's loopback interface, shaped with the Linux `netem` " +
       "queueing discipline and limited to 1,500-byte packets. Without that limit a 16 kB flight would travel as " +
       "a single packet and the effect under study would disappear. Four link profiles are used: local (no added delay), " +
       "50 ms round trip, 50 ms round trip with 1% random loss, and 50 ms round trip with the initial window raised " +
       "to 30 segments." },
  { p: "**Measurement rules.** The server runs as a separate process. Set-up and data transfer are measured by " +
       "different experiments, and configurations are visited in shuffled order. Results are medians with the " +
       "25th to 75th percentile range and the number of observations *n*; nothing is filtered, and failed attempts " +
       "are counted. The machine is a laptop with an AMD Ryzen 7 4800H processor." },
  { table: {
    caption: "Experiments",
    widths: [1700, 4160, 3500],
    head: ["Experiment", "One observation is", "Repetitions per configuration"],
    rows: [
      ["Handshake cost", "One handshake in memory: bytes each way, processor time per side", "300"],
      ["Session set-up", "One new TCP connection and full handshake over the link",
       "100 local; 50 at 50 ms; 150 with loss; 50 with window 30"],
      ["Latency, throughput", "One acknowledged measurement, or one bulk transfer, in an open session",
       "300 to 600 measurements, 10 to 20 transfers, per size and link"],
      ["Many devices", "N = 1, 10, 25, 50 or 100 devices start a session at the same moment",
       "10 local; 5 at 50 ms; per N"],
      ["Algorithms, memory", "One cryptographic operation on its own; a process that keeps 500 sessions open",
       "300 per operation; 5 processes"],
      ["Packet capture, attacks", "Every TCP packet of one session set-up; one attack against a live server",
       "1 capture per link; 7 attack scenarios"],
    ],
  } },

  { h1: "6. Experimental Results" },
  { h2: "6.1 Handshake size and computation" },
  { p: "The cost of one handshake was first measured without any network (medians of 300 handshakes). The " +
       "post-quantum handshake carries 31,681 bytes, 12.7 times the 2,492 bytes of the classical one; the hybrid " +
       "handshake carries 4,756 bytes, 1.9 times. Table 4 explains the difference. Almost all of the post-quantum " +
       "growth is authentication: each side sends two ML-DSA-65 certificates (11,105 bytes) and one signature " +
       "(3,309 bytes), 14.4 kB of the roughly 15.8 kB per direction. Key establishment adds only about 1.2 kB one " +
       "way and 1.1 kB the other." },
  { table: {
    caption: "Sizes of the objects that are sent, in bytes",
    widths: [3760, 2800, 2800],
    head: ["Object", "Classical", "Post-quantum"],
    align: ["left", "right", "right"],
    rows: [
      ["Key-exchange public value", "32 (X25519)", "1,184 (ML-KEM-768)"],
      ["Key-exchange reply", "32", "1,088 (ciphertext)"],
      ["Signature public key", "65 (ECDSA P-256)", "1,952 (ML-DSA-65)"],
      ["Signature", "72", "3,309"],
      ["Device certificate", "433", "5,557"],
      ["Certificate chain sent by each side", "856", "11,105"],
    ],
    note: "The hybrid configuration sends both key-exchange values (1,216 and 1,120 bytes) and uses the classical " +
          "certificates.",
  } },
  { p: "Processor time per handshake is 0.67 ms on the device and 0.61 ms on the server in the classical " +
       "configuration, 0.79 and 0.68 ms in the hybrid one, and 2.04 and 1.81 ms in the post-quantum one, about " +
       "three times classical. Measured alone, ML-KEM-768 is as fast as X25519 (0.023 ms to encapsulate and " +
       "0.033 ms to decapsulate, against 0.032 ms for an X25519 agreement). ML-DSA-65 signing takes 0.23 ms against " +
       "0.03 ms for ECDSA, with a wide range (0.15 to 0.34 ms) caused by its retry loop; verification takes " +
       "0.085 ms against 0.065 ms. These operations explain only part of the 1.2 to 1.4 ms difference per side; the " +
       "rest was not broken down, and handling messages thirteen times larger is the likely cause." },

  { h2: "6.2 Session set-up over a link" },
  { p: "Fig. 3 gives the time from the first TCP packet until the server has confirmed the device's identity. On " +
       "the local link the three configurations need 3.1 ms (classical), 3.2 ms (hybrid) and 6.1 ms " +
       "(post-quantum). On the link with a 50 ms round trip, classical and hybrid need 157.2 and 157.7 ms, which is " +
       "three round trips, while post-quantum needs 257.5 ms, which is five. No connection failed in any " +
       "configuration." },
  { figure: { file: "results/figures/fig2_session_setup.png", widthIn: 6.0,
              caption: "Time until a session is ready, per link (n = 100, 50, 150 and 50 per configuration, from " +
                       "left to right)." } },
  { p: "The packet capture in Fig. 4 shows the cause, and it matches equation (4). The server's post-quantum flight " +
       "is 15,899 bytes in 12 packets. Ten leave at once and the last two wait one round trip for an " +
       "acknowledgement. The device's flight is 14,389 bytes in 11 packets, of which ten leave at once and one " +
       "waits. Both " +
       "directions overflow because authentication is mutual, so *x*_{s} = *x*_{d} = 1. With the initial window " +
       "raised to 30 segments on both ends, each flight leaves in one burst and the session is ready after " +
       "160.9 ms, 3.7 ms more than classical." },

  { h2: "6.3 Data transfer" },
  { p: "Inside an open session the configuration makes no measurable difference. The median latency of one " +
       "acknowledged 4 kB measurement is 0.16, 0.17 and 0.15 ms (classical, post-quantum, hybrid) on the local " +
       "link and 51.21, 51.18 and 51.15 ms on the 50 ms link (n = 600 and 300 per configuration). Over all three " +
       "sizes and all three links the medians of the configurations never differ by more than 0.6 ms, and that " +
       "largest gap occurs at 64 kB with 1% loss, where the median is about 103 ms. That is expected, since all " +
       "three protect data with the same AES-256-GCM, which on its own encrypts a 4 kB measurement in 6.8 µs and " +
       "decrypts it in 6.7 µs (3.9 and 3.6 µs for 256 B; 48.7 and 49.0 µs for 64 kB)." },
  { p: "Bulk throughput shows no penalty either. On the local link all three reach about 152 Mbit/s with 256 B " +
       "measurements and 2.8 to 3.3 Gbit/s with 64 kB ones; run-to-run variation (up to 14% between medians, in " +
       "no consistent direction) is larger than any effect of the configuration. On the 50 ms link the " +
       "post-quantum sessions are slightly faster at 4 kB (40.6 against 36.0 Mbit/s). A transport effect " +
       "contributes, because the large handshake has already opened the congestion window to 20 packets when the session " +
       "becomes ready, against 10 in the other two configurations. With only 10 transfers per point the " +
       "difference should not be over-read (the hybrid median is 39.3 Mbit/s). With 1% loss the medians range " +
       "from 4.5 to 13.7 Mbit/s and the ranges overlap, so at that point loss decides the throughput." },

  { h2: "6.4 Session length" },
  { p: "Equation (5) with the measured values gives Table 5. An instrument that reconnects for every reading pays " +
       "the full post-quantum penalty each time, +48% on the 50 ms link. One that keeps its session open for 100 " +
       "measurements pays under 2%. The hybrid penalty is at most 3.1%." },
  { figure: { file: "paper/figures/handshake_timeline.png", widthIn: 5.9,
              caption: "Packets of one session set-up on the 50 ms link, from the capture. Top: classical. Middle: " +
                       "post-quantum with the default initial window of 10 packets. Bottom: post-quantum with the " +
                       "window raised to 30. The hybrid set-up has the same shape as the classical one." } },
  { table: {
    caption: "Extra total time of a session of N acknowledged 4 kB measurements, relative to classical",
    widths: [2560, 2000, 1200, 1200, 1200, 1200],
    head: ["Link", "Configuration", "N = 1", "N = 10", "N = 100", "N = 1000"],
    align: ["left", "left", "right", "right", "right", "right"],
    rows: [
      ["Local", "Post-quantum", "+89.5%", "+62.6%", "+15.6%", "+1.8%"],
      ["Local", "Hybrid", "+3.1%", "+2.2%", "+0.5%", "+0.1%"],
      ["50 ms round trip", "Post-quantum", "+48.1%", "+15.0%", "+1.9%", "+0.2%"],
      ["50 ms round trip", "Hybrid", "+0.2%", "+0.1%", "+0.0%", "+0.0%"],
    ],
  } },

  { h2: "6.5 Scalability and packet loss" },
  { p: "**Many devices.** Fig. 5 shows the time until *N* devices that start at the same moment all have a ready " +
       "session, as after a power cut. For 100 devices on the local link, where computation decides, this takes " +
       "69.2 ms (classical), 70.8 ms (hybrid) and 116.6 ms (post-quantum), 1.7 times classical. On the 50 ms link " +
       "it takes 205.1, 206.9 and 321.7 ms. The gap to classical grows only from 100 ms for one device to 117 ms " +
       "for 100, so it is still mostly the two extra round trips. No " +
       "connection failed. Both ends ran on one laptop, so the figures are relative and do not give the capacity " +
       "of a real server. An open session occupies 70 kB (classical), 89 kB (hybrid) and 200 kB (post-quantum) of memory, " +
       "both ends together, in this software stack." },
  { p: "**Packet loss.** With 1% loss the medians do not change. The slowest set-ups took 1.2 to 1.3 s in every " +
       "configuration, and 8% (classical), 10% (post-quantum) and 4% (hybrid) of set-ups were slower than 1.25 " +
       "times the median. With 150 attempts each, the uncertainty on these shares is about ±4 percentage points, " +
       "so the experiment cannot show whether the larger handshake suffers more from loss." },
  { figure: { file: "results/figures/fig6_concurrent_setup.png", widthIn: 5.2,
              caption: "Time until all of N simultaneously connecting devices have a ready session (n = 10 storms " +
                       "per point on the local link, 5 on the 50 ms link). The classical and hybrid lines " +
                       "coincide." } },

  // ------------------------------------------------------------------ 7
  { h1: "7. Comparison" },
  { p: "**With two existing approaches.** Table 6 compares the hybrid stage and the post-quantum configuration " +
       "with the raised initial window, which stands in for stage 2, with the two existing approaches measured in " +
       "the same testbed: classical mutual TLS, which is today's practice, and a direct switch to fully " +
       "post-quantum mutual TLS with default transport settings." },
  { table: {
    caption: "The hybrid stage and the tuned post-quantum configuration against two existing approaches",
    widths: [2760, 1300, 1700, 1900, 1700],
    head: ["Criterion", "Classical (existing)", "Post-quantum, default transport (existing)",
           "Post-quantum, initial window 30 (approximates stage 2)", "Hybrid (proposed, stage 1)"],
    align: ["left", "center", "center", "center", "center"],
    rows: [
      ["Handshake bytes, both ways", "2,492", "31,681", "31,681", "4,756"],
      ["Set-up time, 50 ms link", "157.2 ms", "257.5 ms", "160.9 ms", "157.7 ms"],
      ["Device processor time", "0.67 ms", "2.04 ms", "2.04 ms", "0.79 ms"],
      ["100 devices, 50 ms link", "205.1 ms", "321.7 ms", "not measured", "206.9 ms"],
      ["Memory per session, both ends", "70 kB", "200 kB", "200 kB", "89 kB"],
      ["4 kB latency, 50 ms link", "51.2 ms", "51.2 ms", "not measured", "51.2 ms"],
      ["Recorded traffic quantum-safe", "No", "Yes", "Yes", "Yes"],
      ["Authentication quantum-safe", "No", "Yes", "Yes", "No"],
      ["TLS specification", "RFC 9846 [@rfc9846]", "Internet-Drafts [@mlkemdraft;@mldsadraft]",
       "Internet-Drafts [@mlkemdraft;@mldsadraft]", "RFC 10024 [@rfc10024]"],
    ],
    note: "Initial window 30: the post-quantum configuration with TCP's initial window raised to 30 segments. Bytes, " +
          "processor time (per handshake) and memory were measured without the emulated link and do not depend on " +
          "the window.",
  } },
  { p: "The hybrid stage gives the property that cannot be added later, protection of traffic recorded today, for " +
       "2,264 extra handshake bytes and at most 0.6 ms. The fully post-quantum configuration also protects " +
       "authentication but costs two round trips per session until the transport is tuned; with an initial window " +
       "of 30 segments its set-up time falls to 160.9 ms, within 4 ms of classical." },
  { p: "**With published results.** Sikeridis et al. [@sikeridis] observed one extra round trip when a server " +
       "chain exceeds the initial window; with mutual authentication the cost here is two. The shrinking of the " +
       "penalty with session length (Table 5) agrees with Kampanakis and Childs-Klein [@kampanakis], here with " +
       "real ML-DSA-65 certificates on both sides. The processor cost of three times classical is close to the 2.9 " +
       "times reported by Doynov et al. [@doynov]. Paquin et al. [@paquin] found that with at most 1% loss the " +
       "median handshake time is governed by computation rather than size. Here 1% loss also left the medians " +
       "unchanged, but size did govern the median on the 50 ms link, because the certificate flights of " +
       "post-quantum mutual authentication exceed the initial window. Paul et al. [@paul] found post-quantum " +
       "handshakes faster than an RSA-2048 baseline; against an elliptic-curve baseline, as here, they are not." },

  // ------------------------------------------------------------------ 8
  { h1: "8. Security Analysis" },
  { h2: "8.1 Threat model and assumptions" },
  { p: "The attacker controls the network path: it can read, modify, drop, repeat and inject packets. It may hold " +
       "certificates from an authority that the endpoints do not trust, or be a legitimate device that tries to " +
       "pass as another. A second attacker records traffic today and obtains a quantum computer later. The " +
       "endpoints, their private keys, the certificate authority and the OpenSSL implementation are assumed to be " +
       "sound." },
  { h2: "8.2 Attack experiments" },
  { p: "Table 7 lists the seven scenarios. Each was run against a live server once per configuration, and all 21 " +
       "runs ended as predicted. The on-path attacker is a relay that holds no keys and edits or repeats encrypted " +
       "records in transit. Downgrade resistance follows from the configuration and was not tested as an " +
       "attack." },
  { table: {
    caption: "Attack scenarios and their outcome, identical in the three configurations",
    widths: [360, 4400, 2200, 2400],
    head: ["#", "Attack", "Defence", "Outcome"],
    rows: [
      ["1", "A measurement is modified in transit (one bit flipped)", "AES-256-GCM tag", "Blocked: bad_record_mac alert"],
      ["2", "An encrypted record is delivered twice", "Record number in the nonce", "Blocked"],
      ["3", "A valid old measurement is sent again in a new session", "Server sequence check",
       "Blocked: “replay”, stored once"],
      ["4", "As 3, with the server check switched off (control)", "None", "**Succeeded**: stored twice"],
      ["5", "A device's certificate comes from an untrusted authority", "Server validates certificate",
       "Blocked: no session"],
      ["6", "A fake server presents an untrusted certificate", "Device validates certificate", "Blocked: no session"],
      ["7", "A device labels data with another device's name", "Identity binding", "Blocked: “identity mismatch”"],
    ],
  } },
  { p: "Scenario 4 is the control. It shows that TLS alone gives no freshness across sessions. A new session has " +
       "new keys, so a valid old measurement passes every TLS check, and only the application-level check stops " +
       "it. All seven scenarios are functional tests, which show that each defence is present and works in each " +
       "configuration. They prove nothing formally, and resistance to a quantum computer is a property of the " +
       "algorithms that such tests cannot show." },
  { h2: "8.3 Security against a quantum adversary" },
  { p: "Shor's algorithm breaks X25519 and ECDSA [@shor]. Grover's algorithm [@grover] gives at most a quadratic " +
       "speed-up against AES, so AES-256 keeps a margin of about 128 bits. In the classical configuration both key " +
       "establishment and authentication fall, and traffic recorded today can be decrypted later. In the hybrid " +
       "configuration the session keys stay secret unless both X25519 and ML-KEM are broken, which also hedges " +
       "against an undiscovered weakness in the newer lattice scheme. Its authentication is still classical, but " +
       "a signature only has to resist forgery at the time of the handshake, so this weakness cannot be exploited " +
       "retroactively. The post-quantum configuration removes both weaknesses and relies entirely on lattice " +
       "assumptions." },
  { h2: "8.4 Weaknesses and limitations" },
  { bullets: [
    "**Classical authentication in the hybrid stage.** Once a quantum computer exists, an on-path attacker could " +
      "forge ECDSA signatures and impersonate a device or the server. Stage 2 must be completed before that point.",
    "**State of the replay check.** The check assumes that a device never reuses a sequence number, even after a " +
      "restart, and that the server keeps its record of accepted numbers. A real deployment must store both durably.",
    "**Larger handshakes and denial of service.** A post-quantum server spends about three times the processor " +
      "time per handshake and sends a 16 kB flight. This was not evaluated as an attack surface.",
    "**Larger initial window.** A window of 30 segments sends a larger burst before the network gives any " +
      "feedback, which can increase loss on a congested link [@rfc6928]. It was tested only on a link without " +
      "loss and with one connection at a time.",
    "**Key management.** Device keys are stored in files and certificate revocation is not implemented, so a " +
      "compromised device key stays valid until its certificate expires, and a compromised issuing key affects " +
      "every device.",
    "**Scope of the evidence.** Side channels, compromised endpoints and the correctness of the library are out " +
      "of scope. The parameter sets are those deployed in practice and are not matched in strength: ML-KEM-768 " +
      "and ML-DSA-65 target NIST category 3, while X25519 and P-256 offer about 128 bits of classical security.",
    "**Experimental limits.** One laptop, an emulated link, software endpoints and synthetic records. Byte and " +
      "round-trip counts carry over to other hardware; absolute times do not, and would be far higher on a " +
      "microcontroller.",
  ] },

  // ------------------------------------------------------------------ 9
  { h1: "9. Conclusion and Future Work" },
  { p: "This paper measured what the NIST post-quantum standards cost on a mutually authenticated " +
       "instrument-to-server link. The cost is concentrated in session set-up and is mostly a matter of size. The " +
       "post-quantum handshake is 12.7 times larger and, on a link with delay, costs two extra round trips because " +
       "both certificate flights exceed TCP's initial window. Raising that window reduces the penalty to under 4 ms on the tested link, and " +
       "long-lived sessions make it negligible. Hybrid key establishment costs almost nothing and already protects " +
       "recorded traffic. After set-up there is no measurable difference between the configurations. TLS does not " +
       "stop the replay of a valid measurement in a new session; an application-level sequence check does. The " +
       "recommendation for acquisition links is therefore to adopt hybrid key establishment now, and to prepare " +
       "post-quantum authentication together with long-lived sessions and a larger initial window." },
  { p: "Future work should repeat the measurements on real instrument hardware and a real network path; measure " +
       "the exact stage 2 combination of hybrid key establishment with ML-DSA certificates; test loss rates above " +
       "1%, more than 100 devices, and the larger initial window under loss and with many connections at once; evaluate shorter certificate chains and session resumption as " +
       "alternative remedies; add durable replay state and certificate revocation; and evaluate hybrid signatures " +
       "once they are standardised for TLS." },
];

// IEEE-style references. Keys are cited in the text; the list is printed in order of first citation.
const references = {
  shor: "P. W. Shor, “Polynomial-time algorithms for prime factorization and discrete logarithms on a quantum " +
        "computer,” *SIAM J. Comput.*, vol. 26, no. 5, pp. 1484–1509, Oct. 1997, doi: 10.1137/S0097539795293172.",
  mosca: "M. Mosca, “Cybersecurity in an era with quantum computers: Will we be ready?” *IEEE Secur. Privacy*, " +
         "vol. 16, no. 5, pp. 38–41, Sep./Oct. 2018, doi: 10.1109/MSP.2018.3761723.",
  fips203: "National Institute of Standards and Technology, “Module-lattice-based key-encapsulation mechanism " +
           "standard,” FIPS 203, Aug. 2024.",
  fips204: "National Institute of Standards and Technology, “Module-lattice-based digital signature standard,” " +
           "FIPS 204, Aug. 2024.",
  rfc9846: "E. Rescorla, “The Transport Layer Security (TLS) protocol version 1.3,” RFC 9846, Jul. 2026.",
  rfc9954: "D. Stebila, S. Fluhrer, and S. Gueron, “Hybrid key exchange in TLS 1.3,” RFC 9954, Jul. 2026.",
  rfc10024: "K. Kwiatkowski, P. Kampanakis, B. E. Westerbaan, and D. Stebila, “Post-quantum traditional (PQ/T) " +
            "hybrid key agreement mechanisms for TLS 1.3,” RFC 10024, Aug. 2026.",
  openssl35: "OpenSSL Project, “OpenSSL 3.5 series release notes,” Apr. 2025. [Online]. Available: " +
             "https://openssl-library.org/news/openssl-3.5-notes/",
  sowa: "J. Sowa, B. Hoang, A. Yeluru, S. Qie, A. Nikolich, R. Iyer, and P. Cao, “Post-quantum cryptography (PQC) " +
        "network instrument: Measuring PQC adoption rates and identifying migration pathways,” in *Proc. 2024 IEEE " +
        "Int. Conf. Quantum Comput. Eng. (QCE)*, Montreal, QC, Canada, Sep. 2024, pp. 1835–1846, " +
        "doi: 10.1109/QCE60285.2024.00213.",
  paquin: "C. Paquin, D. Stebila, and G. Tamvada, “Benchmarking post-quantum cryptography in TLS,” in " +
          "*Post-Quantum Cryptography (PQCrypto 2020)*, J. Ding and J.-P. Tillich, Eds., Lecture Notes in Computer " +
          "Science. Cham, Switzerland: Springer, 2020, pp. 72–91, doi: 10.1007/978-3-030-44223-1_5.",
  sikeridis: "D. Sikeridis, P. Kampanakis, and M. Devetsikiotis, “Post-quantum authentication in TLS 1.3: A " +
             "performance study,” in *Proc. Netw. Distrib. Syst. Secur. Symp. (NDSS)*, San Diego, CA, USA, 2020, " +
             "doi: 10.14722/ndss.2020.24203.",
  kampanakis: "P. Kampanakis and W. Childs-Klein, “The impact of data-heavy, post-quantum TLS 1.3 on the " +
              "time-to-last-byte of real-world connections,” in *Proc. Workshop Meas., Attacks, Defenses Web " +
              "(MADWeb)*, San Diego, CA, USA, Mar. 2024, doi: 10.14722/madweb.2024.23010.",
  souvatzidaki: "K. Souvatzidaki and K. Limniotis, “Post-quantum key exchange in TLS 1.3: Further analysis on " +
                "performance of new cryptographic standards,” *Cryptography*, vol. 9, no. 4, Art. no. 73, " +
                "Nov. 2025, doi: 10.3390/cryptography9040073.",
  dubetskyy: "V. Dubetskyy and M.-D. Cano, “A systems-level performance study of post-quantum TLS with ML-KEM and " +
             "ML-DSA in modern OpenSSL,” *Information*, vol. 17, no. 11, Art. no. 1098, Nov. 2026, " +
             "doi: 10.3390/info17111098.",
  doynov: "R. Doynov, M. Nenova, and A. Shestakov, “Deploying post-quantum mutual TLS 1.3 with ML-KEM and ML-DSA: " +
          "An operational and standards-readiness study of a native-OpenSSL gateway,” in *Proc. 2026 IEEE Conf. " +
          "Standards Commun. Netw. (CSCN)*, London, U.K., Sep. 2026, doi: 10.1109/CSCN71666.2026.11772029.",
  burstinghaus: "K. Bürstinghaus-Steinbach, C. Krauß, R. Niederhagen, and M. Schneider, “Post-quantum TLS on " +
                "embedded systems: Integrating and evaluating Kyber and SPHINCS+ with mbed TLS,” in *Proc. 15th " +
                "ACM Asia Conf. Comput. Commun. Secur. (ASIA CCS ’20)*, Taipei, Taiwan, Oct. 2020, pp. 841–852, " +
                "doi: 10.1145/3320269.3384725.",
  paul: "S. Paul, P. Scheible, and F. Wiemer, “Towards post-quantum security for cyber-physical systems: " +
        "Integrating PQC into industrial M2M communication,” *J. Comput. Secur.*, vol. 30, no. 4, pp. 623–653, " +
        "2022, doi: 10.3233/JCS-210037.",
  iqbal: "M. Iqbal, A. L. Bernáldez Pereda, A. Pellegata, D. Gemici, S. Sailada, and I. Bizkarra Gorotxategi, " +
         "“Evaluating post-quantum cryptography in TLS-based IoT telemetry and OPC UA industrial communications,” " +
         "in *Proc. 2026 26th Int. Conf. Transparent Opt. Netw. (ICTON)*, Prague, Czech Republic, Jul. 2026, " +
         "pp. 1–4, doi: 10.1109/ICTON71309.2026.11705248.",
  mlkemdraft: "D. Connolly, “ML-KEM post-quantum key agreement for TLS 1.3,” Internet Engineering Task Force, " +
              "Internet-Draft draft-ietf-tls-mlkem-11, Dec. 2026, work in progress.",
  mldsadraft: "T. Hollebeek, S. Schmieg, and B. Westerbaan, “Use of ML-DSA in TLS 1.3,” Internet Engineering Task " +
              "Force, Internet-Draft draft-ietf-tls-mldsa-06, Nov. 2026, work in progress.",
  sp80038d: "M. J. Dworkin, “Recommendation for block cipher modes of operation: Galois/Counter Mode (GCM) and " +
            "GMAC,” NIST Special Publication 800-38D, Nov. 2007.",
  rfc6928: "J. Chu, N. Dukkipati, Y. Cheng, and M. Mathis, “Increasing TCP’s initial window,” RFC 6928, Apr. 2013.",
  grover: "L. K. Grover, “A fast quantum mechanical algorithm for database search,” in *Proc. 28th Annu. ACM Symp. " +
          "Theory Comput. (STOC)*, 1996, pp. 212–219, doi: 10.1145/237814.237866.",
};

module.exports = { title, authorLines, abstract, keywords, blocks, references };
