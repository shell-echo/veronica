#!/usr/bin/env python3
"""Unissued finite CT09 identity/checkpoint model. No live registry or dispatch."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT=Path(__file__).resolve().parent
c=launcher.load_checked('_ct09_records',ROOT.parent/'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common,need,Rejection=c.common,c.need,c.Rejection
LINEAGE_PINS={'context':'74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
 'scope':'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
 'actor':'68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
 'fixture':'65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name,sha in LINEAGE_PINS.items():launcher.checked(ROOT.parent/'lineage_v1/schemas'/(name+'.schema.json'),sha)
NATIVE=('namespace','port','port-revision','profile','profile-set','scope','classification','scope-binding','compatibility','checkpoint','predicate')
SOURCE_SPEC=(('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md','e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d','## Capability Port/Profile identity','## Provider definition external service and binding references'),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Disposition of previously deferred BP02 concerns',None))


def bounded_container(value,definition):
    """Bound one domain envelope while retaining the admitted per-record JSON limit."""
    if definition not in ('envelope','database'):
        common.json_value(value);return
    total=0
    def charge(item):
        nonlocal total
        common.json_value(item);total+=len(common.canonical_json(item))
        need(total<=512*1024,'envelope-size')
    def shape(item,keys):
        need(type(item) is dict and all(type(k) is str for k in item) and set(item)==set(keys),'container-shape')
    def database(data):
        shape(data,('records','current','lineage'))
        need(type(data['records']) is list and len(data['records'])<=128,'record-count')
        for row in data['records']:charge(row)
        charge(data['current']);charge(data['lineage'])
    if definition=='database':database(value)
    else:
        shape(value,('database','request','proofs'));database(value['database']);charge(value['request']);charge(value['proofs'])


class Schemas:
    def __init__(self):
        data=common.read_json(ROOT/'schemas/capability.schema.json')
        need(data.get('$id')=='urn:veronica:ct09:unissued:capability' and data.get('$schema')==common.DIALECT,'schema-identity')
        def check(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'unknown-schema-check')
                if '$ref' in x:need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for child in x.values():check(child)
            elif type(x) is list:
                for child in x:check(child)
        check(data);c.Draft202012Validator.check_schema(data)
        registry=c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator=c.Draft202012Validator(data,registry=registry)
        self.lineage=c.reuse.Schemas()
    def check(self,value,definition='envelope'):
        bounded_container(value,definition);need(definition in self.validator.schema['$defs'],'unknown-schema')
        validator=self.validator.evolve(schema={'$ref':'urn:veronica:ct09:unissued:capability#/$defs/'+definition})
        if next(validator.iter_errors(value),None) is not None:common.reject('shape','schema')
        c.labels(value)
        def ids(x):
            if type(x) is dict:
                for k,val in x.items():
                    if k in ('name','local_name','port_id','application') and type(val) is str:
                        common.identity_parts(['ct09.fixture',k,val]);need(val not in ('*','latest','current','all_current_profiles'),'implicit-identity')
                    ids(val)
            elif type(x) is list:
                for child in x:ids(child)
        ids(value)


class Database(c.Database):
    def __init__(self,data,schemas):
        super().__init__(data,schemas)
        self.lineage=c.reuse.Snapshot(data['lineage'],schemas.lineage)
        self._checkpoint_checked=set();self._checkpoint_active=set()
        namespaces=[self.resolve(r,'namespace')['name'] for r in self.current.values() if r['kind']=='namespace']
        need(len(set(namespaces))==len(namespaces),'namespace-collision')
    def closure(self,value):
        result=[];seen=set();active=set()
        def visit(ref):
            k=c.key(ref);need(k not in active,'reference-cycle')
            if k in seen:return
            seen.add(k);result.append(copy.deepcopy(ref))
            if ref['kind'] in NATIVE:
                body=self.resolve(ref);active.add(k)
                for child in c.walk_refs(body):visit(child)
                active.remove(k)
        for ref in c.walk_refs(value):visit(ref)
        return result


def unique(refs):need(len(set(map(c.key,refs)))==len(refs),'duplicate-reference')
def scope(db,ref,current=True):
    p=db.resolve(ref,'scope',current=current)
    need(p['lineage_digest']==c.digest(db.data['lineage']),'scope-lineage-snapshot')
    db.lineage.scope(p['value']);return p


def port_id(namespace,local):return common.canonical_json(['ct09.port',namespace,local]).decode()
def port_revision_id(port,revision):return common.canonical_json(['ct09.port-revision',port,revision]).decode()
def profile_id(revision,local):return common.canonical_json(['ct09.profile',revision,local]).decode()


def namespace(db,ref,current=False):
    ns=db.resolve(ref,'namespace',current=current);scope(db,ns['scope'],current)
    names=[x['local_name'] for x in ns['allocations']];ids=[x['port_id'] for x in ns['allocations']]
    need(len(set(names))==len(names) and len(set(ids))==len(ids),'namespace-collision')
    need(len(set(ns['reserved_prefixes']))==len(ns['reserved_prefixes']),'reserved-prefix-duplicate')
    for prefix in ns['reserved_prefixes']:common.identity_parts(['ct09.reserved',ns['name'],prefix])
    for allocation in ns['allocations']:
        need(allocation['port_id']==port_id(ref['id'],allocation['local_name']),'namespace-canonical-allocation')
        need(not any(allocation['local_name'].startswith(p) for p in ns['reserved_prefixes']),'reserved-identity')
    return ns


def compound(db,surface,current=True):
    port=db.resolve(surface['port'],'port',current=current)
    original=namespace(db,port['namespace'])
    ns_ref=db.current.get(c.slot(port['namespace'])) if current else port['namespace']
    need(ns_ref is not None,'stale-reference');ns=namespace(db,ns_ref,current)
    need((ns['name'],ns['owner'])==(original['name'],original['owner']),'namespace-owner-drift')
    need(surface['port']['id']==port_id(port['namespace']['id'],port['local_name']),'port-canonical-identity')
    allocation={'local_name':port['local_name'],'port_id':surface['port']['id']}
    need(allocation in ns['allocations'] and allocation in original['allocations'],'namespace-allocation')
    revision=db.resolve(surface['port_revision'],'port-revision',current=current)
    profile=db.resolve(surface['profile'],'profile',current=current)
    need(revision['port']==surface['port'] and surface['port_revision']['id']==port_revision_id(surface['port']['id'],revision['semantic_revision']),'port-revision-binding')
    need(profile['port_revision']==surface['port_revision'],'profile-floating')
    need(surface['profile']['id']==profile_id(surface['port_revision']['id'],profile['local_name']),'profile-canonical-identity')
    return ns


def unique_current_fact(db,kind,ref,fields):
    matches=[candidate for candidate in db.current.values() if candidate['kind']==kind
             and all(db.resolve(candidate,kind)[k]==value for k,value in fields.items())]
    need(matches==[ref],'ambiguous-'+kind)


def classification(db,ref,surface):
    p=db.resolve(ref,'classification',current=True);need(p['surface']==surface,'classification-surface');unique(p['consumers'])
    unique_current_fact(db,'classification',ref,{'surface':surface});return p


def binding(db,ref,surface,scope_ref):
    ns=compound(db,surface);p=db.resolve(ref,'scope-binding',current=True)
    need(p['surface']==surface and p['scope']==scope_ref,'scope-binding')
    owner=scope(db,ns['scope']);target=scope(db,scope_ref)
    db.lineage.contraction(owner['value'],target['value']);return p


def compatibility(db,ref,old,new):
    compound(db,old,current=False);compound(db,new)
    p=db.resolve(ref,'compatibility',current=True)
    need(p['predecessor']==old and p['successor']==new,'compatibility-direction')
    need(old!=new and old['port']==new['port'],'compatible-port')
    need(p['outcome']=='compatible','not-compatible');unique(p['conditions'])
    unique_current_fact(db,'compatibility',ref,{k:p[k] for k in ('predecessor','successor','decision_revision','policy','conditions')});return p


def roles(q):
    base=[('identity','BP02'),('applicability','BP02')]
    if q['operation']=='identify' or q['operation']=='profile-set':return base
    if q['operation']=='classify':return base+[('classification','BP02')]
    if q['operation']=='compatible':return base+[('compatibility','BP02')]
    if q['operation']=='bind':return base+[('scope-binding','BP02')]
    base += [('classification','BP02'),('scope-binding','BP02'),('security','BP03'),('data','BP03'),('isolation','BP03'),('credential','BP03'),('authorization','BP03')]
    if q['operation']=='checkpoint.issue':base += [('identity-cut','BP02')]
    stage=q['context']['stage']
    extra={'discoverability':[('visibility','BP02')],
           'resolvability':[('namespace-resolution','BP02'),('lifecycle-admission','BP02'),('compatibility','BP02')],
           'dispatchability':[('resolved-binding','BP02'),('eligibility','BP02'),('budget','BP03'),('capacity','BP04'),('lease-fencing','BP04'),('side-effects','BP04')]}[stage]
    return base+extra+[('checkpoint-policy','BP02')]


def proofs(db,q,refs,current=True):
    required=roles(q);need(len(refs)==len(required),'predicate-closure');unique(refs)
    deps=db.closure(q);need(not any(r in deps for r in refs),'predicate-self-dependency');prior=[];outcomes=[]
    for ref,(role,owner) in zip(refs,required):
        p=db.resolve(ref,'predicate',current=current)
        need((p['role'],p['issuer'])==(role,owner),'predicate-owner')
        need(p['request_digest']==c.digest(q),'predicate-request')
        need(p['inputs_digest']==c.digest(deps) and p['upstream']==prior,'predicate-inputs')
        prior.append(ref);outcomes.append(p['outcome'])
    return 'unresolved' if 'unknown' in outcomes else 'denied' if 'refuse' in outcomes else 'allowed'


def checkpoint_identity(ctx):
    # One local authority key per logical subject/consumer/stage, not per policy/outcome.
    key={'stage':ctx['stage'],'port':list(c.slot(ctx['surface']['port'])),'profile':list(c.slot(ctx['surface']['profile'])),
         'scope':list(c.slot(ctx['scope'])),'consumer':list(c.slot(ctx['consumer'])),'consumer_scope':list(c.slot(ctx['consumer_scope'])),
         'operation':list(c.slot(ctx['operation_ref'])) if ctx['stage']=='dispatchability' else None}
    return 'checkpoint:'+c.digest(key)


def historical_view(db,q,proof_refs):
    """Use the original owner-bound current cut, never today's heads for old context."""
    need(q['lineage_digest']==c.digest(db.data['lineage']),'request-lineage-snapshot')
    refs=q['current_cut']+proof_refs;unique(refs)
    need(len({c.slot(r) for r in refs})==len(refs),'multiple-current')
    for ref in refs:db.resolve(ref)
    view=copy.copy(db);view.current={c.slot(r):r for r in refs}
    view.data=db.data|{'current':refs}
    names=[view.resolve(r,'namespace')['name'] for r in refs if r['kind']=='namespace']
    need(len(names)==len(set(names)),'namespace-collision')
    need(q['current_cut']==current_cut(view),'current-cut')
    return view


def checkpoint_history(db,refs=None):
    """A supplied history must be linear and may never point back before its tip."""
    refs=identity_cut(db) if refs is None else refs;unique(refs);groups={}
    for ref in refs:groups.setdefault(c.slot(ref),[]).append(ref)
    for slot,chain in groups.items():
        chain.sort(key=lambda r:int(r['revision']));previous=None
        for index,ref in enumerate(chain,1):
            p=db.resolve(ref,'checkpoint')
            need(ref['revision']==str(index) and p['request']['expected']==previous,'checkpoint-history-chain')
            checkpoint(db,ref);previous=ref
        need(slot not in db.current or db.current[slot]==previous,'checkpoint-history-head')
    need(all(ref in refs for ref in db.current.values() if ref['kind']=='checkpoint'),'checkpoint-history-cut')


def checkpoint(db,ref,current=False,heads=None):
    p=db.resolve(ref,'checkpoint',current=current);q=p['request'];key=c.key(ref)
    if key not in db._checkpoint_checked:
        need(key not in db._checkpoint_active,'reference-cycle');db._checkpoint_active.add(key)
        try:
            db.closure(ref)
            need(ref['id']==checkpoint_identity(q['context']),'checkpoint-authority-key')
            view=historical_view(db,q,p['proofs'])
            need(proofs(view,q,p['proofs'])==q['expected_outcome']==p['outcome'],'checkpoint-outcome')
            need(q['identity_cut']==sorted(q['identity_cut'],key=lambda r:common.canonical_json(list(c.key(r)))),'identity-cut')
            checkpoint_history(view,q['identity_cut'])
            previous=q['expected'];slot=c.slot(ref)
            need(view.current.get(slot)==previous,'checkpoint-predecessor-current')
            if previous is None:
                need(ref['revision']=='1' and not any(c.slot(r)==slot for r in q['identity_cut']),'initial-revision')
            else:
                need(c.slot(previous)==slot and int(ref['revision'])==int(previous['revision'])+1,'checkpoint-predecessor')
                need(previous in q['identity_cut'],'checkpoint-history-cut')
            context(view,q['context'])
            db._checkpoint_checked.add(key)
        finally:db._checkpoint_active.remove(key)
    if current and heads is not None:need(heads.get(c.slot(ref))==ref,'checkpoint-current')
    return p


def context(db,ctx,heads=None):
    surface=ctx['surface'];binding(db,ctx['binding'],surface,ctx['scope']);classification(db,ctx['classification'],surface)
    bound=scope(db,ctx['scope']);consumer=scope(db,ctx['consumer_scope'])
    db.lineage.contraction(bound['value'],consumer['value']);unique(ctx['inputs'])
    stage=ctx['stage']
    if stage in ('resolvability','dispatchability'):
        binding(db,ctx['target_binding'],ctx['target'],ctx['scope'])
        classification(db,ctx['target_classification'],ctx['target'])
        if ctx['target']==surface:
            need(ctx['target_binding']==ctx['binding'] and ctx['target_classification']==ctx['classification'],'target-governance-binding')
    if stage=='discoverability':need(ctx['visibility_policy']==bound['visibility'],'visibility-policy')
    elif stage=='resolvability':
        compound(db,ctx['target'])
        if ctx['target']==surface:need(ctx['compatibility'] is None,'unexpected-compatibility')
        else:
            need(ctx['compatibility'] is not None,'missing-compatibility');compatibility(db,ctx['compatibility'],surface,ctx['target'])
        if ctx['discovery'] is None:need(ctx['channel']!='ui','missing-discovery')
        else:
            prior=checkpoint(db,ctx['discovery'],current=True,heads=heads)
            need(prior['outcome']=='allowed' and prior['request']['context']['stage']=='discoverability','discovery-result')
            for field in ('surface','scope','consumer','consumer_scope','binding','classification'):
                need(prior['request']['context'][field]==ctx[field],'discovery-binding')
    else:
        prior=checkpoint(db,ctx['resolution'],current=True,heads=heads)
        need(prior['outcome']=='allowed' and prior['request']['context']['stage']=='resolvability','resolution-result')
        resolved=prior['request']['context'];context(db,resolved,heads)
        for field in ('surface','scope','consumer','consumer_scope','binding','classification','provider','target','target_classification','target_binding'):
            need(resolved[field]==ctx[field],'resolution-binding')


def prepared(envelope,schemas):
    schemas.check(envelope);e=copy.deepcopy(envelope);db=Database(e['database'],schemas);q=e['request'];db.bind(e)
    need(q['lineage_digest']==c.digest(db.data['lineage']),'request-lineage-snapshot')
    need(q['current_cut']==current_cut(db),'current-cut');db.closure(q);checkpoint_history(db)
    return e,db,q


def validate(envelope,schemas=None):
    schemas=schemas or Schemas();e,db,q=prepared(envelope,schemas)
    need(not q['operation'].startswith('checkpoint.'),'model-required')
    need(proofs(db,q,e['proofs'])=='allowed','predicate-not-permit')
    op=q['operation'];result={}
    if op=='identify':compound(db,q['surface'])
    elif op=='profile-set':
        p=db.resolve(q['subject'],'profile-set',current=True);members=p['members'];encoded=[common.canonical_json(s) for s in members]
        need(len(set(encoded))==len(encoded),'duplicate-profile');need(encoded==sorted(encoded),'profile-set-order')
        for member in members:compound(db,member)
        result['members']=copy.deepcopy(members)
    elif op=='classify':compound(db,q['surface']);result['classification']=classification(db,q['subject'],q['surface'])['category']
    elif op=='compatible':compatibility(db,q['subject'],q['predecessor'],q['successor']);result['explicit_compatible_relation']=True
    else:binding(db,q['subject'],q['surface'],q['scope'])
    return result|{'fixture_conformant':True,'operation_authorized':False,'dispatch_created':False,'platform_gate':False}


def current_cut(db):
    return sorted([r for r in db.data['current'] if r['kind']!='predicate'],key=lambda r:common.canonical_json(list(c.key(r))))


def identity_cut(db):
    return sorted([r['ref'] for r in db.data['records'] if r['ref']['kind']=='checkpoint'],key=lambda r:common.canonical_json(list(c.key(r))))


class Model:
    """Finite owner-asserted checkpoint history; no durable service or live authority."""
    def __init__(self,data,schemas=None):
        self.schemas=schemas or Schemas();db=Database(data,self.schemas)
        self._records=[copy.deepcopy(r) for r in db.data['records'] if r['ref']['kind']=='checkpoint']
        checkpoint_history(db)
        self._heads={c.slot(r):copy.deepcopy(r) for r in db.current.values() if r['kind']=='checkpoint'}
        self._claims={c.slot(r['ref']) for r in self._records};self._replays={}
        self._bindings={c.key(r):r['digest'] for r in db.closure([r['ref'] for r in self._records])}
    def snapshot(self):return copy.deepcopy({'records':self._records,'current':list(self._heads.values())})
    def apply(self,envelope):
        self.schemas.check(envelope);q=envelope['request'];need(q['operation']=='checkpoint.issue','issue-required')
        old=self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0]==c.digest(q),'idempotency-conflict');return copy.deepcopy(old[1])
        e,db,q=prepared(envelope,self.schemas)
        need(q['identity_cut']==identity_cut(db),'identity-cut');outcome=proofs(db,q,e['proofs'])
        for ref in q['identity_cut']:checkpoint(db,ref)
        need(q['expected_outcome']==outcome,'checkpoint-outcome');context(db,q['context'],self._heads)
        deps=db.closure(q)+e['proofs'];bindings={c.key(r):r['digest'] for r in deps}
        for k,d in bindings.items():need(k not in self._bindings or self._bindings[k]==d,'reference-rebind')
        claims=self._claims|{c.slot(r) for r in q['identity_cut']};identity=checkpoint_identity(q['context']);slot=('checkpoint',identity)
        expected=q['expected'];current=self._heads.get(slot)
        if expected is not None:need(c.slot(expected)==slot,'expected-subject');checkpoint(db,expected)
        matches=current==expected and (expected is not None or slot not in claims)
        fresh=[]
        if matches:
            need(db.current.get(slot)==expected,'checkpoint-predecessor-current')
            r=c.record('checkpoint',identity,{'issuer':'BP02','request':q,'proofs':e['proofs'],'outcome':outcome},str(int(expected['revision'])+1) if expected else '1')
            self.schemas.check(r,'record')
            for ref in c.walk_refs(r):
                k,d=c.key(ref),ref['digest'];need(k not in self._bindings or self._bindings[k]==d,'successor-rebind');need(k not in bindings or bindings[k]==d,'successor-rebind');bindings[k]=d
            fresh=[r]
        result={'disposition':'applied' if fresh else 'conflict','outcome':outcome,'records':fresh,'head':fresh[0]['ref'] if fresh else current,
                'operation_authorized':False,'dispatch_created':False,'platform_gate':False}
        if fresh:self._records.append(copy.deepcopy(r));self._heads[slot]=r['ref'];claims.add(slot)
        self._claims=claims;self._bindings.update(bindings);self._replays[q['idempotency']]=(c.digest(q),copy.deepcopy(result))
        return copy.deepcopy(result)
    def consume(self,envelope):
        e,db,q=prepared(envelope,self.schemas);need(q['operation']=='checkpoint.consume','consume-required')
        need(proofs(db,q,e['proofs'])=='allowed','predicate-not-permit')
        for ref in db.closure(q)+e['proofs']:
            need(c.key(ref) not in self._bindings or self._bindings[c.key(ref)]==ref['digest'],'reference-rebind')
        p=checkpoint(db,q['subject'],current=True,heads=self._heads)
        need(p['outcome']=='allowed','checkpoint-not-allowed');need(p['request']['context']==q['context'],'checkpoint-context')
        context(db,q['context'],self._heads)
        return {'fixture_conformant':True,'stage':q['context']['stage'],'operation_authorized':False,'dispatch_created':False,'platform_gate':False}


def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        text=launcher.checked(launcher.BLUEPRINT/name,sha).decode();content=start+text.split(start,1)[1]
        if end:content=content.split(end,1)[0]
        expected.append({'member':name,'sha256':sha,'start':start,'end':end,'content':content})
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')


def main():
    import sys
    sys.path.insert(0,str(ROOT/'tests'))
    from test_capability_contract import run_cases
    check_source();print(json.dumps(run_cases(),sort_keys=True))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true',required=True);p.parse_args();main()
