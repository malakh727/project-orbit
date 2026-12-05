"""Acquisition gateway: the device side of the link.

Opens a mutually authenticated TLS 1.3 session to the server and sends
measurements over it, timing each stage so the cost of establishing the session
can be reported separately from the cost of sending data.
"""
import json
import socket
import ssl
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Iterable

from orbit.channel import SERVER_NAME, client_context
from orbit.configs import CryptoConfig
from orbit.framing import ACK, END_STREAM, MEASUREMENT, READY, STREAM, FrameError, recv_frame, send_frame
from orbit.instrument import encode
from orbit.netem import congestion_window


class ConnectionRejected(Exception):
    """No session: the handshake failed or the server refused the device."""


class ConnectionLost(Exception):
    """An established session broke, e.g. the peer rejected a record and closed."""


@dataclass(frozen=True)
class SessionTimings:
    tcp_connect_ms: float     # TCP three-way handshake
    tls_handshake_ms: float   # TLS 1.3 handshake as seen by the device
    session_ready_ms: float   # from first SYN until the server has confirmed the device identity


class Gateway:
    def __init__(self, cfg: CryptoConfig, pki_root: Path, host: str, port: int,
                 identity: str = "detector-01", timeout: float = 60.0) -> None:
        self._ctx = client_context(cfg, pki_root, identity)
        self._address = (host, port)
        self._timeout = timeout
        self._tls: ssl.SSLSocket | None = None
        self.timings: SessionTimings | None = None
        self.info: dict = {}
        self.last_latency_ms: float | None = None

    def connect(self) -> SessionTimings:
        start = perf_counter()
        raw = socket.create_connection(self._address, timeout=self._timeout)
        raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        connected = perf_counter()
        try:
            tls = self._ctx.wrap_socket(raw, server_hostname=SERVER_NAME)
            handshaken = perf_counter()
            # In TLS 1.3 the device finishes its handshake before the server has checked the
            # device certificate, so the session only counts once the server says READY.
            frame = recv_frame(tls)
        except (ssl.SSLError, OSError, FrameError) as exc:
            raw.close()
            raise ConnectionRejected(getattr(exc, "reason", None) or str(exc)) from exc
        if frame is None or frame[0] != READY:
            raw.close()
            raise ConnectionRejected("server closed the connection without confirming the session")
        ready = perf_counter()
        self._tls = tls
        self.timings = SessionTimings((connected - start) * 1e3, (handshaken - connected) * 1e3,
                                      (ready - start) * 1e3)
        self.info = {"version": tls.version(), "cipher": tls.cipher()[0], "group": tls.group(),
                     "server_sigalg": tls.server_sigalg(), "client_sigalg": tls.client_sigalg(),
                     "congestion_window": congestion_window(tls)}
        return self.timings

    def send(self, measurement: dict) -> dict:
        return self.send_raw(encode(measurement))

    def send_raw(self, payload: bytes) -> dict:
        """Send one measurement and wait for the server's verdict."""
        start = perf_counter()
        ack = self._exchange(MEASUREMENT, payload)
        self.last_latency_ms = (perf_counter() - start) * 1e3
        return ack

    def stream(self, payloads: Iterable[bytes]) -> dict:
        """Send many measurements back to back; the server answers once at the end."""
        try:
            for payload in payloads:
                send_frame(self._tls, STREAM, payload)
        except (ssl.SSLError, OSError) as exc:
            raise ConnectionLost(getattr(exc, "reason", None) or str(exc)) from exc
        return self._exchange(END_STREAM, b"")

    def _exchange(self, frame_type: bytes, payload: bytes) -> dict:
        try:
            send_frame(self._tls, frame_type, payload)
            frame = recv_frame(self._tls)
        except (ssl.SSLError, OSError, FrameError) as exc:
            raise ConnectionLost(getattr(exc, "reason", None) or str(exc)) from exc
        if frame is None or frame[0] != ACK:
            raise ConnectionLost("server closed the session without answering")
        return json.loads(frame[1])

    def close(self) -> None:
        if self._tls is not None:
            self._tls.close()
            self._tls = None

    def __enter__(self) -> "Gateway":
        self.connect()
        return self

    def __exit__(self, *exc) -> None:
        self.close()
