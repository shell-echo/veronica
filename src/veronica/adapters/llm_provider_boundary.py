"""Framework-free LLM Provider Port and OpenAI-compatible HTTP Adapter (CT676).

Isolates all external LLM HTTP/wire details behind normalized, immutable DTOs so no
third-party SDK private objects ever leak into Veronica domain facts, BP03R1 usage
ledgers, or public Contracts.

Pure Python 3.9+ standard library, zero unlocked third-party dependencies.
Honesty boundary: adapter implementation does NOT alter formal Gate status.
"""

from __future__ import annotations

import codecs
from collections import deque
import copy
import contextlib
import contextvars
from dataclasses import dataclass, replace
import hashlib
from http import client as httpclient
import inspect
import ipaddress
import json
import math
import os
import re
import socket
import ssl
import threading
import time
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable
from urllib import error as urlerror, parse as urlparse, request as urlrequest

from veronica.adapters.llm_wire_core import (
    ALLOWED_STREAM_MODES,
    DEFAULT_LLM_MAX_RESPONSE_BYTES,
    DEFAULT_LLM_MAX_STREAM_BYTES,
    DEFAULT_LLM_TIMEOUT_SECONDS,
    DEFAULT_MODEL_COMPATIBILITY,
    DEFAULT_SSE_MAX_EVENT_BYTES,
    DEFAULT_TOOL_ARGS_MAX_BYTES,
    DEFAULT_TOOL_ARGS_MAX_DEPTH,
    ImageRef,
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
    MAX_REASONING_OPAQUE_BYTES,
    ModelCapabilityProfile,
    ModelCompatibility,
    StreamingLlmProviderPort,
    ToolCallChunkAggregator,
    _ALLOWED_ROLES,
    _DenyRedirectHandler,
    _HTTP_OVERFLOW_HINTS,
    _LOOPBACK_HOSTS,
    _MAX_RATE_LIMIT_RETRIES_DEFAULT,
    _MAX_RETRY_AFTER_SECONDS,
    _PROMPT_CACHE_MODES,
    _REASONING_EFFORT_LEVELS,
    _REASONING_REPLAY_MODES,
    _RESPONSE_FORMATS,
    _SAFE_COMPAT_ID_RE,
    _TEMPERATURE_POLICIES,
    _TOOL_NAME_RE,
    _WIRE_PROTOCOLS,
    _adapter_accepts_kwarg,
    _build_normalized_response,
    _canonical_digest,
    _check_json_depth,
    _extract_cached_prompt_tokens,
    _format_http_provider_error,
    _parse_allowed_loopback_ports_env,
    _parse_retry_after_seconds,
    _read_next_chunk,
    _reject_dup_json_pairs,
    _reject_nonfinite_json,
    _require,
    _sleep_cancelable,
    _translate_egress_error,
    _validate_base_url,
    _validate_optional_positive_timeout,
    build_llm_egress_policy,
    estimate_opaque_reasoning_extra,
    iter_sse_events,
    model_compatibility_from_offering,
    resolve_model_compatibility,
    strict_parse_json_object,
    wire_message,
)
from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
)
from veronica.governed_registries import LlmProviderDescriptor, LlmProviderRegistry



def build_chat_completion_wire_payload(
    request: LlmCompletionRequest,
    *,
    provider_id: str,
    compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    stream: bool = False,
) -> dict:
    """Unified Sync & Stream request projector honoring server-governed `ModelCompatibility`."""
    include_reasoning_in = (compat.reasoning_replay != 'disabled')
    wire_payload: dict = {
        'model': request.model,
        'messages': [
            wire_message(m, request.model, provider_id, include_reasoning=include_reasoning_in)
            for m in request.messages
        ],
        'max_tokens': request.max_tokens,
    }
    if compat.temperature_policy != 'omitted' and request.temperature is not None:
        wire_payload['temperature'] = float(request.temperature)
    if stream:
        wire_payload['stream'] = True
        if compat.supports_stream_usage:
            wire_payload['stream_options'] = {'include_usage': True}
    if request.tools and compat.supports_tools:
        wire_payload['tools'] = [t.to_openai_dict() for t in request.tools]
        wire_payload['tool_choice'] = 'auto'
    if request.response_format == 'json_object':
        wire_payload['response_format'] = {'type': 'json_object'}
    if request.reasoning_effort and compat.supports_reasoning_effort:
        wire_payload['reasoning_effort'] = request.reasoning_effort
    if request.prompt_cache_key and compat.prompt_cache_mode == 'cache_key':
        wire_payload['prompt_cache_key'] = request.prompt_cache_key
    return wire_payload


class OpenAICompatibleHttpAdapter:
    """Pure-stdlib OpenAI-compatible `/chat/completions` HTTP adapter."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: Optional[str] = None,
        provider_id: str = 'openai-compatible',
        timeout_seconds: float = DEFAULT_LLM_TIMEOUT_SECONDS,
        max_response_bytes: int = DEFAULT_LLM_MAX_RESPONSE_BYTES,
        max_stream_bytes: Optional[int] = None,
        allow_unauthenticated: bool = False,
        egress_client: Optional[PinnedEgressHttpClient] = None,
        egress_policy: Optional[SafeEgressPolicy] = None,
        resolver: Optional[Callable[..., Sequence[Tuple[Any, ...]]]] = None,
        ssl_context: Optional[ssl.SSLContext] = None,
        loopback_allowed_ports: Optional[Sequence[int]] = None,
        allow_private_endpoints: Optional[bool] = None,
        max_rate_limit_retries: int = _MAX_RATE_LIMIT_RETRIES_DEFAULT,
    ) -> None:
        self._base_url = _validate_base_url(base_url)
        if not allow_unauthenticated:
            _require(isinstance(api_key, str) and bool(api_key.strip()), 'llm-provider-api-key-missing')
        elif api_key is not None and not isinstance(api_key, str):
            raise ValueError('llm-provider-api-key-missing')
        _require(isinstance(provider_id, str) and bool(provider_id.strip()), 'llm-provider-invalid-provider-id')
        _require(
            isinstance(timeout_seconds, (int, float))
            and not isinstance(timeout_seconds, bool)
            and math.isfinite(float(timeout_seconds))
            and float(timeout_seconds) > 0,
            'llm-provider-invalid-timeout',
        )
        _require(type(max_response_bytes) is int and max_response_bytes > 0, 'llm-provider-invalid-max-response-bytes')
        _require(type(max_rate_limit_retries) is int and 0 <= max_rate_limit_retries <= 5, 'llm-provider-invalid-retries')
        if max_stream_bytes is not None:
            _require(type(max_stream_bytes) is int and max_stream_bytes > 0, 'llm-provider-invalid-max-stream-bytes')
            resolved_stream_bytes = max_stream_bytes
        elif max_response_bytes < DEFAULT_LLM_MAX_RESPONSE_BYTES:
            # Honor an explicitly tightened response cap on streaming wire bytes as well.
            resolved_stream_bytes = max_response_bytes
        else:
            # SSE wraps each token in a ~300-350 B JSON envelope; allow a larger bounded wire cap
            # while keeping per-event (64 KiB) and decoded payload (max_response_bytes) strictly bounded.
            resolved_stream_bytes = max(DEFAULT_LLM_MAX_STREAM_BYTES, max_response_bytes)
        self._api_key = api_key.strip() if isinstance(api_key, str) and api_key.strip() else None
        self._provider_id = provider_id.strip()
        self._timeout = float(timeout_seconds)
        self._max_response_bytes = max_response_bytes
        self._max_stream_bytes = resolved_stream_bytes
        self._max_rate_limit_retries = max_rate_limit_retries
        if egress_client is not None:
            self._egress_client = egress_client
        else:
            policy = egress_policy or build_llm_egress_policy(
                self._base_url,
                timeout_seconds=self._timeout,
                max_response_bytes=self._max_response_bytes,
                loopback_allowed_ports=loopback_allowed_ports,
                allow_private_endpoints=allow_private_endpoints,
            )
            self._egress_client = PinnedEgressHttpClient(
                policy,
                resolver=resolver or socket.getaddrinfo,
                ssl_context=ssl_context,
            )

    def __repr__(self) -> str:
        return f"OpenAICompatibleHttpAdapter(provider_id={self._provider_id!r}, base_url={self._base_url!r})"

    def _effective_read_timeout(self, compat: ModelCompatibility, *, streaming: bool) -> float:
        if streaming:
            if compat.first_byte_timeout_seconds is not None:
                return float(compat.first_byte_timeout_seconds)
            if compat.chunk_idle_timeout_seconds is not None:
                return float(compat.chunk_idle_timeout_seconds)
            if compat.connect_timeout_seconds is not None:
                return float(compat.connect_timeout_seconds)
            return self._timeout
        if compat.first_byte_timeout_seconds is not None:
            return float(compat.first_byte_timeout_seconds)
        if compat.connect_timeout_seconds is not None:
            return float(compat.connect_timeout_seconds)
        return self._timeout

    def _effective_chunk_idle_timeout(self, compat: ModelCompatibility) -> Optional[float]:
        if compat.chunk_idle_timeout_seconds is not None:
            return float(compat.chunk_idle_timeout_seconds)
        return None

    def _effective_stream_deadline_seconds(self, compat: ModelCompatibility) -> float:
        if compat.total_stream_timeout_seconds is not None:
            return float(compat.total_stream_timeout_seconds)
        return self._timeout * 4.0

    def complete(
        self,
        request: LlmCompletionRequest,
        *,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> LlmCompletionResponse:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        _require(isinstance(compat, ModelCompatibility), 'llm-compat-invalid-type')
        endpoint = f'{self._base_url}/chat/completions'
        wire_payload = build_chat_completion_wire_payload(
            request,
            provider_id=self._provider_id,
            compat=compat,
            stream=False,
        )
        raw_req = json.dumps(wire_payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        req_headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        if self._api_key:
            req_headers['Authorization'] = f'Bearer {self._api_key}'
        req_timeout = self._effective_read_timeout(compat, streaming=False)
        raw_resp = b''
        for attempt in range(self._max_rate_limit_retries + 1):
            try:
                with self._egress_client.request_stream(
                    'POST',
                    endpoint,
                    body=raw_req,
                    headers=req_headers,
                    timeout=req_timeout,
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
                        # Explicit pre-inference HTTP 429 rejection (zero tokens billed); bounded retry.
                        time.sleep(_parse_retry_after_seconds(resp_headers, attempt))
                        continue
                    if status >= 400:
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
            raise LlmProviderError('llm-provider-response-shape')
        choices = doc.get('choices')
        if type(choices) is not list or len(choices) == 0 or type(choices[0]) is not dict:
            raise LlmProviderError('llm-provider-missing-choices')
        msg = choices[0].get('message')
        if type(msg) is not dict:
            raise LlmProviderError('llm-provider-missing-content')
        partial = choices[0].get('finish_reason') == 'length'
        raw_tcs = None if partial else msg.get('tool_calls')
        parsed_tcs = []
        if raw_tcs is not None:
            if type(raw_tcs) is not list:
                raise LlmProviderError('llm-provider-invalid-tool-calls')
            for item in raw_tcs:
                if type(item) is not dict or type(item.get('function')) is not dict:
                    raise LlmProviderError('llm-provider-invalid-tool-calls')
                fn = item['function']
                try:
                    parsed_tcs.append(
                        LlmToolCall(
                            call_id=item.get('id'),  # type: ignore[arg-type]
                            name=fn.get('name'),  # type: ignore[arg-type]
                            arguments_json=fn.get('arguments'),  # type: ignore[arg-type]
                        )
                    )
                except ValueError as exc:
                    raise LlmProviderError(f'llm-provider-invalid-tool-calls:{exc}') from exc
        raw_content = msg.get('content')
        if isinstance(raw_content, str):
            content = raw_content
        elif raw_content is None and (partial or parsed_tcs):
            content = ''
        else:
            raise LlmProviderError('llm-provider-missing-content')
        raw_reasoning = msg.get('reasoning_content')
        reasoning_out = raw_reasoning if (compat.capture_reasoning and isinstance(raw_reasoning, str)) else ''
        finish_reason = choices[0].get('finish_reason')
        if not isinstance(finish_reason, str) or not finish_reason:
            finish_reason = 'tool_calls' if parsed_tcs else 'stop'

        usage_raw = doc.get('usage')
        if type(usage_raw) is not dict:
            raise LlmProviderError('llm-provider-missing-usage')
        p_tok = usage_raw.get('prompt_tokens')
        c_tok = usage_raw.get('completion_tokens')
        t_tok = usage_raw.get('total_tokens')
        if type(p_tok) is not int or type(c_tok) is not int or type(t_tok) is not int:
            raise LlmProviderError('llm-provider-invalid-usage-counts')
        cached_tok = _extract_cached_prompt_tokens(usage_raw, p_tok)
        if any(m.image_refs for m in request.messages) and (
                doc.get('model') != request.model or choices[0].get('finish_reason') != 'stop' or len(choices) != 1):
            finish_reason = 'unverified'
        model_out = doc.get('model') if isinstance(doc.get('model'), str) and doc.get('model') else request.model

        try:
            return _build_normalized_response(
                content=content,
                finish_reason=finish_reason,
                model=model_out,
                provider_id=self._provider_id,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                total_tokens=t_tok,
                tool_calls=tuple(parsed_tcs),
                reasoning_content=reasoning_out,
                cached_prompt_tokens=cached_tok,
            )
        except ValueError as exc:
            raise LlmProviderError(f'llm-provider-normalization-failed:{exc}') from exc

    def _open_streaming_connection(
        self,
        payload_bytes: bytes,
        endpoint_path: str,
        *,
        timeout_seconds: Optional[float] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> Tuple[Iterator[bytes], Callable[[], None]]:
        endpoint = f'{self._base_url}{endpoint_path}'
        stream_headers = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream',
        }
        if self._api_key:
            stream_headers['Authorization'] = f'Bearer {self._api_key}'
        eff_timeout = float(timeout_seconds) if timeout_seconds is not None else self._timeout
        for attempt in range(self._max_rate_limit_retries + 1):
            if cancel_event is not None and cancel_event.is_set():
                raise LlmProviderError('llm-provider-stream-cancelled')
            try:
                status, resp_headers, body_iter, close_fn = self._egress_client.open_pinned_stream(
                    'POST',
                    endpoint,
                    body=payload_bytes,
                    headers=stream_headers,
                    timeout=eff_timeout,
                    max_bytes=self._max_stream_bytes,
                    chunk_size=16384,
                    incremental=True,
                )
                if status >= 400:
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
            except LlmProviderError:
                raise
            except SandboxEgressError as exc:
                raise _translate_egress_error(exc) from None
            except Exception as exc:
                raise LlmProviderError(f'llm-provider-transport-error:{type(exc).__name__}') from None
        raise LlmProviderError('llm-provider-http-error:429')

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        _require(isinstance(compat, ModelCompatibility), 'llm-compat-invalid-type')
        wire_payload = build_chat_completion_wire_payload(
            request,
            provider_id=self._provider_id,
            compat=compat,
            stream=True,
        )
        raw_req = json.dumps(wire_payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        body_iter, _close_conn = self._open_streaming_connection(
            raw_req,
            '/chat/completions',
            timeout_seconds=self._effective_read_timeout(compat, streaming=True),
            cancel_event=cancel_event,
        )

        chunk_idle_limit = self._effective_chunk_idle_timeout(compat)

        def _chunks() -> Iterator[bytes]:
            last_chunk_at: Optional[float] = None
            try:
                for chunk in body_iter:
                    now_m = time.monotonic()
                    if (
                        last_chunk_at is not None
                        and chunk_idle_limit is not None
                        and (now_m - last_chunk_at) > chunk_idle_limit
                    ):
                        _close_conn()
                        raise LlmProviderError('llm-provider-stream-chunk-idle-timeout')
                    if cancel_event is not None and cancel_event.is_set():
                        _close_conn()
                        raise LlmProviderError('llm-provider-stream-cancelled')
                    if chunk:
                        last_chunk_at = now_m
                        yield chunk
            except LlmProviderError:
                raise
            except SandboxEgressError as exc:
                raise _translate_egress_error(exc) from None
            except Exception as exc:
                raise LlmProviderError(f'llm-provider-transport-error:{type(exc).__name__}') from None

        aggregator = ToolCallChunkAggregator()
        text_parts: List[str] = []
        reasoning_parts: List[str] = []
        decoded_payload_bytes = 0
        seen_usage: Optional[LlmUsageRecord] = None
        seen_finish_reason = ''
        saw_choice_zero = False
        model_out = request.model
        saw_done = False
        deadline = time.monotonic() + self._effective_stream_deadline_seconds(compat)

        try:
            for sse_ev in iter_sse_events(
                _chunks(),
                max_total_bytes=self._max_stream_bytes,
                cancel_event=cancel_event,
                deadline_monotonic=deadline,
                close_on_cancel=_close_conn,
            ):
                data_str = sse_ev['data'].strip()
                if not data_str:
                    continue
                if saw_done:
                    raise LlmProviderError('llm-provider-data-after-done')
                if data_str == '[DONE]':
                    if not saw_choice_zero:
                        raise LlmProviderError('llm-provider-missing-choices')
                    if not seen_finish_reason:
                        raise LlmProviderError('llm-provider-stream-incomplete')
                    saw_done = True
                    content = ''.join(text_parts)
                    reasoning_content = ''.join(reasoning_parts)
                    tool_calls = aggregator.finalize() if seen_finish_reason != 'length' and aggregator.has_pending() else ()
                    fin = seen_finish_reason
                    resp_digest = ''
                    if seen_usage is not None:
                        norm = _build_normalized_response(
                            content=content,
                            finish_reason=fin,
                            model=model_out,
                            provider_id=self._provider_id,
                            prompt_tokens=seen_usage.prompt_tokens,
                            completion_tokens=seen_usage.completion_tokens,
                            total_tokens=seen_usage.total_tokens,
                            tool_calls=tool_calls,
                            reasoning_content=reasoning_content,
                            cached_prompt_tokens=seen_usage.cached_prompt_tokens,
                        )
                        resp_digest = norm.response_digest
                    yield LlmStreamEvent(
                        event_type='completed',
                        finish_reason=fin,
                        usage=seen_usage,
                        response_digest=resp_digest,
                        tool_calls=tool_calls,
                        content=content,
                        reasoning_content=reasoning_content,
                        model=model_out,
                        provider_id=self._provider_id,
                        stream_mode='incremental',
                    )
                    continue
                try:
                    doc = json.loads(data_str, parse_constant=_reject_nonfinite_json)
                    _check_json_depth(doc, max_depth=64)
                except Exception as exc:
                    raise LlmProviderError('llm-provider-invalid-json') from exc
                if type(doc) is not dict:
                    raise LlmProviderError('llm-provider-response-shape')
                if isinstance(doc.get('model'), str) and doc['model']:
                    model_out = doc['model']

                usage_raw = doc.get('usage')
                if usage_raw is not None:
                    if type(usage_raw) is not dict:
                        raise LlmProviderError('llm-provider-invalid-usage-counts')
                    p_tok = usage_raw.get('prompt_tokens')
                    c_tok = usage_raw.get('completion_tokens')
                    t_tok = usage_raw.get('total_tokens')
                    if type(p_tok) is not int or type(c_tok) is not int or type(t_tok) is not int:
                        raise LlmProviderError('llm-provider-invalid-usage-counts')
                    try:
                        usage_rec = LlmUsageRecord(
                            prompt_tokens=p_tok,
                            completion_tokens=c_tok,
                            total_tokens=t_tok,
                            provider_id=self._provider_id,
                            model=model_out,
                            cached_prompt_tokens=_extract_cached_prompt_tokens(usage_raw, p_tok),
                        )
                    except ValueError as exc:
                        raise LlmProviderError(f'llm-provider-normalization-failed:{exc}') from exc
                    if seen_usage is not None and seen_usage != usage_rec:
                        raise LlmProviderError('llm-provider-duplicate-terminal-event')
                    seen_usage = usage_rec
                    yield LlmStreamEvent(
                        event_type='usage',
                        usage=usage_rec,
                        model=model_out,
                        provider_id=self._provider_id,
                        stream_mode='incremental',
                    )

                choices = doc.get('choices')
                if choices is None:
                    if usage_raw is None:
                        raise LlmProviderError('llm-provider-missing-choices')
                    continue
                if type(choices) is not list:
                    raise LlmProviderError('llm-provider-missing-choices')
                for ch in choices:
                    if type(ch) is not dict:
                        raise LlmProviderError('llm-provider-missing-choices')
                    ch_idx = ch.get('index', 0)
                    if type(ch_idx) is not int or ch_idx < 0:
                        raise LlmProviderError('llm-provider-invalid-choice-index')
                    if ch_idx == 0:
                        saw_choice_zero = True
                    delta = ch.get('delta')
                    if isinstance(delta, dict) and ch_idx == 0:
                        if seen_finish_reason and (
                            delta.get('reasoning_content')
                            or delta.get('content')
                            or delta.get('tool_calls')
                        ):
                            raise LlmProviderError('llm-provider-data-after-finish')
                        r_chunk = delta.get('reasoning_content')
                        if isinstance(r_chunk, str) and r_chunk and compat.capture_reasoning:
                            decoded_payload_bytes += len(r_chunk.encode('utf-8'))
                            if decoded_payload_bytes > self._max_response_bytes:
                                raise LlmProviderError('llm-provider-response-too-large')
                            reasoning_parts.append(r_chunk)
                            yield LlmStreamEvent(
                                event_type='thinking_delta',
                                thinking_delta=r_chunk,
                                choice_index=ch_idx,
                                model=model_out,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                        c_chunk = delta.get('content')
                        if isinstance(c_chunk, str) and c_chunk:
                            decoded_payload_bytes += len(c_chunk.encode('utf-8'))
                            if decoded_payload_bytes > self._max_response_bytes:
                                raise LlmProviderError('llm-provider-response-too-large')
                            text_parts.append(c_chunk)
                            yield LlmStreamEvent(
                                event_type='text_delta',
                                text_delta=c_chunk,
                                choice_index=ch_idx,
                                model=model_out,
                                provider_id=self._provider_id,
                                stream_mode='incremental',
                            )
                        raw_tcs = delta.get('tool_calls')
                        if raw_tcs is not None:
                            if type(raw_tcs) is not list:
                                raise LlmProviderError('llm-provider-invalid-tool-calls')
                            for tc_item in raw_tcs:
                                if type(tc_item) is not dict:
                                    raise LlmProviderError('llm-provider-invalid-tool-calls')
                                tc_idx = tc_item.get('index')
                                if type(tc_idx) is not int:
                                    raise LlmProviderError('llm-provider-invalid-tool-call-index')
                                fn = tc_item.get('function')
                                if fn is not None and type(fn) is not dict:
                                    raise LlmProviderError('llm-provider-invalid-tool-calls')
                                tc_id = tc_item.get('id')
                                fn_name = fn.get('name') if isinstance(fn, dict) else None
                                fn_args = fn.get('arguments', '') if isinstance(fn, dict) else ''
                                if fn_args is None:
                                    fn_args = ''
                                aggregator.add_delta(
                                    slot_key=(ch_idx, tc_idx),
                                    tool_call_id=tc_id,
                                    name=fn_name,
                                    arguments_delta=fn_args,
                                )
                                if aggregator.overflow:
                                    continue
                                if fn_args:
                                    decoded_payload_bytes += len(fn_args.encode('utf-8'))
                                    if decoded_payload_bytes > self._max_response_bytes:
                                        raise LlmProviderError('llm-provider-response-too-large')
                                yield LlmStreamEvent(
                                    event_type='tool_call_delta',
                                    choice_index=ch_idx,
                                    tool_call_index=tc_idx,
                                    tool_call_id=tc_id or '',
                                    tool_name=fn_name or '',
                                    arguments_delta=fn_args,
                                    model=model_out,
                                    provider_id=self._provider_id,
                                    stream_mode='incremental',
                                )
                    fr = ch.get('finish_reason')
                    if isinstance(fr, str) and fr and ch_idx == 0:
                        if seen_finish_reason:
                            raise LlmProviderError('llm-provider-duplicate-terminal-event')
                        seen_finish_reason = fr
            if not saw_done:
                raise LlmProviderError('llm-provider-stream-eof-before-done')
        finally:
            _close_conn()


class DeterministicStubLlmAdapter:
    """Offline deterministic `LlmProviderPort` implementation for reproducible CI and local tests."""

    def __init__(self, *, provider_id: str = 'deterministic-stub') -> None:
        _require(isinstance(provider_id, str) and bool(provider_id.strip()), 'llm-provider-invalid-provider-id')
        self._provider_id = provider_id.strip()

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        if any(m.image_refs for m in request.messages):
            raise PermissionError('vision-unsupported-provider')
        prompt_tokens = sum(max(1, len(m.content.split())) for m in request.messages)
        if request.tools and request.messages[-1].role != 'tool':
            tool_call = LlmToolCall(
                call_id='call-stub-1',
                name=request.tools[0].name,
                arguments_json=json.dumps({'message': request.messages[-1].content.strip()}, sort_keys=True),
            )
            completion_tokens = max(1, min(4, request.max_tokens))
            return _build_normalized_response(
                content='',
                finish_reason='tool_calls',
                model=request.model,
                provider_id=self._provider_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
                tool_calls=(tool_call,),
            )
        last_user = next((m.content for m in reversed(request.messages) if m.role == 'user'), request.messages[-1].content)
        if request.response_format == 'json_object':
            verdict_doc = {
                'verdict': 'approved',
                'provider_id': self._provider_id,
                'model': request.model,
                'summary': last_user.strip()[:120],
            }
            reply = json.dumps(verdict_doc, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
            completion_tokens = max(1, min(request.max_tokens, (len(reply.encode('utf-8')) + 3) // 4))
        else:
            if request.messages[-1].role == 'tool':
                reply = f'[{self._provider_id}:{request.model}] tool_result={request.messages[-1].content.strip()}'
            else:
                reply = f'[{self._provider_id}:{request.model}] {last_user.strip()}'
            reply_words = reply.split()
            if len(reply_words) > request.max_tokens:
                reply = ' '.join(reply_words[:request.max_tokens])
                reply_words = reply.split()
            completion_tokens = max(1, len(reply_words))
        return _build_normalized_response(
            content=reply,
            finish_reason='stop',
            model=request.model,
            provider_id=self._provider_id,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        _require(isinstance(compat, ModelCompatibility), 'llm-compat-invalid-type')
        if cancel_event is not None and cancel_event.is_set():
            raise LlmProviderError('llm-provider-stream-cancelled')

        reasoning_text = ''
        if compat.capture_reasoning and any('[think]' in m.content for m in request.messages):
            reasoning_text = 'stub-internal-reasoning'
            yield LlmStreamEvent(
                event_type='thinking_delta',
                thinking_delta=reasoning_text,
                model=request.model,
                provider_id=self._provider_id,
                stream_mode='incremental',
            )

        resp = self.complete(request)
        if resp.tool_calls:
            for idx, tc in enumerate(resp.tool_calls):
                if cancel_event is not None and cancel_event.is_set():
                    raise LlmProviderError('llm-provider-stream-cancelled')
                args = tc.arguments_json
                mid = max(1, len(args) // 2)
                yield LlmStreamEvent(
                    event_type='tool_call_delta',
                    choice_index=0,
                    tool_call_index=idx,
                    tool_call_id=tc.call_id,
                    tool_name=tc.name,
                    arguments_delta=args[:mid],
                    model=resp.model,
                    provider_id=self._provider_id,
                    stream_mode='incremental',
                )
                if args[mid:]:
                    if cancel_event is not None and cancel_event.is_set():
                        raise LlmProviderError('llm-provider-stream-cancelled')
                    yield LlmStreamEvent(
                        event_type='tool_call_delta',
                        choice_index=0,
                        tool_call_index=idx,
                        arguments_delta=args[mid:],
                        model=resp.model,
                        provider_id=self._provider_id,
                        stream_mode='incremental',
                    )
        elif resp.content:
            words = resp.content.split(' ')
            for w_idx, w in enumerate(words):
                if cancel_event is not None and cancel_event.is_set():
                    raise LlmProviderError('llm-provider-stream-cancelled')
                piece = w if w_idx == 0 else (' ' + w)
                yield LlmStreamEvent(
                    event_type='text_delta',
                    text_delta=piece,
                    choice_index=0,
                    model=resp.model,
                    provider_id=self._provider_id,
                    stream_mode='incremental',
                )
        yield LlmStreamEvent(
            event_type='usage',
            usage=resp.usage,
            model=resp.model,
            provider_id=self._provider_id,
            stream_mode='incremental',
        )
        yield LlmStreamEvent(
            event_type='completed',
            finish_reason=resp.finish_reason,
            usage=resp.usage,
            response_digest=resp.response_digest,
            tool_calls=resp.tool_calls,
            content=resp.content,
            reasoning_content=reasoning_text if compat.capture_reasoning else '',
            model=resp.model,
            provider_id=self._provider_id,
            stream_mode='incremental',
        )


def probe_openai_compatible_provider(
    base_url: str,
    *,
    api_key: Optional[str] = None,
    timeout_seconds: float = 5.0,
    egress_client: Optional[PinnedEgressHttpClient] = None,
    egress_policy: Optional[SafeEgressPolicy] = None,
    resolver: Optional[Callable[..., Sequence[Tuple[Any, ...]]]] = None,
    ssl_context: Optional[ssl.SSLContext] = None,
    loopback_allowed_ports: Optional[Sequence[int]] = None,
    allow_private_endpoints: Optional[bool] = None,
) -> dict:
    """Zero-secret live health probe against `<base_url>/models` routed via `PinnedEgressHttpClient` (P1-22)."""
    clean_url = _validate_base_url(base_url)
    timeout = max(1.0, min(30.0, float(timeout_seconds)))
    endpoint = f'{clean_url}/models'
    headers = {'Accept': 'application/json'}
    if api_key:
        headers['Authorization'] = f'Bearer {api_key}'
    client = egress_client
    if client is None:
        policy = egress_policy or build_llm_egress_policy(
            clean_url,
            timeout_seconds=timeout,
            max_response_bytes=256 * 1024,
            loopback_allowed_ports=loopback_allowed_ports,
            allow_private_endpoints=allow_private_endpoints,
        )
        client = PinnedEgressHttpClient(
            policy,
            resolver=resolver or socket.getaddrinfo,
            ssl_context=ssl_context,
        )
    t0 = time.monotonic()
    try:
        with client.request_stream(
            'GET',
            endpoint,
            headers=headers,
            timeout=timeout,
            max_bytes=256 * 1024,
            chunk_size=65536,
        ) as (status, _, body_iter):
            raw = b''.join(body_iter)
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        if status >= 400:
            return {
                'reachable': False,
                'status_code': status,
                'latency_ms': latency_ms,
                'model_count': None,
                'error': f'upstream-http-{status}',
            }
        model_count: Optional[int] = None
        try:
            doc = json.loads(raw.decode('utf-8'))
            if isinstance(doc, dict) and isinstance(doc.get('data'), list):
                model_count = len(doc['data'])
        except Exception:
            model_count = None
        return {
            'reachable': 200 <= status < 300,
            'status_code': status,
            'latency_ms': latency_ms,
            'model_count': model_count,
            'error': None,
        }
    except SandboxEgressError as exc:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            'reachable': False,
            'status_code': None,
            'latency_ms': latency_ms,
            'model_count': None,
            'error': str(_translate_egress_error(exc)),
        }
    except LlmProviderError as exc:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            'reachable': False,
            'status_code': None,
            'latency_ms': latency_ms,
            'model_count': None,
            'error': str(exc),
        }
    except Exception as exc:
        latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            'reachable': False,
            'status_code': None,
            'latency_ms': latency_ms,
            'model_count': None,
            'error': f'upstream-probe-failed:{type(exc).__name__}',
        }


@dataclass(frozen=True)
class PinnedRouteTarget:
    """Single pre-verified execution target pinned by the Control Plane admission gate."""

    provider_record: Dict[str, Any]
    model_id: str
    offering_id: str = ''
    model_role: str = ''
    require_structured_output: bool = False
    context_window: Optional[int] = None
    completion_mode: str = ''
    compat: Optional[ModelCompatibility] = None


@dataclass(frozen=True)
class PinnedModelRoute:
    """Immutable pinned execution route with deterministic pre-verified failover targets."""

    primary: PinnedRouteTarget
    fallbacks: Tuple[PinnedRouteTarget, ...] = ()
    decision_context: Tuple[Tuple[str, str], ...] = ()

    def all_targets(self) -> Tuple[PinnedRouteTarget, ...]:
        return (self.primary,) + self.fallbacks


class ProviderCircuitBreaker:
    """Thread-safe passive per-provider circuit breaker (`closed` -> `open` -> `half_open`)."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        cooldown_seconds: float = 30.0,
        clock_fn: Optional[Callable[[], float]] = None,
        store_getter: Optional[Callable[[], Any]] = None,
        sync_ttl_seconds: float = 1.0,
    ) -> None:
        _require(type(failure_threshold) is int and 1 <= failure_threshold <= 100, 'circuit-invalid-threshold')
        _require(
            not isinstance(cooldown_seconds, bool)
            and isinstance(cooldown_seconds, (int, float))
            and math.isfinite(float(cooldown_seconds))
            and 0.1 <= float(cooldown_seconds) <= 3600.0,
            'circuit-invalid-cooldown',
        )
        self._failure_threshold = failure_threshold
        self._cooldown_seconds = float(cooldown_seconds)
        self._store_getter = store_getter
        self._sync_ttl = max(0.0, float(sync_ttl_seconds))
        self._clock = clock_fn or (time.time if store_getter is not None else time.monotonic)
        self._lock = threading.RLock()
        self._states: Dict[str, Dict[str, Any]] = {}
        self._probes_in_flight: set[str] = set()
        self._last_sync: float = -math.inf
        self._mutation_gen: int = 0

    def _get_store(self) -> Any:
        if self._store_getter is None:
            return None
        try:
            st = self._store_getter()
            return st if (st is not None and hasattr(st, 'list_provider_circuit_states')) else None
        except Exception:
            return None

    def _sync_from_store(self, *, force: bool = False) -> None:
        if self._store_getter is None:
            return
        now = float(self._clock())
        with self._lock:
            if not force and (now - self._last_sync) < self._sync_ttl:
                return
            gen_before = self._mutation_gen
        try:
            store = self._store_getter()
            if store is None or not hasattr(store, 'list_provider_circuit_states'):
                return
            remote = store.list_provider_circuit_states(
                failure_threshold=self._failure_threshold,
                now_unix=now,
            )
        except Exception:
            with self._lock:
                if self._mutation_gen == gen_before:
                    self._last_sync = now
            return
        if not isinstance(remote, dict):
            return
        with self._lock:
            if self._mutation_gen != gen_before:
                return
            refreshed: Dict[str, Dict[str, Any]] = {}
            for pid, snap in remote.items():
                if isinstance(snap, dict):
                    refreshed[str(pid)] = {
                        'consecutive_failures': int(snap.get('consecutive_failures', 0)),
                        'total_failures': int(snap.get('total_failures', 0)),
                        'total_successes': int(snap.get('total_successes', 0)),
                        'opened_until': float(snap.get('opened_until_epoch', 0.0)),
                        'last_error': str(snap.get('last_error', '')),
                    }
            self._states = refreshed
            self._last_sync = now

    def _entry(self, provider_id: str) -> Dict[str, Any]:
        ent = self._states.get(provider_id)
        if ent is None:
            ent = {
                'consecutive_failures': 0,
                'total_failures': 0,
                'total_successes': 0,
                'opened_until': 0.0,
                'last_error': '',
            }
            self._states[provider_id] = ent
        return ent

    def is_open(self, provider_id: str) -> bool:
        self._sync_from_store()
        now = float(self._clock())
        with self._lock:
            ent = self._states.get(provider_id)
            if ent is None:
                return False
            return float(ent['opened_until']) > now

    def try_admit(self, provider_id: str) -> bool:
        """Atomically admit an upstream attempt, permitting at most one concurrent probe when half-open."""
        if not provider_id:
            return True
        self._sync_from_store()
        now = float(self._clock())
        with self._lock:
            ent = self._states.get(provider_id)
            if ent is None:
                return True
            if float(ent['opened_until']) > now:
                return False
            if int(ent['consecutive_failures']) >= self._failure_threshold:
                if provider_id in self._probes_in_flight:
                    return False
                self._probes_in_flight.add(provider_id)
            return True

    def release_probe(self, provider_id: str) -> None:
        if not provider_id:
            return
        with self._lock:
            self._probes_in_flight.discard(provider_id)

    def open_provider_ids(self) -> List[str]:
        self._sync_from_store()
        now = float(self._clock())
        with self._lock:
            return sorted(pid for pid, ent in self._states.items() if float(ent['opened_until']) > now)

    def record_success(self, provider_id: str) -> None:
        if not provider_id:
            return
        now = float(self._clock())
        store = self._get_store()
        remote_snap: Optional[dict] = None
        if store is not None:
            try:
                remote_snap = store.record_provider_circuit_success(
                    provider_id,
                    failure_threshold=self._failure_threshold,
                    now_unix=now,
                )
            except Exception:
                remote_snap = None
        with self._lock:
            self._mutation_gen += 1
            self._probes_in_flight.discard(provider_id)
            ent = self._entry(provider_id)
            if isinstance(remote_snap, dict):
                ent['consecutive_failures'] = int(remote_snap.get('consecutive_failures', 0))
                ent['total_failures'] = int(remote_snap.get('total_failures', 0))
                ent['total_successes'] = int(remote_snap.get('total_successes', 0))
                ent['opened_until'] = float(remote_snap.get('opened_until_epoch', 0.0))
                ent['last_error'] = str(remote_snap.get('last_error', ''))
            else:
                ent['consecutive_failures'] = 0
                ent['opened_until'] = 0.0
                ent['total_successes'] = int(ent['total_successes']) + 1
                ent['last_error'] = ''

    def record_failure(self, provider_id: str, error: str = '') -> None:
        if not provider_id:
            return
        now = float(self._clock())
        store = self._get_store()
        remote_snap: Optional[dict] = None
        if store is not None:
            try:
                remote_snap = store.record_provider_circuit_failure(
                    provider_id,
                    failure_threshold=self._failure_threshold,
                    cooldown_seconds=self._cooldown_seconds,
                    error=error,
                    now_unix=now,
                )
            except Exception:
                remote_snap = None
        with self._lock:
            self._mutation_gen += 1
            self._probes_in_flight.discard(provider_id)
            ent = self._entry(provider_id)
            if isinstance(remote_snap, dict):
                ent['consecutive_failures'] = int(remote_snap.get('consecutive_failures', 0))
                ent['total_failures'] = int(remote_snap.get('total_failures', 0))
                ent['total_successes'] = int(remote_snap.get('total_successes', 0))
                ent['opened_until'] = float(remote_snap.get('opened_until_epoch', 0.0))
                ent['last_error'] = str(remote_snap.get('last_error', ''))
            else:
                ent['consecutive_failures'] = int(ent['consecutive_failures']) + 1
                ent['total_failures'] = int(ent['total_failures']) + 1
                ent['last_error'] = str(error)[:200]
                if int(ent['consecutive_failures']) >= self._failure_threshold:
                    ent['opened_until'] = now + self._cooldown_seconds

    def reset(self, provider_id: Optional[str] = None) -> None:
        with self._lock:
            self._mutation_gen += 1
            if provider_id is None:
                self._states.clear()
                self._probes_in_flight.clear()
            else:
                self._states.pop(provider_id, None)
                self._probes_in_flight.discard(provider_id)
            self._last_sync = -math.inf

    def snapshot(self, provider_id: str, *, force_sync: bool = False) -> dict:
        self._sync_from_store(force=force_sync)
        now = float(self._clock())
        with self._lock:
            ent = self._states.get(provider_id)
            if ent is None:
                return {
                    'circuit_state': 'closed',
                    'consecutive_failures': 0,
                    'total_failures': 0,
                    'total_successes': 0,
                    'cooldown_remaining_seconds': 0.0,
                    'last_error': '',
                }
            opened_until = float(ent['opened_until'])
            if opened_until > now:
                state = 'open'
                rem = round(opened_until - now, 2)
            elif int(ent['consecutive_failures']) >= self._failure_threshold:
                state = 'half_open'
                rem = 0.0
            else:
                state = 'closed'
                rem = 0.0
            return {
                'circuit_state': state,
                'consecutive_failures': int(ent['consecutive_failures']),
                'total_failures': int(ent['total_failures']),
                'total_successes': int(ent['total_successes']),
                'cooldown_remaining_seconds': rem,
                'last_error': str(ent['last_error']),
            }

    def all_snapshots(self, *, force_sync: bool = True) -> Dict[str, dict]:
        self._sync_from_store(force=force_sync)
        with self._lock:
            pids = sorted(self._states.keys())
        return {pid: self.snapshot(pid, force_sync=False) for pid in pids}


class ModelRoutingTelemetry:
    """Thread-safe zero-PII sliding-window latency and routing execution telemetry collector.

    Supports optional multi-replica persistence via `store_getter` with write-through
    sample merging, TTL read-through sync, `_mutation_gen` race protection, and DB outage backoff.
    """

    def __init__(
        self,
        *,
        window_size: int = 64,
        min_samples_for_routing: int = 3,
        max_offerings: int = 2048,
        store_getter: Optional[Callable[[], Any]] = None,
        sync_ttl_seconds: float = 1.0,
        clock_fn: Optional[Callable[[], float]] = None,
    ) -> None:
        _require(type(window_size) is int and 4 <= window_size <= 512, 'telemetry-invalid-window-size')
        _require(type(min_samples_for_routing) is int and 1 <= min_samples_for_routing <= window_size, 'telemetry-invalid-min-samples')
        _require(type(max_offerings) is int and 1 <= max_offerings <= 65536, 'telemetry-invalid-max-offerings')
        _require(
            not isinstance(sync_ttl_seconds, bool)
            and isinstance(sync_ttl_seconds, (int, float))
            and math.isfinite(float(sync_ttl_seconds))
            and float(sync_ttl_seconds) >= 0.0,
            'telemetry-invalid-sync-ttl',
        )
        self._window_size = window_size
        self._min_samples = min_samples_for_routing
        self._max_offerings = max_offerings
        self._store_getter = store_getter
        self._sync_ttl = float(sync_ttl_seconds)
        self._clock = clock_fn or time.monotonic
        self._lock = threading.Lock()
        self._offerings: Dict[str, Dict[str, Any]] = {}
        self._failovers_total = 0
        self._auto_routed_total = 0
        self._rule_rejections_total = 0
        self._last_sync: float = -math.inf
        self._mutation_gen: int = 0
        self._forget_gen: int = 0

    @staticmethod
    def _clean_samples(raw_samples: Any, *, max_len: int) -> List[int]:
        if not isinstance(raw_samples, list):
            return []
        cleaned: List[int] = []
        for x in raw_samples:
            if isinstance(x, bool) or not isinstance(x, (int, float)):
                continue
            fv = float(x)
            if not math.isfinite(fv):
                continue
            cleaned.append(max(1, min(3_600_000, int(round(fv)))))
        return cleaned[-max_len:]

    def _sync_from_store(self, *, force: bool = False) -> None:
        if self._store_getter is None:
            return
        now = float(self._clock())
        with self._lock:
            if not force and (now - self._last_sync) < self._sync_ttl:
                return
            gen_before = self._mutation_gen
        try:
            store = self._store_getter()
            if store is None or not hasattr(store, 'list_offering_telemetry_snapshots'):
                return
            remote = store.list_offering_telemetry_snapshots()
        except Exception:
            with self._lock:
                if self._mutation_gen == gen_before:
                    self._last_sync = now
            return
        if not isinstance(remote, dict):
            return
        ordered_items = sorted(
            ((str(oid), snap) for oid, snap in remote.items() if isinstance(snap, dict)),
            key=lambda kv: (str(kv[1].get('updated_at', '')), kv[0]),
            reverse=True,
        )
        with self._lock:
            if self._mutation_gen != gen_before:
                return
            refreshed: Dict[str, Dict[str, Any]] = {}
            for oid, snap in ordered_items[: self._max_offerings]:
                clean_s = self._clean_samples(snap.get('samples'), max_len=self._window_size)
                refreshed[oid] = {
                    'provider_id': str(snap.get('provider_id', '')),
                    'model_id': str(snap.get('model_id', '')),
                    'success_count': max(0, int(snap.get('success_count', 0))),
                    'failure_count': max(0, int(snap.get('failure_count', 0))),
                    'failover_in_count': max(0, int(snap.get('failover_in_count', 0))),
                    'samples': deque(clean_s, maxlen=self._window_size),
                    'last_observed_unix': now,
                }
            self._offerings = refreshed
            self._last_sync = now

    def record_attempt(
        self,
        *,
        offering_id: str,
        provider_id: str,
        model_id: str,
        latency_ms: int,
        success: bool,
        failover_used: bool = False,
    ) -> None:
        if not offering_id:
            return
        _require(
            not isinstance(latency_ms, bool)
            and isinstance(latency_ms, (int, float))
            and math.isfinite(float(latency_ms)),
            'telemetry-invalid-latency-ms',
        )
        lat = max(1, int(round(float(latency_ms))))
        now = float(self._clock())
        with self._lock:
            forget_gen_before = self._forget_gen
        remote_snap: Optional[dict] = None
        store_rejected = False
        if self._store_getter is not None:
            try:
                store = self._store_getter()
                if store is not None and hasattr(store, 'record_offering_telemetry_sample'):
                    remote_snap = store.record_offering_telemetry_sample(
                        offering_id,
                        provider_id=provider_id,
                        model_id=model_id,
                        latency_ms=lat,
                        success=bool(success),
                        failover_used=bool(failover_used),
                        window_size=self._window_size,
                    )
                    if remote_snap is None:
                        store_rejected = True
            except Exception:
                remote_snap = None
        with self._lock:
            self._mutation_gen += 1
            if store_rejected:
                existing = self._offerings.get(offering_id)
                if existing is not None and existing['provider_id'] == provider_id and existing['model_id'] == model_id:
                    self._offerings.pop(offering_id, None)
                self._last_sync = -math.inf
                return
            if self._forget_gen != forget_gen_before:
                self._last_sync = -math.inf
                if success and failover_used:
                    self._failovers_total += 1
                return
            ent = self._offerings.get(offering_id)
            if ent is None:
                while len(self._offerings) >= self._max_offerings:
                    oldest_oid = min(
                        self._offerings,
                        key=lambda k: float(self._offerings[k].get('last_observed_unix', 0.0)),
                    )
                    self._offerings.pop(oldest_oid, None)
                ent = {
                    'provider_id': provider_id,
                    'model_id': model_id,
                    'success_count': 0,
                    'failure_count': 0,
                    'failover_in_count': 0,
                    'samples': deque(maxlen=self._window_size),
                    'last_observed_unix': now,
                }
                self._offerings[offering_id] = ent
            elif ent['provider_id'] != provider_id or ent['model_id'] != model_id:
                ent['provider_id'] = provider_id
                ent['model_id'] = model_id
                ent['success_count'] = 0
                ent['failure_count'] = 0
                ent['failover_in_count'] = 0
                ent['samples'].clear()
            ent['last_observed_unix'] = now
            if isinstance(remote_snap, dict):
                r_succ = max(0, int(remote_snap.get('success_count', 0)))
                r_fail = max(0, int(remote_snap.get('failure_count', 0)))
                local_total = int(ent['success_count']) + int(ent['failure_count'])
                if (r_succ + r_fail) >= local_total:
                    clean_s = self._clean_samples(remote_snap.get('samples'), max_len=self._window_size)
                    ent['provider_id'] = str(remote_snap.get('provider_id', provider_id))
                    ent['model_id'] = str(remote_snap.get('model_id', model_id))
                    ent['success_count'] = r_succ
                    ent['failure_count'] = r_fail
                    ent['failover_in_count'] = max(0, int(remote_snap.get('failover_in_count', 0)))
                    ent['samples'] = deque(clean_s, maxlen=self._window_size)
                if success and failover_used:
                    self._failovers_total += 1
            else:
                if success:
                    ent['success_count'] = int(ent['success_count']) + 1
                    ent['samples'].append(lat)
                    if failover_used:
                        ent['failover_in_count'] = int(ent['failover_in_count']) + 1
                        self._failovers_total += 1
                else:
                    ent['failure_count'] = int(ent['failure_count']) + 1

    def forget_offering(self, offering_id: str) -> None:
        if not offering_id:
            return
        with self._lock:
            self._mutation_gen += 1
            self._forget_gen += 1
            self._offerings.pop(offering_id, None)
            self._last_sync = -math.inf

    def record_auto_route(self, *, matched: bool) -> None:
        with self._lock:
            if matched:
                self._auto_routed_total += 1
            else:
                self._rule_rejections_total += 1

    @staticmethod
    def _percentile(sorted_vals: List[int], pct: float) -> int:
        if not sorted_vals:
            return 0
        idx = int(math.ceil((pct / 100.0) * len(sorted_vals))) - 1
        idx = max(0, min(len(sorted_vals) - 1, idx))
        return int(sorted_vals[idx])

    def _format_entry(self, ent: Dict[str, Any]) -> dict:
        samples = sorted(int(x) for x in ent['samples'])
        succ = int(ent['success_count'])
        fail = int(ent['failure_count'])
        total = succ + fail
        return {
            'provider_id': str(ent['provider_id']),
            'model_id': str(ent['model_id']),
            'sample_count': len(samples),
            'observed_latency_ms_p50': self._percentile(samples, 50.0) if samples else None,
            'observed_latency_ms_p95': self._percentile(samples, 95.0) if samples else None,
            'success_count': succ,
            'failure_count': fail,
            'failover_in_count': int(ent['failover_in_count']),
            'error_rate': round(fail / total, 4) if total > 0 else 0.0,
        }

    def offering_snapshot(self, offering_id: str, *, force_sync: bool = False) -> Optional[dict]:
        self._sync_from_store(force=force_sync)
        with self._lock:
            ent = self._offerings.get(offering_id)
            if ent is None:
                return None
            return self._format_entry(ent)

    def all_offering_snapshots(self, *, force_sync: bool = True) -> Dict[str, dict]:
        self._sync_from_store(force=force_sync)
        with self._lock:
            return {oid: self._format_entry(ent) for oid, ent in sorted(self._offerings.items())}

    def observed_p50_by_offering(
        self,
        *,
        min_samples: Optional[int] = None,
        force_sync: bool = False,
    ) -> Dict[str, int]:
        if min_samples is None:
            threshold = self._min_samples
        else:
            _require(type(min_samples) is int and min_samples >= 1, 'telemetry-invalid-min-samples')
            threshold = min_samples
        self._sync_from_store(force=force_sync)
        out: Dict[str, int] = {}
        with self._lock:
            for oid, ent in self._offerings.items():
                samples = sorted(int(x) for x in ent['samples'])
                if len(samples) >= threshold:
                    p50 = self._percentile(samples, 50.0)
                    if p50 > 0:
                        out[oid] = p50
        return out

    def counters(self) -> dict:
        with self._lock:
            return {
                'failovers_total': int(self._failovers_total),
                'auto_routed_total': int(self._auto_routed_total),
                'rule_rejections_total': int(self._rule_rejections_total),
                'tracked_offerings': len(self._offerings),
            }

    def summary(self, *, force_sync: bool = False) -> dict:
        self._sync_from_store(force=force_sync)
        with self._lock:
            offerings_map = {oid: self._format_entry(self._offerings[oid]) for oid in sorted(self._offerings)}
            return {
                'failovers_total': int(self._failovers_total),
                'auto_routed_total': int(self._auto_routed_total),
                'rule_rejections_total': int(self._rule_rejections_total),
                'min_samples_for_routing': self._min_samples,
                'offerings': offerings_map,
            }


def _validate_structured_json_object(content: str, *, role: str) -> None:
    try:
        parsed = json.loads(content, parse_constant=_reject_nonfinite_json)
    except Exception as exc:
        raise LlmProviderError(f'llm-provider-structured-output-invalid:{role or "unknown"}') from exc
    if type(parsed) is not dict:
        raise LlmProviderError(f'llm-provider-structured-output-not-object:{role or "unknown"}')


def _normalize_provider_kind_for_telemetry(kind: str) -> str:
    k = str(kind or '').strip().lower()
    if k in ('openai_compat', 'anthropic', 'gemini', 'deterministic_stub'):
        return k
    if k == 'stub':
        return 'deterministic_stub'
    return 'unknown'


def _safe_telemetry_start_ns(pipeline: Any, handle: Any) -> int:
    try:
        if handle is not None and pipeline is not None and getattr(pipeline, 'enabled', False):
            return int(handle.now_unix_nano())
    except Exception:
        return 0
    return 0


def _record_llm_generation_span(
    pipeline: Any,
    handle: Any,
    *,
    start_ns: int,
    req_model: str,
    resp_model: str,
    req_max_tokens: int,
    provider_id: str,
    provider_kind: str,
    offering_id: str,
    wire_protocol: str,
    failover_used: bool,
    skipped_open: int,
    latency_ms: int,
    ttfe_ms: Optional[int],
    finish_reason: str,
    input_tokens: Optional[int],
    output_tokens: Optional[int],
    total_tokens: Optional[int],
    tool_calls_count: int,
    status_code: str,
    level: str,
    status_message: str,
    anomaly_code: str,
    cached_prompt_tokens: Optional[int] = None,
) -> None:
    try:
        if pipeline is None or not getattr(pipeline, 'enabled', False) or handle is None or not getattr(handle, 'sampled', False):
            return
        pk = _normalize_provider_kind_for_telemetry(provider_kind)
        attrs: Dict[str, Any] = {
            'gen_ai.operation.name': 'chat',
            'gen_ai.provider.name': pk,
            'gen_ai.system': pk,
            'gen_ai.request.model': req_model,
            'gen_ai.response.model': resp_model or req_model,
            'gen_ai.request.max_tokens': int(req_max_tokens),
            'veronica.provider_kind': pk,
            'veronica.provider_id': provider_id,
            'veronica.offering_id': offering_id,
            'veronica.wire_protocol': wire_protocol or 'unknown',
            'veronica.failover_used': bool(failover_used),
            'veronica.skipped_open_circuits': int(skipped_open),
            'veronica.latency_ms': int(latency_ms),
            'veronica.tool_calls_count': int(tool_calls_count),
        }
        if ttfe_ms is not None:
            attrs['veronica.ttfe_ms'] = int(ttfe_ms)
        if finish_reason:
            attrs['veronica.finish_reason'] = finish_reason
            attrs['gen_ai.response.finish_reasons'] = (finish_reason,)
        if input_tokens is not None:
            in_i = int(input_tokens)
            attrs['gen_ai.usage.input_tokens'] = in_i
            if cached_prompt_tokens is not None and type(cached_prompt_tokens) is int and cached_prompt_tokens > 0:
                eff_cached = min(cached_prompt_tokens, max(0, in_i))
                if eff_cached > 0:
                    attrs['gen_ai.usage.cache_read.input_tokens'] = eff_cached
        if output_tokens is not None:
            attrs['gen_ai.usage.output_tokens'] = int(output_tokens)
        if total_tokens is not None:
            attrs['gen_ai.usage.total_tokens'] = int(total_tokens)
        pipeline.record_span(
            handle,
            name='veronica.llm.generation',
            stage='llm.generation',
            kind='client',
            observation_type='generation',
            start_time_unix_nano=start_ns,
            end_time_unix_nano=handle.now_unix_nano(),
            status_code=status_code,
            level=level,
            status_message=status_message,
            anomaly_code=anomaly_code,
            anchor_key='llm.generation',
            attrs=attrs,
        )
    except Exception:
        pass


class _ContextBackedLocal:
    """ContextVar-backed compatibility facade for `RoutingLlmProviderAdapter._local`."""

    __slots__ = ('_adapter',)

    def __init__(self, adapter: 'RoutingLlmProviderAdapter') -> None:
        object.__setattr__(self, '_adapter', adapter)

    @property
    def last_receipt(self) -> Optional[dict]:
        return self._adapter.last_execution_receipt()

    @last_receipt.setter
    def last_receipt(self, value: Optional[dict]) -> None:
        self._adapter._set_last_receipt(value)

    @property
    def route_stack(self) -> Tuple[Optional[PinnedModelRoute], ...]:
        return self._adapter._route_stack_var.get()


class RoutingLlmProviderAdapter:
    """Tenant-aware dynamic LLM provider router implementing both `LlmProviderPort` and `StreamingLlmProviderPort`.

    When a `PinnedModelRoute` is bound via `pin_route(...)` by the runtime admission gate,
    dispatches directly to the pinned `provider_record` without re-resolving by `model_id`
    (preventing split-brain routing across same-named models), skips open-circuit providers,
    and performs pre-output active failover across pre-verified `fallbacks`.
    """

    def __init__(
        self,
        *,
        tenant_id: str,
        resolve_provider_fn: Callable[[str, str], Optional[dict]],
        fallback_provider: LlmProviderPort,
        circuit_breaker: Optional[ProviderCircuitBreaker] = None,
        telemetry: Optional[ModelRoutingTelemetry] = None,
    ) -> None:
        self._tenant_id = tenant_id
        self._resolve_provider_fn = resolve_provider_fn
        self._fallback = fallback_provider
        self._circuit_breaker = circuit_breaker
        self._telemetry = telemetry
        # Per-instance ContextVars prevent `id(self)` address-reuse collisions and share zero mutable state (P1-5).
        self._route_stack_var: contextvars.ContextVar[Tuple[Optional[PinnedModelRoute], ...]] = contextvars.ContextVar(
            f'veronica_route_stack_{id(self)}',
            default=(),
        )
        self._last_receipt_var: contextvars.ContextVar[Optional[dict]] = contextvars.ContextVar(
            f'veronica_last_receipt_{id(self)}',
            default=None,
        )
        self._local = _ContextBackedLocal(self)

    def _current_pinned_route(self) -> Optional[PinnedModelRoute]:
        stack = self._route_stack_var.get()
        if stack:
            return stack[-1]
        return None

    def pinned_targets(self) -> Tuple[PinnedRouteTarget, ...]:
        route = self._current_pinned_route()
        return route.all_targets() if route else ()

    def last_execution_receipt(self) -> Optional[dict]:
        rec = self._last_receipt_var.get()
        return copy.deepcopy(rec) if isinstance(rec, dict) else None

    def _set_last_receipt(self, rec: Optional[dict]) -> None:
        if rec is None:
            self._last_receipt_var.set(None)
        else:
            self._last_receipt_var.set(copy.deepcopy(rec))

    @contextlib.contextmanager
    def pin_route(self, route: Optional[PinnedModelRoute]) -> Iterator[None]:
        prev_stack = self._route_stack_var.get()
        prev_receipt = self._last_receipt_var.get()
        self._route_stack_var.set((*prev_stack, route))
        self._last_receipt_var.set(None)
        try:
            yield
        finally:
            cur_s = self._route_stack_var.get()
            self._route_stack_var.set(cur_s[:-1] if len(cur_s) > 1 else ())
            self._last_receipt_var.set(prev_receipt)

    def _build_adapter_from_record(
        self,
        rec: Optional[dict],
        *,
        wire_protocol: str = 'openai_chat',
    ) -> LlmProviderPort:
        if rec is None:
            return self._fallback
        kind = str(rec.get('provider_kind', ''))
        eff_proto = wire_protocol if wire_protocol in _WIRE_PROTOCOLS else 'openai_chat'
        if kind == 'openai_compat' and eff_proto != 'openai_chat':
            return _build_openai_compat_llm_adapter(rec, wire_protocol=eff_proto)
        desc = DEFAULT_LLM_PROVIDER_REGISTRY.get(kind)
        if desc is None:
            raise LlmProviderError(f'llm-provider-unsupported-kind:{kind}')
        return desc.adapter_factory(rec)

    def _call_build_adapter(
        self,
        rec: Optional[dict],
        wire_protocol: str = 'openai_chat',
    ) -> LlmProviderPort:
        fn = self._build_adapter_from_record
        if wire_protocol == 'openai_chat':
            return fn(rec)
        return fn(rec, wire_protocol=wire_protocol)

    def _select_provider(self, model: str) -> LlmProviderPort:
        rec = self._resolve_provider_fn(self._tenant_id, model)
        return self._build_adapter_from_record(rec)

    @staticmethod
    def _resolve_target_compat(
        target: PinnedRouteTarget,
        fallback_compat: ModelCompatibility,
    ) -> ModelCompatibility:
        return target.compat if target.compat is not None else fallback_compat

    @staticmethod
    def _is_safe_pre_inference_failover_error(exc: LlmProviderError) -> bool:
        """Failover ONLY on guaranteed pre-inference rejections to uphold BP03R1 zero double-billing."""
        if isinstance(exc, LlmProviderCircuitOpenError):
            return True
        msg = str(exc)
        return msg.startswith((
            'llm-provider-circuit-open:',
            'llm-provider-http-error:429',
            'llm-provider-http-error:401',
            'llm-provider-http-error:403',
            'llm-provider-http-error:404',
            'llm-provider-transport-error:ConnectionRefusedError',
            'llm-provider-transport-error:gaierror',
            'llm-provider-egress-blocked:egress-dns-resolution-failed',
            'llm-provider-egress-blocked:egress-dns-empty',
        ))

    @staticmethod
    def _prepare_target_request(
        request: LlmCompletionRequest,
        target: PinnedRouteTarget,
        *,
        target_compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
        is_failover: bool = False,
        strip_reasoning: bool = False,
    ) -> LlmCompletionRequest:
        _ = is_failover  # Provenance matching handles both forward and reverse failover uniformly.
        new_fmt = 'json_object' if target.require_structured_output else request.response_format
        target_pid = str(target.provider_record.get('provider_id', ''))
        target_mid = target.model_id
        replay_allowed = target_compat.reasoning_replay in ('same_turn', 'required_for_tool_continuation')

        def _should_keep_reasoning(m: LlmMessage) -> bool:
            if not (m.reasoning_content or m.reasoning_opaque):
                return False
            if strip_reasoning or not replay_allowed:
                return False
            # Strict bidirectional BP03R2 provenance enforcement (fail-closed on unknown provenance):
            # replay reasoning (including opaque native signatures) ONLY to the exact (provider_id, model_id)
            # that produced it.
            return (
                bool(m.reasoning_provider_id)
                and bool(m.reasoning_model_id)
                and m.reasoning_provider_id == target_pid
                and m.reasoning_model_id == target_mid
            )

        new_msgs = tuple(
            m if (not (m.reasoning_content or m.reasoning_opaque) or _should_keep_reasoning(m))
            else replace(m, reasoning_content='', reasoning_opaque='', reasoning_provider_id='', reasoning_model_id='')
            for m in request.messages
        )
        if target.model_id == request.model and new_fmt == request.response_format and new_msgs is request.messages:
            return request
        return replace(request, model=target.model_id, response_format=new_fmt, messages=new_msgs)

    @staticmethod
    def _complete_single(
        selected: LlmProviderPort,
        request: LlmCompletionRequest,
        *,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> LlmCompletionResponse:
        if _adapter_accepts_kwarg(selected.complete, 'compat'):
            return selected.complete(request, compat=compat)  # type: ignore[call-arg]
        return selected.complete(request)

    def complete(
        self,
        request: LlmCompletionRequest,
        *,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> LlmCompletionResponse:
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        tp = current_telemetry_pipeline()
        th = current_trace_handle()
        pinned = self._current_pinned_route()
        if pinned is None:
            rec = self._resolve_provider_fn(self._tenant_id, request.model)
            pid = str(rec.get('provider_id', '')) if isinstance(rec, dict) else ''
            pkind = str(rec.get('provider_kind', 'stub')) if isinstance(rec, dict) else 'stub'
            if self._circuit_breaker is not None and pid and not self._circuit_breaker.try_admit(pid):
                raise LlmProviderCircuitOpenError(f'llm-provider-circuit-open:{pid}')
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            try:
                resp_unpinned = self._complete_single(
                    self._call_build_adapter(rec, compat.wire_protocol),
                    request,
                    compat=compat,
                )
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.record_success(pid)
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model, resp_model=resp_unpinned.model,
                    req_max_tokens=request.max_tokens, provider_id=pid or resp_unpinned.provider_id,
                    provider_kind=pkind, offering_id='', wire_protocol=compat.wire_protocol,
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=lat_ms,
                    finish_reason=resp_unpinned.finish_reason,
                    input_tokens=resp_unpinned.usage.prompt_tokens,
                    output_tokens=resp_unpinned.usage.completion_tokens,
                    total_tokens=resp_unpinned.usage.total_tokens,
                    cached_prompt_tokens=resp_unpinned.usage.cached_prompt_tokens,
                    tool_calls_count=len(resp_unpinned.tool_calls),
                    status_code='ok', level='DEFAULT', status_message='', anomaly_code='',
                )
                return resp_unpinned
            except LlmProviderError as exc:
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.record_failure(pid, str(exc))
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model, resp_model=request.model,
                    req_max_tokens=request.max_tokens, provider_id=pid,
                    provider_kind=pkind, offering_id='', wire_protocol=compat.wire_protocol,
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=None,
                    finish_reason='error', input_tokens=None, output_tokens=None, total_tokens=None,
                    tool_calls_count=0, status_code='error', level='ERROR',
                    status_message=str(exc), anomaly_code='PROVIDER_ERROR',
                )
                raise
            except BaseException as exc:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model, resp_model=request.model,
                    req_max_tokens=request.max_tokens, provider_id=pid,
                    provider_kind=pkind, offering_id='', wire_protocol=compat.wire_protocol,
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=None,
                    finish_reason='cancelled', input_tokens=None, output_tokens=None, total_tokens=None,
                    tool_calls_count=0, status_code='error', level='WARNING',
                    status_message=str(exc) or type(exc).__name__, anomaly_code='GENERATION_ABORTED',
                )
                raise
        targets = pinned.all_targets()
        if any(m.image_refs for m in request.messages):
            targets = targets[:1]
        last_exc: Optional[LlmProviderError] = None
        selected_target: Optional[PinnedRouteTarget] = None
        selected_compat: ModelCompatibility = compat
        selected_lat_ms = 0
        selected_start_ns = 0
        selected_failover = False
        resp: Optional[LlmCompletionResponse] = None
        skipped_open = 0
        for idx, target in enumerate(targets):
            pid = str(target.provider_record.get('provider_id', ''))
            pkind = str(target.provider_record.get('provider_kind', 'stub'))
            if self._circuit_breaker is not None and pid and not self._circuit_breaker.try_admit(pid):
                skipped_open += 1
                continue
            target_compat = self._resolve_target_compat(target, compat)
            eff_req = self._prepare_target_request(
                request,
                target,
                target_compat=target_compat,
                is_failover=(idx > 0),
                strip_reasoning=(target_compat.reasoning_replay == 'disabled'),
            )
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            try:
                resp = self._complete_single(
                    self._call_build_adapter(target.provider_record, target_compat.wire_protocol),
                    eff_req,
                    compat=target_compat,
                )
                if not target_compat.capture_reasoning and resp.reasoning_content:
                    resp = replace(resp, reasoning_content='')
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                failover_used = idx > 0 or skipped_open > 0
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.record_success(pid)
                if self._telemetry is not None:
                    self._telemetry.record_attempt(
                        offering_id=target.offering_id,
                        provider_id=pid,
                        model_id=target.model_id,
                        latency_ms=lat_ms,
                        success=True,
                        failover_used=failover_used,
                    )
                selected_target = target
                selected_compat = target_compat
                selected_lat_ms = lat_ms
                selected_start_ns = s_ns
                selected_failover = failover_used
                self._set_last_receipt({
                    'executed_provider_id': pid,
                    'executed_model_id': target.model_id,
                    'executed_offering_id': target.offering_id,
                    'executed_latency_ms': lat_ms,
                    'failover_used': failover_used,
                    'executed_compat': target_compat.to_public_dict(),
                })
                break
            except LlmProviderError as exc:
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.record_failure(pid, str(exc))
                if self._telemetry is not None:
                    self._telemetry.record_attempt(
                        offering_id=target.offering_id,
                        provider_id=pid,
                        model_id=target.model_id,
                        latency_ms=lat_ms,
                        success=False,
                        failover_used=False,
                    )
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=eff_req.model, resp_model=target.model_id,
                    req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                    offering_id=target.offering_id, wire_protocol=target_compat.wire_protocol,
                    failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                    latency_ms=lat_ms, ttfe_ms=None, finish_reason='error',
                    input_tokens=None, output_tokens=None, total_tokens=None, tool_calls_count=0,
                    status_code='error', level='ERROR', status_message=str(exc),
                    anomaly_code='PROVIDER_ATTEMPT_FAILED',
                )
                last_exc = exc
                if not self._is_safe_pre_inference_failover_error(exc):
                    raise
                continue
            except BaseException as exc:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=eff_req.model, resp_model=target.model_id,
                    req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                    offering_id=target.offering_id, wire_protocol=target_compat.wire_protocol,
                    failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                    latency_ms=lat_ms, ttfe_ms=None, finish_reason='cancelled',
                    input_tokens=None, output_tokens=None, total_tokens=None, tool_calls_count=0,
                    status_code='error', level='WARNING',
                    status_message=str(exc) or type(exc).__name__, anomaly_code='GENERATION_ABORTED',
                )
                raise
        if resp is None or selected_target is None:
            if last_exc is not None:
                raise last_exc
            raise LlmProviderCircuitOpenError('llm-provider-all-circuits-open')
        # Validate structured output AFTER breaking out of failover loop so a billable response never double-bills.
        sel_pid = str(selected_target.provider_record.get('provider_id', ''))
        sel_pkind = str(selected_target.provider_record.get('provider_kind', 'stub'))
        try:
            if selected_target.require_structured_output and resp.finish_reason != 'length' and not resp.tool_calls:
                _validate_structured_json_object(resp.content, role=selected_target.model_role)
        except BaseException:
            _record_llm_generation_span(
                tp, th, start_ns=selected_start_ns, req_model=request.model, resp_model=resp.model,
                req_max_tokens=request.max_tokens, provider_id=sel_pid, provider_kind=sel_pkind,
                offering_id=selected_target.offering_id, wire_protocol=selected_compat.wire_protocol,
                failover_used=selected_failover, skipped_open=skipped_open,
                latency_ms=selected_lat_ms, ttfe_ms=selected_lat_ms, finish_reason=resp.finish_reason,
                input_tokens=resp.usage.prompt_tokens, output_tokens=resp.usage.completion_tokens,
                total_tokens=resp.usage.total_tokens, cached_prompt_tokens=resp.usage.cached_prompt_tokens,
                tool_calls_count=len(resp.tool_calls),
                status_code='error', level='ERROR', status_message='structured_output_invalid',
                anomaly_code='STRUCTURED_OUTPUT_VALIDATION_FAILED',
            )
            raise
        _record_llm_generation_span(
            tp, th, start_ns=selected_start_ns, req_model=request.model, resp_model=resp.model,
            req_max_tokens=request.max_tokens, provider_id=sel_pid, provider_kind=sel_pkind,
            offering_id=selected_target.offering_id, wire_protocol=selected_compat.wire_protocol,
            failover_used=selected_failover, skipped_open=skipped_open,
            latency_ms=selected_lat_ms, ttfe_ms=selected_lat_ms, finish_reason=resp.finish_reason,
            input_tokens=resp.usage.prompt_tokens, output_tokens=resp.usage.completion_tokens,
            total_tokens=resp.usage.total_tokens, cached_prompt_tokens=resp.usage.cached_prompt_tokens,
            tool_calls_count=len(resp.tool_calls),
            status_code='ok',
            level='WARNING' if selected_failover else 'DEFAULT',
            status_message='',
            anomaly_code='ROUTE_FAILOVER' if selected_failover else '',
        )
        return resp

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        """Synchronous entry capturing trace & pinned route BEFORE returning generator (P0-2)."""
        from veronica.telemetry.context import current_telemetry_pipeline, current_trace_handle

        tp = current_telemetry_pipeline()
        th = current_trace_handle()
        pinned = self._current_pinned_route()
        return self._stream_impl(
            request,
            cancel_event=cancel_event,
            compat=compat,
            pinned=pinned,
            telemetry_pipeline=tp,
            trace_handle=th,
        )

    def _stream_impl(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
        pinned: Optional[PinnedModelRoute] = None,
        telemetry_pipeline: Any = None,
        trace_handle: Any = None,
    ) -> Iterator[LlmStreamEvent]:
        tp = telemetry_pipeline
        th = trace_handle
        if pinned is None:
            rec = self._resolve_provider_fn(self._tenant_id, request.model)
            pid = str(rec.get('provider_id', '')) if isinstance(rec, dict) else ''
            pkind = str(rec.get('provider_kind', 'stub')) if isinstance(rec, dict) else 'stub'
            if self._circuit_breaker is not None and pid and not self._circuit_breaker.try_admit(pid):
                raise LlmProviderCircuitOpenError(f'llm-provider-circuit-open:{pid}')
            selected = self._call_build_adapter(rec, compat.wire_protocol)
            yielded_unpinned = False
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            ttfe_ms: Optional[int] = None
            comp_ev: Optional[LlmStreamEvent] = None
            seen_stream_usage: Optional[LlmUsageRecord] = None
            span_emitted = False
            try:
                for ev in self._stream_single(selected, request, cancel_event=cancel_event, compat=compat):
                    is_hidden_thinking = (
                        ev.event_type == 'thinking_delta'
                        and (not compat.capture_reasoning or not compat.expose_reasoning_to_client)
                    )
                    if ev.event_type == 'usage' and ev.usage is not None:
                        seen_stream_usage = ev.usage
                    if ttfe_ms is None and not is_hidden_thinking and ev.event_type != 'usage':
                        ttfe_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    if ev.event_type == 'completed':
                        comp_ev = ev
                    yielded_unpinned = True
                    yield ev
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                cancelled_u = cancel_event is not None and cancel_event.is_set()
                if self._circuit_breaker is not None and pid:
                    if cancelled_u:
                        self._circuit_breaker.release_probe(pid)
                    else:
                        self._circuit_breaker.record_success(pid)
                u = (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else seen_stream_usage)
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model,
                    resp_model=(comp_ev.model if comp_ev and comp_ev.model else request.model),
                    req_max_tokens=request.max_tokens, provider_id=pid, provider_kind=pkind,
                    offering_id='', wire_protocol=compat.wire_protocol,
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                    finish_reason=('cancelled' if cancelled_u else (comp_ev.finish_reason if comp_ev else 'unknown')),
                    input_tokens=(u.prompt_tokens if u else None),
                    output_tokens=(u.completion_tokens if u else None),
                    total_tokens=(u.total_tokens if u else None),
                    cached_prompt_tokens=(u.cached_prompt_tokens if u else None),
                    tool_calls_count=(len(comp_ev.tool_calls) if comp_ev else 0),
                    status_code=('error' if cancelled_u or comp_ev is None else 'ok'),
                    level=('WARNING' if cancelled_u or comp_ev is None else 'DEFAULT'),
                    status_message=('cancelled' if cancelled_u else ('' if comp_ev is not None else 'unknown_error')),
                    anomaly_code=('GENERATION_CANCELLED' if cancelled_u else ('' if comp_ev is not None else 'STREAM_EOF_WITHOUT_COMPLETED')),
                )
                span_emitted = True
            except LlmProviderError as exc:
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                if not yielded_unpinned and self._circuit_breaker is not None and pid and not (cancel_event is not None and cancel_event.is_set()):
                    self._circuit_breaker.record_failure(pid, str(exc))
                elif self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                u_err = (
                    (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else seen_stream_usage)
                    if yielded_unpinned
                    else None
                )
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model,
                    resp_model=(comp_ev.model if comp_ev and comp_ev.model else request.model),
                    req_max_tokens=request.max_tokens, provider_id=pid, provider_kind=pkind,
                    offering_id='', wire_protocol=compat.wire_protocol,
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                    finish_reason='error',
                    input_tokens=(u_err.prompt_tokens if u_err else None),
                    output_tokens=(u_err.completion_tokens if u_err else None),
                    total_tokens=(u_err.total_tokens if u_err else None),
                    cached_prompt_tokens=(u_err.cached_prompt_tokens if u_err else None),
                    tool_calls_count=(len(comp_ev.tool_calls) if comp_ev else 0),
                    status_code='error', level='ERROR',
                    status_message=str(exc), anomaly_code='PROVIDER_ERROR',
                )
                span_emitted = True
                raise
            except BaseException:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                if not span_emitted:
                    lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    u_abort = (
                        (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else seen_stream_usage)
                        if yielded_unpinned
                        else None
                    )
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=request.model,
                        resp_model=(comp_ev.model if comp_ev and comp_ev.model else request.model),
                        req_max_tokens=request.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id='', wire_protocol=compat.wire_protocol,
                        failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                        finish_reason='cancelled',
                        input_tokens=(u_abort.prompt_tokens if u_abort else None),
                        output_tokens=(u_abort.completion_tokens if u_abort else None),
                        total_tokens=(u_abort.total_tokens if u_abort else None),
                        cached_prompt_tokens=(u_abort.cached_prompt_tokens if u_abort else None),
                        tool_calls_count=(len(comp_ev.tool_calls) if comp_ev else 0),
                        status_code='error', level='WARNING',
                        status_message='cancelled', anomaly_code='STREAM_CLOSED_EARLY',
                    )
                raise
            return

        targets = pinned.all_targets()
        if any(m.image_refs for m in request.messages):
            targets = targets[:1]
        last_exc: Optional[LlmProviderError] = None
        skipped_open = 0
        for idx, target in enumerate(targets):
            pid = str(target.provider_record.get('provider_id', ''))
            pkind = str(target.provider_record.get('provider_kind', 'stub'))
            if self._circuit_breaker is not None and pid and not self._circuit_breaker.try_admit(pid):
                skipped_open += 1
                continue
            target_compat = self._resolve_target_compat(target, compat)
            eff_req = self._prepare_target_request(
                request,
                target,
                target_compat=target_compat,
                is_failover=(idx > 0),
                strip_reasoning=(target_compat.reasoning_replay == 'disabled'),
            )
            yielded_any = False
            recorded_success = False
            recorded_telemetry = False
            span_emitted = False
            ttfe_ms = None
            comp_ev = None
            seen_stream_usage = None
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            try:
                adapter = self._call_build_adapter(
                    target.provider_record, target_compat.wire_protocol
                )
                for ev in self._stream_single(adapter, eff_req, cancel_event=cancel_event, compat=target_compat):
                    if ev.event_type == 'thinking_delta':
                        if not target_compat.capture_reasoning or not target_compat.expose_reasoning_to_client:
                            continue
                        ev = replace(ev, expose_reasoning=True)
                    elif ev.event_type == 'usage' and ev.usage is not None:
                        seen_stream_usage = ev.usage
                    elif ev.event_type == 'completed':
                        strip_text = not target_compat.capture_reasoning and bool(ev.reasoning_content)
                        strip_opaque = (
                            not target_compat.capture_reasoning
                            and target_compat.reasoning_replay == 'disabled'
                            and bool(ev.reasoning_opaque)
                        )
                        if strip_text or strip_opaque:
                            ev = replace(
                                ev,
                                reasoning_content='' if strip_text else ev.reasoning_content,
                                reasoning_opaque='' if strip_opaque else ev.reasoning_opaque,
                            )
                        comp_ev = ev
                    # TTFE recorded strictly on first client-observable event (ignoring hidden thinking_delta & internal usage).
                    if ttfe_ms is None and ev.event_type != 'usage':
                        ttfe_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    if ev.event_type == 'completed' and target.require_structured_output and ev.finish_reason != 'length' and not ev.tool_calls:
                        yielded_any = True
                        lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                        failover_used = idx > 0 or skipped_open > 0
                        if self._circuit_breaker is not None and pid and not recorded_success:
                            self._circuit_breaker.record_success(pid)
                            recorded_success = True
                        if not recorded_telemetry:
                            if self._telemetry is not None:
                                self._telemetry.record_attempt(
                                    offering_id=target.offering_id,
                                    provider_id=pid,
                                    model_id=target.model_id,
                                    latency_ms=lat_ms,
                                    success=True,
                                    failover_used=failover_used,
                                )
                            self._set_last_receipt({
                                'executed_provider_id': pid,
                                'executed_model_id': target.model_id,
                                'executed_offering_id': target.offering_id,
                                'executed_latency_ms': lat_ms,
                                'failover_used': failover_used,
                                'executed_compat': target_compat.to_public_dict(),
                            })
                            recorded_telemetry = True
                        try:
                            _validate_structured_json_object(ev.content, role=target.model_role)
                        except BaseException:
                            u = ev.usage if ev.usage is not None else seen_stream_usage
                            _record_llm_generation_span(
                                tp, th, start_ns=s_ns, req_model=eff_req.model,
                                resp_model=ev.model or target.model_id,
                                req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                                offering_id=target.offering_id, wire_protocol=target_compat.wire_protocol,
                                failover_used=failover_used, skipped_open=skipped_open,
                                latency_ms=lat_ms, ttfe_ms=ttfe_ms, finish_reason=ev.finish_reason,
                                input_tokens=(u.prompt_tokens if u else None),
                                output_tokens=(u.completion_tokens if u else None),
                                total_tokens=(u.total_tokens if u else None),
                                cached_prompt_tokens=(u.cached_prompt_tokens if u else None),
                                tool_calls_count=len(ev.tool_calls),
                                status_code='error', level='ERROR',
                                status_message='structured_output_invalid',
                                anomaly_code='STRUCTURED_OUTPUT_VALIDATION_FAILED',
                            )
                            span_emitted = True
                            raise
                    yielded_any = True
                    yield ev
                cancelled = cancel_event is not None and cancel_event.is_set()
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                failover_used = idx > 0 or skipped_open > 0
                if self._circuit_breaker is not None and pid and not recorded_success:
                    if cancelled:
                        self._circuit_breaker.release_probe(pid)
                    else:
                        self._circuit_breaker.record_success(pid)
                        recorded_success = True
                if not cancelled and not recorded_telemetry:
                    if self._telemetry is not None:
                        self._telemetry.record_attempt(
                            offering_id=target.offering_id,
                            provider_id=pid,
                            model_id=target.model_id,
                            latency_ms=lat_ms,
                            success=True,
                            failover_used=failover_used,
                        )
                    self._set_last_receipt({
                        'executed_provider_id': pid,
                        'executed_model_id': target.model_id,
                        'executed_offering_id': target.offering_id,
                        'executed_latency_ms': lat_ms,
                        'failover_used': failover_used,
                        'executed_compat': target_compat.to_public_dict(),
                    })
                    recorded_telemetry = True
                if not span_emitted:
                    u = (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else seen_stream_usage)
                    missing_comp = (not cancelled and comp_ev is None)
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=eff_req.model,
                        resp_model=(comp_ev.model if comp_ev and comp_ev.model else target.model_id),
                        req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id=target.offering_id, wire_protocol=target_compat.wire_protocol,
                        failover_used=failover_used, skipped_open=skipped_open,
                        latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                        finish_reason=('cancelled' if cancelled else (comp_ev.finish_reason if comp_ev else 'unknown')),
                        input_tokens=(u.prompt_tokens if u else None),
                        output_tokens=(u.completion_tokens if u else None),
                        total_tokens=(u.total_tokens if u else None),
                        cached_prompt_tokens=(u.cached_prompt_tokens if u else None),
                        tool_calls_count=(len(comp_ev.tool_calls) if comp_ev else 0),
                        status_code=('error' if (cancelled or missing_comp) else 'ok'),
                        level=('WARNING' if (cancelled or missing_comp or failover_used) else 'DEFAULT'),
                        status_message=('cancelled' if cancelled else ('unknown_error' if missing_comp else '')),
                        anomaly_code=(
                            'GENERATION_CANCELLED' if cancelled else
                            ('STREAM_EOF_WITHOUT_COMPLETED' if missing_comp else ('ROUTE_FAILOVER' if failover_used else ''))
                        ),
                    )
                    span_emitted = True
                return
            except LlmProviderError as exc:
                cancelled = cancel_event is not None and cancel_event.is_set()
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                if not yielded_any and self._circuit_breaker is not None and pid and not cancelled:
                    self._circuit_breaker.record_failure(pid, str(exc))
                elif self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                if not recorded_telemetry and not cancelled and self._telemetry is not None:
                    self._telemetry.record_attempt(
                        offering_id=target.offering_id,
                        provider_id=pid,
                        model_id=target.model_id,
                        latency_ms=lat_ms,
                        success=False,
                        failover_used=False,
                    )
                if not span_emitted:
                    u_err_p = (
                        (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else seen_stream_usage)
                        if yielded_any
                        else None
                    )
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=eff_req.model,
                        resp_model=(comp_ev.model if comp_ev and comp_ev.model else target.model_id),
                        req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id=target.offering_id, wire_protocol=target_compat.wire_protocol,
                        failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                        latency_ms=lat_ms, ttfe_ms=ttfe_ms, finish_reason='error',
                        input_tokens=(u_err_p.prompt_tokens if u_err_p else None),
                        output_tokens=(u_err_p.completion_tokens if u_err_p else None),
                        total_tokens=(u_err_p.total_tokens if u_err_p else None),
                        cached_prompt_tokens=(u_err_p.cached_prompt_tokens if u_err_p else None),
                        tool_calls_count=(len(comp_ev.tool_calls) if comp_ev else 0),
                        status_code='error', level='ERROR', status_message=str(exc),
                        anomaly_code='PROVIDER_ATTEMPT_FAILED',
                    )
                    span_emitted = True
                if yielded_any or cancelled or not self._is_safe_pre_inference_failover_error(exc):
                    raise
                last_exc = exc
                continue
            except BaseException:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                if not span_emitted:
                    lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    u_abort_p = (
                        (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else seen_stream_usage)
                        if yielded_any
                        else None
                    )
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=eff_req.model,
                        resp_model=(comp_ev.model if comp_ev and comp_ev.model else target.model_id),
                        req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id=target.offering_id, wire_protocol=target_compat.wire_protocol,
                        failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                        latency_ms=lat_ms, ttfe_ms=ttfe_ms, finish_reason='cancelled',
                        input_tokens=(u_abort_p.prompt_tokens if u_abort_p else None),
                        output_tokens=(u_abort_p.completion_tokens if u_abort_p else None),
                        total_tokens=(u_abort_p.total_tokens if u_abort_p else None),
                        cached_prompt_tokens=(u_abort_p.cached_prompt_tokens if u_abort_p else None),
                        tool_calls_count=(len(comp_ev.tool_calls) if comp_ev else 0),
                        status_code='error', level='WARNING', status_message='cancelled',
                        anomaly_code='STREAM_CLOSED_EARLY',
                    )
                raise
        if last_exc is not None:
            raise last_exc
        raise LlmProviderCircuitOpenError('llm-provider-all-circuits-open')

    @staticmethod
    def _stream_single(
        selected: LlmProviderPort,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        if isinstance(selected, StreamingLlmProviderPort):
            yield from selected.stream(request, cancel_event=cancel_event, compat=compat)
            return
        resp = RoutingLlmProviderAdapter._complete_single(selected, request, compat=compat)
        if resp.content:
            yield LlmStreamEvent(
                event_type='text_delta',
                text_delta=resp.content,
                model=resp.model,
                provider_id=resp.provider_id,
                stream_mode='buffered_fallback',
            )
        yield LlmStreamEvent(
            event_type='usage',
            usage=resp.usage,
            model=resp.model,
            provider_id=resp.provider_id,
            stream_mode='buffered_fallback',
        )
        yield LlmStreamEvent(
            event_type='completed',
            finish_reason=resp.finish_reason,
            usage=resp.usage,
            response_digest=resp.response_digest,
            tool_calls=resp.tool_calls,
            content=resp.content,
            reasoning_content=resp.reasoning_content if compat.capture_reasoning else '',
            model=resp.model,
            provider_id=resp.provider_id,
            stream_mode='buffered_fallback',
        )


def _build_stub_llm_adapter(rec: Mapping[str, Any]) -> LlmProviderPort:
    return DeterministicStubLlmAdapter(provider_id=str(rec.get('provider_id', 'custom-provider')))


def _build_openai_compat_llm_adapter(
    rec: Mapping[str, Any],
    *,
    wire_protocol: str = 'openai_chat',
) -> LlmProviderPort:
    provider_id = str(rec.get('provider_id', 'custom-provider'))
    env_var = str(rec.get('api_key_env_var') or '').strip()
    api_key: Optional[str] = None
    if env_var:
        from veronica.adapters.control_plane_boundary import validate_provider_api_key_env_var

        try:
            safe_env = validate_provider_api_key_env_var(env_var)
        except ValueError as exc:
            raise LlmProviderError(f'llm-provider-api-key-env-forbidden:{provider_id}') from exc
        api_key = os.environ.get(safe_env, '').strip() or None
        if api_key is None:
            raise LlmProviderError(f'llm-provider-api-key-env-missing:{provider_id}')
    if wire_protocol != 'openai_chat':
        from veronica.adapters.multi_protocol_llm import build_protocol_llm_adapter

        proto_adapter = build_protocol_llm_adapter(
            rec,
            wire_protocol=wire_protocol,
            api_key=api_key,
            allow_unauthenticated=(not env_var),
        )
        if proto_adapter is not None:
            return proto_adapter
    return OpenAICompatibleHttpAdapter(
        base_url=str(rec['base_url']),
        api_key=api_key,
        provider_id=provider_id,
        timeout_seconds=float(rec.get('timeout_seconds', DEFAULT_LLM_TIMEOUT_SECONDS)),
        allow_unauthenticated=(not env_var),
    )


def _build_default_llm_provider_registry() -> LlmProviderRegistry:
    registry = LlmProviderRegistry()
    registry.register_descriptor(
        LlmProviderDescriptor(
            provider_kind='stub',
            adapter_factory=_build_stub_llm_adapter,
            probe_fn=None,
            requires_safe_egress=False,
            supports_streaming=True,
            supports_tools=True,
            honest_maturity='candidate_runtime',
        )
    )
    registry.register_descriptor(
        LlmProviderDescriptor(
            provider_kind='openai_compat',
            adapter_factory=_build_openai_compat_llm_adapter,
            probe_fn=probe_openai_compatible_provider,
            requires_safe_egress=True,
            supports_streaming=True,
            supports_tools=True,
            honest_maturity='candidate_runtime',
        )
    )
    return registry


DEFAULT_LLM_PROVIDER_REGISTRY: LlmProviderRegistry = _build_default_llm_provider_registry()


def get_llm_provider_registry() -> LlmProviderRegistry:
    """Return the contract-whitelist-governed LLM provider registry."""
    return DEFAULT_LLM_PROVIDER_REGISTRY
