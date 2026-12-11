"""Tests for B15 provider_convergence_r36 zero-writer BP01 <-> BP04 recovery bridge."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
import unittest

from data_handling_r36.common import DataLineage, seal_record
from evidence_trust_r36.test_model import ref

from provider_convergence_r36 import convergence_store as cs
from provider_convergence_r36 import recovery_bridge as rb


class RecoveryBridgeTest(unittest.TestCase):
    def setUp(self):
        self.lineage = DataLineage(
            business_application=ref('Lineage Authority', 'ba-b15'),
            client_application=ref('Lineage Authority', 'ca-b15'),
            tenant=ref('Lineage Authority', 'tenant-b15'),
            principal=ref('Lineage Authority', 'principal-b15'),
        )
        self.other_lineage = DataLineage(
            business_application=ref('Lineage Authority', 'ba-b15'),
            client_application=ref('Lineage Authority', 'ca-other'),
            tenant=ref('Lineage Authority', 'tenant-other'),
            principal=ref('Lineage Authority', 'principal-other'),
        )
        self.wo_ref = ref(rb.BP01_EXECUTION_OWNER, 'wo-bridge-1')
        self.run_ref = ref(rb.BP01_EXECUTION_OWNER, 'run-bridge-1')
        self.cut_ref = ref(rb.BP01_EXECUTION_OWNER, 'ev-cut-1')
        self.op_ref = ref('BP02 Operation Authority', 'op-bridge-1')
        self.attempt_ref = ref('BP04 Dispatch Authority', 'att-bridge-1')
        self.binding_ref = ref('BP02 Provider Authority', 'pb-1')
        self.cmd_ref = ref(cs.CONVERGENCE_OWNER, 'cmd-1')

    def _conv(
        self,
        *,
        rev='1',
        state='pending',
        control_applied=False,
        pending_evidence=False,
        obs_count=0,
        ctrl_count=0,
        fence=1,
        lineage=None,
        op_ref=None,
    ):
        prev = None if rev == '1' else ref(cs.CONVERGENCE_OWNER, 'conv-1', str(int(rev) - 1))
        rec = cs.ProviderConvergenceRecord(
            reference=ref(cs.CONVERGENCE_OWNER, 'conv-1', rev),
            convergence_identity='conv-1',
            operation_ref=self.op_ref if op_ref is None else op_ref,
            attempt_ref=self.attempt_ref,
            provider_binding_ref=self.binding_ref,
            lease_fence_token=fence,
            state=state,
            control_applied=control_applied,
            pending_evidence=pending_evidence,
            observation_count=obs_count,
            control_count=ctrl_count,
            lineage=self.lineage if lineage is None else lineage,
            valid_from=1,
            expires_at=100,
            previous_ref=prev,
            source_command_ref=self.cmd_ref,
        )
        return seal_record(rec, cs.CONVERGENCE_STORE_FORMAT)

    def _premise(self, *, phase='running', control_requested=False, fence=1, lineage=None):
        return rb.seal_bridge_premise(
            premise_identity='prem-1',
            work_order_ref=self.wo_ref,
            run_ref=self.run_ref,
            operation_ref=self.op_ref,
            attempt_ref=self.attempt_ref,
            lease_fence_token=fence,
            bp01_phase=phase,
            control_requested=control_requested,
            lineage=self.lineage if lineage is None else lineage,
            cut_event_ref=self.cut_ref,
        )

    def test_convergence_matrix_and_control_prevails(self):
        # pending -> await_convergence, reuse_blocked=True
        d_pending = rb.evaluate_recovery_bridge(self._premise(), self._conv(state='pending'))
        self.assertEqual(d_pending.bridge_action, 'await_convergence')
        self.assertTrue(d_pending.reuse_blocked)

        # disagreement_unknown -> hold_unknown_block_reuse, reuse_blocked=True
        d_unknown = rb.evaluate_recovery_bridge(
            self._premise(phase='unresolved'),
            self._conv(rev='2', state='disagreement_unknown', pending_evidence=True, obs_count=2),
        )
        self.assertEqual(d_unknown.bridge_action, 'hold_unknown_block_reuse')
        self.assertTrue(d_unknown.reuse_blocked)

        # reconciled_succeeded (no control) -> settle_succeeded, reuse_blocked=False
        d_ok = rb.evaluate_recovery_bridge(
            self._premise(phase='unresolved'),
            self._conv(rev='3', state='reconciled_succeeded', obs_count=2),
        )
        self.assertEqual(d_ok.bridge_action, 'settle_succeeded')
        self.assertFalse(d_ok.reuse_blocked)

        # BP01 control_requested vs BP04 converged_succeeded -> conflict held unknown, never settle_succeeded
        d_conflict = rb.evaluate_recovery_bridge(
            self._premise(phase='cancelling', control_requested=True),
            self._conv(rev='2', state='converged_succeeded', obs_count=1),
        )
        self.assertEqual(d_conflict.bridge_action, 'hold_unknown_block_reuse')
        self.assertTrue(d_conflict.control_enforced)
        self.assertTrue(d_conflict.reuse_blocked)

        # control_applied + control_stopped -> settle_cancelled_or_failed, permission_restored=False
        d_stop = rb.evaluate_recovery_bridge(
            self._premise(phase='cancelling', control_requested=True),
            self._conv(rev='2', state='control_stopped', control_applied=True, ctrl_count=1),
        )
        self.assertEqual(d_stop.bridge_action, 'settle_cancelled_or_failed')
        self.assertTrue(d_stop.control_enforced)
        self.assertFalse(d_stop.reuse_blocked)
        self.assertFalse(d_stop.permission_restored)

        # pending_evidence=True ALWAYS blocks reuse even on reconciled_succeeded (P2-2)
        d_reconciled_pending = rb.evaluate_recovery_bridge(
            self._premise(phase='unresolved'),
            self._conv(rev='3', state='reconciled_succeeded', pending_evidence=True, obs_count=2),
        )
        self.assertEqual(d_reconciled_pending.bridge_action, 'hold_unknown_block_reuse')
        self.assertTrue(d_reconciled_pending.reuse_blocked)

        # cancelling/cancelled premise without control_requested rejected (P2-3)
        with self.assertRaisesRegex(ValueError, 'bridge-cancel-requires-control'):
            self._premise(phase='cancelling', control_requested=False)
        with self.assertRaisesRegex(ValueError, 'bridge-cancel-requires-control'):
            self._premise(phase='cancelled', control_requested=False)

        # converged_failed -> settle_failed
        d_fail = rb.evaluate_recovery_bridge(
            self._premise(phase='running'),
            self._conv(rev='2', state='converged_failed', obs_count=1),
        )
        self.assertEqual(d_fail.bridge_action, 'settle_failed')
        self.assertFalse(d_fail.reuse_blocked)

    def test_fail_closed_mismatches_and_transition_monotonicity(self):
        # Cross-lineage, cross-operation, stale fence, tampered digest
        with self.assertRaisesRegex(ValueError, 'bridge-lineage-mismatch'):
            rb.evaluate_recovery_bridge(self._premise(), self._conv(lineage=self.other_lineage))
        with self.assertRaisesRegex(ValueError, 'bridge-operation-mismatch'):
            rb.evaluate_recovery_bridge(
                self._premise(), self._conv(op_ref=ref('BP02 Operation Authority', 'op-other')),
            )
        with self.assertRaisesRegex(ValueError, 'bridge-fence-mismatch'):
            rb.evaluate_recovery_bridge(self._premise(fence=2), self._conv(fence=1))
        tampered = replace(self._premise(), premise_digest='0' * 64)
        with self.assertRaisesRegex(ValueError, 'bridge-premise-digest-mismatch'):
            rb.evaluate_recovery_bridge(tampered, self._conv())

        # Valid monotonic progression: pending -> hold_unknown -> settle_succeeded
        d1 = rb.evaluate_recovery_bridge(self._premise(fence=1), self._conv(state='pending', fence=1))
        d2 = rb.evaluate_recovery_bridge(
            self._premise(phase='unresolved', fence=2),
            self._conv(rev='2', state='disagreement_unknown', pending_evidence=True, obs_count=2, fence=2),
        )
        d3 = rb.evaluate_recovery_bridge(
            self._premise(phase='unresolved', fence=2),
            self._conv(rev='3', state='reconciled_succeeded', obs_count=2, fence=2),
        )
        self.assertTrue(rb.verify_recovery_bridge_transition(d1, d2))
        self.assertTrue(rb.verify_recovery_bridge_transition(d2, d3))
        self.assertTrue(rb.verify_recovery_bridge_transition(d3, d3))

        # Fence regression rejected
        with self.assertRaisesRegex(ValueError, 'bridge-fence-regression'):
            rb.verify_recovery_bridge_transition(d2, d1)

        # Terminal reversal rejected (settle_succeeded -> settle_failed or await_convergence)
        d_fail = rb.evaluate_recovery_bridge(
            self._premise(fence=2), self._conv(rev='3', state='reconciled_failed', obs_count=2, fence=2),
        )
        with self.assertRaisesRegex(ValueError, 'bridge-terminal-reversal'):
            rb.verify_recovery_bridge_transition(d3, d_fail)
        with self.assertRaisesRegex(ValueError, 'bridge-terminal-reversal'):
            rb.verify_recovery_bridge_transition(d3, d2)

        # Control regression rejected
        d_ctrl = rb.evaluate_recovery_bridge(
            self._premise(control_requested=True, fence=2),
            self._conv(rev='2', state='disagreement_unknown', pending_evidence=True, obs_count=2, fence=2),
        )
        with self.assertRaisesRegex(ValueError, 'bridge-control-regression'):
            rb.verify_recovery_bridge_transition(d_ctrl, d3)

        # Tampered decision digest rejected
        with self.assertRaisesRegex(ValueError, 'bridge-decision-digest-mismatch'):
            rb.verify_recovery_bridge_transition(d1, replace(d2, decision_digest='f' * 64))

        # Forged internally-inconsistent decision (control_enforced=True + settle_succeeded) rejected even with valid digest (P2-3)
        forged_inconsistent = replace(d3, control_enforced=True)
        forged_inconsistent = replace(forged_inconsistent, decision_digest=rb._decision_digest(forged_inconsistent))
        with self.assertRaisesRegex(ValueError, 'bridge-decision-inconsistent'):
            rb.verify_recovery_bridge_transition(d1, forged_inconsistent)

        # Forged invalid convergence_state or bad convergence_ref owner rejected (P2-3)
        forged_state = replace(d3, convergence_state='bogus_state')
        forged_state = replace(forged_state, decision_digest=rb._decision_digest(forged_state))
        with self.assertRaisesRegex(ValueError, 'bridge-convergence-state'):
            rb.verify_recovery_bridge_transition(d1, forged_state)

        forged_owner = replace(d3, convergence_ref=ref('Wrong Owner', 'conv-1', '3'))
        forged_owner = replace(forged_owner, decision_digest=rb._decision_digest(forged_owner))
        with self.assertRaisesRegex(ValueError, 'bridge-convergence-ref'):
            rb.verify_recovery_bridge_transition(d1, forged_owner)

    def test_init_false_and_zero_sqlite_ast_boundary(self):
        prem = self._premise()
        dec = rb.evaluate_recovery_bridge(prem, self._conv(state='pending'))
        for obj in (prem, dec):
            self.assertFalse(obj.authoritative_writer_created)
            self.assertFalse(obj.bp01_mutated)
            self.assertFalse(obj.bp04_mutated)
            self.assertFalse(obj.permission_restored)
            self.assertFalse(obj.cleanup_settled)
            with self.assertRaises((ValueError, TypeError)):
                replace(obj, permission_restored=True)

        src = Path(__file__).resolve().parent.parent / 'recovery_bridge.py'
        tree = ast.parse(src.read_text(encoding='utf-8'))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split('.')[0])
        self.assertNotIn('sqlite3', imported)


if __name__ == '__main__':
    unittest.main()
