#!/usr/bin/env python3
"""CT73 explicit CT45 owner profile consuming current native BP05 proof."""
import copy
import hashlib
import sys
from pathlib import Path
import run as launcher
import pins
import bounds

ROOT=Path(__file__).resolve().parent
from shared import base
import dependency
import group
f,k,g,s,e,trust = base.l.a.f,base.l.a.k,base.l.a.g,base.l.a.s,base.l.a.e,base.l.a.trust
c,need=f.c,f.need
PROFILE='ct73-admission.formal-current-proof-v1'
for module in (f,k,g,trust):module.check_source()
ERRORS=tuple(dict.fromkeys((f.Rejection,k.Rejection,g.Rejection,s.Rejection,e.Rejection)))
NO_GRANTS=dict(f.NO_GRANTS,fixture_admitted=False,fixture_denied=False,historical_replay=False)


def raw(value):
    # Native segment bounds still apply; this is a bounded aggregate encoding.
    budget=[0]
    def check(x,depth=0):
        need(depth<=96,'aggregate-depth');budget[0]+=1;need(budget[0]<=200000,'aggregate-nodes')
        if type(x) is dict:
            need(all(type(a) is str for a in x),'aggregate-key')
            for a,b in x.items():check(a,depth+1);check(b,depth+1)
        elif type(x) is list:
            for b in x:check(b,depth+1)
        else:need(x is None or type(x) in (str,bool) or type(x) is int and abs(x)<=9007199254740991,'aggregate-value')
    check(value);data=c.common.rfc8785.dumps(value);need(len(data)<=32*1024*1024,'aggregate-size');return data


def digest(value):return 'sha256:'+hashlib.sha256(raw(value)).hexdigest()
def proof_binding(proof):
    data=raw(proof)
    return dict(profile='ct73-admission-proof-binding-v1',digest='sha256:'+hashlib.sha256(data).hexdigest(),length=len(data))

def _observation(config,envelope,proof):
    payload=dict(command=digest(envelope),proof=copy.deepcopy(proof))
    identity=digest([config,payload]);kind='ct73-admission-proof-observation'
    body=dict(kind=kind,id=identity,revision='1',payload=payload)
    return dict(ref=dict(kind=kind,id=identity,revision='1',digest=digest(body)),payload=payload)

def inputs():
    from shared import check_source
    check_source()
    paths=[ROOT/name for name in ('run.py','pins.py','shared.py','catalog.json','group.py','bounds.py','admission.py','dependency.py')]
    need(all(p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)) for p in paths),'runtime-path')
    return dict(profile=PROFILE,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
def owner_id(label):return 'ct73-admission:'+digest(inputs())[7:]+':'+label
def alias(kind,source):return c.record(kind,'ct73-admission:'+kind+':'+digest(source),dict(profile=PROFILE,source=source))['ref']
def typed_source(kind,source):return g.record(kind,'BP02 Module authority','ct73-admission:'+digest(source),dict(profile=PROFILE,source=source))['ref']


def _manifest(proof,parsed):
    """Encode the full registration already replayed in this same read."""
    definition=parsed['definition']['payload']
    need(len(definition['surfaces'])==1,'internal-module-profile')
    surface=definition['surfaces'][0];db=f.cap.Database(proof['config']['capability'],f.cap.Schemas())
    f.cap.compound(db,surface)
    classes=[r for r in db.current.values() if r['kind']=='classification' and db.resolve(r,'classification')['surface']==surface]
    need(len(classes)==1 and f.cap.classification(db,classes[0],surface)['category']=='internal','internal-fixture-classification')
    return raw(dict(profile=dependency.PROFILE,**parsed))


def manifest(proof,reference):
    return _manifest(proof,dependency.read_package(proof,reference))


def state(x):
    if type(x) is dict:return ['dict',[[state(a),state(x[a])] for a in sorted(x,key=repr)]]
    if type(x) in (tuple,list):return [type(x).__name__,[state(a) for a in x]]
    return [type(x).__name__,x]


def reduce(verdicts):
    return 'unresolved' if 'unknown' in verdicts.values() else 'denied' if 'refuse' in verdicts.values() else 'admitted'


class _Owner(f.Model):
    """One pre-append decision hook; no native fact is rewritten after append."""
    def __init__(self,config,proofs=None,history=(),schemas=None):
        self._proofs=copy.deepcopy({} if proofs is None else proofs)
        super().__init__(config,history,schemas)
    def _integrity(self):
        view=self._view();need(bounds.within_state(view,True),'state-limit')
        expected=_Owner(self.config,self._proofs,self._history,self.schemas)
        other=expected._view();need(bounds.within_state(other,True),'state-limit')
        need(f.same(view,other),'native-owner-integrity')
    def _decision(self,kind,q,**extra):
        need(kind=='formal-admission','admission-only-profile')
        proof=self._proofs.get(f.command_digest(self.config_digest,q));need(proof is not None,'verified-proof-required')
        verdicts=copy.deepcopy(extra['verdicts'])
        verdicts['freeze_contract']=proof['freeze_status'];verdicts['module_gate_contract']=proof['module_status']
        extra['verdicts']=verdicts
        extra['reasons']=sorted(set(proof['issues']+[name for name,value in verdicts.items() if value!='permit']))
        return self._append(kind,dict(issuer=f.OWNER,actor=q['actor'],scope=q['scope'],purpose='formal',
            action=q['action'],request_digest=f.command_digest(self.config_digest,q),inputs=copy.deepcopy(self._input_cut),
            proof_cut=q['proof_cut'],outcome=reduce(verdicts),bp05=proof_binding(proof),**extra),q)


class Model:
    def __init__(self,native_config,assessment_purpose,history=()):
        need(native_config['owner_id'].startswith('ct73-admission:'+digest(inputs())[7:]+':'),'explicit-owner-profile')
        self.config=copy.deepcopy(dict(native=native_config,purpose=assessment_purpose,profile=PROFILE,inputs=inputs()))
        self._owner=_Owner(native_config);self._events=[];self._observations={};self._receipt=None
        self._seen={};self._invalid=[];self._last_pair=None;self._bytes=0;self._now=0;self._applications={};self._closed=False
        need(type(history) in (list,tuple) and len(history)<=24,'history-limit')
        for event in history:
            before=len(self._events);self._push(event);need(len(self._events)==before+1,'duplicate-history')
        need(bounds.within_state(self._view(),self._closed),'state-limit')
    def _view(self):
        return dict(config=self.config,owner=self._owner._view(),events=self._events,observations=self._observations,
            receipt=self._receipt,seen=self._seen,invalid=self._invalid,last_pair=self._last_pair,bytes=self._bytes,now=self._now,applications=self._applications,closed=self._closed)
    def _integrity(self):
        need(type(self._owner) is _Owner,'native-owner-type')
        view=self._view();need(bounds.within_state(view,self._closed),'state-limit')
        expected=Model(self.config['native'],self.config['purpose'],self._events)
        need(f.same(view,expected._view()),'owned-composition-integrity')
    def _envelope(self,envelope):
        need(not self._closed,'owner-closed')
        self._owner.schemas.check(envelope,'envelope');q=envelope['request'];self._owner.schemas.check(q['data'],'admit')
        need(q['action']=='admit','admission-only-profile');need(q['now']>=self._now,'time-rollback')
        need(all(q[a]==self.config['native'][a] for a in ('actor','scope','policy','clock','epoch')),'request-context')
        f.check_targets(q['targets']);return q
    def _cuts(self,freeze,module):
        models={}
        def add(name,model):
            row=dict(config=digest(model.config),journal=[digest(x) for x in model.history()])
            need(name not in models or models[name]==row,'owner-cut-conflict');models[name]=row
        for label,bundle in (('freeze',freeze),('module',module)):
            if bundle is None:continue
            if label=='freeze':
                need(type(bundle) is dict and set(bundle)=={'model','receipt','adapter','gate_receipt','sources','live'},'freeze-live-shape')
                need(type(bundle['model']) is k.Model,'freeze-model-type');add('freeze',bundle['model'])
            else:
                need(type(bundle) is dict and set(bundle)=={'adapter','receipt','sources','live','dependency_packages'},'module-live-shape')
                need(type(bundle['dependency_packages']) is list and len(bundle['dependency_packages'])<=1,'dependency-proof-limit')
                for row in bundle['dependency_packages']:
                    need(type(row) is dict and set(row)=={'reference','proof'},'dependency-proof-shape')
                    schemas=f.m.Schemas()
                    dependency.package_proof_shape(row['proof'],row['reference'],schemas)
                    model=f.m.Model(row['proof']['config'],row['proof']['history'],schemas)
                    need(all(model.config[x]==self.config['native'][x] for x in ('actor','scope','lineage','capability','clock','epoch')),'dependency-producer-context')
                    add('dependency:'+digest(row['reference']),model)
            adapter=bundle['adapter'];need(type(adapter) is (trust.GateAdapter if label=='freeze' else group.GroupAdapter) and type(adapter.model) is g.Model,'gate-adapter-type')
            if label=='module':
                for name,model in adapter.group.owners():add('group:'+name,model)
            need(adapter.model.config['gate']==('KernelFreezeGate' if label=='freeze' else 'ModuleAdmissionGate'),'gate-kind')
            add(label+'-gate',adapter.model)
            need(type(bundle['sources']) is dict and len(bundle['sources'])<=32 and type(bundle['live']) is dict,'live-source-shape')
            for value in bundle['sources'].values():
                need(type(value) is dict and 'policy_model' in value,'live-policy-shape')
                policy=value['policy_model']
                # Match CT52's already-loaded native class, including when an
                # unissued Gate cannot enter its evidence consumer yet.
                need(type(policy) is getattr(sys.modules.get('policy'),'PolicyModel',None),'policy-model-type')
                cfg=policy.config
                need(all(cfg[a]==adapter.model.config[a] for a in ('actor','scope','purpose')),'evidence-consumer-context')
                add('policy:'+digest({a:cfg[a] for a in ('gate','scope','purpose')}),policy)
            live=bundle['live']
            for model,_ in live.get('test_environments',()):
                need(type(model) is e.Model,'environment-model-type');add('environment:'+digest(model.config),model)
        return models
    def _context(self,model):
        cfg=model.config
        need(all(cfg[a]==self.config['native'][a] for a in ('actor','scope')) and cfg['purpose']==self.config['purpose'],'bp05-context')
    def _read(self,envelope,freeze,module):
        q=self._envelope(envelope);cuts=self._cuts(freeze,module)
        proof=dict(freeze_status='unknown',module_status='unknown',freeze=None,module=None,environment=None,cuts=cuts,issues=[],dependency_packages=copy.deepcopy(module['dependency_packages']) if module is not None else [],evidence_group=None if module is None else module['adapter'].group.binding())
        for label,bundle in (('freeze',freeze),('module',module)):
            if bundle is None:proof['issues'].append(label+'-missing');continue
            self._context(bundle['adapter'].model)
            if label=='freeze':self._context(bundle['model'])
            if label=='module' and bundle['adapter'].model._data is None:
                # A configured native owner with no assessment is known absence,
                # not a caller-positive projection or a malformed reader call.
                proof['issues'].append('module:missing-current-gate');continue
            try:
                if label=='freeze':
                    result=bundle['model'].consume(bundle['receipt'],q['now'],adapter=bundle['adapter'],
                        gate_receipt=bundle['gate_receipt'],sources=bundle['sources'],live=bundle['live'])
                else:result=bundle['adapter'].consume(bundle['receipt'],q['now'],bundle['sources'],**bundle['live'])
                status=result['status'];proof[label+'_status']='permit' if status in ('frozen','passed') else 'refuse' if status in ('rejected','failed') else 'unknown'
            except ERRORS as error:proof['issues'].append(label+':'+error.code)
            if label=='freeze':
                model=bundle['model']
                if model._decision is not None:proof['freeze']=model.resolve(model._decision)
            else:
                model=bundle['adapter'].model
                if model._result is not None:
                    loaded=g.documents(model._data['documents'],model.config['subject'],model.schemas)
                    proof['module']=dict(subject=copy.deepcopy(loaded[g.key(model.config['subject'])]),result=model.resolve(model._result),
                        definition=copy.deepcopy(model._data['definition']),receipt=copy.deepcopy(bundle['receipt']),dependencies=[copy.deepcopy(loaded[g.key(r)]) for r in loaded[g.key(model.config['subject'])]['content']['dependencies']])
                environments=list(bundle['live'].get('test_environments',()))
                if len(environments)==1:proof['environment']=copy.deepcopy(environments[0][0]._environment)
        # Any mutation of a native owner while its reader ran is a race, never proof.
        need(cuts==self._cuts(freeze,module),'reader-owner-race')
        self._join(envelope,proof)
        return proof
    def _join(self,envelope,proof):
        body=envelope['request']['data']['subject']['payload']
        need(proof['freeze_status']!='permit' or proof['freeze'] is not None,'freeze-proof-required')
        need(proof['module_status']!='permit' or proof['module'] is not None,'module-proof-required')
        if proof['freeze'] is not None:
            row=proof['freeze'];p=row['payload']
            need(row==k.record('kernel-freeze-decision',row['ref']['id'],p,row['ref']['revision']),'freeze-record')
            need(proof['freeze_status'] not in ('permit','refuse') or p['outcome']==('frozen' if proof['freeze_status']=='permit' else 'rejected'),'freeze-outcome')
            need(p['scope']==self.config['native']['scope'] and p['target_declaration']==s.target_declaration() and p['qualified_targets']==[],'freeze-context-targets')
            need(body['freeze']==alias('kernel-freeze-decision',row['ref']) and body['kernel']==alias('kernel-baseline',p['kernel']),'freeze-correspondence')
        if proof['module'] is not None:
            doc=proof['module']['subject'];p=doc['content'];result=proof['module']['result']
            group.check_binding(proof['evidence_group'])
            need(s.subject_ref(doc) in proof['evidence_group']['subjects'],'group-member-proof')
            reference=s.subject_ref(doc)
            g.verify_record(result,'gate-result',g.Schemas());definition=g.definition(proof['module']['definition'],g.Schemas())
            need(definition['gate']=='ModuleAdmissionGate' and result['ref']['owner']==definition['result_authority'] and result['payload']['definition']==proof['module']['definition']['ref'] and result['payload']['subject']==reference,'module-gate-record')
            need(proof['module_status'] not in ('permit','refuse') or result['payload']['outcome']==('passed' if proof['module_status']=='permit' else 'failed'),'module-outcome')
            need(p['public_profiles']==body['profiles']==[],'zero-public-profile-module')
            need(body['kernel']==alias('kernel-baseline',p['kernel']) and body['contract']==alias('contract-interface',p['contract']),'module-kernel-contract')
            need(body['freeze']==alias('kernel-freeze-decision',p['freeze']) and body['module_gate']==alias('module-admission-gate-result',result),'module-result-freeze')
            need(body['reviews']['evidence']==alias('evidence-bundle',result['payload']['bundle']),'module-evidence')
            if proof['environment'] is None:need(proof['module_status']=='unknown','assessment-environment')
            else:
                need(body['environment']==alias('environment-revision',proof['environment']) and p['test_scope']==typed_source('module-test-scope',proof['environment']),'assessment-environment')
            need(p['support']==typed_source('support-policy',body['support_policy']) and p['formal_scope']==typed_source('module-formal-scope',dict(actor=self.config['native']['actor'],scope=self.config['native']['scope'],purpose='formal')),'module-support-formal-scope')
            if envelope['module'] is not None:
                parsed=dependency.read_package(envelope['module'],body['package'])
                data=_manifest(envelope['module'],parsed);definition_row=parsed['definition']
                members=p['package'];need(len(members)==1 and members[0]['digest']=='sha256:'+hashlib.sha256(data).hexdigest() and members[0]['length']==len(data),'module-package-projection')
                need(p['definition']==typed_source('module-definition',definition_row),'module-definition-projection')
                bindings=parsed['bindings']['bindings']
                need(p['dependencies']==f.ordered([b['target_subject'] for b in bindings]),'exact-physical-dependencies')
                actual=proof['dependency_packages'];need(len(actual)==len(bindings),'dependency-proof-completeness')
                for target in actual:
                    need(type(target) is dict and set(target)=={'reference','proof'},'dependency-proof-shape')
                    dependency.package_proof_shape(target['proof'],target['reference'],f.m.Schemas())
                targets={c.key(x['reference']):x for x in actual}
                need(len(targets)==len(actual),'duplicate-dependency-proof')
                documents={s.ref_key(s.subject_ref(x)):x for x in proof['module']['dependencies']}
                need(len(documents)==len(bindings),'dependency-document-completeness')
                for binding in bindings:
                    target=targets.get(c.key(binding['target_package']))
                    need(target is not None and target['reference']==binding['target_package'],'dependency-native-target')
                    target_data=dependency.read_package(target['proof'],target['reference'])
                    need(not target_data['bindings']['bindings'],'leaf-dependency-profile')
                    need(target['reference']!=body['package'],'dependency-self-cycle')
                    doc=documents.get(s.ref_key(binding['target_subject']))
                    need(doc is not None and s.subject_ref(doc)==binding['target_subject'],'dependency-subject-target')
                    physical=doc['content'];encoded=_manifest(target['proof'],target_data)
                    need(physical['kernel']==p['kernel'] and physical['contract']==p['contract'] and physical['freeze']==p['freeze'],'dependency-frozen-inputs')
                    need(physical['definition']==typed_source('module-definition',target_data['definition']),'dependency-definition-projection')
                    need(physical['public_profiles']==[] and physical['dependencies']==[],'leaf-physical-profile')
                    members=physical['package']
                    need(len(members)==1 and members[0]['role']=='module-package' and members[0]['digest']=='sha256:'+hashlib.sha256(encoded).hexdigest() and members[0]['length']==len(encoded),'dependency-package-projection')

            if proof['freeze'] is not None:need(p['kernel']==proof['freeze']['payload']['kernel'] and p['freeze']==proof['freeze']['ref'],'same-frozen-kernel')
    def _pair(self,proof):
        if proof['freeze'] is not None and proof['module'] is not None:return digest([proof['freeze']['ref'],proof['module']['result']['ref']])
        return self._last_pair
    def _push(self,event):
        if type(event) is dict and event.get('kind')=='closed':
            need(set(event)=={'kind','now','reason'} and event['reason'] in ('capacity','current-proof'),'closure-shape')
            need(not self._closed and type(event['now']) is int and self._now<=event['now']<=9007199254740991,'closure-order')
            need(len(self._events)<24,'closure-budget')
            self._closed=True;self._receipt=None;self._now=event['now'];self._events.append(copy.deepcopy(event))
            need(bounds.within_state(self._view(),True),'closure-budget')
            return dict(status='closed',**NO_GRANTS)
        need(not self._closed,'owner-closed')
        need(type(event) is dict and event.get('kind') in ('observation','admission'),'event-kind')
        need(set(event)==({'kind','envelope','proof'} if event['kind']=='observation' else {'kind','envelope','receipt'}),'event-shape')
        q=self._envelope(event['envelope']);size=len(raw(event));need(len(self._events)<23 and self._bytes+size<=30*1024*1024,'history-limit')
        if event['kind']=='observation':
            row=event['proof'];p=row['payload'];need(set(p)=={'command','proof'} and p['command']==digest(event['envelope']),'observation-command')
            need(row==_observation(self.config,event['envelope'],p['proof']),'observation-digest')
            proof=p['proof'];need(set(proof)=={'freeze_status','module_status','freeze','module','environment','cuts','issues','dependency_packages','evidence_group'},'proof-shape')
            need(all(proof[a] in ('permit','refuse','unknown') for a in ('freeze_status','module_status')),'proof-status')
            self._join(event['envelope'],proof)
            for name,cut in proof['cuts'].items():
                old=self._seen.get(name)
                need(old is None or old['config']==cut['config'] and len(cut['journal'])>=len(old['journal']) and cut['journal'][:len(old['journal'])]==old['journal'],'owner-history-rollback')
            if c.key(row['ref']) in self._observations:
                need(row['ref']==self._receipt,'historical-proof-observation')
                return copy.deepcopy(self._observations[c.key(row['ref'])])
            for name,cut in proof['cuts'].items():
                self._seen[name]=copy.deepcopy(cut)
            pair=self._pair(proof)
            if pair is not None and 'unknown' in (proof['freeze_status'],proof['module_status']) and pair not in self._invalid:self._invalid.append(pair)
            self._last_pair=pair;self._receipt=copy.deepcopy(row['ref']);self._observations[c.key(row['ref'])]=copy.deepcopy(row);result=copy.deepcopy(row)
        else:
            old=self._applications.get(q['idempotency'])
            if old is not None:
                need(old['event']==event,'idempotency-conflict');return dict(copy.deepcopy(old['result']),fixture_admitted=False,fixture_denied=False,historical_replay=True)
            need(event['receipt']==self._receipt,'latest-proof-observation')
            row=self._observations.get(c.key(event['receipt']));need(row is not None and row['payload']['command']==digest(event['envelope']),'observation-command')
            proof=copy.deepcopy(row['payload']['proof'])
            if self._pair(proof) in self._invalid:
                proof['module_status']='unknown';proof['issues'].append('fixed-result-invalidated')
            self._owner._proofs[f.command_digest(self._owner.config_digest,q)]=proof
            result=self._owner.apply(event['envelope']);decision=self._owner._resolve(result['decision'])
            result=dict(result,**{a:b for a,b in NO_GRANTS.items() if a not in result})
            result['fixture_admitted']=decision['outcome']=='admitted';result['fixture_denied']=decision['outcome']=='denied'
            self._applications[q['idempotency']]=dict(event=copy.deepcopy(event),result=copy.deepcopy(result))
        self._events.append(copy.deepcopy(event));self._bytes+=size;self._now=q['now'];need(bounds.within_state(self._view()),'state-limit');return copy.deepcopy(result)
    def _close(self,now,error):
        if self._closed:return
        staged=copy.deepcopy(self);staged._push(dict(kind='closed',now=max(now,self._now),reason='capacity' if getattr(error,'code',None) in bounds.CAPACITY else 'current-proof'));self.__dict__=staged.__dict__
    def observe(self,envelope,*,freeze=None,module=None):
        self._integrity();q=self._envelope(envelope)
        try:
            proof=self._read(envelope,freeze,module);row=_observation(self.config,envelope,proof)
            staged=copy.deepcopy(self);result=staged._push(dict(kind='observation',envelope=copy.deepcopy(envelope),proof=row))
            staged._integrity()
        except Exception as error:self._close(q['now'],error);raise
        self.__dict__=staged.__dict__;return result
    def apply(self,envelope,receipt,*,freeze=None,module=None,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        self._owner.schemas.check(envelope,'envelope')
        event=dict(kind='admission',envelope=copy.deepcopy(envelope),receipt=copy.deepcopy(receipt))
        old=self._applications.get(envelope['request']['idempotency'])
        if old is not None:
            need(old['event']==event,'idempotency-conflict')
            return dict(copy.deepcopy(old['result']),fixture_admitted=False,fixture_denied=False,historical_replay=True)
        q=self._envelope(envelope)
        try:
            fresh=self._read(envelope,freeze,module);row=_observation(self.config,envelope,fresh)
        except Exception as error:self._close(q['now'],error);raise
        if row['ref']!=receipt or receipt!=self._receipt:
            self.observe(envelope,freeze=freeze,module=module);need(False,'new-proof-observation-required')
        before=copy.deepcopy(self._view());staged=copy.deepcopy(self)
        try:result=staged._push(event);staged._integrity()
        except Exception as error:
            if not isinstance(error,ERRORS) or error.code in bounds.CAPACITY:self._close(q['now'],error)
            raise
        need(bounds.within_state(self._view(),self._closed),'state-limit')
        need(f.same(before,self._view()),'admission-owner-race')
        if fail_at=='before_commit':raise f.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise f.SimulatedCrash(True)
        return result
    def resolve(self,ref):self._integrity();return self._owner.resolve(ref)
    def history(self):self._integrity();return copy.deepcopy(self._events)
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())


if __name__=='__main__':
    import sys,unittest
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_consumption.py');need(suite.countTestCases()>0,'fixtures-missing')
    result=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite);sys.exit(not result.wasSuccessful())
