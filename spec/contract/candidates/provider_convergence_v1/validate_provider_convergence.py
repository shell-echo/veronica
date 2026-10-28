#!/usr/bin/env python3
"""CT34 finite Provider observation, physical receipt and migration owner."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
PINS={'run.py':'648e25218f66a8e14e4cda999aa39da2b68a31ba795908a7cf14782a27d2f071',
 'validate_dispatch.py':'87509de8eab767c745689196339da26e4718aea3882303db239abb167907e1c3',
 'schemas/dispatch.schema.json':'3f8350c15133064586bd4aaa47716db5c3d1fe0b6a1c94a4d7875858db12a7df'}
for name,sha in PINS.items(): launcher.checked(ROOT.parent/'dispatch_v1'/name,sha)
d=launcher.load_checked('_ct34_dispatch',ROOT.parent/'dispatch_v1/validate_dispatch.py',PINS['validate_dispatch.py'])
a=d.t.artifact
c,common,need,Rejection=d.c,d.common,d.need,d.Rejection
OWNER='BP04-ProviderConvergence'
ROLES={'handling':'BP03-DataHandling','authorization':'BP03-Authorization',
       'eligibility':'BP02-Artifact','capacity':'BP04-Capacity','lease':'BP04-ResourceLifecycle'}
NO_GRANTS=dict(operation_authorized=False,artifact_identity=False,artifact_eligible=False,
 physical_delivery=False,dispatch_outcome=False,semantic_completion=False,bp01_recovery=False,
 physical_absence=False,production_durability=False,platform_gate=False,contract_issued=False)


def command_digest(config_digest,q): return c.digest([config_digest,q])
def payload_digest(config_digest,q,guards): return c.digest([config_digest,q,guards])
def guard_id(config_digest,role): return c.digest(['ct34.guard',config_digest,role])
def byte_digest(raw): return 'sha256:'+hashlib.sha256(raw).hexdigest()


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/provider_convergence.schema.json')
        need(data.get('$id')=='urn:veronica:ct34:unissued:provider-convergence' and data.get('$schema')==common.DIALECT,'schema-identity')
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
    def check(self,value,definition):
        common.json_value(value); common.canonical_json(value)
        validator=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value),None) is None,'schema')
        def labels(x):
            if type(x) is dict:
                for child in x.values(): labels(child)
            elif type(x) is list:
                for child in x: labels(child)
            elif type(x) is str: common.identity_parts(['ct34.label','value',x])
        labels(value)


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed; super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas(); self.schemas.check(config,'config')
        d.Model(config['dispatch'])  # exact existing lineage/actor/operation profile
        for field,kind in [('provider_identity','provider-identity'),('callback_endpoint','callback-endpoint'),
          ('poll_cursor','poll-cursor'),('artifact','artifact-revision'),('recipient','recipient'),
          ('destination','delivery-destination'),('target_provider','provider-binding'),
          ('target_configuration','configuration'),('source_cut','source-cut'),
          ('recovery_input','recovery-input'),('policy','provider-convergence-policy')]:
            need(config[field]['kind']==kind,'config-reference-kind')
        need(config['resource']['kind'] in ('worker','runtime','sandbox','provider-session','external-resource'),'resource-kind')
        need(config['target_provider']!=config['dispatch']['provider'],'migration-same-provider')
        for f in ('source_fence','target_fence'): need(config[f]['lease']['kind']=='resource-lease','lease-kind')
        old,new=config['source_fence'],config['target_fence']
        need(new['generation']>old['generation'] and new['token']!=old['token'] and c.key(new['lease'])!=c.key(old['lease']),'migration-fence')
        raw=bytes.fromhex(config['content_hex'])
        need(config['content_digest']==byte_digest(raw) and config['length']==len(raw),'content-closure')
        end=0; ids=set()
        for chunk in config['chunks']:
            need(chunk['id']['kind']=='content-range' and c.key(chunk['id']) not in ids,'chunk-identity')
            need(chunk['start']==end and chunk['start']<chunk['end']<=len(raw),'chunk-partition')
            need(chunk['digest']==byte_digest(raw[chunk['start']:chunk['end']]),'chunk-digest')
            ids.add(c.key(chunk['id'])); end=chunk['end']
        need(end==len(raw),'chunk-closure')
        self.config=copy.deepcopy(config); self.config_digest=c.digest(config)
        self._records={}; self._bindings={}; self._head=None; self._publication=None; self._guards={}; self._fence=None
        self._registered=[]; self._provider=[]; self._delivery_observations=[]; self._migration_observations=[]
        self._sources={}; self._delivery=None; self._receipts=[]; self._final=None; self._delivery_dirty=False
        self._paused=False; self._cancelled=False; self._cleanup_failed=False; self._control_head=None
        self._migration_attempt=None; self._migration=None; self._migration_revision=0
        self._history=[]; self._replays={}
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=48,'history-limit')
        for e in history:
            before=len(self._history); self._execute(e)
            need(len(self._history)==before+1,'duplicate-history-command')
    def _view(self): return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self): need(d.same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self,ref,kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref,kind))
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref'); row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference'); return row['payload']
    def _bind(self,ref):
        key=c.key(ref); old=self._bindings.get(key)
        need(old is None or old==ref['digest'],'reference-rebind'); self._bindings[key]=ref['digest']
    def _store(self,row):
        for ref in c.walk_refs(row): self._bind(ref)
        old=self._records.get(c.key(row['ref'])); need(old is None or d.same(old,row),'record-conflict')
        self._records[c.key(row['ref'])]=copy.deepcopy(row); need(len(self._records)<=256,'fact-limit')
        return copy.deepcopy(row['ref'])
    def _append(self,kind,identity,payload,revision='1'): return self._store(c.record(kind,identity,payload,revision))
    def _input(self,row,kind,definition=None):
        self.schemas.check(row,'record')
        if definition: self.schemas.check(row['payload'],definition)
        r=row['ref'];need(r['kind']==kind and d.same(c.record(kind,r['id'],row['payload'],r['revision']),row),'evidence-digest')
        for ref in c.walk_refs(row): self._bind(ref)
        return row['payload']
    def _binding(self):
        return dict(config=self.config_digest,operation=self.config['dispatch']['operation'],
            scope=self.config['dispatch']['scope'],provider=self.config['dispatch']['provider'],
            configuration=self.config['dispatch']['configuration'],resource=self.config['resource'],
            artifact=self.config['artifact'],content_digest=self.config['content_digest'],length=self.config['length'],
            recipient=self.config['recipient'],destination=self.config['destination'],purpose=self.config['purpose'],
            target_provider=self.config['target_provider'],target_configuration=self.config['target_configuration'],
            source_cut=self.config['source_cut'],recovery_input=self.config['recovery_input'],policy=self.config['policy'])
    def _current_guards(self,e):
        q=e['request']; need([r['payload'].get('role') for r in e['guards']]==list(ROLES),'guard-closure'); result={}
        for row in e['guards']:
            p=self._input(row,'convergence-guard','guard'); role=p['role']; ref=row['ref']
            need(p['issuer']==ROLES[role] and ref['id']==guard_id(self.config_digest,role)
                 and p['config']==self.config_digest and p['command']==command_digest(self.config_digest,q),'guard-binding')
            prior=self._guards.get(role)
            need(prior is None or int(ref['revision'])>=int(prior['ref']['revision']),'guard-stale')
            need(p['upstream']==([e['guards'][0]['ref']] if role=='authorization' else []),'handling-direction')
            if role=='lease':
                need(p['generation'] is not None and p['token'] is not None,'lease-fields')
                fence=(p['generation'],p['token'])
                need(self._fence is None or (fence[0]>=self._fence[0] and (fence[0]!=self._fence[0] or fence[1]==self._fence[1])),'fencing')
                self._fence=fence
            else: need(p['generation'] is None and p['token'] is None,'guard-fields')
            if role=='capacity': need(p['available'] is not None and p['backpressure'] is not None,'capacity-fields')
            else: need(p['available'] is None and p['backpressure'] is None,'guard-fields')
            self._guards[role]=copy.deepcopy(row); result[role]=p
        return result
    def _positive(self,guards):
        need(all(p['allowed'] for p in guards.values()),'predicate-denied')
        need(not guards['capacity']['backpressure'],'backpressure')
    def _current_positive(self):
        return (set(self._guards)==set(ROLES) and all(row['payload']['allowed'] for row in self._guards.values())
                and not self._guards['capacity']['payload']['backpressure'])
    def _matches_fence(self,fence): return self._fence==(fence['generation'],fence['token'])
    def _observation(self,row,kind,definition,refs,source):
        p=self._input(row,kind,definition); need(p['config']==self.config_digest,'observation-config')
        # The same protected payload is one observation even with a new wrapper id.
        for ref in refs:
            if d.same(self._resolve(ref),p): return ref,False
        need(len(refs)<16,'observation-limit'); ref=self._store(row); refs.append(ref)
        self._sources.setdefault(source,[]).append(ref); return ref,True
    def _provider_conflict(self,attempt):
        rows=[self._resolve(r) for r in self._provider if self._resolve(r)['attempt']==attempt]
        return (len({(p['raw_digest'],p['signal']) for p in rows})>1
                or any(len(self._sources[('provider',p['channel'],c.key(p['provider_identity']),p['sequence'])])>1
                       for p in rows))
    def _provider_observe(self,row):
        p=self._input(row,'provider-observation','provider_observation'); dc=self.config['dispatch']
        need(p['issuer']==OWNER and p['operation']==dc['operation'] and p['provider']==dc['provider']
             and p['configuration']==dc['configuration'] and p['provider_identity']==self.config['provider_identity'],'provider-binding')
        need(p['locator']==self.config['callback_endpoint' if p['channel']=='callback' else 'poll_cursor']
             and p['authentication']['kind']=='provider-authentication' and p['attempt']['kind']=='attempt','provider-source')
        return self._observation(row,'provider-observation','provider_observation',self._provider,
            ('provider',p['channel'],c.key(p['provider_identity']),p['sequence']))[0]
    def _delivery_observe(self,row):
        p=self._input(row,'delivery-observation','delivery_observation')
        need(self._delivery is not None and p['attempt']==self._delivery and p['issuer']=='protected-delivery-runtime','delivery-attempt')
        attempt=self._resolve(self._delivery)
        need(all(p[k]==self.config[k] for k in ('artifact','content_digest','length','recipient','destination','purpose')),'delivery-binding')
        need(p['generation']==attempt['fence']['generation'] and p['token']==attempt['fence']['token'],'delivery-fence')
        ref,fresh=self._observation(row,'delivery-observation','delivery_observation',self._delivery_observations,
            ('delivery',p['source'],p['sequence']))
        if not fresh: return ref
        variants=self._sources[('delivery',p['source'],p['sequence'])]
        if len(variants)>1: self._delivery_dirty=True
        if p['state']=='progress': return ref
        index=len(self._receipts); chunks=self.config['chunks']; previous=self._receipts[-1] if self._receipts else None
        raw=bytes.fromhex(p['content_hex']); full=bytes.fromhex(self.config['content_hex'])
        valid=(index<len(chunks) and p['range']==chunks[index] and p['cursor']==index and p['previous']==previous
               and raw==full[p['range']['start']:p['range']['end']] and byte_digest(raw)==p['range']['digest']
               and (p['state']!='final' or index==len(chunks)-1))
        if not valid or self._final is not None:
            self._delivery_dirty=True; return ref
        receipt=self._append('delivery-receipt',c.digest(['ct34.receipt',self._delivery,index]),
            dict(self._binding(),issuer=OWNER,attempt=self._delivery,state='partial',observation=ref,
                range=p['range'],cursor=index+1,previous=previous,fence=attempt['fence'],
                predicates=[row['ref'] for row in self._guards.values()],attempt_predicates=attempt['predicates'],
                observed_final=p['state']=='final'))
        self._receipts.append(receipt); return ref
    def _migration_ok(self):
        if self._migration is None: return False
        p=self._resolve(self._migration)
        return (p['outcome']=='succeeded' and p['observations']==self._migration_observations
                and self._matches_fence(self.config['target_fence'])
                and self._current_positive())
    def _execute(self,e):
        self.schemas.check(e,'envelope'); q=e['request']; action=q['action']; data=q['data']
        self.schemas.check(data,action)
        need(e['payload_digest']==payload_digest(self.config_digest,q,e['guards']),'payload-digest')
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(d.same(e,old['envelope']),'idempotency-conflict'); return copy.deepcopy(old['result'])
        need(len(self._history)<48,'history-limit'); guards=self._current_guards(e)
        need(q['expected']==self._head,'expected-current'); output=None
        if action=='register_attempt':
            row=data['attempt']; p=self._input(row,'attempt'); expected=d.Model(self.config['dispatch'])._binding()
            need(all(p.get(k)==v for k,v in expected.items()),'attempt-binding')
            self.schemas.check(p.get('lease'),'short_fence')
            if row['ref'] not in self._registered:
                need(len(self._registered)<3,'attempt-limit'); self._registered.append(self._store(row))
            output=row['ref']
        elif action=='observe_provider': output=self._provider_observe(data['row'])
        elif action=='start_delivery':
            self._positive(guards); need(self._delivery is None,'delivery-exists')
            need(data['eligibility']['kind']=='eligibility','eligibility-kind')
            need(guards['capacity']['available']>=self.config['chunks'][0]['end'],'capacity-exhausted')
            output=self._append('delivery-attempt',c.digest(['ct34.delivery',self.config_digest]),
                dict(self._binding(),issuer=OWNER,eligibility=data['eligibility'],chunks=self.config['chunks'],
                    predicates=[r['ref'] for r in e['guards']],fence=dict(generation=self._fence[0],token=self._fence[1])))
            self._delivery=output
        elif action=='observe_delivery': output=self._delivery_observe(data['row'])
        elif action=='delivery_control':
            need(self._delivery is not None,'delivery-missing'); row=data['row'];p=self._input(row,'delivery-control','delivery_control_observation')
            need(p['config']==self.config_digest and p['attempt']==self._delivery,'control-binding')
            need(p['issuer']==('BP03-Control' if p['event'] in ('cancel','revoked') else 'protected-delivery-runtime'),'control-owner')
            need(p['previous']==self._control_head,'control-stale')
            output=self._store(row); self._control_head=output
            if p['event'] in ('cancel','revoked'): self._cancelled=True
            elif p['event']=='cleanup_failed': self._cleanup_failed=True; self._paused=True
            elif p['event']=='cleanup_succeeded': self._cleanup_failed=False
            else: self._paused=True
        elif action in ('resume_delivery','close_delivery'):
            self._positive(guards); need(self._delivery is not None and data['attempt']==self._delivery,'delivery-missing')
            need(data['previous']==(self._receipts[-1] if self._receipts else None) and data['cursor']==len(self._receipts),'resume-chain')
            need(self._matches_fence(self._resolve(self._delivery)['fence']),'delivery-fence')
            need(not self._cancelled and not self._cleanup_failed and not self._delivery_dirty and self._final is None,'delivery-blocked')
            if action=='resume_delivery':
                index=len(self._receipts); chunks=self.config['chunks']
                required=chunks[index]['end']-chunks[index]['start'] if index<len(chunks) else 0
                need(guards['capacity']['available']>=required,'capacity-exhausted'); self._paused=False
            else:
                need(not self._paused and len(self._receipts)==len(self.config['chunks'])
                     and self._resolve(self._receipts[-1])['observed_final'],'delivery-incomplete')
                output=self._append('delivery-receipt',c.digest(['ct34.final',self._delivery]),
                    dict(self._binding(),issuer=OWNER,attempt=self._delivery,state='final',chain=self._receipts[:],
                        predicates=[r['ref'] for r in e['guards']],fence=self._resolve(self._delivery)['fence']))
                self._final=output
        elif action=='begin_migration':
            self._positive(guards); need(self._migration_attempt is None,'migration-exists')
            need(self._matches_fence(self.config['source_fence']),'migration-source-fence')
            self._migration_attempt=self._append('migration-attempt',c.digest(['ct34.migration',self.config_digest]),
                dict(self._binding(),issuer=OWNER,source_fence=self.config['source_fence'],
                     target_fence=self.config['target_fence'],predicates=[r['ref'] for r in e['guards']]))
            output=self._migration_decision(e,'unknown',None)
        elif action=='observe_migration':
            row=data['row'];p=self._input(row,'migration-observation','migration_observation')
            need(p['issuer']=='protected-migration-runtime' and self._migration_attempt is not None
                 and p['attempt']==self._migration_attempt,'migration-attempt')
            need(p['source_fence']==self.config['source_fence'] and p['target_provider']==self.config['target_provider'],'migration-observation-binding')
            output=self._observation(row,'migration-observation','migration_observation',self._migration_observations,
                ('migration',p['source'],p['sequence']))[0]
        else:
            self._positive(guards); need(self._migration_attempt is not None,'migration-missing')
            need(data['observations']==self._migration_observations and data['observations'],'migration-cut')
            need(data['outcome']=='unknown' or data['outcome'] in {self._resolve(r)['outcome'] for r in data['observations']},'migration-result')
            need(self._resolve(self._migration)['outcome']=='unknown' or self._resolve(self._migration)['observations']!=self._migration_observations,'migration-resolved')
            handoff=data['handoff']
            if data['outcome']=='succeeded':
                need(handoff is not None,'handoff-missing');p=self._input(handoff,'resource-handoff','handoff')
                need(p['issuer']=='BP04-ResourceLifecycle' and p['config']==self.config_digest
                     and p['attempt']==self._migration_attempt and p['source_retired']
                     and p['source_fence']==self.config['source_fence'] and p['target_fence']==self.config['target_fence'],'handoff-binding')
                need(self._matches_fence(p['target_fence']),'migration-target-fence');self._store(handoff)
            else: need(handoff is None,'handoff-unexpected')
            output=self._migration_decision(e,data['outcome'],None if handoff is None else handoff['ref'])
        self._head=self._append('convergence-command',c.digest(['ct34.command',self.config_digest,q['idempotency']]),
            dict(issuer=OWNER,request=q,predicates=[r['ref'] for r in e['guards']],previous=self._head,output=output))
        self._publication=self._append('convergence-publication',c.digest(['ct34.publication',self._head]),
            dict(issuer=OWNER,command=self._head,output=output,previous=self._publication))
        result=dict(current=copy.deepcopy(self._head),output=copy.deepcopy(output),**NO_GRANTS)
        self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result));self._history.append(copy.deepcopy(e));return result
    def _migration_decision(self,e,outcome,handoff):
        self._migration_revision+=1
        self._migration=self._append('provider-migration',c.digest(['ct34.migration-decision',self.config_digest]),
            dict(self._binding(),issuer=OWNER,attempt=self._migration_attempt,previous=self._migration,outcome=outcome,
                observations=self._migration_observations[:],handoff=handoff,source_fence=self.config['source_fence'],
                target_fence=self.config['target_fence'],predicates=[r['ref'] for r in e['guards']]),str(self._migration_revision))
        return self._migration
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook'); self._integrity()
        staged=copy.deepcopy(self); result=staged._execute(e)
        if fail_at=='before_commit': raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit': raise SimulatedCrash(True)
        return result
    def provider_status(self,attempt):
        self._integrity();self.schemas.check(attempt,'ref')
        refs=[r for r in self._provider if self._resolve(r)['attempt']==attempt]
        streams={}
        for ref in refs:
            p=self._resolve(ref);streams.setdefault(p['channel'],[]).append(int(p['sequence']))
        gaps=[]
        for channel,sequence in streams.items():
            ordered=sorted(set(sequence));previous=0
            for value in ordered:
                if value>previous+1: gaps.append(dict(channel=channel,start=previous+1,end=value-1))
                previous=value
        return dict(registered=attempt in self._registered,conflict=self._provider_conflict(attempt),
            observations=copy.deepcopy(refs),sequence_gaps=gaps,
            reordered=any(values!=sorted(values) for values in streams.values()),**NO_GRANTS)
    def delivery_status(self):
        self._integrity();return dict(attempt=copy.deepcopy(self._delivery),receipts=copy.deepcopy(self._receipts),
            final=copy.deepcopy(self._final),closure_current=self._final is not None and not self._delivery_dirty,
            conflict=self._delivery_dirty,cancelled=self._cancelled,paused=self._paused,cleanup_failed=self._cleanup_failed,**NO_GRANTS)
    def route(self,fence):
        self._integrity();self.schemas.check(fence,'fence')
        if self._migration_attempt is None:
            permitted=fence==self.config['source_fence'] and self._matches_fence(fence) and self._current_positive()
        else: permitted=self._migration_ok() and fence==self.config['target_fence']
        need(permitted,'migration-route-blocked');return dict(route_predicate_conformant=True,**NO_GRANTS)
    def recovery_input(self,decision):
        self._integrity();need(decision==self._migration and self._migration_ok(),'recovery-unavailable')
        return dict(migration=copy.deepcopy(decision),binding=copy.deepcopy(self._resolve(decision)),
                    recovery_input_candidate=True,**NO_GRANTS)
    def register(self,consumer,e,fail_at=None):
        self._integrity();need(type(consumer) is d.Model and consumer.config==self.config['dispatch'],'dispatch-owner')
        consumer._integrity();self.schemas.check(e,'envelope');need(e['request']['action']=='register_attempt','register-action')
        self.schemas.check(e['request']['data'],'register_attempt')
        row=e['request']['data']['attempt'];need(row['ref'] in consumer._attempts and consumer.resolve(row['ref'],'attempt')==row['payload'],'attempt-source')
        return self.apply(e,fail_at)
    def dispatch_observation(self,consumer,ref):
        self._integrity();need(type(consumer) is d.Model and consumer.config==self.config['dispatch'],'dispatch-owner')
        consumer._integrity();p=self._resolve(ref,'provider-observation');attempt=p['attempt']
        need(attempt in self._registered and attempt in consumer._attempts,'attempt-unregistered')
        need(not self._provider_conflict(attempt),'provider-conflict')
        lease=consumer.resolve(attempt,'attempt')['lease']
        return c.record('protected-observation',c.digest(['ct34.dispatch',ref]),dict(issuer=OWNER,
            config=consumer.config_digest,attempt=attempt,lease=lease,source=p['channel'],signal=p['signal'],
            source_identity=c.digest(['ct34.source',ref]),sequence=p['sequence'],raw_digest=p['raw_digest']))
    def dispatch(self,consumer,e,ref,fail_at=None):
        expected=self.dispatch_observation(consumer,ref)
        consumer.schemas.check(e,'envelope');need(e['request']['operation']=='observe' and d.same(e['request']['evidence'],expected),'dispatch-projection')
        return dict(consumer_result=consumer.apply(e,fail_at=fail_at),source=copy.deepcopy(ref),**NO_GRANTS)
    def start_delivery(self,owner,prerequisite,e,fail_at=None):
        self._integrity();need(type(owner) is a.Model,'artifact-owner');self.schemas.check(e,'envelope')
        need(e['request']['action']=='start_delivery','delivery-action');self.schemas.check(e['request']['data'],'start_delivery')
        owner.schemas.check(prerequisite)
        q=prerequisite['request'];need(q['operation']=='delivery.check' and q['subject']==self.config['artifact']
            and all(q[k]==self.config[k] for k in ('recipient','destination','purpose'))
            and q['scope']==self.config['dispatch']['scope'] and q['actor']==self.config['dispatch']['actor']
            and q['eligibility']==e['request']['data']['eligibility'],'artifact-binding')
        p=owner.resolve(q['subject'],'artifact-revision')
        need(p['content_digest']==self.config['content_digest'] and p['content_length']==self.config['length'],'artifact-content')
        # BP02 consume is read-only; BP04 commits only after exact prerequisites.
        owner.consume(prerequisite)
        return self.apply(e,fail_at)


SOURCE_SPEC=(
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Provider convergence, delivery, and migration','## Capacity authority'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP04-005-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP04-005-R1 -->'),
 ('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Logical context and fact authority matrix','## Information layers'),
 ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md','e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d','## Artifact identity lineage lifecycle and eligibility','## Transformation operation lifecycle and semantic completion'),
 ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md','d64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45','## Authorization lineage and contraction','## Approval and control boundary'),
 ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md','5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f','## Classification and handling','## Consent, privacy, Conversation, and Memory'))

def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        content=launcher.checked(launcher.BLUEPRINT/name,sha).decode();content=start+content.split(start,1)[1].split(end,1)[0]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')

if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    check_source();sys.path.insert(0,str(ROOT/'tests'));from test_provider_convergence_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
