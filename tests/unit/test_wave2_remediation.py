"""Wave 2 remediation regression test suite (P1-01..P1-13).

Covers:
- P1-01: Unified shutdown/drain (`RuntimeLifecycleManager`), non-throwing idempotent close,
  child store closing outside `_registry_lock` (including `_sandbox_state_store`), `_owns_*`
  ownership preservation, and background thread leasing before `start()`.
- P1-02 / P1-03 / P1-04 / P1-05: Consolidated `postgres_runtime.py` shared loop, profile-isolated
  pools, global `statement_timeout`/`lock_timeout`, mid-tx timeout rollback/terminate cleanup,
  `PostgresCommitOutcomeUnknownError` on COMMIT timeout, lock-free `PostgresControlPlaneStore` reads,
  and `PostgresSandboxStateStore` concurrent CAS + init failure cleanup.
- P1-10: `InMemoryNonceStore` min-heap expiry cleanup & fail-closed `NonceStoreCapacityError`.
- P1-11: Preview Worker pre-auth receive byte budget, inline `_heavy_sem`, `fstat()` bounded
  output reads, and trusted-absolute-path stdlib Python exec-wrapper (macOS & Linux).
- P1-12: Share real yielded-byte accounting (no post-revoke late writes), passcode lockout
  cooldown reset + per-visitor/global throttling, and revoke/fallback plaintext & log scrubbing.
- P1-07: Unforgeable verified Sig v2 context from ASGI boundary for Ed25519-only visitor IP audit.
- P1-13: Controlled `text` variant with hidden-slide & speaker-notes filtering, `thumb+text`
  ambiguity rejection, and oversized Office external share / honest `render=False`.
"""

from __future__ import annotations

import asyncio
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import zipfile

from veronica.adapters.control_plane_boundary import PostgresControlPlaneStore
from veronica.adapters.ed25519_boundary import Ed25519SignatureAdapter, sign_ed25519_request
from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.postgres_runtime import (
    PostgresCommitOutcomeUnknownError,
    build_pg_server_settings,
    get_postgres_runtime_loop,
)
from veronica.adapters.preview_postgres_store import PostgresPreviewConnection
from veronica.adapters.sandbox_state_store import (
    PostgresSandboxStateStore,
    SandboxStateConflictError,
    SqliteSandboxStateStore,
)
from veronica.adapters.signature_boundary import InMemoryNonceStore, NonceStoreCapacityError
from veronica.preview_http_router import dispatch_public_share_http_request
from veronica.preview_service import PreviewForbiddenError, PreviewNotFoundError, PreviewService
from veronica.preview_share_service import (
    PreviewShareService,
    SharePasscodeRequiredError,
    ShareRateLimitedError,
)
from veronica.preview_worker_service import (
    IsolatedLocalConversionWorker,
    _PreAuthReceiveBudget,
    _read_bounded_output_file,
    create_preview_worker_server,
    run_isolated_command,
)
from veronica.runtime_lifecycle import RuntimeLifecycleManager
from veronica.tenant_runtime import MultiTenantPlatformRuntime


def _make_minimal_pptx_with_hidden_and_notes() -> bytes:
    """Build a valid minimal PPTX with 3 slides (slide 2 hidden) and speaker notes on slide 1."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/slides/slide2.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/slides/slide3.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/notesSlides/notesSlide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'ppt/presentation.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<p:sldIdLst>'
            '<p:sldId id="256" r:id="rId1"/>'
            '<p:sldId id="257" r:id="rId2"/>'
            '<p:sldId id="258" r:id="rId3"/>'
            '</p:sldIdLst></p:presentation>',
        )
        zf.writestr(
            'ppt/_rels/presentation.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide3.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'ppt/slides/slide1.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>VISIBLE SLIDE ONE</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld>'
            '</p:sld>',
        )
        zf.writestr(
            'ppt/slides/_rels/slide1.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rIdN1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'ppt/notesSlides/notesSlide1.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>SECRET SPEAKER NOTE DO NOT LEAK</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld>'
            '</p:notes>',
        )
        zf.writestr(
            'ppt/slides/slide2.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld show="0" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>SECRET HIDDEN SLIDE TWO</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld>'
            '</p:sld>',
        )
        zf.writestr(
            'ppt/slides/slide3.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>VISIBLE SLIDE THREE</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld>'
            '</p:sld>',
        )
    return buf.getvalue()


class TestP101RuntimeLifecycleManager(unittest.TestCase):
    def test_drain_timeout_preserves_child_stores_and_closes_outside_registry_lock(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td))
            sbx_store = rt._get_sandbox_state_store(create=True)
            self.assertIsNotNone(sbx_store)
            prev_svc = rt.preview_service
            self.assertIsNotNone(prev_svc)

            events: list[str] = []
            sbx_orig_close = sbx_store.close  # type: ignore[union-attr]
            prev_orig_close = prev_svc.close

            def _spy_sbx_close() -> None:
                # Must be called OUTSIDE `_registry_lock` and BEFORE state becomes CLOSED
                lock_free = rt._registry_lock.acquire(blocking=False)
                if lock_free:
                    rt._registry_lock.release()
                self.assertTrue(lock_free, '_sandbox_state_store.close() ran while holding _registry_lock!')
                self.assertEqual(rt.lifecycle_state(), 'DRAINING')
                events.append('sbx_close')
                sbx_orig_close()
                raise RuntimeError('simulated-store-close-error')

            def _spy_prev_close() -> None:
                events.append('prev_close')
                prev_orig_close()

            sbx_store.close = _spy_sbx_close  # type: ignore[union-attr,method-assign]
            prev_svc.close = _spy_prev_close  # type: ignore[method-assign]

            bg_lease = rt._lifecycle.try_acquire_background_lease(interruptible=False)
            self.assertIsNotNone(bg_lease)

            # Drain times out while background lease is active -> MUST stay DRAINING & close NOTHING
            rt.close(drain_timeout_seconds=0.05)
            self.assertEqual(rt.lifecycle_state(), 'DRAINING')
            self.assertEqual(events, [])
            # No new background leases can be acquired once draining
            self.assertIsNone(rt._lifecycle.try_acquire_background_lease(interruptible=False))

            # Release final lease -> single finalizer runs non-throwing, closes ALL stores, then CLOSED
            bg_lease.release()  # type: ignore[union-attr]
            self.assertEqual(rt.lifecycle_state(), 'CLOSED')
            self.assertIn('sbx_close', events)
            self.assertIn('prev_close', events)
            # Idempotent non-throwing second close
            rt.close(drain_timeout_seconds=0.1)
            self.assertEqual(events.count('sbx_close'), 1)
            self.assertEqual(events.count('prev_close'), 1)

    def test_non_owned_injected_stores_are_never_closed_by_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ext_sbx = SqliteSandboxStateStore(root / 'external_sbx.sqlite')
            closed_flag = {'n': 0}
            orig_close = ext_sbx.close

            def _spy() -> None:
                closed_flag['n'] += 1
                orig_close()

            ext_sbx.close = _spy  # type: ignore[method-assign]
            rt = MultiTenantPlatformRuntime(root, sandbox_state_store=ext_sbx)
            rt.close(drain_timeout_seconds=0.5)
            self.assertEqual(rt.lifecycle_state(), 'CLOSED')
            self.assertEqual(closed_flag['n'], 0)
            orig_close()


class TestP102ToP105PostgresRuntime(unittest.TestCase):
    def test_global_server_settings_enforce_statement_and_lock_timeouts(self) -> None:
        settings = build_pg_server_settings()
        self.assertGreaterEqual(int(settings['statement_timeout']), 100)
        self.assertGreaterEqual(int(settings['lock_timeout']), 100)
        self.assertGreaterEqual(int(settings['idle_in_transaction_session_timeout']), 1000)

    def test_preview_pg_mid_tx_timeout_cleans_up_without_leaking_connection_and_commit_timeout_is_outcome_unknown(self) -> None:
        class _FakeTx:
            def __init__(self, conn: '_FakeConn', mode: str) -> None:
                self._conn = conn
                self._mode = mode

            async def start(self) -> None:
                if self._mode == 'hang_begin':
                    await asyncio.sleep(5.0)
                self._conn.in_tx = True

            async def commit(self) -> None:
                if self._mode == 'hang_commit':
                    await asyncio.sleep(5.0)
                self._conn.in_tx = False

            async def rollback(self) -> None:
                self._conn.rollbacks += 1
                if self._mode == 'fail_rollback':
                    raise RuntimeError('rollback-broken')
                self._conn.in_tx = False

        class _FakeConn:
            def __init__(self, pool: '_FakePool') -> None:
                self._pool = pool
                self.in_tx = False
                self.rollbacks = 0
                self.terminated = 0

            def is_in_transaction(self) -> bool:
                return self.in_tx

            def terminate(self) -> None:
                self.terminated += 1
                self.in_tx = False

            def transaction(self) -> _FakeTx:
                return _FakeTx(self, self._pool.mode)

            async def execute(self, sql: str, *args) -> str:
                if self._pool.mode == 'hang_select' and 'INSERT' in sql.upper():
                    await asyncio.sleep(5.0)
                return 'OK 1'

            async def fetch(self, sql: str, *args):
                if self._pool.mode in ('hang_select', 'fail_rollback') and 'SELECT 42' in sql.upper():
                    await asyncio.sleep(5.0)
                return []

        class _FakePool:
            def __init__(self) -> None:
                self.mode = 'normal'
                self.acquired = 0
                self.released = 0
                self.conns: list[_FakeConn] = []

            class _AcqCtx:
                def __init__(self, pool: '_FakePool') -> None:
                    self._pool = pool
                    self._c: _FakeConn | None = None

                async def __aenter__(self) -> _FakeConn:
                    self._c = await self._pool.acquire()
                    return self._c

                async def __aexit__(self, exc_type, exc, tb) -> None:
                    if self._c is not None:
                        await self._pool.release(self._c)

            def acquire(self):
                # Support both `await pool.acquire()` and `async with pool.acquire()`
                pool = self

                class _Dual:
                    def __await__(self):
                        async def _get() -> _FakeConn:
                            pool.acquired += 1
                            c = _FakeConn(pool)
                            pool.conns.append(c)
                            return c

                        return _get().__await__()

                    async def __aenter__(self) -> _FakeConn:
                        return await self

                    async def __aexit__(self, exc_type, exc, tb) -> None:
                        await pool.release(pool.conns[-1])

                return _Dual()

            async def release(self, conn: _FakeConn) -> None:
                self.released += 1

            async def close(self) -> None:
                return

        fake_pool = _FakePool()

        async def _factory(_dsn: str):
            return fake_pool

        pg = PostgresPreviewConnection(
            'postgresql://veronica:pw@127.0.0.1:5432/veronica',
            command_timeout=0.08,
            pool_factory=_factory,
        )
        try:
            # Reset counters after schema init
            fake_pool.acquired = 0
            fake_pool.released = 0
            fake_pool.conns.clear()

            # 1. Timeout during BEGIN -> cleaned up & released, NOT in_transaction
            fake_pool.mode = 'hang_begin'
            with self.assertRaises(TimeoutError):
                pg.execute('BEGIN IMMEDIATE')
            self.assertFalse(pg.in_transaction)
            self.assertEqual(fake_pool.acquired, 1)
            self.assertEqual(fake_pool.released, 1)

            # 2. Timeout during mid-tx SELECT -> shielded rollback + release, NOT in_transaction
            fake_pool.mode = 'hang_select'
            pg.execute('BEGIN IMMEDIATE')
            self.assertTrue(pg.in_transaction)
            with self.assertRaises(TimeoutError):
                pg.execute('SELECT 42')
            self.assertFalse(pg.in_transaction)
            self.assertEqual(fake_pool.acquired, 2)
            self.assertEqual(fake_pool.released, 2)
            self.assertEqual(fake_pool.conns[-1].rollbacks, 1)

            # 3. Mid-tx SELECT timeout where rollback fails -> conn.terminate() + release!
            fake_pool.mode = 'fail_rollback'
            pg.execute('BEGIN IMMEDIATE')
            with self.assertRaises(TimeoutError):
                pg.execute('SELECT 42')
            self.assertFalse(pg.in_transaction)
            self.assertEqual(fake_pool.conns[-1].terminated, 1)
            self.assertEqual(fake_pool.released, 3)

            # 4. COMMIT timeout -> terminates conn, releases slot, raises PostgresCommitOutcomeUnknownError!
            fake_pool.mode = 'hang_commit'
            pg.execute('BEGIN IMMEDIATE')
            with self.assertRaises(PostgresCommitOutcomeUnknownError) as cm:
                pg.commit()
            self.assertTrue(cm.exception.outcome_unknown)
            self.assertFalse(cm.exception.retryable)
            self.assertFalse(pg.in_transaction)
            self.assertEqual(fake_pool.conns[-1].terminated, 1)
            self.assertEqual(fake_pool.released, 4)
        finally:
            pg.close()

    def test_control_plane_pg_read_paths_run_concurrently_without_outer_global_lock(self) -> None:
        in_flight = {'cur': 0, 'max': 0}
        both_inside = threading.Event()

        class _ConcConn:
            class _Tx:
                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return None

            def transaction(self):
                return self._Tx()

            async def execute(self, sql: str, *args) -> str:
                return 'OK'

            async def fetchrow(self, sql: str, *args):
                in_flight['cur'] += 1
                in_flight['max'] = max(in_flight['max'], in_flight['cur'])
                if in_flight['cur'] >= 2:
                    both_inside.set()
                await asyncio.sleep(0.12)
                in_flight['cur'] -= 1
                return None

        class _ConcPool:
            class _Acq:
                async def __aenter__(self):
                    return _ConcConn()

                async def __aexit__(self, *args):
                    return None

            def acquire(self):
                return self._Acq()

            async def close(self) -> None:
                return

        async def _factory(_dsn: str):
            return _ConcPool()

        store = PostgresControlPlaneStore(
            'postgresql://veronica:pw@127.0.0.1:5432/veronica',
            pool_factory=_factory,
        )
        try:
            t1 = threading.Thread(target=lambda: store.get_tenant('tenant-a'))
            t2 = threading.Thread(target=lambda: store.get_tenant('tenant-b'))
            t1.start()
            t2.start()
            t1.join(timeout=3.0)
            t2.join(timeout=3.0)
            self.assertGreaterEqual(in_flight['max'], 2, 'PostgresControlPlaneStore reads were serialized by outer lock!')
            self.assertTrue(both_inside.is_set())
        finally:
            store.close()

    def test_sandbox_state_store_pg_concurrent_cas_and_init_cleanup(self) -> None:
        # 1. Init failure cleans up handle & raises cleanly
        async def _failing_factory(_dsn: str):
            raise RuntimeError('pg-connect-refused')

        with self.assertRaisesRegex(RuntimeError, 'pg-connect-refused'):
            PostgresSandboxStateStore(
                'postgresql://veronica:pw@127.0.0.1:5432/veronica',
                pool_factory=_failing_factory,
            )

        # 2. First-create concurrent CAS on upsert_connection & upsert_interaction_policy + atomic rebind_after_reset
        executed_sqls: list[str] = []

        class _CasConn:
            class _Tx:
                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return None

            def transaction(self):
                return self._Tx()

            async def execute(self, sql: str, *args) -> str:
                executed_sqls.append(sql)
                return 'OK'

            async def fetchval(self, sql: str, *args):
                return 0

            async def fetchrow(self, sql: str, *args):
                executed_sqls.append(sql)
                # Simulate concurrent winner taking the row -> ON CONFLICT DO NOTHING returns None
                if 'INSERT INTO sandbox_connections' in sql or 'INSERT INTO sandbox_interaction_policies' in sql:
                    self.assert_conflict_sql = 'ON CONFLICT' in sql
                    return None
                if 'INSERT INTO sandbox_bindings' in sql and 'ON CONFLICT' in sql:
                    return {
                        'tenant_id': args[0],
                        'session_id': args[1],
                        'binding_id': args[2],
                        'connection_id': args[3],
                        'connection_revision': args[4],
                        'adapter_kind': args[5],
                        'approved_profiles_json': args[6],
                        'network_policy_ref': args[7],
                        'guarantee_tier': args[8],
                        'endpoint_fencing_proven': args[9],
                        'state': 'allocating',
                        'allocation_gen': 2,
                        'fencing_token': 2,
                        'remote_workspace_id': args[10],
                        'created_at': args[11],
                        'updated_at': args[11],
                    }
                return None

        class _CasPool:
            class _Acq:
                async def __aenter__(self):
                    return _CasConn()

                async def __aexit__(self, *args):
                    return None

            def acquire(self):
                return self._Acq()

            async def close(self) -> None:
                return

        async def _cas_factory(_dsn: str):
            return _CasPool()

        sbx = PostgresSandboxStateStore(
            'postgresql://veronica:pw@127.0.0.1:5432/veronica',
            pool_factory=_cas_factory,
        )
        try:
            with self.assertRaises(SandboxStateConflictError):
                sbx.upsert_connection(
                    tenant_id='t1',
                    connection_id='conn-race',
                    adapter_kind='neutral_http',
                    endpoint_url='https://sbx.example.com',
                    service_identity='svc-1',
                    logical_secret_id=None,
                    egress_scope='none',
                    guarantee_tier='reconcilable_exec',
                    endpoint_fencing_proven=False,
                    approved_profiles=('workspace', 'exec'),
                    expected_version=0,
                )
            with self.assertRaises(SandboxStateConflictError):
                sbx.upsert_interaction_policy(
                    tenant_id='t1',
                    scope_key='tenant:t1',
                    policy=None,
                    expected_version=0,
                    inherited=True,
                )
            rebound = sbx.rebind_after_reset(
                tenant_id='t1',
                session_id='s1',
                connection_id='conn-2',
                connection_revision=2,
                adapter_kind='e2b_like',
                approved_profiles=('workspace', 'exec'),
                network_policy_ref='',
                guarantee_tier='best_effort',
                endpoint_fencing_proven=False,
            )
            self.assertEqual(rebound['allocation_gen'], 2)
            self.assertEqual(rebound['fencing_token'], 2)
            self.assertTrue(any('ON CONFLICT (tenant_id, connection_id) DO NOTHING' in s for s in executed_sqls))
            self.assertTrue(any('ON CONFLICT (tenant_id, scope_key) DO NOTHING' in s for s in executed_sqls))
            self.assertTrue(any('ON CONFLICT (tenant_id, session_id) DO UPDATE' in s for s in executed_sqls))
        finally:
            sbx.close()


class TestP110NonceStoreMinHeapFailClosed(unittest.TestCase):
    def test_independent_ttl_min_heap_expiry_and_fail_closed_capacity(self) -> None:
        now = [1_700_000_000]
        store = InMemoryNonceStore(max_entries=2, clock=lambda: float(now[0]))
        try:
            self.assertTrue(store.check_and_record('long', now[0], ttl_seconds=120))
            self.assertTrue(store.check_and_record('short', now[0], ttl_seconds=10))
            # Capacity reached with two active entries -> fail closed!
            with self.assertRaises(NonceStoreCapacityError):
                store.check_and_record('overflow', now[0], ttl_seconds=60)
            # Both active nonces remain protected against replay
            self.assertFalse(store.check_and_record('long', now[0], ttl_seconds=120))
            self.assertFalse(store.check_and_record('short', now[0], ttl_seconds=10))
            # Advance past short TTL only -> short purged from min-heap, long stays protected
            now[0] += 11
            self.assertTrue(store.check_and_record('fresh', now[0], ttl_seconds=60))
            self.assertFalse(store.check_and_record('long', now[0], ttl_seconds=120))
        finally:
            store.close()


class TestP111PreviewWorkerHardening(unittest.TestCase):
    def test_exec_wrapper_enforces_rlimits_and_reaps_process_group_on_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rc, out, err = run_isolated_command(
                [sys.executable, '-B', '-c', 'import resource; print(resource.getrlimit(resource.RLIMIT_CPU)[0])'],
                cwd=root,
                task_home=root,
                timeout_seconds=5.0,
                cpu_seconds=15,
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(out.decode('utf-8').strip(), '15')

            # Timeout must kill the entire process group (child + grandchild)
            pid_file = root / 'grandchild.pid'
            with self.assertRaises(TimeoutError):
                run_isolated_command(
                    [
                        sys.executable,
                        '-B',
                        '-c',
                        f'import subprocess, sys, time; p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"]); open({str(pid_file)!r}, "w").write(str(p.pid)); time.sleep(30)',
                    ],
                    cwd=root,
                    task_home=root,
                    timeout_seconds=0.35,
                )
            time.sleep(0.15)
            if pid_file.exists():
                gc_pid = int(pid_file.read_text().strip())
                with self.assertRaises(ProcessLookupError):
                    os.kill(gc_pid, 0)

    def test_fstat_bounded_output_read_and_preauth_receive_budget(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            big = root / 'big.bin'
            big.write_bytes(b'x' * 2048)
            with self.assertRaisesRegex(ValueError, 'test-cap'):
                _read_bounded_output_file(big, 1024, error_code='test-cap')
            small = root / 'ok.bin'
            small.write_bytes(b'hello')
            self.assertEqual(_read_bounded_output_file(small, 1024), b'hello')

            # Symlink rejected via O_NOFOLLOW
            link = root / 'link.bin'
            link.symlink_to(small)
            with self.assertRaisesRegex(ValueError, 'open-failed'):
                _read_bounded_output_file(link, 1024)

        # Pre-auth receive budget rejects concurrent oversize payload with 429 before signature verify
        budget = _PreAuthReceiveBudget(max_bytes=20_000)
        self.assertTrue(budget.try_reserve(16_000))
        self.assertFalse(budget.try_reserve(8_000))
        budget.release(16_000)
        self.assertTrue(budget.try_reserve(8_000))

        srv = create_preview_worker_server(
            host='127.0.0.1',
            port=0,
            shared_secret='worker-test-secret-0123456789',
            max_preauth_receive_bytes=16 * 1024,
        )
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            host, port = srv.server_address
            conn = HTTPConnection(host, port, timeout=5)
            payload = b'{' + b' ' * (20 * 1024) + b'}'
            conn.request('POST', '/internal/v1/convert', body=payload, headers={'Content-Length': str(len(payload))})
            resp = conn.getresponse()
            body = json.loads(resp.read().decode('utf-8'))
            self.assertEqual(resp.status, 429)
            self.assertEqual(body['error'], 'worker-preauth-receive-budget-exceeded')
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()


class TestP112P107P113ShareAndEd25519Audit(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._td.name)
        self.files: dict[str, bytes] = {
            '/workspace/deck.pptx': _make_minimal_pptx_with_hidden_and_notes(),
            '/workspace/big.txt': b'A' * (300 * 1024),
        }

        def _resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
            raw = self.files[path]
            return {
                'filename': Path(path).name,
                'version_token': 'v1',
                'byte_length': len(raw),
                'raw_bytes': raw,
            }

        self.preview = PreviewService(
            self.data_dir,
            sandbox_resolver=_resolver,
            conversion_worker=IsolatedLocalConversionWorker(),
        )
        self.preview.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={
                'expected_version': 0,
                'policy': {
                    'allow_external_share': True,
                    'allow_public_link_share': True,
                    'allow_share_download': True,
                },
            },
        )
        self.shares = PreviewShareService(self.preview)

    def tearDown(self) -> None:
        self.preview.close()
        self._td.cleanup()

    def test_p112_real_yielded_bytes_lockout_reset_and_revoke_plaintext_scrubbing(self) -> None:
        created = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'session_id': 's1',
                'title': 'Confidential Roadmap Title',
                'description': 'Top Secret Description',
                'visibility': 'public_link',
                'passcode': 'correct-pass-99',
                'allow_download': True,
                'ttl_seconds': 3600,
                'items': [{'kind': 'sandbox_file', 'session_id': 's1', 'path': '/workspace/big.txt'}],
            },
        )
        tok = created['share_token']
        share_id = created['share_id']
        item_id = self.shares.get_public_share_view(token=tok, passcode_verified=True)['items'][0]['item_id']

        # 1. Per-visitor lockout (Visitor A locked after 5 misses; Visitor B STILL succeeds!)
        for _ in range(4):
            with self.assertRaises(SharePasscodeRequiredError):
                self.shares.verify_share_passcode(token=tok, passcode='bad', client_ip='198.51.100.10')
        with self.assertRaises(ShareRateLimitedError):
            self.shares.verify_share_passcode(token=tok, passcode='bad', client_ip='198.51.100.10')
        # Visitor B is NOT DoS'd by Visitor A
        ok_b = self.shares.verify_share_passcode(token=tok, passcode='correct-pass-99', client_ip='198.51.100.20')
        self.assertTrue(ok_b['unlocked'])

        # Simulate cooldown expiry for Visitor A -> 1 miss resets counter to 1 (does NOT re-lock immediately)
        with self.shares._visitor_passcode_lock:
            for k in list(self.shares._visitor_passcode_state.keys()):
                if k[0] == share_id:
                    self.shares._visitor_passcode_state[k] = (5, time.time() - 1.0)
        with self.assertRaises(SharePasscodeRequiredError):
            self.shares.verify_share_passcode(token=tok, passcode='bad-again', client_ip='198.51.100.10')

        # 2. Real yielded-byte accounting: read ONLY first chunk of 300 KiB stream, close early
        stream = self.shares.open_shared_item_stream(
            token=tok,
            item_id=item_id,
            method='GET',
            passcode_verified=True,
            client_ip='198.51.100.20',
        )
        first_chunk = next(stream.chunks)  # type: ignore[arg-type]
        stream.close()
        logs = self.shares.get_share_access_logs(tenant_id='t1', share_id=share_id, principal_id='alice')
        self.assertEqual(logs['summary']['bytes_sent_total'], len(first_chunk))
        self.assertLess(logs['summary']['bytes_sent_total'], 300 * 1024)

        # 3. Mid-stream revocation scrubs plaintext fields/logs AND suppresses late stream-close plaintext write
        stream2 = self.shares.open_shared_item_stream(
            token=tok,
            item_id=item_id,
            method='GET',
            passcode_verified=True,
            client_ip='198.51.100.30',
        )
        _ = next(stream2.chunks)  # type: ignore[arg-type]
        self.shares.revoke_share(tenant_id='t1', share_id=share_id, actor_principal_id='alice')
        # Closing stream2 AFTER revocation MUST NOT write any late row into preview_share_access_logs
        stream2.close()
        row = self.preview._db.execute(
            'SELECT title, description, allowed_principals_json, passcode_hash, passcode_salt FROM preview_share_grants WHERE share_id = ?',
            (share_id,),
        ).fetchone()
        self.assertEqual(row['title'], '')
        self.assertEqual(row['description'], '')
        self.assertEqual(row['allowed_principals_json'], '[]')
        self.assertIsNone(row['passcode_hash'])
        self.assertIsNone(row['passcode_salt'])
        item_row = self.preview._db.execute(
            'SELECT filename FROM preview_share_items WHERE share_id = ?', (share_id,)
        ).fetchone()
        self.assertEqual(item_row['filename'], '')
        log_cnt = int(
            self.preview._db.execute(
                'SELECT COUNT(*) FROM preview_share_access_logs WHERE share_id = ?', (share_id,)
            ).fetchone()[0]
        )
        self.assertEqual(log_cnt, 0)

    def test_p113_controlled_text_variant_filters_hidden_slides_notes_and_rejects_thumb_text(self) -> None:
        created = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'session_id': 's1',
                'title': 'Deck Share',
                'visibility': 'public_link',
                'ttl_seconds': 3600,
                'items': [{'kind': 'sandbox_file', 'session_id': 's1', 'path': '/workspace/deck.pptx'}],
            },
        )
        tok = created['share_token']
        item_id = self.shares.get_public_share_view(token=tok)['items'][0]['item_id']

        class _StubRt:
            preview_share_service = self.shares

        # Controlled `format=text` on visible slide 1 -> strips speaker notes!
        res1 = dispatch_public_share_http_request(
            _StubRt(),
            method='GET',
            path=f'/v1/public/shares/{tok}/items/{item_id}/pages/1?format=text',
            headers={'X-Veronica-Share-Access': 'public'},
            raw_body=b'',
        )
        self.assertIsNotNone(res1)
        self.assertEqual(res1.status_code, 200)  # type: ignore[union-attr]
        doc1 = json.loads(res1.body.decode('utf-8'))  # type: ignore[union-attr]
        self.assertIn('VISIBLE SLIDE ONE', json.dumps(doc1))
        self.assertIn('VISIBLE SLIDE ONE', str(doc1.get('text', '')))
        self.assertNotIn('SECRET SPEAKER NOTE', json.dumps(doc1))
        self.assertNotIn('notes', doc1)
        self.assertNotIn('notes', doc1.get('content', {}))

        # Visible slide 2 is source slide 3 (hidden slide 2 filtered out!)
        res2 = dispatch_public_share_http_request(
            _StubRt(),
            method='GET',
            path=f'/v1/public/shares/{tok}/items/{item_id}/pages/2?format=text',
            headers={'X-Veronica-Share-Access': 'public'},
            raw_body=b'',
        )
        self.assertEqual(res2.status_code, 200)  # type: ignore[union-attr]
        doc2 = json.loads(res2.body.decode('utf-8'))  # type: ignore[union-attr]
        self.assertIn('VISIBLE SLIDE THREE', json.dumps(doc2))
        self.assertNotIn('SECRET HIDDEN SLIDE TWO', json.dumps(doc2))

        # Ambiguous `thumb=1&format=text` MUST be rejected with 400
        res_amb = dispatch_public_share_http_request(
            _StubRt(),
            method='GET',
            path=f'/v1/public/shares/{tok}/items/{item_id}/pages/1?thumb=1&format=text',
            headers={'X-Veronica-Share-Access': 'public'},
            raw_body=b'',
        )
        self.assertEqual(res_amb.status_code, 400)  # type: ignore[union-attr]
        self.assertIn('preview-page-variant-ambiguous', res_amb.body.decode('utf-8'))  # type: ignore[union-attr]

    def test_p113_oversized_office_external_share_blocked_and_internal_honest_render_false(self) -> None:
        from veronica.preview_contract import SourceSnapshot
        from veronica.preview_service import PreviewService
        from veronica.preview_share_service import PreviewShareService
        import hashlib

        # Build a valid DOCX > 16 MiB (streamed path) so full_inspect_cap (16 MiB) is exceeded
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_STORED) as zf:
            zf.writestr(
                '[Content_Types].xml',
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            zf.writestr(
                '_rels/.rels',
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            zf.writestr(
                'word/document.xml',
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Hello</w:t></w:r></w:p></w:body></w:document>',
            )
            zf.writestr('word/media/pad.bin', b'\x00' * (17 * 1024 * 1024))
        big_docx = buf.getvalue()
        big_sha = hashlib.sha256(big_docx).hexdigest()

        class _StreamHandle:
            def __init__(self, data: bytes) -> None:
                self._bio = io.BytesIO(data)

            def read(self, n: int = -1) -> bytes:
                return self._bio.read(n)

            def close(self) -> None:
                self._bio.close()

        from veronica.preview_contract import PreviewSource, StreamedSourceHandle

        def _big_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
            def _iter_chunks():
                mv = memoryview(big_docx)
                for off in range(0, len(big_docx), 256 * 1024):
                    yield bytes(mv[off : off + 256 * 1024])

            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename='huge.docx',
                declared_mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                byte_length=len(big_docx),
                sha256=big_sha,
                version_token='v-big-1',
                raw_bytes=None,
                stream_handle=StreamedSourceHandle(
                    total_bytes=len(big_docx),
                    header_bytes=big_docx[:4096],
                    stream_factory=_iter_chunks,
                ),
            )

        with tempfile.TemporaryDirectory() as td2:
            svc = PreviewService(Path(td2), sandbox_resolver=_big_resolver, conversion_worker=IsolatedLocalConversionWorker())
            try:
                svc.put_preview_policy(
                    tenant_id='t1',
                    principal_id='admin',
                    payload={
                        'expected_version': 0,
                        'policy': {
                            'allow_external_share': True,
                            'allow_public_link_share': True,
                            'allow_share_download': True,
                            'max_file_bytes': 32 * 1024 * 1024,
                            'max_share_total_bytes': 32 * 1024 * 1024,
                        },
                    },
                )
                sh_svc = PreviewShareService(svc)
                # External/public share of oversized Office without full scan evidence -> blocked fail-closed!
                with self.assertRaisesRegex(PreviewForbiddenError, 'share-item-bp03r3-blocked'):
                    sh_svc.create_share(
                        tenant_id='t1',
                        principal_id='alice',
                        payload={
                            'session_id': 's-big',
                            'title': 'Huge External',
                            'visibility': 'public_link',
                            'ttl_seconds': 3600,
                            'items': [{'kind': 'sandbox_file', 'session_id': 's-big', 'path': '/workspace/huge.docx'}],
                        },
                    )
                # Internal tenant_members share succeeds with HONEST render=False!
                internal = sh_svc.create_share(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={
                        'session_id': 's-big',
                        'title': 'Huge Internal',
                        'visibility': 'tenant_internal',
                        'ttl_seconds': 3600,
                        'items': [{'kind': 'sandbox_file', 'session_id': 's-big', 'path': '/workspace/huge.docx'}],
                    },
                )
                item_id = sh_svc.get_public_share_view(
                    token=internal['share_token'],
                    visitor_tenant_id='t1',
                    visitor_principal_id='bob',
                )['items'][0]['item_id']
                desc = sh_svc.get_shared_item_descriptor(
                    token=internal['share_token'],
                    item_id=item_id,
                    visitor_tenant_id='t1',
                    visitor_principal_id='bob',
                )
                self.assertFalse(desc['allowed_actions']['render'])
                self.assertEqual(desc['representation']['degraded_reason'], 'oversized-office-render-unavailable')
            finally:
                svc.close()

    def test_p107_ed25519_sig_v2_visitor_ip_audit_without_hmac_secret(self) -> None:
        created = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'session_id': 's1',
                'title': 'Ed25519 Audit Share',
                'visibility': 'public_link',
                'ttl_seconds': 3600,
                'items': [{'kind': 'sandbox_file', 'session_id': 's1', 'path': '/workspace/big.txt'}],
            },
        )
        tok = created['share_token']
        share_id = created['share_id']

        class _EdRt:
            preview_share_service = self.shares

            def lifecycle_state(self) -> str:
                return 'RUNNING'

        # 1. Direct router call with raw X-Veronica-Visitor-Client-Ip and NO verified_sig_v2 stays 'unverified'
        prev_secret = os.environ.pop('VERONICA_INTERSERVICE_SECRET', None)
        try:
            r_unverified = dispatch_public_share_http_request(
                _EdRt(),
                method='GET',
                path=f'/v1/public/shares/{tok}',
                headers={
                    'X-Veronica-Share-Access': 'public',
                    'X-Veronica-Visitor-Client-Ip': '198.51.100.77',
                },
                raw_body=b'',
            )
            self.assertEqual(r_unverified.status_code, 200)  # type: ignore[union-attr]
            unv_hash = self.shares._hash_client_ip('t1', share_id, 'unverified')
            raw_logs = self.shares.get_share_access_logs(tenant_id='t1', share_id=share_id, principal_id='alice')
            self.assertEqual(raw_logs['items'][0]['client_ip_hash'], unv_hash)

            # 2. Through ASGI boundary with Ed25519 Sig v2 verifier (real cryptography if installed, else deterministic Ed25519 stub)
            try:
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
                from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

                priv = Ed25519PrivateKey.generate()
                priv_raw = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
                pub_raw = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
                verifier: object = Ed25519SignatureAdapter({'k1': pub_raw}, nonce_store=InMemoryNonceStore())

                def _sign(path: str, bound: dict[str, str]) -> dict[str, str]:
                    signed = sign_ed25519_request(
                        'k1',
                        priv_raw,
                        'GET',
                        path,
                        b'',
                        extra_headers=bound,
                        sig_version=2,
                        signed_headers=tuple(bound.keys()),
                    )
                    return {**bound, **signed}
            except ImportError:
                class _StubEd25519Verifier:
                    def verify_request(
                        self, method, path, headers, body, *, extra_signed_headers=(), require_v2=False
                    ) -> None:
                        return None

                verifier = _StubEd25519Verifier()

                def _sign(path: str, bound: dict[str, str]) -> dict[str, str]:
                    decl = ','.join(sorted(k.lower() for k in bound))
                    return {
                        **bound,
                        'X-Veronica-Sig-Version': '2',
                        'X-Veronica-Signed-Headers': decl,
                        'X-Veronica-Timestamp': str(int(time.time())),
                        'X-Veronica-Nonce': 'n' + str(time.time_ns()),
                        'X-Veronica-Signature': 'ed25519:k1:stub',
                    }

            adapter = MultiTenantAsgiAdapter(_EdRt(), signature_verifier=verifier)  # type: ignore[arg-type]
            for ip in ('203.0.113.11', '203.0.113.22'):
                path = f'/v1/public/shares/{tok}'
                bound = {
                    'X-Veronica-Share-Access': 'public',
                    'X-Veronica-Visitor-Client-Ip': ip,
                }
                hdrs = _sign(path, bound)
                resp = adapter.handle_request(HttpAdapterRequest(method='GET', path=path, headers=list(hdrs.items()), body=b''))
                self.assertEqual(resp.status_code, 200, resp.body)

            logs = self.shares.get_share_access_logs(tenant_id='t1', share_id=share_id, principal_id='alice')
            # unverified + 203.0.113.11 + 203.0.113.22 = 3 distinct hashed client IPs
            self.assertEqual(logs['summary']['distinct_clients'], 3)
            hashes = {it['client_ip_hash'] for it in logs['items']}
            self.assertIn(self.shares._hash_client_ip('t1', share_id, '203.0.113.11'), hashes)
            self.assertIn(self.shares._hash_client_ip('t1', share_id, '203.0.113.22'), hashes)
        finally:
            if prev_secret is not None:
                os.environ['VERONICA_INTERSERVICE_SECRET'] = prev_secret

    def test_pg_schema_init_aclose_no_event_loop_self_deadlock_across_all_adapters(self) -> None:
        """Regression for Bug D: all 7 pooled PG adapters MUST close `schema_init` pool asynchronously
        without self-deadlocking the shared `veronica-pg-runtime` event loop thread."""
        import contextlib
        import sys
        import types
        from veronica.adapters.capability_catalog_store import PostgresCapabilityCatalogStore
        from veronica.adapters.capability_policy_store import PostgresCapabilityPolicyStore
        from veronica.adapters.control_plane_boundary import PostgresControlPlaneStore
        from veronica.adapters.postgres_delivery_store import PostgresDeliveryStore
        from veronica.adapters.postgres_runtime import _SingleConnPoolFallback, get_postgres_runtime_loop
        from veronica.adapters.preview_postgres_store import PostgresPreviewConnection
        from veronica.adapters.project_store import PostgresProjectStore
        from veronica.adapters.sandbox_state_store import PostgresSandboxStateStore

        class _MockTx:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *a):
                return False

            async def start(self):
                return None

            async def commit(self):
                return None

            async def rollback(self):
                return None

        class _MockConn:
            def is_in_transaction(self) -> bool:
                return False

            def transaction(self) -> _MockTx:
                return _MockTx()

            async def execute(self, *a, **kw) -> str:
                return 'OK'

            async def fetch(self, *a, **kw):
                return []

            async def fetchrow(self, *a, **kw):
                return None

            async def fetchval(self, *a, **kw):
                return None

            async def close(self) -> None:
                return None

            def terminate(self) -> None:
                return None

        class _MockPool:
            def __init__(self) -> None:
                self.closed = False

            @contextlib.asynccontextmanager
            async def acquire(self):
                yield _MockConn()

            async def release(self, _c) -> None:
                return None

            async def close(self) -> None:
                self.closed = True

            def terminate(self) -> None:
                self.closed = True

        created_pools: list[_MockPool] = []
        fake_asyncpg = types.ModuleType('asyncpg')

        async def _create_pool(**kwargs):
            p = _MockPool()
            created_pools.append(p)
            return p

        fake_asyncpg.create_pool = _create_pool  # type: ignore[attr-defined]
        prev_asyncpg = sys.modules.get('asyncpg')
        sys.modules['asyncpg'] = fake_asyncpg
        dsn = f'postgresql://u:p@127.0.0.1:5432/no_deadlock_{time.time_ns()}'
        try:
            t0 = time.monotonic()
            stores = [
                PostgresPreviewConnection(dsn),
                PostgresControlPlaneStore(dsn),
                PostgresSandboxStateStore(dsn),
                PostgresProjectStore(dsn),
                PostgresDeliveryStore(dsn),
                PostgresCapabilityCatalogStore(dsn),
                PostgresCapabilityPolicyStore(dsn),
            ]
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 2.0, f'Expected fast non-deadlocking init across 7 adapters, took {elapsed:.3f}s')
            # Every transient `schema_init` pool created during init must already be closed cleanly
            # (only the shared `runtime` pool remains open while stores are alive).
            open_pools = [p for p in created_pools if not p.closed]
            self.assertEqual(len(open_pools), 1)
            for s in stores:
                s.close()
            self.assertTrue(all(p.closed for p in created_pools))

            # Also verify `_SingleConnPoolFallback` supports both `await pool.acquire()` and `async with pool.acquire()`
            loop = get_postgres_runtime_loop()

            async def _check_fallback_and_reentrant() -> bool:
                fb = _SingleConnPoolFallback(_MockConn())
                c1 = await fb.acquire()
                await fb.release(c1)
                async with fb.acquire() as c2:
                    self.assertIsNotNone(c2)
                # Re-entrant sync `loop.run(...)` from inside the loop thread must fail fast, never deadlock!
                with self.assertRaisesRegex(RuntimeError, 'postgres-runtime-loop-reentrant-run'):
                    loop.run(asyncio.sleep(0))
                return True

            self.assertTrue(loop.run(_check_fallback_and_reentrant(), timeout=2.0))
        finally:
            if prev_asyncpg is None:
                sys.modules.pop('asyncpg', None)
            else:
                sys.modules['asyncpg'] = prev_asyncpg


if __name__ == '__main__':
    unittest.main()
