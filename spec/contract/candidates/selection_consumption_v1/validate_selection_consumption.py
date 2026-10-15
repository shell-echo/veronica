#!/usr/bin/env python3
"""CT65 explicit current selection -> BP01 Context -> BP04 attempt metadata."""
import copy
import sys
from pathlib import Path
import run as launcher
import pins

ROOT=Path(__file__).resolve().parent
for name,sha in pins.UPSTREAM.items():launcher.checked(ROOT.parent/name,sha)
s=launcher.load_checked('_ct65_selection',ROOT.parent/'offering_selection_v1/validate_offering_selection.py',pins.UPSTREAM['offering_selection_v1/validate_offering_selection.py'])
d=launcher.load_checked('_ct65_dispatch',ROOT.parent/'dispatch_v1/validate_dispatch.py',pins.UPSTREAM['dispatch_v1/validate_dispatch.py'])
c,p,need=d.c,s.p,s.need
CS,SS,DS=c.Schemas(),s.Schemas(),d.Schemas()
ERRORS=tuple(dict.fromkeys((s.Rejection,p.Rejection,d.Rejection,c.Rejection)))
PROFILE='ct65.model-context-dispatch-v1'
NO_GRANTS=dict(s.NO_GRANTS,**{k:v for k,v in d.NO_GRANTS.items() if k not in s.NO_GRANTS},fixture_context_applied=False,fixture_attempt_applied=False,historical_replay=False)


def alias(kind,body):
    material=dict(profile=PROFILE,source=body)
    return c.record(kind,'ct65:'+kind+':'+c.digest(material),material)['ref']


def event_cut(e):
    return c.digest([c.digest(e['request']),[c.digest(x) for x in e['guards']],s.proof_cut(e)])


def owner_cut(m):
    return c.digest([m.config_digest,[event_cut(e) for e in m._history]])


def unit(ref):return 'ct65.capacity:'+c.digest(ref)


def bind(value,bindings):
    for ref in c.walk_refs(value):
        # CT42/CT40 have distinct, natively checked candidate-local owner aliases.
        # They are never resolved as one shared authority by this composition.
        if ref['kind']=='input-authority':continue
        key=c.key(ref);need(key not in bindings or bindings[key]==ref['digest'],'reference-rebind');bindings[key]=ref['digest']


def target_predicate(request,dependencies,prior,qualification):
    body=dict(role='target-selection',issuer='BP02',request_digest=c.digest(request),inputs_digest=c.digest(dependencies),upstream=prior,outcome='permit')
    return c.record('predicate','ct65.target-selection:'+c.digest([qualification,body]),body)


class Model:
    def __init__(self,selection,offerings,providers,source,operation,payload,history=()):
        for value in (selection,offerings):need(type(value) is dict and set(value)=={'config','history'},'owner-input')
        need(type(providers) is list and len(providers)==2 and all(type(x) is dict and set(x)=={'config','history'} for x in providers),'provider-registry')
        c.common.json_value(payload);need(type(payload) is dict,'semantic-payload')
        SS.check(operation,'ref');need(operation['kind']=='provider-operation','semantic-operation')
        self._inputs=copy.deepcopy(dict(selection=selection,offerings=offerings,providers=providers,source=source,operation=operation,payload=payload))
        self._selection=s.Model(**selection,schemas=SS);self._offering=s.Model(**offerings,schemas=SS)
        need(self._selection.config['domain']=='selection' and self._offering.config['domain']=='offering','owner-domain')
        self._selection._context(self._offering.config)
        need(all(e['request']['action']=='policy' for e in selection['history']),'selection-requires-guarded-entry')
        self._providers=[p.Model(**x,schemas=s.PROVIDER_SCHEMAS) for x in providers]
        for m in self._providers:self._selection._context(m.config)
        need(len({m.config_digest for m in self._providers})==2,'provider-registry-duplicate')
        self._source=copy.deepcopy(source);self._source_failed=False
        self._now=max([self._selection._now,self._offering._now]+[m._now for m in self._providers])
        self._source_check()
        self._slots=[];self._dispatch=[]
        refs=s.ordered(list(self._offering._offerings.values()));need(len(refs)==2,'offering-registry')
        for ref in refs:
            row=self._offering._records[c.key(ref)];body=row['payload'];need(ref['kind']=='model-offering' and body['role']=='model','model-profile')
            matches=[m for m in self._providers if m._configuration==body['configuration']]
            need(len(matches)==1,'target-provider-association');provider=matches[0]
            configuration=provider._resolve(body['configuration'])
            need(body['scope']==self._selection.config['scope'] and body['binding']==configuration['binding'],'target-scope-binding')
            association=dict(offering=row,configuration=provider._resolve(body['configuration']),operation=operation,
                             payload_digest=c.digest(payload),source_cut=self.source_cut(),scope=self._selection.config['scope'])
            cfg=dict(lineage=self._selection.config['lineage'],scope=self._selection.config['scope'],actor=self._selection.config['actor'],
                     family='capability',operation=alias('capability-invocation',dict(operation=operation,payload_digest=c.digest(payload),source_cut=self.source_cut())),
                     capability=body['surface']['port'],profile=body['surface']['profile'],provider=body['binding'],
                     configuration=alias('configuration',dict(binding=body['binding'],configuration=body['configuration'],body=association['configuration'])),
                     purpose=self._selection.config['purpose'],payload=payload,external_idempotency=None)
            self._slots.append(association);self._dispatch.append(d.Model(cfg,schemas=DS))
        need(len({c.key(x.config['provider']) for x in self._dispatch})==2,'distinct-target-bindings')
        self._qualifications={};self._contexts=[];self._context_head=None;self._context_current=None;self._generation=0
        self._context_denied=set();self._dispatch_denied=set();self._eligibility_heads={};self._witnesses={}
        self._replays={};self._bindings={};self._events=[];self._bytes=0
        bind(self._inputs,self._bindings)
        need(type(history) in (list,tuple) and len(history)<=24,'history-limit')
        for event in history:
            before=len(self._events);self._execute(event);need(len(self._events)==before+1,'duplicate-history')

    def _source_check(self):
        x=self._source;need(type(x) is dict and set(x)=={'database','cut','precedence','entries','capacity_unit'},'source-shape')
        db=c.Database(x['database'],CS);CS.check(x['capacity_unit'],'ref');need(x['capacity_unit']['kind']=='capacity-unit','capacity-unit')
        need(all(r['ref']['kind'] in ('source','cut','precedence') for r in db.data['records']),'source-managed-row')
        scope=self._selection.config['scope'];lineage={to:c.digest(scope[fr]) for to,fr in [('business','business_application'),('client','client_application'),('tenant','tenant'),('principal','principal')]}
        for row in db.data['records']:
            if row['ref']['kind'] in ('source','cut'):need(row['payload']['lineage']==lineage,'source-principal-lineage')
        cut=db.resolve(x['cut'],'cut',current=True);c.cut(db,x['cut']);need(cut['lineage']==lineage,'source-principal-lineage')
        precedence=db.resolve(x['precedence'],'precedence',current=True);need('model-consume' in precedence['modes'],'context-mode')
        need(type(x['entries']) is list and [e['source'] for e in x['entries']]==cut['sources'],'source-entry-closure')
        amount=0
        for entry in x['entries']:
            CS.check(entry,'entry');body,_=c.source(db,entry['source'],precedence)
            db.resolve(entry['source'],'source',current=True);need(body['lineage']==lineage,'source-principal-lineage')
            need(entry['selected']==[u['id'] for u in body['units']] and not entry['omitted'],'no-implicit-pruning')
            need(int(entry['measured'])<=int(entry['allocated']),'allocation-underflow');amount+=int(entry['allocated'])
        return db,lineage,amount

    def source_cut(self):
        self._source_check()
        return alias('context-source-cut',dict(source=self._source,operation=self._inputs['operation'],payload_digest=c.digest(self._inputs['payload'])))

    def _view(self):
        return dict(inputs=self._inputs,selection=self._selection._view(),offering=self._offering._view(),providers=[m._view() for m in self._providers],
                    dispatch=[m._view() for m in self._dispatch],slots=self._slots,source=self._source,source_failed=self._source_failed,now=self._now,
                    qualifications=self._qualifications,contexts=self._contexts,context_head=self._context_head,context_current=self._context_current,
                    generation=self._generation,context_denied=sorted(self._context_denied),dispatch_denied=sorted(self._dispatch_denied),eligibility_heads=self._eligibility_heads,witnesses=self._witnesses,
                    replays=self._replays,bindings=self._bindings,events=self._events,bytes=self._bytes)

    def _integrity(self):
        need(type(self._selection) is s.Model and type(self._offering) is s.Model and all(type(m) is p.Model for m in self._providers)
             and all(type(m) is d.Model for m in self._dispatch),'owned-model-type')
        expected=Model(**self._inputs,history=self._events);need(s.same(self._view(),expected._view()),'owned-composition-integrity')

    def _provider_proofs(self):
        proofs=[]
        for m in self._providers:
            need(m._history,'provider-history')
            receipt=m._replays[m._history[-1]['request']['idempotency']]['result']
            proofs.append(dict(config=m.config,history=m._history,receipt=receipt))
        return copy.deepcopy(sorted(proofs,key=lambda x:c.digest(x['config'])))

    def provider_proofs(self):self._integrity();return self._provider_proofs()
    def _source_basis(self):
        return dict(profile=PROFILE,source=c.digest(self._source),offering=owner_cut(self._offering),
                    providers=[dict(config=m.config_digest,history=[s.provider_event_cut(e) for e in m._history]) for m in self._providers],
                    dispatch=[dict(config=m.config_digest,history=[c.digest(e) for e in m._history],current=m._head) for m in self._dispatch],now=self._now)

    def _safe_effects(self,now):
        reconciled=False
        for m in self._dispatch:
            if not m._attempts:continue
            head=m._resolve(m._head)
            need(head['disposition']=='not_dispatched' and head['outcome']=='failed','prior-effect-unresolved')
            guards={c.key(row['ref']):row for event in m._history for row in event['guards']}
            for ref in head['predicates']:
                row=guards.get(c.key(ref));need(row is not None and row['ref']==ref,'dispatch-head-proof-missing')
                guard=row['payload'];need(guard['valid_from']<=now<guard['expires_at'],'dispatch-proof-expired')
            reconciled=reconciled or head['reconciliation'] is not None
        return reconciled

    def _boundary(self,now):
        last=self._selection._last_selected
        if last is None:return None
        try:reconciled=self._safe_effects(now);state='reconciled-no-effect' if reconciled else 'known-not-dispatched'
        except ERRORS:state='possibly-dispatched'
        previous=self._selection._dispatch_heads.get(c.key(last))
        material=dict(selection=last,operation=self._inputs['operation'],payload_digest=c.digest(self._inputs['payload']),basis=self._source_basis(),previous=previous,now=now,state=state)
        return dict(observation=alias('dispatch-reconciliation-observation',material),selection=last,operation=self._inputs['operation'],payload_digest=c.digest(self._inputs['payload']),
                    state=state,observed_at=now,expires_at=now+1,previous=previous,
                    reconciliation=alias('dispatch-reconciliation-record',material) if state=='reconciled-no-effect' else None)

    def boundary(self,now=0):self._integrity();return copy.deepcopy(self._boundary(now))

    def _selection_sources(self,envelope):
        q=envelope['request'];need(q['action']=='select','select-only');data=q['data'];r=data['requirement'];_,_,amount=self._source_check()
        need(q['now']==self._now,'selection-time')
        need(not self._source_failed,'source-profile-invalidated')
        need(r['role']=='model' and r['operation']==self._inputs['operation'] and r['payload_digest']==c.digest(self._inputs['payload']),'requirement-operation')
        need(r['source_cut']==self.source_cut() and r['capacity_unit']==self._source['capacity_unit'] and r['capacity_required']==amount,'requirement-source-capacity')
        need(data['dispatch']==self._boundary(q['now']),'dispatch-producer-binding')
        subject=self._selection.source_subject('context',q)
        result={}
        for role in ('context','reconciliation'):
            prior=self._selection._sources.get(role);revision=str(int(prior['revision'])+1 if prior else 1)
            body=dict(profile=PROFILE,subject=subject,source=self._source,basis=self._source_basis(),role=role)
            result[role]=c.record('selection-'+role+'-input',c.digest(['ct42.source',self._selection.config_digest,role]),body,revision)['ref']
        return result

    def selection_sources(self,envelope):self._integrity();return copy.deepcopy(self._selection_sources(envelope))

    def _selection_guards(self,envelope):
        sources=self._selection_sources(envelope);q=envelope['request'];result={}
        for role,source in sources.items():
            prior=self._selection._guard_heads.get(role);authority=s.authority(role,q['purpose'])
            body=dict(role=role,issuer=authority['id'],authority=authority,command_digest=s.command_digest(self._selection.config_digest,q),config_digest=self._selection.config_digest,
                      purpose=q['purpose'],previous=prior,observed_at=q['now'],expires_at=q['now']+1,outcome='permit',source=source)
            result[role]=c.record('offering-selection-input',c.digest(['ct42.input',self._selection.config_digest,role]),body,str(int(prior['revision'])+1 if prior else 1))
        return result

    def selection_guards(self,envelope):self._integrity();return copy.deepcopy(self._selection_guards(envelope))

    def _choice(self,now):
        need(not self._source_failed,'source-profile-invalidated');ref=self._selection._selection
        need(ref is not None and ref==self._selection._last_selected,'current-selection-required')
        decision=self._selection._resolve(ref);need(decision['outcome']=='selected' and decision['data']['policy']==self._selection._policy,'current-selected-policy')
        need(self._qualifications[c.key(ref)]==self._source_basis(),'selection-cut-drift')
        need(self._selection._now==now==self._now,'selection-time')
        last=self._selection._history[-1];need(last['request']['action']=='select','selection-head')
        need(all(g['payload']['outcome']=='permit' and g['payload']['observed_at']<=now<g['payload']['expires_at'] for g in last['guards']),'selection-input-expired-or-denied')
        for candidate in decision['data']['candidates']:
            metric=candidate['measurement'];need(metric['observed_at']<=now<metric['expires_at'],'selection-measurement-expired')
        indices=[i for i,x in enumerate(self._slots) if x['offering']['ref']==decision['selected']]
        need(len(indices)==1,'fixed-target-registry');slot=indices[0];row=self._slots[slot]['offering']
        need(self._offering._offering_enabled.get(c.slot(row['ref'])) and self._offering._offerings.get(c.slot(row['ref']))==row['ref'],'offering-not-current')
        self._safe_effects(now)
        return ref,decision,slot,row

    def _prepare_context(self,now):
        ref,decision,slot,row=self._choice(now);db,lineage,amount=self._source_check();r=decision['data']['requirement'];body=row['payload']
        need(body['model']['capacity']['unit']==r['capacity_unit']==self._source['capacity_unit'] and amount==r['capacity_required'],'capacity-association')
        association=dict(profile=PROFILE,selection=ref,offering=row,requirement=r,configuration=self._slots[slot]['configuration'],source=self.source_cut())
        generation=str(self._generation+1);identity='ct65.context:'+c.digest([self._inputs['operation'],self._selection.config['scope']])
        target=c.record('target',identity,dict(offering=alias('offering',association),binding=alias('binding',association),representation=r['input_representation'],
                        mode='model-consume',unit=unit(r['capacity_unit']),limit=str(body['model']['capacity']['maximum'])),generation)
        context=c.record('context',identity,dict(lineage=lineage,actor=alias('actor',self._selection.config['actor']),purpose=self._selection.config['purpose'],
                         attempt=alias('attempt',dict(association=association,previous=self._context_head,generation=generation)),cut=self._source['cut'],precedence=self._source['precedence'],
                         target=target['ref'],entries=self._source['entries'],unit=target['payload']['unit']),generation)
        database=copy.deepcopy(db.data)
        for pair in self._contexts:database['records'].extend(pair['rows'])
        database['records'].extend([target,context]);database['current'].extend([target['ref'],context['ref']])
        c.context(c.Database(database,CS),context['ref'])
        return dict(database=database,request=dict(operation='consume',subject=context['ref']),qualification=dict(selection=ref,basis=self._source_basis(),previous=self._context_head,now=now),
                    association=association,rows=[target,context],slot=slot)

    def prepare_context(self,now=0):self._integrity();return copy.deepcopy(self._prepare_context(now))

    def _dispatch_cut(self,slot,now):
        ref,_,selected,_=self._choice(now);need(slot==selected and slot not in self._dispatch_denied,'dispatch-target-or-denial')
        need(self._context_current is not None and self._context_current['selection']==ref and c.key(ref) not in self._context_denied,'current-context-required')
        return dict(selection=ref,context=self._context_head,basis=self._source_basis(),slot=slot,now=now)

    def dispatch_cut(self,slot,now=0):self._integrity();return copy.deepcopy(self._dispatch_cut(slot,now))

    def _eligibility_guard(self,slot,envelope):
        m=self._dispatch[slot];q=envelope['request'];old=self._eligibility_heads.get(slot)
        try:self._dispatch_cut(slot,q['now']);allowed=True
        except ERRORS:allowed=False
        body=dict(role='eligibility',issuer=d.ROLES['eligibility'],config=m.config_digest,command=d.command_digest(m.config_digest,q),allowed=allowed,
                  valid_from=q['now'],expires_at=q['now']+1,generation=None,token=None)
        return c.record('dispatch-guard',d.guard_id(m.config_digest,'eligibility'),body,str(int(old['revision'])+1 if old else 1))

    def eligibility_guard(self,slot,envelope):self._integrity();return copy.deepcopy(self._eligibility_guard(slot,envelope))

    def _context_apply(self,event):
        need(set(event)=={'kind','idempotency','expected','now','envelope','qualification'},'context-event-shape')
        need(event['expected']==self._context_head,'context-expected-current');prepared=self._prepare_context(event['now'])
        need(event['qualification']==prepared['qualification'],'context-qualification-drift')
        env=event['envelope'];CS.check(env);need(env['request']==prepared['request'],'context-request-substitution')
        rows=[r for r in env['database']['records'] if r['ref']['kind']!='predicate'];current=[r for r in env['database']['current'] if r['kind']!='predicate']
        need(rows==prepared['database']['records'] and current==prepared['database']['current'],'context-source-substitution')
        db=c.Database(env['database'],CS);db.bind(env);deps=db.closure(env['request']);prior=[];negative=False
        need(len(env['proofs'])==len(c.roles(env['request'])),'context-predicate-closure')
        for proof,(role,issuer) in zip(env['proofs'],c.roles(env['request'])):
            body=db.resolve(proof,'predicate',current=True)
            need((body['role'],body['issuer'],body['request_digest'],body['inputs_digest'],body['upstream'])==(role,issuer,c.digest(env['request']),c.digest(deps),prior),'context-predicate-binding')
            if role=='target-selection':need(db.records[c.key(proof)]==target_predicate(env['request'],deps,prior,prepared['qualification']),'selection-proof-substitution')
            matches=[r for r in db.data['current'] if r['kind']=='predicate' and (db.resolve(r)['role'],db.resolve(r)['issuer'],db.resolve(r)['request_digest'])==(role,issuer,c.digest(env['request']))]
            negative=negative or body['outcome']!='permit' or matches!=[proof];prior.append(proof)
        self._witnesses[c.digest(env['request'])]=copy.deepcopy(env)
        # A qualified immutable proposal exists even when its predicates deny use.
        self._generation+=1
        if negative:self._context_denied.add(c.key(prepared['qualification']['selection']))
        need(c.key(prepared['qualification']['selection']) not in self._context_denied,'context-current-denial')
        checked=c.validate(env,CS)
        application=c.record('context-application','ct65.context-application:'+c.digest([self._inputs['operation'],self._selection.config['scope'],event['idempotency']]),dict(issuer='BP01',previous=self._context_head,
            context=checked['context'],selection=prepared['qualification']['selection'],association=prepared['association'],qualification=prepared['qualification'],idempotency=event['idempotency']))
        publication=c.record('context-publication-intent',application['ref']['id'],dict(issuer='BP01',application=application['ref'],context=checked['context'],delivery='untransported'))
        self._contexts.append(dict(rows=prepared['rows'],application=application,publication=publication));self._context_head=application['ref']
        self._context_current=dict(selection=prepared['qualification']['selection'],context=checked['context'],application=application['ref'])
        return dict(NO_GRANTS,path='A',fixture_context_applied=True,application=application['ref'],context=checked['context'],publication=publication['ref'])

    def _dispatch_apply(self,event):
        need(set(event)=={'kind','slot','envelope','cut'},'dispatch-event-shape');slot=event['slot'];need(type(slot) is int and 0<=slot<2,'target-slot')
        m=self._dispatch[slot];env=event['envelope'];DS.check(env,'envelope');q=env['request']
        need(env['payload_digest']==d.payload_digest(m.config_digest,q,env['guards']),'dispatch-payload-digest')
        candidate=copy.deepcopy(m);guards=candidate._current_guards(env)
        eligibility=next(x for x in env['guards'] if x['payload']['role']=='eligibility')
        need(eligibility==self._eligibility_guard(slot,env),'selection-eligibility-substitution')
        self._eligibility_heads[slot]=copy.deepcopy(eligibility['ref'])
        if q['operation']=='begin':
            if any(not value['allowed'] for role,value in guards.items() if role!='eligibility'):self._dispatch_denied.add(slot)
            need(slot not in self._dispatch_denied,'current-dispatch-denial')
            need(event['cut']==self._dispatch_cut(slot,q['now']),'dispatch-cut-drift')
        else:need(event['cut'] is None,'observation-cut')
        before=len(m._history);result=m.apply(env)
        merged=dict(NO_GRANTS,**result)
        return dict(merged,path='A',fixture_attempt_applied=q['operation']=='begin' and len(m._history)>before)

    def _size(self,event):
        need(type(event) is dict and event.get('kind') in ('selection','offering','provider','source','context','dispatch'),'event-kind')
        kind=event['kind']
        if kind in ('selection','offering'):
            need(set(event)=={'kind','envelope'},'selection-event-shape');env=event['envelope']
            SS.check(env,'envelope');SS.check(env['request']['data'],env['request']['action'])
            for row in env['guards']:SS.check(row['payload'],'guard')
            return s.envelope_size(env)
        if kind=='provider':
            need(set(event)=={'kind','slot','envelope'} and type(event['slot']) is int and 0<=event['slot']<2,'provider-event-shape')
            return s.provider_size(dict(config=self._providers[event['slot']].config,history=[event['envelope']],receipt={}))
        if kind=='context':
            need(set(event)=={'kind','idempotency','expected','now','envelope','qualification'},'context-event-shape');CS.check(event['envelope'])
            return len(c.common.canonical_json(event['envelope']))+len(c.common.canonical_json({k:v for k,v in event.items() if k!='envelope'}))
        if kind=='dispatch':DS.check(event['envelope'],'envelope')
        return len(c.common.canonical_json(event))

    def _execute(self,event):
        size=self._size(event);kind=event['kind'];key=None
        if kind=='context':
            c.common.identity_parts(['ct65.context','id',event['idempotency']]);key=('context',event['idempotency'])
        elif kind=='dispatch':key=('dispatch',event['envelope']['request']['idempotency'])
        payload=None
        if key is not None:
            payload=c.digest([kind,event['idempotency'],c.digest(event['envelope']),{k:v for k,v in event.items() if k not in ('envelope','idempotency')}]) if kind=='context' else c.digest(event)
            prior=self._replays.get(key)
            if prior is not None:
                need(prior['payload']==payload,'idempotency-conflict');return dict(copy.deepcopy(prior['result']),fixture_context_applied=False,fixture_attempt_applied=False,historical_replay=True)
        bindings=copy.deepcopy(self._bindings);bind(event,bindings);historical=False
        if kind in ('selection','offering'):
            m=self._selection if kind=='selection' else self._offering;env=event['envelope']
            if kind=='selection' and env['request']['action']=='select' and env['request']['idempotency'] not in m._replays:
                need(s.same(env['offerings'],dict(config=self._offering.config,history=self._offering._history)) and s.same(env['providers'],self._provider_proofs()),'owner-proof-not-current')
                expected=self._selection_guards(env)
                for role,row in expected.items():
                    matches=[x for x in env['guards'] if x['payload']['role']==role]
                    need(matches==[row],'managed-selection-source')
            before=len(m._history);result=m.apply(env);historical=len(m._history)==before
            self._now=max(self._now,m._now)
            if kind=='selection' and not historical and env['request']['action']=='select':self._qualifications[c.key(result['decision'])]=copy.deepcopy(self._source_basis())
        elif kind=='provider':
            m=self._providers[event['slot']];before=len(m._history);result=m.apply(event['envelope']);historical=len(m._history)==before
            self._now=max(self._now,m._now)
        elif kind=='source':
            need(set(event)=={'kind','database'},'source-event-shape');c.Database(event['database'],CS)
            old={c.key(x['ref']):x for x in self._source['database']['records']};new={c.key(x['ref']):x for x in event['database']['records']}
            need(all(new.get(k)==row for k,row in old.items()),'source-forgotten')
            self._source_failed=self._source_failed or event['database']!=self._inputs['source']['database'];self._source['database']=copy.deepcopy(event['database']);result=dict(NO_GRANTS,source_observed=True)
        else:
            need(type(event['now'] if kind=='context' else event['envelope']['request']['now']) is int,'time-type')
            now=event['now'] if kind=='context' else event['envelope']['request']['now'];need(self._now<=now<1000000,'time-range-or-rollback')
            generation=self._generation;heads=copy.deepcopy(self._eligibility_heads)
            try:result=self._context_apply(event) if kind=='context' else self._dispatch_apply(event)
            except ERRORS as error:result=dict(NO_GRANTS,path='B',code=str(error))
            if kind=='context':
                bindings=copy.deepcopy(self._bindings)
                if self._generation!=generation:
                    # Qualification covers the prepared rows and proof chain only.
                    env=event['envelope']
                    rows=[r for r in env['database']['records'] if r['ref']['kind']!='predicate']
                    bind([rows,env['request'],env['proofs']],bindings)
            elif result['path']=='B':
                # Refused claims remain journaled, but only verified facts bind.
                bindings=copy.deepcopy(self._bindings)
                if heads!=self._eligibility_heads:bind(event['envelope']['guards'],bindings)
            self._now=now;self._replays[key]=dict(payload=payload,result=copy.deepcopy(result))
        if not historical:
            need(len(self._events)<24 and self._bytes+size<=4*1024*1024,'history-limit')
            bind(result,bindings)
            self._events.append(copy.deepcopy(event));self._bindings=bindings;self._bytes+=size
        return copy.deepcopy(dict(result,historical_replay=historical))

    def apply(self,event,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();before=copy.deepcopy(self._view());staged=copy.deepcopy(self)
        result=staged._execute(event);need(s.same(before,self._view()),'owner-application-race')
        if fail_at=='before_commit':raise d.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise d.SimulatedCrash(True)
        return result
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def history(self):self._integrity();return copy.deepcopy(self._events)


if __name__=='__main__':
    import unittest
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_consumption.py');need(suite.countTestCases()>0,'fixtures-missing')
    result=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite);sys.exit(not result.wasSuccessful())
