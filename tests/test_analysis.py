import pandas as pd
import pytest
from matplotlib.text import Text

from orbit import analysis


def test_summarise_reports_count_median_and_quartiles_per_group():
    df = pd.DataFrame({"config": ["a"] * 5 + ["b"] * 3, "ms": [1, 2, 3, 4, 100, 10, 20, 30]})
    s = analysis.summarise(df, ["config"], "ms").set_index("config")
    assert s.loc["a", "n"] == 5 and s.loc["a", "median"] == 3 and s.loc["a", "p25"] == 2 and s.loc["a", "p75"] == 4
    assert s.loc["b", "n"] == 3 and s.loc["b", "median"] == 20
    assert s.loc["a", "mean"] == 22          # the mean is dragged by the outlier, the median is not


def test_summarise_counts_failed_observations_separately():
    df = pd.DataFrame({"config": ["a", "a", "a"], "ms": [1.0, 3.0, None]})
    s = analysis.summarise(df, ["config"], "ms").iloc[0]
    assert s["n"] == 2 and s["failed"] == 1 and s["median"] == 2


def test_relative_to_classical_gives_each_config_as_a_multiple_of_the_baseline():
    s = pd.DataFrame({"profile": ["wan"] * 3, "config": ["classical", "pqc", "hybrid"], "median": [150.0, 250.0, 153.0]})
    out = analysis.relative_to_classical(s, ["profile"]).set_index("config")
    assert out.loc["classical", "x_classical"] == 1
    assert out.loc["pqc", "x_classical"] == pytest.approx(250 / 150)
    assert out.loc["pqc", "delta"] == 100


def test_tail_share_is_the_fraction_of_observations_well_above_the_group_median():
    df = pd.DataFrame({"config": ["a"] * 10, "ms": [100.0] * 8 + [130.0, 900.0]})
    share = analysis.tail_share(df, ["config"], "ms", factor=1.25)
    assert share.iloc[0]["tail_share"] == pytest.approx(0.2)     # 130 and 900 are above 125


def test_amortisation_shows_setup_overhead_shrinking_with_session_length():
    table = analysis.amortisation(setup_ms={"classical": 150.0, "pqc": 250.0}, message_ms=50.0,
                                  messages=(1, 100))
    row = table.set_index("config").loc["pqc"]
    assert row["1"] == pytest.approx(100 * (250 + 50) / (150 + 50) - 100)      # +50 % for a one-message session
    assert row["100"] == pytest.approx(100 * (250 + 5000) / (150 + 5000) - 100)  # under 2 % for 100 messages


# One session set-up as captured on the wire: (time in ms, direction, TCP payload bytes, flags).
PACKETS = [(0.0, "device->server", 0, "SYN"), (25.0, "server->device", 0, "SYN"), (50.0, "device->server", 0, ""),
           (50.4, "device->server", 1400, ""),
           *[(76.0 + i / 10, "server->device", 1400, "") for i in range(10)],
           (102.0, "device->server", 0, ""),
           (128.0, "server->device", 1400, ""), (128.2, "server->device", 500, ""),
           (154.0, "device->server", 900, "")]


def test_packets_sent_together_by_one_side_form_one_burst():
    packets = pd.DataFrame([{"config": "pqc", "profile": "wan", "t_ms": t, "direction": d, "payload_bytes": size}
                            for t, d, size, _ in PACKETS])
    bursts = analysis.bursts(packets)
    # Bare acknowledgements carry no data and are left out; the ten-packet flight is one burst, its tail another.
    assert [(b["direction"], b["packets"], b["bytes"]) for b in bursts] == [
        ("device->server", 1, 1400), ("server->device", 10, 14000), ("server->device", 2, 1900),
        ("device->server", 1, 900)]
    assert [b["t_ms"] for b in bursts] == [50.4, 76.0, 128.0, 154.0]


@pytest.fixture
def raw_dir(tmp_path):
    """A tiny but complete set of raw result files with the real column names."""
    configs, profiles = ["classical", "pqc", "hybrid"], ["lan", "wan", "lossy"]
    frames = {
        "handshake_compute": [{"config": c, "rep": r, "client_to_server_bytes": 1000 * (i + 1),
                               "server_to_client_bytes": 1200 * (i + 1), "client_cpu_ms": 0.5 + i,
                               "server_cpu_ms": 0.4 + i, "flights": "c1/s2/c3"}
                              for i, c in enumerate(configs) for r in range(4)],
        "handshake_network": [{"config": c, "profile": p, "rep": r, "tcp_connect_ms": 50.0, "tls_handshake_ms": 55.0,
                               "session_ready_ms": 150.0 + 40 * i + r, "group": "g", "error": ""}
                              for i, c in enumerate(configs) for p in profiles + ["wan-iw30"] for r in range(4)],
        "latency": [{"config": c, "profile": p, "payload_bytes": size, "session": 0, "msg_index": m,
                     "latency_ms": 1.0 + m + size / 4096, "status": "accepted"}
                    for c in configs for p in profiles for size in (256, 4096, 65536) for m in range(4)],
        "throughput": [{"config": c, "profile": p, "payload_bytes": size, "rep": r, "messages": 10,
                        "delivered_bytes": 10 * size, "accepted": 10, "seconds": 0.1, "mbit_per_s": 80.0 + r,
                        "msgs_per_s": 100.0, "error": ""}
                       for c in configs for p in profiles for size in (256, 4096, 65536) for r in range(3)],
        "primitives": [{"algorithm": a, "operation": o, "rep": r, "ms": 0.1 + r / 100}
                       for a, o in (("X25519", "keygen"), ("ML-KEM-768", "keygen"), ("ML-DSA-65", "sign"))
                       for r in range(4)],
        "sizes": [{"algorithm": "ML-KEM-768", "object": "public key", "bytes": 1184}],
        "resources": [{"config": c, "rep": r, "sessions": 500, "rss_baseline_kb": 30000, "rss_with_sessions_kb": 40000,
                       "kb_per_session": 20.0 + i, "peak_rss_kb": 41000}
                      for i, c in enumerate(configs) for r in range(2)],
        "attacks": [{"attack": "tamper_in_transit", "config": c, "title": "Measurement modified in transit",
                     "defence": "AES-256-GCM", "expected_defended": True, "defended": True, "evidence": "e"}
                    for c in configs],
        "concurrent_setup": [{"config": c, "profile": p, "devices": n, "rep": r, "all_ready_ms": 5.0 * n + i + r,
                              "median_ready_ms": 3.0 * n, "failed": 0}
                             for i, c in enumerate(configs) for p in ("lan", "wan") for n in (1, 10, 100)
                             for r in range(3)],
        "record_protection": [{"algorithm": "AES-256-GCM", "operation": o, "payload_bytes": size, "rep": r,
                               "ms": 0.001 * (1 + r)}
                              for o in ("encrypt", "decrypt") for size in (256, 4096, 65536) for r in range(4)],
        "handshake_packets": [{"config": c, "profile": p, "session_ready_ms": 150.0 + 100 * (c == "pqc"),
                               "t_ms": t, "direction": d, "payload_bytes": size, "flags": flags}
                              for c in configs for p in ("wan", "wan-iw30")
                              for t, d, size, flags in PACKETS],
    }
    for name, rows in frames.items():
        pd.DataFrame(rows).to_csv(tmp_path / f"{name}.csv", index=False)
    return tmp_path


def test_report_writes_every_figure_and_a_summary_from_raw_results(raw_dir, tmp_path):
    out = tmp_path / "report"
    analysis.build_report(raw_dir, figures_dir=out / "figures", summary_path=out / "summary.md")
    figures = sorted(p.name for p in (out / "figures").glob("*.png"))
    assert figures == ["fig1_handshake_cost.png", "fig2_session_setup.png", "fig3_latency.png", "fig4_throughput.png",
                       "fig5_handshake_timeline.png", "fig6_concurrent_setup.png"]
    assert all((out / "figures" / name).stat().st_size > 10_000 for name in figures)
    summary = (out / "summary.md").read_text()
    for expected in ("Post-quantum", "Hybrid", "Classical", "n =", "median", "Measurement modified in transit",
                     "Many devices connecting at once", "AES-256-GCM"):
        assert expected in summary


def _panel_titles(fig):
    for ax in fig.axes:
        text = ax.get_title(loc="left")
        if text:
            yield ax, next(t for t in ax.findobj(Text) if t.get_text() == text)


def test_no_panel_title_is_wider_than_its_panel(raw_dir):
    data = {p.stem: pd.read_csv(p) for p in raw_dir.glob("*.csv")}
    figures = analysis.draw_figures(data)
    assert sorted(figures) == ["fig1_handshake_cost", "fig2_session_setup", "fig3_latency", "fig4_throughput",
                               "fig5_handshake_timeline", "fig6_concurrent_setup"]
    for name, fig in figures.items():
        fig.canvas.draw()
        for ax, title in _panel_titles(fig):
            overflow = title.get_window_extent().x1 - ax.get_window_extent().x1
            assert overflow <= 1, f"{name}: title {title.get_text()!r} runs {overflow:.0f} px past its panel"


def test_long_link_panels_of_the_setup_figure_share_one_scale():
    medians = {"lan": (3, 6, 3), "wan": (157, 257, 158), "wan-iw30": (157, 161, 158)}
    rows = [{"config": c, "profile": p, "session_ready_ms": ms + r}
            for p, by_config in medians.items()
            for c, ms in zip(("classical", "pqc", "hybrid"), by_config) for r in range(3)]
    local, long_link, tuned = analysis.fig_session_setup(pd.DataFrame(rows)).axes
    assert long_link.get_ylim() == tuned.get_ylim()    # tuned bars must be comparable by eye with the untuned ones
    assert local.get_ylim()[1] < 20                    # the local link keeps its own, much smaller, scale


def _config_columns(markdown: str) -> list[list[str]]:
    """The values of the `config` column of every markdown table that has one."""
    columns, current, index = [], None, None
    for line in markdown.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else None
        if cells is None:
            current = index = None
        elif current is None:
            index = cells.index("config") if "config" in cells else None
            current = []
            if index is not None:
                columns.append(current)
        elif index is not None and not set(cells[index]) <= {"-", " "}:
            current.append(cells[index])
    return columns


def test_summary_lists_configurations_in_one_fixed_order_whatever_the_measurement_order(raw_dir, tmp_path):
    for name in ("handshake_compute", "handshake_network", "latency", "throughput"):
        path = raw_dir / f"{name}.csv"
        pd.read_csv(path).iloc[::-1].to_csv(path, index=False)      # measurements arrive in shuffled order
    analysis.build_report(raw_dir, figures_dir=tmp_path / "f", summary_path=tmp_path / "summary.md")
    columns = _config_columns((tmp_path / "summary.md").read_text())
    assert len(columns) >= 6
    for column in columns:
        assert column == ["Classical", "Post-quantum", "Hybrid"] * (len(column) // 3)


def test_timeline_figure_has_one_lane_per_captured_session_with_the_ready_time_marked(raw_dir):
    packets = pd.read_csv(raw_dir / "handshake_packets.csv")
    fig = analysis.fig_handshake_timeline(packets)
    titles = [ax.get_title(loc="left") for ax in fig.axes]
    # classical, post-quantum and hybrid on the plain link, then the post-quantum session on the tuned link
    assert len(titles) == 4 and titles[0].startswith("Classical") and "initial window 30" in titles[-1]
    assert sum("250" in t.get_text() for t in fig.axes[1].texts) == 1      # "ready at 250 ms" on the post-quantum lane


def test_timeline_can_be_limited_to_chosen_sessions(raw_dir):
    packets = pd.read_csv(raw_dir / "handshake_packets.csv")
    fig = analysis.fig_handshake_timeline(packets, lanes=[("classical", "wan"), ("pqc", "wan-iw30")])
    titles = [ax.get_title(loc="left") for ax in fig.axes]
    assert len(titles) == 2 and titles[0].startswith("Classical") and titles[1].startswith("Post-quantum")
