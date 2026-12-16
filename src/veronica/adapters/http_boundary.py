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
import json
import os
from pathlib import Path
import signal
from typing import Any, Callable, Coroutine, Iterator, Mapping, Optional, Tuple

from veronica.adapters.ed25519_boundary import (
    Ed25519SignatureAdapter,
    load_ed25519_public_keys_file,
)
from veronica.adapters.postgres_store_boundary import PostgresNonceStore
from veronica.adapters.rbac_boundary import load_rbac_policy_file
from veronica.adapters.llm_provider_boundary import LlmProviderError
from veronica.adapters.signature_boundary import (
    HmacSignatureAdapter,
    InMemoryNonceStore,
    NonceStorePort,
    SignatureVerificationError,
    SignatureVerifierPort,
)
from veronica.multi_process_topology import (
    PREVIOUS_SECRET_ENV_VAR,
    SECRET_ENV_VAR,
    InterserviceAuthVerifier,
)
from veronica.tenant_runtime import (
    AGENT_POSTGRES_DSN_ENV_VAR,
    MAX_BODY_BYTES,
    POSTGRES_DSN_ENV_VAR,
    PROMETHEUS_CONTENT_TYPE,
    MultiTenantPlatformRuntime,
    WorkOrderMetadataCorruptedError,
    WorkOrderNotFoundError,
    _MultiTenantMetrics,
    build_openapi_schema,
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
        self._map = {}
        for k, v in pairs:
            self._map[k.lower()] = v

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


@dataclass(frozen=True)
class HttpAdapterResponse:
    """Immutable, framework-free normalized HTTP response."""

    status_code: int
    headers: Tuple[Tuple[str, str], ...]
    body: bytes

    @classmethod
    def json_response(cls, status_code: int, payload: dict) -> 'HttpAdapterResponse':
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode('utf-8')
        return cls(
            status_code=status_code,
            headers=(
                ('content-type', 'application/json; charset=utf-8'),
                ('content-length', str(len(raw))),
            ),
            body=raw,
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
    def empty_response(cls, status_code: int) -> 'HttpAdapterResponse':
        return cls(
            status_code=status_code,
            headers=(('content-length', '0'),),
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
    path = str(scope.get('path', '/'))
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
    ) -> None:
        if type(max_body_bytes) is not int or max_body_bytes <= 0:
            raise ValueError('asgi-invalid-max-body-bytes')
        self._runtime = runtime
        self._signature_verifier = signature_verifier
        self._max_body_bytes = max_body_bytes
        self._metrics = _MultiTenantMetrics()

    def _verify_signature(
        self,
        req: HttpAdapterRequest,
        headers: Mapping[str, str],
        raw_body: bytes,
        *,
        bind_caller_headers: bool = True,
    ) -> None:
        if self._signature_verifier is None:
            return
        extra = ('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id') if bind_caller_headers else ()
        self._signature_verifier.verify_request(
            req.method.upper(),
            req.path,
            headers,
            raw_body,
            extra_signed_headers=extra,
        )

    @staticmethod
    def _require_caller_headers(headers: Mapping[str, str]) -> Tuple[str, str]:
        c_tenant = headers.get('X-Veronica-Tenant-Id')
        c_principal = headers.get('X-Veronica-Principal-Id')
        if not c_tenant or not c_principal:
            raise SignatureVerificationError('auth-tenant-headers-missing')
        return c_tenant, c_principal

    def handle_request(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        """Synchronously dispatch a normalized `HttpAdapterRequest` to the runtime."""
        method = req.method.upper()
        if method == 'GET':
            resp = self._handle_get(req)
        elif method == 'POST':
            resp = self._handle_post(req)
        elif method == 'DELETE':
            resp = self._handle_delete(req)
        else:
            resp = HttpAdapterResponse.json_response(405, {'error': 'method-not-allowed', 'method': method})
        self._metrics.record_response(resp.status_code)
        return resp

    def _handle_get(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        headers = req.header_map()
        path_only = req.path.split('?', 1)[0]
        try:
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
            parts = [p for p in req.path.split('/') if p]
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
        except SignatureVerificationError as exc:
            return HttpAdapterResponse.json_response(401, {'error': str(exc)})
        except PermissionError as exc:
            return HttpAdapterResponse.json_response(403, {'error': str(exc)})
        except (WorkOrderNotFoundError, FileNotFoundError) as exc:
            return HttpAdapterResponse.json_response(404, {'error': str(exc)})
        except ValueError as exc:
            return HttpAdapterResponse.json_response(400, {'error': str(exc)})
        except WorkOrderMetadataCorruptedError as exc:
            return HttpAdapterResponse.json_response(500, {'error': str(exc)})
        except Exception as exc:
            return HttpAdapterResponse.json_response(500, {'error': f'internal-error:{type(exc).__name__}'})

    def _handle_post(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        if len(req.body) > self._max_body_bytes:
            return HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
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
            parts = [p for p in req.path.split('/') if p]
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
                and parts[6] == 'turns'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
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
                len(parts) == 4
                and parts[0] == 'v1'
                and parts[1] == 'tenants'
                and parts[3] == 'mcp'
            ):
                c_tenant, c_principal = self._require_caller_headers(headers)
                mcp_resp = self._runtime.handle_mcp_jsonrpc(
                    c_tenant,
                    c_principal,
                    parts[2],
                    payload,
                    propagate_auth_errors=True,
                )
                if mcp_resp is None:
                    return HttpAdapterResponse.empty_response(202)
                if (
                    isinstance(payload, dict)
                    and payload.get('method') == 'tools/call'
                    and isinstance(mcp_resp.get('result'), dict)
                    and mcp_resp['result'].get('isError') is False
                ):
                    self._metrics.record_module_invocation()
                return HttpAdapterResponse.json_response(200, mcp_resp)
            return HttpAdapterResponse.json_response(404, {'error': 'not-found', 'path': req.path})
        except SignatureVerificationError as exc:
            return HttpAdapterResponse.json_response(401, {'error': str(exc)})
        except PermissionError as exc:
            return HttpAdapterResponse.json_response(403, {'error': str(exc)})
        except (WorkOrderNotFoundError, FileNotFoundError) as exc:
            return HttpAdapterResponse.json_response(404, {'error': str(exc)})
        except ValueError as exc:
            return HttpAdapterResponse.json_response(400, {'error': str(exc)})
        except LlmProviderError as exc:
            return HttpAdapterResponse.json_response(502, {'error': str(exc)})
        except WorkOrderMetadataCorruptedError as exc:
            return HttpAdapterResponse.json_response(500, {'error': str(exc)})
        except Exception as exc:
            return HttpAdapterResponse.json_response(500, {'error': f'internal-error:{type(exc).__name__}'})

    def _handle_delete(self, req: HttpAdapterRequest) -> HttpAdapterResponse:
        parts = [p for p in req.path.split('/') if p]
        if not (
            len(parts) == 6
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'agent'
            and parts[4] == 'sessions'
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
            res = self._runtime.delete_agent_session(c_tenant, c_principal, parts[2], parts[5], payload)
            return HttpAdapterResponse.json_response(200, res)
        except SignatureVerificationError as exc:
            return HttpAdapterResponse.json_response(401, {'error': str(exc)})
        except PermissionError as exc:
            return HttpAdapterResponse.json_response(403, {'error': str(exc)})
        except ValueError as exc:
            return HttpAdapterResponse.json_response(400, {'error': str(exc)})
        except Exception as exc:
            return HttpAdapterResponse.json_response(500, {'error': f'internal-error:{type(exc).__name__}'})

    async def _read_asgi_body(
        self,
        receive: Callable[[], Coroutine[Any, Any, Mapping[str, Any]]],
    ) -> bytes:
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
            if total > self._max_body_bytes:
                raise MaxRequestBodyExceededError('request-body-too-large')
            if chunk:
                chunks.append(bytes(chunk))
            if not event.get('more_body', False):
                break
        return b''.join(chunks)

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
                        await asyncio.to_thread(self._runtime.close)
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

        if scope_type != 'http':
            raise ValueError(f'asgi-unsupported-scope-type:{scope_type}')

        method = str(scope.get('method', 'GET')).upper()
        raw_path = _reconstruct_raw_path(scope)
        headers = _decode_asgi_headers(scope.get('headers', ()))

        try:
            body = await self._read_asgi_body(receive) if method in ('POST', 'DELETE') else b''
        except _ClientDisconnectedError:
            return
        except MaxRequestBodyExceededError:
            self._metrics.record_response(413)
            resp = HttpAdapterResponse.json_response(413, {'error': 'request-body-too-large'})
        else:
            req = HttpAdapterRequest(method=method, path=raw_path, headers=headers, body=body)
            resp = await asyncio.to_thread(self.handle_request, req)

        await send({
            'type': 'http.response.start',
            'status': resp.status_code,
            'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in resp.headers],
        })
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
            verifier = Ed25519SignatureAdapter(pubkeys, nonce_store=nonce_store)
        elif require_hmac:
            secret = os.environ.get(SECRET_ENV_VAR, '')
            if not secret:
                raise ValueError(f'asgi-hmac-secret-env-missing:{SECRET_ENV_VAR}')
            prev_secret = os.environ.get(PREVIOUS_SECRET_ENV_VAR) or None
            # Validate HMAC secrets before connecting PostgresNonceStore or starting its thread.
            InterserviceAuthVerifier(secret, previous_secret=prev_secret, nonce_store=None)
            if isinstance(nonce_store, PostgresNonceStore):
                nonce_store.verify_startup()
            hmac_nonce_store = nonce_store if nonce_store is not None else InMemoryNonceStore(max_entries=100_000)
            verifier = HmacSignatureAdapter(
                InterserviceAuthVerifier(secret, previous_secret=prev_secret, nonce_store=hmac_nonce_store)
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
        runtime = MultiTenantPlatformRuntime(data_dir, modules_root=modules_root, rbac_policy=rbac_policy)
        app = MultiTenantAsgiAdapter(runtime, signature_verifier=verifier, max_body_bytes=max_body_bytes)
        config = uvicorn.Config(app, host=host, port=port, lifespan='on', log_level='warning')
        server = uvicorn.Server(config)
        server.install_signal_handlers = lambda: None

        def _request_shutdown(_signum, _frame):
            server.should_exit = True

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
                runtime.close()
        finally:
            if verifier is not None and hasattr(verifier, 'close'):
                verifier.close()
