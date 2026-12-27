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
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from typing import Dict, Mapping, Optional, Sequence
from urllib import error as urlerror, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.adapters.signature_boundary import NonceStorePort, SignatureVerificationError
from veronica.multi_process_topology import SIG_VERSION_HEADER, SIGNED_HEADERS_HEADER, extract_v2_signing_context


ED25519_ROTATION_REPORT_FORMAT = 'veronica-ap00-ed25519-rotation-v1'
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


def derive_ed25519_public_bytes(private_key_bytes: bytes) -> bytes:
    """Derive raw 32-byte Ed25519 public key from raw 32-byte private key."""
    if not isinstance(private_key_bytes, (bytes, bytearray)) or len(private_key_bytes) != 32:
        raise ValueError('ed25519-invalid-private-key-length')
    Ed25519PrivateKey, _, _ = _load_ed25519_primitives()
    from cryptography.hazmat.primitives import serialization

    sk = Ed25519PrivateKey.from_private_bytes(bytes(private_key_bytes))
    return sk.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def sign_ed25519_message(private_key_bytes: bytes, message: bytes) -> bytes:
    """Sign an arbitrary canonical byte message with a raw 32-byte Ed25519 private key."""
    if not isinstance(private_key_bytes, (bytes, bytearray)) or len(private_key_bytes) != 32:
        raise ValueError('ed25519-invalid-private-key-length')
    if not isinstance(message, (bytes, bytearray)):
        raise ValueError('ed25519-invalid-message-type')
    Ed25519PrivateKey, _, _ = _load_ed25519_primitives()
    sk = Ed25519PrivateKey.from_private_bytes(bytes(private_key_bytes))
    return bytes(sk.sign(bytes(message)))


def verify_ed25519_message(public_key_bytes: bytes, message: bytes, signature_bytes: bytes) -> None:
    """Verify a raw 64-byte Ed25519 signature over `message` with a raw 32-byte public key."""
    if not isinstance(public_key_bytes, (bytes, bytearray)) or len(public_key_bytes) != 32:
        raise ValueError('ed25519-invalid-public-key-length')
    if not isinstance(message, (bytes, bytearray)):
        raise ValueError('ed25519-invalid-message-type')
    if not isinstance(signature_bytes, (bytes, bytearray)) or len(signature_bytes) != 64:
        raise ValueError('ed25519-invalid-signature-length')
    _, Ed25519PublicKey, InvalidSignature = _load_ed25519_primitives()
    pk = Ed25519PublicKey.from_public_bytes(bytes(public_key_bytes))
    try:
        pk.verify(bytes(signature_bytes), bytes(message))
    except InvalidSignature as exc:
        raise SignatureVerificationError('ed25519-signature-invalid') from exc


def canonical_ed25519_signing_input(
    key_id: str,
    method: str,
    path: str,
    timestamp: str,
    nonce: str,
    body: bytes,
    *,
    extra_headers: Optional[Mapping[str, str]] = None,
    sig_version: str = '1',
    v2_bound_headers: Optional[Mapping[str, str]] = None,
) -> bytes:
    """Deterministic canonical message bound by Ed25519 request signatures."""
    body_sha = hashlib.sha256(body).hexdigest()
    if sig_version == '2':
        lines = [
            'veronica-ed25519-req-v2',
            key_id,
            method.upper(),
            path,
            timestamp,
            nonce,
            body_sha,
        ]
        if v2_bound_headers:
            for k in sorted(v2_bound_headers.keys(), key=lambda x: x.lower()):
                lines.append(f'{k.lower()}:{v2_bound_headers[k]}')
        return '\n'.join(lines).encode('utf-8')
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
    sig_version: int = 1,
    signed_headers: Sequence[str] = (),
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
        msg = canonical_ed25519_signing_input(
            key_id,
            method,
            path,
            ts,
            nonce,
            body,
            sig_version='2',
            v2_bound_headers=v2_bound,
        )
        sig_hex = sk.sign(msg).hex()
        out = {
            'X-Veronica-Key-Id': key_id,
            'X-Veronica-Timestamp': ts,
            'X-Veronica-Nonce': nonce,
            'X-Veronica-Ed25519-Signature': sig_hex,
            SIG_VERSION_HEADER: '2',
            SIGNED_HEADERS_HEADER: sh_val,
        }
        if extra_headers:
            for k, v in extra_headers.items():
                out[k] = str(v)
        return out
    if sig_version != 1:
        raise ValueError('auth-invalid-sig-version')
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
        if not isinstance(hex_val, str) or hex_val != hex_val.strip() or hex_val != hex_val.lower() or any(c.isspace() for c in hex_val):
            raise ValueError(f'ed25519-pubkeys-invalid-hex:{kid}')
        try:
            raw = bytes.fromhex(hex_val)
        except ValueError as exc:
            raise ValueError(f'ed25519-pubkeys-invalid-hex:{kid}') from exc
        if len(raw) != 32:
            raise ValueError(f'ed25519-invalid-public-key-length:{kid}')
        if raw == b'\x00' * 32:
            raise ValueError(f'ed25519-placeholder-public-key-rejected:{kid}')
        out[kid] = raw
    return out


class Ed25519SignatureAdapter:
    """Multi-key-id Ed25519 verifier implementing `SignatureVerifierPort`."""

    sig_scheme: str = 'ed25519'

    def __init__(
        self,
        public_keys: Mapping[str, bytes],
        *,
        max_skew_seconds: int = 300,
        max_nonce_cache: int = 100_000,
        nonce_store: Optional[NonceStorePort] = None,
    ) -> None:
        if not isinstance(public_keys, Mapping) or len(public_keys) == 0:
            raise ValueError('ed25519-public-keys-empty')
        if type(max_skew_seconds) is not int or max_skew_seconds <= 0:
            raise ValueError('ed25519-invalid-max-skew')
        if type(max_nonce_cache) is not int or max_nonce_cache <= 0:
            raise ValueError('ed25519-invalid-max-nonce-cache')
        if nonce_store is not None and not isinstance(nonce_store, NonceStorePort):
            raise ValueError('ed25519-invalid-nonce-store')
        validated = {}
        for kid, raw in public_keys.items():
            if not isinstance(kid, str) or not kid.strip():
                raise ValueError('ed25519-invalid-key-id')
            if not isinstance(raw, (bytes, bytearray)) or len(raw) != 32:
                raise ValueError(f'ed25519-invalid-public-key-length:{kid}')
            raw_bytes = bytes(raw)
            if raw_bytes == b'\x00' * 32:
                raise ValueError(f'ed25519-placeholder-public-key-rejected:{kid}')
            validated[kid] = raw_bytes
        self._public_keys = validated
        self._max_skew = max_skew_seconds
        self._max_nonce_cache = max_nonce_cache
        self._nonce_store = nonce_store
        self._lock = threading.Lock()
        self._seen_nonces: Dict[str, int] = {}

    def verify_startup(self) -> None:
        if self._nonce_store is not None and hasattr(self._nonce_store, 'verify_startup'):
            self._nonce_store.verify_startup()

    def close(self) -> None:
        if self._nonce_store is not None:
            self._nonce_store.close()

    def verify_request(
        self,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes,
        *,
        extra_signed_headers: Sequence[str] = (),
        require_v2: bool = False,
    ) -> None:
        sig_ver, v2_bound, lower_headers = extract_v2_signing_context(
            headers,
            extra_signed_headers=tuple(extra_signed_headers),
            require_v2=require_v2,
            err_cls=SignatureVerificationError,
        )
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
        if sig_ver == '1':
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
            sig_version=sig_ver,
            v2_bound_headers=v2_bound if sig_ver == '2' else None,
        )
        try:
            pk.verify(sig_bytes, msg)
        except InvalidSignature as exc:
            raise SignatureVerificationError('ed25519-signature-invalid') from exc

        nonce_key = f'{key_id}:{nonce}'
        if self._nonce_store is not None:
            try:
                accepted = self._nonce_store.check_and_record(nonce_key, ts, ttl_seconds=self._max_skew)
            except Exception as exc:
                raise SignatureVerificationError('ed25519-nonce-store-unavailable') from exc
            if not accepted:
                raise SignatureVerificationError('ed25519-nonce-replay')
            return
        with self._lock:
            cutoff = now_sec - self._max_skew
            stale = [k for k, seen_ts in self._seen_nonces.items() if seen_ts < cutoff]
            for k in stale:
                del self._seen_nonces[k]
            if nonce_key in self._seen_nonces:
                raise SignatureVerificationError('ed25519-nonce-replay')
            if len(self._seen_nonces) >= self._max_nonce_cache:
                del self._seen_nonces[next(iter(self._seen_nonces))]
            self._seen_nonces[nonce_key] = ts


def _ed25519_canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _ed25519_http_json(method: str, url: str, body: bytes, headers: Mapping[str, str], timeout: float = 15.0) -> tuple:
    req = urlrequest.Request(url, data=(body if method != 'GET' else None), headers=dict(headers), method=method)
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as err:
        try:
            raw = err.read().decode('utf-8', errors='replace')
            code = err.code
        finally:
            err.close()
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw}
        return code, parsed


def _write_keyring_atomic(path: Path, keys: Mapping[str, str]) -> None:
    tmp = path.parent / f'.{path.name}.tmp.{os.getpid()}.{secrets.token_hex(4)}'
    tmp.write_text(json.dumps({'keys': dict(keys)}, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def verify_ed25519_key_rotation(
    data_dir: Path,
    *,
    python_executable: Optional[str] = None,
    startup_timeout_seconds: float = 45.0,
) -> dict:
    """Verify 3-phase zero-downtime Ed25519 keyring rotation over live `uvicorn` (`serve-asgi`) (CT702)."""
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        import importlib.util

        if importlib.util.find_spec('uvicorn') is None:
            raise ImportError('uvicorn')
    except ImportError as exc:
        raise RuntimeError('ed25519-rotation-deps-missing') from exc

    from veronica.tenant_runtime import verify_audit_snapshot

    root = Path(data_dir).resolve()
    if root.exists() and any(root.iterdir()):
        raise ValueError('ed25519-rotation-data-dir-not-empty')
    root.mkdir(parents=True, exist_ok=True)
    store_dir = root / 'store'
    store_dir.mkdir(parents=True, exist_ok=True)
    pubkeys_file = root / 'ed25519_pubkeys.json'

    sk1 = Ed25519PrivateKey.generate()
    sk2 = Ed25519PrivateKey.generate()
    sk1_bytes = sk1.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    sk2_bytes = sk2.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    pk1_hex = sk1.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    pk2_hex = sk2.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()

    repo_root = Path(__file__).resolve().parents[3]
    py_exe = python_executable or sys.executable
    env = dict(os.environ)
    env['PYTHONPATH'] = f"{repo_root / 'src'}:{repo_root / 'spec' / 'contract' / 'source_inputs'}"
    env['PYTHONDONTWRITEBYTECODE'] = '1'

    tenant_id = 'tenant-ed-rot'
    principal_id = 'principal-ed-rot'
    wo_id = 'wo-ed-rot-1'
    run_path = f'/v1/tenants/{tenant_id}/workorders/{wo_id}/run'
    audit_path = f'/v1/tenants/{tenant_id}/workorders/{wo_id}/audit'
    extra = {'X-Veronica-Tenant-Id': tenant_id, 'X-Veronica-Principal-Id': principal_id}

    def _signed_call(base_url: str, key_id: str, sk_b: bytes, method: str, path: str, body: bytes = b'') -> tuple:
        hdrs = dict(extra)
        if body:
            hdrs['Content-Type'] = 'application/json'
        hdrs.update(sign_ed25519_request(key_id, sk_b, method, path, body, extra_headers=extra))
        return _ed25519_http_json(method, base_url + path, body, hdrs), hdrs

    def _close_pipes(proc: subprocess.Popen) -> None:
        if proc.stdout is not None:
            proc.stdout.close()
        if proc.stderr is not None:
            proc.stderr.close()

    def _run_phase(keys_map: Mapping[str, str]):
        _write_keyring_atomic(pubkeys_file, keys_map)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(('127.0.0.1', 0))
            port = int(sock.getsockname()[1])
        base_url = f'http://127.0.0.1:{port}'
        proc = subprocess.Popen(
            [
                py_exe, '-B', '-m', 'veronica.cli', 'serve-asgi',
                '--data-dir', str(store_dir),
                '--host', '127.0.0.1',
                '--port', str(port),
                '--ed25519-pubkeys-file', str(pubkeys_file),
            ],
            cwd=str(repo_root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        deadline = time.monotonic() + startup_timeout_seconds
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                err_out = proc.stderr.read() if proc.stderr else ''
                _close_pipes(proc)
                raise RuntimeError(f'ed25519-rotation-server-exited:{proc.returncode}:{err_out.strip()}')
            try:
                st, _ = _ed25519_http_json('GET', base_url + '/health', b'', {}, timeout=1.5)
                if st == 200:
                    return proc, base_url
            except Exception:
                pass
            time.sleep(0.05)
        proc.kill()
        proc.wait(timeout=5)
        _close_pipes(proc)
        raise RuntimeError('ed25519-rotation-server-startup-timeout')

    def _stop_phase(proc: subprocess.Popen) -> int:
        try:
            if proc.poll() is None:
                proc.send_signal(signal.SIGTERM)
                try:
                    rc = proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    rc = proc.wait(timeout=5)
            else:
                rc = proc.returncode
        finally:
            _close_pipes(proc)
        return int(rc)

    sigterm_codes = []

    # Phase 1: k1 only -> k1 creates work order & captures audit digest; k2 rejected 401
    proc1, url1 = _run_phase({'k1': pk1_hex})
    try:
        (st_run, _), _ = _signed_call(url1, 'k1', sk1_bytes, 'POST', run_path, b'{}')
        if st_run != 200:
            raise RuntimeError(f'ed25519-rotation-p1-run-failed:{st_run}')
        (st_aud1, aud1), _ = _signed_call(url1, 'k1', sk1_bytes, 'GET', audit_path)
        if st_aud1 != 200 or verify_audit_snapshot(aud1).get('verified') is not True:
            raise RuntimeError(f'ed25519-rotation-p1-audit-failed:{st_aud1}')
        digest_p1 = aud1['audit_snapshot_digest']
        (st_k2_p1, _), _ = _signed_call(url1, 'k2', sk2_bytes, 'GET', audit_path)
        if st_k2_p1 != 401:
            raise RuntimeError(f'ed25519-rotation-p1-k2-not-401:{st_k2_p1}')
    finally:
        sigterm_codes.append(_stop_phase(proc1))

    # Phase 2: k1 + k2 dual overlap -> both k1 and k2 succeed 200 with identical digest; replay blocked 401
    proc2, url2 = _run_phase({'k1': pk1_hex, 'k2': pk2_hex})
    try:
        (st_k1_p2, aud_k1_p2), _ = _signed_call(url2, 'k1', sk1_bytes, 'GET', audit_path)
        if st_k1_p2 != 200 or aud_k1_p2.get('audit_snapshot_digest') != digest_p1:
            raise RuntimeError(f'ed25519-rotation-p2-k1-failed:{st_k1_p2}')
        (st_k2_p2, aud_k2_p2), k2_hdrs = _signed_call(url2, 'k2', sk2_bytes, 'GET', audit_path)
        if st_k2_p2 != 200 or aud_k2_p2.get('audit_snapshot_digest') != digest_p1:
            raise RuntimeError(f'ed25519-rotation-p2-k2-failed:{st_k2_p2}')
        st_replay, _ = _ed25519_http_json('GET', url2 + audit_path, b'', k2_hdrs)
        if st_replay != 401:
            raise RuntimeError(f'ed25519-rotation-p2-replay-not-401:{st_replay}')
    finally:
        sigterm_codes.append(_stop_phase(proc2))

    # Phase 3: k2 only cutover -> k2 succeeds 200 with verified digest; old k1 revoked 401
    proc3, url3 = _run_phase({'k2': pk2_hex})
    try:
        (st_k2_p3, aud_k2_p3), _ = _signed_call(url3, 'k2', sk2_bytes, 'GET', audit_path)
        if (
            st_k2_p3 != 200
            or verify_audit_snapshot(aud_k2_p3).get('verified') is not True
            or aud_k2_p3.get('audit_snapshot_digest') != digest_p1
        ):
            raise RuntimeError(f'ed25519-rotation-p3-k2-failed:{st_k2_p3}')
        (st_k1_p3, _), _ = _signed_call(url3, 'k1', sk1_bytes, 'GET', audit_path)
        if st_k1_p3 != 401:
            raise RuntimeError(f'ed25519-rotation-p3-k1-not-revoked-401:{st_k1_p3}')
    finally:
        sigterm_codes.append(_stop_phase(proc3))

    if sigterm_codes != [0, 0, 0]:
        raise RuntimeError(f'ed25519-rotation-sigterm-nonzero:{sigterm_codes}')

    body = {
        'format': ED25519_ROTATION_REPORT_FORMAT,
        'verified': True,
        'phases_verified': {
            'phase1_k1_baseline_and_k2_rejected_401': True,
            'phase2_dual_key_overlap_and_nonce_replay_401': True,
            'phase3_cutover_to_k2_and_k1_revoked_401': True,
        },
        'audit_snapshot_digest': digest_p1,
        'sigterm_exit_codes': sigterm_codes,
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
            'original_parents_open': 8600,
            'r36_49_formal_status': 'not_executed',
        },
    }
    return {
        **body,
        'ed25519_rotation_digest': _ed25519_canonical_digest(body),
    }
