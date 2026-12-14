"""Governed Agent LLM Execution Engine over 3 independent per-owner SQLite stores (CT677).

Connects `LlmProviderPort` through fail-closed pre-invocation governance and post-invocation
authoritative accounting with zero cross-owner joint SQLite transactions:
  1. `bp03_agent_grant.sqlite`      — BP03 grant lifecycle (`active` -> `revoked`), model allowlist, budget cap;
  2. `bp03r1_llm_usage_ledger.sqlite` — BP03R1 append-only technical token usage ledger;
  3. `bp01_agent_turn_log.sqlite`   — BP01 append-only turn execution & failure provenance log.

Pure Python 3.9+ standard library, zero unlocked third-party deps, zero test-module imports.
Honesty boundary: local AP00 governed Agent execution prototype; does NOT alter formal Gate status.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sqlite3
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


AGENT_AUDIT_SNAPSHOT_FORMAT = 'veronica-governed-agent-audit-snapshot-v1'
_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}$')
_STORE_FILENAMES = (
    'bp03_agent_grant.sqlite',
    'bp03r1_llm_usage_ledger.sqlite',
    'bp01_agent_turn_log.sqlite',
)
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


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return 'sha256:' + h.hexdigest()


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


def _open_owner_db(path: Path) -> sqlite3.Connection:
    if path.is_symlink():
        raise ValueError(f'agent-store-symlink-rejected:{path.name}')
    conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
    conn.execute('PRAGMA journal_mode = WAL')
    conn.execute('PRAGMA synchronous = FULL')
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


class GovernedAgentLlmRunner:
    """Per-tenant governed LLM execution runner over 3 independent per-owner SQLite stores."""

    def __init__(self, data_dir: Path, tenant_id: str, provider: LlmProviderPort) -> None:
        self._tenant_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(provider, LlmProviderPort):
            raise ValueError('agent-invalid-llm-provider')
        self._provider = provider
        self._lock = threading.RLock()

        base = Path(data_dir)
        if base.is_symlink():
            raise ValueError('agent-data-dir-symlink-rejected')
        base.mkdir(parents=True, exist_ok=True)
        self._dir = base.resolve(strict=True)

        self._grant_path = self._dir / _STORE_FILENAMES[0]
        self._usage_path = self._dir / _STORE_FILENAMES[1]
        self._turn_path = self._dir / _STORE_FILENAMES[2]

        opened = []
        try:
            self._grant_db = _open_owner_db(self._grant_path)
            opened.append(self._grant_db)
            self._usage_db = _open_owner_db(self._usage_path)
            opened.append(self._usage_db)
            self._turn_db = _open_owner_db(self._turn_path)
            opened.append(self._turn_db)
            self._init_schemas()
        except BaseException:
            for conn in opened:
                try:
                    conn.close()
                except Exception:
                    pass
            raise

    def _init_schemas(self) -> None:
        self._grant_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_grants (
                grant_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                allowed_models_json TEXT NOT NULL,
                budget_token_limit INTEGER NOT NULL,
                max_tokens_per_call INTEGER NOT NULL,
                state TEXT NOT NULL
            )
            """
        )
        self._usage_db.execute(
            """
            CREATE TABLE IF NOT EXISTS llm_usage_ledger (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                turn_id TEXT NOT NULL UNIQUE,
                grant_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                work_order_id TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                model TEXT NOT NULL,
                prompt_tokens INTEGER NOT NULL,
                completion_tokens INTEGER NOT NULL,
                total_tokens INTEGER NOT NULL,
                response_digest TEXT NOT NULL,
                entry_digest TEXT NOT NULL
            )
            """
        )
        self._turn_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_turn_log (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                turn_id TEXT NOT NULL UNIQUE,
                grant_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                work_order_id TEXT NOT NULL,
                status TEXT NOT NULL,
                request_digest TEXT NOT NULL,
                response_digest TEXT NOT NULL,
                usage_entry_digest TEXT NOT NULL,
                error_code TEXT NOT NULL,
                receipt_digest TEXT NOT NULL
            )
            """
        )

    def close(self) -> None:
        with self._lock:
            for conn in (self._grant_db, self._usage_db, self._turn_db):
                try:
                    conn.close()
                except Exception:
                    pass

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
        with self._lock:
            self._grant_db.execute('BEGIN IMMEDIATE')
            try:
                existing = self._grant_db.execute(
                    'SELECT grant_id FROM agent_grants WHERE grant_id = ?',
                    (gid,),
                ).fetchone()
                if existing is not None:
                    raise ValueError(f'agent-grant-already-exists:{gid}')
                self._grant_db.execute(
                    """
                    INSERT INTO agent_grants (
                        grant_id, tenant_id, principal_id, allowed_models_json,
                        budget_token_limit, max_tokens_per_call, state
                    ) VALUES (?, ?, ?, ?, ?, ?, 'active')
                    """,
                    (gid, self._tenant_id, pid, json.dumps(models), budget_token_limit, max_tokens_per_call),
                )
                self._grant_db.execute('COMMIT')
            except BaseException:
                self._grant_db.execute('ROLLBACK')
                raise
        return {
            'grant_id': gid,
            'tenant_id': self._tenant_id,
            'principal_id': pid,
            'allowed_models': models,
            'budget_token_limit': budget_token_limit,
            'max_tokens_per_call': max_tokens_per_call,
            'state': 'active',
        }

    def revoke_grant(self, *, grant_id: str, caller_tenant_id: str, caller_principal_id: str) -> dict:
        gid = _validate_id(grant_id, 'grant_id')
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        c_principal = _validate_id(caller_principal_id, 'principal_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        with self._lock:
            self._grant_db.execute('BEGIN IMMEDIATE')
            try:
                row = self._grant_db.execute(
                    'SELECT tenant_id, principal_id, state FROM agent_grants WHERE grant_id = ?',
                    (gid,),
                ).fetchone()
                if row is None:
                    raise ValueError(f'agent-grant-not-found:{gid}')
                if row[0] != c_tenant or row[1] != c_principal:
                    raise PermissionError('agent-grant-principal-mismatch')
                self._grant_db.execute("UPDATE agent_grants SET state = 'revoked' WHERE grant_id = ?", (gid,))
                self._grant_db.execute('COMMIT')
            except BaseException:
                self._grant_db.execute('ROLLBACK')
                raise
        return {'grant_id': gid, 'tenant_id': self._tenant_id, 'state': 'revoked'}

    def _used_tokens_for_grant(self, grant_id: str) -> int:
        row = self._usage_db.execute(
            'SELECT COALESCE(SUM(total_tokens), 0) FROM llm_usage_ledger WHERE grant_id = ?',
            (grant_id,),
        ).fetchone()
        return int(row[0]) if row is not None else 0

    def _next_turn_id(self, work_order_id: str) -> str:
        t_row = self._turn_db.execute('SELECT COALESCE(MAX(seq), 0) FROM agent_turn_log').fetchone()
        u_row = self._usage_db.execute('SELECT COALESCE(MAX(seq), 0) FROM llm_usage_ledger').fetchone()
        t_seq = int(t_row[0]) if t_row is not None else 0
        u_seq = int(u_row[0]) if u_row is not None else 0
        next_seq = max(t_seq, u_seq) + 1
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

        with self._lock:
            row = self._grant_db.execute(
                """
                SELECT tenant_id, principal_id, allowed_models_json,
                       budget_token_limit, max_tokens_per_call, state
                FROM agent_grants WHERE grant_id = ?
                """,
                (gid,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-grant-not-found:{gid}')
            g_tenant, g_principal, models_json, budget_limit, max_per_call, state = row
            if g_tenant != c_tenant or g_principal != c_principal:
                raise PermissionError('agent-grant-principal-mismatch')
            if state != 'active':
                raise PermissionError('agent-grant-revoked')
            allowed_models = set(json.loads(models_json))
            if request.model not in allowed_models:
                raise PermissionError(f'agent-model-not-allowed:{request.model}')
            if request.max_tokens > max_per_call:
                raise PermissionError('agent-max-tokens-exceeded')

            used_before = self._used_tokens_for_grant(gid)
            if used_before + request.max_tokens > budget_limit:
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

            try:
                res = self._provider.complete(request)
                if (
                    not isinstance(res, LlmCompletionResponse)
                    or not isinstance(res.usage, LlmUsageRecord)
                    or not isinstance(res.response_digest, str)
                    or _SHA256_RE.fullmatch(res.response_digest) is None
                ):
                    raise LlmProviderError('agent-invalid-provider-response')
            except LlmProviderError as exc:
                err_code = str(exc)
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
                self._turn_db.execute('BEGIN IMMEDIATE')
                try:
                    self._turn_db.execute(
                        """
                        INSERT INTO agent_turn_log (
                            turn_id, grant_id, tenant_id, work_order_id, status,
                            request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                        ) VALUES (?, ?, ?, ?, 'failed', ?, '', '', ?, ?)
                        """,
                        (turn_id, gid, c_tenant, wid, req_digest, err_code, fail_digest),
                    )
                    self._turn_db.execute('COMMIT')
                except BaseException:
                    self._turn_db.execute('ROLLBACK')
                    raise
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
            self._usage_db.execute('BEGIN IMMEDIATE')
            try:
                self._usage_db.execute(
                    """
                    INSERT INTO llm_usage_ledger (
                        turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                        prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        turn_id,
                        gid,
                        c_tenant,
                        wid,
                        res.provider_id,
                        res.model,
                        res.usage.prompt_tokens,
                        res.usage.completion_tokens,
                        res.usage.total_tokens,
                        res.response_digest,
                        usage_digest,
                    ),
                )
                self._usage_db.execute('COMMIT')
            except BaseException:
                self._usage_db.execute('ROLLBACK')
                raise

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
            self._turn_db.execute('BEGIN IMMEDIATE')
            try:
                self._turn_db.execute(
                    """
                    INSERT INTO agent_turn_log (
                        turn_id, grant_id, tenant_id, work_order_id, status,
                        request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                    ) VALUES (?, ?, ?, ?, 'completed', ?, ?, ?, '', ?)
                    """,
                    (turn_id, gid, c_tenant, wid, req_digest, res.response_digest, usage_digest, rcpt_digest),
                )
                self._turn_db.execute('COMMIT')
            except BaseException:
                self._turn_db.execute('ROLLBACK')
                raise

            used_after = used_before + res.usage.total_tokens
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
                'remaining_budget_tokens': max(0, budget_limit - used_after),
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

    def export_audit_snapshot(self, *, caller_tenant_id: str) -> dict:
        c_tenant = _validate_id(caller_tenant_id, 'tenant_id')
        if c_tenant != self._tenant_id:
            raise PermissionError('agent-audit-tenant-mismatch')
        with self._lock:
            for conn in (self._grant_db, self._usage_db, self._turn_db):
                conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')

            store_sha256s = {
                _STORE_FILENAMES[0]: _file_sha256(self._grant_path),
                _STORE_FILENAMES[1]: _file_sha256(self._usage_path),
                _STORE_FILENAMES[2]: _file_sha256(self._turn_path),
            }
            grant_count = int(self._grant_db.execute('SELECT COUNT(*) FROM agent_grants').fetchone()[0])
            active_grant_count = int(
                self._grant_db.execute("SELECT COUNT(*) FROM agent_grants WHERE state = 'active'").fetchone()[0]
            )
            completed_turn_count = int(
                self._turn_db.execute("SELECT COUNT(*) FROM agent_turn_log WHERE status = 'completed'").fetchone()[0]
            )
            failed_turn_count = int(
                self._turn_db.execute("SELECT COUNT(*) FROM agent_turn_log WHERE status = 'failed'").fetchone()[0]
            )
            total_tokens_used = int(
                self._usage_db.execute('SELECT COALESCE(SUM(total_tokens), 0) FROM llm_usage_ledger').fetchone()[0]
            )
            body = {
                'format': AGENT_AUDIT_SNAPSHOT_FORMAT,
                'tenant_id': self._tenant_id,
                'store_sha256s': store_sha256s,
                'grant_count': grant_count,
                'active_grant_count': active_grant_count,
                'completed_turn_count': completed_turn_count,
                'failed_turn_count': failed_turn_count,
                'total_tokens_used': total_tokens_used,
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
