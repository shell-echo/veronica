#!/usr/bin/env python3
"""CT31 finite composite accounting transaction; no real store or transport."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
PINS = (
 ('usage_v1','validate_usage.py','361f75033cf80211bbb73d8a73abccff6ae654fc1063524c20f8b2ee8e3ccca8'),
 ('usage_adjustment_v1','validate_adjustment.py','6529088f0fb29fcacbf7128bf1de1480872c16f5e21c88d9928dc4d2968ae2c2'),
 ('budget_v1','validate_budget.py','c33b38778fc034476578e8bb625df03dec3882ebf97da761d8952e841231c128'),
 ('settlement_v1','validate_settlement.py','0a6cbcf7f28240fac32a9a6c17850854421b351029e711601e6e81fb58cc6272'),
 ('usage_v1','schemas/usage.schema.json','a1b63347baa18fd9ad2209f269aa2804ce736b01b13a5d823ff11c21d629c54d'),
 ('usage_adjustment_v1','schemas/adjustment.schema.json','5411db49e087f7f69180ebf5783d13bc2ff4a8ce77aa4ef68f054bd9855b69bd'),
 ('budget_v1','schemas/budget.schema.json','5cd1789321173f4b633143e54f3b985a70e72884b835879d2c0591cb22b85e54'),
 ('settlement_v1','schemas/settlement.schema.json','b17d75274d78ce01d04055a6ed5602d9b69893b95679d2f25cd48765ea9aa49d'))
for directory, name, sha in PINS: launcher.checked(ROOT.parent/directory/name,sha)
s = launcher.load_checked('_ct31_settlement',ROOT.parent/PINS[3][0]/PINS[3][1],PINS[3][2])
u,j,b = s.u,s.j,s.b
c,common,need,Rejection = s.c,s.common,s.need,s.Rejection
OWNERS = {'usage':u,'adjustment':j,'budget':b,'settlement':s}
APPLICATION_OPS = ('begin-application','report-application','reconcile-application')
HISTORIES = ('source_history','authorization_history','usage_history',
             'adjustment_history','budget_history','owner_history')
NO_GRANTS = dict(operation_authorized=False,data_handling=False,dispatch=False,
    semantic_decision=False,commercial_balance=False,capacity=False,
    production_durability=False,platform_gate=False,contract_issued=False)


def composite_bytes(value):
    """Bound the composite container without weakening its owners' segment checks.

    The admitted JCS encoder is unchanged. Individual scalar restrictions still
    apply; owner schemas separately validate every nested envelope/database.
    """
    budget=[0,0]
    def walk(x,depth):
        need(depth<=32,'composite-depth'); budget[0]+=1
        need(budget[0]<=262144,'composite-nodes')
        if type(x) is dict:
            need(len(x)<=4096,'composite-width')
            for key,item in x.items():
                need(type(key) is str,'composite-key'); walk(key,depth+1); walk(item,depth+1)
        elif type(x) is list:
            need(len(x)<=4096,'composite-width')
            for item in x: walk(item,depth+1)
        else:
            common.json_value(x); budget[1]+=len(common.canonical_json(x))
            need(budget[1]<=32*1024*1024,'composite-size')
    walk(value,0); raw=common.rfc8785.dumps(value)
    need(len(raw)<=32*1024*1024,'composite-size'); return raw


def composite_digest(value):
    return 'sha256:'+hashlib.sha256(composite_bytes(value)).hexdigest()


def state(value):
    """Include private caches and nested owner state, excluding schema machinery."""
    # Tag *every* input type: tagging only sets collides with an ordinary tuple
    # whose contents happen to look like that tag. Tuple/dict keys and scalar
    # types must retain their identities too, including bool versus int.
    if type(value) is dict:
        return ('dict',tuple((state(k),state(value[k])) for k in sorted(value,key=repr)))
    if type(value) in (list,tuple,set):
        values=[state(v) for v in value]
        if type(value) is set: values.sort(key=repr)
        return (type(value).__name__,tuple(values))
    if hasattr(value,'__dict__'):
        return ('object',type(value).__module__,type(value).__name__,
                state({k:v for k,v in value.__dict__.items() if k not in ('schemas','_schemas')}))
    return ('scalar',type(value).__module__,type(value).__name__,value)


def same(left,right):
    if type(left) is not type(right): return False
    if type(left) is dict:
        if len(left)!=len(right): return False
        return all(same(a,b) and same(left[a],right[b])
                   for a,b in zip(sorted(left,key=repr),sorted(right,key=repr)))
    if type(left) in (list,tuple):
        return len(left)==len(right) and all(same(a,b) for a,b in zip(left,right))
    return left==right


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/accounting_application.schema.json')
        need(data.get('$id')=='urn:veronica:ct31:unissued:accounting-application'
             and data.get('$schema')==common.DIALECT,'schema-identity')
        # This schema has no external/dynamic references or format hooks.
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('$ref','$dynamicRef','$dynamicAnchor','format')),'schema-feature')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        self.validator=c.Draft202012Validator(data['$defs']['envelope'])

    def check(self,e):
        need(type(e) is dict and set(e)=={'idempotency','owner_envelope','payload_digest'},'envelope-shape')
        common.json_value(e['idempotency']); common.json_value(e['payload_digest'])
        need(next(self.validator.iter_errors(e),None) is None,'schema')
        common.identity_parts(['ct31.command','idempotency',e['idempotency']])


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed
        super().__init__('simulated response loss' if committed else 'simulated pre-commit crash')


def call_owner(function,*args):
    try: return function(*args)
    except tuple(set(m.Rejection for m in OWNERS.values())) as error:
        raise Rejection(error.layer,error.code) from None


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas()
        need(type(config) is dict and set(config)=={'family',*HISTORIES},'config-shape')
        need(type(config['family']) is str and config['family'] in OWNERS,'owner-family')
        total=0
        for name in HISTORIES:
            need(type(config[name]) is list and len(config[name])<=64,'bootstrap-limit')
            for event in config[name]:
                need(type(event) is dict,'bootstrap-event')
                total+=len(composite_bytes(event))
                need(total<=32*1024*1024,'bootstrap-size')
        family=config['family']
        unused=HISTORIES[2:5] if family in ('usage','budget') else HISTORIES[3:5] if family=='adjustment' else ()
        need(all(config[k]==[] for k in unused),'unused-history')
        need(all(e.get('request',{}).get('operation') not in APPLICATION_OPS for e in config['owner_history']),
             'bootstrap-application')
        args=[config['source_history'],config['authorization_history']]
        if family in ('adjustment','settlement'): args.append(config['usage_history'])
        if family=='settlement': args.extend([config['adjustment_history'],config['budget_history']])
        args.append(config['owner_history'])
        self._owner=call_owner(OWNERS[family].Model,*args)
        self.config=copy.deepcopy(config); self.config_digest=composite_digest(config)
        self._records,self._applied,self._replays,self._reconciled={},{},{},{}
        self._history=[]; self._bytes=0
        need(type(history) in (tuple,list) and len(history)<=64,'history-limit')
        # Private replay avoids recursively re-verifying every prefix. Live methods
        # validate the complete result before any cached read or mutation.
        for event in history: self._event(event)

    def history(self): return copy.deepcopy(self._history)

    def snapshot(self):
        return copy.deepcopy(dict(owner=self._owner.snapshot(),records=list(self._records.values()),
            applied=self._applied,replays=self._replays,reconciled=self._reconciled,
            config_digest=self.config_digest,history=self._history))

    def resolve(self,ref,kind=None):
        row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference')
        need(c.record(ref['kind'],ref['id'],row['payload'],ref['revision'])==row,'owned-digest')
        return copy.deepcopy(row['payload'])

    def command(self,idempotency,owner_envelope):
        result=dict(idempotency=idempotency,owner_envelope=copy.deepcopy(owner_envelope))
        result['payload_digest']=composite_digest([self.config_digest,idempotency,owner_envelope])
        return result

    def _decode(self,e):
        self.schemas.check(e)
        call_owner(self._owner.schemas.check,e['owner_envelope'])
        q=e['owner_envelope']['request']
        need(q['operation'] in APPLICATION_OPS and q['issuer']=='BP04','executor-command')
        need(e['payload_digest']==self.command(e['idempotency'],e['owner_envelope'])['payload_digest'],'payload-digest')

    def _append(self,kind,identity,payload):
        row=c.record(kind,identity,payload)
        need(c.key(row['ref']) not in self._records,'record-conflict')
        self._records[c.key(row['ref'])]=row
        return copy.deepcopy(row['ref'])

    def _owner_fact(self,ref):
        payload=call_owner(self._owner.resolve,ref,ref['kind'])
        need(c.record(ref['kind'],ref['id'],payload,ref['revision'])['ref']==ref,'owner-digest')
        return payload

    def _proof(self,ref):
        p=self.resolve(ref,'accounting-application-entry')
        app=self._owner_fact(p['application'])
        need(app['status']=='applied' and app['decision']==p['decision'] and app['attempt']==p['attempt'],'application-binding')
        for key in ('claim','watermark'):
            need(app[key]==p[key],'application-binding'); self._owner_fact(p[key])
        field='successor' if self.config['family']=='settlement' else 'entry'
        need(app[field]==p['successor'],'application-binding')
        self._owner_fact(p['successor']); self._owner_fact(p['decision'])
        self._owner_fact(p['publication']); return p

    def _execute(self,e):
        result=call_owner(self._owner.apply,e['owner_envelope'])
        entry=outbox=None
        if result.get('application_outcome')=='applied':
            appref=result['application']; app=self._owner_fact(appref); decision=app['decision']
            entry=self._applied.get(c.key(decision))
            field='successor' if self.config['family']=='settlement' else 'entry'
            binding=dict(decision=decision,application=appref,attempt=app['attempt'],
                         successor=result[field],claim=result['claim'],watermark=result['watermark'])
            if entry is not None:
                p=self._proof(entry)
                need(all(p[k]==v for k,v in binding.items()),'application-conflict')
                claims=[r['payload'] for r in self._records.values()
                        if r['ref']['kind']=='accounting-publication-claim' and r['payload']['application_entry']==entry]
                need(len(claims)==1,'publication-claim'); outbox=claims[0]['outbox']
            else:
                need(not result.get('historical',False),'unmanaged-application')
                publications=[r for r in result['records'] if r['ref']['kind'].endswith('-publication-intent')]
                need(len(publications)==1,'publication-binding')
                publication=publications[0]; identity=c.digest([self.config_digest,decision])
                # Link claim/outbox without a circular Digest: application binds the
                # owner claim; the outer publication claim points back to it below.
                p=dict(issuer='BP04-AccountingApplication',family=self.config['family'],
                    config=self.config_digest,command=e['payload_digest'],
                    publication=publication['ref'],**binding)
                entry=self._append('accounting-application-entry',identity,p)
                self._proof(entry)
                payload=dict(family=self.config['family'],application_entry=entry,**binding)
                raw=common.canonical_json(payload)
                outbox=self._append('accounting-outbox',identity,dict(issuer='BP04-AccountingApplication',
                    application_entry=entry,owner_publication=publication['ref'],
                    payload=payload,payload_digest=c.digest(payload),byte_length=len(raw)))
                self._append('accounting-publication-claim',identity,dict(decision=decision,
                    application_entry=entry,outbox=outbox))
                self._applied[c.key(decision)]=entry
        return dict(owner_result=result,application_entry=entry,outbox=outbox,
                    fixture_conformant=True,**NO_GRANTS)

    def _knowledge(self,identity):
        cached=self._replays.get(identity); need(cached is not None,'command-missing')
        if cached['response']=='lost' and identity not in self._reconciled:
            return dict(outcome='unknown',**NO_GRANTS)
        if identity in self._reconciled:
            ref=self._reconciled[identity]; p=self.resolve(ref)
            self._proof(p['application_entry'])
            return dict(outcome='applied',reconciliation=ref,application_entry=p['application_entry'],**NO_GRANTS)
        result=copy.deepcopy(cached['result'])
        result['outcome']=result['owner_result'].get('application_outcome','unresolved')
        return result

    def _recover(self,identity):
        knowledge=self._knowledge(identity)
        if knowledge['outcome']!='unknown' or identity in self._reconciled: return knowledge
        cached=self._replays[identity]; old=cached['result']['owner_result'].get('application')
        if old is None: return knowledge
        observed=self._owner_fact(old); entry=self._applied.get(c.key(observed['decision']))
        if entry is None: return knowledge
        p=self._proof(entry)
        need(p['attempt']==observed['attempt'],'reconciliation-attempt')
        ref=self._append('accounting-reconciliation',c.digest([self.config_digest,identity]),
            dict(issuer='BP04-AccountingApplication',command=cached['envelope']['payload_digest'],
                 application_entry=entry,decision=p['decision'],attempt=p['attempt'],outcome='applied'))
        self._reconciled[identity]=ref
        return self._knowledge(identity)

    def _event(self,event):
        need(type(event) is dict and event.get('operation') in ('execute','recover'),'history-event')
        if event['operation']=='execute':
            need(set(event)=={'operation','envelope','response'} and event['response'] in ('received','lost'),'history-event')
            e=event['envelope']; self._decode(e)
            need(e['idempotency'] not in self._replays,'duplicate-history-event')
        else:
            need(set(event)=={'operation','idempotency'},'history-event')
            common.json_value(event['idempotency'])
            need(type(event['idempotency']) is str,'command-identity')
            need(event['idempotency'] not in self._reconciled,'duplicate-recovery')
        size=len(composite_bytes(event))
        need(len(self._history)<64 and self._bytes+size<=32*1024*1024,'history-limit')
        if event['operation']=='execute':
            result=self._execute(e)
            self._replays[e['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result),response=event['response'])
        else:
            result=self._recover(event['idempotency'])
            need(event['idempotency'] in self._reconciled,'unproved-recovery')
        self._history.append(copy.deepcopy(event)); self._bytes+=size
        return copy.deepcopy(result)

    def _integrity(self):
        reference=Model(self.config,self._history,schemas=self.schemas)
        need(same(state(self),state(reference)),'owned-state-integrity')

    def apply(self,envelope,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook')
        self._integrity(); self._decode(envelope)
        cached=self._replays.get(envelope['idempotency'])
        if cached is not None:
            need(same(cached['envelope'],envelope),'idempotency-conflict')
            if cached['response']=='lost': return copy.deepcopy(self._knowledge(envelope['idempotency']))
            return copy.deepcopy(cached['result'])
        staged=copy.deepcopy(self)
        result=staged._event(dict(operation='execute',envelope=envelope,
                                  response='lost' if fail_at=='after_commit' else 'received'))
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result

    def knowledge(self,identity):
        self._integrity(); return copy.deepcopy(self._knowledge(identity))

    def reconcile(self,identity):
        self._integrity()
        staged=copy.deepcopy(self); result=staged._recover(identity)
        if len(staged._reconciled)==len(self._reconciled): return copy.deepcopy(result)
        # Re-run on a fresh staged state so journal replay is the only mutation path.
        staged=copy.deepcopy(self); result=staged._event(dict(operation='recover',idempotency=identity))
        self.__dict__=staged.__dict__; return result


SOURCE_SPEC = (('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Accounting decision application', '## Dispatch knowledge and external side effects'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Accounting authority map', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP04-002-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP04-002-R1 -->'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Information layers'))


def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        text=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        content=start+text.split(start,1)[1]
        if end: content=content.split(end,1)[0]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT/'tests')); from test_accounting_application_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
