"""Unit and end-to-end tests for B18 observation_r36 cross-owner result projection and cut reconnect."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
import unittest

from evidence_trust_r36.test_model import ref
from execution_lifecycle_r36 import execution_store as es

from . import projector as obs
from . import result_projector as rp


def _build_snapshot(
    *,
    scope,
    authority,
    lineage,
    work_order_identity='wo-r1',
    work_order_phase='succeeded',
    runs,
    as_of_sequence=4,
    latest_sequence=4,
    after_sequence=0,
    cut_event_id='ev-cut-4',
    head_event_id='ev-cut-4',
    is_current_cut=True,
):
    unresolved = tuple(node.identity for node in runs if node.phase == 'unresolved')
    cut_ref = ref(es.BP01_OWNER, cut_event_id)
    head_ref = ref(es.BP01_OWNER, head_event_id)
    wo_ref = ref(es.BP01_OWNER, work_order_identity)
    historical = not is_current_cut
    digest = obs.sha256_digest(obs.canonical_json(obs._snapshot_digest_body(
        scope=scope,
        authority=authority,
        lineage=lineage,
        client_application=lineage.client_application,
        work_order_identity=work_order_identity,
        work_order_ref=wo_ref,
        work_order_phase=work_order_phase,
        work_order_cancellation_requested=False,
        root_run_identity='root-1',
        admission_ref=None,
        work_order_grant_ref=None,
        runs=runs,
        unresolved_runs=unresolved,
        protective_intents=(),
        as_of_sequence=as_of_sequence,
        latest_sequence=latest_sequence,
        after_sequence=after_sequence,
        delta_events=(),
        source_head_ref=head_ref,
        cut_event_ref=cut_ref,
        is_current_cut=is_current_cut,
        historical=historical,
    )))
    return obs.ClientObservationSnapshot(
        format=obs.OBSERVATION_FORMAT,
        scope=scope,
        authority=authority,
        lineage=lineage,
        client_application=lineage.client_application,
        work_order_identity=work_order_identity,
        work_order_ref=wo_ref,
        work_order_phase=work_order_phase,
        work_order_cancellation_requested=False,
        root_run_identity='root-1',
        admission_ref=None,
        work_order_grant_ref=None,
        runs=runs,
        unresolved_runs=unresolved,
        protective_intents=(),
        as_of_sequence=as_of_sequence,
        latest_sequence=latest_sequence,
        after_sequence=after_sequence,
        delta_events=(),
        source_head_ref=head_ref,
        cut_event_ref=cut_ref,
        is_current_cut=is_current_cut,
        historical=historical,
        observation_digest=digest,
    )


def _node(run_id, *, parent=None, phase='succeeded', work_order_identity='wo-r1'):
    return obs.ObservedRunNode(
        identity=run_id,
        reference=ref(es.BP01_OWNER, run_id),
        work_order_identity=work_order_identity,
        role='root' if parent is None else 'child',
        parent_identity=parent,
        phase=phase,
        cancellation_requested=False,
        grant_ref=None,
    )


class ResultObservationProjectorTest(unittest.TestCase):
    def setUp(self):
        self.lineage = es.ExecutionLineage(
            ref('Lineage Authority', 'ba-res'),
            ref('Lineage Authority', 'ca-res'),
            ref('Lineage Authority', 'tenant-res'),
            ref('Lineage Authority', 'principal-res'),
        )
        self.other_lineage = es.ExecutionLineage(
            ref('Lineage Authority', 'ba-res'),
            ref('Lineage Authority', 'ca-other'),
            ref('Lineage Authority', 'tenant-other'),
            ref('Lineage Authority', 'principal-other'),
        )
        self.scope = ref('BP01 Execution Scope', 'scope-res-1')
        self.authority = ref(es.BP01_OWNER, 'bp01-exec-res')
        self.result_authority = ref('BP02 Result Authority', 'bp02-result-1')
        self.dh_ref = ref('BP03R2 Data Handling Authority', 'dhd-1')
        self.art_ref = ref('BP02 Artifact Eligibility Authority', 'art-elig-1')
        self.visibility = obs.VisibilityPolicy(
            client_application=self.lineage.client_application,
            lineage=self.lineage,
            exposed_fields=(),
        )
        self.tree_runs = (
            _node('child-1', parent='root-1', phase='succeeded'),
            _node('child-2', parent='root-1', phase='succeeded'),
            _node('grandchild-1', parent='child-1', phase='succeeded'),
            _node('root-1', parent=None, phase='succeeded'),
        )
        self.full_snapshot = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            runs=self.tree_runs,
            as_of_sequence=6,
            latest_sequence=6,
            cut_event_id='ev-cut-6',
            head_event_id='ev-cut-6',
            is_current_cut=True,
        )

    def _seal(
        self,
        *,
        result_identity='res-root',
        run_identity='root-1',
        terminal_phase='succeeded',
        sequence=4,
        cut_event_id='ev-cut-4',
        outcome='allowed',
        redacted_fields=(),
        payload_fields=(('summary', 'ok'), ('secret', 'pii-123')),
        lineage=None,
        scope=None,
        work_order_identity='wo-r1',
        artifact_eligibility_ref=None,
    ):
        return rp.seal_result_record(
            result_identity=result_identity,
            scope=self.scope if scope is None else scope,
            authority=self.result_authority,
            lineage=self.lineage if lineage is None else lineage,
            work_order_identity=work_order_identity,
            run_identity=run_identity,
            terminal_phase=terminal_phase,
            sequence=sequence,
            cut_event_ref=ref(es.BP01_OWNER, cut_event_id),
            data_handling_ref=self.dh_ref,
            data_handling_outcome=outcome,
            artifact_eligibility_ref=self.art_ref if artifact_eligibility_ref is None else artifact_eligibility_ref,
            redacted_fields=redacted_fields,
            payload_fields=payload_fields,
        )

    def test_single_result_observation_allowed_redacted_denied_unresolved(self):
        rec_allowed = self._seal(
            result_identity='res-1',
            outcome='allowed',
            payload_fields=(('z_metric', 42), ('a_summary', 'done')),
        )
        proj = rp.project_result_observation(self.full_snapshot, rec_allowed, visibility=self.visibility)
        self.assertEqual(proj.status, 'allowed')
        self.assertEqual(proj.exposed_payload, (('a_summary', 'done'), ('z_metric', 42)))
        self.assertEqual(proj.redacted_field_names, ())
        self.assertFalse(proj.authoritative_writer_created)
        self.assertFalse(proj.billing_settled)

        rec_redacted = self._seal(
            result_identity='res-2',
            outcome='redacted',
            redacted_fields=('secret',),
            payload_fields=(('summary', 'ok'), ('secret', 'pii-123')),
        )
        proj_red = rp.project_result_observation(self.full_snapshot, rec_redacted, visibility=self.visibility)
        self.assertEqual(proj_red.status, 'redacted')
        self.assertEqual(proj_red.exposed_payload, (('summary', 'ok'),))
        self.assertEqual(proj_red.redacted_field_names, ('secret',))

        for blocked_outcome in ('denied', 'unresolved'):
            rec_blocked = self._seal(
                result_identity=f'res-{blocked_outcome}',
                outcome=blocked_outcome,
                payload_fields=(('summary', 'ok'), ('secret', 'pii-123')),
            )
            proj_blocked = rp.project_result_observation(
                self.full_snapshot, rec_blocked, visibility=self.visibility,
            )
            self.assertEqual(proj_blocked.status, blocked_outcome)
            self.assertEqual(proj_blocked.exposed_payload, ())
            self.assertEqual(proj_blocked.redacted_field_names, ('secret', 'summary'))

    def test_single_result_observation_fail_closed_guards(self):
        # Contradictory redacted/allowed outcomes
        with self.assertRaisesRegex(ValueError, 'result-redacted-fields-empty'):
            self._seal(outcome='redacted', redacted_fields=())
        with self.assertRaisesRegex(ValueError, 'result-allowed-has-redacted-fields'):
            self._seal(outcome='allowed', redacted_fields=('secret',))

        # Cross-lineage / cross-scope / cross-workorder / unknown-run
        with self.assertRaisesRegex(ValueError, 'result-lineage-mismatch'):
            rp.project_result_observation(
                self.full_snapshot,
                self._seal(lineage=self.other_lineage),
                visibility=self.visibility,
            )
        with self.assertRaisesRegex(ValueError, 'result-scope-mismatch'):
            rp.project_result_observation(
                self.full_snapshot,
                self._seal(scope=ref('BP01 Execution Scope', 'other-scope')),
                visibility=self.visibility,
            )
        with self.assertRaisesRegex(ValueError, 'result-work-order-mismatch'):
            rp.project_result_observation(
                self.full_snapshot,
                self._seal(work_order_identity='wo-other'),
                visibility=self.visibility,
            )
        with self.assertRaisesRegex(ValueError, 'result-unknown-run'):
            rp.project_result_observation(
                self.full_snapshot,
                self._seal(run_identity='ghost-run'),
                visibility=self.visibility,
            )

        # Non-terminal run & phase mismatch
        running_snap = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='running',
            runs=(
                _node('child-1', parent='root-1', phase='failed'),
                _node('root-1', parent=None, phase='running'),
            ),
            as_of_sequence=3,
            latest_sequence=3,
            cut_event_id='ev-cut-3',
            head_event_id='ev-cut-3',
        )
        with self.assertRaisesRegex(ValueError, 'result-run-not-terminal'):
            rp.project_result_observation(
                running_snap,
                self._seal(run_identity='root-1', terminal_phase='succeeded', sequence=3),
                visibility=self.visibility,
            )
        with self.assertRaisesRegex(ValueError, 'result-phase-mismatch'):
            rp.project_result_observation(
                running_snap,
                self._seal(run_identity='child-1', terminal_phase='succeeded', sequence=3),
                visibility=self.visibility,
            )

        # Sequence out of range & tampered digest
        with self.assertRaisesRegex(ValueError, 'result-sequence-out-of-range'):
            rp.project_result_observation(
                self.full_snapshot,
                self._seal(sequence=7),
                visibility=self.visibility,
            )
        tampered = replace(self._seal(), result_digest='0' * 64)
        with self.assertRaisesRegex(ValueError, 'result-record-digest-mismatch'):
            rp.project_result_observation(self.full_snapshot, tampered, visibility=self.visibility)

        tampered_snap = replace(self.full_snapshot, observation_digest='0' * 64)
        with self.assertRaisesRegex(ValueError, 'result-snapshot-digest'):
            rp.project_result_observation(tampered_snap, self._seal(), visibility=self.visibility)

    def test_tree_and_subtree_workorder_convergence_matrix(self):
        r_gc = self._seal(result_identity='res-gc', run_identity='grandchild-1', sequence=2)
        r_c1 = self._seal(
            result_identity='res-c1',
            run_identity='child-1',
            sequence=3,
            outcome='redacted',
            redacted_fields=('secret',),
        )
        r_c2 = self._seal(result_identity='res-c2', run_identity='child-2', sequence=4)
        r_root = self._seal(result_identity='res-root', run_identity='root-1', sequence=6)

        # 1. Subtree-only projection (child-1 + grandchild-1) never claims WorkOrder convergence
        subtree_obs = rp.project_tree_result_observation(
            self.full_snapshot,
            (r_gc, r_c1, r_c2, r_root),
            visibility=self.visibility,
            subtree_root_identity='child-1',
        )
        self.assertEqual(subtree_obs.subtree_root_identity, 'child-1')
        self.assertEqual(subtree_obs.subtree_run_identities, ('child-1', 'grandchild-1'))
        self.assertEqual(tuple(r.run_identity for r in subtree_obs.observed_results), ('child-1', 'grandchild-1'))
        self.assertEqual(subtree_obs.redacted_runs, ('child-1',))
        self.assertEqual(subtree_obs.work_order_convergence_status, 'subtree_only')

        # 2. Whole-tree converged with redactions
        tree_red = rp.project_tree_result_observation(
            self.full_snapshot,
            (r_gc, r_c1, r_c2, r_root),
            visibility=self.visibility,
        )
        self.assertEqual(tree_red.work_order_convergence_status, 'converged_with_redactions')
        self.assertEqual(tree_red.redacted_runs, ('child-1',))
        self.assertEqual(tree_red.pending_runs, ())

        # 3. Whole-tree clean converged
        r_c1_clean = self._seal(result_identity='res-c1-ok', run_identity='child-1', sequence=3)
        tree_clean = rp.project_tree_result_observation(
            self.full_snapshot,
            (r_gc, r_c1_clean, r_c2, r_root),
            visibility=self.visibility,
        )
        self.assertEqual(tree_clean.work_order_convergence_status, 'converged')

        # 4. Pending run -> in_progress
        tree_pending = rp.project_tree_result_observation(
            self.full_snapshot,
            (r_gc, r_c1_clean, r_c2),
            visibility=self.visibility,
        )
        self.assertEqual(tree_pending.pending_runs, ('root-1',))
        self.assertEqual(tree_pending.work_order_convergence_status, 'in_progress')

        # 5. Denied run -> blocked_by_denied
        r_c2_denied = self._seal(
            result_identity='res-c2-den', run_identity='child-2', sequence=4, outcome='denied',
        )
        tree_denied = rp.project_tree_result_observation(
            self.full_snapshot,
            (r_gc, r_c1_clean, r_c2_denied, r_root),
            visibility=self.visibility,
        )
        self.assertEqual(tree_denied.denied_runs, ('child-2',))
        self.assertEqual(tree_denied.work_order_convergence_status, 'blocked_by_denied')

        # 6. Unresolved (via data handling outcome, ObservedRunNode.phase, or work_order_phase) -> blocked_by_unresolved
        r_c2_unres = self._seal(
            result_identity='res-c2-unres', run_identity='child-2', sequence=4, outcome='unresolved',
        )
        tree_unres = rp.project_tree_result_observation(
            self.full_snapshot,
            (r_gc, r_c1_clean, r_c2_unres, r_root),
            visibility=self.visibility,
        )
        self.assertEqual(tree_unres.unresolved_runs, ('child-2',))
        self.assertEqual(tree_unres.work_order_convergence_status, 'blocked_by_unresolved')

        snap_node_unres = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='running',
            runs=(
                _node('child-1', parent='root-1', phase='unresolved'),
                _node('root-1', parent=None, phase='running'),
            ),
            as_of_sequence=3,
            latest_sequence=3,
            cut_event_id='ev-cut-3',
            head_event_id='ev-cut-3',
        )
        tree_node_unres = rp.project_tree_result_observation(
            snap_node_unres, (), visibility=self.visibility,
        )
        self.assertEqual(tree_node_unres.unresolved_runs, ('child-1',))
        self.assertEqual(tree_node_unres.work_order_convergence_status, 'blocked_by_unresolved')

        snap_wo_unres = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='unresolved',
            runs=(_node('root-1', parent=None, phase='running'),),
            as_of_sequence=2,
            latest_sequence=2,
            cut_event_id='ev-cut-2',
            head_event_id='ev-cut-2',
        )
        tree_wo_unres = rp.project_tree_result_observation(
            snap_wo_unres, (), visibility=self.visibility,
        )
        self.assertEqual(tree_wo_unres.unresolved_runs, ())
        self.assertEqual(tree_wo_unres.work_order_convergence_status, 'blocked_by_unresolved')

        # 6b. Forged is_current_cut on historical cut & disconnected cycle in snapshot fail closed
        forged_current = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            runs=(_node('root-1', parent=None, phase='succeeded'),),
            as_of_sequence=2,
            latest_sequence=5,
            cut_event_id='ev-cut-2',
            head_event_id='ev-cut-5',
            is_current_cut=True,
        )
        with self.assertRaisesRegex(ValueError, 'result-snapshot-current-cut-mismatch'):
            rp.project_tree_result_observation(forged_current, (), visibility=self.visibility)

        forged_cycle = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            runs=(
                _node('root-1', parent=None, phase='succeeded'),
                _node('loop-a', parent='loop-b', phase='succeeded'),
                _node('loop-b', parent='loop-a', phase='succeeded'),
            ),
            as_of_sequence=3,
            latest_sequence=3,
            cut_event_id='ev-cut-3',
            head_event_id='ev-cut-3',
        )
        with self.assertRaisesRegex(ValueError, 'result-snapshot-disconnected-runs'):
            rp.project_tree_result_observation(forged_cycle, (), visibility=self.visibility)

        # 7. Duplicate run / duplicate result_identity / unknown subtree root
        with self.assertRaisesRegex(ValueError, 'result-duplicate-run'):
            rp.project_tree_result_observation(
                self.full_snapshot,
                (r_gc, self._seal(result_identity='res-gc-dup', run_identity='grandchild-1', sequence=2)),
                visibility=self.visibility,
            )
        with self.assertRaisesRegex(ValueError, 'result-duplicate-identity'):
            rp.project_tree_result_observation(
                self.full_snapshot,
                (r_gc, self._seal(result_identity='res-gc', run_identity='child-2', sequence=4)),
                visibility=self.visibility,
            )
        with self.assertRaisesRegex(ValueError, 'result-subtree-root-unknown'):
            rp.project_tree_result_observation(
                self.full_snapshot,
                (r_gc,),
                visibility=self.visibility,
                subtree_root_identity='missing-node',
            )

    def test_result_cut_reconnect_incremental_gap_reset_and_tamper(self):
        snap_cut_3 = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='running',
            runs=(
                _node('child-1', parent='root-1', phase='succeeded'),
                _node('child-2', parent='root-1', phase='running'),
                _node('grandchild-1', parent='child-1', phase='succeeded'),
                _node('root-1', parent=None, phase='running'),
            ),
            as_of_sequence=3,
            latest_sequence=6,
            after_sequence=0,
            cut_event_id='ev-cut-3',
            head_event_id='ev-cut-6',
            is_current_cut=False,
        )
        r_gc = self._seal(result_identity='res-gc', run_identity='grandchild-1', sequence=2, cut_event_id='ev-cut-2')
        r_c1 = self._seal(result_identity='res-c1', run_identity='child-1', sequence=3, cut_event_id='ev-cut-3')

        res1 = rp.resolve_result_cut_reconnect(
            snap_cut_3, (r_gc, r_c1), visibility=self.visibility, prior_checkpoint=None,
        )
        self.assertEqual(res1.resumed_from_sequence, 0)
        self.assertEqual(res1.as_of_sequence, 3)
        self.assertFalse(res1.is_current_cut)
        self.assertTrue(res1.historical)
        self.assertEqual(tuple(r.run_identity for r in res1.delta_results), ('grandchild-1', 'child-1'))

        # Late-arriving cross-owner result at sequence <= prior_checkpoint.as_of_sequence MUST appear in delta_results
        res1_pending = rp.resolve_result_cut_reconnect(
            snap_cut_3, (r_gc,), visibility=self.visibility, prior_checkpoint=None,
        )
        self.assertEqual(res1_pending.tree_result.pending_runs, ('child-1', 'child-2', 'root-1'))
        self.assertEqual(tuple(r.run_identity for r in res1_pending.delta_results), ('grandchild-1',))

        res1_late = rp.resolve_result_cut_reconnect(
            snap_cut_3, (r_gc, r_c1), visibility=self.visibility, prior_checkpoint=res1_pending.checkpoint,
        )
        self.assertEqual(res1_late.resumed_from_sequence, 3)
        self.assertEqual(tuple(r.run_identity for r in res1_late.delta_results), ('child-1',))

        # Idempotent reconnect at exact same cut -> empty delta
        res1_same = rp.resolve_result_cut_reconnect(
            snap_cut_3, (r_gc, r_c1), visibility=self.visibility, prior_checkpoint=res1_late.checkpoint,
        )
        self.assertEqual(res1_same.delta_results, ())
        self.assertEqual(res1_same.resumed_from_sequence, 3)

        # Advance to current cut 6 with after_sequence=3 -> only new results (seq 4, 6) in delta
        snap_cut_6 = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='succeeded',
            runs=self.tree_runs,
            as_of_sequence=6,
            latest_sequence=6,
            after_sequence=3,
            cut_event_id='ev-cut-6',
            head_event_id='ev-cut-6',
            is_current_cut=True,
        )
        r_c2 = self._seal(result_identity='res-c2', run_identity='child-2', sequence=4, cut_event_id='ev-cut-4')
        r_root = self._seal(result_identity='res-root', run_identity='root-1', sequence=6, cut_event_id='ev-cut-6')
        res2 = rp.resolve_result_cut_reconnect(
            snap_cut_6, (r_gc, r_c1, r_c2, r_root), visibility=self.visibility, prior_checkpoint=res1.checkpoint,
        )
        self.assertEqual(res2.resumed_from_sequence, 3)
        self.assertTrue(res2.is_current_cut)
        self.assertFalse(res2.historical)
        self.assertEqual(tuple(r.run_identity for r in res2.delta_results), ('child-2', 'root-1'))
        self.assertEqual(res2.tree_result.work_order_convergence_status, 'converged')

        # Gap detected (after_sequence > prior_checkpoint.as_of_sequence)
        snap_gap = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='succeeded',
            runs=self.tree_runs,
            as_of_sequence=6,
            latest_sequence=6,
            after_sequence=4,
            cut_event_id='ev-cut-6',
            head_event_id='ev-cut-6',
            is_current_cut=True,
        )
        with self.assertRaisesRegex(ValueError, 'result-cut-gap-detected'):
            rp.resolve_result_cut_reconnect(
                snap_gap, (r_gc, r_c1, r_c2, r_root), visibility=self.visibility, prior_checkpoint=res1.checkpoint,
            )

        # Reset detected: sequence regression
        with self.assertRaisesRegex(ValueError, 'result-cut-reset-detected'):
            rp.resolve_result_cut_reconnect(
                snap_cut_3, (r_gc, r_c1), visibility=self.visibility, prior_checkpoint=res2.checkpoint,
            )

        # Reset detected: same sequence, diverged cut_event_ref
        snap_cut_3_forked = _build_snapshot(
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            work_order_phase='running',
            runs=snap_cut_3.runs,
            as_of_sequence=3,
            latest_sequence=6,
            after_sequence=0,
            cut_event_id='ev-cut-3-FORK',
            head_event_id='ev-cut-6',
            is_current_cut=False,
        )
        with self.assertRaisesRegex(ValueError, 'result-cut-reset-detected'):
            rp.resolve_result_cut_reconnect(
                snap_cut_3_forked, (r_gc, r_c1), visibility=self.visibility, prior_checkpoint=res1.checkpoint,
            )

        # Reset detected: historical result mutated
        r_c1_mutated = self._seal(
            result_identity='res-c1',
            run_identity='child-1',
            sequence=3,
            cut_event_id='ev-cut-3',
            payload_fields=(('summary', 'REWRITTEN'),),
        )
        with self.assertRaisesRegex(ValueError, 'result-cut-reset-detected'):
            rp.resolve_result_cut_reconnect(
                snap_cut_6,
                (r_gc, r_c1_mutated, r_c2, r_root),
                visibility=self.visibility,
                prior_checkpoint=res1.checkpoint,
            )

        # Digest mismatch on tampered checkpoint
        tampered_cp = replace(res1.checkpoint, checkpoint_digest='f' * 64)
        with self.assertRaisesRegex(ValueError, 'result-cut-digest-mismatch'):
            rp.resolve_result_cut_reconnect(
                snap_cut_6, (r_gc, r_c1, r_c2, r_root), visibility=self.visibility, prior_checkpoint=tampered_cp,
            )

        # Scope mismatch when reusing root checkpoint for subtree
        with self.assertRaisesRegex(ValueError, 'result-cut-scope-mismatch'):
            rp.resolve_result_cut_reconnect(
                snap_cut_6,
                (r_gc, r_c1, r_c2, r_root),
                visibility=self.visibility,
                prior_checkpoint=res1.checkpoint,
                subtree_root_identity='child-1',
            )

    def test_negative_maturity_init_false_and_zero_writer_ast_boundary(self):
        rec = self._seal()
        proj = rp.project_result_observation(self.full_snapshot, rec, visibility=self.visibility)
        res = rp.resolve_result_cut_reconnect(self.full_snapshot, (rec,), visibility=self.visibility)

        for obj in (rec, proj, res.tree_result, res.checkpoint, res):
            self.assertFalse(obj.authoritative_writer_created)
            self.assertFalse(obj.execution_mutated)
            self.assertFalse(obj.cleanup_settled)
            self.assertFalse(obj.billing_settled)
            self.assertFalse(obj.operation_authorization_created)
            with self.assertRaises((ValueError, TypeError)):
                replace(obj, authoritative_writer_created=True)

        # AST guard: zero sqlite3 imports and zero data_handling_r36 imports (no circular dep)
        src_path = Path(__file__).resolve().parent / 'result_projector.py'
        tree = ast.parse(src_path.read_text(encoding='utf-8'))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split('.')[0])
        self.assertNotIn('sqlite3', imported)
        self.assertNotIn('data_handling_r36', imported)


if __name__ == '__main__':
    unittest.main()
