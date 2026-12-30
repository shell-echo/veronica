"""Event-observer bridge translating Veronica internal runtime events into structured spans.

Invariant:
- `inner_observer(ev)` ALWAYS executes outside telemetry's exception boundary so existing
  business/run-log/computer observer errors are NEVER swallowed or altered.
- Telemetry errors are strictly isolated (fail-open).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Mapping, Optional

from veronica.telemetry.model import TraceHandle
from veronica.telemetry.pipeline import TelemetryPipeline


def compose_telemetry_observer(
    pipeline: Optional[TelemetryPipeline],
    handle: Optional[TraceHandle],
    inner_observer: Optional[Callable[[Dict[str, Any]], None]],
) -> Optional[Callable[[Dict[str, Any]], None]]:
    """Wrap `inner_observer` with fail-open structured span recording."""
    try:
        if pipeline is None or not getattr(pipeline, 'enabled', False) or handle is None or not getattr(handle, 'sampled', False):
            return inner_observer
    except Exception:
        return inner_observer

    def _obs(ev: Dict[str, Any]) -> None:
        # Execute existing observer FIRST and OUTSIDE telemetry's try/except.
        if callable(inner_observer):
            inner_observer(ev)
        if not isinstance(ev, Mapping):
            return
        try:
            _record_observer_event(pipeline, handle, ev)
        except Exception:
            pass

    return _obs


def _record_observer_event(
    pipeline: TelemetryPipeline,
    handle: TraceHandle,
    ev: Mapping[str, Any],
) -> None:
    kind = str(ev.get('kind') or '')
    now_ns = handle.now_unix_nano()
    step = ev.get('step')

    if kind == 'context.compacted':
        tier = str(ev.get('tier') or 'unknown')
        mode = str(ev.get('mode') or 'unknown')
        trigger = str(ev.get('trigger') or 'unknown')
        emergency = bool(ev.get('emergency', tier == 'L3_emergency'))
        tb = int(ev.get('tokens_before') or 0)
        ta = int(ev.get('tokens_after') or 0)
        heavy_loss = (tb > 0 and (tb - ta) / tb > 0.5 and tier in ('L2_structured', 'L3_emergency'))
        anom = 'EMERGENCY_OVERFLOW_COMPACTION' if emergency else ('HEAVY_CONTEXT_LOSS' if heavy_loss else '')
        level = 'WARNING' if (emergency or heavy_loss) else 'DEFAULT'
        attrs: Dict[str, Any] = {
            'veronica.compaction.tier': tier,
            'veronica.compaction.mode': mode,
            'veronica.compaction.trigger': trigger,
            'veronica.compaction.emergency': emergency,
            'veronica.compaction.tokens_before': tb,
            'veronica.compaction.tokens_after': ta,
            'veronica.compaction.compacted_messages': int(ev.get('compacted_messages') or 0),
            'veronica.compaction.pruned_tool_outputs': int(ev.get('pruned_tool_outputs') or 0),
        }
        if isinstance(step, int):
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.context.compaction',
            stage='context.compaction',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='ok',
            level=level,
            status_message='compaction_emergency' if emergency else '',
            anomaly_code=anom,
            anchor_key='context.compaction',
            attrs=attrs,
        )
        return

    if kind == 'budget.fenced':
        req_max = int(ev.get('requested_max_tokens') or 0)
        eff_max = int(ev.get('effective_output_tokens_after_fencing') or 0)
        raw_constraints = ev.get('cap_constraints') or ()
        constraints = tuple(str(c) for c in raw_constraints) if isinstance(raw_constraints, (list, tuple)) else ()
        clamped = bool(req_max > 0 and eff_max < req_max)
        runtime_tightened = clamped and any(c in ('context_window', 'grant_budget') for c in constraints)
        attrs = {
            'veronica.budget.requested_max_tokens': req_max,
            'veronica.budget.effective_max_tokens': eff_max,
            'veronica.budget.estimated_prompt_tokens': int(ev.get('estimated_prompt_tokens') or 0),
            'veronica.budget.reserved_tokens': int(ev.get('reserved_tokens') or 0),
            'veronica.budget.grant_remaining_before_call': int(ev.get('grant_remaining_before_call') or 0),
            'veronica.budget.clamped': clamped,
            'veronica.budget.cap_constraints': constraints,
        }
        if isinstance(step, int):
            attrs['veronica.step'] = step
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
            attrs=attrs,
        )
        return

    if kind == 'tool.projected':
        raw_b = int(ev.get('raw_utf8_bytes') or 0)
        proj_b = int(ev.get('projected_utf8_bytes') or 0)
        ref_present = bool(ev.get('result_ref_present', False))
        src_trunc = bool(ev.get('source_truncated', False))
        destructive = bool(ev.get('destructive_truncation', False))
        attrs = {
            'veronica.tool_name': str(ev.get('tool_name') or ''),
            'veronica.tool_proj.raw_utf8_bytes': raw_b,
            'veronica.tool_proj.projected_utf8_bytes': proj_b,
            'veronica.tool_proj.result_ref_present': ref_present,
            'veronica.tool_proj.source_truncated': src_trunc,
            'veronica.tool_proj.destructive_truncation': destructive,
        }
        if isinstance(step, int):
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.tool.projection',
            stage='tool.projection',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error' if destructive else 'ok',
            level='ERROR' if destructive else ('WARNING' if src_trunc else 'DEFAULT'),
            status_message='tool_truncated' if (destructive or src_trunc) else '',
            anomaly_code='TOOL_OUTPUT_DESTRUCTIVELY_TRUNCATED' if destructive else '',
            anchor_key='tool.inline_ref' if destructive else 'tool.projection',
            attrs=attrs,
        )
        return

    if kind in ('loop.warning', 'loop.blocked'):
        blocked = (kind == 'loop.blocked')
        attrs = {
            'veronica.guard.action': 'block' if blocked else 'warning',
            'veronica.guard.reason': str(ev.get('reason') or ''),
            'veronica.tool_name': str(ev.get('tool_name') or ''),
        }
        if isinstance(step, int):
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.loop.guard',
            stage='loop.guard',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error' if blocked else 'ok',
            level='ERROR' if blocked else 'WARNING',
            status_message='tool_blocked' if blocked else '',
            anomaly_code='LOOP_BLOCKED' if blocked else 'LOOP_WARNING',
            anchor_key='loop.guard',
            attrs=attrs,
        )
        return

    if kind == 'loop.fallback_summary':
        attrs = {}
        if isinstance(step, int):
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.loop.fallback_summary',
            stage='loop.fallback_summary',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error',
            level='ERROR',
            status_message='fallback_summary',
            anomaly_code='DETERMINISTIC_FALLBACK_SUMMARY_EMITTED',
            anchor_key='loop.fallback_summary',
            attrs=attrs,
        )
        return

    if kind == 'llm.tool_call_recovery':
        attrs = {
            'veronica.recovery.attempt': int(ev.get('recovery_attempt') or 0),
            'veronica.recovery.reason': str(ev.get('reason') or 'unknown'),
        }
        if isinstance(step, int):
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.llm.tool_call_recovery',
            stage='llm.tool_call_recovery',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='ok',
            level='WARNING',
            status_message='tool_call_recovery',
            anomaly_code='TOOL_CALL_RECOVERY_TRIGGERED',
            anchor_key='llm.tool_call_recovery',
            attrs=attrs,
        )
        return

    if kind == 'tool.claim_reconciliation_required':
        raw_orphans = ev.get('orphan_call_ids')
        orphan_count = len(raw_orphans) if isinstance(raw_orphans, (list, tuple)) else 0
        attrs = {
            'veronica.reconciliation.orphan_count': orphan_count,
            'veronica.guard.reason': str(ev.get('reason') or 'claim-cleanup-failed'),
        }
        if isinstance(step, int) and not isinstance(step, bool) and step >= 0:
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.tool.claim_reconciliation',
            stage='tool.claim_reconciliation',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='error',
            level='ERROR',
            status_message='tool_failed',
            anomaly_code='TOOL_CLAIM_RECONCILIATION_REQUIRED',
            anchor_key='tool.claim_reconciliation',
            attrs=attrs,
        )
        return

    if kind == 'completion.gate.nudge':
        attrs = {
            'veronica.completion_gate.phase': 'nudge',
        }
        raw_reasons = ev.get('unmet_reasons')
        if isinstance(raw_reasons, (list, tuple)):
            attrs['veronica.completion_gate.unmet_reasons'] = tuple(raw_reasons[:16])
        if isinstance(step, int) and not isinstance(step, bool) and step >= 0:
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.completion.gate',
            stage='completion.gate',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='ok',
            level='WARNING',
            anomaly_code='COMPLETION_GATE_NUDGE',
            anchor_key='completion.gate',
            attrs=attrs,
        )
        return

    if kind == 'plan.updated':
        attrs = {}
        if isinstance(step, int) and not isinstance(step, bool) and step >= 0:
            attrs['veronica.step'] = step
        pipeline.record_span(
            handle,
            name='veronica.plan.updated',
            stage='plan.updated',
            observation_type='event',
            start_time_unix_nano=now_ns,
            end_time_unix_nano=now_ns,
            status_code='ok',
            level='DEFAULT',
            anchor_key='plan.updated',
            attrs=attrs,
        )
        return

    # Intentionally ignore `tool.started`, `tool.completed`, and `tool.failed` here:
    # real tool executions, pre-exec parallel rejections, undeclared rejections, and
    # post-exec serialization errors are recorded strictly 1:1 at their execution sites
    # (`_execute_tool`, parallel worker pre-check, undeclared guard, and serializer).
