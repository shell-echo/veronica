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
MESSAGE_KINDS=('Query','ReadCandidate','Declaration','ContractSource','ContractReadQuery','ContractReadCandidate','ContractReadContext')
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
    schema=common.read_json(ROOT/'protocol.schema.json')
    common.Draft202012Validator.check_schema(schema)
    registry=common.Registry(retrieve=common.no_retrieve).with_resource(schema['$id'],common.Resource.from_contents(schema))
    return {kind:common.Draft202012Validator({'$ref':schema['$id']+'#/$defs/'+kind},registry=registry) for kind in (*MESSAGE_KINDS,'SupportingSourceRef')}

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

def assess(query_raw,read_raw=None,*,declaration_raw=None,source_contents=(),source_reads=(),read_context_raw=None):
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
    _check_content_cuts(d['source_cuts'])
    context=_read_context(q,read_context_raw) if read_context_raw is not None else None
    owner_reads=_source_reads(source_reads,query_raw,sources,d['source_cuts'],context) if context is not None else {}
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
    if context is None and (source_contents or source_reads):
        return ContractCheck('unresolved','missing-contract-read-context')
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
        if context is None:return ContractCheck('unresolved','missing-contract-read-context')
        if identity_key(entry['source']['identity']) not in provided:
            return ContractCheck('unresolved','missing-contract-source-content')
        if identity_key(entry['source']['identity']) not in owner_reads:
            return ContractCheck('unresolved','missing-contract-source-read')
    if d['source_cuts']:return ContractCheck('unresolved','source-authentication-currentness-unproven')
    return ContractCheck('unresolved','typed-source-cut-unsupported')
