"""Framework-free storage port and SQLite WAL adapter for GovernedAgentLlmRunner (CT690).

Isolates all database driver objects (`sqlite3.Connection`, future `asyncpg` / PostgreSQL
connections) behind the normalized `AgentStorePort` Protocol so `GovernedAgentLlmRunner`
can run identically on Option A2 (3 independent local SQLite WAL+FULL stores) or Option A3
(multi-host PostgreSQL) without changing domain governance or audit snapshot contracts.

Pure Python 3.9+ standard library, zero unlocked third-party dependencies.
Honesty boundary: storage portability refactoring does NOT alter formal Gate status.
"""

from __future__ import annotations

import contextlib
import functools
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from typing import Any, ContextManager, Dict, List, Optional, Protocol, runtime_checkable


AGENT_STORE_FILENAMES = (
    'bp03_agent_grant.sqlite',
    'bp03r1_llm_usage_ledger.sqlite',
    'bp01_agent_turn_log.sqlite',
)
AGENT_SESSION_STORE_FILENAME = 'bp01_agent_sessions.sqlite'


MAX_SESSION_TREE_DEPTH = 512
MAX_SESSION_TREE_ENTRIES = 2048


def compute_session_tombstone_digest(
    *,
    tenant_id: str,
    session_id: str,
    owner_principal_id: str,
    grant_id: str,
    erased_message_count: int,
    deleted_by_principal_id: str,
    deleted_reason: str,
) -> str:
    body = {
        'format': 'veronica-bp03r2-session-deletion-tombstone-v1',
        'tenant_id': tenant_id,
        'session_id': session_id,
        'owner_principal_id': owner_principal_id,
        'grant_id': grant_id,
        'erased_message_count': int(erased_message_count),
        'deleted_by_principal_id': deleted_by_principal_id,
        'deleted_reason': deleted_reason,
    }
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def compute_session_tombstone_v2_digest(
    *,
    tenant_id: str,
    session_id: str,
    owner_principal_id: str,
    grant_id: str,
    erased_message_count: int,
    erased_entry_count: int,
    deleted_by_principal_id: str,
    deleted_reason: str,
    last_version: int,
) -> str:
    body = {
        'format': 'veronica-bp03r2-session-tree-tombstone-v2',
        'tenant_id': tenant_id,
        'session_id': session_id,
        'owner_principal_id': owner_principal_id,
        'grant_id': grant_id,
        'erased_message_count': int(erased_message_count),
        'erased_entry_count': int(erased_entry_count),
        'deleted_by_principal_id': deleted_by_principal_id,
        'deleted_reason': deleted_reason,
        'last_version': int(last_version),
        'erasure_proof_version': 2,
    }
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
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


def _open_owner_db(path: Path) -> sqlite3.Connection:
    if path.is_symlink():
        raise ValueError(f'agent-store-symlink-rejected:{path.name}')
    conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
    conn.execute('PRAGMA busy_timeout = 30000')
    conn.execute('PRAGMA journal_mode = WAL')
    conn.execute('PRAGMA synchronous = FULL')
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('PRAGMA secure_delete = ON')
    return conn


def _with_lock(attr: str):
    def _decorator(fn):
        @functools.wraps(fn)
        def _wrapped(self, *args, **kwargs):
            with getattr(self, attr):
                return fn(self, *args, **kwargs)

        return _wrapped

    return _decorator


def _assert_wal_checkpoint_complete(conn: sqlite3.Connection, label: str) -> None:
    jm_row = conn.execute('PRAGMA journal_mode').fetchone()
    jm = str(jm_row[0]).lower() if jm_row else ''
    if jm != 'wal':
        raise RuntimeError(f'agent-store-wal-checkpoint-incomplete:{label}:journal_mode={jm}')
    sd_row = conn.execute('PRAGMA secure_delete').fetchone()
    if sd_row is None or int(sd_row[0]) != 1:
        raise RuntimeError(f'agent-store-wal-checkpoint-incomplete:{label}:secure_delete_off')
    row = conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
    if (
        row is None
        or len(row) != 3
        or int(row[0]) != 0
        or int(row[1]) < 0
        or int(row[2]) < 0
        or int(row[2]) < int(row[1])
    ):
        raise RuntimeError(f'agent-store-wal-checkpoint-incomplete:{label}')


@runtime_checkable
class AgentStorePort(Protocol):
    """Framework-free persistence port for BP03 grants, BP03R1 usage ledger, and BP01 turn log."""

    def issue_grant(
        self,
        *,
        grant_id: str,
        tenant_id: str,
        principal_id: str,
        allowed_models: List[str],
        budget_token_limit: int,
        max_tokens_per_call: int,
    ) -> None:
        ...

    def revoke_grant(
        self,
        *,
        grant_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        allow_tenant_admin_override: bool = False,
    ) -> None:
        ...

    def get_grant(self, grant_id: str) -> Optional[dict]:
        ...

    def list_grants(self, *, principal_id: str) -> List[dict]:
        ...

    def used_tokens_for_grant(self, grant_id: str) -> int:
        ...

    def next_turn_seq(self) -> int:
        ...

    def record_failed_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        error_code: str,
        receipt_digest: str,
    ) -> None:
        ...

    def record_usage_entry(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        provider_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        response_digest: str,
        entry_digest: str,
    ) -> None:
        ...

    def record_completed_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        response_digest: str,
        usage_entry_digest: str,
        receipt_digest: str,
    ) -> None:
        ...

    def export_store_audit_stats(self) -> dict:
        ...

    def close(self) -> None:
        ...


@runtime_checkable
class AgentTurnRecoveryPort(Protocol):
    """Optional crash-recovery extension protocol for durable pending turns & deterministic reconciliation."""

    def record_pending_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
    ) -> None:
        ...

    def list_pending_turns(self) -> List[dict]:
        ...

    def get_usage_entry(self, turn_id: str) -> Optional[dict]:
        ...

    def used_tokens_for_grant_up_to_turn(self, grant_id: str, turn_id: str) -> int:
        ...


@runtime_checkable
class AgentBudgetReservationPort(Protocol):
    """BP03R1 local-owner reservation, atomic settlement, and grant freeze port (AP00 runtime prototype)."""

    def set_grant_budget_frozen(self, *, grant_id: str, tenant_id: str, frozen: bool) -> None:
        ...

    def reserved_tokens_for_grant(self, grant_id: str) -> int:
        ...

    def get_budget_reservation(self, turn_id: str) -> Optional[dict]:
        ...

    def list_budget_reservations(
        self,
        *,
        grant_id: Optional[str] = None,
        state: Optional[str] = None,
    ) -> List[dict]:
        ...

    def reserve_budget_tokens(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        execution_id: str,
        reserved_tokens: int,
        budget_limit: int,
        owner_epoch: int = 1,
    ) -> dict:
        ...

    def commit_usage_and_settle_reservation(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        provider_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        response_digest: str,
        entry_digest: str,
        execution_id: Optional[str] = None,
        owner_epoch: Optional[int] = None,
        observed_usage: bool = True,
        allow_unresolved_reconcile: bool = False,
    ) -> dict:
        ...

    def transition_reservation_state(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        target_state: str,
        execution_id: Optional[str] = None,
        reason: str = '',
        observed_usage: bool = False,
    ) -> Optional[dict]:
        ...


@runtime_checkable
class AgentTurnExecutionFencePort(Protocol):
    """BP01 lease, owner-epoch fence, and dispatch CAS port."""

    def get_turn_record(self, turn_id: str) -> Optional[dict]:
        ...

    def authorize_turn_dispatch(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        lease_expires_at: float,
        now_ts: Optional[float] = None,
    ) -> dict:
        ...

    def renew_turn_lease(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        lease_expires_at: float,
        now_ts: Optional[float] = None,
    ) -> None:
        ...

    def release_turn_lease(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
    ) -> None:
        ...

    def reconcile_takeover_pending_turn(
        self,
        *,
        turn_id: str,
        expected_owner_epoch: int,
        takeover_owner_id: str,
        now_ts: Optional[float] = None,
    ) -> Optional[dict]:
        ...


@runtime_checkable
class AgentToolCallClaimPort(Protocol):
    """Atomic per-turn tool-call execution claim port preventing duplicate side-effect replay."""

    def claim_tool_call_execution(
        self,
        *,
        tenant_id: str,
        turn_id: str,
        tool_call_id: str,
        tool_name: str,
        args_digest: str,
        execution_id: str,
        session_id: str = '',
    ) -> dict:
        ...

    def complete_tool_call_execution(
        self,
        *,
        tenant_id: str,
        turn_id: str,
        tool_call_id: str,
        execution_id: str,
        status: str,
        result_json: str,
        error_code: str = '',
    ) -> None:
        ...


@runtime_checkable
class AgentSessionStorePort(Protocol):
    """Composable framework-free port for BP01 persistent multi-turn sessions & BP03R2 deletion."""

    def create_session(
        self,
        *,
        session_id: str,
        tenant_id: str,
        principal_id: str,
        grant_id: str,
        system_prompt: str,
    ) -> dict:
        ...

    def get_session(self, session_id: str) -> Optional[dict]:
        ...

    def list_sessions(self, *, principal_id: Optional[str] = None) -> List[dict]:
        ...

    def list_session_messages(self, session_id: str) -> List[dict]:
        ...

    def append_session_messages(
        self,
        *,
        session_id: str,
        tenant_id: str,
        messages: List[dict],
    ) -> int:
        ...

    def delete_session(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        ...


@runtime_checkable
class AgentSessionTreePort(Protocol):
    """BP01/BP03R2 branching session tree, CAS fencing, and full-tree erasure port."""

    def get_session_tree(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        include_reasoning: bool = False,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        ...

    def append_session_entries_cas(
        self,
        *,
        session_id: str,
        tenant_id: str,
        expected_version: int,
        expected_active_leaf_id: Optional[str],
        entries: List[dict],
        execution_id: Optional[str] = None,
    ) -> dict:
        ...

    def acquire_session_turn_slot(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        expected_version: int,
        expected_active_leaf_id: Optional[str],
        execution_id: str,
        lease_expires_at: float,
        allow_tenant_admin_override: bool = False,
    ) -> None:
        ...

    def verify_session_turn_slot(
        self,
        *,
        session_id: str,
        execution_id: str,
        expected_version: int,
    ) -> bool:
        ...

    def release_session_turn_slot(
        self,
        *,
        session_id: str,
        execution_id: str,
    ) -> None:
        ...

    def switch_session_leaf(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_entry_id: Optional[str],
        expected_version: Optional[int] = None,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        ...


@runtime_checkable
class AgentRunIntentPort(Protocol):
    """Durable cooperative run cancellation intent & ownership port across replicas."""

    def register_run_intent(
        self,
        *,
        run_id: str,
        tenant_id: str,
        principal_id: str,
        session_id: str = '',
        execution_id: str = '',
    ) -> dict:
        ...

    def request_run_cancellation(
        self,
        *,
        run_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str = 'user-cancelled',
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        ...

    def is_run_cancellation_requested(self, *, tenant_id: str, run_id: str) -> bool:
        ...

    def complete_run_intent(
        self,
        *,
        tenant_id: str,
        run_id: str,
        final_state: str,
        execution_id: Optional[str] = None,
        principal_id: Optional[str] = None,
    ) -> None:
        ...

    def cancel_active_session_runs(
        self,
        *,
        tenant_id: str,
        session_id: str,
        caller_principal_id: str,
        reason: str = 'session-deleted',
    ) -> int:
        ...


class SqliteAgentStoreBundle:
    """Option A2 pure-stdlib `AgentStorePort` + `AgentSessionStorePort` backed by 3 audited WAL+FULL SQLite stores plus an isolated 4th `bp01_agent_sessions.sqlite` store."""

    def __init__(self, data_dir: Path) -> None:
        base = Path(data_dir)
        if base.is_symlink():
            raise ValueError('agent-data-dir-symlink-rejected')
        base.mkdir(parents=True, exist_ok=True)
        self._dir = base.resolve(strict=True)

        self._grant_path = self._dir / AGENT_STORE_FILENAMES[0]
        self._usage_path = self._dir / AGENT_STORE_FILENAMES[1]
        self._turn_path = self._dir / AGENT_STORE_FILENAMES[2]
        self._session_path = self._dir / AGENT_SESSION_STORE_FILENAME
        self._grant_lock = threading.RLock()
        self._usage_lock = threading.RLock()
        self._turn_lock = threading.RLock()
        self._session_lock = threading.RLock()

        opened = []
        try:
            self._grant_db = _open_owner_db(self._grant_path)
            opened.append(self._grant_db)
            self._usage_db = _open_owner_db(self._usage_path)
            opened.append(self._usage_db)
            self._turn_db = _open_owner_db(self._turn_path)
            opened.append(self._turn_db)
            self._session_db = _open_owner_db(self._session_path)
            opened.append(self._session_db)
            self._init_schemas()
        except BaseException:
            for conn in opened:
                try:
                    conn.close()
                except Exception:
                    pass
            raise

    def _migrate_sqlite_columns(
        self,
        conn: sqlite3.Connection,
        table: str,
        column_defs: List[tuple],
        post_add_sql: Optional[List[str]] = None,
    ) -> None:
        cols = {str(r[1]) for r in conn.execute(f'PRAGMA table_info({table})').fetchall()}
        missing = [(col, ddl) for col, ddl in column_defs if col not in cols]
        if not missing:
            return
        conn.execute('BEGIN IMMEDIATE')
        try:
            cols = {str(r[1]) for r in conn.execute(f'PRAGMA table_info({table})').fetchall()}
            added_any = False
            for col, ddl in column_defs:
                if col not in cols:
                    conn.execute(f'ALTER TABLE {table} ADD COLUMN {col} {ddl}')
                    added_any = True
            if added_any and post_add_sql:
                for stmt in post_add_sql:
                    conn.execute(stmt)
            conn.execute('COMMIT')
        except sqlite3.OperationalError as exc:
            conn.execute('ROLLBACK')
            if 'duplicate column name' not in str(exc).lower():
                raise
        except BaseException:
            conn.execute('ROLLBACK')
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
                state TEXT NOT NULL,
                budget_frozen INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        self._migrate_sqlite_columns(
            self._grant_db,
            'agent_grants',
            [('budget_frozen', 'INTEGER NOT NULL DEFAULT 0')],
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
        self._migrate_sqlite_columns(self._usage_db, 'llm_usage_ledger', [('vision_charge', 'TEXT')])
        self._usage_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_budget_reservations (
                turn_id TEXT PRIMARY KEY,
                grant_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                execution_id TEXT NOT NULL,
                owner_epoch INTEGER NOT NULL DEFAULT 1,
                reserved_tokens INTEGER NOT NULL,
                state TEXT NOT NULL,
                observed_usage INTEGER NOT NULL DEFAULT 0,
                reason TEXT NOT NULL DEFAULT ''
            )
            """
        )
        self._migrate_sqlite_columns(
            self._usage_db,
            'agent_budget_reservations',
            [('owner_epoch', 'INTEGER NOT NULL DEFAULT 1')],
        )
        self._usage_db.execute(
            'CREATE INDEX IF NOT EXISTS idx_agent_budget_reservations_gs ON agent_budget_reservations (grant_id, state)'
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
                receipt_digest TEXT NOT NULL,
                execution_id TEXT NOT NULL DEFAULT '',
                owner_id TEXT NOT NULL DEFAULT '',
                owner_epoch INTEGER NOT NULL DEFAULT 1,
                dispatch_state TEXT NOT NULL DEFAULT 'not_dispatched',
                lease_expires_at REAL NOT NULL DEFAULT 0.0
            )
            """
        )
        self._migrate_sqlite_columns(
            self._turn_db,
            'agent_turn_log',
            [
                ('execution_id', "TEXT NOT NULL DEFAULT ''"),
                ('owner_id', "TEXT NOT NULL DEFAULT ''"),
                ('owner_epoch', 'INTEGER NOT NULL DEFAULT 1'),
                ('dispatch_state', "TEXT NOT NULL DEFAULT 'not_dispatched'"),
                ('lease_expires_at', 'REAL NOT NULL DEFAULT 0.0'),
            ],
            post_add_sql=[
                "UPDATE agent_turn_log SET dispatch_state = 'legacy_unknown' WHERE status = 'pending'"
            ],
        )
        self._turn_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_turn_seq (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                next_seq INTEGER NOT NULL
            )
            """
        )
        self._turn_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_tool_call_claims (
                tenant_id TEXT NOT NULL,
                turn_id TEXT NOT NULL,
                tool_call_id TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                args_digest TEXT NOT NULL,
                execution_id TEXT NOT NULL,
                session_id TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL,
                result_json TEXT NOT NULL DEFAULT '',
                error_code TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (tenant_id, turn_id, tool_call_id)
            )
            """
        )
        self._migrate_sqlite_columns(
            self._turn_db,
            'agent_tool_call_claims',
            [('session_id', "TEXT NOT NULL DEFAULT ''")],
        )
        self._turn_db.execute(
            'CREATE INDEX IF NOT EXISTS idx_agent_tool_claims_ts ON agent_tool_call_claims (tenant_id, session_id)'
        )
        self._session_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_sessions (
                session_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                grant_id TEXT NOT NULL,
                state TEXT NOT NULL,
                system_prompt TEXT NOT NULL,
                erased_message_count INTEGER NOT NULL DEFAULT 0,
                deleted_entry_count INTEGER NOT NULL DEFAULT 0,
                deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                deleted_reason TEXT NOT NULL DEFAULT '',
                tombstone_digest TEXT NOT NULL DEFAULT '',
                erasure_checkpoint_verified INTEGER NOT NULL DEFAULT 0,
                erasure_proof_version INTEGER NOT NULL DEFAULT 0,
                active_leaf_id TEXT,
                version INTEGER NOT NULL DEFAULT 1,
                deletion_state TEXT NOT NULL DEFAULT 'active',
                active_turn_exec_id TEXT NOT NULL DEFAULT '',
                active_turn_lease_until REAL NOT NULL DEFAULT 0.0
            )
            """
        )
        cols = {str(r[1]) for r in self._session_db.execute('PRAGMA table_info(agent_sessions)').fetchall()}
        needed_session_cols = {
            'erasure_checkpoint_verified',
            'erasure_proof_version',
            'active_leaf_id',
            'version',
            'deletion_state',
            'deleted_entry_count',
            'active_turn_exec_id',
            'active_turn_lease_until',
        }
        if not needed_session_cols.issubset(cols):
            self._session_db.execute('BEGIN IMMEDIATE')
            try:
                cols = {str(r[1]) for r in self._session_db.execute('PRAGMA table_info(agent_sessions)').fetchall()}
                if 'erasure_checkpoint_verified' not in cols:
                    self._session_db.execute(
                        'ALTER TABLE agent_sessions ADD COLUMN erasure_checkpoint_verified INTEGER NOT NULL DEFAULT 0'
                    )
                if 'erasure_proof_version' not in cols:
                    self._session_db.execute(
                        'ALTER TABLE agent_sessions ADD COLUMN erasure_proof_version INTEGER NOT NULL DEFAULT 0'
                    )
                    self._session_db.execute(
                        "UPDATE agent_sessions SET erasure_checkpoint_verified = 0 WHERE state = 'deleted' AND erasure_proof_version < 1"
                    )
                if 'active_leaf_id' not in cols:
                    self._session_db.execute('ALTER TABLE agent_sessions ADD COLUMN active_leaf_id TEXT')
                if 'version' not in cols:
                    self._session_db.execute('ALTER TABLE agent_sessions ADD COLUMN version INTEGER NOT NULL DEFAULT 1')
                if 'deletion_state' not in cols:
                    self._session_db.execute(
                        "ALTER TABLE agent_sessions ADD COLUMN deletion_state TEXT NOT NULL DEFAULT 'active'"
                    )
                    self._session_db.execute(
                        "UPDATE agent_sessions SET deletion_state = 'deleted' WHERE state = 'deleted'"
                    )
                if 'deleted_entry_count' not in cols:
                    self._session_db.execute(
                        'ALTER TABLE agent_sessions ADD COLUMN deleted_entry_count INTEGER NOT NULL DEFAULT 0'
                    )
                if 'active_turn_exec_id' not in cols:
                    self._session_db.execute(
                        "ALTER TABLE agent_sessions ADD COLUMN active_turn_exec_id TEXT NOT NULL DEFAULT ''"
                    )
                if 'active_turn_lease_until' not in cols:
                    self._session_db.execute(
                        'ALTER TABLE agent_sessions ADD COLUMN active_turn_lease_until REAL NOT NULL DEFAULT 0.0'
                    )
                self._session_db.execute('COMMIT')
            except sqlite3.OperationalError as exc:
                self._session_db.execute('ROLLBACK')
                if 'duplicate column name' not in str(exc).lower():
                    raise
            except BaseException:
                self._session_db.execute('ROLLBACK')
                raise
        self._session_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_session_cleanup_outbox (
                outbox_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                session_id TEXT NOT NULL UNIQUE,
                tombstone_digest TEXT NOT NULL,
                deletion_version INTEGER NOT NULL,
                required_scopes_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                next_retry_at REAL NOT NULL DEFAULT 0,
                claim_owner TEXT NOT NULL DEFAULT '',
                claim_epoch INTEGER NOT NULL DEFAULT 0,
                claim_expires_at REAL NOT NULL DEFAULT 0,
                last_error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        self._session_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_session_messages (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tool_call_id TEXT NOT NULL DEFAULT '',
                tool_calls_json TEXT NOT NULL DEFAULT '[]'
            )
            """
        )
        self._session_db.execute(
            'CREATE INDEX IF NOT EXISTS idx_agent_session_messages_sid_seq ON agent_session_messages (session_id, seq)'
        )
        self._session_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_session_entries (
                entry_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                parent_entry_id TEXT,
                entry_kind TEXT NOT NULL DEFAULT 'message',
                turn_id TEXT NOT NULL DEFAULT '',
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tool_call_id TEXT NOT NULL DEFAULT '',
                tool_calls_json TEXT NOT NULL DEFAULT '[]',
                reasoning_content TEXT NOT NULL DEFAULT '',
                model TEXT NOT NULL DEFAULT '',
                created_seq INTEGER NOT NULL
            )
            """
        )
        self._migrate_sqlite_columns(
            self._session_db,
            'agent_session_entries',
            [('model', "TEXT NOT NULL DEFAULT ''")],
        )
        self._session_db.execute(
            'CREATE INDEX IF NOT EXISTS idx_agent_session_entries_sid_seq ON agent_session_entries (session_id, created_seq)'
        )
        self._session_db.execute(
            'CREATE INDEX IF NOT EXISTS idx_agent_session_entries_sid_parent ON agent_session_entries (session_id, parent_entry_id)'
        )
        self._turn_db.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_run_intents (
                tenant_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                session_id TEXT NOT NULL DEFAULT '',
                execution_id TEXT NOT NULL DEFAULT '',
                state TEXT NOT NULL,
                cancel_requested INTEGER NOT NULL DEFAULT 0,
                cancel_reason TEXT NOT NULL DEFAULT '',
                cancelled_by_principal_id TEXT NOT NULL DEFAULT '',
                requested_at REAL NOT NULL DEFAULT 0.0,
                PRIMARY KEY (tenant_id, run_id)
            )
            """
        )
        self._migrate_sqlite_columns(
            self._turn_db,
            'agent_run_intents',
            [('execution_id', "TEXT NOT NULL DEFAULT ''")],
        )
        self._migrate_legacy_sessions_to_tree()

    @_with_lock('_grant_lock')
    def issue_grant(
        self,
        *,
        grant_id: str,
        tenant_id: str,
        principal_id: str,
        allowed_models: List[str],
        budget_token_limit: int,
        max_tokens_per_call: int,
    ) -> None:
        self._grant_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._grant_db.execute(
                'SELECT grant_id FROM agent_grants WHERE grant_id = ?',
                (grant_id,),
            ).fetchone()
            if existing is not None:
                raise ValueError(f'agent-grant-already-exists:{grant_id}')
            self._grant_db.execute(
                """
                INSERT INTO agent_grants (
                    grant_id, tenant_id, principal_id, allowed_models_json,
                    budget_token_limit, max_tokens_per_call, state
                ) VALUES (?, ?, ?, ?, ?, ?, 'active')
                """,
                (
                    grant_id,
                    tenant_id,
                    principal_id,
                    json.dumps(allowed_models),
                    budget_token_limit,
                    max_tokens_per_call,
                ),
            )
            self._grant_db.execute('COMMIT')
        except BaseException:
            self._grant_db.execute('ROLLBACK')
            raise

    @_with_lock('_grant_lock')
    def revoke_grant(
        self,
        *,
        grant_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        allow_tenant_admin_override: bool = False,
    ) -> None:
        self._grant_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._grant_db.execute(
                'SELECT tenant_id, principal_id, state FROM agent_grants WHERE grant_id = ?',
                (grant_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-grant-not-found:{grant_id}')
            if row[0] != caller_tenant_id:
                raise PermissionError('agent-grant-tenant-mismatch')
            if not allow_tenant_admin_override and row[1] != caller_principal_id:
                raise PermissionError('agent-grant-principal-mismatch')
            self._grant_db.execute("UPDATE agent_grants SET state = 'revoked' WHERE grant_id = ?", (grant_id,))
            self._grant_db.execute('COMMIT')
        except BaseException:
            self._grant_db.execute('ROLLBACK')
            raise

    @_with_lock('_grant_lock')
    def get_grant(self, grant_id: str) -> Optional[dict]:
        row = self._grant_db.execute(
            """
            SELECT tenant_id, principal_id, allowed_models_json,
                   budget_token_limit, max_tokens_per_call, state, budget_frozen
            FROM agent_grants WHERE grant_id = ?
            """,
            (grant_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            'tenant_id': row[0],
            'principal_id': row[1],
            'allowed_models': list(json.loads(row[2])),
            'budget_token_limit': int(row[3]),
            'max_tokens_per_call': int(row[4]),
            'state': row[5],
            'budget_frozen': bool(row[6]),
        }

    @_with_lock('_grant_lock')
    def list_grants(self, *, principal_id: str) -> List[dict]:
        rows = self._grant_db.execute(
            """
            SELECT grant_id, tenant_id, principal_id, allowed_models_json,
                   budget_token_limit, max_tokens_per_call, state, budget_frozen
            FROM agent_grants
            WHERE principal_id = ?
            ORDER BY grant_id ASC
            """,
            (principal_id,),
        ).fetchall()
        return [
            {
                'grant_id': r[0],
                'tenant_id': r[1],
                'principal_id': r[2],
                'allowed_models': list(json.loads(r[3])),
                'budget_token_limit': int(r[4]),
                'max_tokens_per_call': int(r[5]),
                'state': r[6],
                'budget_frozen': bool(r[7]),
            }
            for r in rows
        ]

    @_with_lock('_grant_lock')
    def set_grant_budget_frozen(self, *, grant_id: str, tenant_id: str, frozen: bool) -> None:
        self._grant_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._grant_db.execute(
                'SELECT tenant_id FROM agent_grants WHERE grant_id = ?',
                (grant_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-grant-not-found:{grant_id}')
            if row[0] != tenant_id:
                raise PermissionError('agent-grant-tenant-mismatch')
            self._grant_db.execute(
                'UPDATE agent_grants SET budget_frozen = ? WHERE grant_id = ?',
                (1 if frozen else 0, grant_id),
            )
            self._grant_db.execute('COMMIT')
        except BaseException:
            self._grant_db.execute('ROLLBACK')
            raise

    @_with_lock('_usage_lock')
    def used_tokens_for_grant(self, grant_id: str) -> int:
        row = self._usage_db.execute(
            'SELECT COALESCE(SUM(total_tokens), 0) FROM llm_usage_ledger WHERE grant_id = ?',
            (grant_id,),
        ).fetchone()
        return int(row[0]) if row is not None else 0

    @_with_lock('_usage_lock')
    def used_tokens_for_grant_up_to_turn(self, grant_id: str, turn_id: str) -> int:
        seq_row = self._usage_db.execute(
            'SELECT seq FROM llm_usage_ledger WHERE grant_id = ? AND turn_id = ?',
            (grant_id, turn_id),
        ).fetchone()
        if seq_row is None:
            return self.used_tokens_for_grant(grant_id)
        row = self._usage_db.execute(
            'SELECT COALESCE(SUM(total_tokens), 0) FROM llm_usage_ledger WHERE grant_id = ? AND seq <= ?',
            (grant_id, int(seq_row[0])),
        ).fetchone()
        return int(row[0]) if row is not None else 0

    def next_turn_seq(self) -> int:
        with self._usage_lock:
            u_row = self._usage_db.execute('SELECT COALESCE(MAX(seq), 0) FROM llm_usage_ledger').fetchone()
            u_seq = int(u_row[0]) if u_row is not None else 0
        with self._turn_lock:
            self._turn_db.execute('BEGIN IMMEDIATE')
            try:
                t_row = self._turn_db.execute('SELECT COALESCE(MAX(seq), 0) FROM agent_turn_log').fetchone()
                t_seq = int(t_row[0]) if t_row is not None else 0
                s_row = self._turn_db.execute('SELECT next_seq FROM agent_turn_seq WHERE id = 1').fetchone()
                floor_seq = max(t_seq, u_seq) + 1
                allocated = max(floor_seq, int(s_row[0])) if s_row is not None else floor_seq
                self._turn_db.execute(
                    'INSERT OR REPLACE INTO agent_turn_seq (id, next_seq) VALUES (1, ?)',
                    (allocated + 1,),
                )
                self._turn_db.execute('COMMIT')
                return allocated
            except BaseException:
                self._turn_db.execute('ROLLBACK')
                raise

    @_with_lock('_turn_lock')
    def record_pending_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        execution_id: str = '',
        owner_id: str = '',
        owner_epoch: int = 1,
        lease_expires_at: float = 0.0,
        dispatch_state: str = 'not_dispatched',
    ) -> None:
        if dispatch_state not in ('not_dispatched', 'dispatched', 'legacy_unknown'):
            raise ValueError(f'agent-invalid-dispatch-state:{dispatch_state}')
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT status, request_digest, execution_id, owner_epoch FROM agent_turn_log WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if (
                    existing[0] == 'pending'
                    and existing[1] == request_digest
                    and existing[2] == execution_id
                    and int(existing[3]) == int(owner_epoch)
                ):
                    self._turn_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-turn-already-exists:{turn_id}')
            self._turn_db.execute(
                """
                INSERT INTO agent_turn_log (
                    turn_id, grant_id, tenant_id, work_order_id, status,
                    request_digest, response_digest, usage_entry_digest, error_code, receipt_digest,
                    execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                ) VALUES (?, ?, ?, ?, 'pending', ?, '', '', '', '', ?, ?, ?, ?, ?)
                """,
                (
                    turn_id,
                    grant_id,
                    tenant_id,
                    work_order_id,
                    request_digest,
                    execution_id,
                    owner_id,
                    int(owner_epoch),
                    dispatch_state,
                    float(lease_expires_at),
                ),
            )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @staticmethod
    def _turn_row_to_dict(r: tuple) -> dict:
        return {
            'turn_id': r[0],
            'grant_id': r[1],
            'tenant_id': r[2],
            'work_order_id': r[3],
            'status': r[4],
            'request_digest': r[5],
            'response_digest': r[6],
            'usage_entry_digest': r[7],
            'error_code': r[8],
            'receipt_digest': r[9],
            'execution_id': r[10],
            'owner_id': r[11],
            'owner_epoch': int(r[12]),
            'dispatch_state': r[13],
            'lease_expires_at': float(r[14]),
        }

    @_with_lock('_turn_lock')
    def get_turn_record(self, turn_id: str) -> Optional[dict]:
        row = self._turn_db.execute(
            """
            SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                   response_digest, usage_entry_digest, error_code, receipt_digest,
                   execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
            FROM agent_turn_log
            WHERE turn_id = ?
            """,
            (turn_id,),
        ).fetchone()
        if row is None:
            return None
        return self._turn_row_to_dict(row)

    @_with_lock('_turn_lock')
    def list_pending_turns(self) -> List[dict]:
        rows = self._turn_db.execute(
            """
            SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                   response_digest, usage_entry_digest, error_code, receipt_digest,
                   execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
            FROM agent_turn_log
            WHERE status = 'pending'
            ORDER BY seq ASC
            """
        ).fetchall()
        return [self._turn_row_to_dict(r) for r in rows]

    @_with_lock('_turn_lock')
    def authorize_turn_dispatch(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        lease_expires_at: float,
        now_ts: Optional[float] = None,
    ) -> dict:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._turn_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                       response_digest, usage_entry_digest, error_code, receipt_digest,
                       execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                FROM agent_turn_log
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            now_val = float(time.time() if now_ts is None else now_ts)
            if (
                row is None
                or row[4] != 'pending'
                or row[10] != execution_id
                or int(row[12]) != int(owner_epoch)
                or float(row[14] or 0.0) <= now_val
            ):
                raise ValueError('agent-execution-fenced')
            if row[13] == 'dispatched':
                self._turn_db.execute('COMMIT')
                return self._turn_row_to_dict(row)
            if row[13] != 'not_dispatched':
                raise ValueError('agent-execution-fenced')
            cur = self._turn_db.execute(
                """
                UPDATE agent_turn_log
                SET dispatch_state = 'dispatched',
                    lease_expires_at = ?
                WHERE turn_id = ? AND status = 'pending' AND dispatch_state = 'not_dispatched'
                  AND execution_id = ? AND owner_epoch = ? AND lease_expires_at > ?
                """,
                (float(lease_expires_at), turn_id, execution_id, int(owner_epoch), now_val),
            )
            if cur.rowcount != 1:
                raise ValueError('agent-execution-fenced')
            updated = self._turn_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                       response_digest, usage_entry_digest, error_code, receipt_digest,
                       execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                FROM agent_turn_log
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            self._turn_db.execute('COMMIT')
            return self._turn_row_to_dict(updated)
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def renew_turn_lease(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        lease_expires_at: float,
        now_ts: Optional[float] = None,
    ) -> None:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            now_val = float(time.time() if now_ts is None else now_ts)
            cur = self._turn_db.execute(
                """
                UPDATE agent_turn_log
                SET lease_expires_at = ?
                WHERE turn_id = ? AND status = 'pending'
                  AND dispatch_state IN ('not_dispatched', 'dispatched')
                  AND execution_id = ? AND owner_epoch = ? AND lease_expires_at > ?
                """,
                (float(lease_expires_at), turn_id, execution_id, int(owner_epoch), now_val),
            )
            if cur.rowcount != 1:
                raise ValueError('agent-execution-fenced')
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def release_turn_lease(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
    ) -> None:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            self._turn_db.execute(
                """
                UPDATE agent_turn_log
                SET lease_expires_at = 0.0
                WHERE turn_id = ? AND status = 'pending' AND execution_id = ? AND owner_epoch = ?
                """,
                (turn_id, execution_id, int(owner_epoch)),
            )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def reconcile_takeover_pending_turn(
        self,
        *,
        turn_id: str,
        expected_owner_epoch: int,
        takeover_owner_id: str,
        now_ts: Optional[float] = None,
    ) -> Optional[dict]:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            now_val = float(time.time() if now_ts is None else now_ts)
            row = self._turn_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                       response_digest, usage_entry_digest, error_code, receipt_digest,
                       execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                FROM agent_turn_log
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            if row is None or row[4] != 'pending':
                self._turn_db.execute('COMMIT')
                return None
            lease_exp = float(row[14])
            if lease_exp > 0.0 and lease_exp > now_val:
                out = self._turn_row_to_dict(row)
                out['taken_over'] = False
                out['reason'] = 'active-lease'
                self._turn_db.execute('COMMIT')
                return out
            if int(row[12]) != int(expected_owner_epoch):
                out = self._turn_row_to_dict(row)
                out['taken_over'] = False
                out['reason'] = 'epoch-changed'
                self._turn_db.execute('COMMIT')
                return out
            new_epoch = int(row[12]) + 1
            cur = self._turn_db.execute(
                """
                UPDATE agent_turn_log
                SET owner_epoch = ?, owner_id = ?, lease_expires_at = 0.0
                WHERE turn_id = ? AND status = 'pending' AND owner_epoch = ?
                """,
                (new_epoch, takeover_owner_id, turn_id, int(expected_owner_epoch)),
            )
            if cur.rowcount != 1:
                self._turn_db.execute('COMMIT')
                return {'taken_over': False, 'reason': 'epoch-changed', 'turn_id': turn_id}
            updated = self._turn_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                       response_digest, usage_entry_digest, error_code, receipt_digest,
                       execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                FROM agent_turn_log
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            self._turn_db.execute('COMMIT')
            out = self._turn_row_to_dict(updated)
            out['taken_over'] = True
            return out
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_usage_lock')
    def get_usage_entry(self, turn_id: str) -> Optional[dict]:
        row = self._usage_db.execute(
            """
            SELECT turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                   prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest, vision_charge
            FROM llm_usage_ledger
            WHERE turn_id = ?
            """,
            (turn_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            'turn_id': row[0],
            'grant_id': row[1],
            'tenant_id': row[2],
            'work_order_id': row[3],
            'provider_id': row[4],
            'model': row[5],
            'prompt_tokens': int(row[6]),
            'completion_tokens': int(row[7]),
            'total_tokens': int(row[8]),
            'response_digest': row[9],
            'entry_digest': row[10],
            **({'vision_charge': json.loads(row[11])} if row[11] else {}),
        }

    @_with_lock('_turn_lock')
    def record_failed_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        error_code: str,
        receipt_digest: str,
        expected_execution_id: Optional[str] = None,
        expected_owner_epoch: Optional[int] = None,
        terminal_status: str = 'failed',
    ) -> None:
        if terminal_status not in ('failed', 'cancelled'):
            raise ValueError(f'agent-invalid-terminal-status:{terminal_status}')
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT status, receipt_digest, execution_id, owner_epoch FROM agent_turn_log WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] == terminal_status and existing[1] == receipt_digest:
                    self._turn_db.execute('COMMIT')
                    return
                if existing[0] == 'pending':
                    if expected_execution_id is not None and existing[2] != expected_execution_id:
                        raise ValueError('agent-execution-fenced')
                    if expected_owner_epoch is not None and int(existing[3]) != int(expected_owner_epoch):
                        raise ValueError('agent-execution-fenced')
                    cur = self._turn_db.execute(
                        """
                        UPDATE agent_turn_log
                        SET status = ?,
                            response_digest = '',
                            usage_entry_digest = '',
                            error_code = ?,
                            receipt_digest = ?,
                            lease_expires_at = 0.0
                        WHERE turn_id = ? AND status = 'pending'
                        """,
                        (terminal_status, error_code, receipt_digest, turn_id),
                    )
                    if cur.rowcount != 1:
                        raise ValueError('agent-execution-fenced')
                    self._turn_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-turn-already-finalized:{turn_id}')
            if expected_execution_id is not None or expected_owner_epoch is not None:
                raise ValueError('agent-execution-fenced')
            self._turn_db.execute(
                """
                INSERT INTO agent_turn_log (
                    turn_id, grant_id, tenant_id, work_order_id, status,
                    request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                ) VALUES (?, ?, ?, ?, ?, ?, '', '', ?, ?)
                """,
                (turn_id, grant_id, tenant_id, work_order_id, terminal_status, request_digest, error_code, receipt_digest),
            )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_usage_lock')
    def record_usage_entry(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        provider_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        response_digest: str,
        entry_digest: str,
    ) -> None:
        self._usage_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._usage_db.execute(
                'SELECT entry_digest FROM llm_usage_ledger WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] == entry_digest:
                    self._usage_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-usage-turn-id-conflict:{turn_id}')
            self._usage_db.execute(
                """
                INSERT INTO llm_usage_ledger (
                    turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                    prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    turn_id,
                    grant_id,
                    tenant_id,
                    work_order_id,
                    provider_id,
                    model,
                    prompt_tokens,
                    completion_tokens,
                    total_tokens,
                    response_digest,
                    entry_digest,
                ),
            )
            self._usage_db.execute('COMMIT')
        except BaseException:
            self._usage_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def record_completed_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        response_digest: str,
        usage_entry_digest: str,
        receipt_digest: str,
        expected_execution_id: Optional[str] = None,
        expected_owner_epoch: Optional[int] = None,
    ) -> None:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT status, receipt_digest, execution_id, owner_epoch FROM agent_turn_log WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] == 'completed' and existing[1] == receipt_digest:
                    self._turn_db.execute('COMMIT')
                    return
                if existing[0] == 'pending':
                    if expected_execution_id is not None and existing[2] != expected_execution_id:
                        raise ValueError('agent-execution-fenced')
                    if expected_owner_epoch is not None and int(existing[3]) != int(expected_owner_epoch):
                        raise ValueError('agent-execution-fenced')
                    cur = self._turn_db.execute(
                        """
                        UPDATE agent_turn_log
                        SET status = 'completed',
                            response_digest = ?,
                            usage_entry_digest = ?,
                            error_code = '',
                            receipt_digest = ?,
                            lease_expires_at = 0.0
                        WHERE turn_id = ? AND status = 'pending'
                        """,
                        (response_digest, usage_entry_digest, receipt_digest, turn_id),
                    )
                    if cur.rowcount != 1:
                        raise ValueError('agent-execution-fenced')
                    self._turn_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-turn-already-finalized:{turn_id}')
            if expected_execution_id is not None or expected_owner_epoch is not None:
                raise ValueError('agent-execution-fenced')
            self._turn_db.execute(
                """
                INSERT INTO agent_turn_log (
                    turn_id, grant_id, tenant_id, work_order_id, status,
                    request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                ) VALUES (?, ?, ?, ?, 'completed', ?, ?, ?, '', ?)
                """,
                (
                    turn_id,
                    grant_id,
                    tenant_id,
                    work_order_id,
                    request_digest,
                    response_digest,
                    usage_entry_digest,
                    receipt_digest,
                ),
            )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @staticmethod
    def _reservation_row_to_dict(row: tuple) -> dict:
        return {
            'turn_id': row[0],
            'grant_id': row[1],
            'tenant_id': row[2],
            'execution_id': row[3],
            'reserved_tokens': int(row[4]),
            'state': row[5],
            'observed_usage': bool(row[6]),
            'reason': row[7],
            'owner_epoch': int(row[8]) if len(row) > 8 else 1,
        }

    @_with_lock('_usage_lock')
    def reserved_tokens_for_grant(self, grant_id: str) -> int:
        row = self._usage_db.execute(
            "SELECT COALESCE(SUM(reserved_tokens), 0) FROM agent_budget_reservations WHERE grant_id = ? AND state IN ('active', 'unresolved')",
            (grant_id,),
        ).fetchone()
        return int(row[0]) if row is not None else 0

    @_with_lock('_usage_lock')
    def get_budget_reservation(self, turn_id: str) -> Optional[dict]:
        row = self._usage_db.execute(
            """
            SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
            FROM agent_budget_reservations
            WHERE turn_id = ?
            """,
            (turn_id,),
        ).fetchone()
        return self._reservation_row_to_dict(row) if row is not None else None

    @_with_lock('_usage_lock')
    def list_budget_reservations(
        self,
        *,
        grant_id: Optional[str] = None,
        state: Optional[str] = None,
    ) -> List[dict]:
        clauses: List[str] = []
        params: List[object] = []
        if grant_id is not None:
            clauses.append('grant_id = ?')
            params.append(grant_id)
        if state is not None:
            clauses.append('state = ?')
            params.append(state)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ''
        rows = self._usage_db.execute(
            f"""
            SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
            FROM agent_budget_reservations
            {where_sql}
            ORDER BY turn_id ASC
            """,
            tuple(params),
        ).fetchall()
        return [self._reservation_row_to_dict(r) for r in rows]

    @_with_lock('_usage_lock')
    def reserve_budget_tokens(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        execution_id: str,
        reserved_tokens: int,
        budget_limit: int,
        owner_epoch: int = 1,
    ) -> dict:
        if isinstance(reserved_tokens, bool) or not isinstance(reserved_tokens, int) or reserved_tokens < 0:
            raise ValueError('agent-invalid-reserved-tokens')
        if isinstance(budget_limit, bool) or not isinstance(budget_limit, int) or budget_limit < 0:
            raise ValueError('agent-invalid-budget-limit')
        self._usage_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._usage_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                FROM agent_budget_reservations
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if (
                    existing[1] == grant_id
                    and existing[2] == tenant_id
                    and existing[3] == execution_id
                    and int(existing[4]) == reserved_tokens
                    and int(existing[8]) == int(owner_epoch)
                    and existing[5] == 'active'
                ):
                    self._usage_db.execute('COMMIT')
                    return self._reservation_row_to_dict(existing)
                raise ValueError(f'agent-budget-reservation-conflict:{turn_id}')
            used_row = self._usage_db.execute(
                'SELECT COALESCE(SUM(total_tokens), 0) FROM llm_usage_ledger WHERE grant_id = ?',
                (grant_id,),
            ).fetchone()
            res_row = self._usage_db.execute(
                "SELECT COALESCE(SUM(reserved_tokens), 0) FROM agent_budget_reservations WHERE grant_id = ? AND state IN ('active', 'unresolved')",
                (grant_id,),
            ).fetchone()
            used = int(used_row[0]) if used_row is not None else 0
            reserved = int(res_row[0]) if res_row is not None else 0
            if used + reserved + reserved_tokens > budget_limit:
                raise ValueError('agent-budget-exceeded')
            self._usage_db.execute(
                """
                INSERT INTO agent_budget_reservations (
                    turn_id, grant_id, tenant_id, execution_id, owner_epoch, reserved_tokens, state, observed_usage, reason
                ) VALUES (?, ?, ?, ?, ?, ?, 'active', 0, '')
                """,
                (turn_id, grant_id, tenant_id, execution_id, int(owner_epoch), reserved_tokens),
            )
            self._usage_db.execute('COMMIT')
            return {
                'turn_id': turn_id,
                'grant_id': grant_id,
                'tenant_id': tenant_id,
                'execution_id': execution_id,
                'owner_epoch': int(owner_epoch),
                'reserved_tokens': reserved_tokens,
                'state': 'active',
                'observed_usage': False,
                'reason': '',
                'used_tokens_before': used,
                'reserved_tokens_before': reserved,
            }
        except BaseException:
            self._usage_db.execute('ROLLBACK')
            raise

    @_with_lock('_usage_lock')
    def commit_usage_and_settle_reservation(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        provider_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        response_digest: str,
        entry_digest: str,
        execution_id: Optional[str] = None,
        owner_epoch: Optional[int] = None,
        vision_charge: Optional[dict] = None,
        observed_usage: bool = True,
        allow_unresolved_reconcile: bool = False,
    ) -> dict:
        self._usage_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._usage_db.execute(
                'SELECT entry_digest FROM llm_usage_ledger WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            res = self._usage_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                FROM agent_budget_reservations
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] != entry_digest:
                    raise ValueError(f'agent-usage-turn-id-conflict:{turn_id}')
                if res is not None and res[5] in ('active', 'unresolved'):
                    if res[1] != grant_id or res[2] != tenant_id:
                        self._usage_db.execute(
                            "UPDATE agent_budget_reservations SET state = 'unresolved', reason = 'reservation-identity-mismatch' WHERE turn_id = ?",
                            (turn_id,),
                        )
                        self._usage_db.execute('COMMIT')
                        raise ValueError(f'agent-budget-reservation-conflict:{turn_id}')
                    if res[5] == 'unresolved':
                        if not allow_unresolved_reconcile:
                            raise ValueError('agent-execution-fenced')
                        if res[3] and (execution_id is None or res[3] != execution_id):
                            raise ValueError('agent-execution-fenced')
                        if owner_epoch is None or int(res[8]) != int(owner_epoch):
                            raise ValueError('agent-execution-fenced')
                    elif res[5] == 'active':
                        if execution_id is not None and res[3] != execution_id:
                            raise ValueError('agent-execution-fenced')
                        if owner_epoch is not None and int(res[8]) != int(owner_epoch):
                            raise ValueError('agent-execution-fenced')
                    self._usage_db.execute(
                        "UPDATE agent_budget_reservations SET state = 'settled', observed_usage = ?, reason = 'settled' WHERE turn_id = ?",
                        (1 if observed_usage else 0, turn_id),
                    )
                self._usage_db.execute('COMMIT')
                return {'turn_id': turn_id, 'state': 'settled', 'idempotent': True}
            if res is not None:
                if res[1] != grant_id or res[2] != tenant_id:
                    self._usage_db.execute(
                        "UPDATE agent_budget_reservations SET state = 'unresolved', reason = 'reservation-identity-mismatch' WHERE turn_id = ?",
                        (turn_id,),
                    )
                    self._usage_db.execute('COMMIT')
                    raise ValueError(f'agent-budget-reservation-conflict:{turn_id}')
                if res[5] == 'released':
                    raise ValueError(f'agent-budget-reservation-already-released:{turn_id}')
                if res[5] == 'unresolved':
                    if not allow_unresolved_reconcile:
                        raise ValueError('agent-execution-fenced')
                    if res[3] and (execution_id is None or res[3] != execution_id):
                        raise ValueError('agent-execution-fenced')
                    if owner_epoch is None or int(res[8]) != int(owner_epoch):
                        raise ValueError('agent-execution-fenced')
                elif res[5] == 'active':
                    if execution_id is not None and res[3] != execution_id:
                        raise ValueError('agent-execution-fenced')
                    if owner_epoch is not None and int(res[8]) != int(owner_epoch):
                        raise ValueError('agent-execution-fenced')
            self._usage_db.execute(
                """
                INSERT INTO llm_usage_ledger (
                    turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                    prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest, vision_charge
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    turn_id,
                    grant_id,
                    tenant_id,
                    work_order_id,
                    provider_id,
                    model,
                    prompt_tokens,
                    completion_tokens,
                    total_tokens,
                    response_digest,
                    entry_digest,
                    json.dumps(vision_charge, sort_keys=True) if vision_charge else None,
                ),
            )
            if res is not None and res[5] in ('active', 'unresolved'):
                self._usage_db.execute(
                    "UPDATE agent_budget_reservations SET state = 'settled', observed_usage = ?, reason = 'settled' WHERE turn_id = ?",
                    (1 if observed_usage else 0, turn_id),
                )
            self._usage_db.execute('COMMIT')
            return {'turn_id': turn_id, 'state': 'settled', 'idempotent': False}
        except BaseException:
            self._usage_db.execute('ROLLBACK')
            raise

    @_with_lock('_usage_lock')
    def transition_reservation_state(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        target_state: str,
        execution_id: Optional[str] = None,
        reason: str = '',
        observed_usage: bool = False,
    ) -> Optional[dict]:
        if target_state not in ('released', 'unresolved'):
            raise ValueError(f'agent-budget-invalid-target-state:{target_state}')
        self._usage_db.execute('BEGIN IMMEDIATE')
        try:
            res = self._usage_db.execute(
                """
                SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                FROM agent_budget_reservations
                WHERE turn_id = ?
                """,
                (turn_id,),
            ).fetchone()
            if res is None:
                self._usage_db.execute('COMMIT')
                return None
            if res[1] != grant_id or res[2] != tenant_id:
                self._usage_db.execute(
                    "UPDATE agent_budget_reservations SET state = 'unresolved', reason = 'reservation-identity-mismatch' WHERE turn_id = ?",
                    (turn_id,),
                )
                row = self._usage_db.execute(
                    'SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch FROM agent_budget_reservations WHERE turn_id = ?',
                    (turn_id,),
                ).fetchone()
                self._usage_db.execute('COMMIT')
                return self._reservation_row_to_dict(row)
            ledger = self._usage_db.execute(
                'SELECT turn_id FROM llm_usage_ledger WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if ledger is not None:
                if res[5] in ('active', 'unresolved'):
                    self._usage_db.execute(
                        "UPDATE agent_budget_reservations SET state = 'settled', observed_usage = 1, reason = 'settled-from-ledger' WHERE turn_id = ?",
                        (turn_id,),
                    )
                row = self._usage_db.execute(
                    'SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch FROM agent_budget_reservations WHERE turn_id = ?',
                    (turn_id,),
                ).fetchone()
                self._usage_db.execute('COMMIT')
                return self._reservation_row_to_dict(row)
            if res[5] == target_state:
                if observed_usage and not bool(res[6]):
                    self._usage_db.execute(
                        'UPDATE agent_budget_reservations SET observed_usage = 1 WHERE turn_id = ?',
                        (turn_id,),
                    )
                row = self._usage_db.execute(
                    'SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch FROM agent_budget_reservations WHERE turn_id = ?',
                    (turn_id,),
                ).fetchone()
                self._usage_db.execute('COMMIT')
                return self._reservation_row_to_dict(row)
            if target_state == 'released':
                if res[5] != 'active':
                    raise ValueError(f'agent-budget-invalid-transition:{res[5]}->released')
                if execution_id is not None and res[3] != execution_id:
                    raise ValueError('agent-execution-fenced')
            else:
                if res[5] in ('settled', 'released'):
                    raise ValueError(f'agent-budget-invalid-transition:{res[5]}->unresolved')
            self._usage_db.execute(
                'UPDATE agent_budget_reservations SET state = ?, observed_usage = ?, reason = ? WHERE turn_id = ?',
                (target_state, 1 if (observed_usage or bool(res[6])) else 0, reason or res[7], turn_id),
            )
            row = self._usage_db.execute(
                'SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch FROM agent_budget_reservations WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            self._usage_db.execute('COMMIT')
            return self._reservation_row_to_dict(row)
        except BaseException:
            self._usage_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def claim_tool_call_execution(
        self,
        *,
        tenant_id: str,
        turn_id: str,
        tool_call_id: str,
        tool_name: str,
        args_digest: str,
        execution_id: str,
        session_id: str = '',
    ) -> dict:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._turn_db.execute(
                """
                SELECT tool_name, args_digest, execution_id, status, result_json, error_code
                FROM agent_tool_call_claims
                WHERE tenant_id = ? AND turn_id = ? AND tool_call_id = ?
                """,
                (tenant_id, turn_id, tool_call_id),
            ).fetchone()
            if row is not None:
                same_call = (row[0] == tool_name and row[1] == args_digest)
                status = row[3] if same_call else 'conflict'
                self._turn_db.execute('COMMIT')
                return {
                    'claimed': False,
                    'status': status,
                    'execution_id': row[2],
                    'result_json': row[4] if row[4] else None,
                    'error_code': row[5] if row[5] else None,
                }
            self._turn_db.execute(
                """
                INSERT INTO agent_tool_call_claims (
                    tenant_id, turn_id, tool_call_id, tool_name, args_digest, execution_id, session_id, status, result_json, error_code
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'claimed', '', '')
                """,
                (tenant_id, turn_id, tool_call_id, tool_name, args_digest, execution_id, str(session_id or '')),
            )
            self._turn_db.execute('COMMIT')
            return {
                'claimed': True,
                'status': 'claimed',
                'execution_id': execution_id,
                'result_json': None,
                'error_code': None,
            }
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def complete_tool_call_execution(
        self,
        *,
        tenant_id: str,
        turn_id: str,
        tool_call_id: str,
        execution_id: str,
        status: str,
        result_json: str,
        error_code: str = '',
    ) -> None:
        if status not in ('completed', 'failed', 'cancelled'):
            raise ValueError(f'agent-invalid-tool-claim-status:{status}')
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            cur = self._turn_db.execute(
                """
                UPDATE agent_tool_call_claims
                SET status = ?, result_json = ?, error_code = ?
                WHERE tenant_id = ? AND turn_id = ? AND tool_call_id = ? AND execution_id = ?
                """,
                (status, result_json, error_code, tenant_id, turn_id, tool_call_id, execution_id),
            )
            if cur.rowcount != 1:
                raise ValueError('agent-tool-claim-fenced')
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_grant_lock')
    @_with_lock('_usage_lock')
    @_with_lock('_turn_lock')
    def export_store_audit_stats(self) -> dict:
        conns = (
            (self._grant_db, AGENT_STORE_FILENAMES[0]),
            (self._usage_db, AGENT_STORE_FILENAMES[1]),
            (self._turn_db, AGENT_STORE_FILENAMES[2]),
        )
        for conn, name in conns:
            _assert_wal_checkpoint_complete(conn, name)

        # Hold read transactions across file hashing and SQL aggregation so each store's
        # digest and aggregate counts reflect a consistent snapshot, and verify `-wal`
        # remained empty before and after hashing.
        store_paths = (
            (self._grant_path, AGENT_STORE_FILENAMES[0]),
            (self._usage_path, AGENT_STORE_FILENAMES[1]),
            (self._turn_path, AGENT_STORE_FILENAMES[2]),
        )
        started: List[sqlite3.Connection] = []
        try:
            for conn, _ in conns:
                conn.execute('BEGIN DEFERRED')
                started.append(conn)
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
            for p, name in store_paths:
                wal_p = Path(str(p) + '-wal')
                if wal_p.exists() and wal_p.stat().st_size != 0:
                    raise RuntimeError(f'agent-store-wal-checkpoint-incomplete:{name}')
            store_sha256s = {
                AGENT_STORE_FILENAMES[0]: _file_sha256(self._grant_path),
                AGENT_STORE_FILENAMES[1]: _file_sha256(self._usage_path),
                AGENT_STORE_FILENAMES[2]: _file_sha256(self._turn_path),
            }
            for p, name in store_paths:
                wal_p = Path(str(p) + '-wal')
                if wal_p.exists() and wal_p.stat().st_size != 0:
                    raise RuntimeError(f'agent-store-wal-checkpoint-incomplete:{name}')
        finally:
            for conn in started:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
        return {
            'store_sha256s': store_sha256s,
            'grant_count': grant_count,
            'active_grant_count': active_grant_count,
            'completed_turn_count': completed_turn_count,
            'failed_turn_count': failed_turn_count,
            'total_tokens_used': total_tokens_used,
        }

    @_with_lock('_turn_lock')
    def register_run_intent(
        self,
        *,
        run_id: str,
        tenant_id: str,
        principal_id: str,
        session_id: str = '',
        execution_id: str = '',
    ) -> dict:
        now_ts = float(time.time())
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT principal_id, session_id, state, cancel_requested, execution_id FROM agent_run_intents WHERE tenant_id = ? AND run_id = ?',
                (tenant_id, run_id),
            ).fetchone()
            if existing is not None:
                if existing[0] != principal_id:
                    raise PermissionError('agent-run-principal-mismatch')
                if existing[1] != session_id:
                    raise ValueError('agent-run-session-mismatch')
                if existing[2] != 'running' or (execution_id and existing[4] and existing[4] != execution_id):
                    raise ValueError('agent-run-id-conflict')
                self._turn_db.execute('COMMIT')
                return {
                    'tenant_id': tenant_id,
                    'run_id': run_id,
                    'principal_id': existing[0],
                    'session_id': existing[1],
                    'state': existing[2],
                    'cancel_requested': bool(existing[3]),
                }
            self._turn_db.execute(
                """
                INSERT INTO agent_run_intents (
                    tenant_id, run_id, principal_id, session_id, execution_id, state, cancel_requested, requested_at
                ) VALUES (?, ?, ?, ?, ?, 'running', 0, ?)
                """,
                (tenant_id, run_id, principal_id, session_id, execution_id, now_ts),
            )
            self._turn_db.execute('COMMIT')
            return {
                'tenant_id': tenant_id,
                'run_id': run_id,
                'principal_id': principal_id,
                'session_id': session_id,
                'state': 'running',
                'cancel_requested': False,
            }
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def request_run_cancellation(
        self,
        *,
        run_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str = 'user-cancelled',
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._turn_db.execute(
                """
                SELECT principal_id, session_id, state, cancel_requested, cancel_reason, cancelled_by_principal_id
                FROM agent_run_intents WHERE tenant_id = ? AND run_id = ?
                """,
                (caller_tenant_id, run_id),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-run-not-found:{run_id}')
            if not allow_tenant_admin_override and row[0] != caller_principal_id:
                raise PermissionError('agent-run-principal-mismatch')
            if row[2] in ('completed', 'failed', 'cancelled') and int(row[3]) == 0 and row[2] != 'running':
                self._turn_db.execute('COMMIT')
                return {
                    'tenant_id': caller_tenant_id,
                    'run_id': run_id,
                    'principal_id': row[0],
                    'session_id': row[1],
                    'state': row[2],
                    'cancel_requested': False,
                }
            self._turn_db.execute(
                """
                UPDATE agent_run_intents
                SET cancel_requested = 1, cancel_reason = ?, cancelled_by_principal_id = ?
                WHERE tenant_id = ? AND run_id = ?
                """,
                (reason, caller_principal_id, caller_tenant_id, run_id),
            )
            self._turn_db.execute('COMMIT')
            return {
                'tenant_id': caller_tenant_id,
                'run_id': run_id,
                'principal_id': row[0],
                'session_id': row[1],
                'state': row[2],
                'cancel_requested': True,
                'cancel_reason': reason,
                'cancelled_by_principal_id': caller_principal_id,
            }
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def is_run_cancellation_requested(self, *, tenant_id: str, run_id: str) -> bool:
        row = self._turn_db.execute(
            'SELECT cancel_requested FROM agent_run_intents WHERE tenant_id = ? AND run_id = ?',
            (tenant_id, run_id),
        ).fetchone()
        return bool(row is not None and int(row[0]) == 1)

    @_with_lock('_turn_lock')
    def complete_run_intent(
        self,
        *,
        tenant_id: str,
        run_id: str,
        final_state: str,
        execution_id: Optional[str] = None,
        principal_id: Optional[str] = None,
    ) -> None:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            if principal_id is not None and execution_id is not None:
                self._turn_db.execute(
                    """
                    UPDATE agent_run_intents SET state = ?
                    WHERE tenant_id = ? AND run_id = ? AND state = 'running'
                      AND principal_id = ? AND (execution_id = '' OR execution_id = ?)
                    """,
                    (final_state, tenant_id, run_id, principal_id, execution_id),
                )
            elif principal_id is not None:
                self._turn_db.execute(
                    "UPDATE agent_run_intents SET state = ? WHERE tenant_id = ? AND run_id = ? AND state = 'running' AND principal_id = ?",
                    (final_state, tenant_id, run_id, principal_id),
                )
            else:
                self._turn_db.execute(
                    "UPDATE agent_run_intents SET state = ? WHERE tenant_id = ? AND run_id = ? AND state = 'running'",
                    (final_state, tenant_id, run_id),
                )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_turn_lock')
    def _purge_turn_db_session_artifacts(
        self,
        *,
        tenant_id: str,
        session_id: str,
        caller_principal_id: str,
        reason: str,
        turn_ids: Tuple[str, ...],
    ) -> None:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            self._turn_db.execute(
                """
                UPDATE agent_run_intents
                SET cancel_requested = 1, cancel_reason = ?, cancelled_by_principal_id = ?
                WHERE tenant_id = ? AND session_id = ? AND state = 'running'
                """,
                (reason, caller_principal_id, tenant_id, session_id),
            )
            self._turn_db.execute(
                'DELETE FROM agent_tool_call_claims WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            )
            for tid in turn_ids:
                if tid:
                    self._turn_db.execute(
                        'DELETE FROM agent_tool_call_claims WHERE tenant_id = ? AND turn_id = ?',
                        (tenant_id, tid),
                    )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise
        _assert_wal_checkpoint_complete(self._turn_db, AGENT_STORE_FILENAMES[2])

    @_with_lock('_turn_lock')
    def _has_remaining_session_tool_claims(self, *, tenant_id: str, session_id: str) -> bool:
        row = self._turn_db.execute(
            'SELECT COUNT(*) FROM agent_tool_call_claims WHERE tenant_id = ? AND session_id = ?',
            (tenant_id, session_id),
        ).fetchone()
        return bool(row is not None and int(row[0]) > 0)

    @_with_lock('_turn_lock')
    def cancel_active_session_runs(
        self,
        *,
        tenant_id: str,
        session_id: str,
        caller_principal_id: str,
        reason: str = 'session-deleted',
    ) -> int:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            cur = self._turn_db.execute(
                """
                UPDATE agent_run_intents
                SET cancel_requested = 1, cancel_reason = ?, cancelled_by_principal_id = ?
                WHERE tenant_id = ? AND session_id = ? AND state = 'running'
                """,
                (reason, caller_principal_id, tenant_id, session_id),
            )
            cnt = int(cur.rowcount or 0)
            self._turn_db.execute('COMMIT')
            return cnt
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def _migrate_legacy_sessions_to_tree(self) -> None:
        """Idempotently migrate active linear sessions into tree entries without ever reviving deleted/orphan data."""
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            sess_rows = self._session_db.execute(
                'SELECT session_id, tenant_id, state, deletion_state, system_prompt, active_leaf_id FROM agent_sessions'
            ).fetchall()
            for sid, tid, st, dst, sys_prompt, leaf in sess_rows:
                if st != 'active' or dst != 'active':
                    if st == 'deleted' and dst != 'deleted':
                        self._session_db.execute(
                            "UPDATE agent_sessions SET deletion_state = 'deleted', active_leaf_id = NULL WHERE session_id = ?",
                            (sid,),
                        )
                    rem_m = int(
                        self._session_db.execute(
                            'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                            (sid,),
                        ).fetchone()[0]
                    )
                    rem_e = int(
                        self._session_db.execute(
                            'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                            (sid,),
                        ).fetchone()[0]
                    )
                    if rem_m > 0 or rem_e > 0 or (sys_prompt or '') != '' or leaf is not None:
                        self._session_db.execute('DELETE FROM agent_session_messages WHERE session_id = ?', (sid,))
                        self._session_db.execute('DELETE FROM agent_session_entries WHERE session_id = ?', (sid,))
                        if st == 'deleted':
                            self._session_db.execute(
                                'UPDATE agent_sessions SET system_prompt = ?, active_leaf_id = NULL, erasure_checkpoint_verified = 0 WHERE session_id = ?',
                                ('', sid),
                            )
                        else:
                            self._session_db.execute(
                                'UPDATE agent_sessions SET system_prompt = ?, active_leaf_id = NULL WHERE session_id = ?',
                                ('', sid),
                            )
                    continue
                existing_cnt = int(
                    self._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                        (sid,),
                    ).fetchone()[0]
                )
                if existing_cnt == 0:
                    msgs = self._session_db.execute(
                        """
                        SELECT seq, role, content, tool_call_id, tool_calls_json
                        FROM agent_session_messages
                        WHERE session_id = ?
                        ORDER BY seq ASC
                        """,
                        (sid,),
                    ).fetchall()
                    if msgs:
                        prev_id: Optional[str] = None
                        for idx, (m_seq, role, content, tcid, tcs_json) in enumerate(msgs, start=1):
                            eid = f'{sid}:legacy:{int(m_seq)}'
                            self._session_db.execute(
                                """
                                INSERT OR IGNORE INTO agent_session_entries (
                                    entry_id, session_id, tenant_id, parent_entry_id, entry_kind,
                                    turn_id, role, content, tool_call_id, tool_calls_json,
                                    reasoning_content, created_seq
                                ) VALUES (?, ?, ?, ?, 'message', '', ?, ?, ?, ?, '', ?)
                                """,
                                (eid, sid, tid, prev_id, role, content, tcid, tcs_json, idx),
                            )
                            prev_id = eid
                        if leaf is None and prev_id is not None:
                            self._session_db.execute(
                                'UPDATE agent_sessions SET active_leaf_id = ? WHERE session_id = ? AND active_leaf_id IS NULL',
                                (prev_id, sid),
                            )
            self._session_db.execute(
                """
                DELETE FROM agent_session_messages
                WHERE session_id NOT IN (SELECT session_id FROM agent_sessions WHERE state = 'active' AND deletion_state = 'active')
                """
            )
            self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @staticmethod
    def _validate_unclosed_tool_calls_at_path(path_entries: List[dict]) -> None:
        if not path_entries:
            return
        pending_call_ids: Optional[set] = None
        for entry in path_entries:
            role = entry['role']
            if pending_call_ids is not None:
                if role != 'tool':
                    raise ValueError('agent-session-incomplete-tool-call-branch')
                tcid = str(entry.get('tool_call_id') or '').strip()
                if not tcid or tcid not in pending_call_ids:
                    raise ValueError('agent-session-incomplete-tool-call-branch')
                pending_call_ids.remove(tcid)
                if not pending_call_ids:
                    pending_call_ids = None
                continue
            if role == 'assistant' and entry.get('tool_calls'):
                pending_call_ids = {
                    str(tc['call_id']).strip()
                    for tc in entry['tool_calls']
                    if isinstance(tc, dict) and str(tc.get('call_id') or '').strip()
                }
                if not pending_call_ids:
                    raise ValueError('agent-session-incomplete-tool-call-branch')
            elif role == 'tool':
                raise ValueError('agent-session-incomplete-tool-call-branch')
        if pending_call_ids:
            raise ValueError('agent-session-incomplete-tool-call-branch')

    def _reconstruct_sqlite_active_path(
        self,
        session_id: str,
        active_leaf_id: Optional[str],
        *,
        include_reasoning: bool = False,
    ) -> List[dict]:
        if active_leaf_id is None:
            return []
        rows = self._session_db.execute(
            """
            SELECT entry_id, session_id, tenant_id, parent_entry_id, entry_kind, turn_id,
                   role, content, tool_call_id, tool_calls_json, reasoning_content, model, created_seq
            FROM agent_session_entries
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchall()
        by_id = {}
        for r in rows:
            item = {
                'entry_id': r[0],
                'session_id': r[1],
                'tenant_id': r[2],
                'parent_entry_id': r[3],
                'entry_kind': r[4],
                'turn_id': r[5],
                'role': r[6],
                'content': r[7],
                'tool_call_id': r[8],
                'tool_calls': list(json.loads(r[9])),
                'model': r[11],
                'seq': int(r[12]),
                'created_seq': int(r[12]),
            }
            if include_reasoning:
                item['reasoning_content'] = r[10]
            by_id[r[0]] = item
        path: List[dict] = []
        seen: set = set()
        curr: Optional[str] = active_leaf_id
        while curr is not None:
            if curr in seen:
                raise ValueError('agent-session-tree-cycle-detected')
            seen.add(curr)
            node = by_id.get(curr)
            if node is None:
                raise ValueError('agent-session-broken-leaf-pointer')
            path.append(node)
            if len(path) > MAX_SESSION_TREE_DEPTH:
                raise ValueError('agent-session-tree-depth-exceeded')
            curr = node['parent_entry_id']
        path.reverse()
        return path

    @_with_lock('_session_lock')
    def create_session(
        self,
        *,
        session_id: str,
        tenant_id: str,
        principal_id: str,
        grant_id: str,
        system_prompt: str,
    ) -> dict:
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._session_db.execute(
                'SELECT session_id FROM agent_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if existing is not None:
                raise ValueError(f'agent-session-already-exists:{session_id}')
            self._session_db.execute(
                """
                INSERT INTO agent_sessions (
                    session_id, tenant_id, principal_id, grant_id, state,
                    system_prompt, erased_message_count, deleted_by_principal_id,
                    deleted_reason, tombstone_digest, erasure_checkpoint_verified,
                    erasure_proof_version, active_leaf_id, version, deletion_state
                ) VALUES (?, ?, ?, ?, 'active', ?, 0, '', '', '', 0, 0, NULL, 1, 'active')
                """,
                (session_id, tenant_id, principal_id, grant_id, system_prompt),
            )
            self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise
        return {
            'session_id': session_id,
            'tenant_id': tenant_id,
            'principal_id': principal_id,
            'grant_id': grant_id,
            'state': 'active',
            'deletion_state': 'active',
            'version': 1,
            'active_leaf_id': None,
            'system_prompt': system_prompt,
            'message_count': 0,
            'erased_message_count': 0,
            'deleted_by_principal_id': '',
            'deleted_reason': '',
            'tombstone_digest': '',
        }

    @_with_lock('_session_lock')
    def get_session(self, session_id: str) -> Optional[dict]:
        row = self._session_db.execute(
            """
            SELECT session_id, tenant_id, principal_id, grant_id, state,
                   system_prompt, erased_message_count, deleted_by_principal_id,
                   deleted_reason, tombstone_digest, erasure_checkpoint_verified,
                   erasure_proof_version, active_leaf_id, version, deletion_state
            FROM agent_sessions WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()
        if row is None:
            return None
        is_active = (row[4] == 'active' and row[14] == 'active')
        if is_active:
            has_entries = int(
                self._session_db.execute(
                    'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                    (session_id,),
                ).fetchone()[0]
            )
            if has_entries > 0:
                msg_count = len(self._reconstruct_sqlite_active_path(session_id, row[12]))
            else:
                cnt_row = self._session_db.execute(
                    'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                    (session_id,),
                ).fetchone()
                msg_count = int(cnt_row[0]) if cnt_row is not None else 0
        else:
            msg_count = 0
        res = {
            'session_id': row[0],
            'tenant_id': row[1],
            'principal_id': row[2],
            'grant_id': row[3],
            'state': row[4],
            'deletion_state': row[14],
            'version': int(row[13]),
            'active_leaf_id': row[12] if is_active else None,
            'system_prompt': row[5] if is_active else '',
            'message_count': msg_count,
            'erased_message_count': int(row[6]),
            'deleted_by_principal_id': row[7],
            'deleted_reason': row[8],
            'tombstone_digest': row[9],
        }
        if row[4] == 'deleted' or row[14] == 'deleting':
            verified = (row[4] == 'deleted' and row[14] == 'deleted' and int(row[10]) == 1 and int(row[11]) >= 1)
            res['erasure_guarantee'] = (
                'sqlite-secure-delete-and-wal-checkpoint'
                if verified
                else 'sqlite-logical-delete-checkpoint-pending'
            )
        return res

    @_with_lock('_session_lock')
    def list_sessions(self, *, principal_id: Optional[str] = None) -> List[dict]:
        if principal_id is not None:
            rows = self._session_db.execute(
                'SELECT session_id FROM agent_sessions WHERE principal_id = ? ORDER BY session_id ASC',
                (principal_id,),
            ).fetchall()
        else:
            rows = self._session_db.execute(
                'SELECT session_id FROM agent_sessions ORDER BY session_id ASC'
            ).fetchall()
        out = []
        for (sid,) in rows:
            item = self.get_session(sid)
            if item is not None:
                # Never expose plaintext system_prompt in tenant metadata listings (parity with PostgreSQL).
                item.pop('system_prompt', None)
                out.append(item)
        return out

    @_with_lock('_session_lock')
    def list_session_messages(self, session_id: str, *, include_reasoning: bool = False) -> List[dict]:
        s_row = self._session_db.execute(
            'SELECT state, deletion_state, active_leaf_id FROM agent_sessions WHERE session_id = ?',
            (session_id,),
        ).fetchone()
        if s_row is None or s_row[0] != 'active' or s_row[1] != 'active':
            return []
        has_entries = int(
            self._session_db.execute(
                'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                (session_id,),
            ).fetchone()[0]
        )
        if has_entries > 0 or s_row[2] is not None:
            return self._reconstruct_sqlite_active_path(session_id, s_row[2], include_reasoning=include_reasoning)
        rows = self._session_db.execute(
            """
            SELECT seq, role, content, tool_call_id, tool_calls_json
            FROM agent_session_messages
            WHERE session_id = ?
            ORDER BY seq ASC
            """,
            (session_id,),
        ).fetchall()
        return [
            {
                'seq': int(r[0]),
                'role': r[1],
                'content': r[2],
                'tool_call_id': r[3],
                'tool_calls': list(json.loads(r[4])),
            }
            for r in rows
        ]

    @_with_lock('_session_lock')
    def get_session_tree(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        include_reasoning: bool = False,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        row = self._session_db.execute(
            """
            SELECT tenant_id, principal_id, grant_id, state, deletion_state, active_leaf_id,
                   version, erased_message_count, deleted_by_principal_id, deleted_reason,
                   tombstone_digest, erasure_checkpoint_verified, erasure_proof_version
            FROM agent_sessions WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f'agent-session-not-found:{session_id}')
        if row[0] != caller_tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        if not allow_tenant_admin_override and row[1] != caller_principal_id:
            raise PermissionError('agent-session-principal-mismatch')
        if row[3] != 'active' or row[4] != 'active':
            verified = (row[3] == 'deleted' and row[4] == 'deleted' and int(row[11]) == 1 and int(row[12]) >= 1)
            return {
                'session_id': session_id,
                'tenant_id': row[0],
                'principal_id': row[1],
                'grant_id': row[2],
                'state': row[3],
                'deletion_state': row[4],
                'version': int(row[6]),
                'active_leaf_id': None,
                'entries': [],
                'active_path': [],
                'erased_message_count': int(row[7]),
                'tombstone_digest': row[10],
                'erasure_guarantee': (
                    'sqlite-secure-delete-and-wal-checkpoint'
                    if verified
                    else 'sqlite-logical-delete-checkpoint-pending'
                ),
            }
        # Non-owner metadata override (tenant_admin / auditor) MUST NOT expose plaintext conversation entries.
        if row[1] != caller_principal_id:
            return {
                'session_id': session_id,
                'tenant_id': row[0],
                'principal_id': row[1],
                'grant_id': row[2],
                'state': row[3],
                'deletion_state': row[4],
                'version': int(row[6]),
                'active_leaf_id': row[5],
                'entries': [],
                'active_path': [],
            }
        rows = self._session_db.execute(
            """
            SELECT entry_id, session_id, tenant_id, parent_entry_id, entry_kind, turn_id,
                   role, content, tool_call_id, tool_calls_json, reasoning_content, model, created_seq
            FROM agent_session_entries
            WHERE session_id = ?
            ORDER BY created_seq ASC, entry_id ASC
            """,
            (session_id,),
        ).fetchall()
        entries: List[dict] = []
        for r in rows:
            item = {
                'entry_id': r[0],
                'session_id': r[1],
                'tenant_id': r[2],
                'parent_entry_id': r[3],
                'entry_kind': r[4],
                'turn_id': r[5],
                'role': r[6],
                'content': r[7],
                'tool_call_id': r[8],
                'tool_calls': list(json.loads(r[9])),
                'model': r[11],
                'created_seq': int(r[12]),
            }
            if include_reasoning:
                item['reasoning_content'] = r[10]
            entries.append(item)
        active_path = self._reconstruct_sqlite_active_path(
            session_id,
            row[5],
            include_reasoning=include_reasoning,
        )
        return {
            'session_id': session_id,
            'tenant_id': row[0],
            'principal_id': row[1],
            'grant_id': row[2],
            'state': row[3],
            'deletion_state': row[4],
            'version': int(row[6]),
            'active_leaf_id': row[5],
            'entries': entries,
            'active_path': active_path,
        }

    def _append_session_entries_locked(
        self,
        *,
        session_id: str,
        tenant_id: str,
        expected_version: Optional[int],
        expected_active_leaf_id: Optional[str],
        use_cas: bool,
        entries: List[dict],
        execution_id: Optional[str] = None,
    ) -> dict:
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            if execution_id is not None and (not isinstance(execution_id, str) or not execution_id.strip()):
                raise ValueError('agent-invalid-execution-id')
            now_val = float(time.time())
            row = self._session_db.execute(
                """
                SELECT tenant_id, state, deletion_state, version, active_leaf_id,
                       active_turn_exec_id, active_turn_lease_until
                FROM agent_sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-session-not-found:{session_id}')
            if row[0] != tenant_id:
                raise PermissionError('agent-session-tenant-mismatch')
            if row[1] != 'active' or row[2] != 'active':
                raise PermissionError('agent-session-deleted')
            current_version = int(row[3])
            current_leaf = row[4]
            cur_exec = str(row[5] or '')
            cur_exp = float(row[6] or 0.0)
            if use_cas:
                if current_version != int(expected_version) or current_leaf != expected_active_leaf_id:
                    raise ValueError('agent-session-cas-conflict')
            if execution_id is not None:
                if not cur_exec or cur_exec != execution_id or cur_exp <= now_val:
                    raise ValueError('agent-session-cas-conflict')
            elif cur_exec and cur_exp > now_val:
                raise ValueError('agent-session-cas-conflict')

            existing_cnt = int(
                self._session_db.execute(
                    'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                    (session_id,),
                ).fetchone()[0]
            )
            if existing_cnt + len(entries) > MAX_SESSION_TREE_ENTRIES:
                raise ValueError('agent-session-tree-entries-limit-exceeded')
            base_path = self._reconstruct_sqlite_active_path(session_id, current_leaf)
            if len(base_path) + len(entries) > MAX_SESSION_TREE_DEPTH:
                raise ValueError('agent-session-tree-depth-exceeded')

            max_seq_row = self._session_db.execute(
                'SELECT COALESCE(MAX(created_seq), 0) FROM agent_session_entries WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            next_seq = int(max_seq_row[0]) if max_seq_row is not None else 0

            parent_id: Optional[str] = current_leaf
            appended_ids: List[str] = []
            for entry in entries:
                next_seq += 1
                eid = str(entry.get('entry_id') or f'{session_id}:e:{next_seq}:{hashlib.sha256((str(parent_id) + str(next_seq)).encode()).hexdigest()[:8]}')
                if eid == parent_id:
                    raise ValueError('agent-session-tree-cycle-detected')
                self._session_db.execute(
                    """
                    INSERT INTO agent_session_entries (
                        entry_id, session_id, tenant_id, parent_entry_id, entry_kind,
                        turn_id, role, content, tool_call_id, tool_calls_json,
                        reasoning_content, model, created_seq
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        eid,
                        session_id,
                        tenant_id,
                        parent_id,
                        str(entry.get('entry_kind', 'message')),
                        str(entry.get('turn_id', '')),
                        str(entry['role']),
                        str(entry.get('content', '')),
                        str(entry.get('tool_call_id', '')),
                        json.dumps(entry.get('tool_calls', []), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                        str(entry.get('reasoning_content', '')),
                        str(entry.get('model', '')),
                        next_seq,
                    ),
                )
                parent_id = eid
                appended_ids.append(eid)

            new_version = current_version + 1
            commit_now = float(time.time())
            if execution_id is not None:
                cur = self._session_db.execute(
                    """
                    UPDATE agent_sessions
                    SET active_leaf_id = ?, version = ?, active_turn_exec_id = '', active_turn_lease_until = 0.0
                    WHERE tenant_id = ? AND session_id = ? AND state = 'active' AND deletion_state = 'active'
                      AND version = ? AND active_leaf_id IS ?
                      AND active_turn_exec_id != '' AND active_turn_exec_id = ?
                      AND active_turn_lease_until > ?
                      AND active_turn_lease_until > ((julianday('now') - 2440587.5) * 86400.0)
                    """,
                    (parent_id, new_version, tenant_id, session_id, current_version, current_leaf, execution_id, commit_now),
                )
            else:
                cur = self._session_db.execute(
                    """
                    UPDATE agent_sessions
                    SET active_leaf_id = ?, version = ?, active_turn_exec_id = '', active_turn_lease_until = 0.0
                    WHERE tenant_id = ? AND session_id = ? AND state = 'active' AND deletion_state = 'active'
                      AND version = ? AND active_leaf_id IS ?
                      AND (
                        active_turn_exec_id = ''
                        OR (
                          active_turn_lease_until <= ?
                          AND active_turn_lease_until <= ((julianday('now') - 2440587.5) * 86400.0)
                        )
                      )
                    """,
                    (parent_id, new_version, tenant_id, session_id, current_version, current_leaf, commit_now),
                )
            if cur.rowcount != 1:
                raise ValueError('agent-session-cas-conflict')
            active_path_count = len(base_path) + len(entries)
            self._session_db.execute('COMMIT')
            return {
                'session_id': session_id,
                'version': new_version,
                'active_leaf_id': parent_id,
                'appended_entry_ids': appended_ids,
                'active_path_count': active_path_count,
            }
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def append_session_entries_cas(
        self,
        *,
        session_id: str,
        tenant_id: str,
        expected_version: int,
        expected_active_leaf_id: Optional[str],
        entries: List[dict],
        execution_id: Optional[str] = None,
    ) -> dict:
        return self._append_session_entries_locked(
            session_id=session_id,
            tenant_id=tenant_id,
            expected_version=expected_version,
            expected_active_leaf_id=expected_active_leaf_id,
            use_cas=True,
            entries=entries,
            execution_id=execution_id,
        )

    @_with_lock('_session_lock')
    def acquire_session_turn_slot(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        expected_version: int,
        expected_active_leaf_id: Optional[str],
        execution_id: str,
        lease_expires_at: float,
        allow_tenant_admin_override: bool = False,
    ) -> None:
        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError('agent-invalid-execution-id')
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            now_val = float(time.time())
            row = self._session_db.execute(
                """
                SELECT tenant_id, principal_id, state, deletion_state, version, active_leaf_id,
                       active_turn_exec_id, active_turn_lease_until
                FROM agent_sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-session-not-found:{session_id}')
            if row[0] != caller_tenant_id:
                raise PermissionError('agent-session-tenant-mismatch')
            if not allow_tenant_admin_override and row[1] != caller_principal_id:
                raise PermissionError('agent-session-principal-mismatch')
            if row[2] != 'active' or row[3] != 'active':
                raise PermissionError('agent-session-deleted')
            if int(row[4]) != int(expected_version) or row[5] != expected_active_leaf_id:
                raise ValueError('agent-session-cas-conflict')
            if row[6] and row[6] != execution_id and float(row[7] or 0.0) > now_val:
                raise ValueError('agent-session-cas-conflict')
            cur = self._session_db.execute(
                """
                UPDATE agent_sessions
                SET active_turn_exec_id = ?, active_turn_lease_until = ?
                WHERE session_id = ? AND state = 'active' AND deletion_state = 'active'
                  AND version = ? AND active_leaf_id IS ?
                """,
                (execution_id, float(lease_expires_at), session_id, int(expected_version), expected_active_leaf_id),
            )
            if cur.rowcount != 1:
                raise ValueError('agent-session-cas-conflict')
            self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def verify_session_turn_slot(
        self,
        *,
        session_id: str,
        execution_id: str,
        expected_version: int,
    ) -> bool:
        if not isinstance(execution_id, str) or not execution_id.strip():
            return False
        now_val = float(time.time())
        row = self._session_db.execute(
            'SELECT state, deletion_state, version, active_turn_exec_id, active_turn_lease_until FROM agent_sessions WHERE session_id = ?',
            (session_id,),
        ).fetchone()
        if row is None or row[0] != 'active' or row[1] != 'active':
            return False
        if int(row[2]) != int(expected_version) or row[3] != execution_id:
            return False
        if float(row[4] or 0.0) <= now_val:
            return False
        return True

    @_with_lock('_session_lock')
    def release_session_turn_slot(
        self,
        *,
        session_id: str,
        execution_id: str,
    ) -> None:
        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError('agent-invalid-execution-id')
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            self._session_db.execute(
                """
                UPDATE agent_sessions
                SET active_turn_exec_id = '', active_turn_lease_until = 0.0
                WHERE session_id = ? AND active_turn_exec_id = ?
                """,
                (session_id, execution_id),
            )
            self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def switch_session_leaf(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_entry_id: Optional[str],
        expected_version: Optional[int] = None,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            now_val = float(time.time())
            row = self._session_db.execute(
                """
                SELECT tenant_id, principal_id, state, deletion_state, version, active_leaf_id,
                       active_turn_exec_id, active_turn_lease_until
                FROM agent_sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-session-not-found:{session_id}')
            if row[0] != caller_tenant_id:
                raise PermissionError('agent-session-tenant-mismatch')
            if not allow_tenant_admin_override and row[1] != caller_principal_id:
                raise PermissionError('agent-session-principal-mismatch')
            if row[2] != 'active' or row[3] != 'active':
                raise PermissionError('agent-session-deleted')
            current_version = int(row[4])
            current_leaf = row[5]
            active_exec = str(row[6] or '')
            active_lease = float(row[7] or 0.0)
            if active_exec and active_lease > now_val:
                raise ValueError('agent-session-cas-conflict')
            if expected_version is not None and current_version != int(expected_version):
                raise ValueError('agent-session-cas-conflict')
            if target_entry_id is not None:
                t_row = self._session_db.execute(
                    'SELECT tenant_id, session_id FROM agent_session_entries WHERE entry_id = ?',
                    (target_entry_id,),
                ).fetchone()
                if t_row is None or t_row[0] != caller_tenant_id or t_row[1] != session_id:
                    raise ValueError(f'agent-session-entry-not-found:{target_entry_id}')
                path = self._reconstruct_sqlite_active_path(session_id, target_entry_id)
                self._validate_unclosed_tool_calls_at_path(path)
            new_version = current_version + 1
            commit_now = float(time.time())
            cur = self._session_db.execute(
                """
                UPDATE agent_sessions
                SET active_leaf_id = ?, version = ?, active_turn_exec_id = '', active_turn_lease_until = 0.0
                WHERE tenant_id = ? AND session_id = ? AND state = 'active' AND deletion_state = 'active'
                  AND version = ? AND active_leaf_id IS ?
                  AND (
                    active_turn_exec_id = ''
                    OR (
                      active_turn_lease_until <= ?
                      AND active_turn_lease_until <= ((julianday('now') - 2440587.5) * 86400.0)
                    )
                  )
                """,
                (target_entry_id, new_version, caller_tenant_id, session_id, current_version, current_leaf, commit_now),
            )
            if cur.rowcount != 1:
                raise ValueError('agent-session-cas-conflict')
            self._session_db.execute('COMMIT')
            return {
                'session_id': session_id,
                'tenant_id': caller_tenant_id,
                'active_leaf_id': target_entry_id,
                'version': new_version,
            }
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def append_session_messages(
        self,
        *,
        session_id: str,
        tenant_id: str,
        messages: List[dict],
    ) -> int:
        res = self._append_session_entries_locked(
            session_id=session_id,
            tenant_id=tenant_id,
            expected_version=None,
            expected_active_leaf_id=None,
            use_cas=False,
            entries=messages,
        )
        return int(res['active_path_count'])

    def _finalize_erasure_checkpoint(self, session_id: str, *, target_proof_version: int = 2) -> None:
        """Verify WAL truncation completes before persisting `erasure_checkpoint_verified = 1`."""
        _assert_wal_checkpoint_complete(self._session_db, AGENT_SESSION_STORE_FILENAME)
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            self._session_db.execute(
                """
                UPDATE agent_sessions
                SET erasure_checkpoint_verified = 1,
                    erasure_proof_version = CASE WHEN erasure_proof_version >= 1 THEN erasure_proof_version ELSE ? END
                WHERE session_id = ? AND state = 'deleted' AND deletion_state = 'deleted'
                """,
                (int(target_proof_version), session_id),
            )
            self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise
        try:
            self._session_db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        except Exception:
            pass

    @_with_lock('_session_lock')
    def delete_session(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        needs_checkpoint_recovery = False
        recovery_target_version = 2
        already_deleted_resp: Optional[dict] = None
        turn_ids_to_purge: List[str] = []
        session_tenant_id = caller_tenant_id

        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._session_db.execute(
                """
                SELECT tenant_id, principal_id, grant_id, state, deletion_state,
                       version, erased_message_count, deleted_by_principal_id,
                       deleted_reason, tombstone_digest, erasure_checkpoint_verified,
                       erasure_proof_version, deleted_entry_count
                FROM agent_sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-session-not-found:{session_id}')
            if row[0] != caller_tenant_id:
                raise PermissionError('agent-session-tenant-mismatch')
            if not allow_tenant_admin_override and row[1] != caller_principal_id:
                raise PermissionError('agent-session-principal-mismatch')
            session_tenant_id = row[0]

            turn_rows = self._session_db.execute(
                "SELECT DISTINCT turn_id FROM agent_session_entries WHERE session_id = ? AND turn_id != ''",
                (session_id,),
            ).fetchall()
            turn_ids_to_purge = [str(r[0]) for r in turn_rows if r[0]]

            if row[3] == 'deleted' and row[4] == 'deleted':
                rem_m = int(
                    self._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                        (session_id,),
                    ).fetchone()[0]
                )
                rem_e = int(
                    self._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                        (session_id,),
                    ).fetchone()[0]
                )
                if rem_m > 0 or rem_e > 0:
                    self._session_db.execute('DELETE FROM agent_session_messages WHERE session_id = ?', (session_id,))
                    self._session_db.execute('DELETE FROM agent_session_entries WHERE session_id = ?', (session_id,))
                    self._session_db.execute(
                        'UPDATE agent_sessions SET system_prompt = ?, active_leaf_id = NULL, erasure_checkpoint_verified = 0, erasure_proof_version = 2 WHERE session_id = ?',
                        ('', session_id),
                    )
                    self._session_db.execute('COMMIT')
                    already_deleted_resp = {
                        'session_id': session_id,
                        'tenant_id': row[0],
                        'principal_id': row[1],
                        'grant_id': row[2],
                        'state': 'deleted',
                        'deletion_state': 'deleted',
                        'version': int(row[5]),
                        'message_count': 0,
                        'erased_message_count': int(row[6]),
                        'erased_entry_count': int(row[12]),
                        'deleted_by_principal_id': row[7],
                        'deleted_reason': row[8],
                        'tombstone_digest': row[9],
                        'erasure_proof_version': 2,
                        'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
                    }
                    needs_checkpoint_recovery = True
                    recovery_target_version = 2
                else:
                    self._session_db.execute('COMMIT')
                    proof_ver = int(row[11])
                    recovery_target_version = proof_ver if proof_ver >= 1 else 2
                    already_deleted_resp = {
                        'session_id': session_id,
                        'tenant_id': row[0],
                        'principal_id': row[1],
                        'grant_id': row[2],
                        'state': 'deleted',
                        'deletion_state': 'deleted',
                        'version': int(row[5]),
                        'message_count': 0,
                        'erased_message_count': int(row[6]),
                        'erased_entry_count': int(row[12]),
                        'deleted_by_principal_id': row[7],
                        'deleted_reason': row[8],
                        'tombstone_digest': row[9],
                        'erasure_proof_version': proof_ver,
                        'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
                    }
                    needs_checkpoint_recovery = not (int(row[10]) == 1 and proof_ver >= 1)
            else:
                if row[4] == 'active':
                    msg_cnt0 = int(
                        self._session_db.execute(
                            'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                            (session_id,),
                        ).fetchone()[0]
                    )
                    entry_cnt0 = int(
                        self._session_db.execute(
                            'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                            (session_id,),
                        ).fetchone()[0]
                    )
                    erased_total0 = max(msg_cnt0, entry_cnt0) if (msg_cnt0 > 0 and entry_cnt0 > 0) else (msg_cnt0 + entry_cnt0)
                    self._session_db.execute(
                        """
                        UPDATE agent_sessions
                        SET deletion_state = 'deleting',
                            active_leaf_id = NULL,
                            active_turn_exec_id = '',
                            active_turn_lease_until = 0.0,
                            version = version + 1,
                            erased_message_count = ?,
                            deleted_entry_count = ?,
                            deleted_by_principal_id = ?,
                            deleted_reason = ?
                        WHERE session_id = ? AND deletion_state = 'active'
                        """,
                        (erased_total0, entry_cnt0, caller_principal_id, reason, session_id),
                    )
                self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

        self._purge_turn_db_session_artifacts(
            tenant_id=session_tenant_id,
            session_id=session_id,
            caller_principal_id=(already_deleted_resp or {}).get('deleted_by_principal_id') or caller_principal_id,
            reason=(already_deleted_resp or {}).get('deleted_reason') or reason,
            turn_ids=tuple(turn_ids_to_purge),
        )

        if already_deleted_resp is not None:
            if needs_checkpoint_recovery or self._has_remaining_session_tool_claims(tenant_id=session_tenant_id, session_id=session_id):
                self._finalize_erasure_checkpoint(session_id, target_proof_version=recovery_target_version)
                already_deleted_resp['erasure_proof_version'] = recovery_target_version
            return already_deleted_resp

        final_winner_resp: Optional[dict] = None
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            row2 = self._session_db.execute(
                """
                SELECT tenant_id, principal_id, grant_id, state, deletion_state,
                       version, erased_message_count, deleted_by_principal_id,
                       deleted_reason, tombstone_digest, erasure_proof_version, deleted_entry_count
                FROM agent_sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            assert row2 is not None
            if row2[3] == 'deleted' and row2[4] == 'deleted':
                self._session_db.execute('COMMIT')
                final_winner_resp = {
                    'session_id': session_id,
                    'tenant_id': row2[0],
                    'principal_id': row2[1],
                    'grant_id': row2[2],
                    'state': 'deleted',
                    'deletion_state': 'deleted',
                    'version': int(row2[5]),
                    'message_count': 0,
                    'erased_message_count': int(row2[6]),
                    'erased_entry_count': int(row2[11]),
                    'deleted_by_principal_id': row2[7],
                    'deleted_reason': row2[8],
                    'tombstone_digest': row2[9],
                    'erasure_proof_version': int(row2[10]),
                    'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
                }
            else:
                msg_cnt = int(
                    self._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                        (session_id,),
                    ).fetchone()[0]
                )
                entry_cnt = int(
                    self._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                        (session_id,),
                    ).fetchone()[0]
                )
                live_total = max(msg_cnt, entry_cnt) if (msg_cnt > 0 and entry_cnt > 0) else (msg_cnt + entry_cnt)
                erased_total = max(int(row2[6]), live_total)
                erased_entries = max(int(row2[11]), entry_cnt)
                eff_actor = row2[7] or caller_principal_id
                eff_reason = row2[8] or reason
                last_version = int(row2[5]) + 1
                tombstone = compute_session_tombstone_v2_digest(
                    tenant_id=row2[0],
                    session_id=session_id,
                    owner_principal_id=row2[1],
                    grant_id=row2[2],
                    erased_message_count=erased_total,
                    erased_entry_count=erased_entries,
                    deleted_by_principal_id=eff_actor,
                    deleted_reason=eff_reason,
                    last_version=last_version,
                )
                self._session_db.execute('DELETE FROM agent_session_messages WHERE session_id = ?', (session_id,))
                self._session_db.execute('DELETE FROM agent_session_entries WHERE session_id = ?', (session_id,))
                cur2 = self._session_db.execute(
                    """
                    UPDATE agent_sessions
                    SET state = 'deleted',
                        deletion_state = 'deleted',
                        active_leaf_id = NULL,
                        active_turn_exec_id = '',
                        active_turn_lease_until = 0.0,
                        version = ?,
                        system_prompt = '',
                        erased_message_count = ?,
                        deleted_entry_count = ?,
                        deleted_by_principal_id = ?,
                        deleted_reason = ?,
                        tombstone_digest = ?,
                        erasure_checkpoint_verified = 0,
                        erasure_proof_version = 2
                    WHERE session_id = ? AND state != 'deleted'
                    """,
                    (last_version, erased_total, erased_entries, eff_actor, eff_reason, tombstone, session_id),
                )
                if cur2.rowcount == 1:
                    now_outbox = time.time()
                    self._session_db.execute(
                        """
                        INSERT OR IGNORE INTO agent_session_cleanup_outbox (
                            outbox_id, tenant_id, session_id, tombstone_digest, deletion_version,
                            required_scopes_json, status, attempts, next_retry_at,
                            claim_owner, claim_epoch, claim_expires_at, last_error, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 'pending', 0, ?, '', 0, 0, '', ?, ?)
                        """,
                        (
                            f'sco_{secrets.token_hex(10)}',
                            row2[0],
                            session_id,
                            tombstone,
                            last_version,
                            '["sandbox","computer","preview","delivery","uploads","tool_results","context","projects"]',
                            now_outbox,
                            now_outbox,
                            now_outbox,
                        ),
                    )
                self._session_db.execute('COMMIT')
                if cur2.rowcount != 1:
                    winner = self._session_db.execute(
                        """
                        SELECT tenant_id, principal_id, grant_id, version, erased_message_count,
                               deleted_entry_count, deleted_by_principal_id, deleted_reason,
                               tombstone_digest, erasure_proof_version
                        FROM agent_sessions WHERE session_id = ?
                        """,
                        (session_id,),
                    ).fetchone()
                    if winner is not None:
                        final_winner_resp = {
                            'session_id': session_id,
                            'tenant_id': winner[0],
                            'principal_id': winner[1],
                            'grant_id': winner[2],
                            'state': 'deleted',
                            'deletion_state': 'deleted',
                            'version': int(winner[3]),
                            'message_count': 0,
                            'erased_message_count': int(winner[4]),
                            'erased_entry_count': int(winner[5]),
                            'deleted_by_principal_id': winner[6],
                            'deleted_reason': winner[7],
                            'tombstone_digest': winner[8],
                            'erasure_proof_version': int(winner[9]),
                            'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
                        }
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

        self._finalize_erasure_checkpoint(session_id, target_proof_version=2)
        if final_winner_resp is not None:
            return final_winner_resp
        return {
            'session_id': session_id,
            'tenant_id': row2[0],
            'principal_id': row2[1],
            'grant_id': row2[2],
            'state': 'deleted',
            'deletion_state': 'deleted',
            'version': last_version,
            'message_count': 0,
            'erased_message_count': erased_total,
            'erased_entry_count': erased_entries,
            'deleted_by_principal_id': eff_actor,
            'deleted_reason': eff_reason,
            'tombstone_digest': tombstone,
            'erasure_proof_version': 2,
            'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
        }

    def has_active_turn_lease(self, session_id: str, *, now: Optional[float] = None) -> bool:
        ts = time.time() if now is None else float(now)
        with self._session_lock:
            row = self._session_db.execute(
                "SELECT active_turn_exec_id, active_turn_lease_until FROM agent_sessions WHERE session_id = ? AND state = 'active'",
                (session_id,),
            ).fetchone()
            if row is not None and bool(str(row[0] or '').strip()) and float(row[1] or 0.0) > ts:
                return True
        with self._turn_lock:
            intent = self._turn_db.execute(
                "SELECT 1 FROM agent_run_intents WHERE session_id = ? AND state = 'running' LIMIT 1",
                (session_id,),
            ).fetchone()
            return intent is not None

    @_with_lock('_session_lock')
    def list_cleanup_outbox(self, *, status: Optional[str] = None) -> List[Dict[str, Any]]:
        if status is not None:
            rows = self._session_db.execute(
                """
                SELECT outbox_id, tenant_id, session_id, tombstone_digest, deletion_version,
                       required_scopes_json, status, attempts, next_retry_at,
                       claim_owner, claim_epoch, claim_expires_at, last_error, created_at, updated_at
                FROM agent_session_cleanup_outbox WHERE status = ? ORDER BY created_at ASC
                """,
                (status,),
            ).fetchall()
        else:
            rows = self._session_db.execute(
                """
                SELECT outbox_id, tenant_id, session_id, tombstone_digest, deletion_version,
                       required_scopes_json, status, attempts, next_retry_at,
                       claim_owner, claim_epoch, claim_expires_at, last_error, created_at, updated_at
                FROM agent_session_cleanup_outbox ORDER BY created_at ASC
                """
            ).fetchall()
        cols = (
            'outbox_id', 'tenant_id', 'session_id', 'tombstone_digest', 'deletion_version',
            'required_scopes_json', 'status', 'attempts', 'next_retry_at',
            'claim_owner', 'claim_epoch', 'claim_expires_at', 'last_error', 'created_at', 'updated_at',
        )
        out: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(zip(cols, r))
            try:
                d['required_scopes'] = json.loads(d.pop('required_scopes_json', '[]'))
            except Exception:
                d['required_scopes'] = []
            out.append(d)
        return out

    @_with_lock('_session_lock')
    def claim_due_cleanup_outbox(
        self,
        *,
        owner: str,
        now: Optional[float] = None,
        lease_seconds: float = 60.0,
        limit: int = 16,
    ) -> List[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, float(lease_seconds))
        lim = max(1, min(int(limit), 64))
        clean_owner = str(owner or 'worker')[:128]
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            rows = self._session_db.execute(
                """
                SELECT outbox_id, claim_epoch FROM agent_session_cleanup_outbox
                WHERE (status = 'pending' AND next_retry_at <= ?)
                   OR (status = 'retrying' AND claim_expires_at <= ?)
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (ts, ts, lim),
            ).fetchall()
            claimed: List[Dict[str, Any]] = []
            cols = (
                'outbox_id', 'tenant_id', 'session_id', 'tombstone_digest', 'deletion_version',
                'required_scopes_json', 'status', 'attempts', 'next_retry_at',
                'claim_owner', 'claim_epoch', 'claim_expires_at', 'last_error', 'created_at', 'updated_at',
            )
            for oid, prev_ep in rows:
                next_ep = int(prev_ep or 0) + 1
                cur = self._session_db.execute(
                    """
                    UPDATE agent_session_cleanup_outbox
                    SET status = 'retrying', claim_owner = ?, claim_epoch = ?,
                        claim_expires_at = ?, updated_at = ?
                    WHERE outbox_id = ? AND claim_epoch = ?
                    """,
                    (clean_owner, next_ep, exp, ts, oid, int(prev_ep or 0)),
                )
                if cur.rowcount == 1:
                    full = self._session_db.execute(
                        """
                        SELECT outbox_id, tenant_id, session_id, tombstone_digest, deletion_version,
                               required_scopes_json, status, attempts, next_retry_at,
                               claim_owner, claim_epoch, claim_expires_at, last_error, created_at, updated_at
                        FROM agent_session_cleanup_outbox WHERE outbox_id = ?
                        """,
                        (oid,),
                    ).fetchone()
                    if full is not None:
                        d = dict(zip(cols, full))
                        try:
                            d['required_scopes'] = json.loads(d.pop('required_scopes_json', '[]'))
                        except Exception:
                            d['required_scopes'] = []
                        claimed.append(d)
            self._session_db.execute('COMMIT')
            return claimed
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def claim_session_cleanup_outbox(
        self,
        *,
        session_id: str,
        owner: str,
        now: Optional[float] = None,
        lease_seconds: float = 60.0,
    ) -> Optional[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, float(lease_seconds))
        clean_owner = str(owner or 'sync')[:128]
        cols = (
            'outbox_id', 'tenant_id', 'session_id', 'tombstone_digest', 'deletion_version',
            'required_scopes_json', 'status', 'attempts', 'next_retry_at',
            'claim_owner', 'claim_epoch', 'claim_expires_at', 'last_error', 'created_at', 'updated_at',
        )
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._session_db.execute(
                """
                SELECT outbox_id, claim_epoch FROM agent_session_cleanup_outbox
                WHERE session_id = ?
                  AND (status = 'pending' OR (status = 'retrying' AND claim_expires_at <= ?))
                LIMIT 1
                """,
                (session_id, ts),
            ).fetchone()
            if row is None:
                self._session_db.execute('ROLLBACK')
                return None
            oid, prev_ep = row[0], int(row[1] or 0)
            next_ep = prev_ep + 1
            cur = self._session_db.execute(
                """
                UPDATE agent_session_cleanup_outbox
                SET status = 'retrying', claim_owner = ?, claim_epoch = ?,
                    claim_expires_at = ?, updated_at = ?
                WHERE outbox_id = ? AND claim_epoch = ?
                """,
                (clean_owner, next_ep, exp, ts, oid, prev_ep),
            )
            if cur.rowcount != 1:
                self._session_db.execute('ROLLBACK')
                return None
            full = self._session_db.execute(
                """
                SELECT outbox_id, tenant_id, session_id, tombstone_digest, deletion_version,
                       required_scopes_json, status, attempts, next_retry_at,
                       claim_owner, claim_epoch, claim_expires_at, last_error, created_at, updated_at
                FROM agent_session_cleanup_outbox WHERE outbox_id = ?
                """,
                (oid,),
            ).fetchone()
            self._session_db.execute('COMMIT')
            if full is None:
                return None
            d = dict(zip(cols, full))
            try:
                d['required_scopes'] = json.loads(d.pop('required_scopes_json', '[]'))
            except Exception:
                d['required_scopes'] = []
            return d
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    @_with_lock('_session_lock')
    def has_session_cleanup_outbox(self, session_id: str, *, tenant_id: Optional[str] = None) -> bool:
        row = self._session_db.execute(
            'SELECT 1 FROM agent_session_cleanup_outbox WHERE session_id = ? LIMIT 1',
            (session_id,),
        ).fetchone()
        return row is not None

    @_with_lock('_session_lock')
    def update_cleanup_outbox(
        self,
        *,
        session_id: str,
        status: str,
        last_error: str = '',
        next_retry_at: Optional[float] = None,
        claim_owner: Optional[str] = None,
        claim_epoch: Optional[int] = None,
        now: Optional[float] = None,
    ) -> bool:
        ts = time.time() if now is None else float(now)
        eff_retry = ts if next_retry_at is None else float(next_retry_at)
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            if claim_owner is not None and claim_epoch is not None:
                cur = self._session_db.execute(
                    """
                    UPDATE agent_session_cleanup_outbox
                    SET status = ?, last_error = ?, attempts = attempts + 1,
                        next_retry_at = ?, claim_owner = '', claim_expires_at = 0, updated_at = ?
                    WHERE session_id = ? AND claim_owner = ? AND claim_epoch = ?
                    """,
                    (status, str(last_error or '')[:256], eff_retry, ts, session_id, claim_owner, int(claim_epoch)),
                )
            else:
                cur = self._session_db.execute(
                    """
                    UPDATE agent_session_cleanup_outbox
                    SET status = ?, last_error = ?, attempts = attempts + 1,
                        next_retry_at = ?, claim_owner = '', claim_expires_at = 0, updated_at = ?
                    WHERE session_id = ?
                    """,
                    (status, str(last_error or '')[:256], eff_retry, ts, session_id),
                )
            self._session_db.execute('COMMIT')
            return cur.rowcount == 1
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    def close(self) -> None:
        for conn in (self._grant_db, self._usage_db, self._turn_db, self._session_db):
            try:
                conn.close()
            except Exception:
                pass

    def tenant_operation_lock(self) -> ContextManager[None]:
        """Single-node SQLite symmetry hook (in-process lock handled by `GovernedAgentLlmRunner`)."""
        return contextlib.nullcontext()
