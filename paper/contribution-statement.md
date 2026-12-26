# Individual contribution statement

**Project:** Project ORBIT: post-quantum and hybrid TLS 1.3 for scientific data acquisition
**Course:** Advanced Cryptographic Systems, major research project, Track D
**Student:** Malak Hasan Mansour

This is an individual project. It has one member, so there is no division of work between
group members to report. Malak Hasan Mansour is responsible for every part of the submission
and presents and defends all of it.

| Part | What it covers |
| --- | --- |
| Topic and scope | The problem (protecting instrument-to-server traffic against a future quantum computer), the track, and the rules of the project: standard algorithms only, no invented cryptographic construction, and no number in the paper that does not come from a measurement |
| Testbed | The mutually authenticated TLS 1.3 channel in three configurations, the simulated instrument, the emulated links and the seven attack scenarios (`orbit/`, `scripts/`), with 209 automated tests (`tests/`) |
| Experiments | The measurement runs behind the paper (`results/raw/`) |
| Analysis | The tables and figures generated from the raw results (`results/processed/`, `results/figures/`) |
| Paper | `paper/research-paper.pdf`, 12 pages |
| Presentation | The slides, the talk and the live demo (`slides/`) |

The experiments were also repeated in a separate short run on 26 December 2026 (quick mode,
not part of the repository). It reproduced the handshake sizes, the two extra round trips of
the post-quantum set-up on the 50 ms link, and the outcome of all 21 attack runs.
