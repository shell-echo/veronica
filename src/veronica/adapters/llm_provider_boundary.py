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
import re
from typing import Protocol, Tuple, runtime_checkable
from urllib import error as urlerror, parse as urlparse, request as urlrequest


DEFAULT_LLM_TIMEOUT_SECONDS = 30.0
DEFAULT_LLM_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_ALLOWED_ROLES = frozenset(('system', 'user', 'assistant', 'tool'))
_LOOPBACK_HOSTS = frozenset(('127.0.0.1', 'localhost', '::1'))
_TOOL_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')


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

    def __post_init__(self) -> None:
        _require(isinstance(self.role, str) and self.role in _ALLOWED_ROLES, 'llm-message-invalid-role')
        _require(isinstance(self.tool_call_id, str), 'llm-message-invalid-tool-call-id')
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

    def to_openai_dict(self) -> dict:
        out: dict = {'role': self.role, 'content': self.content}
        if self.role == 'tool':
            out['tool_call_id'] = self.tool_call_id
        elif self.tool_calls:
            out['tool_calls'] = [tc.to_openai_dict() for tc in self.tool_calls]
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

    def to_dict(self) -> dict:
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
        return out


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
    tool_calls: Tuple[LlmToolCall, ...] = (),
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
    return LlmCompletionResponse(
        content=content,
        finish_reason=finish_reason,
        model=model,
        provider_id=provider_id,
        usage=usage,
        response_digest=_canonical_digest(digest_body),
        tool_calls=tool_calls,
    )


class OpenAICompatibleHttpAdapter:
    """Pure-stdlib OpenAI-compatible `/chat/completions` HTTP adapter."""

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
        wire_payload: dict = {
            'model': request.model,
            'messages': [m.to_openai_dict() for m in request.messages],
            'max_tokens': request.max_tokens,
            'temperature': float(request.temperature),
        }
        if request.tools:
            wire_payload['tools'] = [t.to_openai_dict() for t in request.tools]
            wire_payload['tool_choice'] = 'auto'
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
            code = exc.code
            exc.close()
            raise LlmProviderError(f'llm-provider-http-error:{code}') from None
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
        if type(msg) is not dict:
            raise LlmProviderError('llm-provider-missing-content')
        raw_tcs = msg.get('tool_calls')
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
        elif raw_content is None and len(parsed_tcs) > 0:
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


class DeterministicStubLlmAdapter:
    """Offline deterministic `LlmProviderPort` implementation for reproducible CI and local tests."""

    def __init__(self, *, provider_id: str = 'deterministic-stub') -> None:
        _require(isinstance(provider_id, str) and bool(provider_id.strip()), 'llm-provider-invalid-provider-id')
        self._provider_id = provider_id.strip()

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        _require(isinstance(request, LlmCompletionRequest), 'llm-request-invalid-type')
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
