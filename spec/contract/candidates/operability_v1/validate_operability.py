#!/usr/bin/env python3
"""CT36 finite event projection, explicit stream loss and operational convergence."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
CAPACITY_PINS={'run.py':'500749a3b888a0b91812eebe6f6f42a570665110ee144a10bd05e360749e4db4',
 'validate_capacity.py':'37febb4900d6fe6757e8b94517d336fb636fb1a6d73050ae5ccc718e21515a76',
 'schemas/capacity.schema.json':'2f59cffaffc9fde87bc3993833a3b6565848be6b76682551c30c06fba1fc7d38'}
RESOURCE_PINS={'run.py':'f07eb7da856a30e706b8e074105ff2c4e2ae42dae0bcac1b39af2dfa208e4e1c',
 'validate_resource_lifecycle.py':'deff41faf7a9b6b27343923cd750a5b3b07cbf3c3f34393c7707fa178bb350e3',
 'schemas/resource_lifecycle.schema.json':'e618e9a4de8282dfea5d63d47a3f016b005eee914992f0ebfbb01a80c388c03f'}
for directory,pins in [('capacity_v1',CAPACITY_PINS),('resource_lifecycle_v1',RESOURCE_PINS)]:
    for name,sha in pins.items(): launcher.checked(ROOT.parent/directory/name,sha)
cap=launcher.load_checked('_ct36_capacity',ROOT.parent/'capacity_v1/validate_capacity.py',CAPACITY_PINS['validate_capacity.py'])
resource=launcher.load_checked('_ct36_resource',ROOT.parent/'resource_lifecycle_v1/validate_resource_lifecycle.py',RESOURCE_PINS['validate_resource_lifecycle.py'])
c,common,need,Rejection=cap.c,cap.common,cap.need,cap.Rejection
same=cap.p.d.same
OWNER='BP04-PlatformEventOperability'
EVENT_ACTIONS=('append','read','replay','retire')
NO_GRANTS=dict(source_state=False,operation_authorized=False,lease=False,fencing=False,capacity=False,
 budget=False,credential_scope=False,semantic_completion=False,physical_recovery=False,promotion=False,
 production_durability=False,platform_gate=False,contract_issued=False)


def domain(q): return 'events' if q['action'] in EVENT_ACTIONS else 'operation'
def command_digest(config,q): return c.digest([config,q])
def payload_digest(config,q,authorization,fence): return c.digest([config,q,authorization,fence])
def authorization_id(config,q): return c.digest(['ct36.authorization',config,domain(q)])
def fence_id(config): return c.digest(['ct36.fence',config])


class Schemas(cap.Schemas):
    def __init__(self):
        data=common.read_json(ROOT/'schemas/operability.schema.json')
        need(data.get('$id')=='urn:veronica:ct36:unissued:operability' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
        self.resource=resource.Schemas()


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):
        self.committed=committed;super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas();self.schemas.check(config,'config')
        cap.Model(config['capacity']);resource.Model(config['resource'])
        self.config=copy.deepcopy(config);self.config_digest=c.digest(config)
        self._records={};self._bindings={};self._head=None;self._publication=None;self._history=[];self._replays={}
        self._authorizations={};self._fence=None;self._generations={}
        self._events={};self._source_events={};self._retentions={};self._losses={};self._cursors={}
        self._operation=None;self._operation_head=None;self._observations=[];self._checkpoints=[]
        self._operation_revision=0
        streams=config['streams'];need(len({c.slot(s['ref']) for s in streams})==len(streams),'stream-duplicate')
        for index,s in enumerate(streams):
            need(s['ref']['kind']=='platform-event-stream' and s['projection']['kind']=='event-projection'
                 and s['consumer']['kind']=='event-consumer','stream-reference-kind')
            need(s['slot']<len(config['capacity']['requests']),'source-slot')
            need(same(s['scope'],config['capacity']['requests'][s['slot']]['dispatch']['scope']),'stream-lineage')
            self._input(s['retention'],'event-retention-policy','retention_policy');self._store(s['retention'])
            self._events[index]=[];self._source_events[index]={};self._retentions[index]=None
            self._losses[index]={};self._cursors[index]=0
        op=config['operation'];rc=config['resource'];dc=config['capacity']['requests'][0]['dispatch']
        need(op['identity']['kind']=='platform-technical-operation' and op['source']!=op['target'],'operation-revisions')
        need(op['region']['kind']=='region' and op['failure_domain']['kind']=='failure-domain','operation-location')
        need(rc['subject']==op['identity'] and rc['payload_digest']==c.digest(op) and rc['purpose']==op['purpose'],'operation-resource')
        need(all(same(rc[k],dc[k]) for k in ('scope','actor','capability','profile','provider','configuration','lineage')),'operation-lineage')
        need(len({(b['authority'],c.slot(b['subject'])) for b in op['affected']})==len(op['affected']),'affected-duplicate')
        need(len({c.slot(x) for x in op['preconditions']})==len(op['preconditions']),'precondition-duplicate')
        for ref in c.walk_refs(config):self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=64,'history-limit')
        for e in history:
            size=len(self._history);self._execute(e);need(len(self._history)==size+1,'duplicate-history-command')
    def _view(self):return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def history(self):self._integrity();return copy.deepcopy(self._history)
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def resolve(self,ref,kind=None):self._integrity();return copy.deepcopy(self._resolve(ref,kind))
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref');row=self._records.get(c.key(ref))
        need(row is not None and row['ref']==ref and (kind is None or ref['kind']==kind),'owned-reference');return row['payload']
    def _bind(self,ref):
        key=c.key(ref);old=self._bindings.get(key);need(old is None or old==ref['digest'],'reference-rebind');self._bindings[key]=ref['digest']
    def _store(self,row):
        for ref in c.walk_refs(row):self._bind(ref)
        old=self._records.get(c.key(row['ref']));need(old is None or same(old,row),'record-conflict')
        self._records[c.key(row['ref'])]=copy.deepcopy(row);need(len(self._records)<=512,'fact-limit');return copy.deepcopy(row['ref'])
    def _append(self,kind,identity,body,revision='1'):return self._store(c.record(kind,identity,body,revision))
    def _input(self,row,kind,definition=None):
        self.schemas.check(row,'record')
        if definition:self.schemas.check(row['payload'],definition)
        ref=row['ref'];need(ref['kind']==kind and same(c.record(kind,ref['id'],row['payload'],ref['revision']),row),'evidence-digest')
        for r in c.walk_refs(row):self._bind(r)
        return row['payload']
    def _stream(self,index):
        need(type(index) is int and 0<=index<len(self.config['streams']),'stream-index');return self.config['streams'][index]
    def _guards(self,e):
        q=e['request'];area=domain(q);row=e['authorization'];v=self._input(row,'operability-authorization','authorization')
        need(v['config']==self.config_digest and v['domain']==area and v['command']==command_digest(self.config_digest,q)
             and row['ref']['id']==authorization_id(self.config_digest,q),'authorization-binding')
        old=self._authorizations.get(area)
        need(old is None or int(row['ref']['revision'])>=int(old['ref']['revision']),'authorization-stale')
        self._authorizations[area]=copy.deepcopy(row);self._store(row)
        if area=='events':need(e['fence'] is None,'unexpected-fence')
        else:
            row=e['fence'];need(row is not None,'fence-missing');v=self._input(row,'operability-fence','fence')
            need(v['config']==self.config_digest and v['command']==command_digest(self.config_digest,q)
                 and v['resource_config']==c.digest(self.config['resource']) and row['ref']['id']==fence_id(self.config_digest),'fence-binding')
            self.schemas.resource.check(v['proof'],'proof')
            need(self._fence is None or int(row['ref']['revision'])>=int(self._fence['ref']['revision']),'fence-stale')
            proof=v['proof'];generation=proof['generation']
            if generation is not None:
                pair=(proof['holder'],proof['token']);old=self._generations.get(generation)
                need(old is None or same(old,pair),'fence-generation-rebind')
                need(not self._generations or generation>=max(self._generations),'fence-generation-stale')
                self._generations[generation]=copy.deepcopy(pair)
            if v['allowed']:need(proof['lease'] is not None and proof['token'] is not None and generation is not None,'fence-not-live')
            self._fence=copy.deepcopy(row);self._store(row)
    def _positive(self,area):
        auth=self._authorizations.get(area)
        return bool(auth and auth['payload']['outcome']=='authorized' and
                    (area=='events' or self._fence and self._fence['payload']['allowed']))
    def _event(self,q):
        data=q['data'];i=data['stream'];s=self._stream(i);fact=data['fact'];v=self._input(fact,fact['ref']['kind'])
        need(fact['ref']['kind'] in ('capacity-request','capacity-admission','capacity-reservation') and v.get('issuer')==cap.OWNER,'source-kind')
        need(v.get('config')==c.digest(self.config['capacity']) and type(v.get('slot')) is int and v['slot']==s['slot'],'source-binding')
        need(data['source_cut']['kind']=='capacity-command','source-cut-kind')
        old=self._source_events[i].get(c.key(fact['ref']))
        if old is not None:
            prior=self._resolve(old)
            need(prior['source']==fact['ref'] and prior['source_cut']==data['source_cut']
                 and same(prior['payload'],v),'source-event-conflict');return old
        need(len(self._events[i])<32,'event-limit');sequence=len(self._events[i])+1
        row=dict(issuer=OWNER,config=self.config_digest,stream=s['ref'],scope=s['scope'],source_config=c.digest(self.config['capacity']),
                 source=fact['ref'],source_cut=data['source_cut'],sequence=sequence,cursor=dict(stream=s['ref'],sequence=sequence),
                 projection=s['projection'],retention=s['retention']['ref'],payload=v,payload_digest=c.digest(v),
                 idempotency=q['idempotency'],command=command_digest(self.config_digest,q))
        ref=self._append('platform-event',c.digest(['ct36.event',self.config_digest,s['ref'],sequence]),row)
        self._events[i].append(ref);self._source_events[i][c.key(fact['ref'])]=ref;return ref
    def _read(self,q):
        data=q['data'];i=data['stream'];s=self._stream(i);seq=data['sequence'];cursor=self._cursors[i]
        need(data['projection']==s['projection'] and data['policy']==s['retention']['ref'] and data['consumer']==s['consumer'],'consumer-binding')
        need(data['retention']==self._retentions[i] and data['expected_cursor']==cursor,'cursor-or-retention-stale')
        events=self._events[i];event=events[seq-1] if seq<=len(events) else None
        need(data['event']==event and data['source_cut']==(self._resolve(event)['source_cut'] if event else None),'event-cursor-binding')
        gaps=[]
        if q['action']=='replay' and not s['retention']['payload']['replay']:outcome='replay_denied'
        elif seq>cursor+1:
            outcome='gap';gaps=[dict(sequence=n,reason=self._losses[i].get(n,'retained' if n<=len(events) else 'missing')) for n in range(cursor+1,seq)]
        elif event is None:outcome='missing'
        elif seq in self._losses[i]:outcome=self._losses[i][seq]
        elif seq<=cursor:outcome='duplicate'
        else:outcome='replayed' if q['action']=='replay' else 'consumed';self._cursors[i]=seq
        return self._append('event-consumption',c.digest(['ct36.consume',self.config_digest,q['idempotency']]),
            dict(issuer=OWNER,config=self.config_digest,request=data,stream=s['ref'],outcome=outcome,gaps=gaps,
                 previous_cursor=cursor,cursor=self._cursors[i],payload_digest=self._resolve(event)['payload_digest'] if event else None,
                 idempotency=q['idempotency'],command=command_digest(self.config_digest,q)))
    def _retire(self,q):
        data=q['data'];i=data['stream'];s=self._stream(i);old=self._retentions[i]
        need(data['policy']==s['retention']['ref'] and data['expected']==old,'retention-policy-or-current')
        previous=self._resolve(old)['through'] if old else 0
        need(previous<data['through']<=len(self._events[i]),'retention-range')
        ref=self._append('event-retention',c.digest(['ct36.retention',self.config_digest,s['ref']]),
            dict(issuer=OWNER,config=self.config_digest,stream=s['ref'],policy=data['policy'],previous=old,
                 through=data['through'],mode=data['mode'],idempotency=q['idempotency'],
                 command=command_digest(self.config_digest,q)),str(data['through']))
        for seq in range(previous+1,data['through']+1):self._losses[i][seq]=data['mode']
        self._retentions[i]=ref;return ref
    def _operation_decision(self,state,results=()):
        self._operation_revision+=1
        self._operation_head=self._append('operational-decision',c.digest(['ct36.operation',self.config_digest]),
            dict(issuer=OWNER,config=self.config_digest,descriptor=self.config['operation'],operation=self._operation,
                 previous=self._operation_head,state=state,observations=self._observations[:],checkpoints=self._checkpoints[:],
                 results=list(results),authorization=self._authorizations['operation']['ref'],fence=self._fence['ref']),str(self._operation_revision))
        return self._operation_head
    def _begin(self,e):
        need(self._operation is None,'operation-exists');row=e['request']['data']['preconditions'];v=self._input(row,'operability-preconditions','precondition')
        need(v['config']==self.config_digest and v['expected']==self._head
             and v['preconditions']==self.config['operation']['preconditions'] and v['outcome']=='satisfied','preconditions-unmet')
        self._store(row)
        self._operation=self._append('operational-operation',c.digest(['ct36.operation-identity',self.config_digest]),
            dict(issuer=OWNER,config=self.config_digest,descriptor=self.config['operation'],preconditions=row['ref'],
                 idempotency=e['request']['idempotency'],command=command_digest(self.config_digest,e['request']),
                 authorization=self._authorizations['operation']['ref'],fence=self._fence['ref']))
        return self._operation_decision('begun')
    def _observe(self,row):
        need(self._operation is not None,'operation-missing');v=self._input(row,'operability-observation','observation')
        need(v['config']==self.config_digest and v['operation']==self._operation,'observation-binding')
        need((v['exit_code'] is not None)==(v['kind']=='tool_exit'),'observation-fields')
        for ref in self._observations:
            if same(self._resolve(ref),v):return ref
        need(len(self._observations)<16,'observation-limit');ref=self._store(row);self._observations.append(ref);return ref
    def _checkpoint(self,data):
        need(self._operation is not None and data['expected']==self._operation_head,'operation-current')
        need(data['previous']==(self._checkpoints[-1] if self._checkpoints else None),'checkpoint-current')
        need(data['marker']['kind']=='checkpoint-artifact' and len(self._checkpoints)<16,'checkpoint-marker-or-limit')
        ref=self._append('operational-checkpoint',c.digest(['ct36.checkpoint',self.config_digest,len(self._checkpoints)+1]),
            dict(issuer=OWNER,config=self.config_digest,operation=self._operation,previous=data['previous'],marker=data['marker'],
                 observations=self._observations[:],fence=self._fence['ref'],authorization=self._authorizations['operation']['ref']))
        self._checkpoints.append(ref);return ref
    def _reconcile(self,data):
        need(self._operation is not None and data['expected']==self._operation_head,'operation-current')
        need(data['observations']==self._observations and data['checkpoints']==self._checkpoints and self._observations,'operation-cut')
        affected=self.config['operation']['affected'];need(len(data['results'])==len(affected),'result-closure')
        results=[];outcomes=[]
        for boundary,row in zip(affected,data['results']):
            v=self._input(row,'operability-authority-result','authority_result')
            need(v['issuer']==boundary['authority'] and v['boundary']==boundary and v['config']==self.config_digest
                 and v['operation']==self._operation and v['expected']==self._operation_head
                 and v['observations']==self._observations and v['checkpoints']==self._checkpoints
                 and same(v['fence'],self._fence['payload']['proof']),'authority-result-binding')
            results.append(self._store(row));outcomes.append(v['outcome'])
        state='failed' if 'failed' in outcomes else 'unknown' if 'unknown' in outcomes else 'succeeded'
        return self._operation_decision(state,results)
    def _execute(self,e):
        self.schemas.check(e,'envelope');q=e['request'];action=q['action'];data=q['data'];self.schemas.check(data,action)
        need(e['payload_digest']==payload_digest(self.config_digest,q,e['authorization'],e['fence']),'payload-digest')
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(same(e,old['envelope']),'idempotency-conflict');return copy.deepcopy(old['result'])
        need(len(self._history)<64,'history-limit');need(q['expected']==self._head,'expected-current');self._guards(e)
        if action!='observe_operation':need(self._positive(domain(q)),'predicate-denied')
        if action=='append':output=self._event(q)
        elif action in ('read','replay'):output=self._read(q)
        elif action=='retire':output=self._retire(q)
        elif action=='begin':output=self._begin(e)
        elif action=='observe_operation':output=self._observe(data['row'])
        elif action=='checkpoint':output=self._checkpoint(data)
        else:output=self._reconcile(data)
        self._head=self._append('operability-command',c.digest(['ct36.command',self.config_digest,q['idempotency']]),
            dict(config=self.config_digest,previous=self._head,request=q,payload_digest=e['payload_digest'],output=output))
        self._publication=self._append('operability-publication',c.digest(['ct36.publication',self._head]),
            dict(issuer=OWNER,config=self.config_digest,command=self._head,output=output,previous=self._publication))
        result=dict(current=copy.deepcopy(self._head),output=copy.deepcopy(output),**NO_GRANTS)
        self._history.append(copy.deepcopy(e));self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result));return result
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit':raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise SimulatedCrash(True)
        return result
    def append_capacity(self,owner,envelope,fail_at=None):
        self._integrity();need(type(owner) is cap.Model,'source-owner');owner._integrity()
        self.schemas.check(envelope,'envelope');q=envelope['request'];need(q['action']=='append','source-action');self.schemas.check(q['data'],'append')
        data=q['data'];fact=data['fact'];self._stream(data['stream'])
        need(same(owner.config,self.config['capacity']) and owner._head==data['source_cut'],'source-current')
        need(same(owner.resolve(fact['ref']),fact['payload']),'source-fact')
        return self.apply(envelope,fail_at)
    def fence_guard(self,owner,request,revision,proof):
        self._integrity();need(type(owner) is resource.Model,'resource-owner');owner._integrity();self.schemas.check(request,'request')
        need(domain(request)=='operation' and same(owner.config,self.config['resource']),'resource-binding');owner.check_use(proof)
        return c.record('operability-fence',fence_id(self.config_digest),dict(issuer=resource.OWNER,config=self.config_digest,
            command=command_digest(self.config_digest,request),resource_config=owner.config_digest,proof=copy.deepcopy(proof),allowed=True),revision)
    def apply_operational(self,owner,envelope,proof,fail_at=None):
        self.schemas.check(envelope,'envelope');need(envelope['fence'] is not None,'fence-missing')
        expected=self.fence_guard(owner,envelope['request'],envelope['fence']['ref']['revision'],proof)
        need(same(expected,envelope['fence']),'fence-projection');return self.apply(envelope,fail_at)
    def stream_status(self,index):
        self._integrity();s=self._stream(index)
        return dict(stream=copy.deepcopy(s['ref']),events=copy.deepcopy(self._events[index]),cursor=self._cursors[index],
                    retention=copy.deepcopy(self._retentions[index]),losses=copy.deepcopy(self._losses[index]),**NO_GRANTS)
    def operation_status(self):
        self._integrity();head=self._resolve(self._operation_head) if self._operation_head else None
        clear=bool(head and head['state']=='succeeded' and head['observations']==self._observations
                   and head['checkpoints']==self._checkpoints and self._positive('operation')
                   and self._resolve(head['fence'])['proof']==self._fence['payload']['proof'])
        return dict(operation=copy.deepcopy(self._operation),current=copy.deepcopy(self._operation_head),
            state=head['state'] if head else 'unstarted',blocked=not clear,observations=copy.deepcopy(self._observations),
            checkpoints=copy.deepcopy(self._checkpoints),**NO_GRANTS)
    def consume_operation(self,owner,proof):
        status=self.operation_status();need(not status['blocked'],'operation-unconverged')
        need(type(owner) is resource.Model and same(owner.config,self.config['resource']),'resource-binding');owner.check_use(proof)
        need(same(proof,self._fence['payload']['proof']),'operation-fence-stale')
        return dict(operation=status['operation'],decision=status['current'],operability_predicate_conformant=True,**NO_GRANTS)


SOURCE_SPEC=(('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Platform events and operability', '## Observability policy and telemetry non-authority'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP04-007-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP04-007-R1 -->'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Information layers'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'))
def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        content=launcher.checked(launcher.BLUEPRINT/name,sha).decode();content=start+content.split(start,1)[1].split(end,1)[0]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')

if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    check_source();sys.path.insert(0,str(ROOT/'tests'));from test_operability_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
