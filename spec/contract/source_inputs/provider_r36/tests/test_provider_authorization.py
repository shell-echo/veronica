import unittest

from provider_authorization import Decision, validate


def decision(**changes):
    value = dict(
        decision_issuer='BP03 Authorization Authority',
        operation_authorization_ref='oad/v1',
        port_profile_ref='profile/v1',
        scope_ref='scope/v1',
        operation_ref='operation/v1',
        binding_ref='binding/v1',
        configuration_ref='configuration/v1',
        activation_ref='activation/v1',
        dispatchability_ref='dispatchability/v1',
        outcome='authorized',
        current_inputs=tuple((kind, 'current') for kind in (
            'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
            'operation_policy')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


class ProviderOperationAuthorization(unittest.TestCase):
    def test_authorized_relation_is_consumed_without_effect(self):
        result = validate(decision(), decision())
        self.assertTrue(result.revalidated)
        self.assertFalse(result.authorized)
        self.assertFalse(result.attempt_created)
        self.assertFalse(result.credential_issued)
        self.assertFalse(result.effect_permitted)

    def test_exact_refs_and_drift_fail_closed(self):
        for field in (
            'operation_authorization_ref', 'port_profile_ref', 'scope_ref', 'operation_ref',
            'binding_ref', 'configuration_ref', 'activation_ref', 'dispatchability_ref',
        ):
            self.assertEqual(
                validate(decision(), decision(**{field: 'other'})).reason,
                'operation-authorization-decision-drift',
            )

    def test_outcome_set_and_non_authorized_decisions(self):
        for outcome in ('denied', 'unresolved'):
            result = validate(decision(outcome=outcome, current_inputs=()),
                              decision(outcome=outcome, current_inputs=()))
            self.assertTrue(result.revalidated)
        self.assertEqual(validate(decision(outcome='unknown'), decision(outcome='unknown')).reason,
                         'typed-operation-authorization-decision')

    def test_authorized_requires_all_current_inputs(self):
        for missing in (
            'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
            'operation_policy',
        ):
            inputs = tuple(item for item in decision().current_inputs if item[0] != missing)
            self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason,
                             'missing-current-input')

    def test_stale_or_revoked_input_fails_closed(self):
        inputs = tuple(('binding', 'revoked') if kind == 'binding' else (kind, 'current')
                       for kind, _ in decision().current_inputs)
        self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason,
                         'current-input-not-current')

    def test_duplicate_heartbeat_and_cache_inputs_fail_closed(self):
        duplicate = decision(current_inputs=decision().current_inputs + (('bp03', 'current'),))
        self.assertEqual(validate(duplicate, duplicate).reason, 'duplicate-current-input')
        heartbeat = decision(current_inputs=decision().current_inputs + (('heartbeat', 'current'),))
        self.assertEqual(validate(heartbeat, heartbeat).reason,
                         'typed-operation-authorization-decision')

    def test_issuer_digest_and_types_fail_closed(self):
        foreign = decision(decision_issuer='Foreign Authority')
        self.assertEqual(validate(foreign, foreign).reason,
                         'typed-operation-authorization-decision')
        invalid_digest = decision(decision_digest='sha256:' + 'G' * 64)
        self.assertEqual(validate(invalid_digest, invalid_digest).reason,
                         'typed-operation-authorization-decision')
        self.assertEqual(validate(None, decision()).reason,
                         'typed-operation-authorization-decision')


if __name__ == '__main__':
    unittest.main()
