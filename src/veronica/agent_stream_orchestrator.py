"""Streaming turn and session orchestration with cancellation and observer emission (P2-01)."""

from __future__ import annotations

from dataclasses import replace

import concurrent.futures
import contextlib
import contextvars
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
    DEFAULT_TOOL_ARGS_MAX_BYTES,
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
from veronica.agent_tool_loop import (
    _DELIVERY_FINALIZATION_TOOL_NAMES,
    _MAX_UNDECLARED_TOOL_RECOVERIES_PER_TURN,
    _SANDBOX_MUTATING_TOOL_NAMES,
    _SECRET_VALUE_RE,
    _SENSITIVE_ARG_TOKENS,
    _bound_tool_result_preview,
    _build_completion_gate_nudge,
    _build_concrete_fallback_summary,
    _build_final_synthesis_prompt,
    _build_length_recovery_note,
    _build_token_usage_summary,
    _build_undeclared_tool_error_result,
    _build_urgent_delivery_note,
    _collect_presented_signatures,
    _collect_sandbox_file_inventory,
    _execute_tool,
    _extract_safe_display_meta,
    _has_accepted_present_files_in_entries,
    _merge_active_deferred_tools,
    _model_tool_output,
    _partition_tool_call_batches,
    _persist_skill_activation_summary,
    _read_bound_skills,
    _reconcile_plan_on_clean_completion,
    _record_tool_pre_exec_failure_telemetry,
    _record_tool_serialization_failure_telemetry,
    _record_undeclared_tool_guard_telemetry,
    _redact_secret_patterns,
    _sanitize_tool_args_for_telemetry,
    _serialize_tool_result_strict,
    _summarize_tool_call_args,
    _try_auto_harvest_outputs,
    evaluate_completion_gate,
)
from veronica.run_execution_log import classify_run_error_code


class AgentStreamOrchestratorMixin:
    """Mixin encapsulating streaming LLM turns and multi-step streaming session runs."""

    def stream_turn(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        request: LlmCompletionRequest,
        output_window: Optional[int] = None,
        cancel_event: Optional[threading.Event] = None,
        run_id: Optional[str] = None,
        parent_run_id: Optional[str] = None,
        delegation=None,
        _usage: Optional[TurnUsage] = None,
    ) -> Iterator[AgentEvent]:
        """Execute a governed streaming turn yielding separated `AgentEvent`s with strict Stage A-F accounting."""
        compat = self.resolve_compat(request.model)
        eff_run_id = run_id or f'run-{uuid.uuid4().hex[:12]}'
        exec_intent_id = f'runexec-{uuid.uuid4().hex[:16]}'
        ev_cancel = self.register_run_intent(
            run_id=eff_run_id,
            principal_id=caller_principal_id,
            execution_id=exec_intent_id,
            cancel_event=cancel_event,
        )

        def _is_cancelled() -> bool:
            return (
                ev_cancel.is_set()
                or self.is_run_cancelled(eff_run_id)
                or (bool(parent_run_id) and self.is_run_cancelled(parent_run_id))  # type: ignore[arg-type]
            )

        try:
            ctx = self._begin_turn_dispatch(
                caller_tenant_id=caller_tenant_id,
                caller_principal_id=caller_principal_id,
                grant_id=grant_id,
                work_order_id=work_order_id,
                request=request,
                output_window=output_window,
                cancel_check=_is_cancelled,
                defer_dispatch=True,
            )
            from veronica.agent_turn_fencing import _record_budget_fence_telemetry
            _record_budget_fence_telemetry(ctx)
            request = ctx['request']
        except BaseException as exc:
            try:
                self.complete_run_intent(
                    run_id=eff_run_id,
                    final_state='cancelled' if 'cancelled' in str(exc) else 'failed',
                    execution_id=exec_intent_id,
                    principal_id=caller_principal_id,
                )
            except Exception:
                pass
            raise

        turn_id = ctx['turn_id']
        execution_id = ctx['execution_id']
        seq = 1
        hb: Optional[_LeaseHeartbeat] = None
        settled_or_closed = False
        provider_dispatched = False
        initial_stream_mode = 'unknown' if isinstance(self._provider, StreamingLlmProviderPort) else 'buffered_fallback'
        try:
            yield AgentEvent(
                event_type='turn_start',
                turn_id=turn_id,
                execution_id=execution_id,
                seq=seq,
                payload={
                    'run_id': eff_run_id,
                    'model': request.model,
                    'grant_id': ctx['grant_id'],
                    'work_order_id': ctx['work_order_id'],
                    'stream_mode': initial_stream_mode,
                    'budget_telemetry': ctx.get('budget_telemetry'),
                },
            )
            seq += 1

            if _is_cancelled():
                ev_cancel.set()
                raise PermissionError('agent-turn-cancelled')

            if delegation is not None:
                delegation.validate()
            self._authorize_deferred_dispatch(ctx)
            if isinstance(self._store, AgentTurnExecutionFencePort):
                hb = _LeaseHeartbeat(
                    store=self._store,
                    turn_id=turn_id,
                    execution_id=execution_id,
                    owner_epoch=int(ctx['owner_epoch']),
                    ttl_seconds=self._lease_ttl_seconds,
                    cancel_event=ev_cancel,
                )
                hb.start()

            agg = ToolCallChunkAggregator()
            text_parts: list = []
            reasoning_parts: list = []
            reasoning_opaque_val = ''
            seen_usage: Optional[LlmUsageRecord] = None
            finish_reason = ''
            model_out = request.model
            provider_id_out = 'provider'
            saw_terminal = False
            observed_stream_mode = initial_stream_mode

            if delegation is not None:
                delegation.validate()
                delegation.dispatched = True
            provider_dispatched = True
            if isinstance(self._provider, StreamingLlmProviderPort):
                event_iter = self._provider.stream(request, cancel_event=ev_cancel, compat=compat)
                for p_ev in event_iter:
                    if delegation is not None:
                        delegation.validate()
                    if _is_cancelled() or (hb is not None and hb.fenced):
                        ev_cancel.set()
                        raise PermissionError('agent-execution-fenced' if (hb is not None and hb.fenced) else 'agent-turn-cancelled')
                    ev_stream_mode = getattr(p_ev, 'stream_mode', '')
                    if ev_stream_mode in ('incremental', 'buffered_fallback', 'unknown'):
                        observed_stream_mode = ev_stream_mode
                    if p_ev.model:
                        model_out = p_ev.model
                    if p_ev.provider_id:
                        provider_id_out = p_ev.provider_id
                    if p_ev.event_type == 'text_delta':
                        text_parts.append(p_ev.text_delta)
                        yield AgentEvent(
                            event_type='text_delta',
                            turn_id=turn_id,
                            execution_id=execution_id,
                            seq=seq,
                            payload={'delta': p_ev.text_delta, 'choice_index': p_ev.choice_index},
                        )
                        seq += 1
                    elif p_ev.event_type == 'thinking_delta':
                        if p_ev.thinking_delta:
                            if p_ev.expose_reasoning is True or (p_ev.expose_reasoning is None and compat.capture_reasoning):
                                reasoning_parts.append(p_ev.thinking_delta)
                            should_expose_delta = (
                                p_ev.expose_reasoning is True
                                or (p_ev.expose_reasoning is None and compat.capture_reasoning and compat.expose_reasoning_to_client)
                            )
                            if should_expose_delta:
                                yield AgentEvent(
                                    event_type='thinking_delta',
                                    turn_id=turn_id,
                                    execution_id=execution_id,
                                    seq=seq,
                                    payload={'delta': p_ev.thinking_delta},
                                )
                                seq += 1
                    elif p_ev.event_type == 'tool_call_delta':
                        agg.add_delta(
                            slot_key=(p_ev.choice_index, p_ev.tool_call_index),
                            tool_call_id=p_ev.tool_call_id or None,
                            name=p_ev.tool_name or None,
                            arguments_delta=p_ev.arguments_delta,
                        )
                        if agg.overflow:
                            continue
                        yield AgentEvent(
                            event_type='tool_call_delta',
                            turn_id=turn_id,
                            execution_id=execution_id,
                            seq=seq,
                            payload={
                                'choice_index': p_ev.choice_index,
                                'tool_call_index': p_ev.tool_call_index,
                                'call_id': p_ev.tool_call_id,
                                'name': p_ev.tool_name,
                                'arguments_delta': p_ev.arguments_delta,
                            },
                        )
                        seq += 1
                    elif p_ev.event_type == 'usage':
                        if p_ev.usage is not None:
                            seen_usage = p_ev.usage
                    elif p_ev.event_type == 'completed':
                        saw_terminal = True
                        if p_ev.usage is not None:
                            seen_usage = p_ev.usage
                        finish_reason = p_ev.finish_reason or finish_reason
                        if p_ev.reasoning_content and not reasoning_parts:
                            reasoning_parts.append(p_ev.reasoning_content)
                        if p_ev.reasoning_opaque:
                            reasoning_opaque_val = p_ev.reasoning_opaque
                        if p_ev.tool_calls and not agg.has_pending():
                            for idx, tc in enumerate(p_ev.tool_calls):
                                agg.add_delta(
                                    slot_key=(0, idx),
                                    tool_call_id=tc.call_id,
                                    name=tc.name,
                                    arguments_delta=tc.arguments_json,
                                )
            else:
                observed_stream_mode = 'buffered_fallback'
                if _accepts_kwarg(self._provider.complete, 'compat'):
                    res_sync = self._provider.complete(request, compat=compat)  # type: ignore[call-arg]
                else:
                    res_sync = self._provider.complete(request)
                if (
                    not isinstance(res_sync, LlmCompletionResponse)
                    or not isinstance(res_sync.usage, LlmUsageRecord)
                    or _SHA256_RE.fullmatch(res_sync.response_digest) is None
                ):
                    raise LlmProviderError('agent-invalid-provider-response')
                model_out = res_sync.model
                provider_id_out = res_sync.provider_id
                finish_reason = res_sync.finish_reason
                if res_sync.reasoning_content:
                    reasoning_parts.append(res_sync.reasoning_content)
                if res_sync.reasoning_opaque:
                    reasoning_opaque_val = res_sync.reasoning_opaque
                if res_sync.content:
                    text_parts.append(res_sync.content)
                    yield AgentEvent(
                        event_type='text_delta',
                        turn_id=turn_id,
                        execution_id=execution_id,
                        seq=seq,
                        payload={'delta': res_sync.content, 'choice_index': 0},
                    )
                    seq += 1
                if res_sync.tool_calls:
                    for idx, tc in enumerate(res_sync.tool_calls):
                        agg.add_delta(
                            slot_key=(0, idx),
                            tool_call_id=tc.call_id,
                            name=tc.name,
                            arguments_delta=tc.arguments_json,
                        )
                        yield AgentEvent(
                            event_type='tool_call_delta',
                            turn_id=turn_id,
                            execution_id=execution_id,
                            seq=seq,
                            payload={
                                'choice_index': 0,
                                'tool_call_index': idx,
                                'call_id': tc.call_id,
                                'name': tc.name,
                                'arguments_delta': tc.arguments_json,
                            },
                        )
                        seq += 1
                seen_usage = res_sync.usage
                saw_terminal = True

            if hb is not None:
                hb.stop()
                hb_fenced = bool(hb.fenced)
                hb = None
            else:
                hb_fenced = False

            if not saw_terminal:
                raise LlmProviderError('llm-provider-stream-incomplete')
            if seen_usage is None:
                raise LlmProviderError('llm-provider-missing-usage')

            tool_calls = agg.finalize() if finish_reason != 'length' and agg.has_pending() else ()
            content_final = ''.join(text_parts)
            receipt_fn = getattr(self._provider, 'last_execution_receipt', None)
            exec_receipt = receipt_fn() if callable(receipt_fn) else None
            exec_compat = exec_receipt.get('executed_compat') if isinstance(exec_receipt, dict) else None
            if isinstance(exec_compat, dict):
                eff_capture = bool(exec_compat.get('capture_reasoning', False))
                eff_expose = bool(exec_compat.get('expose_reasoning_to_client', False))
                eff_replay_mode = str(exec_compat.get('reasoning_replay') or 'disabled')
            else:
                eff_capture = compat.capture_reasoning
                eff_expose = compat.expose_reasoning_to_client
                eff_replay_mode = compat.reasoning_replay
            reasoning_final = ''.join(reasoning_parts) if eff_capture else ''
            opaque_final = reasoning_opaque_val if (eff_capture or eff_replay_mode in ('same_turn', 'required_for_tool_continuation')) else ''
            eff_finish = finish_reason or ('tool_calls' if tool_calls else 'stop')
            norm_res = _build_normalized_response(
                content=content_final,
                finish_reason=eff_finish,
                model=model_out,
                provider_id=provider_id_out,
                prompt_tokens=seen_usage.prompt_tokens,
                completion_tokens=seen_usage.completion_tokens,
                total_tokens=seen_usage.total_tokens,
                tool_calls=tool_calls,
                reasoning_content=reasoning_final,
                reasoning_opaque=opaque_final,
                cached_prompt_tokens=seen_usage.cached_prompt_tokens,
            )
            turn_res = measured(_usage or nested_usage.get(), self._settle_and_finalize_turn,
                                ctx, res=norm_res, hb_fenced=hb_fenced)
            settled_or_closed = True
            try:
                self.complete_run_intent(
                    run_id=eff_run_id,
                    final_state='completed',
                    execution_id=exec_intent_id,
                    principal_id=caller_principal_id,
                )
            except Exception:
                pass
            yield AgentEvent(
                event_type='turn_end',
                turn_id=turn_id,
                execution_id=execution_id,
                seq=seq,
                payload={
                    'run_id': eff_run_id,
                    'turn_result': turn_res,
                    'stream_mode': observed_stream_mode,
                    'reasoning_content': reasoning_final if (eff_capture and eff_expose) else '',
                    'internal_reasoning_content': reasoning_final if eff_capture else '',
                    'internal_reasoning_opaque': opaque_final,
                    'internal_reasoning_replay_mode': eff_replay_mode,
                    'internal_reasoning_provider_id': provider_id_out,
                    'internal_reasoning_model_id': model_out,
                },
            )
        except BaseException as exc:
            if hb is not None:
                hb.stop()
                hb = None
            if not settled_or_closed:
                is_cancel = isinstance(exc, GeneratorExit) or 'cancelled' in str(exc)
                err_code = (
                    'agent-stream-client-disconnected'
                    if isinstance(exc, GeneratorExit)
                    else (str(exc) if str(exc) else type(exc).__name__)
                )
                try:
                    if (
                        not provider_dispatched
                        or isinstance(exc, (LlmProviderCircuitOpenError, ImageNotDispatched))
                        or (
                            isinstance(exc, LlmProviderError)
                            and is_verified_pre_inference_overflow_error(err_code)
                        )
                    ):
                        if delegation is not None:
                            delegation.dispatched = False
                        with self._lock, self._store_op_lock():
                            self._abort_not_dispatched_locked(
                                turn_id=turn_id,
                                grant_id=ctx['grant_id'],
                                tenant_id=ctx['tenant_id'],
                                work_order_id=ctx['work_order_id'],
                                request_digest=ctx['request_digest'],
                                execution_id=execution_id,
                                owner_epoch=int(ctx['owner_epoch']),
                                error_code=err_code,
                                terminal_status='cancelled' if is_cancel else 'failed',
                            )
                    else:
                        self._record_dispatched_failure(
                            ctx,
                            error_code=err_code,
                            terminal_status='cancelled' if is_cancel else 'failed',
                            observed_usage=False,
                        )
                except Exception:
                    pass
                settled_or_closed = True
                try:
                    self.complete_run_intent(
                        run_id=eff_run_id,
                        final_state='cancelled' if is_cancel else 'failed',
                        execution_id=exec_intent_id,
                        principal_id=caller_principal_id,
                    )
                except Exception:
                    pass
                if not isinstance(exc, GeneratorExit):
                    yield AgentEvent(
                        event_type='cancelled' if is_cancel else 'error',
                        turn_id=turn_id,
                        execution_id=execution_id,
                        seq=seq,
                        payload={'run_id': eff_run_id, 'error': err_code},
                    )
            if isinstance(exc, GeneratorExit):
                return
        finally:
            if hb is not None:
                hb.stop()
            if not settled_or_closed:
                try:
                    if not provider_dispatched:
                        with self._lock, self._store_op_lock():
                            self._abort_not_dispatched_locked(
                                turn_id=turn_id,
                                grant_id=ctx['grant_id'],
                                tenant_id=ctx['tenant_id'],
                                work_order_id=ctx['work_order_id'],
                                request_digest=ctx['request_digest'],
                                execution_id=execution_id,
                                owner_epoch=int(ctx['owner_epoch']),
                                error_code='agent-stream-aborted',
                                terminal_status='failed',
                            )
                    else:
                        self._record_dispatched_failure(
                            ctx,
                            error_code='agent-stream-aborted',
                            terminal_status='failed',
                            observed_usage=False,
                        )
                except Exception:
                    pass
                try:
                    self.complete_run_intent(
                        run_id=eff_run_id,
                        final_state='failed',
                        execution_id=exec_intent_id,
                        principal_id=caller_principal_id,
                    )
                except Exception:
                    pass

    def stream_session_turn(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        work_order_id: str,
        model: str,
        user_message: str,
        max_tokens: int = 256,
        temperature: Optional[float] = 0.0,
        reasoning_effort: str = '',
        tools: Tuple[LlmToolDefinition, ...] = (),
        allowed_tools: Optional[Iterable[str]] = None,
        tool_executor: Optional[Callable[[str, dict], dict]] = None,
        max_steps: int = 4,
        cancel_event: Optional[threading.Event] = None,
        run_id: Optional[str] = None,
        event_observer: Optional[Callable[[Dict[str, Any]], None]] = None,
        context_window: Optional[int] = None,
        active_plan_getter: Optional[Callable[[], Optional[Dict[str, Any]]]] = None,
        branch_checkpoint: Optional[Dict[str, Any]] = None,
        checkpoint_saver: Optional[Callable[[Dict[str, Any]], None]] = None,
        use_llm_compaction: bool = True,
        runtime_context: Optional[str] = None,
        ephemeral_user_prefix: Optional[str] = None,
    ) -> Iterator[AgentEvent]:
        """Streaming multi-turn / tool-loop session turn with CAS branch barrier and run cancel."""
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        wid = _validate_id(work_order_id, 'work_order_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(user_message, str) and bool(user_message.strip()), 'agent-session-invalid-user-message')
        _require(type(max_steps) is int and 1 <= max_steps <= MAX_TOOL_LOOP_STEPS, 'agent-tool-loop-invalid-max-steps')
        if tools:
            _require(callable(tool_executor), 'agent-tool-executor-required')
        s_store = self._require_session_store()
        is_tree = isinstance(s_store, AgentSessionTreePort)
        compat = self.resolve_compat(model)
        eff_run_id = run_id or f'run-{uuid.uuid4().hex[:12]}'
        exec_intent_id = f'runexec-{uuid.uuid4().hex[:16]}'
        ev_cancel = self.register_run_intent(
            run_id=eff_run_id,
            principal_id=c_principal,
            session_id=sid,
            execution_id=exec_intent_id,
            cancel_event=cancel_event,
        )
        session_exec_id = f'slot-{exec_intent_id}'
        slot_acquired = False

        try:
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
                steps_limit = max_steps if tools else 1
                if is_tree:
                    s_store.acquire_session_turn_slot(
                        session_id=sid,
                        caller_tenant_id=c_tenant,
                        caller_principal_id=c_principal,
                        expected_version=expected_version,
                        expected_active_leaf_id=expected_leaf,
                        execution_id=session_exec_id,
                        lease_expires_at=time.time() + max(60.0, self._lease_ttl_seconds * max(2, steps_limit)),
                    )
                    slot_acquired = True

                # Project reasoning onto the outbound wire strictly per `ModelCompatibility`:
                # - 'disabled' / 'same_turn': never replay prior turns' reasoning (only in-flight loop steps).
                # - 'required_for_tool_continuation': only keep same-model reasoning on an unclosed trailing continuation.
                load_prior_reasoning = (compat.reasoning_replay == 'required_for_tool_continuation')
                prior_rows = (
                    s_store.list_session_messages(sid, include_reasoning=load_prior_reasoning)
                    if is_tree
                    else s_store.list_session_messages(sid)
                )
                _require_clarification_readmission(prior_rows, wid)
                branch_checkpoint, _ = branch_view(branch_checkpoint, prior_rows)
                prior_rows, checkpoint_applied = apply_branch_checkpoint_to_rows(prior_rows, branch_checkpoint)
                eff_system_prompt = (
                    f"{sess['system_prompt']}\n\n{runtime_context}"
                    if sess['system_prompt'] and runtime_context
                    else (runtime_context or sess['system_prompt'])
                )
                trace = Trace.for_rows(prior_rows, eff_system_prompt, branch_checkpoint)
                usage = TurnUsage()
                last_user_idx = -1
                for idx, row in enumerate(prior_rows):
                    if row.get('role') == 'user':
                        last_user_idx = idx
                unclosed_cont_start = -1
                if load_prior_reasoning and prior_rows:
                    tail_after_user = prior_rows[last_user_idx + 1:]
                    has_terminal_assistant = any(
                        r.get('role') == 'assistant' and not (r.get('tool_calls') or [])
                        for r in tail_after_user
                    )
                    if tail_after_user and not has_terminal_assistant:
                        unclosed_cont_start = last_user_idx + 1

                history: list[LlmMessage] = []
                if eff_system_prompt:
                    history.append(LlmMessage(role='system', content=eff_system_prompt))
                for idx, row in enumerate(prior_rows):
                    raw_tcs = row.get('tool_calls') or []
                    parsed_tcs = tuple(
                        LlmToolCall(
                            call_id=tc['call_id'],
                            name=tc['name'],
                            arguments_json=tc['arguments_json'],
                        )
                        for tc in raw_tcs
                    )
                    wire_reasoning = ''
                    wire_r_prov = ''
                    wire_r_model = ''
                    row_prov = str(row.get('provider_id') or '').strip()
                    row_mod = str(row.get('model') or '').strip()
                    if (
                        unclosed_cont_start != -1
                        and idx >= unclosed_cont_start
                        and row.get('role') == 'assistant'
                        and bool(raw_tcs)
                        and row_prov
                        and row_mod == model
                    ):
                        wire_reasoning = row.get('reasoning_content', '') or ''
                        if wire_reasoning:
                            wire_r_prov = row_prov
                            wire_r_model = row_mod
                    history.append(
                        LlmMessage(
                            role=row['role'],
                            content=row.get('content', ''),
                            tool_call_id=row.get('tool_call_id', ''),
                            tool_calls=parsed_tcs,
                            reasoning_content=wire_reasoning,
                            reasoning_provider_id=wire_r_prov,
                            reasoning_model_id=wire_r_model,
                        )
                    )
                llm_user_content = (
                    f'{ephemeral_user_prefix}\n\n{user_message}'
                    if (ephemeral_user_prefix and isinstance(user_message, str))
                    else user_message
                )
                history.append(LlmMessage(role='user', content=llm_user_content))
                trace.pending(history, 0)
        except BaseException:
            if slot_acquired:
                try:
                    with self._lock, self._store_op_lock():
                        s_store.release_session_turn_slot(session_id=sid, execution_id=session_exec_id)
                except Exception:
                    pass
            try:
                self.complete_run_intent(
                    run_id=eff_run_id,
                    final_state='failed',
                    session_id=sid,
                    execution_id=exec_intent_id,
                    principal_id=c_principal,
                )
            except Exception:
                pass
            raise

        declared_names = {t.name for t in tools}
        has_explicit_allowed = allowed_tools is not None
        allowed_set = declared_names
        if allowed_tools is not None:
            allowed_set = {t.strip() for t in allowed_tools if isinstance(t, str) and t.strip()}

        new_entries: list[dict] = [{'role': 'user', 'content': user_message, 'tool_call_id': '', 'tool_calls': []}]
        seq = 1
        final_turn_res: Optional[dict] = None
        last_internal_reasoning = ''
        last_internal_opaque = ''
        last_internal_replay_mode = 'disabled'
        last_internal_provider_id = ''
        last_internal_model_id = ''
        aborted = False
        sess_committed = False
        soft_landing_nudged_limit = 0
        urgent_landing_nudged_limit = 0
        ran_sandbox_mutation = False
        asked_clarification = False
        waiting_clarification = False
        has_tool_activity = False
        cap_stop_reason = ''
        last_step_turn_id = ''
        last_step_exec_id = ''
        last_observed_stream_mode = 'unknown'
        step_tools: Tuple[LlmToolDefinition, ...] = tools

        try:
            invalid_tc_recoveries = 0
            length_recoveries = 0
            overflow_recoveries = 0
            completion_gate_nudges = 0
            undeclared_tool_recoveries = 0
            stream_prompt_tokens = 0
            stream_cached_prompt_tokens = 0
            stream_completion_tokens = 0
            stream_total_tokens = 0
            calibration_ratio = 1.0
            last_prompt_tokens: Optional[int] = None
            compaction_rev = int((branch_checkpoint or {}).get('revision') or 0) if checkpoint_applied else 0
            stream_auto_compaction: Dict[str, Any] = {}
            stream_summarizer = (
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
            guard = ToolExecutionGuard(initial_plan=active_plan_getter() if callable(active_plan_getter) else None)
            yield AgentEvent(
                event_type='agent_start',
                seq=seq,
                payload={'run_id': eff_run_id, 'session_id': sid, 'grant_id': gid, 'model': model,
                         'origin_leaf': expected_leaf},
            )
            seq += 1

            for step_idx in range(1, steps_limit + 1):
                if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                    ev_cancel.set()
                    yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                    aborted = True
                    return

                cur_tools, cur_declared_names, cur_allowed_set = _merge_active_deferred_tools(
                    tools, declared_names, allowed_set, tool_executor, explicit_allowed=has_explicit_allowed
                )
                cur_plan = active_plan_getter() if callable(active_plan_getter) else None
                c_out = compact_history_tiered(
                    history,
                    model=model,
                    context_window=context_window,
                    max_output_tokens=max_tokens,
                    tools=cur_tools,
                    actual_prompt_tokens=last_prompt_tokens,
                    calibration_ratio=calibration_ratio,
                    active_plan=cur_plan,
                    checkpoint_revision=compaction_rev + 1,
                    summarizer_fn=(lambda pair: measured(usage, stream_summarizer, pair)) if stream_summarizer else None,
                )
                if c_out.compacted:
                    step_insight = trace.record(history, c_out, 'automatic')
                    history = c_out.history
                    if c_out.compacted_messages > 0:
                        compaction_rev += 1
                        if c_out.summary_text:
                            stream_auto_compaction.update({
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
                    compact_ev_payload = {
                        'run_id': eff_run_id,
                        'tier': c_out.tier,
                        'mode': c_out.mode,
                        'insight': step_insight,
                        'turn_usage': usage.snapshot(),
                        'checkpoint_revision': compaction_rev,
                        'pruned_tool_outputs': c_out.pruned_tool_outputs,
                        'compacted_messages': c_out.compacted_messages,
                        'tokens_before': c_out.tokens_before,
                        'tokens_after': c_out.tokens_after,
                        'retained_messages': len(history),
                        'fallback_reason': c_out.fallback_reason,
                        'context_budget': c_out.budget_after.to_dict() if c_out.budget_after else None,
                    }
                    _emit_observer(event_observer, {
                        'kind': 'context.compacted',
                        'step': step_idx,
                        **compact_ev_payload,
                    })
                    yield AgentEvent(
                        event_type='context_compacted',
                        seq=seq,
                        payload=compact_ev_payload,
                    )
                    seq += 1

                cur_step_limit = guard.step_limit(steps_limit)
                is_final_wrapup = bool(tools) and steps_limit >= 4 and step_idx == cur_step_limit and step_idx > 1
                remaining_tool_steps = cur_step_limit - step_idx
                soft_window = 5 if cur_step_limit >= 24 else 3
                is_delivery_nudge = (
                    bool(tools)
                    and not guard.handoff_required
                    and not is_final_wrapup
                    and soft_landing_nudged_limit != cur_step_limit
                    and steps_limit >= 6
                    and step_idx > 1
                    and 1 <= remaining_tool_steps <= soft_window
                )
                is_urgent_nudge = (
                    bool(tools)
                    and not guard.handoff_required
                    and not is_final_wrapup
                    and not is_delivery_nudge
                    and urgent_landing_nudged_limit != cur_step_limit
                    and cur_step_limit >= 24
                    and step_idx > 1
                    and 1 <= remaining_tool_steps <= 3
                )
                delivery_tools = tuple(t for t in cur_tools if t.name in _DELIVERY_FINALIZATION_TOOL_NAMES)
                force_delivery_phase = (
                    bool(tools)
                    and not guard.handoff_required
                    and not is_final_wrapup
                    and cur_step_limit >= 24
                    and 1 <= remaining_tool_steps <= 3
                    and bool(delivery_tools)
                    and any(t.name == 'present_files' for t in delivery_tools)
                    and ran_sandbox_mutation
                    and not _has_accepted_present_files_in_entries(new_entries)
                )
                step_tools = (
                    ()
                    if guard.handoff_required or is_final_wrapup
                    else (delivery_tools if force_delivery_phase else cur_tools)
                )
                step_declared_names = frozenset(t.name for t in step_tools)
                if is_delivery_nudge:
                    soft_landing_nudged_limit = cur_step_limit
                    nudge_note = (
                        f'[System] Tool budget soft-landing: only {remaining_tool_steps} tool step(s) remain in this turn. '
                        'STOP further exploration, rewrites, or package installs immediately. '
                        'Finalize deliverable(s) into /mnt/user-data/outputs/, verify with sandbox_verify_artifact, '
                        'call present_files to publish them, and mark completed steps done via update_plan '
                        '(you may batch present_files and update_plan together).'
                    )
                    if history and history[-1].role == 'user':
                        history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{nudge_note}')
                    else:
                        history.append(LlmMessage(role='user', content=nudge_note))
                elif is_urgent_nudge:
                    urgent_landing_nudged_limit = cur_step_limit
                    urgent_note = _build_urgent_delivery_note(
                        remaining_tool_steps,
                        force_delivery_phase=force_delivery_phase,
                    )
                    if history and history[-1].role == 'user':
                        history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{urgent_note}')
                    else:
                        history.append(LlmMessage(role='user', content=urgent_note))
                if is_final_wrapup:
                    wrapup_note = (
                        '[System] You have reached the final execution step for this turn. '
                        'Do NOT call any more tools. Provide a clear, complete final response summarizing '
                        'all verified results, findings, and output files created under /mnt/user-data/outputs/.'
                    )
                    if history and history[-1].role == 'user':
                        history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{wrapup_note}')
                    else:
                        history.append(LlmMessage(role='user', content=wrapup_note))

                step_turn_res: Optional[dict] = None
                step_err: Optional[str] = None
                recovered_invalid_tc = False
                for _attempt in range(2):
                    est_before_call = estimate_history_tokens(history) + estimate_tool_schema_tokens(step_tools)
                    req = LlmCompletionRequest(
                        model=model,
                        messages=tuple(history),
                        max_tokens=max_tokens,
                        temperature=temperature,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        tools=step_tools,
                        reasoning_effort=reasoning_effort,
                        prompt_cache_key=sid[:128],
                    )
                    step_turn_res = None
                    step_err = None
                    recovered_invalid_tc = False
                    recovered_overflow = False
                    for tev in self.stream_turn(
                        caller_tenant_id=c_tenant,
                        caller_principal_id=c_principal,
                        grant_id=gid,
                        work_order_id=wid,
                        request=req,
                        output_window=resolve_model_context_window(model, context_window),
                        cancel_event=ev_cancel,
                        run_id=f'{eff_run_id}-s{step_idx}' + (f'-r{_attempt}' if _attempt > 0 else ''),
                        parent_run_id=eff_run_id,
                        _usage=usage,
                    ):
                        if tev.event_type == 'turn_start':
                            yield AgentEvent(event_type=tev.event_type, turn_id=tev.turn_id,
                                execution_id=tev.execution_id, seq=tev.seq, payload={
                                    **(tev.payload or {}), 'turn_usage': usage.snapshot(),
                                    'estimated_input': est_before_call,
                                    'context_budget': compute_context_budget(history, model=model,
                                        context_window=context_window, max_output_tokens=max_tokens,
                                        tools=step_tools, calibration_ratio=calibration_ratio,
                                        checkpoint_active=compaction_rev > 0, checkpoint_revision=compaction_rev,
                                        **trace.summary_budget(history)).to_dict(),
                                })
                        elif tev.event_type == 'turn_end':
                            step_turn_res = (tev.payload or {}).get('turn_result')
                            last_internal_reasoning = str((tev.payload or {}).get('internal_reasoning_content') or '')
                            last_internal_opaque = str((tev.payload or {}).get('internal_reasoning_opaque') or '')
                            last_internal_replay_mode = str(
                                (tev.payload or {}).get('internal_reasoning_replay_mode') or compat.reasoning_replay
                            )
                            last_internal_provider_id = str((tev.payload or {}).get('internal_reasoning_provider_id') or '')
                            last_internal_model_id = str((tev.payload or {}).get('internal_reasoning_model_id') or '')
                            ev_sm = (tev.payload or {}).get('stream_mode')
                            if ev_sm in ('incremental', 'buffered_fallback', 'unknown'):
                                last_observed_stream_mode = ev_sm
                            sanitized_payload = dict(tev.payload or {})
                            sanitized_payload.pop('internal_reasoning_content', None)
                            sanitized_payload.pop('internal_reasoning_opaque', None)
                            sanitized_payload.pop('internal_reasoning_replay_mode', None)
                            sanitized_payload.pop('internal_reasoning_provider_id', None)
                            sanitized_payload.pop('internal_reasoning_model_id', None)
                            if step_turn_res:
                                sanitized_payload['turn_result'] = _public_turn(step_turn_res)
                                sanitized_payload['turn_usage'] = usage.snapshot()
                            yield AgentEvent(
                                event_type=tev.event_type,
                                turn_id=tev.turn_id,
                                execution_id=tev.execution_id,
                                seq=tev.seq,
                                payload=sanitized_payload,
                            )
                        elif tev.event_type in ('error', 'cancelled'):
                            step_err = str((tev.payload or {}).get('error') or tev.event_type)
                            if (
                                tev.event_type == 'error'
                                and is_context_length_error(step_err)
                                and overflow_recoveries < 1
                            ):
                                overflow_recoveries += 1
                                cur_plan_em = active_plan_getter() if callable(active_plan_getter) else None
                                em_out = compact_history_tiered(
                                    history,
                                    model=model,
                                    context_window=context_window,
                                    max_output_tokens=max_tokens,
                                    tools=step_tools,
                                    calibration_ratio=calibration_ratio,
                                    active_plan=cur_plan_em,
                                    emergency=True,
                                    checkpoint_revision=compaction_rev + 1,
                                    summarizer_fn=None,
                                )
                                if em_out.compacted:
                                    step_insight = trace.record(history, em_out, 'overflow')
                                    history = em_out.history
                                    if em_out.compacted_messages > 0:
                                        compaction_rev += 1
                                        if em_out.summary_text:
                                            stream_auto_compaction.update({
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
                                    recovered_overflow = True
                                    em_payload = {
                                        'run_id': eff_run_id,
                                        'tier': 'L3_emergency',
                                        'mode': em_out.mode,
                                        'trigger': 'overflow_recovery',
                                        'insight': step_insight,
                                        'turn_usage': usage.snapshot(),
                                        'checkpoint_revision': compaction_rev,
                                        'pruned_tool_outputs': em_out.pruned_tool_outputs,
                                        'compacted_messages': em_out.compacted_messages,
                                        'tokens_before': em_out.tokens_before,
                                        'tokens_after': em_out.tokens_after,
                                        'retained_messages': len(history),
                                        'context_budget': em_out.budget_after.to_dict() if em_out.budget_after else None,
                                    }
                                    _emit_observer(event_observer, {
                                        'kind': 'context.compacted',
                                        'step': step_idx,
                                        **em_payload,
                                    })
                                    yield AgentEvent(
                                        event_type='context_compacted',
                                        seq=seq,
                                        payload=em_payload,
                                    )
                                    seq += 1
                                    break
                            is_tool_args_too_large = step_err.startswith('llm-provider-tool-args-too-large')
                            can_recover_tc = (
                                tev.event_type == 'error'
                                and (
                                    step_err.startswith('llm-provider-invalid-tool-calls')
                                    or is_tool_args_too_large
                                )
                                and bool(step_tools)
                                and step_idx < steps_limit
                                and invalid_tc_recoveries < 2
                            )
                            if can_recover_tc:
                                invalid_tc_recoveries += 1
                                recovered_invalid_tc = True
                                if is_tool_args_too_large:
                                    recovery_note = (
                                        f'[System] Your previous tool call arguments exceeded the {DEFAULT_TOOL_ARGS_MAX_BYTES // 1024} KiB per-tool-call '
                                        'argument limit. Keep each tool call compact: for large files such as '
                                        'single-file HTML apps or SVG reports, write a concise Python generator script '
                                        'via sandbox_python (or write in smaller chunks) instead of passing a huge '
                                        'inline string to sandbox_write_file, then continue.'
                                    )
                                else:
                                    recovery_note = (
                                        '[System] Your previous tool call arguments were truncated or invalid JSON '
                                        '(likely exceeded max_tokens). Keep each tool call compact: for large files '
                                        'such as HTML/SVG reports, write a concise Python generator script using '
                                        'sandbox_python rather than passing a huge inline file string, then continue.'
                                    )
                                if history and history[-1].role == 'user':
                                    history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{recovery_note}')
                                else:
                                    history.append(LlmMessage(role='user', content=recovery_note))
                                last_prompt_tokens = None
                                _rec_reason = (
                                    'tool_args_too_large'
                                    if is_tool_args_too_large
                                    else 'invalid_tool_calls'
                                )
                                _emit_observer(event_observer, {
                                    'kind': 'llm.tool_call_recovery',
                                    'step': step_idx,
                                    'recovery_attempt': invalid_tc_recoveries,
                                    'reason': _rec_reason,
                                })
                                yield AgentEvent(
                                    event_type='tool_call_recovered',
                                    turn_id=tev.turn_id,
                                    execution_id=tev.execution_id,
                                    seq=seq,
                                    payload={
                                        'run_id': eff_run_id,
                                        'step': step_idx,
                                        'recovery_attempt': invalid_tc_recoveries,
                                        'reason': (
                                            'tool-call-args-too-large'
                                            if is_tool_args_too_large
                                            else 'invalid-or-truncated-tool-call-json'
                                        ),
                                    },
                                )
                                seq += 1
                                break
                            yield replace(tev, payload={**(tev.payload or {}), 'turn_usage': usage.snapshot()})
                            aborted = True
                            return
                        elif tev.event_type == 'tool_call_delta':
                            # Session clients receive validated tool starts, never raw argument fragments.
                            continue
                        else:
                            yield tev
                    if recovered_overflow:
                        continue
                    if step_turn_res is not None:
                        s_usage = (step_turn_res.get('response') or {}).get('usage') or {}
                        pt = s_usage.get('prompt_tokens')
                        stream_prompt_tokens += int(pt or 0)
                        stream_cached_prompt_tokens += int(s_usage.get('cached_prompt_tokens') or 0)
                        stream_completion_tokens += int(s_usage.get('completion_tokens') or 0)
                        stream_total_tokens += int(s_usage.get('total_tokens') or 0)
                        if isinstance(pt, int) and pt > 0 and est_before_call > 0:
                            last_prompt_tokens = pt
                            raw_ratio = pt / float(est_before_call)
                            if 0.3 <= raw_ratio <= 3.5:
                                calibration_ratio = 0.5 * calibration_ratio + 0.5 * raw_ratio
                    break

                if recovered_invalid_tc:
                    continue

                if step_turn_res is None:
                    if step_err is None:
                        yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-stream-no-result'})
                    aborted = True
                    return
                final_turn_res = step_turn_res
                raw_tcs = step_turn_res['response'].get('tool_calls') or []
                step_finish_reason = str(step_turn_res['response'].get('finish_reason') or '')
                if (
                    step_finish_reason == 'length'
                    and not raw_tcs
                    and not str(step_turn_res['response'].get('content') or '').strip()
                    and bool(step_tools)
                    and ('sandbox_write_file' in declared_names or 'sandbox_exec' in declared_names)
                    and not guard.handoff_required
                    and step_idx < guard.step_limit(steps_limit)
                    and length_recoveries < 2
                ):
                    length_recoveries += 1
                    recovery_note = _build_length_recovery_note(force_delivery_phase=force_delivery_phase)
                    if history and history[-1].role == 'user':
                        history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{recovery_note}')
                    else:
                        history.append(LlmMessage(role='user', content=recovery_note))
                    last_prompt_tokens = None
                    _emit_observer(event_observer, {
                        'kind': 'llm.tool_call_recovery',
                        'step': step_idx,
                        'recovery_attempt': length_recoveries,
                        'reason': 'output_truncated_length',
                    })
                    yield AgentEvent(
                        event_type='tool_call_recovered',
                        turn_id=step_turn_res.get('turn_id', ''),
                        execution_id=step_turn_res.get('execution_id', ''),
                        seq=seq,
                        payload={
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'recovery_attempt': length_recoveries,
                            'reason': 'output-truncated-length',
                        },
                    )
                    seq += 1
                    continue
                waiting = _clarification(step_turn_res, raw_tcs, step_declared_names, cur_allowed_set)
                if waiting:
                    waiting_clarification = True
                    new_entries.extend(_waiting_entries(waiting, raw_tcs, model))
                    final_turn_res = step_turn_res = waiting
                    raw_tcs = []
                if not raw_tcs:
                    content_out = step_turn_res['response'].get('content', '')
                    if (
                        not waiting_clarification
                        and not asked_clarification
                        and has_tool_activity
                        and bool(step_tools)
                        and not guard.handoff_required
                        and not is_final_wrapup
                        and step_idx < cur_step_limit
                        and completion_gate_nudges < 1
                    ):
                        probe_entries = list(new_entries)
                        if content_out and content_out.strip():
                            probe_entries.append({
                                'role': 'assistant',
                                'content': content_out,
                                'tool_call_id': '',
                                'tool_calls': [],
                            })
                        pre_gate = evaluate_completion_gate(
                            probe_entries,
                            active_plan_getter() if callable(active_plan_getter) else None,
                            asked_clarification=asked_clarification,
                            waiting_clarification=waiting_clarification,
                            turn_status=str(step_turn_res.get('status') or 'completed'),
                            bound_skills=_read_bound_skills(tool_executor),
                        )
                        trigger_reasons = set(pre_gate['unmet_reasons']) & {
                            'unfinished_plan_steps',
                            'unrepaired_verification_defects',
                            'stale_verification_evidence',
                            'unverified_skill_deliverable',
                        }
                        if (
                            'unrepaired_artifact_rejection' in pre_gate['unmet_reasons']
                            and int((pre_gate.get('artifacts') or {}).get('accepted_count', 0)) == 0
                        ):
                            trigger_reasons.add('unrepaired_artifact_rejection')
                        if trigger_reasons:
                            completion_gate_nudges += 1
                            if content_out and content_out.strip():
                                history.append(LlmMessage(role='assistant', content=content_out.strip()))
                            history.append(LlmMessage(role='user', content=_build_completion_gate_nudge(pre_gate)))
                            last_prompt_tokens = None
                            _emit_observer(event_observer, {
                                'kind': 'completion.gate.nudge',
                                'run_id': eff_run_id,
                                'step': step_idx,
                                'unmet_reasons': pre_gate['unmet_reasons'],
                                'unfinished_steps': pre_gate['plan']['unfinished_titles'],
                            })
                            yield AgentEvent(
                                event_type='completion_gate',
                                turn_id=step_turn_res.get('turn_id', ''),
                                execution_id=step_turn_res.get('execution_id', ''),
                                seq=seq,
                                payload={
                                    'run_id': eff_run_id,
                                    'action': 'nudge',
                                    'passed': bool(pre_gate.get('passed')),
                                    'step': step_idx,
                                    'gate': pre_gate,
                                },
                            )
                            seq += 1
                            continue
                    if content_out and content_out.strip():
                        new_entries.append({
                            'role': 'assistant',
                            'content': content_out,
                            'tool_call_id': '',
                            'tool_calls': [],
                            'turn_id': step_turn_res['turn_id'],
                            'model': last_internal_model_id or model,
                            'reasoning_content': last_internal_reasoning,
                        })
                    elif has_tool_activity and not waiting_clarification:
                        if guard.handoff_required:
                            cap_stop_reason = cap_stop_reason or 'stagnation-handoff'
                        elif is_final_wrapup:
                            cap_stop_reason = cap_stop_reason or 'step-cap'
                    break

                if guard.handoff_required or step_idx >= guard.step_limit(steps_limit):
                    if has_tool_activity and steps_limit >= 4:
                        cap_stop_reason = 'stagnation-handoff' if guard.handoff_required else 'step-cap'
                        break
                    yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-tool-loop-max-steps-exceeded'})
                    aborted = True
                    return

                parsed_tcs = tuple(
                    LlmToolCall(call_id=tc['call_id'], name=tc['name'], arguments_json=tc['arguments_json'])
                    for tc in raw_tcs
                )
                cur_permitted_names = step_declared_names & cur_allowed_set
                seen_ids: set = set()
                validated: list = []
                undeclared_calls: set[str] = set()
                locked_delivery_calls: set[str] = set()
                for tc in parsed_tcs:
                    if tc.call_id in seen_ids:
                        raise ValueError(f'agent-tool-call-duplicate-id:{tc.call_id}')
                    seen_ids.add(tc.call_id)
                    is_locked_delivery_tool = (
                        force_delivery_phase
                        and tc.name in cur_declared_names
                        and tc.name in cur_allowed_set
                        and tc.name not in step_declared_names
                    )
                    if tc.name not in step_declared_names or tc.name not in cur_allowed_set:
                        can_recover_undeclared = (
                            (tc.name not in cur_declared_names or is_locked_delivery_tool)
                            and bool(cur_permitted_names)
                            and steps_limit >= 2
                            and undeclared_tool_recoveries < _MAX_UNDECLARED_TOOL_RECOVERIES_PER_TURN
                        )
                        if not can_recover_undeclared:
                            raise PermissionError(f'agent-tool-not-allowed:{tc.name}')
                        undeclared_tool_recoveries += 1
                        raw_arg_digest = 'sha256:' + hashlib.sha256(
                            tc.arguments_json.encode('utf-8', errors='replace')
                        ).hexdigest()
                        undeclared_calls.add(tc.call_id)
                        if is_locked_delivery_tool:
                            locked_delivery_calls.add(tc.call_id)
                        validated.append((tc, {'_requested_tool': tc.name[:128]}, raw_arg_digest))
                        continue
                    args_obj = strict_parse_json_object(tc.arguments_json)
                    validated.append((tc, args_obj, _canonical_digest(args_obj)))

                allow_stream_replay = last_internal_replay_mode in ('same_turn', 'required_for_tool_continuation')
                keep_reasoning = last_internal_reasoning if allow_stream_replay else ''
                keep_opaque = last_internal_opaque if allow_stream_replay else ''
                has_stream_replayed = bool(keep_reasoning or keep_opaque)
                last_prompt_tokens = None
                history.append(
                    LlmMessage(
                        role='assistant',
                        content=step_turn_res['response'].get('content', ''),
                        tool_calls=parsed_tcs,
                        reasoning_content=keep_reasoning,
                        reasoning_provider_id=last_internal_provider_id if has_stream_replayed else '',
                        reasoning_model_id=last_internal_model_id if has_stream_replayed else '',
                        reasoning_opaque=keep_opaque,
                    )
                )
                trace.pending(history, len(new_entries))
                new_entries.append({
                    'role': 'assistant',
                    'content': step_turn_res['response'].get('content', ''),
                    'tool_call_id': '',
                    'tool_calls': [tc.to_dict() for tc in parsed_tcs],
                    'turn_id': step_turn_res['turn_id'],
                    'model': last_internal_model_id or model,
                    'reasoning_content': last_internal_reasoning,
                })

                has_claim = isinstance(self._store, AgentToolCallClaimPort)
                turn_id_claims = step_turn_res['turn_id']
                exec_id_claims = step_turn_res.get('execution_id') or turn_id_claims
                step_guard_warnings: List[str] = []

                def _complete_stream_claim_safe(call_id_k: str, status_k: str, res_json_k: str = '', err_k: str = '') -> bool:
                    if not has_claim:
                        return True
                    for attempt in range(3):
                        try:
                            self._store.complete_tool_call_execution(
                                tenant_id=self._tenant_id,
                                turn_id=turn_id_claims,
                                tool_call_id=call_id_k,
                                execution_id=exec_id_claims,
                                status=status_k,
                                result_json=res_json_k,
                                error_code=err_k,
                            )
                            return True
                        except Exception:
                            if attempt < 2:
                                time.sleep(0.02 * (attempt + 1))
                    return False

                for call_batch in _partition_tool_call_batches(
                    validated,
                    is_readonly_fn=getattr(tool_executor, 'is_readonly_deferred_tool', None),
                    excluded_call_ids=undeclared_calls,
                ):
                    if guard.handoff_required:
                        for tc, _, _ in call_batch:
                            skipped = LlmMessage(role='tool', content='{"ok":false,"error":"skipped-for-verification"}',
                                                 tool_call_id=tc.call_id)
                            history.append(skipped)
                            trace.pending(history, len(new_entries))
                            new_entries.append({'role': 'tool', 'content': skipped.content, 'tool_call_id': tc.call_id,
                                                'tool_calls': [], 'turn_id': turn_id_claims})
                        continue
                    if len(call_batch) > 1:
                        if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                            yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                            aborted = True
                            return
                        cur_grant = self._store.get_grant(gid)
                        if cur_grant is None or cur_grant['state'] != 'active' or bool(cur_grant.get('budget_frozen', False)):
                            yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-grant-revoked'})
                            aborted = True
                            return
                        cur_sess = s_store.get_session(sid)
                        if cur_sess is None or cur_sess['state'] != 'active' or cur_sess.get('deletion_state', 'active') != 'active':
                            yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-deleted'})
                            aborted = True
                            return
                        if slot_acquired and not s_store.verify_session_turn_slot(
                            session_id=sid,
                            execution_id=session_exec_id,
                            expected_version=expected_version,
                        ):
                            yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-cas-conflict'})
                            aborted = True
                            return

                        unfinalized_stream_claims: Dict[str, Tuple[Optional[Dict[str, Any]], Optional[BaseException]]] = {}
                        observed_stream_calls: set[str] = set()
                        batch_abort_err = 'parallel-batch-aborted'
                        batch_exc_propagating = False
                        try:
                            for tc, args_obj, args_dig in call_batch:
                                pre_dec = guard.before_dispatch(tc.name, args_obj)
                                if pre_dec.action == 'blocked':
                                    batch_abort_err = 'parallel-preflight-blocked'
                                    _emit_observer(event_observer, {
                                        'kind': 'loop.blocked',
                                        'run_id': eff_run_id,
                                        'step': step_idx,
                                        'turn_id': turn_id_claims,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'reason': pre_dec.reason,
                                        'attempts': pre_dec.attempts,
                                        'guidance': pre_dec.guidance,
                                    })
                                    yield AgentEvent(
                                        event_type='loop_blocked',
                                        turn_id=turn_id_claims,
                                        execution_id=exec_id_claims,
                                        seq=seq,
                                        payload={
                                            'run_id': eff_run_id,
                                            'call_id': tc.call_id,
                                            'tool_name': tc.name,
                                            'reason': pre_dec.reason,
                                            'attempts': pre_dec.attempts,
                                            'guidance': pre_dec.guidance,
                                        },
                                    )
                                    seq += 1
                                    yield AgentEvent(
                                        event_type='error',
                                        turn_id=turn_id_claims,
                                        execution_id=exec_id_claims,
                                        seq=seq,
                                        payload={
                                            'run_id': eff_run_id,
                                            'error': f'agent-tool-loop-blocked:{pre_dec.reason}',
                                            'guidance': pre_dec.guidance,
                                        },
                                    )
                                    aborted = True
                                    return
                                if has_claim:
                                    claim = self._store.claim_tool_call_execution(
                                        tenant_id=self._tenant_id,
                                        turn_id=turn_id_claims,
                                        tool_call_id=tc.call_id,
                                        tool_name=tc.name,
                                        args_digest=args_dig,
                                        execution_id=exec_id_claims,
                                        session_id=sid,
                                    )
                                    if not claim['claimed']:
                                        batch_abort_err = 'parallel-preflight-aborted'
                                        raise RuntimeError(f"agent-tool-call-already-claimed:{claim['status']}")
                                    unfinalized_stream_claims[tc.call_id] = (None, None)

                            for tc, args_obj, _ in call_batch:
                                safe_args_obj = _sanitize_tool_args_for_telemetry(tc.name, args_obj)
                                _emit_observer(event_observer, {
                                    'kind': 'tool.started',
                                    'run_id': eff_run_id,
                                    'step': step_idx,
                                    'turn_id': turn_id_claims,
                                    'call_id': tc.call_id,
                                    'tool_name': tc.name,
                                    'args': safe_args_obj,
                                    'parallel_batch_size': len(call_batch),
                                })
                                yield AgentEvent(
                                    event_type='tool_call_start',
                                    turn_id=turn_id_claims,
                                    execution_id=exec_id_claims,
                                    seq=seq,
                                    payload={
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'args_preview': _summarize_tool_call_args(tc.name, safe_args_obj),
                                        'display_meta': _extract_safe_display_meta(tc.name, safe_args_obj),
                                        'step': step_idx,
                                    },
                                )
                                seq += 1

                            # R2-H2: Re-verify cancel, grant, session & CAS AFTER yielding tool_call_start
                            # and BEFORE dispatching any worker thread.
                            if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                                batch_abort_err = 'agent-turn-cancelled'
                                yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                                aborted = True
                                return
                            cur_grant_post = self._store.get_grant(gid)
                            if cur_grant_post is None or cur_grant_post['state'] != 'active' or bool(cur_grant_post.get('budget_frozen', False)):
                                batch_abort_err = 'agent-grant-revoked'
                                yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-grant-revoked'})
                                aborted = True
                                return
                            cur_sess_post = s_store.get_session(sid)
                            if cur_sess_post is None or cur_sess_post['state'] != 'active' or cur_sess_post.get('deletion_state', 'active') != 'active':
                                batch_abort_err = 'agent-session-deleted'
                                yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-deleted'})
                                aborted = True
                                return
                            if slot_acquired and not s_store.verify_session_turn_slot(
                                session_id=sid, execution_id=session_exec_id, expected_version=expected_version
                            ):
                                batch_abort_err = 'agent-session-cas-conflict'
                                yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-cas-conflict'})
                                aborted = True
                                return

                            stream_outcomes: List[Tuple[Optional[Dict[str, Any]], Optional[BaseException]]] = [(None, None)] * len(call_batch)
                            stream_task_gates: List[Tuple[threading.Event, List[bool]]] = [
                                (threading.Event(), [False]) for _ in call_batch
                            ]

                            def _run_stream_ro(idx_k: int, tc_k: LlmToolCall, args_k: Dict[str, Any]) -> Tuple[int, Optional[Dict[str, Any]], Optional[BaseException]]:
                                gate_ev, gate_allowed = stream_task_gates[idx_k]
                                gate_ev.wait()
                                if not gate_allowed[0]:
                                    return idx_k, None, None
                                exec_entered = False
                                try:
                                    # Worker-entry re-check before AND after grant/CAS checks
                                    if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                                        raise PermissionError('agent-turn-cancelled')
                                    w_grant = self._store.get_grant(gid)
                                    if w_grant is None or w_grant['state'] != 'active' or bool(w_grant.get('budget_frozen', False)):
                                        raise PermissionError('agent-grant-revoked')
                                    if slot_acquired and not s_store.verify_session_turn_slot(
                                        session_id=sid, execution_id=session_exec_id, expected_version=expected_version
                                    ):
                                        raise ValueError('agent-session-cas-conflict')
                                    if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                                        raise PermissionError('agent-turn-cancelled')
                                    exec_entered = True
                                    res_k = measured(
                                        usage, _execute_tool, tool_executor, tc_k, args_k, turn_id_claims, exec_id_claims,
                                        parent_run=eff_run_id, cancel=ev_cancel,
                                        verify=lambda: slot_acquired and s_store.verify_session_turn_slot(
                                            session_id=sid, execution_id=session_exec_id, expected_version=expected_version
                                        ),
                                        parallel_batch_size=len(call_batch),
                                    )
                                    if not isinstance(res_k, dict):
                                        raise ValueError(f'agent-tool-invalid-result:{tc_k.name}')
                                    return idx_k, res_k, None
                                except BaseException as exc_k:
                                    if not exec_entered:
                                        _record_tool_pre_exec_failure_telemetry(
                                            tc_k.name,
                                            exc_k,
                                            parallel_batch_size=len(call_batch),
                                            executor=tool_executor,
                                        )
                                    return idx_k, None, exc_k

                            # Track submitted futures with per-task permit gates so a partially failed
                            # submit() cannot execute an enqueued task whose future was never registered.
                            submit_exc: Optional[BaseException] = None
                            submitted_indices: set[int] = set()
                            submitted_futs: List[Tuple[int, concurrent.futures.Future]] = []
                            with concurrent.futures.ThreadPoolExecutor(max_workers=len(call_batch)) as pool:
                                try:
                                    for idx_k, (tc_k, args_k, _) in enumerate(call_batch):
                                        gate_ev, gate_allowed = stream_task_gates[idx_k]
                                        fut = pool.submit(contextvars.copy_context().run, _run_stream_ro, idx_k, tc_k, args_k)
                                        submitted_futs.append((idx_k, fut))
                                        submitted_indices.add(idx_k)
                                        gate_allowed[0] = True
                                        gate_ev.set()
                                except BaseException as s_exc:
                                    submit_exc = s_exc
                                    batch_abort_err = 'parallel-submit-aborted'
                                finally:
                                    for idx_g, (gate_ev, gate_allowed) in enumerate(stream_task_gates):
                                        if not gate_ev.is_set():
                                            gate_allowed[0] = (idx_g in submitted_indices)
                                            gate_ev.set()
                                    if submitted_futs:
                                        concurrent.futures.wait([f for _, f in submitted_futs])
                                        for idx_k, fut in submitted_futs:
                                            try:
                                                r_idx, res_k, exc_k = fut.result()
                                            except BaseException as fut_exc:
                                                r_idx, res_k, exc_k = idx_k, None, fut_exc
                                            stream_outcomes[r_idx] = (res_k, exc_k)
                                            tc_done = call_batch[r_idx][0]
                                            if tc_done.call_id in unfinalized_stream_claims:
                                                unfinalized_stream_claims[tc_done.call_id] = (res_k, exc_k)

                            # Strict JSON serializability (allow_nan=False) BEFORE finalizing claims!
                            serialized_stream_batch: List[Tuple[Optional[str], Optional[str]]] = [(None, None)] * len(call_batch)
                            for idx_k, ((tc, _, _), (res_k, exc_k)) in enumerate(zip(call_batch, stream_outcomes, strict=True)):
                                if exc_k is None and res_k is not None:
                                    try:
                                        r_json, r_dig = _serialize_tool_result_strict(res_k)
                                        serialized_stream_batch[idx_k] = (r_json, r_dig)
                                    except (TypeError, ValueError) as ser_err:
                                        _record_tool_serialization_failure_telemetry(tc.name, res_k)
                                        stream_outcomes[idx_k] = (None, ser_err)
                                        if tc.call_id in unfinalized_stream_claims:
                                            unfinalized_stream_claims[tc.call_id] = (None, ser_err)

                            # Emit idempotent observer receipts AND finalize ALL executed claims
                            # BEFORE raising submit_exc / first_s_exc, checking CAS, or yielding tool_result events!
                            first_s_exc: Optional[BaseException] = None
                            for idx_k, ((tc, args_obj, _), (res_k, exc_k)) in enumerate(zip(call_batch, stream_outcomes, strict=True)):
                                if idx_k not in submitted_indices:
                                    if tc.call_id in unfinalized_stream_claims:
                                        if _complete_stream_claim_safe(tc.call_id, 'cancelled', err_k='parallel-submit-aborted'):
                                            unfinalized_stream_claims.pop(tc.call_id, None)
                                    continue
                                if exc_k is not None:
                                    err_code_k = classify_run_error_code(exc_k)
                                    if tc.call_id not in observed_stream_calls:
                                        observed_stream_calls.add(tc.call_id)
                                        _emit_observer(event_observer, {
                                            'kind': 'tool.failed',
                                            'run_id': eff_run_id,
                                            'step': step_idx,
                                            'turn_id': turn_id_claims,
                                            'call_id': tc.call_id,
                                            'tool_name': tc.name,
                                            'error': err_code_k,
                                        })
                                    if tc.call_id in unfinalized_stream_claims:
                                        if _complete_stream_claim_safe(tc.call_id, 'failed', err_k=err_code_k):
                                            unfinalized_stream_claims.pop(tc.call_id, None)
                                    if first_s_exc is None:
                                        first_s_exc = exc_k
                                elif res_k is not None:
                                    res_json_ok, res_dig_ok = serialized_stream_batch[idx_k]
                                    assert res_json_ok is not None and res_dig_ok is not None
                                    if tc.call_id in unfinalized_stream_claims:
                                        if _complete_stream_claim_safe(tc.call_id, 'completed', res_json_k=res_json_ok):
                                            unfinalized_stream_claims.pop(tc.call_id, None)
                                    if tc.call_id not in observed_stream_calls:
                                        observed_stream_calls.add(tc.call_id)
                                        _emit_observer(event_observer, {
                                            'kind': 'tool.completed',
                                            'run_id': eff_run_id,
                                            'step': step_idx,
                                            'turn_id': turn_id_claims,
                                            'call_id': tc.call_id,
                                            'tool_name': tc.name,
                                            'args': _sanitize_tool_args_for_telemetry(tc.name, args_obj),
                                            'output': _bound_tool_result_preview(res_k),
                                            'result_digest': res_dig_ok,
                                        })

                            if submit_exc is not None:
                                raise submit_exc
                            if first_s_exc is not None:
                                raise first_s_exc

                            if slot_acquired and not s_store.verify_session_turn_slot(
                                session_id=sid, execution_id=session_exec_id, expected_version=expected_version
                            ):
                                yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-cas-conflict'})
                                aborted = True
                                return

                            for (tc, args_obj, _), (tool_res, _), (res_json, res_digest) in zip(
                                call_batch, stream_outcomes, serialized_stream_batch, strict=True
                            ):
                                assert tool_res is not None and res_json is not None and res_digest is not None
                                bounded_preview = _bound_tool_result_preview(tool_res)
                                yield AgentEvent(
                                    event_type='tool_result',
                                    turn_id=turn_id_claims,
                                    execution_id=exec_id_claims,
                                    seq=seq,
                                    payload={
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'result_digest': res_digest,
                                        'output': bounded_preview,
                                        'turn_usage': usage.snapshot(),
                                        'ok': bool(tool_res.get('ok', True)),
                                        'step': step_idx,
                                    },
                                )
                                seq += 1
                                has_tool_activity = True
                                last_step_turn_id = turn_id_claims or last_step_turn_id
                                last_step_exec_id = exec_id_claims or last_step_exec_id
                                model_res_json = _model_tool_output(tc.name, res_json)
                                history.append(LlmMessage(role='tool', content=model_res_json, tool_call_id=tc.call_id))
                                trace.pending(history, len(new_entries))
                                new_entries.append({
                                    'role': 'tool',
                                    'content': model_res_json,
                                    'tool_call_id': tc.call_id,
                                    'tool_calls': [],
                                    'turn_id': turn_id_claims,
                                })
                                post_dec = guard.after_result(tc.name, args_obj, tool_res)
                                if post_dec.action == 'warning':
                                    step_guard_warnings.append(post_dec.guidance)
                                    _emit_observer(event_observer, {
                                        'kind': 'loop.warning',
                                        'run_id': eff_run_id,
                                        'step': step_idx,
                                        'turn_id': turn_id_claims,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'reason': post_dec.reason,
                                        'attempts': post_dec.attempts,
                                        'guidance': post_dec.guidance,
                                    })
                                elif post_dec.action == 'blocked':
                                    if post_dec.reason == 'no-effective-progress' and not guard.handoff_required:
                                        if guard.has_progress and step_idx < guard.step_limit(max_steps):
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
                                                'run_id': eff_run_id,
                                                'step': step_idx,
                                                'turn_id': turn_id_claims,
                                                'call_id': tc.call_id,
                                                'tool_name': tc.name,
                                                'reason': post_dec.reason,
                                                'attempts': post_dec.attempts,
                                                'guidance': wrapup_guidance,
                                            })
                                            continue
                                        if has_tool_activity and max_steps >= 4:
                                            guard.handoff_required = True
                                            cap_stop_reason = 'no-effective-progress'
                                            _emit_observer(event_observer, {
                                                'kind': 'loop.warning',
                                                'run_id': eff_run_id,
                                                'step': step_idx,
                                                'turn_id': turn_id_claims,
                                                'call_id': tc.call_id,
                                                'tool_name': tc.name,
                                                'reason': post_dec.reason,
                                                'attempts': post_dec.attempts,
                                                'guidance': post_dec.guidance,
                                            })
                                            continue
                                    _emit_observer(event_observer, {
                                        'kind': 'loop.blocked',
                                        'run_id': eff_run_id,
                                        'step': step_idx,
                                        'turn_id': turn_id_claims,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'reason': post_dec.reason,
                                        'attempts': post_dec.attempts,
                                        'guidance': post_dec.guidance,
                                    })
                                    yield AgentEvent(
                                        event_type='loop_blocked',
                                        turn_id=turn_id_claims,
                                        execution_id=exec_id_claims,
                                        seq=seq,
                                        payload={
                                            'run_id': eff_run_id,
                                            'call_id': tc.call_id,
                                            'tool_name': tc.name,
                                            'reason': post_dec.reason,
                                            'attempts': post_dec.attempts,
                                            'guidance': post_dec.guidance,
                                        },
                                    )
                                    seq += 1
                                    yield AgentEvent(
                                        event_type='error',
                                        turn_id=turn_id_claims,
                                        execution_id=exec_id_claims,
                                        seq=seq,
                                        payload={
                                            'run_id': eff_run_id,
                                            'error': f'agent-tool-loop-blocked:{post_dec.reason}',
                                            'guidance': post_dec.guidance,
                                        },
                                    )
                                    aborted = True
                                    return
                        except BaseException as batch_exc:
                            batch_exc_propagating = True
                            if isinstance(batch_exc, GeneratorExit):
                                batch_abort_err = 'agent-stream-client-disconnected'
                            elif batch_abort_err == 'parallel-batch-aborted':
                                batch_abort_err = classify_run_error_code(batch_exc)
                            raise
                        finally:
                            for cid_rem, (rem_res, rem_exc) in list(unfinalized_stream_claims.items()):
                                cleaned = False
                                if rem_exc is not None:
                                    rem_err_code = (
                                        'agent-stream-client-disconnected'
                                        if isinstance(rem_exc, GeneratorExit)
                                        else classify_run_error_code(rem_exc)
                                    )
                                    cleaned = _complete_stream_claim_safe(cid_rem, 'failed', err_k=rem_err_code)
                                elif rem_res is not None:
                                    try:
                                        rem_json, _ = _serialize_tool_result_strict(rem_res)
                                    except (TypeError, ValueError) as ser_exc:
                                        cleaned = _complete_stream_claim_safe(
                                            cid_rem, 'failed', err_k=classify_run_error_code(ser_exc)
                                        )
                                    else:
                                        cleaned = _complete_stream_claim_safe(cid_rem, 'completed', res_json_k=rem_json)
                                else:
                                    cleaned = _complete_stream_claim_safe(cid_rem, 'cancelled', err_k=batch_abort_err)
                                if cleaned:
                                    unfinalized_stream_claims.pop(cid_rem, None)
                            if unfinalized_stream_claims:
                                orphan_ids = sorted(unfinalized_stream_claims.keys())
                                _emit_observer(event_observer, {
                                    'kind': 'tool.claim_reconciliation_required',
                                    'run_id': eff_run_id,
                                    'step': step_idx,
                                    'turn_id': turn_id_claims,
                                    'call_id': orphan_ids[0],
                                    'reason': 'claim-cleanup-failed',
                                    'orphan_call_ids': orphan_ids,
                                })
                                if not batch_exc_propagating:
                                    raise RuntimeError(f"agent-tool-claim-cleanup-failed:{','.join(orphan_ids)}")
                        continue

                    tc, args_obj, args_dig = call_batch[0]
                    if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                        yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                        aborted = True
                        return
                    cur_grant = self._store.get_grant(gid)
                    if cur_grant is None or cur_grant['state'] != 'active' or bool(cur_grant.get('budget_frozen', False)):
                        yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-grant-revoked'})
                        aborted = True
                        return
                    cur_sess = s_store.get_session(sid)
                    if cur_sess is None or cur_sess['state'] != 'active' or cur_sess.get('deletion_state', 'active') != 'active':
                        yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-deleted'})
                        aborted = True
                        return
                    if slot_acquired and not s_store.verify_session_turn_slot(
                        session_id=sid,
                        execution_id=session_exec_id,
                        expected_version=expected_version,
                    ):
                        yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-session-cas-conflict'})
                        aborted = True
                        return
                    if guard.handoff_required:
                        # Preserve one tool reply per call without dispatching queued actions after a gate.
                        skipped = LlmMessage(role='tool', content='{"ok":false,"error":"skipped-for-verification"}',
                                             tool_call_id=tc.call_id)
                        history.append(skipped)
                        trace.pending(history, len(new_entries))
                        new_entries.append({'role': 'tool', 'content': skipped.content, 'tool_call_id': tc.call_id,
                                            'tool_calls': [], 'turn_id': turn_id_claims})
                        continue
                    pre_dec = guard.before_dispatch(tc.name, args_obj)
                    if pre_dec.action == 'blocked':
                        _emit_observer(event_observer, {
                            'kind': 'loop.blocked',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'reason': pre_dec.reason,
                            'attempts': pre_dec.attempts,
                            'guidance': pre_dec.guidance,
                        })
                        yield AgentEvent(
                            event_type='loop_blocked',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload={
                                'run_id': eff_run_id,
                                'call_id': tc.call_id,
                                'tool_name': tc.name,
                                'reason': pre_dec.reason,
                                'attempts': pre_dec.attempts,
                                'guidance': pre_dec.guidance,
                            },
                        )
                        seq += 1
                        yield AgentEvent(
                            event_type='error',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload={
                                'run_id': eff_run_id,
                                'error': f'agent-tool-loop-blocked:{pre_dec.reason}',
                                'guidance': pre_dec.guidance,
                            },
                        )
                        aborted = True
                        return
                    if has_claim:
                        claim = self._store.claim_tool_call_execution(
                            tenant_id=self._tenant_id,
                            turn_id=turn_id_claims,
                            tool_call_id=tc.call_id,
                            tool_name=tc.name,
                            args_digest=args_dig,
                            execution_id=exec_id_claims,
                            session_id=sid,
                        )
                        if not claim['claimed']:
                            raise RuntimeError(f"agent-tool-call-already-claimed:{claim['status']}")
                    try:
                        safe_args_obj = _sanitize_tool_args_for_telemetry(tc.name, args_obj)
                        _emit_observer(event_observer, {
                            'kind': 'tool.started',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'args': safe_args_obj,
                        })
                        yield AgentEvent(
                            event_type='tool_call_start',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload={
                                'call_id': tc.call_id,
                                'tool_name': tc.name,
                                'args_preview': _summarize_tool_call_args(tc.name, safe_args_obj),
                                'display_meta': _extract_safe_display_meta(tc.name, safe_args_obj),
                                'step': step_idx,
                            },
                        )
                        seq += 1

                        pre_exec_err: Optional[str] = None
                        if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                            pre_exec_err = 'agent-turn-cancelled'
                        else:
                            cur_grant2 = self._store.get_grant(gid)
                            if cur_grant2 is None or cur_grant2['state'] != 'active' or bool(cur_grant2.get('budget_frozen', False)):
                                pre_exec_err = 'agent-grant-revoked'
                            else:
                                cur_sess2 = s_store.get_session(sid)
                                if cur_sess2 is None or cur_sess2['state'] != 'active' or cur_sess2.get('deletion_state', 'active') != 'active':
                                    pre_exec_err = 'agent-session-deleted'
                                elif slot_acquired and not s_store.verify_session_turn_slot(
                                    session_id=sid,
                                    execution_id=session_exec_id,
                                    expected_version=expected_version,
                                ):
                                    pre_exec_err = 'agent-session-cas-conflict'
                                elif ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                                    pre_exec_err = 'agent-turn-cancelled'
                        if pre_exec_err is not None:
                            _record_tool_pre_exec_failure_telemetry(tc.name, pre_exec_err, executor=tool_executor)
                            if has_claim:
                                try:
                                    self._store.complete_tool_call_execution(
                                        tenant_id=self._tenant_id,
                                        turn_id=turn_id_claims,
                                        tool_call_id=tc.call_id,
                                        execution_id=exec_id_claims,
                                        status='cancelled',
                                        result_json='',
                                        error_code=pre_exec_err,
                                    )
                                except Exception:
                                    pass
                            yield AgentEvent(
                                event_type='cancelled' if pre_exec_err == 'agent-turn-cancelled' else 'error',
                                turn_id=turn_id_claims,
                                execution_id=exec_id_claims,
                                seq=seq,
                                payload={'run_id': eff_run_id, 'error': pre_exec_err},
                            )
                            aborted = True
                            return
                        if tc.call_id in undeclared_calls:
                            # Fail-closed non-dispatch recovery: tool_executor is NEVER called for undeclared or delivery-locked tools.
                            _record_undeclared_tool_guard_telemetry(tc.name)
                            tool_res = _build_undeclared_tool_error_result(
                                tc.name,
                                cur_permitted_names,
                                locked_delivery=(tc.call_id in locked_delivery_calls),
                            )
                            plan_update_doc = None
                        else:
                            tool_res = measured(usage, _execute_tool, tool_executor, tc, args_obj, turn_id_claims, exec_id_claims,
                                parent_run=eff_run_id, cancel=ev_cancel, verify=lambda: slot_acquired and
                                s_store.verify_session_turn_slot(session_id=sid, execution_id=session_exec_id,
                                                                 expected_version=expected_version))
                            if not isinstance(tool_res, dict):
                                raise ValueError(f'agent-tool-invalid-result:{tc.name}')
                            plan_update_doc = (
                                tool_res.pop('_veronica_plan', None)
                                if tc.name == 'update_plan' and isinstance(tool_res.get('_veronica_plan'), dict)
                                else None
                            )
                        try:
                            res_json, res_digest = _serialize_tool_result_strict(tool_res)
                        except (TypeError, ValueError):
                            if tc.call_id not in undeclared_calls:
                                _record_tool_serialization_failure_telemetry(tc.name, tool_res)
                            raise
                    except BaseException as exc:
                        is_gen_exit = isinstance(exc, GeneratorExit)
                        err_code = 'agent-stream-client-disconnected' if is_gen_exit else classify_run_error_code(exc)
                        _emit_observer(event_observer, {
                            'kind': 'tool.failed',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'error': err_code,
                        })
                        if has_claim:
                            try:
                                self._store.complete_tool_call_execution(
                                    tenant_id=self._tenant_id,
                                    turn_id=turn_id_claims,
                                    tool_call_id=tc.call_id,
                                    execution_id=exec_id_claims,
                                    status='cancelled' if is_gen_exit else 'failed',
                                    result_json='',
                                    error_code=err_code,
                                )
                            except Exception:
                                pass
                        raise
                    is_undeclared_call = tc.call_id in undeclared_calls
                    if has_claim:
                        self._store.complete_tool_call_execution(
                            tenant_id=self._tenant_id,
                            turn_id=turn_id_claims,
                            tool_call_id=tc.call_id,
                            execution_id=exec_id_claims,
                            status='failed' if is_undeclared_call else 'completed',
                            result_json=res_json,
                            error_code='agent-tool-not-declared' if is_undeclared_call else '',
                        )
                    bounded_preview = _bound_tool_result_preview(tool_res)
                    _emit_observer(event_observer, {
                        'kind': 'tool.completed',
                        'run_id': eff_run_id,
                        'step': step_idx,
                        'turn_id': turn_id_claims,
                        'call_id': tc.call_id,
                        'tool_name': tc.name,
                        'args': _sanitize_tool_args_for_telemetry(tc.name, args_obj),
                        'output': bounded_preview,
                        'result_digest': res_digest,
                        **({'rejected_undeclared': True} if is_undeclared_call else {}),
                    })
                    yield AgentEvent(
                        event_type='tool_result',
                        turn_id=turn_id_claims,
                        execution_id=exec_id_claims,
                        seq=seq,
                        payload={
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'result_digest': res_digest,
                            'output': bounded_preview,
                            'turn_usage': usage.snapshot(),
                            'ok': bool(tool_res.get('ok', True)),
                            'step': step_idx,
                        },
                    )
                    seq += 1
                    has_tool_activity = True
                    last_step_turn_id = turn_id_claims or last_step_turn_id
                    last_step_exec_id = exec_id_claims or last_step_exec_id
                    if not is_undeclared_call and tc.name in _SANDBOX_MUTATING_TOOL_NAMES:
                        ran_sandbox_mutation = True
                    if not is_undeclared_call and tc.name == 'ask_clarification':
                        asked_clarification = True
                    if not is_undeclared_call and tc.name == 'present_files':
                        for item in tool_res.get('files', []):
                            if item.get('delivery_id'):
                                yield AgentEvent(event_type='artifact_published', turn_id=turn_id_claims,
                                    execution_id=exec_id_claims, seq=seq,
                                    payload=dict(item, pending_association=True))
                                seq += 1
                    if not is_undeclared_call and plan_update_doc is not None:
                        _emit_observer(event_observer, {
                            'kind': 'plan.updated',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'plan': plan_update_doc,
                        })
                        yield AgentEvent(
                            event_type='plan_update',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload=plan_update_doc,
                        )
                        seq += 1
                    model_res_json = _model_tool_output(tc.name, res_json)
                    history.append(LlmMessage(role='tool', content=model_res_json, tool_call_id=tc.call_id))
                    trace.pending(history, len(new_entries))
                    new_entries.append({
                        'role': 'tool',
                        'content': (
                            _persist_skill_activation_summary(tool_res, args_obj)
                            if (not is_undeclared_call and tc.name == 'activate_skill') else model_res_json
                        ),
                        'tool_call_id': tc.call_id,
                        'tool_calls': [],
                        'turn_id': turn_id_claims,
                    })
                    post_dec = guard.after_result(tc.name, args_obj, tool_res)
                    if post_dec.action == 'warning':
                        step_guard_warnings.append(post_dec.guidance)
                        _emit_observer(event_observer, {
                            'kind': 'loop.warning',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'reason': post_dec.reason,
                            'attempts': post_dec.attempts,
                            'guidance': post_dec.guidance,
                        })
                        yield AgentEvent(
                            event_type='loop_warning',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload={
                                'run_id': eff_run_id,
                                'call_id': tc.call_id,
                                'tool_name': tc.name,
                                'reason': post_dec.reason,
                                'attempts': post_dec.attempts,
                                'guidance': post_dec.guidance,
                            },
                        )
                        seq += 1
                    elif post_dec.action == 'blocked':
                        if post_dec.reason == 'no-effective-progress' and not guard.handoff_required:
                            if guard.has_progress and step_idx < guard.step_limit(steps_limit):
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
                                    'run_id': eff_run_id,
                                    'step': step_idx,
                                    'turn_id': turn_id_claims,
                                    'call_id': tc.call_id,
                                    'tool_name': tc.name,
                                    'reason': post_dec.reason,
                                    'attempts': post_dec.attempts,
                                    'guidance': wrapup_guidance,
                                })
                                yield AgentEvent(
                                    event_type='loop_warning',
                                    turn_id=turn_id_claims,
                                    execution_id=exec_id_claims,
                                    seq=seq,
                                    payload={
                                        'run_id': eff_run_id,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'reason': post_dec.reason,
                                        'attempts': post_dec.attempts,
                                        'guidance': wrapup_guidance,
                                    },
                                )
                                seq += 1
                                continue
                            if has_tool_activity and steps_limit >= 4:
                                guard.handoff_required = True
                                cap_stop_reason = 'no-effective-progress'
                                _emit_observer(event_observer, {
                                    'kind': 'loop.warning',
                                    'run_id': eff_run_id,
                                    'step': step_idx,
                                    'turn_id': turn_id_claims,
                                    'call_id': tc.call_id,
                                    'tool_name': tc.name,
                                    'reason': post_dec.reason,
                                    'attempts': post_dec.attempts,
                                    'guidance': post_dec.guidance,
                                })
                                yield AgentEvent(
                                    event_type='loop_warning',
                                    turn_id=turn_id_claims,
                                    execution_id=exec_id_claims,
                                    seq=seq,
                                    payload={
                                        'run_id': eff_run_id,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'reason': post_dec.reason,
                                        'attempts': post_dec.attempts,
                                        'guidance': post_dec.guidance,
                                    },
                                )
                                seq += 1
                                continue
                        _emit_observer(event_observer, {
                            'kind': 'loop.blocked',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'reason': post_dec.reason,
                            'attempts': post_dec.attempts,
                            'guidance': post_dec.guidance,
                        })
                        yield AgentEvent(
                            event_type='loop_blocked',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload={
                                'run_id': eff_run_id,
                                'call_id': tc.call_id,
                                'tool_name': tc.name,
                                'reason': post_dec.reason,
                                'attempts': post_dec.attempts,
                                'guidance': post_dec.guidance,
                            },
                        )
                        seq += 1
                        yield AgentEvent(
                            event_type='error',
                            turn_id=turn_id_claims,
                            execution_id=exec_id_claims,
                            seq=seq,
                            payload={
                                'run_id': eff_run_id,
                                'error': f'agent-tool-loop-blocked:{post_dec.reason}',
                                'guidance': post_dec.guidance,
                            },
                        )
                        aborted = True
                        return
                if cap_stop_reason:
                    break
                if step_guard_warnings:
                    history.append(LlmMessage(role='user', content='\n'.join(step_guard_warnings)))

            if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                aborted = True
                return

            if not aborted:
                final_tid = str((final_turn_res or {}).get('turn_id') or last_step_turn_id or '')
                final_eid = str((final_turn_res or {}).get('execution_id') or last_step_exec_id or '')
                harvested_items = _try_auto_harvest_outputs(
                    new_entries,
                    tool_executor=tool_executor,
                    model=model,
                    turn_id=final_tid,
                    execution_id=final_eid,
                    ran_sandbox_mutation=ran_sandbox_mutation,
                    waiting_clarification=waiting_clarification,
                    already_presented_paths=_collect_presented_signatures(new_entries),
                )
                for h_item in harvested_items:
                    yield AgentEvent(
                        event_type='artifact_published',
                        turn_id=final_tid,
                        execution_id=final_eid,
                        seq=seq,
                        payload=dict(h_item, pending_association=True),
                    )
                    seq += 1

                has_final_assistant_prose = bool(
                    new_entries
                    and new_entries[-1].get('role') == 'assistant'
                    and not new_entries[-1].get('tool_calls')
                    and str(new_entries[-1].get('content') or '').strip()
                )
                if (
                    has_tool_activity
                    and not asked_clarification
                    and not waiting_clarification
                    and not has_final_assistant_prose
                ):
                    inventory = _collect_sandbox_file_inventory(
                        new_entries,
                        tool_executor=tool_executor,
                        harvested_items=harvested_items,
                    )
                    synth_note = _build_final_synthesis_prompt(inventory, stop_reason=cap_stop_reason)
                    if history and history[-1].role == 'user':
                        history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{synth_note}')
                    else:
                        history.append(LlmMessage(role='user', content=synth_note))
                    synth_max_tokens = min(max_tokens, 1024)
                    cur_plan_synth = active_plan_getter() if callable(active_plan_getter) else None
                    synth_c_out = compact_history_tiered(
                        history,
                        model=model,
                        context_window=context_window,
                        max_output_tokens=synth_max_tokens,
                        tools=(),
                        calibration_ratio=calibration_ratio,
                        active_plan=cur_plan_synth,
                        checkpoint_revision=compaction_rev + 1,
                        summarizer_fn=None,
                    )
                    if synth_c_out.compacted:
                        trace.record(history, synth_c_out, 'automatic')
                        history = synth_c_out.history
                        if synth_c_out.compacted_messages > 0:
                            compaction_rev += 1
                        last_prompt_tokens = None
                    if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                        ev_cancel.set()
                        yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                        aborted = True
                        return
                    synth_turn_res: Optional[dict] = None
                    synth_reasoning = ''
                    synth_streamed_text = ''
                    synth_req = LlmCompletionRequest(
                        model=model,
                        messages=tuple(history),
                        max_tokens=synth_max_tokens,
                        temperature=temperature,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        tools=(),
                    )
                    try:
                        est_synth_input = estimate_history_tokens(history)
                        for tev in self.stream_turn(
                            caller_tenant_id=c_tenant,
                            caller_principal_id=c_principal,
                            grant_id=gid,
                            work_order_id=wid,
                            request=synth_req,
                            output_window=resolve_model_context_window(model, context_window),
                            cancel_event=ev_cancel,
                            run_id=f'{eff_run_id}-final-synth',
                            parent_run_id=eff_run_id,
                            _usage=usage,
                        ):
                            if tev.event_type == 'cancelled':
                                yield replace(tev, payload={**(tev.payload or {}), 'turn_usage': usage.snapshot()})
                                aborted = True
                                return
                            if tev.event_type == 'error':
                                break
                            if tev.event_type == 'tool_call_delta':
                                continue
                            if tev.event_type == 'turn_start':
                                yield AgentEvent(
                                    event_type=tev.event_type,
                                    turn_id=tev.turn_id,
                                    execution_id=tev.execution_id,
                                    seq=tev.seq,
                                    payload={
                                        **(tev.payload or {}),
                                        'turn_usage': usage.snapshot(),
                                        'estimated_input': est_synth_input,
                                        'context_budget': compute_context_budget(
                                            history,
                                            model=model,
                                            context_window=context_window,
                                            max_output_tokens=synth_max_tokens,
                                            tools=(),
                                            calibration_ratio=calibration_ratio,
                                            checkpoint_active=compaction_rev > 0,
                                            checkpoint_revision=compaction_rev,
                                            **trace.summary_budget(history),
                                        ).to_dict(),
                                    },
                                )
                            elif tev.event_type == 'turn_end':
                                synth_turn_res = (tev.payload or {}).get('turn_result')
                                if isinstance(synth_turn_res, dict):
                                    s_u = (synth_turn_res.get('response') or {}).get('usage') or {}
                                    stream_prompt_tokens += int(s_u.get('prompt_tokens') or 0)
                                    stream_cached_prompt_tokens += int(s_u.get('cached_prompt_tokens') or 0)
                                    stream_completion_tokens += int(s_u.get('completion_tokens') or 0)
                                    stream_total_tokens += int(s_u.get('total_tokens') or 0)
                                synth_reasoning = str((tev.payload or {}).get('internal_reasoning_content') or '')
                                ev_sm = (tev.payload or {}).get('stream_mode')
                                if ev_sm in ('incremental', 'buffered_fallback', 'unknown'):
                                    last_observed_stream_mode = ev_sm
                                sanitized_payload = dict(tev.payload or {})
                                sanitized_payload.pop('internal_reasoning_content', None)
                                sanitized_payload.pop('internal_reasoning_opaque', None)
                                sanitized_payload.pop('internal_reasoning_replay_mode', None)
                                sanitized_payload.pop('internal_reasoning_provider_id', None)
                                sanitized_payload.pop('internal_reasoning_model_id', None)
                                if synth_turn_res:
                                    sanitized_payload['turn_result'] = _public_turn(synth_turn_res)
                                    sanitized_payload['turn_usage'] = usage.snapshot()
                                yield AgentEvent(
                                    event_type=tev.event_type,
                                    turn_id=tev.turn_id,
                                    execution_id=tev.execution_id,
                                    seq=tev.seq,
                                    payload=sanitized_payload,
                                )
                            else:
                                if tev.event_type == 'text_delta':
                                    synth_streamed_text += str((tev.payload or {}).get('delta') or '')
                                yield tev
                    except Exception:
                        synth_turn_res = None

                    if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                        ev_cancel.set()
                        yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                        aborted = True
                        return

                    synth_content = (
                        str((synth_turn_res.get('response') or {}).get('content') or '')
                        if isinstance(synth_turn_res, dict)
                        else ''
                    )
                    if synth_content.strip():
                        synth_resp = dict(synth_turn_res.get('response') or {})
                        synth_resp['content'] = synth_content
                        synth_resp['tool_calls'] = []
                        final_turn_res = dict(synth_turn_res, response=synth_resp)
                        step_tools = ()
                        final_tid = str(synth_turn_res.get('turn_id') or final_tid)
                        final_eid = str(synth_turn_res.get('execution_id') or final_eid)
                        new_entries.append({
                            'role': 'assistant',
                            'content': synth_content,
                            'tool_call_id': '',
                            'tool_calls': [],
                            'turn_id': final_tid,
                            'model': model,
                            'reasoning_content': synth_reasoning,
                        })
                    else:
                        fallback_text = _build_concrete_fallback_summary(
                            new_entries,
                            inventory,
                            user_message=user_message,
                            stop_reason=cap_stop_reason,
                        )
                        delta_text = f'\n\n{fallback_text}' if synth_streamed_text.strip() else fallback_text
                        full_text = f'{synth_streamed_text}{delta_text}' if synth_streamed_text.strip() else fallback_text
                        yield AgentEvent(
                            event_type='text_delta',
                            turn_id=final_tid,
                            execution_id=final_eid,
                            seq=seq,
                            payload={'delta': delta_text, 'choice_index': 0},
                        )
                        seq += 1
                        new_entries.append({
                            'role': 'assistant',
                            'content': full_text,
                            'tool_call_id': '',
                            'tool_calls': [],
                            'turn_id': final_tid,
                            'model': model,
                            'reasoning_content': '',
                        })
                        if isinstance(final_turn_res, dict):
                            resp_copy = dict(final_turn_res.get('response') or {})
                            resp_copy['content'] = full_text
                            resp_copy['tool_calls'] = []
                            final_turn_res = dict(final_turn_res, response=resp_copy)

                if (
                    final_turn_res is not None
                    and not cap_stop_reason
                    and str((final_turn_res.get('response') or {}).get('finish_reason') or '') != 'length'
                ):
                    reconciled_plan = _reconcile_plan_on_clean_completion(
                        new_entries,
                        active_plan_getter() if callable(active_plan_getter) else None,
                        asked_clarification=asked_clarification,
                        turn_status=str(final_turn_res.get('status') or ''),
                    )
                    if reconciled_plan is not None:
                        _emit_observer(event_observer, {
                            'kind': 'plan.updated',
                            'run_id': eff_run_id,
                            'turn_id': final_tid,
                            'plan': reconciled_plan,
                        })
                        yield AgentEvent(
                            event_type='plan_update',
                            turn_id=final_tid,
                            execution_id=final_eid,
                            seq=seq,
                            payload=reconciled_plan,
                        )
                        seq += 1

            with self._lock, self._store_op_lock():
                if is_tree:
                    cas_kwargs: dict = {
                        'session_id': sid,
                        'tenant_id': self._tenant_id,
                        'expected_version': expected_version,
                        'expected_active_leaf_id': expected_leaf,
                        'entries': new_entries,
                    }
                    if _accepts_kwarg(s_store.append_session_entries_cas, 'execution_id'):
                        cas_kwargs['execution_id'] = session_exec_id
                    cas_res = s_store.append_session_entries_cas(**cas_kwargs)
                    sess_meta = {
                        'session_id': sid,
                        'version': cas_res['version'],
                        'active_leaf_id': cas_res['active_leaf_id'],
                        'message_count': int(cas_res['active_path_count']),
                    }
                    try:
                        trace.commit(checkpoint_saver, stream_auto_compaction, cas_res, usage.snapshot())
                    except Exception:
                        # The turn is already committed. Loss of diagnostics must not trigger a retry.
                        pass
                else:
                    cnt = s_store.append_session_messages(session_id=sid, tenant_id=self._tenant_id, messages=new_entries)
                    sess_meta = {'session_id': sid, 'message_count': cnt}
            sess_committed = True

            if slot_acquired:
                try:
                    with self._lock, self._store_op_lock():
                        s_store.release_session_turn_slot(session_id=sid, execution_id=session_exec_id)
                    slot_acquired = False
                except Exception:
                    pass

            try:
                self.complete_run_intent(
                    run_id=eff_run_id,
                    final_state='completed',
                    session_id=sid,
                    execution_id=exec_intent_id,
                    principal_id=c_principal,
                )
            except Exception:
                pass
            final_ctx_budget = compute_context_budget(
                history,
                model=model,
                context_window=context_window,
                max_output_tokens=max_tokens,
                tools=step_tools,
                **trace.summary_budget(history),
                actual_prompt_tokens=last_prompt_tokens,
                calibration_ratio=calibration_ratio,
                checkpoint_active=checkpoint_applied or compaction_rev > 0,
                checkpoint_revision=compaction_rev,
            )
            completion_gate_res = evaluate_completion_gate(
                new_entries,
                active_plan_getter() if callable(active_plan_getter) else None,
                asked_clarification=asked_clarification,
                waiting_clarification=waiting_clarification,
                turn_status=str(final_turn_res['status']) if final_turn_res else 'partial',
                cap_stop_reason=cap_stop_reason,
                harvested_items=harvested_items if not aborted else (),
                bound_skills=_read_bound_skills(tool_executor),
                aborted=aborted,
                cancelled=ev_cancel.is_set(),
            )
            end_payload: Dict[str, Any] = {
                'run_id': eff_run_id,
                'session': sess_meta,
                'turn_usage': usage.snapshot(),
                'token_usage_summary': _build_token_usage_summary(
                    stream_prompt_tokens,
                    stream_cached_prompt_tokens,
                    stream_completion_tokens,
                    stream_total_tokens,
                ),
                'status': final_turn_res['status'] if final_turn_res else 'partial',
                'task_outcome': completion_gate_res['task_outcome'],
                'completion_gate': completion_gate_res,
                'turn_result': _public_turn(final_turn_res) if final_turn_res else None,
                'stream_mode': last_observed_stream_mode,
                'context_budget': final_ctx_budget.to_dict(),
            }
            if (
                waiting_clarification
                and isinstance(final_turn_res, dict)
                and final_turn_res.get('status') == 'waiting_for_clarification'
                and final_turn_res.get('clarification') is not None
            ):
                end_payload['pending_clarification'] = {
                    'request_id': str(final_turn_res.get('clarification_request_id') or ''),
                    'work_order_id': str(final_turn_res.get('work_order_id') or wid),
                    'turn_id': str(final_turn_res.get('turn_id') or ''),
                    'questions': final_turn_res['clarification'],
                }
            yield AgentEvent(
                event_type='agent_end',
                turn_id=final_turn_res['turn_id'] if final_turn_res else '',
                execution_id=final_turn_res.get('execution_id', '') if final_turn_res else '',
                seq=seq,
                payload=end_payload,
            )
        except Exception as exc:
            was_aborted = aborted
            aborted = True
            if not was_aborted:
                yield AgentEvent(
                    event_type='error',
                    seq=seq,
                    payload={'run_id': eff_run_id, 'error': str(exc) or type(exc).__name__, 'turn_usage': usage.snapshot()},
                )
        except BaseException:
            aborted = True
            raise
        finally:
            if slot_acquired:
                try:
                    with self._lock, self._store_op_lock():
                        s_store.release_session_turn_slot(session_id=sid, execution_id=session_exec_id)
                except Exception:
                    pass
            try:
                self.complete_run_intent(
                    run_id=eff_run_id,
                    final_state='cancelled' if ev_cancel.is_set() else ('completed' if (not aborted and sess_committed) else 'failed'),
                    session_id=sid,
                    execution_id=exec_intent_id,
                    principal_id=c_principal,
                )
            except Exception:
                pass
