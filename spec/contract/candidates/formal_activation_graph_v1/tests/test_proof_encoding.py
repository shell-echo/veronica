"""Private aggregate vectors preserve the unchanged native segment boundary."""
import copy
import unittest
import admission as a

class ProofEncodingTests(unittest.TestCase):
    def test_large_complete_proof_uses_exact_binding_without_raising_native_limit(self):
        proof=dict(vector='x'*70000,dependencies=[dict(target='retained-original')])
        with self.assertRaises(a.f.common.Rejection):a.c.record('vector','large',proof)
        binding=a.proof_binding(proof)
        self.assertEqual(binding['length'],len(a.raw(proof)))
        self.assertEqual(binding['digest'],a.digest(proof))
        native=a.c.record('formal-admission','bounded-vector',dict(bp05=binding))
        self.assertEqual(native['payload']['bp05'],binding)
        observation=a._observation({'profile':'shape-vector'},{'command':'vector'},proof)
        self.assertEqual(observation['payload']['proof'],proof)
        detached=copy.deepcopy(proof);detached['dependencies'][0]['target']='different'
        self.assertNotEqual(a.proof_binding(detached),binding)
        self.assertNotEqual(a._observation({'profile':'shape-vector'},{'command':'vector'},detached)['ref'],observation['ref'])
        self.assertEqual(a.f.common.LIMIT,65536)

    def test_native_capacity_codes_and_aggregate_reservation_stay_closed(self):
        self.assertTrue({'size','depth'}<=a.bounds.CAPACITY)
        # Fixed vectors at the ordinary/native node budgets. These are codec
        # checks only, never a substitute for actual current domain proofs.
        reserve=[None]*180000
        self.assertFalse(a.bounds.within(reserve))
        self.assertTrue(a.bounds.within(reserve,closing=True))
        self.assertFalse(a.bounds.within([None]*200000,closing=True))

if __name__=='__main__':unittest.main()
