"""Attacker in the middle of the link.

A TCP relay that sits between the gateway and the server, as an attacker who
controls a switch or router on the path would. It cannot read the traffic (it
has no keys), but it sees every TLS record and can change or re-send them.

Only used by the attack scenarios, never by the performance experiments.
"""
import socket
import threading

TLS_RECORD_HEADER_BYTES = 5       # content type (1) | legacy version (2) | length (2)
TLS_APPLICATION_DATA = 23         # in TLS 1.3 every encrypted record carries this outer type


def _read_exactly(sock: socket.socket, n: int) -> bytes:
    data = b""
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            break
        data += chunk
    return data


class AttackerProxy:
    def __init__(self, target_host: str, target_port: int, host: str = "127.0.0.1", port: int = 0) -> None:
        self._target = (target_host, target_port)
        self._host = host
        self.port = port
        self.actions: list[str] = []       # what the attacker actually did
        self._pending: str | None = None   # one-shot action for the next device record
        self._lock = threading.Lock()
        self._sockets: list[socket.socket] = []
        self._listener: socket.socket | None = None

    # ---- attacker controls -----------------------------------------------
    def tamper_with_next_record(self) -> None:
        """Flip one bit in the next encrypted record the device sends."""
        with self._lock:
            self._pending = "tamper"

    def replay_next_record(self) -> None:
        """Deliver the next encrypted record the device sends, then deliver a copy of it again."""
        with self._lock:
            self._pending = "replay"

    # ---- plumbing --------------------------------------------------------
    def start(self) -> None:
        self._listener = socket.create_server((self._host, self.port))
        self.port = self._listener.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.close()
        for s in self._sockets:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()

    def __enter__(self) -> "AttackerProxy":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    def _accept_loop(self) -> None:
        while True:
            try:
                device, _ = self._listener.accept()
            except OSError:
                return
            server = socket.create_connection(self._target)
            for s in (device, server):
                s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self._sockets += [device, server]
            threading.Thread(target=self._device_to_server, args=(device, server), daemon=True).start()
            threading.Thread(target=self._relay, args=(server, device), daemon=True).start()

    def _relay(self, src: socket.socket, dst: socket.socket) -> None:
        try:
            while data := src.recv(65536):
                dst.sendall(data)
        except OSError:
            pass
        finally:
            _half_close(dst)

    def _device_to_server(self, device: socket.socket, server: socket.socket) -> None:
        """Relay record by record so an action hits exactly one whole TLS record."""
        try:
            while True:
                header = _read_exactly(device, TLS_RECORD_HEADER_BYTES)
                if len(header) < TLS_RECORD_HEADER_BYTES:
                    break
                body = _read_exactly(device, int.from_bytes(header[3:5], "big"))
                record = header + body
                action = None
                if header[0] == TLS_APPLICATION_DATA:
                    with self._lock:
                        action, self._pending = self._pending, None
                if action == "tamper":
                    middle = TLS_RECORD_HEADER_BYTES + len(body) // 2
                    record = record[:middle] + bytes([record[middle] ^ 0x01]) + record[middle + 1:]
                    self.actions.append(f"flipped one bit in a {len(record)}-byte record")
                server.sendall(record)
                if action == "replay":
                    server.sendall(record)
                    self.actions.append(f"re-sent a captured {len(record)}-byte record")
        except OSError:
            pass
        finally:
            _half_close(server)


def _half_close(sock: socket.socket) -> None:
    try:
        sock.shutdown(socket.SHUT_WR)
    except OSError:
        pass
