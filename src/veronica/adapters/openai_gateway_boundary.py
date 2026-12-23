"""OpenAI-compatible governed gateway protocol boundary (CT720).

Pure Python standard library boundary translating standard OpenAI Chat Completions
and Models HTTP wire payloads to/from Veronica's framework-free `LlmCompletionRequest`
and `GovernedAgentLlmRunner` governed execution results.

Security & Honesty Invariants:
  - Zero third-party dependencies, zero test imports.
  - `Authorization: Bearer <grant_id>` carries ONLY the BP03 grant identifier; it
    NEVER replaces tenant/principal caller headers, HMAC/Ed25519 request signatures,
    or RBAC permission enforcement.
  - Fail-closed on missing or conflicting `grant_id`, conflicting `work_order_id`,
    conflicting `max_tokens`/`max_completion_tokens`, `stream: true`, `n != 1`,
    non-finite `temperature`, or malformed OpenAI `messages`/`tools`.
  - Honest r36 `maturity` metadata is attached inside `x_veronica`; gateway compatibility
    does NOT constitute formal Gate approval or production readiness.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import re
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union

from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmMessage,
    LlmToolCall,
    LlmToolDefinition,
)


_SAFE_WO_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
HeaderInput = Union[Mapping[str, str], Iterable[Tuple[str, str]]]


def _is_safe_wo_id(value: str) -> bool:
    return bool(_SAFE_WO_ID_RE.fullmatch(value)) and '..' not in value


def _iter_header_pairs(headers: Optional[HeaderInput]) -> Iterable[Tuple[str, str]]:
    if headers is None:
        return ()
    if isinstance(headers, Mapping):
        return headers.items()
    return headers


def _get_headers_ci(headers: Optional[HeaderInput], target: str) -> List[str]:
    low = target.lower()
    out: List[str] = []
    for k, v in _iter_header_pairs(headers):
        if str(k).lower() == low:
            out.append(str(v))
    return out


def extract_openai_gateway_grant_id(headers: Optional[HeaderInput], payload: Mapping[str, Any]) -> str:
    """Resolve BP03 `grant_id` from headers/body, failing closed on missing, duplicate, or conflicting values."""
    pairs = tuple(_iter_header_pairs(headers))
    candidates: List[str] = []

    for hdr_grant in _get_headers_ci(pairs, 'X-Veronica-Grant-Id'):
        cleaned = hdr_grant.strip()
        if not cleaned:
            raise ValueError('openai-gateway-grant-id-invalid')
        candidates.append(cleaned)

    auth_hdrs = _get_headers_ci(pairs, 'Authorization')
    if len(auth_hdrs) > 1:
        raise ValueError('openai-gateway-conflicting-authorization-header')
    for auth_hdr in auth_hdrs:
        stripped = auth_hdr.strip()
        if not stripped:
            raise ValueError('openai-gateway-invalid-authorization-header')
        parts = stripped.split(None, 1)
        if len(parts) != 2 or parts[0].lower() != 'bearer' or not parts[1].strip():
            raise ValueError('openai-gateway-invalid-authorization-header')
        candidates.append(parts[1].strip())

    if 'grant_id' in payload and payload['grant_id'] is not None:
        body_grant = payload['grant_id']
        if type(body_grant) is not str or not body_grant.strip():
            raise ValueError('openai-gateway-grant-id-invalid')
        candidates.append(body_grant.strip())

    if not candidates:
        raise ValueError('openai-gateway-grant-id-required')
    if len(set(candidates)) != 1:
        raise ValueError('openai-gateway-conflicting-grant-id')
    return candidates[0]


def extract_openai_gateway_work_order_id(
    headers: Optional[HeaderInput],
    payload: Mapping[str, Any],
    grant_id: str,
) -> str:
    """Resolve `work_order_id` from header/body/`user` or deterministic default, rejecting conflicts and `..`."""
    pairs = tuple(_iter_header_pairs(headers))
    candidates: List[str] = []

    for hdr_wo in _get_headers_ci(pairs, 'X-Veronica-Work-Order-Id'):
        cleaned = hdr_wo.strip()
        if not _is_safe_wo_id(cleaned):
            raise ValueError('openai-gateway-work-order-id-invalid')
        candidates.append(cleaned)

    if 'work_order_id' in payload and payload['work_order_id'] is not None:
        body_wo = payload['work_order_id']
        if type(body_wo) is not str or not _is_safe_wo_id(body_wo.strip()):
            raise ValueError('openai-gateway-work-order-id-invalid')
        candidates.append(body_wo.strip())

    if len(set(candidates)) > 1:
        raise ValueError('openai-gateway-conflicting-work-order-id')
    if candidates:
        return candidates[0]

    raw_user = payload.get('user')
    if isinstance(raw_user, str) and _is_safe_wo_id(raw_user.strip()):
        return raw_user.strip()

    default_wo = f'openai-gw-{grant_id}'[:64]
    if _is_safe_wo_id(default_wo):
        return default_wo
    return 'openai-gw-default'


def _parse_openai_message(item: Any) -> LlmMessage:
    if type(item) is not dict:
        raise ValueError('openai-gateway-message-item-invalid')
    role = item.get('role')
    if type(role) is not str:
        raise ValueError('llm-message-invalid-role')

    raw_tcs = item.get('tool_calls')
    parsed_tcs: Tuple[LlmToolCall, ...] = ()
    if raw_tcs is not None:
        if type(raw_tcs) is not list:
            raise ValueError('openai-gateway-tool-calls-invalid')
        tc_list = []
        for tc in raw_tcs:
            if type(tc) is not dict or tc.get('type') != 'function':
                raise ValueError('openai-gateway-tool-calls-invalid')
            fn = tc.get('function')
            if type(fn) is not dict:
                raise ValueError('openai-gateway-tool-calls-invalid')
            args = fn.get('arguments')
            if type(args) is dict:
                args_str = json.dumps(args, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
            elif type(args) is str:
                args_str = args
            else:
                raise ValueError('llm-tool-call-invalid-arguments')
            tc_list.append(
                LlmToolCall(
                    call_id=tc.get('id'),  # type: ignore[arg-type]
                    name=fn.get('name'),  # type: ignore[arg-type]
                    arguments_json=args_str,
                )
            )
        parsed_tcs = tuple(tc_list)

    raw_content = item.get('content')
    if raw_content is None and role == 'assistant' and parsed_tcs:
        content = ''
    elif type(raw_content) is str:
        content = raw_content
    else:
        raise ValueError('openai-gateway-content-must-be-string')

    raw_tc_id = item.get('tool_call_id', '')
    if raw_tc_id is None:
        raw_tc_id = ''
    if type(raw_tc_id) is not str:
        raise ValueError('llm-message-invalid-tool-call-id')

    return LlmMessage(
        role=role,
        content=content,
        tool_call_id=raw_tc_id,
        tool_calls=parsed_tcs,
    )


def _parse_openai_tools(raw_tools: Any) -> Tuple[LlmToolDefinition, ...]:
    if raw_tools is None:
        return ()
    if type(raw_tools) is not list:
        raise ValueError('openai-gateway-tools-invalid')
    if len(raw_tools) == 0:
        return ()
    out = []
    for item in raw_tools:
        if type(item) is not dict or item.get('type') != 'function':
            raise ValueError('openai-gateway-tools-invalid')
        fn = item.get('function')
        if type(fn) is not dict:
            raise ValueError('openai-gateway-tools-invalid')
        params = fn.get('parameters')
        if params is None:
            params = {'type': 'object', 'properties': {}}
        if type(params) is dict:
            params_json = json.dumps(params, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
        elif type(params) is str:
            params_json = params
        else:
            raise ValueError('llm-tool-parameters-must-be-object')
        raw_desc = fn.get('description')
        if raw_desc is None or (type(raw_desc) is str and not raw_desc.strip()):
            desc = f"Function {fn.get('name', 'tool')}"
        elif type(raw_desc) is str:
            desc = raw_desc
        else:
            raise ValueError('llm-tool-invalid-description')
        out.append(
            LlmToolDefinition(
                name=fn.get('name'),  # type: ignore[arg-type]
                description=desc,
                parameters_json=params_json,
            )
        )
    return tuple(out)


def parse_openai_chat_completions_stream_request(
    headers: Optional[HeaderInput],
    payload: Any,
) -> Tuple[str, str, LlmCompletionRequest, bool]:
    """Validate and translate `/chat/completions` HTTP call into `(grant_id, work_order_id, LlmCompletionRequest, stream)`."""
    if type(payload) is not dict:
        raise ValueError('openai-gateway-payload-must-be-object')

    stream_requested = False
    if 'stream' in payload and payload['stream'] is not None:
        if type(payload['stream']) is not bool:
            raise ValueError('openai-gateway-invalid-stream')
        stream_requested = bool(payload['stream'])

    if 'n' in payload and payload['n'] is not None:
        if type(payload['n']) is not int or payload['n'] != 1:
            raise ValueError('openai-gateway-invalid-n')

    mt = payload.get('max_tokens')
    mct = payload.get('max_completion_tokens')
    if mt is not None and (type(mt) is not int or mt <= 0):
        raise ValueError('llm-request-invalid-max-tokens')
    if mct is not None and (type(mct) is not int or mct <= 0):
        raise ValueError('llm-request-invalid-max-tokens')
    if mt is not None and mct is not None and mt != mct:
        raise ValueError('openai-gateway-conflicting-max-tokens')
    max_tokens = mt if mt is not None else (mct if mct is not None else 256)

    temperature = payload.get('temperature', 0.0)
    if temperature is None:
        temperature = 0.0
    if type(temperature) is bool or not isinstance(temperature, (int, float)):
        raise ValueError('agent-turn-temperature-invalid')
    try:
        temp_float = float(temperature)
    except OverflowError as exc:
        raise ValueError('agent-turn-temperature-invalid') from exc
    if not math.isfinite(temp_float):
        raise ValueError('agent-turn-temperature-invalid')

    raw_msgs = payload.get('messages')
    if type(raw_msgs) is not list or not raw_msgs:
        raise ValueError('agent-turn-messages-invalid')
    messages = tuple(_parse_openai_message(item) for item in raw_msgs)
    tools = _parse_openai_tools(payload.get('tools'))

    pairs = tuple(_iter_header_pairs(headers))
    grant_id = extract_openai_gateway_grant_id(pairs, payload)
    work_order_id = extract_openai_gateway_work_order_id(pairs, payload, grant_id)

    req = LlmCompletionRequest(
        model=payload.get('model'),  # type: ignore[arg-type]
        messages=messages,
        max_tokens=max_tokens,
        temperature=temp_float,
        tools=tools,
    )
    return grant_id, work_order_id, req, stream_requested


def parse_openai_chat_completions_request(
    headers: Optional[HeaderInput],
    payload: Any,
) -> Tuple[str, str, LlmCompletionRequest]:
    """Legacy synchronous wrapper preserving 3-tuple return (rejecting `stream: true`)."""
    gid, wid, req, stream = parse_openai_chat_completions_stream_request(headers, payload)
    if stream:
        raise ValueError('openai-gateway-streaming-not-supported')
    return gid, wid, req


def _parse_responses_tools(raw_tools: Any) -> Tuple[LlmToolDefinition, ...]:
    if raw_tools is None:
        return ()
    if type(raw_tools) is not list:
        raise ValueError('openai-gateway-invalid-tools')
    out: List[LlmToolDefinition] = []
    for item in raw_tools:
        if type(item) is not dict:
            raise ValueError('openai-gateway-invalid-tools')
        ttype = item.get('type')
        if ttype != 'function':
            raise ValueError('openai-responses-hosted-tools-unsupported')
        if type(item.get('function')) is dict:
            fn = item['function']
        else:
            fn = item
        desc = fn.get('description')
        if desc is None or (isinstance(desc, str) and not desc.strip()):
            desc = f"Function tool {fn.get('name', '')}"
        params = fn.get('parameters')
        if params is None:
            params_json = '{"type":"object","properties":{}}'
        elif type(params) is dict:
            params_json = json.dumps(params, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
        else:
            raise ValueError('llm-tool-invalid-parameters')
        out.append(
            LlmToolDefinition(
                name=fn.get('name'),  # type: ignore[arg-type]
                description=desc,
                parameters_json=params_json,
            )
        )
    return tuple(out)


def _responses_input_to_messages(raw_input: Any, instructions: Any) -> Tuple[LlmMessage, ...]:
    messages: List[LlmMessage] = []
    if instructions is not None:
        if type(instructions) is not str or not instructions.strip():
            raise ValueError('openai-responses-invalid-instructions')
        messages.append(LlmMessage(role='system', content=instructions))
    if isinstance(raw_input, str):
        if not raw_input.strip():
            raise ValueError('agent-turn-messages-invalid')
        messages.append(LlmMessage(role='user', content=raw_input))
        return tuple(messages)
    if type(raw_input) is not list or not raw_input:
        raise ValueError('agent-turn-messages-invalid')
    for item in raw_input:
        if type(item) is not dict:
            raise ValueError('agent-turn-messages-invalid')
        itype = item.get('type')
        if itype == 'function_call_output':
            messages.append(
                LlmMessage(
                    role='tool',
                    content=str(item.get('output', '')),
                    tool_call_id=str(item.get('call_id', '')),
                )
            )
            continue
        if itype is not None and itype != 'message':
            raise ValueError('openai-responses-unsupported-input-item')
        role = item.get('role', 'user')
        raw_content = item.get('content')
        if isinstance(raw_content, str):
            text = raw_content
        elif type(raw_content) is list:
            parts: List[str] = []
            for p in raw_content:
                if type(p) is not dict or p.get('type') not in ('input_text', 'output_text', 'text') or type(p.get('text')) is not str:
                    raise ValueError('openai-gateway-invalid-message-content')
                parts.append(p['text'])
            text = ''.join(parts)
        else:
            raise ValueError('openai-gateway-invalid-message-content')
        messages.append(LlmMessage(role=role, content=text))
    return tuple(messages)


def parse_openai_responses_request(
    headers: Optional[HeaderInput],
    payload: Any,
) -> Tuple[str, str, LlmCompletionRequest, bool]:
    """Validate and translate an OpenAI Responses API subset payload into `(grant_id, work_order_id, LlmCompletionRequest, stream)`."""
    if type(payload) is not dict:
        raise ValueError('openai-gateway-payload-must-be-object')
    if payload.get('store') is True:
        raise ValueError('openai-responses-store-unsupported')
    if payload.get('background') is True:
        raise ValueError('openai-responses-background-unsupported')
    if payload.get('previous_response_id') is not None:
        raise ValueError('openai-responses-previous-response-unsupported')

    stream_requested = False
    if 'stream' in payload and payload['stream'] is not None:
        if type(payload['stream']) is not bool:
            raise ValueError('openai-gateway-invalid-stream')
        stream_requested = bool(payload['stream'])

    mot = payload.get('max_output_tokens')
    if mot is not None and (type(mot) is not int or mot <= 0):
        raise ValueError('llm-request-invalid-max-tokens')
    max_tokens = mot if mot is not None else 256

    temperature = payload.get('temperature', 0.0)
    if temperature is None:
        temperature = 0.0
    if type(temperature) is bool or not isinstance(temperature, (int, float)):
        raise ValueError('agent-turn-temperature-invalid')
    try:
        temp_float = float(temperature)
    except OverflowError as exc:
        raise ValueError('agent-turn-temperature-invalid') from exc
    if not math.isfinite(temp_float):
        raise ValueError('agent-turn-temperature-invalid')

    messages = _responses_input_to_messages(payload.get('input'), payload.get('instructions'))
    tools = _parse_responses_tools(payload.get('tools'))

    pairs = tuple(_iter_header_pairs(headers))
    grant_id = extract_openai_gateway_grant_id(pairs, payload)
    work_order_id = extract_openai_gateway_work_order_id(pairs, payload, grant_id)

    req = LlmCompletionRequest(
        model=payload.get('model'),  # type: ignore[arg-type]
        messages=messages,
        max_tokens=max_tokens,
        temperature=temp_float,
        tools=tools,
    )
    return grant_id, work_order_id, req, stream_requested


def format_openai_chat_completions_response(
    turn_result: Mapping[str, Any],
    *,
    maturity: dict,
    created_unix: Optional[int] = None,
) -> dict:
    """Translate a completed `GovernedAgentLlmRunner.execute_turn()` result into OpenAI `chat.completion` format."""
    resp = turn_result['response']
    usage = resp['usage']
    raw_tcs = resp.get('tool_calls') or []
    content = resp.get('content', '')
    msg: dict = {
        'role': 'assistant',
        'content': content if (content or not raw_tcs) else None,
    }
    if raw_tcs:
        msg['tool_calls'] = [
            {
                'id': tc['call_id'],
                'type': 'function',
                'function': {
                    'name': tc['name'],
                    'arguments': tc['arguments_json'],
                },
            }
            for tc in raw_tcs
        ]
    return {
        'id': f"chatcmpl-{turn_result['turn_id']}",
        'object': 'chat.completion',
        'created': int(time.time()) if created_unix is None else int(created_unix),
        'model': resp['model'],
        'choices': [
            {
                'index': 0,
                'message': msg,
                'finish_reason': resp['finish_reason'],
            }
        ],
        'usage': {
            'prompt_tokens': int(usage['prompt_tokens']),
            'completion_tokens': int(usage['completion_tokens']),
            'total_tokens': int(usage['total_tokens']),
        },
        'x_veronica': {
            'tenant_id': turn_result['tenant_id'],
            'grant_id': turn_result['grant_id'],
            'work_order_id': turn_result['work_order_id'],
            'turn_id': turn_result['turn_id'],
            'provider_id': resp['provider_id'],
            'request_digest': turn_result['request_digest'],
            'usage_entry_digest': turn_result['usage_entry_digest'],
            'receipt_digest': turn_result['receipt_digest'],
            'remaining_budget_tokens': int(turn_result['remaining_budget_tokens']),
            'maturity': maturity,
        },
    }


def format_openai_models_response(
    grants_result: Mapping[str, Any],
    *,
    maturity: dict,
) -> dict:
    """Translate `list_agent_grants()` into an OpenAI `/v1/models` list of caller's active grant models."""
    active_grants = [g for g in grants_result.get('grants', []) if g.get('state') == 'active']
    models = sorted({m for g in active_grants for m in g.get('allowed_models', [])})
    return {
        'object': 'list',
        'data': [
            {
                'id': model_id,
                'object': 'model',
                'created': 0,
                'owned_by': 'veronica-bp03-grant',
            }
            for model_id in models
        ],
        'x_veronica': {
            'tenant_id': grants_result['tenant_id'],
            'principal_id': grants_result['principal_id'],
            'active_grant_count': len(active_grants),
            'maturity': maturity,
        },
    }


def format_openai_responses_response(
    turn_result: Mapping[str, Any],
    *,
    maturity: dict,
    created_unix: Optional[int] = None,
    output_order: Optional[Iterable[Tuple[str, Optional[int]]]] = None,
) -> dict:
    """Translate completed `execute_turn()` result into OpenAI Responses API format."""
    resp = turn_result['response']
    usage = resp['usage']
    turn_id = turn_result['turn_id']
    created = int(time.time()) if created_unix is None else int(created_unix)
    content = resp.get('content', '')
    partial = resp.get('finish_reason') == 'length'
    tcs = [] if partial else list(resp.get('tool_calls') or [])
    msg_item: Optional[dict] = None
    if content or not tcs:
        msg_item = {
            'id': f'msg_{turn_id}',
            'type': 'message',
            'status': 'incomplete' if partial else 'completed',
            'role': 'assistant',
            'content': [{'type': 'output_text', 'text': content, 'annotations': []}],
        }
    fc_items: Dict[int, dict] = {
        idx: {
            'id': f'fc_{turn_id}_{idx}',
            'type': 'function_call',
            'status': 'incomplete' if partial else 'completed',
            'call_id': tc['call_id'],
            'name': tc['name'],
            'arguments': tc['arguments_json'],
        }
        for idx, tc in enumerate(tcs)
    }
    output_items: List[dict] = []
    if output_order is not None:
        used_msg = False
        used_fcs: set = set()
        for kind, key in output_order:
            if kind == 'message' and msg_item is not None and not used_msg:
                output_items.append(msg_item)
                used_msg = True
            elif kind == 'function_call' and key is not None and key in fc_items and key not in used_fcs:
                output_items.append(fc_items[key])
                used_fcs.add(key)
        if msg_item is not None and not used_msg:
            output_items.append(msg_item)
        for idx in sorted(fc_items):
            if idx not in used_fcs:
                output_items.append(fc_items[idx])
    else:
        if msg_item is not None:
            output_items.append(msg_item)
        for idx in sorted(fc_items):
            output_items.append(fc_items[idx])
    return {
        'id': f'resp_{turn_id}',
        'object': 'response',
        'created_at': created,
        'status': 'incomplete' if partial else 'completed',
        **({'incomplete_details': {'reason': 'max_output_tokens'}} if partial else {}),
        'model': resp['model'],
        'output': output_items,
        'output_text': content,
        'usage': {
            'input_tokens': int(usage['prompt_tokens']),
            'output_tokens': int(usage['completion_tokens']),
            'total_tokens': int(usage['total_tokens']),
        },
        'x_veronica': {
            'tenant_id': turn_result['tenant_id'],
            'grant_id': turn_result['grant_id'],
            'work_order_id': turn_result['work_order_id'],
            'turn_id': turn_id,
            'provider_id': resp['provider_id'],
            'request_digest': turn_result['request_digest'],
            'usage_entry_digest': turn_result['usage_entry_digest'],
            'receipt_digest': turn_result['receipt_digest'],
            'remaining_budget_tokens': int(turn_result['remaining_budget_tokens']),
            'maturity': maturity,
        },
    }


@dataclass(frozen=True)
class AgentEvent:
    """Unified framework-free agent streaming event before protocol projection (Pi-inspired core)."""

    event_type: str
    turn_id: str = ''
    execution_id: str = ''
    seq: int = 0
    payload: Optional[Dict[str, Any]] = None

    def to_dict(self) -> dict:
        return {
            'type': self.event_type,
            'turn_id': self.turn_id,
            'execution_id': self.execution_id,
            'seq': int(self.seq),
            'payload': dict(self.payload or {}),
        }


def format_sse_frame(data: Any, *, event: Optional[str] = None) -> bytes:
    """Format a single WHATWG SSE event frame cleanly in UTF-8."""
    body = data if isinstance(data, str) else json.dumps(data, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    lines: List[str] = []
    if event:
        lines.append(f'event: {event}')
    for line in body.splitlines() or ['']:
        lines.append(f'data: {line}')
    lines.append('')
    lines.append('')
    return '\n'.join(lines).encode('utf-8')


def format_openai_chat_chunk_payload(
    *,
    turn_id: str,
    created_unix: int,
    model: str,
    delta: Optional[Dict[str, Any]] = None,
    finish_reason: Optional[str] = None,
    usage: Optional[Dict[str, Any]] = None,
    x_veronica: Optional[Dict[str, Any]] = None,
) -> dict:
    choices = []
    if delta is not None or finish_reason is not None:
        choices.append(
            {
                'index': 0,
                'delta': dict(delta or {}),
                'finish_reason': finish_reason,
            }
        )
    out: dict = {
        'id': f'chatcmpl-{turn_id}',
        'object': 'chat.completion.chunk',
        'created': int(created_unix),
        'model': model,
        'choices': choices,
    }
    if usage is not None:
        out['usage'] = {
            'prompt_tokens': int(usage['prompt_tokens']),
            'completion_tokens': int(usage['completion_tokens']),
            'total_tokens': int(usage['total_tokens']),
        }
    if x_veronica is not None:
        out['x_veronica'] = x_veronica
    return out


def format_responses_sse_event(
    *,
    event_type: str,
    sequence_number: int,
    body: Optional[Dict[str, Any]] = None,
) -> bytes:
    payload = dict(body or {})
    payload['type'] = event_type
    payload['sequence_number'] = int(sequence_number)
    return format_sse_frame(payload, event=event_type)
