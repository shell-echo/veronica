"""CT87 real CT86 root result / fixed closed subtree / native WO propagation."""
import copy
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_tree_workorder_result as v


def fixture():
    old = {key: sys.modules.get(key) for key in ('run', 'validate_parent_result')}
    try:
        sys.modules['run'] = v.b.launcher; sys.modules['validate_parent_result'] = v.b
        path = 'spec/contract/candidates/parent_own_result_v1/tests/test_parent_result.py'
        return v.launcher.load('_ct87_root_fixture', v.launcher.REPO / path, v.launcher.pins.FILES[path])
    finally:
        for key, value in old.items():
            if value is None: sys.modules.pop(key, None)
            else: sys.modules[key] = value


base = fixture()
auth = base.t.auth


class Fixture:
    def __init__(self, outcome='succeeded'):
        origin = base.Fixture().produce()
        assert origin.stop(data={'reason': 'failure'} if outcome == 'failed' else None)['native']['path'] == 'A'
        origin.observe(origin.source_command())
        assert origin.model.apply(origin.event())['native']['path'] == 'A'
        self.args = dict(origin.args, inputs=v.contract_inputs())
        self.model = v.Model(**self.args, history=origin.model.history())
        assert self.model.execution() == origin.model.execution()
        self.b, self.output, self.counter = origin.b, origin.output, 0
        self.sync()
        origin.parent.b.b.now = 50
        self.revoke = dict(kind='authority', envelope=dict(kind='authority', owner='authorization', event=origin.parent.b.b.envelope('revoke')))

    sync = base.Fixture.sync
    source_command = base.Fixture.source_command
    observe = base.Fixture.observe

    def fork(self):
        a = self.model._authority._authority
        schemas = [self.model._source._source.schemas, self.model._source._execution.schemas,
                   self.model._parent_source.schemas, self.model._authority._machine.schemas,
                   a.schemas, a._auth.schemas, a._auth._commercial.schemas,
                   a._auth._commercial._lineage._schemas, self.b.artifact_model.schemas]
        return copy.deepcopy(self, {id(x): x for x in schemas})

    def event(self, overrides=None, **fields):
        self.counter += 1; fields.setdefault('identity', 'ct87-workorder-' + str(self.counter))
        request = auth.normalize(auth.x.request(self.model._authority._machine, 'wo.close', **fields))
        witness = self.model.workorder_witness(); envelope = auth.x.oracle(request, overrides)
        envelope['proofs'] = [v.workorder_results_proof(request, witness) if x['role'] == 'results' else x for x in envelope['proofs']]
        envelope['decision']['inputs'] = [x['ref'] for x in envelope['proofs']]; auth.x.seal_decision(envelope)
        return dict(kind='workorder', transition=dict(kind='transition', execution=envelope, database=None,
                    decision=None, command=None, now=max(30, self.model._authority._now + 1)), witness=witness)

    def recover(self): return v.Model(**self.args, history=self.model.history())


class TreeWorkOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.closed = Fixture(); cls.ready = cls.closed.fork(); cls.ready.observe(cls.ready.source_command())
        cls.failed = Fixture('failed'); cls.failed.observe(cls.failed.source_command())

    def setUp(self): self.f = self.ready.fork()

    def refused(self, event, code=None):
        before = self.f.model.snapshot()
        with self.assertRaises(v.Rejection) as err: self.f.model.apply(event)
        if code: self.assertEqual(err.exception.code, code)
        self.assertEqual(before, self.f.model.snapshot())

    def reseal(self, event):
        envelope = event['transition']['execution']; q = envelope['request']
        overrides = {x['role']: x['status'] for x in envelope['proofs']}
        native = auth.x.oracle(q, overrides)
        native['proofs'] = [v.workorder_results_proof(q, event['witness']) if x['role'] == 'results' else x for x in native['proofs']]
        native['decision']['inputs'] = [x['ref'] for x in native['proofs']]; auth.x.seal_decision(native)
        event['transition']['execution'] = native

    def test_succeeded_tree_workorder_propagation(self):
        f = self.f; before = f.model.execution(); event = f.event(); calls = []
        native, consume = v.e.Machine.apply, v.b.b.n.Model.apply
        def apply(obj, envelope): calls.append(envelope['request']['operation']); return native(obj, envelope)
        def transition(obj, envelope): calls.append('ct58-consume'); return consume(obj, envelope)
        with patch.object(v.e.Machine, 'apply', apply), patch.object(v.b.b.n.Model, 'apply', transition): result = f.model.apply(event)
        after = f.model.execution()
        self.assertEqual(calls, ['ct58-consume', 'wo.close']); self.assertEqual(result['native']['path'], 'A')
        self.assertEqual(after['workorder']['phase'], 'closed'); self.assertEqual(after['workorder']['outcome'], 'succeeded')
        self.assertEqual(after['runs'], before['runs']); self.assertEqual(after['wait_uses'], before['wait_uses'])
        self.assertEqual(len(after['publications']), len(before['publications']) + 1)
        self.assertEqual(result['native']['successors'], [after['current']['workorder:work']])
        self.assertEqual(len(event['witness']['tree_cut']), 2); self.assertEqual(len(event['witness']['current']), 3)
        self.assertFalse(any(result['grants'].values()))

    def test_failed_root_outcome_is_propagated(self):
        f = self.failed.fork(); before = f.model.execution()
        result = f.model.apply(f.event({'criteria': 'unresolved', 'failure': 'satisfied'}))
        self.assertEqual(result['native']['path'], 'A'); self.assertEqual(f.model.execution()['workorder']['outcome'], 'failed')
        self.assertEqual(f.model.execution()['runs'], before['runs'])
        self.assertEqual(f.model.execution()['runs']['child']['outcome'], 'succeeded')

    def test_original_ct86_replay_and_new_inputs_are_charged(self):
        f = self.f; old = v.b.Model(**dict(f.args, inputs=v.b.contract_inputs()), history=f.model.history())
        self.assertEqual(old.execution(), f.model.execution())
        self.assertEqual(f.model._bytes, old._bytes + v.p.bounded(v.contract_inputs()))
        self.assertEqual(old.history(), f.model.history())
        self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_unclosed_root_cannot_propagate(self):
        f = self.closed
        history=f.model.history(); close_index=next(i for i,x in enumerate(history) if x['kind']=='execution' and x['transition']['execution']['request']['operation']=='run.close')
        for prefix in (history[:2], history[:close_index]):
            model = v.Model(**f.args, history=prefix)
            with self.assertRaises(v.Rejection) as err: model.workorder_witness()
            self.assertEqual(err.exception.code, 'closed-root-required')

    def test_missing_post_root_consume_blocks(self):
        with self.assertRaises(v.Rejection) as err: self.closed.model.workorder_witness()
        self.assertEqual(err.exception.code, 'post-root-consume-required')

    def test_historical_pre_close_consume_is_not_fresh(self):
        f = self.closed.fork(); event = [x for x in f.model.history() if x['kind']=='parent-source'][-1]
        before = f.model.snapshot(); result = f.model.apply(event)
        self.assertTrue(result['historical_replay']); self.assertEqual(f.model.snapshot(), before)
        with self.assertRaises(v.Rejection) as err: f.model.workorder_witness()
        self.assertEqual(err.exception.code, 'post-root-consume-required')

    def test_late_source_conflict_blocks_old_witness(self):
        f = self.f; old = f.event(); terminal = f.model.execution()
        f.b.observations.append(f.b.semantic('failed', [f.output], 'ct87-late-conflict')); f.observe(f.source_command())
        self.assertEqual(f.model.execution(), terminal)
        self.refused(old, 'current-consume-conformant')
        self.assertEqual(f.recover().snapshot(), f.model.snapshot())

    def test_unknown_denied_or_expired_source_blocks(self):
        for changes in (dict(outcomes={'sources':'refuse'}),dict(outcomes={'semantics':'unknown'}),dict(now=1001)):
            f = self.ready.fork(); terminal = f.model.execution(); f.observe(f.source_command(**changes))
            with self.assertRaises(v.Rejection): f.model.workorder_witness()
            self.assertEqual(f.model.execution(), terminal)

    def test_changed_completion_cannot_relabel_root_result(self):
        f = self.f; terminal = f.model.execution(); f.observe(f.source_command('decide')); f.observe(f.source_command())
        with self.assertRaises(v.Rejection) as err: f.model.workorder_witness()
        self.assertEqual(err.exception.code, 'root-source-current'); self.assertEqual(f.model.execution(), terminal)

    def test_artifact_and_partial_proof_refuse_without_mutation(self):
        for kind in ('missing', 'partial'):
            self.f = self.ready.fork(); envelope = self.f.source_command()
            if kind=='missing':envelope['artifacts']=None
            else:envelope['request']['data']['outputs'][0]['partial']=True
            self.refused(dict(kind='parent-source',envelope=envelope))
        self.f=self.ready.fork();f=self.f;ab=f.b.artifact_builder;previous=ab.source
        prior=copy.deepcopy(next(x['payload'] for x in ab.records if x['ref']==previous))
        new=ab.add_source(b'new parent content',name=previous['id'],previous=previous)
        index=next(i for i,x in enumerate(ab.records) if x['ref']==new)
        payload=copy.deepcopy(ab.records[index]['payload']);payload.update(producer=prior['producer'],lineage=prior['lineage'])
        row=v.c.record('source',new['id'],payload,new['revision']);ab.records[index]=row
        ab.current=[row['ref'] if x==new else x for x in ab.current];ab.source=row['ref']
        promoted=f.b.artifact_model.apply(ab.envelope(target=f.output['target'],expected=f.output['subject']))
        self.assertNotEqual(promoted['subject'],f.output['subject'])
        self.refused(dict(kind='parent-source',envelope=f.source_command()),'stale-reference')

    def test_witness_binds_all_root_tree_and_source_fields(self):
        event = self.f.event()
        for key in ('version','inputs','execution_base','workorder','root','tree_cut','current','outcome','result','criteria',
                    'wait_uses','actor','scope','source_scope','invocation','root_close','root_request','root_decision',
                    'root_result_witness','current_command','current_consumption','current_journal'):
            bad=copy.deepcopy(event);bad['witness'][key]=None
            with self.subTest(key=key):self.refused(bad,'workorder-witness-binding')

    def test_results_predicate_and_child_substitution_rejected(self):
        event=self.f.event();event['witness']['result']=self.f.model.execution()['runs']['child']['result']
        self.refused(event,'workorder-witness-binding')
        event=self.f.event();env=event['transition']['execution']
        next(x for x in env['proofs'] if x['role']=='results')['ref']['id']='wrong-results'
        auth.x.seal_decision(env);self.refused(event,'workorder-results-proof-binding')

    def test_target_actor_lineage_and_peer_are_exact(self):
        for key,value in [('run','child'),('workorder','other'),('peer','child'),('actor','foreign'),('lineage',['other']*4)]:
            event=self.f.event();event['transition']['execution']['request'][key]=value;self.reseal(event)
            self.refused(event)

    def test_independent_terminal_predicates_keep_native_b(self):
        for selected in (self.ready,self.failed):
            roles=('handling','effects','cleanup','failure','source_cuts')+ (('criteria',) if selected is self.ready else ())
            for role in roles:
                f=selected.fork();before=f.model.execution();result=f.model.apply(f.event({role:'unresolved'}))
                self.assertEqual(result['native']['path'],'B');self.assertEqual(result['native']['successors'],[])
                self.assertEqual(f.model.execution()['current'],before['current'])
                self.assertEqual(f.model.execution()['publications'],before['publications'])

    def test_late_independent_failure_does_not_rewrite_success(self):
        f=self.f;before=f.model.execution();result=f.model.apply(f.event({'failure':'satisfied'}))
        self.assertEqual(result['native']['path'],'B');self.assertEqual(f.model.execution()['current'],before['current'])
        self.assertEqual(f.model.execution()['runs']['root']['outcome'],'succeeded')

    def test_convergence_after_revoke_still_requires_handling(self):
        f=self.f;f.model.apply(f.revoke);before=f.model.execution()
        result=f.model.apply(f.event({'handling':'unresolved'}));self.assertEqual(result['native']['path'],'B')
        self.assertEqual(f.model.execution()['current'],before['current'])
        result=f.model.apply(f.event());self.assertEqual(result['native']['path'],'A');self.assertFalse(any(result['grants'].values()))

    def test_native_compares_each_of_three_current_facts(self):
        for kind,identity in [('workorder','work'),('run','root'),('run','child')]:
            f=self.ready.fork();event=f.event();before=f.model.execution()
            next(x for x in event['transition']['execution']['request']['expected'] if x['kind']==kind and x['id']==identity)['revision']='999'
            self.reseal(event);result=f.model.apply(event)
            self.assertEqual(result['native']['path'],'B');self.assertEqual(f.model.execution()['current'],before['current'])
        f=self.ready.fork();event=f.event();before=f.model.execution()
        q=event['transition']['execution']['request'];q['expected']=[x for x in q['expected'] if x['id']!='child']
        self.reseal(event);self.assertEqual(f.model.apply(event)['native']['path'],'B')
        self.assertEqual(f.model.execution()['current'],before['current'])

    def test_denial_replay_is_stable_new_identity_can_close(self):
        f=self.f;event=f.event({'criteria':'unresolved'});before=f.model.execution()
        self.assertEqual(f.model.apply(event)['native']['path'],'B');self.assertTrue(f.model.apply(event)['historical_replay'])
        self.assertEqual(f.model.execution()['current'],before['current'])
        bad=copy.deepcopy(event);bad['transition']['now']+=1;self.refused(bad,'application-payload-conflict')
        self.assertEqual(f.model.apply(f.event())['native']['path'],'A')

    def test_shared_id_namespace_and_bootstrap_reservations(self):
        for identity in (self.f.model.history()[-1]['envelope']['request']['idempotency'],sorted(self.f.model._reserved)[0]):
            event=self.f.event(identity=identity);self.refused(event)
        event=self.f.event();self.f.model.apply(event);before=self.f.model.snapshot()
        self.assertTrue(self.f.model.apply(event)['historical_replay']);self.assertEqual(self.f.model.snapshot(),before)

    def test_failure_windows_and_recovery(self):
        for kind in ('source','workorder'):
            for window in ('before_commit','after_commit'):
                f=self.ready.fork();event=f.event() if kind=='workorder' else dict(kind='parent-source',envelope=f.source_command())
                before=f.model.snapshot()
                with self.assertRaises(v.s.SimulatedCrash) as err:f.model.apply(event,fail_at=window)
                self.assertEqual(err.exception.committed,window=='after_commit')
                if window=='before_commit':self.assertEqual(f.model.snapshot(),before)
                f.model=f.recover();result=f.model.apply(event)
                self.assertEqual(result['historical_replay'],window=='after_commit')

    def test_closed_recovery_and_post_close_adverse_knowledge(self):
        f=self.f;event=f.event();f.model.apply(event);before=f.model.execution()
        f.b.observations.append(f.b.semantic('failed',[f.output],'ct87-post-close-conflict'));f.observe(f.source_command())
        self.assertEqual(f.model.execution(),before);self.assertTrue(f.model.apply(event)['historical_replay'])
        self.assertEqual(f.recover().snapshot(),f.model.snapshot())
        with self.assertRaises(v.Rejection) as err:f.model.workorder_witness()
        self.assertEqual(err.exception.code,'closed-root-required')

    def test_inputs_and_complete_history_are_required(self):
        f=self.f
        for changes in (dict(inputs={}),dict(source=dict(f.args['source'],snapshot={}))):
            with self.assertRaises(v.Rejection):v.Model(**dict(f.args,**changes),history=f.model.history())
        history=f.model.history()
        for bad in (history+[history[-1]],list(reversed(history))):
            with self.assertRaises(v.Rejection):v.Model(**f.args,history=bad)

    def test_returned_views_and_nested_replays_are_detached(self):
        f=self.f;other=self.ready.fork();before=f.model.snapshot()
        f.model.workorder_witness().clear();f.model.history().clear();f.model.snapshot()['workorder_inputs'].clear();f.model.execution()['runs'].clear()
        self.assertEqual(f.model.snapshot(),before)
        source=dict(kind='parent-source',envelope=f.source_command());authority=f.revoke
        replies=[f.model.apply(source),f.model.apply(authority)];event=f.event();replies.append(f.model.apply(event))
        after=f.model.snapshot();other_before=other.model.snapshot()
        for action in (source,authority,event):
            reply=f.model.apply(action);expected=copy.deepcopy(reply);replies.append(reply)
            reply['historical_result']['grants'].update(dict.fromkeys(reply['historical_result']['grants'],True));reply['historical_result']['native'].clear()
            self.assertEqual(f.model.apply(action),expected)
        for reply in replies:
            reply['grants'].update(dict.fromkeys(reply['grants'],True))
            if 'native' in reply:reply['native'].clear()
        self.assertFalse(any(v.b.NO_GRANTS.values()));self.assertFalse(any(v.b.b.NO_GRANTS.values()))
        self.assertEqual(f.model.snapshot(),after);self.assertEqual(other.model.snapshot(),other_before)

    def test_journal_and_four_segment_budgets(self):
        event=self.f.event();event['witness']['large']='x'*(v.p.MAX_STRING+1);self.refused(event,'composite-string-limit')
        with patch.object(v.p,'MAX_EVENTS',0):self.refused(self.f.event(),'history-limit')
        for key in ('source','authority','parent_source','wrapper'):
            view=dict(source={},authority={},parent_source={});view[key]=[None]*v.p.MAX_NODES
            with self.assertRaises(v.Rejection):v.b.bound_state(view)
        segment=['x'*200000]*15
        with self.assertRaises(v.Rejection):v.b.bound_state(dict(source=segment,authority=segment,parent_source=segment))

    def test_owned_inputs_and_cached_state_tampering_rejected(self):
        for target in ('inputs','parent_source','authority','bootstrap','claims'):
            f=self.ready.fork()
            if target=='inputs':f.model._workorder_inputs.clear()
            elif target=='parent_source':f.model._parent_source._guard_heads.clear()
            elif target=='authority':f.model._authority._authority._auth._observed.clear()
            elif target=='bootstrap':f.model._bootstrap.clear()
            else:f.model._claims.clear()
            with self.assertRaises(v.Rejection):f.model.snapshot()

    def test_original_entry_and_unselected_operations_stay_closed(self):
        f=self.f;event=f.event();old=v.b.Model(**dict(f.args,inputs=v.b.contract_inputs()),history=f.model.history())
        with self.assertRaises(v.Rejection):old.apply(event)
        for operation in ('wo.record-convergence','run.close','run.activate'):
            bad=f.event();bad['transition']['execution']=auth.x.oracle(auth.normalize(auth.x.request(f.model._authority._machine,operation,identity='ct87-forbidden-'+operation)))
            self.refused(bad,'workorder-operation-profile')
        for change in ({'extra':{}},{'transition':{}},{'kind':'future-workorder'}):
            bad=f.event();bad.update(change);self.refused(bad)


if __name__=='__main__':unittest.main()
