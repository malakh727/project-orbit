"""Project ORBIT talk: writes deck/project/slides/*.html and deck/project/deck.json (1920 x 1080 canvas).
Numbers are copied from results/processed/summary.md, the same values as the paper."""
import base64, html, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from notes import NOTES

ROOT = os.path.join(HERE, "deck")
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
os.makedirs(os.path.join(ROOT, "project", "slides"), exist_ok=True)
BLUE, ORANGE, GREEN, EVE = "#2563C9", "#D96F1C", "#2E7D4F", "#B0306A"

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
    lbl('<span class="ph">[Student name]</span> &#160;·&#160; <span class="ph">[Section]</span>', 128, 900, 900, "body30 on-dark"),
], dark=True)

# ---------------------------------------------------------------- 2 threat
page("threat", [header("The problem", "Record now, decrypt later"),
    '<div class="lbl" style="left:128px;top:290px;width:1664px;display:flex;gap:32px">',
    card("Today", "An attacker stores the encrypted traffic. It cannot read it yet.", (1, "f-rise"), style="flex:1;", tcls="h36 c-alice"),
    card("Some years later", "A large quantum computer runs Shor’s algorithm. X25519 and ECDSA fall.", (2, "f-rise"), style="flex:1;", tcls="h36 c-eve"),
    card("Result", "Everything recorded today is read. Data that must stay secret for years is at risk now.", (3, "f-rise"), style="flex:1;", tcls="h36 c-bob"),
    '</div>',
    lbl("The answer exists: NIST standards <b>ML-KEM</b> (FIPS 203) and <b>ML-DSA</b> (FIPS 204), shipped in OpenSSL 3.5.", 128, 610, 1664, "body32", fx=(4, "f-rise")),
    div("lbl warn", "left:128px;top:700px;width:1664px;", "But an ML-DSA signature is <b>3,309 bytes</b> against 72 for ECDSA. On an instrument link <b>both machines</b> must prove who they are, so the cost is paid twice.", fx=(4, "f-rise", 0.4)),
])

# ---------------------------------------------------------------- 3 questions
qs = [("1 · Set-up", "What does a new session cost in each configuration?"), ("2 · Data transfer", "Does sending measurements get slower?"),
      ("3 · Conditions", "What do link delay, loss, session length and many devices change?"), ("4 · Attacks", "Which attacks are stopped, and what stays open?")]
page("questions", [header("What I asked", "Four questions"),
    '<div class="lbl grid2" style="left:128px;top:290px;width:1664px">' + "".join(card(t, b, cls="card cardpad7 arrive", style=f"--i:{i+1};") for i, (t, b) in enumerate(qs)) + '</div>',
    div("lbl quiz", "left:128px;top:660px;width:1664px;", '<h3 class="h36">Not a new algorithm</h3><p class="body30">Standard cryptography from OpenSSL 3.5, nothing written by hand. New: this application (instrument links, both ends authenticated), and finding and removing the penalty.</p>', fx=(1, "f-rise")),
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

# ---------------------------------------------------------------- 7 round trips
X0, BW = 420, 236
def blocks(y, name, color, labels, kinds, ms, fx=None):
    out = [lbl(dot(color) + name, 128, y + 16, 290, "barname", fx=(fx, "f-fade") if fx else None)]
    for i, (t, k) in enumerate(zip(labels, kinds)):
        style = f"left:{X0+i*BW}px;top:{y}px;width:{BW-8}px;"
        out.append(div(f"rt {k}", style, t, fx=(fx, "f-wipeR", round(i * 0.3, 1))) if fx else div(f"rt {k} wipe-bar", style + f"animation-delay:{0.3+i*0.3:.1f}s;", t))
    n = len(labels)
    out.append(lbl(f"{ms} ms", X0 + n * BW + 12, y + 14, 200, "barval", fx=(fx, "f-fade", round(n * 0.3, 1))) if fx
               else lbl(f"{ms} ms", X0 + n * BW + 12, y + 14, 200, "barval arrive", f"animation-delay:{0.3+n*0.3:.1f}s;"))
    return "".join(out)
page("roundtrips", [header("Result 2", "Three round trips become five"),
    lbl("A link with a 50 ms round trip. Each block is one round trip.", 128, 262, 1664, "body28 muted"),
    blocks(340, "Classical", BLUE, ["connect", "hello +<br>server proof", "device proof,<br>ready"], "ccc", 157),
    blocks(480, "Post-quantum", ORANGE, ["connect", "hello + first<br>10 packets", "wait, then<br>2 more", "device: first<br>10 packets", "wait, 1 more,<br>ready"], "ppxpx", 257, fx=1),
    blocks(620, "Hybrid", GREEN, ["connect", "hello +<br>server proof", "device proof,<br>ready"], "ggg", 158, fx=2),
    lbl("Two extra round trips: <b>+100 ms</b> here, and more on any slower link.", 128, 790, 1664, "body34", fx=(3, "f-rise")),
])

# ---------------------------------------------------------------- 8 the initial window
pk = [div("pkt popin", f"left:{128+i*100}px;top:320px;--i:{i};", str(i + 1)) for i in range(10)]
pk += [div("pkt late", f"left:{128+i*100}px;top:320px;", str(i + 1), fx=(2, "f-pop", round((i - 10) * 0.2, 1))) for i in (10, 11)]
page("window", [header("Why?", "TCP sends 10 packets, then waits"),
    lbl("The server’s post-quantum proof: 15,899 bytes = 12 packets", 128, 262, 1664, "body28 muted"), *pk,
    lbl("… then it waits one full round trip for an acknowledgement, and only then sends packets 11 and 12", 128, 418, 1664, "body28 c-eve", fx=(1, "f-fade")),
    div("card cardpad7 lbl", "left:128px;top:476px;width:1664px;", '<p class="body30">The device’s proof is 14,389 bytes = 11 packets: <b>the same happens in the other direction.</b> Mutual authentication pays twice.</p>', fx=(3, "f-rise")),
    div("card lbl excard", "left:128px;top:606px;width:1664px;", '<p class="math30">set-up time ≈ (3 + x<sub>server</sub> + x<sub>device</sub>) × round trip + compute</p><p class="body28">x = 1 when that side’s proof needs more than 10 packets &#160;→&#160; 3 + 1 + 1 = 5 round trips</p>', fx=(4, "f-rise")),
    div("lbl quiz", "left:128px;top:776px;width:1664px;", '<h3 class="h36">The fix</h3><p class="body30">Raise TCP’s initial window to 30 packets: each proof leaves in one burst. <b>257 ms → 161 ms.</b></p>', fx=(5, "f-rise")),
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

# ---------------------------------------------------------------- 10 scale
C4 = "grid-template-columns:520px 1fr 1fr 1fr;"
def row4(a, vals, fx=None, head=False):
    cells = "".join(f'<p><span class="th">{v}</span></p>' if head else f'<p class="tc">{v}</p>' for v in vals)
    return div("orow ohead" if head else "orow", C4, f'<p class="tl">{a}</p>{cells}', fx=fx)
page("scale", [header("Does it scale?", "100 devices connecting at once"),
    '<div class="lbl" style="left:128px;top:290px;width:1664px">',
    row4("", [dot(BLUE) + "Classical", dot(GREEN) + "Hybrid", dot(ORANGE) + "Post-quantum"], head=True),
    row4("All ready, local link", ["69 ms", "71 ms", "117 ms"], (1, "f-rise")),
    row4("All ready, 50 ms link", ["205 ms", "207 ms", "322 ms"], (2, "f-rise")),
    row4("Memory per open session", ["70 kB", "89 kB", "200 kB"], (3, "f-rise")),
    '</div>',
    lbl("0 failed connections", 128, 690, 1664, "h36", "font-family:'Fredoka',Verdana,sans-serif;font-size:56px;font-weight:600;", fx=(4, "f-rise")),
    lbl("Devices and server shared one laptop: these are relative numbers, not the capacity of a real server.", 128, 790, 1664, "body28 muted", fx=(4, "f-rise", 0.3)),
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
       ("Novelty", "The effects were known from web studies. This confirms them for instrument links and removes the penalty.")]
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
    lbl('Individual work. AI tools used: <span class="ph">[fill in]</span>', 128, 920, 1664, "on-dark-muted", "font-size:24px;"),
], dark=True)

ORDER = ["cover", "threat", "questions", "system", "configs", "bytes", "roundtrips", "window", "after", "scale", "attacks", "demo", "limits", "recap"]
assert set(ORDER) == set(slides) == set(NOTES)
for sid in ORDER:
    with open(os.path.join(ROOT, "project", "slides", f"{sid}.html"), "w") as f:
        f.write(slides[sid] + "\n")
deck = {"v": 5, "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]},
        "title": "Project ORBIT talk: post-quantum and hybrid TLS 1.3 for scientific data acquisition", "cover": "cover", "order": ORDER,
        "sections": {}, "faces": {}, "designSystems": []}
json.dump(deck, open(os.path.join(ROOT, "project", "deck.json"), "w"), indent=1, ensure_ascii=False)
print("wrote", len(ORDER), "slides")
