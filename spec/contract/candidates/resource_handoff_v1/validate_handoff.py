#!/usr/bin/env python3
"""CT63 versioned CT33 producer and actual CT34 migration consumption."""
import copy
import sys
from pathlib import Path
import run as launcher
import pins
ROOT=Path(__file__).resolve().parent
for name,sha in pins.UPSTREAM.items():launcher.checked(ROOT.parent/name,sha)
b=launcher.load_checked('_ct63_recovery',ROOT.parent/'recovery_bridge_v1/validate_recovery_bridge.py',
                        pins.UPSTREAM['recovery_bridge_v1/validate_recovery_bridge.py'])
p,c,need=b.p,b.c,b.need
r=launcher.load_checked('_ct63_resource',ROOT.parent/'resource_lifecycle_v1/validate_resource_lifecycle.py',
                        pins.UPSTREAM['resource_lifecycle_v1/validate_resource_lifecycle.py'])
ERRORS=(p.Rejection,r.Rejection,b.Rejection)
PROFILE='ct63.resource-binding-successor-v1'
NO_GRANTS=dict(r.NO_GRANTS,**{k:v for k,v in p.NO_GRANTS.items() if k not in r.NO_GRANTS})


def bounded(value):
    c.common.json_value(value);need(len(c.common.canonical_json(value))<=65536,'handoff-size')


def fence(proof):return dict(lease=proof['lease'],generation=proof['generation'],token=proof['token'])


class _SchemaAdapter:
    """Only a declared binding cut is added; all old shapes remain closed."""
    def __init__(self,base):self.base=base
    def check(self,value,definition):
        original=copy.deepcopy(value)
        if definition=='envelope':original['request'].pop('binding',None)
        elif definition=='request':original.pop('binding',None)
        self.base.check(original,definition)


class _Native(r.Model):
    def _view(self):return {k:v for k,v in self.__dict__.items() if k not in ('schemas','_owner')}
    def _integrity(self):
        need(self._owner._native is self,'resource-owner-link');self._owner._integrity()
    def _binding(self):
        body=r.Model._binding(self)
        body['provider'],body['configuration']=self._selection['provider'],self._selection['configuration']
        body['binding_cut']=dict(self._selection,profile=self._owner.profile_digest)
        return body
    def _transition(self,envelope):
        self._selection=copy.deepcopy({k:envelope['request']['binding'][k] for k in ('provider','configuration')})
        r.Model._transition(self,envelope)
    def dispatch_guard(self,*args,**kwargs):need(False,'versioned-profile-requires-governed-consumer')
    def dispatch(self,*args,**kwargs):need(False,'versioned-profile-requires-governed-consumer')


class ResourceOwner:
    """One original CT33 prefix and one forward journal, never a second plan slot."""
    def __init__(self,config,bootstrap,target,history=(),_schemas=None):
        bounded(dict(config=config,bootstrap=bootstrap,target=target))
        need(type(bootstrap) in (list,tuple) and 0<len(bootstrap)<=8,'resource-bootstrap-limit')
        need(type(target) is dict and set(target)=={'provider','configuration'},'target-shape')
        for name,kind in (('provider','provider-binding'),('configuration','configuration')):
            p.Schemas().check(target[name],'ref');need(target[name]['kind']==kind,'target-kind')
        need(target['provider']!=config['provider'],'target-same-provider')
        base=r.Model(config,bootstrap,schemas=_schemas)
        base.check_use(base.proof())  # Original CT33 typed positive bootstrap.
        self._bootstrap=copy.deepcopy(dict(config=config,history=list(bootstrap),target=target))
        self._source=base.proof();self.profile_digest=c.digest(dict(profile=PROFILE,bootstrap=self._bootstrap,source=self._source))
        self._native=_Native.__new__(_Native);self._native.__dict__=copy.deepcopy(base.__dict__,{id(base.schemas):base.schemas})
        self._native.schemas=_SchemaAdapter(base.schemas);self._native._selection={k:copy.deepcopy(config[k]) for k in ('provider','configuration')}
        self._native._owner=self
        for ref in c.walk_refs(target):self._native._bind(ref)
        self._events=[]
        need(type(history) in (list,tuple) and len(history)<=16,'resource-event-limit')
        for e in history:
            before=len(self._events);self._execute(e);need(len(self._events)==before+1,'duplicate-resource-history')
    def _view(self):
        return dict(bootstrap=self._bootstrap,source=self._source,profile=self.profile_digest,
                    native=self._native._view(),events=self._events)
    def _integrity(self):
        need(self._native._owner is self,'resource-owner-link')
        expected=ResourceOwner(self._bootstrap['config'],self._bootstrap['history'],self._bootstrap['target'],
                               self._events,_schemas=self._native.schemas.base)
        need(r.d.same(self._view(),expected._view()),'resource-owned-state-integrity')
    def _execute(self,e):
        bounded(e);need(type(e) is dict and type(e.get('request')) is dict,'resource-envelope')
        self._native.schemas.check(e,'envelope')
        q=e['request']
        if q['idempotency'] in self._native._replays:
            # Native validation requires the exact saved envelope and Digest.
            # A historical receipt neither changes selection nor grants fresh use.
            return self._native._execute(copy.deepcopy(e))
        cut=q.get('binding')
        need(type(cut) is dict and set(cut)=={'profile','provider','configuration'} and cut['profile']==self.profile_digest,'binding-cut')
        pair={k:cut[k] for k in ('provider','configuration')};old=self._native._selection
        need(pair==old or (old['provider']==self._bootstrap['config']['provider']
             and pair==self._bootstrap['target'] and q['operation'] in ('renew','recover')),'binding-transition')
        before=len(self._native._history);result=self._native._execute(copy.deepcopy(e))
        if len(self._native._history)>before:
            need(len(self._events)<16 and len(self._native._history)<=24,'resource-event-limit');self._events.append(copy.deepcopy(e))
        return result
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit':raise r.SimulatedCrash(False)
        self.__dict__=staged.__dict__;self._native._owner=self
        if fail_at=='after_commit':raise r.SimulatedCrash(True)
        return copy.deepcopy(result)
    def preview(self,e):
        self._integrity();staged=copy.deepcopy(self);staged._execute(e);return staged.proof()
    def proof(self):self._integrity();return r.Model.proof(self._native)
    def check_use(self,proof):self._integrity();return r.Model.check_use(self._native,proof)
    def resolve(self,ref):self._integrity();return self._native.resolve(ref)
    def history(self):self._integrity();return copy.deepcopy(self._events)
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def material(self):
        self._integrity();n=self._native;current=r.Model.proof(n)
        relevant=n._effect_cut()
        return copy.deepcopy(dict(profile=self.profile_digest,origin=self._bootstrap['config'],
            source=self._source,source_lease=n._records[c.key(self._source['lease'])],
            current=current,decision=n._records[c.key(current['decision'])],
            lease=None if current['lease'] is None else n._records[c.key(current['lease'])],
            effects=[n._records[c.key(ref)] for ref in relevant],selection=n._selection,
            effect_clear=n._effect_clear()))


class Model:
    """Separate resource/provider commits; every fresh read consumes both owners."""
    def __init__(self,resource,config,history=()):
        need(type(resource) is dict and set(resource)=={'config','bootstrap','target'},'resource-input')
        self._bootstrap=copy.deepcopy(dict(resource=resource,config=config))
        self._resource=ResourceOwner(**resource);self._provider=p.Model(config)
        source=resource['config'];dc=config['dispatch']
        need(source['resource']==config['resource'] and source['subject']==dc['operation'],'resource-subject')
        need(source['payload_digest']==c.digest(dc['payload']),'payload-use')
        need(all(source[k]==dc[k] for k in ('scope','actor','capability','profile','provider','configuration','purpose')),'bounded-use')
        need(config['purpose']==dc['purpose'],'purpose-use')
        need(resource['target']==dict(provider=config['target_provider'],configuration=config['target_configuration']),'target-use')
        need(config['source_fence']==fence(self._resource._source),'source-fence')
        self._events=[]
        need(type(history) in (list,tuple) and len(history)<=32,'composition-event-limit')
        for e in history:
            before=len(self._events);self._execute(e);need(len(self._events)==before+1,'duplicate-composition-history')
    def _view(self):return dict(bootstrap=self._bootstrap,resource=self._resource._view(),provider=self._provider._view(),events=self._events)
    def _integrity(self):
        self._resource._integrity();self._provider._integrity()
        expected=Model(self._bootstrap['resource'],self._bootstrap['config'],self._events)
        need(r.d.same(self._view(),expected._view()),'composition-owned-state-integrity')
    def _lease(self,q,revision):
        material=self._resource.material();proof=material['current'];selection=material['selection'];cfg=self._provider.config
        selected=(selection==dict(provider=cfg['dispatch']['provider'],configuration=cfg['dispatch']['configuration']))
        expected=cfg['source_fence'] if selected else cfg['target_fence']
        positive=material['decision']['payload']['state'] in r.POSITIVE and material['effect_clear'] and fence(proof)==expected
        if q['action']=='begin_migration':positive=positive and selected
        if positive:self._resource.check_use(proof)
        row=c.record('convergence-guard',p.guard_id(self._provider.config_digest,'lease'),
            dict(role='lease',issuer=r.OWNER,config=self._provider.config_digest,
                 command=p.command_digest(self._provider.config_digest,q),allowed=positive,upstream=[],
                 generation=proof['generation'],token=proof['token'],available=None,backpressure=None),revision)
        return row
    def _handoff(self):
        resource=self._resource.material();current=resource['current'];cfg=self._provider.config
        need(resource['selection']==self._bootstrap['resource']['target'],'handoff-target-not-current')
        self._resource.check_use(current)
        need(fence(current)==cfg['target_fence'] and current['generation']>self._resource._source['generation']
             and current['token']!=self._resource._source['token'],'handoff-fence')
        # Actual native old proof must be stale at this sole current slot.
        need(current['decision']!=self._resource._source['decision'] and current['lease']!=self._resource._source['lease'],'source-not-retired')
        need(self._provider._migration_attempt is not None,'migration-missing')
        row=c.record('resource-handoff','ct63:'+c.digest([resource,self._provider.config_digest,self._provider._migration_attempt]),
                     dict(issuer=r.OWNER,config=self._provider.config_digest,attempt=self._provider._migration_attempt,
                          source_fence=cfg['source_fence'],target_fence=cfg['target_fence'],source_retired=True))
        return row,resource
    def handoff(self):self._integrity();return copy.deepcopy(self._handoff()[0])
    def lease_guard(self,q,revision):
        self._integrity();self._provider.schemas.check(q,'request')
        need(q['action'] in ('begin_migration','observe_migration','reconcile_migration'),'migration-only')
        self._provider.schemas.check(q['data'],q['action'])
        row=self._lease(q,revision);self._provider.schemas.check(row,'record');return row
    def _execute(self,event):
        need(type(event) is dict and set(event)=={'kind','envelope'} and event['kind'] in ('resource','provider'),'event-shape')
        bounded(event)
        if event['kind']=='resource':
            e=event['envelope'];self._resource._native.schemas.check(e,'envelope');q=e['request']
            target=dict(self._bootstrap['resource']['target'],profile=self._resource.profile_digest)
            if (q['idempotency'] not in self._resource._native._replays and q.get('binding')==target
                    and self._resource._native._selection!=self._bootstrap['resource']['target']):
                need(self._provider._migration_attempt is not None,'migration-before-binding-switch')
            before=len(self._resource._events);result=self._resource.apply(e);advanced=len(self._resource._events)>before
        else:
            e=copy.deepcopy(event['envelope']);self._provider.schemas.check(e,'envelope');q=e['request']
            need(q['action'] in ('begin_migration','observe_migration','reconcile_migration'),'migration-only')
            need(len(e['guards'])==5,'guard-closure')
            expected=self._lease(q,e['guards'][-1]['ref']['revision'])
            need(r.d.same(e['guards'][-1],expected),'lease-producer-binding')
            if q['action']=='reconcile_migration' and q['data']['outcome']=='succeeded':
                need(r.d.same(q['data']['handoff'],self._handoff()[0]),'handoff-producer-binding')
            before=len(self._provider._history);result=self._provider.apply(e);advanced=len(self._provider._history)>before
            need(len(self._provider._history)<=24,'provider-event-limit')
        if advanced:
            need(len(self._events)<32,'composition-event-limit');self._events.append(copy.deepcopy(event))
        return copy.deepcopy(dict(result,fixture_resource_applied=advanced and event['kind']=='resource',
            fixture_provider_applied=advanced and event['kind']=='provider',**NO_GRANTS))
    def apply(self,event,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        staged=copy.deepcopy(self);result=staged._execute(event)
        if fail_at=='before_commit':raise r.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise r.SimulatedCrash(True)
        return result
    def _fresh(self):
        row,material=self._handoff()
        native=self._provider.recovery_input(self._provider._migration)
        ref=native['binding']['handoff']
        need(self._provider.resolve(ref)==row['payload'] and ref==row['ref'],'current-handoff-cut')
        return material
    def route(self,presented):
        self._integrity()
        if self._provider._migration_attempt is None:
            current=self._resource.material();self._resource.check_use(current['current'])
            need(current['selection']=={k:self._bootstrap['resource']['config'][k] for k in ('provider','configuration')}
                 and fence(current['current'])==self._provider.config['source_fence'],'source-route-cut')
        else:self._fresh()
        before=self._resource.material();result=self._provider.route(presented)
        need(r.d.same(before,self._resource.material()),'resource-read-race');self._integrity();return result
    def recovery_input(self):
        self._integrity();material=self._fresh()
        result=copy.deepcopy(dict(self._provider.recovery_input(self._provider._migration),resource_source=material,**NO_GRANTS))
        need(r.d.same(material,self._fresh()),'resource-read-race');self._integrity();return result
    def prepare_recovery(self,database,request):
        self._integrity();before=self._fresh();result=b.prepare(self._provider,database,request)
        need(r.d.same(before,self._fresh()),'resource-read-race');self._integrity();return result
    def recover(self,envelope,cut):
        self._integrity();before=self._fresh();result=b.recover(self._provider,envelope,cut)
        need(r.d.same(before,self._fresh()),'resource-read-race');self._integrity();return result
    def history(self):self._integrity();return copy.deepcopy(self._events)
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())


if __name__=='__main__':
    import unittest
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_handoff.py')
    need(suite.countTestCases()>0,'fixtures-missing')
    result=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not result.wasSuccessful())
