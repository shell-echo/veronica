#!/usr/bin/env python3
"""CT59 finite current BP03 privacy/lifecycle -> actual BP01 CT08 consumer."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT59 run.py with -I -S -B')
import copy
import json
from pathlib import Path
import run as launcher
from pins import UPSTREAM

ROOT=Path(__file__).resolve().parent
for name,sha in UPSTREAM.items():launcher.checked(ROOT.parent/name,sha)
l=launcher.load_checked('_ct59_lifecycle',ROOT.parent/'lifecycle_v1/validate_lifecycle.py',UPSTREAM['lifecycle_v1/validate_lifecycle.py'])
v=launcher.load_checked('_ct59_conversation',ROOT.parent/'conversation_v1/validate_conversation.py',UPSTREAM['conversation_v1/validate_conversation.py'])
p,d,a,c,need,Rejection=l.p,l.d,l.a,l.c,l.need,l.Rejection
PREFIX='ct59:consumer:'
MANAGED={'classification','privacy','conversation-privacy','memory-privacy','lifecycle'}
READS={'conversation.read','memory.retrieve','memory.reuse','memory.export'}
NO_GRANTS=dict(l.NO_GRANTS,fixture_bp01_applied=False,fixture_source_consumable=False,historical_replay=False)


def project_ref(kind,value):return c.record(kind,'ct59:'+c.digest(value),value)['ref']
def lineage(scope):return dict(zip(('business','client','tenant','principal'),
    (c.digest(scope[k]) for k in ('business_application','client_application','tenant','principal'))))
def target(request):return project_ref('resource',request)
def source_cut(request,sources):return project_ref('source-cut',dict(request=request,sources=sources))
def consumer_id(identity,probe=False):return PREFIX+('probe:' if probe else 'apply:')+c.digest(identity)
def destination(request):
    if request['operation'] in ('memory.store','memory.merge'):return request['data']['origin_session']
    if 'session' in request:return request['session']
    if 'subject' in request:return request['subject']
    return project_ref('destination',request)


def bounded_event(event):
    need(type(event) is dict and event.get('kind') in ('owner','observe','consume'),'event-kind')
    if event['kind'] in ('owner','observe'):
        need(set(event)=={'kind','envelope'},'event-shape')
        return l.bounded(event['envelope'],'envelope')
    v.common.json_value(event)
    size=len(v.common.canonical_json(event))
    need(size<=512*1024,'event-limit')
    return size


def source_description(envelope,planned):
    db=v.Database(envelope['database'],v.Schemas());q=envelope['request'];op=q['operation']
    if op in ('conversation.read','conversation.branch'):
        history=v.history(db,q['history']);sources=[db.resolve(r,'message')['content'] for r in history['messages']]
    elif op=='conversation.append':sources=[row['content'] for row in q['messages']]
    elif op.startswith('conversation.'):
        branches=[r for r in db.data['current'] if r['kind']=='branch' and db.resolve(r)['conversation']==q['conversation']['id']]
        sources=[]
        for branch in branches:
            _,messages=v.branch_history(db,branch);sources += [db.resolve(r,'message')['content'] for r in messages]
    else:
        memory=q['data'] if op in ('memory.store','memory.merge') else v.memory(db,q['memory'])
        sources=v.c.cut(db,memory['cut'])['sources']
    sources=l.ordered(list({c.digest(r):r for r in sources}.values()))
    need(sources,'empty-source-profile')
    asset=q['conversation'] if op.startswith('conversation.') else (
        planned['source'] if op in ('memory.store','memory.merge') else q['memory'])
    return db,asset,sources,source_cut(q,sources)


def bind_proofs(envelope,privacy,retention,hold,lifecycle_cut,classes):
    """Wire encoding only. Runtime independently consumes these exact owner refs."""
    result=copy.deepcopy(envelope);db=v.Database(result['database'],v.Schemas())
    refs=[];rows=[]
    for ref,(role,_) in zip(result['proofs'],v.roles(result['request'])):
        body=db.resolve(ref,'predicate');body['upstream']=copy.deepcopy(refs)
        source=classes if role=='classification' else [retention,hold,lifecycle_cut] if role=='lifecycle' else privacy
        identity='ct59:'+c.digest([role,source,body['request_digest']]) if role in MANAGED else ref['id']
        row=c.record('predicate',identity,body,ref['revision']);rows.append(row);refs.append(row['ref'])
    keys={c.key(r) for r in result['proofs']}
    result['database']['records']=[r for r in result['database']['records'] if c.key(r['ref']) not in keys]+rows
    result['database']['current']=[r for r in result['database']['current'] if c.key(r) not in keys]+refs
    result['proofs']=refs
    return result


def clone(model):
    owner=model._owner
    schemas=[model._bp.schemas,owner.schemas,owner._privacy.schemas,owner._data.schemas,
             owner._auth.schemas,owner._auth._commercial.schemas]
    return copy.deepcopy(model,{id(s):s for s in schemas})


def remember(owner,envelope):
    """Explicit source-observation transaction, without issuing any domain decision."""
    _,q,view,adb,bindings=owner._prepare(envelope)
    owner._bindings,owner._slots,owner._identities=bindings,view.slots,view.identities
    owner._privacy._identities,owner._privacy._source_claims=view.privacy.identities,view.privacy.source_claims
    owner._data._identities,owner._data._retired=view.privacy.data_identities,view.retired
    for row in view.db.data['records']:
        ref=row['ref'];slot,revision=c.slot(ref),int(ref['revision'])
        owner._observed[slot]=max(owner._observed.get(slot,0),revision)
        for kinds,model in ((l.PRIVACY_KINDS,owner._privacy),(p.DATA_KINDS,owner._data)):
            if ref['kind'] in kinds:model._observed[slot]=max(model._observed.get(slot,0),revision)
    owner._privacy._slots=p.View(c.Database(l.privacy_db(view.db.data),owner._privacy.schemas),owner._privacy._observed,owner._privacy._slots).slots
    owner._data._slots=d.View(c.Database(p.data_db(view.db.data),owner._data.schemas),owner._data._observed,owner._data._slots).slots
    owner._auth._slots,owner._auth._topologies=owner._auth.knowledge(adb)
    for rows,observed in ((adb.data['records'],owner._auth._observed),(adb.commercial.data['records'],owner._auth._commercial._observed)):
        for row in rows:
            ref=row['ref'];observed[c.slot(ref)]=max(observed.get(c.slot(ref),0),int(ref['revision']))
    owner._auth._commercial._authority_slots=owner._auth._commercial.authority_slots(adb.commercial)
    owner._auth._commercial._attestations=owner._auth._commercial.evidence_bindings(adb.commercial)
    owner._auth._commercial._lineage=adb.lineage
    owner._now=q['now']


class Model:
    def __init__(self,seed,scope,actor,source_history,authorization_history,data_history=(),history=()):
        self._bp=v.Model(seed);self._owner=l.Model(source_history,authorization_history,data_history)
        self._seed_applications={r['payload']['application'] for r in self._bp._records if 'application' in r['payload']}
        view=self._owner._auth._commercial._lineage
        need(view is not None,'lineage-required');view.scope(scope);view.actor(actor)
        need(actor['kind']=='tenant_principal' and view.actor_scope(actor)==scope,'same-principal-profile')
        self._scope,self._actor=copy.deepcopy(scope),copy.deepcopy(actor)
        self._base=c.digest(['ct59',c.digest(seed),scope,actor,a.base_digest(source_history),
                             a.base_digest(authorization_history),a.base_digest(data_history)])
        self._history,self._bytes,self._now=[],0,self._owner._now
        self._replays,self._observation={},None
        need(type(history) in (list,tuple) and len(history)<=64,'history-limit')
        for event in history:
            before=len(self._history);self.apply(event);need(len(self._history)==before+1,'duplicate-history-event')

    def history(self):return copy.deepcopy(self._history)
    def snapshot(self):return copy.deepcopy(dict(bp01=self._bp.snapshot(),governance=self._owner.snapshot(),
        observation=self._observation,replays=self._replays,now=self._now,source_base=self._base))

    def _owner_event(self,event):
        need(set(event)=={'kind','envelope'},'owner-event-shape')
        envelope=event['envelope'];self._owner.schemas.check(envelope);q=envelope['request']
        need((q['scope'],q['actor'])==(self._scope,self._actor),'owner-profile')
        need(not q['idempotency'].startswith(PREFIX),'reserved-consumer-id')
        need(q['operation'] not in ('consume-lifecycle','check-restore'),'owner-issuance-only')
        if q['operation']=='privacy':
            pq=q['privacy_request'];need(not pq['idempotency'].startswith(PREFIX),'reserved-consumer-id')
            need(pq['operation']!='consume-privacy' and (pq['operation']!='data' or pq['data_request']['operation']=='classify'),'privacy-issuance-only')
        old=(q['issuer'],q['idempotency']) in self._owner._replays
        need(old or q['now']>=self._now,'time-rollback')
        result=self._owner.apply(envelope)
        if old:return dict(result,historical_replay=True)
        self._now=q['now'];return result

    def _observe(self,event):
        need(set(event)=={'kind','envelope'},'observation-shape')
        envelope=event['envelope'];self._owner.schemas.check(envelope);q=envelope['request']
        need(q['operation']=='consume-lifecycle' and (q['scope'],q['actor'])==(self._scope,self._actor),'observation-profile')
        need(q['now']>=self._now,'time-rollback')
        remember(self._owner,envelope)
        ref=project_ref('ct59-observation',dict(sequence=len(self._history),request=envelope['request'],
            input_cut=envelope['request']['input_cut'],payload_digest=envelope['payload_digest']))
        self._observation=dict(ref=ref,envelope=copy.deepcopy(envelope));self._now=q['now']
        return dict(NO_GRANTS,observation=ref)

    def _consume(self,event,probe=False):
        need(set(event)=={'kind','envelope','observation','privacy','retention','hold','lifecycle_cut','sources'},'consume-shape')
        envelope=event['envelope'];self._bp.schemas.check(envelope)
        for key in ('observation','privacy','retention','hold','lifecycle_cut'):
            self._bp.schemas.check(event[key],'ref')
        need(type(event['sources']) is list and 0<len(event['sources'])<=128,'source-map-shape')
        for row in event['sources']:
            need(type(row) is dict and set(row)=={'native','subject'},'source-map-shape')
            self._bp.schemas.check(row['native'],'ref_source');self._bp.schemas.check(row['subject'],'ref')
            need(row['subject']['kind']=='data-subject','source-subject-kind')
        # Validate all bytes and predicates before a failure can be recorded.
        db=v.Database(envelope['database'],self._bp.schemas);db.bind(envelope)
        q=envelope['request'];identity=q['idempotency'];payload=c.digest(q)
        prior=self._replays.get(identity)
        if prior is not None:
            need(prior['payload']==payload,'idempotency-conflict')
            if not probe:return dict(copy.deepcopy(prior['result']),historical_replay=True,
                source=None,records=[],fixture_bp01_applied=False,fixture_source_consumable=False)
        else:need(identity not in self._seed_applications,'seed-application-reuse')
        need(q['lineage']==lineage(self._scope) and q['actor']==project_ref('actor',self._actor),'bp01-actor-lineage')
        need(self._observation is not None and event['observation']==self._observation['ref'],'observation-current')
        observation=self._observation['envelope'];database=observation['database'];now=self._now
        staged=clone(self)
        try:
            for selected,(role,issuer) in zip(envelope['proofs'],v.roles(q)):
                matches=[ref for ref in db.data['current'] if ref['kind']=='predicate' and
                    (lambda body:(body['role'],body['issuer'],body['request_digest'])==
                     (role,issuer,c.digest(q)))(db.resolve(ref))]
                need(matches==[selected],'predicate-current-conflict')
            # Speculation validates CT08 itself; no BP01 state or source escapes
            # until the owner checks below pass on the same request and snapshot.
            if probe:planned=staged._bp.check_read(envelope)
            else:planned=staged._bp.apply(envelope)
            need(planned['disposition'] in ('read','applied'),'bp01-current-conflict')
            _,asset,sources,cut=source_description(envelope,planned)
            body=q['data'] if q['operation'] in ('memory.store','memory.merge') else db.resolve(asset)
            need(body['owner']==project_ref('actor',self._actor) and body['lineage']==lineage(self._scope),'asset-owner')
            if q['operation'].startswith('memory.'):
                need(body['scope']==project_ref('scope',self._scope),'memory-owner-scope')
                if 'scope' in q:need(q['scope']==body['scope'],'memory-destination-scope')
            if q['operation'] in ('conversation.share','conversation.revoke'):
                need(q['subject']==project_ref('actor',self._actor) and q['subject_lineage']==lineage(self._scope),'recipient-profile')
                stored={c.key(row['ref']):row['payload'] for row in self._bp._records}
                branches=[r for r in self._bp._heads.values() if r['kind']=='branch' and stored[c.key(r)]['conversation']==asset['id']]
                supplied=[r for r in db.data['current'] if r['kind']=='branch' and db.resolve(r)['conversation']==asset['id']]
                need(l.ordered(branches)==l.ordered(supplied),'branch-inventory')
                for ref in db.closure(branches):
                    need(c.key(ref) not in self._bp._bindings or self._bp._bindings[c.key(ref)]==ref['digest'],'branch-reference-rebind')
            owner=staged._owner
            _,_,lv,adb,_=owner._prepare(observation)
            pv=lv.privacy
            access=owner._privacy.resolve(event['privacy'],'conversation-privacy-access' if q['operation'].startswith('conversation.') else 'memory-privacy-use')
            pq=access['request'];ctx=pv.current(pq['context'],now)
            family,action=q['operation'].split('.')
            need((ctx['scope'],ctx['actor'],ctx['asset'],ctx['family'],ctx['action'],ctx['purpose'],ctx['source_cut'])==
                 (self._scope,self._actor,asset,family,action,q['purpose'],cut),'privacy-native-binding')
            need(ctx['destination_scope']==self._scope,'destination-scope-profile')
            op=owner._auth.current(adb,ctx['operation'],now)
            need((op['scope'],op['actor'],op['purpose'],op['target'],op['payload_digest'],op['action'],op['source_cut'])==
                 (self._scope,self._actor,q['purpose'],target(q),c.digest(q),ctx['operation_action'],cut),'operation-native-binding')
            need(ctx['destination']==destination(q),'destination-session')
            need(type(event['sources']) is list and len(event['sources'])==len(sources),'source-map-coverage')
            need(all(type(row) is dict and set(row)=={'native','subject'} for row in event['sources']),'source-map-shape')
            need([row['native'] for row in event['sources']]==sources,'native-source-coverage')
            subjects=[]
            for row in event['sources']:
                native,_=v.c.source(db,row['native']);subject=pv.current(row['subject'],now)
                need(native['lineage']==lineage(self._scope) and native['owner']==project_ref('actor',self._actor),'native-source-owner')
                need(native['representation']==project_ref('representation',ctx['representation']),'native-representation')
                need((subject['scope'],subject['actor'],subject['source_cut'],subject['representation'],subject['content_digest'],subject['provenance'])==
                     (self._scope,self._actor,cut,ctx['representation'],c.digest(native),native['provenance']),'classified-native-source')
                subjects.append(row['subject'])
            need(l.ordered(subjects)==ctx['sources'] and len({c.slot(r) for r in subjects})==len(subjects),'classified-source-coverage')
            retention=owner.resolve(event['retention'],l.KINDS['retention']);rq=retention['request']
            lc=lv.current(rq['context'],now)
            for field in ('scope','actor','asset','purpose','source_cut','sources','representation','destination','environment','operation'):
                need(lc[field]==ctx[field],'lifecycle-privacy-binding')
            need(rq['classifications']==pq['classifications'] and rq['hold']==event['hold'],'lifecycle-classification-binding')
            need(owner._fences.get(owner._context_key(lc))==event['lifecycle_cut'],'lifecycle-current-cut')
            need(retention['outcome'] in ('retention-required','retention-not-required'),'retention-unresolved')
            hold=owner.resolve(event['hold'],l.KINDS['hold']);need(hold['outcome'] in ('held','released'),'hold-unresolved')
            # Read-only owner state check: known deletion intent is not physical
            # completion. This is NOT a public consume-lifecycle receipt for denial.
            for name in ('delete','complete'):
                head=owner._heads[name].get(c.slot(rq['context']))
                if head is not None:
                    decision=owner._decision(lv,dict(rq,now=now),head)
                    need(name=='delete' and decision['outcome'] in ('deletion-denied','deletion-authorized'),'payload-disposition-blocked')
            expected=bind_proofs(envelope,event['privacy'],event['retention'],event['hold'],event['lifecycle_cut'],pq['classifications'])
            need(expected==envelope,'managed-proof-binding')
            tag=consumer_id(identity,probe)
            private=dict(operation='consume-privacy',issuer='BP04',idempotency=tag,scope=self._scope,actor=self._actor,
                         now=now,context=pq['context'],privacy=event['privacy'],source_base=owner._privacy._base)
            private['input_cut']=p.input_cut(l.privacy_db(database),private['source_base'])
            outer=dict(operation='privacy',issuer='CT24-Adapter',idempotency=tag,scope=self._scope,actor=self._actor,now=now,
                       context=None,inventory=None,deletion=None,privacy_request=private)
            def apply_owner(request):
                request=dict(request,source_base=owner._base,input_cut=l.input_cut(database,owner._base))
                need((request['issuer'],request['idempotency']) not in owner._replays,'historical-consumer-not-fresh')
                return owner.apply(dict(database=database,request=request,payload_digest=c.digest(request)))
            need(apply_owner(outer)['privacy_result']['fixture_privacy_consumable'],'privacy-consumption')
            for ref,outcome in ((event['retention'],retention['outcome']),(event['hold'],hold['outcome'])):
                check=dict(operation='consume-lifecycle',issuer='BP04',idempotency=tag+':'+ref['kind'],scope=self._scope,
                    actor=self._actor,now=now,context=rq['context'],inventory=rq['inventory'],decision=ref,outcome=outcome)
                need(apply_owner(check)['fixture_lifecycle_consumable'],'lifecycle-consumption')
            result=dict(NO_GRANTS,**planned)
            result.update(fixture_bp01_applied=planned['disposition']=='applied',fixture_source_consumable=planned['disposition']=='read')
            self._bp,self._owner=staged._bp,staged._owner
        except (Rejection,v.Rejection) as error:
            result=dict(NO_GRANTS,disposition='unresolved',reason=error.code,source=None,records=[])
        if not probe:self._replays[identity]=dict(payload=payload,result=copy.deepcopy(result))
        return result

    def apply(self,event):
        size=bounded_event(event)
        staged=clone(self)
        result=staged._owner_event(event) if event['kind']=='owner' else staged._observe(event) if event['kind']=='observe' else staged._consume(event)
        if result.get('historical_replay'):return copy.deepcopy(result)
        need(len(self._history)<64 and self._bytes+size<=16*1024*1024,'history-limit')
        staged._history.append(copy.deepcopy(event));staged._bytes+=size
        self.__dict__=staged.__dict__
        return copy.deepcopy(result)

    def check_read(self,event):
        bounded_event(event)
        need(event['kind']=='consume','source-event')
        need(type(event.get('envelope')) is dict,'consume-envelope')
        self._bp.schemas.check(event['envelope'])
        need(event['envelope']['request']['operation'] in READS,'source-operation')
        staged=clone(self);return copy.deepcopy(staged._consume(event,probe=True))


def check_source():
    for name,sha in UPSTREAM.items():launcher.checked(ROOT.parent/name,sha)
    l.check_source();v.check_source()
    return dict(architecture=launcher.REVISION,actions=10,full_contract=False,platform_gate=False)


if __name__=='__main__':
    import argparse,unittest
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    check_source();suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_governance.py')
    need(suite.countTestCases()>0,'fixtures-missing')
    result=unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():raise SystemExit(1)
    print(json.dumps(check_source(),sort_keys=True))
