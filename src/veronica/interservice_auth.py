"""Zero-dependency interservice authentication contract, canonicalization, and HMAC verifier.

Provides framework-free, stdlib-only primitives shared across the control plane,
multi-process topology, HTTP/ASGI boundaries, and cryptographic adapters without
introducing circular dependencies between ``veronica.multi_process_topology`` and
``veronica.adapters.signature_boundary``.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from typing import Dict, List, Optional, Protocol, runtime_checkable


SECRET_ENV_VAR = 'VERONICA_INTERSERVICE_SECRET'
PREVIOUS_SECRET_ENV_VAR = 'VERONICA_INTERSERVICE_PREVIOUS_SECRET'
MAX_CLOCK_SKEW_SECONDS = 60
MAX_NONCE_CACHE = 4096
SIG_VERSION_HEADER = 'X-Veronica-Sig-Version'
SIGNED_HEADERS_HEADER = 'X-Veronica-Signed-Headers'
SENSITIVE_ROUTING_HEADERS = frozenset((
    'x-veronica-tenant-id',
    'x-veronica-principal-id',
    'x-veronica-role',
    'x-veronica-grant-id',
    'x-veronica-work-order-id',
    'authorization',
    'mcp-protocol-version',
))
_SINGLE_VALUE_SECURITY_PREFIXES = ('x-veronica-',)
_SINGLE_VALUE_SECURITY_EXACT = frozenset(('authorization', 'mcp-protocol-version', 'host', 'origin'))
_AUTH_ENVELOPE_SINGLE_HEADERS = frozenset((
    'x-veronica-sig-version',
    'x-veronica-signed-headers',
    'x-veronica-signature',
    'x-veronica-ed25519-signature',
    'x-veronica-key-id',
    'x-veronica-timestamp',
    'x-veronica-nonce',
    'x-veronica-tenant-id',
    'x-veronica-principal-id',
    'x-veronica-role',
))


class SignatureVerificationError(PermissionError):
    """Raised when request signature verification fails (maps to HTTP 401)."""


class NonceStoreCapacityError(RuntimeError):
    """Raised fail-closed when a nonce store reaches capacity with active unexpired entries."""


@runtime_checkable
class NonceStorePort(Protocol):
    """Pluggable anti-replay nonce store (in-memory, SQLite WAL, or distributed PostgreSQL)."""

    def check_and_record(self, nonce_key: str, timestamp: int, *, ttl_seconds: int) -> bool:
        """Atomically record ``nonce_key`` if unseen or expired. Returns False on replay."""
        ...

    def close(self) -> None:
        ...


def _iter_raw_header_pairs(headers) -> List[tuple]:
    if headers is None:
        return []
    raw_items_fn = getattr(headers, 'raw_items', None)
    if callable(raw_items_fn):
        return list(raw_items_fn())
    items_fn = getattr(headers, 'items', None)
    if callable(items_fn):
        return list(items_fn())
    return list(headers)


def normalize_unique_headers(
    headers,
    *,
    extra_single_names: tuple = (),
    err_cls=PermissionError,
) -> tuple:
    """Normalize HTTP headers case-insensitively while tracking duplicate counts."""
    strict_always = set(_AUTH_ENVELOPE_SINGLE_HEADERS)
    for n in extra_single_names:
        if isinstance(n, str) and n.strip():
            strict_always.add(n.strip().lower())
    out: Dict[str, str] = {}
    seen_counts: Dict[str, int] = {}
    for k, v in _iter_raw_header_pairs(headers):
        if not isinstance(k, str):
            continue
        lk = k.strip().lower()
        if not lk:
            continue
        val = str(v).strip()
        seen_counts[lk] = seen_counts.get(lk, 0) + 1
        if seen_counts[lk] > 1 and lk in strict_always:
            raise err_cls(f'auth-duplicate-header:{lk}')
        out[lk] = val
    return out, seen_counts


def extract_v2_signing_context(
    headers,
    *,
    extra_signed_headers: tuple = (),
    require_v2: bool = False,
    err_cls=PermissionError,
) -> tuple:
    """Resolve explicit signature version (``'1'`` vs ``'2'``) and verify anti-downgrade header binding."""
    clean, seen_counts = normalize_unique_headers(headers, extra_single_names=extra_signed_headers, err_cls=err_cls)
    sig_ver = clean.get('x-veronica-sig-version')
    raw_signed_hdrs = clean.get('x-veronica-signed-headers')
    if sig_ver is None:
        if raw_signed_hdrs is not None:
            raise err_cls('auth-invalid-sig-version')
        if require_v2:
            raise err_cls('auth-signature-v2-required')
        return '1', {}, clean
    if sig_ver == '1':
        if raw_signed_hdrs is not None:
            raise err_cls('auth-invalid-sig-version')
        if require_v2:
            raise err_cls('auth-signature-v2-required')
        return '1', {}, clean
    if sig_ver != '2':
        raise err_cls('auth-invalid-sig-version')

    for sens in SENSITIVE_ROUTING_HEADERS | _SINGLE_VALUE_SECURITY_EXACT:
        if seen_counts.get(sens, 0) > 1:
            raise err_cls(f'auth-duplicate-header:{sens}')

    if not raw_signed_hdrs:
        raise err_cls('auth-signed-headers-missing')
    declared: List[str] = []
    seen: set = set()
    for token in raw_signed_hdrs.split(','):
        name = token.strip().lower()
        if not name or any(ch.isspace() for ch in name):
            raise err_cls('auth-signed-headers-invalid')
        if name in seen:
            raise err_cls(f'auth-signed-headers-duplicate:{name}')
        if seen_counts.get(name, 0) > 1 or (name.startswith(_SINGLE_VALUE_SECURITY_PREFIXES) and seen_counts.get(name, 0) > 1):
            raise err_cls(f'auth-duplicate-header:{name}')
        seen.add(name)
        declared.append(name)

    for req_extra in extra_signed_headers:
        rn = req_extra.strip().lower()
        if rn not in seen:
            raise err_cls(f'auth-signed-header-missing:{rn}')
    for sens in SENSITIVE_ROUTING_HEADERS:
        if sens in clean and sens not in seen:
            raise err_cls(f'auth-sensitive-header-unsigned:{sens}')

    bound_map: Dict[str, str] = {
        'x-veronica-sig-version': '2',
        'x-veronica-signed-headers': ','.join(sorted(declared)),
    }
    for name in sorted(declared):
        if name not in clean:
            raise err_cls(f'auth-signed-header-missing:{name}')
        bound_map[name] = clean[name]
    return '2', bound_map, clean


def _validate_secret(secret: str) -> bytes:
    if not isinstance(secret, str) or len(secret) < 16:
        raise ValueError('interservice-secret-invalid')
    return secret.encode('utf-8')


def _canonical_sig_input(
    method: str,
    path: str,
    timestamp: str,
    nonce: str,
    body: bytes,
    *,
    extra_headers: Optional[dict] = None,
    sig_version: str = '1',
    v2_bound_headers: Optional[dict] = None,
) -> bytes:
    body_hash = hashlib.sha256(body).hexdigest()
    if sig_version == '2':
        lines = [
            'veronica-hmac-req-v2',
            method.upper(),
            path,
            timestamp,
            nonce,
            body_hash,
        ]
        if v2_bound_headers:
            for k in sorted(v2_bound_headers, key=lambda s: s.lower()):
                lines.append(f'{k.lower()}:{v2_bound_headers[k]}')
        return '\n'.join(lines).encode('utf-8')
    base = f'{method.upper()}\n{path}\n{timestamp}\n{nonce}\n{body_hash}'
    if extra_headers:
        suffix = ''.join(f'\n{k.lower()}:{extra_headers[k]}' for k in sorted(extra_headers, key=lambda s: s.lower()))
        base += suffix
    return base.encode('utf-8')


def sign_interservice_headers(
    secret: str,
    method: str,
    path: str,
    body: bytes,
    *,
    now: Optional[int] = None,
    extra_headers: Optional[dict] = None,
    sig_version: int = 1,
    signed_headers: Optional[tuple] = None,
) -> dict:
    key = _validate_secret(secret)
    ts = str(int(time.time()) if now is None else int(now))
    nonce = secrets.token_hex(16)
    if sig_version == 2:
        hdrs_map = {str(k).strip().lower(): str(v).strip() for k, v in (extra_headers or {}).items()}
        decl = sorted({str(k).strip().lower() for k in (signed_headers or hdrs_map.keys()) if str(k).strip()})
        for name in decl:
            if name not in hdrs_map:
                raise ValueError(f'sign-v2-missing-header:{name}')
        sh_val = ','.join(decl)
        v2_bound = dict({k: hdrs_map[k] for k in decl}, **{
            'x-veronica-sig-version': '2',
            'x-veronica-signed-headers': sh_val,
        })
        sig_in = _canonical_sig_input(
            method,
            path,
            ts,
            nonce,
            body,
            sig_version='2',
            v2_bound_headers=v2_bound,
        )
        mac = hmac.new(key, sig_in, hashlib.sha256).hexdigest()
        result = {
            'X-Veronica-Timestamp': ts,
            'X-Veronica-Nonce': nonce,
            'X-Veronica-Signature': 'sha256:' + mac,
            SIG_VERSION_HEADER: '2',
            SIGNED_HEADERS_HEADER: sh_val,
        }
        if extra_headers:
            for k, v in extra_headers.items():
                result[k] = str(v)
        return result
    if sig_version != 1:
        raise ValueError('auth-invalid-sig-version')
    mac = hmac.new(
        key,
        _canonical_sig_input(method, path, ts, nonce, body, extra_headers=extra_headers),
        hashlib.sha256,
    ).hexdigest()
    result = {
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce,
        'X-Veronica-Signature': 'sha256:' + mac,
    }
    if extra_headers:
        for k, v in extra_headers.items():
            result[k] = str(v)
    return result


class InterserviceAuthVerifier:
    """Fail-closed HMAC-SHA256 + timestamp-window + nonce replay verifier with dual-secret rotation."""

    def __init__(
        self,
        secret: str,
        *,
        previous_secret: Optional[str] = None,
        nonce_store: Optional[NonceStorePort] = None,
        evict_on_full: bool = False,
    ) -> None:
        primary = _validate_secret(secret)
        keys = [primary]
        if previous_secret is not None and previous_secret != '':
            try:
                prev = _validate_secret(previous_secret)
            except ValueError as err:
                raise ValueError('interservice-previous-secret-invalid') from err
            if prev != primary:
                keys.append(prev)
        self._keys = tuple(keys)
        self._nonce_store = nonce_store
        self._evict_on_full = bool(evict_on_full)
        self._lock = threading.Lock()
        self._seen_nonces: Dict[str, int] = {}

    def verify_startup(self) -> None:
        if self._nonce_store is not None and hasattr(self._nonce_store, 'verify_startup'):
            self._nonce_store.verify_startup()

    def close(self) -> None:
        if self._nonce_store is not None:
            self._nonce_store.close()

    def verify(
        self,
        method: str,
        path: str,
        headers,
        body: bytes,
        *,
        extra_signed_headers: tuple = (),
        require_v2: bool = False,
    ) -> None:
        sig_ver, v2_bound, clean_headers = extract_v2_signing_context(
            headers,
            extra_signed_headers=extra_signed_headers,
            require_v2=require_v2,
            err_cls=PermissionError,
        )
        ts_raw = clean_headers.get('x-veronica-timestamp')
        nonce = clean_headers.get('x-veronica-nonce')
        sig = clean_headers.get('x-veronica-signature')
        if not ts_raw or not nonce or not sig:
            raise PermissionError('auth-headers-missing')
        extra_map = None
        if sig_ver == '1' and extra_signed_headers:
            extra_map = {}
            for hdr_name in extra_signed_headers:
                hdr_val = clean_headers.get(hdr_name.lower())
                if not hdr_val:
                    raise PermissionError('auth-headers-missing')
                extra_map[hdr_name] = str(hdr_val)
        try:
            ts = int(ts_raw)
        except (TypeError, ValueError) as err:
            raise PermissionError('auth-timestamp-invalid') from err
        now = int(time.time())
        if abs(now - ts) > MAX_CLOCK_SKEW_SECONDS:
            raise PermissionError('auth-timestamp-expired')
        if not isinstance(nonce, str) or len(nonce) < 16 or len(nonce) > 128:
            raise PermissionError('auth-nonce-invalid')
        sig_input = _canonical_sig_input(
            method,
            path,
            ts_raw,
            nonce,
            body,
            extra_headers=extra_map,
            sig_version=sig_ver,
            v2_bound_headers=v2_bound if sig_ver == '2' else None,
        )
        sig_str = str(sig)
        matched = False
        for key in self._keys:
            expected = 'sha256:' + hmac.new(key, sig_input, hashlib.sha256).hexdigest()
            if hmac.compare_digest(expected, sig_str):
                matched = True
        if not matched:
            raise PermissionError('auth-signature-invalid')
        if self._nonce_store is not None:
            try:
                accepted = self._nonce_store.check_and_record(nonce, ts, ttl_seconds=MAX_CLOCK_SKEW_SECONDS * 2)
            except Exception as exc:
                raise PermissionError('auth-nonce-store-unavailable') from exc
            if not accepted:
                raise PermissionError('auth-nonce-replayed')
            return
        with self._lock:
            cutoff = now - (MAX_CLOCK_SKEW_SECONDS * 2)
            expired = [k for k, v in self._seen_nonces.items() if v < cutoff]
            for k in expired:
                del self._seen_nonces[k]
            if nonce in self._seen_nonces:
                raise PermissionError('auth-nonce-replayed')
            if len(self._seen_nonces) >= MAX_NONCE_CACHE:
                if self._evict_on_full:
                    del self._seen_nonces[next(iter(self._seen_nonces))]
                else:
                    raise PermissionError('auth-nonce-cache-full')
            self._seen_nonces[nonce] = ts


__all__ = [
    'InterserviceAuthVerifier',
    'MAX_CLOCK_SKEW_SECONDS',
    'MAX_NONCE_CACHE',
    'NonceStoreCapacityError',
    'NonceStorePort',
    'PREVIOUS_SECRET_ENV_VAR',
    'SECRET_ENV_VAR',
    'SENSITIVE_ROUTING_HEADERS',
    'SIGNED_HEADERS_HEADER',
    'SIG_VERSION_HEADER',
    'SignatureVerificationError',
    '_AUTH_ENVELOPE_SINGLE_HEADERS',
    '_SINGLE_VALUE_SECURITY_EXACT',
    '_SINGLE_VALUE_SECURITY_PREFIXES',
    '_canonical_sig_input',
    '_iter_raw_header_pairs',
    '_validate_secret',
    'extract_v2_signing_context',
    'normalize_unique_headers',
    'sign_interservice_headers',
]
