"""Integration tests for multi-replica shared platform state, distributed nonce stores,
prompt-token budget pre-checks, module logical clock longevity, and zero-extra-PYTHONPATH bootstrap.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import types
import unittest

from veronica.adapters import (
    Ed25519SignatureAdapter,
    HmacSignatureAdapter,
    InMemoryNonceStore,
    NonceStoreCapacityError,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmToolDefinition,
    LlmUsageRecord,
    MultiTenantAsgiAdapter,
    NonceStorePort,
    PlatformStateStorePort,
    PostgresNonceStore,
    PostgresPlatformStateStore,
    SignatureVerificationError,
    SqliteNonceStore,
    SqliteSharedPlatformStateStore,
    sign_ed25519_request,
)
from veronica.adapters.platform_state_boundary import (
    checkpoint_sqlite_file,
    pack_module_bp02_store,
    pack_workorder_stores,
    unpack_module_bp02_store,
    unpack_workorder_stores,
)
from veronica.module_host import DEFAULT_ADMISSION_TTL_TICKS, GovernedModuleHost
from veronica.multi_process_topology import (
    MAX_NONCE_CACHE,
    InterserviceAuthVerifier,
    sign_interservice_headers,
)
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    WorkOrderMetadataCorruptedError,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
HAS_CRYPTO = importlib.util.find_spec('cryptography') is not None


class _SpyLlmProvider:
    def __init__(self) -> None:
        self.call_count = 0

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        self.call_count += 1
        return LlmCompletionResponse(
            provider_id='spy-llm',
            model=request.model,
            content='ok',
            finish_reason='stop',
            usage=LlmUsageRecord(
                provider_id='spy-llm',
                model=request.model,
                prompt_tokens=2,
                completion_tokens=3,
                total_tokens=5,
            ),
            response_digest='sha256:' + ('a' * 64),
        )


class TestSharedStateAndDistributedNonces(unittest.TestCase):
    def test_two_replica_shared_workorder_and_module_state_sync_and_tamper_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shared_db = root / 'shared_platform_state.sqlite'
            store_a = SqliteSharedPlatformStateStore(shared_db)
            store_b = SqliteSharedPlatformStateStore(shared_db)
            self.assertIsInstance(store_a, PlatformStateStorePort)

            rt_a = MultiTenantPlatformRuntime(
                root / 'replica_a',
                modules_root=REPO_ROOT / 'modules',
                platform_state_store=store_a,
            )
            rt_b = MultiTenantPlatformRuntime(
                root / 'replica_b',
                modules_root=REPO_ROOT / 'modules',
                platform_state_store=store_b,
            )
            try:
                # 1. WorkOrder run on Replica A is immediately visible, auditable, and ownership-enforced on Replica B.
                run_a = rt_a.run_work_order('tenant-x', 'principal-1', 'tenant-x', 'wo-shared-1')
                listed_b = rt_b.list_work_orders('tenant-x', 'principal-1', 'tenant-x')
                self.assertEqual(listed_b['work_orders'], ['wo-shared-1'])

                obs_b = rt_b.get_observation('tenant-x', 'principal-1', 'tenant-x', 'wo-shared-1')
                self.assertEqual(obs_b['observation']['observation_digest'], run_a['observation_digest'])

                aud_a = rt_a.get_audit_snapshot('tenant-x', 'principal-1', 'tenant-x', 'wo-shared-1')
                aud_b = rt_b.get_audit_snapshot('tenant-x', 'principal-1', 'tenant-x', 'wo-shared-1')
                self.assertEqual(aud_a['audit_snapshot_digest'], aud_b['audit_snapshot_digest'])
                self.assertTrue(verify_audit_snapshot(aud_b)['verified'])

                # Cross-principal read on Replica B fails closed 403.
                with self.assertRaisesRegex(PermissionError, 'cross-principal-access-denied'):
                    rt_b.get_audit_snapshot('tenant-x', 'principal-2', 'tenant-x', 'wo-shared-1')

                # 2. Governed module admitted on Replica A is immediately invokable on Replica B,
                #    and revoked on Replica A immediately blocks invocation on Replica B.
                rt_a.admit_module('tenant-x', 'principal-1', 'tenant-x', 'echo_governed_module')
                inv_b = rt_b.invoke_module(
                    'tenant-x', 'principal-1', 'tenant-x', 'echo_governed_module', {'message': 'hi-from-b'},
                )
                self.assertEqual(inv_b['result']['echo'], 'hi-from-b')

                rev_a = rt_a.revoke_module('tenant-x', 'principal-1', 'tenant-x', 'echo_governed_module')
                self.assertEqual(rev_a['state'], 'revoked')

                with self.assertRaisesRegex(ValueError, 'formal-admission-revoked'):
                    rt_b.invoke_module(
                        'tenant-x', 'principal-1', 'tenant-x', 'echo_governed_module', {'message': 'blocked'},
                    )

                mod_aud_a = rt_a.get_module_audit_snapshot('tenant-x', 'principal-1', 'tenant-x')
                mod_aud_b = rt_b.get_module_audit_snapshot('tenant-x', 'principal-1', 'tenant-x')
                self.assertEqual(mod_aud_a['module_audit_snapshot_digest'], mod_aud_b['module_audit_snapshot_digest'])
                self.assertTrue(verify_module_audit_snapshot(mod_aud_b)['verified'])

                # 3. Tampered shared bundle digest fails closed on Replica B sync.
                conn = sqlite3.connect(str(shared_db))
                try:
                    conn.execute(
                        "UPDATE veronica_workorder_state SET bundle_sha256 = ?, version = version + 1 WHERE work_order_id = ?",
                        ('sha256:' + ('0' * 64), 'wo-shared-1'),
                    )
                    conn.commit()
                finally:
                    conn.close()
                with self.assertRaisesRegex(WorkOrderMetadataCorruptedError, 'platform-state-workorder-bundle-tampered'):
                    rt_b.get_observation('tenant-x', 'principal-1', 'tenant-x', 'wo-shared-1')
            finally:
                rt_a.close()
                rt_b.close()
                store_a.close()
                store_b.close()

    def test_distributed_nonce_stores_hmac_and_ed25519_cross_replica_replay(self) -> None:
        # 1. InMemoryNonceStore fail-closed capacity & min-heap expiry cleanup (P1-10)
        clock_now = [int(time.time())]
        mem = InMemoryNonceStore(max_entries=2, clock=lambda: float(clock_now[0]))
        self.assertIsInstance(mem, NonceStorePort)
        now = clock_now[0]
        self.assertTrue(mem.check_and_record('k:n1', now, ttl_seconds=60))
        self.assertFalse(mem.check_and_record('k:n1', now, ttl_seconds=60))
        self.assertTrue(mem.check_and_record('k:n2', now, ttl_seconds=60))
        with self.assertRaises(NonceStoreCapacityError):
            mem.check_and_record('k:n3', now, ttl_seconds=60)
        self.assertFalse(mem.check_and_record('k:n1', now, ttl_seconds=60))
        self.assertFalse(mem.check_and_record('k:n2', now, ttl_seconds=60))
        # After TTL expires, min-heap purges stale entries and accepts new nonces
        clock_now[0] = now + 61
        self.assertTrue(mem.check_and_record('k:n3', clock_now[0], ttl_seconds=60))
        self.assertFalse(mem.check_and_record('k:n3', clock_now[0], ttl_seconds=60))
        mem.close()

        with self.assertRaisesRegex(ValueError, 'nonce-store-invalid-max-entries'):
            InMemoryNonceStore(max_entries=0)

        # 2. InterserviceAuthVerifier with evict_on_full=True does not DoS at MAX_NONCE_CACHE
        secret = 'super-strong-hmac-secret-0123456789'
        evict_v = InterserviceAuthVerifier(secret, evict_on_full=True)
        evict_v._seen_nonces = {f'old-nonce-{i:016d}': now for i in range(MAX_NONCE_CACHE)}
        hdrs = sign_interservice_headers(secret, 'GET', '/health', b'')
        evict_v.verify('GET', '/health', hdrs, b'')
        self.assertEqual(len(evict_v._seen_nonces), MAX_NONCE_CACHE)

        # 3. SqliteNonceStore cross-replica HMAC anti-replay + symlink guard
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'nonces.sqlite'
            ns_a = SqliteNonceStore(db_path)
            ns_b = SqliteNonceStore(db_path)
            try:
                v_a = HmacSignatureAdapter(InterserviceAuthVerifier(secret, nonce_store=ns_a))
                v_b = HmacSignatureAdapter(InterserviceAuthVerifier(secret, nonce_store=ns_b))
                h = sign_interservice_headers(secret, 'POST', '/v1/test', b'{}')
                v_a.verify_request('POST', '/v1/test', h, b'{}')
                with self.assertRaisesRegex(SignatureVerificationError, 'auth-nonce-replayed'):
                    v_b.verify_request('POST', '/v1/test', h, b'{}')

                if HAS_CRYPTO:
                    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
                    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

                    sk = Ed25519PrivateKey.generate()
                    sk_bytes = sk.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
                    pk_bytes = sk.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
                    ed_a = Ed25519SignatureAdapter({'k1': pk_bytes}, nonce_store=ns_a)
                    ed_b = Ed25519SignatureAdapter({'k1': pk_bytes}, nonce_store=ns_b)
                    eh = sign_ed25519_request('k1', sk_bytes, 'GET', '/metrics', b'')
                    ed_a.verify_request('GET', '/metrics', eh, b'')
                    with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-nonce-replay'):
                        ed_b.verify_request('GET', '/metrics', eh, b'')
            finally:
                ns_a.close()
                ns_b.close()

            sym = Path(td) / 'sym.sqlite'
            sym.symlink_to(db_path)
            with self.assertRaisesRegex(ValueError, 'nonce-store-symlink-rejected'):
                SqliteNonceStore(sym)
            with self.assertRaisesRegex(ValueError, 'platform-state-symlink-forbidden'):
                SqliteSharedPlatformStateStore(sym)

        # 4. Postgres adapters validate DSN/timeout lazily without requiring asyncpg at construction
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            PostgresPlatformStateStore('http://not-postgres')
        with self.assertRaisesRegex(ValueError, 'postgres-invalid-dsn'):
            PostgresNonceStore('not-a-dsn')
        pg_ps = PostgresPlatformStateStore('postgresql://user:pass@127.0.0.1:5432/veronica')
        pg_ns = PostgresNonceStore('postgresql://user:pass@127.0.0.1:5432/veronica')
        self.assertIsInstance(pg_ps, PlatformStateStorePort)
        self.assertIsInstance(pg_ns, NonceStorePort)
        self.assertNotIn('pass', repr(pg_ps))
        self.assertNotIn('pass', repr(pg_ns))
        pg_ps.close()
        pg_ns.close()

    def test_prompt_token_budget_precheck_and_module_clock_longevity(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            spy = _SpyLlmProvider()
            rt = MultiTenantPlatformRuntime(root / 'rt', modules_root=REPO_ROOT / 'modules', llm_provider=spy)
            try:
                rt.issue_agent_grant(
                    'tenant-b', 'principal-b', 'tenant-b',
                    {
                        'grant_id': 'g-prompt',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 40,
                        'max_tokens_per_call': 20,
                    },
                )
                # Oversized prompt (240 bytes -> ~60 estimated tokens > 40 budget) must fail closed BEFORE LLM call.
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    rt.execute_agent_turn(
                        'tenant-b', 'principal-b', 'tenant-b',
                        {
                            'grant_id': 'g-prompt',
                            'work_order_id': 'wo-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'a' * 240}],
                            'max_tokens': 1,
                        },
                    )
                self.assertEqual(spy.call_count, 0)

                # Oversized assistant message (>1 KiB floor) & oversized tools (>2 KiB floor) MUST also fail closed BEFORE LLM call.
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    rt.execute_agent_turn(
                        'tenant-b', 'principal-b', 'tenant-b',
                        {
                            'grant_id': 'g-prompt',
                            'work_order_id': 'wo-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'assistant', 'content': 'a' * 1500}],
                            'max_tokens': 1,
                        },
                    )
                self.assertEqual(spy.call_count, 0)

                runner = rt._get_or_create_agent_runner('tenant-b', 'principal-b', 'tenant-b')
                big_tool = LlmToolDefinition(
                    name='big_tool',
                    description='t' * 2500,
                )
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-b',
                        caller_principal_id='principal-b',
                        grant_id='g-prompt',
                        work_order_id='wo-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hi'),),
                            max_tokens=1,
                            tools=(big_tool,),
                        ),
                    )
                self.assertEqual(spy.call_count, 0)

                # Normal small prompt within budget succeeds.
                ok = rt.execute_agent_turn(
                    'tenant-b', 'principal-b', 'tenant-b',
                    {
                        'grant_id': 'g-prompt',
                        'work_order_id': 'wo-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'hello'}],
                        'max_tokens': 20,
                    },
                )
                self.assertEqual(ok['status'], 'completed')
                self.assertEqual(spy.call_count, 1)
            finally:
                rt.close()

            # Module logical clock longevity: admitted module stays valid well past 1,000 ticks.
            self.assertGreaterEqual(DEFAULT_ADMISSION_TTL_TICKS, 10_000_000)
            host = GovernedModuleHost(root / 'mod', REPO_ROOT / 'modules')
            try:
                host.admit_and_activate('echo_governed_module', now=20)
                res = host.invoke_module('echo_governed_module', {'message': 'long-lived'}, now=5000)
                self.assertEqual(res['result']['echo'], 'long-lived')
            finally:
                host.close()

    def test_veronica_imports_without_contract_source_inputs_in_pythonpath(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = str(REPO_ROOT / 'src')
        env.pop('VERONICA_CONTRACT_ROOT', None)
        proc = subprocess.run(
            [sys.executable, '-B', '-c', 'import veronica.cli; import data_handling_r36; print("OK")'],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertEqual(proc.stdout.strip(), 'OK')

    def test_push_failure_invalidation_cas_symlinks_lifespan_and_mocked_asyncpg(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shared_db = root / 'cas.sqlite'
            store = SqliteSharedPlatformStateStore(shared_db)

            # 1. Optimistic CAS version conflict & closed-store guards
            v1 = store.save_module_state(
                tenant_id='t1', clock_value=20, pointers_json='{}',
                bp02_db_b64='e30=', bp02_db_sha256='sha256:' + ('1' * 64), expected_version=0,
            )
            self.assertEqual(v1, 1)
            with self.assertRaisesRegex(RuntimeError, 'platform-state-version-conflict'):
                store.save_module_state(
                    tenant_id='t1', clock_value=22, pointers_json='{}',
                    bp02_db_b64='e30=', bp02_db_sha256='sha256:' + ('2' * 64), expected_version=0,
                )

            # 2. Failed shared push rolls back local cache instead of leaving diverged local state
            class _FailingPushStore(SqliteSharedPlatformStateStore):
                def save_work_order_state(self, **kwargs):
                    raise RuntimeError('simulated-pg-push-outage')

            fail_store = _FailingPushStore(root / 'fail.sqlite')
            rt = MultiTenantPlatformRuntime(root / 'rt_fail', modules_root=REPO_ROOT / 'modules', platform_state_store=fail_store)
            try:
                with self.assertRaisesRegex(RuntimeError, 'simulated-pg-push-outage'):
                    rt.run_work_order('t-f', 'p-f', 't-f', 'wo-fail')
                self.assertEqual(rt.list_work_orders('t-f', 'p-f', 't-f')['work_orders'], [])
                self.assertFalse((root / 'rt_fail' / 'tenants' / 't-f' / 'workorders' / 'wo-fail').exists())
            finally:
                rt.close()
                fail_store.close()

            # 3. Pre-write symlink check in unpack_workorder_stores rejects -wal sidecar symlinks before writing any file
            src_wo = root / 'src_wo'
            src_wo.mkdir()
            for fname in ('a.sqlite', 'b.sqlite'):
                c = sqlite3.connect(str(src_wo / fname))
                try:
                    c.execute('CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)')
                    c.execute('INSERT INTO items VALUES (1, ?)', (fname,))
                    c.commit()
                finally:
                    c.close()
            b64, dig = pack_workorder_stores(src_wo, ('a.sqlite', 'b.sqlite'))
            dst_wo = root / 'dst_wo'
            dst_wo.mkdir()
            outside = root / 'outside.txt'
            outside.write_text('secret', encoding='utf-8')
            (dst_wo / 'b.sqlite-wal').symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'platform-state-symlink-forbidden:b.sqlite-wal'):
                unpack_workorder_stores(dst_wo, b64, dig, ('a.sqlite', 'b.sqlite'))
            self.assertFalse((dst_wo / 'a.sqlite').exists())

            # 4. NonceStorePort argument validation
            mem = InMemoryNonceStore(max_entries=4)
            with self.assertRaisesRegex(ValueError, 'nonce-store-invalid-key'):
                mem.check_and_record('   ', int(time.time()), ttl_seconds=60)
            with self.assertRaisesRegex(ValueError, 'nonce-store-invalid-ttl'):
                mem.check_and_record('k:1', int(time.time()), ttl_seconds=0)
            mem.close()

            store.close()
            with self.assertRaisesRegex(RuntimeError, 'platform-state-store-closed'):
                store.get_module_state_version('t1')

            # 5. ASGI lifespan.shutdown still closes signature_verifier when runtime.close() raises
            closed_flags = []

            class _BoomRuntime:
                def close(self):
                    raise RuntimeError('runtime-close-boom')

            class _TrackVerifier:
                def verify_request(self, *args, **kwargs):
                    pass

                def close(self):
                    closed_flags.append('verifier_closed')

            app = MultiTenantAsgiAdapter(_BoomRuntime(), signature_verifier=_TrackVerifier())
            events = iter([{'type': 'lifespan.shutdown'}])
            sent = []

            async def _recv():
                return next(events)

            async def _send(ev):
                sent.append(ev)

            asyncio.run(app({'type': 'lifespan'}, _recv, _send))
            self.assertEqual(closed_flags, ['verifier_closed'])
            self.assertEqual(sent[-1]['type'], 'lifespan.shutdown.failed')

            # 6. Mocked asyncpg verification for PostgresPlatformStateStore & PostgresNonceStore
            class _FakeTx:
                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return False

            shared_nonces: dict = {}
            shared_mods: dict = {}

            class _FakeConn:
                def __init__(self):
                    self.nonces = shared_nonces
                    self.mods = shared_mods
                    self.closed = False

                def is_closed(self):
                    return self.closed

                def transaction(self):
                    return _FakeTx()

                async def execute(self, sql, *args):
                    if 'INSERT INTO veronica_module_state' in sql:
                        t, clk, ptr, b64_v, sha, ver = args
                        self.mods[t] = {'clock_value': clk, 'pointers_json': ptr, 'bp02_db_b64': b64_v, 'bp02_db_sha256': sha, 'version': ver}
                    elif 'UPDATE veronica_module_state' in sql:
                        clk, ptr, b64_v, sha, ver, t = args
                        self.mods[t] = {'clock_value': clk, 'pointers_json': ptr, 'bp02_db_b64': b64_v, 'bp02_db_sha256': sha, 'version': ver}

                async def fetchval(self, sql, *args):
                    if 'pg_try_advisory_lock' in sql or 'pg_advisory_unlock' in sql:
                        return True
                    if 'SELECT version FROM veronica_module_state' in sql:
                        row = self.mods.get(args[0])
                        return None if row is None else row['version']
                    return None

                async def fetchrow(self, sql, *args):
                    if 'INSERT INTO veronica_replay_nonces' in sql:
                        nk, ts_v, ttl_v = args
                        now_v = int(time.time())
                        exp = max(now_v, int(ts_v)) + int(ttl_v)
                        prev = self.nonces.get(nk)
                        if prev is not None and prev >= now_v:
                            return None
                        self.nonces[nk] = exp
                        return {'nonce_key': nk}
                    if 'FROM veronica_module_state' in sql:
                        return self.mods.get(args[0])
                    return None

                async def close(self):
                    self.closed = True

            fake_mod = types.ModuleType('asyncpg')

            async def _fake_connect(dsn, timeout=10.0):
                return _FakeConn()

            fake_mod.connect = _fake_connect  # type: ignore[attr-defined]
            prev_mod = sys.modules.get('asyncpg')
            sys.modules['asyncpg'] = fake_mod
            try:
                pg_ns = PostgresNonceStore('postgresql://u:p@127.0.0.1:5432/db')
                try:
                    now_s = int(time.time())
                    self.assertTrue(pg_ns.check_and_record('k1:nonce-aaa', now_s, ttl_seconds=60))
                    self.assertFalse(pg_ns.check_and_record('k1:nonce-aaa', now_s, ttl_seconds=60))
                finally:
                    pg_ns.close()

                pg_ps = PostgresPlatformStateStore('postgresql://u:p@127.0.0.1:5432/db')
                try:
                    with pg_ps.module_lock('t-mock'):
                        nv = pg_ps.save_module_state(
                            tenant_id='t-mock', clock_value=20, pointers_json='{}',
                            bp02_db_b64='e30=', bp02_db_sha256='sha256:' + ('a' * 64), expected_version=0,
                        )
                        self.assertEqual(nv, 1)
                        loaded = pg_ps.load_module_state('t-mock')
                        self.assertEqual(loaded['version'], 1)
                        with self.assertRaisesRegex(RuntimeError, 'platform-state-version-conflict'):
                            pg_ps.save_module_state(
                                tenant_id='t-mock', clock_value=22, pointers_json='{}',
                                bp02_db_b64='e30=', bp02_db_sha256='sha256:' + ('b' * 64), expected_version=0,
                            )
                finally:
                    pg_ps.close()
            finally:
                if prev_mod is None:
                    sys.modules.pop('asyncpg', None)
                else:
                    sys.modules['asyncpg'] = prev_mod

    def test_p0_01_sqlite_wal_snapshot_consistency_under_concurrent_reader(self) -> None:
        """Regression for P0-01: online backup snapshots capture committed WAL rows even while an older reader holds WAL."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            wo_src = root / 'wo_src'
            wo_src.mkdir()
            db_path = wo_src / 'store.sqlite'

            init_conn = sqlite3.connect(str(db_path))
            try:
                init_conn.execute('PRAGMA journal_mode=WAL')
                init_conn.execute('CREATE TABLE records (id INTEGER PRIMARY KEY, val TEXT)')
                init_conn.commit()
                init_conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            finally:
                init_conn.close()

            # Hold an active read transaction on the old empty WAL snapshot.
            reader = sqlite3.connect(str(db_path))
            writer = sqlite3.connect(str(db_path))
            try:
                reader.execute('BEGIN')
                self.assertEqual(reader.execute('SELECT COUNT(*) FROM records').fetchone()[0], 0)

                # Commit a new write in WAL mode while reader holds the old snapshot.
                writer.execute("INSERT INTO records VALUES (1, 'committed-under-reader')")
                writer.commit()

                # Direct WAL checkpoint must fail closed when busy_timeout expires without completing.
                with self.assertRaisesRegex(RuntimeError, 'platform-state-wal-checkpoint-incomplete'):
                    checkpoint_sqlite_file(db_path, busy_timeout_ms=50)

                # WorkOrder pack/unpack MUST capture committed WAL row cleanly via SQLite Online Backup API.
                wo_b64, wo_dig = pack_workorder_stores(wo_src, ('store.sqlite',))
                wo_dst = root / 'wo_dst'
                unpack_workorder_stores(wo_dst, wo_b64, wo_dig, ('store.sqlite',))
                chk_wo = sqlite3.connect(str(wo_dst / 'store.sqlite'))
                try:
                    self.assertEqual(chk_wo.execute('PRAGMA quick_check').fetchall(), [('ok',)])
                    rows = chk_wo.execute('SELECT id, val FROM records').fetchall()
                    self.assertEqual(rows, [(1, 'committed-under-reader')])
                finally:
                    chk_wo.close()

                # Module BP02 pack/unpack MUST likewise capture committed WAL row cleanly.
                mod_b64, mod_dig = pack_module_bp02_store(db_path)
                mod_dst = root / 'mod_dst' / 'bp02_formal_admission.sqlite'
                unpack_module_bp02_store(mod_dst, mod_b64, mod_dig)
                chk_mod = sqlite3.connect(str(mod_dst))
                try:
                    self.assertEqual(chk_mod.execute('PRAGMA quick_check').fetchall(), [('ok',)])
                    rows = chk_mod.execute('SELECT id, val FROM records').fetchall()
                    self.assertEqual(rows, [(1, 'committed-under-reader')])
                finally:
                    chk_mod.close()
            finally:
                reader.close()
                writer.close()

            # Corrupted non-SQLite payload must fail closed on both pack and unpack.
            bad_dir = root / 'bad'
            bad_dir.mkdir()
            (bad_dir / 'corrupt.sqlite').write_bytes(b'not-a-valid-sqlite-database')
            with self.assertRaisesRegex(ValueError, 'platform-state-sqlite-corrupted:corrupt.sqlite'):
                pack_workorder_stores(bad_dir, ('corrupt.sqlite',))

            import base64
            import gzip
            import hashlib
            import json as _json

            bad_raw = b'not-a-valid-sqlite-database'
            bad_payload = _json.dumps(
                {'corrupt.sqlite': base64.b64encode(bad_raw).decode('ascii')},
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
            bad_dig = 'sha256:' + hashlib.sha256(bad_payload).hexdigest()
            bad_b64 = base64.b64encode(gzip.compress(bad_payload, mtime=0)).decode('ascii')
            with self.assertRaisesRegex(ValueError, 'platform-state-sqlite-corrupted:corrupt.sqlite'):
                unpack_workorder_stores(root / 'bad_dst', bad_b64, bad_dig, ('corrupt.sqlite',))
            self.assertFalse((root / 'bad_dst' / 'corrupt.sqlite').exists())

            # P2-NEW-01: Zero-byte .sqlite files must also be rejected fail-closed on pack and unpack.
            (bad_dir / 'empty.sqlite').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'platform-state-sqlite-corrupted:empty.sqlite'):
                pack_workorder_stores(bad_dir, ('empty.sqlite',))
            empty_payload = _json.dumps(
                {'empty.sqlite': base64.b64encode(b'').decode('ascii')},
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
            empty_dig = 'sha256:' + hashlib.sha256(empty_payload).hexdigest()
            empty_b64 = base64.b64encode(gzip.compress(empty_payload, mtime=0)).decode('ascii')
            with self.assertRaisesRegex(ValueError, 'platform-state-sqlite-corrupted:empty.sqlite'):
                unpack_workorder_stores(root / 'empty_dst', empty_b64, empty_dig, ('empty.sqlite',))

    def test_p2_hardening_lru_runners_external_llm_guard_deep_ready_openapi_and_nonce_durability(self) -> None:
        """Regression for P2-03, P2-04, P2-05, P2-06, P2-07 and stdlib HTTP probe query-param parity."""
        from veronica.tenant_runtime import (
            _make_multitenant_handler,
            build_default_llm_provider_from_env,
            build_openapi_schema,
        )
        from http.server import HTTPServer
        import json as _json
        import threading
        import urllib.request

        # 1. P2-07: Every POST operation in OpenAPI 3.1 schema declares a valid requestBody $ref to components.schemas.
        oa = build_openapi_schema()
        self.assertEqual(oa['openapi'], '3.1.0')
        schemas = oa['components']['schemas']
        post_ops = 0
        mutating_ops = 0
        for path_k, item in oa['paths'].items():
            for method in ('post', 'delete'):
                if method in item:
                    mutating_ops += 1
                    if method == 'post':
                        post_ops += 1
                    rb = item[method].get('requestBody')
                    self.assertIsInstance(rb, dict, msg=f'missing requestBody on {method.upper()} {path_k}')
                    ref = rb['content']['application/json']['schema']['$ref']
                    schema_name = ref.split('/')[-1]
                    self.assertIn(schema_name, schemas, msg=f'unresolved schema {ref} on {method.upper()} {path_k}')
        self.assertGreaterEqual(post_ops, 30 + 3)
        self.assertGreaterEqual(mutating_ops, 36 + 4)

        # 2. P2-05: VERONICA_REQUIRE_EXTERNAL_LLM=1 fails closed when VERONICA_LLM_BASE_URL is unset.
        prev_req = os.environ.get('VERONICA_REQUIRE_EXTERNAL_LLM')
        prev_url = os.environ.get('VERONICA_LLM_BASE_URL')
        try:
            os.environ['VERONICA_REQUIRE_EXTERNAL_LLM'] = '1'
            os.environ.pop('VERONICA_LLM_BASE_URL', None)
            with self.assertRaisesRegex(ValueError, 'llm-provider-external-required'):
                build_default_llm_provider_from_env()
        finally:
            if prev_req is None:
                os.environ.pop('VERONICA_REQUIRE_EXTERNAL_LLM', None)
            else:
                os.environ['VERONICA_REQUIRE_EXTERNAL_LLM'] = prev_req
            if prev_url is None:
                os.environ.pop('VERONICA_LLM_BASE_URL', None)
            else:
                os.environ['VERONICA_LLM_BASE_URL'] = prev_url

        # 3. P2-03: PostgresNonceStore defaults to durable WAL-logged table and supports max_entries validation.
        pg_durable = PostgresNonceStore('postgresql://u:p@127.0.0.1:5432/db')
        self.assertTrue(pg_durable._durable)
        pg_durable.close()
        pg_unlogged = PostgresNonceStore('postgresql://u:p@127.0.0.1:5432/db', durable=False)
        self.assertFalse(pg_unlogged._durable)
        pg_unlogged.close()
        with self.assertRaisesRegex(ValueError, 'nonce-store-invalid-max-entries'):
            PostgresNonceStore('postgresql://u:p@127.0.0.1:5432/db', max_entries=-1)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 4. P2-04: Bounded LRU eviction for cached per-tenant agent runners.
            rt = MultiTenantPlatformRuntime(
                root / 'lru_rt',
                modules_root=REPO_ROOT / 'modules',
                max_cached_agent_runners=2,
            )
            try:
                for tid in ('tenant-1', 'tenant-2', 'tenant-3'):
                    rt.issue_agent_grant(
                        tid, 'p-1', tid,
                        {'grant_id': f'g-{tid}', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50, 'max_tokens_per_call': 20},
                    )
                self.assertEqual(rt.runtime_counts()['cached_agent_runner_count'], 2)
                # Evicted tenant-1 seamlessly reloads from SQLite on demand with its grant intact!
                listed = rt.list_agent_grants('tenant-1', 'p-1', 'tenant-1')
                self.assertEqual(listed['grant_count'], 1)
                self.assertEqual(rt.runtime_counts()['cached_agent_runner_count'], 2)

                # In-flight leased runner MUST NOT be closed while another tenant triggers LRU eviction.
                with rt._lease_agent_runner('tenant-1', 'p-1', 'tenant-1') as leased_t1:
                    rt.issue_agent_grant(
                        'tenant-4', 'p-1', 'tenant-4',
                        {'grant_id': 'g-t4', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50, 'max_tokens_per_call': 20},
                    )
                    rt.issue_agent_grant(
                        'tenant-5', 'p-1', 'tenant-5',
                        {'grant_id': 'g-t5', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50, 'max_tokens_per_call': 20},
                    )
                    # Leased tenant-1 runner must remain open and usable across concurrent evictions!
                    self.assertEqual(
                        leased_t1.list_grants(caller_tenant_id='tenant-1', caller_principal_id='p-1')['grant_count'],
                        1,
                    )
                self.assertEqual(rt.runtime_counts()['cached_agent_runner_count'], 2)

                # 5. P2-05 & P2-06: Readiness reports llm_provider_mode, verifies writeability, and stdlib HTTP supports ?probe=1.
                is_ready, ready_body = rt.readiness()
                self.assertTrue(is_ready)
                self.assertEqual(ready_body['llm_provider_mode'], 'stub')
                self.assertEqual(ready_body['checks']['data_dir'], 'ok')
                self.assertEqual(ready_body['checks']['sqlite'], 'ok')

                srv = HTTPServer(('127.0.0.1', 0), _make_multitenant_handler(rt))
                port = srv.server_address[1]
                t_srv = threading.Thread(target=srv.serve_forever, daemon=True)
                t_srv.start()
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/health?probe=1', timeout=5) as r_h:
                        self.assertEqual(r_h.status, 200)
                        self.assertEqual(_json.loads(r_h.read().decode('utf-8'))['status'], 'ok')
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/ready?probe=1', timeout=5) as r_r:
                        self.assertEqual(r_r.status, 200)
                        self.assertEqual(_json.loads(r_r.read().decode('utf-8'))['status'], 'ready')
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t_srv.join(timeout=3.0)

                # P2-NEW-05: Probe unlink failure MUST mark readiness not_ready (never silently ready).
                from unittest import mock as _mock

                orig_unlink = Path.unlink

                def _fail_probe_unlink(self_p, *a, **kw):
                    if self_p.name.startswith('.veronica_ready_probe.'):
                        raise OSError('simulated-unlink-failure')
                    return orig_unlink(self_p, *a, **kw)

                with _mock.patch.object(Path, 'unlink', _fail_probe_unlink):
                    ok_ul, body_ul = rt.readiness()
                    self.assertFalse(ok_ul)
                    self.assertEqual(body_ul['status'], 'not_ready')
                    self.assertEqual(body_ul['checks']['data_dir'], 'storage-unavailable')
                # Clean up any leftover probe file from the mocked unlink failure.
                for leftover in rt._tenants_root.glob('.veronica_ready_probe.*'):
                    orig_unlink(leftover)

                # Read-only tenants root must make readiness fail closed (not_ready / storage-unavailable).
                tenants_root = rt._tenants_root
                tenants_root.chmod(0o555)
                try:
                    if os.geteuid() != 0:
                        ok_ro, body_ro = rt.readiness()
                        self.assertFalse(ok_ro)
                        self.assertEqual(body_ro['status'], 'not_ready')
                        self.assertEqual(body_ro['checks']['data_dir'], 'storage-unavailable')
                finally:
                    tenants_root.chmod(0o755)
            finally:
                rt.close()

            # P2-NEW-04: Closed runtime MUST fail closed instead of allocating new runners.
            with self.assertRaisesRegex(RuntimeError, 'multitenant-runtime-closed'):
                rt.list_agent_grants('tenant-1', 'p-1', 'tenant-1')
            self.assertEqual(rt.runtime_counts()['cached_agent_runner_count'], 0)

    def test_p2_r2_lifecycle_drain_nonce_startup_and_subprocess_group_reap(self) -> None:
        """Regressions for P2-R2-01 (tool-loop close drain), P2-R2-02 (UNLOGGED fail-closed check), P2-R2-03 (killpg on normal exit)."""
        import hashlib
        import json
        import threading
        from unittest import mock as _mock
        import types as _types
        from veronica.adapters.llm_provider_boundary import (
            LlmToolCall as _LlmTC,
            _build_normalized_response as _build_llm_resp,
        )
        from veronica.adapters.postgres_store_boundary import check_postgres_durable_nonce_table
        from veronica.module_host import GovernedModuleHost, _canonical_digest as _mod_digest

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # 1. P2-R2-01: An already-admitted execute_agent_tool_loop MUST finish invoke_module even
            # if rt.close() is invoked mid-turn, while post-close new operations fail closed immediately.
            class _BarrierToolProvider:
                provider_id = 'barrier-tool-provider'

                def __init__(self, entered_ev: threading.Event, allow_ev: threading.Event) -> None:
                    self._entered = entered_ev
                    self._allow = allow_ev
                    self._step = 0

                def complete(self, request):
                    self._step += 1
                    if self._step == 1:
                        self._entered.set()
                        self._allow.wait(timeout=5.0)
                        return _build_llm_resp(
                            content='',
                            finish_reason='tool_calls',
                            model=request.model,
                            provider_id=self.provider_id,
                            prompt_tokens=2,
                            completion_tokens=2,
                            total_tokens=4,
                            tool_calls=(
                                _LlmTC(
                                    call_id='tc-1',
                                    name='echo_governed_module',
                                    arguments_json='{"message":"across-close"}',
                                ),
                            ),
                        )
                    return _build_llm_resp(
                        content='tool-loop-completed-across-close',
                        finish_reason='stop',
                        model=request.model,
                        provider_id=self.provider_id,
                        prompt_tokens=2,
                        completion_tokens=3,
                        total_tokens=5,
                    )

            entered = threading.Event()
            allow = threading.Event()
            rt = MultiTenantPlatformRuntime(
                root / 'drain_rt',
                modules_root=REPO_ROOT / 'modules',
                llm_provider=_BarrierToolProvider(entered, allow),
            )
            rt.admit_module('tenant-drain', 'p-1', 'tenant-drain', 'echo_governed_module')
            rt.issue_agent_grant(
                'tenant-drain',
                'p-1',
                'tenant-drain',
                {
                    'grant_id': 'g-drain',
                    'allowed_models': ['gpt-4o-mini'],
                    'budget_token_limit': 500,
                    'max_tokens_per_call': 200,
                },
            )
            loop_res: list = []
            loop_err: list = []

            def _run_loop() -> None:
                try:
                    res = rt.execute_agent_tool_loop(
                        'tenant-drain',
                        'p-1',
                        'tenant-drain',
                        {
                            'grant_id': 'g-drain',
                            'work_order_id': 'wo-drain',
                            'model': 'gpt-4o-mini',
                            'max_tokens': 20,
                            'messages': [{'role': 'user', 'content': 'run tool'}],
                            'tools': [
                                {
                                    'name': 'echo_governed_module',
                                    'description': 'Echo message',
                                    'parameters': {'type': 'object', 'properties': {'message': {'type': 'string'}}},
                                }
                            ],
                        },
                    )
                    loop_res.append(res)
                except BaseException as exc:
                    loop_err.append(exc)

            t_loop = threading.Thread(target=_run_loop)
            t_loop.start()
            self.assertTrue(entered.wait(timeout=5.0))
            rt.close()
            # New external callers are rejected immediately after close(), before loop finishes.
            with self.assertRaisesRegex(RuntimeError, 'multitenant-runtime-closed'):
                rt.invoke_module('tenant-drain', 'p-1', 'tenant-drain', 'echo_governed_module', {'message': 'after-close'})
            allow.set()
            t_loop.join(timeout=5.0)
            self.assertEqual(loop_err, [])
            self.assertEqual(len(loop_res), 1)
            self.assertEqual(loop_res[0]['status'], 'completed')
            self.assertEqual(len(loop_res[0]['tool_invocations']), 1)
            counts_after = rt.runtime_counts()
            self.assertEqual(counts_after['loaded_runtime_count'], 0)
            self.assertEqual(counts_after['cached_agent_runner_count'], 0)

            # 2. P2-R2-02: Fake asyncpg returning b'u' for relpersistence fails closed on verify_startup & readiness check.
            for fake_relp in (b'u', 'u'):
                class _FakeUnloggedConn:
                    def transaction(self):
                        class _Tx:
                            async def __aenter__(self):
                                return self
                            async def __aexit__(self, *a):
                                return False
                        return _Tx()

                    async def execute(self, *a, **kw):
                        return 'OK'

                    async def fetchval(self, *a, **kw):
                        return fake_relp

                    async def close(self):
                        return None

                async def _fake_connect(*a, **kw):
                    return _FakeUnloggedConn()

                fake_mod = _types.SimpleNamespace(connect=_fake_connect)
                with _mock.patch.dict(sys.modules, {'asyncpg': fake_mod}):
                    pg_ns = PostgresNonceStore('postgresql://u:p@127.0.0.1:5432/db', durable=True)
                    try:
                        with self.assertRaisesRegex(RuntimeError, 'nonce-store-existing-table-unlogged-migration-required'):
                            pg_ns.verify_startup()
                    finally:
                        pg_ns.close()
                    ok_chk, status_chk = check_postgres_durable_nonce_table('postgresql://u:p@127.0.0.1:5432/db')
                    self.assertFalse(ok_chk)
                    self.assertEqual(status_chk, 'nonce-store-existing-table-unlogged-migration-required')

            # 3. P2-R2-03: POSIX normal exit from subprocess module kills spawned descendants in its process group.
            if os.name == 'posix':
                mod_root = root / 'mods'
                mod_dir = mod_root / 'spawn_mod'
                mod_dir.mkdir(parents=True, exist_ok=True)
                pid_file = root / 'grandchild.pid'
                entry = mod_dir / 'module.py'
                entry.write_text(
                    'import os, subprocess, sys\n'
                    'def handle(payload):\n'
                    '    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], close_fds=True)\n'
                    f'    open({str(pid_file)!r}, "w").write(str(p.pid))\n'
                    '    return {"spawned_pid": p.pid}\n',
                    encoding='utf-8',
                )
                entry_sha = 'sha256:' + hashlib.sha256(entry.read_bytes()).hexdigest()
                manifest = {
                    'format': 'veronica-module-manifest-v1',
                    'module_id': 'spawn-mod',
                    'version': '0.1.0',
                    'capabilities': ['test.spawn'],
                    'entrypoint': 'module.py',
                    'entrypoint_sha256': entry_sha,
                    'dependency_ids': [],
                    'prototype_only': True,
                }
                manifest_body = dict(manifest)
                manifest['manifest_digest'] = _mod_digest(manifest_body)
                (mod_dir / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
                host = GovernedModuleHost(
                    root / 'mod_state',
                    mod_root,
                    execution_isolation='subprocess',
                    subprocess_timeout_seconds=5.0,
                )
                try:
                    host.admit_and_activate('spawn_mod', now=20)
                    inv_res = host.invoke_module('spawn_mod', {'ping': 1}, now=21)
                    gc_pid = int(inv_res['result']['spawned_pid'])
                    deadline = time.monotonic() + 2.0
                    alive = True
                    while time.monotonic() < deadline:
                        try:
                            os.kill(gc_pid, 0)
                            time.sleep(0.05)
                        except ProcessLookupError:
                            alive = False
                            break
                    if alive:
                        try:
                            os.kill(gc_pid, 9)
                        except OSError:
                            pass
                    self.assertFalse(alive, msg=f'grandchild pid {gc_pid} survived normal module subprocess exit')
                finally:
                    host.close()

    def test_p2_r3_01_serve_http_and_asgi_startup_failure_zero_nonce_thread_leak(self) -> None:
        """Regression for P2-R3-01: repeated failed serve_multitenant_http startups must leak zero veronica-pg-nonces threads."""
        import threading
        from unittest import mock as _mock
        import types as _types
        from veronica.tenant_runtime import serve_multitenant_http

        class _FakeLoggedConn:
            def transaction(self):
                class _Tx:
                    async def __aenter__(self):
                        return self
                    async def __aexit__(self, *a):
                        return False
                return _Tx()

            async def execute(self, *a, **kw):
                return 'OK'

            async def fetchval(self, *a, **kw):
                return 'p'

            async def close(self):
                return None

        async def _fake_connect(*a, **kw):
            return _FakeLoggedConn()

        fake_mod = _types.SimpleNamespace(connect=_fake_connect)
        baseline_nonce_threads = [t for t in threading.enumerate() if t.name == 'veronica-pg-nonces' and t.is_alive()]

        with tempfile.TemporaryDirectory() as td, _mock.patch.dict(sys.modules, {'asyncpg': fake_mod}), _mock.patch.dict(
            os.environ, {'VERONICA_AGENT_POSTGRES_DSN': 'postgresql://u:p@127.0.0.1:5432/db'}
        ):
            data_dir = Path(td) / 'http_fail'
            # 1. Invalid HMAC secret must fail BEFORE PostgresNonceStore even spawns a worker thread.
            for _ in range(3):
                with self.assertRaises(ValueError):
                    serve_multitenant_http(data_dir, require_hmac=True, secret='short')
                time.sleep(0.05)
                alive_now = [t for t in threading.enumerate() if t.name == 'veronica-pg-nonces' and t.is_alive()]
                self.assertEqual(len(alive_now), len(baseline_nonce_threads))

            # 2. Failure AFTER PostgresNonceStore.verify_startup() (missing RBAC file) must cleanly close and join thread.
            valid_secret = 'x' * 40
            for _ in range(3):
                with self.assertRaises(Exception):
                    serve_multitenant_http(
                        data_dir,
                        require_hmac=True,
                        secret=valid_secret,
                        rbac_policy_file=Path(td) / 'nonexistent_rbac.json',
                    )
                time.sleep(0.05)
                alive_now = [t for t in threading.enumerate() if t.name == 'veronica-pg-nonces' and t.is_alive()]
                self.assertEqual(len(alive_now), len(baseline_nonce_threads))


if __name__ == '__main__':
    unittest.main()
