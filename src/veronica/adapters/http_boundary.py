"""Framework-free HTTP DTOs and pure-stdlib ASGI 3.0 multi-tenant adapter (CT667).

Implements the standard ASGI 3.0 interface (`http` + `lifespan`) using only Python
standard library primitives so it can be hosted directly by `uvicorn` (Option A2)
without leaking any third-party framework objects into `MultiTenantPlatformRuntime`
or authoritative SQLite stores.

Honesty boundary: adapter hardening does NOT alter formal Gate status (`not_executed`).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import inspect
import json
import os
from pathlib import Path
import queue
import signal
import threading
from typing import Any, Callable, Coroutine, Dict, Iterator, List, Mapping, Optional, Tuple
from urllib import parse as urlparse

from veronica.adapters.control_plane_boundary import (
    ControlPlaneConflictError,
    ControlPlaneNotFoundError,
    TenantArchivedError,
    TenantSuspendedError,
)
from veronica.adapters.ed25519_boundary import (
    Ed25519SignatureAdapter,
    load_ed25519_public_keys_file,
)
from veronica.adapters.postgres_store_boundary import PostgresNonceStore
from veronica.adapters.rbac_boundary import (
    load_platform_admin_policy_file,
    load_rbac_policy_file,
)
from veronica.adapters.llm_provider_boundary import LlmProviderError
from veronica.adapters.sandbox_boundary import SandboxBoundaryError
from veronica.adapters.sandbox_state_store import (
    SandboxOperationFrozenError,
    SandboxStateConflictError,
)
from veronica.adapters.capability_policy_store import CapabilityPolicyConflictError
from veronica.adapters.capability_catalog_store import CapabilityCatalogConflictError
from veronica.adapters.signature_boundary import (
    HmacSignatureAdapter,
    InMemoryNonceStore,
    NonceStorePort,
    SignatureVerificationError,
    SignatureVerifierPort,
    SqliteNonceStore,
)
from veronica.multi_process_topology import (
    PREVIOUS_SECRET_ENV_VAR,
    SECRET_ENV_VAR,
    InterserviceAuthVerifier,
    extract_v2_signing_context,
    normalize_unique_headers,
)
from veronica.computer_replay import parse_http_byte_range, stream_file_range
from veronica.preview_http_router import (
    VerifiedSigV2Context,
    detect_sig_v2_scheme,
    dispatch_office_protocol_http_request,
    dispatch_preview_http_request,
    dispatch_public_share_http_request,
    is_office_protocol_route,
    is_preview_or_storage_route,
    is_public_share_route,
    preview_extra_signed_headers,
    preview_max_body_bytes,
)
from veronica.project_http_router import (
    dispatch_project_http_request,
    is_project_route,
    project_max_body_bytes,
)
from veronica.tenant_runtime import (
    AGENT_POSTGRES_DSN_ENV_VAR,
    MAX_BODY_BYTES,
    POSTGRES_DSN_ENV_VAR,
    PROMETHEUS_CONTENT_TYPE,
    MultiTenantPlatformRuntime,
    TooManyStreamsError,
    WorkOrderMetadataCorruptedError,
    WorkOrderNotFoundError,
    _MultiTenantMetrics,
    build_openapi_schema,
    dispatch_platform_request,
    is_v2_required_route,
    artifact_route,
    upload_route,
    artifact_response,
    render_prometheus_metrics,
)
from veronica.workbench_ui import (
    WORKBENCH_CONTENT_TYPE,
    WORKBENCH_SECURITY_HEADERS,
    render_workbench_html,
)


DEFAULT_MAX_BODY_BYTES = MAX_BODY_BYTES


class MaxRequestBodyExceededError(ValueError):
    """Raised when an incoming HTTP body exceeds the configured byte limit (HTTP 413)."""


class _ClientDisconnectedError(Exception):
    """Internal signal raised when an ASGI client disconnects mid-request body."""


class _CaseInsensitiveHeaders(Mapping[str, str]):
    """Read-only case-insensitive view over normalized `(name, value)` header pairs."""

    def __init__(self, pairs: Tuple[Tuple[str, str], ...]) -> None:
        self._pairs = tuple(pairs)
        self._map = {}
        for k, v in pairs:
            self._map[k.lower()] = v

    def raw_items(self) -> Tuple[Tuple[str, str], ...]:
        return self._pairs

    def __getitem__(self, key: str) -> str:
        return self._map[key.lower()]

    def __iter__(self) -> Iterator[str]:
        return iter(self._map)

    def __len__(self) -> int:
        return len(self._map)

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        return self._map.get(key.lower(), default)


@dataclass(frozen=True)
class HttpAdapterRequest:
    """Immutable, framework-free normalized HTTP request."""

    method: str
    path: str
    headers: Tuple[Tuple[str, str], ...] = ()
    body: bytes = b''

    def header_map(self) -> Mapping[str, str]:
        return _CaseInsensitiveHeaders(self.headers)


def _accepts_kwarg(fn: object, kw: str) -> bool:
    try:
        params = inspect.signature(fn).parameters  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    return kw in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())


@dataclass(frozen=True)
class HttpAdapterResponse:
    """Immutable, framework-free normalized HTTP response."""

    status_code: int
    headers: Tuple[Tuple[str, str], ...]
    body: bytes
    _stream_factory: Optional[Callable[[threading.Event], Tuple[bytes, Iterator[bytes]]]] = None
    _file_range: Optional[Tuple[str, int, int]] = None
    _range_stream: Optional[Any] = None

    @classmethod
    def json_response(
        cls,
        status_code: int,
        payload: dict,
        *,
        extra_headers: Tuple[Tuple[str, str], ...] = (),
    ) -> 'HttpAdapterResponse':
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode('utf-8')
        return cls(
            status_code=status_code,
            headers=(
                ('content-type', 'application/json; charset=utf-8'),
                ('content-length', str(len(raw))),
            ) + tuple(extra_headers),
            body=raw,
        )

    @classmethod
    def sse_stream_response(
        cls,
        stream_factory: Callable[[threading.Event], Tuple[bytes, Iterator[bytes]]],
    ) -> 'HttpAdapterResponse':
        return cls(
            status_code=200,
            headers=(
                ('content-type', 'text/event-stream; charset=utf-8'),
                ('cache-control', 'no-cache'),
                ('x-accel-buffering', 'no'),
            ),
            body=b'',
            _stream_factory=stream_factory,
        )

    @classmethod
    def text_response(
        cls,
        status_code: int,
        text: str,
        content_type: str = PROMETHEUS_CONTENT_TYPE,
        extra_headers: Tuple[Tuple[str, str], ...] = (),
    ) -> 'HttpAdapterResponse':
        raw = text.encode('utf-8')
        return cls(
            status_code=status_code,
            headers=(
                ('content-type', content_type),
                ('content-length', str(len(raw))),
            ) + tuple(extra_headers),
            body=raw,
        )

    @classmethod
    def bytes_response(
        cls,
        status_code: int,
        raw: bytes,
        content_type: str,
        *,
        extra_headers: Tuple[Tuple[str, str], ...] = (),
    ) -> 'HttpAdapterResponse':
        return cls(
            status_code=status_code,
            headers=(
                ('content-type', content_type),
                ('content-length', str(len(raw))),
            ) + tuple(extra_headers),
            body=raw,
        )

    @classmethod
    def file_range_response(
        cls,
        status_code: int,
        abs_path: str,
        start: int,
        end: int,
        *,
        headers: Tuple[Tuple[str, str], ...],
        head_only: bool = False,
    ) -> 'HttpAdapterResponse':
        return cls(
            status_code=status_code,
            headers=headers,
            body=b'',
            _file_range=None if head_only else (abs_path, start, end),
        )

    @classmethod
    def empty_response(
        cls,
        status_code: int,
        *,
        extra_headers: Tuple[Tuple[str, str], ...] = (),
    ) -> 'HttpAdapterResponse':
        return cls(
            status_code=status_code,
            headers=(('content-length', '0'),) + tuple(extra_headers),
            body=b'',
        )


def _decode_asgi_headers(raw_headers: Any) -> Tuple[Tuple[str, str], ...]:
    pairs = []
    for item in raw_headers or ():
        name_b, val_b = item
        name = name_b.decode('latin-1').lower() if isinstance(name_b, (bytes, bytearray)) else str(name_b).lower()
        val = val_b.decode('latin-1') if isinstance(val_b, (bytes, bytearray)) else str(val_b)
        pairs.append((name, val))
    return tuple(pairs)


def _reconstruct_raw_path(scope: Mapping[str, Any]) -> str:
    raw_path_bytes = scope.get('raw_path')
    if isinstance(raw_path_bytes, (bytes, bytearray)) and raw_path_bytes:
        path = raw_path_bytes.split(b'?', 1)[0].decode('latin-1')
    else:
        path = str(scope.get('path', '/')).replace('?', '%3F').replace('#', '%23')
    qs_raw = scope.get('query_string', b'')
    if isinstance(qs_raw, (bytes, bytearray)):
        qs = qs_raw.decode('latin-1')
    else:
        qs = str(qs_raw or '')
    return f'{path}?{qs}' if qs else path


class MultiTenantAsgiAdapter:
    """Pure-stdlib ASGI 3.0 adapter wrapping `MultiTenantPlatformRuntime`."""

    def __init__(
        self,
        runtime: MultiTenantPlatformRuntime,
        *,
        signature_verifier: Optional[SignatureVerifierPort] = None,
        max_body_bytes: int = DEFAULT_MAX_BODY_BYTES,
        stream_queue_maxsize: int = 64,
        stream_send_timeout: float = 15.0,
        ws_allowed_origins: Optional[Tuple[str, ...]] = None,
        ws_max_message_bytes: int = 65536,
        ws_idle_timeout: float = 60.0,
        ws_max_connections: int = 64,
    ) -> None:
        if type(max_body_bytes) is not int or max_body_bytes <= 0:
            raise ValueError('asgi-invalid-max-body-bytes')
        self._runtime = runtime
        self._signature_verifier = signature_verifier
        self._max_body_bytes = max_body_bytes
        self._stream_queue_maxsize = max(2, int(stream_queue_maxsize))
        self._stream_send_timeout = max(0.05, float(stream_send_timeout))
        self._ws_allowed_origins: Optional[Tuple[str, ...]] = (
            tuple(o.strip().lower() for o in ws_allowed_origins if o and o.strip())
            if ws_allowed_origins is not None
            else None
        )
        self._ws_max_message_bytes = max(1024, int(ws_max_message_bytes))
        self._ws_idle_timeout = max(0.2, float(ws_idle_timeout))
        self._ws_max_connections = max(1, int(ws_max_connections))
        self._ws_lock = threading.Lock()
        self._ws_active_connections = 0
        self._metrics = _MultiTenantMetrics()

    def _verify_signature(
        self,
        req: HttpAdapterRequest,
        headers: Mapping[str, str],
        raw_body: bytes,
        *,
        bind_caller_headers: bool = True,
        force_v2: bool = False,
        require_verifier: bool = False,
    ) -> Optional[VerifiedSigV2Context]:
        base_extra = ('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id') if bind_caller_headers else ()
        preview_extra = preview_extra_signed_headers(req.path, headers)
        extra = tuple(dict.fromkeys(base_extra + preview_extra))
        normalize_unique_headers(req.headers, extra_single_names=extra, err_cls=SignatureVerificationError)
        if self._signature_verifier is None:
            if require_verifier:
                raise SignatureVerificationError('public-share-signature-verifier-required')
            return None
        require_v2 = force_v2 or is_v2_required_route(req.method, req.path, raw_body)
        sig_ver, bound_map, _ = extract_v2_signing_context(
            req.headers,
            extra_signed_headers=extra,
            require_v2=require_v2,
            err_cls=SignatureVerificationError,
        )
        verify_fn = self._signature_verifier.verify_request
        if _accepts_kwarg(verify_fn, 'require_v2'):
            verify_fn(
                req.method.upper(),
                req.path,
                headers,
                raw_body,
                extra_signed_headers=extra,
                require_v2=require_v2,
            )
        else:
            if require_v2:
                raise SignatureVerificationError('auth-verifier-v2-unsupported')
            verify_fn(
                req.method.upper(),
                req.path,
                headers,
                raw_body,
                extra_signed_headers=extra,
            )
        if sig_ver == '2':
            scheme = detect_sig_v2_scheme(self._signature_verifier)
            return VerifiedSigV2Context(scheme=scheme, bound_headers=frozenset(bound_map.keys()))
        return None

    def _verify_platform_request(
        self,
        req: HttpAdapterRequest,
        headers: Mapping[str, str],
        raw_body: bytes,
    ) -> str:
        extra = ('X-Veronica-Principal-Id',)
        normalize_unique_headers(req.headers, extra_single_names=extra, err_cls=SignatureVerificationError)
        if self._signature_verifier is None:
            raise SignatureVerificationError('platform-signature-required')
        extract_v2_signing_context(
            req.headers,
            extra_signed_headers=extra,
            require_v2=True,
            err_cls=SignatureVerificationError,
        )
        verify_fn = self._signature_verifier.verify_request
        if _accepts_kwarg(verify_fn, 'require_v2'):
            verify_fn(
                req.method.upper(),
                req.path,
                headers,
                raw_body,
                extra_signed_headers=extra,
                require_v2=True,
            )
        else:
            raise SignatureVerificationError('auth-verifier-v2-unsupported')
        c_principal = headers.get('X-Veronica-Principal-Id')
        if not c_principal:
            raise SignatureVerificationError('auth-principal-header-missing')
        return c_principal

    @staticmethod
    def _exception_to_error_response(exc: Exception) -> HttpAdapterResponse:
        if isinstance(exc, TooManyStreamsError):
            return HttpAdapterResponse.json_response(429, {'error': str(exc)})
        if isinstance(exc, SignatureVerificationError):
            return HttpAdapterResponse.json_response(401, {'error': str(exc)})
        if isinstance(exc, TenantSuspendedError):
            return HttpAdapterResponse.json_response(423, {'error': str(exc)})
        if isinstance(exc, TenantArchivedError):
            return HttpAdapterResponse.json_response(410, {'error': str(exc)})
        if isinstance(exc, PermissionError):
            return HttpAdapterResponse.json_response(403, {'error': str(exc)})
        if isinstance(exc, (WorkOrderNotFoundError, ControlPlaneNotFoundError, FileNotFoundError)):
            return HttpAdapterResponse.json_response(404, {'error': str(exc)})
        if isinstance(exc, ControlPlaneConflictError):
            return HttpAdapterResponse.json_response(409, {'error': str(exc)})
        if isinstance(exc, SandboxOperationFrozenError):
            return HttpAdapterResponse.json_response(
                409,
                {
                    'error': exc.code,
                    'blocking_operation_id': exc.blocking_operation_id,
                    'detail': exc.detail,
                },
            )
        if isinstance(exc, SandboxStateConflictError):
            return HttpAdapterResponse.json_response(409, {'error': exc.code, 'detail': exc.detail})
        if isinstance(exc, CapabilityPolicyConflictError):
            return HttpAdapterResponse.json_response(409, {'error': exc.code, 'detail': exc.detail})
        if isinstance(exc, CapabilityCatalogConflictError):
            return HttpAdapterResponse.json_response(409, {'error': exc.code, 'detail': exc.detail})
        if isinstance(exc, ValueError):
            msg = str(exc)
            if 'agent-session-cas-conflict' in msg or msg in ('upload-request-conflict', 'upload-chunk-conflict'):
                return HttpAdapterResponse.json_response(409, {'error': msg})
            if msg.startswith('agent-run-not-found:'):
                return HttpAdapterResponse.json_response(404, {'error': msg})
            return HttpAdapterResponse.json_response(400, {'error': msg})
        if isinstance(exc, LlmProviderError):
            return HttpAdapterResponse.json_response(502, {'error': str(exc)})
        if isinstance(exc, SandboxBoundaryError):
            sc = max(400, min(599, exc.status_code))
            return HttpAdapterResponse.json_response(sc, {'error': exc.error_code, 'detail': exc.detail})
        if isinstance(exc, RuntimeError) and str(exc) == 'multitenant-runtime-closed':
            return HttpAdapterResponse.json_response(503, {'error': 'multitenant-runtime-closed'})
        if isinstance(exc, WorkOrderMetadataCorruptedError):
            return HttpAdapterResponse.json_response(500, {'error': str(exc)})
        return HttpAdapterResponse.json_response(500, {'error': f'internal-error:{type(exc).__name__}'})

    @staticmethod
    def _is_lifecycle_exempt_path(path_only: str) -> bool:
        return path_only in ('/health', '/ready', '/openapi.json', '/ui', '/ui/', '/metrics')

    @staticmethod
    def _require_caller_headers(headers: Mapping[str, str]) -> Tuple[str, str]:
        c_tenant = headers.get('X-Veronica-Tenant-Id')
        c_principal = headers.get('X-Veronica-Principal-Id')
        if not c_tenant or not c_principal:
            raise SignatureVerificationError('auth-tenant-headers-missing')
        return c_tenant, c_principal

    def handle_request(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        """Synchronously dispatch a normalized `HttpAdapterRequest` to the runtime."""
        resp = self._dispatch_request(req, allow_streaming=False)
        self._metrics.record_response(resp.status_code)
        return resp

    def _dispatch_request(self, req: HttpAdapterRequest, *, allow_streaming: bool) -> HttpAdapterResponse:
        path_only = req.path.split('?', 1)[0]
        lease_fn = getattr(self._runtime, '_lease_operation', None)
        if self._is_lifecycle_exempt_path(path_only) or not callable(lease_fn):
            return self._dispatch_request_inner(req, allow_streaming=allow_streaming)
        try:
            with lease_fn():
                return self._dispatch_request_inner(req, allow_streaming=allow_streaming)
        except RuntimeError as exc:
            if str(exc) == 'multitenant-runtime-closed':
                if req.method.upper() == 'HEAD':
                    return HttpAdapterResponse.empty_response(503)
                return HttpAdapterResponse.json_response(503, {'error': 'multitenant-runtime-closed'})
            raise

    def _dispatch_request_inner(self, req: HttpAdapterRequest, *, allow_streaming: bool) -> HttpAdapterResponse:
        method = req.method.upper()
        path_only = req.path.split('?', 1)[0]
        parts = [p for p in path_only.split('/') if p]
        if is_office_protocol_route(parts):
            res = dispatch_office_protocol_http_request(
                self._runtime,
                method=method,
                path=req.path,
                headers=req.header_map(),
                raw_body=req.body,
            )
            if res is not None:
                return HttpAdapterResponse(
                    status_code=res.status_code,
                    headers=res.headers,
                    body=b'' if method == 'HEAD' else res.body,
                )
        if is_public_share_route(parts):
            headers = req.header_map()
            try:
                verified_sig_v2 = self._verify_signature(
                    req, headers, req.body, bind_caller_headers=False, force_v2=True, require_verifier=True
                )
            except Exception as exc:
                err_resp = self._exception_to_error_response(exc)
                return HttpAdapterResponse.empty_response(err_resp.status_code) if method == 'HEAD' else err_resp
            res = dispatch_public_share_http_request(
                self._runtime,
                method=method,
                path=req.path,
                headers=headers,
                raw_body=req.body,
                verified_sig_v2=verified_sig_v2,
            )
            if res is not None:
                if res.stream is not None and method != 'HEAD':
                    if not allow_streaming:
                        max_buf = 8 * 1024 * 1024
                        buf = bytearray()
                        try:
                            if res.stream.chunks is not None:
                                for piece in res.stream.chunks:
                                    buf.extend(piece)
                                    if len(buf) > max_buf:
                                        return HttpAdapterResponse.json_response(413, {'error': 'non-streaming-response-too-large'})
                            collected = bytes(buf)
                        finally:
                            res.stream.close()
                        return HttpAdapterResponse(
                            status_code=res.status_code,
                            headers=res.headers,
                            body=collected,
                        )
                    return HttpAdapterResponse(
                        status_code=res.status_code,
                        headers=res.headers,
                        body=b'',
                        _range_stream=res.stream,
                    )
                if res.stream is not None:
                    res.stream.close()
                return HttpAdapterResponse(
                    status_code=res.status_code,
                    headers=res.headers,
                    body=b'' if method == 'HEAD' else res.body,
                )
        if is_project_route(parts):
            headers = req.header_map()
            try:
                self._verify_signature(req, headers, req.body, force_v2=True)
                c_tenant, c_principal = self._require_caller_headers(headers)
                status_code, payload_dict = dispatch_project_http_request(
                    self._runtime,
                    method=method,
                    path=req.path,
                    raw_body=req.body,
                    caller_tenant=c_tenant,
                    caller_principal=c_principal,
                )
            except Exception as exc:
                err_resp = self._exception_to_error_response(exc)
                return HttpAdapterResponse.empty_response(err_resp.status_code) if method == 'HEAD' else err_resp
            if method == 'HEAD':
                return HttpAdapterResponse.empty_response(status_code)
            return HttpAdapterResponse.json_response(status_code, payload_dict)
        if is_preview_or_storage_route(parts):
            headers = req.header_map()
            try:
                self._verify_signature(req, headers, req.body, force_v2=True)
                c_tenant, c_principal = self._require_caller_headers(headers)
            except Exception as exc:
                err_resp = self._exception_to_error_response(exc)
                return HttpAdapterResponse.empty_response(err_resp.status_code) if method == 'HEAD' else err_resp
            res = dispatch_preview_http_request(
                self._runtime,
                method=method,
                path=req.path,
                headers=headers,
                raw_body=req.body,
                caller_tenant=c_tenant,
                caller_principal=c_principal,
            )
            if res is not None:
                if res.stream is not None and method != 'HEAD':
                    if not allow_streaming:
                        max_buf = 8 * 1024 * 1024
                        buf = bytearray()
                        try:
                            if res.stream.chunks is not None:
                                for piece in res.stream.chunks:
                                    buf.extend(piece)
                                    if len(buf) > max_buf:
                                        return HttpAdapterResponse.json_response(413, {'error': 'non-streaming-response-too-large'})
                            collected = bytes(buf)
                        finally:
                            res.stream.close()
                        return HttpAdapterResponse(
                            status_code=res.status_code,
                            headers=res.headers,
                            body=collected,
                        )
                    return HttpAdapterResponse(
                        status_code=res.status_code,
                        headers=res.headers,
                        body=b'',
                        _range_stream=res.stream,
                    )
                if res.stream is not None:
                    res.stream.close()
                return HttpAdapterResponse(
                    status_code=res.status_code,
                    headers=res.headers,
                    body=b'' if method == 'HEAD' else res.body,
                )
        if method == 'GET':
            return self._handle_get(req)
        if method == 'HEAD':
            return self._handle_head(req)
        if method == 'POST':
            return self._handle_post(req, allow_streaming=allow_streaming)
        if method in ('PATCH', 'PUT'):
            path_only = req.path.split('?', 1)[0]
            if method == 'PUT' and not path_only.startswith('/v1/platform/'):
                return self._handle_tenant_put(req)
            return self._handle_platform_mutation(req)
        if method == 'DELETE':
            return self._handle_delete(req)
        return HttpAdapterResponse.json_response(405, {'error': 'method-not-allowed', 'method': method})

    def _handle_tenant_put(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        path_only = req.path.split('?', 1)[0]
        parts = [p for p in path_only.split('/') if p]
        is_interaction_put = (
            len(parts) == 5
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'sandbox'
            and parts[4] == 'interaction-policy'
        )
        if not is_interaction_put:
            return HttpAdapterResponse.json_response(405, {'error': 'method-not-allowed', 'method': 'PUT'})
        if len(req.body) > self._max_body_bytes:
            return HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
        headers = req.header_map()
        try:
            self._verify_signature(req, headers, req.body)
            c_tenant, c_principal = self._require_caller_headers(headers)
            payload: dict = {}
            if req.body:
                try:
                    parsed = json.loads(req.body.decode('utf-8'))
                except Exception as exc:
                    raise ValueError('invalid-json-body') from exc
                if not isinstance(parsed, dict):
                    raise ValueError('json-body-must-be-object')
                payload = parsed
            qs = urlparse.parse_qs(
                req.path.split('?', 1)[1] if '?' in req.path else '',
                keep_blank_values=True,
            )
            app_vals = qs.get('app_id')
            q_app_id = None
            if app_vals is not None:
                if len(app_vals) != 1 or not app_vals[0].strip():
                    raise ValueError('sandbox-interaction-invalid-app-id')
                q_app_id = app_vals[0].strip()
            res = self._runtime.put_tenant_sandbox_interaction_policy(
                c_tenant, c_principal, parts[2], payload, query_app_id=q_app_id,
            )
            return HttpAdapterResponse.json_response(200, res)
        except Exception as exc:
            return self._exception_to_error_response(exc)

    def _handle_platform_mutation(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        path_only = req.path.split('?', 1)[0]
        if not path_only.startswith('/v1/platform/'):
            return HttpAdapterResponse.json_response(405, {'error': 'method-not-allowed', 'method': req.method.upper()})
        if len(req.body) > self._max_body_bytes:
            return HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
        headers = req.header_map()
        try:
            actor = self._verify_platform_request(req, headers, req.body)
            payload: dict = {}
            if req.body:
                try:
                    parsed = json.loads(req.body.decode('utf-8'))
                except Exception as exc:
                    raise ValueError('invalid-json-body') from exc
                if not isinstance(parsed, dict):
                    raise ValueError('json-body-must-be-object')
                payload = parsed
            plat = dispatch_platform_request(self._runtime, req.method.upper(), req.path, actor, payload)
            if plat is not None:
                return HttpAdapterResponse.json_response(plat[0], plat[1])
            return HttpAdapterResponse.json_response(404, {'error': 'not-found', 'path': req.path})
        except Exception as exc:
            return self._exception_to_error_response(exc)

    def _serve_computer_recording_video(
        self,
        req: HttpAdapterRequest,
        headers: Mapping[str, str],
        tenant_id: str,
        session_id: str,
        recording_id: str,
        *,
        head_only: bool = False,
    ) -> HttpAdapterResponse:
        self._verify_signature(req, headers, b'')
        c_tenant, c_principal = self._require_caller_headers(headers)
        try:
            total_size, meta, abs_path = self._runtime.head_session_computer_recording_video(
                c_tenant, c_principal, tenant_id, session_id, recording_id
            )
        except (KeyError, FileNotFoundError):
            return (
                HttpAdapterResponse.empty_response(404)
                if head_only
                else HttpAdapterResponse.json_response(404, {'error': 'computer-recording-not-found'})
            )
        except ValueError as exc:
            return (
                HttpAdapterResponse.empty_response(409)
                if head_only
                else HttpAdapterResponse.json_response(409, {'error': str(exc)})
            )
        safe_sha = str(meta.get('sha256') or '').strip().lower()
        raw_etag = str(meta.get('etag') or '').strip()
        etag = raw_etag if raw_etag else (f'"{safe_sha[:32]}"' if safe_sha and safe_sha.isalnum() else '')
        if head_only:
            kind, r_start, r_end = ('full', 0, max(0, total_size - 1))
        else:
            kind, r_start, r_end = parse_http_byte_range(
                headers.get('Range'),
                total_size,
                if_range=headers.get('If-Range'),
                etag=etag,
            )
        if kind == 'unsatisfiable':
            return HttpAdapterResponse.empty_response(
                416,
                extra_headers=(('content-range', f'bytes */{total_size}'),),
            )
        length = total_size if head_only else max(0, (r_end - r_start) + 1)
        resp_headers: List[Tuple[str, str]] = [
            ('content-type', 'video/webm'),
            ('accept-ranges', 'bytes'),
            ('content-length', str(length)),
            ('cache-control', 'private, no-store'),
            ('content-disposition', 'inline'),
            ('x-content-type-options', 'nosniff'),
        ]
        if kind == 'partial':
            resp_headers.append(('content-range', f'bytes {r_start}-{r_end}/{total_size}'))
        if etag:
            resp_headers.append(('etag', etag))
        status_code = 206 if kind == 'partial' else 200
        if head_only:
            return HttpAdapterResponse(
                status_code=status_code,
                headers=tuple(resp_headers),
                body=b'',
            )
        if abs_path is not None:
            return HttpAdapterResponse.file_range_response(
                status_code,
                abs_path,
                r_start,
                r_end,
                headers=tuple(resp_headers),
                head_only=False,
            )
        chunk_iter = self._runtime.open_session_computer_recording_video_range(
            c_tenant,
            c_principal,
            tenant_id,
            session_id,
            recording_id,
            start=r_start,
            end=r_end,
            local_abs_path=None,
        )

        class _RecordingBlobRangeStream:
            def __init__(self, it: Iterator[bytes]) -> None:
                self.chunks: Optional[Iterator[bytes]] = it

            def close(self) -> None:
                it = self.chunks
                if it is not None and hasattr(it, 'close'):
                    try:
                        it.close()
                    except Exception:
                        pass

        return HttpAdapterResponse(
            status_code=status_code,
            headers=tuple(resp_headers),
            body=b'',
            _range_stream=_RecordingBlobRangeStream(chunk_iter),
        )

    def _handle_head(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        headers = req.header_map()
        path_only = req.path.split('?', 1)[0]
        parts = [p for p in path_only.split('/') if p]
        try:
            if (
                len(parts) == 10
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'recordings'
                and parts[9] == 'video'
            ):
                return self._serve_computer_recording_video(
                    req, headers, parts[2], parts[5], parts[8], head_only=True
                )
            return HttpAdapterResponse.empty_response(405)
        except Exception as exc:
            err_resp = self._exception_to_error_response(exc)
            # RFC 9110 §9.3.2: HEAD responses MUST NOT include a response body
            return HttpAdapterResponse.empty_response(err_resp.status_code)

    def _handle_get(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        headers = req.header_map()
        path_only = req.path.split('?', 1)[0]
        try:
            if path_only.startswith('/v1/platform/'):
                actor = self._verify_platform_request(req, headers, b'')
                plat = dispatch_platform_request(self._runtime, 'GET', req.path, actor)
                if plat is not None:
                    return HttpAdapterResponse.json_response(plat[0], plat[1])
                return HttpAdapterResponse.json_response(404, {'error': 'not-found', 'path': req.path})
            if path_only == '/health':
                return HttpAdapterResponse.json_response(200, self._runtime.health())
            if path_only == '/ready':
                is_ready, body = self._runtime.readiness()
                return HttpAdapterResponse.json_response(200 if is_ready else 503, body)
            if path_only == '/openapi.json':
                return HttpAdapterResponse.json_response(200, build_openapi_schema())
            if path_only in ('/ui', '/ui/'):
                return HttpAdapterResponse.text_response(
                    200,
                    render_workbench_html(),
                    content_type=WORKBENCH_CONTENT_TYPE,
                    extra_headers=WORKBENCH_SECURITY_HEADERS,
                )
            if req.path in ('/metrics', '/metrics?format=prometheus'):
                self._verify_signature(req, headers, b'', bind_caller_headers=False)
                snap = self._metrics.snapshot(self._runtime, hmac_required=(self._signature_verifier is not None))
                accept = (headers.get('Accept') or '').lower()
                if req.path == '/metrics?format=prometheus' or 'text/plain' in accept:
                    return HttpAdapterResponse.text_response(200, render_prometheus_metrics(snap))
                return HttpAdapterResponse.json_response(200, snap)
            parts = [p for p in path_only.split('/') if p]
            if artifact_route(parts):
                if self._signature_verifier is None:
                    raise SignatureVerificationError('artifact-signature-required')
                self._verify_signature(req, headers, b'', force_v2=True)
                result, extra = artifact_response(self._runtime, *self._require_caller_headers(headers), parts)
                if isinstance(result, bytes):
                    return HttpAdapterResponse.bytes_response(200, result, 'application/octet-stream', extra_headers=extra)
                return HttpAdapterResponse.json_response(200, result, extra_headers=extra)
            if len(parts) == 4 and parts[0] == 'v1' and parts[1] == 'tenants' and parts[3] == 'workorders':
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_work_orders(c_tenant, c_principal, parts[2]),
                )
            if len(parts) == 4 and parts[0] == 'v1' and parts[1] == 'tenants' and parts[3] == 'modules':
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_modules(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'modules'
                and parts[4] == 'audit'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                snap = self._runtime.get_module_audit_snapshot(c_tenant, c_principal, parts[2])
                self._metrics.record_audit_snapshot()
                return HttpAdapterResponse.json_response(200, snap)
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'rbac'
                and parts[4] == 'whoami'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.rbac_whoami(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'grants'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_agent_grants(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_agent_sessions(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'connections'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_tenant_sandbox_connections(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'interaction-policy'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(
                    req.path.split('?', 1)[1] if '?' in req.path else '',
                    keep_blank_values=True,
                )
                app_vals = qs.get('app_id')
                q_app_id = None
                if app_vals is not None:
                    if len(app_vals) != 1 or not app_vals[0].strip():
                        raise ValueError('sandbox-interaction-invalid-app-id')
                    q_app_id = app_vals[0].strip()
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_tenant_sandbox_interaction_policy(
                        c_tenant, c_principal, parts[2], app_id=q_app_id,
                    ),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'secrets'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_tenant_sandbox_secrets(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'operations'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_session_sandbox_operations(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 4
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'applications'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_tenant_applications(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'capabilities'
                and parts[4] == 'catalog'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(
                    req.path.split('?', 1)[1] if '?' in req.path else '',
                    keep_blank_values=True,
                )
                app_vals = qs.get('app_id')
                if app_vals is not None:
                    if len(app_vals) != 1 or not app_vals[0].strip():
                        raise ValueError('capability-policy-invalid-identifier:app_id')
                    app_id_q: Optional[str] = app_vals[0]
                else:
                    app_id_q = None
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_tenant_capabilities_catalog(c_tenant, c_principal, parts[2], app_id=app_id_q),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'capabilities'
                and parts[4] == 'definitions'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(
                    req.path.split('?', 1)[1] if '?' in req.path else '',
                    keep_blank_values=True,
                )
                kind_vals = qs.get('kind')
                if kind_vals is not None:
                    if len(kind_vals) != 1 or not kind_vals[0].strip():
                        raise ValueError('capability-catalog-invalid-kind')
                    kind_q: Optional[str] = kind_vals[0].strip()
                else:
                    kind_q = None
                inc_raw = (qs.get('include_archived') or ['false'])[0].strip().lower()
                include_archived = inc_raw in ('1', 'true', 'yes')
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_tenant_capability_definitions(
                        c_tenant, c_principal, parts[2], kind=kind_q, include_archived=include_archived,
                    ),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'capabilities'
                and parts[4] == 'definitions'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_tenant_capability_definition(c_tenant, c_principal, parts[2], parts[5], parts[6]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'capabilities'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_tenant_sandbox_capabilities(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'plan'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_agent_session_plan(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'context'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(req.path.split('?', 1)[1] if '?' in req.path else '')
                q_model = qs.get('model', [''])[0].strip() or None
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_agent_session_context(c_tenant, c_principal, parts[2], parts[5], model=q_model),
                )
            if (
                len(parts) == 9
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'files'
                and parts[8] == 'content'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(req.path.split('?', 1)[1] if '?' in req.path else '')
                fpath = qs.get('path', [''])[0]
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.read_session_sandbox_file(c_tenant, c_principal, parts[2], parts[5], path=fpath),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'files'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(req.path.split('?', 1)[1] if '?' in req.path else '')
                fpath = qs.get('path', ['/mnt/user-data/workspace'])[0]
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_session_sandbox_files(c_tenant, c_principal, parts[2], parts[5], path=fpath),
                )
            if (
                len(parts) == 9
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'assets'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                raw_img, ct, meta = self._runtime.read_session_computer_asset(
                    c_tenant, c_principal, parts[2], parts[5], parts[8]
                )
                return HttpAdapterResponse.bytes_response(
                    200,
                    raw_img,
                    ct,
                    extra_headers=(
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                        ('x-veronica-asset-sha256', str(meta.get('sha256') or '')),
                    ),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'replay'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_session_computer_replay(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 10
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'recordings'
                and parts[9] == 'video'
            ):
                return self._serve_computer_recording_video(
                    req, headers, parts[2], parts[5], parts[8], head_only=False
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'timeline'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(req.path.split('?', 1)[1] if '?' in req.path else '')
                try:
                    after_seq = int(qs.get('after_seq', ['0'])[0])
                    limit_val = int(qs.get('limit', ['200'])[0])
                except ValueError:
                    return HttpAdapterResponse.json_response(400, {'error': 'computer-timeline-invalid-query-params'})
                q_text = qs.get('q', [''])[0] or None
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_session_computer_timeline(
                        c_tenant,
                        c_principal,
                        parts[2],
                        parts[5],
                        after_seq=after_seq,
                        limit=limit_val,
                        query=q_text,
                    ),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_session_computer(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_session_sandbox(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'tree'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_agent_session_tree(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_agent_session(c_tenant, c_principal, parts[2], parts[5]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'audit'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                snap = self._runtime.get_agent_audit_snapshot(c_tenant, c_principal, parts[2])
                self._metrics.record_audit_snapshot()
                return HttpAdapterResponse.json_response(200, snap)
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'openai'
                and parts[4] == 'v1'
                and parts[5] == 'models'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_openai_models(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'routing'
                and parts[4] == 'catalog'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_tenant_routing_catalog(c_tenant, c_principal, parts[2]),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'routing'
                and parts[4] == 'decisions'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(req.path.split('?', 1)[1] if '?' in req.path else '')
                raw_lim = qs.get('limit', [None])[0]
                lim_val = 50
                if raw_lim is not None:
                    try:
                        lim_val = int(raw_lim)
                    except ValueError as exc:
                        raise ValueError('control-plane-routing-decision-invalid-limit') from exc
                outcome_f = qs.get('outcome', [None])[0]
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.list_tenant_routing_decisions(
                        c_tenant,
                        c_principal,
                        parts[2],
                        outcome=outcome_f,
                        limit=lim_val,
                    ),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'routing'
                and parts[4] == 'analytics'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                qs = urlparse.parse_qs(req.path.split('?', 1)[1] if '?' in req.path else '')
                raw_wh = qs.get('window_hours', [None])[0]
                wh_val: Optional[int] = None
                if raw_wh is not None:
                    try:
                        wh_val = int(raw_wh)
                    except ValueError as exc:
                        raise ValueError('control-plane-analytics-invalid-window-hours') from exc
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_tenant_routing_analytics(
                        c_tenant,
                        c_principal,
                        parts[2],
                        window_hours=wh_val,
                    ),
                )
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'workorders'
                and parts[5] == 'observation'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.get_observation(c_tenant, c_principal, parts[2], parts[4]),
                )
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'workorders'
                and parts[5] == 'audit'
            ):
                self._verify_signature(req, headers, b'')
                c_tenant, c_principal = self._require_caller_headers(headers)
                snap = self._runtime.get_audit_snapshot(c_tenant, c_principal, parts[2], parts[4])
                self._metrics.record_audit_snapshot()
                return HttpAdapterResponse.json_response(200, snap)
            return HttpAdapterResponse.json_response(404, {'error': 'not-found', 'path': req.path})
        except Exception as exc:
            return self._exception_to_error_response(exc)

    def _handle_post(self, req: HttpAdapterRequest, *, allow_streaming: bool = False) -> HttpAdapterResponse:
        if len(req.body) > self._max_body_bytes:
            return HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
        path_only = req.path.split('?', 1)[0]
        if path_only.startswith('/v1/platform/'):
            return self._handle_platform_mutation(req)
        headers = req.header_map()
        try:
            self._verify_signature(req, headers, req.body)
        except SignatureVerificationError as exc:
            return HttpAdapterResponse.json_response(401, {'error': str(exc)})

        payload: dict = {}
        if req.body:
            try:
                parsed = json.loads(req.body.decode('utf-8'))
            except Exception:
                return HttpAdapterResponse.json_response(400, {'error': 'invalid-json-body'})
            if not isinstance(parsed, dict):
                return HttpAdapterResponse.json_response(400, {'error': 'json-body-must-be-object'})
            payload = parsed

        try:
            parts = [p for p in path_only.split('/') if p]
            if upload_route(parts):
                if self._signature_verifier is None:
                    return HttpAdapterResponse.json_response(401, {'error': 'upload-signature-required'})
                if len(req.body) >= 65536:
                    return HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
                result = self._runtime.session_upload(*self._require_caller_headers(headers), parts, payload)
                return HttpAdapterResponse.json_response(200, result)
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'workorders'
                and parts[5] == 'run'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.run_work_order(c_tenant, c_principal, parts[2], parts[4])
                self._metrics.record_work_order_run()
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'workorders'
                and parts[5] == 'steps'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                raw_ct = payload.get('cross_tenant', False)
                raw_unk = payload.get('attempt_reuse_while_unknown', False)
                if type(raw_ct) is not bool or type(raw_unk) is not bool:
                    return HttpAdapterResponse.json_response(400, {'error': 'invalid-boolean-flag'})
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.execute_step(
                        c_tenant,
                        c_principal,
                        parts[2],
                        parts[4],
                        parts[6],
                        cross_tenant=raw_ct,
                        attempt_reuse_while_unknown=raw_unk,
                    ),
                )
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'modules'
                and parts[5] in ('admit', 'deprecate', 'invoke', 'revoke')
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                action = parts[5]
                if action == 'admit':
                    res = self._runtime.admit_module(c_tenant, c_principal, parts[2], parts[4])
                elif action == 'deprecate':
                    res = self._runtime.deprecate_module(c_tenant, c_principal, parts[2], parts[4])
                elif action == 'invoke':
                    res = self._runtime.invoke_module(c_tenant, c_principal, parts[2], parts[4], payload)
                    self._metrics.record_module_invocation()
                else:
                    res = self._runtime.revoke_module(c_tenant, c_principal, parts[2], parts[4])
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'grants'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.issue_agent_grant(c_tenant, c_principal, parts[2], payload)
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'grants'
                and parts[6] == 'revoke'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.revoke_agent_grant(c_tenant, c_principal, parts[2], parts[5])
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'turns'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.execute_agent_turn(c_tenant, c_principal, parts[2], payload)
                self._metrics.record_agent_turn()
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'tool-turns'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.execute_agent_tool_loop(c_tenant, c_principal, parts[2], payload)
                for _ in range(int(res.get('step_count', 1))):
                    self._metrics.record_agent_turn()
                for _ in range(len(res.get('tool_invocations', ()))):
                    self._metrics.record_module_invocation()
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.create_agent_session(c_tenant, c_principal, parts[2], payload)
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'branch'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.branch_agent_session(c_tenant, c_principal, parts[2], parts[5], payload)
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'runs'
                and parts[6] == 'cancel'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                res = self._runtime.cancel_agent_run(c_tenant, c_principal, parts[2], parts[5], payload)
                return HttpAdapterResponse.json_response(200, res)
            if (
                (len(parts) == 7 or (len(parts) == 8 and parts[7] == 'stream'))
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'turns'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                want_stream = (len(parts) == 8) or (payload.get('stream') is True)
                if 'stream' in payload and payload['stream'] is not None and type(payload['stream']) is not bool:
                    raise ValueError('agent-session-invalid-stream')
                if want_stream:
                    if allow_streaming:
                        return HttpAdapterResponse.sse_stream_response(
                            lambda cancel_ev: self._runtime.open_agent_session_turn_stream(
                                c_tenant,
                                c_principal,
                                parts[2],
                                parts[5],
                                payload,
                                cancel_event=cancel_ev,
                            )
                        )
                    first_c, rest_c = self._runtime.open_agent_session_turn_stream(
                        c_tenant, c_principal, parts[2], parts[5], payload
                    )
                    self._metrics.record_agent_turn()
                    raw_sse = first_c + b''.join(rest_c)
                    return HttpAdapterResponse(
                        200,
                        (('content-type', 'text/event-stream; charset=utf-8'), ('content-length', str(len(raw_sse)))),
                        raw_sse,
                    )
                res = self._runtime.execute_agent_session_turn(c_tenant, c_principal, parts[2], parts[5], payload)
                for _ in range(int(res.get('step_count', 1))):
                    self._metrics.record_agent_turn()
                for _ in range(len(res.get('tool_invocations', ()))):
                    self._metrics.record_module_invocation()
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'openai'
                and parts[4] == 'v1'
                and parts[5] == 'chat'
                and parts[6] == 'completions'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                if payload.get('stream') is True:
                    if allow_streaming:
                        return HttpAdapterResponse.sse_stream_response(
                            lambda cancel_ev: self._runtime.open_openai_chat_completions_stream(
                                c_tenant,
                                c_principal,
                                parts[2],
                                payload,
                                headers=req.headers,
                                cancel_event=cancel_ev,
                            )
                        )
                    first_c, rest_c = self._runtime.open_openai_chat_completions_stream(
                        c_tenant, c_principal, parts[2], payload, headers=req.headers
                    )
                    self._metrics.record_agent_turn()
                    raw_sse = first_c + b''.join(rest_c)
                    return HttpAdapterResponse(
                        200,
                        (('content-type', 'text/event-stream; charset=utf-8'), ('content-length', str(len(raw_sse)))),
                        raw_sse,
                    )
                res = self._runtime.execute_openai_chat_completions(
                    c_tenant,
                    c_principal,
                    parts[2],
                    payload,
                    headers=req.headers,
                )
                self._metrics.record_agent_turn()
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'openai'
                and parts[4] == 'v1'
                and parts[5] == 'responses'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                if payload.get('stream') is True:
                    if allow_streaming:
                        return HttpAdapterResponse.sse_stream_response(
                            lambda cancel_ev: self._runtime.open_openai_responses_stream(
                                c_tenant,
                                c_principal,
                                parts[2],
                                payload,
                                headers=req.headers,
                                cancel_event=cancel_ev,
                            )
                        )
                    first_c, rest_c = self._runtime.open_openai_responses_stream(
                        c_tenant, c_principal, parts[2], payload, headers=req.headers
                    )
                    self._metrics.record_agent_turn()
                    raw_sse = first_c + b''.join(rest_c)
                    return HttpAdapterResponse(
                        200,
                        (('content-type', 'text/event-stream; charset=utf-8'), ('content-length', str(len(raw_sse)))),
                        raw_sse,
                    )
                res = self._runtime.execute_openai_responses(
                    c_tenant,
                    c_principal,
                    parts[2],
                    payload,
                    headers=req.headers,
                )
                self._metrics.record_agent_turn()
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.ensure_session_sandbox(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 10
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'capabilities'
                and parts[9] == 'ensure'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.ensure_session_sandbox_capability(
                        c_tenant, c_principal, parts[2], parts[5], parts[8], payload
                    ),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'context'
                and parts[7] == 'compact'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.compact_agent_session_context(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'exec'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.exec_session_sandbox(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'files'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.write_session_sandbox_file(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'frame'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.capture_session_computer_frame(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 10
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'connections'
                and parts[9] == 'mode'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.update_session_computer_connection_mode(
                        c_tenant, c_principal, parts[2], parts[5], parts[8], payload
                    ),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'connections'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.issue_session_computer_connection(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 10
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'control'
                and parts[9] == 'renew'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.renew_session_computer_control(c_tenant, c_principal, parts[2], parts[5], parts[8], payload),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'computer'
                and parts[7] == 'control'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.acquire_session_computer_control(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 4
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'applications'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.upsert_tenant_application(c_tenant, c_principal, parts[2], payload),
                )
            if (
                len(parts) == 6
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'applications'
                and parts[5] == 'state'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.transition_tenant_application_state(c_tenant, c_principal, parts[2], parts[4], payload),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'capabilities'
                and parts[4] == 'definitions'
                and parts[7] in ('draft', 'publish', 'disable', 'archive')
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                action = parts[7]
                if action == 'draft':
                    res = self._runtime.save_tenant_capability_draft(c_tenant, c_principal, parts[2], parts[5], parts[6], payload)
                elif action == 'publish':
                    res = self._runtime.publish_tenant_capability_revision(c_tenant, c_principal, parts[2], parts[5], parts[6], payload)
                elif action == 'disable':
                    res = self._runtime.disable_tenant_capability(c_tenant, c_principal, parts[2], parts[5], parts[6], payload)
                else:
                    res = self._runtime.archive_tenant_capability(c_tenant, c_principal, parts[2], parts[5], parts[6], payload)
                return HttpAdapterResponse.json_response(200, res)
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'connections'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.upsert_tenant_sandbox_connection(c_tenant, c_principal, parts[2], payload),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'connections'
                and parts[6] == 'probe'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.probe_tenant_sandbox_connection(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 7
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'sandbox'
                and parts[4] == 'connections'
                and parts[6] == 'state'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.transition_tenant_sandbox_connection_state(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 10
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'operations'
                and parts[9] == 'reconcile'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.reconcile_session_sandbox_operation(c_tenant, c_principal, parts[2], parts[5], parts[8], payload),
                )
            if (
                len(parts) == 8
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'agent'
                and parts[4] == 'sessions'
                and parts[6] == 'sandbox'
                and parts[7] == 'grants'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.issue_session_sandbox_grant(c_tenant, c_principal, parts[2], parts[5], payload),
                )
            if (
                len(parts) == 5
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'routing'
                and parts[4] == 'explain'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                return HttpAdapterResponse.json_response(
                    200,
                    self._runtime.explain_tenant_routing(c_tenant, c_principal, parts[2], payload),
                )
            if (
                len(parts) == 4
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'mcp'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                mcp_resp, reply_ver = self._runtime.resolve_mcp_http_request(
                    c_tenant,
                    c_principal,
                    parts[2],
                    payload,
                    headers=req.headers,
                )
                mcp_hdrs = (('mcp-protocol-version', reply_ver),)
                if mcp_resp is None:
                    return HttpAdapterResponse.empty_response(202, extra_headers=mcp_hdrs)
                if (
                    isinstance(payload, dict)
                    and payload.get('method') == 'tools/call'
                    and isinstance(mcp_resp.get('result'), dict)
                    and mcp_resp['result'].get('isError') is False
                ):
                    self._metrics.record_module_invocation()
                return HttpAdapterResponse.json_response(200, mcp_resp, extra_headers=mcp_hdrs)
            return HttpAdapterResponse.json_response(404, {'error': 'not-found', 'path': req.path})
        except Exception as exc:
            return self._exception_to_error_response(exc)

    def _handle_delete(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        path_only = req.path.split('?', 1)[0]
        if path_only.startswith('/v1/platform/'):
            return self._handle_platform_mutation(req)
        parts = [p for p in path_only.split('/') if p]
        is_session_delete = (
            len(parts) == 6
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
        )
        is_sandbox_delete = (
            len(parts) == 7
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
            and parts[6] == 'sandbox'
        )
        is_sandbox_grant_delete = (
            len(parts) == 9
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
            and parts[6] == 'sandbox'
            and parts[7] == 'grants'
        )
        is_sandbox_capability_delete = (
            len(parts) == 9
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
            and parts[6] == 'sandbox'
            and parts[7] == 'capabilities'
        )
        is_computer_connection_delete = (
            len(parts) == 9
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
            and parts[6] == 'computer'
            and parts[7] == 'connections'
        )
        is_computer_control_delete = (
            len(parts) == 9
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
            and parts[6] == 'computer'
            and parts[7] == 'control'
        )
        is_context_checkpoint_delete = (
            len(parts) == 8
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
            and parts[6] == 'context'
            and parts[7] == 'checkpoint'
        )
        if not (
            is_session_delete
            or (upload_route(parts) and len(parts) == 8)
            or is_sandbox_delete
            or is_sandbox_grant_delete
            or is_sandbox_capability_delete
            or is_computer_connection_delete
            or is_computer_control_delete
            or is_context_checkpoint_delete
        ):
            return HttpAdapterResponse.json_response(405, {'error': 'method-not-allowed', 'method': 'DELETE'})
        if len(req.body) > self._max_body_bytes:
            return HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
        headers = req.header_map()
        try:
            self._verify_signature(req, headers, req.body)
        except SignatureVerificationError as exc:
            return HttpAdapterResponse.json_response(401, {'error': str(exc)})
        payload: Optional[dict] = None
        if req.body:
            try:
                parsed = json.loads(req.body.decode('utf-8'))
            except Exception:
                return HttpAdapterResponse.json_response(400, {'error': 'invalid-json-body'})
            if not isinstance(parsed, dict):
                return HttpAdapterResponse.json_response(400, {'error': 'json-body-must-be-object'})
            payload = parsed
        try:
            c_tenant, c_principal = self._require_caller_headers(headers)
            if upload_route(parts):
                if self._signature_verifier is None:
                    return HttpAdapterResponse.json_response(401, {'error': 'upload-signature-required'})
                res = self._runtime.session_upload(c_tenant, c_principal, parts, payload or {}, delete=True)
            elif is_session_delete:
                res = self._runtime.delete_agent_session(c_tenant, c_principal, parts[2], parts[5], payload)
            elif is_sandbox_delete:
                res = self._runtime.destroy_session_sandbox(c_tenant, c_principal, parts[2], parts[5], payload)
            elif is_sandbox_capability_delete:
                res = self._runtime.detach_session_sandbox_capability(
                    c_tenant, c_principal, parts[2], parts[5], parts[8], payload
                )
            elif is_computer_connection_delete:
                res = self._runtime.revoke_session_computer_connection(c_tenant, c_principal, parts[2], parts[5], parts[8])
            elif is_computer_control_delete:
                res = self._runtime.release_session_computer_control(c_tenant, c_principal, parts[2], parts[5], parts[8])
            elif is_context_checkpoint_delete:
                res = self._runtime.clear_agent_session_context_checkpoint(c_tenant, c_principal, parts[2], parts[5], payload)
            else:
                res = self._runtime.revoke_session_sandbox_grant(c_tenant, c_principal, parts[2], parts[5], parts[8])
            return HttpAdapterResponse.json_response(200, res)
        except Exception as exc:
            return self._exception_to_error_response(exc)

    async def _read_asgi_body(
        self,
        receive: Callable[[], Coroutine[Any, Any, Mapping[str, Any]]],
        *,
        max_bytes: Optional[int] = None,
    ) -> bytes:
        limit = self._max_body_bytes if max_bytes is None else max_bytes
        chunks = []
        total = 0
        while True:
            event = await receive()
            ev_type = event.get('type')
            if ev_type == 'http.disconnect':
                raise _ClientDisconnectedError()
            if ev_type != 'http.request':
                raise ValueError('asgi-unexpected-receive-event')
            chunk = event.get('body', b'') or b''
            if not isinstance(chunk, (bytes, bytearray)):
                raise ValueError('asgi-invalid-body-chunk')
            total += len(chunk)
            if total > limit:
                raise MaxRequestBodyExceededError('request-body-too-large')
            if chunk:
                chunks.append(bytes(chunk))
            if not event.get('more_body', False):
                break
        return b''.join(chunks)

    async def _send_asgi_sse(
        self,
        stream_factory: Callable[[threading.Event], Tuple[bytes, Iterator[bytes]]],
        receive: Callable[[], Coroutine[Any, Any, Mapping[str, Any]]],
        send: Callable[[Mapping[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        chunk_q: queue.Queue = queue.Queue(maxsize=self._stream_queue_maxsize)
        cancel_ev = threading.Event()
        send_timeout = self._stream_send_timeout
        lifecycle = getattr(self._runtime, '_lifecycle', None)
        sse_lease = (
            lifecycle.try_acquire_background_lease(interruptible=False)
            if lifecycle is not None
            else None
        )
        if lifecycle is not None and sse_lease is None:
            err_resp = HttpAdapterResponse.json_response(503, {'error': 'multitenant-runtime-closed'})
            self._metrics.record_response(err_resp.status_code)
            await asyncio.wait_for(
                send({
                    'type': 'http.response.start',
                    'status': err_resp.status_code,
                    'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in err_resp.headers],
                }),
                timeout=send_timeout,
            )
            await asyncio.wait_for(
                send({'type': 'http.response.body', 'body': err_resp.body, 'more_body': False}),
                timeout=send_timeout,
            )
            return

        def _producer() -> None:
            rest_iter = None
            try:
                first_chunk, rest_iter = stream_factory(cancel_ev)
                try:
                    chunk_q.put(('chunk', first_chunk), timeout=send_timeout)
                except queue.Full:
                    cancel_ev.set()
                    return
                for c in rest_iter:
                    if cancel_ev.is_set():
                        break
                    try:
                        chunk_q.put(('chunk', c), timeout=send_timeout)
                    except queue.Full:
                        cancel_ev.set()
                        break
            except Exception as exc:
                try:
                    chunk_q.put(('error', exc), timeout=1.0)
                except queue.Full:
                    pass
            finally:
                if rest_iter is not None:
                    close_fn = getattr(rest_iter, 'close', None)
                    if callable(close_fn):
                        try:
                            close_fn()
                        except Exception:
                            pass
                try:
                    chunk_q.put(('done', None), timeout=1.0)
                except queue.Full:
                    pass
                if sse_lease is not None:
                    sse_lease.release()

        worker = threading.Thread(target=_producer, name='veronica-asgi-sse', daemon=True)
        try:
            worker.start()
        except BaseException:
            if sse_lease is not None:
                sse_lease.release()
            raise

        async def _watch_disconnect() -> None:
            while not cancel_ev.is_set():
                try:
                    ev = await receive()
                except Exception:
                    cancel_ev.set()
                    return
                if ev.get('type') == 'http.disconnect':
                    cancel_ev.set()
                    return

        def _next_item() -> Tuple[str, Any]:
            poll_t = min(0.25, send_timeout)
            while True:
                if cancel_ev.is_set():
                    return ('cancelled', None)
                try:
                    return chunk_q.get(timeout=poll_t)
                except queue.Empty:
                    if not worker.is_alive():
                        return ('done', None)

        watch_task = asyncio.create_task(_watch_disconnect())
        response_started = False
        try:
            kind, payload = await asyncio.to_thread(_next_item)
            if kind == 'cancelled':
                return
            if kind == 'error':
                err_resp = self._exception_to_error_response(payload)
                self._metrics.record_response(err_resp.status_code)
                await asyncio.to_thread(worker.join, 2.0)
                await asyncio.wait_for(
                    send({
                        'type': 'http.response.start',
                        'status': err_resp.status_code,
                        'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in err_resp.headers],
                    }),
                    timeout=send_timeout,
                )
                await asyncio.wait_for(
                    send({'type': 'http.response.body', 'body': err_resp.body, 'more_body': False}),
                    timeout=send_timeout,
                )
                return
            if kind == 'done':
                self._metrics.record_response(204)
                await asyncio.to_thread(worker.join, 2.0)
                await asyncio.wait_for(
                    send({'type': 'http.response.start', 'status': 204, 'headers': [(b'content-length', b'0')]}),
                    timeout=send_timeout,
                )
                await asyncio.wait_for(
                    send({'type': 'http.response.body', 'body': b'', 'more_body': False}),
                    timeout=send_timeout,
                )
                return

            self._metrics.record_response(200)
            self._metrics.record_agent_turn()
            try:
                await asyncio.wait_for(
                    send({
                        'type': 'http.response.start',
                        'status': 200,
                        'headers': [
                            (b'content-type', b'text/event-stream; charset=utf-8'),
                            (b'cache-control', b'no-cache'),
                            (b'x-accel-buffering', b'no'),
                        ],
                    }),
                    timeout=send_timeout,
                )
                response_started = True
                await asyncio.wait_for(
                    send({'type': 'http.response.body', 'body': payload, 'more_body': True}),
                    timeout=send_timeout,
                )
            except Exception:
                cancel_ev.set()
                return
            while True:
                k2, p2 = await asyncio.to_thread(_next_item)
                if k2 in ('done', 'error', 'cancelled'):
                    break
                if cancel_ev.is_set():
                    break
                try:
                    await asyncio.wait_for(
                        send({'type': 'http.response.body', 'body': p2, 'more_body': True}),
                        timeout=send_timeout,
                    )
                except Exception:
                    cancel_ev.set()
                    break
        finally:
            cancel_ev.set()
            watch_task.cancel()
            try:
                await watch_task
            except BaseException:
                pass
            await asyncio.to_thread(worker.join, 2.0)
            if response_started:
                try:
                    await asyncio.wait_for(
                        send({'type': 'http.response.body', 'body': b'', 'more_body': False}),
                        timeout=send_timeout,
                    )
                except Exception:
                    pass

    @staticmethod
    def _sse_bytes_to_ws_texts(raw: bytes) -> list:
        out = []
        text = raw.decode('utf-8', errors='replace')
        for block in text.replace('\r\n', '\n').split('\n\n'):
            stripped = block.strip()
            if not stripped:
                continue
            ev_name = None
            data_lines = []
            for line in stripped.split('\n'):
                if line.startswith(':'):
                    continue
                if line.startswith('event:'):
                    ev_name = line[6:].strip()
                elif line.startswith('data:'):
                    val = line[5:]
                    if val.startswith(' '):
                        val = val[1:]
                    data_lines.append(val)
            if not data_lines:
                continue
            data_str = '\n'.join(data_lines)
            if data_str == '[DONE]':
                out.append(json.dumps({'type': 'done'}, ensure_ascii=False))
                continue
            try:
                parsed = json.loads(data_str)
            except Exception:
                out.append(
                    json.dumps(
                        {'type': 'sse.data', 'event': ev_name or 'message', 'data': data_str},
                        ensure_ascii=False,
                    )
                )
                continue
            if isinstance(parsed, dict):
                if ev_name and 'event' not in parsed and 'type' not in parsed:
                    parsed['event'] = ev_name
                out.append(json.dumps(parsed, ensure_ascii=False))
            else:
                out.append(json.dumps({'type': 'sse.data', 'event': ev_name or 'message', 'data': parsed}, ensure_ascii=False))
        return out

    async def _handle_websocket(
        self,
        scope: Mapping[str, Any],
        receive: Callable[[], Coroutine[Any, Any, Mapping[str, Any]]],
        send: Callable[[Mapping[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        connect_ev = await receive()
        if connect_ev.get('type') != 'websocket.connect':
            return

        async def _reject(code: int, reason: str) -> None:
            try:
                await asyncio.wait_for(
                    send({'type': 'websocket.close', 'code': code, 'reason': reason[:120]}),
                    timeout=self._stream_send_timeout,
                )
            except Exception:
                pass

        if self._runtime.lifecycle_state() != 'RUNNING':
            await _reject(1001, 'server-draining')
            return

        path_only = str(scope.get('path', '/'))
        parts = [p for p in path_only.split('/') if p]
        is_responses_ws = (
            len(parts) == 6
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'openai'
            and parts[4] == 'v1'
            and parts[5] == 'responses'
        )
        is_agent_ws = (
            len(parts) == 5
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'ws'
        )
        if not (is_responses_ws or is_agent_ws):
            await _reject(1008, 'ws-unsupported-path')
            return
        target_tenant = parts[2]

        qs_raw = scope.get('query_string', b'')
        qs_str = qs_raw.decode('latin-1') if isinstance(qs_raw, (bytes, bytearray)) else str(qs_raw or '')
        if qs_str.strip():
            forbidden_q = {
                'sig', 'signature', 'secret', 'token', 'access_token', 'auth', 'authorization',
                'api_key', 'apikey', 'key', 'nonce', 'timestamp',
                'x-veronica-signature', 'x-veronica-sig-version', 'x-veronica-signed-headers',
                'x-veronica-grant-id', 'x-veronica-tenant-id', 'x-veronica-principal-id',
                'x-veronica-timestamp', 'x-veronica-nonce',
            }
            for qk, _ in urlparse.parse_qsl(qs_str, keep_blank_values=True):
                if qk.strip().lower() in forbidden_q:
                    await _reject(1008, 'ws-query-secrets-forbidden')
                    return
            await _reject(1008, 'ws-query-not-supported')
            return

        raw_headers = _decode_asgi_headers(scope.get('headers', ()))
        origins = [v for k, v in raw_headers if k == 'origin']
        hosts = [v for k, v in raw_headers if k == 'host']
        if len(origins) > 1:
            await _reject(1008, 'ws-duplicate-origin')
            return
        if len(hosts) > 1:
            await _reject(1008, 'ws-duplicate-host')
            return
        if origins:
            orig_norm = origins[0].strip().lower()
            if not orig_norm or orig_norm == 'null':
                await _reject(1008, 'ws-origin-null-forbidden')
                return
            parsed_orig = urlparse.urlparse(orig_norm)
            if (
                parsed_orig.scheme not in ('http', 'https')
                or not parsed_orig.netloc
                or parsed_orig.username
                or parsed_orig.password
                or parsed_orig.path
                or parsed_orig.params
                or parsed_orig.query
                or parsed_orig.fragment
            ):
                await _reject(1008, 'ws-origin-invalid')
                return
            scope_scheme = str(scope.get('scheme') or '').strip().lower()
            if scope_scheme in ('wss', 'https') and parsed_orig.scheme != 'https':
                await _reject(1008, 'ws-origin-scheme-mismatch')
                return
            orig_base = f'{parsed_orig.scheme}://{parsed_orig.netloc}'
            if orig_norm != orig_base:
                await _reject(1008, 'ws-origin-invalid')
                return
            if self._ws_allowed_origins is not None:
                if orig_base not in self._ws_allowed_origins and orig_norm.rstrip('/') not in self._ws_allowed_origins:
                    await _reject(1008, 'ws-origin-not-allowed')
                    return
            else:
                host_val = hosts[0].strip().lower() if hosts else ''
                if not host_val or parsed_orig.netloc != host_val:
                    await _reject(1008, 'ws-origin-host-mismatch')
                    return

        req = HttpAdapterRequest(method='GET', path=path_only, headers=raw_headers, body=b'')
        header_map = req.header_map()
        try:
            self._verify_signature(req, header_map, b'', bind_caller_headers=True, force_v2=True)
            c_tenant, c_principal = self._require_caller_headers(header_map)
        except SignatureVerificationError as exc:
            await _reject(1008, str(exc))
            return

        if c_tenant != target_tenant:
            await _reject(1008, 'tenant-cross-access-denied')
            return

        try:
            self._runtime._authorize(c_tenant, c_principal, target_tenant, 'agent:turn:execute')
        except (PermissionError, LookupError, ValueError) as exc:
            await _reject(1008, str(exc))
            return

        too_many_ws = False
        with self._ws_lock:
            if self._ws_active_connections >= self._ws_max_connections:
                too_many_ws = True
            else:
                self._ws_active_connections += 1
        if too_many_ws:
            await _reject(1008, 'ws-too-many-connections')
            return

        accepted = False
        send_lock = asyncio.Lock()
        active_streams: Dict[str, Tuple[threading.Event, asyncio.Task]] = {}
        stream_run_ids: Dict[str, List[str]] = {}
        stream_response_ids: Dict[str, List[str]] = {}
        stream_seq = 0
        ws_closed = False

        async def _ws_send_json(obj: Mapping[str, Any]) -> None:
            nonlocal ws_closed
            async with send_lock:
                if ws_closed:
                    return
                try:
                    await asyncio.wait_for(
                        send({'type': 'websocket.send', 'text': json.dumps(dict(obj), ensure_ascii=False)}),
                        timeout=self._stream_send_timeout,
                    )
                except Exception:
                    ws_closed = True

        async def _ws_send_text(text_frame: str) -> None:
            nonlocal ws_closed
            async with send_lock:
                if ws_closed:
                    return
                try:
                    await asyncio.wait_for(
                        send({'type': 'websocket.send', 'text': text_frame}),
                        timeout=self._stream_send_timeout,
                    )
                except Exception:
                    ws_closed = True

        async def _ws_close(code: int, reason: str) -> None:
            nonlocal ws_closed
            async with send_lock:
                if ws_closed:
                    return
                ws_closed = True
                try:
                    await asyncio.wait_for(
                        send({'type': 'websocket.close', 'code': code, 'reason': reason[:120]}),
                        timeout=self._stream_send_timeout,
                    )
                except Exception:
                    pass

        async def _run_stream_worker(
            stream_key: str,
            cancel_ev: threading.Event,
            stream_fn: Callable[[threading.Event], Tuple[bytes, Iterator[bytes]]],
        ) -> None:
            chunk_q: queue.Queue = queue.Queue(maxsize=self._stream_queue_maxsize)

            def _producer() -> None:
                rest_iter = None
                try:
                    first_c, rest_iter = stream_fn(cancel_ev)
                    try:
                        chunk_q.put(('chunk', first_c), timeout=self._stream_send_timeout)
                    except queue.Full:
                        cancel_ev.set()
                        return
                    for nxt in rest_iter:
                        if cancel_ev.is_set():
                            break
                        try:
                            chunk_q.put(('chunk', nxt), timeout=self._stream_send_timeout)
                        except queue.Full:
                            cancel_ev.set()
                            break
                except Exception as exc:
                    try:
                        chunk_q.put(('error', exc), timeout=1.0)
                    except queue.Full:
                        pass
                finally:
                    if rest_iter is not None and callable(getattr(rest_iter, 'close', None)):
                        try:
                            rest_iter.close()
                        except Exception:
                            pass
                    try:
                        chunk_q.put(('done', None), timeout=1.0)
                    except queue.Full:
                        pass
                    if ws_lease is not None:
                        ws_lease.release()

            ws_lifecycle = getattr(self._runtime, '_lifecycle', None)
            ws_lease = (
                ws_lifecycle.try_acquire_background_lease(interruptible=False)
                if ws_lifecycle is not None
                else None
            )
            if ws_lifecycle is not None and ws_lease is None:
                await _ws_send_json({'type': 'error', 'status_code': 503, 'error': 'multitenant-runtime-closed'})
                return
            worker = threading.Thread(target=_producer, name='veronica-asgi-ws-stream', daemon=True)
            try:
                worker.start()
            except BaseException:
                if ws_lease is not None:
                    ws_lease.release()
                raise
            first_seen = False

            def _ws_next_item() -> Tuple[str, Any]:
                poll_t = min(0.25, self._stream_send_timeout)
                while True:
                    if cancel_ev.is_set() and not worker.is_alive():
                        return ('done', None)
                    try:
                        return chunk_q.get(timeout=poll_t)
                    except queue.Empty:
                        if not worker.is_alive():
                            return ('done', None)

            try:
                while True:
                    kind, payload_item = await asyncio.to_thread(_ws_next_item)
                    if kind == 'error':
                        err_resp = self._exception_to_error_response(payload_item)
                        try:
                            err_obj = json.loads(err_resp.body.decode('utf-8'))
                        except Exception:
                            err_obj = {'error': 'ws-stream-failed'}
                        await _ws_send_json({
                            'type': 'error',
                            'stream_id': stream_key,
                            'status_code': err_resp.status_code,
                            **err_obj,
                        })
                        break
                    if kind == 'done':
                        break
                    if not first_seen:
                        first_seen = True
                        self._metrics.record_agent_turn()
                    for txt in self._sse_bytes_to_ws_texts(payload_item):
                        out_txt = txt
                        try:
                            parsed_evt = json.loads(txt)
                            if isinstance(parsed_evt, dict):
                                parsed_evt.setdefault('stream_id', stream_key)
                                rid = parsed_evt.get('run_id')
                                if not rid and isinstance(parsed_evt.get('payload'), dict):
                                    rid = parsed_evt['payload'].get('run_id')
                                resp_obj = parsed_evt.get('response')
                                if isinstance(resp_obj, dict):
                                    resp_id_val = str(resp_obj.get('id') or '').strip()
                                    if resp_id_val:
                                        resp_list = stream_response_ids.setdefault(stream_key, [])
                                        if resp_id_val not in resp_list:
                                            resp_list.append(resp_id_val)
                                    xv_resp = resp_obj.get('x_veronica')
                                    if not rid and isinstance(xv_resp, dict):
                                        rid = xv_resp.get('run_id')
                                xv_top = parsed_evt.get('x_veronica')
                                if not rid and isinstance(xv_top, dict):
                                    rid = xv_top.get('run_id')
                                if rid:
                                    r_list = stream_run_ids.setdefault(stream_key, [])
                                    if str(rid) not in r_list:
                                        r_list.append(str(rid))
                                out_txt = json.dumps(parsed_evt, ensure_ascii=False)
                        except Exception:
                            pass
                        await _ws_send_text(out_txt)
            finally:
                cancel_ev.set()
                await asyncio.to_thread(worker.join, 2.0)
                active_streams.pop(stream_key, None)
                stream_run_ids.pop(stream_key, None)
                stream_response_ids.pop(stream_key, None)

        recv_task: Optional[asyncio.Task] = None
        try:
            await asyncio.wait_for(
                send({'type': 'websocket.accept'}),
                timeout=self._stream_send_timeout,
            )
            accepted = True
            idle_elapsed = 0.0
            poll_step = min(0.25, self._ws_idle_timeout)
            while not ws_closed:
                if self._runtime.lifecycle_state() != 'RUNNING':
                    await _ws_close(1001, 'server-draining')
                    break
                if recv_task is None:
                    recv_task = asyncio.create_task(receive())
                done_set, _ = await asyncio.wait({recv_task}, timeout=poll_step)
                if not done_set:
                    if active_streams:
                        idle_elapsed = 0.0
                    else:
                        idle_elapsed += poll_step
                        if idle_elapsed >= self._ws_idle_timeout:
                            await _ws_close(1001, 'ws-idle-timeout')
                            break
                    continue
                idle_elapsed = 0.0
                ev = recv_task.result()
                recv_task = None
                ev_type = ev.get('type')
                if ev_type == 'websocket.disconnect':
                    break
                if ev_type != 'websocket.receive':
                    await _ws_close(1008, 'ws-unexpected-event')
                    break

                if ev.get('bytes') is not None:
                    raw_msg_bytes = ev['bytes']
                    if len(raw_msg_bytes) > self._ws_max_message_bytes:
                        await _ws_close(1009, 'ws-message-too-big')
                        break
                    msg_text = raw_msg_bytes.decode('utf-8', errors='replace')
                else:
                    msg_text = str(ev.get('text') or '')
                    if len(msg_text.encode('utf-8')) > self._ws_max_message_bytes:
                        await _ws_close(1009, 'ws-message-too-big')
                        break

                try:
                    msg_obj = json.loads(msg_text)
                except Exception:
                    await _ws_send_json({'type': 'error', 'error': 'ws-invalid-json'})
                    continue
                if not isinstance(msg_obj, dict):
                    await _ws_send_json({'type': 'error', 'error': 'ws-message-must-be-object'})
                    continue

                if self._runtime.lifecycle_state() != 'RUNNING':
                    await _ws_close(1001, 'server-draining')
                    break

                msg_type = str(msg_obj.get('type') or '').strip()
                if msg_type == 'ping':
                    await _ws_send_json({'type': 'pong', 'id': msg_obj.get('id')})
                    continue

                if msg_type in ('run.cancel', 'response.cancel', 'stream.cancel'):
                    target_sid = str(msg_obj.get('stream_id') or '').strip()
                    target_resp_id = str(msg_obj.get('response_id') or '').strip()
                    target_rid = str(msg_obj.get('run_id') or '').strip()
                    lookup_id = target_rid or target_resp_id
                    if target_sid:
                        if target_sid not in active_streams and target_sid not in stream_run_ids and not lookup_id:
                            await _ws_send_json({
                                'type': 'error',
                                'status_code': 404,
                                'stream_id': target_sid,
                                'error': f'ws-stream-not-found:{target_sid}',
                            })
                            continue
                        if target_sid in active_streams:
                            active_streams[target_sid][0].set()
                        if not target_rid and stream_run_ids.get(target_sid):
                            target_rid = stream_run_ids[target_sid][0]
                    elif lookup_id:
                        matched_sid = ''
                        for sk, rids in list(stream_run_ids.items()):
                            if lookup_id in rids:
                                matched_sid = sk
                                break
                        if not matched_sid:
                            for sk, resp_ids in list(stream_response_ids.items()):
                                if lookup_id in resp_ids:
                                    matched_sid = sk
                                    if not target_rid and stream_run_ids.get(sk):
                                        target_rid = stream_run_ids[sk][0]
                                    break
                        if matched_sid:
                            target_sid = matched_sid
                            if matched_sid in active_streams:
                                active_streams[matched_sid][0].set()
                    else:
                        await _ws_send_json({
                            'type': 'error',
                            'status_code': 400,
                            'error': 'ws-cancel-target-required',
                        })
                        continue
                    effective_cancel_rid = target_rid or lookup_id
                    if effective_cancel_rid:
                        try:
                            cancel_res = await asyncio.to_thread(
                                self._runtime.cancel_agent_run,
                                c_tenant,
                                c_principal,
                                target_tenant,
                                effective_cancel_rid,
                                {'reason': msg_obj.get('reason') or 'ws-client-cancel'},
                            )
                            await _ws_send_json({'type': 'run.cancelled', 'stream_id': target_sid, **cancel_res})
                        except Exception as exc:
                            err_resp = self._exception_to_error_response(exc)
                            await _ws_send_json({
                                'type': 'error',
                                'stream_id': target_sid,
                                'status_code': err_resp.status_code,
                                'error': str(exc),
                            })
                    else:
                        await _ws_send_json({'type': 'run.cancelled', 'stream_id': target_sid, 'status': 'cancel-signaled'})
                    continue

                is_resp_create = (msg_type == 'response.create')
                is_turn_create = (msg_type == 'turn.create') and is_agent_ws
                if not (is_resp_create or is_turn_create):
                    await _ws_send_json({'type': 'error', 'error': f'ws-unsupported-message-type:{msg_type}'})
                    continue

                if len(active_streams) >= 2:
                    await _ws_close(1008, 'ws-too-many-concurrent-streams')
                    break

                stream_seq += 1
                stream_key = str(msg_obj.get('stream_id') or f'ws-stream-{stream_seq}')
                if stream_key in active_streams:
                    stream_key = f'{stream_key}-{stream_seq}'
                req_payload = dict(msg_obj.get('payload') if isinstance(msg_obj.get('payload'), dict) else msg_obj)
                for envelope_k in ('type', 'stream_id', 'session_id'):
                    req_payload.pop(envelope_k, None)
                req_payload['stream'] = True

                cancel_ev = threading.Event()
                if is_resp_create:
                    stream_fn = lambda ce, rp=req_payload: self._runtime.open_openai_responses_stream(
                        c_tenant,
                        c_principal,
                        target_tenant,
                        rp,
                        headers=raw_headers,
                        cancel_event=ce,
                        execution_surface='ws',
                    )
                else:
                    session_id = str(msg_obj.get('session_id') or '').strip()
                    if not session_id:
                        await _ws_send_json({'type': 'error', 'error': 'ws-session-id-required'})
                        continue
                    stream_fn = lambda ce, sid=session_id, rp=req_payload: self._runtime.open_agent_session_turn_stream(
                        c_tenant,
                        c_principal,
                        target_tenant,
                        sid,
                        rp,
                        cancel_event=ce,
                    )

                task = asyncio.create_task(_run_stream_worker(stream_key, cancel_ev, stream_fn))
                active_streams[stream_key] = (cancel_ev, task)
        finally:
            if recv_task is not None and not recv_task.done():
                recv_task.cancel()
                try:
                    await recv_task
                except BaseException:
                    pass
            for cancel_ev, task in list(active_streams.values()):
                cancel_ev.set()
            for _, task in list(active_streams.values()):
                try:
                    await asyncio.wait_for(task, timeout=3.0)
                except BaseException:
                    pass
            if accepted and not ws_closed:
                await _ws_close(1000, 'ws-closed')
            with self._ws_lock:
                self._ws_active_connections = max(0, self._ws_active_connections - 1)

    async def __call__(
        self,
        scope: Mapping[str, Any],
        receive: Callable[[], Coroutine[Any, Any, Mapping[str, Any]]],
        send: Callable[[Mapping[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        scope_type = scope.get('type')
        if scope_type == 'lifespan':
            while True:
                event = await receive()
                ev_type = event.get('type')
                if ev_type == 'lifespan.startup':
                    if self._signature_verifier is not None and hasattr(self._signature_verifier, 'verify_startup'):
                        try:
                            await asyncio.to_thread(self._signature_verifier.verify_startup)
                        except Exception as exc:
                            await send({'type': 'lifespan.startup.failed', 'message': str(exc)})
                            return
                    await send({'type': 'lifespan.startup.complete'})
                elif ev_type == 'lifespan.shutdown':
                    shutdown_err: Optional[Exception] = None
                    try:
                        await asyncio.to_thread(self._runtime.close, drain_timeout_seconds=10.0)
                    except Exception as exc:
                        shutdown_err = exc
                    finally:
                        if self._signature_verifier is not None and hasattr(self._signature_verifier, 'close'):
                            try:
                                await asyncio.to_thread(self._signature_verifier.close)
                            except Exception as exc:
                                if shutdown_err is None:
                                    shutdown_err = exc
                    if shutdown_err is not None:
                        await send({'type': 'lifespan.shutdown.failed', 'message': str(shutdown_err)})
                        return
                    await send({'type': 'lifespan.shutdown.complete'})
                    return
            return

        if scope_type == 'websocket':
            await self._handle_websocket(scope, receive, send)
            return

        if scope_type != 'http':
            raise ValueError(f'asgi-unsupported-scope-type:{scope_type}')

        method = str(scope.get('method', 'GET')).upper()
        raw_path = _reconstruct_raw_path(scope)
        path_only = raw_path.split('?', 1)[0]
        headers = _decode_asgi_headers(scope.get('headers', ()))
        lifecycle = getattr(self._runtime, '_lifecycle', None)
        req_lease = (
            None
            if (self._is_lifecycle_exempt_path(path_only) or lifecycle is None)
            else lifecycle.try_acquire_background_lease(interruptible=False)
        )
        if not self._is_lifecycle_exempt_path(path_only) and lifecycle is not None and req_lease is None:
            self._metrics.record_response(503)
            err_resp = (
                HttpAdapterResponse.empty_response(503)
                if method == 'HEAD'
                else HttpAdapterResponse.json_response(503, {'error': 'multitenant-runtime-closed'})
            )
            await send({
                'type': 'http.response.start',
                'status': err_resp.status_code,
                'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in err_resp.headers],
            })
            await send({
                'type': 'http.response.body',
                'body': err_resp.body,
                'more_body': False,
            })
            return

        try:
            await self._handle_asgi_http(method, raw_path, headers, receive, send)
        finally:
            if req_lease is not None:
                req_lease.release()

    async def _handle_asgi_http(
        self,
        method: str,
        raw_path: str,
        headers: List[Tuple[str, str]],
        receive: Callable[[], Coroutine[Any, Any, Mapping[str, Any]]],
        send: Callable[[Mapping[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:

        try:
            body = await self._read_asgi_body(
                receive,
                max_bytes=project_max_body_bytes(
                    method,
                    raw_path,
                    preview_max_body_bytes(method, raw_path, self._max_body_bytes),
                ),
            ) if method in ('POST', 'PUT', 'PATCH', 'DELETE') else b''
        except _ClientDisconnectedError:
            return
        except MaxRequestBodyExceededError:
            self._metrics.record_response(413)
            resp = HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
        else:
            req = HttpAdapterRequest(method=method, path=raw_path, headers=headers, body=body)
            resp = await asyncio.to_thread(self._dispatch_request, req, allow_streaming=True)
            if resp._stream_factory is not None:
                await self._send_asgi_sse(resp._stream_factory, receive, send)
                return
            self._metrics.record_response(resp.status_code)
            if resp._range_stream is not None:
                r_stream = resp._range_stream
                chunk_iter = r_stream.chunks
                disconnected = False
                recv_task: Optional[asyncio.Task[Mapping[str, Any]]] = None
                next_task: Optional[asyncio.Task[Optional[bytes]]] = None
                try:
                    await send({
                        'type': 'http.response.start',
                        'status': resp.status_code,
                        'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in resp.headers],
                    })
                    if chunk_iter is not None:
                        recv_task = asyncio.create_task(receive())

                        def _next_chunk() -> Optional[bytes]:
                            try:
                                return next(chunk_iter)
                            except StopIteration:
                                return None

                        while True:
                            next_task = asyncio.create_task(asyncio.to_thread(_next_chunk))
                            done, _ = await asyncio.wait(
                                {recv_task, next_task},
                                return_when=asyncio.FIRST_COMPLETED,
                            )
                            if recv_task in done:
                                try:
                                    ev = recv_task.result()
                                except Exception:
                                    ev = {'type': 'http.disconnect'}
                                if ev.get('type') == 'http.disconnect':
                                    disconnected = True
                                    # Immediately revoke/close lease even while `_next_chunk` thread is blocked (P1-15)
                                    await asyncio.to_thread(r_stream.close)
                                    break
                                recv_task = asyncio.create_task(receive())
                                if next_task not in done:
                                    # Continue racing the in-flight chunk read against future disconnects
                                    while True:
                                        d2, _ = await asyncio.wait({recv_task, next_task}, return_when=asyncio.FIRST_COMPLETED)
                                        if recv_task in d2:
                                            try:
                                                ev2 = recv_task.result()
                                            except Exception:
                                                ev2 = {'type': 'http.disconnect'}
                                            if ev2.get('type') == 'http.disconnect':
                                                disconnected = True
                                                await asyncio.to_thread(r_stream.close)
                                                break
                                            recv_task = asyncio.create_task(receive())
                                        if next_task in d2:
                                            break
                                    if disconnected:
                                        break
                            chunk = next_task.result()
                            next_task = None
                            if chunk is None:
                                break
                            await send({
                                'type': 'http.response.body',
                                'body': chunk,
                                'more_body': True,
                            })
                    if not disconnected:
                        await send({
                            'type': 'http.response.body',
                            'body': b'',
                            'more_body': False,
                        })
                except Exception:
                    self._metrics.record_response(500)
                    # P1-13: Re-raise mid-stream failure so ASGI server aborts connection rather than sending clean EOF
                    raise
                finally:
                    if recv_task is not None and not recv_task.done():
                        recv_task.cancel()
                        try:
                            await recv_task
                        except BaseException:
                            pass
                    await asyncio.to_thread(r_stream.close)
                    if next_task is not None and not next_task.done():
                        next_task.cancel()
                return
            if resp._file_range is not None:
                abs_path, r_start, r_end = resp._file_range
                try:
                    fp = await asyncio.to_thread(open, abs_path, 'rb')
                except FileNotFoundError:
                    resp = HttpAdapterResponse.json_response(404, {'error': 'computer-recording-not-found'})
                else:
                    try:
                        await asyncio.to_thread(fp.seek, r_start)
                        await send({
                            'type': 'http.response.start',
                            'status': resp.status_code,
                            'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in resp.headers],
                        })
                        remaining = max(0, (r_end - r_start) + 1)
                        while remaining > 0:
                            chunk = await asyncio.to_thread(fp.read, min(65536, remaining))
                            if not chunk:
                                break
                            remaining -= len(chunk)
                            await send({
                                'type': 'http.response.body',
                                'body': chunk,
                                'more_body': True,
                            })
                        await send({
                            'type': 'http.response.body',
                            'body': b'',
                            'more_body': False,
                        })
                    finally:
                        await asyncio.to_thread(fp.close)
                    return

        await send({
            'type': 'http.response.start',
            'status': resp.status_code,
            'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in resp.headers],
        })
        if resp.body and dict(resp.headers).get('content-disposition', '').startswith('attachment;'):
            for offset in range(0, len(resp.body), 65536):
                await send({'type': 'http.response.body', 'body': resp.body[offset:offset + 65536],
                            'more_body': offset + 65536 < len(resp.body)})
            return
        await send({
            'type': 'http.response.body',
            'body': resp.body,
            'more_body': False,
        })


def serve_multitenant_asgi(
    data_dir: Path,
    *,
    host: str = '127.0.0.1',
    port: int = 8080,
    require_hmac: bool = False,
    ed25519_pubkeys_file: Optional[Path] = None,
    max_body_bytes: int = DEFAULT_MAX_BODY_BYTES,
    modules_root: Optional[Path] = None,
    rbac_policy_file: Optional[Path] = None,
    platform_admin_policy_file: Optional[Path] = None,
    require_registered_tenant: Optional[bool] = None,
) -> None:
    """Host `MultiTenantAsgiAdapter` under `uvicorn` (Option A2 isolated runtime)."""
    if require_hmac and ed25519_pubkeys_file is not None:
        raise ValueError('asgi-auth-modes-mutually-exclusive')
    try:
        import uvicorn
    except ImportError as exc:
        raise RuntimeError('asgi-uvicorn-dependency-missing') from exc

    pg_dsn = (
        os.environ.get(AGENT_POSTGRES_DSN_ENV_VAR, '').strip()
        or os.environ.get(POSTGRES_DSN_ENV_VAR, '').strip()
    )
    nonce_store: Optional[NonceStorePort] = PostgresNonceStore(pg_dsn) if pg_dsn else None

    verifier: Optional[SignatureVerifierPort] = None
    try:
        if ed25519_pubkeys_file is not None:
            pubkeys = load_ed25519_public_keys_file(ed25519_pubkeys_file)
            if isinstance(nonce_store, PostgresNonceStore):
                nonce_store.verify_startup()
            elif nonce_store is None:
                raw_data_dir = Path(data_dir)
                if raw_data_dir.is_symlink():
                    raise ValueError('data-dir-symlink-rejected')
                nonce_store = SqliteNonceStore(raw_data_dir / '.veronica_replay_nonces.db')
            verifier = Ed25519SignatureAdapter(pubkeys, nonce_store=nonce_store)
        elif require_hmac:
            secret = os.environ.get(SECRET_ENV_VAR, '')
            if not secret:
                raise ValueError(f'asgi-hmac-secret-env-missing:{SECRET_ENV_VAR}')
            prev_secret = os.environ.get(PREVIOUS_SECRET_ENV_VAR) or None
            # Validate HMAC secrets before creating PostgresNonceStore / SqliteNonceStore.
            InterserviceAuthVerifier(secret, previous_secret=prev_secret, nonce_store=None)
            if isinstance(nonce_store, PostgresNonceStore):
                nonce_store.verify_startup()
            elif nonce_store is None:
                raw_data_dir = Path(data_dir)
                if raw_data_dir.is_symlink():
                    raise ValueError('data-dir-symlink-rejected')
                nonce_store = SqliteNonceStore(raw_data_dir / '.veronica_replay_nonces.db')
            verifier = HmacSignatureAdapter(
                InterserviceAuthVerifier(secret, previous_secret=prev_secret, nonce_store=nonce_store)
            )
        elif nonce_store is not None:
            nonce_store.close()
    except BaseException:
        if nonce_store is not None:
            nonce_store.close()
        raise

    runtime: Optional[MultiTenantPlatformRuntime] = None
    prev_term = None
    prev_int = None
    signal_installed = False
    try:
        rbac_policy = load_rbac_policy_file(rbac_policy_file) if rbac_policy_file is not None else None
        platform_policy = (
            load_platform_admin_policy_file(platform_admin_policy_file)
            if platform_admin_policy_file is not None
            else None
        )
        runtime = MultiTenantPlatformRuntime(
            data_dir,
            modules_root=modules_root,
            rbac_policy=rbac_policy,
            platform_admin_policy=platform_policy,
            require_registered_tenant=require_registered_tenant,
        )
        app = MultiTenantAsgiAdapter(runtime, signature_verifier=verifier, max_body_bytes=max_body_bytes)
        config = uvicorn.Config(app, host=host, port=port, lifespan='on', log_level='warning')
        server = uvicorn.Server(config)
        server.install_signal_handlers = lambda: None

        def _request_shutdown(_signum, _frame):
            server.should_exit = True
            if runtime is not None:
                runtime.begin_drain()

        prev_term = signal.signal(signal.SIGTERM, _request_shutdown)
        prev_int = signal.signal(signal.SIGINT, _request_shutdown)
        signal_installed = True
        server.run()
    finally:
        if signal_installed:
            signal.signal(signal.SIGTERM, prev_term)
            signal.signal(signal.SIGINT, prev_int)
        try:
            if runtime is not None:
                runtime.close(drain_timeout_seconds=10.0)
        finally:
            if verifier is not None and hasattr(verifier, 'close'):
                verifier.close()
