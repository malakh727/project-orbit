"""The paper's encryption and decryption example: one record before, on the wire and after."""
from orbit.instrument import Instrument, encode

GCM_TAG_BYTES = 16
TLS_RECORD_HEADER_BYTES = 5


def _record() -> bytes:
    return encode(Instrument("detector-01", seed=1).next())


def test_record_decrypts_to_the_bytes_the_device_sent(cfg, pki_root):
    from orbit.example import record_example

    record = _record()
    example = record_example(cfg, pki_root, record)

    assert example.plaintext == record
    assert example.decrypted == record


def test_record_is_not_readable_on_the_wire(cfg, pki_root):
    from orbit.example import record_example

    record = _record()
    example = record_example(cfg, pki_root, record)

    assert record not in example.wire
    assert b"detector-01" not in example.wire
    assert b"sequence_number" not in example.wire


def test_wire_form_is_one_tls_application_data_record_with_a_gcm_tag(cfg, pki_root):
    from orbit.example import record_example

    record = _record()
    wire = record_example(cfg, pki_root, record).wire

    assert wire[:3] == b"\x17\x03\x03"                                   # application data, legacy version field
    assert int.from_bytes(wire[3:5], "big") == len(wire) - TLS_RECORD_HEADER_BYTES
    # header + record + one content-type byte + authentication tag
    assert len(wire) == TLS_RECORD_HEADER_BYTES + len(record) + 1 + GCM_TAG_BYTES


def test_report_lists_every_configuration(pki_root, tmp_path):
    from orbit.configs import CONFIGS
    from orbit.example import write_report

    out = tmp_path / "record_example.md"
    write_report(pki_root, out)

    text = out.read_text()
    for cfg in CONFIGS.values():
        assert f"## {cfg.label}" in text
    assert text.count("identical to the record") == len(CONFIGS)
