"""Fail-closed Sandbox egress boundary & logical secret binding registry (DR-14, P0-4).

Zero third-party dependencies (pure Python 3.14+ stdlib).
Enforces:
  - Connection-time DNS resolution & IPv4/IPv6/IPv4-mapped-IPv6/NAT64 SSRF filtering.
  - Socket IP pinning with preserved TLS SNI & certificate hostname verification (anti DNS-rebinding).
  - Zero redirect following (3xx fails closed) and zero ambient proxy inheritance (`HTTP_PROXY` ignored).
  - Pre-registered deployment-level `logical_secret_id` bound to `(tenant_id, service_identity, purpose, auth_mode)`,
    forbidding tenant-supplied `env://`, `file://`, or arbitrary host paths.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import http.client
import ipaddress
import json
import re
import socket
import ssl
import threading
import time
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse


_SAFE_SECRET_ID_RE = re.compile(r'^[a-z0-9][a-z0-9._-]{2,63}\Z')
_SAFE_SCOPE_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}\Z')
_FORBIDDEN_SECRET_PREFIXES = ('env://', 'file://', 'http://', 'https://', '/', '\\', '~')
_VALID_PURPOSES = frozenset((
    'sandbox_api',
    'sandbox_cleanup',
    'sandbox_health',
    'sandbox_blob',
    'storage_object_access',
    'storage_cloud_fs',
    'preview_converter',
    'office_engine_access',
))
_VALID_AUTH_MODES = frozenset(('bearer', 'hmac', 'mtls_client_cert', 'api_key_header', 's3_sigv4', 'gcs_bearer'))

_CGNAT_NET = ipaddress.ip_network('100.64.0.0/10')
_NAT64_NET = ipaddress.ip_network('64:ff9b::/96')
_CLOUD_METADATA_IPS = frozenset((
    ipaddress.ip_address('169.254.169.254'),
    ipaddress.ip_address('100.100.100.200'),
    ipaddress.ip_address('fd00:ec2::254'),
))


class SandboxEgressError(RuntimeError):
    """Fail-closed egress policy violation."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}: {detail}' if detail else code)


@dataclass(frozen=True)
class ResolvedEgressTarget:
    url: str
    scheme: str
    host: str
    port: int
    pinned_ip: str
    path_and_query: str


def _is_blocked_ip(
    addr: ipaddress.IPv4Address | ipaddress.IPv6Address,
    *,
    allow_loopback: bool,
    allow_private: bool = False,
) -> bool:
    if isinstance(addr, ipaddress.IPv6Address):
        if addr.ipv4_mapped is not None:
            return _is_blocked_ip(addr.ipv4_mapped, allow_loopback=allow_loopback, allow_private=allow_private)
        if addr in _NAT64_NET:
            embedded_v4 = ipaddress.IPv4Address(int(addr) & 0xFFFFFFFF)
            return _is_blocked_ip(embedded_v4, allow_loopback=allow_loopback, allow_private=allow_private)
    # Cloud metadata services (IMDS) are ALWAYS blocked, even when private endpoints are approved.
    if addr in _CLOUD_METADATA_IPS:
        return True
    if addr.is_loopback:
        return not allow_loopback
    if addr.is_link_local or addr.is_multicast or addr.is_reserved or addr.is_unspecified:
        return True
    if isinstance(addr, ipaddress.IPv4Address) and addr in _CGNAT_NET:
        return not allow_private
    if addr.is_private:
        return not allow_private
    return False


@dataclass(frozen=True)
class SafeEgressPolicy:
    """Explicit deployment-controlled egress policy for remote Sandbox, Storage & LLM HTTP calls."""

    allowed_schemes: Tuple[str, ...] = ('https',)
    allowed_hosts: Tuple[str, ...] = ()
    allowed_ports: Tuple[int, ...] = (443,)
    allow_public_internet: bool = False
    allow_private_endpoints: bool = False
    allow_loopback_hosts: Tuple[str, ...] = ()
    allow_loopback_ports: Tuple[int, ...] = ()
    allow_http_for_loopback_only: bool = False
    max_response_bytes: int = 2 * 1024 * 1024
    connect_timeout_seconds: float = 5.0
    read_timeout_seconds: float = 30.0

    def _host_matches_allowlist(self, host_lower: str) -> bool:
        if not self.allowed_hosts:
            return self.allow_public_internet
        for pattern in self.allowed_hosts:
            pat = pattern.strip().lower()
            if not pat:
                continue
            if pat.startswith('*.'):
                suffix = pat[1:]  # '.example.com'
                if host_lower.endswith(suffix) and len(host_lower) > len(suffix):
                    return True
            elif host_lower == pat:
                return True
        return False

    def validate_and_resolve(
        self,
        url: str,
        *,
        resolver: Callable[..., Sequence[Tuple[Any, ...]]] = socket.getaddrinfo,
    ) -> ResolvedEgressTarget:
        if not isinstance(url, str) or not url.strip():
            raise SandboxEgressError('egress-invalid-url', 'empty URL')
        raw = url.strip()
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
            raise SandboxEgressError('egress-invalid-url', 'control characters rejected')
        parsed = urlparse.urlsplit(raw)
        scheme = parsed.scheme.lower()
        if scheme not in tuple(s.lower() for s in self.allowed_schemes):
            raise SandboxEgressError('egress-scheme-forbidden', f'scheme={scheme!r}')
        if parsed.username is not None or parsed.password is not None:
            raise SandboxEgressError('egress-userinfo-forbidden', 'URL credentials are forbidden')
        if parsed.fragment:
            raise SandboxEgressError('egress-fragment-forbidden', 'URL fragment rejected')
        host = (parsed.hostname or '').strip().lower()
        if not host:
            raise SandboxEgressError('egress-missing-host', 'hostname required')
        try:
            port = parsed.port
        except ValueError as exc:
            raise SandboxEgressError('egress-invalid-port', str(exc)) from exc
        if port is None:
            port = 443 if scheme == 'https' else 80

        allow_loopback = host in tuple(h.strip().lower() for h in self.allow_loopback_hosts)
        if scheme == 'http' and self.allow_http_for_loopback_only and not allow_loopback:
            raise SandboxEgressError('egress-scheme-forbidden', f'scheme={scheme!r} non-loopback host={host}')
        if allow_loopback:
            eff_ports = self.allow_loopback_ports if self.allow_loopback_ports else self.allowed_ports
            if port not in eff_ports:
                raise SandboxEgressError('egress-port-forbidden', f'loopback_port={port}')
        else:
            if port not in self.allowed_ports:
                raise SandboxEgressError('egress-port-forbidden', f'port={port}')
            if not self._host_matches_allowlist(host):
                raise SandboxEgressError('egress-host-not-allowlisted', f'host={host}')

        # Direct IP literal check or DNS resolution check (all returned IPs must pass!)
        resolved_ips: list[str] = []
        try:
            literal_ip = ipaddress.ip_address(host)
        except ValueError:
            literal_ip = None

        if literal_ip is not None:
            if _is_blocked_ip(
                literal_ip,
                allow_loopback=allow_loopback,
                allow_private=self.allow_private_endpoints,
            ):
                raise SandboxEgressError('egress-ip-blocked', f'ip={literal_ip}')
            resolved_ips.append(str(literal_ip))
        else:
            try:
                infos = resolver(host, port, type=socket.SOCK_STREAM)
            except OSError as exc:
                raise SandboxEgressError('egress-dns-resolution-failed', str(exc)) from exc
            if not infos:
                raise SandboxEgressError('egress-dns-empty', f'host={host}')
            for info in infos:
                sockaddr = info[4]
                if not sockaddr:
                    continue
                ip_str = str(sockaddr[0]).split('%', 1)[0]
                try:
                    addr = ipaddress.ip_address(ip_str)
                except ValueError as exc:
                    raise SandboxEgressError('egress-dns-invalid-ip', ip_str) from exc
                if _is_blocked_ip(
                    addr,
                    allow_loopback=allow_loopback,
                    allow_private=self.allow_private_endpoints,
                ):
                    raise SandboxEgressError('egress-ip-blocked', f'host={host} resolved_ip={addr}')
                if str(addr) not in resolved_ips:
                    resolved_ips.append(str(addr))
            if not resolved_ips:
                raise SandboxEgressError('egress-dns-empty', f'host={host}')

        path = parsed.path or '/'
        if parsed.query:
            path = f'{path}?{parsed.query}'
        return ResolvedEgressTarget(
            url=raw,
            scheme=scheme,
            host=host,
            port=port,
            pinned_ip=resolved_ips[0],
            path_and_query=path,
        )


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection that dials an exact pinned IP with separate connect & read timeouts and preserved SNI."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        pinned_ip: str,
        connect_timeout: float,
        read_timeout: float,
        context: ssl.SSLContext,
    ) -> None:
        super().__init__(host, port=port, timeout=read_timeout, context=context)
        self._pinned_ip = pinned_ip
        self._sni_host = host
        self._connect_timeout = float(connect_timeout)
        self._read_timeout = float(read_timeout)
        self._raw_sock: Optional[socket.socket] = None
        self._aborted: bool = False

    def connect(self) -> None:
        if self._aborted:
            raise TimeoutError('egress-connection-aborted')
        raw_sock = socket.create_connection((self._pinned_ip, self.port), self._connect_timeout)
        self._raw_sock = raw_sock
        self.sock = raw_sock
        try:
            wrapped = self._context.wrap_socket(
                raw_sock,
                server_hostname=self._sni_host,
                do_handshake_on_connect=False,
            )
            self._raw_sock = wrapped
            self.sock = wrapped
            if self._aborted:
                raise TimeoutError('egress-connection-aborted')
            wrapped.settimeout(self._connect_timeout)
            wrapped.do_handshake()
            wrapped.settimeout(self._read_timeout)
        except Exception:
            for s in (self.sock, raw_sock):
                if s is not None:
                    try:
                        s.close()
                    except Exception:
                        pass
            self._raw_sock = None
            self.sock = None
            raise


class _PinnedHTTPConnection(http.client.HTTPConnection):
    """HTTP connection that dials an exact pinned IP with separate connect & read timeouts."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        pinned_ip: str,
        connect_timeout: float,
        read_timeout: float,
    ) -> None:
        super().__init__(host, port=port, timeout=read_timeout)
        self._pinned_ip = pinned_ip
        self._connect_timeout = float(connect_timeout)
        self._read_timeout = float(read_timeout)
        self._raw_sock: Optional[socket.socket] = None
        self._aborted: bool = False

    def connect(self) -> None:
        if self._aborted:
            raise TimeoutError('egress-connection-aborted')
        raw_sock = socket.create_connection((self._pinned_ip, self.port), self._connect_timeout)
        self._raw_sock = raw_sock
        self.sock = raw_sock
        if self._aborted:
            raw_sock.close()
            self._raw_sock = None
            self.sock = None
            raise TimeoutError('egress-connection-aborted')
        self.sock.settimeout(self._read_timeout)


class PinnedEgressHttpClient:
    """Zero-proxy, zero-redirect, IP-pinned HTTP(S) client enforcing `SafeEgressPolicy`."""

    def __init__(
        self,
        policy: SafeEgressPolicy,
        *,
        resolver: Callable[..., Sequence[Tuple[Any, ...]]] = socket.getaddrinfo,
        ssl_context: Optional[ssl.SSLContext] = None,
    ) -> None:
        self._policy = policy
        self._resolver = resolver
        self._ssl_context = ssl_context or ssl.create_default_context()

    def open_pinned_stream(
        self,
        method: str,
        url: str,
        *,
        body: Optional[bytes] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        max_bytes: Optional[int] = None,
        chunk_size: int = 256 * 1024,
        incremental: bool = False,
    ) -> Tuple[int, Dict[str, str], Iterator[bytes], Callable[[], None]]:
        """Open a pinned HTTP(S) response stream returning `(status, headers, chunk_iter, close_fn)`.

        When `incremental=True` (e.g. SSE token streams), reads incrementally via `read1()` so
        small events/tokens are yielded immediately without waiting to fill `chunk_size`.
        """
        target = self._policy.validate_and_resolve(url, resolver=self._resolver)
        read_timeout = float(timeout) if timeout is not None else self._policy.read_timeout_seconds
        connect_timeout = min(float(self._policy.connect_timeout_seconds), read_timeout)
        authority_host = f'[{target.host}]' if ':' in target.host and not target.host.startswith('[') else target.host
        host_header = (
            authority_host
            if (target.scheme == 'https' and target.port == 443) or (target.scheme == 'http' and target.port == 80)
            else f'{authority_host}:{target.port}'
        )
        req_headers: Dict[str, str] = {
            'Host': host_header,
            'User-Agent': 'Veronica-Sandbox-Egress/1.0',
            'Accept-Encoding': 'identity',
        }
        if headers:
            for k, v in headers.items():
                if k.lower() == 'host':
                    continue
                req_headers[str(k)] = str(v)
        if body is not None and 'Content-Length' not in {k.title() for k in req_headers}:
            req_headers['Content-Length'] = str(len(body))

        if target.scheme == 'https':
            conn: http.client.HTTPConnection = _PinnedHTTPSConnection(
                host=target.host,
                port=target.port,
                pinned_ip=target.pinned_ip,
                connect_timeout=connect_timeout,
                read_timeout=read_timeout,
                context=self._ssl_context,
            )
        else:
            conn = _PinnedHTTPConnection(
                host=target.host,
                port=target.port,
                pinned_ip=target.pinned_ip,
                connect_timeout=connect_timeout,
                read_timeout=read_timeout,
            )
        limit = int(self._policy.max_response_bytes if max_bytes is None else max_bytes)
        safe_chunk = max(1024 if incremental else 4096, min(int(chunk_size), 1024 * 1024))
        resp: Any = None

        def _close() -> None:
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            try:
                conn.close()
            except Exception:
                pass

        try:
            conn.request(method.upper(), target.path_and_query, body=body, headers=req_headers)
            resp = conn.getresponse()
            status = int(resp.status)
            raw_headers_list = resp.getheaders()
            cl_vals = [v.strip() for k, v in raw_headers_list if k.lower() == 'content-length']
            te_vals = [v.strip().lower() for k, v in raw_headers_list if k.lower() == 'transfer-encoding']
            if len(set(cl_vals)) > 1 or (cl_vals and te_vals):
                raise SandboxEgressError('egress-conflicting-length-headers')
            declared_len: Optional[int] = None
            if cl_vals:
                if not cl_vals[0].isdigit():
                    raise SandboxEgressError('egress-invalid-content-length')
                declared_len = int(cl_vals[0])
                if method.upper() != 'HEAD' and status not in (204, 304) and declared_len > limit:
                    raise SandboxEgressError('egress-response-too-large', f'max={limit}')
            resp_headers = {k.lower(): v for k, v in raw_headers_list}
            if 300 <= status < 400:
                raise SandboxEgressError('egress-redirect-forbidden', f'status={status}')

            def _iter_body() -> Iterator[bytes]:
                seen = 0
                if method.upper() == 'HEAD' or status in (204, 304):
                    return
                read1_fn = getattr(resp, 'read1', None) if incremental else None
                while True:
                    if callable(read1_fn):
                        piece = read1_fn(safe_chunk)
                    else:
                        piece = resp.read(safe_chunk)
                    if not piece:
                        break
                    seen += len(piece)
                    if seen > limit:
                        raise SandboxEgressError('egress-response-too-large', f'max={limit}')
                    yield piece
                if declared_len is not None and seen != declared_len:
                    raise SandboxEgressError('egress-short-read', f'expected={declared_len},got={seen}')

            return status, resp_headers, _iter_body(), _close
        except BaseException:
            _close()
            raise

    @contextmanager
    def request_stream(
        self,
        method: str,
        url: str,
        *,
        body: Optional[bytes] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        max_bytes: Optional[int] = None,
        chunk_size: int = 256 * 1024,
        incremental: bool = False,
    ) -> Iterator[Tuple[int, Dict[str, str], Iterator[bytes]]]:
        """Yield `(status, resp_headers, chunk_iter)` with IP pinning, zero redirects, and incremental byte caps."""
        status, resp_headers, body_iter, close_fn = self.open_pinned_stream(
            method,
            url,
            body=body,
            headers=headers,
            timeout=timeout,
            max_bytes=max_bytes,
            chunk_size=chunk_size,
            incremental=incremental,
        )
        try:
            yield status, resp_headers, body_iter
        finally:
            close_fn()

    def request_bytes(
        self,
        method: str,
        url: str,
        *,
        body: Optional[bytes] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Tuple[int, Dict[str, str], bytes]:
        target = self._policy.validate_and_resolve(url, resolver=self._resolver)
        return self.request_resolved_bytes(
            method,
            target,
            body=body,
            headers=headers,
            timeout=timeout,
        )

    def request_resolved_bytes(
        self,
        method: str,
        target: ResolvedEgressTarget,
        *,
        body: Optional[bytes] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
        deadline_monotonic: Optional[float] = None,
        on_conn_open: Optional[Callable[[http.client.HTTPConnection], None]] = None,
        on_conn_close: Optional[Callable[[http.client.HTTPConnection], None]] = None,
    ) -> Tuple[int, Dict[str, str], bytes]:
        """Dial an already validated & DNS-pinned `ResolvedEgressTarget` with absolute deadline enforcement."""
        base_timeout = float(timeout) if timeout is not None else self._policy.read_timeout_seconds
        eff_deadline = (
            float(deadline_monotonic)
            if deadline_monotonic is not None
            else (time.monotonic() + max(0.05, base_timeout))
        )
        rem_start = eff_deadline - time.monotonic()
        if rem_start <= 0.0:
            raise TimeoutError('egress-deadline-exceeded')
        read_timeout = min(base_timeout, rem_start)
        connect_timeout = min(float(self._policy.connect_timeout_seconds), read_timeout)
        authority_host = f'[{target.host}]' if ':' in target.host and not target.host.startswith('[') else target.host
        host_header = (
            authority_host
            if (target.scheme == 'https' and target.port == 443) or (target.scheme == 'http' and target.port == 80)
            else f'{authority_host}:{target.port}'
        )
        req_headers: Dict[str, str] = {
            'Host': host_header,
            'User-Agent': 'Veronica-Sandbox-Egress/1.0',
            'Accept-Encoding': 'identity',
        }
        if headers:
            for k, v in headers.items():
                if k.lower() == 'host':
                    continue
                req_headers[str(k)] = str(v)
        if body is not None and 'Content-Length' not in {k.title() for k in req_headers}:
            req_headers['Content-Length'] = str(len(body))

        if target.scheme == 'https':
            conn: http.client.HTTPConnection = _PinnedHTTPSConnection(
                host=target.host,
                port=target.port,
                pinned_ip=target.pinned_ip,
                connect_timeout=connect_timeout,
                read_timeout=read_timeout,
                context=self._ssl_context,
            )
        else:
            conn = _PinnedHTTPConnection(
                host=target.host,
                port=target.port,
                pinned_ip=target.pinned_ip,
                connect_timeout=connect_timeout,
                read_timeout=read_timeout,
            )
        if on_conn_open is not None:
            on_conn_open(conn)
        try:
            conn.request(method.upper(), target.path_and_query, body=body, headers=req_headers)
            rem_resp = eff_deadline - time.monotonic()
            if rem_resp <= 0.0:
                raise TimeoutError('egress-deadline-exceeded')
            if conn.sock is not None:
                conn.sock.settimeout(rem_resp)
            resp = conn.getresponse()
            status = int(resp.status)
            resp_headers = {k.lower(): v for k, v in resp.getheaders()}
            if 300 <= status < 400 and status != 304:
                raise SandboxEgressError('egress-redirect-forbidden', f'status={status}')
            if method.upper() == 'HEAD' or status in (204, 304) or (100 <= status < 200):
                return status, resp_headers, b''
            max_bytes = self._policy.max_response_bytes
            expected_len: Optional[int] = None
            raw_cl = resp_headers.get('content-length')
            if raw_cl is not None and not resp.chunked:
                cl_s = raw_cl.strip()
                if cl_s.isdigit():
                    expected_len = int(cl_s)
            chunks: List[bytes] = []
            total = 0
            try:
                while not resp.isclosed():
                    rem_read = eff_deadline - time.monotonic()
                    if rem_read <= 0.0:
                        raise TimeoutError('egress-deadline-exceeded')
                    live_sock = conn.sock or getattr(conn, '_raw_sock', None)
                    if live_sock is not None:
                        try:
                            if live_sock.fileno() >= 0:
                                live_sock.settimeout(rem_read)
                        except OSError:
                            pass
                    to_read = min(4096, (max_bytes + 1) - total)
                    if to_read <= 0:
                        break
                    chunk = resp.read1(to_read)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    total += len(chunk)
                    if total > max_bytes:
                        raise SandboxEgressError('egress-response-too-large', f'max={max_bytes}')
            except http.client.IncompleteRead as exc:
                raise SandboxEgressError('egress-truncated-response', f'incomplete_read:{len(exc.partial)}') from exc
            if expected_len is not None and total < expected_len:
                raise SandboxEgressError('egress-truncated-response', f'expected={expected_len},got={total}')
            if getattr(resp, 'length', None) not in (None, 0):
                raise SandboxEgressError('egress-truncated-response', f'remaining={resp.length}')
            if resp.chunked and not resp.isclosed():
                raise SandboxEgressError('egress-truncated-response', 'chunked-not-closed')
            return status, resp_headers, b''.join(chunks)
        finally:
            if on_conn_close is not None:
                try:
                    on_conn_close(conn)
                except Exception:
                    pass
            try:
                conn.close()
            except Exception:
                pass
            if hasattr(conn, '_raw_sock'):
                try:
                    raw_s = getattr(conn, '_raw_sock', None)
                    if raw_s is not None:
                        raw_s.close()
                except Exception:
                    pass
                conn._raw_sock = None

    def request_json(
        self,
        method: str,
        url: str,
        *,
        payload: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> Tuple[int, Dict[str, str], Any]:
        req_headers = dict(headers or {})
        body_bytes: Optional[bytes] = None
        if payload is not None:
            body_bytes = json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            req_headers.setdefault('Content-Type', 'application/json')
        req_headers.setdefault('Accept', 'application/json')
        status, resp_headers, raw = self.request_bytes(
            method, url, body=body_bytes, headers=req_headers, timeout=timeout
        )
        if not raw:
            return status, resp_headers, None
        try:
            parsed = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SandboxEgressError('egress-invalid-json-response', str(exc)) from exc
        return status, resp_headers, parsed


# ── Pre-Registered Logical Secret Binding Registry (DR-14) ──────────────────

def validate_logical_secret_id(secret_id: object) -> str:
    """Validate logical secret reference ID, rejecting env://, file://, host paths, and raw tokens."""
    if not isinstance(secret_id, str) or not secret_id.strip():
        raise ValueError('sandbox-invalid-logical-secret-id')
    cleaned = secret_id.strip()
    lower = cleaned.lower()
    if any(lower.startswith(prefix) for prefix in _FORBIDDEN_SECRET_PREFIXES) or '..' in cleaned:
        raise ValueError('sandbox-forbidden-secret-reference-scheme')
    if _SAFE_SECRET_ID_RE.fullmatch(cleaned) is None:
        raise ValueError('sandbox-invalid-logical-secret-id')
    return cleaned


@dataclass(frozen=True)
class _BoundSecretEntry:
    logical_secret_id: str
    tenant_id: str
    service_identity: str
    purpose: str
    auth_mode: str
    secret_value: str
    allowed_endpoints: Tuple[str, ...] = ()


def _normalize_endpoint_origin(url: str) -> str:
    parsed = urlparse.urlsplit(str(url or '').strip())
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or '').strip().lower()
    if not scheme or not host:
        raise ValueError('sandbox-secret-invalid-endpoint')
    port = parsed.port or (443 if scheme == 'https' else 80)
    return f'{scheme}://{host}:{port}'


class LogicalSecretRegistry:
    """Deployment-admin pre-registered logical secret store implementing `SecretRefPort`.

    Tenants and users only reference `logical_secret_id`. Secret material is strictly bound
    to `(tenant_id, service_identity, purpose, auth_mode)` so a compromised or re-pointed
    connection can never replay a credential against another target or purpose.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: Dict[str, _BoundSecretEntry] = {}

    def register_secret(
        self,
        logical_secret_id: str,
        *,
        tenant_id: str,
        service_identity: str,
        purpose: str,
        auth_mode: str,
        secret_value: str,
        allowed_endpoints: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        sid = validate_logical_secret_id(logical_secret_id)
        if not isinstance(tenant_id, str) or _SAFE_SCOPE_RE.fullmatch(tenant_id) is None:
            raise ValueError('sandbox-secret-invalid-tenant-id')
        if not isinstance(service_identity, str) or _SAFE_SCOPE_RE.fullmatch(service_identity) is None:
            raise ValueError('sandbox-secret-invalid-service-identity')
        if purpose not in _VALID_PURPOSES:
            raise ValueError(f'sandbox-secret-invalid-purpose:{purpose}')
        if auth_mode not in _VALID_AUTH_MODES:
            raise ValueError(f'sandbox-secret-invalid-auth-mode:{auth_mode}')
        if not isinstance(secret_value, str) or not secret_value:
            raise ValueError('sandbox-secret-empty-value')
        norm_eps = tuple(dict.fromkeys(_normalize_endpoint_origin(ep) for ep in (allowed_endpoints or ()) if str(ep).strip()))
        entry = _BoundSecretEntry(
            logical_secret_id=sid,
            tenant_id=tenant_id,
            service_identity=service_identity,
            purpose=purpose,
            auth_mode=auth_mode,
            secret_value=secret_value,
            allowed_endpoints=norm_eps,
        )
        with self._lock:
            self._entries[sid] = entry
        return self.describe_secret(sid)

    def revoke_secret(self, logical_secret_id: str) -> bool:
        sid = validate_logical_secret_id(logical_secret_id)
        with self._lock:
            return self._entries.pop(sid, None) is not None

    def describe_secret(self, logical_secret_id: str) -> Dict[str, Any]:
        sid = validate_logical_secret_id(logical_secret_id)
        with self._lock:
            entry = self._entries.get(sid)
        if entry is None:
            raise KeyError(f'sandbox-secret-not-found:{sid}')
        return {
            'logical_secret_id': entry.logical_secret_id,
            'tenant_id': entry.tenant_id,
            'service_identity': entry.service_identity,
            'purpose': entry.purpose,
            'auth_mode': entry.auth_mode,
            'allowed_endpoints': list(entry.allowed_endpoints),
        }

    def list_secret_metadata(self, *, tenant_id: Optional[str] = None) -> list[Dict[str, Any]]:
        with self._lock:
            entries = list(self._entries.values())
        out: list[Dict[str, Any]] = []
        for entry in entries:
            if tenant_id is not None and entry.tenant_id != tenant_id:
                continue
            out.append({
                'logical_secret_id': entry.logical_secret_id,
                'tenant_id': entry.tenant_id,
                'service_identity': entry.service_identity,
                'purpose': entry.purpose,
                'auth_mode': entry.auth_mode,
            })
        return sorted(out, key=lambda x: x['logical_secret_id'])

    def resolve_secret(
        self,
        logical_secret_id: str,
        *,
        tenant_id: str,
        service_identity: str,
        purpose: str,
        auth_mode: str,
        target_endpoint: Optional[str] = None,
    ) -> str:
        sid = validate_logical_secret_id(logical_secret_id)
        with self._lock:
            entry = self._entries.get(sid)
        if entry is None:
            raise PermissionError(f'sandbox-secret-not-found:{sid}')
        if (
            entry.tenant_id != tenant_id
            or entry.service_identity != service_identity
            or entry.purpose != purpose
            or entry.auth_mode != auth_mode
        ):
            raise PermissionError('sandbox-secret-binding-mismatch')
        # Bind credential resolution to deployment-approved target endpoint(s)
        if entry.allowed_endpoints:
            if not target_endpoint:
                raise PermissionError('sandbox-secret-endpoint-required')
            try:
                norm_target = _normalize_endpoint_origin(target_endpoint)
            except ValueError as exc:
                raise PermissionError('sandbox-secret-endpoint-invalid') from exc
            if norm_target not in entry.allowed_endpoints:
                raise PermissionError('sandbox-secret-endpoint-mismatch')
        elif purpose == 'storage_object_access':
            # Storage credentials MUST be explicitly bound to approved endpoint origins
            raise PermissionError('storage-secret-missing-endpoint-binding')
        return entry.secret_value


class SharedLogicalSecretAdapter:
    """Multi-replica shared secret resolution adapter replacing process-local `LogicalSecretRegistry` (P0-03).

    Resolves deployment-bound logical secrets via an authoritative shared backend callback or
    read-only deployment-mounted JSON bundle (`VERONICA_SHARED_SECRETS_FILE`), enforcing the exact
    same `(tenant_id, service_identity, purpose, auth_mode, allowed_endpoints)` bindings as
    `LogicalSecretRegistry` without storing mutable process-local secrets.
    """

    is_shared: bool = True

    def __init__(
        self,
        *,
        loader: Optional[Callable[[], Mapping[str, Mapping[str, Any]]]] = None,
        secrets_file: Optional[str] = None,
    ) -> None:
        self._loader = loader
        self._secrets_file = str(secrets_file).strip() if secrets_file else ''
        if self._loader is None and not self._secrets_file:
            raise ValueError('shared-secret-adapter-requires-loader-or-file')

    def _load_entries(self) -> Dict[str, _BoundSecretEntry]:
        if self._loader is not None:
            raw_map = self._loader()
        else:
            from pathlib import Path as _Path
            p = _Path(self._secrets_file)
            if p.is_symlink() or not p.is_file():
                raise PermissionError('shared-secret-store-unavailable')
            raw_map = json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(raw_map, Mapping):
            raise PermissionError('shared-secret-store-invalid')
        out: Dict[str, _BoundSecretEntry] = {}
        for raw_sid, item in raw_map.items():
            if not isinstance(item, Mapping):
                continue
            sid = validate_logical_secret_id(str(raw_sid))
            norm_eps = tuple(
                dict.fromkeys(
                    _normalize_endpoint_origin(ep)
                    for ep in (item.get('allowed_endpoints') or ())
                    if str(ep).strip()
                )
            )
            out[sid] = _BoundSecretEntry(
                logical_secret_id=sid,
                tenant_id=str(item['tenant_id']),
                service_identity=str(item['service_identity']),
                purpose=str(item['purpose']),
                auth_mode=str(item['auth_mode']),
                secret_value=str(item['secret_value']),
                allowed_endpoints=norm_eps,
            )
        return out

    def describe_secret(self, logical_secret_id: str) -> Dict[str, Any]:
        sid = validate_logical_secret_id(logical_secret_id)
        entry = self._load_entries().get(sid)
        if entry is None:
            raise KeyError(f'sandbox-secret-not-found:{sid}')
        return {
            'logical_secret_id': entry.logical_secret_id,
            'tenant_id': entry.tenant_id,
            'service_identity': entry.service_identity,
            'purpose': entry.purpose,
            'auth_mode': entry.auth_mode,
            'allowed_endpoints': list(entry.allowed_endpoints),
        }

    def list_secret_metadata(self, *, tenant_id: Optional[str] = None) -> list[Dict[str, Any]]:
        out: list[Dict[str, Any]] = []
        for entry in self._load_entries().values():
            if tenant_id is not None and entry.tenant_id != tenant_id:
                continue
            out.append({
                'logical_secret_id': entry.logical_secret_id,
                'tenant_id': entry.tenant_id,
                'service_identity': entry.service_identity,
                'purpose': entry.purpose,
                'auth_mode': entry.auth_mode,
            })
        return sorted(out, key=lambda x: x['logical_secret_id'])

    def resolve_secret(
        self,
        logical_secret_id: str,
        *,
        tenant_id: str,
        service_identity: str,
        purpose: str,
        auth_mode: str,
        target_endpoint: Optional[str] = None,
    ) -> str:
        sid = validate_logical_secret_id(logical_secret_id)
        entry = self._load_entries().get(sid)
        if entry is None:
            raise PermissionError(f'sandbox-secret-not-found:{sid}')
        if (
            entry.tenant_id != tenant_id
            or entry.service_identity != service_identity
            or entry.purpose != purpose
            or entry.auth_mode != auth_mode
        ):
            raise PermissionError('sandbox-secret-binding-mismatch')
        if entry.allowed_endpoints:
            if not target_endpoint:
                raise PermissionError('sandbox-secret-endpoint-required')
            try:
                norm_target = _normalize_endpoint_origin(target_endpoint)
            except ValueError as exc:
                raise PermissionError('sandbox-secret-endpoint-invalid') from exc
            if norm_target not in entry.allowed_endpoints:
                raise PermissionError('sandbox-secret-endpoint-mismatch')
        elif purpose == 'storage_object_access':
            raise PermissionError('storage-secret-missing-endpoint-binding')
        return entry.secret_value