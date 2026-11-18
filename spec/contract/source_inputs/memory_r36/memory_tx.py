"""Synthetic atomic Memory registry; no physical durability or real source authority."""
import hashlib,json,sqlite3
from dataclasses import dataclass
class TxError(ValueError): pass
@dataclass(frozen=True)
class Outcome:
 state:str; identity:str|None=None; revision:str|None=None; replay:bool=False; unresolved:bool=False; usable:bool=False; detail:dict|None=None
class Registry:
 def __init__(self):
  self.db=sqlite3.connect(':memory:',isolation_level=None)
  self.db.executescript('''CREATE TABLE records(allocation TEXT,id TEXT, max_bounds TEXT NOT NULL,current_rev TEXT NOT NULL,PRIMARY KEY(allocation,id));
CREATE TABLE revisions(allocation TEXT,record_id TEXT,rev TEXT,payload TEXT NOT NULL,PRIMARY KEY(allocation,record_id,rev));
CREATE TABLE requests(allocation TEXT,id TEXT,payload_hash TEXT NOT NULL,result TEXT NOT NULL,status TEXT NOT NULL,PRIMARY KEY(allocation,id));
CREATE TABLE cuts(allocation TEXT,id TEXT,manifest TEXT NOT NULL,PRIMARY KEY(allocation,id));
CREATE TABLE outbox(allocation TEXT,id TEXT,state TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(allocation,id));''')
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
  if not isinstance(manifest,(tuple,list)) or len(set(tuple(x) for x in manifest))!=len(manifest):raise TxError('duplicate-manifest-member')
  if any(not isinstance(x,(tuple,list)) or len(x)!=3 for x in manifest):raise TxError('manifest-member-shape')
  self._begin();ok=False
  try:
   prior=self._replay(allocation,request,self._fp(payload,op='cut',cut_id=cut_id,manifest=[list(x) for x in manifest]))
   if prior:self._finish(True);return prior
   if self.db.execute('SELECT 1 FROM cuts WHERE allocation=? AND id=?',(allocation,cut_id)).fetchone():raise TxError('cut-expected-absence-conflict')
   for member_allocation,record_id,rev in manifest:
    if not self.db.execute('SELECT 1 FROM revisions WHERE allocation=? AND record_id=? AND rev=?',(member_allocation,record_id,rev)).fetchone():raise TxError('unknown-manifest-member')
   canonical=json.dumps([list(x) for x in manifest],separators=(',',':'));self.db.execute('INSERT INTO cuts VALUES(?,?,?)',(allocation,cut_id,canonical))
   o=Outcome('cut-created',cut_id);self._save(allocation,request,self._fp(payload,op='cut',cut_id=cut_id,manifest=[list(x) for x in manifest]),o);self._finish(True);ok=True;return o
  finally:self._abort(ok)
 def merge(self,request,target_id,allocation,expected_rev,new_rev,source_cut_ids,payload,bounds):
  if None in (request,target_id,allocation,expected_rev,new_rev,source_cut_ids,payload,bounds) or not source_cut_ids:return Outcome('unresolved',unresolved=True)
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
  self._begin();ok=False
  try:
   row=self.db.execute('SELECT state FROM outbox WHERE allocation=? AND id=?',(allocation,request)).fetchone()
   if not row:self._finish(True);return Outcome('unresolved',unresolved=True)
   if ack:self.db.execute("UPDATE outbox SET state='published' WHERE allocation=? AND id=?",(allocation,request))
   self._finish(True);ok=True;return Outcome('published' if ack else row[0])
  finally:self._abort(ok)
