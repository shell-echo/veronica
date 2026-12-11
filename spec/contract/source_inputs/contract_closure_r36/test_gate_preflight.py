"""Tests for the fail-closed C7 ContractArtifactGate preflight evaluator."""

from __future__ import annotations

import copy
from pathlib import Path
import unittest

from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from . import closure_manifest as cm
from . import conformance_runner as cr
from . import gate_preflight as gp


REPO_ROOT = Path(__file__).resolve().parents[4]


def _rehash_report(report: dict) -> dict:
    body = {k: v for k, v in report.items() if k != 'preflight_digest'}
    return dict(body, preflight_digest=sha256_digest(canonical_json(body)))


class GatePreflightTest(unittest.TestCase):
    def test_preflight_evaluates_and_verifies_honest_blockers(self):
        manifest = cm.build_closure_manifest(REPO_ROOT)
        bundle = cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36',), timeout_seconds=60)
        report = gp.evaluate_gate_preflight(REPO_ROOT, manifest, bundle)

        self.assertFalse(report['ready_for_formal_gate'])
        self.assertFalse(report['formal_gate_passed'])
        self.assertFalse(report['contract_issued'])
        self.assertIn('conformance_not_full_closure', report['blockers'])
        self.assertIn('original_parents_open:8600', report['blockers'])
        self.assertIn('r36_new_architecture_requirements_unexecuted:49', report['blockers'])
        self.assertIn('target_environment_evidence_missing', report['blockers'])
        self.assertEqual(report['blocker_count'], len(report['blockers']))

        verified = gp.verify_preflight_report(REPO_ROOT, manifest, bundle, report)
        self.assertEqual(verified.state, 'verified')
        self.assertEqual(verified.preflight_digest, report['preflight_digest'])
        self.assertFalse(verified.ready_for_formal_gate)
        self.assertFalse(verified.formal_gate_passed)
        self.assertFalse(verified.contract_issued)

    def test_preflight_rejects_forgeries_and_tampering(self):
        manifest = cm.build_closure_manifest(REPO_ROOT)
        bundle = cr.run_conformance(REPO_ROOT, packages=('capability_grant_r36',), timeout_seconds=60)
        report = gp.evaluate_gate_preflight(REPO_ROOT, manifest, bundle)

        # 1. Forging formal_gate_passed or contract_issued
        for flag in ('formal_gate_passed', 'contract_issued'):
            bad = copy.deepcopy(report)
            bad[flag] = True
            with self.assertRaisesRegex(ValueError, 'preflight-maturity-violation'):
                gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(bad))

        # 2. Forging ready_for_formal_gate=True or dropping blockers
        forged_ready = copy.deepcopy(report)
        forged_ready['blockers'] = []
        forged_ready['blocker_count'] = 0
        forged_ready['ready_for_formal_gate'] = True
        with self.assertRaisesRegex(ValueError, 'preflight-blockers-mismatch'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(forged_ready))

        # 3. Unknown key injection
        with self.assertRaisesRegex(ValueError, 'preflight-report-shape'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(dict(report, injected=1)))

        # 4. Float/bool count confusion
        bad_cnt = copy.deepcopy(report)
        bad_cnt['blocker_count'] = float(bad_cnt['blocker_count'])
        with self.assertRaisesRegex(ValueError, 'preflight-count-type'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(bad_cnt))

        # 5. Tampered preflight_digest
        bad_dig = copy.deepcopy(report)
        bad_dig['preflight_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'preflight-report-digest'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, bad_dig)

        # 6. Mismatched bundle_digest, manifest_digest, cross-bundle splice, bool count, and non-JSON blockers
        bad_bundle_ref = copy.deepcopy(report)
        bad_bundle_ref['conformance_bundle_digest'] = 'sha256:' + ('f' * 64)
        with self.assertRaisesRegex(ValueError, 'preflight-bundle-mismatch'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(bad_bundle_ref))

        bad_man_ref = copy.deepcopy(report)
        bad_man_ref['manifest_digest'] = 'sha256:' + ('e' * 64)
        with self.assertRaisesRegex(ValueError, 'preflight-manifest-mismatch'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(bad_man_ref))

        forged_ready_only = copy.deepcopy(report)
        forged_ready_only['ready_for_formal_gate'] = True
        with self.assertRaisesRegex(ValueError, 'preflight-blockers-mismatch'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(forged_ready_only))

        bool_cnt = copy.deepcopy(report)
        bool_cnt['failed_packages'] = False
        with self.assertRaisesRegex(ValueError, 'preflight-count-type'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, _rehash_report(bool_cnt))

        bad_blockers_type = copy.deepcopy(report)
        bad_blockers_type['blockers'] = [object()]
        with self.assertRaisesRegex(ValueError, 'preflight-report-shape'):
            gp.verify_preflight_report(REPO_ROOT, manifest, bundle, bad_blockers_type)

        other_bundle = cr.run_conformance(REPO_ROOT, packages=('shared_store_r36',), timeout_seconds=60)
        with self.assertRaisesRegex(ValueError, 'preflight-bundle-mismatch'):
            gp.verify_preflight_report(REPO_ROOT, manifest, other_bundle, report)


if __name__ == '__main__':
    unittest.main()
