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
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import ContextManager, List, Optional, Protocol, runtime_checkable


AGENT_STORE_FILENAMES = (
    'bp03_agent_grant.sqlite',
    'bp03r1_llm_usage_ledger.sqlite',
    'bp01_agent_turn_log.sqlite',
)
AGENT_SESSION_STORE_FILENAME = 'bp01_agent_sessions.sqlite'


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


def _assert_wal_checkpoint_complete(conn: sqlite3.Connection, label: str) -> None:
    row = conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
    if row is None or len(row) != 3 or int(row[0]) != 0 or int(row[2]) < int(row[1]):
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
                deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                deleted_reason TEXT NOT NULL DEFAULT '',
                tombstone_digest TEXT NOT NULL DEFAULT '',
                erasure_checkpoint_verified INTEGER NOT NULL DEFAULT 0,
                erasure_proof_version INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        cols = {str(r[1]) for r in self._session_db.execute('PRAGMA table_info(agent_sessions)').fetchall()}
        if 'erasure_checkpoint_verified' not in cols or 'erasure_proof_version' not in cols:
            self._session_db.execute('BEGIN IMMEDIATE')
            try:
                cols = {str(r[1]) for r in self._session_db.execute('PRAGMA table_info(agent_sessions)').fetchall()}
                if 'erasure_checkpoint_verified' not in cols:
                    # Legacy deleted rows without a persisted checkpoint proof must enter pending
                    # state until delete_session() retries and verifies WAL truncation completes.
                    self._session_db.execute(
                        'ALTER TABLE agent_sessions ADD COLUMN erasure_checkpoint_verified INTEGER NOT NULL DEFAULT 0'
                    )
                if 'erasure_proof_version' not in cols:
                    # Any database created or migrated before erasure_proof_version lacks provenance
                    # for prior deleted rows (including earlier migrations that defaulted verified=1);
                    # reset deleted rows without proof_version >= 1 back to pending until re-verified.
                    self._session_db.execute(
                        'ALTER TABLE agent_sessions ADD COLUMN erasure_proof_version INTEGER NOT NULL DEFAULT 0'
                    )
                    self._session_db.execute(
                        "UPDATE agent_sessions SET erasure_checkpoint_verified = 0 WHERE state = 'deleted' AND erasure_proof_version < 1"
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

    def get_grant(self, grant_id: str) -> Optional[dict]:
        row = self._grant_db.execute(
            """
            SELECT tenant_id, principal_id, allowed_models_json,
                   budget_token_limit, max_tokens_per_call, state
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
        }

    def list_grants(self, *, principal_id: str) -> List[dict]:
        rows = self._grant_db.execute(
            """
            SELECT grant_id, tenant_id, principal_id, allowed_models_json,
                   budget_token_limit, max_tokens_per_call, state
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
            }
            for r in rows
        ]

    def used_tokens_for_grant(self, grant_id: str) -> int:
        row = self._usage_db.execute(
            'SELECT COALESCE(SUM(total_tokens), 0) FROM llm_usage_ledger WHERE grant_id = ?',
            (grant_id,),
        ).fetchone()
        return int(row[0]) if row is not None else 0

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
        t_row = self._turn_db.execute('SELECT COALESCE(MAX(seq), 0) FROM agent_turn_log').fetchone()
        u_row = self._usage_db.execute('SELECT COALESCE(MAX(seq), 0) FROM llm_usage_ledger').fetchone()
        t_seq = int(t_row[0]) if t_row is not None else 0
        u_seq = int(u_row[0]) if u_row is not None else 0
        return max(t_seq, u_seq) + 1

    def record_pending_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
    ) -> None:
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT status, request_digest FROM agent_turn_log WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] == 'pending' and existing[1] == request_digest:
                    self._turn_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-turn-already-exists:{turn_id}')
            self._turn_db.execute(
                """
                INSERT INTO agent_turn_log (
                    turn_id, grant_id, tenant_id, work_order_id, status,
                    request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                ) VALUES (?, ?, ?, ?, 'pending', ?, '', '', '', '')
                """,
                (turn_id, grant_id, tenant_id, work_order_id, request_digest),
            )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

    def list_pending_turns(self) -> List[dict]:
        rows = self._turn_db.execute(
            """
            SELECT turn_id, grant_id, tenant_id, work_order_id, request_digest
            FROM agent_turn_log
            WHERE status = 'pending'
            ORDER BY seq ASC
            """
        ).fetchall()
        return [
            {
                'turn_id': r[0],
                'grant_id': r[1],
                'tenant_id': r[2],
                'work_order_id': r[3],
                'request_digest': r[4],
            }
            for r in rows
        ]

    def get_usage_entry(self, turn_id: str) -> Optional[dict]:
        row = self._usage_db.execute(
            """
            SELECT turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                   prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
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
        }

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
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT status, receipt_digest FROM agent_turn_log WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] == 'failed' and existing[1] == receipt_digest:
                    self._turn_db.execute('COMMIT')
                    return
                if existing[0] == 'pending':
                    self._turn_db.execute(
                        """
                        UPDATE agent_turn_log
                        SET status = 'failed',
                            response_digest = '',
                            usage_entry_digest = '',
                            error_code = ?,
                            receipt_digest = ?
                        WHERE turn_id = ? AND status = 'pending'
                        """,
                        (error_code, receipt_digest, turn_id),
                    )
                    self._turn_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-turn-already-finalized:{turn_id}')
            self._turn_db.execute(
                """
                INSERT INTO agent_turn_log (
                    turn_id, grant_id, tenant_id, work_order_id, status,
                    request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                ) VALUES (?, ?, ?, ?, 'failed', ?, '', '', ?, ?)
                """,
                (turn_id, grant_id, tenant_id, work_order_id, request_digest, error_code, receipt_digest),
            )
            self._turn_db.execute('COMMIT')
        except BaseException:
            self._turn_db.execute('ROLLBACK')
            raise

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
        self._turn_db.execute('BEGIN IMMEDIATE')
        try:
            existing = self._turn_db.execute(
                'SELECT status, receipt_digest FROM agent_turn_log WHERE turn_id = ?',
                (turn_id,),
            ).fetchone()
            if existing is not None:
                if existing[0] == 'completed' and existing[1] == receipt_digest:
                    self._turn_db.execute('COMMIT')
                    return
                if existing[0] == 'pending':
                    self._turn_db.execute(
                        """
                        UPDATE agent_turn_log
                        SET status = 'completed',
                            response_digest = ?,
                            usage_entry_digest = ?,
                            error_code = '',
                            receipt_digest = ?
                        WHERE turn_id = ? AND status = 'pending'
                        """,
                        (response_digest, usage_entry_digest, receipt_digest, turn_id),
                    )
                    self._turn_db.execute('COMMIT')
                    return
                raise ValueError(f'agent-turn-already-finalized:{turn_id}')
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
                    erasure_proof_version
                ) VALUES (?, ?, ?, ?, 'active', ?, 0, '', '', '', 0, 0)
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
            'system_prompt': system_prompt,
            'message_count': 0,
            'erased_message_count': 0,
            'deleted_by_principal_id': '',
            'deleted_reason': '',
            'tombstone_digest': '',
        }

    def get_session(self, session_id: str) -> Optional[dict]:
        row = self._session_db.execute(
            """
            SELECT session_id, tenant_id, principal_id, grant_id, state,
                   system_prompt, erased_message_count, deleted_by_principal_id,
                   deleted_reason, tombstone_digest, erasure_checkpoint_verified,
                   erasure_proof_version
            FROM agent_sessions WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()
        if row is None:
            return None
        cnt_row = self._session_db.execute(
            'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
            (session_id,),
        ).fetchone()
        res = {
            'session_id': row[0],
            'tenant_id': row[1],
            'principal_id': row[2],
            'grant_id': row[3],
            'state': row[4],
            'system_prompt': row[5] if row[4] == 'active' else '',
            'message_count': int(cnt_row[0]) if (cnt_row is not None and row[4] == 'active') else 0,
            'erased_message_count': int(row[6]),
            'deleted_by_principal_id': row[7],
            'deleted_reason': row[8],
            'tombstone_digest': row[9],
        }
        if row[4] == 'deleted':
            verified = (int(row[10]) == 1 and int(row[11]) >= 1)
            res['erasure_guarantee'] = (
                'sqlite-secure-delete-and-wal-checkpoint'
                if verified
                else 'sqlite-logical-delete-checkpoint-pending'
            )
        return res

    def list_sessions(self, *, principal_id: Optional[str] = None) -> List[dict]:
        if principal_id is not None:
            rows = self._session_db.execute(
                """
                SELECT s.session_id, s.tenant_id, s.principal_id, s.grant_id, s.state,
                       s.erased_message_count, s.deleted_by_principal_id,
                       s.deleted_reason, s.tombstone_digest,
                       (SELECT COUNT(*) FROM agent_session_messages m WHERE m.session_id = s.session_id)
                FROM agent_sessions s
                WHERE s.principal_id = ?
                ORDER BY s.session_id ASC
                """,
                (principal_id,),
            ).fetchall()
        else:
            rows = self._session_db.execute(
                """
                SELECT s.session_id, s.tenant_id, s.principal_id, s.grant_id, s.state,
                       s.erased_message_count, s.deleted_by_principal_id,
                       s.deleted_reason, s.tombstone_digest,
                       (SELECT COUNT(*) FROM agent_session_messages m WHERE m.session_id = s.session_id)
                FROM agent_sessions s
                ORDER BY s.session_id ASC
                """
            ).fetchall()
        return [
            {
                'session_id': r[0],
                'tenant_id': r[1],
                'principal_id': r[2],
                'grant_id': r[3],
                'state': r[4],
                'message_count': int(r[9]) if r[4] == 'active' else 0,
                'erased_message_count': int(r[5]),
                'deleted_by_principal_id': r[6],
                'deleted_reason': r[7],
                'tombstone_digest': r[8],
            }
            for r in rows
        ]

    def list_session_messages(self, session_id: str) -> List[dict]:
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

    def append_session_messages(
        self,
        *,
        session_id: str,
        tenant_id: str,
        messages: List[dict],
    ) -> int:
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._session_db.execute(
                'SELECT tenant_id, state FROM agent_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f'agent-session-not-found:{session_id}')
            if row[0] != tenant_id:
                raise PermissionError('agent-session-tenant-mismatch')
            if row[1] != 'active':
                raise PermissionError('agent-session-deleted')
            for msg in messages:
                self._session_db.execute(
                    """
                    INSERT INTO agent_session_messages (
                        session_id, role, content, tool_call_id, tool_calls_json
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        str(msg['role']),
                        str(msg.get('content', '')),
                        str(msg.get('tool_call_id', '')),
                        json.dumps(msg.get('tool_calls', []), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                    ),
                )
            cnt_row = self._session_db.execute(
                'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            self._session_db.execute('COMMIT')
            return int(cnt_row[0]) if cnt_row is not None else 0
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise

    def _finalize_erasure_checkpoint(self, session_id: str) -> None:
        """Verify WAL truncation completes before persisting `erasure_checkpoint_verified = 1`."""
        _assert_wal_checkpoint_complete(self._session_db, AGENT_SESSION_STORE_FILENAME)
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            self._session_db.execute(
                "UPDATE agent_sessions SET erasure_checkpoint_verified = 1, erasure_proof_version = 1 WHERE session_id = ? AND state = 'deleted'",
                (session_id,),
            )
            self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise
        # Best-effort truncate for the flag update itself; the erased payload WAL
        # was already verified truncated above so we do not raise a contradictory error.
        try:
            self._session_db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        except Exception:
            pass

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
        already_deleted_resp: Optional[dict] = None
        self._session_db.execute('BEGIN IMMEDIATE')
        try:
            row = self._session_db.execute(
                """
                SELECT tenant_id, principal_id, grant_id, state,
                       erased_message_count, deleted_by_principal_id,
                       deleted_reason, tombstone_digest, erasure_checkpoint_verified,
                       erasure_proof_version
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
            if row[3] == 'deleted':
                self._session_db.execute('COMMIT')
                already_deleted_resp = {
                    'session_id': session_id,
                    'tenant_id': row[0],
                    'principal_id': row[1],
                    'grant_id': row[2],
                    'state': 'deleted',
                    'message_count': 0,
                    'erased_message_count': int(row[4]),
                    'deleted_by_principal_id': row[5],
                    'deleted_reason': row[6],
                    'tombstone_digest': row[7],
                    'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
                }
                needs_checkpoint_recovery = not (int(row[8]) == 1 and int(row[9]) >= 1)
            else:
                cnt_row = self._session_db.execute(
                    'SELECT COUNT(*) FROM agent_session_messages WHERE session_id = ?',
                    (session_id,),
                ).fetchone()
                erased_count = int(cnt_row[0]) if cnt_row is not None else 0
                tombstone = compute_session_tombstone_digest(
                    tenant_id=row[0],
                    session_id=session_id,
                    owner_principal_id=row[1],
                    grant_id=row[2],
                    erased_message_count=erased_count,
                    deleted_by_principal_id=caller_principal_id,
                    deleted_reason=reason,
                )
                self._session_db.execute('DELETE FROM agent_session_messages WHERE session_id = ?', (session_id,))
                self._session_db.execute(
                    """
                    UPDATE agent_sessions
                    SET state = 'deleted',
                        system_prompt = '',
                        erased_message_count = ?,
                        deleted_by_principal_id = ?,
                        deleted_reason = ?,
                        tombstone_digest = ?,
                        erasure_checkpoint_verified = 0,
                        erasure_proof_version = 0
                    WHERE session_id = ?
                    """,
                    (erased_count, caller_principal_id, reason, tombstone, session_id),
                )
                self._session_db.execute('COMMIT')
        except BaseException:
            self._session_db.execute('ROLLBACK')
            raise
        if already_deleted_resp is not None:
            if needs_checkpoint_recovery:
                self._finalize_erasure_checkpoint(session_id)
            return already_deleted_resp
        self._finalize_erasure_checkpoint(session_id)
        return {
            'session_id': session_id,
            'tenant_id': row[0],
            'principal_id': row[1],
            'grant_id': row[2],
            'state': 'deleted',
            'message_count': 0,
            'erased_message_count': erased_count,
            'deleted_by_principal_id': caller_principal_id,
            'deleted_reason': reason,
            'tombstone_digest': tombstone,
            'erasure_guarantee': 'sqlite-secure-delete-and-wal-checkpoint',
        }

    def close(self) -> None:
        for conn in (self._grant_db, self._usage_db, self._turn_db, self._session_db):
            try:
                conn.close()
            except Exception:
                pass

    def tenant_operation_lock(self) -> ContextManager[None]:
        """Single-node SQLite symmetry hook (in-process lock handled by `GovernedAgentLlmRunner`)."""
        return contextlib.nullcontext()
