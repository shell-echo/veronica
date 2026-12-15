"""Integration tests for CT728 r36 8-Gate formal signoff readiness dossier."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.freeze_readiness_dossier import (
    FREEZE_READINESS_DOSSIER_FORMAT,
    build_freeze_readiness_dossier,
    verify_freeze_readiness_dossier,
)
from veronica.gate_evidence_verifiers import (
    _build_evidence_bundle,
    _canonical_digest,
    run_compatibility_gate_evidence,
    run_reliability_gate_evidence,
    run_security_gate_evidence,
)
from veronica.kernel_freeze_chain import ALL_KERNEL_FREEZE_CHAIN_GATES


REPO_ROOT = Path(__file__).resolve().parents[2]


def _resign(dossier: dict) -> dict:
    body = {k: v for k, v in dossier.items() if k != 'freeze_readiness_dossier_digest'}
    return {**body, 'freeze_readiness_dossier_digest': _canonical_digest(body)}


class TestFreezeReadinessDossier(unittest.TestCase):
    def test_build_verify_determinism_and_tamper_guards(self) -> None:
        sec = run_security_gate_evidence(REPO_ROOT)
        rel = run_reliability_gate_evidence(REPO_ROOT)
        cmp = run_compatibility_gate_evidence(REPO_ROOT)

        d1 = build_freeze_readiness_dossier(
            REPO_ROOT,
            security_evidence=sec,
            reliability_evidence=rel,
            compatibility_evidence=cmp,
        )
        d2 = build_freeze_readiness_dossier(
            REPO_ROOT,
            security_evidence=sec,
            reliability_evidence=rel,
            compatibility_evidence=cmp,
        )
        self.assertEqual(d1['format'], FREEZE_READINESS_DOSSIER_FORMAT)
        self.assertEqual(d1['freeze_readiness_dossier_digest'], d2['freeze_readiness_dossier_digest'])
        self.assertEqual(d1['candidate_evidence_gate_count'], 3)
        self.assertEqual(d1['total_candidate_checks'], 26)
        self.assertEqual(d1['passed_candidate_checks'], 26)
        self.assertTrue(d1['all_candidate_evidence_passed'])
        self.assertTrue(d1['prototype_only'])
        self.assertFalse(d1['formal_kernel_freeze_passed'])
        self.assertFalse(d1['public_activation_created'])
        self.assertFalse(d1['production_approved'])
        self.assertEqual(
            [row['gate_name'] for row in d1['eight_predecessor_gates_matrix']],
            list(ALL_KERNEL_FREEZE_CHAIN_GATES),
        )
        for row in d1['eight_predecessor_gates_matrix']:
            self.assertEqual(row['formal_gate_status'], 'not_issued')
            self.assertTrue(row['requires_independent_external_signoff'])

        ver = verify_freeze_readiness_dossier(d1)
        self.assertTrue(ver['verified'])
        self.assertEqual(ver['freeze_readiness_dossier_digest'], d1['freeze_readiness_dossier_digest'])
        self.assertEqual(ver['total_candidate_checks'], 26)

        # Negative: cross-gate evidence substitution at build time
        with self.assertRaisesRegex(ValueError, 'gate-evidence-gate-name-mismatch'):
            build_freeze_readiness_dossier(
                REPO_ROOT,
                security_evidence=rel,
                reliability_evidence=rel,
                compatibility_evidence=cmp,
            )

        # Negative: tampered digest
        tampered = copy.deepcopy(d1)
        tampered['candidate_gate_evidences']['SecurityGate']['evidence_digest'] = 'sha256:' + '0' * 64
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-matrix-local-evidence-mismatch'):
            verify_freeze_readiness_dossier(tampered)

        tampered_outer = copy.deepcopy(d1)
        tampered_outer['freeze_readiness_dossier_digest'] = 'sha256:' + '0' * 64
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-digest-tampered'):
            verify_freeze_readiness_dossier(tampered_outer)

        # Negative: dishonest flags even when re-signed
        for flag, expected_err in (
            ('formal_kernel_freeze_passed', 'freeze-dossier-formal-freeze-must-be-false'),
            ('public_activation_created', 'freeze-dossier-public-activation-must-be-false'),
            ('production_approved', 'freeze-dossier-production-approved-must-be-false'),
        ):
            bad = copy.deepcopy(d1)
            bad[flag] = True
            with self.assertRaisesRegex(ValueError, expected_err):
                verify_freeze_readiness_dossier(_resign(bad))

        bad_proto = copy.deepcopy(d1)
        bad_proto['prototype_only'] = False
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-prototype-only-must-be-true'):
            verify_freeze_readiness_dossier(_resign(bad_proto))

        bad_extra = copy.deepcopy(d1)
        bad_extra['extra_key'] = 1
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-unexpected-or-missing-keys'):
            verify_freeze_readiness_dossier(_resign(bad_extra))

        bad_matrix_status = copy.deepcopy(d1)
        bad_matrix_status['eight_predecessor_gates_matrix'][0]['formal_gate_status'] = 'passed'
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-matrix-formal-status-invalid'):
            verify_freeze_readiness_dossier(_resign(bad_matrix_status))

        bad_matrix_order = copy.deepcopy(d1)
        bad_matrix_order['eight_predecessor_gates_matrix'][0], bad_matrix_order['eight_predecessor_gates_matrix'][1] = (
            bad_matrix_order['eight_predecessor_gates_matrix'][1],
            bad_matrix_order['eight_predecessor_gates_matrix'][0],
        )
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-matrix-order-invalid'):
            verify_freeze_readiness_dossier(_resign(bad_matrix_order))

        bad_baseline_bind = copy.deepcopy(d1)
        bad_baseline_bind['candidate_gate_evidences']['SecurityGate']['kernel_baseline_digest'] = 'sha256:' + 'f' * 64
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-summary-baseline-mismatch'):
            verify_freeze_readiness_dossier(_resign(bad_baseline_bind))

        # Negative: build-time baseline mismatch on pre-supplied evidence
        wrong_kb_sec = _build_evidence_bundle(
            'SecurityGate',
            'sha256:' + 'e' * 64,
            [{'check_id': 'SEC-01', 'domain': 'isolation', 'passed': True, 'detail': 'ok'}],
        )
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-evidence-baseline-mismatch:SecurityGate'):
            build_freeze_readiness_dossier(
                REPO_ROOT,
                security_evidence=wrong_kb_sec,
                reliability_evidence=rel,
                compatibility_evidence=cmp,
            )

        # Negative: duplicate evidence_digest across gates & self-cycle with kernel_baseline_digest
        dup_ev_dig = copy.deepcopy(d1)
        dup_ev_dig['candidate_gate_evidences']['ReliabilityGate']['evidence_digest'] = (
            dup_ev_dig['candidate_gate_evidences']['SecurityGate']['evidence_digest']
        )
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-duplicate-evidence-digest:ReliabilityGate'):
            verify_freeze_readiness_dossier(_resign(dup_ev_dig))

        self_cyc = copy.deepcopy(d1)
        self_cyc['candidate_gate_evidences']['SecurityGate']['evidence_digest'] = (
            self_cyc['kernel_baseline']['kernel_baseline_digest']
        )
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-summary-digest-self-cycle:SecurityGate'):
            verify_freeze_readiness_dossier(_resign(self_cyc))

        # Negative: tampered maturity & bool masquerading as int even when re-signed
        bad_mat = copy.deepcopy(d1)
        bad_mat['maturity']['production_approved'] = True
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-maturity-mismatch:production_approved'):
            verify_freeze_readiness_dossier(_resign(bad_mat))

        bad_bool_int = copy.deepcopy(d1)
        bad_bool_int['candidate_gate_evidences']['SecurityGate']['check_count'] = True
        with self.assertRaisesRegex(ValueError, 'freeze-dossier-summary-check-count-invalid:SecurityGate'):
            verify_freeze_readiness_dossier(_resign(bad_bool_int))

    def test_cli_build_and_verify_freeze_readiness_dossier_roundtrip(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"

        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sec_p = tmp_dir / 'sec.json'
            rel_p = tmp_dir / 'rel.json'
            cmp_p = tmp_dir / 'cmp.json'
            out_p = tmp_dir / 'freeze_readiness_dossier.json'
            sym_p = tmp_dir / 'sym.json'
            sym_p.symlink_to(out_p)

            sec_p.write_text(json.dumps(run_security_gate_evidence(REPO_ROOT), sort_keys=True), encoding='utf-8')
            rel_p.write_text(json.dumps(run_reliability_gate_evidence(REPO_ROOT), sort_keys=True), encoding='utf-8')
            cmp_p.write_text(json.dumps(run_compatibility_gate_evidence(REPO_ROOT), sort_keys=True), encoding='utf-8')

            p_build = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier',
                    '--security-evidence', str(sec_p),
                    '--reliability-evidence', str(rel_p),
                    '--compatibility-evidence', str(cmp_p),
                    '--output', str(out_p),
                ],
                capture_output=True, text=True, env=env, timeout=30, check=False,
            )
            self.assertEqual(p_build.returncode, 0, msg=p_build.stderr)
            doc = json.loads(p_build.stdout)
            self.assertTrue(doc['all_candidate_evidence_passed'])
            self.assertEqual(doc['total_candidate_checks'], 26)

            p_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier', '--verify-file', str(out_p)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            ver = json.loads(p_ver.stdout)
            self.assertTrue(ver['verified'])
            self.assertEqual(ver['freeze_readiness_dossier_digest'], doc['freeze_readiness_dossier_digest'])

            # Duplicate key rejected fail-closed
            dup_p = tmp_dir / 'dup.json'
            dup_p.write_text('{"formal_kernel_freeze_passed": true, ' + out_p.read_text(encoding='utf-8').strip()[1:], encoding='utf-8')
            p_dup = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier', '--verify-file', str(dup_p)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_dup.returncode, 0)
            self.assertIn('gate-evidence-duplicate-json-key', p_dup.stderr)

            # Symlink rejected fail-closed
            p_sym = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier', '--verify-file', str(sym_p)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym.returncode, 0)
            self.assertIn('gate-evidence-file-symlink-rejected', p_sym.stderr)

            # Mixed --verify-file + build option rejected
            p_mix = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier', '--verify-file', str(out_p), '--security-evidence', str(sec_p)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_mix.returncode, 0)
            self.assertIn('verify-file-cannot-combine-with-build-options', p_mix.stderr)

            # JSON literal null passed to --security-evidence must fail closed (never fall back to live run)
            null_p = tmp_dir / 'null.json'
            null_p.write_text('null', encoding='utf-8')
            p_null = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier',
                    '--security-evidence', str(null_p),
                    '--reliability-evidence', str(rel_p),
                    '--compatibility-evidence', str(cmp_p),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_null.returncode, 0)
            self.assertIn('gate-evidence-must-be-object', p_null.stderr)

            # Valid failing candidate evidence exits 1 on build, yet passes offline --verify-file with all_candidate_evidence_passed=False
            fail_sec = _build_evidence_bundle(
                'SecurityGate',
                doc['kernel_baseline']['kernel_baseline_digest'],
                [{'check_id': 'SEC-01', 'domain': 'isolation', 'passed': False, 'detail': 'simulated-fail'}],
            )
            fail_sec_p = tmp_dir / 'fail_sec.json'
            fail_out_p = tmp_dir / 'fail_dossier.json'
            fail_sec_p.write_text(json.dumps(fail_sec, sort_keys=True), encoding='utf-8')
            p_fail_build = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier',
                    '--security-evidence', str(fail_sec_p),
                    '--reliability-evidence', str(rel_p),
                    '--compatibility-evidence', str(cmp_p),
                    '--output', str(fail_out_p),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_fail_build.returncode, 1)
            fail_doc = json.loads(p_fail_build.stdout)
            self.assertFalse(fail_doc['all_candidate_evidence_passed'])

            p_fail_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'build-freeze-readiness-dossier', '--verify-file', str(fail_out_p)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_fail_ver.returncode, 0, msg=p_fail_ver.stderr)
            fail_ver = json.loads(p_fail_ver.stdout)
            self.assertTrue(fail_ver['verified'])
            self.assertFalse(fail_ver['all_candidate_evidence_passed'])


if __name__ == '__main__':
    unittest.main()
