"""Integration tests for CT631 parameterized multi-tenant / multi-work-order dynamic runtime."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.tenant_runtime import (
    MULTITENANT_REPORT_FORMAT,
    OWNER_METADATA_FILENAME,
    MultiTenantPlatformRuntime,
    verify_multitenant_isolation,
)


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

            # Tampering workorder_owner.json fails closed on reopen
            meta_path = root / 'tenants' / 'tenant-1' / 'workorders' / 'wo-1' / OWNER_METADATA_FILENAME
            tampered = json.loads(meta_path.read_text(encoding='utf-8'))
            tampered['principal_id'] = 'attacker-principal'
            meta_path.write_text(json.dumps(tampered), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'workorder-owner-metadata-tampered'):
                MultiTenantPlatformRuntime(root)


if __name__ == '__main__':
    unittest.main()
