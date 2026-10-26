"""Unissued wire/conditional checks. No authenticated source, state or permission."""
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from jsonschema.exceptions import SchemaError
import hashlib
from pathlib import Path
import unicodedata
import run as launcher

ROOT=Path(__file__).resolve().parent
CONTRACT_CONTENT='veronica-contract-source-content-jcs-v1'
HANDLING_KINDS=('HandlingRequest','HandlingBasis','HandlingDecision','HandlingReadQuery','HandlingReadCandidate')
AUTHORIZATION_KINDS=('AuthorizationRequest','AuthorizationDecision','AuthorizationReadQuery','AuthorizationReadCandidate')
MESSAGE_KINDS=('Query','ReadCandidate','Declaration','ContractSource','ContractReadQuery','ContractReadCandidate','ContractReadContext',*HANDLING_KINDS,*AUTHORIZATION_KINDS)
AUTHORIZATION_NEGATIVE=frozenset(('invalidated','revoked','expired','superseded'))
# r29 member07 lists different upstream predicate roles for each safety decision.
R2_PREDICATES=frozenset(('DataClassificationDecision','PrivacyBasisDecision','ConversationPrivacyAccessDecision','MemoryPrivacyUseDecision','DataRetentionDecision','DataHoldDecision','SemanticDeletionDecision','DeletionCompletionDecision','ExportEligibilityDecision'))
SAFETY_UPSTREAM={
    'ContentSafetyDecision':R2_PREDICATES,
    'ContentInterpretationSafetyDecision':R2_PREDICATES|{'ContentSafetyDecision','SkillSafetyDecision','ArtifactScanDecision'},
    'SkillSafetyDecision':R2_PREDICATES|{'ContentSafetyDecision','ContentInterpretationSafetyDecision','ArtifactScanDecision'},
    'ArtifactScanDecision':R2_PREDICATES|{'ContentSafetyDecision','ContentInterpretationSafetyDecision'},
}
R2_DOWNSTREAM=frozenset(SAFETY_UPSTREAM)|{'DataHandlingDecision','OperationAuthorizationDecision'}
b=launcher.binding()
common=launcher.load_checked('_environment_source_json',launcher.REPO/'spec/contract/candidates/identity_v1/validate.py',b['codec_sha256'])
Rejection=common.Rejection

def need(condition,code):
    if not condition:raise Rejection('environment-source-interface',code)

def digest(raw):return 'sha256:'+hashlib.sha256(raw).hexdigest()

def identity_key(i):
    return tuple(i[k] for k in ('space','namespace_owner','local_identity'))+((i['revision'],) if 'revision' in i else ())

def ordered_unique(refs):
    keys=[common.canonical_json(r) for r in refs]
    need(keys==sorted(keys),'source-order')
    need(len({identity_key(r['identity']) for r in refs})==len(refs),'source-identity-conflict')
    need(all(r['type']==r['identity']['space'] for r in refs),'source-space')

def _declared_sources(value):
    """All direct reference values and bases; no filtering by supported codec."""
    found={}
    for claim in value['claims'].values():
        for name in ('sources','references'):
            for r in claim.get(name,[]):
                key=identity_key(r['identity'])
                need(key not in found or found[key]==r,'declaration-source-reference-conflict')
                found[key]=r
    return sorted(found.values(),key=common.canonical_json)

def _check_declaration(value):
    for claim in value['claims'].values():
        for name in ('sources','references'):
            if name in claim:ordered_unique(claim[name])
        if 'identities' in claim:
            ids=[common.canonical_json(x) for x in claim['identities']]
            need(ids==sorted(ids) and len(set(ids))==len(ids),'declaration-identity-order')
        if 'not_before' in claim:
            try:
                start=datetime.strptime(claim['not_before'],'%Y-%m-%dT%H:%M:%SZ')
                end=datetime.strptime(claim['not_after'],'%Y-%m-%dT%H:%M:%SZ')
            except ValueError:raise Rejection('environment-source-interface','declaration-validity-syntax') from None
            need(start<end,'declaration-validity-order')
    sources=_declared_sources(value)
    cuts=[x['source'] for x in value['source_cuts']]
    ordered_unique(cuts);need(cuts==sources,'declaration-source-cut-closure')
    for entry in value['source_cuts']:
        raw=[common.canonical_json(x) for x in entry['cuts']]
        need(raw==sorted(raw) and len(raw)==len(set(raw)),'declaration-cut-order')

def _check_contract_source(value):
    need(value['blueprint']==launcher.accepted_inputs(),'contract-blueprint-binding')
    members=value['members'];keys=[m['key'] for m in members]
    need(keys==sorted(keys) and len(keys)==len(set(keys)),'contract-member-order')
    need({m['role'] for m in members}=={'schema','fixture','conformance'},'contract-member-role-closure')
    for name in ('compatibility_versions','encoding_versions'):
        versions=value[name];need(versions==sorted(set(versions)),'contract-version-order')
    for member in members:
        raw=member['content'].encode('utf8');content=common.parse_json(raw)
        need(common.canonical_json(content)==raw,'contract-member-canonical')
        if member['role']!='schema':continue
        need(type(content) is dict and content.get('$schema')==common.DIALECT and content.get('$id')==member['key'],'contract-schema-identity')
        try:common.Draft202012Validator.check_schema(content)
        except SchemaError:
            raise Rejection('environment-source-interface','contract-schema-shape') from None
        registry=common.Registry(retrieve=common.no_retrieve).with_resource(member['key'],common.Resource.from_contents(content))
        resolver=registry.resolver(member['key'])
        def walk(v,root=False):
            if type(v) is dict:
                need(not any(k in v for k in ('$dynamicRef','$dynamicAnchor','$anchor')),'contract-schema-feature')
                need(root or '$id' not in v,'contract-schema-feature')
                if '$ref' in v:
                    ref=v['$ref'];need(type(ref) is str and ref.startswith('#'),'contract-schema-external-ref')
                    try:target=resolver.lookup(ref).contents
                    except common.Unresolvable:
                        raise Rejection('environment-source-interface','contract-schema-fragment') from None
                    need(type(target) in (dict,bool),'contract-schema-fragment-type')
                    try:common.Draft202012Validator.check_schema(target)
                    except SchemaError:
                        raise Rejection('environment-source-interface','contract-schema-fragment-shape') from None
                for child in v.values():walk(child)
            elif type(v) is list:
                for child in v:walk(child)
        walk(content,True)

def _strings(value):
    if type(value) is str:
        need(value==unicodedata.normalize('NFC',value),'noncanonical-unicode')
    elif type(value) is dict:
        if set(value) in ({'space','namespace_owner','local_identity'},{'space','namespace_owner','local_identity','revision'}):
            need(all(value[k] not in ('*','current','latest') for k in value),'implicit-identity')
        for k,v in value.items():_strings(k);_strings(v)
    elif type(value) is list:
        for v in value:_strings(v)
    else:need(value is None,'unsupported-value')

@lru_cache(maxsize=1)
def _validators():
    """Compile immutable owned definitions only, never cache source/current reads."""
    schema=common.read_json(ROOT/'protocol.schema.json');handling=common.read_json(ROOT/'handling.schema.json');authorization=common.read_json(ROOT/'authorization.schema.json')
    registry=common.Registry(retrieve=common.no_retrieve)
    for definition in (schema,handling,authorization):
        common.Draft202012Validator.check_schema(definition)
        registry=registry.with_resource(definition['$id'],common.Resource.from_contents(definition))
    return {kind:common.Draft202012Validator({'$ref':(authorization if kind in AUTHORIZATION_KINDS else handling if kind in HANDLING_KINDS else schema)['$id']+'#/$defs/'+kind},registry=registry) for kind in (*MESSAGE_KINDS,'SupportingSourceRef')}

def _check(value,kind):
    common.json_value(value);_strings(value)
    need(next(_validators()[kind].iter_errors(value),None) is None,'closed-shape')
    if kind=='Query':
        ordered_unique(value['required_sources'])
        if value['phase']=='restricted_test_execution':
            need(value['admission']['environment']==value['environment'],'admission-environment-mismatch')
    elif kind=='ReadCandidate':ordered_unique([r['source'] for r in value['source_reports']])
    elif kind=='Declaration':_check_declaration(value)
    elif kind=='ContractSource':_check_contract_source(value)
    elif kind=='ContractReadQuery':need(value['original_cut']['locator']==value['source']['digest'],'contract-read-original-cut')
    elif kind in HANDLING_KINDS:_check_handling(value,kind)
    elif kind in AUTHORIZATION_KINDS:_check_authorization(value,kind)
    return value

def encode(value,kind):
    need(kind in MESSAGE_KINDS,'message-kind')
    _check(value,kind)
    return common.canonical_json(value)

def decode(raw,kind):
    need(kind in MESSAGE_KINDS,'message-kind')
    need(type(raw) is bytes,'wire-bytes-required')
    value=common.parse_json(raw);_check(value,kind)
    need(common.canonical_json(value)==raw,'wire-not-canonical')
    return value

UNPROVEN=(
    'authenticate original ENV issuer and its current-read transport',
    'authenticate the declaration and prove actual required and transitive source closure',
    'verify each claim source role/type/owner and protected source-cut semantics',
    'obtain authoritative invalidation/current-input reads at actual consumption boundary',
    'verify current read and handling permissions under original owners',
    'verify original namespace registration and lineage/purpose authority',
    'authenticate complete MinimumTestAdmissionDecision and all independent execution inputs when applicable',
)

@dataclass(frozen=True)
class ContractCheck:
    wire_outcome:str
    reason:str
    assurance:str='unverified_source_candidate'
    remaining_proofs:tuple=UNPROVEN

def _declaration_ref(d,raw):
    return dict(type=d['type'],authority=d['authority'],identity=d['identity'],digest=digest(raw))

def declaration_ref(raw):
    """Ref to these closed canonical candidate bytes; not issuance/authenticity."""
    d=decode(raw,'Declaration')
    return _declaration_ref(d,raw)

def declared_sources(raw):return _declared_sources(decode(raw,'Declaration'))

def contract_source_ref(raw):
    """Identity of one typed candidate; no Contract issuance or Gate acceptance."""
    value=decode(raw,'ContractSource')
    return dict(type=value['type'],authority=value['authority'],identity=value['identity'],digest=digest(raw))

def _source_contents(raws,sources):
    need(type(raws) is tuple and len(raws)<=64,'contract-source-sequence')
    provided={}
    for raw in raws:
        ref=contract_source_ref(raw);key=identity_key(ref['identity'])
        need(key not in provided,'contract-source-duplicate')
        need(ref in sources,'contract-source-reference-binding')
        provided[key]=ref
    return provided

def _check_content_cuts(entries):
    for entry in entries:
        for cut in entry['cuts']:
            if cut['encoding']==CONTRACT_CONTENT:
                need(entry['source']['type']=='ContractRevision','contract-cut-source-type')
                need(cut['locator']==entry['source']['digest'],'contract-cut-content-binding')

def _contract_read_query(query_digest,source,context):
    return dict(encoding='veronica-contract-source-read-query-jcs-v1',environment_query_digest=query_digest,
                source=source,original_cut=dict(encoding=CONTRACT_CONTENT,locator=source['digest']),context=context)

def _read_context(q,raw):
    context=decode(raw,'ContractReadContext')
    for scope in (context['actor']['scope'],context['destination']):
        need(all(scope[k]==q['scope'][k] for k in ('business_application','client_application','tenant')),'contract-read-context-lineage')
    return context

def contract_read_query(query_raw,source,*,read_context_raw):
    """Request candidate for this exact consumption; not authenticated or fresh."""
    q=decode(query_raw,'Query')
    common.json_value(source)
    need(source in q['required_sources'],'contract-read-source-not-requested')
    context=_read_context(q,read_context_raw)
    return encode(_contract_read_query(digest(query_raw),source,context),'ContractReadQuery')

def _source_reads(raws,query_raw,sources,entries,context):
    need(type(raws) is tuple and len(raws)<=64,'contract-read-sequence')
    reads={};query_digest=digest(query_raw)
    cuts={identity_key(x['source']['identity']):x['cuts'] for x in entries}
    for raw in raws:
        r=decode(raw,'ContractReadCandidate');source=r['source'];key=identity_key(source['identity'])
        need(key not in reads,'contract-read-duplicate')
        need(source in sources,'contract-read-source-binding')
        request=_contract_read_query(query_digest,source,context)
        need(request['original_cut'] in cuts[key],'contract-read-declared-cut-binding')
        need(r['request_digest']==digest(encode(request,'ContractReadQuery')),'contract-read-request-binding')
        reads[key]=r
    return reads

def _unique_binding_refs(refs):
    # Policy owns order. Only identity uniqueness and exact header shape are checked here.
    need(len({identity_key(x['identity']) for x in refs})==len(refs),'handling-reference-duplicate')
    need(all(x['type']==x['identity']['space'] for x in refs),'handling-reference-space')

def _check_handling(value,kind):
    if kind=='HandlingRequest':
        q=value['environment_query'];r=value['read_query'];_check(q,'Query');_check(r,'ContractReadQuery')
        context=_read_context(q,encode(r['context'],'ContractReadContext'))
        need(r['source'] in q['required_sources'],'handling-source-not-requested')
        need(r==_contract_read_query(digest(encode(q,'Query')),r['source'],context),'handling-request-binding')
    elif kind=='HandlingBasis':
        _check(value['request'],'HandlingRequest');r=value['request']['read_query']
        if 'gap' not in value['policy']:_unique_binding_refs([value['policy']])
        classes=value['classifications']
        if type(classes) is list:
            _unique_binding_refs([x['decision'] for x in classes])
            for x in classes:
                need(x['source']==r['source'] and x['representation']==r['context']['representation'],'handling-classification-coverage')
                need(bool(x['outputs'])==(x['outcome']=='classified'),'handling-classification-output')
                _unique_binding_refs(x['outputs'])
                for key in ('classifier_policy','class_registry'):
                    if 'gap' not in x[key]:_unique_binding_refs([x[key]])
        for group,entries in value['predicates'].items():
            if type(entries) is list:
                _unique_binding_refs([x['reference'] for x in entries])
                for x in entries:
                    need(x['classification_snapshot']==classes,'handling-predicate-classification-binding')
                    binding=x['source_binding']
                    if 'gap' in binding:continue
                    if binding['kind']=='full_sequence':
                        need(binding['sequence']==classes,'handling-predicate-source-sequence')
                    else:
                        refs=binding['references'];_unique_binding_refs(refs)
                        need(all(identity_key(ref['identity'])[:-1]!=identity_key(x['reference']['identity'])[:-1] for ref in refs),'handling-predicate-upstream-self')
                        if group=='content_safety':
                            need(all(ref['type'] in SAFETY_UPSTREAM[x['reference']['type']] for ref in refs),'handling-predicate-upstream-role')
                        else:need(all(ref['type'] not in R2_DOWNSTREAM for ref in refs),'handling-predicate-upstream-role')
                    if group!='content_safety' and x['classification_dependency']=='reported_dependent':
                        need(binding['kind']=='full_sequence','handling-predicate-source-sequence')
                    if x['reference']['type']=='ArtifactScanDecision':
                        required={'ContentSafetyDecision','ContentInterpretationSafetyDecision'}
                        need(binding['kind']=='applicable_refs' and required<={ref['type'] for ref in binding['references']},'handling-scan-required-upstream')
    elif kind=='HandlingDecision':
        _check(value['basis'],'HandlingBasis')
        need(value['payload_digest']==digest(common.canonical_json(value['basis'])),'handling-payload-binding')
        p=value['predecessor']
        if 'gap' not in p:
            need(identity_key(p['identity'])[:-1]==identity_key(value['identity'])[:-1] and p['identity']['revision']!=value['identity']['revision'],'handling-predecessor-binding')

def handling_request(query_raw,source,*,read_context_raw):
    q=decode(query_raw,'Query');read=decode(contract_read_query(query_raw,source,read_context_raw=read_context_raw),'ContractReadQuery')
    return encode(dict(encoding='veronica-contract-handling-request-jcs-v1',environment_query=q,read_query=read),'HandlingRequest')

def handling_ref(raw):
    value=decode(raw,'HandlingDecision')
    return dict(type=value['type'],authority=value['authority'],identity=value['identity'],digest=digest(raw))

def _handling_read_query(basis,decision):
    # Callers already validated the typed basis; do not re-read or revalidate its inputs.
    return dict(encoding='veronica-handling-read-query-jcs-v1',basis_digest=digest(common.canonical_json(basis)),
                decision=decision,source=basis['request']['read_query']['source'])

def handling_read_query(basis_raw,decision):
    return encode(_handling_read_query(decode(basis_raw,'HandlingBasis'),decision),'HandlingReadQuery')

def _handling_inputs(basis_raws,decision_raws,read_raws,q,query_raw,sources,entries,context):
    bases={};decisions={};reads={};decision_ids={};cuts={identity_key(x['source']['identity']):x['cuts'] for x in entries}
    for kind,raws,target in (('HandlingBasis',basis_raws,bases),('HandlingDecision',decision_raws,decisions),('HandlingReadCandidate',read_raws,reads)):
        for raw in raws:
            value=decode(raw,kind)
            basis=value if kind=='HandlingBasis' else value['basis'] if kind=='HandlingDecision' else None
            source=basis['request']['read_query']['source'] if basis is not None else value['source'];key=identity_key(source['identity'])
            need(source in sources,'handling-source-binding');need(key not in target,'handling-source-duplicate')
            need(dict(encoding=CONTRACT_CONTENT,locator=source['digest']) in cuts[key],'handling-declared-cut-binding')
            if basis is not None:
                expected=dict(encoding='veronica-contract-handling-request-jcs-v1',environment_query=q,read_query=_contract_read_query(digest(query_raw),source,context))
                need(basis['request']==expected,'handling-consumption-binding')
            if kind=='HandlingDecision':
                if key in bases:need(value['basis']==bases[key],'handling-basis-binding')
                ref=dict(type=value['type'],authority=value['authority'],identity=value['identity'],digest=digest(raw))
                fact_key=identity_key(ref['identity'])
                need(fact_key not in decision_ids or decision_ids[fact_key]==ref,'handling-decision-identity-conflict')
                decision_ids[fact_key]=ref;target[key]=(value,ref)
            else:target[key]=value
    for key,read in reads.items():
        if key in decisions:need(read['decision']==decisions[key][1],'handling-read-decision-binding')
        if key in bases:need(read['request_digest']==digest(encode(_handling_read_query(bases[key],read['decision']),'HandlingReadQuery')),'handling-read-request-binding')
    return bases,decisions,reads

def _basis_restriction(basis):
    reports=[dict(status=basis['policy_status'],cut_token=basis['policy_cut'])];gaps='gap' in basis['policy']
    classes=basis['classifications']
    if type(classes) is dict:gaps=True
    else:
        reports.extend(classes)
        gaps|=any(x['outcome']=='unresolved' or 'gap' in x['classifier_policy'] or 'gap' in x['class_registry'] for x in classes)
    for entries in basis['predicates'].values():
        if type(entries) is dict:gaps=True
        else:
            reports.extend(entries)
            gaps|=any(x['classification_dependency']!='reported_dependent' or 'gap' in x['source_binding'] for x in entries)
    if any(x['status']=='invalidated' or x.get('evaluation')=='reported_denied' for x in reports):return 'blocked'
    if gaps or any(x['status']!='reported_current' or not x['cut_token'] or x.get('evaluation','reported_allowed')=='unknown' for x in reports):return 'unresolved'
    return None

def _check_authorization(value,kind):
    if kind=='AuthorizationRequest':
        _check_handling(value['consumption'],'HandlingRequest')
        refs={}
        for report in value['authority_inputs'].values():
            ref=report['reference']
            if 'gap' in ref:continue
            _unique_binding_refs([ref]);key=identity_key(ref['identity'])
            need(key not in refs or refs[key]==ref,'authorization-input-reference-conflict');refs[key]=ref
    elif kind=='AuthorizationDecision':
        _check_authorization(value['request'],'AuthorizationRequest')
        need(value['payload_digest']==digest(common.canonical_json(value['request'])),'authorization-payload-binding')
        previous=value['predecessor']
        if 'gap' not in previous:
            need(identity_key(previous['identity'])[:-1]==identity_key(value['identity'])[:-1] and previous['identity']['revision']!=value['identity']['revision'],'authorization-predecessor-binding')

def authorization_request(query_raw,source,handling,*,read_context_raw,execution_scope,authority_inputs):
    """Explicit expected bindings; neither an issued request nor an authority proof."""
    consumption=decode(handling_request(query_raw,source,read_context_raw=read_context_raw),'HandlingRequest')
    return encode(dict(encoding='veronica-operation-authorization-request-jcs-v1',consumption=consumption,handling=handling,
                       execution_scope=execution_scope,authority_inputs=authority_inputs),'AuthorizationRequest')

def authorization_ref(raw):
    value=decode(raw,'AuthorizationDecision')
    return dict(type=value['type'],authority=value['authority'],identity=value['identity'],digest=digest(raw))

def _authorization_read_query(request,decision):
    return dict(encoding='veronica-operation-authorization-read-query-jcs-v1',authorization_request_digest=digest(common.canonical_json(request)),
                decision=decision,handling=request['handling'],source=request['consumption']['read_query']['source'])

def authorization_read_query(request_raw,decision):
    return encode(_authorization_read_query(decode(request_raw,'AuthorizationRequest'),decision),'AuthorizationReadQuery')

def _authorization_inputs(request_raws,decision_raws,read_raws,q,query_raw,sources,entries,context,handling):
    requests={};decisions={};reads={};decision_ids={};cuts={identity_key(x['source']['identity']):x['cuts'] for x in entries}
    for kind,raws,target in (('AuthorizationRequest',request_raws,requests),('AuthorizationDecision',decision_raws,decisions),('AuthorizationReadCandidate',read_raws,reads)):
        for raw in raws:
            value=decode(raw,kind)
            request=value if kind=='AuthorizationRequest' else value['request'] if kind=='AuthorizationDecision' else None
            source=request['consumption']['read_query']['source'] if request is not None else value['source'];key=identity_key(source['identity'])
            need(source in sources,'authorization-source-binding');need(key not in target,'authorization-source-duplicate')
            need(dict(encoding=CONTRACT_CONTENT,locator=source['digest']) in cuts[key],'authorization-declared-cut-binding')
            handling_ref=request['handling'] if request is not None else value['handling']
            if key in handling:need(handling_ref==handling[key][1],'authorization-handling-binding')
            if request is not None:
                expected=dict(encoding='veronica-contract-handling-request-jcs-v1',environment_query=q,read_query=_contract_read_query(digest(query_raw),source,context))
                need(request['consumption']==expected,'authorization-consumption-binding')
            if kind=='AuthorizationDecision':
                if key in requests:need(request==requests[key],'authorization-request-binding')
                ref=dict(type=value['type'],authority=value['authority'],identity=value['identity'],digest=digest(raw));fact_key=identity_key(ref['identity'])
                need(fact_key not in decision_ids or decision_ids[fact_key]==ref,'authorization-decision-identity-conflict')
                decision_ids[fact_key]=ref;target[key]=(value,ref)
            else:target[key]=value
    for key,read in reads.items():
        if key in decisions:need(read['decision']==decisions[key][1],'authorization-read-decision-binding')
        if key in requests:
            need(read['handling']==requests[key]['handling'],'authorization-read-handling-binding')
            need(read['request_digest']==digest(encode(_authorization_read_query(requests[key],read['decision']),'AuthorizationReadQuery')),'authorization-read-request-binding')
    return requests,decisions,reads

def _authorization_restriction(request):
    reports=request['authority_inputs'].values()
    if any(x['status'] in AUTHORIZATION_NEGATIVE for x in reports):return 'blocked'
    if 'gap' in request['execution_scope'] or any('gap' in x['reference'] or x['status']!='reported_current' or x['applicability']!='reported_required' or not x['cut_token'] for x in reports):return 'unresolved'
    return None

def assess(query_raw,read_raw=None,*,declaration_raw=None,source_contents=(),source_reads=(),read_context_raw=None,handling_bases=(),handling_decisions=(),handling_reads=(),authorization_requests=(),authorization_decisions=(),authorization_reads=()):
    """Compare untrusted normalized candidates; never release a platform action."""
    q=decode(query_raw,'Query')
    if declaration_raw is None:return ContractCheck('unresolved','missing-environment-declaration')
    d=decode(declaration_raw,'Declaration')
    if _declaration_ref(d,declaration_raw)!=q['environment']:return ContractCheck('blocked','declaration-reference-binding')
    for name in ('scope','purpose'):
        if d[name]!=q[name]:return ContractCheck('blocked','declaration-'+name+'-binding')
    sources=_declared_sources(d)
    if q['required_sources']!=sources:return ContractCheck('blocked','query-declared-source-set-mismatch')
    need(type(source_contents) is tuple and len(source_contents)<=64,'contract-source-sequence')
    need(type(source_reads) is tuple and len(source_reads)<=64,'contract-read-sequence')
    for values in (handling_bases,handling_decisions,handling_reads):need(type(values) is tuple and len(values)<=64,'handling-sequence')
    for values in (authorization_requests,authorization_decisions,authorization_reads):need(type(values) is tuple and len(values)<=64,'authorization-sequence')
    _check_content_cuts(d['source_cuts'])
    context=_read_context(q,read_context_raw) if read_context_raw is not None else None
    owner_reads=_source_reads(source_reads,query_raw,sources,d['source_cuts'],context) if context is not None else {}
    bases,decisions,handling_current=_handling_inputs(handling_bases,handling_decisions,handling_reads,q,query_raw,sources,d['source_cuts'],context) if context is not None else ({},{},{})
    auth_requests,auth_decisions,auth_current=_authorization_inputs(authorization_requests,authorization_decisions,authorization_reads,q,query_raw,sources,d['source_cuts'],context,decisions) if context is not None else ({},{},{})
    auth_restrictions=[_authorization_restriction(x) for x in auth_requests.values()]
    auth_restrictions.extend(_authorization_restriction(x[0]['request']) for key,x in auth_decisions.items() if key not in auth_requests)
    restrictions=[_basis_restriction(x) for x in bases.values()]
    if any(x[0]['outcome']=='denied' for x in decisions.values()) or 'blocked' in restrictions:
        return ContractCheck('blocked','handling-denied-or-invalidated')
    if any(x[0]['outcome']=='denied' for x in auth_decisions.values()) or 'blocked' in auth_restrictions:
        return ContractCheck('blocked','authorization-denied-or-invalidated')
    if any(x['status'] in AUTHORIZATION_NEGATIVE or (x['status']=='reported_current' and x['current_head']!=x['decision']) for x in auth_current.values()):
        return ContractCheck('blocked','authorization-current-invalidated')
    for key,read in handling_current.items():
        if key in bases and key in decisions:
            if read['status']=='invalidated' or (read['status']=='reported_current' and read['current_head']!=decisions[key][1]):
                return ContractCheck('blocked','handling-current-invalidated')
    if any(x['read_access']=='reported_denied' for x in owner_reads.values()):
        return ContractCheck('blocked','contract-source-read-denied')
    if any(x['status']=='invalidated' for x in owner_reads.values()):
        return ContractCheck('blocked','contract-source-invalidated')
    if read_raw is None:return ContractCheck('unresolved','missing-source-read')
    r=decode(read_raw,'ReadCandidate')
    if r['request_digest']!=digest(query_raw):return ContractCheck('blocked','request-binding')
    for name in ('environment','scope','purpose'):
        if r[name]!=q[name]:return ContractCheck('blocked',name+'-binding')
    reported=[x['source'] for x in r['source_reports']]
    if reported!=q['required_sources']:return ContractCheck('blocked','declared-source-set-mismatch')
    if r['disposition']=='unknown':return ContractCheck('unresolved','environment-currentness-unknown')
    if r['disposition']!='current':return ContractCheck('blocked','environment-invalidated')
    if r['current_head']!=q['environment']:return ContractCheck('blocked','environment-head-mismatch')
    states={x['status'] for x in r['source_reports']}
    if 'invalidated' in states:return ContractCheck('blocked','supporting-source-invalidated')
    if states&{'unknown','unavailable'}:return ContractCheck('unresolved','supporting-source-unavailable')
    if any(x['read_access']=='unknown' for x in owner_reads.values()):
        return ContractCheck('unresolved','contract-source-read-access-unknown')
    if any(x['status'] in ('unknown','unavailable') for x in owner_reads.values()):
        return ContractCheck('unresolved','contract-source-currentness-unknown')
    if context is None and (source_contents or source_reads or handling_bases or handling_decisions or handling_reads or authorization_requests or authorization_decisions or authorization_reads):
        return ContractCheck('unresolved','missing-contract-read-context')
    selected=[x['source'] for x in d['source_cuts'] if any(cut['encoding']==CONTRACT_CONTENT for cut in x['cuts'])]
    for source in selected:
        key=identity_key(source['identity'])
        if key not in owner_reads:return ContractCheck('unresolved','missing-contract-source-read')
    for source in selected:
        key=identity_key(source['identity'])
        if key not in bases:return ContractCheck('unresolved','missing-handling-basis')
        if key not in decisions:return ContractCheck('unresolved','missing-handling-decision')
        if key not in handling_current:return ContractCheck('unresolved','missing-handling-current-read')
    if 'unresolved' in restrictions or any(x[0]['outcome']=='unresolved' or 'gap' in x[0]['predecessor'] for x in decisions.values()):
        return ContractCheck('unresolved','handling-inputs-unresolved')
    if any(x['status']!='reported_current' or not x['cut_token'] for x in handling_current.values()):
        return ContractCheck('unresolved','handling-currentness-unknown')
    for source in selected:
        key=identity_key(source['identity'])
        if key not in auth_requests:return ContractCheck('unresolved','missing-authorization-request')
        if key not in auth_decisions:return ContractCheck('unresolved','missing-authorization-decision')
        if key not in auth_current:return ContractCheck('unresolved','missing-authorization-current-read')
    if 'unresolved' in auth_restrictions or any(x[0]['outcome']=='unresolved' or 'gap' in x[0]['predecessor'] for x in auth_decisions.values()):
        return ContractCheck('unresolved','authorization-inputs-unresolved')
    if any(x['status']!='reported_current' or not x['cut_token'] for x in auth_current.values()):
        return ContractCheck('unresolved','authorization-currentness-unknown')
    if context is not None and context['representation']=='source_reference':
        return ContractCheck('unresolved','contract-read-reference-only')
    provided=_source_contents(source_contents,sources)
    known=_validators()['SupportingSourceRef']
    if any(next(known.iter_errors(x),None) is not None for x in sources):return ContractCheck('unresolved','unsupported-declared-source')
    if any('gap' in claim for claim in d['claims'].values()):return ContractCheck('unresolved','declared-environment-gap')
    # A cut encoding label is not a selected original-source codec or proof.
    if any(cut['encoding'] is None or cut['locator'] is None for entry in d['source_cuts'] for cut in entry['cuts']):
        return ContractCheck('unresolved','typed-source-cut-unresolved')
    for entry in d['source_cuts']:
        for cut in entry['cuts']:
            if cut['encoding']!=CONTRACT_CONTENT:return ContractCheck('unresolved','typed-source-cut-unsupported')
        if identity_key(entry['source']['identity']) not in provided:
            return ContractCheck('unresolved','missing-contract-source-content')
    if d['source_cuts']:return ContractCheck('unresolved','source-authentication-currentness-unproven')
    return ContractCheck('unresolved','typed-source-cut-unsupported')
