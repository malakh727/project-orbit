import socket
import struct
import threading

import pytest

from orbit.framing import MAX_FRAME_BYTES, MEASUREMENT, STREAM, FrameError, recv_frame, send_frame


@pytest.fixture
def pair():
    a, b = socket.socketpair()
    yield a, b
    a.close()
    b.close()


def test_frame_round_trips_type_and_payload(pair):
    a, b = pair
    send_frame(a, MEASUREMENT, b"hello")
    assert recv_frame(b) == (MEASUREMENT, b"hello")


def test_frames_sent_back_to_back_are_kept_apart(pair):
    a, b = pair
    send_frame(a, MEASUREMENT, b"one")
    send_frame(a, STREAM, b"")
    send_frame(a, MEASUREMENT, b"three")
    assert [recv_frame(b) for _ in range(3)] == [(MEASUREMENT, b"one"), (STREAM, b""), (MEASUREMENT, b"three")]


def test_frame_larger_than_one_read_is_reassembled(pair):
    a, b = pair
    payload = bytes(range(256)) * 1000  # 256 kB, far more than one recv() returns
    sender = threading.Thread(target=send_frame, args=(a, MEASUREMENT, payload))
    sender.start()
    assert recv_frame(b) == (MEASUREMENT, payload)
    sender.join()


def test_clean_close_between_frames_returns_none(pair):
    a, b = pair
    a.close()
    assert recv_frame(b) is None


def test_close_in_the_middle_of_a_frame_is_an_error(pair):
    a, b = pair
    a.sendall(struct.pack("!cI", MEASUREMENT, 10) + b"abc")
    a.close()
    with pytest.raises(FrameError):
        recv_frame(b)


def test_declared_length_above_the_limit_is_rejected_without_reading_it(pair):
    a, b = pair
    a.sendall(struct.pack("!cI", MEASUREMENT, MAX_FRAME_BYTES + 1))
    with pytest.raises(FrameError):
        recv_frame(b)


def test_sending_a_payload_above_the_limit_is_refused(pair):
    a, _ = pair
    with pytest.raises(FrameError):
        send_frame(a, MEASUREMENT, b"x" * (MAX_FRAME_BYTES + 1))
