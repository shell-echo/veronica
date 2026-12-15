"""Integration tests for CT714 r36 non-circular KernelBaselineRevision & 8-Predecessor Gate-Chain Verifier."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veronica.kernel_freeze_chain import (
    ALL_KERNEL_FREEZE_CHAIN_GATES,
    GATE_REQUIRED_PREDECESSORS,
    KERNEL_BASELINE_FORMAT,
    KERNEL_FREEZE_CHAIN_FORMAT,
    KERNEL_FREEZE_GATE_NAME,
    KERNEL_FREEZE_PREDECESSOR_GATES,
    build_gate_result,
    build_kernel_baseline_revision,
    evaluate_kernel_freeze_chain,
    verify_gate_result,
    verify_kernel_baseline_revision,
    verify_kernel_freeze_chain_report,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
_DUMMY_EVIDENCE_DIGEST = 'sha256:' + 'a' * 64
_DUMMY_APP_BASELINE_DIGEST = 'sha256:' + 'b' * 64
_DUMMY_PLAT_INT_DIGEST = 'sha256:' + 'c' * 64
_DUMMY_EXT_QUAL_DIGEST = 'sha256:' + 'd' * 64
_OTHER_BASELINE_DIGEST = 'sha256:' + 'e' * 64


def _build_full_passing_chain(
    baseline: dict,
    *,
    overrides: dict | None = None,
    skip_gates: set[str] | None = None,
) -> list[dict]:
    """Helper constructing valid external GateResults in exact r36 dependency order for tests."""
    overrides = overrides or {}
    skip_gates = skip_gates or set()
    issued: dict[str, dict] = {}
    results: list[dict] = []

    subject_by_gate = {
        'ContractArtifactGate': baseline['contract_manifest_digest'],
        'ApplicationDependencyLockGate': baseline['lock_baseline_digest'],
        'ApplicationBaselineGate': _DUMMY_APP_BASELINE_DIGEST,
        'PlatformIntegrationGate': _DUMMY_PLAT_INT_DIGEST,
        'ExtensionFreezeGate': _DUMMY_EXT_QUAL_DIGEST,
        'ReliabilityGate': baseline['kernel_baseline_digest'],
        'SecurityGate': baseline['kernel_baseline_digest'],
        'CompatibilityEvolutionGate': baseline['kernel_baseline_digest'],
        'KernelFreezeGate': baseline['kernel_baseline_digest'],
    }

    for gname in ALL_KERNEL_FREEZE_CHAIN_GATES:
        if gname in skip_gates:
            continue
        preds = {p: issued[p]['gate_result_digest'] for p in GATE_REQUIRED_PREDECESSORS[gname] if p in issued}
        kwargs = {
            'gate_name': gname,
            'kernel_baseline_digest': baseline['kernel_baseline_digest'],
            'subject_digest': subject_by_gate[gname],
            'issuer_authority': 'bp05-test-external-gate-authority',
            'evidence_manifest_digest': _DUMMY_EVIDENCE_DIGEST,
            'valid_from_utc': '2026-12-01T00:00:00Z',
            'valid_until_utc': '2027-01-01T00:00:00Z',
            'predecessor_result_digests': preds,
            'public_extension_targets': list(baseline['public_extension_targets']),
            'applicability': 'required',
            'outcome': 'passed',
            'revoked': False,
        }
        kwargs.update(overrides.get(gname, {}))
        gr = build_gate_result(**kwargs)
        issued[gname] = gr
        results.append(gr)
    return results


class TestKernelFreezeChainVerifier(unittest.TestCase):
    def test_live_baseline_non_circular_honesty_and_default_zero_gates(self) -> None:
        baseline = build_kernel_baseline_revision(REPO_ROOT)
        ver_b = verify_kernel_baseline_revision(baseline)
        self.assertTrue(ver_b['verified'])
        self.assertEqual(baseline['format'], KERNEL_BASELINE_FORMAT)
        self.assertEqual(baseline['canonical_package_count'], 31)
        self.assertEqual(baseline['public_extension_targets'], [])
        self.assertTrue(baseline['first_baseline_rule'])
        self.assertEqual(baseline['supported_predecessor_digests'], [])
        self.assertEqual(baseline['supported_platforms'], ['darwin/arm64', 'linux/amd64', 'linux/arm64'])
        self.assertFalse(baseline['maturity']['formal_contract_gate_passed'])
        self.assertEqual(baseline['maturity']['original_parents_open'], 8600)
        self.assertEqual(baseline['maturity']['r36_49_formal_status'], 'not_executed')

        # Anti-cycle & closed-key enforcement on KernelBaselineRevision
        cyclic = copy.deepcopy(baseline)
        cyclic['gate_results'] = []
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-keys'):
            verify_kernel_baseline_revision(cyclic)

        dishonest = copy.deepcopy(baseline)
        dishonest['maturity']['formal_contract_gate_passed'] = True
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-maturity-violation'):
            verify_kernel_baseline_revision(dishonest)

        # Default repository evaluation with 0 external GateResults must honestly report 0/8 passed
        report = evaluate_kernel_freeze_chain(baseline, [], as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(report['format'], KERNEL_FREEZE_CHAIN_FORMAT)
        self.assertEqual(report['passed_predecessor_count'], 0)
        self.assertEqual(report['missing_predecessor_gates'], list(KERNEL_FREEZE_PREDECESSOR_GATES))
        self.assertEqual(report['failing_or_invalid_predecessor_gates'], [])
        self.assertFalse(report['all_eight_predecessors_passed'])
        self.assertFalse(report['kernel_freeze_gate_passed'])
        self.assertFalse(report['eligible_for_freeze_decision'])
        self.assertFalse(report['public_activation_created'])
        self.assertFalse(report['production_approved'])
        ver_r = verify_kernel_freeze_chain_report(report)
        self.assertTrue(ver_r['verified'])
        self.assertFalse(ver_r['eligible_for_freeze_decision'])

    def test_full_eight_predecessors_plus_kernel_freeze_gate_eligibility_without_activation(self) -> None:
        baseline = build_kernel_baseline_revision(REPO_ROOT)
        chain = _build_full_passing_chain(baseline)
        report = evaluate_kernel_freeze_chain(baseline, chain, as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(report['passed_predecessor_count'], 8)
        self.assertEqual(report['missing_predecessor_gates'], [])
        self.assertEqual(report['failing_or_invalid_predecessor_gates'], [])
        self.assertTrue(report['all_eight_predecessors_passed'])
        self.assertTrue(report['kernel_freeze_gate_passed'])
        self.assertTrue(report['eligible_for_freeze_decision'])
        # r36 12_EXTENSION_AND_KERNEL_FREEZE.md: freeze eligibility NEVER auto-activates public ports or production!
        self.assertFalse(report['public_activation_created'])
        self.assertFalse(report['production_approved'])
        self.assertFalse(report['maturity']['formal_contract_gate_passed'])
        ver = verify_kernel_freeze_chain_report(report)
        self.assertTrue(ver['verified'])
        self.assertTrue(ver['eligible_for_freeze_decision'])
        self.assertFalse(ver['public_activation_created'])
        self.assertFalse(ver['production_approved'])

    def test_r36_negative_consistency_cases(self) -> None:
        baseline = build_kernel_baseline_revision(REPO_ROOT)

        # 1. All 8 predecessors pass, but KernelFreezeGate is absent -> NOT eligible
        chain_no_kf = _build_full_passing_chain(baseline, skip_gates={KERNEL_FREEZE_GATE_NAME})
        r_no_kf = evaluate_kernel_freeze_chain(baseline, chain_no_kf, as_of_utc='2026-12-15T12:00:00Z')
        self.assertTrue(r_no_kf['all_eight_predecessors_passed'])
        self.assertFalse(r_no_kf['kernel_freeze_gate_passed'])
        self.assertFalse(r_no_kf['eligible_for_freeze_decision'])
        self.assertFalse(r_no_kf['public_activation_created'])

        # 2. Explicit empty target set still requires ExtensionFreezeGate (missing -> 7/8, NOT eligible)
        chain_no_ext = _build_full_passing_chain(baseline, skip_gates={'ExtensionFreezeGate', KERNEL_FREEZE_GATE_NAME})
        r_no_ext = evaluate_kernel_freeze_chain(baseline, chain_no_ext, as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(r_no_ext['passed_predecessor_count'], 7)
        self.assertEqual(r_no_ext['missing_predecessor_gates'], ['ExtensionFreezeGate'])
        self.assertFalse(r_no_ext['eligible_for_freeze_decision'])

        # 3. Unlisted target smuggled into ExtensionFreezeGate -> rejected (inconsistent target closure)
        chain_smuggle = _build_full_passing_chain(
            baseline,
            overrides={'ExtensionFreezeGate': {'public_extension_targets': ['ext.rogue.port:v1']}},
        )
        r_smuggle = evaluate_kernel_freeze_chain(baseline, chain_smuggle, as_of_utc='2026-12-15T12:00:00Z')
        self.assertFalse(r_smuggle['all_eight_predecessors_passed'])
        self.assertFalse(r_smuggle['eligible_for_freeze_decision'])
        ext_eval = [e for e in r_smuggle['gate_evaluations'] if e['gate_name'] == 'ExtensionFreezeGate'][0]
        self.assertEqual(ext_eval['reason'], 'inconsistent-extension-target-closure')

        # 4. Expired predecessor blocks both itself and KernelFreezeGate
        chain_expired = _build_full_passing_chain(
            baseline,
            overrides={
                'SecurityGate': {
                    'valid_from_utc': '2026-01-01T00:00:00Z',
                    'valid_until_utc': '2026-12-01T00:00:00Z',
                }
            },
        )
        r_exp = evaluate_kernel_freeze_chain(baseline, chain_expired, as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(r_exp['passed_predecessor_count'], 7)
        self.assertFalse(r_exp['eligible_for_freeze_decision'])
        sec_eval = [e for e in r_exp['gate_evaluations'] if e['gate_name'] == 'SecurityGate'][0]
        self.assertEqual(sec_eval['status'], 'expired')
        kf_eval = r_exp['gate_evaluations'][-1]
        self.assertEqual(kf_eval['reason'], 'predecessor-invalid:SecurityGate')

        # 5. Revoked predecessor cascades failure downstream
        chain_rev = _build_full_passing_chain(baseline, overrides={'ContractArtifactGate': {'revoked': True}})
        r_rev = evaluate_kernel_freeze_chain(baseline, chain_rev, as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(r_rev['passed_predecessor_count'], 0)
        self.assertFalse(r_rev['eligible_for_freeze_decision'])
        self.assertEqual(r_rev['gate_evaluations'][0]['status'], 'revoked')

        # 6. Wrong kernel_baseline_digest substitution -> rejected
        chain_wrong_base = _build_full_passing_chain(
            baseline,
            overrides={
                'ReliabilityGate': {
                    'kernel_baseline_digest': _OTHER_BASELINE_DIGEST,
                    'subject_digest': _OTHER_BASELINE_DIGEST,
                }
            },
        )
        r_wb = evaluate_kernel_freeze_chain(baseline, chain_wrong_base, as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(r_wb['passed_predecessor_count'], 7)
        rel_eval = [e for e in r_wb['gate_evaluations'] if e['gate_name'] == 'ReliabilityGate'][0]
        self.assertEqual(rel_eval['reason'], 'wrong-kernel-baseline-subject')

        # 7. Non-required applicability ('not-applicable') on any of the 8 predecessors is rejected
        chain_na = _build_full_passing_chain(
            baseline,
            overrides={'ExtensionFreezeGate': {'applicability': 'not-applicable'}},
        )
        r_na = evaluate_kernel_freeze_chain(baseline, chain_na, as_of_utc='2026-12-15T12:00:00Z')
        self.assertEqual(r_na['passed_predecessor_count'], 7)
        self.assertFalse(r_na['eligible_for_freeze_decision'])

        # 8. Unresolved or failed outcome
        for bad_out in ('failed', 'unresolved'):
            chain_out = _build_full_passing_chain(baseline, overrides={'CompatibilityEvolutionGate': {'outcome': bad_out}})
            r_out = evaluate_kernel_freeze_chain(baseline, chain_out, as_of_utc='2026-12-15T12:00:00Z')
            self.assertEqual(r_out['passed_predecessor_count'], 7)
            self.assertFalse(r_out['eligible_for_freeze_decision'])

        # 9. Duplicate Gate head must fail closed
        dup_chain = _build_full_passing_chain(baseline)
        dup_chain.append(copy.deepcopy(dup_chain[0]))
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-duplicate-gate-head:ContractArtifactGate'):
            evaluate_kernel_freeze_chain(baseline, dup_chain, as_of_utc='2026-12-15T12:00:00Z')

        # 10. Tampered report forging eligible_for_freeze_decision or public_activation_created must fail offline verify
        forged = copy.deepcopy(r_no_kf)
        forged['eligible_for_freeze_decision'] = True
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-chain-eligible'):
            verify_kernel_freeze_chain_report(forged)

        forged_act = copy.deepcopy(evaluate_kernel_freeze_chain(baseline, _build_full_passing_chain(baseline), as_of_utc='2026-12-15T12:00:00Z'))
        forged_act['public_activation_created'] = True
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-chain-public-activation-violation'):
            verify_kernel_freeze_chain_report(forged_act)

        # 11. GateResult structural rejections: invalid calendar date, inverted window, mismatched KernelBaselineRevision subject
        with self.assertRaisesRegex(ValueError, 'gate-result-valid-until-invalid-calendar-time'):
            build_gate_result(
                gate_name='ContractArtifactGate',
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=baseline['contract_manifest_digest'],
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2026-02-30T00:00:00Z',
            )
        with self.assertRaisesRegex(ValueError, 'gate-result-validity-window-inverted'):
            build_gate_result(
                gate_name='ContractArtifactGate',
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=baseline['contract_manifest_digest'],
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-15T00:00:00Z',
                valid_until_utc='2026-12-15T00:00:00Z',
            )
        with self.assertRaisesRegex(ValueError, 'gate-result-kernel-subject-mismatch'):
            build_gate_result(
                gate_name='ReliabilityGate',
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=_OTHER_BASELINE_DIGEST,
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2027-01-01T00:00:00Z',
                predecessor_result_digests={'PlatformIntegrationGate': _DUMMY_PLAT_INT_DIGEST},
            )
        bad_gr = copy.deepcopy(chain_no_kf[0])
        bad_gr['issuer_authority'] = 'tampered'
        with self.assertRaisesRegex(ValueError, 'gate-result-digest-tampered'):
            verify_gate_result(bad_gr)

    def test_cli_verify_kernel_freeze_chain_roundtrip_and_symlink_guards(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / 'chain_report.json'
            proc = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-kernel-freeze-chain',
                    '--repo-root',
                    str(REPO_ROOT),
                    '--as-of-utc',
                    '2026-12-15T12:00:00Z',
                    '--output',
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(out_path.read_text(encoding='utf-8'))
            self.assertEqual(report['passed_predecessor_count'], 0)
            self.assertFalse(report['eligible_for_freeze_decision'])

            # Offline CLI --verify-file roundtrip
            proc_v = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-kernel-freeze-chain',
                    '--verify-file',
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_v.returncode, 0, proc_v.stderr)
            ver = json.loads(proc_v.stdout)
            self.assertTrue(ver['verified'])
            self.assertEqual(ver['chain_evaluation_digest'], report['chain_evaluation_digest'])

            # External --gate-results-file CLI pass-through
            gates_path = Path(td) / 'external_gates.json'
            gates_path.write_text(
                json.dumps(_build_full_passing_chain(report['kernel_baseline']), indent=2),
                encoding='utf-8',
            )
            out_full = Path(td) / 'chain_full.json'
            proc_f = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-kernel-freeze-chain',
                    '--repo-root',
                    str(REPO_ROOT),
                    '--gate-results-file',
                    str(gates_path),
                    '--as-of-utc',
                    '2026-12-15T12:00:00Z',
                    '--output',
                    str(out_full),
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc_f.returncode, 0, proc_f.stderr)
            full_rep = json.loads(out_full.read_text(encoding='utf-8'))
            self.assertEqual(full_rep['passed_predecessor_count'], 8)
            self.assertTrue(full_rep['eligible_for_freeze_decision'])
            self.assertFalse(full_rep['public_activation_created'])

            # Symlink guard on --verify-file
            sym_path = Path(td) / 'sym_report.json'
            sym_path.symlink_to(out_path)
            proc_sym = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-kernel-freeze-chain',
                    '--verify-file',
                    str(sym_path),
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertNotEqual(proc_sym.returncode, 0)
            self.assertIn('kernel-freeze-chain-file-symlink-rejected', proc_sym.stderr)


if __name__ == '__main__':
    unittest.main()
