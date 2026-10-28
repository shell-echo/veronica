"""Actual required-child source consumption; Handoff wait and WO are preserved."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_child_result as v

previous = sys.modules.get('validate_result_consumption')
try:
    sys.modules['validate_result_consumption'] = v.p
    relative = 'spec/contract/candidates/execution_result_consumption_v1/tests/test_result_consumption.py'
    base = v.launcher.load('_ct82_original_fixture', v.launcher.REPO / relative, v.launcher.pins.FILES[relative])
finally:
    if previous is None: sys.modules.pop('validate_result_consumption', None)
    else: sys.modules['validate_result_consumption'] = previous


class Fixture(base.Fixture):
    def __init__(self):
        self.b = base.sf.Builder()
        actor = self.b.config['actor']
        scope = v.c.reuse.Snapshot(self.b.config['lineage'], v.c.reuse.Schemas()).actor_scope(actor)
        parent = base.ef.criteria('ct82-parent', roles=[dict(role='required', required=True)])
        child = base.ef.criteria('ct82-child', roles=[], allow_no_result=False)
        for criteria in (parent, child):
            criteria['purpose'] = self.b.config['purpose']
            criteria['ref']['digest'] = v.e.digest({k: val for k, val in criteria.items() if k != 'ref'})
        machine = v.e.Machine(); self.execution_history = []
        for op, fields in [('wo.create', dict(data={'criteria': parent})), ('run.activate', {}),
                           ('run.spawn', dict(run='child', peer='root', data={'criteria': child})),
                           ('run.handoff', dict(peer='child'))]:
            request = base.ef.request(machine, op, **fields)
            request.update(actor=v.c.digest(actor), lineage=[v.c.digest(scope[k]) for k in ('business_application','client_application','tenant','principal')])
            envelope = base.ef.oracle(request)
            assert machine.apply(envelope)['path'] == 'A'
            self.execution_history.append(envelope)
        self.config = dict(scope=scope, actor=actor, workorder='work', parent='root', run='child', criteria=child['ref'], inputs=v.contract_inputs())
        self.model = v.Model(self.config, self.execution_history, self.b.config)
        self.b.body['invocation'] = self.model.invocation()
        self.output = None

    def request(self, operation, **fields):
        fields.setdefault('run', 'child')
        request = base.ef.request(self.model._execution, operation, **fields)
        request.update(actor=v.c.digest(self.config['actor']), lineage=[v.c.digest(self.config['scope'][k]) for k in ('business_application','client_application','tenant','principal')])
        return request

    def ready(self):
        self.produce(); self.step('run.request-stop'); self.observe(self.source_command())
        return self

    def sync(self):
        self.b.model = self.model._source
        self.b.operation, self.b.completion = self.b.model._operation, self.b.model._completion

    def recover(self):
        return v.Model(self.config, self.execution_history, self.b.config, self.model.history())


class ChildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bootstrap = Fixture()
        cls.ready = cls.bootstrap.fork().ready()

    def setUp(self): self.f = self.ready.fork()

    def refused(self, envelope, witness=None, code=None):
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection) as error: self.f.model.apply(envelope, witness)
        if code: self.assertEqual(error.exception.code, code)
        self.assertEqual(self.f.model.snapshot(), before)

    def unchanged_parent(self, before, after):
        self.assertEqual(after['workorder'], before['workorder'])
        self.assertEqual(after['runs']['root'], before['runs']['root'])
        self.assertEqual(after['current']['workorder:work'], before['current']['workorder:work'])
        self.assertEqual(after['current']['run:root'], before['current']['run:root'])
        self.assertEqual(after['wait_uses'], {})

    def bootstrap_refused(self, history=None, config=None, source=None):
        f = self.bootstrap
        with self.assertRaises(v.Rejection):
            v.Model(config or f.config, f.execution_history if history is None else history, source or f.b.config)

    def test_actual_child_result_close(self):
        f = self.f; before = f.model.execution(); envelope, witness = f.close()
        self.assertEqual(witness['run'], before['current']['run:child'])
        self.assertEqual(witness['criteria'], before['runs']['child']['criteria'])
        self.assertEqual(witness['content']['content_hex'], b'derived report'.hex())
        receipt = f.model._source._resolve(witness['consumption'])
        self.assertEqual(receipt['outcome'], 'conformant'); self.assertEqual(receipt['outputs'], [f.output])
        result = f.model.apply(envelope, witness)
        after = f.model.execution(); child = after['runs']['child']
        self.assertEqual(result['native']['path'], 'A')
        self.assertEqual(result['native']['successors'], [after['current']['run:child']])
        self.assertEqual((child['phase'], child['outcome']), ('closed','succeeded'))
        self.assertEqual(child['result'], v.p.result_reference(witness))
        self.assertEqual(len(after['publications']), len(before['publications'])+1)
        self.assertFalse(any(result['grants'].values())); self.assertFalse(result['native']['operation_authorized'])
        self.unchanged_parent(before, after)
        self.assertEqual(after['runs']['root']['phase'], 'waiting'); self.assertEqual(after['workorder']['phase'], 'open')

    def test_original_native_reducers_are_used(self):
        calls = []; execution, source, witness = v.e.Machine.apply, v.s.Model._execute, v.p.Model._witness
        def a(model, envelope): calls.append(envelope['request']['operation']); return execution(model, envelope)
        def b(model, envelope): calls.append(envelope['request']['action']); return source(model, envelope)
        def c(model): calls.append('ct77-witness'); return witness(model)
        with patch.object(v.e.Machine, 'apply', a), patch.object(v.s.Model, '_execute', b), patch.object(v.p.Model, '_witness', c):
            f = Fixture().ready(); envelope, proof = f.close(); f.model.apply(envelope, proof)
        for name in ('wo.create','run.spawn','run.handoff','consume','ct77-witness','run.close'): self.assertIn(name, calls)

    def test_bootstrap_shape_order_and_full_replay(self):
        history = self.bootstrap.execution_history
        normalized = v.Model(self.bootstrap.config,tuple(history),self.bootstrap.b.config)
        self.assertEqual(normalized.snapshot(),self.bootstrap.model.snapshot())
        for bad in (history[:3], history+[history[-1]], list(reversed(history))): self.bootstrap_refused(history=bad)
        bad = copy.deepcopy(history); bad[0]['snapshot'] = {}; self.bootstrap_refused(history=bad)
        self.assertEqual(self.bootstrap.model.execution()['runs']['root']['wait']['origin'], history[3]['request']['idempotency'])

    def test_bootstrap_native_denial_is_not_applied(self):
        bad = copy.deepcopy(self.bootstrap.execution_history)
        bad[2] = base.ef.oracle(bad[2]['request'], {'handling':'unresolved'})
        self.bootstrap_refused(history=bad)

    def test_bootstrap_actor_lineage_and_target_binding(self):
        for field, value in [('actor','other'),('lineage',['a','b','c','d']),('workorder','other'),('peer','other')]:
            with self.subTest(field=field):
                bad = copy.deepcopy(self.bootstrap.execution_history); bad[3]['request'][field] = value
                self.bootstrap_refused(history=bad)

    def test_config_inputs_scope_and_parent_are_exact(self):
        for field, value in [('parent','child'),('run','root'),('criteria',base.ef.entity('criteria','other')),('inputs',{}),('scope',{}),('actor',{})]:
            with self.subTest(field=field):
                config = copy.deepcopy(self.bootstrap.config); config[field] = value; self.bootstrap_refused(config=config)
        source = copy.deepcopy(self.bootstrap.b.config); source['purpose'] = 'other'
        self.bootstrap_refused(source=source)

    def test_child_requires_immutable_nonempty_result_criteria(self):
        f = self.f; self.assertFalse(f.model.execution()['runs']['child']['criteria']['allow_no_result'])
        bad = copy.deepcopy(self.bootstrap.execution_history)
        criteria = bad[2]['request']['data']['criteria']; criteria['allow_no_result'] = True
        criteria['ref']['digest'] = v.e.digest({k:val for k,val in criteria.items() if k!='ref'})
        # A genuine separately sealed native bootstrap cannot bypass the selected criteria.
        machine = v.e.Machine()
        for i, envelope in enumerate(bad):
            q = copy.deepcopy(envelope['request']); q['expected'] = machine.current()
            q['result_phases'] = base.ef.phase_request(machine.snapshot(), q['operation'], q['run'], q['peer'], q['data'])
            bad[i] = base.ef.oracle(q); self.assertEqual(machine.apply(bad[i])['path'], 'A')
        config = copy.deepcopy(self.bootstrap.config); config['criteria'] = bad[2]['request']['data']['criteria']['ref']
        with self.assertRaises(v.Rejection) as error: v.Model(config,bad,self.bootstrap.b.config)
        self.assertEqual(error.exception.code,'immutable-required-result')

    def test_handoff_must_bind_required_direct_child(self):
        for field, value in [('responsibility','optional'),('fencing',base.ef.entity('fencing','foreign'))]:
            with self.subTest(field=field):
                bad = copy.deepcopy(self.bootstrap.execution_history)
                if field == 'fencing':
                    # Change the native request without newly bound proofs/decision.
                    value = dict(bad[3]['request']['data'][field], digest='sha256:'+'0'*64)
                    bad[3]['request']['data'][field] = value
                    self.bootstrap_refused(history=bad)
                else:
                    bad[3] = base.ef.oracle(dict(bad[3]['request'], data=dict(bad[3]['request']['data'], **{field:value})))
                    self.bootstrap_refused(history=bad)

    def test_all_bootstrap_application_ids_are_reserved(self):
        f = self.f; envelope, witness = f.close()
        for old in f.execution_history:
            identity = old['request']['idempotency']
            bad = copy.deepcopy(envelope); bad['request']['idempotency'] = identity
            self.refused(bad, witness, 'reserved-bootstrap-application')
            source = f.source_command(); source['request']['idempotency'] = identity
            before = f.model.snapshot()
            with self.assertRaises(v.Rejection) as error: f.model.observe(source)
            self.assertEqual(error.exception.code, 'reserved-bootstrap-application'); self.assertEqual(f.model.snapshot(), before)

    def test_invocation_output_and_source_operation_are_bound(self):
        f = self.bootstrap.fork(); f.b.body['invocation'] = base.ef.entity('capability-invocation','foreign')
        f.b.prepare_generic_output(); before = f.model.snapshot()
        with self.assertRaises(v.Rejection): f.observe(f.b.envelope(artifacts=f.b.artifacts()))
        self.assertEqual(f.model.snapshot(), before)
        f = self.f
        for changes in ({'operation':base.ef.entity('capability-operation-revision','foreign')}, {'completion':base.ef.entity('capability-completion-decision','foreign')}):
            before = f.model.snapshot()
            with self.assertRaises(v.Rejection): f.observe(f.source_command(data=changes))
            self.assertEqual(f.model.snapshot(), before)

    def test_child_execution_target_is_not_parent(self):
        envelope, witness = self.f.close()
        for field, value in [('run','root'),('peer','root'),('workorder','other'),('actor','other')]:
            with self.subTest(field=field):
                bad = copy.deepcopy(envelope); bad['request'][field] = value; self.refused(bad, witness)

    def test_complete_witness_fields_are_exact(self):
        envelope, witness = self.f.close()
        for field in witness:
            with self.subTest(field=field):
                bad = copy.deepcopy(witness); bad[field] = None
                self.refused(envelope, bad, 'result-witness-binding')

    def test_result_reference_and_proof_cannot_be_substituted(self):
        envelope, witness = self.f.close()
        bad = copy.deepcopy(envelope); bad['request']['data']['result']['digest'] = self.f.output['subject']['digest']
        self.refused(bad, witness, 'result-reference-binding')
        bad = copy.deepcopy(envelope); bad['proofs'] = base.ef.oracle(envelope['request'])['proofs']
        self.refused(bad, witness, 'result-proof-binding')

    def test_independent_terminal_predicates_still_block(self):
        for role in ('handling','source_cuts','effects','cleanup','criteria'):
            for outcome in ('unresolved','not-satisfied'):
                with self.subTest(role=role, outcome=outcome):
                    f = self.ready.fork(); before = f.model.execution(); envelope, witness = f.close({role:outcome})
                    self.assertEqual(f.model.apply(envelope,witness)['native']['path'], 'B')
                    self.assertEqual(f.model.execution(), before)

    def test_failed_child_outcome_is_not_parent_failure(self):
        f = self.f; before = f.model.execution(); envelope, witness = f.close({'failure':'satisfied','criteria':'unresolved'})
        self.assertEqual(f.model.apply(envelope,witness)['native']['path'],'A')
        self.assertEqual(f.model.execution()['runs']['child']['outcome'],'failed')
        self.unchanged_parent(before, f.model.execution())

    def test_cancelled_child_does_not_cancel_parent(self):
        f = self.f; before = f.model.execution()
        f.step('run.record-drain', data={'reason':'cancel','mode':'control','cancellation_source':None})
        envelope,witness = f.close({'criteria':'unresolved'}); self.assertEqual(f.model.apply(envelope,witness)['native']['path'],'A')
        self.assertEqual(f.model.execution()['runs']['child']['outcome'],'cancelled')
        self.unchanged_parent(before, f.model.execution())

    def test_missing_partial_and_unknown_outputs_do_not_close(self):
        for mode in ('missing','partial','unknown'):
            with self.subTest(mode=mode):
                f = self.bootstrap.fork(); f.b.prepare_generic_output(); f.observe(f.b.envelope(artifacts=f.b.artifacts()))
                outputs = []
                if mode != 'missing':
                    f.output = f.b.materialize_generic_output(partial=mode=='partial'); outputs = [f.output]
                f.b.observations.append(f.b.semantic('unknown' if mode=='unknown' else 'satisfied', outputs=outputs))
                f.b.physical(); f.observe(f.source_command('decide',data={'outputs':outputs}))
                f.step('run.request-stop'); f.observe(f.source_command(data={'outputs':outputs}))
                with self.assertRaises(v.Rejection): f.model.witness()
                self.assertEqual(f.model.execution()['runs']['child']['phase'],'stopping')

    def test_late_conflict_blocks_close(self):
        f = self.f; envelope,witness = f.close()
        f.b.observations.append(f.b.semantic('failed',[f.output],'ct82-late-negative')); f.observe(f.source_command())
        before = f.model.execution(); self.refused(envelope,witness)
        self.assertEqual(len(f.model._source._observations[v.c.key(f.b.operation)]),2)
        self.assertEqual(f.recover().snapshot(),f.model.snapshot()); self.unchanged_parent(before,f.model.execution())

    def test_postclose_conflict_does_not_resume_parent(self):
        f = self.f; envelope,witness = f.close(); f.model.apply(envelope,witness); f.sync(); before = f.model.execution()
        f.b.observations.append(f.b.semantic('failed',[f.output],'ct82-postclose')); f.observe(f.source_command())
        self.assertEqual(f.model.execution(),before); self.assertEqual(f.recover().snapshot(),f.model.snapshot())
        self.assertTrue(f.model.apply(envelope,witness)['historical_replay'])
        self.assertEqual(f.model.execution()['runs']['root']['phase'],'waiting')
        last = f.model._source._resolve(f.model._source._head)
        self.assertEqual(f.model._source._resolve(last['decision'])['outcome'],'unresolved')

    def test_completion_requires_fresh_consume_and_stop_decision(self):
        f = self.bootstrap.fork(); before = f.model.execution(); f.produce()
        self.assertEqual(f.model.execution(),before)
        self.assertEqual(f.step('run.request-stop',{'criteria':'unresolved'})['native']['path'],'B')
        self.assertEqual(f.model.execution(),before)
        f.step('run.request-stop')
        with self.assertRaises(v.Rejection): f.model.witness()
        f.observe(f.source_command()); self.assertEqual(f.model.witness()['completion'],f.b.completion)

    def test_close_failure_windows(self):
        f = self.f; envelope,witness = f.close(); before = f.model.snapshot()
        with self.assertRaises(v.s.SimulatedCrash) as error: f.model.apply(envelope,witness,fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertEqual(f.model.snapshot(),before)
        with self.assertRaises(v.s.SimulatedCrash) as error: f.model.apply(envelope,witness,fail_at='after_commit')
        self.assertTrue(error.exception.committed); after = f.model.snapshot()
        self.assertTrue(f.model.apply(envelope,witness)['historical_replay']); self.assertEqual(f.model.snapshot(),after)
        self.assertEqual(f.recover().snapshot(),after)

    def test_source_failure_windows(self):
        f = self.f; envelope = f.source_command(); before = f.model.snapshot()
        with self.assertRaises(v.s.SimulatedCrash) as error: f.model.observe(envelope,fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertEqual(f.model.snapshot(),before)
        with self.assertRaises(v.s.SimulatedCrash) as error: f.model.observe(envelope,fail_at='after_commit')
        self.assertTrue(error.exception.committed); f.sync(); after = f.model.snapshot()
        self.assertTrue(f.model.observe(envelope)['historical_replay']); self.assertEqual(f.model.snapshot(),after)
        self.assertEqual(f.recover().snapshot(),after)

    def test_complete_recovery_uses_original_bootstrap_and_history(self):
        f = self.f; envelope,witness = f.close(); f.model.apply(envelope,witness)
        recovered = f.recover(); self.assertEqual(recovered.snapshot(),f.model.snapshot())
        self.assertEqual(recovered._execution_history,f.execution_history)
        for bad in (f.model.history()+f.model.history()[-1:],list(reversed(f.model.history()))):
            with self.assertRaises(v.Rejection): v.Model(f.config,f.execution_history,f.b.config,bad)

    def test_tampered_state_baseline_and_recovery_event_fail(self):
        f = self.f
        for field in ('_reserved','_parent_fact','_execution_history'):
            with self.subTest(field=field):
                other = f.fork(); getattr(other.model,field).clear()
                with self.assertRaises(v.Rejection): other.model.snapshot()
        other = f.fork(); other.model._execution._state['runs']['root']['wait'] = None
        with self.assertRaises(v.Rejection): other.model.snapshot()
        history = f.model.history(); history[-1]['envelope']['request']['data']['outputs'] = []
        with self.assertRaises(v.Rejection): v.Model(f.config,f.execution_history,f.b.config,history)

    def test_detached_results_and_historical_non_grants(self):
        f = self.f; envelope,witness = f.close(); result=f.model.apply(envelope,witness); before=f.model.snapshot()
        result['native']['successors'].clear(); witness.clear(); f.model.history().clear(); f.model.snapshot()['reserved'].clear()
        self.assertEqual(f.model.snapshot(),before)
        original = f.model.history()[-1]; replay = f.model.apply(original['envelope'],original['witness'])
        self.assertTrue(replay['historical_replay']); self.assertFalse(any(replay['grants'].values()))
        bad = copy.deepcopy(original['envelope']); bad['proofs'][0]['status']='unresolved'
        self.refused(bad,original['witness'],'application-payload-conflict')

    def test_parent_new_slot_and_reopen_actions_are_outside_profile(self):
        f=self.f
        for op,fields in [('run.continue-wait',dict(run='root')),('run.spawn',dict(run='another',peer='root')),
                          ('wo.close',dict(run='root')),('run.activate',{})]:
            with self.subTest(op=op): self.refused(base.ef.oracle(f.request(op,**fields)),code='child-execution-profile')
        envelope,witness=f.close(); f.model.apply(envelope,witness)
        self.refused(base.ef.oracle(f.request('run.activate')),code='child-execution-profile')

    def test_whole_tree_expected_cut_is_required(self):
        f=self.f; envelope,witness=f.close(); q=copy.deepcopy(envelope['request'])
        q['expected']=[x for x in q['expected'] if x['id']!='root']
        bad=base.ef.oracle(q); bad['proofs']=[v.p.results_proof(q,witness) if x['role']=='results' else x for x in bad['proofs']]
        bad['decision']['inputs']=[x['ref'] for x in bad['proofs']]; base.ef.seal_decision(bad)
        before=f.model.execution(); result=f.model.apply(bad,witness)['native']
        self.assertEqual(result['path'],'B'); self.assertEqual(result['successors'],[]); self.assertEqual(f.model.execution(),before)

    def test_budgets_charge_baseline_and_reject_before_mutation(self):
        f=self.f
        self.assertGreaterEqual(f.model._bytes,sum(v.p.bounded(x) for x in f.execution_history))
        envelope,witness=f.close(); bad=copy.deepcopy(witness); bad['extra']='x'*(v.p.MAX_STRING+1)
        self.refused(envelope,bad,'composite-string-limit')
        bad=copy.deepcopy(witness); bad['extra']=[None]*v.p.MAX_NODES
        self.refused(envelope,bad,'composite-structure-limit')
