# Contribution statement: facts and a draft

The assignment asks for an individual contribution statement, and the paper ends with a
"Statement on the Use of AI Tools" that is still a placeholder. Both are yours to write.
This file records what happened, so that what you write is accurate, and gives a draft
with blanks.

Check two things with the instructor before submitting:

1. **The rule on AI tools.** The brief does not mention them. Ask whether they are allowed
   and how their use must be declared.
2. **Solo work.** The brief says "students will work in groups". This project was done by
   one person.

## What the AI tools did (factual record)

| Part of the project | Who did it |
| --- | --- |
| Choice of topic and track (post-quantum / hybrid TLS for data acquisition) | You, with an initial plan written by ChatGPT |
| Rules of the project (no invented cryptography, no invented numbers, no silent substitution of algorithms) | You (stated in the initial plan) |
| Feasibility check of the plan and the reduced scope | Claude Code, approved by you |
| Design of the testbed (channel, three configurations, experiments, attack scenarios) | Claude Code |
| All source code in `orbit/`, `scripts/` and `tests/` (199 automated tests) | Claude Code |
| Running the experiments and producing `results/` | Claude Code, on your laptop in Docker |
| Analysis, figures and diagrams | Claude Code |
| Finding the literature and checking each reference against the publisher's record | Claude Code |
| `docs/` (methodology, findings, defence guide) | Claude Code |
| First draft of the research paper (`paper/research-paper.docx`) | Claude Code |
| Reading and checking the sources, the code and the results | **Still to do: you** |
| Final text of the paper | **Still to do: you** |
| Presentation and live demo | **Still to do: you** |

Limits of the AI work that you should know about:

- Five sources were read as abstracts only, not in full: Doynov et al. [15], Dubetskyy and
  Cano [14], Iqbal et al. [18] (and two that were later removed from the paper). The paper
  cites them only for what their abstracts state. Doynov et al. is the closest work to this
  project, so the "research gap" paragraph depends on it. Read it before you defend the gap.
- An unreviewed preprint, arXiv:2611.21206, covers a related question. It is not cited.
  Read it and decide whether it changes the gap statement.
- No number in the paper was typed from memory: every one comes from
  `results/processed/summary.md`, which `orbit/analysis.py` generates from the raw CSV files.

## Draft statement (fill the blanks, delete what is not true)

> This project was carried out by one student. I chose the problem and the track, set the
> rules of the project and decided its scope. I used AI tools as follows. ChatGPT produced
> an initial project plan. Claude Code (Anthropic) wrote the testbed code and its tests,
> ran the experiments, produced the figures and wrote the first draft of this paper, under
> my direction. I [reviewed the code / re-ran the experiments with `./run.sh all` /
> checked the numbers in the paper against `results/processed/summary.md` / read the cited
> papers / rewrote sections ___ ]. I am responsible for the content of the paper and can
> explain every part of the implementation.

Only keep the items in brackets that you have really done by the time you submit.
