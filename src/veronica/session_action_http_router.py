"""Framework-free HTTP route dispatcher for CAP-03 session documents & Action/HITL protocol.

Shared by both stdlib HTTP (`tenant_runtime.py`) and ASGI 3.0 (`adapters/http_boundary.py`),
strictly enforcing Sig v2 header binding (`If-Match`, `X-Veronica-Idempotency-Key`),
duplicate-key strict JSON parsing, RBAC, SoD isolation, and BP03R2 erasure barriers.

Routes under `/v1/tenants/{tenant_id}/agent/sessions/{session_id}/`:
  - GET  documents
  - GET  documents/{doc_id}
  - PUT  documents/{doc_id}
  - GET  actions
  - POST actions
  - GET  actions/{action_id}/approval-view
  - POST actions/{action_id}/approve
  - POST actions/{action_id}/reject
  - POST actions/{action_id}/cancel
  - POST actions/{action_id}/consume
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple
import urllib.parse

from veronica.adapters.control_plane_boundary import (
    TenantArchivedError,
    TenantSuspendedError,
)
from veronica.session_actions import (
    MAX_DOCUMENT_PAYLOAD_BYTES,
    SessionActionConflictError,
    SessionActionErasedError,
    SessionActionForbiddenError,
    SessionActionNotFoundError,
    SessionActionPreconditionFailedError,
    SessionActionValidationError,
    parse_strict_json_object,
    resolve_idempotency_key,
    validate_action_id,
    validate_doc_id,
)

MAX_SESSION_ACTION_BODY_BYTES = MAX_DOCUMENT_PAYLOAD_BYTES + 64 * 1024


@dataclass(frozen=True)
class SessionActionHttpResult:
    status_code: int
    headers: Tuple[Tuple[str, str], ...]
    body: bytes


def is_session_action_route(parts: Sequence[str]) -> bool:
    """Return True for `/v1/tenants/{tenant_id}/agent/sessions/{session_id}/(documents|actions)...`."""
    return (
        len(parts) >= 7
        and parts[0] == 'v1'
        and parts[1] == 'tenants'
        and parts[3] == 'agent'
        and parts[4] == 'sessions'
        and parts[6] in ('documents', 'actions')
    )


def session_action_max_body_bytes(method: str, path: str, default_max: int) -> int:
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if is_session_action_route(parts) and method.upper() in ('PUT', 'POST'):
        return max(default_max, MAX_SESSION_ACTION_BODY_BYTES)
    return default_max


def session_action_extra_signed_headers(path: str, headers: Mapping[str, str]) -> Tuple[str, ...]:
    """Bind `If-Match` and `X-Veronica-Idempotency-Key` under Sig v2 whenever present."""
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if not is_session_action_route(parts):
        return ()
    lower = {k.lower() for k in headers.keys()}
    out = []
    for canonical in ('If-Match', 'X-Veronica-Idempotency-Key'):
        if canonical.lower() in lower:
            out.append(canonical)
    return tuple(out)


def _json_resp(
    status_code: int,
    payload: Mapping[str, Any],
    *,
    extra_headers: Tuple[Tuple[str, str], ...] = (),
) -> SessionActionHttpResult:
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    hdrs = (
        ('content-type', 'application/json; charset=utf-8'),
        ('content-length', str(len(raw))),
        ('cache-control', 'private, no-store'),
        ('x-content-type-options', 'nosniff'),
        ('cross-origin-resource-policy', 'same-origin'),
    ) + extra_headers
    return SessionActionHttpResult(status_code=status_code, headers=hdrs, body=raw)


def _error_resp(exc: Exception) -> SessionActionHttpResult:
    if isinstance(exc, TenantSuspendedError):
        return _json_resp(423, {'error': str(exc)})
    if isinstance(exc, TenantArchivedError):
        return _json_resp(410, {'error': str(exc)})
    if isinstance(exc, SessionActionErasedError):
        return _json_resp(410, {'error': exc.code, **exc.detail})
    if isinstance(exc, SessionActionPreconditionFailedError):
        return _json_resp(412, {'error': exc.code, **exc.detail})
    if isinstance(exc, SessionActionConflictError):
        return _json_resp(409, {'error': exc.code, **exc.detail})
    if isinstance(exc, SessionActionForbiddenError):
        return _json_resp(403, {'error': exc.code, **exc.detail})
    if isinstance(exc, SessionActionNotFoundError):
        return _json_resp(404, {'error': exc.code, **exc.detail})
    if isinstance(exc, SessionActionValidationError):
        if exc.code == 'request-body-too-large':
            return _json_resp(413, {'error': exc.code})
        return _json_resp(400, {'error': exc.code, **exc.detail})
    if isinstance(exc, PermissionError):
        return _json_resp(403, {'error': str(exc)})
    if isinstance(exc, (FileNotFoundError, KeyError)):
        return _json_resp(404, {'error': str(exc).strip("'")})
    if isinstance(exc, ValueError):
        return _json_resp(400, {'error': str(exc)})
    return _json_resp(500, {'error': f'internal-error:{type(exc).__name__}'})


def _get_header_ci(headers: Mapping[str, str], name: str) -> Optional[str]:
    target = name.lower()
    for k, v in headers.items():
        if k.lower() == target:
            return v
    return None


def dispatch_session_action_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    headers: Mapping[str, str],
    raw_body: bytes,
    caller_tenant: str,
    caller_principal: str,
) -> Optional[SessionActionHttpResult]:
    path_only = path.split('?', 1)[0]
    trimmed = path_only[:-1] if len(path_only) > 1 and path_only.endswith('/') else path_only
    if '//' in trimmed:
        return _json_resp(400, {'error': 'session-action-invalid-path'})
    raw_parts = trimmed.lstrip('/').split('/')
    if any(seg == '' for seg in raw_parts):
        return _json_resp(400, {'error': 'session-action-invalid-path'})
    parts = [urllib.parse.unquote(seg) for seg in raw_parts]
    if not is_session_action_route(parts):
        return None
    if any('/' in seg or '\x00' in seg or seg in ('.', '..') for seg in parts):
        return _json_resp(400, {'error': 'session-action-invalid-path'})

    tenant_id = parts[2]
    session_id = parts[5]
    resource = parts[6]
    verb = method.upper().strip()

    try:
        payload: Dict[str, Any] = {}
        if verb in ('PUT', 'POST') and raw_body:
            payload = parse_strict_json_object(raw_body, max_bytes=MAX_SESSION_ACTION_BODY_BYTES)

        if resource == 'documents':
            if len(parts) == 7:
                if verb == 'GET':
                    res = runtime.list_session_documents(caller_tenant, caller_principal, tenant_id, session_id)
                    return _json_resp(200, res)
                return _json_resp(405, {'error': 'method-not-allowed'})
            if len(parts) == 8:
                doc_id = validate_doc_id(parts[7])
                if verb == 'GET':
                    res = runtime.get_session_document(caller_tenant, caller_principal, tenant_id, session_id, doc_id)
                    etag = str(res.get('etag') or '')
                    extra = (('etag', etag),) if etag else ()
                    return _json_resp(200, res, extra_headers=extra)
                if verb == 'PUT':
                    idem_key = resolve_idempotency_key(
                        payload.get('idempotency_key'),
                        _get_header_ci(headers, 'X-Veronica-Idempotency-Key'),
                    )
                    if_match = _get_header_ci(headers, 'If-Match')
                    res = runtime.put_session_document(
                        caller_tenant,
                        caller_principal,
                        tenant_id,
                        session_id,
                        doc_id,
                        payload,
                        idempotency_key=idem_key,
                        if_match=if_match,
                    )
                    etag = str(res.get('etag') or '')
                    extra = (('etag', etag),) if etag else ()
                    return _json_resp(200, res, extra_headers=extra)
                return _json_resp(405, {'error': 'method-not-allowed'})
            return _json_resp(404, {'error': 'session-document-route-not-found'})

        # resource == 'actions'
        if len(parts) == 7:
            if verb == 'GET':
                res = runtime.list_session_actions(caller_tenant, caller_principal, tenant_id, session_id)
                return _json_resp(200, res)
            if verb == 'POST':
                idem_key = resolve_idempotency_key(
                    payload.get('idempotency_key'),
                    _get_header_ci(headers, 'X-Veronica-Idempotency-Key'),
                )
                res, replayed = runtime.create_session_action(
                    caller_tenant,
                    caller_principal,
                    tenant_id,
                    session_id,
                    payload,
                    idempotency_key=idem_key,
                )
                return _json_resp(200 if replayed else 201, res)
            return _json_resp(405, {'error': 'method-not-allowed'})

        if len(parts) == 9:
            action_id = validate_action_id(parts[7])
            op = parts[8]
            if op == 'approval-view':
                if verb == 'GET':
                    res = runtime.get_session_action_approval_view(
                        caller_tenant, caller_principal, tenant_id, session_id, action_id
                    )
                    return _json_resp(200, res)
                return _json_resp(405, {'error': 'method-not-allowed'})
            if verb != 'POST':
                return _json_resp(405, {'error': 'method-not-allowed'})
            if op == 'approve':
                res = runtime.approve_session_action(
                    caller_tenant, caller_principal, tenant_id, session_id, action_id, payload
                )
                return _json_resp(200, res)
            if op == 'reject':
                res = runtime.reject_session_action(
                    caller_tenant, caller_principal, tenant_id, session_id, action_id, payload
                )
                return _json_resp(200, res)
            if op == 'cancel':
                res = runtime.cancel_session_action(
                    caller_tenant, caller_principal, tenant_id, session_id, action_id, payload
                )
                return _json_resp(200, res)
            if op == 'consume':
                res = runtime.consume_session_action(
                    caller_tenant, caller_principal, tenant_id, session_id, action_id, payload
                )
                return _json_resp(200, res)
        return _json_resp(404, {'error': 'session-action-route-not-found'})
    except Exception as exc:
        return _error_resp(exc)
