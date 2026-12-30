"""Governed External MCP (Model Context Protocol) Streamable HTTP Client.

Pure Python 3.14+ standard library (zero mandatory external dependencies).
Built strictly on top of `PinnedEgressHttpClient` + `SafeEgressPolicy` so every external
MCP request inherits DNS pinning, SSRF/IMDS/private-IP blocking, zero redirect following,
zero ambient proxy inheritance, TLS hostname verification, and strict byte bounds.

Governance & Security Invariants:
  - Server IDs forbid `_` (`^[a-z0-9][a-z0-9-]{0,31}\\Z`), making `mcp__<server_id>__<tool_name>`
    a strict bijection that can NEVER collide across servers or shadow Veronica built-ins.
  - Every server registration receives a strictly monotonic, unreusable `registration_generation`
    bound into discovered tools and verified before every execution so re-registering the same
    `server_id` immediately invalidates stale activations.
  - `require_read_only=True` by default: tools without `annotations.readOnlyHint is True` or
    with `annotations.destructiveHint is True` are fail-closed excluded from discovery AND
    rejected at `tools/call` time unless explicitly allowed.
  - Strict JSON-RPC 2.0 validation (exact int ID rejecting bool, mutual exclusivity of `result`
    and `error`), complete MCP lifecycle (`initialize` -> `notifications/initialized`), fail-closed
    auth header validation, and post-validation visible-ASCII `Mcp-Session-Id` commits.
  - External MCP outputs are strictly bounded, key-name-aware and value-pattern secret-redacted,
    and wrapped in an explicit untrusted envelope (`external_mcp: True`, `untrusted_content: True`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import ipaddress
import json
import re
import socket
import threading
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse

from veronica.adapters.llm_wire_core import (
    LlmToolDefinition,
    _check_json_depth,
    _reject_nonfinite_json,
    iter_sse_events,
)
from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
    _is_blocked_ip,
)


MCP_CLIENT_PROTOCOL_VERSION = '2025-11-25'
MCP_SUPPORTED_SERVER_VERSIONS = frozenset(('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'))
MAX_MCP_TOOLS_PER_SERVER = 64
MAX_MCP_DESCRIPTION_CHARS = 512
MAX_MCP_SCHEMA_BYTES = 8 * 1024
MAX_MCP_JSON_DEPTH = 16
MAX_MCP_CALL_RESULT_CHARS = 24 * 1024
DEFAULT_MCP_MAX_RESPONSE_BYTES = 256 * 1024
DEFAULT_MCP_TIMEOUT_SECONDS = 15.0

# Forbid `_` inside server_id so `mcp__<server_id>__<remote_tool>` has a unique bijective split (H1).
_SAFE_SERVER_ID_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,31}\Z', re.ASCII)
_SAFE_REMOTE_TOOL_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z', re.ASCII)
_QUALIFIED_MCP_TOOL_RE = re.compile(
    r'^mcp__([a-z0-9][a-z0-9-]{0,31})__([A-Za-z0-9][A-Za-z0-9._-]{0,63})\Z',
    re.ASCII,
)
_SAFE_HEADER_NAME_RE = re.compile(r'^[A-Za-z0-9-]{1,64}\Z', re.ASCII)
# Strict printable ASCII HTTP header field-value (no control chars 0x00..0x1F or 0x7F, no non-ASCII).
_SAFE_HEADER_VALUE_RE = re.compile(r'^[\x21-\x7e](?:[\x20\x21-\x7e]{0,4094}[\x21-\x7e])?\Z', re.ASCII)
# MCP Streamable HTTP session IDs must contain ONLY visible ASCII (0x21..0x7E).
_SAFE_SESSION_ID_RE = re.compile(r'^[\x21-\x7e]{1,128}\Z', re.ASCII)
_CONTROL_CHARS_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
_SENSITIVE_FIELD_RE = re.compile(
    r'(?:pass(?:word|wd)?|secret|token|api[_-]?key|auth(?:orization)?|credential|'
    r'private[_-]?key|cookie|session[_-]?id|access[_-]?key|client[_-]?secret)',
    re.IGNORECASE,
)
_SECRET_SNIPPET_RE = re.compile(
    r'(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|'
    r'Bearer\s+[A-Za-z0-9._~+/=-]{8,}|-----BEGIN [A-Z ]+PRIVATE KEY-----|'
    r'["\']?(?:api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token|client[_-]?secret|'
    r'private[_-]?key|secret[_-]?key|token|secret|password|passwd|credential)["\']?'
    r'\s*[:=]\s*["\']?[^\s,;}"\']{3,}["\']?)',
    re.IGNORECASE,
)


class McpClientError(RuntimeError):
    """Fail-closed governed external MCP client error."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}:{detail}' if detail else code)


def _strip_control_chars(text: str) -> str:
    return _CONTROL_CHARS_RE.sub(' ', text)


def _redact_mcp_text(text: str) -> str:
    cleaned = _strip_control_chars(text)
    return _SECRET_SNIPPET_RE.sub('[REDACTED]', cleaned)


def _redact_mcp_obj(obj: Any, *, depth: int = 0) -> Any:
    if depth > MAX_MCP_JSON_DEPTH + 4:
        return '[truncated]'
    if isinstance(obj, str):
        return _redact_mcp_text(obj)
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for k, v in obj.items():
            ks = str(k)
            if _SENSITIVE_FIELD_RE.search(ks):
                out[ks] = '[REDACTED]'
            else:
                out[ks] = _redact_mcp_obj(v, depth=depth + 1)
        return out
    if isinstance(obj, list):
        return [_redact_mcp_obj(v, depth=depth + 1) for v in obj]
    return obj


def build_qualified_mcp_tool_name(server_id: str, remote_tool_name: str) -> str:
    if not isinstance(server_id, str) or not _SAFE_SERVER_ID_RE.fullmatch(server_id):
        raise ValueError('mcp-invalid-server-id')
    if not isinstance(remote_tool_name, str) or not _SAFE_REMOTE_TOOL_RE.fullmatch(remote_tool_name):
        raise ValueError('mcp-invalid-tool-name')
    return f'mcp__{server_id}__{remote_tool_name}'


def parse_qualified_mcp_tool_name(qualified_name: str) -> Optional[Tuple[str, str]]:
    if not isinstance(qualified_name, str):
        return None
    m = _QUALIFIED_MCP_TOOL_RE.fullmatch(qualified_name)
    if m is None:
        return None
    return m.group(1), m.group(2)


def _default_egress_policy_for_endpoint(
    endpoint_url: str,
    *,
    max_response_bytes: int,
    timeout_seconds: float,
) -> SafeEgressPolicy:
    parsed = urlparse.urlsplit(endpoint_url)
    scheme = (parsed.scheme or '').lower()
    host = (parsed.hostname or '').strip().lower().rstrip('.')
    if scheme != 'https' or not host:
        raise ValueError('mcp-endpoint-requires-https-or-explicit-policy')
    if host == 'localhost' or host.endswith(('.localhost', '.local', '.internal')):
        raise ValueError('mcp-endpoint-private-host-forbidden')
    try:
        lit_ip = ipaddress.ip_address(host)
    except ValueError:
        lit_ip = None
    if lit_ip is None:
        try:
            packed4 = socket.inet_aton(host)
        except OSError:
            packed4 = None
        if packed4 is not None:
            lit_ip = ipaddress.IPv4Address(packed4)
            if _is_blocked_ip(lit_ip, allow_loopback=False, allow_private=False):
                raise ValueError('mcp-endpoint-private-ip-forbidden')
            if str(lit_ip) != host:
                raise ValueError('mcp-endpoint-noncanonical-ip-forbidden')
    if lit_ip is not None and _is_blocked_ip(lit_ip, allow_loopback=False, allow_private=False):
        raise ValueError('mcp-endpoint-private-ip-forbidden')
    port = parsed.port or 443
    return SafeEgressPolicy(
        allowed_schemes=('https',),
        allowed_hosts=(host,),
        allowed_ports=(int(port),),
        allow_public_internet=False,
        allow_private_endpoints=False,
        allow_loopback_hosts=(),
        allow_loopback_ports=(),
        allow_http_for_loopback_only=False,
        max_response_bytes=max(4096, min(int(max_response_bytes), 2 * 1024 * 1024)),
        connect_timeout_seconds=min(5.0, max(0.5, float(timeout_seconds))),
        read_timeout_seconds=max(0.5, float(timeout_seconds)),
    )


@dataclass(frozen=True)
class ExternalMcpServerConfig:
    """Immutable, credential-safe configuration for an external governed MCP server."""

    server_id: str
    endpoint_url: str
    display_name: str = ''
    allowed_tools: Tuple[str, ...] = ()
    denied_tools: Tuple[str, ...] = ()
    require_read_only: bool = True
    timeout_seconds: float = DEFAULT_MCP_TIMEOUT_SECONDS
    max_response_bytes: int = DEFAULT_MCP_MAX_RESPONSE_BYTES
    egress_policy: Optional[SafeEgressPolicy] = None
    auth_header_name: str = ''
    auth_token_provider: Optional[Callable[[], str]] = None
    enabled: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.server_id, str) or not _SAFE_SERVER_ID_RE.fullmatch(self.server_id):
            raise ValueError('mcp-invalid-server-id')
        if not isinstance(self.endpoint_url, str) or not self.endpoint_url.strip():
            raise ValueError('mcp-invalid-endpoint-url')
        parsed = urlparse.urlsplit(self.endpoint_url.strip())
        if parsed.scheme.lower() not in ('https', 'http') or not parsed.hostname:
            raise ValueError('mcp-invalid-endpoint-url')
        if parsed.username or parsed.password:
            raise ValueError('mcp-endpoint-embedded-credentials-forbidden')
        if self.auth_header_name and not _SAFE_HEADER_NAME_RE.fullmatch(self.auth_header_name):
            raise ValueError('mcp-invalid-auth-header-name')
        if self.auth_token_provider is not None and not callable(self.auth_token_provider):
            raise ValueError('mcp-invalid-auth-token-provider')
        if self.auth_token_provider is not None and not self.auth_header_name:
            raise ValueError('mcp-auth-header-name-required')
        if float(self.timeout_seconds) <= 0 or float(self.timeout_seconds) > 120.0:
            raise ValueError('mcp-invalid-timeout')
        if (
            type(self.max_response_bytes) is not int
            or self.max_response_bytes < 4096
            or self.max_response_bytes > 2 * 1024 * 1024
        ):
            raise ValueError('mcp-invalid-max-response-bytes')
        for t in self.allowed_tools:
            if not isinstance(t, str) or not _SAFE_REMOTE_TOOL_RE.fullmatch(t):
                raise ValueError('mcp-invalid-allowed-tool')
        for t in self.denied_tools:
            if not isinstance(t, str) or not _SAFE_REMOTE_TOOL_RE.fullmatch(t):
                raise ValueError('mcp-invalid-denied-tool')

    def effective_egress_policy(self) -> SafeEgressPolicy:
        if self.egress_policy is not None:
            return replace(
                self.egress_policy,
                max_response_bytes=min(self.egress_policy.max_response_bytes, self.max_response_bytes),
                read_timeout_seconds=min(self.egress_policy.read_timeout_seconds, self.timeout_seconds),
            )
        return _default_egress_policy_for_endpoint(
            self.endpoint_url.strip(),
            max_response_bytes=self.max_response_bytes,
            timeout_seconds=self.timeout_seconds,
        )

    def public_summary(self) -> Dict[str, Any]:
        """Credential-free summary safe for diagnostics and listings."""
        parsed = urlparse.urlsplit(self.endpoint_url.strip())
        safe_endpoint = (
            f'{parsed.scheme}://{parsed.hostname}'
            + (f':{parsed.port}' if parsed.port else '')
            + (parsed.path or '')
        )
        return {
            'server_id': self.server_id,
            'display_name': _strip_control_chars(self.display_name or self.server_id)[:80],
            'endpoint': safe_endpoint,
            'enabled': bool(self.enabled),
            'require_read_only': bool(self.require_read_only),
            'allowed_tools_count': len(self.allowed_tools),
            'denied_tools_count': len(self.denied_tools),
            'has_auth': self.auth_token_provider is not None,
        }


@dataclass(frozen=True)
class DiscoveredMcpTool:
    """Validated, namespaced, generation-bound external MCP tool descriptor."""

    server_id: str
    remote_name: str
    qualified_name: str
    description: str
    parameters_json: str
    read_only: bool
    destructive: bool
    idempotent: bool
    registration_generation: int = 0

    def to_tool_definition(self) -> LlmToolDefinition:
        return LlmToolDefinition(
            name=self.qualified_name,
            description=self.description,
            parameters_json=self.parameters_json,
        )


def _header_get_ci(headers: Mapping[str, str], name: str) -> str:
    low = name.lower()
    for k, v in headers.items():
        if isinstance(k, str) and k.lower() == low:
            return str(v)
    return ''


def _validate_and_normalize_schema(raw_schema: Any) -> str:
    if raw_schema is None:
        schema_obj: Dict[str, Any] = {'type': 'object', 'properties': {}}
    elif isinstance(raw_schema, dict):
        _check_json_depth(raw_schema, max_depth=MAX_MCP_JSON_DEPTH)
        schema_type = raw_schema.get('type')
        if schema_type is not None and schema_type != 'object':
            raise McpClientError('mcp-invalid-tool-schema', 'must-be-object')
        schema_obj = dict(raw_schema)
        schema_obj.setdefault('type', 'object')
    else:
        raise McpClientError('mcp-invalid-tool-schema', 'non-object')
    encoded = json.dumps(schema_obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    if len(encoded.encode('utf-8')) > MAX_MCP_SCHEMA_BYTES:
        raise McpClientError('mcp-tool-schema-too-large')
    return encoded


def _matches_exact_int_id(val: Any, expected_id: int) -> bool:
    return type(val) is int and val == expected_id


def _extract_jsonrpc_message_from_response(
    *,
    status: int,
    resp_headers: Mapping[str, str],
    raw_bytes: bytes,
    expected_id: int,
    max_bytes: int,
) -> Dict[str, Any]:
    if status < 200 or status >= 300:
        raise McpClientError(f'mcp-http-error:{status}')
    if len(raw_bytes) > max_bytes:
        raise McpClientError('mcp-response-too-large')
    ctype = _header_get_ci(resp_headers, 'content-type').lower()

    payload_obj: Any = None
    if 'text/event-stream' in ctype:
        def _iter_once():
            yield raw_bytes

        matched: Optional[Dict[str, Any]] = None
        for sse_ev in iter_sse_events(_iter_once(), max_total_bytes=max_bytes):
            data = str(sse_ev.get('data') or '').strip()
            if not data or data == '[DONE]':
                continue
            try:
                msg = json.loads(data, parse_constant=_reject_nonfinite_json)
                _check_json_depth(msg, max_depth=MAX_MCP_JSON_DEPTH + 4)
            except Exception as exc:
                raise McpClientError('mcp-invalid-sse-json') from exc
            if not isinstance(msg, dict):
                raise McpClientError('mcp-invalid-jsonrpc-envelope')
            if _matches_exact_int_id(msg.get('id'), expected_id) and (('result' in msg) or ('error' in msg)):
                matched = msg
                break
        if matched is None:
            raise McpClientError('mcp-missing-jsonrpc-response')
        payload_obj = matched
    else:
        try:
            payload_obj = json.loads(raw_bytes.decode('utf-8'), parse_constant=_reject_nonfinite_json)
            _check_json_depth(payload_obj, max_depth=MAX_MCP_JSON_DEPTH + 4)
        except Exception as exc:
            raise McpClientError('mcp-invalid-json') from exc

    if not isinstance(payload_obj, dict) or payload_obj.get('jsonrpc') != '2.0':
        raise McpClientError('mcp-invalid-jsonrpc-envelope')
    if not _matches_exact_int_id(payload_obj.get('id'), expected_id):
        raise McpClientError('mcp-jsonrpc-id-mismatch')
    has_result = 'result' in payload_obj
    has_error = 'error' in payload_obj
    # JSON-RPC 2.0 requires `result` and `error` to be strictly mutually exclusive (M3).
    if has_result == has_error:
        raise McpClientError('mcp-invalid-jsonrpc-envelope')
    if has_error:
        err_obj = payload_obj['error']
        if not isinstance(err_obj, dict):
            raise McpClientError('mcp-invalid-jsonrpc-envelope')
        err_code = err_obj.get('code', 'unknown')
        raise McpClientError('mcp-jsonrpc-error', str(err_code))
    res = payload_obj.get('result')
    if not isinstance(res, dict):
        raise McpClientError('mcp-invalid-jsonrpc-result')
    return res


class GovernedMcpClient:
    """Thread-safe, SSRF-pinned Streamable HTTP MCP client for one external server."""

    def __init__(self, config: ExternalMcpServerConfig, *, registration_generation: int = 1) -> None:
        self._config = config
        self._registration_generation = int(registration_generation)
        self._http = PinnedEgressHttpClient(config.effective_egress_policy())
        self._lock = threading.Lock()
        self._init_lock = threading.Lock()
        self._req_seq = 0
        self._initialized = False
        self._session_id: str = ''
        self._negotiated_version: str = MCP_CLIENT_PROTOCOL_VERSION
        self._server_info: Dict[str, Any] = {}
        self._discovered_tools: Dict[str, DiscoveredMcpTool] = {}
        self._closed = False

    @property
    def config(self) -> ExternalMcpServerConfig:
        return self._config

    @property
    def registration_generation(self) -> int:
        return self._registration_generation

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._initialized = False
            self._session_id = ''
            self._discovered_tools.clear()

    def _next_id(self) -> int:
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-client-closed')
            self._req_seq += 1
            return self._req_seq

    def _build_headers(self) -> Dict[str, str]:
        with self._lock:
            sid = self._session_id
            proto_ver = self._negotiated_version
        headers: Dict[str, str] = {
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream',
            'MCP-Protocol-Version': proto_ver,
        }
        if sid:
            headers['Mcp-Session-Id'] = sid
        if self._config.auth_token_provider is not None and self._config.auth_header_name:
            raw_tok = self._config.auth_token_provider()
            if (
                not isinstance(raw_tok, str)
                or not raw_tok
                or any(ord(ch) < 0x20 or ord(ch) >= 0x7F for ch in raw_tok)
            ):
                raise McpClientError('mcp-invalid-auth-token')
            tok_clean = raw_tok.strip()
            if not _SAFE_HEADER_VALUE_RE.fullmatch(tok_clean):
                raise McpClientError('mcp-invalid-auth-token')
            headers[self._config.auth_header_name] = tok_clean
        return headers

    def _commit_session_id_if_valid(self, resp_headers: Mapping[str, str]) -> None:
        raw_sid = _header_get_ci(resp_headers, 'mcp-session-id')
        if not raw_sid:
            return
        if not _SAFE_SESSION_ID_RE.fullmatch(raw_sid):
            raise McpClientError('mcp-invalid-session-id-header')
        with self._lock:
            self._session_id = raw_sid

    def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self._config.enabled:
            raise McpClientError('mcp-server-disabled')
        req_id = self._next_id()
        body_obj: Dict[str, Any] = {'jsonrpc': '2.0', 'id': req_id, 'method': method}
        if params is not None:
            body_obj['params'] = params
        raw_body = json.dumps(body_obj, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
        headers = self._build_headers()
        try:
            status, resp_headers, raw_resp = self._http.request_bytes(
                'POST',
                self._config.endpoint_url.strip(),
                body=raw_body,
                headers=headers,
                timeout=self._config.timeout_seconds,
            )
        except SandboxEgressError as eg_err:
            raise McpClientError('mcp-egress-blocked', eg_err.code) from eg_err
        except McpClientError:
            raise
        except Exception as exc:
            raise McpClientError('mcp-transport-error', type(exc).__name__) from exc

        # Validate HTTP status & JSON-RPC envelope BEFORE committing `Mcp-Session-Id` (M3).
        result = _extract_jsonrpc_message_from_response(
            status=status,
            resp_headers=resp_headers,
            raw_bytes=raw_resp,
            expected_id=req_id,
            max_bytes=self._config.max_response_bytes,
        )
        self._commit_session_id_if_valid(resp_headers)
        return result

    def _send_notification(self, method: str, params: Optional[Dict[str, Any]] = None) -> None:
        if not self._config.enabled:
            raise McpClientError('mcp-server-disabled')
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-client-closed')
        body_obj: Dict[str, Any] = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            body_obj['params'] = params
        raw_body = json.dumps(body_obj, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
        headers = self._build_headers()
        try:
            status, resp_headers, raw_resp = self._http.request_bytes(
                'POST',
                self._config.endpoint_url.strip(),
                body=raw_body,
                headers=headers,
                timeout=self._config.timeout_seconds,
            )
        except SandboxEgressError as eg_err:
            raise McpClientError('mcp-egress-blocked', eg_err.code) from eg_err
        except McpClientError:
            raise
        except Exception as exc:
            raise McpClientError('mcp-transport-error', type(exc).__name__) from exc
        if status not in (200, 202, 204):
            raise McpClientError(f'mcp-http-error:{status}')
        if len(raw_resp) > self._config.max_response_bytes:
            raise McpClientError('mcp-response-too-large')
        self._commit_session_id_if_valid(resp_headers)

    def _ensure_initialized(self) -> None:
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-client-closed')
            if self._initialized:
                return
        self.initialize()

    def initialize(self) -> Dict[str, Any]:
        with self._init_lock:
            with self._lock:
                if self._closed:
                    raise McpClientError('mcp-client-closed')
                if self._initialized:
                    return {
                        'server_id': self._config.server_id,
                        'protocolVersion': self._negotiated_version,
                        'serverInfo': dict(self._server_info),
                    }
            res = self._rpc(
                'initialize',
                {
                    'protocolVersion': MCP_CLIENT_PROTOCOL_VERSION,
                    'capabilities': {},
                    'clientInfo': {'name': 'veronica-governed-mcp-client', 'version': '0.3.0'},
                },
            )
            server_ver = str(res.get('protocolVersion') or '').strip()
            if server_ver not in MCP_SUPPORTED_SERVER_VERSIONS:
                raise McpClientError('mcp-unsupported-server-version', server_ver or 'missing')
            s_info = dict(res['serverInfo']) if isinstance(res.get('serverInfo'), dict) else {}
            with self._lock:
                self._negotiated_version = server_ver
                self._server_info = s_info
            # Complete MCP lifecycle handshake with `notifications/initialized` (HTTP 200/202/204).
            self._send_notification('notifications/initialized')
            with self._lock:
                self._initialized = True
            return {
                'server_id': self._config.server_id,
                'protocolVersion': server_ver,
                'serverInfo': dict(s_info),
            }

    def _is_remote_tool_permitted(
        self,
        remote_name: str,
        *,
        read_only: bool,
        destructive: bool,
    ) -> bool:
        if not _SAFE_REMOTE_TOOL_RE.fullmatch(remote_name):
            return False
        if self._config.denied_tools and remote_name in self._config.denied_tools:
            return False
        if self._config.allowed_tools and remote_name not in self._config.allowed_tools:
            return False
        if self._config.require_read_only:
            if not read_only or destructive:
                return False
        return True

    def list_tools(self, *, force_refresh: bool = False) -> Tuple[DiscoveredMcpTool, ...]:
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-client-closed')
            if not force_refresh and self._initialized and self._discovered_tools:
                return tuple(self._discovered_tools.values())
        self._ensure_initialized()

        res = self._rpc('tools/list', {})
        raw_tools = res.get('tools')
        if type(raw_tools) is not list:
            raise McpClientError('mcp-invalid-tools-list')

        discovered: Dict[str, DiscoveredMcpTool] = {}
        for item in raw_tools[:MAX_MCP_TOOLS_PER_SERVER]:
            if not isinstance(item, dict):
                continue
            remote_name = item.get('name')
            if not isinstance(remote_name, str) or not _SAFE_REMOTE_TOOL_RE.fullmatch(remote_name):
                continue
            ann = item.get('annotations') if isinstance(item.get('annotations'), dict) else {}
            read_only = ann.get('readOnlyHint') is True
            destructive = ann.get('destructiveHint') is True
            idempotent = ann.get('idempotentHint') is True
            if not self._is_remote_tool_permitted(remote_name, read_only=read_only, destructive=destructive):
                continue
            try:
                schema_json = _validate_and_normalize_schema(item.get('inputSchema'))
            except McpClientError:
                continue
            raw_desc = str(item.get('description') or f'External MCP tool {remote_name}')
            safe_desc = _strip_control_chars(raw_desc).strip()[:MAX_MCP_DESCRIPTION_CHARS]
            if not safe_desc:
                safe_desc = f'External MCP tool {remote_name}'
            qname = build_qualified_mcp_tool_name(self._config.server_id, remote_name)
            discovered[remote_name] = DiscoveredMcpTool(
                server_id=self._config.server_id,
                remote_name=remote_name,
                qualified_name=qname,
                description=f'[External MCP:{self._config.server_id}] {safe_desc}',
                parameters_json=schema_json,
                read_only=read_only,
                destructive=destructive,
                idempotent=idempotent,
                registration_generation=self._registration_generation,
            )
        with self._lock:
            self._discovered_tools = dict(discovered)
        return tuple(discovered.values())

    def call_tool(
        self,
        remote_name: str,
        arguments: Mapping[str, Any],
        *,
        expected_read_only: Optional[bool] = None,
    ) -> Dict[str, Any]:
        if not isinstance(remote_name, str) or not _SAFE_REMOTE_TOOL_RE.fullmatch(remote_name):
            raise McpClientError('mcp-invalid-tool-name')
        if not isinstance(arguments, Mapping):
            raise McpClientError('mcp-invalid-arguments')
        if not self._config.enabled:
            raise PermissionError(f'mcp-server-disabled:{self._config.server_id}')
        self._ensure_initialized()
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-client-closed')
            desc = self._discovered_tools.get(remote_name)
        if desc is None:
            self.list_tools(force_refresh=True)
            with self._lock:
                desc = self._discovered_tools.get(remote_name)
        if desc is None or not self._is_remote_tool_permitted(
            remote_name, read_only=desc.read_only, destructive=desc.destructive
        ):
            raise PermissionError(f'mcp-tool-not-permitted:{self._config.server_id}:{remote_name}')
        if expected_read_only is True and (not desc.read_only or desc.destructive):
            raise PermissionError(f'mcp-tool-policy-changed:{self._config.server_id}:{remote_name}')

        args_clean = json.loads(
            json.dumps(dict(arguments), sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False),
            parse_constant=_reject_nonfinite_json,
        )
        _check_json_depth(args_clean, max_depth=MAX_MCP_JSON_DEPTH)

        res = self._rpc('tools/call', {'name': remote_name, 'arguments': args_clean})
        is_err = bool(res.get('isError', False))
        raw_content = res.get('content')
        text_parts: List[str] = []
        if isinstance(raw_content, list):
            for blk in raw_content[:16]:
                if isinstance(blk, dict) and blk.get('type') == 'text' and isinstance(blk.get('text'), str):
                    text_parts.append(_redact_mcp_text(blk['text']))
        combined_text = '\n'.join(text_parts)
        truncated = len(combined_text) > MAX_MCP_CALL_RESULT_CHARS
        if truncated:
            combined_text = combined_text[:MAX_MCP_CALL_RESULT_CHARS] + '...[truncated]'

        envelope: Dict[str, Any] = {
            'ok': not is_err,
            'external_mcp': True,
            'untrusted_content': True,
            'server_id': self._config.server_id,
            'tool_name': desc.qualified_name,
            'remote_tool_name': remote_name,
            'content': combined_text,
            'truncated': truncated,
        }
        if is_err:
            envelope['error'] = 'mcp-tool-returned-error'
        elif isinstance(res.get('structuredContent'), dict):
            redacted_sc = _redact_mcp_obj(res['structuredContent'])
            sc_raw = json.dumps(
                redacted_sc,
                sort_keys=True,
                separators=(',', ':'),
                ensure_ascii=False,
                allow_nan=False,
            )
            if len(sc_raw) <= MAX_MCP_CALL_RESULT_CHARS:
                envelope['structured_content'] = json.loads(sc_raw, parse_constant=_reject_nonfinite_json)
        return envelope


class GovernedMcpClientRegistry:
    """Tenant-isolated registry of governed external MCP server clients with monotonic generations."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._clients: Dict[str, Dict[str, GovernedMcpClient]] = {}
        self._gen_seq: int = 0
        self._closed = False

    def register_server(self, tenant_id: str, config: ExternalMcpServerConfig) -> Dict[str, Any]:
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-registry-closed')
            next_gen = self._gen_seq + 1
            # Construct & validate the candidate client BEFORE mutating registry state or closing
            # any existing live client so failed re-registrations leave active servers intact (M3).
            new_client = GovernedMcpClient(config, registration_generation=next_gen)
            summary = config.public_summary()
            summary['registration_generation'] = next_gen
            self._gen_seq = next_gen
            tmap = self._clients.setdefault(tenant_id, {})
            prev = tmap.get(config.server_id)
            tmap[config.server_id] = new_client
            if prev is not None:
                prev.close()
            return summary

    def unregister_server(self, tenant_id: str, server_id: str) -> bool:
        with self._lock:
            tmap = self._clients.get(tenant_id)
            if not tmap or server_id not in tmap:
                return False
            cli = tmap.pop(server_id)
            cli.close()
            if not tmap:
                self._clients.pop(tenant_id, None)
            return True

    def list_servers(self, tenant_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            tmap = self._clients.get(tenant_id, {})
            out: List[Dict[str, Any]] = []
            for cli in tmap.values():
                s = cli.config.public_summary()
                s['registration_generation'] = cli.registration_generation
                out.append(s)
            return out

    def discover_tools(
        self,
        tenant_id: str,
        *,
        allowed_server_ids: Optional[Sequence[str]] = None,
        force_refresh: bool = False,
    ) -> Tuple[List[DiscoveredMcpTool], List[Dict[str, Any]]]:
        with self._lock:
            if self._closed:
                return [], []
            tmap = dict(self._clients.get(tenant_id, {}))
        allow_set = set(allowed_server_ids) if allowed_server_ids is not None else None
        tools: List[DiscoveredMcpTool] = []
        errors: List[Dict[str, Any]] = []
        for sid, cli in sorted(tmap.items()):
            if not cli.config.enabled:
                continue
            if allow_set is not None and sid not in allow_set:
                continue
            try:
                tools.extend(cli.list_tools(force_refresh=force_refresh))
            except Exception as exc:
                errors.append({'server_id': sid, 'error': getattr(exc, 'code', type(exc).__name__)})
        return tools, errors

    def call_bound_tool(
        self,
        tenant_id: str,
        *,
        server_id: str,
        remote_name: str,
        expected_generation: int,
        expected_read_only: Optional[bool],
        arguments: Mapping[str, Any],
    ) -> Dict[str, Any]:
        """Invoke a pre-bound external MCP tool, verifying server registration generation & policy."""
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-registry-closed')
            cli = self._clients.get(tenant_id, {}).get(server_id)
        if cli is None or not cli.config.enabled:
            raise PermissionError(f'mcp-server-not-registered:{server_id}')
        if cli.registration_generation != int(expected_generation):
            raise PermissionError(f'mcp-server-generation-changed:{server_id}')
        return cli.call_tool(remote_name, arguments, expected_read_only=expected_read_only)

    def call_qualified_tool(self, tenant_id: str, qualified_name: str, arguments: Mapping[str, Any]) -> Dict[str, Any]:
        parsed = parse_qualified_mcp_tool_name(qualified_name)
        if parsed is None:
            raise ValueError('mcp-invalid-qualified-tool-name')
        server_id, remote_name = parsed
        with self._lock:
            if self._closed:
                raise McpClientError('mcp-registry-closed')
            cli = self._clients.get(tenant_id, {}).get(server_id)
        if cli is None or not cli.config.enabled:
            raise PermissionError(f'mcp-server-not-registered:{server_id}')
        return cli.call_tool(remote_name, arguments)

    def close(self) -> None:
        with self._lock:
            self._closed = True
            for tmap in self._clients.values():
                for cli in tmap.values():
                    try:
                        cli.close()
                    except Exception:
                        pass
            self._clients.clear()
