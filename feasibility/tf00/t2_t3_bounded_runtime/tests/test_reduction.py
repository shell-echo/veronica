"""Synthetic structural fixtures, never published as real execution evidence."""
import copy
import json
from pathlib import Path
import sys
import unittest
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import reduce_result as reduction
import model
import cases


def evidence(h,stages=()):
    projection=model.projection(h,model.initial(h))
    def action(stage=None):
        return dict(event={'op':'synthetic-unit-test'},result=dict(before=projection,after=projection),
                    fault=stage,physical_fault=[dict(pid=12345,exit=-9,stage=stage)] if stage else [])
    return dict(outcome='pass',projection=projection,trace=[action(s) for s in stages] or [action(),action()])


def synthetic_record():
    manifest=json.loads((HERE.parent/'t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json').read_text())
    record=dict(errors=[],cleanup=True,experiment_execution='completed-pending-independent-review',
                qualification='bounded-execution-preflight-passed-pending-review',listeners=['127.0.0.1:'+str(p) for p in range(7233,7239)],runs=[])
    for h in ('T2','T3'):
        for family,ids in manifest['hypotheses'][h]['candidate_run_ids'].items():
            for index,identity in enumerate(ids):
                schedule=list(reduction.f1.make_fault_schedule(cases.SCHEDULE_SEED,index,cases.SCHEDULE_WIDTH))
                slots=[]
                for slot,fault in enumerate(schedule):
                    stages={'before-authoritative-commit':('before-commit',),
                            'after-authoritative-commit-before-response':('after-commit',)}.get(fault,())
                    slots.append(dict(evidence(h,stages),slot=slot,fault=fault,invariant='unit fixture',
                                      veto='timing-bypasses-lifecycle-fencing' if h=='T2' else 'resume-duplicates-semantic-effect'))
                fixtures=[]
                for n in manifest['hypotheses'][h]['fixtures']:
                    stages={'crash-before-checkpoint':('before-commit',),'crash-after-checkpoint':('after-commit',),
                            'consumer-crash-cleanup':('before-commit','after-commit')}.get(n,())
                    fixtures.append(dict(evidence(h,stages),name=n,**cases.specification(h,n)))
                record['runs'].append(dict(hypothesis=h,family=family,index=index,run_id=identity,seed=cases.SCHEDULE_SEED,
                    fault_schedule=schedule,scheduled_faults=slots,fixtures=fixtures))
    return record


class ReductionTests(unittest.TestCase):
    def test_structural_reduction_still_requires_independent_real_evidence_review(self):
        result=reduction.reduce_result(synthetic_record())
        self.assertEqual(result['review'],'required-before-acceptance')
        self.assertEqual((result['T2'],result['T3']),('pass','pass'))

    def test_incomplete_cleanup_forces_unknown(self):
        r=synthetic_record();r['cleanup']=False
        self.assertEqual(reduction.reduce_result(r)['T2'],'unknown')

    def test_missing_run_cannot_pass(self):
        r=synthetic_record();r['runs'].pop()
        with self.assertRaisesRegex(ValueError,'identity/count'):reduction.reduce_result(r)

    def test_cross_hypothesis_identity_collision(self):
        r=synthetic_record();r['runs'][-1]['run_id']=r['runs'][0]['run_id']
        with self.assertRaises(ValueError):reduction.reduce_result(r)

    def test_missing_and_duplicate_fixture_cannot_pass(self):
        r=synthetic_record();r['runs'][0]['fixtures'][0]=r['runs'][0]['fixtures'][1]
        with self.assertRaisesRegex(ValueError,'coverage'):reduction.reduce_result(r)

    def test_schedule_drift_cannot_pass(self):
        r=synthetic_record();r['runs'][0]['fault_schedule'].reverse()
        with self.assertRaises(ValueError):reduction.reduce_result(r)

    def test_schedule_without_actual_slots_cannot_pass(self):
        r=synthetic_record();r['runs'][0]['scheduled_faults']=[]
        with self.assertRaisesRegex(ValueError,'scheduled fault evidence'):reduction.reduce_result(r)

    def test_empty_trace_and_simulated_physical_fault_cannot_pass(self):
        for missing in ('trace','physical'):
            r=synthetic_record()
            slot=next(x for run in r['runs'] if run['family']=='temporal-server'
                      for x in run['scheduled_faults'] if x['fault']=='before-authoritative-commit')
            if missing=='trace':slot['trace']=[]
            else:slot['trace'][0]['physical_fault']=[]
            with self.assertRaises(ValueError):reduction.reduce_result(r)

    def test_stable_mature_veto_excludes_candidate_without_architecture_fail(self):
        r=synthetic_record()
        for run in r['runs']:
            if run['hypothesis']=='T2' and run['family']=='temporal-server':
                fixture=run['fixtures'][0]
                fixture.update(outcome='fail',failure_code=fixture['veto'],assertion='unit-test semantic veto')
        result=reduction.reduce_result(r)
        mature=next(x for x in result['candidates'] if x['hypothesis']=='T2' and x['family']=='temporal-server')
        self.assertEqual(mature['disposition'],'excluded')
        self.assertEqual(result['T2'],'unknown')


if __name__=='__main__':unittest.main()
