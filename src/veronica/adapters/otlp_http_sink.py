"""Governed zero-dependency OTLP/HTTP JSON asynchronous exporter adapter.

Security, reliability, and lifecycle invariants:
- Pure Python 3.14+ stdlib (zero external packages).
- Dedicated `OtlpEgressPolicy` over `PinnedEgressHttpClient`:
  * Default: HTTPS only, exact host, exact port, exact normalized path, no query/fragment/userinfo,
    IMDS always blocked, redirects forbidden, full TLS cert + SNI verification.
  * Local/private HTTP opt-in requires explicit non-empty `allowed_private_cidrs` containing ONLY
    private/loopback subnets (rejecting public, global, link-local, multicast, unspecified, and IMDS
    ranges at construction) and verifies 100% of resolved DNS IPs fall strictly within those subnets
    with zero public+private mixing before dialing the pinned IP.
- Bounded, drain-interruptible DNS resolution (`blocking=False` semaphore + shared `Condition`
  recomputing effective deadline on `_signal_drain`) AND drain-interruptible in-flight HTTP socket
  cancellation prevent indefinite `DRAINING` hangs.
- Sink-side fail-closed authorization binding (`verify_and_rebind_auth_request`): verifies exact
  span/source/profile/destination/field-set digest alignment (including projected Langfuse/resource
  keys and authoritative destination scope).
- Payload built BEFORE final post-DNS / pre-dial authorization revalidation across every source
  in mixed batches, retries, and bounded recursive 413 splits; revoked sources send ZERO bytes.
  (Note: Python userspace cannot provide kernel-atomic revocation once a TCP write has entered the
  OS socket buffer; final pre-dial verification minimizes the window to the immediate socket call.)
- Manual drop-newest byte- and count-bounded queue (conservative UTF-8 + auth metadata byte accounting)
  with global root reservation and per-tenant fair quotas.
- `CLOSED -> OPEN -> HALF_OPEN` (single-probe) circuit breaker classifying 400, 401/403, bounded
  recursive 413 split, 429 (seconds or HTTP-date `Retry-After`), 5xx/timeout, and 200 `partialSuccess`.
- Deadlock-free `RuntimeLifecycleManager` integration: drain hook registered BEFORE worker start,
  non-extending drain deadline, lease released outside `self._cond` on startup failure or exit,
  and `close()` never self-joins.
"""

from __future__ import annotations

import base64
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import http.client
import ipaddress
import math
import os
import random
import re
import socket
import ssl
import threading
import time
from typing import Any, Callable, Deque, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse

from veronica.adapters.langfuse_projection import (
    OtlpSpanProjector,
    build_otlp_projector,
    is_langfuse_projection,
)
from veronica.adapters.otlp_codec import (
    encode_otlp_trace_request_with_counts,
    parse_otlp_partial_success_strict,
    serialize_otlp_payload,
)
from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    ResolvedEgressTarget,
    SafeEgressPolicy,
    SandboxEgressError,
)
from veronica.runtime_lifecycle import BackgroundLease, RuntimeLifecycleManager
from veronica.telemetry.model import TelemetryConfig, TelemetrySpan
from veronica.telemetry.pipeline import TelemetryPipeline
from veronica.telemetry.policy import (
    DenyAllExportAuthorizer,
    ExportAuthRequest,
    PrototypeDeploymentExportAuthorizer,
    TelemetryExportAuthorizer,
    authorize_export_bounded,
    read_revocation_version_bounded,
    verify_and_rebind_auth_request,
)
from veronica.telemetry.ports import NoopTelemetrySink


_CLOUD_METADATA_IPS = frozenset((
    ipaddress.ip_address('169.254.169.254'),
    ipaddress.ip_address('fd00:ec2::254'),
))
_CLOUD_METADATA_NETS = (
    ipaddress.ip_network('169.254.0.0/16'),
    ipaddress.ip_network('fd00:ec2::254/128'),
)
_RESERVED_HEADERS_LOWER = frozenset((
    'authorization',
    'host',
    'content-length',
    'transfer-encoding',
    'content-type',
    'connection',
    'user-agent',
    'accept-encoding',
    'x-langfuse-ingestion-version',
))
_SAFE_HEADER_NAME_RE = re.compile(r'^[A-Za-z][A-Za-z0-9-]{0,63}\Z')


class _OtlpAuthRevokedBeforeWrite(Exception):
    """Internal control-flow signal raised post-TLS / pre-write when batch auth expired or revoked (P1-02)."""

    def __init__(self, surviving: List['_QueuedItem']) -> None:
        super().__init__('otlp-auth-revoked-before-write')
        self.surviving = surviving


def _validate_positive_int(name: str, value: Any, *, min_value: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < min_value:
        raise ValueError(f'otlp-invalid-config-{name}')
    return value


def _validate_positive_finite_float(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'otlp-invalid-config-{name}')
    fval = float(value)
    if not math.isfinite(fval) or fval <= 0.0:
        raise ValueError(f'otlp-invalid-config-{name}')
    return fval


class OtlpEgressError(RuntimeError):
    """Structured fail-closed OTLP egress or DNS error (never leaks credentials)."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}:{detail}' if detail else code)


class _RedactedSecret:
    """Opaque credential holder preventing secrets from appearing in repr/str/logs/tracebacks."""

    __slots__ = ('_value',)

    def __init__(self, value: str) -> None:
        self._value = str(value)

    def reveal(self) -> str:
        return self._value

    def __bool__(self) -> bool:
        return bool(self._value)

    def __repr__(self) -> str:
        return '<redacted>'

    def __str__(self) -> str:
        return '<redacted>'


def _parse_private_cidrs(cidrs: Sequence[str]) -> Tuple[ipaddress._BaseNetwork, ...]:
    """Parse and strictly validate that EVERY configured CIDR is strictly private or loopback (P0-5)."""
    nets: List[ipaddress._BaseNetwork] = []
    for raw in cidrs:
        s = str(raw).strip()
        if not s:
            continue
        net = ipaddress.ip_network(s, strict=False)
        # Reject 0.0.0.0/0, ::/0, global public CIDRs, link-local, multicast, unspecified, or IMDS overlap!
        if net.prefixlen == 0:
            raise ValueError(f'otlp-egress-wildcard-cidr-forbidden:{s}')
        if net.is_multicast or net.is_unspecified or net.is_link_local or net.is_global:
            raise ValueError(f'otlp-egress-non-private-cidr-forbidden:{s}')
        # Note: IPv6 `::1/128` has both `is_loopback=True` and `is_reserved=True` in Python's ipaddress stdlib.
        if not net.is_loopback:
            if net.is_reserved or not net.is_private:
                raise ValueError(f'otlp-egress-non-private-cidr-forbidden:{s}')
        # Verify both start and broadcast addresses are strictly private/loopback and never touch IMDS.
        for boundary_addr in (net.network_address, net.broadcast_address):
            if boundary_addr in _CLOUD_METADATA_IPS or boundary_addr.is_global or boundary_addr.is_link_local:
                raise ValueError(f'otlp-egress-unsafe-cidr-boundary:{s}')
        for md_net in _CLOUD_METADATA_NETS:
            if net.version == md_net.version and net.overlaps(md_net):
                raise ValueError(f'otlp-egress-imds-cidr-overlap:{s}')
        nets.append(net)
    return tuple(nets)


def _normalize_exact_path(path: str) -> str:
    raw = str(path or '').strip()
    if not raw.startswith('/'):
        raise ValueError('otlp-egress-path-must-start-with-slash')
    if '?' in raw or '#' in raw or '..' in raw.split('/'):
        raise ValueError('otlp-egress-invalid-exact-path')
    return raw


class OtlpEgressPolicy:
    """Strict deployment-pinned egress policy for OTLP HTTP(S) destinations."""

    def __init__(
        self,
        *,
        allowed_host: str,
        allowed_port: int,
        allowed_path: str,
        allow_insecure_local_http: bool = False,
        allowed_private_cidrs: Sequence[str] = (),
        allow_public_https: bool = True,
        connect_timeout_seconds: float = 2.0,
        read_timeout_seconds: float = 2.5,
        max_response_bytes: int = 128 * 1024,
    ) -> None:
        host = str(allowed_host or '').strip().lower()
        if not host:
            raise ValueError('otlp-egress-missing-allowed-host')
        port = int(allowed_port)
        if not (1 <= port <= 65535):
            raise ValueError('otlp-egress-invalid-port')
        path = _normalize_exact_path(allowed_path)
        parsed_cidrs = _parse_private_cidrs(allowed_private_cidrs)
        if allow_insecure_local_http and not parsed_cidrs:
            raise ValueError('otlp-egress-insecure-http-requires-explicit-private-cidrs')

        self.allowed_host = host
        self.allowed_port = port
        self.allowed_path = path
        self.allow_insecure_local_http = bool(allow_insecure_local_http)
        self.allowed_private_cidrs = parsed_cidrs
        self.allow_public_https = bool(allow_public_https)
        self.connect_timeout_seconds = max(0.05, _validate_positive_finite_float('connect_timeout_seconds', connect_timeout_seconds))
        self.read_timeout_seconds = max(0.05, _validate_positive_finite_float('read_timeout_seconds', read_timeout_seconds))
        self.max_response_bytes = max(4096, _validate_positive_int('max_response_bytes', max_response_bytes, min_value=1))

    @property
    def is_local_or_private_only(self) -> bool:
        return bool(self.allowed_private_cidrs) and not self.allow_public_https

    def _ip_in_allowed_private_cidrs(self, addr: ipaddress._BaseAddress) -> bool:
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
            addr = addr.ipv4_mapped
        return any(addr in net for net in self.allowed_private_cidrs)

    def _validate_resolved_ips_all(
        self,
        *,
        scheme: str,
        ips: Sequence[str],
    ) -> Tuple[str, ...]:
        if not ips:
            raise OtlpEgressError('otlp-dns-empty')
        parsed_addrs: List[ipaddress._BaseAddress] = []
        for ip_s in ips:
            try:
                addr = ipaddress.ip_address(ip_s)
            except ValueError as exc:
                raise OtlpEgressError('otlp-dns-invalid-ip') from exc
            if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
                addr = addr.ipv4_mapped
            if addr in _CLOUD_METADATA_IPS:
                raise OtlpEgressError('otlp-ip-imds-blocked')
            if addr.is_multicast or addr.is_unspecified or addr.is_link_local or (addr.is_reserved and not addr.is_loopback):
                raise OtlpEgressError('otlp-ip-reserved-blocked')
            parsed_addrs.append(addr)

        # Reject mixed globally-routable + non-global DNS results consistently for BOTH http and https (P0-5 / P1-07).
        if len(parsed_addrs) > 1:
            global_flags = {bool(a.is_global) for a in parsed_addrs}
            if len(global_flags) > 1:
                raise OtlpEgressError('otlp-dns-mixed-public-private-blocked')

        validated: List[str] = []
        for addr in parsed_addrs:
            is_global = bool(addr.is_global)
            in_private = (not is_global) and self._ip_in_allowed_private_cidrs(addr)
            if scheme == 'http':
                if not self.allow_insecure_local_http or is_global or not in_private:
                    raise OtlpEgressError('otlp-http-non-private-ip-blocked')
            else:
                if is_global:
                    if not self.allow_public_https:
                        raise OtlpEgressError('otlp-https-public-ip-blocked')
                else:
                    # Strictly require explicit private CIDR allowlisting for ALL non-global IPs
                    # (RFC1918, loopback, ULA, CGNAT 100.64.0.0/10, benchmarking, documentation, etc.) (P1-07).
                    if not in_private:
                        raise OtlpEgressError('otlp-https-private-ip-not-allowlisted')
            if str(addr) not in validated:
                validated.append(str(addr))
        return tuple(validated)

    def _validate_resolved_ips(
        self,
        *,
        scheme: str,
        ips: Sequence[str],
    ) -> str:
        return self._validate_resolved_ips_all(scheme=scheme, ips=ips)[0]

    def parse_and_validate_url(self, url: str) -> Tuple[str, str, int, str]:
        if not isinstance(url, str) or not url.strip():
            raise OtlpEgressError('otlp-invalid-url')
        raw = url.strip()
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
            raise OtlpEgressError('otlp-invalid-url-control-chars')
        parsed = urlparse.urlsplit(raw)
        scheme = parsed.scheme.lower()
        if scheme not in ('https', 'http'):
            raise OtlpEgressError('otlp-scheme-forbidden')
        if scheme == 'http' and not self.allow_insecure_local_http:
            raise OtlpEgressError('otlp-insecure-http-forbidden')
        if parsed.username is not None or parsed.password is not None:
            raise OtlpEgressError('otlp-userinfo-forbidden')
        if parsed.fragment:
            raise OtlpEgressError('otlp-fragment-forbidden')
        if parsed.query:
            raise OtlpEgressError('otlp-query-forbidden')
        host = (parsed.hostname or '').strip().lower()
        if host != self.allowed_host:
            raise OtlpEgressError('otlp-host-mismatch')
        try:
            port = parsed.port
        except ValueError as exc:
            raise OtlpEgressError('otlp-invalid-port') from exc
        if port is None:
            port = 443 if scheme == 'https' else 80
        if port != self.allowed_port:
            raise OtlpEgressError('otlp-port-mismatch')
        path = parsed.path or '/'
        if path != self.allowed_path:
            raise OtlpEgressError('otlp-path-mismatch')
        return scheme, host, port, path

    def resolve_all_with_ips(
        self,
        url: str,
        ips: Sequence[str],
        *,
        max_candidates: int = 4,
    ) -> Tuple[ResolvedEgressTarget, ...]:
        scheme, host, port, path = self.parse_and_validate_url(url)
        validated_ips = self._validate_resolved_ips_all(scheme=scheme, ips=ips)
        cap = max(1, int(max_candidates))
        clean_url = url.strip()
        return tuple(
            ResolvedEgressTarget(
                url=clean_url,
                scheme=scheme,
                host=host,
                port=port,
                pinned_ip=ip_s,
                path_and_query=path,
            )
            for ip_s in validated_ips[:cap]
        )

    def resolve_with_ips(self, url: str, ips: Sequence[str]) -> ResolvedEgressTarget:
        return self.resolve_all_with_ips(url, ips, max_candidates=1)[0]

    def to_base_safe_policy(self) -> SafeEgressPolicy:
        return SafeEgressPolicy(
            allowed_schemes=('https', 'http') if self.allow_insecure_local_http else ('https',),
            allowed_hosts=(self.allowed_host,),
            allowed_ports=(self.allowed_port,),
            allow_public_internet=self.allow_public_https,
            allow_private_endpoints=bool(self.allowed_private_cidrs),
            allow_loopback_hosts=(self.allowed_host,) if self.allow_insecure_local_http else (),
            allow_loopback_ports=(self.allowed_port,) if self.allow_insecure_local_http else (),
            allow_http_for_loopback_only=False,
            max_response_bytes=self.max_response_bytes,
            connect_timeout_seconds=self.connect_timeout_seconds,
            read_timeout_seconds=self.read_timeout_seconds,
        )


def _validate_extra_headers(headers: Optional[Sequence[Tuple[str, Any]]]) -> Tuple[Tuple[str, _RedactedSecret], ...]:
    if not headers:
        return ()
    out: List[Tuple[str, _RedactedSecret]] = []
    for k, v in sorted(headers, key=lambda kv: str(kv[0])):
        ks = str(k).strip()
        vs = v.reveal() if isinstance(v, _RedactedSecret) else str(v)
        vs = vs.strip()
        if not _SAFE_HEADER_NAME_RE.match(ks):
            raise ValueError(f'otlp-invalid-header-name:{ks}')
        if ks.lower() in _RESERVED_HEADERS_LOWER:
            raise ValueError(f'otlp-reserved-header-forbidden:{ks}')
        if '\r' in vs or '\n' in vs or any(ord(ch) < 32 or ord(ch) == 127 for ch in vs):
            raise ValueError(f'otlp-invalid-header-value:{ks}')
        out.append((ks, _RedactedSecret(vs)))
    return tuple(out)


def _parse_retry_after_seconds(raw: str, *, default_seconds: float, max_seconds: float) -> float:
    """Safely parse RFC 7231 `Retry-After` (delta-seconds or HTTP-date) with bounded length (P1-9/P1-11)."""
    s = str(raw or '').strip()
    if not s or len(s) > 64:
        return min(max_seconds, max(0.05, default_seconds))
    if s.isdigit():
        if len(s) > 10:
            return max_seconds
        return min(max_seconds, max(0.05, float(int(s))))
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = (dt - datetime.now(timezone.utc)).total_seconds()
        return min(max_seconds, max(0.05, float(delta)))
    except Exception:
        return min(max_seconds, max(0.05, default_seconds))


@dataclass(frozen=True)
class OtlpHttpSinkConfig:
    """Validated configuration for `OtlpHttpJsonSink` (credentials and custom headers held redacted)."""

    endpoint: str
    destination_id: str
    egress_policy: OtlpEgressPolicy
    service_name: str = 'veronica-runtime'
    environment: str = 'development'
    profile: str = 'prod_zero_pii'
    policy_version: str = 'v1'
    projection: str = 'standard'  # 'standard' | 'langfuse_v3' | 'langfuse_v4'
    basic_user: Optional[_RedactedSecret] = None
    basic_password: Optional[_RedactedSecret] = None
    bearer_token: Optional[_RedactedSecret] = None
    extra_headers: Tuple[Tuple[str, Any], ...] = ()
    langfuse_ingestion_version: str = ''
    allow_remote_dev_whitebox: bool = False
    max_queue_spans: int = 4096
    max_queue_bytes: int = 8 * 1024 * 1024
    root_reserved_spans: int = 128
    root_reserved_bytes: int = 512 * 1024
    max_queued_spans_per_tenant: int = 1024
    max_queued_bytes_per_tenant: int = 2 * 1024 * 1024
    max_span_bytes: int = 16 * 1024
    max_batch_spans: int = 64
    max_batch_bytes: int = 512 * 1024
    flush_interval_seconds: float = 0.5
    shutdown_drain_budget_seconds: float = 0.35
    breaker_failure_threshold: int = 3
    breaker_base_backoff_seconds: float = 5.0
    breaker_max_backoff_seconds: float = 60.0
    breaker_auth_cooldown_seconds: float = 300.0
    max_retry_after_seconds: float = 60.0
    dns_concurrency_limit: int = 2
    auth_timeout_seconds: float = 0.15

    def __post_init__(self) -> None:
        # Strict resource & timeout bounds validation (P2-08).
        _validate_positive_int('max_queue_spans', self.max_queue_spans, min_value=1)
        _validate_positive_int('max_queue_bytes', self.max_queue_bytes, min_value=256)
        _validate_positive_int('root_reserved_spans', self.root_reserved_spans, min_value=0)
        _validate_positive_int('root_reserved_bytes', self.root_reserved_bytes, min_value=0)
        _validate_positive_int('max_queued_spans_per_tenant', self.max_queued_spans_per_tenant, min_value=1)
        _validate_positive_int('max_queued_bytes_per_tenant', self.max_queued_bytes_per_tenant, min_value=256)
        _validate_positive_int('max_span_bytes', self.max_span_bytes, min_value=256)
        _validate_positive_int('max_batch_spans', self.max_batch_spans, min_value=1)
        _validate_positive_int('max_batch_bytes', self.max_batch_bytes, min_value=256)
        _validate_positive_int('breaker_failure_threshold', self.breaker_failure_threshold, min_value=1)
        _validate_positive_int('dns_concurrency_limit', self.dns_concurrency_limit, min_value=1)
        base_bo = _validate_positive_finite_float('breaker_base_backoff_seconds', self.breaker_base_backoff_seconds)
        max_bo = _validate_positive_finite_float('breaker_max_backoff_seconds', self.breaker_max_backoff_seconds)
        if max_bo < base_bo:
            raise ValueError('otlp-invalid-config-breaker_backoff_range')
        _validate_positive_finite_float('flush_interval_seconds', self.flush_interval_seconds)
        _validate_positive_finite_float('shutdown_drain_budget_seconds', self.shutdown_drain_budget_seconds)
        _validate_positive_finite_float('breaker_auth_cooldown_seconds', self.breaker_auth_cooldown_seconds)
        _validate_positive_finite_float('max_retry_after_seconds', self.max_retry_after_seconds)
        _validate_positive_finite_float('auth_timeout_seconds', self.auth_timeout_seconds)

        has_basic = bool(self.basic_user or self.basic_password)
        has_bearer = bool(self.bearer_token)
        if has_basic and has_bearer:
            raise ValueError('otlp-auth-modes-mutually-exclusive')
        if has_basic and not (self.basic_user and self.basic_password):
            raise ValueError('otlp-basic-auth-requires-both-user-and-password')
        # Validate and redact extra_headers uniformly regardless of constructor path (P1-10).
        validated_hdrs = _validate_extra_headers(self.extra_headers)
        object.__setattr__(self, 'extra_headers', validated_hdrs)
        # Validate URL upfront against egress policy (scheme, host, port, exact path).
        self.egress_policy.parse_and_validate_url(self.endpoint)
        # Fail-closed guard: dev_whitebox cannot target public remote destinations unless explicitly acknowledged.
        if self.profile == 'dev_whitebox' and not self.egress_policy.is_local_or_private_only and not self.allow_remote_dev_whitebox:
            raise ValueError('otlp-dev-whitebox-remote-destination-forbidden')
        # Validate dialect early and store canonical lowercase dialect name.
        projector = build_otlp_projector(self.projection)
        object.__setattr__(self, 'projection', projector.dialect_name)
        if projector.dialect_name == 'langfuse_v4' and not self.langfuse_ingestion_version:
            object.__setattr__(self, 'langfuse_ingestion_version', '4')
        if self.langfuse_ingestion_version:
            if not is_langfuse_projection(projector.dialect_name):
                raise ValueError('otlp-langfuse-ingestion-version-requires-langfuse-projection')
            allowed_versions = {'langfuse_v4': ('4',), 'langfuse_v3': ('3',)}.get(projector.dialect_name, ())
            if self.langfuse_ingestion_version not in allowed_versions:
                raise ValueError('otlp-invalid-langfuse-ingestion-version')


@dataclass(frozen=True)
class _QueuedItem:
    span: TelemetrySpan
    auth_request: ExportAuthRequest
    extra_attrs: Tuple[Tuple[str, Any], ...]
    size_bytes: int


class OtlpHttpJsonSink:
    """Async, byte-bounded, drain-safe, fail-open OTLP/HTTP JSON exporter."""

    def __init__(
        self,
        config: OtlpHttpSinkConfig,
        *,
        authorizer: Optional[TelemetryExportAuthorizer] = None,
        lifecycle: Optional[RuntimeLifecycleManager] = None,
        resolver: Callable[..., Sequence[Tuple[Any, ...]]] = socket.getaddrinfo,
        ssl_context: Optional[ssl.SSLContext] = None,
        http_client: Optional[PinnedEgressHttpClient] = None,
        thread_factory: Optional[Callable[..., threading.Thread]] = None,
    ) -> None:
        self._cfg = config
        self._authorizer: TelemetryExportAuthorizer = authorizer if authorizer is not None else DenyAllExportAuthorizer()
        self._lifecycle = lifecycle
        self._resolver = resolver
        self._projector: OtlpSpanProjector = build_otlp_projector(config.projection)
        self._resource_attrs = self._projector.project_resource(
            service_name=config.service_name,
            environment=config.environment,
            profile=config.profile,
        )
        self._resource_attr_keys: Tuple[str, ...] = tuple(k for k, _ in self._resource_attrs)
        self._http_client = http_client or PinnedEgressHttpClient(
            config.egress_policy.to_base_safe_policy(),
            resolver=resolver,
            ssl_context=ssl_context,
        )
        self._thread_factory = thread_factory or threading.Thread

        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._queue: Deque[_QueuedItem] = deque()
        self._queue_bytes = 0
        self._tenant_spans: Dict[str, int] = {}
        self._tenant_bytes: Dict[str, int] = {}

        self._worker: Optional[threading.Thread] = None
        self._active_conn: Optional[http.client.HTTPConnection] = None
        self._active_conn_deadline: Optional[float] = None
        self._drain_abort_timer: Optional[threading.Timer] = None
        self._stopping = False
        self._closed = False
        self._drain_deadline: Optional[float] = None
        self._flush_requested = False
        self._flush_gen = 0
        self._flushed_gen = 0

        # Bounded non-blocking DNS & custom-authorizer probe concurrency semaphores (P1-05).
        self._dns_sem = threading.Semaphore(max(1, int(config.dns_concurrency_limit)))
        self._auth_sem = threading.Semaphore(1)
        self._drain_abort_event = threading.Event()

        # Circuit breaker state: 'CLOSED' | 'OPEN' | 'HALF_OPEN'
        self._cb_state = 'CLOSED'
        self._cb_consecutive_failures = 0
        self._cb_open_until = 0.0
        self._cb_half_open_in_flight = False

        # Zero-cardinality operational counters.
        self._enqueued_total = 0
        self._exported_total = 0
        self._dropped_total = 0
        self._dropped_queue_full_total = 0
        self._dropped_tenant_quota_total = 0
        self._dropped_oversized_total = 0
        self._dropped_shutdown_total = 0
        self._dropped_circuit_open_total = 0
        self._dropped_auth_revoked_total = 0
        self._auth_denied_total = 0
        self._export_failures_total = 0
        self._export_rejected_4xx_total = 0
        self._export_auth_errors_total = 0
        self._export_timeouts_total = 0
        self._partial_rejected_total = 0

        # Register drain hook BEFORE any worker can ever start (eliminates startup/close races).
        if self._lifecycle is not None:
            self._lifecycle.register_drain_hook(self._signal_drain)

    @property
    def destination_id(self) -> str:
        return self._cfg.destination_id

    @property
    def is_local_or_private_only(self) -> bool:
        return self._cfg.egress_policy.is_local_or_private_only

    def _abort_conn_unlocked(self, conn: Optional[http.client.HTTPConnection]) -> None:
        if conn is None:
            return
        try:
            if hasattr(conn, '_aborted'):
                setattr(conn, '_aborted', True)
            for attr in ('sock', '_raw_sock'):
                sock = getattr(conn, attr, None)
                if sock is not None:
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except Exception:
                        pass
                    try:
                        sock.close()
                    except Exception:
                        pass
            conn.close()
        except Exception:
            pass

    def _abort_active_conn_if_expired(self, expected_conn: Optional[http.client.HTTPConnection] = None) -> None:
        with self._cond:
            conn = self._active_conn
            if expected_conn is not None and conn is not expected_conn:
                return
            self._drain_abort_timer = None
        if conn is not None:
            self._abort_conn_unlocked(conn)

    def _signal_drain(self) -> None:
        """Non-blocking drain signal: flips state, sets non-extending deadline, wakes DNS wait & tightens in-flight HTTP timer."""
        conn_to_abort: Optional[http.client.HTTPConnection] = None
        timer_to_start: Optional[threading.Timer] = None
        old_timer: Optional[threading.Timer] = None
        with self._cond:
            self._stopping = True
            self._drain_abort_event.set()
            now = time.monotonic()
            if self._drain_deadline is None:
                self._drain_deadline = now + max(0.05, self._cfg.shutdown_drain_budget_seconds)
            if self._active_conn is not None:
                # Never extend an already tighter in-flight HTTP request deadline (P1-8)!
                eff_dl = self._drain_deadline
                if self._active_conn_deadline is not None:
                    eff_dl = min(eff_dl, self._active_conn_deadline)
                rem = eff_dl - now
                if rem <= 0.0:
                    conn_to_abort = self._active_conn
                elif self._active_conn_deadline is None or eff_dl < self._active_conn_deadline:
                    self._active_conn_deadline = eff_dl
                    old_timer = self._drain_abort_timer
                    t = threading.Timer(max(0.01, rem), self._abort_active_conn_if_expired, args=(self._active_conn,))
                    t.daemon = True
                    self._drain_abort_timer = t
                    timer_to_start = t
            self._cond.notify_all()
        if old_timer is not None:
            try:
                old_timer.cancel()
            except Exception:
                pass
        if conn_to_abort is not None:
            self._abort_conn_unlocked(conn_to_abort)
        elif timer_to_start is not None:
            try:
                timer_to_start.start()
            except Exception:
                pass

    def _build_request_headers(self) -> Dict[str, str]:
        hdrs: Dict[str, str] = {
            'Content-Type': 'application/json',
        }
        for k, sec_v in self._cfg.extra_headers:
            hdrs[k] = sec_v.reveal() if isinstance(sec_v, _RedactedSecret) else str(sec_v)
        if self._cfg.langfuse_ingestion_version:
            hdrs['x-langfuse-ingestion-version'] = self._cfg.langfuse_ingestion_version
        if self._cfg.basic_user and self._cfg.basic_password:
            raw = f'{self._cfg.basic_user.reveal()}:{self._cfg.basic_password.reveal()}'.encode('utf-8')
            hdrs['Authorization'] = 'Basic ' + base64.b64encode(raw).decode('ascii')
        elif self._cfg.bearer_token:
            hdrs['Authorization'] = f'Bearer {self._cfg.bearer_token.reveal()}'
        return hdrs

    def _effective_root_reserve(self) -> Tuple[int, int]:
        r_spans = min(self._cfg.root_reserved_spans, max(0, self._cfg.max_queue_spans // 2))
        r_bytes = min(self._cfg.root_reserved_bytes, max(0, self._cfg.max_queue_bytes // 2))
        return r_spans, r_bytes

    def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
        """Strictly non-blocking O(1) enqueue with sink-side binding check & conservative byte bounds."""
        lease_to_release: Optional[BackgroundLease] = None
        try:
            # 1. Pre-compute dialect extras and bind full field-set digest authoritatively (P0-2).
            extra_attrs = self._projector.project_span_extras(span)
            extra_keys = tuple(k for k, _ in extra_attrs)
            bound_req = verify_and_rebind_auth_request(
                span,
                auth_request,
                expected_destination_id=self._cfg.destination_id,
                expected_profile=self._cfg.profile,
                expected_policy_version=self._cfg.policy_version,
                destination_is_local_or_private=self._cfg.egress_policy.is_local_or_private_only,
                extra_attr_keys=extra_keys,
                resource_attr_keys=self._resource_attr_keys,
            )
            if bound_req is None:
                with self._cond:
                    self._auth_denied_total += 1
                    self._dropped_total += 1
                return False

            # Conservative byte upper bound covering span + extras + auth request metadata (P1-7).
            extra_bytes = sum(
                len(k.encode('utf-8')) + (len(v.encode('utf-8')) if isinstance(v, str) else 32) + 16
                for k, v in extra_attrs
            )
            est_bytes = span.estimated_bytes() + extra_bytes + bound_req.estimated_bytes()
            if est_bytes > self._cfg.max_span_bytes:
                with self._cond:
                    self._dropped_oversized_total += 1
                    self._dropped_total += 1
                return False

            dec = authorize_export_bounded(
                self._authorizer,
                bound_req,
                sem=self._auth_sem,
                timeout_seconds=self._cfg.auth_timeout_seconds,
                abort_event=self._drain_abort_event,
                deadline_getter=self._get_drain_deadline,
            )
            if not dec.is_currently_valid(
                expected_policy_version=self._cfg.policy_version,
                expected_source_id=bound_req.source_id,
                expected_tenant_id=bound_req.tenant_id,
            ):
                with self._cond:
                    self._auth_denied_total += 1
                    self._dropped_total += 1
                return False

            with self._cond:
                if self._stopping or self._closed:
                    self._dropped_shutdown_total += 1
                    self._dropped_total += 1
                    return False

                r_spans, r_bytes = self._effective_root_reserve()
                max_spans = self._cfg.max_queue_spans if span.is_root else max(0, self._cfg.max_queue_spans - r_spans)
                max_bytes = self._cfg.max_queue_bytes if span.is_root else max(0, self._cfg.max_queue_bytes - r_bytes)
                if len(self._queue) >= max_spans or (self._queue_bytes + est_bytes) > max_bytes:
                    self._dropped_queue_full_total += 1
                    self._dropped_total += 1
                    return False

                tb = span.tenant_bucket or 'default'
                t_spans = self._tenant_spans.get(tb, 0)
                t_bytes = self._tenant_bytes.get(tb, 0)
                t_span_cap = max(1, min(self._cfg.max_queued_spans_per_tenant, self._cfg.max_queue_spans))
                t_byte_cap = max(est_bytes if span.is_root else 1, min(self._cfg.max_queued_bytes_per_tenant, self._cfg.max_queue_bytes))
                if not span.is_root:
                    if t_spans >= t_span_cap or (t_bytes + est_bytes) > t_byte_cap:
                        self._dropped_tenant_quota_total += 1
                        self._dropped_total += 1
                        return False
                else:
                    root_t_span_cap = min(self._cfg.max_queue_spans, t_span_cap + max(1, r_spans // 4))
                    root_t_byte_cap = min(self._cfg.max_queue_bytes, t_byte_cap + max(est_bytes, r_bytes // 4))
                    if t_spans >= root_t_span_cap or (t_bytes + est_bytes) > root_t_byte_cap:
                        self._dropped_tenant_quota_total += 1
                        self._dropped_total += 1
                        return False

                # Lazy worker startup guarded under self._cond.
                if self._worker is None:
                    lease: Optional[BackgroundLease] = None
                    if self._lifecycle is not None:
                        lease = self._lifecycle.try_acquire_background_lease(interruptible=True)
                        if lease is None:
                            self._stopping = True
                            self._dropped_shutdown_total += 1
                            self._dropped_total += 1
                            return False
                    try:
                        worker = self._thread_factory(
                            target=self._worker_loop,
                            args=(lease,),
                            name=f'veronica-otlp-{self._cfg.destination_id[:16]}',
                            daemon=True,
                        )
                        self._worker = worker
                        worker.start()
                    except BaseException:
                        self._worker = None
                        self._dropped_shutdown_total += 1
                        self._dropped_total += 1
                        lease_to_release = lease
                        return False

                self._queue.append(_QueuedItem(
                    span=span,
                    auth_request=bound_req,
                    extra_attrs=extra_attrs,
                    size_bytes=est_bytes,
                ))
                self._queue_bytes += est_bytes
                self._tenant_spans[tb] = t_spans + 1
                self._tenant_bytes[tb] = t_bytes + est_bytes
                self._enqueued_total += 1
                if len(self._queue) >= self._cfg.max_batch_spans:
                    self._cond.notify_all()
                return True
        except Exception:
            with self._cond:
                self._dropped_total += 1
            return False
        finally:
            # CRITICAL (P0-6): release lease OUTSIDE self._cond so synchronous finalizer cannot deadlock!
            if lease_to_release is not None:
                try:
                    lease_to_release.release()
                except Exception:
                    pass

    def flush(self, timeout_seconds: float = 1.0) -> bool:
        deadline = time.monotonic() + max(0.0, float(timeout_seconds))
        with self._cond:
            if not self._queue and self._worker is None:
                return True
            if self._worker is None:
                return not self._queue
            if threading.current_thread() is self._worker:
                return not self._queue
            self._flush_gen += 1
            target_gen = self._flush_gen
            self._flush_requested = True
            self._cond.notify_all()
            while self._flushed_gen < target_gen and self._worker is not None:
                rem = deadline - time.monotonic()
                if rem <= 0.0:
                    return False
                self._cond.wait(timeout=rem)
            return self._flushed_gen >= target_gen and not self._queue

    def close(self, timeout_seconds: float = 0.5) -> None:
        self._signal_drain()
        deadline = time.monotonic() + max(0.0, float(timeout_seconds))
        conn_to_abort: Optional[http.client.HTTPConnection] = None
        with self._cond:
            self._closed = True
            worker = self._worker
            conn_to_abort = self._active_conn
            self._cond.notify_all()
        if worker is not None and worker is not threading.current_thread():
            rem = max(0.0, deadline - time.monotonic())
            worker.join(timeout=rem)
            # If worker still stuck in an in-flight socket read past close deadline, abort active socket.
            is_alive_fn = getattr(worker, 'is_alive', None)
            if callable(is_alive_fn) and is_alive_fn():
                with self._cond:
                    conn_to_abort = self._active_conn
                self._abort_conn_unlocked(conn_to_abort)
                worker.join(timeout=0.1)

    def _pop_batch_locked(self) -> List[_QueuedItem]:
        batch: List[_QueuedItem] = []
        est_total = 0
        while self._queue and len(batch) < self._cfg.max_batch_spans:
            nxt = self._queue[0]
            if batch and (est_total + nxt.size_bytes) > self._cfg.max_batch_bytes:
                break
            item = self._queue.popleft()
            self._queue_bytes = max(0, self._queue_bytes - item.size_bytes)
            tb = item.span.tenant_bucket or 'default'
            rem_s = self._tenant_spans.get(tb, 1) - 1
            rem_b = max(0, self._tenant_bytes.get(tb, item.size_bytes) - item.size_bytes)
            if rem_s <= 0:
                self._tenant_spans.pop(tb, None)
                self._tenant_bytes.pop(tb, None)
            else:
                self._tenant_spans[tb] = rem_s
                self._tenant_bytes[tb] = rem_b
            batch.append(item)
            est_total += item.size_bytes
        return batch

    def _drop_remaining_queue_locked(self) -> None:
        n = len(self._queue)
        if n > 0:
            self._queue.clear()
            self._queue_bytes = 0
            self._tenant_spans.clear()
            self._tenant_bytes.clear()
            self._dropped_shutdown_total += n
            self._dropped_total += n

    def _resolve_dns_bounded(self, host: str, port: int, base_deadline: float) -> List[str]:
        """Resolve DNS with non-blocking concurrency cap & drain-interruptible Condition wait."""
        try:
            ipaddress.ip_address(host)
            return [host]
        except ValueError:
            pass

        if not self._dns_sem.acquire(blocking=False):
            raise OtlpEgressError('otlp-dns-busy')

        state: Dict[str, Any] = {'done': False, 'ips': [], 'err': None}

        def _probe() -> None:
            try:
                infos = self._resolver(host, port, type=socket.SOCK_STREAM)
                ips: List[str] = []
                for info in infos or ():
                    sockaddr = info[4]
                    if not sockaddr:
                        continue
                    ip_s = str(sockaddr[0]).split('%', 1)[0]
                    if ip_s not in ips:
                        ips.append(ip_s)
                state['ips'] = ips
            except BaseException as exc:
                state['err'] = exc
            finally:
                try:
                    self._dns_sem.release()
                except Exception:
                    pass
                with self._cond:
                    state['done'] = True
                    self._cond.notify_all()

        # Both Thread construction AND start() guarded so semaphore never leaks (P1-9).
        try:
            t = threading.Thread(target=_probe, name='veronica-otlp-dns', daemon=True)
            t.start()
        except BaseException as exc:
            try:
                self._dns_sem.release()
            except Exception:
                pass
            raise OtlpEgressError('otlp-dns-thread-start-failed') from exc

        with self._cond:
            while not state['done']:
                eff_deadline = base_deadline
                if self._drain_deadline is not None:
                    eff_deadline = min(eff_deadline, self._drain_deadline)
                rem = eff_deadline - time.monotonic()
                if rem <= 0.0:
                    raise OtlpEgressError('otlp-dns-timeout')
                self._cond.wait(timeout=rem)

        if state['err'] is not None:
            raise OtlpEgressError('otlp-dns-resolution-failed', type(state['err']).__name__)
        return list(state['ips'])

    def _check_breaker_can_send(self) -> Tuple[bool, bool]:
        now = time.monotonic()
        with self._cond:
            if self._cb_state == 'CLOSED':
                return True, False
            if self._cb_state == 'OPEN':
                if now >= self._cb_open_until:
                    self._cb_state = 'HALF_OPEN'
                    self._cb_half_open_in_flight = True
                    return True, True
                return False, False
            if not self._cb_half_open_in_flight:
                self._cb_half_open_in_flight = True
                return True, True
            return False, False

    def _release_half_open_probe_if_needed(self) -> None:
        with self._cond:
            if self._cb_state == 'HALF_OPEN':
                self._cb_half_open_in_flight = False

    def _breaker_record_success(self) -> None:
        with self._cond:
            self._cb_state = 'CLOSED'
            self._cb_consecutive_failures = 0
            self._cb_open_until = 0.0
            self._cb_half_open_in_flight = False

    def _breaker_record_failure(self, *, cooldown_override: Optional[float] = None) -> None:
        now = time.monotonic()
        with self._cond:
            self._cb_half_open_in_flight = False
            self._cb_consecutive_failures += 1
            if cooldown_override is not None:
                self._cb_state = 'OPEN'
                self._cb_open_until = now + cooldown_override
                return
            if self._cb_state == 'HALF_OPEN' or self._cb_consecutive_failures >= self._cfg.breaker_failure_threshold:
                # Cap exponent BEFORE computing power (P1-9).
                exp = min(10, max(0, self._cb_consecutive_failures - self._cfg.breaker_failure_threshold))
                backoff = min(self._cfg.breaker_max_backoff_seconds, self._cfg.breaker_base_backoff_seconds * (2 ** exp))
                jitter = backoff * random.uniform(0.0, 0.25)
                self._cb_state = 'OPEN'
                self._cb_open_until = now + backoff + jitter

    def _get_drain_deadline(self) -> Optional[float]:
        with self._cond:
            return self._drain_deadline

    def _authorizer_epoch(self, *, deadline_monotonic: Optional[float] = None) -> Tuple[bool, Any]:
        return read_revocation_version_bounded(
            self._authorizer,
            sem=self._auth_sem,
            timeout_seconds=self._cfg.auth_timeout_seconds,
            deadline_monotonic=deadline_monotonic,
            abort_event=self._drain_abort_event,
            deadline_getter=self._get_drain_deadline,
        )

    def _filter_authorized_items_with_meta(
        self,
        items: Sequence[_QueuedItem],
        *,
        mark_revoked: bool = True,
        deadline_monotonic: Optional[float] = None,
    ) -> Tuple[List[_QueuedItem], Optional[float], Any]:
        """Re-validate EVERY item's full sink binding, earliest expiry, and revocation epoch (P0-3 / P1-02 / P1-05)."""
        current_items = list(items)
        with self._cond:
            eff_dl = self._drain_deadline
        if deadline_monotonic is not None:
            eff_dl = deadline_monotonic if eff_dl is None else min(eff_dl, deadline_monotonic)

        for _attempt in range(3):
            epoch_ok_before, epoch_before = self._authorizer_epoch(deadline_monotonic=eff_dl)
            if not epoch_ok_before:
                # Fail-closed when reading revocation_version raises, blocks, or times out (P1-05).
                if current_items:
                    with self._cond:
                        self._auth_denied_total += len(current_items)
                        if mark_revoked:
                            self._dropped_auth_revoked_total += len(current_items)
                        self._dropped_total += len(current_items)
                return [], None, None
            allowed: List[_QueuedItem] = []
            denied_count = 0
            earliest_exp: Optional[float] = None
            for item in current_items:
                try:
                    bound = verify_and_rebind_auth_request(
                        item.span,
                        item.auth_request,
                        expected_destination_id=self._cfg.destination_id,
                        expected_profile=self._cfg.profile,
                        expected_policy_version=self._cfg.policy_version,
                        destination_is_local_or_private=self._cfg.egress_policy.is_local_or_private_only,
                        extra_attr_keys=tuple(k for k, _ in item.extra_attrs),
                        resource_attr_keys=self._resource_attr_keys,
                    )
                    if bound is None:
                        ok = False
                        dec_exp = None
                    else:
                        dec = authorize_export_bounded(
                            self._authorizer,
                            bound,
                            sem=self._auth_sem,
                            timeout_seconds=self._cfg.auth_timeout_seconds,
                            deadline_monotonic=eff_dl,
                            abort_event=self._drain_abort_event,
                            deadline_getter=self._get_drain_deadline,
                        )
                        ok = dec.is_currently_valid(
                            expected_policy_version=self._cfg.policy_version,
                            expected_source_id=bound.source_id,
                            expected_tenant_id=bound.tenant_id,
                        )
                        dec_exp = dec.expires_at_monotonic
                        if dec_exp is not None and (
                            isinstance(dec_exp, bool)
                            or not isinstance(dec_exp, (int, float))
                            or not math.isfinite(float(dec_exp))
                        ):
                            ok = False
                            dec_exp = None
                except Exception:
                    ok = False
                    dec_exp = None
                if ok:
                    allowed.append(item)
                    if dec_exp is not None:
                        earliest_exp = dec_exp if earliest_exp is None else min(earliest_exp, dec_exp)
                else:
                    denied_count += 1
            if denied_count:
                with self._cond:
                    self._auth_denied_total += denied_count
                    if mark_revoked:
                        self._dropped_auth_revoked_total += denied_count
                    self._dropped_total += denied_count
            if not allowed:
                return [], None, None
            # Verify neither earliest TTL expired nor revocation epoch advanced during batch check (P0-3).
            epoch_ok_after, epoch_after = self._authorizer_epoch(deadline_monotonic=eff_dl)
            if not epoch_ok_after:
                with self._cond:
                    self._auth_denied_total += len(allowed)
                    if mark_revoked:
                        self._dropped_auth_revoked_total += len(allowed)
                    self._dropped_total += len(allowed)
                return [], None, None
            expired_mid_loop = (earliest_exp is not None and time.monotonic() >= earliest_exp)
            epoch_changed = (epoch_before is not None and epoch_after != epoch_before)
            if not expired_mid_loop and not epoch_changed:
                return allowed, earliest_exp, epoch_after
            current_items = allowed
        # Still expiring/changing after bounded retries -> fail-closed drop remaining items.
        if current_items:
            with self._cond:
                self._auth_denied_total += len(current_items)
                if mark_revoked:
                    self._dropped_auth_revoked_total += len(current_items)
                self._dropped_total += len(current_items)
        return [], None, None

    def _filter_authorized_items(
        self,
        items: Sequence[_QueuedItem],
        *,
        mark_revoked: bool = True,
    ) -> List[_QueuedItem]:
        allowed, _exp, _ep = self._filter_authorized_items_with_meta(items, mark_revoked=mark_revoked)
        return allowed

    def _encode_batch_payload(self, items: Sequence[_QueuedItem]) -> Tuple[bytes, int, int]:
        pairs = [(it.span, it.extra_attrs) for it in items]
        req_dict, encoded_count, skipped_count = encode_otlp_trace_request_with_counts(
            pairs,
            resource_attributes=self._resource_attrs,
        )
        if skipped_count > 0:
            with self._cond:
                self._dropped_total += skipped_count
        if encoded_count <= 0:
            return b'', 0, skipped_count
        return serialize_otlp_payload(req_dict), encoded_count, skipped_count

    def _send_batch_recursive(self, items: List[_QueuedItem], *, split_depth: int = 0) -> None:
        if not items:
            return
        # 1. Pre-encode mixed-batch per-source authorization filter.
        authorized = self._filter_authorized_items(items, mark_revoked=True)
        if not authorized:
            return

        # 2. Encode payload & enforce byte ceiling BEFORE acquiring breaker / running DNS (P0-3).
        payload_bytes, encoded_count, _skipped = self._encode_batch_payload(authorized)
        if encoded_count <= 0:
            return
        if len(payload_bytes) > self._cfg.max_batch_bytes:
            if len(authorized) > 1 and split_depth < 4:
                mid = len(authorized) // 2
                self._send_batch_recursive(authorized[:mid], split_depth=split_depth + 1)
                self._send_batch_recursive(authorized[mid:], split_depth=split_depth + 1)
            else:
                with self._cond:
                    self._dropped_oversized_total += encoded_count
                    self._dropped_total += encoded_count
            return

        # 3. Circuit breaker gate.
        can_send, _is_probe = self._check_breaker_can_send()
        if not can_send:
            with self._cond:
                self._dropped_circuit_open_total += encoded_count
                self._dropped_total += encoded_count
            return

        # 4. Single bounded DNS resolution (interruptible by _signal_drain) returning all validated targets (P2-13).
        _scheme, host, port, _path = self._cfg.egress_policy.parse_and_validate_url(self._cfg.endpoint)
        dns_deadline = time.monotonic() + self._cfg.egress_policy.connect_timeout_seconds
        try:
            ips = self._resolve_dns_bounded(host, port, dns_deadline)
            targets = self._cfg.egress_policy.resolve_all_with_ips(self._cfg.endpoint, ips, max_candidates=4)
        except OtlpEgressError as exc:
            with self._cond:
                if exc.code in ('otlp-dns-timeout', 'otlp-dns-busy'):
                    self._export_timeouts_total += 1
                self._export_failures_total += 1
                self._dropped_total += encoded_count
            self._breaker_record_failure()
            return

        # 5. Prepare headers and compute absolute HTTP deadline BEFORE final pre-dial auth check (P0-3/P1-8).
        base_http_deadline = time.monotonic() + self._cfg.egress_policy.read_timeout_seconds
        with self._cond:
            if self._drain_deadline is not None:
                rem = self._drain_deadline - time.monotonic()
                if rem <= 0.02:
                    self._dropped_shutdown_total += encoded_count
                    self._dropped_total += encoded_count
                    if self._cb_state == 'HALF_OPEN':
                        self._cb_half_open_in_flight = False
                    return
                http_deadline = min(base_http_deadline, self._drain_deadline)
            else:
                http_deadline = base_http_deadline
        headers = self._build_request_headers()

        # 6. FINAL Post-DNS / Post-Encode / Pre-Dial authorization check right at socket boundary (P0-3 / P1-02).
        final_auth, pre_dial_earliest_exp, pre_dial_epoch = self._filter_authorized_items_with_meta(
            authorized,
            mark_revoked=True,
            deadline_monotonic=http_deadline,
        )
        if not final_auth:
            self._release_half_open_probe_if_needed()
            return
        if len(final_auth) < len(authorized):
            # Partial mixed-batch revocation: rebuild payload strictly for surviving items & verify one last time!
            payload_bytes, encoded_count, _ = self._encode_batch_payload(final_auth)
            if encoded_count <= 0:
                self._release_half_open_probe_if_needed()
                return
            surviving, pre_dial_earliest_exp, pre_dial_epoch = self._filter_authorized_items_with_meta(
                final_auth,
                mark_revoked=True,
                deadline_monotonic=http_deadline,
            )
            if len(surviving) != len(final_auth):
                # Concurrent second revocation while rebuilding -> abort safely with zero bytes sent.
                if surviving:
                    with self._cond:
                        self._dropped_auth_revoked_total += len(surviving)
                        self._auth_denied_total += len(surviving)
                        self._dropped_total += len(surviving)
                self._release_half_open_probe_if_needed()
                return
            authorized = surviving

        # Clamp effective request deadline by earliest authorization expiry while keeping transport deadline distinct (P1-02 / P1-C).
        transport_deadline = http_deadline
        if pre_dial_earliest_exp is not None:
            if pre_dial_earliest_exp <= time.monotonic():
                with self._cond:
                    self._dropped_auth_revoked_total += len(authorized)
                    self._auth_denied_total += len(authorized)
                    self._dropped_total += len(authorized)
                self._release_half_open_probe_if_needed()
                return
            http_deadline = min(transport_deadline, pre_dial_earliest_exp)

        def _on_conn_open(conn: http.client.HTTPConnection) -> None:
            timer_to_start: Optional[threading.Timer] = None
            old_timer: Optional[threading.Timer] = None
            abort_now = False
            with self._cond:
                self._active_conn = conn
                eff_abort_dl = http_deadline
                if self._stopping and self._drain_deadline is not None:
                    eff_abort_dl = min(eff_abort_dl, self._drain_deadline)
                self._active_conn_deadline = eff_abort_dl
                rem_d = eff_abort_dl - time.monotonic()
                if rem_d <= 0.0:
                    abort_now = True
                else:
                    old_timer = self._drain_abort_timer
                    # Always arm an absolute deadline abort timer covering connect, TLS, headers, and body (P1-8).
                    t = threading.Timer(max(0.01, rem_d), self._abort_active_conn_if_expired, args=(conn,))
                    t.daemon = True
                    self._drain_abort_timer = t
                    timer_to_start = t
            if old_timer is not None:
                try:
                    old_timer.cancel()
                except Exception:
                    pass
            if abort_now:
                self._abort_conn_unlocked(conn)
            elif timer_to_start is not None:
                try:
                    timer_to_start.start()
                except Exception:
                    pass

        def _on_conn_close(conn: http.client.HTTPConnection) -> None:
            timer_to_cancel: Optional[threading.Timer] = None
            with self._cond:
                if self._active_conn is conn:
                    self._active_conn = None
                    self._active_conn_deadline = None
                if self._drain_abort_timer is not None:
                    timer_to_cancel = self._drain_abort_timer
                    self._drain_abort_timer = None
            if timer_to_cancel is not None:
                try:
                    timer_to_cancel.cancel()
                except Exception:
                    pass

        # Start drain-watchdog abort & post-TLS / pre-write authorization check across validated IPs (P1-02 / P2-13).
        status = 0
        resp_headers: Dict[str, str] = {}
        resp_body = b''
        last_transport_exc: Optional[BaseException] = None
        for idx, target in enumerate(targets):
            bytes_dispatched = False

            def _verify_auth_before_write() -> None:
                nonlocal bytes_dispatched
                post_auth, post_exp, post_epoch = self._filter_authorized_items_with_meta(
                    authorized,
                    mark_revoked=True,
                    deadline_monotonic=http_deadline,
                )
                expired_now = (post_exp is not None and time.monotonic() >= post_exp)
                epoch_changed = (pre_dial_epoch is not None and post_epoch != pre_dial_epoch)
                if len(post_auth) != len(authorized) or expired_now or epoch_changed:
                    surviving_after = post_auth if (not expired_now and not epoch_changed) else []
                    if surviving_after != post_auth:
                        with self._cond:
                            self._dropped_auth_revoked_total += len(post_auth)
                            self._auth_denied_total += len(post_auth)
                            self._dropped_total += len(post_auth)
                    raise _OtlpAuthRevokedBeforeWrite(surviving_after)
                bytes_dispatched = True

            try:
                status, resp_headers, resp_body = self._http_client.request_resolved_bytes(
                    'POST',
                    target,
                    body=payload_bytes,
                    headers=headers,
                    timeout=max(0.05, http_deadline - time.monotonic()),
                    deadline_monotonic=http_deadline,
                    on_conn_open=_on_conn_open,
                    on_conn_close=_on_conn_close,
                    before_send=_verify_auth_before_write,
                )
                last_transport_exc = None
                break
            except _OtlpAuthRevokedBeforeWrite as rev_exc:
                # Zero HTTP bytes written; release probe without tripping network circuit breaker (P1-02).
                self._release_half_open_probe_if_needed()
                if rev_exc.surviving and split_depth < 4 and (http_deadline - time.monotonic()) > 0.05:
                    self._send_batch_recursive(rev_exc.surviving, split_depth=split_depth + 1)
                elif rev_exc.surviving:
                    with self._cond:
                        self._dropped_auth_revoked_total += len(rev_exc.surviving)
                        self._auth_denied_total += len(rev_exc.surviving)
                        self._dropped_total += len(rev_exc.surviving)
                return
            except (SandboxEgressError, OSError, TimeoutError) as exc:
                now_err = time.monotonic()
                # Distinguish pre-write auth expiry and shutdown drain from network failures (P1-C):
                # if auth TTL expired before a single HTTP byte was written, drop as auth_revoked without
                # tripping the network circuit breaker or incrementing export_timeouts_total.
                if not bytes_dispatched and pre_dial_earliest_exp is not None and now_err >= pre_dial_earliest_exp:
                    with self._cond:
                        self._dropped_auth_revoked_total += encoded_count
                        self._auth_denied_total += encoded_count
                        self._dropped_total += encoded_count
                    self._release_half_open_probe_if_needed()
                    return
                with self._cond:
                    stopping_now = self._stopping
                    drain_dl_now = self._drain_deadline
                if not bytes_dispatched and stopping_now and drain_dl_now is not None and now_err >= drain_dl_now:
                    with self._cond:
                        self._dropped_shutdown_total += encoded_count
                        self._dropped_total += encoded_count
                    self._release_half_open_probe_if_needed()
                    return
                last_transport_exc = exc
                if (
                    not bytes_dispatched
                    and not stopping_now
                    and (idx + 1) < len(targets)
                    and (http_deadline - now_err) > 0.05
                ):
                    # Pre-write connect failure (e.g. unreachable IPv6) -> try next validated IP (P2-13).
                    continue
                break
            except Exception as exc:
                last_transport_exc = exc
                break

        if last_transport_exc is not None:
            with self._cond:
                if isinstance(last_transport_exc, TimeoutError):
                    self._export_timeouts_total += 1
                self._export_failures_total += 1
                self._dropped_total += encoded_count
            self._breaker_record_failure()
            return

        # 7. Classify HTTP response rigorously (P1-9 / P1-11).
        if 200 <= status < 300:
            rejected, _msg, valid_resp = parse_otlp_partial_success_strict(resp_body)
            if not valid_resp:
                with self._cond:
                    self._export_failures_total += 1
                    self._dropped_total += encoded_count
                self._breaker_record_failure()
                return
            rejected_clamped = min(rejected, encoded_count)
            accepted = encoded_count - rejected_clamped
            with self._cond:
                self._exported_total += accepted
                if rejected_clamped > 0:
                    self._partial_rejected_total += rejected_clamped
                    self._dropped_total += rejected_clamped
            self._breaker_record_success()
            return

        if status == 413 and split_depth < 4 and len(authorized) > 1:
            self._release_half_open_probe_if_needed()
            mid = len(authorized) // 2
            self._send_batch_recursive(authorized[:mid], split_depth=split_depth + 1)
            self._send_batch_recursive(authorized[mid:], split_depth=split_depth + 1)
            return

        if status == 413:
            with self._cond:
                self._dropped_oversized_total += encoded_count
                self._dropped_total += encoded_count
            self._release_half_open_probe_if_needed()
            return

        if status in (401, 403):
            with self._cond:
                self._export_auth_errors_total += 1
                self._export_failures_total += 1
                self._dropped_total += encoded_count
            self._breaker_record_failure(cooldown_override=self._cfg.breaker_auth_cooldown_seconds)
            return

        if status == 429:
            retry_after = _parse_retry_after_seconds(
                resp_headers.get('retry-after', ''),
                default_seconds=self._cfg.breaker_base_backoff_seconds,
                max_seconds=self._cfg.max_retry_after_seconds,
            )
            with self._cond:
                self._export_failures_total += 1
                self._dropped_total += encoded_count
            self._breaker_record_failure(cooldown_override=retry_after)
            return

        if 400 <= status < 500:
            with self._cond:
                self._export_rejected_4xx_total += encoded_count
                self._dropped_total += encoded_count
            self._release_half_open_probe_if_needed()
            return

        # 5xx server error -> backoff & breaker.
        with self._cond:
            self._export_failures_total += 1
            self._dropped_total += encoded_count
        self._breaker_record_failure()

    def _worker_loop(self, lease: Optional[BackgroundLease]) -> None:
        try:
            while True:
                batch: List[_QueuedItem] = []
                target_flush_gen = 0
                with self._cond:
                    while (
                        not self._stopping
                        and not self._flush_requested
                        and len(self._queue) < self._cfg.max_batch_spans
                    ):
                        if self._queue:
                            self._cond.wait(timeout=self._cfg.flush_interval_seconds)
                            break
                        self._cond.wait(timeout=self._cfg.flush_interval_seconds)

                    if self._stopping:
                        if self._drain_deadline is not None and time.monotonic() >= self._drain_deadline:
                            self._drop_remaining_queue_locked()
                            break
                        if not self._queue:
                            break
                        batch = self._pop_batch_locked()
                    else:
                        if self._flush_requested:
                            target_flush_gen = self._flush_gen
                        if self._queue:
                            batch = self._pop_batch_locked()
                        elif self._flush_requested:
                            self._flushed_gen = max(self._flushed_gen, target_flush_gen)
                            self._flush_requested = False
                            self._cond.notify_all()
                            continue

                if batch:
                    # Hard per-batch exception boundary prevents worker death or stuck HALF_OPEN probe (P1-9).
                    try:
                        self._send_batch_recursive(batch)
                    except BaseException:
                        with self._cond:
                            self._export_failures_total += 1
                            self._dropped_total += len(batch)
                            if self._cb_state == 'HALF_OPEN':
                                self._cb_half_open_in_flight = False

                with self._cond:
                    if target_flush_gen and not self._queue:
                        self._flushed_gen = max(self._flushed_gen, target_flush_gen)
                        if self._flushed_gen >= self._flush_gen:
                            self._flush_requested = False
                        self._cond.notify_all()
                    if self._stopping:
                        if not self._queue or (
                            self._drain_deadline is not None and time.monotonic() >= self._drain_deadline
                        ):
                            self._drop_remaining_queue_locked()
                            break
        finally:
            with self._cond:
                self._worker = None
                self._active_conn = None
                self._active_conn_deadline = None
                if self._cb_state == 'HALF_OPEN':
                    self._cb_half_open_in_flight = False
                # Only mark flushed when queue is truly empty (never return false-positive flush, P1-9).
                if not self._queue:
                    self._flushed_gen = self._flush_gen
                self._flush_requested = False
                self._cond.notify_all()
            # Release BackgroundLease strictly OUTSIDE self._cond (P0-6).
            if lease is not None:
                try:
                    lease.release()
                except Exception:
                    pass

    def stats(self) -> Dict[str, int]:
        with self._cond:
            return {
                'spans_enqueued_total': self._enqueued_total,
                'spans_exported_total': self._exported_total,
                'spans_dropped_total': self._dropped_total,
                'dropped_queue_full_total': self._dropped_queue_full_total,
                'dropped_tenant_quota_total': self._dropped_tenant_quota_total,
                'dropped_oversized_total': self._dropped_oversized_total,
                'dropped_shutdown_total': self._dropped_shutdown_total,
                'dropped_circuit_open_total': self._dropped_circuit_open_total,
                'dropped_auth_revoked_total': self._dropped_auth_revoked_total,
                'export_failures_total': self._export_failures_total,
                'export_rejected_4xx_total': self._export_rejected_4xx_total,
                'export_auth_errors_total': self._export_auth_errors_total,
                'export_timeouts_total': self._export_timeouts_total,
                'auth_denied_total': self._auth_denied_total,
                'partial_rejected_total': self._partial_rejected_total,
                'queue_bytes': self._queue_bytes,
                'circuit_open': 1 if self._cb_state == 'OPEN' else 0,
                'authorizer_configured': 0 if type(self._authorizer) is DenyAllExportAuthorizer else 1,
            }


def _env_truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_extra_headers_env(raw: str) -> Tuple[Tuple[str, _RedactedSecret], ...]:
    s = raw.strip()
    if not s:
        return ()
    pairs: List[Tuple[str, str]] = []
    for pair in s.split(','):
        part = pair.strip()
        if not part:
            continue
        if '=' not in part:
            raise ValueError('otlp-invalid-extra-header')
        k, v = part.split('=', 1)
        pairs.append((k.strip(), v.strip()))
    return _validate_extra_headers(pairs)


def _parse_csv_allowlist_env(name: str) -> FrozenSet[str]:
    raw = os.environ.get(name, '').strip()
    if not raw:
        return frozenset()
    return frozenset(part.strip() for part in raw.split(',') if part.strip())


def build_telemetry_pipeline_from_env(
    *,
    lifecycle: Optional[RuntimeLifecycleManager] = None,
    authorizer: Optional[TelemetryExportAuthorizer] = None,
    known_safe_models: FrozenSet[str] = frozenset(),
    known_safe_offerings: FrozenSet[str] = frozenset(),
    known_safe_providers: FrozenSet[str] = frozenset(),
) -> TelemetryPipeline:
    """Composition helper constructing a disabled-by-default or governed OTLP `TelemetryPipeline` from env.

    Security invariants (P0-1 / P1-10 / P2-03):
    - NEVER rewrites ordinary runtime `source_prefix` (`runtime:`) into a synthetic prototype prefix
      and NEVER auto-mints BP03R2 governance refs for normal business runs.
    - NEVER inherits Langfuse API keys unless `VERONICA_OTLP_PROJECTION` is `langfuse_v3` or `langfuse_v4`,
      and NEVER mixes half of an explicit `VERONICA_OTLP_BASIC_*` pair with `VERONICA_LANGFUSE_*`.
    - `PrototypeDeploymentExportAuthorizer` enforces BOTH synthetic source prefix AND private/loopback
      destination; ordinary runtime business traffic always requires injecting an authoritative BP03R2
      export authorizer.
    """
    if not _env_truthy('VERONICA_OTLP_EXPORT_ENABLED', False):
        return TelemetryPipeline(config=TelemetryConfig(enabled=False), sink=NoopTelemetrySink())

    endpoint = os.environ.get('VERONICA_OTLP_ENDPOINT', '').strip()
    if not endpoint:
        raise ValueError('otlp-endpoint-required-when-enabled')

    parsed = urlparse.urlsplit(endpoint)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or '').strip().lower()
    port = parsed.port or (443 if scheme == 'https' else 80)
    path = parsed.path or '/'

    profile = os.environ.get('VERONICA_OTLP_PROFILE', 'prod_zero_pii').strip() or 'prod_zero_pii'
    projection = (os.environ.get('VERONICA_OTLP_PROJECTION', 'standard').strip() or 'standard').lower()
    destination_id = os.environ.get('VERONICA_OTLP_DESTINATION_ID', 'otlp_default').strip() or 'otlp_default'
    policy_version = os.environ.get('VERONICA_OTLP_POLICY_VERSION', 'v1').strip() or 'v1'

    allow_insecure_http = _env_truthy('VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP', False)
    raw_cidrs = os.environ.get('VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS', '').strip()
    cidrs: List[str] = [c.strip() for c in raw_cidrs.split(',') if c.strip()]
    if _env_truthy('VERONICA_OTLP_ALLOW_LOOPBACK', False):
        for lc in ('127.0.0.1/32', '::1/128'):
            if lc not in cidrs:
                cidrs.append(lc)

    egress = OtlpEgressPolicy(
        allowed_host=host,
        allowed_port=port,
        allowed_path=path,
        allow_insecure_local_http=allow_insecure_http,
        allowed_private_cidrs=tuple(cidrs),
        allow_public_https=_env_truthy('VERONICA_OTLP_ALLOW_PUBLIC_HTTPS', scheme == 'https' and not cidrs),
    )

    # Atomic credential pair selection (P1-10 / P2-03): never mix explicit OTLP Basic Auth with Langfuse keys.
    explicit_user = os.environ.get('VERONICA_OTLP_BASIC_USER', '').strip()
    explicit_pass = os.environ.get('VERONICA_OTLP_BASIC_PASSWORD', '').strip()
    is_lf = is_langfuse_projection(projection)
    if explicit_user or explicit_pass:
        basic_user, basic_pass = explicit_user, explicit_pass
    elif is_lf:
        basic_user = os.environ.get('VERONICA_LANGFUSE_PUBLIC_KEY', '').strip()
        basic_pass = os.environ.get('VERONICA_LANGFUSE_SECRET_KEY', '').strip()
    else:
        basic_user, basic_pass = '', ''
    bearer = os.environ.get('VERONICA_OTLP_BEARER_TOKEN', '').strip()
    raw_lf_ver = os.environ.get('VERONICA_LANGFUSE_INGESTION_VERSION', '').strip()
    eff_lf_ver = (raw_lf_ver or ('4' if projection == 'langfuse_v4' else '')) if is_lf else ''

    sink_cfg = OtlpHttpSinkConfig(
        endpoint=endpoint,
        destination_id=destination_id,
        egress_policy=egress,
        service_name=os.environ.get('VERONICA_OTLP_SERVICE_NAME', 'veronica-runtime').strip() or 'veronica-runtime',
        environment=os.environ.get('VERONICA_OTLP_ENVIRONMENT', 'development').strip() or 'development',
        profile=profile,
        policy_version=policy_version,
        projection=projection,
        basic_user=_RedactedSecret(basic_user) if basic_user else None,
        basic_password=_RedactedSecret(basic_pass) if basic_pass else None,
        bearer_token=_RedactedSecret(bearer) if bearer else None,
        extra_headers=_parse_extra_headers_env(os.environ.get('VERONICA_OTLP_EXTRA_HEADERS', '')),
        langfuse_ingestion_version=eff_lf_ver,
        allow_remote_dev_whitebox=_env_truthy('VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX', False),
    )

    eff_authorizer: TelemetryExportAuthorizer
    if authorizer is not None:
        eff_authorizer = authorizer
    elif _env_truthy('VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN', False) and egress.is_local_or_private_only:
        eff_authorizer = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=(destination_id,),
            policy_version=policy_version,
            local_dev_prototype_opt_in=True,
            allow_dev_whitebox=(profile == 'dev_whitebox'),
        )
    else:
        eff_authorizer = DenyAllExportAuthorizer()

    eff_safe_models = frozenset(known_safe_models) | _parse_csv_allowlist_env('VERONICA_OTLP_KNOWN_SAFE_MODELS')
    eff_safe_offerings = frozenset(known_safe_offerings) | _parse_csv_allowlist_env('VERONICA_OTLP_KNOWN_SAFE_OFFERINGS')
    eff_safe_providers = frozenset(known_safe_providers) | _parse_csv_allowlist_env('VERONICA_OTLP_KNOWN_SAFE_PROVIDERS')

    sink = OtlpHttpJsonSink(sink_cfg, authorizer=eff_authorizer, lifecycle=lifecycle)
    tcfg = TelemetryConfig(
        enabled=True,
        profile=profile,
        service_name=sink_cfg.service_name,
        environment=sink_cfg.environment,
        policy_version=policy_version,
        known_safe_models=eff_safe_models,
        known_safe_offerings=eff_safe_offerings,
        known_safe_providers=eff_safe_providers,
    )
    # Ordinary runtime runs ALWAYS keep `runtime:` source_prefix & require real governance refs (P0-1).
    return TelemetryPipeline(
        config=tcfg,
        sink=sink,
        authorizer=eff_authorizer,
        default_export_eligibility_ref='',
        default_handling_decision_ref='',
        default_operation_auth_ref='',
        source_prefix='runtime:',
    )
