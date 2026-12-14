"""Integration tests for CT619 target-environment integrated acceptance evidence runner."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veronica.target_env_runner import (
    BLUEPRINT_REVISION,
    TARGET_ENV_BUNDLE_FORMAT,
    collect_target_env_acceptance_bundle,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestTargetEnvRunner(unittest.TestCase):
    def test_cli_verify_target_env_is_deterministic_and_honest(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct619-a-') as dir_a, \
                tempfile.TemporaryDirectory(prefix='veronica-ct619-b-') as dir_b:
            out_a = Path(dir_a) / 'report_a.json'
            work_a = Path(dir_a) / 'work'
            proc_a = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-target-env',
                    '--work-dir', str(work_a),
                    '--repo-root', str(REPO_ROOT),
                    '--output', str(out_a),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=180,
            )
            self.assertEqual(proc_a.returncode, 0, msg=f'stdout={proc_a.stdout}\nstderr={proc_a.stderr}')
            report_a = json.loads(out_a.read_text(encoding='utf-8'))

            work_b = Path(dir_b) / 'work'
            report_b = collect_target_env_acceptance_bundle(REPO_ROOT, work_b)

            self.assertEqual(report_a['format'], TARGET_ENV_BUNDLE_FORMAT)
            self.assertEqual(report_a['blueprint_revision'], BLUEPRINT_REVISION)
            self.assertTrue(report_a['all_checks_passed'])
            self.assertTrue(report_b['all_checks_passed'])

            # Deterministic evidence digest & full bundle digest must match across independent work dirs
            self.assertTrue(report_a['deterministic_evidence_digest'].startswith('sha256:'))
            self.assertEqual(
                report_a['deterministic_evidence_digest'],
                report_b['deterministic_evidence_digest'],
            )
            self.assertEqual(
                report_a['target_evidence_bundle_digest'],
                report_b['target_evidence_bundle_digest'],
            )

            # Host environment fingerprint present
            host_env = report_a['host_environment']
            self.assertTrue(bool(host_env['platform_system']))
            self.assertTrue(bool(host_env['platform_machine']))
            self.assertTrue(bool(host_env['python_version']))

            # Core verification assertions across all 5 layers
            self.assertEqual(report_a['single_process_evidence']['r36_49_requirements']['requirement_count'], 49)
            self.assertEqual(report_a['multiprocess_topology']['targets_verified'], [1, 2, 3, 4, 5, 6, 7, 8])
            self.assertEqual(report_a['multiprocess_topology']['total_sqlite_stores'], 17)
            self.assertTrue(report_a['multiprocess_topology']['bp01_sigkill_isolated_recovery_verified'])
            self.assertTrue(report_a['multitenant_isolation']['verified'])
            self.assertEqual(report_a['multitenant_isolation']['total_sqlite_stores'], 68)
            self.assertTrue(report_a['deployment_bundle']['verification']['verified'])
            self.assertTrue(report_a['deployment_bundle']['verification']['http_smoke']['http_smoke_passed'])
            self.assertEqual(report_a['deployment_bundle']['verification']['http_smoke']['sqlite_store_count'], 17)
            gm = report_a['governed_module_lifecycle']
            self.assertTrue(gm['verified'])
            self.assertEqual(gm['module_id'], 'echo-governed-module')
            self.assertEqual(gm['dependent_module_id'], 'audit-summary-module')
            self.assertTrue(gm['cascading_revocation_blocked'])
            self.assertTrue(gm['cold_restart_invocation_verified'])
            self.assertTrue(gm['bp02_store_exists'])
            self.assertTrue(gm['module_lifecycle_report_digest'].startswith('sha256:'))

            # All 5 honest negative maturity flags + open/not_executed counts
            maturity = report_a['maturity']
            self.assertIs(maturity['formal_contract_gate_passed'], False)
            self.assertIs(maturity['application_dependency_lock_passed'], False)
            self.assertIs(maturity['platform_integration_gate_passed'], False)
            self.assertIs(maturity['deployment_qualified'], False)
            self.assertIs(maturity['production_approved'], False)
            self.assertEqual(maturity['original_parents_open'], 8600)
            self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')

    def test_work_dir_guards_fail_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, 'target-env-work-dir-nested-in-repo'):
            collect_target_env_acceptance_bundle(REPO_ROOT, REPO_ROOT / 'tmp_nested_target_env')

        with tempfile.TemporaryDirectory(prefix='veronica-ct619-nonempty-') as tmp:
            non_empty = Path(tmp)
            (non_empty / 'existing.txt').write_text('occupied', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'target-env-work-dir-not-empty'):
                collect_target_env_acceptance_bundle(REPO_ROOT, non_empty)

        with tempfile.TemporaryDirectory(prefix='veronica-ct620-symlink-') as tmp:
            broken_link = Path(tmp) / 'broken_work_dir'
            broken_link.symlink_to(Path(tmp) / 'does_not_exist_target')
            with self.assertRaisesRegex(ValueError, 'target-env-work-dir-broken-symlink'):
                collect_target_env_acceptance_bundle(REPO_ROOT, broken_link)


if __name__ == '__main__':
    unittest.main()
