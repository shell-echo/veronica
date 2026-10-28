#!/usr/bin/env python3
"""CT66 finite semantic provenance -> independent usage -> native application."""
import copy
import sys
from pathlib import Path
import run as launcher
import pins

ROOT=Path(__file__).resolve().parent
g=launcher.load_checked('_ct66_completion',ROOT.parent/'capability_completion_v1/validate_capability_completion.py',pins.UPSTREAM['capability_completion_v1/validate_capability_completion.py'])
a=launcher.load_checked('_ct66_accounting',ROOT.parent/'accounting_application_v1/validate_accounting_application.py',pins.UPSTREAM['accounting_application_v1/validate_accounting_application.py'])
u,c,need=a.u,a.c,a.need
g.check_source();g.t.check_source();u.check_source();a.check_source()
ERRORS=tuple(dict.fromkeys((g.Rejection,g.t.Rejection,g.a.Rejection,g.t.provider.Rejection,a.Rejection,u.Rejection,c.Rejection)))
PROFILE='ct66.semantic-usage-v1'
NO_GRANTS=dict(g.NO_GRANTS,**{k:v for k,v in a.NO_GRANTS.items() if k not in g.NO_GRANTS},fixture_semantic_recorded=False,fixture_usage_recorded=False,fixture_entry_applied=False,historical_replay=False)


def alias(kind,body):
    material=dict(profile=PROFILE,source=body)
    return c.record(kind,'ct66:'+kind+':'+c.digest(material),material)


def source_reference(body):
    return alias('source-cut',dict(surface=body['surface'],semantics=body['semantics'],sources=body['sources'],source_cut=g.source_cut(body['sources'])))['ref']


def identity(projection,source_base):
    p=projection['payload']
    return dict(accounting=alias('accounting-operation',dict(projection=projection,source_base=source_base))['ref'],
                authorization=alias('operation-authorization',dict(authorization=p['authorization'],subject=p['subject'],scope=p['scope'],actor=p['actor']))['ref'],
                invocation=alias('capability-invocation',{k:p[k] for k in ('subject','workorder','run','actor','scope','purpose','attempt','provider','source_cut')})['ref'])


def provenance(association):return alias('protected-provenance',dict(association=association))['ref']


class Model:
    def __init__(self,semantic,accounting,history=()):
        need(type(semantic) is dict and set(semantic)=={'config','history'} and semantic['history']==[],'semantic-bootstrap')
        need(type(accounting) is dict and set(accounting)=={'source_history','authorization_history','history'},'accounting-bootstrap')
        need(type(accounting['history']) is list and len(accounting['history'])==1,'projection-only-bootstrap')
        self._inputs=copy.deepcopy(dict(semantic=semantic,accounting=accounting))
        self._semantic=g.Model(**semantic);self._usage=u.Model(**accounting);self._application=None
        need(accounting['history'][0]['request']['operation']=='project','projection-only-bootstrap')
        need(len(self._usage._projections)==1 and not self._usage._decisions and not self._usage._entries,'projection-only-bootstrap')
        ref=next(iter(self._usage._projections.values()));self._projection=copy.deepcopy(self._usage._records[c.key(ref)])
        p=self._projection['payload'];cfg=self._semantic.config
        need(all(cfg[k]==p[k] for k in ('actor','scope','purpose')),'semantic-accounting-context')
        self._identity=identity(self._projection,self._usage._base)
        self._fixed_operation=None;self._measurement=None;self._associations={};self._events=[];self._replays={};self._bytes=0;self._now=self._usage._now
        self._provenance(self._inputs)
        need(type(history) in (list,tuple) and len(history)<=24,'history-limit')
        for entry in history:
            need(type(entry) is dict and set(entry)=={'event','response'} and entry['response'] in ('received','lost'),'history-entry')
            before=len(self._events);self._execute(entry['event'],entry['response']=='lost');need(len(self._events)==before+1,'duplicate-history')

    def _owner(self):return self._usage if self._application is None else self._application._owner
    def _view(self):
        return dict(inputs=self._inputs,semantic=self._semantic._view(),usage=a.state(self._usage),application=a.state(self._application),
                    projection=self._projection,identity=self._identity,fixed_operation=self._fixed_operation,measurement=self._measurement,associations=self._associations,
                    events=self._events,replays=self._replays,bytes=self._bytes,now=self._now)

    def _integrity(self):
        need(type(self._semantic) is g.Model and (type(self._usage) is u.Model if self._application is None else self._usage is None and type(self._application) is a.Model),'owned-model-type')
        expected=Model(**self._inputs,history=self._events)
        need(a.same(a.state(self._view()),a.state(expected._view())),'owned-composition-integrity')

    def _check_body(self,body):
        p=self._projection['payload']
        need(all(body[k]==v for k,v in self._identity.items()),'semantic-operation-association')
        need(body['scope']==p['scope'] and all(body['surface'][k]==p['capability'][k] for k in ('port','profile')),'semantic-surface-scope')
        need(p['source_cut']==source_reference(body),'semantic-source-cut')

    def _association(self):
        m=self._semantic
        need(m._operation is not None and m._operation==m._revision==self._fixed_operation and m._completion is not None,'fixed-current-operation')
        need(m._history and m._history[-1]['request']['action']=='consume','current-semantic-consumption')
        command=m._resolve(m._head);ref=command['decision'];result=m._resolve(ref,'capability-completion-consumption')
        need(result['operation']==m._operation and result['completion']==m._completion,'current-semantic-completion')
        body=m._resolve(m._operation);self._check_body(body)
        completion=m._resolve(m._completion,'capability-completion-decision')
        if body['mode']=='transformation':
            need(m._transformation_history,'transformation-proof')
            revision=body['transformation'];tm=g.t.Model(m._transformation_history,g.UPSTREAM)
            need(tm.resolve(revision,'transformation-revision')['intent']['provider']==self._projection['payload']['provider']['binding'],'transformation-provider')
            need(completion['transformation_completion']==tm._decisions.get(c.key(revision)),'transformation-completion-current')
        return alias('semantic-usage-association',dict(semantic_config=m.config_digest,operation=m._operation,completion=m._completion,
            consumption=ref,consumption_outcome=result['outcome'],transformation_completion=completion['transformation_completion'],
            semantic_cut=g.t.fingerprint(m._history),projection=self._projection,identity=self._identity))

    def association(self):self._integrity();return copy.deepcopy(self._association())
    def _usage_cut(self):return g.t.fingerprint(dict(base=self._owner()._base,history=self._owner()._history))
    def usage_cut(self):self._integrity();return self._usage_cut()

    def _provenance(self,envelope,extra=None):
        known={k:row['ref'] for k,row in self._associations.items()}
        if extra is not None:known[c.key(extra['ref'])]=extra['ref']
        for ref in c.walk_refs(envelope):
            if ref['kind']=='semantic-usage-association':need(known.get(c.key(ref))==ref,'unqualified-semantic-provenance')
            if ref['kind']=='protected-provenance' and ref['id'].startswith('ct66:protected-provenance:'):
                need(ref in [provenance(row) for row in self._associations.values()]+([provenance(extra)] if extra is not None else []),'unqualified-semantic-provenance')

    def application_command(self,identity,owner_envelope):
        self._integrity();need(self._application is not None,'handoff-required')
        return self._application.command(identity,owner_envelope)

    def _size(self,event):
        need(type(event) is dict and event.get('kind') in ('semantic','usage','handoff','application','recover'),'event-kind')
        kind=event['kind'];fields={'kind','idempotency'}|({'envelope'} if kind in ('semantic','usage','application') else {'expected'} if kind=='handoff' else {'command'})
        need(set(event)==fields,'event-shape');c.common.identity_parts(['ct66.command','id',event['idempotency']])
        if kind=='semantic':
            self._semantic.schemas.check(event['envelope'],'envelope');q=event['envelope']['request'];self._semantic.schemas.check(q['data'],q['action'])
            size=g.envelope_size(event['envelope']);need(size<=8*1024*1024,'semantic-event-limit');return size+len(event['idempotency'])
        if kind=='usage':return u.bounded(event['envelope'],'envelope')+len(event['idempotency'])
        return len(a.composite_bytes(event))

    def _execute(self,event,lost=False):
        size=self._size(event);key=event['idempotency'];payload=g.t.fingerprint(event);old=self._replays.get(key)
        if old is not None:
            need(old['payload']==payload,'idempotency-conflict')
            return dict(copy.deepcopy(old['result']),fixture_semantic_recorded=False,fixture_usage_recorded=False,fixture_entry_applied=False,historical_replay=True)
        need(len(self._events)<24 and self._bytes+size<=32*1024*1024,'history-limit');kind=event['kind']
        flags=dict(fixture_semantic_recorded=False,fixture_usage_recorded=False,fixture_entry_applied=False)
        if kind=='semantic':
            e=event['envelope'];q=e['request'];need(q['now']>=self._now,'time-rollback')
            if q['action']=='revise':self._check_body(q['data']['operation']['payload'])
            before=len(self._semantic._history);result=self._semantic.apply(e)
            if self._fixed_operation is None:self._fixed_operation=copy.deepcopy(self._semantic._revision)
            flags['fixture_semantic_recorded']=len(self._semantic._history)>before;self._now=max(self._now,self._semantic._now)
        elif kind=='usage':
            need(self._application is None,'accounting-cut-sealed');e=event['envelope'];self._usage.schemas.check(e);q=e['request']
            need(q['operation'] in ('register','recognize'),'usage-consumer-operation');need(q['now']>=self._now,'time-rollback')
            association=self._association();self._provenance(e,association)
            need(q['projection']==self._projection['ref'],'usage-projection')
            if q['operation']=='register':
                db=c.Database(e['database'],self._usage.schemas);source=db.resolve(q['evidence'])
                need(provenance(association) in source['provenance'] and source['source_cut']==self._projection['payload']['source_cut'],'source-semantic-association')
            measurement={k:(source if q['operation']=='register' else q)[k] for k in ('dimension','unit','occurrence')}
            need(self._measurement is None or measurement==self._measurement,'fixed-measurement-profile')
            before=len(self._usage._history);result=self._usage.apply(e)
            self._measurement=copy.deepcopy(measurement)
            self._associations[c.key(association['ref'])]=copy.deepcopy(association)
            flags['fixture_usage_recorded']=len(self._usage._history)>before;self._now=max(self._now,self._usage._now)
        elif kind=='handoff':
            need(self._application is None and event['expected']==self._usage_cut(),'handoff-cut')
            need(self._usage._decisions,'recognition-required')
            cfg=dict(family='usage',source_history=self._inputs['accounting']['source_history'],authorization_history=self._inputs['accounting']['authorization_history'],
                     usage_history=[],adjustment_history=[],budget_history=[],owner_history=self._usage.history())
            self._application=a.Model(cfg);need(a.same(a.state(self._usage),a.state(self._application._owner)),'handoff-owner-equivalence')
            self._usage=None;result=dict(handoff=self._application.config_digest)
        elif kind=='application':
            need(self._application is not None,'handoff-required');e=event['envelope'];self._application._decode(e)
            need(e['idempotency']==key,'application-identity');self._provenance(e)
            need(e['owner_envelope']['request']['now']>=self._now,'time-rollback');before=len(self._application._applied)
            try:result=self._application.apply(e,fail_at='after_commit' if lost else None)
            except a.SimulatedCrash as error:
                need(error.committed and lost,'unexpected-crash');result=self._application.knowledge(key)
            flags['fixture_entry_applied']=not lost and len(self._application._applied)>before
            self._now=max(self._now,self._application._owner._now)
        else:
            need(self._application is not None,'handoff-required');c.common.identity_parts(['ct66.recovery','command',event['command']])
            result=self._application.reconcile(event['command'])
        result=dict(result,**NO_GRANTS);result.update(flags)
        self._events.append(dict(event=copy.deepcopy(event),response='lost' if lost else 'received'));self._bytes+=size
        self._replays[key]=dict(payload=payload,result=copy.deepcopy(result));return copy.deepcopy(result)

    def apply(self,event,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();before=copy.deepcopy(a.state(self._view()));staged=copy.deepcopy(self)
        result=staged._execute(event,lost=fail_at=='after_commit')
        need(a.same(before,a.state(self._view())),'owner-application-race')
        if fail_at=='before_commit':raise a.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise a.SimulatedCrash(True)
        return result

    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def history(self):self._integrity();return copy.deepcopy(self._events)
    def knowledge(self,identity):self._integrity();need(self._application is not None,'handoff-required');return self._application.knowledge(identity)


if __name__=='__main__':
    import unittest
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_consumption.py');need(suite.countTestCases()>0,'fixtures-missing')
    result=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite);sys.exit(not result.wasSuccessful())
