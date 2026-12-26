"""Make the web addresses in the exported PDF clickable.

    python3 paper/add_pdf_links.py paper/research-paper.docx exported.pdf paper/research-paper.pdf

LibreOffice 7.3 drops the hyperlinks of the Word file when it exports to PDF. This script
reads the link targets from the Word file, finds the same text in the PDF (word positions
from poppler's `pdftotext -bbox`) and puts a link over it. Needs `pypdf` and poppler.
"""
import re
import subprocess
import sys
import zipfile
from html import unescape

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link

WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')


def targets(docx: str) -> list[str]:
    rels = zipfile.ZipFile(docx).read("word/_rels/document.xml.rels").decode()
    return sorted(set(re.findall(r'relationships/hyperlink" Target="(https?://[^"]+)"', rels)), key=len, reverse=True)


def pages(pdf: str) -> list[tuple[float, list[tuple[float, float, float, float, str]]]]:
    xhtml = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True, check=True).stdout
    out = []
    for height, body in re.findall(r'<page width="[\d.]+" height="([\d.]+)">(.*?)</page>', xhtml, re.S):
        words = [(float(a), float(b), float(c), float(d), unescape(text)) for a, b, c, d, text in WORD.findall(body)]
        out.append((float(height), words))
    return out


def main() -> int:
    docx, exported, out = sys.argv[1:4]
    urls = targets(docx)
    writer = PdfWriter(clone_from=PdfReader(exported))
    placed = 0
    for number, (height, words) in enumerate(pages(exported)):
        for i, (x0, y0, x1, y1, text) in enumerate(words):
            for url in urls:
                # a long address may be split over two lines; each piece gets its own rectangle
                pieces = [(x0, y0, x1, y1)]
                if text.rstrip(".,;)") != url:
                    nxt = words[i + 1] if i + 1 < len(words) else None
                    if not (nxt and url.startswith(text) and (text + nxt[4]).rstrip(".,;)") == url):
                        continue
                    pieces.append(nxt[:4])
                for a, b, c, d in pieces:
                    writer.add_annotation(page_number=number, annotation=Link(
                        rect=(a, height - d, c, height - b), border=[0, 0, 0], url=url))
                placed += 1
                break
    writer.write(out)
    print(f"{out}: {placed} link(s) for {len(urls)} address(es)")
    return 0 if placed >= len(urls) else 1


if __name__ == "__main__":
    raise SystemExit(main())
