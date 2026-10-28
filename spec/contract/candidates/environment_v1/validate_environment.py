#!/usr/bin/env python3
"""CT50 finite assessment-environment owner and consumer binding oracle."""
import argparse
import copy
import hashlib
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
s=launcher.load_checked('_ct50_subject',ROOT.parent/'subject_v1/validate_subject.py',
    'b4ed2fb2aa591dc3deba877abdc321d8d4fa5d3c9ff66f67306903ae8dd2b02c')
launcher.checked(ROOT.parent/'subject_v1/schemas/subject.schema.json',
    '33ea9a5bbab1b9552d7add0a06a93d9d397d4cda4d2d82a8a09e7922ec3133c1')
c,common,need,Rejection=s.c,s.common,s.need,s.Rejection
for name,sha in {'context':'74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope':'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor':'68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture':'65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}.items():
    launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
OWNER='BP05 Assessment Environment Authority'
ENCODING='veronica-ct50-environment-jcs-v1'
FACTS=dict(lineage='lineage-cut',contract='contract-revision',dependency_lock='dependency-lock-revision',
    baseline='application-baseline',integration='platform-integration',platform='platform-revision',
    toolchain='toolchain-revision',build='build-output',dependencies='locked-dependency',components='component-revision',
    configuration='configuration-revision',activation='formal-activation-set',isolation='isolation-policy',
    network='network-policy',file='file-policy',data='data-policy',resource_limits='resource-limit',
    resource_classes='resource-class',topology='topology-revision',failure_domains='failure-domain',
    clock='clock-interface',observation_interfaces='observation-interface',operational_owner='operational-owner')
PROJECTION_OWNERS={'test_admission':'BP02 Test Admission Authority','test_execution':'BP04 Execution Observation Authority',
    'requirements':'BP05 Witness Applicability Authority','comparison':'BP05 Witness Result Authority',
    'deployment_qualification':'BP05 Deployment Qualification Result Authority',
    'evaluation_profile':'BP05 Evaluation Authority','evaluation_execution':'BP05 Evaluation Authority'}
NO_GRANTS={**s.NO_GRANTS,'test_execution_authorized':False,'resources_granted':False,
    'configuration_activated':False,'qualification_issued':False}
SOURCE_SPEC=(
 ('11_ARCHITECTURE_ACCEPTANCE.md','270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2','## Closed Gate subject branches','## Gate definitions, applicability and results'),
 ('11_ARCHITECTURE_ACCEPTANCE.md','270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2','## Required adversarial cases',None),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Restricted test admission, qualification and formal governance','## Explicit initial public-target baseline'),
 ('10_KERNEL_WITNESS_AND_EVALUATION.md','29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803','## Independence and replacement proof','## Required negative architecture cases'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP05-002-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP05-002-R1 -->'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP00-004-R2 -->','<!-- ADR-CANONICAL-END:ADR-BP00-004-R2 -->'))


def check_source():
    rows=[]
    for name,sha,start,end in SOURCE_SPEC:
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode()
        need(raw.count(start)==1 and (end is None or raw.count(end)==1),'source-section')
        content=start+raw.split(start,1)[1]
        if end:content=content.split(end,1)[0]
        rows.append(dict(member=name,sha256=sha,start=start,end=end,content=content))
    need(common.read_json(ROOT/'catalog.json')==dict(revision=launcher.REVISION,sources=rows),'source-projection')


def inputs():
    hashes={}
    for name in ('run.py','validate_environment.py','schemas/environment.schema.json','catalog.json'):
        p=ROOT/name;need(not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file(),'contract-path')
        raw=p.read_bytes();need(len(raw)<=1048576,'contract-size');hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,blueprint_digest=s.BLUEPRINT_DIGEST,
        encoding=ENCODING,contract_digest=c.digest(hashes))


def refs(value):return s.refs(value,False)
def key(r):return s.ref_key(r)
def slot(r):return s.logical(r)
def ordered(rows):return s.ordered(rows)
def unique(rows):return s.unique(rows)
def digest(value):return s.digest_bytes(common.canonical_json(value))
def same(a,b):
    if type(a) is not type(b):return False
    if type(a) is dict:return set(a)==set(b) and all(same(a[k],b[k]) for k in a)
    if type(a) in (list,tuple):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/environment.schema.json')
        need(data.get('$schema')==common.DIALECT and data.get('$id')=='urn:veronica:ct50:unissued:environment','schema-identity')
        def inspect(x,field_map=False):
            if type(x) is dict:
                if not field_map:
                    need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                    if '$ref' in x:need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for k,y in x.items():inspect(y,not field_map and k in ('properties','$defs'))
            elif type(x) is list:
                for y in x:inspect(y)
        inspect(data);c.Draft202012Validator.check_schema(data)
        self.validator=c.Draft202012Validator(data,registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data)))
        self.lineage=c.reuse.Schemas()
    def check(self,value,name):
        common.json_value(value)
        def strict(x):
            need(type(x) is not float,'integer-only')
            if type(x) is dict:
                for k,v in x.items():
                    if k in ('scope','actor'):self.lineage.check(k,v)
                    if k in ('id','owner','owner_id','revision','idempotency') and type(v) is str:
                        common.identity_parts(['ct50',k,v]);need(v not in ('*','latest','current'),'implicit-identity')
                    strict(v)
            elif type(x) is list:
                for v in x:strict(v)
        strict(value);need(name in self.validator.schema['$defs'],'schema-definition')
        val=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+name})
        need(next(val.iter_errors(value),None) is None,'schema')


def canonical_environment(document,schemas=None):
    schemas=schemas or Schemas();schemas.check(document,'environment')
    p=document['content'];need(p['valid_from']<p['expires_at'],'environment-validity')
    for field,row in p['facts'].items():
        if row['state']=='known':unique(row['references']);unique(row['observations'])
    seen={}
    for r in refs(p):
        k=slot(r);need(k not in seen or seen[k]==r,'environment-source-conflict');seen[k]=r
    need(len(seen)<=128,'environment-source-limit')
    return common.canonical_json(document)


def environment_ref(document,schemas=None):
    raw=canonical_environment(document,schemas)
    return dict(kind='environment-revision',**document['identity'],digest=s.digest_bytes(raw))


def make_environment(identity,content,revision='1',schemas=None):
    d=dict(encoding=ENCODING,kind='EnvironmentRevision',identity=dict(owner=OWNER,id=identity,revision=revision),content=copy.deepcopy(content))
    environment_ref(d,schemas);return d


def record(kind,identity,payload,revision='1',owner=OWNER):
    need(kind in ('environment-disposition','environment-publication-intent','environment-assessment') or kind in ['environment-'+k.replace('_','-')+'-projection' for k in PROJECTION_OWNERS],'owned-kind')
    r=dict(kind=kind,owner=owner,id=identity,revision=revision)
    return dict(ref=dict(r,digest=digest(dict(encoding=ENCODING,identity=r,payload=payload))),payload=copy.deepcopy(payload))


def projection(name,identity,payload,revision='1',schemas=None):
    need(name in PROJECTION_OWNERS,'projection-kind');schemas=schemas or Schemas();schemas.check(payload,name)
    return record('environment-'+name.replace('_','-')+'-projection',identity,payload,revision,PROJECTION_OWNERS[name])


def verify_projection(name,row,schemas):
    schemas.check(row,'record');expected=projection(name,row['ref']['id'],row['payload'],row['ref']['revision'],schemas)
    need(row==expected,'projection-integrity-owner');return row['payload']


def command(config,request):return digest(dict(config=digest(config),request=request))
def required_sources(document,extra=()):
    rows={key(r):r for r in refs(document['content'])}
    for r in extra:
        k=key(r);need(k not in rows or rows[k]==r,'required-source-conflict');rows[k]=r
    need(len({slot(r) for r in rows.values()})==len(rows),'required-current-conflict')
    return ordered(list(rows.values()))


class SimulatedCrash(RuntimeError):
    def __init__(self,committed):self.committed=committed;super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas();self.schemas.check(config,'config');check_source();launcher.blueprint_check()
        need(config['inputs']==inputs(),'contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas());lineage.actor(config['actor']);lineage.scope(config['scope'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'],'actor-scope')
        self.config=copy.deepcopy(config);self._history=[];self._replays={};self._records={};self._documents={}
        self._head=None;self._environment=None;self._revoked=False;self._now=0;self._assessment=None
        self._bindings={};self._source_heads={};self._source_dispositions={};self._auth_claims={};self._auth_head=None
        need(type(history) in (list,tuple) and len(history)<=48,'history-limit')
        for e in history:
            n=len(self._history);self._execute(e);need(len(self._history)==n+1,'duplicate-history')
    def _view(self):return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):need(same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def history(self):self._integrity();return copy.deepcopy(self._history)
    def _known(self,r):
        old=self._bindings.get(key(r));need(old is None or old==r['digest'],'reference-rebind')
    def _bind(self,r):self._known(r);self._bindings[key(r)]=r['digest']
    def _store(self,row):
        r=row['ref'];self._bind(r);old=self._records.get(key(r));need(old is None or old==row,'record-conflict')
        self._records[key(r)]=copy.deepcopy(row);return copy.deepcopy(r)
    def _append(self,kind,payload,q):return self._store(record(kind,digest([kind,digest(self.config),q['idempotency']]),payload))
    def resolve(self,r):
        self._integrity();self.schemas.check(r,'ref');row=self._records.get(key(r))
        need(row is not None and row['ref']==r,'owned-reference');return copy.deepcopy(row['payload'])
    def document(self,r):
        self._integrity();return copy.deepcopy(self._document(r))
    def _document(self,r):
        self.schemas.check(r,'environment_ref');d=self._documents.get(key(r))
        need(d is not None and environment_ref(d,self.schemas)==r,'owned-environment');return d
    def _authorize(self,g,q):
        if g is None:return 'unknown'
        self.schemas.check(g,'authorization');r=g['source'];need(g['command']==command(self.config,q),'authorization-command')
        need(r['owner']=='BP03 Authorization Authority' and r['id']==self.config['owner_id'],'authorization-owner')
        claim=(g['command'],g['outcome']);old=self._auth_claims.get(key(r));need(old is None or old==claim,'authorization-equivocation')
        self._bind(r);self._auth_claims[key(r)]=claim
        stale=self._auth_head is not None and int(r['revision'])<int(self._auth_head['revision'])
        if not stale:self._auth_head=r
        need(g['valid_from']<g['expires_at'],'authorization-validity')
        return 'unknown' if stale or not g['valid_from']<=self._now<g['expires_at'] else g['outcome']
    def _cut(self,cut,document,extra):
        self.schemas.check(cut,'source_cut');er=environment_ref(document,self.schemas)
        need(cut['environment']==er,'cut-environment');unique(cut['rows'])
        required=required_sources(document,extra)
        need(ordered([x['required'] for x in cut['rows']])==required,'source-closure')
        need(cut['valid_from']<cut['expires_at'],'source-validity')
        timely=cut['observed_at']==self._now and cut['valid_from']<=self._now<cut['expires_at']
        state='current' if timely else 'unresolved'
        for row in cut['rows']:
            r=row['required'];actual=row['current'];need(row['issuer']==r['owner'],'source-issuer')
            need((row['state'] in ('current','revoked'))==(actual is not None),'source-state-shape')
            serial=int(row['serial']);claim=digest(dict(issuer=row['issuer'],current=actual,state=row['state']))
            previous=self._source_dispositions.get(slot(r))
            if previous is not None and serial==previous[0]:need(claim==previous[1],'source-disposition-equivocation')
            if previous is not None and serial<previous[0]:state='unresolved'
            learned=timely and (previous is None or serial>=previous[0])
            if learned:self._source_dispositions[slot(r)]=(serial,claim)
            self._known(r)
            if actual is not None and learned:
                need(slot(actual)==slot(r),'source-slot');self._known(actual)
                old=self._source_heads.get(slot(actual))
                if old is not None and int(actual['revision'])<int(old['revision']):state='unresolved'
                else:self._source_heads[slot(actual)]=copy.deepcopy(actual)
                self._bind(actual)
            if row['state'] in ('missing','unknown'):state='unresolved'
            elif row['state']=='revoked' or actual!=r:
                if state!='unresolved':state='invalid'
            if row['state']=='current':need(actual is not None,'current-source-missing')
        return state
    def _execute(self,e):
        self.schemas.check(e,'envelope');q=e['request'];action=q['action'];self.schemas.check(q['data'],action)
        old=self._replays.get(q['idempotency'])
        if old is not None:need(same(e,old['envelope']),'idempotency-payload-conflict');return copy.deepcopy(old['result'])
        need(len(self._history)<48,'history-limit')
        need(q['issuer']==OWNER and q['actor']==self.config['actor'] and q['scope']==self.config['scope'] and q['purpose']==self.config['purpose'],'request-binding')
        need(q['expected']==self._head,'expected-current');need(q['now']>=self._now,'clock-rollback');self._now=q['now']
        need(q['source_cut_digest']==(digest(e['source_cut']) if e['source_cut'] is not None else None),'request-source-cut')
        self._assessment=None;publication=None;assessment=None;status='unresolved';applied=False
        if action in ('create','replace'):
            d=q['data']['document'];r=environment_ref(d,self.schemas);p=d['content']
            need(r['id']==self.config['owner_id'] and p['scope']==self.config['scope'] and p['purpose']==self.config['purpose'],'environment-context')
            need((action=='create')==(self._environment is None),'expected-absence')
            need(int(r['revision'])==(int(self._environment['revision'])+1 if self._environment else 1),'environment-successor')
            self._known(r)
            for source in refs(p):self._known(source)
            authorization=self._authorize(e['authorization'],q)
            saved=(copy.deepcopy(self._bindings),copy.deepcopy(self._source_heads),copy.deepcopy(self._source_dispositions))
            current=self._cut(e['source_cut'],d,[])
            status='invalid' if authorization=='deny' or current=='invalid' else 'unresolved'
            if authorization=='permit' and current=='current' and p['valid_from']<=self._now<p['expires_at']:
                self._bind(r)
                for source in refs(p):self._bind(source)
                self._documents[key(r)]=copy.deepcopy(d);self._environment=r;self._revoked=False;applied=True;status='current'
            if not applied:self._bindings,self._source_heads,self._source_dispositions=saved
        elif action=='revoke':
            need(e['source_cut'] is None,'revocation-source-cut');need(q['data']['environment']==self._environment and not self._revoked,'revoke-current')
            self._document(self._environment);authorization=self._authorize(e['authorization'],q)
            status='invalid' if authorization=='deny' else 'unresolved'
            if authorization=='permit':self._bind(q['data']['reason']);self._revoked=True;applied=True;status='invalid'
        else:
            need(e['authorization'] is None,'inspection-not-authorization');r=q['data']['environment'];d=self._document(r)
            unique(q['data']['inputs']);current=self._cut(e['source_cut'],d,q['data']['inputs']);p=d['content']
            status=current
            if r!=self._environment or self._revoked:status='invalid'
            elif not p['valid_from']<=self._now<p['expires_at'] or any(row['state'] in ('unknown','unavailable') for row in p['facts'].values()):status='unresolved'
            assessment=self._append('environment-assessment',dict(environment=r,head=self._head,status=status,
                inputs=q['data']['inputs'],observed_at=self._now,expires_at=min(p['expires_at'],e['source_cut']['expires_at'])),q)
            self._assessment=assessment
        if applied:
            prior=self._head
            self._head=self._store(record('environment-disposition',self.config['owner_id'],dict(previous=prior,
                environment=self._environment,disposition='revoked' if self._revoked else 'current',request_digest=command(self.config,q)),
                str(int(prior['revision'])+1 if prior else 1)))
            publication=self._append('environment-publication-intent',dict(disposition=self._head,environment=self._environment,
                request_digest=command(self.config,q),delivery='untransported'),q)
        result=dict(head=self._head,environment=self._environment,applied=applied,status=status,publication=publication,
            assessment=assessment,**NO_GRANTS)
        self._history.append(copy.deepcopy(e));self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(e),result=copy.deepcopy(result))
        return copy.deepcopy(result)
    def apply(self,e,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        staged=copy.deepcopy(self);result=staged._execute(e)
        if fail_at=='before_commit':raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise SimulatedCrash(True)
        return result
    def assessment(self,r,environment,now,extra):
        self._integrity();self.schemas.check(now,'time');need(now>=self._now,'clock-rollback')
        p=self.resolve(r);need(r==self._assessment and p['environment']==environment and p['head']==self._head,'assessment-current')
        need(environment==self._environment and not self._revoked,'environment-current')
        admitted={common.canonical_json(x) for x in p['inputs']}
        need(all(common.canonical_json(x) in admitted for x in extra),'assessment-inputs')
        return p['status']=='current' and now==self._now==p['observed_at'] and now<p['expires_at']


def projection_refs(*rows):
    result={}
    for row in rows:
        for r in refs(row):
            need(key(r) not in result or result[key(r)]==r,'projection-reference-conflict');result[key(r)]=r
    return ordered(list(result.values()))


def test_binding(model,assessment,admission,execution,now):
    a=verify_projection('test_admission',admission,model.schemas);e=verify_projection('test_execution',execution,model.schemas)
    need(e['admission']==admission['ref'],'test-admission-binding')
    for field in ('implementation','environment','purpose','scope'):need(a[field]==e[field],'test-'+field)
    d=model.document(a['environment']);need(d['content']['usage']=='restricted-test','test-usage')
    need(a['scope']==d['content']['scope'] and a['purpose']==d['content']['purpose'],'test-context')
    ready=model.assessment(assessment,a['environment'],now,projection_refs(admission,execution))
    return dict(environment=a['environment'],implementation=a['implementation'],
        binding_status='matched' if ready and a['outcome']=='admitted' else 'unresolved',**NO_GRANTS)


def differences(left,right):
    a,b=left['content'],right['content'];result=[]
    for field in a:
        if field=='facts':result.extend('facts.'+k for k in a[field] if a[field][k]!=b[field][k])
        elif a[field]!=b[field]:result.append(field)
    return sorted(result)


def compare_environments(left,right,left_assessment,right_assessment,requirements,comparison,
                         left_admission,left_execution,right_admission,right_execution,now):
    schemas=left.schemas;rq=verify_projection('requirements',requirements,schemas);p=verify_projection('comparison',comparison,schemas)
    need(p['requirements']==requirements['ref'],'comparison-requirements')
    need(p['left_implementation']!=p['right_implementation'],'distinct-implementations')
    for side,admission,execution in (('left',left_admission,left_execution),('right',right_admission,right_execution)):
        need(p[side+'_admission']==admission['ref'] and p[side+'_execution']==execution['ref'],'comparison-test-binding')
        a=verify_projection('test_admission',admission,schemas)
        need(a['environment']==p[side+'_environment'] and a['implementation']==p[side+'_implementation'],'comparison-implementation-environment')
    a=left.document(p['left_environment']);b=right.document(p['right_environment'])
    need(a['content']['usage']==b['content']['usage']=='restricted-test','comparison-usage')
    need(p['differences']==differences(a,b),'complete-environment-differences')
    need(rq['required_conditions']==sorted(set(rq['required_conditions'])),'condition-order')
    need([row['condition'] for row in p['conditions']]==rq['required_conditions'],'required-comparison-closure')
    for row in p['conditions']:
        field=row['condition'];need(row['left_digest']==digest(a['content']['facts'][field]) and row['right_digest']==digest(b['content']['facts'][field]),'condition-content')
    extra=projection_refs(requirements,comparison)
    current=left.assessment(left_assessment,p['left_environment'],now,extra) and right.assessment(right_assessment,p['right_environment'],now,extra)
    l=test_binding(left,left_assessment,left_admission,left_execution,now)
    r=test_binding(right,right_assessment,right_admission,right_execution,now)
    current=current and l['binding_status']==r['binding_status']=='matched'
    outcomes=[row['outcome'] for row in p['conditions']]+[p['independence'],p['failure_coverage']]
    status='unresolved' if not current or 'unknown' in outcomes else ('incompatible' if 'incompatible' in outcomes else 'comparable')
    return dict(comparison_status=status,left_environment=p['left_environment'],right_environment=p['right_environment'],**NO_GRANTS)


def deployment_binding(model,assessment,deployment,evaluation,qualification,profile,execution,now):
    schemas=model.schemas
    need(deployment.get('branch')=='DeploymentRevision' and evaluation.get('branch')=='EvaluationSubjectRevision','deployment-subject-branch')
    dr=s.subject_ref(deployment);er=s.subject_ref(evaluation)
    d=deployment['content'];e=evaluation['content'];q=verify_projection('deployment_qualification',qualification,schemas)
    p=verify_projection('evaluation_profile',profile,schemas);x=verify_projection('evaluation_execution',execution,schemas)
    environment=d['environment'];need(e['deployment']==dr and q['deployment']==dr and p['deployment']==dr and x['deployment']==dr,'exact-deployment')
    need(x['evaluation']==er and x['profile']==profile['ref'] and e['profile']==p['profile'],'exact-evaluation')
    need(x['execution'] in e['execution_coverage'],'evaluation-execution-coverage')
    for row in (e,q,p,x):need(row['environment']==environment and row['formal_activation']==d['formal_activation'],'deployment-environment-activation')
    need(x['evidence_usage']=='deployment','test-evidence-relabel')
    document=model.document(environment);need(document['content']['usage']=='deployment','deployment-usage')
    activation=document['content']['facts']['activation']
    need(activation['state']=='known' and activation['references']==[d['formal_activation']['ref']],'environment-activation')
    extra=projection_refs(qualification,profile,execution)
    ready=model.assessment(assessment,environment,now,extra)
    return dict(environment=environment,binding_status='matched' if ready and q['outcome']=='passed' else 'unresolved',**NO_GRANTS)


if __name__=='__main__':
    import sys,json
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    sys.path.insert(0,str(ROOT/'tests'))
    from test_environment_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
