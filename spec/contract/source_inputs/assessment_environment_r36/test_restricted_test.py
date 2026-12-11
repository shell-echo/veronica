from dataclasses import replace
import hashlib
import unittest

from evidence_trust_r36.model import Ref

from .restricted_test import (ADMISSION_OWNER, AUTHORIZATION_OWNER, CONTRACT_OWNER, ENVIRONMENT_OWNER,
                               Admission, AdmissionEnvironmentInputs, AdmissionEnvironmentObservation,
                               AdmissionObservation, AdmissionSourceObservation, AuthorizationObservation,
                               EnvironmentDeclaration, EnvironmentObservation, EnvironmentSourceObservation,
                               Execution, admission_digest, admission_environment_digest, admission_source_digest,
                               admission_subject_ref, compare_admission_environment, compare_restricted_test,
                               environment_digest, execution_digest, source_observation_digest)


def ref(owner, identity, revision='1'):
    digest = hashlib.sha256(f'{owner}\n{identity}\n{revision}'.encode('ascii')).hexdigest()
    return Ref(owner, identity, revision, 'sha256:' + digest)


def seal_admission(value):
    return replace(value, reference=replace(value.reference, digest=admission_digest(value)))


def seal_execution(value):
    return replace(value, reference=replace(value.reference, digest=execution_digest(value)))


def seal_source(value):
    return replace(value, reference=replace(value.reference, digest=source_observation_digest(value)))


def seal_admission_environment(value):
    return replace(value, reference=replace(value.reference, digest=admission_environment_digest(value)))


def seal_admission_source(value):
    return replace(value, reference=replace(value.reference, digest=admission_source_digest(value)))


class RestrictedTest(unittest.TestCase):
    def setUp(self):
        template = EnvironmentDeclaration(ref(ENVIRONMENT_OWNER, 'environment', '7'),
                                          ref(CONTRACT_OWNER, 'package'), ref(CONTRACT_OWNER, 'package-cut'),
                                          'restricted-test', 'scope-one')
        self.environment = replace(template.revision, digest=environment_digest(template))
        self.declaration = replace(template, revision=self.environment)
        admission = Admission(
            ref(ADMISSION_OWNER, 'admission'), self.declaration.package, self.environment,
            ref('BP02 Compatibility Qualification Authority', 'profile'), ref('Fixture Authority', 'fixture'),
            'restricted-test', 'scope-one', 'admitted', 10, 30,
        )
        subject = admission_subject_ref(admission)
        self.admission_environment = seal_admission_environment(AdmissionEnvironmentObservation(
            ref(ENVIRONMENT_OWNER, 'admission-environment-read'), subject, self.environment,
            'authorized-current', 10, 12))
        self.admission_source = seal_admission_source(AdmissionSourceObservation(
            ref(CONTRACT_OWNER, 'admission-package-read'), subject, self.environment,
            self.declaration.package, self.declaration.package_cut, 'authorized-current', 10, 12))
        self.admission = seal_admission(replace(admission, environment_observations=(
            self.admission_environment.reference, self.admission_source.reference)))
        self.execution = seal_execution(Execution(
            ref('Fixture Test Executor', 'execution'), self.admission.reference, self.admission.package,
            self.environment, self.admission.profile, self.admission.fixture, self.admission.purpose,
            self.admission.scope, ref('Fixture Actor Authority', 'actor'),
            ref(AUTHORIZATION_OWNER, 'authorization'), 'prepared', 20, 25,
        ))
        self.admission_observation = AdmissionObservation(
            ref(ADMISSION_OWNER, 'admission-read'), self.admission.reference, self.environment, 'admitted', 20, 22)
        self.environment_observation = EnvironmentObservation(self.environment, 'authorized-current', 20, 22)
        self.authorization_observation = AuthorizationObservation(
            self.execution.authorization, self.execution.reference, self.environment, self.execution.actor,
            'authorized-current', 20, 22)
        self.source_observation = seal_source(EnvironmentSourceObservation(
            ref(CONTRACT_OWNER, 'package-read'), self.environment, self.execution.reference,
            self.declaration.package, self.declaration.package_cut, 'authorized-current', 20, 22))

    def issuance_inputs(self, *, environment, source):
        return AdmissionEnvironmentInputs(environment, environment, source, source)

    def check_issuance(self, **changes):
        values = dict(selected=self.admission, admission=self.admission, declaration=self.declaration, now=10,
                      inputs=self.issuance_inputs(environment=self.admission_environment, source=self.admission_source))
        values.update(changes)
        return compare_admission_environment(**values)

    def check(self, **changes):
        values = dict(selected=self.execution, execution=self.execution,
                      selected_admission=self.admission, admission=self.admission,
                      selected_admission_observation=self.admission_observation,
                      admission_observation=self.admission_observation,
                      selected_environment=self.environment_observation, environment=self.environment_observation,
                      selected_authorization=self.authorization_observation,
                      authorization=self.authorization_observation, now=20,
                      declaration=self.declaration, selected_source=self.source_observation,
                      source=self.source_observation,
                      admission_environment=self.issuance_inputs(
                          environment=self.admission_environment, source=self.admission_source))
        values.update(changes)
        return compare_restricted_test(**values)

    def assert_result(self, result, state, reason):
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_exact_admission_environment_and_execution_are_revalidated(self):
        self.assert_result(self.check(), 'revalidated', 'restricted-test-environment-fixture-only')

    def test_binding_and_revision_mismatches_stop_before_positive_result(self):
        cases = (
            ('package', ref(CONTRACT_OWNER, 'other-package'), 'restricted-test-binding'),
            ('profile', ref('BP02 Compatibility Qualification Authority', 'other-profile'), 'restricted-test-binding'),
            ('fixture', ref('Fixture Authority', 'other-fixture'), 'restricted-test-binding'),
            ('purpose', 'other-purpose', 'restricted-test-binding'),
            ('scope', 'other-scope', 'restricted-test-binding'),
            ('environment', ref(ENVIRONMENT_OWNER, 'environment', '8'), 'restricted-test-binding'),
        )
        for field, value, reason in cases:
            with self.subTest(field=field):
                changed = seal_execution(replace(self.execution, **{field: value}))
                authorization = replace(self.authorization_observation, execution=changed.reference,
                                        environment=changed.environment)
                self.assert_result(self.check(selected=changed, execution=changed,
                                              selected_authorization=authorization,
                                              authorization=authorization), 'unresolved', reason)

    def test_environment_revision_change_is_not_a_host_label_match(self):
        for revision in (ref(ENVIRONMENT_OWNER, 'environment', '8'),
                         replace(self.environment, digest='sha256:' + '0' * 64)):
            with self.subTest(revision=revision):
                changed = replace(self.environment_observation, revision=revision)
                self.assert_result(self.check(selected_environment=changed, environment=changed),
                                   'unresolved', 'restricted-test-environment-revision')

    def test_denied_unresolved_revoked_and_expired_observations_block(self):
        cases = (
            ('admission', replace(self.admission, status='unresolved'), 'restricted-test-admission-outcome'),
            ('environment', replace(self.environment_observation, status='revoked'), 'restricted-test-environment-current'),
            ('authorization', replace(self.authorization_observation, status='denied'), 'restricted-test-authorization-outcome'),
            ('expiry', replace(self.environment_observation, expires_at=20), 'restricted-test-environment-selection'),
        )
        for name, value, reason in cases:
            with self.subTest(name=name):
                if name == 'admission':
                    changed = seal_admission(value)
                    changed_execution = seal_execution(replace(
                        self.execution, admission=changed.reference))
                    changed_observation = replace(self.admission_observation, admission=changed.reference)
                    changed_authorization = replace(self.authorization_observation,
                                                    execution=changed_execution.reference)
                    args = {'selected_admission': changed, 'admission': changed,
                            'selected': changed_execution, 'execution': changed_execution,
                            'selected_admission_observation': changed_observation,
                            'admission_observation': changed_observation,
                            'selected_authorization': changed_authorization, 'authorization': changed_authorization}
                elif name == 'environment' or name == 'expiry':
                    args = {'selected_environment': value, 'environment': value}
                else:
                    args = {'selected_authorization': value, 'authorization': value}
                self.assert_result(self.check(**args), 'unresolved', reason)

    def test_observations_bind_their_current_decision_and_execution(self):
        bad_admission_observation = replace(
            self.admission_observation, admission=ref(ADMISSION_OWNER, 'other-decision'))
        self.assert_result(self.check(selected_admission_observation=bad_admission_observation,
                                      admission_observation=bad_admission_observation),
                           'unresolved', 'restricted-test-observation-binding')
        bad_authorization = replace(self.authorization_observation, execution=ref('Fixture Test Executor', 'other'))
        self.assert_result(self.check(selected_authorization=bad_authorization, authorization=bad_authorization),
                           'unresolved', 'restricted-test-observation-binding')
        bad_authorization = replace(self.authorization_observation, authorization=ref(
            AUTHORIZATION_OWNER, self.execution.authorization.identity, '2'))
        self.assert_result(self.check(selected_authorization=bad_authorization, authorization=bad_authorization),
                           'unresolved', 'restricted-test-observation-binding')

    def test_selected_and_observed_inputs_must_be_equal(self):
        changed = seal_execution(replace(self.execution, scope='other-scope'))
        self.assert_result(self.check(execution=changed), 'unresolved', 'restricted-test-execution-selection')
        changed_environment = replace(self.environment_observation, observed_at=19)
        self.assert_result(self.check(environment=changed_environment), 'unresolved',
                           'restricted-test-environment-selection')

    def test_execution_expiry_is_rejected_as_invalid_input(self):
        changed = seal_execution(replace(self.execution, expires_at=20))
        self.assert_result(self.check(selected=changed, execution=changed), 'unresolved',
                           'restricted-test-execution-selection')

    def test_current_admission_outcomes_override_historical_admitted(self):
        for status in ('denied', 'unresolved'):
            with self.subTest(status=status):
                read = replace(self.admission_observation, status=status)
                self.assert_result(self.check(selected_admission_observation=read, admission_observation=read),
                                   'unresolved', 'restricted-test-admission-outcome')

    def test_future_or_expired_admission_cannot_supply_the_current_execution(self):
        for window in ((21, 30), (10, 20)):
            with self.subTest(window=window):
                admission = seal_admission(replace(self.admission, observed_at=window[0], expires_at=window[1]))
                execution = seal_execution(replace(self.execution, admission=admission.reference))
                read = replace(self.admission_observation, admission=admission.reference)
                authorization = replace(self.authorization_observation, execution=execution.reference)
                self.assert_result(self.check(selected=execution, execution=execution,
                                              selected_admission=admission, admission=admission,
                                              selected_admission_observation=read, admission_observation=read,
                                              selected_authorization=authorization, authorization=authorization),
                                   'unresolved', 'restricted-test-validity')

    def test_execution_state_must_be_prepared(self):
        for status in ('failed', 'unresolved'):
            with self.subTest(status=status):
                execution = seal_execution(replace(self.execution, status=status))
                authorization = replace(self.authorization_observation, execution=execution.reference)
                self.assert_result(self.check(selected=execution, execution=execution,
                                              selected_authorization=authorization, authorization=authorization),
                                   'unresolved', 'restricted-test-execution-state')

    def test_environment_authority_and_unknown_state_block(self):
        wrong = replace(self.environment_observation, revision=replace(self.environment, owner=ADMISSION_OWNER))
        self.assert_result(self.check(selected_environment=wrong, environment=wrong),
                           'unresolved', 'restricted-test-environment-selection')
        unknown = replace(self.environment_observation, status='unresolved')
        self.assert_result(self.check(selected_environment=unknown, environment=unknown),
                           'unresolved', 'restricted-test-environment-current')

    def test_replay_of_all_observations_at_a_later_tick_is_rejected(self):
        self.assert_result(self.check(now=21), 'unresolved', 'restricted-test-admission-observation-selection')
        self.assert_result(self.check(now=20.0), 'unresolved', 'restricted-test-tick')

    def test_out_of_range_candidate_windows_are_rejected_before_serialization(self):
        for expires_at in (2**63, 10**5000):
            self.assert_result(self.check(execution=replace(self.execution, expires_at=expires_at)),
                               'unresolved', 'restricted-test-execution-selection')
            self.assert_result(self.check(admission=replace(self.admission, expires_at=expires_at)),
                               'unresolved', 'restricted-test-admission-selection')

    def test_missing_or_rewritten_declaration_cannot_supply_source_cut(self):
        for declaration in (None, replace(self.declaration, package_cut=None),
                            replace(self.declaration, package_cut=ref(CONTRACT_OWNER, 'other-cut')),
                            replace(self.declaration, scope='other-scope')):
            with self.subTest(declaration=declaration):
                self.assert_result(self.check(declaration=declaration), 'unresolved',
                                   'restricted-test-environment-declaration')

    def test_current_source_must_keep_declared_cut_under_same_environment_digest(self):
        for field, value in (
            ('package', ref(CONTRACT_OWNER, 'package', '2')),
            ('package_cut', ref(CONTRACT_OWNER, 'package-cut', '2')),
            ('package_cut', replace(self.declaration.package_cut, digest='sha256:' + '0' * 64)),
            ('environment', ref(ENVIRONMENT_OWNER, 'environment', '8')),
            ('execution', ref(self.execution.reference.owner, 'other-execution')),
        ):
            with self.subTest(field=field, value=value):
                observation = seal_source(replace(self.source_observation, **{field: value}))
                self.assert_result(self.check(selected_source=observation, source=observation), 'unresolved',
                                   'restricted-test-environment-source-binding')

    def test_revoked_missing_or_unknown_source_blocks_unchanged_environment(self):
        for status in ('revoked', 'missing', 'unresolved'):
            with self.subTest(status=status):
                observation = seal_source(replace(self.source_observation, status=status))
                self.assert_result(self.check(selected_source=observation, source=observation), 'unresolved',
                                   'restricted-test-environment-source-current')

    def test_source_observation_requires_current_independent_selection(self):
        wrong_owner = replace(self.source_observation.reference, owner=ENVIRONMENT_OWNER)
        changed_selection = seal_source(replace(self.source_observation, reference=ref(CONTRACT_OWNER, 'other-read')))
        self.assert_result(self.check(source=changed_selection), 'unresolved',
                           'restricted-test-environment-source-selection')
        for observation in (None, seal_source(replace(self.source_observation, reference=wrong_owner)),
                            replace(self.source_observation, reference=self.declaration.package),
                            seal_source(replace(self.source_observation, observed_at=19)),
                            seal_source(replace(self.source_observation, observed_at=21)),
                            seal_source(replace(self.source_observation, expires_at=20))):
            with self.subTest(observation=observation):
                self.assert_result(self.check(selected_source=observation, source=observation), 'unresolved',
                                   'restricted-test-environment-source-selection')

    def test_historical_source_reference_cannot_be_rebound_to_a_fresh_execution(self):
        execution = seal_execution(replace(self.execution, observed_at=21))
        admission = replace(self.admission_observation, observed_at=21)
        environment = replace(self.environment_observation, observed_at=21)
        authorization = replace(self.authorization_observation, execution=execution.reference, observed_at=21)
        current = dict(selected=execution, execution=execution, now=21,
                       selected_admission_observation=admission, admission_observation=admission,
                       selected_environment=environment, environment=environment,
                       selected_authorization=authorization, authorization=authorization)
        relabeled = replace(self.source_observation, execution=execution.reference, observed_at=21, expires_at=24)
        self.assert_result(self.check(selected_source=relabeled, source=relabeled, **current), 'unresolved',
                           'restricted-test-environment-source-selection')
        fresh = seal_source(replace(relabeled, reference=ref(CONTRACT_OWNER, 'fresh-package-read')))
        self.assert_result(self.check(selected_source=fresh, source=fresh, **current), 'revalidated',
                           'restricted-test-environment-fixture-only')

    def test_current_issuance_and_fresh_execution_use_their_own_observations(self):
        self.assert_result(self.check_issuance(), 'revalidated', 'admission-environment-fixture-only')
        self.assert_result(self.check(), 'revalidated', 'restricted-test-environment-fixture-only')
        self.assert_result(self.check(admission_environment=None), 'unresolved', 'admission-environment-inputs')
        wrong_phase = self.issuance_inputs(environment=self.admission_environment, source=self.source_observation)
        self.assert_result(self.check(admission_environment=wrong_phase), 'unresolved',
                           'admission-environment-source-selection')
        self.assert_result(self.check(selected_source=self.admission_source, source=self.admission_source),
                           'unresolved', 'restricted-test-environment-source-selection')

    def test_issuance_requires_exact_positive_candidate_at_its_issuance_tick(self):
        changed = seal_admission(replace(self.admission, fixture=ref('Fixture Authority', 'other-fixture')))
        self.assert_result(self.check_issuance(admission=changed), 'unresolved', 'admission-environment-candidate')
        for status in ('denied', 'unresolved'):
            changed = seal_admission(replace(self.admission, status=status))
            self.assert_result(self.check_issuance(selected=changed, admission=changed), 'unresolved',
                               'admission-environment-phase')
        self.assert_result(self.check_issuance(now=20), 'unresolved', 'admission-environment-phase')
        self.assert_result(self.check_issuance(now=True), 'unresolved', 'admission-environment-tick')

    def test_issuance_uses_the_declared_environment_for_that_purpose_and_scope(self):
        for field, value in (
            ('purpose', 'other-purpose'),
            ('scope', 'other-scope'),
            ('package', ref(CONTRACT_OWNER, 'other-package')),
            ('environment', ref(ENVIRONMENT_OWNER, 'environment', '8')),
        ):
            with self.subTest(field=field):
                changed = seal_admission(replace(self.admission, **{field: value}))
                self.assert_result(self.check_issuance(selected=changed, admission=changed), 'unresolved',
                                   'admission-environment-declaration')

    def test_issuance_environment_observation_must_be_exact_current_and_independent(self):
        wrong_owner = replace(self.admission_environment.reference, owner=CONTRACT_OWNER)
        for change, reason in (
            ({'reference': wrong_owner}, 'admission-environment-selection'),
            ({'observed_at': 11}, 'admission-environment-selection'),
            ({'expires_at': 10}, 'admission-environment-selection'),
            ({'admission': ref(ADMISSION_OWNER, 'other-admission')}, 'admission-environment-binding'),
            ({'environment': ref(ENVIRONMENT_OWNER, 'environment', '8')}, 'admission-environment-binding'),
            ({'status': 'revoked'}, 'admission-environment-current'),
            ({'status': 'unresolved'}, 'admission-environment-current'),
        ):
            with self.subTest(change=change):
                environment = seal_admission_environment(replace(self.admission_environment, **change))
                inputs = self.issuance_inputs(environment=environment, source=self.admission_source)
                self.assert_result(self.check_issuance(inputs=inputs), 'unresolved', reason)
        inputs = self.issuance_inputs(environment=self.admission_environment, source=self.admission_source)
        alternate = seal_admission_environment(replace(
            self.admission_environment, reference=ref(ENVIRONMENT_OWNER, 'alternate-read')))
        self.assert_result(self.check_issuance(inputs=replace(inputs, environment=alternate)), 'unresolved',
                           'admission-environment-selection')

    def test_issuance_source_revocation_or_drift_blocks_an_unchanged_environment(self):
        for change, reason in (
            ({'package_cut': ref(CONTRACT_OWNER, 'package-cut', '2')}, 'admission-environment-source-binding'),
            ({'admission': ref(ADMISSION_OWNER, 'other-admission')}, 'admission-environment-source-binding'),
            ({'status': 'revoked'}, 'admission-environment-source-current'),
            ({'status': 'missing'}, 'admission-environment-source-current'),
            ({'status': 'unresolved'}, 'admission-environment-source-current'),
        ):
            with self.subTest(change=change):
                source = seal_admission_source(replace(self.admission_source, **change))
                inputs = self.issuance_inputs(environment=self.admission_environment, source=source)
                self.assert_result(self.check_issuance(inputs=inputs), 'unresolved', reason)
                self.assert_result(self.check(admission_environment=inputs), 'unresolved', reason)
        inputs = self.issuance_inputs(environment=self.admission_environment, source=self.admission_source)
        self.assert_result(self.check_issuance(inputs=replace(inputs, source=None)), 'unresolved',
                           'admission-environment-source-selection')

    def test_old_issuance_observation_references_cannot_be_rebound(self):
        admission = replace(self.admission, observed_at=11)
        subject = admission_subject_ref(admission)
        environment = replace(self.admission_environment, admission=subject, observed_at=11)
        source = replace(self.admission_source, admission=subject, observed_at=11)
        fresh_environment = seal_admission_environment(replace(
            environment, reference=ref(ENVIRONMENT_OWNER, 'fresh-admission-environment')))
        fresh_source = seal_admission_source(replace(
            source, reference=ref(CONTRACT_OWNER, 'fresh-admission-source')))
        admission = seal_admission(replace(admission, environment_observations=(
            fresh_environment.reference, fresh_source.reference)))
        for env_input, source_input, state, reason in (
            (environment, fresh_source, 'unresolved', 'admission-environment-selection'),
            (fresh_environment, source, 'unresolved', 'admission-environment-source-selection'),
            (fresh_environment, fresh_source, 'revalidated', 'admission-environment-fixture-only'),
        ):
            with self.subTest(reason=reason):
                inputs = self.issuance_inputs(environment=env_input, source=source_input)
                self.assert_result(self.check_issuance(
                    selected=admission, admission=admission, inputs=inputs, now=11), state, reason)

    def test_issued_admission_binds_the_original_exact_observation_pair(self):
        alternate_environment = seal_admission_environment(replace(
            self.admission_environment, reference=ref(ENVIRONMENT_OWNER, 'alternate-environment')))
        alternate_source = seal_admission_source(replace(
            self.admission_source, reference=ref(CONTRACT_OWNER, 'alternate-source')))
        for environment, source in (
            (alternate_environment, self.admission_source),
            (self.admission_environment, alternate_source),
        ):
            with self.subTest(environment=environment.reference, source=source.reference):
                inputs = self.issuance_inputs(environment=environment, source=source)
                self.assert_result(self.check_issuance(inputs=inputs), 'unresolved',
                                   'admission-environment-observation-references')
                self.assert_result(self.check(admission_environment=inputs), 'unresolved',
                                   'admission-environment-observation-references')
        unbound = seal_admission(replace(self.admission, environment_observations=None))
        self.assert_result(self.check_issuance(selected=unbound, admission=unbound), 'unresolved',
                           'admission-environment-observation-references')
