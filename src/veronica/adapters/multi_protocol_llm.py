"""Zero-dependency native multi-vendor LLM wire protocol adapters.

Implements pure-stdlib HTTP + SSE streaming adapters over Veronica's pinned-egress
SSRF boundary (`PinnedEgressHttpClient` + `SafeEgressPolicy`):
  1. `OpenAIResponsesHttpAdapter` (`wire_protocol='openai_responses'`)
  2. `AnthropicMessagesHttpAdapter` (`wire_protocol='anthropic_messages'`)
  3. `GeminiGenerateHttpAdapter` (`wire_protocol='gemini_generate'`)

All adapters normalize into Veronica's vendor-neutral `LlmCompletionResponse` and
`LlmStreamEvent` DTOs while enforcing BP03R1 pre-inference retry bounds, strict
usage accounting (never coercing missing/invalid usage to zero), strict terminal-state
validation (never converting failed or truncated responses into executable tool calls),
and BP03R2 provenance-bound reasoning & native continuation-signature isolation.
"""
from __future__ import annotations

import base64
from dataclasses import replace as dc_replace
import json
import re
import threading
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple
from urllib import parse as urlparse

from veronica.adapters.llm_wire_core import (
    DEFAULT_LLM_MAX_RESPONSE_BYTES,
    DEFAULT_LLM_MAX_STREAM_BYTES,
    DEFAULT_LLM_TIMEOUT_SECONDS,
    DEFAULT_MODEL_COMPATIBILITY,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderError,
    LlmStreamEvent,
    LlmToolCall,
    LlmUsageRecord,
    MAX_REASONING_OPAQUE_BYTES,
    ModelCompatibility,
    ToolCallChunkAggregator,
    _MAX_RATE_LIMIT_RETRIES_DEFAULT,
    _build_normalized_response,
    _check_json_depth,
    _extract_cached_prompt_tokens,
    _format_http_provider_error,
    _parse_retry_after_seconds,
    _reject_nonfinite_json,
    _sleep_cancelable,
    _translate_egress_error,
    _validate_base_url,
    build_llm_egress_policy,
    iter_sse_events,
)
from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
)
from veronica.adapters.vision_boundary import ImageNotDispatched, _current as _vision_ctx, checked_image

_SAFE_MODEL_PATH_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z')
_ANTHROPIC_VERSION_DEFAULT = '2023-06-01'
_ANTHROPIC_VALID_STOP_REASONS = frozenset(('end_turn', 'tool_use', 'max_tokens', 'stop_sequence', 'pause_turn'))
_GEMINI_VALID_FINISH_REASONS = frozenset(('STOP', 'MAX_TOKENS'))
_OPENAI_RESPONSES_POST_TERMINAL_ALLOWLIST = frozenset(('keepalive', 'ping'))


def _bound_opaque_str(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(payload, separators=(',', ':'), ensure_ascii=False)
    if len(encoded.encode('utf-8')) > MAX_REASONING_OPAQUE_BYTES:
        return ''
    return encoded


def _strict_nonneg_int(val: Any, field: str, *, required: bool) -> Optional[int]:
    """Validate a strict non-negative integer usage field (rejecting bools, floats, strings, negatives)."""
    if val is None:
        if required:
            raise LlmProviderError(f'llm-provider-missing-usage:{field}')
        return None
    if type(val) is not int or val < 0:
        raise LlmProviderError(f'llm-provider-invalid-usage-counts:{field}')
    return val


def _parse_openai_responses_usage(raw_usage: Any, *, provider_id: str, model: str) -> LlmUsageRecord:
    if type(raw_usage) is not dict:
        raise LlmProviderError('llm-provider-missing-usage')
    raw_in = raw_usage.get('input_tokens') if 'input_tokens' in raw_usage else raw_usage.get('prompt_tokens')
    raw_out = raw_usage.get('output_tokens') if 'output_tokens' in raw_usage else raw_usage.get('completion_tokens')
    in_tok = _strict_nonneg_int(raw_in, 'input_tokens', required=True)
    out_tok = _strict_nonneg_int(raw_out, 'output_tokens', required=True)
    assert in_tok is not None and out_tok is not None
    raw_tot = raw_usage.get('total_tokens')
    if raw_tot is not None:
        tot_tok = _strict_nonneg_int(raw_tot, 'total_tokens', required=True)
        assert tot_tok is not None
        if tot_tok < in_tok + out_tok:
            raise LlmProviderError('llm-provider-usage-underflow')
    else:
        tot_tok = in_tok + out_tok
    return LlmUsageRecord(
        prompt_tokens=in_tok,
        completion_tokens=out_tok,
        total_tokens=tot_tok,
        provider_id=provider_id,
        model=model,
        cached_prompt_tokens=_extract_cached_prompt_tokens(raw_usage, in_tok),
    )


def _parse_anthropic_input_tokens(raw_usage: Any) -> int:
    if type(raw_usage) is not dict:
        raise LlmProviderError('llm-provider-missing-usage')
    base_in = _strict_nonneg_int(raw_usage.get('input_tokens'), 'input_tokens', required=True)
    cc_in = _strict_nonneg_int(raw_usage.get('cache_creation_input_tokens'), 'cache_creation_input_tokens', required=False) or 0
    cr_in = _strict_nonneg_int(raw_usage.get('cache_read_input_tokens'), 'cache_read_input_tokens', required=False) or 0
    assert base_in is not None
    return base_in + cc_in + cr_in


def _parse_anthropic_sync_usage(raw_usage: Any, *, provider_id: str, model: str) -> LlmUsageRecord:
    in_tok = _parse_anthropic_input_tokens(raw_usage)
    out_tok = _strict_nonneg_int(raw_usage.get('output_tokens'), 'output_tokens', required=True)
    assert out_tok is not None
    return LlmUsageRecord(
        prompt_tokens=in_tok,
        completion_tokens=out_tok,
        total_tokens=in_tok + out_tok,
        provider_id=provider_id,
        model=model,
        cached_prompt_tokens=_extract_cached_prompt_tokens(raw_usage, in_tok),
    )


def _parse_gemini_usage(raw_um: Any, *, provider_id: str, model: str) -> LlmUsageRecord:
    if type(raw_um) is not dict:
        raise LlmProviderError('llm-provider-missing-usage')
    in_tok = _strict_nonneg_int(raw_um.get('promptTokenCount'), 'promptTokenCount', required=True)
    cand_tok = _strict_nonneg_int(raw_um.get('candidatesTokenCount'), 'candidatesTokenCount', required=False)
    thought_tok = _strict_nonneg_int(raw_um.get('thoughtsTokenCount'), 'thoughtsTokenCount', required=False)
    tot_raw = _strict_nonneg_int(raw_um.get('totalTokenCount'), 'totalTokenCount', required=False)
    assert in_tok is not None
    if cand_tok is None and thought_tok is None and tot_raw is None:
        raise LlmProviderError('llm-provider-missing-usage:candidatesTokenCount')
    out_tok = (cand_tok or 0) + (thought_tok or 0)
    if tot_raw is not None:
        if tot_raw < in_tok + out_tok:
            raise LlmProviderError('llm-provider-usage-underflow')
        tot_tok = tot_raw
    else:
        tot_tok = in_tok + out_tok
    return LlmUsageRecord(
        prompt_tokens=in_tok,
        completion_tokens=out_tok,
        total_tokens=tot_tok,
        provider_id=provider_id,
        model=model,
        cached_prompt_tokens=_extract_cached_prompt_tokens(raw_um, in_tok),
    )


def _parse_opaque_continuation(
    msg: LlmMessage,
    *,
    expected_protocol: str,
    provider_id: str,
    model_id: str,
    compat: ModelCompatibility,
) -> Optional[dict]:
    """Return parsed opaque native continuation payload ONLY on strict BP03R2 provenance match."""
    if compat.reasoning_replay == 'disabled' or not msg.reasoning_opaque:
        return None
    if (
        not msg.reasoning_provider_id
        or not msg.reasoning_model_id
        or msg.reasoning_provider_id != provider_id
        or msg.reasoning_model_id != model_id
    ):
        return None
    try:
        obj = json.loads(msg.reasoning_opaque)
    except ValueError:
        return None
    if type(obj) is not dict or obj.get('protocol') != expected_protocol:
        return None
    return obj


def _resolve_verified_images(message: LlmMessage, model: str, provider_id: str) -> List[Tuple[str, str]]:
    """Resolve admitted `ImageRef`s via active `image_scope` into `(media_type, base64_data)` tuples."""
    if not message.image_refs:
        return []
    scope = _vision_ctx.get()
    resolver = scope[0] if scope else None
    if resolver is None:
        raise ImageNotDispatched('vision-no-authority')
    out: List[Tuple[str, str]] = []
    for ref in message.image_refs:
        try:
            row, raw = resolver(ref, model, provider_id)
            checked_image(ref, row, raw)
        except Exception as exc:
            raise ImageNotDispatched('vision-not-dispatched') from exc
        out.append((str(row['media_type']), base64.b64encode(raw).decode('ascii')))
    return out


def _thinking_budget_for_effort(effort: str, max_tokens: int) -> int:
    ratios = {'low': 0.25, 'medium': 0.50, 'high': 0.70}
    ratio = ratios.get(effort, 0.40)
    upper = max(1024, max_tokens - 256)
    return max(1024, min(upper, int(max_tokens * ratio)))


class _PinnedProtocolHttpBase:
    """Shared pinned-egress HTTP/SSE transport with bounded pre-inference 429 retry."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: Optional[str] = None,
        provider_id: str = 'custom-provider',
        timeout_seconds: float = DEFAULT_LLM_TIMEOUT_SECONDS,
        max_response_bytes: int = DEFAULT_LLM_MAX_RESPONSE_BYTES,
        max_stream_bytes: int = DEFAULT_LLM_MAX_STREAM_BYTES,
        allow_unauthenticated: bool = False,
        egress_policy: Optional[SafeEgressPolicy] = None,
        max_rate_limit_retries: int = _MAX_RATE_LIMIT_RETRIES_DEFAULT,
    ) -> None:
        self._base_url = _validate_base_url(base_url)
        if not allow_unauthenticated and (not isinstance(api_key, str) or not api_key.strip()):
            raise ValueError('llm-provider-missing-api-key')
        self._api_key = api_key.strip() if isinstance(api_key, str) and api_key.strip() else None
        self._provider_id = provider_id.strip() or 'custom-provider'
        self._timeout_seconds = float(timeout_seconds)
        self._max_response_bytes = int(max_response_bytes)
        self._max_stream_bytes = int(max_stream_bytes)
        self._max_rate_limit_retries = max(0, min(int(max_rate_limit_retries), 3))
        self._egress_policy = egress_policy or build_llm_egress_policy(
            self._base_url,
            timeout_seconds=self._timeout_seconds,
            max_response_bytes=self._max_response_bytes,
        )
        self._stream_egress_policy = dc_replace(
            self._egress_policy,
            max_response_bytes=self._max_stream_bytes,
        )
        self._http_client = PinnedEgressHttpClient(self._egress_policy)
        self._stream_client = PinnedEgressHttpClient(self._stream_egress_policy)

    def provider_name(self) -> str:
        return self._provider_id

    def _post_json(self, url: str, headers: Dict[str, str], payload: dict) -> dict:
        body = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        raw_resp = b''
        for attempt in range(self._max_rate_limit_retries + 1):
            try:
                with self._http_client.request_stream(
                    'POST',
                    url,
                    body=body,
                    headers=headers,
                    timeout=self._timeout_seconds,
                    max_bytes=self._max_response_bytes,
                    chunk_size=65536,
                ) as (status, resp_headers, body_iter):
                    chunks: List[bytes] = []
                    total = 0
                    for chunk in body_iter:
                        total += len(chunk)
                        if status >= 400:
                            if total <= 4096:
                                chunks.append(chunk)
                            if total >= 4096:
                                break
                            continue
                        if total > self._max_response_bytes:
                            raise LlmProviderError('llm-provider-response-too-large')
                        chunks.append(chunk)
                    raw_resp = b''.join(chunks)
                    if status == 429 and attempt < self._max_rate_limit_retries:
                        _sleep_cancelable(_parse_retry_after_seconds(resp_headers, attempt), None)
                        continue
                    if status < 200 or status >= 300:
                        raise LlmProviderError(_format_http_provider_error(status, raw_resp[:4096]))
                    break
            except LlmProviderError:
                raise
            except SandboxEgressError as exc:
                raise _translate_egress_error(exc) from None
            except Exception as exc:
                raise LlmProviderError(f'llm-provider-transport-error:{type(exc).__name__}') from None
        try:
            doc = json.loads(raw_resp.decode('utf-8'), parse_constant=_reject_nonfinite_json)
            _check_json_depth(doc, max_depth=64)
        except Exception as exc:
            raise LlmProviderError('llm-provider-invalid-json') from exc
        if type(doc) is not dict:
            raise LlmProviderError('llm-provider-invalid-json')
        return doc

    def _open_sse_stream(
        self,
        url: str,
        headers: Dict[str, str],
        payload: dict,
        *,
        cancel_event: Optional[threading.Event] = None,
    ):
        body = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        for attempt in range(self._max_rate_limit_retries + 1):
            if cancel_event is not None and cancel_event.is_set():
                raise LlmProviderError('llm-provider-stream-cancelled')
            try:
                status, resp_headers, body_iter, close_fn = self._stream_client.open_pinned_stream(
                    'POST',
                    url,
                    body=body,
                    headers=headers,
                    timeout=self._timeout_seconds,
                    max_bytes=self._max_stream_bytes,
                    chunk_size=16384,
                    incremental=True,
                )
            except SandboxEgressError as exc:
                raise _translate_egress_error(exc) from None
            except Exception as exc:
                raise LlmProviderError(f'llm-provider-transport-error:{type(exc).__name__}') from None
            if status < 200 or status >= 300:
                err_chunks: List[bytes] = []
                got = 0
                try:
                    for piece in body_iter:
                        err_chunks.append(piece)
                        got += len(piece)
                        if got >= 4096:
                            break
                except Exception:
                    pass
                finally:
                    close_fn()
                if status == 429 and attempt < self._max_rate_limit_retries:
                    if _sleep_cancelable(_parse_retry_after_seconds(resp_headers, attempt), cancel_event):
                        raise LlmProviderError('llm-provider-stream-cancelled')
                    continue
                raise LlmProviderError(_format_http_provider_error(status, b''.join(err_chunks)[:4096]))
            return body_iter, close_fn
        raise LlmProviderError('llm-provider-http-error:429')


# ---------------------------------------------------------------------------
# 1. OpenAI Responses API (`/responses`)
# ---------------------------------------------------------------------------


def build_openai_responses_wire_payload(
    request: LlmCompletionRequest,
    *,
    provider_id: str,
    compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    stream: bool = False,
) -> dict:
    """Project `LlmCompletionRequest` into OpenAI Responses API wire format."""
    instructions_parts: List[str] = []
    input_items: List[dict] = []
    for msg in request.messages:
        if msg.role == 'system':
            if msg.content:
                instructions_parts.append(msg.content)
            continue
        if msg.role == 'tool':
            input_items.append({
                'type': 'function_call_output',
                'call_id': msg.tool_call_id,
                'output': msg.content,
            })
            continue
        if msg.role == 'assistant':
            if msg.content:
                input_items.append({
                    'type': 'message',
                    'role': 'assistant',
                    'content': [{'type': 'output_text', 'text': msg.content}],
                })
            for tc in msg.tool_calls:
                input_items.append({
                    'type': 'function_call',
                    'call_id': tc.call_id,
                    'name': tc.name,
                    'arguments': tc.arguments_json,
                })
            continue
        # User message (with optional admitted images)
        imgs = _resolve_verified_images(msg, request.model, provider_id)
        if imgs:
            content_parts: List[dict] = [{'type': 'input_text', 'text': msg.content}]
            for media_type, b64 in imgs:
                content_parts.append({
                    'type': 'input_image',
                    'image_url': f'data:{media_type};base64,{b64}',
                    'detail': 'low',
                })
            input_items.append({'type': 'message', 'role': 'user', 'content': content_parts})
        else:
            input_items.append({
                'type': 'message',
                'role': 'user',
                'content': [{'type': 'input_text', 'text': msg.content}],
            })

    payload: dict = {
        'model': request.model,
        'input': input_items,
        'max_output_tokens': request.max_tokens,
    }
    if instructions_parts:
        payload['instructions'] = '\n\n'.join(instructions_parts)
    if compat.temperature_policy != 'omitted' and request.temperature is not None:
        payload['temperature'] = float(request.temperature)
    if stream:
        payload['stream'] = True
    if request.tools and compat.supports_tools:
        payload['tools'] = [
            {
                'type': 'function',
                'name': t.name,
                'description': t.description,
                'parameters': json.loads(t.parameters_json),
            }
            for t in request.tools
        ]
        payload['tool_choice'] = 'auto'
    if request.response_format == 'json_object':
        payload['text'] = {'format': {'type': 'json_object'}}
    if request.reasoning_effort and compat.supports_reasoning_effort:
        payload['reasoning'] = {'effort': request.reasoning_effort}
    if request.prompt_cache_key and compat.prompt_cache_mode == 'cache_key':
        payload['prompt_cache_key'] = request.prompt_cache_key
    return payload


class OpenAIResponsesHttpAdapter(_PinnedProtocolHttpBase):
    """Pure-stdlib OpenAI Responses API (`/responses`) sync + SSE adapter."""

    def _headers(self, *, stream: bool = False) -> Dict[str, str]:
        hdrs = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream' if stream else 'application/json',
        }
        if self._api_key:
            hdrs['Authorization'] = f'Bearer {self._api_key}'
        return hdrs

    def complete(
        self,
        request: LlmCompletionRequest,
        *,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> LlmCompletionResponse:
        payload = build_openai_responses_wire_payload(
            request, provider_id=self._provider_id, compat=compat, stream=False
        )
        doc = self._post_json(f'{self._base_url}/responses', self._headers(stream=False), payload)
        return self._parse_response_doc(doc, request.model, compat)

    def _parse_response_doc(self, doc: dict, fallback_model: str, compat: ModelCompatibility) -> LlmCompletionResponse:
        if doc.get('error') is not None:
            raise LlmProviderError('llm-provider-response-failed:responses_error')
        raw_status = doc.get('status')
        status = str(raw_status).strip().lower() if isinstance(raw_status, str) else ''
        if status not in ('completed', 'incomplete'):
            raise LlmProviderError(f'llm-provider-response-failed:{status or "missing_status"}')
        truncated = status == 'incomplete'

        text_parts: List[str] = []
        reasoning_parts: List[str] = []
        tool_calls: List[LlmToolCall] = []
        for item in doc.get('output') or ():
            if not isinstance(item, dict):
                continue
            itype = item.get('type')
            if itype == 'message':
                for part in item.get('content') or ():
                    if isinstance(part, dict) and part.get('type') in ('output_text', 'text'):
                        txt = part.get('text')
                        if isinstance(txt, str):
                            text_parts.append(txt)
            elif itype == 'function_call' and not truncated:
                cid = str(item.get('call_id') or item.get('id') or '').strip()
                name = str(item.get('name') or '').strip()
                raw_args = item.get('arguments')
                args_str = raw_args if isinstance(raw_args, str) else json.dumps(raw_args or {}, separators=(',', ':'))
                if cid and name:
                    try:
                        tool_calls.append(LlmToolCall(call_id=cid, name=name, arguments_json=args_str))
                    except ValueError as exc:
                        raise LlmProviderError(f'llm-provider-invalid-tool-calls:{exc}') from exc
            elif itype == 'reasoning' and compat.capture_reasoning:
                for sm in item.get('summary') or ():
                    if isinstance(sm, dict) and isinstance(sm.get('text'), str):
                        reasoning_parts.append(sm['text'])
        if not text_parts and isinstance(doc.get('output_text'), str):
            text_parts.append(doc['output_text'])
        model_out = str(doc.get('model') or fallback_model)
        usage_rec = _parse_openai_responses_usage(doc.get('usage'), provider_id=self._provider_id, model=model_out)
        if truncated:
            finish = 'length'
            tool_calls = []
        elif tool_calls:
            finish = 'tool_calls'
        else:
            finish = 'stop'
        return _build_normalized_response(
            content=''.join(text_parts),
            finish_reason=finish,
            model=model_out,
            provider_id=self._provider_id,
            prompt_tokens=usage_rec.prompt_tokens,
            completion_tokens=usage_rec.completion_tokens,
            total_tokens=usage_rec.total_tokens,
            tool_calls=tuple(tool_calls),
            reasoning_content=''.join(reasoning_parts) if compat.capture_reasoning else '',
            cached_prompt_tokens=usage_rec.cached_prompt_tokens,
        )

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        payload = build_openai_responses_wire_payload(
            request, provider_id=self._provider_id, compat=compat, stream=True
        )
        body_iter, close_fn = self._open_sse_stream(
            f'{self._base_url}/responses', self._headers(stream=True), payload, cancel_event=cancel_event
        )
        agg = ToolCallChunkAggregator()
        open_fc_items: Dict[str, int] = {}
        closed_fc_items: set[str] = set()
        args_done_items: set[str] = set()
        tc_has_args: Dict[int, bool] = {}
        next_tc_idx = 0
        text_buf: List[str] = []
        reasoning_buf: List[str] = []
        final_model = request.model
        final_usage: Optional[LlmUsageRecord] = None
        finish_reason = 'stop'
        completed_seen = False
        saw_truncated = False
        try:
            for sse_ev in iter_sse_events(
                body_iter,
                max_total_bytes=self._max_stream_bytes,
                cancel_event=cancel_event,
                close_on_cancel=close_fn,
            ):
                ev_name = str(sse_ev.get('event') or '')
                data = str(sse_ev.get('data') or '')
                if not data or data == '[DONE]':
                    if data == '[DONE]':
                        break
                    continue
                try:
                    chunk = json.loads(data, parse_constant=_reject_nonfinite_json)
                    _check_json_depth(chunk, max_depth=64)
                except Exception as exc:
                    raise LlmProviderError('llm-provider-invalid-sse-json') from exc
                if not isinstance(chunk, dict):
                    raise LlmProviderError('llm-provider-protocol-error:non-object-sse-payload')
                ctype = str(chunk.get('type') or ev_name or '')
                if completed_seen:
                    # R4-H1: Check terminal state BEFORE stream-failed/error handlers so post-terminal
                    # events are strictly classified as protocol errors unless allowlisted.
                    if ctype not in _OPENAI_RESPONSES_POST_TERMINAL_ALLOWLIST:
                        raise LlmProviderError(f'llm-provider-protocol-error:post-terminal:{ctype}')
                    continue
                if ctype in ('response.failed', 'response.cancelled', 'error') or chunk.get('error') is not None:
                    raise LlmProviderError(f'llm-provider-stream-failed:{ctype or "error"}')
                if ctype == 'response.output_text.delta':
                    delta = chunk.get('delta')
                    if isinstance(delta, str) and delta:
                        text_buf.append(delta)
                        yield LlmStreamEvent(
                            event_type='text_delta',
                            text_delta=delta,
                            model=final_model,
                            provider_id=self._provider_id,
                            stream_mode='incremental',
                        )
                elif ctype in ('response.reasoning_summary_text.delta', 'response.reasoning_text.delta'):
                    delta = chunk.get('delta')
                    if isinstance(delta, str) and delta and compat.capture_reasoning:
                        reasoning_buf.append(delta)
                        yield LlmStreamEvent(
                            event_type='thinking_delta',
                            thinking_delta=delta,
                            expose_reasoning=compat.expose_reasoning_to_client,
                            model=final_model,
                            provider_id=self._provider_id,
                            stream_mode='incremental',
                        )
                elif ctype == 'response.output_item.added':
                    item = chunk.get('item')
                    if isinstance(item, dict) and item.get('type') == 'function_call':
                        raw_item_id = item.get('id')
                        if not isinstance(raw_item_id, str) or not raw_item_id.strip():
                            raise LlmProviderError('llm-provider-protocol-error:missing-item-id')
                        item_id = raw_item_id.strip()
                        if item_id in open_fc_items or item_id in closed_fc_items:
                            raise LlmProviderError('llm-provider-protocol-error:duplicate-item-id')
                        raw_cid = item.get('call_id')
                        cid = raw_cid.strip() if isinstance(raw_cid, str) and raw_cid.strip() else item_id
                        raw_name = item.get('name')
                        if not isinstance(raw_name, str) or not raw_name.strip():
                            raise LlmProviderError('llm-provider-protocol-error:missing-function-name')
                        name = raw_name.strip()
                        idx = next_tc_idx
                        next_tc_idx += 1
                        open_fc_items[item_id] = idx
                        tc_has_args[idx] = False
                        agg.add_delta(slot_key=(idx,), tool_call_id=cid, name=name, arguments_delta='')
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            tool_call_index=idx,
                            tool_call_id=cid,
                            tool_name=name,
                            arguments_delta='',
                            model=final_model,
                            provider_id=self._provider_id,
                            stream_mode='incremental',
                        )
                elif ctype == 'response.function_call_arguments.delta':
                    raw_item_id = chunk.get('item_id')
                    if not isinstance(raw_item_id, str) or not raw_item_id.strip() or raw_item_id.strip() not in open_fc_items:
                        raise LlmProviderError('llm-provider-protocol-error:unknown-or-closed-item-id')
                    item_id = raw_item_id.strip()
                    if item_id in args_done_items:
                        raise LlmProviderError('llm-provider-protocol-error:arguments-already-done')
                    raw_delta = chunk.get('delta')
                    if raw_delta is not None and not isinstance(raw_delta, str):
                        raise LlmProviderError('llm-provider-protocol-error:invalid-arguments-delta')
                    idx = open_fc_items[item_id]
                    arg_d = raw_delta or ''
                    if arg_d:
                        tc_has_args[idx] = True
                        agg.add_delta(slot_key=(idx,), arguments_delta=arg_d)
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            tool_call_index=idx,
                            arguments_delta=arg_d,
                            model=final_model,
                            provider_id=self._provider_id,
                            stream_mode='incremental',
                        )
                elif ctype == 'response.function_call_arguments.done':
                    raw_item_id = chunk.get('item_id')
                    if not isinstance(raw_item_id, str) or not raw_item_id.strip() or raw_item_id.strip() not in open_fc_items:
                        raise LlmProviderError('llm-provider-protocol-error:unknown-or-closed-item-id')
                    item_id = raw_item_id.strip()
                    if item_id in args_done_items:
                        raise LlmProviderError('llm-provider-protocol-error:duplicate-arguments-done')
                    args_done_items.add(item_id)
                    done_args = chunk.get('arguments')
                    if done_args is not None and not isinstance(done_args, str):
                        raise LlmProviderError('llm-provider-protocol-error:invalid-arguments')
                    idx = open_fc_items[item_id]
                    if not tc_has_args.get(idx):
                        arg_s = done_args if isinstance(done_args, str) and done_args.strip() else '{}'
                        tc_has_args[idx] = True
                        agg.add_delta(slot_key=(idx,), arguments_delta=arg_s)
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            tool_call_index=idx,
                            arguments_delta=arg_s,
                            model=final_model,
                            provider_id=self._provider_id,
                            stream_mode='incremental',
                        )
                elif ctype == 'response.output_item.done':
                    item = chunk.get('item')
                    if isinstance(item, dict) and item.get('type') == 'function_call':
                        raw_item_id = item.get('id')
                        if not isinstance(raw_item_id, str) or not raw_item_id.strip() or raw_item_id.strip() not in open_fc_items:
                            raise LlmProviderError('llm-provider-protocol-error:unknown-or-closed-item-id')
                        item_id = raw_item_id.strip()
                        fallback_args = item.get('arguments')
                        if fallback_args is not None and not isinstance(fallback_args, str):
                            raise LlmProviderError('llm-provider-protocol-error:invalid-arguments')
                        idx = open_fc_items.pop(item_id)
                        closed_fc_items.add(item_id)
                        args_done_items.add(item_id)
                        if not tc_has_args.get(idx):
                            arg_s = fallback_args if isinstance(fallback_args, str) and fallback_args.strip() else '{}'
                            tc_has_args[idx] = True
                            agg.add_delta(slot_key=(idx,), arguments_delta=arg_s)
                            yield LlmStreamEvent(
                                event_type='tool_call_delta',
                                tool_call_index=idx,
                                arguments_delta=arg_s,
                                model=final_model,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                elif ctype in ('response.completed', 'response.incomplete'):
                    resp_obj = chunk.get('response') if isinstance(chunk.get('response'), dict) else chunk
                    if resp_obj.get('error') is not None:
                        raise LlmProviderError('llm-provider-stream-failed:responses_error')
                    expected_status = 'incomplete' if ctype == 'response.incomplete' else 'completed'
                    raw_status = resp_obj.get('status')
                    resp_status = (
                        str(raw_status).strip().lower()
                        if raw_status is not None and str(raw_status).strip()
                        else expected_status
                    )
                    if resp_status not in ('completed', 'incomplete'):
                        raise LlmProviderError(f'llm-provider-stream-failed:{resp_status}')
                    if resp_status != expected_status:
                        raise LlmProviderError(
                            f'llm-provider-protocol-error:terminal-status-mismatch:{ctype}:{resp_status}'
                        )
                    is_incomplete = (ctype == 'response.incomplete')
                    if not is_incomplete and open_fc_items:
                        raise LlmProviderError('llm-provider-protocol-error:unclosed-function-call')
                    completed_seen = True
                    if isinstance(resp_obj.get('model'), str) and resp_obj['model']:
                        final_model = resp_obj['model']
                    raw_u = resp_obj.get('usage')
                    if raw_u is not None:
                        final_usage = _parse_openai_responses_usage(raw_u, provider_id=self._provider_id, model=final_model)
                    if is_incomplete:
                        saw_truncated = True
                        finish_reason = 'length'
        finally:
            close_fn()
        if not completed_seen:
            raise LlmProviderError('llm-provider-stream-incomplete')
        if saw_truncated or finish_reason == 'length':
            finish_reason = 'length'
            tcs: Tuple[LlmToolCall, ...] = ()
        else:
            if open_fc_items:
                raise LlmProviderError('llm-provider-protocol-error:unclosed-function-call')
            tcs = agg.finalize() if agg.has_pending() else ()
            if tcs:
                finish_reason = 'tool_calls'
        content_s = ''.join(text_buf)
        reasoning_s = ''.join(reasoning_buf) if compat.capture_reasoning else ''
        resp_digest = ''
        if final_usage is not None:
            norm = _build_normalized_response(
                content=content_s,
                finish_reason=finish_reason,
                model=final_model,
                provider_id=self._provider_id,
                prompt_tokens=final_usage.prompt_tokens,
                completion_tokens=final_usage.completion_tokens,
                total_tokens=final_usage.total_tokens,
                tool_calls=tcs,
                reasoning_content=reasoning_s,
                cached_prompt_tokens=final_usage.cached_prompt_tokens,
            )
            resp_digest = norm.response_digest
            yield LlmStreamEvent(
                event_type='usage',
                usage=final_usage,
                model=final_model,
                provider_id=self._provider_id,
                stream_mode='incremental',
            )
        yield LlmStreamEvent(
            event_type='completed',
            content=content_s,
            reasoning_content=reasoning_s,
            response_digest=resp_digest,
            tool_calls=tcs,
            finish_reason=finish_reason,
            usage=final_usage,
            model=final_model,
            provider_id=self._provider_id,
            stream_mode='incremental',
        )


# ---------------------------------------------------------------------------
# 2. Anthropic Messages API (`/messages`)
# ---------------------------------------------------------------------------


def build_anthropic_messages_wire_payload(
    request: LlmCompletionRequest,
    *,
    provider_id: str,
    compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    stream: bool = False,
) -> dict:
    """Project `LlmCompletionRequest` into Anthropic Messages API format with cache breakpoints & thinking replay."""
    system_parts: List[str] = []
    merged_msgs: List[Dict[str, Any]] = []
    has_unsigned_assistant_tool_turn = False

    def _append_turn(role: str, blocks: List[dict]) -> None:
        if not blocks:
            return
        if merged_msgs and merged_msgs[-1]['role'] == role:
            merged_msgs[-1]['content'].extend(blocks)
        else:
            merged_msgs.append({'role': role, 'content': list(blocks)})

    for msg in request.messages:
        if msg.role == 'system':
            if msg.content:
                system_parts.append(msg.content)
            continue
        if msg.role == 'tool':
            _append_turn('user', [{
                'type': 'tool_result',
                'tool_use_id': msg.tool_call_id,
                'content': msg.content,
            }])
            continue
        if msg.role == 'assistant':
            blocks: List[dict] = []
            replayed_thinking = False
            opaque_doc = _parse_opaque_continuation(
                msg,
                expected_protocol='anthropic_messages',
                provider_id=provider_id,
                model_id=request.model,
                compat=compat,
            )
            if opaque_doc is not None and isinstance(opaque_doc.get('blocks'), list):
                for tb in opaque_doc['blocks']:
                    if not isinstance(tb, dict):
                        continue
                    tb_type = tb.get('type')
                    if (
                        tb_type == 'thinking'
                        and isinstance(tb.get('thinking'), str)
                        and isinstance(tb.get('signature'), str)
                        and tb['signature']
                    ):
                        blocks.append({
                            'type': 'thinking',
                            'thinking': tb['thinking'],
                            'signature': tb['signature'],
                        })
                        replayed_thinking = True
                    elif tb_type == 'redacted_thinking' and isinstance(tb.get('data'), str) and tb['data']:
                        blocks.append({
                            'type': 'redacted_thinking',
                            'data': tb['data'],
                        })
                        replayed_thinking = True
            if msg.tool_calls and not replayed_thinking:
                has_unsigned_assistant_tool_turn = True
            if msg.content:
                blocks.append({'type': 'text', 'text': msg.content})
            for tc in msg.tool_calls:
                try:
                    parsed_in = json.loads(tc.arguments_json or '{}')
                except ValueError:
                    parsed_in = {}
                if not isinstance(parsed_in, dict):
                    parsed_in = {}
                blocks.append({
                    'type': 'tool_use',
                    'id': tc.call_id,
                    'name': tc.name,
                    'input': parsed_in,
                })
            _append_turn('assistant', blocks)
            continue
        # user
        u_blocks: List[dict] = []
        if msg.content:
            u_blocks.append({'type': 'text', 'text': msg.content})
        for media_type, b64 in _resolve_verified_images(msg, request.model, provider_id):
            u_blocks.append({
                'type': 'image',
                'source': {'type': 'base64', 'media_type': media_type, 'data': b64},
            })
        if not u_blocks:
            u_blocks.append({'type': 'text', 'text': ''})
        _append_turn('user', u_blocks)

    payload: dict = {
        'model': request.model,
        'max_tokens': request.max_tokens,
        'messages': merged_msgs,
    }
    use_cache_bp = compat.prompt_cache_mode == 'explicit_breakpoints'
    if system_parts:
        sys_txt = '\n\n'.join(system_parts)
        if use_cache_bp:
            payload['system'] = [{'type': 'text', 'text': sys_txt, 'cache_control': {'type': 'ephemeral'}}]
        else:
            payload['system'] = sys_txt
    if request.tools and compat.supports_tools:
        anth_tools = [
            {
                'name': t.name,
                'description': t.description,
                'input_schema': json.loads(t.parameters_json),
            }
            for t in request.tools
        ]
        if use_cache_bp and anth_tools:
            anth_tools[-1]['cache_control'] = {'type': 'ephemeral'}
        payload['tools'] = anth_tools
    # Only enable Anthropic extended thinking if any prior assistant tool_use turns have valid
    # signed thinking blocks (prevents HTTP 400 rejections after cross-provider failover).
    thinking_enabled = bool(
        request.reasoning_effort
        and compat.supports_reasoning_effort
        and compat.capture_reasoning
        and request.max_tokens >= 1280
        and not has_unsigned_assistant_tool_turn
    )
    if thinking_enabled:
        payload['thinking'] = {
            'type': 'enabled',
            'budget_tokens': _thinking_budget_for_effort(request.reasoning_effort, request.max_tokens),
        }
    elif compat.temperature_policy != 'omitted' and request.temperature is not None:
        payload['temperature'] = float(request.temperature)
    if stream:
        payload['stream'] = True
    return payload


class AnthropicMessagesHttpAdapter(_PinnedProtocolHttpBase):
    """Pure-stdlib Anthropic Messages API (`/messages`) sync + SSE adapter."""

    def __init__(self, *, anthropic_version: str = _ANTHROPIC_VERSION_DEFAULT, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._anthropic_version = anthropic_version

    def _headers(self, *, stream: bool = False) -> Dict[str, str]:
        hdrs = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream' if stream else 'application/json',
            'anthropic-version': self._anthropic_version,
        }
        if self._api_key:
            hdrs['x-api-key'] = self._api_key
        return hdrs

    @staticmethod
    def _map_stop_reason(raw: Any, has_tools: bool) -> str:
        s = str(raw or '').strip().lower()
        if s == 'max_tokens':
            return 'length'
        if s == 'tool_use' or has_tools:
            return 'tool_calls'
        return 'stop'

    def complete(
        self,
        request: LlmCompletionRequest,
        *,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> LlmCompletionResponse:
        payload = build_anthropic_messages_wire_payload(
            request, provider_id=self._provider_id, compat=compat, stream=False
        )
        doc = self._post_json(f'{self._base_url}/messages', self._headers(stream=False), payload)
        if doc.get('type') == 'error' or doc.get('error') is not None:
            raise LlmProviderError('llm-provider-response-failed:anthropic_error')
        content_blocks = doc.get('content')
        if type(content_blocks) is not list:
            raise LlmProviderError('llm-provider-response-shape')
        raw_stop = str(doc.get('stop_reason') or '').strip().lower()
        if raw_stop not in _ANTHROPIC_VALID_STOP_REASONS:
            raise LlmProviderError(f'llm-provider-response-failed:{raw_stop or "missing_stop_reason"}')
        truncated = raw_stop == 'max_tokens'

        text_parts: List[str] = []
        reasoning_parts: List[str] = []
        opaque_blocks: List[dict] = []
        tool_calls: List[LlmToolCall] = []
        keep_opaque = compat.capture_reasoning or compat.reasoning_replay != 'disabled'
        for blk in content_blocks:
            if not isinstance(blk, dict):
                continue
            btype = blk.get('type')
            if btype == 'text' and isinstance(blk.get('text'), str):
                text_parts.append(blk['text'])
            elif btype == 'thinking':
                th_txt = blk.get('thinking')
                sig = blk.get('signature')
                if compat.capture_reasoning and isinstance(th_txt, str):
                    reasoning_parts.append(th_txt)
                if keep_opaque and isinstance(th_txt, str) and isinstance(sig, str) and sig:
                    opaque_blocks.append({'type': 'thinking', 'thinking': th_txt, 'signature': sig})
            elif btype == 'redacted_thinking':
                rdata = blk.get('data')
                if keep_opaque and isinstance(rdata, str) and rdata:
                    opaque_blocks.append({'type': 'redacted_thinking', 'data': rdata})
            elif btype == 'tool_use' and not truncated:
                cid = str(blk.get('id') or '').strip()
                name = str(blk.get('name') or '').strip()
                inp = blk.get('input') if isinstance(blk.get('input'), dict) else {}
                if cid and name:
                    try:
                        tool_calls.append(
                            LlmToolCall(
                                call_id=cid,
                                name=name,
                                arguments_json=json.dumps(inp, separators=(',', ':'), ensure_ascii=False),
                            )
                        )
                    except ValueError as exc:
                        raise LlmProviderError(f'llm-provider-invalid-tool-calls:{exc}') from exc

        model_out = str(doc.get('model') or request.model)
        usage_rec = _parse_anthropic_sync_usage(doc.get('usage'), provider_id=self._provider_id, model=model_out)
        finish_s = self._map_stop_reason(raw_stop, bool(tool_calls))
        if finish_s == 'length':
            tool_calls = []
        opaque_str = (
            _bound_opaque_str({'protocol': 'anthropic_messages', 'blocks': opaque_blocks})
            if opaque_blocks
            else ''
        )
        return _build_normalized_response(
            content=''.join(text_parts),
            finish_reason=finish_s,
            model=model_out,
            provider_id=self._provider_id,
            prompt_tokens=usage_rec.prompt_tokens,
            completion_tokens=usage_rec.completion_tokens,
            total_tokens=usage_rec.total_tokens,
            tool_calls=tuple(tool_calls),
            reasoning_content=''.join(reasoning_parts) if compat.capture_reasoning else '',
            reasoning_opaque=opaque_str,
            cached_prompt_tokens=usage_rec.cached_prompt_tokens,
        )

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        payload = build_anthropic_messages_wire_payload(
            request, provider_id=self._provider_id, compat=compat, stream=True
        )
        body_iter, close_fn = self._open_sse_stream(
            f'{self._base_url}/messages', self._headers(stream=True), payload, cancel_event=cancel_event
        )
        agg = ToolCallChunkAggregator()
        block_to_tc_idx: Dict[int, int] = {}
        tc_has_args: Dict[int, bool] = {}
        tc_initial_input_json: Dict[int, str] = {}
        open_blocks: set[int] = set()
        closed_blocks: set[int] = set()
        thinking_blocks_by_idx: Dict[int, Dict[str, Any]] = {}
        opaque_blocks: List[dict] = []
        keep_opaque = compat.capture_reasoning or compat.reasoning_replay != 'disabled'
        next_tc_idx = 0
        text_buf: List[str] = []
        reasoning_buf: List[str] = []
        final_model = request.model
        in_tokens: Optional[int] = None
        cached_in_tokens: int = 0
        out_tokens: Optional[int] = None
        raw_stop_reason = ''
        saw_message_delta = False
        saw_truncated = False
        saw_start = False
        saw_stop = False
        try:
            for sse_ev in iter_sse_events(
                body_iter,
                max_total_bytes=self._max_stream_bytes,
                cancel_event=cancel_event,
                close_on_cancel=close_fn,
            ):
                ev_name = str(sse_ev.get('event') or '')
                data = str(sse_ev.get('data') or '')
                if not data:
                    continue
                try:
                    chunk = json.loads(data, parse_constant=_reject_nonfinite_json)
                    _check_json_depth(chunk, max_depth=64)
                except Exception as exc:
                    raise LlmProviderError('llm-provider-invalid-sse-json') from exc
                if not isinstance(chunk, dict):
                    raise LlmProviderError('llm-provider-protocol-error:non-object-sse-payload')
                ctype = str(chunk.get('type') or ev_name or '')
                if ctype == 'ping':
                    continue
                if saw_stop:
                    raise LlmProviderError(f'llm-provider-protocol-error:post-stop:{ctype}')
                if ctype == 'error' or chunk.get('error') is not None:
                    raise LlmProviderError('llm-provider-stream-failed:anthropic_error')
                if ctype == 'message_start':
                    if saw_start:
                        raise LlmProviderError('llm-provider-protocol-error:duplicate-message-start')
                    saw_start = True
                    mobj = chunk.get('message') if isinstance(chunk.get('message'), dict) else {}
                    if isinstance(mobj.get('model'), str) and mobj['model']:
                        final_model = mobj['model']
                    if mobj.get('usage') is not None:
                        in_tokens = _parse_anthropic_input_tokens(mobj.get('usage'))
                        cached_in_tokens = _extract_cached_prompt_tokens(mobj.get('usage'), in_tokens)
                elif ctype == 'content_block_start':
                    if not saw_start or saw_message_delta or raw_stop_reason:
                        raise LlmProviderError('llm-provider-protocol-error:unexpected-block-start')
                    bidx = int(chunk.get('index') or 0)
                    if bidx in open_blocks or bidx in closed_blocks:
                        raise LlmProviderError('llm-provider-protocol-error:duplicate-block-index')
                    open_blocks.add(bidx)
                    cblk = chunk.get('content_block')
                    if isinstance(cblk, dict):
                        btype = cblk.get('type')
                        if btype == 'tool_use':
                            cid = str(cblk.get('id') or f'anth_call_{next_tc_idx}')
                            name = str(cblk.get('name') or '')
                            tc_i = next_tc_idx
                            next_tc_idx += 1
                            block_to_tc_idx[bidx] = tc_i
                            tc_has_args[tc_i] = False
                            init_inp = cblk.get('input')
                            if isinstance(init_inp, dict) and init_inp:
                                tc_initial_input_json[tc_i] = json.dumps(init_inp, separators=(',', ':'), ensure_ascii=False)
                            else:
                                tc_initial_input_json[tc_i] = '{}'
                            agg.add_delta(slot_key=(tc_i,), tool_call_id=cid, name=name, arguments_delta='')
                            yield LlmStreamEvent(
                                event_type='tool_call_delta',
                                tool_call_index=tc_i,
                                tool_call_id=cid,
                                tool_name=name,
                                arguments_delta='',
                                model=final_model,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                        elif btype == 'thinking' and keep_opaque:
                            init_th = cblk.get('thinking') if isinstance(cblk.get('thinking'), str) else ''
                            init_sig = cblk.get('signature') if isinstance(cblk.get('signature'), str) else ''
                            thinking_blocks_by_idx[bidx] = {
                                'type': 'thinking',
                                'thinking_parts': [init_th] if init_th else [],
                                'signature_parts': [init_sig] if init_sig else [],
                            }
                        elif btype == 'redacted_thinking' and keep_opaque:
                            rdata = cblk.get('data')
                            if isinstance(rdata, str) and rdata:
                                opaque_blocks.append({'type': 'redacted_thinking', 'data': rdata})
                elif ctype == 'content_block_delta':
                    if not saw_start or saw_message_delta or raw_stop_reason:
                        raise LlmProviderError('llm-provider-protocol-error:unexpected-block-delta')
                    bidx = int(chunk.get('index') or 0)
                    if bidx not in open_blocks:
                        raise LlmProviderError('llm-provider-protocol-error:delta-for-unopened-block')
                    delta = chunk.get('delta')
                    if not isinstance(delta, dict):
                        continue
                    dtype = delta.get('type')
                    if dtype == 'text_delta':
                        td = delta.get('text')
                        if isinstance(td, str) and td:
                            text_buf.append(td)
                            yield LlmStreamEvent(
                                event_type='text_delta',
                                text_delta=td,
                                model=final_model,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                    elif dtype == 'thinking_delta':
                        thd = delta.get('thinking')
                        if isinstance(thd, str) and thd:
                            if bidx in thinking_blocks_by_idx:
                                thinking_blocks_by_idx[bidx]['thinking_parts'].append(thd)
                            if compat.capture_reasoning:
                                reasoning_buf.append(thd)
                                yield LlmStreamEvent(
                                    event_type='thinking_delta',
                                    thinking_delta=thd,
                                    expose_reasoning=compat.expose_reasoning_to_client,
                                    model=final_model,
                                    provider_id=self._provider_id,
                                    stream_mode='incremental',
                                )
                    elif dtype == 'signature_delta':
                        sig_d = delta.get('signature')
                        if isinstance(sig_d, str) and sig_d and bidx in thinking_blocks_by_idx:
                            thinking_blocks_by_idx[bidx]['signature_parts'].append(sig_d)
                    elif dtype == 'input_json_delta':
                        pj = delta.get('partial_json')
                        if isinstance(pj, str) and pj and bidx in block_to_tc_idx:
                            tc_i = block_to_tc_idx[bidx]
                            tc_has_args[tc_i] = True
                            agg.add_delta(slot_key=(tc_i,), arguments_delta=pj)
                            yield LlmStreamEvent(
                                event_type='tool_call_delta',
                                tool_call_index=tc_i,
                                arguments_delta=pj,
                                model=final_model,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                elif ctype == 'content_block_stop':
                    if not saw_start or saw_message_delta:
                        raise LlmProviderError('llm-provider-protocol-error:block-stop-before-start')
                    bidx = int(chunk.get('index') or 0)
                    if bidx not in open_blocks:
                        raise LlmProviderError('llm-provider-protocol-error:stop-for-unopened-block')
                    open_blocks.remove(bidx)
                    closed_blocks.add(bidx)
                    tc_i_opt = block_to_tc_idx.get(bidx)
                    if tc_i_opt is not None and not tc_has_args.get(tc_i_opt):
                        fallback_s = tc_initial_input_json.get(tc_i_opt, '{}')
                        tc_has_args[tc_i_opt] = True
                        agg.add_delta(slot_key=(tc_i_opt,), arguments_delta=fallback_s)
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            tool_call_index=tc_i_opt,
                            arguments_delta=fallback_s,
                            model=final_model,
                            provider_id=self._provider_id,
                            stream_mode='incremental',
                        )
                    th_blk = thinking_blocks_by_idx.pop(bidx, None)
                    if th_blk is not None:
                        sig_full = ''.join(th_blk['signature_parts'])
                        if sig_full:
                            opaque_blocks.append({
                                'type': 'thinking',
                                'thinking': ''.join(th_blk['thinking_parts']),
                                'signature': sig_full,
                            })
                elif ctype == 'message_delta':
                    if not saw_start or open_blocks:
                        raise LlmProviderError('llm-provider-protocol-error:message-delta-order')
                    saw_message_delta = True
                    md = chunk.get('delta') if isinstance(chunk.get('delta'), dict) else {}
                    if md.get('stop_reason'):
                        cand_stop = str(md['stop_reason']).strip().lower()
                        if cand_stop not in _ANTHROPIC_VALID_STOP_REASONS:
                            raise LlmProviderError(f'llm-provider-stream-failed:{cand_stop}')
                        if raw_stop_reason and raw_stop_reason != cand_stop:
                            raise LlmProviderError('llm-provider-protocol-error:conflicting-stop-reason')
                        raw_stop_reason = cand_stop
                        if cand_stop == 'max_tokens':
                            saw_truncated = True
                    u = chunk.get('usage')
                    if type(u) is dict and 'output_tokens' in u:
                        out_tokens = _strict_nonneg_int(u.get('output_tokens'), 'output_tokens', required=True)
                elif ctype == 'message_stop':
                    if not saw_start or open_blocks:
                        raise LlmProviderError('llm-provider-protocol-error:message-stop-order')
                    saw_stop = True
        finally:
            close_fn()
        if not saw_start or not saw_stop or raw_stop_reason not in _ANTHROPIC_VALID_STOP_REASONS:
            raise LlmProviderError('llm-provider-stream-incomplete')
        if saw_truncated or raw_stop_reason == 'max_tokens':
            raw_stop_reason = 'max_tokens'
            tcs: Tuple[LlmToolCall, ...] = ()
        else:
            for tc_i, has_a in tc_has_args.items():
                if not has_a:
                    fallback_s = tc_initial_input_json.get(tc_i, '{}')
                    tc_has_args[tc_i] = True
                    agg.add_delta(slot_key=(tc_i,), arguments_delta=fallback_s)
                    yield LlmStreamEvent(
                        event_type='tool_call_delta',
                        tool_call_index=tc_i,
                        arguments_delta=fallback_s,
                        model=final_model,
                        provider_id=self._provider_id,
                        stream_mode='incremental',
                    )
            tcs = agg.finalize() if agg.has_pending() else ()
        eff_usage: Optional[LlmUsageRecord] = None
        if in_tokens is not None and out_tokens is not None:
            eff_usage = LlmUsageRecord(
                prompt_tokens=in_tokens,
                completion_tokens=out_tokens,
                total_tokens=in_tokens + out_tokens,
                provider_id=self._provider_id,
                model=final_model,
                cached_prompt_tokens=cached_in_tokens,
            )
        content_s = ''.join(text_buf)
        reasoning_s = ''.join(reasoning_buf) if compat.capture_reasoning else ''
        finish_s = self._map_stop_reason(raw_stop_reason, bool(tcs))
        opaque_str = (
            _bound_opaque_str({'protocol': 'anthropic_messages', 'blocks': opaque_blocks})
            if opaque_blocks
            else ''
        )
        resp_digest = ''
        if eff_usage is not None:
            norm = _build_normalized_response(
                content=content_s,
                finish_reason=finish_s,
                model=final_model,
                provider_id=self._provider_id,
                prompt_tokens=eff_usage.prompt_tokens,
                completion_tokens=eff_usage.completion_tokens,
                total_tokens=eff_usage.total_tokens,
                tool_calls=tcs,
                reasoning_content=reasoning_s,
                reasoning_opaque=opaque_str,
                cached_prompt_tokens=eff_usage.cached_prompt_tokens,
            )
            resp_digest = norm.response_digest
            yield LlmStreamEvent(
                event_type='usage',
                usage=eff_usage,
                model=final_model,
                provider_id=self._provider_id,
                stream_mode='incremental',
            )
        yield LlmStreamEvent(
            event_type='completed',
            content=content_s,
            reasoning_content=reasoning_s,
            reasoning_opaque=opaque_str,
            response_digest=resp_digest,
            tool_calls=tcs,
            finish_reason=finish_s,
            usage=eff_usage,
            model=final_model,
            provider_id=self._provider_id,
            stream_mode='incremental',
        )


# ---------------------------------------------------------------------------
# 3. Gemini GenerateContent API (`/models/{model}:generateContent`)
# ---------------------------------------------------------------------------


def build_gemini_generate_wire_payload(
    request: LlmCompletionRequest,
    *,
    provider_id: str,
    compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
) -> dict:
    """Project `LlmCompletionRequest` into Gemini GenerateContent wire format with thoughtSignature replay."""
    system_parts: List[str] = []
    contents: List[Dict[str, Any]] = []
    call_id_to_name: Dict[str, str] = {}

    def _append_content(role: str, parts: List[dict]) -> None:
        if not parts:
            return
        if contents and contents[-1]['role'] == role:
            contents[-1]['parts'].extend(parts)
        else:
            contents.append({'role': role, 'parts': list(parts)})

    for msg in request.messages:
        if msg.role == 'system':
            if msg.content:
                system_parts.append(msg.content)
            continue
        if msg.role == 'assistant':
            parts: List[dict] = []
            call_sigs: Dict[str, str] = {}
            opaque_doc = _parse_opaque_continuation(
                msg,
                expected_protocol='gemini_generate',
                provider_id=provider_id,
                model_id=request.model,
                compat=compat,
            )
            if opaque_doc is not None:
                raw_tp = opaque_doc.get('thought_parts')
                if isinstance(raw_tp, list):
                    for tp in raw_tp:
                        if isinstance(tp, dict) and tp.get('thought') is True:
                            part_out: Dict[str, Any] = {'thought': True}
                            if isinstance(tp.get('text'), str):
                                part_out['text'] = tp['text']
                            if isinstance(tp.get('thoughtSignature'), str) and tp['thoughtSignature']:
                                part_out['thoughtSignature'] = tp['thoughtSignature']
                            parts.append(part_out)
                raw_cs = opaque_doc.get('call_signatures')
                if isinstance(raw_cs, dict):
                    for k_cid, v_sig in raw_cs.items():
                        if isinstance(k_cid, str) and isinstance(v_sig, str) and v_sig:
                            call_sigs[k_cid] = v_sig
            if msg.content:
                parts.append({'text': msg.content})
            for tc in msg.tool_calls:
                call_id_to_name[tc.call_id] = tc.name
                try:
                    args_d = json.loads(tc.arguments_json or '{}')
                except ValueError:
                    args_d = {}
                if not isinstance(args_d, dict):
                    args_d = {}
                fc_part: Dict[str, Any] = {'functionCall': {'name': tc.name, 'args': args_d}}
                sig = call_sigs.get(tc.call_id)
                if sig:
                    fc_part['thoughtSignature'] = sig
                parts.append(fc_part)
            _append_content('model', parts)
            continue
        if msg.role == 'tool':
            fn_name = call_id_to_name.get(msg.tool_call_id) or 'tool_response'
            try:
                resp_obj = json.loads(msg.content or '{}')
                if not isinstance(resp_obj, dict):
                    resp_obj = {'result': resp_obj}
            except ValueError:
                resp_obj = {'result': msg.content}
            _append_content('user', [{'functionResponse': {'name': fn_name, 'response': resp_obj}}])
            continue
        # user
        u_parts: List[dict] = []
        if msg.content:
            u_parts.append({'text': msg.content})
        for media_type, b64 in _resolve_verified_images(msg, request.model, provider_id):
            u_parts.append({'inlineData': {'mimeType': media_type, 'data': b64}})
        if not u_parts:
            u_parts.append({'text': ''})
        _append_content('user', u_parts)

    gen_cfg: Dict[str, Any] = {'maxOutputTokens': request.max_tokens}
    if compat.temperature_policy != 'omitted' and request.temperature is not None:
        gen_cfg['temperature'] = float(request.temperature)
    if request.response_format == 'json_object':
        gen_cfg['responseMimeType'] = 'application/json'
    if request.reasoning_effort and compat.supports_reasoning_effort and compat.capture_reasoning:
        gen_cfg['thinkingConfig'] = {
            'includeThoughts': True,
            'thinkingBudget': _thinking_budget_for_effort(request.reasoning_effort, request.max_tokens),
        }

    payload: dict = {'contents': contents, 'generationConfig': gen_cfg}
    if system_parts:
        payload['systemInstruction'] = {'parts': [{'text': '\n\n'.join(system_parts)}]}
    if request.tools and compat.supports_tools:
        payload['tools'] = [{
            'functionDeclarations': [
                {
                    'name': t.name,
                    'description': t.description,
                    'parameters': json.loads(t.parameters_json),
                }
                for t in request.tools
            ]
        }]
    return payload


class GeminiGenerateHttpAdapter(_PinnedProtocolHttpBase):
    """Pure-stdlib Gemini `generateContent` / `streamGenerateContent` HTTP+SSE adapter."""

    def _headers(self, *, stream: bool = False) -> Dict[str, str]:
        hdrs = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream' if stream else 'application/json',
        }
        if self._api_key:
            hdrs['x-goog-api-key'] = self._api_key
        return hdrs

    def _model_url(self, model: str, *, stream: bool) -> str:
        if not isinstance(model, str) or _SAFE_MODEL_PATH_RE.fullmatch(model) is None or '..' in model:
            raise LlmProviderError('llm-provider-invalid-model-path')
        clean_m = model[len('models/'):] if model.startswith('models/') else model
        encoded = urlparse.quote(clean_m, safe='._-:')
        if stream:
            return f'{self._base_url}/models/{encoded}:streamGenerateContent?alt=sse'
        return f'{self._base_url}/models/{encoded}:generateContent'

    @staticmethod
    def _map_finish_reason(raw: Any, has_tools: bool) -> str:
        s = str(raw or '').strip().upper()
        if s == 'MAX_TOKENS':
            return 'length'
        if has_tools:
            return 'tool_calls'
        return 'stop'

    def complete(
        self,
        request: LlmCompletionRequest,
        *,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> LlmCompletionResponse:
        payload = build_gemini_generate_wire_payload(request, provider_id=self._provider_id, compat=compat)
        doc = self._post_json(self._model_url(request.model, stream=False), self._headers(stream=False), payload)
        if doc.get('error') is not None:
            raise LlmProviderError('llm-provider-response-failed:gemini_error')
        pfb = doc.get('promptFeedback')
        if isinstance(pfb, dict) and pfb.get('blockReason'):
            raise LlmProviderError(f"llm-provider-response-blocked:{pfb['blockReason']}")
        cands = doc.get('candidates')
        if type(cands) is not list or not cands or type(cands[0]) is not dict:
            raise LlmProviderError('llm-provider-missing-choices')
        first = cands[0]
        raw_finish = str(first.get('finishReason') or '').strip().upper()
        if raw_finish not in _GEMINI_VALID_FINISH_REASONS:
            raise LlmProviderError(f'llm-provider-response-failed:{raw_finish or "missing_finish_reason"}')
        truncated = raw_finish == 'MAX_TOKENS'

        content_obj = first.get('content') if isinstance(first.get('content'), dict) else {}
        text_parts: List[str] = []
        reasoning_parts: List[str] = []
        tool_calls: List[LlmToolCall] = []
        thought_parts_opaque: List[dict] = []
        call_sigs: Dict[str, str] = {}
        keep_opaque = compat.capture_reasoning or compat.reasoning_replay != 'disabled'
        for idx, part in enumerate(content_obj.get('parts') or ()):
            if not isinstance(part, dict):
                continue
            part_sig = part.get('thoughtSignature') if isinstance(part.get('thoughtSignature'), str) and part.get('thoughtSignature') else ''
            if part.get('thought') is True:
                if isinstance(part.get('text'), str) and compat.capture_reasoning:
                    reasoning_parts.append(part['text'])
                if keep_opaque and part_sig:
                    tp_rec: Dict[str, Any] = {'thought': True, 'thoughtSignature': part_sig}
                    if isinstance(part.get('text'), str):
                        tp_rec['text'] = part['text']
                    thought_parts_opaque.append(tp_rec)
            elif isinstance(part.get('text'), str):
                text_parts.append(part['text'])
            elif isinstance(part.get('functionCall'), dict) and not truncated:
                fc = part['functionCall']
                name = str(fc.get('name') or '').strip()
                args_d = fc.get('args') if isinstance(fc.get('args'), dict) else {}
                cid = str(fc.get('id') or f'gem_{idx}_{name}')
                if name:
                    try:
                        tool_calls.append(
                            LlmToolCall(
                                call_id=cid,
                                name=name,
                                arguments_json=json.dumps(args_d, separators=(',', ':'), ensure_ascii=False),
                            )
                        )
                    except ValueError as exc:
                        raise LlmProviderError(f'llm-provider-invalid-tool-calls:{exc}') from exc
                    if keep_opaque and part_sig:
                        call_sigs[cid] = part_sig
        model_out = str(doc.get('modelVersion') or request.model)
        usage_rec = _parse_gemini_usage(doc.get('usageMetadata'), provider_id=self._provider_id, model=model_out)
        finish_s = self._map_finish_reason(raw_finish, bool(tool_calls))
        if finish_s == 'length':
            tool_calls = []
        opaque_str = ''
        if call_sigs or thought_parts_opaque:
            opaque_str = _bound_opaque_str(
                {'protocol': 'gemini_generate', 'call_signatures': call_sigs, 'thought_parts': thought_parts_opaque}
            )
        return _build_normalized_response(
            content=''.join(text_parts),
            finish_reason=finish_s,
            model=model_out,
            provider_id=self._provider_id,
            prompt_tokens=usage_rec.prompt_tokens,
            completion_tokens=usage_rec.completion_tokens,
            total_tokens=usage_rec.total_tokens,
            tool_calls=tuple(tool_calls),
            reasoning_content=''.join(reasoning_parts) if compat.capture_reasoning else '',
            reasoning_opaque=opaque_str,
            cached_prompt_tokens=usage_rec.cached_prompt_tokens,
        )

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        payload = build_gemini_generate_wire_payload(request, provider_id=self._provider_id, compat=compat)
        body_iter, close_fn = self._open_sse_stream(
            self._model_url(request.model, stream=True), self._headers(stream=True), payload, cancel_event=cancel_event
        )
        text_buf: List[str] = []
        reasoning_buf: List[str] = []
        tool_calls: List[LlmToolCall] = []
        thought_parts_opaque: List[dict] = []
        call_sigs: Dict[str, str] = {}
        keep_opaque = compat.capture_reasoning or compat.reasoning_replay != 'disabled'
        final_model = request.model
        final_usage: Optional[LlmUsageRecord] = None
        usage_fresh_for_content = False
        raw_finish = ''
        terminal_seen = False
        saw_truncated = False
        saw_candidate = False
        try:
            for sse_ev in iter_sse_events(
                body_iter,
                max_total_bytes=self._max_stream_bytes,
                cancel_event=cancel_event,
                close_on_cancel=close_fn,
            ):
                data = str(sse_ev.get('data') or '')
                if not data or data == '[DONE]':
                    if data == '[DONE]':
                        break
                    continue
                try:
                    chunk = json.loads(data, parse_constant=_reject_nonfinite_json)
                    _check_json_depth(chunk, max_depth=64)
                except Exception as exc:
                    raise LlmProviderError('llm-provider-invalid-sse-json') from exc
                if not isinstance(chunk, dict):
                    raise LlmProviderError('llm-provider-protocol-error:non-object-sse-payload')
                if chunk.get('error') is not None:
                    raise LlmProviderError('llm-provider-stream-failed:gemini_error')
                pfb = chunk.get('promptFeedback')
                if isinstance(pfb, dict) and pfb.get('blockReason'):
                    raise LlmProviderError(f"llm-provider-stream-blocked:{pfb['blockReason']}")
                if isinstance(chunk.get('modelVersion'), str) and chunk['modelVersion']:
                    final_model = chunk['modelVersion']
                cands = chunk.get('candidates')
                chunk_has_content = False
                if type(cands) is list and cands and type(cands[0]) is dict:
                    saw_candidate = True
                    first = cands[0]
                    content_obj = first.get('content') if isinstance(first.get('content'), dict) else {}
                    parts_list = content_obj.get('parts') or ()
                    if parts_list and terminal_seen:
                        raise LlmProviderError('llm-provider-protocol-error:post-terminal-content')
                    for part in parts_list:
                        if not isinstance(part, dict):
                            continue
                        part_sig = part.get('thoughtSignature') if isinstance(part.get('thoughtSignature'), str) and part.get('thoughtSignature') else ''
                        if part.get('thought') is True:
                            chunk_has_content = True
                            if isinstance(part.get('text'), str) and part['text'] and compat.capture_reasoning:
                                reasoning_buf.append(part['text'])
                                yield LlmStreamEvent(
                                    event_type='thinking_delta',
                                    thinking_delta=part['text'],
                                    expose_reasoning=compat.expose_reasoning_to_client,
                                    model=final_model,
                                    provider_id=self._provider_id,
                                    stream_mode='incremental',
                                )
                            if keep_opaque and part_sig:
                                tp_rec: Dict[str, Any] = {'thought': True, 'thoughtSignature': part_sig}
                                if isinstance(part.get('text'), str):
                                    tp_rec['text'] = part['text']
                                thought_parts_opaque.append(tp_rec)
                        elif isinstance(part.get('text'), str) and part['text']:
                            chunk_has_content = True
                            text_buf.append(part['text'])
                            yield LlmStreamEvent(
                                event_type='text_delta',
                                text_delta=part['text'],
                                model=final_model,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                        elif isinstance(part.get('functionCall'), dict):
                            chunk_has_content = True
                            fc = part['functionCall']
                            name = str(fc.get('name') or '').strip()
                            args_d = fc.get('args') if isinstance(fc.get('args'), dict) else {}
                            tc_idx = len(tool_calls)
                            cid = str(fc.get('id') or f'gem_{tc_idx}_{name}')
                            args_str = json.dumps(args_d, separators=(',', ':'), ensure_ascii=False)
                            if name:
                                try:
                                    tool_calls.append(LlmToolCall(call_id=cid, name=name, arguments_json=args_str))
                                except ValueError as exc:
                                    raise LlmProviderError(f'llm-provider-invalid-tool-calls:{exc}') from exc
                                if keep_opaque and part_sig:
                                    call_sigs[cid] = part_sig
                                yield LlmStreamEvent(
                                    event_type='tool_call_delta',
                                    tool_call_index=tc_idx,
                                    tool_call_id=cid,
                                    tool_name=name,
                                    arguments_delta=args_str,
                                    model=final_model,
                                    provider_id=self._provider_id,
                                    stream_mode='incremental',
                                )
                    if first.get('finishReason'):
                        cand_fin = str(first['finishReason']).strip().upper()
                        if cand_fin not in _GEMINI_VALID_FINISH_REASONS:
                            raise LlmProviderError(f'llm-provider-stream-failed:{cand_fin}')
                        if terminal_seen and cand_fin != raw_finish:
                            raise LlmProviderError('llm-provider-protocol-error:conflicting-finish-reason')
                        terminal_seen = True
                        raw_finish = cand_fin
                        if cand_fin == 'MAX_TOKENS':
                            saw_truncated = True
                # Invalidate stale earlier usage when new content arrives without fresh usageMetadata on this chunk (R2-M1).
                if chunk_has_content:
                    usage_fresh_for_content = False
                if chunk.get('usageMetadata') is not None:
                    final_usage = _parse_gemini_usage(
                        chunk.get('usageMetadata'), provider_id=self._provider_id, model=final_model
                    )
                    usage_fresh_for_content = True
        finally:
            close_fn()
        if not saw_candidate or not terminal_seen or raw_finish not in _GEMINI_VALID_FINISH_REASONS:
            raise LlmProviderError('llm-provider-stream-incomplete')
        if saw_truncated or raw_finish == 'MAX_TOKENS':
            raw_finish = 'MAX_TOKENS'
            tool_calls = []
        content_s = ''.join(text_buf)
        reasoning_s = ''.join(reasoning_buf) if compat.capture_reasoning else ''
        finish_s = self._map_finish_reason(raw_finish, bool(tool_calls))
        opaque_str = ''
        if call_sigs or thought_parts_opaque:
            opaque_str = _bound_opaque_str(
                {'protocol': 'gemini_generate', 'call_signatures': call_sigs, 'thought_parts': thought_parts_opaque}
            )
        eff_final_usage = final_usage if (final_usage is not None and usage_fresh_for_content) else None
        resp_digest = ''
        if eff_final_usage is not None:
            norm = _build_normalized_response(
                content=content_s,
                finish_reason=finish_s,
                model=final_model,
                provider_id=self._provider_id,
                prompt_tokens=eff_final_usage.prompt_tokens,
                completion_tokens=eff_final_usage.completion_tokens,
                total_tokens=eff_final_usage.total_tokens,
                tool_calls=tuple(tool_calls),
                reasoning_content=reasoning_s,
                reasoning_opaque=opaque_str,
                cached_prompt_tokens=eff_final_usage.cached_prompt_tokens,
            )
            resp_digest = norm.response_digest
            yield LlmStreamEvent(
                event_type='usage',
                usage=eff_final_usage,
                model=final_model,
                provider_id=self._provider_id,
                stream_mode='incremental',
            )
        yield LlmStreamEvent(
            event_type='completed',
            content=content_s,
            reasoning_content=reasoning_s,
            reasoning_opaque=opaque_str,
            response_digest=resp_digest,
            tool_calls=tuple(tool_calls),
            finish_reason=finish_s,
            usage=eff_final_usage,
            model=final_model,
            provider_id=self._provider_id,
            stream_mode='incremental',
        )


def build_protocol_llm_adapter(
    rec: Mapping[str, Any],
    *,
    wire_protocol: str = 'openai_chat',
    api_key: Optional[str] = None,
    allow_unauthenticated: bool = False,
) -> Optional[Any]:
    """Instantiate the native protocol adapter for non-`openai_chat` wire protocols."""
    common = dict(
        base_url=str(rec['base_url']),
        api_key=api_key,
        provider_id=str(rec.get('provider_id', 'custom-provider')),
        timeout_seconds=float(rec.get('timeout_seconds', DEFAULT_LLM_TIMEOUT_SECONDS)),
        allow_unauthenticated=allow_unauthenticated,
    )
    if wire_protocol == 'openai_responses':
        return OpenAIResponsesHttpAdapter(**common)
    if wire_protocol == 'anthropic_messages':
        return AnthropicMessagesHttpAdapter(**common)
    if wire_protocol == 'gemini_generate':
        return GeminiGenerateHttpAdapter(**common)
    return None
