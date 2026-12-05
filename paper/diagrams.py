"""Figures made only for the paper.

    python paper/diagrams.py [output_dir]        # default: paper/figures

  architecture.png         the system under test and where each protection sits (drawn by hand, no data)
  server_checks.png        flowchart of what the server does with a connection and each record (no data)
  handshake_timeline.png   three of the captured session set-ups, from results/raw/handshake_packets.csv

The other data figures of the paper are used as they are from results/figures/ (orbit/analysis.py).
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from orbit import analysis  # noqa: E402

INK, MUTED, LINE, ZONE, STEP = "#191919", "#666666", "#8a8a8a", "#f3f3f3", "#e8f0fb"
ACCEPT, REJECT, SESSION = "#1e7f5c", "#b03a2e", "#257de0"


def _canvas(width: float, height: float, x_max: float, y_max: float):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, x_max)
    ax.set_ylim(0, y_max)
    ax.axis("off")
    fig.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.005)
    return fig, ax


def _box(ax, x, y, w, h, text, *, fill="white", edge=LINE, size=7.5, weight="normal", color=INK, style="round"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"{style},pad=0,rounding_size=0.8" if style == "round" else
                                "square,pad=0", facecolor=fill, edgecolor=edge, linewidth=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=color, fontweight=weight,
            linespacing=1.25)


def _arrow(ax, start, end, *, color=INK, style="-|>", dashed=False, width=1.1, bend=0.0):
    ax.annotate("", end, start, arrowprops={"arrowstyle": style, "color": color, "linewidth": width,
                                            "linestyle": (0, (3, 2)) if dashed else "solid",
                                            "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9,
                                            "connectionstyle": f"arc3,rad={bend}"})


def architecture(path: Path) -> None:
    fig, ax = _canvas(7.2, 3.35, 100, 46.5)

    # zones
    for x, w, title in ((1, 30, "Instrument site"), (33.5, 27, "Network (emulated)"), (63, 36, "Acquisition site")):
        ax.add_patch(FancyBboxPatch((x, 13.5), w, 31.5, boxstyle="round,pad=0,rounding_size=1.2", facecolor=ZONE,
                                    edgecolor="none"))
        ax.text(x + 1.2, 42.6, title, fontsize=8, color=MUTED, fontweight="bold", va="center")

    # instrument site
    for x, w, name, role in ((2.5, 12.5, "Instrument\nsimulator", "numbered\nrecords"),
                             (18, 11.5, "Acquisition\ngateway", "TLS 1.3\nclient")):
        _box(ax, x, 22.5, w, 15, "")
        ax.text(x + w / 2, 33, name, ha="center", va="center", fontsize=7.5, color=INK, linespacing=1.25)
        ax.text(x + w / 2, 26.3, role, ha="center", va="center", fontsize=6.3, color=MUTED, linespacing=1.2)
    _arrow(ax, (15, 31.5), (18, 31.5))

    # link
    ax.plot([29.5, 65], [32.3, 32.3], color=SESSION, linewidth=2.2, solid_capstyle="butt")
    ax.plot([29.5, 65], [30.7, 30.7], color=SESSION, linewidth=2.2, solid_capstyle="butt")
    ax.text(47, 38.4, "Mutually authenticated\nTLS 1.3 session", ha="center", va="center", fontsize=7.5, color=INK,
            fontweight="bold", linespacing=1.2)
    ax.text(47, 34.4, "AES-256-GCM records", ha="center", va="center", fontsize=6.5, color=MUTED)
    ax.text(53.3, 25.6, "delay · loss ·\n1500-byte packets", ha="center", va="center", fontsize=6.5, color=MUTED,
            linespacing=1.2)
    _box(ax, 35, 15.5, 16.5, 7.5, "On-path attacker\n(attack tests only)", edge=REJECT, size=6.8)
    _arrow(ax, (41, 23), (41, 30.3), color=REJECT, dashed=True)

    # acquisition server and its checks
    _box(ax, 65, 15, 32.5, 25.5, "", fill="white")
    ax.text(81.25, 38.3, "Acquisition server", ha="center", va="center", fontsize=7.5, color=INK, fontweight="bold")
    checks = ("1  Device certificate valid?", "2  Record authentic? (AES-GCM)", "3  device_id = certificate name?",
              "4  Sequence number fresh?")
    for i, text in enumerate(checks):
        _box(ax, 66.5, 32 - 4.35 * i, 22.5, 3.6, text, fill=STEP, edge="none", size=6.6, style="square")
        if i:
            _arrow(ax, (77.75, 36 - 4.35 * i), (77.75, 35.6 - 4.35 * i), width=0.8)
    _box(ax, 90.3, 18.95, 6, 3.6, "store", fill="white", edge=ACCEPT, size=6.6, color=ACCEPT, style="square")
    _arrow(ax, (89, 20.75), (90.3, 20.75), color=ACCEPT, width=0.9)

    # certificate hierarchy
    _box(ax, 1, 1.2, 98, 9.3, "", fill="white", edge=LINE)
    ax.text(2.6, 8.3, "Test certificate hierarchy (one per signature algorithm)", fontsize=7, color=MUTED,
            fontweight="bold", va="center")
    _box(ax, 39.5, 2.3, 26, 4.4, "Root CA  →  Issuing CA  →  signs", size=7)
    ax.text(23.75, 4.5, "device certificate\nand private key", ha="center", va="center", fontsize=6.5, color=INK,
            linespacing=1.2)
    ax.text(81.25, 4.5, "server certificate\nand private key", ha="center", va="center", fontsize=6.5, color=INK,
            linespacing=1.2)
    _arrow(ax, (39.5, 4.5), (31.5, 4.5), width=0.9)
    _arrow(ax, (65.5, 4.5), (73.5, 4.5), width=0.9)
    _arrow(ax, (23.75, 10.5), (23.75, 22.5), color=LINE, dashed=True, width=0.9)
    _arrow(ax, (81.25, 10.5), (81.25, 15), color=LINE, dashed=True, width=0.9)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def _diamond(ax, cx, cy, w, h, text, size=6.8):
    ax.add_patch(Polygon([(cx - w / 2, cy), (cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2)], closed=True,
                         facecolor=STEP, edgecolor=LINE, linewidth=1))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=size, color=INK, linespacing=1.2)


def server_checks(path: Path) -> None:
    """Left-to-right flowchart, drawn at the width of the text column so that its labels print at full size."""
    fig, ax = _canvas(6.5, 2.0, 100, 30.8)
    row, top, bottom = 18.5, 27.4, 1.2          # main row centre, loop line, lower edge of the reject boxes
    dw, dh, bw, bh, rh, gap = 12.8, 12.6, 13.2, 9.8, 6.8, 2.98
    order = ["cert", "ready", "tag", "identity", "fresh", "store"]
    half = {"cert": dw / 2, "ready": bw / 2, "tag": dw / 2, "identity": dw / 2, "fresh": dw / 2, "store": bw / 2}
    centre, x = {}, 7.0                         # nodes are laid out left to right with equal gaps
    for name in order:
        centre[name] = x + half[name]
        x += 2 * half[name] + gap

    ax.text(3.4, row + 2.7, "device\nconnects", ha="center", va="center", fontsize=6.4, color=MUTED, linespacing=1.15)
    _arrow(ax, (0.6, row), (centre["cert"] - dw / 2, row))
    _diamond(ax, centre["cert"], row, dw, dh, "Device\ncertificate\nvalid?")
    _box(ax, centre["ready"] - bw / 2, row - bh / 2, bw, bh, "Session ready:\nname taken from\nthe certificate", size=6.3)
    _diamond(ax, centre["tag"], row, dw, dh, "Record\nAES-GCM tag\nvalid?")
    _diamond(ax, centre["identity"], row, dw, dh, "device_id =\ncertificate\nname?", size=6.5)
    _diamond(ax, centre["fresh"], row, dw, dh, "Sequence\nnumber new for\nthis device?", size=6.5)
    _box(ax, centre["store"] - bw / 2, row - bh / 2, bw, bh, "Store, remember\nthe number, reply\n“accepted”",
         edge=ACCEPT, size=6.3)

    for a, b in zip(order, order[1:]):
        _arrow(ax, (centre[a] + half[a], row), (centre[b] - half[b], row))
        if a != "ready":
            ax.text(centre[a] + half[a] - 0.5, row + 1.7, "yes", fontsize=6, color=MUTED, va="center")

    rejects = {"cert": "Refuse connection\n(TLS alert)", "tag": "Close the session\n(bad_record_mac)",
               "identity": "Reject the record:\nidentity mismatch", "fresh": "Reject the record:\nreplay"}
    for name, text in rejects.items():
        _arrow(ax, (centre[name], row - dh / 2), (centre[name], bottom + rh), color=REJECT)
        ax.text(centre[name] + 0.9, (row - dh / 2 + bottom + rh) / 2, "no", fontsize=6, color=MUTED, va="center")
        _box(ax, centre[name] - 7.4, bottom, 14.8, rh, text, edge=REJECT, size=6.4)

    # after storing, the server waits for the next record of the same session
    ax.plot([centre["store"], centre["store"], centre["ready"]], [row + bh / 2, top, top], color=INK, linewidth=1.1)
    _arrow(ax, (centre["ready"], top), (centre["ready"], row + bh / 2))
    ax.text((centre["store"] + centre["ready"]) / 2, top + 1.5, "next record", fontsize=6.2, color=MUTED, ha="center",
            va="center")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "figures")
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "sans-serif", "text.color": INK})
    architecture(out / "architecture.png")
    server_checks(out / "server_checks.png")
    timeline = analysis.fig_handshake_timeline(pd.read_csv(REPO / "results/raw/handshake_packets.csv"),
                                               lanes=[("classical", "wan"), ("pqc", "wan"), ("pqc", "wan-iw30")])
    timeline.savefig(out / "handshake_timeline.png", dpi=200, facecolor="white")
    plt.close(timeline)
    print(f"diagrams written to {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
