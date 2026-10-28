#!/usr/bin/env python3
"""Unissued CT08 finite Conversation/Memory model; no live authority or effects."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
C_SHA = '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0'
C_SCHEMA_SHA = 'f0a45ada3bd5069c211b26ef33e5ae30bf1bf1b9e6f418f55820e1d26be18950'
E_SHA = 'b295a895eea62cbcdeb031ab38e5a6733901d74f70a960f7ea0aba5eb2d352cd'
E_SCHEMA_SHA = '7ea437cfe9d68a617b8ee95c24711b436f216933bc618e333979145d6e1309c2'
c = launcher.load_checked('validate_context', ROOT.parent/'context_v1/validate_context.py', C_SHA)
launcher.checked(ROOT.parent/'context_v1/schemas/context.schema.json', C_SCHEMA_SHA)
common, Rejection, need = c.common, c.Rejection, c.need
OWNED = ('conversation','branch','turn','message','history','memory','source-bundle')
MUTABLE = ('conversation','branch','memory')
BASE = [('identity-cut','BP01'),('source-cuts','BP01'),('classification','BP03'),('privacy','BP03'),
        ('lifecycle','BP03'),('export','BP03'),('content-safety','BP03'),('interpretation','BP03'),
        ('non-expansion','BP01')]


def roles(q):
    specific = 'conversation-privacy' if q['operation'].startswith('conversation.') else 'memory-privacy'
    return BASE + [(specific,'BP03'),('handling','BP03'),('authorization','BP03')]


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT/'schemas/conversation.schema.json')
        need(data.get('$id') == 'urn:veronica:ct08:unissued:conversation' and data.get('$schema') == common.DIALECT,'schema-identity')
        original = c.Schemas().validator.schema['$defs']
        for name, definition in original.items():
            if name not in ('request','envelope','record'):
                need(data['$defs'][name] == definition,'reused-schema-drift')
        need(data['$defs']['record']['oneOf'][:len(original['record']['oneOf'])] == original['record']['oneOf'],'reused-record-drift')
        def refs(v):
            if type(v) is dict:
                need(not any(k in v for k in ('format','$dynamicRef','$dynamicAnchor')),'unknown-schema-check')
                if '$ref' in v: need(v['$ref'].startswith('#/$defs/') and v['$ref'][8:] in data['$defs'],'schema-reference')
                for child in v.values(): refs(child)
            elif type(v) is list:
                for child in v: refs(child)
        refs(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)

    def check(self,value,definition='envelope'):
        common.json_value(value);need(definition in self.validator.schema['$defs'],'unknown-schema')
        v=self.validator.evolve(schema={'$ref':'urn:veronica:ct08:unissued:conversation#/$defs/'+definition})
        if next(v.iter_errors(value),None) is not None:common.reject('shape','schema')
        c.labels(value)
        def ids(x):
            if type(x) is dict:
                for k,val in x.items():
                    if k in ('conversation','branch','turn','turn_id','target_id','application') and type(val) is str:
                        common.identity_parts(['ct08.fixture',k,val])
                    ids(val)
            elif type(x) is list:
                for val in x:ids(val)
        ids(value)


class Database(c.Database):
    def closure(self,value):
        result=[];seen=set();active=set()
        def visit(ref):
            k=c.key(ref);need(k not in active,'reference-cycle')
            if k in seen:return
            seen.add(k);result.append(copy.deepcopy(ref))
            if ref['kind'] in (*c.NATIVE,*OWNED):
                body=self.resolve(ref);active.add(k)
                for child in c.walk_refs(body):visit(child)
                active.remove(k)
        for ref in c.walk_refs(value):visit(ref)
        return result


def identity_cut(db):
    return sorted([r['ref'] for r in db.data['records'] if r['ref']['kind'] in OWNED],key=lambda r:common.canonical_json(list(c.key(r))))


def check_proofs(db,q,refs,deps):
    required=roles(q)
    need(len(refs)==len(required) and len({c.slot(r) for r in refs})==len(refs),'predicate-closure')
    need(not any(r in deps for r in refs),'predicate-self-dependency')
    prior=[]
    for ref,(role,issuer) in zip(refs,required):
        p=db.resolve(ref,'predicate',current=True)
        need((p['role'],p['issuer'])==(role,issuer),'predicate-owner')
        need(p['request_digest']==c.digest(q),'predicate-request')
        need(p['inputs_digest']==c.digest(deps) and p['upstream']==prior,'predicate-inputs')
        need(p['outcome']=='permit','predicate-'+p['outcome']);prior.append(ref)


def unique(refs,code='duplicate-reference'):
    need(len({c.key(r) for r in refs})==len(refs),code)


def history(db,ref):
    h=db.resolve(ref,'history');b=db.resolve(h['branch'],'branch')
    need(h['conversation']==b['conversation'] and h['lineage']==b['lineage'],'history-branch')
    turns,messages=branch_history(db,h['branch'])
    # Prefix cuts end at a whole immutable turn in this finite profile.
    need(h['turns']==turns[:len(h['turns'])],'history-turn-cut')
    expected=[]
    for tr in h['turns']:expected+=db.resolve(tr,'turn')['messages']
    need(h['messages']==expected,'history-message-cut')
    return h


def branch_history(db,ref):
    b=db.resolve(ref,'branch');turns=[];messages=[]
    if b['parent'] is not None:
        parent=history(db,b['parent']);need(parent['conversation']==b['conversation'] and parent['lineage']==b['lineage'],'branch-parent')
        turns=copy.deepcopy(parent['turns']);messages=copy.deepcopy(parent['messages'])
    unique(b['turns'])
    previous=turns[-1] if turns else None
    for tr in b['turns']:
        t=db.resolve(tr,'turn')
        need((t['conversation'],t['branch'],t['lineage'],t['previous'])==(b['conversation'],ref['id'],b['lineage'],previous),'turn-branch')
        unique(t['messages'])
        for mr in t['messages']:
            m=db.resolve(mr,'message');src,_=c.source(db,m['content'])
            need((m['conversation'],m['branch'],m['turn'],m['lineage'])==(b['conversation'],ref['id'],tr['id'],b['lineage']),'message-turn')
            need(m['author']==src['author'] and c.same_tenant(m['lineage'],src['lineage']),'message-provenance')
        turns.append(tr);messages+=t['messages'];previous=tr
    unique(turns);unique(messages)
    return turns,messages


def memory(db,ref):
    m=db.resolve(ref,'memory');cut=c.cut(db,m['cut'])
    need(c.same_tenant(m['lineage'],cut['lineage']),'memory-cut-lineage')
    unique(m['parents']);union=[]
    if m['parents']:need(len(m['parents'])>=2,'memory-merge-parents')
    for parent in m['parents']:
        p=memory(db,parent)
        need(c.same_tenant(p['lineage'],m['lineage']) and p['scope']==m['scope'] and p['owner']==m['owner'],'memory-expansion')
        for source in c.cut(db,p['cut'])['sources']:
            if source not in union:union.append(source)
    if m['parents']:need(cut['sources']==union,'memory-merge-coverage')
    if m['history'] is not None:
        h=history(db,m['history']);need(c.same_tenant(m['lineage'],h['lineage']),'memory-history-lineage')
        entries=[{'message':r,'source':db.resolve(r,'message')['content']} for r in h['messages']]
        need(m['history_entries']==entries,'memory-history-entries')
        expected=[]
        for entry in entries:
            if entry['source'] not in expected:expected.append(entry['source'])
        need(cut['sources']==expected,'memory-history-cut')
    else:need(not m['history_entries'],'memory-history-absence')
    return m


class Model:
    """Finite trusted seed + verified owner assertions; no loading live state."""
    def __init__(self,database,schemas=None):
        self.schemas=schemas or Schemas();db=Database(database,self.schemas)
        self._records=[copy.deepcopy(r) for r in db.data['records'] if r['ref']['kind'] in OWNED]
        self._heads={c.slot(r):copy.deepcopy(r) for r in db.current.values() if r['kind'] in MUTABLE}
        self._claims={c.slot(r['ref']) for r in self._records}
        self._bindings={c.key(r):r['digest'] for r in db.closure([r['ref'] for r in self._records])}
        self._replays={}

    def snapshot(self):
        return copy.deepcopy({'records':self._records,'current':list(self._heads.values())})

    def check_read(self,envelope):
        # Replay is a historical result, never a fresh consumption authorization.
        need(envelope['request']['operation'] in ('conversation.read','memory.retrieve','memory.reuse','memory.export'),'source-operation')
        q=envelope['request'];old=self._replays.get(q['idempotency'])
        if old is not None:need(old[0]==c.digest(q),'idempotency-conflict')
        checker=copy.deepcopy(self);checker._replays={}
        return checker.apply(envelope)

    def apply(self,envelope):
        self.schemas.check(envelope);e=copy.deepcopy(envelope);q=e['request']
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0]==c.digest(q),'idempotency-conflict');return copy.deepcopy(old[1])
        db=Database(e['database'],self.schemas);db.bind(e)
        need(q['identity_cut']==identity_cut(db),'identity-cut')
        deps=db.closure(q);check_proofs(db,q,e['proofs'],deps)
        bindings={c.key(r):r['digest'] for r in deps+e['proofs']}
        for k,d in bindings.items():need(k not in self._bindings or self._bindings[k]==d,'reference-rebind')
        observed=self._claims|{c.slot(r) for r in q['identity_cut']}
        op=q['operation'];fresh=[];compare=[];output=None
        decision=e['proofs'][1]  # BP01 source-cuts binds exact operation/result request.
        def publish(kind,identity,payload,previous=None):
            if kind in MUTABLE:
                payload=payload|{'predecessor':previous,'decision':decision,'application':q['idempotency']}
            r=c.record(kind,identity,payload,str(int(previous['revision'])+1) if previous else '1')
            fresh.append(r);return r['ref']
        if op.startswith('conversation.'):
            conv=db.resolve(q['conversation'],'conversation',current=True)
            need(c.same_tenant(conv['lineage'],q['lineage']),'conversation-lineage')
            unique(conv['participants']);compare.append((q['conversation'],q['conversation']))
            if 'branch' in q:
                b=db.resolve(q['branch'],'branch',current=True);branch_history(db,q['branch'])
                need(b['conversation']==q['conversation']['id'] and b['lineage']==conv['lineage'],'conversation-branch')
                compare.append((q['branch'],q['branch']))
            if op in ('conversation.read','conversation.branch'):
                h=history(db,q['history']);need(h['conversation']==q['conversation']['id'] and c.slot(h['branch'])==c.slot(q['branch']),'history-conversation')
                output=q['history']
                if op.endswith('.branch'):
                    need(('branch',q['target_id']) not in observed,'identity-reuse')
                    output=publish('branch',q['target_id'],{'lineage':conv['lineage'],'conversation':q['conversation']['id'],'parent':q['history'],'turns':[]})
            elif op=='conversation.append':
                ids=[('turn',q['turn_id'])]+[('message',m['id']) for m in q['messages']]
                need(len(ids)==len(set(ids)) and not set(ids)&observed,'identity-reuse')
                messages=[]
                for item in q['messages']:
                    src,_=c.source(db,item['content'])
                    need(src['author']==item['author'] and c.same_tenant(src['lineage'],conv['lineage']),'message-provenance')
                    messages.append(publish('message',item['id'],{'lineage':conv['lineage'],'conversation':q['conversation']['id'],
                        'branch':q['branch']['id'],'turn':q['turn_id'],'author':item['author'],'actor':q['actor'],'content':item['content'],'application':q['idempotency']}))
                turns,_=branch_history(db,q['branch'])
                turn=publish('turn',q['turn_id'],{'lineage':conv['lineage'],'conversation':q['conversation']['id'],'branch':q['branch']['id'],
                    'messages':messages,'previous':turns[-1] if turns else None,'application':q['idempotency']})
                output=publish('branch',q['branch']['id'],b|{'turns':b['turns']+[turn]},q['branch'])
            else:
                need(c.same_tenant(conv['lineage'],q['subject_lineage']),'cross-tenant-sharing')
                participants=copy.deepcopy(conv['participants'])
                if op.endswith('.share'):
                    need(q['subject'] not in participants,'participant-present');participants.append(q['subject'])
                else:
                    need(q['subject'] in participants,'participant-absent');participants.remove(q['subject'])
                output=publish('conversation',q['conversation']['id'],conv|{'participants':participants,'visibility':q['visibility']},q['conversation'])
        elif op in ('memory.store','memory.merge'):
            data=q['data'];cut=c.cut(db,data['cut'])
            need(data['lineage']==q['lineage'] and c.same_tenant(data['lineage'],cut['lineage']),'memory-lineage')
            if q['expected'] is None:need(('memory',q['target_id']) not in observed,'identity-reuse')
            else:
                oldmem=memory(db,q['expected']);db.resolve(q['expected'],current=True)
                need(q['expected']['id']==q['target_id'],'memory-target')
                compare.append((q['expected'],q['expected']))
                for field in ('lineage','authority','owner','scope','origin_session','role'):
                    need(data[field]==oldmem[field],'memory-owner-drift')
            unique(data['parents'])
            if op=='memory.merge':
                need(len(data['parents'])>=2,'memory-merge-parents');union=[]
                for parent in data['parents']:
                    m=memory(db,parent)
                    need(c.same_tenant(m['lineage'],data['lineage']) and m['scope']==data['scope'] and m['owner']==data['owner'],'memory-expansion')
                    for source in c.cut(db,m['cut'])['sources']:
                        if source not in union:union.append(source)
                need(cut['sources']==union,'memory-merge-coverage')
            else:need(not data['parents'],'store-parents')
            output=publish('memory',q['target_id'],data,q['expected'])
        else:
            m=memory(db,q['memory']);db.resolve(q['memory'],current=True);compare.append((q['memory'],q['memory']))
            need(c.same_tenant(m['lineage'],q['lineage']),'memory-destination-lineage')
            if op=='memory.retrieve':need(q['session']==m['origin_session'],'cross-session-action')
            if op=='memory.reuse':need(q['session']!=m['origin_session'],'same-session-reuse')
            output=q['memory']
        # All model comparisons use internal heads; supplied current slots cannot replace them.
        if any(self._heads.get(c.slot(ref))!=expected for ref,expected in compare):
            fresh=[];output=None;disposition='conflict'
        else:disposition='applied' if fresh else 'read'
        candidate_records=self._records.copy();heads=self._heads.copy()
        for r in fresh:
            self.schemas.check(r,'record')
            for ref in c.walk_refs(r):
                k,d=c.key(ref),ref['digest']
                need(k not in bindings or bindings[k]==d,'successor-rebind')
                need(k not in self._bindings or self._bindings[k]==d,'successor-rebind');bindings[k]=d
            candidate_records.append(r);observed.add(c.slot(r['ref']))
            if r['ref']['kind'] in MUTABLE:heads[c.slot(r['ref'])]=r['ref']
        # Validate generated Memory/source relations before any persistent model update.
        if fresh:
            merged={c.key(r['ref']):r for r in db.data['records']}
            merged.update({c.key(r['ref']):r for r in fresh})
            checkdb=Database({'records':list(merged.values()),'current':[]},self.schemas)
            for r in fresh:
                checkdb.closure(r['ref'])
                if r['ref']['kind']=='memory':memory(checkdb,r['ref'])
                if r['ref']['kind']=='branch':branch_history(checkdb,r['ref'])
        result={'disposition':disposition,'source':output,'records':fresh,'operation_authorized':False,'platform_gate':False}
        self._records,self._heads,self._claims=candidate_records,heads,observed
        self._bindings.update(bindings);self._replays[q['idempotency']]=(c.digest(q),copy.deepcopy(result))
        return copy.deepcopy(result)


def check_source():
    c.check_source()
    need(common.read_json(ROOT/'catalog.json')==common.read_json(ROOT.parent/'context_v1/catalog.json'),'source-projection-drift')


def main():
    import sys
    sys.path.insert(0,str(ROOT/'tests'))
    from test_conversation_contract import run_cases
    check_source();print(json.dumps(run_cases(),sort_keys=True))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args();main()
