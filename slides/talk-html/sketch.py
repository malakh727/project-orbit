"""Hand-drawn (sketch) SVG pieces for the talk: wobbly double strokes, hachure fills, hand lettering.
Every shape is seeded from its own coordinates, so a rebuild gives the same drawing."""
import math, random

INK = "#1C2138"


def _rng(*key):
    return random.Random("|".join(str(k) for k in key))


def _seg(x1, y1, x2, y2, rng, rough):
    """One wobbly stroke from (x1, y1) to (x2, y2) as a cubic curve."""
    L = math.hypot(x2 - x1, y2 - y1) or 1.0
    r = min(rough, 0.3 + L / 30)
    j = lambda s=1.0: rng.uniform(-r, r) * s
    nx, ny = -(y2 - y1) / L, (x2 - x1) / L
    bow = rng.uniform(-1, 1) * min(L * 0.012, 4.0) * rough / 2
    t1, t2 = rng.uniform(0.25, 0.42), rng.uniform(0.58, 0.75)
    return (f"M{x1 + j():.1f} {y1 + j():.1f}"
            f"C{x1 + (x2 - x1) * t1 + nx * bow + j(.6):.1f} {y1 + (y2 - y1) * t1 + ny * bow + j(.6):.1f} "
            f"{x1 + (x2 - x1) * t2 + nx * bow + j(.6):.1f} {y1 + (y2 - y1) * t2 + ny * bow + j(.6):.1f} "
            f"{x2 + j():.1f} {y2 + j():.1f}")


def _p(d, color, w, dash=None, opacity=None):
    extra = f' stroke-dasharray="{dash}"' if dash else ' class="sd" pathLength="1"'
    if opacity:
        extra += f' opacity="{opacity}"'
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" '
            f'stroke-linejoin="round"{extra}/>')


def line(x1, y1, x2, y2, color=INK, w=4, rough=2.2, dash=None, seed=0):
    rng = _rng("line", x1, y1, x2, y2, seed)
    d = _seg(x1, y1, x2, y2, rng, rough)
    if not dash:
        d += _seg(x1, y1, x2, y2, rng, rough)
    return _p(d, color, w, dash)


def arrow(x1, y1, x2, y2, color=INK, w=4, rough=2.2, head=22, dash=None, seed=0, both=False):
    out = line(x1, y1, x2, y2, color, w, rough, dash, seed)

    def heads(tx, ty, fx, fy):
        a = math.atan2(ty - fy, tx - fx)
        rng = _rng("head", tx, ty, fx, fy, seed)
        d = ""
        for s in (-1, 1):
            b = a + math.pi + s * 0.42 + rng.uniform(-.06, .06)
            d += _seg(tx, ty, tx + head * math.cos(b), ty + head * math.sin(b), rng, 1.0)
        return _p(d, color, w)

    out += heads(x2, y2, x1, y1)
    if both:
        out += heads(x1, y1, x2, y2)
    return out


def rect(x, y, w, h, color=INK, fill=None, hach=None, sw=4, rough=2.2, gap=13, seed=0):
    rng = _rng("rect", x, y, w, h, seed)
    out = ""
    if fill:
        out += f'<rect class="skf" x="{x + 2:.1f}" y="{y + 2:.1f}" width="{max(w - 4, 1):.1f}" height="{max(h - 4, 1):.1f}" rx="5" fill="{fill}"/>'
    if hach:
        d, c = "", x + y + gap
        while c < x + w + y + h:
            lo, hi = max(x, c - y - h), min(x + w, c - y)
            if hi - lo > 3:
                d += _seg(lo, c - lo, hi, c - hi, rng, 1.2)
            c += gap
        if d:
            out += _p(d, hach, 2.4)
    e = [(x, y, x + w, y), (x + w, y, x + w, y + h), (x + w, y + h, x, y + h), (x, y + h, x, y)]
    d = "".join(_seg(*s, rng, rough) for s in e) + "".join(_seg(*s, rng, rough) for s in e)
    return out + _p(d, color, sw)


def ellipse(cx, cy, rx, ry, color=INK, fill=None, sw=4, rough=2.2, seed=0):
    rng = _rng("ell", cx, cy, rx, ry, seed)
    out = f'<ellipse class="skf" cx="{cx}" cy="{cy}" rx="{rx - 2}" ry="{ry - 2}" fill="{fill}"/>' if fill else ""
    d, n = "", 8
    k = 4 / 3 * math.tan(math.tau / n / 4)
    for _ in range(2):
        a0 = rng.uniform(0, math.tau)
        pts = []
        for i in range(n + 2):  # one segment of overshoot, like a pen closing a loop
            a = a0 + i * math.tau / n
            pts.append((cx + (rx + rng.uniform(-rough, rough)) * math.cos(a),
                        cy + (ry + rng.uniform(-rough, rough)) * math.sin(a), a))
        d += f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        for (x1, y1, a1), (x2, y2, a2) in zip(pts, pts[1:]):
            d += (f"C{x1 - k * rx * math.sin(a1):.1f} {y1 + k * ry * math.cos(a1):.1f} "
                  f"{x2 + k * rx * math.sin(a2):.1f} {y2 - k * ry * math.cos(a2):.1f} {x2:.1f} {y2:.1f}")
    return out + _p(d, color, sw)


def text(x, y, s, size=32, color=INK, anchor="middle", weight=400):
    lines = s if isinstance(s, (list, tuple)) else [s]
    body = "".join(f'<tspan x="{x}" dy="{0 if i == 0 else size * 1.15:.0f}">{t}</tspan>' for i, t in enumerate(lines))
    return (f'<text class="skt" x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" '
            f'font-weight="{weight}">{body}</text>')


def chip(cx, cy, s, fill, size=28, color=INK, pad=16, seed=0):
    """A short label on a tinted, hand-drawn box, centred on (cx, cy)."""
    w, h = len(s) * size * 0.44 + 2 * pad, size * 1.5
    return (rect(cx - w / 2, cy - h / 2, w, h, color=color, fill=fill, sw=2.6, rough=1.3, seed=seed)
            + text(cx, cy + size * 0.33, s, size))


def lock(cx, top, s=46, color=INK, fill="#E9B949", open_=False, seed=0):
    """A padlock whose body starts at y = top. open_ lifts the right leg of the shackle."""
    r = s * 0.3
    if open_:
        d = f"M{cx - r:.1f} {top:.1f}v{-s * 0.44:.1f}a{r:.1f} {r:.1f} 0 0 1 {2 * r:.1f} 0v{s * 0.14:.1f}"
    else:
        d = f"M{cx - r:.1f} {top:.1f}v{-s * 0.22:.1f}a{r:.1f} {r:.1f} 0 0 1 {2 * r:.1f} 0v{s * 0.22:.1f}"
    return _p(d, color, 4) + rect(cx - s / 2, top, s, s * 0.78, color=color, fill=fill, sw=3.4, rough=1.1, seed=seed)


def cylinder(x, y, w, h, color=INK, fill=None, seed=0):
    """A storage drum: top ellipse at y, sides down to y + h."""
    ry = 13
    out = ""
    if fill:
        out += (f'<path class="skf" d="M{x} {y}v{h}c0 {ry * 1.3} {w} {ry * 1.3} {w} 0v{-h}z" fill="{fill}"/>')
    out += line(x, y, x, y + h, color, seed=seed) + line(x + w, y, x + w, y + h, color, seed=seed)
    out += _p(f"M{x} {y + h}C{x} {y + h + ry * 1.35} {x + w} {y + h + ry * 1.35} {x + w} {y + h}", color, 4)
    return out + ellipse(x + w / 2, y, w / 2, ry, color, fill, seed=seed)


def tick(cx, cy, s=30, color="#2E7D4F", w=7, seed=0):
    rng = _rng("tick", cx, cy, seed)
    d = (_seg(cx - s * 0.55, cy, cx - s * 0.12, cy + s * 0.42, rng, 1.2)
         + _seg(cx - s * 0.12, cy + s * 0.42, cx + s * 0.62, cy - s * 0.5, rng, 1.2))
    return _p(d, color, w)


def cross(cx, cy, s=28, color="#B0306A", w=7, seed=0):
    rng = _rng("cross", cx, cy, seed)
    h = s / 2
    return _p(_seg(cx - h, cy - h, cx + h, cy + h, rng, 1.2) + _seg(cx + h, cy - h, cx - h, cy + h, rng, 1.2), color, w)
