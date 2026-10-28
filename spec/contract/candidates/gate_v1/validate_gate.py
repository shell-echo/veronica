#!/usr/bin/env python3
"""CT51 finite Gate catalog, conditional assessment and result owner oracle."""
import copy
import hashlib
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
e=launcher.load_checked('_ct51_environment',ROOT.parent/'environment_v1/validate_environment.py','7a01a835f4ee890b5bea3b6cabae15dfffc5c81aaa3737a280898cf59a00c381')
launcher.checked(ROOT.parent/'environment_v1/schemas/environment.schema.json','58da6a223338a99fa78a34efcaf86ee312e46482e40a9feeece69af0a976e047')
s,c,common,need,Rejection=e.s,e.c,e.common,e.need,e.Rejection
ENCODING='veronica-ct51-gate-jcs-v1'
MAX_FRAME_BYTES=4194304
DEFINITION_OWNER='BP05 Gate Definition Authority'
APPLICABILITY_OWNER='BP05 Gate Applicability Authority'
TRUST_OWNER='BP05 Evidence Trust Authority'
NO_GRANTS={**e.NO_GRANTS,'gate_result_issued':False,'freeze_eligible':False}
# These group names partition the accepted catalog row; predicate definitions remain owner inputs.
CATALOG={
 'ContractArtifactGate':('ContractRevision',[],['blueprint-trace','encoding','conformance','compatibility']),
 'ApplicationDependencyLockGate':('ApplicationDependencyLockRevision',['ContractArtifactGate'],['source','license','supply-chain','security','upgrade-exit']),
 'ApplicationBaselineGate':('ApplicationBaselineRevision',['ContractArtifactGate','ApplicationDependencyLockGate'],['components','resources-errors-cleanup','dependency-consumption']),
 'PlatformIntegrationGate':('PlatformIntegrationRevision',['ContractArtifactGate','ApplicationDependencyLockGate','ApplicationBaselineGate'],['kernel-witness','cross-owner-composition']),
 'ExtensionFreezeGate':('ExtensionQualificationSubjectRevision',[],['target-declaration','qualified-pairs','target-witness']),
 'ReliabilityGate':('KernelBaselineRevision',['PlatformIntegrationGate'],['reliability-profile','recovery-operability','repeated-failure','resource-cleanup']),
 'SecurityGate':('KernelBaselineRevision',['PlatformIntegrationGate'],['security-data-authorization','cross-lineage-content-credential']),
 'CompatibilityEvolutionGate':('KernelBaselineRevision',['PlatformIntegrationGate'],['identity-encoding','negative-evolution','support-rollback','predecessor-migration']),
 'KernelFreezeGate':('KernelBaselineRevision',['ContractArtifactGate','ApplicationDependencyLockGate','ApplicationBaselineGate','PlatformIntegrationGate','ExtensionFreezeGate','ReliabilityGate','SecurityGate','CompatibilityEvolutionGate'],['target-support-upgrade','evidence-closure']),
 'ModuleAdmissionGate':('ModulePackageRevision',[],['frozen-kernel-contract','target-compatibility','source-license-security-isolation','upgrade','admitted-tests']),
 'DeploymentQualificationGate':('DeploymentRevision',[],['frozen-kernel','formal-activation','environment-operations','capacity-failure-backup-rollback']),
 'EvaluationGate':('EvaluationSubjectRevision',['DeploymentQualificationGate'],['activation-profile','quality-correctness','latency-cost','intervention-operability']),
 'ProductionReadinessGate':('DeploymentRevision',['DeploymentQualificationGate','EvaluationGate'],['evaluation-satisfied','formal-activation','reliability-security','operations','rollback-recovery'])}
SOURCE_SPEC=(
 ('11_ARCHITECTURE_ACCEPTANCE.md','270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2','## Closed Gate subject branches',None),
 ('12_EXTENSION_AND_KERNEL_FREEZE.md','e9ee3c4ee353b1325493dc35939773d41c6d7c20be49682b805ced1ddfc6b8cb','## Exact freeze-input matrix','## Freeze decision and public activation'),
 ('12_EXTENSION_AND_KERNEL_FREEZE.md','e9ee3c4ee353b1325493dc35939773d41c6d7c20be49682b805ced1ddfc6b8cb','## Compatibility and support commitments',None),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP00-004-R2 -->','<!-- ADR-CANONICAL-END:ADR-BP00-004-R2 -->'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP05-002-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP05-004-R1 -->'))


def check_source():
    rows=[]
    for name,sha,start,end in SOURCE_SPEC:
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode();need(raw.count(start)==1 and (end is None or raw.count(end)==1),'source-section')
        text=start+raw.split(start,1)[1]
        if end:text=text.split(end,1)[0]
        rows.append(dict(member=name,sha256=sha,start=start,end=end,content=text))
    need(common.read_json(ROOT/'catalog.json')==dict(revision=launcher.REVISION,sources=rows),'source-projection')


def canonical(value):
    """Reuse admitted JCS with a bounded multi-frame envelope, not a new serializer."""
    size=0;active=set()
    def walk(x,depth):
        nonlocal size
        need(depth<=96,'depth-limit');size+=1;need(size<=MAX_FRAME_BYTES,'frame-limit')
        if type(x) in (dict,list):
            need(id(x) not in active,'cyclic-input');active.add(id(x))
            if type(x) is dict:
                for k,v in x.items():need(type(k) is str,'json-key');walk(k,depth+1);walk(v,depth+1)
            else:
                for v in x:walk(v,depth+1)
            active.remove(id(x))
        else:
            common.json_value(x);need(type(x) is not float,'integer-only')
            if type(x) is str:size+=len(common.text_bytes(x))
        need(size<=MAX_FRAME_BYTES,'frame-limit')
    walk(value,0);raw=common.rfc8785.dumps(value);need(len(raw)<=MAX_FRAME_BYTES,'frame-limit');return raw


def digest(value):return s.digest_bytes(canonical(value))
def ordered(rows):return sorted(rows,key=canonical)
def unique(rows):need(rows==ordered(rows) and len({canonical(x) for x in rows})==len(rows),'ordered-unique')
def key(r):return s.ref_key(r)
def slot(r):return s.logical(r)
def refs(value):return [*s.refs(value,False),*s.refs(value,True)]
def fold(values):return 'unresolved' if 'unresolved' in values else ('failed' if 'failed' in values else 'passed')
def inputs():
    hashes={}
    for name in ('run.py','validate_gate.py','schemas/gate.schema.json','catalog.json'):
        path=ROOT/name;need(path.is_file() and not any(p.is_symlink() for p in (path,*path.parents)),'contract-path')
        raw=path.read_bytes();need(len(raw)<=1048576,'contract-size');hashes[name]=hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,blueprint_digest=s.BLUEPRINT_DIGEST,encoding=ENCODING,contract_digest=digest(hashes))


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/gate.schema.json')
        need(data.get('$schema')==common.DIALECT and data.get('$id')=='urn:veronica:ct51:unissued:gate','schema-identity')
        def inspect(x,fields=False):
            if type(x) is dict:
                if not fields:
                    need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                    if '$ref' in x:need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for k,v in x.items():inspect(v,not fields and k in ('properties','$defs'))
            elif type(x) is list:
                for v in x:inspect(v)
        inspect(data);c.Draft202012Validator.check_schema(data)
        self.validator=c.Draft202012Validator(data,registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data)))
        self.lineage=c.reuse.Schemas();self.subject=s.Schemas()
    def check(self,value,name):
        canonical(value)
        def strict(x):
            if type(x) is dict:
                for k,v in x.items():
                    if k in ('id','owner','owner_id','revision','idempotency','result_authority') and type(v) is str:
                        common.identity_parts(['ct51',k,v]);need(v not in ('*','latest','current'),'implicit-identity')
                    strict(v)
            elif type(x) is list:
                for v in x:strict(v)
        strict(value);need(name in self.validator.schema['$defs'],'schema-definition')
        val=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+name})
        need(next(val.iter_errors(value),None) is None,'schema')
        context=value if name in ('config','request') else value['request'] if name=='envelope' else None
        if context is not None:
            for field in ('actor','scope'):self.lineage.check(field,context[field])


def record(kind,owner,identity,payload,revision='1'):
    identity=dict(kind=kind,owner=owner,id=identity,revision=revision)
    return dict(ref=dict(identity,digest=digest(dict(encoding=ENCODING,identity=identity,payload=payload))),payload=copy.deepcopy(payload))


def verify_record(row,kind,schemas):
    schemas.check(row,'record');r=row['ref'];need(r['kind']==kind,'record-kind')
    need(row==record(kind,r['owner'],r['id'],row['payload'],r['revision']),'record-digest')
    return row['payload']


def make_definition(identity,payload,revision='1',schemas=None):
    schemas=schemas or Schemas();schemas.check(payload,'definition')
    gate=payload['gate'];branch,preds,groups=CATALOG[gate]
    need(payload['subject_branch']==branch and payload['predecessor_gates']==preds,'catalog-branch-predecessors')
    need(payload['blueprint']==s.blueprint(),'accepted-blueprint-adrs')
    unique(payload['obligations']);unique(payload['policy_profiles'])
    need(len({x['id'] for x in payload['obligations']})==len(payload['obligations']),'obligation-identity')
    need(set(x['group'] for x in payload['obligations'])==set(groups),'catalog-obligation-closure')
    need(payload['valid_from']<payload['expires_at'],'definition-validity')
    for row in payload['obligations']:
        need((row['usage']=='none')==(row['environment'] is None),'obligation-environment')
        if gate in ('DeploymentQualificationGate','EvaluationGate','ProductionReadinessGate'):need(row['usage'] in ('deployment','restricted-test'),'required-deployment-evidence')
        if gate=='ModuleAdmissionGate' and row['group']=='admitted-tests':need(row['usage']=='restricted-test','required-test-evidence')
        need(row['exclusion']==('first-baseline' if gate=='CompatibilityEvolutionGate' and row['group']=='predecessor-migration' else 'none'),'accepted-exclusion')
    if gate in ('DeploymentQualificationGate','EvaluationGate','ProductionReadinessGate'):
        need(all(any(row['group']==group and row['usage']=='deployment' for row in payload['obligations']) for group in groups),'required-deployment-evidence')
    return record('gate-definition',DEFINITION_OWNER,identity,payload,revision)


def definition(row,schemas):
    p=verify_record(row,'gate-definition',schemas)
    need(row==make_definition(row['ref']['id'],p,row['ref']['revision'],schemas),'definition-owner');return p


def documents(data,subject,schemas):
    loaded={}
    for doc in data:
        r=s.subject_ref(doc,schemas.subject);need(key(r) not in loaded,'duplicate-subject');loaded[key(r)]=doc
    need(key(subject) in loaded and s.subject_ref(loaded[key(subject)],schemas.subject)==subject,'subject-content')
    visited=set();active=set()
    def visit(r):
        k=key(r);need(k in loaded and s.subject_ref(loaded[k],schemas.subject)==r and k not in active,'subject-closure')
        if k in visited:return
        active.add(k)
        for child in s.refs(loaded[k]['content'],True):visit(child)
        s._composition(loaded[k],loaded);active.remove(k);visited.add(k)
    visit(subject);need(visited==set(loaded),'subject-closure-extra');return loaded


def source_refs(data):
    rows={}
    for r in refs(data):
        k=key(r);need(k not in rows or rows[k]==r,'source-reference-conflict');rows[k]=r
    need(len({slot(r) for r in rows.values()})==len(rows),'source-current-conflict')
    return ordered(list(rows.values()))


def mapping_projection(kind,owner,identity,payload,revision='1'):
    return dict(ref=record(kind,owner,identity,payload,revision)['ref'],**copy.deepcopy(payload))


def expected_predecessors(gate,subject,loaded,mapping,schemas):
    """Exact typed composition; three cross-owner joins are protected current projections."""
    p=loaded[key(subject)]['content'];out=[];known=True
    for row in mapping.values():
        if row is not None:
            r=row['ref'];payload={k:v for k,v in row.items() if k!='ref'}
            need(r==record(r['kind'],r['owner'],r['id'],payload,r['revision'])['ref'],'mapping-integrity')
    def body(r):return loaded[key(r)]['content']
    def add(g,r):
        schemas.subject.check(r,'subject_ref');need(r['branch']==CATALOG[g][0],'predecessor-branch');row=dict(gate=g,subject=r)
        if row not in out:out.append(row)
    if gate=='ApplicationDependencyLockGate':add('ContractArtifactGate',p['contract'])
    elif gate=='ApplicationBaselineGate':
        add('ContractArtifactGate',p['contract']);add('ApplicationDependencyLockGate',p['dependency_lock'])
    elif gate=='PlatformIntegrationGate':
        b=body(p['baseline']);add('ContractArtifactGate',b['contract']);add('ApplicationDependencyLockGate',b['dependency_lock']);add('ApplicationBaselineGate',p['baseline'])
    elif gate in ('ReliabilityGate','SecurityGate','CompatibilityEvolutionGate'):add('PlatformIntegrationGate',p['integration'])
    elif gate=='KernelFreezeGate':
        for g,field in zip(CATALOG[gate][1][:5],('contract','dependency_lock','baseline','integration','extensions')):add(g,p[field])
        for g in CATALOG[gate][1][5:]:add(g,subject)
    elif gate=='ModuleAdmissionGate':known=p['formal_scope'] is not None
    elif gate=='EvaluationGate':add('DeploymentQualificationGate',p['deployment'])
    elif gate=='ProductionReadinessGate':
        add('DeploymentQualificationGate',subject)
        if mapping['evaluation'] is None:known=False
        else:
            x=mapping['evaluation'];need(x['deployment']==subject,'evaluation-deployment')
            doc=x['subject'];r=s.subject_ref(doc,schemas.subject);need(r['branch']=='EvaluationSubjectRevision','evaluation-branch')
            need(doc['content']['deployment']==subject and doc['content']['environment']==p['environment'] and doc['content']['formal_activation']==p['formal_activation'],'evaluation-composition')
            need(x['decision']['owner']=='BP05 Evaluation Authority','evaluation-decision-owner');add('EvaluationGate',r)
            known=x['status']!='unknown'
    if gate=='ExtensionFreezeGate':
        x=mapping['extension']
        if x is None or x['state']=='unknown':known=False
        elif x['state']=='depends':
            # Exact association with these application subjects is an explicit BP02 premise.
            add('ApplicationBaselineGate',x['baseline']);add('PlatformIntegrationGate',x['integration'])
        else:need(x['baseline'] is None and x['integration'] is None,'independent-test-inputs')
    if gate=='DeploymentQualificationGate':
        x=mapping['modules']
        if x is None or x['state']=='unknown':known=False
        else:
            need(x['activation_set']==p['formal_activation']['ref'],'activation-set')
            need(ordered([row['activation'] for row in x['members']])==p['formal_activation']['members'],'activation-module-closure')
            unique(x['members'])
            for row in x['members']:
                need(row['admission']['owner']=='BP02 Formal Admission Authority','formal-admission-owner');add('ModuleAdmissionGate',row['module'])
    # These projections never silently apply to unrelated Gates.
    for name,allowed in (('extension','ExtensionFreezeGate'),('modules','DeploymentQualificationGate'),('evaluation','ProductionReadinessGate'),('compatibility','CompatibilityEvolutionGate')):
        need(mapping[name] is None or gate==allowed,'foreign-composition-input')
    need(len({(x['gate'],canonical(x['subject'])) for x in out})==len(out),'duplicate-predecessor')
    return out,known


def evidence_valid(proof,definition_ref,subject,execution,manifest,bundle,now,schemas):
    p=verify_record(proof,'gate-evidence-check',schemas);schemas.check(p,'evidence')
    need(proof['ref']['owner']==TRUST_OWNER,'evidence-owner')
    need(p['definition']==definition_ref and p['subject']==subject and p['execution']==execution and p['manifest']==manifest and p['bundle']==bundle,'evidence-binding')
    return all(v=='valid' for v in p['checks'].values()) and p['valid_from']<=now<p['expires_at']


def applicability(definition_row,subject,loaded,mapping,now,current,schemas):
    d=definition(definition_row,schemas);need(subject['branch']==d['subject_branch'],'gate-subject-branch')
    expected,known=expected_predecessors(d['gate'],subject,loaded,mapping,schemas)
    rows=[]
    for obligation in d['obligations']:
        state='required'
        if obligation['exclusion']=='first-baseline':
            x=mapping['compatibility']
            if x is None or x['state']=='unknown':state='unresolved'
            elif x['state']=='first':
                need(x['predecessor'] is None,'first-baseline-predecessor');state='not-applicable'
            else:need(x['predecessor'] is not None,'successor-predecessor')
        rows.append(dict(id=obligation['id'],status=state))
    status='required' if current and known and d['valid_from']<=now<d['expires_at'] and all(x['status']!='unresolved' for x in rows) else 'unresolved'
    payload=dict(definition=definition_row['ref'],subject=subject,rule=d['applicability_rule'],mapping_digest=digest(mapping),
        obligations=rows,predecessors=expected,status=status,inputs_current=current,observed_at=now,expires_at=d['expires_at'])
    return record('gate-applicability',APPLICABILITY_OWNER,digest(payload),payload)


def check_predecessor(row,expected,now,schemas,memo):
    schemas.check(row,'predecessor');data=row['assessment'];d=definition(data['definition'],schemas)
    app=verify_record(row['applicability'],'gate-applicability',schemas);schemas.check(app,'applicability')
    p=verify_record(row['result'],'gate-result',schemas);schemas.check(p,'result')
    need(row['applicability']['ref']['owner']==APPLICABILITY_OWNER and row['result']['ref']['owner']==d['result_authority'],'predecessor-authority')
    need(d['gate']==expected['gate'] and p['subject']==data['subject']==expected['subject'],'predecessor-composition')
    original_app,original_payload=assess(data,app['observed_at'],True,schemas,memo)
    need(row['applicability']==original_app and p==original_payload,'predecessor-recomputed-content')
    _,fresh=assess(data,now,True,schemas,memo)
    return p['outcome'] if p['outcome']==fresh['outcome'] else 'unresolved'


def assess(data,now,current,schemas,_memo=None):
    memo={} if _memo is None else _memo;cache_key=(digest(data),now,current)
    if cache_key in memo:return copy.deepcopy(memo[cache_key])
    schemas.check(data,'assessment');d=definition(data['definition'],schemas);subject=data['subject']
    loaded=documents(data['documents'],subject,schemas)
    contract=subject if subject['branch']=='ContractRevision' else next((s.subject_ref(doc,schemas.subject) for doc in loaded.values() if doc['branch']=='ContractRevision'),None)
    need(d['contract']==contract,'definition-contract')
    app=data['applicability'];a=verify_record(app,'gate-applicability',schemas);schemas.check(a,'applicability')
    expected_app=applicability(data['definition'],subject,loaded,data['mapping'],a['observed_at'],a['inputs_current'],schemas)
    need(app==expected_app,'applicability-owner-content')
    need(a['observed_at']<=now,'future-applicability')
    expected=a['predecessors'];need(len(data['predecessors'])==len(expected),'predecessor-closure')
    prior=[]
    for x,want in zip(data['predecessors'],expected):
        status=check_predecessor(x,want,now,schemas,memo)
        prior.append(dict(**want,result=x['result']['ref'],status=status))
    p=loaded[key(subject)]['content']
    for prior_input in data['predecessors']:
        frame=prior_input['assessment'];branch=frame['definition']['payload']['gate']
        prior_documents=documents(frame['documents'],frame['subject'],schemas)
        body=prior_documents[key(frame['subject'])]['content']
        if d['gate']=='ExtensionFreezeGate':
            if branch=='ApplicationBaselineGate':need(body['contract']==p['contract'],'extension-test-contract')
            elif branch=='PlatformIntegrationGate':need(body['baseline']==data['mapping']['extension']['baseline'],'extension-test-baseline')
        if d['gate']=='KernelFreezeGate' and branch=='ExtensionFreezeGate':
            dependency=frame['mapping']['extension']
            if dependency is not None and dependency['state']=='depends':
                need(dependency['baseline']==p['baseline'] and dependency['integration']==p['integration'],'kernel-extension-composition')
        if d['gate']=='DeploymentQualificationGate':
            need(body['kernel']==p['kernel'] and body['freeze']==p['freeze'] and body['contract']==loaded[key(p['kernel'])]['content']['contract'],'module-deployment-composition')
    required=[x['id'] for x in a['obligations'] if x['status']=='required']
    need([x['id'] for x in data['verdicts']]==required,'verdict-closure')
    evidence=data['evidence']['payload']
    valid=evidence_valid(data['evidence'],data['definition']['ref'],subject,data['execution'],data['manifest'],data['bundle'],now,schemas)
    need([{k:v for k,v in row.items() if k not in ('verdict','reason')} for row in evidence['obligations']]==[dict(id=x['id'],predicate=x['predicate'],evaluator=x['evaluator'],fixture=x['fixture'],rule=x['evidence_rule'],usage=x['usage'],environment=x['environment']) for x in d['obligations'] if x['id'] in required],'evidence-obligation-closure')
    need(data['verdicts']==[dict(id=x['id'],verdict=x['verdict'],reason=x['reason']) for x in evidence['obligations']],'evidence-verdict-binding')
    environment=loaded[key(subject)]['content'].get('environment')
    need(data['environment']==environment,'assessment-environment')
    for obligation in d['obligations']:
        if obligation['usage']=='deployment':need(environment is not None and obligation['environment']==environment,'deployment-obligation-environment')
    need(evidence['environment']==environment,'evidence-environment')
    need(evidence['usage']==('deployment' if environment is not None else 'none'),'test-evidence-relabel')
    if d['gate']=='ProductionReadinessGate' and data['mapping']['evaluation'] is not None and data['mapping']['evaluation']['status']=='unsatisfied':
        group={x['id'] for x in d['obligations'] if x['group']=='evaluation-satisfied'}
        need(any(x['id'] in group and x['verdict']=='failed' for x in data['verdicts']),'evaluation-verdict-conflict')
    verdict=fold([x['verdict'] for x in data['verdicts']]+[x['status'] for x in prior])
    if not current or a['status']!='required' or now>=a['expires_at'] or not valid:verdict='unresolved'
    need(data['valid_from']<data['expires_at'],'result-validity')
    if not data['valid_from']<=now<data['expires_at']:verdict='unresolved'
    payload=dict(definition=data['definition']['ref'],subject=subject,applicability=app['ref'],
        policy_profiles=d['policy_profiles'],execution=data['execution'],predecessors=prior,
        manifest=data['manifest'],bundle=data['bundle'],evidence=data['evidence']['ref'],environment=environment,
        verdicts=data['verdicts'],outcome=verdict,reason=data['reason'],valid_from=data['valid_from'],
        expires_at=min(data['expires_at'],d['expires_at'],evidence['expires_at']))
    memo[cache_key]=copy.deepcopy((app,payload))
    return app,payload


def verify_package(path,data,schemas):
    # An outer descriptor snapshot closes the interval around CT49 resolution and extraction.
    need(type(path) is str,'package-required')
    reference=data['subject'];context=data['subject_context'];schemas.check(context,'subject_context')
    tree=None
    try:
        tree=s.SafeTree(path)
        s.resolve(path,reference,context)
        wanted=documents(data['documents'],reference,schemas)
        for r in context['subjects']:
            raw=tree.read(s.subject_path(r['ref']));doc=common.parse_json(raw)
            need(key(r['ref']) in wanted and doc==wanted[key(r['ref'])] and s.canonical_subject(doc,schemas.subject)==raw,'resolved-document-mismatch')
        need(len(wanted)==len(context['subjects']),'resolved-document-closure')
        tree.finish([name for name,signature in tree.before.items() if not __import__('stat').S_ISDIR(signature[2])])
    except OSError:
        raise Rejection('semantic','filesystem-rejection') from None
    finally:
        if tree is not None:tree.close()


class SimulatedCrash(e.SimulatedCrash):pass


class Model:
    """One designated result authority, one exact Gate/subject/scope/purpose slot."""
    def __init__(self,config,history=(),schemas=None):
        self.schemas=schemas or Schemas();self.schemas.check(config,'config');check_source();launcher.blueprint_check()
        need(config['inputs']==inputs(),'contract-inputs')
        lineage=c.reuse.Snapshot(config['lineage'],c.reuse.Schemas());lineage.actor(config['actor']);lineage.scope(config['scope'])
        need(config['scope']['kind']=='principal' and lineage.actor_scope(config['actor'])==config['scope'],'actor-scope')
        need(config['subject']['branch']==CATALOG[config['gate']][0],'gate-subject-branch')
        self.config=copy.deepcopy(config);self._history=[];self._replays={};self._records={};self._head=None;self._result=None
        self._assessment=None;self._data=None;self._now=0;self._revoked=False;self._bindings={};self._cuts={};self._source_heads={};self._auth_claims={};self._auth_head=None;self._receipt=None
        need(type(history) in (list,tuple) and len(history)<=24,'history-limit')
        for row in history:
            n=len(self._history);self._execute(row);need(len(self._history)==n+1,'duplicate-history')
    def _view(self):return {k:v for k,v in self.__dict__.items() if k!='schemas'}
    def _integrity(self):need(e.same(self._view(),Model(self.config,self._history,self.schemas)._view()),'owned-state-integrity')
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def history(self):self._integrity();return copy.deepcopy(self._history)
    def resolve(self,r):
        self._integrity();row=self._records.get(key(r));need(row is not None and row['ref']==r,'owned-record');return copy.deepcopy(row)
    def _store(self,row):
        r=row['ref'];old=self._bindings.get(key(r));need(old is None or old==r['digest'],'reference-rebind')
        self._bindings[key(r)]=r['digest'];self._records[key(r)]=copy.deepcopy(row);return copy.deepcopy(r)
    def _current(self,cut,data):
        self.schemas.check(cut,'cut');unique(cut['rows']);required=source_refs(data)
        need(ordered([x['required'] for x in cut['rows']])==required,'source-closure')
        need(cut['valid_from']<cut['expires_at'],'source-validity')
        timely=cut['observed_at']==self._now and cut['valid_from']<=self._now<cut['expires_at'];ready=timely
        for row in cut['rows']:
            r=row['required'];need(row['issuer']==r['owner'],'source-issuer')
            need((row['state'] in ('current','revoked'))==(row['current'] is not None),'source-state-shape')
            claim=digest([row['state'],row['current']]);old=self._cuts.get(slot(r));serial=int(row['serial'])
            if old and serial==old[0]:need(claim==old[1],'source-equivocation')
            fresh=timely and (old is None or serial>=old[0]);ready=ready and fresh and row['state']=='current' and row['current']==r
            if fresh:
                self._cuts[slot(r)]=(serial,claim)
                actual=row['current']
                if actual is not None:
                    need(slot(actual)==slot(r),'source-slot');prior=self._bindings.get(key(actual));need(prior is None or prior==actual['digest'],'reference-rebind')
                    self._bindings[key(actual)]=actual['digest']
                    high=self._source_heads.get(slot(actual))
                    if high is not None and int(actual['revision'])<int(high['revision']):ready=False
                    else:self._source_heads[slot(actual)]=copy.deepcopy(actual)
            prior=self._bindings.get(key(r));need(prior is None or prior==r['digest'],'reference-rebind')
        return ready
    def _execute(self,envelope):
        self.schemas.check(envelope,'envelope');q=envelope['request'];a=q['action'];cfg=self.config
        prior=self._replays.get(q['idempotency'])
        if prior is not None:need(e.same(envelope,prior['envelope']),'idempotency-payload-conflict');return copy.deepcopy(prior['result'])
        need(len(self._history)<24 and sum(len(canonical(x)) for x in self._history)+len(canonical(envelope))<=16777216,'history-limit')
        need(q['issuer']==cfg['owner'] and q['actor']==cfg['actor'] and q['scope']==cfg['scope'] and q['purpose']==cfg['purpose'],'request-owner-context')
        need(q['expected']==self._head,'expected-current');need(q['now']>=self._now,'clock-rollback');self._now=q['now'];self._receipt=None
        need(q['inputs_digest']==digest(dict(data=envelope['data'],cut=envelope['cut'])),'request-inputs')
        authorized=False;auth=envelope['authorization']
        if a!='inspect':
            if auth is not None:
                self.schemas.check(auth,'authorization');need(auth['issuer']=='BP03 Authorization Authority' and auth['command']==digest(dict(config=cfg,request=q)),'authorization-binding')
                r=auth['source'];need(r['id']==cfg['owner_id'],'authorization-slot')
                claim=digest(auth);old=self._auth_claims.get(key(r));need(old is None or old==claim,'authorization-equivocation')
                self._auth_claims[key(r)]=claim
                stale=self._auth_head is not None and int(r['revision'])<int(self._auth_head['revision'])
                if not stale:self._auth_head=copy.deepcopy(r)
                need(auth['valid_from']<auth['expires_at'],'authorization-validity')
                authorized=not stale and auth['outcome']=='permit' and auth['valid_from']<=self._now<auth['expires_at']
        else:need(auth is None,'inspection-not-authorization')
        applied=False;publication=None;status='unresolved'
        if a in ('issue','replace'):
            need((a=='issue')==(self._result is None),'expected-absence');data=envelope['data'];self.schemas.check(data,'assessment')
            d=definition(data['definition'],self.schemas)
            need(d['gate']==cfg['gate'] and d['result_authority']==cfg['owner'] and data['subject']==cfg['subject'],'result-authority-slot')
            saved=copy.deepcopy((self._bindings,self._cuts,self._source_heads));current=self._current(envelope['cut'],data)
            app,payload=assess(data,self._now,current,self.schemas)
            if authorized:
                self._assessment=self._store(app)
                row=record('gate-result',cfg['owner'],digest([digest(cfg),q['idempotency'],digest(payload)]),payload)
                self._result=self._store(row);self._data=copy.deepcopy(data);self._revoked=False;applied=True;status=payload['outcome']
            else:self._bindings,self._cuts,self._source_heads=saved
        elif a=='revoke':
            need(envelope['cut'] is None and envelope['data']==dict(result=self._result) and self._result is not None and not self._revoked,'revoke-current')
            if authorized:self._revoked=True;applied=True;status='unresolved'
        else:
            need(envelope['data']==dict(result=self._result) and self._result is not None,'inspect-current')
            current=self._current(envelope['cut'],self._data)
            old=self._records[key(self._result)]['payload'];app,payload=assess(self._data,self._now,current,self.schemas)
            status=old['outcome'] if current and not self._revoked and payload['outcome']==old['outcome'] and self._now<old['expires_at'] else 'unresolved'
            self._receipt=self._store(record('gate-consumption',cfg['owner'],digest([digest(cfg),q['idempotency']]),dict(result=self._result,head=self._head,status=status,observed_at=self._now)))
        if applied:
            self._head=self._store(record('gate-disposition',cfg['owner'],cfg['owner_id'],dict(previous=self._head,result=self._result,disposition='revoked' if self._revoked else 'current'),str(int(self._head['revision'])+1 if self._head else 1)))
            publication=self._store(record('gate-publication-intent',cfg['owner'],digest([digest(cfg),q['idempotency']]),dict(head=self._head,result=self._result,delivery='untransported')))
        result=dict(applied=applied,head=self._head,result=self._result,applicability=self._assessment,status=status,publication=publication,receipt=self._receipt,**NO_GRANTS)
        self._history.append(copy.deepcopy(envelope));self._replays[q['idempotency']]=dict(envelope=copy.deepcopy(envelope),result=copy.deepcopy(result));return result
    def apply(self,envelope,package=None,environment=None,environment_assessment=None,test_environments=(),predecessor_packages=None,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity();self.schemas.check(envelope,'envelope')
        q=envelope['request'];a=q['action']
        if q['idempotency'] not in self._replays and a in ('issue','replace','inspect'):
            data=envelope['data'] if a!='inspect' else self._data;need(data is not None,'missing-assessment')
            self.schemas.check(data,'assessment')
            self._live(data,q['now'],package,environment,environment_assessment,test_environments,predecessor_packages)
        staged=copy.deepcopy(self);result=staged._execute(envelope)
        if fail_at=='before_commit':raise SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise SimulatedCrash(True)
        return copy.deepcopy(result)
    def _live(self,data,now,package,environment,environment_assessment,test_environments,predecessor_packages):
        paths={} if predecessor_packages is None else predecessor_packages
        need(type(paths) is dict and len(paths)<=32 and all(type(k) is str and type(v) is str for k,v in paths.items()),'predecessor-package-paths')
        verify_package(package,data,self.schemas)
        verified=documents(data['documents'],data['subject'],self.schemas)
        available=list(test_environments)
        if environment is not None:available.append((environment,environment_assessment))
        def environments(frame):
            loaded=documents(frame['documents'],frame['subject'],self.schemas)
            if not all(k in verified and verified[k]==doc for k,doc in loaded.items()):
                location=paths.get(frame['subject']['digest']);need(location is not None,'missing-predecessor-package')
                verify_package(location,frame,self.schemas)
                for k,doc in loaded.items():
                    need(k not in verified or verified[k]==doc,'predecessor-package-conflict');verified[k]=doc
            d=definition(frame['definition'],self.schemas)
            required=[(row['environment'],row['usage']) for row in d['obligations'] if row['environment'] is not None]
            if frame['environment'] is not None:required.append((frame['environment'],'deployment'))
            for reference,usage in required:
                matches=[(m,r) for m,r in available if isinstance(m,e.Model) and m._environment==reference]
                need(len(matches)==1,'environment-model')
                model,receipt=matches[0];content=model.document(reference)['content']
                need(content['scope']==self.config['scope'] and content['purpose']==self.config['purpose'] and content['usage']==usage,'environment-context')
                need(model.assessment(receipt,reference,now,[]),'environment-current')
            for predecessor in frame['predecessors']:environments(predecessor['assessment'])
        environments(data)
    def consume(self,receipt,now,package=None,environment=None,environment_assessment=None,test_environments=(),predecessor_packages=None):
        self._integrity();self.schemas.check(now,'time');need(receipt==self._receipt and now==self._now and not self._revoked,'fresh-consumption')
        self._live(self._data,now,package,environment,environment_assessment,test_environments,predecessor_packages)
        row=self.resolve(receipt)['payload'];need(row['head']==self._head and row['result']==self._result,'consumption-binding')
        return dict(result=self._result,status=row['status'],**NO_GRANTS)


if __name__=='__main__':
    import sys,json
    sys.path.insert(0,str(ROOT/'tests'))
    from test_gate_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
