import unittest
from memory_tx import Registry,TxError
class Tx(unittest.TestCase):
 def setUp(self):self.r=Registry();self.bounds={'subjects':['s'],'purposes':['p'],'scopes':['x']}
 def create(self,req='q1',rid='r1',rev='v1',payload='p1'):return self.r.create_record(req,rid,'a',rev,payload,self.bounds)
 def test_create_atomic_absence_and_replay(self):
  o=self.create();self.assertEqual(o.state,'created');self.assertEqual(self.create(),o.__class__('created','r1','v1',True));
  with self.assertRaises(TxError):self.create(payload='changed')
  with self.assertRaises(TxError):self.create(req='q2')
 def test_successor_exact_cas_and_bounds(self):
  self.create();o=self.r.successor('q2','r1','a','v1','v2','p2',self.bounds);self.assertEqual(o.revision,'v2')
  with self.assertRaises(TxError):self.r.successor('q3','r1','a','v1','v3','p3',self.bounds)
  b=dict(self.bounds);b['purposes']=['broader']
  with self.assertRaises(TxError):self.r.successor('q4','r1','a','v2','v4','p4',b)
 def test_unknown_input_is_unresolved_and_no_fact(self):
  self.assertTrue(self.r.create_record('q',None,'a','v','p',self.bounds).unresolved);self.assertTrue(self.r.publication('a','q').unresolved)
 def test_cut_manifest_is_ordered_and_requires_existing_revision(self):
  self.create();self.r.successor('q2','r1','a','v1','v2','p2',self.bounds)
  o=self.r.create_cut('cq','c1','a',[('a','r1','v1'),('a','r1','v2')],'cut');self.assertEqual(o.state,'cut-created')
  with self.assertRaises(TxError):self.r.create_cut('cx','c2','a',[('a','r1','missing')],'bad')
 def test_merge_changes_target_only_and_preserves_sources(self):
  self.create();self.r.create_cut('cq','c1','a',[('a','r1','v1')],'cut');o=self.r.merge('mq','r1','a','v1','v2',[('a','c1')],'merge',self.bounds);self.assertEqual(o.state,'merged')
  with self.assertRaises(TxError):self.r.merge('mq2','r1','a','v1','v3',[('a','c1')],'merge2',self.bounds)
  with self.assertRaises(TxError):self.r.merge('mq3','r1','a','v2','v3',[('a','unknown')],'merge3',self.bounds)
 def test_publication_loss_retry_does_not_create_new_fact(self):
  self.create();self.assertEqual(self.r.publication('a','q1').state,'pending');self.assertEqual(self.r.publication('a','q1').state,'pending');self.assertEqual(self.r.publication('a','q1',True).state,'published');self.assertTrue(self.r.create_record('q1','r1','a','v1','p1',self.bounds).replay)
 def test_cross_allocation_same_identity_and_request_are_distinct(self):
  self.create();o=self.r.create_record('q1','r1','b','v1','p1',self.bounds);self.assertFalse(o.replay)
  self.assertEqual(self.r.publication('b','q1').state,'pending')
 def test_merge_rejects_widened_bounds_and_duplicate_manifest(self):
  self.create();self.r.create_cut('cq','c1','a',[('a','r1','v1')],'cut')
  with self.assertRaises(TxError):self.r.merge('m','r1','a','v1','v2',[('a','c1')],'p',{'subjects':['s'],'purposes':['wide'],'scopes':['x']})
  with self.assertRaises(TxError):self.r.create_cut('dup','c','a',[('a','r1','v1'),('a','r1','v1')],'p')
 def test_cut_replay_changed_payload_conflict(self):
  self.create();self.r.create_cut('cq','c1','a',[('a','r1','v1')],'cut')
  with self.assertRaises(TxError):self.r.create_cut('cq','c1','a',[('a','r1','v1')],'changed')
if __name__=='__main__':unittest.main()
