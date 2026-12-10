"""Synthetic atomic Memory registry; bounded process durability profile only."""

from __future__ import annotations
import hashlib,json,sqlite3
from dataclasses import dataclass
class TxError(ValueError): pass
@dataclass(frozen=True)
class Outcome:
 state:str; identity:str|None=None; revision:str|None=None; replay:bool=False; unresolved:bool=False; usable:bool=False; detail:dict|None=None

def _string(value):return type(value) is str
def _text(value):return _string(value) and bool(value) and value==value.strip() and '*' not in value
def _bounds(value):
 if type(value) is not dict:return False
 try:json.dumps(value,sort_keys=True)
 except (TypeError,ValueError):return False
 return True
def _manifest(value):
 if type(value) not in (tuple,list) or not value:return None
 members=[]
 for item in value:
  if type(item) not in (tuple,list) or len(item)!=3 or not all(_text(x) for x in item):return None
  members.append(tuple(item))
 if len(set(members))!=len(members):raise TxError('duplicate-manifest-member')
 return members
def _source_cuts(value):
 if type(value) not in (tuple,list) or not value:return None
 cuts=[]
 for item in value:
  if type(item) not in (tuple,list) or len(item)!=2 or not all(_text(x) for x in item):return None
  cuts.append(tuple(item))
 if len(set(cuts))!=len(cuts):raise TxError('duplicate-source-cut')
 return cuts

class Registry:
 def __init__(self,database=':memory:'):
  if not isinstance(database,str) or not database:
   raise ValueError('database-path')
  self.database=database
  self.db=sqlite3.connect(database,isolation_level=None)
  if database != ':memory:':
   self.db.execute('PRAGMA journal_mode=WAL')
   self.db.execute('PRAGMA synchronous=FULL')
   self.db.execute('PRAGMA wal_autocheckpoint=1')
  self.db.executescript('''CREATE TABLE IF NOT EXISTS records(allocation TEXT,id TEXT, max_bounds TEXT NOT NULL,current_rev TEXT NOT NULL,PRIMARY KEY(allocation,id));
CREATE TABLE IF NOT EXISTS revisions(allocation TEXT,record_id TEXT,rev TEXT,payload TEXT NOT NULL,PRIMARY KEY(allocation,record_id,rev));
CREATE TABLE IF NOT EXISTS requests(allocation TEXT,id TEXT,payload_hash TEXT NOT NULL,result TEXT NOT NULL,status TEXT NOT NULL,PRIMARY KEY(allocation,id));
CREATE TABLE IF NOT EXISTS cuts(allocation TEXT,id TEXT,manifest TEXT NOT NULL,PRIMARY KEY(allocation,id));
CREATE TABLE IF NOT EXISTS outbox(allocation TEXT,id TEXT,state TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(allocation,id));''')
 def close(self):
  result=Outcome('closed')
  if self.database != ':memory:':
   try:
    row=self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
    if not row or row[0] != 0:result=Outcome('unresolved',unresolved=True,detail={'checkpoint':row})
   except sqlite3.OperationalError:result=Outcome('unresolved',unresolved=True)
  self.db.close()
  return result
 def durability_profile(self):
  if self.database == ':memory:':return {'journal_mode':'memory','synchronous':'memory'}
  mode=self.db.execute('PRAGMA journal_mode').fetchone()[0]
  sync=self.db.execute('PRAGMA synchronous').fetchone()[0]
  return {'journal_mode':mode,'synchronous':{0:'off',1:'normal',2:'full',3:'extra'}.get(sync,str(sync))}
 def checkpoint(self):
  if self.database == ':memory:':return Outcome('unresolved',unresolved=True)
  try:
   busy,log,checkpointed=self.db.execute('PRAGMA wal_checkpoint(FULL)').fetchone()
  except sqlite3.OperationalError:return Outcome('unresolved',unresolved=True)
  if busy != 0:return Outcome('unresolved',unresolved=True,detail={'busy':busy,'log':log,'checkpointed':checkpointed})
  return Outcome('checkpointed',detail={'busy':busy,'log':log,'checkpointed':checkpointed})
 def _hash(self,p):return hashlib.sha256(p.encode()).hexdigest()
 def _fp(self,p,**context):return json.dumps({'payload':p,'context':context},sort_keys=True,separators=(',',':'))
 def _begin(self):self.db.execute('BEGIN IMMEDIATE')
 def _finish(self,ok):self.db.execute('COMMIT' if ok else 'ROLLBACK')
 def _replay(self,a,q,p):
  row=self.db.execute('SELECT payload_hash,result FROM requests WHERE allocation=? AND id=?',(a,q)).fetchone()
  if not row:return None
  if row[0]!=self._hash(p):raise TxError('changed-payload-conflict')
  x=json.loads(row[1]);x['replay']=True;return Outcome(**x)
 def _save(self,a,q,p,o):
  self.db.execute('INSERT INTO requests VALUES(?,?,?,?,?)',(a,q,self._hash(p),json.dumps(o.__dict__,sort_keys=True),'committed'))
  self.db.execute('INSERT INTO outbox VALUES(?,?,?,?)',(a,q,'pending',json.dumps(o.__dict__,sort_keys=True)))
 def _abort(self,ok):
  if not ok:
   try:self._finish(False)
   except sqlite3.OperationalError:pass
 def create_record(self,request,record_id,allocation,revision,payload,max_bounds):
  if None in (request,record_id,allocation,revision,payload,max_bounds):return Outcome('unresolved',unresolved=True)
  if not all(_text(x) for x in (request,record_id,allocation,revision)) or not _string(payload) or not _bounds(max_bounds):return Outcome('unresolved',unresolved=True)
  self._begin();ok=False
  try:
   prior=self._replay(allocation,request,self._fp(payload,op='create',record_id=record_id,revision=revision,max_bounds=max_bounds))
   if prior:self._finish(True);return prior
   if self.db.execute('SELECT 1 FROM records WHERE allocation=? AND id=?',(allocation,record_id)).fetchone():raise TxError('expected-absence-conflict')
   self.db.execute('INSERT INTO records VALUES(?,?,?,?)',(allocation,record_id,json.dumps(max_bounds,sort_keys=True),revision));self.db.execute('INSERT INTO revisions VALUES(?,?,?,?)',(allocation,record_id,revision,payload))
   o=Outcome('created',record_id,revision);self._save(allocation,request,self._fp(payload,op='create',record_id=record_id,revision=revision,max_bounds=max_bounds),o);self._finish(True);ok=True;return o
  finally:self._abort(ok)
 def successor(self,request,record_id,allocation,expected_rev,new_rev,payload,bounds):
  if None in (request,record_id,allocation,expected_rev,new_rev,payload,bounds):return Outcome('unresolved',unresolved=True)
  if not all(_text(x) for x in (request,record_id,allocation,expected_rev,new_rev)) or not _string(payload) or not _bounds(bounds):return Outcome('unresolved',unresolved=True)
  self._begin();ok=False
  try:
   prior=self._replay(allocation,request,self._fp(payload,op='successor',record_id=record_id,expected_rev=expected_rev,new_rev=new_rev,bounds=bounds))
   if prior:self._finish(True);return prior
   row=self.db.execute('SELECT max_bounds,current_rev FROM records WHERE allocation=? AND id=?',(allocation,record_id)).fetchone()
   if not row:raise TxError('unknown-record')
   if row[1]!=expected_rev:raise TxError('stale-current-conflict')
   if json.dumps(bounds,sort_keys=True)!=row[0]:raise TxError('bounds-widen-or-change')
   self.db.execute('INSERT INTO revisions VALUES(?,?,?,?)',(allocation,record_id,new_rev,payload));cur=self.db.execute('UPDATE records SET current_rev=? WHERE allocation=? AND id=? AND current_rev=?',(new_rev,allocation,record_id,expected_rev))
   if cur.rowcount!=1:raise TxError('cas-lost')
   o=Outcome('successor',record_id,new_rev);self._save(allocation,request,self._fp(payload,op='successor',record_id=record_id,expected_rev=expected_rev,new_rev=new_rev,bounds=bounds),o);self._finish(True);ok=True;return o
  finally:self._abort(ok)
 def create_cut(self,request,cut_id,allocation,manifest,payload):
  if None in (request,cut_id,allocation,manifest,payload) or not manifest:return Outcome('unresolved',unresolved=True)
  if not all(_text(x) for x in (request,cut_id,allocation)) or not _string(payload):return Outcome('unresolved',unresolved=True)
  manifest=_manifest(manifest)
  if manifest is None:raise TxError('manifest-member-shape')
  members = [list(member) for member in manifest]
  fingerprint = self._fp(payload, op='cut', cut_id=cut_id, manifest=members)
  canonical = json.dumps(members, separators=(',', ':'))
  outcome = Outcome('cut-created', cut_id)
  expected_result = json.dumps(outcome.__dict__, sort_keys=True)
  self._begin()
  ok = False
  try:
   prior = self.db.execute(
    'SELECT payload_hash,result,status FROM requests WHERE allocation=? AND id=?',
    (allocation, request)
   ).fetchone()
   cut = self.db.execute(
    'SELECT manifest FROM cuts WHERE allocation=? AND id=?', (allocation, cut_id)
   ).fetchone()
   intent = self.db.execute(
    'SELECT state,payload FROM outbox WHERE allocation=? AND id=?', (allocation, request)
   ).fetchone()
   if prior is not None:
    if prior[0] != self._hash(fingerprint):
     raise TxError('changed-payload-conflict')
    if (prior[1:] != (expected_result, 'committed') or cut != (canonical,)
        or intent not in (('pending', expected_result), ('published', expected_result))):
     raise TxError('cut-history-conflict')
   else:
    if intent is not None:
     raise TxError('cut-history-conflict')
    if cut is not None:
     raise TxError('cut-expected-absence-conflict')

   for member_allocation, record_id, revision in manifest:
    if not self.db.execute(
     'SELECT 1 FROM revisions WHERE allocation=? AND record_id=? AND rev=?',
     (member_allocation, record_id, revision)
    ).fetchone():
     raise TxError('unknown-manifest-member')

   if prior is None:
    self.db.execute('INSERT INTO cuts VALUES(?,?,?)', (allocation, cut_id, canonical))
    self._save(allocation, request, fingerprint, outcome)
   else:
    outcome = Outcome('cut-created', cut_id, replay=True)
   self._finish(True)
   ok = True
   return outcome
  finally:
   self._abort(ok)
 def merge(self,request,target_id,allocation,expected_rev,new_rev,source_cut_ids,payload,bounds):
  if None in (request,target_id,allocation,expected_rev,new_rev,source_cut_ids,payload,bounds) or not source_cut_ids:return Outcome('unresolved',unresolved=True)
  if not all(_text(x) for x in (request,target_id,allocation,expected_rev,new_rev)) or not _string(payload) or not _bounds(bounds):return Outcome('unresolved',unresolved=True)
  source_cut_ids=_source_cuts(source_cut_ids)
  if source_cut_ids is None:raise TxError('source-cut-shape')
  self._begin();ok=False
  try:
   prior=self._replay(allocation,request,self._fp(payload,op='merge',target_id=target_id,expected_rev=expected_rev,new_rev=new_rev,source_cut_ids=[list(x) for x in source_cut_ids],bounds=bounds))
   if prior:self._finish(True);return prior
   row=self.db.execute('SELECT max_bounds,current_rev FROM records WHERE allocation=? AND id=?',(allocation,target_id)).fetchone()
   if not row:raise TxError('unknown-target')
   if row[1]!=expected_rev:raise TxError('stale-target-conflict')
   if json.dumps(bounds,sort_keys=True)!=row[0]:raise TxError('bounds-widen-or-change')
   if any(not self.db.execute('SELECT 1 FROM cuts WHERE allocation=? AND id=?',(a,c)).fetchone() for a,c in source_cut_ids):raise TxError('unknown-source-cut')
   self.db.execute('INSERT INTO revisions VALUES(?,?,?,?)',(allocation,target_id,new_rev,payload));cur=self.db.execute('UPDATE records SET current_rev=? WHERE allocation=? AND id=? AND current_rev=?',(new_rev,allocation,target_id,expected_rev))
   if cur.rowcount!=1:raise TxError('cas-lost')
   o=Outcome('merged',target_id,new_rev,detail={'expected_rev':expected_rev,'source_cut_ids':[list(x) for x in source_cut_ids],'bounds':bounds});self._save(allocation,request,self._fp(payload,op='merge',target_id=target_id,expected_rev=expected_rev,new_rev=new_rev,source_cut_ids=[list(x) for x in source_cut_ids],bounds=bounds),o);self._finish(True);ok=True;return o
  finally:self._abort(ok)
 def publication(self,allocation,request,ack=False):
  if not _text(allocation) or not _text(request) or type(ack) is not bool:return Outcome('unresolved',unresolved=True)
  self._begin();ok=False
  try:
   row=self.db.execute('SELECT state FROM outbox WHERE allocation=? AND id=?',(allocation,request)).fetchone()
   if not row:self._finish(True);return Outcome('unresolved',unresolved=True)
   if ack:self.db.execute("UPDATE outbox SET state='published' WHERE allocation=? AND id=?",(allocation,request))
   self._finish(True);ok=True;return Outcome('published' if ack else row[0])
  finally:self._abort(ok)
