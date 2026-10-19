"""Actual root-result/current-source propagation through original native WorkOrder close."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_workorder_result as v

old_alias, paths = sys.modules.get('validate_result_consumption'), list(sys.path)
try:
    sys.modules['validate_result_consumption'] = v.p
    relative = 'spec/contract/candidates/execution_result_consumption_v1/tests/test_result_consumption.py'
    base = v.launcher.load('_ct78_source_fixture', v.launcher.REPO / relative, v.launcher.pins.FILES[relative])
finally:
    sys.path[:] = paths
    if old_alias is None: sys.modules.pop('validate_result_consumption', None)
    else: sys.modules['validate_result_consumption'] = old_alias


class Fixture(base.Fixture):
    def __init__(self):
        super().__init__()
        self.inputs = v.contract_inputs()
        self.model = v.Model(self.config, self.admission, self.b.config, self.inputs)
        self.b.body['invocation'] = self.model.invocation()

    def close_root(self, overrides=None):
        envelope, witness = self.close(overrides)
        result = self.model.apply(envelope, witness)
        assert result['native']['path'] == 'A'
        return result

    def workorder_close(self, overrides=None, identity=None):
        witness = self.model.workorder_witness()
        request = self.request('wo.close', identity=identity)
        envelope = base.ef.oracle(request, overrides)
        envelope['proofs'] = [v.workorder_results_proof(request, witness) if x['role'] == 'results' else x for x in envelope['proofs']]
        envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]
        base.ef.seal_decision(envelope)
        return envelope, witness

    def closed_ready(self):
        self.ready()
        self.close_root()
        self.observe(self.source_command())
        return self


class PropagationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Fixture().closed_ready()

    def setUp(self):
        self.f = self.base.fork()

    def test_positive_native_workorder_close(self):
        f = self.f
        envelope, witness = f.workorder_close()
        before = f.model.execution()
        root_ref = before['current']['run:root']
        self.assertEqual(witness['tree_cut'], [root_ref])
        self.assertEqual(witness['result'], before['runs']['root']['result'])
        self.assertEqual(v.p.result_reference(witness['root_result_witness']), witness['result'])
        command = f.model._source._resolve(witness['current_command'])
        self.assertEqual(command['decision'], witness['current_consumption'])
        self.assertEqual(f.model._source._resolve(command['decision'])['outcome'], 'conformant')
        result = f.model.apply_workorder(envelope, witness)
        after = f.model.execution()
        self.assertEqual(result['native']['path'], 'A')
        self.assertEqual(len(result['native']['successors']), 1)
        self.assertEqual((after['workorder']['phase'], after['workorder']['outcome']), ('closed', 'succeeded'))
        self.assertEqual(after['runs'], before['runs'])
        self.assertEqual(after['current']['run:root'], root_ref)
        self.assertEqual(len(after['publications']), len(before['publications']) + 1)
        self.assertFalse(any(result['grants'].values()))
        self.assertFalse(result['native']['operation_authorized'])

    def test_fresh_consume_after_root_close_required(self):
        f = Fixture().ready()
        before_consume = f.model._source._history[-1]
        f.close_root()
        before = f.model.execution()
        with self.assertRaises(v.Rejection): f.model.workorder_witness()
        self.assertTrue(f.model.observe(before_consume)['historical_replay'])
        with self.assertRaises(v.Rejection): f.model.workorder_witness()
        self.assertEqual(f.model.execution(), before)
        f.observe(f.source_command())
        self.assertEqual(f.model.workorder_witness()['result'], before['runs']['root']['result'])

    def test_late_conflict_survives_workorder_refusal(self):
        f = self.f
        envelope, witness = f.workorder_close()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'ct78-late-conflict'))
        f.observe(f.source_command())
        before = f.model.execution()
        with self.assertRaises(v.Rejection): f.model.apply_workorder(envelope, witness)
        self.assertEqual(f.model.execution(), before)
        self.assertEqual(len(f.model._source._observations[v.c.key(f.b.operation)]), 2)
        restored = v.Model(f.config, f.admission, f.b.config, f.inputs, f.model.history())
        self.assertEqual(restored.snapshot(), f.model.snapshot())
        with self.assertRaises(v.Rejection): restored.workorder_witness()

    def refused(self, envelope, witness, code=None, entry='workorder'):
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection) as caught:
            if entry == 'workorder': self.f.model.apply_workorder(envelope, witness)
            else: self.f.model.apply(envelope, witness)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.f.model.snapshot(), before)

    def test_witness_all_fields_are_exact(self):
        envelope, witness = self.f.workorder_close()
        for field in witness:
            with self.subTest(field=field):
                bad = copy.deepcopy(witness)
                bad[field] = None
                self.refused(envelope, bad, 'workorder-witness-binding')

    def test_whole_results_proof_is_exact(self):
        envelope, witness = self.f.workorder_close()
        bad = copy.deepcopy(envelope)
        bad['proofs'] = base.ef.oracle(envelope['request'])['proofs']
        self.refused(bad, witness, 'workorder-results-proof-binding')
        bad = copy.deepcopy(envelope)
        bad['proofs'] = [v.p.results_proof(envelope['request'], witness['root_result_witness']) if x['role'] == 'results' else x for x in bad['proofs']]
        self.refused(bad, witness, 'workorder-results-proof-binding')
        for field, value in [('current', False), ('status', 'unresolved'), ('issuer', 'BP03')]:
            with self.subTest(field=field):
                bad = copy.deepcopy(envelope)
                next(x for x in bad['proofs'] if x['role'] == 'results')[field] = value
                self.refused(bad, witness, 'workorder-results-proof-binding')

    def test_original_result_cannot_be_relabelled(self):
        envelope, witness = self.f.workorder_close()
        bad = copy.deepcopy(witness)
        bad['result'] = dict(self.f.output['subject'], kind='result')
        self.refused(envelope, bad, 'workorder-witness-binding')
        bad = copy.deepcopy(witness)
        bad['root_result_witness']['content']['content_length'] += 1
        self.refused(envelope, bad, 'workorder-witness-binding')

    def test_wrong_execution_target_actor_and_lineage(self):
        envelope, witness = self.f.workorder_close()
        fields = [('workorder', 'other-work'), ('run', 'other-root'), ('peer', 'another-run'),
                  ('actor', 'other-actor'), ('lineage', ['a', 'b', 'c', 'd'])]
        for field, value in fields:
            with self.subTest(field=field):
                bad = copy.deepcopy(envelope)
                bad['request'][field] = value
                self.refused(bad, witness)

    def test_independent_predicates_still_block(self):
        for role, status in [('handling', 'unresolved'), ('handling', 'not-satisfied'),
                             ('source_cuts', 'unresolved'), ('effects', 'unresolved'),
                             ('effects', 'not-satisfied'), ('cleanup', 'unresolved'),
                             ('cleanup', 'not-satisfied'), ('criteria', 'unresolved'),
                             ('criteria', 'not-satisfied'), ('failure', 'unresolved'),
                             ('failure', 'satisfied')]:
            with self.subTest(role=role, status=status):
                f = self.base.fork()
                envelope, witness = f.workorder_close({role: status})
                before = f.model.execution()
                source = copy.deepcopy(f.model._source._view())
                result = f.model.apply_workorder(envelope, witness)['native']
                self.assertEqual(result['path'], 'B')
                self.assertEqual(result['successors'], [])
                self.assertEqual(f.model.execution(), before)
                self.assertEqual(f.model._source._view(), source)

    def test_failed_root_outcome_is_propagated(self):
        f = Fixture().ready()
        f.close_root({'failure': 'satisfied', 'criteria': 'unresolved'})
        f.observe(f.source_command())
        envelope, witness = f.workorder_close({'criteria': 'unresolved'})
        before = f.model.execution()
        self.assertEqual(witness['outcome'], 'failed')
        self.assertEqual(f.model.apply_workorder(envelope, witness)['native']['path'], 'A')
        self.assertEqual(f.model.execution()['workorder']['outcome'], 'failed')
        self.assertEqual(f.model.execution()['runs'], before['runs'])

    def test_cancelled_root_outcome_is_propagated(self):
        f = Fixture().ready()
        f.step('run.record-drain', data={'reason': 'cancel', 'mode': 'control', 'cancellation_source': None})
        f.close_root({'criteria': 'unresolved'})
        f.observe(f.source_command())
        envelope, witness = f.workorder_close({'criteria': 'unresolved'})
        before = f.model.execution()
        self.assertEqual(witness['outcome'], 'cancelled')
        self.assertEqual(f.model.apply_workorder(envelope, witness)['native']['path'], 'A')
        self.assertEqual(f.model.execution()['workorder']['outcome'], 'cancelled')
        self.assertEqual(f.model.execution()['runs'], before['runs'])

    def test_native_expected_whole_current_cut_is_required(self):
        for cut in (self.f.model._initial, [self.f.model.execution()['current']['workorder:work']]):
            with self.subTest(cut=cut):
                f = self.base.fork()
                envelope, witness = f.workorder_close()
                request = envelope['request']
                request['expected'] = copy.deepcopy(cut)
                # Issue a genuinely matching proof/decision for the stale request;
                # this must reach native expected-current denial, not hash refusal.
                envelope = base.ef.oracle(request)
                envelope['proofs'] = [v.workorder_results_proof(request, witness) if x['role'] == 'results' else x for x in envelope['proofs']]
                envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]
                base.ef.seal_decision(envelope)
                before = f.model.execution()
                result = f.model.apply_workorder(envelope, witness)['native']
                self.assertEqual((result['path'], result['code']), ('B', 'expected-current'))
                self.assertEqual(f.model.execution(), before)

    def test_new_positive_completion_is_not_old_result(self):
        # No redundant post-root consume before the deliberately newer decision.
        f = Fixture().ready()
        f.close_root()
        before = f.model.execution()
        original_completion = f.b.completion
        f.observe(f.source_command('decide'))
        self.assertNotEqual(f.b.completion, original_completion)
        self.assertEqual(f.model._source._resolve(f.b.completion)['outcome'], 'completed')
        with self.assertRaises(v.Rejection) as caught: f.model.workorder_witness()
        self.assertEqual(caught.exception.code, 'current-consume-required')
        f.observe(f.source_command())
        current = f.model._source._resolve(f.model._source._head)
        self.assertEqual(f.model._source._resolve(current['decision'])['outcome'], 'conformant')
        with self.assertRaises(v.Rejection) as caught: f.model.workorder_witness()
        self.assertEqual(caught.exception.code, 'root-source-current')
        envelope = base.ef.oracle(f.request('wo.close'))
        with self.assertRaises(v.Rejection) as caught: f.model.apply_workorder(envelope, {})
        self.assertEqual(caught.exception.code, 'root-source-current')
        self.assertEqual(f.model.execution(), before)

    def test_inherited_expanded_state_capacity_refuses_atomically(self):
        f = self.f
        old_positive = copy.deepcopy(f.model._source._history[-1])
        f.observe(f.source_command('decide'))
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection) as caught: f.observe(f.source_command())
        self.assertEqual(caught.exception.code, 'composite-structure-limit')
        self.assertEqual(f.model.snapshot(), before)
        self.assertTrue(f.model.observe(old_positive)['historical_replay'])
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection): f.model.workorder_witness()

    def test_negative_and_unknown_current_inputs_are_retained(self):
        for status in ('refuse', 'unknown'):
            with self.subTest(status=status):
                f = self.base.fork()
                envelope, witness = f.workorder_close()
                f.observe(f.source_command(outcomes={'sources': status}))
                source = copy.deepcopy(f.model._source._view())
                before = f.model.execution()
                with self.assertRaises(v.Rejection): f.model.apply_workorder(envelope, witness)
                self.assertEqual(f.model.execution(), before)
                self.assertEqual(f.model._source._view(), source)
                self.assertEqual(f.model._source._guard_verdicts['sources'], status)

    def test_expired_native_inputs_block_current_consumption(self):
        f = self.f
        envelope, witness = f.workorder_close()
        f.observe(f.source_command(now=1001))
        self.refused(envelope, witness, 'current-consume-conformant')

    def test_old_positive_replay_does_not_erase_conflict(self):
        f = self.f
        old = copy.deepcopy(f.model._source._history[-1])
        f.b.observations.append(f.b.semantic('failed', [f.output], 'late-replay-conflict'))
        f.observe(f.source_command())
        before = f.model.snapshot()
        self.assertTrue(f.model.observe(old)['historical_replay'])
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection): f.model.workorder_witness()

    def test_semantic_and_artifact_prefix_rollback_rejected(self):
        f = self.f
        f.b.observations.append(f.b.semantic('failed', [f.output], 'late-prefix-conflict'))
        f.observe(f.source_command())
        before = f.model.snapshot()
        envelope = f.source_command(data={'observations': f.b.observations[:1]})
        with self.assertRaises(v.Rejection): f.observe(envelope)
        self.assertEqual(f.model.snapshot(), before)
        proof = f.b.artifacts()
        proof['history'] = proof['history'][:1]
        envelope = f.b.envelope('consume', data=f.source_command()['request']['data'], artifacts=proof)
        with self.assertRaises(v.Rejection): f.observe(envelope)
        self.assertEqual(f.model.snapshot(), before)

    def test_workorder_replay_has_one_successor(self):
        f = self.f
        envelope, witness = f.workorder_close()
        first = f.model.apply_workorder(envelope, witness)
        before = f.model.snapshot()
        again = f.model.apply_workorder(envelope, witness)
        self.assertTrue(again['historical_replay'])
        self.assertEqual(again['native'], first['native'])
        self.assertEqual(f.model.snapshot(), before)
        self.assertFalse(any(again['grants'].values()))

    def test_workorder_changed_payload_conflicts(self):
        envelope, witness = self.f.workorder_close()
        self.f.model.apply_workorder(envelope, witness)
        for field in ('witness', 'request', 'decision'):
            with self.subTest(field=field):
                bad_env, bad_witness = copy.deepcopy(envelope), copy.deepcopy(witness)
                if field == 'witness': bad_witness['current_journal_cut'] = 'sha256:' + '0' * 64
                elif field == 'request': bad_env['request']['actor'] = 'different-actor'
                else: bad_env['decision']['disposition'] = 'refuse'
                self.refused(bad_env, bad_witness, 'application-payload-conflict')

    def test_cross_entry_and_admission_identity_conflict(self):
        envelope, witness = self.f.workorder_close()
        for entry in ('source', 'execution'):
            identity = next(x['envelope']['request']['idempotency'] for x in self.f.model._history if x['entry'] == entry)
            with self.subTest(entry=entry):
                bad = copy.deepcopy(envelope)
                bad['request']['idempotency'] = identity
                self.refused(bad, witness, 'application-payload-conflict')
        bad = copy.deepcopy(envelope)
        bad['request']['idempotency'] = self.f.admission['request']['idempotency']
        self.refused(bad, witness, 'reserved-application')
        self.f.model.apply_workorder(envelope, witness)
        self.refused(envelope, witness, 'application-payload-conflict', entry='execution')
        source = self.f.source_command()
        source['request']['idempotency'] = envelope['request']['idempotency']
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection): self.f.model.observe(source)
        self.assertEqual(self.f.model.snapshot(), before)

    def test_denied_application_needs_new_identity(self):
        f = self.f
        envelope, witness = f.workorder_close({'cleanup': 'unresolved'}, identity='ct78-denied-close')
        first = f.model.apply_workorder(envelope, witness)
        self.assertEqual(first['native']['path'], 'B')
        valid, same = f.workorder_close(identity='ct78-denied-close')
        self.refused(valid, same, 'application-payload-conflict')
        self.assertEqual(f.model.apply_workorder(envelope, witness)['native'], first['native'])
        restored = v.Model(f.config, f.admission, f.b.config, f.inputs, f.model.history())
        self.assertEqual(restored.snapshot(), f.model.snapshot())
        valid, same = f.workorder_close(identity='ct78-new-close')
        self.assertEqual(f.model.apply_workorder(valid, same)['native']['path'], 'A')

    def test_independent_refused_or_unknown_decision_is_retained(self):
        for status in ('refuse', 'unknown'):
            with self.subTest(status=status):
                f = self.base.fork()
                envelope, witness = f.workorder_close()
                envelope['decision']['disposition'] = status
                base.ef.seal_decision(envelope)
                before = f.model.execution()
                first = f.model.apply_workorder(envelope, witness)
                self.assertEqual(first['native']['path'], 'B')
                self.assertEqual(f.model.execution(), before)
                self.assertEqual(f.model.apply_workorder(envelope, witness)['native'], first['native'])

    def test_decision_and_predicate_digest_not_resealed(self):
        envelope, witness = self.f.workorder_close()
        bad = copy.deepcopy(envelope)
        bad['decision']['ref']['digest'] = 'sha256:' + '0' * 64
        self.refused(bad, witness, 'decision-digest')
        bad = copy.deepcopy(envelope)
        next(x for x in bad['proofs'] if x['role'] == 'results')['ref']['digest'] = 'sha256:' + '0' * 64
        self.refused(bad, witness, 'workorder-results-proof-binding')

    def test_before_commit_fault_preserves_source_and_execution(self):
        f = self.f
        envelope, witness = f.workorder_close()
        before = f.model.snapshot()
        with self.assertRaises(v.s.SimulatedCrash) as caught:
            f.model.apply_workorder(envelope, witness, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(f.model.snapshot(), before)
        self.assertEqual(f.model.apply_workorder(envelope, witness)['native']['path'], 'A')

    def test_after_commit_loss_recovery_preserves_exact_receipt(self):
        f = self.f
        envelope, witness = f.workorder_close()
        with self.assertRaises(v.s.SimulatedCrash) as caught:
            f.model.apply_workorder(envelope, witness, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        before = f.model.execution()
        restored = v.Model(f.config, f.admission, f.b.config, f.inputs, f.model.history())
        self.assertEqual(restored.snapshot(), f.model.snapshot())
        self.assertTrue(restored.apply_workorder(envelope, witness)['historical_replay'])
        self.assertEqual(restored.execution(), before)

    def test_late_conflict_after_workorder_close_does_not_rewrite(self):
        f = self.f
        envelope, witness = f.workorder_close()
        f.model.apply_workorder(envelope, witness)
        before = f.model.execution()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'after-wo-close'))
        f.observe(f.source_command())
        self.assertEqual(f.model.execution(), before)
        with self.assertRaises(v.Rejection): f.model.workorder_witness()
        self.assertTrue(f.model.apply_workorder(envelope, witness)['historical_replay'])
        restored = v.Model(f.config, f.admission, f.b.config, f.inputs, f.model.history())
        self.assertEqual(restored.execution(), before)
        self.assertEqual(restored.snapshot(), f.model.snapshot())

    def test_hidden_state_and_input_tamper_detected(self):
        for part in ('workorder', 'source', 'inputs', 'claims'):
            with self.subTest(part=part):
                f = self.base.fork()
                if part == 'workorder': f.model._execution._state['workorder']['outcome'] = 'failed'
                elif part == 'source': f.model._source._now += 1
                elif part == 'inputs': f.model._workorder_inputs['revision'] = 'other'
                else: f.model._claims.clear()
                with self.assertRaises(v.Rejection): f.model.snapshot()

    def test_full_recovery_rejects_tamper_and_duplicate(self):
        f = self.f
        envelope, witness = f.workorder_close()
        f.model.apply_workorder(envelope, witness)
        history = f.model.history()
        bad = copy.deepcopy(history)
        bad[-1]['witness']['outcome'] = 'failed'
        with self.assertRaises(v.Rejection): v.Model(f.config, f.admission, f.b.config, f.inputs, bad)
        bad = copy.deepcopy(history)
        bad.append(copy.deepcopy(bad[-1]))
        with self.assertRaises(v.Rejection): v.Model(f.config, f.admission, f.b.config, f.inputs, bad)

    def test_legacy_entry_and_other_workorder_operations_refuse(self):
        envelope, witness = self.f.workorder_close()
        self.refused(envelope, witness, 'execution-profile', entry='execution')
        bad = base.ef.oracle(self.f.request('wo.record-convergence'))
        self.refused(bad, witness, 'workorder-operation-profile')
        legacy = v.p.Model(self.f.config, self.f.admission, self.f.b.config, self.f.model.history())
        before = legacy.execution()
        with self.assertRaises(v.Rejection): legacy.apply(envelope)
        self.assertEqual(legacy.execution(), before)

    def test_root_not_closed_refuses_propagation(self):
        f = Fixture().ready()
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection): f.model.workorder_witness()
        envelope = base.ef.oracle(f.request('wo.close'))
        with self.assertRaises(v.Rejection): f.model.apply_workorder(envelope, {})
        self.assertEqual(f.model.snapshot(), before)

    def test_versioned_inputs_are_locked_and_counted(self):
        f = self.f
        self.assertEqual(f.model.snapshot()['workorder_inputs'], f.inputs)
        for field in f.inputs:
            with self.subTest(field=field):
                bad = copy.deepcopy(f.inputs)
                bad[field] = None
                with self.assertRaises(v.Rejection): v.Model(f.config, f.admission, f.b.config, bad)
        self.assertEqual(v.p.MAX_EVENTS, 64)
        self.assertEqual(v.p.MAX_TOTAL_BYTES, 16 * 1024 * 1024)
        with patch.object(v.p, 'MAX_TOTAL_BYTES', f.model._bytes):
            with self.assertRaises(v.Rejection) as caught: f.model._seal()
            self.assertEqual(caught.exception.code, 'composite-journal-limit')
        self.assertEqual(f.model.snapshot()['workorder_inputs'], f.inputs)

    def test_over_budget_workorder_event_is_atomic(self):
        envelope, witness = self.f.workorder_close()
        bad = copy.deepcopy(envelope)
        bad['padding'] = ['x' * 262144] * 9
        self.refused(bad, witness, 'composite-byte-limit')
        before = self.f.model.snapshot()
        with patch.object(v.p, 'MAX_EVENTS', len(self.f.model._history)):
            with self.assertRaises(v.Rejection) as caught: self.f.model.apply_workorder(envelope, witness)
            self.assertEqual(caught.exception.code, 'composite-journal-limit')
        self.assertEqual(self.f.model.snapshot(), before)

    def test_witness_history_and_snapshot_are_detached(self):
        witness = self.f.model.workorder_witness()
        history, snapshot = self.f.model.history(), self.f.model.snapshot()
        witness['root_result_witness']['content']['content_length'] += 1
        history.clear()
        snapshot['execution']['_state']['workorder']['phase'] = 'closed'
        actual = self.f.model.workorder_witness()
        self.assertEqual(actual['root_result_witness']['content']['content_length'], 14)
        self.assertEqual(self.f.model.execution()['workorder']['phase'], 'closing')

    def test_unknown_fault_hook_changes_nothing(self):
        envelope, witness = self.f.workorder_close()
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection): self.f.model.apply_workorder(envelope, witness, fail_at='unknown')
        self.assertEqual(self.f.model.snapshot(), before)
