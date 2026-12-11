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


if __name__ == '__main__':
    unittest.main()
