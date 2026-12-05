"""Remote acquisition server: receives, authenticates, checks and stores measurements.

What the server enforces, in order:
  1. TLS 1.3 mutual authentication (channel.py). A device without a certificate
     from the trusted CA never gets a session.
  2. Identity binding: the `device_id` inside a measurement must equal the name
     in the certificate the session was authenticated with.
  3. Freshness: the sequence number must be new for that device (replay.py).
Integrity of the bytes in transit is enforced below all of this by the AES-GCM
record layer; a modified record never reaches this code.
"""
import json
import socket
import ssl
import threading
from pathlib import Path

from orbit.channel import server_context
from orbit.configs import CryptoConfig
from orbit.framing import ACK, END_STREAM, MEASUREMENT, READY, STREAM, FrameError, recv_frame, send_frame
from orbit.replay import ReplayGuard


class AcquisitionServer:
    def __init__(self, cfg: CryptoConfig, pki_root: Path, host: str = "127.0.0.1", port: int = 0,
                 replay_protection: bool = True, identity: str = "server") -> None:
        self.cfg = cfg
        self.replay_protection = replay_protection
        self.accepted: list[tuple[str, int]] = []   # (device_id, sequence_number) of stored measurements
        self.events: list[dict] = []                # everything the server refused, and why
        self.port = port
        self._host = host
        self._ctx = server_context(cfg, pki_root, identity=identity)
        self._guard = ReplayGuard()
        self._lock = threading.Lock()
        self._idle = threading.Condition(self._lock)
        self._active = 0
        self._connections: set[socket.socket] = set()
        self._listener: socket.socket | None = None

    # ---- lifecycle -------------------------------------------------------
    def start(self) -> None:
        self._listener = socket.create_server((self._host, self.port), backlog=128)
        self.port = self._listener.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.close()
        with self._lock:
            connections = list(self._connections)
        for conn in connections:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.wait_for_connections_to_end()

    def wait_for_connections_to_end(self, timeout: float = 5.0) -> bool:
        """Block until every connection handler has finished (and logged its outcome)."""
        with self._idle:
            return self._idle.wait_for(lambda: self._active == 0, timeout)

    def __enter__(self) -> "AcquisitionServer":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    # ---- connection handling ---------------------------------------------
    def _accept_loop(self) -> None:
        while True:
            try:
                raw, _ = self._listener.accept()
            except OSError:
                return   # listener closed by stop()
            with self._lock:
                self._active += 1
                self._connections.add(raw)
            threading.Thread(target=self._serve, args=(raw,), daemon=True).start()

    def _serve(self, raw: socket.socket) -> None:
        try:
            raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            raw.settimeout(60)
            try:
                tls = self._ctx.wrap_socket(raw, server_side=True)
            except (ssl.SSLError, OSError) as exc:
                self._log("handshake_rejected", reason=_reason(exc))
                return
            device = dict(item[0] for item in tls.getpeercert()["subject"])["commonName"]
            try:
                send_frame(tls, READY, json.dumps({"device": device}).encode())
                self._session(tls, device)
            except ssl.SSLError as exc:
                # Raised by the record layer, e.g. a record whose AES-GCM tag does not verify.
                self._log("record_rejected", device=device, reason=_reason(exc))
            except (FrameError, OSError) as exc:
                self._log("connection_error", device=device, reason=_reason(exc))
            finally:
                tls.close()
        finally:
            raw.close()
            with self._idle:
                self._connections.discard(raw)
                self._active -= 1
                self._idle.notify_all()

    def _session(self, tls: ssl.SSLSocket, device: str) -> None:
        stream = {"accepted": 0, "rejected": 0, "bytes": 0}
        while (frame := recv_frame(tls)) is not None:
            frame_type, payload = frame
            if frame_type == MEASUREMENT:
                seq, status = self._judge(device, payload)
                send_frame(tls, ACK, json.dumps({"seq": seq, "status": status}).encode())
            elif frame_type == STREAM:
                _, status = self._judge(device, payload)
                stream["accepted" if status == "accepted" else "rejected"] += 1
                stream["bytes"] += len(payload)
            elif frame_type == END_STREAM:
                send_frame(tls, ACK, json.dumps(stream).encode())
                stream = {"accepted": 0, "rejected": 0, "bytes": 0}
            else:
                raise FrameError(f"unexpected frame type {frame_type!r}")

    # ---- per-measurement checks ------------------------------------------
    def _judge(self, device: str, payload: bytes) -> tuple[int | None, str]:
        try:
            record = json.loads(payload)
            claimed, seq = record["device_id"], record["sequence_number"]
            if not isinstance(claimed, str) or not isinstance(seq, int) or isinstance(seq, bool):
                raise ValueError("wrong field types")
        except (ValueError, KeyError, TypeError):
            self._log("malformed", device=device)
            return None, "malformed"
        if claimed != device:
            self._log("identity_mismatch", device=device, claimed=claimed, seq=seq)
            return seq, "identity_mismatch"
        with self._lock:
            if self.replay_protection and not self._guard.accept(device, seq):
                self.events.append({"event": "replay", "device": device, "seq": seq})
                return seq, "replay"
            self.accepted.append((device, seq))
        return seq, "accepted"

    def _log(self, event: str, **details) -> None:
        with self._lock:
            self.events.append({"event": event, **details})


def _reason(exc: Exception) -> str:
    return getattr(exc, "reason", None) or f"{type(exc).__name__}: {exc}"


def main() -> int:
    """Run one server as its own process:  python -m orbit.server <config> <pki_dir>"""
    import signal
    import sys

    from orbit.configs import ALL_CONFIGS

    server = AcquisitionServer(ALL_CONFIGS[sys.argv[1]], Path(sys.argv[2]))
    server.start()
    print(f"LISTENING {server.port}", flush=True)
    stopped = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    signal.signal(signal.SIGINT, lambda *_: stopped.set())
    stopped.wait()
    server.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
