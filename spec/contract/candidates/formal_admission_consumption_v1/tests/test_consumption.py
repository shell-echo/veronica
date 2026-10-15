"""Current CT39/45/49/50/51/52/53 admission composition."""
import unittest

import validate_formal_consumption as v
from fixtures import Harness


class FormalConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = Harness()
        cls.addClassCleanup(cls.h.close)

    def setUp(self):
        self.h.model = v.Model(self.h.formal.config, self.h.chain.gate_builder.config['purpose'])
        self.h.formal.model = self.h.model._owner
        self.h.formal.seq = 0

    def test_actual_zero_target_owners_admit_without_grants(self):
        h = self.h
        observation, result = h.admission()
        self.assertEqual(observation['payload']['proof']['freeze_status'], 'permit')
        self.assertEqual(observation['payload']['proof']['module_status'], 'permit')
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'admitted')
        self.assertTrue(result['fixture_admitted'])
        self.assertEqual(h.module_document['content']['public_profiles'], [])
        self.assertEqual(len(h.native_definition['payload']['surfaces']), 1)
        self.assertEqual(h.freeze_fixture.model.resolve(h.freeze_ref)['payload']['qualified_targets'], [])
        for key in v.f.NO_GRANTS:
            self.assertFalse(result[key], key)

    def test_actual_current_bp05_proofs_do_not_override_security_refusal(self):
        h = self.h
        envelope = h.envelope(outcomes={'security': 'refuse'})
        observation = h.model.observe(envelope, freeze=h.freeze, module=h.module)
        self.assertEqual(observation['payload']['proof']['freeze_status'], 'permit')
        self.assertEqual(observation['payload']['proof']['module_status'], 'permit')
        result = h.model.apply(envelope, observation['ref'],
                               freeze=h.freeze, module=h.module)
        decision = h.model.resolve(result['decision'])
        self.assertEqual(decision['outcome'], 'denied')
        self.assertIn('security', decision['reasons'])
        self.assertFalse(result['fixture_admitted'])
        self.assertTrue(result['fixture_denied'])
        for key in v.f.NO_GRANTS:
            self.assertFalse(result[key], key)
