"""Application framing on top of the secure channel.

TLS gives a byte stream, not messages, so every message is sent as
    1 byte type | 4 byte big-endian length | payload
The length is checked against a hard limit *before* any payload is read, so a
peer cannot make the receiver allocate arbitrary memory.
"""
import struct

MEASUREMENT = b"M"   # one measurement, the server answers with an ACK
STREAM = b"S"        # one measurement in a bulk stream, no per-message answer
END_STREAM = b"E"    # end of a bulk stream, the server answers with a summary ACK
ACK = b"A"           # server -> gateway: verdict on a measurement, or stream summary
READY = b"R"         # server -> gateway: device identity accepted, session is usable

MAX_FRAME_BYTES = 1 << 20  # 1 MiB
_HEADER = struct.Struct("!cI")


class FrameError(Exception):
    """The peer violated the framing protocol."""


def send_frame(sock, frame_type: bytes, payload: bytes) -> None:
    if len(payload) > MAX_FRAME_BYTES:
        raise FrameError(f"payload of {len(payload)} bytes exceeds the {MAX_FRAME_BYTES} byte limit")
    sock.sendall(_HEADER.pack(frame_type, len(payload)) + payload)


def _recv_exactly(sock, n: int) -> bytes:
    chunks, remaining = [], n
    while remaining:
        chunk = sock.recv(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def recv_frame(sock) -> tuple[bytes, bytes] | None:
    """Return (type, payload), or None if the peer closed cleanly between frames."""
    header = _recv_exactly(sock, _HEADER.size)
    if not header:
        return None
    if len(header) < _HEADER.size:
        raise FrameError("connection closed inside a frame header")
    frame_type, length = _HEADER.unpack(header)
    if length > MAX_FRAME_BYTES:
        raise FrameError(f"declared length {length} exceeds the {MAX_FRAME_BYTES} byte limit")
    payload = _recv_exactly(sock, length)
    if len(payload) < length:
        raise FrameError("connection closed inside a frame payload")
    return frame_type, payload
