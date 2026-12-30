"""Deep-immutable internal telemetry models, closed vocabularies, and logical code anchors.

Zero external dependencies (pure Python 3.14+ stdlib).
Telemetry is strictly non-authoritative (`application_internal_prototype`) and never substitutes
for BP01/BP02/BP03 governance facts, audit chains, usage settlement, or BP03R2 erasure proofs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
import re
import secrets
import time
from typing import Any, Dict, FrozenSet, Mapping, Optional, Sequence, Tuple, Union


ScalarValue = Union[str, int, float, bool]
AttrValue = Union[ScalarValue, Tuple[ScalarValue, ...]]
AttrPairs = Tuple[Tuple[str, AttrValue], ...]

INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1

VALID_PROFILES: FrozenSet[str] = frozenset(('prod_zero_pii', 'dev_whitebox'))
VALID_SPAN_KINDS: FrozenSet[str] = frozenset(('internal', 'server', 'client'))
VALID_OBS_TYPES: FrozenSet[str] = frozenset(('span', 'generation', 'event'))
VALID_STATUS_CODES: FrozenSet[str] = frozenset(('unset', 'ok', 'error'))
VALID_LEVELS: FrozenSet[str] = frozenset(('DEFAULT', 'WARNING', 'ERROR'))

# Closed logical span names for strict zero-PII enforcement.
VALID_SPAN_NAMES: FrozenSet[str] = frozenset((
    'veronica.agent.run',
    'veronica.ingress.route_and_policy',
    'veronica.context.compaction',
    'veronica.budget.fence',
    'veronica.llm.generation',
    'veronica.tool.exec',
    'veronica.tool.projection',
    'veronica.tool.claim_reconciliation',
    'veronica.loop.guard',
    'veronica.loop.fallback_summary',
    'veronica.llm.tool_call_recovery',
    'veronica.plan.updated',
    'veronica.completion.gate',
    'veronica.delegation.run',
    'veronica.vision.review',
    'veronica.harvest.persist',
    'veronica.internal.event',
))

VALID_PROVIDER_KINDS: FrozenSet[str] = frozenset((
    'openai_compat',
    'anthropic',
    'gemini',
    'stub',
    'deterministic_stub',
    'unknown',
))

VALID_SURFACES: FrozenSet[str] = frozenset((
    'session_sync',
    'session_sse',
    'openai_chat_sync',
    'openai_chat_sse',
    'openai_responses_sync',
    'openai_responses_sse',
    'agent_turn_sync',
    'agent_tool_loop_sync',
    'delegation',
    'vision',
    'unknown',
))

# Closed catalog of Veronica builtin tool names permitted in prod_zero_pii.
BUILTIN_TOOL_NAMES: FrozenSet[str] = frozenset((
    'sandbox_exec',
    'sandbox_shell',
    'sandbox_python',
    'sandbox_read_file',
    'sandbox_write_file',
    'sandbox_str_replace',
    'sandbox_edit_file',
    'sandbox_list_files',
    'sandbox_search_files',
    'sandbox_glob',
    'sandbox_grep',
    'sandbox_find',
    'sandbox_stat',
    'sandbox_delete_file',
    'sandbox_mkdir',
    'sandbox_move_file',
    'sandbox_verify_artifact',
    'sandbox_read_tool_result',
    'sandbox_list_capabilities',
    'sandbox_ensure_capability',
    'sandbox_browser_open',
    'sandbox_browser_snapshot',
    'sandbox_browser_action',
    'sandbox_browser_click',
    'sandbox_browser_type',
    'sandbox_browser_screenshot',
    'sandbox_computer_action',
    'sandbox_computer_screenshot',
    'sandbox_view_image',
    'web_search',
    'web_fetch',
    'vision_review',
    'spawn_subagent',
    'activate_skill',
    'update_plan',
    'get_plan',
    'present_files',
    'artifact_lookup',
    'deliver_artifact',
    'read_tool_result',
    'ask_clarification',
    'tool_search',
    'memory_search',
    'memory_save',
    'memory_delete',
))

# Closed machine error-code vocabulary for prod_zero_pii status messages.
CLOSED_ERROR_CODES: FrozenSet[str] = frozenset((
    'ok',
    'unknown_error',
    'cancelled',
    'timeout',
    'rate_limited',
    'circuit_open',
    'provider_error',
    'structured_output_invalid',
    'tool_failed',
    'tool_blocked',
    'tool_truncated',
    'budget_exceeded',
    'budget_clamped',
    'context_overflow',
    'compaction_emergency',
    'fallback_summary',
    'tool_call_recovery',
    'artifact_scan_rejected',
    'cas_conflict',
    'auth_denied',
    'permission_denied',
    'validation_error',
))

# Closed machine anomaly-code vocabulary for strict zero-PII enforcement (P0-4).
VALID_ANOMALY_CODES: FrozenSet[str] = frozenset((
    'EMERGENCY_OVERFLOW_COMPACTION',
    'HEAVY_CONTEXT_LOSS',
    'MAX_TOKENS_SILENTLY_CLAMPED',
    'TOOL_OUTPUT_DESTRUCTIVELY_TRUNCATED',
    'LOOP_BLOCKED',
    'LOOP_WARNING',
    'DETERMINISTIC_FALLBACK_SUMMARY_EMITTED',
    'TOOL_CALL_RECOVERY_TRIGGERED',
    'ROUTE_FAILOVER',
    'PROVIDER_ERROR',
    'PROVIDER_ATTEMPT_FAILED',
    'GENERATION_CANCELLED',
    'GENERATION_ABORTED',
    'STREAM_EOF_WITHOUT_COMPLETED',
    'STREAM_CLOSED_EARLY',
    'STRUCTURED_OUTPUT_VALIDATION_FAILED',
    'SPAN_EXCEPTION',
    'TOOL_EXEC_FAILED',
    'TOOL_CLAIM_RECONCILIATION_REQUIRED',
    'VERIFICATION_BLOCKING_DEFECTS',
    'COMPLETION_GATE_NUDGE',
    'COMPLETION_GATE_FAILED',
    'UNKNOWN_ANOMALY',
))

# Static logical stage -> Python symbol registry (verified by unit tests; never stores absolute paths).
ANCHOR_REGISTRY: Mapping[str, str] = {
    'agent.run': 'veronica.tenant_runtime:MultiTenantPlatformRuntime',
    'ingress.route_and_policy': 'veronica.tenant_runtime:MultiTenantPlatformRuntime',
    'context.compaction': 'veronica.context_compaction:compact_history_tiered',
    'budget.fence': 'veronica.agent_turn_fencing:AgentTurnFencingMixin._begin_turn_dispatch',
    'llm.generation': 'veronica.adapters.llm_provider_boundary:RoutingLlmProviderAdapter',
    'tool.exec': 'veronica.agent_tool_loop:_execute_tool',
    'tool.projection': 'veronica.agent_tool_loop:_model_tool_output',
    'tool.inline_ref': 'veronica.adapters.tool_result_store:InlineBoundedResultRef',
    'tool.claim_reconciliation': 'veronica.agent_tool_loop:AgentToolLoopMixin',
    'loop.guard': 'veronica.tool_execution_guard:ToolExecutionGuard',
    'loop.fallback_summary': 'veronica.agent_tool_loop:_build_concrete_fallback_summary',
    'llm.tool_call_recovery': 'veronica.agent_stream_orchestrator:AgentStreamOrchestratorMixin.stream_session_turn',
    'completion.gate': 'veronica.agent_tool_loop:evaluate_completion_gate',
    'plan.updated': 'veronica.agent_tool_loop:AgentToolLoopMixin',
    'delegation.run': 'veronica.delegation:delegate',
    'vision.review': 'veronica.vision:review_image',
    'harvest.persist': 'veronica.artifact_delivery:ArtifactDelivery',
    'artifact.scan': 'veronica.adapters.artifact_scan_boundary:inspect_content',
}

_HEX32_RE = re.compile(r'^[0-9a-f]{32}\Z')
_HEX16_RE = re.compile(r'^[0-9a-f]{16}\Z')
_SAFE_CODE_RE = re.compile(r'^[a-z][a-z0-9_.-]{0,63}\Z')


def generate_trace_id() -> str:
    """Return a non-zero 32-char lowercase hex OTLP traceId."""
    while True:
        val = secrets.token_hex(16)
        if val != '0' * 32:
            return val


def generate_span_id() -> str:
    """Return a non-zero 16-char lowercase hex OTLP spanId."""
    while True:
        val = secrets.token_hex(8)
        if val != '0' * 16:
            return val


def is_valid_trace_id(value: str) -> bool:
    return isinstance(value, str) and bool(_HEX32_RE.match(value)) and value != '0' * 32


def is_valid_span_id(value: str) -> bool:
    return isinstance(value, str) and bool(_HEX16_RE.match(value)) and value != '0' * 16


def sanitize_error_code(raw: Optional[str]) -> str:
    """Map arbitrary error/exception strings into the closed machine error-code vocabulary."""
    if not raw:
        return ''
    text = str(raw).strip().lower()
    if text in CLOSED_ERROR_CODES:
        return text
    if 'cancel' in text:
        return 'cancelled'
    if 'timeout' in text or 'timed_out' in text or 'timed-out' in text:
        return 'timeout'
    if '429' in text or 'rate' in text:
        return 'rate_limited'
    if 'circuit-open' in text or 'circuit_open' in text:
        return 'circuit_open'
    if 'structured' in text and 'json' in text:
        return 'structured_output_invalid'
    if 'budget' in text or 'max-tokens' in text or 'max_tokens' in text:
        return 'budget_exceeded'
    if 'context_length' in text or 'overflow' in text:
        return 'context_overflow'
    if 'cas' in text and 'conflict' in text:
        return 'cas_conflict'
    if 'auth' in text or 'sig' in text or '401' in text:
        return 'auth_denied'
    if 'permission' in text or 'rbac' in text or '403' in text or 'forbidden' in text:
        return 'permission_denied'
    if 'invalid' in text or 'valueerror' in text:
        return 'validation_error'
    if 'provider' in text or 'llm' in text or 'http-error' in text:
        return 'provider_error'
    if 'tool' in text:
        return 'tool_failed'
    if 'scan' in text or 'artifact' in text or 'reject' in text:
        return 'artifact_scan_rejected'
    return 'unknown_error'


def sanitize_anomaly_code(raw: Optional[str]) -> str:
    """Map anomaly codes strictly against the closed `VALID_ANOMALY_CODES` registry (P0-4)."""
    if not raw:
        return ''
    norm = str(raw).strip().upper()
    if norm in VALID_ANOMALY_CODES:
        return norm
    return 'UNKNOWN_ANOMALY'


def freeze_scalar(value: Any) -> Optional[ScalarValue]:
    """Validate and freeze a single OTLP scalar (checks bool before int; rejects NaN/Inf/int64 overflow)."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if INT64_MIN <= value <= INT64_MAX:
            return value
        return None
    if isinstance(value, float):
        if math.isfinite(value):
            return value
        return None
    if isinstance(value, str):
        return value
    return None


def freeze_attr_value(value: Any, *, max_items: int = 16) -> Optional[AttrValue]:
    """Freeze scalar or flat sequence of scalars into deeply immutable OTLP-safe values."""
    sc = freeze_scalar(value)
    if sc is not None:
        return sc
    if isinstance(value, (list, tuple)):
        items = []
        for item in value[:max_items]:
            f = freeze_scalar(item)
            if f is not None:
                items.append(f)
        return tuple(items)
    return None


def freeze_attrs(mapping: Optional[Mapping[str, Any]], *, max_attrs: int = 48) -> AttrPairs:
    if not mapping:
        return ()
    out = []
    for k in sorted(mapping.keys()):
        if len(out) >= max_attrs:
            break
        key = str(k).strip()
        if not key:
            continue
        val = freeze_attr_value(mapping[k])
        if val is not None:
            out.append((key, val))
    return tuple(out)


def attrs_to_dict(pairs: AttrPairs) -> Dict[str, AttrValue]:
    return {k: v for k, v in pairs}


def compute_field_set_digest(
    *,
    span_name: str,
    profile: str,
    attr_keys: Sequence[str],
    event_schema: Sequence[Tuple[str, Tuple[str, ...]]] = (),
    link_schema: Sequence[Tuple[str, ...]] = (),
    has_parent_span_id: bool = False,
    has_status_message: bool = False,
    extra_attr_keys: Sequence[str] = (),
    resource_attr_keys: Sequence[str] = (),
) -> str:
    """Compute canonical SHA-256 digest binding exact wire field structure (P0-2)."""
    norm_events = sorted((str(en), sorted(set(str(k) for k in eks))) for en, eks in event_schema)
    norm_links = sorted(sorted(set(str(k) for k in lks)) for lks in link_schema)
    payload = json.dumps(
        {
            'name': span_name,
            'profile': profile,
            'has_parent_span_id': bool(has_parent_span_id),
            'has_status_message': bool(has_status_message),
            'attrs': sorted(set(str(k) for k in attr_keys)),
            'events': norm_events,
            'link_count': len(norm_links),
            'links': norm_links,
            'extra_attrs': sorted(set(str(k) for k in extra_attr_keys)),
            'resource_attrs': sorted(set(str(k) for k in resource_attr_keys)),
        },
        separators=(',', ':'),
        sort_keys=True,
    ).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True)
class TelemetryConfig:
    """Immutable configuration for internal trace collection."""

    enabled: bool = False
    profile: str = 'prod_zero_pii'
    service_name: str = 'veronica-runtime'
    environment: str = 'development'
    sample_rate: float = 1.0
    max_spans_per_run: int = 256
    max_attr_bytes: int = 1024
    max_attributes_per_span: int = 48
    max_events_per_span: int = 16
    max_links_per_span: int = 8
    expose_code_anchors: bool = True
    policy_version: str = 'v1'
    known_safe_models: FrozenSet[str] = frozenset()
    known_safe_offerings: FrozenSet[str] = frozenset()
    known_safe_providers: FrozenSet[str] = frozenset()

    def __post_init__(self) -> None:
        if self.profile not in VALID_PROFILES:
            raise ValueError(f'telemetry-invalid-profile:{self.profile}')
        if not (0.0 <= float(self.sample_rate) <= 1.0) or not math.isfinite(float(self.sample_rate)):
            raise ValueError('telemetry-invalid-sample-rate')
        if self.max_spans_per_run < 2:
            raise ValueError('telemetry-invalid-max-spans-per-run')
        if not (64 <= int(self.max_attr_bytes) <= 1024):
            raise ValueError('telemetry-invalid-max-attr-bytes')


@dataclass(frozen=True)
class SpanEvent:
    """Deep-immutable span event."""

    name: str
    time_unix_nano: int
    attributes: AttrPairs = ()


@dataclass(frozen=True)
class SpanLink:
    """Deep-immutable OTel Span Link."""

    trace_id: str
    span_id: str
    attributes: AttrPairs = ()


@dataclass
class RunTrackingState:
    """Shared per-run atomic counter and finalization marker attached to `TraceHandle` (P1-6)."""

    span_count: int = 0
    finalized: bool = False


@dataclass(frozen=True)
class TraceHandle:
    """Immutable, explicitly propagatable trace correlation handle.

    Never mutate or cache on shared runtime/runner/adapter instances.
    """

    trace_id: str
    root_span_id: str
    parent_span_id: str
    run_id: str
    source_id: str
    source_cut: str
    tenant_bucket: str
    session_id: str
    surface: str
    profile: str
    sampled: bool
    export_allowed: bool
    export_eligibility_ref: str = ''
    handling_decision_ref: str = ''
    operation_auth_ref: str = ''
    start_epoch_ns: int = 0
    start_monotonic_ns: int = 0
    upstream_parent_span_id: str = ''
    tenant_id: str = field(default='', repr=False)
    run_state: RunTrackingState = field(default_factory=RunTrackingState, compare=False, hash=False, repr=False)

    def child(self, span_id: str, *, restrict_export: bool = False) -> 'TraceHandle':
        return TraceHandle(
            trace_id=self.trace_id,
            root_span_id=self.root_span_id,
            parent_span_id=span_id,
            run_id=self.run_id,
            source_id=self.source_id,
            source_cut=self.source_cut,
            tenant_bucket=self.tenant_bucket,
            session_id=self.session_id,
            surface=self.surface,
            profile=self.profile,
            sampled=self.sampled,
            export_allowed=(self.export_allowed and not restrict_export),
            export_eligibility_ref=self.export_eligibility_ref,
            handling_decision_ref=self.handling_decision_ref,
            operation_auth_ref=self.operation_auth_ref,
            start_epoch_ns=self.start_epoch_ns,
            start_monotonic_ns=self.start_monotonic_ns,
            upstream_parent_span_id=self.upstream_parent_span_id,
            tenant_id=self.tenant_id,
            run_state=self.run_state,
        )

    def now_unix_nano(self) -> int:
        """Compute strictly monotonic epoch nanoseconds anchored to handle creation."""
        delta = max(0, time.monotonic_ns() - self.start_monotonic_ns)
        return self.start_epoch_ns + delta


@dataclass(frozen=True)
class TelemetrySpan:
    """Deep-immutable projected span ready for sink enqueueing and wire encoding."""

    trace_id: str
    span_id: str
    parent_span_id: str
    name: str
    stage: str
    kind: str
    observation_type: str
    start_time_unix_nano: int
    end_time_unix_nano: int
    status_code: str
    level: str
    status_message: str
    anomaly_code: str
    code_anchor: str
    profile: str
    is_root: bool
    tenant_bucket: str
    source_id: str
    source_cut: str
    attributes: AttrPairs = ()
    events: Tuple[SpanEvent, ...] = ()
    links: Tuple[SpanLink, ...] = ()

    def estimated_bytes(self) -> int:
        """Conservative UTF-8 byte upper bound covering EVERY held field on `TelemetrySpan` (P1-7)."""
        def _val_bytes(v: AttrValue) -> int:
            if isinstance(v, str):
                return len(v.encode('utf-8')) + 24
            if isinstance(v, tuple):
                total = 32
                for item in v:
                    total += (len(item.encode('utf-8')) + 16) if isinstance(item, str) else 24
                return total
            return 24

        size = (
            192
            + len(self.trace_id.encode('utf-8'))
            + len(self.span_id.encode('utf-8'))
            + len(self.parent_span_id.encode('utf-8'))
            + len(self.name.encode('utf-8'))
            + len(self.stage.encode('utf-8'))
            + len(self.kind.encode('utf-8'))
            + len(self.observation_type.encode('utf-8'))
            + len(self.status_code.encode('utf-8'))
            + len(self.level.encode('utf-8'))
            + len(self.status_message.encode('utf-8'))
            + len(self.anomaly_code.encode('utf-8'))
            + len(self.code_anchor.encode('utf-8'))
            + len(self.profile.encode('utf-8'))
            + len(self.source_id.encode('utf-8'))
            + len(self.source_cut.encode('utf-8'))
            + len(self.tenant_bucket.encode('utf-8'))
        )
        for k, v in self.attributes:
            size += len(k.encode('utf-8')) + _val_bytes(v) + 16
        for ev in self.events:
            size += 64 + len(ev.name.encode('utf-8'))
            for k, v in ev.attributes:
                size += len(k.encode('utf-8')) + _val_bytes(v) + 16
        for lk in self.links:
            size += 64 + len(lk.trace_id.encode('utf-8')) + len(lk.span_id.encode('utf-8'))
            for k, v in lk.attributes:
                size += len(k.encode('utf-8')) + _val_bytes(v) + 16
        return size
