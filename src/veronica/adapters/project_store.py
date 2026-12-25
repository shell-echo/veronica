"""Persistent storage adapter for multi-tenant Veronica Projects (SQLite + PostgreSQL port).

Strictly isolates all records by `(tenant_id, owner_principal_id)` and enforces optimistic CAS
versioning (`expected_version`) across PATCH, DELETE, and session bindings, plus deleted-ID
tombstones to prevent delete-recreate ABA version collisions. Zero mandatory external dependencies.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Protocol, Sequence, Tuple, runtime_checkable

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
