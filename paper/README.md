# The research paper

| File | What it is |
| --- | --- |
| `research-paper.docx` | The paper: US Letter, 12 pages, IEEE-style references |
| `research-paper.pdf` | The same paper as PDF (export of 27 Dec) |
| `content.js` | All text, tables and references of the paper, as data |
| `build_paper.js` | Turns `content.js` into the Word file |
| `add_pdf_links.py` | Makes the web addresses in the exported PDF clickable |
| `diagrams.py` | Draws the three figures made only for the paper (`figures/`) |
| `contribution-statement.md` | The individual contribution statement |

The other data figures come from `results/figures/` and are drawn by `orbit/analysis.py`.

## Rebuild

```bash
./run.sh python paper/diagrams.py      # only if a diagram changed
cd paper && npm install                # once
node build_paper.js                    # writes research-paper.docx
soffice --headless --convert-to pdf --outdir /tmp research-paper.docx
python3 add_pdf_links.py research-paper.docx /tmp/research-paper.pdf research-paper.pdf   # needs pypdf, poppler
```

**Rebuilding overwrites `research-paper.docx`.** Choose one way of editing and keep to it:
either edit `content.js` and rebuild, or edit the Word file by hand and never rebuild again.

## Page limit

The brief allows 8 to 12 pages. The paper is 12 pages and the last page is nearly full, so
any added text has to be paid for with a cut somewhere else. Figures and tables are placed so that pages fill up, so after any change to the text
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

- [ ] Read Doynov et al. [15] in full, and the preprint arXiv:2611.21206, and confirm the
      research-gap paragraph in Section 3. The paper is closed access and nobody on this project
      has read more than its abstract; Table 1 says so in its note.
- [ ] Section 5.3 gives the address of the GitHub repository, so the repository has to be
      public when the paper is handed in.
- [ ] Read the paper against `docs/findings.md` and rewrite it in your own words where you
      would say it differently. You must be able to explain every sentence.
- [ ] Check that the page count is still at most 12.
- [ ] Export to PDF again if you change the Word file (`research-paper.pdf` is the 27 Dec export).
