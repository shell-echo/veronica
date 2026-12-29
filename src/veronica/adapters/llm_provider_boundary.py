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
import contextlib
import contextvars
import copy
from .vision_boundary import ImageRef, wire_message
from dataclasses import dataclass, replace
import hashlib
from http import client as httpclient
import ipaddress
import json
import math
import os
import re
import socket
import ssl
import threading
import time
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Protocol, Sequence, Tuple, runtime_checkable
from urllib import error as urlerror, parse as urlparse, request as urlrequest

from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
)
from veronica.governed_registries import LlmProviderDescriptor, LlmProviderRegistry


DEFAULT_LLM_TIMEOUT_SECONDS = 30.0
DEFAULT_LLM_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
DEFAULT_LLM_MAX_STREAM_BYTES = 16 * 1024 * 1024
_ALLOWED_ROLES = frozenset(('system', 'user', 'assistant', 'tool'))
_LOOPBACK_HOSTS = frozenset(('127.0.0.1', 'localhost', '::1'))
_TOOL_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
DEFAULT_SSE_MAX_EVENT_BYTES = 64 * 1024
DEFAULT_TOOL_ARGS_MAX_BYTES = 256 * 1024
DEFAULT_TOOL_ARGS_MAX_DEPTH = 16
_REASONING_REPLAY_MODES = frozenset(('disabled', 'same_turn', 'required_for_tool_continuation'))
_WIRE_PROTOCOLS = frozenset(('openai_chat', 'openai_responses'))
_RESPONSE_FORMATS = frozenset(('', 'json_object'))
ALLOWED_STREAM_MODES = frozenset(('incremental', 'buffered_fallback', 'unknown'))


class LlmProviderError(RuntimeError):
    """Raised on normalized upstream LLM provider transport, HTTP, or protocol errors."""


class LlmProviderCircuitOpenError(LlmProviderError):
    """Raised BEFORE dispatching any upstream HTTP call when target provider circuit(s) are open."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _validate_base_url(base_url: str) -> str:
    _require(isinstance(base_url, str) and bool(base_url.strip()), 'llm-provider-invalid-base-url')
    _require(not any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in base_url.strip()), 'llm-provider-unsafe-base-url')
    cleaned = base_url.strip().rstrip('/')
    parsed = urlparse.urlsplit(cleaned)
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError('llm-provider-unsafe-base-url') from exc
    _require(bool(parsed.hostname), 'llm-provider-invalid-base-url')
    _require(not parsed.username and not parsed.password and not parsed.fragment and not parsed.query, 'llm-provider-unsafe-base-url')
    host = parsed.hostname.lower()
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None and (ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast):
        raise ValueError('llm-provider-unsafe-base-url')
    if parsed.scheme == 'https':
        return cleaned
    if parsed.scheme == 'http' and host in _LOOPBACK_HOSTS:
        return cleaned
    raise ValueError('llm-provider-cleartext-http-rejected')


def _parse_allowed_loopback_ports_env() -> Optional[Tuple[int, ...]]:
    """Parse `VERONICA_LLM_ALLOWED_LOOPBACK_PORTS` if set (`none` -> empty deny-all tuple)."""
    raw = os.environ.get('VERONICA_LLM_ALLOWED_LOOPBACK_PORTS')
    if raw is None:
        return None
    cleaned = raw.strip().lower()
    if cleaned in ('', 'none', 'off', 'false', '0'):
        return ()
    ports: List[int] = []
    for tok in cleaned.split(','):
        part = tok.strip()
        if not part:
            continue
        if not part.isdigit():
            raise ValueError(f'llm-provider-invalid-loopback-port:{part}')
        p = int(part)
        if not (1 <= p <= 65535):
            raise ValueError(f'llm-provider-invalid-loopback-port:{part}')
        if p not in ports:
            ports.append(p)
    return tuple(ports)


def build_llm_egress_policy(
    base_url: str,
    *,
    timeout_seconds: float = DEFAULT_LLM_TIMEOUT_SECONDS,
    max_response_bytes: int = DEFAULT_LLM_MAX_RESPONSE_BYTES,
    loopback_allowed_ports: Optional[Sequence[int]] = None,
    allow_private_endpoints: Optional[bool] = None,
) -> SafeEgressPolicy:
    """Build a `SafeEgressPolicy` for an LLM provider base URL with loopback-host-bound port allowlist (P1-22)."""
    parsed = urlparse.urlsplit(base_url)
    host = (parsed.hostname or '').strip().lower()
    scheme = parsed.scheme.lower()
    port = parsed.port if parsed.port is not None else (443 if scheme == 'https' else 80)
    is_loopback = host in _LOOPBACK_HOSTS

    if loopback_allowed_ports is not None:
        lb_ports = tuple(int(p) for p in loopback_allowed_ports)
    else:
        env_lb = _parse_allowed_loopback_ports_env()
        if env_lb is not None:
            lb_ports = env_lb
        elif os.environ.get('VERONICA_ENV', '').strip().lower() == 'production' or os.environ.get('VERONICA_STRICT_LLM_EGRESS', '').strip() == '1':
            # Production fail-closed default: loopback LLM endpoints require explicit port allowlist
            lb_ports = ()
        elif is_loopback and port >= 1024:
            # Local dev / test ephemeral loopback server port (privileged loopback ports still blocked)
            lb_ports = (port,)
        else:
            lb_ports = ()

    if allow_private_endpoints is None:
        eff_private = os.environ.get('VERONICA_LLM_ALLOW_PRIVATE_ENDPOINTS', '').strip() == '1'
    else:
        eff_private = bool(allow_private_endpoints)

    # Non-loopback hosts are strictly HTTPS-only on port 443 (or explicit HTTPS port on the configured host).
    # Loopback ports are strictly bound to loopback hosts via `allow_loopback_ports` and NEVER open non-loopback ports.
    non_lb_ports = (443,) if (is_loopback or port == 443) else (443, port)
    schemes: Tuple[str, ...] = ('https', 'http') if (is_loopback and lb_ports) else ('https',)
    return SafeEgressPolicy(
        allowed_schemes=schemes,
        allowed_hosts=(host,) if not is_loopback else (),
        allowed_ports=non_lb_ports,
        allow_public_internet=False,
        allow_private_endpoints=eff_private,
        allow_loopback_hosts=(host,) if (is_loopback and lb_ports) else (),
        allow_loopback_ports=lb_ports,
        allow_http_for_loopback_only=True,
        max_response_bytes=int(max_response_bytes),
        connect_timeout_seconds=min(5.0, float(timeout_seconds)),
        read_timeout_seconds=float(timeout_seconds),
    )


def _translate_egress_error(exc: SandboxEgressError) -> LlmProviderError:
    if exc.code == 'egress-redirect-forbidden':
        code = exc.detail.replace('status=', '').strip() or '302'
        return LlmProviderError(f'llm-provider-redirect-rejected:{code}')
    if exc.code == 'egress-response-too-large':
        return LlmProviderError('llm-provider-response-too-large')
    return LlmProviderError(f'llm-provider-egress-blocked:{exc.code}')


class _DenyRedirectHandler(urlrequest.HTTPRedirectHandler):
    """Refuse HTTP redirects on authenticated LLM API requests to prevent Bearer token leakage."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise LlmProviderError(f'llm-provider-redirect-rejected:{code}')


@dataclass(frozen=True)
class LlmToolDefinition:
    name: str
    description: str
    parameters_json: str = '{"type":"object","properties":{}}'

    def __post_init__(self) -> None:
        _require(
            isinstance(self.name, str) and _TOOL_NAME_RE.fullmatch(self.name) is not None,
            'llm-tool-invalid-name',
        )
        _require(isinstance(self.description, str) and bool(self.description.strip()), 'llm-tool-invalid-description')
        _require(isinstance(self.parameters_json, str) and bool(self.parameters_json.strip()), 'llm-tool-invalid-parameters')
        try:
            parsed = json.loads(self.parameters_json)
        except Exception as exc:
            raise ValueError('llm-tool-invalid-parameters-json') from exc
        _require(type(parsed) is dict, 'llm-tool-parameters-must-be-object')

    def to_openai_dict(self) -> dict:
        return {
            'type': 'function',
            'function': {
                'name': self.name,
                'description': self.description,
                'parameters': json.loads(self.parameters_json),
            },
        }


@dataclass(frozen=True)
class ModelCompatibility:
    """Server-governed model wire capabilities and strict tri-split reasoning permissions (AP00/R13)."""

    compat_id: str = 'default-safe'
    wire_protocol: str = 'openai_chat'
    capture_reasoning: bool = False
    reasoning_replay: str = 'disabled'
    expose_reasoning_to_client: bool = False
    supports_stream_usage: bool = True
    supports_remote_cancellation: bool = True
    supports_store: bool = False
    max_output_tokens: int = 32768

    def __post_init__(self) -> None:
        _require(type(self.max_output_tokens) is int and 1 <= self.max_output_tokens <= 32768, 'llm-compat-invalid-output-limit')
        _require(isinstance(self.compat_id, str) and bool(self.compat_id.strip()), 'llm-compat-invalid-id')
        _require(self.wire_protocol in _WIRE_PROTOCOLS, 'llm-compat-invalid-wire-protocol')
        _require(self.reasoning_replay in _REASONING_REPLAY_MODES, 'llm-compat-invalid-reasoning-replay')
        for bfield in (
            'capture_reasoning',
            'expose_reasoning_to_client',
            'supports_stream_usage',
            'supports_remote_cancellation',
            'supports_store',
        ):
            _require(type(getattr(self, bfield)) is bool, f'llm-compat-invalid-{bfield}')


DEFAULT_MODEL_COMPATIBILITY = ModelCompatibility()


def resolve_model_compatibility(
    model: str,
    policy_overrides: Optional[Dict[str, ModelCompatibility]] = None,
) -> ModelCompatibility:
    """Resolve authoritative server-side model compatibility without accepting client overrides."""
    if policy_overrides and model in policy_overrides:
        override = policy_overrides[model]
        _require(isinstance(override, ModelCompatibility), 'llm-compat-invalid-override')
        return override
    return DEFAULT_MODEL_COMPATIBILITY


def _reject_dup_json_pairs(pairs: List[Tuple[str, Any]]) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f'llm-json-duplicate-key:{k}')
        out[k] = v
    return out


def _reject_nonfinite_json(val: str) -> Any:
    raise ValueError(f'llm-json-nonfinite-constant:{val}')


def _check_json_depth(obj: Any, *, max_depth: int = DEFAULT_TOOL_ARGS_MAX_DEPTH, depth: int = 0) -> None:
    if depth > max_depth:
        raise ValueError('llm-json-max-depth-exceeded')
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError('llm-json-nonfinite-float')
    if isinstance(obj, dict):
        for v in obj.values():
            _check_json_depth(v, max_depth=max_depth, depth=depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            _check_json_depth(v, max_depth=max_depth, depth=depth + 1)


def strict_parse_json_object(raw: str, *, max_bytes: int = DEFAULT_TOOL_ARGS_MAX_BYTES) -> dict:
    _require(isinstance(raw, str), 'llm-tool-call-invalid-arguments')
    _require(len(raw.encode('utf-8')) <= max_bytes, 'llm-provider-tool-args-too-large')
    parsed = json.loads(
        raw,
        object_pairs_hook=_reject_dup_json_pairs,
        parse_constant=_reject_nonfinite_json,
    )
    _require(type(parsed) is dict, 'llm-tool-call-arguments-must-be-object')
    _check_json_depth(parsed)
    return parsed


@dataclass(frozen=True)
class LlmToolCall:
    call_id: str
    name: str
    arguments_json: str

    def __post_init__(self) -> None:
        _require(isinstance(self.call_id, str) and bool(self.call_id.strip()), 'llm-tool-call-invalid-id')
        _require(
            isinstance(self.name, str) and _TOOL_NAME_RE.fullmatch(self.name) is not None,
            'llm-tool-call-invalid-name',
        )
        _require(isinstance(self.arguments_json, str), 'llm-tool-call-invalid-arguments')
        try:
            parsed = json.loads(self.arguments_json)
        except Exception as exc:
            raise ValueError('llm-tool-call-invalid-arguments-json') from exc
        _require(type(parsed) is dict, 'llm-tool-call-arguments-must-be-object')
        strict_parse_json_object(self.arguments_json)

    def to_dict(self) -> dict:
        return {
            'call_id': self.call_id,
            'name': self.name,
            'arguments_json': self.arguments_json,
        }

    def to_openai_dict(self) -> dict:
        return {
            'id': self.call_id,
            'type': 'function',
            'function': {
                'name': self.name,
                'arguments': self.arguments_json,
            },
        }


@dataclass(frozen=True)
class LlmMessage:
    role: str
    content: str
    tool_call_id: str = ''
    tool_calls: Tuple[LlmToolCall, ...] = ()
    reasoning_content: str = ''

    image_refs: Tuple[ImageRef, ...] = ()

    def __post_init__(self) -> None:
        _require(type(self.image_refs) is tuple and len(self.image_refs) <= 4
                 and all(isinstance(ref, ImageRef) for ref in self.image_refs)
                 and (not self.image_refs or self.role == 'user'), 'invalid-image-refs')
        _require(isinstance(self.role, str) and self.role in _ALLOWED_ROLES, 'llm-message-invalid-role')
        _require(isinstance(self.tool_call_id, str), 'llm-message-invalid-tool-call-id')
        _require(isinstance(self.reasoning_content, str), 'llm-message-invalid-reasoning-content')
        _require(
            isinstance(self.tool_calls, tuple) and all(isinstance(tc, LlmToolCall) for tc in self.tool_calls),
            'llm-message-invalid-tool-calls',
        )
        if self.role == 'tool':
            _require(bool(self.tool_call_id.strip()), 'llm-message-tool-call-id-required')
            _require(len(self.tool_calls) == 0, 'llm-message-tool-calls-forbidden')
            _require(isinstance(self.content, str) and bool(self.content), 'llm-message-empty-content')
        else:
            _require(self.tool_call_id == '', 'llm-message-tool-call-id-forbidden')
            if self.role != 'assistant':
                _require(len(self.tool_calls) == 0, 'llm-message-tool-calls-forbidden')
            if not (self.role == 'assistant' and len(self.tool_calls) > 0):
                _require(isinstance(self.content, str) and bool(self.content), 'llm-message-empty-content')
            else:
                _require(isinstance(self.content, str), 'llm-message-empty-content')

    def to_openai_dict(self, *, include_reasoning: bool = False) -> dict:
        out: dict = {'role': self.role, 'content': self.content}
        if self.role == 'tool':
            out['tool_call_id'] = self.tool_call_id
        elif self.tool_calls:
            out['tool_calls'] = [tc.to_openai_dict() for tc in self.tool_calls]
        if include_reasoning and self.role == 'assistant' and self.reasoning_content:
            out['reasoning_content'] = self.reasoning_content
        return out


@dataclass(frozen=True)
class LlmCompletionRequest:
    model: str
    messages: Tuple[LlmMessage, ...]
    max_tokens: int = 256
    temperature: float = 0.0
    tenant_id: str = ''
    work_order_id: str = ''
    tools: Tuple[LlmToolDefinition, ...] = ()
    response_format: str = ''

    def __post_init__(self) -> None:
        _require(isinstance(self.model, str) and bool(self.model.strip()), 'llm-request-invalid-model')
        _require(
            isinstance(self.messages, tuple)
            and len(self.messages) > 0
            and all(isinstance(m, LlmMessage) for m in self.messages),
            'llm-request-invalid-messages',
        )
        _require(type(self.max_tokens) is int and 1 <= self.max_tokens <= 32768, 'llm-request-invalid-max-tokens')
        _require(
            isinstance(self.temperature, (int, float))
            and not isinstance(self.temperature, bool)
            and 0.0 <= float(self.temperature) <= 2.0,
            'llm-request-invalid-temperature',
        )
        _require(isinstance(self.tenant_id, str), 'llm-request-invalid-tenant-id')
        _require(isinstance(self.work_order_id, str), 'llm-request-invalid-work-order-id')
        _require(
            isinstance(self.tools, tuple) and all(isinstance(t, LlmToolDefinition) for t in self.tools),
            'llm-request-invalid-tools',
        )
        tool_names = [t.name for t in self.tools]
        _require(len(tool_names) == len(set(tool_names)), 'llm-request-duplicate-tool-names')
        _require(
            isinstance(self.response_format, str) and self.response_format in _RESPONSE_FORMATS,
            'llm-request-invalid-response-format',
        )


@dataclass(frozen=True)
class LlmUsageRecord:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    provider_id: str
    model: str

    def __post_init__(self) -> None:
        for field_name in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
            val = getattr(self, field_name)
            _require(type(val) is int and val >= 0, f'llm-usage-invalid-{field_name}')
        _require(self.total_tokens >= self.prompt_tokens + self.completion_tokens, 'llm-usage-total-underflow')
        _require(isinstance(self.provider_id, str) and bool(self.provider_id.strip()), 'llm-usage-invalid-provider-id')
        _require(isinstance(self.model, str) and bool(self.model.strip()), 'llm-usage-invalid-model')

    def to_accounting_dict(self) -> dict:
        return {
            'provider_id': self.provider_id,
            'model': self.model,
            'prompt_tokens': self.prompt_tokens,
            'completion_tokens': self.completion_tokens,
            'total_tokens': self.total_tokens,
        }


@dataclass(frozen=True)
class LlmCompletionResponse:
    content: str
    finish_reason: str
    model: str
    provider_id: str
    usage: LlmUsageRecord
    response_digest: str
    tool_calls: Tuple[LlmToolCall, ...] = ()
    reasoning_content: str = ''

    def to_dict(self, *, include_reasoning: bool = False) -> dict:
        out = {
            'content': self.content,
            'finish_reason': self.finish_reason,
            'model': self.model,
            'provider_id': self.provider_id,
            'usage': self.usage.to_accounting_dict(),
            'response_digest': self.response_digest,
        }
        if self.tool_calls:
            out['tool_calls'] = [tc.to_dict() for tc in self.tool_calls]
        if include_reasoning and self.reasoning_content:
            out['reasoning_content'] = self.reasoning_content
        return out


@dataclass(frozen=True)
class LlmStreamEvent:
    """Normalized provider/adapter streaming event decoupled from wire SSE/JSON chunks."""

    event_type: str  # 'text_delta' | 'thinking_delta' | 'tool_call_delta' | 'usage' | 'completed' | 'error' | 'cancelled'
    text_delta: str = ''
    thinking_delta: str = ''
    choice_index: int = 0
    tool_call_index: int = 0
    item_id: str = ''
    tool_call_id: str = ''
    tool_name: str = ''
    arguments_delta: str = ''
    finish_reason: str = ''
    usage: Optional[LlmUsageRecord] = None
    response_digest: str = ''
    tool_calls: Tuple[LlmToolCall, ...] = ()
    content: str = ''
    reasoning_content: str = ''
    error_code: str = ''
    model: str = ''
    provider_id: str = ''
    stream_mode: str = ''  # '' (unspecified -> 'unknown') | 'incremental' | 'buffered_fallback' | 'unknown'


@runtime_checkable
class LlmProviderPort(Protocol):
    """Normalized LLM provider port isolating domain code from external SDKs."""

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        ...


@runtime_checkable
class StreamingLlmProviderPort(Protocol):
    """Optional streaming provider port for true incremental SSE/chunked responses."""

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        ...


class ToolCallChunkAggregator:
    """Strict incremental tool-call fragment aggregator keyed by stable wire slot."""

    def __init__(self, *, max_arguments_bytes: int = DEFAULT_TOOL_ARGS_MAX_BYTES) -> None:
        self._max_arguments_bytes = max_arguments_bytes
        self.overflow = False
        self._slots: Dict[Tuple[Any, ...], dict] = {}
        self._slot_order: List[Tuple[Any, ...]] = []
        self._id_to_slot: Dict[str, Tuple[Any, ...]] = {}

    def add_delta(
        self,
        *,
        slot_key: Tuple[Any, ...],
        tool_call_id: Optional[str] = None,
        name: Optional[str] = None,
        arguments_delta: str = '',
    ) -> None:
        for idx_part in slot_key:
            if isinstance(idx_part, int):
                if type(idx_part) is bool or idx_part < 0 or idx_part > 64:
                    raise LlmProviderError('llm-provider-invalid-tool-call-index')
        slot = self._slots.get(slot_key)
        if slot is None:
            if len(self._slots) >= 64:
                raise LlmProviderError('llm-provider-too-many-tool-calls')
            slot = {'call_id': '', 'name': '', 'arg_parts': [], 'arg_bytes': 0}
            self._slots[slot_key] = slot
            self._slot_order.append(slot_key)

        if tool_call_id is not None:
            if not isinstance(tool_call_id, str):
                raise LlmProviderError('llm-provider-invalid-tool-calls')
            cleaned_id = tool_call_id.strip()
            if cleaned_id:
                existing_owner = self._id_to_slot.get(cleaned_id)
                if existing_owner is not None and existing_owner != slot_key:
                    raise LlmProviderError(f'llm-provider-duplicate-tool-call-id:{cleaned_id}')
                if slot['call_id'] and slot['call_id'] != cleaned_id:
                    raise LlmProviderError(f'llm-provider-tool-call-id-conflict:{cleaned_id}')
                slot['call_id'] = cleaned_id
                self._id_to_slot[cleaned_id] = slot_key

        if name is not None:
            if not isinstance(name, str):
                raise LlmProviderError('llm-provider-invalid-tool-calls')
            cleaned_name = name.strip()
            if cleaned_name:
                if slot['name'] and slot['name'] != cleaned_name:
                    raise LlmProviderError(f'llm-provider-tool-name-conflict:{cleaned_name}')
                slot['name'] = cleaned_name

        if arguments_delta:
            if not isinstance(arguments_delta, str):
                raise LlmProviderError('llm-provider-invalid-tool-calls')
            delta_len = len(arguments_delta.encode('utf-8'))
            if slot['arg_bytes'] + delta_len > self._max_arguments_bytes:
                # Keep draining for the terminal reason and billable usage. Never execute this batch.
                self.overflow = True
                return
            if self.overflow:
                return
            slot['arg_parts'].append(arguments_delta)
            slot['arg_bytes'] += delta_len

    def has_pending(self) -> bool:
        return bool(self._slots)

    def finalize(self) -> Tuple[LlmToolCall, ...]:
        if self.overflow:
            raise LlmProviderError('llm-provider-tool-args-too-large')
        out: List[LlmToolCall] = []
        seen_ids: set = set()
        for key in self._slot_order:
            slot = self._slots[key]
            raw_args = ''.join(slot['arg_parts'])
            try:
                strict_parse_json_object(raw_args, max_bytes=self._max_arguments_bytes)
                tc = LlmToolCall(
                    call_id=slot['call_id'],
                    name=slot['name'],
                    arguments_json=raw_args,
                )
            except Exception as exc:
                raise LlmProviderError(f'llm-provider-invalid-tool-calls:{exc}') from exc
            if tc.call_id in seen_ids:
                raise LlmProviderError(f'llm-provider-duplicate-tool-call-id:{tc.call_id}')
            seen_ids.add(tc.call_id)
            out.append(tc)
        return tuple(out)


def _read_next_chunk(source: Any) -> bytes:
    read1 = getattr(source, 'read1', None)
    if callable(read1):
        return read1(4096)
    return source.read(4096)


def iter_sse_events(
    chunk_iter: Iterable[bytes],
    *,
    max_event_bytes: int = DEFAULT_SSE_MAX_EVENT_BYTES,
    max_total_bytes: int = DEFAULT_LLM_MAX_RESPONSE_BYTES,
    cancel_event: Optional[threading.Event] = None,
    deadline_monotonic: Optional[float] = None,
    close_on_cancel: Optional[Callable[[], None]] = None,
) -> Iterator[dict]:
    """Pure-stdlib incremental WHATWG SSE parser supporting CRLF/LF, chunk-split UTF-8, comments & bounds."""
    decoder = codecs.getincrementaldecoder('utf-8')('strict')
    line_parts: List[str] = []
    line_bytes_cur = 0
    pending_cr = False
    total_decoded_bytes = 0
    ev_event = ''
    ev_id: Optional[str] = None
    ev_data: List[str] = []
    ev_bytes = 0

    def _emit_event() -> Optional[dict]:
        nonlocal ev_event, ev_id, ev_data, ev_bytes
        if not ev_data and not ev_event and ev_id is None:
            return None
        evt = {
            'event': ev_event or 'message',
            'data': '\n'.join(ev_data),
        }
        if ev_id is not None:
            evt['id'] = ev_id
        ev_event = ''
        ev_id = None
        ev_data = []
        ev_bytes = 0
        return evt

    def _process_line(line: str) -> Optional[dict]:
        nonlocal ev_event, ev_id, ev_bytes
        if line == '':
            return _emit_event()
        if line.startswith(':'):
            return None
        if ':' in line:
            field, val = line.split(':', 1)
            if val.startswith(' '):
                val = val[1:]
        else:
            field, val = line, ''
        line_bytes = len(line.encode('utf-8')) + 1
        ev_bytes += line_bytes
        if ev_bytes > max_event_bytes:
            raise LlmProviderError('llm-provider-sse-event-too-large')
        if field == 'data':
            ev_data.append(val)
        elif field == 'event':
            ev_event = val
        elif field == 'id' and '\x00' not in val:
            ev_id = val
        return None

    def _feed_text(text: str) -> Iterator[dict]:
        nonlocal line_parts, line_bytes_cur, pending_cr
        idx = 0
        n = len(text)
        while idx < n:
            if pending_cr:
                pending_cr = False
                if text[idx] == '\n':
                    idx += 1
                    continue
            pos_r = text.find('\r', idx)
            pos_n = text.find('\n', idx)
            if pos_r == -1 and pos_n == -1:
                seg = text[idx:]
                line_bytes_cur += len(seg.encode('utf-8'))
                if line_bytes_cur + ev_bytes > max_event_bytes:
                    raise LlmProviderError('llm-provider-sse-event-too-large')
                if seg:
                    line_parts.append(seg)
                break
            if pos_r == -1:
                pos = pos_n
                delim = '\n'
            elif pos_n == -1:
                pos = pos_r
                delim = '\r'
            elif pos_r < pos_n:
                pos = pos_r
                delim = '\r'
            else:
                pos = pos_n
                delim = '\n'
            seg = text[idx:pos]
            if seg:
                line_bytes_cur += len(seg.encode('utf-8'))
                if line_bytes_cur + ev_bytes > max_event_bytes:
                    raise LlmProviderError('llm-provider-sse-event-too-large')
                line_parts.append(seg)
            line = ''.join(line_parts) if len(line_parts) > 1 else (line_parts[0] if line_parts else '')
            line_parts = []
            line_bytes_cur = 0
            pending_cr = (delim == '\r')
            ev = _process_line(line)
            if ev is not None:
                yield ev
            idx = pos + 1

    for chunk in chunk_iter:
        if cancel_event is not None and cancel_event.is_set():
            if callable(close_on_cancel):
                close_on_cancel()
            raise LlmProviderError('llm-provider-stream-cancelled')
        if deadline_monotonic is not None and time.monotonic() > deadline_monotonic:
            if callable(close_on_cancel):
                close_on_cancel()
            raise LlmProviderError('llm-provider-stream-timeout')
        if not chunk:
            continue
        try:
            decoded = decoder.decode(chunk, final=False)
        except UnicodeDecodeError as exc:
            raise LlmProviderError('llm-provider-invalid-utf8') from exc
        total_decoded_bytes += len(decoded.encode('utf-8'))
        if total_decoded_bytes > max_total_bytes:
            raise LlmProviderError('llm-provider-response-too-large')
        for ev in _feed_text(decoded):
            yield ev

    try:
        tail = decoder.decode(b'', final=True)
    except UnicodeDecodeError as exc:
        raise LlmProviderError('llm-provider-invalid-utf8') from exc
    if tail:
        total_decoded_bytes += len(tail.encode('utf-8'))
        if total_decoded_bytes > max_total_bytes:
            raise LlmProviderError('llm-provider-response-too-large')
        for ev in _feed_text(tail):
            yield ev
    if line_parts or ev_data or ev_event or (ev_id is not None):
        raise LlmProviderError('llm-provider-stream-incomplete')


def _build_normalized_response(
    *,
    content: str,
    finish_reason: str,
    model: str,
    provider_id: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    tool_calls: Tuple[LlmToolCall, ...] = (),
    reasoning_content: str = '',
) -> LlmCompletionResponse:
    usage = LlmUsageRecord(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        provider_id=provider_id,
        model=model,
    )
    digest_body: dict = {
        'content': content,
        'finish_reason': finish_reason,
        'model': model,
        'provider_id': provider_id,
        'usage': usage.to_accounting_dict(),
    }
    if tool_calls:
        digest_body['tool_calls'] = [tc.to_dict() for tc in tool_calls]
    if reasoning_content:
        digest_body['reasoning_content'] = reasoning_content
    return LlmCompletionResponse(
        content=content,
        finish_reason=finish_reason,
        model=model,
        provider_id=provider_id,
        usage=usage,
        response_digest=_canonical_digest(digest_body),
        tool_calls=tool_calls,
        reasoning_content=reasoning_content,
    )


_HTTP_OVERFLOW_HINTS = (
    'context_length_exceeded',
    'maximum context length',
    'prompt is too long',
    'too many tokens',
    'context window',
    'token limit exceeded',
    'input is too long',
)


def _format_http_provider_error(status_code: int, raw_body: bytes) -> str:
    """Classify verified 4xx context-overflow rejections without reflecting raw body/secrets."""
    if status_code in (400, 413, 422) and raw_body:
        text = raw_body[:4096].decode('utf-8', errors='replace').lower()
        if any(hint in text for hint in _HTTP_OVERFLOW_HINTS):
            return f'llm-provider-http-error:{status_code}:context_length_exceeded'
    return f'llm-provider-http-error:{status_code}'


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

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        endpoint = f'{self._base_url}/chat/completions'
        wire_payload: dict = {
            'model': request.model,
            'messages': [wire_message(m, request.model, self._provider_id) for m in request.messages],
            'max_tokens': request.max_tokens,
            'temperature': float(request.temperature),
        }
        if request.tools:
            wire_payload['tools'] = [t.to_openai_dict() for t in request.tools]
            wire_payload['tool_choice'] = 'auto'
        if request.response_format == 'json_object':
            wire_payload['response_format'] = {'type': 'json_object'}
        raw_req = json.dumps(wire_payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        req_headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        if self._api_key:
            req_headers['Authorization'] = f'Bearer {self._api_key}'
        try:
            with self._egress_client.request_stream(
                'POST',
                endpoint,
                body=raw_req,
                headers=req_headers,
                timeout=self._timeout,
                max_bytes=self._max_response_bytes,
                chunk_size=65536,
            ) as (status, _, body_iter):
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
                if status >= 400:
                    raise LlmProviderError(_format_http_provider_error(status, raw_resp[:4096]))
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
            )
        except ValueError as exc:
            raise LlmProviderError(f'llm-provider-normalization-failed:{exc}') from exc

    def _open_streaming_connection(self, payload_bytes: bytes, endpoint_path: str) -> Tuple[Iterator[bytes], Callable[[], None]]:
        endpoint = f'{self._base_url}{endpoint_path}'
        stream_headers = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream',
        }
        if self._api_key:
            stream_headers['Authorization'] = f'Bearer {self._api_key}'
        try:
            status, _, body_iter, close_fn = self._egress_client.open_pinned_stream(
                'POST',
                endpoint,
                body=payload_bytes,
                headers=stream_headers,
                timeout=self._timeout,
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
                raise LlmProviderError(_format_http_provider_error(status, b''.join(err_chunks)[:4096]))
            return body_iter, close_fn
        except LlmProviderError:
            raise
        except SandboxEgressError as exc:
            raise _translate_egress_error(exc) from None
        except Exception as exc:
            raise LlmProviderError(f'llm-provider-transport-error:{type(exc).__name__}') from None

    def stream(
        self,
        request: LlmCompletionRequest,
        *,
        cancel_event: Optional[threading.Event] = None,
        compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
    ) -> Iterator[LlmStreamEvent]:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        _require(isinstance(compat, ModelCompatibility), 'llm-compat-invalid-type')
        include_reasoning_in = (compat.reasoning_replay != 'disabled')
        wire_payload: dict = {
            'model': request.model,
            'messages': [wire_message(m, request.model, self._provider_id, include_reasoning=include_reasoning_in) for m in request.messages],
            'max_tokens': request.max_tokens,
            'temperature': float(request.temperature),
            'stream': True,
        }
        if compat.supports_stream_usage:
            wire_payload['stream_options'] = {'include_usage': True}
        if request.tools:
            wire_payload['tools'] = [t.to_openai_dict() for t in request.tools]
            wire_payload['tool_choice'] = 'auto'
        if request.response_format == 'json_object':
            wire_payload['response_format'] = {'type': 'json_object'}
        raw_req = json.dumps(wire_payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        body_iter, _close_conn = self._open_streaming_connection(raw_req, '/chat/completions')

        def _chunks() -> Iterator[bytes]:
            try:
                for chunk in body_iter:
                    if cancel_event is not None and cancel_event.is_set():
                        _close_conn()
                        raise LlmProviderError('llm-provider-stream-cancelled')
                    if chunk:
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
        deadline = time.monotonic() + (self._timeout * 4.0)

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
    if k in ('openai_compat', 'anthropic', 'deterministic_stub'):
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
            attrs['gen_ai.usage.input_tokens'] = int(input_tokens)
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

    def _build_adapter_from_record(self, rec: Optional[dict]) -> LlmProviderPort:
        if rec is None:
            return self._fallback
        kind = str(rec.get('provider_kind', ''))
        desc = DEFAULT_LLM_PROVIDER_REGISTRY.get(kind)
        if desc is None:
            raise LlmProviderError(f'llm-provider-unsupported-kind:{kind}')
        return desc.adapter_factory(rec)

    def _select_provider(self, model: str) -> LlmProviderPort:
        rec = self._resolve_provider_fn(self._tenant_id, model)
        return self._build_adapter_from_record(rec)

    @staticmethod
    def _prepare_target_request(request: LlmCompletionRequest, target: PinnedRouteTarget) -> LlmCompletionRequest:
        new_fmt = 'json_object' if target.require_structured_output else request.response_format
        if target.model_id == request.model and new_fmt == request.response_format:
            return request
        return replace(request, model=target.model_id, response_format=new_fmt)

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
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
                resp_unpinned = self._build_adapter_from_record(rec).complete(request)
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.record_success(pid)
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model, resp_model=resp_unpinned.model,
                    req_max_tokens=request.max_tokens, provider_id=pid or resp_unpinned.provider_id,
                    provider_kind=pkind, offering_id='', wire_protocol='openai_chat',
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=lat_ms,
                    finish_reason=resp_unpinned.finish_reason,
                    input_tokens=resp_unpinned.usage.prompt_tokens,
                    output_tokens=resp_unpinned.usage.completion_tokens,
                    total_tokens=resp_unpinned.usage.total_tokens,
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
                    provider_kind=pkind, offering_id='', wire_protocol='openai_chat',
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
                    provider_kind=pkind, offering_id='', wire_protocol='openai_chat',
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
            eff_req = self._prepare_target_request(request, target)
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            try:
                resp = self._build_adapter_from_record(target.provider_record).complete(eff_req)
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
                selected_lat_ms = lat_ms
                selected_start_ns = s_ns
                selected_failover = failover_used
                self._set_last_receipt({
                    'executed_provider_id': pid,
                    'executed_model_id': target.model_id,
                    'executed_offering_id': target.offering_id,
                    'executed_latency_ms': lat_ms,
                    'failover_used': failover_used,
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
                    offering_id=target.offering_id, wire_protocol='openai_chat',
                    failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                    latency_ms=lat_ms, ttfe_ms=None, finish_reason='error',
                    input_tokens=None, output_tokens=None, total_tokens=None, tool_calls_count=0,
                    status_code='error', level='ERROR', status_message=str(exc),
                    anomaly_code='PROVIDER_ATTEMPT_FAILED',
                )
                last_exc = exc
                continue
            except BaseException as exc:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=eff_req.model, resp_model=target.model_id,
                    req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                    offering_id=target.offering_id, wire_protocol='openai_chat',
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
                offering_id=selected_target.offering_id, wire_protocol='openai_chat',
                failover_used=selected_failover, skipped_open=skipped_open,
                latency_ms=selected_lat_ms, ttfe_ms=selected_lat_ms, finish_reason=resp.finish_reason,
                input_tokens=resp.usage.prompt_tokens, output_tokens=resp.usage.completion_tokens,
                total_tokens=resp.usage.total_tokens, tool_calls_count=len(resp.tool_calls),
                status_code='error', level='ERROR', status_message='structured_output_invalid',
                anomaly_code='STRUCTURED_OUTPUT_VALIDATION_FAILED',
            )
            raise
        _record_llm_generation_span(
            tp, th, start_ns=selected_start_ns, req_model=request.model, resp_model=resp.model,
            req_max_tokens=request.max_tokens, provider_id=sel_pid, provider_kind=sel_pkind,
            offering_id=selected_target.offering_id, wire_protocol='openai_chat',
            failover_used=selected_failover, skipped_open=skipped_open,
            latency_ms=selected_lat_ms, ttfe_ms=selected_lat_ms, finish_reason=resp.finish_reason,
            input_tokens=resp.usage.prompt_tokens, output_tokens=resp.usage.completion_tokens,
            total_tokens=resp.usage.total_tokens, tool_calls_count=len(resp.tool_calls),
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
        """Synchronous entry capturing trace & pinned route BEFORE returning generator."""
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
            selected = self._build_adapter_from_record(rec)
            yielded_unpinned = False
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            ttfe_ms: Optional[int] = None
            comp_ev: Optional[LlmStreamEvent] = None
            last_usage: Optional[LlmUsageRecord] = None
            span_emitted = False
            try:
                for ev in self._stream_single(selected, request, cancel_event=cancel_event, compat=compat):
                    is_client_visible = (
                        ev.event_type in ('text_delta', 'tool_call_delta', 'completed')
                        or (
                            ev.event_type == 'thinking_delta'
                            and compat.capture_reasoning
                            and compat.expose_reasoning_to_client
                        )
                    )
                    if ttfe_ms is None and is_client_visible:
                        ttfe_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    if ev.event_type in ('usage', 'completed') and ev.usage is not None:
                        last_usage = ev.usage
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
                u = (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else last_usage)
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
                _record_llm_generation_span(
                    tp, th, start_ns=s_ns, req_model=request.model, resp_model=request.model,
                    req_max_tokens=request.max_tokens, provider_id=pid, provider_kind=pkind,
                    offering_id='', wire_protocol=compat.wire_protocol,
                    failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                    finish_reason='error', input_tokens=None, output_tokens=None, total_tokens=None,
                    tool_calls_count=0, status_code='error', level='ERROR',
                    status_message=str(exc), anomaly_code='PROVIDER_ERROR',
                )
                span_emitted = True
                raise
            except BaseException:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                if not span_emitted:
                    lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=request.model, resp_model=request.model,
                        req_max_tokens=request.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id='', wire_protocol=compat.wire_protocol,
                        failover_used=False, skipped_open=0, latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                        finish_reason='cancelled', input_tokens=None, output_tokens=None, total_tokens=None,
                        tool_calls_count=0, status_code='error', level='WARNING',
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
            eff_req = self._prepare_target_request(request, target)
            yielded_any = False
            recorded_success = False
            recorded_telemetry = False
            span_emitted = False
            ttfe_ms = None
            comp_ev = None
            last_usage = None
            t0 = time.monotonic()
            s_ns = _safe_telemetry_start_ns(tp, th)
            try:
                adapter = self._build_adapter_from_record(target.provider_record)
                for ev in self._stream_single(adapter, eff_req, cancel_event=cancel_event, compat=compat):
                    is_client_visible = (
                        ev.event_type in ('text_delta', 'tool_call_delta', 'completed')
                        or (
                            ev.event_type == 'thinking_delta'
                            and compat.capture_reasoning
                            and compat.expose_reasoning_to_client
                        )
                    )
                    if ttfe_ms is None and is_client_visible:
                        ttfe_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    if ev.event_type in ('usage', 'completed') and ev.usage is not None:
                        last_usage = ev.usage
                    if ev.event_type == 'completed':
                        comp_ev = ev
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
                            })
                            recorded_telemetry = True
                        try:
                            _validate_structured_json_object(ev.content, role=target.model_role)
                        except BaseException:
                            u = ev.usage if ev.usage is not None else last_usage
                            _record_llm_generation_span(
                                tp, th, start_ns=s_ns, req_model=eff_req.model,
                                resp_model=ev.model or target.model_id,
                                req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                                offering_id=target.offering_id, wire_protocol=compat.wire_protocol,
                                failover_used=failover_used, skipped_open=skipped_open,
                                latency_ms=lat_ms, ttfe_ms=ttfe_ms, finish_reason=ev.finish_reason,
                                input_tokens=(u.prompt_tokens if u else None),
                                output_tokens=(u.completion_tokens if u else None),
                                total_tokens=(u.total_tokens if u else None),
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
                    })
                    recorded_telemetry = True
                if not span_emitted:
                    u = (comp_ev.usage if (comp_ev is not None and comp_ev.usage is not None) else last_usage)
                    missing_comp = (not cancelled and comp_ev is None)
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=eff_req.model,
                        resp_model=(comp_ev.model if comp_ev and comp_ev.model else target.model_id),
                        req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id=target.offering_id, wire_protocol=compat.wire_protocol,
                        failover_used=failover_used, skipped_open=skipped_open,
                        latency_ms=lat_ms, ttfe_ms=ttfe_ms,
                        finish_reason=('cancelled' if cancelled else (comp_ev.finish_reason if comp_ev else 'unknown')),
                        input_tokens=(u.prompt_tokens if u else None),
                        output_tokens=(u.completion_tokens if u else None),
                        total_tokens=(u.total_tokens if u else None),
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
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=eff_req.model, resp_model=target.model_id,
                        req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id=target.offering_id, wire_protocol=compat.wire_protocol,
                        failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                        latency_ms=lat_ms, ttfe_ms=ttfe_ms, finish_reason='error',
                        input_tokens=None, output_tokens=None, total_tokens=None, tool_calls_count=0,
                        status_code='error', level='ERROR', status_message=str(exc),
                        anomaly_code='PROVIDER_ATTEMPT_FAILED',
                    )
                    span_emitted = True
                if yielded_any or cancelled:
                    raise
                last_exc = exc
                continue
            except BaseException:
                if self._circuit_breaker is not None and pid:
                    self._circuit_breaker.release_probe(pid)
                if not span_emitted:
                    lat_ms = max(1, int(round((time.monotonic() - t0) * 1000.0)))
                    _record_llm_generation_span(
                        tp, th, start_ns=s_ns, req_model=eff_req.model, resp_model=target.model_id,
                        req_max_tokens=eff_req.max_tokens, provider_id=pid, provider_kind=pkind,
                        offering_id=target.offering_id, wire_protocol=compat.wire_protocol,
                        failover_used=(idx > 0 or skipped_open > 0), skipped_open=skipped_open,
                        latency_ms=lat_ms, ttfe_ms=ttfe_ms, finish_reason='cancelled',
                        input_tokens=None, output_tokens=None, total_tokens=None, tool_calls_count=0,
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
        resp = selected.complete(request)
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
            model=resp.model,
            provider_id=resp.provider_id,
            stream_mode='buffered_fallback',
        )


def _build_stub_llm_adapter(rec: Mapping[str, Any]) -> LlmProviderPort:
    return DeterministicStubLlmAdapter(provider_id=str(rec.get('provider_id', 'custom-provider')))


def _build_openai_compat_llm_adapter(rec: Mapping[str, Any]) -> LlmProviderPort:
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
