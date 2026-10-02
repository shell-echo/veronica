"""Repository experiment reduction via immutable F1; never a platform Gate."""
import importlib.util
import json
from pathlib import Path
import sys
import model
import cases

BASE=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('tf00_f1_result',BASE/'runner.py')
f1=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=f1
spec.loader.exec_module(f1)


def validate_observation(item, family, hypothesis, required_faults=()):
    if item.get('outcome') not in ('pass','fail') or not item.get('invariant') or not item.get('veto'):
        raise ValueError('missing invariant/veto/outcome')
    trace=item.get('trace')
    if not isinstance(trace,list) or not trace:
        raise ValueError('missing observation trace')
    fields=set(model.T2_FIELDS if hypothesis=='T2' else model.T3_FIELDS)
    if set(item.get('projection',{}))!=fields:
        raise ValueError('missing final authority projection')
    actions=[x for x in trace if 'event' in x and 'result' in x]
    if not actions:
        raise ValueError('missing actual operation')
    for action in actions:
        if any(set(action['result'].get(key,{}))!=fields for key in ('before','after')):
            raise ValueError('incomplete operation observation')
    if family=='temporal-server':
        for stage in required_faults:
            evidence=[p for x in actions if x.get('fault')==stage for p in (x.get('physical_fault') or [])]
            if not evidence or any(p.get('exit')!=-9 or p.get('stage')!=stage or not p.get('pid') for p in evidence):
                raise ValueError('required physical fault evidence missing')
    if item['outcome']=='fail' and (item.get('failure_code')!=item['veto'] or not item.get('assertion')):
        raise ValueError('unclassified semantic failure')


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
    results={'review':'required-before-acceptance','records':[],'candidates':[]}
    for h in ('T2','T3'):
        candidates=[]
        for family in manifest['candidate_families']:
            candidate_id=manifest['mature_candidate' if family=='temporal-server' else 'reference_candidate']['candidate_id']
            records=[]
            for run in sorted((r for r in record['runs'] if r['hypothesis']==h and r['family']==family),key=lambda r:r['index']):
                fixtures=run['fixtures']
                wanted=manifest['hypotheses'][h]['fixtures']
                if len(fixtures)!=len(wanted) or [x['name'] for x in fixtures]!=wanted:
                    raise ValueError('fixture coverage/order mismatch')
                expected_schedule=list(f1.make_fault_schedule(cases.SCHEDULE_SEED,run['index'],cases.SCHEDULE_WIDTH))
                if run['seed']!=cases.SCHEDULE_SEED or run['fault_schedule']!=expected_schedule:
                    raise ValueError('schedule drift')
                slots=run.get('scheduled_faults',[])
                if [x.get('fault') for x in slots]!=expected_schedule or [x.get('slot') for x in slots]!=list(range(3)):
                    raise ValueError('scheduled fault evidence missing')
                for item in slots:
                    fault=item['fault']
                    stages=({'before-authoritative-commit':('before-commit',),
                             'after-authoritative-commit-before-response':('after-commit',)}).get(fault,())
                    validate_observation(item,family,h,stages)
                    if fault=='duplicate-delivery' and len([x for x in item['trace'] if 'event' in x])<2:
                        raise ValueError('duplicate fault was not exercised')
                for item in fixtures:
                    if any(item.get(k)!=v for k,v in cases.specification(h,item['name']).items()):
                        raise ValueError('fixture invariant/veto drift')
                    stages={'crash-before-checkpoint':('before-commit',),
                            'crash-after-checkpoint':('after-commit',),
                            'consumer-crash-cleanup':('before-commit','after-commit')}.get(item['name'],())
                    validate_observation(item,family,h,stages)
                failures={x['failure_code'] for x in fixtures+slots if x['outcome']=='fail'}
                outcome=f1.RunOutcome.PASS if not failures else f1.RunOutcome.FAIL if len(failures)==1 else f1.RunOutcome.UNKNOWN
                failure=None if not failures else next(iter(failures)) if len(failures)==1 else 'multiple-semantic-failures'
                observation_digest=model.digest({'fixtures':fixtures,'scheduled_faults':slots})
                record_f1=f1.RunRecord(h,family,candidate_id,run['run_id'],run['index'],run['seed'],outcome,failure,
                                       observation_digest,tuple(run['fault_schedule']),resources)
                record_f1.validate()
                records.append(record_f1)
                results['records'].append({'run_id':run['run_id'],'observation_digest':observation_digest,
                                          'outcome':outcome.value,'failure_code':failure})
            candidate=f1.CandidateRecord(h,family,candidate_id,tuple(records))
            candidates.append(candidate)
            results['candidates'].append({'hypothesis':h,'family':family,'disposition':candidate.disposition().value,
                                          'failure_code':candidate.excluded_failure_code()})
        reference=next(c for c in candidates if c.family_id=='python-state-machine-reference')
        reference_ok=reference.disposition() is f1.CandidateDisposition.PASS
        # A stable candidate veto may exclude it. Architecture FAIL still needs the
        # independent confirmation required by F1; this runner cannot grant it.
        results[h]=f1.derive_hypothesis(h,candidates,True,reference_ok,False,None,False).value
    return results
