"""Framework-free HTTP router for CAP-14 Governed Artifact ZIP Bundles & Public Media Handoff.

Shared by both stdlib HTTP (`tenant_runtime.py`) and ASGI 3.0 (`adapters/http_boundary.py`),
enforcing Sig v2 signature binding (`force_v2=True`, `require_verifier=True` on public handoff),
default-closed outbound governance, single-range serving, and zero-leak public metadata.

Tenant routes:
  - POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip
  - GET  /v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs
  - POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs
  - POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs/{handoff_id}/revoke
  - POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs/{handoff_id}/confirm

Public unauthenticated handoff routes (`auth_tier = 'public_handoff'`):
  - GET  /v1/public/handoff/{token}
  - POST /v1/public/handoff/{token}/prepare
  - GET  /v1/public/handoff/media/{cap}/{filename}
  - HEAD /v1/public/handoff/media/{cap}/{filename}
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import json
import threading
import time
from typing import Any, Deque, Dict, Mapping, Optional, Sequence, Tuple
import urllib.parse

from veronica.adapters.control_plane_boundary import (
    TenantArchivedError,
    TenantSuspendedError,
)
from veronica.artifact_bundle import ArtifactBundleError, build_governed_artifact_bundle
from veronica.media_handoff import (
    MediaHandoffError,
    parse_single_byte_range,
    validate_handoff_id,
    validate_handoff_token,
    validate_media_cap,
    validate_media_filename,
)
from veronica.session_actions import (
    SessionActionConflictError,
    SessionActionErasedError,
    SessionActionForbiddenError,
    SessionActionNotFoundError,
    SessionActionValidationError,
    parse_strict_json_object,
)

MAX_HANDOFF_BODY_BYTES = 128 * 1024
_PUBLIC_MEDIA_SEM = threading.Semaphore(8)


class _BoundedPublicRateGuard:
    """Fast-path in-process sliding window limiter for public handoff metadata/HEAD endpoints."""

    def __init__(self, *, max_per_key: int = 120, max_global: int = 1200, window_seconds: float = 60.0) -> None:
        self._max_per_key = max_per_key
        self._max_global = max_global
        self._window = window_seconds
        self._lock = threading.Lock()
        self._global: Deque[float] = deque()
        self._buckets: Dict[str, Deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window
        with self._lock:
            while self._global and self._global[0] <= cutoff:
                self._global.popleft()
            if len(self._global) >= self._max_global:
                return False
            q = self._buckets.get(key)
            if q is None:
                if len(self._buckets) >= 2048:
                    # Evict oldest inserted bucket
                    oldest = next(iter(self._buckets))
                    self._buckets.pop(oldest, None)
                q = deque()
                self._buckets[key] = q
            else:
                while q and q[0] <= cutoff:
                    q.popleft()
            if len(q) >= self._max_per_key:
                return False
            q.append(now)
            self._global.append(now)
            return True


_PUBLIC_RATE_GUARD = _BoundedPublicRateGuard()


@dataclass(frozen=True)
class HandoffHttpResult:
    status_code: int
    headers: Tuple[Tuple[str, str], ...]
    body: bytes = b''


def is_artifact_bundle_route(parts: Sequence[str]) -> bool:
    return (
        len(parts) == 8
        and parts[0] == 'v1'
        and parts[1] == 'tenants'
        and parts[3] == 'agent'
        and parts[4] == 'sessions'
        and parts[6] == 'artifacts'
        and parts[7] == 'bundle.zip'
    )


def is_tenant_handoff_route(parts: Sequence[str]) -> bool:
    return (
        len(parts) >= 7
        and parts[0] == 'v1'
        and parts[1] == 'tenants'
        and parts[3] == 'agent'
        and parts[4] == 'sessions'
        and parts[6] == 'handoffs'
    )


def is_public_handoff_route(parts: Sequence[str]) -> bool:
    return (
        len(parts) >= 4
        and parts[0] == 'v1'
        and parts[1] == 'public'
        and parts[2] == 'handoff'
        and bool(parts[3])
    )


def handoff_max_body_bytes(method: str, path: str, default_max: int) -> int:
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if (is_artifact_bundle_route(parts) or is_tenant_handoff_route(parts) or is_public_handoff_route(parts)) and method.upper() == 'POST':
        return max(default_max, MAX_HANDOFF_BODY_BYTES)
    return default_max


def handoff_extra_signed_headers(path: str, headers: Mapping[str, str]) -> Tuple[str, ...]:
    """Bind `X-Veronica-Handoff-Access` (mandatory) and `Range` on public handoff routes."""
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if not is_public_handoff_route(parts):
        return ()
    lower = {k.lower() for k in headers.keys()}
    required = ['X-Veronica-Handoff-Access']
    for candidate in ('Range',):
        if candidate.lower() in lower:
            required.append(candidate)
    return tuple(required)


def _get_header_ci(headers: Mapping[str, str], name: str) -> Optional[str]:
    target = name.lower()
    for k, v in headers.items():
        if k.lower() == target:
            return v
    return None


def _json_result(
    status_code: int,
    payload: Mapping[str, Any],
    *,
    is_public: bool = False,
    extra_headers: Tuple[Tuple[str, str], ...] = (),
) -> HandoffHttpResult:
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    hdrs: list[Tuple[str, str]] = [
        ('content-type', 'application/json; charset=utf-8'),
        ('content-length', str(len(raw))),
        ('cache-control', 'private, no-store'),
        ('x-content-type-options', 'nosniff'),
        ('cross-origin-resource-policy', 'same-origin'),
    ]
    if is_public:
        hdrs.append(('x-robots-tag', 'noindex, nofollow'))
        hdrs.append(('referrer-policy', 'no-referrer'))
    hdrs.extend(extra_headers)
    return HandoffHttpResult(status_code=status_code, headers=tuple(hdrs), body=raw)


def _error_result(exc: Exception, *, is_public: bool = False, head_only: bool = False) -> HandoffHttpResult:
    if isinstance(exc, ArtifactBundleError):
        status, doc = exc.status_code, {'error': exc.code}
    elif isinstance(exc, MediaHandoffError):
        status, doc = exc.status_code, {'error': exc.code, **exc.detail}
    elif isinstance(exc, TenantSuspendedError):
        status, doc = 423, {'error': str(exc)}
    elif isinstance(exc, TenantArchivedError):
        status, doc = 410, {'error': str(exc)}
    elif isinstance(exc, SessionActionErasedError):
        status, doc = 410, {'error': exc.code}
    elif isinstance(exc, SessionActionConflictError):
        status, doc = 409, {'error': exc.code, **exc.detail}
    elif isinstance(exc, SessionActionForbiddenError):
        status, doc = 403, {'error': exc.code}
    elif isinstance(exc, SessionActionNotFoundError):
        status, doc = 404, {'error': exc.code}
    elif isinstance(exc, SessionActionValidationError):
        status = 413 if exc.code == 'request-body-too-large' else 400
        doc = {'error': exc.code}
    elif isinstance(exc, PermissionError):
        status, doc = 403, {'error': str(exc)}
    elif isinstance(exc, (FileNotFoundError, KeyError)):
        status, doc = 404, {'error': str(exc).strip("'")}
    elif isinstance(exc, ValueError):
        status, doc = 400, {'error': str(exc)}
    else:
        status, doc = 500, {'error': f'internal-error:{type(exc).__name__}'}
    if head_only:
        hdrs = (
            ('content-length', '0'),
            ('cache-control', 'private, no-store'),
            ('x-content-type-options', 'nosniff'),
            ('x-robots-tag', 'noindex, nofollow'),
            ('referrer-policy', 'no-referrer'),
        )
        return HandoffHttpResult(status_code=status, headers=hdrs, body=b'')
    return _json_result(status, doc, is_public=is_public)


def _split_strict_parts(path: str) -> Optional[list[str]]:
    path_only = path.split('?', 1)[0]
    trimmed = path_only[:-1] if len(path_only) > 1 and path_only.endswith('/') else path_only
    if '//' in trimmed:
        return None
    raw_parts = trimmed.lstrip('/').split('/')
    if any(seg == '' for seg in raw_parts):
        return None
    parts = [urllib.parse.unquote(seg) for seg in raw_parts]
    if any('/' in seg or '\\' in seg or '\x00' in seg or seg in ('.', '..') for seg in parts):
        return None
    return parts


def dispatch_artifact_bundle_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    raw_body: bytes,
    caller_tenant: str,
    caller_principal: str,
) -> Optional[HandoffHttpResult]:
    parts = _split_strict_parts(path)
    if parts is None:
        return _json_result(400, {'error': 'artifact-bundle-invalid-path'})
    if not is_artifact_bundle_route(parts):
        return None
    verb = method.upper().strip()
    if verb != 'POST':
        return _json_result(405, {'error': 'method-not-allowed'})
    try:
        payload = parse_strict_json_object(raw_body, max_bytes=MAX_HANDOFF_BODY_BYTES) if raw_body else {}
        built = build_governed_artifact_bundle(
            runtime,
            caller_tenant=caller_tenant,
            caller_principal=caller_principal,
            target_tenant=parts[2],
            session_id=parts[5],
            payload=payload,
        )
        quoted = urllib.parse.quote(built.filename, safe='')
        headers = (
            ('content-type', 'application/zip'),
            ('content-length', str(len(built.zip_bytes))),
            ('content-disposition', f"attachment; filename=\"{built.filename}\"; filename*=UTF-8''{quoted}"),
            ('etag', f'"{built.sha256}"'),
            ('cache-control', 'private, no-store'),
            ('x-content-type-options', 'nosniff'),
            ('cross-origin-resource-policy', 'same-origin'),
        )
        return HandoffHttpResult(status_code=200, headers=headers, body=built.zip_bytes)
    except Exception as exc:
        return _error_result(exc)


def dispatch_tenant_handoff_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    raw_body: bytes,
    caller_tenant: str,
    caller_principal: str,
) -> Optional[HandoffHttpResult]:
    parts = _split_strict_parts(path)
    if parts is None:
        return _json_result(400, {'error': 'handoff-invalid-path'})
    if not is_tenant_handoff_route(parts):
        return None
    tenant_id = parts[2]
    session_id = parts[5]
    verb = method.upper().strip()
    try:
        payload = parse_strict_json_object(raw_body, max_bytes=MAX_HANDOFF_BODY_BYTES) if (verb == 'POST' and raw_body) else {}
        if len(parts) == 7:
            if verb == 'GET':
                return _json_result(200, runtime.list_session_media_handoffs(caller_tenant, caller_principal, tenant_id, session_id))
            if verb == 'POST':
                return _json_result(201, runtime.create_session_media_handoff(caller_tenant, caller_principal, tenant_id, session_id, payload))
            return _json_result(405, {'error': 'method-not-allowed'})
        if len(parts) == 9:
            hid = validate_handoff_id(parts[7])
            op = parts[8]
            if verb != 'POST':
                return _json_result(405, {'error': 'method-not-allowed'})
            if op == 'revoke':
                return _json_result(
                    200,
                    runtime.revoke_session_media_handoff(caller_tenant, caller_principal, tenant_id, session_id, hid, payload),
                )
            if op == 'confirm':
                return _json_result(
                    200,
                    runtime.confirm_session_media_handoff(caller_tenant, caller_principal, tenant_id, session_id, hid),
                )
        return _json_result(404, {'error': 'handoff-route-not-found'})
    except Exception as exc:
        return _error_result(exc)


def dispatch_public_handoff_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    headers: Mapping[str, str],
    raw_body: bytes,
    verified_sig_v2: Any = None,
) -> Optional[HandoffHttpResult]:
    """Dispatch `/v1/public/handoff/...` after Sig v2 verification (`force_v2=True, require_verifier=True`)."""
    parts = _split_strict_parts(path)
    if parts is None:
        return _json_result(400, {'error': 'handoff-invalid-path'}, is_public=True)
    if not is_public_handoff_route(parts):
        return None
    verb = method.upper().strip()
    head_only = verb == 'HEAD'

    if verified_sig_v2 is None or _get_header_ci(headers, 'X-Veronica-Handoff-Access') != 'public':
        return _error_result(MediaHandoffError(401, 'public-handoff-auth-required'), is_public=True, head_only=head_only)

    try:
        # GET /v1/public/handoff/{token}
        if len(parts) == 4 and parts[3] != 'media':
            if verb != 'GET':
                return _json_result(405, {'error': 'method-not-allowed'}, is_public=True)
            token = validate_handoff_token(parts[3])
            if not _PUBLIC_RATE_GUARD.allow(f'meta:{token[:16]}'):
                raise MediaHandoffError(429, 'handoff-rate-limited')
            return _json_result(200, runtime.get_public_media_handoff(token), is_public=True)

        # POST /v1/public/handoff/{token}/prepare
        if len(parts) == 5 and parts[3] != 'media' and parts[4] == 'prepare':
            if verb != 'POST':
                return _json_result(405, {'error': 'method-not-allowed'}, is_public=True)
            token = validate_handoff_token(parts[3])
            if not _PUBLIC_RATE_GUARD.allow(f'prep:{token[:16]}'):
                raise MediaHandoffError(429, 'handoff-rate-limited')
            return _json_result(200, runtime.prepare_public_media_handoff(token), is_public=True)

        # GET|HEAD /v1/public/handoff/media/{cap}/{filename}
        if len(parts) == 6 and parts[3] == 'media':
            if verb not in ('GET', 'HEAD'):
                return _json_result(405, {'error': 'method-not-allowed'}, is_public=True)
            cap = validate_media_cap(parts[4])
            filename = validate_media_filename(parts[5])
            if not _PUBLIC_RATE_GUARD.allow(f'media:{verb}:{cap[:16]}'):
                raise MediaHandoffError(429, 'handoff-rate-limited')
            acquired = _PUBLIC_MEDIA_SEM.acquire(timeout=10.0)
            if not acquired:
                raise MediaHandoffError(429, 'handoff-media-busy')
            try:
                range_hdr = _get_header_ci(headers, 'Range')
                media_type, raw_bytes, sha256_hex, total_size = runtime.fetch_public_handoff_media(
                    cap_token=cap,
                    filename=filename,
                    is_head=head_only,
                    range_header=range_hdr,
                )
                etag = f'"{sha256_hex}"'
                if head_only:
                    kind, r_start, r_end = ('full', 0, max(0, total_size - 1))
                else:
                    kind, r_start, r_end = parse_single_byte_range(range_hdr, total_size)
                if kind == 'unsatisfiable':
                    return HandoffHttpResult(
                        status_code=416,
                        headers=(
                            ('content-range', f'bytes */{total_size}'),
                            ('content-length', '0'),
                            ('cache-control', 'private, no-store'),
                            ('x-content-type-options', 'nosniff'),
                            ('cross-origin-resource-policy', 'cross-origin'),
                            ('x-robots-tag', 'noindex, nofollow'),
                            ('referrer-policy', 'no-referrer'),
                        ),
                        body=b'',
                    )
                slice_bytes = b'' if head_only else raw_bytes[r_start : r_end + 1]
                out_len = total_size if head_only else len(slice_bytes)
                out_hdrs: list[Tuple[str, str]] = [
                    ('content-type', media_type),
                    ('content-length', str(out_len)),
                    ('accept-ranges', 'bytes'),
                    ('etag', etag),
                    ('content-disposition', f'inline; filename="{filename}"'),
                    ('cache-control', 'private, no-store'),
                    ('x-content-type-options', 'nosniff'),
                    ('cross-origin-resource-policy', 'cross-origin'),
                    ('x-robots-tag', 'noindex, nofollow'),
                    ('referrer-policy', 'no-referrer'),
                ]
                status = 200
                if kind == 'partial':
                    status = 206
                    out_hdrs.append(('content-range', f'bytes {r_start}-{r_end}/{total_size}'))
                return HandoffHttpResult(status_code=status, headers=tuple(out_hdrs), body=slice_bytes)
            finally:
                _PUBLIC_MEDIA_SEM.release()

        return _json_result(404, {'error': 'handoff-route-not-found'}, is_public=True)
    except Exception as exc:
        return _error_result(exc, is_public=True, head_only=head_only)
