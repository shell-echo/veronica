"""Vendor-neutral telemetry sink ports and isolated composite fan-out.

Contract invariants for every `TelemetrySinkPort`:
1. `emit(span, auth_request=...)` MUST be strictly non-blocking O(1) in-memory only
   (never performs DNS, disk, or network I/O on caller thread) and MUST isolate internal errors.
2. `flush(timeout_seconds=...)` MUST honor a single monotonic deadline and never raise.
3. `close(timeout_seconds=...)` MUST be idempotent, honor monotonic deadline, and never self-join.
4. `stats()` MUST return zero-cardinality operational counters only (zero PII).
5. `CompositeTelemetrySink` isolates each child sink independently: each child owns its own
   authorizer, queue, breaker, and lifecycle.
"""

from __future__ import annotations

from collections import deque
from dataclasses import replace as dataclass_replace
import threading
import time
from typing import Deque, Dict, List, Optional, Protocol, Sequence, Tuple, runtime_checkable

from veronica.telemetry.model import TelemetrySpan
from veronica.telemetry.policy import (
    DenyAllExportAuthorizer,
    ExportAuthRequest,
    TelemetryExportAuthorizer,
    authorize_export_bounded,
    verify_and_rebind_auth_request,
)


@runtime_checkable
class TelemetrySinkPort(Protocol):
    """Non-blocking, fail-open telemetry sink interface."""

    @property
    def destination_id(self) -> str:
        ...

    def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
        ...

    def flush(self, timeout_seconds: float = 1.0) -> bool:
        ...

    def close(self, timeout_seconds: float = 0.5) -> None:
        ...

    def stats(self) -> Dict[str, int]:
        ...


class NoopTelemetrySink:
    """Zero-overhead sink used when telemetry is disabled."""

    destination_id: str = 'noop'

    def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
        return False

    def flush(self, timeout_seconds: float = 1.0) -> bool:
        return True

    def close(self, timeout_seconds: float = 0.5) -> None:
        return None

    def stats(self) -> Dict[str, int]:
        return {
            'spans_enqueued_total': 0,
            'spans_exported_total': 0,
            'spans_dropped_total': 0,
            'dropped_queue_full_total': 0,
            'dropped_tenant_quota_total': 0,
            'dropped_oversized_total': 0,
            'dropped_shutdown_total': 0,
            'dropped_circuit_open_total': 0,
            'dropped_auth_revoked_total': 0,
            'export_failures_total': 0,
            'export_rejected_4xx_total': 0,
            'export_auth_errors_total': 0,
            'export_timeouts_total': 0,
            'auth_denied_total': 0,
            'partial_rejected_total': 0,
            'queue_bytes': 0,
            'circuit_open': 0,
            'authorizer_configured': 0,
        }


class InMemoryTelemetrySink:
    """Thread-safe bounded in-memory sink for tests and local inspection."""

    def __init__(
        self,
        *,
        destination_id: str = 'in_memory',
        max_spans: int = 4096,
        authorizer: Optional[TelemetryExportAuthorizer] = None,
        policy_version: str = 'v1',
        auth_timeout_seconds: float = 0.05,
    ) -> None:
        self._destination_id = destination_id
        self._max_spans = max(1, int(max_spans))
        self._authorizer = authorizer
        self._policy_version = policy_version
        self._auth_timeout_seconds = max(0.005, float(auth_timeout_seconds))
        self._auth_sem = threading.Semaphore(1)
        self._lock = threading.Lock()
        self._spans: Deque[TelemetrySpan] = deque()
        self._closed = False
        self._exported = 0
        self._dropped = 0
        self._dropped_queue_full = 0
        self._dropped_shutdown = 0
        self._auth_denied = 0

    is_local_or_private_only: bool = True

    @property
    def destination_id(self) -> str:
        return self._destination_id

    def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
        try:
            if self._authorizer is not None:
                bound_req = verify_and_rebind_auth_request(
                    span,
                    auth_request,
                    expected_destination_id=self._destination_id,
                    expected_policy_version=self._policy_version,
                    destination_is_local_or_private=True,
                )
                if bound_req is None:
                    with self._lock:
                        self._auth_denied += 1
                        self._dropped += 1
                    return False
                dec = authorize_export_bounded(
                    self._authorizer,
                    bound_req,
                    sem=self._auth_sem,
                    timeout_seconds=self._auth_timeout_seconds,
                )
                if not dec.is_currently_valid(
                    expected_policy_version=self._policy_version,
                    expected_source_id=bound_req.source_id,
                    expected_tenant_id=bound_req.tenant_id,
                ):
                    with self._lock:
                        self._auth_denied += 1
                        self._dropped += 1
                    return False
            with self._lock:
                if self._closed:
                    self._dropped_shutdown += 1
                    self._dropped += 1
                    return False
                if len(self._spans) >= self._max_spans:
                    self._dropped_queue_full += 1
                    self._dropped += 1
                    return False
                self._spans.append(span)
                self._exported += 1
                return True
        except Exception:
            with self._lock:
                self._dropped += 1
            return False

    def snapshot(self) -> List[TelemetrySpan]:
        with self._lock:
            return list(self._spans)

    def clear(self) -> None:
        with self._lock:
            self._spans.clear()

    def flush(self, timeout_seconds: float = 1.0) -> bool:
        return True

    def close(self, timeout_seconds: float = 0.5) -> None:
        with self._lock:
            self._closed = True

    def stats(self) -> Dict[str, int]:
        base = NoopTelemetrySink().stats()
        with self._lock:
            qbytes = sum(s.estimated_bytes() for s in self._spans)
            base['spans_enqueued_total'] = self._exported
            base['spans_exported_total'] = self._exported
            base['spans_dropped_total'] = self._dropped
            base['dropped_queue_full_total'] = self._dropped_queue_full
            base['dropped_shutdown_total'] = self._dropped_shutdown
            base['auth_denied_total'] = self._auth_denied
            base['queue_bytes'] = qbytes
            base['authorizer_configured'] = (
                0
                if (self._authorizer is None or type(self._authorizer) is DenyAllExportAuthorizer)
                else 1
            )
            return base


class CompositeTelemetrySink:
    """Fan-out sink giving every child sink independent authorization, queueing, and failure isolation."""

    def __init__(self, sinks: Sequence[TelemetrySinkPort], *, destination_id: str = 'composite') -> None:
        self._sinks: Tuple[TelemetrySinkPort, ...] = tuple(sinks)
        self._destination_id = destination_id

    @property
    def destination_id(self) -> str:
        return self._destination_id

    def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
        any_ok = False
        for sink in self._sinks:
            try:
                per_sink_req = dataclass_replace(
                    auth_request,
                    destination_id=sink.destination_id,
                    destination_is_local_or_private=bool(getattr(sink, 'is_local_or_private_only', False)),
                )
                if sink.emit(span, auth_request=per_sink_req):
                    any_ok = True
            except Exception:
                continue
        return any_ok

    def flush(self, timeout_seconds: float = 1.0) -> bool:
        deadline = time.monotonic() + max(0.0, float(timeout_seconds))
        all_ok = True
        for sink in self._sinks:
            rem = max(0.0, deadline - time.monotonic())
            try:
                if not sink.flush(timeout_seconds=rem):
                    all_ok = False
            except Exception:
                all_ok = False
        return all_ok

    def close(self, timeout_seconds: float = 0.5) -> None:
        deadline = time.monotonic() + max(0.0, float(timeout_seconds))
        for sink in self._sinks:
            rem = max(0.0, deadline - time.monotonic())
            try:
                sink.close(timeout_seconds=rem)
            except Exception:
                continue

    def stats(self) -> Dict[str, int]:
        agg = NoopTelemetrySink().stats()
        max_keys = frozenset(('circuit_open', 'authorizer_configured'))
        for sink in self._sinks:
            try:
                st = sink.stats()
            except Exception:
                continue
            for k, v in st.items():
                try:
                    iv = int(v)
                except (TypeError, ValueError):
                    continue
                if k in max_keys:
                    agg[k] = max(agg.get(k, 0), iv)
                else:
                    agg[k] = agg.get(k, 0) + iv
        return agg
