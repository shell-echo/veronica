"""Dual-backend Versioned Capability Catalog Store (SQLite WAL + lazy asyncpg PostgreSQL 18).

Persists tenant-owned runtime capabilities (declarative Skills & declarative UI Extensions)
with strict versioned governance semantics:
- Immutable content revisions (`tenant_capability_revisions`) with SHA-256 canonical digests
  and server-assigned provenance (`tenant_untrusted_guidance` / `tenant_declarative_view`).
- Mutable governance pointers (`tenant_capability_definitions`) with monotonic CAS `generation`,
  active/latest revision pointers, and permanent tombstone archival (`state = 'archived'`).
- Atomic per-tenant quota checks, slash command uniqueness, and tool-card binding conflict
  rejection inside SQLite `BEGIN IMMEDIATE` / PostgreSQL `pg_advisory_xact_lock`.

Zero mandatory third-party dependencies (`asyncpg` imported lazily only when PostgreSQL backend is used).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.capability_catalog import (
    CapabilityDefinition,
    CapabilityKey,
    CapabilityKind,
    CapabilityProvenance,
    CapabilityRevision,
    RevisionRef,
    VALID_TENANT_MANAGED_KINDS,
    canonical_json,
    compute_canonical_digest,
    validate_capability_spec,
    validate_resource_id,
    validate_revision_id,
    validate_tenant_id,
)


class CapabilityCatalogConflictError(RuntimeError):
    """Raised on CAS generation conflict, alias/binding collision, quota exceeded, or tombstone violation."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}: {detail}' if detail else code)


def _validate_actor_and_note(actor: object, note: object, *, note_field: str = 'reason') -> Tuple[str, str]:
    if not isinstance(actor, str) or not actor.strip() or len(actor.strip()) > 128 or '\x00' in actor:
        raise ValueError('capability-catalog-invalid-actor')
    if note is None:
        cleaned_note = ''
    elif isinstance(note, str) and '\x00' not in note and len(note.strip()) <= 256:
        cleaned_note = note.strip()
    else:
        raise ValueError(f'capability-catalog-invalid-{note_field}')
    return actor.strip(), cleaned_note


def _validate_managed_kind(kind: object) -> CapabilityKind:
    if not isinstance(kind, str) or kind not in VALID_TENANT_MANAGED_KINDS:
        raise ValueError(f'capability-catalog-unsupported-tenant-kind:{kind}')
    return kind  # type: ignore[return-value]


def _validate_generation(expected_generation: object) -> int:
    if type(expected_generation) is not int or expected_generation < 0:
        raise ValueError('capability-catalog-invalid-expected-generation')
    return expected_generation


def _row_to_definition(row: Mapping[str, Any]) -> CapabilityDefinition:
    key = CapabilityKey(
        kind=str(row['kind']),  # type: ignore[arg-type]
        owner='tenant',
        tenant_id=str(row['tenant_id']),
        resource_id=str(row['resource_id']),
    )
    active_rev = row['active_revision_id']
    slash_cmd = row['slash_command']
    return CapabilityDefinition(
        key=key,
        state=str(row['state']),  # type: ignore[arg-type]
        generation=int(row['generation']),
        active_revision_id=str(active_rev) if active_rev is not None else None,
        latest_revision_id=str(row['latest_revision_id']),
        slash_command=str(slash_cmd) if slash_cmd is not None else None,
        created_by=str(row['created_by']),
        created_at=int(row['created_at']),
        updated_by=str(row['updated_by']),
        updated_at=int(row['updated_at']),
        reason=str(row['reason'] or ''),
    )


def _row_to_revision(row: Mapping[str, Any]) -> CapabilityRevision:
    key = CapabilityKey(
        kind=str(row['kind']),  # type: ignore[arg-type]
        owner='tenant',
        tenant_id=str(row['tenant_id']),
        resource_id=str(row['resource_id']),
    )
    ref = RevisionRef(
        key=key,
        revision_id=str(row['revision_id']),
        digest=str(row['digest']),
    )
    spec = json.loads(str(row['spec_json']))
    prov_raw = json.loads(str(row['provenance_json']))
    provenance = CapabilityProvenance(
        owner=prov_raw['owner'],
        source=prov_raw['source'],
        trust_tier=prov_raw['trust_tier'],
    )
    return CapabilityRevision(
        ref=ref,
        revision_number=int(row['revision_number']),
        spec=spec,
        provenance=provenance,
        created_by=str(row['created_by']),
        created_at=int(row['created_at']),
        change_note=str(row['change_note'] or ''),
    )


def _extract_tool_card_targets(spec: Mapping[str, Any]) -> Tuple[str, ...]:
    if spec.get('surface') != 'tool_result_card':
        return ()
    raw = spec.get('target_tool_names') or ()
    return tuple(str(t) for t in raw)


_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS tenant_capability_definitions (
    tenant_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    state TEXT NOT NULL,
    generation INTEGER NOT NULL,
    active_revision_id TEXT,
    latest_revision_id TEXT NOT NULL,
    slash_command TEXT,
    created_by TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at INTEGER NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (tenant_id, kind, resource_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_tcd_tenant_slash_unique
    ON tenant_capability_definitions (tenant_id, slash_command)
    WHERE kind = 'skill' AND state != 'archived' AND slash_command IS NOT NULL;

CREATE TABLE IF NOT EXISTS tenant_capability_revisions (
    tenant_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    revision_number INTEGER NOT NULL,
    digest TEXT NOT NULL,
    spec_json TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    change_note TEXT NOT NULL,
    PRIMARY KEY (tenant_id, kind, resource_id, revision_id)
);

CREATE INDEX IF NOT EXISTS idx_tcr_lookup
    ON tenant_capability_revisions (tenant_id, kind, resource_id, revision_number DESC);
"""


class SqliteCapabilityCatalogStore:
    """SQLite WAL implementation of `CapabilityCatalogPort`."""

    def __init__(self, db_path: str | Path) -> None:
        self._path = Path(db_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            str(self._path),
            timeout=15.0,
            isolation_level=None,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute('PRAGMA journal_mode=WAL')
            self._conn.execute('PRAGMA synchronous=NORMAL')
            self._conn.execute('PRAGMA foreign_keys=ON')
            self._conn.execute('PRAGMA busy_timeout=15000')
            self._conn.executescript(_SQLITE_SCHEMA)

    @contextlib.contextmanager
    def _write_tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                yield self._conn
                self._conn.execute('COMMIT')
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _check_skill_slash_conflict(
        self,
        conn: sqlite3.Connection,
        tenant_id: str,
        resource_id: str,
        slash_command: str,
    ) -> None:
        # P2-2: Check BOTH live definition slash_command AND latest draft revision slash_command
        # across all other non-archived skills in the tenant so a pending draft alias cannot be hijacked.
        row = conn.execute(
            """
            SELECT resource_id FROM tenant_capability_definitions
            WHERE tenant_id = ? AND kind = 'skill' AND state != 'archived'
              AND slash_command = ? AND resource_id != ?
            """,
            (tenant_id, slash_command, resource_id),
        ).fetchone()
        if row is not None:
            raise CapabilityCatalogConflictError(
                'capability-alias-conflict',
                f'slash_command={slash_command} already bound to {row["resource_id"]}',
            )
        draft_rows = conn.execute(
            """
            SELECT d.resource_id, r.spec_json
            FROM tenant_capability_definitions d
            JOIN tenant_capability_revisions r
              ON r.tenant_id = d.tenant_id AND r.kind = d.kind
             AND r.resource_id = d.resource_id AND r.revision_id = d.latest_revision_id
            WHERE d.tenant_id = ? AND d.kind = 'skill' AND d.state != 'archived'
              AND d.resource_id != ?
            """,
            (tenant_id, resource_id),
        ).fetchall()
        for drow in draft_rows:
            other_spec = json.loads(str(drow['spec_json']))
            other_slash = str(other_spec.get('slash_command') or '').strip().lower()
            if other_slash == slash_command:
                raise CapabilityCatalogConflictError(
                    'capability-alias-conflict',
                    f'slash_command={slash_command} reserved by draft of {drow["resource_id"]}',
                )

    def _check_extension_tool_card_conflict(
        self,
        conn: sqlite3.Connection,
        tenant_id: str,
        resource_id: str,
        spec: Mapping[str, Any],
    ) -> None:
        targets = set(_extract_tool_card_targets(spec))
        if not targets:
            return
        rows = conn.execute(
            """
            SELECT d.resource_id, r.spec_json
            FROM tenant_capability_definitions d
            JOIN tenant_capability_revisions r
              ON r.tenant_id = d.tenant_id AND r.kind = d.kind
             AND r.resource_id = d.resource_id AND r.revision_id = d.active_revision_id
            WHERE d.tenant_id = ? AND d.kind = 'extension' AND d.state = 'active'
              AND d.resource_id != ?
            """,
            (tenant_id, resource_id),
        ).fetchall()
        for row in rows:
            other_spec = json.loads(str(row['spec_json']))
            overlap = targets.intersection(_extract_tool_card_targets(other_spec))
            if overlap:
                tool_name = sorted(overlap)[0]
                raise CapabilityCatalogConflictError(
                    'capability-renderer-conflict',
                    f'tool={tool_name} already bound to active extension {row["resource_id"]}',
                )

    def save_draft(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        spec: Mapping[str, Any],
        actor: str,
        change_note: str = '',
        max_quota: int = 0,
    ) -> Tuple[CapabilityDefinition, CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        actor_clean, note_clean = _validate_actor_and_note(actor, change_note, note_field='change_note')
        normalized_spec, slash_cmd = validate_capability_spec(k, rid, spec)
        digest = compute_canonical_digest(normalized_spec)
        provenance = CapabilityProvenance.for_tenant_capability(k)
        spec_json = canonical_json(normalized_spec)
        prov_json = canonical_json(provenance.to_dict())
        now = int(time.time())

        with self._write_tx() as conn:
            existing = conn.execute(
                """
                SELECT * FROM tenant_capability_definitions
                WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                """,
                (tid, k, rid),
            ).fetchone()

            if existing is not None:
                if str(existing['state']) == 'archived':
                    raise CapabilityCatalogConflictError(
                        'capability-tombstoned',
                        f'{k}:{rid} is permanently archived and cannot be recreated or edited',
                    )
                cur_gen = int(existing['generation'])
                if cur_gen != exp_gen:
                    raise CapabilityCatalogConflictError(
                        'capability-generation-conflict',
                        f'expected={exp_gen},current={cur_gen}',
                    )
                if k == 'skill' and slash_cmd is not None:
                    self._check_skill_slash_conflict(conn, tid, rid, slash_cmd)
                max_row = conn.execute(
                    """
                    SELECT COALESCE(MAX(revision_number), 0) AS max_num
                    FROM tenant_capability_revisions
                    WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                    """,
                    (tid, k, rid),
                ).fetchone()
                next_rev_num = int(max_row['max_num']) + 1
                next_rev_id = f'rev-{next_rev_num}'
                next_gen = cur_gen + 1

                conn.execute(
                    """
                    INSERT INTO tenant_capability_revisions (
                        tenant_id, kind, resource_id, revision_id, revision_number,
                        digest, spec_json, provenance_json, created_by, created_at, change_note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (tid, k, rid, next_rev_id, next_rev_num, digest, spec_json, prov_json, actor_clean, now, note_clean),
                )
                # Keep active_revision_id and live slash_command untouched when already active;
                # update slash_command immediately only if definition has never been active (state == 'draft').
                def_slash = existing['slash_command']
                if str(existing['state']) == 'draft' and k == 'skill':
                    def_slash = slash_cmd
                conn.execute(
                    """
                    UPDATE tenant_capability_definitions
                    SET generation = ?, latest_revision_id = ?, slash_command = ?,
                        updated_by = ?, updated_at = ?, reason = ?
                    WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                    """,
                    (next_gen, next_rev_id, def_slash, actor_clean, now, note_clean, tid, k, rid),
                )
            else:
                if exp_gen != 0:
                    raise CapabilityCatalogConflictError(
                        'capability-generation-conflict',
                        f'expected={exp_gen},current=0',
                    )
                count_row = conn.execute(
                    """
                    SELECT COUNT(*) AS cnt FROM tenant_capability_definitions
                    WHERE tenant_id = ? AND kind = ? AND state != 'archived'
                    """,
                    (tid, k),
                ).fetchone()
                current_count = int(count_row['cnt'])
                if max_quota <= 0 or current_count >= max_quota:
                    raise CapabilityCatalogConflictError(
                        'capability-quota-exceeded',
                        f'kind={k},current={current_count},max={max_quota}',
                    )
                if k == 'skill' and slash_cmd is not None:
                    self._check_skill_slash_conflict(conn, tid, rid, slash_cmd)
                next_rev_num = 1
                next_rev_id = 'rev-1'
                conn.execute(
                    """
                    INSERT INTO tenant_capability_definitions (
                        tenant_id, kind, resource_id, state, generation,
                        active_revision_id, latest_revision_id, slash_command,
                        created_by, created_at, updated_by, updated_at, reason
                    ) VALUES (?, ?, ?, 'draft', 1, NULL, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (tid, k, rid, next_rev_id, slash_cmd, actor_clean, now, actor_clean, now, note_clean),
                )
                conn.execute(
                    """
                    INSERT INTO tenant_capability_revisions (
                        tenant_id, kind, resource_id, revision_id, revision_number,
                        digest, spec_json, provenance_json, created_by, created_at, change_note
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (tid, k, rid, next_rev_id, next_rev_num, digest, spec_json, prov_json, actor_clean, now, note_clean),
                )

            def_row = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
            rev_row = conn.execute(
                """
                SELECT * FROM tenant_capability_revisions
                WHERE tenant_id = ? AND kind = ? AND resource_id = ? AND revision_id = ?
                """,
                (tid, k, rid, next_rev_id),
            ).fetchone()
        return _row_to_definition(def_row), _row_to_revision(rev_row)

    def publish_revision(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        revision_id: str,
        actor: str,
        reason: str = '',
    ) -> Tuple[CapabilityDefinition, CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        rev_id = validate_revision_id(revision_id, 'revision_id')
        actor_clean, reason_clean = _validate_actor_and_note(actor, reason, note_field='reason')
        now = int(time.time())

        with self._write_tx() as conn:
            existing = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
            if existing is None:
                raise KeyError(f'capability-not-found:{k}:{rid}')
            if str(existing['state']) == 'archived':
                raise CapabilityCatalogConflictError('capability-tombstoned', f'{k}:{rid}')
            cur_gen = int(existing['generation'])
            if cur_gen != exp_gen:
                raise CapabilityCatalogConflictError(
                    'capability-generation-conflict',
                    f'expected={exp_gen},current={cur_gen}',
                )
            rev_row = conn.execute(
                """
                SELECT * FROM tenant_capability_revisions
                WHERE tenant_id = ? AND kind = ? AND resource_id = ? AND revision_id = ?
                """,
                (tid, k, rid, rev_id),
            ).fetchone()
            if rev_row is None:
                raise KeyError(f'capability-revision-not-found:{k}:{rid}:{rev_id}')

            rev_spec = json.loads(str(rev_row['spec_json']))
            new_slash: Optional[str] = None
            if k == 'skill':
                new_slash = str(rev_spec.get('slash_command') or '').strip().lower()
                if not new_slash:
                    raise ValueError('capability-catalog-invalid-slash-command')
                self._check_skill_slash_conflict(conn, tid, rid, new_slash)
            elif k == 'extension':
                self._check_extension_tool_card_conflict(conn, tid, rid, rev_spec)

            conn.execute(
                """
                UPDATE tenant_capability_definitions
                SET state = 'active', active_revision_id = ?, slash_command = ?,
                    generation = ?, updated_by = ?, updated_at = ?, reason = ?
                WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                """,
                (rev_id, new_slash, cur_gen + 1, actor_clean, now, reason_clean, tid, k, rid),
            )
            def_row = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
        return _row_to_definition(def_row), _row_to_revision(rev_row)

    def disable_capability(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        actor: str,
        reason: str = '',
    ) -> CapabilityDefinition:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        actor_clean, reason_clean = _validate_actor_and_note(actor, reason, note_field='reason')
        now = int(time.time())

        with self._write_tx() as conn:
            existing = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
            if existing is None:
                raise KeyError(f'capability-not-found:{k}:{rid}')
            if str(existing['state']) == 'archived':
                raise CapabilityCatalogConflictError('capability-tombstoned', f'{k}:{rid}')
            cur_gen = int(existing['generation'])
            if cur_gen != exp_gen:
                raise CapabilityCatalogConflictError(
                    'capability-generation-conflict',
                    f'expected={exp_gen},current={cur_gen}',
                )
            conn.execute(
                """
                UPDATE tenant_capability_definitions
                SET state = 'disabled', generation = ?, updated_by = ?, updated_at = ?, reason = ?
                WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                """,
                (cur_gen + 1, actor_clean, now, reason_clean, tid, k, rid),
            )
            def_row = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
        return _row_to_definition(def_row)

    def archive_capability(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        actor: str,
        reason: str = '',
    ) -> CapabilityDefinition:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        actor_clean, reason_clean = _validate_actor_and_note(actor, reason, note_field='reason')
        now = int(time.time())

        with self._write_tx() as conn:
            existing = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
            if existing is None:
                raise KeyError(f'capability-not-found:{k}:{rid}')
            if str(existing['state']) == 'archived':
                raise CapabilityCatalogConflictError('capability-tombstoned', f'{k}:{rid}')
            cur_gen = int(existing['generation'])
            if cur_gen != exp_gen:
                raise CapabilityCatalogConflictError(
                    'capability-generation-conflict',
                    f'expected={exp_gen},current={cur_gen}',
                )
            conn.execute(
                """
                UPDATE tenant_capability_definitions
                SET state = 'archived', active_revision_id = NULL, slash_command = NULL,
                    generation = ?, updated_by = ?, updated_at = ?, reason = ?
                WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                """,
                (cur_gen + 1, actor_clean, now, reason_clean, tid, k, rid),
            )
            def_row = conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
        return _row_to_definition(def_row)

    def get_definition(
        self,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
    ) -> Optional[CapabilityDefinition]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM tenant_capability_definitions WHERE tenant_id = ? AND kind = ? AND resource_id = ?',
                (tid, k, rid),
            ).fetchone()
        return _row_to_definition(row) if row is not None else None

    def list_definitions(
        self,
        tenant_id: str,
        *,
        kind: Optional[CapabilityKind] = None,
        include_archived: bool = False,
    ) -> List[CapabilityDefinition]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        clauses = ['tenant_id = ?']
        params: List[Any] = [tid]
        if kind is not None:
            clauses.append('kind = ?')
            params.append(_validate_managed_kind(kind))
        if not include_archived:
            clauses.append("state != 'archived'")
        sql = f'SELECT * FROM tenant_capability_definitions WHERE {" AND ".join(clauses)} ORDER BY kind, resource_id'
        with self._lock:
            rows = self._conn.execute(sql, tuple(params)).fetchall()
        return [_row_to_definition(r) for r in rows]

    def get_revision(
        self,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        revision_id: str,
    ) -> Optional[CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        rev_id = validate_revision_id(revision_id, 'revision_id')
        with self._lock:
            row = self._conn.execute(
                """
                SELECT * FROM tenant_capability_revisions
                WHERE tenant_id = ? AND kind = ? AND resource_id = ? AND revision_id = ?
                """,
                (tid, k, rid, rev_id),
            ).fetchone()
        return _row_to_revision(row) if row is not None else None

    def list_revisions(
        self,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
    ) -> List[CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM tenant_capability_revisions
                WHERE tenant_id = ? AND kind = ? AND resource_id = ?
                ORDER BY revision_number DESC
                """,
                (tid, k, rid),
            ).fetchall()
        return [_row_to_revision(r) for r in rows]

    def get_active_revision(
        self,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
    ) -> Optional[Tuple[CapabilityDefinition, CapabilityRevision]]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        with self._lock:
            self._conn.execute('BEGIN DEFERRED')
            try:
                def_row = self._conn.execute(
                    """
                    SELECT * FROM tenant_capability_definitions
                    WHERE tenant_id = ? AND kind = ? AND resource_id = ? AND state = 'active'
                      AND active_revision_id IS NOT NULL
                    """,
                    (tid, k, rid),
                ).fetchone()
                if def_row is None:
                    return None
                rev_row = self._conn.execute(
                    """
                    SELECT * FROM tenant_capability_revisions
                    WHERE tenant_id = ? AND kind = ? AND resource_id = ? AND revision_id = ?
                    """,
                    (tid, k, rid, str(def_row['active_revision_id'])),
                ).fetchone()
            finally:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
        if rev_row is None:
            return None
        return _row_to_definition(def_row), _row_to_revision(rev_row)

    def list_active_revisions(
        self,
        tenant_id: str,
        *,
        kind: CapabilityKind,
    ) -> List[Tuple[CapabilityDefinition, CapabilityRevision]]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        with self._lock:
            self._conn.execute('BEGIN DEFERRED')
            try:
                def_rows = self._conn.execute(
                    """
                    SELECT * FROM tenant_capability_definitions
                    WHERE tenant_id = ? AND kind = ? AND state = 'active'
                      AND active_revision_id IS NOT NULL
                    ORDER BY resource_id
                    """,
                    (tid, k),
                ).fetchall()
                results: List[Tuple[CapabilityDefinition, CapabilityRevision]] = []
                for def_row in def_rows:
                    rev_row = self._conn.execute(
                        """
                        SELECT * FROM tenant_capability_revisions
                        WHERE tenant_id = ? AND kind = ? AND resource_id = ? AND revision_id = ?
                        """,
                        (tid, k, str(def_row['resource_id']), str(def_row['active_revision_id'])),
                    ).fetchone()
                    if rev_row is not None:
                        results.append((_row_to_definition(def_row), _row_to_revision(rev_row)))
            finally:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
        return results


_PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS tenant_capability_definitions (
    tenant_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    state TEXT NOT NULL,
    generation BIGINT NOT NULL,
    active_revision_id TEXT,
    latest_revision_id TEXT NOT NULL,
    slash_command TEXT,
    created_by TEXT NOT NULL,
    created_at BIGINT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at BIGINT NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (tenant_id, kind, resource_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_tcd_tenant_slash_unique
    ON tenant_capability_definitions (tenant_id, slash_command)
    WHERE kind = 'skill' AND state != 'archived' AND slash_command IS NOT NULL;

CREATE TABLE IF NOT EXISTS tenant_capability_revisions (
    tenant_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    revision_number BIGINT NOT NULL,
    digest TEXT NOT NULL,
    spec_json TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at BIGINT NOT NULL,
    change_note TEXT NOT NULL,
    PRIMARY KEY (tenant_id, kind, resource_id, revision_id)
);

CREATE INDEX IF NOT EXISTS idx_tcr_lookup
    ON tenant_capability_revisions (tenant_id, kind, resource_id, revision_number DESC);
"""


class PostgresCapabilityCatalogStore:
    """PostgreSQL 18 implementation of `CapabilityCatalogPort` via lazy `asyncpg`."""

    def __init__(self, dsn: str, *, min_size: int = 1, max_size: int = 8) -> None:
        if not isinstance(dsn, str) or not dsn.strip():
            raise ValueError('capability-catalog-invalid-pg-dsn')
        self._dsn = dsn.strip()
        self._min_size = min_size
        self._max_size = max_size
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            min_size=self._min_size,
            max_size=self._max_size,
        )
        self._pool: Any = None
        self._closed = False
        try:
            self._run(self._init_pool_and_schema())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('capability-catalog-store-closed')
        return self._runtime_loop.run(coro, timeout=30.0)

    async def _init_pool_and_schema(self) -> None:
        assert self._pool_handle is not None
        self._pool = await self._pool_handle.get_pool()
        schema_handle = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='schema_init',
        )
        try:
            schema_pool = await schema_handle.get_pool()
            async with schema_pool.acquire() as conn:
                await conn.execute(_PG_SCHEMA)
        finally:
            await schema_handle.aclose()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._pool = None
        handle = self._pool_handle
        self._pool_handle = None
        if handle is not None:
            handle.close()

    async def _pg_check_slash(
        self, conn: Any, tenant_id: str, resource_id: str, slash_command: str,
    ) -> None:
        row = await conn.fetchrow(
            """
            SELECT resource_id FROM tenant_capability_definitions
            WHERE tenant_id = $1 AND kind = 'skill' AND state != 'archived'
              AND slash_command = $2 AND resource_id != $3
            """,
            tenant_id, slash_command, resource_id,
        )
        if row is not None:
            raise CapabilityCatalogConflictError(
                'capability-alias-conflict',
                f'slash_command={slash_command} already bound to {row["resource_id"]}',
            )
        draft_rows = await conn.fetch(
            """
            SELECT d.resource_id, r.spec_json
            FROM tenant_capability_definitions d
            JOIN tenant_capability_revisions r
              ON r.tenant_id = d.tenant_id AND r.kind = d.kind
             AND r.resource_id = d.resource_id AND r.revision_id = d.latest_revision_id
            WHERE d.tenant_id = $1 AND d.kind = 'skill' AND d.state != 'archived'
              AND d.resource_id != $2
            """,
            tenant_id, resource_id,
        )
        for drow in draft_rows:
            other_spec = json.loads(str(drow['spec_json']))
            other_slash = str(other_spec.get('slash_command') or '').strip().lower()
            if other_slash == slash_command:
                raise CapabilityCatalogConflictError(
                    'capability-alias-conflict',
                    f'slash_command={slash_command} reserved by draft of {drow["resource_id"]}',
                )

    async def _pg_check_ext_tool_card(
        self, conn: Any, tenant_id: str, resource_id: str, spec: Mapping[str, Any],
    ) -> None:
        targets = set(_extract_tool_card_targets(spec))
        if not targets:
            return
        rows = await conn.fetch(
            """
            SELECT d.resource_id, r.spec_json
            FROM tenant_capability_definitions d
            JOIN tenant_capability_revisions r
              ON r.tenant_id = d.tenant_id AND r.kind = d.kind
             AND r.resource_id = d.resource_id AND r.revision_id = d.active_revision_id
            WHERE d.tenant_id = $1 AND d.kind = 'extension' AND d.state = 'active'
              AND d.resource_id != $2
            """,
            tenant_id, resource_id,
        )
        for row in rows:
            other_spec = json.loads(str(row['spec_json']))
            overlap = targets.intersection(_extract_tool_card_targets(other_spec))
            if overlap:
                tool_name = sorted(overlap)[0]
                raise CapabilityCatalogConflictError(
                    'capability-renderer-conflict',
                    f'tool={tool_name} already bound to active extension {row["resource_id"]}',
                )

    def save_draft(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        spec: Mapping[str, Any],
        actor: str,
        change_note: str = '',
        max_quota: int = 0,
    ) -> Tuple[CapabilityDefinition, CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        actor_clean, note_clean = _validate_actor_and_note(actor, change_note, note_field='change_note')
        normalized_spec, slash_cmd = validate_capability_spec(k, rid, spec)
        digest = compute_canonical_digest(normalized_spec)
        provenance = CapabilityProvenance.for_tenant_capability(k)
        spec_json = canonical_json(normalized_spec)
        prov_json = canonical_json(provenance.to_dict())
        now = int(time.time())

        async def _op() -> Tuple[CapabilityDefinition, CapabilityRevision]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        "SELECT pg_advisory_xact_lock(hashtext('capcat:' || $1 || ':' || $2))",
                        tid, k,
                    )
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                        FOR UPDATE
                        """,
                        tid, k, rid,
                    )
                    if existing is not None:
                        if str(existing['state']) == 'archived':
                            raise CapabilityCatalogConflictError(
                                'capability-tombstoned',
                                f'{k}:{rid} is permanently archived and cannot be recreated or edited',
                            )
                        cur_gen = int(existing['generation'])
                        if cur_gen != exp_gen:
                            raise CapabilityCatalogConflictError(
                                'capability-generation-conflict',
                                f'expected={exp_gen},current={cur_gen}',
                            )
                        if k == 'skill' and slash_cmd is not None:
                            await self._pg_check_slash(conn, tid, rid, slash_cmd)
                        max_num = await conn.fetchval(
                            """
                            SELECT COALESCE(MAX(revision_number), 0)
                            FROM tenant_capability_revisions
                            WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                            """,
                            tid, k, rid,
                        )
                        next_rev_num = int(max_num) + 1
                        next_rev_id = f'rev-{next_rev_num}'
                        await conn.execute(
                            """
                            INSERT INTO tenant_capability_revisions (
                                tenant_id, kind, resource_id, revision_id, revision_number,
                                digest, spec_json, provenance_json, created_by, created_at, change_note
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                            """,
                            tid, k, rid, next_rev_id, next_rev_num, digest, spec_json, prov_json, actor_clean, now, note_clean,
                        )
                        def_slash = existing['slash_command']
                        if str(existing['state']) == 'draft' and k == 'skill':
                            def_slash = slash_cmd
                        await conn.execute(
                            """
                            UPDATE tenant_capability_definitions
                            SET generation = $1, latest_revision_id = $2, slash_command = $3,
                                updated_by = $4, updated_at = $5, reason = $6
                            WHERE tenant_id = $7 AND kind = $8 AND resource_id = $9
                            """,
                            cur_gen + 1, next_rev_id, def_slash, actor_clean, now, note_clean, tid, k, rid,
                        )
                    else:
                        if exp_gen != 0:
                            raise CapabilityCatalogConflictError(
                                'capability-generation-conflict',
                                f'expected={exp_gen},current=0',
                            )
                        current_count = int(await conn.fetchval(
                            """
                            SELECT COUNT(*) FROM tenant_capability_definitions
                            WHERE tenant_id = $1 AND kind = $2 AND state != 'archived'
                            """,
                            tid, k,
                        ))
                        if max_quota <= 0 or current_count >= max_quota:
                            raise CapabilityCatalogConflictError(
                                'capability-quota-exceeded',
                                f'kind={k},current={current_count},max={max_quota}',
                            )
                        if k == 'skill' and slash_cmd is not None:
                            await self._pg_check_slash(conn, tid, rid, slash_cmd)
                        next_rev_num = 1
                        next_rev_id = 'rev-1'
                        await conn.execute(
                            """
                            INSERT INTO tenant_capability_definitions (
                                tenant_id, kind, resource_id, state, generation,
                                active_revision_id, latest_revision_id, slash_command,
                                created_by, created_at, updated_by, updated_at, reason
                            ) VALUES ($1, $2, $3, 'draft', 1, NULL, $4, $5, $6, $7, $8, $9, $10)
                            """,
                            tid, k, rid, next_rev_id, slash_cmd, actor_clean, now, actor_clean, now, note_clean,
                        )
                        await conn.execute(
                            """
                            INSERT INTO tenant_capability_revisions (
                                tenant_id, kind, resource_id, revision_id, revision_number,
                                digest, spec_json, provenance_json, created_by, created_at, change_note
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                            """,
                            tid, k, rid, next_rev_id, next_rev_num, digest, spec_json, prov_json, actor_clean, now, note_clean,
                        )

                    def_row = await conn.fetchrow(
                        'SELECT * FROM tenant_capability_definitions WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3',
                        tid, k, rid,
                    )
                    rev_row = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_revisions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3 AND revision_id = $4
                        """,
                        tid, k, rid, next_rev_id,
                    )
                    return _row_to_definition(dict(def_row)), _row_to_revision(dict(rev_row))

        return self._run(_op())

    def publish_revision(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        revision_id: str,
        actor: str,
        reason: str = '',
    ) -> Tuple[CapabilityDefinition, CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        rev_id = validate_revision_id(revision_id, 'revision_id')
        actor_clean, reason_clean = _validate_actor_and_note(actor, reason, note_field='reason')
        now = int(time.time())

        async def _op() -> Tuple[CapabilityDefinition, CapabilityRevision]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        "SELECT pg_advisory_xact_lock(hashtext('capcat:' || $1 || ':' || $2))",
                        tid, k,
                    )
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                        FOR UPDATE
                        """,
                        tid, k, rid,
                    )
                    if existing is None:
                        raise KeyError(f'capability-not-found:{k}:{rid}')
                    if str(existing['state']) == 'archived':
                        raise CapabilityCatalogConflictError('capability-tombstoned', f'{k}:{rid}')
                    cur_gen = int(existing['generation'])
                    if cur_gen != exp_gen:
                        raise CapabilityCatalogConflictError(
                            'capability-generation-conflict',
                            f'expected={exp_gen},current={cur_gen}',
                        )
                    rev_row = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_revisions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3 AND revision_id = $4
                        """,
                        tid, k, rid, rev_id,
                    )
                    if rev_row is None:
                        raise KeyError(f'capability-revision-not-found:{k}:{rid}:{rev_id}')
                    rev_spec = json.loads(str(rev_row['spec_json']))
                    new_slash: Optional[str] = None
                    if k == 'skill':
                        new_slash = str(rev_spec.get('slash_command') or '').strip().lower()
                        if not new_slash:
                            raise ValueError('capability-catalog-invalid-slash-command')
                        await self._pg_check_slash(conn, tid, rid, new_slash)
                    elif k == 'extension':
                        await self._pg_check_ext_tool_card(conn, tid, rid, rev_spec)

                    await conn.execute(
                        """
                        UPDATE tenant_capability_definitions
                        SET state = 'active', active_revision_id = $1, slash_command = $2,
                            generation = $3, updated_by = $4, updated_at = $5, reason = $6
                        WHERE tenant_id = $7 AND kind = $8 AND resource_id = $9
                        """,
                        rev_id, new_slash, cur_gen + 1, actor_clean, now, reason_clean, tid, k, rid,
                    )
                    def_row = await conn.fetchrow(
                        'SELECT * FROM tenant_capability_definitions WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3',
                        tid, k, rid,
                    )
                    return _row_to_definition(dict(def_row)), _row_to_revision(dict(rev_row))

        return self._run(_op())

    def disable_capability(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        actor: str,
        reason: str = '',
    ) -> CapabilityDefinition:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        actor_clean, reason_clean = _validate_actor_and_note(actor, reason, note_field='reason')
        now = int(time.time())

        async def _op() -> CapabilityDefinition:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                        FOR UPDATE
                        """,
                        tid, k, rid,
                    )
                    if existing is None:
                        raise KeyError(f'capability-not-found:{k}:{rid}')
                    if str(existing['state']) == 'archived':
                        raise CapabilityCatalogConflictError('capability-tombstoned', f'{k}:{rid}')
                    cur_gen = int(existing['generation'])
                    if cur_gen != exp_gen:
                        raise CapabilityCatalogConflictError(
                            'capability-generation-conflict',
                            f'expected={exp_gen},current={cur_gen}',
                        )
                    await conn.execute(
                        """
                        UPDATE tenant_capability_definitions
                        SET state = 'disabled', generation = $1, updated_by = $2, updated_at = $3, reason = $4
                        WHERE tenant_id = $5 AND kind = $6 AND resource_id = $7
                        """,
                        cur_gen + 1, actor_clean, now, reason_clean, tid, k, rid,
                    )
                    def_row = await conn.fetchrow(
                        'SELECT * FROM tenant_capability_definitions WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3',
                        tid, k, rid,
                    )
                    return _row_to_definition(dict(def_row))

        return self._run(_op())

    def archive_capability(
        self,
        *,
        tenant_id: str,
        kind: CapabilityKind,
        resource_id: str,
        expected_generation: int,
        actor: str,
        reason: str = '',
    ) -> CapabilityDefinition:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = _validate_generation(expected_generation)
        actor_clean, reason_clean = _validate_actor_and_note(actor, reason, note_field='reason')
        now = int(time.time())

        async def _op() -> CapabilityDefinition:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                        FOR UPDATE
                        """,
                        tid, k, rid,
                    )
                    if existing is None:
                        raise KeyError(f'capability-not-found:{k}:{rid}')
                    if str(existing['state']) == 'archived':
                        raise CapabilityCatalogConflictError('capability-tombstoned', f'{k}:{rid}')
                    cur_gen = int(existing['generation'])
                    if cur_gen != exp_gen:
                        raise CapabilityCatalogConflictError(
                            'capability-generation-conflict',
                            f'expected={exp_gen},current={cur_gen}',
                        )
                    await conn.execute(
                        """
                        UPDATE tenant_capability_definitions
                        SET state = 'archived', active_revision_id = NULL, slash_command = NULL,
                            generation = $1, updated_by = $2, updated_at = $3, reason = $4
                        WHERE tenant_id = $5 AND kind = $6 AND resource_id = $7
                        """,
                        cur_gen + 1, actor_clean, now, reason_clean, tid, k, rid,
                    )
                    def_row = await conn.fetchrow(
                        'SELECT * FROM tenant_capability_definitions WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3',
                        tid, k, rid,
                    )
                    return _row_to_definition(dict(def_row))

        return self._run(_op())

    def get_definition(
        self, tenant_id: str, kind: CapabilityKind, resource_id: str,
    ) -> Optional[CapabilityDefinition]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')

        async def _op() -> Optional[CapabilityDefinition]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM tenant_capability_definitions WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3',
                    tid, k, rid,
                )
                return _row_to_definition(dict(row)) if row is not None else None

        return self._run(_op())

    def list_definitions(
        self, tenant_id: str, *, kind: Optional[CapabilityKind] = None, include_archived: bool = False,
    ) -> List[CapabilityDefinition]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind) if kind is not None else None

        async def _op() -> List[CapabilityDefinition]:
            async with self._pool.acquire() as conn:
                if k is not None and not include_archived:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND state != 'archived'
                        ORDER BY kind, resource_id
                        """,
                        tid, k,
                    )
                elif k is not None:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2
                        ORDER BY kind, resource_id
                        """,
                        tid, k,
                    )
                elif not include_archived:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND state != 'archived'
                        ORDER BY kind, resource_id
                        """,
                        tid,
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1
                        ORDER BY kind, resource_id
                        """,
                        tid,
                    )
                return [_row_to_definition(dict(r)) for r in rows]

        return self._run(_op())

    def get_revision(
        self, tenant_id: str, kind: CapabilityKind, resource_id: str, revision_id: str,
    ) -> Optional[CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')
        rev_id = validate_revision_id(revision_id, 'revision_id')

        async def _op() -> Optional[CapabilityRevision]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT * FROM tenant_capability_revisions
                    WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3 AND revision_id = $4
                    """,
                    tid, k, rid, rev_id,
                )
                return _row_to_revision(dict(row)) if row is not None else None

        return self._run(_op())

    def list_revisions(
        self, tenant_id: str, kind: CapabilityKind, resource_id: str,
    ) -> List[CapabilityRevision]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')

        async def _op() -> List[CapabilityRevision]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT * FROM tenant_capability_revisions
                    WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                    ORDER BY revision_number DESC
                    """,
                    tid, k, rid,
                )
                return [_row_to_revision(dict(r)) for r in rows]

        return self._run(_op())

    def get_active_revision(
        self, tenant_id: str, kind: CapabilityKind, resource_id: str,
    ) -> Optional[Tuple[CapabilityDefinition, CapabilityRevision]]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)
        rid = validate_resource_id(resource_id, 'resource_id')

        async def _op() -> Optional[Tuple[CapabilityDefinition, CapabilityRevision]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(readonly=True):
                    def_row = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3
                          AND state = 'active' AND active_revision_id IS NOT NULL
                        """,
                        tid, k, rid,
                    )
                    if def_row is None:
                        return None
                    rev_row = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_capability_revisions
                        WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3 AND revision_id = $4
                        """,
                        tid, k, rid, str(def_row['active_revision_id']),
                    )
                    if rev_row is None:
                        return None
                    return _row_to_definition(dict(def_row)), _row_to_revision(dict(rev_row))

        return self._run(_op())

    def list_active_revisions(
        self, tenant_id: str, *, kind: CapabilityKind,
    ) -> List[Tuple[CapabilityDefinition, CapabilityRevision]]:
        tid = validate_tenant_id(tenant_id, 'tenant_id')
        k = _validate_managed_kind(kind)

        async def _op() -> List[Tuple[CapabilityDefinition, CapabilityRevision]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(readonly=True):
                    def_rows = await conn.fetch(
                        """
                        SELECT * FROM tenant_capability_definitions
                        WHERE tenant_id = $1 AND kind = $2 AND state = 'active'
                          AND active_revision_id IS NOT NULL
                        ORDER BY resource_id
                        """,
                        tid, k,
                    )
                    results: List[Tuple[CapabilityDefinition, CapabilityRevision]] = []
                    for def_row in def_rows:
                        rev_row = await conn.fetchrow(
                            """
                            SELECT * FROM tenant_capability_revisions
                            WHERE tenant_id = $1 AND kind = $2 AND resource_id = $3 AND revision_id = $4
                            """,
                            tid, k, str(def_row['resource_id']), str(def_row['active_revision_id']),
                        )
                        if rev_row is not None:
                            results.append((_row_to_definition(dict(def_row)), _row_to_revision(dict(rev_row))))
                    return results

        return self._run(_op())


class TenantCatalogSkillSource:
    """Domain-specific `SkillSourcePort` backed by `CapabilityCatalogPort` (strict digest verification)."""

    def __init__(self, store: Any) -> None:
        self._store = store

    def load(self, ref: RevisionRef) -> CapabilityRevision:
        if ref.key.owner != 'tenant' or ref.key.kind != 'skill' or ref.key.tenant_id is None:
            raise ValueError('tenant-skill-source-invalid-key')
        rev = self._store.get_revision(ref.key.tenant_id, 'skill', ref.key.resource_id, ref.revision_id)
        if rev is None:
            raise KeyError(f'tenant-skill-revision-not-found:{ref.key.resource_id}:{ref.revision_id}')
        # P2-3: Recompute canonical digest over actual loaded spec content to detect storage corruption/tampering!
        computed = compute_canonical_digest(rev.spec)
        if rev.ref.digest != ref.digest or computed != ref.digest:
            raise PermissionError('tenant-skill-digest-mismatch')
        return rev


class TenantCatalogExtensionSource:
    """Domain-specific `ExtensionSourcePort` backed by `CapabilityCatalogPort` (strict digest verification)."""

    def __init__(self, store: Any) -> None:
        self._store = store

    def load(self, ref: RevisionRef) -> CapabilityRevision:
        if ref.key.owner != 'tenant' or ref.key.kind != 'extension' or ref.key.tenant_id is None:
            raise ValueError('tenant-extension-source-invalid-key')
        rev = self._store.get_revision(ref.key.tenant_id, 'extension', ref.key.resource_id, ref.revision_id)
        if rev is None:
            raise KeyError(f'tenant-extension-revision-not-found:{ref.key.resource_id}:{ref.revision_id}')
        computed = compute_canonical_digest(rev.spec)
        if rev.ref.digest != ref.digest or computed != ref.digest:
            raise PermissionError('tenant-extension-digest-mismatch')
        return rev
