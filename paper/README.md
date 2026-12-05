# The research paper

| File | What it is |
| --- | --- |
| `research-paper.docx` | The paper: US Letter, 12 pages, IEEE-style references |
| `content.js` | All text, tables and references of the paper, as data |
| `build_paper.js` | Turns `content.js` into the Word file |
| `diagrams.py` | Draws the three figures made only for the paper (`figures/`) |
| `contribution-statement.md` | Facts and a draft for the contribution and AI-use statements |

The other data figures come from `results/figures/` and are drawn by `orbit/analysis.py`.

## Rebuild

```bash
./run.sh python paper/diagrams.py      # only if a diagram changed
cd paper && npm install                # once
node build_paper.js                    # writes research-paper.docx
```

**Rebuilding overwrites `research-paper.docx`.** Choose one way of editing and keep to it:
either edit `content.js` and rebuild, or edit the Word file by hand and never rebuild again.

## Page limit

The brief allows 8 to 12 pages. The paper is 12 pages with about a quarter of the last page
free. Figures and tables are placed so that pages fill up, so after any change to the text
check the page count again. If it runs over, cut words; do not shrink the type or margins.

Removed to fit the limit (all still in the repository): the bar chart of handshake bytes and
processor time (`results/figures/fig1_handshake_cost.png`), the latency table (section 3 of
`results/processed/summary.md`), and three sources that were cited only in passing.

## Mapping to the brief

| Required section | In the paper |
| --- | --- |
| Title, Abstract | Page 1 |
| Introduction | Section 1 |
| Problem Statement | Section 2 |
| Literature Review (at least 5 papers, research gap) | Section 3, Table 1 |
| Proposed Solution | Section 4, Fig. 1, Table 2 |
| Methodology (mathematical model, architecture, algorithms, implementation) | Section 5, equations 1 to 5, Fig. 2, Table 3 |
| Experimental Results | Section 6, Fig. 3 to 5, Tables 4 and 5 |
| Comparison with at least two existing approaches | Section 7, Table 6 |
| Security Analysis (attacks, weaknesses, limitations, assumptions) | Section 8, Table 7 |
| Conclusion and Future Work | Section 9 |
| References (IEEE style) | 23 references |

## Before you submit

- [ ] Fill in the name and section on page 1.
- [ ] Ask the instructor about the rule on AI tools and about working alone (the brief says groups).
- [ ] Write the "Statement on the Use of AI Tools" and the contribution statement
      (see `contribution-statement.md`).
- [ ] Read Doynov et al. [15] in full, and the preprint arXiv:2611.21206, and confirm the
      research-gap paragraph in Section 3.
- [ ] Read the paper against `docs/findings.md` and rewrite it in your own words where you
      would say it differently. You must be able to explain every sentence.
- [ ] Check that the page count is still at most 12.
- [ ] Export to PDF if the submission asks for one.
