"""Governed multi-step tool loop, telemetry sanitization, and session execution (P2-01)."""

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
from veronica.run_execution_log import classify_run_error_code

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


_SANDBOX_MUTATING_TOOL_NAMES = frozenset((
    'sandbox_exec',
    'sandbox_python',
    'sandbox_write_file',
    'sandbox_str_replace',
    'sandbox_browser_action',
))

_DELIVERY_FINALIZATION_TOOL_NAMES = frozenset((
    'sandbox_verify_artifact',
    'present_files',
    'update_plan',
    'ask_user_clarification',
))


def _has_accepted_present_files_in_invocations(tool_invocations: Sequence[Mapping[str, Any]]) -> bool:
    for inv in tool_invocations:
        if inv.get('tool_name') != 'present_files' or inv.get('rejected_undeclared'):
            continue
        res = inv.get('result')
        if not isinstance(res, dict):
            continue
        files = res.get('files')
        if isinstance(files, list) and any(isinstance(f, dict) and f.get('status') == 'available' for f in files):
            return True
        if res.get('ok') is True and int(res.get('accepted_count') or 0) > 0:
            return True
    return False


def _has_accepted_present_files_in_entries(entries: Sequence[Mapping[str, Any]]) -> bool:
    pf_ids: set[str] = set()
    for ent in entries:
        if ent.get('role') == 'assistant':
            for tc in (ent.get('tool_calls') or []):
                if isinstance(tc, dict) and tc.get('name') == 'present_files' and tc.get('call_id'):
                    pf_ids.add(str(tc['call_id']))
        elif ent.get('role') == 'tool' and str(ent.get('tool_call_id') or '') in pf_ids:
            try:
                res = json.loads(str(ent.get('content') or ''))
            except Exception:
                continue
            if not isinstance(res, dict):
                continue
            files = res.get('files')
            if isinstance(files, list) and any(isinstance(f, dict) and f.get('status') == 'available' for f in files):
                return True
            if res.get('ok') is True and int(res.get('accepted_count') or 0) > 0:
                return True
    return False


_INCOMPLETE_COMPLETION_RE = re.compile(
    r'(?i)(?:'
    r'未完成(?:全部|交付)|(?:^|\n)#*\s*未完成\b|尚未.{0,12}生成|还没有生成|目前没有可交付|'
    r'工具调用(?:次数|额度)已用(?:完|尽)|无法继续执行生成脚本|如果你希望我继续|'
    r'未能(?:完成|生成)|因(?:工具|步骤|本轮).{0,10}(?:上限|额度|用尽)|'
    r'未生成|下一轮补充|步数用尽|'
    r'tool\s+(?:budget|limit|calls?)\s+(?:exhausted|reached)|'
    r'not\s+(?:yet\s+)?generated|unable\s+to\s+(?:finish|complete)|out\s+of\s+steps'
    r')'
)


def _extract_latest_plan(
    new_entries: Sequence[Mapping[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Return the latest valid plan snapshot from current-turn tool results or caller plan getter."""
    plan_call_ids: set[str] = set()
    found_plan: Optional[Dict[str, Any]] = None
    for entry in new_entries:
        if entry.get('role') == 'assistant':
            for tc in entry.get('tool_calls') or ():
                if isinstance(tc, dict) and tc.get('name') == 'update_plan' and tc.get('call_id'):
                    plan_call_ids.add(str(tc['call_id']))
        elif entry.get('role') == 'tool' and str(entry.get('tool_call_id') or '') in plan_call_ids:
            try:
                parsed = json.loads(entry.get('content') or '')
            except (ValueError, TypeError):
                continue
            if isinstance(parsed, dict) and parsed.get('ok') is True and isinstance(parsed.get('plan'), dict):
                found_plan = parsed['plan']
    if isinstance(found_plan, dict):
        return found_plan
    return latest_plan if isinstance(latest_plan, dict) else None


_STRICT_SHA256_RE = re.compile(r'^[0-9a-f]{64}\Z')

# Strictly read-only, non-HITL, non-mutating tools eligible for bounded concurrent dispatch.
SAFE_PARALLEL_READONLY_TOOLS = frozenset((
    'sandbox_read_file',
    'sandbox_list_files',
    'sandbox_glob',
    'sandbox_grep',
    'sandbox_read_tool_result',
    'sandbox_list_capabilities',
    'sandbox_verify_artifact',
    'artifact_lookup',
    'web_search',
    'web_fetch',
    'tool_search',
    'memory_search',
))
MAX_PARALLEL_READONLY_TOOLS = 4
MAX_PARALLEL_SUBAGENT_BATCH = 3


def _is_safe_parallel_readonly_call(
    tool_name: str,
    args_obj: Mapping[str, Any],
    *,
    is_readonly_fn: Optional[Callable[[str], bool]] = None,
) -> bool:
    if tool_name == 'spawn_subagent':
        # Tool-enabled read-only explorer/reviewer subagents may run up to 3 concurrently;
        # legacy isolated/snapshot modes remain strictly exclusive & serial.
        return args_obj.get('mode') in ('explorer', 'reviewer')
    if tool_name in SAFE_PARALLEL_READONLY_TOOLS:
        # Serialize heavy LibreOffice render checks; fast XML/AST verification is safe to parallelize.
        if tool_name == 'sandbox_verify_artifact' and bool(args_obj.get('render_check')):
            return False
        return True
    if callable(is_readonly_fn):
        try:
            return bool(is_readonly_fn(tool_name))
        except Exception:
            return False
    return False


def _merge_active_deferred_tools(
    base_tools: Tuple[LlmToolDefinition, ...],
    base_declared: set[str],
    base_allowed: set[str],
    tool_executor: Any,
    *,
    explicit_allowed: bool = False,
) -> Tuple[Tuple[LlmToolDefinition, ...], set[str], set[str]]:
    """Merge pre-authorized deferred tools activated via `tool_search` into the active step toolset.

    When `explicit_allowed=True`, `base_allowed` is a hard authorization ceiling and is NEVER widened.
    """
    getter = getattr(tool_executor, 'active_deferred_tools', None)
    if not callable(getter):
        return base_tools, base_declared, base_allowed
    try:
        extra = tuple(getter() or ())
    except Exception:
        return base_tools, base_declared, base_allowed
    if not extra:
        return base_tools, base_declared, base_allowed
    merged_list = list(base_tools)
    merged_declared = set(base_declared)
    merged_allowed = set(base_allowed)
    for td in extra:
        if not isinstance(td, LlmToolDefinition) or not td.name or td.name in merged_declared:
            continue
        if explicit_allowed and td.name not in merged_allowed:
            continue
        merged_list.append(td)
        merged_declared.add(td.name)
        if not explicit_allowed:
            merged_allowed.add(td.name)
    return tuple(merged_list), merged_declared, merged_allowed


_MAX_UNDECLARED_TOOL_RECOVERIES_PER_TURN = 4


def _build_undeclared_tool_error_result(
    requested_tool: str,
    available_tools: Iterable[str],
    *,
    locked_delivery: bool = False,
) -> Dict[str, Any]:
    req_clean = str(requested_tool or '').strip()[:128]
    avail = sorted({str(t) for t in available_tools if isinstance(t, str) and t})
    req_low = req_clean.lower()
    suggested = [
        t for t in avail
        if req_low and (t.lower() in req_low or req_low.endswith(f'_{t.lower()}') or req_low in t.lower())
    ][:3]
    if locked_delivery:
        hint = (
            f"Tool '{req_clean}' is locked during the final delivery phase and was NOT executed. "
            'Use ONLY the delivery tools listed in available_tools: run sandbox_verify_artifact '
            'if not yet verified, then batch present_files AND update_plan (marking all finished '
            'steps done) together in ONE tool step so completion_gate does not fail with unfinished_plan_steps.'
        )
        err_code = 'tool-locked-for-delivery-phase'
    else:
        hint = (
            f"Tool '{req_clean}' is not declared or available in this session and was NOT executed. "
            'Use ONLY tools listed in available_tools.'
        )
        err_code = 'tool-not-available'
    if suggested:
        hint += f" Closest available tool(s): {', '.join(suggested)}."
    return {
        'ok': False,
        'error': err_code,
        'requested_tool': req_clean,
        'available_tools': avail,
        'hint': hint,
    }


def _partition_tool_call_batches(
    validated_calls: Sequence[Tuple[LlmToolCall, Dict[str, Any], str]],
    *,
    max_batch_size: int = MAX_PARALLEL_READONLY_TOOLS,
    is_readonly_fn: Optional[Callable[[str], bool]] = None,
    excluded_call_ids: Optional[set[str]] = None,
) -> List[List[Tuple[LlmToolCall, Dict[str, Any], str]]]:
    """Partition tool calls into bounded parallel read-only batches separated by serial barriers.

    Duplicate `(tool_name, args_digest)` calls never share a parallel batch so Guard repetition
    tracking runs strictly between repeated identical invocations. Tool-enabled subagent calls
    never mix with non-subagent tools in the same batch and are capped at `MAX_PARALLEL_SUBAGENT_BATCH`.
    """
    cap = max(1, min(int(max_batch_size), MAX_PARALLEL_READONLY_TOOLS))
    excluded = excluded_call_ids or set()
    batches: List[List[Tuple[LlmToolCall, Dict[str, Any], str]]] = []
    cur_batch: List[Tuple[LlmToolCall, Dict[str, Any], str]] = []
    cur_keys: set[Tuple[str, str]] = set()
    cur_is_subagent = False
    for item in validated_calls:
        tc, args_obj, args_digest = item
        if tc.call_id not in excluded and _is_safe_parallel_readonly_call(
            tc.name, args_obj, is_readonly_fn=is_readonly_fn
        ):
            item_is_subagent = (tc.name == 'spawn_subagent')
            eff_cap = min(cap, MAX_PARALLEL_SUBAGENT_BATCH) if item_is_subagent else cap
            dedup_key = (tc.name, args_digest)
            if (
                cur_batch
                and (
                    cur_is_subagent != item_is_subagent
                    or len(cur_batch) >= eff_cap
                    or dedup_key in cur_keys
                )
            ):
                batches.append(cur_batch)
                cur_batch = [item]
                cur_keys = {dedup_key}
                cur_is_subagent = item_is_subagent
            else:
                if not cur_batch:
                    cur_is_subagent = item_is_subagent
                cur_batch.append(item)
                cur_keys.add(dedup_key)
        else:
            if cur_batch:
                batches.append(cur_batch)
                cur_batch = []
                cur_keys = set()
                cur_is_subagent = False
            batches.append([item])
    if cur_batch:
        batches.append(cur_batch)
    return batches


def _strict_sha256(val: Any) -> str:
    """Return canonical lowercase 64-hex SHA256 strictly without type/whitespace/case coercion."""
    return val if (isinstance(val, str) and _STRICT_SHA256_RE.fullmatch(val) is not None) else ''


def _read_bound_skills(tool_executor: Any) -> Tuple[str, ...]:
    """Read server-authoritative bound skill name(s) from the active delivery executor."""
    getter = getattr(tool_executor, 'active_skill', None)
    if not callable(getter):
        return ()
    try:
        raw = getter()
    except Exception:
        return ()
    if not raw:
        return ()
    if isinstance(raw, str):
        s = raw.strip()
        return (s,) if s else ()
    if isinstance(raw, Mapping):
        nm = str(raw.get('name') or '').strip()
        return (nm,) if nm else ()
    if isinstance(raw, (tuple, list)):
        if raw and isinstance(raw[0], str):
            s = raw[0].strip()
            return (s,) if s else ()
        out: List[str] = []
        for item in raw:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
            elif isinstance(item, (tuple, list)) and item and isinstance(item[0], str) and item[0].strip():
                out.append(item[0].strip())
        return tuple(out)
    return ()


def evaluate_completion_gate(
    new_entries: Sequence[Mapping[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    *,
    asked_clarification: bool = False,
    waiting_clarification: bool = False,
    turn_status: str = 'completed',
    cap_stop_reason: str = '',
    harvested_items: Sequence[Mapping[str, Any]] = (),
    bound_skills: Sequence[Any] = (),
    aborted: bool = False,
    budget_exhausted: bool = False,
    cancelled: bool = False,
) -> Dict[str, Any]:
    """Compute honest task terminal state (`task_outcome`) and evidence-backed completion gate report.

    Explicitly separates execution completion, file availability, and actual goal completion.
    Never fabricates `done` for unverified plan steps.
    """
    unmet_reasons: List[str] = []

    # 1. Inspect plan steps honestly without mutating statuses
    plan_obj = _extract_latest_plan(new_entries, latest_plan)
    raw_steps = plan_obj.get('steps') if isinstance(plan_obj, dict) else None
    steps_list = [s for s in raw_steps if isinstance(s, dict)] if isinstance(raw_steps, list) else []
    done_n = sum(1 for s in steps_list if s.get('status') == 'done')
    pending_n = sum(1 for s in steps_list if s.get('status') == 'pending')
    in_prog_n = sum(1 for s in steps_list if s.get('status') == 'in_progress')
    blocked_n = sum(1 for s in steps_list if s.get('status') == 'blocked')
    skipped_n = sum(1 for s in steps_list if s.get('status') == 'skipped')
    unfinished_titles = [
        str(s.get('title') or s.get('id') or '').strip()
        for s in steps_list
        if s.get('status') in ('pending', 'in_progress')
    ]
    plan_summary = {
        'has_plan': bool(steps_list),
        'total_steps': len(steps_list),
        'done_steps': done_n,
        'pending_steps': pending_n,
        'in_progress_steps': in_prog_n,
        'blocked_steps': blocked_n,
        'skipped_steps': skipped_n,
        'unfinished_titles': unfinished_titles,
    }

    # 2. Inspect trailing tool failure, prose admission, artifact verification, and acceptance status sequentially
    # so reusing the same tool call_id in a later step never overwrites earlier tool attributions.
    def _norm_art_path(raw_p: Any) -> str:
        s = str(raw_p or '').strip()
        if not s:
            return ''
        return re.sub(r'/+', '/', s)

    _VERIFIABLE_EXTS = frozenset((
        '.pptx', '.xlsx', '.docx', '.html', '.htm',
        '.csv', '.tsv', '.json', '.md', '.markdown',
        '.py', '.js', '.mjs', '.cjs', '.sh',
    ))
    _MANDATORY_VERIFY_SKILLS = frozenset((
        'ppt-generation', 'document-export', 'frontend-design',
        'data-analysis-viz', 'deep-research',
    ))

    active_call_names: Dict[str, str] = {}
    active_call_args: Dict[str, Dict[str, Any]] = {}
    trailing_tool_failed = False
    latest_file_status: Dict[str, str] = {}
    latest_published_by_key: Dict[str, Dict[str, Any]] = {}
    latest_verified_by_path: Dict[str, Dict[str, Any]] = {}
    latest_written_sha_by_path: Dict[str, str] = {}
    activated_mandatory_skills: set[str] = set()
    for b_item in bound_skills:
        b_name = ''
        if isinstance(b_item, str):
            b_name = b_item.strip()
        elif isinstance(b_item, Mapping):
            b_name = str(b_item.get('name') or '').strip()
        elif isinstance(b_item, (tuple, list)) and b_item and isinstance(b_item[0], str):
            b_name = b_item[0].strip()
        if b_name in _MANDATORY_VERIFY_SKILLS:
            activated_mandatory_skills.add(b_name)
    auto_harvested_n = 0
    for h_item in harvested_items:
        if not isinstance(h_item, Mapping):
            continue
        h_status = str(h_item.get('status') or '').strip()
        if h_status == 'available':
            auto_harvested_n += 1
            h_path = _norm_art_path(h_item.get('path') or '')
            h_name = str(h_item.get('filename') or (Path(h_path).name if h_path else '')).strip()
            h_sha = _strict_sha256(h_item.get('sha256'))
            h_key = h_path or h_name
            if h_key:
                latest_published_by_key[h_key] = {
                    'path': h_path,
                    'filename': h_name,
                    'status': h_status,
                    'sha256': h_sha,
                }

    for entry in new_entries:
        role = entry.get('role')
        if role == 'assistant':
            tcs = entry.get('tool_calls') or ()
            if tcs:
                active_call_names = {}
                active_call_args = {}
                for tc in tcs:
                    if isinstance(tc, dict) and tc.get('call_id') and tc.get('name'):
                        cid_k = str(tc['call_id'])
                        active_call_names[cid_k] = str(tc['name'])
                        try:
                            a_obj = json.loads(tc.get('arguments_json') or '{}')
                        except (ValueError, TypeError):
                            a_obj = {}
                        if isinstance(a_obj, dict):
                            active_call_args[cid_k] = a_obj
            continue
        if role != 'tool':
            continue
        cid = str(entry.get('tool_call_id') or '')
        tname = active_call_names.get(cid, '')
        targs = active_call_args.get(cid, {})
        try:
            parsed = json.loads(entry.get('content') or '')
        except (ValueError, TypeError):
            parsed = None
        if isinstance(parsed, dict) and (tname != 'update_plan' or parsed.get('error') == 'tool-not-available'):
            trailing_tool_failed = bool(
                parsed.get('ok') is False
                or (isinstance(parsed.get('exit_code'), int) and parsed['exit_code'] != 0)
            )
        if tname == 'activate_skill' and isinstance(parsed, dict) and parsed.get('ok'):
            sk_name = str(parsed.get('name') or targs.get('name') or '').strip()
            if sk_name in _MANDATORY_VERIFY_SKILLS:
                activated_mandatory_skills.add(sk_name)
        if tname in ('sandbox_write_file', 'sandbox_str_replace') and isinstance(parsed, dict) and parsed.get('ok') is True:
            w_path = _norm_art_path(parsed.get('path') or targs.get('path') or '')
            w_sha = _strict_sha256(parsed.get('sha256'))
            if w_path:
                # Any successful write invalidates prior verification even if its sha256 is missing/non-canonical.
                latest_written_sha_by_path[w_path] = w_sha or '__unverified_write__'
        is_verify_result = (tname == 'sandbox_verify_artifact') or (
            not tname
            and isinstance(parsed, dict)
            and 'validation_passed' in parsed
            and 'blocking_defect_count' in parsed
            and isinstance(parsed.get('path'), str)
        )
        if is_verify_result and isinstance(parsed, dict) and parsed.get('ok') is True:
            v_path = _norm_art_path(parsed.get('path') or targs.get('path') or '')
            if v_path:
                v_sha = _strict_sha256(parsed.get('sha256'))
                raw_vs = parsed.get('verification_status')
                vs_exact = raw_vs if (isinstance(raw_vs, str) and raw_vs in ('passed', 'failed', 'skipped', 'unsupported')) else ''
                val_passed_raw = parsed.get('validation_passed')
                blk_raw = parsed.get('blocking_defect_count')
                blk_n = blk_raw if (type(blk_raw) is int and blk_raw >= 0) else 1
                v_passed = (
                    type(val_passed_raw) is bool
                    and val_passed_raw is True
                    and vs_exact == 'passed'
                    and blk_n == 0
                    and bool(v_sha)
                )
                latest_verified_by_path[v_path] = {
                    'sha256': v_sha,
                    'validation_passed': v_passed,
                    'verification_status': vs_exact or 'invalid',
                    'blocking_defect_count': blk_n,
                }
                if v_passed:
                    # Event-order semantics: a valid subsequent verification supersedes earlier writes on this path.
                    latest_written_sha_by_path.pop(v_path, None)
        is_present_result = (tname == 'present_files') or (
            not tname
            and isinstance(parsed, dict)
            and isinstance(parsed.get('files'), list)
            and any(isinstance(it, dict) and 'status' in it for it in parsed.get('files') or ())
        )
        if is_present_result and isinstance(parsed, dict):
            req_files = targs.get('files') if isinstance(targs.get('files'), list) else []
            for idx, item in enumerate(parsed.get('files') or ()):
                if not isinstance(item, dict):
                    continue
                req_path = ''
                if idx < len(req_files) and isinstance(req_files[idx], dict):
                    req_path = _norm_art_path(req_files[idx].get('path') or '')
                p_path = _norm_art_path(item.get('path') or req_path)
                fname = str(item.get('filename') or (Path(p_path).name if p_path else '')).strip()
                st = str(item.get('status') or '').strip()
                p_sha = _strict_sha256(item.get('sha256'))
                if fname and st:
                    latest_file_status[fname] = st
                key = p_path or fname
                if key and st:
                    latest_published_by_key[key] = {
                        'path': p_path,
                        'filename': fname,
                        'status': st,
                        'sha256': p_sha,
                    }

    final_prose_incomplete = False
    for entry in reversed(new_entries):
        if entry.get('role') == 'assistant' and not entry.get('tool_calls'):
            if _INCOMPLETE_COMPLETION_RE.search(str(entry.get('content') or '')):
                final_prose_incomplete = True
            break

    accepted_n = sum(1 for st in latest_file_status.values() if st == 'available')
    rejected_n = sum(1 for st in latest_file_status.values() if st != 'available')

    def _lookup_verified(pub_path: str, pub_name: str) -> Optional[Dict[str, Any]]:
        if pub_path and pub_path in latest_verified_by_path:
            return latest_verified_by_path[pub_path]
        if pub_name:
            matches = [v for vp, v in latest_verified_by_path.items() if Path(vp).name == pub_name]
            if len(matches) == 1:
                return matches[0]
        return None

    unrepaired_verified_paths = [
        v_path
        for v_path, v_info in latest_verified_by_path.items()
        if v_info['verification_status'] != 'unsupported'
        and (not v_info['validation_passed'] or v_info['blocking_defect_count'] > 0)
    ]
    stale_verified_paths: List[str] = []
    stale_seen: set[str] = set()
    for v_path, v_info in latest_verified_by_path.items():
        if v_info['validation_passed'] and v_path in latest_written_sha_by_path:
            if v_info['sha256'] and latest_written_sha_by_path[v_path] != v_info['sha256']:
                if v_path not in stale_seen:
                    stale_seen.add(v_path)
                    stale_verified_paths.append(v_path)
    unverified_skill_paths: List[str] = []
    unverified_seen: set[str] = set()
    for pub in latest_published_by_key.values():
        if pub.get('status') != 'available':
            continue
        p_path = str(pub.get('path') or '')
        p_name = str(pub.get('filename') or '')
        p_sha = _strict_sha256(pub.get('sha256'))
        p_sha_valid = bool(p_sha)
        p_label = p_path or p_name
        v_info = _lookup_verified(p_path, p_name)
        if v_info is not None and v_info['validation_passed']:
            if (not p_sha_valid) or (not v_info['sha256']) or (p_sha != v_info['sha256']):
                if p_label and p_label not in stale_seen:
                    stale_seen.add(p_label)
                    stale_verified_paths.append(p_label)
        if activated_mandatory_skills and p_label and Path(p_label).suffix.lower() in _VERIFIABLE_EXTS:
            matched_ok = (
                v_info is not None
                and v_info['validation_passed'] is True
                and p_sha_valid
                and v_info['sha256'] == p_sha
            )
            if not matched_ok and p_label not in unverified_seen:
                unverified_seen.add(p_label)
                unverified_skill_paths.append(p_label)

    verifications_summary = {
        'verified_count': len(latest_verified_by_path),
        'passed_count': sum(
            1 for vp, v in latest_verified_by_path.items()
            if v['validation_passed'] and vp not in stale_seen
        ),
        'failed_paths': unrepaired_verified_paths,
        'stale_paths': stale_verified_paths,
        'unverified_skill_paths': unverified_skill_paths,
    }
    artifacts_summary = {
        'published_count': len(latest_file_status),
        'accepted_count': accepted_n,
        'auto_harvested_count': auto_harvested_n,
        'rejected_count': rejected_n,
    }

    if unfinished_titles:
        unmet_reasons.append('unfinished_plan_steps')
    if blocked_n > 0:
        unmet_reasons.append('blocked_plan_steps')
    if trailing_tool_failed:
        unmet_reasons.append('trailing_tool_failure')
    if rejected_n > 0:
        unmet_reasons.append('unrepaired_artifact_rejection')
    if unrepaired_verified_paths:
        unmet_reasons.append('unrepaired_verification_defects')
    if stale_verified_paths:
        unmet_reasons.append('stale_verification_evidence')
    if unverified_skill_paths:
        unmet_reasons.append('unverified_skill_deliverable')
    if final_prose_incomplete:
        unmet_reasons.append('incomplete_prose_admitted')
    if cap_stop_reason:
        unmet_reasons.append(f'stop_reason:{cap_stop_reason}')
    if turn_status == 'partial':
        unmet_reasons.append('output_truncated')

    # 3. Determine honest terminal task_outcome
    if cancelled:
        task_outcome = 'cancelled'
    elif budget_exhausted:
        task_outcome = 'budget_exhausted'
    elif aborted:
        task_outcome = 'failed'
    elif waiting_clarification or asked_clarification or turn_status == 'waiting_for_clarification':
        task_outcome = 'needs_clarification'
    elif cap_stop_reason == 'stagnation-handoff' or (blocked_n > 0 and pending_n == 0 and in_prog_n == 0):
        task_outcome = 'blocked'
    elif unmet_reasons:
        task_outcome = 'partial'
    else:
        task_outcome = 'completed'

    return {
        'task_outcome': task_outcome,
        'passed': task_outcome == 'completed',
        'plan': plan_summary,
        'artifacts': artifacts_summary,
        'verifications': verifications_summary,
        'unmet_reasons': unmet_reasons,
    }


def _build_completion_gate_nudge(gate: Mapping[str, Any]) -> str:
    """Build a concise self-verification nudge when the agent attempts to conclude with unmet obligations."""
    plan = gate.get('plan') if isinstance(gate.get('plan'), Mapping) else {}
    unfinished = list(plan.get('unfinished_titles') or ())
    reasons = list(gate.get('unmet_reasons') or ())
    verif = gate.get('verifications') if isinstance(gate.get('verifications'), Mapping) else {}
    failed_vpaths = list(verif.get('failed_paths') or ())
    stale_vpaths = list(verif.get('stale_paths') or ())
    unverif_skill_paths = list(verif.get('unverified_skill_paths') or ())
    parts = [
        '[System] Completion Gate Check: You are about to finish, but evidence shows incomplete obligation(s).'
    ]
    if unfinished:
        parts.append('Unfinished plan steps: ' + '; '.join(unfinished[:6]) + '.')
    if 'unrepaired_artifact_rejection' in reasons:
        parts.append('One or more files submitted to `present_files` were rejected and have not yet been fixed and re-published.')
    if 'unrepaired_verification_defects' in reasons:
        parts.append(
            'Blocking verification defects remain unrepaired on: '
            + ', '.join(failed_vpaths[:4])
            + '. Repair the defects and re-run `sandbox_verify_artifact` until `validation_passed: true`.'
        )
    if 'stale_verification_evidence' in reasons:
        parts.append(
            'Deliverable(s) were modified after verification without re-verifying the final digest: '
            + ', '.join(stale_vpaths[:4])
            + '. Re-run `sandbox_verify_artifact` on the final file(s) before publishing.'
        )
    if 'unverified_skill_deliverable' in reasons:
        parts.append(
            'Activated skill deliverable(s) lack a passing `sandbox_verify_artifact` check matching the published digest: '
            + ', '.join(unverif_skill_paths[:4])
            + '. Run `sandbox_verify_artifact` and repair any defects before finishing.'
        )
    if 'trailing_tool_failure' in reasons:
        parts.append('Your last tool execution failed without a subsequent verified recovery.')
    parts.append(
        'Either execute the remaining verification/delivery steps now (and call `present_files` + `update_plan` to mark verified steps `done`), '
        'OR explicitly update `update_plan` to mark any unachievable step `blocked`/`skipped` with an honest explanation before responding.'
    )
    return ' '.join(parts)


def _reconcile_plan_on_clean_completion(
    new_entries: List[Dict[str, Any]],
    latest_plan: Optional[Dict[str, Any]],
    *,
    asked_clarification: bool,
    turn_status: str,
) -> Optional[Dict[str, Any]]:
    """Preserve honest plan step statuses: never fabricate `done` for unverified pending/in_progress steps."""
    # Deliberately returns None so unfinished steps stay honest (`pending`/`in_progress`) unless
    # the agent explicitly verifies and updates them via `update_plan`.
    _ = (new_entries, latest_plan, asked_clarification, turn_status)
    return None


def _collect_presented_signatures(
    entries: Sequence[Mapping[str, Any]],
) -> List[Tuple[str, Optional[int], Optional[str]]]:
    """Collect (path, byte_length, sha256) tuples for files actually published as available by present_files in this turn."""
    req_by_call: Dict[str, List[str]] = {}
    sigs: List[Tuple[str, Optional[int], Optional[str]]] = []
    for entry in entries:
        role = entry.get('role')
        if role == 'assistant':
            for tc in entry.get('tool_calls') or ():
                if isinstance(tc, dict) and tc.get('name') == 'present_files' and tc.get('call_id'):
                    try:
                        p_args = json.loads(tc.get('arguments_json') or '{}')
                    except (ValueError, TypeError):
                        p_args = {}
                    paths: List[str] = []
                    for f_item in (p_args.get('files') or ()) if isinstance(p_args, dict) else ():
                        if isinstance(f_item, dict) and isinstance(f_item.get('path'), str):
                            paths.append(f_item['path'].strip())
                        else:
                            paths.append('')
                    req_by_call[str(tc['call_id'])] = paths
        elif role == 'tool':
            cid = str(entry.get('tool_call_id') or '')
            req_paths = req_by_call.get(cid)
            if not req_paths:
                continue
            try:
                parsed = json.loads(entry.get('content') or '{}')
            except (ValueError, TypeError):
                continue
            res_files = parsed.get('files') if isinstance(parsed, dict) else None
            if not isinstance(res_files, list):
                continue
            for idx, item in enumerate(res_files):
                if (
                    isinstance(item, dict)
                    and item.get('status') == 'available'
                    and idx < len(req_paths)
                    and req_paths[idx]
                ):
                    bl = item.get('byte_length')
                    raw_sha = item.get('sha256')
                    sha = raw_sha.strip().lower() if isinstance(raw_sha, str) and raw_sha.strip() else None
                    sigs.append((req_paths[idx], bl if isinstance(bl, int) and bl >= 0 else None, sha))
    return sigs


def _try_auto_harvest_outputs(
    new_entries: List[Dict[str, Any]],
    *,
    tool_executor: Any,
    model: str,
    turn_id: str,
    execution_id: str,
    ran_sandbox_mutation: bool,
    waiting_clarification: bool = False,
    already_presented_paths: Iterable[Any] = (),
) -> List[Dict[str, Any]]:
    """Auto-publish unpresented files from /mnt/user-data/outputs via governed ArtifactDelivery before CAS commit."""
    if waiting_clarification or not ran_sandbox_mutation or not turn_id or tool_executor is None:
        return []
    harvest_fn = getattr(tool_executor, 'harvest_outputs', None)
    if not callable(harvest_fn):
        return []
    if not new_entries:
        return []
    last_entry = new_entries[-1]
    ends_with_final_assistant = last_entry.get('role') == 'assistant' and not last_entry.get('tool_calls')
    ends_with_tool_result = last_entry.get('role') == 'tool'
    if not ends_with_final_assistant and not ends_with_tool_result:
        return []

    presented_sigs = list(already_presented_paths) or _collect_presented_signatures(new_entries)
    harvest_call_id = f'auto-harvest-{uuid.uuid4().hex[:12]}'
    try:
        harvested = harvest_fn(
            turn_id=turn_id,
            call_id=harvest_call_id,
            execution_id=execution_id,
            already_presented=tuple(presented_sigs),
        )
    except Exception:
        return []
    if not isinstance(harvested, dict):
        return []
    files_req = harvested.get('files_requested')
    res_obj = harvested.get('result')
    if not isinstance(files_req, list) or not files_req or not isinstance(res_obj, dict):
        return []
    files_out = res_obj.get('files')
    if not isinstance(files_out, list):
        return []
    published_items = [
        dict(item, auto_harvested=True)
        for item in files_out
        if isinstance(item, dict) and item.get('delivery_id') and item.get('status') == 'available'
    ]
    if not published_items:
        return []

    args_json = json.dumps({'files': files_req}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    res_json = json.dumps(res_obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    harvest_pair = [
        {
            'role': 'assistant',
            'content': '',
            'tool_call_id': '',
            'tool_calls': [{'call_id': harvest_call_id, 'name': 'present_files', 'arguments_json': args_json}],
            'turn_id': turn_id,
            'model': model,
        },
        {
            'role': 'tool',
            'content': res_json,
            'tool_call_id': harvest_call_id,
            'tool_calls': [],
            'turn_id': turn_id,
        },
    ]
    if ends_with_final_assistant:
        insert_idx = len(new_entries) - 1
        new_entries[insert_idx:insert_idx] = harvest_pair
    else:
        new_entries.extend(harvest_pair)
    return published_items


_CJK_RE = re.compile(r'[\u4e00-\u9fff]')


def _collect_sandbox_file_inventory(
    entries: Sequence[Mapping[str, Any]],
    *,
    tool_executor: Any = None,
    harvested_items: Sequence[Mapping[str, Any]] = (),
) -> Dict[str, List[str]]:
    """Collect deduplicated non-dotfile paths under /mnt/user-data/outputs and /mnt/user-data/workspace."""
    outputs: List[str] = []
    workspace: List[str] = []

    def _add(raw_path: Any) -> None:
        if not isinstance(raw_path, str):
            return
        p = raw_path.strip()
        if not p.startswith('/mnt/user-data/'):
            return
        parts = [seg for seg in p[len('/mnt/user-data/'):].split('/') if seg]
        if len(parts) < 2 or any(seg.startswith('.') for seg in parts[1:]):
            return
        if parts[0] == 'outputs' and p not in outputs and len(outputs) < 20:
            outputs.append(p)
        elif parts[0] == 'workspace' and p not in workspace and len(workspace) < 20:
            workspace.append(p)

    for item in harvested_items:
        if isinstance(item, Mapping):
            status = str(item.get('status') or '').strip().lower()
            if status in ('', 'available', 'published', 'ok'):
                _add(item.get('path'))

    used_live_summary = False
    summary_fn = getattr(tool_executor, 'list_sandbox_summary', None)
    if callable(summary_fn):
        try:
            snap = summary_fn()
            if isinstance(snap, Mapping):
                used_live_summary = True
                for p in snap.get('outputs') or ():
                    _add(p)
                for p in snap.get('workspace') or ():
                    _add(p)
        except Exception:
            pass

    if not used_live_summary:
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            if entry.get('role') == 'tool':
                try:
                    parsed = json.loads(entry.get('content') or '{}')
                except (ValueError, TypeError):
                    continue
                if not isinstance(parsed, dict) or parsed.get('ok') is False:
                    continue
                _add(parsed.get('path'))
                for f_item in parsed.get('files') or ():
                    if isinstance(f_item, dict):
                        f_status = str(f_item.get('status') or '').strip().lower()
                        if f_status in ('', 'available', 'published', 'ok'):
                            _add(f_item.get('path'))
                for list_item in parsed.get('entries') or ():
                    if isinstance(list_item, dict) and not list_item.get('is_dir'):
                        _add(list_item.get('path'))
    return {'outputs': outputs, 'workspace': workspace}


def _build_final_synthesis_prompt(inventory: Mapping[str, Sequence[str]], *, stop_reason: str = '') -> str:
    reason_clause = f' ({stop_reason})' if stop_reason else ''
    outputs = list(inventory.get('outputs') or ())
    workspace = list(inventory.get('workspace') or ())
    parts = [
        f'[System] Tool execution for this turn has ended{reason_clause}. Do NOT call any tools. '
        "Write a concise, helpful final Markdown response in the user's language summarizing "
        'all verified results completed so far, any constraints or unfinished items transparently, '
        'and the exact files currently available.'
    ]
    if outputs:
        parts.append('Files currently in /mnt/user-data/outputs/: ' + ', '.join(outputs))
    if workspace:
        parts.append('Files currently in /mnt/user-data/workspace/: ' + ', '.join(workspace))
    return '\n'.join(parts)


_LENGTH_RECOVERY_NOTE = (
    '[System] Your previous response hit max_tokens (finish_reason=length) before finishing '
    'its tool call, so the truncated call was dropped and NOT executed. '
    'Do NOT retry one huge tool call and do NOT split one file into 4+ fragile `append=True` chunks! '
    'Instead, split cleanly into 2 compact modular files via separate `sandbox_write_file` calls '
    '(e.g., a helper/config module under ~150 lines + a concise main script under ~150 lines), '
    'execute once, run `sandbox_verify_artifact`, and batch `present_files` + `update_plan` together.'
)

_DELIVERY_LOCK_LENGTH_RECOVERY_NOTE = (
    '[System] Your previous response hit max_tokens (finish_reason=length) during the final delivery phase, '
    'so the truncated call was dropped and NOT executed. Editing tools remain locked — do NOT attempt '
    'file edits; immediately run `sandbox_verify_artifact` (if not yet verified), then batch `present_files` '
    'AND `update_plan` (marking all finished steps done, or blocked if unresolvable) together in ONE concise step.'
)


def _build_length_recovery_note(*, force_delivery_phase: bool = False) -> str:
    return _DELIVERY_LOCK_LENGTH_RECOVERY_NOTE if force_delivery_phase else _LENGTH_RECOVERY_NOTE


def _build_urgent_delivery_note(remaining_tool_steps: int, *, force_delivery_phase: bool) -> str:
    return (
        f'[System] URGENT: only {remaining_tool_steps} tool step(s) remain before tools are disabled! '
        + (
            'Editing tools are now locked for clean delivery — immediately run '
            if force_delivery_phase
            else 'Stop editing now — immediately run '
        )
        + 'sandbox_verify_artifact (if not yet verified), then ALWAYS batch present_files AND update_plan '
        '(marking all completed steps done, or blocked if unresolvable) together in ONE step so '
        'completion_gate does not fail with unfinished_plan_steps.'
    )


def _build_concrete_fallback_summary(
    entries: Sequence[Mapping[str, Any]],
    inventory: Mapping[str, Sequence[str]],
    *,
    user_message: str = '',
    stop_reason: str = '',
) -> str:
    """Build a concrete, grounded Markdown summary when a turn ends after tool steps without assistant prose."""
    try:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        _tp = current_telemetry_pipeline()
        _th = current_trace_handle()
        if _tp is not None and _tp.enabled and _th is not None and _th.sampled:
            _now = _th.now_unix_nano()
            _tp.record_span(
                _th,
                name='veronica.loop.fallback_summary',
                stage='loop.fallback_summary',
                observation_type='event',
                start_time_unix_nano=_now,
                end_time_unix_nano=_now,
                status_code='error',
                level='ERROR',
                status_message='fallback_summary',
                anomaly_code='DETERMINISTIC_FALLBACK_SUMMARY_EMITTED',
                anchor_key='loop.fallback_summary',
            )
    except Exception:
        pass
    is_zh = bool(_CJK_RE.search(user_message or ''))
    outputs = list(inventory.get('outputs') or ())
    workspace = list(inventory.get('workspace') or ())
    tool_count = sum(1 for e in entries if isinstance(e, Mapping) and e.get('role') == 'tool')
    last_err = ''
    for e in reversed(entries):
        if isinstance(e, Mapping) and e.get('role') == 'tool':
            try:
                parsed = json.loads(e.get('content') or '{}')
            except (ValueError, TypeError):
                continue
            if isinstance(parsed, dict) and parsed.get('ok') is False and parsed.get('error'):
                last_err = str(parsed.get('error'))[:160]
                break

    reason_map_zh = {
        'step-cap': '达到单轮最大步骤上限',
        'stagnation-handoff': '触发进展保护上限',
        'no-effective-progress': '连续多步未产生新的有效交付进展',
    }
    reason_map_en = {
        'step-cap': 'reached the per-turn step limit',
        'stagnation-handoff': 'reached the progress protection limit',
        'no-effective-progress': 'reached the stagnation limit without new delivery evidence',
    }
    if is_zh:
        reason_txt = reason_map_zh.get(stop_reason, '已完成当前工具步骤但未返回额外正文说明')
        lines = [f'本轮共执行了 {tool_count} 次工具调用，因{reason_txt}而结束；所有已完成的工作与文件均已保留。']
        if outputs:
            lines.append('')
            lines.append('**输出目录文件 (`/mnt/user-data/outputs/`)**')
            for p in outputs:
                fname = p.rsplit('/', 1)[-1]
                lines.append(f'- `{fname}` (`{p}`)')
        if workspace:
            lines.append('')
            lines.append('**工作区文件 (`/mnt/user-data/workspace/`)**')
            for p in workspace:
                fname = p.rsplit('/', 1)[-1]
                lines.append(f'- `{fname}` (`{p}`)')
        if not outputs and not workspace:
            lines.append('')
            lines.append('当前 `outputs/` 与 `workspace/` 目录中尚未检测到新的交付文件。')
        if last_err:
            lines.append('')
            lines.append(f'最近一次工具错误：`{last_err}`')
        lines.append('')
        lines.append('你可以直接查看或下载上述文件；如需在此基础上继续完善，请直接回复下一步要求。')
        return '\n'.join(lines)

    reason_txt = reason_map_en.get(stop_reason, 'tool execution completed without an extra prose summary')
    lines = [
        f'Executed {tool_count} tool call(s) and stopped because {reason_txt}; '
        'all completed work and files have been preserved.'
    ]
    if outputs:
        lines.append('')
        lines.append('**Output Files (`/mnt/user-data/outputs/`)**')
        for p in outputs:
            fname = p.rsplit('/', 1)[-1]
            lines.append(f'- `{fname}` (`{p}`)')
    if workspace:
        lines.append('')
        lines.append('**Workspace Files (`/mnt/user-data/workspace/`)**')
        for p in workspace:
            fname = p.rsplit('/', 1)[-1]
            lines.append(f'- `{fname}` (`{p}`)')
    if not outputs and not workspace:
        lines.append('')
        lines.append('No new deliverable files were detected under `outputs/` or `workspace/` yet.')
    if last_err:
        lines.append('')
        lines.append(f'Last tool error observed: `{last_err}`')
    lines.append('')
    lines.append('You can inspect or download any files listed above, or reply with your next instruction to continue.')
    return '\n'.join(lines)


def _persist_skill_activation_summary(tool_res: Any, args_obj: Any) -> str:
    """Persist a bounded version-pinned summary of an activated skill instead of erasing methodology context."""
    res = tool_res if isinstance(tool_res, Mapping) else {}
    args = args_obj if isinstance(args_obj, Mapping) else {}
    summary_obj: Dict[str, Any] = {
        'ok': bool(res.get('ok', True)),
        'skill': str(res.get('name') or args.get('name') or ''),
        'version': str(res.get('version') or args.get('version') or ''),
        'revision': str(res.get('revision') or '')[:64],
        'guidance': 'Active skill pinned; run sandbox_verify_artifact before present_files or reload full guide via activate_skill if needed.',
    }
    if isinstance(res.get('outputs'), list):
        summary_obj['outputs'] = [str(x)[:64] for x in res['outputs'][:8]]
    guide_txt = str(res.get('guide') or res.get('guidance') or '').strip()
    if guide_txt:
        summary_obj['methodology_excerpt'] = guide_txt[:360]
    return json.dumps(summary_obj, ensure_ascii=False, separators=(',', ':'))


_SLIMMABLE_EMPTY_TOOL_KEYS = frozenset((
    'stderr',
    'error',
    'result',
    'preview_images',
    'checks_skipped',
    'context_id',
    'note',
))
_SLIMMABLE_FALSE_TOOL_KEYS = frozenset((
    'truncated',
    'timed_out',
    'kernel_restarted',
    'source_truncated',
))


def _slim_tool_json_for_model(name: str, raw: str) -> str:
    """Strip zero-information null/empty/false-default boilerplate from model-facing tool JSON.

    Strictly preserves all governance, completion-gate, sha256/file_version, defect, and error fields.
    """
    if (
        not isinstance(raw, str)
        or not raw.startswith('{')
        or name not in (
            'sandbox_exec',
            'sandbox_python',
            'sandbox_write_file',
            'sandbox_str_replace',
            'sandbox_read_file',
            'sandbox_list_files',
            'sandbox_glob',
            'sandbox_grep',
            'sandbox_verify_artifact',
        )
    ):
        return raw
    try:
        doc = json.loads(raw)
    except Exception:
        return raw
    if type(doc) is not dict:
        return raw
    slimmed: Dict[str, Any] = {}
    raw_dc = doc.get('defect_count')
    is_clean_verify = (
        name == 'sandbox_verify_artifact'
        and doc.get('ok') is True
        and doc.get('validation_passed') is True
        and (raw_dc is None or (type(raw_dc) is int and raw_dc == 0))
    )
    for k, v in doc.items():
        if k in _SLIMMABLE_EMPTY_TOOL_KEYS and (v is None or v == '' or v == []):
            continue
        if k in _SLIMMABLE_FALSE_TOOL_KEYS and v is False:
            continue
        if is_clean_verify and k in ('defects', 'warning_defect_count') and (v == [] or (type(v) is int and v == 0)):
            continue
        slimmed[k] = v
    if len(slimmed) == len(doc):
        return raw
    return json.dumps(slimmed, ensure_ascii=False, separators=(',', ':'))


def _build_token_usage_summary(
    prompt_tokens: int,
    cached_prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
) -> Dict[str, Any]:
    """Build observability token usage summary (never used for billing or BP03 budget enforcement)."""
    uncached = max(0, prompt_tokens - cached_prompt_tokens)
    # Indicative observability estimate using a 0.1x cached-input heuristic (not a billing formula).
    est_effective_input = uncached + round(0.1 * cached_prompt_tokens)
    return {
        'prompt_tokens': prompt_tokens,
        'cached_prompt_tokens': cached_prompt_tokens,
        'uncached_prompt_tokens': uncached,
        'estimated_effective_input_tokens': est_effective_input,
        'completion_tokens': completion_tokens,
        'total_tokens': total_tokens,
        'cache_hit_ratio': (
            round(cached_prompt_tokens / prompt_tokens, 4)
            if prompt_tokens > 0
            else 0.0
        ),
    }


def _model_tool_output(name, raw):
    # Publication receipts and structured verification reports are already bounded;
    # never slice mid-JSON and drop defects or rejected file statuses.
    slim_raw = _slim_tool_json_for_model(name, raw)
    if name in ('present_files', 'update_plan', 'sandbox_view_image', 'sandbox_verify_artifact'):
        out = slim_raw
    else:
        out = project_tool_result_for_model(slim_raw, max_chars=DEFAULT_TOOL_RESULT_MAX_CHARS)
    try:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        _tp = current_telemetry_pipeline()
        _th = current_trace_handle()
        if _tp is not None and _tp.enabled and _th is not None and _th.sampled:
            raw_b = len(raw.encode('utf-8')) if isinstance(raw, str) else 0
            slim_b = len(slim_raw.encode('utf-8')) if isinstance(slim_raw, str) else 0
            proj_b = len(out.encode('utf-8')) if isinstance(out, str) else 0
            src_trunc = False
            ref_present = False
            if isinstance(raw, str) and raw.startswith('{'):
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, dict):
                        src_trunc = bool(parsed.get('source_truncated', False))
                        ref_present = bool(parsed.get('result_ref'))
                except Exception:
                    pass
            # Only treat actual content slicing (`proj_b < slim_b`) or source truncation as truncation;
            # lossless boilerplate slimming (`slim_b < raw_b` with `proj_b == slim_b`) is NOT destructive!
            actual_trunc = proj_b < slim_b
            if actual_trunc or src_trunc:
                destructive = bool((actual_trunc and not ref_present) or src_trunc)
                _now = _th.now_unix_nano()
                _tp.record_span(
                    _th,
                    name='veronica.tool.projection',
                    stage='tool.projection',
                    start_time_unix_nano=_now,
                    end_time_unix_nano=_now,
                    status_code='error' if destructive else 'ok',
                    level='ERROR' if destructive else 'WARNING',
                    status_message='tool_truncated',
                    anomaly_code='TOOL_OUTPUT_DESTRUCTIVELY_TRUNCATED' if destructive else '',
                    anchor_key='tool.inline_ref' if destructive else 'tool.projection',
                    attrs={
                        'veronica.tool_name': str(name),
                        'veronica.tool_proj.raw_utf8_bytes': raw_b,
                        'veronica.tool_proj.slimmed_utf8_bytes': slim_b,
                        'veronica.tool_proj.projected_utf8_bytes': proj_b,
                        'veronica.tool_proj.result_ref_present': ref_present,
                        'veronica.tool_proj.source_truncated': src_trunc,
                        'veronica.tool_proj.destructive_truncation': destructive,
                    },
                )
    except Exception:
        pass
    return out


def _classify_tool_source_for_telemetry(executor: Any, tool_name: str) -> Tuple[str, str, str]:
    """Resolve `(source_kind, mcp_server_id, mcp_remote_name)` from runtime binding or fallback."""
    try:
        classify_fn = getattr(executor, 'classify_tool_source', None)
        if callable(classify_fn):
            res = classify_fn(str(tool_name))
            if isinstance(res, tuple) and len(res) == 3:
                src = str(res[0] or 'unknown')
                sid = str(res[1] or '')
                rname = str(res[2] or '')
                return src, sid, rname
    except Exception:
        pass
    try:
        from veronica.adapters.mcp_client_boundary import parse_qualified_mcp_tool_name
        from veronica.telemetry.model import BUILTIN_TOOL_NAMES

        parsed_mcp = parse_qualified_mcp_tool_name(str(tool_name))
        if parsed_mcp is not None:
            return 'external_mcp', parsed_mcp[0], parsed_mcp[1]
        if str(tool_name) in BUILTIN_TOOL_NAMES:
            return 'builtin', '', ''
        return 'module', '', ''
    except Exception:
        return 'unknown', '', ''


def _annotate_tool_result_telemetry(tool_name: str, res: Any, span_attrs: Dict[str, Any]) -> None:
    """Fail-open post-execution telemetry annotation for `veronica.tool.exec` spans."""
    try:
        if not isinstance(res, dict):
            span_attrs['veronica.tool_ok'] = False
            span_attrs['_span_status_code'] = 'error'
            span_attrs['_span_level'] = 'ERROR'
            span_attrs['_span_status_message'] = 'validation_error'
            span_attrs['_span_anomaly_code'] = 'TOOL_EXEC_FAILED'
            return
        tool_ok = bool(res.get('ok', True))
        span_attrs['veronica.tool_ok'] = tool_ok
        if not tool_ok:
            span_attrs['_span_status_code'] = 'error'
            span_attrs['_span_level'] = 'ERROR'
            span_attrs['_span_status_message'] = str(res.get('error') or 'tool_failed')
            span_attrs['_span_anomaly_code'] = 'TOOL_EXEC_FAILED'
            return
        if tool_name == 'sandbox_verify_artifact':
            raw_vs = res.get('verification_status')
            v_status = str(raw_vs).strip().lower() if isinstance(raw_vs, str) and raw_vs.strip() else 'unknown'
            span_attrs['veronica.verifier.status'] = v_status
            blk = res.get('blocking_defect_count')
            warn_c = res.get('warning_defect_count')
            if type(blk) is int and blk >= 0:
                span_attrs['veronica.verifier.blocking_defect_count'] = blk
            if type(warn_c) is int and warn_c >= 0:
                span_attrs['veronica.verifier.warning_defect_count'] = warn_c
            if (type(blk) is int and blk > 0) or v_status == 'failed':
                span_attrs['_span_level'] = 'WARNING'
                span_attrs['_span_anomaly_code'] = 'VERIFICATION_BLOCKING_DEFECTS'
    except Exception:
        pass


def _record_tool_pre_exec_failure_telemetry(
    tool_name: str,
    exc_or_code: Any,
    *,
    parallel_batch_size: Optional[int] = None,
    executor: Any = None,
) -> None:
    """Record a single fail-open event span when a tool is rejected BEFORE `_execute_tool` runs."""
    try:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        _tp = current_telemetry_pipeline()
        _th = current_trace_handle()
        if _tp is None or not getattr(_tp, 'enabled', False) or _th is None or not getattr(_th, 'sampled', False):
            return
        src_kind, mcp_sid, mcp_remote = _classify_tool_source_for_telemetry(executor, str(tool_name))
        attrs: Dict[str, Any] = {
            'veronica.tool_name': str(tool_name),
            'veronica.tool.source': src_kind,
            'veronica.tool_ok': False,
        }
        if mcp_sid:
            attrs['veronica.mcp.server_id'] = mcp_sid
        if mcp_remote:
            attrs['veronica.mcp.remote_tool_name'] = mcp_remote
        if type(parallel_batch_size) is int and parallel_batch_size >= 1:
            attrs['veronica.parallel_batch_size'] = parallel_batch_size
        msg = (
            classify_run_error_code(exc_or_code)
            if isinstance(exc_or_code, BaseException)
            else str(exc_or_code or 'tool_failed')
        )
        now_ns = _th.now_unix_nano()
        _tp.record_span(
            _th,
            name='veronica.tool.exec',
            stage='tool.exec',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error',
            level='ERROR',
            status_message=msg,
            anomaly_code='TOOL_EXEC_FAILED',
            anchor_key='tool.exec',
            attrs=attrs,
        )
    except Exception:
        pass


def _record_undeclared_tool_guard_telemetry(tool_name: str) -> None:
    """Record a single fail-open `veronica.loop.guard` block event for undeclared tool calls."""
    try:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        _tp = current_telemetry_pipeline()
        _th = current_trace_handle()
        if _tp is None or not getattr(_tp, 'enabled', False) or _th is None or not getattr(_th, 'sampled', False):
            return
        now_ns = _th.now_unix_nano()
        _tp.record_span(
            _th,
            name='veronica.loop.guard',
            stage='loop.guard',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error',
            level='ERROR',
            status_message='tool_blocked',
            anomaly_code='LOOP_BLOCKED',
            anchor_key='loop.guard',
            attrs={
                'veronica.guard.action': 'block',
                'veronica.guard.reason': 'tool_not_declared',
                'veronica.tool_name': str(tool_name),
            },
        )
    except Exception:
        pass


def _record_tool_serialization_failure_telemetry(tool_name: str, tool_res: Any) -> None:
    """Record post-execution strict-serialization failure ONLY when `veronica.tool.exec` succeeded.

    Mutually exclusive with `veronica.tool.exec` failure so payloads such as
    `{"ok": false, "value": NaN}` never double-count `TOOL_EXEC_FAILED`.
    """
    try:
        if not isinstance(tool_res, dict) or not bool(tool_res.get('ok', True)):
            return
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        _tp = current_telemetry_pipeline()
        _th = current_trace_handle()
        if _tp is None or not getattr(_tp, 'enabled', False) or _th is None or not getattr(_th, 'sampled', False):
            return
        now_ns = _th.now_unix_nano()
        _tp.record_span(
            _th,
            name='veronica.tool.projection',
            stage='tool.projection',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error',
            level='ERROR',
            status_message='validation_error',
            anomaly_code='TOOL_EXEC_FAILED',
            anchor_key='tool.projection',
            attrs={'veronica.tool_name': str(tool_name)},
        )
    except Exception:
        pass


def _execute_tool(
    executor,
    tc,
    args,
    turn_id,
    execution_id,
    *,
    parent_run=None,
    cancel=None,
    verify=None,
    parallel_batch_size: Optional[int] = None,
):
    def _invoke():
        if cancel is not None and cancel.is_set():
            raise PermissionError('agent-turn-cancelled')
        call_kwargs: Dict[str, Any] = {}
        if tc.name == 'spawn_subagent' and _accepts_kwarg(executor, 'parent_run'):
            call_kwargs = {
                'tool_call_id': tc.call_id,
                'turn_id': turn_id,
                'parent_run': parent_run,
                'cancel': cancel,
                'verify': verify,
            }
        elif tc.name == 'present_files' and _accepts_kwarg(executor, 'execution_id'):
            call_kwargs = {'tool_call_id': tc.call_id, 'turn_id': turn_id, 'execution_id': execution_id}
        elif tc.name == 'present_files' and _accepts_kwarg(executor, 'turn_id'):
            call_kwargs = {'tool_call_id': tc.call_id, 'turn_id': turn_id}
        elif tc.name in ('sandbox_write_file', 'sandbox_str_replace', 'present_files') and _accepts_kwarg(executor, 'tool_call_id'):
            call_kwargs = {'tool_call_id': tc.call_id}
        # Final cancellation check immediately before invoking executor (after any __signature__ inspection).
        if cancel is not None and cancel.is_set():
            raise PermissionError('agent-turn-cancelled')
        return executor(tc.name, args, **call_kwargs)

    _tp = None
    _th = None
    _should_trace = False
    _init_attrs: Dict[str, Any] = {}
    _safe_tool_name = ''
    try:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle
        from veronica.telemetry.pipeline import safe_span_scope

        _tp = current_telemetry_pipeline()
        _th = current_trace_handle()
        _should_trace = bool(
            _tp is not None
            and getattr(_tp, 'enabled', False)
            and _th is not None
            and getattr(_th, 'sampled', False)
        )
        if _should_trace:
            _safe_tool_name = str(tc.name)
            src_kind, mcp_sid, mcp_remote = _classify_tool_source_for_telemetry(executor, _safe_tool_name)
            _init_attrs = {
                'veronica.tool_name': _safe_tool_name,
                'veronica.tool.source': src_kind,
            }
            if mcp_sid:
                _init_attrs['veronica.mcp.server_id'] = mcp_sid
            if mcp_remote:
                _init_attrs['veronica.mcp.remote_tool_name'] = mcp_remote
            if type(parallel_batch_size) is int and parallel_batch_size >= 1:
                _init_attrs['veronica.parallel_batch_size'] = parallel_batch_size
    except Exception:
        _should_trace = False
    if not _should_trace:
        return _invoke()
    with safe_span_scope(
        _tp,
        _th,
        name='veronica.tool.exec',
        stage='tool.exec',
        anchor_key='tool.exec',
        attrs=_init_attrs,
    ) as (_child_h, span_attrs):
        res = _invoke()
        try:
            _annotate_tool_result_telemetry(_safe_tool_name, res, span_attrs)
        except Exception:
            pass
        return res


def _serialize_tool_result_strict(tool_res: Dict[str, Any]) -> Tuple[str, str]:
    """Serialize a tool result strictly (rejecting NaN/Infinity and unserializable objects).

    Returns `(canonical_json, canonical_digest)`. Preserves `TypeError` for non-JSON types
    and raises `ValueError` for non-finite floats / other serialization errors, while setting
    the message to `'tool-result-serialization-error'` so every path normalizes cleanly via
    `classify_run_error_code()`.
    """
    try:
        res_json = json.dumps(
            tool_res,
            sort_keys=True,
            separators=(',', ':'),
            ensure_ascii=False,
            allow_nan=False,
        )
        res_digest = _canonical_digest(tool_res)
    except TypeError as exc:
        raise TypeError('tool-result-serialization-error') from exc
    except Exception as exc:
        raise ValueError('tool-result-serialization-error') from exc
    return res_json, res_digest


def _bound_tool_result_preview(tool_res: dict, max_chars: int = 4096) -> Any:
    raw = json.dumps(tool_res, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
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
        out_meta = {k: v for k, v in args_obj.items() if k in ('path', 'append', 'expected_size', 'base_version')}
        if isinstance(args_obj.get('edits'), list):
            out_meta['edit_count'] = len(args_obj['edits'])
        return out_meta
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
    if tool_name in ('sandbox_write_file', 'sandbox_read_file', 'sandbox_list_files', 'sandbox_verify_artifact'):
        path = str(args_obj.get('path') or '').strip()
        meta: Dict[str, Any] = {'path': path[:260]} if path else {}
        if tool_name == 'sandbox_verify_artifact' and 'render_check' in args_obj:
            meta['render_check'] = bool(args_obj.get('render_check'))
        return meta
    if tool_name == 'sandbox_glob':
        pat = str(args_obj.get('pattern') or '').strip()
        path = str(args_obj.get('path') or '').strip()
        meta = {}
        if pat:
            meta['pattern'] = pat[:180]
        if path:
            meta['path'] = path[:260]
        return meta
    if tool_name == 'sandbox_grep':
        q = _redact_secret_patterns(str(args_obj.get('query') or '').strip())
        path = str(args_obj.get('path') or '').strip()
        meta = {}
        if q:
            meta['query'] = q[:180]
        if path:
            meta['path'] = path[:260]
        return meta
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
        temperature: Optional[float] = 0.0,
        reasoning_effort: str = '',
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
        cancel_event: Optional[threading.Event] = None,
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
        has_explicit_allowed = allowed_tools is not None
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
        total_prompt_tokens_in_loop = 0
        total_cached_prompt_tokens_in_loop = 0
        total_completion_tokens_in_loop = 0
        guard = ToolExecutionGuard(initial_plan=active_plan_getter() if callable(active_plan_getter) else None)
        calibration_ratio = 1.0
        last_prompt_tokens: Optional[int] = None
        compaction_rev = max(0, int(initial_compaction_rev))
        soft_landing_nudged_limit = 0
        urgent_landing_nudged_limit = 0
        length_recoveries = 0
        completion_gate_nudges = 0
        undeclared_tool_recoveries = 0
        cap_stop_reason = ''
        last_turn: Optional[dict] = None
        last_step_tools: Tuple[LlmToolDefinition, ...] = tools
        user_msg_hint = ''
        for orig_m in reversed(messages):
            if orig_m.role == 'user' and orig_m.content:
                user_msg_hint = orig_m.content
                break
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

            cur_step_limit = guard.step_limit(max_steps)
            is_final_wrapup = max_steps >= 4 and step_idx == cur_step_limit and step_idx > 1
            remaining_tool_steps = cur_step_limit - step_idx
            soft_window = 5 if cur_step_limit >= 24 else 3
            is_delivery_nudge = (
                not guard.handoff_required
                and not is_final_wrapup
                and soft_landing_nudged_limit != cur_step_limit
                and max_steps >= 6
                and step_idx > 1
                and 1 <= remaining_tool_steps <= soft_window
            )
            is_urgent_nudge = (
                not guard.handoff_required
                and not is_final_wrapup
                and not is_delivery_nudge
                and urgent_landing_nudged_limit != cur_step_limit
                and cur_step_limit >= 24
                and step_idx > 1
                and 1 <= remaining_tool_steps <= 3
            )
            delivery_tools = tuple(t for t in cur_tools if t.name in _DELIVERY_FINALIZATION_TOOL_NAMES)
            has_sandbox_mut = any(
                inv.get('tool_name') in _SANDBOX_MUTATING_TOOL_NAMES and not inv.get('rejected_undeclared')
                for inv in tool_invocations
            )
            force_delivery_phase = (
                not guard.handoff_required
                and not is_final_wrapup
                and cur_step_limit >= 24
                and 1 <= remaining_tool_steps <= 3
                and bool(delivery_tools)
                and any(t.name == 'present_files' for t in delivery_tools)
                and has_sandbox_mut
                and not _has_accepted_present_files_in_invocations(tool_invocations)
            )
            step_tools = (
                ()
                if guard.handoff_required or is_final_wrapup
                else (delivery_tools if force_delivery_phase else cur_tools)
            )
            step_declared_names = frozenset(t.name for t in step_tools)
            last_step_tools = step_tools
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
                    '[System] Final execution step reached for this turn. Do NOT call any more tools. '
                    'Provide a clear, complete final response summarizing all verified results, findings, '
                    'and output files created under /mnt/user-data/outputs/.'
                )
                if history and history[-1].role == 'user':
                    history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{wrapup_note}')
                else:
                    history.append(LlmMessage(role='user', content=wrapup_note))
            overflow_recoveries = 0
            step_internal_reasoning: List[Tuple[str, ...]] = []
            while True:
                step_internal_reasoning.clear()
                est_before_call = estimate_history_tokens(history) + estimate_tool_schema_tokens(step_tools)
                req = LlmCompletionRequest(
                    model=model,
                    messages=tuple(history),
                    max_tokens=max_tokens,
                    temperature=temperature,
                    tenant_id=caller_tenant_id,
                    work_order_id=work_order_id,
                    tools=step_tools,
                    reasoning_effort=reasoning_effort,
                    prompt_cache_key=_session_id[:128] if _session_id else '',
                )
                try:
                    turn = self.execute_turn(
                        caller_tenant_id=caller_tenant_id,
                        caller_principal_id=caller_principal_id,
                        grant_id=grant_id,
                        work_order_id=work_order_id,
                        request=req,
                        output_window=resolve_model_context_window(model, context_window),
                        _internal_reasoning_out=step_internal_reasoning,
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
            step_pt = int(usage_obj.get('prompt_tokens') or 0)
            step_cpt = int(usage_obj.get('cached_prompt_tokens') or 0)
            step_ct = int(usage_obj.get('completion_tokens') or 0)
            step_tt = int(usage_obj.get('total_tokens') or 0)
            steps_out.append({
                'step': step_idx,
                'turn_id': turn['turn_id'],
                'receipt_digest': turn['receipt_digest'],
                'usage_entry_digest': turn['usage_entry_digest'],
                'prompt_tokens': step_pt,
                'cached_prompt_tokens': step_cpt,
                'completion_tokens': step_ct,
                'total_tokens': step_tt,
            })
            total_tokens_in_loop += step_tt
            total_prompt_tokens_in_loop += step_pt
            total_cached_prompt_tokens_in_loop += step_cpt
            total_completion_tokens_in_loop += step_ct

            last_turn = turn
            raw_tcs = turn['response'].get('tool_calls') or []
            if (
                str(turn['response'].get('finish_reason') or '') == 'length'
                and not raw_tcs
                and bool(step_tools)
                and not guard.handoff_required
                and step_idx < guard.step_limit(max_steps)
                and length_recoveries < 2
            ):
                length_recoveries += 1
                recovery_note = _build_length_recovery_note(force_delivery_phase=force_delivery_phase)
                if history and history[-1].role == 'user':
                    history[-1] = LlmMessage(role='user', content=f'{history[-1].content}\n\n{recovery_note}')
                else:
                    history.append(LlmMessage(role='user', content=recovery_note))
                last_prompt_tokens = None
                continue
            waiting = _clarification(turn, raw_tcs, step_declared_names, cur_allowed_set)
            if waiting:
                waiting_calls = raw_tcs
                turn, raw_tcs = waiting, []
            if not raw_tcs:
                if (
                    not waiting
                    and tool_invocations
                    and bool(step_tools)
                    and not guard.handoff_required
                    and not is_final_wrapup
                    and step_idx < cur_step_limit
                    and completion_gate_nudges < 1
                ):
                    probe_entries = [
                        {
                            'role': msg.role,
                            'content': msg.content,
                            'tool_call_id': msg.tool_call_id,
                            'tool_calls': [tc.to_dict() for tc in msg.tool_calls],
                        }
                        for msg in generated_messages
                    ]
                    if str(turn['response'].get('content') or '').strip():
                        probe_entries.append({
                            'role': 'assistant',
                            'content': turn['response'].get('content', ''),
                            'tool_call_id': '',
                            'tool_calls': [],
                        })
                    pre_gate = evaluate_completion_gate(
                        probe_entries,
                        active_plan_getter() if callable(active_plan_getter) else None,
                        asked_clarification=False,
                        waiting_clarification=False,
                        turn_status=str(turn.get('status') or 'completed'),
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
                        draft_text = str(turn['response'].get('content') or '').strip()
                        if draft_text:
                            history.append(LlmMessage(role='assistant', content=draft_text))
                        history.append(LlmMessage(role='user', content=_build_completion_gate_nudge(pre_gate)))
                        last_prompt_tokens = None
                        _emit_observer(event_observer, {
                            'kind': 'completion.gate.nudge',
                            'step': step_idx,
                            'unmet_reasons': pre_gate['unmet_reasons'],
                            'unfinished_steps': pre_gate['plan']['unfinished_titles'],
                        })
                        continue
                if not waiting and tool_invocations and not str(turn['response'].get('content') or '').strip():
                    cap_stop_reason = 'stagnation-handoff' if guard.handoff_required else ('step-cap' if is_final_wrapup else '')
                    break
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
                    'token_usage_summary': _build_token_usage_summary(
                        total_prompt_tokens_in_loop,
                        total_cached_prompt_tokens_in_loop,
                        total_completion_tokens_in_loop,
                        total_tokens_in_loop,
                    ),
                    'remaining_budget_tokens': turn['remaining_budget_tokens'],
                    'context_budget': final_budget.to_dict(),
                }
                if isinstance(turn.get('budget_telemetry'), dict):
                    loop_body['budget_telemetry'] = turn['budget_telemetry']
                if waiting:
                    loop_body['clarification'] = waiting['clarification']
                    loop_body['pending_clarification'] = {
                        'request_id': str(waiting.get('clarification_request_id') or ''),
                        'work_order_id': str(waiting.get('work_order_id') or work_order_id),
                        'turn_id': str(waiting.get('turn_id') or ''),
                        'questions': waiting['clarification'],
                    }
                return dict(loop_body, loop_receipt_digest=_canonical_digest(loop_body))

            # Clear stale prompt_tokens as soon as new assistant/tool messages are about to be appended
            last_prompt_tokens = None

            if guard.handoff_required or step_idx >= guard.step_limit(max_steps):
                if tool_invocations and max_steps >= 4:
                    cap_stop_reason = 'stagnation-handoff' if guard.handoff_required else 'step-cap'
                    break
                raise ValueError('agent-tool-loop-max-steps-exceeded')

            parsed_tcs = tuple(
                LlmToolCall(
                    call_id=tc['call_id'],
                    name=tc['name'],
                    arguments_json=tc['arguments_json'],
                )
                for tc in raw_tcs
            )
            cur_permitted_names = step_declared_names & cur_allowed_set
            seen_call_ids: set = set()
            validated_calls: list = []
            undeclared_calls: set[str] = set()
            locked_delivery_calls: set[str] = set()
            for tc in parsed_tcs:
                if tc.call_id in seen_call_ids:
                    raise ValueError(f'agent-tool-call-duplicate-id:{tc.call_id}')
                seen_call_ids.add(tc.call_id)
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
                        and max_steps >= 2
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
                    validated_calls.append((tc, {'_requested_tool': tc.name[:128]}, raw_arg_digest))
                    continue
                args_obj = strict_parse_json_object(tc.arguments_json)
                validated_calls.append((tc, args_obj, _canonical_digest(args_obj)))

            step_compat = self.resolve_compat(model)
            receipt_fn = getattr(self._provider, 'last_execution_receipt', None)
            exec_receipt = receipt_fn() if callable(receipt_fn) else None
            exec_compat_dict = exec_receipt.get('executed_compat') if isinstance(exec_receipt, dict) else None
            replay_mode = (
                str(exec_compat_dict.get('reasoning_replay'))
                if isinstance(exec_compat_dict, dict) and exec_compat_dict.get('reasoning_replay')
                else step_compat.reasoning_replay
            )
            if step_internal_reasoning:
                r_entry = step_internal_reasoning[-1]
                r_text = r_entry[0]
                r_prov = r_entry[1]
                r_model = r_entry[2]
                r_opaque = r_entry[3] if len(r_entry) > 3 else ''
            else:
                r_text, r_prov, r_model, r_opaque = '', '', '', ''
            allow_replay = replay_mode in ('same_turn', 'required_for_tool_continuation')
            keep_sync_reasoning = r_text if allow_replay else ''
            keep_sync_opaque = r_opaque if allow_replay else ''
            has_replayed_reasoning = bool(keep_sync_reasoning or keep_sync_opaque)
            assistant_tc_history_msg = LlmMessage(
                role='assistant',
                content=turn['response']['content'],
                tool_calls=parsed_tcs,
                reasoning_content=keep_sync_reasoning,
                reasoning_provider_id=r_prov if has_replayed_reasoning else '',
                reasoning_model_id=r_model if has_replayed_reasoning else '',
                reasoning_opaque=keep_sync_opaque,
            )
            # Persisted generated_messages NEVER includes internal reasoning_content (BP03R2).
            assistant_tc_persisted_msg = LlmMessage(
                role='assistant',
                content=turn['response']['content'],
                tool_calls=parsed_tcs,
            )
            history.append(assistant_tc_history_msg)
            if _trace is not None:
                _trace.pending(history, len(generated_messages) + 1)
            generated_messages.append(assistant_tc_persisted_msg)
            generated_turns.append(turn['turn_id'])

            has_claim_port = isinstance(self._store, AgentToolCallClaimPort)
            turn_id_for_claims = turn['turn_id']
            exec_id_for_claims = turn.get('execution_id') or turn_id_for_claims
            step_guard_warnings: List[str] = []

            def _complete_claim_safe(call_id_k: str, status_k: str, res_json_k: str = '', err_k: str = '') -> bool:
                if not has_claim_port:
                    return True
                for attempt in range(3):
                    try:
                        self._store.complete_tool_call_execution(
                            tenant_id=self._tenant_id,
                            turn_id=turn_id_for_claims,
                            tool_call_id=call_id_k,
                            execution_id=exec_id_for_claims,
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
                validated_calls,
                is_readonly_fn=getattr(tool_executor, 'is_readonly_deferred_tool', None),
                excluded_call_ids=undeclared_calls,
            ):
                if guard.handoff_required:
                    for tc, _, _ in call_batch:
                        skipped = LlmMessage(role='tool', content='{"ok":false,"error":"skipped-for-verification"}',
                                             tool_call_id=tc.call_id)
                        history.append(skipped)
                        if _trace is not None:
                            _trace.pending(history, len(generated_messages) + 1)
                        generated_messages.append(skipped)
                        generated_turns.append(turn_id_for_claims)
                    continue
                if len(call_batch) > 1:
                    # Pre-flight governance checks + claims sequentially before spawning read-only workers.
                    if cancel_event is not None and cancel_event.is_set():
                        raise PermissionError('agent-turn-cancelled')
                    current_grant = self._store.get_grant(grant_id)
                    if current_grant is None or current_grant['state'] != 'active':
                        raise PermissionError('agent-grant-revoked')
                    if bool(current_grant.get('budget_frozen', False)):
                        raise PermissionError('agent-grant-budget-frozen-pending-reconciliation')
                    if callable(_session_verify_fn) and not _session_verify_fn():
                        raise ValueError('agent-session-cas-conflict')
                    unfinalized_claims: Dict[str, Tuple[Optional[Dict[str, Any]], Optional[BaseException]]] = {}
                    observed_calls: set[str] = set()
                    preflight_aborted = False
                    batch_exc_propagating = False
                    try:
                        try:
                            for tc, args_obj, args_digest in call_batch:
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
                                    unfinalized_claims[tc.call_id] = (None, None)
                        except BaseException:
                            preflight_aborted = True
                            raise

                        for tc, args_obj, _ in call_batch:
                            _emit_observer(event_observer, {
                                'kind': 'tool.started',
                                'step': step_idx,
                                'turn_id': turn_id_for_claims,
                                'call_id': tc.call_id,
                                'tool_name': tc.name,
                                'args': _sanitize_tool_args_for_telemetry(tc.name, args_obj),
                                'parallel_batch_size': len(call_batch),
                            })

                        batch_outcomes: List[Tuple[Optional[Dict[str, Any]], Optional[BaseException]]] = [(None, None)] * len(call_batch)
                        task_gates: List[Tuple[threading.Event, List[bool]]] = [
                            (threading.Event(), [False]) for _ in call_batch
                        ]

                        def _run_ro(idx_k: int, tc_k: LlmToolCall, args_k: Dict[str, Any]) -> Tuple[int, Optional[Dict[str, Any]], Optional[BaseException]]:
                            gate_ev, gate_allowed = task_gates[idx_k]
                            gate_ev.wait()
                            if not gate_allowed[0]:
                                return idx_k, None, None
                            exec_entered = False
                            try:
                                if cancel_event is not None and cancel_event.is_set():
                                    raise PermissionError('agent-turn-cancelled')
                                w_grant = self._store.get_grant(grant_id)
                                if w_grant is None or w_grant['state'] != 'active' or bool(w_grant.get('budget_frozen', False)):
                                    raise PermissionError('agent-grant-revoked')
                                if callable(_session_verify_fn) and not _session_verify_fn():
                                    raise ValueError('agent-session-cas-conflict')
                                if cancel_event is not None and cancel_event.is_set():
                                    raise PermissionError('agent-turn-cancelled')
                                exec_entered = True
                                res_k = _execute_tool(
                                    tool_executor, tc_k, args_k, turn_id_for_claims, exec_id_for_claims,
                                    cancel=cancel_event, verify=_session_verify_fn,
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
                                    gate_ev, gate_allowed = task_gates[idx_k]
                                    fut = pool.submit(contextvars.copy_context().run, _run_ro, idx_k, tc_k, args_k)
                                    submitted_futs.append((idx_k, fut))
                                    submitted_indices.add(idx_k)
                                    gate_allowed[0] = True
                                    gate_ev.set()
                            except BaseException as s_exc:
                                submit_exc = s_exc
                            finally:
                                for idx_g, (gate_ev, gate_allowed) in enumerate(task_gates):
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
                                        batch_outcomes[r_idx] = (res_k, exc_k)
                                        tc_done = call_batch[r_idx][0]
                                        if tc_done.call_id in unfinalized_claims:
                                            unfinalized_claims[tc_done.call_id] = (res_k, exc_k)

                        # Strict JSON serializability (allow_nan=False) BEFORE finalizing claims!
                        serialized_batch: List[Tuple[Optional[str], Optional[str]]] = [(None, None)] * len(call_batch)
                        for idx_k, ((tc, _, _), (res_k, exc_k)) in enumerate(zip(call_batch, batch_outcomes, strict=True)):
                            if exc_k is None and res_k is not None:
                                try:
                                    r_json, r_dig = _serialize_tool_result_strict(res_k)
                                    serialized_batch[idx_k] = (r_json, r_dig)
                                except (TypeError, ValueError) as ser_err:
                                    _record_tool_serialization_failure_telemetry(tc.name, res_k)
                                    batch_outcomes[idx_k] = (None, ser_err)
                                    if tc.call_id in unfinalized_claims:
                                        unfinalized_claims[tc.call_id] = (None, ser_err)

                        # Emit idempotent observer receipts AND finalize ALL executed claims
                        # BEFORE raising submit_exc / first_exc or checking post-batch CAS!
                        first_exc: Optional[BaseException] = None
                        for idx_k, ((tc, args_obj, _), (res_k, exc_k)) in enumerate(zip(call_batch, batch_outcomes, strict=True)):
                            if idx_k not in submitted_indices:
                                if tc.call_id in unfinalized_claims:
                                    if _complete_claim_safe(tc.call_id, 'cancelled', err_k='parallel-submit-aborted'):
                                        unfinalized_claims.pop(tc.call_id, None)
                                continue
                            if exc_k is not None:
                                err_code_k = classify_run_error_code(exc_k)
                                if tc.call_id not in observed_calls:
                                    observed_calls.add(tc.call_id)
                                    _emit_observer(event_observer, {
                                        'kind': 'tool.failed',
                                        'step': step_idx,
                                        'turn_id': turn_id_for_claims,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'error': err_code_k,
                                    })
                                if tc.call_id in unfinalized_claims:
                                    if _complete_claim_safe(tc.call_id, 'failed', err_k=err_code_k):
                                        unfinalized_claims.pop(tc.call_id, None)
                                if first_exc is None:
                                    first_exc = exc_k
                            elif res_k is not None:
                                res_json_ok, res_dig_ok = serialized_batch[idx_k]
                                assert res_json_ok is not None and res_dig_ok is not None
                                if tc.call_id in unfinalized_claims:
                                    if _complete_claim_safe(tc.call_id, 'completed', res_json_k=res_json_ok):
                                        unfinalized_claims.pop(tc.call_id, None)
                                if tc.call_id not in observed_calls:
                                    observed_calls.add(tc.call_id)
                                    _emit_observer(event_observer, {
                                        'kind': 'tool.completed',
                                        'step': step_idx,
                                        'turn_id': turn_id_for_claims,
                                        'call_id': tc.call_id,
                                        'tool_name': tc.name,
                                        'args': _sanitize_tool_args_for_telemetry(tc.name, args_obj),
                                        'output': _bound_tool_result_preview(res_k),
                                        'result_digest': res_dig_ok,
                                    })

                        if submit_exc is not None:
                            raise submit_exc
                        if first_exc is not None:
                            raise first_exc

                        if callable(_session_verify_fn) and not _session_verify_fn():
                            raise ValueError('agent-session-cas-conflict')

                        for (tc, args_obj, args_digest), (tool_res, _), (res_json, res_digest) in zip(
                            call_batch, batch_outcomes, serialized_batch, strict=True
                        ):
                            assert tool_res is not None and res_json is not None and res_digest is not None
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
                            generated_messages.append(tool_msg)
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
                                            'step': step_idx,
                                            'turn_id': turn_id_for_claims,
                                            'call_id': tc.call_id,
                                            'tool_name': tc.name,
                                            'reason': post_dec.reason,
                                            'attempts': post_dec.attempts,
                                            'guidance': wrapup_guidance,
                                        })
                                        continue
                                    if tool_invocations and max_steps >= 4:
                                        guard.handoff_required = True
                                        cap_stop_reason = 'no-effective-progress'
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
                                        continue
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
                    except BaseException:
                        batch_exc_propagating = True
                        raise
                    finally:
                        for cid_rem, (rem_res, rem_exc) in list(unfinalized_claims.items()):
                            cleaned = False
                            if rem_exc is not None:
                                cleaned = _complete_claim_safe(
                                    cid_rem, 'failed', err_k=classify_run_error_code(rem_exc)
                                )
                            elif rem_res is not None:
                                try:
                                    rem_json, _ = _serialize_tool_result_strict(rem_res)
                                except (TypeError, ValueError) as ser_exc:
                                    cleaned = _complete_claim_safe(
                                        cid_rem, 'failed', err_k=classify_run_error_code(ser_exc)
                                    )
                                else:
                                    cleaned = _complete_claim_safe(cid_rem, 'completed', res_json_k=rem_json)
                            else:
                                cleaned = _complete_claim_safe(
                                    cid_rem,
                                    'cancelled',
                                    err_k='parallel-preflight-aborted' if preflight_aborted else 'parallel-batch-aborted',
                                )
                            if cleaned:
                                unfinalized_claims.pop(cid_rem, None)
                        if unfinalized_claims:
                            orphan_ids = sorted(unfinalized_claims.keys())
                            _emit_observer(event_observer, {
                                'kind': 'tool.claim_reconciliation_required',
                                'step': step_idx,
                                'turn_id': turn_id_for_claims,
                                'call_id': orphan_ids[0],
                                'reason': 'claim-cleanup-failed',
                                'orphan_call_ids': orphan_ids,
                            })
                            if not batch_exc_propagating:
                                raise RuntimeError(f"agent-tool-claim-cleanup-failed:{','.join(orphan_ids)}")
                    continue

                tc, args_obj, args_digest = call_batch[0]
                is_undeclared_call = tc.call_id in undeclared_calls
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
                exec_entered_serial = False
                try:
                    if cancel_event is not None and cancel_event.is_set():
                        raise PermissionError('agent-turn-cancelled')
                    if callable(_session_verify_fn) and not _session_verify_fn():
                        raise ValueError('agent-session-cas-conflict')
                    if cancel_event is not None and cancel_event.is_set():
                        raise PermissionError('agent-turn-cancelled')
                    if is_undeclared_call:
                        # Fail-closed non-dispatch recovery: tool_executor is NEVER called for undeclared or delivery-locked tools.
                        exec_entered_serial = True
                        _record_undeclared_tool_guard_telemetry(tc.name)
                        tool_res = _build_undeclared_tool_error_result(
                            tc.name,
                            cur_permitted_names,
                            locked_delivery=(tc.call_id in locked_delivery_calls),
                        )
                    else:
                        exec_entered_serial = True
                        tool_res = _execute_tool(
                            tool_executor, tc, args_obj, turn_id_for_claims, exec_id_for_claims,
                            cancel=cancel_event, verify=_session_verify_fn,
                        )
                        if not isinstance(tool_res, dict):
                            raise ValueError(f'agent-tool-invalid-result:{tc.name}')
                        if tc.name == 'update_plan':
                            tool_res.pop('_veronica_plan', None)
                    try:
                        res_json, res_digest = _serialize_tool_result_strict(tool_res)
                    except (TypeError, ValueError):
                        if not is_undeclared_call:
                            _record_tool_serialization_failure_telemetry(tc.name, tool_res)
                        raise
                except BaseException as exc:
                    if not exec_entered_serial:
                        _record_tool_pre_exec_failure_telemetry(tc.name, exc, executor=tool_executor)
                    err_code = classify_run_error_code(exc)
                    _emit_observer(event_observer, {
                        'kind': 'tool.failed',
                        'step': step_idx,
                        'turn_id': turn_id_for_claims,
                        'call_id': tc.call_id,
                        'tool_name': tc.name,
                        'error': err_code,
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
                                error_code=err_code,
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
                        status='failed' if is_undeclared_call else 'completed',
                        result_json=res_json,
                        error_code='agent-tool-not-declared' if is_undeclared_call else '',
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
                    **({'rejected_undeclared': True} if is_undeclared_call else {}),
                })
                tool_invocations.append({
                    'step': step_idx,
                    'call_id': tc.call_id,
                    'tool_name': tc.name,
                    'arguments_digest': args_digest,
                    'result_digest': res_digest,
                    'result': tool_res,
                    **({'rejected_undeclared': True} if is_undeclared_call else {}),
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
                generated_messages.append(
                    replace(tool_msg, content=_persist_skill_activation_summary(tool_res, args_obj))
                    if (not is_undeclared_call and tc.name == 'activate_skill') else tool_msg
                )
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
                                'step': step_idx,
                                'turn_id': turn_id_for_claims,
                                'call_id': tc.call_id,
                                'tool_name': tc.name,
                                'reason': post_dec.reason,
                                'attempts': post_dec.attempts,
                                'guidance': wrapup_guidance,
                            })
                            continue
                        if tool_invocations and max_steps >= 4:
                            guard.handoff_required = True
                            cap_stop_reason = 'no-effective-progress'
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
                            continue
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
            if cap_stop_reason:
                break
            if step_guard_warnings:
                history.append(LlmMessage(role='user', content='\n'.join(step_guard_warnings)))

        if last_turn is not None and tool_invocations:
            gen_entry_dicts = [
                {
                    'turn_id': source_turn,
                    'role': msg.role,
                    'content': msg.content,
                    'tool_call_id': msg.tool_call_id,
                    'tool_calls': [tc.to_dict() for tc in msg.tool_calls],
                    'model': model if msg.role == 'assistant' else '',
                }
                for msg, source_turn in zip(generated_messages, generated_turns, strict=True)
            ]
            inventory = _collect_sandbox_file_inventory(gen_entry_dicts, tool_executor=tool_executor)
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
                if _trace is not None:
                    _trace.record(history, synth_c_out, 'automatic')
                history = synth_c_out.history
                if synth_c_out.compacted_messages > 0:
                    compaction_rev += 1
                last_prompt_tokens = None
            synth_turn: Optional[dict] = None
            try:
                synth_req = LlmCompletionRequest(
                    model=model,
                    messages=tuple(history),
                    max_tokens=synth_max_tokens,
                    temperature=temperature,
                    tenant_id=caller_tenant_id,
                    work_order_id=work_order_id,
                    tools=(),
                )
                synth_turn = self.execute_turn(
                    caller_tenant_id=caller_tenant_id,
                    caller_principal_id=caller_principal_id,
                    grant_id=grant_id,
                    work_order_id=work_order_id,
                    request=synth_req,
                    output_window=resolve_model_context_window(model, context_window),
                )
            except Exception:
                synth_turn = None

            if synth_turn is not None:
                su = (synth_turn.get('response') or {}).get('usage') or {}
                s_pt = int(su.get('prompt_tokens') or 0)
                s_cpt = int(su.get('cached_prompt_tokens') or 0)
                s_ct = int(su.get('completion_tokens') or 0)
                s_tt = int(su.get('total_tokens') or 0)
                steps_out.append({
                    'step': len(steps_out) + 1,
                    'turn_id': synth_turn['turn_id'],
                    'receipt_digest': synth_turn['receipt_digest'],
                    'usage_entry_digest': synth_turn['usage_entry_digest'],
                    'prompt_tokens': s_pt,
                    'cached_prompt_tokens': s_cpt,
                    'completion_tokens': s_ct,
                    'total_tokens': s_tt,
                })
                total_tokens_in_loop += s_tt
                total_prompt_tokens_in_loop += s_pt
                total_cached_prompt_tokens_in_loop += s_cpt
                total_completion_tokens_in_loop += s_ct
                last_turn = synth_turn
                last_step_tools = ()

            synth_text = (
                str((synth_turn.get('response') or {}).get('content') or '')
                if synth_turn is not None
                else ''
            )
            final_resp = dict(last_turn['response'])
            if synth_text.strip():
                final_text = synth_text
                final_resp['content'] = final_text
                final_resp['tool_calls'] = []
            else:
                final_text = _build_concrete_fallback_summary(
                    gen_entry_dicts,
                    inventory,
                    user_message=user_msg_hint,
                    stop_reason=cap_stop_reason,
                )
                final_resp['content'] = final_text
                final_resp['tool_calls'] = []

            if _appended_messages_out is not None:
                _appended_messages_out.extend(gen_entry_dicts)
                _appended_messages_out.append({
                    'role': 'assistant',
                    'content': final_text,
                    'tool_call_id': '',
                    'tool_calls': [],
                    'model': model,
                })
            final_budget = compute_context_budget(
                history,
                model=model,
                context_window=context_window,
                max_output_tokens=max_tokens,
                tools=last_step_tools,
                actual_prompt_tokens=last_prompt_tokens,
                calibration_ratio=calibration_ratio,
                checkpoint_active=compaction_rev > 0,
                checkpoint_revision=compaction_rev,
                **(_trace.summary_budget(history) if _trace else {}),
            )
            loop_body = {
                'tenant_id': last_turn['tenant_id'],
                'grant_id': last_turn['grant_id'],
                'work_order_id': last_turn['work_order_id'],
                'status': last_turn['status'],
                'step_count': len(steps_out),
                'steps': steps_out,
                'tool_invocations': tool_invocations,
                'final_response': final_resp,
                'total_tokens_used_in_loop': total_tokens_in_loop,
                'token_usage_summary': _build_token_usage_summary(
                    total_prompt_tokens_in_loop,
                    total_cached_prompt_tokens_in_loop,
                    total_completion_tokens_in_loop,
                    total_tokens_in_loop,
                ),
                'remaining_budget_tokens': last_turn['remaining_budget_tokens'],
                'context_budget': final_budget.to_dict(),
            }
            if isinstance(last_turn.get('budget_telemetry'), dict):
                loop_body['budget_telemetry'] = last_turn['budget_telemetry']
            if cap_stop_reason:
                loop_body['cap_stop_reason'] = cap_stop_reason
            return dict(loop_body, loop_receipt_digest=_canonical_digest(loop_body))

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
        temperature: Optional[float] = 0.0,
        reasoning_effort: str = '',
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
        ephemeral_user_prefix: Optional[str] = None,
        cancel_event: Optional[threading.Event] = None,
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
            llm_user_content = (
                f'{ephemeral_user_prefix}\n\n{user_message}'
                if (ephemeral_user_prefix and isinstance(user_message, str))
                else user_message
            )
            llm_messages.append(LlmMessage(role='user', content=llm_user_content))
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
                    reasoning_effort=reasoning_effort,
                    _appended_messages_out=loop_appended,
                    _session_id=sid,
                    _session_verify_fn=_verify_sync_slot if slot_acquired else None,
                    event_observer=event_observer,
                    context_window=context_window,
                    active_plan_getter=active_plan_getter,
                    use_llm_compaction=use_llm_compaction,
                    initial_compaction_rev=int((branch_checkpoint or {}).get('revision') or 0) if checkpoint_applied else 0,
                    _latest_compaction_out=auto_compaction_rec,
                    cancel_event=cancel_event,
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
                    reasoning_effort=reasoning_effort,
                    prompt_cache_key=sid[:128],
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

            auto_harvested_items: List[Dict[str, Any]] = []
            if tools and tool_executor is not None:
                invocations = result.get('tool_invocations') if isinstance(result.get('tool_invocations'), list) else []
                ran_sb_mut = any(
                    isinstance(inv, dict)
                    and not inv.get('rejected_undeclared')
                    and inv.get('tool_name') in _SANDBOX_MUTATING_TOOL_NAMES
                    for inv in invocations
                )
                asked_clar = any(
                    isinstance(inv, dict)
                    and not inv.get('rejected_undeclared')
                    and inv.get('tool_name') == 'ask_clarification'
                    for inv in invocations
                ) or str(result.get('status') or '') == 'waiting_for_clarification'
                auto_harvested_items = _try_auto_harvest_outputs(
                    new_msgs,
                    tool_executor=tool_executor,
                    model=model,
                    turn_id=turn_id_tag,
                    execution_id=str(result.get('execution_id') or ''),
                    ran_sandbox_mutation=ran_sb_mut,
                    waiting_clarification=asked_clar,
                    already_presented_paths=_collect_presented_signatures(new_msgs),
                )
                reconciled_plan = (
                    None
                    if result.get('cap_stop_reason')
                    else _reconcile_plan_on_clean_completion(
                        new_msgs,
                        active_plan_getter() if callable(active_plan_getter) else None,
                        asked_clarification=asked_clar,
                        turn_status=str(result.get('status') or 'completed'),
                    )
                )
                if reconciled_plan is not None:
                    _emit_observer(event_observer, {
                        'kind': 'plan.updated',
                        'turn_id': turn_id_tag,
                        'plan': reconciled_plan,
                    })
                if auto_harvested_items:
                    result = dict(result, auto_harvested_artifacts=auto_harvested_items)
                gate_res = evaluate_completion_gate(
                    new_msgs,
                    active_plan_getter() if callable(active_plan_getter) else None,
                    asked_clarification=asked_clar,
                    waiting_clarification=str(result.get('status') or '') == 'waiting_for_clarification',
                    turn_status=str(result.get('status') or 'completed'),
                    cap_stop_reason=str(result.get('cap_stop_reason') or ''),
                    harvested_items=auto_harvested_items,
                    bound_skills=_read_bound_skills(tool_executor),
                )
                result = dict(result, task_outcome=gate_res['task_outcome'], completion_gate=gate_res)
            else:
                gate_res = evaluate_completion_gate(
                    new_msgs,
                    active_plan_getter() if callable(active_plan_getter) else None,
                    asked_clarification=False,
                    waiting_clarification=str(result.get('status') or '') == 'waiting_for_clarification',
                    turn_status=str(result.get('status') or 'completed'),
                    bound_skills=_read_bound_skills(tool_executor),
                )
                result = dict(result, task_outcome=gate_res['task_outcome'], completion_gate=gate_res)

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
