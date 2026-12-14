"""Ed25519 asymmetric request signature adapter implementing `SignatureVerifierPort` (CT670).

Strictly confines `cryptography` behind a lazy import inside `src/veronica/adapters/`
so bare zero-dependency Python 3.9+/3.13 environments continue to import cleanly while
Option A2 deployments (`tools/runtime/.venv`) get real multi-key-id Ed25519 signing,
timestamp-skew enforcement, and nonce replay protection.

Honesty boundary: adapter cryptographic verification does NOT alter formal Gate status.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import secrets
import threading
import time
from typing import Dict, Mapping, Optional, Sequence

from veronica.adapters.signature_boundary import SignatureVerificationError


_ED25519_DOMAIN_PREFIX = 'veronica-ed25519-req-v1'
_NONCE_MIN_LEN = 16
_NONCE_MAX_LEN = 128


def _load_ed25519_primitives():
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey,
            Ed25519PublicKey,
        )
    except ImportError as exc:
        raise RuntimeError('ed25519-cryptography-dependency-missing') from exc
    return Ed25519PrivateKey, Ed25519PublicKey, InvalidSignature


def canonical_ed25519_signing_input(
    key_id: str,
    method: str,
    path: str,
    timestamp: str,
    nonce: str,
    body: bytes,
    *,
    extra_headers: Optional[Mapping[str, str]] = None,
) -> bytes:
    """Deterministic canonical message bound by Ed25519 request signatures."""
    body_sha = hashlib.sha256(body).hexdigest()
    lines = [
        _ED25519_DOMAIN_PREFIX,
        key_id,
        method.upper(),
        path,
        timestamp,
        nonce,
        body_sha,
    ]
    if extra_headers:
        for k in sorted(extra_headers.keys(), key=lambda x: x.lower()):
            lines.append(f'{k.lower()}:{extra_headers[k]}')
    return '\n'.join(lines).encode('utf-8')


def sign_ed25519_request(
    key_id: str,
    private_key_bytes: bytes,
    method: str,
    path: str,
    body: bytes,
    *,
    now: Optional[int] = None,
    extra_headers: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Sign an HTTP request with a 32-byte raw Ed25519 private key."""
    if not isinstance(key_id, str) or not key_id.strip():
        raise ValueError('ed25519-invalid-key-id')
    if not isinstance(private_key_bytes, (bytes, bytearray)) or len(private_key_bytes) != 32:
        raise ValueError('ed25519-invalid-private-key-length')
    Ed25519PrivateKey, _, _ = _load_ed25519_primitives()
    sk = Ed25519PrivateKey.from_private_bytes(bytes(private_key_bytes))
    ts = str(int(time.time()) if now is None else int(now))
    nonce = secrets.token_hex(16)
    msg = canonical_ed25519_signing_input(
        key_id,
        method,
        path,
        ts,
        nonce,
        body,
        extra_headers=extra_headers,
    )
    sig_hex = sk.sign(msg).hex()
    return {
        'X-Veronica-Key-Id': key_id,
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce,
        'X-Veronica-Ed25519-Signature': sig_hex,
    }


def load_ed25519_public_keys_file(path: Path) -> Dict[str, bytes]:
    """Fail-closed loader for a JSON Ed25519 public keyring: `{"keys": {"k1": "<64-hex>"}}`."""
    p = Path(path)
    if p.is_symlink():
        raise ValueError('ed25519-pubkeys-symlink-rejected')
    if not p.is_file():
        raise ValueError('ed25519-pubkeys-file-missing')
    try:
        doc = json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise ValueError('ed25519-pubkeys-invalid-json') from exc
    if type(doc) is not dict or set(doc.keys()) != {'keys'}:
        raise ValueError('ed25519-pubkeys-shape')
    raw_keys = doc['keys']
    if type(raw_keys) is not dict or len(raw_keys) == 0:
        raise ValueError('ed25519-public-keys-empty')
    out: Dict[str, bytes] = {}
    for kid, hex_val in raw_keys.items():
        if not isinstance(kid, str) or not kid.strip():
            raise ValueError('ed25519-invalid-key-id')
        if not isinstance(hex_val, str):
            raise ValueError(f'ed25519-pubkeys-invalid-hex:{kid}')
        try:
            raw = bytes.fromhex(hex_val)
        except ValueError as exc:
            raise ValueError(f'ed25519-pubkeys-invalid-hex:{kid}') from exc
        if len(raw) != 32:
            raise ValueError(f'ed25519-invalid-public-key-length:{kid}')
        out[kid] = raw
    return out


class Ed25519SignatureAdapter:
    """Multi-key-id Ed25519 verifier implementing `SignatureVerifierPort`."""

    def __init__(
        self,
        public_keys: Mapping[str, bytes],
        *,
        max_skew_seconds: int = 300,
    ) -> None:
        if not isinstance(public_keys, Mapping) or len(public_keys) == 0:
            raise ValueError('ed25519-public-keys-empty')
        if type(max_skew_seconds) is not int or max_skew_seconds <= 0:
            raise ValueError('ed25519-invalid-max-skew')
        validated = {}
        for kid, raw in public_keys.items():
            if not isinstance(kid, str) or not kid.strip():
                raise ValueError('ed25519-invalid-key-id')
            if not isinstance(raw, (bytes, bytearray)) or len(raw) != 32:
                raise ValueError(f'ed25519-invalid-public-key-length:{kid}')
            validated[kid] = bytes(raw)
        self._public_keys = validated
        self._max_skew = max_skew_seconds
        self._lock = threading.Lock()
        self._seen_nonces: Dict[str, int] = {}

    def verify_request(
        self,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes,
        *,
        extra_signed_headers: Sequence[str] = (),
    ) -> None:
        lower_headers = {k.lower(): v for k, v in headers.items()}
        key_id = lower_headers.get('x-veronica-key-id')
        ts_raw = lower_headers.get('x-veronica-timestamp')
        nonce = lower_headers.get('x-veronica-nonce')
        sig_hex = lower_headers.get('x-veronica-ed25519-signature')
        if not key_id or not ts_raw or not nonce or not sig_hex:
            raise SignatureVerificationError('ed25519-headers-missing')
        if key_id not in self._public_keys:
            raise SignatureVerificationError('ed25519-unknown-key-id')
        if len(nonce) < _NONCE_MIN_LEN or len(nonce) > _NONCE_MAX_LEN:
            raise SignatureVerificationError('ed25519-invalid-nonce')
        try:
            ts = int(ts_raw)
        except (TypeError, ValueError) as exc:
            raise SignatureVerificationError('ed25519-invalid-timestamp') from exc

        now_sec = int(time.time())
        if abs(now_sec - ts) > self._max_skew:
            raise SignatureVerificationError('ed25519-timestamp-skew-exceeded')

        try:
            sig_bytes = bytes.fromhex(sig_hex)
        except ValueError as exc:
            raise SignatureVerificationError('ed25519-invalid-signature-hex') from exc
        if len(sig_bytes) != 64:
            raise SignatureVerificationError('ed25519-invalid-signature-length')

        bound_extra: Dict[str, str] = {}
        for h_name in extra_signed_headers:
            val = lower_headers.get(h_name.lower())
            if not val:
                raise SignatureVerificationError('ed25519-bound-header-missing')
            bound_extra[h_name] = val

        _, Ed25519PublicKey, InvalidSignature = _load_ed25519_primitives()
        pk = Ed25519PublicKey.from_public_bytes(self._public_keys[key_id])
        msg = canonical_ed25519_signing_input(
            key_id,
            method.upper(),
            path,
            ts_raw,
            nonce,
            body,
            extra_headers=bound_extra if bound_extra else None,
        )
        try:
            pk.verify(sig_bytes, msg)
        except InvalidSignature as exc:
            raise SignatureVerificationError('ed25519-signature-invalid') from exc

        nonce_key = f'{key_id}:{nonce}'
        with self._lock:
            cutoff = now_sec - self._max_skew
            stale = [k for k, seen_ts in self._seen_nonces.items() if seen_ts < cutoff]
            for k in stale:
                del self._seen_nonces[k]
            if nonce_key in self._seen_nonces:
                raise SignatureVerificationError('ed25519-nonce-replay')
            self._seen_nonces[nonce_key] = ts
