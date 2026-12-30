"""Real PostgreSQL live integration verification for Wave 1B, Wave 2, and Wave 3 PostgreSQL adapters.

Automatically skipped when `VERONICA_TEST_POSTGRES_DSN` is not set so offline zero-dependency
CI runs remain unaffected. When executed against a live PostgreSQL instance (with `asyncpg`
available), verifies real DDL creation, `pg_advisory_xact_lock` multi-thread concurrency,
tenant/principal/project/session isolation, lease-expiry non-revival (R3-H1), and durable
erasure tombstones across:
  1. `PostgresToolResultStore` (Wave 1B)
  2. `PostgresRunExecutionLogStore` (Wave 2)
  3. `PostgresDelegationSlotStore` (Wave 3 Pillar 1)
  4. `PostgresMemoryStore` (Wave 3 Pillar 3)
"""

from __future__ import annotations

import os
import secrets
import threading
import unittest
from unittest.mock import patch

from veronica.adapters.tool_result_store import PostgresToolResultStore
from veronica.delegation import MAX_PARALLEL_SUBAGENTS, PostgresDelegationSlotStore
from veronica.memory_store import PostgresMemoryStore
from veronica.run_execution_log import PostgresRunExecutionLogStore, build_run_recovery_receipt


_PG_DSN = os.environ.get('VERONICA_TEST_POSTGRES_DSN', '').strip()


@unittest.skipUnless(_PG_DSN, 'VERONICA_TEST_POSTGRES_DSN not configured')
class TestWave1bToWave3PostgresLive(unittest.TestCase):
    """Live PostgreSQL verification across all four Wave 1B-3 PostgreSQL adapters."""

    def setUp(self) -> None:
        self.ns = f'livepg-{secrets.token_hex(6)}'

    def test_postgres_tool_result_store_live_isolation_search_and_tombstone(self) -> None:
        store = PostgresToolResultStore(_PG_DSN)
        self.addCleanup(store.close)
        tid = f'{self.ns}-t1'
        sid = f'{self.ns}-s1'

        alice_ref = store.session(tid, 'alice', sid)
        bob_ref = store.session(tid, 'bob', sid)

        big_text = '\n'.join(
            f'line-{i}: revenue={i * 100} marker={"TARGET_ROW_42" if i == 42 else "ok"}'
            for i in range(1, 200)
        )
        cap = alice_ref.capture({'ok': True, 'stdout': big_text}, limit=300)
        self.assertTrue(cap.get('truncated'))
        ref_id = cap['result_ref']

        # Owner can search & read line ranges cleanly
        found = alice_ref.read(ref_id, query='TARGET_ROW_42')
        self.assertTrue(found['ok'])
        self.assertEqual(found['total_matches'], 1)
        self.assertEqual(found['matches'][0]['line'], 42)

        # Different principal is strictly isolated
        with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
            bob_ref.read(ref_id, query='TARGET_ROW_42')

        # Session erasure inserts durable tombstone preventing read & future writes
        store.erase(tid, sid)
        with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
            alice_ref.read(ref_id, query='TARGET_ROW_42')
        with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
            alice_ref.capture({'ok': True, 'stdout': big_text}, limit=300)

    def test_postgres_run_execution_log_store_live_concurrency_orphans_and_tombstone(self) -> None:
        store = PostgresRunExecutionLogStore(_PG_DSN)
        self.addCleanup(store.close)
        tid = f'{self.ns}-t2'
        sid = f'{self.ns}-s2'
        rid = f'run-{self.ns}'

        store.begin_run(
            tenant_id=tid,
            principal_id='alice',
            session_id=sid,
            run_id=rid,
            work_order_id='wo-pg-1',
            metadata={'model': 'm'},
        )
        # Concurrent step appends serialize cleanly via pg_advisory_xact_lock with gapless sequences
        barrier = threading.Barrier(6, timeout=10.0)
        errors: list[Exception] = []

        def _append_worker(idx: int) -> None:
            try:
                barrier.wait()
                store.append_step(
                    tenant_id=tid,
                    principal_id='alice',
                    session_id=sid,
                    run_id=rid,
                    kind='tool.started',
                    call_id=f'call-{idx}',
                    tool_name='sandbox_read_file',
                )
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        threads = [threading.Thread(target=_append_worker, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=15.0)
            self.assertFalse(t.is_alive())
        self.assertEqual(errors, [])

        # Complete 4 of 6 calls -> exactly 2 orphan_call_ids remain
        for i in range(4):
            store.append_step(
                tenant_id=tid,
                principal_id='alice',
                session_id=sid,
                run_id=rid,
                kind='tool.completed' if i < 3 else 'tool.failed',
                call_id=f'call-{i}',
                tool_name='sandbox_read_file',
            )
        store.finalize_run(
            tenant_id=tid,
            principal_id='alice',
            session_id=sid,
            run_id=rid,
            status='failed',
            total_tokens=1234,
            checkpoint={'orphan_call_ids': ['call-4', 'call-5']},
            last_error='simulated-crash raw secret detail',
        )
        # Finalize is irreversible
        with self.assertRaisesRegex(ValueError, 'run-log-already-finalized'):
            store.finalize_run(
                tenant_id=tid,
                principal_id='alice',
                session_id=sid,
                run_id=rid,
                status='completed',
                total_tokens=1234,
            )
        rec = store.get_run(tenant_id=tid, principal_id='alice', session_id=sid, run_id=rid)
        self.assertIsNotNone(rec)
        self.assertEqual(rec['status'], 'failed')
        self.assertEqual([st['step_seq'] for st in rec['steps']], list(range(1, 11)))
        started_ids = {st['call_id'] for st in rec['steps'] if st['kind'] == 'tool.started'}
        finished_ids = {st['call_id'] for st in rec['steps'] if st['kind'] in ('tool.completed', 'tool.failed')}
        self.assertEqual(sorted(started_ids - finished_ids), ['call-4', 'call-5'])
        self.assertEqual(rec['checkpoint'].get('orphan_call_ids'), ['call-4', 'call-5'])
        receipt = build_run_recovery_receipt(rec)
        self.assertIn('"error_code":"error-redacted"', receipt)
        self.assertNotIn('raw secret detail', receipt)
        # Cross-principal isolation
        self.assertIsNone(store.get_run(tenant_id=tid, principal_id='bob', session_id=sid, run_id=rid))

        # Session erasure tombstones the session permanently
        store.erase(tid, sid)
        self.assertEqual(store.list_runs(tenant_id=tid, principal_id='alice', session_id=sid), [])
        with self.assertRaisesRegex(ValueError, 'run-log-unavailable'):
            store.begin_run(
                tenant_id=tid,
                principal_id='alice',
                session_id=sid,
                run_id=f'run-after-{self.ns}',
                work_order_id='wo-pg-2',
            )

    def test_postgres_delegation_slot_store_live_contention_expiry_and_crash_isolation(self) -> None:
        store = PostgresDelegationSlotStore(_PG_DSN, lease_ttl_seconds=10.0)
        self.addCleanup(store.close)
        parent_race = f'{self.ns}-parent-race'

        # 8 concurrent threads race for MAX_PARALLEL_SUBAGENTS (3) slots over real pg_advisory_xact_lock!
        barrier = threading.Barrier(8, timeout=10.0)
        acquired: list[str] = []
        denied: list[str] = []
        lock = threading.Lock()

        def _racer() -> None:
            barrier.wait()
            try:
                sid = store.acquire_slot(parent_race, max_concurrent=MAX_PARALLEL_SUBAGENTS, exclusive=False)
                with lock:
                    acquired.append(sid)
            except PermissionError as exc:
                with lock:
                    denied.append(str(exc))

        threads = [threading.Thread(target=_racer) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=15.0)
            self.assertFalse(t.is_alive())
        self.assertEqual(len(acquired), MAX_PARALLEL_SUBAGENTS)
        self.assertEqual(len(denied), 5)

        # Exclusive slot fails while parallel slots are held
        with self.assertRaisesRegex(PermissionError, 'delegation-parent-busy'):
            store.acquire_slot(parent_race, max_concurrent=1, exclusive=True)

        # Cross-replica crash isolation: a fresh store instance (new owner_id) cannot co-acquire
        other_replica = PostgresDelegationSlotStore(_PG_DSN, lease_ttl_seconds=10.0)
        self.addCleanup(other_replica.close)
        store.release_slot(parent_race, acquired.pop())
        with self.assertRaisesRegex(PermissionError, 'delegation-parent-busy'):
            other_replica.acquire_slot(parent_race, max_concurrent=MAX_PARALLEL_SUBAGENTS, exclusive=False)
        for sid in acquired:
            store.release_slot(parent_race, sid)

        # Expired lease CANNOT be revived by refresh_slot_lease on real PostgreSQL!
        exp_store = PostgresDelegationSlotStore(_PG_DSN, lease_ttl_seconds=1.0)
        self.addCleanup(exp_store.close)
        now_box = {'t': 200.0}
        parent_exp = f'{self.ns}-parent-exp'
        with patch('veronica.delegation.time.time', side_effect=lambda: now_box['t']):
            s_exp = exp_store.acquire_slot(parent_exp, max_concurrent=3, exclusive=False)
            now_box['t'] = 200.5
            self.assertTrue(exp_store.refresh_slot_lease(parent_exp, s_exp))
            # Advance past refreshed lease (201.5) -> refresh MUST fail & mark unresolved!
            now_box['t'] = 201.6
            self.assertFalse(exp_store.refresh_slot_lease(parent_exp, s_exp))
            self.assertNotIn((parent_exp, s_exp), exp_store._live_slots)
            with self.assertRaisesRegex(PermissionError, 'delegation-parent-busy'):
                exp_store.acquire_slot(parent_exp, max_concurrent=3, exclusive=False)
            exp_store.release_slot(parent_exp, s_exp)

    def test_postgres_memory_store_live_dual_locks_isolation_secrets_and_tombstones(self) -> None:
        store = PostgresMemoryStore(_PG_DSN)
        self.addCleanup(store.close)
        tid = f'{self.ns}-tmem'
        pid = f'proj-{self.ns}'

        # Secret rejection including JSON array item 65
        import json

        arr_65 = json.dumps([0] * 64 + [{'password': 'live-pg-secret-65'}], separators=(',', ':'))
        with self.assertRaisesRegex(ValueError, 'memory-secret-value-forbidden'):
            store.save_memory(
                tenant_id=tid, principal_id='alice', scope='principal',
                memory_key='sec65', category='workspace_fact', value=arr_65,
            )

        # Concurrent project + principal saves across two principals (verifies dual sorted advisory lock deadlock-freedom!)
        barrier = threading.Barrier(6, timeout=10.0)
        errors: list[Exception] = []

        def _saver(principal: str, idx: int) -> None:
            try:
                barrier.wait()
                store.save_memory(
                    tenant_id=tid,
                    principal_id=principal,
                    scope='project',
                    project_id=pid,
                    memory_key=f'k_{idx}',
                    category='deliverable_standard',
                    value=f'Standard {idx} for {principal}',
                    tags=['pg', f't{idx}'],
                )
            except Exception as exc:  # pragma: no cover
                errors.append(exc)

        workers = [
            threading.Thread(target=_saver, args=('alice' if i < 3 else 'bob', i))
            for i in range(6)
        ]
        for w in workers:
            w.start()
        for w in workers:
            w.join(timeout=15.0)
            self.assertFalse(w.is_alive())
        self.assertEqual(errors, [])

        # H1 parity on real PG: clear_personal_memories deletes ONLY scope='principal', preserving project rows & writability!
        store.save_memory(
            tenant_id=tid, principal_id='alice', scope='principal',
            memory_key='pers_1', category='preference', value='Personal pref',
        )
        self.assertEqual(store.clear_personal_memories(tenant_id=tid, principal_id='alice'), 1)
        self.assertEqual(store.list_memories(tenant_id=tid, principal_id='alice', scope='principal'), [])
        self.assertEqual(len(store.list_memories(tenant_id=tid, principal_id='alice', project_id=pid, scope='project')), 3)
        store.save_memory(
            tenant_id=tid, principal_id='alice', scope='principal',
            memory_key='pers_after_clear', category='preference', value='Still writable after clear',
        )
        store.save_memory(
            tenant_id=tid, principal_id='alice', scope='project', project_id=pid,
            memory_key='proj_after_clear', category='deliverable_standard', value='Project still writable for alice after personal clear',
        )

        # Strict principal isolation
        alice_rows = store.list_memories(tenant_id=tid, principal_id='alice', project_id=pid, scope='project')
        bob_rows = store.list_memories(tenant_id=tid, principal_id='bob', project_id=pid, scope='project')
        self.assertEqual(len(alice_rows), 4)
        self.assertEqual(len(bob_rows), 3)
        self.assertTrue(all('alice' in r['value'] for r in alice_rows))

        # True concurrent save vs project erasure race: zero deadlocks, and post-erase no rows remain!
        pid_race = f'proj-race-{self.ns}'
        race_bar = threading.Barrier(4, timeout=10.0)
        race_unexpected: list[Exception] = []

        def _race_saver(idx: int) -> None:
            try:
                race_bar.wait()
                store.save_memory(
                    tenant_id=tid, principal_id='alice', scope='project', project_id=pid_race,
                    memory_key=f'rk_{idx}', category='workspace_fact', value=f'val {idx}',
                )
            except ValueError as ve:
                if 'memory-project-erased' not in str(ve):
                    race_unexpected.append(ve)
            except Exception as exc:  # pragma: no cover
                race_unexpected.append(exc)

        def _race_eraser() -> None:
            try:
                race_bar.wait()
                store.erase_project_memories(tenant_id=tid, project_id=pid_race)
            except Exception as exc:  # pragma: no cover
                race_unexpected.append(exc)

        r_threads = [threading.Thread(target=_race_saver, args=(i,)) for i in range(3)] + [
            threading.Thread(target=_race_eraser)
        ]
        for rt_th in r_threads:
            rt_th.start()
        for rt_th in r_threads:
            rt_th.join(timeout=15.0)
            self.assertFalse(rt_th.is_alive())
        self.assertEqual(race_unexpected, [])
        self.assertEqual(store.list_memories(tenant_id=tid, principal_id='alice', project_id=pid_race, scope='project'), [])

        # Project erasure removes BOTH principals' project memories & inserts tombstone blocking resurrection!
        erased_n = store.erase_project_memories(tenant_id=tid, project_id=pid)
        self.assertEqual(erased_n, 7)
        self.assertEqual(store.list_memories(tenant_id=tid, principal_id='alice', project_id=pid, scope='project'), [])
        with self.assertRaisesRegex(ValueError, 'memory-project-erased'):
            store.save_memory(
                tenant_id=tid, principal_id='alice', scope='project', project_id=pid,
                memory_key='after_erase', category='preference', value='blocked',
            )

        # Principal erasure inserts principal tombstone
        store.save_memory(
            tenant_id=tid, principal_id='alice', scope='principal',
            memory_key='pref_1', category='preference', value='Prefer concise tables',
        )
        self.assertEqual(store.erase_principal_memories(tenant_id=tid, principal_id='alice'), 2)
        with self.assertRaisesRegex(ValueError, 'memory-principal-erased'):
            store.save_memory(
                tenant_id=tid, principal_id='alice', scope='principal',
                memory_key='pref_2', category='preference', value='blocked',
            )


if __name__ == '__main__':
    unittest.main()
