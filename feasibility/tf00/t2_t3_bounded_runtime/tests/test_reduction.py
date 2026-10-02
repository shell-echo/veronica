import copy
import json
from pathlib import Path
import sys
import unittest
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import reduce_result as reduction
import run


def synthetic_record():
    manifest=json.loads((HERE.parent/'t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json').read_text())
    record=dict(errors=[],cleanup=True,experiment_execution='completed-pending-independent-review',
                qualification='bounded-execution-preflight-passed-pending-review',listeners=['127.0.0.1:7233'],runs=[])
    for h in ('T2','T3'):
        for family,ids in manifest['hypotheses'][h]['candidate_run_ids'].items():
            for index,identity in enumerate(ids):
                record['runs'].append(dict(hypothesis=h,family=family,index=index,run_id=identity,seed=17,
                    fault_schedule=list(reduction.f1.make_fault_schedule(17,index,6)),
                    fixtures=[dict(name=n,outcome='pass',trace=[]) for n in manifest['hypotheses'][h]['fixtures']]))
    return record


class ReductionTests(unittest.TestCase):
    def test_shape_is_f1_reducible_but_still_requires_review(self):
        result=reduction.reduce_result(synthetic_record())
        self.assertEqual(result['review'],'required-before-acceptance')
        self.assertEqual((result['T2'],result['T3']),('pass','pass'))

    def test_incomplete_cleanup_forces_unknown(self):
        r=synthetic_record();r['cleanup']=False
        self.assertEqual(reduction.reduce_result(r)['T2'],'unknown')

    def test_missing_run_cannot_pass(self):
        r=synthetic_record();r['runs'].pop()
        with self.assertRaisesRegex(ValueError,'identity/count'):
            reduction.reduce_result(r)

    def test_cross_hypothesis_identity_collision(self):
        r=synthetic_record();r['runs'][-1]['run_id']=r['runs'][0]['run_id']
        with self.assertRaises(ValueError):reduction.reduce_result(r)

    def test_missing_and_duplicate_fixture_cannot_pass(self):
        r=synthetic_record();r['runs'][0]['fixtures'][0]=r['runs'][0]['fixtures'][1]
        with self.assertRaisesRegex(ValueError,'coverage'):
            reduction.reduce_result(r)

    def test_schedule_drift_cannot_pass(self):
        r=synthetic_record();r['runs'][0]['fault_schedule'].reverse()
        with self.assertRaises(ValueError):reduction.reduce_result(r)

    def test_schedule_changes_real_fixture_order(self):
        names=['crash-before-checkpoint','crash-after-checkpoint','durable-wait','stale-generation-fencing-rejection']
        a=list(reduction.f1.make_fault_schedule(17,0,6))
        self.assertNotEqual(run.fixture_order(names,a),run.fixture_order(names,a[::-1]))


if __name__=='__main__':unittest.main()
