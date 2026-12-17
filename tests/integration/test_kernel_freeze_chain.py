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
    _parse_utc_iso8601,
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

            # --verify-file combined with build options must fail closed
            proc_mix = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-kernel-freeze-chain',
                    '--verify-file',
                    str(out_path),
                    '--as-of-utc',
                    '2026-12-15T12:00:00Z',
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertNotEqual(proc_mix.returncode, 0)
            self.assertIn('verify-file-cannot-combine-with-build-options', proc_mix.stderr)

            # Symlink guard on --gate-results-file and --output
            sym_gates = Path(td) / 'sym_gates.json'
            sym_gates.symlink_to(gates_path)
            proc_sg = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-kernel-freeze-chain',
                    '--repo-root',
                    str(REPO_ROOT),
                    '--gate-results-file',
                    str(sym_gates),
                    '--as-of-utc',
                    '2026-12-15T12:00:00Z',
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertNotEqual(proc_sg.returncode, 0)
            self.assertIn('kernel-freeze-gate-results-symlink-rejected', proc_sg.stderr)

            sym_out = Path(td) / 'sym_out.json'
            sym_out.symlink_to(out_path)
            proc_so = subprocess.run(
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
                    str(sym_out),
                ],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertNotEqual(proc_so.returncode, 0)
            self.assertIn('kernel-freeze-chain-output-symlink-rejected', proc_so.stderr)

    def test_p2_p3_hardening_invariants_cross_branch_types_and_forged_reports(self) -> None:
        from veronica.kernel_freeze_chain import _canonical_digest

        baseline = build_kernel_baseline_revision(REPO_ROOT)

        # P2-2: bare str / mixed non-str sequence / non-dict predecessors / unhashable gate_name -> ValueError
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-targets'):
            build_kernel_baseline_revision(REPO_ROOT, public_extension_targets='ext1')  # type: ignore[arg-type]
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-targets'):
            build_kernel_baseline_revision(REPO_ROOT, public_extension_targets=[1, 'ext1'])  # type: ignore[list-item]
        with self.assertRaisesRegex(ValueError, 'gate-result-targets'):
            build_gate_result(
                gate_name='ContractArtifactGate',
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=baseline['contract_manifest_digest'],
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2027-01-01T00:00:00Z',
                public_extension_targets='ext1',  # type: ignore[arg-type]
            )
        with self.assertRaisesRegex(ValueError, 'gate-result-unknown-gate'):
            build_gate_result(
                gate_name=['ContractArtifactGate'],  # type: ignore[arg-type]
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=baseline['contract_manifest_digest'],
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2027-01-01T00:00:00Z',
            )
        with self.assertRaisesRegex(ValueError, 'gate-result-predecessors-type'):
            build_gate_result(
                gate_name='ContractArtifactGate',
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=baseline['contract_manifest_digest'],
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2027-01-01T00:00:00Z',
                predecessor_result_digests=['not-a-dict'],  # type: ignore[arg-type]
            )

        # P3-1: unhashable JSON values in applicability/outcome/status raise ValueError (never TypeError)
        good_gr = _build_full_passing_chain(baseline)[0]
        for field_name, err_pat in (('applicability', 'gate-result-applicability'), ('outcome', 'gate-result-outcome')):
            bad = copy.deepcopy(good_gr)
            bad[field_name] = ['unhashable']
            with self.assertRaisesRegex(ValueError, err_pat):
                verify_gate_result(bad)

        full_report = evaluate_kernel_freeze_chain(
            baseline, _build_full_passing_chain(baseline), as_of_utc='2026-12-15T12:00:00Z'
        )
        bad_status = copy.deepcopy(full_report)
        bad_status['gate_evaluations'][0]['status'] = ['unhashable']
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-eval-status:ContractArtifactGate'):
            verify_kernel_freeze_chain_report(bad_status)

        # P2-1: contradictory status/reason, duplicate gate_result_digest, and baseline-borrowed digest rejected
        def _resign_report(rep: dict) -> dict:
            body = {k: v for k, v in rep.items() if k != 'chain_evaluation_digest'}
            return dict(body, chain_evaluation_digest=_canonical_digest(body))

        contra_pass = copy.deepcopy(full_report)
        contra_pass['gate_evaluations'][0]['reason'] = 'contradictory-reason'
        contra_pass['gate_evaluations'][0]['active_passed'] = False
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-eval-passed-consistency:ContractArtifactGate'):
            verify_kernel_freeze_chain_report(_resign_report(contra_pass))

        contra_nonpass = copy.deepcopy(full_report)
        contra_nonpass['gate_evaluations'][0]['status'] = 'invalid'
        contra_nonpass['gate_evaluations'][0]['reason'] = 'ok'
        contra_nonpass['gate_evaluations'][0]['active_passed'] = False
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-eval-nonpassed-consistency:ContractArtifactGate'):
            verify_kernel_freeze_chain_report(_resign_report(contra_nonpass))

        dup_dig = copy.deepcopy(full_report)
        dup_dig['gate_evaluations'][1]['gate_result_digest'] = dup_dig['gate_evaluations'][0]['gate_result_digest']
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-eval-duplicate-digest:ApplicationDependencyLockGate'):
            verify_kernel_freeze_chain_report(_resign_report(dup_dig))

        borrow_base = copy.deepcopy(full_report)
        borrow_base['gate_evaluations'][0]['gate_result_digest'] = baseline['kernel_baseline_digest']
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-eval-baseline-digest-borrowed:ContractArtifactGate'):
            verify_kernel_freeze_chain_report(_resign_report(borrow_base))

        # P3-2: cross-branch subject_digest reuse rejected in verify_gate_result & evaluate_kernel_freeze_chain
        with self.assertRaisesRegex(ValueError, 'gate-result-cross-branch-subject-reuse'):
            build_gate_result(
                gate_name='ContractArtifactGate',
                kernel_baseline_digest=baseline['kernel_baseline_digest'],
                subject_digest=baseline['kernel_baseline_digest'],
                issuer_authority='bp05',
                evidence_manifest_digest=_DUMMY_EVIDENCE_DIGEST,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2027-01-01T00:00:00Z',
            )
        chain_cross_branch = _build_full_passing_chain(
            baseline,
            overrides={'ApplicationBaselineGate': {'subject_digest': baseline['contract_manifest_digest']}},
        )
        r_cb = evaluate_kernel_freeze_chain(baseline, chain_cross_branch, as_of_utc='2026-12-15T12:00:00Z')
        ab_eval = [e for e in r_cb['gate_evaluations'] if e['gate_name'] == 'ApplicationBaselineGate'][0]
        self.assertEqual(ab_eval['reason'], 'wrong-typed-subject-digest')

        # P3-3(a): wrong-typed-subject-digest on ContractArtifactGate & ApplicationDependencyLockGate
        for g_wrong in ('ContractArtifactGate', 'ApplicationDependencyLockGate'):
            c_wt = _build_full_passing_chain(baseline, overrides={g_wrong: {'subject_digest': _DUMMY_EVIDENCE_DIGEST}})
            r_wt = evaluate_kernel_freeze_chain(baseline, c_wt, as_of_utc='2026-12-15T12:00:00Z')
            ev = [e for e in r_wt['gate_evaluations'] if e['gate_name'] == g_wrong][0]
            self.assertEqual(ev['reason'], 'wrong-typed-subject-digest')

        # P3-3(b): stale/mismatched predecessor_result_digests when predecessor itself is active-passed
        c_stale_pred = _build_full_passing_chain(
            baseline,
            overrides={
                'ApplicationDependencyLockGate': {
                    'predecessor_result_digests': {'ContractArtifactGate': _DUMMY_EVIDENCE_DIGEST}
                }
            },
        )
        r_sp = evaluate_kernel_freeze_chain(baseline, c_stale_pred, as_of_utc='2026-12-15T12:00:00Z')
        lock_ev = [e for e in r_sp['gate_evaluations'] if e['gate_name'] == 'ApplicationDependencyLockGate'][0]
        self.assertEqual(lock_ev['reason'], 'predecessor-invalid:ContractArtifactGate')

        # P3-3(c): first_baseline_rule positive/negative & self-predecessor cycle
        b_v2 = build_kernel_baseline_revision(
            REPO_ROOT,
            first_baseline_rule=False,
            supported_predecessor_digests=[baseline['kernel_baseline_digest']],
            public_extension_targets=['ext.port.alpha:v1'],
        )
        self.assertTrue(verify_kernel_baseline_revision(b_v2)['verified'])
        self.assertEqual(b_v2['public_extension_targets'], ['ext.port.alpha:v1'])
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-first-rule-forbids-predecessors'):
            build_kernel_baseline_revision(
                REPO_ROOT,
                first_baseline_rule=True,
                supported_predecessor_digests=[baseline['kernel_baseline_digest']],
            )
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-non-first-requires-predecessors'):
            build_kernel_baseline_revision(REPO_ROOT, first_baseline_rule=False, supported_predecessor_digests=[])
        b_self_cyc = copy.deepcopy(b_v2)
        b_self_cyc['supported_predecessor_digests'] = [b_v2['kernel_baseline_digest']]
        with self.assertRaisesRegex(ValueError, 'kernel-baseline-self-predecessor-cycle'):
            verify_kernel_baseline_revision(b_self_cyc)

        # P3-3(d): forged production_approved=True, digest tamper on as_of_utc, pred-order violation
        forged_prod = copy.deepcopy(full_report)
        forged_prod['production_approved'] = True
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-chain-production-approved-violation'):
            verify_kernel_freeze_chain_report(forged_prod)

        tampered_ts = copy.deepcopy(full_report)
        tampered_ts['as_of_utc'] = '2026-12-15T12:00:01Z'
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-chain-digest-tampered'):
            verify_kernel_freeze_chain_report(tampered_ts)

        pred_order_bad = copy.deepcopy(full_report)
        pred_order_bad['gate_evaluations'][0]['status'] = 'missing'
        pred_order_bad['gate_evaluations'][0]['active_passed'] = False
        pred_order_bad['gate_evaluations'][0]['reason'] = 'gate-result-missing'
        pred_order_bad['gate_evaluations'][0]['gate_result_digest'] = ''
        with self.assertRaisesRegex(ValueError, 'kernel-freeze-eval-pred-order-violation:ApplicationDependencyLockGate'):
            verify_kernel_freeze_chain_report(_resign_report(pred_order_bad))

        # P3-3(e): non-empty public_extension_targets full roundtrip & KernelFreezeGate target mismatch
        r_v2_ok = evaluate_kernel_freeze_chain(b_v2, _build_full_passing_chain(b_v2), as_of_utc='2026-12-15T12:00:00Z')
        self.assertTrue(r_v2_ok['eligible_for_freeze_decision'])
        self.assertFalse(r_v2_ok['public_activation_created'])
        c_kf_mismatch = _build_full_passing_chain(
            b_v2,
            overrides={KERNEL_FREEZE_GATE_NAME: {'public_extension_targets': []}},
        )
        r_kf_mm = evaluate_kernel_freeze_chain(b_v2, c_kf_mismatch, as_of_utc='2026-12-15T12:00:00Z')
        self.assertTrue(r_kf_mm['all_eight_predecessors_passed'])
        self.assertFalse(r_kf_mm['eligible_for_freeze_decision'])
        self.assertEqual(r_kf_mm['gate_evaluations'][-1]['reason'], 'inconsistent-extension-target-closure')

    def test_parse_utc_iso8601_zero_padded_years_cross_platform(self) -> None:
        dt_0001 = _parse_utc_iso8601('0001-01-01T00:00:00Z', 'as-of-utc')
        self.assertEqual(dt_0001.year, 1)
        dt_0099 = _parse_utc_iso8601('0099-12-31T23:59:59Z', 'as-of-utc')
        self.assertEqual(dt_0099.year, 99)
        with self.assertRaisesRegex(ValueError, 'as-of-utc-format'):
            _parse_utc_iso8601('1-01-01T00:00:00Z', 'as-of-utc')


if __name__ == '__main__':
    unittest.main()
