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
    pack_workorder_stores,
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
        # 1. InMemoryNonceStore bounded FIFO eviction & replay rejection
        mem = InMemoryNonceStore(max_entries=2)
        self.assertIsInstance(mem, NonceStorePort)
        now = int(time.time())
        self.assertTrue(mem.check_and_record('k:n1', now, ttl_seconds=60))
        self.assertFalse(mem.check_and_record('k:n1', now, ttl_seconds=60))
        self.assertTrue(mem.check_and_record('k:n2', now, ttl_seconds=60))
        self.assertTrue(mem.check_and_record('k:n3', now, ttl_seconds=60))
        self.assertFalse(mem.check_and_record('k:n2', now, ttl_seconds=60))
        self.assertFalse(mem.check_and_record('k:n3', now, ttl_seconds=60))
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
            timeout=15,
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
            (src_wo / 'a.sqlite').write_bytes(b'a')
            (src_wo / 'b.sqlite').write_bytes(b'b')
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
                        nk, exp, now_v = args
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


if __name__ == '__main__':
    unittest.main()
