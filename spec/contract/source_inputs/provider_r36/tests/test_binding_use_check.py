from dataclasses import asdict, replace
import json
import sqlite3
import unittest

import binding_prerequisites as prerequisites
from binding_issuance import BINDING, BindingStore
from binding_use_check import DECISION_KIND, Decision, ProjectionSelection, compare_for_new_use, compare_with_projection
from projection_issuance import ProjectionStore
import provider
from test_binding_issuance import successor
from test_binding_prerequisites import OTHER_CUT, selection
from test_projection_issuance import revision as projection_revision
from test_projection_source_binding import fixture as projection_fixture


class BindingUseCheckTests(unittest.TestCase):
    def setUp(self):
        self.configure_binding(*selection())

    def configure_binding(self, inputs, key):
        self.inputs, self.key = inputs, key
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(self.db.close)
        self.store = BindingStore(self.db, json.loads(self.key), create=True)
        self.receipt = self.store.issue('first', expected=self.inputs, actual=self.inputs, predecessor=None)
        self.local = self.store.compare_local_current(expected_head=self.receipt.head,
                                                      expected_fact_digest=self.receipt.fact_digest)
        fact = json.loads(self.inputs.binding)
        self.subject = prerequisites.Ref(BINDING, **fact['identity'], digest=self.receipt.fact_digest)
        current_inputs = prerequisites.compare(self.inputs, self.inputs, expected_key=self.key)
        ref = prerequisites.Ref(DECISION_KIND, 'namespace', prerequisites.AUTHORITY,
                                'binding-use', 'one', OTHER_CUT)
        self.decision = self.seal(Decision(ref, self.subject, self.local.checkpoint,
                                           current_inputs.checkpoint, 'use'))

    @staticmethod
    def seal(decision):
        payload = asdict(decision)
        del payload['ref']['digest']
        return replace(decision, ref=replace(decision.ref, digest=provider.digest(provider.canonical(payload))))

    def observe(self, decision):
        return prerequisites.Observation(decision.ref, OTHER_CUT, self.local.checkpoint,
                                         'current', 'applicable')

    def arguments(self, **overrides):
        observation = self.observe(self.decision)
        arguments = dict(expected_head=self.receipt.head, selected_inputs=self.inputs,
                         observed_inputs=self.inputs, selected_decision=observation,
                         observed_decision=observation, decision=self.decision)
        return arguments | overrides

    def compare(self, **overrides):
        return compare_for_new_use(self.store, **self.arguments(**overrides))

    def compare_decision(self, decision, **overrides):
        observation = self.observe(decision)
        return self.compare(decision=decision, selected_decision=observation,
                            observed_decision=observation, **overrides)

    def test_independent_current_decision_composes_at_read_only_boundary(self):
        self.db.execute('PRAGMA query_only=1')
        result = self.compare()
        self.assertEqual(result.state, 'revalidated')
        self.assertRegex(result.checkpoint, r'^sha256:[0-9a-f]{64}$')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertFalse(self.db.in_transaction)
        recovered = self.store.recover('first', expected=self.inputs, actual=self.inputs,
                                       predecessor=None, expected_head=self.receipt.head)
        self.assertEqual(recovered, replace(self.receipt, historical_retry=True))

    def test_issuance_or_local_match_cannot_supply_the_explicit_decision(self):
        for non_decision in (None, self.receipt, self.local, {'outcome': 'use'}):
            with self.subTest(non_decision=non_decision):
                self.assertEqual(self.compare(decision=non_decision).reason, 'typed-binding-use-decision')
        self.assertEqual(self.compare(observed_decision=None).reason, 'typed-binding-use-observation')

    def test_revoked_decision_blocks_even_when_current_prerequisites_are_unavailable(self):
        revoked = self.seal(replace(self.decision, outcome='revoked'))
        result = self.compare_decision(revoked, observed_inputs=None)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', 'binding-use-revoked', None))

    def test_status_issuer_observation_cut_and_decision_digest_are_independent_checks(self):
        observation = self.observe(self.decision)
        self.assertEqual(self.compare(observed_decision=replace(observation, status='stale')).reason,
                         'binding-use-decision-not-current-applicable')
        self.assertEqual(self.compare(observed_decision=replace(observation, applicability='unknown')).reason,
                         'binding-use-decision-not-current-applicable')
        self.assertEqual(self.compare(observed_decision=replace(observation, cut_digest=self.receipt.fact_digest)).reason,
                         'binding-use-decision-drift')
        self.assertEqual(self.compare(decision=replace(self.decision, outcome='revoked')).reason,
                         'binding-use-decision-digest')
        private = self.seal(replace(self.decision, ref=replace(self.decision.ref, namespace_owner='Provider SDK')))
        self.assertEqual(self.compare_decision(private).reason, 'typed-binding-use-decision')

    def test_decision_and_observation_must_bind_exact_immutable_subject_and_local_cut(self):
        alternatives = (
            replace(self.decision, binding=replace(self.subject, local_identity='other-binding')),
            replace(self.decision, binding=replace(self.subject, revision='old')),
            replace(self.decision, binding=replace(self.subject, digest=OTHER_CUT)),
            replace(self.decision, binding_checkpoint=OTHER_CUT),
        )
        for changed in alternatives:
            with self.subTest(changed=changed):
                self.assertEqual(self.compare_decision(self.seal(changed)).reason, 'binding-use-decision-drift')
        observation = replace(self.observe(self.decision), context_digest=OTHER_CUT)
        self.assertEqual(self.compare(selected_decision=observation, observed_decision=observation).reason,
                         'binding-use-decision-drift')

    def test_use_branch_rechecks_each_prerequisite_and_the_decision_input_cut(self):
        for index, observation in enumerate(self.inputs.observations):
            with self.subTest(ref=observation.ref):
                rows = list(self.inputs.observations)
                rows[index] = replace(observation, status='withdrawn')
                self.assertEqual(self.compare(observed_inputs=replace(self.inputs, observations=tuple(rows))).reason,
                                 'prerequisite-not-current-applicable')
        rows = self.inputs.observations
        refreshed = replace(self.inputs, observations=(replace(rows[0], cut_digest=OTHER_CUT), *rows[1:]))
        self.assertEqual(self.compare(selected_inputs=refreshed, observed_inputs=refreshed).reason,
                         'binding-use-prerequisite-drift')
        new_cut = prerequisites.compare(refreshed, refreshed, expected_key=self.key)
        new_decision = self.seal(replace(self.decision, ref=replace(self.decision.ref, revision='two'),
                                         prerequisite_checkpoint=new_cut.checkpoint))
        self.assertEqual(self.compare(decision=new_decision, observed_decision=self.observe(new_decision),
                                      selected_inputs=refreshed, observed_inputs=refreshed).reason,
                         'binding-use-decision-drift')
        result = self.compare_decision(new_decision, selected_inputs=refreshed, observed_inputs=refreshed)
        self.assertEqual(result.state, 'revalidated')
        self.assertNotEqual(result.checkpoint, self.compare().checkpoint)

    def test_changed_scope_lineage_or_historical_binding_cannot_reuse_the_decision(self):
        for field, name, value in (
                ('scope', 'purpose', 'other-purpose'),
                ('lineage', 'tenant', {'space': 'tenant', 'local_identity': 'other',
                                       'namespace_owner': 'Lineage Authority'})):
            with self.subTest(field=field):
                fact = json.loads(self.inputs.binding)
                fact[field][name] = value
                changed = replace(self.inputs, binding=provider.canonical(fact))
                self.assertEqual(self.compare(selected_inputs=changed, observed_inputs=changed).reason,
                                 'binding-local-current')
        self.store.issue('second', expected=successor(self.inputs, 'two'),
                         actual=successor(self.inputs, 'two'), predecessor=self.receipt.head)
        self.assertEqual(self.compare().reason, 'binding-local-current')

    def select_projection(self, *, other_purpose=False):
        issued, key = projection_fixture()
        body = json.loads(issued.projection)
        if other_purpose:
            body['scope']['purpose'] = 'other-purpose'
            issued = replace(issued, projection=provider.encode(body),
                             read=replace(issued.read, purpose='other-purpose'))
        connection = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(connection.close)
        origin = (issued.source.issuer, issued.source.source_identity)
        store = ProjectionStore(connection, json.loads(key), expected_origin=origin, create=True)
        receipt = store.issue('projection', expected=issued, actual=issued, predecessor=None)
        selected = ProjectionSelection(store, receipt.head, issued, issued, issued)
        current = store.compare_local_current(expected_head=receipt.head, issued=issued,
                                              expected=issued, actual=issued)
        ref = prerequisites.Ref(prerequisites.PROJECTION, **body['identity'], digest=receipt.fact_digest)
        binding, binding_key = selection(basis=replace(self.inputs.basis, projection=ref))
        rows = tuple(replace(row, cut_digest=current.checkpoint) if row.ref == ref else row
                     for row in binding.observations)
        self.configure_binding(replace(binding, observations=rows), binding_key)
        return selected, receipt

    def compare_projection(self, projection, **overrides):
        return compare_with_projection(self.store, projection=projection, **self.arguments(**overrides))

    def test_use_rechecks_the_exact_projection_at_a_separate_read_only_cut(self):
        selected, receipt = self.select_projection()
        self.db.execute('PRAGMA query_only=1')
        selected.store.connection.execute('PRAGMA query_only=1')
        result = self.compare_projection(selected)
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertNotEqual(result.checkpoint, self.compare().checkpoint)
        self.assertFalse(self.db.in_transaction or selected.store.connection.in_transaction)
        recovered = selected.store.recover('projection', expected=selected.issued, actual=selected.issued,
                                            predecessor=None, expected_head=receipt.head)
        self.assertEqual(recovered, replace(receipt, historical_retry=True))

    def test_use_rejects_missing_or_new_projection_observation_until_decision_matches(self):
        selected, _ = self.select_projection()
        self.assertEqual(self.compare_projection(None).reason, 'typed-projection-selection')
        new_read = replace(selected.observed, read=replace(selected.observed.read, trust_revision='other'))
        self.assertEqual(self.compare_projection(replace(selected, selected=new_read, observed=new_read)).reason,
                         'binding-projection-cut-drift')
        revoked_read = replace(selected.observed, read=replace(selected.observed.read, source_status='revoked'))
        self.assertEqual(self.compare_projection(replace(selected, observed=revoked_read)).reason,
                         'projection-local-current')

    def test_use_rejects_a_superseded_projection_and_its_substitute(self):
        selected, first = self.select_projection()
        later = projection_revision(selected.issued)
        second = selected.store.issue('second', expected=later, actual=later, predecessor=first.head)
        self.assertEqual(self.compare_projection(selected).reason, 'projection-local-current')
        self.assertEqual(self.compare_projection(ProjectionSelection(selected.store, second.head, later,
                                                                      later, later)).reason,
                         'binding-projection-drift')

    def test_use_rejects_an_exact_projection_ref_with_incompatible_scope(self):
        selected, _ = self.select_projection(other_purpose=True)
        self.assertEqual(self.compare_projection(selected).reason, 'binding-projection-drift')

    def test_explicit_revocation_does_not_depend_on_projection_availability(self):
        self.select_projection()
        decision = self.seal(replace(self.decision, outcome='revoked'))
        observation = self.observe(decision)
        result = self.compare_projection(None, decision=decision, selected_decision=observation,
                                         observed_decision=observation, observed_inputs=None)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', 'binding-use-revoked', None))
