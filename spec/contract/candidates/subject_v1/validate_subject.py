#!/usr/bin/env python3
"""CT49 bounded typed content resolver. No applicability, Gate or source authority."""
import argparse
import copy
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import run as launcher

ROOT=Path(__file__).resolve().parent
c=launcher.load_checked('_ct49_primitives',ROOT.parent/'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common,need,Rejection=c.common,c.need,c.Rejection
ENCODING='veronica-ct49-subject-jcs-v1'
BLUEPRINT_DIGEST='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd'
BRANCH_OWNERS={
 'ContractRevision':'Contract revision authority',
 'ApplicationDependencyLockRevision':'Application dependency-lock authority',
 'ApplicationBaselineRevision':'Application baseline authority',
 'PlatformIntegrationRevision':'Application integration authority',
 'ExtensionQualificationSubjectRevision':'BP02 qualification authority',
 'KernelBaselineRevision':'BP05 Kernel baseline authority',
 'ModulePackageRevision':'BP02 Module authority',
 'DeploymentRevision':'Deployment configuration authority',
 'EvaluationSubjectRevision':'BP05 Evaluation authority'}
NO_GRANTS={k:False for k in ('gate_execution','gate_passed','contract_issued','application_ready',
    'qualified','frozen','formally_admitted','activated','deployment_qualified','production_ready',
    'production_approved','operation_authorized','export_authorized','source_authenticated')}
SOURCE_SPEC=(
 ('11_ARCHITECTURE_ACCEPTANCE.md','270da38d347071662f9e21be49341cd9860b6ff0ee8c9763136811e050af36d2','## Closed Gate subject branches','## Gate definitions, applicability and results'),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Explicit initial public-target baseline',None),
 ('12_EXTENSION_AND_KERNEL_FREEZE.md','e9ee3c4ee353b1325493dc35939773d41c6d7c20be49682b805ced1ddfc6b8cb','## Freeze eligibility is not activation','## Freeze decision and public activation'),
 ('10_KERNEL_WITNESS_AND_EVALUATION.md','29af5e73c5b7c2cba866aa4f069414090c08e5eef353954e3e65bcedf3a3b803','## Post-freeze scenario and product Evaluation','## Required negative architecture cases'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP00-004-R2 -->','<!-- ADR-CANONICAL-END:ADR-BP00-004-R2 -->'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP05-002-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP05-002-R1 -->'))


def check_source():
    rows=[]
    for name,sha,start,end in SOURCE_SPEC:
        raw=launcher.checked(launcher.BLUEPRINT/name,sha).decode('utf-8')
        need(raw.count(start)==1 and (end is None or raw.count(end)==1),'source-section')
        text=start+raw.split(start,1)[1]
        if end:text=text.split(end,1)[0]
        rows.append(dict(member=name,sha256=sha,start=start,end=end,content=text))
    need(common.read_json(ROOT/'catalog.json')==dict(revision=launcher.REVISION,sources=rows),'source-projection')


def blueprint():
    raw=launcher.checked(launcher.BLUEPRINT/'DECISIONS.md',SOURCE_SPEC[-1][1]).decode()
    pairs=re.findall(r'^\| `(ADR-[^`]+)` \| `veronica-adr-c14n-v2` \| `(sha256:[0-9a-f]{64})` \|$',raw,re.M)
    adrs={}
    for name,digest in pairs:
        need(name not in adrs or adrs[name]==digest,'adr-conflict');adrs[name]=digest
    need(len(adrs)==56,'adr-closure')
    return dict(revision=launcher.REVISION,digest=BLUEPRINT_DIGEST,
        authority='veronica-repository-owner',acceptance='aa65ed48-1462-4711-990a-7f85ee1ee00a',
        acceptance_digest='sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895',
        adrs=[dict(id=k,digest=adrs[k]) for k in sorted(adrs)])


def target_declaration():
    return dict(blueprint_revision=launcher.REVISION,blueprint_digest=BLUEPRINT_DIGEST,
        member='09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md',
        section='Explicit initial public-target baseline',members=[])


def digest_bytes(raw):return 'sha256:'+hashlib.sha256(raw).hexdigest()
def ref_key(r):return (r.get('branch',r.get('kind')),r['owner'],r['id'],r['revision'])
def logical(r):return ref_key(r)[:3]
def ordered(rows):return sorted(rows,key=lambda r:common.canonical_json(r))
def unique(rows):need(rows==ordered(rows) and len({common.canonical_json(r) for r in rows})==len(rows),'ordered-unique')

def refs(value,subject):
    if type(value) is dict:
        keys={'branch' if subject else 'kind','owner','id','revision','digest'}
        if set(value)==keys:yield value
        else:
            for child in value.values():yield from refs(child,subject)
    elif type(value) is list:
        for child in value:yield from refs(child,subject)


def members(value):
    if type(value) is dict:
        if set(value)=={'role','path','digest','length'}:yield value
        else:
            for child in value.values():yield from members(child)
    elif type(value) is list:
        for child in value:yield from members(child)


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/subject.schema.json')
        need(data.get('$schema')==common.DIALECT and data.get('$id')=='urn:veronica:ct49:unissued:subject','schema-identity')
        def inspect(x,field_map=False):
            if type(x) is dict:
                if not field_map:
                    need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                    if '$ref' in x:need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for k,y in x.items():inspect(y,not field_map and k in ('properties','$defs'))
            elif type(x) is list:
                for y in x:inspect(y)
        inspect(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
    def check(self,value,definition):
        common.json_value(value)
        def strict(x):
            need(type(x) is not float,'integer-only')
            if type(x) is dict:
                for k,y in x.items():
                    if k in ('id','owner','revision') and type(y) is str:
                        common.identity_parts(['ct49',k,y]);need(y not in ('*','current','latest'),'implicit-identity')
                    strict(y)
            elif type(x) is list:
                for y in x:strict(y)
        strict(value);need(definition in self.validator.schema['$defs'],'unknown-branch')
        val=self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(val.iter_errors(value),None) is None,'schema')


def canonical_subject(document,schemas=None):
    need(type(document) is dict and document.get('branch') in BRANCH_OWNERS,'unknown-branch')
    schemas=schemas or Schemas();schemas.check(document,document['branch'])
    branch=document['branch'];p=document['content']
    if 'blueprint' in p:need(p['blueprint']==blueprint(),'accepted-blueprint-adrs')
    if 'target_declaration' in p:need(p['target_declaration']==target_declaration(),'accepted-target-declaration')
    for key in ('members','dependencies','components','interfaces','configurations','operating_profiles',
                'qualified_candidates','witnesses','applicability','runtime_classes','environment_classes','public_profiles',
                'package','resources','failure_domains','execution_coverage'):
        if key in p and type(p[key]) is list:unique(p[key])
    if branch=='ContractRevision':need({m['role'] for m in p['members']}=={'schema','fixture','conformance'},'contract-members')
    if branch=='ApplicationDependencyLockRevision':
        rows={ref_key(x['ref']):x for x in p['dependencies']}
        need(len(rows)==len(p['dependencies']),'dependency-identity')
        complete=set()
        def visit(key,active):
            need(key in rows and key not in active,'dependency-closure-cycle')
            if key in complete:return
            row=rows[key];unique(row['requires'])
            for r in row['requires']:
                need(ref_key(r) in rows and rows[ref_key(r)]['ref']==r,'dependency-reference')
                visit(ref_key(r),active|{key})
            complete.add(key)
        for key in rows:visit(key,set())
    if branch=='ExtensionQualificationSubjectRevision':need(p['qualified_candidates']==[],'unsupported-public-target')
    if branch=='ModulePackageRevision':
        need(p['public_profiles']==[],'unsupported-public-target')
        need(p['test_scope'] is not None or p['formal_scope'] is not None,'module-scope')
    if branch=='DeploymentRevision':unique(p['formal_activation']['members'])
    seen={}
    for r in [*refs(p,True),*refs(p,False)]:
        key=('subject' if 'branch' in r else 'source',*ref_key(r))
        need(key not in seen or seen[key]==r,'reference-conflict');seen[key]=r
    return common.canonical_json(document)


def subject_ref(document,schemas=None):
    raw=canonical_subject(document,schemas)
    return dict(branch=document['branch'],**document['identity'],digest=digest_bytes(raw))


def make_subject(branch,identity,content,revision='1',schemas=None):
    need(branch in BRANCH_OWNERS,'unknown-branch')
    document=dict(encoding=ENCODING,branch=branch,
        identity=dict(owner=BRANCH_OWNERS[branch],id=identity,revision=revision),content=copy.deepcopy(content))
    subject_ref(document,schemas);return document


def subject_path(ref):return 'subjects/'+ref['branch']+'/'+ref['digest'][7:]+'.json'
def member_path(role,digest):return 'members/'+role+'/'+digest[7:]+'.bin'


class SafeTree:
    """Descriptor-anchored regular-file snapshot; no symlink traversal or writes."""
    def __init__(self,path):
        text=os.fspath(path);need(type(text) is str and os.path.isabs(text),'absolute-package-path')
        need('..' not in text.split('/') and '\x00' not in text,'package-path')
        self.path=text;self.fd=None;fd=self.open_root(text)
        try:
            self.fd=fd;self.identity=os.fstat(fd).st_dev,os.fstat(fd).st_ino
            self.before=self.scan()
        except BaseException:
            os.close(fd);self.fd=None;raise
    @staticmethod
    def open_root(text):
        fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY)
        try:
            for part in Path(text).parts[1:]:
                nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                os.close(fd);fd=nxt
            return fd
        except BaseException:
            os.close(fd);raise
    def close(self):
        if self.fd is not None:os.close(self.fd);self.fd=None
    @staticmethod
    def signature(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    def scan(self):
        result={};total=0
        def walk(fd,prefix,depth):
            nonlocal total
            need(depth<=5,'layout-depth')
            with os.scandir(fd) as entries:
                for entry in entries:
                    name=entry.name
                    need(name not in ('.','..') and '/' not in name and '\\' not in name,'layout-name')
                    path=prefix+name;s=os.stat(name,dir_fd=fd,follow_symlinks=False)
                    need(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode),'nonregular-path')
                    result[path]=self.signature(s);need(len(result)<=512,'file-count')
                    if stat.S_ISDIR(s.st_mode):
                        child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                        try:
                            need(self.signature(os.fstat(child))==self.signature(s),'path-race');walk(child,path+'/',depth+1)
                        finally:os.close(child)
                    else:
                        need(s.st_nlink==1 and s.st_size<=1048576,'member-resource')
                        total+=s.st_size;need(total<=8388608,'package-resource')
        walk(self.fd,'',0);return result
    def read(self,path,limit=65536):
        need(path in self.before and not path.startswith('/') and '..' not in PurePosixPath(path).parts,'member-path')
        fd=os.dup(self.fd)
        try:
            parts=path.split('/')
            for part in parts[:-1]:
                nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=nxt
            leaf=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
            try:
                need(self.signature(os.fstat(leaf))==self.before[path] and stat.S_ISREG(os.fstat(leaf).st_mode),'path-race')
                raw=bytearray()
                while len(raw)<=limit:
                    chunk=os.read(leaf,min(65536,limit+1-len(raw)))
                    if not chunk:break
                    raw.extend(chunk)
                need(len(raw)<=limit,'member-resource')
                need(self.signature(os.fstat(leaf))==self.before[path],'content-race')
                return bytes(raw)
            finally:os.close(leaf)
        finally:os.close(fd)
    def finish(self,files):
        expected=set(files)
        if 'provenance.json' in self.before:expected.add('provenance.json')
        for name in list(expected):
            expected.update(str(p) for p in PurePosixPath(name).parents if str(p)!='.')
        need(set(self.before)==expected,'physical-closure')
        need(self.scan()==self.before,'package-drift')
        fd=self.open_root(self.path)
        try:need((os.fstat(fd).st_dev,os.fstat(fd).st_ino)==self.identity,'package-root-drift')
        finally:os.close(fd)


def _composition(document,loaded):
    p=document['content'];branch=document['branch']
    def body(ref):return loaded[ref_key(ref)]['content']
    if branch=='ApplicationBaselineRevision':
        need(p['contract']==body(p['dependency_lock'])['contract'],'baseline-contract')
        need(len({ref_key(x['component']) for x in p['components']})==len(p['components']),'component-identity')
        for row in p['components']:unique(row['interfaces'])
    elif branch=='PlatformIntegrationRevision':
        base=body(p['baseline'])
        need(p['components']==ordered([x['component'] for x in base['components']]),'integration-components')
        interfaces=ordered(list({common.canonical_json(r):r for x in base['components'] for r in x['interfaces']}.values()))
        need(p['interfaces']==interfaces,'integration-interfaces')
    elif branch=='KernelBaselineRevision':
        base=body(p['baseline']);lock=body(p['dependency_lock']);integration=body(p['integration']);extension=body(p['extensions'])
        need(base['contract']==lock['contract']==extension['contract']==p['contract'] and base['dependency_lock']==p['dependency_lock'],'kernel-contract-lock')
        need(integration['baseline']==p['baseline'],'kernel-integration')
        need(p['target_declaration']==extension['target_declaration'] and p['qualified_candidates']==extension['qualified_candidates'],'kernel-targets')
        need(p['blueprint']==body(p['contract'])['blueprint'],'kernel-blueprint')
    elif branch=='ModulePackageRevision':
        kernel=body(p['kernel']);need(p['contract']==kernel['contract'],'module-contract')
        for r in p['dependencies']:
            other=body(r);need(other['kernel']==p['kernel'] and other['contract']==p['contract'],'module-dependency-target')
    elif branch=='DeploymentRevision':
        need(p['application']==body(p['kernel'])['baseline'],'deployment-application')
    elif branch=='EvaluationSubjectRevision':
        deployment=body(p['deployment'])
        need(p['environment']==deployment['environment'] and p['formal_activation']==deployment['formal_activation'],'evaluation-deployment-inputs')


def resolve(path,reference,context):
    """Check typed bytes/complete closure first; protected current cut only afterwards."""
    schemas=Schemas();schemas.check(reference,'subject_ref');check_source();launcher.blueprint_check();tree=None
    try:
        tree=SafeTree(path)
        raw=tree.read('index.json');index=common.parse_json(raw);schemas.check(index,'index')
        need(raw==common.canonical_json(index),'canonical-index');need(index['root']==reference,'selected-subject')
        unique(index['subjects']);declared={ref_key(r):r for r in index['subjects']}
        need(len(declared)==len(index['subjects']),'subject-identity')
        loaded={};active=set();files={'index.json'};leaf_refs={}
        def visit(r):
            key=ref_key(r);need(key in declared and declared[key]==r,'subject-closure-reference')
            need(key not in active,'subject-cycle')
            if key in loaded:return
            active.add(key);name=subject_path(r);raw=tree.read(name);doc=common.parse_json(raw)
            encoded=canonical_subject(doc,schemas);need(encoded==raw,'canonical-subject')
            need(subject_ref(doc,schemas)==r,'subject-digest-identity');files.add(name)
            for m in members(doc['content']):
                need(m['path']==member_path(m['role'],m['digest']),'member-layout')
                data=tree.read(m['path'],1048576)
                need(len(data)==m['length'] and digest_bytes(data)==m['digest'],'member-integrity');files.add(m['path'])
            for source in refs(doc['content'],False):
                k=ref_key(source);need(k not in leaf_refs or leaf_refs[k]==source,'source-reference-conflict');leaf_refs[k]=source
            for dependency in refs(doc['content'],True):visit(dependency)
            loaded[key]=doc;_composition(doc,loaded);active.remove(key)
        visit(reference)
        need(set(loaded)==set(declared),'subject-closure-extra');tree.finish(files)
        # This snapshot is a protected fixture premise, never a trust/Gate result.
        schemas.check(context,'context');need(context['root']==reference,'context-subject')
        def current(rows,required):
            unique(rows);actual={ref_key(x['ref']):x for x in rows}
            need(len(actual)==len(rows) and len({logical(x['ref']) for x in rows})==len(rows),'current-conflict')
            need(set(actual)==set(required),'current-closure')
            for key,r in required.items():need(actual[key]['ref']==r and actual[key]['disposition']=='current','current-input')
        current(context['subjects'],declared);current(context['sources'],leaf_refs)
        return dict(subject=copy.deepcopy(reference),content_resolved=True,
            subject_count=len(loaded),member_count=len(files)-1-len(loaded),
            applicability='unresolved',protected_current_cut=True,**NO_GRANTS)
    except OSError:
        raise Rejection('semantic','filesystem-rejection') from None
    finally:
        if tree is not None:tree.close()


if __name__=='__main__':
    import sys,json
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    sys.path.insert(0,str(ROOT/'tests'))
    from test_subject_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
