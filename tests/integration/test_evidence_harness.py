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
    _run_contract_test_modules,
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

            # Reusing an existing populated data_dir MUST fail closed
            with self.assertRaisesRegex(ValueError, 'evidence-data-dir-not-empty'):
                collect_local_evidence_bundle(REPO_ROOT, d1, run_contract_tests=False)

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

        # Direct runner check for top_level layout + failing module exit code propagation
        top_res = _run_contract_test_modules(
            SPEC_SRC_DIR,
            ['shared_store_r36/test_sqlite_tx.py'],
            python_executable=sys.executable,
        )
        self.assertEqual((top_res['modules_run'], top_res['modules_passed'], top_res['modules_failed']), (1, 1, 0))

        with tempfile.TemporaryDirectory() as fake_src:
            bad_pkg = Path(fake_src) / 'bad_pkg'
            bad_pkg.mkdir()
            (bad_pkg / '__init__.py').write_text('', encoding='utf-8')
            (bad_pkg / 'test_boom.py').write_text(
                'import unittest\nclass T(unittest.TestCase):\n    def test_x(self): self.fail("boom")\n',
                encoding='utf-8',
            )
            fail_res = _run_contract_test_modules(
                Path(fake_src),
                ['bad_pkg/test_boom.py'],
                python_executable=sys.executable,
            )
            self.assertEqual((fail_res['modules_run'], fail_res['modules_passed'], fail_res['modules_failed']), (1, 0, 1))
            self.assertNotEqual(fail_res['results'][0]['returncode'], 0)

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
                    '--python', sys.executable,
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

            # Absolute path must fail closed
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `/etc/passwd` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'unsafe-mapped-path'):
                parse_r36_49_requirements_map(fake_root)

            # Symlink escaping source_inputs must fail closed
            outside = Path(folder) / 'outside_secret.py'
            outside.write_text('# outside\n', encoding='utf-8')
            esc_link = fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg_link' / 'test_esc.py'
            esc_link.parent.mkdir(parents=True)
            esc_link.symlink_to(outside)
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `pkg_link/test_esc.py` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'escaped-mapped-path'):
                parse_r36_49_requirements_map(fake_root)

            # Non-.py file must fail closed
            txt_file = fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg' / 'readme.txt'
            txt_file.parent.mkdir(parents=True)
            txt_file.write_text('not python\n', encoding='utf-8')
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `pkg/readme.txt` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'non-python-test-path'):
                parse_r36_49_requirements_map(fake_root)

            # Duplicate ID must fail closed
            dummy_test = fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg' / 'test_ok.py'
            dummy_test.write_text('# ok\n', encoding='utf-8')
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `pkg/test_ok.py` | `not_executed` | gap |\n'
                '| `M1` | desc2 | `pkg/test_ok.py` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'duplicate-requirement-id'):
                parse_r36_49_requirements_map(fake_root)

            # Missing requirement IDs must fail closed
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '| `M1` | desc | `pkg/./test_ok.py` | `not_executed` | gap |\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'r36-49-id-mismatch'):
                parse_r36_49_requirements_map(fake_root)

            # Extra unexpected ID must fail closed
            all_49_plus_extra = [
                f'| `{req_id}` | desc | `pkg/test_ok.py`、`pkg/./test_ok.py` | `not_executed` | gap |'
                for req_id in (*EXPECTED_R36_49_IDS, 'M99')
            ]
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '\n'.join(all_49_plus_extra) + '\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'r36-49-id-mismatch'):
                parse_r36_49_requirements_map(fake_root)

            # Exact 49 IDs with mixed pkg/test_ok.py and pkg/./test_ok.py deduplicate to 1 normalized path
            all_49_norm = [
                f'| `{req_id}` | desc | `pkg/test_ok.py`、`pkg/./test_ok.py` | `not_executed` | gap |'
                for req_id in EXPECTED_R36_49_IDS
            ]
            (map_dir / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text(
                '\n'.join(all_49_norm) + '\n',
                encoding='utf-8',
            )
            parsed_norm = parse_r36_49_requirements_map(fake_root)
            self.assertEqual(parsed_norm['unique_mapped_test_file_count'], 1)
            self.assertEqual(parsed_norm['unique_mapped_test_files'], ['pkg/test_ok.py'])

            # CLI exit code 1 propagation when --run-contract-tests hits a failing mapped module
            (fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg' / '__init__.py').write_text('', encoding='utf-8')
            dummy_test.write_text(
                'import unittest\nclass T(unittest.TestCase):\n    def test_f(self): self.fail("boom")\n',
                encoding='utf-8',
            )
            env = dict(os.environ)
            env['PYTHONPATH'] = f'{SRC_DIR}{os.pathsep}{SPEC_SRC_DIR}'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-evidence',
                    '--data-dir', str(Path(folder) / 'fail_cli_data'),
                    '--repo-root', str(fake_root),
                    '--python', sys.executable,
                    '--run-contract-tests',
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc.returncode, 1, proc.stderr)
            fail_payload = json.loads(proc.stdout)
            self.assertEqual(fail_payload['contract_tests']['modules_failed'], 1)


if __name__ == '__main__':
    unittest.main()
