"""CT77 native producer, fresh consume, independent decision and actual CT06 cases."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_result_consumption as v


def fixture(family, name, module):
    path = 'spec/contract/candidates/' + family + '/tests/' + name
    prior = sys.modules.get('run')
    sys.modules['run'] = module.launcher
    sys.modules['validate_execution' if family == 'execution_v1' else 'validate_capability_completion'] = module
    try:
        return v.launcher.load('_ct77_fixture_' + family, v.launcher.REPO / path, v.launcher.pins.FILES[path])
    finally:
        if prior is None: sys.modules.pop('run', None)
        else: sys.modules['run'] = prior


sf = fixture('capability_completion_v1', 'test_capability_completion_contract.py', v.s)
ef = fixture('execution_v1', 'test_execution_contract.py', v.e)


class Fixture:
    def __init__(self):
        self.b = sf.Builder()
        actor = self.b.config['actor']
        scope = v.c.reuse.Snapshot(self.b.config['lineage'], v.c.reuse.Schemas()).actor_scope(actor)
        machine = v.e.Machine()
        q = ef.request(machine, 'wo.create', identity='ct77-admitted-creation',
                       data={'criteria': ef.criteria(roles=[], allow_no_result=False)})
        q['data']['criteria']['purpose'] = self.b.config['purpose']
        q['data']['criteria']['ref']['digest'] = v.e.digest({k: val for k, val in q['data']['criteria'].items() if k != 'ref'})
        q['actor'] = v.c.digest(actor)
        q['lineage'] = [v.c.digest(scope[k]) for k in ('business_application', 'client_application', 'tenant', 'principal')]
        self.admission = ef.oracle(q)
        self.config = dict(scope=scope, actor=actor, workorder=q['workorder'], run=q['run'],
                           criteria=q['data']['criteria']['ref'], inputs=v.contract_inputs())
        self.model = v.Model(self.config, self.admission, self.b.config)
        self.b.body['invocation'] = self.model.invocation()
        self.output = None

    def observe(self, envelope):
        result = self.model.observe(envelope)
        self.b.model = self.model._source
        self.b.operation, self.b.completion = self.b.model._operation, self.b.model._completion
        return result

    def request(self, operation, **kwargs):
        q = ef.request(self.model._execution, operation, **kwargs)
        q.update(actor=v.c.digest(self.config['actor']),
                 lineage=[v.c.digest(self.config['scope'][k]) for k in ('business_application', 'client_application', 'tenant', 'principal')])
        return q

    def step(self, operation, overrides=None, **kwargs):
        return self.model.apply(ef.oracle(self.request(operation, **kwargs), overrides))

    def produce(self):
        self.b.prepare_generic_output()
        self.observe(self.b.envelope(artifacts=self.b.artifacts()))
        self.output = self.b.materialize_generic_output()
        self.b.observations.append(self.b.semantic(outputs=[self.output]))
        self.b.physical()
        self.observe(self.source_command('decide'))

    def source_command(self, action='consume', **kwargs):
        data = dict(operation=self.b.operation, previous=self.b.completion,
                    outputs=[self.output], observations=copy.deepcopy(self.b.observations),
                    dispatch=copy.deepcopy(self.b.dispatch), cancellation=None)
        if action == 'consume': data['completion'] = self.b.completion
        data.update(kwargs.pop('data', {}))
        return self.b.envelope(action, data=data, artifacts=self.b.artifacts(), **kwargs)

    def ready(self):
        self.step('run.activate')
        self.produce()
        self.step('run.request-stop')
        self.observe(self.source_command())
        return self

    def close(self, overrides=None, identity=None):
        witness = self.model.witness()
        q = self.request('run.close', data={'result': v.result_reference(witness)}, identity=identity)
        envelope = ef.oracle(q, overrides)
        envelope['proofs'] = [v.results_proof(q, witness) if p['role'] == 'results' else p for p in envelope['proofs']]
        envelope['decision']['inputs'] = [p['ref'] for p in envelope['proofs']]
        ef.seal_decision(envelope)
        return envelope, witness

    def fork(self):
        schemas = [self.model._source.schemas, self.model._execution.schemas,
                   self.b.artifact_model.schemas] if self.b.artifact_model else [self.model._source.schemas, self.model._execution.schemas]
        return copy.deepcopy(self, {id(x): x for x in schemas})


class ResultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Fixture().ready()

    def setUp(self):
        self.f = self.base.fork()

    def refused(self, envelope, witness, code=None):
        model = self.f.model
        before = model.snapshot()
        with self.assertRaises(v.Rejection) as caught:
            model.apply(envelope, witness)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    def test_positive_native_result_close(self):
        f = self.f
        env, witness = f.close()
        self.assertEqual(f.b.model._resolve(f.b.completion)['outcome'], 'completed')
        native = f.model._source._resolve(witness['consumption'])
        self.assertEqual(native['outcome'], 'conformant')
        self.assertEqual(native['outputs'], [f.output])
        self.assertEqual(witness['content']['content_hex'], b'derived report'.hex())
        self.assertEqual(witness['content']['content_length'], 14)
        self.assertEqual(witness['content']['content_digest'], 'sha256:' + __import__('hashlib').sha256(b'derived report').hexdigest())
        self.assertNotEqual(env['request']['data']['result']['digest'], f.output['subject']['digest'])
        result = f.model.apply(env, witness)
        self.assertEqual(result['native']['path'], 'A')
        state = f.model.execution()
        self.assertEqual((state['runs']['root']['phase'], state['runs']['root']['outcome']), ('closed', 'succeeded'))
        self.assertEqual(state['runs']['root']['result'], v.result_reference(witness))
        self.assertEqual(len(state['history']), len(state['publications']))
        self.assertFalse(any(result['grants'].values()))
        self.assertFalse(result['native']['operation_authorized'])
        self.assertEqual(f.model._source._history, f.b.model._history)

    def test_witness_mutations(self):
        env, original = self.f.close()
        fields = ('workorder', 'run', 'criteria', 'actor', 'scope', 'source_scope', 'invocation',
                  'source_config', 'journal_cut', 'command', 'consumption', 'completion',
                  'operation', 'sources', 'source_cut', 'output', 'artifact_revision', 'artifact', 'content', 'base', 'version', 'issuer')
        for field in fields:
            with self.subTest(field=field):
                bad = copy.deepcopy(original)
                bad[field] = None
                self.refused(env, bad, 'result-witness-binding')

    def test_result_reference_and_proof_are_exact(self):
        env, witness = self.f.close()
        bad = copy.deepcopy(env)
        bad['request']['data']['result'] = dict(self.f.output['subject'], kind='result')
        self.refused(bad, witness, 'schema')
        bad = copy.deepcopy(env)
        bad['request']['data']['result']['digest'] = self.f.output['subject']['digest']
        self.refused(bad, witness, 'result-reference-binding')
        bad = copy.deepcopy(env)
        bad['proofs'] = ef.oracle(env['request'])['proofs']
        self.refused(bad, witness, 'result-proof-binding')

    def test_late_conflict_survives_refusal(self):
        f = self.f
        env, witness = f.close()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'late-conflict'))
        f.observe(f.source_command())
        before = f.model.execution()
        with self.assertRaises(v.Rejection): f.model.apply(env, witness)
        self.assertEqual(f.model.execution(), before)
        self.assertEqual(len(f.model._source._observations[v.c.key(f.b.operation)]), 2)
        last = f.model._source._resolve(f.model._source._head)
        self.assertEqual(f.model._source._resolve(last['decision'])['outcome'], 'unresolved')
        restored = v.Model(f.config, f.admission, f.b.config, f.model.history())
        self.assertEqual(restored.snapshot(), f.model.snapshot())
        with self.assertRaises(v.Rejection): restored.witness()

    def test_execution_context_mutations(self):
        env, witness = self.f.close()
        for field, value in [('workorder', 'another-work'), ('run', 'another-run'),
                             ('peer', 'child'), ('actor', 'another-actor'),
                             ('lineage', ['business', 'client', 'tenant', 'principal'])]:
            with self.subTest(field=field):
                bad = copy.deepcopy(env)
                bad['request'][field] = value
                self.refused(bad, witness)

    def test_independent_predicates_block_closure(self):
        for role, status in [('handling', 'not-satisfied'), ('handling', 'unresolved'),
                             ('effects', 'unresolved'), ('effects', 'not-satisfied'),
                             ('cleanup', 'unresolved'), ('cleanup', 'not-satisfied'),
                             ('criteria', 'not-satisfied'), ('criteria', 'unresolved'),
                             ('failure', 'unresolved'), ('source_cuts', 'unresolved')]:
            with self.subTest(role=role, status=status):
                f = self.base.fork()
                env, witness = f.close({role: status})
                before = f.model.execution()
                result = f.model.apply(env, witness)['native']
                self.assertEqual(result['path'], 'B')
                self.assertEqual(result['successors'], [])
                self.assertEqual(f.model.execution(), before)
                self.assertEqual(f.model._source._resolve(witness['consumption'])['outcome'], 'conformant')

    def test_failure_precedes_successful_semantic_input(self):
        f = self.f
        env, witness = f.close({'failure': 'satisfied', 'criteria': 'unresolved'})
        self.assertEqual(f.model.apply(env, witness)['native']['path'], 'A')
        self.assertEqual(f.model.execution()['runs']['root']['outcome'], 'failed')
        self.assertEqual(f.model._source._resolve(witness['completion'])['outcome'], 'completed')

    def test_committed_cancellation_precedes_criteria(self):
        f = self.f
        f.step('run.record-drain', data={'reason': 'cancel', 'mode': 'control', 'cancellation_source': None})
        env, witness = f.close({'criteria': 'unresolved'})
        self.assertEqual(f.model.apply(env, witness)['native']['path'], 'A')
        self.assertEqual(f.model.execution()['runs']['root']['outcome'], 'cancelled')

    def test_completion_alone_does_not_stop_execution(self):
        f = Fixture()
        f.step('run.activate')
        before = f.model.execution()
        f.produce()
        f.observe(f.source_command())
        self.assertEqual(f.model.execution(), before)
        with self.assertRaises(v.Rejection): f.model.witness()
        denied = f.step('run.request-stop', {'criteria': 'unresolved'})['native']
        self.assertEqual(denied['path'], 'B')
        self.assertEqual(f.model.execution(), before)

    def test_completed_decision_requires_fresh_consume(self):
        f = Fixture()
        f.produce()
        f.step('run.request-stop')
        with self.assertRaises(v.Rejection): f.model.witness()
        f.observe(f.source_command())
        self.assertEqual(f.model.witness()['completion'], f.b.completion)

    def test_missing_and_partial_outputs_remain_unresolved(self):
        for partial in (False, True):
            with self.subTest(partial=partial):
                f = Fixture()
                f.b.prepare_generic_output()
                f.observe(f.b.envelope(artifacts=f.b.artifacts()))
                outputs = []
                if partial:
                    f.output = f.b.materialize_generic_output(partial=True)
                    outputs = [f.output]
                f.b.observations.append(f.b.semantic(outputs=outputs))
                f.b.physical()
                f.observe(f.source_command('decide', data={'outputs': outputs}))
                f.step('run.request-stop')
                f.observe(f.source_command(data={'outputs': outputs}))
                with self.assertRaises(v.Rejection): f.model.witness()
                last = f.model._source._resolve(f.model._source._head)
                self.assertEqual(f.model._source._resolve(last['decision'])['outcome'], 'unresolved')

    def test_operation_revision_cannot_erase_conflict(self):
        f = self.f
        f.b.observations.append(f.b.semantic('failed', [f.output], 'late-negative'))
        f.observe(f.source_command())
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection) as caught:
            f.observe(f.b.envelope(artifacts=f.b.artifacts()))
        self.assertEqual(caught.exception.code, 'single-operation-revision')
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection): f.model.witness()

    def test_unknown_semantic_observation_cannot_complete(self):
        f = Fixture()
        f.b.prepare_generic_output()
        f.observe(f.b.envelope(artifacts=f.b.artifacts()))
        f.output = f.b.materialize_generic_output()
        f.b.observations = [f.b.semantic('unknown', [f.output])]
        f.b.physical()
        f.observe(f.source_command('decide'))
        f.step('run.request-stop')
        f.observe(f.source_command())
        with self.assertRaises(v.Rejection): f.model.witness()

    def test_current_native_denial_invalidates_old_result(self):
        f = self.f
        old = f.model.witness()
        f.observe(f.source_command(outcomes={'sources': 'refuse'}))
        with self.assertRaises(v.Rejection): f.model.witness()
        self.assertNotEqual(f.model._source._head, old['command'])
        self.assertEqual(f.model._source._resolve(old['consumption'])['outcome'], 'conformant')

    def test_stale_proof_expiry_cannot_use_old_result(self):
        f = self.f
        f.observe(f.source_command(now=1001))
        with self.assertRaises(v.Rejection): f.model.witness()

    def test_old_positive_replay_is_historical(self):
        f = self.f
        old = f.model._source._history[-1]
        f.b.observations.append(f.b.semantic('failed', [f.output], 'late-negative'))
        f.observe(f.source_command())
        before = f.model.snapshot()
        replay = f.model.observe(old)
        self.assertTrue(replay['historical_replay'])
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection): f.model.witness()

    def test_prefix_rollback_rejected(self):
        f = self.f
        f.b.observations.append(f.b.semantic('failed', [f.output], 'late-negative'))
        f.observe(f.source_command())
        before = f.model.snapshot()
        for data in ({'observations': f.b.observations[:1]}, {'dispatch': []}):
            with self.subTest(data=data):
                with self.assertRaises(v.Rejection): f.observe(f.source_command(data=data))
                self.assertEqual(f.model.snapshot(), before)

    def test_artifact_prefix_rollback_rejected(self):
        f = self.f
        env = f.source_command()
        env['artifacts']['history'] = env['artifacts']['history'][:1]
        # Rebuild genuine guards for the changed proof rather than relying on a
        # stale proof hash refusal to exercise native prefix validation.
        data = env['request']['data']
        env = f.b.envelope('consume', data=data, artifacts=env['artifacts'])
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection): f.observe(env)
        self.assertEqual(f.model.snapshot(), before)

    def test_artifact_content_corruption_rejected(self):
        f = self.f
        for field, value in [('content_digest', 'sha256:' + '0' * 64), ('content_length', 1)]:
            with self.subTest(field=field):
                proof = f.b.artifacts()
                proof['content']['records'][-1]['payload'][field] = value
                env = f.b.envelope('consume', data=f.source_command()['request']['data'], artifacts=proof)
                before = f.model.snapshot()
                with self.assertRaises(v.Rejection): f.observe(env)
                self.assertEqual(f.model.snapshot(), before)

    def test_native_wrong_operation_and_completion_rejected(self):
        f = self.f
        for field in ('operation', 'completion'):
            with self.subTest(field=field):
                value = dict(getattr(f.b, field), digest='sha256:' + '0' * 64)
                before = f.model.snapshot()
                with self.assertRaises(v.Rejection): f.observe(f.source_command(data={field: value}))
                self.assertEqual(f.model.snapshot(), before)

    def test_exact_close_replay_and_changed_payload_conflict(self):
        f = self.f
        env, witness = f.close()
        first = f.model.apply(env, witness)
        before = f.model.snapshot()
        again = f.model.apply(env, witness)
        self.assertEqual(first['native'], again['native'])
        self.assertTrue(again['historical_replay'])
        self.assertEqual(f.model.snapshot(), before)
        bad = copy.deepcopy(env)
        bad['request']['data']['result']['digest'] = 'sha256:' + '0' * 64
        self.refused(bad, witness, 'application-payload-conflict')

    def test_cross_entry_application_identity_conflicts(self):
        f = self.f
        env, witness = f.close()
        env['request']['idempotency'] = f.model._source._history[-1]['request']['idempotency']
        self.refused(env, witness, 'application-payload-conflict')
        env, witness = f.close()
        env['request']['idempotency'] = f.admission['request']['idempotency']
        self.refused(env, witness, 'reserved-application')

    def test_denied_disposition_cannot_be_overwritten(self):
        f = self.f
        env, witness = f.close({'cleanup': 'unresolved'}, identity='one-close-attempt')
        first = f.model.apply(env, witness)
        self.assertEqual(first['native']['path'], 'B')
        before = f.model.execution()
        valid, same = f.close(identity='one-close-attempt')
        with self.assertRaises(v.Rejection): f.model.apply(valid, same)
        self.assertEqual(f.model.execution(), before)
        self.assertEqual(f.model.apply(env, witness)['native'], first['native'])
        valid, same = f.close(identity='new-close-attempt')
        self.assertEqual(f.model.apply(valid, same)['native']['path'], 'A')

    def test_closed_history_retains_late_conflict(self):
        f = self.f
        env, witness = f.close()
        f.model.apply(env, witness)
        before = f.model.execution()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'after-close-conflict'))
        f.observe(f.source_command())
        self.assertEqual(f.model.execution(), before)
        with self.assertRaises(v.Rejection): f.model.witness()
        replay = f.model.apply(env, witness)
        self.assertTrue(replay['historical_replay'])
        self.assertEqual(f.model.execution(), before)
        self.assertEqual(len(f.model._source._observations[v.c.key(f.b.operation)]), 2)

    def test_before_commit_crash_is_atomic(self):
        f = self.f
        env, witness = f.close()
        before = f.model.snapshot()
        with self.assertRaises(v.s.SimulatedCrash) as caught:
            f.model.apply(env, witness, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(f.model.snapshot(), before)
        self.assertEqual(f.model.apply(env, witness)['native']['path'], 'A')

    def test_after_commit_response_loss_recovers_exact_successor(self):
        f = self.f
        env, witness = f.close()
        with self.assertRaises(v.s.SimulatedCrash) as caught:
            f.model.apply(env, witness, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        state = f.model.execution()
        restored = v.Model(f.config, f.admission, f.b.config, f.model.history())
        self.assertEqual(restored.snapshot(), f.model.snapshot())
        self.assertTrue(restored.apply(env, witness)['historical_replay'])
        self.assertEqual(restored.execution(), state)

    def test_source_response_loss_and_replay(self):
        f = self.f
        env = f.source_command()
        before = f.model.snapshot()
        with self.assertRaises(v.s.SimulatedCrash): f.model.observe(env, fail_at='before_commit')
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.s.SimulatedCrash): f.model.observe(env, fail_at='after_commit')
        after = f.model.snapshot()
        self.assertTrue(f.model.observe(env)['historical_replay'])
        self.assertEqual(f.model.snapshot(), after)

    def test_hidden_state_tamper_fails_reconstruction(self):
        for domain in ('source', 'execution', 'claims'):
            with self.subTest(domain=domain):
                f = self.base.fork()
                if domain == 'source': f.model._source._now += 1
                elif domain == 'execution': f.model._execution._state['runs']['root']['phase'] = 'closed'
                else: f.model._claims.clear()
                with self.assertRaises(v.Rejection): f.model.snapshot()

    def test_duplicate_recovery_event_rejected(self):
        f = self.f
        history = f.model.history()
        history.append(copy.deepcopy(history[-1]))
        with self.assertRaises(v.Rejection): v.Model(f.config, f.admission, f.b.config, history)

    def test_decision_is_not_resealed(self):
        env, witness = self.f.close()
        env['decision']['ref']['digest'] = 'sha256:' + '0' * 64
        before = self.f.model.execution()
        with self.assertRaises(v.e.Rejection): self.f.model.apply(env, witness)
        self.assertEqual(self.f.model.execution(), before)

    def test_denied_execution_decision_stays_denied(self):
        env, witness = self.f.close()
        env['decision']['disposition'] = 'refuse'
        ef.seal_decision(env)
        before = self.f.model.execution()
        result = self.f.model.apply(env, witness)['native']
        self.assertEqual(result['path'], 'B')
        self.assertEqual(self.f.model.execution(), before)


class Boundaries(unittest.TestCase):
    def test_preallocation_limits(self):
        cases = [([None] * (v.MAX_NODES + 1), 'composite-structure-limit'),
                 ('x' * (v.MAX_STRING + 1), 'composite-string-limit'),
                 (["x" * 262144] * 9, 'composite-byte-limit'),
                 (1.0, 'composite-json-type'), ({1: 'value'}, 'composite-key')]
        deep = None
        for _ in range(v.MAX_DEPTH + 2): deep = [deep]
        cases.append((deep, 'composite-structure-limit'))
        cycle = []
        cycle.append(cycle)
        cases.append((cycle, 'composite-cycle'))
        for value, code in cases:
            with self.subTest(code=code):
                with self.assertRaises(v.Rejection) as caught: v.bounded(value)
                self.assertEqual(caught.exception.code, code)

    def test_json_size_matches_jcs(self):
        values = [None, True, False, 123, -12, '汉字😀\n\t"\\', {'😀': [None, 'é', '\x00']}, [], {}]
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(v.bounded(value), len(v.c.common.rfc8785.dumps(value)))

    def test_shared_occurrences_are_counted(self):
        item = ['x'] * 100
        self.assertEqual(v.bounded([item, item]), v.bounded(item) * 2 + 3)

    def test_config_binding_and_scope(self):
        f = Fixture()
        for field in ('scope', 'actor', 'criteria', 'inputs', 'run', 'workorder'):
            with self.subTest(field=field):
                bad = copy.deepcopy(f.config)
                if field == 'scope': bad[field] = copy.deepcopy(f.b.config['scope'])
                elif field == 'actor': bad[field]['principal'] = bad[field]['tenant']
                elif field == 'criteria': bad[field]['digest'] = 'sha256:' + '0' * 64
                elif field == 'inputs': bad[field]['revision'] = 'other'
                else: bad[field] = 'other'
                with self.assertRaises(v.Rejection): v.Model(bad, f.admission, f.b.config)

    def test_invocation_and_output_profile_are_locked(self):
        for change in ('invocation', 'required', 'eligibility', 'no-output'):
            with self.subTest(change=change):
                f = Fixture()
                f.b.prepare_generic_output()
                if change == 'invocation': f.b.body['invocation']['digest'] = 'sha256:' + '0' * 64
                elif change == 'required': f.b.body['targets'][0]['required'] = False
                elif change == 'eligibility': f.b.body['targets'][0]['eligibility_required'] = True
                else: f.b.body.update(no_output=True, targets=[])
                before = f.model.execution()
                with self.assertRaises(v.Rejection): f.observe(f.b.envelope(artifacts=f.b.artifacts()))
                self.assertEqual(f.model.execution(), before)

    def test_composite_event_limit_and_atomic_refusal(self):
        f = Fixture().ready()
        env, witness = f.close()
        before = f.model.snapshot()
        with patch.object(v, 'MAX_EVENTS', len(f.model._history)):
            with self.assertRaises(v.Rejection) as caught: f.model.apply(env, witness)
            self.assertEqual(caught.exception.code, 'composite-journal-limit')
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection):
            v.Model(f.config, f.admission, f.b.config, [{}] * (v.MAX_EVENTS + 1))

    def test_oversize_event_is_rejected_before_native_mutation(self):
        f = Fixture().ready()
        envelope = f.source_command()
        envelope['padding'] = ['x' * 262144] * 9
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection) as caught: f.model.observe(envelope)
        self.assertEqual(caught.exception.code, 'composite-byte-limit')
        self.assertEqual(f.model.snapshot(), before)

    def test_original_empty_output_consume_does_not_qualify(self):
        f = Fixture()
        f.produce()
        f.step('run.request-stop')
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection):
            f.observe(f.b.envelope('consume', artifacts=f.b.artifacts()))
        self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection): f.model.witness()
        f.observe(f.source_command())
        self.assertEqual(f.model.witness()['output'], f.output)

    def test_empty_content_is_outside_selected_profile(self):
        f = Fixture()
        f.b.prepare_generic_output()
        f.observe(f.b.envelope(artifacts=f.b.artifacts()))
        b, model = f.b.artifact_builder, f.b.artifact_model
        ref = b.add_source(b'', name='empty-final-output')
        index = next(i for i, row in enumerate(b.records) if row['ref'] == ref)
        payload = copy.deepcopy(b.records[index]['payload'])
        payload['lineage'] = copy.deepcopy(b.records[0]['payload']['lineage'])
        payload['producer'] = v.s.producer_reference(f.b.operation)
        row = v.c.record('source', ref['id'], payload)
        b.records[index] = row
        b.current = [row['ref'] if x == ref else x for x in b.current]
        b.source = row['ref']
        promoted = model.apply(b.envelope(target='output', expected=None))
        f.output = dict(target='output', subject=promoted['subject'], partial=False,
                        source_order=copy.deepcopy(f.b.body['sources']), omissions=[], lossiness='lossless')
        f.b.observations.append(f.b.semantic(outputs=[f.output]))
        f.b.physical()
        f.observe(f.source_command('decide'))
        f.step('run.request-stop')
        f.observe(f.source_command())
        last = f.model._source._resolve(f.model._source._head)
        self.assertEqual(f.model._source._resolve(last['decision'])['outcome'], 'conformant')
        with self.assertRaises(v.Rejection) as caught: f.model.witness()
        self.assertEqual(caught.exception.code, 'nonempty-content-required')

    def test_malformed_entry_and_fault_hook_rejected(self):
        f = Fixture()
        before = f.model.snapshot()
        for envelope in ({}, {'request': {}}, {'request': None}):
            with self.subTest(envelope=envelope):
                with self.assertRaises(v.Rejection): f.model.observe(envelope)
        with self.assertRaises(v.Rejection): f.model.observe({}, fail_at='unknown')
        self.assertEqual(f.model.snapshot(), before)

    def test_recovery_payload_tamper_rejected(self):
        f = Fixture().ready()
        history = f.model.history()
        event = next(x for x in history if x['entry'] == 'source')
        event['envelope']['request']['data']['operation']['payload']['invocation']['digest'] = 'sha256:' + '0' * 64
        with self.assertRaises(v.Rejection): v.Model(f.config, f.admission, f.b.config, history)
