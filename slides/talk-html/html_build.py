"""Bundle the slides into one offline HTML presentation."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "deck", "project")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "crypto_orbit_talk.html")

deck = json.load(open(os.path.join(ROOT, "deck.json")))
deck_css = open(os.path.join(ROOT, "deck.css")).read()
fonts_css = open(os.path.join(HERE, "fonts", "embedded-fonts.css")).read()

ICON = ('<svg class="fixicon" viewBox="0 0 24 24" width="64" height="64" fill="none" stroke="#2563C9" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z"/><path d="M8.5 12l2.5 2.5 4.5-5"/></svg>')

sections = []
for sid in deck["order"]:
    s = open(os.path.join(ROOT, "slides", sid + ".html")).read().strip()
    s = s.replace('<x-icon name="Verified" class="fixicon"></x-icon>', ICON)
    s = s.replace('<p class="n bignum c-alice">28</p>',
                  '<p class="bignum c-alice" data-countup="28" data-dur="8.6" data-delay="0.5">28</p>')
    assert "<x-" not in s, sid
    sections.append(s)

RUNTIME_CSS = r"""
* { margin: 0 }
html, body { height: 100%; background: #0E1120; overflow: hidden; }
body.idle, body.idle * { cursor: none !important; }
#stage { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: center center; }
#stage > section { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: hidden; display: none; isolation: isolate; }
#stage > section.active { display: flex; }
aside { display: none !important; }
p, li, h1, h2, h3 { overflow-wrap: break-word; text-wrap: pretty; }
.fixicon { flex-shrink: 0; }
#bar { position: fixed; left: 0; bottom: 0; height: 5px; background: #E9B949; width: 0; transition: width .3s ease; z-index: 5; }
#hint { position: fixed; left: 50%; bottom: 22px; transform: translateX(-50%); background: rgba(14,17,32,.88); color: #F3EFE6;
  font: 16px/1.4 'Nunito Sans', Arial, sans-serif; padding: 10px 18px; border-radius: 10px; z-index: 6; transition: opacity .6s; white-space: nowrap; }
#hint b { color: #E9B949; }
#hint.gone { opacity: 0; pointer-events: none; }
#notes { position: fixed; left: 0; right: 0; bottom: 0; max-height: 34vh; overflow: auto; background: rgba(14,17,32,.94); color: #D9DCE8;
  font: 18px/1.5 'Nunito Sans', Arial, sans-serif; padding: 16px 28px 22px; z-index: 6; display: none; }
#notes.on { display: block; }
.seg { margin-bottom: 10px; opacity: .45; }
.seg.now { opacity: 1; color: #FFFFFF; }
.ck { color: #E9B949; font-weight: 700; font-size: .85em; letter-spacing: 1px; }
@media print {
  @page { size: 1920px 1080px; margin: 0; }
  html, body { background: none; overflow: visible; height: auto; }
  #stage { position: static; transform: none !important; width: 1920px; height: auto; }
  #stage > section { display: flex !important; position: relative; break-after: page; page-break-after: always; }
  .fragment { opacity: 1 !important; }
  *, *::before, *::after { animation: none !important; transition: none !important; }
  #bar, #hint, #notes { display: none !important; }
}
"""

RUNTIME_JS = r"""
(function () {
  var stage = document.getElementById('stage');
  var slides = Array.prototype.slice.call(stage.querySelectorAll(':scope > section'));
  var cur = -1, step = 0, tStart = null, pw = null;
  function frags(s) { return Array.prototype.slice.call(s.querySelectorAll('.fragment')); }
  var steps = slides.map(function (s) {
    var seen = {}; frags(s).forEach(function (f) { seen[+f.getAttribute('data-fragment-index') || 0] = 1; });
    return Object.keys(seen).map(Number).sort(function (a, b) { return a - b; });
  });
  var notes = slides.map(function (s) { var a = s.querySelector('aside'); return a ? a.textContent.trim() : ''; });
  var titles = slides.map(function (s) { var h = s.querySelector('h1, h2'); return h ? h.textContent.trim() : ''; });
  function esc(t) { return t.replace(/[&<>]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]; }); }

  function fit() {
    var k = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.transform = 'translate(-50%, -50%) scale(' + k + ')';
  }
  function applyFragments() {
    var lim = step > 0 ? steps[cur][step - 1] : -Infinity;
    frags(slides[cur]).forEach(function (f) {
      var i = +f.getAttribute('data-fragment-index') || 0;
      f.classList.toggle('visible', i <= lim);
      f.classList.toggle('current-fragment', i === lim);
    });
  }
  function countUp(el, instant) {
    var N = +el.getAttribute('data-countup'), dur = +el.getAttribute('data-dur') * 1000, delay = +(el.getAttribute('data-delay') || 0) * 1000;
    var token = {}; el._cu = token;
    if (instant) { el.textContent = N; return; }
    var t0 = Date.now() + delay; el.textContent = '0';
    var iv = setInterval(function () {
      if (el._cu !== token) { clearInterval(iv); return; }
      var p = Math.min(1, Math.max(0, (Date.now() - t0) / dur));
      el.textContent = Math.round(N * p);
      if (p >= 1) clearInterval(iv);
    }, 40);
  }
  function restart(s) {
    s.querySelectorAll('svg').forEach(function (v) {
      if (v.setCurrentTime) { try { v.setCurrentTime(0); v.unpauseAnimations(); } catch (e) {} }
    });
    s.querySelectorAll('[data-countup]').forEach(function (el) { countUp(el, false); });
  }
  function show(n, st) {
    n = Math.max(0, Math.min(slides.length - 1, n));
    if (n !== cur) {
      slides.forEach(function (s, i) { s.classList.toggle('active', i === n); });
      cur = n; restart(slides[n]);
    }
    step = Math.max(0, Math.min(steps[n].length, st));
    applyFragments(); update();
  }
  function next() {
    if (tStart === null) tStart = Date.now();
    if (step < steps[cur].length) show(cur, step + 1);
    else if (cur < slides.length - 1) show(cur + 1, 0);
  }
  function prev() {
    if (step > 0) show(cur, step - 1);
    else if (cur > 0) show(cur - 1, steps[cur - 1].length);
  }

  function notesHTML() {
    var segs = notes[cur].split('[click]');
    return segs.map(function (t, i) {
      var cls = i === step ? 'seg now' : 'seg';
      return '<div class="' + cls + '">' + (i > 0 ? '<span class="ck">CLICK ' + i + ' &#9656;</span> ' : '') +
        esc(t.trim()).replace(/\n\n/g, '<br><br>') + '</div>';
    }).join('');
  }
  var notesBox = document.getElementById('notes');
  function update() {
    document.getElementById('bar').style.width = ((cur + 1) / slides.length * 100) + '%';
    if (history.replaceState) history.replaceState(null, '', '#' + (cur + 1) + (step ? '.' + step : ''));
    if (notesBox.classList.contains('on')) {
      notesBox.innerHTML = notesHTML();
      var now = notesBox.querySelector('.now'); if (now) now.scrollIntoView({ block: 'nearest' });
    }
    renderPresenter();
  }

  // presenter window: script with the current part highlighted, next slide, timer
  var PRESENTER = '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Presenter: Chapter 10 talk</title><style>' +
    'body{margin:0;background:#0E1120;color:#D9DCE8;font:20px/1.5 "Nunito Sans",Arial,sans-serif;display:flex;flex-direction:column;height:100vh}' +
    'header{display:flex;align-items:center;gap:18px;padding:14px 22px;background:#1C2138;flex-wrap:wrap}' +
    '#pos{font-weight:700;color:#E9B949}#title{font-weight:700;color:#fff;flex:1;min-width:200px}' +
    '#clock{font:700 30px/1 monospace;color:#fff}button{font:inherit;font-size:16px;padding:6px 14px;border-radius:8px;border:0;background:#E9B949;color:#1C2138;cursor:pointer}' +
    'main{flex:1;overflow:auto;padding:18px 26px}.seg{margin-bottom:14px;opacity:.4}.seg.now{opacity:1;color:#fff;font-size:24px}' +
    '.ck{color:#E9B949;font-weight:700;font-size:.8em;letter-spacing:1px}footer{padding:10px 22px;background:#1C2138;font-size:17px}' +
    '</style></head><body><header><span id="pos"></span><span id="title"></span><span id="clock">0:00</span>' +
    '<button id="reset">Reset timer</button><button id="prev">&#9664; Back</button><button id="next">Next &#9654;</button></header>' +
    '<main id="script"></main><footer>Next slide: <span id="nexttitle"></span></footer></body></html>';
  function openPresenter() {
    pw = window.open('', 'ch10presenter', 'width=1000,height=760');
    if (!pw) { flashHint('Your browser blocked the presenter window: allow pop-ups for this file, then press P again.'); return; }
    pw.document.open(); pw.document.write(PRESENTER); pw.document.close();
    pw.document.addEventListener('keydown', onKey);
    pw.document.getElementById('prev').onclick = prev;
    pw.document.getElementById('next').onclick = next;
    pw.document.getElementById('reset').onclick = function () { tStart = Date.now(); tickClock(); };
    if (tStart === null) tStart = Date.now();
    renderPresenter(); tickClock();
  }
  function renderPresenter() {
    if (!pw || pw.closed) return;
    var d = pw.document;
    d.getElementById('pos').textContent = 'Slide ' + (cur + 1) + ' / ' + slides.length +
      (steps[cur].length ? '  ·  click ' + step + ' / ' + steps[cur].length : '');
    d.getElementById('title').textContent = titles[cur];
    var sc = d.getElementById('script'); sc.innerHTML = notesHTML();
    var now = sc.querySelector('.now'); if (now) now.scrollIntoView({ block: 'center' });
    d.getElementById('nexttitle').textContent = cur < slides.length - 1 ? titles[cur + 1] : 'end of the talk';
  }
  function tickClock() {
    if (!pw || pw.closed || tStart === null) return;
    var s = Math.floor((Date.now() - tStart) / 1000);
    pw.document.getElementById('clock').textContent = Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2);
  }
  setInterval(tickClock, 1000);

  var hint = document.getElementById('hint'), hintTimer = null;
  function flashHint(html) {
    if (html) hint.innerHTML = html;
    hint.classList.remove('gone'); clearTimeout(hintTimer);
    hintTimer = setTimeout(function () { hint.classList.add('gone'); }, 6000);
  }
  var HELP = hint.innerHTML;
  function toggleFs() {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
  }
  function onKey(e) {
    var k = e.key;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'PageDown' || k === 'Enter' || (k === ' ' && !e.shiftKey)) { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp' || k === 'Backspace' || (k === ' ' && e.shiftKey)) { e.preventDefault(); prev(); }
    else if (k === 'Home') show(0, 0);
    else if (k === 'End') show(slides.length - 1, steps[slides.length - 1].length);
    else if (k === 'f' || k === 'F') toggleFs();
    else if (k === 'n' || k === 'N') { notesBox.classList.toggle('on'); update(); }
    else if (k === 'p' || k === 'P') openPresenter();
    else if (k === '?' || k === 'h' || k === 'H') flashHint(HELP);
  }
  document.addEventListener('keydown', onKey);
  stage.addEventListener('click', function () { next(); });
  window.addEventListener('resize', fit);
  window.addEventListener('beforeprint', function () {
    document.querySelectorAll('svg').forEach(function (v) { if (v.setCurrentTime) { try { v.setCurrentTime(60); } catch (e) {} } });
    document.querySelectorAll('[data-countup]').forEach(function (el) { countUp(el, true); });
  });
  var idle = null;
  document.addEventListener('mousemove', function () {
    document.body.classList.remove('idle'); clearTimeout(idle);
    idle = setTimeout(function () { document.body.classList.add('idle'); }, 2500);
  });

  fit();
  var m = /^#(\d+)(?:\.(\d+))?$/.exec(location.hash || '');
  show(m ? +m[1] - 1 : 0, m && m[2] ? +m[2] : 0);
  flashHint(HELP);
})();
"""

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{deck['title']}</title>
<style>
{fonts_css}
</style>
<style>
{deck_css}
</style>
<style>
{RUNTIME_CSS}
</style>
</head>
<body>
<div id="stage">
{chr(10).join(sections)}
</div>
<div id="bar"></div>
<div id="notes" aria-live="polite"></div>
<div id="hint"><b>&#8594;</b> or space: next step &#160;·&#160; <b>&#8592;</b> back &#160;·&#160; <b>F</b> full screen &#160;·&#160; <b>P</b> presenter window (script + timer) &#160;·&#160; <b>N</b> script under the slide &#160;·&#160; <b>Ctrl+P</b> save as PDF</div>
<script>
{RUNTIME_JS}
</script>
</body>
</html>
"""
open(OUT, "w").write(page)
print(OUT, len(page) // 1024, "KB")
