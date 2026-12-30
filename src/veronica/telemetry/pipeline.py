"""Core vendor-neutral `TelemetryPipeline` orchestrating runs, deterministic sampling, and span caps."""

from __future__ import annotations

import contextlib
from dataclasses import replace as dataclass_replace
import hashlib
import secrets
import threading
import time
from typing import Any, Dict, Iterator, Mapping, Optional, Sequence, Tuple

from veronica.telemetry.context import bind_trace_handle
from veronica.telemetry.model import (
    ANCHOR_REGISTRY,
    RunTrackingState,
    SpanEvent,
    SpanLink,
    TelemetryConfig,
    TelemetrySpan,
    TraceHandle,
    VALID_SURFACES,
    generate_span_id,
    generate_trace_id,
)
from veronica.telemetry.policy import (
    DenyAllExportAuthorizer,
    TelemetryExportAuthorizer,
    authorize_export_bounded,
    build_export_auth_request_for_span,
    contains_normalized_token,
    has_any_control_or_format_char,
    project_span,
)
from veronica.telemetry.ports import CompositeTelemetrySink, NoopTelemetrySink, TelemetrySinkPort

# Closed platform-generated metadata keys set exclusively by telemetry core/projection;
# exempt from substring tenant_id scrubbing so short tenant IDs like "dev" or "prototype"
# never delete `veronica.telemetry.profile` / `veronica.telemetry.maturity` / `veronica.stage`.
_PLATFORM_TRUSTED_METADATA_KEYS = frozenset((
    'veronica.telemetry.non_authoritative',
    'veronica.telemetry.maturity',
    'veronica.telemetry.profile',
    'veronica.surface',
    'veronica.stage',
    'veronica.code_anchor',
))


def _hash_bucket(value: str, salt: bytes) -> str:
    return hashlib.sha256(salt + b':' + value.encode('utf-8')).hexdigest()[:16]


def _deterministic_sampled(trace_id: str, sample_rate: float) -> bool:
    if sample_rate >= 1.0:
        return True
    if sample_rate <= 0.0:
        return False
    val = int(trace_id[:8], 16) / float(0xFFFFFFFF)
    return val <= sample_rate


class TelemetryPipeline:
    """Fail-open internal tracing pipeline delegating export to a `TelemetrySinkPort`."""

    def __init__(
        self,
        *,
        config: Optional[TelemetryConfig] = None,
        sink: Optional[TelemetrySinkPort] = None,
        authorizer: Optional[TelemetryExportAuthorizer] = None,
        default_export_eligibility_ref: str = '',
        default_handling_decision_ref: str = '',
        default_operation_auth_ref: str = '',
        source_prefix: str = 'runtime:',
        auth_timeout_seconds: float = 0.05,
    ) -> None:
        self._config = config or TelemetryConfig(enabled=False)
        self._sink: TelemetrySinkPort = sink if (sink is not None and self._config.enabled) else NoopTelemetrySink()
        self._authorizer: TelemetryExportAuthorizer = authorizer if authorizer is not None else DenyAllExportAuthorizer()
        self._default_elig_ref = str(default_export_eligibility_ref or '')
        self._default_hand_ref = str(default_handling_decision_ref or '')
        self._default_op_ref = str(default_operation_auth_ref or '')
        self._source_prefix = str(source_prefix or 'runtime:')
        self._auth_timeout_seconds = max(0.005, float(auth_timeout_seconds))
        self._auth_sem = threading.Semaphore(1)
        self._bucket_salt = secrets.token_bytes(16)
        self._lock = threading.Lock()
        self._dropped_run_cap = 0
        self._auth_denied_pre_enqueue = 0

    @property
    def enabled(self) -> bool:
        return bool(self._config.enabled)

    @property
    def config(self) -> TelemetryConfig:
        return self._config

    @property
    def sink(self) -> TelemetrySinkPort:
        return self._sink

    def start_run(
        self,
        *,
        run_id: str,
        tenant_id: str,
        session_id: str = '',
        surface: str = 'unknown',
        source_id: Optional[str] = None,
        source_cut: Optional[str] = None,
        parent_handle: Optional[TraceHandle] = None,
        export_eligibility_ref: Optional[str] = None,
        handling_decision_ref: Optional[str] = None,
        operation_auth_ref: Optional[str] = None,
        restrict_export: bool = False,
    ) -> TraceHandle:
        now_epoch = time.time_ns()
        now_mono = time.monotonic_ns()
        trace_id = parent_handle.trace_id if parent_handle is not None else generate_trace_id()
        root_span_id = generate_span_id()
        parent_span_id = parent_handle.parent_span_id if parent_handle is not None else ''
        sampled = (
            parent_handle.sampled
            if parent_handle is not None
            else (self._config.enabled and _deterministic_sampled(trace_id, self._config.sample_rate))
        )
        parent_allowed = parent_handle.export_allowed if parent_handle is not None else True
        export_allowed = bool(parent_allowed and not restrict_export)
        clean_tenant = str(tenant_id or 'default')
        tenant_bucket = _hash_bucket(clean_tenant, self._bucket_salt)
        tenant_scope = hashlib.sha256(f'veronica-tenant-scope:{clean_tenant}'.encode('utf-8')).hexdigest()[:16]
        eff_source = (
            source_id
            if source_id is not None
            else f'{self._source_prefix}t:{tenant_scope}:exec:{trace_id}:{root_span_id}:run:{run_id}'
        )
        eff_cut = (
            source_cut
            if source_cut is not None
            else f'cut:t:{tenant_scope}:exec:{trace_id}:{root_span_id}'
        )

        handle = TraceHandle(
            trace_id=trace_id,
            root_span_id=root_span_id,
            parent_span_id=root_span_id,
            run_id=run_id,
            source_id=eff_source,
            source_cut=eff_cut,
            tenant_bucket=tenant_bucket,
            session_id=session_id,
            surface=surface,
            profile=self._config.profile,
            sampled=sampled,
            export_allowed=export_allowed,
            export_eligibility_ref=(
                export_eligibility_ref if export_eligibility_ref is not None
                else (parent_handle.export_eligibility_ref if parent_handle is not None else self._default_elig_ref)
            ),
            handling_decision_ref=(
                handling_decision_ref if handling_decision_ref is not None
                else (parent_handle.handling_decision_ref if parent_handle is not None else self._default_hand_ref)
            ),
            operation_auth_ref=(
                operation_auth_ref if operation_auth_ref is not None
                else (parent_handle.operation_auth_ref if parent_handle is not None else self._default_op_ref)
            ),
            start_epoch_ns=now_epoch,
            start_monotonic_ns=now_mono,
            upstream_parent_span_id=parent_span_id,
            tenant_id=clean_tenant,
            run_state=RunTrackingState(),
        )
        return handle

    def _reserve_run_slot(self, handle: TraceHandle, *, finalize_run: bool) -> bool:
        """Atomically enforce per-run span cap & permanent finalize deduplication on `handle.run_state` (P1-6)."""
        cap = self._config.max_spans_per_run
        state = handle.run_state
        with self._lock:
            if state.finalized:
                if not finalize_run:
                    self._dropped_run_cap += 1
                return False
            if finalize_run:
                state.finalized = True
                return True
            if state.span_count >= cap - 1:
                self._dropped_run_cap += 1
                return False
            state.span_count += 1
            return True

    def record_span(
        self,
        handle: Optional[TraceHandle],
        *,
        name: str,
        stage: str,
        span_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
        kind: str = 'internal',
        observation_type: str = 'span',
        start_time_unix_nano: Optional[int] = None,
        end_time_unix_nano: Optional[int] = None,
        status_code: str = 'ok',
        level: str = 'DEFAULT',
        status_message: str = '',
        anomaly_code: str = '',
        anchor_key: Optional[str] = None,
        attrs: Optional[Mapping[str, Any]] = None,
        events: Sequence[Tuple[str, int, Mapping[str, Any]]] = (),
        links: Sequence[SpanLink] = (),
        is_root: bool = False,
        _finalize_run: bool = False,
    ) -> Optional[str]:
        if not self._config.enabled or handle is None or not handle.sampled:
            return None
        try:
            if not self._reserve_run_slot(handle, finalize_run=(is_root or _finalize_run)):
                return None
            eff_span_id = span_id or (handle.root_span_id if is_root else generate_span_id())
            eff_parent = '' if is_root else (
                parent_span_id if parent_span_id is not None else handle.parent_span_id
            )
            now_ns = handle.now_unix_nano()
            s_ns = int(start_time_unix_nano) if start_time_unix_nano is not None else now_ns
            e_ns = int(end_time_unix_nano) if end_time_unix_nano is not None else now_ns

            # Reject whitespace-padded attribute key aliases (e.g. ' veronica.surface') uniformly
            # with `project_span` so callers cannot forge or override authoritative platform keys.
            merged_attrs: Dict[str, Any] = {}
            if attrs:
                for raw_k, raw_v in attrs.items():
                    raw_ks = str(raw_k)
                    ck = raw_ks.strip()
                    if not ck or raw_ks != ck:
                        continue
                    if ck in _PLATFORM_TRUSTED_METADATA_KEYS:
                        if ck == 'veronica.surface' and str(raw_v).strip() in VALID_SURFACES:
                            merged_attrs['veronica.surface'] = str(raw_v).strip()
                        continue
                    merged_attrs[ck] = raw_v
            raw_surface = str(merged_attrs.get('veronica.surface') or '').strip()
            merged_attrs['veronica.surface'] = (
                raw_surface
                if raw_surface in VALID_SURFACES
                else (handle.surface if handle.surface in VALID_SURFACES else 'unknown')
            )
            merged_attrs['veronica.stage'] = stage if stage in ANCHOR_REGISTRY else 'internal'
            if anomaly_code:
                merged_attrs.setdefault('veronica.anomaly_code', anomaly_code)
            code_anchor = ''
            if self._config.expose_code_anchors:
                ak = anchor_key or stage
                code_anchor = str(ANCHOR_REGISTRY.get(ak, ''))
            if code_anchor:
                merged_attrs['veronica.code_anchor'] = code_anchor
            else:
                merged_attrs.pop('veronica.code_anchor', None)
            eff_status_message = status_message
            eff_events = events
            eff_links = links
            if handle.profile == 'dev_whitebox':
                raw_tid = str(handle.tenant_id or '').strip()

                def _has_raw_tid(val: Any) -> bool:
                    return contains_normalized_token(val, raw_tid)

                if (
                    handle.session_id
                    and not has_any_control_or_format_char(handle.session_id)
                    and not _has_raw_tid(handle.session_id)
                ):
                    merged_attrs.setdefault('session.id', handle.session_id)
                if (
                    handle.run_id
                    and not has_any_control_or_format_char(handle.run_id)
                    and not _has_raw_tid(handle.run_id)
                ):
                    merged_attrs.setdefault('veronica.run_id', handle.run_id)
                if raw_tid:
                    for ak_key in list(merged_attrs.keys()):
                        if ak_key in _PLATFORM_TRUSTED_METADATA_KEYS:
                            continue
                        if _has_raw_tid(merged_attrs[ak_key]):
                            merged_attrs.pop(ak_key, None)
                    if _has_raw_tid(eff_status_message):
                        eff_status_message = ''
                    if eff_events:
                        cleaned_evs = []
                        for ev_name, ev_ts, ev_attrs in eff_events:
                            if isinstance(ev_attrs, Mapping):
                                ev_attrs = {ek: evv for ek, evv in ev_attrs.items() if not _has_raw_tid(evv)}
                            cleaned_evs.append((ev_name, ev_ts, ev_attrs))
                        eff_events = cleaned_evs
                    if eff_links:
                        cleaned_links = []
                        for lk in eff_links:
                            if isinstance(lk, SpanLink):
                                clean_lk_attrs = tuple(
                                    (lk_k, lk_v) for lk_k, lk_v in lk.attributes if not _has_raw_tid(lk_v)
                                )
                                cleaned_links.append(SpanLink(lk.trace_id, lk.span_id, clean_lk_attrs))
                            else:
                                cleaned_links.append(lk)
                        eff_links = cleaned_links

            span = project_span(
                trace_id=handle.trace_id,
                span_id=eff_span_id,
                parent_span_id=eff_parent,
                name=name,
                stage=stage,
                kind=kind,
                observation_type=observation_type,
                start_time_unix_nano=s_ns,
                end_time_unix_nano=max(s_ns, e_ns),
                status_code=status_code,
                level=level,
                status_message=eff_status_message,
                anomaly_code=anomaly_code,
                code_anchor=code_anchor,
                profile=handle.profile,
                is_root=is_root,
                tenant_bucket=handle.tenant_bucket,
                source_id=handle.source_id,
                source_cut=handle.source_cut,
                raw_attrs=merged_attrs,
                raw_events=eff_events,
                raw_links=eff_links,
                known_safe_models=self._config.known_safe_models,
                known_safe_offerings=self._config.known_safe_offerings,
                known_safe_providers=self._config.known_safe_providers,
                max_attr_bytes=self._config.max_attr_bytes,
                max_attributes_per_span=self._config.max_attributes_per_span,
                max_events_per_span=self._config.max_events_per_span,
                max_links_per_span=self._config.max_links_per_span,
            )

            # Post-projection verification pass (defense in depth): guarantee no normalization
            # inside `project_span` ever reconstituted raw `tenant_id` across caller-supplied attrs, events, links, or status,
            # while preserving trusted platform-generated metadata (`veronica.telemetry.*`, `veronica.surface`, `veronica.stage`, `veronica.code_anchor`).
            if handle.profile == 'dev_whitebox' and handle.tenant_id:
                raw_tid_post = str(handle.tenant_id).strip()
                clean_attrs = tuple(
                    (k, v) for k, v in span.attributes
                    if k in _PLATFORM_TRUSTED_METADATA_KEYS or not contains_normalized_token(v, raw_tid_post)
                )
                clean_status_msg = '' if contains_normalized_token(span.status_message, raw_tid_post) else span.status_message
                clean_events = tuple(
                    SpanEvent(
                        name=ev.name,
                        time_unix_nano=ev.time_unix_nano,
                        attributes=tuple(
                            (ek, evv) for ek, evv in ev.attributes
                            if not contains_normalized_token(evv, raw_tid_post)
                        ),
                    )
                    for ev in span.events
                )
                clean_links = tuple(
                    SpanLink(
                        trace_id=lk.trace_id,
                        span_id=lk.span_id,
                        attributes=tuple(
                            (lk_k, lk_v) for lk_k, lk_v in lk.attributes
                            if not contains_normalized_token(lk_v, raw_tid_post)
                        ),
                    )
                    for lk in span.links
                )
                if (
                    clean_attrs != span.attributes
                    or clean_status_msg != span.status_message
                    or clean_events != span.events
                    or clean_links != span.links
                ):
                    span = dataclass_replace(
                        span,
                        status_message=clean_status_msg,
                        attributes=clean_attrs,
                        events=clean_events,
                        links=clean_links,
                    )

            sink_is_local = bool(getattr(self._sink, 'is_local_or_private_only', False))
            auth_req = build_export_auth_request_for_span(
                span,
                destination_id=self._sink.destination_id,
                policy_version=self._config.policy_version,
                export_eligibility_ref=handle.export_eligibility_ref,
                handling_decision_ref=handle.handling_decision_ref,
                operation_auth_ref=handle.operation_auth_ref,
                parent_allowed=handle.export_allowed,
                destination_is_local_or_private=sink_is_local,
                tenant_id=handle.tenant_id,
            )
            if isinstance(self._sink, CompositeTelemetrySink):
                # Composite sink delegates per-destination authorization independently to each child sink.
                if not auth_req.parent_allowed:
                    with self._lock:
                        self._auth_denied_pre_enqueue += 1
                    return None
                self._sink.emit(span, auth_request=auth_req)
                return eff_span_id

            dec = authorize_export_bounded(
                self._authorizer,
                auth_req,
                sem=self._auth_sem,
                timeout_seconds=self._auth_timeout_seconds,
            )
            if not dec.is_currently_valid(
                expected_policy_version=self._config.policy_version,
                expected_source_id=auth_req.source_id,
                expected_tenant_id=auth_req.tenant_id,
            ):
                with self._lock:
                    self._auth_denied_pre_enqueue += 1
                return None

            self._sink.emit(span, auth_request=auth_req)
            return eff_span_id
        except Exception:
            return None

    def finish_run(
        self,
        handle: Optional[TraceHandle],
        *,
        name: str = 'veronica.agent.run',
        parent_span_id: Optional[str] = None,
        status_code: str = 'ok',
        level: str = 'DEFAULT',
        status_message: str = '',
        anomaly_code: str = '',
        attrs: Optional[Mapping[str, Any]] = None,
        links: Sequence[SpanLink] = (),
    ) -> Optional[str]:
        if not self._config.enabled or handle is None or not handle.sampled:
            return None
        try:
            eff_parent = handle.upstream_parent_span_id if parent_span_id is None else str(parent_span_id)
            return self.record_span(
                handle,
                name=name,
                stage='agent.run',
                span_id=handle.root_span_id,
                parent_span_id=eff_parent,
                kind='server',
                observation_type='span',
                start_time_unix_nano=handle.start_epoch_ns,
                end_time_unix_nano=handle.now_unix_nano(),
                status_code=status_code,
                level=level,
                status_message=status_message,
                anomaly_code=anomaly_code,
                anchor_key='agent.run',
                attrs=attrs,
                links=links,
                is_root=(not eff_parent),
                _finalize_run=True,
            )
        except Exception:
            return None

    @contextlib.contextmanager
    def span_scope(
        self,
        handle: Optional[TraceHandle],
        *,
        name: str,
        stage: str,
        kind: str = 'internal',
        observation_type: str = 'span',
        anchor_key: Optional[str] = None,
        attrs: Optional[Mapping[str, Any]] = None,
    ) -> Iterator[Tuple[Optional[TraceHandle], Dict[str, Any]]]:
        """Fail-open synchronous scoped child span binding a child `TraceHandle` for nested calls."""
        if not self._config.enabled or handle is None or not handle.sampled:
            yield handle, {}
            return
        try:
            sid = generate_span_id()
            start_ns = handle.now_unix_nano()
            child_h = handle.child(sid)
            extra_attrs: Dict[str, Any] = dict(attrs or {})
        except Exception:
            yield handle, {}
            return
        status_code = 'ok'
        level = 'DEFAULT'
        status_msg = ''
        anom = ''
        with bind_trace_handle(child_h):
            try:
                yield child_h, extra_attrs
            except BaseException as exc:
                status_code = 'error'
                level = 'ERROR'
                try:
                    status_msg = str(exc) or type(exc).__name__
                except Exception:
                    status_msg = type(exc).__name__
                anom = 'SPAN_EXCEPTION'
                raise
            finally:
                try:
                    # Allow callers to set explicit non-exception error status (e.g. tool returned {"ok": false}, P1-12).
                    ov_status = extra_attrs.pop('_span_status_code', None)
                    ov_level = extra_attrs.pop('_span_level', None)
                    ov_msg = extra_attrs.pop('_span_status_message', None)
                    ov_anom = extra_attrs.pop('_span_anomaly_code', None)
                    if status_code == 'ok':
                        if isinstance(ov_status, str) and ov_status:
                            status_code = ov_status
                        if isinstance(ov_level, str) and ov_level:
                            level = ov_level
                        if isinstance(ov_msg, str) and ov_msg:
                            status_msg = ov_msg
                        if isinstance(ov_anom, str) and ov_anom:
                            anom = ov_anom
                    end_ns = handle.now_unix_nano()
                    self.record_span(
                        handle,
                        name=name,
                        stage=stage,
                        span_id=sid,
                        parent_span_id=handle.parent_span_id,
                        kind=kind,
                        observation_type=observation_type,
                        start_time_unix_nano=start_ns,
                        end_time_unix_nano=end_ns,
                        status_code=status_code,
                        level=level,
                        status_message=status_msg,
                        anomaly_code=anom,
                        anchor_key=anchor_key or stage,
                        attrs=extra_attrs,
                    )
                except Exception:
                    pass

    def flush(self, timeout_seconds: float = 1.0) -> bool:
        try:
            return self._sink.flush(timeout_seconds=timeout_seconds)
        except Exception:
            return False

    def close(self, timeout_seconds: float = 0.5) -> None:
        try:
            self._sink.close(timeout_seconds=timeout_seconds)
        except Exception:
            pass

    def stats(self) -> Dict[str, int]:
        try:
            sink_stats = dict(self._sink.stats())
        except Exception:
            sink_stats = NoopTelemetrySink().stats()
        with self._lock:
            drop_cap = self._dropped_run_cap
            denied_pre = self._auth_denied_pre_enqueue
        sink_stats['spans_dropped_total'] = int(sink_stats.get('spans_dropped_total', 0)) + drop_cap + denied_pre
        sink_stats['auth_denied_total'] = int(sink_stats.get('auth_denied_total', 0)) + denied_pre
        sink_stats['telemetry_enabled'] = 1 if self._config.enabled else 0
        if isinstance(self._sink, CompositeTelemetrySink):
            outer_auth = 0 if type(self._authorizer) is DenyAllExportAuthorizer else 1
            sink_stats['authorizer_configured'] = max(outer_auth, int(sink_stats.get('authorizer_configured', 0)))
        else:
            sink_stats['authorizer_configured'] = 0 if type(self._authorizer) is DenyAllExportAuthorizer else 1
        return sink_stats


@contextlib.contextmanager
def safe_span_scope(
    pipeline: Any,
    handle: Optional[TraceHandle],
    *,
    name: str,
    stage: str,
    kind: str = 'internal',
    observation_type: str = 'span',
    anchor_key: Optional[str] = None,
    attrs: Optional[Mapping[str, Any]] = None,
) -> Iterator[Tuple[Optional[TraceHandle], Dict[str, Any]]]:
    """Fail-open wrapper guaranteeing business execution runs strictly once even if `pipeline.span_scope` fails (P1-1)."""
    cm: Any = None
    entered = False
    yielded: Tuple[Optional[TraceHandle], Dict[str, Any]] = (handle, {})
    try:
        if pipeline is not None and getattr(pipeline, 'enabled', False) and handle is not None and getattr(handle, 'sampled', False):
            cm = pipeline.span_scope(
                handle,
                name=name,
                stage=stage,
                kind=kind,
                observation_type=observation_type,
                anchor_key=anchor_key,
                attrs=attrs,
            )
            yielded = cm.__enter__()
            entered = True
    except Exception:
        cm = None
        entered = False
        yielded = (handle, {})

    exc_info: Tuple[Any, Any, Any] = (None, None, None)
    try:
        yield yielded
    except BaseException as exc:
        exc_info = (type(exc), exc, exc.__traceback__)
        raise
    finally:
        if entered and cm is not None:
            try:
                cm.__exit__(*exc_info)
            except Exception:
                pass
