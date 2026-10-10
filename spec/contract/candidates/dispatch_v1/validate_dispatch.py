#!/usr/bin/env python3
"""CT32 bounded BP04 dispatch knowledge oracle. No transport or execution."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
c=launcher.load_checked('_ct32_records',ROOT.parent/'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common,need,Rejection=c.common,c.need,c.Rejection
for name,sha in {'context':'74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
 'scope':'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
 'actor':'68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
 'fixture':'65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}.items():
    launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
TRANSFORMATION_PINS={'run.py':'a6b29834c2a02922d72c8436f6f85702967493a8957f6a8ec3e5379c08493a3f',
 'validate_transformation.py':'867be92c42484cd68899c4129f29c0ad43a7abcf347684691abf03717762ccd9',
 'schemas/transformation.schema.json':'2b8470a230ed3a42a9b2642165076f5b20bf3fd75762afd5450d97b05eaf7692'}
for name,sha in TRANSFORMATION_PINS.items(): launcher.checked(ROOT.parent/'transformation_v1'/name,sha)
t=launcher.load_checked('_ct32_transformation',ROOT.parent/'transformation_v1/validate_transformation.py',
    TRANSFORMATION_PINS['validate_transformation.py'])
OWNER='BP04-DispatchReliability'
ROLES={'authorization':'BP03-Authorization','safety':'BP03-Safety','handling':'BP03-DataHandling',
       'eligibility':'BP02-Lifecycle','lease':'BP04-ResourceLifecycle'}
SOURCES={'transport':('protected-transport',('not_sent','accepted','response_lost')),
 'callback':('BP04-ProviderConvergence',('succeeded','failed','cancelled')),
 'poll':('BP04-ProviderConvergence',('succeeded','failed','cancelled')),
 'control':('BP03-Control',('cancel_requested','cancel_ack','user_stop','disconnect','revoked')),
 'delivery':('BP04-Delivery',('delivery_final',))}
NO_GRANTS=dict(operation_authorized=False,dispatch=False,semantic_completion=False,
    physical_delivery=False,usage_recognized=False,production_durability=False,
    platform_gate=False,contract_issued=False)


def same(a,b):
    if type(a) is not type(b): return False
    if type(a) is dict:
        if len(a)!=len(b): return False
        return all(same(x,y) and same(a[x],b[y]) for x,y in zip(sorted(a,key=repr),sorted(b,key=repr)))
    if type(a) in (list,tuple): return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def guard_id(config_digest,role): return c.digest(['ct32.guard',config_digest,role])
def command_digest(config_digest,request): return c.digest([config_digest,request])
def payload_digest(config_digest,request,guards): return c.digest([config_digest,request,guards])


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/dispatch.schema.json')
        need(data.get('$id')=='urn:veronica:ct32:unissued:dispatch' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry); self.lineage=c.reuse.Schemas()

    def check(self,value,definition):
        common.json_value(value); common.canonical_json(value)
        v=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(v.iter_errors(value),None) is None,'schema')
        def labels(x):
            if type(x) is dict:
                for child in x.values(): labels(child)
            elif type(x) is list:
                for child in x: labels(child)
            elif type(x) is str: common.identity_parts(['ct32.label','value',x])
        labels({k:v for k,v in value.items() if k!='payload'} if definition=='config' else value)


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed; super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        lineage=c.reuse.Snapshot(config['lineage'],self.schemas.lineage)
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind'] in ('tenant','principal') and config['actor']['kind']=='tenant_principal',
             'tenant-principal-profile')
        lineage.contraction(config['scope'],lineage.actor_scope(config['actor']))
        for field,kind in [('provider','provider-binding'),('configuration','configuration'),
                           ('capability','port'),('profile','profile')]:
            need(config[field]['kind']==kind,'config-reference-kind')
        expected=('capability-invocation','transformation-revision') if config['family']=='capability' else ('platform-technical-operation',)
        need(config['operation']['kind'] in expected,'operation-family')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        self.inputs_digest=c.digest(config['payload']); self.byte_length=len(common.canonical_json(config['payload']))
        self._records={}; self._attempts=[]; self._observations=[]; self._head=None
        self._outcomes=[]; self._replays={}; self._bindings={}; self._sources={}
        self._guards={}; self._fence=None; self._now=0; self._history=[]
        for ref in c.walk_refs(config): self._bind(ref)
        contract=config['external_idempotency']
        if contract is not None:
            self._record_check(contract,'external-idempotency-contract','idempotency')
            p=contract['payload']
            need(p['issuer']=='protected-provider-contract' and p['operation']==config['operation']
                and p['provider']==config['provider'] and p['configuration']==config['configuration']
                and p['payload_digest']==self.inputs_digest and p['valid_from']<p['expires_at'],'idempotency-binding')
        need(type(history) in (tuple,list) and len(history)<=32,'history-limit')
        for e in history:
            before=len(self._history)
            self._execute(e)
            # A persisted journal has one event per committed command. Live
            # request retries are idempotent but are not duplicate journal rows.
            need(len(self._history)==before+1,'duplicate-history-command')

    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):
        reference=Model(self.config,self._history,self.schemas)
        need(same(self._view(),reference._view()),'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self,ref,kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref,kind))
    def knowledge(self):
        self._integrity()
        return dict(current=copy.deepcopy(self._head),
                    outcome=copy.deepcopy(self._resolve(self._head)) if self._head else None,**NO_GRANTS)
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref'); row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference')
        return row['payload']
    def _bind(self,ref):
        key=c.key(ref); old=self._bindings.get(key)
        need(old is None or old==ref['digest'],'reference-rebind'); self._bindings[key]=ref['digest']
    def _append(self,kind,identity,payload,revision='1'):
        row=c.record(kind,identity,payload,revision); self._bind(row['ref'])
        need(c.key(row['ref']) not in self._records,'record-conflict')
        self._records[c.key(row['ref'])]=row; need(len(self._records)<=256,'fact-limit')
        return copy.deepcopy(row['ref'])
    def _record_check(self,row,kind,definition):
        self.schemas.check(row,'record'); self.schemas.check(row['payload'],definition)
        ref=row['ref']; need(ref['kind']==kind and c.record(kind,ref['id'],row['payload'],ref['revision'])==row,'evidence-digest')
        for reference in c.walk_refs(row): self._bind(reference)
    def _binding(self):
        return dict(config=self.config_digest,operation=self.config['operation'],family=self.config['family'],
            capability=self.config['capability'],profile=self.config['profile'],provider=self.config['provider'],
            configuration=self.config['configuration'],scope=self.config['scope'],actor=self.config['actor'],
            purpose=self.config['purpose'],payload_digest=self.inputs_digest,byte_length=self.byte_length,
            external_idempotency=None if self.config['external_idempotency'] is None else self.config['external_idempotency']['ref'])
    def _current_guards(self,e):
        q=e['request']; need(q['now']>=self._now,'clock-rollback')
        digest=command_digest(self.config_digest,q); result={}
        need([r['payload'].get('role') for r in e['guards']]==list(ROLES),'guard-closure')
        for row in e['guards']:
            self._record_check(row,'dispatch-guard','guard'); ref,p=row['ref'],row['payload']; role=p['role']
            need(ref['id']==guard_id(self.config_digest,role) and p['issuer']==ROLES[role]
                and p['config']==self.config_digest and p['command']==digest,'guard-binding')
            old=self._guards.get(role)
            need(old is None or int(ref['revision'])>=int(old['revision']),'guard-stale')
            need(p['valid_from']<=q['now']<p['expires_at'],'guard-expired')
            if role=='lease':
                need(type(p['generation']) is int and p['generation']>0 and type(p['token']) is str and p['token'],'lease-fields')
                if self._fence is not None:
                    n,token=self._fence
                    need(p['generation']>=n and (p['generation']!=n or p['token']==token),'fencing')
                self._fence=(p['generation'],p['token'])
            else: need(p['generation'] is None and p['token'] is None,'guard-fields')
            self._guards[role]=copy.deepcopy(ref); result[role]=p
        self._now=q['now']; return result
    def _proof(self,row,attempt,definition,kind):
        self._record_check(row,kind,definition); p=row['payload']; a=self._resolve(attempt,'attempt')
        need(p['config']==self.config_digest and p['attempt']==attempt and p['lease']==a['lease'],'evidence-binding')
        return p
    def _attempt_state(self,attempt):
        signals=[self._resolve(r)['signal'] for r in self._observations if self._resolve(r)['attempt']==attempt]
        terminal=set(signals)&{'succeeded','failed','cancelled'}
        sent=bool(terminal) or 'accepted' in signals
        conflict=len(terminal)>1 or ('not_sent' in signals and sent)
        if conflict: return 'possibly_dispatched','unknown'
        if terminal: return 'dispatched',next(iter(terminal))
        if sent: return 'dispatched','unknown'
        if 'not_sent' in signals and 'response_lost' not in signals: return 'not_dispatched','failed'
        return 'possibly_dispatched','unknown'
    def _aggregate(self):
        active=[self._attempt_state(a) for a in self._attempts if self._attempt_state(a)[0]!='not_dispatched']
        if not active: return 'not_dispatched','failed'
        if any(o=='unknown' for d,o in active) or len({o for d,o in active})!=1:
            return ('dispatched' if all(d=='dispatched' for d,o in active) else 'possibly_dispatched'),'unknown'
        return 'dispatched',active[0][1]
    def _publish(self,e,override=None,reconciliation=None):
        attempt=self._attempts[-1]; q=e['request']; predicates=[row['ref'] for row in e['guards']]
        dispositions=[]
        for a in self._attempts:
            d,o=self._attempt_state(a); previous=next((r for r in reversed(list(self._records.values()))
                if r['ref']['kind']=='dispatch-disposition' and r['payload']['attempt']==a),None)
            dispositions.append(self._append('dispatch-disposition',c.digest(['ct32.disposition',a]),
                dict(self._binding(),issuer=OWNER,attempt=a,lease=self._resolve(a)['lease'],predicates=predicates,
                     disposition=d,evidence=[r for r in self._observations if self._resolve(r)['attempt']==a],
                     previous=previous['ref'] if previous else None),str(int(previous['ref']['revision'])+1) if previous else '1'))
        d,o=override or self._aggregate()
        p=dict(self._binding(),issuer=OWNER,attempt=attempt,attempts=self._attempts[:],lease=self._resolve(attempt)['lease'],
            predicates=predicates,dispositions=dispositions,disposition=d,outcome=o,observations=self._observations[:],
            reconciliation=reconciliation,previous=self._head,reason=q['operation'])
        self._head=self._append('bp04-outcome',c.digest(['ct32.outcome',self.config_digest]),p,str(len(self._outcomes)+1))
        self._outcomes.append(self._head)
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']
        need(e['payload_digest']==payload_digest(self.config_digest,q,e['guards']),'payload-digest')
        common.identity_parts(['ct32.command','idempotency',q['idempotency']])
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(same(e,old['envelope']),'idempotency-conflict'); return copy.deepcopy(old['result'])
        need(len(self._history)<32,'history-limit'); guards=self._current_guards(e)
        need(q['expected']==self._head,'expected-current')
        operation=q['operation']
        if operation=='begin':
            need(q['attempt'] is None and q['evidence'] is None,'begin-fields')
            need(all(p['allowed'] for p in guards.values()),'predicate-denied')
            need(len(self._attempts)<4,'attempt-limit')
            contract=self.config['external_idempotency']
            need(contract is None or contract['payload']['valid_from']<=q['now']<contract['payload']['expires_at'],
                 'idempotency-expired')
            basis=None
            if self._head:
                head=self._resolve(self._head)
                external=contract is not None and contract['payload']['valid_from']<=q['now']<contract['payload']['expires_at']
                reconciled=head['reconciliation'] is not None and self._resolve(head['reconciliation'])['safe_action']=='retry'
                need(head['outcome']!='succeeded' and (head['disposition']=='not_dispatched' or external or reconciled),'unsafe-retry')
                basis=self._head
            lease=dict(generation=guards['lease']['generation'],token=guards['lease']['token'])
            a=self._append('attempt',c.digest(['ct32.attempt',self.config_digest,len(self._attempts)+1]),
                dict(self._binding(),issuer=OWNER,number=len(self._attempts)+1,lease=lease,
                     predicates=[r['ref'] for r in e['guards']],previous=self._attempts[-1] if self._attempts else None,retry_basis=basis))
            self._attempts.append(a); self._publish(e)
        elif operation=='observe':
            need(q['attempt'] in self._attempts and q['evidence'] is not None,'attempt-missing')
            row=q['evidence']; p=self._proof(row,q['attempt'],'observation','protected-observation')
            issuer,signals=SOURCES[p['source']]
            need(p['issuer']==issuer and p['signal'] in signals,'observation-owner')
            source=(p['source'],p['source_identity'],p['sequence']); prior=self._sources.get(source)
            need(prior is None or prior==row['ref'],'source-rebind')
            if row['ref'] not in self._observations:
                need(len(self._observations)<8,'observation-limit')
                need(c.key(row['ref']) not in self._records,'record-conflict')
                self._records[c.key(row['ref'])]=copy.deepcopy(row); self._observations.append(copy.deepcopy(row['ref']))
                self._sources[source]=copy.deepcopy(row['ref']); self._publish(e)
        else:
            need(self._head is not None and q['attempt']==self._attempts[-1] and q['evidence'] is not None,'attempt-missing')
            row=q['evidence']; p=self._proof(row,q['attempt'],'resolution','protected-resolution')
            need(p['issuer']==OWNER and p['head']==self._head
                and p['observations']==self._observations and p['observations'],'reconciliation-cut')
            need(p['policy']['kind']=='dispatch-reconciliation-policy','reconciliation-policy')
            need(p['disposition']!='possibly_dispatched' or p['outcome']=='unknown','reconciliation-pair')
            need(p['disposition']!='not_dispatched' or p['outcome']!='succeeded','reconciliation-pair')
            need(self._resolve(self._head)['outcome']=='unknown','reconciliation-not-unknown')
            self._records[c.key(row['ref'])]=copy.deepcopy(row)
            reconciliation=self._append('dispatch-reconciliation',c.digest(['ct32.reconciliation',self._head]),
                dict(self._binding(),issuer=OWNER,attempt=q['attempt'],lease=self._resolve(q['attempt'])['lease'],
                     predicates=[r['ref'] for r in e['guards']],previous=self._head,evidence=row['ref'],
                     observations=self._observations[:],safe_action=p['safe_action'],policy=p['policy'],
                     disposition=p['disposition'],outcome=p['outcome']))
            self._publish(e,(p['disposition'],p['outcome']),reconciliation)
        result=dict(current=copy.deepcopy(self._head),attempt=copy.deepcopy(self._attempts[-1]),**NO_GRANTS)
        self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        self._history.append(copy.deepcopy(e)); return result
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook'); self._integrity()
        staged=copy.deepcopy(self); result=staged._execute(e)
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result
    def transport(self):
        """Only our complete, current, observation-bearing Transformation projection."""
        self._integrity(); need(self.config['operation']['kind']=='transformation-revision','transformation-profile')
        need(self._head is not None and self._resolve(self._head)['observations'],'transport-no-observations')
        rows=[]
        for ref in self._outcomes:
            p=self._resolve(ref)
            if not p['observations']: continue
            row=c.record('transport',c.digest(['ct12.transport',self.config['operation']]),dict(issuer='BP04',
                operation=self.config['operation'],attempt=p['attempt'],provider=self.config['provider'],
                inputs_digest=self.inputs_digest,disposition=p['disposition'],outcome=p['outcome'],
                source_decision=ref,observations=p['observations'],previous=rows[-1]['ref'] if rows else None),str(len(rows)+1))
            rows.append(row)
        return dict(records=copy.deepcopy(rows),current=[copy.deepcopy(rows[-1]['ref'])])
    def verify_transport(self,envelope):
        """Must precede CT12 decide/consume; does not write BP02 or grant permission."""
        projection=self.transport()
        try:
            records=[r for r in envelope['facts']['records'] if r['ref']['kind']=='transport']
            current=[r for r in envelope['facts']['current'] if r['kind']=='transport']
        except (KeyError,TypeError): need(False,'transport-envelope')
        need(same(records,projection['records']) and same(current,projection['current']),'transport-source-binding')
        need(envelope['request']['revision']==self.config['operation'],'transport-operation')
        return dict(transport_source_conformant=True,**NO_GRANTS)
    def transformation(self,model,envelope):
        """Directed adapter: BP04 verifies its source, then BP02 decides/consumes.

        These remain separate authorities and transactions. No callback into a
        caller-supplied model, implicit dispatch, or semantic completion inference.
        """
        self._integrity(); need(type(model) is t.Model,'transformation-owner')
        need(self._history and all(r['payload']['allowed'] for r in self._history[-1]['guards']),
             'known-revoked-input')
        e=copy.deepcopy(envelope)
        try:
            model.schemas.check(e)
            self.verify_transport(e); q=e['request']
            need(q['operation'] in ('decide','consume'),'transformation-command')
            rp=model.resolve(self.config['operation'],'transformation-revision')
            need(rp['intent']==self.config['payload'] and rp['scope']==self.config['scope']
                 and q['actor']==self.config['actor'] and rp['purpose']==self.config['purpose'],
                 'transformation-binding')
            surface=rp['intent']['surface']
            need(surface['port']==self.config['capability'] and surface['profile']==self.config['profile'],
                 'transformation-surface')
            db=t.provider.Database(e['provider']['database'],e['provider']['capability'],model.schemas.provider)
            binding=t.provider.binding(db,self.config['provider'])
            need(self.config['configuration'] in binding['configurations'],'transformation-configuration')
            return model.apply(e) if q['operation']=='decide' else model.consume(e)
        except t.Rejection as error:
            raise Rejection(error.layer,error.code) from None


SOURCE_SPEC=(
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Dispatch knowledge and external side effects','## Resource lifecycle, Lease, fencing, and time'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP04-003-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP04-003-R1 -->'),
 ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md','e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d','## Transformation operation lifecycle and semantic completion','## Skill package content identity and classification'),
 ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md','d64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45','## Authorization lineage and contraction','## Credential identity reference and grant'),
 ('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Logical context and fact authority matrix','## Information layers'))

def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        text=launcher.checked(launcher.BLUEPRINT/name,sha).decode(); content=start+text.split(start,1)[1]
        if end: content=content.split(end,1)[0]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')

if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT/'tests')); from test_dispatch_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
