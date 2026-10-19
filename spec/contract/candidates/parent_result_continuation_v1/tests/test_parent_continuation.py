"""Actual source/current grant consumption and exact native parent wait application."""
import copy
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_parent_continuation as v


def fixture(family, file, binding, module):
    before = {key: sys.modules.get(key) for key in ('run', binding)}
    try:
        sys.modules['run'] = module.launcher; sys.modules[binding] = module
        path = 'spec/contract/candidates/' + family + '/tests/' + file
        return v.launcher.load('_ct83_fixture_' + family, v.launcher.REPO / path, v.launcher.pins.FILES[path])
    finally:
        for key, value in before.items():
            if value is None: sys.modules.pop(key, None)
            else: sys.modules[key] = value


child = fixture('child_result_consumption_v1', 'test_child_result.py', 'validate_child_result', v.r)
auth = fixture('execution_authority_v1', 'fixtures.py', 'validate_consumption', v.n)
COUNTER = 0


class AuthorityProxy:
    def __init__(self, model): self.model = model
    def __getattr__(self, key): return getattr(object.__getattribute__(self, 'model')._authority, key)
    def apply(self, event): return self.model.apply(dict(kind='authority', envelope=event))['native']


class Fixture:
    def __init__(self, request_change=None):
        global COUNTER
        COUNTER += 1
        original = child.base.sf.Builder
        class Source(original):
            def __init__(self):
                super().__init__(); self.config['purpose'] = 'admitted-purpose'; self.model = v.s.Model(self.config)
        with patch.object(child.base.sf, 'Builder', Source): self.child = child.Fixture().ready()
        close, witness = self.child.close(); self.child.model.apply(close, witness)
        self.pre_fresh = self.child.model.history()
        self.child.observe(self.child.source_command())
        self.source = dict(config=self.child.config, execution_history=self.child.execution_history,
                           source_config=self.child.b.config, history=self.child.model.history())
        state = self.child.model.execution()
        witness = v.result_witness(self.child.model, state, v.contract_inputs())
        execution = list(self.child.execution_history) + [x['envelope'] for x in self.child.model.history() if x['entry'] == 'execution']
        old_request = auth.x.request
        identity = 'ct83-parent-continue-' + str(COUNTER)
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
        if conflict: self.child.b.observations.append(self.child.b.semantic('failed', [self.child.output], 'ct83-late-conflict'))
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


class ParentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.ready = Fixture()
    def setUp(self): self.f = self.ready.fork()

    def refused(self, event, code=None):
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection) as error: self.f.model.apply(event)
        if code: self.assertEqual(error.exception.code, code)
        self.assertEqual(self.f.model.snapshot(), before)

    def waiting(self, before):
        after = self.f.model.execution()
        self.assertEqual(after['runs']['root'], before['runs']['root'])
        self.assertEqual(after['wait_uses'], {})
        self.assertEqual(after['current'], before['current'])

    def test_actual_current_authorized_parent_continuation(self):
        f = self.f; before = f.model.execution(); event = f.event(); result = f.model.apply(event)
        after = f.model.execution(); identity = event['transition']['execution']['request']['idempotency']
        self.assertEqual(result['native']['path'], 'A'); self.assertTrue(result['native']['fixture_execution_applied'])
        self.assertEqual(after['wait_uses'], {before['runs']['root']['wait']['origin']: identity})
        self.assertEqual(after['runs']['root']['phase'], 'running'); self.assertIsNone(after['runs']['root']['wait'])
        self.assertEqual(after['runs']['child'], before['runs']['child']); self.assertEqual(after['workorder'], before['workorder'])
        self.assertIsNone(after['runs']['root']['result']); self.assertIsNone(after['runs']['root']['outcome'])
        self.assertEqual(after['runs']['root']['criteria'], before['runs']['root']['criteria'])
        self.assertEqual(len(after['publications']), len(before['publications']) + 1)
        self.assertEqual(result['native']['successors'], [after['current']['run:root']])
        self.assertFalse(any(result['grants'].values())); self.assertFalse(result['native']['operation_authorized'])
        self.assertEqual(f.model._source.execution(), before)
        self.assertIn('consume', [x['request']['operation'] for x in f.model._authority._authority._auth.history()])

    def test_original_native_consumers_are_used(self):
        calls = []; consume, apply = v.n.Model._consume, v.n.e.Machine.apply
        def a(model, *args): calls.append('ct58-consume'); return consume(model, *args)
        def b(model, env): calls.append(env['request']['operation']); return apply(model, env)
        with patch.object(v.n.Model, '_consume', a), patch.object(v.n.e.Machine, 'apply', b): self.f.model.apply(self.f.event())
        self.assertEqual(calls, ['ct58-consume', 'run.continue-wait'])

    def test_complete_bootstrap_and_handoff_replay(self):
        f = self.f; recovered = f.recover(); self.assertEqual(recovered.snapshot(), f.model.snapshot())
        source = copy.deepcopy(f.source); source['execution_history'][3]['request']['peer'] = 'foreign'
        with self.assertRaises(v.Rejection): v.Model(source, f.b.source, v.contract_inputs())

    def test_only_successful_committed_child_is_admitted(self):
        f = self.f
        for truncate in (True, False):
            source = copy.deepcopy(f.source)
            if truncate: source['history'] = source['history'][:-2]
            else:
                close = next(x for x in source['history'] if x['entry'] == 'execution' and x['envelope']['request']['operation'] == 'run.close')
                close['witness']['output']['partial'] = True
            with self.assertRaises(v.Rejection): v.Model(source, f.b.source, v.contract_inputs())
        close_index = next(i for i, x in enumerate(f.source['history']) if x['entry'] == 'execution'
                           and x['envelope']['request']['operation'] == 'run.close')
        for outcome in ('failed', 'cancelled'):
            with self.subTest(outcome=outcome):
                fixture = f.child.fork()
                source = dict(f.source, history=f.source['history'][:close_index])
                fixture.model = v.r.Model(**source); fixture.sync()
                if outcome == 'cancelled': fixture.step('run.record-drain', data=dict(reason='cancel', mode='control', cancellation_source=None))
                overrides = {'criteria': 'unresolved'}
                if outcome == 'failed': overrides['failure'] = 'satisfied'
                envelope, witness = fixture.close(overrides)
                self.assertEqual(fixture.model.apply(envelope, witness)['native']['path'], 'A')
                self.assertEqual(fixture.model.execution()['runs']['child']['outcome'], outcome)
                source['history'] = fixture.model.history()
                with self.assertRaises(v.Rejection) as error: v.Model(source, f.b.source, v.contract_inputs())
                self.assertEqual(error.exception.code, 'successful-child-required')

    def test_post_child_fresh_consume_required(self):
        f = self.f; source = dict(f.source, history=f.source['history'][:-1])
        model = v.Model(source, f.b.source, v.contract_inputs())
        with self.assertRaises(v.Rejection) as error: model.prepare()
        self.assertEqual(error.exception.code, 'post-child-consume-required')

    def test_historical_source_replay_is_not_fresh(self):
        f = self.f; source = copy.deepcopy(f.source); source['history'] = source['history'][:-1]
        native = v.r.Model(**source); old = [x['envelope'] for x in source['history'] if x['entry'] == 'source'][-1]
        before = native.history(); self.assertTrue(native.observe(old)['historical_replay']); self.assertEqual(before, native.history())
        with self.assertRaises(v.Rejection): v.result_witness(native, native.execution(), v.contract_inputs())

    def test_late_source_conflict_blocks(self):
        f = self.f; event = f.event(); before = f.model.execution(); f.model.apply(f.observe(True))
        with self.assertRaises(v.Rejection): f.model.prepare()
        self.refused(event); self.waiting(before)
        self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_post_continue_conflict_preserved_without_reapply(self):
        f = self.f; event = f.event(); f.model.apply(event); before = f.model.execution()
        f.model.apply(f.observe(True)); self.assertEqual(f.model.execution(), before)
        replay = f.model.apply(event); self.assertTrue(replay['historical_replay']); self.assertFalse(replay['fixture_execution_applied'])
        self.assertFalse(any(replay['grants'].values())); self.assertEqual(f.model.execution(), before)

    def test_changed_current_source_invalidates_old_witness(self):
        f = self.f; event = f.event(); f.model.apply(f.observe())
        self.refused(event, 'parent-witness-binding')

    def test_missing_or_partial_artifact_does_not_supply_current_result(self):
        f = self.f; event = f.observe(); event['envelope']['artifacts'] = None
        self.refused(event)
        witness = f.event()['witness']; witness['original_witness']['output']['partial'] = True
        event = f.event(); event['witness'] = witness
        self.refused(event, 'parent-witness-binding')

    def test_complete_witness_binding(self):
        event = self.f.event()
        for key in event['witness']:
            with self.subTest(field=key):
                bad = copy.deepcopy(event); bad['witness'][key] = None; self.refused(bad, 'parent-witness-binding')

    def test_exact_child_cut_and_parent_source_cut(self):
        for key, value in [('child_result', auth.x.entity('run', 'foreign')), ('cuts', [])]:
            event = self.f.event(); event['transition']['execution']['request']['data'][key] = value
            self.refused(event, 'parent-result-cut')
        # Current BP03 authorization can bind this deliberately incomplete
        # expected tree, but the independent native whole-tree comparison rejects.
        f = Fixture(lambda q: q.update(expected=q['expected'][:-1]))
        before = f.model.execution(); result = f.model.apply(f.event())
        self.assertEqual(result['native']['path'], 'B')
        self.assertFalse(result['native']['code'].startswith('authority:'))
        self.assertEqual(f.model.execution()['current'], before['current'])
        self.assertEqual(f.model.execution()['wait_uses'], {})

    def test_wait_resolved_proof_is_owned(self):
        event = self.f.event(); env = event['transition']['execution']; q = env['request']
        env['proofs'] = [x for x in auth.x.oracle(q)['proofs']]
        self.refused(event, 'wait-proof-binding')

    def test_authorization_is_actually_required(self):
        event = self.f.event(); event['transition']['decision'] = None; before = self.f.model.execution()
        result = self.f.model.apply(event); self.assertEqual(result['native']['path'], 'B'); self.waiting(before)
        f = self.ready.fork()
        decision = f.b.act('authorize', auth_changes={'policy_changes': {'effect': 'deny'}})
        self.assertEqual(decision['authorization']['outcome'], 'denied')
        before = f.model.execution(); self.assertEqual(f.model.apply(f.event())['native']['path'], 'B')
        self.assertEqual(f.model.execution()['current'], before['current'])
        self.assertEqual(f.model.execution()['wait_uses'], {})

    def test_authorization_binds_exact_parent_payload(self):
        f = self.f; event = f.event(); q = event['transition']['execution']['request']
        q['idempotency'] += '-other'
        event['transition']['execution']['proofs'] = [v.wait_proof(q, event['witness']) if p['role'] == 'wait_resolved' else p for p in event['transition']['execution']['proofs']]
        auth.x.seal_decision(event['transition']['execution'])
        before = f.model.execution(); result = f.model.apply(event)
        self.assertEqual(result['native']['path'], 'B'); self.waiting(before)

    def test_revoked_current_grant_blocks(self):
        f = self.f; before = f.model.execution(); env = f.b.b.envelope('revoke')
        f.model.apply(dict(kind='authority', envelope=dict(kind='authority', owner='authorization', event=env)))
        result = f.model.apply(f.event()); self.assertEqual(result['native']['path'], 'B'); self.waiting(before)

    def test_expired_current_authority_blocks(self):
        event = self.f.event(); event['transition']['now'] = 100; before = self.f.model.execution()
        self.assertEqual(self.f.model.apply(event)['native']['path'], 'B'); self.waiting(before)

    def test_stale_execution_projection_blocks(self):
        f = self.f; before = f.model.execution(); old = f.source['execution_history'][1]['request']['expected'][0]
        f.b.b.advance(f.b.b.root, execution_source=old)
        self.assertEqual(f.model.apply(f.event())['native']['path'], 'B'); self.waiting(before)

    def test_independent_native_predicates_still_block(self):
        for role in ('handling', 'source_cuts', 'accounting', 'capability', 'fencing', 'ownership'):
            with self.subTest(role=role):
                f = self.ready.fork(); before = f.model.execution(); result = f.model.apply(f.event({role: 'unresolved'}))
                self.assertEqual(result['native']['path'], 'B'); self.assertEqual(f.model.execution()['current'], before['current'])
                self.assertEqual(f.model.execution()['wait_uses'], {})

    def test_out_of_profile_actions_are_rejected(self):
        for operation, run in [('run.close', 'root'), ('run.continue-wait', 'child'), ('wo.close', 'root')]:
            event = self.f.event(); q = event['transition']['execution']['request']; q['operation'], q['run'] = operation, run
            with self.assertRaises(v.Rejection): self.f.model.apply(event)
        self.refused(dict(kind='execution', envelope={}))

    def test_shared_application_identity_reservations(self):
        f = self.f; event = f.event(); event['transition']['execution']['request']['idempotency'] = f.source['execution_history'][0]['request']['idempotency']
        self.refused(event, 'reserved-source-identity')
        source = f.observe(); source['envelope']['request']['idempotency'] = f.b.request['idempotency']
        f.model.apply(f.event()); before = f.model.snapshot()
        with self.assertRaises(v.Rejection): f.model.apply(source)
        self.assertEqual(f.model.snapshot(), before)

    def test_exact_replay_and_payload_conflict(self):
        f = self.f; event = f.event(); f.model.apply(event); before = f.model.snapshot()
        self.assertTrue(f.model.apply(event)['historical_replay']); self.assertEqual(f.model.snapshot(), before)
        event['witness']['issuer'] = 'foreign'
        with self.assertRaises(v.Rejection): f.model.apply(event)
        self.assertEqual(f.model.snapshot(), before)

    def test_failure_windows_and_retry(self):
        for window in ('before_commit', 'after_commit'):
            with self.subTest(window=window):
                f = self.ready.fork(); event = f.event(); before = f.model.snapshot()
                with self.assertRaises(v.s.SimulatedCrash): f.model.apply(event, fail_at=window)
                if window == 'before_commit': self.assertEqual(f.model.snapshot(), before)
                f.model = f.recover(); result = f.model.apply(event)
                self.assertEqual(result['historical_replay'], window == 'after_commit')
                self.assertEqual(len(f.model.execution()['wait_uses']), 1)

    def test_source_fault_windows_recover(self):
        for window in ('before_commit', 'after_commit'):
            f = self.ready.fork(); event = f.observe(True); before = f.model.snapshot()
            with self.assertRaises(v.s.SimulatedCrash): f.model.apply(event, fail_at=window)
            if window == 'before_commit': self.assertEqual(f.model.snapshot(), before)
            self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_authority_fault_windows_recover(self):
        for window in ('before_commit', 'after_commit'):
            f = self.ready.fork(); event = dict(kind='authority', envelope=dict(kind='authority', owner='authorization', event=f.b.b.envelope('revoke')))
            before = f.model.snapshot()
            with self.assertRaises(v.s.SimulatedCrash): f.model.apply(event, fail_at=window)
            if window == 'before_commit': self.assertEqual(f.model.snapshot(), before)
            self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_complete_recovery_rejects_tampered_or_duplicate_events(self):
        f = self.f; f.model.apply(f.event()); self.assertEqual(f.recover().snapshot(), f.model.snapshot())
        history = f.model.history()
        for bad in (history + [history[-1]], list(reversed(history))):
            with self.assertRaises(v.Rejection): v.Model(f.source, f.b.source, v.contract_inputs(), bad)

    def test_owned_state_and_high_water_tampering_rejected(self):
        for target in ('source', 'authority', 'bootstrap', 'claims'):
            f = self.ready.fork()
            if target == 'source': f.model._source._bytes += 1
            elif target == 'authority': f.model._authority._authority._auth._observed.clear()
            elif target == 'bootstrap': f.model._bootstrap['inputs'] = {}
            else: f.model._claims.clear()
            with self.assertRaises(v.Rejection): f.model.snapshot()

    def test_returned_views_are_detached(self):
        f = self.f; other = self.ready.fork(); before = f.model.snapshot()
        snap = f.model.snapshot(); snap['history'].clear(); f.model.execution()['runs'].clear(); f.model.prepare()['witness'].clear()
        self.assertEqual(before, f.model.snapshot())
        authority = [next(event for event in f.model.history() if event['envelope']['owner'] == owner)
                     for owner in ('authorization', 'approval')]
        # Continue before the later source observation: current authorization binds
        # the original exact source cut, and the repair must not relax that rule.
        continuation = f.event(); fresh_continue = f.model.apply(continuation)
        source = f.observe(); fresh_source = f.model.apply(source)
        revoke = dict(kind='authority', envelope=dict(kind='authority', owner='authorization', event=f.b.b.envelope('revoke')))
        fresh_authority = f.model.apply(revoke)
        before, other_before = f.model.snapshot(), other.model.snapshot()
        for reply in (fresh_continue, fresh_source, fresh_authority):
            self.assertFalse(any(reply['grants'].values()))
            self.assertIsNot(reply['grants'], v.NO_GRANTS)
            reply['grants'].update(dict.fromkeys(reply['grants'], True)); reply['native'].clear()
            self.assertEqual(f.model.snapshot(), before)
        for event in (*authority, source, continuation, revoke):
            with self.subTest(kind=event['kind'], owner=event.get('envelope', {}).get('owner')):
                reply = f.model.apply(event); expected = copy.deepcopy(reply)
                self.assertTrue(reply['historical_replay']); self.assertFalse(reply['fixture_execution_applied'])
                self.assertFalse(any(reply['grants'].values()))
                self.assertIsNot(reply['grants'], v.NO_GRANTS)
                reply['grants'].update(dict.fromkeys(reply['grants'], True))
                reply['historical_result']['grants'].update(dict.fromkeys(reply['historical_result']['grants'], True))
                reply['historical_result']['native'].clear()
                self.assertFalse(any(v.NO_GRANTS.values()))
                self.assertEqual(f.model.snapshot(), before)
                self.assertEqual(other.model.snapshot(), other_before)
                self.assertEqual(f.model.apply(event), expected)
        cross = other.model.apply(authority[0])
        self.assertTrue(cross['historical_replay']); self.assertFalse(any(cross['grants'].values()))
        denied = other.event(); denied['transition']['decision'] = None
        execution = other.model.execution(); reply = other.model.apply(denied)
        self.assertEqual(reply['native']['path'], 'B'); self.assertFalse(any(reply['grants'].values()))
        self.assertEqual(other.model.execution()['current'], execution['current'])
        self.assertEqual(other.model.execution()['wait_uses'], {})
        self.assertEqual(f.recover().snapshot(), before)

    def test_bounds_reject_before_mutation(self):
        event = self.f.event(); event['witness']['oversized'] = 'x' * (v.p.MAX_STRING + 1)
        self.refused(event, 'composite-string-limit')
        with patch.object(v.p, 'MAX_EVENTS', 0): self.refused(self.f.event(), 'history-limit')
        for owner in ('source', 'authority', 'wrapper'):
            view = dict(source={}, authority={})
            view[owner] = [None] * v.p.MAX_NODES
            with self.assertRaises(v.Rejection) as error: v.bound_state(view)
            self.assertEqual(error.exception.code, 'composite-structure-limit')
        # Each fixed segment fits separately, but their full bytes exceed the
        # single aggregate budget. Shared Python strings get no counting discount.
        segment = ['x' * 200000] * 15
        with self.assertRaises(v.Rejection) as error:
            v.bound_state(dict(source=segment, authority=segment, wrapper=segment))
        self.assertEqual(error.exception.code, 'composite-byte-limit')

    def test_inputs_scope_and_bootstrap_bindings_are_exact(self):
        f = self.f
        with self.assertRaises(v.Rejection): v.Model(f.source, f.b.source, {})
        # Exact pre-repair commitment: changed code is never silently relabelled.
        legacy_digest = 'sha256:5ff6934aa6ee660de91218e9c3bbf790512b6a8468bb30fe25c93b1e5c75fb06'
        self.assertNotEqual(v.contract_inputs()['digest'], legacy_digest)
        with self.assertRaises(v.Rejection) as error:
            v.Model(f.source, f.b.source, dict(v.contract_inputs(), digest=legacy_digest))
        self.assertEqual(error.exception.code, 'parent-contract-inputs')
        source = copy.deepcopy(f.source); source['config']['parent'] = 'child'
        with self.assertRaises(v.Rejection): v.Model(source, f.b.source, v.contract_inputs())
        with self.assertRaises(v.Rejection): v.Model(dict(f.source, snapshot={}), f.b.source, v.contract_inputs())
