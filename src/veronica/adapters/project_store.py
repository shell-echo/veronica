"""Persistent storage adapter for multi-tenant Veronica Projects (SQLite + PostgreSQL port).

Strictly isolates all records by `(tenant_id, owner_principal_id)` and enforces optimistic CAS
versioning (`expected_version`) across PATCH, DELETE, and session bindings, plus deleted-ID
tombstones to prevent delete-recreate ABA version collisions. Zero mandatory external dependencies.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import re
import sqlite3
import struct
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Protocol, Sequence, Tuple, runtime_checkable
from urllib import parse as urlparse

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.projects import (
    ProjectKnowledgeNote,
    ProjectRecord,
    generate_project_id,
    normalize_capability_ids,
    normalize_knowledge_notes,
    normalize_project_accent,
    normalize_project_description,
    normalize_project_instructions,
    normalize_project_name,
    normalize_project_state,
    validate_expected_version,
    validate_principal_id,
    validate_project_id,
    validate_session_id,
    validate_tenant_id,
)


class ProjectConflictError(RuntimeError):
    """Raised when optimistic CAS version check or unique/tombstone constraint fails."""


class ProjectNotFoundError(KeyError):
    """Raised when a project does not exist within the caller's tenant+principal scope."""


@runtime_checkable
class ProjectStorePort(Protocol):
    def list_projects(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        include_archived: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> List[ProjectRecord]: ...

    def get_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
    ) -> Optional[ProjectRecord]: ...

    def find_project_for_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> Optional[ProjectRecord]: ...

    def create_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        name: str,
        description: str = '',
        accent: str = 'slate',
        instructions: str = '',
        capability_ids: Any = (),
        knowledge_notes: Any = (),
        project_id: Optional[str] = None,
    ) -> ProjectRecord: ...

    def update_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        expected_version: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        accent: Optional[str] = None,
        state: Optional[str] = None,
        instructions: Optional[str] = None,
        capability_ids: Any = None,
        knowledge_notes: Any = None,
    ) -> ProjectRecord: ...

    def bind_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        session_id: str,
        expected_version: Optional[int] = None,
    ) -> ProjectRecord: ...

    def unbind_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        session_id: str,
        expected_version: Optional[int] = None,
    ) -> ProjectRecord: ...

    def delete_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        expected_version: Optional[int] = None,
    ) -> bool: ...

    def unbind_session_across_projects(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> int: ...

    def purge_session_bindings(
        self,
        *,
        tenant_id: str,
        session_id: str,
    ) -> int: ...

    def close(self) -> None: ...


class SqliteProjectStore:
    """Thread-safe SQLite implementation of `ProjectStorePort` with explicit rollback & CAS."""

    def __init__(self, db_path: str | Path) -> None:
        self._path = Path(db_path)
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
            self._conn.execute('PRAGMA foreign_keys=ON')
            self._conn.execute('PRAGMA busy_timeout=5000')
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS workspace_projects (
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    accent TEXT NOT NULL DEFAULT 'slate',
                    state TEXT NOT NULL DEFAULT 'active',
                    instructions TEXT NOT NULL DEFAULT '',
                    capability_ids_json TEXT NOT NULL DEFAULT '[]',
                    knowledge_notes_json TEXT NOT NULL DEFAULT '[]',
                    version INTEGER NOT NULL DEFAULT 1,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, owner_principal_id, project_id)
                );

                CREATE TABLE IF NOT EXISTS workspace_project_sessions (
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    bound_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, owner_principal_id, session_id),
                    FOREIGN KEY (tenant_id, owner_principal_id, project_id)
                        REFERENCES workspace_projects (tenant_id, owner_principal_id, project_id)
                        ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS workspace_project_tombstones (
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    deleted_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, owner_principal_id, project_id)
                );

                CREATE TABLE IF NOT EXISTS workspace_erased_sessions (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    erased_at INTEGER NOT NULL,
                    PRIMARY KEY (tenant_id, session_id)
                );

                CREATE INDEX IF NOT EXISTS idx_project_sessions_lookup
                    ON workspace_project_sessions (tenant_id, owner_principal_id, project_id, bound_at DESC);
                """
            )

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextlib.contextmanager
    def _write_tx(self) -> Iterator[None]:
        """Explicit IMMEDIATE write transaction that always rolls back cleanly on any failure."""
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
        """Consistent read snapshot across projects and session bindings."""
        with self._lock:
            self._conn.execute('BEGIN DEFERRED')
            try:
                yield
            finally:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')

    def _load_session_ids_locked(self, tenant_id: str, owner_principal_id: str, project_id: str) -> Tuple[str, ...]:
        rows = self._conn.execute(
            """
            SELECT session_id FROM workspace_project_sessions
            WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
            ORDER BY bound_at DESC, session_id ASC
            """,
            (tenant_id, owner_principal_id, project_id),
        ).fetchall()
        return tuple(str(r['session_id']) for r in rows)

    def _row_to_record_with_sessions(self, row: sqlite3.Row, session_ids: Tuple[str, ...]) -> ProjectRecord:
        cap_raw = json.loads(row['capability_ids_json'] or '[]')
        notes_raw = json.loads(row['knowledge_notes_json'] or '[]')
        notes = tuple(
            ProjectKnowledgeNote(
                note_id=str(n['note_id']),
                title=str(n['title']),
                content=str(n.get('content', '')),
                updated_at=int(n.get('updated_at', row['updated_at'])),
            )
            for n in notes_raw
            if isinstance(n, dict)
        )
        return ProjectRecord(
            project_id=str(row['project_id']),
            tenant_id=str(row['tenant_id']),
            owner_principal_id=str(row['owner_principal_id']),
            name=str(row['name']),
            description=str(row['description']),
            accent=str(row['accent']),
            state=str(row['state']),
            instructions=str(row['instructions']),
            capability_ids=tuple(str(c) for c in cap_raw if isinstance(c, str)),
            knowledge_notes=notes,
            session_ids=session_ids,
            version=int(row['version']),
            created_at=int(row['created_at']),
            updated_at=int(row['updated_at']),
        )

    def _get_project_in_tx(self, tenant_id: str, owner_principal_id: str, project_id: str) -> Optional[ProjectRecord]:
        row = self._conn.execute(
            """
            SELECT * FROM workspace_projects
            WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
            """,
            (tenant_id, owner_principal_id, project_id),
        ).fetchone()
        if row is None:
            return None
        sids = self._load_session_ids_locked(tenant_id, owner_principal_id, project_id)
        return self._row_to_record_with_sessions(row, sids)

    def list_projects(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        include_archived: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> List[ProjectRecord]:
        tid = validate_tenant_id(tenant_id)
        pid = validate_principal_id(owner_principal_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= 500):
            raise ValueError('project-invalid-limit')
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError('project-invalid-offset')
        with self._read_tx():
            if include_archived:
                rows = self._conn.execute(
                    """
                    SELECT * FROM workspace_projects
                    WHERE tenant_id = ? AND owner_principal_id = ?
                    ORDER BY CASE WHEN state = 'active' THEN 0 ELSE 1 END, updated_at DESC, project_id ASC
                    LIMIT ? OFFSET ?
                    """,
                    (tid, pid, limit, offset),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT * FROM workspace_projects
                    WHERE tenant_id = ? AND owner_principal_id = ? AND state = 'active'
                    ORDER BY updated_at DESC, project_id ASC
                    LIMIT ? OFFSET ?
                    """,
                    (tid, pid, limit, offset),
                ).fetchall()
            if not rows:
                return []
            # Batch-fetch all session bindings in one query (no N+1, same consistent read snapshot)
            sess_rows = self._conn.execute(
                """
                SELECT project_id, session_id FROM workspace_project_sessions
                WHERE tenant_id = ? AND owner_principal_id = ?
                ORDER BY bound_at DESC, session_id ASC
                """,
                (tid, pid),
            ).fetchall()
            sessions_by_proj: Dict[str, List[str]] = {}
            for sr in sess_rows:
                sessions_by_proj.setdefault(str(sr['project_id']), []).append(str(sr['session_id']))
            return [
                self._row_to_record_with_sessions(r, tuple(sessions_by_proj.get(str(r['project_id']), ())))
                for r in rows
            ]

    def get_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
    ) -> Optional[ProjectRecord]:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        with self._read_tx():
            return self._get_project_in_tx(tid, oid, proj_id)

    def create_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        name: str,
        description: str = '',
        accent: str = 'slate',
        instructions: str = '',
        capability_ids: Any = (),
        knowledge_notes: Any = (),
        project_id: Optional[str] = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id) if project_id is not None else generate_project_id()
        clean_name = normalize_project_name(name)
        clean_desc = normalize_project_description(description)
        clean_accent = normalize_project_accent(accent)
        clean_inst = normalize_project_instructions(instructions)
        clean_caps = normalize_capability_ids(capability_ids)
        now = int(time.time())
        clean_notes = normalize_knowledge_notes(knowledge_notes, now=now)
        try:
            with self._write_tx():
                tombstone = self._conn.execute(
                    """
                    SELECT 1 FROM workspace_project_tombstones
                    WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                    """,
                    (tid, oid, proj_id),
                ).fetchone()
                if tombstone is not None:
                    raise ProjectConflictError('project-id-tombstoned')
                self._conn.execute(
                    """
                    INSERT INTO workspace_projects (
                        tenant_id, owner_principal_id, project_id, name, description,
                        accent, state, instructions, capability_ids_json, knowledge_notes_json,
                        version, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        tid,
                        oid,
                        proj_id,
                        clean_name,
                        clean_desc,
                        clean_accent,
                        clean_inst,
                        json.dumps(list(clean_caps), ensure_ascii=False),
                        json.dumps([n.to_dict() for n in clean_notes], ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                return ProjectRecord(
                    project_id=proj_id,
                    tenant_id=tid,
                    owner_principal_id=oid,
                    name=clean_name,
                    description=clean_desc,
                    accent=clean_accent,
                    state='active',
                    instructions=clean_inst,
                    capability_ids=clean_caps,
                    knowledge_notes=clean_notes,
                    session_ids=(),
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
        except sqlite3.IntegrityError as exc:
            raise ProjectConflictError('project-already-exists') from exc

    def update_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        expected_version: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        accent: Optional[str] = None,
        state: Optional[str] = None,
        instructions: Optional[str] = None,
        capability_ids: Any = None,
        knowledge_notes: Any = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        exp_ver = validate_expected_version(expected_version)
        now = int(time.time())
        with self._write_tx():
            current = self._get_project_in_tx(tid, oid, proj_id)
            if current is None:
                raise ProjectNotFoundError('project-not-found')
            if current.version != exp_ver:
                raise ProjectConflictError(f'project-version-conflict:{current.version}')
            next_name = normalize_project_name(name) if name is not None else current.name
            next_desc = normalize_project_description(description) if description is not None else current.description
            next_accent = normalize_project_accent(accent) if accent is not None else current.accent
            next_state = normalize_project_state(state) if state is not None else current.state
            next_inst = normalize_project_instructions(instructions) if instructions is not None else current.instructions
            next_caps = normalize_capability_ids(capability_ids) if capability_ids is not None else current.capability_ids
            next_notes = (
                normalize_knowledge_notes(knowledge_notes, now=now)
                if knowledge_notes is not None
                else current.knowledge_notes
            )
            next_version = current.version + 1
            cur = self._conn.execute(
                """
                UPDATE workspace_projects
                SET name = ?, description = ?, accent = ?, state = ?, instructions = ?,
                    capability_ids_json = ?, knowledge_notes_json = ?,
                    version = ?, updated_at = ?
                WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ? AND version = ?
                """,
                (
                    next_name,
                    next_desc,
                    next_accent,
                    next_state,
                    next_inst,
                    json.dumps(list(next_caps), ensure_ascii=False),
                    json.dumps([n.to_dict() for n in next_notes], ensure_ascii=False),
                    next_version,
                    now,
                    tid,
                    oid,
                    proj_id,
                    exp_ver,
                ),
            )
            if cur.rowcount != 1:
                raise ProjectConflictError('project-version-conflict')
            return ProjectRecord(
                project_id=current.project_id,
                tenant_id=current.tenant_id,
                owner_principal_id=current.owner_principal_id,
                name=next_name,
                description=next_desc,
                accent=next_accent,
                state=next_state,
                instructions=next_inst,
                capability_ids=next_caps,
                knowledge_notes=next_notes,
                session_ids=current.session_ids,
                version=next_version,
                created_at=current.created_at,
                updated_at=now,
            )

    def bind_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        session_id: str,
        expected_version: Optional[int] = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        sid = validate_session_id(session_id)
        exp_ver = validate_expected_version(expected_version) if expected_version is not None else None
        now = int(time.time())
        with self._write_tx():
            erased_row = self._conn.execute(
                """
                SELECT 1 FROM workspace_erased_sessions
                WHERE tenant_id = ? AND session_id = ?
                """,
                (tid, sid),
            ).fetchone()
            if erased_row is not None:
                raise ProjectConflictError('project-session-erased')
            current = self._get_project_in_tx(tid, oid, proj_id)
            if current is None:
                raise ProjectNotFoundError('project-not-found')
            if exp_ver is not None and current.version != exp_ver:
                raise ProjectConflictError(f'project-version-conflict:{current.version}')
            prev_row = self._conn.execute(
                """
                SELECT project_id FROM workspace_project_sessions
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                """,
                (tid, oid, sid),
            ).fetchone()
            prev_project_id = str(prev_row['project_id']) if prev_row is not None else None
            if prev_project_id == proj_id:
                return current
            self._conn.execute(
                """
                INSERT INTO workspace_project_sessions (tenant_id, owner_principal_id, project_id, session_id, bound_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(tenant_id, owner_principal_id, session_id)
                DO UPDATE SET project_id = excluded.project_id, bound_at = excluded.bound_at
                """,
                (tid, oid, proj_id, sid, now),
            )
            if prev_project_id is not None and prev_project_id != proj_id:
                self._conn.execute(
                    """
                    UPDATE workspace_projects
                    SET version = version + 1, updated_at = ?
                    WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                    """,
                    (now, tid, oid, prev_project_id),
                )
            self._conn.execute(
                """
                UPDATE workspace_projects
                SET version = version + 1, updated_at = ?
                WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                """,
                (now, tid, oid, proj_id),
            )
            updated = self._get_project_in_tx(tid, oid, proj_id)
            if updated is None:
                raise ProjectNotFoundError('project-not-found')
            return updated

    def unbind_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        session_id: str,
        expected_version: Optional[int] = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        sid = validate_session_id(session_id)
        exp_ver = validate_expected_version(expected_version) if expected_version is not None else None
        now = int(time.time())
        with self._write_tx():
            current = self._get_project_in_tx(tid, oid, proj_id)
            if current is None:
                raise ProjectNotFoundError('project-not-found')
            if exp_ver is not None and current.version != exp_ver:
                raise ProjectConflictError(f'project-version-conflict:{current.version}')
            cur = self._conn.execute(
                """
                DELETE FROM workspace_project_sessions
                WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ? AND session_id = ?
                """,
                (tid, oid, proj_id, sid),
            )
            if cur.rowcount == 0:
                return current
            self._conn.execute(
                """
                UPDATE workspace_projects
                SET version = version + 1, updated_at = ?
                WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                """,
                (now, tid, oid, proj_id),
            )
            updated = self._get_project_in_tx(tid, oid, proj_id)
            if updated is None:
                raise ProjectNotFoundError('project-not-found')
            return updated

    def delete_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        expected_version: Optional[int] = None,
    ) -> bool:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        exp_ver = validate_expected_version(expected_version) if expected_version is not None else None
        now = int(time.time())
        with self._write_tx():
            row = self._conn.execute(
                """
                SELECT version FROM workspace_projects
                WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                """,
                (tid, oid, proj_id),
            ).fetchone()
            if row is None:
                return False
            if exp_ver is not None and int(row['version']) != exp_ver:
                raise ProjectConflictError(f"project-version-conflict:{int(row['version'])}")
            cur = self._conn.execute(
                """
                DELETE FROM workspace_projects
                WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                """,
                (tid, oid, proj_id),
            )
            if cur.rowcount != 1:
                return False
            self._conn.execute(
                """
                INSERT OR REPLACE INTO workspace_project_tombstones (tenant_id, owner_principal_id, project_id, deleted_at)
                VALUES (?, ?, ?, ?)
                """,
                (tid, oid, proj_id, now),
            )
            return True

    def unbind_session_across_projects(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> int:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        sid = validate_session_id(session_id)
        now = int(time.time())
        with self._write_tx():
            rows = self._conn.execute(
                """
                SELECT project_id FROM workspace_project_sessions
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                """,
                (tid, oid, sid),
            ).fetchall()
            if not rows:
                return 0
            project_ids = [str(r['project_id']) for r in rows]
            cur = self._conn.execute(
                """
                DELETE FROM workspace_project_sessions
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                """,
                (tid, oid, sid),
            )
            for proj_id in project_ids:
                self._conn.execute(
                    """
                    UPDATE workspace_projects
                    SET version = version + 1, updated_at = ?
                    WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                    """,
                    (now, tid, oid, proj_id),
                )
            return int(cur.rowcount)

    def purge_session_bindings(
        self,
        *,
        tenant_id: str,
        session_id: str,
    ) -> int:
        tid = validate_tenant_id(tenant_id)
        sid = validate_session_id(session_id)
        now = int(time.time())
        with self._write_tx():
            self._conn.execute(
                """
                INSERT OR REPLACE INTO workspace_erased_sessions (tenant_id, session_id, erased_at)
                VALUES (?, ?, ?)
                """,
                (tid, sid, now),
            )
            rows = self._conn.execute(
                """
                SELECT owner_principal_id, project_id FROM workspace_project_sessions
                WHERE tenant_id = ? AND session_id = ?
                ORDER BY owner_principal_id ASC, project_id ASC
                """,
                (tid, sid),
            ).fetchall()
            if not rows:
                return 0
            cur = self._conn.execute(
                """
                DELETE FROM workspace_project_sessions
                WHERE tenant_id = ? AND session_id = ?
                """,
                (tid, sid),
            )
            for r in rows:
                self._conn.execute(
                    """
                    UPDATE workspace_projects
                    SET version = version + 1, updated_at = ?
                    WHERE tenant_id = ? AND owner_principal_id = ? AND project_id = ?
                    """,
                    (now, tid, str(r['owner_principal_id']), str(r['project_id'])),
                )
            return int(cur.rowcount)

    def find_project_for_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> Optional[ProjectRecord]:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        sid = validate_session_id(session_id)
        with self._lock:
            erased = self._conn.execute(
                'SELECT 1 FROM workspace_erased_sessions WHERE tenant_id = ? AND session_id = ?',
                (tid, sid),
            ).fetchone()
            if erased is not None:
                return None
            row = self._conn.execute(
                """
                SELECT project_id FROM workspace_project_sessions
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                ORDER BY bound_at DESC
                LIMIT 1
                """,
                (tid, oid, sid),
            ).fetchone()
            if row is None:
                return None
            return self._get_project_in_tx(tid, oid, str(row['project_id']))


_MAX_INT64 = (1 << 63) - 1
_PG_STATUS_ROWCOUNT_RE = re.compile(r'^(?:INSERT\s+\d+|UPDATE|DELETE)\s+(\d+)\Z')


def _pg_advisory_lock_keys(scope: str) -> Tuple[int, int]:
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_PG_PROJECT_SCHEMA_LOCK_KEYS = _pg_advisory_lock_keys('veronica:projects:pg:schema:v1')


def _pg_project_session_lock_keys(tenant_id: str, session_id: str) -> Tuple[int, int]:
    scope = json.dumps(['veronica:projects:pg:session:v1', tenant_id, session_id], separators=(',', ':'))
    return _pg_advisory_lock_keys(scope)


def _pg_project_owner_lock_keys(tenant_id: str, owner_principal_id: str) -> Tuple[int, int]:
    scope = json.dumps(['veronica:projects:pg:owner:v1', tenant_id, owner_principal_id], separators=(',', ':'))
    return _pg_advisory_lock_keys(scope)


def _parse_pg_rowcount(status: Any) -> int:
    if not isinstance(status, str):
        return -1
    m = _PG_STATUS_ROWCOUNT_RE.match(status.strip())
    if not m:
        return -1
    return int(m.group(1))


def validate_project_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('project-postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('project-postgres-invalid-dsn')
    return cleaned


POSTGRES_PROJECT_SCHEMA_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS workspace_projects (
        tenant_id TEXT NOT NULL,
        owner_principal_id TEXT NOT NULL,
        project_id TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        accent TEXT NOT NULL DEFAULT 'slate',
        state TEXT NOT NULL DEFAULT 'active',
        instructions TEXT NOT NULL DEFAULT '',
        capability_ids_json TEXT NOT NULL DEFAULT '[]',
        knowledge_notes_json TEXT NOT NULL DEFAULT '[]',
        version BIGINT NOT NULL DEFAULT 1,
        created_at BIGINT NOT NULL,
        updated_at BIGINT NOT NULL,
        PRIMARY KEY (tenant_id, owner_principal_id, project_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workspace_project_sessions (
        tenant_id TEXT NOT NULL,
        owner_principal_id TEXT NOT NULL,
        project_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        bound_at BIGINT NOT NULL,
        PRIMARY KEY (tenant_id, owner_principal_id, session_id),
        FOREIGN KEY (tenant_id, owner_principal_id, project_id)
            REFERENCES workspace_projects (tenant_id, owner_principal_id, project_id)
            ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workspace_project_tombstones (
        tenant_id TEXT NOT NULL,
        owner_principal_id TEXT NOT NULL,
        project_id TEXT NOT NULL,
        deleted_at BIGINT NOT NULL,
        PRIMARY KEY (tenant_id, owner_principal_id, project_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workspace_erased_sessions (
        tenant_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        erased_at BIGINT NOT NULL,
        PRIMARY KEY (tenant_id, session_id)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_project_sessions_lookup
        ON workspace_project_sessions (tenant_id, owner_principal_id, project_id, bound_at DESC, session_id ASC)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_project_sessions_tenant_session
        ON workspace_project_sessions (tenant_id, session_id)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_projects_owner_updated
        ON workspace_projects (tenant_id, owner_principal_id, state, updated_at DESC, project_id ASC)
    """,
)


class PostgresProjectStore:
    """Multi-replica PostgreSQL 18 implementation of `ProjectStorePort` over lazy `asyncpg`.

    Enforces strict `(tenant_id, owner_principal_id)` transaction-scoped advisory locking so
    PostgreSQL READ COMMITTED serializes CAS updates, session re-binding dual-version bumps,
    and atomic delete+tombstone identically to `SqliteProjectStore` `BEGIN IMMEDIATE`.
    """

    def __init__(
        self,
        dsn: str,
        *,
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        min_pool_size: int = 1,
        max_pool_size: int = 8,
        statement_timeout_ms: int = 30000,
        lock_timeout_ms: int = 10000,
        idle_in_transaction_session_timeout_ms: int = 60000,
        pool_factory: Optional[Any] = None,
    ) -> None:
        self._dsn = validate_project_postgres_dsn(dsn)
        self._connect_timeout = float(connect_timeout)
        self._command_timeout = float(command_timeout)
        self._min_pool_size = max(1, int(min_pool_size))
        self._max_pool_size = max(self._min_pool_size, int(max_pool_size))
        self._statement_timeout_ms = max(1000, int(statement_timeout_ms))
        self._lock_timeout_ms = max(1000, int(lock_timeout_ms))
        self._idle_in_tx_timeout_ms = max(1000, int(idle_in_transaction_session_timeout_ms))
        self._pool_factory = pool_factory

        if pool_factory is None:
            try:
                import asyncpg  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError('project-postgres-store-requires-asyncpg') from exc
            self._asyncpg = asyncpg
        else:
            self._asyncpg = None

        self._lock = threading.RLock()
        self._closed = False
        self._pool: Any = None
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            command_timeout=self._command_timeout,
            min_size=self._min_pool_size,
            max_size=self._max_pool_size,
            statement_timeout_ms=self._statement_timeout_ms,
            lock_timeout_ms=self._lock_timeout_ms,
            idle_in_transaction_session_timeout_ms=self._idle_in_tx_timeout_ms,
            pool_factory=pool_factory,
        )

        try:
            self._run(self._init_pool_and_schema())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('project-store-closed')
        eff_timeout = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff_timeout)

    async def _init_pool_and_schema(self) -> None:
        assert self._pool_handle is not None
        pool = await self._pool_handle.get_pool()
        if self._pool_factory is not None:
            schema_pool = pool
            schema_handle: Optional[PostgresPoolHandle] = None
        else:
            schema_handle = self._runtime_loop.acquire_pool(
                self._dsn,
                profile='schema_init',
                connect_timeout=self._connect_timeout,
                command_timeout=self._command_timeout,
                statement_timeout_ms=self._statement_timeout_ms,
                lock_timeout_ms=self._lock_timeout_ms,
                idle_in_transaction_session_timeout_ms=self._idle_in_tx_timeout_ms,
            )
            schema_pool = await schema_handle.get_pool()
        try:
            async with schema_pool.acquire() as conn:
                await conn.execute(
                    'SELECT pg_advisory_lock($1, $2)',
                    _PG_PROJECT_SCHEMA_LOCK_KEYS[0],
                    _PG_PROJECT_SCHEMA_LOCK_KEYS[1],
                )
                try:
                    for stmt in POSTGRES_PROJECT_SCHEMA_STATEMENTS:
                        await conn.execute(stmt)
                finally:
                    await conn.execute(
                        'SELECT pg_advisory_unlock($1, $2)',
                        _PG_PROJECT_SCHEMA_LOCK_KEYS[0],
                        _PG_PROJECT_SCHEMA_LOCK_KEYS[1],
                    )
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()
        self._pool = pool

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._pool = None
            handle = self._pool_handle
            self._pool_handle = None
        if handle is not None:
            handle.close()

    @staticmethod
    def _row_to_record_with_sessions(row: Any, session_ids: Tuple[str, ...]) -> ProjectRecord:
        cap_raw = json.loads(row['capability_ids_json'] or '[]')
        notes_raw = json.loads(row['knowledge_notes_json'] or '[]')
        notes = tuple(
            ProjectKnowledgeNote(
                note_id=str(n['note_id']),
                title=str(n['title']),
                content=str(n.get('content', '')),
                updated_at=int(n.get('updated_at', row['updated_at'])),
            )
            for n in notes_raw
            if isinstance(n, dict)
        )
        return ProjectRecord(
            project_id=str(row['project_id']),
            tenant_id=str(row['tenant_id']),
            owner_principal_id=str(row['owner_principal_id']),
            name=str(row['name']),
            description=str(row['description']),
            accent=str(row['accent']),
            state=str(row['state']),
            instructions=str(row['instructions']),
            capability_ids=tuple(str(c) for c in cap_raw if isinstance(c, str)),
            knowledge_notes=notes,
            session_ids=session_ids,
            version=int(row['version']),
            created_at=int(row['created_at']),
            updated_at=int(row['updated_at']),
        )

    async def _acquire_session_xact_lock(self, conn: Any, tenant_id: str, session_id: str) -> None:
        k1, k2 = _pg_project_session_lock_keys(tenant_id, session_id)
        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', k1, k2)

    async def _acquire_owner_xact_lock(self, conn: Any, tenant_id: str, owner_principal_id: str) -> None:
        k1, k2 = _pg_project_owner_lock_keys(tenant_id, owner_principal_id)
        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', k1, k2)

    async def _load_session_ids_in_tx(
        self,
        conn: Any,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
    ) -> Tuple[str, ...]:
        rows = await conn.fetch(
            """
            SELECT session_id FROM workspace_project_sessions
            WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3
            ORDER BY bound_at DESC, session_id ASC
            """,
            tenant_id,
            owner_principal_id,
            project_id,
        )
        return tuple(str(r['session_id']) for r in rows)

    async def _get_project_in_tx(
        self,
        conn: Any,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
    ) -> Optional[ProjectRecord]:
        row = await conn.fetchrow(
            """
            SELECT * FROM workspace_projects
            WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3
            """,
            tenant_id,
            owner_principal_id,
            project_id,
        )
        if row is None:
            return None
        sids = await self._load_session_ids_in_tx(conn, tenant_id, owner_principal_id, project_id)
        return self._row_to_record_with_sessions(row, sids)

    def list_projects(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        include_archived: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> List[ProjectRecord]:
        tid = validate_tenant_id(tenant_id)
        pid = validate_principal_id(owner_principal_id)
        if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= 500):
            raise ValueError('project-invalid-limit')
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0 or offset > _MAX_INT64:
            raise ValueError('project-invalid-offset')

        async def _op() -> List[ProjectRecord]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    if include_archived:
                        rows = await conn.fetch(
                            """
                            SELECT * FROM workspace_projects
                            WHERE tenant_id = $1 AND owner_principal_id = $2
                            ORDER BY CASE WHEN state = 'active' THEN 0 ELSE 1 END, updated_at DESC, project_id ASC
                            LIMIT $3 OFFSET $4
                            """,
                            tid,
                            pid,
                            limit,
                            offset,
                        )
                    else:
                        rows = await conn.fetch(
                            """
                            SELECT * FROM workspace_projects
                            WHERE tenant_id = $1 AND owner_principal_id = $2 AND state = 'active'
                            ORDER BY updated_at DESC, project_id ASC
                            LIMIT $3 OFFSET $4
                            """,
                            tid,
                            pid,
                            limit,
                            offset,
                        )
                    if not rows:
                        return []
                    page_project_ids = [str(r['project_id']) for r in rows]
                    sess_rows = await conn.fetch(
                        """
                        SELECT project_id, session_id FROM workspace_project_sessions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = ANY($3::text[])
                        ORDER BY bound_at DESC, session_id ASC
                        """,
                        tid,
                        pid,
                        page_project_ids,
                    )
                    sessions_by_proj: Dict[str, List[str]] = {}
                    for sr in sess_rows:
                        sessions_by_proj.setdefault(str(sr['project_id']), []).append(str(sr['session_id']))
                    return [
                        self._row_to_record_with_sessions(r, tuple(sessions_by_proj.get(str(r['project_id']), ())))
                        for r in rows
                    ]

        return self._run(_op())

    def get_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
    ) -> Optional[ProjectRecord]:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)

        async def _op() -> Optional[ProjectRecord]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    return await self._get_project_in_tx(conn, tid, oid, proj_id)

        return self._run(_op())

    def create_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        name: str,
        description: str = '',
        accent: str = 'slate',
        instructions: str = '',
        capability_ids: Any = (),
        knowledge_notes: Any = (),
        project_id: Optional[str] = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id) if project_id is not None else generate_project_id()
        clean_name = normalize_project_name(name)
        clean_desc = normalize_project_description(description)
        clean_accent = normalize_project_accent(accent)
        clean_inst = normalize_project_instructions(instructions)
        clean_caps = normalize_capability_ids(capability_ids)
        now = int(time.time())
        clean_notes = normalize_knowledge_notes(knowledge_notes, now=now)

        async def _op() -> ProjectRecord:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._acquire_owner_xact_lock(conn, tid, oid)
                    tombstone = await conn.fetchrow(
                        """
                        SELECT 1 FROM workspace_project_tombstones
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3
                        """,
                        tid,
                        oid,
                        proj_id,
                    )
                    if tombstone is not None:
                        raise ProjectConflictError('project-id-tombstoned')
                    inserted = await conn.fetchrow(
                        """
                        INSERT INTO workspace_projects (
                            tenant_id, owner_principal_id, project_id, name, description,
                            accent, state, instructions, capability_ids_json, knowledge_notes_json,
                            version, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, 'active', $7, $8, $9, 1, $10, $11)
                        ON CONFLICT (tenant_id, owner_principal_id, project_id) DO NOTHING
                        RETURNING project_id
                        """,
                        tid,
                        oid,
                        proj_id,
                        clean_name,
                        clean_desc,
                        clean_accent,
                        clean_inst,
                        json.dumps(list(clean_caps), ensure_ascii=False),
                        json.dumps([n.to_dict() for n in clean_notes], ensure_ascii=False),
                        now,
                        now,
                    )
                    if inserted is None:
                        raise ProjectConflictError('project-already-exists')
                    return ProjectRecord(
                        project_id=proj_id,
                        tenant_id=tid,
                        owner_principal_id=oid,
                        name=clean_name,
                        description=clean_desc,
                        accent=clean_accent,
                        state='active',
                        instructions=clean_inst,
                        capability_ids=clean_caps,
                        knowledge_notes=clean_notes,
                        session_ids=(),
                        version=1,
                        created_at=now,
                        updated_at=now,
                    )

        return self._run(_op())

    def update_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        expected_version: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        accent: Optional[str] = None,
        state: Optional[str] = None,
        instructions: Optional[str] = None,
        capability_ids: Any = None,
        knowledge_notes: Any = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        exp_ver = validate_expected_version(expected_version)
        now = int(time.time())

        async def _op() -> ProjectRecord:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._acquire_owner_xact_lock(conn, tid, oid)
                    current = await self._get_project_in_tx(conn, tid, oid, proj_id)
                    if current is None:
                        raise ProjectNotFoundError('project-not-found')
                    if current.version != exp_ver:
                        raise ProjectConflictError(f'project-version-conflict:{current.version}')
                    next_name = normalize_project_name(name) if name is not None else current.name
                    next_desc = normalize_project_description(description) if description is not None else current.description
                    next_accent = normalize_project_accent(accent) if accent is not None else current.accent
                    next_state = normalize_project_state(state) if state is not None else current.state
                    next_inst = normalize_project_instructions(instructions) if instructions is not None else current.instructions
                    next_caps = normalize_capability_ids(capability_ids) if capability_ids is not None else current.capability_ids
                    next_notes = (
                        normalize_knowledge_notes(knowledge_notes, now=now)
                        if knowledge_notes is not None
                        else current.knowledge_notes
                    )
                    next_version = current.version + 1
                    status = await conn.execute(
                        """
                        UPDATE workspace_projects
                        SET name = $1, description = $2, accent = $3, state = $4, instructions = $5,
                            capability_ids_json = $6, knowledge_notes_json = $7,
                            version = $8, updated_at = $9
                        WHERE tenant_id = $10 AND owner_principal_id = $11 AND project_id = $12 AND version = $13
                        """,
                        next_name,
                        next_desc,
                        next_accent,
                        next_state,
                        next_inst,
                        json.dumps(list(next_caps), ensure_ascii=False),
                        json.dumps([n.to_dict() for n in next_notes], ensure_ascii=False),
                        next_version,
                        now,
                        tid,
                        oid,
                        proj_id,
                        exp_ver,
                    )
                    if _parse_pg_rowcount(status) != 1:
                        raise ProjectConflictError('project-version-conflict')
                    return ProjectRecord(
                        project_id=current.project_id,
                        tenant_id=current.tenant_id,
                        owner_principal_id=current.owner_principal_id,
                        name=next_name,
                        description=next_desc,
                        accent=next_accent,
                        state=next_state,
                        instructions=next_inst,
                        capability_ids=next_caps,
                        knowledge_notes=next_notes,
                        session_ids=current.session_ids,
                        version=next_version,
                        created_at=current.created_at,
                        updated_at=now,
                    )

        return self._run(_op())

    def bind_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        session_id: str,
        expected_version: Optional[int] = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        sid = validate_session_id(session_id)
        exp_ver = validate_expected_version(expected_version) if expected_version is not None else None
        now = int(time.time())

        async def _op() -> ProjectRecord:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    # Strict lock ordering: session lock BEFORE owner lock (matches purge_session_bindings).
                    await self._acquire_session_xact_lock(conn, tid, sid)
                    await self._acquire_owner_xact_lock(conn, tid, oid)
                    erased = await conn.fetchrow(
                        """
                        SELECT 1 FROM workspace_erased_sessions
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tid,
                        sid,
                    )
                    if erased is not None:
                        raise ProjectConflictError('project-session-erased')
                    current = await self._get_project_in_tx(conn, tid, oid, proj_id)
                    if current is None:
                        raise ProjectNotFoundError('project-not-found')
                    if exp_ver is not None and current.version != exp_ver:
                        raise ProjectConflictError(f'project-version-conflict:{current.version}')
                    prev_row = await conn.fetchrow(
                        """
                        SELECT project_id FROM workspace_project_sessions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                        """,
                        tid,
                        oid,
                        sid,
                    )
                    prev_project_id = str(prev_row['project_id']) if prev_row is not None else None
                    if prev_project_id == proj_id:
                        return current
                    await conn.execute(
                        """
                        INSERT INTO workspace_project_sessions (tenant_id, owner_principal_id, project_id, session_id, bound_at)
                        VALUES ($1, $2, $3, $4, $5)
                        ON CONFLICT (tenant_id, owner_principal_id, session_id)
                        DO UPDATE SET project_id = EXCLUDED.project_id, bound_at = EXCLUDED.bound_at
                        """,
                        tid,
                        oid,
                        proj_id,
                        sid,
                        now,
                    )
                    if prev_project_id is not None and prev_project_id != proj_id:
                        await conn.execute(
                            """
                            UPDATE workspace_projects
                            SET version = version + 1, updated_at = $1
                            WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4
                            """,
                            now,
                            tid,
                            oid,
                            prev_project_id,
                        )
                    if exp_ver is not None:
                        st = await conn.execute(
                            """
                            UPDATE workspace_projects
                            SET version = version + 1, updated_at = $1
                            WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4 AND version = $5
                            """,
                            now,
                            tid,
                            oid,
                            proj_id,
                            exp_ver,
                        )
                        if _parse_pg_rowcount(st) != 1:
                            raise ProjectConflictError('project-version-conflict')
                    else:
                        st = await conn.execute(
                            """
                            UPDATE workspace_projects
                            SET version = version + 1, updated_at = $1
                            WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4
                            """,
                            now,
                            tid,
                            oid,
                            proj_id,
                        )
                        if _parse_pg_rowcount(st) != 1:
                            raise ProjectNotFoundError('project-not-found')
                    updated = await self._get_project_in_tx(conn, tid, oid, proj_id)
                    if updated is None:
                        raise ProjectNotFoundError('project-not-found')
                    return updated

        return self._run(_op())

    def unbind_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        session_id: str,
        expected_version: Optional[int] = None,
    ) -> ProjectRecord:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        sid = validate_session_id(session_id)
        exp_ver = validate_expected_version(expected_version) if expected_version is not None else None
        now = int(time.time())

        async def _op() -> ProjectRecord:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._acquire_owner_xact_lock(conn, tid, oid)
                    current = await self._get_project_in_tx(conn, tid, oid, proj_id)
                    if current is None:
                        raise ProjectNotFoundError('project-not-found')
                    if exp_ver is not None and current.version != exp_ver:
                        raise ProjectConflictError(f'project-version-conflict:{current.version}')
                    del_st = await conn.execute(
                        """
                        DELETE FROM workspace_project_sessions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3 AND session_id = $4
                        """,
                        tid,
                        oid,
                        proj_id,
                        sid,
                    )
                    if _parse_pg_rowcount(del_st) == 0:
                        return current
                    if exp_ver is not None:
                        st = await conn.execute(
                            """
                            UPDATE workspace_projects
                            SET version = version + 1, updated_at = $1
                            WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4 AND version = $5
                            """,
                            now,
                            tid,
                            oid,
                            proj_id,
                            exp_ver,
                        )
                        if _parse_pg_rowcount(st) != 1:
                            raise ProjectConflictError('project-version-conflict')
                    else:
                        st = await conn.execute(
                            """
                            UPDATE workspace_projects
                            SET version = version + 1, updated_at = $1
                            WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4
                            """,
                            now,
                            tid,
                            oid,
                            proj_id,
                        )
                        if _parse_pg_rowcount(st) != 1:
                            raise ProjectNotFoundError('project-not-found')
                    updated = await self._get_project_in_tx(conn, tid, oid, proj_id)
                    if updated is None:
                        raise ProjectNotFoundError('project-not-found')
                    return updated

        return self._run(_op())

    def delete_project(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        project_id: str,
        expected_version: Optional[int] = None,
    ) -> bool:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        proj_id = validate_project_id(project_id)
        exp_ver = validate_expected_version(expected_version) if expected_version is not None else None
        now = int(time.time())

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._acquire_owner_xact_lock(conn, tid, oid)
                    row = await conn.fetchrow(
                        """
                        SELECT version FROM workspace_projects
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3
                        """,
                        tid,
                        oid,
                        proj_id,
                    )
                    if row is None:
                        return False
                    if exp_ver is not None and int(row['version']) != exp_ver:
                        raise ProjectConflictError(f"project-version-conflict:{int(row['version'])}")
                    if exp_ver is not None:
                        del_st = await conn.execute(
                            """
                            DELETE FROM workspace_projects
                            WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3 AND version = $4
                            """,
                            tid,
                            oid,
                            proj_id,
                            exp_ver,
                        )
                        if _parse_pg_rowcount(del_st) != 1:
                            raise ProjectConflictError('project-version-conflict')
                    else:
                        del_st = await conn.execute(
                            """
                            DELETE FROM workspace_projects
                            WHERE tenant_id = $1 AND owner_principal_id = $2 AND project_id = $3
                            """,
                            tid,
                            oid,
                            proj_id,
                        )
                        if _parse_pg_rowcount(del_st) != 1:
                            return False
                    await conn.execute(
                        """
                        INSERT INTO workspace_project_tombstones (tenant_id, owner_principal_id, project_id, deleted_at)
                        VALUES ($1, $2, $3, $4)
                        ON CONFLICT (tenant_id, owner_principal_id, project_id)
                        DO UPDATE SET deleted_at = EXCLUDED.deleted_at
                        """,
                        tid,
                        oid,
                        proj_id,
                        now,
                    )
                    return True

        return self._run(_op())

    def unbind_session_across_projects(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> int:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        sid = validate_session_id(session_id)
        now = int(time.time())

        async def _op() -> int:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._acquire_owner_xact_lock(conn, tid, oid)
                    deleted_rows = await conn.fetch(
                        """
                        DELETE FROM workspace_project_sessions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                        RETURNING project_id
                        """,
                        tid,
                        oid,
                        sid,
                    )
                    for r in deleted_rows:
                        await conn.execute(
                            """
                            UPDATE workspace_projects
                            SET version = version + 1, updated_at = $1
                            WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4
                            """,
                            now,
                            tid,
                            oid,
                            str(r['project_id']),
                        )
                    return len(deleted_rows)

        return self._run(_op())

    def purge_session_bindings(
        self,
        *,
        tenant_id: str,
        session_id: str,
    ) -> int:
        tid = validate_tenant_id(tenant_id)
        sid = validate_session_id(session_id)
        now = int(time.time())

        async def _op() -> int:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    # Strict lock ordering: session lock BEFORE owner lock(s) in sorted order.
                    await self._acquire_session_xact_lock(conn, tid, sid)
                    await conn.execute(
                        """
                        INSERT INTO workspace_erased_sessions (tenant_id, session_id, erased_at)
                        VALUES ($1, $2, $3)
                        ON CONFLICT (tenant_id, session_id)
                        DO UPDATE SET erased_at = EXCLUDED.erased_at
                        """,
                        tid,
                        sid,
                        now,
                    )
                    owner_rows = await conn.fetch(
                        """
                        SELECT DISTINCT owner_principal_id FROM workspace_project_sessions
                        WHERE tenant_id = $1 AND session_id = $2
                        ORDER BY owner_principal_id ASC
                        """,
                        tid,
                        sid,
                    )
                    if not owner_rows:
                        return 0
                    total = 0
                    for orow in owner_rows:
                        oid = str(orow['owner_principal_id'])
                        await self._acquire_owner_xact_lock(conn, tid, oid)
                        deleted_rows = await conn.fetch(
                            """
                            DELETE FROM workspace_project_sessions
                            WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                            RETURNING project_id
                            """,
                            tid,
                            oid,
                            sid,
                        )
                        for r in deleted_rows:
                            await conn.execute(
                                """
                                UPDATE workspace_projects
                                SET version = version + 1, updated_at = $1
                                WHERE tenant_id = $2 AND owner_principal_id = $3 AND project_id = $4
                                """,
                                now,
                                tid,
                                oid,
                                str(r['project_id']),
                            )
                        total += len(deleted_rows)
                    return total

        return self._run(_op())

    def find_project_for_session(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> Optional[ProjectRecord]:
        tid = validate_tenant_id(tenant_id)
        oid = validate_principal_id(owner_principal_id)
        sid = validate_session_id(session_id)

        async def _op() -> Optional[ProjectRecord]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    erased = await conn.fetchval(
                        'SELECT 1 FROM workspace_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                        tid,
                        sid,
                    )
                    if erased is not None:
                        return None
                    pid = await conn.fetchval(
                        """
                        SELECT project_id FROM workspace_project_sessions
                        WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                        ORDER BY bound_at DESC
                        LIMIT 1
                        """,
                        tid,
                        oid,
                        sid,
                    )
                    if not pid:
                        return None
                    return await self._get_project_in_tx(conn, tid, oid, str(pid))

        return self._run(_op())
