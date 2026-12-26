# Project ORBIT talk (HTML)

Builds `~/Desktop/Malak System/Assets/crypto_orbit_talk.html`: one offline file, fonts inside, 19 slides.
Keys: arrows or space for the next step, F full screen, P presenter window (script and timer), N script under the slide, Ctrl+P prints a 19-page PDF.

- `notes.py`: what to say on each slide. `[click]` marks a click step.
- `build.py`: the slides (writes `deck/project/slides/*.html` and `deck/project/deck.json`). Numbers come from `results/processed/summary.md`.
- `sketch.py`: the hand-drawn shapes (wobbly strokes, hachure fills) used by the drawing slides: threat, jobs, hybrid, sizes, roundtrips, replay.
  The two chart slides (`fix`, `scale`) are plain bars and lines.
- `fonts/`: the embedded fonts. The hand lettering is Patrick Hand (SIL Open Font License, `fonts/PatrickHand-OFL.txt`).
- `deck/project/deck.css`: colours, type and animations (the Chapter 10 talk's stylesheet plus a block of ORBIT additions at the end).
- `html_build.py`: bundles everything into the single HTML file.

Rebuild after a change:

    cd ~/Desktop/project-orbit/slides/talk-html
    python3 build.py && python3 html_build.py "$HOME/Desktop/Malak System/Assets/crypto_orbit_talk.html"

Edit here, never the built HTML. The PowerPoint version in `slides/` is a separate, more detailed deck with the same numbers.
