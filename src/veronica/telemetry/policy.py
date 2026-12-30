"""BP03R2 export authorization contracts, closed-domain privacy projection, and fail-closed redaction.

Core invariants:
- External export is strictly FAIL-CLOSED: missing, unknown, expired, revoked, or mismatched
  export eligibility / Data Handling / operation authorization drops export with zero bytes sent.
- `prod_zero_pii` enforces strictly closed vocabularies across span names, attributes, events,
  links, and status messages (zero free-form tenant-controlled strings).
- `reasoning_content` / `thinking_delta` are STRICTLY FORBIDDEN in both `prod_zero_pii` and
  `dev_whitebox`.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import inspect
import json
import math
import re
import threading
import time
import unicodedata
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable

from veronica.context_compaction import redact_sensitive_text
from veronica.telemetry.model import (
    AttrPairs,
    AttrValue,
    BUILTIN_TOOL_NAMES,
    INT64_MAX,
    SpanEvent,
    SpanLink,
    TelemetrySpan,
    VALID_LEVELS,
    VALID_OBS_TYPES,
    VALID_PROFILES,
    VALID_PROVIDER_KINDS,
    VALID_SPAN_KINDS,
    VALID_SPAN_NAMES,
    VALID_STATUS_CODES,
    VALID_SURFACES,
    compute_field_set_digest,
    freeze_attr_value,
    freeze_attrs,
    sanitize_anomaly_code,
    sanitize_error_code,
)

VALID_EXPORT_PURPOSES: FrozenSet[str] = frozenset(('observability_trace_export',))
VALID_CLASSIFICATION_REFS: FrozenSet[str] = frozenset((
    'zero_pii_telemetry',
    'redacted_dev_diagnostic',
))
VALID_REPRESENTATIONS: FrozenSet[str] = frozenset(('otlp_trace_json_v1',))
SYNTHETIC_PROTOTYPE_SOURCE_PREFIXES: Tuple[str, ...] = ('proto:', 'dev:', 'test:')
DEFAULT_PROTOTYPE_ELIGIBILITY_REFS: FrozenSet[str] = frozenset(('proto:elig:local-dev', 'proto:elig:e2e', 'proto:elig:live-smoke'))
DEFAULT_PROTOTYPE_HANDLING_REFS: FrozenSet[str] = frozenset(('proto:hand:local-dev', 'proto:handling:local-dev', 'proto:hand:e2e', 'proto:hand:live-smoke'))
DEFAULT_PROTOTYPE_OP_AUTH_REFS: FrozenSet[str] = frozenset(('proto:oad:local-dev', 'proto:oad:e2e', 'proto:oad:live-smoke'))
_SAFE_DEV_KEY_RE = re.compile(r'^[a-z][a-z0-9_.-]{0,63}\Z')
_DEV_ALLOWED_EXTRA_KEYS: FrozenSet[str] = frozenset((
    'session.id',
    'veronica.run_id',
    'veronica.mcp.server_id',
    'veronica.mcp.remote_tool_name',
    'veronica.diag.input.summary',
    'veronica.diag.input.note',
    'veronica.diag.input.tool_name',
    'veronica.diag.input.mode',
    'veronica.diag.input.a',
    'veronica.diag.input.b',
    'veronica.diag.input.c',
    'veronica.diag.input.arr',
    'veronica.diag.input.x',
    'veronica.diag.output.summary',
    'veronica.diag.output.note',
    'veronica.diag.output.status',
    'veronica.diag.output.error_code',
))

# Strict allowlist of attribute keys permitted in prod_zero_pii.
PROD_ZERO_PII_ALLOWED_ATTR_KEYS: FrozenSet[str] = frozenset((
    'veronica.telemetry.non_authoritative',
    'veronica.telemetry.maturity',
    'veronica.telemetry.profile',
    'veronica.surface',
    'veronica.stage',
    'veronica.step',
    'veronica.anomaly_code',
    'veronica.code_anchor',
    'veronica.provider_kind',
    'veronica.offering_id',
    'veronica.provider_id',
    'veronica.wire_protocol',
    'veronica.failover_used',
    'veronica.skipped_open_circuits',
    'veronica.ttfe_ms',
    'veronica.latency_ms',
    'veronica.finish_reason',
    'veronica.tool_calls_count',
    'veronica.tool_name',
    'veronica.tool_ok',
    'veronica.tool.source',
    'veronica.parallel_batch_size',
    'veronica.compaction.tier',
    'veronica.compaction.mode',
    'veronica.compaction.trigger',
    'veronica.compaction.emergency',
    'veronica.compaction.tokens_before',
    'veronica.compaction.tokens_after',
    'veronica.compaction.compacted_messages',
    'veronica.compaction.pruned_tool_outputs',
    'veronica.budget.requested_max_tokens',
    'veronica.budget.effective_max_tokens',
    'veronica.budget.estimated_prompt_tokens',
    'veronica.budget.reserved_tokens',
    'veronica.budget.grant_remaining_before_call',
    'veronica.budget.clamped',
    'veronica.budget.cap_constraints',
    'veronica.tool_proj.raw_utf8_bytes',
    'veronica.tool_proj.slimmed_utf8_bytes',
    'veronica.tool_proj.projected_utf8_bytes',
    'veronica.tool_proj.result_ref_present',
    'veronica.tool_proj.source_truncated',
    'veronica.tool_proj.destructive_truncation',
    'veronica.recovery.attempt',
    'veronica.recovery.reason',
    'veronica.recovery.receipt_injected',
    'veronica.routing.rules_evaluated',
    'veronica.routing.rejected_count',
    'veronica.routing.fallback_count',
    'veronica.capability.tools_exposed_count',
    'veronica.capability.deferred_tools_count',
    'veronica.capability.sandbox_enabled',
    'veronica.capability.planner_enabled',
    'veronica.capability.external_mcp_enabled',
    'veronica.capability.external_mcp_tools_count',
    'veronica.capability.external_mcp_errors_count',
    'veronica.capability.memory_enabled',
    'veronica.memory.injected_count',
    'veronica.harvest.task_outcome',
    'veronica.harvest.total_tokens',
    'veronica.harvest.main_loop_prompt_tokens',
    'veronica.harvest.cached_prompt_tokens',
    'veronica.harvest.cache_hit_ratio',
    'veronica.harvest.delivery_count',
    'veronica.harvest.scan_rejected_count',
    'veronica.delegation.mode',
    'veronica.delegation.steps_used',
    'veronica.delegation.tools_attempted_count',
    'veronica.delegation.tools_completed_count',
    'veronica.delegation.total_tokens',
    'veronica.delegation.is_subagent_tool',
    'veronica.verifier.status',
    'veronica.verifier.blocking_defect_count',
    'veronica.verifier.warning_defect_count',
    'veronica.vision.is_draft',
    'veronica.completion_gate.phase',
    'veronica.completion_gate.unmet_reasons',
    'veronica.reconciliation.orphan_count',
    'veronica.guard.action',
    'veronica.guard.reason',
    'gen_ai.operation.name',
    'gen_ai.provider.name',
    'gen_ai.system',
    'gen_ai.request.model',
    'gen_ai.response.model',
    'gen_ai.request.max_tokens',
    'gen_ai.usage.input_tokens',
    'gen_ai.usage.cache_read.input_tokens',
    'gen_ai.usage.output_tokens',
    'gen_ai.usage.total_tokens',
    'gen_ai.response.finish_reasons',
))

# Explicit per-key scalar type enforcement shared across BOTH prod_zero_pii and dev_whitebox.
_STRICT_BOOL_ATTR_KEYS: FrozenSet[str] = frozenset((
    'veronica.telemetry.non_authoritative',
    'veronica.failover_used',
    'veronica.tool_ok',
    'veronica.compaction.emergency',
    'veronica.budget.clamped',
    'veronica.tool_proj.result_ref_present',
    'veronica.tool_proj.source_truncated',
    'veronica.tool_proj.destructive_truncation',
    'veronica.capability.sandbox_enabled',
    'veronica.capability.planner_enabled',
    'veronica.capability.external_mcp_enabled',
    'veronica.capability.memory_enabled',
    'veronica.recovery.receipt_injected',
    'veronica.delegation.is_subagent_tool',
    'veronica.vision.is_draft',
))

_STRICT_NONNEG_INT_ATTR_KEYS: FrozenSet[str] = frozenset((
    'veronica.step',
    'veronica.skipped_open_circuits',
    'veronica.ttfe_ms',
    'veronica.latency_ms',
    'veronica.tool_calls_count',
    'veronica.parallel_batch_size',
    'veronica.compaction.tokens_before',
    'veronica.compaction.tokens_after',
    'veronica.compaction.compacted_messages',
    'veronica.compaction.pruned_tool_outputs',
    'veronica.budget.requested_max_tokens',
    'veronica.budget.effective_max_tokens',
    'veronica.budget.estimated_prompt_tokens',
    'veronica.budget.reserved_tokens',
    'veronica.budget.grant_remaining_before_call',
    'veronica.tool_proj.raw_utf8_bytes',
    'veronica.tool_proj.slimmed_utf8_bytes',
    'veronica.tool_proj.projected_utf8_bytes',
    'veronica.recovery.attempt',
    'veronica.routing.rules_evaluated',
    'veronica.routing.rejected_count',
    'veronica.routing.fallback_count',
    'veronica.capability.tools_exposed_count',
    'veronica.capability.deferred_tools_count',
    'veronica.capability.external_mcp_tools_count',
    'veronica.capability.external_mcp_errors_count',
    'veronica.memory.injected_count',
    'veronica.harvest.total_tokens',
    'veronica.harvest.main_loop_prompt_tokens',
    'veronica.harvest.cached_prompt_tokens',
    'veronica.harvest.delivery_count',
    'veronica.harvest.scan_rejected_count',
    'veronica.delegation.steps_used',
    'veronica.delegation.tools_attempted_count',
    'veronica.delegation.tools_completed_count',
    'veronica.delegation.total_tokens',
    'veronica.verifier.blocking_defect_count',
    'veronica.verifier.warning_defect_count',
    'veronica.reconciliation.orphan_count',
    'gen_ai.request.max_tokens',
    'gen_ai.usage.input_tokens',
    'gen_ai.usage.cache_read.input_tokens',
    'gen_ai.usage.output_tokens',
    'gen_ai.usage.total_tokens',
))

_STRICT_UNIT_RATIO_ATTR_KEYS: FrozenSet[str] = frozenset((
    'veronica.harvest.cache_hit_ratio',
))

_HARVEST_CACHE_TRIO_KEYS: Tuple[str, str, str] = (
    'veronica.harvest.main_loop_prompt_tokens',
    'veronica.harvest.cached_prompt_tokens',
    'veronica.harvest.cache_hit_ratio',
)

# Keys strictly forbidden in ALL profiles (even dev_whitebox).
ALWAYS_FORBIDDEN_KEY_SUBSTRINGS: Tuple[str, ...] = (
    'reasoning_content',
    'internal_reasoning',
    'thinking_delta',
    'reasoning_opaque',
    'authorization',
    'cookie',
    'password',
    'secret',
    'api_key',
    'private_key',
    'csrf',
)

# Closed string enums for selected structured telemetry attributes.
_PROD_CLOSED_ENUM_VALUES: Mapping[str, FrozenSet[str]] = {
    'veronica.telemetry.maturity': frozenset(('application_internal_prototype',)),
    'veronica.telemetry.profile': VALID_PROFILES,
    'veronica.surface': VALID_SURFACES,
    'veronica.provider_kind': VALID_PROVIDER_KINDS,
    'veronica.wire_protocol': frozenset(('openai_chat', 'openai_responses', 'anthropic_messages', 'gemini_generate', 'unknown')),
    'veronica.finish_reason': frozenset(('stop', 'tool_calls', 'length', 'content_filter', 'cancelled', 'error', 'unknown')),
    'veronica.compaction.tier': frozenset(('L1_micro', 'L2_structured', 'L3_emergency', 'manual', 'unknown')),
    'veronica.compaction.mode': frozenset(('micro', 'llm', 'deterministic', 'unknown')),
    'veronica.compaction.trigger': frozenset((
        'automatic', 'overflow', 'overflow_recovery', 'pre_synthesis', 'manual', 'branch_checkpoint_splice', 'unknown',
    )),
    'veronica.recovery.reason': frozenset(('invalid_tool_calls', 'tool_args_too_large', 'output_truncated_length', 'unknown')),
    'veronica.harvest.task_outcome': frozenset((
        'completed', 'partial', 'needs_clarification', 'blocked', 'budget_exhausted', 'cancelled', 'failed', 'aborted', 'unknown',
    )),
    'veronica.delegation.mode': frozenset(('isolated', 'snapshot', 'explorer', 'reviewer', 'unknown')),
    'veronica.tool.source': frozenset(('builtin', 'external_mcp', 'module', 'unknown')),
    'veronica.verifier.status': frozenset(('passed', 'failed', 'skipped', 'unsupported', 'unknown')),
    'veronica.completion_gate.phase': frozenset(('nudge', 'final', 'unknown')),
    'veronica.guard.action': frozenset(('allow', 'warning', 'block', 'unknown')),
    'gen_ai.operation.name': frozenset(('chat', 'execute_tool', 'invoke_agent', 'unknown')),
    'gen_ai.provider.name': VALID_PROVIDER_KINDS,
    'gen_ai.system': VALID_PROVIDER_KINDS,
}

_VALID_GUARD_REASONS: FrozenSet[str] = frozenset((
    'repeated_equivalent_failure',
    'sandbox_env_constraint_loop',
    'sandbox_env_constraint',
    'source_access_blocked',
    'repeated_same_error',
    'oscillating_failure_loop',
    'no_progress_streak',
    'no_effective_progress',
    'claim_cleanup_failed',
    'tool_not_declared',
    'unknown',
))

_VALID_COMPLETION_GATE_UNMET_REASONS: FrozenSet[str] = frozenset((
    'unfinished_plan_steps',
    'blocked_plan_steps',
    'trailing_tool_failure',
    'unrepaired_artifact_rejection',
    'unrepaired_verification_defects',
    'stale_verification_evidence',
    'unverified_skill_deliverable',
    'incomplete_prose_admitted',
    'stop_reason_step_cap',
    'stop_reason_stagnation_handoff',
    'stop_reason_no_effective_progress',
    'stop_reason_other',
    'output_truncated',
    'unknown',
))

_VALID_CAP_CONSTRAINTS: FrozenSet[str] = frozenset((
    'model_compat', 'fallback_compat', 'context_window', 'grant_budget', 'hard_ceiling',
))

# Extra secret patterns layered on top of context_compaction.redact_sensitive_text.
_MAX_RAW_REDACT_CHARS = 8192
_PEM_RE = re.compile(r'-----BEGIN [A-Z0-9 ]+-----[\s\S]{0,4096}?-----END [A-Z0-9 ]+-----')
_UNCLOSED_PEM_RE = re.compile(r'-----BEGIN [A-Z0-9 ]+-----')
_JWT_RE = re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b')
_AWS_KEY_RE = re.compile(r'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b')
_GOOGLE_KEY_RE = re.compile(r'\bAIza[0-9A-Za-z_-]{20,}\b')
_PREFIX_KEY_RE = re.compile(r'\b(?:sk|pk|lf|ghp|gho|ghu|ghs|ghr|xoxb|xoxp|glpat|github_pat)[-_][A-Za-z0-9._-]{8,}\b')
_AUTH_HDR_RE = re.compile(r'(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{8,}')
_DSN_CRED_RE = re.compile(r'([a-zA-Z][a-zA-Z0-9+.-]{1,15}://)([^:@/\s"<>]+):([^@/\s"<>]+)@')
_URL_USERINFO_RE = re.compile(r'([a-zA-Z][a-zA-Z0-9+.-]{1,15}://)([^@/\s"<>]+)@')
_URL_QUERY_OR_FRAG_RE = re.compile(r'(?i)\b([a-z][a-z0-9+.-]{1,15}://[^\s"<>?#]+)([?#][^\s"<>]+)')
_URL_RESIDUAL_CHECK_RE = re.compile(r'(?i)\b[a-z][a-z0-9+.-]{1,15}://[^\s"<>]+')
_QUERY_SECRET_RE = re.compile(
    r'(?i)([?&](?:token|api[_-]?key|x[_-]?api[_-]?key|apikey|key|secret|client[_-]?secret|'
    r'webhook[_-]?secret|signing[_-]?secret|secret[_-]?key|access[_-]?key|private[_-]?key|'
    r'sig|signature|x-amz-signature|x-amz-security-token|password|passwd|pwd|auth|'
    r'access[_-]?token|refresh[_-]?token|id[_-]?token|auth[_-]?token|session[_-]?token|session[_-]?id)=)[^&\s#]+'
)
# Unanchored high-signal token patterns used ONLY when obfuscation (control/format chars or escapes) is present,
# preventing control-char removal from defeating leading word-boundary anchors (`prefix\x00sk-...`, `prefix\ngh\tp_...`,
# `prefix\x00Bea\x00rer ...`).
_CTRL_OPT = r'[\x00-\x1f\x7f]*'
_OBFUSCATED_INLINE_SECRET_RES = (
    re.compile(r'(?:sk|pk|lf|ghp|gho|ghu|ghs|ghr|xoxb|xoxp|glpat|github_pat)[-_][A-Za-z0-9._-]{8,}'),
    re.compile(r'(?:AKIA|ASIA)[0-9A-Z]{16}'),
    re.compile(r'AIza[0-9A-Za-z_-]{20,}'),
    re.compile(r'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'),
    re.compile(r'(?i)(?:Bearer|Basic)\s+[A-Za-z0-9+/=._-]{8,}'),
    re.compile(
        r'(?i)(?:'
        + f'b{_CTRL_OPT}e{_CTRL_OPT}a{_CTRL_OPT}r{_CTRL_OPT}e{_CTRL_OPT}r'
        + '|'
        + f'b{_CTRL_OPT}a{_CTRL_OPT}s{_CTRL_OPT}i{_CTRL_OPT}c'
        + r')[\s\x00-\x1f\x7f]+(?:[A-Za-z0-9+/=._-][\x00-\x1f\x7f]*){8,}'
    ),
    _DSN_CRED_RE,
    _URL_USERINFO_RE,
    _URL_QUERY_OR_FRAG_RE,
    _QUERY_SECRET_RE,
    _UNCLOSED_PEM_RE,
)
_MAX_TOKEN_SCAN_NODES = 64
_MAX_TOKEN_SCAN_LEAF_CHARS = 4096
_MAX_TOKEN_SCAN_TOTAL_CHARS = 4096
_PROTECTED_REASONING_MARKER_RE = re.compile(
    r'(?i)(?:reasoning_content|internal_reasoning|thinking_delta|reasoning_opaque)'
)
_SENSITIVE_STRUCTURED_KEY_RE = re.compile(
    r'(?i)(?:^|[\s,{(\[;"\'])(?:'
    r'[A-Za-z0-9._-]*?(?:password|passwd|secret|api[_-]?key|access[_-]?key|'
    r'private[_-]?key|credential|authorization|cookie|bearer|'
    r'access[_-]?token|refresh[_-]?token|id[_-]?token|auth[_-]?token|session[_-]?token)'
    r'|token|pwd|apikey'
    r')["\']?\s*[:=]'
)
_SENSITIVE_OBJECT_KEY_EXACT = frozenset((
    'token', 'pwd', 'passwd', 'password', 'apikey', 'api_key', 'secret',
    'authorization', 'cookie', 'set-cookie', 'credential', 'credentials',
))
_TOKEN_CHAR_RE = re.compile(r'[A-Za-z0-9+/=_-]')
_TRAILING_PARTIAL_TOKEN_RE = re.compile(r'[A-Za-z0-9+/=_-]+\Z')
_TRAILING_LONG_TOKEN_RE = re.compile(r'[A-Za-z0-9+/=_-]{12,}\Z')


def _object_contains_sensitive_key(obj: Any, *, depth: int = 0) -> bool:
    if depth > 16:
        return True
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            ks = str(k).strip().lower()
            if _is_always_forbidden_key(ks) or ks in _SENSITIVE_OBJECT_KEY_EXACT:
                return True
            if _object_contains_sensitive_key(v, depth=depth + 1):
                return True
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            if _object_contains_sensitive_key(item, depth=depth + 1):
                return True
    return False


_UNICODE_HEX_ESCAPE_RE = re.compile(r'\\U([0-9a-fA-F]{8})|\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})')
_SIMPLE_CTRL_ESCAPE_RE = re.compile(r'\\([0ntr])')
_SIMPLE_CTRL_ESCAPE_MAP = {'0': '\x00', 'n': '\n', 't': '\t', 'r': '\r'}


def _decode_unicode_hex_escapes(raw: str, *, max_rounds: int = 4) -> str:
    """Iteratively decode bounded Unicode/hex and simple control escapes up to `max_rounds`."""
    cur = raw
    for _ in range(max_rounds):
        if '\\' not in cur:
            break

        def _repl(m: re.Match[str]) -> str:
            hex_s = m.group(1) or m.group(2) or m.group(3)
            cp = int(hex_s, 16)
            if 0 <= cp <= 0x10FFFF and not (0xD800 <= cp <= 0xDFFF):
                return chr(cp)
            return m.group(0)

        nxt = _UNICODE_HEX_ESCAPE_RE.sub(_repl, cur)
        nxt = _SIMPLE_CTRL_ESCAPE_RE.sub(lambda m: _SIMPLE_CTRL_ESCAPE_MAP[m.group(1)], nxt)
        if nxt == cur:
            break
        cur = nxt
    return cur


def _is_ctrl_or_format_char(ch: str) -> bool:
    code = ord(ch)
    return code < 32 or code == 127 or unicodedata.category(ch) in ('Cc', 'Cf')


def normalize_control_chars(raw: str) -> str:
    """Strip ASCII control chars (except tab/newline) and Unicode Cc/Cf format/control chars."""
    return ''.join(
        ch
        for ch in raw
        if ch in ('\n', '\t') or not _is_ctrl_or_format_char(ch)
    )


def strip_all_control_and_format_chars(raw: str) -> str:
    """Strip ALL ASCII control chars (including TAB/LF/CR/NUL) and Unicode Cc/Cf chars."""
    return ''.join(ch for ch in raw if not _is_ctrl_or_format_char(ch))


def _replace_control_and_format_with_space(raw: str) -> str:
    """Replace ALL ASCII control chars and Unicode Cc/Cf chars with a single ASCII space."""
    return ''.join(' ' if _is_ctrl_or_format_char(ch) else ch for ch in raw)


def has_any_control_or_format_char(raw: str) -> bool:
    """Return True if string contains any ASCII control char (including CR/LF/TAB/NUL) or Unicode Cc/Cf char."""
    return any(_is_ctrl_or_format_char(ch) for ch in raw)


def _expand_inspection_variants_checked(raw: str) -> Tuple[Tuple[str, ...], bool]:
    """Generate deduplicated inspection variants and report `unconverged=True` if nested escapes exceed 4 rounds."""
    if '\\' not in raw and not has_any_control_or_format_char(raw):
        return (raw,), False

    seen: List[str] = []
    unconverged = False

    def _add(val: str) -> None:
        if val not in seen:
            seen.append(val)

    def _fixed_point(transform: Any) -> str:
        nonlocal unconverged
        cur = raw
        converged = False
        for _ in range(4):
            dec_pre = _decode_unicode_hex_escapes(cur)
            nxt = transform(dec_pre)
            dec_post = _decode_unicode_hex_escapes(nxt)
            _add(dec_pre)
            _add(nxt)
            _add(dec_post)
            if dec_post == cur:
                converged = True
                break
            cur = dec_post
        if not converged:
            # Verify whether one extra step still changes the string (true non-convergence -> fail-closed).
            probe = _decode_unicode_hex_escapes(transform(_decode_unicode_hex_escapes(cur)))
            if probe != cur:
                unconverged = True
        return cur

    cur_strip = _fixed_point(strip_all_control_and_format_chars)
    _fixed_point(normalize_control_chars)
    _fixed_point(_replace_control_and_format_with_space)

    for base in (raw, _decode_unicode_hex_escapes(raw), cur_strip):
        per_line = '\n'.join(
            strip_all_control_and_format_chars(line)
            for line in base.replace('\r', '\n').split('\n')
        )
        _add(base)
        _add(per_line)
        _add(_decode_unicode_hex_escapes(per_line))
    return tuple(seen), unconverged


def _expand_inspection_variants(raw: str) -> Tuple[str, ...]:
    variants, _ = _expand_inspection_variants_checked(raw)
    return variants


def _exceeds_scan_budget(candidate: Any, budget: List[int], *, depth: int = 0) -> bool:
    """Pure O(1)-per-node length/size pre-check running BEFORE any string normalization."""
    if depth > 16 or budget[0] <= 0 or budget[1] < 0:
        return True
    budget[0] -= 1
    if candidate is None or isinstance(candidate, bool):
        return False
    if isinstance(candidate, Mapping):
        if len(candidate) > _MAX_TOKEN_SCAN_NODES:
            return True
        for k, v in candidate.items():
            if _exceeds_scan_budget(k, budget, depth=depth + 1):
                return True
            if _exceeds_scan_budget(v, budget, depth=depth + 1):
                return True
        return False
    if isinstance(candidate, (list, tuple, set, frozenset)):
        if len(candidate) > _MAX_TOKEN_SCAN_NODES:
            return True
        for item in candidate:
            if _exceeds_scan_budget(item, budget, depth=depth + 1):
                return True
        return False
    if isinstance(candidate, str):
        n = len(candidate)
    else:
        n = len(str(candidate))
    if n > _MAX_TOKEN_SCAN_LEAF_CHARS:
        return True
    budget[1] -= n
    return budget[1] < 0


def contains_normalized_token(
    candidate: Any,
    secret_token: str,
    *,
    _depth: int = 0,
    _budget: Optional[List[int]] = None,
    _tok_variants: Optional[Tuple[str, ...]] = None,
) -> bool:
    """Recursively check whether `secret_token` appears in `candidate` with strict O(1) size/work bounds.

    Fail-closed on oversized `secret_token` or string leaves, unconverged nested escapes,
    deep nesting (`> 16`), or containers exceeding cumulative node/character budgets BEFORE
    running any string normalization so optional telemetry can never stall synchronous callers.
    """
    if _tok_variants is None:
        if isinstance(secret_token, str):
            if len(secret_token) > _MAX_TOKEN_SCAN_LEAF_CHARS:
                return True
            raw_tok = secret_token.strip()
        else:
            if secret_token is None:
                return False
            s_tok = str(secret_token)
            if len(s_tok) > _MAX_TOKEN_SCAN_LEAF_CHARS:
                return True
            raw_tok = s_tok.strip()
        if not raw_tok:
            return False
        if has_any_control_or_format_char(raw_tok):
            stripped_tok = strip_all_control_and_format_chars(raw_tok).strip()
            _tok_variants = tuple(dict.fromkeys((raw_tok, stripped_tok)))
        else:
            _tok_variants = (raw_tok,)
        # Pre-validate total container node + char budget BEFORE performing any string normalization!
        if _exceeds_scan_budget(candidate, [_MAX_TOKEN_SCAN_NODES, _MAX_TOKEN_SCAN_TOTAL_CHARS]):
            return True
    if _budget is None:
        _budget = [_MAX_TOKEN_SCAN_NODES, _MAX_TOKEN_SCAN_TOTAL_CHARS]
    if _depth > 16 or _budget[0] <= 0 or _budget[1] < 0:
        return True
    _budget[0] -= 1
    if candidate is None or isinstance(candidate, bool):
        return False
    if isinstance(candidate, Mapping):
        if len(candidate) > _MAX_TOKEN_SCAN_NODES:
            return True
        for k, v in candidate.items():
            if contains_normalized_token(k, '', _depth=_depth + 1, _budget=_budget, _tok_variants=_tok_variants):
                return True
            if contains_normalized_token(v, '', _depth=_depth + 1, _budget=_budget, _tok_variants=_tok_variants):
                return True
        return False
    if isinstance(candidate, (list, tuple, set, frozenset)):
        if len(candidate) > _MAX_TOKEN_SCAN_NODES:
            return True
        for item in candidate:
            if contains_normalized_token(item, '', _depth=_depth + 1, _budget=_budget, _tok_variants=_tok_variants):
                return True
        return False

    if isinstance(candidate, str):
        if len(candidate) > _MAX_TOKEN_SCAN_LEAF_CHARS:
            return True
        s = candidate
    else:
        s = str(candidate)
        if len(s) > _MAX_TOKEN_SCAN_LEAF_CHARS:
            return True
    if not s:
        return False
    _budget[1] -= len(s)
    if _budget[1] < 0:
        return True
    variants, unconverged = _expand_inspection_variants_checked(s)
    if unconverged:
        return True
    for cand_v in variants:
        for tok in _tok_variants:
            if tok and tok in cand_v:
                return True
    return False


def _has_structured_secret(raw: str) -> bool:
    variants = _expand_inspection_variants(raw)
    for candidate in variants:
        if _SENSITIVE_STRUCTURED_KEY_RE.search(candidate):
            return True
    for candidate in variants:
        for open_ch, close_ch in (('{', '}'), ('[', ']')):
            first = candidate.find(open_ch)
            last = candidate.rfind(close_ch)
            if first != -1 and last > first:
                frag = candidate[first:last + 1]
                parsed: Any = None
                try:
                    parsed = json.loads(frag)
                except Exception:
                    try:
                        parsed = ast.literal_eval(frag)
                    except Exception:
                        parsed = None
                if parsed is not None and _object_contains_sensitive_key(parsed):
                    return True
    return False


def _apply_all_secret_redactions(text: str) -> str:
    """Single canonical inline secret redaction pipeline shared by redaction and obfuscation checks."""
    out = redact_sensitive_text(text)
    out = _PEM_RE.sub('[REDACTED_PEM]', out)
    out = _JWT_RE.sub('[REDACTED_JWT]', out)
    out = _AWS_KEY_RE.sub('[REDACTED_AWS_KEY]', out)
    out = _GOOGLE_KEY_RE.sub('[REDACTED_API_KEY]', out)
    out = _PREFIX_KEY_RE.sub('[REDACTED_KEY]', out)
    out = _AUTH_HDR_RE.sub('[REDACTED_AUTH]', out)
    out = _DSN_CRED_RE.sub(r'\1[REDACTED]:[REDACTED]@', out)
    out = _URL_USERINFO_RE.sub(r'\1[REDACTED]@', out)
    out = _URL_QUERY_OR_FRAG_RE.sub(r'\1?[REDACTED_QUERY]', out)
    out = _QUERY_SECRET_RE.sub(r'\1[REDACTED]', out)
    return out


def _has_unredacted_url_sensitive_parts(text: str) -> bool:
    """Fail-closed check ensuring no URL in redacted output retains unredacted userinfo, query, or fragment (P1-B)."""
    for match in _URL_RESIDUAL_CHECK_RE.finditer(text):
        url_tok = match.group(0)
        after_scheme = url_tok.split('://', 1)[1]
        # Strip allowed redacted query placeholder before checking for residual '?' or '#'.
        check_tok = after_scheme.replace('?[REDACTED_QUERY]', '')
        if '?' in check_tok or '#' in check_tok:
            return True
        authority = check_tok.split('/', 1)[0]
        if '@' in authority:
            userinfo = authority.rsplit('@', 1)[0]
            if userinfo not in ('[REDACTED]', '[REDACTED]:[REDACTED]'):
                return True
    return False


def _contains_any_inline_secret(text: str) -> bool:
    return bool(_UNCLOSED_PEM_RE.search(text)) or _apply_all_secret_redactions(text) != text


def redact_and_bound_text(raw: str, *, max_bytes: int = 1024) -> Tuple[str, bool]:
    """Bounded, fail-closed secret redaction and UTF-8 truncation for `dev_whitebox`.

    Returns `(safe_text, dropped_uncertain)`.
    - Inspects raw, space-separated control-char, control-stripped, and bounded multi-round
      escape-decoded variants BEFORE redacting so embedded NUL/CR/TAB/LF/ZWSP/unicode-hex escapes
      cannot evade credential/reasoning detection or break word boundaries.
    - Fail-closed drops the entire field if `len(raw) > _MAX_RAW_REDACT_CHARS` (8192 chars),
      if ANY protected reasoning marker or structured credential key appears in any variant,
      if an unclosed PEM header remains, OR if obfuscation (control/format chars or escape sequences)
      conceals an inline credential matched by the unified redaction pipeline.
    - When UTF-8 truncation slices across ANY token (even 1-11 chars before the cut point),
      strips the ENTIRE partial trailing token (or drops the field if nothing safe remains).
    """
    if not isinstance(raw, str):
        return '', True
    if len(raw) > _MAX_RAW_REDACT_CHARS:
        return '', True
    eff_max = max(64, min(1024, int(max_bytes)))
    variants, unconverged = _expand_inspection_variants_checked(raw)
    if unconverged:
        return '', True
    for cand in variants:
        if _PROTECTED_REASONING_MARKER_RE.search(cand):
            return '', True
    if _has_structured_secret(raw):
        return '', True

    clean_raw = normalize_control_chars(raw)
    decoded = _decode_unicode_hex_escapes(raw)
    has_ctrl_or_escape = has_any_control_or_format_char(raw) or (decoded != raw)
    if has_ctrl_or_escape:
        # Fail-closed drop if ANY control-char / whitespace-control / escape variant reveals a credential
        # (including unanchored high-signal token prefixes when control chars could collapse word boundaries).
        for cand in variants:
            if _contains_any_inline_secret(cand) or any(p.search(cand) for p in _OBFUSCATED_INLINE_SECRET_RES):
                return '', True

    text = _apply_all_secret_redactions(clean_raw)
    # Fail-closed (P0-6 / P1-B): drop entire field if unclosed PEM or unredacted URL userinfo/query/fragment remains!
    if _UNCLOSED_PEM_RE.search(text) or _has_unredacted_url_sensitive_parts(text):
        return '', True
    # Re-verify no control-stripped form of the redacted output still contains a secret!
    stripped_out = strip_all_control_and_format_chars(text)
    if _contains_any_inline_secret(stripped_out):
        return '', True
    text = normalize_control_chars(text)

    enc = text.encode('utf-8')
    if len(enc) <= eff_max:
        return text, False

    budget = max(32, eff_max - 16)
    prefix = enc[:budget].decode('utf-8', 'ignore')
    # Determine the first character immediately following `prefix` in `text`.
    next_char = text[len(prefix):len(prefix) + 1]
    cut_mid_token = bool(prefix and next_char and _TOKEN_CHAR_RE.match(prefix[-1]) and _TOKEN_CHAR_RE.match(next_char))
    if cut_mid_token or _TRAILING_LONG_TOKEN_RE.search(prefix):
        stripped = _TRAILING_PARTIAL_TOKEN_RE.sub('', prefix).rstrip()
        if not stripped:
            return '', True
        out = stripped + ' ...[truncated]'
    else:
        out = prefix.rstrip() + ' ...[truncated]'
    if len(out.encode('utf-8')) > eff_max:
        return '', True
    return out, False


@dataclass(frozen=True)
class ExportAuthRequest:
    """BP03R2 export authorization input binding exact source, tenant scope, classification, destination, and governance refs."""

    source_id: str
    source_cut: str
    field_set_digest: str
    purpose: str
    classification_refs: Tuple[str, ...]
    export_eligibility_ref: str
    handling_decision_ref: str
    operation_auth_ref: str
    representation: str
    profile: str
    destination_id: str
    policy_version: str
    parent_allowed: bool
    destination_is_local_or_private: bool = False
    tenant_id: str = ''
    tenant_bucket: str = ''

    def estimated_bytes(self) -> int:
        cls_bytes = sum(len(c.encode('utf-8')) + 8 for c in self.classification_refs)
        return (
            128
            + cls_bytes
            + len(self.source_id.encode('utf-8'))
            + len(self.source_cut.encode('utf-8'))
            + len(self.field_set_digest.encode('utf-8'))
            + len(self.purpose.encode('utf-8'))
            + len(self.representation.encode('utf-8'))
            + len(self.profile.encode('utf-8'))
            + len(self.policy_version.encode('utf-8'))
            + len(self.export_eligibility_ref.encode('utf-8'))
            + len(self.handling_decision_ref.encode('utf-8'))
            + len(self.operation_auth_ref.encode('utf-8'))
            + len(self.destination_id.encode('utf-8'))
            + len(self.tenant_id.encode('utf-8'))
            + len(self.tenant_bucket.encode('utf-8'))
        )


@dataclass(frozen=True)
class ExportAuthDecision:
    """Fail-closed export authorization outcome."""

    allowed: bool
    outcome: str  # 'eligible_and_allowed' | 'denied' | 'unresolved'
    reason: str
    policy_version: str
    expires_at_monotonic: Optional[float] = None
    bound_source_id: str = ''
    bound_tenant_id: str = ''

    def is_currently_valid(
        self,
        *,
        expected_policy_version: str,
        now_monotonic: Optional[float] = None,
        expected_source_id: Optional[str] = None,
        expected_tenant_id: Optional[str] = None,
    ) -> bool:
        if not self.allowed or self.outcome != 'eligible_and_allowed':
            return False
        if self.policy_version != expected_policy_version:
            return False
        if self.bound_source_id and expected_source_id is not None and self.bound_source_id != expected_source_id:
            return False
        if self.bound_tenant_id and expected_tenant_id is not None and self.bound_tenant_id != expected_tenant_id:
            return False
        if self.expires_at_monotonic is not None:
            if (
                isinstance(self.expires_at_monotonic, bool)
                or not isinstance(self.expires_at_monotonic, (int, float))
                or not math.isfinite(float(self.expires_at_monotonic))
            ):
                return False
            now = time.monotonic() if now_monotonic is None else now_monotonic
            if (
                isinstance(now, bool)
                or not isinstance(now, (int, float))
                or not math.isfinite(float(now))
                or float(now) >= float(self.expires_at_monotonic)
            ):
                return False
        return True


@runtime_checkable
class TelemetryExportAuthorizer(Protocol):
    """Port validating current BP03R2 export eligibility, handling, and final authorization.

    Non-blocking contract:
    - Implementations MUST evaluate purely from local in-memory policy snapshots with sub-millisecond
      latency and MUST NOT perform blocking network/database I/O on caller or exporter threads.
    - Callers wrap untrusted/custom authorizers in `authorize_export_bounded(...)` so stalled or
      failing implementations fail closed without blocking business execution or lifecycle drain.
    """

    def authorize_export(self, request: ExportAuthRequest) -> ExportAuthDecision:
        ...


def authorize_export_bounded(
    authorizer: TelemetryExportAuthorizer,
    request: ExportAuthRequest,
    *,
    sem: threading.Semaphore,
    timeout_seconds: float = 0.15,
    deadline_monotonic: Optional[float] = None,
    abort_event: Optional[threading.Event] = None,
    deadline_getter: Optional[Callable[[], Optional[float]]] = None,
) -> ExportAuthDecision:
    """Execute `authorizer.authorize_export(request)` fail-closed with bounded latency and concurrency.

    Only EXACT built-in pure-memory stdlib authorizer classes (`DenyAllExportAuthorizer`,
    `PrototypeDeploymentExportAuthorizer` — never subclasses) take the direct fast path (P1-D).
    All custom or subclassed authorizers execute under a bounded semaphore + daemon timeout so
    a hanging policy lookup never blocks request threads or prevents `RuntimeLifecycleManager` drain.
    """
    if type(authorizer) in (DenyAllExportAuthorizer, PrototypeDeploymentExportAuthorizer):
        try:
            dec = authorizer.authorize_export(request)
            if isinstance(dec, ExportAuthDecision):
                return dec
        except Exception:
            pass
        return ExportAuthDecision(
            allowed=False,
            outcome='unresolved',
            reason='authorizer_error',
            policy_version=request.policy_version,
        )

    eff_timeout = max(0.005, float(timeout_seconds))
    eff_dl = float(deadline_monotonic) if deadline_monotonic is not None else None
    if deadline_getter is not None:
        dyn_dl = deadline_getter()
        if dyn_dl is not None:
            eff_dl = float(dyn_dl) if eff_dl is None else min(eff_dl, float(dyn_dl))
    if eff_dl is not None:
        rem = eff_dl - time.monotonic()
        if rem <= 0.0:
            return ExportAuthDecision(
                allowed=False,
                outcome='unresolved',
                reason='authorizer_deadline_exceeded',
                policy_version=request.policy_version,
            )
        eff_timeout = min(eff_timeout, rem)

    if not sem.acquire(blocking=False):
        return ExportAuthDecision(
            allowed=False,
            outcome='unresolved',
            reason='authorizer_busy',
            policy_version=request.policy_version,
        )

    done = threading.Event()
    result_box: List[Any] = []

    def _run() -> None:
        try:
            result_box.append(authorizer.authorize_export(request))
        except Exception:
            result_box.append(None)
        finally:
            done.set()
            sem.release()

    try:
        t = threading.Thread(target=_run, name='veronica-otlp-auth', daemon=True)
        t.start()
    except Exception:
        sem.release()
        return ExportAuthDecision(
            allowed=False,
            outcome='unresolved',
            reason='authorizer_spawn_failed',
            policy_version=request.policy_version,
        )

    wait_end = time.monotonic() + eff_timeout
    while True:
        if deadline_getter is not None:
            dyn_dl = deadline_getter()
            if dyn_dl is not None:
                wait_end = min(wait_end, float(dyn_dl))
        rem_w = wait_end - time.monotonic()
        if rem_w <= 0.0:
            break
        step = min(0.02, rem_w) if (abort_event is not None or deadline_getter is not None) else rem_w
        if done.wait(timeout=step):
            break
        if abort_event is not None and abort_event.is_set():
            dyn_now = deadline_getter() if deadline_getter is not None else eff_dl
            if dyn_now is None or time.monotonic() >= float(dyn_now):
                break

    if done.is_set() and result_box and isinstance(result_box[0], ExportAuthDecision):
        return result_box[0]
    return ExportAuthDecision(
        allowed=False,
        outcome='unresolved',
        reason='authorizer_timeout' if not done.is_set() else 'authorizer_error',
        policy_version=request.policy_version,
    )


def read_revocation_version_bounded(
    authorizer: TelemetryExportAuthorizer,
    *,
    sem: threading.Semaphore,
    timeout_seconds: float = 0.15,
    deadline_monotonic: Optional[float] = None,
    abort_event: Optional[threading.Event] = None,
    deadline_getter: Optional[Callable[[], Optional[float]]] = None,
) -> Tuple[bool, Any]:
    """Read optional `authorizer.revocation_version()` fail-closed `(ok, version)`.

    Uses `inspect.getattr_static` on custom/subclassed authorizers so even a blocking `@property`
    or `__getattr__` on `revocation_version` executes strictly inside the bounded daemon thread (P1-D).
    Returns `(True, None)` when no `revocation_version` attribute exists.
    Returns `(False, None)` whenever accessing or invoking `revocation_version` raises, hangs, or times out.
    """
    if type(authorizer) in (DenyAllExportAuthorizer, PrototypeDeploymentExportAuthorizer):
        fn = getattr(authorizer, 'revocation_version', None)
        if not callable(fn):
            return True, None
        try:
            return True, fn()
        except Exception:
            return False, None

    _missing = object()
    try:
        static_attr = inspect.getattr_static(authorizer, 'revocation_version', _missing)
        has_static = static_attr is not _missing
        has_dynamic_getattr = (
            inspect.getattr_static(type(authorizer), '__getattr__', _missing) is not _missing
            or inspect.getattr_static(type(authorizer), '__getattribute__', _missing) is not object.__getattribute__
        )
    except Exception:
        return False, None
    if not has_static and not has_dynamic_getattr:
        return True, None

    eff_timeout = max(0.005, float(timeout_seconds))
    eff_dl = float(deadline_monotonic) if deadline_monotonic is not None else None
    if deadline_getter is not None:
        dyn_dl = deadline_getter()
        if dyn_dl is not None:
            eff_dl = float(dyn_dl) if eff_dl is None else min(eff_dl, float(dyn_dl))
    if eff_dl is not None:
        rem = eff_dl - time.monotonic()
        if rem <= 0.0:
            return False, None
        eff_timeout = min(eff_timeout, rem)

    if not sem.acquire(blocking=False):
        return False, None

    done = threading.Event()
    result_box: List[Tuple[bool, Any]] = []

    def _run() -> None:
        try:
            # When `revocation_version` is statically declared, resolve via `object.__getattribute__`
            # (exact Python descriptor protocol: binds class descriptors/methods, leaves instance
            # callables like `obj.revocation_version = lambda: 7` unbound, and NEVER falls back to
            # `__getattr__` when a `@property` raises `AttributeError`) (P1-D).
            if has_static:
                fn = object.__getattribute__(authorizer, 'revocation_version')
                if not callable(fn):
                    result_box.append((False, None))
                else:
                    result_box.append((True, fn()))
            else:
                fn = getattr(authorizer, 'revocation_version', None)
                if fn is None:
                    result_box.append((True, None))
                elif not callable(fn):
                    result_box.append((False, None))
                else:
                    result_box.append((True, fn()))
        except Exception:
            result_box.append((False, None))
        finally:
            done.set()
            sem.release()

    try:
        t = threading.Thread(target=_run, name='veronica-otlp-auth-epoch', daemon=True)
        t.start()
    except Exception:
        sem.release()
        return False, None

    wait_end = time.monotonic() + eff_timeout
    while True:
        if deadline_getter is not None:
            dyn_dl = deadline_getter()
            if dyn_dl is not None:
                wait_end = min(wait_end, float(dyn_dl))
        rem_w = wait_end - time.monotonic()
        if rem_w <= 0.0:
            break
        step = min(0.02, rem_w) if (abort_event is not None or deadline_getter is not None) else rem_w
        if done.wait(timeout=step):
            break
        if abort_event is not None and abort_event.is_set():
            dyn_now = deadline_getter() if deadline_getter is not None else eff_dl
            if dyn_now is None or time.monotonic() >= float(dyn_now):
                break

    if done.is_set() and result_box:
        return result_box[0]
    return False, None


class DenyAllExportAuthorizer:
    """Default fail-closed authorizer denying all external telemetry exports."""

    def authorize_export(self, request: ExportAuthRequest) -> ExportAuthDecision:
        return ExportAuthDecision(
            allowed=False,
            outcome='denied',
            reason='denied_no_authorizer',
            policy_version=request.policy_version,
        )


class PrototypeDeploymentExportAuthorizer:
    """Explicit prototype-only authorizer restricted strictly to synthetic/local-dev scopes.

    Invariant (unbypassable AND):
    - `source_id` MUST start with a synthetic/prototype prefix (`proto:`, `dev:`, `test:`), AND
    - `local_dev_prototype_opt_in` MUST be True, AND
    - `destination_id` MUST be explicitly allowlisted, AND
    - `export_eligibility_ref`, `handling_decision_ref`, `operation_auth_ref`, and
      `classification_refs` MUST be non-empty and match expected policy bindings, AND
    - `parent_allowed` MUST be True.
    Production business data MUST NOT use this class and requires injecting a real BP03R2 authorizer.
    """

    prototype_only: bool = True

    def __init__(
        self,
        *,
        allowed_destination_ids: Sequence[str],
        policy_version: str = 'v1',
        local_dev_prototype_opt_in: bool = False,
        allow_dev_whitebox: bool = False,
        allowed_source_prefixes: Sequence[str] = SYNTHETIC_PROTOTYPE_SOURCE_PREFIXES,
        allowed_eligibility_refs: Sequence[str] = tuple(DEFAULT_PROTOTYPE_ELIGIBILITY_REFS),
        allowed_handling_refs: Sequence[str] = tuple(DEFAULT_PROTOTYPE_HANDLING_REFS),
        allowed_operation_auth_refs: Sequence[str] = tuple(DEFAULT_PROTOTYPE_OP_AUTH_REFS),
        ttl_seconds: Optional[float] = None,
    ) -> None:
        self._allowed_destinations = frozenset(d.strip() for d in allowed_destination_ids if str(d).strip())
        self._policy_version = str(policy_version).strip() or 'v1'
        self._opt_in = bool(local_dev_prototype_opt_in)
        self._allow_dev_whitebox = bool(allow_dev_whitebox)
        self._allowed_prefixes = tuple(
            p for p in allowed_source_prefixes if p in SYNTHETIC_PROTOTYPE_SOURCE_PREFIXES
        )
        self._allowed_elig_refs = frozenset(r.strip() for r in allowed_eligibility_refs if str(r).strip())
        self._allowed_hand_refs = frozenset(r.strip() for r in allowed_handling_refs if str(r).strip())
        self._allowed_op_refs = frozenset(r.strip() for r in allowed_operation_auth_refs if str(r).strip())
        if ttl_seconds is not None:
            if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, (int, float)):
                raise ValueError('telemetry-auth-invalid-ttl')
            ttl_f = float(ttl_seconds)
            if not math.isfinite(ttl_f) or ttl_f <= 0.0:
                raise ValueError('telemetry-auth-invalid-ttl')
            self._expires_at: Optional[float] = time.monotonic() + ttl_f
        else:
            self._expires_at = None
        self._revoked = False
        self._epoch = 0

    def revocation_version(self) -> int:
        """Monotonic version bumped on revocation so mixed-batch checks detect mid-loop revocations (P0-3)."""
        return self._epoch

    def revoke(self) -> None:
        """Immediately revoke all subsequent and queued-batch exports."""
        self._revoked = True
        self._epoch += 1

    def authorize_export(self, request: ExportAuthRequest) -> ExportAuthDecision:
        if self._revoked:
            return ExportAuthDecision(False, 'denied', 'denied_revoked', self._policy_version)
        if not self._opt_in:
            return ExportAuthDecision(False, 'denied', 'denied_prototype_opt_in_required', self._policy_version)
        if not request.parent_allowed:
            return ExportAuthDecision(False, 'denied', 'denied_parent_restricted', self._policy_version)
        # P0-1: Prototype authorizer NEVER permits public internet destinations.
        if not request.destination_is_local_or_private:
            return ExportAuthDecision(False, 'denied', 'denied_prototype_public_destination_forbidden', self._policy_version)
        if request.purpose not in VALID_EXPORT_PURPOSES:
            return ExportAuthDecision(False, 'denied', 'denied_invalid_purpose', self._policy_version)
        if request.representation not in VALID_REPRESENTATIONS:
            return ExportAuthDecision(False, 'denied', 'denied_invalid_representation', self._policy_version)
        if request.policy_version != self._policy_version:
            return ExportAuthDecision(False, 'denied', 'denied_policy_version_mismatch', self._policy_version)
        if request.destination_id not in self._allowed_destinations:
            return ExportAuthDecision(False, 'denied', 'denied_destination_mismatch', self._policy_version)
        # P0-2: Governance refs must match explicitly registered prototype decision refs.
        expected_cls = ('zero_pii_telemetry',) if request.profile == 'prod_zero_pii' else ('redacted_dev_diagnostic',)
        if not (
            request.export_eligibility_ref in self._allowed_elig_refs
            and request.handling_decision_ref in self._allowed_hand_refs
            and request.operation_auth_ref in self._allowed_op_refs
            and request.source_cut.strip()
            and request.field_set_digest.strip()
            and request.classification_refs == expected_cls
        ):
            return ExportAuthDecision(False, 'unresolved', 'denied_missing_or_unregistered_governance_binding', self._policy_version)
        # Unbypassable synthetic/prototype scope requirement (AND, never bypassed by opt-in).
        if not self._allowed_prefixes or not any(request.source_id.startswith(p) for p in self._allowed_prefixes):
            return ExportAuthDecision(False, 'denied', 'denied_non_synthetic_prototype_source', self._policy_version)
        if request.profile == 'dev_whitebox' and not self._allow_dev_whitebox:
            return ExportAuthDecision(False, 'denied', 'denied_dev_whitebox_not_permitted', self._policy_version)
        if self._expires_at is not None and time.monotonic() >= self._expires_at:
            return ExportAuthDecision(False, 'denied', 'denied_expired', self._policy_version, self._expires_at)
        return ExportAuthDecision(
            allowed=True,
            outcome='eligible_and_allowed',
            reason='approved_prototype_synthetic_policy',
            policy_version=self._policy_version,
            expires_at_monotonic=self._expires_at,
            bound_source_id=request.source_id,
            bound_tenant_id=request.tenant_id,
        )


def _is_always_forbidden_key(key: str) -> bool:
    low = key.lower()
    return any(sub in low for sub in ALWAYS_FORBIDDEN_KEY_SUBSTRINGS)


def normalize_guard_reason(raw: Any) -> str:
    """Normalize loop-guard and claim-cleanup reasons into a closed zero-PII vocabulary."""
    if not isinstance(raw, str):
        return 'unknown'
    norm = raw.strip().lower().replace('-', '_')
    if norm in _VALID_GUARD_REASONS:
        return norm
    return 'unknown'


def normalize_completion_gate_unmet_reasons(raw: Any) -> Optional[Tuple[str, ...]]:
    """Normalize completion-gate unmet reasons strictly into a bounded closed tuple."""
    if not isinstance(raw, (list, tuple)):
        return None
    out: List[str] = []
    for item in raw[:16]:
        if not isinstance(item, str):
            mapped = 'unknown'
        else:
            s = item.strip().lower()
            if s.startswith('stop_reason:'):
                sub = s.removeprefix('stop_reason:').strip().replace('-', '_')
                if sub == 'step_cap':
                    mapped = 'stop_reason_step_cap'
                elif sub == 'stagnation_handoff':
                    mapped = 'stop_reason_stagnation_handoff'
                elif sub == 'no_effective_progress':
                    mapped = 'stop_reason_no_effective_progress'
                else:
                    mapped = 'stop_reason_other'
            elif s in _VALID_COMPLETION_GATE_UNMET_REASONS:
                mapped = s
            else:
                mapped = 'unknown'
        if mapped not in out:
            out.append(mapped)
    return tuple(out)


def _project_typed_structured_attr(key: str, val: Any) -> Tuple[bool, Optional[AttrValue]]:
    """Enforce identical strict scalar/enum/tuple type rules across prod_zero_pii and dev_whitebox."""
    if key in _STRICT_BOOL_ATTR_KEYS:
        return True, (val if type(val) is bool else None)
    if key in _STRICT_NONNEG_INT_ATTR_KEYS:
        return True, (val if (type(val) is int and 0 <= val <= INT64_MAX) else None)
    if key in _STRICT_UNIT_RATIO_ATTR_KEYS:
        if type(val) in (int, float) and math.isfinite(float(val)):
            return True, max(0.0, min(1.0, float(val)))
        return True, None
    if key == 'veronica.guard.reason':
        return True, normalize_guard_reason(val)
    if key == 'veronica.budget.cap_constraints':
        if isinstance(val, (list, tuple)):
            return True, tuple(str(x) for x in val[:16] if isinstance(x, str) and str(x) in _VALID_CAP_CONSTRAINTS)
        return True, None
    if key == 'gen_ai.response.finish_reasons':
        allowed_fr = _PROD_CLOSED_ENUM_VALUES['veronica.finish_reason']
        if isinstance(val, (list, tuple)):
            return True, tuple(
                str(x).strip() if (isinstance(x, str) and str(x).strip() in allowed_fr) else 'unknown'
                for x in val[:4]
            )
        return True, None
    if key == 'veronica.completion_gate.unmet_reasons':
        return True, normalize_completion_gate_unmet_reasons(val)
    if key in _PROD_CLOSED_ENUM_VALUES:
        s = val.strip() if isinstance(val, str) else ''
        return True, (s if s in _PROD_CLOSED_ENUM_VALUES[key] else 'unknown')
    return False, None


def _enforce_atomic_attr_groups(attrs_map: Dict[str, AttrValue]) -> None:
    """Prevent `max_attributes_per_span` truncation from splitting correlated usage/cache groups."""
    if 'gen_ai.usage.cache_read.input_tokens' in attrs_map:
        in_val = attrs_map.get('gen_ai.usage.input_tokens')
        cache_val = attrs_map.get('gen_ai.usage.cache_read.input_tokens')
        if type(in_val) is not int or type(cache_val) is not int:
            attrs_map.pop('gen_ai.usage.cache_read.input_tokens', None)
        else:
            clamped = min(cache_val, max(0, in_val))
            if clamped <= 0:
                attrs_map.pop('gen_ai.usage.cache_read.input_tokens', None)
            else:
                attrs_map['gen_ai.usage.cache_read.input_tokens'] = clamped
    present_trio = [k for k in _HARVEST_CACHE_TRIO_KEYS if k in attrs_map]
    if present_trio and len(present_trio) != len(_HARVEST_CACHE_TRIO_KEYS):
        for k in _HARVEST_CACHE_TRIO_KEYS:
            attrs_map.pop(k, None)


def _project_prod_attr(
    key: str,
    val: Any,
    *,
    known_safe_models: FrozenSet[str],
    known_safe_offerings: FrozenSet[str],
    known_safe_providers: FrozenSet[str],
) -> Optional[AttrValue]:
    if key not in PROD_ZERO_PII_ALLOWED_ATTR_KEYS or _is_always_forbidden_key(key):
        return None
    if key in ('gen_ai.request.model', 'gen_ai.response.model'):
        s = val.strip() if isinstance(val, str) else ''
        return s if (s and s in known_safe_models) else 'unregistered_model'
    if key == 'veronica.offering_id':
        s = val.strip() if isinstance(val, str) else ''
        return s if (s and s in known_safe_offerings) else 'unregistered_offering'
    if key == 'veronica.provider_id':
        s = val.strip() if isinstance(val, str) else ''
        return s if (s and s in known_safe_providers) else 'unregistered_provider'
    if key == 'veronica.tool_name':
        s = val.strip() if isinstance(val, str) else ''
        return s if s in BUILTIN_TOOL_NAMES else 'custom_tool'
    if key == 'veronica.anomaly_code':
        ac = sanitize_anomaly_code(str(val))
        return ac if ac else None
    if key == 'veronica.code_anchor':
        from veronica.telemetry.model import ANCHOR_REGISTRY
        s = val.strip() if isinstance(val, str) else ''
        return s if s in ANCHOR_REGISTRY.values() else None
    if key == 'veronica.stage':
        from veronica.telemetry.model import ANCHOR_REGISTRY
        s = val.strip() if isinstance(val, str) else ''
        return s if s in ANCHOR_REGISTRY else 'internal'
    handled, typed_val = _project_typed_structured_attr(key, val)
    if handled:
        return typed_val
    return None


def _is_allowed_dev_attr_key(key: str) -> bool:
    """Restrict dev_whitebox attribute keys strictly to closed safe schema keys (no open suffixes, P0-6)."""
    if not _SAFE_DEV_KEY_RE.match(key) or _is_always_forbidden_key(key):
        return False
    return key in PROD_ZERO_PII_ALLOWED_ATTR_KEYS or key in _DEV_ALLOWED_EXTRA_KEYS


def _project_dev_attr(key: str, val: Any, *, max_attr_bytes: int) -> Optional[AttrValue]:
    if not _is_allowed_dev_attr_key(key):
        return None
    # Enforce closed-domain & strict scalar/tuple type validation for shared platform fields even in dev_whitebox.
    if key == 'veronica.stage':
        from veronica.telemetry.model import ANCHOR_REGISTRY
        s = val.strip() if isinstance(val, str) else ''
        return s if s in ANCHOR_REGISTRY else 'internal'
    if key == 'veronica.code_anchor':
        from veronica.telemetry.model import ANCHOR_REGISTRY
        s = val.strip() if isinstance(val, str) else ''
        return s if s in ANCHOR_REGISTRY.values() else None
    if key == 'veronica.anomaly_code':
        ac = sanitize_anomaly_code(str(val))
        return ac if ac else None
    handled, typed_val = _project_typed_structured_attr(key, val)
    if handled:
        return typed_val
    eff_max = max(64, min(1024, int(max_attr_bytes)))
    if isinstance(val, str):
        if key in ('session.id', 'veronica.run_id'):
            if has_any_control_or_format_char(val):
                return None
            safe, dropped = redact_and_bound_text(val, max_bytes=eff_max)
            if dropped or safe != val:
                return None
            return safe
        safe, dropped = redact_and_bound_text(val, max_bytes=eff_max)
        if dropped:
            return None
        return safe
    if isinstance(val, (list, tuple)):
        out = []
        for item in val[:16]:
            if isinstance(item, str):
                safe, dropped = redact_and_bound_text(item, max_bytes=min(256, eff_max))
                if not dropped:
                    out.append(safe)
            else:
                f = freeze_attr_value(item)
                if f is not None and not isinstance(f, tuple):
                    out.append(f)
        return tuple(out)
    return freeze_attr_value(val)


def project_span(
    *,
    trace_id: str,
    span_id: str,
    parent_span_id: str,
    name: str,
    stage: str,
    kind: str,
    observation_type: str,
    start_time_unix_nano: int,
    end_time_unix_nano: int,
    status_code: str,
    level: str,
    status_message: str,
    anomaly_code: str,
    code_anchor: str,
    profile: str,
    is_root: bool,
    tenant_bucket: str,
    source_id: str,
    source_cut: str,
    raw_attrs: Optional[Mapping[str, Any]] = None,
    raw_events: Sequence[Tuple[str, int, Mapping[str, Any]]] = (),
    raw_links: Sequence[SpanLink] = (),
    known_safe_models: FrozenSet[str] = frozenset(),
    known_safe_offerings: FrozenSet[str] = frozenset(),
    known_safe_providers: FrozenSet[str] = frozenset(),
    max_attr_bytes: int = 1024,
    max_attributes_per_span: int = 48,
    max_events_per_span: int = 16,
    max_links_per_span: int = 8,
) -> TelemetrySpan:
    """Create a deep-immutable, profile-projected `TelemetrySpan` safe for queueing & export."""
    eff_profile = profile if profile in VALID_PROFILES else 'prod_zero_pii'
    eff_name = name if name in VALID_SPAN_NAMES else 'veronica.internal.event'
    eff_kind = kind if kind in VALID_SPAN_KINDS else 'internal'
    eff_obs = observation_type if observation_type in VALID_OBS_TYPES else 'span'
    eff_status = status_code if status_code in VALID_STATUS_CODES else 'unset'
    eff_level = level if level in VALID_LEVELS else 'DEFAULT'
    eff_end = max(int(start_time_unix_nano), int(end_time_unix_nano))
    eff_anom = sanitize_anomaly_code(anomaly_code)

    if eff_profile == 'prod_zero_pii':
        eff_msg = sanitize_error_code(status_message) if status_message else ''
    else:
        eff_msg, dropped_msg = redact_and_bound_text(status_message or '', max_bytes=min(256, max_attr_bytes))
        if dropped_msg:
            eff_msg = sanitize_error_code(status_message)

    projected: Dict[str, AttrValue] = {
        'veronica.telemetry.non_authoritative': True,
        'veronica.telemetry.maturity': 'application_internal_prototype',
        'veronica.telemetry.profile': eff_profile,
    }
    if raw_attrs:
        for k in sorted(raw_attrs.keys()):
            if len(projected) >= max_attributes_per_span:
                break
            raw_ks = str(k)
            ks = raw_ks.strip()
            if not ks or raw_ks != ks or ks in projected:
                continue
            if eff_profile == 'prod_zero_pii':
                pv = _project_prod_attr(
                    ks,
                    raw_attrs[k],
                    known_safe_models=known_safe_models,
                    known_safe_offerings=known_safe_offerings,
                    known_safe_providers=known_safe_providers,
                )
            else:
                pv = _project_dev_attr(ks, raw_attrs[k], max_attr_bytes=max_attr_bytes)
            if pv is not None:
                projected[ks] = pv
    _enforce_atomic_attr_groups(projected)

    # Events: closed safe names in prod_zero_pii; projected attributes in both profiles.
    events_out: List[SpanEvent] = []
    for ev_name, ev_ts, ev_attrs in tuple(raw_events)[:max_events_per_span]:
        clean_ev_name = ev_name if ev_name in VALID_SPAN_NAMES else 'veronica.internal.event'
        ev_map: Dict[str, AttrValue] = {}
        if ev_attrs:
            for ek in sorted(ev_attrs.keys()):
                if len(ev_map) >= 12:
                    break
                raw_ek = str(ek)
                eks = raw_ek.strip()
                if not eks or raw_ek != eks or eks in ev_map:
                    continue
                if eff_profile == 'prod_zero_pii':
                    ev_val = _project_prod_attr(
                        eks,
                        ev_attrs[ek],
                        known_safe_models=known_safe_models,
                        known_safe_offerings=known_safe_offerings,
                        known_safe_providers=known_safe_providers,
                    )
                else:
                    ev_val = _project_dev_attr(eks, ev_attrs[ek], max_attr_bytes=min(256, max_attr_bytes))
                if ev_val is not None:
                    ev_map[eks] = ev_val
        _enforce_atomic_attr_groups(ev_map)
        events_out.append(SpanEvent(
            name=clean_ev_name,
            time_unix_nano=max(int(start_time_unix_nano), int(ev_ts)),
            attributes=freeze_attrs(ev_map, max_attrs=12),
        ))

    # Links: strip arbitrary attributes in prod_zero_pii; sanitize in dev_whitebox.
    links_out: List[SpanLink] = []
    for lk in tuple(raw_links)[:max_links_per_span]:
        lk_attrs: Dict[str, AttrValue] = {}
        for lk_k, lk_v in sorted(lk.attributes, key=lambda kv: str(kv[0])):
            if len(lk_attrs) >= 8:
                break
            raw_lk = str(lk_k)
            lks = raw_lk.strip()
            if not lks or raw_lk != lks or lks in lk_attrs:
                continue
            if eff_profile == 'prod_zero_pii':
                pv = _project_prod_attr(
                    lks,
                    lk_v,
                    known_safe_models=known_safe_models,
                    known_safe_offerings=known_safe_offerings,
                    known_safe_providers=known_safe_providers,
                )
            else:
                pv = _project_dev_attr(lks, lk_v, max_attr_bytes=min(256, max_attr_bytes))
            if pv is not None:
                lk_attrs[lks] = pv
        _enforce_atomic_attr_groups(lk_attrs)
        links_out.append(SpanLink(
            trace_id=lk.trace_id,
            span_id=lk.span_id,
            attributes=freeze_attrs(lk_attrs, max_attrs=8),
        ))

    from veronica.telemetry.model import ANCHOR_REGISTRY, is_valid_span_id

    eff_stage = stage if stage in ANCHOR_REGISTRY else 'internal'
    eff_anchor = code_anchor if code_anchor in ANCHOR_REGISTRY.values() else ''
    return TelemetrySpan(
        trace_id=trace_id,
        span_id=span_id,
        parent_span_id=parent_span_id,
        name=eff_name,
        stage=eff_stage,
        kind=eff_kind,
        observation_type=eff_obs,
        start_time_unix_nano=int(start_time_unix_nano),
        end_time_unix_nano=eff_end,
        status_code=eff_status,
        level=eff_level,
        status_message=eff_msg,
        anomaly_code=eff_anom,
        code_anchor=eff_anchor,
        profile=eff_profile,
        is_root=is_root,
        tenant_bucket=tenant_bucket[:64],
        source_id=source_id,
        source_cut=source_cut,
        attributes=freeze_attrs(projected, max_attrs=max_attributes_per_span),
        events=tuple(events_out),
        links=tuple(links_out),
    )


def _span_wire_structure(span: TelemetrySpan) -> Tuple[
    bool,
    List[Tuple[str, Tuple[str, ...]]],
    List[Tuple[str, ...]],
]:
    from veronica.telemetry.model import is_valid_span_id, is_valid_trace_id

    has_parent = bool(not span.is_root and span.parent_span_id and is_valid_span_id(span.parent_span_id))
    ev_schema = [(e.name, tuple(k for k, _ in e.attributes)) for e in span.events]
    lk_schema = [
        tuple(k for k, _ in lk.attributes)
        for lk in span.links
        if is_valid_trace_id(lk.trace_id) and is_valid_span_id(lk.span_id)
    ]
    return has_parent, ev_schema, lk_schema


def build_export_auth_request_for_span(
    span: TelemetrySpan,
    *,
    destination_id: str,
    policy_version: str,
    export_eligibility_ref: str,
    handling_decision_ref: str,
    operation_auth_ref: str,
    parent_allowed: bool,
    destination_is_local_or_private: bool = False,
    tenant_id: str = '',
    extra_attr_keys: Sequence[str] = (),
    resource_attr_keys: Sequence[str] = (),
) -> ExportAuthRequest:
    cls_ref = 'zero_pii_telemetry' if span.profile == 'prod_zero_pii' else 'redacted_dev_diagnostic'
    has_parent, ev_schema, lk_schema = _span_wire_structure(span)
    digest = compute_field_set_digest(
        span_name=span.name,
        profile=span.profile,
        attr_keys=[k for k, _ in span.attributes],
        event_schema=ev_schema,
        link_schema=lk_schema,
        has_parent_span_id=has_parent,
        has_status_message=bool(span.status_message),
        extra_attr_keys=extra_attr_keys,
        resource_attr_keys=resource_attr_keys,
    )
    return ExportAuthRequest(
        source_id=span.source_id,
        source_cut=span.source_cut,
        field_set_digest=digest,
        purpose='observability_trace_export',
        classification_refs=(cls_ref,),
        export_eligibility_ref=export_eligibility_ref,
        handling_decision_ref=handling_decision_ref,
        operation_auth_ref=operation_auth_ref,
        representation='otlp_trace_json_v1',
        profile=span.profile,
        destination_id=destination_id,
        policy_version=policy_version,
        parent_allowed=parent_allowed,
        destination_is_local_or_private=bool(destination_is_local_or_private),
        tenant_id=str(tenant_id or ''),
        tenant_bucket=span.tenant_bucket,
    )


def verify_and_rebind_auth_request(
    span: TelemetrySpan,
    incoming: ExportAuthRequest,
    *,
    expected_destination_id: str,
    expected_profile: Optional[str] = None,
    expected_policy_version: str,
    destination_is_local_or_private: bool,
    extra_attr_keys: Sequence[str] = (),
    resource_attr_keys: Sequence[str] = (),
) -> Optional[ExportAuthRequest]:
    """Fail-closed sink-side binding check tying `ExportAuthRequest` strictly to `span` & exact wire schema (P0-2)."""
    if not isinstance(incoming, ExportAuthRequest):
        return None
    if incoming.source_id != span.source_id or incoming.source_cut != span.source_cut:
        return None
    if span.tenant_bucket and incoming.tenant_bucket != span.tenant_bucket:
        return None
    if incoming.tenant_bucket and incoming.tenant_bucket != span.tenant_bucket:
        return None
    if incoming.destination_id != expected_destination_id:
        return None
    if incoming.policy_version != expected_policy_version:
        return None
    if incoming.profile != span.profile:
        return None
    if expected_profile is not None and span.profile != expected_profile:
        return None
    expected_cls = ('zero_pii_telemetry',) if span.profile == 'prod_zero_pii' else ('redacted_dev_diagnostic',)
    if incoming.classification_refs != expected_cls:
        return None
    has_parent, ev_schema, lk_schema = _span_wire_structure(span)
    base_digest = compute_field_set_digest(
        span_name=span.name,
        profile=span.profile,
        attr_keys=[k for k, _ in span.attributes],
        event_schema=ev_schema,
        link_schema=lk_schema,
        has_parent_span_id=has_parent,
        has_status_message=bool(span.status_message),
    )
    full_digest = compute_field_set_digest(
        span_name=span.name,
        profile=span.profile,
        attr_keys=[k for k, _ in span.attributes],
        event_schema=ev_schema,
        link_schema=lk_schema,
        has_parent_span_id=has_parent,
        has_status_message=bool(span.status_message),
        extra_attr_keys=extra_attr_keys,
        resource_attr_keys=resource_attr_keys,
    )
    if incoming.field_set_digest not in (base_digest, full_digest):
        return None
    return ExportAuthRequest(
        source_id=span.source_id,
        source_cut=span.source_cut,
        field_set_digest=full_digest,
        purpose=incoming.purpose,
        classification_refs=expected_cls,
        export_eligibility_ref=incoming.export_eligibility_ref,
        handling_decision_ref=incoming.handling_decision_ref,
        operation_auth_ref=incoming.operation_auth_ref,
        representation=incoming.representation,
        profile=span.profile,
        destination_id=expected_destination_id,
        policy_version=expected_policy_version,
        parent_allowed=incoming.parent_allowed,
        destination_is_local_or_private=bool(destination_is_local_or_private),
        tenant_id=incoming.tenant_id,
        tenant_bucket=span.tenant_bucket,
    )
