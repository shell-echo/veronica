"""Integration tests for CT615 deployment bundle staging, HTTP/SIGTERM smoke, tamper guards, and CI workflow."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.deployment_bundle import (
    MANIFEST_FILENAME,
    _manifest_digest,
    stage_deployment_bundle,
    verify_deployment_bundle,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class DeploymentBundleAndCiTest(unittest.TestCase):
    def test_deterministic_bundle_staging_and_http_sigterm_smoke(self):
        with TemporaryDirectory() as d1, TemporaryDirectory() as d2:
            b1 = Path(d1) / 'bundle_a'
            b2 = Path(d2) / 'bundle_b'

            m1 = stage_deployment_bundle(REPO_ROOT, b1)
            m2 = stage_deployment_bundle(REPO_ROOT, b2)

            self.assertEqual(m1['manifest_digest'], m2['manifest_digest'])
            self.assertEqual(m1['source_tree_digest'], m2['source_tree_digest'])
            self.assertEqual(m1['file_count'], m2['file_count'])
            self.assertEqual(m1['runtime_dependencies'], [])
            self.assertFalse(m1['isolated_has_git'])
            self.assertTrue((b1 / 'modules' / 'echo_governed_module' / 'manifest.json').is_file())
            self.assertTrue((b1 / 'modules' / 'audit_summary_module' / 'manifest.json').is_file())
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertFalse(m1['maturity'][flag])

            report = verify_deployment_bundle(b1, python_executable=sys.executable, run_http_smoke=True)
            self.assertTrue(report['verified'])
            self.assertTrue(report['http_smoke']['http_smoke_passed'])
            self.assertEqual(report['http_smoke']['sqlite_store_count'], 17)
            self.assertTrue(report['http_smoke']['restart_observation_digest_matched'])

    def test_fail_closed_tamper_non_empty_dir_and_cli_entry(self):
        with TemporaryDirectory() as tmp:
            bundle_dir = Path(tmp) / 'bundle'
            out_json = Path(tmp) / 'report.json'

            rc = cli_main([
                'verify-deploy-bundle',
                '--bundle-dir', str(bundle_dir),
                '--repo-root', str(REPO_ROOT),
                '--skip-http-smoke',
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            written = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertTrue(written['verified'])

            # Staging into non-empty directory or nested inside repo_root fails closed (P2-1)
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-dir-not-empty'):
                stage_deployment_bundle(REPO_ROOT, bundle_dir)
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-dir-nested-in-repo'):
                stage_deployment_bundle(REPO_ROOT, REPO_ROOT / 'nested_bundle_should_fail')

            # Tampering manifest fails closed
            manifest_path = bundle_dir / MANIFEST_FILENAME
            orig_manifest = manifest_path.read_text(encoding='utf-8')
            tampered_manifest = json.loads(orig_manifest)
            tampered_manifest['file_count'] = 999999
            manifest_path.write_text(json.dumps(tampered_manifest), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-manifest-tampered'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            manifest_path.write_text(orig_manifest, encoding='utf-8')

            # Tampering a staged governed module fails closed (CT654)
            mod_py = bundle_dir / 'modules' / 'echo_governed_module' / 'module.py'
            orig_mod_py = mod_py.read_text(encoding='utf-8')
            mod_py.write_text(orig_mod_py + '\n# tampered\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-tree-tampered'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            mod_py.write_text(orig_mod_py, encoding='utf-8')

            # Re-signing manifest with forged maturity=True fails closed (P3-2)
            forged_mat = json.loads(orig_manifest)
            forged_mat['maturity']['deployment_qualified'] = True
            forged_body = {k: v for k, v in forged_mat.items() if k != 'manifest_digest'}
            forged_mat['manifest_digest'] = _manifest_digest(forged_body)
            manifest_path.write_text(json.dumps(forged_mat), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-maturity-invalid'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            manifest_path.write_text(orig_manifest, encoding='utf-8')

            # Injecting unmanaged extra file (e.g. PYTHONPATH hijack src/sitecustomize.py) fails closed (P2-2)
            hijack = bundle_dir / 'src' / 'sitecustomize.py'
            hijack.write_text('raise RuntimeError("hijacked")\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-tree-tampered'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            hijack.unlink()

            # Tampering a staged runtime file fails closed
            pyproject_path = bundle_dir / 'pyproject.toml'
            orig_pyp = pyproject_path.read_text(encoding='utf-8')
            pyproject_path.write_text(orig_pyp + '\n# tampered\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-tree-tampered'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            pyproject_path.write_text(orig_pyp, encoding='utf-8')

            # __pycache__ / .pyc residue fails closed (P3-2)
            pyc = bundle_dir / 'src' / 'veronica' / 'stale.pyc'
            pyc.write_bytes(b'0000')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-contains-pycache'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            pyc.unlink()

            # Nested .git directory fails closed (P2-2)
            nested_git = bundle_dir / 'src' / '.git'
            nested_git.mkdir()
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-contains-git'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            nested_git.rmdir()

            # Root .git directory fails closed
            (bundle_dir / '.git').mkdir()
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-contains-git'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)

    def test_github_actions_ci_workflow_structure(self):
        ci_path = REPO_ROOT / '.github/workflows/veronica-ci.yml'
        self.assertTrue(ci_path.is_file())
        text = ci_path.read_text(encoding='utf-8')
        for required_snippet in (
            'python-version:',
            '"3.14"',
            '"3.15"',
            'git diff --check',
            'shared_store_r36.test_c4_selection_integrity',
            'tests.integration.test_deployment_bundle',
            'veronica.cli verify-reproducible',
        ):
            self.assertIn(required_snippet, text)
        self.assertNotIn('pip install', text)


if __name__ == '__main__':
    unittest.main()
