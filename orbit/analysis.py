"""Turn the raw CSVs into summary tables and figures.

    python -m orbit.analysis [raw_dir] [results_dir]

Nothing is invented or adjusted here. Every figure and table is a summary of
the rows in results/raw: the median as the central value (robust to the long
tails that packet loss produces), the 25th-75th percentile range as spread, and
the number of observations stated next to it.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from orbit.configs import CONFIGS  # noqa: E402
from orbit.netem import PROFILES  # noqa: E402

# Colour follows the configuration in every figure. The three hues were checked for
# colour-blind separation; values are also printed on the bars or given in summary.md.
COLOR = {"classical": "#257de0", "pqc": "#f47230", "hybrid": "#00b894"}
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
LABEL = {name: cfg.label for name, cfg in CONFIGS.items()}
PROFILE_LABEL = {name: p.label for name, p in PROFILES.items()}
# Panel titles: the full labels are wider than a panel when four panels share one row.
PANEL_TITLE = {"lan": "Local link", "wan": "50 ms round trip", "lossy": "50 ms round trip,\n1% loss",
               "wan-iw30": "50 ms round trip,\ninitial window 30"}
SIZE_LABEL = {256: "256 B", 4096: "4 kB", 65536: "64 kB"}


# ---- statistics ----------------------------------------------------------
def summarise(df: pd.DataFrame, by: list[str], value: str) -> pd.DataFrame:
    """One row per group: valid observations, failed ones, and robust summary statistics."""
    numeric = df.assign(**{value: pd.to_numeric(df[value], errors="coerce")})
    grouped = numeric.groupby(by, sort=False)[value]
    out = grouped.agg(n="count", median="median", mean="mean", min="min", max="max")
    out["failed"] = grouped.size() - out["n"]
    for name, q in (("p25", 0.25), ("p75", 0.75), ("p95", 0.95)):
        out[name] = grouped.quantile(q)
    return out.reset_index()[[*by, "n", "failed", "median", "p25", "p75", "p95", "mean", "min", "max"]]


def relative_to_classical(summary: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Add each configuration's median as a difference from, and a multiple of, the classical baseline."""
    baseline = summary[summary["config"] == "classical"]
    if by:
        merged = summary.merge(baseline[[*by, "median"]], on=by, suffixes=("", "_classical"))
    else:
        merged = summary.assign(median_classical=baseline["median"].iloc[0])
    merged["delta"] = merged["median"] - merged["median_classical"]
    merged["x_classical"] = merged["median"] / merged["median_classical"]
    return merged.drop(columns="median_classical")


def tail_share(df: pd.DataFrame, by: list[str], value: str, factor: float = 1.25) -> pd.DataFrame:
    """Fraction of observations in each group that exceed `factor` times the group's median.
    On a lossy link this is the share of attempts that were hit by a retransmission."""
    numeric = df.assign(**{value: pd.to_numeric(df[value], errors="coerce")}).dropna(subset=[value])
    median = numeric.groupby(by, sort=False)[value].transform("median")
    slow = (numeric[value] > factor * median).rename("tail_share")
    return pd.concat([numeric[by], slow], axis=1).groupby(by, sort=False)["tail_share"].mean().reset_index()


def amortisation(setup_ms: dict[str, float], message_ms: float, messages: tuple[int, ...]) -> pd.DataFrame:
    """Extra total time (%) of a whole session versus classical, for sessions of different lengths.

    A session is one set-up plus N acknowledged messages. The set-up cost is paid once,
    so its share shrinks as the session gets longer.
    """
    rows = []
    for config, setup in setup_ms.items():
        row = {"config": config}
        for n in messages:
            row[str(n)] = 100 * (setup + n * message_ms) / (setup_ms["classical"] + n * message_ms) - 100
        rows.append(row)
    return pd.DataFrame(rows)


def bursts(packets: pd.DataFrame, gap_ms: float = 5.0) -> list[dict]:
    """Group captured data packets into bursts: packets one side sends within `gap_ms` of each other.
    Packets without data (bare acknowledgements, connection set-up) are left out."""
    out: list[dict] = []
    data = packets[packets["payload_bytes"] > 0].sort_values("t_ms", kind="stable")
    session = [c for c in ("config", "profile") if c in data]
    for row in data.to_dict("records"):
        key = {c: row[c] for c in session} | {"direction": row["direction"]}
        last = out[-1] if out else None
        if last and all(last[k] == v for k, v in key.items()) and row["t_ms"] - last["t_ms"] < gap_ms:
            last["packets"] += 1
            last["bytes"] += int(row["payload_bytes"])
        else:
            out.append(key | {"t_ms": row["t_ms"], "packets": 1, "bytes": int(row["payload_bytes"])})
    return out


# ---- figures -------------------------------------------------------------
def _style(ax, title: str, ylabel: str = "") -> None:
    ax.set_title(title, loc="left", fontsize=8.5, color=INK, fontweight="bold", pad=8, linespacing=1.15)
    ax.set_ylabel(ylabel, fontsize=8, color=MUTED)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.set_ylim(bottom=0)


def _bars(ax, groups: list[str], stats: dict[str, list[tuple[float, float, float]]], value_format: str = "") -> None:
    """Grouped bars: one group per x label, one bar per configuration. stats[config] = [(median, p25, p75), ...]."""
    width = 0.8 / len(stats)
    for i, (config, values) in enumerate(stats.items()):
        xs = [g + (i - (len(stats) - 1) / 2) * width for g in range(len(groups))]
        medians = [v[0] for v in values]
        ax.bar(xs, medians, width=width, color=COLOR[config], edgecolor="white", linewidth=1.5, label=LABEL[config])
        spread = [[m - lo for m, lo, _ in values], [hi - m for m, _, hi in values]]
        if any(s > 0 for side in spread for s in side):
            ax.errorbar(xs, medians, yerr=spread, fmt="none", ecolor=INK, elinewidth=0.9, capsize=2, alpha=0.75)
        if value_format:
            for x, (m, _, hi) in zip(xs, values):
                ax.annotate(format(m, value_format), (x, max(m, hi)), xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=7.5, color=INK)
    ax.set_xticks(range(len(groups)), groups)
    ax.margins(y=0.18)


def _legend(fig) -> None:
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR[c]) for c in COLOR]
    fig.legend(handles, [LABEL[c] for c in COLOR], loc="upper center", ncol=len(COLOR), frameon=False,
               fontsize=8.5, labelcolor=INK, handlelength=1.2, bbox_to_anchor=(0.5, 1.0))


def _stats(summary: pd.DataFrame, config: str, **where) -> tuple[float, float, float]:
    rows = summary[summary["config"] == config]
    for column, value in where.items():
        rows = rows[rows[column] == value]
    row = rows.iloc[0]
    return row["median"], row["p25"], row["p75"]


def _finish(fig):
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return fig


def fig_handshake_cost(compute: pd.DataFrame):
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.2, 3.1))
    directions = {"client_to_server_bytes": "Device → server", "server_to_client_bytes": "Server → device"}
    sizes = {c: [_stats(summarise(compute, ["config"], col), c) for col in directions] for c in COLOR}
    _bars(left, list(directions.values()), sizes, value_format=",.0f")
    _style(left, "Handshake bytes on the wire", "bytes")
    sides = {"client_cpu_ms": "Device", "server_cpu_ms": "Server"}
    cpu = {c: [_stats(summarise(compute, ["config"], col), c) for col in sides] for c in COLOR}
    _bars(right, list(sides.values()), cpu, value_format=".2f")
    _style(right, "Handshake compute time per side", "milliseconds")
    _legend(fig)
    return _finish(fig)


def fig_session_setup(network: pd.DataFrame):
    summary = summarise(network, ["profile", "config"], "session_ready_ms")
    profiles = [p for p in PROFILE_LABEL if p in set(summary["profile"])]
    fig, axes = plt.subplots(1, len(profiles), figsize=(7.2, 3.1), squeeze=False)
    for ax, profile in zip(axes[0], profiles):
        _bars(ax, [""], {c: [_stats(summary, c, profile=profile)] for c in COLOR}, value_format=".0f")
        _style(ax, PANEL_TITLE.get(profile, profile), "ms until session is ready" if ax is axes[0][0] else "")
    # Panels with the same link delay get one scale, so the tuned bars can be compared by eye with the untuned ones.
    for delay in {PROFILES[p].delay_ms for p in profiles}:
        same_link = [ax for ax, p in zip(axes[0], profiles) if PROFILES[p].delay_ms == delay]
        top = max(ax.get_ylim()[1] for ax in same_link)
        for ax in same_link:
            ax.set_ylim(0, top)
    _legend(fig)
    return _finish(fig)


def fig_by_payload(df: pd.DataFrame, value: str, ylabel: str):
    summary = summarise(df, ["profile", "payload_bytes", "config"], value)
    profiles = [p for p in PROFILE_LABEL if p in set(summary["profile"])]
    sizes = sorted(summary["payload_bytes"].unique())
    fig, axes = plt.subplots(1, len(profiles), figsize=(7.2, 3.1), squeeze=False)
    for ax, profile in zip(axes[0], profiles):
        stats = {c: [_stats(summary, c, profile=profile, payload_bytes=s) for s in sizes] for c in COLOR}
        _bars(ax, [SIZE_LABEL.get(int(s), f"{s} B") for s in sizes], stats)
        _style(ax, PANEL_TITLE.get(profile, profile), ylabel if ax is axes[0][0] else "")
        ax.set_xlabel("measurement size", fontsize=8, color=MUTED)
    _legend(fig)
    return _finish(fig)


def fig_handshake_timeline(packets: pd.DataFrame, lanes: list[tuple[str, str]] | None = None):
    """Ladder diagram of one captured session set-up per lane: what each side sent, and when.
    A lane is a (configuration, link profile) pair; by default every captured session of interest is drawn."""
    wanted = lanes or [("classical", "wan"), ("pqc", "wan"), ("hybrid", "wan"), ("pqc", "wan-iw30")]
    seen = set(zip(packets["config"], packets["profile"]))
    lanes = [lane for lane in wanted if lane in seen]
    fig, axes = plt.subplots(len(lanes), 1, figsize=(7.2, 1.3 * len(lanes) + 0.5), sharex=True, squeeze=False)
    end = packets["session_ready_ms"].max() * 1.08
    for ax, (config, profile) in zip(axes[:, 0], lanes):
        rows = packets[(packets["config"] == config) & (packets["profile"] == profile)]
        one_way = float(rows[rows["direction"] == "server->device"]["t_ms"].min())   # the reply to the first packet
        ready = float(rows["session_ready_ms"].iloc[0])
        y = {"device->server": (1, 0), "server->device": (0, 1)}
        for row in rows[rows["flags"].fillna("").str.contains("SYN")].to_dict("records"):
            a, b = y[row["direction"]]
            ax.annotate("", (row["t_ms"] + one_way, b), (row["t_ms"], a),
                        arrowprops={"arrowstyle": "->", "color": AXIS, "linewidth": 1})
        for burst in bursts(rows):
            a, b = y[burst["direction"]]
            ax.annotate("", (burst["t_ms"] + one_way, b), (burst["t_ms"], a),
                        arrowprops={"arrowstyle": "->", "color": COLOR[config],
                                    "linewidth": 1.2 if burst["packets"] == 1 else 2.6})
            label = f"{burst['packets']} pkt\n{burst['bytes'] / 1000:.1f} kB"
            ax.text(burst["t_ms"] + 2, a + (0.16 if a else -0.16), label, fontsize=6.5, color=INK,
                    va="bottom" if a else "top", ha="left", linespacing=1.05)
        ax.axvline(ready, color=INK, linewidth=0.9, linestyle=(0, (3, 2)))
        ax.text(ready + 2, 0.5, f"ready at\n{ready:.0f} ms", fontsize=7.5, color=INK, va="center", ha="left")
        ax.hlines([0, 1], 0, end, color=AXIS, linewidth=0.8)
        ax.set_yticks([0, 1], ["server", "device"])
        ax.set_ylim(-0.85, 1.85)
        ax.set_xlim(-4, end + 12)
        ax.set_title(f"{LABEL[config]}, {PANEL_TITLE[profile]}".replace(",\n", ", "), loc="left", fontsize=8.5,
                     color=INK, fontweight="bold", pad=3)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(False)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
    axes[-1, 0].set_xlabel("milliseconds since the first packet (grey: TCP connection set-up; "
                           "thick arrow: more than one packet)", fontsize=8, color=MUTED)
    fig.tight_layout()
    return fig


def fig_concurrent_setup(storms: pd.DataFrame):
    """Time until every one of N simultaneously connecting devices has a ready session."""
    summary = summarise(storms, ["profile", "devices", "config"], "all_ready_ms")
    profiles = [p for p in PROFILE_LABEL if p in set(summary["profile"])]
    fig, axes = plt.subplots(1, len(profiles), figsize=(7.2, 3.1), squeeze=False)
    for ax, profile in zip(axes[0], profiles):
        for config in COLOR:
            rows = summary[(summary["profile"] == profile) & (summary["config"] == config)].sort_values("devices")
            ax.errorbar(rows["devices"], rows["median"], yerr=[rows["median"] - rows["p25"], rows["p75"] - rows["median"]],
                        color=COLOR[config], linewidth=2, marker="o", markersize=5.5, markeredgecolor="white",
                        markeredgewidth=1.2, capsize=2, elinewidth=0.9, label=LABEL[config])
        _style(ax, PANEL_TITLE.get(profile, profile), "ms until all devices are ready" if ax is axes[0][0] else "")
        ax.set_xlabel("devices connecting at the same moment", fontsize=8, color=MUTED)
        ax.set_xticks(sorted(summary["devices"].unique()))
    _legend(fig)
    return _finish(fig)


def draw_figures(data: dict[str, pd.DataFrame]) -> dict:
    """Every figure of the report, by file name without extension."""
    plt.rcParams.update({"font.family": "sans-serif", "text.color": INK})
    return {
        "fig1_handshake_cost": fig_handshake_cost(data["handshake_compute"]),
        "fig2_session_setup": fig_session_setup(data["handshake_network"]),
        "fig3_latency": fig_by_payload(data["latency"], "latency_ms", "ms per acknowledged measurement"),
        "fig4_throughput": fig_by_payload(data["throughput"], "mbit_per_s", "Mbit/s of measurements"),
        "fig5_handshake_timeline": fig_handshake_timeline(data["handshake_packets"]),
        "fig6_concurrent_setup": fig_concurrent_setup(data["concurrent_setup"]),
    }


# ---- summary document ----------------------------------------------------
def _md(df: pd.DataFrame, formats: dict[str, str] | None = None) -> str:
    formats = formats or {}

    def cell(column, value):
        if isinstance(value, float):
            return format(value, formats.get(column, ".2f"))
        return str(value)

    lines = ["| " + " | ".join(df.columns) + " |", "|" + " --- |" * len(df.columns)]
    lines += ["| " + " | ".join(cell(c, v) for c, v in zip(df.columns, row)) + " |"
              for row in df.itertuples(index=False)]
    return "\n".join(lines)


def _pretty(df: pd.DataFrame) -> pd.DataFrame:
    """Readable names, and rows in one fixed order (the raw files are in shuffled measurement order)."""
    rank = {"profile": {p: i for i, p in enumerate(PROFILE_LABEL)}, "config": {c: i for i, c in enumerate(COLOR)}}
    keys = [c for c in ("profile", "payload_bytes", "devices", "config") if c in df]
    out = df.sort_values(keys, key=lambda s: s.map(rank[s.name]) if s.name in rank else s, kind="stable") if keys else df.copy()
    if "config" in out:
        out["config"] = out["config"].map(LABEL).fillna(out["config"])
    if "profile" in out:
        out["profile"] = out["profile"].map(PROFILE_LABEL).fillna(out["profile"])
    if "payload_bytes" in out:
        out["payload_bytes"] = out["payload_bytes"].map(lambda s: SIZE_LABEL.get(int(s), str(s)))
    return out


def write_summary(data: dict[str, pd.DataFrame], environment: dict, path: Path) -> None:
    keep = ["n", "failed", "median", "p25", "p75", "p95"]
    parts = ["# Project ORBIT: summary of measured results",
             "Generated by `python -m orbit.analysis` from the CSV files in `results/raw/`. "
             "All times are medians with the 25th-75th percentile range; `n` is the number of valid observations."]
    if environment:
        parts.append(f"Environment: Python {environment.get('python')}, {environment.get('openssl')}, "
                     f"kernel {environment.get('kernel')}, CPU {environment.get('cpu')}, "
                     f"run at {environment.get('timestamp_utc')}.")

    compute = data["handshake_compute"]
    n = int(compute.groupby("config").size().iloc[0])
    sizes = pd.DataFrame({"config": list(COLOR)})
    for column, name in (("client_to_server_bytes", "device → server (B)"), ("server_to_client_bytes", "server → device (B)")):
        medians = summarise(compute, ["config"], column).set_index("config")["median"]
        sizes[name] = sizes["config"].map(medians)
    sizes["total (B)"] = sizes.iloc[:, 1] + sizes.iloc[:, 2]
    sizes["× classical"] = sizes["total (B)"] / sizes.loc[sizes["config"] == "classical", "total (B)"].iloc[0]
    parts += [f"## 1. Handshake cost without the network (n = {n} handshakes per configuration)",
              "Bytes each side sends for one full mutually authenticated handshake:",
              _md(_pretty(sizes), {c: ",.0f" for c in sizes.columns[1:4]} | {"× classical": ".1f"})]
    for column, who in (("client_cpu_ms", "Device"), ("server_cpu_ms", "Server")):
        s = relative_to_classical(summarise(compute, ["config"], column), [])
        parts += [f"{who} compute time per handshake (ms):", _md(_pretty(s[["config", *keep, "x_classical"]]), {"median": ".3f", "p25": ".3f", "p75": ".3f", "p95": ".3f"})]

    network = data["handshake_network"]
    setup = relative_to_classical(summarise(network, ["profile", "config"], "session_ready_ms"), ["profile"])
    setup = setup.merge(tail_share(network, ["profile", "config"], "session_ready_ms"), on=["profile", "config"])
    setup["slow (%)"] = 100 * setup["tail_share"]
    parts += ["## 2. Session set-up time over the emulated link",
              "Time from the first TCP SYN until the server has confirmed the device's identity (ms). "
              "A new TCP connection and a full handshake every time; no session resumption. "
              "`slow (%)` is the share of set-ups that took more than 1.25 times the median, "
              "which on the lossy link means at least one retransmission.",
              _md(_pretty(setup[["profile", "config", *keep, "delta", "x_classical", "slow (%)"]]),
                  {"median": ".1f", "p25": ".1f", "p75": ".1f", "p95": ".1f", "delta": "+.1f", "slow (%)": ".0f"})]

    latency = summarise(data["latency"], ["profile", "payload_bytes", "config"], "latency_ms")
    parts += ["## 3. Per-message latency inside an established session",
              "Time from sending one measurement until the server's verdict arrives (ms).",
              _md(_pretty(latency[["profile", "payload_bytes", "config", *keep]]), {"median": ".2f"})]

    throughput = summarise(data["throughput"], ["profile", "payload_bytes", "config"], "mbit_per_s")
    parts += ["## 4. Bulk throughput inside an established session", "Megabits of measurement payload per second.",
              _md(_pretty(throughput[["profile", "payload_bytes", "config", *keep]]), {"median": ".1f", "p25": ".1f", "p75": ".1f", "p95": ".1f"})]

    parts += ["## 5. Effect of session length", "Extra total time of a whole session compared with classical (%), "
              "for a session of N acknowledged 4 kB measurements. The set-up cost is paid once per session."]
    for profile in [p for p in PROFILE_LABEL if p in set(setup["profile"]) and p in set(latency["profile"])]:
        ready = setup[setup["profile"] == profile].set_index("config")["median"].to_dict()
        message = latency[(latency["profile"] == profile) & (latency["config"] == "classical")
                          & (latency["payload_bytes"] == 4096)]["median"]
        if len(message):
            table = amortisation(ready, float(message.iloc[0]), (1, 10, 100, 1000))
            table.columns = ["config", "N = 1", "N = 10", "N = 100", "N = 1000"]
            parts += [f"{PROFILE_LABEL[profile]}:", _md(_pretty(table), {c: "+.1f" for c in table.columns[1:]})]

    primitive = summarise(data["primitives"], ["algorithm", "operation"], "ms")
    parts += ["## 6. Individual algorithms", f"Time per operation in milliseconds (n = {int(primitive['n'].iloc[0])} each).",
              _md(primitive[["algorithm", "operation", "median", "p25", "p75"]], {"median": ".4f", "p25": ".4f", "p75": ".4f"}),
              "Object sizes in bytes:", _md(data["sizes"])]
    record = summarise(data["record_protection"], ["operation", "payload_bytes"], "ms")
    record = record.assign(**{c: record[c] * 1000 for c in ("median", "p25", "p75")}).sort_values(
        ["payload_bytes", "operation"], ascending=[True, False])
    parts += ["AES-256-GCM, the data protection of all three configurations: time to encrypt or decrypt one "
              f"measurement, in microseconds (n = {int(record['n'].iloc[0])} each).",
              _md(_pretty(record[["payload_bytes", "operation", "median", "p25", "p75"]]),
                  {"median": ".1f", "p25": ".1f", "p75": ".1f"})]

    resources = data["resources"]
    per_config = resources.groupby("config")
    table = pd.DataFrame({"config": list(COLOR)})
    table["memory per open session, both ends (kB)"] = table["config"].map(per_config["kb_per_session"].median())
    table["process peak memory (MB)"] = table["config"].map(per_config["peak_rss_kb"].median() / 1024)
    parts += ["## 7. Memory held by open sessions",
              f"A fresh process keeps {int(resources['sessions'].iloc[0])} sessions open in memory, device and server "
              f"end each; the growth in resident memory is divided by the number of sessions "
              f"(n = {int(per_config.size().iloc[0])} processes per configuration).", _md(_pretty(table), {"process peak memory (MB)": ".1f"})]

    attacks = data["attacks"].copy()
    attacks["outcome"] = attacks.apply(
        lambda r: ("blocked" if r["defended"] else "succeeded")
        + (" (as predicted)" if r["defended"] == r["expected_defended"] else " (NOT as predicted)"), axis=1)
    grid = attacks.pivot(index=["title", "defence"], columns="config", values="outcome").reset_index()
    grid = grid.rename(columns={"title": "attack", **LABEL})
    order = {t: i for i, t in enumerate(attacks["title"].drop_duplicates())}
    grid = grid.sort_values("attack", key=lambda s: s.map(order))
    parts += ["## 8. Attack scenarios", "Each attack was executed against a live server, once per configuration.", _md(grid)]
    storms = data["concurrent_setup"]
    storm = summarise(storms, ["profile", "devices", "config"], "all_ready_ms")
    parts += ["## 9. Many devices connecting at once",
              "N devices start a new session at the same moment. Time until every one of them has a ready "
              "session (ms). All simulated devices use the same test certificate. Device connections that "
              f"failed, over the whole experiment: {int(storms['failed'].sum())}.",
              _md(_pretty(storm[["profile", "devices", "config", "n", "median", "p25", "p75"]]),
                  {"median": ".1f", "p25": ".1f", "p75": ".1f"})]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(parts) + "\n")


def build_report(raw_dir: Path, figures_dir: Path, summary_path: Path) -> None:
    raw_dir = Path(raw_dir)
    data = {p.stem: pd.read_csv(p) for p in raw_dir.glob("*.csv")}
    environment = json.loads((raw_dir / "environment.json").read_text()) if (raw_dir / "environment.json").exists() else {}
    figures_dir.mkdir(parents=True, exist_ok=True)
    for name, fig in draw_figures(data).items():
        fig.savefig(figures_dir / f"{name}.png", dpi=200, facecolor="white")
        plt.close(fig)
    write_summary(data, environment, summary_path)


def main() -> int:
    raw = Path(sys.argv[1] if len(sys.argv) > 1 else "results/raw")
    results = Path(sys.argv[2] if len(sys.argv) > 2 else "results")
    build_report(raw, results / "figures", results / "processed" / "summary.md")
    print(f"figures in {results / 'figures'}/, tables in {results / 'processed' / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
