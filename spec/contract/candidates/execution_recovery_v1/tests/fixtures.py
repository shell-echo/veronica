"""Protected independent sources; actual native producers and execution owner."""
import copy
import sys
from unittest.mock import patch
import validate_continuation as v
sys.modules['validate_handoff']=v.g
gt=v.launcher.load_checked('_ct64_handoff_fixtures',v.ROOT.parent/'resource_handoff_v1/tests/fixtures.py',v.pins.UPSTREAM['resource_handoff_v1/tests/fixtures.py'])
sys.modules['validate_consumption']=v.n
ef=v.launcher.load_checked('_ct64_authority_fixtures',v.ROOT.parent/'execution_authority_v1/tests/fixtures.py',v.pins.UPSTREAM['execution_authority_v1/tests/fixtures.py'])
c=v.c
BASES={}


class Proxy:
    def __init__(self,owner):self.owner=owner
    def __getattr__(self,name):return getattr(object.__getattribute__(self,'owner')._execution,name)
    def apply(self,event):return self.owner.apply(dict(kind='execution',event=event))
    def snapshot(self):return self.owner._execution.snapshot()


class Builder:
    def __init__(self,waiting=False,approval=False):
        key=(waiting,approval)
        if key in BASES:
            # Separate owner objects/journals, never a permission/result cache.
            self.__dict__=copy.deepcopy(BASES[key].__dict__);return
        cfg=copy.deepcopy(gt.TEMPLATE.cfg);cfg['purpose']=cfg['dispatch']['purpose']='admitted-purpose'
        cfg['dispatch']['actor']=ef.t.actor();cfg['dispatch']['scope']=ef.t.scope()
        resource_config=gt.rt.config(cfg['dispatch']);resource_config['resource']=cfg['resource']
        base=gt.rt.Builder(resource_config).activated()
        resource=dict(config=resource_config,bootstrap=base.m.history(),target=dict(provider=cfg['target_provider'],configuration=cfg['target_configuration']))
        owner=v.g.ResourceOwner(**resource);move=gt.command(owner,target=True,holder=resource_config['holders'][1])
        cfg['source_fence']=v.g.fence(owner.proof());cfg['target_fence']=v.g.fence(owner.preview(move))
        cb=gt.ct.recovery_fixture(False);lineage,actor=v.g.b.identities(cfg)
        changes=[(gt.ct.LINEAGE,lineage)];rows=[]
        for row in cb.records:
            if row['ref']['kind'] in ('execution','checkpoint'):continue
            body=copy.deepcopy(row['payload'])
            for old,new in changes:body=gt.ct.replace(body,old,new)
            new=c.record(row['ref']['kind'],row['ref']['id'],body,row['ref']['revision'])
            changes.append((row['ref'],new['ref']));rows.append(new)
        def ref(kind,identity):return next(r['ref'] for r in rows if r['ref']['kind']==kind and r['ref']['id']==identity)
        source=dict(database=dict(records=rows,current=[r['ref'] for r in rows]),context=ref('context','context'),history=ref('cut','cut'),
                    workspace=ref('workspace','workspace'),effects=ref('effects','effects'),plan=None,step=None,
                    provider_checkpoint=gt.ct.ext('provider-observation'))
        commitment=v.anchor(resource,ef.t.scope(),ef.t.actor(),cfg['purpose'],source)
        mapped=v.g.b.bindings(cfg);machine=v.e.Machine();prefix=[]
        def step(op,**kwargs):
            q=ef.normalize(ef.x.request(machine,op,**kwargs));envelope=ef.x.oracle(q)
            result=machine.apply(envelope);assert result['path']=='A',result;prefix.append(envelope)
        step('wo.create',data=dict(criteria=ef.x.criteria(roles=[dict(role='required',required=True)] if waiting=='handoff' else []),cuts=[commitment['ref']]))
        step('run.activate',data=dict(fencing=mapped['source_fence']['fencing']))
        if waiting=='handoff':
            step('run.spawn',run='child',peer='root')
            step('run.handoff',peer='child')
            step('run.request-suspend',run='child',data=dict(mode='protective'))
            step('run.confirm-suspend',run='child',data=dict(cuts=[commitment['ref']]))
        elif waiting:step('run.await',data=dict(cuts=[commitment['ref']]))
        step('run.request-suspend',data=dict(mode='protective'))
        step('run.confirm-suspend',data=dict(cuts=[commitment['ref']]))
        source_history=ef.t.Builder().source.history()
        temporary=v.n.Model(prefix,ef.t.scope(),ef.t.actor(),source_history);temporary._ct64_prefix=prefix
        projected=v.project(temporary,resource,cfg,source,'root');db=c.Database(projected['database'],c.Schemas())
        cfg['source_cut']=v.g.b.source_cut(db,source['context']);cfg['recovery_input']=v.g.b.recovery_input(cfg,db,projected['request'])
        gh=gt.Builder.__new__(gt.Builder);gh.cfg=cfg;gh.resource=resource;gh.move=move
        gh.m=v.g.Model(resource,cfg);gh.sequence=0;gh.guard_revision={r:0 for r in v.g.p.ROLES};gh.ready()
        execution=dict(execution_history=prefix,scope=ef.t.scope(),actor=ef.t.actor(),source_history=source_history,history=[])
        handoff=dict(resource=resource,config=cfg,history=gh.m.history())
        preliminary=v.Model(execution,handoff,source,'root');prepared=preliminary.prepare()
        request=ef.normalize(ef.x.request(machine,'run.resume',data=dict(checkpoint=machine.snapshot()['runs']['root']['checkpoint'],
            fencing=prepared['request']['fencing'],cuts=[prepared['resumed_cut']],migration='succeeded')))
        original=ef.x.request
        with patch.object(ef,'base_history',return_value=(machine,prefix)),patch.object(ef.x,'request',side_effect=lambda m,op,**kw:copy.deepcopy(request) if op=='run.resume' else original(m,op,**kw)):
            auth=ef.Builder('run.resume','suspended',approval=approval,data=request['data'])
        execution.update(source_history=auth.source,history=auth.m.history())
        self.inputs=dict(execution=execution,handoff=handoff,source=source,run='root')
        self.m=v.Model(**self.inputs);self.a=auth;self.a.m=Proxy(self.m);self.gh=gh
        self.source=source;self.cfg=cfg;self.resource=resource;self.prepared=prepared
        BASES[key]=copy.deepcopy(self)
    def authorize(self):return self.a.authorize()
    def event(self):
        prepared=copy.deepcopy(self.prepared);cb=gt.ct.Builder();cb.records=prepared['database']['records'];cb.current=prepared['database']['current'];cb.request=prepared['request']
        recovery=cb.envelope();transition=self.a.transition();q=transition['execution']['request']
        for i,row in enumerate(transition['execution']['proofs']):
            if row['role'] in v.MANAGED:transition['execution']['proofs'][i]=v.proof(row['role'],q,prepared['continuation_cut'])
        transition['execution']['decision']['inputs']=[r['ref'] for r in transition['execution']['proofs']];ef.x.seal_decision(transition['execution'])
        return dict(kind='resume',transition=transition,recovery=recovery,cut=prepared['continuation_cut'])
    def ready(self):self.authorize();return self
    def restore(self):return v.Model(**self.inputs,history=self.m.history())
    def resource_change(self,op='revoke'):
        event=dict(kind='resource',envelope=gt.command(self.m._handoff._resource,op))
        return self.m.apply(dict(kind='handoff',event=event))
    def source_change(self):
        db=copy.deepcopy(self.source['database']);db['current']=[]
        return self.m.apply(dict(kind='source',database=db))

