#!/usr/bin/env python3
"""CT33 finite Resource Lifecycle owner and directed CT32 Lease consumption."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
PINS={'run.py':'648e25218f66a8e14e4cda999aa39da2b68a31ba795908a7cf14782a27d2f071',
 'validate_dispatch.py':'87509de8eab767c745689196339da26e4718aea3882303db239abb167907e1c3',
 'schemas/dispatch.schema.json':'3f8350c15133064586bd4aaa47716db5c3d1fe0b6a1c94a4d7875858db12a7df'}
for name,sha in PINS.items(): launcher.checked(ROOT.parent/'dispatch_v1'/name,sha)
d=launcher.load_checked('_ct33_dispatch',ROOT.parent/'dispatch_v1/validate_dispatch.py',PINS['validate_dispatch.py'])
c,common,need,Rejection=d.c,d.common,d.need,d.Rejection
OWNER='BP04-ResourceLifecycle'
POSITIVE=('active','renewed','recovery')
STATES={'plan':'planned','activate':'active','renew':'renewed','drain':'draining',
        'revoke':'revoked','release':'released','cleanup':'cleanup','destroy':'destroyed','recover':'recovery'}
NO_GRANTS=dict(operation_authorized=False,capability_eligible=False,credential_scope=False,
    capacity=False,budget=False,dispatch=False,semantic_completion=False,bp01_recovery=False,
    physical_absence=False,production_durability=False,platform_gate=False,contract_issued=False)


def command_digest(config_digest,request): return c.digest([config_digest,request])
def payload_digest(config_digest,request,authorization): return c.digest([config_digest,request,authorization])
def authorization_id(config_digest): return c.digest(['ct33.authorization',config_digest])


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/resource_lifecycle.schema.json')
        need(data.get('$id')=='urn:veronica:ct33:unissued:resource-lifecycle' and data.get('$schema')==common.DIALECT,'schema-identity')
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
        validator=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value),None) is None,'schema')
        def labels(x):
            if type(x) is dict:
                for child in x.values(): labels(child)
            elif type(x) is list:
                for child in x: labels(child)
            elif type(x) is str: common.identity_parts(['ct33.label','value',x])
        labels(value)


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed; super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        lineage=c.reuse.Snapshot(config['lineage'],self.schemas.lineage)
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind'] in ('tenant','principal') and config['actor']['kind']=='tenant_principal','actor-profile')
        lineage.contraction(config['scope'],lineage.actor_scope(config['actor']))
        for field,kind in [('provider','provider-binding'),('configuration','configuration'),
                           ('capability','port'),('profile','profile'),('policy','resource-lifecycle-policy')]:
            need(config[field]['kind']==kind,'config-reference-kind')
        need(config['resource']['kind'] in ('worker','runtime','sandbox','provider-session','external-resource'),'resource-kind')
        need(config['subject']['kind'] in ('capability-invocation','platform-technical-operation','transformation-revision'),'subject-kind')
        holders=config['holders']; need(holders==sorted(holders,key=common.canonical_json),'holder-order')
        need(len({c.key(r) for r in holders})==len(holders) and all(r['kind']=='worker' for r in holders),'holder-set')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        self._records={}; self._bindings={}; self._head=None; self._lease=None; self._publication=None; self._attempt=None
        self._observations=[]; self._sources={}; self._authorization=None; self._replays={}; self._history=[]
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=32,'history-limit')
        for e in history:
            before=len(self._history); self._execute(e)
            need(len(self._history)==before+1,'duplicate-history-command')
    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):
        expected=Model(self.config,self._history,self.schemas)
        need(d.same(self._view(),expected._view()),'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self,ref,kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref,kind))
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref'); row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference')
        return row['payload']
    def _bind(self,ref):
        key=c.key(ref); old=self._bindings.get(key)
        need(old is None or old==ref['digest'],'reference-rebind'); self._bindings[key]=ref['digest']
    def _append(self,kind,identity,payload,revision='1'):
        row=c.record(kind,identity,payload,revision)
        for ref in c.walk_refs(row): self._bind(ref)
        need(c.key(row['ref']) not in self._records,'record-conflict')
        self._records[c.key(row['ref'])]=row; need(len(self._records)<=256,'fact-limit')
        return copy.deepcopy(row['ref'])
    def _input(self,row,kind,definition):
        self.schemas.check(row,'record'); self.schemas.check(row['payload'],definition)
        ref=row['ref']; need(ref['kind']==kind and c.record(kind,ref['id'],row['payload'],ref['revision'])==row,'evidence-digest')
        for reference in c.walk_refs(row): self._bind(reference)
        need(row['payload']['config']==self.config_digest,'evidence-config')
        return row['payload']
    def _binding(self):
        return {k:copy.deepcopy(self.config[k]) for k in ('resource','subject','scope','actor','capability','profile',
                'provider','configuration','purpose','payload_digest','policy')} | {'config':self.config_digest}
    def _authorize(self,e):
        row=e['authorization']; p=self._input(row,'resource-authorization','authorization'); ref=row['ref']
        need(ref['id']==authorization_id(self.config_digest) and p['issuer']=='BP03-Authorization'
             and p['command']==command_digest(self.config_digest,e['request']),'authorization-binding')
        need(self._authorization is None or int(ref['revision'])>=int(self._authorization['revision']),'authorization-stale')
        self._authorization=copy.deepcopy(ref); return p['allowed']
    def _observe(self,q):
        need(q['holder'] is None and q['generation'] is None and q['token'] is None and q['outcome'] is None,'observation-fields')
        row=q['evidence']; need(row is not None,'observation-missing')
        is_time=q['operation']=='observe-time'
        kind='protected-resource-time' if is_time else 'protected-resource-effect'
        p=self._input(row,kind,'time' if is_time else 'effect')
        if is_time:
            need(p['issuer']=='protected-local-clock' and p['process']['kind']=='process','time-source')
            source=(kind,c.key(p['process']),p['epoch'],p['sequence'])
        else:
            need(p['issuer']=='protected-resource-runtime','effect-owner')
            attempt=self._resolve(p['attempt'],'resource-effect-attempt')
            need(p['resource']==self.config['resource'] and p['holder']==attempt['holder']
                 and p['generation']==attempt['generation'] and p['token']==attempt['token'],'effect-binding')
            source=(kind,p['source'],p['sequence'])
        old=self._sources.get(source); need(old is None or old==row['ref'],'source-rebind')
        if row['ref'] not in self._observations:
            need(len(self._observations)<16,'observation-limit'); need(c.key(row['ref']) not in self._records,'record-conflict')
            self._records[c.key(row['ref'])]=copy.deepcopy(row); self._observations.append(copy.deepcopy(row['ref']))
            self._sources[source]=copy.deepcopy(row['ref'])
    def _transition(self,e):
        q=e['request']; op=q['operation']; prior=self._resolve(self._head) if self._head else None
        need(q['holder'] in self.config['holders'],'holder-missing')
        if prior is None:
            need(op=='plan' and q['generation'] is None and q['token'] is None,'expected-absence')
        else:
            need(q['generation']==prior['generation'] and q['token']==prior['token'],'stale-fence')
            need(op!='plan','identity-not-absent')
        state=prior['state'] if prior else None
        allowed={'plan':(None,), 'activate':('planned',), 'renew':POSITIVE,
            'drain':POSITIVE, 'revoke':('planned',*POSITIVE,'draining'),
            'release':('planned',*POSITIVE,'draining','revoked'),
            'cleanup':('draining','revoked','released'), 'destroy':('draining','revoked','released'),
            'recover':(*POSITIVE,'cleanup'), 'reconcile':tuple(STATES.values())}
        need(state in allowed[op],'transition')
        if state=='cleanup' and op=='recover': need(prior['outcome']=='succeeded','cleanup-unresolved')
        if op in ('activate','renew','recover'): need(self._effect_clear(),'effect-unresolved')
        if prior and op not in ('activate','renew','recover'): need(q['holder']==prior['holder'],'holder-change')
        generation=(prior['generation']+1) if prior else 1
        token=c.digest(['ct33.fence',self.config_digest,generation,q['holder']])
        outcome=None; attempt=self._attempt; reconciliation=None
        if op=='reconcile':
            need(attempt is not None and not self._effect_clear(),'already-resolved')
            relevant=self._effect_cut()
            need(q['evidence'] is not None and relevant,'reconciliation-evidence')
            p=self._input(q['evidence'],'protected-resource-resolution','resolution')
            need(p['issuer']==OWNER and p['decision']==self._head and p['attempt']==attempt
                 and p['observations']==relevant and p['outcome']==q['outcome'],'reconciliation-cut')
            outcomes={self._resolve(r)['outcome'] for r in relevant}
            need(p['outcome']=='unknown' or p['outcome'] in outcomes,'unsupported-cleanup-result')
            self._records[c.key(q['evidence']['ref'])]=copy.deepcopy(q['evidence'])
            outcome=p['outcome']; state='cleanup' if self._resolve(attempt)['operation']=='cleanup' else 'destroyed'
            reconciliation=self._append('resource-reconciliation',c.digest(['ct33.reconciliation',self._head]),
                dict(self._binding(),issuer=OWNER,previous=self._head,holder=q['holder'],generation=generation,
                     token=token,authorization=e['authorization']['ref'],attempt=attempt,
                     observations=relevant,evidence=q['evidence']['ref'],outcome=outcome))
        else:
            need(q['evidence'] is None and q['outcome'] is None,'transition-fields')
            state=STATES[op]
            if op in ('cleanup','destroy'):
                need(self._attempt is None,'effect-attempt-limit')
                outcome='unknown'
                attempt=self._append('resource-effect-attempt',c.digest(['ct33.effect',self.config_digest,generation]),
                    dict(self._binding(),issuer=OWNER,operation=op,holder=q['holder'],generation=generation,
                         token=token,previous=self._head,authorization=e['authorization']['ref'],
                         command=command_digest(self.config_digest,q)))
                self._attempt=attempt
        previous=self._head
        self._head=self._append('resource-lifecycle',c.digest(['ct33.lifecycle',self.config_digest]),
            dict(self._binding(),issuer=OWNER,operation=op,state=state,holder=q['holder'],generation=generation,
                 token=token,previous=previous,authorization=e['authorization']['ref'],
                 observations=self._observations[:],outcome=outcome,effect_attempt=attempt,
                 reconciliation=reconciliation,reason=q['reason']),str(generation))
        self._lease=None
        if state in POSITIVE:
            self._lease=self._append('resource-lease',c.digest(['ct33.lease',self.config_digest]),
                dict(self._binding(),issuer=OWNER,decision=self._head,holder=q['holder'],generation=generation,
                     token=token,authorization=e['authorization']['ref']),str(generation))
        self._publication=self._append('resource-publication',c.digest(['ct33.publication',self._head]),
            dict(issuer=OWNER,decision=self._head,lease=self._lease,attempt=attempt,previous=self._publication))
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']
        need(e['payload_digest']==payload_digest(self.config_digest,q,e['authorization']),'payload-digest')
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(d.same(e,old['envelope']),'idempotency-conflict'); return copy.deepcopy(old['result'])
        need(len(self._history)<32,'history-limit')
        authorized=self._authorize(e)
        need(q['issuer']==OWNER and q['policy']==self.config['policy'],'lifecycle-owner')
        need(q['expected']==self._head,'expected-current')
        need(q['observations']==self._observations,'observation-cut')
        if q['operation'] in ('observe-time','observe-effect'): self._observe(q)
        else:
            need(authorized,'authorization-denied'); self._transition(e)
        command=self._append('resource-command',c.digest(['ct33.command',self.config_digest,q['idempotency']]),
            dict(request=q,authorization=e['authorization']['ref'],payload_digest=e['payload_digest'],
                 current=self._head,lease=self._lease))
        result=dict(current=copy.deepcopy(self._head),lease=copy.deepcopy(self._lease),command=command,**NO_GRANTS)
        self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        self._history.append(copy.deepcopy(e)); return result
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook'); self._integrity()
        staged=copy.deepcopy(self); result=staged._execute(e)
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result
    def knowledge(self):
        self._integrity()
        return dict(current=copy.deepcopy(self._head),lease=copy.deepcopy(self._lease),
            decision=copy.deepcopy(self._resolve(self._head)) if self._head else None,**NO_GRANTS)
    def proof(self):
        self._integrity(); need(self._head is not None,'resource-unplanned'); p=self._resolve(self._head)
        return dict(decision=copy.deepcopy(self._head),lease=copy.deepcopy(self._lease),holder=copy.deepcopy(p['holder']),
                    generation=p['generation'],token=p['token'])
    def _proof(self,proof):
        self.schemas.check(proof,'proof'); need(self._head is not None,'resource-unplanned'); p=self._resolve(self._head)
        need(proof==dict(decision=self._head,lease=self._lease,holder=p['holder'],generation=p['generation'],token=p['token']),
             'stale-lease-proof')
        return p
    def _effect_cut(self):
        return [r for r in self._observations if r['kind']=='protected-resource-effect'
                and self._resolve(r)['attempt']==self._attempt]
    def _effect_clear(self):
        if self._attempt is None: return True
        resolutions=[r['payload'] for r in self._records.values() if r['ref']['kind']=='resource-reconciliation']
        return bool(resolutions) and resolutions[-1]['outcome']=='succeeded' and resolutions[-1]['observations']==self._effect_cut()
    def check_use(self,proof):
        self._integrity(); p=self._proof(proof); need(p['state'] in POSITIVE and self._lease is not None,'lease-not-positive')
        need(self._effect_clear(),'effect-unresolved')
        return dict(lease_use_conformant=True,decision=copy.deepcopy(self._head),lease=copy.deepcopy(self._lease),**NO_GRANTS)
    def reuse(self,proof):
        self._integrity(); p=self._proof(proof)
        need(p['state'] in ('cleanup','destroyed') and p['outcome']=='succeeded' and self._effect_clear(),'reuse-blocked')
        return dict(reuse_predicate_conformant=True,decision=copy.deepcopy(self._head),**NO_GRANTS)
    def elapsed(self,start,end):
        self._integrity(); a=self._resolve(start,'protected-resource-time'); b=self._resolve(end,'protected-resource-time')
        need(a['process']==b['process'] and a['epoch']==b['epoch'],'process-epoch-mismatch')
        need(b['monotonic']>=a['monotonic'],'negative-elapsed')
        return dict(elapsed=b['monotonic']-a['monotonic'],observation_only=True,**NO_GRANTS)
    def dispatch_guard(self,consumer,request,revision,proof):
        self._integrity(); need(type(consumer) is d.Model,'dispatch-owner'); consumer._integrity()
        p=self._proof(proof); target=consumer.config
        need(target['operation']==self.config['subject'] and c.digest(target['payload'])==self.config['payload_digest'],'lease-subject')
        need(all(target[k]==self.config[k] for k in ('scope','actor','capability','profile','provider','configuration','purpose')),'lease-use-binding')
        consumer.schemas.check(request,'request')
        need(request['now']<1000000,'guard-interval-limit')
        row=c.record('dispatch-guard',d.guard_id(consumer.config_digest,'lease'),
            dict(role='lease',issuer=OWNER,config=consumer.config_digest,
                 command=d.command_digest(consumer.config_digest,request),allowed=p['state'] in POSITIVE and self._effect_clear(),
                 valid_from=request['now'],expires_at=request['now']+1,generation=p['generation'],token=p['token']),revision)
        consumer.schemas.check(row,'record'); consumer.schemas.check(row['payload'],'guard')
        return row
    def dispatch(self,consumer,envelope,proof,fail_at=None):
        self._integrity(); need(type(consumer) is d.Model,'dispatch-owner')
        e=copy.deepcopy(envelope); consumer.schemas.check(e,'envelope')
        need(len(e['guards'])==5,'guard-closure'); supplied=e['guards'][4]
        expected=self.dispatch_guard(consumer,e['request'],supplied['ref']['revision'],proof)
        need(d.same(supplied,expected),'lease-source-binding')
        # Distinct owner transactions. The dispatch owner performs its own fresh
        # predicates, retry and attempt checks; this owner never rolls it back.
        return dict(consumer_result=consumer.apply(e,fail_at=fail_at),lease_source=copy.deepcopy(proof),**NO_GRANTS)


SOURCE_SPEC=(
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Resource lifecycle, Lease, fencing, and time','## Provider convergence, delivery, and migration'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP04-004-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP04-004-R1 -->'),
 ('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Logical context and fact authority matrix','## Information layers'),
 ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md','d64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45','## Authorization lineage and contraction','## Approval and control boundary'))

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
    check_source(); sys.path.insert(0,str(ROOT/'tests')); from test_resource_lifecycle_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
