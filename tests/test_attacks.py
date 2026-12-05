"""Each attack is run for real against a live server, once per configuration."""
import pytest

from orbit.attacks import SCENARIOS, run_scenario
from orbit.gateway import Gateway
from orbit.instrument import Instrument
from orbit.proxy import AttackerProxy
from orbit.server import AcquisitionServer


def test_proxy_that_only_relays_does_not_disturb_the_session(cfg, pki_root):
    with AcquisitionServer(cfg, pki_root) as server, AttackerProxy("127.0.0.1", server.port) as proxy:
        with Gateway(cfg, pki_root, "127.0.0.1", proxy.port) as gw:
            assert gw.send(Instrument("detector-01", seed=1).next())["status"] == "accepted"
        assert proxy.actions == []
        assert server.accepted == [("detector-01", 1)]


def test_every_planned_scenario_exists():
    assert set(SCENARIOS) == {
        "tamper_in_transit", "replay_tls_record", "replay_measurement", "replay_measurement_unprotected",
        "impersonate_device", "impersonate_server", "spoof_device_id",
    }


def test_measurement_modified_in_transit_is_rejected_by_the_record_layer(cfg, pki_root):
    r = run_scenario("tamper_in_transit", cfg, pki_root)
    assert r.defended is True
    assert "BAD_RECORD_MAC" in r.evidence


def test_tls_record_replayed_on_the_wire_is_rejected_by_the_record_layer(cfg, pki_root):
    r = run_scenario("replay_tls_record", cfg, pki_root)
    assert r.defended is True
    assert "BAD_RECORD_MAC" in r.evidence


def test_old_measurement_resubmitted_in_a_new_session_is_rejected_by_the_replay_guard(cfg, pki_root):
    r = run_scenario("replay_measurement", cfg, pki_root)
    assert r.defended is True
    assert "replay" in r.evidence


def test_same_replay_succeeds_when_the_replay_guard_is_switched_off(cfg, pki_root):
    # The control experiment: TLS on its own does not stop this attack.
    r = run_scenario("replay_measurement_unprotected", cfg, pki_root)
    assert r.defended is False
    assert r.expected_defended is False


def test_device_with_a_certificate_from_an_untrusted_ca_is_refused(cfg, pki_root):
    r = run_scenario("impersonate_device", cfg, pki_root)
    assert r.defended is True
    assert "CERTIFICATE_VERIFY_FAILED" in r.evidence


def test_device_refuses_to_talk_to_a_fake_server(cfg, pki_root):
    r = run_scenario("impersonate_server", cfg, pki_root)
    assert r.defended is True
    assert "CERTIFICATE_VERIFY_FAILED" in r.evidence


def test_genuine_device_cannot_submit_data_as_another_device(cfg, pki_root):
    r = run_scenario("spoof_device_id", cfg, pki_root)
    assert r.defended is True
    assert "identity_mismatch" in r.evidence


@pytest.mark.parametrize("name", list(SCENARIOS) if SCENARIOS else [])
def test_scenario_outcome_matches_what_the_design_predicts(name, cfg, pki_root):
    r = run_scenario(name, cfg, pki_root)
    assert r.defended is r.expected_defended
    assert r.config == cfg.name and r.attack == name
