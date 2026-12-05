from orbit import primitives

# Sizes fixed by the standards: FIPS 203 Table 3, FIPS 204 Table 2, RFC 7748.
EXPECTED_SIZES = {
    ("ML-KEM-768", "public key"): 1184,
    ("ML-KEM-768", "ciphertext"): 1088,
    ("ML-KEM-768", "shared secret"): 32,
    ("ML-DSA-65", "public key"): 1952,
    ("ML-DSA-65", "signature"): 3309,
    ("X25519", "public key"): 32,
    ("X25519", "shared secret"): 32,
    ("ECDSA P-256", "public key"): 65,
}


def test_measured_object_sizes_match_the_standards():
    measured = {(r["algorithm"], r["object"]): r["bytes"] for r in primitives.object_sizes()}
    assert {k: measured[k] for k in EXPECTED_SIZES} == EXPECTED_SIZES
    assert 68 <= measured[("ECDSA P-256", "signature")] <= 72   # DER encoding, length varies


def test_every_operation_of_every_algorithm_is_timed():
    rows = primitives.measure_primitives(reps=3)
    assert {(r["algorithm"], r["operation"]) for r in rows} == {
        ("X25519", "keygen"), ("X25519", "key agreement"),
        ("ML-KEM-768", "keygen"), ("ML-KEM-768", "encapsulate"), ("ML-KEM-768", "decapsulate"),
        ("ECDSA P-256", "keygen"), ("ECDSA P-256", "sign"), ("ECDSA P-256", "verify"),
        ("ML-DSA-65", "keygen"), ("ML-DSA-65", "sign"), ("ML-DSA-65", "verify"),
    }
    assert len(rows) == 11 * 3 and all(r["ms"] > 0 for r in rows)


def test_certificate_sizes_are_reported_per_signature_algorithm(pki_root):
    sizes = {(r["algorithm"], r["object"]): r["bytes"] for r in primitives.certificate_sizes(pki_root)}
    # An ML-DSA-65 certificate carries a 1952-byte key and a 3309-byte signature.
    assert sizes[("ML-DSA-65", "device certificate")] > 1952 + 3309
    assert sizes[("ECDSA P-256", "device certificate")] < 1000
    assert ("ML-DSA-65", "certificate chain sent") in sizes


def test_record_protection_is_timed_for_encryption_and_decryption_at_each_size():
    rows = primitives.measure_record_protection(reps=3, sizes=(256, 4096))
    assert {(r["operation"], r["payload_bytes"]) for r in rows} == {
        ("encrypt", 256), ("decrypt", 256), ("encrypt", 4096), ("decrypt", 4096)}
    assert len(rows) == 4 * 3 and all(r["algorithm"] == "AES-256-GCM" and r["ms"] > 0 for r in rows)
