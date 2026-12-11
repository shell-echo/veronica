"""Integration tests for CT605 49-requirement & 8-target local evidence harness."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / 'src'
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
SPEC_SRC_DIR = REPO_ROOT / 'spec' / 'contract' / 'source_inputs'
if str(SPEC_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SPEC_SRC_DIR))

from veronica.evidence_harness import (
    EXPECTED_R36_49_IDS,
    collect_local_evidence_bundle,
    parse_r36_49_requirements_map,
)


class EvidenceHarnessIntegrationTest(unittest.TestCase):
    def test_parse_r36_49_requirements_map_exact_49_ids_and_97_paths(self):
        parsed = parse_r36_49_requirements_map(REPO_ROOT)
        self.assertEqual(parsed['requirement_count'], 49)
        self.assertEqual(parsed['total_mapped_path_refs'], 97)
        self.assertTrue(parsed['all_formal_status_not_executed'])
        self.assertEqual([item['id'] for item in parsed['requirements']], list(EXPECTED_R36_49_IDS))
        self.assertGreaterEqual(parsed['unique_mapped_test_file_count'], 30)

    def test_collect_local_evidence_bundle_deterministic_and_honest_maturity(self):
        with tempfile.TemporaryDirectory() as folder:
            d1 = Path(folder) / 'run1'
            d2 = Path(folder) / 'run2'
            b1 = collect_local_evidence_bundle(REPO_ROOT, d1, run_contract_tests=False)
            b2 = collect_local_evidence_bundle(REPO_ROOT, d2, run_contract_tests=False)

            # Two independent runs produce identical deterministic digest
            self.assertEqual(b1['bundle_digest'], b2['bundle_digest'])
            self.assertTrue(b1['bundle_digest'].startswith('sha256:'))

            # Strict honesty maturity checks
            mat = b1['maturity']
            self.assertFalse(mat['formal_contract_gate_passed'])
            self.assertFalse(mat['application_dependency_lock_passed'])
            self.assertFalse(mat['platform_integration_gate_passed'])
            self.assertFalse(mat['production_approved'])
            self.assertFalse(mat['target_environment_verified'])
            self.assertEqual(mat['original_parents_open'], 8600)
            self.assertEqual(mat['r36_49_formal_status'], 'not_executed')

            # All 8 targets + 17 stores + negative guards verified
            fl = b1['first_loop_8_targets']
            self.assertEqual(fl['independent_store_count'], 17)
            self.assertTrue(fl['all_independent_stores_on_disk'])
            self.assertTrue(fl['cross_tenant_rejected'])
            self.assertTrue(fl['unknown_cleanup_blocked_reuse'])
            self.assertTrue(fl['frame_scope_zero_leak'])
            self.assertEqual(fl['demo']['step4']['settlement_phase'], 'closed')
            self.assertEqual(fl['demo']['step8']['cleanup_phase'], 'reused')

    def test_collect_local_evidence_bundle_with_subprocess_contract_test_sample(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder) / 'sample_run'
            bundle = collect_local_evidence_bundle(
                REPO_ROOT,
                d,
                run_contract_tests=True,
                test_module_limit=2,
            )
            ct = bundle['contract_tests']
            self.assertTrue(ct['executed'])
            self.assertEqual(ct['modules_run'], 2)
            self.assertEqual(ct['modules_passed'], 2)
            self.assertEqual(ct['modules_failed'], 0)

    def test_cli_verify_evidence_and_output_file(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'cli_data'
            out_file = Path(folder) / 'evidence.json'
            env = dict(os.environ)
            env['PYTHONPATH'] = f'{SRC_DIR}{os.pathsep}{SPEC_SRC_DIR}'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-evidence',
                    '--data-dir', str(data_dir),
                    '--repo-root', str(REPO_ROOT),
                    '--output', str(out_file),
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out_file.is_file())
            stdout_json = json.loads(proc.stdout)
            file_json = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(stdout_json, file_json)
            self.assertEqual(file_json['r36_49_requirements']['requirement_count'], 49)
            self.assertFalse(file_json['maturity']['formal_contract_gate_passed'])

    def test_parse_map_rejects_escaped_or_missing_path_and_missing_id(self):
        with tempfile.TemporaryDirectory() as folder:
            fake_root = Path(folder)
            (fake_root / 'spec' / 'contract' / 'source_inputs').mkdir(parents=True)
            map_dir = fake_root / 'plans' / 'contract_foundation'
            map_dir.mkdir(parents=True)

            # Path traversal attempt must fail closed
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `../../etc/passwd` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'unsafe-mapped-path'):
                parse_r36_49_requirements_map(fake_root)

            # Missing requirement IDs must fail closed
            dummy_test = fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg' / 'test_ok.py'
            dummy_test.parent.mkdir(parents=True)
            dummy_test.write_text('# ok\n', encoding='utf-8')
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `pkg/test_ok.py` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'r36-49-id-mismatch'):
                parse_r36_49_requirements_map(fake_root)


if __name__ == '__main__':
    unittest.main()
