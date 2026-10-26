"""Unissued wire/conditional checks. No authenticated source, state or permission."""
from dataclasses import dataclass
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

def _check(value,kind):
    common.json_value(value);_strings(value)
    schema=common.read_json(ROOT/'protocol.schema.json')
    common.Draft202012Validator.check_schema(schema)
    registry=common.Registry(retrieve=common.no_retrieve).with_resource(schema['$id'],common.Resource.from_contents(schema))
    v=common.Draft202012Validator({'$ref':schema['$id']+'#/$defs/'+kind},registry=registry)
    need(next(v.iter_errors(value),None) is None,'closed-shape')
    if kind=='Query':
        ordered_unique(value['required_sources'])
        if value['phase']=='restricted_test_execution':
            need(value['admission']['environment']==value['environment'],'admission-environment-mismatch')
    else:ordered_unique([r['source'] for r in value['source_reports']])
    return value

def encode(value,kind):
    need(kind in ('Query','ReadCandidate'),'message-kind')
    _check(value,kind)
    return common.canonical_json(value)

def decode(raw,kind):
    need(kind in ('Query','ReadCandidate'),'message-kind')
    need(type(raw) is bytes,'wire-bytes-required')
    value=common.parse_json(raw);_check(value,kind)
    need(common.canonical_json(value)==raw,'wire-not-canonical')
    return value

UNPROVEN=(
    'authenticate original ENV issuer and its current-read transport',
    'resolve exact EnvironmentRevision canonical content and declared source closure',
    'verify each supporting source type/owner and protected source-cut semantics',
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

def assess(query_raw,read_raw=None):
    """Compare untrusted normalized candidates; never release a platform action."""
    q=decode(query_raw,'Query')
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
    # Even a perfect candidate can be a forgery, old read or omitted true source.
    return ContractCheck('conditional_match','bindings-match-source-proof-still-required')
