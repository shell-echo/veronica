"""Integration tests for CT741 r36 production readiness, module admission & scenario evaluation verifier."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.gate_evidence_verifiers import _canonical_digest
from veronica.production_readiness_verifier import (
    EXPECTED_PR_CHECK_IDS,
    PRODUCTION_READINESS_FORMAT,
    PRODUCTION_READINESS_SUBJECT_BRANCH,
    _compute_module_catalog_digest,
    run_production_readiness_verifier,
    verify_production_readiness_bundle,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


def _resign(bundle: dict) -> dict:
    body = {k: v for k, v in bundle.items() if k != 'production_readiness_digest'}
    return {**body, 'production_readiness_digest': _canonical_digest(body)}


class TestProductionReadinessVerifier(unittest.TestCase):
    def test_live_pr01_to_pr08_verifier_and_negative_tamper_guards(self) -> None:
        bundle = run_production_readiness_verifier(REPO_ROOT)
        self.assertEqual(bundle['format'], PRODUCTION_READINESS_FORMAT)
        self.assertEqual(bundle['subject_branch'], PRODUCTION_READINESS_SUBJECT_BRANCH)
        self.assertEqual(bundle['check_count'], 8)
        self.assertEqual(bundle['passed_count'], 8, msg=json.dumps(bundle['checks'], indent=2))
        self.assertEqual(bundle['failed_count'], 0)
        self.assertTrue(bundle['all_checks_passed'])
        self.assertEqual(tuple(c['check_id'] for c in bundle['checks']), EXPECTED_PR_CHECK_IDS)
        self.assertTrue(bundle['prototype_only'])
        self.assertFalse(bundle['formal_module_admission_passed'])
        self.assertFalse(bundle['formal_scenario_evaluation_passed'])
        self.assertFalse(bundle['formal_production_readiness_passed'])
        self.assertFalse(bundle['public_activation_created'])
        self.assertFalse(bundle['production_approved'])

        ver = verify_production_readiness_bundle(bundle)
        self.assertTrue(ver['verified'])
        self.assertEqual(ver['production_readiness_digest'], bundle['production_readiness_digest'])
        self.assertEqual(ver['module_catalog_digest'], bundle['module_catalog_digest'])
        self.assertEqual(ver['deployment_qualification_digest'], bundle['deployment_qualification_digest'])
        self.assertEqual(ver['passed_count'], 8)

        # Negative: tampered digest
        bad_dig = copy.deepcopy(bundle)
        bad_dig['checks'][0]['detail'] = 'tampered'
        with self.assertRaisesRegex(ValueError, 'pr-bundle-digest-tampered'):
            verify_production_readiness_bundle(bad_dig)

        # Negative: honesty mutations even when outer digest re-signed
        for key, bad_val, err in (
            ('prototype_only', False, 'pr-bundle-prototype-only-must-be-true'),
            ('formal_module_admission_passed', True, 'pr-bundle-formal-module-admission-must-be-false'),
            ('formal_scenario_evaluation_passed', True, 'pr-bundle-formal-scenario-eval-must-be-false'),
            ('formal_production_readiness_passed', True, 'pr-bundle-formal-pr-passed-must-be-false'),
            ('public_activation_created', True, 'pr-bundle-public-activation-must-be-false'),
            ('production_approved', True, 'pr-bundle-production-approved-must-be-false'),
        ):
            mut = copy.deepcopy(bundle)
            mut[key] = bad_val
            with self.assertRaisesRegex(ValueError, err):
                verify_production_readiness_bundle(_resign(mut))

        bad_mat = copy.deepcopy(bundle)
        bad_mat['maturity']['production_approved'] = True
        with self.assertRaisesRegex(ValueError, 'pr-bundle-maturity-mismatch:production_approved'):
            verify_production_readiness_bundle(_resign(bad_mat))

        # Negative: invalid anchor digest format
        for anchor_key in (
            'kernel_baseline_digest',
            'archived_keyring_digest',
            'archived_signed_bundle_digest',
            'deployment_qualification_digest',
            'module_catalog_digest',
        ):
            bad_anchor = copy.deepcopy(bundle)
            bad_anchor[anchor_key] = 'sha256:not-hex'
            with self.assertRaisesRegex(ValueError, f'pr-bundle-invalid-{anchor_key}'):
                verify_production_readiness_bundle(_resign(bad_anchor))

        # Negative: check order swap
        swapped = copy.deepcopy(bundle)
        swapped['checks'][0], swapped['checks'][1] = swapped['checks'][1], swapped['checks'][0]
        with self.assertRaisesRegex(ValueError, 'pr-bundle-check-id-order-mismatch:PR-01'):
            verify_production_readiness_bundle(_resign(swapped))

        # Negative: missing check
        short = copy.deepcopy(bundle)
        short['checks'] = short['checks'][:7]
        short['check_count'] = 7
        short['passed_count'] = 7
        with self.assertRaisesRegex(ValueError, 'pr-bundle-checks-count-invalid'):
            verify_production_readiness_bundle(_resign(short))

        # Negative: bool-as-int counts rejected
        for field, bad_val, err in (
            ('check_count', True, 'pr-bundle-check-count-mismatch'),
            ('passed_count', True, 'pr-bundle-passed-count-mismatch'),
            ('failed_count', False, 'pr-bundle-failed-count-mismatch'),
        ):
            b_mut = copy.deepcopy(bundle)
            b_mut[field] = bad_val
            with self.assertRaisesRegex(ValueError, err):
                verify_production_readiness_bundle(_resign(b_mut))

        # Negative: extra key & non-object
        extra = copy.deepcopy(bundle)
        extra['extra_field'] = 1
        with self.assertRaisesRegex(ValueError, 'pr-bundle-unexpected-or-missing-keys'):
            verify_production_readiness_bundle(_resign(extra))
        with self.assertRaisesRegex(ValueError, 'pr-bundle-must-be-object'):
            verify_production_readiness_bundle(None)

        # Negative: _compute_module_catalog_digest rejects tampered entrypoint, manifest symlink, module dir symlink, and invalid entrypoint name
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mods_copy = tdir / 'modules'
            shutil.copytree(REPO_ROOT / 'modules', mods_copy)
            # Tamper entrypoint byte
            echo_ep = mods_copy / 'echo_governed_module' / 'module.py'
            echo_ep.write_text(echo_ep.read_text(encoding='utf-8') + '\n# tampered\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'pr-module-entrypoint-sha-mismatch:echo_governed_module'):
                _compute_module_catalog_digest(mods_copy)

            # Replace manifest with symlink
            mods_sym = tdir / 'modules_sym'
            shutil.copytree(REPO_ROOT / 'modules', mods_sym)
            outside = tdir / 'outside_manifest.json'
            shutil.copyfile(mods_sym / 'echo_governed_module' / 'manifest.json', outside)
            (mods_sym / 'echo_governed_module' / 'manifest.json').unlink()
            (mods_sym / 'echo_governed_module' / 'manifest.json').symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'pr-module-manifest:echo_governed_module-symlink-rejected'):
                _compute_module_catalog_digest(mods_sym)

            # Replace module directory itself with symlink
            mods_dir_sym = tdir / 'modules_dir_sym'
            shutil.copytree(REPO_ROOT / 'modules', mods_dir_sym)
            outside_dir = tdir / 'outside_echo_dir'
            shutil.move(str(mods_dir_sym / 'echo_governed_module'), str(outside_dir))
            (mods_dir_sym / 'echo_governed_module').symlink_to(outside_dir)
            with self.assertRaisesRegex(ValueError, 'pr-module-dir-invalid:echo_governed_module'):
                _compute_module_catalog_digest(mods_dir_sym)

            # Traversal / non-.py entrypoint name rejected even when manifest_digest re-signed
            mods_bad_ep = tdir / 'modules_bad_ep'
            shutil.copytree(REPO_ROOT / 'modules', mods_bad_ep)
            ep_m_path = mods_bad_ep / 'echo_governed_module' / 'manifest.json'
            ep_m = json.loads(ep_m_path.read_text(encoding='utf-8'))
            ep_m['entrypoint'] = '../evil.py'
            ep_body = {k: v for k, v in ep_m.items() if k != 'manifest_digest'}
            ep_m['manifest_digest'] = _canonical_digest(ep_body)
            ep_m_path.write_text(json.dumps(ep_m, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'pr-module-entrypoint-name-invalid:echo_governed_module'):
                _compute_module_catalog_digest(mods_bad_ep)

    def test_cli_verify_production_readiness_output_verify_and_negative_paths(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            out_file = tdir / 'production_readiness.json'

            run_proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli',
                    'verify-production-readiness',
                    '--output', str(out_file),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(run_proc.returncode, 0, msg=run_proc.stderr)
            self.assertTrue(out_file.is_file())
            doc = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertTrue(doc['all_checks_passed'])
            self.assertEqual(doc['passed_count'], 8)

            ver_proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli',
                    'verify-production-readiness',
                    '--verify-file', str(out_file),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(ver_proc.returncode, 0, msg=ver_proc.stderr)
            ver = json.loads(ver_proc.stdout)
            self.assertTrue(ver['verified'])
            self.assertEqual(ver['production_readiness_digest'], doc['production_readiness_digest'])

            # Negative: --verify-file combined with --output, --repo-root, or --verify-archived-crypto fails closed
            for extra_args in (
                ['--output', str(tdir / 'x.json')],
                ['--repo-root', str(REPO_ROOT)],
                ['--verify-archived-crypto'],
            ):
                bad_combo = subprocess.run(
                    [
                        sys.executable, '-B', '-m', 'veronica.cli',
                        'verify-production-readiness',
                        '--verify-file', str(out_file),
                        *extra_args,
                    ],
                    cwd=str(REPO_ROOT),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertNotEqual(bad_combo.returncode, 0)
                self.assertIn('verify-file-cannot-combine-with-build-options', bad_combo.stderr)

            # Negative: symlink --output rejected before running probes
            sym_out = tdir / 'sym_out.json'
            sym_out.symlink_to(tdir / 'target_out.json')
            sym_out_proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli',
                    'verify-production-readiness',
                    '--output', str(sym_out),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(sym_out_proc.returncode, 0)
            self.assertIn('symlink', sym_out_proc.stderr)

            # Negative: symlink --verify-file rejected
            sym_in = tdir / 'sym_pr.json'
            sym_in.symlink_to(out_file)
            sym_proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli',
                    'verify-production-readiness',
                    '--verify-file', str(sym_in),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(sym_proc.returncode, 0)

            # Negative: duplicate JSON key in --verify-file rejected
            dup_file = tdir / 'dup.json'
            dup_file.write_text('{"a": 1, "a": 2}\n', encoding='utf-8')
            dup_proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli',
                    'verify-production-readiness',
                    '--verify-file', str(dup_file),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(dup_proc.returncode, 0)
            self.assertIn('duplicate-json-key', dup_proc.stderr)

            # Negative: non-finite NaN rejected
            nan_file = tdir / 'nan.json'
            nan_file.write_text('{"x": NaN}\n', encoding='utf-8')
            nan_proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli',
                    'verify-production-readiness',
                    '--verify-file', str(nan_file),
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(nan_proc.returncode, 0)
            self.assertIn('non-finite-json-constant', nan_proc.stderr)

            # Negative: forged archived signed_gate_bundle.json fails closed
            forged = tdir / 'forged_repo'
            forged.mkdir()
            for rel_name in ('spec', 'plans', 'tools', 'deploy', 'modules'):
                shutil.copytree(
                    REPO_ROOT / rel_name,
                    forged / rel_name,
                    ignore=shutil.ignore_patterns('.venv', '__pycache__'),
                )
            shutil.copyfile(REPO_ROOT / 'pyproject.toml', forged / 'pyproject.toml')
            bad_bundle_path = forged / 'plans' / 'contract_foundation' / 'r36_8gate_signoff' / 'signed_gate_bundle.json'
            bad_doc = json.loads(bad_bundle_path.read_text(encoding='utf-8'))
            bad_doc['production_approved'] = True
            bad_body = {k: v for k, v in bad_doc.items() if k != 'signed_gate_bundle_digest'}
            bad_doc['signed_gate_bundle_digest'] = _canonical_digest(bad_body)
            bad_bundle_path.write_text(json.dumps(bad_doc, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'pr-archived-production-approved-drift'):
                run_production_readiness_verifier(forged)


if __name__ == '__main__':
    unittest.main()
