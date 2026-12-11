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
        bad_blk['results'][0]['errors'] = 1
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

        # 9b. Blocked or failed package cannot forge overall_status='passed'
        forged_blk_pass = copy.deepcopy(valid_blk)
        forged_blk_pass['overall_status'] = 'passed'
        with self.assertRaisesRegex(ValueError, 'conformance-overall-status-mismatch'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(forged_blk_pass))

        forged_fail_pass = copy.deepcopy(bundle)
        forged_fail_pass['results'][0]['status'] = 'failed'
        forged_fail_pass['results'][0]['returncode'] = 1
        forged_fail_pass['results'][0]['failures'] = 1
        forged_fail_pass['passed_packages'] = 0
        forged_fail_pass['failed_packages'] = 1
        forged_fail_pass['overall_status'] = 'passed'
        with self.assertRaisesRegex(ValueError, 'conformance-overall-status-mismatch'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(forged_fail_pass))

        # 9c. Forged full_closure=True on subset, package_digest tamper, all-skipped passed, skipped > tests_run
        bad_full = copy.deepcopy(bundle)
        bad_full['full_closure'] = True
        with self.assertRaisesRegex(ValueError, 'conformance-closure-flag-mismatch'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_full))

        bad_pkg_dig = copy.deepcopy(bundle)
        bad_pkg_dig['results'][0]['package_digest'] = 'sha256:' + ('a' * 64)
        with self.assertRaisesRegex(ValueError, 'conformance-package-digest-mismatch'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(bad_pkg_dig))

        all_skipped = copy.deepcopy(bundle)
        all_skipped['results'][0]['skipped'] = all_skipped['results'][0]['tests_run']
        with self.assertRaisesRegex(ValueError, 'conformance-passed-inconsistent'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(all_skipped))

        over_skipped = copy.deepcopy(bundle)
        over_skipped['results'][0]['skipped'] = over_skipped['results'][0]['tests_run'] + 1
        with self.assertRaisesRegex(ValueError, 'conformance-result-count-type'):
            cr.verify_conformance_bundle(REPO_ROOT, _rehash_bundle(over_skipped))

        # 10. Invalid run_conformance inputs
        with self.assertRaisesRegex(ValueError, 'conformance-timeout-invalid'):
            cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36',), timeout_seconds=True)
        with self.assertRaisesRegex(ValueError, 'conformance-package-selection'):
            cr.run_conformance(REPO_ROOT, packages=('nonexistent_pkg',))
        with self.assertRaisesRegex(ValueError, 'conformance-package-duplicate'):
            cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36', 'capability_grant_r36'))

    def test_classify_unittest_output_boundaries(self):
        internal = frozenset(('shared_store_r36', 'admission_r36'))
        sep = '=' * 70 + '\n'

        # 1. Zero tests -> failed
        self.assertEqual(
            cr._classify_unittest_output('Ran 0 tests in 0.000s\n\nOK\n', 0, internal)[0],
            'failed',
        )

        # 2. All skipped -> failed
        self.assertEqual(
            cr._classify_unittest_output('Ran 3 tests in 0.001s\n\nOK (skipped=3)\n', 0, internal)[0],
            'failed',
        )

        # 3. Pure external ModuleNotFoundError -> blocked_host_dependency
        ext_err = (
            sep + "ERROR: test_x\nModuleNotFoundError: No module named 'cbor2'\n"
            'Ran 1 test in 0.001s\n\nFAILED (errors=1)\n'
        )
        self.assertEqual(
            cr._classify_unittest_output(ext_err, 1, internal),
            ('blocked_host_dependency', 1, 0, 1, 0, ['cbor2']),
        )

        # 4. Mixed assertion failure + external ModuleNotFoundError -> failed (never downgraded)
        mixed = (
            sep + "ERROR: test_x\nModuleNotFoundError: No module named 'cbor2'\n"
            + sep + 'FAIL: test_y\nAssertionError: boom\n'
            'Ran 2 tests in 0.001s\n\nFAILED (failures=1, errors=1)\n'
        )
        self.assertEqual(
            cr._classify_unittest_output(mixed, 1, internal)[0],
            'failed',
        )

        # 5. Internal package ModuleNotFoundError -> failed (never masked as host dependency)
        internal_err = (
            sep + "ERROR: test_x\nModuleNotFoundError: No module named 'shared_store_r36.missing'\n"
            'Ran 1 test in 0.001s\n\nFAILED (errors=1)\n'
        )
        self.assertEqual(
            cr._classify_unittest_output(internal_err, 1, internal)[0],
            'failed',
        )

        # 6. Passed run with noisy text before tail summary -> passed with empty missing_modules
        noisy_ok = (
            "ModuleNotFoundError: No module named 'fake'\n"
            'Ran 1 test in 0.000s\nOK (skipped=1)\n'
            'Ran 5 tests in 0.020s\n\nOK (skipped=1)\n'
        )
        self.assertEqual(
            cr._classify_unittest_output(noisy_ok, 0, internal),
            ('passed', 5, 0, 0, 1, []),
        )

    def test_shard_aggregation_and_workers_validation(self):
        # All passed -> passed
        self.assertEqual(
            cr._aggregate_shard_results([
                ('passed', 0, 5, 0, 0, 0, []),
                ('passed', 0, 7, 0, 0, 1, []),
            ]),
            ('passed', 0, 12, 0, 0, 1, []),
        )
        # Blocked + passed -> blocked_host_dependency (deduplicated sorted missing modules)
        self.assertEqual(
            cr._aggregate_shard_results([
                ('passed', 0, 5, 0, 0, 0, []),
                ('blocked_host_dependency', 1, 2, 0, 1, 0, ['rfc8785', 'cbor2']),
            ]),
            ('blocked_host_dependency', 1, 7, 0, 1, 0, ['cbor2', 'rfc8785']),
        )
        # Failed + blocked -> failed (never downgraded)
        self.assertEqual(
            cr._aggregate_shard_results([
                ('blocked_host_dependency', 1, 2, 0, 1, 0, ['cbor2']),
                ('failed', -1, 0, 0, 0, 0, []),
            ]),
            ('failed', -1, 2, 0, 1, 0, []),
        )
        with self.assertRaisesRegex(ValueError, 'conformance-workers-invalid'):
            cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36',), max_workers=True)
        with self.assertRaisesRegex(ValueError, 'conformance-workers-invalid'):
            cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36',), max_workers=0)


if __name__ == '__main__':
    unittest.main()
