"""Cheap exact-count checks; importing this module never constructs a Pair."""
import copy
import hashlib
import json
import unittest

import measure


class MeasurementTests(unittest.TestCase):
    def test_empty_containers_and_object_keys_count(self):
        result=measure.metrics([[],{}])
        self.assertEqual((result['nodes'],result['bytes'],result['depth']),(3,7,1))
        value={'n':[None,False,1,'汉']}
        data=json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()
        result=measure.metrics(value)
        self.assertEqual((result['nodes'],result['depth']),(7,2))
        self.assertEqual(result['bytes'],len(data))
        self.assertEqual(result['sha256'],hashlib.sha256(data).hexdigest())

    def test_aliases_are_counted_at_every_occurrence_without_mutation(self):
        shared={'x':[0,1]};value=[shared,shared];before=copy.deepcopy(value)
        result=measure.metrics(value)
        self.assertEqual(result['nodes'],11)
        self.assertEqual(result,measure.metrics(copy.deepcopy(value)))
        self.assertEqual(value,before)
        self.assertIs(value[0],value[1])

    def test_scalar_types_have_distinct_canonical_bytes(self):
        values=[None,False,0,'0',[],{}]
        results=[measure.metrics(value) for value in values]
        self.assertEqual(len({row['sha256'] for row in results}),len(values))
        self.assertTrue(all(row['nodes']==1 and row['depth']==0 for row in results))

    def test_cycles_and_non_json_values_refuse(self):
        cycle=[];cycle.append(cycle)
        for value in (cycle,(),1.5,object()):
            with self.subTest(value=type(value).__name__),self.assertRaises(RuntimeError):
                measure.metrics(value)
        with self.assertRaises(ValueError):measure.metrics({1:'non-string key'})

    def test_depth_is_measured_even_above_native_limit(self):
        value=None
        for _ in range(97):value=[value]
        self.assertEqual(measure.metrics(value)['depth'],97)
        with self.assertRaises(measure.v.u.ERRORS):measure.v.u.l.a.raw(value)
        for _ in range(4):value=[value]
        with self.assertRaisesRegex(RuntimeError,'traversal bound'):measure.metrics(value)

    def test_exact_ordinary_and_reserved_node_boundaries(self):
        original=measure.v.history_room
        for leaves,ordinary,closing in ((179997,True,True),(179998,False,True),(199997,False,True),(199998,False,False)):
            event=[None]*leaves
            with self.subTest(leaves=leaves):
                self.assertEqual(measure.metrics([[],event])['nodes'],leaves+3)
                self.assertIs(original([],event,'observe'),ordinary)
                self.assertIs(original([],event,'invalidate'),closing)


if __name__=='__main__':unittest.main(verbosity=2)
