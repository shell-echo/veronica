"""Cross-owner negative and recovery cases for the finite CT66 profile."""
import copy
import unittest

import validate_semantic_usage as v
from fixtures import Harness, auth_fixture


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = Harness()
        cls.baseline.generic_completed()

    def fresh(self):
        h = copy.deepcopy(self.baseline)
        h.usage.now = max(h.usage.now, h.semantic.model._now)
        return h

    def reject(self, h, event, code=None):
        before = h.model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            h.model.apply(event)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(h.model.snapshot(), before)
        return caught.exception

    def test_completed_semantics_cannot_authorize_denied_or_unknown_usage(self):
        for effect, outcome in (('deny', 'denied'), ('unknown', 'unresolved')):
            with self.subTest(effect=effect):
                h = self.fresh()
                h.register()
                decision = h.recognize(effect=effect)
                self.assertEqual(decision['outcome'], outcome)
                h.handoff()
                self.reject(h, h.application_event(), 'decision-not-current-allowed')
                self.assertEqual(h.model._application._owner.snapshot()['entries'], [])
                self.assertEqual(h.model._application.snapshot()['records'], [])

    def test_failed_semantics_can_still_have_nonzero_allowed_usage(self):
        h = Harness()
        semantic = h.generic_completed('failed', 'unknown')
        self.assertEqual(h.semantic.model.resolve(semantic['decision'])['outcome'], 'unresolved')
        self.assertEqual(h.model.association()['payload']['source']['consumption_outcome'], 'unresolved')
        h.register()
        self.assertEqual(h.recognize()['outcome'], 'allowed')
        h.handoff()
        h.application()
        applied = h.application('report-application')
        entry = h.model._application._owner.resolve(applied['owner_result']['entry'], 'usage-entry')
        self.assertEqual(entry['quantity'], dict(coefficient='1000', scale=3))
        self.assertTrue(applied['fixture_entry_applied'])

    def test_no_source_is_unresolved_but_explicit_zero_is_original_usage(self):
        h = self.fresh()
        absent = h.recognize()
        self.assertEqual(absent['outcome'], 'unresolved')
        self.assertFalse(absent['no_usage_attested'])
        h.usage.quantity = dict(coefficient='0', scale=3)
        h.register()
        allowed = h.recognize()
        self.assertEqual(allowed['outcome'], 'allowed')
        self.assertFalse(allowed['no_usage_attested'])
        h.handoff()
        h.application()
        applied = h.application('report-application')
        entry = h.model._application._owner.resolve(applied['owner_result']['entry'], 'usage-entry')
        self.assertEqual(entry['quantity'], dict(coefficient='0', scale=3))

    def test_duplicate_conflict_and_late_source_preserve_original(self):
        h = self.fresh()
        first = h.register()['observation']
        same = h.usage.evidence(
            provenance=[v.provenance(h.model.association())],
            source_cut=h.usage.body(h.usage.context)['source_cut'])
        self.assertEqual(h.register(evidence=same)['observation'], first)
        original = h.recognize()['decision']
        late = h.usage.evidence(
            'late', provenance=[v.provenance(h.model.association())],
            source_cut=h.usage.body(h.usage.context)['source_cut'],
            source=auth_fixture.ext('usage-source', 'late'), duplicate_key='late-one')
        h.register(evidence=late)
        self.assertEqual(h.model._usage.resolve(original, 'usage-recognition')['outcome'], 'allowed')
        self.assertEqual(len(h.model._usage._observations), 2)
        h.handoff()
        too_late = h.usage.evidence(
            'post-handoff', provenance=[v.provenance(h.model.association())],
            source_cut=h.usage.body(h.usage.context)['source_cut'])
        self.reject(h, h._event('usage', envelope=h.usage.envelope('register', evidence=too_late)),
                    'accounting-cut-sealed')
        self.assertEqual(len(h.model._application._owner._observations), 2)

        conflict = self.fresh()
        conflict.register()
        different = conflict.usage.evidence(
            'conflict', provenance=[v.provenance(conflict.model.association())],
            source_cut=conflict.usage.body(conflict.usage.context)['source_cut'],
            source=auth_fixture.ext('usage-source', 'conflict'),
            quantity=dict(coefficient='2000', scale=3), duplicate_key='different')
        conflict.register(evidence=different)
        self.assertEqual(conflict.recognize()['outcome'], 'unresolved')
        self.assertEqual(len(conflict.model._usage._observations), 2)

    def test_wrong_association_and_measurement_cannot_rebind(self):
        for field, wrong, code in (
            ('accounting', auth_fixture.ext('accounting-operation', 'wrong'), 'semantic-operation-association'),
            ('scope', auth_fixture.scope('two'), 'semantic-surface-scope'),
            ('port', auth_fixture.ext('port', 'wrong'), 'semantic-surface-scope'),
            ('profile', auth_fixture.ext('profile', 'wrong'), 'semantic-surface-scope'),
            ('sources', [auth_fixture.ext('artifact-revision', 'wrong')], 'semantic-source-cut'),
        ):
            with self.subTest(field=field):
                h = Harness()
                if field in ('port', 'profile'):
                    h.semantic.body['surface'][field] = wrong
                elif field == 'sources':
                    h.semantic.body['sources'] = wrong
                    h.semantic.body['source_cut'] = v.g.source_cut(wrong)
                else:
                    h.semantic.body[field] = wrong
                envelope = h.semantic.envelope('revise', now=10)
                self.reject(h, h._event('semantic', envelope=envelope), code)

        h = Harness()
        envelope = h.semantic.envelope('revise', now=10)
        envelope['request']['actor'] = auth_fixture.actor('two')
        envelope['guards'] = [v.c.record(row['ref']['kind'], row['ref']['id'],
                               dict(row['payload'], command_digest=v.g.command_digest(
                                   h.semantic.model.config_digest, envelope['request'])),
                               row['ref']['revision']) for row in envelope['guards']]
        self.reject(h, h._event('semantic', envelope=envelope), 'request-binding')

        h = self.fresh()
        cut = h.usage.body(h.usage.context)['source_cut']
        alien = h.usage.evidence('alien', provenance=[auth_fixture.ext('protected-provenance', 'alien')],
                                 source_cut=cut)
        self.reject(h, h._event('usage', envelope=h.usage.envelope('register', evidence=alien)),
                    'source-semantic-association')
        h = self.fresh()
        valid = h.usage.evidence(provenance=[v.provenance(h.model.association())],
                                 source_cut=h.usage.body(h.usage.context)['source_cut'])
        envelope = h.usage.envelope('register', evidence=valid)
        forged = dict(v.provenance(h.model.association()), digest=v.c.digest('unknown-association'))
        unrelated = v.c.record('source-evidence', 'unrelated-ct66-provenance',
            dict(h.usage.body(valid), provenance=[forged]))
        envelope['database']['records'].append(unrelated)
        envelope = h.usage.sign(envelope)
        self.reject(h, h._event('usage', envelope=envelope), 'unqualified-semantic-provenance')
        h = self.fresh()
        h.register()
        alternate = h.usage.evidence(
            'other-occurrence', occurrence='other-occurrence',
            conflict_key=v.u.occurrence(h.usage.projection, 'other-occurrence'),
            provenance=[v.provenance(h.model.association())],
            source_cut=h.usage.body(h.usage.context)['source_cut'])
        self.reject(h, h._event('usage', envelope=h.usage.envelope('register', evidence=alternate)),
                    'fixed-measurement-profile')

    def test_nonapplication_lost_response_replays_without_new_fact(self):
        for kind in ('semantic', 'usage', 'handoff'):
            with self.subTest(kind=kind):
                if kind == 'semantic':
                    h = Harness()
                    event = h._event(kind, envelope=h.semantic.envelope('revise', now=10))
                else:
                    h = self.fresh()
                    if kind == 'usage':
                        evidence = h.usage.evidence(
                            provenance=[v.provenance(h.model.association())],
                            source_cut=h.usage.body(h.usage.context)['source_cut'])
                        event = h._event(kind, envelope=h.usage.envelope('register', evidence=evidence))
                    else:
                        h.register()
                        h.recognize()
                        event = h._event(kind, expected=h.model.usage_cut())
                with self.assertRaises(v.a.SimulatedCrash) as caught:
                    h.model.apply(event, fail_at='after_commit')
                self.assertTrue(caught.exception.committed)
                history = h.model.history()
                self.assertEqual(history[-1]['response'], 'lost')
                recovered = v.Model(**h.model._inputs, history=history)
                self.assertEqual(recovered.snapshot(), h.model.snapshot())
                before = h.model.snapshot()
                replay = h.model.apply(event)
                self.assertTrue(replay['historical_replay'])
                self.assertFalse(any(replay[name] for name in (
                    'fixture_semantic_recorded', 'fixture_usage_recorded', 'fixture_entry_applied')))
                self.assertEqual(h.model.snapshot(), before)

    def test_new_semantic_head_requires_consumption_but_old_usage_can_apply(self):
        h = self.fresh()
        h.semantic_apply('decide')
        envelope = h.usage.envelope('register', evidence=h.usage.evidence(
            provenance=[v.provenance(self.baseline.model.association())],
            source_cut=h.usage.body(h.usage.context)['source_cut']))
        self.reject(h, h._event('usage', envelope=envelope), 'current-semantic-consumption')

        h = self.fresh()
        h.register()
        h.recognize()
        original = h.usage.decision
        h.semantic_apply('revise')
        self.reject(h, h._event('usage', envelope=h.usage.envelope('register', evidence=h.usage.evidence(
            'after-revision', provenance=[v.provenance(self.baseline.model.association())],
            source_cut=h.usage.body(h.usage.context)['source_cut']))), 'fixed-current-operation')
        h.handoff()
        h.application()
        applied = h.application('report-application')
        self.assertEqual(applied['owner_result']['application_outcome'], 'applied')
        self.assertEqual(h.model._application._owner.resolve(original, 'usage-recognition')['outcome'], 'allowed')

    def test_unknown_application_reconciles_exact_decision(self):
        h = self.fresh()
        h.register()
        h.recognize()
        h.handoff()
        h.application()
        unknown = h.application('report-application', outcome='unknown')
        self.assertEqual(unknown['owner_result']['application_outcome'], 'unknown')
        self.assertIsNone(unknown['application_entry'])
        self.assertEqual(h.model._application._owner.snapshot()['entries'], [])
        self.reject(h, h.application_event(), 'application-uncertain-or-already-applied')
        applied = h.application('reconcile-application', outcome='applied')
        self.assertEqual(applied['owner_result']['application_outcome'], 'applied')
        self.assertTrue(applied['fixture_entry_applied'])
        self.assertEqual(len(h.model._application._owner.snapshot()['entries']), 1)

    def test_application_faults_and_changed_replay_do_not_duplicate_entry(self):
        h = self.fresh()
        h.register()
        h.recognize()
        h.handoff()
        h.application()
        event = h.application_event('report-application')
        before = h.model.snapshot()
        with self.assertRaises(v.a.SimulatedCrash) as before_error:
            h.model.apply(event, fail_at='before_commit')
        self.assertFalse(before_error.exception.committed)
        self.assertEqual(h.model.snapshot(), before)
        with self.assertRaises(v.a.SimulatedCrash) as after_error:
            h.model.apply(event, fail_at='after_commit')
        self.assertTrue(after_error.exception.committed)
        self.assertEqual(h.model.history()[-1]['response'], 'lost')
        self.assertEqual(h.model.knowledge(event['idempotency'])['outcome'], 'unknown')
        count = len(h.model.history())
        before_recovery = h.model._application.snapshot()
        self.assertEqual(len(h.model._application._owner.snapshot()['entries']), 1)
        restored = v.Model(**h.model._inputs, history=h.model.history())
        self.assertEqual(restored.snapshot(), h.model.snapshot())
        replay = h.model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_entry_applied'])
        self.assertEqual(len(h.model.history()), count)
        recovery = h._event('recover', command=event['idempotency'])
        with self.assertRaises(v.a.SimulatedCrash) as recovery_error:
            h.model.apply(recovery, fail_at='after_commit')
        self.assertTrue(recovery_error.exception.committed)
        self.assertEqual(h.model.history()[-1]['response'], 'lost')
        self.assertEqual(h.model.knowledge(event['idempotency'])['outcome'], 'applied')
        restored = v.Model(**h.model._inputs, history=h.model.history())
        self.assertEqual(restored.snapshot(), h.model.snapshot())
        before_replay = h.model.snapshot()
        recovered = h.model.apply(recovery)
        self.assertEqual(recovered['outcome'], 'applied')
        self.assertTrue(recovered['historical_replay'])
        self.assertEqual(h.model.snapshot(), before_replay)
        after_recovery = h.model._application.snapshot()
        self.assertEqual(before_recovery['owner'], after_recovery['owner'])
        self.assertEqual(before_recovery['applied'], after_recovery['applied'])
        self.assertEqual(before_recovery['records'], after_recovery['records'][:-1])
        self.assertEqual(after_recovery['records'][-1]['ref']['kind'], 'accounting-reconciliation')
        changed = copy.deepcopy(event)
        changed['envelope']['owner_envelope']['request']['now'] += 1
        self.reject(h, changed, 'idempotency-conflict')

    def test_transformation_provider_mismatch_and_corrupt_owner_stop(self):
        h = Harness(transformation=True,
                    accounting_binding=auth_fixture.ext('provider-binding', 'wrong'))
        h.transformation_completed()
        with self.assertRaises(v.ERRORS) as caught:
            h.model.association()
        self.assertEqual(caught.exception.code, 'transformation-provider')

        h = self.fresh()
        evidence = h.usage.evidence(provenance=[v.provenance(h.model.association())],
                                    source_cut=h.usage.body(h.usage.context)['source_cut'])
        event = h._event('usage', envelope=h.usage.envelope('register', evidence=evidence))
        h.model._events.pop()
        with self.assertRaises(v.ERRORS) as caught:
            h.model.apply(event)
        self.assertIn(caught.exception.code, ('owned-composition-integrity', 'owned-state-integrity'))


if __name__ == '__main__':
    unittest.main()
