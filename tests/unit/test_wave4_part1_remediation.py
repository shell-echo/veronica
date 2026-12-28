"""Wave 4 Part 1 backend remediation regression tests (P2-08 cycle break, P2-07 bounded lock pools)."""

from __future__ import annotations

import ast
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import threading
import time
import unittest

import veronica.adapters.ed25519_boundary as ed25519_boundary
import veronica.adapters.office_engine_boundary as office_engine_boundary
import veronica.adapters.signature_boundary as signature_boundary
import veronica.interservice_auth as interservice_auth
import veronica.multi_process_topology as multi_process_topology
from veronica.lock_pool import KeyedLockHandle, RefCountedLockPool
from veronica.tenant_runtime import MultiTenantPlatformRuntime
from veronica.uploads import UploadStore


REPO_ROOT = Path(__file__).resolve().parents[2]


def _imported_veronica_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith('veronica'):
                    found.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith('veronica'):
            found.add(node.module)
    return found


class Wave4Part1InterserviceAuthCycleTests(unittest.TestCase):
    """P2-08: Zero-dep `veronica.interservice_auth` breaks `signature_boundary <-> multi_process_topology` cycle."""

    def test_cycle_is_broken_and_interservice_auth_has_zero_internal_or_third_party_deps(self) -> None:
        ia_path = REPO_ROOT / 'src/veronica/interservice_auth.py'
        sb_path = REPO_ROOT / 'src/veronica/adapters/signature_boundary.py'
        ed_path = REPO_ROOT / 'src/veronica/adapters/ed25519_boundary.py'
        http_path = REPO_ROOT / 'src/veronica/adapters/http_boundary.py'

        self.assertEqual(_imported_veronica_modules(ia_path), set())
        self.assertNotIn('veronica.multi_process_topology', _imported_veronica_modules(sb_path))
        self.assertNotIn('veronica.multi_process_topology', _imported_veronica_modules(ed_path))
        self.assertNotIn('veronica.multi_process_topology', _imported_veronica_modules(http_path))
        self.assertIn('veronica.interservice_auth', _imported_veronica_modules(sb_path))
        self.assertIn('veronica.interservice_auth', _imported_veronica_modules(ed_path))

    def test_identity_preserving_reexports_at_legacy_import_paths(self) -> None:
        self.assertIs(signature_boundary.InterserviceAuthVerifier, interservice_auth.InterserviceAuthVerifier)
        self.assertIs(multi_process_topology.InterserviceAuthVerifier, interservice_auth.InterserviceAuthVerifier)
        self.assertIs(signature_boundary.NonceStorePort, interservice_auth.NonceStorePort)
        self.assertIs(signature_boundary.SignatureVerificationError, interservice_auth.SignatureVerificationError)
        self.assertIs(signature_boundary.NonceStoreCapacityError, interservice_auth.NonceStoreCapacityError)
        self.assertIs(ed25519_boundary.SignatureVerificationError, interservice_auth.SignatureVerificationError)
        self.assertIs(ed25519_boundary.NonceStorePort, interservice_auth.NonceStorePort)
        self.assertIs(multi_process_topology.extract_v2_signing_context, interservice_auth.extract_v2_signing_context)
        self.assertIs(multi_process_topology.normalize_unique_headers, interservice_auth.normalize_unique_headers)
        self.assertIs(multi_process_topology.sign_interservice_headers, interservice_auth.sign_interservice_headers)
        self.assertIs(multi_process_topology.SIG_VERSION_HEADER, interservice_auth.SIG_VERSION_HEADER)
        self.assertIs(multi_process_topology.SIGNED_HEADERS_HEADER, interservice_auth.SIGNED_HEADERS_HEADER)
        self.assertIs(multi_process_topology.SENSITIVE_ROUTING_HEADERS, interservice_auth.SENSITIVE_ROUTING_HEADERS)

    def test_hmac_v2_sign_verify_replay_and_rotation(self) -> None:
        secret1 = 'wave4-primary-secret-0123456789'
        secret2 = 'wave4-rotated-secret-9876543210'
        store = signature_boundary.InMemoryNonceStore()
        verifier = interservice_auth.InterserviceAuthVerifier(
            secret2,
            previous_secret=secret1,
            nonce_store=store,
        )
        adapter = signature_boundary.HmacSignatureAdapter(verifier)
        headers = interservice_auth.sign_interservice_headers(
            secret1,
            'POST',
            '/v1/tenants/acme/test',
            b'{"ok":true}',
            extra_headers={'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice'},
            sig_version=2,
        )
        adapter.verify_request(
            'POST',
            '/v1/tenants/acme/test',
            headers,
            b'{"ok":true}',
            extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id'),
            require_v2=True,
        )
        with self.assertRaises(interservice_auth.SignatureVerificationError):
            adapter.verify_request(
                'POST',
                '/v1/tenants/acme/test',
                headers,
                b'{"ok":true}',
                extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id'),
                require_v2=True,
            )


class Wave4Part1BoundedLockPoolTests(unittest.TestCase):
    """P2-07: Ref-counted lock pools bound memory to active keys and eliminate stale background refs."""

    def test_pool_evicts_idle_keys_and_stays_bounded(self) -> None:
        pool: RefCountedLockPool[str] = RefCountedLockPool(lock_factory=threading.Lock)
        for i in range(500):
            key = f'tenant-{i}'
            with pool.lock(key):
                self.assertEqual(len(pool), 1)
                self.assertIn(key, pool)
            self.assertEqual(len(pool), 0)
            self.assertNotIn(key, pool)

    def test_pool_supports_rlock_reentrancy_and_evicts_only_on_outer_exit(self) -> None:
        pool: RefCountedLockPool[tuple[str, str]] = RefCountedLockPool(lock_factory=threading.RLock)
        handle = pool.lock(('t1', 's1'))
        with handle:
            self.assertEqual(len(pool), 1)
            with handle:
                self.assertEqual(len(pool), 1)
            self.assertEqual(len(pool), 1)
        self.assertEqual(len(pool), 0)

    def test_pool_serializes_concurrent_threads_sharing_same_handle_and_evicts(self) -> None:
        pool: RefCountedLockPool[str] = RefCountedLockPool(lock_factory=threading.RLock)
        shared_handle = pool.lock('shared-key')
        active = 0
        max_concurrent = 0
        guard = threading.Lock()

        def worker(use_shared: bool) -> None:
            nonlocal active, max_concurrent
            lock_obj = shared_handle if use_shared else pool.lock('shared-key')
            for _ in range(25):
                with lock_obj:
                    with guard:
                        active += 1
                        if active > max_concurrent:
                            max_concurrent = active
                    time.sleep(0.0005)
                    with guard:
                        active -= 1

        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(worker, idx % 2 == 0) for idx in range(8)]
            for f in futs:
                f.result()

        self.assertEqual(max_concurrent, 1)
        self.assertEqual(len(pool), 0)

    def test_pool_timeout_raises_and_cleans_up_refcount(self) -> None:
        pool: RefCountedLockPool[str] = RefCountedLockPool(lock_factory=threading.Lock)
        entered = threading.Event()
        release = threading.Event()

        def holder() -> None:
            with pool.acquire('busy'):
                entered.set()
                release.wait(timeout=5.0)

        t = threading.Thread(target=holder)
        t.start()
        self.assertTrue(entered.wait(timeout=2.0))
        try:
            with self.assertRaisesRegex(TimeoutError, 'custom-timeout'):
                with pool.acquire('busy', timeout=0.03, timeout_error='custom-timeout'):
                    pass
        finally:
            release.set()
            t.join(timeout=2.0)

        self.assertEqual(len(pool), 0)

    def test_uploads_companion_reacquires_lock_by_key_without_stale_ref(self) -> None:
        """Background upload companion thread synchronizes with new foreground lock after eviction."""
        pool: RefCountedLockPool[tuple[str, str]] = RefCountedLockPool(lock_factory=threading.RLock)
        key = ('tenant-a', 'sess-1')
        foreground_holding = threading.Event()
        companion_entered = threading.Event()
        companion_overlap = False

        with tempfile.TemporaryDirectory() as tmp:
            store = UploadStore(Path(tmp))
            try:
                # Simulate dispatch exiting and evicting the pool entry first
                lock_factory = lambda: pool.lock(key)
                with lock_factory():
                    self.assertEqual(len(pool), 1)
                self.assertEqual(len(pool), 0)

                # Now a foreground request acquires a fresh lock for the SAME key
                def foreground() -> None:
                    nonlocal companion_overlap
                    with pool.lock(key):
                        foreground_holding.set()
                        time.sleep(0.08)
                        if companion_entered.is_set():
                            companion_overlap = True

                fg_thread = threading.Thread(target=foreground)
                fg_thread.start()
                self.assertTrue(foreground_holding.wait(timeout=2.0))

                def fake_authorize() -> str:
                    companion_entered.set()
                    return 'grant-1'

                # Invoke _companion with the factory (same as UploadStore.dispatch passes to background thread)
                store._companion(
                    '.txt',
                    b'hello',
                    'up_1-a.txt',
                    lambda **kwargs: {'exec': {'result': {'exit_code': 0}}},
                    lock_factory,
                    fake_authorize,
                    {'upload_id': 'up_1'},
                )
                fg_thread.join(timeout=2.0)
            finally:
                store.close()

        self.assertFalse(companion_overlap, 'companion must not overlap with new lock for same key')
        self.assertTrue(companion_entered.is_set())
        self.assertEqual(len(pool), 0)

    def test_runtime_and_office_session_manager_use_bounded_lock_pools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp))
            try:
                self.assertIsInstance(rt._computer_control_locks, RefCountedLockPool)
                self.assertIsInstance(rt._module_op_locks, RefCountedLockPool)

                for i in range(20):
                    ctrl_lock = rt._session_control_lock('tenant-a', f'sess-{i}')
                    mod_lock = rt._get_module_op_lock(f'tenant-{i}')
                    self.assertIsInstance(ctrl_lock, KeyedLockHandle)
                    self.assertIsInstance(mod_lock, KeyedLockHandle)
                    with ctrl_lock:
                        self.assertEqual(len(rt._computer_control_locks), 1)
                    with mod_lock:
                        self.assertEqual(len(rt._module_op_locks), 1)
                self.assertEqual(len(rt._computer_control_locks), 0)
                self.assertEqual(len(rt._module_op_locks), 0)

                # Check OfficeSessionManager._source_write_locks uses RefCountedLockPool
                preview_svc = rt.preview_service
                office_mgr = preview_svc.office_sessions
                self.assertIsInstance(office_mgr._source_write_locks, RefCountedLockPool)
                for i in range(20):
                    src_lock = office_mgr.source_write_lock('tenant-a', f'sandbox:sess-1:/tmp/f{i}.xlsx')
                    self.assertIsInstance(src_lock, KeyedLockHandle)
                    with src_lock:
                        self.assertEqual(len(office_mgr._source_write_locks), 1)
                self.assertEqual(len(office_mgr._source_write_locks), 0)
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
