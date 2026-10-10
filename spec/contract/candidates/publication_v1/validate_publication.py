#!/usr/bin/env python3
"""CT30 finite transactional publication oracle; no transport or durable storage."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct30_records', ROOT.parent/'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context':'74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope':'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor':'68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture':'65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items():
    launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
NO_GRANTS = dict(operation_authorized=False,data_handling=False,physical_delivery=False,
    semantic_completion=False,ledger_applied=False,production_durability=False,
    platform_gate=False,contract_issued=False)
ROLE_MAP = {'authorization':('BP03-Authorization','authorized'),
            'handling':('BP03R2-DataHandling','allowed'),
            'lease':('BP04-ResourceLifecycle','active')}
PUBLICATION = 'BP04-PublicationReliability'
INBOX = 'BP04-InboxReliability'


def ordered(values):
    return sorted(values,key=common.canonical_json)


def guard_id(config_digest, stream, role):
    return 'guard-'+c.digest([config_digest,stream,role])[7:]


def same_state(left,right):
    """Typed equality, including internal tuple keys; True must not equal 1."""
    if type(left) is not type(right): return False
    if type(left) is dict:
        if len(left)!=len(right): return False
        pairs=zip(sorted(left,key=repr),sorted(right,key=repr))
        return all(same_state(a,b) and same_state(left[a],right[b]) for a,b in pairs)
    if type(left) in (list,tuple):
        return len(left)==len(right) and all(same_state(a,b) for a,b in zip(left,right))
    return left==right


def bounded(value, definition):
    # Segmented schema validation retains the admitted primitive size/depth limits.
    if definition != 'envelope':
        common.json_value(value); return len(common.canonical_json(value))
    need(type(value) is dict and set(value)=={'request','database','payload_digest'},'container-shape')
    db=value['database']; need(type(db) is dict and set(db)=={'records','current'},'container-shape')
    need(type(db['records']) is list and len(db['records'])<=48,'record-count')
    total=0
    for item in (value['request'],value['payload_digest'],db['current'],*db['records']):
        common.json_value(item); total+=len(common.canonical_json(item))
    need(total<=512*1024,'envelope-size'); return total


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/publication.schema.json')
        need(data.get('$id')=='urn:veronica:ct30:unissued:publication' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
        self.lineage=c.reuse.Schemas()

    def check(self,value,definition='envelope'):
        bounded(value,definition)
        need(definition in self.validator.schema['$defs'],'schema-definition')
        v=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(v.iter_errors(value),None) is None,'schema')
        def labels(x):
            if type(x) is dict:
                for key,child in x.items():
                    if key not in ('content_hex','value'): labels(child)
            elif type(x) is list:
                for child in x: labels(child)
            elif type(x) is str: common.identity_parts(['ct30.label','value',x])
        labels(value)


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed
        super().__init__('simulated response loss' if committed else 'simulated pre-commit crash')


class Model:
    """Only config plus complete admitted command history can restore this oracle."""
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        lineage=c.reuse.Snapshot(config['lineage'],self.schemas.lineage)
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']==lineage.actor_scope(config['actor']) and config['scope']['kind']=='principal','same-principal-profile')
        need(0<len(config['streams'])<=8 and 0<len(config['routes'])<=8,'profile-empty')
        need(config['streams']==ordered(config['streams']) and config['routes']==ordered(config['routes']),'profile-order')
        self._streams={x['id']:x for x in config['streams']}; self._routes={x['id']:x for x in config['routes']}
        need(len(self._streams)==len(config['streams']) and len(self._routes)==len(config['routes']),'profile-duplicate')
        need(all(x['owner'] not in (PUBLICATION,INBOX,*[r[0] for r in ROLE_MAP.values()]) for x in self._streams.values()),'owner-role')
        for r in self._routes.values():
            need(r['source'] in self._streams and r['destination'] in self._streams and r['source']!=r['destination'],'route-binding')
            if r['external_idempotency'] is not None:
                need(r['external_idempotency']['kind']=='external-idempotency-contract','idempotency-contract')
        self._records,self._heads,self._replays,self._finals={},{},{},{}
        self._sequences={r:0 for r in self._routes}; self._watermarks={r:None for r in self._routes}
        self._bindings,self._observed,self._fences={},{},{}
        self._history=[]; self._bytes=0
        # Wall time remains an observation, not a global ordering/lifecycle writer.
        for event in history: self.apply(event)

    def history(self): return copy.deepcopy(self._history)
    def records(self): return copy.deepcopy(list(self._records.values()))
    def head(self,stream): return copy.deepcopy(self._heads.get(stream))
    def watermark(self,route): return copy.deepcopy(self._watermarks[route])

    def resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref')
        row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference')
        need(c.record(ref['kind'],ref['id'],row['payload'],ref['revision'])==row,'owned-digest')
        return copy.deepcopy(row['payload'])

    def _bind(self,ref):
        k=c.key(ref); need(k not in self._bindings or self._bindings[k]==ref['digest'],'reference-rebind')
        self._bindings[k]=ref['digest']

    def _append(self,kind,identity,payload,revision='1'):
        row=c.record(kind,identity,payload,revision); k=c.key(row['ref'])
        need(k not in self._records,'fact-identity-conflict'); self._bind(row['ref'])
        self._records[k]=row; need(len(self._records)<=512,'fact-limit'); return copy.deepcopy(row['ref'])

    def _route(self,route):
        need(route in self._routes,'route-missing'); return self._routes[route]

    def _location(self,q):
        op=q['operation']
        if op=='commit':
            r=self._route(q['route']); need(q['stream']==r['source'],'source-route'); return r,q['stream']
        if op in ('ack','consume'):
            attempt=self.resolve(q['attempt'],'publication-attempt' if op=='ack' else 'inbox-attempt')
            entry=attempt['entry']
        else: entry=q['entry']
        out=self.resolve(entry,'outbox'); r=self._route(out['route'])
        return r, r['source'] if op in ('publish','ack') else r['destination']

    def _guards(self,e,stream):
        q=e['request']; db=e['database']; rows={}; current={}
        for row in db['records']:
            ref,p=row['ref'],row['payload']
            need(ref['kind']=='guard' and c.record('guard',ref['id'],p,ref['revision'])==row,'guard-digest')
            need(c.key(ref) not in rows,'duplicate-record'); rows[c.key(ref)]=row
            self._bind(ref)
            role=p['role']; sid=next((s for s in self._streams if guard_id(self.config_digest,s,role)==ref['id']),None)
            need(sid is not None and p['issuer']==ROLE_MAP[role][0],'guard-owner')
            need(p['scope']==self.config['scope'] and p['actor']==self.config['actor'],'guard-lineage')
            need(p['valid_from']<p['expires_at'],'guard-interval')
            if role!='lease': need(p['generation'] is None and p['token'] is None,'guard-fields')
            else:
                need(type(p['generation']) is int and p['generation']>0 and type(p['token']) is str,'lease-fields')
                fence=(sid,p['generation']); old=self._fences.get(fence)
                need(old is None or old==p['token'],'fence-rebind'); self._fences[fence]=p['token']
            old=self._observed.get(ref['id']); n=int(ref['revision'])
            if old is None or n>int(old['revision']): self._observed[ref['id']]=copy.deepcopy(ref)
        for ref in db['current']:
            need(c.key(ref) in rows and rows[c.key(ref)]['ref']==ref,'current-missing')
            need(ref['id'] not in current,'multiple-current'); current[ref['id']]=ref
        result={}
        for role,(issuer,outcome) in ROLE_MAP.items():
            identity=guard_id(self.config_digest,stream,role); ref=current.get(identity)
            need(ref is not None and self._observed.get(identity)==ref,'guard-stale')
            p=rows[c.key(ref)]['payload']
            need(p['intent']==e['payload_digest'] and p['state']=='active' and p['outcome']==outcome,'guard-negative-or-unbound')
            need(p['valid_from']<=q['now']<p['expires_at'],'guard-expired')
            if role=='lease':
                need(p['generation']==max(g for (s,g) in self._fences if s==stream),'stale-fencing')
            result[role]=dict(ref=copy.deepcopy(ref),payload=copy.deepcopy(p))
        return result

    def _observation(self,q,kind,entry,extra):
        row=q['observation']; ref,p=row['ref'],row['payload']; out=self.resolve(entry,'outbox')
        need(ref['kind']==kind and c.record(kind,ref['id'],p,ref['revision'])==row,'observation-digest')
        self._bind(ref)
        expected=dict(issuer={'protected-transport':'protected-transport','protected-ack':'protected-transport','protected-delivery':'protected-delivery'}[kind],
            entry=entry,source=out['source'],destination=out['destination'],purpose=out['purpose'],
            payload_digest=out['payload_digest'],byte_length=out['byte_length'],**extra)
        need(all(p[k]==v for k,v in expected.items()),'observation-binding')
        need(p['start']<=p['end']<=q['now'],'observation-interval')
        return copy.deepcopy(row)

    def _state(self,q,stream,transaction,cause,guards):
        expected=self._heads.get(stream)
        need(q['expected']==expected,'state-cas')
        previous=self.resolve(expected,'owner-state') if expected else None
        revision=str(int(expected['revision'])+1) if expected else '1'
        identity='state-'+c.digest([self.config_digest,stream])[7:]
        payload=dict(writer=q['issuer'],stream=stream,scope=self.config['scope'],actor=self.config['actor'],
            previous=expected,value=q['value'],transaction=transaction,cause=cause,recorded_at=q['now'],
            idempotency=q['idempotency'],config=self.config_digest,
            authorization=guards['authorization']['ref'],handling=guards['handling']['ref'],resource=guards['lease']['ref'])
        if previous: need(previous['stream']==stream and previous['writer']==q['issuer'],'state-owner')
        state=self._append('owner-state',identity,payload,revision); self._heads[stream]=state; return state

    def _outbox(self,q,route,content_hex,state,transaction,guards):
        r=self._route(route); need(r['source']==self.resolve(state,'owner-state')['stream'],'forward-route')
        raw=bytes.fromhex(content_hex); content=common.parse_json(raw)
        need(common.canonical_json(content)==raw,'noncanonical-payload')
        self._sequences[route]+=1
        payload=dict(writer=q['issuer'],source=r['source'],destination=r['destination'],consumer=self._streams[r['destination']]['owner'],
            source_fact=state,source_transaction=transaction,scope=self.config['scope'],actor=self.config['actor'],
            route=route,purpose=r['purpose'],ordering_key=[self.config_digest,r['source'],route],sequence=self._sequences[route],
            content_hex=content_hex,payload_digest='sha256:'+hashlib.sha256(raw).hexdigest(),byte_length=len(raw),
            idempotency=q['idempotency'],authorization=guards['authorization']['ref'],handling=guards['handling']['ref'],recorded_at=q['now'])
        return self._append('outbox','message-'+c.digest([transaction,route])[7:],payload)

    def _fact(self,q,kind,payload):
        return self._append(kind,kind+'-'+c.digest([self.config_digest,q['issuer'],q['idempotency']])[7:],
            dict(payload,writer=q['issuer'],idempotency=q['idempotency'],recorded_at=q['now'],scope=self.config['scope'],actor=self.config['actor']))

    def knowledge(self,entry):
        self._integrity()
        return self._knowledge(entry)

    def _knowledge(self,entry):
        self.resolve(entry,'outbox')
        attempts=[r['ref'] for r in self._records.values()
                  if r['ref']['kind']=='publication-attempt' and r['payload']['entry']==entry]
        outcomes=[]
        for attempt in attempts:
            results={r['payload']['result'] for r in self._records.values()
                     if r['ref']['kind']=='publication-receipt' and r['payload']['attempt']==attempt}
            known=results-{'unknown'}
            outcomes.append(next(iter(known)) if len(known)==1 else 'unknown')
        # An acknowledgement for one attempt cannot settle a different lost attempt.
        return outcomes[0] if outcomes and len(set(outcomes))==1 else 'unknown'

    def _execute(self,e):
        q=e['request']; op=q['operation']; r,stream=self._location(q)
        owner=PUBLICATION if op in ('publish','ack') else INBOX if op=='receive' else self._streams[stream]['owner']
        need(q['issuer']==owner,'writer-authority')
        # A final receipt is historical resolution, never a fresh authorized action.
        if op=='consume':
            attempt=self.resolve(q['attempt'],'inbox-attempt'); entry=attempt['entry']
            plan=c.digest({k:q[k] for k in ('expected','value','forward')})
            final=self._finals.get(c.key(entry))
            if final:
                receipt=self.resolve(final,'inbox-receipt')
                need(receipt['plan']==plan,'message-effect-conflict')
                return dict(receipt=final,state=receipt['successor'],outbox=receipt['outbox'],historical=True)
        guards=self._guards(e,stream)
        transaction='transaction-'+c.digest([self.config_digest,q['issuer'],q['idempotency']])[7:]
        if op=='commit':
            state=self._state(q,stream,transaction,None,guards)
            outbox=self._outbox(q,r['id'],q['content_hex'],state,transaction,guards)
            return dict(state=state,outbox=outbox)
        if op=='publish':
            entry=q['entry']; out=self.resolve(entry,'outbox')
            previous=[x['payload'] for x in self._records.values() if x['ref']['kind']=='publication-attempt' and x['payload']['entry']==entry]
            if any(x['observation']['payload']['disposition']!='not_dispatched' for x in previous):
                need(r['external_idempotency'] is not None,'unsafe-publication-retry')
            lease=guards['lease']['payload']
            observation=self._observation(q,'protected-transport',entry,dict(generation=lease['generation'],token=lease['token']))
            attempt=self._fact(q,'publication-attempt',dict(entry=entry,destination=out['destination'],
                observation=observation,generation=lease['generation'],token=lease['token'],
                external_idempotency=r['external_idempotency'],authorization=guards['authorization']['ref'],handling=guards['handling']['ref']))
            return dict(attempt=attempt)
        if op=='ack':
            attempt=self.resolve(q['attempt'],'publication-attempt'); entry=attempt['entry']; out=self.resolve(entry,'outbox')
            observation=self._observation(q,'protected-ack',entry,dict(attempt=q['attempt']))
            need(observation['payload']['start']>=attempt['observation']['payload']['start'],'ack-before-attempt')
            result=observation['payload']['result']
            need(not (attempt['observation']['payload']['disposition']=='not_dispatched' and result=='succeeded'),'contradictory-ack')
            receipt=self._fact(q,'publication-receipt',dict(entry=entry,attempt=q['attempt'],observation=observation,
                result=result,payload_digest=out['payload_digest'],destination=out['destination']))
            return dict(receipt=receipt,knowledge=self._knowledge(entry))
        if op=='receive':
            entry=q['entry']; out=self.resolve(entry,'outbox')
            observation=self._observation(q,'protected-delivery',entry,dict(consumer=self._streams[stream]['owner']))
            attempt=self._fact(q,'inbox-attempt',dict(entry=entry,message_identity=entry['id'],payload_digest=out['payload_digest'],
                source=out['source'],destination=out['destination'],consumer=self._streams[stream]['owner'],observation=observation))
            return dict(attempt=attempt)
        need(op=='consume','operation'); out=self.resolve(entry,'outbox')
        mark=self._watermarks[r['id']]; previous=self.resolve(mark,'source-watermark') if mark else None
        need(out['sequence']==(previous['sequence']+1 if previous else 1),'stream-gap-or-stale')
        state=self._state(q,stream,transaction,entry,guards)
        nextbox=self._outbox(q,q['forward']['route'],q['forward']['content_hex'],state,transaction,guards) if q['forward'] else None
        watermark=self._fact(q,'source-watermark',dict(route=r['id'],source=out['source'],destination=out['destination'],
            ordering_key=out['ordering_key'],sequence=out['sequence'],previous=mark,entry=entry,successor=state,transaction=transaction))
        receipt=self._fact(q,'inbox-receipt',dict(entry=entry,attempt=q['attempt'],message_identity=entry['id'],
            payload_digest=out['payload_digest'],source=out['source'],destination=out['destination'],consumer=owner,
            successor=state,watermark=watermark,outbox=nextbox,transaction=transaction,plan=plan))
        self._watermarks[r['id']]=watermark; self._finals[c.key(entry)]=receipt
        return dict(receipt=receipt,state=state,outbox=nextbox,watermark=watermark)

    def _integrity(self):
        # History is the sole supported restoration input. Verify every derived
        # fact AND index together, including absence of an atomic transaction member.
        # Reconstruct into a disposable instance; do not repair/select a winner.
        need(type(self._history) is list and len(self._history)<=64,'history-limit')
        reference=Model(self.config,schemas=self.schemas)
        for event in self._history: reference._accept(event)
        actual={k:v for k,v in self.__dict__.items() if k!='schemas'}
        expected={k:v for k,v in reference.__dict__.items() if k!='schemas'}
        need(same_state(actual,expected),'owned-state-integrity')

    def _accept(self,envelope):
        # Private reconstruction/staging primitive. Its disposable receiver is
        # never exposed as the live model until apply verifies and commits it.
        self.schemas.check(envelope); e=copy.deepcopy(envelope); q=e['request']
        need(q['config']==self.config_digest and q['scope']==self.config['scope'] and q['actor']==self.config['actor'],'request-binding')
        need(c.digest(q)==e['payload_digest'],'request-digest')
        replay=self._replays.get((q['issuer'],q['idempotency']))
        if replay:
            need(replay[0]==e['payload_digest'],'idempotency-conflict')
            return copy.deepcopy(replay[1])
        need(len(self._history)<64 and self._bytes+bounded(e,'envelope')<=8*1024*1024,'history-limit')
        result=self._execute(e); result.update(fixture_conformant=True,**NO_GRANTS)
        self._history.append(e); self._bytes+=bounded(e,'envelope')
        self._replays[(q['issuer'],q['idempotency'])]=(e['payload_digest'],copy.deepcopy(result))
        return copy.deepcopy(result)

    def apply(self,envelope,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook')
        self._integrity()
        staged=copy.deepcopy(self,{id(self.schemas):self.schemas})
        result=staged._accept(envelope)
        if len(staged._history)==len(self._history): return result
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return copy.deepcopy(result)


SOURCE_SPEC=(
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Scope and authority boundary','## Accounting decision application'),
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Resource lifecycle, Lease, fencing, and time','## Provider convergence, delivery, and migration'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP04-001-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP04-001-R1 -->'),
 ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Logical context and fact authority matrix','## Information layers'),
 ('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md','d64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45','## Authorization lineage and contraction','## Approval and control boundary'),
 ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md','5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f','## Classification and handling','## Retention, hold, and deletion'))


def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        text=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=start+text.split(start,1)[1].split(end,1)[0]))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT/'tests')); from test_publication_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
