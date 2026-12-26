"""Project ORBIT talk: writes deck/project/slides/*.html and deck/project/deck.json (1920 x 1080 canvas).
Numbers are copied from results/processed/summary.md, the same values as the paper."""
import base64, html, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from notes import NOTES

ROOT = os.path.join(HERE, "deck")
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
os.makedirs(os.path.join(ROOT, "project", "slides"), exist_ok=True)
import sketch as sk
T = sk.text
BLUE, ORANGE, GREEN, EVE = "#2563C9", "#D96F1C", "#2E7D4F", "#B0306A"
VIOLET, GOLD, MUTED, LINE = "#6B4FBB", "#E9B949", "#4A4F63", "#B9B4A6"
PAPER, PINKBG, BLUEBG, ORANGEBG, GREENBG, GOLDBG, VIOLETBG = "#FFFDF8", "#F6E3EA", "#DCE7F8", "#FBE4D0", "#DDEFE3", "#F8E7B4", "#E4DDF7"

def svg(label, parts):
    """A full-canvas drawing layer: coordinates are slide pixels."""
    return (f'<svg class="lbl sk" style="left:0;top:0" width="1920" height="1080" viewBox="0 0 1920 1080" role="img" aria-label="{label}">'
            + "".join(parts) + "</svg>")
def grp(inner, fx=None, delay=0, i=0):
    """Drawn when the slide opens (i = order), or on click step fx."""
    if fx is not None: return f'<g class="fragment f-draw" data-fragment-index="{fx}" style="--d:{delay}s">{inner}</g>'
    return f'<g class="sk-in" style="--i:{i}">{inner}</g>'

def aside(sid): return "<aside>" + html.escape(NOTES[sid], quote=False) + "</aside>"
def fxa(fx):
    """fx = (index, effect, delay) -> (class, data attribute, style)"""
    if not fx: return "", "", ""
    fx = list(fx) + [None, None]
    idx, eff, delay = fx[0], fx[1] or "f-fade", fx[2]
    return f" fragment {eff}", f' data-fragment-index="{idx}"', (f"animation-delay:{delay}s;" if delay is not None else "")
def lbl(text, x, y, w, cls="", style="", align="left", fx=None):
    fc, fd, fs = fxa(fx)
    return f'<p class="lbl {cls}{fc}"{fd} style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;text-align:{align};{style}{fs}">{text}</p>'
def div(cls, style, inner="", fx=None):
    fc, fd, fs = fxa(fx)
    return f'<div class="{cls}{fc}"{fd} style="{style}{fs}">{inner}</div>'
def header(eyebrow, title): return f'<p class="eyebrow">{eyebrow}</p>\n<h2>{title}</h2>'
def card(title, body, fx=None, cls="card cardpad7", style="", tcls="h32"):
    return div(cls, style, f'<h3 class="{tcls}">{title}</h3><p class="body28">{body}</p>', fx=fx)
def dot(color): return f'<span class="cdot" style="background:{color}"></span>'
def page(sid, parts, dark=False):
    cls = ' class="dark"' if dark else ""
    slides[sid] = "\n".join([f'<section id="{sid}"{cls} data-transition="fade">'] + parts + [aside(sid), "</section>"])

slides = {}

# ---------------------------------------------------------------- 1 cover
ax, bx, ex, ey, wy = 1290, 1700, 1495, 760, 470
def disc(cx, cy, bg, letter, i):
    return div("disc arrive", f"left:{cx-64}px;top:{cy-64}px;width:128px;height:128px;background:{bg};--i:{i};", f'<p class="disc-l">{letter}</p>')
page("cover", [
    '<p class="eyebrow">Advanced Cryptography · Major research project</p>',
    '<h1 style="width:1000px">What does it cost to make an instrument link quantum-safe?</h1>',
    '<p class="cover-sub">Post-quantum and hybrid TLS 1.3 for scientific data acquisition</p>',
    div("wire", f"left:{ax+64}px;top:{wy-2}px;width:{bx-ax-128}px"), div("tap", f"left:{ex-2}px;top:{wy+4}px;height:{ey-64-wy-8}px"),
    disc(ax, wy, BLUE, "I", 1), disc(bx, wy, ORANGE, "S", 2), disc(ex, ey, EVE, "E", 3),
    lbl("instrument", ax - 110, wy + 78, 220, "small on-dark-muted arrive", "--i:1;", "center"),
    lbl("server", bx - 110, wy + 78, 220, "small on-dark-muted arrive", "--i:2;", "center"),
    lbl("records today, decrypts later", ex - 220, ey + 78, 440, "small on-dark-muted arrive", "--i:3;", "center"),
    lbl('Malak Hasan Mansour', 128, 900, 900, "body30 on-dark"),
], dark=True)

# ---------------------------------------------------------------- 2 threat
page("threat", [header("The problem", "Record now, decrypt later"),
    svg("Today an attacker copies the encrypted traffic between instrument and server. Years later a quantum computer decrypts the copy.", [
        grp(T(128, 322, "TODAY", 34, BLUE, "start", 700)
            + sk.rect(128, 350, 230, 110, fill=PAPER) + T(243, 416, "instrument", 32)
            + sk.rect(640, 350, 230, 110, fill=PAPER, seed=1) + T(755, 416, "server", 32)
            + sk.arrow(368, 405, 630, 405, BLUE) + sk.lock(499, 386, 46)
            + T(499, 350, "encrypted measurements", 26, MUTED), i=1),
        grp(sk.line(499, 434, 499, 516, EVE, dash="12 12") + sk.rect(384, 524, 230, 96, EVE, fill=PINKBG) + T(499, 584, "attacker", 32, EVE)
            + sk.arrow(622, 572, 704, 572, EVE) + sk.cylinder(716, 544, 120, 58, EVE, fill=PINKBG) + T(776, 592, "copy", 28, EVE)
            + T(128, 674, "It cannot read the traffic yet, so it stores it.", 28, MUTED, "start"), fx=1),
        grp(T(1010, 322, "SOME YEARS LATER", 34, EVE, "start", 700)
            + sk.arrow(848, 566, 1006, 448, EVE, dash="12 12")
            + sk.rect(1016, 350, 300, 110, fill=PAPER) + T(1166, 398, "quantum computer", 30) + T(1166, 434, "runs Shor’s algorithm", 24, MUTED), fx=2),
        grp(sk.arrow(1326, 405, 1418, 405, EVE) + sk.lock(1462, 386, 46, open_=True, seed=2)
            + sk.rect(1520, 350, 272, 110, EVE, fill=PINKBG, seed=3) + T(1656, 398, "everything recorded", 28) + T(1656, 434, "is read", 28)
            + T(1404, 546, ["Data that must stay secret for years", "is at risk already."], 30, EVE), fx=3),
    ]),
    lbl("The answer exists: NIST standards <b>ML-KEM</b> (FIPS 203) and <b>ML-DSA</b> (FIPS 204), shipped in OpenSSL 3.5.", 128, 726, 1664, "body32", fx=(4, "f-rise")),
    div("lbl warn", "left:128px;top:806px;width:1664px;", "But an ML-DSA signature is <b>3,309 bytes</b> against 72 for ECDSA. On an instrument link <b>both machines</b> must prove who they are, so the cost is paid twice.", fx=(4, "f-rise", 0.4)),
])

# ---------------------------------------------------------------- 3 questions
qs = [("1 · Set-up", "What does a new session cost in each configuration?"), ("2 · Data transfer", "Does sending measurements get slower?"),
      ("3 · Conditions", "What do link delay, loss, session length and many devices change?"), ("4 · Attacks", "Which attacks are stopped, and what stays open?")]
page("questions", [header("What I asked", "Four questions"),
    '<div class="lbl grid2" style="left:128px;top:290px;width:1664px">' + "".join(card(t, b, cls="card cardpad7 arrive", style=f"--i:{i+1};") for i, (t, b) in enumerate(qs)) + '</div>',
    div("lbl quiz", "left:128px;top:660px;width:1664px;", '<h3 class="h36">Not a new algorithm</h3><p class="body30">Standard cryptography from OpenSSL 3.5, nothing written by hand. New: this application (instrument links, both ends authenticated), and finding and removing the penalty.</p>', fx=(1, "f-rise")),
])

# ---------------------------------------------------------------- the two jobs of a handshake
DX, SX = 330, 1110
page("jobs", [header("Background", "Every session starts with two jobs"),
    svg("Messages between device and server: key shares in both directions, then certificates and signatures in both directions, then encrypted measurements.", [
        grp(sk.rect(200, 276, 260, 76, fill=PAPER) + T(330, 326, "device", 32) + sk.rect(980, 276, 260, 76, fill=PAPER, seed=1) + T(1110, 326, "server", 32)
            + sk.line(DX, 358, DX, 900, LINE, 3, dash="10 12") + sk.line(SX, 358, SX, 900, LINE, 3, dash="10 12"), i=1),
        grp(sk.arrow(DX + 12, 450, SX - 12, 450) + sk.chip(720, 414, "key share", GOLDBG)
            + sk.arrow(SX - 12, 580, DX + 12, 580) + sk.chip(540, 544, "key share", GOLDBG, seed=1), fx=1),
        grp(sk.chip(880, 544, "certificate + signature", VIOLETBG)
            + sk.arrow(DX + 12, 710, SX - 12, 710) + sk.chip(720, 674, "certificate + signature", VIOLETBG, seed=1), fx=2),
        grp(sk.arrow(DX + 12, 840, SX - 12, 840, GREEN, both=True) + T(720, 816, "measurements, protected with AES-256-GCM", 28, MUTED), fx=3),
    ]),
    div("card cardpad7 lbl", "left:1290px;top:276px;width:502px;", f'<h3 class="h32">{dot(GOLD)}Job 1 · Key exchange</h3><p class="body28">Both sides compute the same secret key. Someone listening cannot.</p>', fx=(1, "f-rise", 0.3)),
    div("card cardpad7 lbl", "left:1290px;top:500px;width:502px;", f'<h3 class="h32">{dot(VIOLET)}Job 2 · Authentication</h3><p class="body28">Each side proves who it is with a certificate and a signature. Here <b>both</b> sides do it.</p>', fx=(2, "f-rise", 0.3)),
    div("lbl quiz", "left:1290px;top:736px;width:502px;", '<p class="body28"><b>Post-quantum cryptography swaps the algorithm inside each job.</b> Nothing else changes.</p>', fx=(3, "f-rise", 0.3)),
])

# ---------------------------------------------------------------- 4 system
img = base64.b64encode(open(os.path.join(REPO, "paper/figures/architecture.png"), "rb").read()).decode()
page("system", [header("What I built", "The ORBIT acquisition channel"),
    f'<img class="lbl imgcard" style="left:128px;top:270px;width:1230px" alt="Architecture: instrument, gateway, emulated network, acquisition server with four checks" src="data:image/png;base64,{img}">',
    card("Checks 1 and 2: TLS 1.3", "Is the device certificate valid? Is the record authentic?", (1, "f-rise"), cls="card cardpad7 lbl", style="left:1392px;top:270px;width:400px;", tcls="h32 c-alice"),
    card("Checks 3 and 4: mine", "Does the name in the record match the certificate? Is the sequence number new? Remembered across sessions.", (2, "f-rise"), cls="card cardpad7 lbl", style="left:1392px;top:520px;width:400px;", tcls="h32 c-eve"),
    lbl("TLS 1.3 only · one cipher suite · one key-exchange group: nothing to downgrade to", 128, 880, 1664, "body30 muted arrive", "animation-delay:0.5s;"),
])

# ---------------------------------------------------------------- 5 configurations
C3 = "grid-template-columns:420px 1fr 1fr;"
def row3(a, b, c, fx=None, head=False):
    cell = (lambda t: f'<p><span class="th">{t}</span></p>') if head else (lambda t: f'<p class="tc">{t}</p>')
    return div("orow ohead" if head else "orow", C3, f'<p class="tl">{a}</p>{cell(b)}{cell(c)}', fx=fx)
page("configs", [header("Three configurations", "Only two things change"),
    '<div class="lbl" style="left:128px;top:290px;width:1664px">',
    row3("", "Key exchange", "Certificates (both sides)", head=True),
    row3(dot(BLUE) + "Classical", "X25519", "ECDSA P-256", (1, "f-rise")),
    row3(dot(ORANGE) + "Post-quantum", "ML-KEM-768", "ML-DSA-65", (2, "f-rise")),
    row3(dot(GREEN) + "Hybrid", "X25519 + ML-KEM-768", "ECDSA P-256", (3, "f-rise")),
    '</div>',
    div("card lbl excard", "left:128px;top:690px;width:1664px;", '<p class="body30"><b>Same code, same link, same AES-256-GCM records.</b></p><p class="body30">So every difference in the results comes from these two choices.</p>', fx=(4, "f-rise")),
])

# ---------------------------------------------------------------- hybrid: two key exchanges, one key
page("hybrid", [header("The proposed first stage", "Hybrid: two key exchanges, one key"),
    svg("X25519 and ML-KEM-768 each produce a secret. The two secrets are joined into one session key.", [
        grp(sk.rect(128, 300, 430, 120, BLUE, fill=BLUEBG) + T(343, 356, "X25519", 40, weight=700) + T(343, 396, "classical key exchange", 26, MUTED)
            + sk.rect(128, 480, 430, 120, ORANGE, fill=ORANGEBG, seed=1) + T(343, 536, "ML-KEM-768", 40, weight=700) + T(343, 576, "post-quantum key exchange", 26, MUTED), i=1),
        grp(sk.arrow(568, 366, 744, 434, BLUE) + sk.arrow(568, 534, 744, 466, ORANGE)
            + sk.ellipse(804, 450, 56, 56, fill=PAPER) + T(804, 461, "join", 32)
            + sk.arrow(868, 450, 962, 450, GREEN) + sk.rect(972, 390, 310, 120, GREEN, fill=GREENBG, seed=2) + T(1127, 446, "session key", 40, weight=700)
            + T(1127, 486, "used for AES-256-GCM", 26, MUTED), fx=1),
    ]),
    lbl("K = K<sub>ML-KEM</sub> ‖ K<sub>X25519</sub>", 128, 640, 1160, "math30", fx=(1, "f-fade", 0.6)),
    lbl("Joined by OpenSSL as RFC 10024 specifies. No combiner was written by hand.", 128, 692, 1160, "body28 muted", fx=(1, "f-fade", 0.8)),
    card("If a quantum computer breaks X25519", "ML-KEM still protects the key.", (2, "f-rise"), cls="card cardpad7 lbl", style="left:1340px;top:290px;width:452px;", tcls="h32 c-alice"),
    card("If a flaw is found in ML-KEM", "It is new. X25519 still protects the key.", (3, "f-rise"), cls="card cardpad7 lbl", style="left:1340px;top:500px;width:452px;", tcls="h32 c-bob"),
    div("lbl quiz", "left:128px;top:762px;width:1664px;", '<h3 class="h36">Cost and limit</h3><p class="body30">+2,264 handshake bytes and at most +0.6 ms. The certificates are still classical, so authentication is not yet quantum-safe.</p>', fx=(4, "f-rise")),
])

# ---------------------------------------------------------------- sizes drawn to scale (area = bytes)
AREA = 280 * 280 / 11105                      # px² per byte: the ML-DSA chain is a 280 px square
def sq(xc, n, color, hach, fill, name, seed=0):
    s = (n * AREA) ** 0.5
    return (sk.rect(xc - s / 2, 700 - s, s, s, color, fill=fill, hach=hach, gap=max(6, min(13, s / 4)), sw=3.6 if s > 40 else 2.4, seed=seed)
            + T(xc, 742, f"{n:,} B", 30, weight=700) + T(xc, 776, name, 24, MUTED)), s
def pair(title, tx_, xc, n_c, name_c, xp, n_p, name_p):
    a, _ = sq(xc, n_c, BLUE, "#8FB0E8", BLUEBG, name_c)
    b, s = sq(xp, n_p, ORANGE, "#EBA970", ORANGEBG, name_p, 1)
    return T(tx_, 340, title, 32, weight=700) + a + b + T(xp, 700 - s - 16, f"{n_p / n_c:.0f}×", 40, weight=700)
page("sizes", [header("Why it costs more", "The new objects, drawn to scale"),
    lbl(f"Area shows bytes. &#160; {dot(BLUE)}classical &#160;&#160; {dot(ORANGE)}post-quantum", 128, 262, 1664, "body28 muted"),
    svg("Squares whose area is the size in bytes: key-exchange value 32 against 1,184; signature 72 against 3,309; certificate chain 856 against 11,105.", [
        grp(pair("key-exchange value", 280, 198, 32, "X25519", 349, 1184, "ML-KEM-768"), i=1),
        grp(pair("signature", 730, 640, 72, "ECDSA P-256", 800, 3309, "ML-DSA-65"), fx=1),
        grp(pair("certificate chain", 1340, 1180, 856, "ECDSA chain", 1440, 11105, "ML-DSA chain"), fx=2),
    ]),
    lbl("Each side proves who it is with <b>a certificate chain and a signature: 11,105 + 3,309 = 14,414 bytes</b>. With mutual authentication that travels in both directions.", 128, 826, 1664, "body30", fx=(3, "f-rise")),
])

# ---------------------------------------------------------------- 6 handshake bytes
SC = 1100 / 31681
def barrow(y, name, n, color, delay):
    w = n * SC
    return (lbl(dot(color) + name, 128, y + 8, 300, "barname") + div("obar wipe-bar", f"left:440px;top:{y}px;width:{w:.0f}px;background:{color};animation-delay:{delay}s;") +
            lbl(f"{n:,} B", 440 + w + 24, y + 8, 260, "barval arrive", f"animation-delay:{delay+0.5:.1f}s;"))
page("bytes", [header("Result 1", "A handshake 12.7 times larger"),
    barrow(300, "Classical", 2492, BLUE, 0.3), barrow(384, "Hybrid", 4756, GREEN, 0.7), barrow(468, "Post-quantum", 31681, ORANGE, 1.1),
    div("card cardpad7 lbl", "left:128px;top:590px;width:1664px;", '<h3 class="h32">Where do the bytes come from?</h3>'
        '<p class="math30">2 ML-DSA certificates 11,105 B + 1 signature 3,309 B = 14.4 kB in each direction</p>'
        '<p class="math30">key exchange: only about 1.2 kB</p>', fx=(1, "f-rise")),
    lbl("It is the <b>authentication</b> that is big, not the key exchange. That is why hybrid stays small.", 128, 820, 1664, "body34", fx=(2, "f-rise")),
])

# ---------------------------------------------------------------- 7 round trips (message ladder, 4.6 px per ms)
PXMS, LX = 4.6, 400
def tx(ms): return LX + ms * PXMS
def ladder(yd, ys, color, caps, ready, waits=()):
    out = (sk.line(LX - 8, yd, 1716, yd, LINE, 3, rough=1.2) + sk.line(LX - 8, ys, 1716, ys, LINE, 3, rough=1.2, seed=1)
           + T(1726, yd + 8, "device", 24, MUTED, "start") + T(1726, ys + 8, "server", 24, MUTED, "start"))
    for k, cap in enumerate(caps):
        c = EVE if k in waits else color
        if k in waits: out = sk.rect(tx(50 * k), yd - 24, 50 * PXMS, ys - yd + 48, EVE, fill=PINKBG, sw=2.4, rough=1.4) + out
        out += (sk.arrow(tx(50 * k) + 5, yd + 6, tx(50 * k + 25) - 4, ys - 8, c, head=18)
                + sk.arrow(tx(50 * k + 25) + 5, ys - 6, tx(50 * k + 50) - 4, yd + 8, c, head=18, seed=1)
                + T(tx(50 * k + 25), yd - 36, cap, 24, c if k in waits else MUTED))
    return out + T(tx(50 * len(caps)) + 14, (yd + ys) / 2 + 10, f"ready: {ready} ms", 30, anchor="start", weight=700)
axis = sk.line(LX, 722, 1716, 722, MUTED, 3, rough=1.0) + "".join(
    sk.line(tx(t), 714, tx(t), 731, MUTED, 3, rough=0.6) + T(tx(t), 762, f"{t} ms" if t == 250 else str(t), 24, MUTED) for t in range(0, 251, 50))
page("roundtrips", [header("Result 2", "Three round trips become five"),
    lbl("A link with a 50 ms round trip. Time runs left to right, and each arrow is a message crossing the link.", 128, 262, 1664, "body28 muted"),
    lbl(dot(BLUE) + "Classical", 128, 386, 260, "barname"),
    lbl(dot(ORANGE) + "Post-quantum", 128, 596, 262, "barname", fx=(1, "f-fade")),
    svg("Message ladders. Classical: three round trips, ready after 157 ms. Post-quantum: five round trips, two of them spent waiting, ready after 257 ms.", [
        grp(ladder(362, 452, BLUE, ["connect", "hello · server proof", "device proof"], 157) + axis, i=1),
        grp(ladder(572, 662, ORANGE, ["connect", "hello · 10 packets", "wait · 2 more", "10 packets", "wait · 1 more"], 257, waits=(2, 4)), fx=1),
    ]),
    lbl(dot(GREEN) + "<b>Hybrid:</b> the same three round trips as classical, <b>158 ms</b>", 128, 792, 1664, "body32", fx=(2, "f-rise")),
    lbl("Two extra round trips: <b>+100 ms</b> here, and more on any slower link.", 128, 862, 1664, "body34", fx=(3, "f-rise")),
])

# ---------------------------------------------------------------- 8 the initial window
pk = [div("pkt popin", f"left:{128+i*100}px;top:320px;--i:{i};", str(i + 1)) for i in range(10)]
pk += [div("pkt late", f"left:{128+i*100}px;top:320px;", str(i + 1), fx=(2, "f-pop", round((i - 10) * 0.2, 1))) for i in (10, 11)]
page("window", [header("Why?", "TCP sends 10 packets, then waits"),
    lbl("The server’s post-quantum proof: 15,899 bytes = 12 packets", 128, 262, 1664, "body28 muted"), *pk,
    lbl("… then it waits one full round trip for an acknowledgement, and only then sends packets 11 and 12", 128, 418, 1664, "body28 c-eve", fx=(1, "f-fade")),
    div("card cardpad7 lbl", "left:128px;top:476px;width:1664px;", '<p class="body30">The device’s proof is 14,389 bytes = 11 packets: <b>the same happens in the other direction.</b> Mutual authentication pays twice.</p>', fx=(3, "f-rise")),
    div("card lbl excard", "left:128px;top:606px;width:1664px;", '<p class="math30">set-up time ≈ (3 + x<sub>server</sub> + x<sub>device</sub>) × round trip + compute</p><p class="body28">x = 1 when that side’s proof needs more than 10 packets &#160;→&#160; 3 + 1 + 1 = 5 round trips</p>', fx=(4, "f-rise")),
    div("lbl quiz", "left:128px;top:776px;width:1664px;", '<h3 class="h36">The fix</h3><p class="body30">Raise TCP’s initial window to 30 packets, so each proof leaves in one burst.</p>', fx=(5, "f-rise")),
])

# ---------------------------------------------------------------- the fix, measured (grouped bars)
SETUP = [("Local link", (3.1, 3.2, 6.1), 100), ("50 ms round trip", (157.2, 157.7, 257.5), 50),
         ("50 ms + 1% loss", (157.4, 157.8, 257.5), 150), ("50 ms, window 30", (157.2, 157.8, 160.9), 50)]
SER = [("Classical", BLUE, ""), ("Hybrid", GREEN, ""), ("Post-quantum", ORANGE, " hatch")]
BY0, BSC, VW = 790, 420 / 300, 72
def vgroup(gi, fx=None):
    name, vals, n = SETUP[gi]
    cx, out = 380 + gi * 290, []
    for i, ((sname, color, extra), v) in enumerate(zip(SER, vals)):
        h, x, d = max(v * BSC, 5), cx - 114 + i * 78, round(0.2 + gi * 0.3 + i * 0.12, 2)
        box = f"left:{x}px;top:{BY0 - h:.0f}px;width:{VW}px;height:{h:.0f}px;background-color:{color};"
        tip = f'title="{sname}, {name}: {v} ms (median of {n} set-ups)"'
        if fx:
            out.append(f'<div class="vbar{extra} fragment f-wipeU" data-fragment-index="{fx}" {tip} style="{box}animation-delay:{i * 0.15:.2f}s;"></div>')
            out.append(lbl(f"{v}", x - 14, BY0 - h - 36, VW + 28, "vval", align="center", fx=(fx, "f-fade", round(0.5 + i * 0.15, 2))))
        else:
            out.append(f'<div class="vbar{extra} grow" {tip} style="{box}animation-delay:{d}s;"></div>')
            out.append(lbl(f"{v}", x - 14, BY0 - h - 36, VW + 28, "vval arrive", f"animation-delay:{d + 0.5:.2f}s;", "center"))
    out.append(lbl(name, cx - 144, BY0 + 14, 288, "glabel", align="center", fx=(fx, "f-fade") if fx else None))
    return "".join(out)
grid = "".join(div("gridl base" if t == 0 else "gridl", f"left:236px;top:{BY0 - t * BSC:.0f}px;width:1150px;")
               + lbl(f"{t} ms" if t == 300 else str(t), 100, BY0 - t * BSC - 17, 124, "axl", align="right") for t in (0, 100, 200, 300))
page("fix", [header("The remedy", "Set-up time on four links"),
    lbl(f'{dot(BLUE)}Classical &#160;&#160;&#160; {dot(GREEN)}Hybrid &#160;&#160;&#160; <span class="cdot hatch" style="background-color:{ORANGE}"></span>Post-quantum'
        ' &#160;&#160;&#160; <span class="muted">median time until a session is ready</span>', 236, 262, 1500, "body28"),
    grid, vgroup(0), vgroup(1), vgroup(2), vgroup(3, fx=1),
    div("card cardpad7 lbl", "left:1440px;top:372px;width:352px;", '<h3 class="h32">Initial window 30</h3><p class="bigfix">257 → 161 ms</p>'
        '<p class="body28">Post-quantum is back within 4 ms of classical.</p>', fx=(1, "f-rise", 0.6)),
    lbl("The cryptography did not change. <b>One TCP setting cuts the penalty to under 4 ms.</b>", 128, 880, 1664, "body34", fx=(2, "f-rise")),
])

# ---------------------------------------------------------------- 9 after set-up
def nrow(y, name, pct, delay):
    w = max(pct * 20, 8)
    return (lbl(name, 128, y + 8, 300, "barname", fx=(1, "f-fade", delay)) + div("obar", f"left:440px;top:{y}px;width:{w:.0f}px;background:{ORANGE};", fx=(1, "f-wipeR", delay)) +
            lbl(f"+{pct}%", 440 + w + 24, y + 8, 220, "barval", fx=(1, "f-fade", delay + 0.4)))
page("after", [header("Result 3", "After set-up: no difference"),
    lbl("51.2 ms", 128, 268, 700, "bignum arrive"),
    lbl("one 4 kB measurement on the 50 ms link, <b>in all three configurations</b>. They share the same AES-256-GCM.", 720, 290, 1072, "body32 arrive", "animation-delay:0.4s;"),
    lbl("Post-quantum set-up penalty, spread over one session:", 128, 470, 1664, "body28 muted", fx=(1, "f-fade")),
    nrow(530, "1 reading", 48.1, 0.1), nrow(610, "10 readings", 15.0, 0.4), nrow(690, "100 readings", 1.9, 0.7), nrow(770, "1000 readings", 0.2, 1.0),
    lbl("Design rule: <b>keep the session open.</b>", 128, 866, 1664, "body34", fx=(2, "f-rise")),
])

# ---------------------------------------------------------------- 10 scale (line charts)
DEV = [1, 10, 25, 50, 100]
MANY = {"lan": {"Classical": [2.3, 6.1, 15.6, 40.8, 69.2], "Hybrid": [2.7, 5.6, 16.0, 37.5, 70.8], "Post-quantum": [4.6, 12.9, 41.7, 69.1, 116.6]},
        "wan": {"Classical": [157.1, 162.9, 172.4, 191.9, 205.1], "Hybrid": [157.7, 164.1, 172.0, 192.6, 206.9], "Post-quantum": [257.2, 263.0, 275.4, 299.5, 321.7]}}
PY0, PH, PW = 690, 330, 500
def panel(px, key, title, ymax, step, fx, ends, note=""):
    X = lambda n: px + n / 100 * PW
    Y = lambda v: PY0 - v / ymax * PH
    out = "".join(f'<line x1="{px}" x2="{px + PW}" y1="{Y(t):.0f}" y2="{Y(t):.0f}" stroke="{"#8D8A80" if t == 0 else "#E3DCCB"}" stroke-width="2"/>'
                  f'<text class="axt" x="{px - 12}" y="{Y(t) + 8:.0f}" text-anchor="end">{t}</text>' for t in range(0, ymax + 1, step))
    out += "".join(f'<text class="axt" x="{X(n):.0f}" y="{PY0 + 34}" text-anchor="middle">{n}</text>' for n in DEV)
    out += f'<text class="axt" x="{px + PW / 2}" y="{PY0 + 70}" text-anchor="middle">devices connecting at the same moment</text>'
    out += f'<text class="pt" x="{px}" y="336">{title}<tspan class="axt" dx="16">ms until every device is ready</tspan></text>'
    marks = ""
    for name, color in (("Classical", BLUE), ("Hybrid", GREEN), ("Post-quantum", ORANGE)):
        pts = [(X(n), Y(v)) for n, v in zip(DEV, MANY[key][name])]
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        style = ' stroke-dasharray="2 13"' if name == "Hybrid" else ' class="sd" pathLength="1"'
        marks += f'<path d="{d}" fill="none" stroke="{color}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"{style}/>'
        for (x, y), n, v in zip(pts, DEV, MANY[key][name]):
            tip = f"<title>{name}, {n} device{'s' if n > 1 else ''}: {v} ms</title>"
            marks += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="none" stroke="{color}" stroke-width="3.5">{tip}</circle>' if name == "Hybrid"
                      else f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{color}" stroke="#FAF7F0" stroke-width="2.5">{tip}</circle>')
    for v, a, b in ends:
        marks += f'<text class="el" x="{px + PW + 20}" y="{Y(v) + 2:.0f}"><tspan font-weight="700">{a}</tspan><tspan x="{px + PW + 20}" dy="29">{b}</tspan></text>'
    return out + f'<g class="fragment f-draw" data-fragment-index="{fx}" style="--d:0s">{marks}{note}</g>'
page("scale", [header("Does it scale?", "Up to 100 devices connecting at once"),
    lbl(f'{dot(BLUE)}Classical &#160;&#160;&#160; <span class="cring" style="border-color:{GREEN}"></span>Hybrid (dotted) &#160;&#160;&#160; {dot(ORANGE)}Post-quantum', 128, 258, 1664, "body28"),
    '<svg class="lbl" style="left:0;top:0" width="1920" height="1080" viewBox="0 0 1920 1080" role="img" aria-label="Two line charts of the time until all devices are ready, against the number of devices, on the local link and on the 50 ms link.">'
    + panel(200, "lan", "Local link", 120, 40, 1, [(116.6, "Post-quantum", "117 ms, 1.7×"), (70, "Classical, Hybrid", "69 and 71 ms")])
    + panel(1040, "wan", "50 ms round trip", 360, 120, 2, [(321.7, "Post-quantum", "322 ms"), (206, "Classical, Hybrid", "205 and 207 ms")],
            note='<text class="axt" x="1420" y="456" text-anchor="middle" font-style="italic">gap: 100 → 117 ms</text>')
    + '</svg>',
    lbl(f'Memory per open session: &#160; {dot(BLUE)}<b>70 kB</b> &#160;&#160; {dot(GREEN)}<b>89 kB</b> &#160;&#160; {dot(ORANGE)}<b>200 kB</b>', 128, 796, 1664, "body30", fx=(3, "f-rise")),
    lbl("0 failed connections", 128, 852, 640, "", "font-family:'Fredoka',Verdana,sans-serif;font-size:52px;font-weight:600;", fx=(4, "f-rise")),
    lbl("Devices and server shared one laptop: these are relative numbers, not the capacity of a real server.", 800, 862, 992, "body28 muted", fx=(4, "f-rise", 0.3)),
])

# ---------------------------------------------------------------- 11 attacks
ATT = [("Measurement modified in transit", "AES-256-GCM tag", 1), ("Encrypted record delivered twice", "record number in the nonce", 1),
       ("Old measurement sent in a new session", "my sequence check", 1), ("The same, with my check switched off", "none (control)", 2),
       ("Device certificate from an untrusted authority", "server validates it", 3), ("Fake acquisition server", "device validates it", 3),
       ("Device uses another device’s name", "identity binding", 3)]
rows, seen = [], {}
for i, (a, d, g) in enumerate(ATT):
    k = seen.get(g, 0); seen[g] = k + 1
    pill = '<span class="pill bad">SUCCEEDED</span>' if g == 2 else '<span class="pill">BLOCKED</span>'
    rows.append(div("arow ctrl" if g == 2 else "arow", "", f'<p class="tc">{i+1}</p><p>{a}</p><p class="muted">{d}</p>{pill}', fx=(g, "f-rise", round(k * 0.2, 1))))
page("attacks", [header("Security", "Seven attacks on the live system"),
    '<div class="lbl" style="left:128px;top:268px;width:1664px">' + "".join(rows) + '</div>',
    lbl("TLS alone does not stop a replay in a new session. <b>The sequence check does.</b>", 128, 800, 1664, "body32", fx=(4, "f-rise")),
    lbl("Same outcome in all three configurations (21 runs). Functional tests, not proofs.", 128, 868, 1664, "foot", fx=(4, "f-rise", 0.3)),
])

# ---------------------------------------------------------------- attacks 3 and 4 as a drawing
page("replay", [header("Attacks 3 and 4 in a picture", "The replay that TLS cannot see"),
    svg("Session 1: measurement 1 passes the TLS check and the sequence check and is stored. Session 2 with new keys: the same measurement passes the TLS check, and the sequence check rejects it.", [
        grp(sk.rect(128, 380, 200, 290, fill=PAPER) + T(228, 536, "device", 32)
            + sk.rect(1010, 292, 240, 388, fill=PAPER, seed=1) + T(1130, 340, "TLS check", 32, weight=700) + T(1130, 372, "authentic record?", 24, MUTED)
            + sk.rect(1290, 292, 240, 388, fill=GOLDBG, seed=2) + T(1410, 340, "sequence check", 32, weight=700) + T(1410, 372, "number new? (above TLS)", 24, MUTED), i=1),
        grp(T(352, 400, "session 1 · keys K1", 26, MUTED, "start") + sk.arrow(340, 440, 998, 440) + sk.chip(668, 440, "measurement #1", PAPER)
            + sk.tick(1130, 440) + sk.tick(1410, 440, seed=1) + sk.arrow(1540, 440, 1592, 440, GREEN, head=16)
            + sk.cylinder(1606, 418, 150, 50, GREEN, fill=GREENBG) + T(1681, 462, "stored", 28), i=4),
        grp(T(352, 550, "session 2 · new keys K2", 26, MUTED, "start") + sk.arrow(340, 590, 998, 590, EVE) + sk.chip(668, 590, "measurement #1, again", PINKBG, seed=1)
            + sk.tick(1130, 590, seed=2) + T(1130, 652, "new keys: looks fresh", 24, MUTED), fx=1),
        grp(sk.cross(1410, 590) + T(1410, 652, "#1 was seen before", 24, EVE) + T(1681, 584, "rejected:", 30, EVE, weight=700) + T(1681, 620, "replay", 30, EVE, weight=700), fx=2),
    ]),
    div("lbl warn", "left:128px;top:716px;width:1664px;", "<b>Control:</b> with the sequence check switched off, the same measurement is stored twice, although every TLS check passed.", fx=(3, "f-rise")),
    lbl("TLS protects one session. <b>Freshness across sessions needs a check above TLS.</b>", 128, 826, 1664, "body34", fx=(4, "f-rise")),
])

# ---------------------------------------------------------------- 12 demo
page("demo", [header("Live demo", "Watch it run"),
    div("term lbl arrive", "left:128px;top:300px;width:980px;", "".join(f'<div><span class="pr">$</span> {c}</div>' for c in ["./run.sh demo classical", "./run.sh demo pqc", "./run.sh demo hybrid", "./run.sh test"])),
    lbl("Look for", 1180, 300, 612, "h36 gold-t arrive", "font-family:'Fredoka',Verdana,sans-serif;font-weight:600;--i:2;"),
    lbl("1 · the key exchange and the signature of each side", 1180, 372, 612, "body30 on-dark arrive", "--i:3;"),
    lbl("2 · five measurements, each accepted", 1180, 482, 612, "body30 on-dark arrive", "--i:4;"),
    lbl("3 · six attacks blocked, the control succeeds", 1180, 552, 612, "body30 on-dark arrive", "--i:5;"),
    lbl("199 automated tests · everything in one Docker container", 128, 880, 1664, "body28 on-dark-muted"),
], dark=True)

# ---------------------------------------------------------------- 13 limits
lim = [("Hybrid stage", "Authentication is still classical. It must be replaced before quantum computers arrive."),
       ("Evidence", "One laptop, emulated link. Byte and round-trip counts carry over; absolute times do not."),
       ("Packet loss", "With 1% loss the result is inconclusive: 8%, 10% and 4% slow set-ups, ±4 points."),
       ("Novelty", "The effects were known from web studies. This confirms them for instrument links and cuts the penalty to under 4 ms on the tested link.")]
page("limits", [header("Being honest", "What this does not show"),
    '<div class="lbl grid2" style="left:128px;top:290px;width:1664px">' + "".join(card(t, b, cls="card cardpad7 arrive", style=f"--i:{i+1};", tcls="h36") for i, (t, b) in enumerate(lim)) + '</div>',
    lbl("Also open: durable replay state, certificate revocation, denial of service through large handshakes.", 128, 760, 1664, "body28 muted arrive", "--i:6;"),
])

# ---------------------------------------------------------------- 14 recap
rec = [("Now: hybrid key exchange", "+2,264 bytes and at most 0.6 ms. Recorded traffic is protected from today."),
       ("Next: post-quantum certificates", "With long sessions and an initial window of 30: 257 ms → 161 ms."),
       ("Always: a check above TLS", "A sequence check stops replay across sessions. TLS does not.")]
page("recap", [header("Wrap-up", "Hybrid now, post-quantum next"),
    '<div class="lbl" style="left:128px;top:282px;width:1664px;display:flex;gap:32px">' + "".join(div("dcard arrive", f"--i:{i+1};flex:1;", f'<h3 class="h36 gold-t">{t}</h3><p class="body30">{b}</p>') for i, (t, b) in enumerate(rec)) + '</div>',
    div("lbl quiz", "left:128px;top:590px;width:1664px;", '<h3 class="h36">Your turn</h3><p class="body30">A link has a 100 ms round trip. How long does a post-quantum session take to set up with the default window?</p>', fx=(1, "f-rise")),
    lbl("5 round trips × 100 ms = 500 ms &#160;(classical: 300 ms)", 128, 776, 1664, "math30 on-dark", fx=(2, "f-rise")),
    lbl("Thank you. Questions?", 128, 832, 1664, "body30 on-dark-muted", fx=(2, "f-rise", 0.3)),
    lbl('Individual project &#160;·&#160; Malak Hasan Mansour', 128, 920, 1664, "on-dark-muted", "font-size:24px;"),
], dark=True)

ORDER = ["cover", "threat", "questions", "jobs", "system", "configs", "hybrid", "sizes", "bytes", "roundtrips", "window", "fix", "after", "scale",
         "attacks", "replay", "demo", "limits", "recap"]
assert set(ORDER) == set(slides) == set(NOTES)
for sid in ORDER:
    with open(os.path.join(ROOT, "project", "slides", f"{sid}.html"), "w") as f:
        f.write(slides[sid] + "\n")
deck = {"v": 5, "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]},
        "title": "Project ORBIT talk: post-quantum and hybrid TLS 1.3 for scientific data acquisition", "cover": "cover", "order": ORDER,
        "sections": {}, "faces": {}, "designSystems": []}
json.dump(deck, open(os.path.join(ROOT, "project", "deck.json"), "w"), indent=1, ensure_ascii=False)
print("wrote", len(ORDER), "slides")
