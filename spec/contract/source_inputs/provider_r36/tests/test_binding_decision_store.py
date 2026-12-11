from dataclasses import asdict, replace
import json
import sqlite3
import unittest

import binding_prerequisites as prerequisites
from binding_decision_store import BindingDecisionStore
from binding_issuance import BINDING, BindingStore
from binding_use_check import DECISION_KIND, Decision, ProjectionSelection, compare_for_new_use
from projection_issuance import ProjectionStore
import provider
from test_binding_prerequisites import OTHER_CUT, selection
from test_definition_issuance import MEMBERS
from test_projection_source_binding import fixture as projection_fixture


def seal(decision):
    body = asdict(decision)
    del body['ref']['digest']
    return replace(decision, ref=replace(decision.ref, digest=provider.digest(provider.canonical(body))))


class BindingDecisionStoreTests(unittest.TestCase):
    def connection(self):
        connection = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(connection.close)
        return connection

    def setUp(self):
        self.configure_binding(*selection())

    def configure_binding(self, inputs, key):
        self.inputs = inputs
        self.binding_db = self.connection()
        self.binding = BindingStore(self.binding_db, json.loads(key), create=True)
        self.issued = self.binding.issue('binding', expected=self.inputs, actual=self.inputs, predecessor=None)
        local = self.binding.compare_local_current(expected_head=self.issued.head,
                                                    expected_fact_digest=self.issued.fact_digest)
        checked = prerequisites.compare(self.inputs, self.inputs, expected_key=key)
        binding = json.loads(self.inputs.binding)
        self.subject = prerequisites.Ref(BINDING, **binding['identity'], digest=self.issued.fact_digest)
        self.identity = dict(space='namespace', namespace_owner=prerequisites.AUTHORITY,
                             local_identity='binding-use')
        ref = prerequisites.Ref(DECISION_KIND, **self.identity, revision='first', digest=OTHER_CUT)
        self.use = seal(Decision(ref, self.subject, local.checkpoint, checked.checkpoint, 'use'))
        self.revoke = seal(replace(self.use, ref=replace(ref, revision='revoke'), outcome='revoked'))
        self.db = self.connection()
        self.store = BindingDecisionStore(self.db, binding=self.subject, identity=self.identity, create=True)

    def snapshot(self):
        return tuple(self.db.execute('SELECT * FROM main.' + table + ' ORDER BY 1').fetchall()
                     for table in MEMBERS)

    def apply(self, decision=None, *, request='first', predecessor=None):
        chosen = self.use if decision is None else decision
        return self.store.apply(request, selected=chosen, observed=replace(chosen), predecessor=predecessor)

    def use_observation(self, recorded, selected, receipt):
        expected = prerequisites.Observation(selected.ref, receipt.head.event_digest,
                                             selected.binding_checkpoint, 'current', 'applicable')
        return compare_for_new_use(
            self.binding, expected_head=self.issued.head, selected_inputs=self.inputs,
            observed_inputs=self.inputs, selected_decision=expected,
            observed_decision=recorded.observation, decision=recorded.decision,
        )

    def test_applied_decision_current_state_and_intent_reopen_read_only(self):
        receipt = self.apply()
        before = self.snapshot()
        claim, versions, current, requests, intent = before
        self.assertEqual(len(claim), 1)
        event = receipt.head.event_digest
        self.assertEqual((current, requests, intent), ([(1, event)], [('first', event)], [(event, 'pending')]))
        self.assertEqual(json.loads(versions[0][2])['decision'], asdict(self.use))
        self.db.execute('PRAGMA query_only=1')
        store = BindingDecisionStore(self.db, binding=self.subject, identity=self.identity)
        read = store.read_current(expected_ref=self.use.ref, expected_head=receipt.head)
        self.assertEqual(read.decision, self.use)
        self.assertEqual(read.observation.cut_digest, event)
        self.assertTrue(read.unresolved)
        self.assertFalse(read.usable)
        self.assertEqual(self.use_observation(read, self.use, receipt).state, 'revalidated')
        self.assertEqual(self.snapshot(), before)

    def test_revoke_moves_current_without_rewriting_prior_decision(self):
        first = self.apply()
        revoked = self.apply(self.revoke, request='revoke', predecessor=first.head)
        read = self.store.read_current(expected_ref=self.revoke.ref, expected_head=revoked.head)
        self.assertEqual(self.use_observation(read, self.revoke, revoked).reason, 'binding-use-revoked')
        with self.assertRaisesRegex(ValueError, 'binding-decision-current-head'):
            self.store.read_current(expected_ref=self.use.ref, expected_head=first.head)
        with self.assertRaisesRegex(ValueError, 'binding-decision-current-reference'):
            self.store.read_current(expected_ref=self.use.ref, expected_head=revoked.head)
        original = self.store.recover('first', decision=self.use, predecessor=None, expected_head=revoked.head)
        self.assertEqual(original, replace(first, historical_retry=True))
        self.assertEqual(self.apply(), original)
        self.assertEqual(self.store.read_current(expected_ref=self.revoke.ref, expected_head=revoked.head), read)
        binding_history = self.binding.recover('binding', expected=self.inputs, actual=self.inputs,
                                               predecessor=None, expected_head=self.issued.head)
        self.assertEqual(binding_history, replace(self.issued, historical_retry=True))

    def test_wrong_subject_or_observed_decision_cannot_be_applied(self):
        other_binding = replace(self.subject, revision='unselected')
        alternate = seal(replace(self.use, binding=other_binding))
        with self.assertRaisesRegex(ValueError, 'binding-decision-subject'):
            self.apply(alternate)
        with self.assertRaisesRegex(ValueError, 'binding-decision-input-drift'):
            self.store.apply('first', selected=self.use, observed=self.revoke, predecessor=None)
        with self.assertRaisesRegex(ValueError, 'binding-use-decision-digest'):
            self.apply(replace(self.use, outcome='revoked'))
        self.assertEqual(self.snapshot(), ([], [], [], [], []))

    def test_every_initial_member_failure_rolls_back_the_state_and_intent(self):
        for table in MEMBERS:
            with self.subTest(table=table):
                self.db.execute(f"""CREATE TEMP TRIGGER fail_member BEFORE INSERT ON main.{table}
                                    BEGIN SELECT RAISE(ABORT, 'forced-failure'); END""")
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'forced-failure'):
                        self.apply()
                    self.assertEqual(self.snapshot(), ([], [], [], [], []))
                    self.assertFalse(self.db.in_transaction)
                finally:
                    self.db.execute('DROP TRIGGER fail_member')
        self.assertTrue(self.apply().publication_intent)

    def test_current_read_rejects_incomplete_publication_and_mismatched_reopen(self):
        receipt = self.apply()
        changed_subject = replace(self.subject, digest=OTHER_CUT)
        with self.assertRaisesRegex(ValueError, 'definition-store-key'):
            BindingDecisionStore(self.db, binding=changed_subject, identity=self.identity)
        self.db.execute('DELETE FROM main.definition_publication')
        with self.assertRaisesRegex(ValueError, 'definition-history-publication'):
            self.store.read_current(expected_ref=self.use.ref, expected_head=receipt.head)
        self.assertFalse(self.db.in_transaction)

    def prepare_projection(self):
        issued, projection_key = projection_fixture()
        origin = (issued.source.issuer, issued.source.source_identity)
        store = ProjectionStore(self.connection(), json.loads(projection_key), expected_origin=origin, create=True)
        receipt = store.issue('projection', expected=issued, actual=issued, predecessor=None)
        projection = ProjectionSelection(store, receipt.head, issued, issued, issued)
        checked = store.compare_local_current(expected_head=receipt.head, issued=issued,
                                              expected=issued, actual=issued)
        body = json.loads(issued.projection)
        ref = prerequisites.Ref(prerequisites.PROJECTION, **body['identity'], digest=receipt.fact_digest)
        inputs, key = selection(basis=replace(self.inputs.basis, projection=ref))
        observations = tuple(replace(row, cut_digest=checked.checkpoint) if row.ref == ref else row
                             for row in inputs.observations)
        self.configure_binding(replace(inputs, observations=observations), key)
        return projection

    def compare_from_journal(self, receipt, *, decision=None, projection=None, observation=None):
        selected = self.use if decision is None else decision
        expected = prerequisites.Observation(selected.ref, receipt.head.event_digest,
                                             selected.binding_checkpoint, 'current', 'applicable')
        return self.store.compare_current_for_new_use(
            self.binding, expected_binding_head=self.issued.head, selected_inputs=self.inputs,
            observed_inputs=self.inputs, selected_decision=expected if observation is None else observation,
            decision_head=receipt.head, projection=projection,
        )

    def test_current_journal_decision_composes_with_binding_and_projection(self):
        projection = self.prepare_projection()
        receipt = self.apply()
        before = self.snapshot()
        for connection in (self.db, self.binding_db, projection.store.connection):
            connection.execute('PRAGMA query_only=1')
        result = self.compare_from_journal(receipt, projection=projection)
        self.assertEqual(result.reason, 'binding-projection-checkpoint-only')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(any(connection.in_transaction for connection in (
            self.db, self.binding_db, projection.store.connection,
        )))
        self.assertEqual(self.compare_from_journal(receipt).reason, 'typed-projection-selection')

    def test_composition_requires_the_journals_exact_decision_cut_and_context(self):
        projection = self.prepare_projection()
        receipt = self.apply()
        actual = self.store.read_current(expected_ref=self.use.ref, expected_head=receipt.head).observation
        for field in ('cut_digest', 'context_digest'):
            with self.subTest(field=field):
                changed = replace(actual, **{field: OTHER_CUT})
                result = self.compare_from_journal(receipt, projection=projection, observation=changed)
                self.assertEqual((result.state, result.reason), ('blocked', 'binding-use-decision-drift'))

    def test_revocation_blocks_from_journal_and_keeps_prior_receipt(self):
        first = self.apply()
        revoked = self.apply(self.revoke, request='revoke', predecessor=first.head)
        self.assertEqual(self.compare_from_journal(first).reason, 'binding-decision-local-current')
        self.assertEqual(self.compare_from_journal(revoked).reason, 'binding-decision-local-current')
        result = self.compare_from_journal(revoked, decision=self.revoke)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', 'binding-use-revoked', None))
        old = self.store.recover('first', decision=self.use, predecessor=None, expected_head=revoked.head)
        self.assertEqual(old, replace(first, historical_retry=True))
