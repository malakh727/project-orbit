from orbit import demo
from orbit.attacks import SCENARIOS


def test_demo_tells_the_whole_story_for_one_configuration(cfg, pki_root, capsys):
    assert demo.run(cfg, pki_root, measurements=3) == 0
    out = capsys.readouterr().out
    assert cfg.label in out
    assert cfg.tls_group.lower() in out.lower()          # what was actually negotiated is shown
    assert out.count("accepted") >= 3                     # the measurements got through
    for _, title, _, _ in SCENARIOS.values():             # every attack is reported
        assert title in out
    assert "BLOCKED" in out and "SUCCEEDED" in out        # six blocked, the unprotected control succeeds


def test_demo_fails_loudly_if_an_attack_outcome_is_not_the_predicted_one(cfg, pki_root, monkeypatch, capsys):
    real = demo.run_scenario

    def lying(name, cfg, pki):
        result = real(name, cfg, pki)
        if name == "tamper_in_transit":
            result.defended = False                       # pretend the tampered record was accepted
        return result

    monkeypatch.setattr(demo, "run_scenario", lying)
    assert demo.run(cfg, pki_root, measurements=1) == 1
    assert "NOT AS PREDICTED" in capsys.readouterr().out
