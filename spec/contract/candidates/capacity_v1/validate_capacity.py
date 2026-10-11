#!/usr/bin/env python3
"""CT35 finite atomic capacity owner and exact directed CT34 consumption."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
PINS={'run.py':'b01e1ed1889037e0bf0f8be19a5e1528bd8325c5a3b26a2b5a2c41dda57c3ec6',
 'validate_provider_convergence.py':'65ff8135c4849db35a3a256d5b5c5f6884a45bff95dfe63f1be674a2c17a8930',
 'schemas/provider_convergence.schema.json':'aa9b7b14df563c48d1ff814d03033a3882b6c866f58b739ed6914b439b418844'}
for name,sha in PINS.items(): launcher.checked(ROOT.parent/'provider_convergence_v1'/name,sha)
p=launcher.load_checked('_ct35_delivery',ROOT.parent/'provider_convergence_v1/validate_provider_convergence.py',PINS['validate_provider_convergence.py'])
c,common,need,Rejection=p.c,p.common,p.need,p.Rejection
OWNER='BP04-Capacity'
ROLES={'authorization':'BP03-Authorization','policy':OWNER}
NO_GRANTS=dict(operation_authorized=False,capability_eligible=False,lease=False,fencing=False,
 budget=False,usage_recognized=False,provider_success=False,physical_delivery=False,
 semantic_completion=False,bp01_recovery=False,production_durability=False,platform_gate=False,contract_issued=False)


def command_digest(config,q): return c.digest([config,q])
def payload_digest(config,q,guards): return c.digest([config,q,guards])
def guard_id(config,slot,role): return c.digest(['ct35.guard',config,slot,role])
def tenant(scope): return {k:scope[k] for k in ('business_application','client_application','tenant')}


class Schemas(p.Schemas):
    def __init__(self):
        data=common.read_json(ROOT/'schemas/capacity.schema.json')
        need(data.get('$id')=='urn:veronica:ct35:unissued:capacity' and data.get('$schema')==common.DIALECT,'schema-identity')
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


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed; super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        self._records={}; self._bindings={}; self._head=None; self._publication=None
        self._guards={}; self._replays={}; self._history=[]; self._queue=[]; self._attached={}
        self._requests={}; self._admissions={}; self._heads={}; self._observations={}; self._revisions={}
        self._used=[0]*len(config['buckets']); self._bucket_revisions=[0]*len(config['buckets'])
        policy=self._input(config['policy'],'capacity-policy','policy'); self._store(config['policy'])
        need(policy['priority']['kind']=='priority-class' and policy['fairness']['kind']=='fairness-class','policy-class')
        buckets=config['buckets']; need(len({c.slot(b['ref']) for b in buckets})==len(buckets),'bucket-duplicate')
        need([b['ref'] for b in buckets]==sorted([b['ref'] for b in buckets],key=common.canonical_json),'bucket-order')
        for bucket in buckets:
            need(bucket['ref']['kind']=='capacity-bucket' and bucket['policy']==config['policy']['ref'],'bucket-policy')
            need(bucket['scope'].get('kind')=='tenant','bucket-tenant')
        executions={}
        for slot,r in enumerate(config['requests']):
            p.d.Model(r['dispatch']); dc=r['dispatch']
            lineage=c.reuse.Snapshot(dc['lineage'],c.reuse.Schemas())
            need(r['execution']['kind'] in ('worker','runtime','sandbox','provider-session','external-resource'),'execution-kind')
            for field,kind in [('resource_class','resource-class'),('region','region'),('failure_domain','failure-domain'),
                ('priority','priority-class'),('fairness','fairness-class'),('budget','budget-non-substitution')]:
                need(r[field]['kind']==kind,'request-reference-kind')
            need(r['priority']==policy['priority'] and r['fairness']==policy['fairness']
                 and r['duration']<=policy['max_duration'],'request-policy')
            qs=r['quantities']; refs=[q['bucket'] for q in qs]
            need(refs==sorted(refs,key=common.canonical_json) and len({c.key(x) for x in refs})==len(refs),'quantity-order')
            for q in qs:
                index=self._bucket(q['bucket']); b=buckets[index]; lineage.scope(b['scope'])
                need(tenant(b['scope'])==tenant(dc['scope']) and q['policy']==b['policy'],'bucket-lineage-policy')
                need(all(r[f]==b[f] for f in ('resource_class','region','failure_domain')),'bucket-dimension')
            ek=c.slot(r['execution']); owner=(r['execution'],tenant(dc['scope']))
            need(ek not in executions or executions[ek]==owner,'execution-lineage-or-revision'); executions[ek]=owner
            self._observations[slot]=[]; self._revisions[slot]=0
        need({c.key(q['bucket']) for r in config['requests'] for q in r['quantities']}
             =={c.key(b['ref']) for b in buckets},'unused-bucket')
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=64,'history-limit')
        for e in history:
            count=len(self._history); self._execute(e); need(len(self._history)==count+1,'duplicate-history-command')
    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self): need(p.d.same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self,ref,kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref,kind))
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref'); row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference'); return row['payload']
    def _bind(self,ref):
        key=c.key(ref); old=self._bindings.get(key); need(old is None or old==ref['digest'],'reference-rebind'); self._bindings[key]=ref['digest']
    def _store(self,row):
        for ref in c.walk_refs(row): self._bind(ref)
        old=self._records.get(c.key(row['ref'])); need(old is None or p.d.same(old,row),'record-conflict')
        self._records[c.key(row['ref'])]=copy.deepcopy(row); need(len(self._records)<=512,'fact-limit'); return copy.deepcopy(row['ref'])
    def _append(self,kind,identity,body,revision='1'): return self._store(c.record(kind,identity,body,revision))
    def _input(self,row,kind,definition):
        self.schemas.check(row,'record'); self.schemas.check(row['payload'],definition); ref=row['ref']
        need(ref['kind']==kind and p.d.same(c.record(kind,ref['id'],row['payload'],ref['revision']),row),'evidence-digest')
        for r in c.walk_refs(row): self._bind(r)
        return row['payload']
    def _bucket(self,ref):
        indexes=[i for i,b in enumerate(self.config['buckets']) if b['ref']==ref]
        need(len(indexes)==1,'bucket-reference'); return indexes[0]
    def _slot(self,slot):
        need(type(slot) is int and 0<=slot<len(self.config['requests']),'request-slot'); return self.config['requests'][slot]
    def _watermarks(self,slot):
        return [dict(bucket=copy.deepcopy(q['bucket']),revision=self._bucket_revisions[self._bucket(q['bucket'])],
                     used=self._used[self._bucket(q['bucket'])],limit=self.config['buckets'][self._bucket(q['bucket'])]['limit'])
                for q in self._slot(slot)['quantities']]
    def _allocation(self,slot,delta):
        for q in self._slot(slot)['quantities']:
            i=self._bucket(q['bucket']); self._used[i]+=delta*q['amount']; self._bucket_revisions[i]+=1
            need(0<=self._used[i]<=self.config['buckets'][i]['limit'],'bucket-overbook')
    def _binding(self,slot):
        return dict(config=self.config_digest,slot=slot,**copy.deepcopy(self._slot(slot)),policy=self.config['policy']['ref'])
    def _current_guards(self,e):
        q=e['request'];slot=q['slot']
        need([r['payload'].get('role') for r in e['guards']]==list(ROLES),'guard-closure')
        for row in e['guards']:
            value=self._input(row,'capacity-guard','guard');role=value['role']; ref=row['ref']
            need(value['issuer']==ROLES[role] and value['config']==self.config_digest and value['slot']==slot
                 and ref['id']==guard_id(self.config_digest,slot,role)
                 and value['command']==command_digest(self.config_digest,q),'guard-binding')
            old=self._guards.get((slot,role)); need(old is None or int(ref['revision'])>=int(old['ref']['revision']),'guard-stale')
            need((value['outcome'] is not None and value['pressure'] is None) if role=='authorization'
                 else (value['outcome'] is None and value['pressure'] is not None),'guard-fields')
            self._guards[(slot,role)]=copy.deepcopy(row); self._store(row)
    def _predicates(self,slot): return [copy.deepcopy(self._guards[(slot,role)]['ref']) for role in ROLES]
    def _positive(self,slot,policy=True):
        return (all((slot,role) in self._guards for role in ROLES)
                and self._guards[(slot,'authorization')]['payload']['outcome']=='authorized'
                and (not policy or self._guards[(slot,'policy')]['payload']['pressure']=='clear'))
    def _blocked(self,slot):
        buckets={c.key(q['bucket']) for q in self._slot(slot)['quantities']}
        for other,head in self._heads.items():
            r=self._resolve(head)
            if r['state']=='released' and r['observations']!=self._observations[other]:
                if buckets & {c.key(q['bucket']) for q in self._slot(other)['quantities']}: return True
        return False
    def _decision(self,slot,state,e,execution=None,duration=None,clearance=None):
        old=self._heads.get(slot); self._revisions[slot]+=1
        self._heads[slot]=self._append('capacity-reservation',c.digest(['ct35.reservation',self.config_digest,slot]),
            dict(self._binding(slot),issuer=OWNER,request=self._requests[slot],admission=self._admissions[slot],
                 previous=old,state=state,execution=execution,duration=duration or self._slot(slot)['duration'],
                 observations=self._observations[slot][:],clearance=clearance,predicates=self._predicates(slot),
                 command=command_digest(self.config_digest,e['request'])),str(self._revisions[slot]))
        return self._heads[slot]
    def _admit(self,slot,e):
        need(slot in self._queue and slot not in self._admissions,'admission-exists-or-missing')
        r=self._slot(slot); auth=self._guards[(slot,'authorization')]['payload']['outcome']
        pressure=self._guards[(slot,'policy')]['payload']['pressure']; before=self._watermarks(slot)
        same_tenant=[s for s in self._queue if tenant(self._slot(s)['dispatch']['scope'])==tenant(r['dispatch']['scope'])]
        if auth=='unresolved' or pressure=='unresolved' or self._blocked(slot): outcome,reason='unresolved','current-input'
        elif auth=='denied': outcome,reason='denied','authorization'
        elif pressure!='clear': outcome,reason='denied',pressure
        elif same_tenant[0]!=slot: outcome,reason='denied','fairness-order'
        elif any(w['used']+q['amount']>w['limit'] for w,q in zip(before,r['quantities'])): outcome,reason='denied','capacity-exhausted'
        else: outcome,reason='allowed','all-buckets'
        if outcome=='allowed': self._allocation(slot,1)
        self._admissions[slot]=self._append('capacity-admission',c.digest(['ct35.admission',self.config_digest,slot]),
            dict(self._binding(slot),issuer=OWNER,request=self._requests[slot],outcome=outcome,reason=reason,
                 before=before,after=self._watermarks(slot),queue=self._queue[:],predicates=self._predicates(slot),
                 command=command_digest(self.config_digest,e['request'])))
        self._queue.remove(slot)
        if outcome=='allowed': self._decision(slot,'reserved',e)
        return self._admissions[slot]
    def _observe(self,slot,row):
        v=self._input(row,'capacity-use','use'); need(v['config']==self.config_digest and v['request']==self._requests.get(slot),'use-binding')
        reservation=self._resolve(v['reservation'],'capacity-reservation')
        need(reservation['slot']==slot and reservation['execution'] is not None
             and v['execution']==reservation['execution'],'use-execution')
        expected=[{k:q[k] for k in ('bucket','policy')} for q in self._slot(slot)['quantities']]
        need([{k:q[k] for k in ('bucket','policy')} for q in v['quantities']]==expected,'use-buckets')
        refs=self._observations[slot]
        for ref in refs:
            if p.d.same(self._resolve(ref),v): return ref
        need(len(refs)<16,'observation-limit'); ref=self._store(row); refs.append(ref); return ref
    def _release(self,slot,e,data,prior):
        need(prior['state']!='released' or prior['observations']!=self._observations[slot],'release-current')
        proof=data['clearance']; execution=prior['execution']; cut=self._observations[slot]
        if execution is None: need(proof is None and not cut,'unexpected-clearance')
        else:
            need(proof is not None and cut,'clearance-missing'); v=self._input(proof,'capacity-clearance','clearance')
            need(v['config']==self.config_digest and v['request']==self._requests[slot]
                 and v['reservation']==self._heads[slot] and v['execution']==execution and v['observations']==cut,'clearance-cut')
            need(any(self._resolve(ref)['state']=='quiescent' for ref in cut),'clearance-unsupported'); self._store(proof)
        if prior['state']!='released':
            self._allocation(slot,-1)
            if execution is not None:
                need(self._attached.get(c.key(execution))==slot,'attachment-index'); del self._attached[c.key(execution)]
        return self._decision(slot,'released',e,execution,prior['duration'],proof['ref'] if proof else None)
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']; action=q['action'];slot=q['slot'];r=self._slot(slot); data=q['data']
        self.schemas.check(data,action);need(e['payload_digest']==payload_digest(self.config_digest,q,e['guards']),'payload-digest')
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(p.d.same(e,old['envelope']),'idempotency-conflict'); return copy.deepcopy(old['result'])
        need(len(self._history)<64,'history-limit');need(q['expected']==self._head,'expected-current'); self._current_guards(e)
        output=None
        if action=='submit':
            need(slot not in self._requests,'request-exists')
            pending=sum(tenant(self._slot(s)['dispatch']['scope'])==tenant(r['dispatch']['scope']) for s in self._queue)
            need(pending<self.config['policy']['payload']['queue_limit'],'queue-limit')
            output=self._append('capacity-request',c.digest(['ct35.request',self.config_digest,slot]),
                dict(self._binding(slot),issuer=OWNER,idempotency=q['idempotency'],predicates=self._predicates(slot),ticket=len(self._history)))
            self._requests[slot]=output;self._queue.append(slot)
        elif action=='admit': output=self._admit(slot,e)
        elif action=='observe': output=self._observe(slot,data['row'])
        elif action=='reconcile':
            need(data['expected']==self._heads.get(slot) and data['observations']==self._observations[slot],'reconciliation-cut')
            output=self._append('capacity-reconciliation',c.digest(['ct35.reconcile',self.config_digest,q['idempotency']]),
                dict(self._binding(slot),issuer=OWNER,reservation=data['expected'],observations=data['observations'],
                     reason=data['reason'],watermarks=self._watermarks(slot),predicates=self._predicates(slot)))
        else:
            need(slot in self._heads and data['expected']==self._heads[slot],'reservation-current')
            prior=self._resolve(self._heads[slot]);state=prior['state'];execution=prior['execution']
            need(self._positive(slot,policy=action in ('attach','renew')),'predicate-denied')
            if action in ('attach','renew'): need(not self._blocked(slot),'use-unresolved')
            if action=='attach':
                need(state in ('reserved','renewed') and execution is None and data['execution']==r['execution'],'attach-binding')
                need(c.key(data['execution']) not in self._attached,'execution-attached')
                execution=data['execution'];self._attached[c.key(execution)]=slot
                output=self._decision(slot,'attached',e,execution,prior['duration'])
            elif action=='renew':
                need(state in ('reserved','attached','renewed') and data['duration']<=self.config['policy']['payload']['max_duration'],'renew-policy')
                output=self._decision(slot,'renewed',e,execution,data['duration'])
            elif action in ('expire','revoke'):
                need(state in ('reserved','attached','renewed'),'terminal-state')
                output=self._decision(slot,'expired' if action=='expire' else 'revoked',e,execution,prior['duration'])
            elif action=='release': output=self._release(slot,e,data,prior)
        self._head=self._append('capacity-command',c.digest(['ct35.command',self.config_digest,q['idempotency']]),
            dict(config=self.config_digest,previous=self._head,request=q,payload_digest=e['payload_digest'],output=output))
        self._publication=self._append('capacity-publication',c.digest(['ct35.publication',self._head]),
            dict(issuer=OWNER,config=self.config_digest,command=self._head,output=output,previous=self._publication))
        result=dict(current=copy.deepcopy(self._head),output=copy.deepcopy(output),**NO_GRANTS)
        self._history.append(copy.deepcopy(e));self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result));return result
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result
    def status(self,slot):
        self._integrity();self._slot(slot)
        return dict(request=copy.deepcopy(self._requests.get(slot)),admission=copy.deepcopy(self._admissions.get(slot)),
            reservation=copy.deepcopy(self._heads.get(slot)),watermarks=self._watermarks(slot),
            observations=copy.deepcopy(self._observations[slot]),blocked=self._blocked(slot),**NO_GRANTS)
    def consume(self,slot,reservation,execution):
        self._integrity();r=self._slot(slot);need(reservation==self._heads.get(slot) and reservation is not None,'reservation-current')
        v=self._resolve(reservation);need(v['state'] in ('attached','renewed') and v['execution']==execution==r['execution']
            and self._attached.get(c.key(execution))==slot and self._positive(slot) and not self._blocked(slot),'capacity-unavailable')
        return dict(reservation=copy.deepcopy(reservation),predicates=self._predicates(slot),
            available=min(q['amount'] for q in r['quantities']),capacity_predicate_conformant=True,**NO_GRANTS)
    def delivery_guard(self,consumer,envelope,slot,reservation,revision):
        self._integrity();need(type(consumer) is p.Model,'delivery-owner');consumer._integrity()
        consumer.schemas.check(envelope,'envelope');q=envelope['request'];need(q['action'] in ('start_delivery','resume_delivery'),'delivery-action')
        r=self._slot(slot);cfg=consumer.config
        need(r['dispatch']==cfg['dispatch'] and r['execution']==cfg['resource'] and r['delivery_digest']==consumer.config_digest,'delivery-binding')
        result=self.consume(slot,reservation,cfg['resource'])
        body=dict(role='capacity',issuer=OWNER,config=consumer.config_digest,command=p.command_digest(consumer.config_digest,q),
            allowed=True,upstream=[],generation=None,token=None,available=result['available'],backpressure=False)
        row=c.record('convergence-guard',p.guard_id(consumer.config_digest,'capacity'),body,revision)
        consumer.schemas.check(row,'record');consumer.schemas.check(row['payload'],'guard');return row
    def deliver(self,consumer,envelope,slot,reservation,artifact_owner=None,prerequisite=None,fail_at=None):
        need(type(consumer) is p.Model,'delivery-owner')
        consumer.schemas.check(envelope,'envelope'); rows=envelope['guards']; need(len(rows)==5,'delivery-guards')
        expected=self.delivery_guard(consumer,envelope,slot,reservation,rows[3]['ref']['revision'])
        need(p.d.same(rows[3],expected),'capacity-projection')
        if envelope['request']['action']=='start_delivery':
            result=consumer.start_delivery(artifact_owner,prerequisite,envelope,fail_at)
        else:
            need(artifact_owner is None and prerequisite is None,'unexpected-artifact-input'); result=consumer.apply(envelope,fail_at)
        return dict(consumer_result=result,reservation=copy.deepcopy(reservation),**NO_GRANTS)


SOURCE_SPEC=(('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Capacity authority', '## Platform events and operability'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP04-006-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP04-006-R1 -->'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Information layers'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Budget authority and separation', '## Settlement scope, closure, and finalization'))

def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        content=launcher.checked(launcher.BLUEPRINT/name,sha).decode(); content=start+content.split(start,1)[1].split(end,1)[0]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')

if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    check_source();sys.path.insert(0,str(ROOT/'tests'));from test_capacity_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
