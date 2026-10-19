"""CT86 actual independent parent source and native terminal consumption."""
import copy
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_parent_result as v


def fixture():
    keys = ('run', 'validate_parent_continuation')
    old = {k: sys.modules.get(k) for k in keys}
    try:
        sys.modules['run'] = v.b.launcher; sys.modules['validate_parent_continuation'] = v.b
        path = 'spec/contract/candidates/parent_result_continuation_v1/tests/test_parent_continuation.py'
        return v.launcher.load('_ct86_parent_fixture', v.launcher.REPO / path, v.launcher.pins.FILES[path])
    finally:
        for key, value in old.items():
            if value is None: sys.modules.pop(key, None)
            else: sys.modules[key] = value


t = fixture()


class Fixture:
    def __init__(self):
        self.parent = t.Fixture()
        assert self.parent.model.apply(self.parent.event())['native']['path'] == 'A'
        self.b = t.child.base.sf.Builder(); self.b.seq = 100
        self.b.config.update(purpose='admitted-purpose', owner_id='ct86-parent-operation')
        self.args = dict(source=self.parent.source, authority_source=self.parent.b.source,
                         continuation_history=self.parent.model.history(), source_config=copy.deepcopy(self.b.config),
                         inputs=v.contract_inputs())
        self.model = v.Model(**self.args)
        self.b.model = self.model._parent_source; self.b.body['invocation'] = self.model.invocation()
        self.output = None; self.counter = 0

    def fork(self):
        a = self.model._authority._authority
        schemas = [self.model._source._source.schemas, self.model._source._execution.schemas,
                   self.model._parent_source.schemas, self.model._authority._machine.schemas,
                   a.schemas, a._auth.schemas, a._auth._commercial.schemas, a._auth._commercial._lineage._schemas]
        if self.b.artifact_model is not None: schemas.append(self.b.artifact_model.schemas)
        return copy.deepcopy(self, {id(x): x for x in schemas})

    def sync(self):
        self.b.model = self.model._parent_source
        self.b.operation, self.b.completion = self.b.model._operation, self.b.model._completion

    def observe(self, event):
        result = self.model.apply(dict(kind='parent-source', envelope=event)); self.sync(); return result

    def produce(self, partial=False, separate=True):
        self.b.prepare_generic_output()
        if separate: self.b.body['targets'][0]['name'] = 'ct86-parent-output'
        self.observe(self.b.envelope(artifacts=self.b.artifacts()))
        artifact = self.b.artifact_builder
        add, envelope = artifact.add_source, artifact.envelope
        def add_source(*args, **kwargs):
            if separate and kwargs.get('name') == 'generic-output': kwargs['name'] = 'ct86-parent-output'
            return add(*args, **kwargs)
        def promote(*args, **kwargs):
            if separate and kwargs.get('target') == 'output': kwargs['target'] = 'ct86-parent-output'
            return envelope(*args, **kwargs)
        with patch.object(artifact, 'add_source', add_source), patch.object(artifact, 'envelope', promote):
            self.output = self.b.materialize_generic_output(partial)
        if separate: self.output['target'] = 'ct86-parent-output'
        self.b.observations.append(self.b.semantic(outputs=[self.output], name='ct86-parent-completion')); self.b.physical()
        self.observe(self.source_command('decide'))
        return self

    def source_command(self, action='consume', **kwargs):
        self.sync()
        data = dict(operation=self.b.operation, previous=self.b.completion, outputs=[self.output],
                    observations=copy.deepcopy(self.b.observations), dispatch=copy.deepcopy(self.b.dispatch), cancellation=None)
        if action == 'consume': data['completion'] = self.b.completion
        return self.b.envelope(action, data=data, artifacts=self.b.artifacts(), **kwargs)

    def event(self, op='run.close', overrides=None, **fields):
        self.counter += 1
        fields.setdefault('identity', 'ct86-parent-' + str(self.counter))
        witness = self.model.witness() if op == 'run.close' else None
        if witness is not None: fields.setdefault('data', dict(result=v.result_reference(witness)))
        request = t.auth.normalize(t.auth.x.request(self.model._authority._machine, op, **fields))
        envelope = t.auth.x.oracle(request, overrides)
        if witness is not None:
            envelope['proofs'] = [v.results_proof(request, witness) if x['role'] == 'results' else x for x in envelope['proofs']]
            envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]; t.auth.x.seal_decision(envelope)
        return dict(kind='execution', transition=dict(kind='transition', execution=envelope, database=None,
                    decision=None, command=None, now=max(20, self.model._authority._now + 1)), witness=witness)

    def stop(self, overrides=None, **fields):
        return self.model.apply(self.event('run.request-stop', overrides, **fields))

    def recover(self): return v.Model(**self.args, history=self.model.history())


class ParentResultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.start = Fixture()
        cls.produced = cls.start.fork().produce()
        cls.stopped = cls.produced.fork(); assert cls.stopped.stop()['native']['path'] == 'A'
        cls.ready = cls.stopped.fork(); cls.ready.observe(cls.ready.source_command())

    def setUp(self): self.f = self.ready.fork()

    def refused(self, event, code=None):
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection) as err: self.f.model.apply(event)
        if code: self.assertEqual(err.exception.code, code)
        self.assertEqual(before, self.f.model.snapshot())

    def reseal(self, event):
        envelope = event['transition']['execution']; q = envelope['request']
        old = {x['role']: x['status'] for x in envelope['proofs']}
        replacement = t.auth.x.oracle(q, old)
        if q['operation'] == 'run.close':
            replacement['proofs'] = [v.results_proof(q, event['witness']) if x['role'] == 'results' else x for x in replacement['proofs']]
            replacement['decision']['inputs'] = [x['ref'] for x in replacement['proofs']]; t.auth.x.seal_decision(replacement)
        event['transition']['execution'] = replacement

    def test_independent_parent_source_native_close(self):
        f = self.f; before = f.model.execution(); witness = f.model.witness(); event = f.event(); calls = []
        native, transition = v.e.Machine.apply, v.b.n.Model.apply
        def execute(obj, envelope): calls.append(envelope['request']['operation']); return native(obj, envelope)
        def consume(obj, envelope): calls.append('ct58-consume'); return transition(obj, envelope)
        with patch.object(v.e.Machine, 'apply', execute), patch.object(v.b.n.Model, 'apply', consume): result = f.model.apply(event)
        after = f.model.execution()
        self.assertEqual(calls, ['ct58-consume', 'run.close'])
        self.assertEqual(result['native']['path'], 'A'); self.assertFalse(any(result['grants'].values()))
        self.assertEqual(after['runs']['root']['outcome'], 'succeeded')
        self.assertEqual(after['runs']['root']['result'], v.result_reference(witness))
        self.assertNotEqual(after['runs']['root']['result'], after['runs']['child']['result'])
        self.assertNotEqual(witness['invocation'], f.model._source._invocation)
        self.assertEqual(after['runs']['child'], before['runs']['child'])
        self.assertEqual(after['workorder'], before['workorder']); self.assertEqual(after['workorder']['phase'], 'closing')
        self.assertEqual(after['wait_uses'], before['wait_uses'])
        self.assertEqual(len(after['publications']), len(before['publications']) + 1)

    def test_bootstrap_requires_original_applied_continuation(self):
        f = self.start
        for history in ([], f.args['continuation_history'][:-1], f.args['continuation_history'] + [f.args['continuation_history'][-1]]):
            with self.subTest(size=len(history)), self.assertRaises(v.Rejection): v.Model(**dict(f.args, continuation_history=history))

    def test_inputs_scope_and_purpose_are_exact(self):
        f = self.start
        conflicting = copy.deepcopy(f.args['source_config']); conflicting['policy']['digest'] = 'sha256:' + '0' * 64
        for change in (dict(inputs={}), dict(source_config=dict(f.args['source_config'], purpose='foreign purpose')),
                       dict(source_config=dict(f.args['source_config'], owner_id=f.args['source']['source_config']['owner_id'])),
                       dict(source_config=conflicting),
                       dict(source=dict(f.args['source'], snapshot={}))):
            with self.assertRaises(v.Rejection): v.Model(**dict(f.args, **change))

    def test_child_invocation_cannot_be_parent_operation(self):
        self.f = self.start.fork(); f = self.f
        f.b.prepare_generic_output(); f.b.body['invocation'] = f.model._source._invocation
        self.refused(dict(kind='parent-source', envelope=f.b.envelope(artifacts=f.b.artifacts())), 'parent-invocation-association')
        f = self.start.fork()
        with self.assertRaises(v.Rejection) as err: f.produce(separate=False)
        self.assertEqual(err.exception.code, 'parent-child-reference-rebind')
        self.assertEqual(len(f.model._parent_source._history), 1)
        self.assertIsNone(f.model._parent_source._completion)

    def test_child_result_cannot_supply_parent_close(self):
        event = self.f.event(); event['witness'] = self.f.model._source.history()[-2]['witness']
        self.refused(event, 'parent-result-witness-binding')
        event = self.f.event(); event['transition']['execution']['request']['data']['result'] = self.f.model.execution()['runs']['child']['result']
        self.reseal(event); self.refused(event, 'parent-result-reference-binding')

    def test_witness_binds_current_tree_criteria_and_source(self):
        event = self.f.event()
        for key in ('inputs', 'base', 'initial', 'current', 'parent', 'criteria', 'child', 'wait_uses', 'actor', 'scope',
                    'source_scope', 'source_config', 'invocation', 'journal', 'command', 'consumption', 'operation',
                    'completion', 'sources', 'source_cut', 'output', 'artifact_revision', 'artifact', 'content'):
            bad = copy.deepcopy(event); bad['witness'][key] = None
            with self.subTest(field=key): self.refused(bad, 'parent-result-witness-binding')

    def test_result_reference_and_results_proof_are_exact(self):
        event = self.f.event(); event['transition']['execution']['request']['data']['result']['digest'] = 'sha256:' + '0' * 64
        self.reseal(event); self.refused(event, 'parent-result-reference-binding')
        event = self.f.event(); env = event['transition']['execution']
        for proof in env['proofs']:
            if proof['role'] == 'results': proof['ref']['id'] = 'foreign-results'
        t.auth.x.seal_decision(env); self.refused(event, 'parent-results-proof-binding')

    def test_missing_or_pre_stop_consumption_is_insufficient(self):
        for base in (self.start, self.produced, self.stopped):
            f = base.fork()
            with self.assertRaises(v.Rejection): f.model.witness()
        f = self.produced.fork(); f.observe(f.source_command()); f.stop()
        with self.assertRaises(v.Rejection) as err: f.model.witness()
        self.assertEqual(err.exception.code, 'post-parent-stop-consume-required')

    def test_historical_source_replay_is_not_new_consume(self):
        f = self.produced.fork(); source = dict(kind='parent-source', envelope=f.source_command())
        f.model.apply(source); f.stop(); before = f.model.snapshot()
        replay = f.model.apply(source)
        self.assertTrue(replay['historical_replay']); self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection): f.model.witness()

    def test_current_source_conflict_blocks_close(self):
        f = self.f; old = f.event()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'ct86-late-conflict'))
        f.observe(f.source_command())
        with self.assertRaises(v.Rejection) as err: f.model.witness()
        self.assertEqual(err.exception.code, 'current-parent-source')
        self.refused(old, 'current-parent-source')
        self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_unknown_denied_source_and_partial_output_block(self):
        for role, verdict in [('authorization', 'refuse'), ('semantics', 'unknown')]:
            f = self.ready.fork(); f.observe(f.source_command(outcomes={role: verdict}))
            with self.assertRaises(v.Rejection): f.model.witness()
        f = self.start.fork().produce(partial=True); f.stop(); f.observe(f.source_command())
        with self.assertRaises(v.Rejection): f.model.witness()
        f = self.ready.fork(); event = f.source_command(); event['artifacts'] = None
        with self.assertRaises(v.Rejection): f.observe(event)

    def test_independent_close_predicates_still_deny(self):
        for role in ('handling', 'effects', 'cleanup', 'criteria', 'failure', 'source_cuts'):
            f = self.ready.fork(); before = f.model.execution(); result = f.model.apply(f.event(overrides={role: 'unresolved'}))
            with self.subTest(role=role):
                self.assertEqual(result['native']['path'], 'B'); self.assertEqual(result['native']['successors'], [])
                self.assertEqual(f.model.execution()['current'], before['current'])
                self.assertEqual(f.model.execution()['publications'], before['publications'])

    def test_parent_criteria_and_stop_are_independent(self):
        f = self.produced.fork(); f.observe(f.source_command()); before = f.model.execution()
        denied = f.stop({'criteria': 'unresolved'})
        self.assertEqual(denied['native']['path'], 'B'); self.assertEqual(f.model.execution()['current'], before['current'])
        self.assertEqual(f.model.execution()['runs']['root']['criteria'], self.start.model.execution()['runs']['root']['criteria'])

    def test_parent_failure_precedes_completed_source(self):
        f = self.f; result = f.model.apply(f.event(overrides={'failure': 'satisfied', 'criteria': 'unresolved'}))
        self.assertEqual(result['native']['path'], 'A'); self.assertEqual(f.model.execution()['runs']['root']['outcome'], 'failed')
        f = self.produced.fork(); self.assertEqual(f.stop(data=dict(reason='failure'))['native']['path'], 'A')
        f.observe(f.source_command()); self.assertEqual(f.model.apply(f.event(overrides={'criteria': 'unresolved'}))['native']['path'], 'A')
        self.assertEqual(f.model.execution()['runs']['root']['outcome'], 'failed')

    def test_stop_atomicity_and_convergence_after_revocation(self):
        f = self.produced.fork(); before = f.model.execution(); stop = f.stop(); state = f.model.execution()
        self.assertEqual(stop['native']['path'], 'A'); self.assertEqual(len(state['publications']), len(before['publications']) + 2)
        self.assertEqual({(x['kind'], x['id']) for x in stop['native']['successors']}, {('workorder', 'work'), ('run', 'root')})
        f.parent.b.b.now = f.model._authority._now + 1
        revoke = dict(kind='authority', envelope=dict(kind='authority', owner='authorization', event=f.parent.b.b.envelope('revoke')))
        f.model.apply(revoke); f.observe(f.source_command())
        # Protected current handling is still required; cessation grants no new work.
        result = f.model.apply(f.event()); self.assertEqual(result['native']['path'], 'A')
        self.assertFalse(any(result['grants'].values())); self.assertEqual(f.model.execution()['runs']['child'], before['runs']['child'])

    def test_native_denial_is_stable_and_new_identity_can_close(self):
        f = self.f; event = f.event(overrides={'criteria': 'unresolved'}); before = f.model.execution()
        self.assertEqual(f.model.apply(event)['native']['path'], 'B')
        self.assertTrue(f.model.apply(event)['historical_replay'])
        self.assertEqual(f.model.execution()['current'], before['current'])
        bad = copy.deepcopy(event); bad['transition']['now'] += 1; self.refused(bad, 'application-payload-conflict')
        self.assertEqual(f.model.apply(f.event())['native']['path'], 'A')

    def test_native_whole_tree_compare_rejects_stale_child(self):
        f = self.f; event = f.event(); before = f.model.execution()
        next(x for x in event['transition']['execution']['request']['expected'] if x['kind'] == 'run' and x['id'] == 'child')['revision'] = '999'
        self.reseal(event); result = f.model.apply(event)
        self.assertEqual(result['native']['path'], 'B'); self.assertEqual(f.model.execution()['current'], before['current'])

    def test_forbidden_operations_targets_and_shapes(self):
        f = self.f
        for op, fields in [('wo.close', {}), ('run.activate', {}), ('run.continue-wait', {}),
                           ('run.record-drain', dict(data={'reason': 'cancel', 'mode': 'control'})),
                           ('run.request-stop', dict(run='child')),
                           ('run.request-stop', dict(data={'reason': 'cancel', 'mode': 'control'}))]:
            self.refused(f.event(op, **fields))
        event = f.event(); event['extra'] = {}; self.refused(event, 'event-shape')
        event = f.event(); event['kind'] = 'source'; self.refused(event, 'event-kind')

    def test_shared_identities_and_conflicting_replay(self):
        f = self.f; source = dict(kind='parent-source', envelope=f.source_command())
        f.model.apply(source); before = f.model.snapshot(); replay = f.model.apply(source)
        self.assertTrue(replay['historical_replay']); self.assertEqual(f.model.snapshot(), before)
        bad = copy.deepcopy(source); bad['envelope']['request']['now'] += 1; self.refused(bad, 'application-payload-conflict')
        event = f.event(); event['transition']['execution']['request']['idempotency'] = source['envelope']['request']['idempotency']
        self.reseal(event); self.refused(event, 'application-payload-conflict')
        event = f.event(); event['transition']['execution']['request']['idempotency'] = sorted(f.model._reserved)[0]
        self.reseal(event); self.refused(event, 'reserved-source-identity')

    def test_commit_windows_and_retry(self):
        for kind in ('source', 'close'):
            for window in ('before_commit', 'after_commit'):
                f = self.ready.fork()
                event = f.event() if kind == 'close' else dict(kind='parent-source', envelope=f.source_command())
                before = f.model.snapshot()
                with self.assertRaises(v.s.SimulatedCrash) as error: f.model.apply(event, fail_at=window)
                self.assertEqual(error.exception.committed, window == 'after_commit')
                if window == 'before_commit': self.assertEqual(f.model.snapshot(), before)
                f.model = f.recover(); result = f.model.apply(event)
                self.assertEqual(result['historical_replay'], window == 'after_commit')
                if kind == 'close': self.assertEqual(f.model.execution()['runs']['root']['outcome'], 'succeeded')

    def test_complete_recovery_and_late_adverse_source(self):
        f = self.f; close = f.event(); f.model.apply(close); terminal = f.model.execution()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'ct86-post-close-conflict')); f.observe(f.source_command())
        self.assertEqual(f.model.execution(), terminal); self.assertTrue(f.model.apply(close)['historical_replay'])
        self.assertEqual(f.recover().snapshot(), f.model.snapshot())
        history = f.model.history()
        for bad in (history + [history[-1]], list(reversed(history))):
            with self.assertRaises(v.Rejection): v.Model(**f.args, history=bad)

    def test_owned_state_tampering_is_rejected(self):
        for target in ('source', 'authority', 'parent_source', 'bootstrap', 'claims', 'initial', 'invocation'):
            f = self.ready.fork()
            if target == 'source': f.model._source._bytes += 1
            elif target == 'authority': f.model._authority._authority._auth._observed.clear()
            elif target == 'parent_source': f.model._parent_source._guard_heads.clear()
            elif target == 'bootstrap': f.model._bootstrap['inputs'] = {}
            elif target == 'claims': f.model._claims.clear()
            elif target == 'initial': f.model._initial.clear()
            else: f.model._invocation['digest'] = 'sha256:' + '0' * 64
            with self.subTest(target=target), self.assertRaises(v.Rejection): f.model.snapshot()

    def test_returned_views_and_replays_are_detached(self):
        f = self.f; other = self.ready.fork(); before = f.model.snapshot()
        f.model.snapshot()['parent_source'].clear(); f.model.history().clear(); f.model.execution()['runs'].clear()
        f.model.invocation().clear(); f.model.witness().clear(); self.assertEqual(f.model.snapshot(), before)
        source = dict(kind='parent-source', envelope=f.source_command()); replies = [f.model.apply(source)]
        event = f.event(); replies.append(f.model.apply(event)); current = f.model.snapshot(); other_before = other.model.snapshot()
        for action in (source, event):
            reply = f.model.apply(action); expected = copy.deepcopy(reply); replies.append(reply)
            reply['historical_result']['grants'].update(dict.fromkeys(reply['historical_result']['grants'], True))
            reply['historical_result']['native'].clear()
            self.assertEqual(f.model.apply(action), expected)
        for reply in replies:
            reply['grants'].update(dict.fromkeys(reply['grants'], True))
            if 'native' in reply: reply['native'].clear()
        self.assertFalse(any(v.NO_GRANTS.values())); self.assertFalse(any(v.b.NO_GRANTS.values()))
        self.assertEqual(f.model.snapshot(), current); self.assertEqual(other.model.snapshot(), other_before)
        self.assertEqual(f.recover().snapshot(), current)

    def test_fixed_segment_and_journal_bounds(self):
        for key in ('source', 'authority', 'parent_source', 'wrapper'):
            view = dict(source={}, authority={}, parent_source={}); view[key] = [None] * v.p.MAX_NODES
            with self.assertRaises(v.Rejection) as err: v.bound_state(view)
            self.assertEqual(err.exception.code, 'composite-structure-limit')
        segment = ['x' * 200000] * 15
        with self.assertRaises(v.Rejection) as err: v.bound_state(dict(source=segment, authority=segment, parent_source=segment))
        self.assertEqual(err.exception.code, 'composite-byte-limit')
        event = self.f.event(); event['witness']['too_big'] = 'x' * (v.p.MAX_STRING + 1)
        self.refused(event, 'composite-string-limit')
        cycle = []; cycle.append(cycle)
        with self.assertRaises(v.Rejection): v.p.bounded(cycle)
        with patch.object(v.p, 'MAX_EVENTS', 0): self.refused(self.f.event(), 'history-limit')


if __name__ == '__main__': unittest.main()
