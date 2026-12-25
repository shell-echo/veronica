"""Deterministic ToolExecutionGuard (Doom-Loop Breaker) & context budget helpers.

Zero external dependencies; shared symmetrically by both synchronous (`execute_tool_loop`)
and streaming (`stream_session_turn`) tool loops inside `GovernedAgentLlmRunner`.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Deque, Dict, Optional, Tuple
from urllib.parse import urlparse


DEFAULT_TOOL_RESULT_MAX_CHARS = 8192
DEFAULT_HISTORY_MAX_CHARS = 64_000
DEFAULT_HISTORY_TARGET_CHARS = 44_000
DEFAULT_GUARD_WINDOW = 16

_BROWSER_ERROR_TITLE_RE = re.compile(
    r'(?i)^\s*(?:'
    r'(?:http\s+)?(?:401|403|404|429|500|502|503|504)\b'
    r'|forbidden\b'
    r'|access\s+denied\b'
    r'|unauthorized\b'
    r'|bad\s+gateway\b'
    r'|service\s+unavailable\b'
    r'|too\s+many\s+requests\b'
    r'|request\s+blocked\b'
    r'|error\s+40[134]\b'
    r'|拒绝访问|访问受限|禁止访问|服务异常|系统繁忙'
    r')'
)
_BROWSER_ERROR_BODY_RE = re.compile(
    r'(?i)(?:'
    r'\b(?:403\s+forbidden|401\s+unauthorized|429\s+too\s+many\s+requests|502\s+bad\s+gateway|503\s+service\s+unavailable|504\s+gateway\s+timeout)\b'
    r'|\b(?:access\s+denied|request\s+blocked|permission\s+denied|forbidden\s+access)\b'
    r'|拒绝访问|访问受限|禁止访问|您的访问(?:过于频繁|异常)|服务异常'
    r')'
)


_BROWSER_ERROR_STATUS_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r'(?i)\b(?:http\s+)?403\b|\bforbidden\b|拒绝访问|禁止访问'), 'http-403-forbidden'),
    (re.compile(r'(?i)\b(?:http\s+)?401\b|\bunauthorized\b'), 'http-401-unauthorized'),
    (re.compile(r'(?i)\b(?:http\s+)?429\b|\btoo\s+many\s+requests\b|访问过于频繁'), 'http-429-rate-limited'),
    (re.compile(r'(?i)\b(?:http\s+)?(?:500|502|503|504)\b|\bbad\s+gateway\b|\bservice\s+unavailable\b|\bgateway\s+timeout\b|服务异常|系统繁忙'), 'http-5xx-error'),
    (re.compile(r'(?i)\b(?:http\s+)?404\b'), 'http-404-not-found'),
    (re.compile(r'(?i)\b(?:access\s+denied|request\s+blocked|permission\s+denied)\b|访问受限'), 'access-blocked'),
)


def _normalize_host(url: str) -> str:
    try:
        host = (urlparse(url).hostname or '').strip().lower()
    except Exception:
        host = ''
    if host.startswith('www.'):
        host = host[4:]
    return host


def _classify_error_category(sample: str) -> str:
    for pattern, code in _BROWSER_ERROR_STATUS_PATTERNS:
        if pattern.search(sample):
            return code
    return 'access-blocked'


def _detect_browser_error_page(title: str, text: str) -> Optional[str]:
    """Detect terse HTTP/WAF error pages and return ONLY a fixed canonical category code."""
    clean_title = title.strip()
    clean_text = text.strip()
    if len(clean_text) > 900:
        return None
    if clean_title and _BROWSER_ERROR_TITLE_RE.search(clean_title):
        return _classify_error_category(clean_title)
    if clean_text:
        m = _BROWSER_ERROR_BODY_RE.search(clean_text)
        if m:
            return _classify_error_category(m.group(0))
    return None

_VOLATILE_TOKEN_RE = re.compile(
    r'(?i)(?:'
    r'\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?\b'
    r'|\b\d{1,2}:\d{2}(?::\d{2})?\b'
    r'|^(?:date|etag|x-request-id|x-trace-id|x-amzn-requestid|cf-ray)\s*:[^\r\n]*$'
    r'|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b'
    r'|\b[0-9a-f]{16,}\b'
    r'|\b\d+(?:\.\d+)?%?\b'
    r')',
    re.MULTILINE,
)


def _normalize_volatile_text(text: str) -> str:
    """Strip timestamps, request IDs, and ticking numbers so live clocks cannot reset stagnation."""
    cleaned = _VOLATILE_TOKEN_RE.sub('#', text)
    return re.sub(r'\s+', ' ', cleaned).strip()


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
        + f' ...[truncated {omitted} chars]... '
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
        initial_plan=None,
        window_size: int = DEFAULT_GUARD_WINDOW,
        warn_repeat_threshold: int = 2,
        block_repeat_threshold: int = 3,
        oscillation_cycles: int = 3,
        no_progress_window: int = 10,
        no_progress_threshold: int = 8,
    ) -> None:
        self.handoff_required = False
        self._progress = set()
        self._pages = {}
        self._browser_url_counts: Dict[str, int] = {}
        self._browser_host_block_counts: Dict[str, int] = {}
        self._browser_total_blocks = 0
        self._compute_evidence_count = 0
        self._pending = {(step.get('id'), step.get('title'), step.get('expected_deliverable'))
                         for step in (initial_plan or {}).get('steps', [])
                         if step.get('status') in ('pending', 'in_progress', 'blocked')}
        self._polls = 0
        self._stagnant = 0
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

    def _observe_progress(self, name, args, result):
        # Stable evidence only. A new call id, timestamp, URL receipt or plan revision
        # with no change in the underlying work must not reset the window.
        evidence = set()
        if name == 'present_files':
            for item in result.get('files') or []:
                if item.get('acceptance') == 'passed' and item.get('sha256'):
                    evidence.add(('accepted', item['sha256']))
        elif result.get('ok') is True:
            if name in ('sandbox_write_file', 'sandbox_str_replace') and result.get('sha256'):
                evidence.add(('written', result.get('path'), result['sha256']))
            elif name in ('web_fetch', 'web_search'):
                for item in result.get('sources') or []:
                    if item.get('source_id') and item.get('url'):
                        evidence.add(('source', item['url'].partition('#')[0]))
            elif name in ('sandbox_read_file', 'sandbox_read_tool_result'):
                key = (name, result.get('path'), result.get('sha256') or args.get('result_ref'))
                start, end = args.get('offset', 0), result.get('next_offset')
                if key[-1] and type(start) is int and type(end) is int and 0 <= start < end:
                    spans = self._pages.setdefault(key, [])
                    if not any(left <= start and end <= right for left, right in spans):
                        evidence.add(('page', key, start, end))
                        spans.append((start, end))
                        merged = []
                        for left, right in sorted(spans):
                            if merged and merged[-1][1] >= left:
                                merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                            else:
                                merged.append((left, right))
                        self._pages[key] = merged
            elif name == 'sandbox_list_files':
                evidence.add(('listing', _canonical_sha256(result.get('entries', []))))
            elif name == 'update_plan':
                pending = set()
                for step in result.get('plan', {}).get('steps', []):
                    key = (step.get('id'), step.get('title'), step.get('expected_deliverable'))
                    if step.get('status') == 'done' and key in self._pending:
                        evidence.add(('done', key[1:]))
                    if step.get('status') in ('pending', 'in_progress', 'blocked'):
                        pending.add(key)
                self._pending = pending
            elif name == 'sandbox_view_image' and result.get('visual_passed') is True:
                evidence.add(('visual', result['revision_id']))
            elif name in ('sandbox_browser_open', 'sandbox_browser_snapshot', 'sandbox_browser_action'):
                sc = result.get('screenshot')
                if isinstance(sc, dict) and sc.get('path') and sc.get('sha256'):
                    evidence.add(('screenshot', str(sc['path']), str(sc['sha256'])))
                url = str(result.get('url') or '').partition('#')[0].strip()
                title = str(result.get('title') or '').strip()[:120]
                text = str(
                    result.get('extracted_text')
                    or result.get('visible_text')
                    or result.get('text_excerpt')
                    or ''
                ).strip()
                if (url or text) and not _detect_browser_error_page(title, text):
                    norm_text = _normalize_volatile_text(text[:2500])
                    page_fp = _canonical_sha256({
                        'url': url,
                        'title': _normalize_volatile_text(title),
                        'text': norm_text,
                    })
                    ev_key = ('browser', url, page_fp)
                    if ev_key not in self._progress and self._browser_url_counts.get(url, 0) < 3:
                        self._browser_url_counts[url] = self._browser_url_counts.get(url, 0) + 1
                        evidence.add(ev_key)
            elif name in ('sandbox_exec', 'sandbox_python'):
                out_parts = []
                for key in ('stdout', 'result'):
                    val = result.get(key)
                    if isinstance(val, str) and val.strip():
                        out_parts.append(val.strip())
                combined_out = '\n'.join(out_parts)
                norm_out = _normalize_volatile_text(combined_out[:2500])
                if norm_out:
                    out_fp = _canonical_sha256({'tool': name, 'out': norm_out})
                    ev_key = ('compute', name, out_fp)
                    if ev_key not in self._progress and self._compute_evidence_count < 6:
                        self._compute_evidence_count += 1
                        evidence.add(ev_key)
            elif name == 'sandbox_ensure_capability':
                cap = str(result.get('capability') or args.get('capability') or '').strip()
                if cap:
                    evidence.add(('capability', cap))
        if evidence - self._progress:
            self._stagnant = 0
            self._progress.update(evidence)
            self._polls = 0
        elif name == 'sandbox_list_files' and result.get('ok') is True and self._polls < 12:
            self._polls += 1
        else:
            self._stagnant += 1

    @property
    def has_progress(self) -> bool:
        """True once at least one verified evidence item has been recorded in this turn."""
        return bool(self._progress)

    def step_limit(self, ceiling):
        # Preserve the caller's hard limit. Evidence earns additional review steps.
        return min(ceiling, 12 + 3 * len(self._progress))

    def after_result(
        self,
        tool_name: str,
        args_obj: Dict[str, Any],
        tool_res: Dict[str, Any],
        *,
        workspace_generation: int = 0,
    ) -> GuardDecision:
        """Record tool result and return `'allow'`, `'warning'`, or `'blocked'`."""
        browser_gate = (tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_browser_snapshot')
                        and tool_res.get('human_takeover_required') is True
                        and tool_res.get('error') in ('CAPTCHA_REQUIRED', 'AUTH_REQUIRED'))
        source_gate = (tool_name in ('sandbox_exec', 'sandbox_python')
                       and tool_res.get('error') == 'SOURCE_VERIFICATION_REQUIRED')
        if browser_gate or source_gate:
            self.handoff_required = True
            return GuardDecision('warning', 'human-verification-required', 1,
                                 'Stop automation. Explain the verification barrier and any missing evidence. '
                                 'Ask for manual verification if a live page exists, otherwise request data '
                                 'or permission to change source. Never invent unavailable results.')
        if (
            tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_browser_snapshot')
            and tool_res.get('error') == 'sandbox-full-capability-unavailable'
        ):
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
            self._stagnant += 1
            prior_unavail = sum(
                1 for obs in self._history if obs.error_code == 'sandbox-full-capability-unavailable'
            )
            if prior_unavail >= 2:
                return GuardDecision(
                    'blocked',
                    'capability-unavailable',
                    prior_unavail,
                    'Managed browser capability (`full`) is not enabled in this sandbox environment. '
                    'Do not retry browser tools; explain this environment limitation clearly.',
                )
            return GuardDecision(
                'warning',
                'capability-unavailable',
                1,
                '[System] Managed browser capability (`full`) is not enabled in this sandbox. '
                'Do NOT retry `sandbox_browser_*` tools; pivot to an available alternative or explain the limitation.',
            )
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

        self._observe_progress(tool_name, args_obj, tool_res)

        if tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_browser_snapshot') and tool_res.get('ok') is True:
            b_url = str(tool_res.get('url') or args_obj.get('url') or '').strip()
            b_title = str(tool_res.get('title') or '').strip()[:120]
            b_text = str(
                tool_res.get('extracted_text')
                or tool_res.get('visible_text')
                or tool_res.get('text_excerpt')
                or ''
            ).strip()
            host = _normalize_host(b_url) or 'target-site'
            err_code = _detect_browser_error_page(b_title, b_text)
            if err_code:
                self._browser_host_block_counts[host] = self._browser_host_block_counts.get(host, 0) + 1
                self._browser_total_blocks += 1
                host_hits = self._browser_host_block_counts[host]
                if host_hits >= 3 or self._browser_total_blocks >= 4:
                    self.handoff_required = True
                    return GuardDecision(
                        action='warning',
                        reason='source-access-blocked',
                        attempts=host_hits,
                        guidance=(
                            f'[System] Target host `{host}` repeatedly returned access-blocked/error pages '
                            f'(`{err_code}`, {host_hits} consecutive hits). Stop calling browser tools immediately. '
                            'Explain the access restriction honestly to the user, summarize any verified facts '
                            'already collected, and ask whether they want to switch to another data source or '
                            'take over the browser manually. Never fabricate missing data.'
                        ),
                    )
                if host_hits == 2:
                    return GuardDecision(
                        action='warning',
                        reason='source-access-blocked',
                        attempts=host_hits,
                        guidance=(
                            f'[System] Host `{host}` returned `{err_code}` {host_hits} times in a row. '
                            f'Do NOT keep opening more URLs on `{host}` — switch to a different page/source '
                            'if authorized, or stop and explain the access restriction to the user.'
                        ),
                    )
            elif b_url or b_text:
                # Reset consecutive host failure streak upon any successful non-error page load.
                self._browser_host_block_counts.pop(host, None)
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

        if self._stagnant >= self._no_progress_window:
            return GuardDecision('blocked', 'no-effective-progress', self._stagnant,
                                 'Stopped after repeated calls without new delivery evidence.')
        if self._stagnant == self._no_progress_window - 2:
            return GuardDecision(
                'warning',
                'no-effective-progress',
                self._stagnant,
                '[System] Approaching tool progress limit (2 steps left before wrap-up). '
                'If you have files ready, move/save final deliverables to /mnt/user-data/outputs, '
                'call present_files, and update update_plan now — or change approach immediately.',
            )
        return GuardDecision(action='allow')
