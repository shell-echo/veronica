"""Governed Agent LLM Execution Engine over framework-free `AgentStorePort` (CT677, CT690).

Connects `LlmProviderPort` through fail-closed pre-invocation governance and post-invocation
authoritative accounting with zero cross-owner joint transactions and zero direct database
driver imports in domain logic:
  1. BP03 Grant store (`bp03_agent_grant.sqlite` on Option A2) — lifecycle, model allowlist, budget cap;
  2. BP03R1 Usage ledger (`bp03r1_llm_usage_ledger.sqlite`) — append-only technical token usage;
  3. BP01 Turn log (`bp01_agent_turn_log.sqlite`) — append-only turn execution & failure provenance.

Pure Python 3.9+ standard library, zero unlocked third-party deps, zero test-module imports.
Honesty boundary: local AP00 governed Agent execution prototype; does NOT alter formal Gate status.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
from pathlib import Path
import re
import threading
from typing import Callable, Iterable, Optional, Tuple

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderError,
    LlmProviderPort,
    LlmToolCall,
    LlmToolDefinition,
    LlmUsageRecord,
)
from veronica.adapters.store_boundary import (
    AGENT_STORE_FILENAMES,
    AgentSessionStorePort,
    AgentStorePort,
    SqliteAgentStoreBundle,
)


AGENT_AUDIT_SNAPSHOT_FORMAT = 'veronica-governed-agent-audit-snapshot-v1'
_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}$')
_STORE_FILENAMES = AGENT_STORE_FILENAMES
_SNAPSHOT_BODY_KEYS = frozenset((
    'format',
    'tenant_id',
    'store_sha256s',
    'grant_count',
    'active_grant_count',
    'completed_turn_count',
    'failed_turn_count',
    'total_tokens_used',
    'maturity',
))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _validate_id(val: object, label: str) -> str:
    _require(isinstance(val, str) and _SAFE_ID_RE.fullmatch(val) is not None, f'agent-invalid-{label}')
    return val


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _estimate_prompt_tokens(request: LlmCompletionRequest) -> int:
    """Uniform conservative deterministic prompt token estimate for pre-call budget checks.

    Applies a uniform ~4 bytes/token floor across all message roles (`system`, `user`,
    `assistant`, `tool`) as well as `tool_calls` and `tools` definitions with zero free
    byte allowances, preventing unspaced payload or caller-supplied history bypasses.
    """
    total = 0
    extra_tool_bytes = 0
    for m in request.messages:
        if m.content:
            words = len(m.content.split())
            byte_len = len(m.content.encode('utf-8'))
            total += max(1, words, (byte_len + 3) // 4)
        else:
            total += 1
        if m.tool_call_id:
            extra_tool_bytes += len(m.tool_call_id.encode('utf-8'))
        for tc in m.tool_calls:
            extra_tool_bytes += (
                len(tc.call_id.encode('utf-8'))
                + len(tc.name.encode('utf-8'))
                + len(tc.arguments_json.encode('utf-8'))
            )
    for t in request.tools:
        extra_tool_bytes += len(json.dumps(t.to_openai_dict(), sort_keys=True, separators=(',', ':')).encode('utf-8'))
    if extra_tool_bytes > 0:
        total += (extra_tool_bytes + 3) // 4
    return total


def _honest_maturity() -> dict:
    return {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'contract_issued': False,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


class GovernedAgentLlmRunner:
    """Per-tenant governed LLM execution runner over an injected or SQLite `AgentStorePort`."""

    def __init__(
        self,
        data_dir: Optional[Path],
        tenant_id: str,
        provider: LlmProviderPort,
        *,
        store: Optional[AgentStorePort] = None,
        prompt_token_estimator: Optional[Callable[[LlmCompletionRequest], int]] = None,
    ) -> None:
        self._tenant_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(provider, LlmProviderPort):
            raise ValueError('agent-invalid-llm-provider')
        if prompt_token_estimator is not None and not callable(prompt_token_estimator):
            raise ValueError('agent-invalid-prompt-token-estimator')
        self._provider = provider
        self._prompt_token_estimator = prompt_token_estimator
        self._lock = threading.RLock()

        if store is not None:
            if not isinstance(store, AgentStorePort):
                raise ValueError('agent-invalid-store-port')
            self._store: AgentStorePort = store
        else:
            if data_dir is None:
                raise ValueError('agent-data-dir-required')
            self._store = SqliteAgentStoreBundle(Path(data_dir))

    def _store_op_lock(self):
        fn = getattr(self._store, 'tenant_operation_lock', None)
        return fn() if callable(fn) else contextlib.nullcontext()

    def close(self) -> None:
        with self._lock:
            self._store.close()

    def issue_grant(
        self,
        *,
        grant_id: str,
        principal_id: str,
        allowed_models: Iterable[str],
        budget_token_limit: int,
        max_tokens_per_call: int = 256,
    ) -> dict:
        gid = _validate_id(grant_id, 'grant_id')
        pid = _validate_id(principal_id, 'principal_id')
        _require(
            not isinstance(allowed_models, (str, bytes)) and isinstance(allowed_models, Iterable),
            'agent-grant-invalid-models',
        )
        models = sorted({m.strip() for m in allowed_models if isinstance(m, str) and m.strip()})
        _require(len(models) > 0, 'agent-grant-empty-models')
        _require(type(budget_token_limit) is int and budget_token_limit > 0, 'agent-grant-invalid-budget')
        _require(
            type(max_tokens_per_call) is int and 1 <= max_tokens_per_call <= budget_token_limit,
            'agent-grant-invalid-max-tokens-per-call',
        )
        with self._lock, self._store_op_lock():
            self._store.issue_grant(
                grant_id=gid,
                tenant_id=self._tenant_id,
                principal_id=pid,
                allowed_models=models,
                budget_token_limit=budget_token_limit,
                max_tokens_per_call=max_tokens_per_call,
            )
        return {
            'grant_id': gid,
            'tenant_id': self._tenant_id,
            'principal_id': pid,
            'allowed_models': models,
            'budget_token_limit': budget_token_limit,
            'max_tokens_per_call': max_tokens_per_call,
            'state': 'active',
        }

    def revoke_grant(
        self,
        *,
        grant_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        gid = _validate_id(grant_id, 'grant_id')
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        with self._lock, self._store_op_lock():
            self._store.revoke_grant(
                grant_id=gid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )
        return {'grant_id': gid, 'tenant_id': self._tenant_id, 'state': 'revoked'}

    def list_grants(self, *, caller_tenant_id: str, caller_principal_id: str) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        with self._lock, self._store_op_lock():
            raw_grants = self._store.list_grants(principal_id=c_principal)
            enriched = []
            for g in raw_grants:
                if g.get('tenant_id') != self._tenant_id or g.get('principal_id') != c_principal:
                    continue
                gid = g['grant_id']
                budget = int(g['budget_token_limit'])
                used = int(self._store.used_tokens_for_grant(gid))
                enriched.append({
                    'grant_id': gid,
                    'tenant_id': self._tenant_id,
                    'principal_id': c_principal,
                    'allowed_models': list(g['allowed_models']),
                    'budget_token_limit': budget,
                    'max_tokens_per_call': int(g['max_tokens_per_call']),
                    'state': g['state'],
                    'used_tokens': used,
                    'remaining_tokens': max(0, budget - used),
                    'overage_tokens': max(0, used - budget),
                })
        return {
            'tenant_id': self._tenant_id,
            'principal_id': c_principal,
            'grant_count': len(enriched),
            'grants': enriched,
        }

    def _next_turn_id(self, work_order_id: str) -> str:
        next_seq = self._store.next_turn_seq()
        return f'{work_order_id}-turn-{next_seq:04d}'

    def execute_turn(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        request: LlmCompletionRequest,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        gid = _validate_id(grant_id, 'grant_id')
        wid = _validate_id(work_order_id, 'work_order_id')
        _require(isinstance(request, LlmCompletionRequest), 'agent-invalid-llm-request')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        with self._lock, self._store_op_lock():
            self._reconcile_pending_turns_locked()
            grant = self._store.get_grant(gid)
            if grant is None:
                raise ValueError(f'agent-grant-not-found:{gid}')
            if grant['tenant_id'] != c_tenant or grant['principal_id'] != c_principal:
                raise PermissionError('agent-grant-principal-mismatch')
            if grant['state'] != 'active':
                raise PermissionError('agent-grant-revoked')
            allowed_models = set(grant['allowed_models'])
            if request.model not in allowed_models:
                raise PermissionError(f'agent-model-not-allowed:{request.model}')
            max_per_call = int(grant['max_tokens_per_call'])
            if request.max_tokens > max_per_call:
                raise PermissionError('agent-max-tokens-exceeded')

            budget_limit = int(grant['budget_token_limit'])
            used_before = self._store.used_tokens_for_grant(gid)
            est_prompt_tokens = _estimate_prompt_tokens(request)
            if self._prompt_token_estimator is not None:
                custom_est = self._prompt_token_estimator(request)
                if type(custom_est) is not int or custom_est < 0:
                    raise ValueError('agent-invalid-prompt-token-estimate')
                est_prompt_tokens = max(est_prompt_tokens, custom_est)
            if used_before + est_prompt_tokens + request.max_tokens > budget_limit:
                raise PermissionError('agent-budget-exceeded')

            turn_id = self._next_turn_id(wid)
            serialized_msgs = []
            for m in request.messages:
                m_obj: dict = {'role': m.role, 'content': m.content}
                if m.tool_call_id:
                    m_obj['tool_call_id'] = m.tool_call_id
                if m.tool_calls:
                    m_obj['tool_calls'] = [tc.to_dict() for tc in m.tool_calls]
                serialized_msgs.append(m_obj)
            req_digest_body: dict = {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'model': request.model,
                'max_tokens': request.max_tokens,
                'temperature': float(request.temperature),
                'messages': serialized_msgs,
            }
            if request.tools:
                req_digest_body['tools'] = [t.to_openai_dict() for t in request.tools]
            req_digest = _canonical_digest(req_digest_body)

            # Persist durable BP01 pending intent before external provider invocation so
            # any crash before or between BP03R1 usage commit and BP01 finalization can
            # be deterministically reconciled without cross-owner joint transactions.
            rec_pending = getattr(self._store, 'record_pending_turn', None)
            if callable(rec_pending):
                rec_pending(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                )

            try:
                res = self._provider.complete(request)
                if (
                    not isinstance(res, LlmCompletionResponse)
                    or not isinstance(res.usage, LlmUsageRecord)
                    or not isinstance(res.response_digest, str)
                    or _SHA256_RE.fullmatch(res.response_digest) is None
                ):
                    raise LlmProviderError('agent-invalid-provider-response')
            except Exception as exc:
                err_code = str(exc) if isinstance(exc, LlmProviderError) else f'agent-provider-unexpected-error:{type(exc).__name__}'
                fail_body = {
                    'turn_id': turn_id,
                    'grant_id': gid,
                    'tenant_id': c_tenant,
                    'work_order_id': wid,
                    'status': 'failed',
                    'request_digest': req_digest,
                    'error_code': err_code,
                }
                fail_digest = _canonical_digest(fail_body)
                self._store.record_failed_turn(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code=err_code,
                    receipt_digest=fail_digest,
                )
                raise

            # Independent BP03R1 usage ledger commit.
            usage_body = {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'provider_id': res.provider_id,
                'model': res.model,
                'prompt_tokens': res.usage.prompt_tokens,
                'completion_tokens': res.usage.completion_tokens,
                'total_tokens': res.usage.total_tokens,
                'response_digest': res.response_digest,
            }
            usage_digest = _canonical_digest(usage_body)
            self._store.record_usage_entry(
                turn_id=turn_id,
                grant_id=gid,
                tenant_id=c_tenant,
                work_order_id=wid,
                provider_id=res.provider_id,
                model=res.model,
                prompt_tokens=res.usage.prompt_tokens,
                completion_tokens=res.usage.completion_tokens,
                total_tokens=res.usage.total_tokens,
                response_digest=res.response_digest,
                entry_digest=usage_digest,
            )

            used_after = used_before + res.usage.total_tokens
            if used_after > budget_limit:
                err_code = 'agent-budget-exceeded-post-call'
                fail_body = {
                    'turn_id': turn_id,
                    'grant_id': gid,
                    'tenant_id': c_tenant,
                    'work_order_id': wid,
                    'status': 'failed',
                    'request_digest': req_digest,
                    'error_code': err_code,
                }
                fail_digest = _canonical_digest(fail_body)
                self._store.record_failed_turn(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code=err_code,
                    receipt_digest=fail_digest,
                )
                raise PermissionError('agent-budget-exceeded')

            # Independent BP01 turn receipt commit.
            rcpt_body = {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'status': 'completed',
                'request_digest': req_digest,
                'response_digest': res.response_digest,
                'usage_entry_digest': usage_digest,
            }
            rcpt_digest = _canonical_digest(rcpt_body)
            self._store.record_completed_turn(
                turn_id=turn_id,
                grant_id=gid,
                tenant_id=c_tenant,
                work_order_id=wid,
                request_digest=req_digest,
                response_digest=res.response_digest,
                usage_entry_digest=usage_digest,
                receipt_digest=rcpt_digest,
            )

            return {
                'turn_id': turn_id,
                'grant_id': gid,
                'tenant_id': c_tenant,
                'work_order_id': wid,
                'status': 'completed',
                'response': res.to_dict(),
                'request_digest': req_digest,
                'usage_entry_digest': usage_digest,
                'receipt_digest': rcpt_digest,
                'remaining_budget_tokens': budget_limit - used_after,
            }

    def execute_tool_loop(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        grant_id: str,
        work_order_id: str,
        model: str,
        messages: Tuple[LlmMessage, ...],
        tools: Tuple[LlmToolDefinition, ...],
        tool_executor: Callable[[str, dict], dict],
        allowed_tools: Optional[Iterable[str]] = None,
        max_steps: int = 4,
        max_tokens: int = 256,
        temperature: float = 0.0,
        _appended_messages_out: Optional[list] = None,
    ) -> dict:
        """Multi-turn governed Agent tool-calling loop with BP03 Grant + external tool/B08 admission guards."""
        _require(
            isinstance(tools, tuple)
            and len(tools) > 0
            and all(isinstance(t, LlmToolDefinition) for t in tools),
            'agent-tool-loop-invalid-tools',
        )
        _require(callable(tool_executor), 'agent-tool-loop-invalid-executor')
        _require(type(max_steps) is int and 1 <= max_steps <= 8, 'agent-tool-loop-invalid-max-steps')
        declared_names = {t.name for t in tools}
        allowed_set = declared_names
        if allowed_tools is not None:
            _require(
                not isinstance(allowed_tools, (str, bytes)) and isinstance(allowed_tools, Iterable),
                'agent-tool-loop-invalid-allowed-tools',
            )
            allowed_set = {t.strip() for t in allowed_tools if isinstance(t, str) and t.strip()}

        history = list(messages)
        steps_out = []
        tool_invocations = []
        total_tokens_in_loop = 0

        for step_idx in range(1, max_steps + 1):
            req = LlmCompletionRequest(
                model=model,
                messages=tuple(history),
                max_tokens=max_tokens,
                temperature=temperature,
                tenant_id=caller_tenant_id,
                work_order_id=work_order_id,
                tools=tools,
            )
            turn = self.execute_turn(
                caller_tenant_id=caller_tenant_id,
                caller_principal_id=caller_principal_id,
                grant_id=grant_id,
                work_order_id=work_order_id,
                request=req,
            )
            steps_out.append({
                'step': step_idx,
                'turn_id': turn['turn_id'],
                'receipt_digest': turn['receipt_digest'],
                'usage_entry_digest': turn['usage_entry_digest'],
                'total_tokens': turn['response']['usage']['total_tokens'],
            })
            total_tokens_in_loop += int(turn['response']['usage']['total_tokens'])

            raw_tcs = turn['response'].get('tool_calls') or []
            if not raw_tcs:
                if _appended_messages_out is not None:
                    for msg in history[len(messages):]:
                        _appended_messages_out.append({
                            'role': msg.role,
                            'content': msg.content,
                            'tool_call_id': msg.tool_call_id,
                            'tool_calls': [tc.to_dict() for tc in msg.tool_calls],
                        })
                    final_content = turn['response'].get('content', '')
                    if final_content:
                        _appended_messages_out.append({
                            'role': 'assistant',
                            'content': final_content,
                            'tool_call_id': '',
                            'tool_calls': [],
                        })
                loop_body = {
                    'tenant_id': turn['tenant_id'],
                    'grant_id': turn['grant_id'],
                    'work_order_id': turn['work_order_id'],
                    'status': 'completed',
                    'step_count': len(steps_out),
                    'steps': steps_out,
                    'tool_invocations': tool_invocations,
                    'final_response': turn['response'],
                    'total_tokens_used_in_loop': total_tokens_in_loop,
                    'remaining_budget_tokens': turn['remaining_budget_tokens'],
                }
                return dict(loop_body, loop_receipt_digest=_canonical_digest(loop_body))

            if step_idx >= max_steps:
                raise ValueError('agent-tool-loop-max-steps-exceeded')

            parsed_tcs = tuple(
                LlmToolCall(
                    call_id=tc['call_id'],
                    name=tc['name'],
                    arguments_json=tc['arguments_json'],
                )
                for tc in raw_tcs
            )
            history.append(
                LlmMessage(
                    role='assistant',
                    content=turn['response']['content'],
                    tool_calls=parsed_tcs,
                )
            )

            for tc in parsed_tcs:
                if tc.name not in declared_names or tc.name not in allowed_set:
                    raise PermissionError(f'agent-tool-not-allowed:{tc.name}')
                args_obj = json.loads(tc.arguments_json)
                tool_res = tool_executor(tc.name, args_obj)
                if not isinstance(tool_res, dict):
                    raise ValueError(f'agent-tool-invalid-result:{tc.name}')
                tool_invocations.append({
                    'step': step_idx,
                    'call_id': tc.call_id,
                    'tool_name': tc.name,
                    'arguments_digest': _canonical_digest(args_obj),
                    'result_digest': _canonical_digest(tool_res),
                    'result': tool_res,
                })
                history.append(
                    LlmMessage(
                        role='tool',
                        content=json.dumps(tool_res, sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                        tool_call_id=tc.call_id,
                    )
                )

        raise ValueError('agent-tool-loop-max-steps-exceeded')

    def _require_session_store(self) -> AgentSessionStorePort:
        if not isinstance(self._store, AgentSessionStorePort):
            raise RuntimeError('agent-session-store-unsupported')
        return self._store

    def create_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        grant_id: str,
        system_prompt: str = '',
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        gid = _validate_id(grant_id, 'grant_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(system_prompt, str) and len(system_prompt) <= 16384, 'agent-session-invalid-system-prompt')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            self._reconcile_pending_turns_locked()
            grant = self._store.get_grant(gid)
            if grant is None:
                raise ValueError(f'agent-grant-not-found:{gid}')
            if grant['tenant_id'] != c_tenant or grant['principal_id'] != c_principal:
                raise PermissionError('agent-grant-principal-mismatch')
            if grant['state'] != 'active':
                raise PermissionError('agent-grant-revoked')
            return s_store.create_session(
                session_id=sid,
                tenant_id=self._tenant_id,
                principal_id=c_principal,
                grant_id=gid,
                system_prompt=system_prompt,
            )

    def list_sessions(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        include_all_tenant_metadata: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            rows = s_store.list_sessions(principal_id=None if include_all_tenant_metadata else c_principal)
        return {
            'tenant_id': self._tenant_id,
            'principal_id': c_principal,
            'session_count': len(rows),
            'sessions': rows,
        }

    def get_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        include_messages: bool = True,
        allow_metadata_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            sess = s_store.get_session(sid)
            if sess is None:
                raise ValueError(f'agent-session-not-found:{sid}')
            if sess['tenant_id'] != c_tenant:
                raise PermissionError('agent-session-tenant-mismatch')
            is_owner = sess['principal_id'] == c_principal
            if not is_owner and not allow_metadata_override:
                raise PermissionError('agent-session-principal-mismatch')
            if not is_owner or not include_messages or sess['state'] != 'active':
                out = dict(sess)
                out['system_prompt'] = ''
                out['messages'] = []
                return out
            out = dict(sess)
            out['messages'] = s_store.list_session_messages(sid)
            return out

    def delete_session(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        reason: str = 'user-requested',
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(reason, str) and bool(reason.strip()) and len(reason) <= 256, 'agent-session-invalid-delete-reason')
        s_store = self._require_session_store()
        with self._lock, self._store_op_lock():
            return s_store.delete_session(
                session_id=sid,
                caller_tenant_id=c_tenant,
                caller_principal_id=c_principal,
                reason=reason.strip(),
                allow_tenant_admin_override=bool(allow_tenant_admin_override),
            )

    def execute_session_turn(
        self,
        *,
        caller_tenant_id: str,
        caller_principal_id: str,
        session_id: str,
        work_order_id: str,
        model: str,
        user_message: str,
        max_tokens: int = 256,
        temperature: float = 0.0,
        tools: Tuple[LlmToolDefinition, ...] = (),
        allowed_tools: Optional[Iterable[str]] = None,
        tool_executor: Optional[Callable[[str, dict], dict]] = None,
        max_steps: int = 4,
    ) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        sid = _validate_id(session_id, 'session_id')
        wid = _validate_id(work_order_id, 'work_order_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        _require(isinstance(user_message, str) and bool(user_message.strip()), 'agent-session-invalid-user-message')
        s_store = self._require_session_store()

        with self._lock, self._store_op_lock():
            sess = s_store.get_session(sid)
            if sess is None:
                raise ValueError(f'agent-session-not-found:{sid}')
            if sess['tenant_id'] != c_tenant:
                raise PermissionError('agent-session-tenant-mismatch')
            if sess['principal_id'] != c_principal:
                raise PermissionError('agent-session-principal-mismatch')
            if sess['state'] != 'active':
                raise PermissionError('agent-session-deleted')

            gid = sess['grant_id']
            prior_rows = s_store.list_session_messages(sid)
            llm_messages: list[LlmMessage] = []
            if sess['system_prompt']:
                llm_messages.append(LlmMessage(role='system', content=sess['system_prompt']))
            for row in prior_rows:
                raw_tcs = row.get('tool_calls') or []
                parsed_tcs = tuple(
                    LlmToolCall(
                        call_id=tc['call_id'],
                        name=tc['name'],
                        arguments_json=tc['arguments_json'],
                    )
                    for tc in raw_tcs
                )
                llm_messages.append(
                    LlmMessage(
                        role=row['role'],
                        content=row.get('content', ''),
                        tool_call_id=row.get('tool_call_id', ''),
                        tool_calls=parsed_tcs,
                    )
                )
            llm_messages.append(LlmMessage(role='user', content=user_message))

            new_msgs: list[dict] = [{'role': 'user', 'content': user_message, 'tool_call_id': '', 'tool_calls': []}]
            if tools:
                if tool_executor is None:
                    raise ValueError('agent-tool-executor-required')
                loop_appended: list = []
                result = self.execute_tool_loop(
                    caller_tenant_id=c_tenant,
                    caller_principal_id=c_principal,
                    grant_id=gid,
                    work_order_id=wid,
                    model=model,
                    messages=tuple(llm_messages),
                    tools=tuple(tools),
                    allowed_tools=allowed_tools,
                    tool_executor=tool_executor,
                    max_steps=max_steps,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    _appended_messages_out=loop_appended,
                )
                new_msgs.extend(loop_appended)
            else:
                req = LlmCompletionRequest(
                    model=model,
                    messages=tuple(llm_messages),
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                result = self.execute_turn(
                    caller_tenant_id=c_tenant,
                    caller_principal_id=c_principal,
                    grant_id=gid,
                    work_order_id=wid,
                    request=req,
                )
                assistant_content = result['response'].get('content', '')
                if assistant_content:
                    new_msgs.append({
                        'role': 'assistant',
                        'content': assistant_content,
                        'tool_call_id': '',
                        'tool_calls': [],
                    })

            new_count = s_store.append_session_messages(
                session_id=sid,
                tenant_id=self._tenant_id,
                messages=new_msgs,
            )
            return dict(
                result,
                session_id=sid,
                grant_id=gid,
                message_count=new_count,
                appended_message_count=len(new_msgs),
            )

    def _reconcile_pending_turns_locked(self) -> dict:
        """Deterministically reconcile incomplete BP01 pending turns against BP03R1 usage ledger."""
        list_pending = getattr(self._store, 'list_pending_turns', None)
        get_usage = getattr(self._store, 'get_usage_entry', None)
        if not callable(list_pending) or not callable(get_usage):
            return {'reconciled_completed': 0, 'reconciled_failed': 0, 'reconciled_total': 0}

        reconciled_completed = 0
        reconciled_failed = 0
        used_up_to = getattr(self._store, 'used_tokens_for_grant_up_to_turn', None)
        for pending in list_pending():
            turn_id = pending['turn_id']
            gid = pending['grant_id']
            c_tenant = pending['tenant_id']
            wid = pending['work_order_id']
            req_digest = pending['request_digest']
            usage = get_usage(turn_id)
            if usage is not None:
                grant = self._store.get_grant(gid)
                used_at_turn = (
                    int(used_up_to(gid, turn_id))
                    if callable(used_up_to)
                    else int(self._store.used_tokens_for_grant(gid))
                )
                budget_exceeded = grant is not None and used_at_turn > int(grant['budget_token_limit'])
                if budget_exceeded:
                    err_code = 'agent-budget-exceeded-post-call'
                    fail_body = {
                        'turn_id': turn_id,
                        'grant_id': gid,
                        'tenant_id': c_tenant,
                        'work_order_id': wid,
                        'status': 'failed',
                        'request_digest': req_digest,
                        'error_code': err_code,
                    }
                    self._store.record_failed_turn(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        request_digest=req_digest,
                        error_code=err_code,
                        receipt_digest=_canonical_digest(fail_body),
                    )
                    reconciled_failed += 1
                else:
                    rcpt_body = {
                        'turn_id': turn_id,
                        'grant_id': gid,
                        'tenant_id': c_tenant,
                        'work_order_id': wid,
                        'status': 'completed',
                        'request_digest': req_digest,
                        'response_digest': usage['response_digest'],
                        'usage_entry_digest': usage['entry_digest'],
                    }
                    self._store.record_completed_turn(
                        turn_id=turn_id,
                        grant_id=gid,
                        tenant_id=c_tenant,
                        work_order_id=wid,
                        request_digest=req_digest,
                        response_digest=usage['response_digest'],
                        usage_entry_digest=usage['entry_digest'],
                        receipt_digest=_canonical_digest(rcpt_body),
                    )
                    reconciled_completed += 1
            else:
                err_code = 'agent-turn-interrupted-before-usage'
                fail_body = {
                    'turn_id': turn_id,
                    'grant_id': gid,
                    'tenant_id': c_tenant,
                    'work_order_id': wid,
                    'status': 'failed',
                    'request_digest': req_digest,
                    'error_code': err_code,
                }
                self._store.record_failed_turn(
                    turn_id=turn_id,
                    grant_id=gid,
                    tenant_id=c_tenant,
                    work_order_id=wid,
                    request_digest=req_digest,
                    error_code=err_code,
                    receipt_digest=_canonical_digest(fail_body),
                )
                reconciled_failed += 1

        return {
            'reconciled_completed': reconciled_completed,
            'reconciled_failed': reconciled_failed,
            'reconciled_total': reconciled_completed + reconciled_failed,
        }

    def reconcile_pending_turns(self) -> dict:
        """Recover any interrupted in-flight turns across independent BP01 and BP03R1 stores."""
        with self._lock, self._store_op_lock():
            return self._reconcile_pending_turns_locked()

    def export_audit_snapshot(self, *, caller_tenant_id: str) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-audit-tenant-mismatch')
        with self._lock, self._store_op_lock():
            self._reconcile_pending_turns_locked()
            stats = self._store.export_store_audit_stats()
            body = {
                'format': AGENT_AUDIT_SNAPSHOT_FORMAT,
                'tenant_id': self._tenant_id,
                'store_sha256s': stats['store_sha256s'],
                'grant_count': int(stats['grant_count']),
                'active_grant_count': int(stats['active_grant_count']),
                'completed_turn_count': int(stats['completed_turn_count']),
                'failed_turn_count': int(stats['failed_turn_count']),
                'total_tokens_used': int(stats['total_tokens_used']),
                'maturity': _honest_maturity(),
            }
            return dict(body, agent_audit_snapshot_digest=_canonical_digest(body))


def verify_agent_audit_snapshot(snapshot: dict) -> dict:
    """Offline fail-closed verification of a `GovernedAgentLlmRunner` audit snapshot."""
    _require(type(snapshot) is dict, 'agent-audit-shape')
    declared_digest = snapshot.get('agent_audit_snapshot_digest')
    _require(
        type(declared_digest) is str and _SHA256_RE.fullmatch(declared_digest) is not None,
        'agent-audit-digest-format',
    )
    body = {k: v for k, v in snapshot.items() if k != 'agent_audit_snapshot_digest'}
    _require(set(body.keys()) == _SNAPSHOT_BODY_KEYS, 'agent-audit-keys')
    _require(body['format'] == AGENT_AUDIT_SNAPSHOT_FORMAT, 'agent-audit-format')
    _validate_id(body['tenant_id'], 'tenant_id')

    stores = body['store_sha256s']
    _require(type(stores) is dict and set(stores.keys()) == set(_STORE_FILENAMES), 'agent-audit-stores')
    for fname, dig in stores.items():
        _require(type(dig) is str and _SHA256_RE.fullmatch(dig) is not None, f'agent-audit-store-digest:{fname}')

    for cnt_key in ('grant_count', 'active_grant_count', 'completed_turn_count', 'failed_turn_count', 'total_tokens_used'):
        val = body[cnt_key]
        _require(type(val) is int and val >= 0, f'agent-audit-{cnt_key}')
    _require(body['active_grant_count'] <= body['grant_count'], 'agent-audit-active-grant-overflow')

    expected_maturity = _honest_maturity()
    actual_maturity = body['maturity']
    _require(
        type(actual_maturity) is dict
        and set(actual_maturity.keys()) == set(expected_maturity.keys())
        and all(type(actual_maturity[k]) is type(v) and actual_maturity[k] == v for k, v in expected_maturity.items()),
        'agent-audit-maturity-violation',
    )

    expected_digest = _canonical_digest(body)
    _require(declared_digest == expected_digest, 'agent-audit-digest-tampered')
    return {
        'verified': True,
        'tenant_id': body['tenant_id'],
        'completed_turn_count': body['completed_turn_count'],
        'failed_turn_count': body['failed_turn_count'],
        'total_tokens_used': body['total_tokens_used'],
        'agent_audit_snapshot_digest': declared_digest,
    }
