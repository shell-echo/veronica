import unittest
from dataclasses import fields
from memory_use import Observation,Request,Result,revalidate
class Use(unittest.TestCase):
 def setUp(self):
  self.ref='cut/a';self.records=('record/a@1','record/b@1');self.req=Request('purpose-1','lineage-1','repr-1')
  self.obs=Observation(self.ref,self.records,('current','current'),('wm-a','wm-b'),tuple((k,'allowed') for k in ('privacy','consent','retention','deletion','classification','retrieval','export','isolation','audit')),True)
 def call(self,**kw):
  d=dict(cut_ref=self.ref,record_refs=self.records,declared_purpose='purpose-1',declared_lineage='lineage-1',declared_representation='repr-1',obs=self.obs,request=self.req);d.update(kw);return revalidate(**d)
 def test_complete_revalidation_never_grants_use(self):
  r=self.call();self.assertTrue(r.revalidated);self.assertTrue(r.unresolved);self.assertFalse(r.eligible);self.assertFalse(r.read_authorized);self.assertFalse(r.use_authorized)
 def test_cut_manifest_and_consumer_binding_are_exact(self):
  for kw in ({'cut_ref':'other'},{'record_refs':('record/a@1',)},{'declared_purpose':'other'},{'declared_lineage':'other'},{'declared_representation':'other'}):
   with self.subTest(kw=kw):self.assertEqual(self.call(**kw).state,'blocked')
  duplicate=('record/a@1','record/a@1')
  self.assertEqual(self.call(record_refs=duplicate,obs=Observation(self.ref,duplicate,('current','current'),('wm-a','wm-b'),self.obs.predicates,True)).reason,'duplicate-record-ref')
  self.assertEqual(self.call(cut_ref='').reason,'typed-cut-or-manifest')
  self.assertEqual(self.call(declared_purpose='*').reason,'typed-consumer-binding')
 def test_revoked_deleted_expired_unavailable_or_unknown_source_blocks(self):
  for status in ('revoked','deleted','expired','unavailable','unknown'):
   o=Observation(self.ref,self.records,(status,'current'),self.obs.source_watermarks,self.obs.predicates,True)
   self.assertEqual(self.call(obs=o).reason,'source-not-current')
 def test_watermark_missing_or_cardinality_unknown_fails_closed(self):
  for wm in (('', 'wm-b'),('wm-a',),('wm-a','wm-b','wm-c')):
   self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),wm,self.obs.predicates,True)).state,'unresolved')
 def test_each_bp03_predicate_is_required_and_current_allowed(self):
  for i,(name,_) in enumerate(self.obs.predicates):
   bad=tuple((k,('denied' if k==name else 'allowed')) for k,_ in self.obs.predicates)
   self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('a','b'),bad,True)).state,'blocked')
   missing=self.obs.predicates[:i]+self.obs.predicates[i+1:]
   self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('a','b'),missing,True)).state,'unresolved')
 def test_typed_lawful_read_and_manifest_are_exact(self):
  self.assertEqual(self.call(obs=Observation(self.ref,list(self.records),('current','current'),('a','b'),self.obs.predicates,True)).reason,'typed-cut-or-manifest')
  self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('a','b'),self.obs.predicates,1)).reason,'typed-lawful-read')
  self.assertEqual(self.call(obs=Observation(self.ref,self.records,None,('a','b'),self.obs.predicates,True)).reason,'typed-source-observation')
  self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('a','b'),None,True)).reason,'typed-bp03-predicates')
  self.assertEqual(self.call(request=Request(None,'lineage-1','repr-1')).reason,'typed-consumer-binding')
  self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('*','b'),self.obs.predicates,True)).reason,'unknown-source-watermark')
 def test_duplicate_predicate_key_is_unresolved(self):
  duplicate=self.obs.predicates[:-1]+(self.obs.predicates[0],)
  self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('a','b'),duplicate,True)).reason,'duplicate-or-incomplete-bp03-predicates')
 def test_lawful_read_is_independent_from_predicates(self):
  self.assertEqual(self.call(obs=Observation(self.ref,self.records,('current','current'),('a','b'),self.obs.predicates,False)).reason,'lawful-read-missing')
 def test_replay_does_not_refresh_observations_or_permissions(self):
  first=self.call();second=self.call(obs=Observation(self.ref,self.records,('revoked','current'),('a','b'),self.obs.predicates,True));self.assertTrue(first.revalidated);self.assertFalse(second.revalidated);self.assertFalse(second.use_authorized)
 def test_typed_unknown_input_is_unresolved(self):
  self.assertEqual(self.call(obs=None).state,'unresolved');self.assertEqual(self.call(request=None).state,'unresolved')
if __name__=='__main__':unittest.main()
