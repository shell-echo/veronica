"""CT65 adverse owner/currentness and atomicity boundaries."""
import copy
import unittest
from unittest.mock import patch

import validate_selection_consumption as v
from fixtures import Harness


class SelectionConsumptionBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = Harness()

    def setUp(self):
        self.h = copy.deepcopy(self.baseline)

    def test_native_authority_and_source_digest_remain_checked(self):
        h = self.h
        event = dict(kind='selection', envelope=h.selection_envelope())
        row = next(x for x in event['envelope']['guards']
                   if x['payload']['role']=='authorization')
        body = copy.deepcopy(row['payload'])
        body['authority']['digest'] = v.c.digest('unrelated-authority')
        replacement = v.s.c.record('offering-selection-input', row['ref']['id'],
                                   body, row['ref']['revision'])
        event['envelope']['guards'] = [replacement if x==row else x
                                       for x in event['envelope']['guards']]
        with self.assertRaises(v.ERRORS) as rejected:
            h.model.apply(event)
        self.assertIn('guard-owner', str(rejected.exception))
        self.assertEqual(h.model.history(), [])

        database = copy.deepcopy(h.model._source['database'])
        database['current'][0]['digest'] = v.c.digest('wrong-source-bytes')
        with self.assertRaises(v.ERRORS):
            h.model.apply(dict(kind='source', database=database))
        self.assertEqual(h.model.history(), [])

    def test_context_cas_and_publication_share_one_atomic_commit(self):
        h = self.h
        h.select(first=h.first['ref'])
        event = h.context_event()
        wrong = copy.deepcopy(event)
        wrong['idempotency'] = 'ct65-context-wrong-head'
        wrong['expected'] = native_ref('context-application', 'wrong-head')
        refused = h.model.apply(wrong)
        self.assertEqual(refused['path'], 'B')
        self.assertIsNone(h.model._context_head)
        self.assertFalse(h.model._contexts)
        with self.assertRaises(v.d.SimulatedCrash) as before:
            h.model.apply(event, fail_at='before_commit')
        self.assertFalse(before.exception.committed)
        self.assertIsNone(h.model._context_head)
        self.assertFalse(h.model._contexts)
        with self.assertRaises(v.d.SimulatedCrash) as after:
            h.model.apply(event, fail_at='after_commit')
        self.assertTrue(after.exception.committed)
        committed = h.model._contexts[-1]
        self.assertEqual(committed['publication']['payload']['application'],
                         committed['application']['ref'])
        self.assertEqual(committed['publication']['payload']['delivery'],
                         'untransported')
        history = h.model.history()
        replay = h.model.apply(copy.deepcopy(event))
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_context_applied'])
        self.assertEqual(h.model.history(), history)

    def test_context_stage_rejects_live_owner_application_race(self):
        h = self.h
        h.select(first=h.first['ref'])
        event = h.context_event()
        before = h.model.history()
        source = copy.deepcopy(h.model._source['database'])
        original = v.c.validate
        raced = False

        def interleave(envelope, schemas=None):
            nonlocal raced
            result = original(envelope, schemas)
            if not raced:
                raced = True
                observed = h.model.apply(dict(kind='source', database=source))
                self.assertTrue(observed['source_observed'])
            return result

        with patch.object(v.c, 'validate', side_effect=interleave):
            with self.assertRaises(v.ERRORS) as rejected:
                h.model.apply(event)
        self.assertTrue(raced)
        self.assertIn('owner-application-race', str(rejected.exception))
        self.assertEqual(len(h.model.history()), len(before)+1)
        self.assertEqual(h.model.history()[-1]['kind'], 'source')
        self.assertIsNone(h.model._context_head)
        self.assertFalse(h.model._contexts)

    def test_complete_source_principal_and_full_retention_are_required(self):
        h = self.h
        inputs = copy.deepcopy(h.model._inputs)
        source = copy.deepcopy(inputs['source']['database']['records'][0])
        foreign = copy.deepcopy(source['payload'])
        foreign['lineage']['principal'] = v.c.digest('different-principal')
        extra = v.c.record('source', 'ct65-unselected-foreign', foreign)
        inputs['source']['database']['records'].append(extra)
        inputs['source']['database']['current'].append(extra['ref'])
        with self.assertRaises(v.ERRORS) as rejected:
            v.Model(**inputs)
        self.assertIn('source-principal-lineage', str(rejected.exception))

        inputs = copy.deepcopy(h.model._inputs)
        inputs['source']['entries'][0]['selected'] = ['u1']
        with self.assertRaises(v.ERRORS) as rejected:
            v.Model(**inputs)
        self.assertIn('no-implicit-pruning', str(rejected.exception))

    def test_shared_dispatch_identity_and_late_older_target_block_fallback(self):
        h = self.h
        h.select(first=h.first['ref'])
        h.context()
        first_slot = h.slot(h.first['ref'])
        h.dispatch(first_slot, idempotency='shared-cross-target-command')
        h.dispatch(first_slot, 'observe',
                   evidence=h.observation(first_slot, 'not_sent'))
        h.select(first=h.second['ref'], reason='reselection')
        h.context()
        second_slot = h.slot(h.second['ref'])
        shared = h.dispatch_envelope(second_slot,
            idempotency='shared-cross-target-command')
        with self.assertRaises(v.ERRORS) as rejected:
            h.model.apply(dict(kind='dispatch', slot=second_slot,
                envelope=shared, cut=h.model.dispatch_cut(second_slot, h.model._now)))
        self.assertIn('idempotency-conflict', str(rejected.exception))
        self.assertFalse(h.model._dispatch[second_slot]._attempts)

        incomplete = copy.deepcopy(h.model)
        incomplete._dispatch[first_slot]._history.pop()
        with self.assertRaises(v.ERRORS):
            incomplete.snapshot()
        missing_head = copy.deepcopy(h.model)
        missing_head._dispatch[first_slot]._head = None
        with self.assertRaises(v.ERRORS):
            missing_head.snapshot()
        missing_event = copy.deepcopy(h.model)
        missing_event._events.pop(0)
        with self.assertRaises(v.ERRORS):
            missing_event.snapshot()

        h.dispatch(second_slot)
        h.dispatch(second_slot, 'observe',
                   evidence=h.observation(second_slot, 'not_sent'))
        # A is no longer the last selected target. Its later contradictory
        # transport evidence must still be carried into every new use decision.
        late = h.dispatch(first_slot, 'observe',
                          evidence=h.observation(first_slot, 'accepted'))
        self.assertEqual(late['path'], 'A')
        self.assertEqual(h.model._dispatch[first_slot].knowledge()['outcome']['outcome'],
                         'unknown')
        blocked = h.select(first=h.first['ref'], reason='fallback')
        self.assertEqual(h.model._selection.resolve(blocked['decision'])['outcome'],
                         'unresolved')
        with self.assertRaises(v.ERRORS):
            h.model.prepare_context(h.model._now)

    def test_owner_successors_invalidate_old_context_and_dispatch_cut(self):
        h = self.h
        h.select(first=h.first['ref'])
        h.context()
        slot = h.slot(h.first['ref'])
        prior_context = h.model._context_head
        for change in ('offering-revoke', 'provider-successor', 'selection-policy'):
            with self.subTest(change=change):
                branch = copy.deepcopy(h)
                b, m = branch.builder, branch.model
                if change == 'offering-revoke':
                    envelope = b.envelope('offering', 'revoke',
                        dict(offering=branch.first['ref']), providers=[],
                        offerings=None, now=m._now)
                    m.apply(dict(kind='offering', envelope=envelope))
                elif change == 'provider-successor':
                    p = b.provider
                    p.consume(operation=b.operation, payload_digest=v.c.digest(branch.payload),
                              outcomes={'final_authorization':'refuse'})
                    index = next(i for i, owner in enumerate(m._providers)
                                 if owner.config_digest==p.m.config_digest)
                    m.apply(dict(kind='provider', slot=index,
                                 envelope=p.m.history()[-1]))
                else:
                    row = b.policy_row()
                    envelope = b.envelope('selection', 'policy',
                        dict(policy=row, previous=b.select_m._policy_revision),
                        providers=[], offerings=None, now=m._now)
                    m.apply(dict(kind='selection', envelope=envelope))
                self.assertEqual(m._context_head, prior_context)
                with self.assertRaises(v.ERRORS):
                    m.dispatch_cut(slot, m._now)

    def test_current_context_negative_and_conflict_do_not_resurrect(self):
        for kind in ('negative', 'conflict'):
            with self.subTest(kind=kind):
                h = copy.deepcopy(self.h)
                h.select(first=h.first['ref'])
                event = h.context_event(
                    denied_role='capacity-measurement' if kind=='negative' else None,
                    conflict_role='capacity-measurement' if kind=='conflict' else None)
                refused = h.model.apply(event)
                self.assertEqual(refused['path'], 'B')
                self.assertIsNone(h.model._context_head)
                # A new command identity and a fresh positive fixture predicate
                # cannot erase the current denial for this selected decision.
                fresh = h.model.apply(h.context_event())
                self.assertEqual(fresh['path'], 'B')
                self.assertIsNone(h.model._context_head)

    def test_dispatch_denial_and_same_target_retry_do_not_authorize_fallback(self):
        h = self.h
        h.select(first=h.first['ref'])
        h.context()
        slot = h.slot(h.first['ref'])
        cut = h.model.dispatch_cut(slot, h.model._now)
        denied = h.dispatch_envelope(slot, allowed={'authorization':False})
        first = h.model.apply(dict(kind='dispatch', slot=slot,
                                   envelope=denied, cut=cut))
        self.assertEqual(first['path'], 'B')
        self.assertFalse(h.model._dispatch[slot]._attempts)
        issued = next(row['ref'] for row in denied['guards']
                      if row['payload']['role']=='eligibility')
        self.assertEqual(h.model._eligibility_heads[slot], issued)
        fresh = h.dispatch_envelope(slot)
        successor = next(row['ref'] for row in fresh['guards']
                         if row['payload']['role']=='eligibility')
        self.assertGreater(int(successor['revision']), int(issued['revision']))
        second = h.model.apply(dict(kind='dispatch', slot=slot,
                                    envelope=fresh, cut=cut))
        self.assertEqual(second['path'], 'B')
        self.assertFalse(h.model._dispatch[slot]._attempts)
        history = h.model.history()
        replay = h.model.apply(dict(kind='dispatch', slot=slot,
                                   envelope=denied, cut=cut))
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_attempt_applied'])
        self.assertEqual(h.model._eligibility_heads[slot], successor)
        self.assertEqual(h.model.history(), history)

        other = copy.deepcopy(self.baseline)
        other.select(first=other.first['ref'])
        other.context()
        old_slot = other.slot(other.first['ref'])
        other.dispatch(old_slot)
        other.dispatch(old_slot, 'observe',
                       evidence=other.observation(old_slot, 'response_lost'))
        resolution = other.resolution(old_slot, disposition='possibly_dispatched',
                                      outcome='unknown', safe_action='retry')
        reconciled = other.dispatch(old_slot, 'reconcile', evidence=resolution)
        self.assertEqual(reconciled['path'], 'A')
        self.assertEqual(other.model._dispatch[old_slot].knowledge()['outcome']['disposition'],
                         'possibly_dispatched')
        blocked = other.select(first=other.second['ref'], reason='fallback')
        self.assertEqual(other.model._selection.resolve(blocked['decision'])['outcome'],
                         'unresolved')


def native_ref(kind, identity):
    return dict(kind=kind, id=identity, revision='1',
                digest=v.c.digest([kind, identity]))
