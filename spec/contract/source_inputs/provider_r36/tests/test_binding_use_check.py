from dataclasses import asdict, replace
import json
import sqlite3
import unittest

import binding_prerequisites as prerequisites
from binding_issuance import BINDING, BindingStore
from binding_use_check import DECISION_KIND, Decision, compare_for_new_use
import provider
from test_binding_issuance import successor
from test_binding_prerequisites import OTHER_CUT, selection


class BindingUseCheckTests(unittest.TestCase):
    def setUp(self):
        self.inputs, self.key = selection()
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

    def compare(self, **overrides):
        observation = self.observe(self.decision)
        arguments = dict(expected_head=self.receipt.head, selected_inputs=self.inputs,
                         observed_inputs=self.inputs, selected_decision=observation,
                         observed_decision=observation, decision=self.decision)
        return compare_for_new_use(self.store, **(arguments | overrides))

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
