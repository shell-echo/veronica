"""Explicit synthetic records. No SDK import or real signing credentials.

The public point is the P-256 generator, used only with test scalar 1.
The producer below signs a literal npm message independently of adapter output.
"""
import base64
from dataclasses import replace
import hashlib
import json

MESSAGE = (
    b"openpgp@6.3.2:"
    b"sha512-wcZTzHz41LV8Y48zH/JlD1JT8YdNmpWOuMAjQ/podvvCwsjBEU37K3znJh4UQcj3hksE5z9TzvhbUbwzsGvlLQ=="
)
INTEGRITY = MESSAGE.decode().split(":", 1)[1]
KEY_ID = "SHA256:synthetic-fixture-only"
KEY_DER = bytes.fromhex(
    "3059301306072a8648ce3d020106082a8648ce3d03010703420004"
    "6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296"
    "4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5"
)
STRUCTURAL_SIGNATURE = b"not-a-real-DER-signature"


def encode(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True).encode()


def records(signatures=None):
    if signatures is None:
        signatures = [STRUCTURAL_SIGNATURE, STRUCTURAL_SIGNATURE]
    metadata = {
        "name": "openpgp", "version": "6.3.2", "_id": "openpgp@6.3.2",
        "dist": {
            "integrity": INTEGRITY,
            "tarball": "https://registry.npmjs.org/openpgp/-/openpgp-6.3.2.tgz",
            "signatures": [{"keyid": KEY_ID, "sig": base64.b64encode(s).decode()}
                           for s in signatures],
        },
    }
    keys = {"keys": [{
        "keyId": KEY_ID, "keyUsage": "npm:signatures",
        "publicKey": {
            "rawBytes": base64.b64encode(KEY_DER).decode(),
            "keyDetails": "PKIX_ECDSA_P256_SHA_256",
            "validFor": {"start": "2025-01-13T00:00:00.000Z"},
        },
    }]}
    return metadata, keys


def profile(base, metadata_raw, keys_raw):
    # Trusted fixture transport pin, independent of semantic expectations.
    return replace(base, keyid=KEY_ID, key_sha256=hashlib.sha256(KEY_DER).hexdigest(),
                   metadata_size=len(metadata_raw), metadata_sha256=hashlib.sha256(metadata_raw).hexdigest(),
                   keys_size=len(keys_raw), keys_sha256=hashlib.sha256(keys_raw).hexdigest())


def crypto_signatures():
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes, serialization
    private = ec.derive_private_key(1, ec.SECP256R1())
    assert private.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) == KEY_DER
    return [private.sign(MESSAGE, ec.ECDSA(hashes.SHA256())) for _ in range(2)]
