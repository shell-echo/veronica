"""Finite r36 Provider content relations; no source or activation authority."""
import hashlib,json,re
from dataclasses import dataclass
KINDS={'definition':'ProviderDefinitionRef','service':'ExternalProviderServiceRef','binding':'ProviderBindingRef'}
ROLES={'definition-bound-basis','binding-bound-runtime'}
UNPROVEN=('issuer_authentication','lineage_authority','source_currentness','lawful_disclosure','bp03_bp04_inputs','durable_transaction','activation_dispatch_final_authorization')
@dataclass(frozen=True)
class Result:
 state:str; unresolved:bool=True; usable:bool=False; source_verified:bool=False; current_verified:bool=False; activation_authorized:bool=False

def digest(raw):return 'sha256:'+hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def need(v,code):
 if not v:raise ValueError(code)
def _text(v):return type(v) is str and bool(v) and v==v.strip() and '*' not in v
def _identity(v,version=False):
 keys=['space','namespace_owner','local_identity']+(['revision'] if version else [])
 return isinstance(v,dict) and set(v)==set(keys) and all(_text(v[k]) for k in keys)
def _fact(v, *, legacy_name_check=True):
    need(isinstance(v, dict), 'typed-fact')
    kind = v.get('kind')
    authority = 'Provider Lifecycle Authority'
    need(kind in KINDS.values(), 'kind')
    need(v.get('issuer') == authority, 'issuer')
    need(_identity(v.get('identity'), True) and v['identity']['namespace_owner'] == authority, 'identity')
    need(_identity(v.get('allocation')) and v['allocation']['namespace_owner'] == authority, 'allocation')
    lineage = v.get('lineage')
    need(isinstance(lineage, dict) and set(lineage) == {
        'business_application', 'client_application', 'tenant', 'principal',
    }, 'lineage')
    need(all(_identity(identity) for identity in lineage.values()), 'lineage-fields')
    scope = v.get('scope')
    need(isinstance(scope, dict) and _text(scope.get('purpose')) and _text(scope.get('visibility')), 'scope')
    payload = v.get('payload')
    if legacy_name_check:
        blob = json.dumps(payload, sort_keys=True).lower()
        need(not any(name in blob for name in ('future', 'activation')), 'payload-future-ref')
    need(isinstance(payload, dict), 'payload-future-ref')
    required = {
        'ProviderDefinitionRef': {'name', 'scope'},
        'ExternalProviderServiceRef': {'service', 'source'},
        'ProviderBindingRef': {
            'definition_ref', 'external_service_ref', 'port_profiles', 'scope_ref', 'configuration_refs',
        },
    }[kind]
    need(set(payload) == required, 'fact-payload-shape')
    if kind == 'ProviderBindingRef':
        need(all(_text(payload[key]) for key in ('definition_ref', 'external_service_ref', 'scope_ref')),
             'binding-ref-values')
        need(all(isinstance(payload[key], list) and payload[key] and all(_text(ref) for ref in payload[key])
                 for key in ('port_profiles', 'configuration_refs')), 'binding-ref-lists')
    need(v.get('payload_digest') == digest(canonical(payload)), 'payload-integrity')
    return v
def _role(v):
 need(isinstance(v,dict) and set(v)=={'role','issuer','identity','refs'},'typed-role');need(v.get('role') in ROLES,'role');need(_identity(v.get('identity')) and v['identity']['namespace_owner']=='Provider Lifecycle Authority','role-identity');need(v.get('issuer')=='Provider Lifecycle Authority','role-issuer');need(isinstance(v.get('refs'),list) and v['refs'],'role-refs');need(all(isinstance(x,dict) and set(x)=={'kind','identity'} and _text(x.get('kind')) and _identity(x.get('identity'),True) for x in v['refs']),'role-ref-shape');kinds={x['kind'] for x in v['refs']}
 refs=[(x['kind'],tuple(x['identity'][k] for k in ('space','namespace_owner','local_identity','revision'))) for x in v['refs']]
 need(len(refs)==len(set(refs)),'duplicate-role-ref')
 if v['role']=='definition-bound-basis':
  allowed={'ProviderDefinitionRef','ExternalProviderServiceRef','CapabilityPortProfileRef','CapabilityScopeRef','ProviderConfigurationRevision'}
  need(kinds<=allowed,'basis-reference-kind-closure');need(allowed<=kinds,'basis-reference-closure')
 else:
  allowed={'ProviderBindingRef','ProviderDefinitionRef','ProviderConfigurationRevision'}
  need(kinds<=allowed,'runtime-reference-kind-closure');need(allowed<=kinds,'runtime-binding-definition-basis')
 need(not any(any(x in json.dumps(ref).lower() for x in ('future','activation')) for ref in v['refs']),'role-future-ref')
 need(not any('future' in json.dumps(x).lower() or 'activation' in json.dumps(x).lower() for x in v['refs'] if v['role']=='definition-bound-basis'),'basis-future-ref');return v
def _fact_key(v):
    return {
        'kind': v['kind'],
        'authority': 'Provider Lifecycle Authority',
        'allocation': v['allocation'],
        'identity': {key: v['identity'][key] for key in ('space', 'namespace_owner', 'local_identity')},
    }
def key(v):
    _fact(v)
    return _fact_key(v)
def encode(v):
 if v.get('kind') in KINDS.values():_fact(v)
 else:_role(v)
 return canonical(v)
def compare(expected,actual,expected_key,actual_key):
 er=encode(expected);ar=encode(actual);need(er==ar,'expected-actual-drift');need(expected_key==key(expected) and actual_key==key(actual) and expected_key==actual_key,'key-drift');return Result('revalidated')
def compare_role(expected,actual):return Result('revalidated') if encode(expected)==encode(actual) else (_ for _ in ()).throw(ValueError('role-drift'))
