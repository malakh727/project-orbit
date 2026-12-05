import csv

import pytest

from orbit import bench, netem
from orbit.configs import CONFIGS
from orbit.gateway import Gateway
from orbit.instrument import Instrument
from orbit.netem import PROFILES

needs_net_admin = pytest.mark.skipif(not netem.available(), reason="needs CAP_NET_ADMIN (use ./run.sh test)")


def test_server_runs_as_a_separate_process(cfg, pki_root):
    with bench.ServerProcess(cfg, pki_root) as server:
        with Gateway(cfg, pki_root, "127.0.0.1", server.port) as gw:
            assert gw.send(Instrument("detector-01", seed=1).next())["status"] == "accepted"


def test_compute_benchmark_gives_one_row_per_config_and_repetition(pki_root):
    rows = bench.measure_handshake_compute(CONFIGS, pki_root, reps=3)
    assert sorted((r["config"], r["rep"]) for r in rows) == sorted((c, i) for c in CONFIGS for i in range(3))
    assert all(r["client_to_server_bytes"] > 0 and r["server_cpu_ms"] > 0 for r in rows)


def test_workload_never_reuses_a_sequence_number(pki_root):
    import json
    workload = bench.Workload("detector-01")
    seqs = [json.loads(p)["sequence_number"] for size in (256, 4096) for p in workload.payloads(size, 5)]
    assert seqs == list(range(1, 11))


def test_write_csv_round_trips_rows(tmp_path):
    rows = [{"config": "pqc", "ms": 1.5}, {"config": "hybrid", "ms": 2.0}]
    bench.write_csv(tmp_path / "out" / "x.csv", rows)
    with (tmp_path / "out" / "x.csv").open() as f:
        assert list(csv.DictReader(f)) == [{"config": "pqc", "ms": "1.5"}, {"config": "hybrid", "ms": "2.0"}]


@needs_net_admin
def test_network_handshake_benchmark_times_every_config_on_the_given_link(pki_root):
    rows = bench.measure_handshake_network(CONFIGS, pki_root, PROFILES["wan"], reps=2)
    assert sorted((r["config"], r["rep"]) for r in rows) == sorted((c, i) for c in CONFIGS for i in range(2))
    assert {r["profile"] for r in rows} == {"wan"}
    # 50 ms round trip: TCP connect is one round trip, and a session can never be ready in fewer than three.
    assert all(45 <= r["tcp_connect_ms"] <= 80 and r["session_ready_ms"] >= 145 for r in rows)


@needs_net_admin
def test_latency_benchmark_has_one_row_per_acknowledged_message(pki_root):
    rows = bench.measure_latency(CONFIGS, pki_root, PROFILES["lan"], payload_sizes=(256, 4096), sessions=2, messages=3)
    assert len(rows) == len(CONFIGS) * 2 * 2 * 3
    assert all(r["status"] == "accepted" and r["latency_ms"] > 0 for r in rows)


@needs_net_admin
def test_throughput_benchmark_reports_every_byte_delivered(pki_root):
    rows = bench.measure_throughput(CONFIGS, pki_root, PROFILES["lan"], payload_sizes=(4096,), reps=1,
                                    total_bytes=40960)
    assert len(rows) == len(CONFIGS)
    assert all(r["messages"] == 10 and r["delivered_bytes"] == 40960 and r["mbit_per_s"] > 0 for r in rows)


def test_resource_probe_reports_memory_held_per_open_session(pki_root):
    rows = bench.measure_resources(CONFIGS, pki_root, sessions=50, reps=1)
    assert sorted(r["config"] for r in rows) == sorted(CONFIGS)
    assert all(r["sessions"] == 50 and r["peak_rss_kb"] > 1000 for r in rows)
    # 50 open sessions (both endpoints each) must occupy memory that the idle process did not.
    assert all(r["rss_with_sessions_kb"] > r["rss_baseline_kb"] and r["kb_per_session"] > 0 for r in rows)


@needs_net_admin
def test_concurrent_setup_benchmark_brings_every_device_to_a_ready_session(pki_root):
    rows = bench.measure_concurrent_setup(CONFIGS, pki_root, PROFILES["lan"], device_counts=(1, 8), reps=2)
    assert sorted((r["config"], r["devices"], r["rep"]) for r in rows) == sorted(
        (c, n, i) for c in CONFIGS for n in (1, 8) for i in range(2))
    assert all(r["failed"] == 0 and r["median_ready_ms"] > 0 for r in rows)
    assert all(r["all_ready_ms"] >= r["median_ready_ms"] for r in rows)   # all are ready only when the slowest is
