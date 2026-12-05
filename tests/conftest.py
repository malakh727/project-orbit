import socket
import ssl
import threading

import pytest

from orbit.channel import SERVER_NAME, client_context, server_context
from orbit.configs import CONFIGS
from orbit.pki import build_pki


@pytest.fixture(scope="session")
def pki_root(tmp_path_factory):
    """One throwaway PKI for the whole test run (key generation is the slow part)."""
    root = tmp_path_factory.mktemp("pki")
    build_pki(root)
    return root


@pytest.fixture(params=list(CONFIGS.values()), ids=list(CONFIGS))
def cfg(request):
    """Every test that takes `cfg` runs once per cryptographic configuration."""
    return request.param


class TlsPair:
    """A device and a server joined by a local socket; each side handshakes in its own thread.
    `client` / `server` hold the TLS socket, or the exception that side's handshake raised."""

    def __init__(self, cfg, pki_root, identity="detector-01", server_identity="server"):
        a, b = socket.socketpair()
        self._raw = (a, b)
        sctx = server_context(cfg, pki_root, identity=server_identity)
        cctx = client_context(cfg, pki_root, identity=identity)
        self.client = self.server = None

        def serve():
            try:
                self.server = sctx.wrap_socket(b, server_side=True)
            except (ssl.SSLError, OSError) as exc:
                self.server = exc
                b.close()

        t = threading.Thread(target=serve)
        t.start()
        try:
            self.client = cctx.wrap_socket(a, server_hostname=SERVER_NAME)
        except (ssl.SSLError, OSError) as exc:
            self.client = exc
            a.close()
        t.join()

    def close(self):
        for s in (self.client, self.server, *self._raw):
            try:
                s.close()
            except Exception:
                pass


@pytest.fixture
def tls_pair(pki_root):
    pairs = []

    def make(cfg, **kwargs):
        pairs.append(TlsPair(cfg, pki_root, **kwargs))
        return pairs[-1]

    yield make
    for p in pairs:
        p.close()
