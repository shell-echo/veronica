"""Failed/cancelled native execution outcomes stay distinct from final output."""
import copy
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_parent_terminal as v
previous = sys.modules.get('validate_parent_continuation')
try:
    sys.modules['validate_parent_continuation'] = v.b
    relative = 'spec/contract/candidates/parent_result_continuation_v1/tests/test_parent_continuation.py'
    base = v.launcher.load('_ct84_original_fixture', v.launcher.REPO / relative, v.launcher.pins.FILES[relative])
finally:
    if previous is None: sys.modules.pop('validate_parent_continuation', None)
    else: sys.modules['validate_parent_continuation'] = previous
child, auth = base.child, base.auth
COUNTER = 0


class AuthorityProxy:
    def __init__(self, model): self.model = model
    def __getattr__(self, key): return getattr(object.__getattribute__(self, 'model')._authority, key)
    def apply(self, event): return self.model.apply(dict(kind='authority', envelope=event))['native']


class Fixture:
    def __init__(self, outcome='failed', request_change=None):
        global COUNTER
        COUNTER += 1
        original = child.base.sf.Builder
        class Source(original):
            def __init__(self):
                super().__init__(); self.config['purpose'] = 'admitted-purpose'; self.model = v.s.Model(self.config)
        with patch.object(child.base.sf, 'Builder', Source): self.child = child.Fixture().ready()
        assert outcome in ('failed', 'cancelled'); self.outcome = outcome
        if outcome == 'cancelled': self.child.step('run.record-drain', data=dict(reason='cancel', mode='control', cancellation_source=None))
        overrides = {'criteria': 'unresolved'}
        if outcome == 'failed': overrides['failure'] = 'satisfied'
        close, witness = self.child.close(overrides); self.child.model.apply(close, witness)
        self.pre_fresh = self.child.model.history()
        self.child.observe(self.child.source_command())
        self.source = dict(config=self.child.config, execution_history=self.child.execution_history,
                           source_config=self.child.b.config, history=self.child.model.history())
        state = self.child.model.execution()
        witness = v.result_witness(self.child.model, state, v.contract_inputs())
        execution = list(self.child.execution_history) + [x['envelope'] for x in self.child.model.history() if x['entry'] == 'execution']
        old_request = auth.x.request
        identity = 'ct84-parent-continue-' + str(COUNTER)
        def request(*args, **kwargs):
            kwargs['identity'] = identity
            value = old_request(*args, **kwargs)
            if request_change is not None: request_change(value)
            return value
        with patch.object(auth, 'base_history', return_value=(copy.deepcopy(self.child.model._execution), execution)), patch.object(auth.x, 'request', request):
            self.b = auth.Builder('run.continue-wait', data=dict(child_result=state['current']['run:child'], cuts=[v.result_cut(witness)]))
        authority_events = self.b.m.history()
        self.model = v.Model(self.source, self.b.source, v.contract_inputs(),
                             [dict(kind='authority', envelope=x) for x in authority_events])
        self.b.m = AuthorityProxy(self.model)
        self.b.authorize()

    def event(self, overrides=None):
        witness = self.model.prepare()['witness']
        transition = self.b.transition(); envelope = transition['execution']
        if overrides:
            oracle = auth.x.oracle(envelope['request'], overrides)
            envelope['proofs'] = [next(x for x in oracle['proofs'] if x['role'] == old['role']) if old['role'] in overrides else old for old in envelope['proofs']]
        envelope['proofs'] = [v.wait_proof(envelope['request'], witness) if x['role'] == 'wait_resolved' else x for x in envelope['proofs']]
        envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]; auth.x.seal_decision(envelope)
        return dict(kind='continue', transition=transition, witness=witness)

    def observe(self, conflict=False):
        self.child.model = self.model._source; self.child.sync()
        if conflict: self.child.b.observations.append(self.child.b.semantic('failed', [self.child.output], 'ct84-late-conflict'))
        event = dict(kind='source', envelope=self.child.source_command())
        return event

    def fork(self):
        a = self.model._authority._authority
        schemas = [self.child.model._source.schemas, self.child.model._execution.schemas,
                   self.model._source._source.schemas, self.model._source._execution.schemas,
                   self.model._authority._machine.schemas, a.schemas, a._auth.schemas, a._auth._commercial.schemas,
                   a._auth._commercial._lineage._schemas, self.child.b.artifact_model.schemas]
        return copy.deepcopy(self, {id(x): x for x in schemas})

    def recover(self): return v.Model(self.source, self.b.source, v.contract_inputs(), self.model.history())


class TerminalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.ready = {outcome: Fixture(outcome) for outcome in ('failed', 'cancelled')}

    def cases(self):
        return [(outcome, fixture.fork()) for outcome, fixture in self.ready.items()]

    def refused(self, f, event, code=None):
        before = f.model.snapshot()
        with self.assertRaises(v.Rejection) as error: f.model.apply(event)
        if code: self.assertEqual(error.exception.code, code)
        self.assertEqual(f.model.snapshot(), before)

    def positive(self, outcome):
        f = self.ready[outcome].fork(); before = f.model.execution(); event = f.event()
        result = f.model.apply(event); after = f.model.execution()
        identity = event['transition']['execution']['request']['idempotency']
        self.assertEqual(result['native']['path'], 'A'); self.assertTrue(result['native']['fixture_execution_applied'])
        self.assertEqual(after['wait_uses'], {before['runs']['root']['wait']['origin']: identity})
        self.assertEqual(after['runs']['root']['phase'], 'running'); self.assertIsNone(after['runs']['root']['wait'])
        self.assertEqual(after['runs']['child'], before['runs']['child']); self.assertEqual(after['workorder'], before['workorder'])
        self.assertEqual(after['runs']['child']['outcome'], outcome)
        self.assertEqual(after['runs']['root']['criteria'], before['runs']['root']['criteria'])
        self.assertIsNone(after['runs']['root']['outcome']); self.assertIsNone(after['runs']['root']['result'])
        self.assertEqual(len(after['publications']), len(before['publications']) + 1)
        self.assertEqual(result['native']['successors'], [after['current']['run:root']])
        self.assertFalse(any(result['grants'].values())); self.assertFalse(result['native']['operation_authorized'])
        self.assertEqual(f.model._source.execution(), before)
        self.assertEqual(event['witness']['terminal'], before['runs']['child'])
        self.assertEqual(event['witness']['outcome'], outcome)
        self.assertEqual(event['witness']['original_witness']['content']['content_length'], 14)
        if outcome == 'cancelled':
            self.assertTrue(after['runs']['child']['cancel']); self.assertTrue(after['runs']['child']['cancel_sources'])
        return f

    def test_failed_child_current_authorized_continuation(self): self.positive('failed')
    def test_cancelled_child_current_authorized_continuation(self): self.positive('cancelled')

    def test_output_completion_does_not_promote_child_or_parent(self):
        for outcome, f in self.cases():
            with self.subTest(outcome=outcome):
                witness = f.model.prepare()['witness']; src = f.model._source._source
                receipt = src._resolve(witness['current_consumption'])
                self.assertEqual(receipt['outcome'], 'conformant')
                self.assertEqual(src._resolve(src._completion)['outcome'], 'completed')
                self.assertEqual(f.model.execution()['runs']['child']['outcome'], outcome)
                f.model.apply(f.event()); self.assertIsNone(f.model.execution()['runs']['root']['outcome'])

    def test_success_entry_and_terminal_entry_remain_separate(self):
        for outcome, f in self.cases():
            with self.subTest(outcome=outcome), self.assertRaises(v.Rejection) as error:
                v.b.Model(f.source, f.b.source, v.b.contract_inputs())
            self.assertEqual(error.exception.code, 'successful-child-required')
        old = base.Fixture()
        with self.assertRaises(v.Rejection) as error: v.Model(old.source, old.b.source, v.contract_inputs())
        self.assertEqual(error.exception.code, 'failed-cancelled-child-required')
        self.assertEqual(old.model.apply(old.event())['native']['path'], 'A')

    def test_bootstrap_inputs_scope_and_topology_are_exact(self):
        f = self.ready['failed']
        with self.assertRaises(v.Rejection): v.Model(f.source, f.b.source, {})
        for key, value in [('parent', 'child'), ('run', 'root'), ('inputs', {}), ('actor', {})]:
            source = copy.deepcopy(f.source); source['config'][key] = value
            with self.assertRaises(v.Rejection): v.Model(source, f.b.source, v.contract_inputs())
        source = copy.deepcopy(f.source); source['execution_history'][3]['request']['peer'] = 'foreign'
        with self.assertRaises(v.Rejection): v.Model(source, f.b.source, v.contract_inputs())

    def test_native_terminal_fact_cannot_be_relabelled(self):
        for outcome, f in self.cases():
            event = f.event()
            for key, value in [('outcome', 'succeeded'), ('terminal', dict(event['witness']['terminal'], outcome='succeeded'))]:
                bad = copy.deepcopy(event); bad['witness'][key] = value
                self.refused(f, bad, 'parent-witness-binding')
            source = copy.deepcopy(f.source)
            close = next(x for x in source['history'] if x['entry'] == 'execution' and x['envelope']['request']['operation'] == 'run.close')
            close['envelope']['request']['data']['result'] = None
            with self.assertRaises(v.Rejection): v.Model(source, f.b.source, v.contract_inputs())

    def test_complete_witness_and_cancellation_provenance_binding(self):
        f = self.ready['failed'].fork(); event = f.event()
        for key in event['witness']:
            with self.subTest(field=key):
                bad = copy.deepcopy(event); bad['witness'][key] = None
                self.refused(f, bad, 'parent-witness-binding')
        f = self.ready['cancelled'].fork(); event = f.event()
        event['witness']['terminal']['cancel_sources'] = []
        self.refused(f, event, 'parent-witness-binding')

    def test_post_terminal_fresh_consume_is_required(self):
        for outcome, f in self.cases():
            source = dict(f.source, history=f.pre_fresh)
            model = v.Model(source, f.b.source, v.contract_inputs())
            with self.subTest(outcome=outcome), self.assertRaises(v.Rejection) as error: model.prepare()
            self.assertEqual(error.exception.code, 'post-child-consume-required')

    def test_historical_consume_cannot_supply_new_freshness(self):
        for outcome, f in self.cases():
            source = dict(f.source, history=f.pre_fresh); model = v.r.Model(**source)
            old = [x['envelope'] for x in f.pre_fresh if x['entry'] == 'source'][-1]
            before = model.history(); self.assertTrue(model.observe(old)['historical_replay'])
            self.assertEqual(model.history(), before)
            with self.subTest(outcome=outcome), self.assertRaises(v.Rejection):
                v.result_witness(model, model.execution(), v.contract_inputs())

    def test_late_source_conflict_blocks(self):
        for outcome, f in self.cases():
            event = f.event(); before = f.model.execution(); f.model.apply(f.observe(True))
            with self.subTest(outcome=outcome), self.assertRaises(v.Rejection): f.model.prepare()
            self.refused(f, event); self.assertEqual(f.model.execution(), before)
            self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_late_source_after_continue_preserves_history_and_non_grants(self):
        for outcome, f in self.cases():
            event = f.event(); f.model.apply(event); before = f.model.execution()
            f.model.apply(f.observe(True)); self.assertEqual(f.model.execution(), before)
            replay = f.model.apply(event)
            self.assertTrue(replay['historical_replay']); self.assertFalse(replay['fixture_execution_applied'])
            self.assertFalse(any(replay['grants'].values())); self.assertEqual(f.model.execution(), before)

    def test_equivalent_new_source_still_invalidates_old_current_cut(self):
        f = self.ready['cancelled'].fork(); event = f.event(); f.model.apply(f.observe())
        self.refused(f, event, 'parent-witness-binding')

    def test_cut_wait_proof_target_and_outcome_are_exact(self):
        for outcome, f in self.cases():
            for key, value in [('child_result', auth.x.entity('run', 'foreign')), ('cuts', [])]:
                event = f.event(); event['transition']['execution']['request']['data'][key] = value
                self.refused(f, event, 'parent-result-cut')
            event = f.event(); envelope = event['transition']['execution']; q = envelope['request']
            envelope['proofs'] = [v.b.wait_proof(q, event['witness']) if x['role'] == 'wait_resolved' else x for x in envelope['proofs']]
            self.refused(f, event, 'wait-proof-binding')

    def test_actual_current_authorization_can_deny_continuation(self):
        for outcome, f in self.cases():
            if outcome == 'failed':
                event = f.event(); event['transition']['decision'] = None
            else:
                result = f.b.act('authorize', auth_changes={'policy_changes': {'effect': 'deny'}})
                self.assertEqual(result['authorization']['outcome'], 'denied'); event = f.event()
            before = f.model.execution(); result = f.model.apply(event)
            self.assertEqual(result['native']['path'], 'B'); self.assertEqual(f.model.execution()['current'], before['current'])
            self.assertEqual(f.model.execution()['wait_uses'], {})

    def test_revoked_and_expired_authorization_block(self):
        for outcome, f in self.cases():
            if outcome == 'failed':
                env = f.b.b.envelope('revoke')
                f.model.apply(dict(kind='authority', envelope=dict(kind='authority', owner='authorization', event=env)))
            event = f.event()
            if outcome == 'cancelled': event['transition']['now'] = 100
            before = f.model.execution(); self.assertEqual(f.model.apply(event)['native']['path'], 'B')
            self.assertEqual(f.model.execution()['current'], before['current']); self.assertEqual(f.model.execution()['wait_uses'], {})

    def test_valid_authorization_does_not_replace_whole_tree_compare(self):
        f = Fixture('cancelled', lambda q: q.update(expected=q['expected'][:-1]))
        before = f.model.execution(); result = f.model.apply(f.event())
        self.assertEqual(result['native']['path'], 'B'); self.assertFalse(result['native']['code'].startswith('authority:'))
        self.assertEqual(f.model.execution()['current'], before['current']); self.assertEqual(f.model.execution()['wait_uses'], {})

    def test_authorization_binds_complete_request_and_parent(self):
        f = self.ready['failed'].fork(); event = f.event(); envelope = event['transition']['execution']; q = envelope['request']
        q['idempotency'] += '-different'
        envelope['proofs'] = [v.wait_proof(q, event['witness']) if x['role'] == 'wait_resolved' else x for x in envelope['proofs']]
        auth.x.seal_decision(envelope); before = f.model.execution()
        self.assertEqual(f.model.apply(event)['native']['path'], 'B')
        self.assertEqual(f.model.execution()['current'], before['current']); self.assertEqual(f.model.execution()['wait_uses'], {})
        f = self.ready['cancelled'].fork(); event = f.event(); event['transition']['execution']['request']['run'] = 'child'
        self.refused(f, event, 'parent-operation-profile')

    def test_independent_native_predicates_and_forbidden_actions(self):
        for outcome, f in self.cases():
            event = f.event({'ownership': 'unresolved'}); before = f.model.execution()
            self.assertEqual(f.model.apply(event)['native']['path'], 'B')
            self.assertEqual(f.model.execution()['current'], before['current'])
            for kind in ('execution', 'close', 'publication'): self.refused(f, dict(kind=kind, envelope={}))

    def test_shared_identities_exact_replay_and_conflict(self):
        for outcome, f in self.cases():
            event = f.event(); bad = copy.deepcopy(event)
            bad['transition']['execution']['request']['idempotency'] = f.source['execution_history'][0]['request']['idempotency']
            self.refused(f, bad, 'reserved-source-identity')
            f.model.apply(event); before = f.model.snapshot()
            self.assertTrue(f.model.apply(event)['historical_replay']); self.assertEqual(f.model.snapshot(), before)
            bad = copy.deepcopy(event); bad['witness']['outcome'] = 'succeeded'
            self.refused(f, bad, 'application-payload-conflict')
            source = f.observe(); source['envelope']['request']['idempotency'] = f.b.request['idempotency']
            self.refused(f, source, 'application-payload-conflict')

    def test_complete_recovery_and_state_corruption(self):
        for outcome, f in self.cases():
            f.model.apply(f.event()); self.assertEqual(f.recover().snapshot(), f.model.snapshot())
            history = f.model.history()
            with self.assertRaises(v.Rejection): v.Model(f.source, f.b.source, v.contract_inputs(), history + [history[-1]])
            if outcome == 'failed': f.model._source._bytes += 1
            else: f.model._authority._authority._auth._observed.clear()
            with self.assertRaises(v.Rejection): f.model.snapshot()

    def test_parent_commit_failure_windows(self):
        for outcome in ('failed', 'cancelled'):
            for window in ('before_commit', 'after_commit'):
                with self.subTest(outcome=outcome, window=window):
                    f = self.ready[outcome].fork(); event = f.event(); before = f.model.snapshot()
                    with self.assertRaises(v.s.SimulatedCrash): f.model.apply(event, fail_at=window)
                    if window == 'before_commit': self.assertEqual(f.model.snapshot(), before)
                    f.model = f.recover(); result = f.model.apply(event)
                    self.assertEqual(result['historical_replay'], window == 'after_commit')
                    self.assertEqual(len(f.model.execution()['wait_uses']), 1)

    def test_inherited_source_and_authority_fault_windows(self):
        for window in ('before_commit', 'after_commit'):
            for outcome in ('failed', 'cancelled'):
                f = self.ready[outcome].fork(); before = f.model.snapshot()
                event = (f.observe(True) if outcome == 'cancelled' else dict(kind='authority', envelope=dict(
                    kind='authority', owner='authorization', event=f.b.b.envelope('revoke'))))
                with self.assertRaises(v.s.SimulatedCrash): f.model.apply(event, fail_at=window)
                if window == 'before_commit': self.assertEqual(f.model.snapshot(), before)
                self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_fixed_budgets_and_detached_views(self):
        f = self.ready['cancelled'].fork(); before = f.model.snapshot()
        f.model.snapshot()['history'].clear(); f.model.prepare()['witness']['terminal'].clear()
        self.assertEqual(f.model.snapshot(), before)
        event = f.event(); event['witness']['too_large'] = 'x' * (v.p.MAX_STRING + 1)
        self.refused(f, event, 'composite-string-limit')
        with patch.object(v.p, 'MAX_EVENTS', 0): self.refused(f, f.event(), 'history-limit')
        with self.assertRaises(v.Rejection) as error: v.b.bound_state(dict(source=[None] * v.p.MAX_NODES, authority={}))
        self.assertEqual(error.exception.code, 'composite-structure-limit')
        segment = ['x' * 200000] * 15
        with self.assertRaises(v.Rejection) as error: v.b.bound_state(dict(source=segment, authority=segment, wrapper=segment))
        self.assertEqual(error.exception.code, 'composite-byte-limit')
        continuation = f.event(); continue_response = f.model.apply(continuation)
        source = f.observe(); source_response = f.model.apply(source)
        before = f.model.snapshot()
        for response in (source_response, continue_response):
            response['grants'][next(iter(response['grants']))] = True
        for event in (f.model.history()[0], source, continuation):
            response = f.model.apply(event)
            self.assertTrue(response['historical_replay']); self.assertFalse(any(response['grants'].values()))
            response['grants'][next(iter(response['grants']))] = True
            response['historical_result'].clear()
            self.assertFalse(any(v.NO_GRANTS.values()))
            self.assertFalse(any(v.b.NO_GRANTS.values()))
            self.assertEqual(f.model.snapshot(), before)
            replay = f.model.apply(event)
            self.assertFalse(any(replay['grants'].values())); self.assertTrue(replay['historical_result'])

    def test_original_native_consumers_and_required_failure_precedence(self):
        for outcome, f in self.cases():
            calls = []; consume, apply = v.n.Model._consume, v.e.Machine.apply
            def a(model, *args): calls.append('ct58-consume'); return consume(model, *args)
            def b(model, env): calls.append(env['request']['operation']); return apply(model, env)
            with patch.object(v.n.Model, '_consume', a), patch.object(v.e.Machine, 'apply', b): f.model.apply(f.event())
            self.assertEqual(calls, ['ct58-consume', 'run.continue-wait'])
            machine = copy.deepcopy(f.model._authority._machine)
            for operation in ('run.request-stop', 'run.close'):
                q = auth.normalize(auth.x.request(machine, operation, identity='ct84-native-only-' + outcome + ':' + operation))
                self.assertEqual(machine.apply(auth.x.oracle(q))['path'], 'A')
            self.assertEqual(machine.snapshot()['runs']['root']['outcome'], 'failed')
            self.assertEqual(f.model.execution()['runs']['root']['phase'], 'running')
