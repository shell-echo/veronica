"""Zero-dependency HTTP adapter integrating shell-echo/sandbox as Veronica's default security sandbox.

Architecture boundary:
- Consumed by `MultiTenantRuntime` via the `SandboxProviderPort` protocol.
- Uses Python standard library only (`urllib.request`, `hashlib`, `json`, `ipaddress`).
- Enforces SSRF scheme/host validation, no-redirect bearer isolation, bounded exec payload caps,
  and deterministic tenant+session scoped workspace IDs (`vrn-<sha256[:24]>`).
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Protocol, Sequence, Tuple, runtime_checkable

SANDBOX_BASE_URL_ENV_VAR = 'VERONICA_SANDBOX_BASE_URL'
SANDBOX_TOKEN_ENV_VAR = 'VERONICA_SANDBOX_TOKEN'
SANDBOX_TIMEOUT_ENV_VAR = 'VERONICA_SANDBOX_TIMEOUT_SECONDS'

MAX_EXEC_COMMAND_BYTES = 32 * 1024
MAX_EXEC_TIMEOUT_SECONDS = 300
DEFAULT_HTTP_TIMEOUT_SECONDS = 30.0
MAX_RESPONSE_BODY_BYTES = 2 * 1024 * 1024

_CAPABILITY_ID_RE = re.compile(r'^[a-z](?:[a-z0-9-]{0,30}[a-z0-9])?$')
_SAFE_SEGMENT_RE = re.compile(r'^[A-Za-z0-9._-]{1,128}$')
_VALID_ACCESS_MODES = ('view', 'control')


class SandboxBoundaryError(RuntimeError):
    """Structured error raised across the sandbox adapter boundary."""

    def __init__(self, status_code: int, error_code: str, detail: str = '') -> None:
        super().__init__(detail or error_code)
        self.status_code = int(status_code)
        self.error_code = str(error_code)
        self.detail = str(detail or error_code)


def derive_sandbox_workspace_id(tenant_id: str, session_id: str) -> str:
    """Derive a deterministic, collision-resistant, path-safe sandbox workspace ID."""
    t_clean = str(tenant_id or '').strip()
    s_clean = str(session_id or '').strip()
    if not t_clean or not s_clean:
        raise ValueError('sandbox-invalid-tenant-or-session-id')
    canonical = f'veronica-sandbox-v1:{len(t_clean)}:{t_clean}:{len(s_clean)}:{s_clean}'
    digest = hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:24]
    return f'vrn-{digest}'


def validate_sandbox_capability(capability: str) -> str:
    if not isinstance(capability, str) or not _CAPABILITY_ID_RE.fullmatch(capability.strip()):
        raise ValueError('sandbox-invalid-capability-id')
    return capability.strip()


def validate_sandbox_access_mode(access_mode: Optional[str]) -> Optional[str]:
    if access_mode is None:
        return None
    if not isinstance(access_mode, str) or access_mode.strip() not in _VALID_ACCESS_MODES:
        raise ValueError('sandbox-invalid-access-mode')
    return access_mode.strip()


def validate_sandbox_segment(value: str, error_code: str = 'sandbox-invalid-segment') -> str:
    if not isinstance(value, str) or not value or value in ('.', '..') or not _SAFE_SEGMENT_RE.fullmatch(value):
        raise ValueError(error_code)
    return value


def _is_loopback_host(host: str) -> bool:
    if host == 'localhost':
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _validate_http_or_https_url(raw_url: str, *, allow_query: bool, error_prefix: str) -> str:
    raw = str(raw_url or '').strip()
    if not raw or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError(f'{error_prefix}-invalid-url')
    parsed = urllib.parse.urlparse(raw)
    scheme = (parsed.scheme or '').lower()
    host = (parsed.hostname or '').strip().lower()
    if scheme not in ('http', 'https') or not host:
        raise ValueError(f'{error_prefix}-invalid-url')
    if parsed.username or parsed.password:
        raise ValueError(f'{error_prefix}-must-not-embed-credentials')
    if parsed.fragment:
        raise ValueError(f'{error_prefix}-fragment-disallowed')
    if not allow_query and parsed.query:
        raise ValueError(f'{error_prefix}-query-disallowed')
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f'{error_prefix}-invalid-port') from exc
    if port is not None and not (1 <= port <= 65535):
        raise ValueError(f'{error_prefix}-invalid-port')
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None:
        if ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast:
            raise ValueError(f'{error_prefix}-disallowed-ip-range')
    if scheme == 'http' and not _is_loopback_host(host):
        raise ValueError(f'{error_prefix}-http-requires-loopback-host')
    return raw


def validate_sandbox_base_url(base_url: str) -> str:
    """Allow HTTPS (non-link-local/unspecified/multicast) and HTTP only for explicit loopback hosts."""
    return _validate_http_or_https_url(base_url, allow_query=False, error_prefix='sandbox-base').rstrip('/')


def validate_sandbox_grant_url(url: str) -> str:
    """Validate upstream Web Gateway grant redeem URLs before returning to browser clients (XSS/SSRF guard)."""
    return _validate_http_or_https_url(url, allow_query=True, error_prefix='sandbox-grant-url')


def _format_if_match(value: Optional[str | int]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError('sandbox-invalid-if-match')
    if isinstance(value, int):
        if value <= 0:
            raise ValueError('sandbox-invalid-if-match')
        return f'"{value}"'
    trimmed = str(value).strip()
    if not trimmed or '\r' in trimmed or '\n' in trimmed:
        raise ValueError('sandbox-invalid-if-match')
    return trimmed


class _DenyRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        raise SandboxBoundaryError(502, 'sandbox-redirect-rejected', 'sandbox upstream redirect rejected')


_NO_REDIRECT_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _DenyRedirectHandler,
)


def _unwrap_envelope(payload: Any, *, status: int = 200) -> Any:
    if isinstance(payload, dict):
        if payload.get('success') is False:
            msg = str(payload.get('message') or payload.get('code') or 'sandbox-upstream-error')
            raise SandboxBoundaryError(status, 'sandbox-upstream-rejected', msg)
        if 'data' in payload and (
            payload.get('success') is True
            or set(payload.keys()) <= {'code', 'message', 'success', 'data', 'time', 'latency'}
        ):
            return payload['data']
    return payload


@runtime_checkable
class SandboxProviderPort(Protocol):
    """Port contract for zero-trust workspace sandboxes attached to Veronica sessions."""

    def provider_name(self) -> str: ...
    def is_configured(self) -> bool: ...
    def health(self) -> Dict[str, Any]: ...
    def list_capabilities(self) -> List[Dict[str, Any]]: ...
    def create_workspace(self, workspace_id: str, capabilities: Sequence[str]) -> Dict[str, Any]: ...
    def inspect_workspace(self, workspace_id: str) -> Dict[str, Any]: ...
    def ensure_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]: ...
    def exec_in_workspace(
        self,
        workspace_id: str,
        command: str,
        *,
        capability: Optional[str] = None,
        cwd: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]: ...
    def issue_slot_grant(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        auto_attach: bool = False,
    ) -> Dict[str, Any]: ...
    def revoke_grant(self, grant_id: str) -> Dict[str, Any]: ...
    def destroy_workspace(
        self,
        workspace_id: str,
        *,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]: ...


class UnconfiguredSandboxAdapter:
    """Honest fail-closed adapter used when VERONICA_SANDBOX_BASE_URL is not configured."""

    def provider_name(self) -> str:
        return 'shell-echo/sandbox'

    def is_configured(self) -> bool:
        return False

    def health(self) -> Dict[str, Any]:
        return {
            'provider': self.provider_name(),
            'configured': False,
            'reachable': False,
            'hint': f'Set {SANDBOX_BASE_URL_ENV_VAR} (e.g. http://127.0.0.1:8081) to connect shell-echo/sandbox.',
        }

    def list_capabilities(self) -> List[Dict[str, Any]]:
        return []

    def _fail(self) -> Any:
        raise SandboxBoundaryError(
            503,
            'sandbox-not-configured',
            f'No default security sandbox configured. Set {SANDBOX_BASE_URL_ENV_VAR} to connect shell-echo/sandbox.',
        )

    def create_workspace(self, workspace_id: str, capabilities: Sequence[str]) -> Dict[str, Any]:
        return self._fail()

    def inspect_workspace(self, workspace_id: str) -> Dict[str, Any]:
        return self._fail()

    def ensure_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        return self._fail()

    def exec_in_workspace(
        self,
        workspace_id: str,
        command: str,
        *,
        capability: Optional[str] = None,
        cwd: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        return self._fail()

    def issue_slot_grant(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        auto_attach: bool = False,
    ) -> Dict[str, Any]:
        return self._fail()

    def revoke_grant(self, grant_id: str) -> Dict[str, Any]:
        return self._fail()

    def destroy_workspace(
        self,
        workspace_id: str,
        *,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        return self._fail()


class ShellEchoSandboxAdapter:
    """Pure-stdlib HTTP client for shell-echo/sandbox Composable Workspaces API."""

    def __init__(
        self,
        base_url: str,
        *,
        bearer_token: Optional[str] = None,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ) -> None:
        self._base_url = validate_sandbox_base_url(base_url)
        self._bearer_token = (bearer_token or '').strip() or None
        self._timeout = max(5.0, min(float(timeout_seconds), float(MAX_EXEC_TIMEOUT_SECONDS) + 15.0))

    @property
    def base_url(self) -> str:
        return self._base_url

    def provider_name(self) -> str:
        return 'shell-echo/sandbox'

    def is_configured(self) -> bool:
        return True

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Tuple[Any, Dict[str, str]]:
        url = f'{self._base_url}{path}'
        req_headers: Dict[str, str] = {
            'Accept': 'application/json',
            'User-Agent': 'veronica-sandbox-boundary/1',
        }
        if self._bearer_token:
            req_headers['Authorization'] = f'Bearer {self._bearer_token}'
        if headers:
            req_headers.update(headers)
        data_bytes: Optional[bytes] = None
        if body is not None:
            data_bytes = json.dumps(body, separators=(',', ':')).encode('utf-8')
            req_headers['Content-Type'] = 'application/json; charset=utf-8'

        req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method)
        eff_timeout = self._timeout if timeout is None else max(5.0, float(timeout))
        try:
            with _NO_REDIRECT_OPENER.open(req, timeout=eff_timeout) as resp:
                raw = resp.read(MAX_RESPONSE_BODY_BYTES + 1)
                if len(raw) > MAX_RESPONSE_BODY_BYTES:
                    raise SandboxBoundaryError(502, 'sandbox-response-too-large')
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                parsed = json.loads(raw.decode('utf-8')) if raw.strip() else {}
                return _unwrap_envelope(parsed, status=resp.status), resp_headers
        except SandboxBoundaryError:
            raise
        except urllib.error.HTTPError as exc:
            err_body = b''
            try:
                err_body = exc.read(65536)
            except Exception:
                pass
            finally:
                try:
                    exc.close()
                except Exception:
                    pass
            detail = f'sandbox-http-{exc.code}'
            if err_body:
                try:
                    parsed_err = json.loads(err_body.decode('utf-8', errors='replace'))
                    if isinstance(parsed_err, dict):
                        detail = str(
                            parsed_err.get('message')
                            or parsed_err.get('error')
                            or parsed_err.get('code')
                            or detail
                        )
                except Exception:
                    pass
            if exc.code in (301, 302, 303, 307, 308):
                raise SandboxBoundaryError(502, 'sandbox-redirect-rejected', 'sandbox upstream redirect rejected') from exc
            if exc.code in (401, 403):
                raise SandboxBoundaryError(
                    502, 'sandbox-upstream-auth-failed', 'sandbox upstream authentication rejected'
                ) from exc
            code = (
                'sandbox-not-found'
                if exc.code == 404
                else ('sandbox-conflict' if exc.code in (409, 412) else 'sandbox-upstream-error')
            )
            status_out = exc.code if exc.code in (400, 404, 409, 412, 429) else 502
            raise SandboxBoundaryError(status_out, code, detail) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise SandboxBoundaryError(502, 'sandbox-unreachable', 'sandbox upstream unreachable') from exc
        except json.JSONDecodeError as exc:
            raise SandboxBoundaryError(502, 'sandbox-invalid-json', 'sandbox returned invalid JSON') from exc

    def health(self) -> Dict[str, Any]:
        try:
            caps = self.list_capabilities()
            return {
                'provider': self.provider_name(),
                'configured': True,
                'reachable': True,
                'capability_count': len(caps),
            }
        except SandboxBoundaryError as exc:
            return {
                'provider': self.provider_name(),
                'configured': True,
                'reachable': False,
                'error': exc.error_code,
            }

    def list_capabilities(self) -> List[Dict[str, Any]]:
        data, _ = self._request('GET', '/composable/capabilities')
        if not isinstance(data, list):
            raise SandboxBoundaryError(502, 'sandbox-invalid-capabilities-payload')
        return [dict(item) for item in data if isinstance(item, dict)]

    def create_workspace(self, workspace_id: str, capabilities: Sequence[str]) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        cap_list = [validate_sandbox_capability(c) for c in capabilities]
        if not cap_list:
            cap_list = ['coding']
        data, resp_headers = self._request(
            'POST',
            '/composable/workspaces',
            body={'id': ws_id, 'capabilities': cap_list},
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-workspace-payload')
        out = dict(data)
        if resp_headers.get('etag'):
            out['etag'] = resp_headers['etag']
        return out

    def inspect_workspace(self, workspace_id: str) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        data, resp_headers = self._request(
            'GET',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}',
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-workspace-payload')
        out = dict(data)
        if resp_headers.get('etag'):
            out['etag'] = resp_headers['etag']
        return out

    def ensure_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        cap = validate_sandbox_capability(capability)
        mode = validate_sandbox_access_mode(access_mode)
        if_match_hdr = _format_if_match(if_match)
        body: Dict[str, Any] = {}
        if mode is not None:
            body['access_mode'] = mode
        headers = {'If-Match': if_match_hdr} if if_match_hdr else None
        data, resp_headers = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/capabilities/{urllib.parse.quote(cap, safe="")}/ensure',
            body=body if body else None,
            headers=headers,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-ensure-payload')
        out = dict(data)
        if resp_headers.get('etag'):
            out['etag'] = resp_headers['etag']
        return out

    def exec_in_workspace(
        self,
        workspace_id: str,
        command: str,
        *,
        capability: Optional[str] = None,
        cwd: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        if not isinstance(command, str) or not command.strip():
            raise ValueError('sandbox-exec-empty-command')
        if len(command.encode('utf-8')) > MAX_EXEC_COMMAND_BYTES:
            raise ValueError('sandbox-exec-command-too-large')
        body: Dict[str, Any] = {'command': command}
        if capability is not None:
            body['capability'] = validate_sandbox_capability(capability)
        if cwd is not None and str(cwd).strip():
            body['cwd'] = str(cwd).strip()
        eff_timeout = max(self._timeout, 45.0)
        if timeout_seconds is not None:
            if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int):
                raise ValueError('sandbox-exec-invalid-timeout')
            clamped = max(1, min(timeout_seconds, MAX_EXEC_TIMEOUT_SECONDS))
            body['timeout_seconds'] = clamped
            eff_timeout = max(self._timeout, float(clamped) + 15.0)
        if_match_hdr = _format_if_match(if_match)
        headers = {'If-Match': if_match_hdr} if if_match_hdr else None
        data, resp_headers = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/exec',
            body=body,
            headers=headers,
            timeout=eff_timeout,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-exec-payload')
        out = dict(data)
        if resp_headers.get('etag'):
            out['etag'] = resp_headers['etag']
        return out

    def issue_slot_grant(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        auto_attach: bool = False,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        cap = validate_sandbox_capability(capability)
        mode = validate_sandbox_access_mode(access_mode)
        body: Dict[str, Any] = {}
        if mode is not None:
            body['access_mode'] = mode
        if auto_attach:
            body['auto_attach'] = True
        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/slots/{urllib.parse.quote(cap, safe="")}/grants',
            body=body if body else None,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-grant-payload')
        out = dict(data)
        raw_redeem = out.get('redeem_url')
        if raw_redeem is not None:
            if not isinstance(raw_redeem, str) or not raw_redeem.strip():
                raise SandboxBoundaryError(502, 'sandbox-invalid-grant-url', 'sandbox returned empty grant url')
            try:
                out['redeem_url'] = validate_sandbox_grant_url(raw_redeem)
            except ValueError as exc:
                raise SandboxBoundaryError(502, 'sandbox-invalid-grant-url', 'sandbox returned unsafe grant url') from exc
        return out

    def revoke_grant(self, grant_id: str) -> Dict[str, Any]:
        gid = validate_sandbox_segment(grant_id, 'sandbox-invalid-grant-id')
        data, _ = self._request(
            'DELETE',
            f'/composable/grants/{urllib.parse.quote(gid, safe="")}',
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-revoke-payload')
        return dict(data)

    def destroy_workspace(
        self,
        workspace_id: str,
        *,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        if_match_hdr = _format_if_match(if_match)
        headers = {'If-Match': if_match_hdr} if if_match_hdr else None
        data, _ = self._request(
            'DELETE',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}',
            headers=headers,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-destroy-payload')
        return dict(data)


def build_default_sandbox_provider_from_env() -> SandboxProviderPort:
    """Build ShellEchoSandboxAdapter from env vars, or fail-closed UnconfiguredSandboxAdapter."""
    base_url = os.environ.get(SANDBOX_BASE_URL_ENV_VAR, '').strip()
    if not base_url:
        return UnconfiguredSandboxAdapter()
    token = os.environ.get(SANDBOX_TOKEN_ENV_VAR, '').strip() or None
    raw_timeout = os.environ.get(SANDBOX_TIMEOUT_ENV_VAR, '').strip()
    timeout_sec = DEFAULT_HTTP_TIMEOUT_SECONDS
    if raw_timeout:
        try:
            timeout_sec = float(raw_timeout)
        except ValueError:
            timeout_sec = DEFAULT_HTTP_TIMEOUT_SECONDS
    return ShellEchoSandboxAdapter(base_url, bearer_token=token, timeout_seconds=timeout_sec)
