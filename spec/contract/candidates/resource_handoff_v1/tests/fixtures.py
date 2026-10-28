"""Protected finite owner inputs; no authentic binding/permission issuance."""
import copy
import sys
import validate_handoff as v
r,p,c=v.r,v.p,v.c
sys.modules['validate_resource_lifecycle']=r
rt=v.launcher.load_checked('_ct63_resource_fixtures',v.ROOT.parent/'resource_lifecycle_v1/tests/test_resource_lifecycle_contract.py',
                          v.pins.UPSTREAM['resource_lifecycle_v1/tests/test_resource_lifecycle_contract.py'])
sys.modules['validate_provider_convergence']=p
pt=v.launcher.load_checked('_ct63_provider_fixtures',v.ROOT.parent/'provider_convergence_v1/tests/test_provider_convergence_contract.py',
                          v.pins.UPSTREAM['provider_convergence_v1/tests/test_provider_convergence_contract.py'])
sys.modules['validate_context']=c
ct=v.launcher.load_checked('_ct63_context_fixtures',v.ROOT.parent/'context_v1/tests/test_context_contract.py',
                          v.pins.UPSTREAM['context_v1/tests/test_context_contract.py'])
TEMPLATE=pt.Builder()


def command(owner,operation='renew',*,target=False,holder=None,allowed=True,evidence=None,outcome=None,idempotency=None):
    n=owner._native;prior=n._resolve(n._head);pair=owner._bootstrap['target'] if target else n._selection
    q=dict(operation=operation,issuer=r.OWNER,idempotency=idempotency or 'ct63.resource-'+str(len(n._history)+1),
           expected=n._head,holder=None if operation.startswith('observe-') else holder or prior['holder'],
           generation=None if operation.startswith('observe-') else prior['generation'],
           token=None if operation.startswith('observe-') else prior['token'],policy=n.config['policy'],
           observations=copy.deepcopy(n._observations),evidence=evidence,outcome=outcome,reason='governed versioned resource use',
           binding=dict(pair,profile=owner.profile_digest))
    authorization=c.record('resource-authorization',r.authorization_id(n.config_digest),
        dict(issuer='BP03-Authorization',config=n.config_digest,command=r.command_digest(n.config_digest,q),allowed=allowed),
        str(int(n._authorization['revision'])+1))
    return dict(request=q,authorization=authorization,payload_digest=r.payload_digest(n.config_digest,q,authorization))


class Builder:
    def __init__(self):
        self.cfg=copy.deepcopy(TEMPLATE.cfg)
        config=rt.config(self.cfg['dispatch']);config['resource']=self.cfg['resource']
        base=rt.Builder(config).activated()
        self.resource=dict(config=config,bootstrap=base.m.history(),target=dict(provider=self.cfg['target_provider'],configuration=self.cfg['target_configuration']))
        owner=v.ResourceOwner(**self.resource)
        self.move=command(owner,target=True,holder=config['holders'][1])
        self.cfg['source_fence']=v.fence(owner.proof());self.cfg['target_fence']=v.fence(owner.preview(self.move))
        self.m=v.Model(self.resource,self.cfg);self.sequence=0;self.guard_revision={role:0 for role in p.ROLES}
    def resource_event(self,envelope):return dict(kind='resource',envelope=envelope)
    def resource_apply(self,operation='renew',**kw):
        return self.m.apply(self.resource_event(command(self.m._resource,operation,**kw)))
    def envelope(self,action,data,*,allowed=None):
        self.sequence+=1
        q=dict(action=action,data=copy.deepcopy(data),expected=self.m._provider._head,idempotency='ct63.provider-'+str(self.sequence))
        guards=[]
        for role,issuer in p.ROLES.items():
            self.guard_revision[role]+=1
            if role=='lease':row=self.m.lease_guard(q,str(self.guard_revision[role]))
            else:
                row=c.record('convergence-guard',p.guard_id(self.m._provider.config_digest,role),
                    dict(role=role,issuer=issuer,config=self.m._provider.config_digest,
                         command=p.command_digest(self.m._provider.config_digest,q),allowed=True if allowed is None else allowed.get(role,True),
                         upstream=[guards[0]['ref']] if role=='authorization' else [],generation=None,token=None,
                         available=len(bytes.fromhex(self.cfg['content_hex'])) if role=='capacity' else None,
                         backpressure=False if role=='capacity' else None),str(self.guard_revision[role]))
            guards.append(row)
        return dict(request=q,guards=guards,payload_digest=p.payload_digest(self.m._provider.config_digest,q,guards))
    def event(self,action,data,**kw):return dict(kind='provider',envelope=self.envelope(action,data,**kw))
    def apply(self,action,data,**kw):return self.m.apply(self.event(action,data,**kw))
    def begin(self):return self.apply('begin_migration',{})
    def move_target(self):return self.m.apply(self.resource_event(self.move))
    def observation(self,outcome='succeeded'):
        return c.record('migration-observation','ct63-observation-'+str(self.sequence+1),
            dict(issuer='protected-migration-runtime',config=self.m._provider.config_digest,
                 attempt=self.m._provider._migration_attempt,source_fence=self.cfg['source_fence'],target_provider=self.cfg['target_provider'],
                 source='protected-runtime',sequence=str(self.sequence+1),outcome=outcome,raw_digest=c.digest(['result',outcome,self.sequence])))
    def observe(self,outcome='succeeded'):return self.apply('observe_migration',dict(row=self.observation(outcome)))
    def reconcile(self,outcome='succeeded'):
        return self.apply('reconcile_migration',dict(observations=self.m._provider._migration_observations[:],outcome=outcome,
                          handoff=self.m.handoff() if outcome=='succeeded' else None))
    def ready(self):self.begin();self.move_target();self.observe();self.reconcile();return self
    def time(self):
        owner=self.m._resource;n=owner._native
        row=c.record('protected-resource-time','ct63-time-'+str(len(n._history)),dict(issuer='protected-local-clock',config=n.config_digest,
            process=rt.ext('process'),epoch='one',sequence=str(len(n._history)),wall=1,monotonic=1,event='heartbeat',uncertainty=0))
        return self.resource_apply('observe-time',evidence=row)
    def effect(self,outcome='succeeded'):
        n=self.m._resource._native;attempt=n._resolve(n._attempt)
        row=c.record('protected-resource-effect','ct63-effect-'+str(len(n._history)),dict(issuer='protected-resource-runtime',config=n.config_digest,
            attempt=n._attempt,resource=n.config['resource'],holder=attempt['holder'],generation=attempt['generation'],token=attempt['token'],
            source='protected-runtime',sequence=str(len(n._history)),outcome=outcome,raw_digest=c.digest(['effect',outcome,len(n._history)])))
        return self.resource_apply('observe-effect',evidence=row)


def recovery_database(cfg):
    mapped=v.b.bindings(cfg);lineage,actor=v.b.identities(cfg);b=ct.recovery_fixture(False)
    changes=[(ct.LINEAGE,lineage),(ct.ext('binding','old'),mapped['source_provider']),
             (ct.ext('lease','old'),mapped['source_fence']['lease']),(ct.ext('fencing','old'),mapped['source_fence']['fencing'])]
    rows=[]
    for row in b.records:
        body=copy.deepcopy(row['payload'])
        for old,new in changes:body=ct.replace(body,old,new)
        new=c.record(row['ref']['kind'],row['ref']['id'],body,row['ref']['revision']);changes.append((row['ref'],new['ref']));rows.append(new)
    for old,new in changes:b.current=ct.replace(b.current,old,new);b.request=ct.replace(b.request,old,new)
    b.records=rows;b.request.update(actor=actor,purpose=cfg['purpose'],provider=mapped['target_provider'],
        lease=mapped['target_fence']['lease'],fencing=mapped['target_fence']['fencing'],migration_required=True)
    db=c.Database(b.database(),c.Schemas());cfg['source_cut']=v.b.source_cut(db,b.request['context']);cfg['recovery_input']=v.b.recovery_input(cfg,db,b.request)
    return b


def recovery_envelope(prepared):
    b=ct.Builder();b.records=prepared['database']['records'];b.current=prepared['database']['current'];b.request=prepared['request'];return b.envelope()
