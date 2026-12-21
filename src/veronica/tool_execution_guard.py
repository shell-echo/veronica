"""Deterministic ToolExecutionGuard (Doom-Loop Breaker) & context budget helpers.

Zero external dependencies; shared symmetrically by both synchronous (`execute_tool_loop`)
and streaming (`stream_session_turn`) tool loops inside `GovernedAgentLlmRunner`.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import hashlib
import json
from typing import Any, Deque, Dict, Optional, Tuple


DEFAULT_TOOL_RESULT_MAX_CHARS = 8192
DEFAULT_HISTORY_MAX_CHARS = 64_000
DEFAULT_HISTORY_TARGET_CHARS = 44_000
DEFAULT_GUARD_WINDOW = 16


def _canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, default=str).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()[:24]


def project_tool_result_for_model(res_json: str, *, max_chars: int = DEFAULT_TOOL_RESULT_MAX_CHARS) -> str:
    """Bound a single serialized tool result before feeding it back to the LLM context."""
    if not isinstance(res_json, str) or len(res_json) <= max_chars or max_chars < 256:
        return res_json
    head_len = int(max_chars * 0.72)
    tail_len = max_chars - head_len - 96
    if tail_len < 64:
        tail_len = 64
    omitted = len(res_json) - head_len - tail_len
    return (
        res_json[:head_len]
        + f' ...[truncated {omitted} chars; full output persisted in sandbox/timeline]... '
        + res_json[-tail_len:]
    )


def _classify_tool_outcome(tool_res: Dict[str, Any]) -> Tuple[bool, str, Optional[int], str]:
    """Return `(is_failure, error_code, exit_code, stable_result_fingerprint)`."""
    ok_flag = tool_res.get('ok')
    err_obj = tool_res.get('error')
    exit_code: Optional[int] = None

    raw_exit = tool_res.get('exit_code')
    if raw_exit is None and isinstance(tool_res.get('result'), dict):
        raw_exit = tool_res['result'].get('exit_code')
    if isinstance(raw_exit, int) and not isinstance(raw_exit, bool):
        exit_code = raw_exit

    error_code = ''
    if isinstance(err_obj, dict):
        name = str(err_obj.get('name') or err_obj.get('code') or '').strip()
        val = str(err_obj.get('value') or err_obj.get('message') or '').strip()[:160]
        error_code = f'{name}:{val}' if name and val else (name or val or 'tool-error')
    elif isinstance(err_obj, str) and err_obj.strip():
        error_code = err_obj.strip()[:160]

    is_failure = (ok_flag is False) or bool(error_code) or (exit_code is not None and exit_code != 0)
    stable_payload: Dict[str, Any] = {
        'failed': is_failure,
        'error_code': error_code,
        'exit_code': exit_code,
    }
    if is_failure:
        stderr_raw = str(tool_res.get('stderr') or '')
        if not stderr_raw and isinstance(tool_res.get('result'), dict):
            stderr_raw = str(tool_res['result'].get('stderr') or '')
        stable_payload['stderr_head'] = stderr_raw.strip()[:200]
    else:
        stdout_raw = str(tool_res.get('stdout') or '')
        if not stdout_raw and isinstance(tool_res.get('result'), dict):
            stdout_raw = str(tool_res['result'].get('stdout') or '')
        stable_payload['stdout_head'] = stdout_raw.strip()[:200]
    return is_failure, error_code, exit_code, _canonical_sha256(stable_payload)


@dataclass(frozen=True)
class GuardObservation:
    tool_name: str
    call_fp: str
    result_fp: str
    is_failure: bool
    error_code: str


@dataclass(frozen=True)
class GuardDecision:
    action: str  # 'allow' | 'warning' | 'blocked'
    reason: str = ''
    attempts: int = 0
    guidance: str = ''


class ToolExecutionGuard:
    """Detects repeated equivalent failures, A->B oscillations, and no-progress streaks."""

    def __init__(
        self,
        *,
        window_size: int = DEFAULT_GUARD_WINDOW,
        warn_repeat_threshold: int = 2,
        block_repeat_threshold: int = 3,
        oscillation_cycles: int = 3,
        no_progress_window: int = 10,
        no_progress_threshold: int = 8,
    ) -> None:
        self._history: Deque[GuardObservation] = deque(maxlen=max(4, window_size))
        self._warn_repeat = max(2, warn_repeat_threshold)
        self._block_repeat = max(self._warn_repeat + 1, block_repeat_threshold)
        self._oscillation_cycles = max(2, oscillation_cycles)
        self._no_progress_window = max(4, no_progress_window)
        self._no_progress_threshold = max(3, no_progress_threshold)

    @staticmethod
    def fingerprint_call(tool_name: str, args_obj: Dict[str, Any], *, workspace_generation: int = 0) -> str:
        # Preserve shell command whitespace/quotes faithfully; normalize only JSON key order.
        return _canonical_sha256({
            'tool': tool_name,
            'args': args_obj,
            'workspace_generation': workspace_generation,
        })

    def before_dispatch(
        self,
        tool_name: str,
        args_obj: Dict[str, Any],
        *,
        workspace_generation: int = 0,
    ) -> GuardDecision:
        """Fail closed before executing a tool call that already failed identically N-1 times."""
        call_fp = self.fingerprint_call(tool_name, args_obj, workspace_generation=workspace_generation)
        consecutive_failures = 0
        expected_result_fp: Optional[str] = None
        for obs in reversed(self._history):
            if obs.call_fp == call_fp and obs.is_failure:
                if expected_result_fp is None:
                    expected_result_fp = obs.result_fp
                elif obs.result_fp != expected_result_fp:
                    break
                consecutive_failures += 1
            else:
                break
        if consecutive_failures >= self._block_repeat - 1:
            return GuardDecision(
                action='blocked',
                reason='repeated-equivalent-failure',
                attempts=consecutive_failures + 1,
                guidance=(
                    f'Blocked repeated failing call to `{tool_name}` ({consecutive_failures} identical failures). '
                    'Inspect the root error or change approach instead of repeating the same call.'
                ),
            )
        return GuardDecision(action='allow')

    def after_result(
        self,
        tool_name: str,
        args_obj: Dict[str, Any],
        tool_res: Dict[str, Any],
        *,
        workspace_generation: int = 0,
    ) -> GuardDecision:
        """Record tool result and return `'allow'`, `'warning'`, or `'blocked'`."""
        call_fp = self.fingerprint_call(tool_name, args_obj, workspace_generation=workspace_generation)
        is_failure, error_code, _exit_code, result_fp = _classify_tool_outcome(tool_res)
        self._history.append(
            GuardObservation(
                tool_name=tool_name,
                call_fp=call_fp,
                result_fp=result_fp,
                is_failure=is_failure,
                error_code=error_code,
            )
        )

        # 1. Consecutive equivalent failure check (same call_fp + same result_fp)
        if is_failure:
            eq_fail_streak = 0
            for obs in reversed(self._history):
                if obs.is_failure and obs.call_fp == call_fp and obs.result_fp == result_fp:
                    eq_fail_streak += 1
                else:
                    break
            if eq_fail_streak >= self._block_repeat:
                return GuardDecision(
                    action='blocked',
                    reason='repeated-equivalent-failure',
                    attempts=eq_fail_streak,
                    guidance=(
                        f'Stopped after {eq_fail_streak} identical failures on `{tool_name}` '
                        f'({error_code or "non-zero exit"}). Change strategy or ask the user for guidance.'
                    ),
                )
            if eq_fail_streak == self._warn_repeat:
                return GuardDecision(
                    action='warning',
                    reason='repeated-equivalent-failure',
                    attempts=eq_fail_streak,
                    guidance=(
                        f'[System] Notice: `{tool_name}` just failed identically {eq_fail_streak} times '
                        f'({error_code or "non-zero exit"}). Do NOT repeat the exact same call — inspect the root '
                        'cause, revise your plan via `update_plan` (with `revision_reason`) if needed, and switch to an alternative approach.'
                    ),
                )

            # 1b. Same tool + same error_code repeated 3+ times even with slight arg tweaks
            err_streak = 0
            if error_code:
                for obs in reversed(self._history):
                    if obs.is_failure and obs.tool_name == tool_name and obs.error_code == error_code:
                        err_streak += 1
                    else:
                        break
                if err_streak >= self._block_repeat + 1:
                    return GuardDecision(
                        action='blocked',
                        reason='repeated-same-error',
                        attempts=err_streak,
                        guidance=(
                            f'Stopped after {err_streak} consecutive `{tool_name}` failures with the same error '
                            f'({error_code}).'
                        ),
                    )
                if err_streak == self._warn_repeat + 1:
                    return GuardDecision(
                        action='warning',
                        reason='repeated-same-error',
                        attempts=err_streak,
                        guidance=(
                            f'[System] Notice: `{tool_name}` failed {err_streak} times with `{error_code}`. '
                            'Re-evaluate your plan via `update_plan` (with `revision_reason`) and pivot to a different strategy before retrying.'
                        ),
                    )

        # 2. A -> B oscillation detection (2-step cycle repeated `oscillation_cycles` times with no progress)
        need = self._oscillation_cycles * 2
        if len(self._history) >= need:
            tail = list(self._history)[-need:]
            a, b = tail[0], tail[1]
            if a.call_fp != b.call_fp and all(obs.is_failure for obs in tail):
                if all(tail[i].call_fp == (a.call_fp if i % 2 == 0 else b.call_fp) for i in range(need)):
                    return GuardDecision(
                        action='blocked',
                        reason='oscillating-failure-loop',
                        attempts=self._oscillation_cycles,
                        guidance=(
                            f'Stopped oscillating failure loop between `{a.tool_name}` and `{b.tool_name}` '
                            f'({self._oscillation_cycles} cycles with no progress).'
                        ),
                    )

        # 3. No-progress failure density check (8 of last 10 failed)
        if len(self._history) >= self._no_progress_window:
            recent = list(self._history)[-self._no_progress_window:]
            fail_count = sum(1 for obs in recent if obs.is_failure)
            if fail_count >= self._no_progress_threshold:
                return GuardDecision(
                    action='blocked',
                    reason='no-progress-streak',
                    attempts=fail_count,
                    guidance=(
                        f'Stopped after {fail_count}/{self._no_progress_window} recent tool calls failed without '
                        'verified progress.'
                    ),
                )

        return GuardDecision(action='allow')
