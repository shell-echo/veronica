"""Governed Agent LLM Execution Engine over framework-free `AgentStorePort` (CT677, CT690).

Connects `LlmProviderPort` through fail-closed pre-invocation governance and post-invocation
authoritative accounting with zero cross-owner joint transactions and zero direct database
driver imports in domain logic:
  1. BP03 Grant store (`bp03_agent_grant.sqlite` on Option A2) — lifecycle, model allowlist, budget cap;
  2. BP03R1 Usage ledger (`bp03r1_llm_usage_ledger.sqlite`) — append-only technical token usage;
  3. BP01 Turn log (`bp01_agent_turn_log.sqlite`) — append-only turn execution & failure provenance.

Pure Python 3.9+ standard library, zero unlocked third-party deps, zero test-module imports.
Honesty boundary: local AP00 governed Agent execution prototype; does NOT alter formal Gate status.
"""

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
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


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
    include_reasoning = compat is None or compat.reasoning_replay != 'disabled'
    total = 0
    extra_tool_bytes = 0
    for m in request.messages:
        # Reserve conservatively for low-detail vision. Settle against total provider usage.
        total += 2048 * len(m.image_refs)
        if m.content:
            words = len(m.content.split())
            byte_len = len(m.content.encode('utf-8'))
            total += max(1, words, (byte_len + 3) // 4)
        else:
            total += 1
        rc = getattr(m, 'reasoning_content', '') or ''
        if include_reasoning and rc:
            r_words = len(rc.split())
            r_bytes = len(rc.encode('utf-8'))
            total += max(1, r_words, (r_bytes + 3) // 4)
        if m.tool_call_id:
            extra_tool_bytes += len(m.tool_call_id.encode('utf-8'))
        for tc in m.tool_calls:
            extra_tool_bytes += (
                len(tc.call_id.encode('utf-8'))
                + len(tc.name.encode('utf-8'))
                + len(tc.arguments_json.encode('utf-8'))
            )
    for t in request.tools:
        extra_tool_bytes += len(json.dumps(t.to_openai_dict(), sort_keys=True, separators=(',', ':')).encode('utf-8'))
    if extra_tool_bytes > 0:
        total += (extra_tool_bytes + 3) // 4
    return total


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


MAX_TOOL_LOOP_STEPS = 24
CONTEXT_COMPACT_MAX_MESSAGES = 32
CONTEXT_COMPACT_KEEP_RECENT = 10


def _estimate_history_chars(history: Sequence[LlmMessage]) -> int:
    total = 0
    for m in history:
        total += len(m.content or '')
        total += len(getattr(m, 'reasoning_content', '') or '')
        for tc in m.tool_calls:
            total += len(tc.name) + len(tc.arguments_json)
    return total


def _emit_observer(observer: Optional[Callable[[Dict[str, Any]], None]], event: Dict[str, Any]) -> None:
    if not callable(observer):
        return
    try:
        observer(event)
    except Exception:
        pass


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


def _clarification(turn, calls, declared, allowed):
    if not any(tc['name'] == 'ask_clarification' for tc in calls):
        return None
    if len(calls) != 1 or 'ask_clarification' not in declared or 'ask_clarification' not in allowed:
        raise PermissionError('clarification-must-be-authorized-and-alone')
    args = strict_parse_json_object(calls[0]['arguments_json'])
    fields = ('goal', 'audience', 'format')
    if set(args) != set(fields) or not all(isinstance(args[k], str) and 1 <= len(args[k].strip()) <= 400 for k in fields):
        raise ValueError('invalid-clarification')
    content = '\n'.join(f'- {args[k].strip()}' for k in fields)
    return dict(turn, status='waiting_for_clarification', clarification=args,
                response=dict(turn['response'], content=content, tool_calls=[], finish_reason='stop'))


def _waiting_entries(turn, calls, model):
    return [
        dict(role='assistant', content='', tool_calls=calls, tool_call_id='', model=model, turn_id=turn['turn_id']),
        dict(role='tool', content=json.dumps(dict(status=turn['status'], questions=turn['clarification'], work_order_id=turn['work_order_id']),
                                            ensure_ascii=False), tool_calls=[], tool_call_id=calls[0]['call_id'],
             turn_id=turn['turn_id']),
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
        return json.loads(result['content'])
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


_SENSITIVE_ARG_TOKENS = ('secret', 'token', 'password', 'passwd', 'api_key', 'apikey', 'credential', 'auth', 'cookie')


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


_SECRET_VALUE_RE = re.compile(
    r'(?i)(bearer\s+[A-Za-z0-9._\-]{8,}|(?:sk|pk|sbx|ghp|xox[baprs])-[A-Za-z0-9_\-]{8,}|(?:password|passwd|secret|token|api_key|apikey)\s*[=:]\s*[^\s\'";,&]+)'
)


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


class GovernedAgentLlmRunner:
    """Per-tenant governed LLM execution runner over an injected or SQLite `AgentStorePort`."""

    def __init__(
        self,
        data_dir: Optional[Path],
        tenant_id: str,
        provider: LlmProviderPort,
        *,
        store: Optional[AgentStorePort] = None,
        prompt_token_estimator: Optional[Callable[[LlmCompletionRequest], int]] = None,
        lease_ttl_seconds: float = 30.0,
        model_compat_map: Optional[Dict[str, ModelCompatibility]] = None,
    ) -> None:
        self._tenant_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(provider, LlmProviderPort):
            raise ValueError('agent-invalid-llm-provider')
        if prompt_token_estimator is not None and not callable(prompt_token_estimator):
            raise ValueError('agent-invalid-prompt-token-estimator')
        if isinstance(lease_ttl_seconds, bool) or not isinstance(lease_ttl_seconds, (int, float)) or float(lease_ttl_seconds) <= 0:
            raise ValueError('agent-invalid-lease-ttl')
        self._provider = provider
        self._prompt_token_estimator = prompt_token_estimator
        self._lease_ttl_seconds = float(lease_ttl_seconds)
        self._model_compat_map: Dict[str, ModelCompatibility] = dict(model_compat_map or {})
        self._owner_id = f'runner-{uuid.uuid4().hex[:12]}'
        self._lock = threading.RLock()
        self._run_cancel_events: Dict[str, threading.Event] = {}
        self._session_active_runs: Dict[str, set] = {}

        if store is not None:
            if not isinstance(store, AgentStorePort):
                raise ValueError('agent-invalid-store-port')
            self._store: AgentStorePort = store
        else:
            if data_dir is None:
                raise ValueError('agent-data-dir-required')
            self._store = SqliteAgentStoreBundle(Path(data_dir))

    def _store_op_lock(self):
        fn = getattr(self._store, 'tenant_operation_lock', None)
        return fn() if callable(fn) else contextlib.nullcontext()

    def close(self) -> None:
        with self._lock:
            self._store.close()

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
            'temperature': float(request.temperature),
            'messages': serialized_msgs,
        }
        if request.tools:
            req_digest_body['tools'] = [t.to_openai_dict() for t in request.tools]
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
            est_prompt_tokens = _estimate_prompt_tokens(request, compat=compat)
            if self._prompt_token_estimator is not None:
                custom_est = self._prompt_token_estimator(request)
                if type(custom_est) is not int or custom_est < 0:
                    raise ValueError('agent-invalid-prompt-token-estimate')
                est_prompt_tokens = max(est_prompt_tokens, custom_est)
            # Explicit single-turn requests retain strict reservation semantics.
            cap = min(request.max_tokens, compat.max_output_tokens, 32768)
            targets = getattr(self._provider, 'pinned_targets', lambda: ())()
            for target in targets:
                cap = min(cap, self.resolve_compat(target.model_id).max_output_tokens)
                if output_window is not None:
                    output_window = min(output_window, resolve_model_context_window(
                        target.model_id, target.context_window))
            if output_window is not None:
                cap = min(cap, output_window - est_prompt_tokens,
                          budget_limit - used_before - reserved_before - est_prompt_tokens)
                if cap < 1:
                    raise PermissionError('agent-budget-exceeded' if budget_limit - used_before
                                          - reserved_before <= est_prompt_tokens else 'context_length_exceeded')
            request = replace(request, max_tokens=cap)
            reserve_amount = est_prompt_tokens + request.max_tokens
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
    ) -> dict:
        ctx = self._begin_turn_dispatch(
            caller_tenant_id=caller_tenant_id,
            caller_principal_id=caller_principal_id,
            grant_id=grant_id,
            work_order_id=work_order_id,
            request=request,
            output_window=output_window,
        )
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

        return self._settle_and_finalize_turn(
            ctx,
            res=res,
            hb_fenced=bool(hb.fenced) if hb is not None else False,
        )

    def resolve_compat(self, model: str) -> ModelCompatibility:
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
            seen_usage: Optional[LlmUsageRecord] = None
            finish_reason = ''
            model_out = request.model
            provider_id_out = 'provider'
            saw_terminal = False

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
                        if compat.capture_reasoning and p_ev.thinking_delta:
                            reasoning_parts.append(p_ev.thinking_delta)
                            if compat.expose_reasoning_to_client:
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
                        if p_ev.tool_calls and not agg.has_pending():
                            for idx, tc in enumerate(p_ev.tool_calls):
                                agg.add_delta(
                                    slot_key=(0, idx),
                                    tool_call_id=tc.call_id,
                                    name=tc.name,
                                    arguments_delta=tc.arguments_json,
                                )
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
            reasoning_final = ''.join(reasoning_parts) if compat.capture_reasoning else ''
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
                    'reasoning_content': reasoning_final if compat.expose_reasoning_to_client else '',
                    'internal_reasoning_content': reasoning_final if compat.capture_reasoning else '',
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
        temperature: float = 0.0,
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
                    if (
                        unclosed_cont_start != -1
                        and idx >= unclosed_cont_start
                        and row.get('role') == 'assistant'
                        and bool(raw_tcs)
                        and (row.get('model') or '') == model
                    ):
                        wire_reasoning = row.get('reasoning_content', '') or ''
                    history.append(
                        LlmMessage(
                            role=row['role'],
                            content=row.get('content', ''),
                            tool_call_id=row.get('tool_call_id', ''),
                            tool_calls=parsed_tcs,
                            reasoning_content=wire_reasoning,
                        )
                    )
                history.append(LlmMessage(role='user', content=user_message))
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
        allowed_set = declared_names
        if allowed_tools is not None and tools:
            allowed_set = {t.strip() for t in allowed_tools if isinstance(t, str) and t.strip()}

        new_entries: list[dict] = [{'role': 'user', 'content': user_message, 'tool_call_id': '', 'tool_calls': []}]
        seq = 1
        final_turn_res: Optional[dict] = None
        last_internal_reasoning = ''
        aborted = False
        sess_committed = False

        try:
            invalid_tc_recoveries = 0
            overflow_recoveries = 0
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
                is_delivery_nudge = (
                    bool(tools)
                    and not guard.handoff_required
                    and not is_final_wrapup
                    and steps_limit >= 6
                    and step_idx == cur_step_limit - 2
                    and step_idx > 1
                )
                step_tools = () if guard.handoff_required or is_final_wrapup else tools
                if is_delivery_nudge:
                    nudge_note = (
                        '[System] Only 2 tool steps remain in this turn. '
                        'Finalize deliverables into /mnt/user-data/outputs, call present_files to publish them, '
                        'and update update_plan to reflect completed steps before finishing.'
                    )
                    if history and history[-1].role == 'user':
                        history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{nudge_note}')
                    else:
                        history.append(LlmMessage(role='user', content=nudge_note))
                if is_final_wrapup:
                    wrapup_note = (
                        '[System] You have reached the final execution step for this turn. '
                        'Do not call any more tools. Provide a clear, complete final response summarizing '
                        'all verified results, findings, and output files created under /mnt/user-data/.'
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
                            sanitized_payload = dict(tev.payload or {})
                            sanitized_payload.pop('internal_reasoning_content', None)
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
                            can_recover_tc = (
                                tev.event_type == 'error'
                                and step_err.startswith('llm-provider-invalid-tool-calls')
                                and bool(step_tools)
                                and step_idx < steps_limit
                                and invalid_tc_recoveries < 2
                            )
                            if can_recover_tc:
                                invalid_tc_recoveries += 1
                                recovered_invalid_tc = True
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
                                yield AgentEvent(
                                    event_type='tool_call_recovered',
                                    turn_id=tev.turn_id,
                                    execution_id=tev.execution_id,
                                    seq=seq,
                                    payload={
                                        'run_id': eff_run_id,
                                        'step': step_idx,
                                        'recovery_attempt': invalid_tc_recoveries,
                                        'reason': 'invalid-or-truncated-tool-call-json',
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
                        pt = ((step_turn_res.get('response') or {}).get('usage') or {}).get('prompt_tokens')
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
                waiting = _clarification(step_turn_res, raw_tcs, declared_names, allowed_set)
                if waiting:
                    new_entries.extend(_waiting_entries(waiting, raw_tcs, model))
                    final_turn_res = step_turn_res = waiting
                    raw_tcs = []
                if not raw_tcs:
                    content_out = step_turn_res['response'].get('content', '')
                    if content_out:
                        new_entries.append({
                            'role': 'assistant',
                            'content': content_out,
                            'tool_call_id': '',
                            'tool_calls': [],
                            'turn_id': step_turn_res['turn_id'],
                            'model': model,
                            'reasoning_content': last_internal_reasoning,
                        })
                    break

                if guard.handoff_required or step_idx >= guard.step_limit(steps_limit):
                    yield AgentEvent(event_type='error', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-tool-loop-max-steps-exceeded'})
                    aborted = True
                    return

                parsed_tcs = tuple(
                    LlmToolCall(call_id=tc['call_id'], name=tc['name'], arguments_json=tc['arguments_json'])
                    for tc in raw_tcs
                )
                seen_ids: set = set()
                validated: list = []
                for tc in parsed_tcs:
                    if tc.call_id in seen_ids:
                        raise ValueError(f'agent-tool-call-duplicate-id:{tc.call_id}')
                    seen_ids.add(tc.call_id)
                    if tc.name not in declared_names or tc.name not in allowed_set:
                        raise PermissionError(f'agent-tool-not-allowed:{tc.name}')
                    args_obj = strict_parse_json_object(tc.arguments_json)
                    validated.append((tc, args_obj, _canonical_digest(args_obj)))

                keep_reasoning = last_internal_reasoning if compat.reasoning_replay in ('same_turn', 'required_for_tool_continuation') else ''
                last_prompt_tokens = None
                history.append(
                    LlmMessage(
                        role='assistant',
                        content=step_turn_res['response'].get('content', ''),
                        tool_calls=parsed_tcs,
                        reasoning_content=keep_reasoning,
                    )
                )
                trace.pending(history, len(new_entries))
                new_entries.append({
                    'role': 'assistant',
                    'content': step_turn_res['response'].get('content', ''),
                    'tool_call_id': '',
                    'tool_calls': [tc.to_dict() for tc in parsed_tcs],
                    'turn_id': step_turn_res['turn_id'],
                    'model': model,
                    'reasoning_content': last_internal_reasoning,
                })

                has_claim = isinstance(self._store, AgentToolCallClaimPort)
                turn_id_claims = step_turn_res['turn_id']
                exec_id_claims = step_turn_res.get('execution_id') or turn_id_claims
                step_guard_warnings: List[str] = []
                for tc, args_obj, args_dig in validated:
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
                        if pre_exec_err is not None:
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
                        res_json = json.dumps(tool_res, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
                        res_digest = _canonical_digest(tool_res)
                    except BaseException as exc:
                        _emit_observer(event_observer, {
                            'kind': 'tool.failed',
                            'run_id': eff_run_id,
                            'step': step_idx,
                            'turn_id': turn_id_claims,
                            'call_id': tc.call_id,
                            'tool_name': tc.name,
                            'error': str(exc) or type(exc).__name__,
                        })
                        if has_claim:
                            is_gen_exit = isinstance(exc, GeneratorExit)
                            try:
                                self._store.complete_tool_call_execution(
                                    tenant_id=self._tenant_id,
                                    turn_id=turn_id_claims,
                                    tool_call_id=tc.call_id,
                                    execution_id=exec_id_claims,
                                    status='cancelled' if is_gen_exit else 'failed',
                                    result_json='',
                                    error_code='agent-stream-client-disconnected' if is_gen_exit else type(exc).__name__,
                                )
                            except Exception:
                                pass
                        raise
                    if has_claim:
                        self._store.complete_tool_call_execution(
                            tenant_id=self._tenant_id,
                            turn_id=turn_id_claims,
                            tool_call_id=tc.call_id,
                            execution_id=exec_id_claims,
                            status='completed',
                            result_json=res_json,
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
                    if tc.name == 'present_files':
                        for item in tool_res.get('files', []):
                            if item.get('delivery_id'):
                                yield AgentEvent(event_type='artifact_published', turn_id=turn_id_claims,
                                    execution_id=exec_id_claims, seq=seq,
                                    payload=dict(item, pending_association=True))
                                seq += 1
                    if plan_update_doc is not None:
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
                        'content': ('{"guidance":"reload with activate_skill"}'
                                    if tc.name == 'activate_skill' else model_res_json),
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
                        if (
                            post_dec.reason == 'no-effective-progress'
                            and guard.has_progress
                            and not guard.handoff_required
                            and step_idx < guard.step_limit(steps_limit)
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
                            break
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
                if step_guard_warnings:
                    history.append(LlmMessage(role='user', content='\n'.join(step_guard_warnings)))

            if ev_cancel.is_set() or self.is_run_cancelled(eff_run_id):
                yield AgentEvent(event_type='cancelled', seq=seq, payload={'run_id': eff_run_id, 'error': 'agent-turn-cancelled'})
                aborted = True
                return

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
            yield AgentEvent(
                event_type='agent_end',
                turn_id=final_turn_res['turn_id'] if final_turn_res else '',
                execution_id=final_turn_res.get('execution_id', '') if final_turn_res else '',
                seq=seq,
                payload={
                    'run_id': eff_run_id,
                    'session': sess_meta,
                    'turn_usage': usage.snapshot(),
                    'status': final_turn_res['status'] if final_turn_res else 'partial',
                    'turn_result': _public_turn(final_turn_res) if final_turn_res else None,
                    'context_budget': final_ctx_budget.to_dict(),
                },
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
