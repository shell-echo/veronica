"""Actual CT88 owner and independent minimal Run/group snapshot predicates."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import validate_joint_tree_result_observation as v
old=sys.modules.get('validate_tree_result_observation')
try:
 sys.modules['validate_tree_result_observation']=v.o
 name='spec/contract/candidates/tree_result_observation_v1/tests/test_tree_result_observation.py'
 base=v.launcher.load('_ct89_source_fixture',v.launcher.REPO/name,v.launcher.pins.FILES[name])
finally:
 if old is None:sys.modules.pop('validate_tree_result_observation',None)
 else:sys.modules['validate_tree_result_observation']=old


def proofs(request, namespace, outcomes=None):
 refs=[]; records=[]; dependencies=list(v.c.walk_refs(request))
 for role,issuer in v.c.roles(request):
  row=v.c.record('predicate','ct89:'+namespace+':'+role,dict(role=role,issuer=issuer,
   request_digest=v.c.digest(request),inputs_digest=v.c.digest(dependencies),
   upstream=copy.deepcopy(refs),outcome=(outcomes or {}).get(role,'permit')))
  records.append(row);refs.append(row['ref'])
 return dict(request=copy.deepcopy(request),database=dict(records=records,current=refs),proofs=refs)


def changed_workorder(envelope, outcomes):
 result=copy.deepcopy(envelope);refs=[];rows=[];old={v.c.key(x) for x in result['proofs']}
 source={v.c.key(x['ref']):x for x in result['database']['records']}
 for ref in result['proofs']:
  body=copy.deepcopy(source[v.c.key(ref)]['payload']);body['upstream']=copy.deepcopy(refs)
  body['outcome']=outcomes.get(body['role'],body['outcome'])
  row=v.c.record('predicate',ref['id'],body,ref['revision']);refs.append(row['ref']);rows.append(row)
 result['database']['records']=[x for x in result['database']['records'] if v.c.key(x['ref']) not in old]+rows
 result['database']['current']=[x for x in result['database']['current'] if v.c.key(x) not in old]+refs
 result['proofs']=refs;return result


class Fixture(base.Fixture):
 def __init__(self,outcome='succeeded'):
  super().__init__(outcome)
  self.tree_inputs=v.contract_inputs()
  self.m=v.Model(self.source,self.config,self.inputs,self.tree_inputs)
  self.sync()
 def envelope(self,outcomes=None):
  outcomes=outcomes or {};view=self.m.tree_view()
  return dict(version=view['version'],cut=view['cut'],authorization=proofs(view['authorization']['request'],'group',outcomes.get('tree')),
   workorder=self.read_envelope(outcomes.get('workorder'),view['workorder']),
   runs=[dict(run=row['run'],envelope=proofs(row['request'],row['run'],outcomes.get(row['run']))) for row in view['runs']])
 def recover(self):
  other=self.fork();other.m=v.Model(self.source,self.config,self.inputs,self.tree_inputs,self.m.history());other.sync();return other


class JointTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.initial=Fixture();cls.ready=cls.initial.fork();cls.ready.close();cls.ready.consume()
  cls.failed=Fixture('failed')
 def setUp(self):self.f=self.ready.fork()
 def observed(self,f=None,envelope=None):
  f=f or self.f;before=f.m.snapshot();result=f.m.reconnect_tree(envelope or f.envelope())
  self.assertEqual(result['disposition'],'observed');self.assertTrue(result['fixture_tree_observation_current'])
  for key in v.NO_GRANTS:
   if key!='fixture_tree_observation_current':self.assertFalse(result[key],key)
  state=f.m.execution();self.assertEqual(result['workorder']['payload']['fact'],state['workorder'])
  self.assertEqual(result['cut_digest'],v.c.digest(result['cut']));self.assertEqual(len(result['sources']),3)
  self.assertEqual([x['run'] for x in result['runs']],['root','child'])
  for run in result['runs']:
   body=run['projection']['payload'];fact=state['runs'][run['run']]
   self.assertEqual(set(body),{'lineage','workorder','phase','outcome','ownership'})
   self.assertEqual((body['phase'],body['outcome'],body['ownership']),(fact['phase'],fact['outcome'],fact['ownership']))
  self.assertTrue(v.p.same_state(before,f.m.snapshot()));return result
 def reject_read(self,envelope,code=None,f=None):
  f=f or self.f;before=f.m.snapshot()
  with self.assertRaises(v.ERRORS) as error:f.m.reconnect_tree(envelope)
  if code:self.assertEqual(error.exception.code,code)
  self.assertTrue(v.p.same_state(before,f.m.snapshot()))
 def reject_event(self,event,code=None,f=None):
  f=f or self.f;before=f.m.snapshot()
  with self.assertRaises(v.ERRORS) as error:f.m.apply(event)
  if code:self.assertEqual(error.exception.code,code)
  self.assertTrue(v.p.same_state(before,f.m.snapshot()))
 def pending(self,f):
  before=f.m.snapshot();result=f.m.reconnect_tree(f.envelope())
  self.assertEqual(result['disposition'],'unresolved');self.assertEqual(result['reason'],'tree-publication-gap')
  for key in ('cut','sources','workorder','runs'):self.assertIsNone(result[key])
  self.assertFalse(result['fixture_tree_observation_current']);self.assertTrue(v.p.same_state(before,f.m.snapshot()))
  return result

 def test_actual_joint_closed_tree(self):
  f=self.initial.fork();before=f.m.execution();closed=f.close();self.assertEqual(closed['native']['path'],'A')
  self.assertEqual(f.m.execution()['runs'],before['runs']);self.pending(f);f.consume()
  result=self.observed(f);self.assertEqual(result['workorder']['payload']['fact']['outcome'],'succeeded')
  self.assertEqual([r['baseline'] for r in result['cut']['run_cuts']],[True,True])
  self.assertTrue(all(r['receipt'] is None and r['events']==[] for r in result['cut']['run_cuts']))
  self.assertEqual(len(f.m._published),1);self.assertEqual(len(f.m._workorder_events),1)

 def test_failed_root_outcome(self):
  f=self.failed.fork();f.close({'criteria':'unresolved'});f.consume();result=self.observed(f)
  self.assertEqual(result['workorder']['payload']['fact']['outcome'],'failed')
  self.assertEqual([r['projection']['payload']['outcome'] for r in result['runs']],['failed','succeeded'])

 def test_gap_checks_later_predicates(self):
  f=self.initial.fork();f.close();self.pending(f);good=f.envelope()
  roles=v.c.roles(good['runs'][0]['envelope']['request'])
  for index,node in enumerate(('root','child')):
   for role,_ in roles:
    for outcome in ('refuse','unknown'):
     with self.subTest(node=node,role=role,outcome=outcome):
      bad=copy.deepcopy(good);bad['runs'][index]['envelope']=proofs(good['runs'][index]['envelope']['request'],node,{role:outcome})
      self.reject_read(bad,'predicate-'+outcome,f=f)

 def test_all_group_predicates_independent(self):
  good=self.f.envelope()
  for role,_ in v.c.roles(good['authorization']['request']):
   for outcome in ('refuse','unknown'):
    with self.subTest(role=role,outcome=outcome):
     bad=copy.deepcopy(good);bad['authorization']=proofs(good['authorization']['request'],'group',{role:outcome})
     self.reject_read(bad,'predicate-'+outcome)

 def test_all_workorder_predicates_independent(self):
  good=self.f.envelope()
  for role,_ in v.c.roles(good['workorder']['request']):
   for outcome in ('refuse','unknown'):
    with self.subTest(role=role,outcome=outcome):
     bad=copy.deepcopy(good);bad['workorder']=changed_workorder(good['workorder'],{role:outcome})
     self.reject_read(bad,'predicate-'+outcome)

 def test_original_validators_called(self):
  f=self.initial.fork();calls=[]
  native,publication,wo,group,run=v.o.r.Model.apply,v.p.Model.apply,v.o.w.Model.reconnect_workorder,v.g.group_proofs,v.c.proofs
  def a(m,*args,**kw):calls.append('ct87');return native(m,*args,**kw)
  def b(m,e,**kw):calls.append(e['request']['operation']);return publication(m,e,**kw)
  def c(m,e):calls.append('ct79');return wo(m,e)
  def d(*args):calls.append('ct80-group');return group(*args)
  def e(*args):calls.append('ct07-proofs');return run(*args)
  with patch.object(v.o.r.Model,'apply',a),patch.object(v.p.Model,'apply',b),patch.object(v.o.w.Model,'reconnect_workorder',c),patch.object(v.g,'group_proofs',d),patch.object(v.c,'proofs',e):
   f.close();f.consume();self.observed(f)
  for name in ('ct87','commit','receive','consume','ct79','ct80-group','ct07-proofs'):self.assertIn(name,calls)
  self.assertGreaterEqual(calls.count('ct07-proofs'),3)

 def test_closing_not_jointly_observable(self):
  with self.assertRaises(v.ERRORS) as e:self.initial.m.tree_view()
  self.assertEqual(e.exception.code,'closed-workorder-required')

 def test_inputs_and_bootstrap_require_original_result(self):
  f=self.initial;bad=copy.deepcopy(f.tree_inputs);bad['revision']='foreign'
  with self.assertRaises(v.ERRORS):v.Model(f.source,f.config,f.inputs,bad)
  bad=copy.deepcopy(f.source);bad['history'].pop()
  with self.assertRaises(v.ERRORS):v.Model(bad,f.config,f.inputs,f.tree_inputs)

 def test_exact_three_nodes_in_order(self):
  original=self.f.envelope();runs=original['runs']
  for values in ([],runs[:1],runs[1:],list(reversed(runs)),runs+runs,[runs[0],runs[0]]):
   with self.subTest(length=len(values)):
    bad=copy.deepcopy(original);bad['runs']=values;self.reject_read(bad)

 def test_foreign_scope_actor_topology_sources(self):
  for field in ('scope','actor','topology','sources','inputs','run_cuts','workorder_cut'):
   bad=self.f.envelope();bad['cut'][field]=None;self.reject_read(bad,'tree-current-cut')

 def test_group_request_exact_binding(self):
  for field in ('actor','purpose','cut'):
   bad=self.f.envelope();q=bad['authorization']['request'];q[field]=None;self.reject_read(bad)

 def test_run_request_exact_binding(self):
  for node in (0,1):
   for field in ('actor','purpose','cut'):
    bad=self.f.envelope();bad['runs'][node]['envelope']['request'][field]=None;self.reject_read(bad)

 def test_missing_conflicting_or_reordered_predicates(self):
  for target in ('authorization',0,1):
   original=self.f.envelope()
   for mode in ('missing','extra','order','current'):
    bad=copy.deepcopy(original);env=bad['authorization'] if target=='authorization' else bad['runs'][target]['envelope']
    if mode=='missing':env['proofs'].pop()
    elif mode=='extra':env['database']['records'].append(copy.deepcopy(env['database']['records'][0]))
    elif mode=='order':env['proofs'].reverse()
    else:env['database']['current'].pop()
    with self.subTest(target=target,mode=mode):self.reject_read(bad)

 def test_cross_node_predicate_substitution(self):
  bad=self.f.envelope();bad['runs'][1]['envelope']=copy.deepcopy(bad['runs'][0]['envelope']);self.reject_read(bad)
  bad=self.f.envelope();bad['authorization']=copy.deepcopy(bad['runs'][0]['envelope']);self.reject_read(bad)

 def test_source_conflict_invalidates_cut_without_rewrite(self):
  f=self.f;old=f.envelope();state=f.m.execution();f.conflict();self.reject_read(old,'tree-current-cut')
  self.assertEqual(state,f.m.execution());self.observed()
  receipt=f.m._result._parent_source._resolve(f.m._result._parent_source._head)['decision']
  self.assertEqual(f.m._result._parent_source._resolve(receipt)['outcome'],'unresolved')

 def test_interleaved_source_update_retained(self):
  f=self.f;old=f.envelope();state=f.m.execution();original=v.Model._read_snapshot
  def interleaved(model,envelope,run,cut):
   result=original(model,envelope,run,cut)
   if run=='child':f.conflict()
   return result
  with patch.object(v.Model,'_read_snapshot',interleaved):
   with self.assertRaises(v.ERRORS) as e:f.m.reconnect_tree(old)
  self.assertEqual(e.exception.code,'tree-cut-changed')
  self.assertEqual(state,f.m.execution());self.observed()

 def test_stale_delivery_cut(self):
  f=self.initial.fork();f.close();old=f.envelope();f.consume();self.reject_read(old,'tree-current-cut',f);self.observed(f)

 def test_publish_ack_and_attempt_not_final(self):
  f=self.initial.fork();f.close();published=f.m.apply(f.publication_event('publish',entry=f.entry))
  f.m.apply(f.publication_event('ack',attempt=published['attempt']));f.receive();self.pending(f)
  self.assertEqual(f.m._workorder_events,[])

 def test_native_b_then_replay_and_a(self):
  f=self.initial.fork();out=f.close({'handling':'unresolved'});self.assertEqual(out['native']['path'],'B')
  self.assertEqual(out['publications'],[]);before=f.m.snapshot();self.assertTrue(f.m.apply(f.event)['historical_replay'])
  self.assertTrue(v.p.same_state(before,f.m.snapshot()));f.close();f.consume();self.observed(f)

 def test_source_atomic_failure_windows(self):
  f=self.initial.fork();event=f.close_event();before=f.m.snapshot()
  with self.assertRaises(v.p.SimulatedCrash) as e:f.m.apply(event,fail_at='before_commit')
  self.assertFalse(e.exception.committed);self.assertTrue(v.p.same_state(before,f.m.snapshot()))
  with self.assertRaises(v.p.SimulatedCrash) as e:f.m.apply(event,fail_at='after_commit')
  self.assertTrue(e.exception.committed);f.entry=next(iter(f.m._published.values()))['entry'];self.pending(f)
  after=f.m.snapshot();self.assertTrue(f.m.apply(event)['historical_replay']);self.assertTrue(v.p.same_state(after,f.m.snapshot()))
  f.consume();self.observed(f)

 def test_consumer_atomic_failure_windows(self):
  f=self.initial.fork();f.close();event=f.consumer_event();before=f.m.snapshot()
  with self.assertRaises(v.p.SimulatedCrash) as e:f.m.apply(event,fail_at='before_commit')
  self.assertFalse(e.exception.committed);self.assertTrue(v.p.same_state(before,f.m.snapshot()));self.pending(f)
  with self.assertRaises(v.p.SimulatedCrash) as e:f.m.apply(event,fail_at='after_commit')
  self.assertTrue(e.exception.committed);self.observed(f)

 def test_source_outbox_exact_bytes(self):
  f=self.initial.fork();bad=f.close_event();bad['publications']=[];self.reject_event(bad,'source-publication-members',f)
  bad=f.close_event();bad['witness']['tree_cut']=[];self.reject_event(bad,f=f)

 def test_duplicate_final_plan_is_historical(self):
  f=self.f;original=f.m.history()[-1]['envelope']['request'];attempt=f.receive()
  event=f.consumer_event(attempt,value=original['value'],expected=original['expected']);before=f.m.snapshot()
  self.assertTrue(f.m.apply(event)['historical_replay']);self.assertEqual(len(f.m._workorder_events),1)
  self.assertTrue(v.p.same_state(before,f.m.snapshot()));self.observed()

 def test_recovery_and_corrupt_history(self):
  f=self.f;restored=f.recover();self.assertTrue(v.p.same_state(f.m.snapshot(),restored.m.snapshot()));self.observed(restored)
  history=f.m.history()
  for bad in (history+[history[-1]],list(reversed(history))):
   with self.assertRaises(v.ERRORS):v.Model(f.source,f.config,f.inputs,f.tree_inputs,bad)

 def test_reader_and_native_state_tamper(self):
  for mutate in (lambda m:m._reader['sources'][0].update(revision='999'),lambda m:m._reader['inputs'].update(revision='other'),
                 lambda m:m._receipts.update(forged={}),lambda m:m._result._authority._machine._state['runs']['root'].update(outcome='failed')):
   f=self.ready.fork();mutate(f.m)
   with self.assertRaises(v.ERRORS):f.m.snapshot()

 def test_detached_reads_views_history_and_replay(self):
  f=self.f;before=f.m.snapshot();out=self.observed();out['runs'][0]['projection']['payload'].clear();out['cut'].clear()
  f.m.tree_view()['runs'].clear();f.m.snapshot()['reader'].clear();f.m.history().clear()
  reply=f.m.apply(f.m.history()[0]);expected=copy.deepcopy(reply);reply['historical_result'].clear()
  self.assertEqual(f.m.apply(f.m.history()[0]),expected);self.assertTrue(v.p.same_state(before,f.m.snapshot()))

 def test_summary_minimal_and_causal_workorder_preserved(self):
  result=self.observed();state=self.f.m.execution();history=state['history'];current=None;causal={}
  for row in history:
   if row['ref']['kind']=='workorder':current=row['ref']
   elif row['ref'] in self.f.m._reader['sources']:causal[row['ref']['id']]=copy.deepcopy(current)
  for row in result['runs']:self.assertEqual(row['projection']['payload']['workorder'],causal[row['run']])
  self.assertTrue(all(row['projection']['payload']['workorder']!=result['workorder']['ref'] for row in result['runs']))
  self.assertNotIn('content',result);self.assertNotIn('result',result)

 def test_read_shape_and_exact_accounting(self):
  original=self.f.envelope();self.assertEqual(v.read_size(original),len(v.c.common.rfc8785.dumps(original)))
  for bad in (dict(original,extra=None),dict(original,version='other'),dict(original,runs=original['runs']*3)):
   self.reject_read(bad)
  bad=copy.deepcopy(original);bad['runs'][0]['envelope']['padding']='x'*65536;self.reject_read(bad)
  class Label(str):pass
  callbacks=[]
  class CallbackLabel:
   def __eq__(self,other):callbacks.append(other);return True
  for label in (Label(v.VERSION),CallbackLabel()):
   bad=copy.deepcopy(original);bad['version']=label
   with self.assertRaises(v.ERRORS):v.read_size(bad)
  self.assertEqual(callbacks,[])
  class Key:pass
  bad=copy.deepcopy(original);bad[Key()]=None
  with self.assertRaises(v.ERRORS):v.read_size(bad)
  callbacks.clear()
  class RunLabel(str):
   def __eq__(self,other):callbacks.append(other);return str.__eq__(self,other)
  for index,run in enumerate(('root','child')):
   env=original['runs'][index]['envelope'];before=self.f.m.snapshot()
   result=self.f.m.reconnect_snapshot(env,run)
   self.assertEqual(result['disposition'],'observed')
   self.assertEqual(result['snapshot']['ref'],original['cut']['run_cuts'][index]['snapshot'])
   self.assertTrue(all(result[key] is False for key in v.NO_GRANTS))
   self.assertTrue(v.p.same_state(before,self.f.m.snapshot()))
   for label in (RunLabel(run),CallbackLabel(),None,True,1,{},[], 'foreign'):
    with self.subTest(run=run,selector_type=type(label).__name__):
     before=self.f.m.snapshot()
     with self.assertRaises(v.ERRORS) as error:self.f.m.reconnect_snapshot(env,label)
     self.assertEqual(error.exception.code,'snapshot-run-profile')
     self.assertEqual(callbacks,[])
     self.assertTrue(v.p.same_state(before,self.f.m.snapshot()))


 def test_fixed_reader_budget_and_no_native_change(self):
  f=self.f;self.assertEqual(f.m._bound_state.__func__,v.o.Model._bound_state)
  f.m._reader['padding']=[None]*v.o.r.p.MAX_NODES
  with self.assertRaises(v.ERRORS):f.m.snapshot()
  with self.assertRaises(v.ERRORS):v.o.r.p.bounded(dict(x='x'*(v.o.r.p.MAX_STRING+1)))
  self.assertFalse(any(v.NO_GRANTS.values()))

 def test_run_public_profile_and_authority_reduction(self):
  f=self.initial.fork();f.m.apply(f.f.revoke);f.close();f.consume();self.observed(f)
  with self.assertRaises(v.ERRORS):f.m.reconnect_snapshot({},'foreign')
  self.reject_event(dict(kind='execution',envelope={}),f=f)
  self.assertEqual(set(f.m._publication._sequences),{f.config['routes'][0]['id']})
