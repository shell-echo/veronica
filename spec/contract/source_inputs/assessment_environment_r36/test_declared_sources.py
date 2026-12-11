from dataclasses import replace
import unittest

from evidence_trust_r36.model import Ref

from .declaration import CONTRACT_OWNER, ENVIRONMENT_OWNER, Gap
from .restricted_test import (
    ADMISSION_OWNER, AUTHORIZATION_OWNER, Admission, AdmissionEnvironmentInputs,
    AdmissionEnvironmentObservation, AdmissionObservation, AuthorizationObservation,
    DeclaredSourceObservation, EnvironmentObservation, EnvironmentScope, Execution,
    admission_subject_ref, compare_admission_environment, compare_restricted_test,
    declared_source_observation_digest,
)
from .test_declaration import complete_declaration, seal as seal_declaration
from .test_restricted_test import ref, seal_admission, seal_admission_environment, seal_execution


def seal_source(value):
    return replace(value, reference=replace(value.reference, digest=declared_source_observation_digest(value)))


class DeclaredSourcesTest(unittest.TestCase):
    def setUp(self):
        self.bind(complete_declaration(purpose='restricted-test', validity=(2, 30)))

    def bind(self, declaration, *, execution_tick=20, package=None):
        self.declaration = declaration
        self.execution_tick = execution_tick
        environment = declaration.reference
        scope = EnvironmentScope(declaration.tenant, declaration.principal, declaration.lineage)
        contract = next(cut.source for cut in declaration.source_cuts if cut.source.kind == 'ContractRevision')
        if package is None:
            package = Ref(contract.owner, contract.identity, contract.revision, contract.digest)
        admission = Admission(
            ref(ADMISSION_OWNER, 'admission'), package, environment,
            ref('BP02 Compatibility Qualification Authority', 'profile'), ref('Fixture Authority', 'fixture'),
            declaration.purpose, 'scope-one', 'admitted', 10, 30, environment_scope=scope,
        )
        subject = admission_subject_ref(admission)
        admission_environment = seal_admission_environment(AdmissionEnvironmentObservation(
            ref(ENVIRONMENT_OWNER, 'environment-at-admission'), subject, environment, 'authorized-current', 10, 12,
        ))
        self.admission_sources = self.observations('admission', subject, 10)
        self.admission_inputs = AdmissionEnvironmentInputs(
            admission_environment, admission_environment, self.admission_sources, self.admission_sources)
        self.admission = seal_admission(replace(admission, environment_observations=(
            admission_environment.reference, *(item.reference for item in self.admission_sources))))
        self.execution = seal_execution(Execution(
            ref('Fixture Test Executor', 'execution'), self.admission.reference, package, environment,
            admission.profile, admission.fixture, admission.purpose, admission.scope,
            ref('Fixture Actor Authority', 'actor'), ref(AUTHORIZATION_OWNER, 'authorization'),
            'prepared', execution_tick, execution_tick + 4, environment_scope=scope,
        ))
        self.admission_observation = AdmissionObservation(
            ref(ADMISSION_OWNER, 'admission-read'), self.admission.reference, environment,
            'admitted', execution_tick, execution_tick + 2,
        )
        self.environment_observation = EnvironmentObservation(
            environment, 'authorized-current', execution_tick, execution_tick + 2)
        self.authorization = AuthorizationObservation(
            self.execution.authorization, self.execution.reference, environment, self.execution.actor,
            'authorized-current', execution_tick, execution_tick + 2,
        )
        self.execution_sources = self.observations('execution', self.execution.reference, execution_tick)

    def observations(self, phase, consumer, now):
        return tuple(seal_source(DeclaredSourceObservation(
            ref(cut.source.owner, f'{phase}-source-{index}'), self.declaration.reference, consumer,
            phase, cut, 'authorized-current', now, now + 2,
        )) for index, cut in enumerate(self.declaration.source_cuts))

    def compare_admission(self, **changes):
        inputs = dict(selected=self.admission, admission=self.admission, declaration=self.declaration,
                      inputs=self.admission_inputs, now=10)
        inputs.update(changes)
        return compare_admission_environment(**inputs)

    def compare_execution(self, **changes):
        inputs = dict(selected=self.execution, execution=self.execution, selected_admission=self.admission,
                      admission=self.admission, selected_admission_observation=self.admission_observation,
                      admission_observation=self.admission_observation, selected_environment=self.environment_observation,
                      environment=self.environment_observation, selected_authorization=self.authorization,
                      authorization=self.authorization, now=self.execution_tick, declaration=self.declaration,
                      selected_source=self.execution_sources, source=self.execution_sources,
                      admission_environment=self.admission_inputs)
        inputs.update(changes)
        return compare_restricted_test(**inputs)

    def assert_comparison(self, result, reason):
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason.endswith('-fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def check_sources_in_both_phases(self, change, reason):
        admission_sources = change(self.admission_sources)
        inputs = replace(self.admission_inputs, selected_source=admission_sources, source=admission_sources)
        self.assert_comparison(self.compare_admission(inputs=inputs), 'admission-environment-' + reason)
        current = change(self.execution_sources)
        self.assert_comparison(self.compare_execution(selected_source=current, source=current),
                               'restricted-test-environment-' + reason)

    def test_issuance_and_execution_compare_every_declared_source(self):
        self.assertGreater(len({item.reference.owner for item in self.execution_sources}), 1)
        self.assert_comparison(self.compare_admission(), 'admission-environment-fixture-only')
        self.assert_comparison(self.compare_execution(), 'restricted-test-environment-fixture-only')

    def test_missing_extra_and_empty_observation_sequences_are_rejected(self):
        for change in (lambda items: items[:-1], lambda items: items + items[:1], lambda items: ()):
            self.check_sources_in_both_phases(change, 'source-coverage')
        self.assert_comparison(self.compare_execution(source=self.execution_sources[:-1]),
                               'restricted-test-environment-source-coverage')

    def test_reordered_and_duplicated_observations_cannot_substitute_for_another_source(self):
        for change in (lambda items: tuple(reversed(items)), lambda items: items[:-1] + items[:1]):
            self.check_sources_in_both_phases(change, 'source-binding')

    def test_wrong_source_cut_and_wrong_consumer_fail_independently(self):
        def drift(items):
            item = items[-1]
            source_cut = item.source_cut
            cut, = source_cut.cuts
            drifted = replace(cut, reference=replace(cut.reference, identity='different-cut'))
            return items[:-1] + (seal_source(replace(item, source_cut=replace(source_cut, cuts=(drifted,)))),)

        self.check_sources_in_both_phases(drift, 'source-binding')
        self.check_sources_in_both_phases(lambda items: items[:-1] + (seal_source(replace(
            items[-1], consumer=ref(items[-1].consumer.owner, 'different-consumer'))),), 'source-binding')

    def test_negative_or_unknown_source_status_blocks_both_phases(self):
        for status in ('revoked', 'missing', 'unresolved'):
            with self.subTest(status=status):
                self.check_sources_in_both_phases(lambda items: items[:-1] + (
                    seal_source(replace(items[-1], status=status)),), 'source-current')

    def test_selection_rejects_bad_owner_wrong_tick_and_relabelled_digest(self):
        for changes in ({'reference': ref(ENVIRONMENT_OWNER, 'environment-cannot-observe-source')},
                        {'observed_at': 1}):
            with self.subTest(changes=changes):
                self.check_sources_in_both_phases(lambda items: items[:-1] + (
                    seal_source(replace(items[-1], **changes)),), 'source-selection')
        self.check_sources_in_both_phases(lambda items: items[:-1] + (
            replace(items[-1], expires_at=items[-1].expires_at + 1),), 'source-selection')
        changed = self.execution_sources[:-1] + (seal_source(replace(
            self.execution_sources[-1], expires_at=24)),)
        self.assert_comparison(self.compare_execution(source=changed),
                               'restricted-test-environment-source-selection')

    def test_same_tick_source_observations_remain_phase_specific(self):
        self.bind(self.declaration, execution_tick=10)
        self.assert_comparison(self.compare_execution(), 'restricted-test-environment-fixture-only')
        self.check_sources_in_both_phases(lambda items: items[:-1] + (seal_source(replace(
            items[-1], phase='execution' if items[-1].phase == 'admission' else 'admission')),),
            'source-binding')
        self.assert_comparison(self.compare_execution(selected_source=self.admission_sources,
                                                      source=self.admission_sources),
                               'restricted-test-environment-source-binding')

    def test_execution_rejects_a_resealed_historical_observation_identity(self):
        self.bind(self.declaration, execution_tick=10)
        history = self.admission_sources[-1].reference
        conflicting = seal_source(replace(self.execution_sources[-1], reference=history))
        self.assertNotEqual(conflicting.reference.digest, history.digest)
        current = self.execution_sources[:-1] + (conflicting,)
        self.assert_comparison(self.compare_execution(selected_source=current, source=current),
                               'restricted-test-environment-source-history-conflict')
        next_revision = seal_source(replace(conflicting, reference=replace(history, revision='2')))
        current = self.execution_sources[:-1] + (next_revision,)
        self.assert_comparison(self.compare_execution(selected_source=current, source=current),
                               'restricted-test-environment-fixture-only')

    def test_issued_admission_locks_the_historical_observation_for_each_source(self):
        for index in (0, len(self.admission_sources) - 1):
            with self.subTest(index=index):
                changed = seal_source(replace(self.admission_sources[index],
                                               reference=ref(self.admission_sources[index].reference.owner,
                                                             'alternate-read')))
                history = self.admission_sources[:index] + (changed,) + self.admission_sources[index + 1:]
                inputs = replace(self.admission_inputs, selected_source=history, source=history)
                reason = 'admission-environment-observation-references'
                self.assert_comparison(self.compare_admission(inputs=inputs), reason)
                self.assert_comparison(self.compare_execution(admission_environment=inputs), reason)

    def test_full_declaration_requires_exact_scope_package_and_effective_window(self):
        scope = self.admission.environment_scope
        for changed in (replace(scope, tenant='another-tenant'), replace(scope, principal='another-principal'),
                        replace(scope, lineage=('another-lineage',)), None):
            modified = seal_admission(replace(self.admission, environment_scope=changed,
                                               environment_observations=None))
            self.assert_comparison(self.compare_admission(selected=modified, admission=modified),
                                   'admission-environment-declaration')
        self.bind(self.declaration, package=ref(CONTRACT_OWNER, 'foreign-package'))
        self.assert_comparison(self.compare_admission(), 'admission-environment-declaration')
        self.assert_comparison(self.compare_execution(), 'restricted-test-environment-declaration')
        self.bind(complete_declaration(purpose='restricted-test', validity=(2, 20)))
        self.assert_comparison(self.compare_admission(), 'admission-environment-fixture-only')
        self.assert_comparison(self.compare_execution(), 'restricted-test-environment-declaration')

    def test_declared_cut_gap_blocks_both_consumers(self):
        cuts = self.declaration.source_cuts
        cut, = cuts[-1].cuts
        missing = replace(cuts[-1], cuts=(replace(cut, reference=Gap('cut unavailable')),))
        self.bind(seal_declaration(replace(self.declaration, source_cuts=cuts[:-1] + (missing,))))
        self.assert_comparison(self.compare_admission(), 'admission-environment-declaration')
        self.assert_comparison(self.compare_execution(), 'restricted-test-environment-declaration')
