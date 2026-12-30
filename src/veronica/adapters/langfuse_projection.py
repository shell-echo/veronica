"""Explicit OTLP wire projection adapters: `StandardOtlpProjection`, `LangfuseV3Projection`, and `LangfuseV4Projection`.

Design invariants:
- Projection dialect is selected EXPLICITLY via configuration (`standard`, `langfuse_v3`, or `langfuse_v4`),
  NEVER guessed from URL substrings.
- Projections consume ONLY already-projected, profile-safe `TelemetrySpan` fields and NEVER
  widen the `prod_zero_pii` closed value domain or reintroduce raw PII / `reasoning_content`.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Protocol, Tuple, runtime_checkable

from veronica.telemetry.model import AttrPairs, TelemetrySpan, attrs_to_dict, freeze_attrs
from veronica.telemetry.policy import has_any_control_or_format_char, redact_and_bound_text

_VALID_PROD_SERVICE_NAMES = frozenset(('veronica-runtime', 'veronica-worker', 'veronica-gateway'))
_VALID_ENVS = frozenset(('development', 'staging', 'production', 'test', 'local'))
_MAX_LANGFUSE_DIAG_JSON_BYTES = 1024


@runtime_checkable
class OtlpSpanProjector(Protocol):
    """Explicit dialect projector mapping `TelemetrySpan` + resource metadata to wire attributes."""

    @property
    def dialect_name(self) -> str:
        ...

    def project_resource(
        self,
        *,
        service_name: str,
        environment: str,
        profile: str,
    ) -> AttrPairs:
        ...

    def project_span_extras(self, span: TelemetrySpan) -> AttrPairs:
        ...


def _safe_resource_attrs(*, service_name: str, environment: str, profile: str) -> AttrPairs:
    if profile == 'prod_zero_pii':
        svc = service_name if service_name in _VALID_PROD_SERVICE_NAMES else 'veronica-runtime'
        env = environment if environment in _VALID_ENVS else 'production'
    else:
        svc, svc_drop = redact_and_bound_text(service_name or 'veronica-runtime', max_bytes=64)
        svc = svc if (svc and not svc_drop) else 'veronica-runtime'
        env, env_drop = redact_and_bound_text(environment or 'development', max_bytes=64)
        env = env if (env and not env_drop) else 'development'
    return freeze_attrs({
        'service.name': svc,
        'deployment.environment': env,
        'veronica.telemetry.non_authoritative': True,
        'veronica.telemetry.maturity': 'application_internal_prototype',
        'veronica.telemetry.profile': profile,
    })


def _bounded_diag_json(mapping: Dict[str, Any], max_bytes: int = _MAX_LANGFUSE_DIAG_JSON_BYTES) -> Optional[str]:
    """Serialize diagnostic dict strictly within `max_bytes` UTF-8 bytes without slicing JSON."""
    if not mapping:
        return None
    kept: Dict[str, Any] = {}
    for k in sorted(mapping.keys()):
        candidate = dict(kept)
        candidate[k] = mapping[k]
        raw = json.dumps(candidate, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        if len(raw.encode('utf-8')) <= max_bytes:
            kept = candidate
    if not kept:
        return None
    return json.dumps(kept, ensure_ascii=False, separators=(',', ':'), sort_keys=True)


class StandardOtlpProjection:
    """Pure OpenTelemetry / GenAI semantic-convention projection (Jaeger / Tempo / Phoenix)."""

    dialect_name: str = 'standard'

    def project_resource(
        self,
        *,
        service_name: str,
        environment: str,
        profile: str,
    ) -> AttrPairs:
        return _safe_resource_attrs(service_name=service_name, environment=environment, profile=profile)

    def project_span_extras(self, span: TelemetrySpan) -> AttrPairs:
        return ()


class LangfuseV3Projection:
    """Explicit Langfuse v3 OTLP observation projection respecting profile privacy guarantees.

    Maps Veronica spans cleanly to Langfuse v3 OTLP conventions:
    - `langfuse.observation.type`: `generation` | `span` | `event`
    - `langfuse.observation.level`: `DEFAULT` | `WARNING` | `ERROR`
    - `langfuse.observation.status_message`: closed error code (`prod_zero_pii`) or redacted summary
    - `langfuse.observation.model.name`: already-projected catalog-safe model name
    - `langfuse.observation.usage_details`: canonical JSON `{"input":N,"output":M,"total":T}`
    - `langfuse.trace.name`: closed logical root span name
    - `langfuse.observation.input` / `output`: populated ONLY in `dev_whitebox` from already-redacted attrs
    """

    dialect_name: str = 'langfuse_v3'

    def project_resource(
        self,
        *,
        service_name: str,
        environment: str,
        profile: str,
    ) -> AttrPairs:
        return _safe_resource_attrs(service_name=service_name, environment=environment, profile=profile)

    def project_span_extras(self, span: TelemetrySpan) -> AttrPairs:
        amap = attrs_to_dict(span.attributes)
        extras: Dict[str, Any] = {
            'langfuse.observation.type': span.observation_type,
            'langfuse.observation.level': span.level,
        }
        if span.status_message:
            extras['langfuse.observation.status_message'] = span.status_message
        if span.is_root:
            extras['langfuse.trace.name'] = span.name

        if span.observation_type == 'generation':
            model_name = amap.get('gen_ai.response.model') or amap.get('gen_ai.request.model')
            if isinstance(model_name, str) and model_name:
                extras['langfuse.observation.model.name'] = model_name
            in_tok = amap.get('gen_ai.usage.input_tokens')
            out_tok = amap.get('gen_ai.usage.output_tokens')
            tot_tok = amap.get('gen_ai.usage.total_tokens')
            cache_read = amap.get('gen_ai.usage.cache_read.input_tokens')
            has_in = isinstance(in_tok, int) and not isinstance(in_tok, bool) and in_tok >= 0
            has_out = isinstance(out_tok, int) and not isinstance(out_tok, bool) and out_tok >= 0
            has_tot = isinstance(tot_tok, int) and not isinstance(tot_tok, bool) and tot_tok >= 0
            has_cache = isinstance(cache_read, int) and not isinstance(cache_read, bool) and cache_read > 0
            usage_obj: Dict[str, int] = {}
            if has_in:
                eff_cache = min(cache_read, in_tok) if has_cache else 0
                if eff_cache > 0:
                    # Langfuse usage_details buckets are mutually exclusive; `input_cache_read` matches
                    # OpenAI, Anthropic, Gemini, and DeepSeek cache-read pricing tiers in Langfuse v3/v4.
                    usage_obj['input'] = in_tok - eff_cache
                    usage_obj['input_cache_read'] = eff_cache
                else:
                    usage_obj['input'] = in_tok
            if has_out:
                usage_obj['output'] = out_tok
            if has_tot:
                usage_obj['total'] = tot_tok
            elif has_in and has_out:
                usage_obj['total'] = in_tok + out_tok
            if usage_obj:
                extras['langfuse.observation.usage_details'] = json.dumps(
                    usage_obj, separators=(',', ':'), sort_keys=True
                )

        # Structured dev_whitebox diagnostic previews (already redacted in TelemetrySpan & bounded <= 1024B).
        if span.profile == 'dev_whitebox':
            in_diag: Dict[str, Any] = {}
            out_diag: Dict[str, Any] = {}
            for k, v in amap.items():
                if k.startswith('veronica.diag.input.'):
                    in_diag[k.removeprefix('veronica.diag.input.')] = v
                elif k.startswith('veronica.diag.output.'):
                    out_diag[k.removeprefix('veronica.diag.output.')] = v
            in_json = _bounded_diag_json(in_diag)
            if in_json is not None:
                extras['langfuse.observation.input'] = in_json
            out_json = _bounded_diag_json(out_diag)
            if out_json is not None:
                extras['langfuse.observation.output'] = out_json

        return freeze_attrs(extras, max_attrs=16)


class LangfuseV4Projection(LangfuseV3Projection):
    """Explicit Langfuse v4 observations-first OTLP projection respecting profile privacy guarantees.

    Extends the Langfuse OTLP observation mapping for Langfuse v4 (`x-langfuse-ingestion-version: 4`):
    - Propagates `langfuse.session.id` onto every observation in `dev_whitebox` (already tenant-scrubbed
      and redacted in `TelemetrySpan`) to support v4's observations-first filtering without joins.
    - Preserves strict zero-PII closed domains in `prod_zero_pii`.
    """

    dialect_name: str = 'langfuse_v4'

    def project_span_extras(self, span: TelemetrySpan) -> AttrPairs:
        base = dict(super().project_span_extras(span))
        if span.profile == 'dev_whitebox':
            amap = attrs_to_dict(span.attributes)
            sid = amap.get('session.id')
            if (
                isinstance(sid, str)
                and sid
                and not has_any_control_or_format_char(sid)
                and '[REDACTED' not in sid
            ):
                base['langfuse.session.id'] = sid
        return freeze_attrs(base, max_attrs=16)


def is_langfuse_projection(dialect: str) -> bool:
    return str(dialect or '').strip().lower() in ('langfuse_v3', 'langfuse_v4')


def build_otlp_projector(dialect: str) -> OtlpSpanProjector:
    norm = str(dialect or 'standard').strip().lower()
    if norm == 'standard':
        return StandardOtlpProjection()
    if norm == 'langfuse_v3':
        return LangfuseV3Projection()
    if norm == 'langfuse_v4':
        return LangfuseV4Projection()
    raise ValueError(f'otlp-unsupported-projection-dialect:{dialect}')
