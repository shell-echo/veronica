"""Framework-free LLM Provider Port and OpenAI-compatible HTTP Adapter (CT676).

Isolates all external LLM HTTP/wire details behind normalized, immutable DTOs so no
third-party SDK private objects ever leak into Veronica domain facts, BP03R1 usage
ledgers, or public Contracts.

Pure Python 3.9+ standard library, zero unlocked third-party dependencies.
Honesty boundary: adapter implementation does NOT alter formal Gate status.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Protocol, Tuple, runtime_checkable
from urllib import error as urlerror, parse as urlparse, request as urlrequest


DEFAULT_LLM_TIMEOUT_SECONDS = 30.0
DEFAULT_LLM_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_ALLOWED_ROLES = frozenset(('system', 'user', 'assistant'))
_LOOPBACK_HOSTS = frozenset(('127.0.0.1', 'localhost', '::1'))


class LlmProviderError(RuntimeError):
    """Raised on normalized upstream LLM provider transport, HTTP, or protocol errors."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _validate_base_url(base_url: str) -> str:
    _require(isinstance(base_url, str) and bool(base_url.strip()), 'llm-provider-invalid-base-url')
    cleaned = base_url.strip().rstrip('/')
    parsed = urlparse.urlsplit(cleaned)
    _require(bool(parsed.hostname), 'llm-provider-invalid-base-url')
    _require(not parsed.username and not parsed.password and not parsed.fragment and not parsed.query, 'llm-provider-unsafe-base-url')
    if parsed.scheme == 'https':
        return cleaned
    if parsed.scheme == 'http' and parsed.hostname.lower() in _LOOPBACK_HOSTS:
        return cleaned
    raise ValueError('llm-provider-cleartext-http-rejected')


class _DenyRedirectHandler(urlrequest.HTTPRedirectHandler):
    """Refuse HTTP redirects on authenticated LLM API requests to prevent Bearer token leakage."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise LlmProviderError(f'llm-provider-redirect-rejected:{code}')


@dataclass(frozen=True)
class LlmMessage:
    role: str
    content: str

    def __post_init__(self) -> None:
        _require(isinstance(self.role, str) and self.role in _ALLOWED_ROLES, 'llm-message-invalid-role')
        _require(isinstance(self.content, str) and bool(self.content), 'llm-message-empty-content')


@dataclass(frozen=True)
class LlmCompletionRequest:
    model: str
    messages: Tuple[LlmMessage, ...]
    max_tokens: int = 256
    temperature: float = 0.0
    tenant_id: str = ''
    work_order_id: str = ''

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

    def to_dict(self) -> dict:
        return {
            'content': self.content,
            'finish_reason': self.finish_reason,
            'model': self.model,
            'provider_id': self.provider_id,
            'usage': self.usage.to_accounting_dict(),
            'response_digest': self.response_digest,
        }


@runtime_checkable
class LlmProviderPort(Protocol):
    """Normalized LLM provider port isolating domain code from external SDKs."""

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        ...


def _build_normalized_response(
    *,
    content: str,
    finish_reason: str,
    model: str,
    provider_id: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
) -> LlmCompletionResponse:
    usage = LlmUsageRecord(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        provider_id=provider_id,
        model=model,
    )
    digest_body = {
        'content': content,
        'finish_reason': finish_reason,
        'model': model,
        'provider_id': provider_id,
        'usage': usage.to_accounting_dict(),
    }
    return LlmCompletionResponse(
        content=content,
        finish_reason=finish_reason,
        model=model,
        provider_id=provider_id,
        usage=usage,
        response_digest=_canonical_digest(digest_body),
    )


class OpenAICompatibleHttpAdapter:
    """Pure-stdlib OpenAI `/chat/completions` HTTP adapter (works with OpenAI/Gemini/Anthropic-compat gateways)."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        provider_id: str = 'openai-compatible',
        timeout_seconds: float = DEFAULT_LLM_TIMEOUT_SECONDS,
        max_response_bytes: int = DEFAULT_LLM_MAX_RESPONSE_BYTES,
    ) -> None:
        self._base_url = _validate_base_url(base_url)
        _require(isinstance(api_key, str) and bool(api_key.strip()), 'llm-provider-api-key-missing')
        _require(isinstance(provider_id, str) and bool(provider_id.strip()), 'llm-provider-invalid-provider-id')
        _require(
            isinstance(timeout_seconds, (int, float))
            and not isinstance(timeout_seconds, bool)
            and float(timeout_seconds) > 0,
            'llm-provider-invalid-timeout',
        )
        _require(type(max_response_bytes) is int and max_response_bytes > 0, 'llm-provider-invalid-max-response-bytes')
        self._api_key = api_key
        self._provider_id = provider_id.strip()
        self._timeout = float(timeout_seconds)
        self._max_response_bytes = max_response_bytes
        self._opener = urlrequest.build_opener(_DenyRedirectHandler())

    def __repr__(self) -> str:
        return f"OpenAICompatibleHttpAdapter(provider_id={self._provider_id!r}, base_url={self._base_url!r})"

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        endpoint = f'{self._base_url}/chat/completions'
        wire_payload = {
            'model': request.model,
            'messages': [{'role': m.role, 'content': m.content} for m in request.messages],
            'max_tokens': request.max_tokens,
            'temperature': float(request.temperature),
        }
        raw_req = json.dumps(wire_payload, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        http_req = urlrequest.Request(
            endpoint,
            data=raw_req,
            method='POST',
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self._api_key}',
            },
        )
        try:
            with self._opener.open(http_req, timeout=self._timeout) as resp:
                chunks = []
                total = 0
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > self._max_response_bytes:
                        raise LlmProviderError('llm-provider-response-too-large')
                    chunks.append(chunk)
                raw_resp = b''.join(chunks)
        except LlmProviderError:
            raise
        except urlerror.HTTPError as exc:
            raise LlmProviderError(f'llm-provider-http-error:{exc.code}') from None
        except Exception as exc:
            raise LlmProviderError(f'llm-provider-transport-error:{type(exc).__name__}') from None

        try:
            doc = json.loads(raw_resp.decode('utf-8'))
        except Exception as exc:
            raise LlmProviderError('llm-provider-invalid-json') from exc

        if type(doc) is not dict:
            raise LlmProviderError('llm-provider-response-shape')
        choices = doc.get('choices')
        if type(choices) is not list or len(choices) == 0 or type(choices[0]) is not dict:
            raise LlmProviderError('llm-provider-missing-choices')
        msg = choices[0].get('message')
        if type(msg) is not dict or not isinstance(msg.get('content'), str):
            raise LlmProviderError('llm-provider-missing-content')
        content = msg['content']
        finish_reason = choices[0].get('finish_reason')
        if not isinstance(finish_reason, str) or not finish_reason:
            finish_reason = 'stop'

        usage_raw = doc.get('usage')
        if type(usage_raw) is not dict:
            raise LlmProviderError('llm-provider-missing-usage')
        p_tok = usage_raw.get('prompt_tokens')
        c_tok = usage_raw.get('completion_tokens')
        t_tok = usage_raw.get('total_tokens')
        if type(p_tok) is not int or type(c_tok) is not int or type(t_tok) is not int:
            raise LlmProviderError('llm-provider-invalid-usage-counts')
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
            )
        except ValueError as exc:
            raise LlmProviderError(f'llm-provider-normalization-failed:{exc}') from exc


class DeterministicStubLlmAdapter:
    """Offline deterministic `LlmProviderPort` implementation for reproducible CI and local tests."""

    def __init__(self, *, provider_id: str = 'deterministic-stub') -> None:
        _require(isinstance(provider_id, str) and bool(provider_id.strip()), 'llm-provider-invalid-provider-id')
        self._provider_id = provider_id.strip()

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
        last_user = next((m.content for m in reversed(request.messages) if m.role == 'user'), request.messages[-1].content)
        reply = f'[{self._provider_id}:{request.model}] {last_user.strip()}'
        prompt_tokens = sum(max(1, len(m.content.split())) for m in request.messages)
        completion_tokens = max(1, len(reply.split()))
        return _build_normalized_response(
            content=reply,
            finish_reason='stop',
            model=request.model,
            provider_id=self._provider_id,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )
