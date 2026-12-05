import ssl

from orbit.channel import handshake_in_memory
from orbit.configs import CIPHERSUITE, CONFIGS

ML_KEM_768_ENCAPSULATION_KEY_BYTES = 1184  # FIPS 203, Table 3
ML_KEM_768_CIPHERTEXT_BYTES = 1088


def test_handshake_is_tls13_with_aes256_gcm(cfg, tls_pair):
    pair = tls_pair(cfg)
    assert pair.client.version() == "TLSv1.3"
    assert pair.client.cipher()[0] == CIPHERSUITE == "TLS_AES_256_GCM_SHA384"


def test_handshake_uses_the_configured_key_exchange_group(cfg, tls_pair):
    pair = tls_pair(cfg)
    assert pair.client.group().lower() == cfg.tls_group.lower()
    assert pair.server.group().lower() == cfg.tls_group.lower()


def test_both_sides_authenticate_with_the_configured_signature_algorithm(cfg, tls_pair):
    pair = tls_pair(cfg)
    assert pair.client.server_sigalg() == cfg.sigalg   # server proved its identity to the device
    assert pair.server.client_sigalg() == cfg.sigalg   # device proved its identity to the server


def test_server_learns_the_device_identity_from_its_certificate(cfg, tls_pair):
    pair = tls_pair(cfg, identity="detector-02")
    subject = dict(item[0] for item in pair.server.getpeercert()["subject"])
    assert subject["commonName"] == "detector-02"


def test_each_side_sends_leaf_and_issuing_ca_only(cfg, tls_pair):
    pair = tls_pair(cfg)
    assert len(pair.client.get_unverified_chain()) == 2
    assert len(pair.server.get_unverified_chain()) == 2


def test_server_rejects_a_device_certificate_from_an_untrusted_ca(cfg, tls_pair):
    pair = tls_pair(cfg, identity="rogue-detector-01")
    assert isinstance(pair.server, ssl.SSLError)
    assert "CERTIFICATE_VERIFY_FAILED" in str(pair.server)


def test_device_rejects_a_server_certificate_from_an_untrusted_ca(cfg, tls_pair):
    pair = tls_pair(cfg, server_identity="rogue-server")
    assert isinstance(pair.client, ssl.SSLCertVerificationError)


def test_in_memory_handshake_completes_and_counts_bytes_each_way(cfg, pki_root):
    trace = handshake_in_memory(cfg, pki_root)
    assert trace.client_to_server_bytes > 0 and trace.server_to_client_bytes > 0
    assert trace.client_cpu_ms > 0 and trace.server_cpu_ms > 0


def test_server_sends_nothing_after_the_handshake(cfg, pki_root):
    # Session tickets are disabled: every connection is a full handshake.
    assert handshake_in_memory(cfg, pki_root).server_post_handshake_bytes == 0


def test_hybrid_key_share_adds_the_ml_kem_768_sizes_to_the_classical_handshake(pki_root):
    classical = handshake_in_memory(CONFIGS["classical"], pki_root)
    hybrid = handshake_in_memory(CONFIGS["hybrid"], pki_root)
    # Same certificates, so the only difference is the key share. ECDSA signatures vary by a few bytes.
    assert abs((hybrid.client_to_server_bytes - classical.client_to_server_bytes)
               - ML_KEM_768_ENCAPSULATION_KEY_BYTES) <= 16
    assert abs((hybrid.server_to_client_bytes - classical.server_to_client_bytes)
               - ML_KEM_768_CIPHERTEXT_BYTES) <= 16


def test_in_memory_handshake_hands_back_the_live_endpoints(cfg, pki_root):
    client, server = handshake_in_memory(cfg, pki_root).endpoints
    assert client.group().lower() == server.group().lower() == cfg.tls_group.lower()


def test_in_memory_handshake_can_reuse_contexts_across_sessions(cfg, pki_root):
    from orbit.channel import client_context, server_context
    contexts = (client_context(cfg, pki_root), server_context(cfg, pki_root))
    first = handshake_in_memory(cfg, pki_root, contexts=contexts)
    second = handshake_in_memory(cfg, pki_root, contexts=contexts)
    assert first.endpoints[0].context is second.endpoints[0].context is contexts[0]
    assert second.client_to_server_bytes > 0
