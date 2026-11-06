"""Mature public binding. Importing this file does not import the SDK."""
import base64
import textwrap


def initialize():
    from .adapter import require_execution_admission
    require_execution_admission()
    from securesystemslib.signer import SSlibKey, Signature
    return SSlibKey, Signature


def verify_one(key_der, signature_der, message, keyid):
    SSlibKey, Signature = initialize()
    encoded = base64.b64encode(key_der).decode("ascii")
    pem = "-----BEGIN PUBLIC KEY-----\n" + "\n".join(textwrap.wrap(encoded, 64))
    pem += "\n-----END PUBLIC KEY-----\n"
    key = SSlibKey.from_dict(keyid, {
        "keytype": "ecdsa", "scheme": "ecdsa-sha2-nistp256",
        "keyval": {"public": pem},
    })
    return key.verify_signature(Signature(keyid, signature_der.hex()), message)
