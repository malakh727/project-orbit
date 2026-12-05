"""The secure channel: TLS 1.3 contexts for the server and for a device.

Security-relevant settings, all in one place:

  * TLS 1.3 only, one cipher suite (AES-256-GCM), one key-exchange group per
    configuration. Nothing can be negotiated down to a weaker choice.
  * Mutual authentication: the server requires a device certificate, and the
    device checks the server certificate and its name.
  * Session tickets off: every connection performs a full handshake, so the
    measured handshake cost is never a cheaper resumption.
"""
import ssl
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter_ns

from orbit.configs import CIPHERSUITE, CryptoConfig
from orbit.pki import identity, trust_anchor

SERVER_NAME = "acquisition-server"


def _harden(ctx: ssl.SSLContext, cfg: CryptoConfig, pki_root: Path, who: str) -> ssl.SSLContext:
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.set_ciphersuites(CIPHERSUITE)
    ctx.set_groups(cfg.tls_group)
    ctx.load_verify_locations(str(trust_anchor(pki_root, cfg.cert_alg)))
    me = identity(pki_root, cfg.cert_alg, who)
    ctx.load_cert_chain(str(me.chain), str(me.key))
    return ctx


def server_context(cfg: CryptoConfig, pki_root: Path, identity: str = "server") -> ssl.SSLContext:
    ctx = _harden(ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER), cfg, pki_root, identity)
    ctx.verify_mode = ssl.CERT_REQUIRED   # no certificate from the device, no session
    ctx.num_tickets = 0
    return ctx


def client_context(cfg: CryptoConfig, pki_root: Path, identity: str = "detector-01") -> ssl.SSLContext:
    # PROTOCOL_TLS_CLIENT already sets CERT_REQUIRED and check_hostname=True.
    return _harden(ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT), cfg, pki_root, identity)


@dataclass
class HandshakeTrace:
    """One full handshake run in memory: exact bytes and compute time, no network."""
    client_to_server_bytes: int = 0
    server_to_client_bytes: int = 0
    server_post_handshake_bytes: int = 0
    client_cpu_ms: float = 0.0
    server_cpu_ms: float = 0.0
    flights: list[tuple[str, int]] = field(default_factory=list)  # (sender, bytes) in order
    endpoints: tuple | None = field(default=None, repr=False)     # the live (device, server) TLS objects


def handshake_in_memory(cfg: CryptoConfig, pki_root: Path, identity: str = "detector-01",
                        contexts: tuple[ssl.SSLContext, ssl.SSLContext] | None = None) -> HandshakeTrace:
    """Drive a client and a server against each other through memory buffers.

    This isolates what the cryptography itself costs: the bytes each side must
    transmit and the CPU time each side spends, with no socket or network in the way.
    Pass `contexts` (device, server) to reuse them across sessions, as a long-running
    endpoint would; by default fresh ones are built.
    """
    client_ctx, server_ctx = contexts or (client_context(cfg, pki_root, identity), server_context(cfg, pki_root))
    c_in, c_out, s_in, s_out = ssl.MemoryBIO(), ssl.MemoryBIO(), ssl.MemoryBIO(), ssl.MemoryBIO()
    client = client_ctx.wrap_bio(c_in, c_out, server_hostname=SERVER_NAME)
    server = server_ctx.wrap_bio(s_in, s_out, server_side=True)
    trace = HandshakeTrace(endpoints=(client, server))
    done = {"client": False, "server": False}
    spent_ns = {"client": 0, "server": 0}

    def step(name: str, endpoint: ssl.SSLObject) -> None:
        if done[name]:
            return
        start = perf_counter_ns()
        try:
            endpoint.do_handshake()
            done[name] = True
        except ssl.SSLWantReadError:
            pass   # waiting for the peer's next flight
        finally:
            spent_ns[name] += perf_counter_ns() - start

    for _ in range(10):
        step("client", client)
        if data := c_out.read():
            trace.client_to_server_bytes += len(data)
            trace.flights.append(("client", len(data)))
            s_in.write(data)
        server_was_done = done["server"]
        step("server", server)
        if data := s_out.read():
            if server_was_done or done["server"]:
                # The server's own handshake flight was sent earlier; this is extra (session tickets).
                trace.server_post_handshake_bytes += len(data)
            else:
                trace.server_to_client_bytes += len(data)
                trace.flights.append(("server", len(data)))
            c_in.write(data)
        if all(done.values()):
            break
    else:
        raise RuntimeError("handshake did not finish")
    trace.client_cpu_ms = spent_ns["client"] / 1e6
    trace.server_cpu_ms = spent_ns["server"] / 1e6
    return trace
