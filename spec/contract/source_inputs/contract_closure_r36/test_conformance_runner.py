"""Tests for the C6 same-version Conformance runner and fail-closed evidence verifier."""

from __future__ import annotations

import copy
from pathlib import Path
import unittest

from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from . import conformance_runner as cr


REPO_ROOT = Path(__file__).resolve().parents[4]


def _rehash_bundle(bundle: dict) -> dict:
    body = {k: v for k, v in bundle.items() if k != 'bundle_digest'}
    return dict(body, bundle_digest=sha256_digest(canonical_json(body)))


class ConformanceRunnerTest(unittest.TestCase):
    def test_subset_conformance_run_and_verify_roundtrip(self):
        bundle = cr.run_conformance(
            REPO_ROOT,
            packages=('shared_store_r36', 'admission_r36', 'capability_grant_r36'),
            timeout_seconds=60,
        )
        self.assertFalse(bundle['full_closure'])
        self.assertEqual(bundle['overall_status'], 'partial_subset_passed')
        self.assertEqual(bundle['selected_packages'], ['admission_r36', 'capability_grant_r36', 'shared_store_r36'])
        self.assertEqual(bundle['package_count'], 3)
        self.assertEqual(bundle['passed_packages'], 3)
        self.assertEqual(bundle['failed_packages'], 0)
        self.assertEqual(bundle['blocked_packages'], 0)
        self.assertGreater(bundle['total_tests_run'], 15)
        self.assertFalse(bundle['contract_issued'])
        self.assertFalse(bundle['gate_passed'])
        self.assertFalse(bundle['formal_conformance_closed'])

        verified = cr.verify_conformance_bundle(REPO_ROOT, bundle)
        self.assertEqual(verified.state, 'verified')
        self.assertEqual(verified.bundle_digest, bundle['bundle_digest'])
        self.assertEqual(verified.manifest_digest, bundle['manifest_digest'])
        self.assertEqual(verified.overall_status, 'partial_subset_passed')
        self.assertFalse(verified.contract_issued)
        self.assertFalse(verified.gate_passed)
        self.assertFalse(verified.formal_conformance_closed)

    def test_negative_forgeries_and_input_validation_fail_closed(self):
        bundle = cr.run_conformance(
            REPO_ROOT,
            packages=('capability_grant_r36',),
            timeout_seconds=60,
        )

        # 1. Forging overall_status='passed' on a partial subset
        forged_overall = copy.deepcopy(bundle)
        forged_overall['overall_status'] = 'passed'
        with self.assertRaisesRegex(ValueError, 'conformance-overall-status-mismatch'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(forged_overall))

        # 2. Forging maturity flags
        for flag in ('contract_issued', 'gate_passed', 'formal_conformance_closed'):
            bad_mat = copy.deepcopy(bundle)
            bad_mat[flag] = True
            with self.assertRaisesRegex(ValueError, 'conformance-maturity-violation'):
                cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_mat))

        # 3. Tampered bundle_digest
        bad_dig = copy.deepcopy(bundle)
        bad_dig['bundle_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'conformance-bundle-digest'):
            cr.verify_conformance_bundle(REPO_ROOT, bad_dig)

        # 4. Tampered manifest_digest (even re-hashed)
        bad_man = copy.deepcopy(bundle)
        bad_man['manifest_digest'] = 'sha256:' + ('f' * 64)
        with self.assertRaisesRegex(ValueError, 'conformance-manifest-mismatch'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_man))

        # 5. Unknown injected keys at top and result levels
        with self.assertRaisesRegex(ValueError, 'conformance-bundle-shape'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(dict(bundle, injected='x')))

        inj_res = copy.deepcopy(bundle)
        inj_res['results'][0]['injected'] = True
        with self.assertRaisesRegex(ValueError, 'conformance-result-shape'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(inj_res))

        # 6. Float/bool count confusion
        bad_cnt = copy.deepcopy(bundle)
        bad_cnt['passed_packages'] = True
        with self.assertRaisesRegex(ValueError, 'conformance-count-type'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_cnt))

        bad_res_cnt = copy.deepcopy(bundle)
        bad_res_cnt['results'][0]['tests_run'] = float(bad_res_cnt['results'][0]['tests_run'])
        with self.assertRaisesRegex(ValueError, 'conformance-result-count-type'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_res_cnt))

        # 7. Passed status inconsistent with returncode or tests_run
        bad_pass = copy.deepcopy(bundle)
        bad_pass['results'][0]['returncode'] = 1
        with self.assertRaisesRegex(ValueError, 'conformance-passed-inconsistent'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_pass))

        # 8. Blocked status without missing_modules
        bad_blk = copy.deepcopy(bundle)
        bad_blk['results'][0]['status'] = 'blocked_host_dependency'
        bad_blk['results'][0]['returncode'] = 1
        bad_blk['passed_packages'] = 0
        bad_blk['blocked_packages'] = 1
        bad_blk['overall_status'] = 'incomplete_host_environment'
        with self.assertRaisesRegex(ValueError, 'conformance-blocked-inconsistent'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_blk))

        # 9. Valid blocked_host_dependency verifies as incomplete_host_environment, never passed
        valid_blk = copy.deepcopy(bad_blk)
        valid_blk['results'][0]['missing_modules'] = ['cbor2']
        verified_blk = cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(valid_blk))
        self.assertEqual(verified_blk.overall_status, 'incomplete_host_environment')

        # 10. Invalid run_conformance inputs
        with self.assertRaisesRegex(ValueError, 'conformance-timeout-invalid'):
            cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36',), timeout_seconds=True)
        with self.assertRaisesRegex(ValueError, 'conformance-package-selection'):
            cr.run_conformance(REPO_ROOT, packages=('nonexistent_pkg',))
        with self.assertRaisesRegex(ValueError, 'conformance-package-duplicate'):
            cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36', 'capability_grant_r36'))


if __name__ == '__main__':
    unittest.main()
