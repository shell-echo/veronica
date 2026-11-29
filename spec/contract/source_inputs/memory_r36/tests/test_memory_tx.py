import json,os,sqlite3,subprocess,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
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
 def test_file_reopen_preserves_revision_cut_request_and_pending_intent(self):
  with TemporaryDirectory() as root:
   path=root+'/memory.sqlite'
   r=Registry(path)
   self.assertEqual(r.create_record('q1','r1','a','v1','p1',self.bounds).state,'created')
   self.assertEqual(r.successor('q2','r1','a','v1','v2','p2',self.bounds).state,'successor')
   self.assertEqual(r.create_cut('cq','c1','a',[('a','r1','v1'),('a','r1','v2')],'cut').state,'cut-created')
   self.assertEqual(r.publication('a','q1').state,'pending')
   r.close()
   reopened=Registry(path)
   replay=reopened.create_record('q1','r1','a','v1','p1',self.bounds)
   self.assertTrue(replay.replay)
   self.assertEqual(reopened.successor('q3','r1','a','v2','v3','p3',self.bounds).revision,'v3')
   self.assertTrue(reopened.create_cut('cq','c1','a',[('a','r1','v1'),('a','r1','v2')],'cut').replay)
   self.assertEqual(reopened.publication('a','q1').state,'pending')
   reopened.close()
 def test_file_reopen_published_intent_stays_published(self):
  with TemporaryDirectory() as root:
   path=root+'/memory.sqlite'
   r=Registry(path);self.create_registry_record(r)
   self.assertEqual(r.publication('a','q1',True).state,'published');r.close()
   reopened=Registry(path)
   self.assertEqual(reopened.publication('a','q1').state,'published')
   self.assertTrue(reopened.create_record('q1','r1','a','v1','p1',self.bounds).replay)
   reopened.close()
 def test_file_reopen_keeps_changed_payload_stale_and_unknown_closed(self):
  with TemporaryDirectory() as root:
   path=root+'/memory.sqlite'
   r=Registry(path);self.create_registry_record(r);r.close()
   reopened=Registry(path)
   with self.assertRaises(TxError):
    reopened.create_record('q1','r1','a','v1','changed',self.bounds)
   with self.assertRaises(TxError):
    reopened.successor('q2','r1','a','missing','v2','p2',self.bounds)
   self.assertTrue(reopened.publication('a','unknown').unresolved)
   reopened.close()
 def test_malformed_manifest_and_source_cuts_fail_closed(self):
  self.create()
  self.assertTrue(self.r.create_record([], 'r2', 'a', 'v1', 'p1', self.bounds).unresolved)
  self.assertTrue(self.r.create_record('*', 'r2', 'a', 'v1', 'p1', self.bounds).unresolved)
  self.assertTrue(self.r.create_record(' ', 'r2', 'a', 'v1', 'p1', self.bounds).unresolved)
  self.assertTrue(self.r.successor('q2', 'r1', 'a', 'v1', 'v2', 'p2', []).unresolved)
  self.assertTrue(self.r.successor('q2', '*', 'a', 'v1', 'v2', 'p2', self.bounds).unresolved)
  self.assertTrue(self.r.merge([], 'r1', 'a', 'v1', 'v2', [('a','c1')], 'merge', self.bounds).unresolved)
  self.assertTrue(self.r.publication([], 'q1').unresolved)
  self.assertTrue(self.r.publication('a', 'q1', ack='yes').unresolved)
  with self.assertRaises(TxError):
   self.r.create_cut('bad','c1','a',[('a',['r1'],'v1')],'cut')
  with self.assertRaises(TxError):
   self.r.create_cut('bad4','c2','a',[('a','*','v1')],'cut')
  with self.assertRaises(TxError):
   self.r.merge('bad','r1','a','v1','v2','not-a-pair','merge',self.bounds)
  with self.assertRaises(TxError):
   self.r.merge('bad2','r1','a','v1','v2',[('a',['c1'])],'merge',self.bounds)
  with self.assertRaises(TxError):
   self.r.merge('bad3','r1','a','v1','v2',[('a','c1'),('a','c1')],'merge',self.bounds)
  with self.assertRaises(TxError):
   self.r.merge('bad4','r1','a','v1','v2',[('a',' ')],'merge',self.bounds)
 def test_database_path_is_explicitly_typed(self):
  with self.assertRaises(ValueError):Registry('')
  with self.assertRaises(ValueError):Registry(None)
 def test_file_profile_is_wal_full_and_checkpoint_is_bounded(self):
  with TemporaryDirectory() as root:
   path=root+'/memory.sqlite'
   r=Registry(path)
   self.assertEqual(r.durability_profile(),{'journal_mode':'wal','synchronous':'full'})
   checkpoint=r.checkpoint()
   self.assertEqual(checkpoint.state,'checkpointed')
   self.assertEqual(checkpoint.detail['busy'],0)
   self.assertEqual(r.close().state,'closed')
 def test_committed_record_survives_writer_process_exit(self):
  with TemporaryDirectory() as root:
   path=root+'/memory.sqlite'; module_root=str(Path(__file__).resolve().parents[1])
   script=("import os,sys;sys.path.insert(0,sys.argv[1]);from memory_tx import Registry;"
           "r=Registry(sys.argv[2]);r.db.execute('PRAGMA wal_autocheckpoint=0');"
           "r.create_record('q1','r1','a','v1','p1',"
           "{'subjects':['s'],'purposes':['p'],'scopes':['x']});os._exit(0)")
   subprocess.run([sys.executable,'-I','-S','-B','-c',script,module_root,path],check=True)
   reopened=Registry(path)
   replay=reopened.create_record('q1','r1','a','v1','p1',self.bounds)
   self.assertTrue(replay.replay)
   self.assertEqual((replay.identity,replay.revision),('r1','v1'))
   self.assertEqual(reopened.close().state,'closed')
 def test_reopen_preserves_cut_publication_before_and_after_ack(self):
  scratch = Path(__file__).resolve().parents[5] / 'plans/contract_foundation/.checks'
  with TemporaryDirectory(prefix='ct441-', dir=scratch) as root:
   path = str(Path(root) / 'memory.sqlite')
   manifest = [('a', 'r1', 'v1')]
   initial = Registry(path)
   try:
    self.create_registry_record(initial)
    created = initial.create_cut('cq', 'c1', 'a', manifest, 'cut')
    self.assertEqual(created.state, 'cut-created')
    self.assertEqual(initial.publication('a', 'cq').state, 'pending')
   finally:
    initial.close()
   for state in ('pending', 'published'):
    reopened = Registry(path)
    try:
     replay = reopened.create_cut('cq', 'c1', 'a', manifest, 'cut')
     self.assertEqual((replay.state, replay.identity, replay.replay, replay.usable),
                      ('cut-created', 'c1', True, False))
     self.assertEqual(reopened.publication('a', 'cq').state, state)
     stored = reopened.db.execute(
      'SELECT payload FROM outbox WHERE allocation=? AND id=?', ('a', 'cq')
     ).fetchone()
     self.assertEqual(json.loads(stored[0]), created.__dict__)
     if state == 'pending':
      self.assertEqual(reopened.publication('a', 'cq', ack=True).state, 'published')
    finally:
     reopened.close()

 def test_cut_publication_insert_failure_rolls_back_and_allows_retry(self):
  self.create()
  def deny_outbox_insert(action, table, *_):
   if action == sqlite3.SQLITE_INSERT and table == 'outbox':
    return sqlite3.SQLITE_DENY
   return sqlite3.SQLITE_OK
  manifest = [('a', 'r1', 'v1')]
  self.r.db.set_authorizer(deny_outbox_insert)
  try:
   with self.assertRaises(sqlite3.DatabaseError):
    self.r.create_cut('cq', 'c1', 'a', manifest, 'cut')
  finally:
   self.r.db.set_authorizer(None)
  for table in ('cuts', 'requests', 'outbox'):
   expected = [] if table == 'cuts' else [('q1',)]
   self.assertEqual(self.r.db.execute(f'SELECT id FROM {table}').fetchall(), expected)
  self.assertFalse(self.r.db.in_transaction)
  retry = self.r.create_cut('cq', 'c1', 'a', manifest, 'cut')
  self.assertEqual((retry.state, retry.replay), ('cut-created', False))
  self.assertEqual(self.r.publication('a', 'cq').state, 'pending')

 def test_cut_replay_rejects_incomplete_or_conflicting_history(self):
  manifest = [('a', 'r1', 'v1')]
  cases = (
   ("DELETE FROM outbox WHERE id='cq'", 'cut-history-conflict'),
   ("UPDATE outbox SET payload='{}' WHERE id='cq'", 'cut-history-conflict'),
   ("UPDATE outbox SET state='other' WHERE id='cq'", 'cut-history-conflict'),
   ("DELETE FROM cuts WHERE id='c1'", 'cut-history-conflict'),
   ("UPDATE cuts SET manifest='[]' WHERE id='c1'", 'cut-history-conflict'),
   ("DELETE FROM requests WHERE id='cq'", 'cut-history-conflict'),
   ("UPDATE requests SET result='{}' WHERE id='cq'", 'cut-history-conflict'),
   ("UPDATE requests SET status='unknown' WHERE id='cq'", 'cut-history-conflict'),
   ("DELETE FROM revisions WHERE record_id='r1'", 'unknown-manifest-member'),
  )
  for mutation, reason in cases:
   with self.subTest(mutation=mutation):
    registry = Registry()
    try:
     self.create_registry_record(registry)
     registry.create_cut('cq', 'c1', 'a', manifest, 'cut')
     registry.db.execute(mutation)
     before = tuple(registry.db.iterdump())
     with self.assertRaisesRegex(TxError, reason):
      registry.create_cut('cq', 'c1', 'a', manifest, 'cut')
     self.assertEqual(tuple(registry.db.iterdump()), before)
     self.assertFalse(registry.db.in_transaction)
    finally:
     registry.close()

 def create_registry_record(self,registry):
  self.assertEqual(registry.create_record('q1','r1','a','v1','p1',self.bounds).state,'created')
if __name__=='__main__':unittest.main()
