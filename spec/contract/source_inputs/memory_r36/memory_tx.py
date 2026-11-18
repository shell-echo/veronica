"""Synthetic atomic Memory registry; no physical durability or real source authority."""
import hashlib,json,sqlite3
from dataclasses import dataclass
import memory

class TxError(ValueError): pass
@dataclass(frozen=True)
class Outcome:
    state:str; identity:str|None=None; revision:str|None=None; replay:bool=False; unresolved:bool=False; usable:bool=False

class Registry:
    def __init__(self):
        self.db=sqlite3.connect(':memory:', isolation_level=None)
        self.db.executescript('''CREATE TABLE records(id TEXT PRIMARY KEY, allocation TEXT NOT NULL, max_bounds TEXT NOT NULL, current_rev TEXT NOT NULL);
CREATE TABLE revisions(record_id TEXT, rev TEXT, payload TEXT NOT NULL, PRIMARY KEY(record_id,rev));
CREATE TABLE requests(id TEXT PRIMARY KEY, payload_hash TEXT NOT NULL, result TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE cuts(id TEXT PRIMARY KEY, allocation TEXT NOT NULL, manifest TEXT NOT NULL);
CREATE TABLE outbox(request_id TEXT PRIMARY KEY, state TEXT NOT NULL, payload TEXT NOT NULL);''')
    def _hash(self,payload): return hashlib.sha256(payload.encode()).hexdigest()
    def _begin(self): self.db.execute('BEGIN IMMEDIATE')
    def _finish(self,ok): self.db.execute('COMMIT' if ok else 'ROLLBACK')
    def _replay(self,request,payload):
        row=self.db.execute('SELECT payload_hash,result,status FROM requests WHERE id=?',(request,)).fetchone()
        if not row:return None
        if row[0]!=self._hash(payload):raise TxError('changed-payload-conflict')
        x=json.loads(row[1]);x['replay']=True;return Outcome(**x)
    def _save(self,request,payload,outcome):
        self.db.execute('INSERT INTO requests VALUES(?,?,?,?)',(request,self._hash(payload),json.dumps(outcome.__dict__,sort_keys=True),'committed'))
        self.db.execute('INSERT INTO outbox VALUES(?,?,?)',(request,'pending',json.dumps(outcome.__dict__,sort_keys=True)))
    def create_record(self,request,record_id,allocation,revision,payload,max_bounds):
        if None in (request,record_id,allocation,revision,payload,max_bounds):return Outcome('unresolved',unresolved=True)
        self._begin();ok=False
        try:
            prior=self._replay(request,payload)
            if prior:self._finish(True);return prior
            if self.db.execute('SELECT 1 FROM records WHERE id=?',(record_id,)).fetchone():raise TxError('expected-absence-conflict')
            self.db.execute('INSERT INTO records VALUES(?,?,?,?)',(record_id,allocation,json.dumps(max_bounds,sort_keys=True),revision))
            self.db.execute('INSERT INTO revisions VALUES(?,?,?)',(record_id,revision,payload));o=Outcome('created',record_id,revision)
            self._save(request,payload,o);self._finish(True);ok=True;return o
        finally:
            if not ok:
                try:self._finish(False)
                except sqlite3.OperationalError:pass
    def successor(self,request,record_id,expected_rev,new_rev,payload,bounds):
        if None in (request,record_id,expected_rev,new_rev,payload,bounds):return Outcome('unresolved',unresolved=True)
        self._begin();ok=False
        try:
            prior=self._replay(request,payload)
            if prior:self._finish(True);return prior
            row=self.db.execute('SELECT max_bounds,current_rev FROM records WHERE id=?',(record_id,)).fetchone()
            if not row:raise TxError('unknown-record')
            if row[1]!=expected_rev:raise TxError('stale-current-conflict')
            if json.dumps(bounds,sort_keys=True)!=row[0]:raise TxError('bounds-widen-or-change')
            self.db.execute('INSERT INTO revisions VALUES(?,?,?)',(record_id,new_rev,payload))
            self.db.execute('UPDATE records SET current_rev=? WHERE id=? AND current_rev=?',(new_rev,record_id,expected_rev))
            if self.db.total_changes==0:raise TxError('cas-lost')
            o=Outcome('successor',record_id,new_rev);self._save(request,payload,o);self._finish(True);ok=True;return o
        finally:
            if not ok:
                try:self._finish(False)
                except sqlite3.OperationalError:pass
    def create_cut(self,request,cut_id,allocation,manifest,payload):
        if None in (request,cut_id,allocation,manifest,payload) or not manifest:return Outcome('unresolved',unresolved=True)
        self._begin();ok=False
        try:
            prior=self._replay(request,payload)
            if prior:self._finish(True);return prior
            if self.db.execute('SELECT 1 FROM cuts WHERE id=?',(cut_id,)).fetchone():raise TxError('cut-expected-absence-conflict')
            for record_id,rev in manifest:
                if not self.db.execute('SELECT 1 FROM revisions WHERE record_id=? AND rev=?',(record_id,rev)).fetchone():raise TxError('unknown-manifest-member')
            self.db.execute('INSERT INTO cuts VALUES(?,?,?)',(cut_id,allocation,json.dumps(manifest,separators=(',',':'))))
            o=Outcome('cut-created',cut_id,None);self._save(request,payload,o);self._finish(True);ok=True;return o
        finally:
            if not ok:
                try:self._finish(False)
                except sqlite3.OperationalError:pass
    def merge(self,request,target_id,expected_rev,new_rev,source_cut_ids,payload):
        if None in (request,target_id,expected_rev,new_rev,source_cut_ids,payload) or not source_cut_ids:return Outcome('unresolved',unresolved=True)
        self._begin();ok=False
        try:
            prior=self._replay(request,payload)
            if prior:self._finish(True);return prior
            row=self.db.execute('SELECT current_rev FROM records WHERE id=?',(target_id,)).fetchone()
            if not row:raise TxError('unknown-target')
            if row[0]!=expected_rev:raise TxError('stale-target-conflict')
            if any(not self.db.execute('SELECT 1 FROM cuts WHERE id=?',(c,)).fetchone() for c in source_cut_ids):raise TxError('unknown-source-cut')
            self.db.execute('INSERT INTO revisions VALUES(?,?,?)',(target_id,new_rev,payload));self.db.execute('UPDATE records SET current_rev=? WHERE id=? AND current_rev=?',(new_rev,target_id,expected_rev))
            o=Outcome('merged',target_id,new_rev);self._save(request,payload,o);self._finish(True);ok=True;return o
        finally:
            if not ok:
                try:self._finish(False)
                except sqlite3.OperationalError:pass
    def publication(self,request,ack=False):
        self._begin();ok=False
        try:
            row=self.db.execute('SELECT state,payload FROM outbox WHERE request_id=?',(request,)).fetchone()
            if not row:self._finish(True);return Outcome('unresolved',unresolved=True)
            if ack:self.db.execute("UPDATE outbox SET state='published' WHERE request_id=?",(request,))
            self._finish(True);ok=True;return Outcome('published' if ack else row[0])
        finally:
            if not ok:
                try:self._finish(False)
                except sqlite3.OperationalError:pass
