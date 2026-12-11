import unittest

from provider_activation import Decision, validate


def decision(**changes):
    value = dict(
        activation_ref='activation/v1',
        decision_issuer='Provider Lifecycle Authority',
        configuration_ref='configuration/v1',
        binding_ref='binding/v1',
        instance_ref='instance/v1',
        resource_ref='resource/v1',
        admission_ref='admission/v1',
        scope=('tenant-a', 'provider-use'),
        purpose='provider-use',
        expected_current='activation/v0',
        outcome='active',
        current_inputs=(('bp03', 'current'), ('capacity', 'current'), ('lease', 'current'), ('fencing', 'current')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


class ProviderActivation(unittest.TestCase):
    def test_complete_active_decision_never_grants_runtime(self):
        result = validate(decision(), decision())
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.activation_authorized)
        self.assertFalse(result.dispatchable)
        self.assertFalse(result.final_authorized)

    def test_exact_identities_scope_purpose_and_expected_current(self):
        for field in ('activation_ref', 'configuration_ref', 'binding_ref', 'instance_ref', 'resource_ref', 'admission_ref', 'expected_current'):
            self.assertEqual(validate(decision(), decision(**{field: 'other'})).reason, 'activation-decision-drift')
        self.assertEqual(validate(decision(), decision(scope=('tenant-b', 'provider-use'))).reason, 'activation-decision-drift')
        self.assertEqual(validate(decision(), decision(purpose='other')).reason, 'activation-decision-drift')

    def test_outcomes_are_exact_and_non_active_remain_unresolved(self):
        for outcome in ('draining', 'inactive', 'denied', 'unresolved'):
            result = validate(decision(outcome=outcome, current_inputs=()), decision(outcome=outcome, current_inputs=()))
            self.assertTrue(result.revalidated)
            self.assertTrue(result.unresolved)
        self.assertEqual(validate(decision(outcome='unknown'), decision(outcome='unknown')).reason, 'typed-activation-decision')

    def test_active_requires_all_bp03_and_bp04_inputs(self):
        for missing in ('bp03', 'capacity', 'lease', 'fencing'):
            inputs = tuple(item for item in decision().current_inputs if item[0] != missing)
            self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason, 'missing-current-input')

    def test_stale_revoked_unknown_or_conflicting_inputs_block(self):
        for status in ('stale', 'revoked', 'unknown', 'conflicting'):
            inputs = (('bp03', status), ('capacity', 'current'), ('lease', 'current'), ('fencing', 'current'))
            self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason, 'current-input-not-current')

    def test_duplicate_or_process_heartbeat_inputs_fail_closed(self):
        duplicate = decision(current_inputs=(('bp03', 'current'), ('bp03', 'current'), ('capacity', 'current'), ('lease', 'current'), ('fencing', 'current')))
        self.assertEqual(validate(duplicate, duplicate).reason, 'typed-activation-decision')
        heartbeat = decision(current_inputs=(('bp03', 'current'), ('capacity', 'current'), ('lease', 'current'), ('fencing', 'current'), ('heartbeat', 'current')))
        self.assertEqual(validate(heartbeat, heartbeat).reason, 'typed-activation-decision')

    def test_digest_and_malformed_inputs_fail_closed(self):
        foreign = decision(decision_issuer='Foreign Authority')
        self.assertEqual(validate(foreign, foreign).reason, 'typed-activation-decision')
        invalid_digest = decision(decision_digest='sha256:' + 'G' * 64)
        self.assertEqual(validate(invalid_digest, invalid_digest).reason, 'typed-activation-decision')
        self.assertEqual(validate(decision(scope=('tenant-a',)), decision(scope=('tenant-a',))).reason, 'typed-activation-decision')
        self.assertEqual(validate(None, decision()).reason, 'typed-activation-decision')


if __name__ == '__main__':
    unittest.main()
