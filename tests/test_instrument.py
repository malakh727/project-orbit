import pytest

from orbit.instrument import Instrument, encode


def test_sequence_numbers_start_at_one_and_increase_by_one():
    inst = Instrument("detector-01", seed=1)
    assert [inst.next()["sequence_number"] for _ in range(3)] == [1, 2, 3]


def test_measurement_carries_identity_utc_timestamp_and_readings():
    m = Instrument("detector-01", seed=1).next()
    assert m["device_id"] == "detector-01"
    assert m["timestamp"].endswith("Z")
    assert set(m["measurements"]) == {"voltage", "temperature", "pressure", "detector_count"}


@pytest.mark.parametrize("size", [256, 4096, 65536])
def test_encoded_measurement_is_exactly_the_requested_size(size):
    inst = Instrument("detector-01", seed=1, payload_bytes=size)
    assert {len(encode(inst.next())) for _ in range(200)} == {size}


def test_same_seed_gives_the_same_readings():
    a, b = Instrument("d", seed=7), Instrument("d", seed=7)
    assert [a.next()["measurements"] for _ in range(5)] == [b.next()["measurements"] for _ in range(5)]


def test_different_seeds_give_different_readings():
    assert Instrument("d", seed=1).next()["measurements"] != Instrument("d", seed=2).next()["measurements"]


def test_payload_too_small_to_hold_a_measurement_is_rejected():
    with pytest.raises(ValueError):
        Instrument("detector-01", seed=1, payload_bytes=64)
