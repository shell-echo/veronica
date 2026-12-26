"""Live two-process PostgreSQL multi-replica concurrency E2E suite for Wave 1B.

Activated when `VERONICA_TEST_POSTGRES_DSN` is set (and `asyncpg` is importable).
Uses `multiprocessing` (`spawn` start method) with synchronization barriers so TWO
INDEPENDENT OS PROCESSES with completely separate event loops and connection pools
race every critical multi-replica concurrency invariant.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import multiprocessing as mp
import os
from pathlib import Path
import shlex
import tempfile
import unittest
from uuid import uuid4

from veronica.adapters.postgres_delivery_store import PostgresDeliveryStore
from veronica.adapters.project_store import PostgresProjectStore, ProjectConflictError
from veronica.adapters.sandbox_file_worker import operate
from veronica.artifact_delivery import ArtifactDelivery

_TEST_DSN = os.environ.get('VERONICA_TEST_POSTGRES_DSN', '').strip()
_HAS_ASYNCPG = importlib.util.find_spec('asyncpg') is not None


def _sandbox_executor(sandbox_dir: str):
    sandbox = Path(sandbox_dir)

    def _exec(command: str, **kwargs):
        req = json.loads(base64.b64decode(shlex.split(command)[-1]))
        return {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, sandbox))}}}

    return _exec


# ---------------------------------------------------------------------------
# Top-level worker functions for `multiprocessing` spawn (independent OS procs)
# ---------------------------------------------------------------------------


def _worker_patch_cas(dsn: str, tenant: str, principal: str, project_id: str, new_name: str, barrier, queue) -> None:
    store = PostgresProjectStore(dsn)
    try:
        barrier.wait(timeout=15)
        try:
            rec = store.update_project(
                tenant_id=tenant,
                owner_principal_id=principal,
                project_id=project_id,
                expected_version=1,
                name=new_name,
            )
            queue.put(('ok', rec.version, rec.name))
        except ProjectConflictError as exc:
            queue.put(('conflict', str(exc)))
    finally:
        store.close()


def _worker_rebind_race(
    dsn: str,
    tenant: str,
    principal: str,
    target_project_id: str,
    session_id: str,
    barrier,
    queue,
) -> None:
    store = PostgresProjectStore(dsn)
    try:
        barrier.wait(timeout=15)
        rec = store.bind_session(
            tenant_id=tenant,
            owner_principal_id=principal,
            project_id=target_project_id,
            session_id=session_id,
        )
        queue.put(('ok', rec.project_id, rec.version, rec.session_ids))
    finally:
        store.close()


def _worker_purge_session_bindings(dsn: str, tenant: str, session_id: str, barrier, queue) -> None:
    store = PostgresProjectStore(dsn)
    try:
        barrier.wait(timeout=15)
        purged = store.purge_session_bindings(tenant_id=tenant, session_id=session_id)
        queue.put(('purge', purged))
    finally:
        store.close()


def _worker_bind_erased_session(dsn: str, tenant: str, principal: str, project_id: str, session_id: str, barrier, queue) -> None:
    store = PostgresProjectStore(dsn)
    try:
        barrier.wait(timeout=15)
        try:
            rec = store.bind_session(
                tenant_id=tenant,
                owner_principal_id=principal,
                project_id=project_id,
                session_id=session_id,
            )
            queue.put(('bind_ok', rec.version))
        except ProjectConflictError as exc:
            queue.put(('bind_conflict', str(exc)))
    finally:
        store.close()


def _worker_delete_project(dsn: str, tenant: str, principal: str, project_id: str, barrier, queue) -> None:
    store = PostgresProjectStore(dsn)
    try:
        barrier.wait(timeout=15)
        deleted = store.delete_project(
            tenant_id=tenant,
            owner_principal_id=principal,
            project_id=project_id,
            expected_version=1,
        )
        queue.put(('delete', deleted))
    finally:
        store.close()


def _worker_recreate_project(dsn: str, tenant: str, principal: str, project_id: str, barrier, queue) -> None:
    store = PostgresProjectStore(dsn)
    try:
        barrier.wait(timeout=15)
        try:
            rec = store.create_project(
                tenant_id=tenant,
                owner_principal_id=principal,
                project_id=project_id,
                name='Recreated',
            )
            queue.put(('create_ok', rec.version))
        except ProjectConflictError as exc:
            queue.put(('create_conflict', str(exc)))
    finally:
        store.close()


def _worker_publish_race(
    dsn: str,
    root_dir: str,
    sandbox_dir: str,
    owner: tuple[str, str, str],
    rel_path: str,
    idem_key: str,
    now_ts: int,
    barrier,
    queue,
) -> None:
    pg = PostgresDeliveryStore(dsn)
    try:
        delivery = ArtifactDelivery(
            Path(root_dir),
            owner,
            lambda: True,
            clock=lambda: now_ts,
            pg_store=pg,
        )
        barrier.wait(timeout=15)
        try:
            row = delivery.publish(rel_path, _sandbox_executor(sandbox_dir), key=idem_key)
            queue.put(('ok', row))
        except Exception as exc:
            queue.put(('err', type(exc).__name__, str(exc)))
    finally:
        pg.close()


def _worker_cross_replica_reader(
    dsn: str,
    root_dir: str,
    owner: tuple[str, str, str],
    revision_id: str,
    asset_id: str,
    now_ts: int,
    queue,
) -> None:
    pg = PostgresDeliveryStore(dsn)
    try:
        delivery = ArtifactDelivery(
            Path(root_dir),
            owner,
            lambda: True,
            clock=lambda: now_ts,
            pg_store=pg,
        )
        meta, main_bytes = delivery.resolve(revision_id, content=True)
        asset_meta, asset_bytes = delivery.resolve(revision_id, content=True, asset_id=asset_id)
        queue.put((
            'ok',
            meta['revision_id'],
            meta['alias'],
            hashlib.sha256(main_bytes).hexdigest(),
            len(main_bytes),
            asset_meta['asset_id'],
            hashlib.sha256(asset_bytes).hexdigest(),
        ))
    finally:
        pg.close()


def _worker_recover_pending_withdrawal(
    dsn: str,
    root_dir: str,
    owner: tuple[str, str, str],
    revision_id: str,
    now_ts: int,
    queue,
) -> None:
    pg = PostgresDeliveryStore(dsn)
    try:
        delivery = ArtifactDelivery(
            Path(root_dir),
            owner,
            lambda: True,
            clock=lambda: now_ts,
            pg_store=pg,
        )
        blocked = False
        try:
            delivery.resolve(revision_id, content=True)
        except PermissionError as exc:
            blocked = str(exc) == 'delivery-ineligible'
        meta = delivery.resolve(revision_id)
        queue.put(('ok', blocked, meta['status'], meta['reason']))
    finally:
        pg.close()


def _worker_inflight_publish_vs_erase(
    dsn: str,
    root_dir: str,
    sandbox_dir: str,
    owner: tuple[str, str, str],
    rel_path: str,
    now_ts: int,
    captured_event,
    erased_event,
    queue,
) -> None:
    pg = PostgresDeliveryStore(dsn)
    try:
        real_exec = _sandbox_executor(sandbox_dir)

        def _slow_exec(command: str, **kwargs):
            # Signal main process that capture_active_generation() already succeeded with gen=1,
            # then pause until erase_session() completes in the other process!
            captured_event.set()
            erased_event.wait(timeout=15)
            return real_exec(command, **kwargs)

        delivery = ArtifactDelivery(
            Path(root_dir),
            owner,
            lambda: True,
            clock=lambda: now_ts,
            pg_store=pg,
        )
        try:
            row = delivery.publish(rel_path, _slow_exec, key='late-inflight')
            queue.put(('unexpected_ok', row))
        except PermissionError as exc:
            queue.put(('rejected', str(exc)))
    finally:
        pg.close()


@unittest.skipUnless(bool(_TEST_DSN) and _HAS_ASYNCPG, 'Set VERONICA_TEST_POSTGRES_DSN with asyncpg installed')
class LivePostgresMultiReplicaConcurrencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._ctx = mp.get_context('spawn')
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.sandbox = self.root / 'sandbox'
        (self.sandbox / 'outputs').mkdir(parents=True)
        self.tenant = f't_{uuid4().hex[:10]}'
        self.proj_store = PostgresProjectStore(_TEST_DSN)
        self.del_store = PostgresDeliveryStore(_TEST_DSN)

    def tearDown(self) -> None:
        self.proj_store.close()
        self.del_store.close()
        self._tmp.cleanup()

    def test_01_two_processes_racing_same_expected_version_patch(self) -> None:
        p = self.proj_store.create_project(
            tenant_id=self.tenant,
            owner_principal_id='alice',
            name='Initial',
        )
        barrier = self._ctx.Barrier(2)
        q = self._ctx.Queue()
        p1 = self._ctx.Process(
            target=_worker_patch_cas,
            args=(_TEST_DSN, self.tenant, 'alice', p.project_id, 'Winner-A', barrier, q),
        )
        p2 = self._ctx.Process(
            target=_worker_patch_cas,
            args=(_TEST_DSN, self.tenant, 'alice', p.project_id, 'Winner-B', barrier, q),
        )
        p1.start()
        p2.start()
        p1.join(timeout=30)
        p2.join(timeout=30)
        self.assertEqual(p1.exitcode, 0)
        self.assertEqual(p2.exitcode, 0)

        results = [q.get(timeout=5), q.get(timeout=5)]
        wins = [r for r in results if r[0] == 'ok']
        conflicts = [r for r in results if r[0] == 'conflict']
        self.assertEqual(len(wins), 1, results)
        self.assertEqual(len(conflicts), 1, results)
        self.assertEqual(wins[0][1], 2)

        final = self.proj_store.get_project(tenant_id=self.tenant, owner_principal_id='alice', project_id=p.project_id)
        assert final is not None
        self.assertEqual(final.version, 2)
        self.assertEqual(final.name, wins[0][2])

    def test_02_two_processes_racing_session_rebind_unique_and_dual_version_bump(self) -> None:
        pa = self.proj_store.create_project(tenant_id=self.tenant, owner_principal_id='alice', name='ProjA')
        pb = self.proj_store.create_project(tenant_id=self.tenant, owner_principal_id='alice', name='ProjB')
        # Start with session bound to neither; both processes race to bind `sess-race` to A vs B!
        barrier = self._ctx.Barrier(2)
        q = self._ctx.Queue()
        p1 = self._ctx.Process(
            target=_worker_rebind_race,
            args=(_TEST_DSN, self.tenant, 'alice', pa.project_id, 'sess-race', barrier, q),
        )
        p2 = self._ctx.Process(
            target=_worker_rebind_race,
            args=(_TEST_DSN, self.tenant, 'alice', pb.project_id, 'sess-race', barrier, q),
        )
        p1.start()
        p2.start()
        p1.join(timeout=30)
        p2.join(timeout=30)
        self.assertEqual(p1.exitcode, 0)
        self.assertEqual(p2.exitcode, 0)

        final_a = self.proj_store.get_project(tenant_id=self.tenant, owner_principal_id='alice', project_id=pa.project_id)
        final_b = self.proj_store.get_project(tenant_id=self.tenant, owner_principal_id='alice', project_id=pb.project_id)
        assert final_a is not None and final_b is not None

        # Exactly ONE project owns `sess-race` (unique binding); first-binder gets bumped twice (1->2->3)
        # and second-binder gets bumped once (1->2), so sorted versions MUST be [2, 3]!
        all_bindings = list(final_a.session_ids) + list(final_b.session_ids)
        self.assertEqual(all_bindings, ['sess-race'])
        self.assertEqual(sorted([final_a.version, final_b.version]), [2, 3])

    def test_03_concurrent_delete_and_recreate_same_project_id_tombstone_blocks_aba(self) -> None:
        proj_id = f'proj_aba_{uuid4().hex[:8]}'
        self.proj_store.create_project(
            tenant_id=self.tenant,
            owner_principal_id='alice',
            project_id=proj_id,
            name='Original',
        )
        barrier = self._ctx.Barrier(2)
        q = self._ctx.Queue()
        p_del = self._ctx.Process(
            target=_worker_delete_project,
            args=(_TEST_DSN, self.tenant, 'alice', proj_id, barrier, q),
        )
        p_rec = self._ctx.Process(
            target=_worker_recreate_project,
            args=(_TEST_DSN, self.tenant, 'alice', proj_id, barrier, q),
        )
        p_del.start()
        p_rec.start()
        p_del.join(timeout=30)
        p_rec.join(timeout=30)
        self.assertEqual(p_del.exitcode, 0)
        self.assertEqual(p_rec.exitcode, 0)

        results = dict([q.get(timeout=5), q.get(timeout=5)])
        self.assertEqual(results['delete'], True)
        self.assertIn('create_conflict', results)
        self.assertIn(results['create_conflict'], ('project-already-exists', 'project-id-tombstoned'))

        # Regardless of race order, project is now deleted and permanently tombstoned!
        self.assertIsNone(self.proj_store.get_project(tenant_id=self.tenant, owner_principal_id='alice', project_id=proj_id))
        with self.assertRaisesRegex(ProjectConflictError, 'project-id-tombstoned'):
            self.proj_store.create_project(
                tenant_id=self.tenant,
                owner_principal_id='alice',
                project_id=proj_id,
                name='ABA-Retry',
            )

    def test_04_two_processes_racing_same_idempotency_key_publish_and_conflict(self) -> None:
        data = ('# Report\n' + 'Data line 1234567890\n' * 15000).encode('utf-8')
        (self.sandbox / 'outputs/report.md').write_bytes(data)
        owner = (self.tenant, 'alice', 'sess-idem')
        now_ts = 1800000000

        barrier = self._ctx.Barrier(2)
        q = self._ctx.Queue()
        p1 = self._ctx.Process(
            target=_worker_publish_race,
            args=(_TEST_DSN, str(self.root / 'r1'), str(self.sandbox), owner, '/mnt/user-data/outputs/report.md', 'same-key', now_ts, barrier, q),
        )
        p2 = self._ctx.Process(
            target=_worker_publish_race,
            args=(_TEST_DSN, str(self.root / 'r2'), str(self.sandbox), owner, '/mnt/user-data/outputs/report.md', 'same-key', now_ts, barrier, q),
        )
        p1.start()
        p2.start()
        p1.join(timeout=30)
        p2.join(timeout=30)
        self.assertEqual(p1.exitcode, 0)
        self.assertEqual(p2.exitcode, 0)

        res1 = q.get(timeout=5)
        res2 = q.get(timeout=5)
        self.assertEqual(res1[0], 'ok', res1)
        self.assertEqual(res2[0], 'ok', res2)
        self.assertEqual(res1[1]['revision_id'], res2[1]['revision_id'])
        self.assertEqual(res1[1]['alias'], 'a1')
        self.assertEqual(res2[1]['alias'], 'a1')
        self.assertEqual(len(self.del_store.fetch_catalog_rows(owner)), 1)

        # Conflicting payload with same idempotency key raises ValueError('delivery-idempotency-conflict')
        (self.sandbox / 'outputs/report.md').write_bytes(b'# Modified Report\nchanged')
        delivery = ArtifactDelivery(self.root / 'r3', owner, lambda: True, clock=lambda: now_ts, pg_store=self.del_store)
        with self.assertRaisesRegex(ValueError, 'delivery-idempotency-conflict'):
            delivery.publish('/mnt/user-data/outputs/report.md', _sandbox_executor(str(self.sandbox)), key='same-key')

    def test_05_cross_replica_publish_read_withdrawal_crash_recovery_and_deleted_purge(self) -> None:
        # >300 KiB HTML (> 256 KiB chunk boundary -> 2+ chunks!) plus nested CSS asset
        big_html = ('<link rel="stylesheet" href="theme.css"><h1>Title</h1><p>' + 'X' * 310000 + '</p>').encode('utf-8')
        css_bytes = b'body { color: #111; }'
        (self.sandbox / 'outputs/index.html').write_bytes(big_html)
        (self.sandbox / 'outputs/theme.css').write_bytes(css_bytes)
        owner = (self.tenant, 'alice', 'sess-xrep')
        now_ts = 1800000000

        # Proc 1 (main process) publishes
        d1 = ArtifactDelivery(self.root / 'proc1', owner, lambda: True, clock=lambda: now_ts, pg_store=self.del_store)
        pub = d1.publish('/mnt/user-data/outputs/index.html', _sandbox_executor(str(self.sandbox)), key='html-v1')
        self.assertEqual(pub['status'], 'available')
        rev_id = pub['revision_id']
        asset_id = pub['assets'][0]['asset_id']

        # Proc 2 (independent OS process) resolves and reads multi-chunk main blob + asset blob
        q = self._ctx.Queue()
        p_read = self._ctx.Process(
            target=_worker_cross_replica_reader,
            args=(_TEST_DSN, str(self.root / 'proc2'), owner, rev_id, asset_id, now_ts, q),
        )
        p_read.start()
        p_read.join(timeout=30)
        self.assertEqual(p_read.exitcode, 0)
        read_res = q.get(timeout=5)
        self.assertEqual(read_res[0], 'ok')
        self.assertEqual(read_res[1], rev_id)
        self.assertEqual(read_res[2], 'a1')
        self.assertEqual(read_res[3], hashlib.sha256(big_html).hexdigest())
        self.assertEqual(read_res[4], len(big_html))
        self.assertEqual(read_res[5], asset_id)
        self.assertEqual(read_res[6], hashlib.sha256(css_bytes).hexdigest())

        # Simulate crash right after Phase 1 (`mark_withdrawal_pending('revoked')`) before Phase 3 commit!
        cat_pending = self.del_store.mark_withdrawal_pending(owner, rev_id, 'revoked')
        self.assertEqual(cat_pending.withdrawal_pending_reason, 'revoked')

        # Proc 2 sees `withdrawal_pending_reason`, immediately blocks content, and recovers idempotently!
        q2 = self._ctx.Queue()
        p_rec = self._ctx.Process(
            target=_worker_recover_pending_withdrawal,
            args=(_TEST_DSN, str(self.root / 'proc2b'), owner, rev_id, now_ts, q2),
        )
        p_rec.start()
        p_rec.join(timeout=30)
        self.assertEqual(p_rec.exitcode, 0)
        rec_res = q2.get(timeout=5)
        self.assertEqual(rec_res, ('ok', True, 'revoked', 'revoked'))

        # Verify bundle_seq advanced monotonically to 2 and pending reason cleared
        fetched = self.del_store.fetch_revision_with_bundle(owner, rev_id)
        assert fetched is not None
        cat_after, bundle_after = fetched
        self.assertIsNone(cat_after.withdrawal_pending_reason)
        self.assertEqual(cat_after.authority_bundle_seq, 2)
        assert bundle_after is not None
        self.assertEqual(bundle_after.bundle_seq, 2)

        # Transition revoked -> deleted (irreversible!) and verify blobs are purged from PG
        del_meta = d1.resolve(rev_id, withdraw='deleted')
        self.assertEqual(del_meta['reason'], 'deleted')
        self.assertEqual(del_meta['status'], 'revoked')
        # Attempting to downgrade deleted -> revoked does NOT change reason
        still_del = d1.resolve(rev_id, withdraw='revoked')
        self.assertEqual(still_del['reason'], 'deleted')
        # Blobs are gone from PG
        with self.assertRaisesRegex(PermissionError, 'delivery-unavailable|delivery-ineligible'):
            self.del_store.read_blob(owner, rev_id, len(big_html), hashlib.sha256(big_html).hexdigest())
        with self.assertRaisesRegex(PermissionError, 'delivery-unavailable|delivery-ineligible'):
            self.del_store.read_blob(owner, asset_id, len(css_bytes), hashlib.sha256(css_bytes).hexdigest())

    def test_06_cross_owner_erase_session_wipes_all_owners_and_rejects_late_inflight_publish(self) -> None:
        (self.sandbox / 'outputs/note.txt').write_text('Multi-owner private note')
        session_id = 'sess-erase-multi'
        owner_a = (self.tenant, 'alice', session_id)
        owner_b = (self.tenant, 'bob', session_id)
        now_ts = 1800000000

        da = ArtifactDelivery(self.root / 'oa', owner_a, lambda: True, clock=lambda: now_ts, pg_store=self.del_store)
        db = ArtifactDelivery(self.root / 'ob', owner_b, lambda: True, clock=lambda: now_ts, pg_store=self.del_store)
        pub_a = da.publish('/mnt/user-data/outputs/note.txt', _sandbox_executor(str(self.sandbox)), key='ka')
        pub_b = db.publish('/mnt/user-data/outputs/note.txt', _sandbox_executor(str(self.sandbox)), key='kb')

        # Start Proc 2 doing a slow in-flight publish for Owner B that captures generation=1 BEFORE erase!
        captured_ev = self._ctx.Event()
        erased_ev = self._ctx.Event()
        q = self._ctx.Queue()
        p_late = self._ctx.Process(
            target=_worker_inflight_publish_vs_erase,
            args=(
                _TEST_DSN,
                str(self.root / 'late'),
                str(self.sandbox),
                owner_b,
                '/mnt/user-data/outputs/note.txt',
                now_ts,
                captured_ev,
                erased_ev,
                q,
            ),
        )
        p_late.start()
        self.assertTrue(captured_ev.wait(timeout=15), 'in-flight worker did not capture generation')

        # Erase session across ALL owners!
        erase_res = self.del_store.erase_session(self.tenant, session_id)
        self.assertEqual(erase_res['erasure_state'], 'erased')
        self.assertEqual(erase_res['generation'], 2)
        self.assertEqual(erase_res['erased_owners'], 2)

        # Unblock Proc 2 so its late commit attempts to write with captured generation=1
        erased_ev.set()
        p_late.join(timeout=30)
        self.assertEqual(p_late.exitcode, 0)
        late_res = q.get(timeout=5)
        self.assertEqual(late_res[0], 'rejected', late_res)
        self.assertEqual(late_res[1], 'delivery-session-erased')

        # Both Owner A and Owner B deliveries are completely gone and cannot be read
        self.assertEqual(self.del_store.fetch_catalog_rows(owner_a), [])
        self.assertEqual(self.del_store.fetch_catalog_rows(owner_b), [])
        with self.assertRaises(KeyError):
            da.resolve(pub_a['revision_id'], content=True)
        with self.assertRaises(KeyError):
            db.resolve(pub_b['revision_id'], content=True)

    def test_07_two_runtimes_full_stack_projects_delivery_task_rules_and_teardown(self) -> None:
        from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
        from veronica.artifact_acceptance import AcceptanceRules
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        (self.sandbox / 'outputs/brief.md').write_text('# Summary\nLive PG 18 multi-replica verification.\n')
        sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')
        sb.exec_in_workspace = lambda ws, command, **kw: _sandbox_executor(str(self.sandbox))(command, **kw)
        sb.destroy_workspace = lambda ws: {}

        rt1 = MultiTenantPlatformRuntime(self.root / 'rt1', sandbox_provider=sb, agent_postgres_dsn=_TEST_DSN)
        rt2 = MultiTenantPlatformRuntime(self.root / 'rt2', sandbox_provider=sb, agent_postgres_dsn=_TEST_DSN)
        try:
            # Provision grant + session on Replica 1
            rt1.issue_agent_grant(
                self.tenant, 'alice', self.tenant,
                {'grant_id': 'g-live', 'principal_id': 'alice', 'allowed_models': ['m'], 'budget_token_limit': 100000},
            )
            sess = rt1.create_agent_session(
                self.tenant, 'alice', self.tenant,
                {'session_id': 'sess-live-rt', 'grant_id': 'g-live'},
            )
            sid = sess['session_id']

            # Create project & bind session on Replica 1 -> visible on Replica 2
            proj = rt1.project_store.create_project(
                tenant_id=self.tenant,
                owner_principal_id='alice',
                name='Multi-Replica Space',
            )
            rt1.project_store.bind_session(
                tenant_id=self.tenant,
                owner_principal_id='alice',
                project_id=proj.project_id,
                session_id=sid,
            )
            seen_on_r2 = rt2.project_store.get_project(
                tenant_id=self.tenant,
                owner_principal_id='alice',
                project_id=proj.project_id,
            )
            assert seen_on_r2 is not None
            self.assertEqual(seen_on_r2.session_ids, (sid,))

            # Immutable server task rules on Replica 1 cannot be relaxed on Replica 2
            d1 = rt1._delivery(self.tenant, 'alice', self.tenant, sid)
            d1.bind_task('wo-strict', AcceptanceRules(headings=('Summary',)))
            d2 = rt2._delivery(self.tenant, 'alice', self.tenant, sid)
            d2.bind_task('wo-strict', AcceptanceRules())
            self.assertEqual(d2.rules.headings, ('Summary',))

            # Publish on Replica 1 -> resolve + read content on Replica 2
            pub = d1.publish(
                '/mnt/user-data/outputs/brief.md',
                _sandbox_executor(str(self.sandbox)),
                key='brief-1',
                turn_id='t1',
                call_id='c1',
            )
            meta2, raw2 = d2.resolve(pub['revision_id'], content=True)
            self.assertEqual(meta2['revision_id'], pub['revision_id'])
            self.assertIn(b'Live PG 18 multi-replica verification.', raw2)

            # Bind catalog via active tool message on Replica 2 -> visible on Replica 1
            msgs = [{'role': 'tool', 'entry_id': 'e-1', 'turn_id': 't1', 'tool_call_id': 'c1'}]
            cat2 = d2.catalog(msgs)
            self.assertEqual(len(cat2), 1)
            self.assertEqual(cat2[0]['entry_id'], 'e-1')

            # Verify present_files tool is wired in PG mode
            tools, _, _ = rt2._resolve_session_tools_and_executor(
                self.tenant, 'alice', self.tenant, sid,
                {'work_order_id': 'wo-strict', 'enable_sandbox_tools': True},
            )
            self.assertIn('present_files', {t.name for t in tools})

            # Session teardown on Replica 1 wipes PG delivery state AND purges project session bindings on Replica 2!
            rt1._teardown_session_sandbox_best_effort(self.tenant, sid)
            proj_after = rt2.project_store.get_project(
                tenant_id=self.tenant,
                owner_principal_id='alice',
                project_id=proj.project_id,
            )
            assert proj_after is not None
            self.assertEqual(proj_after.session_ids, ())
            self.assertEqual(proj_after.version, 3)
            with self.assertRaises(KeyError):
                d2.resolve(pub['revision_id'], content=True)
        finally:
            rt1.close()
            rt2.close()

    def test_08_stale_revocation_cannot_clear_concurrent_deleted_intent(self) -> None:
        from veronica.adapters.postgres_delivery_store import (
            capture_authority_bundle,
            compute_owner_hash,
            verify_and_materialize_authority_bundle,
        )
        from veronica.artifact_authority import ArtifactAuthority

        data = b'Sensitive content requiring irreversible deletion.'
        (self.sandbox / 'outputs/secret.txt').write_bytes(data)
        owner = (self.tenant, 'alice', 'sess-del-prio')
        now_ts = 1800000000
        d = ArtifactDelivery(self.root / 'delp', owner, lambda: True, clock=lambda: now_ts, pg_store=self.del_store)
        pub = d.publish('/mnt/user-data/outputs/secret.txt', _sandbox_executor(str(self.sandbox)), key='k-del')
        rev_id = pub['revision_id']

        # Replica A marks pending 'revoked' (withdrawal_intent_seq=1) and prepares revoked authority bundle
        cat_rev = self.del_store.mark_withdrawal_pending(owner, rev_id, 'revoked')
        self.assertEqual(cat_rev.withdrawal_pending_reason, 'revoked')
        self.assertEqual(cat_rev.withdrawal_intent_seq, 1)
        fetched = self.del_store.fetch_revision_with_bundle(owner, rev_id)
        assert fetched is not None and fetched[1] is not None
        cat_snap, bundle_snap = fetched
        row_rev = json.loads(cat_snap.document)
        owner_hash = compute_owner_hash(owner)
        with tempfile.TemporaryDirectory() as tmp_auth:
            os.chmod(tmp_auth, 0o700)
            rev_dir = verify_and_materialize_authority_bundle(
                bundle_snap,
                Path(tmp_auth),
                expected_owner_hash=owner_hash,
                expected_generation=cat_snap.generation,
                expected_revision=rev_id,
                expected_bundle_seq=cat_snap.authority_bundle_seq,
                expected_subject_digest=row_rev['subject'],
                expected_decision_digest=row_rev['decision']['digest'],
            )
            auth = ArtifactAuthority(Path(tmp_auth), owner, row_rev, now_ts, create=False)
            with auth.trust.frame_scope():
                scan = auth.current(require_eligible=True)
                auth.decide(scan, 'revoked')
                row_rev['status'] = 'revoked'
            stale_rev_bundle = capture_authority_bundle(
                rev_dir,
                owner_hash=owner_hash,
                generation=cat_snap.generation,
                revision=rev_id,
                bundle_seq=bundle_snap.bundle_seq + 1,
                subject_digest=row_rev['subject'],
                decision_digest=row_rev['decision']['digest'],
            )

        # Concurrently, Replica B persists a higher-priority 'deleted' intent (intent_seq=2)!
        cat_del = self.del_store.mark_withdrawal_pending(owner, rev_id, 'deleted')
        self.assertEqual(cat_del.withdrawal_pending_reason, 'deleted')
        self.assertEqual(cat_del.withdrawal_intent_seq, 2)

        # Lower-priority mark_withdrawal_pending('revoked') MUST NOT downgrade 'deleted'
        cat_still_del = self.del_store.mark_withdrawal_pending(owner, rev_id, 'revoked')
        self.assertEqual(cat_still_del.withdrawal_pending_reason, 'deleted')

        # Replica A's stale 'revoked' commit MUST fail CAS and leave 'deleted' intent intact!
        committed = self.del_store.commit_withdrawal_and_bundle(
            owner=owner,
            revision=rev_id,
            expected_bundle_seq=bundle_snap.bundle_seq,
            expected_withdrawal_pending_reason='revoked',
            expected_withdrawal_intent_seq=1,
            new_row=row_rev,
            new_bundle=stale_rev_bundle,
            purge_blob_ids=(),
        )
        self.assertFalse(committed)
        after_stale = self.del_store.fetch_revision_with_bundle(owner, rev_id)
        assert after_stale is not None
        self.assertEqual(after_stale[0].withdrawal_pending_reason, 'deleted')
        self.assertEqual(after_stale[0].withdrawal_intent_seq, 2)

        # Subsequent resolve recovers the 'deleted' intent and permanently purges blobs!
        final_meta = d.resolve(rev_id)
        self.assertEqual(final_meta['reason'], 'deleted')
        self.assertEqual(final_meta['status'], 'revoked')
        with self.assertRaisesRegex(PermissionError, 'delivery-unavailable|delivery-ineligible'):
            self.del_store.read_blob(owner, rev_id, len(data), hashlib.sha256(data).hexdigest())

    def test_09_concurrent_purge_session_bindings_vs_bind_session_tombstone_prevents_resurrection(self) -> None:
        p = self.proj_store.create_project(tenant_id=self.tenant, owner_principal_id='alice', name='TeardownRace')
        sid = f'sess-race-{uuid4().hex[:8]}'
        barrier = self._ctx.Barrier(2)
        q = self._ctx.Queue()
        p_purge = self._ctx.Process(
            target=_worker_purge_session_bindings,
            args=(_TEST_DSN, self.tenant, sid, barrier, q),
        )
        p_bind = self._ctx.Process(
            target=_worker_bind_erased_session,
            args=(_TEST_DSN, self.tenant, 'alice', p.project_id, sid, barrier, q),
        )
        p_purge.start()
        p_bind.start()
        p_purge.join(timeout=30)
        p_bind.join(timeout=30)
        self.assertEqual(p_purge.exitcode, 0)
        self.assertEqual(p_bind.exitcode, 0)

        results = dict([q.get(timeout=5), q.get(timeout=5)])
        self.assertIn('purge', results)
        # Either bind ran first and purge wiped it (purge==1), or purge ran first and tombstone rejected bind!
        if 'bind_ok' in results:
            self.assertEqual(results['purge'], 1)
        else:
            self.assertEqual(results['bind_conflict'], 'project-session-erased')

        # In EVERY interleaving, final state MUST have zero bindings and late bind MUST fail closed!
        final_p = self.proj_store.get_project(tenant_id=self.tenant, owner_principal_id='alice', project_id=p.project_id)
        assert final_p is not None
        self.assertEqual(final_p.session_ids, ())
        with self.assertRaisesRegex(ProjectConflictError, 'project-session-erased'):
            self.proj_store.bind_session(
                tenant_id=self.tenant,
                owner_principal_id='alice',
                project_id=p.project_id,
                session_id=sid,
            )

    def test_10_two_processes_concurrent_distinct_publishes_cas_ordinal_retry(self) -> None:
        (self.sandbox / 'outputs/doc1.txt').write_text('Document One content')
        (self.sandbox / 'outputs/doc2.txt').write_text('Document Two content')
        owner = (self.tenant, 'alice', 'sess-cas-ord')
        now_ts = 1800000000

        barrier = self._ctx.Barrier(2)
        q = self._ctx.Queue()
        p1 = self._ctx.Process(
            target=_worker_publish_race,
            args=(_TEST_DSN, str(self.root / 'c1'), str(self.sandbox), owner, '/mnt/user-data/outputs/doc1.txt', 'key-1', now_ts, barrier, q),
        )
        p2 = self._ctx.Process(
            target=_worker_publish_race,
            args=(_TEST_DSN, str(self.root / 'c2'), str(self.sandbox), owner, '/mnt/user-data/outputs/doc2.txt', 'key-2', now_ts, barrier, q),
        )
        p1.start()
        p2.start()
        p1.join(timeout=30)
        p2.join(timeout=30)
        self.assertEqual(p1.exitcode, 0)
        self.assertEqual(p2.exitcode, 0)

        r1 = q.get(timeout=5)
        r2 = q.get(timeout=5)
        self.assertEqual(r1[0], 'ok', r1)
        self.assertEqual(r2[0], 'ok', r2)
        self.assertEqual(sorted([r1[1]['alias'], r2[1]['alias']]), ['a1', 'a2'])
        self.assertNotEqual(r1[1]['revision_id'], r2[1]['revision_id'])


if __name__ == '__main__':
    unittest.main()
