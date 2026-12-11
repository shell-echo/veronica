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

            # Staging into non-empty directory fails closed
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-dir-not-empty'):
                stage_deployment_bundle(REPO_ROOT, bundle_dir)

            # Tampering manifest fails closed
            manifest_path = bundle_dir / MANIFEST_FILENAME
            orig_manifest = manifest_path.read_text(encoding='utf-8')
            tampered_manifest = json.loads(orig_manifest)
            tampered_manifest['file_count'] = 999999
            manifest_path.write_text(json.dumps(tampered_manifest), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-manifest-tampered'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            manifest_path.write_text(orig_manifest, encoding='utf-8')

            # Tampering a staged runtime file fails closed
            pyproject_path = bundle_dir / 'pyproject.toml'
            orig_pyp = pyproject_path.read_text(encoding='utf-8')
            pyproject_path.write_text(orig_pyp + '\n# tampered\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-tree-tampered'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)
            pyproject_path.write_text(orig_pyp, encoding='utf-8')

            # Adding .git directory inside bundle fails closed
            (bundle_dir / '.git').mkdir()
            with self.assertRaisesRegex(ValueError, 'deploy-bundle-contains-git'):
                verify_deployment_bundle(bundle_dir, run_http_smoke=False)

    def test_github_actions_ci_workflow_structure(self):
        ci_path = REPO_ROOT / '.github/workflows/veronica-ci.yml'
        self.assertTrue(ci_path.is_file())
        text = ci_path.read_text(encoding='utf-8')
        for required_snippet in (
            'python-version:',
            '"3.9"',
            '"3.13"',
            'git diff --check',
            'shared_store_r36.test_c4_selection_integrity',
            'tests.integration.test_deployment_bundle',
            'veronica.cli verify-reproducible',
        ):
            self.assertIn(required_snippet, text)
        self.assertNotIn('pip install', text)


if __name__ == '__main__':
    unittest.main()
