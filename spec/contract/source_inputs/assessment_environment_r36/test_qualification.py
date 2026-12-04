from dataclasses import replace
import sqlite3
import unittest

from .declaration import Claim
from .lifecycle import Change, EnvironmentStore, revision_scope
from .qualification import (
    Coverage, ImplementationTest, Requirements, WitnessObservation, compare_qualification,
    environment_differences, requirements_digest, witness_digest,
)
from .test_current_use import execution_fixture
from .test_declaration import complete_declaration, seal
from .test_lifecycle import authorization_for
from .test_restricted_test import ref


def seal_witness(observation):
    return replace(observation, reference=replace(observation.reference, digest=witness_digest(observation)))


class QualificationTest(unittest.TestCase):
    def setUp(self):
        left = complete_declaration(purpose='restricted-test', validity=(2, 30))
        right = seal(replace(left, reference=replace(left.reference, identity='second-environment'),
                             tenant='other-tenant', lineage=('other-lineage',)))
        self.actor = ref('Fixture actor', 'actor')
        stores, heads = zip(*(self.issue(value) for value in (left, right)))
        self.stores, self.heads = stores, heads
        fixtures = tuple(execution_fixture(value, self.actor, head.checkpoint, label=label)[1]
                         for value, head, label in zip((left, right), heads, ('left', 'right')))
        implementations = tuple(ref('Fixture implementation authority', label) for label in ('impl-left', 'impl-right'))
        self.requirements = Requirements(
            fixtures[0]['admission'].profile, fixtures[0]['admission'].package,
            ref('Fixture Witness authority', 'replacement-witness'),
            ref('Fixture Witness observer', 'observer'), implementations,
            ('isolation_policy', 'platform'), ('cancellation', 'failure', 'recovery'),
        )
        self.pair = tuple(self.run_for(label, implementation, fixture)
                          for label, implementation, fixture in zip(('left', 'right'), implementations, fixtures))
        self.differences = ('lineage', 'reference', 'tenant')

    def issue(self, declaration, *, request='first'):
        connection = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(connection.close)
        scope = revision_scope(declaration)
        store = EnvironmentStore(connection, scope=scope, create=True)
        change = Change(request, 'issue', scope, None, declaration, self.actor, 5)
        auth = authorization_for(change)
        head = store.apply(selected=change, observed=change, selected_authorization=auth, authorization=auth, now=5).head
        return store, head

    def run_for(self, label, implementation, fixture):
        observation = seal_witness(WitnessObservation(
            ref(self.requirements.observer.owner, label + '-observation'), self.requirements.observer,
            requirements_digest(self.requirements), implementation, fixture['admission'].reference,
            fixture['execution'].reference, fixture['declaration'].reference, fixture['environment'].checkpoint,
            ref('Fixture engine owner', label + '-engine'), ref('Fixture state owner', label + '-state'),
            ref('Fixture failure observer', label + '-failure'),
            tuple(Coverage(case, 'satisfied') for case in self.requirements.required_cases), 20, 22,
        ))
        return ImplementationTest(
            implementation, fixture['admission'], fixture['execution'], fixture['declaration'],
            fixture['admission_environment'], fixture['admission_observation'], fixture['environment'],
            fixture['authorization'], fixture['source'], observation,
        )

    def compare(self, **changes):
        arguments = dict(requirements=self.requirements, selected=self.pair, observed=self.pair, stores=self.stores,
                         differences=self.differences, now=20)
        arguments.update(changes)
        return compare_qualification(**arguments)

    def assert_comparison(self, result, reason):
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason.endswith('-fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def with_witness(self, observation):
        return self.pair[0], replace(self.pair[1], witness=observation)

    def test_different_environments_keep_own_current_head_and_qualified_common_fields(self):
        self.assertEqual(environment_differences(self.pair[0].declaration, self.pair[1].declaration), self.differences)
        self.assert_comparison(self.compare(), 'qualification-environment-fixture-only')
        self.assert_comparison(self.compare(stores=(self.stores[0], self.stores[0])),
                               'restricted-test-environment-local-current')

    def test_same_environment_can_supply_two_separately_admitted_implementations(self):
        left, right = self.pair
        fixture = execution_fixture(left.declaration, self.actor, self.heads[0].checkpoint, label='right')[1]
        pair = left, self.run_for('right', right.implementation, fixture)
        self.assert_comparison(self.compare(selected=pair, observed=pair, stores=(self.stores[0], self.stores[0]),
                                            differences=()), 'qualification-environment-fixture-only')

    def test_current_replacement_or_revocation_on_either_side_blocks_pair(self):
        for index, action in ((0, 'replace'), (1, 'revoke')):
            with self.subTest(index=index):
                self.setUp()
                current = self.pair[index].declaration
                successor = seal(replace(current, reference=replace(current.reference, revision='2')))
                change = Change('successor', action, revision_scope(current), self.heads[index],
                                successor if action == 'replace' else None, self.actor, 18)
                auth = authorization_for(change)
                self.stores[index].apply(selected=change, observed=change, selected_authorization=auth,
                                         authorization=auth, now=18)
                self.assert_comparison(self.compare(), 'restricted-test-environment-local-current')

    def test_wrong_observation_environment_checkpoint_admission_execution_or_implementation_is_rejected(self):
        left, right = self.pair
        for field in ('environment', 'checkpoint', 'admission', 'execution', 'implementation'):
            with self.subTest(field=field):
                wrong = seal_witness(replace(right.witness, **{field: getattr(left.witness, field)}))
                pair = self.with_witness(wrong)
                self.assert_comparison(self.compare(selected=pair, observed=pair), 'qualification-witness-binding')

    def test_digest_and_independent_selection_bind_witness_coverage_and_identity(self):
        witness = self.pair[1].witness
        altered = replace(witness, expires_at=23)
        pair = self.with_witness(altered)
        self.assert_comparison(self.compare(selected=pair, observed=pair), 'qualification-witness-digest')
        self.assert_comparison(self.compare(observed=self.with_witness(seal_witness(altered))),
                               'qualification-witness-selection')
        requirements = replace(self.requirements, witness=ref('Fixture Witness authority', 'different'))
        self.assert_comparison(self.compare(requirements=requirements), 'qualification-witness-input')

    def test_missing_failed_and_unknown_required_coverage_block(self):
        witness = self.pair[1].witness
        for coverage, reason in (
            (witness.coverage[:-1], 'qualification-witness-coverage'),
            (tuple(reversed(witness.coverage)), 'qualification-witness-coverage'),
            ((replace(witness.coverage[0], outcome='failed'), *witness.coverage[1:]), 'qualification-witness-outcome'),
            ((replace(witness.coverage[0], outcome='unresolved'), *witness.coverage[1:]), 'qualification-witness-outcome'),
        ):
            with self.subTest(coverage=coverage):
                pair = self.with_witness(seal_witness(replace(witness, coverage=coverage)))
                self.assert_comparison(self.compare(selected=pair, observed=pair), reason)

    def test_shared_authoritative_engine_or_state_fails_with_different_revision(self):
        left, right = self.pair
        for field in ('engine', 'state_authority'):
            with self.subTest(field=field):
                shared = replace(getattr(left.witness, field), revision='2')
                pair = self.with_witness(seal_witness(replace(right.witness, **{field: shared})))
                self.assert_comparison(self.compare(selected=pair, observed=pair), 'qualification-shared-authority')

    def test_missing_or_extra_environment_difference_blocks(self):
        for differences in (self.differences[:-1], (*self.differences, 'toolchain'), ()):
            self.assert_comparison(self.compare(differences=differences), 'qualification-differences')

    def test_incompatible_required_condition_blocks_even_with_complete_differences(self):
        left, right = self.pair
        claims = tuple(Claim(claim.name, replace(claim.value, identities=(
            replace(claim.value.identities[0], identity='other-platform'),))) if claim.name == 'platform' else claim
            for claim in right.declaration.claims)
        declaration = seal(replace(right.declaration, claims=claims))
        store, head = self.issue(declaration)
        fixture = execution_fixture(declaration, self.actor, head.checkpoint, label='right')[1]
        pair = left, self.run_for('right', right.implementation, fixture)
        self.assert_comparison(self.compare(selected=pair, observed=pair, stores=(self.stores[0], store),
                                            differences=('lineage', 'platform', 'reference', 'tenant')),
                               'qualification-common-condition')

    def test_consistent_business_purpose_does_not_supply_a_restricted_test(self):
        for index, label in enumerate(('left', 'right')):
            with self.subTest(side=label):
                original = self.pair[index]
                declaration = seal(replace(original.declaration, purpose='production-business-traffic'))
                store, head = self.issue(declaration)
                fixture = execution_fixture(declaration, self.actor, head.checkpoint, label=label)[1]
                run = self.run_for(label, original.implementation, fixture)
                pair = self.pair[:index] + (run,) + self.pair[index + 1:]
                stores = self.stores[:index] + (store,) + self.stores[index + 1:]
                self.assert_comparison(self.compare(selected=pair, observed=pair, stores=stores,
                                                    differences=('lineage', 'purpose', 'reference', 'tenant')),
                                       'qualification-test-purpose')

    def test_one_observation_revision_cannot_claim_two_implementation_bindings(self):
        left, right = self.pair
        reference = left.current_admission.reference
        overlapping = replace(right.current_admission, reference=reference)
        pair = left, replace(right, current_admission=overlapping)
        self.assert_comparison(self.compare(selected=pair, observed=pair), 'qualification-observation-conflict')
        next_revision = replace(reference, revision='2')
        pair = left, replace(right, current_admission=replace(overlapping, reference=next_revision))
        self.assert_comparison(self.compare(selected=pair, observed=pair), 'qualification-environment-fixture-only')

    def test_supplied_environment_heads_cannot_conflict_with_each_other(self):
        left, right = self.pair
        topology = tuple(Claim(claim.name, replace(claim.value, description='another topology'))
                         if claim.name == 'topology' else claim for claim in left.declaration.claims)
        for declaration, request, differences in (
            (seal(replace(left.declaration, claims=topology)), 'first', ('reference', 'topology')),
            (left.declaration, 'alternative-issuance', ()),
            (seal(replace(left.declaration, tenant='different-tenant')), 'first', ('reference', 'tenant')),
        ):
            with self.subTest(request=request, differences=differences):
                store, head = self.issue(declaration, request=request)
                fixture = execution_fixture(declaration, self.actor, head.checkpoint, label='right')[1]
                pair = left, self.run_for('right', right.implementation, fixture)
                self.assert_comparison(self.compare(selected=pair, observed=pair, stores=(self.stores[0], store),
                                                    differences=differences),
                                       'qualification-environment-conflict')
