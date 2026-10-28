"""The nonempty CT67/CT68 activation set is a current owner observation."""
import unittest
from unittest.mock import patch

import validate_formal_set as v
from fixtures import Harness, shared_ready


class FormalSetConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lifecycle = shared_ready()

    def test_actual_one_member_empty_dependency_set(self):
        h = Harness(self.lifecycle)
        member = v.member_projection(h.live.mod, h.live.provider)
        self.assertEqual(member['dependencies'], [])
        self.assertEqual(member['admission'], h.live.admission)
        self.assertEqual(member['package'], h.live.formal.native_package['ref'])
        self.assertEqual(h.live.formal.module_document['content']['public_profiles'], [])
        self.assertEqual(h.live.formal.native_definition['payload']['dependencies'], [])
        assemble, seen, result = h.enact('assemble')
        body = h.model.resolve(result['decision'])
        self.assertEqual(body['outcome'], 'current')
        self.assertEqual(body['formal_set'], h.model.status()['issued_set'])
        self.assertEqual(h.model.resolve(body['formal_set'])['members'], [member])
        self.assertEqual(h.model.resolve(body['formal_set'])['required_instances'],
                         [member['instance']])
        self.assertTrue(result['fixture_current'])
        for key in v.l.NO_GRANTS:
            self.assertFalse(result[key], key)
        consume, later, consumed = h.enact('consume')
        self.assertEqual(h.model.resolve(consumed['decision'])['outcome'], 'current')
        self.assertEqual(h.model.resolve(consumed['decision'])['formal_set'], body['formal_set'])
        self.assertNotEqual(assemble['request']['idempotency'],
                            consume['request']['idempotency'])
        self.assertEqual(len(h.model.history()), 4)
        # Constructor reuse must preserve the complete real positive journal,
        # not merely the empty-owner shape checked by the focused cache tests.
        history = h.model.history()
        with patch.object(v, '_TEMPLATE_CACHE_ENABLED', False), \
                patch.object(v, '_SCHEMA_CACHE_ENABLED', False), \
                patch.object(v, '_CANONICAL_CACHE_ENABLED', False):
            uncached = v.Model(h.config, history)
        self.assertTrue(v.m.same(uncached.snapshot(), h.model.snapshot()))

    def test_missing_member_proof_is_unresolved_and_not_a_set(self):
        h = Harness(self.lifecycle)
        e, observed, result = h.enact('assemble', member=None)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])
        self.assertFalse(result['fixture_current'])
        self.assertEqual(len(h.model.history()), 2)

    def test_negative_independent_set_guard_cannot_issue(self):
        h = Harness(self.lifecycle)
        e, observed, result = h.enact('assemble', outcomes={'authorization': 'refuse'})
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'denied')
        self.assertIsNone(h.model.status()['issued_set'])
        self.assertFalse(result['fixture_current'])


if __name__ == '__main__':
    unittest.main()
