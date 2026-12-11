"""Tests for B04 execution_lifecycle_r36 continuation, result consumption, revocation/fencing, and recovery replay."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
import unittest

from evidence_trust_r36.test_model import ref

from . import continuation_bridge as cb
from . import execution_store as es


class ContinuationBridgeTest(unittest.TestCase):
    def setUp(self):
        self.lineage = es.ExecutionLineage(
            ref(es.LINEAGE_OWNER, 'ba-b04'),
            ref(es.LINEAGE_OWNER, 'ca-b04'),
            ref(es.LINEAGE_OWNER, 'tenant-b04'),
            ref(es.LINEAGE_OWNER, 'principal-b04'),
        )
        self.other_lineage = es.ExecutionLineage(
            ref(es.LINEAGE_OWNER, 'ba-b04'),
            ref(es.LINEAGE_OWNER, 'ca-other'),
            ref(es.LINEAGE_OWNER, 'tenant-other'),
            ref(es.LINEAGE_OWNER, 'principal-other'),
        )
        self.grant = ref('BP03 Capability Grant Authority', 'grant-1')
        self.adm = ref('BP03 Admission Authority', 'adm-1')
        self.auth = ref(es.BP03_POLICY_OWNER, 'auth-1')
        self.payload_ok = 'sha256:' + 'a' * 64
        self.payload_parent = 'sha256:' + 'b' * 64

    def _run(self, rid, *, role='child', parent='root-1', phase='succeeded', cancel=False, lineage=None):
        return es.AgentRunState(
            reference=ref(es.BP01_OWNER, rid),
            identity=rid,
            work_order_identity='wo-1',
            role=role,
            parent_identity=None if role == 'root' else parent,
            phase=phase,
            lineage=self.lineage if lineage is None else lineage,
            grant=self.grant,
            cancellation_requested=cancel,
        )

    def _receipt(self, ev_id, wo_phase, runs):
        wo = es.WorkOrderState(
            reference=ref(es.BP01_OWNER, 'wo-1'),
            identity='wo-1',
            phase=wo_phase,
            root_run_identity='root-1',
            lineage=self.lineage,
            admission=self.adm,
            grant=self.grant,
            cancellation_requested=False,
        )
        return es.ExecutionReceipt(
            reference=ref(es.BP01_OWNER, ev_id),
            kind='execution-step',
            command=object(),
            authorization=self.auth,
            work_order=wo,
            target_run=runs[0] if runs else None,
            affected_runs=tuple(runs),
            publication=b'{}',
            historical=False,
        )

    def test_result_consumption_continuation_and_parent_own_result(self):
        parent_running = self._run('root-1', role='root', phase='running')
        c1 = self._run('child-1', phase='succeeded')
        c2 = self._run('child-2', phase='succeeded')

        env1 = cb.seal_result_envelope(
            result_identity='res-c1',
            work_order_identity='wo-1',
            run_identity='child-1',
            parent_identity='root-1',
            terminal_phase='succeeded',
            payload_digest=self.payload_ok,
            data_handling_outcome='allowed',
            lineage=self.lineage,
        )
        env2 = cb.seal_result_envelope(
            result_identity='res-c2',
            work_order_identity='wo-1',
            run_identity='child-2',
            parent_identity='root-1',
            terminal_phase='succeeded',
            payload_digest=self.payload_ok,
            data_handling_outcome='redacted',
            lineage=self.lineage,
        )
        cons1 = cb.consume_run_result(c1, env1, expected_parent_identity='root-1')
        cons2 = cb.consume_run_result(c2, env2, expected_parent_identity='root-1')
        self.assertTrue(cons1.consumable and cons2.consumable)

        # Denied & unresolved consumption fail closed (consumable=False)
        env_den = cb.seal_result_envelope(
            result_identity='res-den', work_order_identity='wo-1', run_identity='child-2',
            parent_identity='root-1', terminal_phase='succeeded', payload_digest=self.payload_ok,
            data_handling_outcome='denied', lineage=self.lineage,
        )
        cons_den = cb.consume_run_result(c2, env_den)
        self.assertFalse(cons_den.consumable)
        self.assertEqual(cons_den.consumption_status, 'blocked_by_denied')

        env_unres = cb.seal_result_envelope(
            result_identity='res-unres', work_order_identity='wo-1', run_identity='child-2',
            parent_identity='root-1', terminal_phase='succeeded', payload_digest=self.payload_ok,
            data_handling_outcome='unresolved', lineage=self.lineage,
        )
        cons_unres = cb.consume_run_result(c2, env_unres)
        self.assertFalse(cons_unres.consumable)
        self.assertEqual(cons_unres.consumption_status, 'blocked_by_unresolved')

        # P2-1: Forged unknown data_handling_outcome & tampered envelope digest fail closed
        forged_env = replace(env1, data_handling_outcome='quarantined')
        forged_env = replace(forged_env, envelope_digest=cb._envelope_digest(forged_env))
        with self.assertRaisesRegex(ValueError, 'b04-data-handling-outcome'):
            cb.consume_run_result(c1, forged_env)
        with self.assertRaisesRegex(ValueError, 'b04-envelope-digest-mismatch'):
            cb.consume_run_result(c1, replace(env1, envelope_digest='sha256:' + '0' * 64))

        # Non-terminal run rejected
        with self.assertRaisesRegex(ValueError, 'b04-run-not-terminal'):
            cb.consume_run_result(parent_running, env1)

        # Continuation: await_children -> resume_parent -> build_parent_own_result
        dec_await = cb.evaluate_parent_continuation(parent_running, (c1, c2), (cons1,))
        self.assertEqual(dec_await.continuation_action, 'await_children')
        self.assertEqual(dec_await.pending_children, ('child-2',))

        dec_resume = cb.evaluate_parent_continuation(parent_running, (c1, c2), (cons1, cons2))
        self.assertEqual(dec_resume.continuation_action, 'resume_parent')

        parent_done = self._run('root-1', role='root', phase='succeeded')
        own = cb.build_parent_own_result(
            parent_done,
            dec_resume,
            result_identity='res-root',
            payload_digest=self.payload_parent,
            data_handling_outcome='allowed',
        )
        self.assertEqual(own.parent_identity, 'root-1')
        self.assertEqual(len(own.consumed_child_digests), 2)

        # Parent own result blocked if continuation did not resume or handling is denied
        with self.assertRaisesRegex(ValueError, 'b04-parent-continuation-not-resumed'):
            cb.build_parent_own_result(
                parent_done, dec_await, result_identity='res-root',
                payload_digest=self.payload_parent, data_handling_outcome='allowed',
            )
        with self.assertRaisesRegex(ValueError, 'b04-parent-own-result-blocked'):
            cb.build_parent_own_result(
                parent_done, dec_resume, result_identity='res-root',
                payload_digest=self.payload_parent, data_handling_outcome='denied',
            )

        # Terminal child gating: fail_fast vs collect_all, plus denied/unresolved/cancelled precedence
        c2_fail = self._run('child-2', phase='failed')
        c3_run = self._run('child-3', phase='running')
        env2_fail = cb.seal_result_envelope(
            result_identity='res-c2f', work_order_identity='wo-1', run_identity='child-2',
            parent_identity='root-1', terminal_phase='failed', payload_digest=self.payload_ok,
            data_handling_outcome='allowed', lineage=self.lineage,
        )
        cons2_fail = cb.consume_run_result(c2_fail, env2_fail)
        dec_ff = cb.evaluate_parent_continuation(
            parent_running, (c1, c2_fail, c3_run), (cons1, cons2_fail), child_failure_policy='fail_fast',
        )
        self.assertEqual(dec_ff.continuation_action, 'fail_parent_from_child_terminal')

        dec_ca = cb.evaluate_parent_continuation(
            parent_running, (c1, c2_fail, c3_run), (cons1, cons2_fail), child_failure_policy='collect_all',
        )
        self.assertEqual(dec_ca.continuation_action, 'await_children')

        dec_prop = cb.evaluate_parent_continuation(
            parent_running, (c1, c2_fail), (cons1, cons2_fail), child_failure_policy='collect_all',
        )
        self.assertEqual(dec_prop.continuation_action, 'propagate_child_terminal')

        dec_den = cb.evaluate_parent_continuation(parent_running, (c1, c2), (cons1, cons_den))
        self.assertEqual(dec_den.continuation_action, 'block_denied')

        c3_unres = self._run('child-3', phase='unresolved')
        dec_unres = cb.evaluate_parent_continuation(parent_running, (c1, c3_unres), (cons1,))
        self.assertEqual(dec_unres.continuation_action, 'block_unresolved')

        # P2-2 & P3-3: halt_cancelled, unresolved parent, terminal parent rejection, non-terminal consumed result rejection
        parent_cancel = self._run('root-1', role='root', phase='running', cancel=True)
        self.assertEqual(
            cb.evaluate_parent_continuation(parent_cancel, (c1, c2), (cons1, cons2)).continuation_action,
            'halt_cancelled',
        )
        parent_unres = self._run('root-1', role='root', phase='unresolved')
        self.assertEqual(
            cb.evaluate_parent_continuation(parent_unres, (c1,), (cons1,)).continuation_action,
            'block_unresolved',
        )
        with self.assertRaisesRegex(ValueError, 'b04-parent-already-terminal'):
            cb.evaluate_parent_continuation(parent_done, (c1,), (cons1,))

        forged_cons = replace(cons1, run_identity='child-3', terminal_phase='running')
        forged_cons = replace(forged_cons, consumption_digest=cb._consumed_digest(forged_cons))
        with self.assertRaisesRegex(ValueError, 'b04-consumed-non-terminal'):
            cb.evaluate_parent_continuation(parent_running, (c3_run,), (forged_cons,))

    def test_revocation_suspension_and_b15_resource_fencing(self):
        parent = self._run('root-1', role='root', phase='running')
        d_susp = cb.evaluate_parent_revocation_suspension(
            parent,
            cb.RevocationSuspensionPremise(
                work_order_identity='wo-1', parent_identity='root-1',
                grant_revoked=False, admission_revoked=False,
                suspend_requested=True, cancel_requested=False,
                fence_epoch=1, lineage=self.lineage,
            ),
        )
        self.assertEqual(d_susp.control_action, 'hold_suspended')
        self.assertTrue(d_susp.resume_allowed)

        d_rev = cb.evaluate_parent_revocation_suspension(
            parent,
            cb.RevocationSuspensionPremise(
                work_order_identity='wo-1', parent_identity='root-1',
                grant_revoked=True, admission_revoked=False,
                suspend_requested=True, cancel_requested=False,
                fence_epoch=2, lineage=self.lineage,
            ),
        )
        self.assertEqual(d_rev.control_action, 'force_cancel_irreversible')
        self.assertFalse(d_rev.resume_allowed)

        # P2-3 & P3-3: continue_active, admission_revoked, and terminal/unresolved parent rejected
        d_active = cb.evaluate_parent_revocation_suspension(
            parent,
            cb.RevocationSuspensionPremise(
                work_order_identity='wo-1', parent_identity='root-1',
                grant_revoked=False, admission_revoked=False,
                suspend_requested=False, cancel_requested=False,
                fence_epoch=1, lineage=self.lineage,
            ),
        )
        self.assertEqual(d_active.control_action, 'continue_active')
        self.assertTrue(d_active.resume_allowed)

        d_adm_rev = cb.evaluate_parent_revocation_suspension(
            parent,
            cb.RevocationSuspensionPremise(
                work_order_identity='wo-1', parent_identity='root-1',
                grant_revoked=False, admission_revoked=True,
                suspend_requested=False, cancel_requested=False,
                fence_epoch=2, lineage=self.lineage,
            ),
        )
        self.assertEqual(d_adm_rev.control_action, 'force_cancel_irreversible')
        self.assertFalse(d_adm_rev.resume_allowed)

        for bad_phase in ('succeeded', 'failed', 'unresolved'):
            with self.assertRaisesRegex(ValueError, 'b04-parent-not-controllable'):
                cb.evaluate_parent_revocation_suspension(
                    self._run('root-1', role='root', phase=bad_phase),
                    cb.RevocationSuspensionPremise(
                        work_order_identity='wo-1', parent_identity='root-1',
                        grant_revoked=False, admission_revoked=False,
                        suspend_requested=False, cancel_requested=False,
                        fence_epoch=1, lineage=self.lineage,
                    ),
                )

        ev_clean = cb.seal_b15_fence_evidence(
            resource_key_ref=ref('BP04 Resource Authority', 'rk-1'),
            fence_token=3, cleanup_state='confirmed_clean', has_unknown_effects=False, lineage=self.lineage,
        )
        ev_unknown = cb.seal_b15_fence_evidence(
            resource_key_ref=ref('BP04 Resource Authority', 'rk-2'),
            fence_token=4, cleanup_state='unknown', has_unknown_effects=True, lineage=self.lineage,
        )
        f_ok = cb.verify_parent_resource_fencing(parent, (ev_clean,))
        self.assertEqual(f_ok.fencing_status, 'fenced_and_clean')
        self.assertTrue(f_ok.reuse_and_settle_allowed)

        f_blk = cb.verify_parent_resource_fencing(parent, (ev_clean, ev_unknown))
        self.assertEqual(f_blk.fencing_status, 'blocked_by_unfenced_or_unknown')
        self.assertFalse(f_blk.reuse_and_settle_allowed)
        self.assertEqual(f_blk.blocking_resource_keys, ('rk-2',))

        with self.assertRaisesRegex(ValueError, 'b04-fence-lineage-mismatch'):
            cb.verify_parent_resource_fencing(
                parent,
                (cb.seal_b15_fence_evidence(
                    resource_key_ref=ref('BP04 Resource Authority', 'rk-x'),
                    fence_token=1, cleanup_state='confirmed_clean',
                    has_unknown_effects=False, lineage=self.other_lineage,
                ),),
            )

        # P2-4: Forged fence_token=0 or non-bool has_unknown_effects fail closed even with valid digest
        forged_token = replace(ev_clean, fence_token=0)
        forged_token = replace(forged_token, evidence_digest=cb._fence_evidence_digest(forged_token))
        with self.assertRaisesRegex(ValueError, 'b04-fence-token'):
            cb.verify_parent_resource_fencing(parent, (forged_token,))

        forged_flag = replace(ev_clean, has_unknown_effects=None)
        forged_flag = replace(forged_flag, evidence_digest=cb._fence_evidence_digest(forged_flag))
        with self.assertRaisesRegex(ValueError, 'b04-fence-unknown-flag'):
            cb.verify_parent_resource_fencing(parent, (forged_flag,))

    def test_execution_recovery_checkpoint_replay_and_init_false(self):
        r1 = self._receipt('ev-1', 'running', (self._run('root-1', role='root', phase='running'),))
        r2 = self._receipt('ev-2', 'running', (self._run('child-1', phase='succeeded'),))
        r3 = self._receipt('ev-3', 'succeeded', (self._run('root-1', role='root', phase='succeeded'),))

        cp2 = cb.build_execution_recovery_checkpoint((r1, r2), work_order_identity='wo-1', lineage=self.lineage)
        self.assertEqual(cp2.as_of_sequence, 2)

        replay = cb.verify_execution_recovery_replay(cp2, (r1, r2, r3))
        self.assertEqual(replay.resumed_from_sequence, 2)
        self.assertEqual(replay.latest_sequence, 3)
        self.assertEqual(len(replay.delta_receipts), 1)
        self.assertEqual(replay.delta_receipts[0].reference.identity, 'ev-3')

        with self.assertRaisesRegex(ValueError, 'recovery-history-truncated'):
            cb.verify_execution_recovery_replay(cp2, (r1,))
        r2_fork = self._receipt('ev-2-FORK', 'running', (self._run('child-1', phase='failed'),))
        with self.assertRaisesRegex(ValueError, 'recovery-prefix-diverged'):
            cb.verify_execution_recovery_replay(cp2, (r1, r2_fork, r3))
        with self.assertRaisesRegex(ValueError, 'recovery-checkpoint-digest-mismatch'):
            cb.verify_execution_recovery_replay(replace(cp2, checkpoint_digest='sha256:' + '0' * 64), (r1, r2))

        for obj in (cp2, replay):
            self.assertFalse(obj.authoritative_writer_created)
            self.assertFalse(obj.execution_mutated)
            with self.assertRaises((ValueError, TypeError)):
                replace(obj, execution_mutated=True)

        # AST guard: zero sqlite3 imports
        src = Path(__file__).resolve().parent / 'continuation_bridge.py'
        tree = ast.parse(src.read_text(encoding='utf-8'))
        imported = {
            alias.name.split('.')[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        } | {
            node.module.split('.')[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        }
        self.assertNotIn('sqlite3', imported)


if __name__ == '__main__':
    unittest.main()
