import pandas as pd
import pytest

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
    }
    for name, rows in frames.items():
        pd.DataFrame(rows).to_csv(tmp_path / f"{name}.csv", index=False)
    return tmp_path


def test_report_writes_every_figure_and_a_summary_from_raw_results(raw_dir, tmp_path):
    out = tmp_path / "report"
    analysis.build_report(raw_dir, figures_dir=out / "figures", summary_path=out / "summary.md")
    figures = sorted(p.name for p in (out / "figures").glob("*.png"))
    assert figures == ["fig1_handshake_cost.png", "fig2_session_setup.png", "fig3_latency.png", "fig4_throughput.png"]
    assert all((out / "figures" / name).stat().st_size > 10_000 for name in figures)
    summary = (out / "summary.md").read_text()
    for expected in ("Post-quantum", "Hybrid", "Classical", "n =", "median", "Measurement modified in transit"):
        assert expected in summary
