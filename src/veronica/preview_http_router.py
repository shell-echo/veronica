"""Framework-free HTTP router for Preview, Online Edit, Policy & Storage Connection APIs.

Shared by both Python native `ThreadingHTTPServer` (`tenant_runtime.py`) and
pure-stdlib ASGI 3.0 (`adapters/http_boundary.py`) so routing, Sig v2 header binding,
RFC 9110 Range streaming, and error mapping stay 100% identical across transports.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import os
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse

from veronica.adapters.control_plane_boundary import (
    TenantArchivedError,
    TenantSuspendedError,
)
from veronica.adapters.office_engine_boundary import (
    MAX_OFFICE_CALLBACK_BYTES,
    OfficeEngineError,
)
from veronica.adapters.preview_annotations_store import (
    AnnotationConflictError,
    AnnotationForbiddenError,
    AnnotationNotFoundError,
    AnnotationPreconditionRequiredError,
)
from veronica.adapters.storage_connection_store import (
    PreviewGovernanceConflictError,
    PreviewGovernanceNotFoundError,
)
from veronica.office_ooxml_patch import OfficePatchError
from veronica.preview_contract import PreviewContractError
from veronica.preview_presentation_scene import PresentationSceneError
from veronica.preview_service import (
    PreparedRangeStream,
    PreviewForbiddenError,
    PreviewMethodNotAllowedError,
    PreviewNotFoundError,
    PreviewPreconditionFailedError,
    PreviewPreconditionRequiredError,
    PreviewService,
)
from veronica.preview_share_service import (
    PreviewShareService,
    ShareAuthRequiredError,
    SharePasscodeRequiredError,
    ShareRateLimitedError,
)

MAX_PREVIEW_EDIT_BODY_BYTES = 6 * 1024 * 1024  # 6 MiB JSON body (4 MiB UTF-8 raw text/plain also supported)
MAX_PREVIEW_EDIT_PLAIN_BYTES = 4 * 1024 * 1024
MAX_PREVIEW_SEARCH_BODY_BYTES = 8 * 1024


@dataclass(frozen=True)
class PreviewHttpResult:
    """Normalized transport-agnostic response produced by the preview HTTP router."""

    status_code: int
    headers: Tuple[Tuple[str, str], ...]
    body: bytes = b''
    stream: Optional[PreparedRangeStream] = None


def is_preview_or_storage_route(parts: Sequence[str]) -> bool:
    """Return True if path segments belong to `/v1/tenants/<tenant_id>/(preview|storage)/...`."""
    return (
        len(parts) >= 4
        and parts[0] == 'v1'
        and parts[1] == 'tenants'
        and parts[3] in ('preview', 'storage')
    )


def is_public_share_route(parts: Sequence[str]) -> bool:
    """Return True if path segments belong to `/v1/public/shares/<token>/...`."""
    return (
        len(parts) >= 4
        and parts[0] == 'v1'
        and parts[1] == 'public'
        and parts[2] == 'shares'
        and bool(parts[3])
    )


def is_office_protocol_route(parts: Sequence[str]) -> bool:
    """Return True if path segments belong to Boundary-4 `/v1/office/(wopi|onlyoffice)/...`."""
    return (
        len(parts) >= 4
        and parts[0] == 'v1'
        and parts[1] == 'office'
        and parts[2] in ('wopi', 'onlyoffice')
    )


def preview_max_body_bytes(method: str, path: str, default_max: int) -> int:
    m = method.upper()
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if is_preview_or_storage_route(parts) and m in ('PUT', 'POST') and len(parts) == 7 and parts[3] == 'preview' and parts[4] == 'descriptors' and parts[6] in ('edit', 'save-as'):
        return max(default_max, MAX_PREVIEW_EDIT_BODY_BYTES)
    if is_preview_or_storage_route(parts) and m == 'POST' and len(parts) == 7 and parts[3] == 'preview' and parts[4] == 'descriptors' and parts[6] == 'search':
        return max(default_max, MAX_PREVIEW_SEARCH_BODY_BYTES)
    if is_public_share_route(parts) and m == 'POST' and len(parts) == 7 and parts[4] == 'items' and parts[6] == 'search':
        return max(default_max, MAX_PREVIEW_SEARCH_BODY_BYTES)
    if is_office_protocol_route(parts) and m in ('PUT', 'POST'):
        return max(default_max, MAX_OFFICE_CALLBACK_BYTES)
    return default_max


def preview_extra_signed_headers(path: str, headers: Mapping[str, str]) -> Tuple[str, ...]:
    """Return extra headers that MUST be covered by Sig v2 on preview, storage, and public share routes.

    Enforces binding of `Range`, `If-Range`, `If-Match`, `If-None-Match`,
    `X-Veronica-Idempotency-Key`, and public share visitor/passcode headers whenever present
    so an intermediary cannot tamper with byte ranges, preconditions, visitor identity, or
    passcode verification state after signing.
    """
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if is_preview_or_storage_route(parts):
        candidates = ('Range', 'If-Range', 'If-Match', 'If-None-Match', 'X-Veronica-Idempotency-Key', 'X-Veronica-Save-Mode')
        # Bind Content-Type on `/edit` so intermediaries cannot flip JSON vs raw text/plain interpretation (P1-16)
        mandatory: Tuple[str, ...] = (
            ('Content-Type',)
            if (len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'edit')
            else ()
        )
    elif is_public_share_route(parts):
        mandatory = ('X-Veronica-Share-Access',)
        candidates = (
            'Range',
            'If-Range',
            'If-Match',
            'If-None-Match',
            'X-Veronica-Share-Passcode',
            'X-Veronica-Share-Passcode-Verified',
            'X-Veronica-Visitor-Tenant-Id',
            'X-Veronica-Visitor-Principal-Id',
            'X-Veronica-Visitor-Session-Id',
            'X-Veronica-Visitor-Client-Ip',
            'X-Veronica-Visitor-User-Agent',
            'X-Veronica-Share-Visitor-Sig',
        )
    else:
        return ()
    lower_keys = {k.lower(): k for k in headers.keys()}
    required: List[str] = list(mandatory)
    for canonical in candidates:
        if canonical.lower() in lower_keys and canonical not in required:
            required.append(canonical)
    return tuple(required)


@dataclass(frozen=True)
class VerifiedSigV2Context:
    """Unforgeable in-process Sig v2 verification proof passed from HTTP/ASGI boundary (P1-07)."""

    scheme: str  # 'ed25519' or 'hmac'
    bound_headers: frozenset[str]


def detect_sig_v2_scheme(verifier: Any) -> str:
    """Determine cryptographic signature scheme ('ed25519' or 'hmac') for a verified boundary adapter."""
    explicit = getattr(verifier, 'sig_scheme', None)
    if explicit in ('ed25519', 'hmac'):
        return str(explicit)
    return 'ed25519' if 'ed25519' in type(verifier).__name__.lower() else 'hmac'


def _json_result(status_code: int, payload: Mapping[str, Any], *, extra_headers: Tuple[Tuple[str, str], ...] = ()) -> PreviewHttpResult:
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    hdrs = (
        ('content-type', 'application/json; charset=utf-8'),
        ('content-length', str(len(raw))),
        ('cache-control', 'private, no-store'),
        ('x-content-type-options', 'nosniff'),
        ('cross-origin-resource-policy', 'same-origin'),
    ) + extra_headers
    return PreviewHttpResult(status_code=status_code, headers=hdrs, body=raw)


def _error_result(exc: Exception, *, head_only: bool = False) -> PreviewHttpResult:
    extra_hdrs: Tuple[Tuple[str, str], ...] = ()
    if isinstance(exc, OfficeEngineError):
        status, doc = exc.status_code, {'error': exc.code}
        if exc.detail:
            doc['detail'] = exc.detail
        if exc.wopi_lock is not None:
            extra_hdrs = (('x-wopi-lock', exc.wopi_lock),)
    elif isinstance(exc, ShareAuthRequiredError):
        status, doc = 401, {'error': str(exc)}
    elif isinstance(exc, SharePasscodeRequiredError):
        status, doc = 403, {'error': str(exc)}
    elif isinstance(exc, ShareRateLimitedError):
        status, doc = 429, {'error': str(exc)}
    elif isinstance(exc, TenantSuspendedError):
        status, doc = 423, {'error': str(exc)}
    elif isinstance(exc, TenantArchivedError):
        status, doc = 410, {'error': str(exc)}
    elif isinstance(exc, (PreviewForbiddenError, AnnotationForbiddenError)):
        status, doc = 403, {'error': str(exc)}
    elif isinstance(exc, PermissionError):
        status, doc = 403, {'error': str(exc)}
    elif isinstance(exc, (PreviewNotFoundError, PreviewGovernanceNotFoundError, AnnotationNotFoundError, FileNotFoundError, KeyError)):
        status, doc = 404, {'error': str(exc)}
    elif isinstance(exc, PreviewMethodNotAllowedError):
        status, doc = 405, {'error': str(exc)}
    elif isinstance(exc, (PreviewPreconditionRequiredError, AnnotationPreconditionRequiredError)):
        status, doc = 428, {'error': str(exc)}
    elif isinstance(exc, PreviewPreconditionFailedError):
        status = exc.status_code
        doc = {'error': exc.code}
        if exc.current_version_token:
            doc['current_version_token'] = exc.current_version_token
    elif isinstance(exc, AnnotationConflictError):
        status, doc = exc.status_code, {'error': exc.code}
    elif isinstance(exc, PreviewGovernanceConflictError):
        status, doc = 409, {'error': str(exc)}
    elif isinstance(exc, OfficePatchError):
        status = exc.status_code
        doc = {'error': exc.code}
        if exc.detail:
            doc['detail'] = exc.detail
    elif isinstance(exc, PresentationSceneError):
        status = exc.status_code
        doc = {'error': exc.code}
        if exc.detail:
            doc['detail'] = exc.detail
    elif isinstance(exc, (PreviewContractError, ValueError)):
        status, doc = 400, {'error': str(exc)}
    elif isinstance(getattr(exc, 'status_code', None), int) and 400 <= int(getattr(exc, 'status_code')) < 500:
        status, doc = int(getattr(exc, 'status_code')), {'error': str(getattr(exc, 'code', None) or exc)}
    else:
        status, doc = 500, {'error': 'preview-internal-error'}

    if head_only:
        return PreviewHttpResult(
            status_code=status,
            headers=(
                ('content-length', '0'),
                ('cache-control', 'no-store, private'),
                ('x-content-type-options', 'nosniff'),
            ) + extra_hdrs,
            body=b'',
        )
    return _json_result(status, doc, extra_headers=extra_hdrs)


def _header_get(headers: Mapping[str, str], name: str) -> Optional[str]:
    low = name.lower()
    for k, v in headers.items():
        if k.lower() == low:
            return v
    return None


def _parse_json_object(raw_body: bytes) -> Dict[str, Any]:
    if not raw_body:
        return {}
    try:
        parsed = json.loads(raw_body.decode('utf-8'))
    except Exception as exc:
        raise ValueError('invalid-json-body') from exc
    if not isinstance(parsed, dict):
        raise ValueError('json-body-must-be-object')
    return parsed


def dispatch_preview_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    headers: Mapping[str, str],
    raw_body: bytes,
    caller_tenant: str,
    caller_principal: str,
) -> Optional[PreviewHttpResult]:
    """Dispatch `/v1/tenants/<tenant_id>/(preview|storage)/...` routes, or return None if unmatched."""
    m = method.upper()
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if not is_preview_or_storage_route(parts):
        return None

    target_tenant = parts[2]
    head_only = m == 'HEAD'
    qs = urlparse.parse_qs(path.split('?', 1)[1] if '?' in path else '', keep_blank_values=True)

    try:
        # Strict tenant binding + active tenant lifecycle enforcement
        if caller_tenant != target_tenant:
            raise PreviewForbiddenError('preview-cross-tenant-forbidden')
        runtime._enforce_tenant_lifecycle(target_tenant, is_write=(m not in ('GET', 'HEAD')))
        svc: PreviewService = runtime.preview_service

        # Helper to check management permission (tenant_admin / capability:manage / sandbox:provider:manage)
        def _can_manage_preview() -> bool:
            policy = runtime._effective_tenant_rbac(target_tenant)
            if policy is None:
                return True
            perms = policy.permissions_for(tenant_id=target_tenant, principal_id=caller_principal)
            return bool({'capability:manage', 'sandbox:provider:manage', 'application:manage'}.intersection(perms))

        def _require_manage_preview() -> None:
            if not _can_manage_preview():
                raise PreviewForbiddenError('preview-governance-manage-forbidden')

        def _require_explicit_admin_rbac() -> None:
            # Fail closed on cross-principal governance operations (like reconciliation) when RBAC policy is absent
            policy = runtime._effective_tenant_rbac(target_tenant)
            if policy is None:
                raise PreviewForbiddenError('preview-reconciliation-requires-explicit-rbac')
            perms = policy.permissions_for(tenant_id=target_tenant, principal_id=caller_principal)
            if not {'capability:manage', 'sandbox:provider:manage', 'application:manage'}.intersection(perms):
                raise PreviewForbiddenError('preview-governance-manage-forbidden')

        def _can_manage_cross_principal_shares() -> bool:
            # Fail closed: when RBAC is unconfigured, callers may only inspect/revoke their OWN shares
            policy = runtime._effective_tenant_rbac(target_tenant)
            if policy is None:
                return False
            perms = policy.permissions_for(tenant_id=target_tenant, principal_id=caller_principal)
            return bool({'capability:manage', 'sandbox:provider:manage', 'application:manage'}.intersection(perms))

        def _require_storage_read() -> None:
            policy = runtime._effective_tenant_rbac(target_tenant)
            if policy is None:
                return
            perms = policy.permissions_for(tenant_id=target_tenant, principal_id=caller_principal)
            if not perms or not {'agent:turn:execute', 'agent:grant:write', 'sandbox:use', 'capability:read', 'capability:manage', 'sandbox:provider:manage'}.intersection(perms):
                raise PreviewForbiddenError('storage-read-forbidden')

        # P0-06: Redact admin-only connection internals for non-admin readers
        def _project_connection_for_caller(conn_doc: Dict[str, Any]) -> Dict[str, Any]:
            if _can_manage_preview():
                return conn_doc
            redacted = dict(conn_doc)
            for sensitive in ('logical_secret_id', 'endpoint_url', 'mount_root_id'):
                if sensitive in redacted and redacted[sensitive] is not None:
                    redacted[sensitive] = '[redacted]'
            return redacted

        # ── /v1/tenants/<t>/preview/... ──────────────────────────────────────
        if parts[3] == 'preview':
            # GET / PUT /preview/policy
            if len(parts) == 5 and parts[4] == 'policy':
                app_id = (qs.get('app_id') or [''])[0].strip() or None
                if m == 'GET':
                    res = svc.get_preview_policy(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        app_id=app_id,
                        can_manage=_can_manage_preview(),
                    )
                    return _json_result(200, res)
                if m == 'PUT':
                    _require_manage_preview()
                    payload = _parse_json_object(raw_body)
                    if app_id and 'app_id' not in payload:
                        payload['app_id'] = app_id
                    res = svc.put_preview_policy(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        payload=payload,
                    )
                    return _json_result(200, res)
                return _json_result(405, {'error': 'method-not-allowed'})

            # GET /preview/audit
            if len(parts) == 5 and parts[4] == 'audit' and m == 'GET':
                _require_manage_preview()
                limit = int((qs.get('limit') or ['100'])[0] or '100')
                return _json_result(200, {'items': svc.governance.list_audit_events(target_tenant, limit=limit)})

            # GET /preview/reconciliations & POST /preview/reconciliations/<key>
            if len(parts) == 5 and parts[4] == 'reconciliations' and m == 'GET':
                _require_explicit_admin_rbac()
                limit = int((qs.get('limit') or ['100'])[0] or '100')
                return _json_result(200, {'items': svc.list_pending_reconciliations(tenant_id=target_tenant, limit=limit)})

            if len(parts) == 6 and parts[4] == 'reconciliations' and m == 'POST':
                _require_explicit_admin_rbac()
                payload = _parse_json_object(raw_body)
                rec = svc.reconcile_edit_idempotency(
                    tenant_id=target_tenant,
                    target_principal_id=str(payload.get('principal_id') or caller_principal),
                    idempotency_key=parts[5],
                    resolution=str(payload.get('resolution') or ''),
                    actor_principal_id=caller_principal,
                    reason=str(payload.get('reason') or ''),
                )
                return _json_result(200, rec)

            # POST /preview/office-engine/probe
            if len(parts) == 6 and parts[4] == 'office-engine' and parts[5] == 'probe' and m == 'POST':
                _require_manage_preview()
                payload = _parse_json_object(raw_body)
                app_id = str(payload.get('app_id') or (qs.get('app_id') or [''])[0] or '').strip() or None
                override_cfg = payload.get('office_engine') if isinstance(payload.get('office_engine'), Mapping) else None
                res = svc.office_sessions.probe_configured_engine(
                    tenant_id=target_tenant,
                    app_id=app_id,
                    override_config=override_cfg,
                )
                return _json_result(200, res)

            # POST /preview/resolve
            if len(parts) == 5 and parts[4] == 'resolve' and m == 'POST':
                payload = _parse_json_object(raw_body)
                source_obj = payload.get('source') if isinstance(payload.get('source'), Mapping) else payload
                app_id = str(payload.get('app_id') or (qs.get('app_id') or [''])[0] or '').strip() or None
                has_async = 'async' in payload
                has_async_conv = 'async_conversion' in payload
                if has_async and type(payload['async']) is not bool:
                    raise ValueError('preview-invalid-async-flag')
                if has_async_conv and type(payload['async_conversion']) is not bool:
                    raise ValueError('preview-invalid-async-flag')
                if has_async and has_async_conv and payload['async'] != payload['async_conversion']:
                    raise ValueError('preview-conflicting-async-flags')
                async_conv = bool(payload['async']) if has_async else (bool(payload['async_conversion']) if has_async_conv else False)
                desc = svc.resolve_preview(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    source_payload=source_obj,
                    app_id=app_id,
                    async_conversion=async_conv,
                )
                job_state = str((desc.get('job') or {}).get('state') or '')
                return _json_result(202 if (async_conv and job_state in ('queued', 'running')) else 200, desc)

            # GET /preview/descriptors/<id>
            if len(parts) == 6 and parts[4] == 'descriptors' and m == 'GET':
                desc = svc.get_descriptor(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                )
                return _json_result(200, desc)

            # GET / HEAD /preview/descriptors/<id>/content
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'content' and m in ('GET', 'HEAD'):
                dl_flag = (qs.get('download') or ['0'])[0].strip().lower() in ('1', 'true', 'yes')
                stream = svc.open_content_stream(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    method=m,
                    range_header=_header_get(headers, 'Range'),
                    if_range=_header_get(headers, 'If-Range'),
                    if_match=_header_get(headers, 'If-Match'),
                    if_none_match=_header_get(headers, 'If-None-Match'),
                    download=dl_flag,
                )
                return PreviewHttpResult(status_code=stream.status_code, headers=stream.headers, stream=stream)

            # POST /preview/descriptors/<id>/office-session
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'office-session' and m == 'POST':
                payload = _parse_json_object(raw_body)
                mode = str(payload.get('mode') or 'view').strip()
                theme = str(payload.get('theme') or 'dark').strip().lower()
                raw_ui_mode = payload.get('ui_mode')
                ui_mode = str(raw_ui_mode).strip().lower() if isinstance(raw_ui_mode, str) and raw_ui_mode.strip() else None
                # P0-04: Never derive WOPI host URL from untrusted request Host header; use policy or env only.
                env_host = os.environ.get('VERONICA_WOPI_HOST_BASE_URL', '').strip() or None
                session_doc = svc.office_sessions.create_office_session(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    mode=mode,
                    wopi_host_base_url=env_host,
                    theme=theme,
                    ui_mode=ui_mode,
                )
                return _json_result(200, session_doc)

            # GET /preview/descriptors/<id>/office-edit-model
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'office-edit-model' and m == 'GET':
                model_doc = svc.get_office_edit_model(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                )
                return _json_result(200, model_doc)

            # POST /preview/descriptors/<id>/office-patch
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'office-patch' and m == 'POST':
                if len(raw_body) > 256 * 1024:
                    return _json_result(413, {'error': 'office-patch-body-too-large'})
                payload = _parse_json_object(raw_body)
                ops = payload.get('operations')
                if not isinstance(ops, list):
                    return _json_result(400, {'error': 'office-patch-operations-must-be-list'})
                save_mode = str(payload.get('save_mode') or 'in_place_overwrite').strip()
                expected_ver = payload.get('expected_version_token')
                expected_ver_str = str(expected_ver).strip() if expected_ver is not None else None
                target_fname = payload.get('target_filename')
                target_fname_str = str(target_fname).strip() if target_fname is not None else None
                idem = (
                    _header_get(headers, 'X-Veronica-Idempotency-Key')
                    or _header_get(headers, 'Idempotency-Key')
                    or (str(payload.get('idempotency_key')).strip() if payload.get('idempotency_key') else None)
                )
                res = svc.apply_office_structured_patch(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    operations=ops,
                    save_mode=save_mode,
                    expected_version_token=expected_ver_str,
                    if_match=_header_get(headers, 'If-Match'),
                    idempotency_key=idem,
                    target_filename=target_fname_str,
                )
                return _json_result(200, res)

            # GET /preview/descriptors/<id>/pages/<page>
            if len(parts) == 8 and parts[4] == 'descriptors' and parts[6] == 'pages' and m == 'GET':
                page_idx = int(parts[7])
                prefer_text = (qs.get('format') or [''])[0].strip().lower() == 'text'
                thumb_flag = (qs.get('thumb') or ['0'])[0].strip().lower() in ('1', 'true', 'yes')
                ct, raw, meta = svc.get_page_resource(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    page_index=page_idx,
                    prefer_text=prefer_text,
                    thumb=thumb_flag,
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', ct),
                        ('content-length', str(len(raw))),
                        ('etag', str(meta['etag'])),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                    ),
                    body=raw,
                )

            # GET /preview/descriptors/<id>/text-window
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'text-window' and m == 'GET':
                w_mode = (qs.get('mode') or ['window'])[0].strip().lower()
                w_off = int((qs.get('offset') or ['0'])[0] or '0')
                w_lim = int((qs.get('limit') or ['65536'])[0] or '65536')
                return _json_result(200, svc.get_text_window(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    mode=w_mode,
                    offset=w_off,
                    limit=w_lim,
                ))

            # POST /preview/descriptors/<id>/search (sensitive queries stay out of URL logs)
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'search' and m == 'POST':
                if len(raw_body) > MAX_PREVIEW_SEARCH_BODY_BYTES:
                    return _json_result(413, {'error': 'search-body-too-large'})
                sp = _parse_json_object(raw_body)
                return _json_result(200, svc.search_text(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    query=str(sp.get('query') or sp.get('q') or ''),
                    offset=int(sp.get('offset') or 0),
                    case_sensitive=bool(sp.get('case_sensitive', True)),
                    max_matches=int(sp.get('max_matches') or 50),
                    scan_budget_bytes=int(sp.get('scan_budget_bytes') or (16 * 1024 * 1024)),
                    time_budget_ms=int(sp.get('time_budget_ms') or 1500),
                ))

            # GET /preview/descriptors/<id>/edit-source
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'edit-source' and m == 'GET':
                raw_src, src_etag, src_vt = svc.get_edit_source(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', 'text/plain; charset=utf-8'),
                        ('content-length', str(len(raw_src))),
                        ('etag', src_etag),
                        ('x-veronica-version-token', src_vt),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                    ),
                    body=raw_src,
                )

            # GET /preview/descriptors/<id>/sheets/<sheet>
            if len(parts) == 8 and parts[4] == 'descriptors' and parts[6] == 'sheets' and m == 'GET':
                sheet_idx = int(parts[7])
                offset = int((qs.get('offset') or ['0'])[0] or '0')
                limit = int((qs.get('limit') or ['200'])[0] or '200')
                sheet = svc.get_sheet_resource(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    sheet_index=sheet_idx,
                    offset=offset,
                    limit=limit,
                )
                return _json_result(200, sheet)

            # GET /preview/descriptors/<id>/poster
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'poster' and m == 'GET':
                ct, raw, etag = svc.get_poster_resource(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', ct),
                        ('content-length', str(len(raw))),
                        ('etag', etag),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                    ),
                    body=raw,
                )

            # GET /preview/descriptors/<id>/presentation-scene
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'presentation-scene' and m == 'GET':
                scene = svc.get_presentation_scene(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                )
                return _json_result(200, scene)

            # ── Encrypted BP03R2 Document Annotations (Workspace Only) ──────
            # GET / POST /preview/descriptors/<id>/annotations
            if len(parts) == 7 and parts[4] == 'descriptors' and parts[6] == 'annotations':
                if m == 'GET':
                    return _json_result(
                        200,
                        svc.list_annotations(
                            tenant_id=target_tenant,
                            principal_id=caller_principal,
                            descriptor_id=parts[5],
                        ),
                    )
                if m == 'POST':
                    if len(raw_body) > 64 * 1024:
                        return _json_result(413, {'error': 'annotation-body-too-large'})
                    payload = _parse_json_object(raw_body)
                    created = svc.create_annotation(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        descriptor_id=parts[5],
                        payload=payload,
                    )
                    return _json_result(201, created)
                return _json_result(405, {'error': 'method-not-allowed'})

            # PATCH / DELETE /preview/descriptors/<id>/annotations/<annotation_id>
            if len(parts) == 8 and parts[4] == 'descriptors' and parts[6] == 'annotations':
                if m == 'PATCH':
                    if len(raw_body) > 64 * 1024:
                        return _json_result(413, {'error': 'annotation-body-too-large'})
                    payload = _parse_json_object(raw_body)
                    updated = svc.patch_annotation(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        descriptor_id=parts[5],
                        annotation_id=parts[7],
                        payload=payload,
                    )
                    return _json_result(200, updated)
                if m == 'DELETE':
                    payload = _parse_json_object(raw_body) if raw_body else {}
                    exp_ver = payload.get('expected_version')
                    if exp_ver is None and 'expected_version' in qs:
                        raw_q = (qs.get('expected_version') or [''])[0].strip()
                        if raw_q:
                            exp_ver = int(raw_q)
                    if exp_ver is None:
                        im_hdr = (_header_get(headers, 'If-Match') or '').strip()
                        if im_hdr and not im_hdr.startswith(('W/', 'w/')):
                            cleaned_im = im_hdr.strip('"').strip()
                            if cleaned_im.isdigit():
                                exp_ver = int(cleaned_im)
                    deleted = svc.delete_annotation(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        descriptor_id=parts[5],
                        annotation_id=parts[7],
                        expected_version=exp_ver,
                        is_admin=_can_manage_cross_principal_shares(),
                    )
                    return _json_result(200, deleted)
                return _json_result(405, {'error': 'method-not-allowed'})

            # PUT /preview/descriptors/<id>/edit  &  POST /preview/descriptors/<id>/save-as
            if len(parts) == 7 and parts[4] == 'descriptors' and (
                (parts[6] == 'edit' and m == 'PUT') or (parts[6] == 'save-as' and m == 'POST')
            ):
                ct_hdr = (_header_get(headers, 'Content-Type') or '').split(';', 1)[0].strip().lower()
                if parts[6] == 'edit' and ct_hdr not in ('application/json', 'text/plain'):
                    return _json_result(415, {'error': 'preview-edit-unsupported-content-type'})
                if ct_hdr == 'text/plain' and parts[6] == 'edit':
                    if len(raw_body) > MAX_PREVIEW_EDIT_PLAIN_BYTES:
                        return _json_result(413, {'error': 'preview-edit-content-too-large'})
                    try:
                        decoded_text = raw_body.decode('utf-8')
                    except UnicodeDecodeError:
                        return _json_result(400, {'error': 'preview-edit-invalid-utf8'})
                    payload = {
                        'save_mode': (_header_get(headers, 'X-Veronica-Save-Mode') or 'in_place_overwrite').strip(),
                        'content_utf8': decoded_text,
                    }
                else:
                    payload = _parse_json_object(raw_body)
                res = svc.apply_edit(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    descriptor_id=parts[5],
                    payload=payload,
                    header_if_match=_header_get(headers, 'If-Match'),
                    header_idempotency=_header_get(headers, 'X-Veronica-Idempotency-Key'),
                    force_save_as=(parts[6] == 'save-as'),
                )
                return _json_result(200, res, extra_headers=(('etag', str(res['new_etag'])),))

            # GET /preview/jobs/<job_id> & POST /preview/jobs/<job_id>/cancel
            if len(parts) == 6 and parts[4] == 'jobs' and m == 'GET':
                return _json_result(200, svc.get_job(tenant_id=target_tenant, principal_id=caller_principal, job_id=parts[5]))
            if len(parts) == 7 and parts[4] == 'jobs' and parts[6] == 'cancel' and m == 'POST':
                return _json_result(200, svc.cancel_job(tenant_id=target_tenant, principal_id=caller_principal, job_id=parts[5]))

            # POST /preview/sessions/<session_id>/erase & GET /preview/erasure/<session_id>
            if len(parts) == 7 and parts[4] == 'sessions' and parts[6] == 'erase' and m == 'POST':
                payload = _parse_json_object(raw_body)
                reason = str(payload.get('reason') or 'user-erasure')
                status = svc.erase_session_previews(
                    tenant_id=target_tenant,
                    session_id=parts[5],
                    actor_principal_id=caller_principal,
                    reason=reason,
                )
                return _json_result(200, status)
            if len(parts) == 6 and parts[4] == 'erasure' and m == 'GET':
                return _json_result(
                    200,
                    svc.get_session_erasure_status(
                        tenant_id=target_tenant,
                        session_id=parts[5],
                        actor_principal_id=caller_principal,
                    ),
                )

            # ── Governed Task & Artifact Sharing Control Plane ───────────────
            # POST / GET /preview/shares
            if len(parts) == 5 and parts[4] == 'shares':
                share_svc: PreviewShareService = runtime.preview_share_service
                if m == 'POST':
                    payload = _parse_json_object(raw_body)
                    created = share_svc.create_share(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        payload=payload,
                    )
                    return _json_result(201, created)
                if m == 'GET':
                    session_id = (qs.get('session_id') or [''])[0].strip() or None
                    limit = int((qs.get('limit') or ['100'])[0] or '100')
                    items = share_svc.list_shares(
                        tenant_id=target_tenant,
                        principal_id=caller_principal,
                        session_id=session_id,
                        is_admin=_can_manage_cross_principal_shares(),
                        limit=limit,
                    )
                    return _json_result(200, {'items': items})
                return _json_result(405, {'error': 'method-not-allowed'})

            # Static-first route (P1-12): GET /preview/shares/audit-summary MUST precede `<share_id>`
            if len(parts) == 6 and parts[4] == 'shares' and parts[5] == 'audit-summary' and m == 'GET':
                _require_explicit_admin_rbac()
                share_svc = runtime.preview_share_service
                window_sec = int((qs.get('window_seconds') or ['86400'])[0] or '86400')
                summary = share_svc.get_tenant_share_audit_summary(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    is_admin=True,
                    window_seconds=window_sec,
                )
                return _json_result(200, summary)

            # GET /preview/shares/<share_id>
            if len(parts) == 6 and parts[4] == 'shares' and m == 'GET':
                share_svc = runtime.preview_share_service
                summary = share_svc.get_share_summary(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    share_id=parts[5],
                    is_admin=_can_manage_cross_principal_shares(),
                )
                return _json_result(200, summary)

            # GET /preview/shares/<share_id>/access-logs?limit=100&offset=0
            if len(parts) == 7 and parts[4] == 'shares' and parts[6] == 'access-logs' and m == 'GET':
                share_svc = runtime.preview_share_service
                limit = int((qs.get('limit') or ['100'])[0] or '100')
                offset = int((qs.get('offset') or ['0'])[0] or '0')
                logs = share_svc.get_share_access_logs(
                    tenant_id=target_tenant,
                    share_id=parts[5],
                    principal_id=caller_principal,
                    is_admin=_can_manage_cross_principal_shares(),
                    limit=limit,
                    offset=offset,
                )
                return _json_result(200, logs)

            # POST /preview/shares/<share_id>/revoke
            if len(parts) == 7 and parts[4] == 'shares' and parts[6] == 'revoke' and m == 'POST':
                share_svc = runtime.preview_share_service
                payload = _parse_json_object(raw_body)
                reason = str(payload.get('reason') or 'owner-revoked')
                revoked = share_svc.revoke_share(
                    tenant_id=target_tenant,
                    share_id=parts[5],
                    actor_principal_id=caller_principal,
                    is_admin=_can_manage_cross_principal_shares(),
                    reason=reason,
                )
                return _json_result(200, revoked)

            return _json_result(404, {'error': 'preview-route-not-found'})

        # ── /v1/tenants/<t>/storage/... ──────────────────────────────────────
        if parts[3] == 'storage':
            # GET / POST /storage/connections
            if len(parts) == 5 and parts[4] == 'connections':
                if m == 'GET':
                    _require_storage_read()
                    inc = (qs.get('include_archived') or ['0'])[0].strip() == '1'
                    can_mgr = _can_manage_preview()
                    items = [
                        _project_connection_for_caller(c)
                        for c in svc.governance.list_connections(target_tenant, include_archived=inc and can_mgr)
                    ]
                    return _json_result(200, {
                        'items': items,
                        'can_manage': can_mgr,
                        'secrets': svc.secret_registry.list_secret_metadata(tenant_id=target_tenant) if can_mgr else [],
                    })
                if m == 'POST':
                    _require_manage_preview()
                    payload = _parse_json_object(raw_body)
                    reason = str(payload.get('reason') or '')
                    created = svc.governance.create_connection(
                        tenant_id=target_tenant,
                        payload=payload,
                        actor_principal_id=caller_principal,
                        reason=reason,
                    )
                    return _json_result(201, created)
                return _json_result(405, {'error': 'method-not-allowed'})

            # GET / PATCH / DELETE /storage/connections/<id>
            if len(parts) == 6 and parts[4] == 'connections':
                conn_id = parts[5]
                if m == 'GET':
                    _require_storage_read()
                    return _json_result(
                        200,
                        _project_connection_for_caller(svc.governance.get_connection_public(target_tenant, conn_id)),
                    )
                if m == 'PATCH':
                    _require_manage_preview()
                    payload = _parse_json_object(raw_body)
                    expected_ver = payload.get('expected_version')
                    updated = svc.governance.update_connection(
                        tenant_id=target_tenant,
                        connection_id=conn_id,
                        expected_version=expected_ver,
                        patch=payload,
                        actor_principal_id=caller_principal,
                        reason=str(payload.get('reason') or ''),
                    )
                    return _json_result(200, updated)
                if m == 'DELETE':
                    _require_manage_preview()
                    payload = _parse_json_object(raw_body)
                    expected_ver = payload.get('expected_version')
                    archived = svc.governance.transition_connection(
                        tenant_id=target_tenant,
                        connection_id=conn_id,
                        target_state='archived',
                        expected_version=expected_ver,
                        actor_principal_id=caller_principal,
                        reason=str(payload.get('reason') or 'archived'),
                    )
                    return _json_result(200, archived)
                return _json_result(405, {'error': 'method-not-allowed'})

            # POST /storage/connections/<id>/probe
            if len(parts) == 7 and parts[4] == 'connections' and parts[6] == 'probe' and m == 'POST':
                _require_manage_preview()
                return _json_result(200, svc.probe_storage_connection(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    connection_id=parts[5],
                ))

            # POST /storage/connections/<id>/transition
            if len(parts) == 7 and parts[4] == 'connections' and parts[6] == 'transition' and m == 'POST':
                _require_manage_preview()
                payload = _parse_json_object(raw_body)
                updated = svc.governance.transition_connection(
                    tenant_id=target_tenant,
                    connection_id=parts[5],
                    target_state=str(payload.get('target_state') or ''),
                    expected_version=payload.get('expected_version'),
                    actor_principal_id=caller_principal,
                    reason=str(payload.get('reason') or ''),
                )
                return _json_result(200, updated)

            # GET /storage/connections/<id>/browse
            if len(parts) == 7 and parts[4] == 'connections' and parts[6] == 'browse' and m == 'GET':
                _require_storage_read()
                bucket = (qs.get('bucket') or [''])[0].strip() or None
                prefix = (qs.get('prefix') or [''])[0].strip()
                res = svc.browse_storage_connection(
                    tenant_id=target_tenant,
                    principal_id=caller_principal,
                    connection_id=parts[5],
                    bucket=bucket,
                    prefix=prefix,
                )
                return _json_result(200, res)

            return _json_result(404, {'error': 'storage-route-not-found'})

        return None
    except Exception as exc:
        return _error_result(exc, head_only=head_only)


_PUBLIC_SHARE_SECURITY_HEADERS: Tuple[Tuple[str, str], ...] = (
    ('referrer-policy', 'no-referrer'),
    ('x-robots-tag', 'noindex, nofollow'),
)


def dispatch_public_share_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    headers: Mapping[str, str],
    raw_body: bytes,
    verified_sig_v2: Optional[VerifiedSigV2Context] = None,
) -> Optional[PreviewHttpResult]:
    """Dispatch isolated read-only `/v1/public/shares/<token>/...` routes.

    Visitor authentication is optional and passed via Sig v2-bound headers
    (`X-Veronica-Visitor-Tenant-Id`, `X-Veronica-Visitor-Principal-Id`).
    Passcode unlock state is passed via Sig v2-bound `X-Veronica-Share-Passcode-Verified: 1`
    or `X-Veronica-Share-Passcode`.
    """
    m = method.upper()
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if not is_public_share_route(parts):
        return None

    token = parts[3]
    head_only = m == 'HEAD'
    qs = urlparse.parse_qs(path.split('?', 1)[1] if '?' in path else '', keep_blank_values=True)

    visitor_tenant = (_header_get(headers, 'X-Veronica-Visitor-Tenant-Id') or '').strip() or None
    visitor_principal = (_header_get(headers, 'X-Veronica-Visitor-Principal-Id') or '').strip() or None
    visitor_session_id = (_header_get(headers, 'X-Veronica-Visitor-Session-Id') or '').strip() or None
    passcode_header = (_header_get(headers, 'X-Veronica-Share-Passcode') or '').strip() or None
    passcode_verified = (_header_get(headers, 'X-Veronica-Share-Passcode-Verified') or '').strip() == '1'
    raw_client_ip = (_header_get(headers, 'X-Veronica-Visitor-Client-Ip') or '').strip() or None
    visitor_sig = (_header_get(headers, 'X-Veronica-Share-Visitor-Sig') or '').strip() or None
    user_agent = (
        _header_get(headers, 'X-Veronica-Visitor-User-Agent')
        or _header_get(headers, 'User-Agent')
        or ''
    ).strip() or None

    # P1-09 #1 / P1-07: Fail closed — NEVER trust raw X-Veronica-Visitor-Client-Ip unless
    # either:
    #   (a) X-Veronica-Share-Visitor-Sig is present AND verified against a configured HMAC secret, OR
    #   (b) X-Veronica-Share-Visitor-Sig is absent AND the HTTP/ASGI boundary passed an unforgeable
    #       VerifiedSigV2Context proving Ed25519 Sig v2 cryptographically bound X-Veronica-Visitor-Client-Ip.
    verified_client_ip = 'unverified'
    if raw_client_ip:
        if visitor_sig is not None:
            hmac_secret = os.environ.get('VERONICA_INTERSERVICE_SECRET', '').strip()
            if not hmac_secret:
                auth_verifier = getattr(runtime, 'interservice_auth', None)
                hmac_secret = str(getattr(auth_verifier, '_shared_secret', '') or '').strip()
            if len(hmac_secret) >= 16:
                canonical_vctx = (
                    f'v1|{visitor_tenant or ""}|{visitor_principal or ""}|{visitor_session_id or ""}|{raw_client_ip}'
                ).encode('utf-8')
                expected_sig = hmac.new(hmac_secret.encode('utf-8'), canonical_vctx, hashlib.sha256).hexdigest()
                if hmac.compare_digest(visitor_sig.lower(), expected_sig):
                    verified_client_ip = raw_client_ip
        elif (
            isinstance(verified_sig_v2, VerifiedSigV2Context)
            and verified_sig_v2.scheme == 'ed25519'
            and 'x-veronica-visitor-client-ip' in verified_sig_v2.bound_headers
        ):
            verified_client_ip = raw_client_ip

    try:
        if (_header_get(headers, 'X-Veronica-Share-Access') or '').strip() != 'public':
            raise PreviewForbiddenError('share-access-surface-header-required')
        share_svc: PreviewShareService = runtime.preview_share_service

        # GET /v1/public/shares/<token>
        if len(parts) == 4 and m == 'GET':
            view = share_svc.get_public_share_view(
                token=token,
                visitor_tenant_id=visitor_tenant,
                visitor_principal_id=visitor_principal,
                visitor_session_id=visitor_session_id,
                passcode=passcode_header,
                passcode_verified=passcode_verified,
                client_ip=verified_client_ip,
                user_agent=user_agent,
            )
            return _json_result(200, view, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

        # POST /v1/public/shares/<token>/unlock
        if len(parts) == 5 and parts[4] == 'unlock' and m == 'POST':
            payload = _parse_json_object(raw_body)
            passcode = str(payload.get('passcode') or passcode_header or '')
            res = share_svc.verify_share_passcode(
                token=token,
                passcode=passcode,
                visitor_tenant_id=visitor_tenant,
                visitor_principal_id=visitor_principal,
                client_ip=verified_client_ip,
                user_agent=user_agent,
            )
            return _json_result(200, res, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

        # /v1/public/shares/<token>/items/<item_id>/...
        if len(parts) >= 7 and parts[4] == 'items':
            item_id = parts[5]
            sub = parts[6]

            # GET /items/<item_id>/descriptor
            if len(parts) == 7 and sub == 'descriptor' and m == 'GET':
                desc = share_svc.get_shared_item_descriptor(
                    token=token,
                    item_id=item_id,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                )
                return _json_result(200, desc, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

            # GET|HEAD /items/<item_id>/content
            if len(parts) == 7 and sub == 'content' and m in ('GET', 'HEAD'):
                dl_flag = (qs.get('download') or ['0'])[0].strip().lower() in ('1', 'true', 'yes')
                stream = share_svc.open_shared_item_stream(
                    token=token,
                    item_id=item_id,
                    method=m,
                    range_header=_header_get(headers, 'Range'),
                    if_range=_header_get(headers, 'If-Range'),
                    if_match=_header_get(headers, 'If-Match'),
                    if_none_match=_header_get(headers, 'If-None-Match'),
                    download=dl_flag,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                )
                return PreviewHttpResult(
                    status_code=stream.status_code,
                    headers=stream.headers + _PUBLIC_SHARE_SECURITY_HEADERS,
                    stream=stream,
                )

            # GET /items/<item_id>/pages/<page>
            if len(parts) == 8 and sub == 'pages' and m == 'GET':
                page_idx = int(parts[7])
                thumb_flag = (qs.get('thumb') or ['0'])[0].strip().lower() in ('1', 'true', 'yes')
                fmt_param = (qs.get('format') or [''])[0].strip().lower()
                if fmt_param not in ('', 'text', 'image', 'png'):
                    raise ValueError('preview-page-format-invalid')
                text_flag = fmt_param == 'text'
                if thumb_flag and text_flag:
                    raise ValueError('preview-page-variant-ambiguous')
                ct, raw, meta = share_svc.get_shared_item_page(
                    token=token,
                    item_id=item_id,
                    page_index=page_idx,
                    thumb=thumb_flag,
                    text=text_flag,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', ct),
                        ('content-length', str(len(raw))),
                        ('etag', str(meta['etag'])),
                        ('cache-control', 'private, no-store'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                    ) + _PUBLIC_SHARE_SECURITY_HEADERS,
                    body=raw,
                )

            # GET /items/<item_id>/text-window
            if len(parts) == 7 and sub == 'text-window' and m == 'GET':
                w_mode = (qs.get('mode') or ['window'])[0].strip().lower()
                w_off = int((qs.get('offset') or ['0'])[0] or '0')
                w_lim = int((qs.get('limit') or ['65536'])[0] or '65536')
                return _json_result(200, share_svc.get_shared_item_text_window(
                    token=token,
                    item_id=item_id,
                    mode=w_mode,
                    offset=w_off,
                    limit=w_lim,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                ), extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

            # POST /items/<item_id>/search
            if len(parts) == 7 and sub == 'search' and m == 'POST':
                if len(raw_body) > MAX_PREVIEW_SEARCH_BODY_BYTES:
                    return _json_result(413, {'error': 'search-body-too-large'}, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)
                sp = _parse_json_object(raw_body)
                return _json_result(200, share_svc.search_shared_item_text(
                    token=token,
                    item_id=item_id,
                    query=str(sp.get('query') or sp.get('q') or ''),
                    offset=int(sp.get('offset') or 0),
                    case_sensitive=bool(sp.get('case_sensitive', True)),
                    max_matches=int(sp.get('max_matches') or 50),
                    scan_budget_bytes=int(sp.get('scan_budget_bytes') or (16 * 1024 * 1024)),
                    time_budget_ms=int(sp.get('time_budget_ms') or 1500),
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                ), extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

            # GET /items/<item_id>/sheets/<sheet>
            if len(parts) == 8 and sub == 'sheets' and m == 'GET':
                sheet_idx = int(parts[7])
                offset = int((qs.get('offset') or ['0'])[0] or '0')
                limit = int((qs.get('limit') or ['200'])[0] or '200')
                sheet = share_svc.get_shared_item_sheet(
                    token=token,
                    item_id=item_id,
                    sheet_index=sheet_idx,
                    offset=offset,
                    limit=limit,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                )
                return _json_result(200, sheet, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

            # GET /items/<item_id>/poster
            if len(parts) == 7 and sub == 'poster' and m == 'GET':
                ct, raw, etag = share_svc.get_shared_item_poster(
                    token=token,
                    item_id=item_id,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', ct),
                        ('content-length', str(len(raw))),
                        ('etag', etag),
                        ('cache-control', 'private, no-store'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                    ) + _PUBLIC_SHARE_SECURITY_HEADERS,
                    body=raw,
                )

            # GET /items/<item_id>/presentation-scene
            if len(parts) == 7 and sub == 'presentation-scene' and m == 'GET':
                scene = share_svc.get_shared_presentation_scene(
                    token=token,
                    item_id=item_id,
                    visitor_tenant_id=visitor_tenant,
                    visitor_principal_id=visitor_principal,
                    visitor_session_id=visitor_session_id,
                    passcode=passcode_header,
                    passcode_verified=passcode_verified,
                    client_ip=verified_client_ip,
                    user_agent=user_agent,
                )
                return _json_result(200, scene, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)

        return _json_result(404, {'error': 'share-not-found'}, extra_headers=_PUBLIC_SHARE_SECURITY_HEADERS)
    except Exception as exc:
        err = _error_result(exc, head_only=head_only)
        return PreviewHttpResult(
            status_code=err.status_code,
            headers=err.headers + _PUBLIC_SHARE_SECURITY_HEADERS,
            body=err.body,
        )


def _extract_office_access_token(qs: Mapping[str, List[str]], headers: Mapping[str, str]) -> Optional[str]:
    tok = (qs.get('access_token') or [''])[0].strip()
    if tok:
        return tok
    auth = (_header_get(headers, 'Authorization') or '').strip()
    if auth.lower().startswith('bearer '):
        return auth[7:].strip() or None
    return None


def dispatch_office_protocol_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    headers: Mapping[str, str],
    raw_body: bytes,
) -> Optional[PreviewHttpResult]:
    """Dispatch Boundary-4 standard MS-WOPI Host & ONLYOFFICE callback routes.

    Authentication is strictly bound to Veronica-issued short-lived single-file tokens
    (`voff_...`) or HS256 JWTs signed with the tenant's LogicalSecretRegistry key.
    """
    m = method.upper()
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if not is_office_protocol_route(parts):
        return None

    head_only = m == 'HEAD'
    qs = urlparse.parse_qs(path.split('?', 1)[1] if '?' in path else '', keep_blank_values=True)
    mgr = runtime.preview_service.office_sessions

    try:
        # ── Standard MS-WOPI Host: /v1/office/wopi/files/<session_id>[/contents] ──
        if parts[2] == 'wopi' and len(parts) >= 5 and parts[3] == 'files':
            sess_id = parts[4]
            token = _extract_office_access_token(qs, headers)

            # GET /v1/office/wopi/files/<sid> -> CheckFileInfo
            if len(parts) == 5 and m == 'GET':
                info = mgr.wopi_check_file_info(session_id=sess_id, access_token=token)
                return _json_result(200, info)

            # POST /v1/office/wopi/files/<sid> -> LOCK / GET_LOCK / REFRESH_LOCK / UNLOCK / PUT_RELATIVE
            if len(parts) == 5 and m == 'POST':
                override = (_header_get(headers, 'X-WOPI-Override') or '').strip().upper()
                if override == 'PUT_RELATIVE':
                    env_host = os.environ.get('VERONICA_WOPI_HOST_BASE_URL', '').strip() or None
                    status, doc = mgr.wopi_put_relative_file(
                        session_id=sess_id,
                        access_token=token,
                        suggested_target=_header_get(headers, 'X-WOPI-SuggestedTarget'),
                        relative_target=_header_get(headers, 'X-WOPI-RelativeTarget'),
                        raw_bytes=raw_body,
                        wopi_host_base_url=env_host,
                    )
                    return _json_result(status, doc)
                status, resp_hdrs = mgr.wopi_handle_lock_operation(
                    session_id=sess_id,
                    access_token=token,
                    override=override,
                    lock_id=_header_get(headers, 'X-WOPI-Lock'),
                    old_lock_id=_header_get(headers, 'X-WOPI-OldLock'),
                )
                extra = tuple((k.lower(), v) for k, v in resp_hdrs.items())
                return PreviewHttpResult(
                    status_code=status,
                    headers=(
                        ('content-length', '0'),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                    ) + extra,
                    body=b'',
                )

            # GET /v1/office/wopi/files/<sid>/contents -> GetFile
            if len(parts) == 6 and parts[5] == 'contents' and m == 'GET':
                raw, ver, mime = mgr.wopi_get_file(
                    session_id=sess_id,
                    access_token=token,
                    expected_provider='collabora_wopi',
                    engine_channel_secret=_header_get(headers, 'X-Veronica-Office-Engine-Secret'),
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', mime or 'application/octet-stream'),
                        ('content-length', str(len(raw))),
                        ('x-wopi-itemversion', ver),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                    ),
                    body=raw,
                )

            # POST /v1/office/wopi/files/<sid>/contents -> PutFile
            if len(parts) == 6 and parts[5] == 'contents' and m == 'POST':
                status, resp_hdrs, doc = mgr.wopi_put_file(
                    session_id=sess_id,
                    access_token=token,
                    lock_id=_header_get(headers, 'X-WOPI-Lock'),
                    raw_bytes=raw_body,
                )
                extra = tuple((k.lower(), v) for k, v in resp_hdrs.items())
                return _json_result(status, doc, extra_headers=extra)

        # ── ONLYOFFICE Docs: /v1/office/onlyoffice/(files|callback)/<session_id> ──
        if parts[2] == 'onlyoffice' and len(parts) == 5:
            sess_id = parts[4]
            if parts[3] == 'files' and m == 'GET':
                token = _extract_office_access_token(qs, headers)
                raw, ver, mime = mgr.wopi_get_file(
                    session_id=sess_id,
                    access_token=token,
                    expected_provider='onlyoffice',
                    engine_channel_secret=_header_get(headers, 'X-Veronica-Office-Engine-Secret'),
                )
                return PreviewHttpResult(
                    status_code=200,
                    headers=(
                        ('content-type', mime or 'application/octet-stream'),
                        ('content-length', str(len(raw))),
                        ('etag', f'"{ver}"'),
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                    ),
                    body=raw,
                )
            if parts[3] == 'callback' and m == 'POST':
                payload = _parse_json_object(raw_body)
                res = mgr.handle_onlyoffice_callback(
                    session_id=sess_id,
                    auth_header=_header_get(headers, 'Authorization'),
                    payload=payload,
                )
                return _json_result(200, res)

        return _json_result(404, {'error': 'office-protocol-route-not-found'})
    except Exception as exc:
        return _error_result(exc, head_only=head_only)
