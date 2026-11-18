"""Finite per-consumer Memory revalidation; no source or permission authority."""
from dataclasses import dataclass
from typing import Tuple

@dataclass(frozen=True)
class Observation:
 cut_ref:str; record_refs:Tuple[str,...]; source_status:Tuple[str,...]; source_watermarks:Tuple[str,...]
 predicates:Tuple[Tuple[str,str],...]; lawful_read:bool
@dataclass(frozen=True)
class Request:
 purpose:str; lineage:str; representation:str
@dataclass(frozen=True)
class Result:
 state:str; reason:str; revalidated:bool=False; unresolved:bool=True; eligible:bool=False; read_authorized:bool=False; use_authorized:bool=False

def revalidate(cut_ref, record_refs, declared_purpose, declared_lineage, declared_representation, obs, request):
 if not isinstance(obs,Observation) or not isinstance(request,Request): return Result('unresolved','typed-input')
 if obs.cut_ref != cut_ref or tuple(obs.record_refs)!=tuple(record_refs): return Result('blocked','cut-or-manifest-drift')
 if not record_refs: return Result('unresolved','empty-cut')
 if len(obs.source_status)!=len(record_refs) or len(obs.source_watermarks)!=len(record_refs): return Result('unresolved','missing-source-observation')
 if any(x!='current' for x in obs.source_status): return Result('blocked','source-not-current')
 if any(not isinstance(x,str) or not x for x in obs.source_watermarks): return Result('unresolved','unknown-source-watermark')
 required={'privacy','consent','retention','deletion','classification','retrieval','export','isolation','audit'}
 got={k:v for k,v in obs.predicates}
 if set(got)!=required:return Result('unresolved','incomplete-bp03-predicates')
 if any(v!='allowed' for v in got.values()):return Result('blocked','bp03-predicate-blocked')
 if not obs.lawful_read:return Result('blocked','lawful-read-missing')
 if (request.purpose,request.lineage,request.representation)!=(declared_purpose,declared_lineage,declared_representation):return Result('blocked','consumer-binding-drift')
 return Result('revalidated','revalidation-only',revalidated=True)
