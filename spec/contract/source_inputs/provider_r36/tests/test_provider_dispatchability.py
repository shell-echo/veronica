import unittest

from provider_dispatchability import Decision, validate


def decision(**changes):
    value = dict(
        decision_issuer='Capability Governance Authority',
        dispatchability_ref='dispatchability/v1',
        port_profile_ref='profile/v1',
        scope_ref='scope/v1',
        operation_ref='operation/v1',
        activation_ref='activation/v1',
        resolution_ref='resolution/v1',
        outcome='dispatchable',
        current_inputs=tuple((kind, 'current') for kind in (
            'activation', 'resolution', 'bp03', 'budget', 'capacity', 'lease', 'fencing', 'side_effect_policy')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


class ProviderDispatchability(unittest.TestCase):
    def test_complete_checkpoint_never_creates_attempt_or_authorizes(self):
        result = validate(decision(), decision())
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.dispatchable)
        self.assertFalse(result.attempt_created)
        self.assertFalse(result.final_authorized)

    def test_exact_surface_operation_and_checkpoint_refs(self):
        for field in ('dispatchability_ref', 'port_profile_ref', 'scope_ref', 'operation_ref', 'activation_ref', 'resolution_ref'):
            self.assertEqual(validate(decision(), decision(**{field: 'other'})).reason, 'dispatchability-decision-drift')

    def test_outcome_set_and_non_dispatchable_results(self):
        for outcome in ('denied', 'unresolved'):
            result = validate(decision(outcome=outcome, current_inputs=()), decision(outcome=outcome, current_inputs=()))
            self.assertTrue(result.revalidated)
            self.assertTrue(result.unresolved)
        self.assertEqual(validate(decision(outcome='unknown'), decision(outcome='unknown')).reason, 'typed-dispatchability-decision')

    def test_dispatchable_requires_all_current_input_kinds(self):
        for missing in ('activation', 'resolution', 'bp03', 'budget', 'capacity', 'lease', 'fencing', 'side_effect_policy'):
            inputs = tuple(item for item in decision().current_inputs if item[0] != missing)
            self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason, 'missing-current-input')

    def test_stale_revoked_unknown_or_conflicting_input_blocks(self):
        inputs = tuple(('bp03', 'revoked') if kind == 'bp03' else (kind, 'current') for kind, _ in decision().current_inputs)
        self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason, 'current-input-not-current')

    def test_duplicate_heartbeat_and_cache_inputs_fail_closed(self):
        duplicate = decision(current_inputs=decision().current_inputs + (('bp03', 'current'),))
        self.assertEqual(validate(duplicate, duplicate).reason, 'duplicate-current-input')
        heartbeat = decision(current_inputs=decision().current_inputs + (('heartbeat', 'current'),))
        self.assertEqual(validate(heartbeat, heartbeat).reason, 'typed-dispatchability-decision')

    def test_issuer_digest_and_types_fail_closed(self):
        foreign = decision(decision_issuer='Foreign Authority')
        self.assertEqual(validate(foreign, foreign).reason, 'typed-dispatchability-decision')
        invalid_digest = decision(decision_digest='sha256:' + 'G' * 64)
        self.assertEqual(validate(invalid_digest, invalid_digest).reason, 'typed-dispatchability-decision')
        self.assertEqual(validate(None, decision()).reason, 'typed-dispatchability-decision')


if __name__ == '__main__':
    unittest.main()
