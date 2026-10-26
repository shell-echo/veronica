"""Unissued wire/conditional checks. No authenticated source, state or permission."""
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
import hashlib
from pathlib import Path
import unicodedata
import run as launcher

ROOT=Path(__file__).resolve().parent
b=launcher.binding()
common=launcher.load_checked('_environment_source_json',launcher.REPO/'spec/contract/candidates/identity_v1/validate.py',b['codec_sha256'])
Rejection=common.Rejection

def need(condition,code):
    if not condition:raise Rejection('environment-source-interface',code)

def digest(raw):return 'sha256:'+hashlib.sha256(raw).hexdigest()

def version_key(ref):
    i=ref['identity']
    return (ref['type'],ref['authority'],i['space'],i['namespace_owner'],i['local_identity'],i['revision'])

def ordered_unique(refs):
    keys=[common.canonical_json(r) for r in refs]
    need(keys==sorted(keys),'source-order')
    need(len({version_key(r) for r in refs})==len(refs),'source-identity-conflict')

def _declared_sources(value):
    """All direct reference values and bases; no filtering by supported codec."""
    found={}
    for claim in value['claims'].values():
        for name in ('sources','references'):
            for r in claim.get(name,[]):
                key=tuple(r['identity'][k] for k in ('space','namespace_owner','local_identity','revision'))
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
    for r in sources:need(r['type']==r['identity']['space'],'declaration-source-space')
    for entry in value['source_cuts']:
        raw=[common.canonical_json(x) for x in entry['cuts']]
        need(raw==sorted(raw) and len(raw)==len(set(raw)),'declaration-cut-order')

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
    return {kind:common.Draft202012Validator({'$ref':schema['$id']+'#/$defs/'+kind},registry=registry) for kind in ('Query','ReadCandidate','Declaration','SupportingSourceRef')}

def _check(value,kind):
    common.json_value(value);_strings(value)
    need(next(_validators()[kind].iter_errors(value),None) is None,'closed-shape')
    if kind=='Query':
        ordered_unique(value['required_sources'])
        if value['phase']=='restricted_test_execution':
            need(value['admission']['environment']==value['environment'],'admission-environment-mismatch')
    elif kind=='ReadCandidate':ordered_unique([r['source'] for r in value['source_reports']])
    elif kind=='Declaration':_check_declaration(value)
    return value

def encode(value,kind):
    need(kind in ('Query','ReadCandidate','Declaration'),'message-kind')
    _check(value,kind)
    return common.canonical_json(value)

def decode(raw,kind):
    need(kind in ('Query','ReadCandidate','Declaration'),'message-kind')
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

def assess(query_raw,read_raw=None,*,declaration_raw=None):
    """Compare untrusted normalized candidates; never release a platform action."""
    q=decode(query_raw,'Query')
    if declaration_raw is None:return ContractCheck('unresolved','missing-environment-declaration')
    d=decode(declaration_raw,'Declaration')
    if _declaration_ref(d,declaration_raw)!=q['environment']:return ContractCheck('blocked','declaration-reference-binding')
    for name in ('scope','purpose'):
        if d[name]!=q[name]:return ContractCheck('blocked','declaration-'+name+'-binding')
    sources=_declared_sources(d)
    known=_validators()['SupportingSourceRef']
    if any(next(known.iter_errors(x),None) is not None for x in sources):return ContractCheck('unresolved','unsupported-declared-source')
    if q['required_sources']!=sources:return ContractCheck('blocked','query-declared-source-set-mismatch')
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
    if any('gap' in claim for claim in d['claims'].values()):return ContractCheck('unresolved','declared-environment-gap')
    # A cut encoding label is not a selected original-source codec or proof.
    if any(cut['encoding'] is None or cut['locator'] is None for entry in d['source_cuts'] for cut in entry['cuts']):
        return ContractCheck('unresolved','typed-source-cut-unresolved')
    return ContractCheck('unresolved','typed-source-cut-unsupported')
