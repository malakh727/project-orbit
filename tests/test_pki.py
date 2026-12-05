import subprocess

import pytest

from orbit.pki import CERT_ALGS, identity, trust_anchor


def openssl(*args):
    return subprocess.run(("openssl", *args), capture_output=True, text=True)


def split_chain(path):
    return [b for b in path.read_text().split("-----END CERTIFICATE-----") if "BEGIN CERTIFICATE" in b]


@pytest.mark.parametrize("alg", CERT_ALGS)
@pytest.mark.parametrize("name", ["server", "detector-01", "detector-02"])
def test_issued_certificate_verifies_against_the_root(pki_root, alg, name):
    result = openssl("verify", "-CAfile", str(trust_anchor(pki_root, alg)),
                     "-untrusted", str(identity(pki_root, alg, name).chain), str(identity(pki_root, alg, name).chain))
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("alg", CERT_ALGS)
@pytest.mark.parametrize("name", ["rogue-server", "rogue-detector-01"])
def test_rogue_certificate_does_not_verify_against_the_real_root(pki_root, alg, name):
    result = openssl("verify", "-CAfile", str(trust_anchor(pki_root, alg)),
                     "-untrusted", str(identity(pki_root, alg, name).chain), str(identity(pki_root, alg, name).chain))
    assert result.returncode != 0


@pytest.mark.parametrize("alg", CERT_ALGS)
def test_chain_file_holds_leaf_and_issuing_ca_but_not_the_root(pki_root, alg):
    chain = split_chain(identity(pki_root, alg, "detector-01").chain)
    root = split_chain(trust_anchor(pki_root, alg))[0]
    assert len(chain) == 2
    assert root not in chain


@pytest.mark.parametrize("alg,expected", [("ecdsa-p256", "ecdsa-with-SHA256"), ("ml-dsa-65", "ML-DSA-65")])
def test_certificates_are_signed_with_the_requested_algorithm(pki_root, alg, expected):
    text = openssl("x509", "-in", str(identity(pki_root, alg, "detector-01").chain), "-noout", "-text").stdout
    assert f"Signature Algorithm: {expected}" in text


@pytest.mark.parametrize("alg", CERT_ALGS)
def test_device_certificate_names_the_device(pki_root, alg):
    subject = openssl("x509", "-in", str(identity(pki_root, alg, "detector-02").chain), "-noout", "-subject").stdout
    assert "CN=detector-02" in subject.replace(" ", "")
