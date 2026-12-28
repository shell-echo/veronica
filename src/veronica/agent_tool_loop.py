"""Governed multi-step tool loop, telemetry sanitization, and session execution (P2-01)."""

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
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple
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

from veronica.agent_turn_fencing import (
    AGENT_AUDIT_SNAPSHOT_FORMAT,
    CONTEXT_COMPACT_KEEP_RECENT,
    CONTEXT_COMPACT_MAX_MESSAGES,
    MAX_TOOL_LOOP_STEPS,
    _LeaseHeartbeat,
    _SAFE_ID_RE,
    _SHA256_RE,
    _SNAPSHOT_BODY_KEYS,
    _STORE_FILENAMES,
    _accepts_kwarg,
    _canonical_digest,
    _clarification,
    _emit_observer,
    _estimate_history_chars,
    _estimate_prompt_tokens,
    _honest_maturity,
    _public_turn,
    _require,
    _require_clarification_readmission,
    _validate_id,
    _waiting_entries,
    compact_agent_history,
    pending_clarification,
    verify_agent_audit_snapshot,
)


_SENSITIVE_ARG_TOKENS = ('secret', 'token', 'password', 'passwd', 'api_key', 'apikey', 'credential', 'auth', 'cookie')

_SECRET_VALUE_RE = re.compile(
    r'(?i)(bearer\s+[A-Za-z0-9._\-]{8,}|(?:sk|pk|sbx|ghp|xox[baprs])-[A-Za-z0-9_\-]{8,}|(?:password|passwd|secret|token|api_key|apikey)\s*[=:]\s*[^\s\'";,&]+)'
)


def _model_tool_output(name, raw):
    # Publication receipts are already bounded by the server batch limit. A cut through
    # the middle of the array would silently hide rejected files.
    if name in ('present_files', 'update_plan', 'sandbox_view_image'):
        return raw
    return project_tool_result_for_model(raw, max_chars=DEFAULT_TOOL_RESULT_MAX_CHARS)


def _execute_tool(executor, tc, args, turn_id, execution_id, *, parent_run=None, cancel=None, verify=None):
    if tc.name == 'spawn_subagent' and _accepts_kwarg(executor, 'parent_run'):
        return executor(tc.name, args, tool_call_id=tc.call_id, turn_id=turn_id,
                        parent_run=parent_run, cancel=cancel, verify=verify)
    if tc.name == 'present_files' and _accepts_kwarg(executor, 'execution_id'):
        return executor(tc.name, args, tool_call_id=tc.call_id, turn_id=turn_id, execution_id=execution_id)
    if tc.name == 'present_files' and _accepts_kwarg(executor, 'turn_id'):
        return executor(tc.name, args, tool_call_id=tc.call_id, turn_id=turn_id)
    if tc.name in ('sandbox_write_file', 'sandbox_str_replace', 'present_files') and _accepts_kwarg(executor, 'tool_call_id'):
        return executor(tc.name, args, tool_call_id=tc.call_id)
    return executor(tc.name, args)


def _bound_tool_result_preview(tool_res: dict, max_chars: int = 4096) -> Any:
    raw = json.dumps(tool_res, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    if len(raw) <= max_chars:
        return tool_res
    out: Dict[str, Any] = {'preview': raw[:max_chars] + '...[truncated]', 'truncated': True}
    for key in ('result_ref', 'source_truncated', 'byte_length', 'readable_range'):
        if key in tool_res:
            out[key] = tool_res[key]
    if 'ok' in tool_res:
        out['ok'] = bool(tool_res.get('ok'))
    if 'exit_code' in tool_res and isinstance(tool_res.get('exit_code'), int):
        out['exit_code'] = tool_res['exit_code']
    if isinstance(tool_res.get('path'), str):
        out['path'] = tool_res['path']
    return out


def _sanitize_tool_args_for_telemetry(tool_name: str, args_obj: Any) -> Any:
    """Redact sensitive browser text inputs uniformly across SSE previews, observers, and events."""
    if not isinstance(args_obj, dict):
        return args_obj
    if tool_name in ('sandbox_write_file', 'sandbox_str_replace'):
        return {k: v for k, v in args_obj.items() if k in ('path', 'append', 'expected_size')}
    if tool_name != 'sandbox_browser_action':
        def safe(value):
            if isinstance(value, str):
                return _redact_secret_patterns(value)[:1200]
            if isinstance(value, dict):
                return {k: safe(v) for k, v in value.items()
                        if not any(key in k.lower() for key in _SENSITIVE_ARG_TOKENS)}
            if isinstance(value, list):
                return [safe(v) for v in value[:32]]
            return value
        return safe(args_obj)
    clean = dict(args_obj)
    act_in = clean.get('action') if isinstance(clean.get('action'), dict) else clean
    if isinstance(act_in, dict):
        kind = str(act_in.get('kind') or '').strip().lower()
        if kind == 'type' or 'text' in act_in:
            raw_txt = act_in.get('text')
            txt_len = len(str(raw_txt)) if raw_txt is not None else 0
            if isinstance(clean.get('action'), dict):
                safe_act = dict(clean['action'])
                safe_act.pop('text', None)
                safe_act['kind'] = kind or str(safe_act.get('kind') or '').strip().lower()
                safe_act['text_length'] = txt_len
                safe_act['redacted'] = True
                clean['action'] = safe_act
            else:
                clean.pop('text', None)
                clean['kind'] = kind or str(clean.get('kind') or '').strip().lower()
                clean['text_length'] = txt_len
                clean['redacted'] = True
    return clean


def _redact_secret_patterns(text: str) -> str:
    return _SECRET_VALUE_RE.sub('[REDACTED]', text)


def _extract_safe_display_meta(tool_name: str, args_obj: Any) -> Dict[str, Any]:
    """Build a strictly redacted, bounded display metadata dict for live HUD/terminal overlays."""
    if not isinstance(args_obj, dict):
        return {}
    if tool_name == 'sandbox_exec':
        cmd = _redact_secret_patterns(str(args_obj.get('command') or '').strip())
        return {'command': cmd[:420]} if cmd else {}
    if tool_name == 'sandbox_python':
        code = _redact_secret_patterns(str(args_obj.get('code') or '').strip())
        return {'code': code[:1200]} if code else {}
    if tool_name in ('sandbox_write_file', 'sandbox_read_file', 'sandbox_list_files'):
        path = str(args_obj.get('path') or '').strip()
        return {'path': path[:260]} if path else {}
    if tool_name == 'sandbox_browser_open':
        url = _redact_secret_patterns(str(args_obj.get('url') or '').strip().split('?', 1)[0])
        return {'url': url[:260]} if url else {}
    if tool_name == 'sandbox_browser_action':
        safe = _sanitize_tool_args_for_telemetry(tool_name, args_obj)
        act = safe.get('action') if isinstance(safe, dict) and isinstance(safe.get('action'), dict) else safe
        if isinstance(act, dict):
            meta: Dict[str, Any] = {'kind': str(act.get('kind') or '').strip().lower()}
            if isinstance(act.get('ref'), int):
                meta['ref'] = act['ref']
            if act.get('direction') in ('up', 'down'):
                meta['direction'] = act['direction']
            if isinstance(act.get('key'), str):
                meta['key'] = act['key'][:24]
            return meta
    return {}


def _summarize_tool_call_args(tool_name: str, args_obj: Any, max_chars: int = 120) -> str:
    """Return a concise, secret-safe preview of a tool invocation for live execution status UI."""
    if not isinstance(args_obj, dict) or not args_obj:
        return ''
    safe_args = _sanitize_tool_args_for_telemetry(tool_name, args_obj)
    if tool_name == 'web_search':
        query = safe_args.get('query')
        return query.strip()[:max_chars] if isinstance(query, str) else ''
    if tool_name == 'web_fetch':
        return ''
    if tool_name == 'sandbox_browser_action':
        act = safe_args.get('action') if isinstance(safe_args.get('action'), dict) else safe_args
        kind = str(act.get('kind') or '').strip().lower() if isinstance(act, dict) else ''
        if kind == 'type':
            ref_s = f' #{act.get("ref")}' if isinstance(act, dict) and act.get('ref') is not None else ''
            n = int(act.get('text_length') or 0) if isinstance(act, dict) else 0
            return f'type{ref_s} ({n} chars, redacted)'[:max_chars]
        if kind == 'click' and isinstance(act, dict):
            return f'click #{act.get("ref", "")}'.strip()[:max_chars]
        return f'action: {kind}'[:max_chars]
    if tool_name == 'sandbox_exec':
        cmd = str(safe_args.get('command') or '').strip()
        first_line = next((ln.strip() for ln in cmd.splitlines() if ln.strip()), '')
        return (first_line[:max_chars] + '…') if len(first_line) > max_chars else first_line
    if tool_name == 'sandbox_python':
        code = str(safe_args.get('code') or '').strip()
        lines = [ln.strip() for ln in code.splitlines() if ln.strip() and not ln.strip().startswith('#')]
        head = lines[0] if lines else (code.splitlines()[0].strip() if code else '')
        suffix = f' ({len(code.splitlines())} lines)' if len(code.splitlines()) > 1 else ''
        budget = max(24, max_chars - len(suffix))
        clipped = (head[:budget] + '…') if len(head) > budget else head
        return f'{clipped}{suffix}'.strip()
    if tool_name in ('sandbox_list_files', 'sandbox_read_file', 'sandbox_write_file'):
        path = str(safe_args.get('path') or '/mnt/user-data/workspace').strip()
        return path[:max_chars]
    if tool_name == 'sandbox_ensure_capability':
        cap = str(safe_args.get('capability') or '').strip()
        return cap[:max_chars]
    if tool_name == 'update_plan':
        goal = str(safe_args.get('goal') or '').strip()
        steps = safe_args.get('steps') if isinstance(safe_args.get('steps'), list) else []
        if goal:
            clipped = (goal[: max_chars - 12] + '…') if len(goal) > max_chars - 12 else goal
            return f'{clipped} ({len(steps)})' if steps else clipped
        return f'{len(steps)} steps' if steps else ''
    parts: List[str] = []
    for k, v in safe_args.items():
        kl = str(k).lower()
        if any(tok in kl for tok in _SENSITIVE_ARG_TOKENS):
            continue
        if isinstance(v, (str, int, float, bool)):
            sv = str(v).strip().replace('\n', ' ')
            if len(sv) > 40:
                sv = sv[:39] + '…'
            parts.append(f'{k}: {sv}')
        if len(parts) >= 2:
            break
    joined = ' · '.join(parts)
    return (joined[:max_chars] + '…') if len(joined) > max_chars else joined


class AgentToolLoopMixin:
    """Mixin encapsulating governed tool execution loops and session lifecycle management."""

    def _make_governed_compaction_summarizer(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        model: str,
    ) -> Callable[[Tuple[LlmMessage, LlmMessage]], str]:
        """Build a BP03-governed LLM summarizer callback for L2 semantic compaction."""
        compact_wid = f"woc-{hashlib.sha256(work_order_id.encode('utf-8')).hexdigest()[:16]}"
        disabled_flag = {'off': False}

        def _summarize(prompt_pair: Tuple[LlmMessage, LlmMessage]) -> str:
            if disabled_flag['off']:
                raise RuntimeError('compaction-summarizer-disabled-for-loop')
            grant_cap = 768
            try:
                g = self._store.get_grant(grant_id)
                if isinstance(g, dict) and isinstance(g.get('max_tokens_per_call'), int) and g['max_tokens_per_call'] > 0:
                    grant_cap = min(768, int(g['max_tokens_per_call']))
            except Exception:
                grant_cap = 768
            req = LlmCompletionRequest(
                model=model,
                messages=prompt_pair,
                max_tokens=max(64, grant_cap),
                temperature=0.0,
                tenant_id=caller_tenant_id,
                work_order_id=compact_wid,
                tools=(),
            )
            try:
                res = self.execute_turn(
                    caller_tenant_id=caller_tenant_id,
                    caller_principal_id=caller_principal_id,
                    grant_id=grant_id,
                    work_order_id=compact_wid,
                    request=req,
                )
            except PermissionError as exc:
                err_s = str(exc)
                if any(tok in err_s for tok in ('agent-budget-exceeded', 'agent-grant-revoked', 'agent-grant-budget-frozen')):
                    disabled_flag['off'] = True
                raise
            return str((res.get('response') or {}).get('content') or '').strip()

        return _summarize

    def execute_tool_loop(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        model: str,
        messages: Tuple[LlmMessage, ...],
        tools: Tuple[LlmToolDefinition, ...],
        tool_executor: Callable[[str, dict], dict],
        allowed_tools: Optional[Iterable[str]] = None,
        max_steps: int = 4,
        max_tokens: int = 256,
        temperature: float = 0.0,
        _appended_messages_out: Optional[list] = None,
        _session_id: str = '',
        _session_verify_fn: Optional[Callable[[], bool]] = None,
        event_observer: Optional[Callable[[Dict[str, Any]], None]] = None,
        context_window: Optional[int] = None,
        active_plan_getter: Optional[Callable[[], Optional[Dict[str, Any]]]] = None,
        use_llm_compaction: bool = True,
        initial_compaction_rev: int = 0,
        _latest_compaction_out: Optional[Dict[str, Any]] = None,
        _trace: Optional[Trace] = None,
    ) -> dict:
        """Multi-turn governed Agent tool-calling loop with BP03 Grant + external tool/B08 admission guards."""
        _require(
            isinstance(tools, tuple)
            and len(tools) > 0
            and all(isinstance(t, LlmToolDefinition) for t in tools),
            'agent-tool-loop-invalid-tools',
        )
        _require(callable(tool_executor), 'agent-tool-loop-invalid-executor')
        _require(type(max_steps) is int and 1 <= max_steps <= MAX_TOOL_LOOP_STEPS, 'agent-tool-loop-invalid-max-steps')
        declared_names = {t.name for t in tools}
        allowed_set = declared_names
        if allowed_tools is not None:
            _require(
                not isinstance(allowed_tools, (str, bytes)) and isinstance(allowed_tools, Iterable),
                'agent-tool-loop-invalid-allowed-tools',
            )
            allowed_set = {t.strip() for t in allowed_tools if isinstance(t, str) and t.strip()}

        history = list(messages)
        generated_messages: List[LlmMessage] = []
        generated_turns: list[str] = []
        steps_out = []
        tool_invocations = []
        total_tokens_in_loop = 0
        guard = ToolExecutionGuard(initial_plan=active_plan_getter() if callable(active_plan_getter) else None)
        calibration_ratio = 1.0
        last_prompt_tokens: Optional[int] = None
        compaction_rev = max(0, int(initial_compaction_rev))
        summarizer_fn = (
            self._make_governed_compaction_summarizer(
                caller_tenant_id=caller_tenant_id,
                caller_principal_id=caller_principal_id,
                grant_id=grant_id,
                work_order_id=work_order_id,
                model=model,
            )
            if use_llm_compaction
            else None
        )

        for step_idx in range(1, max_steps + 1):
            cur_plan = active_plan_getter() if callable(active_plan_getter) else None
            c_out = compact_history_tiered(
                history,
                model=model,
                context_window=context_window,
                max_output_tokens=max_tokens,
                tools=tools,
                actual_prompt_tokens=last_prompt_tokens,
                calibration_ratio=calibration_ratio,
                active_plan=cur_plan,
                checkpoint_revision=compaction_rev + 1,
                summarizer_fn=summarizer_fn,
            )
            if c_out.compacted:
                if _trace is not None:
                    _trace.record(history, c_out, 'automatic')
                history = c_out.history
                if c_out.compacted_messages > 0:
                    compaction_rev += 1
                    if _latest_compaction_out is not None and c_out.summary_text:
                        _latest_compaction_out.update({
                            'revision': compaction_rev,
                            'summary_text': c_out.summary_text,
                            'compacted_message_count': c_out.compacted_messages,
                            'pruned_tool_outputs': c_out.pruned_tool_outputs,
                            'tokens_before': c_out.tokens_before,
                            'tokens_after': c_out.tokens_after,
                            'mode': c_out.mode,
                            'tier': c_out.tier,
                            'emergency': False,
                            'step_idx': step_idx,
                            'anchor_index': c_out.anchor_index,
                        })
                last_prompt_tokens = None
                _emit_observer(event_observer, {
                    'kind': 'context.compacted',
                    'step': step_idx,
                    'tier': c_out.tier,
                    'mode': c_out.mode,
                    'pruned_tool_outputs': c_out.pruned_tool_outputs,
                    'compacted_messages': c_out.compacted_messages,
                    'tokens_before': c_out.tokens_before,
                    'tokens_after': c_out.tokens_after,
                    'retained_messages': len(history),
                    'fallback_reason': c_out.fallback_reason,
                })

            step_tools = () if guard.handoff_required or (max_steps >= 4 and step_idx == guard.step_limit(max_steps)) else tools
            overflow_recoveries = 0
            while True:
                est_before_call = estimate_history_tokens(history) + estimate_tool_schema_tokens(step_tools)
                req = LlmCompletionRequest(
                    model=model,
                    messages=tuple(history),
                    max_tokens=max_tokens,
                    temperature=temperature,
                    tenant_id=caller_tenant_id,
                    work_order_id=work_order_id,
                    tools=step_tools,
                )
                try:
                    turn = self.execute_turn(
                        caller_tenant_id=caller_tenant_id,
                        caller_principal_id=caller_principal_id,
                        grant_id=grant_id,
                        work_order_id=work_order_id,
                        request=req,
                        output_window=resolve_model_context_window(model, context_window),
                    )
                    break
                except Exception as exc:
                    if is_context_length_error(str(exc)) and overflow_recoveries < 1:
                        overflow_recoveries += 1
                        cur_plan = active_plan_getter() if callable(active_plan_getter) else None
                        em_out = compact_history_tiered(
                            history,
                            model=model,
                            context_window=context_window,
                            max_output_tokens=max_tokens,
                            tools=step_tools,
                            calibration_ratio=calibration_ratio,
                            active_plan=cur_plan,
                            emergency=True,
                            checkpoint_revision=compaction_rev + 1,
                            summarizer_fn=None,
                        )
                        if em_out.compacted:
                            if _trace is not None:
                                _trace.record(history, em_out, 'overflow')
                            history = em_out.history
                            if em_out.compacted_messages > 0:
                                compaction_rev += 1
                                if _latest_compaction_out is not None and em_out.summary_text:
                                    _latest_compaction_out.update({
                                        'revision': compaction_rev,
                                        'summary_text': em_out.summary_text,
                                        'compacted_message_count': em_out.compacted_messages,
                                        'pruned_tool_outputs': em_out.pruned_tool_outputs,
                                        'tokens_before': em_out.tokens_before,
                                        'tokens_after': em_out.tokens_after,
                                        'mode': em_out.mode,
                                        'tier': 'L3_emergency',
                                        'emergency': True,
                                        'step_idx': step_idx,
                                        'anchor_index': em_out.anchor_index,
                                    })
                            last_prompt_tokens = None
                            _emit_observer(event_observer, {
                                'kind': 'context.compacted',
                                'step': step_idx,
                                'tier': 'L3_emergency',
                                'mode': em_out.mode,
                                'trigger': 'overflow_recovery',
                                'pruned_tool_outputs': em_out.pruned_tool_outputs,
                                'compacted_messages': em_out.compacted_messages,
                                'tokens_before': em_out.tokens_before,
                                'tokens_after': em_out.tokens_after,
                                'retained_messages': len(history),
                            })
                            continue
                    raise

            usage_obj = (turn.get('response') or {}).get('usage') or {}
            pt = usage_obj.get('prompt_tokens')
            if isinstance(pt, int) and pt > 0 and est_before_call > 0:
                last_prompt_tokens = pt
                raw_ratio = pt / float(est_before_call)
                if 0.3 <= raw_ratio <= 3.5:
                    calibration_ratio = 0.5 * calibration_ratio + 0.5 * raw_ratio
            steps_out.append({
                'step': step_idx,
                'turn_id': turn['turn_id'],
                'receipt_digest': turn['receipt_digest'],
                'usage_entry_digest': turn['usage_entry_digest'],
                'total_tokens': turn['response']['usage']['total_tokens'],
            })
            total_tokens_in_loop += int(turn['response']['usage']['total_tokens'])

            raw_tcs = turn['response'].get('tool_calls') or []
            waiting = _clarification(turn, raw_tcs, declared_names, allowed_set)
            if waiting:
                waiting_calls = raw_tcs
                turn, raw_tcs = waiting, []
            if not raw_tcs:
                if _appended_messages_out is not None:
                    for msg, source_turn in zip(generated_messages, generated_turns, strict=True):
                        _appended_messages_out.append({
                            'turn_id': source_turn,
                            'role': msg.role,
                            'content': msg.content,
                            'tool_call_id': msg.tool_call_id,
                            'tool_calls': [tc.to_dict() for tc in msg.tool_calls],
                            'model': model if msg.role == 'assistant' else '',
                        })
                    if waiting:
                        _appended_messages_out.extend(_waiting_entries(turn, waiting_calls, model))
                    final_content = turn['response'].get('content', '')
                    if final_content:
                        _appended_messages_out.append({
                            'role': 'assistant',
                            'content': final_content,
                            'tool_call_id': '',
                            'tool_calls': [],
                            'model': model,
                        })
                final_budget = compute_context_budget(
                    history,
                    model=model,
                    context_window=context_window,
                    max_output_tokens=max_tokens,
                    tools=step_tools,
                    actual_prompt_tokens=last_prompt_tokens,
                    calibration_ratio=calibration_ratio,
                    checkpoint_active=compaction_rev > 0,
                    checkpoint_revision=compaction_rev,
                    **(_trace.summary_budget(history) if _trace else {}),
                )
                loop_body = {
                    'tenant_id': turn['tenant_id'],
                    'grant_id': turn['grant_id'],
                    'work_order_id': turn['work_order_id'],
                    'status': turn['status'],
                    'step_count': len(steps_out),
                    'steps': steps_out,
                    'tool_invocations': tool_invocations,
                    'final_response': turn['response'],
                    'total_tokens_used_in_loop': total_tokens_in_loop,
                    'remaining_budget_tokens': turn['remaining_budget_tokens'],
                    'context_budget': final_budget.to_dict(),
                }
                if waiting:
                    loop_body['clarification'] = waiting['clarification']
                return dict(loop_body, loop_receipt_digest=_canonical_digest(loop_body))

            # Clear stale prompt_tokens as soon as new assistant/tool messages are about to be appended
            last_prompt_tokens = None

            if guard.handoff_required or step_idx >= guard.step_limit(max_steps):
                raise ValueError('agent-tool-loop-max-steps-exceeded')

            parsed_tcs = tuple(
                LlmToolCall(
                    call_id=tc['call_id'],
                    name=tc['name'],
                    arguments_json=tc['arguments_json'],
                )
                for tc in raw_tcs
            )
            seen_call_ids: set = set()
            validated_calls: list = []
            for tc in parsed_tcs:
                if tc.call_id in seen_call_ids:
                    raise ValueError(f'agent-tool-call-duplicate-id:{tc.call_id}')
                seen_call_ids.add(tc.call_id)
                if tc.name not in declared_names or tc.name not in allowed_set:
                    raise PermissionError(f'agent-tool-not-allowed:{tc.name}')
                args_obj = strict_parse_json_object(tc.arguments_json)
                validated_calls.append((tc, args_obj, _canonical_digest(args_obj)))

            assistant_tc_msg = LlmMessage(
                role='assistant',
                content=turn['response']['content'],
                tool_calls=parsed_tcs,
            )
            history.append(assistant_tc_msg)
            if _trace is not None:
                _trace.pending(history, len(generated_messages) + 1)
            generated_messages.append(assistant_tc_msg)
            generated_turns.append(turn['turn_id'])

            has_claim_port = isinstance(self._store, AgentToolCallClaimPort)
            turn_id_for_claims = turn['turn_id']
            exec_id_for_claims = turn.get('execution_id') or turn_id_for_claims
            step_guard_warnings: List[str] = []
            for tc, args_obj, args_digest in validated_calls:
                current_grant = self._store.get_grant(grant_id)
                if current_grant is None or current_grant['state'] != 'active':
                    raise PermissionError('agent-grant-revoked')
                if bool(current_grant.get('budget_frozen', False)):
                    raise PermissionError('agent-grant-budget-frozen-pending-reconciliation')
                if callable(_session_verify_fn) and not _session_verify_fn():
                    raise ValueError('agent-session-cas-conflict')
                if guard.handoff_required:
                    # Preserve one tool reply per call without dispatching queued actions after a gate.
                    skipped = LlmMessage(role='tool', content='{"ok":false,"error":"skipped-for-verification"}',
                                         tool_call_id=tc.call_id)
                    history.append(skipped)
                    if _trace is not None:
                        _trace.pending(history, len(generated_messages) + 1)
                    generated_messages.append(skipped)
                    generated_turns.append(turn_id_for_claims)
                    continue
                pre_dec = guard.before_dispatch(tc.name, args_obj)
                if pre_dec.action == 'blocked':
                    _emit_observer(event_observer, {
                        'kind': 'loop.blocked',
                        'step': step_idx,
                        'turn_id': turn_id_for_claims,
                        'call_id': tc.call_id,
                        'tool_name': tc.name,
                        'reason': pre_dec.reason,
                        'attempts': pre_dec.attempts,
                        'guidance': pre_dec.guidance,
                    })
                    raise ValueError(f'agent-tool-loop-blocked:{pre_dec.reason}')
                if has_claim_port:
                    claim = self._store.claim_tool_call_execution(
                        tenant_id=self._tenant_id,
                        turn_id=turn_id_for_claims,
                        tool_call_id=tc.call_id,
                        tool_name=tc.name,
                        args_digest=args_digest,
                        execution_id=exec_id_for_claims,
                        session_id=_session_id,
                    )
                    if not claim['claimed']:
                        raise RuntimeError(f"agent-tool-call-already-claimed:{claim['status']}")
                _emit_observer(event_observer, {
                    'kind': 'tool.started',
                    'step': step_idx,
                    'turn_id': turn_id_for_claims,
                    'call_id': tc.call_id,
                    'tool_name': tc.name,
                    'args': _sanitize_tool_args_for_telemetry(tc.name, args_obj),
                })
                try:
                    if callable(_session_verify_fn) and not _session_verify_fn():
                        raise ValueError('agent-session-cas-conflict')
                    tool_res = _execute_tool(tool_executor, tc, args_obj, turn_id_for_claims, exec_id_for_claims, verify=_session_verify_fn)
                    if not isinstance(tool_res, dict):
                        raise ValueError(f'agent-tool-invalid-result:{tc.name}')
                    if tc.name == 'update_plan':
                        tool_res.pop('_veronica_plan', None)
                    res_json = json.dumps(tool_res, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
                    res_digest = _canonical_digest(tool_res)
                except BaseException as exc:
                    _emit_observer(event_observer, {
                        'kind': 'tool.failed',
                        'step': step_idx,
                        'turn_id': turn_id_for_claims,
                        'call_id': tc.call_id,
                        'tool_name': tc.name,
                        'error': str(exc) or type(exc).__name__,
                    })
                    if has_claim_port:
                        try:
                            self._store.complete_tool_call_execution(
                                tenant_id=self._tenant_id,
                                turn_id=turn_id_for_claims,
                                tool_call_id=tc.call_id,
                                execution_id=exec_id_for_claims,
                                status='failed',
                                result_json='',
                                error_code=type(exc).__name__,
                            )
                        except Exception:
                            pass
                    raise
                if has_claim_port:
                    self._store.complete_tool_call_execution(
                        tenant_id=self._tenant_id,
                        turn_id=turn_id_for_claims,
                        tool_call_id=tc.call_id,
                        execution_id=exec_id_for_claims,
                        status='completed',
                        result_json=res_json,
                    )
                _emit_observer(event_observer, {
                    'kind': 'tool.completed',
                    'step': step_idx,
                    'turn_id': turn_id_for_claims,
                    'call_id': tc.call_id,
                    'tool_name': tc.name,
                    'args': _sanitize_tool_args_for_telemetry(tc.name, args_obj),
                    'output': _bound_tool_result_preview(tool_res),
                    'result_digest': res_digest,
                })
                tool_invocations.append({
                    'step': step_idx,
                    'call_id': tc.call_id,
                    'tool_name': tc.name,
                    'arguments_digest': args_digest,
                    'result_digest': res_digest,
                    'result': tool_res,
                })
                model_res_json = _model_tool_output(tc.name, res_json)
                tool_msg = LlmMessage(
                    role='tool',
                    content=model_res_json,
                    tool_call_id=tc.call_id,
                )
                history.append(tool_msg)
                if _trace is not None:
                    _trace.pending(history, len(generated_messages) + 1)
                generated_messages.append(replace(tool_msg, content='{"guidance":"reload with activate_skill"}')
                                          if tc.name == 'activate_skill' else tool_msg)
                generated_turns.append(turn['turn_id'])
                post_dec = guard.after_result(tc.name, args_obj, tool_res)
                if post_dec.action == 'warning':
                    step_guard_warnings.append(post_dec.guidance)
                    _emit_observer(event_observer, {
                        'kind': 'loop.warning',
                        'step': step_idx,
                        'turn_id': turn_id_for_claims,
                        'call_id': tc.call_id,
                        'tool_name': tc.name,
                        'reason': post_dec.reason,
                        'attempts': post_dec.attempts,
                        'guidance': post_dec.guidance,
                    })
                elif post_dec.action == 'blocked':
                    if (
                        post_dec.reason == 'no-effective-progress'
                        and guard.has_progress
                        and not guard.handoff_required
                        and step_idx < guard.step_limit(max_steps)
                    ):
                        guard.handoff_required = True
                        wrapup_guidance = (
                            '[System] Tool progress limit reached. Do NOT invoke any more tools. '
                            'Immediately present a clear, complete final Markdown response based strictly '
                            'on the verified data already collected above, and transparently note any items '
                            'that could not be fetched. Never fabricate missing figures or sources.'
                        )
                        step_guard_warnings.append(wrapup_guidance)
                        _emit_observer(event_observer, {
                            'kind': 'loop.warning',
                            'step': step_idx,
                            'turn_id': turn_id_for_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'reason': post_dec.reason,
                            'attempts': post_dec.attempts,
                            'guidance': wrapup_guidance,
                        })
                        break
                    _emit_observer(event_observer, {
                        'kind': 'loop.blocked',
                        'step': step_idx,
                        'turn_id': turn_id_for_claims,
                        'call_id': tc.call_id,
                        'tool_name': tc.name,
                        'reason': post_dec.reason,
                        'attempts': post_dec.attempts,
                        'guidance': post_dec.guidance,
                    })
                    raise ValueError(f'agent-tool-loop-blocked:{post_dec.reason}')
            if step_guard_warnings:
                history.append(LlmMessage(role='user', content='\n'.join(step_guard_warnings)))

        raise ValueError('agent-tool-loop-max-steps-exceeded')

    def tool_claim_store(self) -> AgentToolCallClaimPort:
        if not isinstance(self._store, AgentToolCallClaimPort):
            raise PermissionError('agent-tool-claim-store-required')
        return self._store

    def _require_session_store(self) -> AgentSessionStorePort:
        if not isinstance(self._store, AgentSessionStorePort):
            raise RuntimeError('agent-session-store-unsupported')
        return self._store

    def create_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        grant_id: str,
        system_prompt: str = '',
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        gid = _validate_id(grant_id, 'grant_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(system_prompt, str) and len(system_prompt) <= 16384, 'agent-session-invalid-system-prompt')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            self._reconcile_pending_turns_locked()
            grant = self._store.get_grant(gid)
            if grant is None:
                raise ValueError(f'agent-grant-not-found:{gid}')
            if grant['tenant_id'] != c_tenant or grant['principal_id'] != c_principal:
                raise PermissionError('agent-grant-principal-mismatch')
            if grant['state'] != 'active':
                raise PermissionError('agent-grant-revoked')
            return s_store.create_session(
                session_id=sid,
                tenant_id=self._tenant_id,
                principal_id=c_principal,
                grant_id=gid,
                system_prompt=system_prompt,
            )

    def list_sessions(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        include_all_tenant_metadata: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            rows = s_store.list_sessions(principal_id=None if include_all_tenant_metadata else c_principal)
        return {
            'tenant_id': self._tenant_id,
            'principal_id': c_principal,
            'session_count': len(rows),
            'sessions': rows,
        }

    def get_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        include_messages: bool = True,
        allow_metadata_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            sess = s_store.get_session(sid)
            if sess is None:
                raise ValueError(f'agent-session-not-found:{sid}')
            if sess['tenant_id'] != c_tenant:
                raise PermissionError('agent-session-tenant-mismatch')
            is_owner = sess['principal_id'] == c_principal
            if not is_owner and not allow_metadata_override:
                raise PermissionError('agent-session-principal-mismatch')
            if not is_owner or not include_messages or sess['state'] != 'active':
                out = dict(sess)
                out['system_prompt'] = ''
                out['messages'] = []
                return out
            out = dict(sess)
            out['messages'] = s_store.list_session_messages(sid)
            return out

    def get_session_tree(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        include_reasoning: bool = False,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        s_store = self._require_session_store()
        if not isinstance(s_store, AgentSessionTreePort):
            raise ValueError('agent-session-tree-unsupported')
        with self._lock, self._store_op_lock():
            return s_store.get_session_tree(
                session_id=sid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                include_reasoning=bool(include_reasoning),
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )

    def branch_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        target_entry_id: Optional[str],
        expected_version: Optional[int] = None,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        if target_entry_id is not None:
            _require(
                isinstance(target_entry_id, str) and bool(target_entry_id.strip()) and len(target_entry_id) <= 128,
                'agent-invalid-entry-id',
            )
            target_entry_id = target_entry_id.strip()
        if expected_version is not None:
            _require(type(expected_version) is int and expected_version >= 1, 'agent-invalid-session-version')
        s_store = self._require_session_store()
        if not isinstance(s_store, AgentSessionTreePort):
            raise ValueError('agent-session-tree-unsupported')
        with self._lock, self._store_op_lock():
            return s_store.switch_session_leaf(
                session_id=sid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                target_entry_id=target_entry_id,
                expected_version=expected_version,
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )

    def delete_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        reason: str = 'user-requested',
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(reason, str) and bool(reason.strip()) and len(reason) <= 256, 'agent-session-invalid-delete-reason')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            res = s_store.delete_session(
                session_id=sid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                reason=reason.strip(),
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )
            if isinstance(self._store, AgentRunIntentPort):
                try:
                    cancel_fn = self._store.cancel_active_session_runs
                    cancel_kwargs: Dict[str, Any] = {
                        'tenant_id': c_tenant,
                        'session_id': sid,
                        'caller_principal_id': c_principal,
                        'reason': reason.strip(),
                    }
                    if _accepts_kwarg(cancel_fn, 'allow_tenant_admin_override'):
                        cancel_kwargs['allow_tenant_admin_override'] = bool(allow_tenant_admin_override)
                    cancel_fn(**cancel_kwargs)
                except (RuntimeError, ValueError, OSError):
                    pass
            for active_rid in list(self._session_active_runs.get(sid, ())):
                ev = self._run_cancel_events.get(active_rid)
                if ev is not None:
                    ev.set()
            return res

    def execute_session_turn(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        work_order_id: str,
        model: str,
        user_message: str,
        max_tokens: int = 256,
        temperature: float = 0.0,
        tools: Tuple[LlmToolDefinition, ...] = (),
        allowed_tools: Optional[Iterable[str]] = None,
        tool_executor: Optional[Callable[[str, dict], dict]] = None,
        max_steps: int = 4,
        event_observer: Optional[Callable[[Dict[str, Any]], None]] = None,
        context_window: Optional[int] = None,
        active_plan_getter: Optional[Callable[[], Optional[Dict[str, Any]]]] = None,
        branch_checkpoint: Optional[Dict[str, Any]] = None,
        checkpoint_saver: Optional[Callable[[Dict[str, Any]], None]] = None,
        use_llm_compaction: bool = True,
        runtime_context: Optional[str] = None,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        wid = _validate_id(work_order_id, 'work_order_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(user_message, str) and bool(user_message.strip()), 'agent-session-invalid-user-message')
        _require(type(max_steps) is int and 1 <= max_steps <= MAX_TOOL_LOOP_STEPS, 'agent-tool-loop-invalid-max-steps')
        s_store = self._require_session_store()

        is_tree = isinstance(s_store, AgentSessionTreePort)
        session_exec_id = f'slot-{uuid.uuid4().hex[:16]}'
        slot_acquired = False

        with self._lock, self._store_op_lock():
            sess = s_store.get_session(sid)
            if sess is None:
                raise ValueError(f'agent-session-not-found:{sid}')
            if sess['tenant_id'] != c_tenant:
                raise PermissionError('agent-session-tenant-mismatch')
            if sess['principal_id'] != c_principal:
                raise PermissionError('agent-session-principal-mismatch')
            if sess['state'] != 'active' or sess.get('deletion_state', 'active') != 'active':
                raise PermissionError('agent-session-deleted')

            gid = sess['grant_id']
            expected_version = int(sess.get('version', 1))
            expected_leaf = sess.get('active_leaf_id')
            prior_rows = s_store.list_session_messages(sid)
            _require_clarification_readmission(prior_rows, wid)
            if is_tree:
                s_store.acquire_session_turn_slot(
                    session_id=sid,
                    caller_tenant_id=c_tenant,
                    caller_principal_id=c_principal,
                    expected_version=expected_version,
                    expected_active_leaf_id=expected_leaf,
                    execution_id=session_exec_id,
                    lease_expires_at=time.time() + max(60.0, self._lease_ttl_seconds * max(2, max_steps if tools else 1)),
                )
                slot_acquired = True
            branch_checkpoint, _ = branch_view(branch_checkpoint, prior_rows)
            prior_rows, checkpoint_applied = apply_branch_checkpoint_to_rows(prior_rows, branch_checkpoint)
            eff_system_prompt = (
                f"{sess['system_prompt']}\n\n{runtime_context}"
                if sess['system_prompt'] and runtime_context
                else (runtime_context or sess['system_prompt'])
            )
            trace = Trace.for_rows(prior_rows, eff_system_prompt, branch_checkpoint)
            usage = TurnUsage()
            llm_messages: list[LlmMessage] = []
            if eff_system_prompt:
                llm_messages.append(LlmMessage(role='system', content=eff_system_prompt))
            for row in prior_rows:
                raw_tcs = row.get('tool_calls') or []
                parsed_tcs = tuple(
                    LlmToolCall(
                        call_id=tc['call_id'],
                        name=tc['name'],
                        arguments_json=tc['arguments_json'],
                    )
                    for tc in raw_tcs
                )
                llm_messages.append(
                    LlmMessage(
                        role=row['role'],
                        content=row.get('content', ''),
                        tool_call_id=row.get('tool_call_id', ''),
                        tool_calls=parsed_tcs,
                    )
                )
            llm_messages.append(LlmMessage(role='user', content=user_message))
            trace.pending(llm_messages, 0)

        def _verify_sync_slot() -> bool:
            if not slot_acquired:
                return True
            return s_store.verify_session_turn_slot(
                session_id=sid,
                execution_id=session_exec_id,
                expected_version=expected_version,
            )

        new_msgs: list[dict] = [{'role': 'user', 'content': user_message, 'tool_call_id': '', 'tool_calls': []}]
        auto_compaction_rec: Dict[str, Any] = {}
        try:
            if tools:
                if tool_executor is None:
                    raise ValueError('agent-tool-executor-required')
                loop_appended: list = []
                result = measured(usage, self.execute_tool_loop,
                    _trace=trace, caller_tenant_id=c_tenant,
                    caller_principal_id=c_principal,
                    grant_id=gid,
                    work_order_id=wid,
                    model=model,
                    messages=tuple(llm_messages),
                    tools=tuple(tools),
                    allowed_tools=allowed_tools,
                    tool_executor=tool_executor,
                    max_steps=max_steps,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    _appended_messages_out=loop_appended,
                    _session_id=sid,
                    _session_verify_fn=_verify_sync_slot if slot_acquired else None,
                    event_observer=event_observer,
                    context_window=context_window,
                    active_plan_getter=active_plan_getter,
                    use_llm_compaction=use_llm_compaction,
                    initial_compaction_rev=int((branch_checkpoint or {}).get('revision') or 0) if checkpoint_applied else 0,
                    _latest_compaction_out=auto_compaction_rec,
                )
                new_msgs.extend(loop_appended)
            else:
                cur_plan = active_plan_getter() if callable(active_plan_getter) else None
                sync_summarizer = (
                    self._make_governed_compaction_summarizer(
                        caller_tenant_id=c_tenant,
                        caller_principal_id=c_principal,
                        grant_id=gid,
                        work_order_id=wid,
                        model=model,
                    )
                    if use_llm_compaction
                    else None
                )
                init_rev = int((branch_checkpoint or {}).get('revision') or 0) if checkpoint_applied else 0
                c_out = compact_history_tiered(
                    llm_messages,
                    model=model,
                    context_window=context_window,
                    max_output_tokens=max_tokens,
                    active_plan=cur_plan,
                    checkpoint_revision=init_rev + 1,
                    summarizer_fn=(lambda pair: measured(usage, sync_summarizer, pair)) if sync_summarizer else None,
                )
                em_compacted = False
                if c_out.compacted:
                    trace.record(llm_messages, c_out, 'automatic')
                    llm_messages = c_out.history
                    if c_out.compacted_messages > 0 and c_out.summary_text:
                        auto_compaction_rec.update({
                            'revision': init_rev + 1,
                            'summary_text': c_out.summary_text,
                            'compacted_message_count': c_out.compacted_messages,
                            'pruned_tool_outputs': c_out.pruned_tool_outputs,
                            'tokens_before': c_out.tokens_before,
                            'tokens_after': c_out.tokens_after,
                            'mode': c_out.mode,
                            'tier': c_out.tier,
                            'emergency': False,
                            'step_idx': 1,
                            'anchor_index': c_out.anchor_index,
                        })
                    _emit_observer(event_observer, {
                        'kind': 'context.compacted',
                        'step': 1,
                        'tier': c_out.tier,
                        'mode': c_out.mode,
                        'compacted_messages': c_out.compacted_messages,
                        'tokens_before': c_out.tokens_before,
                        'tokens_after': c_out.tokens_after,
                    })
                req = LlmCompletionRequest(
                    model=model,
                    messages=tuple(llm_messages),
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                try:
                    result = measured(usage, self.execute_turn,
                        caller_tenant_id=c_tenant,
                        caller_principal_id=c_principal,
                        grant_id=gid,
                        work_order_id=wid,
                        request=req,
                        output_window=resolve_model_context_window(model, context_window),
                    )
                except Exception as exc:
                    if is_context_length_error(str(exc)):
                        em_out = compact_history_tiered(
                            llm_messages,
                            model=model,
                            context_window=context_window,
                            max_output_tokens=max_tokens,
                            active_plan=cur_plan,
                            emergency=True,
                            checkpoint_revision=init_rev + 1,
                            summarizer_fn=None,
                        )
                        if em_out.compacted:
                            em_compacted = True
                            trace.record(llm_messages, em_out, 'overflow')
                            llm_messages = em_out.history
                            if em_out.compacted_messages > 0 and em_out.summary_text:
                                auto_compaction_rec.update({
                                    'revision': init_rev + 1,
                                    'summary_text': em_out.summary_text,
                                    'compacted_message_count': em_out.compacted_messages,
                                    'pruned_tool_outputs': em_out.pruned_tool_outputs,
                                    'tokens_before': em_out.tokens_before,
                                    'tokens_after': em_out.tokens_after,
                                    'mode': em_out.mode,
                                    'tier': 'L3_emergency',
                                    'emergency': True,
                                    'step_idx': 1,
                                    'anchor_index': em_out.anchor_index,
                                })
                            _emit_observer(event_observer, {
                                'kind': 'context.compacted',
                                'step': 1,
                                'tier': 'L3_emergency',
                                'trigger': 'overflow_recovery',
                                'mode': em_out.mode,
                                'compacted_messages': em_out.compacted_messages,
                                'tokens_before': em_out.tokens_before,
                                'tokens_after': em_out.tokens_after,
                            })
                            req = LlmCompletionRequest(
                                model=model,
                                messages=tuple(llm_messages),
                                max_tokens=max_tokens,
                                temperature=temperature,
                            )
                            result = measured(usage, self.execute_turn,
                                caller_tenant_id=c_tenant,
                                caller_principal_id=c_principal,
                                grant_id=gid,
                                work_order_id=wid,
                                request=req,
                                output_window=resolve_model_context_window(model, context_window),
                            )
                        else:
                            raise
                    else:
                        raise
                pt = ((result.get('response') or {}).get('usage') or {}).get('prompt_tokens')
                result = dict(
                    result,
                    context_budget=compute_context_budget(
                        llm_messages,
                        model=model,
                        context_window=context_window,
                        max_output_tokens=max_tokens,
                        actual_prompt_tokens=pt if isinstance(pt, int) else None,
                        checkpoint_active=checkpoint_applied or c_out.compacted or em_compacted,
                        checkpoint_revision=auto_compaction_rec.get('revision', init_rev),
                        **trace.summary_budget(llm_messages),
                    ).to_dict(),
                )
                assistant_content = result['response'].get('content', '')
                if assistant_content:
                    new_msgs.append({
                        'role': 'assistant',
                        'content': assistant_content,
                        'tool_call_id': '',
                        'tool_calls': [],
                        'model': model,
                    })

            turn_id_tag = result.get('turn_id', '')
            for m in new_msgs:
                m.setdefault('turn_id', turn_id_tag)

            with self._lock, self._store_op_lock():
                if is_tree:
                    cas_fn = s_store.append_session_entries_cas
                    cas_kwargs: Dict[str, Any] = {
                        'session_id': sid,
                        'tenant_id': self._tenant_id,
                        'expected_version': expected_version,
                        'expected_active_leaf_id': expected_leaf,
                        'entries': new_msgs,
                    }
                    if _accepts_kwarg(cas_fn, 'execution_id'):
                        cas_kwargs['execution_id'] = session_exec_id
                    cas_res = cas_fn(**cas_kwargs)
                    try:
                        trace.commit(checkpoint_saver, auto_compaction_rec, cas_res, usage.snapshot())
                    except Exception:
                        # The turn is already committed. Loss of diagnostics must not trigger a retry.
                        pass
                    return dict(
                        result,
                        session_id=sid,
                        grant_id=gid,
                        version=cas_res['version'],
                        active_leaf_id=cas_res['active_leaf_id'],
                        message_count=int(cas_res['active_path_count']),
                        appended_message_count=len(new_msgs),
                    )
                new_count = s_store.append_session_messages(
                    session_id=sid,
                    tenant_id=self._tenant_id,
                    messages=new_msgs,
                )
                return dict(
                    result,
                    session_id=sid,
                    grant_id=gid,
                    message_count=new_count,
                    appended_message_count=len(new_msgs),
                )
        finally:
            if slot_acquired:
                try:
                    with self._lock, self._store_op_lock():
                        s_store.release_session_turn_slot(session_id=sid, execution_id=session_exec_id)
                except Exception:
                    pass
