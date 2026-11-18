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
def _fact(v):
 need(isinstance(v,dict),'typed-fact');need(v.get('kind') in KINDS.values(),'kind');need(v.get('issuer')=='Provider Lifecycle Authority','issuer');need(_identity(v.get('identity'),True),'identity');need(_identity(v.get('allocation')),'allocation');need(isinstance(v.get('lineage'),dict) and set(v['lineage'])=={'business_application','client_application','tenant','principal'},'lineage');need(all(_identity(x) for x in v['lineage'].values()),'lineage-fields');need(isinstance(v.get('scope'),dict) and _text(v['scope'].get('purpose')) and _text(v['scope'].get('visibility')),'scope');need(isinstance(v.get('payload'),dict) and 'future' not in json.dumps(v['payload']).lower(),'payload-future-ref');need(v.get('payload_digest')==digest(canonical(v['payload'])),'payload-integrity');return v
def _role(v):
 need(isinstance(v,dict),'typed-role');need(v.get('role') in ROLES,'role');need(_identity(v.get('identity')),'role-identity');need(_text(v.get('issuer')),'role-issuer');need(isinstance(v.get('refs'),list) and v['refs'],'role-refs');need(all(isinstance(x,dict) and _text(x.get('kind')) and _identity(x.get('identity'),True) for x in v['refs']),'role-ref-shape');need(not any('future' in json.dumps(x).lower() or 'activation' in json.dumps(x).lower() for x in v['refs'] if v['role']=='definition-bound-basis'),'basis-future-ref');return v
def key(v):
 _fact(v);return {'kind':v['kind'],'authority':'Provider Lifecycle Authority','allocation':v['allocation'],'identity':{k:v['identity'][k] for k in ('space','namespace_owner','local_identity')}}
def encode(v):
 if v.get('kind') in KINDS.values():_fact(v)
 else:_role(v)
 return canonical(v)
def compare(expected,actual,expected_key,actual_key):
 er=encode(expected);ar=encode(actual);need(er==ar,'expected-actual-drift');need(expected_key==key(expected) and actual_key==key(actual) and expected_key==actual_key,'key-drift');return Result('revalidated')
def compare_role(expected,actual):return Result('revalidated') if encode(expected)==encode(actual) else (_ for _ in ()).throw(ValueError('role-drift'))
