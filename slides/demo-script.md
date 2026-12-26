# Presentation and live demo script

Slides: `slides/project-orbit-slides.pptx` (19 slides). It is the HTML talk as a PowerPoint file:
the same slides, the same click steps, and the script in the speaker notes.
The slides are pictures of the talk, so change the talk (`slides/talk-html/`) and rebuild; the
steps are in `slides/talk-html/README.md`.

## Timing (target 13 minutes, limit 15)

| Slides | Topic | Minutes |
| --- | --- | --- |
| 1–3 | Title, the problem, the questions | 1.5 |
| 4–7 | The two jobs of a handshake, the channel, the configurations, hybrid | 2.5 |
| 8–14 | Results: sizes, bytes, round trips, the window, the remedy, after set-up, many devices | 4.5 |
| 15–16 | Attacks, the replay | 1.5 |
| 17 | **Live demo** | 2 |
| 18–19 | Limits, wrap-up | 1 |

If you are short of time, skip slide 14 and run the demo for `pqc` only.

## Before the session (10 minutes earlier)

1. Start Docker Desktop and wait until it is running.
2. Open a terminal in the repo, font size large, and warm everything up:
   ```bash
   cd ~/Desktop/project-orbit
   ./run.sh build          # only rebuilds if something changed
   ./run.sh demo hybrid    # one dry run, so the image and certificates are ready
   clear
   ```
3. Keep the slides on slide 17 in a second window.

No network is needed: everything runs inside the container on this laptop.

## The demo (about 2 minutes)

**Step 1. Classical.** Run `./run.sh demo classical`.
Say: "This is today's practice. Look at the first block: TLS 1.3, key exchange X25519,
and both sides proved their identity with ECDSA. Mutual authentication: the device has
a certificate too."

**Step 2. Post-quantum.** Run `./run.sh demo pqc`.
Say: "Same program, one setting changed. The key exchange is now MLKEM768 and both
signatures are mldsa65. No classical algorithm is left. These are the FIPS 203 and 204
standards from OpenSSL 3.5; I did not implement any cryptography myself."
Point at block 2: "Five measurements from detector-01, each acknowledged by the server
in a fraction of a millisecond, the same as in the classical run."

**Step 3. The attacks.** Scroll to block 3 of the same output.
Say: "Seven attacks run against the live server right now."
- "A modified measurement: the AES-GCM tag fails, the server sends a bad_record_mac alert."
- "An old measurement replayed in a new session: BLOCKED by my sequence check, stored once."
- "The same replay with my check switched off: SUCCEEDED, stored twice. This is the
  control. It proves that TLS alone does not stop this attack."
- "A device with a certificate from an untrusted authority, and a fake server: no session."
- "A real device that labels its data with another device's name: rejected."

**Step 4. Hybrid (if time).** Run `./run.sh demo hybrid`.
Say: "The proposed first stage: key exchange X25519MLKEM768, certificates still ECDSA.
Recorded traffic is protected, and the cost is almost nothing."

**Optional.** `./run.sh test` shows 209 automated tests passing in about 15 seconds.

## What the output looks like (use this if Docker fails)

Recorded on 5 Dec 2026 with `./run.sh demo pqc` (shortened: the real output also prints the defence and the evidence for each attack):

```
=== Post-quantum ===
ML-KEM-768 (FIPS 203) key establishment, ML-DSA-65 (FIPS 204) certificates. No classical algorithm.

1. Secure session
   protocol        TLSv1.3, TLS_AES_256_GCM_SHA384
   key exchange    MLKEM768
   server proved its identity with   mldsa65
   device proved its identity with   mldsa65
   session ready after 8.4 ms (TLS handshake 6.5 ms)

2. Measurements from detector-01
   #1   3.326 V  25.23 °C  18014 counts   ->  accepted in 0.16 ms
   ...
3. Attacks against the live server
   Measurement modified in transit                         BLOCKED
   Encrypted record re-sent on the wire                    BLOCKED
   Old measurement resubmitted in a new session            BLOCKED
   Same replay, server replay guard switched off (control) SUCCEEDED (expected)
   Device certificate from an untrusted CA                 BLOCKED
   Fake acquisition server                                 BLOCKED
   Authenticated device claims another device's ID         BLOCKED
```

The times in a live run differ a little each time. That is normal; the numbers on the
slides are medians of many runs.

If the demo cannot run at all, show this block and the figures in `results/figures/`.

## Likely questions

Answers are in `docs/defence-guide.md`. The three most likely:

1. **Why is the hybrid authentication still classical?** A signature only has to resist
   forgery at the moment of the handshake, so there is no "record now, forge later".
   Key exchange is different: recorded traffic can be decrypted later. So key exchange
   is urgent and authentication is stage 2.
2. **Why five round trips?** TCP may send 10 packets before the first acknowledgement.
   The post-quantum certificate flight needs 11 or 12, in both directions (slide 11).
3. **What is new here?** Not the algorithms. The application (instrument links with
   mutual authentication on the final standards), and the penalty traced to its cause and cut
   to under 4 ms on the tested link.
