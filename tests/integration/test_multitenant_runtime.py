"""Integration tests for CT631 parameterized multi-tenant / multi-work-order dynamic runtime."""

from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.multi_process_topology import (
    PREVIOUS_SECRET_ENV_VAR,
    InterserviceAuthVerifier,
    sign_interservice_headers,
)
from veronica.tenant_runtime import (
    MODULE_AUDIT_SNAPSHOT_FORMAT,
    MULTITENANT_FAULT_ISOLATION_REPORT_FORMAT,
    MULTITENANT_METRICS_FORMAT,
    MULTITENANT_REPORT_FORMAT,
    MULTITENANT_ROTATION_REPORT_FORMAT,
    OWNER_METADATA_FILENAME,
    WORKORDER_AUDIT_SNAPSHOT_FORMAT,
    MultiTenantPlatformRuntime,
    WorkOrderMetadataCorruptedError,
    _http_call,
    _make_multitenant_handler,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
    verify_multitenant_fault_isolation,
    verify_multitenant_isolation,
    verify_multitenant_secret_rotation,
)
import threading


class MultiTenantRuntimeTest(unittest.TestCase):
    def test_cli_verify_multitenant_concurrent_isolation_and_restart(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mt_data'
            out_json = Path(tmp) / 'mt_report.json'

            rc = cli_main([
                'verify-multitenant',
                '--data-dir', str(data_dir),
                '--python', sys.executable,
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], MULTITENANT_REPORT_FORMAT)
            self.assertTrue(report['verified'])
            self.assertEqual(report['tenants_verified'], 2)
            self.assertEqual(report['work_orders_verified'], 4)
            self.assertEqual(report['distinct_observation_digests'], 4)
            self.assertEqual(report['total_sqlite_stores'], 68)
            self.assertTrue(report['cold_restart_recovery_verified'])
            self.assertEqual(report['sigterm_exit_codes'], [0, 0])
            for guard_val in report['isolation_guards_verified'].values():
                self.assertTrue(guard_val)
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertIs(report['maturity'][flag], False)
            self.assertEqual(report['maturity']['original_parents_open'], 8600)
            self.assertEqual(report['maturity']['r36_49_formal_status'], 'not_executed')

            # Non-empty data_dir fails closed
            with self.assertRaisesRegex(ValueError, 'multitenant-data-dir-not-empty'):
                verify_multitenant_isolation(data_dir, python_executable=sys.executable)

    def test_owner_metadata_tamper_and_traversal_guards_fail_closed(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / 'mt_unit'
            rt = MultiTenantPlatformRuntime(root)
            try:
                res = rt.run_work_order('tenant-1', 'principal-1', 'tenant-1', 'wo-1')
                self.assertEqual(res['sqlite_store_count'], 17)

                # Traversal & wildcard identifiers fail closed
                for bad_id in ('../escape', 'wo/nested', 'wo*wild', ''):
                    with self.assertRaisesRegex(ValueError, 'invalid-identifier:'):
                        rt.run_work_order('tenant-1', 'principal-1', 'tenant-1', bad_id)

                # Cross-tenant & cross-principal rejected
                with self.assertRaisesRegex(PermissionError, 'cross-tenant-access-denied'):
                    rt.get_observation('tenant-2', 'principal-2', 'tenant-1', 'wo-1')
                with self.assertRaisesRegex(PermissionError, 'cross-principal-access-denied'):
                    rt.get_observation('tenant-1', 'principal-other', 'tenant-1', 'wo-1')
            finally:
                rt.close()

            # Tampering workorder_owner.json fails closed with WorkOrderMetadataCorruptedError (CT631 P3-2)
            meta_path = root / 'tenants' / 'tenant-1' / 'workorders' / 'wo-1' / OWNER_METADATA_FILENAME
            tampered = json.loads(meta_path.read_text(encoding='utf-8'))
            tampered['principal_id'] = 'attacker-principal'
            meta_path.write_text(json.dumps(tampered), encoding='utf-8')
            with self.assertRaisesRegex(WorkOrderMetadataCorruptedError, 'workorder-owner-metadata-tampered'):
                MultiTenantPlatformRuntime(root)

            # Symlinked tenant directory fails closed on discovery (CT631 P3-1)
            sym_root = Path(tmp) / 'mt_symlink'
            (sym_root / 'tenants').mkdir(parents=True)
            (sym_root / 'tenants' / 'evil-tenant').symlink_to(Path(tmp))
            with self.assertRaisesRegex(ValueError, 'multitenant-symlink-forbidden'):
                MultiTenantPlatformRuntime(sym_root)

            # Missing caller headers on /steps/<step> with invalid boolean payload returns 401 before 400 (CT633 P3-1)
            rt_no_hmac = MultiTenantPlatformRuntime(Path(tmp) / 'mt_no_hmac')
            srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), _make_multitenant_handler(rt_no_hmac))
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                st_401, _ = _http_call(
                    'POST',
                    f'http://127.0.0.1:{srv.server_address[1]}/v1/tenants/tenant-a/workorders/wo-a/steps/step2',
                    body={'cross_tenant': 'not-a-bool'},
                )
                self.assertEqual(st_401, 401)
            finally:
                srv.shutdown()
                srv.server_close()
                rt_no_hmac.close()

    def test_interleaved_step_lifecycle_and_hmac_enforcement(self) -> None:
        secret = 'ct632-multitenant-hmac-secret-0123456789'
        with TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp) / 'mt_hmac')
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=InterserviceAuthVerifier(secret)),
            )
            port = server.server_address[1]
            base = f'http://127.0.0.1:{port}'
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                def _signed_post(path: str, tenant: str, principal: str, payload: dict) -> tuple:
                    raw = json.dumps(payload).encode('utf-8')
                    hdrs = sign_interservice_headers(
                        secret,
                        'POST',
                        path,
                        raw,
                        extra_headers={
                            'X-Veronica-Tenant-Id': tenant,
                            'X-Veronica-Principal-Id': principal,
                        },
                    )
                    return _http_call('POST', f'{base}{path}', headers=hdrs, body=payload)

                # 1. Unsigned request rejected 401 when HMAC required
                st_un, _ = _http_call(
                    'POST',
                    f'{base}/v1/tenants/tenant-a/workorders/wo-a/steps/step1',
                    headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a'},
                    body={},
                )
                self.assertEqual(st_un, 401)

                # 2. Signed step1 for Tenant A and Tenant B, then Tenant A runs step6-7 (cancel/convergence)
                # while Tenant B continues step2 -> step3 -> step4 -> step8 without interference
                st_a1, _ = _signed_post('/v1/tenants/tenant-a/workorders/wo-a/steps/step1', 'tenant-a', 'p-a', {})
                st_b1, _ = _signed_post('/v1/tenants/tenant-b/workorders/wo-b/steps/step1', 'tenant-b', 'p-b', {})
                self.assertEqual((st_a1, st_b1), (200, 200))

                st_a67, _ = _signed_post('/v1/tenants/tenant-a/workorders/wo-a/steps/step6-7', 'tenant-a', 'p-a', {})
                self.assertEqual(st_a67, 200)

                # Tenant A cannot step Tenant B's work order (403)
                st_xt, _ = _signed_post('/v1/tenants/tenant-b/workorders/wo-b/steps/step2', 'tenant-a', 'p-a', {})
                self.assertEqual(st_xt, 403)

                for step in ('step2', 'step3', 'step4', 'step8'):
                    st_b, _ = _signed_post(f'/v1/tenants/tenant-b/workorders/wo-b/steps/{step}', 'tenant-b', 'p-b', {})
                    self.assertEqual(st_b, 200)

                # 3. Tampering X-Veronica-Principal-Id after signing is rejected 401 (CT632 P3-1)
                obs_path = '/v1/tenants/tenant-b/workorders/wo-b/observation'
                tampered_hdrs = sign_interservice_headers(
                    secret,
                    'GET',
                    obs_path,
                    b'',
                    extra_headers={
                        'X-Veronica-Tenant-Id': 'tenant-b',
                        'X-Veronica-Principal-Id': 'p-b',
                    },
                )
                tampered_hdrs['X-Veronica-Principal-Id'] = 'p-forged'
                st_tampered_p, _ = _http_call('GET', f'{base}{obs_path}', headers=tampered_hdrs)
                self.assertEqual(st_tampered_p, 401)

                # 4. Nonce replay on signed GET rejected 401
                rep_hdrs = sign_interservice_headers(
                    secret,
                    'GET',
                    obs_path,
                    b'',
                    extra_headers={
                        'X-Veronica-Tenant-Id': 'tenant-b',
                        'X-Veronica-Principal-Id': 'p-b',
                    },
                )
                st_ok, _ = _http_call('GET', f'{base}{obs_path}', headers=rep_hdrs)
                st_rep, _ = _http_call('GET', f'{base}{obs_path}', headers=rep_hdrs)
                self.assertEqual(st_ok, 200)
                self.assertEqual(st_rep, 401)
            finally:
                server.shutdown()
                server.server_close()
                rt.close()

    def test_cli_verify_multitenant_secret_rotation_3_phases(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mt_rot_data'
            out_json = Path(tmp) / 'mt_rot_report.json'

            # Inject ambient PREVIOUS_SECRET matching Phase 1 secret_a to prove Phase 3 still revokes it 401 (CT635 P3-2)
            prev_before = os.environ.get(PREVIOUS_SECRET_ENV_VAR)
            os.environ[PREVIOUS_SECRET_ENV_VAR] = 'veronica-ct635-multitenant-secret-phase-a-0001'
            try:
                rc = cli_main([
                    'verify-multitenant-rotation',
                    '--data-dir', str(data_dir),
                    '--python', sys.executable,
                    '--output', str(out_json),
                ])
            finally:
                if prev_before is None:
                    os.environ.pop(PREVIOUS_SECRET_ENV_VAR, None)
                else:
                    os.environ[PREVIOUS_SECRET_ENV_VAR] = prev_before
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], MULTITENANT_ROTATION_REPORT_FORMAT)
            self.assertIs(report['verified'], True)
            self.assertEqual(report['tenants_verified'], 2)
            self.assertEqual(report['work_orders_verified'], 2)
            self.assertEqual(report['total_sqlite_stores'], 34)
            self.assertEqual(report['sigterm_exit_codes'], [0, 0, 0])
            self.assertTrue(all(report['phases_verified'].values()))
            self.assertIs(report['maturity']['formal_contract_gate_passed'], False)
            self.assertIs(report['maturity']['production_approved'], False)

            # Non-empty directory must fail closed
            with self.assertRaisesRegex(ValueError, 'multitenant-rotation-data-dir-not-empty'):
                verify_multitenant_secret_rotation(data_dir, python_executable=sys.executable)

    def test_cli_verify_multitenant_fault_isolation(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mt_fault_data'
            out_json = Path(tmp) / 'mt_fault_report.json'

            rc = cli_main([
                'verify-multitenant-fault-isolation',
                '--data-dir', str(data_dir),
                '--python', sys.executable,
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], MULTITENANT_FAULT_ISOLATION_REPORT_FORMAT)
            self.assertIs(report['verified'], True)
            self.assertEqual(report['tenants_verified'], 2)
            self.assertEqual(report['total_sqlite_stores'], 34)
            self.assertEqual(report['sigkill_returncode'], -int(signal.SIGKILL))
            self.assertIs(report['sigkill_cold_recovery_verified'], True)
            self.assertEqual(report['tenant_a_tamper_failed_closed_status'], 500)
            self.assertEqual(report['tenant_b_unaffected_status'], 200)
            self.assertIs(report['blast_radius_isolated_to_tampered_tenant'], True)
            self.assertEqual(report['sigterm_exit_codes'], [0, 0])
            self.assertIs(report['maturity']['formal_contract_gate_passed'], False)
            self.assertIs(report['maturity']['production_approved'], False)

            # Non-empty directory must fail closed
            with self.assertRaisesRegex(ValueError, 'multitenant-fault-data-dir-not-empty'):
                verify_multitenant_fault_isolation(data_dir, python_executable=sys.executable)

    def test_multitenant_audit_snapshot_isolation_and_anti_tamper(self) -> None:
        with TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp) / 'mt_audit')
            secret = 'veronica-ct641-audit-secret-0001'
            verifier = InterserviceAuthVerifier(secret)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=verifier),
            )
            port = int(server.server_address[1])
            base = f'http://127.0.0.1:{port}'
            th = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
            th.start()
            try:
                def _signed(method: str, path: str, tenant: str, principal: str, body=None):
                    raw = b'' if body is None else json.dumps(body).encode('utf-8')
                    hdrs = sign_interservice_headers(
                        secret, method, path, raw,
                        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
                    )
                    return _http_call(method, f'{base}{path}', headers=hdrs, body=body)

                st_a, run_a = _signed('POST', '/v1/tenants/tenant-a/workorders/wo-aud-a/run', 'tenant-a', 'p-a1', {})
                self.assertEqual(st_a, 200)

                audit_path = '/v1/tenants/tenant-a/workorders/wo-aud-a/audit'
                st_snap1, snap1 = _signed('GET', audit_path, 'tenant-a', 'p-a1')
                st_snap2, snap2 = _signed('GET', audit_path, 'tenant-a', 'p-a1')
                self.assertEqual(st_snap1, 200)
                self.assertEqual(st_snap2, 200)
                self.assertEqual(snap1['format'], WORKORDER_AUDIT_SNAPSHOT_FORMAT)
                self.assertEqual(snap1['observation_digest'], run_a['observation_digest'])
                self.assertEqual(snap1['sqlite_store_count'], 17)
                self.assertEqual(len(snap1['sqlite_store_digests']), 17)
                self.assertEqual(snap1['audit_snapshot_digest'], snap2['audit_snapshot_digest'])
                self.assertTrue(verify_audit_snapshot(snap1)['verified'])

                # Negative access guards: unsigned 401, forged principal 401, cross-tenant 403, cross-principal 403, missing 404
                st_unsigned, _ = _http_call(
                    'GET', f'{base}{audit_path}',
                    headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                self.assertEqual(st_unsigned, 401)

                forged_hdrs = sign_interservice_headers(
                    secret, 'GET', audit_path, b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                forged_hdrs['X-Veronica-Principal-Id'] = 'p-forged'
                st_forged, _ = _http_call('GET', f'{base}{audit_path}', headers=forged_hdrs)
                self.assertEqual(st_forged, 401)

                st_xt, _ = _signed('GET', audit_path, 'tenant-b', 'p-b1')
                st_xp, _ = _signed('GET', audit_path, 'tenant-a', 'p-a2')
                st_404, _ = _signed('GET', '/v1/tenants/tenant-a/workorders/wo-missing/audit', 'tenant-a', 'p-a1')
                self.assertEqual(st_xt, 403)
                self.assertEqual(st_xp, 403)
                self.assertEqual(st_404, 404)

                # Offline anti-tamper guards fail closed
                tampered_obs = json.loads(json.dumps(snap1))
                tampered_obs['observation_digest'] = 'sha256:' + '00' * 32
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-digest-tampered'):
                    verify_audit_snapshot(tampered_obs)

                tampered_stores = json.loads(json.dumps(snap1))
                tampered_stores['sqlite_store_digests'].pop('bp01_execution.sqlite')
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-sqlite-stores-invalid'):
                    verify_audit_snapshot(tampered_stores)

                forged_mat = json.loads(json.dumps(snap1))
                forged_mat['maturity']['production_approved'] = True
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-maturity-invalid'):
                    verify_audit_snapshot(forged_mat)

                # CT641 P3-2: float 8600.0, swapped store filename, mismatched owner_digest, and CLI offline verify
                float_open = json.loads(json.dumps(snap1))
                float_open['maturity']['original_parents_open'] = 8600.0
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-maturity-invalid'):
                    verify_audit_snapshot(float_open)

                swapped_store = json.loads(json.dumps(snap1))
                swapped_store['sqlite_store_digests']['rogue_store.sqlite'] = swapped_store['sqlite_store_digests'].pop('bp01_execution.sqlite')
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-sqlite-stores-invalid'):
                    verify_audit_snapshot(swapped_store)

                bad_owner_dig = json.loads(json.dumps(snap1))
                bad_owner_dig['owner_digest'] = 'sha256:' + 'ff' * 32
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-owner-digest-invalid'):
                    verify_audit_snapshot(bad_owner_dig)

                snap_file = Path(tmp) / 'snap_a.json'
                snap_file.write_text(json.dumps(snap1), encoding='utf-8')
                self.assertEqual(cli_main(['verify-audit-snapshot', '--file', str(snap_file)]), 0)

                # Tampered snapshot file fails closed via CLI (CT642 P3-1)
                bad_snap_file = Path(tmp) / 'snap_a_tampered.json'
                bad_snap_file.write_text(json.dumps(tampered_obs), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'audit-snapshot-digest-tampered'):
                    cli_main(['verify-audit-snapshot', '--file', str(bad_snap_file)])

                # Symlinked .sqlite entry returns HTTP 500 on /audit (CT641 P3-2)
                wo_dir = Path(tmp) / 'mt_audit' / 'tenants' / 'tenant-a' / 'workorders' / 'wo-aud-a'
                decoy = Path(tmp) / 'decoy.sqlite'
                decoy.write_bytes(b'decoy')
                target_db = wo_dir / 'bp04_cleanup_dispatch.sqlite'
                target_db.unlink()
                target_db.symlink_to(decoy)
                st_sym_500, body_sym = _signed('GET', audit_path, 'tenant-a', 'p-a1')
                self.assertEqual(st_sym_500, 500)
                self.assertIn('workorder-store-invalid-entry', body_sym.get('error', ''))

                # Missing .sqlite file returns HTTP 500 (workorder-store-set-invalid) on /audit (CT642 P3-1)
                target_db.unlink()
                st_miss_500, body_miss = _signed('GET', audit_path, 'tenant-a', 'p-a1')
                self.assertEqual(st_miss_500, 500)
                self.assertIn('workorder-store-set-invalid', body_miss.get('error', ''))
            finally:
                server.shutdown()
                server.server_close()
                rt.close()

    def test_multitenant_metrics_endpoint_counts_and_hmac_guard(self) -> None:
        with TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp) / 'mt_metrics')
            secret = 'veronica-ct644-metrics-secret-0001'
            verifier = InterserviceAuthVerifier(secret)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=verifier),
            )
            port = int(server.server_address[1])
            base = f'http://127.0.0.1:{port}'
            th = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
            th.start()
            try:
                def _signed(method: str, path: str, tenant: str, principal: str, body=None):
                    raw = b'' if body is None else json.dumps(body).encode('utf-8')
                    hdrs = sign_interservice_headers(
                        secret, method, path, raw,
                        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
                    )
                    return _http_call(method, f'{base}{path}', headers=hdrs, body=body)

                # 1. Unsigned /metrics rejected 401 when HMAC required
                st_unauth, _ = _http_call('GET', f'{base}/metrics')
                self.assertEqual(st_unauth, 401)

                # 2. Generate 1 run (200), 1 audit (200), 1 cross-tenant read (403)
                st_run, _ = _signed('POST', '/v1/tenants/tenant-secret-x/workorders/wo-secret-1/run', 'tenant-secret-x', 'principal-secret-p1', {})
                st_aud, _ = _signed('GET', '/v1/tenants/tenant-secret-x/workorders/wo-secret-1/audit', 'tenant-secret-x', 'principal-secret-p1')
                st_xt, _ = _signed('GET', '/v1/tenants/tenant-secret-x/workorders/wo-secret-1/observation', 'tenant-other-y', 'principal-other-p2')
                self.assertEqual(st_run, 200)
                self.assertEqual(st_aud, 200)
                self.assertEqual(st_xt, 403)

                # 3. Signed /metrics succeeds 200 and replay is rejected 401
                metrics_hdrs = sign_interservice_headers(secret, 'GET', '/metrics', b'')
                st_m, metrics_body = _http_call('GET', f'{base}/metrics', headers=metrics_hdrs)
                st_m_replay, _ = _http_call('GET', f'{base}/metrics', headers=metrics_hdrs)
                self.assertEqual(st_m, 200)
                self.assertEqual(st_m_replay, 401)

                self.assertEqual(metrics_body['format'], MULTITENANT_METRICS_FORMAT)
                self.assertIs(metrics_body['hmac_required'], True)
                self.assertEqual(metrics_body['tenant_count'], 1)
                self.assertEqual(metrics_body['work_order_count'], 1)
                self.assertEqual(metrics_body['loaded_runtime_count'], 1)
                self.assertEqual(metrics_body['work_order_runs_total'], 1)
                self.assertEqual(metrics_body['audit_snapshots_total'], 1)
                self.assertEqual(metrics_body['auth_rejections_401'], 1)
                self.assertEqual(metrics_body['isolation_rejections_403'], 1)
                self.assertEqual(metrics_body['integrity_errors_500'], 0)
                self.assertEqual(metrics_body['requests_total'], 4)
                self.assertIs(metrics_body['maturity']['formal_contract_gate_passed'], False)
                self.assertIs(metrics_body['maturity']['production_approved'], False)

                # Zero tenant/principal/work-order PII leaked in /metrics response
                serialized = json.dumps(metrics_body)
                for forbidden in ('tenant-secret-x', 'principal-secret-p1', 'wo-secret-1', 'tenant-other-y'):
                    self.assertNotIn(forbidden, serialized)
            finally:
                server.shutdown()
                server.server_close()
                rt.close()

    def test_multitenant_governed_module_endpoints_isolation_and_revocation(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mt_modules'
            secret = 'veronica-ct651-module-http-secret-0001'

            def _start_server():
                rt = MultiTenantPlatformRuntime(data_dir)
                verifier = InterserviceAuthVerifier(secret)
                server = _VeronicaThreadingHTTPServer(
                    ('127.0.0.1', 0),
                    _make_multitenant_handler(rt, hmac_verifier=verifier),
                )
                port = int(server.server_address[1])
                th = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
                th.start()
                return rt, server, f'http://127.0.0.1:{port}'

            def _signed(base: str, method: str, path: str, tenant: str, principal: str, body=None):
                raw = b'' if body is None else json.dumps(body).encode('utf-8')
                hdrs = sign_interservice_headers(
                    secret, method, path, raw,
                    extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
                )
                return _http_call(method, f'{base}{path}', headers=hdrs, body=body)

            rt1, srv1, base1 = _start_server()
            try:
                # 1. GET on mutating module routes rejected 404 (no GET bypass); unsigned POST 401, forged 401, cross-tenant 403, missing 404
                for get_action in ('admit', 'invoke', 'revoke'):
                    st_get_unauth, _ = _http_call(
                        'GET', f'{base1}/v1/tenants/tenant-a/modules/echo_governed_module/{get_action}',
                        headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                    )
                    self.assertEqual(st_get_unauth, 404)

                st_unauth, _ = _http_call(
                    'POST', f'{base1}/v1/tenants/tenant-a/modules/echo_governed_module/invoke',
                    headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                    body={'message': 'hi'},
                )
                self.assertEqual(st_unauth, 401)

                forged_body = {'message': 'hi'}
                forged_hdrs = sign_interservice_headers(
                    secret, 'POST', '/v1/tenants/tenant-a/modules/echo_governed_module/invoke',
                    json.dumps(forged_body).encode('utf-8'),
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                forged_hdrs['X-Veronica-Principal-Id'] = 'p-forged'
                st_forged, _ = _http_call(
                    'POST', f'{base1}/v1/tenants/tenant-a/modules/echo_governed_module/invoke',
                    headers=forged_hdrs, body=forged_body,
                )
                self.assertEqual(st_forged, 401)

                st_xt, _ = _signed(base1, 'POST', '/v1/tenants/tenant-a/modules/echo_governed_module/admit', 'tenant-b', 'p-b1', {})
                self.assertEqual(st_xt, 403)

                st_404, _ = _signed(base1, 'POST', '/v1/tenants/tenant-a/modules/nonexistent_module/admit', 'tenant-a', 'p-a1', {})
                self.assertEqual(st_404, 404)

                # 2. Unadmitted invoke blocked 403; dependency-missing admit blocked 403
                st_unadm, body_unadm = _signed(
                    base1, 'POST', '/v1/tenants/tenant-a/modules/echo_governed_module/invoke',
                    'tenant-a', 'p-a1', {'message': 'before-admit'},
                )
                self.assertEqual(st_unadm, 403)
                self.assertIn('module-not-admitted', body_unadm.get('error', ''))

                st_dep, body_dep = _signed(
                    base1, 'POST', '/v1/tenants/tenant-a/modules/audit_summary_module/admit',
                    'tenant-a', 'p-a1', {},
                )
                self.assertEqual(st_dep, 403)
                self.assertIn('module-dependency-not-active', body_dep.get('error', ''))

                # 3. Tenant A admits echo + audit_summary and invokes both; Tenant B remains unadmitted (zero leakage)
                st_a1, res_a1 = _signed(base1, 'POST', '/v1/tenants/tenant-a/modules/echo_governed_module/admit', 'tenant-a', 'p-a1', {})
                st_a2, res_a2 = _signed(base1, 'POST', '/v1/tenants/tenant-a/modules/audit_summary_module/admit', 'tenant-a', 'p-a1', {})
                self.assertEqual(st_a1, 200)
                self.assertEqual(st_a2, 200)
                self.assertEqual(res_a1['state'], 'active')
                self.assertEqual(res_a2['state'], 'active')
                self.assertIs(res_a2['maturity']['production_approved'], False)

                st_inv_a, inv_a = _signed(
                    base1, 'POST', '/v1/tenants/tenant-a/modules/audit_summary_module/invoke',
                    'tenant-a', 'p-a1', {'entries': ['alpha', 'beta']},
                )
                self.assertEqual(st_inv_a, 200)
                self.assertEqual(inv_a['result']['entry_count'], 2)

                st_b_blocked, _ = _signed(
                    base1, 'POST', '/v1/tenants/tenant-b/modules/echo_governed_module/invoke',
                    'tenant-b', 'p-b1', {'message': 'should-be-blocked'},
                )
                self.assertEqual(st_b_blocked, 403)

                # 4. Tenant B independently admits both and invokes; Tenant A revoking echo blocks A only, B unaffected
                self.assertEqual(_signed(base1, 'POST', '/v1/tenants/tenant-b/modules/echo_governed_module/admit', 'tenant-b', 'p-b1', {})[0], 200)
                self.assertEqual(_signed(base1, 'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/admit', 'tenant-b', 'p-b1', {})[0], 200)
                st_inv_b1, inv_b1 = _signed(
                    base1, 'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/invoke',
                    'tenant-b', 'p-b1', {'entries': ['alpha', 'beta']},
                )
                self.assertEqual(st_inv_b1, 200)
                self.assertEqual(inv_b1['response_digest'], inv_a['response_digest'])

                st_rev_a, rev_a = _signed(base1, 'POST', '/v1/tenants/tenant-a/modules/echo_governed_module/revoke', 'tenant-a', 'p-a1', {})
                self.assertEqual(st_rev_a, 200)
                self.assertEqual(rev_a['state'], 'revoked')

                st_a_echo_blk, body_a_echo_blk = _signed(
                    base1, 'POST', '/v1/tenants/tenant-a/modules/echo_governed_module/invoke',
                    'tenant-a', 'p-a1', {'message': 'after-revoke'},
                )
                st_a_sum_blk, body_a_sum_blk = _signed(
                    base1, 'POST', '/v1/tenants/tenant-a/modules/audit_summary_module/invoke',
                    'tenant-a', 'p-a1', {'entries': ['alpha']},
                )
                self.assertEqual(st_a_echo_blk, 400)
                self.assertEqual(st_a_sum_blk, 400)
                self.assertIn('formal-admission-revoked', body_a_echo_blk.get('error', ''))
                self.assertIn('formal-lifecycle-state-blocked', body_a_sum_blk.get('error', ''))

                st_inv_b2, inv_b2 = _signed(
                    base1, 'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/invoke',
                    'tenant-b', 'p-b1', {'entries': ['alpha', 'beta']},
                )
                self.assertEqual(st_inv_b2, 200)
                self.assertEqual(inv_b2['response_digest'], inv_b1['response_digest'])

                # Verify /metrics counts module_invocations_total and leaks zero tenant/principal PII
                m_hdrs = sign_interservice_headers(secret, 'GET', '/metrics', b'')
                st_m, m_body = _http_call('GET', f'{base1}/metrics', headers=m_hdrs)
                self.assertEqual(st_m, 200)
                self.assertEqual(m_body['module_invocations_total'], 3)
                m_serialized = json.dumps(m_body)
                for forbidden in ('tenant-a', 'tenant-b', 'p-a1', 'p-b1'):
                    self.assertNotIn(forbidden, m_serialized)
            finally:
                srv1.shutdown()
                srv1.server_close()
                rt1.close()

            # 5. Cold restart preserves Tenant B active state and Tenant A revoked state
            rt2, srv2, base2 = _start_server()
            try:
                st_a_cold, body_a_cold = _signed(
                    base2, 'POST', '/v1/tenants/tenant-a/modules/audit_summary_module/invoke',
                    'tenant-a', 'p-a1', {'entries': ['alpha']},
                )
                self.assertEqual(st_a_cold, 400)
                self.assertIn('formal-lifecycle-state-blocked', body_a_cold.get('error', ''))

                st_b_cold, inv_b_cold = _signed(
                    base2, 'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/invoke',
                    'tenant-b', 'p-b1', {'entries': ['alpha', 'beta']},
                )
                self.assertEqual(st_b_cold, 200)
                self.assertEqual(inv_b_cold['response_digest'], inv_b1['response_digest'])
            finally:
                srv2.shutdown()
                srv2.server_close()
                rt2.close()

            # 6. Corrupted .module_clock.json returns HTTP 500 (integrity error, not 400)
            clock_file = data_dir / 'tenants' / 'tenant-b' / 'modules' / '.module_clock.json'
            clock_file.write_text('{corrupted-json', encoding='utf-8')
            rt3, srv3, base3 = _start_server()
            try:
                st_corrupt, body_corrupt = _signed(
                    base3, 'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/invoke',
                    'tenant-b', 'p-b1', {'entries': ['alpha']},
                )
                self.assertEqual(st_corrupt, 500)
                self.assertIn('module-clock-corrupted', body_corrupt.get('error', ''))
            finally:
                srv3.shutdown()
                srv3.server_close()
                rt3.close()

    def test_multitenant_module_list_endpoint_and_concurrent_burst(self) -> None:
        with TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp) / 'mt_mod_list')
            secret = 'veronica-ct656-mod-list-secret-0001'
            verifier = InterserviceAuthVerifier(secret)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=verifier),
            )
            port = int(server.server_address[1])
            base = f'http://127.0.0.1:{port}'
            th = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
            th.start()
            try:
                def _signed(method: str, path: str, tenant: str, principal: str, body=None):
                    raw = b'' if body is None else json.dumps(body).encode('utf-8')
                    hdrs = sign_interservice_headers(
                        secret, method, path, raw,
                        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
                    )
                    return _http_call(method, f'{base}{path}', headers=hdrs, body=body)

                # 1. Auth & cross-tenant guards on GET /v1/tenants/<t>/modules
                st_unauth, _ = _http_call(
                    'GET', f'{base}/v1/tenants/tenant-a/modules',
                    headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                self.assertEqual(st_unauth, 401)

                forged_hdrs = sign_interservice_headers(
                    secret, 'GET', '/v1/tenants/tenant-a/modules', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                forged_hdrs['X-Veronica-Principal-Id'] = 'p-forged'
                st_forged, _ = _http_call('GET', f'{base}/v1/tenants/tenant-a/modules', headers=forged_hdrs)
                self.assertEqual(st_forged, 401)

                st_xt, _ = _signed('GET', '/v1/tenants/tenant-a/modules', 'tenant-b', 'p-b1')
                self.assertEqual(st_xt, 403)

                # 2. Initial state: both modules unadmitted
                st_init, body_init = _signed('GET', '/v1/tenants/tenant-a/modules', 'tenant-a', 'p-a1')
                self.assertEqual(st_init, 200)
                self.assertIs(body_init['maturity']['production_approved'], False)
                init_map = {m['module_id']: m for m in body_init['modules']}
                self.assertEqual(init_map['echo-governed-module']['state'], 'unadmitted')
                self.assertEqual(init_map['audit-summary-module']['state'], 'unadmitted')
                self.assertIsNone(init_map['echo-governed-module']['record_digest'])

                # 3. Tenant A admits both & revokes echo; Tenant B admits both -> states strictly isolated
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-a/modules/echo_governed_module/admit', 'tenant-a', 'p-a1', {})[0], 200)
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-a/modules/audit_summary_module/admit', 'tenant-a', 'p-a1', {})[0], 200)
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-a/modules/echo_governed_module/revoke', 'tenant-a', 'p-a1', {})[0], 200)
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-b/modules/echo_governed_module/admit', 'tenant-b', 'p-b1', {})[0], 200)
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-b/modules/audit_summary_module/admit', 'tenant-b', 'p-b1', {})[0], 200)

                st_la, la = _signed('GET', '/v1/tenants/tenant-a/modules', 'tenant-a', 'p-a1')
                st_lb, lb = _signed('GET', '/v1/tenants/tenant-b/modules', 'tenant-b', 'p-b1')
                self.assertEqual(st_la, 200)
                self.assertEqual(st_lb, 200)
                map_a = {m['module_id']: m for m in la['modules']}
                map_b = {m['module_id']: m for m in lb['modules']}
                self.assertEqual(map_a['echo-governed-module']['state'], 'revoked')
                self.assertEqual(map_a['audit-summary-module']['state'], 'active')
                self.assertEqual(map_b['echo-governed-module']['state'], 'active')
                self.assertEqual(map_b['audit-summary-module']['state'], 'active')

                # 4. 8-thread concurrent burst of mixed POST /invoke and GET /modules on Tenant B (zero race / zero 500)
                barrier = threading.Barrier(8)
                results = []
                res_lock = threading.Lock()

                def _worker(idx: int) -> None:
                    barrier.wait()
                    if idx % 2 == 0:
                        st, body = _signed(
                            'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/invoke',
                            'tenant-b', 'p-b1', {'entries': ['burst-1', 'burst-2']},
                        )
                        with res_lock:
                            results.append(('invoke', st, body.get('response_digest')))
                    else:
                        st, body = _signed('GET', '/v1/tenants/tenant-b/modules', 'tenant-b', 'p-b1')
                        with res_lock:
                            results.append(('list', st, len(body.get('modules', []))))

                threads = [threading.Thread(target=_worker, args=(i,)) for i in range(8)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join(timeout=30)

                self.assertEqual(len(results), 8)
                invoke_digests = set()
                for kind, st, val in results:
                    self.assertEqual(st, 200)
                    if kind == 'invoke':
                        self.assertTrue(str(val).startswith('sha256:'))
                        invoke_digests.add(val)
                    else:
                        self.assertEqual(val, 2)
                self.assertEqual(len(invoke_digests), 1)

                # 5. Deprecation lifecycle over HTTP (POST-only /deprecate -> list shows deprecated -> blocks invoke -> revoke -> blocks regression)
                st_get_dep, _ = _http_call(
                    'GET', f'{base}/v1/tenants/tenant-b/modules/echo_governed_module/deprecate',
                    headers={'X-Veronica-Tenant-Id': 'tenant-b', 'X-Veronica-Principal-Id': 'p-b1'},
                )
                self.assertEqual(st_get_dep, 404)

                st_dep_b, body_dep_b = _signed(
                    'POST', '/v1/tenants/tenant-b/modules/echo_governed_module/deprecate',
                    'tenant-b', 'p-b1', {},
                )
                self.assertEqual(st_dep_b, 200)
                self.assertEqual(body_dep_b['state'], 'deprecated')

                st_lb2, lb2 = _signed('GET', '/v1/tenants/tenant-b/modules', 'tenant-b', 'p-b1')
                self.assertEqual(st_lb2, 200)
                map_b2 = {m['module_id']: m['state'] for m in lb2['modules']}
                self.assertEqual(map_b2['echo-governed-module'], 'deprecated')

                st_blk_dep, body_blk_dep = _signed(
                    'POST', '/v1/tenants/tenant-b/modules/audit_summary_module/invoke',
                    'tenant-b', 'p-b1', {'entries': ['after-deprecate']},
                )
                self.assertEqual(st_blk_dep, 400)
                self.assertIn('formal-lifecycle-state-blocked', body_blk_dep.get('error', ''))

                st_rev_b, body_rev_b = _signed(
                    'POST', '/v1/tenants/tenant-b/modules/echo_governed_module/revoke',
                    'tenant-b', 'p-b1', {},
                )
                self.assertEqual(st_rev_b, 200)
                self.assertEqual(body_rev_b['state'], 'revoked')

                st_reg_b, _ = _signed(
                    'POST', '/v1/tenants/tenant-b/modules/echo_governed_module/deprecate',
                    'tenant-b', 'p-b1', {},
                )
                self.assertEqual(st_reg_b, 400)
            finally:
                server.shutdown()
                server.server_close()
                rt.close()

    def test_multitenant_module_audit_snapshot_endpoint_and_offline_verify(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mt_mod_audit'
            rt = MultiTenantPlatformRuntime(data_dir)
            secret = 'veronica-ct660-mod-audit-secret-0001'
            verifier = InterserviceAuthVerifier(secret)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=verifier),
            )
            port = int(server.server_address[1])
            base = f'http://127.0.0.1:{port}'
            th = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
            th.start()
            try:
                def _signed(method: str, path: str, tenant: str, principal: str, body=None):
                    raw = b'' if body is None else json.dumps(body).encode('utf-8')
                    hdrs = sign_interservice_headers(
                        secret, method, path, raw,
                        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
                    )
                    return _http_call(method, f'{base}{path}', headers=hdrs, body=body)

                # 1. Auth & cross-tenant guards on GET /v1/tenants/<t>/modules/audit
                st_unauth, _ = _http_call(
                    'GET', f'{base}/v1/tenants/tenant-a/modules/audit',
                    headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                self.assertEqual(st_unauth, 401)

                forged_hdrs = sign_interservice_headers(
                    secret, 'GET', '/v1/tenants/tenant-a/modules/audit', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-a', 'X-Veronica-Principal-Id': 'p-a1'},
                )
                forged_hdrs['X-Veronica-Principal-Id'] = 'p-forged'
                st_forged, _ = _http_call('GET', f'{base}/v1/tenants/tenant-a/modules/audit', headers=forged_hdrs)
                self.assertEqual(st_forged, 401)

                st_xt, _ = _signed('GET', '/v1/tenants/tenant-a/modules/audit', 'tenant-b', 'p-b1')
                self.assertEqual(st_xt, 403)

                # 2. Tenant A admits + revokes echo; Tenant B admits echo -> deterministic snapshots & offline verify
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-a/modules/echo_governed_module/admit', 'tenant-a', 'p-a1', {})[0], 200)
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-a/modules/echo_governed_module/revoke', 'tenant-a', 'p-a1', {})[0], 200)
                self.assertEqual(_signed('POST', '/v1/tenants/tenant-b/modules/echo_governed_module/admit', 'tenant-b', 'p-b1', {})[0], 200)

                st_a1, snap_a1 = _signed('GET', '/v1/tenants/tenant-a/modules/audit', 'tenant-a', 'p-a1')
                st_a2, snap_a2 = _signed('GET', '/v1/tenants/tenant-a/modules/audit', 'tenant-a', 'p-a1')
                st_b1, snap_b1 = _signed('GET', '/v1/tenants/tenant-b/modules/audit', 'tenant-b', 'p-b1')
                self.assertEqual(st_a1, 200)
                self.assertEqual(st_a2, 200)
                self.assertEqual(st_b1, 200)
                self.assertEqual(snap_a1['format'], MODULE_AUDIT_SNAPSHOT_FORMAT)
                self.assertEqual(snap_a1['module_audit_snapshot_digest'], snap_a2['module_audit_snapshot_digest'])
                self.assertNotEqual(snap_a1['module_audit_snapshot_digest'], snap_b1['module_audit_snapshot_digest'])
                self.assertTrue(snap_a1['bp02_store_sha256'].startswith('sha256:'))
                self.assertTrue(str(snap_a1['pointer_index_sha256']).startswith('sha256:'))
                self.assertTrue(verify_module_audit_snapshot(snap_a1)['verified'])
                self.assertTrue(verify_module_audit_snapshot(snap_b1)['verified'])

                # 2b. Offline CLI verify-module-audit-snapshot passes on valid file & fails closed on tampered file (CT661)
                mod_snap_file = Path(tmp) / 'mod_snap_a.json'
                mod_snap_file.write_text(json.dumps(snap_a1), encoding='utf-8')
                self.assertEqual(cli_main(['verify-module-audit-snapshot', '--file', str(mod_snap_file)]), 0)

                bad_mod_snap_file = Path(tmp) / 'mod_snap_a_bad.json'
                bad_copy = json.loads(json.dumps(snap_a1))
                bad_copy['module_count'] = 99
                bad_mod_snap_file.write_text(json.dumps(bad_copy), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-digest-tampered'):
                    cli_main(['verify-module-audit-snapshot', '--file', str(bad_mod_snap_file)])

                # 3. Offline anti-tamper negative cases
                def _resign(s: dict) -> dict:
                    b = {k: v for k, v in s.items() if k != 'module_audit_snapshot_digest'}
                    dig = 'sha256:' + __import__('hashlib').sha256(
                        json.dumps(b, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
                    ).hexdigest()
                    return {**b, 'module_audit_snapshot_digest': dig}

                tampered = json.loads(json.dumps(snap_a1))
                tampered['module_count'] = 99
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-digest-tampered'):
                    verify_module_audit_snapshot(tampered)

                bad_store = json.loads(json.dumps(snap_a1))
                bad_store['bp02_store_sha256'] = 'sha256:bad'
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-store-digest-invalid'):
                    verify_module_audit_snapshot(_resign(bad_store))

                missing_ptr = json.loads(json.dumps(snap_a1))
                missing_ptr.pop('pointer_index_sha256')
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-pointer-digest-invalid'):
                    verify_module_audit_snapshot(_resign(missing_ptr))

                bad_count = json.loads(json.dumps(snap_a1))
                bad_count['module_count'] = 99
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-modules-invalid'):
                    verify_module_audit_snapshot(_resign(bad_count))

                forged_mat = json.loads(json.dumps(snap_a1))
                forged_mat['maturity']['production_approved'] = True
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-maturity-invalid'):
                    verify_module_audit_snapshot(_resign(forged_mat))

                float_open = json.loads(json.dumps(snap_a1))
                float_open['maturity']['original_parents_open'] = 8600.0
                with self.assertRaisesRegex(ValueError, 'module-audit-snapshot-maturity-invalid'):
                    verify_module_audit_snapshot(_resign(float_open))

                # 4. Symlinked bp02_formal_admission.sqlite returns HTTP 500 (warm cache)
                decoy = Path(tmp) / 'decoy_bp02.sqlite'
                decoy.write_bytes(b'decoy')
                bp02_db = data_dir / 'tenants' / 'tenant-a' / 'modules' / 'bp02_formal_admission.sqlite'
                bp02_db.unlink()
                bp02_db.symlink_to(decoy)
                st_sym_500, body_sym = _signed('GET', '/v1/tenants/tenant-a/modules/audit', 'tenant-a', 'p-a1')
                self.assertEqual(st_sym_500, 500)
                self.assertIn('module-audit-bp02-store-invalid', body_sym.get('error', ''))
            finally:
                server.shutdown()
                server.server_close()
                rt.close()

            # 5. Cold-start symlink guards reject symlinked DB & dangling symlink BEFORE SQLite open/create
            escaped_target = Path(tmp) / 'should_never_be_created.sqlite'
            bp02_db.unlink()
            bp02_db.symlink_to(escaped_target)
            rt_cold = MultiTenantPlatformRuntime(data_dir)
            try:
                with self.assertRaisesRegex(WorkOrderMetadataCorruptedError, 'module-audit-bp02-store-invalid'):
                    rt_cold.get_module_audit_snapshot('tenant-a', 'p-a1', 'tenant-a')
                self.assertFalse(escaped_target.exists())
            finally:
                rt_cold.close()


if __name__ == '__main__':
    unittest.main()
