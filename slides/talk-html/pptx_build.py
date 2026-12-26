"""Build the PowerPoint version of the talk from the HTML talk itself.

    python3 pptx_build.py <talk.html> <out.pptx>

Every slide of the HTML talk is photographed in headless Chrome at each click step
(1920 x 1080, the size the talk is designed for). In PowerPoint, step 0 is the slide and
each later step is a picture of only the part that changed, laid over the slide and set to
fade in on a click. So the PowerPoint has the same slides, the same click steps and the
same look as the HTML talk, and the script of notes.py is in the speaker notes.

Needs Google Chrome, Pillow and node with pptxgenjs (`cd .. && npm install`).
"""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

from notes import NOTES

HERE = Path(__file__).resolve().parent
SLIDES = HERE / "deck" / "project" / "slides"
W, H = 1920, 1080
PAD = 6                       # pixels kept around a changed region
AUTHOR = "Malak Hasan Mansour"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


def plain(markup: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def describe(name: str) -> tuple[str, str]:
    """Title of a slide and its text, for the picture's alternative text."""
    source = (SLIDES / f"{name}.html").read_text(encoding="utf-8")
    heading = re.search(r"<h[12][^>]*>(.*?)</h[12]>", source, re.S)
    title = plain(heading.group(1)) if heading else name
    return title, plain(source)[:1800]


def shoot(job: tuple[str, int, int, Path]) -> Path:
    page, slide, step, out = job
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        f"--user-data-dir={profile}", f"--window-size={W},{H}", "--virtual-time-budget=8000",
                        f"--screenshot={out}", f"file://{page}#{slide}.{step}"],
                       check=True, capture_output=True, timeout=120)
    return out


def main() -> int:
    talk, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    deck = json.loads((HERE / "deck" / "project" / "deck.json").read_text())
    order = deck["order"]
    work = Path(tempfile.mkdtemp(prefix="orbit-pptx-"))

    # the talk without its on-screen key hints
    page = work / "talk.html"
    page.write_text(talk.read_text(encoding="utf-8").replace(
        "</head>", "<style>#hint, #notes { display: none !important; }</style></head>", 1), encoding="utf-8")

    jobs = [(page, i + 1, step, work / f"{i + 1:02d}-{step}.png")
            for i, name in enumerate(order) for step in range(NOTES[name].count("[click]") + 1)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(shoot, jobs))

    slides = []
    for i, name in enumerate(order):
        title, text = describe(name)
        steps = NOTES[name].count("[click]") + 1
        frames = [Image.open(work / f"{i + 1:02d}-{step}.png").convert("RGB") for step in range(steps)]
        if any(frame.size != (W, H) for frame in frames):
            raise SystemExit(f"{name}: screenshot is {frames[0].size}, expected {(W, H)}")
        images = [{"file": str(work / f"{i + 1:02d}-0.png"), "x": 0, "y": 0, "w": W, "h": H}]
        shown = frames[0].copy()
        for step in range(1, steps):
            box = ImageChops.difference(frames[step - 1], frames[step]).getbbox()
            if box is None:
                raise SystemExit(f"{name}: click {step} changes nothing on the slide")
            box = (max(0, box[0] - PAD), max(0, box[1] - PAD), min(W, box[2] + PAD), min(H, box[3] + PAD))
            piece = work / f"{i + 1:02d}-{step}-part.png"
            frames[step].crop(box).save(piece, optimize=True)
            images.append({"file": str(piece), "x": box[0], "y": box[1], "w": box[2] - box[0], "h": box[3] - box[1]})
            shown.paste(frames[step].crop(box), box[:2])
            if ImageChops.difference(shown, frames[step]).getbbox() is not None:
                raise SystemExit(f"{name}: pieces up to click {step} do not rebuild the slide")
        slides.append({"name": name, "title": title, "alt": f"{title}. {text}", "notes": NOTES[name],
                       "background": "%02X%02X%02X" % frames[0].getpixel((4, 4)), "images": images})

    manifest = work / "manifest.json"
    manifest.write_text(json.dumps({"title": deck["title"], "author": AUTHOR, "slides": slides}))
    subprocess.run(["node", str(HERE / "pptx_build.js"), str(manifest), str(out)], check=True)
    shutil.rmtree(work)
    print(f"{out}: {len(slides)} slides, {len(jobs) - len(slides)} click steps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
