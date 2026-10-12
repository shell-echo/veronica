#!/usr/bin/env python3
"""CT43 finite semantic completion; independent from execution and accounting."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
PINS={'run.py':'a6b29834c2a02922d72c8436f6f85702967493a8957f6a8ec3e5379c08493a3f',
 'validate_transformation.py':'867be92c42484cd68899c4129f29c0ad43a7abcf347684691abf03717762ccd9',
 'schemas/transformation.schema.json':'2b8470a230ed3a42a9b2642165076f5b20bf3fd75762afd5450d97b05eaf7692',
 'catalog.json':'29af0fd8b83ef088f660fdaefe30d90e37f64000853458ea8961c1747b5b2d46'}
for name,sha in PINS.items():launcher.checked(ROOT.parent/'transformation_v1'/name,sha)
t=launcher.load_checked('_ct43_transformation',ROOT.parent/'transformation_v1/validate_transformation.py',PINS['validate_transformation.py'])
a,cap,c,common,need,Rejection=t.artifact,t.provider.cap,t.c,t.common,t.need,t.Rejection
OWNER='BP02-CapabilityOperation'
ROLE_OWNER=dict(authorization='BP03-Authorization',sources='BP03-Data',invocation='BP01-Execution',
 accounting='BP03-Accounting',semantics=OWNER,effects='BP04-Dispatch',cancellation='BP03-Authorization',transformation='BP02-Transformation')
NO_GRANTS={k:False for k in ('operation_authorized','invocation_created','work_dispatched','execution_terminal',
 'delivery_eligible','physical_delivery','cleanup_proven','usage_issued','accounting_closed','zero_usage',
 'credential_released','formal_admission','public_compatibility','platform_gate','contract_issued',
 'production_durability','deployment_approval','production_readiness','production_approval')}
UPSTREAM=t.Schemas()


def same(x,y):
    if type(x) is not type(y):return False
    if type(x) is dict:return len(x)==len(y) and all(k in y and same(v,y[k]) for k,v in x.items())
    if type(x) in (list,tuple):return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
    return x==y


def ordered(xs):return sorted(xs,key=common.canonical_json)
def command_digest(config,q):return c.digest([config,q])
def proof_cut(e):return t.fingerprint({k:e[k] for k in ('artifacts','transformation')})
def source_cut(sources):return c.digest(['ct43.source-cut',sources])
def producer_reference(revision):return dict(revision,kind='producer-operation')
def authority(role):
    owner=ROLE_OWNER[role]
    return dict(kind='input-authority',id=owner,revision='1',digest=c.digest(['ct43.protected-owner',owner]))


def labels(x):
    if type(x) is dict:
        if set(x)=={'kind','id','revision','digest'}:common.identity_parts(['ct43.fixture',x['kind'],x['id'],x['revision']])
        for k,v in x.items():
            if k in ('name','role','id','idempotency','owner_id','epoch','target','semantics','purpose','reason') and type(v) is str:
                common.identity_parts(['ct43.label',k,v]);need(v not in ('*','latest','current'),'implicit-identity')
            labels(v)
    elif type(x) is list:
        for v in x:labels(v)


def envelope_size(e):
    need(type(e) is dict and set(e)=={'request','guards','artifacts','transformation'},'envelope-shape')
    total=t.size_bound(dict(request=e['request'],guards=e['guards']))
    art=e['artifacts']
    if art is not None:
        need(type(art) is dict and set(art)=={'history','content','checks'},'artifact-proof-shape')
        need(type(art['history']) is list and len(art['history'])<=32 and type(art['checks']) is list and len(art['checks'])<=16,'artifact-proof-limit')
        UPSTREAM.artifact.check(art['content'],'database')
        total+=sum(len(common.canonical_json(x)) for x in [*art['content']['records'],art['content']['current'],art['content']['lineage']])
        for item in art['history']+art['checks']:
            UPSTREAM.artifact.check(item);total+=a.envelope_size(item)
    transform=e['transformation']
    if transform is not None:
        need(type(transform) is dict and set(transform)=={'history','revision','decision','consume'},'transformation-proof-shape')
        need(type(transform['history']) is list and 0<len(transform['history'])<=16,'transformation-proof-limit')
        for item in transform['history']+([] if transform['consume'] is None else [transform['consume']]):
            total+=t.size_bound(item)
    need(total<=24*1024*1024,'envelope-size')
    return total


def contract_inputs():
    hashes={}
    for name in ('run.py','validate_capability_completion.py','schemas/capability_completion.schema.json','catalog.json'):
        path=ROOT/name;need(not any(x.is_symlink() for x in (path,*path.parents)) and path.is_file(),'contract-path')
        raw=path.read_bytes();need(len(raw)<=1024*1024,'contract-size');hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
                contract_revision='ct43-unissued-capability-completion-v1',contract_digest=c.digest(hashes))


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/capability_completion.schema.json')
        need(data.get('$id')=='urn:veronica:ct43:unissued:capability-completion' and data.get('$schema')==common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x:need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for v in x.values():inspect(v)
            elif type(x) is list:
                for v in x:inspect(v)
        inspect(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
    def check(self,value,definition):
        if definition=='envelope':envelope_size(value)
        else:common.json_value(value)
        def strict(x):
            need(type(x) is not float,'integer-only')
            if type(x) is dict:
                for child in x.values():strict(child)
            elif type(x) is list:
                for child in x:strict(child)
        strict(value)
        need(definition in self.validator.schema['$defs'],'schema-definition')
        v=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(v.iter_errors(value),None) is None,'schema')
        labels(value if definition!='envelope' else dict(request=value['request'],guards=value['guards']))


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):self.committed=committed;super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas();self.schemas.check(config,'config')
        need(config['inputs']==contract_inputs(),'architecture-contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas());lineage.scope(config['scope']);lineage.actor(config['actor'])
        actor_scope=lineage.actor_scope(config['actor'])
        need(config['actor']['kind']=='tenant_principal' and config['scope']['kind'] in ('tenant','principal'),'finite-scope')
        need(all(actor_scope[k]==v for k,v in config['scope'].items() if k!='kind'),'actor-scope')
        capability=cap.Database(config['capability'],cap.Schemas());other=capability.lineage
        other.scope(config['scope'])
        need(all(same(lineage._records[k],other._records[k]) for k in lineage._records.keys() & other._records.keys()),'capability-lineage')
        need(not (lineage._records.keys() & other._retired or other._records.keys() & lineage._retired),'capability-retired-lineage')
        need(config['policy']['kind']=='capability-completion-governance' and config['clock']['kind']=='clock','config-kind')
        self.config=copy.deepcopy(config);self.config_digest=c.digest(config)
        self._records={};self._bindings={};self._history=[];self._replays={};self._head=None;self._now=0;self._bytes=0
        self._guard_heads={};self._sources={};self._source_outcomes={};self._source_subjects={};self._guard_verdicts={};self._input_cut=[]
        self._revision=None;self._operation=None;self._completion=None;self._identity=None
        self._artifact_history=[];self._content_records={};self._content_heads={};self._transformation_history=[]
        self._observations={};self._dispatch_history=[];self._pending=False;self._output_bindings={}
        for ref in c.walk_refs(config):self._bind(ref)
        need(type(history) in (list,tuple) and len(history)<=16,'history-limit')
        for e in history:
            before=len(self._history);self._execute(e);need(len(self._history)==before+1,'duplicate-history-command')
    def _view(self):return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def history(self):self._integrity();return copy.deepcopy(self._history)
    def resolve(self,ref,kind=None):self._integrity();return copy.deepcopy(self._resolve(ref,kind))
    def _resolve(self,ref,kind=None):
        self.schemas.check(ref,'ref');row=self._records.get(c.key(ref))
        need(row is not None and same(row['ref'],ref) and (kind is None or ref['kind']==kind),'owned-reference');return row['payload']
    def _bind(self,ref):
        self.schemas.check(ref,'ref');old=self._bindings.get(c.key(ref));need(old is None or old==ref['digest'],'reference-rebind');self._bindings[c.key(ref)]=ref['digest']
    def _store(self,row):
        self.schemas.check(row,'record');ref=row['ref']
        need(same(row,c.record(ref['kind'],ref['id'],row['payload'],ref['revision'])),'record-digest')
        for r in c.walk_refs(row):self._bind(r)
        old=self._records.get(c.key(ref));need(old is None or same(old,row),'record-conflict');self._records[c.key(ref)]=copy.deepcopy(row)
        need(len(self._records)<=1024,'fact-limit');return copy.deepcopy(ref)
    def _append(self,kind,body,q):return self._store(c.record(kind,c.digest(['ct43',self.config_digest,kind,q['idempotency']]),body))
    def _roles(self,q):
        roles=['authorization','sources','invocation','accounting']
        if q['action']!='revise':roles+=['semantics','effects','cancellation','transformation']
        return roles
    def source_subject(self,role,q):
        if role=='authorization':return dict(command=command_digest(self.config_digest,q))
        return dict(action=q['action'],data=q['data'],proof_cut=q['proof_cut'],actor=q['actor'],scope=q['scope'],purpose=q['purpose'])
    def _guards(self,e):
        q=e['request'];required=self._roles(q);verdicts={}
        for row in e['guards']:
            self.schemas.check(row['payload'],'guard');g=row['payload'];role=g['role'];need(role in required and role not in verdicts,'guard-role-closure')
            auth=authority(role);need(g['authority']==auth and g['issuer']==auth['id'],'guard-owner')
            need(g['config_digest']==self.config_digest and g['command_digest']==command_digest(self.config_digest,q) and g['purpose']==q['purpose'],'guard-binding')
            head=self._guard_heads.get(role)
            need(g['previous']==head and row['ref']['kind']=='capability-completion-input' and row['ref']['id']==c.digest(['ct43.input',self.config_digest,role])
                 and int(row['ref']['revision'])==(int(head['revision'])+1 if head else 1),'guard-current-chain')
            source=g['source'];need(source['kind']=='completion-'+role+'-input' and source['id']==c.digest(['ct43.source',self.config_digest,role]),'source-identity')
            need(g['observed_at']<g['expires_at'],'guard-validity')
            key=(role,c.key(source));subject=self.source_subject(role,q);known=self._source_subjects.get(key)
            need(known is None or same(known,subject),'source-subject-rebind');self._source_subjects[key]=copy.deepcopy(subject)
            known=self._source_outcomes.get(c.key(source));prior=self._sources.get(role);need(known is None or known==g['outcome'],'source-equivocation')
            stale=prior is not None and int(source['revision'])<int(prior['revision'])
            verdicts[role]='unknown' if stale or not g['observed_at']<=self._now<g['expires_at'] else g['outcome']
            self._store(row);self._guard_heads[role]=row['ref'];self._source_outcomes[c.key(source)]=g['outcome']
            if not stale:self._sources[role]=source
        for role in required:verdicts.setdefault(role,'unknown')
        self._guard_verdicts=verdicts
        return all(x=='permit' for x in verdicts.values())
    def _surface(self,surface):
        db=cap.Database(self.config['capability'],cap.Schemas());ns=cap.compound(db,surface)
        db.lineage.contraction(cap.scope(db,ns['scope'])['value'],self.config['scope'])

    def _artifacts(self,proof):
        if proof is None:return None
        history=proof['history'];need(len(history)>=len(self._artifact_history) and same(history[:len(self._artifact_history)],self._artifact_history),'artifact-history-rollback')
        model=a.Model(history,UPSTREAM.artifact);db=a.Database(proof['content'],UPSTREAM.artifact)
        need(same(proof['content']['lineage'],self.config['lineage']),'artifact-lineage');need(all(x['ref']['kind']=='source' for x in db.data['records']),'content-domain')
        model.continuity(db)
        records={c.key(row['ref']):row for row in db.data['records']}
        for key,row in self._content_records.items():need(same(records.get(key),row),'content-history-omission')
        for key,head in self._content_heads.items():need(key in db.current and int(db.current[key]['revision'])>=int(head['revision']),'content-current-rollback')
        for r in c.walk_refs(proof):self._bind(r)
        for row in db.data['records']:
            p=row['payload'];old=model._source_bindings.get(c.key(p['source']))
            need(old is None or same(old,{k:v for k,v in p.items() if k!='previous'}),'source-content-rebind')
        self._artifact_history=copy.deepcopy(history);self._content_records=copy.deepcopy(records);self._content_heads=copy.deepcopy(db.current)
        return model,db
    def _source(self,ref,pair):
        model,db=pair
        if ref['kind']=='artifact-revision':return model.source_for(db,ref,self.config['scope'],True)[2]
        source=db.resolve(ref,'source',current=True);need(source['scope']==self.config['scope'],'source-scope');return source
    def _operation_body(self,body,pair,creation=False):
        self.schemas.check(body,'operation_body');need(body['scope']==self.config['scope'],'operation-scope');self._surface(body['surface'])
        need(body['source_cut']==source_cut(body['sources']) and len({c.key(x) for x in body['sources']})==len(body['sources']),'source-cut')
        need(body['omissions']==[x for x in body['sources'] if x in body['omissions']] and len({c.key(x) for x in body['omissions']})==len(body['omissions']),'omission-order')
        need((body['lossiness']=='lossy')==(body['loss_reason'] is not None) and (not body['omissions'] or body['lossiness']=='lossy'),'loss-declaration')
        targets=body['targets'];need(len({x['name'] for x in targets})==len(targets) and body['no_output']==(not targets),'output-requirement')
        need(not targets or any(x['required'] for x in targets),'required-target')
        need(not targets or body['sources'],'output-source-required')
        for field,kind in dict(invocation='capability-invocation',authorization='operation-authorization',accounting='accounting-operation',completion='completion-semantics').items():need(body[field]['kind']==kind,'operation-reference-kind')
        need((body['mode']=='transformation')==(body['transformation'] is not None),'transformation-mode')
        if body['transformation'] is not None:need(body['transformation']['kind']=='transformation-revision','transformation-kind')
        if pair is None:return not body['sources'] and not targets
        sources=[self._source(x,pair) for x in body['sources']]
        if creation:
            for target in targets:
                need(pair[0]._versions.get(a.artifact_id(self.config['scope'],target['name']))==target['previous'],'target-expected-current')
        return True
    def _transformation(self,proof,body,deciding=False):
        if proof is None:return None
        need(body['mode']=='transformation','unexpected-transformation-proof')
        history=proof['history'];need(len(history)>=len(self._transformation_history) and same(history[:len(self._transformation_history)],self._transformation_history),'transformation-history-rollback')
        model=t.Model(history,UPSTREAM);revision=proof['revision'];need(revision==body['transformation'] and model._heads.get(revision['id'])==revision,'transformation-current')
        for ref in c.walk_refs(proof):self._bind(ref)
        rp=model.resolve(revision,'transformation-revision');intent=rp['intent']
        need(rp['scope']==self.config['scope'] and rp['purpose']==self.config['purpose'],'transformation-context')
        need(all(history[-1]['request'][k]==self.config[k] for k in ('actor','scope','purpose')),'transformation-actor')
        mapping=dict(surface='surface',semantics='semantics',sources='sources',omissions='omissions',lossiness='lossiness',loss_reason='loss_reason')
        need(all(same(body[k],intent[v]) for k,v in mapping.items()),'transformation-intent')
        need([{k:v for k,v in target.items() if k!='eligibility_required'} for target in body['targets']]==intent['targets'],'transformation-targets')
        decision=proof['decision'];need(decision==model._decisions.get(c.key(revision)),'transformation-decision-current')
        self._transformation_history=copy.deepcopy(history)
        if not deciding:return model,None
        if decision is None:return None
        completion=model.resolve(decision,'completion')
        if completion['outcome']=='completed':
            need(proof['consume'] is not None,'transformation-consume-missing');q=proof['consume']['request']
            need(q['revision']==revision and q['decision']==decision and all(q[k]==self.config[k] for k in ('actor','scope','purpose')),'transformation-consume-binding')
            model.consume(proof['consume'])
        else:need(proof['consume'] is None,'unexpected-transformation-consume')
        return model,completion
    def _outputs(self,body,revision,outputs,pair,checks):
        names=[x['target'] for x in outputs];targets=body['targets']
        need(len(names)==len(set(names)) and names==[x['name'] for x in targets if x['name'] in names],'output-order')
        if pair is None:
            need(not outputs and not checks,'output-proof-missing')
            return not targets
        model,db=pair
        lineage=ordered(list({c.key(r):r for s in [self._source(x,pair) for x in body['sources']] for r in s['lineage']}.values()))
        complete=all(x['name'] in names for x in targets if x['required']) and not any(x['partial'] for x in outputs)
        supplied={}
        for check in checks:
            q=check['request'];need(q['subject']['kind']=='artifact-revision' and c.key(q['subject']) not in supplied,'eligibility-check-duplicate')
            need(all(q[k]==self.config[k] for k in ('actor','scope','purpose')),'eligibility-check-context')
            actual={k:v for k,v in check['database'].items() if k!='records' and k!='current'}
            need(actual=={'lineage':self.config['lineage']},'eligibility-check-lineage')
            for field in ('records','current'):
                filtered=[x for x in check['database'][field] if (x['ref'] if field=='records' else x)['kind']!='predicate']
                need(same(filtered,db.data[field]),'eligibility-content-cut')
            supplied[c.key(q['subject'])]=check
        used=set()
        for target in targets:
            if target['name'] not in names:need(model._versions.get(a.artifact_id(self.config['scope'],target['name']))==target['previous'],'target-expected-current')
        for out in outputs:
            target=next(x for x in targets if x['name']==out['target']);version,obj,source=model.source_for(db,out['subject'],self.config['scope'],True)
            need(obj['name']==target['name'] and version['previous']==target['previous'] and model._versions.get(version['artifact']['id'])==out['subject'],'output-target-current')
            need(version['lineage']==lineage,'output-lineage')
            producer=body['transformation'] if body['mode']=='transformation' else revision
            need(source['producer']==producer_reference(producer),'output-producer')
            need(version['declared_media']==target['media'] and version['observed_media'] in (None,target['media']),'output-representation')
            need(out['source_order']==[x for x in body['sources'] if x not in body['omissions']] and out['omissions']==body['omissions'] and out['lossiness']==body['lossiness'],'output-obligations')
            prior=self._output_bindings.get(c.key(out['subject']));need(prior is None or same(prior,out),'partial-output-rebind');self._output_bindings[c.key(out['subject'])]=copy.deepcopy(out)
            if target['eligibility_required']:
                check=supplied.get(c.key(out['subject']))
                if check is None:complete=False
                else:model.consume(check);used.add(c.key(out['subject']))
        need(used==set(supplied),'unexpected-eligibility-check')
        return complete
    def _semantic(self,rows,body,revision,outputs):
        prior=self._observations.get(c.key(revision),[])
        need(len(rows)>=len(prior) and same(rows[:len(prior)],prior),'semantic-history-rollback')
        finals=set()
        for row in rows:
            self.schemas.check(row['payload'],'observation');p=row['payload'];need(row['ref']['kind']=='capability-semantic-observation','semantic-observation-kind')
            need(p['operation']==revision and all(p[k]==body[k] for k in ('semantics','source_cut','completion')),'semantic-observation-subject')
            self._store(row)
            if p['conclusion']!='unknown':finals.add((p['conclusion'],p['output_cut']))
        need(len({c.key(x['ref']) for x in rows})==len(rows),'duplicate-observation')
        self._observations[c.key(revision)]=copy.deepcopy(rows)
        if len(finals)!=1:return 'unresolved'
        conclusion,cut=next(iter(finals))
        if cut!=c.digest(outputs):return 'unresolved'
        return dict(satisfied='completed',failed='failed',cancelled='cancelled')[conclusion]
    def _dispatch(self,rows,body,revision):
        prior=self._dispatch_history;need(len(rows)>=len(prior) and same(rows[:len(prior)],prior),'dispatch-history-rollback')
        previous=None
        for number,row in enumerate(rows,1):
            p=row['payload'];self.schemas.check(p,'dispatch')
            need(row['ref']['kind']=='capability-normalized-outcome' and row['ref']['id']==c.digest(['ct43.dispatch',body['invocation']]) and row['ref']['revision']==str(number),'dispatch-identity')
            need(p['previous']==previous and p['invocation']==body['invocation'] and p['scope']==self.config['scope'],'dispatch-chain')
            need(p['observed_at']<p['expires_at'],'dispatch-validity')
            need(p['disposition']!='possibly_dispatched' or (p['outcome']=='unknown' and p['effects']=='unknown'),'dispatch-combination')
            need(p['disposition']!='not_dispatched' or p['outcome']!='succeeded','dispatch-combination')
            self._store(row);previous=row['ref']
            if number>len(prior) and (p['disposition']=='possibly_dispatched' or p['effects']=='unknown'):self._pending=True
        self._dispatch_history=copy.deepcopy(rows)
        if not rows:return False
        p=rows[-1]['payload'];need(p['operation']==revision,'dispatch-operation')
        fresh=p['observed_at']<=self._now<p['expires_at']
        if p['reconciliation'] is not None:
            need(p['reconciliation']['kind']=='dispatch-reconciliation-record','reconciliation-kind')
            key=c.key(p['reconciliation']);payload=dict(operation=revision,invocation=body['invocation'],outcome=p['outcome'],effects=p['effects'],previous=p['previous'])
            # Reconciliation refs are protected external identities, not CT43-issued facts.
            bound=self._output_bindings.get(key);need(bound is None or same(bound,payload),'reconciliation-rebind');self._output_bindings[key]=copy.deepcopy(payload)
            if fresh and p['effects']=='converged' and self._guard_verdicts['effects']=='permit':self._pending=False
        return fresh and p['effects']=='converged' and p['disposition']!='possibly_dispatched' and not self._pending
    def _cancel(self,row,body,revision):
        if row is None:return False
        p=row['payload'];self.schemas.check(p,'cancellation');need(row['ref']['kind']=='capability-cancellation-authorization','cancellation-kind')
        need(p['operation']==revision and p['invocation']==body['invocation'] and p['scope']==self.config['scope'],'cancellation-subject')
        need(p['observed_at']<p['expires_at'],'cancellation-validity');self._store(row)
        return p['outcome']=='authorized' and p['observed_at']<=self._now<p['expires_at'] and self._guard_verdicts['cancellation']=='permit'

    def _revise(self,e):
        q=e['request'];d=q['data'];row=d['operation'];body=row['payload']
        need(row['ref']['kind']=='capability-operation-revision' and row['ref']['id']==self.config['owner_id'],'operation-identity')
        need(d['previous']==self._revision and int(row['ref']['revision'])==(int(self._revision['revision'])+1 if self._revision else 1),'operation-predecessor')
        permitted=self._guards(e);pair=self._artifacts(e['artifacts']);complete=self._operation_body(body,pair,True)
        identity={k:body[k] for k in ('scope','invocation','accounting','semantics','mode')}
        identity['transformation_identity']=None if body['transformation'] is None else list(c.slot(body['transformation']))
        need(self._identity is None or same(self._identity,identity),'semantic-operation-drift');self._identity=copy.deepcopy(identity)
        transform=self._transformation(e['transformation'],body)
        if body['mode']=='transformation' and transform is None:complete=False
        if e['artifacts'] is not None:need(not e['artifacts']['checks'],'unexpected-revision-eligibility')
        self._store(row);self._revision=row['ref']
        outcome='recorded' if permitted and complete else 'unresolved'
        if outcome=='recorded':self._operation=row['ref'];self._completion=None
        return self._append('capability-operation-decision',dict(issuer=OWNER,actor=q['actor'],scope=q['scope'],purpose=q['purpose'],
            request_digest=command_digest(self.config_digest,q),outcome=outcome,operation=row['ref'],previous=d['previous'],inputs=self._input_cut),q)
    def _decide(self,e):
        q=e['request'];d=q['data'];revision=d['operation'];need(revision==self._operation and revision is not None,'operation-current')
        need(d['previous']==self._completion,'completion-predecessor');body=self._resolve(revision,'capability-operation-revision')
        permitted=self._guards(e);pair=self._artifacts(e['artifacts']);sources=self._operation_body(body,pair)
        outputs=self._outputs(body,revision,d['outputs'],pair,[] if e['artifacts'] is None else e['artifacts']['checks'])
        semantic=self._semantic(d['observations'],body,revision,d['outputs']) if body['mode']=='generic' else 'unresolved'
        effects=self._dispatch(d['dispatch'],body,revision);cancel=self._cancel(d['cancellation'],body,revision)
        transform=self._transformation(e['transformation'],body,True)
        referenced=None
        if body['mode']=='transformation':
            need(not d['observations'],'competing-transformation-writer')
            if transform is not None:
                _,completion=transform;need(same(d['outputs'],completion['outputs']),'transformation-output-cut');semantic=completion['outcome'];referenced=e['transformation']['decision']
        if not permitted or not sources:semantic='unresolved'
        if semantic=='completed' and (not outputs or not effects):semantic='unresolved'
        if semantic=='cancelled' and (not cancel or not effects):semantic='unresolved'
        result=dict(issuer=OWNER,actor=q['actor'],scope=q['scope'],purpose=q['purpose'],request_digest=command_digest(self.config_digest,q),
                    operation=revision,previous=self._completion,inputs=copy.deepcopy(self._input_cut),outcome=semantic,
                    outputs=copy.deepcopy(d['outputs']),observations=[x['ref'] for x in d['observations']],
                    dispatch=d['dispatch'][-1]['ref'] if d['dispatch'] else None,cancellation=d['cancellation']['ref'] if d['cancellation'] else None,
                    transformation_completion=referenced,source_cut=body['source_cut'],proof_cut=q['proof_cut'])
        if q['action']=='consume':
            need(d['completion']==self._completion and self._completion is not None,'completion-current')
            current=self._resolve(self._completion,'capability-completion-decision')
            result['outcome']='conformant' if semantic=='completed' and current['outcome']=='completed' and same(current['outputs'],d['outputs']) and current['transformation_completion']==referenced else 'unresolved'
            result['completion']=self._completion
            return self._append('capability-completion-consumption',result,q)
        decision=self._append('capability-completion-decision',result,q);self._completion=decision;return decision
    def _execute(self,e):
        self.schemas.check(e,'envelope');q=e['request'];self.schemas.check(q['data'],q['action'])
        need(q['inputs']==ordered([dict(role=x['payload']['role'],source=x['payload']['source']) for x in e['guards']]),'request-input-cut')
        need(q['proof_cut']==proof_cut(e),'proof-cut-binding')
        old=self._replays.get(q['idempotency'])
        if old is not None:need(same(e,old['envelope']),'idempotency-payload-conflict');return copy.deepcopy(old['result'])
        size=envelope_size(e);need(len(self._history)<16 and self._bytes+size<=64*1024*1024,'history-limit')
        for k in ('actor','scope','purpose','policy','clock','epoch'):need(same(q[k],self.config[k]),'request-binding')
        need(q['expected']==self._head,'expected-current');need(q['now']>=self._now,'clock-rollback');self._now=q['now']
        for ref in c.walk_refs(q):self._bind(ref)
        self._input_cut=ordered([x['ref'] for x in e['guards']])
        decision=self._revise(e) if q['action']=='revise' else self._decide(e)
        publication=self._append('capability-completion-publication-intent',dict(issuer=OWNER,decision=decision,request_digest=command_digest(self.config_digest,q),delivery='untransported'),q)
        self._head=self._append('capability-completion-command',dict(config=self.config_digest,previous=self._head,request=q,inputs=self._input_cut,decision=decision,publication=publication),q)
        result=dict(current=self._head,decision=decision,publication=publication,**NO_GRANTS)
        self._history.append(copy.deepcopy(e));self._bytes+=size;self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        return copy.deepcopy(result)
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit':raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise SimulatedCrash(True)
        return result
    def status(self):
        self._integrity();return copy.deepcopy(dict(operation=self._operation,completion=self._completion,now=self._now,**NO_GRANTS))


SOURCE_SPEC = (('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Scope and authority', '## Module content and installation'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Generic capability semantic completion', '## Restricted test admission, qualification and formal governance'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability Port/Profile identity', '## Compatible evolution'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability scope binding', '## Provider definition external service and binding references'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Artifact identity lineage lifecycle and eligibility', '## Skill package content identity and classification'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Information layers'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Execution boundary', '## Multi-agent and control boundary'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '### Termination, cancellation and recovery races', '### Required execution-state cases'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Accounting authority map', '## Platform technical operation and source observation'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Settlement scope, closure, and finalization', '## BusinessApplication evidence boundary'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Dispatch knowledge and external side effects', '## Resource lifecycle, Lease, fencing, and time'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02R3-002-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP02R3-002-R1 -->'))


def check_source():
    rows=[]
    for name,sha,start,end in SOURCE_SPEC:
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        content=start+raw.split(start,1)[1].split(end,1)[0]
        rows.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')==dict(revision=launcher.REVISION,sources=rows),'source-projection-drift')


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    check_source();sys.path.insert(0,str(ROOT/'tests'))
    from test_capability_completion_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
