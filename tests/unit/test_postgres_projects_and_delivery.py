"""Unit tests for PostgresProjectStore, PostgresDeliveryStore, authority bundles, and runtime PG wiring.

Runs cleanly with zero external dependencies (`asyncpg` is NOT required).
"""

from __future__ import annotations

import base64
from contextlib import asynccontextmanager, closing
import hashlib
import json
from pathlib import Path
import shlex
import sqlite3
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from veronica.adapters.artifact_blob_boundary import MAX_BYTES
from veronica.adapters.postgres_delivery_store import (
    AuthorityBundle,
    DELIVERY_BLOB_CHUNK_SIZE,
    MAX_AUTHORITY_DB_BYTES,
    PostgresDeliveryStore,
    capture_authority_bundle,
    compute_authority_bundle_sha256,
    compute_owner_hash,
    snapshot_sqlite_file,
    split_blob_chunks,
    validate_delivery_postgres_dsn,
    verify_and_materialize_authority_bundle,
)
from veronica.adapters.project_store import (
    PostgresProjectStore,
    ProjectConflictError,
    ProjectNotFoundError,
    SqliteProjectStore,
    validate_project_postgres_dsn,
)
from veronica.adapters.sandbox_file_worker import operate
from veronica.artifact_authority import ArtifactAuthority
from veronica.artifact_delivery import ArtifactDelivery


class _FakeProjectPgConn:
    """In-memory SQLite-backed fake asyncpg connection verifying advisory locks, REPEATABLE READ, and SQL shapes."""

    def __init__(self, db: sqlite3.Connection, log: list) -> None:
        self._db = db
        self._log = log

    @asynccontextmanager
    async def transaction(self, *, isolation: str = 'read_committed', readonly: bool = False):
        self._log.append(('tx_start', isolation, readonly))
        try:
            yield
            self._log.append(('tx_commit', isolation, readonly))
        except BaseException:
            self._log.append(('tx_rollback', isolation, readonly))
            raise

    @staticmethod
    def _to_sqlite(sql: str, args: tuple) -> tuple[str, list]:
        s = ' '.join(sql.strip().split())
        if s.startswith('SELECT pg_advisory_'):
            return '__LOCK__', list(args)
        # Translate Postgres `ANY($3::text[])` to SQLite `IN (?, ?, ...)`
        if 'project_id = ANY($3::text[])' in s:
            pids = list(args[2])
            placeholders = ','.join('?' for _ in pids)
            s = s.replace('project_id = ANY($3::text[])', f'project_id IN ({placeholders})')
            s = s.replace('$1', '?').replace('$2', '?')
            return s, [args[0], args[1], *pids]
        # Replace $13..$1 in descending order so $1 does not clobber $10
        out_sql = s
        for i in range(len(args), 0, -1):
            out_sql = out_sql.replace(f'${i}', '?')
        out_sql = out_sql.replace('EXCLUDED.', 'excluded.')
        return out_sql, list(args)

    async def execute(self, sql: str, *args) -> str:
        s = ' '.join(sql.strip().split())
        self._log.append(('execute', s, args))
        if s.startswith('SELECT pg_advisory_'):
            return 'SELECT 1'
        if s.startswith('CREATE TABLE') or s.startswith('CREATE INDEX'):
            self._db.execute(s)
            return 'CREATE'
        q, params = self._to_sqlite(sql, args)
        cur = self._db.execute(q, params)
        verb = q.split()[0].upper()
        if verb == 'INSERT':
            return f'INSERT 0 {cur.rowcount}'
        if verb in ('UPDATE', 'DELETE'):
            return f'{verb} {cur.rowcount}'
        return 'OK'

    async def fetch(self, sql: str, *args):
        s = ' '.join(sql.strip().split())
        self._log.append(('fetch', s, args))
        q, params = self._to_sqlite(sql, args)
        rows = self._db.execute(q, params).fetchall()
        return [dict(r) for r in rows]

    async def fetchrow(self, sql: str, *args):
        s = ' '.join(sql.strip().split())
        self._log.append(('fetchrow', s, args))
        q, params = self._to_sqlite(sql, args)
        row = self._db.execute(q, params).fetchone()
        return dict(row) if row is not None else None


class _FakePgPool:
    def __init__(self, conn: _FakeProjectPgConn) -> None:
        self._conn = conn
        self.closed = False

    @asynccontextmanager
    async def acquire(self):
        yield self._conn

    async def close(self) -> None:
        self.closed = True


class PostgresProjectStoreUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        self._db = sqlite3.connect(':memory:', check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute('PRAGMA foreign_keys=ON')
        self._log: list = []
        self._conn = _FakeProjectPgConn(self._db, self._log)
        self._pool = _FakePgPool(self._conn)

        async def _factory(_dsn: str):
            return self._pool

        self.store = PostgresProjectStore('postgresql://veronica:pw@127.0.0.1:5432/veronica', pool_factory=_factory)

    def tearDown(self) -> None:
        self.store.close()
        self._db.close()

    def test_dsn_validation_and_lazy_asyncpg_import(self) -> None:
        with self.assertRaisesRegex(ValueError, 'project-postgres-invalid-dsn'):
            validate_project_postgres_dsn('')
        with self.assertRaisesRegex(ValueError, 'project-postgres-invalid-dsn'):
            validate_project_postgres_dsn('mysql://u:p@127.0.0.1/db')
        self.assertEqual(
            validate_project_postgres_dsn('postgresql://u:p@127.0.0.1:5432/db'),
            'postgresql://u:p@127.0.0.1:5432/db',
        )
        with patch.dict('sys.modules', {'asyncpg': None}):
            with self.assertRaisesRegex(RuntimeError, 'project-postgres-store-requires-asyncpg'):
                PostgresProjectStore('postgresql://u:p@127.0.0.1:5432/db')

    def test_advisory_locks_cas_rebind_tombstone_and_paginated_list(self) -> None:
        # Schema init acquired and released advisory lock
        lock_ops = [entry[1] for entry in self._log if entry[0] == 'execute' and 'pg_advisory_' in entry[1]]
        self.assertTrue(any('pg_advisory_lock(' in op for op in lock_ops))
        self.assertTrue(any('pg_advisory_unlock(' in op for op in lock_ops))

        self._log.clear()
        p1 = self.store.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_a', name='Alpha')
        p2 = self.store.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_b', name='Beta')
        p3 = self.store.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_c', name='Gamma')
        self.assertEqual(p1.version, 1)

        # Every write acquired transaction-scoped advisory lock
        xact_locks = [e for e in self._log if e[0] == 'execute' and 'pg_advisory_xact_lock' in e[1]]
        self.assertEqual(len(xact_locks), 3)

        # CAS update: success then stale conflict
        u1 = self.store.update_project(
            tenant_id='acme',
            owner_principal_id='alice',
            project_id='proj_a',
            expected_version=1,
            name='Alpha v2',
        )
        self.assertEqual(u1.version, 2)
        with self.assertRaises(ProjectConflictError):
            self.store.update_project(
                tenant_id='acme',
                owner_principal_id='alice',
                project_id='proj_a',
                expected_version=1,
                name='Stale',
            )
        with self.assertRaises(ProjectNotFoundError):
            self.store.update_project(
                tenant_id='acme',
                owner_principal_id='alice',
                project_id='proj_missing',
                expected_version=1,
                name='Ghost',
            )

        # Bind session -> duplicate bind is no-op (no version bump) -> rebind bumps BOTH projects!
        b1 = self.store.bind_session(tenant_id='acme', owner_principal_id='alice', project_id='proj_a', session_id='s1')
        self.assertEqual(b1.version, 3)
        b1_dup = self.store.bind_session(tenant_id='acme', owner_principal_id='alice', project_id='proj_a', session_id='s1')
        self.assertEqual(b1_dup.version, 3)

        b2 = self.store.bind_session(tenant_id='acme', owner_principal_id='alice', project_id='proj_b', session_id='s1')
        self.assertEqual(b2.version, 2)
        self.assertEqual(b2.session_ids, ('s1',))
        p1_after = self.store.get_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_a')
        assert p1_after is not None
        self.assertEqual(p1_after.version, 4)
        self.assertEqual(p1_after.session_ids, ())

        # Unbind missing session is no-op (no version bump)
        u_noop = self.store.unbind_session(tenant_id='acme', owner_principal_id='alice', project_id='proj_a', session_id='s1')
        self.assertEqual(u_noop.version, 4)

        # Paginated list_projects uses REPEATABLE READ and ANY($3::text[]) ONLY for paginated project_ids
        self._log.clear()
        page = self.store.list_projects(tenant_id='acme', owner_principal_id='alice', limit=1, offset=0)
        self.assertEqual(len(page), 1)
        self.assertIn(('tx_start', 'repeatable_read', True), self._log)
        sess_fetches = [e for e in self._log if e[0] == 'fetch' and 'ANY($3::text[])' in e[1]]
        self.assertEqual(len(sess_fetches), 1)
        self.assertEqual(len(sess_fetches[0][2][2]), 1)

        # purge_session_bindings removes s1, tombstones s1, and bumps proj_b version (2 -> 3)
        self._log.clear()
        purged = self.store.purge_session_bindings(tenant_id='acme', session_id='s1')
        self.assertEqual(purged, 1)
        p2_after = self.store.get_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_b')
        assert p2_after is not None
        self.assertEqual(p2_after.session_ids, ())
        self.assertEqual(p2_after.version, 3)

        # P1 #2: Session tombstone permanently blocks late bind_session after purge_session_bindings
        with self.assertRaisesRegex(ProjectConflictError, 'project-session-erased'):
            self.store.bind_session(tenant_id='acme', owner_principal_id='alice', project_id='proj_b', session_id='s1')
        with self.assertRaisesRegex(ProjectConflictError, 'project-session-erased'):
            self.store.bind_session(tenant_id='acme', owner_principal_id='alice', project_id='proj_a', session_id='s1')

        # Delete + tombstone blocks recreate ABA forever
        with self.assertRaises(ProjectConflictError):
            self.store.delete_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_c', expected_version=99)
        self.assertTrue(
            self.store.delete_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_c', expected_version=1)
        )
        with self.assertRaisesRegex(ProjectConflictError, 'project-id-tombstoned'):
            self.store.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_c', name='ABA')

    def test_sqlite_purge_session_bindings_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sq = SqliteProjectStore(Path(tmp) / 'projects.sqlite')
            try:
                p = sq.create_project(tenant_id='acme', owner_principal_id='alice', name='P1')
                sq.bind_session(tenant_id='acme', owner_principal_id='alice', project_id=p.project_id, session_id='sess-z')
                self.assertEqual(sq.purge_session_bindings(tenant_id='acme', session_id='sess-z'), 1)
                after = sq.get_project(tenant_id='acme', owner_principal_id='alice', project_id=p.project_id)
                assert after is not None
                self.assertEqual(after.session_ids, ())
                self.assertEqual(after.version, 3)
                self.assertEqual(sq.purge_session_bindings(tenant_id='acme', session_id='sess-z'), 0)
                # P1 #2: SQLite erased session tombstone also rejects late bind_session
                with self.assertRaisesRegex(ProjectConflictError, 'project-session-erased'):
                    sq.bind_session(tenant_id='acme', owner_principal_id='alice', project_id=p.project_id, session_id='sess-z')
            finally:
                sq.close()


class AuthorityBundleAndBlobUnitTests(unittest.TestCase):
    def test_delivery_dsn_and_lazy_asyncpg(self) -> None:
        with self.assertRaisesRegex(ValueError, 'delivery-postgres-invalid-dsn'):
            validate_delivery_postgres_dsn('http://localhost:5432/db')
        with patch.dict('sys.modules', {'asyncpg': None}):
            with self.assertRaisesRegex(RuntimeError, 'delivery-postgres-store-requires-asyncpg'):
                PostgresDeliveryStore('postgresql://u:p@127.0.0.1:5432/db')

    def test_split_blob_chunks_boundaries(self) -> None:
        sha0, c0 = split_blob_chunks(b'')
        self.assertEqual(sha0, hashlib.sha256(b'').hexdigest())
        self.assertEqual(c0, [])

        raw = b'A' * (DELIVERY_BLOB_CHUNK_SIZE * 2 + 123)
        sha, chunks = split_blob_chunks(raw)
        self.assertEqual(sha, hashlib.sha256(raw).hexdigest())
        self.assertEqual(len(chunks), 3)
        self.assertEqual([idx for idx, _, _ in chunks], [0, 1, 2])
        self.assertEqual(b''.join(piece for _, _, piece in chunks), raw)

        with self.assertRaisesRegex(PermissionError, 'blob-size-exceeded'):
            split_blob_chunks(b'x' * (MAX_BYTES + 1))

    def test_sqlite_backup_snapshot_and_authority_bundle_integrity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev = 'rev_' + 'a' * 32
            rev_dir = root / rev
            rev_dir.mkdir(mode=0o700)

            # Create WAL-mode SQLite DBs to confirm conn.backup() produces a clean standalone image
            for fname in ('scan.sqlite', 'eligibility.sqlite'):
                with closing(sqlite3.connect(str(rev_dir / fname))) as c:
                    c.execute('PRAGMA journal_mode=WAL')
                    c.execute('CREATE TABLE t (k TEXT PRIMARY KEY, v TEXT)')
                    c.execute('INSERT INTO t VALUES (?, ?)', ('ok', fname))
                    c.commit()

            # Disallowed filename rejected
            evil = rev_dir / 'evil.sqlite'
            evil.write_bytes(b'nope')
            with self.assertRaisesRegex(PermissionError, 'delivery-authority-file-disallowed'):
                snapshot_sqlite_file(evil)

            owner_hash = compute_owner_hash(('acme', 'alice', 's1'))
            bundle = capture_authority_bundle(
                rev_dir,
                owner_hash=owner_hash,
                generation=1,
                revision=rev,
                bundle_seq=1,
                subject_digest='sub_1',
                decision_digest='dec_1',
            )

            # Valid materialize succeeds into 0700 dir with 0600 files
            out_root = root / 'mat_ok'
            out_root.mkdir(mode=0o700)
            mat_dir = verify_and_materialize_authority_bundle(
                bundle,
                out_root,
                expected_owner_hash=owner_hash,
                expected_generation=1,
                expected_revision=rev,
                expected_bundle_seq=1,
                expected_subject_digest='sub_1',
                expected_decision_digest='dec_1',
            )
            self.assertTrue((mat_dir / 'scan.sqlite').is_file())
            self.assertEqual((mat_dir / 'scan.sqlite').stat().st_mode & 0o777, 0o600)

            # Tampered bytes fail closed BEFORE writing anything to disk
            tampered = AuthorityBundle(
                owner_hash=bundle.owner_hash,
                generation=bundle.generation,
                revision=bundle.revision,
                bundle_seq=bundle.bundle_seq,
                subject_digest=bundle.subject_digest,
                decision_digest=bundle.decision_digest,
                bundle_sha256=bundle.bundle_sha256,
                scan_db_bytes=bundle.scan_db_bytes + b'X',
                eligibility_db_bytes=bundle.eligibility_db_bytes,
                withdrawals_db_bytes=None,
            )
            bad_root = root / 'mat_bad'
            bad_root.mkdir(mode=0o700)
            with self.assertRaisesRegex(PermissionError, 'delivery-authority-bundle-corrupt'):
                verify_and_materialize_authority_bundle(
                    tampered,
                    bad_root,
                    expected_owner_hash=owner_hash,
                    expected_generation=1,
                    expected_revision=rev,
                    expected_bundle_seq=1,
                    expected_subject_digest='sub_1',
                    expected_decision_digest='dec_1',
                )
            self.assertFalse((bad_root / rev).exists())

            # Sequence mismatch fails closed
            with self.assertRaisesRegex(PermissionError, 'delivery-authority-bundle-mismatch'):
                verify_and_materialize_authority_bundle(
                    bundle,
                    bad_root,
                    expected_owner_hash=owner_hash,
                    expected_generation=1,
                    expected_revision=rev,
                    expected_bundle_seq=2,
                    expected_subject_digest='sub_1',
                    expected_decision_digest='dec_1',
                )

            # Invalid revision regex fails closed
            with self.assertRaisesRegex(PermissionError, 'invalid-delivery-revision'):
                verify_and_materialize_authority_bundle(
                    bundle,
                    bad_root,
                    expected_owner_hash=owner_hash,
                    expected_generation=1,
                    expected_revision='../escape',
                    expected_bundle_seq=1,
                    expected_subject_digest='sub_1',
                    expected_decision_digest='dec_1',
                )

            # Oversized bundle fails closed
            oversized_bytes = b'0' * (MAX_AUTHORITY_DB_BYTES + 1)
            oversized = AuthorityBundle(
                owner_hash=owner_hash,
                generation=1,
                revision=rev,
                bundle_seq=1,
                subject_digest='sub_1',
                decision_digest='dec_1',
                bundle_sha256=compute_authority_bundle_sha256(
                    owner_hash=owner_hash,
                    generation=1,
                    revision=rev,
                    bundle_seq=1,
                    subject_digest='sub_1',
                    decision_digest='dec_1',
                    scan_db_bytes=oversized_bytes,
                    eligibility_db_bytes=bundle.eligibility_db_bytes,
                    withdrawals_db_bytes=None,
                ),
                scan_db_bytes=oversized_bytes,
                eligibility_db_bytes=bundle.eligibility_db_bytes,
                withdrawals_db_bytes=None,
            )
            with self.assertRaisesRegex(PermissionError, 'delivery-authority-bundle-size-invalid'):
                verify_and_materialize_authority_bundle(
                    oversized,
                    bad_root,
                    expected_owner_hash=owner_hash,
                    expected_generation=1,
                    expected_revision=rev,
                    expected_bundle_seq=1,
                    expected_subject_digest='sub_1',
                    expected_decision_digest='dec_1',
                )


class RuntimePostgresWiringUnitTests(unittest.TestCase):
    def test_runtime_wires_pg_project_delivery_teardown_present_files_and_close(self) -> None:
        from veronica.adapters.platform_state_boundary import SqliteSharedPlatformStateStore
        from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        fake_proj = MagicMock()
        fake_proj.purge_session_bindings.return_value = 1
        fake_del = MagicMock()
        fake_del.erase_session.return_value = {'erased_owners': 1}
        fake_del.bind_task.return_value = ('{"headings": [], "columns": []}', None)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')
            plat_store = SqliteSharedPlatformStateStore(root / 'plat.sqlite')
            with (
                patch('veronica.tenant_runtime.PostgresProjectStore', return_value=fake_proj) as mock_proj_cls,
                patch('veronica.tenant_runtime.PostgresDeliveryStore', return_value=fake_del) as mock_del_cls,
            ):
                rt = MultiTenantPlatformRuntime(
                    root / 'rt',
                    sandbox_provider=sb,
                    agent_postgres_dsn='postgresql://veronica:pw@127.0.0.1:5432/veronica',
                    platform_state_store=plat_store,
                )
                try:
                    # 1) project_store instantiates PostgresProjectStore once
                    self.assertIs(rt.project_store, fake_proj)
                    self.assertIs(rt.project_store, fake_proj)
                    mock_proj_cls.assert_called_once_with('postgresql://veronica:pw@127.0.0.1:5432/veronica')

                    # 2) _delivery() reuses ONE runtime-owned PostgresDeliveryStore across calls
                    d1 = rt._delivery('acme', 'alice', 'acme', 'sess-1')
                    d2 = rt._delivery('acme', 'bob', 'acme', 'sess-1')
                    self.assertIs(d1._pg_store, fake_del)
                    self.assertIs(d2._pg_store, fake_del)
                    mock_del_cls.assert_called_once_with('postgresql://veronica:pw@127.0.0.1:5432/veronica')

                    # 3) present_files IS enabled in PG mode in _resolve_session_tools_and_executor
                    fake_eff = MagicMock(enforced=False, sandbox_enabled=True, default_sandbox_connection_id=None)
                    with (
                        patch.object(rt, '_require_session_for_sandbox', return_value=('acme', 'sess-1')),
                        patch.object(rt, '_effective_tenant_rbac', return_value=None),
                        patch.object(rt, '_resolve_effective_capability_policy', return_value=fake_eff),
                        patch.object(rt, '_get_sandbox_state_store', return_value=None),
                    ):
                        tools, _, _ = rt._resolve_session_tools_and_executor(
                            'acme',
                            'alice',
                            'acme',
                            'sess-1',
                            {'work_order_id': 'wo-1', 'enable_sandbox_tools': True},
                        )
                        tool_names = {t.name for t in tools}
                        self.assertIn('present_files', tool_names)
                        self.assertIn('artifact_lookup', tool_names)

                    # 4) Session teardown erases PG delivery store and purges project session bindings
                    with (
                        patch.object(rt, '_sandbox_provider', MagicMock(destroy_workspace=MagicMock(return_value={}))),
                    ):
                        rt._teardown_session_sandbox_best_effort('acme', 'sess-1')
                    fake_del.erase_session.assert_called_once_with('acme', 'sess-1')
                    fake_proj.purge_session_bindings.assert_called_once_with(tenant_id='acme', session_id='sess-1')
                finally:
                    rt.close()
                    plat_store.close()

                # 5) close() cleanly closes both PostgresProjectStore and PostgresDeliveryStore
                fake_proj.close.assert_called_once()
                fake_del.close.assert_called_once()
                self.assertIsNone(rt._project_store)
                self.assertIsNone(rt._delivery_store)

    def test_p1_conflicting_shared_delivery_dir_and_distinct_erasure_obligations(self) -> None:
        import os
        from veronica.adapters.platform_state_boundary import SqliteSharedPlatformStateStore
        from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        fake_proj = MagicMock()
        fake_proj.purge_session_bindings.side_effect = RuntimeError('pg-proj-down')
        fake_del = MagicMock()
        fake_del.erase_session.side_effect = RuntimeError('pg-del-down')

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')
            sb.destroy_workspace = MagicMock(return_value={})
            plat_store = SqliteSharedPlatformStateStore(root / 'plat.sqlite')
            with (
                patch('veronica.tenant_runtime.PostgresProjectStore', return_value=fake_proj),
                patch('veronica.tenant_runtime.PostgresDeliveryStore', return_value=fake_del),
            ):
                rt = MultiTenantPlatformRuntime(
                    root / 'rt',
                    sandbox_provider=sb,
                    agent_postgres_dsn='postgresql://veronica:pw@127.0.0.1:5432/veronica',
                    platform_state_store=plat_store,
                )
                try:
                    # P1 #5: VERONICA_SHARED_DELIVERY_DIR alongside PG DSN fails closed!
                    with patch.dict(os.environ, {'VERONICA_SHARED_DELIVERY_DIR': str(root / 'shared')}):
                        with self.assertRaisesRegex(PermissionError, 'conflicting-delivery-storage-config'):
                            rt._delivery('acme', 'alice', 'acme', 'sess-conflict')

                    # P1 #3: Distinct delivery_session & project_session_bindings deferred obligations
                    # even when preview erasure succeeds!
                    recorded_jobs: list = []
                    fake_comp = MagicMock()
                    fake_comp.erase_session.return_value = {
                        'tracked_leases': [],
                        'tracked_recording_ids': [],
                        'failed_disk_paths': [],
                    }
                    fake_comp.record_erasure_job.side_effect = lambda **kw: recorded_jobs.append(kw)
                    fake_prev = MagicMock()
                    fake_prev.erase_session_previews_internal.return_value = None
                    with (
                        patch.object(rt, '_get_computer_store', return_value=fake_comp),
                        patch.object(rt, '_preview_service', fake_prev),
                    ):
                        status = rt._teardown_session_sandbox_best_effort('acme', 'sess-err')
                    self.assertEqual(status, 'deferred_erasure_job')
                    self.assertEqual(len(recorded_jobs), 1)
                    kinds = {ref['kind'] for ref in recorded_jobs[0]['pending_refs']}
                    self.assertIn('delivery_session', kinds)
                    self.assertIn('project_session_bindings', kinds)
                    self.assertNotIn('preview_session', kinds)
                finally:
                    rt.close()
                    plat_store.close()


if __name__ == '__main__':
    unittest.main()
