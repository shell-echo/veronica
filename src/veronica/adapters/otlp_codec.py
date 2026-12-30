"""Strict OTLP/HTTP JSON v1 wire encoder and partial-success response parser.

Zero external dependencies (pure Python 3.14+ stdlib).
Conforms to OTLP/HTTP JSON protobuf-JSON mapping:
- Envelope: `resourceSpans[].scopeSpans[].spans[]` with explicit instrumentation scope
- `traceId`: 32-char lowercase non-zero hex; `spanId`/`parentSpanId`: 16-char lowercase non-zero hex (root omits `parentSpanId`)
- `startTimeUnixNano`, `endTimeUnixNano`, `events[].timeUnixNano`: decimal strings (`uint64`)
- `kind`: integer enum (INTERNAL=1, SERVER=2, CLIENT=3)
- `status.code`: integer enum (UNSET=0, OK=1, ERROR=2)
- `AnyValue`: checks `bool` BEFORE `int`; encodes `int` as `{"intValue": str(v)}` (signed int64); rejects NaN/Inf
- `attributes`: `KeyValue[]`
"""

from __future__ import annotations

import json
import math
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from veronica.telemetry.model import (
    AttrPairs,
    INT64_MAX,
    INT64_MIN,
    TelemetrySpan,
    is_valid_span_id,
    is_valid_trace_id,
)

OTLP_SCOPE_NAME = 'veronica.telemetry'
OTLP_SCOPE_VERSION = '0.1.0'
UINT64_MAX = (1 << 64) - 1

_SPAN_KIND_ENUM: Mapping[str, int] = {
    'internal': 1,
    'server': 2,
    'client': 3,
}

_STATUS_CODE_ENUM: Mapping[str, int] = {
    'unset': 0,
    'ok': 1,
    'error': 2,
}


def encode_any_value(value: Any) -> Optional[Dict[str, Any]]:
    """Encode a Python scalar or flat scalar sequence into OTLP JSON `AnyValue`."""
    # CRITICAL: check bool BEFORE int because bool is a subclass of int in Python.
    if isinstance(value, bool):
        return {'boolValue': value}
    if isinstance(value, int):
        if INT64_MIN <= value <= INT64_MAX:
            return {'intValue': str(value)}
        return None
    if isinstance(value, float):
        if math.isfinite(value):
            return {'doubleValue': value}
        return None
    if isinstance(value, str):
        return {'stringValue': value}
    if isinstance(value, (list, tuple)):
        if not value:
            return {'arrayValue': {'values': []}}
        encoded_items = []
        expected_key: Optional[str] = None
        for item in value:
            if isinstance(item, (list, tuple)):
                return None
            ev = encode_any_value(item)
            if ev is None:
                return None
            key = next(iter(ev.keys()))
            if expected_key is None:
                expected_key = key
            elif key != expected_key:
                # Enforce homogeneous OTLP array element types (P1-11).
                return None
            encoded_items.append(ev)
        return {'arrayValue': {'values': encoded_items}}
    return None


def encode_key_values(pairs: Iterable[Tuple[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for k, v in pairs:
        ks = str(k).strip()
        if not ks:
            continue
        av = encode_any_value(v)
        if av is not None:
            out.append({'key': ks, 'value': av})
    return out


def _uint64_nano_str(value: int) -> Optional[str]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > UINT64_MAX:
        return None
    return str(value)


def encode_otlp_span(
    span: TelemetrySpan,
    *,
    extra_attributes: AttrPairs = (),
) -> Optional[Dict[str, Any]]:
    """Encode a single `TelemetrySpan` to an OTLP JSON `Span` dict."""
    if not is_valid_trace_id(span.trace_id) or not is_valid_span_id(span.span_id):
        return None
    start_str = _uint64_nano_str(span.start_time_unix_nano)
    end_ns = max(span.start_time_unix_nano, span.end_time_unix_nano) if isinstance(span.start_time_unix_nano, int) and isinstance(span.end_time_unix_nano, int) else -1
    end_str = _uint64_nano_str(end_ns)
    if start_str is None or end_str is None:
        return None
    merged_attrs: Dict[str, Any] = {k: v for k, v in span.attributes}
    for k, v in extra_attributes:
        merged_attrs[k] = v

    obj: Dict[str, Any] = {
        'traceId': span.trace_id,
        'spanId': span.span_id,
        'name': span.name,
        'kind': _SPAN_KIND_ENUM.get(span.kind, 1),
        'startTimeUnixNano': start_str,
        'endTimeUnixNano': end_str,
        'attributes': encode_key_values(sorted(merged_attrs.items())),
        'status': {
            'code': _STATUS_CODE_ENUM.get(span.status_code, 0),
        },
    }
    if span.status_message:
        obj['status']['message'] = span.status_message
    if not span.is_root and span.parent_span_id and is_valid_span_id(span.parent_span_id):
        obj['parentSpanId'] = span.parent_span_id

    if span.events:
        ev_list = []
        for ev in span.events:
            ev_ts = _uint64_nano_str(max(span.start_time_unix_nano, ev.time_unix_nano))
            if ev_ts is None:
                continue
            ev_list.append({
                'name': ev.name,
                'timeUnixNano': ev_ts,
                'attributes': encode_key_values(ev.attributes),
            })
        if ev_list:
            obj['events'] = ev_list

    if span.links:
        encoded_links = []
        for lk in span.links:
            if is_valid_trace_id(lk.trace_id) and is_valid_span_id(lk.span_id):
                encoded_links.append({
                    'traceId': lk.trace_id,
                    'spanId': lk.span_id,
                    'attributes': encode_key_values(lk.attributes),
                })
        if encoded_links:
            obj['links'] = encoded_links
    return obj


def encode_otlp_trace_request_with_counts(
    spans_with_extras: Sequence[Tuple[TelemetrySpan, AttrPairs]],
    *,
    resource_attributes: AttrPairs,
    scope_name: str = OTLP_SCOPE_NAME,
    scope_version: str = OTLP_SCOPE_VERSION,
) -> Tuple[Dict[str, Any], int, int]:
    """Encode batch and return `(request_dict, encoded_count, skipped_count)` (P1-11)."""
    encoded_spans: List[Dict[str, Any]] = []
    skipped = 0
    for sp, extra in spans_with_extras:
        es = encode_otlp_span(sp, extra_attributes=extra)
        if es is not None:
            encoded_spans.append(es)
        else:
            skipped += 1
    req = {
        'resourceSpans': [
            {
                'resource': {
                    'attributes': encode_key_values(resource_attributes),
                },
                'scopeSpans': [
                    {
                        'scope': {
                            'name': str(scope_name),
                            'version': str(scope_version),
                        },
                        'spans': encoded_spans,
                    }
                ],
            }
        ]
    }
    return req, len(encoded_spans), skipped


def encode_otlp_trace_request(
    spans_with_extras: Sequence[Tuple[TelemetrySpan, AttrPairs]],
    *,
    resource_attributes: AttrPairs,
    scope_name: str = OTLP_SCOPE_NAME,
    scope_version: str = OTLP_SCOPE_VERSION,
) -> Dict[str, Any]:
    """Encode a batch of projected spans into an OTLP `ExportTraceServiceRequest` JSON dict."""
    req, _, _ = encode_otlp_trace_request_with_counts(
        spans_with_extras,
        resource_attributes=resource_attributes,
        scope_name=scope_name,
        scope_version=scope_version,
    )
    return req


def serialize_otlp_payload(request_dict: Mapping[str, Any]) -> bytes:
    """Serialize an OTLP JSON dict into compact UTF-8 bytes rejecting NaN/Infinity."""
    return json.dumps(
        request_dict,
        ensure_ascii=False,
        separators=(',', ':'),
        allow_nan=False,
    ).encode('utf-8')


def parse_otlp_partial_success_strict(response_body: bytes) -> Tuple[int, str, bool]:
    """Parse OTLP HTTP 200 body returning `(rejected_spans, error_message, is_valid_response)`.

    Distinguishes valid empty body / `{}` from malformed JSON or invalid `rejectedSpans` types (P1-9/P1-11).
    """
    if not response_body or not response_body.strip():
        return 0, '', True
    try:
        parsed = json.loads(response_body.decode('utf-8', 'strict'))
    except Exception:
        return 0, 'invalid_json', False
    if not isinstance(parsed, Mapping):
        return 0, 'invalid_response_type', False
    ps = parsed.get('partialSuccess')
    if ps is None:
        return 0, '', True
    if not isinstance(ps, Mapping):
        return 0, 'invalid_partial_success', False
    raw_rej = ps.get('rejectedSpans', 0)
    if isinstance(raw_rej, bool):
        return 0, 'invalid_rejected_spans', False
    if isinstance(raw_rej, int):
        if raw_rej < 0 or raw_rej > INT64_MAX:
            return 0, 'invalid_rejected_spans', False
        rejected = raw_rej
    elif isinstance(raw_rej, str):
        if not raw_rej.isascii():
            return 0, 'invalid_rejected_spans', False
        s = raw_rej.strip()
        if not s or len(s) > 19 or not s.isdigit():
            return 0, 'invalid_rejected_spans', False
        rejected = int(s)
        if rejected < 0 or rejected > INT64_MAX:
            return 0, 'invalid_rejected_spans', False
    else:
        return 0, 'invalid_rejected_spans', False
    msg = str(ps.get('errorMessage') or '')[:128]
    return rejected, msg, True


def parse_otlp_partial_success(response_body: bytes) -> Tuple[int, str]:
    """Backward-compatible wrapper returning `(rejected_spans_count, error_message_code)`."""
    rejected, msg, valid = parse_otlp_partial_success_strict(response_body)
    return (rejected, msg) if valid else (0, msg)
