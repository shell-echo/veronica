import unittest
from source_evidence import Evidence,verify
class E(unittest.TestCase):
 def setUp(self):self.refs=('src/1',);self.e=Evidence('src/1','issuer/1','original-source','signed-ref','sha256:'+'0'*64,'current',True)
 def test_complete_evidence_is_still_unresolved(self):
  r=verify((self.e,),(self.e,),self.refs,());self.assertEqual(r.state,'revalidated');self.assertTrue(r.unresolved);self.assertFalse(r.usable)
 def test_missing_extra_duplicate_and_foreign_reject(self):
  for a in ((),(self.e,self.e)):
   self.assertIn(verify((self.e,),a,self.refs,()).reason,('evidence-cardinality','expected-source-evidence-drift','evidence-coverage-or-order'))
  self.assertEqual(verify((Evidence('foreign','i','original-source','m','d','current',True),),(Evidence('foreign','i','original-source','m','d','current',True),),self.refs,()).reason,'evidence-coverage-or-order')
 def test_wrong_evidence_item_fails_closed(self):
  self.assertEqual(verify((object(),),(object(),),self.refs,()).reason,'typed-evidence-item')
 def test_all_refs_are_covered_in_exact_order(self):
  second=Evidence('src/2','i','original-source','m','sha256:'+'1'*64,'current',True)
  self.assertEqual(verify((self.e,),(self.e,),('src/1','src/2'),()).reason,'evidence-coverage-or-order')
  self.assertEqual(verify((second,self.e),(second,self.e),('src/1','src/2'),()).reason,'evidence-coverage-or-order')
 def test_role_mechanism_integrity_and_lawful_are_required(self):
  for e in (Evidence('src/1','i','other','m','d','current',True),Evidence('src/1','i','original-source','','d','current',True),Evidence('src/1','i','original-source','m','','current',True),Evidence('src/1','i','original-source','m','d','current',1)):
   self.assertIn(verify((e,),(e,),self.refs,()).reason,('incomplete-source-evidence','blocked','lawful-disclosure-missing'))
 def test_negative_statuses_and_unknown_block(self):
  for status in ('revoked','stale','unavailable','unknown'):
   e=Evidence('src/1','i','original-source','m','sha256:'+'0'*64,status,True);self.assertEqual(verify((e,),(e,),self.refs,()).reason,'source-not-current')
 def test_expected_actual_order_and_content_are_exact(self):
  a=Evidence('src/1','i','original-source','m','sha256:'+'0'*64,'current',True);b=Evidence('src/1','i','original-source','m2','d','current',True)
  self.assertEqual(verify((a,),(b,),self.refs,()).reason,'expected-source-evidence-drift')
 def test_refs_and_cut_refs_are_separate_inputs(self):
  cut=Evidence('src/1','i','source-cut','m','sha256:'+'0'*64,'current',True);self.assertEqual(verify((cut,),(cut,),(),self.refs).state,'revalidated')
 def test_typed_collections_and_empty_inputs_fail_closed(self):
  self.assertEqual(verify([],[],self.refs,()).reason,'typed-evidence');self.assertEqual(verify((),(),self.refs,()).reason,'empty-evidence')
if __name__=='__main__':unittest.main()
