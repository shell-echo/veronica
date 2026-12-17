"""Integration tests for CT691/CT692 Option A3 `PostgresAgentStoreBundle` & runtime wiring."""

from __future__ import annotations

import asyncio
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import types
from typing import Optional, Tuple
import unittest
from unittest import mock

from veronica.adapters import (
    AgentSessionStorePort,
    AgentStorePort,
    DeterministicStubLlmAdapter,
    LlmCompletionRequest,
    LlmMessage,
    MultiTenantAsgiAdapter,
    PostgresAgentStoreBundle,
    ping_postgres_dsn,
)
from veronica.dependency_lock_verifier import verify_runtime_candidate_lock
from veronica.governed_agent_runner import (
    GovernedAgentLlmRunner,
    verify_agent_audit_snapshot,
)
from veronica.tenant_runtime import (
    AGENT_POSTGRES_DSN_ENV_VAR,
    MultiTenantPlatformRuntime,
)


HAS_ASYNCPG = importlib.util.find_spec('asyncpg') is not None
TEST_PG_DSN = os.environ.get('VERONICA_TEST_POSTGRES_DSN', '').strip()
REPO_ROOT = Path(__file__).resolve().parents[2]


class TestPostgresAgentStoreAdapter(unittest.TestCase):
    def test_port_compliance_dsn_validation_secret_redaction_and_missing_dep_guard(self) -> None:
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            PostgresAgentStoreBundle('', 'tenant-pg')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            PostgresAgentStoreBundle('mysql://user:pass@127.0.0.1/db', 'tenant-pg')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-tenant-id'):
            PostgresAgentStoreBundle('postgresql://user:pass@127.0.0.1:5432/veronica', '../bad')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-timeout'):
            PostgresAgentStoreBundle('postgresql://user:pass@127.0.0.1:5432/veronica', 'tenant-pg', connect_timeout=0)

        secret_pw = 'super-secret-pg-password-999'
        store = PostgresAgentStoreBundle(f'postgresql://veronica:{secret_pw}@127.0.0.1:5432/veronica', 'tenant-pg')
        self.assertIsInstance(store, AgentStorePort)
        self.assertIsInstance(store, AgentSessionStorePort)
        self.assertNotIn(secret_pw, repr(store))
        self.assertIn('postgresql://127.0.0.1:5432/veronica', repr(store))

        if not HAS_ASYNCPG:
            with self.assertRaisesRegex(RuntimeError, 'postgres-asyncpg-dependency-missing'):
                store.get_grant('g-1')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            ping_postgres_dsn('http://127.0.0.1:5432/db')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-timeout'):
            ping_postgres_dsn(f'postgresql://veronica:{secret_pw}@127.0.0.1:5432/veronica', timeout=True)
        for bad_t in (float('nan'), float('inf'), float('-inf'), -1.0, 0.0):
            with self.assertRaisesRegex(ValueError, 'postgres-invalid-timeout'):
                ping_postgres_dsn(f'postgresql://veronica:{secret_pw}@127.0.0.1:5432/veronica', timeout=bad_t)

        # Mocked asyncpg verifies strict int 1 check, conn.close(), and zero driver-error secret leakage in bare stdlib CI.
        closed_calls = []

        class _FakeConn:
            def __init__(self, ret_val):
                self._ret_val = ret_val

            async def fetchval(self, query: str):
                return self._ret_val

            async def close(self):
                closed_calls.append(True)

        fake_dsn = f'postgresql://veronica:{secret_pw}@127.0.0.1:5432/veronica'
        for non_int_one in (True, 2, '1', None):
            fake_mod = types.ModuleType('asyncpg')

            async def _fake_connect(*, dsn, timeout, _v=non_int_one):
                return _FakeConn(_v)

            fake_mod.connect = _fake_connect  # type: ignore[attr-defined]
            with mock.patch.dict(sys.modules, {'asyncpg': fake_mod}):
                self.assertEqual(ping_postgres_dsn(fake_dsn, timeout=1.0), (False, 'postgres-unreachable'))
        self.assertEqual(len(closed_calls), 4)

        fake_ok_mod = types.ModuleType('asyncpg')

        async def _fake_connect_ok(*, dsn, timeout):
            return _FakeConn(1)

        fake_ok_mod.connect = _fake_connect_ok  # type: ignore[attr-defined]
        with mock.patch.dict(sys.modules, {'asyncpg': fake_ok_mod}):
            self.assertEqual(ping_postgres_dsn(fake_dsn, timeout=1.0), (True, 'ok'))
        self.assertEqual(len(closed_calls), 5)

        fake_err_mod = types.ModuleType('asyncpg')

        async def _fake_connect_err(*, dsn, timeout):
            raise RuntimeError(f'connection failed for {dsn}')

        fake_err_mod.connect = _fake_connect_err  # type: ignore[attr-defined]
        with mock.patch.dict(sys.modules, {'asyncpg': fake_err_mod}):
            ok_err, reason_err = ping_postgres_dsn(fake_dsn, timeout=1.0)
            self.assertFalse(ok_err)
            self.assertEqual(reason_err, 'postgres-unreachable')
            self.assertNotIn(secret_pw, reason_err)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(('127.0.0.1', 0))
            closed_port = sock.getsockname()[1]
        ok_ping, reason_ping = ping_postgres_dsn(
            f'postgresql://veronica:{secret_pw}@127.0.0.1:{closed_port}/veronica',
            timeout=1.0,
        )
        self.assertFalse(ok_ping)
        self.assertIn(reason_ping, ('postgres-asyncpg-dependency-missing', 'postgres-unreachable'))
        self.assertNotIn(secret_pw, reason_ping)

        # Deterministic signed int32 advisory lock key derivation + SQLite symmetry hook.
        from veronica.adapters.postgres_store_boundary import _advisory_lock_keys
        from veronica.adapters import SqliteAgentStoreBundle

        k_a1 = _advisory_lock_keys('veronica:pg:tenant:tenant-a')
        k_a2 = _advisory_lock_keys('veronica:pg:tenant:tenant-a')
        k_b = _advisory_lock_keys('veronica:pg:tenant:tenant-b')
        self.assertEqual(k_a1, k_a2)
        self.assertNotEqual(k_a1, k_b)
        for v in (*k_a1, *k_b):
            self.assertIs(type(v), int)
            self.assertGreaterEqual(v, -(2**31))
            self.assertLess(v, 2**31)
        with tempfile.TemporaryDirectory() as td_sq:
            sq = SqliteAgentStoreBundle(Path(td_sq))
            try:
                with sq.tenant_operation_lock():
                    with sq.tenant_operation_lock():
                        self.assertEqual(sq.list_grants(principal_id='p1'), [])
            finally:
                sq.close()

        # Mocked asyncpg unit tests covering CT707 paths in bare stdlib CI:
        #   - _init_schemas pg_advisory_xact_lock
        #   - tenant_operation_lock re-entrancy & unlock-on-exception
        #   - bounded pg_try_advisory_lock timeout (no orphan lock, depth remains 0)
        #   - fail-closed _drop_connection when pg_advisory_unlock returns False or raises
        #   - issue_grant sqlstate 23505 -> ValueError('agent-grant-already-exists:...')
        #   - export_store_audit_stats readonly=True, isolation='repeatable_read'
        events: list = []

        class _MockTx:
            def __init__(self, kwargs: dict) -> None:
                self._kwargs = kwargs

            async def __aenter__(self):
                events.append(('tx_enter', dict(self._kwargs)))
                return self

            async def __aexit__(self, exc_type, exc, tb):
                events.append(('tx_exit', exc_type is not None))
                return False

        class _MockPgConn:
            def __init__(self, *, try_lock_ret: bool = True, unlock_ret: object = True, dup_insert: bool = False) -> None:
                self.try_lock_ret = try_lock_ret
                self.unlock_ret = unlock_ret
                self.dup_insert = dup_insert
                self.closed = False

            def transaction(self, **kwargs):
                return _MockTx(kwargs)

            async def execute(self, sql: str, *args):
                events.append(('execute', ' '.join(sql.split())[:60], args))
                if self.dup_insert and 'INSERT INTO bp03_agent_grants' in sql:
                    err = RuntimeError('duplicate key')
                    err.sqlstate = '23505'  # type: ignore[attr-defined]
                    raise err
                return 'OK'

            async def fetchrow(self, sql: str, *args):
                events.append(('fetchrow', ' '.join(sql.split())[:60], args))
                return None

            async def fetch(self, sql: str, *args):
                events.append(('fetch', ' '.join(sql.split())[:60], args))
                return []

            async def fetchval(self, sql: str, *args):
                events.append(('fetchval', sql, args))
                if 'pg_try_advisory_lock' in sql:
                    return self.try_lock_ret
                if 'pg_advisory_unlock' in sql:
                    if isinstance(self.unlock_ret, Exception):
                        raise self.unlock_ret
                    return self.unlock_ret
                return 0

            async def close(self):
                self.closed = True
                events.append(('close',))

        created_conns: list = []

        def _make_mock_asyncpg(conn_factory):
            m = types.ModuleType('asyncpg')

            async def _conn(*, dsn, timeout):
                c = conn_factory()
                created_conns.append(c)
                return c

            m.connect = _conn  # type: ignore[attr-defined]
            return m

        # (a) Schema xact lock + re-entrant advisory lock + unlock on exception + repeatable_read + 23505 mapping
        mock_mod_a = _make_mock_asyncpg(lambda: _MockPgConn(try_lock_ret=True, unlock_ret=True, dup_insert=True))
        with mock.patch.dict(sys.modules, {'asyncpg': mock_mod_a}):
            b_mock = PostgresAgentStoreBundle(fake_dsn, 'tenant-mock-a', connect_timeout=1.0)
            try:
                with b_mock.tenant_operation_lock():
                    with b_mock.tenant_operation_lock():
                        stats = b_mock.export_store_audit_stats()
                        self.assertEqual(stats['grant_count'], 0)
                try_calls = [e for e in events if e[0] == 'fetchval' and 'pg_try_advisory_lock' in e[1]]
                unlock_calls = [e for e in events if e[0] == 'fetchval' and 'pg_advisory_unlock' in e[1]]
                self.assertEqual(len(try_calls), 1)
                self.assertEqual(len(unlock_calls), 1)
                self.assertTrue(any(e[0] == 'execute' and 'pg_advisory_xact_lock' in e[1] for e in events))
                self.assertIn(('tx_enter', {'readonly': True, 'isolation': 'repeatable_read'}), events)

                with self.assertRaisesRegex(RuntimeError, 'inner-boom'):
                    with b_mock.tenant_operation_lock():
                        raise RuntimeError('inner-boom')
                unlock_calls_after = [e for e in events if e[0] == 'fetchval' and 'pg_advisory_unlock' in e[1]]
                self.assertEqual(len(unlock_calls_after), 2)
                self.assertEqual(b_mock._advisory_lock_depth, 0)

                with self.assertRaisesRegex(ValueError, 'agent-grant-already-exists:g-dup'):
                    b_mock.issue_grant(
                        grant_id='g-dup',
                        tenant_id='tenant-mock-a',
                        principal_id='p1',
                        allowed_models=['gpt-4o-mini'],
                        budget_token_limit=100,
                        max_tokens_per_call=50,
                    )
            finally:
                b_mock.close()

        # (b) Bounded lock-wait timeout: raises TimeoutError cleanly without orphaning lock or breaking conn
        mock_mod_to = _make_mock_asyncpg(lambda: _MockPgConn(try_lock_ret=False, unlock_ret=True))
        with mock.patch.dict(sys.modules, {'asyncpg': mock_mod_to}):
            b_to = PostgresAgentStoreBundle(fake_dsn, 'tenant-mock-to', connect_timeout=1.0)
            try:
                with self.assertRaisesRegex(TimeoutError, 'postgres-advisory-lock-timeout'):
                    with b_to.tenant_operation_lock(wait_timeout=0.05):
                        pass
                self.assertEqual(b_to._advisory_lock_depth, 0)
                self.assertIsNotNone(b_to._conn)
                self.assertFalse(created_conns[-1].closed)
            finally:
                b_to.close()

        # (c) Unlock returning False or raising must fail-closed by disconnecting session so Postgres drops lock
        for bad_unlock in (False, RuntimeError('unlock-network-fail')):
            mock_mod_ul = _make_mock_asyncpg(lambda _u=bad_unlock: _MockPgConn(try_lock_ret=True, unlock_ret=_u))
            with mock.patch.dict(sys.modules, {'asyncpg': mock_mod_ul}):
                b_ul = PostgresAgentStoreBundle(fake_dsn, 'tenant-mock-ul', connect_timeout=1.0)
                try:
                    with b_ul.tenant_operation_lock():
                        pass
                    self.assertEqual(b_ul._advisory_lock_depth, 0)
                    self.assertIsNone(b_ul._conn)
                    self.assertTrue(created_conns[-1].closed)
                finally:
                    b_ul.close()

        # (d) Transient connect & _init_schemas failures inside _ensure_connected must clean up
        #     loop/thread/conn without self-deadlock and WITHOUT permanently setting _closed=True,
        #     so the same store instance recovers cleanly once PostgreSQL comes back online (CT711).
        fail_conn_mod = types.ModuleType('asyncpg')
        connect_attempts = [0]

        class _InitFailConn(_MockPgConn):
            async def execute(self, sql: str, *args):
                if 'pg_advisory_xact_lock' in sql:
                    raise ConnectionResetError('schema-init-boom')
                return await super().execute(sql, *args)

        async def _flaky_connect(*, dsn, timeout):
            connect_attempts[0] += 1
            if connect_attempts[0] == 1:
                raise ConnectionRefusedError('connect-boom')
            if connect_attempts[0] == 2:
                c = _InitFailConn(try_lock_ret=True, unlock_ret=True)
                created_conns.append(c)
                return c
            c = _MockPgConn(try_lock_ret=True, unlock_ret=True)
            created_conns.append(c)
            return c

        fail_conn_mod.connect = _flaky_connect  # type: ignore[attr-defined]
        with mock.patch.dict(sys.modules, {'asyncpg': fail_conn_mod}):
            b_cf = PostgresAgentStoreBundle(fake_dsn, 'tenant-mock-cf', connect_timeout=1.0)
            try:
                with self.assertRaisesRegex(ConnectionRefusedError, 'connect-boom'):
                    b_cf.get_grant('g-1')
                self.assertFalse(b_cf._closed)
                self.assertIsNone(b_cf._conn)
                self.assertIsNone(b_cf._loop)
                self.assertIsNone(b_cf._thread)
                # Second attempt fails during _init_schemas(): must still clean up and stay recoverable.
                with self.assertRaisesRegex(ConnectionResetError, 'schema-init-boom'):
                    b_cf.get_grant('g-1')
                self.assertFalse(b_cf._closed)
                self.assertIsNone(b_cf._conn)
                self.assertIsNone(b_cf._loop)
                self.assertIsNone(b_cf._thread)
                # Third attempt succeeds once Postgres is healthy.
                self.assertIsNone(b_cf.get_grant('g-1'))
                self.assertEqual(connect_attempts[0], 3)
                self.assertIsNotNone(b_cf._conn)
            finally:
                b_cf.close()
                self.assertTrue(b_cf._closed)

        # (e) Graceful conn.close() failure during _drop_connection must invoke conn.terminate() fallback
        terminated_calls: list = []

        class _FailCloseConn(_MockPgConn):
            async def close(self):
                raise RuntimeError('close-interface-error')

            def terminate(self):
                terminated_calls.append(True)

        mock_mod_term = _make_mock_asyncpg(lambda: _FailCloseConn(try_lock_ret=True, unlock_ret=False))
        with mock.patch.dict(sys.modules, {'asyncpg': mock_mod_term}):
            b_term = PostgresAgentStoreBundle(fake_dsn, 'tenant-mock-term', connect_timeout=1.0)
            try:
                with b_term.tenant_operation_lock():
                    pass
                self.assertIsNone(b_term._conn)
                self.assertEqual(len(terminated_calls), 1)
            finally:
                b_term.close()

        # (f)-(k) CT711 Postgres failover auto-reconnect, classification matrix & mid-lock fail-closed invariants.
        import concurrent.futures
        from veronica.adapters.postgres_store_boundary import _is_stale_connection_error

        class ConnectionDoesNotExistError(Exception):
            pass

        class InterfaceError(Exception):
            pass

        # Classification matrix (negative & positive, identical across Python 3.9 and 3.13)
        for non_stale in (
            TimeoutError('postgres-advisory-lock-timeout'),
            asyncio.TimeoutError(),
            concurrent.futures.TimeoutError(),
            socket.timeout('timed out'),
            KeyboardInterrupt(),
            SystemExit(1),
            PermissionError('agent-grant-principal-mismatch'),
            FileNotFoundError('unrelated-file'),
            ValueError('agent-grant-not-found:g1'),
            InterfaceError('bad query arguments'),
        ):
            self.assertFalse(_is_stale_connection_error(non_stale, None), f'unexpectedly stale: {non_stale!r}')
        sql_cancel = RuntimeError('query_canceled')
        sql_cancel.sqlstate = '57014'  # type: ignore[attr-defined]
        self.assertFalse(_is_stale_connection_error(sql_cancel, None))

        for stale_exc in (
            ConnectionDoesNotExistError('closed'),
            ConnectionResetError('reset'),
            EOFError('eof'),
            InterfaceError('connection is closed'),
        ):
            self.assertTrue(_is_stale_connection_error(stale_exc, None), f'expected stale: {stale_exc!r}')
        for stale_state in ('08006', '57P01', '57P02', '57P03'):
            err_st = RuntimeError('pg-err')
            err_st.sqlstate = stale_state  # type: ignore[attr-defined]
            self.assertTrue(_is_stale_connection_error(err_st, None))

        class _FailoverConn(_MockPgConn):
            def __init__(
                self,
                *,
                fail_next_lock: bool = False,
                fail_next_read: bool = False,
                fail_next_write: bool = False,
                fail_next_fetch: bool = False,
                grant_row: Optional[dict] = None,
            ) -> None:
                super().__init__(try_lock_ret=True, unlock_ret=True)
                self.fail_next_lock = fail_next_lock
                self.fail_next_read = fail_next_read
                self.fail_next_write = fail_next_write
                self.fail_next_fetch = fail_next_fetch
                self.grant_row = grant_row

            def is_closed(self) -> bool:
                return self.closed

            async def fetchval(self, sql: str, *args):
                if 'pg_try_advisory_lock' in sql and self.fail_next_lock:
                    self.fail_next_lock = False
                    raise ConnectionDoesNotExistError('connection was closed in the middle of operation')
                return await super().fetchval(sql, *args)

            async def fetchrow(self, sql: str, *args):
                if self.fail_next_read:
                    self.fail_next_read = False
                    raise ConnectionResetError('peer reset')
                if self.grant_row is not None and 'bp03_agent_grants' in sql and len(args) >= 2 and args[1] == 'g-x':
                    return self.grant_row
                return await super().fetchrow(sql, *args)

            async def fetch(self, sql: str, *args):
                if self.fail_next_fetch:
                    self.fail_next_fetch = False
                    raise ConnectionDoesNotExistError('half-open mid-lock disconnect')
                return await super().fetch(sql, *args)

            async def execute(self, sql: str, *args):
                if self.fail_next_write and 'INSERT INTO bp03_agent_grants' in sql:
                    self.fail_next_write = False
                    raise ConnectionDoesNotExistError('lost during write')
                return await super().execute(sql, *args)

        # (f) Proactive reconnect when cached asyncpg connection reports is_closed() == True
        f_conns: list = []
        mod_f = _make_mock_asyncpg(lambda: (f_conns.append(_FailoverConn()) or f_conns[-1]))
        with mock.patch.dict(sys.modules, {'asyncpg': mod_f}):
            bf = PostgresAgentStoreBundle(fake_dsn, 'tenant-ct711-f', connect_timeout=1.0)
            try:
                with bf.tenant_operation_lock():
                    self.assertEqual(bf.export_store_audit_stats()['grant_count'], 0)
                self.assertEqual(len(f_conns), 1)
                f_conns[0].closed = True
                with bf.tenant_operation_lock():
                    self.assertEqual(bf.export_store_audit_stats()['grant_count'], 0)
                self.assertEqual(len(f_conns), 2)
                self.assertIs(bf._conn, f_conns[1])
            finally:
                bf.close()

        # (g) Half-open stale socket on tenant_operation_lock() at depth==0 retries at most once (2 total attempts)
        g_conns: list = []

        def _g_factory():
            c = _FailoverConn(fail_next_lock=(len(g_conns) == 0))
            g_conns.append(c)
            return c

        mod_g = _make_mock_asyncpg(_g_factory)
        with mock.patch.dict(sys.modules, {'asyncpg': mod_g}):
            bg = PostgresAgentStoreBundle(fake_dsn, 'tenant-ct711-g', connect_timeout=1.0)
            try:
                with bg.tenant_operation_lock():
                    self.assertEqual(bg.export_store_audit_stats()['grant_count'], 0)
                self.assertEqual(len(g_conns), 2)
                self.assertTrue(g_conns[0].closed)
                self.assertIs(bg._conn, g_conns[1])
            finally:
                bg.close()

        # Persistent stale disconnect on tenant_operation_lock() must stop after exactly 2 attempts
        g_persist: list = []
        mod_gp = _make_mock_asyncpg(lambda: (g_persist.append(_FailoverConn(fail_next_lock=True)) or g_persist[-1]))
        with mock.patch.dict(sys.modules, {'asyncpg': mod_gp}):
            bgp = PostgresAgentStoreBundle(fake_dsn, 'tenant-ct711-gp', connect_timeout=1.0)
            try:
                with self.assertRaises(ConnectionDoesNotExistError):
                    with bgp.tenant_operation_lock():
                        pass
                self.assertEqual(len(g_persist), 2)
                self.assertIsNone(bgp._conn)
                self.assertFalse(bgp._closed)
            finally:
                bgp.close()

        # (h) Mid-lock (depth > 0) disconnect — both is_closed()==True AND half-open query failure —
        #     must fail-closed without silently reconnecting or losing the advisory lock.
        h_conns: list = []
        mod_h = _make_mock_asyncpg(lambda: (h_conns.append(_FailoverConn()) or h_conns[-1]))
        with mock.patch.dict(sys.modules, {'asyncpg': mod_h}):
            bh = PostgresAgentStoreBundle(fake_dsn, 'tenant-ct711-h', connect_timeout=1.0)
            try:
                with self.assertRaisesRegex(ConnectionError, 'postgres-advisory-lock-connection-lost'):
                    with bh.tenant_operation_lock():
                        h_conns[0].closed = True
                        bh.export_store_audit_stats()
                self.assertEqual(bh._advisory_lock_depth, 0)
                self.assertIsNone(bh._conn)
                self.assertEqual(len(h_conns), 1)
                # Half-open mid-lock disconnect inside _run_db_op(idempotent_read=True) must NOT retry
                with self.assertRaises(ConnectionDoesNotExistError):
                    with bh.tenant_operation_lock():
                        h_conns[1].fail_next_fetch = True
                        bh.export_store_audit_stats()
                self.assertEqual(bh._advisory_lock_depth, 0)
                self.assertEqual(len(h_conns), 2)
                # Subsequent request succeeds cleanly
                with bh.tenant_operation_lock():
                    self.assertEqual(bh.export_store_audit_stats()['grant_count'], 0)
            finally:
                bh.close()

        # (i) Direct read outside lock auto-reconnects once (bounded to 2 attempts); direct write drops dead conn
        #     and NEVER retries; direct revoke_grant PermissionError MUST NOT tear down healthy connection.
        i_conns: list = []

        def _i_factory():
            idx = len(i_conns)
            c = _FailoverConn(
                fail_next_read=(idx == 0),
                fail_next_write=(idx == 1),
                grant_row={
                    'tenant_id': 'tenant-ct711-i',
                    'principal_id': 'owner-p',
                    'allowed_models_json': '["gpt-4o-mini"]',
                    'budget_token_limit': 100,
                    'max_tokens_per_call': 50,
                    'state': 'active',
                },
            )
            i_conns.append(c)
            return c

        mod_i = _make_mock_asyncpg(_i_factory)
        with mock.patch.dict(sys.modules, {'asyncpg': mod_i}):
            bi = PostgresAgentStoreBundle(fake_dsn, 'tenant-ct711-i', connect_timeout=1.0)
            try:
                # Direct read recovers transparently (conn 0 -> conn 1)
                self.assertIsNotNone(bi.get_grant('g-x'))
                self.assertEqual(len(i_conns), 2)
                # PermissionError on direct revoke_grant MUST preserve the healthy connection (conn 1)
                with self.assertRaisesRegex(PermissionError, 'agent-grant-principal-mismatch'):
                    bi.revoke_grant(
                        grant_id='g-x',
                        caller_tenant_id='tenant-ct711-i',
                        caller_principal_id='other-p',
                        allow_tenant_admin_override=False,
                    )
                self.assertIs(bi._conn, i_conns[1])
                self.assertFalse(i_conns[1].closed)
                # Direct write fails without silent replay and drops conn 1
                with self.assertRaises(ConnectionDoesNotExistError):
                    bi.issue_grant(
                        grant_id='g-no-retry',
                        tenant_id='tenant-ct711-i',
                        principal_id='p1',
                        allowed_models=['gpt-4o-mini'],
                        budget_token_limit=100,
                        max_tokens_per_call=50,
                    )
                self.assertEqual(len(i_conns), 2)
                self.assertIsNone(bi._conn)
                # Next explicit write opens conn 2 and succeeds cleanly
                bi.issue_grant(
                    grant_id='g-no-retry',
                    tenant_id='tenant-ct711-i',
                    principal_id='p1',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=100,
                    max_tokens_per_call=50,
                )
                self.assertEqual(len(i_conns), 3)
            finally:
                bi.close()

        # (j) CT716 mocked-asyncpg PostgresAgentStoreBundle session create/append/list/get/delete (BP03R2)
        class _SessionMockConn(_MockPgConn):
            def __init__(self, *, on_insert_entry=None) -> None:
                super().__init__(try_lock_ret=True, unlock_ret=True)
                self.sessions: dict = {}
                self.messages: list = []
                self.entries: list = []
                self.update_sqls: list = []
                self._on_insert_entry = on_insert_entry

            def transaction(self, **kwargs):
                conn_ref = self

                class _RollbackTx:
                    async def __aenter__(self_tx):
                        self_tx._snap = (
                            copy.deepcopy(conn_ref.sessions),
                            copy.deepcopy(conn_ref.messages),
                            copy.deepcopy(conn_ref.entries),
                        )
                        return self_tx

                    async def __aexit__(self_tx, exc_type, exc, tb):
                        if exc_type is not None:
                            conn_ref.sessions, conn_ref.messages, conn_ref.entries = self_tx._snap
                        return False

                return _RollbackTx()

            async def execute(self, sql: str, *args):
                s = ' '.join(sql.split())
                if 'INSERT INTO bp01_agent_sessions' in s:
                    tid, sid, pid, gid, sp = args
                    if (tid, sid) in self.sessions:
                        err = RuntimeError('dup')
                        err.sqlstate = '23505'  # type: ignore[attr-defined]
                        raise err
                    self.sessions[(tid, sid)] = {
                        'tenant_id': tid, 'session_id': sid, 'principal_id': pid, 'grant_id': gid,
                        'state': 'active', 'system_prompt': sp, 'erased_message_count': 0,
                        'deleted_by_principal_id': '', 'deleted_reason': '', 'tombstone_digest': '',
                        'active_leaf_id': None, 'version': 1, 'deletion_state': 'active', 'erasure_proof_version': 0,
                        'active_turn_exec_id': '', 'active_turn_lease_until': 0.0,
                    }
                    return 'OK'
                if 'INSERT INTO bp01_agent_session_entries' in s:
                    tid, sid, eid, peid, ekind, turn_id, role, content, tcid, tcs, rc, model_val, cseq = args
                    if callable(self._on_insert_entry):
                        self._on_insert_entry(eid)
                    self.entries.append({
                        'tenant_id': tid, 'session_id': sid, 'entry_id': eid, 'parent_entry_id': peid,
                        'entry_kind': ekind, 'turn_id': turn_id, 'role': role, 'content': content,
                        'tool_call_id': tcid, 'tool_calls_json': tcs, 'reasoning_content': rc,
                        'model': model_val, 'created_seq': cseq,
                    })
                    return 'OK'
                if 'UPDATE bp01_agent_sessions' in s and "SET active_turn_exec_id = '', active_turn_lease_until = 0.0 WHERE" in s:
                    tid, sid, exec_id = args
                    row = self.sessions.get((tid, sid))
                    if row is not None and row.get('active_turn_exec_id') == exec_id:
                        row['active_turn_exec_id'] = ''
                        row['active_turn_lease_until'] = 0.0
                    return 'OK'
                if 'DELETE FROM bp01_tool_call_claims' in s or 'UPDATE bp01_agent_run_intents' in s:
                    return 'OK'
                if 'UPDATE bp01_agent_sessions' in s and "SET state = 'deleting'" in s:
                    tid, sid, erased, by_p, reason = args
                    row = self.sessions[(tid, sid)]
                    row.update({
                        'state': 'deleting', 'deletion_state': 'deleting', 'active_leaf_id': None,
                        'system_prompt': '', 'erased_message_count': erased,
                        'deleted_by_principal_id': by_p, 'deleted_reason': reason,
                    })
                    return 'OK'
                if 'DELETE FROM bp01_agent_session_messages' in s:
                    if args:
                        tid, sid = args
                        self.messages = [m for m in self.messages if not (m['tenant_id'] == tid and m['session_id'] == sid)]
                    return 'OK'
                if 'DELETE FROM bp01_agent_session_entries' in s:
                    tid, sid = args
                    self.entries = [e for e in self.entries if not (e['tenant_id'] == tid and e['session_id'] == sid)]
                    return 'OK'
                if 'UPDATE bp01_agent_sessions' in s and "SET state = 'deleted'" in s:
                    tid, sid, erased, by_p, reason, tomb, last_v, del_entries = args
                    row = self.sessions[(tid, sid)]
                    row.update({
                        'state': 'deleted', 'deletion_state': 'deleted', 'active_leaf_id': None,
                        'active_turn_exec_id': '', 'active_turn_lease_until': 0.0,
                        'version': last_v, 'system_prompt': '', 'erased_message_count': erased,
                        'deleted_entry_count': del_entries,
                        'deleted_by_principal_id': by_p, 'deleted_reason': reason, 'tombstone_digest': tomb,
                        'erasure_proof_version': 2,
                    })
                    return 'OK'
                if 'WHERE tenant_id = $1 AND session_id = $2 AND deletion_state =' in s:
                    tid, sid, erased, by_p, reason = args
                    row = self.sessions.get((tid, sid))
                    if row is not None:
                        row.update({
                            'state': 'deleting', 'deletion_state': 'deleting', 'active_leaf_id': None,
                            'system_prompt': '', 'erased_message_count': erased,
                            'deleted_by_principal_id': by_p, 'deleted_reason': reason,
                        })
                    return 'UPDATE 1'
                return await super().execute(sql, *args)

            async def fetchrow(self, sql: str, *args):
                s = ' '.join(sql.split())
                if 'UPDATE bp01_agent_sessions SET active_turn_exec_id = $3, active_turn_lease_until = $4' in s:
                    tid, sid, exec_id, lease_exp, exp_v, exp_leaf = args
                    row = self.sessions.get((tid, sid))
                    if row is None or row['state'] != 'active' or row['deletion_state'] != 'active':
                        return None
                    if row['version'] != exp_v or row['active_leaf_id'] != exp_leaf:
                        return None
                    row['active_turn_exec_id'] = exec_id
                    row['active_turn_lease_until'] = float(lease_exp)
                    return {'session_id': sid}
                if 'UPDATE bp01_agent_sessions SET active_leaf_id =' in s:
                    self.update_sqls.append(s)
                    stmt_now = float(time.time())
                    if 'active_turn_exec_id = $7' in s:
                        assert 'EXTRACT(EPOCH FROM clock_timestamp())' in s, s
                        assert "active_turn_exec_id <> ''" in s, s
                        tid, sid, leaf, new_v, exp_v, exp_leaf, exec_id = args
                        row = self.sessions.get((tid, sid))
                        if row is None or row['state'] != 'active' or row['deletion_state'] != 'active':
                            return None
                        if row['version'] != exp_v or row['active_leaf_id'] != exp_leaf:
                            return None
                        if not exec_id or row.get('active_turn_exec_id') != exec_id or float(row.get('active_turn_lease_until') or 0.0) <= stmt_now:
                            return None
                    elif 'clock_timestamp()' in s:
                        tid, sid, leaf, new_v, exp_v, exp_leaf = args
                        row = self.sessions.get((tid, sid))
                        if row is None or row['state'] != 'active' or row['deletion_state'] != 'active':
                            return None
                        if row['version'] != exp_v or row['active_leaf_id'] != exp_leaf:
                            return None
                        if row.get('active_turn_exec_id') and float(row.get('active_turn_lease_until') or 0.0) > stmt_now:
                            return None
                    elif len(args) == 7:
                        tid, sid, leaf, new_v, exp_v, exp_leaf, now_val = args
                        row = self.sessions.get((tid, sid))
                        if row is None or row['state'] != 'active' or row['deletion_state'] != 'active':
                            return None
                        if row['version'] != exp_v or row['active_leaf_id'] != exp_leaf:
                            return None
                        if row.get('active_turn_exec_id') and float(row.get('active_turn_lease_until') or 0.0) > float(now_val):
                            return None
                    else:
                        tid, sid, leaf, new_v, exp_v, exp_leaf = args
                        row = self.sessions.get((tid, sid))
                        if row is None or row['state'] != 'active' or row['deletion_state'] != 'active':
                            return None
                        if row['version'] != exp_v or row['active_leaf_id'] != exp_leaf:
                            return None
                    row['active_leaf_id'] = leaf
                    row['version'] = new_v
                    row['active_turn_exec_id'] = ''
                    row['active_turn_lease_until'] = 0.0
                    return {'session_id': sid}
                if 'FROM bp01_agent_session_entries' in s:
                    tid, sid, eid = args
                    for e in self.entries:
                        if e['tenant_id'] == tid and e['session_id'] == sid and e['entry_id'] == eid:
                            return e
                    return None
                if 'FROM bp01_agent_sessions' in s:
                    return self.sessions.get((args[0], args[1]))
                return await super().fetchrow(sql, *args)

            async def fetchval(self, sql: str, *args):
                s = ' '.join(sql.split())
                if 'COUNT(*) FROM bp01_agent_session_messages' in s:
                    tid, sid = args
                    return sum(1 for m in self.messages if m['tenant_id'] == tid and m['session_id'] == sid)
                if 'COUNT(*) FROM bp01_agent_session_entries' in s:
                    tid, sid = args
                    return sum(1 for e in self.entries if e['tenant_id'] == tid and e['session_id'] == sid)
                if 'COALESCE(MAX(created_seq), 0) FROM bp01_agent_session_entries' in s:
                    tid, sid = args
                    vals = [int(e['created_seq']) for e in self.entries if e['tenant_id'] == tid and e['session_id'] == sid]
                    return max(vals) if vals else 0
                return await super().fetchval(sql, *args)

            async def fetch(self, sql: str, *args):
                s = ' '.join(sql.split())
                if 'FROM bp01_agent_sessions s' in s:
                    tid = args[0]
                    pid = args[1] if len(args) > 1 else None
                    out = []
                    for row in sorted(self.sessions.values(), key=lambda r: r['session_id']):
                        if row['tenant_id'] != tid:
                            continue
                        if pid is not None and row['principal_id'] != pid:
                            continue
                        cnt = sum(1 for e in self.entries if e['tenant_id'] == tid and e['session_id'] == row['session_id'])
                        out.append(dict(row, msg_cnt=cnt))
                    return out
                if 'FROM bp01_agent_session_entries' in s:
                    tid, sid = args
                    return [e for e in self.entries if e['tenant_id'] == tid and e['session_id'] == sid]
                if 'FROM bp01_agent_session_messages' in s:
                    tid, sid = args
                    return [m for m in self.messages if m['tenant_id'] == tid and m['session_id'] == sid]
                return await super().fetch(sql, *args)

        mod_sess = _make_mock_asyncpg(lambda: _SessionMockConn())
        with mock.patch.dict(sys.modules, {'asyncpg': mod_sess}):
            bs = PostgresAgentStoreBundle(fake_dsn, 'tenant-pg-sess', connect_timeout=1.0)
            try:
                created_s = bs.create_session(
                    session_id='s-pg-1', tenant_id='tenant-pg-sess', principal_id='p1', grant_id='g1', system_prompt='PG_SYS'
                )
                self.assertEqual(created_s['state'], 'active')
                cnt_after = bs.append_session_messages(
                    session_id='s-pg-1', tenant_id='tenant-pg-sess',
                    messages=[{'role': 'user', 'content': 'hello pg'}, {'role': 'assistant', 'content': 'hi pg'}],
                )
                self.assertEqual(cnt_after, 2)
                self.assertEqual(len(bs.list_session_messages('s-pg-1')), 2)

                # Mock PG CAS slot fencing, legacy-append protection, empty execution_id rejection,
                # and mid-transaction clock_timestamp() lease expiry rollback.
                tree1 = bs.get_session_tree(session_id='s-pg-1', caller_tenant_id='tenant-pg-sess', caller_principal_id='p1')
                v1 = int(tree1['version'])
                leaf1 = tree1['active_leaf_id']
                for bad_eid in ('', '   ', '\t\n'):
                    with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                        bs.acquire_session_turn_slot(
                            session_id='s-pg-1',
                            caller_tenant_id='tenant-pg-sess',
                            caller_principal_id='p1',
                            expected_version=v1,
                            expected_active_leaf_id=leaf1,
                            execution_id=bad_eid,
                            lease_expires_at=time.time() + 10.0,
                        )
                    with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                        bs.release_session_turn_slot(session_id='s-pg-1', execution_id=bad_eid)
                    with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                        bs.append_session_entries_cas(
                            session_id='s-pg-1',
                            tenant_id='tenant-pg-sess',
                            expected_version=v1,
                            expected_active_leaf_id=leaf1,
                            entries=[{'role': 'user', 'content': 'bad-exec', 'tool_calls': []}],
                            execution_id=bad_eid,
                        )
                    self.assertFalse(
                        bs.verify_session_turn_slot(session_id='s-pg-1', execution_id=bad_eid, expected_version=v1)
                    )
                bs.acquire_session_turn_slot(
                    session_id='s-pg-1',
                    caller_tenant_id='tenant-pg-sess',
                    caller_principal_id='p1',
                    expected_version=v1,
                    expected_active_leaf_id=leaf1,
                    execution_id='pg-slot-pre-expired',
                    lease_expires_at=time.time() - 5.0,
                )
                self.assertFalse(
                    bs.verify_session_turn_slot(
                        session_id='s-pg-1', execution_id='pg-slot-pre-expired', expected_version=v1
                    )
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    bs.append_session_entries_cas(
                        session_id='s-pg-1',
                        tenant_id='tenant-pg-sess',
                        expected_version=v1,
                        expected_active_leaf_id=leaf1,
                        entries=[{'role': 'user', 'content': 'pre-expired-slot', 'tool_calls': []}],
                        execution_id='pg-slot-pre-expired',
                    )
                bs.release_session_turn_slot(session_id='s-pg-1', execution_id='pg-slot-pre-expired')
                bs.acquire_session_turn_slot(
                    session_id='s-pg-1',
                    caller_tenant_id='tenant-pg-sess',
                    caller_principal_id='p1',
                    expected_version=v1,
                    expected_active_leaf_id=leaf1,
                    execution_id='pg-slot-active',
                    lease_expires_at=time.time() + 30.0,
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    bs.append_session_messages(
                        session_id='s-pg-1',
                        tenant_id='tenant-pg-sess',
                        messages=[{'role': 'user', 'content': 'blocked-by-active-slot'}],
                    )
                bs.release_session_turn_slot(session_id='s-pg-1', execution_id='pg-slot-active')
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    bs.append_session_entries_cas(
                        session_id='s-pg-1',
                        tenant_id='tenant-pg-sess',
                        expected_version=v1,
                        expected_active_leaf_id=leaf1,
                        entries=[{'role': 'user', 'content': 'stale-pg-released', 'tool_calls': []}],
                        execution_id='pg-slot-active',
                    )
                cas_conn = created_conns[-1]
                entries_before_mid = len(bs.get_session_tree(session_id='s-pg-1', caller_tenant_id='tenant-pg-sess', caller_principal_id='p1')['entries'])
                bs.acquire_session_turn_slot(
                    session_id='s-pg-1',
                    caller_tenant_id='tenant-pg-sess',
                    caller_principal_id='p1',
                    expected_version=v1,
                    expected_active_leaf_id=leaf1,
                    execution_id='pg-slot-mid',
                    lease_expires_at=time.time() + 0.06,
                )
                cas_conn._on_insert_entry = lambda _eid: time.sleep(0.10)
                try:
                    with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                        bs.append_session_entries_cas(
                            session_id='s-pg-1',
                            tenant_id='tenant-pg-sess',
                            expected_version=v1,
                            expected_active_leaf_id=leaf1,
                            entries=[{'role': 'user', 'content': 'mid-tx-expired', 'tool_calls': []}],
                            execution_id='pg-slot-mid',
                        )
                finally:
                    cas_conn._on_insert_entry = None
                tree_after_mid = bs.get_session_tree(session_id='s-pg-1', caller_tenant_id='tenant-pg-sess', caller_principal_id='p1')
                self.assertEqual(int(tree_after_mid['version']), v1)
                self.assertEqual(tree_after_mid['active_leaf_id'], leaf1)
                self.assertEqual(len(tree_after_mid['entries']), entries_before_mid)
                bs.release_session_turn_slot(session_id='s-pg-1', execution_id='pg-slot-mid')
                self.assertTrue(
                    any(
                        'EXTRACT(EPOCH FROM clock_timestamp())' in q
                        and "active_turn_exec_id <> ''" in q
                        and 'active_turn_exec_id = $7' in q
                        for q in cas_conn.update_sqls
                    )
                )
                bs.acquire_session_turn_slot(
                    session_id='s-pg-1',
                    caller_tenant_id='tenant-pg-sess',
                    caller_principal_id='p1',
                    expected_version=v1,
                    expected_active_leaf_id=leaf1,
                    execution_id='pg-slot-ok',
                    lease_expires_at=time.time() + 10.0,
                )
                cas_ok = bs.append_session_entries_cas(
                    session_id='s-pg-1',
                    tenant_id='tenant-pg-sess',
                    expected_version=v1,
                    expected_active_leaf_id=leaf1,
                    entries=[{'role': 'user', 'content': 'valid-fenced-cas', 'tool_calls': []}],
                    execution_id='pg-slot-ok',
                )
                self.assertEqual(int(cas_ok['version']), v1 + 1)
                self.assertEqual(len(bs.list_sessions(principal_id='p1')), 1)
                del_s = bs.delete_session(
                    session_id='s-pg-1', caller_tenant_id='tenant-pg-sess', caller_principal_id='p1', reason='pg-erasure'
                )
                self.assertEqual(del_s['state'], 'deleted')
                self.assertEqual(del_s['erased_message_count'], 3)
                self.assertTrue(del_s['tombstone_digest'].startswith('sha256:'))
                self.assertEqual(bs.list_session_messages('s-pg-1'), [])
                self.assertEqual(bs.get_session('s-pg-1')['system_prompt'], '')
                with self.assertRaisesRegex(PermissionError, 'agent-session-deleted'):
                    bs.append_session_messages(
                        session_id='s-pg-1', tenant_id='tenant-pg-sess', messages=[{'role': 'user', 'content': 'x'}]
                    )
            finally:
                bs.close()
        store.close()

    def test_runtime_env_wiring_fail_closed_and_compose_a3_contract(self) -> None:
        compose_path = REPO_ROOT / 'compose.yaml'
        self.assertTrue(compose_path.is_file())
        compose_text = compose_path.read_text(encoding='utf-8')
        for required in (
            'postgres:16-alpine',
            'dockerfile: Dockerfile',
            'target: a3',
            'VERONICA_AGENT_POSTGRES_DSN:',
            'read_only: true',
            'no-new-privileges:true',
            'VERONICA_POSTGRES_PASSWORD:?',
        ):
            self.assertIn(required, compose_text)

        a3_lock_path = REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json'
        a3_lock_summary = verify_runtime_candidate_lock(a3_lock_path)
        self.assertEqual(a3_lock_summary['stack_option'], 'A3')
        self.assertEqual(a3_lock_summary['total_package_count'], 14)
        self.assertEqual(a3_lock_summary['direct_package_count'], 5)

        df_a3 = (REPO_ROOT / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('FROM app-base AS a3', df_a3)
        self.assertIn('requirements.a3.lock.json', df_a3)
        self.assertIn('USER veronica', df_a3)
        self.assertIn('!tools/runtime/requirements.a3.lock.json', (REPO_ROOT / '.dockerignore').read_text(encoding='utf-8'))

        with tempfile.TemporaryDirectory() as td:
            bad_secret = 'bad-secret-pw-777'
            with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn') as ctx:
                MultiTenantPlatformRuntime(
                    Path(td) / 'r1',
                    llm_provider=DeterministicStubLlmAdapter(),
                    agent_postgres_dsn=f'mysql://veronica:{bad_secret}@127.0.0.1/db',
                )
            self.assertNotIn(bad_secret, str(ctx.exception))

            with mock.patch.dict(os.environ, {AGENT_POSTGRES_DSN_ENV_VAR: 'invalid-dsn-value'}):
                with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
                    MultiTenantPlatformRuntime(
                        Path(td) / 'r2',
                        llm_provider=DeterministicStubLlmAdapter(),
                    )

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.bind(('127.0.0.1', 0))
                unreachable_port = sock.getsockname()[1]
            valid_dsn = f'postgresql://veronica:secret-pw-888@127.0.0.1:{unreachable_port}/veronica'
            with mock.patch.dict(os.environ, {AGENT_POSTGRES_DSN_ENV_VAR: valid_dsn}):
                rt = MultiTenantPlatformRuntime(
                    Path(td) / 'r3',
                    llm_provider=DeterministicStubLlmAdapter(),
                )
                try:
                    self.assertNotIn('secret-pw-888', repr(rt))
                    is_ready, ready_body = rt.readiness(postgres_timeout=1.0)
                    self.assertFalse(is_ready)
                    self.assertEqual(ready_body['status'], 'not_ready')
                    self.assertEqual(ready_body['agent_store_backend'], 'postgres')
                    self.assertIn(
                        ready_body['checks']['postgres'],
                        ('postgres-asyncpg-dependency-missing', 'postgres-unreachable'),
                    )
                    self.assertNotIn('secret-pw-888', json.dumps(ready_body))
                    app_unready = MultiTenantAsgiAdapter(rt)
                    from veronica.adapters import HttpAdapterRequest
                    resp_503 = app_unready.handle_request(HttpAdapterRequest(method='GET', path='/ready'))
                    self.assertEqual(resp_503.status_code, 503)
                    self.assertNotIn('secret-pw-888', resp_503.body.decode('utf-8'))
                    if not HAS_ASYNCPG:
                        with self.assertRaisesRegex(RuntimeError, 'postgres-asyncpg-dependency-missing'):
                            rt.issue_agent_grant(
                                'tenant-env',
                                'principal-env',
                                'tenant-env',
                                {
                                    'grant_id': 'g-env-1',
                                    'allowed_models': ['gpt-4o-mini'],
                                    'budget_token_limit': 100,
                                    'max_tokens_per_call': 50,
                                },
                            )
                finally:
                    rt.close()

    @unittest.skipUnless(
        HAS_ASYNCPG and bool(TEST_PG_DSN),
        'Requires Apache-2.0 asyncpg and VERONICA_TEST_POSTGRES_DSN',
    )
    def test_live_postgres_multitenant_asgi_runtime_e2e_and_cold_restart(self) -> None:
        async def _call_asgi(app: MultiTenantAsgiAdapter, method: str, path: str, tenant: str, principal: str, body: Optional[dict] = None) -> Tuple[int, dict]:
            raw_body = json.dumps(body).encode('utf-8') if body is not None else b''
            headers = [
                (b'x-veronica-tenant-id', tenant.encode('utf-8')),
                (b'x-veronica-principal-id', principal.encode('utf-8')),
            ]
            if body is not None:
                headers.append((b'content-type', b'application/json'))
            scope = {
                'type': 'http',
                'asgi': {'version': '3.0'},
                'http_version': '1.1',
                'method': method,
                'scheme': 'http',
                'path': path,
                'raw_path': path.encode('utf-8'),
                'query_string': b'',
                'headers': headers,
            }
            sent = False
            status_code = 0
            chunks: list[bytes] = []

            async def receive() -> dict:
                nonlocal sent
                if not sent:
                    sent = True
                    return {'type': 'http.request', 'body': raw_body, 'more_body': False}
                return {'type': 'http.disconnect'}

            async def send(msg: dict) -> None:
                nonlocal status_code
                if msg['type'] == 'http.response.start':
                    status_code = msg['status']
                elif msg['type'] == 'http.response.body':
                    chunks.append(msg.get('body', b''))

            await app(scope, receive, send)
            return status_code, json.loads(b''.join(chunks).decode('utf-8'))

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.dict(os.environ, {AGENT_POSTGRES_DSN_ENV_VAR: TEST_PG_DSN}):
                rt1 = MultiTenantPlatformRuntime(Path(td) / 'data1', llm_provider=DeterministicStubLlmAdapter())
                app1 = MultiTenantAsgiAdapter(rt1)
                try:
                    # Live PostgreSQL 16 SELECT 1 readiness probe via ASGI (must work inside running event loop)
                    self.assertEqual(ping_postgres_dsn(TEST_PG_DSN, timeout=3.0), (True, 'ok'))
                    s_rdy, rdy = asyncio.run(_call_asgi(app1, 'GET', '/ready', 'tenant-a3-one', 'principal-one'))
                    self.assertEqual(s_rdy, 200)
                    self.assertEqual(rdy['status'], 'ready')
                    self.assertEqual(rdy['agent_store_backend'], 'postgres')
                    self.assertEqual(rdy['checks'], {'data_dir': 'ok', 'postgres': 'ok'})
                    self.assertEqual(rdy['maturity']['formal_contract_gate_passed'], False)
                    self.assertNotIn(TEST_PG_DSN, json.dumps(rdy))
                    self.assertNotIn('tenant-a3-one', json.dumps(rdy))
                    s_g1, _ = asyncio.run(
                        _call_asgi(
                            app1,
                            'POST',
                            '/v1/tenants/tenant-a3-one/agent/grants',
                            'tenant-a3-one',
                            'principal-one',
                            {
                                'grant_id': 'g-a3-shared',
                                'allowed_models': ['gpt-4o-mini'],
                                'budget_token_limit': 120,
                                'max_tokens_per_call': 40,
                            },
                        )
                    )
                    self.assertEqual(s_g1, 200)
                    s_g2, _ = asyncio.run(
                        _call_asgi(
                            app1,
                            'POST',
                            '/v1/tenants/tenant-a3-two/agent/grants',
                            'tenant-a3-two',
                            'principal-two',
                            {
                                'grant_id': 'g-a3-shared',
                                'allowed_models': ['gpt-4o-mini'],
                                'budget_token_limit': 120,
                                'max_tokens_per_call': 40,
                            },
                        )
                    )
                    self.assertEqual(s_g2, 200)

                    s_t1, turn1 = asyncio.run(
                        _call_asgi(
                            app1,
                            'POST',
                            '/v1/tenants/tenant-a3-one/agent/turns',
                            'tenant-a3-one',
                            'principal-one',
                            {
                                'grant_id': 'g-a3-shared',
                                'work_order_id': 'wo-a3-1',
                                'model': 'gpt-4o-mini',
                                'messages': [{'role': 'user', 'content': 'hello a3 pg asgi'}],
                                'max_tokens': 24,
                            },
                        )
                    )
                    self.assertEqual(s_t1, 200)
                    self.assertEqual(turn1['status'], 'completed')

                    # Verify GET /v1/tenants/<t>/agent/grants over PostgreSQL 16 (live usage & principal isolation)
                    s_lg1, lg1 = asyncio.run(
                        _call_asgi(
                            app1,
                            'GET',
                            '/v1/tenants/tenant-a3-one/agent/grants',
                            'tenant-a3-one',
                            'principal-one',
                        )
                    )
                    self.assertEqual(s_lg1, 200)
                    self.assertEqual(lg1['grant_count'], 1)
                    self.assertEqual(lg1['grants'][0]['grant_id'], 'g-a3-shared')
                    self.assertGreater(lg1['grants'][0]['used_tokens'], 0)
                    self.assertEqual(
                        lg1['grants'][0]['used_tokens'] + lg1['grants'][0]['remaining_tokens'],
                        120,
                    )
                    s_lg_other, lg_other = asyncio.run(
                        _call_asgi(
                            app1,
                            'GET',
                            '/v1/tenants/tenant-a3-one/agent/grants',
                            'tenant-a3-one',
                            'principal-other-same-tenant',
                        )
                    )
                    self.assertEqual(s_lg_other, 200)
                    self.assertEqual(lg_other['grant_count'], 0)
                    s_lg_cross, _ = asyncio.run(
                        _call_asgi(
                            app1,
                            'GET',
                            '/v1/tenants/tenant-a3-one/agent/grants',
                            'tenant-a3-two',
                            'principal-two',
                        )
                    )
                    self.assertEqual(s_lg_cross, 403)

                    s_a1, audit1 = asyncio.run(
                        _call_asgi(
                            app1,
                            'GET',
                            '/v1/tenants/tenant-a3-one/agent/audit',
                            'tenant-a3-one',
                            'principal-one',
                        )
                    )
                    self.assertEqual(s_a1, 200)
                    self.assertTrue(verify_agent_audit_snapshot(audit1)['verified'])
                    self.assertEqual(audit1['completed_turn_count'], 1)
                    # Cross-tenant isolation check
                    s_x, _ = asyncio.run(
                        _call_asgi(
                            app1,
                            'GET',
                            '/v1/tenants/tenant-a3-one/agent/audit',
                            'tenant-a3-two',
                            'principal-two',
                        )
                    )
                    self.assertEqual(s_x, 403)
                finally:
                    rt1.close()

                # Cold restart on a brand-new empty data dir pointing at the same Postgres cluster!
                rt2 = MultiTenantPlatformRuntime(Path(td) / 'data2', llm_provider=DeterministicStubLlmAdapter())
                app2 = MultiTenantAsgiAdapter(rt2)
                try:
                    s_a2, audit2 = asyncio.run(
                        _call_asgi(
                            app2,
                            'GET',
                            '/v1/tenants/tenant-a3-one/agent/audit',
                            'tenant-a3-one',
                            'principal-one',
                        )
                    )
                    self.assertEqual(s_a2, 200)
                    self.assertEqual(
                        audit2['agent_audit_snapshot_digest'],
                        audit1['agent_audit_snapshot_digest'],
                    )
                finally:
                    rt2.close()

    @unittest.skipUnless(
        HAS_ASYNCPG and bool(TEST_PG_DSN),
        'Requires Apache-2.0 asyncpg and VERONICA_TEST_POSTGRES_DSN',
    )
    def test_live_postgres_multitenant_isolation_budget_revocation_cold_reconnect_and_go_witness(self) -> None:
        # 1. Two independent tenants sharing one PostgreSQL cluster must be strictly isolated.
        store_a = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-alpha')
        store_b = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-beta')
        runner_a = GovernedAgentLlmRunner(None, 'tenant-pg-alpha', DeterministicStubLlmAdapter(), store=store_a)
        runner_b = GovernedAgentLlmRunner(None, 'tenant-pg-beta', DeterministicStubLlmAdapter(), store=store_b)
        try:
            runner_a.issue_grant(
                grant_id='g-shared-id',
                principal_id='principal-a',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=32,
                max_tokens_per_call=30,
            )
            # Tenant B can issue the exact same grant_id in its own tenant scope with zero collision!
            runner_b.issue_grant(
                grant_id='g-shared-id',
                principal_id='principal-b',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=100,
                max_tokens_per_call=30,
            )

            t_a = runner_a.execute_turn(
                caller_tenant_id='tenant-pg-alpha',
                caller_principal_id='principal-a',
                grant_id='g-shared-id',
                work_order_id='wo-pg-a1',
                request=LlmCompletionRequest(
                    model='gpt-4o-mini',
                    messages=(LlmMessage(role='user', content='postgres governed turn'),),
                    max_tokens=20,
                ),
            )
            self.assertEqual(t_a['status'], 'completed')

            # Tenant A over-budget blocked fail-closed.
            with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                runner_a.execute_turn(
                    caller_tenant_id='tenant-pg-alpha',
                    caller_principal_id='principal-a',
                    grant_id='g-shared-id',
                    work_order_id='wo-pg-a1',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='too big'),),
                        max_tokens=30,
                    ),
                )

            snap_a_before = runner_a.export_audit_snapshot(caller_tenant_id='tenant-pg-alpha')
            snap_b = runner_b.export_audit_snapshot(caller_tenant_id='tenant-pg-beta')
            self.assertTrue(verify_agent_audit_snapshot(snap_a_before)['verified'])
            self.assertTrue(verify_agent_audit_snapshot(snap_b)['verified'])
            self.assertEqual(snap_a_before['completed_turn_count'], 1)
            self.assertEqual(snap_b['completed_turn_count'], 0)
        finally:
            runner_a.close()
            runner_b.close()

        # 2. Cold reconnect preserves exact audit digest and enforces revocation.
        store_a2 = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-alpha')
        runner_a2 = GovernedAgentLlmRunner(None, 'tenant-pg-alpha', DeterministicStubLlmAdapter(), store=store_a2)
        try:
            snap_a_after = runner_a2.export_audit_snapshot(caller_tenant_id='tenant-pg-alpha')
            self.assertEqual(
                snap_a_after['agent_audit_snapshot_digest'],
                snap_a_before['agent_audit_snapshot_digest'],
            )
            runner_a2.revoke_grant(
                grant_id='g-shared-id',
                caller_tenant_id='tenant-pg-alpha',
                caller_principal_id='principal-admin-override',
                allow_tenant_admin_override=True,
            )
            with self.assertRaisesRegex(PermissionError, 'agent-grant-revoked'):
                runner_a2.execute_turn(
                    caller_tenant_id='tenant-pg-alpha',
                    caller_principal_id='principal-a',
                    grant_id='g-shared-id',
                    work_order_id='wo-pg-a1',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='blocked'),),
                        max_tokens=5,
                    ),
                )
        finally:
            runner_a2.close()

        # 3. Cross-language Go Witness verifies the PostgreSQL-backed audit snapshot!
        go_cmd = []
        if shutil.which('go') and subprocess.run(['go', 'version'], capture_output=True).returncode == 0:
            go_cmd = ['go']
        elif shutil.which('mise'):
            if subprocess.run(['mise', 'exec', 'go@1.26.10', '--', 'go', 'version'], capture_output=True).returncode == 0:
                go_cmd = ['mise', 'exec', 'go@1.26.10', '--', 'go']
        if go_cmd:
            with tempfile.TemporaryDirectory() as td:
                snap_file = Path(td) / 'pg_agent_audit.json'
                snap_file.write_text(json.dumps(snap_a_after, sort_keys=True), encoding='utf-8')
                go_res = subprocess.run(
                    [*go_cmd, 'run', '.', 'verify-agent-audit', str(snap_file)],
                    cwd=str(REPO_ROOT / 'tools' / 'witness_go'),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(go_res.returncode, 0, msg=go_res.stderr)
                parsed = json.loads(go_res.stdout)
                self.assertTrue(parsed['verified'])
                self.assertEqual(parsed['witness_language'], 'go')
                self.assertEqual(parsed['agent_audit_snapshot_digest'], snap_a_after['agent_audit_snapshot_digest'])

    @unittest.skipUnless(
        HAS_ASYNCPG and bool(TEST_PG_DSN),
        'Requires Apache-2.0 asyncpg and VERONICA_TEST_POSTGRES_DSN',
    )
    def test_live_postgres_multi_replica_concurrent_fencing_and_budget_race(self) -> None:
        """Prove two independent Postgres connections serialize same-tenant turns with zero double-spend or turn_id collision."""

        race_lock_held = threading.Event()
        other_completed_while_race_locked = threading.Event()

        class _SlowStubProvider(DeterministicStubLlmAdapter):
            def __init__(self) -> None:
                super().__init__(provider_id='veronica-slow-stub')

            def complete(self, request: LlmCompletionRequest):
                # Signal that tenant-pg-race actively holds its advisory lock and wait for tenant-pg-other
                # to finish its turn concurrently, proving per-tenant (not global) locking deterministically.
                race_lock_held.set()
                other_completed_while_race_locked.wait(timeout=5.0)
                return super().complete(request)

        # Two completely independent connections for the SAME tenant (simulating 2 separate hosts/pods)
        # plus one connection for a distinct tenant (proving per-tenant lock isolation).
        store_r1 = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-race')
        store_r2 = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-race')
        store_other = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-other')
        runner_r1 = GovernedAgentLlmRunner(None, 'tenant-pg-race', _SlowStubProvider(), store=store_r1)
        runner_r2 = GovernedAgentLlmRunner(None, 'tenant-pg-race', _SlowStubProvider(), store=store_r2)
        runner_other = GovernedAgentLlmRunner(None, 'tenant-pg-other', DeterministicStubLlmAdapter(), store=store_other)

        try:
            # 1. Simultaneous cold-start schema init + concurrent duplicate grant issuance across replicas.
            barrier_init = threading.Barrier(2)
            grant_outcomes: list = []

            def _issue_on(runner: GovernedAgentLlmRunner) -> None:
                barrier_init.wait()
                try:
                    res = runner.issue_grant(
                        grant_id='g-race-budget',
                        principal_id='principal-race',
                        allowed_models=['gpt-4o-mini'],
                        budget_token_limit=35,
                        max_tokens_per_call=30,
                    )
                    grant_outcomes.append(('ok', res['grant_id']))
                except ValueError as exc:
                    grant_outcomes.append(('dup', str(exc)))

            t_i1 = threading.Thread(target=_issue_on, args=(runner_r1,))
            t_i2 = threading.Thread(target=_issue_on, args=(runner_r2,))
            t_i1.start()
            t_i2.start()
            t_i1.join(timeout=15)
            t_i2.join(timeout=15)
            self.assertEqual(sorted(k for k, _ in grant_outcomes), ['dup', 'ok'])

            # 2. Fire 2 simultaneous turns from replica 1 & replica 2 competing for budget_token_limit=35 (each max_tokens=30).
            #    Turn #1 uses >5 tokens; under per-tenant pg_advisory_lock fencing, Turn #2 observes used_before + 30 > 35
            #    and strictly fails with agent-budget-exceeded!
            #    Simultaneously, tenant-pg-other must execute unblocked on its own tenant lock.
            runner_other.issue_grant(
                grant_id='g-other-parallel',
                principal_id='principal-other',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=100,
                max_tokens_per_call=30,
            )

            barrier_turn = threading.Barrier(3)
            turn_outcomes: list = []
            other_outcome: list = []

            def _turn_on(label: str, runner: GovernedAgentLlmRunner) -> None:
                barrier_turn.wait()
                try:
                    res = runner.execute_turn(
                        caller_tenant_id='tenant-pg-race',
                        caller_principal_id='principal-race',
                        grant_id='g-race-budget',
                        work_order_id='wo-race',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content=f'race turn from {label}'),),
                            max_tokens=30,
                        ),
                    )
                    turn_outcomes.append(('ok', res['turn_id']))
                except PermissionError as exc:
                    turn_outcomes.append(('budget', str(exc)))

            def _turn_other() -> None:
                barrier_turn.wait()
                # Wait until tenant-pg-race is actively holding its advisory lock inside complete().
                self.assertTrue(race_lock_held.wait(timeout=5.0))
                res = runner_other.execute_turn(
                    caller_tenant_id='tenant-pg-other',
                    caller_principal_id='principal-other',
                    grant_id='g-other-parallel',
                    work_order_id='wo-other',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='independent tenant turn'),),
                        max_tokens=20,
                    ),
                )
                other_outcome.append(res['status'])
                other_completed_while_race_locked.set()

            threads = [
                threading.Thread(target=_turn_on, args=('r1', runner_r1)),
                threading.Thread(target=_turn_on, args=('r2', runner_r2)),
                threading.Thread(target=_turn_other),
            ]
            for th in threads:
                th.start()
            for th in threads:
                th.join(timeout=15)

            self.assertEqual(sorted(k for k, _ in turn_outcomes), ['budget', 'ok'], msg=turn_outcomes)
            self.assertTrue(any('agent-budget-exceeded' in msg for k, msg in turn_outcomes if k == 'budget'))
            self.assertTrue(other_completed_while_race_locked.is_set())
            self.assertEqual(other_outcome, ['completed'])

            # 3. Both replicas export byte-identical repeatable-read audit snapshots with strictly 1 completed turn & <= 35 tokens.
            snap_r1 = runner_r1.export_audit_snapshot(caller_tenant_id='tenant-pg-race')
            snap_r2 = runner_r2.export_audit_snapshot(caller_tenant_id='tenant-pg-race')
            self.assertEqual(snap_r1['agent_audit_snapshot_digest'], snap_r2['agent_audit_snapshot_digest'])
            self.assertEqual(snap_r1['completed_turn_count'], 1)
            self.assertLessEqual(snap_r1['total_tokens_used'], 35)
            self.assertTrue(verify_agent_audit_snapshot(snap_r1)['verified'])
        finally:
            runner_r1.close()
            runner_r2.close()
            runner_other.close()

    @unittest.skipUnless(
        HAS_ASYNCPG and bool(TEST_PG_DSN),
        'Requires Apache-2.0 asyncpg and VERONICA_TEST_POSTGRES_DSN',
    )
    def test_live_postgres_sessions_cold_reconnect_and_bp03r2_erasure(self) -> None:
        """CT719: Prove PostgresAgentStoreBundle multi-turn sessions, cold reconnect, BP03R2 erasure, and tombstone."""
        store1 = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-sess')
        runner1 = GovernedAgentLlmRunner(None, 'tenant-pg-sess', DeterministicStubLlmAdapter(), store=store1)
        try:
            runner1.issue_grant(
                grant_id='g-pg-sess',
                principal_id='principal-pg-sess',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=300,
                max_tokens_per_call=60,
            )
            created = runner1.create_session(
                caller_tenant_id='tenant-pg-sess',
                caller_principal_id='principal-pg-sess',
                session_id='sess-pg-1',
                grant_id='g-pg-sess',
                system_prompt='You are a Postgres-backed Veronica assistant.',
            )
            self.assertEqual(created['state'], 'active')
            t1 = runner1.execute_session_turn(
                caller_tenant_id='tenant-pg-sess',
                caller_principal_id='principal-pg-sess',
                session_id='sess-pg-1',
                work_order_id='wo-pg-s1',
                model='gpt-4o-mini',
                user_message='Hello PG turn 1: PG_SECRET_MARKER_719',
                max_tokens=30,
            )
            self.assertEqual(t1['status'], 'completed')
            self.assertEqual(t1['message_count'], 2)
            t2 = runner1.execute_session_turn(
                caller_tenant_id='tenant-pg-sess',
                caller_principal_id='principal-pg-sess',
                session_id='sess-pg-1',
                work_order_id='wo-pg-s2',
                model='gpt-4o-mini',
                user_message='Follow-up PG turn 2',
                max_tokens=30,
            )
            self.assertEqual(t2['status'], 'completed')
            self.assertEqual(t2['message_count'], 4)
        finally:
            runner1.close()

        # Cold reconnect on a brand-new PostgresAgentStoreBundle connection
        store2 = PostgresAgentStoreBundle(TEST_PG_DSN, 'tenant-pg-sess')
        runner2 = GovernedAgentLlmRunner(None, 'tenant-pg-sess', DeterministicStubLlmAdapter(), store=store2)
        try:
            loaded = runner2.get_session(
                caller_tenant_id='tenant-pg-sess',
                caller_principal_id='principal-pg-sess',
                session_id='sess-pg-1',
            )
            self.assertEqual(loaded['state'], 'active')
            self.assertEqual(loaded['message_count'], 4)
            self.assertEqual(len(loaded['messages']), 4)
            self.assertIn('PG_SECRET_MARKER_719', loaded['messages'][0]['content'])

            # BP03R2 explicit erasure
            erased = runner2.delete_session(
                caller_tenant_id='tenant-pg-sess',
                caller_principal_id='principal-pg-sess',
                session_id='sess-pg-1',
                reason='ct719-pg-erasure',
            )
            self.assertEqual(erased['state'], 'deleted')
            self.assertEqual(erased['erased_message_count'], 4)
            self.assertTrue(erased['tombstone_digest'].startswith('sha256:'))

            # Post-delete read returns tombstone with zero messages, and turn execution fails closed
            after = runner2.get_session(
                caller_tenant_id='tenant-pg-sess',
                caller_principal_id='principal-pg-sess',
                session_id='sess-pg-1',
            )
            self.assertEqual(after['state'], 'deleted')
            self.assertEqual(after['messages'], [])
            self.assertEqual(after['tombstone_digest'], erased['tombstone_digest'])
            with self.assertRaisesRegex(PermissionError, '^agent-session-deleted$'):
                runner2.execute_session_turn(
                    caller_tenant_id='tenant-pg-sess',
                    caller_principal_id='principal-pg-sess',
                    session_id='sess-pg-1',
                    work_order_id='wo-pg-s3',
                    model='gpt-4o-mini',
                    user_message='Should be blocked',
                    max_tokens=20,
                )

            # Audit snapshot remains 100% compatible with 3-store verification
            snap = runner2.export_audit_snapshot(caller_tenant_id='tenant-pg-sess')
            self.assertEqual(snap['completed_turn_count'], 2)
            self.assertTrue(verify_agent_audit_snapshot(snap)['verified'])
        finally:
            runner2.close()

    @unittest.skipUnless(
        HAS_ASYNCPG and bool(TEST_PG_DSN),
        'Requires Apache-2.0 asyncpg and VERONICA_TEST_POSTGRES_DSN',
    )
    def test_live_postgres_stage124_tree_cas_reservations_and_multi_replica_cancel(self) -> None:
        """Prove PG Stage 1/2/4: advisory-locked budget reservations, tree CAS branching, tool claims, and cross-replica run cancel."""
        tenant_id = 'tenant-pg-s124'
        store1 = PostgresAgentStoreBundle(TEST_PG_DSN, tenant_id)
        store2 = PostgresAgentStoreBundle(TEST_PG_DSN, tenant_id)
        runner1 = GovernedAgentLlmRunner(None, tenant_id, DeterministicStubLlmAdapter(), store=store1)
        runner2 = GovernedAgentLlmRunner(None, tenant_id, DeterministicStubLlmAdapter(), store=store2)
        try:
            runner1.issue_grant(
                grant_id='g-pg-s124',
                principal_id='p-s124',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=200,
                max_tokens_per_call=80,
            )

            # 1. Cross-replica atomic budget reservation & monotonic turn execution.
            r1_ok = store1.reserve_budget_tokens(
                turn_id='pg-r-1',
                grant_id='g-pg-s124',
                tenant_id=tenant_id,
                execution_id='exec-pg-r1',
                reserved_tokens=150,
                budget_limit=200,
            )
            self.assertEqual(r1_ok['reserved_tokens'], 150)
            self.assertEqual(r1_ok['state'], 'active')
            with self.assertRaisesRegex(ValueError, 'agent-budget-exceeded'):
                store2.reserve_budget_tokens(
                    turn_id='pg-r-2',
                    grant_id='g-pg-s124',
                    tenant_id=tenant_id,
                    execution_id='exec-pg-r2',
                    reserved_tokens=150,
                    budget_limit=200,
                )
            store1.transition_reservation_state(
                turn_id='pg-r-1',
                grant_id='g-pg-s124',
                tenant_id=tenant_id,
                target_state='released',
                execution_id='exec-pg-r1',
                reason='pg-test-release',
            )

            # 2. Cross-replica tool-call deduplication claim (ON CONFLICT DO NOTHING).
            c1 = store1.claim_tool_call_execution(
                tenant_id=tenant_id,
                turn_id='wo-pg-tc-1',
                tool_call_id='call-pg-uniq',
                tool_name='echo_governed_module',
                args_digest='sha256:' + ('1' * 64),
                execution_id='exec-pg-tc-1',
            )
            c2 = store2.claim_tool_call_execution(
                tenant_id=tenant_id,
                turn_id='wo-pg-tc-1',
                tool_call_id='call-pg-uniq',
                tool_name='echo_governed_module',
                args_digest='sha256:' + ('1' * 64),
                execution_id='exec-pg-tc-1',
            )
            self.assertTrue(c1['claimed'])
            self.assertFalse(c2['claimed'])

            # 3. Tree session branching & version CAS conflict across replicas.
            runner1.create_session(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
                grant_id='g-pg-s124',
            )
            runner1.execute_session_turn(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
                work_order_id='wo-tree-1',
                model='gpt-4o-mini',
                user_message='Branch root question',
                max_tokens=20,
            )
            runner1.execute_session_turn(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
                work_order_id='wo-tree-2',
                model='gpt-4o-mini',
                user_message='Branch main leaf',
                max_tokens=20,
            )
            tree = runner2.get_session_tree(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
            )
            entries = tree['entries']
            self.assertGreaterEqual(len(entries), 4)
            target_entry = entries[1]['entry_id']
            cur_ver = int(tree['version'])

            branched = runner1.branch_session(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
                target_entry_id=target_entry,
                expected_version=cur_ver,
            )
            self.assertEqual(branched['active_leaf_id'], target_entry)
            self.assertEqual(branched['version'], cur_ver + 1)

            with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                runner2.branch_session(
                    caller_tenant_id=tenant_id,
                    caller_principal_id='p-s124',
                    session_id='sess-pg-tree',
                    target_entry_id=entries[0]['entry_id'],
                    expected_version=cur_ver,
                )

            # 4. Multi-replica cooperative run cancellation.
            runner1.register_run_intent(
                run_id='run-pg-replica-cancel',
                principal_id='p-s124',
                session_id='sess-pg-tree',
            )
            cancel_res = runner2.request_run_cancellation(
                run_id='run-pg-replica-cancel',
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                reason='pg-replica-cancel',
            )
            self.assertTrue(cancel_res['cancel_requested'])
            self.assertTrue(runner1.is_run_cancelled('run-pg-replica-cancel'))

            # 5. Live PostgreSQL multi-replica governance & fencing checks:
            #    unauthorized delete must not cancel active runs, atomic session turn slot mutex rejects
            #    concurrent callers and protects held slots against legacy append_session_messages,
            #    expired dispatch fences, unresolved reservation requires allow_unresolved_reconcile=True,
            #    and delete purges tool claims.
            runner1.register_run_intent(
                run_id='run-pg-owner-keep',
                principal_id='p-s124',
                session_id='sess-pg-tree',
                execution_id='exec-pg-keep',
            )
            with self.assertRaisesRegex(PermissionError, 'agent-session-principal-mismatch'):
                runner2.delete_session(
                    caller_tenant_id=tenant_id,
                    caller_principal_id='p-attacker',
                    session_id='sess-pg-tree',
                )
            self.assertFalse(runner1.is_run_cancelled('run-pg-owner-keep'))

            cur_s = runner1.get_session_tree(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
            )
            slot_results: list = []
            slot_barrier = threading.Barrier(2)

            def _try_slot(r_inst, eid: str) -> None:
                slot_barrier.wait(timeout=5.0)
                try:
                    r_inst._store.acquire_session_turn_slot(
                        session_id='sess-pg-tree',
                        caller_tenant_id=tenant_id,
                        caller_principal_id='p-s124',
                        expected_version=int(cur_s['version']),
                        expected_active_leaf_id=cur_s['active_leaf_id'],
                        execution_id=eid,
                        lease_expires_at=time.time() + 10.0,
                    )
                    slot_results.append(('ok', eid))
                except ValueError as exc:
                    slot_results.append(('err', str(exc)))

            th_a = threading.Thread(target=_try_slot, args=(runner1, 'slot-a'))
            th_b = threading.Thread(target=_try_slot, args=(runner2, 'slot-b'))
            th_a.start()
            th_b.start()
            th_a.join(timeout=5.0)
            th_b.join(timeout=5.0)
            self.assertEqual(sorted(x[0] for x in slot_results), ['err', 'ok'])
            won_eid = next(x[1] for x in slot_results if x[0] == 'ok')
            with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                runner1._store.append_session_messages(
                    session_id='sess-pg-tree',
                    tenant_id=tenant_id,
                    messages=[{'role': 'user', 'content': 'legacy-append-blocked-by-active-slot'}],
                )
            runner1._store.release_session_turn_slot(session_id='sess-pg-tree', execution_id=won_eid)
            with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                runner1._store.append_session_entries_cas(
                    session_id='sess-pg-tree',
                    tenant_id=tenant_id,
                    expected_version=int(cur_s['version']),
                    expected_active_leaf_id=cur_s['active_leaf_id'],
                    entries=[{'role': 'user', 'content': 'stale-pg-released', 'tool_calls': []}],
                    execution_id=won_eid,
                )
            runner1._store.acquire_session_turn_slot(
                session_id='sess-pg-tree',
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                expected_version=int(cur_s['version']),
                expected_active_leaf_id=cur_s['active_leaf_id'],
                execution_id='slot-pg-expired',
                lease_expires_at=time.time() - 5.0,
            )
            with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                runner1._store.append_session_entries_cas(
                    session_id='sess-pg-tree',
                    tenant_id=tenant_id,
                    expected_version=int(cur_s['version']),
                    expected_active_leaf_id=cur_s['active_leaf_id'],
                    entries=[{'role': 'user', 'content': 'expired-pg-slot', 'tool_calls': []}],
                    execution_id='slot-pg-expired',
                )
            runner1._store.release_session_turn_slot(session_id='sess-pg-tree', execution_id='slot-pg-expired')

            # Claim a tool call on this session and verify owner delete_session purges it transactionally.
            runner1._store.claim_tool_call_execution(
                tenant_id=tenant_id,
                turn_id='wo-tree-1-turn-0001',
                tool_call_id='call-pg-purge',
                tool_name='echo_governed_module',
                args_digest='sha256:' + ('1' * 64),
                execution_id='exec-pg-tool',
                session_id='sess-pg-tree',
            )

            # 6. BP03R2 v2 full-tree erasure across all branches + claim purge + audit verification.
            erased = runner2.delete_session(
                caller_tenant_id=tenant_id,
                caller_principal_id='p-s124',
                session_id='sess-pg-tree',
                reason='pg-tree-erasure',
            )
            self.assertEqual(erased['state'], 'deleted')
            self.assertFalse(
                runner1._store._run_db_op(
                    lambda c: c.fetchval(
                        'SELECT COUNT(*) FROM bp01_tool_call_claims WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        'sess-pg-tree',
                    ),
                    idempotent_read=True,
                )
            )
            snap = runner1.export_audit_snapshot(caller_tenant_id=tenant_id)
            self.assertTrue(verify_agent_audit_snapshot(snap)['verified'])
        finally:
            runner1.close()
            runner2.close()


if __name__ == '__main__':
    unittest.main()
