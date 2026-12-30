"""Shared pure-stdlib LLM wire DTOs, compatibility profiles, SSE parser, and egress helpers.

Leaf module imported by both `llm_provider_boundary` (OpenAI Chat + Router) and
`multi_protocol_llm` (OpenAI Responses, Anthropic Messages, Gemini GenerateContent)
so the adapter dependency graph stays strictly acyclic.
"""

from __future__ import annotations

import codecs
from collections import deque
import contextlib
from .vision_boundary import ImageRef, wire_message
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
_SAFE_COMPAT_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}\Z')
DEFAULT_SSE_MAX_EVENT_BYTES = 64 * 1024
DEFAULT_TOOL_ARGS_MAX_BYTES = 256 * 1024
DEFAULT_TOOL_ARGS_MAX_DEPTH = 16
MAX_REASONING_OPAQUE_BYTES = 256 * 1024
_REASONING_REPLAY_MODES = frozenset(('disabled', 'same_turn', 'required_for_tool_continuation'))
_WIRE_PROTOCOLS = frozenset(('openai_chat', 'openai_responses', 'anthropic_messages', 'gemini_generate'))
_RESPONSE_FORMATS = frozenset(('', 'json_object'))
_TEMPERATURE_POLICIES = frozenset(('fixed', 'optional', 'omitted'))
_PROMPT_CACHE_MODES = frozenset(('none', 'implicit_prefix', 'cache_key', 'explicit_breakpoints'))
_REASONING_EFFORT_LEVELS = frozenset(('', 'low', 'medium', 'high'))
_MAX_RATE_LIMIT_RETRIES_DEFAULT = 2
_MAX_RETRY_AFTER_SECONDS = 5.0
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


def _validate_optional_positive_timeout(val: Optional[float], err_code: str) -> None:
    if val is None:
        return
    _require(
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(float(val))
        and 0.1 <= float(val) <= 3600.0,
        err_code,
    )


@dataclass(frozen=True)
class ModelCompatibility:
    """Server-governed model capability profile and strict tri-split reasoning permissions."""

    compat_id: str = 'default-safe'
    wire_protocol: str = 'openai_chat'
    capture_reasoning: bool = False
    reasoning_replay: str = 'disabled'
    expose_reasoning_to_client: bool = False
    supports_stream_usage: bool = True
    supports_remote_cancellation: bool = True
    supports_store: bool = False
    max_output_tokens: int = 32768
    temperature_policy: str = 'optional'
    supports_reasoning_effort: bool = False
    supports_parallel_tool_calls: bool = False
    supports_tools: bool = True
    supports_image_input: bool = False
    prompt_cache_mode: str = 'implicit_prefix'
    connect_timeout_seconds: Optional[float] = None
    first_byte_timeout_seconds: Optional[float] = None
    chunk_idle_timeout_seconds: Optional[float] = None
    total_stream_timeout_seconds: Optional[float] = None

    def __post_init__(self) -> None:
        _require(type(self.max_output_tokens) is int and 1 <= self.max_output_tokens <= 32768, 'llm-compat-invalid-output-limit')
        _require(isinstance(self.compat_id, str) and bool(self.compat_id.strip()), 'llm-compat-invalid-id')
        _require(self.wire_protocol in _WIRE_PROTOCOLS, 'llm-compat-invalid-wire-protocol')
        _require(self.reasoning_replay in _REASONING_REPLAY_MODES, 'llm-compat-invalid-reasoning-replay')
        _require(self.temperature_policy in _TEMPERATURE_POLICIES, 'llm-compat-invalid-temperature-policy')
        _require(self.prompt_cache_mode in _PROMPT_CACHE_MODES, 'llm-compat-invalid-prompt-cache-mode')
        for bfield in (
            'capture_reasoning',
            'expose_reasoning_to_client',
            'supports_stream_usage',
            'supports_remote_cancellation',
            'supports_store',
            'supports_reasoning_effort',
            'supports_parallel_tool_calls',
            'supports_tools',
            'supports_image_input',
        ):
            _require(type(getattr(self, bfield)) is bool, f'llm-compat-invalid-{bfield}')
        _validate_optional_positive_timeout(self.connect_timeout_seconds, 'llm-compat-invalid-connect-timeout')
        _validate_optional_positive_timeout(self.first_byte_timeout_seconds, 'llm-compat-invalid-first-byte-timeout')
        _validate_optional_positive_timeout(self.chunk_idle_timeout_seconds, 'llm-compat-invalid-chunk-idle-timeout')
        _validate_optional_positive_timeout(self.total_stream_timeout_seconds, 'llm-compat-invalid-total-stream-timeout')

    def to_public_dict(self) -> dict:
        return {
            'compat_id': self.compat_id,
            'wire_protocol': self.wire_protocol,
            'capture_reasoning': self.capture_reasoning,
            'reasoning_replay': self.reasoning_replay,
            'expose_reasoning_to_client': self.expose_reasoning_to_client,
            'supports_stream_usage': self.supports_stream_usage,
            'supports_remote_cancellation': self.supports_remote_cancellation,
            'supports_store': self.supports_store,
            'max_output_tokens': self.max_output_tokens,
            'temperature_policy': self.temperature_policy,
            'supports_reasoning_effort': self.supports_reasoning_effort,
            'supports_parallel_tool_calls': self.supports_parallel_tool_calls,
            'supports_tools': self.supports_tools,
            'supports_image_input': self.supports_image_input,
            'prompt_cache_mode': self.prompt_cache_mode,
            'connect_timeout_seconds': self.connect_timeout_seconds,
            'first_byte_timeout_seconds': self.first_byte_timeout_seconds,
            'chunk_idle_timeout_seconds': self.chunk_idle_timeout_seconds,
            'total_stream_timeout_seconds': self.total_stream_timeout_seconds,
        }


ModelCapabilityProfile = ModelCompatibility

DEFAULT_MODEL_COMPATIBILITY = ModelCompatibility()


def model_compatibility_from_offering(
    offering: Optional[Mapping[str, Any]],
    *,
    fallback: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY,
) -> ModelCompatibility:
    """Resolve a server-governed `ModelCompatibility` profile from a Control Plane `ModelOffering`."""
    if not isinstance(offering, Mapping):
        return fallback
    metadata = offering.get('metadata') if isinstance(offering.get('metadata'), Mapping) else {}
    raw_caps = metadata.get('capabilities')
    if not isinstance(raw_caps, Mapping):
        raw_caps = metadata.get('model_compatibility')
    caps = raw_caps if isinstance(raw_caps, Mapping) else {}

    in_mods = offering.get('input_modalities')
    in_mod_set = {str(m).strip().lower() for m in in_mods} if isinstance(in_mods, (list, tuple)) else set()
    offering_allow_tools = offering.get('allow_tool_calls')
    default_supports_tools = fallback.supports_tools if offering_allow_tools is None else bool(offering_allow_tools)
    default_image_in = ('image' in in_mod_set) if in_mod_set else fallback.supports_image_input

    def _opt_bool(key: str, default_val: bool) -> bool:
        val = caps.get(key)
        return val if type(val) is bool else default_val

    def _opt_str(key: str, allowed: frozenset, default_val: str) -> str:
        val = caps.get(key)
        if isinstance(val, str) and val.strip() in allowed:
            return val.strip()
        return default_val

    def _opt_timeout(key: str, default_val: Optional[float]) -> Optional[float]:
        val = caps.get(key)
        if val is None:
            return default_val
        if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val)):
            fval = float(val)
            if 0.1 <= fval <= 3600.0:
                return fval
        return default_val

    raw_max_out = caps.get('max_output_tokens')
    if type(raw_max_out) is int and 1 <= raw_max_out <= 32768:
        eff_max_out = raw_max_out
    else:
        eff_max_out = fallback.max_output_tokens

    off_id_raw = str(offering.get('offering_id') or '').strip()
    if off_id_raw and _SAFE_COMPAT_ID_RE.fullmatch(off_id_raw):
        compat_id = f'offering:{off_id_raw[:64]}'
    else:
        compat_id = fallback.compat_id

    return ModelCompatibility(
        compat_id=compat_id,
        wire_protocol=_opt_str('wire_protocol', _WIRE_PROTOCOLS, fallback.wire_protocol),
        capture_reasoning=_opt_bool('capture_reasoning', fallback.capture_reasoning),
        reasoning_replay=_opt_str('reasoning_replay', _REASONING_REPLAY_MODES, fallback.reasoning_replay),
        expose_reasoning_to_client=_opt_bool('expose_reasoning_to_client', fallback.expose_reasoning_to_client),
        supports_stream_usage=_opt_bool('supports_stream_usage', fallback.supports_stream_usage),
        supports_remote_cancellation=_opt_bool('supports_remote_cancellation', fallback.supports_remote_cancellation),
        supports_store=_opt_bool('supports_store', fallback.supports_store),
        max_output_tokens=eff_max_out,
        temperature_policy=_opt_str('temperature_policy', _TEMPERATURE_POLICIES, fallback.temperature_policy),
        supports_reasoning_effort=_opt_bool('supports_reasoning_effort', fallback.supports_reasoning_effort),
        supports_parallel_tool_calls=_opt_bool('supports_parallel_tool_calls', fallback.supports_parallel_tool_calls),
        supports_tools=_opt_bool('supports_tools', default_supports_tools),
        supports_image_input=_opt_bool('supports_image_input', default_image_in),
        prompt_cache_mode=_opt_str('prompt_cache_mode', _PROMPT_CACHE_MODES, fallback.prompt_cache_mode),
        connect_timeout_seconds=_opt_timeout('connect_timeout_seconds', fallback.connect_timeout_seconds),
        first_byte_timeout_seconds=_opt_timeout('first_byte_timeout_seconds', fallback.first_byte_timeout_seconds),
        chunk_idle_timeout_seconds=_opt_timeout('chunk_idle_timeout_seconds', fallback.chunk_idle_timeout_seconds),
        total_stream_timeout_seconds=_opt_timeout('total_stream_timeout_seconds', fallback.total_stream_timeout_seconds),
    )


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
    try:
        raw_bytes = raw.encode('utf-8')
    except UnicodeEncodeError as exc:
        raise ValueError('llm-tool-call-invalid-arguments-encoding') from exc
    _require(len(raw_bytes) <= max_bytes, 'llm-provider-tool-args-too-large')
    try:
        parsed = json.loads(
            raw,
            object_pairs_hook=_reject_dup_json_pairs,
            parse_constant=_reject_nonfinite_json,
        )
    except json.JSONDecodeError as exc:
        raise ValueError('llm-tool-call-invalid-arguments-json') from exc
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
    reasoning_provider_id: str = ''
    reasoning_model_id: str = ''
    reasoning_opaque: str = ''

    image_refs: Tuple[ImageRef, ...] = ()

    def __post_init__(self) -> None:
        _require(type(self.image_refs) is tuple and len(self.image_refs) <= 4
                 and all(isinstance(ref, ImageRef) for ref in self.image_refs)
                 and (not self.image_refs or self.role == 'user'), 'invalid-image-refs')
        _require(isinstance(self.role, str) and self.role in _ALLOWED_ROLES, 'llm-message-invalid-role')
        _require(isinstance(self.tool_call_id, str), 'llm-message-invalid-tool-call-id')
        _require(isinstance(self.reasoning_content, str), 'llm-message-invalid-reasoning-content')
        _require(isinstance(self.reasoning_provider_id, str), 'llm-message-invalid-reasoning-provider')
        _require(isinstance(self.reasoning_model_id, str), 'llm-message-invalid-reasoning-model')
        _require(isinstance(self.reasoning_opaque, str), 'llm-message-invalid-reasoning-opaque')
        _require(
            len(self.reasoning_opaque.encode('utf-8')) <= MAX_REASONING_OPAQUE_BYTES,
            'llm-message-reasoning-opaque-too-large',
        )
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


def estimate_opaque_reasoning_extra(msg: LlmMessage) -> Tuple[int, int, int]:
    """Return `(extra_chars, extra_bytes, extra_words)` contributed by `msg.reasoning_opaque`.

    Counts signed/redacted continuation blocks and signatures without double-counting plain
    thinking text already present in `msg.reasoning_content`.
    """
    raw = getattr(msg, 'reasoning_opaque', '') or ''
    if not raw:
        return 0, 0, 0
    plain_rc = getattr(msg, 'reasoning_content', '') or ''
    plain_rc_chars = len(plain_rc)
    plain_rc_bytes = len(plain_rc.encode('utf-8'))
    plain_rc_words = len(plain_rc.split()) if plain_rc else 0
    try:
        doc = json.loads(raw)
    except ValueError:
        b = len(raw.encode('utf-8'))
        return len(raw), b, len(raw.split())
    if not isinstance(doc, dict):
        b = len(raw.encode('utf-8'))
        return len(raw), b, len(raw.split())

    proto = doc.get('protocol')
    thought_chars = 0
    thought_bytes = 0
    thought_words = 0
    sig_chars = 0
    sig_bytes = 0
    if proto == 'anthropic_messages' and isinstance(doc.get('blocks'), list):
        for blk in doc['blocks']:
            if not isinstance(blk, dict):
                continue
            btype = blk.get('type')
            if btype == 'thinking':
                th = blk.get('thinking') if isinstance(blk.get('thinking'), str) else ''
                sig = blk.get('signature') if isinstance(blk.get('signature'), str) else ''
                thought_chars += len(th)
                thought_bytes += len(th.encode('utf-8'))
                thought_words += len(th.split()) if th else 0
                sig_chars += len(sig) + 32
                sig_bytes += len(sig.encode('utf-8')) + 32
            elif btype == 'redacted_thinking':
                rd = blk.get('data') if isinstance(blk.get('data'), str) else ''
                sig_chars += len(rd) + 32
                sig_bytes += len(rd.encode('utf-8')) + 32
    elif proto == 'gemini_generate':
        if isinstance(doc.get('thought_parts'), list):
            for tp in doc['thought_parts']:
                if not isinstance(tp, dict):
                    continue
                tx = tp.get('text') if isinstance(tp.get('text'), str) else ''
                sg = tp.get('thoughtSignature') if isinstance(tp.get('thoughtSignature'), str) else ''
                thought_chars += len(tx)
                thought_bytes += len(tx.encode('utf-8'))
                thought_words += len(tx.split()) if tx else 0
                sig_chars += len(sg) + 24
                sig_bytes += len(sg.encode('utf-8')) + 24
        if isinstance(doc.get('call_signatures'), dict):
            for sg in doc['call_signatures'].values():
                if isinstance(sg, str) and sg:
                    sig_chars += len(sg) + 24
                    sig_bytes += len(sg.encode('utf-8')) + 24
    else:
        b = len(raw.encode('utf-8'))
        return len(raw), b, len(raw.split())

    extra_chars = max(0, thought_chars - plain_rc_chars) + sig_chars
    extra_bytes = max(0, thought_bytes - plain_rc_bytes) + sig_bytes
    extra_words = max(0, thought_words - plain_rc_words) + (sig_bytes // 6)
    return extra_chars, extra_bytes, extra_words


@dataclass(frozen=True)
class LlmCompletionRequest:
    model: str
    messages: Tuple[LlmMessage, ...]
    max_tokens: int = 256
    temperature: Optional[float] = 0.0
    tenant_id: str = ''
    work_order_id: str = ''
    tools: Tuple[LlmToolDefinition, ...] = ()
    response_format: str = ''
    reasoning_effort: str = ''
    prompt_cache_key: str = ''

    def __post_init__(self) -> None:
        _require(isinstance(self.model, str) and bool(self.model.strip()), 'llm-request-invalid-model')
        _require(
            isinstance(self.messages, tuple)
            and len(self.messages) > 0
            and all(isinstance(m, LlmMessage) for m in self.messages),
            'llm-request-invalid-messages',
        )
        _require(type(self.max_tokens) is int and 1 <= self.max_tokens <= 32768, 'llm-request-invalid-max-tokens')
        if self.temperature is not None:
            _require(
                isinstance(self.temperature, (int, float))
                and not isinstance(self.temperature, bool)
                and math.isfinite(float(self.temperature))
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
        _require(
            isinstance(self.reasoning_effort, str) and self.reasoning_effort in _REASONING_EFFORT_LEVELS,
            'llm-request-invalid-reasoning-effort',
        )
        _require(
            isinstance(self.prompt_cache_key, str) and len(self.prompt_cache_key) <= 128,
            'llm-request-invalid-prompt-cache-key',
        )


def _extract_cached_prompt_tokens(raw_usage: Any, prompt_tokens: int) -> int:
    """Strictly extract provider-reported cached prompt token count across DeepSeek, OpenAI, Anthropic, and Gemini.

    - Absent (`None`) fields return `0`.
    - Explicitly present malformed values (bool, non-int, negative, or exceeding `prompt_tokens`)
      fail closed with `LlmProviderError('llm-provider-invalid-usage-counts:cached_prompt_tokens')`.
    """
    if type(raw_usage) is not dict:
        return 0
    found_val: Any = None
    found = False
    for key in ('prompt_cache_hit_tokens', 'cache_read_input_tokens', 'cachedContentTokenCount'):
        if key in raw_usage and raw_usage.get(key) is not None:
            found_val = raw_usage.get(key)
            found = True
            break
    if not found:
        for nested_key in ('prompt_tokens_details', 'input_tokens_details'):
            nested = raw_usage.get(nested_key)
            if nested is not None:
                if type(nested) is not dict:
                    raise LlmProviderError('llm-provider-invalid-usage-counts:cached_prompt_tokens')
                if 'cached_tokens' in nested and nested.get('cached_tokens') is not None:
                    found_val = nested.get('cached_tokens')
                    found = True
                    break
    if not found:
        return 0
    if type(found_val) is not int or found_val < 0 or found_val > max(0, prompt_tokens):
        raise LlmProviderError('llm-provider-invalid-usage-counts:cached_prompt_tokens')
    return found_val


@dataclass(frozen=True)
class LlmUsageRecord:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    provider_id: str
    model: str
    cached_prompt_tokens: int = 0

    def __post_init__(self) -> None:
        for field_name in ('prompt_tokens', 'completion_tokens', 'total_tokens', 'cached_prompt_tokens'):
            val = getattr(self, field_name)
            _require(type(val) is int and val >= 0, f'llm-usage-invalid-{field_name}')
        _require(self.cached_prompt_tokens <= self.prompt_tokens, 'llm-usage-cached-overflow')
        _require(self.total_tokens >= self.prompt_tokens + self.completion_tokens, 'llm-usage-total-underflow')
        _require(isinstance(self.provider_id, str) and bool(self.provider_id.strip()), 'llm-usage-invalid-provider-id')
        _require(isinstance(self.model, str) and bool(self.model.strip()), 'llm-usage-invalid-model')

    def to_accounting_dict(self) -> dict:
        out = {
            'provider_id': self.provider_id,
            'model': self.model,
            'prompt_tokens': self.prompt_tokens,
            'completion_tokens': self.completion_tokens,
            'total_tokens': self.total_tokens,
        }
        if self.cached_prompt_tokens > 0:
            out['cached_prompt_tokens'] = self.cached_prompt_tokens
        return out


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
    reasoning_opaque: str = ''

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
    reasoning_opaque: str = ''
    error_code: str = ''
    model: str = ''
    provider_id: str = ''
    stream_mode: str = ''  # '' (unspecified -> 'unknown') | 'incremental' | 'buffered_fallback' | 'unknown'
    expose_reasoning: Optional[bool] = None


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
    reasoning_opaque: str = '',
    cached_prompt_tokens: int = 0,
) -> LlmCompletionResponse:
    usage = LlmUsageRecord(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        provider_id=provider_id,
        model=model,
        cached_prompt_tokens=cached_prompt_tokens,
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
        reasoning_opaque=reasoning_opaque,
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


def _parse_retry_after_seconds(headers: Optional[Mapping[str, str]], attempt: int) -> float:
    """Parse bounded Retry-After header (seconds) or fall back to short exponential backoff."""
    if isinstance(headers, Mapping):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == 'retry-after' and isinstance(v, str):
                try:
                    parsed = float(v.strip())
                    if math.isfinite(parsed) and parsed >= 0.0:
                        return max(0.05, min(parsed, _MAX_RETRY_AFTER_SECONDS))
                except ValueError:
                    pass
                break
    return min(0.25 * (2 ** max(0, attempt)), 2.0)


def _sleep_cancelable(seconds: float, cancel_event: Optional[threading.Event]) -> bool:
    """Sleep up to `seconds`, returning True if cancelled while waiting."""
    if seconds <= 0.0:
        return bool(cancel_event is not None and cancel_event.is_set())
    if cancel_event is not None:
        return cancel_event.wait(seconds)
    time.sleep(seconds)
    return False


def _adapter_accepts_kwarg(fn: object, kw: str) -> bool:
    try:
        params = inspect.signature(fn).parameters  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    return kw in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
