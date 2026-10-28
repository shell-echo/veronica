"""Real fixed-tree owners and native node reads; no synthetic joint permits."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_tree_observation as v

previous, paths = sys.modules.get('validate_workorder_observation'), list(sys.path)
try:
    sys.modules['validate_workorder_observation'] = v.w
    relative = 'spec/contract/candidates/workorder_observation_v1/tests/test_workorder_observation.py'
    base = v.launcher.load('_ct80_parent_fixture', v.launcher.REPO / relative, v.launcher.pins.FILES[relative])
finally:
    sys.path[:] = paths
    if previous is None: sys.modules.pop('validate_workorder_observation', None)
    else: sys.modules['validate_workorder_observation'] = previous


def node_envelope(model, view, identity, outcomes=None, cursor=None):
    view = copy.deepcopy(view)
    if cursor is not None: view['request']['cursor'] = copy.deepcopy(cursor)
    wo = identity == 'workorder'
    db = v.w.Database(view['database'], v.w.Schemas()) if wo else v.c.Database(view['database'], v.c.Schemas())
    refs = []
    for role, issuer in v.c.roles(view['request']):
        row = v.c.record('predicate', 'ct80:' + identity + ':' + role, dict(role=role, issuer=issuer,
            request_digest=v.c.digest(view['request']), inputs_digest=v.c.digest(db.closure(view['request'])),
            upstream=copy.deepcopy(refs), outcome=(outcomes or {}).get(role, 'permit')))
        view['database']['records'].append(row); view['database']['current'].append(row['ref']); refs.append(row['ref'])
    envelope = dict(view, proofs=refs)
    return v.w.bind_reconnect(envelope, model) if wo else v.b.bind_reconnect(envelope, model, identity)


class Fixture(base.Fixture):
    def __init__(self, operation='wo.begin-termination', optional=False):
        original = base.base.ct58.x.request
        def request(machine, operation, **kwargs):
            if optional and operation == 'run.spawn': kwargs['data'] = dict(kwargs.get('data') or {}, role='optional')
            return original(machine, operation, **kwargs)
        with patch.object(base.base.ct58.x, 'request', side_effect=request):
            super().__init__(operation=operation, children=True)
        self.tree_inputs = v.contract_inputs()
        self.m = v.Model(self.execution_input, self.database, self.config, self.inputs, self.tree_inputs)
        self.publication.m = self.m._publication

    def tree_envelope(self, outcomes=None, cursors=None):
        view = self.m.tree_view(); outcomes, cursors = outcomes or {}, cursors or {}
        request=view['authorization']['request'];refs=[];records=[]
        dependencies=list(v.c.walk_refs(request))
        for role,issuer in v.c.roles(request):
            row=v.c.record('predicate','ct80:group:'+role,dict(role=role,issuer=issuer,
                request_digest=v.c.digest(request),inputs_digest=v.c.digest(dependencies),
                upstream=copy.deepcopy(refs),outcome=outcomes.get('tree',{}).get(role,'permit')))
            refs.append(row['ref']);records.append(row)
        authorization=dict(request=request,database=dict(records=records,current=refs),proofs=refs)
        return dict(version=view['version'], cut=view['cut'],authorization=authorization,
            workorder=node_envelope(self.m, view['workorder'], 'workorder', outcomes.get('workorder'), cursors.get('workorder')),
            runs=[dict(run=row['run'], envelope=node_envelope(self.m, row['view'], row['run'],
                outcomes.get(row['run']), cursors.get(row['run']))) for row in view['runs']])

    def consume_all(self):
        entries=[copy.deepcopy(row['entry']) for row in self.m._published.values()
                 if v.c.key(row['entry']) not in self.m._publication._finals]
        for entry in entries: self.consume(entry)

    def recover(self):
        result = self.fork()
        result.m = v.Model(self.execution_input, self.database, self.config, self.inputs, self.tree_inputs, self.m.history())
        result.publication.m = result.m._publication
        return result


class TreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = Fixture()
        cls.started = cls.initial.fork(); cls.started.attempt()
        cls.ready = cls.started.fork(); cls.ready.consume_all()

    def setUp(self): self.b = self.ready.fork()

    def observed(self, b=None, envelope=None):
        b = b or self.b; before = b.m._state()
        result = b.m.reconnect_tree(envelope or b.tree_envelope())
        self.assertEqual(result['disposition'], 'observed'); self.assertTrue(result['fixture_tree_observation_current'])
        state = b.m._execution._machine.snapshot(); rows={v.c.key(row['ref']):row for row in state['history']}
        refs=[state['current'][key] for key in ('workorder:work','run:root','run:child')]
        projected=[b.m._workorder_map[v.c.key(refs[0])]]+[b.m._projection['execution_map'][v.c.key(ref)] for ref in refs[1:]]
        self.assertEqual(result['sources'],projected); self.assertEqual(result['workorder'],rows[v.c.key(refs[0])])
        projection_rows={v.c.key(row['ref']):row for row in b.m._projection['records']}
        self.assertEqual([row['projection'] for row in result['runs']],[projection_rows[v.c.key(ref)] for ref in projected[1:]])
        self.assertEqual(result['cut_digest'],v.c.digest(result['cut']))
        self.assertTrue(v.p.same_state(before,b.m._state()))
        for key in v.NO_GRANTS:
            if key != 'fixture_tree_observation_current': self.assertFalse(result[key],key)
        return result

    def rejected(self, envelope, code=None, b=None):
        b=b or self.b;before=b.m._state()
        with self.assertRaises(v.ERRORS) as caught:b.m.reconnect_tree(envelope)
        if code:self.assertEqual(caught.exception.code,code)
        self.assertTrue(v.p.same_state(before,b.m._state()))

    def unresolved(self,b):
        before=b.m._state(); result=b.m.reconnect_tree(b.tree_envelope())
        self.assertEqual(result['disposition'],'unresolved');self.assertEqual(result['reason'],'tree-publication-gap')
        for key in ('cut','sources','workorder','runs'):self.assertIsNone(result[key])
        self.assertFalse(result['fixture_tree_observation_current']);self.assertTrue(result['gaps'])
        self.assertTrue(v.p.same_state(before,b.m._state()))
        return result

    def test_actual_joint_tree_current(self):
        self.observed(self.initial.fork()); result=self.observed()
        self.assertEqual(result['cut']['topology'],dict(workorder='work',root='root',child='child'))
        self.assertEqual(result['workorder']['payload']['fact']['phase'],'closing')
        self.assertEqual([r['projection']['payload']['phase'] for r in result['runs']],['stopping','ready'])

    def test_later_denial_is_not_hidden_by_workorder_gap(self):
        b=self.started.fork(); self.unresolved(b)
        for node in ('root','child'):
            for outcome in ('refuse','unknown'):
                with self.subTest(node=node,outcome=outcome):
                    self.rejected(b.tree_envelope(outcomes={node:{'authorization':outcome}}),b=b)

    def test_workorder_only_successor_blocks_joint_read(self):
        b=self.b; old=b.tree_envelope(); b.next('wo.record-convergence')
        self.assertEqual(b.m.reconnect(b.reconnect_event('root'),'root')['disposition'],'observed')
        self.assertEqual(b.m.reconnect(b.reconnect_event('child'),'child')['disposition'],'observed')
        self.rejected(old,'tree-current-cut');self.unresolved(b);b.consume_all();self.observed()

    def test_run_only_successor_needs_its_own_receipt(self):
        b=Fixture('run.await');old=b.tree_envelope();b.attempt()
        self.assertEqual(b.m.reconnect_workorder(b.envelope())['disposition'],'observed')
        self.rejected(old,'tree-current-cut',b);self.unresolved(b);b.consume_all();self.observed(b)

    def test_each_native_validator_is_called(self):
        calls=[];wo,run=v.w.Model.reconnect_workorder,v.w.Model.reconnect
        def workorder(model,e):calls.append('workorder');return wo(model,e)
        def agent(model,e,runid='root'):calls.append(runid);return run(model,e,runid)
        with patch.object(v.w.Model,'reconnect_workorder',workorder),patch.object(v.w.Model,'reconnect',agent):self.observed()
        self.assertEqual(calls,['workorder','root','child'])

    def test_all_three_nodes_are_required_in_exact_order(self):
        original=self.b.tree_envelope();runs=original['runs']
        for values in ([],runs[:1],runs[1:],list(reversed(runs)),[runs[0],runs[0]],runs+runs):
            with self.subTest(values=values):
                bad=copy.deepcopy(original);bad['runs']=copy.deepcopy(values);self.rejected(bad,'tree-coverage')

    def test_optional_result_child_remains_part_of_tree(self):
        b=Fixture(optional=True);b.attempt();b.consume_all();self.observed(b)
        root=b.m._execution._machine.snapshot()['runs']['root']
        self.assertEqual(root['children'],{'optional':'child'})
        self.assertFalse(next(role for role in root['criteria']['child_roles'] if role['role']=='optional')['required'])
        bad=b.tree_envelope();bad['runs']=bad['runs'][:1];self.rejected(bad,'tree-coverage',b)

    def test_foreign_actor_or_scope_cannot_be_substituted(self):
        original=self.b.tree_envelope()
        for field,value in [('actor',{}),('scope',{}),('topology',dict(workorder='foreign',root='root',child='child'))]:
            with self.subTest(field=field):
                bad=copy.deepcopy(original);bad['cut'][field]=value;self.rejected(bad,'tree-current-cut')
        for node in ['workorder',0,1]:
            bad=copy.deepcopy(original);env=bad[node] if node=='workorder' else bad['runs'][node]['envelope']
            env['request']['actor']=base.base.ct07.ext('actor','foreign');self.rejected(bad)

    def test_every_tree_cut_member_is_exact(self):
        original=self.b.tree_envelope()
        for key in original['cut']:
            with self.subTest(key=key):
                bad=copy.deepcopy(original);bad['cut'][key]=None;self.rejected(bad,'tree-current-cut')

    def test_full_current_source_rows_are_bound(self):
        result=self.observed();state=self.b.m._execution._machine.snapshot()
        refs=[state['current'][key] for key in ('workorder:work','run:root','run:child')]
        native={v.c.key(row['ref']):row for row in state['history']};rows=[native[v.c.key(ref)] for ref in refs]
        for actual,commitment in zip(rows,result['cut']['sources']):
            self.assertEqual(commitment['source'],actual['ref'])
            self.assertEqual(commitment['canonical_digest'],v.c.digest(actual))
            self.assertEqual(commitment['byte_length'],len(v.c.common.canonical_json(actual)))
        for row in result['runs']:
            self.assertEqual(set(row),{'run','projection'})
            self.assertFalse(set(row['projection']['payload']) & {'grant','accounting','criteria','result','children','parent'})
        bad=self.b.tree_envelope();bad['cut']['sources'][2]['canonical_digest']='sha256:'+'0'*64
        self.rejected(bad,'tree-current-cut')

    def test_node_envelopes_cannot_be_swapped(self):
        original=self.b.tree_envelope();bad=copy.deepcopy(original)
        bad['runs'][0]['envelope'],bad['runs'][1]['envelope']=bad['runs'][1]['envelope'],bad['runs'][0]['envelope']
        self.rejected(bad)
        bad=copy.deepcopy(original);bad['workorder']=bad['runs'][0]['envelope'];self.rejected(bad)

    def test_stale_node_proof_after_receipt_is_not_current(self):
        b=self.started.fork();old=b.tree_envelope();b.consume_all();fresh=b.tree_envelope()
        fresh['runs'][0]['envelope']=old['runs'][0]['envelope'];self.rejected(fresh,b=b)

    def test_each_nodes_independent_predicates_are_required(self):
        for node in ('tree','workorder','root','child'):
            for role in ('handling','authorization','privacy','stream-reconciliation'):
                for outcome in ('refuse','unknown'):
                    with self.subTest(node=node,role=role,outcome=outcome):
                        self.rejected(self.b.tree_envelope(outcomes={node:{role:outcome}}))

    def test_conflicting_predicate_cannot_hide_behind_positive(self):
        bad=self.b.tree_envelope();env=bad['runs'][1]['envelope']
        row=next(r for r in env['database']['records'] if r['ref']==env['proofs'][-1])
        refusal=v.c.record('predicate','another-current',dict(row['payload'],outcome='refuse'))
        records,current=env['database']['records'],env['database']['current']
        records.insert(next(i for i,r in enumerate(records) if r['ref']['kind']=='predicate'),refusal)
        current.insert(next(i for i,r in enumerate(current) if r['kind']=='predicate'),refusal['ref'])
        self.rejected(bad,'observation-predicate-conflict')
        bad=self.b.tree_envelope();group=bad['authorization']
        row=group['database']['records'][-1]
        refusal=v.c.record('predicate','another-group-current',dict(row['payload'],outcome='refuse'))
        group['database']['records'].append(refusal);group['database']['current'].append(refusal['ref'])
        self.rejected(bad,'tree-predicate-closure')

    def test_independent_routes_do_not_form_a_global_watermark(self):
        b=self.started.fork();entries={r['material']['native']['ref']['kind']:r['entry'] for r in b.m._published.values()}
        b.consume(entries['workorder']);result=self.unresolved(b)
        self.assertEqual(result['gaps'],[dict(kind='run',id='root',reason='publication-gap')])
        b.consume(entries['run']);self.observed(b)

    def test_cursor_gap_converges_from_complete_native_chains(self):
        views=self.b.m.tree_view(); cursors={'workorder':dict(views['workorder']['request']['cursor'],sequence='90')}
        for row in views['runs']:cursors[row['run']]=dict(row['view']['request']['cursor'],sequence='90')
        result=self.observed(envelope=self.b.tree_envelope(cursors=cursors));self.assertTrue(result['gap_detected'])

    def test_wrong_cursor_stream_or_missing_event_refuses(self):
        views=self.b.m.tree_view();cursor=views['runs'][0]['view']['request']['cursor']
        cursor['stream']=base.base.ct07.ext('stream','foreign')
        self.rejected(self.b.tree_envelope(cursors={'root':cursor}))
        bad=self.b.tree_envelope();bad['workorder']['request']['events']=[];self.rejected(bad)
        bad=self.b.tree_envelope();bad['runs'][0]['envelope']['request']['events']=[];self.rejected(bad)

    def test_intervening_authoritative_change_cannot_make_mixed_cut(self):
        b=self.b;envelope=b.tree_envelope();before=b.m._execution._machine.snapshot()
        b.execution.request=base.base.ct58.normalize(base.base.ct58.x.request(b.execution.m._machine,'wo.record-convergence'))
        event=b.source_event();original=v.w.Model.reconnect_workorder
        def interleave(model,e):
            result=original(model,e);model.apply(event);return result
        with patch.object(v.w.Model,'reconnect_workorder',interleave):
            with self.assertRaises(v.ERRORS) as caught:b.m.reconnect_tree(envelope)
        self.assertEqual(caught.exception.code,'tree-cut-changed')
        after=b.m._execution._machine.snapshot();self.assertNotEqual(before['workorder'],after['workorder'])
        self.assertEqual(before['runs'],after['runs']);self.unresolved(b)

    def test_read_retry_is_fresh_without_new_fact_or_receipt(self):
        envelope=self.b.tree_envelope();before=self.b.m._state()
        first=self.observed(envelope=envelope);second=self.observed(envelope=envelope)
        self.assertEqual(first,second);self.assertTrue(v.p.same_state(before,self.b.m._state()))

    def test_source_fault_windows_preserve_joint_requirements(self):
        for hook in ('before_commit','after_commit'):
            with self.subTest(hook=hook):
                b=self.initial.fork();event=b.source_event();before=b.m._state()
                with self.assertRaises(v.p.SimulatedCrash) as caught:b.m.apply(event,fail_at=hook)
                self.assertEqual(caught.exception.committed,hook=='after_commit')
                if hook=='before_commit':self.assertTrue(v.p.same_state(before,b.m._state()));self.observed(b)
                else:
                    self.unresolved(b);result=b.m.apply(event);self.assertTrue(result['historical_replay']);self.unresolved(b)

    def test_consumer_before_commit_keeps_joint_gap(self):
        b=self.started.fork();entry=next(iter(b.m._published.values()))['entry'];attempt=b.receive(entry)
        b.publication.m=b.m._publication
        e=b.publication.envelope('consume',attempt=attempt,value=b.m.consumer_value(entry),now=10)
        before=b.m._state()
        with self.assertRaises(v.p.SimulatedCrash):b.m.apply(dict(kind='publication',envelope=e),fail_at='before_commit')
        self.assertTrue(v.p.same_state(before,b.m._state()));self.unresolved(b)

    def test_consumer_after_commit_replay_does_not_duplicate_tree_progress(self):
        b=self.started.fork();entry=next(iter(b.m._published.values()))['entry'];attempt=b.receive(entry)
        b.publication.m=b.m._publication
        e=b.publication.envelope('consume',attempt=attempt,value=b.m.consumer_value(entry),now=10);event=dict(kind='publication',envelope=e)
        with self.assertRaises(v.p.SimulatedCrash):b.m.apply(event,fail_at='after_commit')
        before=b.m._state();r=b.m.apply(event);self.assertTrue(r['historical_replay'])
        self.assertTrue(v.p.same_state(before,b.m._state()));self.unresolved(b)
        b.consume_all();self.observed(b)

    def test_full_history_recovery_preserves_joint_cut(self):
        restored=self.b.recover();self.assertTrue(v.p.same_state(self.b.m._state(),restored.m._state()))
        self.assertEqual(self.observed(),self.observed(restored))
        history=self.b.m.history();history.append(history[0])
        with self.assertRaises(v.ERRORS):v.Model(self.b.execution_input,self.b.database,self.b.config,self.b.inputs,self.b.tree_inputs,history)

    def test_corrupt_member_or_tree_inputs_reject_without_repair(self):
        for mutate in (lambda m:m._tree_inputs.clear(),lambda m:setattr(m,'_tree_members',('child','root')),
                       lambda m:m._workorder_events.clear(),lambda m:m._publication._watermarks.clear(),
                       lambda m:m._execution._machine._state['runs'].pop('child')):
            b=self.b.fork();mutate(b.m);before=b.m._state()
            with self.assertRaises(v.ERRORS):b.m.tree_view()
            self.assertTrue(v.p.same_state(before,b.m._state()))

    def test_single_run_or_new_slot_profile_remains_outside(self):
        old=base.Fixture()
        with self.assertRaises(v.ERRORS) as caught:v.Model(old.execution_input,old.database,old.config,old.inputs,v.contract_inputs())
        self.assertEqual(caught.exception.code,'fixed-tree-profile')
        self.assertFalse(hasattr(old.m,'reconnect_tree'))

    def test_inputs_and_closed_read_shapes_are_locked(self):
        inputs=copy.deepcopy(self.b.tree_inputs);inputs['digest']='sha256:'+'0'*64
        with self.assertRaises(v.ERRORS):v.Model(self.b.execution_input,self.b.database,self.b.config,self.b.inputs,inputs)
        original=self.b.tree_envelope()
        for bad in (dict(original,extra=True),dict(original,version='foreign'),{},dict(original,runs='root')):self.rejected(bad)
        bad=copy.deepcopy(original);bad['authorization']['request']['purpose']='observe one run'
        self.rejected(bad,'tree-authorization-request')
        bad=copy.deepcopy(original);bad['authorization']['proofs']=[];self.rejected(bad,'tree-predicate-closure')
        bad=copy.deepcopy(original);bad['authorization']={};self.rejected(bad,'tree-authorization-shape')

    def test_exact_segmented_size_counts_every_byte(self):
        envelope=self.b.tree_envelope();actual=len(v.c.common.rfc8785.dumps(envelope))
        self.assertEqual(v.read_size(envelope),actual);self.assertLessEqual(actual,v.MAX_READ_BYTES)
        bad=copy.deepcopy(envelope);bad['runs'][1]['envelope']['extra']='x'*65537
        self.rejected(bad)
        bad=copy.deepcopy(envelope);bad['cut']['extra']='x'*65537;self.rejected(bad)

    def test_read_budget_refuses_before_any_node_validation(self):
        envelope=self.b.tree_envelope();size=v.read_size(envelope)
        with patch.object(v,'MAX_READ_BYTES',size-1),patch.object(v.w.Model,'reconnect_workorder',side_effect=AssertionError('native read called')):
            self.rejected(envelope,'tree-read-budget')

    def test_views_results_and_history_are_detached(self):
        before=self.b.m._state();view=self.b.m.tree_view();view['cut']['sources'].clear();view['runs'].clear()
        result=self.observed();result['workorder']['payload']['fact']['phase']='open';result['runs'].clear();result['cut'].clear()
        history=self.b.m.history();history.clear();self.assertTrue(v.p.same_state(before,self.b.m._state()));self.observed()

    def test_child_successor_requires_its_own_current_delivery(self):
        b=self.b;result=b.next('run.request-stop',run='child');entry=result['publications'][0]['outbox']
        self.unresolved(b);b.consume(entry);result=self.observed()
        self.assertEqual(result['runs'][1]['projection']['payload']['phase'],'stopping')
        self.assertEqual(result['runs'][0]['projection']['payload']['phase'],'stopping')
