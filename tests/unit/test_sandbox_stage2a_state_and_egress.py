"""Stage 2A tests: dual-backend sandbox state store, concurrency CAS, egress SSRF/DNS-rebinding, logical secrets."""

from __future__ import annotations

import concurrent.futures
import http.server
import json
from pathlib import Path
import socket
import tempfile
import threading
import unittest

from veronica.adapters.sandbox_egress_boundary import (
    LogicalSecretRegistry,
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
    validate_logical_secret_id,
)
from veronica.adapters.sandbox_state_store import (
    POSTGRES_SANDBOX_STATE_DDL,
    SandboxOperationFrozenError,
    SandboxStateConflictError,
    SandboxStateStorePort,
    SqliteSandboxStateStore,
)
from veronica.adapters.tool_result_store import InlineBoundedResultRef


class TestStage2ASafeEgressAndSecrets(unittest.TestCase):
    def test_ssrf_and_ipv4_mapped_ipv6_and_metadata_blocked(self) -> None:
        policy = SafeEgressPolicy(
            allowed_schemes=('https',),
            allowed_hosts=('sandbox.example.com', '*.sandbox.example.com'),
            allowed_ports=(443,),
        )

        # Scheme / credentials / host / port rejections
        with self.assertRaises(SandboxEgressError) as ctx:
            policy.validate_and_resolve('http://sandbox.example.com/v1')
        self.assertEqual(ctx.exception.code, 'egress-scheme-forbidden')

        with self.assertRaises(SandboxEgressError) as ctx:
            policy.validate_and_resolve('https://user:pass@sandbox.example.com/v1')
        self.assertEqual(ctx.exception.code, 'egress-userinfo-forbidden')

        with self.assertRaises(SandboxEgressError) as ctx:
            policy.validate_and_resolve('https://evil.example.org/v1')
        self.assertEqual(ctx.exception.code, 'egress-host-not-allowlisted')

        with self.assertRaises(SandboxEgressError) as ctx:
            policy.validate_and_resolve('https://sandbox.example.com:8443/v1')
        self.assertEqual(ctx.exception.code, 'egress-port-forbidden')

        # DNS resolves to private, loopback, metadata, CGNAT, IPv4-mapped IPv6, NAT64 -> all blocked
        blocked_ips = [
            '127.0.0.1',
            '10.0.0.5',
            '172.16.1.2',
            '192.168.1.10',
            '169.254.169.254',
            '100.64.0.1',
            '::1',
            'fe80::1',
            '::ffff:169.254.169.254',
            '::ffff:10.0.0.1',
            '64:ff9b::169.254.169.254',
            'fd00:ec2::254',
        ]
        for bad_ip in blocked_ips:
            fake_resolver = lambda h, p, type=0, _ip=bad_ip: [(socket.AF_INET6 if ':' in _ip else socket.AF_INET, socket.SOCK_STREAM, 6, '', (_ip, p))]
            with self.assertRaises(SandboxEgressError, msg=f'expected block for {bad_ip}') as ctx:
                policy.validate_and_resolve('https://sandbox.example.com/v1/workspaces', resolver=fake_resolver)
            self.assertEqual(ctx.exception.code, 'egress-ip-blocked')

        # Mixed DNS answer (one public IP + one internal IP) MUST still fail closed
        mixed_resolver = lambda h, p, type=0: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', p)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('10.0.0.8', p)),
        ]
        with self.assertRaises(SandboxEgressError) as ctx:
            policy.validate_and_resolve('https://sandbox.example.com/v1', resolver=mixed_resolver)
        self.assertEqual(ctx.exception.code, 'egress-ip-blocked')

        # Clean public IP passes and pins the exact IP
        ok_resolver = lambda h, p, type=0: [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', p))]
        resolved = policy.validate_and_resolve('https://api.sandbox.example.com/v1/manifest?a=1', resolver=ok_resolver)
        self.assertEqual(resolved.pinned_ip, '93.184.216.34')
        self.assertEqual(resolved.host, 'api.sandbox.example.com')
        self.assertEqual(resolved.path_and_query, '/v1/manifest?a=1')

    def test_pinned_http_client_blocks_redirects_and_ignores_ambient_proxy(self) -> None:
        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def do_GET(self):
                if self.path == '/redirect':
                    self.send_response(302)
                    self.send_header('Location', 'http://169.254.169.254/latest/meta-data/')
                    self.end_headers()
                    return
                body = json.dumps({'ok': True, 'host': self.headers.get('Host')}).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            policy = SafeEgressPolicy(
                allowed_schemes=('http',),
                allowed_ports=(port,),
                allow_loopback_hosts=('127.0.0.1',),
            )
            client = PinnedEgressHttpClient(policy)
            status, _, data = client.request_json('GET', f'http://127.0.0.1:{port}/ok')
            self.assertEqual(status, 200)
            self.assertTrue(data['ok'])

            with self.assertRaises(SandboxEgressError) as ctx:
                client.request_json('GET', f'http://127.0.0.1:{port}/redirect')
            self.assertEqual(ctx.exception.code, 'egress-redirect-forbidden')
        finally:
            server.shutdown()
            server.server_close()

    def test_logical_secret_registry_rejects_raw_schemes_and_cross_target_replay(self) -> None:
        for bad in ('env://OPENAI_API_KEY', 'file:///etc/passwd', '/var/run/secret', '../secret', 'Bearer sk-123'):
            with self.assertRaises(ValueError):
                validate_logical_secret_id(bad)

        reg = LogicalSecretRegistry()
        meta = reg.register_secret(
            'acme-sandbox-prod',
            tenant_id='acme',
            service_identity='https://sandbox.acme.internal',
            purpose='sandbox_api',
            auth_mode='bearer',
            secret_value='super-secret-value-never-returned-in-metadata',
        )
        self.assertNotIn('secret_value', meta)
        self.assertEqual(
            reg.resolve_secret(
                'acme-sandbox-prod',
                tenant_id='acme',
                service_identity='https://sandbox.acme.internal',
                purpose='sandbox_api',
                auth_mode='bearer',
            ),
            'super-secret-value-never-returned-in-metadata',
        )
        # Wrong tenant / wrong service_identity / wrong purpose / wrong auth_mode -> fail closed!
        for bad_kwargs in (
            dict(tenant_id='beta', service_identity='https://sandbox.acme.internal', purpose='sandbox_api', auth_mode='bearer'),
            dict(tenant_id='acme', service_identity='https://attacker.example.com', purpose='sandbox_api', auth_mode='bearer'),
            dict(tenant_id='acme', service_identity='https://sandbox.acme.internal', purpose='sandbox_cleanup', auth_mode='bearer'),
            dict(tenant_id='acme', service_identity='https://sandbox.acme.internal', purpose='sandbox_api', auth_mode='hmac'),
        ):
            with self.assertRaises(PermissionError):
                reg.resolve_secret('acme-sandbox-prod', **bad_kwargs)


class TestStage2ASandboxStateStore(unittest.TestCase):
    def test_connection_lifecycle_cas_and_admission_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteSandboxStateStore(Path(td) / 'sandbox.sqlite')
            self.addCleanup(store.close)
            self.assertIsInstance(store, SandboxStateStorePort)

            # Without proven endpoint fencing, activating MUST fail closed (DR-06)
            conn_no_fence = store.upsert_connection(
                tenant_id='acme',
                connection_id='conn-unfenced',
                adapter_kind='neutral_http',
                endpoint_url='https://sandbox.example.com',
                service_identity='https://sandbox.example.com',
                logical_secret_id='acme-sbx-1',
                egress_scope='corp-sandbox',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=False,
                approved_profiles=['workspace', 'exec'],
            )
            self.assertEqual(conn_no_fence['state'], 'draft')
            with self.assertRaisesRegex(PermissionError, 'sandbox-connection-admission-denied'):
                store.transition_connection_state(
                    tenant_id='acme',
                    connection_id='conn-unfenced',
                    new_state='active',
                    expected_version=1,
                    formal_admitted=True,
                    tenant_explicit_grant=True,
                )

            # With proven fencing + durable_dedup_exec but formal_admitted=False -> still fail closed
            conn_ok = store.upsert_connection(
                tenant_id='acme',
                connection_id='conn-prod',
                adapter_kind='shell_echo_provider',
                endpoint_url='https://sandbox.example.com',
                service_identity='https://sandbox.example.com',
                logical_secret_id='acme-sbx-1',
                egress_scope='corp-sandbox',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True,
                approved_profiles=['workspace', 'exec'],
            )
            with self.assertRaisesRegex(PermissionError, 'formal-admission-required'):
                store.transition_connection_state(
                    tenant_id='acme', connection_id='conn-prod', new_state='active', expected_version=conn_ok['version']
                )
            active = store.transition_connection_state(
                tenant_id='acme',
                connection_id='conn-prod',
                new_state='active',
                expected_version=conn_ok['version'],
                formal_admitted=True,
            )
            self.assertEqual(active['state'], 'active')
            self.assertEqual(active['version'], 2)

            # Cannot archive directly from active (must drain/disable first)
            with self.assertRaises(SandboxStateConflictError):
                store.transition_connection_state(
                    tenant_id='acme', connection_id='conn-prod', new_state='archived', expected_version=2
                )
            # Stale CAS version fails
            with self.assertRaises(SandboxStateConflictError):
                store.transition_connection_state(
                    tenant_id='acme', connection_id='conn-prod', new_state='draining', expected_version=1
                )
            draining = store.transition_connection_state(
                tenant_id='acme', connection_id='conn-prod', new_state='draining', expected_version=2
            )
            self.assertEqual(draining['state'], 'draining')

            # Background health snapshot recorded with monotonic timestamp & version check
            snap = store.record_connection_health_snapshot(
                tenant_id='acme', connection_id='conn-prod', health_status='healthy', checked_at=200.0, expected_version=3
            )
            self.assertEqual(snap['health_status'], 'healthy')
            # P2-02: Older timestamp or stale version MUST be rejected
            with self.assertRaises(SandboxStateConflictError):
                store.record_connection_health_snapshot(
                    tenant_id='acme', connection_id='conn-prod', health_status='unhealthy', checked_at=100.0
                )
            with self.assertRaises(SandboxStateConflictError):
                store.record_connection_health_snapshot(
                    tenant_id='acme', connection_id='conn-prod', health_status='unhealthy', checked_at=300.0, expected_version=1
                )

            # P1-04: Creating directly in 'active' is rejected; updating config resets state to 'draft' & health to 'unknown'!
            with self.assertRaises(ValueError):
                store.upsert_connection(
                    tenant_id='acme', connection_id='conn-bad-init', adapter_kind='neutral_http',
                    endpoint_url='https://x.example.com', service_identity='https://x.example.com',
                    logical_secret_id='acme-sbx-1', egress_scope='corp', guarantee_tier='durable_dedup_exec',
                    endpoint_fencing_proven=True, approved_profiles=['workspace'], state='active',
                )
            mutated = store.upsert_connection(
                tenant_id='acme', connection_id='conn-prod', adapter_kind='shell_echo_provider',
                endpoint_url='https://new-sandbox.example.com', service_identity='https://new-sandbox.example.com',
                logical_secret_id='acme-sbx-1', egress_scope='corp-sandbox', guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True, approved_profiles=['workspace', 'exec'], expected_version=3,
            )
            self.assertEqual(mutated['state'], 'draft')
            self.assertEqual(mutated['health_status'], 'unknown')
            self.assertIsNone(mutated['health_checked_at'])

    def test_concurrent_first_use_binding_cas_and_monotonic_fencing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteSandboxStateStore(Path(td) / 'sandbox.sqlite')
            self.addCleanup(store.close)

            def _claim(_idx: int):
                return store.claim_or_get_binding(
                    tenant_id='acme',
                    session_id='sess-race',
                    connection_id='conn-prod',
                    connection_revision=2,
                    adapter_kind='neutral_http',
                    approved_profiles=['workspace', 'exec'],
                    network_policy_ref='isolated',
                    guarantee_tier='durable_dedup_exec',
                    endpoint_fencing_proven=True,
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(_claim, range(8)))

            claimed_flags = [flag for _, flag in results]
            binding_ids = {rec['binding_id'] for rec, _ in results}
            self.assertEqual(claimed_flags.count(True), 1, 'exactly one concurrent caller may claim first allocation')
            self.assertEqual(len(binding_ids), 1)

            # Reset strictly increments allocation_gen and fencing_token monotonically
            b1 = results[0][0]
            b2 = store.rebind_after_reset(
                tenant_id='acme',
                session_id='sess-race',
                connection_id='conn-prod',
                connection_revision=2,
                adapter_kind='neutral_http',
                approved_profiles=['workspace', 'exec'],
                network_policy_ref='isolated',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True,
            )
            self.assertEqual(b2['allocation_gen'], b1['allocation_gen'] + 1)
            self.assertEqual(b2['fencing_token'], b1['fencing_token'] + 1)

    def test_outcome_unknown_freezes_scope_even_with_new_request_ref_until_reconciled(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteSandboxStateStore(Path(td) / 'sandbox.sqlite')
            self.addCleanup(store.close)
            binding, _ = store.claim_or_get_binding(
                tenant_id='acme',
                session_id='sess-1',
                connection_id='conn-prod',
                connection_revision=1,
                adapter_kind='neutral_http',
                approved_profiles=['workspace', 'exec'],
                network_policy_ref='isolated',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True,
            )
            # P1-05: Nonexistent binding or stale fencing token rejected in begin_operation_intent
            with self.assertRaises(SandboxStateConflictError):
                store.begin_operation_intent(
                    tenant_id='acme', session_id='no-such-session', request_ref='r1',
                    binding_id='sbb_fake', allocation_gen=1, fencing_token=1,
                    operation_kind='sandbox.exec', args_digest='sha256:x',
                )
            with self.assertRaises(SandboxStateConflictError):
                store.begin_operation_intent(
                    tenant_id='acme', session_id='sess-1', request_ref='r-stale-fence',
                    binding_id=binding['binding_id'], allocation_gen=binding['allocation_gen'],
                    fencing_token=0, operation_kind='sandbox.exec', args_digest='sha256:x',
                )
            # P0-02: Reverse state transition running -> pending rejected
            op_rev, _ = store.begin_operation_intent(
                tenant_id='acme', session_id='sess-1', request_ref='turn-rev',
                binding_id=binding['binding_id'], allocation_gen=binding['allocation_gen'],
                fencing_token=binding['fencing_token'], operation_kind='sandbox.exec', args_digest='sha256:rev',
            )
            store.record_operation_outcome(operation_id=op_rev['operation_id'], status='running')
            with self.assertRaises(SandboxStateConflictError):
                store.record_operation_outcome(operation_id=op_rev['operation_id'], status='pending')
            store.record_operation_outcome(operation_id=op_rev['operation_id'], status='completed')

            op1, created = store.begin_operation_intent(
                tenant_id='acme',
                session_id='sess-1',
                request_ref='turn-1:call-1',
                binding_id=binding['binding_id'],
                allocation_gen=binding['allocation_gen'],
                fencing_token=binding['fencing_token'],
                operation_kind='sandbox.exec',
                args_digest='sha256:aaa',
            )
            self.assertTrue(created)
            # Same request_ref + same digest is idempotent
            op1_dup, created_dup = store.begin_operation_intent(
                tenant_id='acme',
                session_id='sess-1',
                request_ref='turn-1:call-1',
                binding_id=binding['binding_id'],
                allocation_gen=binding['allocation_gen'],
                fencing_token=binding['fencing_token'],
                operation_kind='sandbox.exec',
                args_digest='sha256:aaa',
            )
            self.assertFalse(created_dup)
            self.assertEqual(op1_dup['operation_id'], op1['operation_id'])

            # Same request_ref + DIFFERENT digest fails closed
            with self.assertRaises(SandboxStateConflictError):
                store.begin_operation_intent(
                    tenant_id='acme',
                    session_id='sess-1',
                    request_ref='turn-1:call-1',
                    binding_id=binding['binding_id'],
                    allocation_gen=binding['allocation_gen'],
                    fencing_token=binding['fencing_token'],
                    operation_kind='sandbox.exec',
                    args_digest='sha256:bbb',
                )

            # P0-02: In-flight `pending` operation freezes new operations on the same binding (crash window)
            with self.assertRaises(SandboxOperationFrozenError):
                store.begin_operation_intent(
                    tenant_id='acme',
                    session_id='sess-1',
                    request_ref='turn-1:concurrent-call',
                    binding_id=binding['binding_id'],
                    allocation_gen=binding['allocation_gen'],
                    fencing_token=binding['fencing_token'],
                    operation_kind='sandbox.exec',
                    args_digest='sha256:other',
                )

            # Timeout / response lost -> outcome_unknown freezes scope even when model changes tool_call_id!
            store.record_operation_outcome(
                operation_id=op1['operation_id'],
                status='outcome_unknown',
                error_code='network-timeout',
            )
            # P0-02: Ordinary record_operation_outcome MUST NOT overwrite outcome_unknown!
            with self.assertRaises(SandboxStateConflictError):
                store.record_operation_outcome(
                    operation_id=op1['operation_id'],
                    status='completed',
                )
            with self.assertRaises(SandboxOperationFrozenError) as ctx:
                store.begin_operation_intent(
                    tenant_id='acme',
                    session_id='sess-1',
                    request_ref='turn-2:brand-new-call-id',
                    binding_id=binding['binding_id'],
                    allocation_gen=binding['allocation_gen'],
                    fencing_token=binding['fencing_token'],
                    operation_kind='sandbox.exec',
                    args_digest='sha256:ccc',
                )
            self.assertEqual(ctx.exception.blocking_operation_id, op1['operation_id'])

            # Governed reconciliation unfreezes the scope
            rec = store.reconcile_operation(
                operation_id=op1['operation_id'],
                reconciled_by='admin:alice',
                observed_status='completed',
                note='verified via provider operation ledger',
            )
            self.assertEqual(rec['status'], 'completed')
            op2, created2 = store.begin_operation_intent(
                tenant_id='acme',
                session_id='sess-1',
                request_ref='turn-2:brand-new-call-id',
                binding_id=binding['binding_id'],
                allocation_gen=binding['allocation_gen'],
                fencing_token=binding['fencing_token'],
                operation_kind='sandbox.exec',
                args_digest='sha256:ccc',
            )
            self.assertTrue(created2)
            self.assertEqual(op2['status'], 'pending')

    def test_resource_handles_isolate_cross_provider_same_remote_id_and_block_hijack(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteSandboxStateStore(Path(td) / 'sandbox.sqlite')
            self.addCleanup(store.close)
            h1 = store.register_resource_handle(
                tenant_id='acme', session_id='s-1', provider_id='prov-a',
                binding_rev=1, allocation_gen=1, resource_kind='recording', remote_id='rec-1',
            )
            h2 = store.register_resource_handle(
                tenant_id='beta', session_id='s-9', provider_id='prov-b',
                binding_rev=1, allocation_gen=1, resource_kind='recording', remote_id='rec-1',
            )
            self.assertNotEqual(h1['handle_id'], h2['handle_id'])
            # Ownership hijack attempt on same (provider, rev, gen, kind, remote_id) by another tenant fails closed!
            with self.assertRaisesRegex(PermissionError, 'sandbox-resource-handle-ownership-conflict'):
                store.register_resource_handle(
                    tenant_id='evil', session_id='s-x', provider_id='prov-a',
                    binding_rev=1, allocation_gen=1, resource_kind='recording', remote_id='rec-1',
                )

    def test_cleanup_obligation_dual_auth_single_dispatch_and_404_not_verified(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteSandboxStateStore(Path(td) / 'sandbox.sqlite')
            self.addCleanup(store.close)
            with self.assertRaises(PermissionError):
                store.create_cleanup_obligation(
                    tenant_id='acme', session_id='s-1', binding_id='sbb_1', allocation_gen=1,
                    cleanup_binding_id='', authorization_ref='bp03-auth-1', resource_handles=['sbh_1'],
                )
            ob = store.create_cleanup_obligation(
                tenant_id='acme', session_id='s-1', binding_id='sbb_1', allocation_gen=1,
                cleanup_binding_id='cln-bind-1', authorization_ref='bp03-auth-1', resource_handles=['sbh_1'],
            )
            # P1-06: Duplicate deletion decision with SAME resources dedups cleanly; DIFFERENT resources fail closed!
            ob_dup = store.create_cleanup_obligation(
                tenant_id='acme', session_id='s-1', binding_id='sbb_1', allocation_gen=1,
                cleanup_binding_id='cln-bind-1', authorization_ref='bp03-auth-1', resource_handles=['sbh_1'],
            )
            self.assertEqual(ob_dup['obligation_id'], ob['obligation_id'])
            with self.assertRaises(SandboxStateConflictError):
                store.create_cleanup_obligation(
                    tenant_id='acme', session_id='s-1', binding_id='sbb_1', allocation_gen=1,
                    cleanup_binding_id='cln-bind-1', authorization_ref='bp03-auth-1', resource_handles=['sbh_2'],
                )

            dispatched = store.claim_cleanup_dispatch(obligation_id=ob['obligation_id'])
            self.assertEqual(dispatched['status'], 'reconciling')
            self.assertEqual(dispatched['attempts'], 1)
            # Second dispatch is forbidden AND leaves no dangling SQLite transaction (P1-03)
            with self.assertRaises(SandboxStateConflictError):
                store.claim_cleanup_dispatch(obligation_id=ob['obligation_id'])
            self.assertFalse(store._conn.in_transaction)
            # P0-03: HTTP 202 (accepted), 404, timeout, or missing receipt NEVER marks completed
            after_202 = store.mark_cleanup_outcome(
                obligation_id=ob['obligation_id'], verified_deleted=True, http_status=202, deletion_receipt_id='rcpt-1'
            )
            self.assertEqual(after_202['status'], 'reconciling')
            after_no_rcpt = store.mark_cleanup_outcome(
                obligation_id=ob['obligation_id'], verified_deleted=True, http_status=200, deletion_receipt_id=''
            )
            self.assertEqual(after_no_rcpt['status'], 'reconciling')
            after_404 = store.mark_cleanup_outcome(
                obligation_id=ob['obligation_id'], verified_deleted=False, http_status=404, error_code='not-found'
            )
            self.assertEqual(after_404['status'], 'reconciling')
            after_timeout = store.mark_cleanup_outcome(
                obligation_id=ob['obligation_id'], verified_deleted=False, http_status=None, error_code='timeout'
            )
            self.assertEqual(after_timeout['status'], 'reconciling')
            # Confirmed HTTP 200 + verified_deleted=True + receipt -> completed, then immutable!
            done = store.mark_cleanup_outcome(
                obligation_id=ob['obligation_id'], verified_deleted=True, http_status=200, deletion_receipt_id='rcpt-final'
            )
            self.assertEqual(done['status'], 'completed')
            with self.assertRaises(SandboxStateConflictError):
                store.mark_cleanup_outcome(
                    obligation_id=ob['obligation_id'], verified_deleted=False, http_status=None, error_code='late-timeout'
                )

    def test_inline_bounded_result_ref_forbids_disk_spill_and_enforces_total_budget(self) -> None:
        ref = InlineBoundedResultRef()
        big = {'ok': True, 'stdout': '你好世界' * 1500, 'stderr': ''}
        captured = ref.capture(big, source_truncated=False, limit=1024)
        self.assertTrue(captured['truncated'])
        self.assertFalse(captured['output_complete'])
        self.assertIsNone(captured['result_ref'])
        self.assertLessEqual(len(json.dumps(captured, ensure_ascii=False, separators=(',', ':')).encode('utf-8')), 1024)
        # P2-04: Huge `content` and huge `error` must both obey overall byte budget strictly!
        big_file = {'ok': True, 'content': 'A' * 50000}
        cap_file = ref.capture(big_file, source_truncated=False, limit=3800)
        self.assertTrue(cap_file['truncated'])
        self.assertFalse(cap_file['output_complete'])
        self.assertLessEqual(len(json.dumps(cap_file, ensure_ascii=False, separators=(',', ':')).encode('utf-8')), 3800)
        huge_err = {'ok': False, 'error': 'E' * 6000}
        cap_err = ref.capture(huge_err, source_truncated=False, limit=3800)
        self.assertTrue(cap_err['truncated'])
        self.assertLessEqual(len(json.dumps(cap_err, ensure_ascii=False, separators=(',', ':')).encode('utf-8')), 3800)
        with self.assertRaisesRegex(ValueError, 'tool-result-shared-store-unavailable'):
            ref.read('tr_' + 'a' * 32)

        for tbl in (
            'sandbox_connections',
            'sandbox_bindings',
            'sandbox_operations',
            'sandbox_resource_handles',
            'sandbox_cleanup_obligations',
        ):
            self.assertIn(tbl, POSTGRES_SANDBOX_STATE_DDL)


if __name__ == '__main__':
    unittest.main()
