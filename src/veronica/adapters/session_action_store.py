"""Persistent SQLite + PostgreSQL 18 dual-backend store for CAP-03 documents & actions.

Zero mandatory external dependencies (`sqlite3` stdlib default; optional PostgreSQL via
`PostgresPoolHandle` + `get_postgres_runtime_loop`).

Concurrency & BP03R2 invariants:
- SQLite uses explicit `BEGIN IMMEDIATE` transactions with rollback on any error.
- PostgreSQL 18 uses transaction-scoped `pg_advisory_xact_lock` per `(tenant_id, session_id)`
  combined with unique constraints so first-create, CAS update, idempotent replay, single-use
  approval consumption, and BP03R2 erasure barriers serialize cleanly across replicas.
- `session_erased_barriers` is checked inside every transaction so concurrent write-back after
  `erase_session()` is fail-closed rejected with `SessionActionErasedError`.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import json
import sqlite3
import struct
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Protocol, Tuple, runtime_checkable

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.session_actions import (
    ACTION_TERMINAL_STATES,
    MAX_ACTION_PAYLOAD_BYTES,
    MAX_ACTIONS_PER_SESSION,
    MAX_DOCUMENT_PAYLOAD_BYTES,
    MAX_DOCUMENTS_PER_SESSION,
    MAX_IDEMPOTENCY_RECORDS_PER_SESSION,
    SessionActionConflictError,
    SessionActionErasedError,
    SessionActionForbiddenError,
    SessionActionNotFoundError,
    SessionActionPreconditionFailedError,
    SessionActionRecord,
    SessionActionValidationError,
    SessionErasureReport,
    StructuredDocumentRecord,
    canonicalize_json_payload,
    compute_canonical_digest,
    generate_action_id,
    generate_approval_token,
    hash_approval_token,
    resolve_effective_action_policy,
    validate_action_id,
    validate_action_type,
    validate_approval_token_format,
    validate_doc_id,
    validate_document_type,
    validate_idempotency_key,
    validate_non_negative_int,
    validate_optional_target_id,
    validate_strong_if_match,
    validate_ttl_seconds,
)


def _pg_lock_key(namespace: str, tenant_id: str, session_id: str) -> int:
    raw = hashlib.sha256(f'{namespace}|{tenant_id}|{session_id}'.encode('utf-8')).digest()[:8]
    return int(struct.unpack('>q', raw)[0])


def _matches_if_match(if_match: Optional[str], revision: int, payload_digest: str) -> bool:
    if if_match is None:
        return True
    if if_match == f'"{revision}"':
        return True
    if payload_digest and if_match == f'"{payload_digest}"':
        return True
    return False


@runtime_checkable
class SessionActionStorePort(Protocol):
    def is_session_erased(self, *, tenant_id: str, session_id: str) -> bool: ...

    def list_documents(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[StructuredDocumentRecord]: ...

    def get_document(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        doc_id: str,
    ) -> Optional[StructuredDocumentRecord]: ...

    def put_document(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        doc_id: str,
        document_type: str,
        expected_revision: int,
        idempotency_key: str,
        payload: Dict[str, Any],
        app_id: Optional[str],
        branch_leaf_id: Optional[str],
        expected_branch_leaf_id: Optional[str],
        session_version: int,
        if_match: Optional[str] = None,
    ) -> Tuple[StructuredDocumentRecord, bool]: ...

    def list_actions(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[SessionActionRecord]: ...

    def get_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        owner_principal_id: Optional[str] = None,
    ) -> Optional[SessionActionRecord]: ...

    def create_action(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        action_type: str,
        idempotency_key: str,
        payload: Dict[str, Any],
        app_id: Optional[str],
        branch_leaf_id: Optional[str],
        target_id: Optional[str] = None,
        doc_id: Optional[str] = None,
        expected_revision: Optional[int] = None,
        expected_branch_leaf_id: Optional[str] = None,
        requires_approval: bool = False,
        enforce_sod: bool = False,
        ttl_seconds: Optional[int] = None,
    ) -> Tuple[SessionActionRecord, bool]: ...

    def approve_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        approver_principal_id: str,
        allow_cross_principal_sod: bool = False,
        reason: str = '',
    ) -> Tuple[SessionActionRecord, str]: ...

    def reject_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        actor_principal_id: str,
        allow_cross_principal_sod: bool = False,
        reason: str = '',
    ) -> SessionActionRecord: ...

    def cancel_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        actor_principal_id: str,
        allow_approver_cancel: bool = False,
        reason: str = '',
    ) -> SessionActionRecord: ...

    def consume_action(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        action_id: str,
        approval_token: Optional[str],
        live_app_id: Optional[str],
        live_branch_leaf_id: Optional[str],
        expected_action_type: Optional[str] = None,
        expected_payload_digest: Optional[str] = None,
        expected_target_id: Optional[str] = None,
        require_explicit_approval: bool = False,
    ) -> SessionActionRecord: ...

    def mark_action_execution_failed(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        reason: str,
    ) -> Optional[SessionActionRecord]: ...

    def erase_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'session-erased',
    ) -> SessionErasureReport: ...

    def close(self) -> None: ...


class SqliteSessionActionStore:
    """Thread-safe SQLite WAL implementation of `SessionActionStorePort`."""

    def __init__(self, db_path: str | Path) -> None:
        raw = Path(db_path)
        if raw.is_symlink():
            raise ValueError('session-action-store-symlink-rejected')
        self._path = raw
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._path), check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        try:
            self._init_schema()
        except Exception:
            self._conn.close()
            raise

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute('PRAGMA journal_mode=WAL')
            self._conn.execute('PRAGMA synchronous=FULL')
            self._conn.execute('PRAGMA foreign_keys=ON')
            self._conn.execute('PRAGMA busy_timeout=15000')
            self._conn.execute('PRAGMA secure_delete=ON')
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS session_erased_barriers (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    erased_at INTEGER NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (tenant_id, session_id)
                );

                CREATE TABLE IF NOT EXISTS session_structured_documents (
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    doc_id TEXT NOT NULL,
                    document_type TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    app_id TEXT,
                    last_branch_leaf_id TEXT,
                    session_version INTEGER NOT NULL DEFAULT 0,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    updated_by_principal_id TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, owner_principal_id, session_id, doc_id)
                );

                CREATE TABLE IF NOT EXISTS session_document_idempotency (
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    doc_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, owner_principal_id, session_id, doc_id, idempotency_key)
                );

                CREATE INDEX IF NOT EXISTS idx_session_doc_idem_prune
                    ON session_document_idempotency (tenant_id, session_id, created_at ASC);

                CREATE TABLE IF NOT EXISTS session_actions (
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    action_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    target_id TEXT,
                    doc_id TEXT,
                    expected_revision INTEGER,
                    app_id TEXT,
                    branch_leaf_id TEXT,
                    expected_branch_leaf_id TEXT,
                    policy_version TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    status TEXT NOT NULL,
                    requires_approval INTEGER NOT NULL,
                    enforce_sod INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    payload_digest TEXT NOT NULL,
                    approval_token_sha256 TEXT,
                    requester_principal_id TEXT NOT NULL,
                    approved_by_principal_id TEXT,
                    approved_at INTEGER,
                    consumed_by_principal_id TEXT,
                    consumed_at INTEGER,
                    terminal_reason TEXT NOT NULL DEFAULT '',
                    ttl_seconds INTEGER NOT NULL,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, session_id, action_id),
                    UNIQUE (tenant_id, owner_principal_id, session_id, idempotency_key)
                );

                CREATE INDEX IF NOT EXISTS idx_session_actions_owner
                    ON session_actions (tenant_id, owner_principal_id, session_id, created_at DESC);
                """
            )

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextlib.contextmanager
    def _write_tx(self) -> Iterator[None]:
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                yield
                self._conn.execute('COMMIT')
            except Exception:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    @contextlib.contextmanager
    def _read_tx(self) -> Iterator[None]:
        with self._lock:
            self._conn.execute('BEGIN DEFERRED')
            try:
                yield
            finally:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')

    def _assert_not_erased_in_tx(self, tenant_id: str, session_id: str) -> None:
        row = self._conn.execute(
            'SELECT 1 FROM session_erased_barriers WHERE tenant_id = ? AND session_id = ?',
            (tenant_id, session_id),
        ).fetchone()
        if row is not None:
            raise SessionActionErasedError('session-erased')

    @staticmethod
    def _row_to_doc(row: Any) -> StructuredDocumentRecord:
        return StructuredDocumentRecord(
            tenant_id=str(row['tenant_id']),
            owner_principal_id=str(row['owner_principal_id']),
            session_id=str(row['session_id']),
            doc_id=str(row['doc_id']),
            document_type=str(row['document_type']),
            revision=int(row['revision']),
            app_id=str(row['app_id']) if row['app_id'] is not None else None,
            last_branch_leaf_id=str(row['last_branch_leaf_id']) if row['last_branch_leaf_id'] is not None else None,
            session_version=int(row['session_version']),
            payload=json.loads(row['payload_json']),
            payload_digest=str(row['payload_digest']),
            updated_by_principal_id=str(row['updated_by_principal_id']),
            created_at=int(row['created_at']),
            updated_at=int(row['updated_at']),
        )

    @staticmethod
    def _row_to_action(row: Any, *, now: Optional[int] = None) -> SessionActionRecord:
        status = str(row['status'])
        expires_at = int(row['expires_at'])
        if now is not None and status not in ACTION_TERMINAL_STATES and now >= expires_at:
            status = 'expired'
        return SessionActionRecord(
            action_id=str(row['action_id']),
            tenant_id=str(row['tenant_id']),
            owner_principal_id=str(row['owner_principal_id']),
            session_id=str(row['session_id']),
            action_type=str(row['action_type']),
            target_id=str(row['target_id']) if row['target_id'] is not None else None,
            doc_id=str(row['doc_id']) if row['doc_id'] is not None else None,
            expected_revision=int(row['expected_revision']) if row['expected_revision'] is not None else None,
            app_id=str(row['app_id']) if row['app_id'] is not None else None,
            branch_leaf_id=str(row['branch_leaf_id']) if row['branch_leaf_id'] is not None else None,
            expected_branch_leaf_id=(
                str(row['expected_branch_leaf_id']) if row['expected_branch_leaf_id'] is not None else None
            ),
            policy_version=str(row['policy_version']),
            idempotency_key=str(row['idempotency_key']),
            status=status,
            requires_approval=bool(row['requires_approval']),
            enforce_sod=bool(row['enforce_sod']),
            payload=json.loads(row['payload_json']),
            payload_digest=str(row['payload_digest']),
            requester_principal_id=str(row['requester_principal_id']),
            approved_by_principal_id=(
                str(row['approved_by_principal_id']) if row['approved_by_principal_id'] is not None else None
            ),
            approved_at=int(row['approved_at']) if row['approved_at'] is not None else None,
            consumed_by_principal_id=(
                str(row['consumed_by_principal_id']) if row['consumed_by_principal_id'] is not None else None
            ),
            consumed_at=int(row['consumed_at']) if row['consumed_at'] is not None else None,
            terminal_reason=str(row['terminal_reason'] or ''),
            ttl_seconds=int(row['ttl_seconds']),
            created_at=int(row['created_at']),
            updated_at=int(row['updated_at']),
            expires_at=expires_at,
        )

    def is_session_erased(self, *, tenant_id: str, session_id: str) -> bool:
        with self._read_tx():
            row = self._conn.execute(
                'SELECT 1 FROM session_erased_barriers WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return row is not None

    def list_documents(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[StructuredDocumentRecord]:
        with self._read_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            rows = self._conn.execute(
                """
                SELECT * FROM session_structured_documents
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                ORDER BY updated_at DESC, doc_id ASC
                """,
                (tenant_id, owner_principal_id, session_id),
            ).fetchall()
            return [self._row_to_doc(r) for r in rows]

    def get_document(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        doc_id: str,
    ) -> Optional[StructuredDocumentRecord]:
        clean_doc = validate_doc_id(doc_id)
        with self._read_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            row = self._conn.execute(
                """
                SELECT * FROM session_structured_documents
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND doc_id = ?
                """,
                (tenant_id, owner_principal_id, session_id, clean_doc),
            ).fetchone()
            return self._row_to_doc(row) if row is not None else None

    def put_document(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        doc_id: str,
        document_type: str,
        expected_revision: int,
        idempotency_key: str,
        payload: Dict[str, Any],
        app_id: Optional[str],
        branch_leaf_id: Optional[str],
        expected_branch_leaf_id: Optional[str],
        session_version: int,
        if_match: Optional[str] = None,
    ) -> Tuple[StructuredDocumentRecord, bool]:
        clean_doc = validate_doc_id(doc_id)
        clean_type = validate_document_type(document_type)
        clean_rev = validate_non_negative_int(expected_revision, 'document-invalid-expected-revision')
        clean_idem = validate_idempotency_key(idempotency_key)
        clean_if_match = validate_strong_if_match(if_match)
        canonical_json, payload_digest = canonicalize_json_payload(
            payload,
            max_bytes=MAX_DOCUMENT_PAYLOAD_BYTES,
            error_code='document-invalid-payload',
        )
        req_digest = compute_canonical_digest(
            {
                'doc_id': clean_doc,
                'document_type': clean_type,
                'expected_revision': clean_rev,
                'expected_branch_leaf_id': expected_branch_leaf_id,
                'if_match': clean_if_match,
                'app_id': app_id,
                'payload_digest': payload_digest,
            }
        )
        now = int(time.time())
        with self._write_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            idem_row = self._conn.execute(
                """
                SELECT request_digest, response_json FROM session_document_idempotency
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                  AND doc_id = ? AND idempotency_key = ?
                """,
                (tenant_id, owner_principal_id, session_id, clean_doc, clean_idem),
            ).fetchone()
            if idem_row is not None:
                if str(idem_row['request_digest']) != req_digest:
                    raise SessionActionConflictError('idempotency-key-payload-mismatch')
                snap = json.loads(idem_row['response_json'])
                rec = StructuredDocumentRecord(
                    tenant_id=tenant_id,
                    owner_principal_id=owner_principal_id,
                    session_id=session_id,
                    doc_id=str(snap['doc_id']),
                    document_type=str(snap['document_type']),
                    revision=int(snap['revision']),
                    app_id=snap.get('app_id'),
                    last_branch_leaf_id=snap.get('last_branch_leaf_id'),
                    session_version=int(snap.get('session_version', 0)),
                    payload=snap['payload'],
                    payload_digest=str(snap['payload_digest']),
                    updated_by_principal_id=str(snap['updated_by_principal_id']),
                    created_at=int(snap['created_at']),
                    updated_at=int(snap['updated_at']),
                )
                return rec, True

            if expected_branch_leaf_id is not None and expected_branch_leaf_id != branch_leaf_id:
                raise SessionActionConflictError(
                    'branch-leaf-conflict',
                    detail={'current_branch_leaf_id': branch_leaf_id},
                )

            existing = self._conn.execute(
                """
                SELECT * FROM session_structured_documents
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND doc_id = ?
                """,
                (tenant_id, owner_principal_id, session_id, clean_doc),
            ).fetchone()
            current_rev = int(existing['revision']) if existing is not None else 0
            current_digest = str(existing['payload_digest']) if existing is not None else ''

            if not _matches_if_match(clean_if_match, current_rev, current_digest):
                raise SessionActionPreconditionFailedError(
                    'document-if-match-failed',
                    detail={'current_revision': current_rev, 'current_digest': current_digest},
                )

            if clean_rev != current_rev:
                raise SessionActionConflictError(
                    'revision-conflict',
                    detail={'current_revision': current_rev, 'current_digest': current_digest},
                )

            if existing is None:
                doc_count = int(
                    self._conn.execute(
                        """
                        SELECT COUNT(*) FROM session_structured_documents
                        WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                        """,
                        (tenant_id, owner_principal_id, session_id),
                    ).fetchone()[0]
                )
                if doc_count >= MAX_DOCUMENTS_PER_SESSION:
                    raise SessionActionConflictError('session-document-limit-exceeded')
                new_rev = 1
                created_at = now
                self._conn.execute(
                    """
                    INSERT INTO session_structured_documents (
                        tenant_id, owner_principal_id, session_id, doc_id, document_type,
                        revision, app_id, last_branch_leaf_id, session_version,
                        payload_json, payload_digest, updated_by_principal_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_doc,
                        clean_type,
                        new_rev,
                        app_id,
                        branch_leaf_id,
                        session_version,
                        canonical_json,
                        payload_digest,
                        owner_principal_id,
                        created_at,
                        now,
                    ),
                )
            else:
                new_rev = current_rev + 1
                created_at = int(existing['created_at'])
                self._conn.execute(
                    """
                    UPDATE session_structured_documents
                    SET document_type = ?, revision = ?, app_id = ?, last_branch_leaf_id = ?,
                        session_version = ?, payload_json = ?, payload_digest = ?,
                        updated_by_principal_id = ?, updated_at = ?
                    WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND doc_id = ?
                    """,
                    (
                        clean_type,
                        new_rev,
                        app_id,
                        branch_leaf_id,
                        session_version,
                        canonical_json,
                        payload_digest,
                        owner_principal_id,
                        now,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_doc,
                    ),
                )

            rec = StructuredDocumentRecord(
                tenant_id=tenant_id,
                owner_principal_id=owner_principal_id,
                session_id=session_id,
                doc_id=clean_doc,
                document_type=clean_type,
                revision=new_rev,
                app_id=app_id,
                last_branch_leaf_id=branch_leaf_id,
                session_version=session_version,
                payload=json.loads(canonical_json),
                payload_digest=payload_digest,
                updated_by_principal_id=owner_principal_id,
                created_at=created_at,
                updated_at=now,
            )
            self._conn.execute(
                """
                INSERT INTO session_document_idempotency (
                    tenant_id, owner_principal_id, session_id, doc_id,
                    idempotency_key, request_digest, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    owner_principal_id,
                    session_id,
                    clean_doc,
                    clean_idem,
                    req_digest,
                    json.dumps(rec.to_dict(), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                    now,
                ),
            )
            # Prune oldest idempotency records beyond bounded retention cap
            idem_count = int(
                self._conn.execute(
                    'SELECT COUNT(*) FROM session_document_idempotency WHERE tenant_id = ? AND session_id = ?',
                    (tenant_id, session_id),
                ).fetchone()[0]
            )
            if idem_count > MAX_IDEMPOTENCY_RECORDS_PER_SESSION:
                overflow = idem_count - MAX_IDEMPOTENCY_RECORDS_PER_SESSION
                self._conn.execute(
                    """
                    DELETE FROM session_document_idempotency
                    WHERE rowid IN (
                        SELECT rowid FROM session_document_idempotency
                        WHERE tenant_id = ? AND session_id = ?
                        ORDER BY created_at ASC, rowid ASC
                        LIMIT ?
                    )
                    """,
                    (tenant_id, session_id, overflow),
                )
            return rec, False

    def list_actions(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[SessionActionRecord]:
        now = int(time.time())
        with self._read_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            rows = self._conn.execute(
                """
                SELECT * FROM session_actions
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                ORDER BY created_at DESC, action_id ASC
                """,
                (tenant_id, owner_principal_id, session_id),
            ).fetchall()
            return [self._row_to_action(r, now=now) for r in rows]

    def get_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        owner_principal_id: Optional[str] = None,
    ) -> Optional[SessionActionRecord]:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        with self._read_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            if owner_principal_id is not None:
                row = self._conn.execute(
                    """
                    SELECT * FROM session_actions
                    WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (tenant_id, owner_principal_id, session_id, clean_aid),
                ).fetchone()
            else:
                row = self._conn.execute(
                    """
                    SELECT * FROM session_actions
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (tenant_id, session_id, clean_aid),
                ).fetchone()
            return self._row_to_action(row, now=now) if row is not None else None

    def create_action(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        action_type: str,
        idempotency_key: str,
        payload: Dict[str, Any],
        app_id: Optional[str],
        branch_leaf_id: Optional[str],
        target_id: Optional[str] = None,
        doc_id: Optional[str] = None,
        expected_revision: Optional[int] = None,
        expected_branch_leaf_id: Optional[str] = None,
        requires_approval: bool = False,
        enforce_sod: bool = False,
        ttl_seconds: Optional[int] = None,
    ) -> Tuple[SessionActionRecord, bool]:
        clean_type = validate_action_type(action_type)
        clean_idem = validate_idempotency_key(idempotency_key)
        clean_target = validate_optional_target_id(target_id)
        clean_doc = validate_doc_id(doc_id) if doc_id is not None else None
        clean_rev = (
            validate_non_negative_int(expected_revision, 'action-invalid-expected-revision')
            if expected_revision is not None
            else None
        )
        if clean_rev is not None and clean_doc is None:
            raise SessionActionValidationError('action-expected-revision-requires-doc-id')
        clean_ttl = validate_ttl_seconds(ttl_seconds)
        eff_approval, eff_sod, policy_version = resolve_effective_action_policy(
            clean_type,
            requested_requires_approval=requires_approval,
            requested_enforce_sod=enforce_sod,
        )
        canonical_json, payload_digest = canonicalize_json_payload(
            payload,
            max_bytes=MAX_ACTION_PAYLOAD_BYTES,
            error_code='action-invalid-payload',
        )
        req_digest = compute_canonical_digest(
            {
                'action_type': clean_type,
                'target_id': clean_target,
                'doc_id': clean_doc,
                'expected_revision': clean_rev,
                'expected_branch_leaf_id': expected_branch_leaf_id,
                'app_id': app_id,
                'requires_approval': eff_approval,
                'enforce_sod': eff_sod,
                'policy_version': policy_version,
                'ttl_seconds': clean_ttl,
                'payload_digest': payload_digest,
            }
        )
        now = int(time.time())
        with self._write_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            existing = self._conn.execute(
                """
                SELECT * FROM session_actions
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND idempotency_key = ?
                """,
                (tenant_id, owner_principal_id, session_id, clean_idem),
            ).fetchone()
            if existing is not None:
                if str(existing['request_digest']) != req_digest:
                    raise SessionActionConflictError('idempotency-key-payload-mismatch')
                return self._row_to_action(existing, now=now), True

            if expected_branch_leaf_id is not None and expected_branch_leaf_id != branch_leaf_id:
                raise SessionActionConflictError(
                    'branch-leaf-conflict',
                    detail={'current_branch_leaf_id': branch_leaf_id},
                )

            if clean_doc is not None and clean_rev is not None:
                doc_row = self._conn.execute(
                    """
                    SELECT revision FROM session_structured_documents
                    WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND doc_id = ?
                    """,
                    (tenant_id, owner_principal_id, session_id, clean_doc),
                ).fetchone()
                cur_doc_rev = int(doc_row['revision']) if doc_row is not None else 0
                if cur_doc_rev != clean_rev:
                    raise SessionActionConflictError(
                        'action-document-revision-conflict',
                        detail={'current_revision': cur_doc_rev},
                    )

            act_count = int(
                self._conn.execute(
                    'SELECT COUNT(*) FROM session_actions WHERE tenant_id = ? AND session_id = ?',
                    (tenant_id, session_id),
                ).fetchone()[0]
            )
            if act_count >= MAX_ACTIONS_PER_SESSION:
                raise SessionActionConflictError('session-action-limit-exceeded')

            aid = generate_action_id()
            status = 'awaiting_approval' if eff_approval else 'approved'
            expires_at = now + clean_ttl
            self._conn.execute(
                """
                INSERT INTO session_actions (
                    tenant_id, owner_principal_id, session_id, action_id, action_type,
                    target_id, doc_id, expected_revision, app_id, branch_leaf_id,
                    expected_branch_leaf_id, policy_version, idempotency_key, request_digest,
                    status, requires_approval, enforce_sod, payload_json, payload_digest,
                    approval_token_sha256, requester_principal_id, approved_by_principal_id,
                    approved_at, consumed_by_principal_id, consumed_at, terminal_reason,
                    ttl_seconds, created_at, updated_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, NULL, NULL, NULL, NULL, '', ?, ?, ?, ?)
                """,
                (
                    tenant_id,
                    owner_principal_id,
                    session_id,
                    aid,
                    clean_type,
                    clean_target,
                    clean_doc,
                    clean_rev,
                    app_id,
                    branch_leaf_id,
                    expected_branch_leaf_id,
                    policy_version,
                    clean_idem,
                    req_digest,
                    status,
                    int(eff_approval),
                    int(eff_sod),
                    canonical_json,
                    payload_digest,
                    owner_principal_id,
                    clean_ttl,
                    now,
                    now,
                    expires_at,
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, aid),
            ).fetchone()
            return self._row_to_action(row, now=now), False

    def approve_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        approver_principal_id: str,
        allow_cross_principal_sod: bool = False,
        reason: str = '',
    ) -> Tuple[SessionActionRecord, str]:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        expired_now = False
        result: Optional[Tuple[SessionActionRecord, str]] = None
        with self._write_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            row = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, clean_aid),
            ).fetchone()
            if row is None:
                raise SessionActionNotFoundError('action-not-found')

            requester = str(row['requester_principal_id'])
            enforce_sod = bool(row['enforce_sod'])
            if enforce_sod:
                if not allow_cross_principal_sod:
                    raise SessionActionForbiddenError('action-sod-rbac-required')
                if approver_principal_id == requester:
                    raise SessionActionForbiddenError('action-sod-violation')
            else:
                if approver_principal_id != requester:
                    raise SessionActionForbiddenError('action-owner-mismatch')

            status = str(row['status'])
            expires_at = int(row['expires_at'])
            if status not in ACTION_TERMINAL_STATES and now >= expires_at:
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'expired', approval_token_sha256 = NULL, terminal_reason = 'expired', updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (now, tenant_id, session_id, clean_aid),
                )
                expired_now = True
            else:
                if status != 'awaiting_approval':
                    raise SessionActionConflictError(f'action-invalid-transition:{status}->approved')

                raw_token = generate_approval_token()
                token_hash = hash_approval_token(raw_token)
                clean_reason = str(reason or '').strip()[:256]
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'approved', approval_token_sha256 = ?,
                        approved_by_principal_id = ?, approved_at = ?,
                        terminal_reason = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (token_hash, approver_principal_id, now, clean_reason, now, tenant_id, session_id, clean_aid),
                )
                updated = self._conn.execute(
                    'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                    (tenant_id, session_id, clean_aid),
                ).fetchone()
                result = (self._row_to_action(updated, now=now), raw_token)
        if expired_now:
            raise SessionActionConflictError('action-expired')
        assert result is not None
        return result

    def reject_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        actor_principal_id: str,
        allow_cross_principal_sod: bool = False,
        reason: str = '',
    ) -> SessionActionRecord:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        expired_now = False
        result: Optional[SessionActionRecord] = None
        with self._write_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            row = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, clean_aid),
            ).fetchone()
            if row is None:
                raise SessionActionNotFoundError('action-not-found')
            requester = str(row['requester_principal_id'])
            enforce_sod = bool(row['enforce_sod'])
            if actor_principal_id != requester:
                if not (enforce_sod and allow_cross_principal_sod):
                    raise SessionActionForbiddenError('action-owner-mismatch')
            status = str(row['status'])
            if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'expired', approval_token_sha256 = NULL, terminal_reason = 'expired', updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (now, tenant_id, session_id, clean_aid),
                )
                expired_now = True
            else:
                if status != 'awaiting_approval':
                    raise SessionActionConflictError(f'action-invalid-transition:{status}->rejected')
                clean_reason = str(reason or 'rejected').strip()[:256]
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'rejected', approval_token_sha256 = NULL,
                        terminal_reason = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (clean_reason, now, tenant_id, session_id, clean_aid),
                )
                updated = self._conn.execute(
                    'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                    (tenant_id, session_id, clean_aid),
                ).fetchone()
                result = self._row_to_action(updated, now=now)
        if expired_now:
            raise SessionActionConflictError('action-expired')
        assert result is not None
        return result

    def cancel_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        actor_principal_id: str,
        allow_approver_cancel: bool = False,
        reason: str = '',
    ) -> SessionActionRecord:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        expired_now = False
        result: Optional[SessionActionRecord] = None
        with self._write_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            row = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, clean_aid),
            ).fetchone()
            if row is None:
                raise SessionActionNotFoundError('action-not-found')
            requester = str(row['requester_principal_id'])
            approver = str(row['approved_by_principal_id']) if row['approved_by_principal_id'] is not None else None
            if actor_principal_id != requester:
                if not (allow_approver_cancel and (approver == actor_principal_id or bool(row['enforce_sod']))):
                    raise SessionActionForbiddenError('action-owner-mismatch')
            status = str(row['status'])
            if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'expired', approval_token_sha256 = NULL, terminal_reason = 'expired', updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (now, tenant_id, session_id, clean_aid),
                )
                expired_now = True
            else:
                if status in ACTION_TERMINAL_STATES:
                    raise SessionActionConflictError(f'action-invalid-transition:{status}->cancelled')
                clean_reason = str(reason or 'cancelled').strip()[:256]
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'cancelled', approval_token_sha256 = NULL,
                        terminal_reason = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (clean_reason, now, tenant_id, session_id, clean_aid),
                )
                updated = self._conn.execute(
                    'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                    (tenant_id, session_id, clean_aid),
                ).fetchone()
                result = self._row_to_action(updated, now=now)
        if expired_now:
            raise SessionActionConflictError('action-expired')
        assert result is not None
        return result

    def consume_action(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        action_id: str,
        approval_token: Optional[str],
        live_app_id: Optional[str],
        live_branch_leaf_id: Optional[str],
        expected_action_type: Optional[str] = None,
        expected_payload_digest: Optional[str] = None,
        expected_target_id: Optional[str] = None,
        require_explicit_approval: bool = False,
    ) -> SessionActionRecord:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        expired_now = False
        result: Optional[SessionActionRecord] = None
        with self._write_tx():
            self._assert_not_erased_in_tx(tenant_id, session_id)
            row = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, clean_aid),
            ).fetchone()
            if row is None:
                raise SessionActionNotFoundError('action-not-found')
            if str(row['owner_principal_id']) != owner_principal_id:
                raise SessionActionForbiddenError('action-owner-mismatch')

            status = str(row['status'])
            if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'expired', approval_token_sha256 = NULL, terminal_reason = 'expired', updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (now, tenant_id, session_id, clean_aid),
                )
                expired_now = True
            else:
                if status == 'consumed':
                    raise SessionActionConflictError('action-already-consumed')
                if status == 'awaiting_approval':
                    raise SessionActionForbiddenError('action-approval-required')
                if status != 'approved':
                    raise SessionActionConflictError(f'action-not-consumable:{status}')

                bound_app = str(row['app_id']) if row['app_id'] is not None else None
                if bound_app != live_app_id:
                    raise SessionActionConflictError('action-app-binding-mismatch')

                exp_branch = str(row['expected_branch_leaf_id']) if row['expected_branch_leaf_id'] is not None else None
                if exp_branch is not None and exp_branch != live_branch_leaf_id:
                    raise SessionActionConflictError('action-branch-binding-mismatch')

                if expected_action_type is not None and str(row['action_type']) != expected_action_type:
                    raise SessionActionConflictError('action-type-mismatch')
                if expected_payload_digest is not None and str(row['payload_digest']) != expected_payload_digest:
                    raise SessionActionConflictError('action-payload-digest-mismatch')
                bound_target = str(row['target_id']) if row['target_id'] is not None else None
                if expected_target_id is not None and bound_target != expected_target_id:
                    raise SessionActionConflictError('action-target-mismatch')

                if require_explicit_approval:
                    if not bool(row['requires_approval']) or row['approved_by_principal_id'] is None:
                        raise SessionActionForbiddenError('action-approval-required')
                if bool(row['requires_approval']) or require_explicit_approval:
                    clean_tok = validate_approval_token_format(approval_token)
                    stored_hash = str(row['approval_token_sha256'] or '')
                    if not stored_hash or not hmac.compare_digest(hash_approval_token(clean_tok), stored_hash):
                        raise SessionActionForbiddenError('action-invalid-approval-token')

                if row['doc_id'] is not None and row['expected_revision'] is not None:
                    doc_row = self._conn.execute(
                        """
                        SELECT revision FROM session_structured_documents
                        WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ? AND doc_id = ?
                        """,
                        (tenant_id, owner_principal_id, session_id, str(row['doc_id'])),
                    ).fetchone()
                    cur_doc_rev = int(doc_row['revision']) if doc_row is not None else 0
                    if cur_doc_rev != int(row['expected_revision']):
                        raise SessionActionConflictError(
                            'action-document-revision-drift',
                            detail={'current_revision': cur_doc_rev, 'expected_revision': int(row['expected_revision'])},
                        )

                self._conn.execute(
                    """
                    UPDATE session_actions
                    SET status = 'consumed', approval_token_sha256 = NULL,
                        consumed_by_principal_id = ?, consumed_at = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND action_id = ?
                    """,
                    (owner_principal_id, now, now, tenant_id, session_id, clean_aid),
                )
                updated = self._conn.execute(
                    'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                    (tenant_id, session_id, clean_aid),
                ).fetchone()
                result = self._row_to_action(updated, now=now)
        if expired_now:
            raise SessionActionConflictError('action-expired')
        assert result is not None
        return result

    def mark_action_execution_failed(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        reason: str,
    ) -> Optional[SessionActionRecord]:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        clean_reason = str(reason or 'execution-failed').strip()[:256]
        with self._write_tx():
            row = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, clean_aid),
            ).fetchone()
            if row is None or str(row['status']) != 'consumed':
                return None
            self._conn.execute(
                """
                UPDATE session_actions
                SET status = 'execution_failed', terminal_reason = ?, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND action_id = ? AND status = 'consumed'
                """,
                (clean_reason, now, tenant_id, session_id, clean_aid),
            )
            updated = self._conn.execute(
                'SELECT * FROM session_actions WHERE tenant_id = ? AND session_id = ? AND action_id = ?',
                (tenant_id, session_id, clean_aid),
            ).fetchone()
            return self._row_to_action(updated, now=now) if updated is not None else None

    def erase_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'session-erased',
    ) -> SessionErasureReport:
        now = int(time.time())
        clean_reason = str(reason or 'session-erased').strip()[:256]
        barrier_written = False
        purged_docs = 0
        purged_idem = 0
        purged_acts = 0
        try:
            with self._lock:
                # Pre-check BEFORE any DELETE so a disabled `secure_delete` or non-WAL disk DB
                # never deletes rows into unzeroed freed pages (preventing false-positive retry).
                sd_pre = self._conn.execute('PRAGMA secure_delete').fetchone()
                if sd_pre is None or int(sd_pre[0]) != 1:
                    return SessionErasureReport(
                        ok=False,
                        barrier_written=False,
                        purged_documents=0,
                        purged_idempotency=0,
                        purged_actions=0,
                        error='secure-delete-disabled',
                    )
                jm_pre_row = self._conn.execute('PRAGMA journal_mode').fetchone()
                jm_pre = str(jm_pre_row[0]).lower() if jm_pre_row is not None else ''
                is_memory_db = str(self._path) == ':memory:'
                if not is_memory_db and jm_pre != 'wal':
                    return SessionErasureReport(
                        ok=False,
                        barrier_written=False,
                        purged_documents=0,
                        purged_idempotency=0,
                        purged_actions=0,
                        error='wal-mode-required',
                    )
                with self._write_tx():
                    self._conn.execute(
                        """
                        INSERT INTO session_erased_barriers (tenant_id, session_id, erased_at, reason)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT (tenant_id, session_id) DO UPDATE SET erased_at = excluded.erased_at, reason = excluded.reason
                        """,
                        (tenant_id, session_id, now, clean_reason),
                    )
                    d_cur = self._conn.execute(
                        'DELETE FROM session_structured_documents WHERE tenant_id = ? AND session_id = ?',
                        (tenant_id, session_id),
                    )
                    i_cur = self._conn.execute(
                        'DELETE FROM session_document_idempotency WHERE tenant_id = ? AND session_id = ?',
                        (tenant_id, session_id),
                    )
                    a_cur = self._conn.execute(
                        'DELETE FROM session_actions WHERE tenant_id = ? AND session_id = ?',
                        (tenant_id, session_id),
                    )
                    purged_docs = max(0, int(d_cur.rowcount))
                    purged_idem = max(0, int(i_cur.rowcount))
                    purged_acts = max(0, int(a_cur.rowcount))
                barrier_written = True
                # Post-check: verify `secure_delete` remained ON and flush/truncate SQLite WAL frames.
                sd_post = self._conn.execute('PRAGMA secure_delete').fetchone()
                if sd_post is None or int(sd_post[0]) != 1:
                    return SessionErasureReport(
                        ok=False,
                        barrier_written=True,
                        purged_documents=purged_docs,
                        purged_idempotency=purged_idem,
                        purged_actions=purged_acts,
                        error='secure-delete-disabled',
                    )
                if jm_pre == 'wal':
                    chk = self._conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
                    if (
                        chk is None
                        or len(chk) != 3
                        or int(chk[0]) != 0
                        or int(chk[1]) < 0
                        or int(chk[2]) < 0
                        or int(chk[2]) < int(chk[1])
                    ):
                        return SessionErasureReport(
                            ok=False,
                            barrier_written=True,
                            purged_documents=purged_docs,
                            purged_idempotency=purged_idem,
                            purged_actions=purged_acts,
                            error='wal-checkpoint-busy',
                        )
            return SessionErasureReport(
                ok=True,
                barrier_written=True,
                purged_documents=purged_docs,
                purged_idempotency=purged_idem,
                purged_actions=purged_acts,
            )
        except Exception as exc:
            return SessionErasureReport(
                ok=False,
                barrier_written=barrier_written,
                purged_documents=purged_docs if barrier_written else 0,
                purged_idempotency=purged_idem if barrier_written else 0,
                purged_actions=purged_acts if barrier_written else 0,
                error=f'store-error:{type(exc).__name__}',
            )


class PostgresSessionActionStore:
    """PostgreSQL 18 multi-replica implementation of `SessionActionStorePort` (optional `asyncpg`).

    Uses Veronica's shared `PostgresRuntimeLoop.acquire_pool(..., profile='runtime')`,
    `handle.get_pool()`, and `runtime_loop.run(...)`, plus per-session `pg_advisory_xact_lock`
    inside every mutating transaction so concurrent first-create, optimistic CAS, idempotent
    replay, single-use token consumption, and BP03R2 erasure barriers serialize cleanly.
    """

    def __init__(
        self,
        dsn: str,
        *,
        pool_handle: Optional[PostgresPoolHandle] = None,
        pool_factory: Optional[Any] = None,
        command_timeout: float = 30.0,
    ) -> None:
        self._dsn = str(dsn).strip()
        if not self._dsn:
            raise ValueError('session-action-postgres-invalid-dsn')
        self._command_timeout = max(1.0, float(command_timeout))
        self._runtime_loop = get_postgres_runtime_loop()
        self._owns_pool = pool_handle is None
        self._pool_handle: Optional[PostgresPoolHandle] = (
            pool_handle
            if pool_handle is not None
            else self._runtime_loop.acquire_pool(
                self._dsn,
                profile='runtime',
                command_timeout=self._command_timeout,
                pool_factory=pool_factory,
            )
        )
        self._closed = False
        self._close_lock = threading.Lock()
        self._schema_ready = False
        self._schema_async_lock: Optional[asyncio.Lock] = None

    def _run(self, coro: Any) -> Any:
        if self._closed or self._pool_handle is None:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('session-action-store-closed')
        return self._runtime_loop.run(coro, timeout=self._command_timeout)

    async def _acquire_pool(self) -> Any:
        handle = self._pool_handle
        if handle is None:
            raise RuntimeError('session-action-store-closed')
        return await handle.get_pool()

    async def _ensure_schema(self, conn: Any) -> None:
        if self._schema_ready:
            return
        if self._schema_async_lock is None:
            self._schema_async_lock = asyncio.Lock()
        async with self._schema_async_lock:
            if self._schema_ready:
                return
            schema_lock_key = _pg_lock_key('cap03_schema', 'global', 'ddl')
            async with conn.transaction():
                await conn.execute('SELECT pg_advisory_xact_lock($1)', schema_lock_key)
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS session_erased_barriers (
                        tenant_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        erased_at BIGINT NOT NULL,
                        reason TEXT NOT NULL DEFAULT '',
                        PRIMARY KEY (tenant_id, session_id)
                    );
                    CREATE TABLE IF NOT EXISTS session_structured_documents (
                        tenant_id TEXT NOT NULL,
                        owner_principal_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        doc_id TEXT NOT NULL,
                        document_type TEXT NOT NULL,
                        revision BIGINT NOT NULL,
                        app_id TEXT,
                        last_branch_leaf_id TEXT,
                        session_version BIGINT NOT NULL DEFAULT 0,
                        payload_json TEXT NOT NULL,
                        payload_digest TEXT NOT NULL,
                        updated_by_principal_id TEXT NOT NULL,
                        created_at BIGINT NOT NULL,
                        updated_at BIGINT NOT NULL,
                        PRIMARY KEY (tenant_id, owner_principal_id, session_id, doc_id)
                    );
                    CREATE TABLE IF NOT EXISTS session_document_idempotency (
                        tenant_id TEXT NOT NULL,
                        owner_principal_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        doc_id TEXT NOT NULL,
                        idempotency_key TEXT NOT NULL,
                        request_digest TEXT NOT NULL,
                        response_json TEXT NOT NULL,
                        created_at BIGINT NOT NULL,
                        PRIMARY KEY (tenant_id, owner_principal_id, session_id, doc_id, idempotency_key)
                    );
                    CREATE TABLE IF NOT EXISTS session_actions (
                        tenant_id TEXT NOT NULL,
                        owner_principal_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        action_id TEXT NOT NULL,
                        action_type TEXT NOT NULL,
                        target_id TEXT,
                        doc_id TEXT,
                        expected_revision BIGINT,
                        app_id TEXT,
                        branch_leaf_id TEXT,
                        expected_branch_leaf_id TEXT,
                        policy_version TEXT NOT NULL,
                        idempotency_key TEXT NOT NULL,
                        request_digest TEXT NOT NULL,
                        status TEXT NOT NULL,
                        requires_approval BOOLEAN NOT NULL,
                        enforce_sod BOOLEAN NOT NULL,
                        payload_json TEXT NOT NULL,
                        payload_digest TEXT NOT NULL,
                        approval_token_sha256 TEXT,
                        requester_principal_id TEXT NOT NULL,
                        approved_by_principal_id TEXT,
                        approved_at BIGINT,
                        consumed_by_principal_id TEXT,
                        consumed_at BIGINT,
                        terminal_reason TEXT NOT NULL DEFAULT '',
                        ttl_seconds BIGINT NOT NULL,
                        created_at BIGINT NOT NULL,
                        updated_at BIGINT NOT NULL,
                        expires_at BIGINT NOT NULL,
                        PRIMARY KEY (tenant_id, session_id, action_id),
                        UNIQUE (tenant_id, owner_principal_id, session_id, idempotency_key)
                    );
                    """
                )
            self._schema_ready = True

    def close(self) -> None:
        with self._close_lock:
            if self._closed:
                return
            self._closed = True
            handle = self._pool_handle if self._owns_pool else None
            self._pool_handle = None
        if handle is not None:
            handle.close()

    def is_session_erased(self, *, tenant_id: str, session_id: str) -> bool:
        async def _op() -> bool:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                row = await conn.fetchrow(
                    'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id,
                    session_id,
                )
                return row is not None

        return bool(self._run(_op()))

    def list_documents(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[StructuredDocumentRecord]:
        async def _op() -> List[StructuredDocumentRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                if await conn.fetchrow(
                    'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id,
                    session_id,
                ):
                    raise SessionActionErasedError('session-erased')
                rows = await conn.fetch(
                    """
                    SELECT * FROM session_structured_documents
                    WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                    ORDER BY updated_at DESC, doc_id ASC
                    """,
                    tenant_id,
                    owner_principal_id,
                    session_id,
                )
                return [SqliteSessionActionStore._row_to_doc(r) for r in rows]

        return self._run(_op())

    def get_document(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        doc_id: str,
    ) -> Optional[StructuredDocumentRecord]:
        clean_doc = validate_doc_id(doc_id)

        async def _op() -> Optional[StructuredDocumentRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                if await conn.fetchrow(
                    'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id,
                    session_id,
                ):
                    raise SessionActionErasedError('session-erased')
                row = await conn.fetchrow(
                    """
                    SELECT * FROM session_structured_documents
                    WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3 AND doc_id = $4
                    """,
                    tenant_id,
                    owner_principal_id,
                    session_id,
                    clean_doc,
                )
                return SqliteSessionActionStore._row_to_doc(row) if row is not None else None

        return self._run(_op())

    def put_document(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        doc_id: str,
        document_type: str,
        expected_revision: int,
        idempotency_key: str,
        payload: Dict[str, Any],
        app_id: Optional[str],
        branch_leaf_id: Optional[str],
        expected_branch_leaf_id: Optional[str],
        session_version: int,
        if_match: Optional[str] = None,
    ) -> Tuple[StructuredDocumentRecord, bool]:
        clean_doc = validate_doc_id(doc_id)
        clean_type = validate_document_type(document_type)
        clean_rev = validate_non_negative_int(expected_revision, 'document-invalid-expected-revision')
        clean_idem = validate_idempotency_key(idempotency_key)
        clean_if_match = validate_strong_if_match(if_match)
        canonical_json, payload_digest = canonicalize_json_payload(
            payload,
            max_bytes=MAX_DOCUMENT_PAYLOAD_BYTES,
            error_code='document-invalid-payload',
        )
        req_digest = compute_canonical_digest(
            {
                'doc_id': clean_doc,
                'document_type': clean_type,
                'expected_revision': clean_rev,
                'expected_branch_leaf_id': expected_branch_leaf_id,
                'if_match': clean_if_match,
                'app_id': app_id,
                'payload_digest': payload_digest,
            }
        )
        now = int(time.time())
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> Tuple[StructuredDocumentRecord, bool]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    if await conn.fetchrow(
                        'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise SessionActionErasedError('session-erased')
                    idem_row = await conn.fetchrow(
                        """
                        SELECT request_digest, response_json FROM session_document_idempotency
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                          AND doc_id = $4 AND idempotency_key = $5
                        """,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_doc,
                        clean_idem,
                    )
                    if idem_row is not None:
                        if str(idem_row['request_digest']) != req_digest:
                            raise SessionActionConflictError('idempotency-key-payload-mismatch')
                        snap = json.loads(idem_row['response_json'])
                        return (
                            StructuredDocumentRecord(
                                tenant_id=tenant_id,
                                owner_principal_id=owner_principal_id,
                                session_id=session_id,
                                doc_id=str(snap['doc_id']),
                                document_type=str(snap['document_type']),
                                revision=int(snap['revision']),
                                app_id=snap.get('app_id'),
                                last_branch_leaf_id=snap.get('last_branch_leaf_id'),
                                session_version=int(snap.get('session_version', 0)),
                                payload=snap['payload'],
                                payload_digest=str(snap['payload_digest']),
                                updated_by_principal_id=str(snap['updated_by_principal_id']),
                                created_at=int(snap['created_at']),
                                updated_at=int(snap['updated_at']),
                            ),
                            True,
                        )
                    if expected_branch_leaf_id is not None and expected_branch_leaf_id != branch_leaf_id:
                        raise SessionActionConflictError(
                            'branch-leaf-conflict',
                            detail={'current_branch_leaf_id': branch_leaf_id},
                        )
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM session_structured_documents
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3 AND doc_id = $4
                        FOR UPDATE
                        """,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_doc,
                    )
                    current_rev = int(existing['revision']) if existing is not None else 0
                    current_digest = str(existing['payload_digest']) if existing is not None else ''
                    if not _matches_if_match(clean_if_match, current_rev, current_digest):
                        raise SessionActionPreconditionFailedError(
                            'document-if-match-failed',
                            detail={'current_revision': current_rev, 'current_digest': current_digest},
                        )
                    if clean_rev != current_rev:
                        raise SessionActionConflictError(
                            'revision-conflict',
                            detail={'current_revision': current_rev, 'current_digest': current_digest},
                        )
                    if existing is None:
                        cnt = int(
                            await conn.fetchval(
                                """
                                SELECT COUNT(*) FROM session_structured_documents
                                WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                                """,
                                tenant_id,
                                owner_principal_id,
                                session_id,
                            )
                        )
                        if cnt >= MAX_DOCUMENTS_PER_SESSION:
                            raise SessionActionConflictError('session-document-limit-exceeded')
                        new_rev = 1
                        created_at = now
                        inserted = await conn.fetchrow(
                            """
                            INSERT INTO session_structured_documents (
                                tenant_id, owner_principal_id, session_id, doc_id, document_type,
                                revision, app_id, last_branch_leaf_id, session_version,
                                payload_json, payload_digest, updated_by_principal_id, created_at, updated_at
                            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
                            ON CONFLICT (tenant_id, owner_principal_id, session_id, doc_id) DO NOTHING
                            RETURNING revision
                            """,
                            tenant_id,
                            owner_principal_id,
                            session_id,
                            clean_doc,
                            clean_type,
                            new_rev,
                            app_id,
                            branch_leaf_id,
                            session_version,
                            canonical_json,
                            payload_digest,
                            owner_principal_id,
                            created_at,
                            now,
                        )
                        if inserted is None:
                            raise SessionActionConflictError('revision-conflict')
                    else:
                        new_rev = current_rev + 1
                        created_at = int(existing['created_at'])
                        await conn.execute(
                            """
                            UPDATE session_structured_documents
                            SET document_type = $1, revision = $2, app_id = $3, last_branch_leaf_id = $4,
                                session_version = $5, payload_json = $6, payload_digest = $7,
                                updated_by_principal_id = $8, updated_at = $9
                            WHERE tenant_id = $10 AND owner_principal_id = $11 AND session_id = $12 AND doc_id = $13
                            """,
                            clean_type,
                            new_rev,
                            app_id,
                            branch_leaf_id,
                            session_version,
                            canonical_json,
                            payload_digest,
                            owner_principal_id,
                            now,
                            tenant_id,
                            owner_principal_id,
                            session_id,
                            clean_doc,
                        )
                    rec = StructuredDocumentRecord(
                        tenant_id=tenant_id,
                        owner_principal_id=owner_principal_id,
                        session_id=session_id,
                        doc_id=clean_doc,
                        document_type=clean_type,
                        revision=new_rev,
                        app_id=app_id,
                        last_branch_leaf_id=branch_leaf_id,
                        session_version=session_version,
                        payload=json.loads(canonical_json),
                        payload_digest=payload_digest,
                        updated_by_principal_id=owner_principal_id,
                        created_at=created_at,
                        updated_at=now,
                    )
                    await conn.execute(
                        """
                        INSERT INTO session_document_idempotency (
                            tenant_id, owner_principal_id, session_id, doc_id,
                            idempotency_key, request_digest, response_json, created_at
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
                        """,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_doc,
                        clean_idem,
                        req_digest,
                        json.dumps(rec.to_dict(), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                        now,
                    )
                    return rec, False

        return self._run(_op())

    def list_actions(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[SessionActionRecord]:
        now = int(time.time())

        async def _op() -> List[SessionActionRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                if await conn.fetchrow(
                    'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id,
                    session_id,
                ):
                    raise SessionActionErasedError('session-erased')
                rows = await conn.fetch(
                    """
                    SELECT * FROM session_actions
                    WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                    ORDER BY created_at DESC, action_id ASC
                    """,
                    tenant_id,
                    owner_principal_id,
                    session_id,
                )
                return [SqliteSessionActionStore._row_to_action(r, now=now) for r in rows]

        return self._run(_op())

    def get_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        owner_principal_id: Optional[str] = None,
    ) -> Optional[SessionActionRecord]:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())

        async def _op() -> Optional[SessionActionRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                if await conn.fetchrow(
                    'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id,
                    session_id,
                ):
                    raise SessionActionErasedError('session-erased')
                if owner_principal_id is not None:
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM session_actions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3 AND action_id = $4
                        """,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_aid,
                    )
                else:
                    row = await conn.fetchrow(
                        'SELECT * FROM session_actions WHERE tenant_id = $1 AND session_id = $2 AND action_id = $3',
                        tenant_id,
                        session_id,
                        clean_aid,
                    )
                return SqliteSessionActionStore._row_to_action(row, now=now) if row is not None else None

        return self._run(_op())

    def create_action(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        action_type: str,
        idempotency_key: str,
        payload: Dict[str, Any],
        app_id: Optional[str],
        branch_leaf_id: Optional[str],
        target_id: Optional[str] = None,
        doc_id: Optional[str] = None,
        expected_revision: Optional[int] = None,
        expected_branch_leaf_id: Optional[str] = None,
        requires_approval: bool = False,
        enforce_sod: bool = False,
        ttl_seconds: Optional[int] = None,
    ) -> Tuple[SessionActionRecord, bool]:
        clean_type = validate_action_type(action_type)
        clean_idem = validate_idempotency_key(idempotency_key)
        clean_target = validate_optional_target_id(target_id)
        clean_doc = validate_doc_id(doc_id) if doc_id is not None else None
        clean_rev = (
            validate_non_negative_int(expected_revision, 'action-invalid-expected-revision')
            if expected_revision is not None
            else None
        )
        if clean_rev is not None and clean_doc is None:
            raise SessionActionValidationError('action-expected-revision-requires-doc-id')
        clean_ttl = validate_ttl_seconds(ttl_seconds)
        eff_approval, eff_sod, policy_version = resolve_effective_action_policy(
            clean_type,
            requested_requires_approval=requires_approval,
            requested_enforce_sod=enforce_sod,
        )
        canonical_json, payload_digest = canonicalize_json_payload(
            payload,
            max_bytes=MAX_ACTION_PAYLOAD_BYTES,
            error_code='action-invalid-payload',
        )
        req_digest = compute_canonical_digest(
            {
                'action_type': clean_type,
                'target_id': clean_target,
                'doc_id': clean_doc,
                'expected_revision': clean_rev,
                'expected_branch_leaf_id': expected_branch_leaf_id,
                'app_id': app_id,
                'requires_approval': eff_approval,
                'enforce_sod': eff_sod,
                'policy_version': policy_version,
                'ttl_seconds': clean_ttl,
                'payload_digest': payload_digest,
            }
        )
        now = int(time.time())
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> Tuple[SessionActionRecord, bool]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    if await conn.fetchrow(
                        'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise SessionActionErasedError('session-erased')
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM session_actions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3 AND idempotency_key = $4
                        """,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        clean_idem,
                    )
                    if existing is not None:
                        if str(existing['request_digest']) != req_digest:
                            raise SessionActionConflictError('idempotency-key-payload-mismatch')
                        return SqliteSessionActionStore._row_to_action(existing, now=now), True
                    if expected_branch_leaf_id is not None and expected_branch_leaf_id != branch_leaf_id:
                        raise SessionActionConflictError(
                            'branch-leaf-conflict',
                            detail={'current_branch_leaf_id': branch_leaf_id},
                        )
                    if clean_doc is not None and clean_rev is not None:
                        doc_row = await conn.fetchrow(
                            """
                            SELECT revision FROM session_structured_documents
                            WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3 AND doc_id = $4
                            """,
                            tenant_id,
                            owner_principal_id,
                            session_id,
                            clean_doc,
                        )
                        cur_rev = int(doc_row['revision']) if doc_row is not None else 0
                        if cur_rev != clean_rev:
                            raise SessionActionConflictError(
                                'action-document-revision-conflict',
                                detail={'current_revision': cur_rev},
                            )
                    cnt = int(
                        await conn.fetchval(
                            'SELECT COUNT(*) FROM session_actions WHERE tenant_id = $1 AND session_id = $2',
                            tenant_id,
                            session_id,
                        )
                    )
                    if cnt >= MAX_ACTIONS_PER_SESSION:
                        raise SessionActionConflictError('session-action-limit-exceeded')
                    aid = generate_action_id()
                    status = 'awaiting_approval' if eff_approval else 'approved'
                    expires_at = now + clean_ttl
                    row = await conn.fetchrow(
                        """
                        INSERT INTO session_actions (
                            tenant_id, owner_principal_id, session_id, action_id, action_type,
                            target_id, doc_id, expected_revision, app_id, branch_leaf_id,
                            expected_branch_leaf_id, policy_version, idempotency_key, request_digest,
                            status, requires_approval, enforce_sod, payload_json, payload_digest,
                            approval_token_sha256, requester_principal_id, approved_by_principal_id,
                            approved_at, consumed_by_principal_id, consumed_at, terminal_reason,
                            ttl_seconds, created_at, updated_at, expires_at
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,NULL,$20,NULL,NULL,NULL,NULL,'',$21,$22,$23,$24)
                        RETURNING *
                        """,
                        tenant_id,
                        owner_principal_id,
                        session_id,
                        aid,
                        clean_type,
                        clean_target,
                        clean_doc,
                        clean_rev,
                        app_id,
                        branch_leaf_id,
                        expected_branch_leaf_id,
                        policy_version,
                        clean_idem,
                        req_digest,
                        status,
                        eff_approval,
                        eff_sod,
                        canonical_json,
                        payload_digest,
                        owner_principal_id,
                        clean_ttl,
                        now,
                        now,
                        expires_at,
                    )
                    return SqliteSessionActionStore._row_to_action(row, now=now), False

        return self._run(_op())

    def approve_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        approver_principal_id: str,
        allow_cross_principal_sod: bool = False,
        reason: str = '',
    ) -> Tuple[SessionActionRecord, str]:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> Tuple[SessionActionRecord, str]:
            expired_now = False
            result: Optional[Tuple[SessionActionRecord, str]] = None
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    if await conn.fetchrow(
                        'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise SessionActionErasedError('session-erased')
                    row = await conn.fetchrow(
                        'SELECT * FROM session_actions WHERE tenant_id = $1 AND session_id = $2 AND action_id = $3 FOR UPDATE',
                        tenant_id,
                        session_id,
                        clean_aid,
                    )
                    if row is None:
                        raise SessionActionNotFoundError('action-not-found')
                    requester = str(row['requester_principal_id'])
                    enforce_sod = bool(row['enforce_sod'])
                    if enforce_sod:
                        if not allow_cross_principal_sod:
                            raise SessionActionForbiddenError('action-sod-rbac-required')
                        if approver_principal_id == requester:
                            raise SessionActionForbiddenError('action-sod-violation')
                    elif approver_principal_id != requester:
                        raise SessionActionForbiddenError('action-owner-mismatch')
                    status = str(row['status'])
                    if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                        await conn.execute(
                            """
                            UPDATE session_actions SET status = 'expired', approval_token_sha256 = NULL,
                                terminal_reason = 'expired', updated_at = $1
                            WHERE tenant_id = $2 AND session_id = $3 AND action_id = $4
                            """,
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        expired_now = True
                    else:
                        if status != 'awaiting_approval':
                            raise SessionActionConflictError(f'action-invalid-transition:{status}->approved')
                        raw_token = generate_approval_token()
                        token_hash = hash_approval_token(raw_token)
                        updated = await conn.fetchrow(
                            """
                            UPDATE session_actions
                            SET status = 'approved', approval_token_sha256 = $1,
                                approved_by_principal_id = $2, approved_at = $3,
                                terminal_reason = $4, updated_at = $5
                            WHERE tenant_id = $6 AND session_id = $7 AND action_id = $8
                            RETURNING *
                            """,
                            token_hash,
                            approver_principal_id,
                            now,
                            str(reason or '').strip()[:256],
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        result = (SqliteSessionActionStore._row_to_action(updated, now=now), raw_token)
            if expired_now:
                raise SessionActionConflictError('action-expired')
            assert result is not None
            return result

        return self._run(_op())

    def reject_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        actor_principal_id: str,
        allow_cross_principal_sod: bool = False,
        reason: str = '',
    ) -> SessionActionRecord:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> SessionActionRecord:
            expired_now = False
            result: Optional[SessionActionRecord] = None
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    if await conn.fetchrow(
                        'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise SessionActionErasedError('session-erased')
                    row = await conn.fetchrow(
                        'SELECT * FROM session_actions WHERE tenant_id = $1 AND session_id = $2 AND action_id = $3 FOR UPDATE',
                        tenant_id,
                        session_id,
                        clean_aid,
                    )
                    if row is None:
                        raise SessionActionNotFoundError('action-not-found')
                    if actor_principal_id != str(row['requester_principal_id']):
                        if not (bool(row['enforce_sod']) and allow_cross_principal_sod):
                            raise SessionActionForbiddenError('action-owner-mismatch')
                    status = str(row['status'])
                    if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                        await conn.execute(
                            """
                            UPDATE session_actions SET status = 'expired', approval_token_sha256 = NULL,
                                terminal_reason = 'expired', updated_at = $1
                            WHERE tenant_id = $2 AND session_id = $3 AND action_id = $4
                            """,
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        expired_now = True
                    else:
                        if status != 'awaiting_approval':
                            raise SessionActionConflictError(f'action-invalid-transition:{status}->rejected')
                        updated = await conn.fetchrow(
                            """
                            UPDATE session_actions
                            SET status = 'rejected', approval_token_sha256 = NULL,
                                terminal_reason = $1, updated_at = $2
                            WHERE tenant_id = $3 AND session_id = $4 AND action_id = $5
                            RETURNING *
                            """,
                            str(reason or 'rejected').strip()[:256],
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        result = SqliteSessionActionStore._row_to_action(updated, now=now)
            if expired_now:
                raise SessionActionConflictError('action-expired')
            assert result is not None
            return result

        return self._run(_op())

    def cancel_action(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        actor_principal_id: str,
        allow_approver_cancel: bool = False,
        reason: str = '',
    ) -> SessionActionRecord:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> SessionActionRecord:
            expired_now = False
            result: Optional[SessionActionRecord] = None
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    if await conn.fetchrow(
                        'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise SessionActionErasedError('session-erased')
                    row = await conn.fetchrow(
                        'SELECT * FROM session_actions WHERE tenant_id = $1 AND session_id = $2 AND action_id = $3 FOR UPDATE',
                        tenant_id,
                        session_id,
                        clean_aid,
                    )
                    if row is None:
                        raise SessionActionNotFoundError('action-not-found')
                    requester = str(row['requester_principal_id'])
                    approver = str(row['approved_by_principal_id']) if row['approved_by_principal_id'] is not None else None
                    if actor_principal_id != requester:
                        if not (allow_approver_cancel and (approver == actor_principal_id or bool(row['enforce_sod']))):
                            raise SessionActionForbiddenError('action-owner-mismatch')
                    status = str(row['status'])
                    if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                        await conn.execute(
                            """
                            UPDATE session_actions SET status = 'expired', approval_token_sha256 = NULL,
                                terminal_reason = 'expired', updated_at = $1
                            WHERE tenant_id = $2 AND session_id = $3 AND action_id = $4
                            """,
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        expired_now = True
                    else:
                        if status in ACTION_TERMINAL_STATES:
                            raise SessionActionConflictError(f'action-invalid-transition:{status}->cancelled')
                        updated = await conn.fetchrow(
                            """
                            UPDATE session_actions
                            SET status = 'cancelled', approval_token_sha256 = NULL,
                                terminal_reason = $1, updated_at = $2
                            WHERE tenant_id = $3 AND session_id = $4 AND action_id = $5
                            RETURNING *
                            """,
                            str(reason or 'cancelled').strip()[:256],
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        result = SqliteSessionActionStore._row_to_action(updated, now=now)
            if expired_now:
                raise SessionActionConflictError('action-expired')
            assert result is not None
            return result

        return self._run(_op())

    def consume_action(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        action_id: str,
        approval_token: Optional[str],
        live_app_id: Optional[str],
        live_branch_leaf_id: Optional[str],
        expected_action_type: Optional[str] = None,
        expected_payload_digest: Optional[str] = None,
        expected_target_id: Optional[str] = None,
        require_explicit_approval: bool = False,
    ) -> SessionActionRecord:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> SessionActionRecord:
            expired_now = False
            result: Optional[SessionActionRecord] = None
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    if await conn.fetchrow(
                        'SELECT 1 FROM session_erased_barriers WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise SessionActionErasedError('session-erased')
                    row = await conn.fetchrow(
                        'SELECT * FROM session_actions WHERE tenant_id = $1 AND session_id = $2 AND action_id = $3 FOR UPDATE',
                        tenant_id,
                        session_id,
                        clean_aid,
                    )
                    if row is None:
                        raise SessionActionNotFoundError('action-not-found')
                    if str(row['owner_principal_id']) != owner_principal_id:
                        raise SessionActionForbiddenError('action-owner-mismatch')
                    status = str(row['status'])
                    if status not in ACTION_TERMINAL_STATES and now >= int(row['expires_at']):
                        await conn.execute(
                            """
                            UPDATE session_actions SET status = 'expired', approval_token_sha256 = NULL,
                                terminal_reason = 'expired', updated_at = $1
                            WHERE tenant_id = $2 AND session_id = $3 AND action_id = $4
                            """,
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        expired_now = True
                    else:
                        if status == 'consumed':
                            raise SessionActionConflictError('action-already-consumed')
                        if status == 'awaiting_approval':
                            raise SessionActionForbiddenError('action-approval-required')
                        if status != 'approved':
                            raise SessionActionConflictError(f'action-not-consumable:{status}')
                        bound_app = str(row['app_id']) if row['app_id'] is not None else None
                        if bound_app != live_app_id:
                            raise SessionActionConflictError('action-app-binding-mismatch')
                        exp_branch = str(row['expected_branch_leaf_id']) if row['expected_branch_leaf_id'] is not None else None
                        if exp_branch is not None and exp_branch != live_branch_leaf_id:
                            raise SessionActionConflictError('action-branch-binding-mismatch')
                        if expected_action_type is not None and str(row['action_type']) != expected_action_type:
                            raise SessionActionConflictError('action-type-mismatch')
                        if expected_payload_digest is not None and str(row['payload_digest']) != expected_payload_digest:
                            raise SessionActionConflictError('action-payload-digest-mismatch')
                        bound_target = str(row['target_id']) if row['target_id'] is not None else None
                        if expected_target_id is not None and bound_target != expected_target_id:
                            raise SessionActionConflictError('action-target-mismatch')
                        if require_explicit_approval:
                            if not bool(row['requires_approval']) or row['approved_by_principal_id'] is None:
                                raise SessionActionForbiddenError('action-approval-required')
                        if bool(row['requires_approval']) or require_explicit_approval:
                            clean_tok = validate_approval_token_format(approval_token)
                            stored_hash = str(row['approval_token_sha256'] or '')
                            if not stored_hash or not hmac.compare_digest(hash_approval_token(clean_tok), stored_hash):
                                raise SessionActionForbiddenError('action-invalid-approval-token')
                        if row['doc_id'] is not None and row['expected_revision'] is not None:
                            doc_row = await conn.fetchrow(
                                """
                                SELECT revision FROM session_structured_documents
                                WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3 AND doc_id = $4
                                """,
                                tenant_id,
                                owner_principal_id,
                                session_id,
                                str(row['doc_id']),
                            )
                            cur_rev = int(doc_row['revision']) if doc_row is not None else 0
                            if cur_rev != int(row['expected_revision']):
                                raise SessionActionConflictError(
                                    'action-document-revision-drift',
                                    detail={'current_revision': cur_rev, 'expected_revision': int(row['expected_revision'])},
                                )
                        updated = await conn.fetchrow(
                            """
                            UPDATE session_actions
                            SET status = 'consumed', approval_token_sha256 = NULL,
                                consumed_by_principal_id = $1, consumed_at = $2, updated_at = $3
                            WHERE tenant_id = $4 AND session_id = $5 AND action_id = $6
                            RETURNING *
                            """,
                            owner_principal_id,
                            now,
                            now,
                            tenant_id,
                            session_id,
                            clean_aid,
                        )
                        result = SqliteSessionActionStore._row_to_action(updated, now=now)
            if expired_now:
                raise SessionActionConflictError('action-expired')
            assert result is not None
            return result

        return self._run(_op())

    def mark_action_execution_failed(
        self,
        *,
        tenant_id: str,
        session_id: str,
        action_id: str,
        reason: str,
    ) -> Optional[SessionActionRecord]:
        clean_aid = validate_action_id(action_id)
        now = int(time.time())
        clean_reason = str(reason or 'execution-failed').strip()[:256]
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> Optional[SessionActionRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    updated = await conn.fetchrow(
                        """
                        UPDATE session_actions
                        SET status = 'execution_failed', terminal_reason = $1, updated_at = $2
                        WHERE tenant_id = $3 AND session_id = $4 AND action_id = $5 AND status = 'consumed'
                        RETURNING *
                        """,
                        clean_reason,
                        now,
                        tenant_id,
                        session_id,
                        clean_aid,
                    )
                    return SqliteSessionActionStore._row_to_action(updated, now=now) if updated is not None else None

        return self._run(_op())

    def erase_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'session-erased',
    ) -> SessionErasureReport:
        now = int(time.time())
        clean_reason = str(reason or 'session-erased').strip()[:256]
        lock_key = _pg_lock_key('cap03', tenant_id, session_id)

        async def _op() -> SessionErasureReport:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    await conn.execute(
                        """
                        INSERT INTO session_erased_barriers (tenant_id, session_id, erased_at, reason)
                        VALUES ($1, $2, $3, $4)
                        ON CONFLICT (tenant_id, session_id) DO UPDATE SET erased_at = EXCLUDED.erased_at, reason = EXCLUDED.reason
                        """,
                        tenant_id,
                        session_id,
                        now,
                        clean_reason,
                    )
                    d_res = await conn.execute(
                        'DELETE FROM session_structured_documents WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    )
                    i_res = await conn.execute(
                        'DELETE FROM session_document_idempotency WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    )
                    a_res = await conn.execute(
                        'DELETE FROM session_actions WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    )

                    def _count(tag: str) -> int:
                        try:
                            return max(0, int(str(tag).split()[-1]))
                        except Exception:
                            return 0

                    return SessionErasureReport(
                        ok=True,
                        barrier_written=True,
                        purged_documents=_count(d_res),
                        purged_idempotency=_count(i_res),
                        purged_actions=_count(a_res),
                    )

        try:
            return self._run(_op())
        except Exception as exc:
            return SessionErasureReport(
                ok=False,
                barrier_written=False,
                purged_documents=0,
                purged_idempotency=0,
                purged_actions=0,
                error=f'store-error:{type(exc).__name__}',
            )
