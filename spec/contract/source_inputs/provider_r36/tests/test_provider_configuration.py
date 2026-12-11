import unittest

from provider_configuration import Decision, validate


def decision(**changes):
    value = dict(
        role='binding-bound-runtime',
        configuration_ref='configuration/v1',
        decision_issuer='Provider Lifecycle Authority',
        binding_ref='binding/v1',
        definition_ref='definition/v1',
        basis_refs=(('ProviderConfigurationRevision', 'basis/v1'),),
        scope=('tenant-a', 'provider-use'),
        purpose='provider-use',
        outcome='active',
        current_inputs=(('installation', 'current'), ('bp03', 'current')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


class ProviderConfiguration(unittest.TestCase):
    def test_complete_runtime_decision_remains_unresolved(self):
        result = validate(decision(), decision())
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.configuration_authorized)
        self.assertFalse(result.activation_authorized)

    def test_expected_actual_drift_is_rejected(self):
        for changes in (
            {'configuration_ref': 'configuration/other'},
            {'binding_ref': 'binding/other'},
            {'definition_ref': 'definition/other'},
            {'scope': ('tenant-b', 'provider-use')},
            {'purpose': 'other'},
            {'outcome': 'denied'},
        ):
            self.assertEqual(validate(decision(), decision(**changes)).reason, 'configuration-decision-drift')

    def test_outcome_set_is_exact(self):
        for outcome in ('inactive', 'denied', 'unresolved'):
            result = validate(decision(outcome=outcome, current_inputs=()), decision(outcome=outcome, current_inputs=()))
            self.assertTrue(result.revalidated)
        self.assertEqual(validate(decision(outcome='unknown'), decision(outcome='unknown')).reason, 'typed-configuration-decision')

    def test_basis_role_cannot_receive_active_runtime_decision(self):
        basis_refs=(
            ('ProviderDefinitionRef', 'definition/v1'),
            ('ExternalProviderServiceRef', 'service/v1'),
            ('CapabilityPortProfileRef', 'profile/v1'),
            ('CapabilityScopeRef', 'scope/v1'),
            ('ProviderConfigurationRevision', 'basis/v1'),
        )
        basis = decision(role='definition-bound-basis', binding_ref=None, basis_refs=basis_refs, outcome='active', current_inputs=(('bp03', 'current'),))
        self.assertEqual(validate(basis, basis).reason, 'basis-cannot-be-active')
        denied = decision(role='definition-bound-basis', binding_ref=None, basis_refs=basis_refs, outcome='denied', current_inputs=())
        self.assertTrue(validate(denied, denied).revalidated)

    def test_active_requires_current_inputs(self):
        missing = decision(current_inputs=())
        self.assertEqual(validate(missing, missing).reason, 'missing-current-input')
        revoked = decision(current_inputs=(('installation', 'revoked'),))
        self.assertEqual(validate(revoked, revoked).reason, 'current-input-not-current')
        unknown = decision(current_inputs=(('installation', 'unknown'),))
        self.assertEqual(validate(unknown, unknown).reason, 'current-input-not-current')
        missing_branch = decision(current_inputs=(('other', 'current'), ('bp03', 'current')))
        self.assertEqual(validate(missing_branch, missing_branch).reason, 'missing-current-input')
        missing_bp03 = decision(current_inputs=(('installation', 'current'),))
        self.assertEqual(validate(missing_bp03, missing_bp03).reason, 'missing-current-input')

    def test_duplicate_basis_and_current_inputs_fail_closed(self):
        duplicate_basis = decision(basis_refs=(('ProviderConfigurationRevision', 'basis/v1'), ('ProviderConfigurationRevision', 'basis/v1')))
        self.assertEqual(validate(duplicate_basis, duplicate_basis).reason, 'typed-configuration-decision')
        duplicate_inputs = decision(current_inputs=(('installation', 'current'), ('installation', 'current')))
        self.assertEqual(validate(duplicate_inputs, duplicate_inputs).reason, 'duplicate-current-input')

    def test_digest_and_field_types_fail_closed(self):
        foreign = decision(decision_issuer='Foreign Authority')
        self.assertEqual(validate(foreign, foreign).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(decision_digest='sha256:' + 'G' * 64), decision(decision_digest='sha256:' + 'G' * 64)).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(current_inputs=[]), decision(current_inputs=[])).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(scope=('tenant-a',)), decision(scope=('tenant-a',))).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(binding_ref=''), decision(binding_ref='')).reason, 'typed-configuration-decision')
        foreign_kind = decision(basis_refs=(('ProviderBindingRef', 'binding/v1'),))
        self.assertEqual(validate(foreign_kind, foreign_kind).reason, 'typed-configuration-decision')

    def test_typed_role_and_binding_inputs_fail_closed(self):
        self.assertEqual(validate(None, decision()).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(role='other'), decision(role='other')).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(role=[]), decision(role=[])).reason, 'typed-configuration-decision')
        self.assertEqual(validate(decision(outcome=[]), decision(outcome=[])).reason, 'typed-configuration-decision')
        basis_with_binding = decision(role='definition-bound-basis', binding_ref='binding/v1', outcome='denied', current_inputs=())
        self.assertEqual(validate(basis_with_binding, basis_with_binding).reason, 'typed-configuration-decision')


if __name__ == '__main__':
    unittest.main()
