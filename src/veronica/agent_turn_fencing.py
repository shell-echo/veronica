"""Turn fencing, grant/budget accounting, lease heartbeats, and audit snapshots (P2-01)."""

from __future__ import annotations

from dataclasses import replace

import contextlib
import hashlib
import inspect
import json
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple
import uuid

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.adapters.vision_boundary import ImageNotDispatched, vision_charge
from veronica.adapters.llm_provider_boundary import (
    DEFAULT_MODEL_COMPATIBILITY,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderCircuitOpenError,
    LlmProviderError,
    LlmProviderPort,
    LlmStreamEvent,
    LlmToolCall,
    LlmToolDefinition,
    LlmUsageRecord,
    ModelCompatibility,
    StreamingLlmProviderPort,
    ToolCallChunkAggregator,
    _build_normalized_response,
    estimate_opaque_reasoning_extra,
    resolve_model_compatibility,
    strict_parse_json_object,
)
from veronica.adapters.openai_gateway_boundary import AgentEvent
from veronica.context_insights import Trace, TurnUsage, branch_view, measured, nested_usage
from veronica.context_compaction import (
    CompactionOutcome,
    apply_branch_checkpoint_to_rows,
    compact_history_tiered,
    compute_context_budget,
    resolve_model_context_window,
    estimate_history_tokens,
    estimate_tool_schema_tokens,
    is_context_length_error,
    is_verified_pre_inference_overflow_error,
)
from veronica.adapters.store_boundary import (
    AGENT_STORE_FILENAMES,
    AgentBudgetReservationPort,
    AgentRunIntentPort,
    AgentSessionStorePort,
    AgentSessionTreePort,
    AgentStorePort,
    AgentToolCallClaimPort,
    AgentTurnExecutionFencePort,
    SqliteAgentStoreBundle,
)
from veronica.tool_execution_guard import (
    DEFAULT_HISTORY_MAX_CHARS,
    DEFAULT_HISTORY_TARGET_CHARS,
    DEFAULT_TOOL_RESULT_MAX_CHARS,
    ToolExecutionGuard,
    project_tool_result_for_model,
)


AGENT_AUDIT_SNAPSHOT_FORMAT = 'veronica-governed-agent-audit-snapshot-v1'

_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')

_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}$')

_STORE_FILENAMES = AGENT_STORE_FILENAMES

_SNAPSHOT_BODY_KEYS = frozenset((
    'format',
    'tenant_id',
    'store_sha256s',
    'grant_count',
    'active_grant_count',
    'completed_turn_count',
    'failed_turn_count',
    'total_tokens_used',
    'maturity',
))

MAX_TOOL_LOOP_STEPS = 64

CONTEXT_COMPACT_MAX_MESSAGES = 32

CONTEXT_COMPACT_KEEP_RECENT = 10


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _accepts_kwarg(fn: object, kw: str) -> bool:
    try:
        params = inspect.signature(fn).parameters  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    return kw in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())


def _validate_id(val: object, label: str) -> str:
    _require(isinstance(val, str) and _SAFE_ID_RE.fullmatch(val) is not None, f'agent-invalid-{label}')
    return val


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _estimate_prompt_tokens_by_source(
    request: LlmCompletionRequest,
    *,
    compat: Optional[ModelCompatibility] = None,
) -> Dict[str, int]:
    """Break down conservative prompt token estimate by source for budget observability."""
    include_reasoning = compat is None or compat.reasoning_replay != 'disabled'
    system_toks = 0
    history_toks = 0
    reasoning_toks = 0
    image_toks = 0
    history_tool_bytes = 0
    schema_bytes = 0
    for m in request.messages:
        image_toks += 2048 * len(m.image_refs)
        if m.content:
            words = len(m.content.split())
            byte_len = len(m.content.encode('utf-8'))
            msg_toks = max(1, words, (byte_len + 3) // 4)
        else:
            msg_toks = 1
        if m.role == 'system':
            system_toks += msg_toks
        else:
            history_toks += msg_toks
        rc = getattr(m, 'reasoning_content', '') or ''
        if include_reasoning and rc:
            r_words = len(rc.split())
            r_bytes = len(rc.encode('utf-8'))
            reasoning_toks += max(1, r_words, (r_bytes + 3) // 4)
        if include_reasoning:
            _, op_bytes, op_words = estimate_opaque_reasoning_extra(m)
            if op_bytes > 0:
                reasoning_toks += max(1, op_words, (op_bytes + 3) // 4)
        if m.tool_call_id:
            history_tool_bytes += len(m.tool_call_id.encode('utf-8'))
        for tc in m.tool_calls:
            history_tool_bytes += (
                len(tc.call_id.encode('utf-8'))
                + len(tc.name.encode('utf-8'))
                + len(tc.arguments_json.encode('utf-8'))
            )
    for t in request.tools:
        schema_bytes += len(json.dumps(t.to_openai_dict(), sort_keys=True, separators=(',', ':')).encode('utf-8'))
    extra_bytes = history_tool_bytes + schema_bytes
    extra_toks = (extra_bytes + 3) // 4 if extra_bytes > 0 else 0
    schema_toks = (schema_bytes + 3) // 4 if schema_bytes > 0 else 0
    history_extra_toks = max(0, extra_toks - schema_toks)
    total = system_toks + history_toks + reasoning_toks + image_toks + extra_toks
    return {
        'system': system_toks,
        'history': history_toks + history_extra_toks,
        'reasoning': reasoning_toks,
        'tool_schemas': schema_toks,
        'images': image_toks,
        'total': total,
    }


def _estimate_prompt_tokens(
    request: LlmCompletionRequest,
    *,
    compat: Optional[ModelCompatibility] = None,
) -> int:
    """Uniform conservative deterministic prompt token estimate for pre-call budget checks.

    Applies a uniform ~4 bytes/token floor across all message roles (`system`, `user`,
    `assistant`, `tool`) as well as wire-projected `reasoning_content`, `tool_calls`, and
    `tools` definitions with zero free byte allowances, preventing unspaced payload,
    reasoning replay, or caller-supplied history bypasses.
    """
    return _estimate_prompt_tokens_by_source(request, compat=compat)['total']


def _honest_maturity() -> dict:
    return {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'contract_issued': False,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


class _LeaseHeartbeat:
    """Periodic lease renewal independent of downstream chunk consumption."""

    def __init__(
        self,
        *,
        store: AgentTurnExecutionFencePort,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        ttl_seconds: float,
        cancel_event: Optional[threading.Event] = None,
    ) -> None:
        self._store = store
        self._turn_id = turn_id
        self._execution_id = execution_id
        self._owner_epoch = owner_epoch
        self._ttl_seconds = ttl_seconds
        self._cancel_event = cancel_event
        self._stop = threading.Event()
        self.fenced = False
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        interval = max(0.05, min(self._ttl_seconds / 3.0, 5.0))

        def _beat() -> None:
            while not self._stop.wait(interval):
                try:
                    self._store.renew_turn_lease(
                        turn_id=self._turn_id,
                        execution_id=self._execution_id,
                        owner_epoch=self._owner_epoch,
                        lease_expires_at=time.time() + self._ttl_seconds,
                    )
                except Exception:
                    self.fenced = True
                    if self._cancel_event is not None:
                        self._cancel_event.set()
                    return

        t = threading.Thread(target=_beat, name=f'veronica-lease-{self._turn_id}', daemon=True)
        self._thread = t
        t.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout=1.5)


def _emit_observer(observer: Optional[Callable[[Dict[str, Any]], None]], event: Dict[str, Any]) -> None:
    if not callable(observer):
        return
    try:
        observer(event)
    except Exception:
        pass


def _record_budget_fence_telemetry(ctx: Mapping[str, Any]) -> None:
    """Record lock-free `veronica.budget.fence` telemetry span outside governance locks."""
    try:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        pipeline = current_telemetry_pipeline()
        handle = current_trace_handle()
        if pipeline is None or not pipeline.enabled or handle is None or not handle.sampled:
            return
        bt = ctx.get('budget_telemetry')
        if not isinstance(bt, Mapping):
            return
        req_max = int(bt.get('requested_max_tokens') or 0)
        eff_max = int(bt.get('effective_output_tokens_after_fencing') or 0)
        raw_c = bt.get('cap_constraints') or ()
        constraints = tuple(str(x) for x in raw_c) if isinstance(raw_c, (list, tuple)) else ()
        clamped = bool(req_max > 0 and eff_max < req_max)
        runtime_tightened = clamped and any(c in ('context_window', 'grant_budget') for c in constraints)
        now_ns = handle.now_unix_nano()
        pipeline.record_span(
            handle,
            name='veronica.budget.fence',
            stage='budget.fence',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='ok',
            level='WARNING' if runtime_tightened else 'DEFAULT',
            status_message='budget_clamped' if runtime_tightened else '',
            anomaly_code='MAX_TOKENS_SILENTLY_CLAMPED' if runtime_tightened else '',
            anchor_key='budget.fence',
            attrs={
                'veronica.budget.requested_max_tokens': req_max,
                'veronica.budget.effective_max_tokens': eff_max,
                'veronica.budget.estimated_prompt_tokens': int(bt.get('estimated_prompt_tokens') or 0),
                'veronica.budget.reserved_tokens': int(bt.get('reserved_tokens') or 0),
                'veronica.budget.grant_remaining_before_call': int(bt.get('grant_remaining_before_call') or 0),
                'veronica.budget.clamped': clamped,
                'veronica.budget.cap_constraints': constraints,
            },
        )
    except Exception:
        pass


def _estimate_history_chars(history: Sequence[LlmMessage]) -> int:
    total = 0
    for m in history:
        total += len(m.content or '')
        total += len(getattr(m, 'reasoning_content', '') or '')
        total += estimate_opaque_reasoning_extra(m)[0]
        for tc in m.tool_calls:
            total += len(tc.name) + len(tc.arguments_json)
    return total


def compact_agent_history(
    history: List[LlmMessage],
    *,
    max_messages: int = CONTEXT_COMPACT_MAX_MESSAGES,
    keep_recent: int = CONTEXT_COMPACT_KEEP_RECENT,
    max_chars: int = DEFAULT_HISTORY_MAX_CHARS,
    target_chars: int = DEFAULT_HISTORY_TARGET_CHARS,
) -> Tuple[List[LlmMessage], int]:
    """Deterministically compact long multi-step history by message count OR character budget.

    Preserves leading system prompt, initial user goal, and atomic assistant.tool_calls + tool groups.
    """
    if keep_recent < 2:
        return history, 0
    over_messages = len(history) > max_messages
    over_chars = max_chars > 0 and _estimate_history_chars(history) > max_chars
    if not over_messages and not over_chars:
        return history, 0

    # Keep leading system messages + the first user message (anchor goal)
    prefix_end = 0
    while prefix_end < len(history) and history[prefix_end].role == 'system':
        prefix_end += 1
    if prefix_end < len(history) and history[prefix_end].role == 'user':
        prefix_end += 1

    # Find safe tail start that never orphans trailing `tool` messages from their preceding assistant tool_calls
    tail_start = max(prefix_end, len(history) - keep_recent)
    while tail_start > prefix_end and history[tail_start].role == 'tool':
        tail_start -= 1

    # If still over character budget, shrink the retained tail along atomic group boundaries
    # while keeping at least the most recent atomic group.
    if over_chars and target_chars > 0:
        prefix_chars = _estimate_history_chars(history[:prefix_end])
        while tail_start < len(history) - 1:
            tail_chars = _estimate_history_chars(history[tail_start:])
            if prefix_chars + tail_chars <= target_chars:
                break
            next_start = tail_start + 1
            while next_start < len(history) and history[next_start].role == 'tool':
                next_start += 1
            if next_start >= len(history):
                break
            tail_start = next_start

    middle = history[prefix_end:tail_start]
    min_middle = 2 if over_chars else 4
    if len(middle) < min_middle:
        return history, 0

    tool_count = sum(1 for m in middle if m.role == 'tool')
    snippets: List[str] = []
    for m in middle:
        if m.role == 'assistant' and m.tool_calls:
            names = ', '.join(tc.name for tc in m.tool_calls[:4])
            snippets.append(f'assistant called [{names}]')
        elif m.content.strip():
            if m.content.startswith('[Compacted Context Summary:'):
                snippets.append(m.content.strip()[:160])
            elif m.role in ('user', 'assistant'):
                snippets.append(f'{m.role}: {m.content.strip()[:120]}')
        if len(snippets) >= 6:
            break
    summary_text = (
        f'[Compacted Context Summary: {len(middle)} earlier messages ({tool_count} tool results) compacted. '
        + '; '.join(snippets)
        + ']'
    )
    # Keep summary as a `user` context note rather than a mid-conversation `system` message
    # so strict OpenAI-compatible/Anthropic/vLLM gateways never reject non-leading system roles.
    compacted = list(history[:prefix_end]) + [LlmMessage(role='user', content=summary_text)] + list(history[tail_start:])
    return compacted, len(middle)


_CLARIFICATION_MAX_JSON_BYTES = 8192
_CLARIFICATION_V1_FIELDS = ('goal', 'audience', 'format')
_CLARIFICATION_V1_FIELD_SET = frozenset(_CLARIFICATION_V1_FIELDS)
_CLARIFICATION_V2_KEYS = frozenset(('schema_version', 'questions'))
_CLARIFICATION_QUESTION_KEYS = frozenset((
    'id',
    'prompt',
    'selection',
    'options',
    'recommended_option_id',
    'allow_custom',
))
_CLARIFICATION_OPTION_KEYS = frozenset(('id', 'label', 'description'))
_CLARIFICATION_QUESTION_ID_RE = re.compile(r'^[a-z][a-z0-9_-]{0,31}\Z')
_CLARIFICATION_OPTION_ID_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,31}\Z')


def _validate_clarification_v2(args: dict) -> Tuple[dict, str]:
    keys = set(args.keys())
    if not keys.isdisjoint(_CLARIFICATION_V1_FIELD_SET) or not keys.issubset(_CLARIFICATION_V2_KEYS):
        raise ValueError('invalid-clarification')
    if 'questions' not in args:
        raise ValueError('invalid-clarification')
    if 'schema_version' in args:
        sv = args['schema_version']
        if type(sv) is not int or sv != 2:
            raise ValueError('invalid-clarification')

    raw_questions = args['questions']
    if not isinstance(raw_questions, list) or not (1 <= len(raw_questions) <= 3):
        raise ValueError('invalid-clarification')

    seen_q_ids: set[str] = set()
    normalized_questions: List[Dict[str, Any]] = []
    for raw_q in raw_questions:
        if type(raw_q) is not dict:
            raise ValueError('invalid-clarification')
        q_keys = set(raw_q.keys())
        if not q_keys.issubset(_CLARIFICATION_QUESTION_KEYS):
            raise ValueError('invalid-clarification')
        qid = raw_q.get('id')
        if not isinstance(qid, str) or _CLARIFICATION_QUESTION_ID_RE.fullmatch(qid) is None or qid in seen_q_ids:
            raise ValueError('invalid-clarification')
        seen_q_ids.add(qid)

        raw_prompt = raw_q.get('prompt')
        if not isinstance(raw_prompt, str):
            raise ValueError('invalid-clarification')
        prompt_clean = raw_prompt.strip()
        if not (1 <= len(prompt_clean) <= 240):
            raise ValueError('invalid-clarification')

        selection = raw_q.get('selection')
        if selection not in ('single', 'multiple', 'text'):
            raise ValueError('invalid-clarification')

        if 'allow_custom' in raw_q:
            if type(raw_q['allow_custom']) is not bool:
                raise ValueError('invalid-clarification')
            allow_custom = raw_q['allow_custom']
        else:
            allow_custom = True

        normalized_options: List[Dict[str, Any]] = []
        seen_opt_ids: set[str] = set()
        if selection in ('single', 'multiple'):
            raw_options = raw_q.get('options')
            if not isinstance(raw_options, list) or not (2 <= len(raw_options) <= 6):
                raise ValueError('invalid-clarification')
            for raw_opt in raw_options:
                if type(raw_opt) is not dict:
                    raise ValueError('invalid-clarification')
                if not set(raw_opt.keys()).issubset(_CLARIFICATION_OPTION_KEYS):
                    raise ValueError('invalid-clarification')
                oid = raw_opt.get('id')
                if not isinstance(oid, str) or _CLARIFICATION_OPTION_ID_RE.fullmatch(oid) is None or oid in seen_opt_ids:
                    raise ValueError('invalid-clarification')
                seen_opt_ids.add(oid)

                raw_label = raw_opt.get('label')
                if not isinstance(raw_label, str):
                    raise ValueError('invalid-clarification')
                label_clean = raw_label.strip()
                if not (1 <= len(label_clean) <= 80):
                    raise ValueError('invalid-clarification')

                opt_norm: Dict[str, Any] = {'id': oid, 'label': label_clean}
                if 'description' in raw_opt:
                    raw_desc = raw_opt['description']
                    if not isinstance(raw_desc, str):
                        raise ValueError('invalid-clarification')
                    desc_clean = raw_desc.strip()
                    if len(desc_clean) > 180:
                        raise ValueError('invalid-clarification')
                    if desc_clean:
                        opt_norm['description'] = desc_clean
                normalized_options.append(opt_norm)
        else:
            if 'options' in raw_q:
                raw_options = raw_q['options']
                if not isinstance(raw_options, list) or len(raw_options) != 0:
                    raise ValueError('invalid-clarification')

        q_norm: Dict[str, Any] = {
            'id': qid,
            'prompt': prompt_clean,
            'selection': selection,
            'options': normalized_options,
            'allow_custom': allow_custom,
        }
        if 'recommended_option_id' in raw_q:
            rec_id = raw_q['recommended_option_id']
            if selection != 'single' or not isinstance(rec_id, str) or rec_id not in seen_opt_ids:
                raise ValueError('invalid-clarification')
            q_norm['recommended_option_id'] = rec_id

        normalized_questions.append(q_norm)

    normalized = {'schema_version': 2, 'questions': normalized_questions}
    summary_lines: List[str] = []
    multi = len(normalized_questions) > 1
    for idx, q_item in enumerate(normalized_questions, 1):
        prefix = f'{idx}. ' if multi else ''
        summary_lines.append(f'- {prefix}{q_item["prompt"]}')
        rec_opt_id = q_item.get('recommended_option_id')
        for opt_item in q_item['options']:
            rec_suffix = ' (recommended)' if rec_opt_id and opt_item['id'] == rec_opt_id else ''
            desc = opt_item.get('description')
            if desc:
                summary_lines.append(f'  - {opt_item["label"]}{rec_suffix}: {desc}')
            else:
                summary_lines.append(f'  - {opt_item["label"]}{rec_suffix}')
    return normalized, '\n'.join(summary_lines)


def _clarification_request_id(turn: dict, call_id: str) -> str:
    existing = turn.get('clarification_request_id')
    if isinstance(existing, str) and existing.strip():
        return existing.strip()
    tid = str(turn.get('turn_id') or '').strip()
    cid = str(call_id or '').strip()
    if tid and cid:
        return f'clar_{tid}_{cid}'
    if cid:
        return f'clar_{cid}'
    if tid:
        return f'clar_{tid}'
    return f'clar_{uuid.uuid4().hex[:12]}'


def _clarification(turn, calls, declared, allowed):
    if not any(tc['name'] == 'ask_clarification' for tc in calls):
        return None
    if len(calls) != 1 or 'ask_clarification' not in declared or 'ask_clarification' not in allowed:
        raise PermissionError('clarification-must-be-authorized-and-alone')
    raw_args = calls[0].get('arguments_json', '')
    if not isinstance(raw_args, str) or len(raw_args.encode('utf-8')) > _CLARIFICATION_MAX_JSON_BYTES:
        raise ValueError('invalid-clarification')
    args = strict_parse_json_object(raw_args)
    if set(args) == set(_CLARIFICATION_V1_FIELDS):
        if not all(isinstance(args[k], str) and 1 <= len(args[k].strip()) <= 400 for k in _CLARIFICATION_V1_FIELDS):
            raise ValueError('invalid-clarification')
        clarification_payload = args
        content = '\n'.join(f'- {args[k].strip()}' for k in _CLARIFICATION_V1_FIELDS)
    else:
        clarification_payload, content = _validate_clarification_v2(args)
    request_id = _clarification_request_id(turn, str(calls[0].get('call_id') or ''))
    return dict(
        turn,
        status='waiting_for_clarification',
        clarification=clarification_payload,
        clarification_request_id=request_id,
        response=dict(turn['response'], content=content, tool_calls=[], finish_reason='stop'),
    )


def _waiting_entries(turn, calls, model):
    call_id = str(calls[0].get('call_id') or '')
    request_id = _clarification_request_id(turn, call_id)
    tool_payload = {
        'status': turn['status'],
        'request_id': request_id,
        'turn_id': turn.get('turn_id', ''),
        'work_order_id': turn['work_order_id'],
        'questions': turn['clarification'],
    }
    return [
        dict(role='assistant', content='', tool_calls=calls, tool_call_id='', model=model, turn_id=turn['turn_id']),
        dict(
            role='tool',
            content=json.dumps(tool_payload, ensure_ascii=False),
            tool_calls=[],
            tool_call_id=call_id,
            turn_id=turn['turn_id'],
        ),
    ]


def pending_clarification(rows):
    end = len(rows)
    if end and rows[-1]['role'] == 'assistant' and not rows[-1].get('tool_calls'):
        end -= 1
    if end < 2 or rows[end - 1]['role'] != 'tool':
        return None
    result = rows[end - 1]
    if any(c['name'] == 'ask_clarification' and c['call_id'] == result['tool_call_id']
           for c in rows[end - 2].get('tool_calls') or []):
        parsed = json.loads(result['content'])
        if isinstance(parsed, dict):
            tid = str(parsed.get('turn_id') or result.get('turn_id') or rows[end - 2].get('turn_id') or '').strip()
            cid = str(result.get('tool_call_id') or '').strip()
            if not parsed.get('request_id'):
                parsed['request_id'] = f'clar_{tid}_{cid}' if tid and cid else (f'clar_{cid}' if cid else '')
            if 'turn_id' not in parsed:
                parsed['turn_id'] = tid
        return parsed
    return None


def _require_clarification_readmission(rows, work_order):
    waiting = pending_clarification(rows)
    if waiting and waiting['work_order_id'] == work_order:
        raise ValueError('clarification-requires-new-work-order')


def _public_turn(turn: dict) -> dict:
    response = turn['response']
    if not response.get('tool_calls'):
        return turn
    calls = [dict(tc, arguments_json='{}') for tc in response['tool_calls']]
    return dict(turn, response=dict(response, tool_calls=calls))


def verify_agent_audit_snapshot(snapshot: dict) -> dict:
    """Offline fail-closed verification of a `GovernedAgentLlmRunner` audit snapshot."""
    _require(type(snapshot) is dict, 'agent-audit-shape')
    declared_digest = snapshot.get('agent_audit_snapshot_digest')
    _require(
        type(declared_digest) is str and _SHA256_RE.fullmatch(declared_digest) is not None,
        'agent-audit-digest-format',
    )
    body = {k: v for k, v in snapshot.items() if k != 'agent_audit_snapshot_digest'}
    _require(set(body.keys()) == _SNAPSHOT_BODY_KEYS, 'agent-audit-keys')
    _require(body['format'] == AGENT_AUDIT_SNAPSHOT_FORMAT, 'agent-audit-format')
    _validate_id(body['tenant_id'], 'tenant_id')

    stores = body['store_sha256s']
    _require(type(stores) is dict and set(stores.keys()) == set(_STORE_FILENAMES), 'agent-audit-stores')
    for fname, dig in stores.items():
        _require(type(dig) is str and _SHA256_RE.fullmatch(dig) is not None, f'agent-audit-store-digest:{fname}')

    for cnt_key in ('grant_count', 'active_grant_count', 'completed_turn_count', 'failed_turn_count', 'total_tokens_used'):
        val = body[cnt_key]
        _require(type(val) is int and val >= 0, f'agent-audit-{cnt_key}')
    _require(body['active_grant_count'] <= body['grant_count'], 'agent-audit-active-grant-overflow')

    expected_maturity = _honest_maturity()
    actual_maturity = body['maturity']
    _require(
        type(actual_maturity) is dict
        and set(actual_maturity.keys()) == set(expected_maturity.keys())
        and all(type(actual_maturity[k]) is type(v) and actual_maturity[k] == v for k, v in expected_maturity.items()),
        'agent-audit-maturity-violation',
    )

    expected_digest = _canonical_digest(body)
    _require(declared_digest == expected_digest, 'agent-audit-digest-tampered')
    return {
        'verified': True,
        'tenant_id': body['tenant_id'],
        'completed_turn_count': body['completed_turn_count'],
        'failed_turn_count': body['failed_turn_count'],
        'total_tokens_used': body['total_tokens_used'],
        'agent_audit_snapshot_digest': declared_digest,
    }


class AgentTurnFencingMixin:
    """Mixin encapsulating grant management, turn execution fencing, settlement, and audit snapshots."""

    def issue_grant(
        self,
        *,
        grant_id: str,
        principal_id: str,
        allowed_models: Iterable[str],
        budget_token_limit: int,
        max_tokens_per_call: int = 256,
    ) -> dict:
        gid = _validate_id(grant_id, 'grant_id')
        pid = _validate_id(principal_id, 'principal_id')
        _require(
            not isinstance(allowed_models, (str, bytes)) and isinstance(allowed_models, Iterable),
            'agent-grant-invalid-models',
        )
        models = sorted({m.strip() for m in allowed_models if isinstance(m, str) and m.strip()})
        _require(len(models) > 0, 'agent-grant-empty-models')
        _require(type(budget_token_limit) is int and budget_token_limit > 0, 'agent-grant-invalid-budget')
        _require(
            type(max_tokens_per_call) is int and 1 <= max_tokens_per_call <= budget_token_limit,
            'agent-grant-invalid-max-tokens-per-call',
        )
        with self._lock, self._store_op_lock():
            self._store.issue_grant(
                grant_id=gid,
                tenant_id=self._tenant_id,
                principal_id=pid,
                allowed_models=models,
                budget_token_limit=budget_token_limit,
                max_tokens_per_call=max_tokens_per_call,
            )
        return {
            'grant_id': gid,
            'tenant_id': self._tenant_id,
            'principal_id': pid,
            'allowed_models': models,
            'budget_token_limit': budget_token_limit,
            'max_tokens_per_call': max_tokens_per_call,
            'state': 'active',
        }

    def revoke_grant(
        self,
        *,
        grant_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        gid = _validate_id(grant_id, 'grant_id')
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        with self._lock, self._store_op_lock():
            self._store.revoke_grant(
                grant_id=gid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )
        return {'grant_id': gid, 'tenant_id': self._tenant_id, 'state': 'revoked'}

    def list_grants(self, *, caller_tenant_id: str, caller_principal_id: str) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        with self._lock, self._store_op_lock():
            raw_grants = self._store.list_grants(principal_id=c_principal)
            enriched = []
            for g in raw_grants:
                if g.get('tenant_id') != self._tenant_id or g.get('principal_id') != c_principal:
                    continue
                gid = g['grant_id']
                budget = int(g['budget_token_limit'])
                used = int(self._store.used_tokens_for_grant(gid))
                reserved = (
                    int(self._store.reserved_tokens_for_grant(gid))
                    if isinstance(self._store, AgentBudgetReservationPort)
                    else 0
                )
                enriched.append({
                    'grant_id': gid,
                    'tenant_id': self._tenant_id,
                    'principal_id': c_principal,
                    'allowed_models': list(g['allowed_models']),
                    'budget_token_limit': budget,
                    'max_tokens_per_call': int(g['max_tokens_per_call']),
                    'state': g['state'],
                    'budget_frozen': bool(g.get('budget_frozen', False)),
                    'used_tokens': used,
                    'reserved_tokens': reserved,
                    'remaining_tokens': max(0, budget - used - reserved),
                    'overage_tokens': max(0, used - budget),
                })
        return {
            'tenant_id': self._tenant_id,
            'principal_id': c_principal,
            'grant_count': len(enriched),
            'grants': enriched,
        }

    def _next_turn_id(self, work_order_id: str) -> str:
        next_seq = self._store.next_turn_seq()
        return f'{work_order_id}-turn-{next_seq:04d}'

    def _release_lease_best_effort(self, *, turn_id: str, execution_id: str, owner_epoch: int) -> None:
        if not isinstance(self._store, AgentTurnExecutionFencePort):
            return
        release_fn = getattr(self._store, 'release_turn_lease', None)
        try:
            if callable(release_fn):
                release_fn(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
            else:
                self._store.renew_turn_lease(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                    lease_expires_at=0.0,
                )
        except Exception:
            pass

    @staticmethod
    def _build_request_digest(
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request: LlmCompletionRequest,
    ) -> str:
        serialized_msgs = []
        for m in request.messages:
            m_obj: dict = {'role': m.role, 'content': m.content}
            if m.image_refs:
                m_obj['image_refs'] = [ref.revision_id for ref in m.image_refs]
            if m.tool_call_id:
                m_obj['tool_call_id'] = m.tool_call_id
            if m.tool_calls:
                m_obj['tool_calls'] = [tc.to_dict() for tc in m.tool_calls]
            rc = getattr(m, 'reasoning_content', '') or ''
            if rc:
                m_obj['reasoning_content'] = rc
            serialized_msgs.append(m_obj)
        req_digest_body: dict = {
            'turn_id': turn_id,
            'grant_id': grant_id,
            'tenant_id': tenant_id,
            'work_order_id': work_order_id,
            'model': request.model,
            'max_tokens': request.max_tokens,
            'temperature': float(request.temperature) if request.temperature is not None else None,
            'messages': serialized_msgs,
        }
        if request.tools:
            req_digest_body['tools'] = [t.to_openai_dict() for t in request.tools]
        if getattr(request, 'reasoning_effort', ''):
            req_digest_body['reasoning_effort'] = request.reasoning_effort
        return _canonical_digest(req_digest_body)

    def _record_terminal_fail_locked(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        error_code: str,
        execution_id: Optional[str] = None,
        owner_epoch: Optional[int] = None,
        terminal_status: str = 'failed',
    ) -> str:
        fail_body = {
            'turn_id': turn_id,
            'grant_id': grant_id,
            'tenant_id': tenant_id,
            'work_order_id': work_order_id,
            'status': terminal_status,
            'request_digest': request_digest,
            'error_code': error_code,
        }
        fail_digest = _canonical_digest(fail_body)
        kwargs: dict = {
            'turn_id': turn_id,
            'grant_id': grant_id,
            'tenant_id': tenant_id,
            'work_order_id': work_order_id,
            'request_digest': request_digest,
            'error_code': error_code,
            'receipt_digest': fail_digest,
        }
        fn = self._store.record_failed_turn
        if execution_id is not None and _accepts_kwarg(fn, 'expected_execution_id'):
            kwargs['expected_execution_id'] = execution_id
        if owner_epoch is not None and _accepts_kwarg(fn, 'expected_owner_epoch'):
            kwargs['expected_owner_epoch'] = owner_epoch
        if terminal_status != 'failed' and _accepts_kwarg(fn, 'terminal_status'):
            kwargs['terminal_status'] = terminal_status
        fn(**kwargs)
        return fail_digest

    def _begin_turn_dispatch(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        request: LlmCompletionRequest,
        output_window: Optional[int] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
        defer_dispatch: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        gid = _validate_id(grant_id, 'grant_id')
        wid = _validate_id(work_order_id, 'work_order_id')
        _require(isinstance(request, LlmCompletionRequest), 'agent-invalid-llm-request')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        with self._lock, self._store_op_lock():
            self._reconcile_pending_turns_locked()
            grant = self._store.get_grant(gid)
            if grant is None:
                raise ValueError(f'agent-grant-not-found:{gid}')
            if grant['tenant_id'] != c_tenant or grant['principal_id'] != c_principal:
                raise PermissionError('agent-grant-principal-mismatch')
            if grant['state'] != 'active':
                raise PermissionError('agent-grant-revoked')
            if bool(grant.get('budget_frozen', False)):
                raise PermissionError('agent-grant-budget-frozen-pending-reconciliation')
            allowed_models = set(grant['allowed_models'])
            if request.model not in allowed_models:
                raise PermissionError(f'agent-model-not-allowed:{request.model}')
            max_per_call = int(grant['max_tokens_per_call'])
            if request.max_tokens > max_per_call:
                raise PermissionError('agent-max-tokens-exceeded')

            compat = self.resolve_compat(request.model)
            budget_limit = int(grant['budget_token_limit'])
            used_before = int(self._store.used_tokens_for_grant(gid))
            has_res_port = isinstance(self._store, AgentBudgetReservationPort)
            reserved_before = int(self._store.reserved_tokens_for_grant(gid)) if has_res_port else 0
            grant_remaining_before_call = max(0, budget_limit - used_before - reserved_before)
            requested_max_tokens = request.max_tokens
            est_by_source = _estimate_prompt_tokens_by_source(request, compat=compat)
            est_prompt_tokens = est_by_source['total']
            if self._prompt_token_estimator is not None:
                custom_est = self._prompt_token_estimator(request)
                if type(custom_est) is not int or custom_est < 0:
                    raise ValueError('agent-invalid-prompt-token-estimate')
                est_prompt_tokens = max(est_prompt_tokens, custom_est)
            # Explicit single-turn requests retain strict reservation semantics.
            cap = min(request.max_tokens, compat.max_output_tokens, 32768)
            cap_constraints: List[str] = []
            if compat.max_output_tokens < requested_max_tokens:
                cap_constraints.append('model_compat')
            if 32768 < requested_max_tokens:
                cap_constraints.append('hard_ceiling')
            targets = getattr(self._provider, 'pinned_targets', lambda: ())()
            for idx_t, target in enumerate(targets):
                target_compat = target.compat if getattr(target, 'compat', None) is not None else self.resolve_compat(target.model_id)
                if target_compat.max_output_tokens < cap:
                    cap_constraints.append('model_compat' if idx_t == 0 else 'fallback_compat')
                cap = min(cap, target_compat.max_output_tokens)
                if output_window is not None:
                    output_window = min(output_window, resolve_model_context_window(
                        target.model_id, target.context_window))
            if output_window is not None:
                win_cap = output_window - est_prompt_tokens
                grant_cap = budget_limit - used_before - reserved_before - est_prompt_tokens
                if win_cap < cap:
                    cap_constraints.append('context_window')
                if grant_cap < cap:
                    cap_constraints.append('grant_budget')
                cap = min(cap, win_cap, grant_cap)
                if cap < 1:
                    raise PermissionError('agent-budget-exceeded' if budget_limit - used_before
                                          - reserved_before <= est_prompt_tokens else 'context_length_exceeded')
            request = replace(request, max_tokens=cap)
            reserve_amount = est_prompt_tokens + request.max_tokens
            budget_telemetry = {
                'grant_remaining_before_call': grant_remaining_before_call,
                'estimated_prompt_tokens': est_prompt_tokens,
                'estimated_prompt_tokens_by_source': est_by_source,
                'requested_max_tokens': requested_max_tokens,
                'effective_output_tokens_after_fencing': request.max_tokens,
                'reserved_tokens': reserve_amount,
                'cap_constraints': tuple(dict.fromkeys(cap_constraints)),
            }
            if used_before + reserved_before + reserve_amount > budget_limit:
                raise PermissionError('agent-budget-exceeded')

            turn_id = self._next_turn_id(wid)
            execution_id = f'exec-{uuid.uuid4().hex}'
            owner_epoch = 1
            req_digest = self._build_request_digest(
                turn_id=turn_id,
                grant_id=gid,
                tenant_id=c_tenant,
                work_order_id=wid,
                request=request,
            )

            # Stage A: BP01 durable pending intent (`not_dispatched`)
            rec_pending = getattr(self._store, 'record_pending_turn', None)
            if callable(rec_pending):
                lease_exp = time.time() + self._lease_ttl_seconds
                pend_kwargs: Dict[str, Any] = {
                    'turn_id': turn_id,
                    'grant_id': gid,
                    'tenant_id': c_tenant,
                    'work_order_id': wid,
                    'request_digest': req_digest,
                }
                for opt_k, opt_v in (
                    ('execution_id', execution_id),
                    ('owner_id', self._owner_id),
                    ('owner_epoch', owner_epoch),
                    ('lease_expires_at', lease_exp),
                    ('dispatch_state', 'not_dispatched'),
                ):
                    if _accepts_kwarg(rec_pending, opt_k):
                        pend_kwargs[opt_k] = opt_v
                rec_pending(**pend_kwargs)

            # Stage B: BP03R1 local atomic budget reservation
            if has_res_port:
                try:
                    res_fn = self._store.reserve_budget_tokens
                    res_kwargs: Dict[str, Any] = {
                        'turn_id': turn_id,
                        'grant_id': gid,
                        'tenant_id': c_tenant,
                        'execution_id': execution_id,
                        'reserved_tokens': reserve_amount,
                        'budget_limit': budget_limit,
                    }
                    if _accepts_kwarg(res_fn, 'owner_epoch'):
                        res_kwargs['owner_epoch'] = owner_epoch
                    res_fn(**res_kwargs)
                except ValueError as exc:
                    if str(exc) == 'agent-budget-exceeded':
                        self._record_terminal_fail_locked(
                            turn_id=turn_id,
                            grant_id=gid,
                            tenant_id=c_tenant,
                            work_order_id=wid,
                            request_digest=req_digest,
                            error_code='agent-budget-exceeded',
                            execution_id=execution_id,
                            owner_epoch=owner_epoch,
                        )
                        raise PermissionError('agent-budget-exceeded') from exc
                    self._release_lease_best_effort(
                        turn_id=turn_id,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                    )
                    raise
                except BaseException:
                    self._release_lease_best_effort(
                        turn_id=turn_id,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                    )
                    raise

            # Pre-dispatch cancellation boundary (safe to release Stage B reservation cleanly)
            if callable(cancel_check) and cancel_check():
                self._abort_not_dispatched_locked(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                    error_code='agent-turn-cancelled',
                    terminal_status='cancelled',
                )
                raise PermissionError('agent-turn-cancelled')

            # Stage C: BP01 dispatch CAS (`not_dispatched -> dispatched`) unless deferred until provider invoke
            if not defer_dispatch and isinstance(self._store, AgentTurnExecutionFencePort):
                try:
                    self._store.authorize_turn_dispatch(
                        turn_id=turn_id,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                        lease_expires_at=time.time() + self._lease_ttl_seconds,
                    )
                except ValueError as exc:
                    if has_res_port:
                        try:
                            self._store.transition_reservation_state(
                                turn_id=turn_id,
                                grant_id=gid,
                                tenant_id=c_tenant,
                                target_state='released',
                                execution_id=execution_id,
                                reason='dispatch-fenced',
                            )
                        except Exception:
                            pass
                    if 'agent-execution-fenced' in str(exc):
                        raise PermissionError('agent-execution-fenced') from exc
                    raise
                except BaseException:
                    self._release_lease_best_effort(
                        turn_id=turn_id,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                    )
                    raise

        return {
            'turn_id': turn_id,
            'grant_id': gid,
            'tenant_id': c_tenant,
            'principal_id': c_principal,
            'work_order_id': wid,
            'request_digest': req_digest,
            'execution_id': execution_id,
            'owner_epoch': owner_epoch,
            'budget_limit': budget_limit,
            'request': request,
            'used_before': used_before,
            'reserve_amount': reserve_amount,
            'budget_telemetry': budget_telemetry,
        }

    def _authorize_deferred_dispatch(self, ctx: dict) -> None:
        if not isinstance(self._store, AgentTurnExecutionFencePort):
            return
        turn_id = ctx['turn_id']
        gid = ctx['grant_id']
        c_tenant = ctx['tenant_id']
        execution_id = ctx['execution_id']
        owner_epoch = int(ctx['owner_epoch'])
        has_res_port = isinstance(self._store, AgentBudgetReservationPort)
        with self._lock, self._store_op_lock():
            try:
                self._store.authorize_turn_dispatch(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                    lease_expires_at=time.time() + self._lease_ttl_seconds,
                )
            except ValueError as exc:
                if has_res_port:
                    try:
                        self._store.transition_reservation_state(
                            turn_id=turn_id,
                            grant_id=gid,
                            tenant_id=c_tenant,
                            target_state='released',
                            execution_id=execution_id,
                            reason='dispatch-fenced',
                        )
                    except Exception:
                        pass
                if 'agent-execution-fenced' in str(exc):
                    raise PermissionError('agent-execution-fenced') from exc
                raise
            except BaseException:
                self._release_lease_best_effort(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
                raise

    def _abort_not_dispatched_locked(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        execution_id: str,
        owner_epoch: int,
        error_code: str,
        terminal_status: str = 'failed',
    ) -> None:
        self._record_terminal_fail_locked(
            turn_id=turn_id,
            grant_id=grant_id,
            tenant_id=tenant_id,
            work_order_id=work_order_id,
            request_digest=request_digest,
            error_code=error_code,
            execution_id=execution_id,
            owner_epoch=owner_epoch,
            terminal_status=terminal_status,
        )
        if isinstance(self._store, AgentBudgetReservationPort):
            self._store.transition_reservation_state(
                turn_id=turn_id,
                grant_id=grant_id,
                tenant_id=tenant_id,
                target_state='released',
                execution_id=execution_id,
                reason=error_code,
            )

    def _record_dispatched_failure(
        self,
        ctx: dict,
        *,
        error_code: str,
        terminal_status: str = 'failed',
        observed_usage: bool = False,
    ) -> None:
        turn_id = ctx['turn_id']
        gid = ctx['grant_id']
        c_tenant = ctx['tenant_id']
        wid = ctx['work_order_id']
        req_digest = ctx['request_digest']
        execution_id = ctx['execution_id']
        owner_epoch = int(ctx['owner_epoch'])
        with self._lock, self._store_op_lock():
            if isinstance(self._store, AgentBudgetReservationPort):
                try:
                    self._store.transition_reservation_state(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        target_state='unresolved',
                        execution_id=execution_id,
                        reason=error_code,
                        observed_usage=observed_usage,
                    )
                except Exception:
                    pass
            try:
                self._record_terminal_fail_locked(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code=error_code,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                    terminal_status=terminal_status,
                )
            except BaseException:
                self._release_lease_best_effort(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
                raise

    def _settle_and_finalize_turn(
        self,
        ctx: dict,
        *,
        res: LlmCompletionResponse,
        hb_fenced: bool = False,
    ) -> dict:
        if res.finish_reason == 'length' and res.tool_calls:
            res = replace(res, tool_calls=())
        turn_id = ctx['turn_id']
        gid = ctx['grant_id']
        c_tenant = ctx['tenant_id']
        wid = ctx['work_order_id']
        req_digest = ctx['request_digest']
        execution_id = ctx['execution_id']
        owner_epoch = int(ctx['owner_epoch'])
        budget_limit = int(ctx['budget_limit'])
        has_fence = isinstance(self._store, AgentTurnExecutionFencePort)

        with self._lock, self._store_op_lock():
            if hb_fenced:
                if isinstance(self._store, AgentBudgetReservationPort):
                    try:
                        self._store.transition_reservation_state(
                            turn_id=turn_id,
                            grant_id=gid,
                            tenant_id=c_tenant,
                            target_state='unresolved',
                            reason='execution-fenced-during-provider',
                            observed_usage=True,
                        )
                    except Exception:
                        pass
                raise PermissionError('agent-execution-fenced')

            if has_fence:
                rec = self._store.get_turn_record(turn_id)
                if (
                    rec is None
                    or rec['status'] != 'pending'
                    or rec['execution_id'] != execution_id
                    or int(rec['owner_epoch']) != owner_epoch
                ):
                    if isinstance(self._store, AgentBudgetReservationPort):
                        try:
                            self._store.transition_reservation_state(
                                turn_id=turn_id,
                                grant_id=gid,
                                tenant_id=c_tenant,
                                target_state='unresolved',
                                reason='execution-fenced-before-settlement',
                                observed_usage=True,
                            )
                        except Exception:
                            pass
                    raise PermissionError('agent-execution-fenced')

            # Stage E: independent BP03R1 local atomic usage commit + reservation settlement
            usage_body = {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'provider_id': res.provider_id,
                'model': res.model,
                'prompt_tokens': res.usage.prompt_tokens,
                'completion_tokens': res.usage.completion_tokens,
                'total_tokens': res.usage.total_tokens,
                'response_digest': res.response_digest,
            }
            charge = vision_charge(res.usage.total_tokens) if any(m.image_refs for m in ctx['request'].messages) else None
            if charge:
                usage_body['vision_charge'] = charge
            usage_digest = _canonical_digest(usage_body)
            try:
                if isinstance(self._store, AgentBudgetReservationPort):
                    settle_fn = self._store.commit_usage_and_settle_reservation
                    settle_kwargs: Dict[str, Any] = {
                        'turn_id': turn_id,
                        'grant_id': gid,
                        'tenant_id': c_tenant,
                        'work_order_id': wid,
                        'provider_id': res.provider_id,
                        'model': res.model,
                        'prompt_tokens': res.usage.prompt_tokens,
                        'completion_tokens': res.usage.completion_tokens,
                        'total_tokens': res.usage.total_tokens,
                        'response_digest': res.response_digest,
                        'entry_digest': usage_digest,
                        'execution_id': execution_id,
                        'observed_usage': True,
                    }
                    if _accepts_kwarg(settle_fn, 'owner_epoch'):
                        settle_kwargs['owner_epoch'] = owner_epoch
                    if charge:
                        settle_kwargs['vision_charge'] = charge
                    settle_fn(**settle_kwargs)
                else:
                    self._store.record_usage_entry(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        provider_id=res.provider_id,
                        model=res.model,
                        prompt_tokens=res.usage.prompt_tokens,
                        completion_tokens=res.usage.completion_tokens,
                        total_tokens=res.usage.total_tokens,
                        response_digest=res.response_digest,
                        entry_digest=usage_digest,
                    )
            except ValueError as exc:
                self._release_lease_best_effort(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
                if 'agent-execution-fenced' in str(exc):
                    raise PermissionError('agent-execution-fenced') from exc
                raise
            except BaseException:
                self._release_lease_best_effort(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
                raise

            collector = nested_usage.get()
            if collector is not None:
                collector.add(turn_id, res.usage)
            used_up_to = getattr(self._store, 'used_tokens_for_grant_up_to_turn', None)
            used_after = (
                int(used_up_to(gid, turn_id))
                if callable(used_up_to)
                else int(self._store.used_tokens_for_grant(gid))
            )
            reserved_after = (
                int(self._store.reserved_tokens_for_grant(gid))
                if isinstance(self._store, AgentBudgetReservationPort)
                else 0
            )
            if used_after > budget_limit:
                err_code = 'agent-budget-exceeded-post-call'
                try:
                    self._record_terminal_fail_locked(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        request_digest=req_digest,
                        error_code=err_code,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                    )
                except ValueError as exc:
                    self._release_lease_best_effort(
                        turn_id=turn_id,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                    )
                    if 'agent-execution-fenced' in str(exc):
                        raise PermissionError('agent-execution-fenced') from exc
                    raise
                except BaseException:
                    self._release_lease_best_effort(
                        turn_id=turn_id,
                        execution_id=execution_id,
                        owner_epoch=owner_epoch,
                    )
                    raise
                raise PermissionError('agent-budget-exceeded')

            # Stage F: independent BP01 turn receipt commit.
            rcpt_body = {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'status': 'completed',
                'request_digest': req_digest,
                'response_digest': res.response_digest,
                'usage_entry_digest': usage_digest,
            }
            rcpt_digest = _canonical_digest(rcpt_body)
            comp_kwargs: dict = {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'request_digest': req_digest,
                'response_digest': res.response_digest,
                'usage_entry_digest': usage_digest,
                'receipt_digest': rcpt_digest,
            }
            comp_fn = self._store.record_completed_turn
            if has_fence:
                if _accepts_kwarg(comp_fn, 'expected_execution_id'):
                    comp_kwargs['expected_execution_id'] = execution_id
                if _accepts_kwarg(comp_fn, 'expected_owner_epoch'):
                    comp_kwargs['expected_owner_epoch'] = owner_epoch
            try:
                comp_fn(**comp_kwargs)
            except ValueError as exc:
                self._release_lease_best_effort(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
                if 'agent-execution-fenced' in str(exc):
                    raise PermissionError('agent-execution-fenced') from exc
                raise
            except BaseException:
                self._release_lease_best_effort(
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=owner_epoch,
                )
                raise

            return {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'execution_id': execution_id,
                'status': 'partial' if res.finish_reason == 'length' else 'completed',
                **({'vision_charge': charge} if charge else {}),
                'effective_max_tokens': ctx['request'].max_tokens,
                'budget_telemetry': ctx.get('budget_telemetry'),
                'response': res.to_dict(),
                'request_digest': req_digest,
                'usage_entry_digest': usage_digest,
                'receipt_digest': rcpt_digest,
                'remaining_budget_tokens': max(0, budget_limit - used_after - reserved_after),
            }

    def execute_turn(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        request: LlmCompletionRequest,
        output_window: Optional[int] = None,
        _internal_reasoning_out: Optional[List[Tuple[str, ...]]] = None,
    ) -> dict:
        compat = self.resolve_compat(request.model)
        ctx = self._begin_turn_dispatch(
            caller_tenant_id=caller_tenant_id,
            caller_principal_id=caller_principal_id,
            grant_id=grant_id,
            work_order_id=work_order_id,
            request=request,
            output_window=output_window,
        )
        _record_budget_fence_telemetry(ctx)
        request = ctx['request']

        hb: Optional[_LeaseHeartbeat] = None
        if isinstance(self._store, AgentTurnExecutionFencePort):
            hb = _LeaseHeartbeat(
                store=self._store,
                turn_id=ctx['turn_id'],
                execution_id=ctx['execution_id'],
                owner_epoch=int(ctx['owner_epoch']),
                ttl_seconds=self._lease_ttl_seconds,
            )
            hb.start()

        try:
            try:
                if _accepts_kwarg(self._provider.complete, 'compat'):
                    res = self._provider.complete(request, compat=compat)  # type: ignore[call-arg]
                else:
                    res = self._provider.complete(request)
                if (
                    not isinstance(res, LlmCompletionResponse)
                    or not isinstance(res.usage, LlmUsageRecord)
                    or not isinstance(res.response_digest, str)
                    or _SHA256_RE.fullmatch(res.response_digest) is None
                ):
                    raise LlmProviderError('agent-invalid-provider-response')
            except Exception as exc:
                if hb is not None:
                    hb.stop()
                    hb = None
                err_code = str(exc) if isinstance(exc, LlmProviderError) else f'agent-provider-unexpected-error:{type(exc).__name__}'
                try:
                    if isinstance(exc, (LlmProviderCircuitOpenError, ImageNotDispatched)) or (
                        isinstance(exc, LlmProviderError) and is_verified_pre_inference_overflow_error(err_code)
                    ):
                        with self._lock, self._store_op_lock():
                            self._abort_not_dispatched_locked(
                                turn_id=ctx['turn_id'],
                                grant_id=ctx['grant_id'],
                                tenant_id=ctx['tenant_id'],
                                work_order_id=ctx['work_order_id'],
                                request_digest=ctx['request_digest'],
                                execution_id=ctx['execution_id'],
                                owner_epoch=int(ctx['owner_epoch']),
                                error_code=err_code,
                                terminal_status='failed',
                            )
                    else:
                        self._record_dispatched_failure(ctx, error_code=err_code, observed_usage=False)
                except ValueError as fence_exc:
                    if 'agent-execution-fenced' in str(fence_exc):
                        raise PermissionError('agent-execution-fenced') from exc
                    raise
                raise
        finally:
            if hb is not None:
                hb.stop()

        if _internal_reasoning_out is not None and (res.reasoning_content or res.reasoning_opaque):
            _internal_reasoning_out.append((res.reasoning_content, res.provider_id, res.model, res.reasoning_opaque))

        return self._settle_and_finalize_turn(
            ctx,
            res=res,
            hb_fenced=bool(hb.fenced) if hb is not None else False,
        )

    def resolve_compat(self, model: str) -> ModelCompatibility:
        targets = getattr(self._provider, 'pinned_targets', lambda: ())()
        if targets:
            primary = targets[0]
            if primary.model_id == model and getattr(primary, 'compat', None) is not None:
                return primary.compat
        return resolve_model_compatibility(model, self._model_compat_map)

    def register_run_intent(
        self,
        *,
        run_id: str,
        principal_id: str,
        session_id: str = '',
        execution_id: str = '',
        cancel_event: Optional[threading.Event] = None,
    ) -> threading.Event:
        rid = _validate_id(run_id, 'run_id')
        ev = cancel_event if cancel_event is not None else threading.Event()
        with self._lock, self._store_op_lock():
            if isinstance(self._store, AgentRunIntentPort):
                reg_fn = self._store.register_run_intent
                reg_kwargs: Dict[str, Any] = {
                    'run_id': rid,
                    'tenant_id': self._tenant_id,
                    'principal_id': principal_id,
                    'session_id': session_id,
                }
                if _accepts_kwarg(reg_fn, 'execution_id'):
                    reg_kwargs['execution_id'] = execution_id
                rec = reg_fn(**reg_kwargs)
                if rec.get('cancel_requested'):
                    ev.set()
            elif rid in self._run_cancel_events:
                raise ValueError(f'agent-run-id-conflict:{rid}')
            self._run_cancel_events[rid] = ev
            if session_id:
                self._session_active_runs.setdefault(session_id, set()).add(rid)
        return ev

    def is_run_cancelled(self, run_id: str) -> bool:
        with self._lock:
            ev = self._run_cancel_events.get(run_id)
            if ev is not None and ev.is_set():
                return True
        if isinstance(self._store, AgentRunIntentPort):
            try:
                if self._store.is_run_cancellation_requested(tenant_id=self._tenant_id, run_id=run_id):
                    with self._lock:
                        ev2 = self._run_cancel_events.get(run_id)
                        if ev2 is not None:
                            ev2.set()
                    return True
            except Exception:
                pass
        return False

    def request_run_cancellation(
        self,
        *,
        run_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str = 'user-cancelled',
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        rid = _validate_id(run_id, 'run_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-run-tenant-mismatch')
        with self._lock, self._store_op_lock():
            if not isinstance(self._store, AgentRunIntentPort):
                ev = self._run_cancel_events.get(rid)
                if ev is None:
                    raise ValueError(f'agent-run-not-found:{rid}')
                ev.set()
                return {
                    'tenant_id': c_tenant,
                    'run_id': rid,
                    'principal_id': c_principal,
                    'cancel_requested': True,
                    'cancel_reason': reason,
                }
            res = self._store.request_run_cancellation(
                run_id=rid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                reason=reason,
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )
            ev = self._run_cancel_events.get(rid)
            if ev is not None and res.get('cancel_requested'):
                ev.set()
            return res

    def complete_run_intent(
        self,
        *,
        run_id: str,
        final_state: str,
        session_id: str = '',
        execution_id: Optional[str] = None,
        principal_id: Optional[str] = None,
    ) -> None:
        if isinstance(self._store, AgentRunIntentPort):
            with self._lock, self._store_op_lock():
                cmp_intent_fn = self._store.complete_run_intent
                cmp_intent_kwargs: Dict[str, Any] = {
                    'tenant_id': self._tenant_id,
                    'run_id': run_id,
                    'final_state': final_state,
                }
                for opt_k, opt_v in (
                    ('execution_id', execution_id),
                    ('principal_id', principal_id),
                ):
                    if _accepts_kwarg(cmp_intent_fn, opt_k):
                        cmp_intent_kwargs[opt_k] = opt_v
                cmp_intent_fn(**cmp_intent_kwargs)
        with self._lock:
            self._run_cancel_events.pop(run_id, None)
            if session_id and session_id in self._session_active_runs:
                self._session_active_runs[session_id].discard(run_id)
                if not self._session_active_runs[session_id]:
                    self._session_active_runs.pop(session_id, None)

    def _reconcile_pending_turns_locked(self) -> dict:
        """Deterministically reconcile incomplete BP01 pending turns and BP03R1 reservations."""
        list_pending = getattr(self._store, 'list_pending_turns', None)
        get_usage = getattr(self._store, 'get_usage_entry', None)
        if not callable(list_pending) or not callable(get_usage):
            return {'reconciled_completed': 0, 'reconciled_failed': 0, 'reconciled_total': 0}

        has_res_port = isinstance(self._store, AgentBudgetReservationPort)
        has_fence_port = isinstance(self._store, AgentTurnExecutionFencePort)

        # Phase 1: Reconcile orphan / crashed reservations (BP01 missing or already terminal) and
        # idempotently settle any unresolved reservation whose usage entry subsequently arrived.
        if has_res_port and has_fence_port:
            for res in self._store.list_budget_reservations(state='unresolved'):
                if get_usage(res['turn_id']) is not None:
                    self._store.transition_reservation_state(
                        turn_id=res['turn_id'],
                        grant_id=res['grant_id'],
                        tenant_id=res['tenant_id'],
                        target_state='unresolved',
                        reason='late-usage-settled',
                        observed_usage=True,
                    )
            for res in self._store.list_budget_reservations(state='active'):
                tid = res['turn_id']
                turn_rec = self._store.get_turn_record(tid)
                if turn_rec is None:
                    self._store.transition_reservation_state(
                        turn_id=tid,
                        grant_id=res['grant_id'],
                        tenant_id=res['tenant_id'],
                        target_state='unresolved',
                        reason='orphan-reservation-no-bp01',
                    )
                    continue
                if turn_rec['status'] == 'pending':
                    continue
                identity_ok = (
                    turn_rec['grant_id'] == res['grant_id']
                    and turn_rec['tenant_id'] == res['tenant_id']
                    and (
                        not res['execution_id']
                        or not turn_rec['execution_id']
                        or turn_rec['execution_id'] == res['execution_id']
                    )
                )
                if not identity_ok:
                    self._store.transition_reservation_state(
                        turn_id=tid,
                        grant_id=res['grant_id'],
                        tenant_id=res['tenant_id'],
                        target_state='unresolved',
                        reason='reservation-identity-mismatch',
                    )
                elif get_usage(tid) is not None:
                    self._store.transition_reservation_state(
                        turn_id=tid,
                        grant_id=res['grant_id'],
                        tenant_id=res['tenant_id'],
                        target_state='unresolved',
                        reason='ledger-settled',
                        observed_usage=True,
                    )
                elif (
                    turn_rec['status'] in ('failed', 'cancelled')
                    and turn_rec['dispatch_state'] == 'not_dispatched'
                    and int(turn_rec.get('owner_epoch', 1)) >= 1
                ):
                    self._store.transition_reservation_state(
                        turn_id=tid,
                        grant_id=res['grant_id'],
                        tenant_id=res['tenant_id'],
                        target_state='released',
                        execution_id=res['execution_id'] or None,
                        reason='bp01-not-dispatched-finalized',
                    )
                else:
                    self._store.transition_reservation_state(
                        turn_id=tid,
                        grant_id=res['grant_id'],
                        tenant_id=res['tenant_id'],
                        target_state='unresolved',
                        reason='finalized-without-ledger',
                    )

        # Phase 2: Reconcile BP01 pending turns (never bypassing active unexpired leases).
        reconciled_completed = 0
        reconciled_failed = 0
        used_up_to = getattr(self._store, 'used_tokens_for_grant_up_to_turn', None)
        now_ts = time.time()
        for pending in list_pending():
            turn_id = pending['turn_id']
            gid = pending['grant_id']
            c_tenant = pending['tenant_id']
            wid = pending['work_order_id']
            req_digest = pending['request_digest']
            lease_exp = float(pending.get('lease_expires_at', 0.0) or 0.0)
            if lease_exp > 0.0 and lease_exp > now_ts:
                continue

            fence_exec_id: Optional[str] = None
            fence_epoch: Optional[int] = None
            dispatch_state = str(pending.get('dispatch_state', 'not_dispatched'))
            if has_fence_port:
                takeover = self._store.reconcile_takeover_pending_turn(
                    turn_id=turn_id,
                    expected_owner_epoch=int(pending.get('owner_epoch', 1)),
                    takeover_owner_id=self._owner_id,
                    now_ts=now_ts,
                )
                if takeover is None or not takeover.get('taken_over'):
                    continue
                fence_exec_id = takeover.get('execution_id')
                fence_epoch = int(takeover['owner_epoch'])
                dispatch_state = str(takeover.get('dispatch_state', dispatch_state))

            usage = get_usage(turn_id)
            if usage is not None:
                if has_res_port:
                    self._store.transition_reservation_state(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        target_state='unresolved',
                        reason='reconciled-ledger-present',
                        observed_usage=True,
                    )
                grant = self._store.get_grant(gid)
                used_at_turn = (
                    int(used_up_to(gid, turn_id))
                    if callable(used_up_to)
                    else int(self._store.used_tokens_for_grant(gid))
                )
                budget_exceeded = grant is not None and used_at_turn > int(grant['budget_token_limit'])
                if budget_exceeded:
                    self._record_terminal_fail_locked(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        request_digest=req_digest,
                        error_code='agent-budget-exceeded-post-call',
                        execution_id=fence_exec_id,
                        owner_epoch=fence_epoch,
                    )
                    reconciled_failed += 1
                else:
                    rcpt_body = {
                        'turn_id': turn_id,
                        'grant_id': gid,
                        'tenant_id': c_tenant,
                        'work_order_id': wid,
                        'status': 'completed',
                        'request_digest': req_digest,
                        'response_digest': usage['response_digest'],
                        'usage_entry_digest': usage['entry_digest'],
                    }
                    rcpt_dig = _canonical_digest(rcpt_body)
                    comp_kwargs = {
                        'turn_id': turn_id,
                        'grant_id': gid,
                        'tenant_id': c_tenant,
                        'work_order_id': wid,
                        'request_digest': req_digest,
                        'response_digest': usage['response_digest'],
                        'usage_entry_digest': usage['entry_digest'],
                        'receipt_digest': rcpt_dig,
                    }
                    rec_comp_fn = self._store.record_completed_turn
                    if fence_exec_id is not None and _accepts_kwarg(rec_comp_fn, 'expected_execution_id'):
                        comp_kwargs['expected_execution_id'] = fence_exec_id
                    if fence_epoch is not None and _accepts_kwarg(rec_comp_fn, 'expected_owner_epoch'):
                        comp_kwargs['expected_owner_epoch'] = fence_epoch
                    rec_comp_fn(**comp_kwargs)
                    reconciled_completed += 1
            elif dispatch_state == 'legacy_unknown':
                if has_res_port:
                    self._store.transition_reservation_state(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        target_state='unresolved',
                        reason='legacy-unknown-pending',
                    )
                    if self._store.get_grant(gid) is not None:
                        self._store.set_grant_budget_frozen(grant_id=gid, tenant_id=c_tenant, frozen=True)
                self._record_terminal_fail_locked(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code='agent-turn-legacy-usage-unresolved',
                    execution_id=fence_exec_id,
                    owner_epoch=fence_epoch,
                )
                reconciled_failed += 1
            elif dispatch_state == 'dispatched':
                if has_res_port:
                    self._store.transition_reservation_state(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        target_state='unresolved',
                        reason='reconciled-dispatched-usage-missing',
                    )
                self._record_terminal_fail_locked(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code='agent-turn-interrupted-after-dispatch',
                    execution_id=fence_exec_id,
                    owner_epoch=fence_epoch,
                )
                reconciled_failed += 1
            else:
                # dispatch_state == 'not_dispatched': fenced takeover succeeded -> safe to fail BP01 first,
                # then release any remaining active BP03R1 reservation.
                self._record_terminal_fail_locked(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code='agent-turn-interrupted-before-usage',
                    execution_id=fence_exec_id,
                    owner_epoch=fence_epoch,
                )
                if has_res_port:
                    self._store.transition_reservation_state(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        target_state='released',
                        execution_id=fence_exec_id,
                        reason='reconciled-not-dispatched',
                    )
                reconciled_failed += 1

        return {
            'reconciled_completed': reconciled_completed,
            'reconciled_failed': reconciled_failed,
            'reconciled_total': reconciled_completed + reconciled_failed,
        }

    def reconcile_pending_turns(self) -> dict:
        """Recover any interrupted in-flight turns across independent BP01 and BP03R1 stores."""
        with self._lock, self._store_op_lock():
            return self._reconcile_pending_turns_locked()

    def export_audit_snapshot(self, *, caller_tenant_id: str) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-audit-tenant-mismatch')
        with self._lock, self._store_op_lock():
            self._reconcile_pending_turns_locked()
            stats = self._store.export_store_audit_stats()
            body = {
                'format': AGENT_AUDIT_SNAPSHOT_FORMAT,
                'tenant_id': self._tenant_id,
                'store_sha256s': stats['store_sha256s'],
                'grant_count': int(stats['grant_count']),
                'active_grant_count': int(stats['active_grant_count']),
                'completed_turn_count': int(stats['completed_turn_count']),
                'failed_turn_count': int(stats['failed_turn_count']),
                'total_tokens_used': int(stats['total_tokens_used']),
                'maturity': _honest_maturity(),
            }
            return dict(body, agent_audit_snapshot_digest=_canonical_digest(body))
