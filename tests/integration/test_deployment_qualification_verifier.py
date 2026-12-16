"""Integration tests for CT738 r36 deployment qualification candidate verifier."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.deployment_qualification_verifier import (
    DEPLOYMENT_QUALIFICATION_FORMAT,
    DEPLOYMENT_QUALIFICATION_SUBJECT_BRANCH,
    EXPECTED_DQ_CHECK_IDS,
    _backup_sqlite_tree,
    run_deployment_qualification_verifier,
    verify_deployment_qualification_bundle,
)
from veronica.gate_evidence_verifiers import _canonical_digest


REPO_ROOT = Path(__file__).resolve().parents[2]


def _resign(bundle: dict) -> dict:
    body = {k: v for k, v in bundle.items() if k != 'deployment_qualification_digest'}
    return {**body, 'deployment_qualification_digest': _canonical_digest(body)}


class TestDeploymentQualificationVerifier(unittest.TestCase):
    def test_live_dq01_to_dq08_verifier_and_negative_tamper_guards(self) -> None:
        bundle = run_deployment_qualification_verifier(REPO_ROOT)
        self.assertEqual(bundle['format'], DEPLOYMENT_QUALIFICATION_FORMAT)
        self.assertEqual(bundle['subject_branch'], DEPLOYMENT_QUALIFICATION_SUBJECT_BRANCH)
        self.assertEqual(bundle['check_count'], 8)
        self.assertEqual(bundle['passed_count'], 8, msg=json.dumps(bundle['checks'], indent=2))
        self.assertEqual(bundle['failed_count'], 0)
        self.assertTrue(bundle['all_checks_passed'])
        self.assertEqual(tuple(c['check_id'] for c in bundle['checks']), EXPECTED_DQ_CHECK_IDS)
        self.assertTrue(bundle['prototype_only'])
        self.assertFalse(bundle['formal_deployment_qualification_passed'])
        self.assertFalse(bundle['public_activation_created'])
        self.assertFalse(bundle['production_approved'])

        ver = verify_deployment_qualification_bundle(bundle)
        self.assertTrue(ver['verified'])
        self.assertEqual(ver['deployment_qualification_digest'], bundle['deployment_qualification_digest'])
        self.assertEqual(ver['passed_count'], 8)

        # Negative: tampered digest
        bad_dig = copy.deepcopy(bundle)
        bad_dig['checks'][0]['detail'] = 'tampered'
        with self.assertRaisesRegex(ValueError, 'dq-bundle-digest-tampered'):
            verify_deployment_qualification_bundle(bad_dig)

        # Negative: honesty mutations even when outer digest re-signed
        for key, bad_val, err in (
            ('prototype_only', False, 'dq-bundle-prototype-only-must-be-true'),
            ('formal_deployment_qualification_passed', True, 'dq-bundle-formal-dq-passed-must-be-false'),
            ('public_activation_created', True, 'dq-bundle-public-activation-must-be-false'),
            ('production_approved', True, 'dq-bundle-production-approved-must-be-false'),
        ):
            mut = copy.deepcopy(bundle)
            mut[key] = bad_val
            with self.assertRaisesRegex(ValueError, err):
                verify_deployment_qualification_bundle(_resign(mut))

        bad_mat = copy.deepcopy(bundle)
        bad_mat['maturity']['deployment_qualified'] = True
        with self.assertRaisesRegex(ValueError, 'dq-bundle-maturity-mismatch:deployment_qualified'):
            verify_deployment_qualification_bundle(_resign(bad_mat))

        # Negative: check order swap
        swapped = copy.deepcopy(bundle)
        swapped['checks'][0], swapped['checks'][1] = swapped['checks'][1], swapped['checks'][0]
        with self.assertRaisesRegex(ValueError, 'dq-bundle-check-id-order-mismatch:DQ-01'):
            verify_deployment_qualification_bundle(_resign(swapped))

        # Negative: missing check
        short = copy.deepcopy(bundle)
        short['checks'] = short['checks'][:7]
        short['check_count'] = 7
        short['passed_count'] = 7
        with self.assertRaisesRegex(ValueError, 'dq-bundle-checks-count-invalid'):
            verify_deployment_qualification_bundle(_resign(short))

        # Negative: bool-as-int counts rejected
        for field, bad_val, err in (
            ('check_count', True, 'dq-bundle-check-count-mismatch'),
            ('passed_count', True, 'dq-bundle-passed-count-mismatch'),
            ('failed_count', False, 'dq-bundle-failed-count-mismatch'),
        ):
            b_mut = copy.deepcopy(bundle)
            b_mut[field] = bad_val
            with self.assertRaisesRegex(ValueError, err):
                verify_deployment_qualification_bundle(_resign(b_mut))

        # Negative: extra key & non-object
        extra = copy.deepcopy(bundle)
        extra['extra_field'] = 1
        with self.assertRaisesRegex(ValueError, 'dq-bundle-unexpected-or-missing-keys'):
            verify_deployment_qualification_bundle(_resign(extra))
        with self.assertRaisesRegex(ValueError, 'dq-bundle-must-be-object'):
            verify_deployment_qualification_bundle(None)

        # Negative: _backup_sqlite_tree rejects file symlinks and directory symlinks
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            src_d = tdir / 'src'
            dst_d = tdir / 'dst'
            outside = tdir / 'outside.txt'
            outside.write_text('secret', encoding='utf-8')
            src_d.mkdir()
            (src_d / 'leak.txt').symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'dq-backup-symlink-rejected'):
                _backup_sqlite_tree(src_d, dst_d)

            (src_d / 'leak.txt').unlink()
            out_dir = tdir / 'out_dir'
            out_dir.mkdir()
            (src_d / 'link_dir').symlink_to(out_dir)
            with self.assertRaisesRegex(ValueError, 'dq-backup-symlink-rejected'):
                _backup_sqlite_tree(src_d, dst_d)

            # Negative: forged archived signed_gate_bundle.json (recomputed outer digest) fails DQ-08 & CLI exits 1
            import shutil

            forged_repo = tdir / 'forged_repo'
            forged_repo.mkdir()
            for copy_dir in ('spec', 'src', 'modules', 'deploy', 'tools', 'plans/contract_foundation'):
                shutil.copytree(
                    REPO_ROOT / copy_dir,
                    forged_repo / copy_dir,
                    ignore=shutil.ignore_patterns('.venv', '__pycache__'),
                )
            for copy_file in ('pyproject.toml', 'Dockerfile', 'Dockerfile.a3', '.dockerignore', 'Dockerfile.a3.dockerignore', 'compose.yaml', 'compose.multitenant.yaml', 'compose.a3.yaml'):
                src_f = REPO_ROOT / copy_file
                if src_f.is_file():
                    shutil.copyfile(src_f, forged_repo / copy_file)
            signoff_dst = forged_repo / 'plans' / 'contract_foundation' / 'r36_8gate_signoff'
            bd_src = REPO_ROOT / 'plans' / 'contract_foundation' / 'r36_8gate_signoff' / 'signed_gate_bundle.json'
            forged_bd = json.loads(bd_src.read_text(encoding='utf-8'))
            forged_bd['signed_gate_results'] = []
            forged_bd['all_signatures_verified'] = False
            forged_bd['maturity']['production_approved'] = True
            forged_body = {k: v for k, v in forged_bd.items() if k != 'signed_gate_bundle_digest'}
            forged_bd['signed_gate_bundle_digest'] = _canonical_digest(forged_body)
            (signoff_dst / 'signed_gate_bundle.json').write_text(
                json.dumps(forged_bd, indent=2, sort_keys=True) + '\n',
                encoding='utf-8',
            )
            env = dict(os.environ)
            env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
            p_fail = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--repo-root', str(forged_repo)],
                capture_output=True, text=True, env=env, timeout=60, check=False,
            )
            self.assertEqual(p_fail.returncode, 1, msg=p_fail.stderr)
            self.assertTrue(p_fail.stdout.strip(), msg=f'expected JSON stdout, stderr={p_fail.stderr}')
            fail_doc = json.loads(p_fail.stdout)
            self.assertFalse(fail_doc['all_checks_passed'])
            dq08 = [c for c in fail_doc['checks'] if c['check_id'] == 'DQ-08'][0]
            self.assertFalse(dq08['passed'])
            self.assertIn('archived-bundle-entries-invalid', dq08['detail'])

    def test_cli_roundtrip_env_hermeticity_and_negative_io_guards(self) -> None:
        env_clean = dict(os.environ)
        env_clean['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"

        env_polluted = dict(env_clean)
        env_polluted['HTTP_PROXY'] = 'http://127.0.0.1:9'
        env_polluted['HTTPS_PROXY'] = 'http://127.0.0.1:9'
        env_polluted['VERONICA_LLM_BASE_URL'] = 'https://invalid.example.invalid/v1'
        env_polluted['VERONICA_LLM_API_KEY'] = 'polluted-unused'

        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            out1 = tdir / 'dq_clean.json'
            out2 = tdir / 'dq_polluted.json'

            p1 = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--output', str(out1)],
                capture_output=True, text=True, env=env_clean, timeout=60, check=False,
            )
            self.assertEqual(p1.returncode, 0, msg=p1.stderr)
            d1 = json.loads(p1.stdout)

            p2 = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--output', str(out2)],
                capture_output=True, text=True, env=env_polluted, timeout=60, check=False,
            )
            self.assertEqual(p2.returncode, 0, msg=p2.stderr)
            d2 = json.loads(p2.stdout)
            self.assertEqual(d1, d2)

            p_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--verify-file', str(out1)],
                capture_output=True, text=True, env=env_clean, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            vdoc = json.loads(p_ver.stdout)
            self.assertTrue(vdoc['verified'])
            self.assertEqual(vdoc['deployment_qualification_digest'], d1['deployment_qualification_digest'])

            # Mutual exclusion
            for extra_args in (['--output', str(tdir / 'x.json')], ['--repo-root', str(REPO_ROOT)]):
                p_mx = subprocess.run(
                    [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--verify-file', str(out1)] + extra_args,
                    capture_output=True, text=True, env=env_clean, timeout=20, check=False,
                )
                self.assertNotEqual(p_mx.returncode, 0)
                self.assertIn('verify-file-cannot-combine-with-build-options', p_mx.stderr)

            # Symlink --output & --verify-file rejected fail-fast
            sym_out = tdir / 'sym_out.json'
            sym_out.symlink_to(tdir / 'target.json')
            p_sym_out = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--output', str(sym_out)],
                capture_output=True, text=True, env=env_clean, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym_out.returncode, 0)
            self.assertIn('gate-evidence-output-symlink-rejected', p_sym_out.stderr)

            sym_in = tdir / 'sym_in.json'
            sym_in.symlink_to(out1)
            p_sym_in = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--verify-file', str(sym_in)],
                capture_output=True, text=True, env=env_clean, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym_in.returncode, 0)
            self.assertIn('gate-evidence-file-symlink-rejected', p_sym_in.stderr)

            # Duplicate JSON key & NaN rejected
            dup_p = tdir / 'dup.json'
            dup_p.write_text('{"a": 1, "a": 2}\n', encoding='utf-8')
            p_dup = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--verify-file', str(dup_p)],
                capture_output=True, text=True, env=env_clean, timeout=20, check=False,
            )
            self.assertNotEqual(p_dup.returncode, 0)
            self.assertIn('gate-evidence-duplicate-json-key:a', p_dup.stderr)

            nan_p = tdir / 'nan.json'
            nan_p.write_text('{"a": NaN}\n', encoding='utf-8')
            p_nan = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-deployment-qualification', '--verify-file', str(nan_p)],
                capture_output=True, text=True, env=env_clean, timeout=20, check=False,
            )
            self.assertNotEqual(p_nan.returncode, 0)
            self.assertIn('gate-evidence-non-finite-json-constant:NaN', p_nan.stderr)


if __name__ == '__main__':
    unittest.main()
