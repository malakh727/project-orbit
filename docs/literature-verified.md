> **Provenance.** This report was produced on 5 Dec 2026 by an AI research agent asked to verify the references proposed in the initial project plan against primary sources (Crossref, DOI resolver, arXiv, IACR ePrint, publisher pages). Each content field carries an evidence label. Fields marked ABSTRACT ONLY or NOT ACCESSIBLE have not been read in full by anyone on this project. Read the paper itself before citing a number from it.

# Reference verification report: PQC / hybrid TLS 1.3 testbed project

Checked on 2026-12-05. Every bibliographic field below was taken from a primary or publisher-fed source (Crossref record deposited by the publisher, doi.org redirect, arXiv, IACR ePrint, Europe PMC, the paper PDF itself). Nothing was filled in from memory.

## How to read the evidence labels

- **FULL TEXT**: I read the paper text itself. Where the text I read is an author version rather than the publisher's typeset version, this is stated.
- **ABSTRACT ONLY**: I saw only the abstract (publisher-deposited in Crossref, or mirrored by OpenAlex / Semantic Scholar). No numbers beyond the abstract are given.
- **NOT ACCESSIBLE**: I could not see this information. The field is left empty on purpose.

## Access problems (so you know what was and was not seen)

| Source | What happened | Workaround used |
|---|---|---|
| IEEE Xplore | HTTP 418 to automated requests | Crossref record + doi.org redirect + OpenAlex/Semantic Scholar abstract |
| Taylor & Francis | HTTP 403 | Crossref record + OpenAlex abstract |
| MDPI | HTTP 403 | Europe PMC full-text XML (Entropy paper); Internet Archive snapshot (Cryptography paper); abstract only for the two 2026 MDPI papers |
| eprint.iacr.org PDFs | Bot challenge on PDF downloads (abstract pages load) | Internet Archive snapshots of the same ePrint PDFs |
| Springer Link, dblp | Login redirect / bot check | Crossref only |

Consequence: for references 4 and 5 and for three of the Part B papers, content fields rest on the abstract alone.

---

## Summary table

| Ref | Exists? | Claimed DOI/URL correct? | What was wrong or misleading in the chatbot's version | Free full text |
|---|---|---|---|---|
| 1. Paul et al. | Yes | Yes, DOI resolves to this title | Year: online 23 Nov 2021, but the journal issue is vol. 30 no. 4, dated 2022. Otherwise correct. Note it is about **OPC UA, not TLS**. | https://eprint.iacr.org/2021/1563 (author's extended version) |
| 2. Sowa et al. | Yes | Yes | Bibliographically correct. Relevance is the problem: the "network instrument" is a passive traffic monitor that counts PQC **adoption**; it is not a scientific instrument and it measures **no performance**. | https://arxiv.org/abs/2408.00054 |
| 3. Zhang et al. | Yes | Yes | Bibliographically correct. Mostly a survey; the test part covers one pre-standard hybrid group (X25519Kyber768) on one commercial gateway, and the latency result is given only as a figure. | https://www.mdpi.com/1099-4300/27/2/212 (CC BY); also https://europepmc.org/articles/PMC11854752 |
| 4. "Amponsah et al." | Yes | Yes | **First author is wrong.** The first author is Peter Nimbe; Clinton Amponsah is the fourth of five authors. Cite as "Nimbe et al." Per the abstract it compares RSA-2048 with ML-KEM-512 in a Python testbed; TLS is not mentioned. | None found |
| 5. (no authors given) | Yes | Yes, URL document number matches the DOI's registered landing page | Authors were missing (six authors, listed below). Venue is ICTON 2026, an optical-networks conference; the paper is 4 pages. DOI: 10.1109/ICTON71309.2026.11705248 | None found |

All five are real. None of the DOIs points to a different paper.

---

## Reference 1: Paul, Scheible, Wiemer (Journal of Computer Security)

**Existence and identifiers.** Exists. `https://doi.org/10.3233/JCS-210037` redirects to `journals.sagepub.com/doi/10.3233/JCS-210037`; Crossref title matches the claimed title.

**Verified bibliographic data** (Crossref; ePrint page; ePrint PDF title page)

- Title: Towards post-quantum security for cyber-physical systems: Integrating PQC into industrial M2M communication
- Authors, in order: Sebastian Paul; Patrik Scheible; Friedrich Wiemer
- Affiliations (Crossref): Robert Bosch GmbH, Renningen; ESCRYPT GmbH, Stuttgart; Robert Bosch GmbH, Stuttgart
- Venue: Journal of Computer Security, vol. 30, no. 4, pp. 623-653
- Dates: published online 23 Nov 2021; print issue 25 Aug 2022
- Publisher: DOI prefix 10.3233; Crossref currently lists SAGE Publications
- Peer-reviewed: yes (journal article). It is the extended version of an ESORICS 2020 paper by Paul and Scheible (Springer, pp. 295-316, DOI 10.1007/978-3-030-59013-0_15), as stated on the ePrint title page.

**Free full text.** IACR ePrint 2021/1563, https://eprint.iacr.org/2021/1563. The ePrint page states "Published elsewhere. Journal of Computer Security" with this DOI.

**Evidence source for content.** FULL TEXT of the ePrint author version (30 pages, dated 29 Nov 2021), read from the Internet Archive snapshot `web.archive.org/web/20260228002942/https://eprint.iacr.org/2021/1563.pdf`. The publisher's typeset version was not accessed, so page-level details could differ.

| Field | Finding | Evidence |
|---|---|---|
| Application domain | Industrial control systems / cyber-physical systems; machine-to-machine communication between e.g. a control unit and a gateway | FULL TEXT |
| Algorithms and parameter sets | KEM: Kyber512 / Kyber768 / Kyber1024. Signatures: Falcon512 and Falcon1024 (floating-point implementation), and Dilithium at level 3, written "Dilithium4" in the ePrint (NIST round-2 naming). Hybrid variants add RSA-2048. Baseline: conventional OPC UA with RSA-2048. These are NIST round-2/3 candidates, not FIPS 203/204. | FULL TEXT |
| Protocol | **OPC UA** secure-channel handshake (OpenSecureChannel request/response), security mode SignAndEncrypt, baseline policy Basic256Sha256. **Not TLS.** Mutual authentication with X.509 certificates. | FULL TEXT |
| Test environment | Two Raspberry Pi 3 Model B (ARM Cortex-A53, 1.2 GHz quad-core, 1024 MB RAM) as client and server on the same network over 100 Mbit Ethernet (real LAN, no emulated impairment). open62541 OPC UA stack with mbedTLS; Kyber and Dilithium code from PQClean; Falcon reference code. liboqs/OpenSSL not used. | FULL TEXT |
| Metrics | Handshake duration in ms (average of 100 secure-channel establishments, includes network round trip); OSC request/response sizes; certificate-chain sizes; standalone cycle counts; plus a symbolic security proof in ProVerif | FULL TEXT |
| Finding 1 | "Across all security levels our PQ solution is in average 11.5 times faster than conventional OPC UA." PQ-5 with a single certificate takes 28.6 ms; PQ-3 takes 41.8 ms. The authors attribute the gain to removing the RSA operations. | FULL TEXT |
| Finding 2 | Hybrid handshake overhead over conventional, single certificate: +11.9 ms (Hybrid-1) to +42.6 ms (Hybrid-3). | FULL TEXT |
| Finding 3 | Sizes (Table 2, bytes, single certificate): OSC Request 1,597 conventional; 3,618 PQ-1; 10,211 PQ-3; 6,562 PQ-5; 11,945 Hybrid-3. With an attached CA certificate, Hybrid-3 messages are on average 7.5 times the conventional size. On the LAN, sending the Hybrid-3 request and response takes 0.4 ms, so size had little effect on duration. | FULL TEXT |
| Limitations stated | Future work: evaluate "in industrial networks under more realistic conditions"; time-sensitive optimisations; a computational-model proof. | FULL TEXT |
| Limitations evident | One hardware platform; fast LAN only, no delay or loss; handshake only, no steady-state transfer; baseline is RSA-2048 rather than an elliptic-curve handshake, which is why PQ looks so much faster; pre-standard parameter sets. The absolute baseline duration appears only in a figure, not as a number in the text. | FULL TEXT (my reading of the method) |

**IEEE reference**

> S. Paul, P. Scheible, and F. Wiemer, "Towards post-quantum security for cyber-physical systems: Integrating PQC into industrial M2M communication," *J. Comput. Secur.*, vol. 30, no. 4, pp. 623-653, 2022, doi: 10.3233/JCS-210037.

---

## Reference 2: Sowa et al. (IEEE QCE 2024)

**Existence and identifiers.** Exists. `https://doi.org/10.1109/QCE60285.2024.00213` redirects to `ieeexplore.ieee.org/document/10821264/`; Crossref title matches.

**Verified bibliographic data** (Crossref; arXiv listing; arXiv PDF)

- Title: Post-Quantum Cryptography (PQC) Network Instrument: Measuring PQC Adoption Rates and Identifying Migration Pathways
- Authors, in order: Jakub Sowa; Bach Hoang; Advaith Yeluru; Steven Qie; Anita Nikolich; Ravishankar Iyer; Phuong Cao
- Affiliations: National Center for Supercomputing Applications; University of Illinois at Urbana-Champaign
- Venue: 2024 IEEE International Conference on Quantum Computing and Engineering (QCE), Montreal, QC, Canada, 15-20 Sep 2024, pp. 1835-1846
- Peer-reviewed: conference paper; arXiv comment reads "Submitted to IEEE QCE 2024; Accepted"

**Free full text.** arXiv:2408.00054 (v3, 7 Aug 2024), https://arxiv.org/abs/2408.00054

**Evidence source for content.** FULL TEXT of arXiv v3 (12 pages). The IEEE version of record was not accessed.

| Field | Finding | Evidence |
|---|---|---|
| Application domain | Research cyberinfrastructure: a supercomputing centre (NCSA) and the FABRIC testbed. "Instrument" here means a passive network monitor, not a laboratory instrument. | FULL TEXT |
| Algorithms observed | Whatever appears in live traffic. The only PQ algorithm found was the SSH hybrid key exchange `sntrup761x25519-sha512@openssh.com`. Kyber, Dilithium, Falcon, SPHINCS+ are discussed but not measured. | FULL TEXT |
| Protocol | SSH (main analysis); TLS, RDP, DNS for one sample working day | FULL TEXT |
| Test environment | Zeek connection metadata from a 400 Gbps border link at NCSA; about 13 TB of metadata, Jan 2023 to Apr 2024; real network, passive only. No liboqs/OpenSSL experiments. | FULL TEXT |
| Metrics | Adoption counts and rates of cipher suites and key-exchange methods. **No handshake time, bytes, latency or throughput.** | FULL TEXT |
| Finding 1 | PQC adoption in SSH at NCSA: 0.029% (6,044 of 20,556,816 connections). | FULL TEXT |
| Finding 2 | PQ SSH key exchanges grew from 37 in January 2023 to 1,585 in April 2024. | FULL TEXT |
| Finding 3 | "no PQC was found in the TLS network traffic at NCSA"; about 65% of TLS connections used TLS 1.3; over 83% of server-side SSH versions dated from 2019 or earlier. Cloudflare's roughly 1.78% TLS figure is quoted from Cloudflare, not measured by the authors. | FULL TEXT |
| Limitations stated | Not presented as a limitations section. The authors say only metadata is seen (no payload) and that the non-SSH analyses are a single sample day. | FULL TEXT |
| Limitations evident | Single vantage point; RDP sample is 26 connections; a measurement study, so it offers no performance comparison. It does mention that facilities such as LIGO depend on SciTokens, which is useful context for scientific infrastructure but not telemetry data. | FULL TEXT (my reading) |

**Use in the project.** Suitable as motivation (PQC adoption in scientific computing is very low). Not a performance reference.

**IEEE reference**

> J. Sowa, B. Hoang, A. Yeluru, S. Qie, A. Nikolich, R. Iyer, and P. Cao, "Post-quantum cryptography (PQC) network instrument: Measuring PQC adoption rates and identifying migration pathways," in *Proc. 2024 IEEE Int. Conf. Quantum Comput. Eng. (QCE)*, Montreal, QC, Canada, Sep. 2024, pp. 1835-1846, doi: 10.1109/QCE60285.2024.00213.

---

## Reference 3: Zhang et al. (Entropy 2025)

**Existence and identifiers.** Exists. `https://doi.org/10.3390/e27020212` redirects to `www.mdpi.com/1099-4300/27/2/212`; Crossref title matches.

**Verified bibliographic data** (Crossref; Europe PMC full-text XML)

- Title: Research on Development Progress and Test Evaluation of Post-Quantum Cryptography
- Authors, in order: Meng Zhang; Jing Wang; Junsen Lai; Mingfu Dong; Zhenzhong Zhu; Ryan Ma; Jun Yang
- Affiliations: China Academy of Information and Communication Technology (first three); KOAL Software Co., Ltd. (Dong, Zhu); VIAVI Solutions Inc. (Ma, Yang)
- Venue: Entropy, vol. 27, no. 2, article 212
- Dates: received 13 Jan 2025; revised 9 Feb 2025; accepted 11 Feb 2025; published 18 Feb 2025
- Peer-reviewed: yes (journal article, academic editor Osamu Hirota). PMCID PMC11854752, PMID 40003209.

**Free full text.** Publisher open access (CC BY): https://www.mdpi.com/1099-4300/27/2/212; mirror: https://europepmc.org/articles/PMC11854752

**Evidence source for content.** FULL TEXT (Europe PMC XML). Figures were not viewable, only their captions.

| Field | Finding | Evidence |
|---|---|---|
| Application domain | General PQC migration; the test is on a "security authentication gateway" product carrying HTTPS | FULL TEXT |
| Algorithms and parameter sets | Classical groups X25519, prime256v1, secp384r1; hybrid X25519Kyber768 (the Kyber768Draft00 hybrid, pre-standard). The test tool is said to support Kyber512/768/1024. No PQ signature tested. Not ML-KEM as standardised in FIPS 203. | FULL TEXT |
| Protocol | TLS 1.3 (HTTPS GET) | FULL TEXT |
| Test environment | VIAVI TeraVM analyser emulating HTTPS clients and servers around the gateway under test. Gateway model, hardware and crypto library are not named. No liboqs/OpenSSL details. | FULL TEXT |
| Metrics | Protocol conformance (negotiated group); end-to-end HTTPS latency; 12-hour stability (new connections per second, concurrent sessions, throughput, failed connections) | FULL TEXT |
| Finding 1 | After the upgrade the handshake negotiated X25519Kyber768 instead of X25519. | FULL TEXT |
| Finding 2 | With 40,000 simulated users at no less than 2,000 requests per second and a 64-byte GET, end-to-end latency for X25519Kyber768 was "significantly greater" than for X25519. **The values are only in Figure 5; no number is stated in the text.** | FULL TEXT (figure values NOT ACCESSIBLE) |
| Finding 3 | 12-hour run at 3,000 new connections per second, 8,000 concurrent connections and at least 3 Gbps, with mixed page sizes (512 B, 100 kB, 500 kB, 1 MB): stable, "no new connection failures occurred". | FULL TEXT |
| Limitations stated | None listed. | FULL TEXT |
| Limitations evident | Most of the paper is a survey; one hybrid group; no PQ authentication; no impairment sweep; device and software not identified, so the test cannot be reproduced; four authors are employed by KOAL Software and VIAVI Solutions, and VIAVI makes the test tool used (employment is declared in the conflict-of-interest statement). The paper attributes the extra latency to slow Kyber768 key generation but reports no measurement supporting that; B1's Table 1 shows Kyber512 operations faster than ECDH P-256 on its test machine, so treat the explanation with caution. | FULL TEXT (my reading) |

**IEEE reference**

> M. Zhang, J. Wang, J. Lai, M. Dong, Z. Zhu, R. Ma, and J. Yang, "Research on development progress and test evaluation of post-quantum cryptography," *Entropy*, vol. 27, no. 2, Art. no. 212, Feb. 2025, doi: 10.3390/e27020212.

---

## Reference 4: Nimbe et al. (cited by the chatbot as "Amponsah et al.")

**Existence and identifiers.** Exists. `https://doi.org/10.1080/23335777.2026.2718708` redirects to `www.tandfonline.com/doi/full/10.1080/23335777.2026.2718708`; Crossref title matches. The publisher page itself returned HTTP 403, so the data below comes from the publisher's Crossref deposit, cross-checked against OpenAlex and Semantic Scholar (all three agree on author order).

**Verified bibliographic data**

- Title: Performance evaluation of post-quantum cryptography in IoT-based cyber-physical systems
- Authors, in order: **Peter Nimbe**; Bernard Kyiewu; Linda Bessa-Simons; Clinton Amponsah; Andrew Oppong-Asante
- Affiliation (Crossref, all authors): University of Energy and Natural Resources
- Venue: Cyber-Physical Systems (Taylor & Francis; Crossref publisher name Informa UK Limited), pp. 1-28. **No volume or issue is assigned in Crossref**; it is an online-first article.
- Dates: received 5 Jun 2026; accepted 9 Aug 2026; published online 16 Aug 2026
- Peer-reviewed: journal article with received/accepted dates; Crossref carries the journal's peer-review statement pointer.

**Free full text.** None found (OpenAlex and Unpaywall-fed Semantic Scholar both report closed access).

**Evidence source for content.** ABSTRACT ONLY (via OpenAlex; Crossref carries no abstract for this record).

| Field | Finding | Evidence |
|---|---|---|
| Application domain | "IoT-based cyber-physical communication framework" | ABSTRACT ONLY |
| Algorithms and parameter sets | RSA-2048 versus ML-KEM-512; AES-GCM for data protection. No signature scheme is mentioned. | ABSTRACT ONLY |
| Protocol | Not named. The abstract speaks of "operation and session levels" and "handshake duration under AES-GCM protection". **TLS is not mentioned.** | ABSTRACT ONLY; whether TLS is used: NOT ACCESSIBLE |
| Test environment | "A reproducible Python testbed", desktop-based. Libraries, hardware and network setup: not given. | ABSTRACT ONLY; details NOT ACCESSIBLE |
| Metrics | Computation, CPU-cycle costs, key and ciphertext sizes, session latency, estimated energy use, communication overhead, handshake duration | ABSTRACT ONLY |
| Findings | Qualitative only: ML-KEM-512 "achieves faster key generation, lower session latency, and reduced energy consumption than RSA-2048, but incurs larger public keys and ciphertexts". | ABSTRACT ONLY; **numbers NOT ACCESSIBLE** |
| Limitations stated | "desktop-based results remain a reproducible baseline rather than direct evidence for highly constrained microcontroller nodes" | ABSTRACT ONLY |
| Limitations evident | Key establishment only; the classical baseline is RSA-2048, not ECDHE; no hybrid; nothing in the abstract about authentication or network impairment. | ABSTRACT ONLY (my reading) |

**IEEE reference** (no volume/issue exists yet; update when assigned)

> P. Nimbe, B. Kyiewu, L. Bessa-Simons, C. Amponsah, and A. Oppong-Asante, "Performance evaluation of post-quantum cryptography in IoT-based cyber-physical systems," *Cyber-Phys. Syst.*, pp. 1-28, early access, Aug. 2026, doi: 10.1080/23335777.2026.2718708.

---

## Reference 5: Iqbal et al. (ICTON 2026)

**Existence and identifiers.** Exists. IEEE Xplore refused automated access (HTTP 418), but a Crossref title search returns exactly this title with DOI **10.1109/ICTON71309.2026.11705248**, and `https://doi.org/10.1109/ICTON71309.2026.11705248` redirects to `ieeexplore.ieee.org/document/11705248/`, the same document number as the claimed URL.

**Verified bibliographic data** (Crossref; OpenAlex; Semantic Scholar)

- Title: Evaluating Post-Quantum Cryptography in TLS-Based IoT Telemetry and OPC UA Industrial Communications
- Authors, in order: Masab Iqbal; Ángel Luis Bernáldez Pereda; Alessandra Pellegata; Doğancan Gemici; Srikanth Sailada; Ianire Bizkarra Gorotxategi
  - Caution: Crossref splits two names as given "Angel Luis Bernaldez" / family "Pereda" and given "Ianire Bizkarra" / family "Gorotxategi". The accented spellings come from OpenAlex. Check the PDF byline for the exact surname form before finalising.
- Affiliations: Crossref gives only street addresses in Donostia / San Sebastián (two authors at "Ayesa"); institution names for the others were not verifiable.
- Venue: 2026 26th International Conference on Transparent Optical Networks (ICTON), Prague, Czech Republic, 12-16 Jul 2026, pp. 1-4
- Peer-reviewed: IEEE-published conference paper, 4 pages, 5 references. I did not verify the conference's review process.

**Free full text.** None found.

**Evidence source for content.** ABSTRACT ONLY (identical text in OpenAlex and Semantic Scholar).

| Field | Finding | Evidence |
|---|---|---|
| Application domain | IoT telemetry and industrial OPC UA | ABSTRACT ONLY |
| Algorithms and parameter sets | TLS case: hybrid key exchange P-521 + ML-KEM-1024, ML-DSA-44 certificates, AES-128-GCM; classical baseline X25519 + ECDSA P-256. OPC UA case: Kyber768 and Dilithium3 added, RSA X.509 certificates kept. | ABSTRACT ONLY |
| Protocol | Hybrid TLS 1.3; OPC UA SecureChannel | ABSTRACT ONLY |
| Test environment | ESP32-based client talking to a wolfSSL gateway; OPC UA via the asyncua stack. Network type (real or emulated), sample counts, mutual authentication: not stated. | ABSTRACT ONLY; details NOT ACCESSIBLE |
| Metrics | Connection latency, handshake size, peak memory usage | ABSTRACT ONLY |
| Finding 1 (TLS) | Connection latency 2.19 s to 4.08 s (+86.4%); handshake size 1.6 KB to 16.84 KB (+938.9%). Note: 1.6 to 16.84 is +952% by arithmetic, so the 1.6 KB figure is presumably rounded. | ABSTRACT ONLY |
| Finding 2 (OPC UA) | Connection latency 0.072 s to 0.133 s (+84%); handshake size 10.63 KB to 24.84 KB (+133%); peak memory 488.6 KB to 528.4 KB (+8.1%). | ABSTRACT ONLY |
| Finding 3 | "PQC overhead is concentrated mainly in the handshake phase." | ABSTRACT ONLY |
| Limitations stated | None in the abstract. | NOT ACCESSIBLE |
| Limitations evident | The TLS comparison is not security-level matched: X25519 + ECDSA P-256 against P-521 + ML-KEM-1024, so the latency increase mixes the PQC cost with the cost of P-521 on a microcontroller. No pure-PQC configuration. The OPC UA case keeps RSA certificates, so its authentication is not post-quantum, and it uses pre-standard algorithm names. Four pages. | ABSTRACT ONLY (my reading) |

**IEEE reference**

> M. Iqbal, A. L. Bernáldez Pereda, A. Pellegata, D. Gemici, S. Sailada, and I. Bizkarra Gorotxategi, "Evaluating post-quantum cryptography in TLS-based IoT telemetry and OPC UA industrial communications," in *Proc. 2026 26th Int. Conf. Transparent Opt. Netw. (ICTON)*, Prague, Czech Republic, Jul. 2026, pp. 1-4, doi: 10.1109/ICTON71309.2026.11705248.

---

# Part B: additional papers closer to what the project measures

All three recalled candidates are confirmed, with one important correction: the AsiaCCS 2020 paper evaluates **TLS 1.2**, not TLS 1.3.

## B1. Paquin, Stebila, Tamvada (PQCrypto 2020): confirmed

- **Verified data:** Christian Paquin, Douglas Stebila, Goutam Tamvada, "Benchmarking Post-quantum Cryptography in TLS," in *Post-Quantum Cryptography: 11th International Conference, PQCrypto 2020, Paris, France, April 15-17, 2020, Proceedings* (eds. Jintai Ding, Jean-Pierre Tillich), Lecture Notes in Computer Science, Springer, 2020, pp. 72-91. DOI 10.1007/978-3-030-44223-1_5. Peer-reviewed conference. The LNCS volume number is not in Crossref and I did not verify it.
- **Free full text:** https://eprint.iacr.org/2019/1447
- **Evidence:** FULL TEXT of the ePrint version dated 6 Feb 2020 (via Internet Archive snapshot `20250405044527`).
- **Domain:** web/Internet TLS.
- **Algorithms:** hybrid key exchange ecdh-p256 with SIKE p434, Kyber512-90s, FrodoKEM-640-AES, against ecdh-p256; signatures ECDSA P-256, Dilithium2, qTESLA-P-I, Picnic-L1-FS. NIST round-2 versions, level 1 only.
- **Protocol:** TLS 1.3, server authentication only (root to server chain).
- **Environment:** liboqs with the OQS-OpenSSL 1.1.1 fork and nginx; Linux network namespaces with netem on one Azure D64s v3 VM; four round-trip times (5.6, 31.2, 78.7, 195.7 ms) and packet loss 0-20%. A second experiment used real Azure data-centre-to-data-centre links and pages of 1, 10, 100, 1000 kB.
- **Metrics:** handshake completion time (median, 95th percentile); page retrieval time.
- **Findings:** "packet loss rates above 3–5% start to have a significant impact on post-quantum algorithms that fragment across many packets". The Frodo hybrid needs 16 client IP packets against 5 for ecdh-p256 and 6 for the Kyber hybrid; at 5% loss the chance of losing at least one of 16 packets is about 58%. On good links (loss at most 1%) the median is governed by computation time, not size. The relative handshake cost shrinks as application data grows.
- **Limitations:** stated: level 1 only, a single short chain with one algorithm, no server-throughput-under-load test. Evident: no client authentication; pre-standard algorithms.

> C. Paquin, D. Stebila, and G. Tamvada, "Benchmarking post-quantum cryptography in TLS," in *Post-Quantum Cryptography (PQCrypto 2020)*, J. Ding and J.-P. Tillich, Eds., Lecture Notes in Computer Science. Cham, Switzerland: Springer, 2020, pp. 72-91, doi: 10.1007/978-3-030-44223-1_5.

## B2. Sikeridis, Kampanakis, Devetsikiotis (NDSS 2020): confirmed

- **Verified data:** Dimitrios Sikeridis, Panos Kampanakis, Michael Devetsikiotis, "Post-Quantum Authentication in TLS 1.3: A Performance Study," Network and Distributed System Security Symposium (NDSS) 2020, San Diego, CA. DOI 10.14722/ndss.2020.24203. Peer-reviewed conference. No page numbers in Crossref.
- **Free full text:** https://www.ndss-symposium.org/wp-content/uploads/2020/02/24203.pdf
- **Evidence:** FULL TEXT (NDSS PDF, 16 pages).
- **Domain:** web TLS; discussion of VPN and other tunnels.
- **Algorithms:** signatures only: Dilithium II and IV, Falcon 512 and 1024, MQDSS, Picnic, SPHINCS+, Rainbow (round-2 names), against RSA-3072 and ECDSA P-384. Key exchange stays classical X25519.
- **Protocol:** TLS 1.3, full 1-RTT handshakes, **server authenticated only**.
- **Environment:** OQS OpenSSL; a local client machine and Google Cloud n1-standard-2 servers over the real Internet (client in North Carolina, servers in several regions).
- **Metrics:** TLS handshake time, certificate transfer time, TLS transactions per second (server throughput).
- **Findings:** Dilithium II and Falcon 512 add less than 5 ms of certificate-transfer time, while MQDSS, Picnic and SPHINCS+ add about 35-55 ms, against an RSA-3072 baseline handshake of about 15 ms in the nearby-server case. Chains that exceed the TCP initial congestion window cost an extra round trip (about 11 ms there for Dilithium IV). Mixing Falcon 1024 and Dilithium IV in one chain cut the handshake by 25.16% against a pure Dilithium IV chain. Certificate chain with one intermediate: 1.63 KB for RSA-3072, 6.90 KB for Dilithium II, 10.70 KB for Dilithium IV.
- **Limitations:** stated: no revocation or SCT signatures; hybrid KEMs plus PQ signatures together and lossy networks left as future work. Evident: no client authentication; pre-standard algorithms.

> D. Sikeridis, P. Kampanakis, and M. Devetsikiotis, "Post-quantum authentication in TLS 1.3: A performance study," in *Proc. Netw. Distrib. Syst. Secur. Symp. (NDSS)*, San Diego, CA, USA, 2020, doi: 10.14722/ndss.2020.24203.

## B3. Bürstinghaus-Steinbach, Krauß, Niederhagen, Schneider (AsiaCCS 2020): confirmed, but it is TLS 1.2

- **Verified data:** Kevin Bürstinghaus-Steinbach, Christoph Krauß, Ruben Niederhagen, Michael Schneider, "Post-Quantum TLS on Embedded Systems: Integrating and Evaluating Kyber and SPHINCS+ with mbed TLS," Proceedings of the 15th ACM Asia Conference on Computer and Communications Security (ASIA CCS '20), Taipei, Taiwan, 5-9 Oct 2020, pp. 841-852. DOI 10.1145/3320269.3384725. Peer-reviewed conference.
- **Free full text:** https://eprint.iacr.org/2020/308
- **Evidence:** FULL TEXT (ePrint copy carrying the ACM reference block, via Internet Archive snapshot `20240723141103`).
- **Domain:** embedded and industrial devices.
- **Algorithms:** Kyber512 and SPHINCS+-128f (SHA-256 and SHAKE-256 variants) against ECDHE + ECDSA on secp256r1.
- **Protocol:** the paper states "All test cases are using TLS version 1.2". Server authentication only.
- **Environment:** mbed TLS with reference implementations; Raspberry Pi 3 Model B+, ESP32-PICO-KIT V4, a fieldbus option card, LPC11U68 (primitives only); Ethernet or WiFi to a desktop peer. Reported times exclude network round trips.
- **Metrics:** handshake runtime (minimum over runs), message sizes, code size.
- **Findings (Table 5):** as TLS client on the Raspberry Pi: 67 ms for Kyber + SPHINCS+-SHA-256 against 49 ms classical. As TLS server on the Raspberry Pi: 840 ms against 43 ms, because of SPHINCS+ signing. On the ESP32 as client: 970 ms against 1,100 ms. Server certificate message 17,330 B against 553 B (Table 4).
- **Limitations:** stated: timings exclude network time; no client authentication measured. Evident: TLS 1.2, SPHINCS+ rather than a lattice signature, no hybrid, no impairment.

> K. Bürstinghaus-Steinbach, C. Krauß, R. Niederhagen, and M. Schneider, "Post-quantum TLS on embedded systems: Integrating and evaluating Kyber and SPHINCS+ with mbed TLS," in *Proc. 15th ACM Asia Conf. Comput. Commun. Secur. (ASIA CCS '20)*, Taipei, Taiwan, Oct. 2020, pp. 841-852, doi: 10.1145/3320269.3384725.

## B4. Kampanakis and Childs-Klein (MADWeb 2024): handshake versus whole-connection time

- **Verified data:** Panos Kampanakis, Will Childs-Klein, "The impact of data-heavy, post-quantum TLS 1.3 on the Time-To-Last-Byte of real-world connections," Workshop on Measurements, Attacks, and Defenses for the Web (MADWeb) 2024, 1 Mar 2024, San Diego, CA. DOI 10.14722/madweb.2024.23010. This is a workshop paper published by the Internet Society on the NDSS site; I did not check its review process, so weigh it below a main-conference paper. The IACR ePrint entry 2024/176 lists it as "Published elsewhere. MADweb 2024". Title discrepancy: the Crossref record ends "...of Web connections"; the PDF itself says "...of real-world connections".
- **Free full text:** https://www.ndss-symposium.org/wp-content/uploads/madweb2024-10-paper.pdf (also IACR ePrint 2024/176)
- **Evidence:** FULL TEXT (NDSS PDF, 12 pages).
- **Domain:** web and cloud TLS connections.
- **Algorithms:** key exchange ECDH P-256 against hybrid P-256 + ML-KEM-768. **ML-DSA was not actually run**: ML-DSA-44 and ML-DSA-65 chains were simulated with RSA certificate chains inflated to 8 KB and 16 KB, because the toolset had no ML-DSA support.
- **Protocol:** TLS 1.3 over TCP. The authors state they did not test mutual TLS.
- **Environment:** s2n-tls; Linux namespaces with netem on an AWS t2.medium instance; RTT 35, 70, 200 ms; bandwidth 1 Mbps or 1 Gbps; loss 0, 1, 3, 5, 10%; server-to-client data 0, 50, 100, 200, 300 KiB; initial congestion window 10 or 20 MSS; 1,000 connections per scenario.
- **Metrics:** time to first byte (handshake) and time to last byte at the 50th, 75th and 90th percentiles.
- **Findings:** the time-to-last-byte increase "stays below 5% for high-bandwidth, stable networks"; at low bandwidth it goes "from 32% increase of the time-to-first-byte to under 15% increase of the time-to-last-byte when transferring 50KiB of data or more"; where congestion control adds a round trip, the slowdown "drops below 10% as the connection data increases to 200KiB". Connections sending under 10-20 KB are expected to be hit hardest.
- **Limitations:** stated: no real ML-DSA certificates; no real traffic profiles; no client-to-server transfers; no mutual TLS.

> P. Kampanakis and W. Childs-Klein, "The impact of data-heavy, post-quantum TLS 1.3 on the time-to-last-byte of real-world connections," in *Proc. Workshop Meas., Attacks, Defenses Web (MADWeb)*, San Diego, CA, USA, Mar. 2024, doi: 10.14722/madweb.2024.23010.

## B5. Dubetskyy and Cano (Information 2026): standardised ML-KEM and ML-DSA, including X25519MLKEM768

- **Verified data:** Volodymyr Dubetskyy, Maria-Dolores Cano, "A Systems-Level Performance Study of Post-Quantum TLS with ML-KEM and ML-DSA in Modern OpenSSL," Information (MDPI), vol. 17, no. 11, article 1098, published 4 Nov 2026. DOI 10.3390/info17111098. Journal article; CC BY licence in Crossref.
- **Free full text:** https://www.mdpi.com/2078-2489/17/11/1098 (open access according to Crossref and OpenAlex; the page blocked automated access, so I did not read it)
- **Evidence:** ABSTRACT ONLY (publisher-deposited in Crossref).
- **Domain:** general TLS deployment.
- **Algorithms:** classical TLS, hybrid X25519MLKEM768, ML-DSA-65 against RSA-PSS, and a full-PQC configuration.
- **Protocol:** TLS 1.3 with HTTP on top. Client authentication: NOT ACCESSIBLE.
- **Environment:** OpenSSL 3.4.1 with the Open Quantum Safe provider, and OpenSSL 3.5.0 with native PQC, on two x86-64 systems; controlled network impairment.
- **Metrics:** microbenchmarks, TLS connection timing, HTTP time to first byte, packetisation, concurrency (requests per second).
- **Findings:** hybrid X25519MLKEM768 median time-to-first-byte overhead 6.5-7.5% on OpenSSL 3.4.1 and 1.2-1.3% on 3.5.0; replacing RSA-PSS with ML-DSA-65 changed the median by -3.0 to +0.1 ms; full PQC grew the server handshake flight from 1.3 kB to 10.1 kB (4-5 segments to 11-13); at 50 ms RTT, 1% loss raised the 99th percentile 6-8 times in all configurations alike.
- **Limitations:** NOT ACCESSIBLE beyond the abstract's own remark that cross-release comparisons describe complete software configurations.

> V. Dubetskyy and M.-D. Cano, "A systems-level performance study of post-quantum TLS with ML-KEM and ML-DSA in modern OpenSSL," *Information*, vol. 17, no. 11, Art. no. 1098, Nov. 2026, doi: 10.3390/info17111098.

## B6. Almutairi and Sheldon (Electronics 2026): telemetry-style MQTT traffic under impairment

- **Verified data:** Mohammed G. Almutairi, Frederick T. Sheldon, "Network Conditions Dominate MQTT-over-TLS 1.3 Performance: A Comparative Evaluation of ML-KEM-768, RSA-2048, and ECC-P256," Electronics (MDPI), vol. 15, no. 17, article 3914, published 31 Aug 2026. DOI 10.3390/electronics15173914. Journal article; CC BY licence in Crossref.
- **Free full text:** https://www.mdpi.com/2079-9292/15/17/3914 (open access according to Crossref; not read, same access block)
- **Evidence:** ABSTRACT ONLY (publisher-deposited in Crossref).
- **Domain:** IoT-to-cloud telemetry over MQTT.
- **Algorithms:** ML-KEM-768 against RSA-2048 and ECC P-256. Signature algorithm and any hybrid group: NOT ACCESSIBLE.
- **Protocol:** MQTT over TLS 1.3. Mutual authentication: NOT ACCESSIBLE.
- **Environment:** the "PQC-IoTNet SITL" (software-in-the-loop) framework; 20 network scenarios (five latency levels by four loss levels), 3 algorithms, 3,000 trials. Hardware and libraries: NOT ACCESSIBLE.
- **Metrics:** handshake performance, CPU time, process memory, bytes transmitted, connection reliability.
- **Findings:** "network conditions, rather than cryptographic algorithm choice, dominate protocol-level performance"; ML-KEM-768 sent 6.7% more bytes than RSA-2048 and 1.3% fewer than ECC-P256; connection reliability 99.8% for ML-KEM-768 against 100% for the others (two failures, not significant, p = 0.50).
- **Limitations:** stated: software-in-the-loop only; validation on constrained hardware still needed.

> M. G. Almutairi and F. T. Sheldon, "Network conditions dominate MQTT-over-TLS 1.3 performance: A comparative evaluation of ML-KEM-768, RSA-2048, and ECC-P256," *Electronics*, vol. 15, no. 17, Art. no. 3914, Aug. 2026, doi: 10.3390/electronics15173914.

## Further verified records that matter for Part C

These exist and the listed metadata is from Crossref. Content is at the stated evidence level only.

| Paper | Verified metadata | Why it matters | Evidence |
|---|---|---|---|
| R. Doynov, M. Nenova, A. Shestakov, "Deploying Post-Quantum Mutual TLS 1.3 with ML-KEM and ML-DSA: An Operational and Standards-Readiness Study of a Native-OpenSSL Gateway" | 2026 IEEE Conference on Standards for Communications and Networking (CSCN), London, Sep. 2026; Crossref page field "311-311"; DOI 10.1109/CSCN71666.2026.11772029; closed access | **Mutual TLS 1.3 with X25519MLKEM768 and ML-DSA-65 certificates on both peers**, native OpenSSL 3.6.2. Abstract reports about 2.9 times the classical single-core CPU cost and a median handshake of 4.57 ms on loopback; an ML-DSA-65 client certificate overflows 8 KB header buffers; OCSP stapling pushes the server flight past the initial congestion window. | ABSTRACT ONLY |
| K. Souvatzidaki, K. Limniotis, "Post-Quantum Key Exchange in TLS 1.3: Further Analysis on Performance of New Cryptographic Standards" | Cryptography (MDPI), vol. 9, no. 4, art. 73, 21 Nov 2025; DOI 10.3390/cryptography9040073; CC BY | TLS 1.3 handshake time for classical, pure-PQ and hybrid key exchange (Kyber, HQC, BIKE at three levels) with Dilithium level-3 certificates, packet loss 0-12%, OpenSSL 3.4 with OQS provider 0.8, single VM with namespaces, 500 handshakes per point. Median about 0.017-0.019 s for Kyber and P-256 alike up to 8% loss (Tables 2 and 4). Caution: the paper uses the provider's `kyber*` and `dilithium3` identifiers, so it is not clearly the final FIPS 203/204 encodings; handshake only; no RTT variation. | FULL TEXT (Internet Archive snapshot of the MDPI PDF) |
| M. Sosnowski et al., "The Performance of Post-Quantum TLS 1.3" | Companion of CoNEXT 2023, pp. 19-27; DOI 10.1145/3624354.3630585 | Emulated loss, bandwidth and delay; reports no drawback from hybrids. | ABSTRACT ONLY |
| J. A. Montenegro, R. Rios, J. Bonilla, "Comparative analysis of post-quantum handshake performance in QUIC and TLS protocols" | Computer Networks, vol. 275, art. 111957, Feb. 2026; DOI 10.1016/j.comnet.2025.111957 | Hybrid and PQ handshakes in TLS and QUIC under ideal and lossy conditions. | ABSTRACT ONLY |
| Rahul et al., "PQC Migration: End-to-End Performance Profiling of Post Quantum Cryptographic Algorithms in mTLS" | arXiv:2611.21206, submitted 16 Nov 2026. **Preprint, not peer-reviewed.** | Title names mTLS; abstract reports throughput, connection time, energy and CPU under varying network conditions and says hybrids degrade more on poor networks. | ABSTRACT ONLY |

**On scientific instruments, telemetry and data-acquisition links specifically.** Targeted searches (Crossref and web) found no peer-reviewed performance study of PQC or hybrid TLS for scientific-instrument or data-acquisition traffic. The nearest items are IoT/MQTT telemetry studies (B6, reference 5, and two further conference papers on MQTT over TLS that I saw only as Crossref titles) and reference 2, which measures adoption at a scientific computing centre. Not finding something in a few searches is weak evidence that it does not exist.

---

# Part C: has this comparison already been done?

Largely yes in its parts, not obviously as one combined study. Clearly covered already: the effect of larger post-quantum and hybrid handshake messages on TLS 1.3 handshake time under emulated delay and loss (B1 full text; Souvatzidaki and Limniotis full text; B5, Sosnowski et al. and Montenegro et al. at abstract level), including standardised ML-KEM, ML-DSA-65 and X25519MLKEM768 on current OpenSSL (B5); post-quantum certificate authentication cost and the congestion-window effect (B2); the finding that handshake overhead is diluted as transferred data grows, across payload sizes and loss rates (B4, though with simulated rather than real ML-DSA chains and without client certificates); mutual TLS with X25519MLKEM768 and ML-DSA-65 on both peers (Doynov et al., abstract only, loopback and operational focus; plus an unreviewed November 2026 preprint on mTLS under varying network conditions); and telemetry-style MQTT over TLS 1.3 under a latency-by-loss grid (B6, abstract only) and on an ESP32 (reference 5, abstract only). What I did not find in any single verified paper is a controlled three-way comparison (classical, pure PQC, hybrid) with mutual authentication, handshake and steady-state phases reported separately, payload size and impairment both varied, on instrument or data-acquisition style traffic, with tampering, replay and impersonation tests alongside the performance numbers; and I found nothing addressing scientific instruments at all. My confidence in that gap is moderate at best: four of the most relevant 2026 items were visible only as abstracts, the mTLS preprint may cover much of the combination, and this area produced many papers in 2025-2026 that a few searches will not exhaust. The safe framing is that the project is an application-specific, controlled combination and replication on standardised algorithms. Its headline results (overhead concentrated in the handshake, small on clean links, growing with loss and with small payloads) are already well established and should be presented as confirmation, not discovery.

---

## Sources consulted

- Crossref REST API records for every DOI above (`https://api.crossref.org/works/<doi>`) and Crossref title searches
- doi.org redirects for the five claimed identifiers
- IACR ePrint: https://eprint.iacr.org/2021/1563 , https://eprint.iacr.org/2019/1447 , https://eprint.iacr.org/2020/308 (PDFs read via Internet Archive snapshots)
- arXiv: https://arxiv.org/abs/2408.00054 , https://arxiv.org/abs/2611.21206 , https://arxiv.org/abs/2603.11006
- Europe PMC full-text XML for PMC11854752
- NDSS: https://www.ndss-symposium.org/wp-content/uploads/2020/02/24203.pdf , https://www.ndss-symposium.org/wp-content/uploads/madweb2024-10-paper.pdf
- Internet Archive snapshot of https://www.mdpi.com/2410-387X/9/4/73/pdf
- OpenAlex and Semantic Scholar API records (abstracts for references 4 and 5 and for Doynov et al.)
- TU Darmstadt repository, S. Paul's doctoral thesis (https://tuprints.ulb.tu-darmstadt.de/21368), used only to cross-check that its Chapter 7 reports the same Table 2 sizes and timings as the ePrint version of reference 1 (it does; the thesis writes "Dilithium3" where the ePrint writes "Dilithium4" for the level-3 set)
