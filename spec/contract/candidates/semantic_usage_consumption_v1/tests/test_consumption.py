"""Finite native semantic-to-usage-to-application consumption chains."""
import unittest

import validate_semantic_usage as v
from fixtures import Harness


class ConsumptionTests(unittest.TestCase):
    def test_generic_semantic_operation_consumed(self):
        h = Harness()
        result = h.generic_completed()
        self.assertTrue(result['fixture_semantic_recorded'])
        association = h.model.association()
        self.assertEqual(association['ref']['kind'], 'semantic-usage-association')
        self.assertEqual(association['payload']['source']['operation'], h.semantic.operation)
        self.assertEqual(association['payload']['source']['completion'], h.semantic.completion)
        self.assertFalse(any(result[k] for k in v.g.NO_GRANTS))

    def test_generic_independent_usage_reaches_one_native_application(self):
        h = Harness()
        h.generic_completed()
        observed = h.register()
        self.assertTrue(observed['fixture_usage_recorded'])
        self.assertEqual(observed['observation']['kind'], 'usage-observation')
        decided = h.recognize()
        self.assertEqual(decided['outcome'], 'allowed')
        h.handoff()
        begun = h.application()
        self.assertEqual(begun['owner_result']['application_outcome'], 'pending')
        applied = h.application('report-application')
        self.assertTrue(applied['fixture_entry_applied'])
        self.assertEqual(applied['owner_result']['application_outcome'], 'applied')
        self.assertEqual(applied['application_entry']['kind'], 'accounting-application-entry')
        self.assertEqual(applied['outbox']['kind'], 'accounting-outbox')
        owner = h.model._application._owner
        entry = owner.resolve(applied['owner_result']['entry'], 'usage-entry')
        self.assertEqual(entry['quantity'], h.usage.quantity)
        self.assertEqual(entry['projection'], h.usage.projection)

    def test_transformation_reference_only_completion_and_independent_usage(self):
        h = Harness(transformation=True)
        semantic = h.transformation_completed()
        association = h.model.association()
        self.assertTrue(semantic['fixture_semantic_recorded'])
        self.assertEqual(association['payload']['source']['transformation_completion'],
                         h.semantic.upstream.decision)
        h.register()
        decided = h.recognize()
        self.assertEqual(decided['outcome'], 'allowed')
        h.handoff()
        h.application()
        applied = h.application('report-application')
        self.assertEqual(applied['owner_result']['application_outcome'], 'applied')
        self.assertIsNotNone(applied['application_entry'])


if __name__ == '__main__':
    unittest.main()
