"""Draw the two hand-made diagrams of the paper (they illustrate the design; they contain no measured data).

    python paper/diagrams.py [output_dir]        # default: paper/figures

  architecture.png    the system under test and where each protection sits
  server_checks.png   flowchart of what the server does with a connection and with each record

The data figures of the paper come from orbit/analysis.py instead.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon  # noqa: E402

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


def _diamond(ax, cx, cy, w, h, text, size=7.2):
    ax.add_patch(Polygon([(cx - w / 2, cy), (cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2)], closed=True,
                         facecolor=STEP, edgecolor=LINE, linewidth=1))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=size, color=INK, linespacing=1.2)


def server_checks(path: Path) -> None:
    fig, ax = _canvas(6.4, 4.5, 100, 70.3)
    cx, w = 30, 52            # centre and width of the main column
    rows = {"connect": 66, "cert": 56.5, "ready": 47, "tag": 37.5, "identity": 27, "fresh": 16.5, "store": 5.5}

    _box(ax, cx - 19, rows["connect"] - 2.6, 38, 5.2, "Device opens a connection", weight="bold")
    _diamond(ax, cx, rows["cert"], w, 9, "Device certificate chains to\nthe trusted CA?  (TLS 1.3 handshake)")
    _box(ax, cx - 24, rows["ready"] - 2.9, 48, 5.8, "Session ready: the device name is taken from\nthe certificate. Wait for the next record")
    _diamond(ax, cx, rows["tag"], w, 9, "AES-256-GCM tag of the\nrecord valid?")
    _diamond(ax, cx, rows["identity"], w, 9, "device_id in the record equals\nthe certificate name?")
    _diamond(ax, cx, rows["fresh"], w, 9, "Sequence number higher than the last\none accepted from this device?")
    _box(ax, cx - 24, rows["store"] - 2.9, 48, 5.8, "Store the measurement · remember its number ·\nacknowledge “accepted”",
         edge=ACCEPT)

    order = ["connect", "cert", "ready", "tag", "identity", "fresh", "store"]
    half = {"connect": 2.6, "cert": 4.5, "ready": 2.9, "tag": 4.5, "identity": 4.5, "fresh": 4.5, "store": 2.9}
    for a, b in zip(order, order[1:]):
        _arrow(ax, (cx, rows[a] - half[a]), (cx, rows[b] + half[b]))
        if a in ("cert", "tag", "identity", "fresh"):
            ax.text(cx + 1.5, rows[a] - half[a] - 1.1, "yes", fontsize=6.8, color=MUTED, va="center")

    rejects = {"cert": "Refuse the connection\n(TLS alert, no session)", "tag": "Close the session\n(bad_record_mac alert)",
               "identity": "Reject the record:\nidentity mismatch", "fresh": "Reject the record:\nreplay"}
    for row, text in rejects.items():
        _arrow(ax, (cx + w / 2, rows[row]), (66, rows[row]), color=REJECT)
        ax.text(cx + w / 2 + 2.6, rows[row] + 1.4, "no", fontsize=6.8, color=MUTED, va="center")
        _box(ax, 66, rows[row] - 3.3, 32, 6.6, text, edge=REJECT, size=7)

    # after storing, the server waits for the next record
    ax.plot([cx - 24, 1.5, 1.5], [rows["store"], rows["store"], rows["ready"]], color=INK, linewidth=1.1)
    _arrow(ax, (1.5, rows["ready"]), (cx - 24, rows["ready"]))
    ax.text(2.8, (rows["store"] + rows["ready"]) / 2, "next record", fontsize=6.8, color=MUTED, rotation=90, va="center")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "figures")
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "sans-serif", "text.color": INK})
    architecture(out / "architecture.png")
    server_checks(out / "server_checks.png")
    print(f"diagrams written to {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
