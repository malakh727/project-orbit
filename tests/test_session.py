"""Gateway <-> acquisition server over a real TCP + TLS 1.3 connection on loopback."""
import pytest

from orbit import netem
from orbit.configs import CONFIGS
from orbit.gateway import ConnectionRejected, Gateway
from orbit.instrument import Instrument, encode
from orbit.server import AcquisitionServer


@pytest.fixture
def start_server(pki_root):
    servers = []

    def start(cfg, **kwargs):
        server = AcquisitionServer(cfg, pki_root, **kwargs)
        server.start()
        servers.append(server)
        return server

    yield start
    for s in servers:
        s.stop()


@pytest.fixture
def connect(pki_root):
    gateways = []

    def make(cfg, server, identity="detector-01"):
        gw = Gateway(cfg, pki_root, "127.0.0.1", server.port, identity=identity)
        gateways.append(gw)
        gw.connect()
        return gw

    yield make
    for g in gateways:
        g.close()


def test_measurement_from_an_authenticated_device_is_accepted_and_stored(cfg, start_server, connect):
    server = start_server(cfg)
    ack = connect(cfg, server).send(Instrument("detector-01", seed=1).next())
    assert ack == {"seq": 1, "status": "accepted"}
    assert server.accepted == [("detector-01", 1)]


def test_session_reports_what_was_negotiated(cfg, start_server, connect):
    info = connect(cfg, start_server(cfg)).info
    assert info["version"] == "TLSv1.3"
    assert info["cipher"] == "TLS_AES_256_GCM_SHA384"
    assert info["group"].lower() == cfg.tls_group.lower()
    assert info["server_sigalg"] == cfg.sigalg


def test_connect_reports_timings_for_each_stage(cfg, start_server, pki_root):
    server = start_server(cfg)
    with Gateway(cfg, pki_root, "127.0.0.1", server.port) as gw:
        t = gw.timings
    assert t.tcp_connect_ms > 0 and t.tls_handshake_ms > 0
    # "ready" includes TCP connect, the TLS handshake and the server confirming the device identity.
    assert t.session_ready_ms >= t.tcp_connect_ms + t.tls_handshake_ms


def test_resending_a_measurement_in_the_same_session_is_reported_as_replay(cfg, start_server, connect):
    server = start_server(cfg)
    gw = connect(cfg, server)
    record = Instrument("detector-01", seed=1).next()
    gw.send(record)
    assert gw.send(record)["status"] == "replay"
    assert server.accepted == [("detector-01", 1)]


def test_resending_an_old_measurement_in_a_new_session_is_reported_as_replay(cfg, start_server, connect):
    server = start_server(cfg)
    inst = Instrument("detector-01", seed=1)
    old = inst.next()
    first = connect(cfg, server)
    first.send(old)
    first.send(inst.next())
    first.close()
    assert connect(cfg, server).send(old)["status"] == "replay"
    assert server.accepted == [("detector-01", 1), ("detector-01", 2)]


def test_without_replay_protection_a_duplicate_is_stored_twice(cfg, start_server, connect):
    # Documents the weakness the replay guard closes: TLS alone accepts the duplicate.
    server = start_server(cfg, replay_protection=False)
    gw = connect(cfg, server)
    record = Instrument("detector-01", seed=1).next()
    assert [gw.send(record)["status"], gw.send(record)["status"]] == ["accepted", "accepted"]
    assert server.accepted == [("detector-01", 1), ("detector-01", 1)]


def test_device_cannot_submit_data_under_another_devices_name(cfg, start_server, connect):
    server = start_server(cfg)
    gw = connect(cfg, server, identity="detector-02")          # genuine certificate for detector-02
    ack = gw.send(Instrument("detector-01", seed=1).next())    # ...claiming to be detector-01
    assert ack["status"] == "identity_mismatch"
    assert server.accepted == []


def test_device_with_a_certificate_from_an_untrusted_ca_gets_no_session(cfg, start_server, pki_root):
    server = start_server(cfg)
    gw = Gateway(cfg, pki_root, "127.0.0.1", server.port, identity="rogue-detector-01")
    with pytest.raises(ConnectionRejected):
        gw.connect()
    server.wait_for_connections_to_end()
    assert [e["event"] for e in server.events] == ["handshake_rejected"]
    assert server.accepted == []


def test_malformed_measurement_is_rejected(cfg, start_server, connect):
    server = start_server(cfg)
    assert connect(cfg, server).send_raw(b"this is not json")["status"] == "malformed"
    assert server.accepted == []


def test_stream_returns_a_summary_of_everything_received(cfg, start_server, connect):
    server = start_server(cfg)
    inst = Instrument("detector-01", seed=1, payload_bytes=4096)
    summary = connect(cfg, server).stream(encode(inst.next()) for _ in range(50))
    assert summary == {"accepted": 50, "rejected": 0, "bytes": 50 * 4096}
    assert len(server.accepted) == 50


def test_two_devices_can_hold_sessions_at_the_same_time(cfg, start_server, connect):
    server = start_server(cfg)
    one, two = connect(cfg, server, identity="detector-01"), connect(cfg, server, identity="detector-02")
    one.send(Instrument("detector-01", seed=1).next())
    two.send(Instrument("detector-02", seed=2).next())
    assert sorted(server.accepted) == [("detector-01", 1), ("detector-02", 1)]


def test_gateway_records_the_tcp_congestion_window_it_has_when_the_session_is_ready(cfg, start_server, connect):
    gw = connect(cfg, start_server(cfg))
    assert gw.info["congestion_window"] >= 10        # never below the kernel's initial window


@pytest.mark.skipif(not netem.available(), reason="needs CAP_NET_ADMIN (use ./run.sh test)")
def test_post_quantum_set_up_leaves_tcp_with_a_larger_window_than_classical(start_server, connect):
    # On an Ethernet-sized link the post-quantum certificate flight is more packets than the initial
    # window, so TCP has already opened its window by the time the session is ready. This is why
    # bulk transfers in a post-quantum session can start slightly faster, not slower.
    with netem.network(netem.PROFILES["wan"]):
        window = {name: connect(CONFIGS[name], start_server(CONFIGS[name])).info["congestion_window"]
                  for name in ("classical", "pqc")}
    assert window["classical"] == 10
    assert window["pqc"] > window["classical"]
