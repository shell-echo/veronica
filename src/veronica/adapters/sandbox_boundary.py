"""Zero-dependency HTTP adapter integrating shell-echo/sandbox as Veronica's default security sandbox.

Architecture boundary:
- Consumed by `MultiTenantRuntime` via the `SandboxProviderPort` protocol.
- Uses Python standard library only (`urllib.request`, `hashlib`, `json`, `ipaddress`).
- Enforces SSRF scheme/host validation, no-redirect bearer isolation, bounded exec payload caps,
  and deterministic tenant+session scoped workspace IDs (`vrn-<sha256[:24]>`).
"""

from __future__ import annotations

import base64
import concurrent.futures
import hashlib
import ipaddress
import json
import os
import posixpath
import re
import secrets
import shlex
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Iterator, List, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable

SANDBOX_BASE_URL_ENV_VAR = 'VERONICA_SANDBOX_BASE_URL'
SANDBOX_TOKEN_ENV_VAR = 'VERONICA_SANDBOX_TOKEN'
SANDBOX_TIMEOUT_ENV_VAR = 'VERONICA_SANDBOX_TIMEOUT_SECONDS'
SANDBOX_NETWORK_POLICY_REF_ENV_VAR = 'VERONICA_SANDBOX_NETWORK_POLICY_REF'
SANDBOX_LIVE_ALLOWED_HOSTS_ENV_VAR = 'VERONICA_SANDBOX_LIVE_ALLOWED_HOSTS'

WORKSPACE_ALLOWED_ROOTS = (
    '/mnt/user-data/workspace',
    '/mnt/user-data/uploads',
    '/mnt/user-data/outputs',
)
MAX_EXEC_COMMAND_BYTES = 32 * 1024
MAX_EXEC_TIMEOUT_SECONDS = 300
MAX_FILE_READ_BYTES = 256 * 1024
MAX_PREVIEW_FILE_READ_BYTES = 1024 * 1024
# Bounded to 160 KiB raw (~218 KiB base64 JSON) per exec call so stdout stays
# safely below shell-echo/sandbox's 256 KiB MaxExecOutputBytes ceiling.
_READ_CHUNK_RAW_BYTES = 160 * 1024
# Bounded to 44 KiB raw (~59 KiB base64 JSON) so legacy single-request HTTP uploads stay under 64 KiB.
MAX_FILE_WRITE_BYTES = 44 * 1024
# Transactional chunked atomic writeback ceilings (exec-chunked, never sent in one HTTP 64 KiB body).
MAX_CHUNKED_FILE_WRITE_BYTES = 4 * 1024 * 1024        # 4 MiB online preview text/code edit ceiling
MAX_INTERNAL_STAGE_WRITE_BYTES = 16 * 1024 * 1024     # 16 MiB trusted internal delivery staging ceiling
MAX_LIST_FILES_ENTRIES = 200
_WRITE_CHUNK_RAW_BYTES = 12 * 1024
DEFAULT_HTTP_TIMEOUT_SECONDS = 30.0
MAX_RESPONSE_BODY_BYTES = 2 * 1024 * 1024

_CAPABILITY_ID_RE = re.compile(r'^[a-z](?:[a-z0-9-]{0,30}[a-z0-9])?$')
_SAFE_SEGMENT_RE = re.compile(r'^[A-Za-z0-9._-]{1,128}$')
_VALID_ACCESS_MODES = ('view', 'control')
VALID_LIVE_PROTOCOL_PROFILES = ('product-rfb.v1', 'product-terminal.v1', 'product-browser-live.v1', 'product-desktop.v1')
MAX_FRAME_BYTES = 2 * 1024 * 1024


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


def normalize_sandbox_workspace_path(
    path: str,
    *,
    allowed_roots: Tuple[str, ...] = WORKSPACE_ALLOWED_ROOTS,
) -> str:
    """Resolve and strictly confine a sandbox path under allowed workspace roots."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError('sandbox-invalid-workspace-path')
    raw = path.strip()
    if '\x00' in raw or '\r' in raw or '\n' in raw or len(raw) > 512:
        raise ValueError('sandbox-invalid-workspace-path')
    normalized = posixpath.normpath(raw)
    if not any(normalized == root or normalized.startswith(root + '/') for root in allowed_roots):
        raise ValueError('sandbox-workspace-path-outside-roots')
    return normalized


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


def validate_live_protocol_profile(profile: str) -> str:
    if not isinstance(profile, str) or profile.strip() not in VALID_LIVE_PROTOCOL_PROFILES:
        raise ValueError('sandbox-invalid-protocol-profile')
    return profile.strip()


def validate_live_gateway_uri(
    url: str,
    protocol_profile: str,
    *,
    allowed_hosts: Optional[Sequence[str]] = None,
) -> str:
    """Validate upstream live connection gateway_uri (ws/wss for RFB & terminal, http/https for WebRTC).

    Prevents connection ticket exfiltration by rejecting embedded creds, queries/fragments,
    non-loopback plaintext schemes, disallowed IP ranges, and hosts outside `allowed_hosts`.
    """
    proto = validate_live_protocol_profile(protocol_profile)
    raw = str(url or '').strip()
    if not raw or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise ValueError('sandbox-live-gateway-invalid-url')
    parsed = urllib.parse.urlparse(raw)
    scheme = (parsed.scheme or '').lower()
    host = (parsed.hostname or '').strip().lower()
    allowed_schemes = ('ws', 'wss') if proto in ('product-terminal.v1', 'product-rfb.v1') else ('http', 'https')
    if scheme not in allowed_schemes or not host:
        raise ValueError('sandbox-live-gateway-invalid-scheme')
    if parsed.username or parsed.password:
        raise ValueError('sandbox-live-gateway-must-not-embed-credentials')
    if parsed.fragment or parsed.query:
        raise ValueError('sandbox-live-gateway-query-or-fragment-disallowed')
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError('sandbox-live-gateway-invalid-port') from exc
    if port is not None and not (1 <= port <= 65535):
        raise ValueError('sandbox-live-gateway-invalid-port')
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None and (ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast):
        raise ValueError('sandbox-live-gateway-disallowed-ip-range')
    strict_loopback = host in ('127.0.0.1', 'localhost', '::1')
    if scheme in ('http', 'ws') and not strict_loopback:
        raise ValueError('sandbox-live-gateway-plaintext-requires-loopback-host')

    if allowed_hosts is not None:
        norm_entries = [h.strip().lower() for h in allowed_hosts if isinstance(h, str) and h.strip()]
        host_permitted = False
        for entry in norm_entries:
            if ':' in entry and not entry.startswith('['):
                exp_host, _, exp_port_s = entry.rpartition(':')
                if exp_port_s.isdigit() and host == exp_host and port == int(exp_port_s):
                    host_permitted = True
                    break
            elif host == entry:
                host_permitted = True
                break
        if not host_permitted:
            raise ValueError('sandbox-live-gateway-host-not-allowed')
    elif ip_obj is not None and ip_obj.is_loopback and not strict_loopback:
        raise ValueError('sandbox-live-gateway-disallowed-loopback-host')
    elif ip_obj is not None and ip_obj.is_private and not ip_obj.is_loopback:
        raise ValueError('sandbox-live-gateway-disallowed-private-ip')
    return raw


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
    def create_workspace(
        self,
        workspace_id: str,
        capabilities: Sequence[str],
        *,
        network_policy_ref: Optional[str] = None,
    ) -> Dict[str, Any]: ...
    def inspect_workspace(self, workspace_id: str) -> Dict[str, Any]: ...
    def ensure_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]: ...
    def detach_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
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
    def execute_workspace_python(
        self,
        workspace_id: str,
        code: str,
        *,
        capability: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> Dict[str, Any]: ...
    def list_workspace_files(
        self,
        workspace_id: str,
        *,
        path: str = '/mnt/user-data/workspace',
    ) -> Dict[str, Any]: ...
    def read_workspace_file(
        self,
        workspace_id: str,
        path: str,
        *,
        max_bytes: int = MAX_FILE_READ_BYTES,
    ) -> Dict[str, Any]: ...
    def write_workspace_file(
        self,
        workspace_id: str,
        path: str,
        content_bytes: bytes,
        *,
        expected_version_token: Optional[str] = None,
        create_only: bool = False,
    ) -> Dict[str, Any]: ...


@runtime_checkable
class SandboxObservationPort(Protocol):
    """Optional observation & human-takeover extension port for same-surface frame capture, live PTY/WebRTC, and ControlLease."""

    def capture_slot_frame(
        self,
        workspace_id: str,
        slot: str,
        *,
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        max_width: int = 1280,
        fmt: str = 'png',
        surface: str = 'auto',
        target_id: Optional[str] = None,
        if_none_match: Optional[str] = None,
    ) -> Dict[str, Any]: ...

    def issue_live_connection(
        self,
        workspace_id: str,
        slot: str,
        *,
        protocol_profile: str,
        access_mode: str = 'view',
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        expires_in_seconds: Optional[int] = None,
        control_lease_id: Optional[str] = None,
        control_lease_ttl_seconds: Optional[int] = None,
        takeover: bool = False,
    ) -> Dict[str, Any]: ...

    def revoke_live_connection(self, connection_id: str) -> Dict[str, Any]: ...

    def acquire_control_lease(
        self,
        workspace_id: str,
        slot: str,
        *,
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        ttl_seconds: int = 30,
        force: bool = False,
    ) -> Dict[str, Any]: ...

    def renew_control_lease(self, control_lease_id: str, *, ttl_seconds: int = 30) -> Dict[str, Any]: ...

    def release_control_lease(self, control_lease_id: str) -> Dict[str, Any]: ...

    def list_network_policies(self) -> List[Dict[str, Any]]: ...


@runtime_checkable
class SandboxLiveModeUpdatePort(Protocol):
    """Optional hot-switch protocol for updating an active live connection between view and control."""

    def update_live_connection_mode(
        self,
        connection_id: str,
        *,
        access_mode: str,
        control_lease_id: Optional[str] = None,
        control_lease_ttl_seconds: Optional[int] = None,
        takeover: bool = False,
        release_lease: bool = False,
    ) -> Dict[str, Any]: ...


@runtime_checkable
class SandboxRecordingPort(Protocol):
    """Optional slot-level bypass recording export protocol (Seekable VP8 WebM)."""

    def start_slot_recording(
        self,
        workspace_id: str,
        slot: str,
        *,
        idempotency_key: str = '',
        surface: str = 'desktop_display',
        expected_workspace_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        profile: str = 'webm-vp8',
        width: int = 1280,
        height: int = 720,
        fps: int = 15,
        bitrate_kbps: int = 1200,
        keyframe_interval_seconds: int = 2,
        max_duration_seconds: int = 1800,
        retention_seconds: int = 3600,
    ) -> Dict[str, Any]: ...

    def get_recording(self, recording_id: str) -> Dict[str, Any]: ...

    def list_workspace_recordings(
        self,
        workspace_id: str,
        *,
        limit: int = 50,
        cursor: str = '',
    ) -> Dict[str, Any]: ...

    def sample_recording_clock(self, recording_id: str) -> Dict[str, Any]: ...

    def finalize_recording(self, recording_id: str) -> Dict[str, Any]: ...

    def delete_recording(self, recording_id: str) -> Dict[str, Any]: ...

    def download_recording_video_to_file(
        self,
        recording_id: str,
        dest_path: str,
        *,
        max_bytes: int = 512 * 1024 * 1024,
        timeout_seconds: float = 120.0,
        expected_size_bytes: Optional[int] = None,
        expected_sha256: Optional[str] = None,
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

    def create_workspace(
        self,
        workspace_id: str,
        capabilities: Sequence[str],
        *,
        network_policy_ref: Optional[str] = None,
    ) -> Dict[str, Any]:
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

    def detach_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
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

    def execute_workspace_python(
        self,
        workspace_id: str,
        code: str,
        *,
        capability: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> Dict[str, Any]:
        return self._fail()

    def list_workspace_files(
        self,
        workspace_id: str,
        *,
        path: str = '/mnt/user-data/workspace',
    ) -> Dict[str, Any]:
        return self._fail()

    def read_workspace_file(
        self,
        workspace_id: str,
        path: str,
        *,
        max_bytes: int = MAX_FILE_READ_BYTES,
    ) -> Dict[str, Any]:
        return self._fail()

    def stat_digest_and_peek_workspace_file(
        self,
        workspace_id: str,
        path: str,
        *,
        peek_bytes: int = 65536,
    ) -> Dict[str, Any]:
        return self._fail()

    def iter_workspace_file_ranges(
        self,
        workspace_id: str,
        path: str,
        total_size: int,
        expected_identity: Mapping[str, int],
        *,
        max_workers: int = 4,
        max_in_flight: int = 4,
    ) -> Iterator[bytes]:
        return self._fail()

    def write_workspace_file(
        self,
        workspace_id: str,
        path: str,
        content_bytes: bytes,
        *,
        expected_version_token: Optional[str] = None,
        create_only: bool = False,
    ) -> Dict[str, Any]:
        return self._fail()

    def capture_slot_frame(
        self,
        workspace_id: str,
        slot: str,
        *,
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        max_width: int = 1280,
        fmt: str = 'png',
        surface: str = 'auto',
        target_id: Optional[str] = None,
        if_none_match: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._fail()

    def issue_live_connection(
        self,
        workspace_id: str,
        slot: str,
        *,
        protocol_profile: str,
        access_mode: str = 'view',
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        expires_in_seconds: Optional[int] = None,
        control_lease_id: Optional[str] = None,
        control_lease_ttl_seconds: Optional[int] = None,
        takeover: bool = False,
    ) -> Dict[str, Any]:
        return self._fail()

    def update_live_connection_mode(
        self,
        connection_id: str,
        *,
        access_mode: str,
        control_lease_id: Optional[str] = None,
        control_lease_ttl_seconds: Optional[int] = None,
        takeover: bool = False,
        release_lease: bool = False,
    ) -> Dict[str, Any]:
        return self._fail()

    def revoke_live_connection(self, connection_id: str) -> Dict[str, Any]:
        return self._fail()

    def acquire_control_lease(
        self,
        workspace_id: str,
        slot: str,
        *,
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        ttl_seconds: int = 30,
        force: bool = False,
    ) -> Dict[str, Any]:
        return self._fail()

    def renew_control_lease(self, control_lease_id: str, *, ttl_seconds: int = 30) -> Dict[str, Any]:
        return self._fail()

    def release_control_lease(self, control_lease_id: str) -> Dict[str, Any]:
        return self._fail()

    def list_network_policies(self) -> List[Dict[str, Any]]:
        return []


class ShellEchoSandboxAdapter:
    """Pure-stdlib HTTP client for shell-echo/sandbox Composable Workspaces API."""

    def __init__(
        self,
        base_url: str,
        *,
        bearer_token: Optional[str] = None,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
        network_policy_ref: Optional[str] = None,
        live_allowed_hosts: Optional[Sequence[str]] = None,
    ) -> None:
        self._base_url = validate_sandbox_base_url(base_url)
        self._bearer_token = (bearer_token or '').strip() or None
        self._timeout = max(5.0, min(float(timeout_seconds), float(MAX_EXEC_TIMEOUT_SECONDS) + 15.0))
        cleaned_np = (network_policy_ref or '').strip()
        self._network_policy_ref: Optional[str] = validate_sandbox_capability(cleaned_np) if cleaned_np else None
        base_host = (urllib.parse.urlparse(self._base_url).hostname or '').strip().lower()
        hosts = [base_host] if base_host else []
        for extra_h in live_allowed_hosts or ():
            if isinstance(extra_h, str) and extra_h.strip():
                hosts.append(extra_h.strip().lower())
        self._live_allowed_hosts: Tuple[str, ...] = tuple(dict.fromkeys(hosts))
        self._workspace_default_caps_lock = threading.Lock()
        self._workspace_default_caps: Dict[str, str] = {}

    @staticmethod
    def _pick_base_exec_capability(cap_ids: Sequence[str]) -> Optional[str]:
        if 'coding' in cap_ids:
            return 'coding'
        if 'full' in cap_ids:
            return 'full'
        return None

    def _default_exec_cap(self, workspace_id: str) -> str:
        with self._workspace_default_caps_lock:
            return self._workspace_default_caps.get(workspace_id, 'coding')

    def set_workspace_default_capability(self, workspace_id: str, capability: str) -> None:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        cap = validate_sandbox_capability(capability)
        # Only base workspace exec slots (`coding` or `full`) may serve as the default file-ops slot;
        # ephemeral or non-exec slots (`office`, `browser`, `desktop`) must never poison workspace defaults.
        if cap not in ('coding', 'full'):
            return
        with self._workspace_default_caps_lock:
            self._workspace_default_caps[ws_id] = cap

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
                else (
                    'sandbox-conflict'
                    if exc.code in (409, 412)
                    else (
                        'sandbox-slot-not-observable'
                        if exc.code == 422
                        else (
                            'sandbox-rate-limited'
                            if exc.code == 429
                            else (
                                'sandbox-surface-unavailable'
                                if exc.code == 503
                                else 'sandbox-upstream-error'
                            )
                        )
                    )
                )
            )
            status_out = exc.code if exc.code in (400, 404, 409, 412, 422, 429, 503) else 502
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

    @property
    def default_network_policy_ref(self) -> Optional[str]:
        return self._network_policy_ref

    def create_workspace(
        self,
        workspace_id: str,
        capabilities: Sequence[str],
        *,
        network_policy_ref: Optional[str] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        cap_list = [validate_sandbox_capability(c) for c in capabilities]
        if not cap_list:
            cap_list = ['coding']
        body: Dict[str, Any] = {'id': ws_id, 'capabilities': cap_list}
        if network_policy_ref is None:
            effective_np = self._network_policy_ref
        else:
            cleaned_np = network_policy_ref.strip()
            effective_np = validate_sandbox_capability(cleaned_np) if cleaned_np else None
        if effective_np:
            body['network_policy_ref'] = effective_np
        data, resp_headers = self._request(
            'POST',
            '/composable/workspaces',
            body=body,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-workspace-payload')
        base_cap = self._pick_base_exec_capability(cap_list)
        if base_cap is not None:
            with self._workspace_default_caps_lock:
                self._workspace_default_caps[ws_id] = base_cap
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
        raw_slots = data.get('slots') if isinstance(data.get('slots'), list) else ()
        slot_ids = [
            str(s.get('capability') or '').strip()
            for s in raw_slots
            if isinstance(s, dict) and str(s.get('capability') or '').strip()
        ]
        base_cap = self._pick_base_exec_capability(slot_ids)
        with self._workspace_default_caps_lock:
            if base_cap is not None:
                self._workspace_default_caps[ws_id] = base_cap
            else:
                cached = self._workspace_default_caps.get(ws_id)
                if cached is not None and cached not in slot_ids:
                    self._workspace_default_caps.pop(ws_id, None)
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

    def detach_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
        if_match: Optional[str | int] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        cap = validate_sandbox_capability(capability)
        if_match_hdr = _format_if_match(if_match)
        headers = {'If-Match': if_match_hdr} if if_match_hdr else None
        data, resp_headers = self._request(
            'DELETE',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/slots/{urllib.parse.quote(cap, safe="")}',
            headers=headers,
        )
        out = dict(data) if isinstance(data, dict) else {'workspace_id': ws_id, 'capability': cap}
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
            body['cwd'] = normalize_sandbox_workspace_path(str(cwd).strip())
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
        result_obj = data.get('result')
        if not isinstance(result_obj, dict) or type(result_obj.get('exit_code')) is not int:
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
        try:
            data, _ = self._request(
                'DELETE',
                f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}',
                headers=headers,
            )
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                with self._workspace_default_caps_lock:
                    self._workspace_default_caps.pop(ws_id, None)
            raise
        with self._workspace_default_caps_lock:
            self._workspace_default_caps.pop(ws_id, None)
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-destroy-payload')
        return dict(data)

    def execute_workspace_python(
        self,
        workspace_id: str,
        code: str,
        *,
        capability: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Run Python code in the workspace's persistent stateful code interpreter context."""
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        if not isinstance(code, str) or not code.strip():
            raise ValueError('sandbox-python-empty-code')
        if len(code.encode('utf-8')) > MAX_EXEC_COMMAND_BYTES:
            raise ValueError('sandbox-python-code-too-large')
        target_cap = (
            validate_sandbox_capability(capability)
            if capability is not None and str(capability).strip()
            else self._default_exec_cap(ws_id)
        )
        clamped = 30
        if timeout_seconds is not None:
            if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int):
                raise ValueError('sandbox-exec-invalid-timeout')
            clamped = max(1, min(timeout_seconds, MAX_EXEC_TIMEOUT_SECONDS))

        # Reuse an existing python context strictly matching the target capability if present,
        # otherwise create one on demand (which lazily attaches the requested capability slot).
        ctx_id: Optional[str] = None
        try:
            existing, _ = self._request(
                'GET',
                f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/code/contexts',
            )
            if isinstance(existing, list):
                for item in existing:
                    if not isinstance(item, dict) or item.get('language') != 'python' or not item.get('context_id'):
                        continue
                    item_cap = str(item.get('capability') or item.get('provided_by') or '').strip()
                    if item_cap == target_cap:
                        ctx_id = str(item['context_id'])
                        break
        except SandboxBoundaryError:
            ctx_id = None

        reused_ctx = bool(ctx_id)

        def _create_ctx() -> str:
            created, _ = self._request(
                'POST',
                f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/code/contexts',
                body={'language': 'python', 'capability': target_cap},
            )
            if not isinstance(created, dict) or not created.get('context_id'):
                raise SandboxBoundaryError(502, 'sandbox-invalid-code-context-payload')
            return str(created['context_id'])

        if not ctx_id:
            ctx_id = _create_ctx()

        eff_timeout = max(self._timeout, float(clamped) + 15.0)
        try:
            data, _ = self._request(
                'POST',
                f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
                f'/code/contexts/{urllib.parse.quote(ctx_id, safe="")}/execute',
                body={'code': code, 'timeout_seconds': clamped},
                timeout=eff_timeout,
            )
        except SandboxBoundaryError as exc:
            if exc.status_code == 404 and reused_ctx:
                # Cached context or idle-detached slot disappeared before execution started;
                # create a fresh context on target_cap and execute once (if workspace itself is
                # gone, _create_ctx() surfaces the real workspace 404).
                ctx_id = _create_ctx()
                data, _ = self._request(
                    'POST',
                    f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
                    f'/code/contexts/{urllib.parse.quote(ctx_id, safe="")}/execute',
                    body={'code': code, 'timeout_seconds': clamped},
                    timeout=eff_timeout,
                )
            else:
                raise
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-code-exec-payload')
        return dict(data)

    def list_workspace_files(
        self,
        workspace_id: str,
        *,
        path: str = '/mnt/user-data/workspace',
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        py_script = '\n'.join([
            'import json, os, stat, sys',
            'ROOTS = ("/mnt/user-data/workspace", "/mnt/user-data/uploads", "/mnt/user-data/outputs")',
            'p = sys.argv[1]',
            'if p in ROOTS:',
            '    os.makedirs(p, exist_ok=True)',
            'rp = os.path.realpath(p)',
            'if not any(rp == r or rp.startswith(r + "/") for r in ROOTS):',
            '    sys.stderr.write("sandbox-symlink-escape\\n"); sys.exit(2)',
            'entries, names = [], []',
            'if os.path.isdir(rp) and not os.path.islink(p):',
            '    names = sorted(os.listdir(rp))',
            '    for n in names[:200]:',
            '        fp = os.path.join(rp, n)',
            '        st = os.lstat(fp)',
            '        if stat.S_ISLNK(st.st_mode):',
            '            continue',
            '        entries.append({"name": n, "path": os.path.join(p, n), "is_dir": stat.S_ISDIR(st.st_mode), "size": int(st.st_size)})',
            'print(json.dumps({"path": p, "exists": os.path.exists(rp), "is_dir": os.path.isdir(rp), "entries": entries, "truncated": len(names) > 200}, ensure_ascii=False))',
        ])
        cmd = f'python3 -c {shlex.quote(py_script)} {shlex.quote(norm_path)}'
        exec_res = self.exec_in_workspace(ws_id, cmd, capability=self._default_exec_cap(ws_id), timeout_seconds=15)
        raw_res = exec_res.get('result') if isinstance(exec_res.get('result'), dict) else {}
        stdout = str(raw_res.get('stdout') or '').strip()
        if int(raw_res.get('exit_code', 1)) != 0 or not stdout:
            raise SandboxBoundaryError(502, 'sandbox-list-files-failed', str(raw_res.get('stderr') or 'list files failed'))
        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise SandboxBoundaryError(502, 'sandbox-list-files-invalid-json') from exc
        if not isinstance(parsed, dict):
            raise SandboxBoundaryError(502, 'sandbox-list-files-invalid-json')
        return parsed

    def read_workspace_file(
        self,
        workspace_id: str,
        path: str,
        *,
        max_bytes: int = MAX_FILE_READ_BYTES,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        limit = max(1, min(int(max_bytes), MAX_PREVIEW_FILE_READ_BYTES))
        py_script = '\n'.join([
            'import base64, json, os, stat, sys',
            'ROOTS = ("/mnt/user-data/workspace", "/mnt/user-data/uploads", "/mnt/user-data/outputs")',
            'p, off, lim = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])',
            'if os.path.islink(p):',
            '    sys.stderr.write("sandbox-symlink-disallowed\\n"); sys.exit(2)',
            'rp = os.path.realpath(p)',
            'if not any(rp == r or rp.startswith(r + "/") for r in ROOTS):',
            '    sys.stderr.write("sandbox-symlink-escape\\n"); sys.exit(2)',
            'exists = os.path.exists(p)',
            'if not exists:',
            '    print(json.dumps({"path": p, "exists": False, "size": 0, "more": False, "content_base64": ""}))',
            '    sys.exit(0)',
            'st = os.lstat(p)',
            'if not stat.S_ISREG(st.st_mode):',
            '    sys.stderr.write("sandbox-not-regular-file\\n"); sys.exit(2)',
            'flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)',
            'fd = os.open(p, flags)',
            'with os.fdopen(fd, "rb") as fh:',
            '    if off > 0:',
            '        fh.seek(off)',
            '    raw = fh.read(lim + 1)',
            'more = len(raw) > lim',
            'raw = raw[:lim]',
            'print(json.dumps({"path": p, "exists": True, "size": int(st.st_size), "more": more, "content_base64": base64.b64encode(raw).decode("ascii")}))',
        ])

        collected = bytearray()
        total_size = 0
        more = False
        offset = 0
        exec_cap = self._default_exec_cap(ws_id)
        while len(collected) < limit:
            chunk_lim = min(_READ_CHUNK_RAW_BYTES, limit - len(collected))
            cmd = f'python3 -c {shlex.quote(py_script)} {shlex.quote(norm_path)} {offset} {chunk_lim}'
            exec_res = self.exec_in_workspace(ws_id, cmd, capability=exec_cap, timeout_seconds=15)
            raw_res = exec_res.get('result') if isinstance(exec_res.get('result'), dict) else {}
            stdout = str(raw_res.get('stdout') or '').strip()
            if int(raw_res.get('exit_code', 1)) != 0 or not stdout:
                raise SandboxBoundaryError(
                    502,
                    'sandbox-read-file-failed',
                    str(raw_res.get('stderr') or 'read file failed'),
                )
            try:
                parsed = json.loads(stdout)
            except json.JSONDecodeError as exc:
                raise SandboxBoundaryError(502, 'sandbox-read-file-invalid-json') from exc
            if not isinstance(parsed, dict):
                raise SandboxBoundaryError(502, 'sandbox-read-file-invalid-json')
            if not parsed.get('exists'):
                raise SandboxBoundaryError(404, 'sandbox-file-not-found', f'file not found: {norm_path}')
            chunk_b64 = str(parsed.get('content_base64') or '')
            max_b64_len = ((chunk_lim + 2) // 3) * 4 + 8
            if len(chunk_b64) > max_b64_len:
                raise SandboxBoundaryError(502, 'sandbox-read-file-response-too-large')
            try:
                chunk_bytes = base64.b64decode(chunk_b64.encode('ascii'), validate=True) if chunk_b64 else b''
            except Exception as exc:
                raise SandboxBoundaryError(502, 'sandbox-read-file-invalid-base64') from exc
            total_size = int(parsed.get('size', len(collected) + len(chunk_bytes)))
            more = bool(parsed.get('more', parsed.get('truncated', False)))
            collected.extend(chunk_bytes)
            offset = len(collected)
            if not more or not chunk_bytes:
                break

        raw_bytes = bytes(collected)
        truncated = bool(more or total_size > len(raw_bytes))
        b64 = base64.b64encode(raw_bytes).decode('ascii') if raw_bytes else ''
        text_val: Optional[str] = None
        is_text = False
        try:
            text_val = raw_bytes.decode('utf-8')
            is_text = True
        except UnicodeDecodeError as exc:
            # If truncated mid-UTF-8 multibyte character (last 1..3 bytes), trim the incomplete
            # trailing sequence so large Chinese/UTF-8 text files still preview cleanly as text.
            if truncated and exc.start >= max(0, len(raw_bytes) - 3) and exc.reason == 'unexpected end of data':
                try:
                    text_val = raw_bytes[:exc.start].decode('utf-8')
                    is_text = True
                except UnicodeDecodeError:
                    text_val = None
                    is_text = False
        return {
            'path': norm_path,
            'size': total_size,
            'truncated': truncated,
            'is_text': is_text,
            'content': text_val,
            'content_base64': b64,
        }

    def stat_workspace_file(self, workspace_id: str, path: str) -> Dict[str, Any]:
        """Inspect file metadata safely via `dir_fd + O_NOFOLLOW` without reading contents."""
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        py_script = '\n'.join([
            'import json, os, stat, sys',
            'p = sys.argv[1]',
            'parts = p[len("/mnt/user-data/"):].split("/")',
            'df = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)',
            'cur = os.open("/mnt/user-data", df)',
            'try:',
            '    for seg in parts[:-1]:',
            '        nxt = os.open(seg, df, dir_fd=cur); os.close(cur); cur = nxt',
            '    st = os.stat(parts[-1], dir_fd=cur, follow_symlinks=False)',
            '    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:',
            '        sys.stderr.write("sandbox-not-regular-file\\n"); sys.exit(2)',
            '    print(json.dumps({"exists": True, "size": int(st.st_size), "dev": int(st.st_dev), "ino": int(st.st_ino), "mtime_ns": int(st.st_mtime_ns), "ctime_ns": int(st.st_ctime_ns)}))',
            'except FileNotFoundError:',
            '    print(json.dumps({"exists": False, "size": 0}))',
            'finally:',
            '    os.close(cur)',
        ])
        cmd = f'python3 -c {shlex.quote(py_script)} {shlex.quote(norm_path)}'
        exec_res = self.exec_in_workspace(ws_id, cmd, capability=self._default_exec_cap(ws_id), timeout_seconds=15)
        raw_res = exec_res.get('result') if isinstance(exec_res.get('result'), dict) else {}
        stdout = str(raw_res.get('stdout') or '').strip()
        if int(raw_res.get('exit_code', 1)) != 0 or not stdout:
            raise SandboxBoundaryError(502, 'sandbox-stat-failed', str(raw_res.get('stderr') or 'stat failed'))
        parsed = json.loads(stdout)
        if not parsed.get('exists'):
            raise SandboxBoundaryError(404, 'sandbox-file-not-found', f'file not found: {norm_path}')
        return parsed

    def read_workspace_file_range(
        self,
        workspace_id: str,
        path: str,
        *,
        offset: int,
        length: int = _READ_CHUNK_RAW_BYTES,
        expected_identity: Optional[Mapping[str, int]] = None,
    ) -> Dict[str, Any]:
        """Read a bounded byte slice (`<= 160 KiB`) safely via `dir_fd + O_NOFOLLOW`."""
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        off = max(0, int(offset))
        lim = max(1, min(int(length), _READ_CHUNK_RAW_BYTES))
        py_script = '\n'.join([
            'import base64, json, os, stat, sys',
            'p, off, lim = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])',
            'parts = p[len("/mnt/user-data/"):].split("/")',
            'df = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)',
            'nf = getattr(os, "O_NOFOLLOW", 0)',
            'cur = os.open("/mnt/user-data", df)',
            'try:',
            '    for seg in parts[:-1]:',
            '        nxt = os.open(seg, df, dir_fd=cur); os.close(cur); cur = nxt',
            '    fd = os.open(parts[-1], os.O_RDONLY | nf, dir_fd=cur)',
            '    with os.fdopen(fd, "rb") as fh:',
            '        st = os.fstat(fd)',
            '        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:',
            '            sys.stderr.write("sandbox-not-regular-file\\n"); sys.exit(2)',
            '        if off > 0: fh.seek(off)',
            '        raw = fh.read(lim)',
            '        st2 = os.fstat(fd)',
            '        if (int(st.st_dev), int(st.st_ino), int(st.st_size), int(st.st_mtime_ns), int(st.st_ctime_ns)) != (int(st2.st_dev), int(st2.st_ino), int(st2.st_size), int(st2.st_mtime_ns), int(st2.st_ctime_ns)):',
            '            sys.stderr.write("source_changed\\n"); sys.exit(45)',
            '    print(json.dumps({"size": int(st2.st_size), "dev": int(st2.st_dev), "ino": int(st2.st_ino), "mtime_ns": int(st2.st_mtime_ns), "ctime_ns": int(st2.st_ctime_ns), "eof": off + len(raw) >= int(st2.st_size), "content_base64": base64.b64encode(raw).decode("ascii")}))',
            'except FileNotFoundError:',
            '    sys.stderr.write("sandbox-file-not-found\\n"); sys.exit(44)',
            'finally:',
            '    os.close(cur)',
        ])
        cmd = f'python3 -c {shlex.quote(py_script)} {shlex.quote(norm_path)} {off} {lim}'
        exec_res = self.exec_in_workspace(ws_id, cmd, capability=self._default_exec_cap(ws_id), timeout_seconds=15)
        raw_res = exec_res.get('result') if isinstance(exec_res.get('result'), dict) else {}
        rc = int(raw_res.get('exit_code', 1))
        if rc == 44:
            raise SandboxBoundaryError(404, 'sandbox-file-not-found', f'file not found: {norm_path}')
        if rc == 45:
            raise ValueError('source_changed')
        stdout = str(raw_res.get('stdout') or '').strip()
        if rc != 0 or not stdout:
            raise SandboxBoundaryError(502, 'sandbox-read-range-failed', str(raw_res.get('stderr') or 'read range failed'))
        parsed = json.loads(stdout)
        if expected_identity is not None:
            for fk in ('dev', 'ino', 'size', 'mtime_ns', 'ctime_ns'):
                if fk in expected_identity and int(parsed.get(fk, -1)) != int(expected_identity[fk]):
                    raise ValueError('source_changed')
        chunk_b64 = str(parsed.get('content_base64') or '')
        data = base64.b64decode(chunk_b64.encode('ascii'), validate=True) if chunk_b64 else b''
        if len(data) > lim:
            raise SandboxBoundaryError(502, 'sandbox-read-range-overflow')
        parsed['data'] = data
        return parsed

    def stat_digest_and_peek_workspace_file(
        self,
        workspace_id: str,
        path: str,
        *,
        peek_bytes: int = 65536,
    ) -> Dict[str, Any]:
        """Single-exec metadata, full C-speed SHA-256 digest, and bounded header peek via `dir_fd + O_NOFOLLOW`."""
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        peek = max(0, min(int(peek_bytes), _READ_CHUNK_RAW_BYTES))
        py_script = '\n'.join([
            'import base64, hashlib, json, os, stat, sys',
            'p, peek = sys.argv[1], int(sys.argv[2])',
            'parts = p[len("/mnt/user-data/"):].split("/")',
            'df = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)',
            'nf = getattr(os, "O_NOFOLLOW", 0)',
            'cur = os.open("/mnt/user-data", df)',
            'try:',
            '    for seg in parts[:-1]:',
            '        nxt = os.open(seg, df, dir_fd=cur); os.close(cur); cur = nxt',
            '    fd = os.open(parts[-1], os.O_RDONLY | nf, dir_fd=cur)',
            '    with os.fdopen(fd, "rb") as fh:',
            '        st1 = os.fstat(fd)',
            '        if not stat.S_ISREG(st1.st_mode) or st1.st_nlink != 1:',
            '            sys.stderr.write("sandbox-not-regular-file\\n"); sys.exit(2)',
            '        h = hashlib.sha256()',
            '        head = bytearray()',
            '        total = 0',
            '        while True:',
            '            chunk = fh.read(262144)',
            '            if not chunk:',
            '                break',
            '            total += len(chunk)',
            '            if len(head) < peek:',
            '                head.extend(chunk[:peek - len(head)])',
            '            h.update(chunk)',
            '        st2 = os.fstat(fd)',
            '        id1 = (int(st1.st_dev), int(st1.st_ino), int(st1.st_size), int(st1.st_mtime_ns), int(st1.st_ctime_ns))',
            '        id2 = (int(st2.st_dev), int(st2.st_ino), int(st2.st_size), int(st2.st_mtime_ns), int(st2.st_ctime_ns))',
            '        if id1 != id2 or total != int(st2.st_size):',
            '            sys.stderr.write("source_changed\\n"); sys.exit(45)',
            '    print(json.dumps({"exists": True, "size": int(st2.st_size), "dev": int(st2.st_dev), "ino": int(st2.st_ino), "mtime_ns": int(st2.st_mtime_ns), "ctime_ns": int(st2.st_ctime_ns), "sha256": h.hexdigest(), "header_base64": base64.b64encode(bytes(head)).decode("ascii")}))',
            'except FileNotFoundError:',
            '    sys.stderr.write("sandbox-file-not-found\\n"); sys.exit(44)',
            'finally:',
            '    os.close(cur)',
        ])
        cmd = f'python3 -c {shlex.quote(py_script)} {shlex.quote(norm_path)} {peek}'
        exec_res = self.exec_in_workspace(ws_id, cmd, capability=self._default_exec_cap(ws_id), timeout_seconds=30)
        raw_res = exec_res.get('result') if isinstance(exec_res.get('result'), dict) else {}
        rc = int(raw_res.get('exit_code', 1))
        if rc == 44:
            raise SandboxBoundaryError(404, 'sandbox-file-not-found', f'file not found: {norm_path}')
        if rc == 45:
            raise ValueError('source_changed')
        stdout = str(raw_res.get('stdout') or '').strip()
        if rc != 0 or not stdout:
            raise SandboxBoundaryError(
                502, 'sandbox-stat-digest-failed', str(raw_res.get('stderr') or 'stat digest failed')
            )
        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise SandboxBoundaryError(502, 'sandbox-stat-digest-invalid-json') from exc
        if not isinstance(parsed, dict) or not parsed.get('exists'):
            raise SandboxBoundaryError(404, 'sandbox-file-not-found', f'file not found: {norm_path}')
        sha_hex = str(parsed.get('sha256') or '').strip().lower()
        if len(sha_hex) != 64 or any(c not in '0123456789abcdef' for c in sha_hex):
            raise SandboxBoundaryError(502, 'sandbox-stat-digest-invalid-sha256')
        size_val = int(parsed.get('size', -1))
        if size_val < 0:
            raise SandboxBoundaryError(502, 'sandbox-stat-digest-invalid-size')
        hdr_b64 = str(parsed.get('header_base64') or '')
        max_b64_len = ((peek + 2) // 3) * 4 + 8
        if len(hdr_b64) > max_b64_len:
            raise SandboxBoundaryError(502, 'sandbox-stat-digest-header-too-large')
        try:
            hdr_bytes = base64.b64decode(hdr_b64.encode('ascii'), validate=True) if hdr_b64 else b''
        except Exception as exc:
            raise SandboxBoundaryError(502, 'sandbox-stat-digest-invalid-base64') from exc
        expected_peek = min(size_val, peek)
        if len(hdr_bytes) != expected_peek:
            raise ValueError('source_changed')
        parsed['sha256'] = sha_hex
        parsed['size'] = size_val
        parsed['header_bytes'] = hdr_bytes
        return parsed

    def iter_workspace_file_ranges(
        self,
        workspace_id: str,
        path: str,
        total_size: int,
        expected_identity: Mapping[str, int],
        *,
        max_workers: int = 4,
        max_in_flight: int = 4,
    ) -> Iterator[bytes]:
        """Strictly bounded parallel ordered range reader (`max_in_flight <= 4`, `<= 160 KiB` per slice).

        Maintains a sliding window `[next_yield, next_yield + window)` so a stalled earlier chunk
        never buffers unbounded later chunks in RAM. Cancels pending futures immediately on error
        or `source_changed`, and re-verifies file identity via `stat_workspace_file` at EOF.
        """
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        total = max(0, int(total_size))
        window = max(1, min(int(max_in_flight), 4))
        workers = max(1, min(int(max_workers), window))
        exp_id = {
            'dev': int(expected_identity['dev']),
            'ino': int(expected_identity['ino']),
            'size': int(expected_identity['size']),
            'mtime_ns': int(expected_identity['mtime_ns']),
            'ctime_ns': int(expected_identity['ctime_ns']),
        }

        def _verify_eof_stat() -> None:
            st_eof = self.stat_workspace_file(ws_id, norm_path)
            if (
                not st_eof.get('exists')
                or int(st_eof.get('dev', -1)) != exp_id['dev']
                or int(st_eof.get('ino', -1)) != exp_id['ino']
                or int(st_eof.get('size', -1)) != exp_id['size']
                or int(st_eof.get('mtime_ns', -1)) != exp_id['mtime_ns']
                or int(st_eof.get('ctime_ns', -1)) != exp_id['ctime_ns']
            ):
                raise ValueError('source_changed')

        if total == 0:
            _verify_eof_stat()
            return

        slices: List[Tuple[int, int]] = []
        off = 0
        while off < total:
            ln = min(_READ_CHUNK_RAW_BYTES, total - off)
            slices.append((off, ln))
            off += ln

        executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=workers, thread_name_prefix='vrn-sbx-range'
        )
        in_flight: Dict[int, concurrent.futures.Future[Dict[str, Any]]] = {}
        next_submit = 0
        next_yield = 0
        yielded = 0
        completed_cleanly = False
        try:
            while next_yield < len(slices):
                while next_submit < len(slices) and (next_submit - next_yield) < window:
                    s_off, s_len = slices[next_submit]
                    in_flight[next_submit] = executor.submit(
                        self.read_workspace_file_range,
                        ws_id,
                        norm_path,
                        offset=s_off,
                        length=s_len,
                        expected_identity=exp_id,
                    )
                    next_submit += 1

                fut = in_flight[next_yield]
                res = fut.result()
                chunk = bytes(res['data'])
                expected_len = slices[next_yield][1]
                if len(chunk) != expected_len:
                    raise ValueError('source_changed')
                del in_flight[next_yield]
                next_yield += 1
                yielded += len(chunk)
                yield chunk

            if yielded != total:
                raise ValueError('source_changed')
            _verify_eof_stat()
            completed_cleanly = True
        finally:
            if not completed_cleanly:
                for pending in in_flight.values():
                    pending.cancel()
                executor.shutdown(wait=False, cancel_futures=True)
            else:
                executor.shutdown(wait=True)

    def write_workspace_file_chunked(
        self,
        workspace_id: str,
        path: str,
        content_bytes: bytes,
        *,
        expected_version_token: Optional[str] = None,
        create_only: bool = False,
        max_bytes: int = MAX_CHUNKED_FILE_WRITE_BYTES,
    ) -> Dict[str, Any]:
        """Transactional cross-exec chunked atomic write (`BEGIN / WRITE / COMMIT / ABORT`).

        Enforces `dir_fd + O_NOFOLLOW` traversal, temp-file inode identity binding,
        `expected_offset` + per-chunk SHA-256 idempotency, streaming 64 KiB final & CAS
        SHA-256 verification inside `flock(LOCK_EX)`, and guaranteed temp cleanup on error.
        """
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        norm_path = normalize_sandbox_workspace_path(path)
        if norm_path in WORKSPACE_ALLOWED_ROOTS:
            raise ValueError('sandbox-cannot-write-root-directory')
        if not isinstance(content_bytes, (bytes, bytearray)):
            raise ValueError('sandbox-write-file-invalid-bytes')
        raw = bytes(content_bytes)
        cap = max(MAX_FILE_WRITE_BYTES, min(int(max_bytes), MAX_INTERNAL_STAGE_WRITE_BYTES))
        if len(raw) > cap:
            raise ValueError('sandbox-write-file-too-large')

        upload_id = secrets.token_hex(12)
        tmp_name = f'.vrn-tx-{upload_id}'
        expected_sha256 = hashlib.sha256(raw).hexdigest()
        expected_len = len(raw)
        tx_script = '\n'.join([
            'import base64, fcntl, hashlib, json, os, stat, sys',
            'op, p, tmp_n, uid = sys.argv[1:5]',
            'parts = p[len("/mnt/user-data/"):].split("/")',
            'df = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)',
            'nf = getattr(os, "O_NOFOLLOW", 0)',
            'top = os.open("/mnt/user-data", df)',
            'fcntl.flock(top, fcntl.LOCK_EX)',
            'cur = top',
            'try:',
            '    for seg in parts[:-1]:',
            '        if op == "BEGIN":',
            '            try: nxt = os.open(seg, df, dir_fd=cur)',
            '            except FileNotFoundError:',
            '                os.mkdir(seg, 0o700, dir_fd=cur)',
            '                nxt = os.open(seg, df, dir_fd=cur)',
            '        else:',
            '            nxt = os.open(seg, df, dir_fd=cur)',
            '        if cur != top: os.close(cur)',
            '        cur = nxt',
            '    base_n = parts[-1]',
            '    meta_n = tmp_n + ".meta"',
            '    def _sha_fd(fd):',
            '        h = hashlib.sha256(); n = 0; os.lseek(fd, 0, os.SEEK_SET)',
            '        while True:',
            '            b = os.read(fd, 65536)',
            '            if not b: break',
            '            n += len(b); h.update(b)',
            '        return n, h.hexdigest()',
            '    if op == "BEGIN":',
            '        fd = os.open(tmp_n, os.O_WRONLY | os.O_CREAT | os.O_EXCL | nf, 0o600, dir_fd=cur)',
            '        st = os.fstat(fd); os.close(fd)',
            '        m = {"uid": uid, "ino": int(st.st_ino), "dev": int(st.st_dev)}',
            '        mfd = os.open(meta_n, os.O_WRONLY | os.O_CREAT | os.O_EXCL | nf, 0o600, dir_fd=cur)',
            '        with os.fdopen(mfd, "w") as mf: mf.write(json.dumps(m))',
            '        os.fsync(cur); print(json.dumps({"ok": True, "offset": 0, "ino": m["ino"]}))',
            '    elif op == "WRITE":',
            '        exp_off, c_sha, b64 = int(sys.argv[5]), sys.argv[6], sys.argv[7]',
            '        mfd = os.open(meta_n, os.O_RDONLY | nf, dir_fd=cur)',
            '        with os.fdopen(mfd, "r") as mf: m = json.load(mf)',
            '        if m.get("uid") != uid: sys.exit(21)',
            '        chunk = base64.b64decode(b64.encode("ascii"), validate=True)',
            '        if hashlib.sha256(chunk).hexdigest() != c_sha: sys.exit(22)',
            '        fd = os.open(tmp_n, os.O_RDWR | nf, dir_fd=cur)',
            '        try:',
            '            st = os.fstat(fd)',
            '            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or int(st.st_ino) != int(m["ino"]) or int(st.st_dev) != int(m["dev"]): sys.exit(21)',
            '            if int(st.st_size) == exp_off + len(chunk):',
            '                os.lseek(fd, exp_off, os.SEEK_SET)',
            '                if hashlib.sha256(os.read(fd, len(chunk))).hexdigest() != c_sha: sys.exit(23)',
            '            elif int(st.st_size) == exp_off:',
            '                os.lseek(fd, exp_off, os.SEEK_SET); os.write(fd, chunk); os.fsync(fd)',
            '            else: sys.exit(23)',
            '        finally: os.close(fd)',
            '        print(json.dumps({"ok": True, "offset": exp_off + len(chunk)}))',
            '    elif op == "COMMIT":',
            '        exp_len, exp_sha, exp_vt, c_only = int(sys.argv[5]), sys.argv[6], sys.argv[7], sys.argv[8]',
            '        mfd = os.open(meta_n, os.O_RDONLY | nf, dir_fd=cur)',
            '        with os.fdopen(mfd, "r") as mf: m = json.load(mf)',
            '        if m.get("uid") != uid: sys.exit(21)',
            '        vfd = os.open(tmp_n, os.O_RDONLY | nf, dir_fd=cur)',
            '        try:',
            '            st = os.fstat(vfd)',
            '            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or int(st.st_ino) != int(m["ino"]) or int(st.st_dev) != int(m["dev"]): sys.exit(21)',
            '            got_len, got_sha = _sha_fd(vfd)',
            '        finally: os.close(vfd)',
            '        if got_len != exp_len or got_sha != exp_sha:',
            '            os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); sys.exit(19)',
            '        if c_only == "1":',
            '            try: os.link(tmp_n, base_n, src_dir_fd=cur, dst_dir_fd=cur)',
            '            except FileExistsError:',
            '                os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); sys.exit(17)',
            '            os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); os.fsync(cur)',
            '        else:',
            '            if exp_vt:',
            '                try: rfd = os.open(base_n, os.O_RDONLY | nf, dir_fd=cur)',
            '                except FileNotFoundError:',
            '                    os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); sys.exit(18)',
            '                try:',
            '                    rst = os.fstat(rfd)',
            '                    if not stat.S_ISREG(rst.st_mode) or rst.st_nlink != 1:',
            '                        os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); sys.exit(2)',
            '                    cur_len, cur_sha = _sha_fd(rfd)',
            '                finally: os.close(rfd)',
            '                if f"sbx:{cur_sha[:32]}:{cur_len}" != exp_vt:',
            '                    os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); sys.exit(18)',
            '            else:',
            '                try:',
            '                    rst = os.lstat(base_n, dir_fd=cur)',
            '                    if not stat.S_ISREG(rst.st_mode) or rst.st_nlink != 1:',
            '                        os.unlink(tmp_n, dir_fd=cur); os.unlink(meta_n, dir_fd=cur); sys.exit(2)',
            '                except FileNotFoundError: pass',
            '            os.replace(tmp_n, base_n, src_dir_fd=cur, dst_dir_fd=cur)',
            '            os.unlink(meta_n, dir_fd=cur); os.fsync(cur)',
            '        print(json.dumps({"ok": True, "size": got_len, "sha256": got_sha}))',
            '    elif op == "ABORT":',
            '        try:',
            '            mfd = os.open(meta_n, os.O_RDONLY | nf, dir_fd=cur)',
            '            with os.fdopen(mfd, "r") as mf: m = json.load(mf)',
            '            if m.get("uid") == uid:',
            '                st = os.lstat(tmp_n, dir_fd=cur)',
            '                if int(st.st_ino) == int(m["ino"]) and int(st.st_dev) == int(m["dev"]):',
            '                    os.unlink(tmp_n, dir_fd=cur)',
            '                os.unlink(meta_n, dir_fd=cur)',
            '        except FileNotFoundError: pass',
            '        print(json.dumps({"ok": True}))',
            'finally:',
            '    if cur != top: os.close(cur)',
            '    os.close(top)',
        ])

        exec_cap = self._default_exec_cap(ws_id)

        def _exec_tx(*args: str) -> Dict[str, Any]:
            cmd = 'python3 -c ' + ' '.join(shlex.quote(x) for x in (tx_script, *args))
            if len(cmd.encode('utf-8')) > MAX_EXEC_COMMAND_BYTES:
                raise ValueError('sandbox-exec-command-too-large')
            res = self.exec_in_workspace(ws_id, cmd, capability=exec_cap, timeout_seconds=20)
            rr = res.get('result') if isinstance(res.get('result'), dict) else {}
            rc = int(rr.get('exit_code', 1))
            if rc == 17:
                raise SandboxBoundaryError(409, 'sandbox-target-already-exists', 'target file already exists')
            if rc == 18:
                raise SandboxBoundaryError(412, 'sandbox-cas-version-mismatch', 'baseline version mismatch')
            if rc != 0:
                raise SandboxBoundaryError(502, 'sandbox-write-file-failed', str(rr.get('stderr') or f'tx-rc-{rc}'))
            out = str(rr.get('stdout') or '').strip()
            return json.loads(out) if out else {'ok': True}

        begun = False
        try:
            _exec_tx('BEGIN', norm_path, tmp_name, upload_id)
            begun = True
            off = 0
            while off < expected_len:
                piece = raw[off:off + _WRITE_CHUNK_RAW_BYTES]
                p_sha = hashlib.sha256(piece).hexdigest()
                b64 = base64.b64encode(piece).decode('ascii')
                _exec_tx('WRITE', norm_path, tmp_name, upload_id, str(off), p_sha, b64)
                off += len(piece)
            _exec_tx(
                'COMMIT',
                norm_path,
                tmp_name,
                upload_id,
                str(expected_len),
                expected_sha256,
                expected_version_token or '',
                '1' if create_only else '0',
            )
            begun = False
            return {
                'path': norm_path,
                'bytes_written': expected_len,
                'sha256': expected_sha256,
                'version_token': f'sbx:{expected_sha256[:32]}:{expected_len}',
            }
        finally:
            if begun:
                try:
                    _exec_tx('ABORT', norm_path, tmp_name, upload_id)
                except Exception:
                    pass

    def write_workspace_file(
        self,
        workspace_id: str,
        path: str,
        content_bytes: bytes,
        *,
        expected_version_token: Optional[str] = None,
        create_only: bool = False,
    ) -> Dict[str, Any]:
        """Legacy bounded single-file upload (`<= 44 KiB`), backed by transactional chunked atomic write."""
        if not isinstance(content_bytes, (bytes, bytearray)):
            raise ValueError('sandbox-write-file-invalid-bytes')
        if len(content_bytes) > MAX_FILE_WRITE_BYTES:
            raise ValueError('sandbox-write-file-too-large')
        return self.write_workspace_file_chunked(
            workspace_id,
            path,
            content_bytes,
            expected_version_token=expected_version_token,
            create_only=create_only,
            max_bytes=MAX_FILE_WRITE_BYTES,
        )

    def capture_slot_frame(
        self,
        workspace_id: str,
        slot: str,
        *,
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        max_width: int = 1280,
        fmt: str = 'png',
        surface: str = 'auto',
        target_id: Optional[str] = None,
        if_none_match: Optional[str] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        slot_cap = validate_sandbox_capability(slot)
        if isinstance(max_width, bool) or not isinstance(max_width, int) or not (64 <= max_width <= 1920):
            raise ValueError('sandbox-frame-invalid-max-width')
        fmt_norm = str(fmt or 'png').strip().lower()
        if fmt_norm not in ('png', 'webp'):
            raise ValueError('sandbox-frame-invalid-format')
        surf_norm = str(surface or 'auto').strip().lower()
        if surf_norm not in ('auto', 'desktop_display', 'browser_page'):
            raise ValueError('sandbox-frame-invalid-surface')
        params: List[Tuple[str, str]] = [
            ('max_width', str(max_width)),
            ('format', fmt_norm),
            ('surface', surf_norm),
        ]
        if expected_generation is not None:
            if isinstance(expected_generation, bool) or not isinstance(expected_generation, int) or expected_generation <= 0:
                raise ValueError('sandbox-invalid-expected-generation')
            params.append(('expected_generation', str(expected_generation)))
        if expected_slot_generation is not None:
            if isinstance(expected_slot_generation, bool) or not isinstance(expected_slot_generation, int) or expected_slot_generation <= 0:
                raise ValueError('sandbox-invalid-expected-slot-generation')
            params.append(('expected_slot_generation', str(expected_slot_generation)))
        if target_id is not None and str(target_id).strip():
            params.append(('target_id', validate_sandbox_segment(str(target_id).strip(), 'sandbox-invalid-target-id')))

        path = (
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/slots/{urllib.parse.quote(slot_cap, safe="")}/frame?{urllib.parse.urlencode(params)}'
        )
        req_headers: Dict[str, str] = {
            'Accept': 'image/webp' if fmt_norm == 'webp' else 'image/png',
            'User-Agent': 'veronica-sandbox-boundary/1',
        }
        if self._bearer_token:
            req_headers['Authorization'] = f'Bearer {self._bearer_token}'
        if if_none_match is not None and str(if_none_match).strip():
            req_headers['If-None-Match'] = str(if_none_match).strip()

        req = urllib.request.Request(f'{self._base_url}{path}', headers=req_headers, method='GET')
        eff_timeout = min(self._timeout, 20.0)

        def _build_frame(status_code: int, raw_bytes: bytes, hdrs: Dict[str, str]) -> Dict[str, Any]:
            ct = hdrs.get('content-type', '').split(';', 1)[0].strip().lower()
            resolved_fmt = 'webp' if ct == 'image/webp' else ('png' if ct == 'image/png' else fmt_norm)
            return {
                'data_bytes': raw_bytes,
                'content_type': ct or f'image/{resolved_fmt}',
                'format': resolved_fmt,
                'generation': int(hdrs.get('x-sandbox-generation') or 0),
                'slot_generation': int(hdrs.get('x-sandbox-slot-generation') or 0),
                'frame_seq': int(hdrs.get('x-sandbox-frame-seq') or 0),
                'captured_at': hdrs.get('x-sandbox-captured-at', ''),
                'etag': hdrs.get('etag') or '',
                'not_modified': status_code == 304,
                'surface': hdrs.get('x-sandbox-frame-surface', ''),
                'width': int(hdrs.get('x-sandbox-frame-width') or 0),
                'height': int(hdrs.get('x-sandbox-frame-height') or 0),
                'target_id': hdrs.get('x-sandbox-target-id') or None,
            }

        try:
            with _NO_REDIRECT_OPENER.open(req, timeout=eff_timeout) as resp:
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                raw = resp.read(MAX_FRAME_BYTES + 1)
                if len(raw) > MAX_FRAME_BYTES:
                    raise SandboxBoundaryError(502, 'sandbox-frame-too-large', 'captured frame exceeds 2 MiB ceiling')
                return _build_frame(resp.status, raw, resp_headers)
        except SandboxBoundaryError:
            raise
        except urllib.error.HTTPError as exc:
            resp_headers = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else ())}
            if exc.code == 304:
                try:
                    exc.close()
                except Exception:
                    pass
                return _build_frame(304, b'', resp_headers)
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
                        detail = str(parsed_err.get('message') or parsed_err.get('error') or parsed_err.get('code') or detail)
                except Exception:
                    pass
            if exc.code in (301, 302, 303, 307, 308):
                raise SandboxBoundaryError(502, 'sandbox-redirect-rejected', 'sandbox upstream redirect rejected') from exc
            if exc.code in (401, 403):
                raise SandboxBoundaryError(502, 'sandbox-upstream-auth-failed', 'sandbox upstream authentication rejected') from exc
            code = (
                'sandbox-not-found'
                if exc.code == 404
                else (
                    'sandbox-conflict'
                    if exc.code in (409, 412)
                    else (
                        'sandbox-slot-not-observable'
                        if exc.code == 422
                        else (
                            'sandbox-rate-limited'
                            if exc.code == 429
                            else (
                                'sandbox-surface-unavailable'
                                if exc.code == 503
                                else 'sandbox-upstream-error'
                            )
                        )
                    )
                )
            )
            status_out = exc.code if exc.code in (400, 404, 409, 412, 422, 429, 503) else 502
            raise SandboxBoundaryError(status_out, code, detail) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise SandboxBoundaryError(502, 'sandbox-unreachable', 'sandbox upstream unreachable') from exc

    def issue_live_connection(
        self,
        workspace_id: str,
        slot: str,
        *,
        protocol_profile: str,
        access_mode: str = 'view',
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        expires_in_seconds: Optional[int] = None,
        control_lease_id: Optional[str] = None,
        control_lease_ttl_seconds: Optional[int] = None,
        takeover: bool = False,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        slot_cap = validate_sandbox_capability(slot)
        proto = validate_live_protocol_profile(protocol_profile)
        mode = validate_sandbox_access_mode(access_mode) or 'view'
        body: Dict[str, Any] = {'protocol_profile': proto, 'access_mode': mode}
        if expected_generation is not None:
            if isinstance(expected_generation, bool) or not isinstance(expected_generation, int) or expected_generation <= 0:
                raise ValueError('sandbox-invalid-expected-generation')
            body['expected_generation'] = expected_generation
        if expected_slot_generation is not None:
            if isinstance(expected_slot_generation, bool) or not isinstance(expected_slot_generation, int) or expected_slot_generation <= 0:
                raise ValueError('sandbox-invalid-expected-slot-generation')
            body['expected_slot_generation'] = expected_slot_generation
        if expires_in_seconds is not None:
            if isinstance(expires_in_seconds, bool) or not isinstance(expires_in_seconds, int) or not (10 <= expires_in_seconds <= 300):
                raise ValueError('sandbox-invalid-expires-in-seconds')
            body['expires_in_seconds'] = expires_in_seconds
        if control_lease_id is not None and str(control_lease_id).strip():
            body['control_lease_id'] = validate_sandbox_segment(str(control_lease_id).strip(), 'sandbox-invalid-control-lease-id')
        if control_lease_ttl_seconds is not None:
            if isinstance(control_lease_ttl_seconds, bool) or not isinstance(control_lease_ttl_seconds, int) or not (5 <= control_lease_ttl_seconds <= 120):
                raise ValueError('sandbox-invalid-control-lease-ttl')
            body['control_lease_ttl_seconds'] = control_lease_ttl_seconds
        if takeover:
            body['takeover'] = True

        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/slots/{urllib.parse.quote(slot_cap, safe="")}/connections',
            body=body,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-connection-payload')
        out = dict(data)
        raw_gw = out.get('gateway_uri')
        if not isinstance(raw_gw, str) or not raw_gw.strip():
            raise SandboxBoundaryError(502, 'sandbox-invalid-connection-gateway-uri')
        try:
            out['gateway_uri'] = validate_live_gateway_uri(raw_gw, proto, allowed_hosts=self._live_allowed_hosts)
        except ValueError as exc:
            raise SandboxBoundaryError(502, 'sandbox-unsafe-connection-gateway-uri', str(exc)) from exc
        return out

    def update_live_connection_mode(
        self,
        connection_id: str,
        *,
        access_mode: str,
        control_lease_id: Optional[str] = None,
        control_lease_ttl_seconds: Optional[int] = None,
        takeover: bool = False,
        release_lease: bool = False,
    ) -> Dict[str, Any]:
        cid = validate_sandbox_segment(connection_id, 'sandbox-invalid-connection-id')
        mode = validate_sandbox_access_mode(access_mode)
        if mode is None:
            raise ValueError('sandbox-invalid-access-mode')
        if type(takeover) is not bool:
            raise ValueError('sandbox-invalid-takeover-flag')
        if type(release_lease) is not bool:
            raise ValueError('sandbox-invalid-release-lease-flag')
        body: Dict[str, Any] = {'access_mode': mode}
        if control_lease_id is not None and str(control_lease_id).strip():
            body['control_lease_id'] = validate_sandbox_segment(
                str(control_lease_id).strip(), 'sandbox-invalid-control-lease-id'
            )
        if control_lease_ttl_seconds is not None:
            if (
                isinstance(control_lease_ttl_seconds, bool)
                or not isinstance(control_lease_ttl_seconds, int)
                or not (5 <= control_lease_ttl_seconds <= 120)
            ):
                raise ValueError('sandbox-invalid-control-lease-ttl')
            body['control_lease_ttl_seconds'] = control_lease_ttl_seconds
        if takeover:
            body['takeover'] = True
        if release_lease:
            body['release_lease'] = True
        data, _ = self._request(
            'POST',
            f'/composable/connections/{urllib.parse.quote(cid, safe="")}/mode',
            body=body,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-connection-mode-payload')
        return dict(data)

    def revoke_live_connection(self, connection_id: str) -> Dict[str, Any]:
        cid = validate_sandbox_segment(connection_id, 'sandbox-invalid-connection-id')
        data, _ = self._request('DELETE', f'/composable/connections/{urllib.parse.quote(cid, safe="")}')
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-connection-revoke-payload')
        return dict(data)

    def acquire_control_lease(
        self,
        workspace_id: str,
        slot: str,
        *,
        expected_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
        ttl_seconds: int = 30,
        force: bool = False,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        slot_cap = validate_sandbox_capability(slot)
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not (5 <= ttl_seconds <= 120):
            raise ValueError('sandbox-invalid-control-lease-ttl')
        body: Dict[str, Any] = {'ttl_seconds': ttl_seconds}
        if expected_generation is not None:
            if isinstance(expected_generation, bool) or not isinstance(expected_generation, int) or expected_generation <= 0:
                raise ValueError('sandbox-invalid-expected-generation')
            body['expected_generation'] = expected_generation
        if expected_slot_generation is not None:
            if isinstance(expected_slot_generation, bool) or not isinstance(expected_slot_generation, int) or expected_slot_generation <= 0:
                raise ValueError('sandbox-invalid-expected-slot-generation')
            body['expected_slot_generation'] = expected_slot_generation
        if force:
            body['force'] = True
        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/slots/{urllib.parse.quote(slot_cap, safe="")}/control-leases',
            body=body,
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-control-lease-payload')
        return dict(data)

    def renew_control_lease(self, control_lease_id: str, *, ttl_seconds: int = 30) -> Dict[str, Any]:
        lid = validate_sandbox_segment(control_lease_id, 'sandbox-invalid-control-lease-id')
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not (5 <= ttl_seconds <= 120):
            raise ValueError('sandbox-invalid-control-lease-ttl')
        data, _ = self._request(
            'POST',
            f'/composable/control-leases/{urllib.parse.quote(lid, safe="")}/renew',
            body={'ttl_seconds': ttl_seconds},
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-control-lease-renew-payload')
        return dict(data)

    def release_control_lease(self, control_lease_id: str) -> Dict[str, Any]:
        lid = validate_sandbox_segment(control_lease_id, 'sandbox-invalid-control-lease-id')
        data, _ = self._request('DELETE', f'/composable/control-leases/{urllib.parse.quote(lid, safe="")}')
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-control-lease-release-payload')
        return dict(data)

    # ── Composable Slot-Level Bypass Recording (Plan A: short-TTL Seekable WebM buffer) ──

    def start_slot_recording(
        self,
        workspace_id: str,
        slot: str,
        *,
        idempotency_key: str,
        surface: str = 'desktop_display',
        profile: str = 'webm-vp8',
        width: int = 1280,
        height: int = 720,
        fps: int = 15,
        bitrate_kbps: int = 1200,
        keyframe_interval_seconds: int = 2,
        max_duration_seconds: int = 1800,
        retention_seconds: int = 3600,
        expected_workspace_generation: Optional[int] = None,
        expected_slot_generation: Optional[int] = None,
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        slot_cap = validate_sandbox_capability(slot)
        idem = str(idempotency_key or '').strip()
        if not idem or len(idem) > 128 or any(ch in idem for ch in ('\r', '\n', '\x00')):
            raise ValueError('sandbox-invalid-idempotency-key')
        body: Dict[str, Any] = {
            'profile': str(profile or 'webm-vp8'),
            'surface': str(surface or 'desktop_display'),
            'width': max(320, min(int(width), 1920)),
            'height': max(240, min(int(height), 1080)),
            'fps': max(1, min(int(fps), 30)),
            'bitrate_kbps': max(200, min(int(bitrate_kbps), 2500)),
            'keyframe_interval_seconds': max(1, min(int(keyframe_interval_seconds), 10)),
            'max_duration_seconds': max(10, min(int(max_duration_seconds), 1800)),
            'retention_seconds': max(60, min(int(retention_seconds), 86400)),
        }
        if expected_workspace_generation is not None and int(expected_workspace_generation) > 0:
            body['expected_workspace_generation'] = int(expected_workspace_generation)
        if expected_slot_generation is not None and int(expected_slot_generation) > 0:
            body['expected_slot_generation'] = int(expected_slot_generation)
        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}'
            f'/slots/{urllib.parse.quote(slot_cap, safe="")}/recordings',
            body=body,
            headers={'Idempotency-Key': idem},
        )
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-recording-start-payload')
        return dict(data)

    def get_recording(self, recording_id: str) -> Dict[str, Any]:
        rid = validate_sandbox_segment(recording_id, 'sandbox-invalid-recording-id')
        data, _ = self._request('GET', f'/composable/recordings/{urllib.parse.quote(rid, safe="")}')
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-recording-payload')
        return dict(data)

    def list_workspace_recordings(
        self,
        workspace_id: str,
        *,
        limit: int = 50,
        cursor: str = '',
    ) -> Dict[str, Any]:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        params: Dict[str, str] = {'limit': str(max(1, min(int(limit), 100)))}
        if cursor:
            params['cursor'] = str(cursor)
        q = urllib.parse.urlencode(params)
        data, _ = self._request('GET', f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/recordings?{q}')
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-recording-list-payload')
        return dict(data)

    def sample_recording_clock(self, recording_id: str) -> Dict[str, Any]:
        rid = validate_sandbox_segment(recording_id, 'sandbox-invalid-recording-id')
        data, _ = self._request('GET', f'/composable/recordings/{urllib.parse.quote(rid, safe="")}/clock')
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-recording-clock-payload')
        return dict(data)

    def finalize_recording(self, recording_id: str) -> Dict[str, Any]:
        rid = validate_sandbox_segment(recording_id, 'sandbox-invalid-recording-id')
        data, _ = self._request('POST', f'/composable/recordings/{urllib.parse.quote(rid, safe="")}/finalize', body={})
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-recording-finalize-payload')
        return dict(data)

    def delete_recording(self, recording_id: str) -> Dict[str, Any]:
        rid = validate_sandbox_segment(recording_id, 'sandbox-invalid-recording-id')
        data, _ = self._request('DELETE', f'/composable/recordings/{urllib.parse.quote(rid, safe="")}')
        if not isinstance(data, dict):
            raise SandboxBoundaryError(502, 'sandbox-invalid-recording-delete-payload')
        return dict(data)

    def download_recording_video_to_file(
        self,
        recording_id: str,
        dest_path: str,
        *,
        max_bytes: int = 512 * 1024 * 1024,
        timeout_seconds: float = 120.0,
        expected_size_bytes: Optional[int] = None,
        expected_sha256: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Stream a finalized Seekable WebM recording from Sandbox directly to disk with bounded memory.

        Validates EBML/WebM magic header, non-empty size, Content-Length completeness,
        and derives a strong local ETag from SHA-256 (never trusting upstream MIME or headers).
        """
        rid = validate_sandbox_segment(recording_id, 'sandbox-invalid-recording-id')
        path = f'/composable/recordings/{urllib.parse.quote(rid, safe="")}/video'
        req_headers = {
            'Accept': 'video/webm, application/octet-stream',
            'Accept-Encoding': 'identity',
            'User-Agent': 'Veronica-Sandbox-Boundary/1.0',
        }
        if self._bearer_token:
            req_headers['Authorization'] = f'Bearer {self._bearer_token}'
        req = urllib.request.Request(f'{self._base_url}{path}', headers=req_headers, method='GET')
        dest_dir = os.path.dirname(os.path.abspath(dest_path)) or '.'
        os.makedirs(dest_dir, exist_ok=True)
        tmp_path: Optional[str] = None
        hasher = hashlib.sha256()
        total_bytes = 0
        header_buf = bytearray()
        try:
            with _NO_REDIRECT_OPENER.open(req, timeout=timeout_seconds) as resp:
                status = int(getattr(resp, 'status', 200))
                if status != 200:
                    raise SandboxBoundaryError(status, 'sandbox-recording-download-failed', f'status={status}')
                raw_ct = str(resp.headers.get('Content-Type') or 'video/webm').split(';', 1)[0].strip().lower()
                if raw_ct and raw_ct not in ('video/webm', 'application/octet-stream'):
                    raise SandboxBoundaryError(502, 'sandbox-recording-invalid-mime', f'content_type={raw_ct[:48]}')
                raw_cl = str(resp.headers.get('Content-Length') or '').strip()
                header_expected_len: Optional[int] = None
                if raw_cl:
                    if not raw_cl.isascii() or not raw_cl.isdigit():
                        raise SandboxBoundaryError(502, 'sandbox-recording-invalid-content-length')
                    header_expected_len = int(raw_cl)
                    if header_expected_len <= 0 or header_expected_len > max_bytes:
                        raise SandboxBoundaryError(502, 'sandbox-recording-invalid-size')
                fd, tmp_path = tempfile.mkstemp(prefix='.rec_', suffix='.tmp', dir=dest_dir)
                with os.fdopen(fd, 'wb') as f:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        if len(header_buf) < 4:
                            header_buf.extend(chunk[: 4 - len(header_buf)])
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            raise SandboxBoundaryError(502, 'sandbox-recording-too-large')
                        hasher.update(chunk)
                        f.write(chunk)
            # Strict EBML / WebM magic check (0x1A 0x45 0xDF 0xA3) and completeness checks
            if total_bytes < 4 or bytes(header_buf[:4]) != b'\x1a\x45\xdf\xa3':
                raise SandboxBoundaryError(502, 'sandbox-recording-invalid-webm')
            if header_expected_len is not None and total_bytes != header_expected_len:
                raise SandboxBoundaryError(502, 'sandbox-recording-truncated')
            if expected_size_bytes is not None and expected_size_bytes > 0 and total_bytes != int(expected_size_bytes):
                raise SandboxBoundaryError(502, 'sandbox-recording-size-mismatch')
            digest = hasher.hexdigest()
            if expected_sha256 and str(expected_sha256).strip().lower() != digest:
                raise SandboxBoundaryError(502, 'sandbox-recording-digest-mismatch')
            assert tmp_path is not None
            os.replace(tmp_path, dest_path)
            tmp_path = None
            return {
                'content_type': 'video/webm',
                'size_bytes': total_bytes,
                'sha256': digest,
                'etag': f'"{digest[:32]}"',
            }
        except urllib.error.HTTPError as exc:
            raise SandboxBoundaryError(int(exc.code), f'sandbox-recording-http-{exc.code}') from exc
        except SandboxBoundaryError:
            raise
        except Exception as exc:
            raise SandboxBoundaryError(502, 'sandbox-recording-download-error', str(exc)[:200]) from exc
        finally:
            if tmp_path:
                try:
                    if os.path.exists(tmp_path):
                        os.unlink(tmp_path)
                except OSError:
                    pass

    def list_network_policies(self) -> List[Dict[str, Any]]:
        data, _ = self._request('GET', '/composable/network-policies')
        if not isinstance(data, list):
            return []
        return [dict(item) for item in data if isinstance(item, dict)]

    # ── Lifecycle Governance (shell-echo/sandbox ADR 0061/0062) ──────────

    _UINT64_MAX = (1 << 64) - 1
    _SHA256_HEX_RE = re.compile(r'^[0-9a-fA-F]{64}$')

    @classmethod
    def _validate_lifecycle_workspace_id(cls, workspace_id: str) -> str:
        ws_id = validate_sandbox_segment(workspace_id, 'sandbox-invalid-workspace-id')
        if '..' in ws_id:
            raise ValueError('sandbox-invalid-workspace-id')
        return ws_id

    @classmethod
    def _validate_uint64(cls, value: Any, error_code: str, *, allow_zero: bool = False) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(error_code)
        lo = 0 if allow_zero else 1
        if value < lo or value > cls._UINT64_MAX:
            raise ValueError(error_code)
        return value

    def hibernate_workspace(
        self,
        workspace_id: str,
        *,
        expected_generation: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Trigger single-generation hibernation for an idle composable workspace.

        `expected_generation`, when supplied, is the target **workspace generation** (uint64 > 0).
        """
        ws_id = self._validate_lifecycle_workspace_id(workspace_id)
        body: Dict[str, Any] = {}
        if expected_generation is not None:
            body['expected_generation'] = self._validate_uint64(
                expected_generation, 'sandbox-invalid-expected-generation'
            )
        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/hibernate',
            body=body,
        )
        if not isinstance(data, dict) or data.get('workspace_id') != ws_id or not isinstance(data.get('state'), str) or not data['state'].strip():
            raise SandboxBoundaryError(502, 'sandbox-invalid-hibernation-payload')
        return dict(data)

    def hydrate_workspace(
        self,
        workspace_id: str,
        *,
        expected_generation: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Hydrate a hibernated composable workspace back to active state.

        `expected_generation`, when supplied, is the **hibernation generation** (uint64 > 0).
        """
        ws_id = self._validate_lifecycle_workspace_id(workspace_id)
        body: Dict[str, Any] = {}
        if expected_generation is not None:
            body['expected_generation'] = self._validate_uint64(
                expected_generation, 'sandbox-invalid-expected-generation'
            )
        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/hydrate',
            body=body,
        )
        if not isinstance(data, dict) or data.get('workspace_id') != ws_id or not isinstance(data.get('state'), str) or not data['state'].strip():
            raise SandboxBoundaryError(502, 'sandbox-invalid-hibernation-payload')
        return dict(data)

    def get_hibernation_status(self, workspace_id: str) -> Dict[str, Any]:
        """Inspect hibernation record for a composable workspace."""
        ws_id = self._validate_lifecycle_workspace_id(workspace_id)
        data, _ = self._request(
            'GET',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/hibernation',
        )
        if not isinstance(data, dict) or data.get('workspace_id') != ws_id or not isinstance(data.get('state'), str) or not data['state'].strip():
            raise SandboxBoundaryError(502, 'sandbox-invalid-hibernation-payload')
        return dict(data)

    def erase_workspace(
        self,
        workspace_id: str,
        *,
        expected_generation: int,
        kms_key_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Request verifiable physical compliance erasure with SHA-256 receipt.

        `expected_generation` (positive uint64 workspace generation) is mandatory so a delayed
        erasure request can never wipe a recreated workspace of the same ID.
        """
        ws_id = self._validate_lifecycle_workspace_id(workspace_id)
        exp_gen = self._validate_uint64(expected_generation, 'sandbox-invalid-expected-generation')
        body: Dict[str, Any] = {'expected_generation': exp_gen}
        if kms_key_id is not None:
            if not isinstance(kms_key_id, str):
                raise ValueError('sandbox-invalid-kms-key-id')
            clean_kms = kms_key_id.strip()
            if len(clean_kms.encode('utf-8')) > 256 or any(ch in clean_kms for ch in ('\r', '\n', '\x00')):
                raise ValueError('sandbox-invalid-kms-key-id')
            if clean_kms:
                body['kms_key_id'] = clean_kms
        data, _ = self._request(
            'POST',
            f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/erase',
            body=body,
        )
        if (
            not isinstance(data, dict)
            or data.get('workspace_id') != ws_id
            or data.get('workspace_generation') != exp_gen
            or not isinstance(data.get('receipt_id'), str)
            or not data['receipt_id'].strip()
            or not isinstance(data.get('state'), str)
            or not data['state'].strip()
            or not isinstance(data.get('digest_sha256'), str)
            or not self._SHA256_HEX_RE.fullmatch(data['digest_sha256'])
            or data.get('remaining_volumes', 0) != 0
            or data.get('remaining_snapshots', 0) != 0
        ):
            raise SandboxBoundaryError(502, 'sandbox-invalid-erasure-payload')
        return dict(data)

    def get_erasure_status(
        self,
        workspace_id: str,
        *,
        generation: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Query verifiable physical compliance erasure status and receipt."""
        ws_id = self._validate_lifecycle_workspace_id(workspace_id)
        path = f'/composable/workspaces/{urllib.parse.quote(ws_id, safe="")}/erasure'
        if generation is not None:
            gen = self._validate_uint64(generation, 'sandbox-invalid-generation')
            path = f'{path}?generation={gen}'
        data, _ = self._request('GET', path)
        if not isinstance(data, dict) or data.get('workspace_id') != ws_id or not isinstance(data.get('state'), str) or not data['state'].strip():
            raise SandboxBoundaryError(502, 'sandbox-invalid-erasure-payload')
        return dict(data)

    def read_metering_events(self, *, after_seq: int = 0, limit: int = 200) -> Dict[str, Any]:
        """Read durable WAL infrastructure metering events after `after_seq` (requires composable:metering scope)."""
        seq = self._validate_uint64(after_seq, 'sandbox-invalid-after-seq', allow_zero=True)
        if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= 1000):
            raise ValueError('sandbox-invalid-metering-limit')
        qs = urllib.parse.urlencode({'after_seq': str(seq), 'limit': str(limit)})
        data, _ = self._request('GET', f'/composable/metering/events?{qs}')
        if (
            not isinstance(data, dict)
            or not isinstance(data.get('records'), list)
            or isinstance(data.get('next_seq'), bool)
            or not isinstance(data.get('next_seq'), int)
            or data['next_seq'] < 0
        ):
            raise SandboxBoundaryError(502, 'sandbox-invalid-metering-payload')
        return dict(data)

    def ack_metering_events(self, ack_seq: int) -> Dict[str, Any]:
        """Acknowledge durable WAL metering events up to `ack_seq` (requires composable:metering scope)."""
        seq = self._validate_uint64(ack_seq, 'sandbox-invalid-ack-seq')
        data, _ = self._request('POST', '/composable/metering/ack', body={'ack_seq': seq})
        if not isinstance(data, dict) or data.get('acknowledged') is not True:
            raise SandboxBoundaryError(502, 'sandbox-invalid-metering-payload')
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
    network_policy_ref = os.environ.get(SANDBOX_NETWORK_POLICY_REF_ENV_VAR, '').strip() or None
    raw_live_hosts = os.environ.get(SANDBOX_LIVE_ALLOWED_HOSTS_ENV_VAR, '').strip()
    live_allowed_hosts = [h.strip() for h in raw_live_hosts.split(',') if h.strip()] if raw_live_hosts else None
    return ShellEchoSandboxAdapter(
        base_url,
        bearer_token=token,
        timeout_seconds=timeout_sec,
        network_policy_ref=network_policy_ref,
        live_allowed_hosts=live_allowed_hosts,
    )
