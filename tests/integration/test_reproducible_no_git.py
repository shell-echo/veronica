"""Integration tests for CT607 .git-free isolated reproducible runtime & evidence verification."""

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

from veronica.reproducible_check import (
    compute_runtime_source_tree_digest,
    verify_reproducible_without_git,
)


class ReproducibleNoGitIntegrationTest(unittest.TestCase):
    def test_verify_reproducible_without_git_byte_for_byte_match(self):
        tree_info = compute_runtime_source_tree_digest(REPO_ROOT)
        self.assertGreater(tree_info['file_count'], 200)
        self.assertTrue(tree_info['source_tree_digest'].startswith('sha256:'))

        report = verify_reproducible_without_git(REPO_ROOT, python_executable=sys.executable)
        self.assertFalse(report['isolated_has_git'])
        self.assertEqual(report['source_tree_digest'], tree_info['source_tree_digest'])
        self.assertTrue(report['source_tree_digest_matched'])
        self.assertTrue(report['evidence_bundle_digest_matched'])
        self.assertTrue(report['evidence_bundle_digest'].startswith('sha256:'))

        mat = report['maturity']
        self.assertFalse(mat['formal_contract_gate_passed'])
        self.assertFalse(mat['application_dependency_lock_passed'])
        self.assertFalse(mat['platform_integration_gate_passed'])
        self.assertFalse(mat['deployment_qualified'])
        self.assertFalse(mat['production_approved'])

    def test_cli_verify_reproducible_and_output_file(self):
        with tempfile.TemporaryDirectory() as folder:
            out_file = Path(folder) / 'reproducible.json'
            env = dict(os.environ)
            env['PYTHONPATH'] = f'{SRC_DIR}{os.pathsep}{SPEC_SRC_DIR}'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-reproducible',
                    '--repo-root', str(REPO_ROOT),
                    '--python', sys.executable,
                    '--output', str(out_file),
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out_file.is_file())
            stdout_json = json.loads(proc.stdout)
            file_json = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(stdout_json, file_json)
            self.assertFalse(file_json['isolated_has_git'])
            self.assertTrue(file_json['evidence_bundle_digest_matched'])
            self.assertFalse(file_json['maturity']['deployment_qualified'])

    def test_source_tree_digest_ignores_pycache_and_fails_closed_on_missing_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            fake_root = Path(folder) / 'repo'
            (fake_root / 'src' / 'veronica').mkdir(parents=True)
            (fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg').mkdir(parents=True)
            (fake_root / 'modules' / 'demo_mod').mkdir(parents=True)
            (fake_root / 'plans' / 'contract_foundation').mkdir(parents=True)
            (fake_root / 'pyproject.toml').write_text('[project]\nname = "x"\n', encoding='utf-8')
            (fake_root / 'plans' / 'contract_foundation' / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md').write_text('# m\n', encoding='utf-8')
            (fake_root / 'src' / 'veronica' / '__init__.py').write_text('X = 1\n', encoding='utf-8')
            (fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg' / 'a.py').write_text('Y = 2\n', encoding='utf-8')
            (fake_root / 'modules' / 'demo_mod' / 'module.py').write_text('Z = 3\n', encoding='utf-8')

            with self.assertRaisesRegex(ValueError, 'missing-reproducible-dir:extensions/skills'):
                compute_runtime_source_tree_digest(fake_root)
            (fake_root / 'extensions/skills').mkdir(parents=True)
            (fake_root / 'extensions/skills/registry.json').write_text('{}')
            before = compute_runtime_source_tree_digest(fake_root)

            # Adding __pycache__ / .pyc / .pyo MUST NOT change source_tree_digest
            cache_dir = fake_root / 'src' / 'veronica' / '__pycache__'
            cache_dir.mkdir()
            (cache_dir / 'mod.cpython-313.pyc').write_bytes(b'\x00\x01\x02')
            (fake_root / 'spec' / 'contract' / 'source_inputs' / 'pkg' / 'a.pyo').write_bytes(b'\x03\x04')
            after = compute_runtime_source_tree_digest(fake_root)
            self.assertEqual(before, after)

            # Missing required file fails closed
            (fake_root / 'pyproject.toml').unlink()
            with self.assertRaisesRegex(ValueError, 'missing-reproducible-file:pyproject.toml'):
                compute_runtime_source_tree_digest(fake_root)

            # Missing required dir fails closed
            (fake_root / 'pyproject.toml').write_text('[project]\nname = "x"\n', encoding='utf-8')
            for p in (fake_root / 'src' / 'veronica').rglob('*'):
                if p.is_file():
                    p.unlink()
            for p in sorted((fake_root / 'src' / 'veronica').rglob('*'), reverse=True):
                if p.is_dir():
                    p.rmdir()
            (fake_root / 'src' / 'veronica').rmdir()
            with self.assertRaisesRegex(ValueError, 'missing-reproducible-dir:src/veronica'):
                compute_runtime_source_tree_digest(fake_root)


if __name__ == '__main__':
    unittest.main()
