from dataclasses import dataclass
import re
@dataclass(frozen=True)
class Evidence:
 ref:str; issuer:str; role:str; mechanism:str; integrity:str; status:str; lawful:bool
@dataclass(frozen=True)
class Result:
 state:str; reason:str; unresolved:bool=True; usable:bool=False; source_verified:bool=False
ROLES={'original-source','source-cut'};STATUSES={'current'}
def verify(expected,actual,record_refs,cut_refs):
 if type(expected) is not tuple or type(actual) is not tuple or type(record_refs) is not tuple or type(cut_refs) is not tuple or any(type(x) is not str for x in record_refs+cut_refs):return Result('unresolved','typed-evidence')
 if not expected:return Result('unresolved','empty-evidence')
 if any(not isinstance(x,Evidence) for x in expected+actual):return Result('unresolved','typed-evidence-item')
 refs=record_refs+cut_refs
 if any(type(x.ref) is not str for x in expected+actual) or tuple(x.ref for x in expected)!=refs or tuple(x.ref for x in actual)!=refs:return Result('unresolved','evidence-coverage-or-order')
 if len(expected)!=len(actual) or any(not isinstance(x,Evidence) for x in expected+actual):return Result('unresolved','evidence-cardinality')
 if any(e.ref not in record_refs+cut_refs for e in expected):return Result('blocked','foreign-source-ref')
 if len({e.ref for e in expected})!=len(expected):return Result('unresolved','duplicate-source-ref')
 for e in expected:
  if type(e.issuer) is not str or type(e.role) is not str or type(e.mechanism) is not str or type(e.integrity) is not str or e.role not in ROLES or not e.issuer or not e.mechanism or not re.fullmatch(r'sha256:[0-9a-f]{64}',e.integrity):return Result('unresolved','incomplete-source-evidence')
  if e.status not in STATUSES:return Result('blocked','source-not-current')
  if type(e.lawful) is not bool or e.lawful is not True:return Result('blocked','lawful-disclosure-missing')
 if expected!=actual:return Result('blocked','expected-source-evidence-drift')
 return Result('revalidated','evidence-only')
