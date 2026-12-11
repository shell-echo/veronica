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

def _text(value):
 return type(value) is str and bool(value) and value == value.strip() and '*' not in value

def _text_tuple(value):
 return type(value) is tuple and all(type(x) is str for x in value)

def _ref_tuple(value):
 return type(value) is tuple and all(_text(x) for x in value)

def _predicate_tuple(value):
 return type(value) is tuple and all(type(x) is tuple and len(x)==2 and _text(x[0]) and _text(x[1]) for x in value)

def revalidate(cut_ref, record_refs, declared_purpose, declared_lineage, declared_representation, obs, request):
 if not isinstance(obs,Observation) or not isinstance(request,Request): return Result('unresolved','typed-input')
 if not _text(obs.cut_ref) or not _text(cut_ref) or not _ref_tuple(obs.record_refs) or not _ref_tuple(record_refs): return Result('unresolved','typed-cut-or-manifest')
 if not all(_text(x) for x in (declared_purpose,declared_lineage,declared_representation,request.purpose,request.lineage,request.representation)): return Result('unresolved','typed-consumer-binding')
 if obs.cut_ref != cut_ref or obs.record_refs!=record_refs: return Result('blocked','cut-or-manifest-drift')
 if not record_refs: return Result('unresolved','empty-cut')
 if len(set(record_refs)) != len(record_refs): return Result('unresolved','duplicate-record-ref')
 if not _text_tuple(obs.source_status) or not _text_tuple(obs.source_watermarks): return Result('unresolved','typed-source-observation')
 if not _predicate_tuple(obs.predicates): return Result('unresolved','typed-bp03-predicates')
 if len(obs.source_status)!=len(record_refs) or len(obs.source_watermarks)!=len(record_refs): return Result('unresolved','missing-source-observation')
 if type(obs.lawful_read) is not bool:return Result('unresolved','typed-lawful-read')
 if any(x!='current' for x in obs.source_status): return Result('blocked','source-not-current')
 if any(not _text(x) for x in obs.source_watermarks): return Result('unresolved','unknown-source-watermark')
 required={'privacy','consent','retention','deletion','classification','retrieval','export','isolation','audit'}
 keys=[k for k,_ in obs.predicates]
 if len(keys)!=len(required) or len(set(keys))!=len(keys):return Result('unresolved','duplicate-or-incomplete-bp03-predicates')
 got=dict(obs.predicates)
 if set(got)!=required:return Result('unresolved','incomplete-bp03-predicates')
 if any(v!='allowed' for v in got.values()):return Result('blocked','bp03-predicate-blocked')
 if obs.lawful_read is not True:return Result('blocked','lawful-read-missing')
 if (request.purpose,request.lineage,request.representation)!=(declared_purpose,declared_lineage,declared_representation):return Result('blocked','consumer-binding-drift')
 return Result('revalidated','revalidation-only',revalidated=True)
