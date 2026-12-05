from orbit.replay import ReplayGuard


def test_first_message_from_a_device_is_fresh():
    assert ReplayGuard().accept("detector-01", 1) is True


def test_increasing_sequence_numbers_are_fresh():
    g = ReplayGuard()
    assert [g.accept("detector-01", s) for s in (1, 2, 3)] == [True, True, True]


def test_same_sequence_number_twice_is_a_replay():
    g = ReplayGuard()
    g.accept("detector-01", 1042)
    assert g.accept("detector-01", 1042) is False


def test_older_sequence_number_is_a_replay():
    g = ReplayGuard()
    g.accept("detector-01", 10)
    assert g.accept("detector-01", 7) is False


def test_gap_from_lost_messages_does_not_block_later_ones():
    g = ReplayGuard()
    g.accept("detector-01", 1)
    assert g.accept("detector-01", 50) is True


def test_a_rejected_replay_does_not_change_what_is_fresh_next():
    g = ReplayGuard()
    g.accept("detector-01", 5)
    g.accept("detector-01", 3)
    assert g.accept("detector-01", 6) is True
    assert g.accept("detector-01", 4) is False


def test_devices_are_tracked_independently():
    g = ReplayGuard()
    g.accept("detector-01", 100)
    assert g.accept("detector-02", 1) is True
