"""Pluggable Boundary-4 Office Engine Adapters & Standard WOPI Host Protocol.

Zero external dependencies (Python 3.14+ stdlib only).

Supported pluggable providers (configured per tenant / application in TenantPreviewPolicy):
  - `collabora_wopi`: Standard MS-WOPI Host compatible with Collabora Online (MPL-2.0) and M365 WOPI.
  - `onlyoffice`: ONLYOFFICE Docs HS256 JWT-signed session config & verified callback writeback.
  - `wps_weboffice`: Commercial WPS WebOffice launch-contract adapter (read-only prototype until
    full WPS file-callback endpoints are attached and verified).

Security invariants:
  - Never exposes object-storage presigned URLs, bucket credentials, or host paths to browsers or engines.
  - Session tokens (`voff_...`) are high-entropy, short-lived, single-file, provider-bound, mode-bound,
    SHA-256 hashed at rest, and immediately revoked on BP03R2 session erasure or tenant suspension.
  - Read-only (`view` / `present`) sessions ALWAYS persist `can_edit=0` and can never lock or write.
  - Download-restricted files (`can_download=False`) NEVER issue browser-held raw-file-fetching tokens
    unless a trusted engine-channel shared secret (`VERONICA_OFFICE_ENGINE_TRUSTED_SECRET`) is enforced
    on the engine-to-Veronica fetch endpoint.
  - All outbound HTTP calls (health probe, WOPI discovery, ONLYOFFICE callback download) resolve DNS,
    validate every resolved IP against IMDS / link-local / multicast / unspecified (and platform endpoint
    allowlist `VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS` when configured), pin the validated IP directly
    at TCP connect time (preventing DNS rebinding), and disable redirects and proxy env vars.
  - Immutable `delivery_revision` sources are NEVER overwritten in place (`PutFile` rejected; `PutRelativeFile`
    routes through governed delivery revision / copy workflows when explicitly authorized).
  - Every writeback enforces serialized per-file lock + erasure generation fence + storage CAS +
    full-bytes BP03R3 content safety inspection + atomic idempotency before committing.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import secrets
import socket
import ssl
import threading
import time
from typing import Any, Callable, Dict, Mapping, Optional, Protocol, Sequence, Tuple
from urllib import parse as urlparse
from uuid import uuid4

from veronica.safe_archive import SafeXmlError, parse_xml_strict
import xml.etree.ElementTree as ET

from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry
from veronica.preview_contract import (
    OFFICE_FORMATS,
    OFFICE_SESSION_MODES,
    WRITABLE_OFFICE_FORMATS,
    OfficeEngineConfig,
    PreviewContractError,
)


WOPI_LOCK_TTL_SECONDS = 30 * 60  # Standard MS-WOPI 30-minute lock TTL
MAX_OFFICE_CALLBACK_BYTES = 50 * 1024 * 1024  # 50 MiB hard ceiling on engine writeback
_OFFICE_TOKEN_PREFIX = 'voff_'

_IMDS_HOSTS = frozenset(('169.254.169.254', '100.100.100.200', 'metadata.google.internal', 'fd00:ec2::254'))
_IMDS_IPS = frozenset((
    ipaddress.ip_address('169.254.169.254'),
    ipaddress.ip_address('100.100.100.200'),
    ipaddress.ip_address('fd00:ec2::254'),
))


class OfficeEngineError(RuntimeError):
    """Normalized Boundary-4 Office engine error with HTTP status code."""

    def __init__(
        self,
        code: str,
        *,
        status_code: int = 502,
        wopi_lock: Optional[str] = None,
        detail: str = '',
    ) -> None:
        self.code = code
        self.status_code = status_code
        self.wopi_lock = wopi_lock
        self.detail = detail
        super().__init__(f'{code}:{detail}' if detail else code)


# ── Pure-Stdlib HS256 JWT (for ONLYOFFICE Docs) ──────────────────────────────

def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def _b64url_decode(val: str) -> bytes:
    pad = '=' * ((4 - (len(val) % 4)) % 4)
    return base64.urlsafe_b64decode((val + pad).encode('ascii'))


def sign_hs256_jwt(payload: Mapping[str, Any], secret: str) -> str:
    """Create a standard RFC 7519 HS256 JWT using Python stdlib only."""
    if not secret or len(secret) < 16:
        raise OfficeEngineError('office-jwt-secret-too-short', status_code=500)
    hdr_b64 = _b64url_encode(json.dumps({'alg': 'HS256', 'typ': 'JWT'}, separators=(',', ':')).encode('utf-8'))
    pay_b64 = _b64url_encode(json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8'))
    signing_input = f'{hdr_b64}.{pay_b64}'.encode('ascii')
    sig = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
    return f'{hdr_b64}.{pay_b64}.{_b64url_encode(sig)}'


def verify_hs256_jwt(token: str, secret: str, *, now: Optional[float] = None) -> Dict[str, Any]:
    """Verify an HS256 JWT strictly (rejects `alg: none`, wrong alg, tampered sig, or expired `exp`)."""
    if not isinstance(token, str) or token.count('.') != 2:
        raise OfficeEngineError('office-jwt-malformed', status_code=401)
    if not secret or len(secret) < 16:
        raise OfficeEngineError('office-jwt-secret-unconfigured', status_code=500)
    hdr_b64, pay_b64, sig_b64 = token.split('.')
    try:
        hdr = json.loads(_b64url_decode(hdr_b64).decode('utf-8'))
        pay = json.loads(_b64url_decode(pay_b64).decode('utf-8'))
        provided_sig = _b64url_decode(sig_b64)
    except Exception as exc:
        raise OfficeEngineError('office-jwt-decode-failed', status_code=401) from exc
    if not isinstance(hdr, dict) or hdr.get('alg') != 'HS256':
        raise OfficeEngineError('office-jwt-unsupported-alg', status_code=401)
    if not isinstance(pay, dict):
        raise OfficeEngineError('office-jwt-invalid-payload', status_code=401)
    expected_sig = hmac.new(secret.encode('utf-8'), f'{hdr_b64}.{pay_b64}'.encode('ascii'), hashlib.sha256).digest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        raise OfficeEngineError('office-jwt-signature-invalid', status_code=401)
    ts = time.time() if now is None else float(now)
    exp = pay.get('exp')
    if exp is not None:
        if isinstance(exp, bool) or not isinstance(exp, (int, float)) or ts >= float(exp):
            raise OfficeEngineError('office-jwt-expired', status_code=401)
    return pay


# ── DNS-Pinned, Redirect-Free, Platform-Allowlisted Outbound HTTP Client ─────

def _normalize_origin(url: str) -> str:
    p = urlparse.urlparse(url)
    if p.scheme not in ('http', 'https') or not p.hostname:
        raise OfficeEngineError('office-engine-unsafe-url', status_code=400)
    if p.username or p.password:
        raise OfficeEngineError('office-engine-url-credentials-forbidden', status_code=400)
    port = p.port or (443 if p.scheme == 'https' else 80)
    return f'{p.scheme}://{p.hostname.lower()}:{port}'


def _platform_allowed_office_origins() -> Optional[Tuple[str, ...]]:
    raw = os.environ.get('VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS', '').strip()
    if not raw:
        return None
    out = []
    for item in raw.split(','):
        cleaned = item.strip()
        if cleaned:
            out.append(_normalize_origin(cleaned))
    return tuple(out)


def _validate_and_resolve_engine_url(
    url: str,
    *,
    expected_origin: Optional[str] = None,
    allowed_origins: Optional[Sequence[str]] = None,
) -> Tuple[str, str, int, str, str]:
    """Validate URL + platform origin allowlist + DNS resolution (blocking IMDS, link-local, multicast).

    Returns `(scheme, hostname, port, pinned_ip, path_and_query)`.
    """
    parsed = urlparse.urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        raise OfficeEngineError('office-engine-unsafe-url', status_code=400)
    if parsed.username or parsed.password:
        raise OfficeEngineError('office-engine-url-credentials-forbidden', status_code=400)
    host = parsed.hostname.lower()
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    norm_origin = f'{parsed.scheme}://{host}:{port}'

    if host in _IMDS_HOSTS:
        raise OfficeEngineError('office-engine-imds-blocked', status_code=403)

    if expected_origin is not None:
        if norm_origin != _normalize_origin(expected_origin):
            raise OfficeEngineError('office-callback-url-origin-mismatch', status_code=403)

    platform_allow = _platform_allowed_office_origins()
    if platform_allow is not None and norm_origin not in platform_allow:
        raise OfficeEngineError('office-engine-origin-not-platform-approved', status_code=403)

    if allowed_origins is not None:
        norm_allowed = {_normalize_origin(o) for o in allowed_origins if o}
        if norm_origin not in norm_allowed:
            raise OfficeEngineError('office-engine-origin-not-approved', status_code=403)

    # Resolve DNS and validate EVERY returned IP before opening a single socket
    resolved_ips = []
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise OfficeEngineError('office-engine-dns-resolution-failed', status_code=502) from exc
    if not infos:
        raise OfficeEngineError('office-engine-dns-empty', status_code=502)

    for info in infos:
        raw_ip = info[4][0].split('%', 1)[0]
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError as exc:
            raise OfficeEngineError('office-engine-invalid-ip', status_code=403) from exc
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if ip in _IMDS_IPS or ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            raise OfficeEngineError('office-engine-forbidden-ip', status_code=403)
        # P1-A: Reject private/loopback/reserved targets unless explicitly approved via platform allowlist
        # or explicit self-hosted private-endpoint opt-in.
        allow_private = (
            platform_allow is not None
            or os.environ.get('VERONICA_OFFICE_ENGINE_ALLOW_PRIVATE_ENDPOINTS', '').strip() == '1'
        )
        if not allow_private and (ip.is_private or ip.is_loopback or ip.is_reserved):
            raise OfficeEngineError('office-engine-private-ip-not-approved', status_code=403)
        resolved_ips.append(str(ip))

    path_q = parsed.path or '/'
    if parsed.query:
        path_q = f'{path_q}?{parsed.query}'
    return parsed.scheme, host, port, resolved_ips[0], path_q


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPSConnection pinned to a pre-validated IP with SNI & cert verification against the real hostname."""

    def __init__(self, host: str, port: int, *, pinned_ip: str, timeout: float) -> None:
        self._pinned_ip = pinned_ip
        ctx = ssl.create_default_context()
        super().__init__(host=host, port=port, timeout=timeout, context=ctx)

    def connect(self) -> None:
        sock = socket.create_connection((self._pinned_ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def _pinned_http_get(
    url: str,
    *,
    timeout: float = 3.0,
    max_bytes: int = 64 * 1024,
    expected_origin: Optional[str] = None,
    allowed_origins: Optional[Sequence[str]] = None,
) -> Tuple[int, bytes]:
    """Execute a redirect-free, proxy-free, DNS-pinned HTTP/HTTPS GET bounded to `max_bytes`."""
    scheme, host, port, pinned_ip, path_q = _validate_and_resolve_engine_url(
        url, expected_origin=expected_origin, allowed_origins=allowed_origins
    )
    conn: http.client.HTTPConnection
    if scheme == 'https':
        conn = _PinnedHTTPSConnection(host, port, pinned_ip=pinned_ip, timeout=timeout)
    else:
        conn = http.client.HTTPConnection(pinned_ip, port, timeout=timeout)
    try:
        host_hdr = host if (scheme == 'http' and port == 80) or (scheme == 'https' and port == 443) else f'{host}:{port}'
        conn.request('GET', path_q, headers={'Host': host_hdr, 'User-Agent': 'Veronica-Preview/1.0', 'Connection': 'close'})
        resp = conn.getresponse()
        status = int(resp.status)
        if 300 <= status < 400:
            raise OfficeEngineError('office-engine-redirect-blocked', status_code=403)
        body = resp.read(max_bytes + 1)
        if len(body) > max_bytes:
            raise OfficeEngineError('office-engine-response-too-large', status_code=413)
        return status, body
    except OfficeEngineError:
        raise
    except Exception as exc:
        raise OfficeEngineError('office-engine-connect-failed', status_code=502) from exc
    finally:
        try:
            conn.close()
        except Exception:
            pass


# ── Pluggable Engine Adapter Interface ───────────────────────────────────────

_COLLABORA_THEME_CSS_VARS: Dict[str, str] = {
    'dark': (
        '--color-background-darker=#09090b;'
        '--color-background-dark=#111114;'
        '--color-background-normal=#18181b;'
        '--color-background-lighter=#27272a;'
        '--color-main-text=#fafafa;'
        '--color-text-darker=#f4f4f5;'
        '--color-text-dark=#e4e4e7;'
        '--color-text-lighter=#a1a1aa;'
        '--color-border=#27272a;'
        '--color-border-dark=#3f3f46;'
        '--color-primary=#38bdf8;'
        '--color-primary-dark=#0284c7;'
        '--color-primary-text=#09090b;'
        '--color-box-shadow=none;'
        '--impress-color=#18181b;'
        '--writer-color=#18181b;'
        '--calc-color=#18181b;'
        '--draw-color=#18181b;'
    ),
    'light': (
        '--color-background-darker=#f4f4f5;'
        '--color-background-dark=#fafafa;'
        '--color-background-normal=#ffffff;'
        '--color-background-lighter=#f4f4f5;'
        '--color-main-text=#09090b;'
        '--color-text-darker=#09090b;'
        '--color-text-dark=#18181b;'
        '--color-text-lighter=#71717a;'
        '--color-border=#e4e4e7;'
        '--color-border-dark=#d4d4d8;'
        '--color-primary=#0f172a;'
        '--color-primary-dark=#020617;'
        '--color-primary-text=#ffffff;'
        '--color-box-shadow=none;'
        '--impress-color=#f4f4f5;'
        '--writer-color=#f4f4f5;'
        '--calc-color=#f4f4f5;'
        '--draw-color=#f4f4f5;'
    ),
}
_VALID_THEMES = frozenset(('dark', 'light'))
_VALID_UI_MODES = frozenset(('compact', 'tabbed'))


class OfficeEngineAdapter(Protocol):
    provider: str

    def probe_health(self, config: OfficeEngineConfig) -> Dict[str, Any]:
        ...

    def build_session_launch(
        self,
        *,
        config: OfficeEngineConfig,
        session_id: str,
        access_token: str,
        access_token_ttl_ms: int,
        filename: str,
        fmt: str,
        mode: str,
        can_edit: bool,
        can_present: bool,
        can_download: bool,
        wopi_host_base_url: str,
        principal_label: str,
        secret_resolver: Callable[[Optional[str]], Optional[str]],
        strict_fail_closed: bool = False,
    ) -> Dict[str, Any]:
        ...


class CollaboraWopiEngineAdapter:
    """Standard WOPI client adapter for Collabora Online (MPL-2.0) and Microsoft 365 WOPI."""

    provider = 'collabora_wopi'

    def __init__(self) -> None:
        self._discovery_cache: Dict[str, Tuple[float, Dict[Tuple[str, str], str]]] = {}

    def _fetch_discovery_actions(self, endpoint_url: str, *, strict: bool = False) -> Dict[Tuple[str, str], str]:
        now = time.time()
        cached = self._discovery_cache.get(endpoint_url)
        if cached is not None and (now - cached[0]) < 300.0 and (cached[1] or not strict):
            return cached[1]
        try:
            status, raw = _pinned_http_get(
                f'{endpoint_url.rstrip("/")}/hosting/discovery',
                timeout=3.0,
                max_bytes=256 * 1024,
                expected_origin=endpoint_url,
            )
        except OfficeEngineError:
            if strict:
                raise
            return {}
        if not (200 <= status < 300):
            if strict:
                raise OfficeEngineError('wopi-discovery-http-error', status_code=503)
            return {}
        actions: Dict[Tuple[str, str], str] = {}
        if raw.lstrip().startswith(b'<') or raw.startswith((b'\xef\xbb\xbf', b'\xff\xfe', b'\xfe\xff', b'\x00\x00\xfe\xff')):
            try:
                root = parse_xml_strict(raw, 'wopi-discovery', max_bytes=256 * 1024)
                for act in root.findall('.//action'):
                    ext = (act.get('ext') or '').strip().lower()
                    name = (act.get('name') or '').strip().lower()
                    urlsrc = (act.get('urlsrc') or '').strip()
                    if ext and name and urlsrc:
                        actions[(ext, name)] = urlsrc
            except (SafeXmlError, Exception) as exc:
                if strict:
                    raise OfficeEngineError('wopi-discovery-invalid-xml', status_code=503) from exc
        if strict and not actions:
            raise OfficeEngineError('wopi-discovery-empty', status_code=503)
        self._discovery_cache[endpoint_url] = (now, actions)
        return actions

    def probe_health(self, config: OfficeEngineConfig) -> Dict[str, Any]:
        if not config.endpoint_url:
            return {'ok': False, 'provider': self.provider, 'error': 'office-engine-endpoint-missing'}
        try:
            status, raw = _pinned_http_get(
                f'{config.endpoint_url.rstrip("/")}/hosting/discovery',
                timeout=3.0,
                max_bytes=256 * 1024,
                expected_origin=config.endpoint_url,
            )
            body = raw.decode('utf-8', errors='replace')
            has_wopi = (200 <= status < 300) and ('wopi-discovery' in body.lower() or '<action' in body.lower())
            return {
                'ok': bool(has_wopi),
                'provider': self.provider,
                'status_code': status,
                'discovery_valid': bool(has_wopi),
                'detail': 'ok' if has_wopi else f'discovery-invalid-http-{status}',
            }
        except OfficeEngineError as exc:
            return {'ok': False, 'provider': self.provider, 'status_code': exc.status_code, 'error': exc.code}

    def build_session_launch(
        self,
        *,
        config: OfficeEngineConfig,
        session_id: str,
        access_token: str,
        access_token_ttl_ms: int,
        filename: str,
        fmt: str,
        mode: str,
        can_edit: bool,
        can_present: bool,
        can_download: bool,
        wopi_host_base_url: str,
        principal_label: str,
        secret_resolver: Callable[[Optional[str]], Optional[str]],
        strict_fail_closed: bool = False,
        theme: str = 'dark',
        ui_mode: str = 'compact',
    ) -> Dict[str, Any]:
        assert config.endpoint_url
        frame_origin = (config.public_frame_origin or config.endpoint_url).rstrip('/')
        wopi_src = f'{wopi_host_base_url.rstrip("/")}/v1/office/wopi/files/{urlparse.quote(session_id, safe="")}'
        effective_mode = mode if (mode != 'edit' or can_edit) else 'view'
        action_name = 'edit' if effective_mode == 'edit' else 'view'
        safe_theme = theme if theme in _VALID_THEMES else 'dark'
        safe_ui_mode = ui_mode if ui_mode in _VALID_UI_MODES else 'compact'

        actions = self._fetch_discovery_actions(config.endpoint_url, strict=strict_fail_closed)
        urlsrc = (
            actions.get((fmt, action_name))
            or actions.get((fmt, 'edit'))
            or actions.get((fmt, 'view'))
            or ''
        )
        if strict_fail_closed and not urlsrc:
            raise OfficeEngineError('wopi-discovery-format-unsupported', status_code=503)

        if urlsrc:
            base_part = urlsrc.split('?', 1)[0]
            bp = urlparse.urlparse(base_part)
            fo = urlparse.urlparse(frame_origin)
            rebased = urlparse.urlunparse((fo.scheme, fo.netloc, bp.path or '/browser/dist/cool.html', '', '', ''))
        else:
            rebased = f'{frame_origin}/browser/dist/cool.html'

        qs_params: Dict[str, str] = {
            'WOPISrc': wopi_src,
            'permission': 'edit' if effective_mode == 'edit' else 'readonly',
            'closebutton': '0',
            'lang': 'zh-CN',
        }
        if effective_mode == 'present' and fmt in ('pptx', 'odp') and can_present:
            qs_params['presentation'] = '1'
        launch_url = f'{rebased}?{urlparse.urlencode(qs_params)}'

        ui_defaults = (
            f'UIMode={safe_ui_mode};'
            f'TextRuler=false;'
            f'PresentationStatusbar=false;'
            f'SpreadsheetSidebar=false;'
            f'DarkTheme={"true" if safe_theme == "dark" else "false"}'
        )

        return {
            'engine_provider': self.provider,
            'session_id': session_id,
            'mode': effective_mode,
            'launch_url': launch_url,
            'frame_origin': frame_origin,
            'wopi_src': wopi_src,
            'access_token': access_token,
            'access_token_ttl': access_token_ttl_ms,
            'readonly': effective_mode != 'edit',
            'supports_present': bool(can_present and fmt in ('pptx', 'odp')),
            'supports_edit': bool(can_edit),
            'supports_theme': True,
            'supports_compact_ui': True,
            'theme': safe_theme,
            'ui_mode': safe_ui_mode,
            'form_fields': {
                'ui_defaults': ui_defaults,
                'css_variables': _COLLABORA_THEME_CSS_VARS[safe_theme],
            },
            'config': None,
        }


class OnlyOfficeDocsEngineAdapter:
    """ONLYOFFICE Docs adapter using stdlib HS256 JWT config signing & verified callbacks."""

    provider = 'onlyoffice'

    def probe_health(self, config: OfficeEngineConfig) -> Dict[str, Any]:
        if not config.endpoint_url:
            return {'ok': False, 'provider': self.provider, 'error': 'office-engine-endpoint-missing'}
        try:
            status, raw = _pinned_http_get(
                f'{config.endpoint_url.rstrip("/")}/healthcheck',
                timeout=3.0,
                max_bytes=4096,
                expected_origin=config.endpoint_url,
            )
            body = raw.decode('utf-8', errors='replace').strip().lower()
            healthy = (200 <= status < 300) and body in ('true', 'ok', '1')
            return {
                'ok': healthy,
                'provider': self.provider,
                'status_code': status,
                'detail': 'ok' if healthy else f'unhealthy-http-{status}',
            }
        except OfficeEngineError as exc:
            return {'ok': False, 'provider': self.provider, 'status_code': exc.status_code, 'error': exc.code}

    def build_session_launch(
        self,
        *,
        config: OfficeEngineConfig,
        session_id: str,
        access_token: str,
        access_token_ttl_ms: int,
        filename: str,
        fmt: str,
        mode: str,
        can_edit: bool,
        can_present: bool,
        can_download: bool,
        wopi_host_base_url: str,
        principal_label: str,
        secret_resolver: Callable[[Optional[str]], Optional[str]],
        strict_fail_closed: bool = False,
    ) -> Dict[str, Any]:
        assert config.endpoint_url
        jwt_secret = secret_resolver(config.logical_secret_id)
        if not jwt_secret:
            raise OfficeEngineError('onlyoffice-logical-secret-missing', status_code=503)

        if strict_fail_closed:
            probe = self.probe_health(config)
            if not probe.get('ok'):
                raise OfficeEngineError('onlyoffice-engine-unavailable-fail-closed', status_code=503)

        frame_origin = (config.public_frame_origin or config.endpoint_url).rstrip('/')
        effective_mode = mode if (mode != 'edit' or can_edit) else 'view'
        doc_type = (
            'slide'
            if fmt in ('pptx', 'odp')
            else 'cell'
            if fmt in ('xlsx', 'ods')
            else 'word'
        )
        file_url = (
            f'{wopi_host_base_url.rstrip("/")}/v1/office/onlyoffice/files/'
            f'{urlparse.quote(session_id, safe="")}?access_token={urlparse.quote(access_token, safe="")}'
        )
        callback_url = (
            f'{wopi_host_base_url.rstrip("/")}/v1/office/onlyoffice/callback/'
            f'{urlparse.quote(session_id, safe="")}'
        )
        doc_config: Dict[str, Any] = {
            'documentType': doc_type,
            'type': 'embedded' if effective_mode == 'present' else 'desktop',
            'document': {
                'fileType': fmt,
                'key': session_id,
                'title': filename,
                'url': file_url,
                'permissions': {
                    'edit': bool(effective_mode == 'edit' and can_edit),
                    'download': bool(can_download),
                    'print': bool(can_download),
                    'review': bool(effective_mode == 'edit' and can_edit),
                    'comment': bool(effective_mode == 'edit' and can_edit),
                },
            },
            'editorConfig': {
                'mode': 'edit' if (effective_mode == 'edit' and can_edit) else 'view',
                'callbackUrl': callback_url if (effective_mode == 'edit' and can_edit) else '',
                'user': {
                    'id': hashlib.sha256(f'{session_id}:{principal_label}'.encode('utf-8')).hexdigest()[:16],
                    'name': principal_label[:64],
                },
                'customization': {
                    'autosave': True,
                    'forcesave': True,
                },
            },
        }
        doc_config['token'] = sign_hs256_jwt(doc_config, jwt_secret)
        return {
            'engine_provider': self.provider,
            'session_id': session_id,
            'mode': effective_mode,
            'launch_url': f'{frame_origin}/web-apps/apps/api/documents/api.js',
            'frame_origin': frame_origin,
            'readonly': effective_mode != 'edit',
            'supports_present': bool(can_present and fmt in ('pptx', 'odp')),
            'supports_edit': bool(can_edit),
            'config': doc_config,
        }


class WpsWebOfficeEngineAdapter:
    """Commercial WPS WebOffice launch-contract adapter (read-only prototype; zero hardcoded keys)."""

    provider = 'wps_weboffice'

    def probe_health(self, config: OfficeEngineConfig) -> Dict[str, Any]:
        if not config.endpoint_url:
            return {'ok': False, 'provider': self.provider, 'error': 'office-engine-endpoint-missing'}
        try:
            status, _ = _pinned_http_get(
                f'{config.endpoint_url.rstrip("/")}/healthz',
                timeout=3.0,
                max_bytes=4096,
                expected_origin=config.endpoint_url,
            )
            ok = 200 <= status < 300
            return {
                'ok': ok,
                'provider': self.provider,
                'status_code': status,
                'maturity': 'prototype_launch_only',
                'detail': 'ok' if ok else f'unhealthy-http-{status}',
            }
        except OfficeEngineError as exc:
            return {'ok': False, 'provider': self.provider, 'status_code': exc.status_code, 'error': exc.code}

    def build_session_launch(
        self,
        *,
        config: OfficeEngineConfig,
        session_id: str,
        access_token: str,
        access_token_ttl_ms: int,
        filename: str,
        fmt: str,
        mode: str,
        can_edit: bool,
        can_present: bool,
        can_download: bool,
        wopi_host_base_url: str,
        principal_label: str,
        secret_resolver: Callable[[Optional[str]], Optional[str]],
        strict_fail_closed: bool = False,
    ) -> Dict[str, Any]:
        assert config.endpoint_url
        secret_material = secret_resolver(config.logical_secret_id)
        if not secret_material:
            raise OfficeEngineError('wps-logical-secret-missing', status_code=503)

        if strict_fail_closed:
            probe = self.probe_health(config)
            if not probe.get('ok'):
                raise OfficeEngineError('wps-engine-unavailable-fail-closed', status_code=503)

        app_id = config.logical_secret_id or 'wps_app'
        app_secret = secret_material
        if secret_material.strip().startswith('{'):
            try:
                parsed = json.loads(secret_material)
                if isinstance(parsed, dict):
                    app_id = str(parsed.get('app_id') or app_id)
                    app_secret = str(parsed.get('app_secret') or app_secret)
            except Exception:
                pass

        frame_origin = (config.public_frame_origin or config.endpoint_url).rstrip('/')
        # P1-09: WPS adapter is an explicit read-only launch-contract prototype until full WPS file callbacks land.
        effective_mode = 'present' if (mode == 'present' and can_present and fmt in ('pptx', 'odp')) else 'view'
        wps_type = 'p' if fmt in ('pptx', 'odp') else 's' if fmt in ('xlsx', 'ods') else 'w'
        ts = str(int(time.time()))
        sig_payload = f'app_id={app_id}&file_id={session_id}&mode={effective_mode}&ts={ts}'
        sig = hmac.new(app_secret.encode('utf-8'), sig_payload.encode('utf-8'), hashlib.sha256).hexdigest()
        qs = urlparse.urlencode({
            '_w_appid': app_id,
            '_w_fileid': session_id,
            '_w_mode': effective_mode,
            '_w_tokentype': '1',
            '_w_ts': ts,
            '_w_signature': sig,
            'simple': '1' if effective_mode == 'present' else '0',
        })
        return {
            'engine_provider': self.provider,
            'session_id': session_id,
            'mode': effective_mode,
            'launch_url': f'{frame_origin}/office/{wps_type}/{urlparse.quote(session_id, safe="")}?{qs}',
            'frame_origin': frame_origin,
            'readonly': True,
            'supports_present': bool(can_present and fmt in ('pptx', 'odp')),
            'supports_edit': False,
            'maturity': 'prototype_launch_only',
            'config': None,
        }


_ADAPTER_REGISTRY: Mapping[str, OfficeEngineAdapter] = {
    'collabora_wopi': CollaboraWopiEngineAdapter(),
    'onlyoffice': OnlyOfficeDocsEngineAdapter(),
    'wps_weboffice': WpsWebOfficeEngineAdapter(),
}


def resolve_office_engine_adapter(provider: str) -> Optional[OfficeEngineAdapter]:
    return _ADAPTER_REGISTRY.get(provider)


# ── Durable Multi-Replica Office Session & Standard WOPI Host Coordinator ────

def _hash_office_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


class OfficeEngineSessionManager:
    """Manages scoped short-lived Office sessions, WOPI locks, and verified writeback."""

    def __init__(
        self,
        preview_service: Any,
        *,
        secret_registry: Optional[LogicalSecretRegistry] = None,
    ) -> None:
        self._preview = preview_service
        self._lock = preview_service._lock
        self._db = preview_service._db
        self._secret_registry = secret_registry
        self._write_locks_guard = threading.Lock()
        self._source_write_locks: Dict[Tuple[str, str], threading.Lock] = {}
        if preview_service._pg_conn is None:
            self._init_sqlite_schema()

    def _source_write_lock(self, tenant_id: str, source_key: str) -> threading.Lock:
        k = (tenant_id, source_key)
        with self._write_locks_guard:
            lk = self._source_write_locks.get(k)
            if lk is None:
                lk = threading.Lock()
                self._source_write_locks[k] = lk
            return lk

    @staticmethod
    def _trusted_engine_channel_secret() -> str:
        return os.environ.get('VERONICA_OFFICE_ENGINE_TRUSTED_SECRET', '').strip()

    def _init_sqlite_schema(self) -> None:
        with self._lock:
            with self._db:
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_office_sessions (
                        session_id TEXT PRIMARY KEY,
                        token_sha256 TEXT UNIQUE NOT NULL,
                        tenant_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        app_id TEXT,
                        scope_id TEXT NOT NULL,
                        session_generation INTEGER NOT NULL,
                        descriptor_id TEXT NOT NULL,
                        source_key TEXT NOT NULL,
                        source_kind TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        fmt TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        can_edit INTEGER NOT NULL DEFAULT 0,
                        can_present INTEGER NOT NULL DEFAULT 0,
                        can_download INTEGER NOT NULL DEFAULT 0,
                        revoked INTEGER NOT NULL DEFAULT 0,
                        created_at REAL NOT NULL,
                        expires_at REAL NOT NULL
                    )
                    """
                )
                cols = {r['name'] for r in self._db.execute('PRAGMA table_info(preview_office_sessions)').fetchall()}
                if 'app_id' not in cols:
                    self._db.execute('ALTER TABLE preview_office_sessions ADD COLUMN app_id TEXT')
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_wopi_locks (
                        tenant_id TEXT NOT NULL,
                        source_key TEXT NOT NULL,
                        lock_id TEXT NOT NULL,
                        lock_generation INTEGER NOT NULL DEFAULT 1,
                        owner_session_id TEXT NOT NULL,
                        expires_at REAL NOT NULL,
                        updated_at REAL NOT NULL,
                        PRIMARY KEY (tenant_id, source_key)
                    )
                    """
                )
                lcols = {r['name'] for r in self._db.execute('PRAGMA table_info(preview_wopi_locks)').fetchall()}
                if 'lock_generation' not in lcols:
                    self._db.execute('ALTER TABLE preview_wopi_locks ADD COLUMN lock_generation INTEGER NOT NULL DEFAULT 1')
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_office_sess_scope ON preview_office_sessions (tenant_id, scope_id)'
                )

    def _resolve_logical_secret(
        self,
        *,
        tenant_id: str,
        provider: str,
        logical_secret_id: Optional[str],
        endpoint_url: Optional[str] = None,
    ) -> Optional[str]:
        if not logical_secret_id or self._secret_registry is None:
            return None
        for auth_mode in ('hmac', 'bearer', 'api_key_header'):
            try:
                val = self._secret_registry.resolve_secret(
                    logical_secret_id,
                    tenant_id=tenant_id,
                    service_identity=provider,
                    purpose='office_engine_access',
                    auth_mode=auth_mode,
                    target_endpoint=endpoint_url,
                )
                if val:
                    return str(val)
            except Exception:
                continue
        return None

    def probe_configured_engine(
        self,
        *,
        tenant_id: str,
        app_id: Optional[str] = None,
        override_config: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        policy, _, _, _, _ = self._preview.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        if override_config is not None:
            cfg = OfficeEngineConfig.from_payload(override_config)
            # P0-04: Reject arbitrary ad-hoc probe endpoints unless platform-approved or matching saved policy
            if cfg.endpoint_url:
                saved_ep = policy.office_engine.endpoint_url
                platform_allow = _platform_allowed_office_origins()
                norm_req = _normalize_origin(cfg.endpoint_url)
                matches_saved = bool(saved_ep and _normalize_origin(saved_ep) == norm_req)
                matches_platform = bool(platform_allow is not None and norm_req in platform_allow)
                if not matches_saved and not matches_platform:
                    raise OfficeEngineError('office-probe-endpoint-not-approved', status_code=403)
        else:
            cfg = policy.office_engine
        if cfg.provider in ('minimal_local', 'raster_worker'):
            worker_caps = getattr(self._preview.worker, 'capability_mode', 'minimal_local')
            return {
                'ok': True,
                'provider': cfg.provider,
                'worker_capability_mode': worker_caps,
                'detail': 'local-or-worker-mode',
            }
        adapter = resolve_office_engine_adapter(cfg.provider)
        if adapter is None:
            return {'ok': False, 'provider': cfg.provider, 'error': 'unknown-office-engine-provider'}
        return adapter.probe_health(cfg)

    def source_write_lock(self, tenant_id: str, source_key: str) -> threading.Lock:
        """Return the shared per-source write mutex coordinating WOPI LOCK/PutFile and Native OOXML Patch."""
        return self._source_write_lock(tenant_id, source_key)

    def has_active_write_lock(self, tenant_id: str, source_key: str) -> bool:
        """Return True if an external WOPI editor currently holds an unexpired write lock on `source_key`."""
        now = time.time()
        with self._lock:
            row = self._db.execute(
                'SELECT expires_at FROM preview_wopi_locks WHERE tenant_id = ? AND source_key = ?',
                (tenant_id, source_key),
            ).fetchone()
            return bool(row is not None and float(row['expires_at']) > now)

    def create_office_session(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        mode: str = 'view',
        wopi_host_base_url: Optional[str] = None,
        theme: str = 'dark',
        ui_mode: str = 'compact',
    ) -> Dict[str, Any]:
        """Issue a short-lived, single-file, mode-bound & provider-bound Boundary-4 Office session."""
        if mode not in OFFICE_SESSION_MODES:
            raise PreviewContractError('office-invalid-session-mode', mode)

        row, doc, source = self._preview._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action='read',
        )
        fmt = str(doc['representation']['format'])
        if fmt not in OFFICE_FORMATS:
            raise PreviewContractError('office-session-unsupported-format', fmt)

        app_id = row['app_id']
        policy, _, _, _, _ = self._preview.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        cfg = policy.office_engine
        fmt_rule = policy.rule_for(fmt)
        if not fmt_rule.allow_preview or not doc['allowed_actions'].get('render', False):
            raise OfficeEngineError('office-format-preview-disabled', status_code=403)

        adapter = resolve_office_engine_adapter(cfg.provider)
        if adapter is None or not cfg.endpoint_url:
            if cfg.fallback_policy == 'fail_closed':
                raise OfficeEngineError('office-engine-unavailable-fail-closed', status_code=503)
            return {
                'engine_provider': cfg.provider,
                'degraded': True,
                'fallback_policy': cfg.fallback_policy,
                'degraded_reason': 'office-engine-not-configured',
            }

        # P0-04: Trusted WOPI/callback host MUST come from policy or server env (never untrusted Host header)
        trusted_host = (
            (cfg.wopi_host_base_url or '').strip()
            or (wopi_host_base_url or '').strip()
            or os.environ.get('VERONICA_WOPI_HOST_BASE_URL', '').strip()
        ).rstrip('/')
        if not trusted_host:
            raise OfficeEngineError('office-wopi-host-base-url-unconfigured', status_code=503)

        # P0-02: Prevent browser from obtaining a raw-file-fetching Office token when download is forbidden,
        # unless a trusted engine-channel authentication secret is enforced on `/v1/office/...`.
        can_download = bool(doc['allowed_actions'].get('download', False))
        if not can_download and not self._trusted_engine_channel_secret():
            raise OfficeEngineError(
                'office-session-requires-download-or-trusted-engine-channel',
                status_code=403,
            )

        # P0-01 & P1-04 & P1-09: Distinguish file edit capability from this session's granted edit mode!
        is_immutable_source = source.kind in ('delivery_revision', 'snippet', 'share_snapshot')
        edit_cap = doc.get('edit_capability') or {}
        file_supports_edit = bool(
            cfg.provider in ('collabora_wopi', 'onlyoffice')
            and cfg.allow_office_edit
            and fmt in WRITABLE_OFFICE_FORMATS
            and fmt_rule.allow_edit
            and not is_immutable_source
            and not doc['representation'].get('truncated')
            and bool(doc['allowed_actions'].get('edit_in_place'))
            and edit_cap.get('edit_mode') == 'office_session'
        )
        if mode == 'edit' and not file_supports_edit:
            raise OfficeEngineError(
                'office-edit-forbidden-immutable-or-policy',
                status_code=403,
                detail='delivery_revision is immutable; use save-as / PutRelativeFile' if is_immutable_source else '',
            )
        # Session-level write privilege MUST be True ONLY when mode == 'edit' AND file_supports_edit!
        session_can_edit = bool(mode == 'edit' and file_supports_edit)
        can_present = bool(cfg.allow_office_present and fmt in ('pptx', 'odp') and doc['allowed_actions'].get('present'))
        # P1-I: Enforce present permission at session creation entry!
        if mode == 'present' and not can_present:
            raise OfficeEngineError('office-present-forbidden-by-policy', status_code=403)

        now = time.time()
        expires_at = now + float(cfg.session_ttl_seconds)
        sess_id = 'osess_' + uuid4().hex
        raw_token = _OFFICE_TOKEN_PREFIX + secrets.token_urlsafe(32)
        token_sha = _hash_office_token(raw_token)
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        src_key = str(row['source_key'])
        filename = str(doc['filename'])

        launch_kwargs: Dict[str, Any] = {
            'config': cfg,
            'session_id': sess_id,
            'access_token': raw_token,
            'access_token_ttl_ms': int(expires_at * 1000),
            'filename': filename,
            'fmt': fmt,
            'mode': mode,
            'can_edit': session_can_edit,
            'can_present': can_present,
            'can_download': can_download,
            'wopi_host_base_url': trusted_host,
            'principal_label': principal_id,
            'secret_resolver': lambda sid: self._resolve_logical_secret(
                tenant_id=tenant_id,
                provider=cfg.provider,
                logical_secret_id=sid,
                endpoint_url=cfg.endpoint_url,
            ),
            'strict_fail_closed': (cfg.fallback_policy == 'fail_closed'),
        }
        if cfg.provider == 'collabora_wopi':
            launch_kwargs['theme'] = theme if theme in _VALID_THEMES else 'dark'
            launch_kwargs['ui_mode'] = ui_mode if ui_mode in _VALID_UI_MODES else 'compact'
        launch = adapter.build_session_launch(**launch_kwargs)

        with self._lock:
            with self._db:
                self._db.execute(
                    """
                    INSERT INTO preview_office_sessions (
                        session_id, token_sha256, tenant_id, principal_id, app_id, scope_id,
                        session_generation, descriptor_id, source_key, source_kind,
                        filename, fmt, provider, mode, can_edit, can_present, can_download,
                        revoked, created_at, expires_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (
                        sess_id,
                        token_sha,
                        tenant_id,
                        principal_id,
                        app_id,
                        scope_id,
                        gen,
                        descriptor_id,
                        src_key,
                        source.kind,
                        filename,
                        fmt,
                        cfg.provider,
                        launch['mode'],
                        int(session_can_edit),
                        int(can_present),
                        int(can_download),
                        now,
                        expires_at,
                    ),
                )

        # Post-commit BP03R2 erasure fence
        if self._preview.keys.is_erased(tenant_id, scope_id, gen):
            self.revoke_for_scope(tenant_id, scope_id)
            raise OfficeEngineError('office-session-scope-erased', status_code=403)

        self._preview.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action='preview.office.session.created',
            source_kind=source.kind,
            source_ref=src_key,
            auth_decision='allowed',
            outcome='ok',
            detail={'provider': cfg.provider, 'mode': launch['mode'], 'can_edit': session_can_edit},
        )
        launch['expires_at'] = expires_at
        return launch

    def revoke_for_scope(self, tenant_id: str, scope_id: str) -> None:
        """Immediately revoke all Office session tokens and monotonically advance WOPI lock generations."""
        now = time.time()
        with self._lock:
            with self._db:
                rows = self._db.execute(
                    'SELECT session_id FROM preview_office_sessions WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                ).fetchall()
                self._db.execute(
                    'UPDATE preview_office_sessions SET revoked = 1 WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, scope_id),
                )
                for r in rows:
                    # P0-A: Never delete lock rows (which would reset lock_generation to 1); clear & bump generation!
                    self._db.execute(
                        """
                        UPDATE preview_wopi_locks
                        SET lock_id = '', owner_session_id = '', expires_at = 0,
                            lock_generation = lock_generation + 1, updated_at = ?
                        WHERE tenant_id = ? AND owner_session_id = ?
                        """,
                        (now, tenant_id, str(r['session_id'])),
                    )

    def revoke_for_tenant(self, tenant_id: str) -> None:
        """Immediately revoke all Office sessions and monotonically advance all tenant WOPI lock generations."""
        now = time.time()
        with self._lock:
            with self._db:
                self._db.execute(
                    'UPDATE preview_office_sessions SET revoked = 1 WHERE tenant_id = ?',
                    (tenant_id,),
                )
                self._db.execute(
                    """
                    UPDATE preview_wopi_locks
                    SET lock_id = '', owner_session_id = '', expires_at = 0,
                        lock_generation = lock_generation + 1, updated_at = ?
                    WHERE tenant_id = ?
                    """,
                    (now, tenant_id),
                )

    def _authenticate_session(
        self,
        *,
        session_id: str,
        access_token: Optional[str],
        expected_provider: Optional[str] = None,
        require_edit: bool = False,
    ) -> Tuple[Any, Any, Dict[str, Any], Any]:
        if not access_token or not access_token.startswith(_OFFICE_TOKEN_PREFIX):
            raise OfficeEngineError('wopi-access-token-missing-or-invalid', status_code=401)
        token_sha = _hash_office_token(access_token.strip())
        now = time.time()
        with self._lock:
            srow = self._db.execute(
                'SELECT * FROM preview_office_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
        if srow is None or int(srow['revoked']) != 0 or now >= float(srow['expires_at']):
            raise OfficeEngineError('wopi-session-invalid-or-expired', status_code=401)
        if not hmac.compare_digest(str(srow['token_sha256']), token_sha):
            raise OfficeEngineError('wopi-access-token-mismatch', status_code=401)
        if expected_provider is not None and str(srow['provider']) != expected_provider:
            raise OfficeEngineError('office-protocol-provider-mismatch', status_code=403)

        tenant_id = str(srow['tenant_id'])
        principal_id = str(srow['principal_id'])
        scope_id = str(srow['scope_id'])
        gen = int(srow['session_generation'])
        if self._preview.keys.is_erased(tenant_id, scope_id, gen):
            self.revoke_for_scope(tenant_id, scope_id)
            raise OfficeEngineError('wopi-session-scope-erased', status_code=401)

        if require_edit and (int(srow['can_edit']) != 1 or str(srow['mode']) != 'edit'):
            raise OfficeEngineError('wopi-session-readonly', status_code=403)

        try:
            drow, doc, source = self._preview._load_authorized_descriptor(
                tenant_id=tenant_id,
                principal_id=principal_id,
                descriptor_id=str(srow['descriptor_id']),
                action='edit_in_place' if require_edit else 'read',
            )
        except Exception as exc:
            raise OfficeEngineError('wopi-descriptor-unauthorized', status_code=401) from exc
        return srow, drow, doc, source

    def _assert_session_not_erased_or_revoked(self, session_id: str, tenant_id: str, scope_id: str, gen: int) -> None:
        if self._preview.keys.is_erased(tenant_id, scope_id, gen):
            self.revoke_for_scope(tenant_id, scope_id)
            raise OfficeEngineError('office-session-scope-erased', status_code=401)
        with self._lock:
            srow = self._db.execute(
                'SELECT revoked, expires_at FROM preview_office_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
        if srow is None or int(srow['revoked']) != 0 or time.time() >= float(srow['expires_at']):
            raise OfficeEngineError('office-session-revoked-or-expired', status_code=401)

    # ── Standard WOPI Host Endpoints ─────────────────────────────────────────

    def wopi_check_file_info(self, *, session_id: str, access_token: Optional[str]) -> Dict[str, Any]:
        srow, _, doc, _ = self._authenticate_session(
            session_id=session_id,
            access_token=access_token,
            expected_provider='collabora_wopi',
        )
        tenant_id = str(srow['tenant_id'])
        principal_id = str(srow['principal_id'])
        can_write = (
            int(srow['can_edit']) == 1
            and str(srow['mode']) == 'edit'
            and str(srow['source_kind']) != 'delivery_revision'
        )
        can_dl = int(srow['can_download']) == 1 and bool(doc['allowed_actions'].get('download', False))
        can_rel = bool(
            doc['allowed_actions'].get('save_as_new_revision') or doc['allowed_actions'].get('save_as_copy')
        )
        opaque_user = hashlib.sha256(f'{tenant_id}|{principal_id}|{session_id}'.encode('utf-8')).hexdigest()[:24]
        return {
            'BaseFileName': str(doc['filename']),
            'Size': int(doc['representation']['byte_length']),
            'OwnerId': opaque_user,
            'UserId': opaque_user,
            'UserFriendlyName': principal_id[:64],
            'Version': str(doc['representation']['version_token']),
            'SupportsLocks': True,
            'SupportsGetLock': True,
            'SupportsUpdate': bool(can_write),
            'SupportsExtendedLockLength': True,
            'SupportsRename': False,
            'SupportsDeleteFile': False,
            'UserCanWrite': bool(can_write),
            'ReadOnly': not bool(can_write),
            'UserCanNotWriteRelative': not can_rel,
            'DisableExport': not can_dl,
            'DisablePrint': not can_dl,
            'HidePrintOption': not can_dl,
            'UserCanPresent': int(srow['can_present']) == 1,
        }

    def wopi_get_file(
        self,
        *,
        session_id: str,
        access_token: Optional[str],
        expected_provider: str = 'collabora_wopi',
        engine_channel_secret: Optional[str] = None,
    ) -> Tuple[bytes, str, str]:
        srow, drow, doc, _ = self._authenticate_session(
            session_id=session_id,
            access_token=access_token,
            expected_provider=expected_provider,
        )
        # P0-B: Re-evaluate real-time `download` (or `render` on trusted engine channel) authorization right at fetch!
        can_dl = int(srow['can_download']) == 1 and bool(doc['allowed_actions'].get('download', False))
        if can_dl:
            try:
                drow, doc, _ = self._preview._load_authorized_descriptor(
                    tenant_id=str(srow['tenant_id']),
                    principal_id=str(srow['principal_id']),
                    descriptor_id=str(srow['descriptor_id']),
                    action='download',
                )
            except Exception as exc:
                raise OfficeEngineError('office-live-download-unauthorized', status_code=403) from exc
            if not bool(doc['allowed_actions'].get('download', False)):
                raise OfficeEngineError('office-live-download-disabled', status_code=403)
        else:
            expected_sec = self._trusted_engine_channel_secret()
            if not expected_sec or not engine_channel_secret or not hmac.compare_digest(engine_channel_secret.strip(), expected_sec):
                raise OfficeEngineError('office-raw-file-fetch-forbidden-download-disabled', status_code=403)
            try:
                drow, doc, _ = self._preview._load_authorized_descriptor(
                    tenant_id=str(srow['tenant_id']),
                    principal_id=str(srow['principal_id']),
                    descriptor_id=str(srow['descriptor_id']),
                    action='render',
                )
            except Exception as exc:
                raise OfficeEngineError('office-live-render-unauthorized', status_code=403) from exc
            if not bool(doc['allowed_actions'].get('render', False)):
                raise OfficeEngineError('office-live-render-disabled', status_code=403)

        total = int(doc['representation']['byte_length'])
        raw = (
            b''.join(
                self._preview.derived.read_verified_range(
                    tenant_id=str(srow['tenant_id']),
                    scope_id=str(drow['scope_id']),
                    generation=int(drow['session_generation']),
                    object_id=str(drow['chunk_object_id']),
                    start=0,
                    end=max(0, total - 1),
                )
            )
            if total > 0
            else b''
        )
        return raw, str(doc['representation']['version_token']), str(doc['representation']['mime_type'])

    def wopi_handle_lock_operation(
        self,
        *,
        session_id: str,
        access_token: Optional[str],
        override: str,
        lock_id: Optional[str],
        old_lock_id: Optional[str] = None,
    ) -> Tuple[int, Dict[str, str]]:
        """Execute MS-WOPI LOCK, GET_LOCK, REFRESH_LOCK, UNLOCK, and UNLOCK_AND_RELOCK atomically."""
        op = (override or '').strip().upper()
        srow, _, doc, _ = self._authenticate_session(
            session_id=session_id,
            access_token=access_token,
            expected_provider='collabora_wopi',
            require_edit=(op != 'GET_LOCK'),
        )
        tenant_id = str(srow['tenant_id'])
        scope_id = str(srow['scope_id'])
        gen = int(srow['session_generation'])
        src_key = str(srow['source_key'])
        item_ver = str(doc['representation']['version_token'])
        now = time.time()

        if op == 'GET_LOCK':
            with self._lock:
                lrow = self._db.execute(
                    'SELECT lock_id, expires_at FROM preview_wopi_locks WHERE tenant_id = ? AND source_key = ?',
                    (tenant_id, src_key),
                ).fetchone()
            cur_lock = str(lrow['lock_id']) if (lrow is not None and float(lrow['expires_at']) > now) else ''
            return 200, {'X-WOPI-Lock': cur_lock, 'X-WOPI-ItemVersion': item_ver}

        clean_lock = (lock_id or '').strip()
        if not clean_lock or len(clean_lock) > 1024:
            raise OfficeEngineError('wopi-lock-header-invalid', status_code=400)

        # P0-06: Verify erasure fence BEFORE starting BEGIN IMMEDIATE (preserves lock order)
        if self._preview.keys.is_erased(tenant_id, scope_id, gen):
            self.revoke_for_scope(tenant_id, scope_id)
            raise OfficeEngineError('wopi-session-scope-erased', status_code=401)

        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                # Re-verify session not revoked inside the write transaction!
                chk_s = self._db.execute(
                    'SELECT revoked, expires_at, can_edit, mode FROM preview_office_sessions WHERE session_id = ?',
                    (session_id,),
                ).fetchone()
                if (
                    chk_s is None
                    or int(chk_s['revoked']) != 0
                    or now >= float(chk_s['expires_at'])
                    or int(chk_s['can_edit']) != 1
                    or str(chk_s['mode']) != 'edit'
                ):
                    self._db.rollback()
                    raise OfficeEngineError('wopi-session-revoked-or-readonly', status_code=401)

                lrow = self._db.execute(
                    'SELECT lock_id, lock_generation, owner_session_id, expires_at FROM preview_wopi_locks WHERE tenant_id = ? AND source_key = ?',
                    (tenant_id, src_key),
                ).fetchone()
                active_lock = str(lrow['lock_id']) if (lrow is not None and str(lrow['lock_id']) and float(lrow['expires_at']) > now) else ''
                active_owner = str(lrow['owner_session_id']) if (lrow is not None and active_lock) else ''
                next_lgen = (int(lrow['lock_generation']) + 1) if lrow is not None else 1

                if op == 'LOCK' and old_lock_id:
                    clean_old = old_lock_id.strip()
                    if active_lock != clean_old or active_owner != session_id:
                        self._db.rollback()
                        return 409, {'X-WOPI-Lock': active_lock, 'X-WOPI-LockFailureReason': 'lock-mismatch'}
                    self._db.execute(
                        """
                        INSERT INTO preview_wopi_locks
                            (tenant_id, source_key, lock_id, lock_generation, owner_session_id, expires_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(tenant_id, source_key) DO UPDATE SET
                            lock_id = excluded.lock_id,
                            lock_generation = excluded.lock_generation,
                            owner_session_id = excluded.owner_session_id,
                            expires_at = excluded.expires_at,
                            updated_at = excluded.updated_at
                        """,
                        (tenant_id, src_key, clean_lock, next_lgen, session_id, now + WOPI_LOCK_TTL_SECONDS, now),
                    )
                    self._db.commit()
                    return 200, {'X-WOPI-ItemVersion': item_ver}

                if op == 'LOCK':
                    # P0-A: Reject if locked by another session (even with identical lock_id) or different lock_id!
                    if active_lock and (active_lock != clean_lock or active_owner != session_id):
                        self._db.rollback()
                        return 409, {'X-WOPI-Lock': active_lock, 'X-WOPI-LockFailureReason': 'locked-by-another'}
                    self._db.execute(
                        """
                        INSERT INTO preview_wopi_locks
                            (tenant_id, source_key, lock_id, lock_generation, owner_session_id, expires_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(tenant_id, source_key) DO UPDATE SET
                            lock_id = excluded.lock_id,
                            lock_generation = excluded.lock_generation,
                            owner_session_id = excluded.owner_session_id,
                            expires_at = excluded.expires_at,
                            updated_at = excluded.updated_at
                        """,
                        (tenant_id, src_key, clean_lock, next_lgen, session_id, now + WOPI_LOCK_TTL_SECONDS, now),
                    )
                    self._db.commit()
                    return 200, {'X-WOPI-ItemVersion': item_ver}

                if op == 'REFRESH_LOCK':
                    if not active_lock or active_lock != clean_lock or active_owner != session_id:
                        self._db.rollback()
                        return 409, {'X-WOPI-Lock': active_lock, 'X-WOPI-LockFailureReason': 'lock-mismatch'}
                    self._db.execute(
                        'UPDATE preview_wopi_locks SET expires_at = ?, updated_at = ? WHERE tenant_id = ? AND source_key = ?',
                        (now + WOPI_LOCK_TTL_SECONDS, now, tenant_id, src_key),
                    )
                    self._db.commit()
                    return 200, {'X-WOPI-ItemVersion': item_ver}

                if op == 'UNLOCK':
                    if not active_lock or active_lock != clean_lock or active_owner != session_id:
                        self._db.rollback()
                        return 409, {'X-WOPI-Lock': active_lock, 'X-WOPI-LockFailureReason': 'lock-mismatch'}
                    # P0-A: Keep row & monotonically increment lock_generation instead of DELETE so generation never resets to 1!
                    self._db.execute(
                        """
                        UPDATE preview_wopi_locks
                        SET lock_id = '', owner_session_id = '', expires_at = 0,
                            lock_generation = lock_generation + 1, updated_at = ?
                        WHERE tenant_id = ? AND source_key = ?
                        """,
                        (now, tenant_id, src_key),
                    )
                    self._db.commit()
                    return 200, {'X-WOPI-ItemVersion': item_ver}

                self._db.rollback()
                raise OfficeEngineError('wopi-unsupported-override', status_code=501)
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

    def wopi_put_file(
        self,
        *,
        session_id: str,
        access_token: Optional[str],
        lock_id: Optional[str],
        raw_bytes: bytes,
    ) -> Tuple[int, Dict[str, str], Dict[str, Any]]:
        """Execute MS-WOPI PutFile with serialized lock/erasure fence + CAS + BP03R3 scan + idempotency."""
        srow, _, doc, source = self._authenticate_session(
            session_id=session_id,
            access_token=access_token,
            expected_provider='collabora_wopi',
            require_edit=True,
        )
        if source.kind == 'delivery_revision':
            raise OfficeEngineError('wopi-immutable-delivery-cannot-put-file', status_code=405)
        if len(raw_bytes) > MAX_OFFICE_CALLBACK_BYTES:
            raise OfficeEngineError('wopi-put-file-too-large', status_code=413)

        tenant_id = str(srow['tenant_id'])
        principal_id = str(srow['principal_id'])
        scope_id = str(srow['scope_id'])
        gen = int(srow['session_generation'])
        src_key = str(srow['source_key'])
        clean_lock = (lock_id or '').strip()

        def _check_lock_and_erasure() -> Tuple[Optional[Tuple[int, Dict[str, str], Dict[str, Any]]], Optional[int]]:
            self._assert_session_not_erased_or_revoked(session_id, tenant_id, scope_id, gen)
            now = time.time()
            with self._lock:
                lrow = self._db.execute(
                    'SELECT lock_id, lock_generation, owner_session_id, expires_at FROM preview_wopi_locks WHERE tenant_id = ? AND source_key = ?',
                    (tenant_id, src_key),
                ).fetchone()
            active_lock = str(lrow['lock_id']) if (lrow is not None and str(lrow['lock_id']) and float(lrow['expires_at']) > now) else ''
            owner_sid = str(lrow['owner_session_id']) if (lrow is not None and active_lock) else ''
            lgen = int(lrow['lock_generation']) if (lrow is not None and active_lock) else None
            if active_lock:
                # P0-A: Verify BOTH lock_id AND owner_session_id!
                if active_lock != clean_lock or owner_sid != session_id:
                    return (
                        409,
                        {'X-WOPI-Lock': active_lock, 'X-WOPI-LockFailureReason': 'lock-mismatch'},
                        {'error': 'wopi-lock-mismatch'},
                    ), None
            elif int(doc['representation']['byte_length']) > 0:
                return (
                    409,
                    {'X-WOPI-Lock': '', 'X-WOPI-LockFailureReason': 'file-not-locked'},
                    {'error': 'wopi-file-not-locked'},
                ), None
            return None, lgen

        # P0-06 & P1-01: Serialize per-file writes and re-verify monotonic lock generation + owner + erasure right before storage CAS!
        with self._source_write_lock(tenant_id, src_key):
            conflict_resp, expected_lgen = _check_lock_and_erasure()
            if conflict_resp is not None:
                return conflict_resp

            def _pre_commit_fence() -> None:
                c2, cur_lgen = _check_lock_and_erasure()
                if c2 is not None:
                    raise OfficeEngineError(
                        'wopi-lock-lost-before-commit',
                        status_code=409,
                        wopi_lock=c2[1].get('X-WOPI-Lock', ''),
                    )
                if expected_lgen is not None and cur_lgen != expected_lgen:
                    raise OfficeEngineError('wopi-lock-generation-changed', status_code=409, wopi_lock=clean_lock)

            ver_tag = hashlib.sha256(str(doc['representation']['version_token']).encode('utf-8')).hexdigest()[:12]
            bytes_tag = hashlib.sha256(raw_bytes).hexdigest()[:16]
            res = self._preview.commit_office_binary_write(
                tenant_id=tenant_id,
                principal_id=principal_id,
                descriptor_id=str(srow['descriptor_id']),
                raw_bytes=raw_bytes,
                save_mode='in_place_overwrite',
                expected_version_token=str(doc['representation']['version_token']),
                # P1-B: Bind idempotency key to source version + bytes so retries on same version replay cleanly
                # while saving identical bytes on a subsequent version never collides with 409!
                idempotency_key=f'wopi_put_{session_id}_{ver_tag}_{bytes_tag}',
                pre_commit_fence=_pre_commit_fence,
            )
            if res.get('descriptor_id'):
                with self._lock:
                    with self._db:
                        self._db.execute(
                            'UPDATE preview_office_sessions SET descriptor_id = ? WHERE session_id = ? AND revoked = 0',
                            (str(res['descriptor_id']), session_id),
                        )
            return 200, {'X-WOPI-ItemVersion': str(res['new_version_token'])}, {
                'ok': True,
                'version': res['new_version_token'],
                'preview_refresh_status': res.get('preview_refresh_status', 'refreshed'),
            }

    def wopi_put_relative_file(
        self,
        *,
        session_id: str,
        access_token: Optional[str],
        suggested_target: Optional[str],
        relative_target: Optional[str],
        raw_bytes: bytes,
        wopi_host_base_url: Optional[str] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        """Execute MS-WOPI PutRelativeFile (creates a new delivery revision or sibling copy; never mutates immutable delivery)."""
        srow, _, doc, source = self._authenticate_session(
            session_id=session_id,
            access_token=access_token,
            expected_provider='collabora_wopi',
            require_edit=False,
        )
        if len(raw_bytes) > MAX_OFFICE_CALLBACK_BYTES:
            raise OfficeEngineError('wopi-put-relative-too-large', status_code=413)
        tenant_id = str(srow['tenant_id'])
        principal_id = str(srow['principal_id'])
        scope_id = str(srow['scope_id'])
        gen = int(srow['session_generation'])
        target_name = (relative_target or suggested_target or doc['filename']).strip().lstrip('/')
        if '/' in target_name or '\\' in target_name or '..' in target_name or not target_name:
            target_name = f'copy-{doc["filename"]}'

        save_mode = 'save_as_new_revision' if source.kind == 'delivery_revision' else 'save_as_copy'
        if save_mode == 'save_as_new_revision' and not doc['allowed_actions'].get('save_as_new_revision'):
            raise OfficeEngineError('wopi-put-relative-new-revision-forbidden', status_code=403)
        if save_mode == 'save_as_copy' and not doc['allowed_actions'].get('save_as_copy'):
            raise OfficeEngineError('wopi-put-relative-copy-forbidden', status_code=403)

        def _pre_commit_fence() -> None:
            self._assert_session_not_erased_or_revoked(session_id, tenant_id, scope_id, gen)

        ver_tag = hashlib.sha256(str(doc['representation']['version_token']).encode('utf-8')).hexdigest()[:12]
        name_tag = hashlib.sha256(target_name.encode('utf-8')).hexdigest()[:8]
        bytes_tag = hashlib.sha256(raw_bytes).hexdigest()[:16]
        res = self._preview.commit_office_binary_write(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=str(srow['descriptor_id']),
            raw_bytes=raw_bytes,
            save_mode=save_mode,
            target_filename=target_name,
            # P1-B: Include target_name hash so saving identical bytes to two distinct targets never collides!
            idempotency_key=f'wopi_rel_{session_id}_{ver_tag}_{name_tag}_{bytes_tag}',
            pre_commit_fence=_pre_commit_fence,
        )
        # P1-C/H: If refresh failed, never create a session pointing back at the old source descriptor!
        new_desc_id = res.get('descriptor_id')
        if not new_desc_id:
            return 200, {
                'Name': target_name,
                'Url': '',
                'descriptor_id': None,
                'new_revision_id': res.get('new_revision_id'),
                'preview_refresh_status': res.get('preview_refresh_status', 'unavailable'),
            }
        view_sess = self.create_office_session(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=str(new_desc_id),
            mode='view',
            wopi_host_base_url=wopi_host_base_url,
        )
        wopi_src = str(view_sess.get('wopi_src') or '')
        tok_q = urlparse.urlencode({'access_token': str(view_sess.get('access_token') or '')})
        usable_url = f'{wopi_src}?{tok_q}' if wopi_src else ''

        resp_body: Dict[str, Any] = {
            'Name': target_name,
            'Url': usable_url,
            'descriptor_id': str(new_desc_id),
            'new_revision_id': res.get('new_revision_id'),
        }
        return 200, resp_body

    # ── ONLYOFFICE Verified Callback Handler ─────────────────────────────────

    def handle_onlyoffice_callback(
        self,
        *,
        session_id: str,
        auth_header: Optional[str],
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        """Verify ONLYOFFICE HS256 JWT callback strictly bound to session, app policy, expiry & key."""
        now = time.time()
        with self._lock:
            srow = self._db.execute(
                'SELECT * FROM preview_office_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
        if srow is None or int(srow['revoked']) != 0 or str(srow['provider']) != 'onlyoffice':
            raise OfficeEngineError('onlyoffice-session-not-found', status_code=404)
        # P0-03: Enforce session expiry & BP03R2 erasure before touching anything!
        if now >= float(srow['expires_at']):
            raise OfficeEngineError('onlyoffice-session-expired', status_code=401)

        tenant_id = str(srow['tenant_id'])
        principal_id = str(srow['principal_id'])
        app_id = srow['app_id']
        scope_id = str(srow['scope_id'])
        gen = int(srow['session_generation'])
        src_key = str(srow['source_key'])
        if self._preview.keys.is_erased(tenant_id, scope_id, gen):
            self.revoke_for_scope(tenant_id, scope_id)
            raise OfficeEngineError('onlyoffice-session-scope-erased', status_code=401)

        # P0-03: Resolve APP-LEVEL effective policy (not tenant-only) and verify provider!
        policy, _, _, _, _ = self._preview.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        cfg = policy.office_engine
        if cfg.provider != 'onlyoffice' or not cfg.endpoint_url:
            raise OfficeEngineError('onlyoffice-provider-disabled', status_code=403)
        jwt_secret = self._resolve_logical_secret(
            tenant_id=tenant_id,
            provider='onlyoffice',
            logical_secret_id=cfg.logical_secret_id,
            endpoint_url=cfg.endpoint_url,
        )
        if not jwt_secret:
            raise OfficeEngineError('onlyoffice-secret-unconfigured', status_code=503)

        jwt_token = ''
        if auth_header and auth_header.lower().startswith('bearer '):
            jwt_token = auth_header[7:].strip()
        elif isinstance(payload.get('token'), str):
            jwt_token = str(payload['token']).strip()
        if not jwt_token:
            raise OfficeEngineError('onlyoffice-callback-jwt-missing', status_code=401)

        verified = verify_hs256_jwt(jwt_token, jwt_secret, now=now)
        cb_body = verified.get('payload') if isinstance(verified.get('payload'), dict) else verified
        if not isinstance(cb_body, dict):
            raise OfficeEngineError('onlyoffice-callback-invalid-claims', status_code=401)

        # P0-03: Strictly bind signed JWT `key` to target `session_id` and read `status` ONLY from signed JWT!
        signed_key = str(cb_body.get('key') or '').strip()
        if signed_key != session_id:
            raise OfficeEngineError('onlyoffice-callback-key-mismatch', status_code=403)
        raw_status = cb_body.get('status')
        if isinstance(raw_status, bool) or not isinstance(raw_status, int):
            raise OfficeEngineError('onlyoffice-callback-status-missing-in-jwt', status_code=401)
        status = int(raw_status)
        if status not in (2, 6):
            return {'error': 0}

        if int(srow['can_edit']) != 1 or str(srow['mode']) != 'edit' or str(srow['source_kind']) == 'delivery_revision':
            raise OfficeEngineError('onlyoffice-callback-readonly', status_code=403)

        dl_url = str(cb_body.get('url') or '').strip()
        if not dl_url:
            raise OfficeEngineError('onlyoffice-callback-url-missing', status_code=400)

        # P0-04: DNS-pinned, redirect-free download strictly matching configured ONLYOFFICE origin!
        dl_status, raw_bytes = _pinned_http_get(
            dl_url,
            timeout=15.0,
            max_bytes=MAX_OFFICE_CALLBACK_BYTES,
            expected_origin=cfg.endpoint_url,
        )
        if not (200 <= dl_status < 300):
            raise OfficeEngineError('onlyoffice-callback-download-failed', status_code=502)

        with self._source_write_lock(tenant_id, src_key):
            self._assert_session_not_erased_or_revoked(session_id, tenant_id, scope_id, gen)
            drow, doc, _ = self._preview._load_authorized_descriptor(
                tenant_id=tenant_id,
                principal_id=principal_id,
                descriptor_id=str(srow['descriptor_id']),
                action='edit_in_place',
            )
            ver_tag = hashlib.sha256(str(doc['representation']['version_token']).encode('utf-8')).hexdigest()[:12]
            bytes_tag = hashlib.sha256(raw_bytes).hexdigest()[:16]
            res = self._preview.commit_office_binary_write(
                tenant_id=tenant_id,
                principal_id=principal_id,
                descriptor_id=str(drow['descriptor_id']),
                raw_bytes=raw_bytes,
                save_mode='in_place_overwrite',
                expected_version_token=str(doc['representation']['version_token']),
                idempotency_key=f'onlyoffice_cb_{session_id}_{ver_tag}_{bytes_tag}',
                pre_commit_fence=lambda: self._assert_session_not_erased_or_revoked(session_id, tenant_id, scope_id, gen),
            )
            if res.get('descriptor_id'):
                with self._lock:
                    with self._db:
                        self._db.execute(
                            'UPDATE preview_office_sessions SET descriptor_id = ? WHERE session_id = ? AND revoked = 0',
                            (str(res['descriptor_id']), session_id),
                        )
            return {'error': 0}
