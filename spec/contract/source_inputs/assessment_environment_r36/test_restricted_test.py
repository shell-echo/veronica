from dataclasses import replace
import hashlib
import unittest

from evidence_trust_r36.model import Ref

from .restricted_test import (ADMISSION_OWNER, AUTHORIZATION_OWNER, ENVIRONMENT_OWNER,
                               Admission, AdmissionObservation, AuthorizationObservation,
                               EnvironmentObservation, Execution, admission_digest,
                               compare_restricted_test, execution_digest)


def ref(owner, identity, revision='1'):
    digest = hashlib.sha256(f'{owner}\n{identity}\n{revision}'.encode('ascii')).hexdigest()
    return Ref(owner, identity, revision, 'sha256:' + digest)


def seal_admission(value):
    return replace(value, reference=replace(value.reference, digest=admission_digest(value)))


def seal_execution(value):
    return replace(value, reference=replace(value.reference, digest=execution_digest(value)))


class RestrictedTest(unittest.TestCase):
    def setUp(self):
        self.environment = ref(ENVIRONMENT_OWNER, 'environment', '7')
        self.admission = seal_admission(Admission(
            ref(ADMISSION_OWNER, 'admission'), ref('Contract revision authority', 'package'), self.environment,
            ref('BP02 Compatibility Qualification Authority', 'profile'), ref('Fixture Authority', 'fixture'),
            'restricted-test', 'scope-one', 'admitted', 10, 30,
        ))
        self.execution = seal_execution(Execution(
            ref('Fixture Test Executor', 'execution'), self.admission.reference, self.admission.package,
            self.environment, self.admission.profile, self.admission.fixture, self.admission.purpose,
            self.admission.scope, ref('Fixture Actor Authority', 'actor'),
            ref(AUTHORIZATION_OWNER, 'authorization'), 'prepared', 20, 25,
        ))
        self.admission_observation = AdmissionObservation(
            self.admission.reference, self.admission.reference, self.environment, 'admitted', 20, 22)
        self.environment_observation = EnvironmentObservation(self.environment, 'authorized-current', 20, 22)
        self.authorization_observation = AuthorizationObservation(
            self.execution.authorization, self.execution.reference, self.environment, self.execution.actor,
            'authorized-current', 20, 22)

    def check(self, **changes):
        values = dict(selected=self.execution, execution=self.execution,
                      selected_admission=self.admission, admission=self.admission,
                      selected_admission_observation=self.admission_observation,
                      admission_observation=self.admission_observation,
                      selected_environment=self.environment_observation, environment=self.environment_observation,
                      selected_authorization=self.authorization_observation,
                      authorization=self.authorization_observation, now=20)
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
            ('package', ref('Contract revision authority', 'other-package'), 'restricted-test-binding'),
            ('profile', ref('BP02 Compatibility Qualification Authority', 'other-profile'), 'restricted-test-binding'),
            ('fixture', ref('Fixture Authority', 'other-fixture'), 'restricted-test-binding'),
            ('purpose', 'other-purpose', 'restricted-test-binding'),
            ('scope', 'other-scope', 'restricted-test-binding'),
            ('environment', ref(ENVIRONMENT_OWNER, 'environment', '8'), 'restricted-test-environment-revision'),
        )
        for field, value, reason in cases:
            with self.subTest(field=field):
                changed_admission = self.admission
                if field == 'environment':
                    changed_admission = seal_admission(replace(self.admission, environment=value))
                changed = seal_execution(replace(self.execution, **{
                    field: value,
                    'admission': changed_admission.reference,
                    'environment': changed_admission.environment,
                }))
                if field == 'environment':
                    self.assert_result(self.check(selected=changed, execution=changed,
                                                  selected_admission=changed_admission,
                                                  admission=changed_admission), 'unresolved',
                                       'restricted-test-environment-revision')
                else:
                    self.assert_result(self.check(selected=changed, execution=changed), 'unresolved', reason)

    def test_environment_revision_change_is_not_a_host_label_match(self):
        changed = replace(self.environment_observation, revision=ref(ENVIRONMENT_OWNER, 'environment', '8'))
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
                    changed_observation = replace(self.admission_observation,
                                                  decision=changed.reference,
                                                  admission=changed.reference)
                    args = {'selected_admission': changed, 'admission': changed,
                            'selected': changed_execution, 'execution': changed_execution,
                            'selected_admission_observation': changed_observation,
                            'admission_observation': changed_observation}
                elif name == 'environment' or name == 'expiry':
                    args = {'selected_environment': value, 'environment': value}
                else:
                    args = {'selected_authorization': value, 'authorization': value}
                self.assert_result(self.check(**args), 'unresolved', reason)

    def test_observations_bind_their_current_decision_and_execution(self):
        bad_admission = replace(self.admission_observation, decision=ref(ADMISSION_OWNER, 'other-decision'))
        bad_admission_observation = replace(
            self.admission_observation, decision=ref(ADMISSION_OWNER, 'other-decision'))
        self.assert_result(self.check(selected_admission_observation=bad_admission_observation,
                                      admission_observation=bad_admission_observation),
                           'unresolved', 'restricted-test-observation-binding')
        bad_authorization = replace(self.authorization_observation, execution=ref('Fixture Test Executor', 'other'))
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
