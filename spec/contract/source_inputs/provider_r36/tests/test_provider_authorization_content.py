import unittest

from provider_authorization_content import Decision, validate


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
        actor_ref='actor/v1',
        lineage_refs=(('business_application', 'business/v1'), ('client_application', 'client/v1'),
                      ('tenant', 'tenant/v1'), ('principal', 'principal/v1')),
        purpose_ref='purpose/v1',
        time_boundary_ref='time/v1',
        use_boundary_ref='use/v1',
        idempotency_ref='idempotency/v1',
        source_cut_ref='source-cut/v1',
        expected_current_ref='oad/v0',
        outcome='authorized',
        current_inputs=tuple((kind, 'current') for kind in (
            'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
            'operation_policy')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


class ProviderOperationAuthorizationContent(unittest.TestCase):
    def test_complete_content_remains_checkpoint_only(self):
        result = validate(decision(), decision())
        self.assertTrue(result.revalidated)
        self.assertFalse(result.authorized)
        self.assertFalse(result.attempt_created)
        self.assertFalse(result.credential_issued)
        self.assertFalse(result.effect_permitted)

    def test_exact_content_fields_fail_on_drift(self):
        for field in (
            'actor_ref', 'purpose_ref', 'time_boundary_ref', 'use_boundary_ref',
            'idempotency_ref', 'source_cut_ref', 'expected_current_ref',
        ):
            self.assertEqual(validate(decision(), decision(**{field: 'other'})).reason,
                             'operation-authorization-content-drift')
        lineage = tuple(('tenant', 'other/v1') if kind == 'tenant' else (kind, ref)
                        for kind, ref in decision().lineage_refs)
        self.assertEqual(validate(decision(), decision(lineage_refs=lineage)).reason,
                         'operation-authorization-content-drift')

    def test_lineage_shape_and_ref_types_are_closed(self):
        self.assertEqual(validate(decision(lineage_refs=(('tenant', 'tenant/v1'),)),
                                  decision(lineage_refs=(('tenant', 'tenant/v1'),))).reason,
                         'typed-operation-authorization-content')
        malformed = ((), ('client_application', 'client/v1'), ('tenant', 'tenant/v1'),
                     ('principal', 'principal/v1'))
        self.assertEqual(validate(decision(lineage_refs=malformed), decision(lineage_refs=malformed)).reason,
                         'typed-operation-authorization-content')
        self.assertEqual(validate(decision(actor_ref='*'), decision(actor_ref='*')).reason,
                         'typed-operation-authorization-content')
        self.assertEqual(validate(decision(source_cut_ref=''), decision(source_cut_ref='')).reason,
                         'typed-operation-authorization-content')

    def test_authorized_requires_current_inputs_and_exact_outcomes(self):
        for missing in (
            'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
            'operation_policy',
        ):
            inputs = tuple(item for item in decision().current_inputs if item[0] != missing)
            self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason,
                             'missing-current-input')
        for outcome in ('denied', 'unresolved'):
            result = validate(decision(outcome=outcome, current_inputs=()),
                              decision(outcome=outcome, current_inputs=()))
            self.assertTrue(result.revalidated)
        self.assertEqual(validate(decision(outcome='unknown'), decision(outcome='unknown')).reason,
                         'typed-operation-authorization-content')

    def test_stale_duplicate_heartbeat_and_cache_inputs_fail_closed(self):
        for status in ('stale', 'revoked', 'unknown', 'conflicting'):
            stale = tuple(('bp03', status) if kind == 'bp03' else (kind, 'current')
                          for kind, _ in decision().current_inputs)
            self.assertEqual(
                validate(decision(current_inputs=stale), decision(current_inputs=stale)).reason,
                'current-input-not-current',
            )
        duplicate = decision(current_inputs=decision().current_inputs + (('bp03', 'current'),))
        self.assertEqual(validate(duplicate, duplicate).reason, 'duplicate-current-input')
        heartbeat = decision(current_inputs=decision().current_inputs + (('heartbeat', 'current'),))
        self.assertEqual(validate(heartbeat, heartbeat).reason,
                         'typed-operation-authorization-content')

    def test_issuer_digest_and_drift_fail_closed(self):
        foreign = decision(decision_issuer='Foreign Authority')
        self.assertEqual(validate(foreign, foreign).reason,
                         'typed-operation-authorization-content')
        invalid_digest = decision(decision_digest='sha256:' + 'G' * 64)
        self.assertEqual(validate(invalid_digest, invalid_digest).reason,
                         'typed-operation-authorization-content')
        self.assertEqual(validate(decision(), decision(outcome='denied')).reason,
                         'operation-authorization-content-drift')


if __name__ == '__main__':
    unittest.main()
