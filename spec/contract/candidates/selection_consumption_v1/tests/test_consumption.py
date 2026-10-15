"""CT65 end-to-end finite owner-to-consumer fixture chains."""
import copy
import unittest

import validate_selection_consumption as v
from fixtures import Harness


class SelectionConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = Harness()

    def setUp(self):
        self.h = copy.deepcopy(self.baseline)

    def test_actual_selected_context_and_dispatch_attempt(self):
        h = self.h
        selected = h.select(first=h.first['ref'])
        decision = h.model._selection.resolve(selected['decision'])
        self.assertEqual(decision['outcome'], 'selected')
        self.assertEqual(decision['selected'], h.first['ref'])
        context = h.context()
        self.assertEqual(context['path'], 'A')
        self.assertTrue(context['fixture_context_applied'])
        committed = h.model._contexts[-1]
        self.assertEqual(context['publication'], committed['publication']['ref'])
        self.assertEqual(committed['publication']['payload']['application'],
                         context['application'])
        self.assertEqual(committed['publication']['payload']['delivery'],
                         'untransported')
        slot = h.slot(h.first['ref'])
        attempt = h.dispatch(slot)
        self.assertEqual(attempt['path'], 'A')
        self.assertTrue(attempt['fixture_attempt_applied'])
        knowledge = h.model._dispatch[slot].knowledge()['outcome']
        self.assertEqual((knowledge['disposition'], knowledge['outcome']),
                         ('possibly_dispatched', 'unknown'))
        self.assertFalse(attempt['operation_authorized'])
        self.assertFalse(attempt['dispatch'])

    def test_no_send_allows_fresh_reselection_and_new_context(self):
        h = self.h
        h.select(first=h.first['ref'])
        first_context = h.context()['application']
        first_slot = h.slot(h.first['ref'])
        h.dispatch(first_slot)
        observed = h.dispatch(first_slot, 'observe',
                              evidence=h.observation(first_slot, 'not_sent'))
        self.assertEqual(observed['path'], 'A')
        outcome = h.model._dispatch[first_slot].knowledge()['outcome']
        self.assertEqual((outcome['disposition'], outcome['outcome']),
                         ('not_dispatched', 'failed'))
        selected = h.select(first=h.second['ref'], reason='reselection')
        self.assertEqual(h.model._selection.resolve(selected['decision'])['selected'],
                         h.second['ref'])
        second_context = h.context()
        self.assertEqual(second_context['path'], 'A')
        self.assertNotEqual(second_context['application'], first_context)
        second_slot = h.slot(h.second['ref'])
        attempt = h.dispatch(second_slot)
        self.assertEqual(attempt['path'], 'A')
        self.assertTrue(attempt['fixture_attempt_applied'])
        self.assertEqual(len(h.model._dispatch[first_slot]._attempts), 1)
        self.assertEqual(len(h.model._dispatch[second_slot]._attempts), 1)

    def test_complete_no_match_and_missing_measurement_are_distinct(self):
        h = self.h
        expensive = [h.builder.candidate(h.first['ref'], cost=200),
                     h.builder.candidate(h.second['ref'], cost=200)]
        no_match = h.select(candidates=expensive)
        self.assertEqual(h.model._selection.resolve(no_match['decision'])['outcome'],
                         'no-match')
        self.assertIsNone(h.model._selection._last_selected)
        with self.assertRaises(v.ERRORS):
            h.model.prepare_context(h.model._now)
        incomplete = [h.builder.candidate(h.first['ref'], cost=None),
                      h.builder.candidate(h.second['ref'], cost=200)]
        unresolved = h.select(candidates=incomplete)
        self.assertEqual(h.model._selection.resolve(unresolved['decision'])['outcome'],
                         'unresolved')
        self.assertIsNone(h.model._selection._last_selected)

    def test_possible_dispatch_blocks_other_target_without_erasing_observation(self):
        h = self.h
        h.select(first=h.first['ref'])
        h.context()
        first_slot = h.slot(h.first['ref'])
        h.dispatch(first_slot)
        blocked = h.select(first=h.second['ref'], reason='fallback')
        self.assertEqual(h.model._selection.resolve(blocked['decision'])['outcome'],
                         'unresolved')
        with self.assertRaises(v.ERRORS):
            h.model.prepare_context(h.model._now)
        observed = h.dispatch(first_slot, 'observe',
                              evidence=h.observation(first_slot, 'response_lost'))
        self.assertEqual(observed['path'], 'A')
        self.assertEqual(h.model._dispatch[first_slot].knowledge()['outcome']['outcome'],
                         'unknown')

    def test_governed_no_effect_resolution_reopens_fresh_target_path(self):
        h = self.h
        h.select(first=h.first['ref'])
        h.context()
        old_slot = h.slot(h.first['ref'])
        h.dispatch(old_slot)
        h.dispatch(old_slot, 'observe',
                   evidence=h.observation(old_slot, 'response_lost'))
        unresolved = h.select(first=h.second['ref'], reason='fallback')
        self.assertEqual(h.model._selection.resolve(unresolved['decision'])['outcome'],
                         'unresolved')
        resolution = h.resolution(old_slot, disposition='not_dispatched',
                                  outcome='failed', safe_action='none')
        reconciled = h.dispatch(old_slot, 'reconcile', evidence=resolution)
        self.assertEqual(reconciled['path'], 'A')
        self.assertEqual(h.model._dispatch[old_slot].knowledge()['outcome']['reconciliation'] is not None,
                         True)
        self.assertEqual(h.model._boundary(h.model._now)['state'],
                         'reconciled-no-effect')
        selected = h.select(first=h.second['ref'], reason='reselection')
        self.assertEqual(h.model._selection.resolve(selected['decision'])['selected'],
                         h.second['ref'])
        context = h.context()
        self.assertEqual(context['path'], 'A')
        new_slot = h.slot(h.second['ref'])
        new_attempt = h.dispatch(new_slot)
        self.assertEqual(new_attempt['path'], 'A')
        self.assertTrue(new_attempt['fixture_attempt_applied'])
        self.assertEqual(h.model._dispatch[old_slot].knowledge()['outcome']['disposition'],
                         'not_dispatched')



if __name__ == '__main__':
    unittest.main()
