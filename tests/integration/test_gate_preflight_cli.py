"""Integration tests for CT622 unified C5/C6/C7 gate preflight CLI."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veronica.gate_preflight_cli import (
    GATE_PREFLIGHT_REPORT_FORMAT,
    run_gate_preflight_report,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestGatePreflightCli(unittest.TestCase):
    def test_manifest_only_cli_is_deterministic_and_honest(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct622-m-') as tmp:
            out_path = Path(tmp) / 'manifest_only.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-gate-preflight',
                    '--repo-root', str(REPO_ROOT),
                    '--manifest-only',
                    '--output', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            report = json.loads(out_path.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], GATE_PREFLIGHT_REPORT_FORMAT)
            self.assertEqual(report['mode'], 'manifest_only')
            self.assertEqual(report['package_count'], 31)
            self.assertTrue(report['manifest_digest'].startswith('sha256:'))
            self.assertTrue(report['report_digest'].startswith('sha256:'))

            report2 = run_gate_preflight_report(REPO_ROOT, manifest_only=True)
            self.assertEqual(report['manifest_digest'], report2['manifest_digest'])
            self.assertEqual(report['report_digest'], report2['report_digest'])

            maturity = report['maturity']
            for key in (
                'ready_for_formal_gate',
                'formal_contract_gate_passed',
                'contract_issued',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertIs(maturity[key], False)
            self.assertEqual(maturity['original_parents_open'], 8600)
            self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')

    def test_subset_packages_end_to_end_and_fail_closed_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct622-sub-') as tmp:
            out_path = Path(tmp) / 'subset.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-gate-preflight',
                    '--repo-root', str(REPO_ROOT),
                    '--packages', 'shared_store_r36,foundation_r36',
                    '--max-workers', '2',
                    '--output', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            report = json.loads(out_path.read_text(encoding='utf-8'))
            self.assertEqual(report['mode'], 'subset_packages')
            self.assertEqual(report['package_counts']['total_executed'], 2)
            self.assertEqual(report['package_counts']['passed'], 2)
            self.assertEqual(report['package_counts']['failed'], 0)
            self.assertEqual(report['package_counts']['blocked_host_dependency'], 0)
            self.assertIs(report['ready_for_formal_gate'], False)
            self.assertTrue(len(report['blockers']) >= 3)

        # Fail-closed validation guards
        with self.assertRaisesRegex(ValueError, 'unknown-contract-package:nonexistent_pkg'):
            run_gate_preflight_report(REPO_ROOT, package_names=['nonexistent_pkg'])
        with self.assertRaisesRegex(ValueError, 'empty-package-selection'):
            run_gate_preflight_report(REPO_ROOT, package_names=[])
        with self.assertRaisesRegex(ValueError, 'invalid-max-workers'):
            run_gate_preflight_report(REPO_ROOT, manifest_only=True, max_workers=0)
        with self.assertRaisesRegex(ValueError, 'invalid-timeout-seconds'):
            run_gate_preflight_report(REPO_ROOT, manifest_only=True, timeout_seconds=0)
        with self.assertRaisesRegex(ValueError, 'manifest-only-cannot-combine-with-packages'):
            run_gate_preflight_report(REPO_ROOT, manifest_only=True, package_names=['foundation_r36'])


if __name__ == '__main__':
    unittest.main()
