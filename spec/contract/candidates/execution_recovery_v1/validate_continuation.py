#!/usr/bin/env python3
"""CT64 actual current recovery -> actual BP03 consumption -> native BP01 claim."""
import copy
import sys
from pathlib import Path
import run as launcher
import pins
ROOT=Path(__file__).resolve().parent
for name,sha in pins.UPSTREAM.items():launcher.checked(ROOT.parent/name,sha)
g=launcher.load_checked('_ct64_handoff',ROOT.parent/'resource_handoff_v1/validate_handoff.py',pins.UPSTREAM['resource_handoff_v1/validate_handoff.py'])
n=launcher.load_checked('_ct64_execution',ROOT.parent/'execution_authority_v1/validate_consumption.py',pins.UPSTREAM['execution_authority_v1/validate_consumption.py'])
c,e,need=g.c,n.e,g.need
ERRORS=tuple(dict.fromkeys((*g.ERRORS,n.Rejection,e.Rejection,c.Rejection)))
PROFILE='ct64.fixed-checkpoint-continuation-v1'
FIELDS={'context','history','workspace','effects','plan','step','provider_checkpoint'}
MANAGED={'source_cuts','fencing','migration'}
NO_GRANTS=dict(g.NO_GRANTS,**{k:v for k,v in n.NO_GRANTS.items() if k not in g.NO_GRANTS})


def checked_source(source):
    need(type(source) is dict and set(source)==FIELDS|{'database'},'source-shape')
    g.b.bounded(source);db=c.Database(source['database'],c.Schemas())
    need(not any(r['ref']['kind'] in ('execution','checkpoint','migration','predicate') for r in db.data['records']),'source-derived-fact')
    need(source['context'] is not None,'source-context-required');c.context(db,source['context'])
    for field,kind in [('context','context'),('history','cut'),('workspace','workspace'),('effects','effects')]:
        if source[field] is not None:db.resolve(source[field],kind,current=True)
    need(source['effects'] is not None,'effects-required')
    for field,kind in [('plan','plan-watermark'),('step','step-watermark'),('provider_checkpoint','provider-observation')]:
        if source[field] is not None:c.Schemas().check(source[field],'ref');need(source[field]['kind']==kind,'source-field-kind')
    return db


def anchor(resource,scope,actor,purpose,source):
    """Pre-checkpoint commitment; excludes future derived facts/config associations."""
    checked_source(source);owner=g.ResourceOwner(**resource);cfg=resource['config']
    need((cfg['scope'],cfg['actor'],cfg['purpose'])==(scope,actor,purpose),'source-use')
    use={k:copy.deepcopy(cfg[k]) for k in ('resource','subject','scope','actor','capability','profile','provider','configuration','purpose','payload_digest')}
    body=dict(profile=PROFILE,source=source,use=use,resource_bootstrap=resource,source_fence=g.fence(owner.proof()))
    return c.record('cut','ct64.source:'+c.digest(body),body)


def project(execution,resource,config,source,run):
    """Typed projection of real native immutable facts; no independent execution labels."""
    db=checked_source(source);state=execution._machine.snapshot();fact=state['runs'].get(run)
    need(fact is not None and fact['phase']=='suspended','native-not-suspended')
    need(fact['ownership'] is not None,'native-owner-required')
    cp=state['checkpoints'].get(fact['checkpoint']['id']);need(cp is not None and cp['ref']==fact['checkpoint'],'native-checkpoint')
    need(cp['ref']['id'] not in state['checkpoint_uses'],'native-checkpoint-consumed')
    current=state['current']['run:'+run]
    suspended=next(r for r in state['history'] if r['ref']==current)
    original=next(r for r in state['history'] if r['ref']==cp['payload']['run'])
    need(original['payload']['fact']['phase']=='suspending' and suspended['payload']['predecessor']==original['ref'],'native-predecessor')
    commitment=anchor(resource,execution._scope,execution._actor,config['purpose'],source)
    need(cp['payload']['cuts']==fact['cuts']==original['payload']['fact']['cuts']==[commitment['ref']],'native-source-anchor')
    need(cp['payload']['wait']==fact['wait'] and cp['payload']['ownership']==fact['ownership'],'native-checkpoint-state')
    mapped=g.b.bindings(config);lineage,actor=g.b.identities(config)
    need(config['dispatch']['scope']==execution._scope and config['dispatch']['actor']==execution._actor,'execution-scope-actor')
    need(fact['lineage']==[c.digest(execution._scope[k]) for k in ('business_application','client_application','tenant','principal')],'execution-lineage')
    need(fact['criteria']['purpose']==config['purpose'],'execution-purpose')
    need(cp['payload']['fencing']==fact['fencing']==original['payload']['fact']['fencing']==mapped['source_fence']['fencing'],'native-source-fence')
    for field in ('context','history','workspace'):
        if source[field] is not None:need(db.resolve(source[field],current=True)['lineage']==lineage,'source-lineage')
    envelopes=list(execution_input_history(execution))
    confirms=[q for q in envelopes if q['request']['idempotency']==suspended['payload']['idempotency']]
    need(len(confirms)==1 and confirms[0]['request']['operation']=='run.confirm-suspend','native-confirm-source')
    wo=[r for r in confirms[0]['request']['expected'] if r['kind']=='workorder' and r['id']==fact['workorder']]
    need(len(wo)==1,'native-workorder-comparison')
    wo_row=next(r for r in state['history'] if r['ref']==wo[0])
    material=dict(profile=PROFILE,workorder=wo_row,original=original,suspended=suspended,checkpoint=cp,anchor=commitment)
    identity='ct64.execution:'+c.digest(material)
    workorder=g.b.reference('workorder',dict(profile=PROFILE,native=wo_row))
    body=dict(lineage=lineage,workorder=workorder,phase='suspending',outcome=None,ownership=fact['ownership'],predecessor=None,
              **{k:source[k] for k in ('context','history','workspace')},lease=mapped['source_fence']['lease'],
              fencing=mapped['source_fence']['fencing'],checkpoint=None)
    before=c.record('execution',identity,body,original['ref']['revision'])
    checkpoint=c.record('checkpoint','ct64.checkpoint:'+c.digest(material),dict(lineage=lineage,source=before['ref'],
        **{k:source[k] for k in FIELDS},provider=mapped['source_provider'],old_lease=body['lease'],old_fencing=body['fencing']))
    after=c.record('execution',identity,dict(body,phase='suspended',predecessor=before['ref'],checkpoint=checkpoint['ref']),current['revision'])
    database=copy.deepcopy(source['database']);database['records'].extend([before,checkpoint,after]);database['current'].extend([checkpoint['ref'],after['ref']])
    request=dict(operation='recover',actor=actor,purpose=config['purpose'],checkpoint=checkpoint['ref'],suspended=after['ref'],
        **{k:source[k] for k in ('context','history','workspace')},ownership=str(int(fact['ownership'])+1),
        **mapped['target_fence'],provider=mapped['target_provider'],migration_required=True,migration=None)
    c.Schemas().check(request,'recover');c.Database(database,c.Schemas()).bind(request)
    return copy.deepcopy(dict(database=database,request=request,association=material))


def execution_input_history(execution):
    yield from execution._ct64_prefix
    for event in execution.history():
        if event['kind']=='transition':yield event['execution']


def proof(role,request,cut):
    body=dict(role=role,issuer=e.ISSUERS[role],request_digest=e.digest(request),current=True,status='satisfied')
    return dict(ref=e.ref('predicate','ct64:'+c.digest([role,cut,body['request_digest']]),'1',body),**body)


def resumed_cut(cut):
    return c.record('cut','ct64.resumed:'+c.digest(cut),dict(profile=PROFILE,recovery=cut))['ref']


class Model:
    def __init__(self,execution,handoff,source,run,history=()):
        need(type(execution) is dict and set(execution)=={'execution_history','scope','actor','source_history','history'},'execution-input')
        need(type(handoff) is dict and set(handoff)=={'resource','config','history'},'handoff-input')
        e.common.identity_parts(['ct64','run',run]);need(type(run) is str and 0<len(run)<=256,'run-id')
        self._inputs=copy.deepcopy(dict(execution=execution,handoff=handoff,source=source,run=run))
        self._execution=n.Model(**execution);self._execution._ct64_prefix=copy.deepcopy(execution['execution_history'])
        self._handoff=g.Model(**handoff);self._source=copy.deepcopy(source);self._source_failed=False;self._recovery_failed=False
        initial=project(self._execution,handoff['resource'],handoff['config'],source,run)
        self._association=initial['association'];self._resumes={};self._audits={};self._events=[];self._bindings={};self._bytes=0
        e.Machine._bind_references(self._inputs,self._bindings)
        need(type(history) in (list,tuple) and len(history)<=24,'composite-history-limit')
        for event in history:
            before=len(self._events);self._execute(event);need(len(self._events)==before+1,'duplicate-history')
    def _view(self):
        x=self._execution;m=x._machine
        return dict(inputs=self._inputs,execution=x.snapshot(),execution_history=x.history(),execution_bytes=x._bytes,
                    native_dispositions=m._dispositions,native_decisions=m._decision_bindings,native_audits=m._audits,
                    prefix=x._ct64_prefix,handoff=self._handoff._view(),source=self._source,source_failed=self._source_failed,recovery_failed=self._recovery_failed,
                    association=self._association,resumes=self._resumes,audits=self._audits,events=self._events,bindings=self._bindings,bytes=self._bytes)
    def _integrity(self):
        need(self._execution._authority._auth.owner is self._execution._authority,'execution-owner-link')
        need(type(self._handoff) is g.Model and self._handoff._resource._native._owner is self._handoff._resource,'handoff-owner-link')
        expected=Model(**self._inputs,history=self._events)
        need(g.r.d.same(self._view(),expected._view()),'continuation-owned-integrity')
    def _prepare(self):
        need(not self._source_failed and not self._recovery_failed,'source-cut-invalidated')
        native=project(self._execution,self._inputs['handoff']['resource'],self._inputs['handoff']['config'],self._source,self._inputs['run'])
        need(native['association']==self._association,'native-checkpoint-drift')
        prepared=self._handoff.prepare_recovery(native['database'],native['request'])
        cut=dict(profile=PROFILE,checkpoint=self._association['checkpoint']['ref'],suspended=self._association['suspended']['ref'],
                 execution_digest=c.digest(self._execution._machine.snapshot()),source=self._association['anchor']['ref'],
                 recovery=prepared['cut'],resource_digest=c.digest(self._handoff.recovery_input()['resource_source']))
        return dict(prepared,continuation_cut=cut,continuation_source=native['association'],resumed_cut=resumed_cut(cut))
    def prepare(self):self._integrity();return copy.deepcopy(self._prepare())
    def _observe_recovery(self,envelope):
        db=c.Database(envelope['database'],c.Schemas());q=envelope['request'];db.bind(envelope);deps=db.closure(q)
        refs=envelope['proofs'];roles=c.roles(q)
        need(len(refs)==len(roles) and len({c.slot(r) for r in refs})==len(refs),'recovery-predicate-closure')
        prior=[]
        for ref,(role,issuer) in zip(refs,roles):
            body=db.resolve(ref,'predicate',current=True)
            need((body['role'],body['issuer'],body['request_digest'],body['inputs_digest'],body['upstream'])
                 ==(role,issuer,c.digest(q),c.digest(deps),prior),'recovery-predicate-source')
            matches=[r for r in db.data['current'] if r['kind']=='predicate' and
                     (db.resolve(r)['role'],db.resolve(r)['issuer'],db.resolve(r)['request_digest'])==(role,issuer,c.digest(q))]
            if body['outcome']!='permit' or matches!=[ref]:self._recovery_failed=True
            need(not self._recovery_failed,'current-recovery-negative-or-conflict');prior.append(ref)
    def _disposition(self,identity):
        return self._resumes.get(identity) or self._execution._dispositions.get(identity)
    def _historical_transition(self,transition):
        q=transition['execution']['request'];prior=self._disposition(q['idempotency'])
        if prior is None:return None
        need(prior['payload']==e.digest(q),'idempotency-conflict')
        return dict(copy.deepcopy(prior['result']),fixture_execution_applied=False,continuation_claimed=False,historical_replay=True)
    def _audit(self,event):
        need(set(event)=={'kind','id','application'} and event['kind']=='audit','audit-event-shape')
        need(all(type(event[k]) is str and 0<len(event[k])<=256 for k in ('id','application')),'audit-identity')
        e.common.identity_parts(['ct64.audit',event['id'],event['application']])
        source=self._disposition(event['application'])
        need(source is not None and source['result']['path']=='B','audit-without-denial')
        row=dict(application=event['application'],decision=source['decision'],payload=source['payload'])
        prior=self._audits.get(event['id']) or self._execution._audits.get(event['id']) or self._execution._machine._audits.get(event['id'])
        need(prior is None or {k:v for k,v in prior.items() if k!='order'}==row,'audit-conflict')
        if prior is None:self._audits[event['id']]=dict(row,order=str(len(self._events)+1))
        return dict(NO_GRANTS,audit=copy.deepcopy(prior if prior is not None else self._audits[event['id']]),historical_replay=prior is not None)
    def _resume(self,event):
        need(set(event)=={'kind','transition','recovery','cut'},'resume-event-shape');t=event['transition']
        need(type(t) is dict and set(t)=={'kind','execution','database','decision','command','now'} and t['kind']=='transition','resume-transition')
        envelope=t['execution'];self._execution._machine.schemas.check(envelope);q=envelope['request']
        need(q['operation']=='run.resume','resume-only');identity=q['idempotency'];payload=e.digest(q)
        decision=envelope['decision'];body={k:v for k,v in decision.items() if k!='ref'}
        need(decision['ref']['kind']=='decision' and decision['ref']['digest']==e.digest(body),'decision-digest')
        need(decision['request_digest']==payload,'decision-request')
        need(q['run']==self._inputs['run'] and q['workorder']==self._association['suspended']['payload']['fact']['workorder'],'resume-target')
        pending=c.Database(self._inputs['source']['database'],c.Schemas()).resolve(self._inputs['source']['effects'],'effects')['pending']
        try:
            prepared=self._prepare();cut=prepared['continuation_cut'];need(event['cut']==cut,'stale-continuation-cut')
            recovery=event['recovery'];c.Schemas().check(recovery)
            rows=[r for r in recovery['database']['records'] if r['ref']['kind']!='predicate']
            current=[r for r in recovery['database']['current'] if r['kind']!='predicate']
            need(rows==prepared['database']['records'] and current==prepared['database']['current'] and recovery['request']==prepared['request'],'recovery-source-substitution')
            self._observe_recovery(recovery)
            checked=self._handoff.recover(recovery,cut['recovery'])
            need(q['data']==dict(checkpoint=cut['checkpoint'],fencing=recovery['request']['fencing'],cuts=[resumed_cut(cut)],migration='succeeded'),'resume-recovery-binding')
            for row in envelope['proofs']:
                if row['role'] in MANAGED:need(row==proof(row['role'],q,cut),'recovery-proof-binding')
            before=self._handoff.recovery_input();candidate=n.clone(self._execution);result=candidate.apply(t)
            need(g.r.d.same(before,self._handoff.recovery_input()),'handoff-application-race')
            self._execution=candidate
            result=dict(result,pending_effects=checked['pending_effects'],continuation_claimed=result['path']=='A',
                        resend_authorized=False,usage_inferred=False,terminal_inferred=False)
        except ERRORS as error:
            result=dict(NO_GRANTS,path='B',disposition='unresolved',code='recovery:'+str(error),successors=[],
                        continuation_claimed=False,pending_effects=pending,resend_authorized=False,usage_inferred=False,terminal_inferred=False)
        self._resumes[identity]=dict(payload=payload,decision=decision['ref'],result=copy.deepcopy(result));return result
    def _execute(self,event):
        need(type(event) is dict and event.get('kind') in ('execution','handoff','source','resume','audit'),'event-kind')
        size=len(e.common.canonical_json(dict(kind=event['kind'])))
        if event['kind']=='resume':
            need(set(event)=={'kind','transition','recovery','cut'},'resume-event-shape')
            g.b.bounded(event['cut']);c.Schemas().check(event['recovery'])
            size+=len(c.common.canonical_json(event['cut']))+len(c.common.canonical_json(event['recovery']))
            t=event['transition'];need(type(t) is dict and set(t)=={'kind','execution','database','decision','command','now'} and t['kind']=='transition','resume-transition')
            self._execution._machine.schemas.check(t['execution']);size+=len(e.common.canonical_json(t['execution']))
            if t['database'] is not None:size+=n.p.bounded(t['database'],'database')
            for k in ('decision','command','now'):size+=len(e.common.canonical_json(t[k]))
        elif event['kind']=='handoff':g.b.bounded(event);size+=len(e.common.canonical_json(event))
        elif event['kind']=='execution':
            need(set(event)=={'kind','event'},'owner-event-shape')
            inner=event.get('event');need(type(inner) is dict,'execution-event')
            if inner.get('kind')=='authority':
                need(set(inner)=={'kind','owner','event'},'authority-event-shape')
                size+=(n.a.bounded if inner.get('owner')=='authorization' else n.p.bounded)(inner['event'],'envelope')
            elif inner.get('kind')=='transition':
                need(set(inner)=={'kind','execution','database','decision','command','now'},'transition-event-shape')
                self._execution._machine.schemas.check(inner['execution']);size+=len(e.common.canonical_json(inner['execution']))
                if inner['database'] is not None:size+=n.p.bounded(inner['database'],'database')
                for k in ('decision','command','now'):size+=len(e.common.canonical_json(inner[k]))
            else:need(inner.get('kind')=='audit','execution-event-kind');size+=len(e.common.canonical_json(inner))
        else:size+=len(e.common.canonical_json(event))
        # Both routes share the native WorkOrder idempotency namespace. An
        # immutable receipt precedes fresh proof/ref binding and grants no new A.
        transition=event['transition'] if event['kind']=='resume' else (event['event'] if event['kind']=='execution' and event['event'].get('kind')=='transition' else None)
        if transition is not None:
            historical=self._historical_transition(transition)
            if historical is not None:return historical
        bindings=copy.deepcopy(self._bindings);e.Machine._bind_references(event,bindings)
        historical=False
        if event['kind'] in ('execution','handoff'):
            need(set(event)=={'kind','event'},'owner-event-shape')
            if event['kind']=='handoff':result=self._handoff.apply(event['event']);historical=not(result['fixture_resource_applied'] or result['fixture_provider_applied'])
            else:
                inner=event['event'];need(inner.get('kind')!='transition' or inner['execution']['request']['operation']!='run.resume','resume-requires-current-seam')
                result=self._audit(inner) if inner.get('kind')=='audit' else self._execution.apply(inner)
                historical=result.get('historical_replay',False)
        elif event['kind']=='source':
            need(set(event)=={'kind','database'},'source-event-shape');c.Database(event['database'],c.Schemas())
            old={c.key(r['ref']):r for r in self._source['database']['records']};new={c.key(r['ref']):r for r in event['database']['records']}
            need(all(new.get(k)==row for k,row in old.items()),'source-observation-forgotten')
            self._source_failed=self._source_failed or event['database']!=self._inputs['source']['database']
            self._source['database']=copy.deepcopy(event['database']);result=dict(NO_GRANTS,source_observed=True)
        elif event['kind']=='resume':result=self._resume(event);historical=result.get('historical_replay',False)
        else:
            result=self._audit(event);historical=result['historical_replay']
        if not historical:
            need(len(self._events)<24 and self._bytes+size<=4*1024*1024,'composite-history-limit')
            self._events.append(copy.deepcopy(event));self._bindings=bindings;self._bytes+=size
        return copy.deepcopy(result)
    def apply(self,event,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();before=copy.deepcopy(self._view())
        staged=copy.deepcopy(self);result=staged._execute(event)
        need(g.r.d.same(before,self._view()),'owner-application-race')
        if fail_at=='before_commit':raise g.r.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise g.r.SimulatedCrash(True)
        return result
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def history(self):self._integrity();return copy.deepcopy(self._events)


if __name__=='__main__':
    import unittest
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_continuation.py');need(suite.countTestCases()>0,'fixtures-missing')
    result=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not result.wasSuccessful())
