"""Repository experiment reduction via immutable F1; never a platform Gate."""
import importlib.util
import json
from pathlib import Path
import sys
import model

BASE=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('tf00_f1_result',BASE/'runner.py')
f1=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=f1
spec.loader.exec_module(f1)


def reduce_result(record):
    if record.get('errors') or not record.get('cleanup') or record.get('experiment_execution')!='completed-pending-independent-review':
        return {'T2':'unknown','T3':'unknown','reason':'incomplete-experiment-or-cleanup'}
    if record.get('qualification')!='bounded-execution-preflight-passed-pending-review':
        return {'T2':'unknown','T3':'unknown','reason':'qualification-incomplete'}
    manifest=json.loads((BASE/'t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json').read_text())
    expected={(h,f,i,runid) for h in ('T2','T3') for f,ids in manifest['hypotheses'][h]['candidate_run_ids'].items() for i,runid in enumerate(ids)}
    actual={(r['hypothesis'],r['family'],r['index'],r['run_id']) for r in record['runs']}
    if len(record['runs'])!=12 or actual!=expected:
        raise ValueError('exact run identity/count mismatch')
    if len({r['run_id'] for r in record['runs']})!=12:
        raise ValueError('cross-hypothesis run overlap')
    resources=f1.ResourceEnvelope(2,4,4,6,0,0,tuple(f1.ListenerEndpoint('127.0.0.1',int(p.rsplit(':',1)[1])) for p in record['listeners']),90)
    results={'review':'required-before-acceptance','records':[]}
    for h in ('T2','T3'):
        candidates=[]
        for family in manifest['candidate_families']:
            candidate_id=manifest['mature_candidate' if family=='temporal-server' else 'reference_candidate']['candidate_id']
            records=[]
            for run in sorted((r for r in record['runs'] if r['hypothesis']==h and r['family']==family),key=lambda r:r['index']):
                fixtures=run['fixtures']
                wanted=manifest['hypotheses'][h]['fixtures']
                if len(fixtures)!=len(wanted) or {x['name'] for x in fixtures}!=set(wanted):
                    raise ValueError('fixture coverage mismatch')
                if any(x['outcome']!='pass' for x in fixtures):
                    raise ValueError('nonpassing fixture cannot reduce as pass')
                record_f1=f1.RunRecord(h,family,candidate_id,run['run_id'],run['index'],run['seed'],f1.RunOutcome.PASS,None,
                                       model.digest(fixtures),tuple(run['fault_schedule']),resources)
                record_f1.validate()
                records.append(record_f1)
                results['records'].append({'run_id':run['run_id'],'observation_digest':model.digest(fixtures)})
            candidates.append(f1.CandidateRecord(h,family,candidate_id,tuple(records)))
        results[h]=f1.derive_hypothesis(h,candidates,True,True,False,None,False).value
    return results
