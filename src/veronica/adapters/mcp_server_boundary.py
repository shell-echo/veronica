"""Pure-stdlib MCP (Model Context Protocol) JSON-RPC 2.0 governed tool host (CT721).

Protocol Revisions supported: `2025-11-25`, `2025-06-18`, `2025-03-26`, `2024-11-05`.
Transport support:
  - HTTP/ASGI: `POST /v1/tenants/<tenant_id>/mcp` (inherits HMAC/Ed25519 + RBAC + tenant isolation)
  - Local stdio: `veronica serve-mcp` (newline-delimited JSON-RPC 2.0 with bounded line cap)

Security & Governance Invariants:
  - Zero third-party dependencies, zero test imports.
  - `tools/list` exposes ONLY currently `active` B08 governed modules (never unadmitted/deprecated/revoked).
  - `tools/call` enforces caller/tenant/RBAC authorization (`module:invoke`), B08 admission/active
    state, dependency closure, and immutable module audit logging via `MultiTenantPlatformRuntime`.
  - Stdio transport never writes logs to `stdout` and enforces bounded line reads (`MAX_MCP_LINE_BYTES`).
  - Honest r36 `maturity` is disclosed in `initialize` and tool `_meta`; MCP hosting does NOT
    constitute formal Gate approval or production readiness.
"""

from __future__ import annotations

import copy
import json
import signal
import sys
from typing import Any, BinaryIO, Callable, Dict, Mapping, Optional, Tuple

from veronica.http_server import MAX_BODY_BYTES


MCP_PROTOCOL_VERSION = '2025-11-25'
MCP_SUPPORTED_VERSIONS: Tuple[str, ...] = ('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05')
MCP_SERVER_NAME = 'veronica-governed-mcp-host'
MCP_SERVER_VERSION = '0.2.0-ap00'
MAX_MCP_LINE_BYTES = MAX_BODY_BYTES

_MODULE_TOOL_ANNOTATIONS: Dict[str, dict] = {
    'echo_governed_module': {
        'title': 'Echo Governed Module',
        'readOnlyHint': True,
        'destructiveHint': False,
        'idempotentHint': True,
        'openWorldHint': False,
    },
    'audit_summary_module': {
        'title': 'Audit Summary Module',
        'readOnlyHint': True,
        'destructiveHint': False,
        'idempotentHint': True,
        'openWorldHint': False,
    },
    'workspace_search_module': {
        'title': 'Workspace Search Module',
        'readOnlyHint': True,
        'destructiveHint': False,
        'idempotentHint': True,
        'openWorldHint': False,
    },
    'json_policy_eval_module': {
        'title': 'JSON Policy Eval Module',
        'readOnlyHint': True,
        'destructiveHint': False,
        'idempotentHint': True,
        'openWorldHint': False,
    },
}


def validate_mcp_protocol_header(headers: Any) -> Optional[str]:
    """Validate HTTP `MCP-Protocol-Version` header; reject duplicates/conflicts/unsupported with ValueError."""
    if headers is None:
        return None
    if isinstance(headers, Mapping):
        pairs = list(headers.items())
    else:
        pairs = list(headers)
    found: list = []
    for k, v in pairs:
        if isinstance(k, str) and k.lower() == 'mcp-protocol-version':
            if not isinstance(v, str) or not v.strip() or ',' in v:
                raise ValueError('mcp-invalid-protocol-version-header')
            found.append(v.strip())
    if not found:
        return None
    if len(found) > 1:
        raise ValueError('mcp-duplicate-protocol-version-header')
    ver = found[0]
    if ver not in MCP_SUPPORTED_VERSIONS:
        raise ValueError(f'mcp-unsupported-protocol-version:{ver}')
    return ver


def mcp_version_capabilities(protocol_version: Optional[str]) -> Tuple[bool, bool]:
    """Return `(include_annotations, include_structured_content)` according to MCP revision matrix."""
    if protocol_version is None:
        # Legacy stateless HTTP callers without header retain structuredContent backward compatibility.
        return True, True
    if protocol_version == '2024-11-05':
        return False, False
    if protocol_version == '2025-03-26':
        return True, False
    return True, True

_B08_GOVERNANCE_DENY_PREFIXES: Tuple[str, ...] = (
    'module-not-admitted',
    'module-not-found',
    'module-dependency-',
    'module-dir-',
    'module-manifest-',
    'module-entrypoint-',
    'module-pointer-',
    'module-id-invalid',
    'formal-admission-',
    'formal-lifecycle-',
    'formal-activation-set-',
    'b08-',
    'multitenant-symlink-forbidden',
)

JSONRPC_PARSE_ERROR = -32700
JSONRPC_INVALID_REQUEST = -32600
JSONRPC_METHOD_NOT_FOUND = -32601
JSONRPC_INVALID_PARAMS = -32602
JSONRPC_GOVERNANCE_DENIED = -32003
JSONRPC_INTERNAL_ERROR = -32603

_MODULE_TOOL_SCHEMAS: Dict[str, Tuple[str, dict]] = {
    'echo_governed_module': (
        'Governed B08 echo verification module returning canonical digest.',
        {
            'type': 'object',
            'properties': {
                'message': {'type': 'string', 'description': 'Message text to echo.'},
            },
            'required': ['message'],
        },
    ),
    'audit_summary_module': (
        'Governed B08 audit summary module (depends on active echo-governed-module).',
        {
            'type': 'object',
            'properties': {
                'entries': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'description': 'Audit entry strings to summarize.',
                },
            },
            'required': ['entries'],
        },
    ),
    'workspace_search_module': (
        'Sandboxed read-only workspace list/read/search module jailed inside VERONICA_WORKSPACE_SEARCH_ROOT.',
        {
            'type': 'object',
            'properties': {
                'action': {'type': 'string', 'enum': ['list', 'read', 'search']},
                'path': {'type': 'string', 'description': 'Relative path inside jailed root.'},
                'query': {'type': 'string', 'description': 'Search substring (for action=search).'},
                'case_sensitive': {'type': 'boolean'},
                'max_bytes': {'type': 'integer', 'minimum': 1, 'maximum': 32768},
                'max_results': {'type': 'integer', 'minimum': 1, 'maximum': 50},
            },
            'required': ['action'],
        },
    ),
    'json_policy_eval_module': (
        'Deterministic in-memory strict-JSON canonical digest, required/forbidden key check, and structural diff module.',
        {
            'type': 'object',
            'properties': {
                'action': {'type': 'string', 'enum': ['digest', 'check_required_keys', 'diff_keys']},
                'document': {'type': 'object'},
                'required_keys': {'type': 'array', 'items': {'type': 'string'}},
                'forbidden_keys': {'type': 'array', 'items': {'type': 'string'}},
                'left': {'type': 'object'},
                'right': {'type': 'object'},
            },
            'required': ['action'],
        },
    ),
}

_FALLBACK_SCHEMA: dict = {'type': 'object', 'additionalProperties': True}


def _jsonrpc_result(req_id: Any, result: dict) -> dict:
    return {'jsonrpc': '2.0', 'id': req_id, 'result': result}


def _jsonrpc_error(req_id: Any, code: int, message: str, data: Optional[dict] = None) -> dict:
    err: dict = {'code': int(code), 'message': str(message)}
    if data is not None:
        err['data'] = data
    return {'jsonrpc': '2.0', 'id': req_id, 'error': err}


def _is_valid_jsonrpc_id(val: Any) -> bool:
    if val is None:
        return True
    return type(val) in (str, int)


def resolve_module_tool_descriptor(mod_entry: Mapping[str, Any]) -> Tuple[str, dict, Optional[dict]]:
    """Resolve authoritative `(description, input_schema, annotations)` for a validated B08 module entry.

    Consumes validated manifest-declared metadata first, falling back to built-in canonical
    descriptors or the generic object fallback schema. Shared across MCP and Agent surfaces.
    """
    mod_dir = str(mod_entry['module_dir'])
    mod_id = str(mod_entry['module_id'])
    ver = str(mod_entry.get('version', '0.1.0'))
    fallback_desc, fallback_schema = _MODULE_TOOL_SCHEMAS.get(
        mod_dir,
        (f'Veronica B08 governed module {mod_id} (v{ver}).', _FALLBACK_SCHEMA),
    )
    raw_desc = mod_entry.get('description')
    desc = raw_desc.strip() if isinstance(raw_desc, str) and raw_desc.strip() else fallback_desc

    raw_schema = mod_entry.get('input_schema')
    schema = copy.deepcopy(raw_schema) if isinstance(raw_schema, dict) else copy.deepcopy(fallback_schema)

    raw_ann = mod_entry.get('annotations')
    if isinstance(raw_ann, dict):
        annotations: Optional[dict] = dict(raw_ann)
    elif mod_dir in _MODULE_TOOL_ANNOTATIONS:
        annotations = dict(_MODULE_TOOL_ANNOTATIONS[mod_dir])
    else:
        annotations = None
    return desc, schema, annotations


def _tool_descriptor_from_module(mod_entry: Mapping[str, Any], *, include_annotations: bool = True) -> dict:
    mod_dir = str(mod_entry['module_dir'])
    mod_id = str(mod_entry['module_id'])
    ver = str(mod_entry.get('version', '0.1.0'))
    desc, schema, annotations = resolve_module_tool_descriptor(mod_entry)
    meta: Dict[str, Any] = {
        'veronica_module_id': mod_id,
        'version': ver,
        'state': mod_entry['state'],
    }
    raw_sel = mod_entry.get('side_effect_level')
    if isinstance(raw_sel, str) and raw_sel:
        meta['side_effect_level'] = raw_sel
    out = {
        'name': mod_dir,
        'description': desc,
        'inputSchema': schema,
        '_meta': meta,
    }
    if include_annotations and annotations is not None:
        out['annotations'] = annotations
    return out


def dispatch_mcp_jsonrpc(
    request_obj: Any,
    *,
    authorize_read: Callable[[], None],
    authorize_invoke: Callable[[], None],
    list_modules: Callable[[], dict],
    invoke_module: Callable[[str, dict], dict],
    maturity: dict,
    propagate_auth_errors: bool = False,
    protocol_version: Optional[str] = None,
) -> Optional[dict]:
    """Validate and dispatch a single MCP JSON-RPC 2.0 request/notification.

    Returns a JSON-RPC 2.0 response dict for requests, or `None` for notifications.
    When `propagate_auth_errors=True` (HTTP/ASGI), caller/tenant/RBAC `PermissionError`
    propagates so the HTTP transport can return HTTP `403`.
    """
    # P1-1: Authenticate/authorize caller BEFORE any JSON-RPC frame validation so cross-tenant
    # and RBAC-denied callers can never receive HTTP 200/202 via malformed frames or notifications.
    try:
        authorize_read()
    except PermissionError as exc:
        if propagate_auth_errors:
            raise
        if type(request_obj) is dict and 'id' not in request_obj:
            return None
        safe_id = request_obj.get('id') if (type(request_obj) is dict and _is_valid_jsonrpc_id(request_obj.get('id'))) else None
        return _jsonrpc_error(safe_id, JSONRPC_GOVERNANCE_DENIED, str(exc))

    if type(request_obj) is not dict:
        return _jsonrpc_error(None, JSONRPC_INVALID_REQUEST, 'jsonrpc-request-must-be-object')

    has_id = 'id' in request_obj
    req_id = request_obj.get('id') if has_id else None
    if has_id and not _is_valid_jsonrpc_id(req_id):
        return _jsonrpc_error(None, JSONRPC_INVALID_REQUEST, 'jsonrpc-invalid-id')

    if request_obj.get('jsonrpc') != '2.0':
        return _jsonrpc_error(req_id if has_id else None, JSONRPC_INVALID_REQUEST, 'jsonrpc-version-must-be-2.0')

    method = request_obj.get('method')
    if type(method) is not str or not method.strip():
        return _jsonrpc_error(req_id if has_id else None, JSONRPC_INVALID_REQUEST, 'jsonrpc-invalid-method')

    params = request_obj.get('params', {})
    if params is None:
        params = {}
    if type(params) is not dict:
        if not has_id:
            return None
        return _jsonrpc_error(req_id, JSONRPC_INVALID_PARAMS, 'jsonrpc-params-must-be-object')

    # JSON-RPC 2.0 notifications (no 'id' member) never produce a response body.
    if not has_id:
        return None

    if method == 'initialize':
        req_ver = params.get('protocolVersion')
        if protocol_version is not None and type(req_ver) is str and req_ver.strip() != protocol_version:
            raise ValueError('mcp-protocol-version-conflict')
        if protocol_version is not None:
            negotiated = protocol_version
        else:
            negotiated = req_ver if (type(req_ver) is str and req_ver in MCP_SUPPORTED_VERSIONS) else MCP_PROTOCOL_VERSION
        return _jsonrpc_result(
            req_id,
            {
                'protocolVersion': negotiated,
                'capabilities': {'tools': {'listChanged': False}},
                'serverInfo': {
                    'name': MCP_SERVER_NAME,
                    'version': MCP_SERVER_VERSION,
                },
                'instructions': (
                    'All tools are Veronica B08 governed modules. Only admitted active modules are exposed; '
                    'revoked or unadmitted calls fail closed and every invocation is recorded in tamper-evident audit stores.'
                ),
                '_meta': {'maturity': maturity},
            },
        )

    if method == 'ping':
        return _jsonrpc_result(req_id, {})

    include_annotations, include_structured = mcp_version_capabilities(protocol_version)

    if method == 'tools/list':
        try:
            mods_res = list_modules()
        except PermissionError as exc:
            if propagate_auth_errors:
                raise
            return _jsonrpc_error(req_id, JSONRPC_GOVERNANCE_DENIED, str(exc))
        active_tools = [
            _tool_descriptor_from_module(m, include_annotations=include_annotations)
            for m in mods_res.get('modules', [])
            if m.get('state') == 'active'
        ]
        return _jsonrpc_result(
            req_id,
            {
                'tools': active_tools,
                '_meta': {
                    'tenant_id': mods_res.get('tenant_id'),
                    'active_tool_count': len(active_tools),
                    'maturity': maturity,
                },
            },
        )

    if method == 'tools/call':
        try:
            authorize_invoke()
        except PermissionError as exc:
            if propagate_auth_errors:
                raise
            return _jsonrpc_error(req_id, JSONRPC_GOVERNANCE_DENIED, str(exc))

        tool_name = params.get('name')
        if type(tool_name) is not str or not tool_name.strip():
            return _jsonrpc_error(req_id, JSONRPC_INVALID_PARAMS, 'mcp-tool-name-invalid')
        arguments = params.get('arguments', {})
        if arguments is None:
            arguments = {}
        if type(arguments) is not dict:
            return _jsonrpc_error(req_id, JSONRPC_INVALID_PARAMS, 'mcp-tool-arguments-must-be-object')

        try:
            inv = invoke_module(tool_name, arguments)
        except PermissionError as exc:
            err_msg = str(exc)
            if err_msg.startswith(('rbac-', 'cross-tenant-', 'cross-principal-')):
                if propagate_auth_errors:
                    raise
                return _jsonrpc_error(req_id, JSONRPC_GOVERNANCE_DENIED, err_msg)
            if err_msg.startswith(_B08_GOVERNANCE_DENY_PREFIXES):
                return _jsonrpc_error(req_id, JSONRPC_GOVERNANCE_DENIED, err_msg)
            return _jsonrpc_result(
                req_id,
                {
                    'content': [{'type': 'text', 'text': f'error: {err_msg}'}],
                    'isError': True,
                },
            )
        except (ValueError, FileNotFoundError) as exc:
            err_msg = str(exc)
            if err_msg.startswith(_B08_GOVERNANCE_DENY_PREFIXES):
                return _jsonrpc_error(req_id, JSONRPC_GOVERNANCE_DENIED, err_msg)
            if err_msg.startswith('invalid-identifier:module_id'):
                return _jsonrpc_error(req_id, JSONRPC_INVALID_PARAMS, err_msg)
            return _jsonrpc_result(
                req_id,
                {
                    'content': [{'type': 'text', 'text': f'error: {err_msg}'}],
                    'isError': True,
                },
            )
        except Exception as exc:
            return _jsonrpc_error(req_id, JSONRPC_INTERNAL_ERROR, f'mcp-internal-error:{type(exc).__name__}')

        mod_result = inv.get('result', {})
        text_payload = json.dumps(mod_result, sort_keys=True, ensure_ascii=False, allow_nan=False)
        tool_out: dict = {
            'content': [{'type': 'text', 'text': text_payload}],
            'isError': False,
            '_meta': {
                'veronica_module_id': inv.get('module_id'),
                'admission_record_digest': inv.get('admission_record_digest'),
                'response_digest': inv.get('response_digest'),
                'maturity': maturity,
            },
        }
        if include_structured:
            tool_out['structuredContent'] = mod_result
        return _jsonrpc_result(req_id, tool_out)

    return _jsonrpc_error(req_id, JSONRPC_METHOD_NOT_FOUND, f'mcp-method-not-found:{method}')


def _reject_non_strict_json_constant(token: str) -> None:
    raise ValueError(f'mcp-non-strict-json-constant:{token}')


def _write_jsonrpc_frame(out_stream: BinaryIO, payload: dict) -> None:
    out_stream.write(
        (json.dumps(payload, separators=(',', ':'), ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8')
    )
    out_stream.flush()


def serve_mcp_stdio_streams(
    in_stream: BinaryIO,
    out_stream: BinaryIO,
    handler: Callable[[Any], Optional[dict]],
    *,
    max_line_bytes: int = MAX_MCP_LINE_BYTES,
    handler_with_version: Optional[Callable[[Any, Optional[str]], Optional[dict]]] = None,
) -> None:
    """Serve bounded newline-delimited strict JSON-RPC 2.0 MCP frames over binary streams."""
    session_protocol_version: Optional[str] = None
    while True:
        raw_line = in_stream.readline(max_line_bytes + 1)
        if not raw_line:
            break
        if len(raw_line) > max_line_bytes:
            if not raw_line.endswith(b'\n'):
                # Drain remainder of oversized line in bounded chunks before returning error
                while True:
                    discard = in_stream.readline(65536)
                    if not discard or discard.endswith(b'\n'):
                        break
            _write_jsonrpc_frame(out_stream, _jsonrpc_error(None, JSONRPC_INVALID_REQUEST, 'mcp-frame-too-large'))
            continue
        stripped = raw_line.strip()
        if not stripped:
            continue
        try:
            req_obj = json.loads(
                stripped.decode('utf-8'),
                parse_constant=_reject_non_strict_json_constant,
            )
        except Exception:
            resp = _jsonrpc_error(None, JSONRPC_PARSE_ERROR, 'mcp-invalid-json')
        else:
            if callable(handler_with_version):
                resp = handler_with_version(req_obj, session_protocol_version)
            else:
                resp = handler(req_obj)
            if (
                isinstance(resp, dict)
                and isinstance(req_obj, dict)
                and req_obj.get('method') == 'initialize'
                and isinstance(resp.get('result'), dict)
                and isinstance(resp['result'].get('protocolVersion'), str)
            ):
                session_protocol_version = resp['result']['protocolVersion']
        if resp is not None:
            _write_jsonrpc_frame(out_stream, resp)


def serve_mcp_stdio(
    runtime: Any,
    *,
    tenant_id: str,
    principal_id: str,
    max_line_bytes: int = MAX_MCP_LINE_BYTES,
) -> None:
    """Run Veronica's governed MCP JSON-RPC 2.0 server over process stdin/stdout."""

    def _stop(signum, frame):
        raise SystemExit(0)

    prev_term = signal.signal(signal.SIGTERM, _stop)
    prev_int = signal.signal(signal.SIGINT, _stop)
    try:
        serve_mcp_stdio_streams(
            sys.stdin.buffer,
            sys.stdout.buffer,
            lambda req_obj: runtime.handle_mcp_jsonrpc(
                tenant_id,
                principal_id,
                tenant_id,
                req_obj,
                propagate_auth_errors=False,
            ),
            handler_with_version=lambda req_obj, pver: runtime.handle_mcp_jsonrpc(
                tenant_id,
                principal_id,
                tenant_id,
                req_obj,
                propagate_auth_errors=False,
                protocol_version=pver,
            ),
            max_line_bytes=max_line_bytes,
        )
    except (KeyboardInterrupt, SystemExit, BrokenPipeError):
        pass
    finally:
        signal.signal(signal.SIGTERM, prev_term)
        signal.signal(signal.SIGINT, prev_int)
