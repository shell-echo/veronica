import unittest

from provider_activation import Decision as ActivationDecision
from provider_dispatchability import Decision as DispatchabilityDecision
from provider_authorization_content import Decision as OadDecision
from provider_current import Observation, Request
from provider_source import SourceEvidence
from runtime_checkpoint_composition import compose


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))
SOURCE_REFS = ('source/1', 'source/2')


def activation(**changes):
    value = dict(
        activation_ref='activation/v1', decision_issuer='Provider Lifecycle Authority',
        configuration_ref='configuration/v1', binding_ref='binding/v1',
        instance_ref='instance/v1', resource_ref='resource/v1', admission_ref='admission/v1',
        scope=('tenant-a', 'provider-use'), purpose='provider-use', expected_current='decision/v1',
        outcome='active',
        current_inputs=(('bp03', 'current'), ('capacity', 'current'), ('lease', 'current'), ('fencing', 'current')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return ActivationDecision(**value)


def dispatchability(**changes):
    value = dict(
        decision_issuer='Capability Governance Authority', dispatchability_ref='dispatchability/v1',
        port_profile_ref='profile/v1', scope_ref='scope/v1', operation_ref='operation/v1',
        activation_ref='activation/v1', resolution_ref='resolution/v1', outcome='dispatchable',
        current_inputs=tuple((kind, 'current') for kind in (
            'activation', 'resolution', 'bp03', 'budget', 'capacity', 'lease', 'fencing',
            'side_effect_policy')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return DispatchabilityDecision(**value)


def oad(**changes):
    value = dict(
        decision_issuer='BP03 Authorization Authority', operation_authorization_ref='oad/v1',
        port_profile_ref='profile/v1', scope_ref='scope/v1', operation_ref='operation/v1',
        binding_ref='binding/v1', configuration_ref='configuration/v1', activation_ref='activation/v1',
        dispatchability_ref='dispatchability/v1', actor_ref='actor/v1', lineage_refs=LINEAGE,
        purpose_ref='provider-use', time_boundary_ref='time/v1', use_boundary_ref='use/v1',
        idempotency_ref='idempotency/v1', source_cut_ref='source-cut/v1',
        expected_current_ref='decision/v1', outcome='authorized',
        current_inputs=tuple((kind, 'current') for kind in (
            'dispatchability', 'activation', 'configuration', 'binding', 'bp03', 'operation_policy')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return OadDecision(**value)


def evidence(ref, **changes):
    value = dict(
        ref=ref, issuer='External Provider Authority', source_identity='external-service',
        source_revision='r1', integrity='sha256:' + '0' * 64, lineage=LINEAGE,
        verification='verified', currentness='current', lawful_disclosure=True,
    )
    value.update(changes)
    return SourceEvidence(**value)


def observation(**changes):
    value = dict(
        binding_ref='binding/v1', configuration_ref='configuration/v1',
        decision_issuer='Provider Lifecycle Authority', decision_ref='decision/v1',
        decision_digest='sha256:' + '0' * 64, source_refs=SOURCE_REFS,
        source_statuses=('current', 'current'), source_watermarks=('wm/1', 'wm/2'),
        scope=('tenant-a', 'provider-use'), lineage=LINEAGE, purpose='provider-use', status='current',
    )
    value.update(changes)
    return Observation(**value)


def request(**changes):
    value = dict(binding_ref='binding/v1', configuration_ref='configuration/v1',
                 scope=('tenant-a', 'provider-use'), lineage=LINEAGE, purpose='provider-use')
    value.update(changes)
    return Request(**value)


class RuntimeCheckpointComposition(unittest.TestCase):
    def setUp(self):
        self.source = (evidence('source/1'), evidence('source/2', integrity='sha256:' + '1' * 64))

    def call(self, **changes):
        values = dict(
            activation_expected=activation(), activation_actual=activation(),
            dispatchability_expected=dispatchability(), dispatchability_actual=dispatchability(),
            oad_expected=oad(), oad_actual=oad(), source_cut_ref='source-cut/v1',
            source_expected=self.source, source_actual=self.source, source_refs=SOURCE_REFS,
            observation=observation(), request=request(),
        )
        values.update(changes)
        return compose(**values)

    def test_complete_runtime_checkpoint_has_no_effect(self):
        result = self.call()
        self.assertTrue(result.activation_revalidated)
        self.assertTrue(result.dispatchability_revalidated)
        self.assertTrue(result.oad_source_current_revalidated)
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.activation_authorized)
        self.assertFalse(result.dispatchable)
        self.assertFalse(result.final_authorized)
        self.assertFalse(result.authorized)
        self.assertFalse(result.credential_issued)
        self.assertFalse(result.attempt_created)
        self.assertFalse(result.effect_permitted)

    def test_activation_failure_precedes_other_layers(self):
        result = self.call(activation_actual=activation(binding_ref='other'))
        self.assertEqual(result.reason, 'activation-activation-decision-drift')
        self.assertFalse(result.activation_revalidated)

    def test_active_and_dispatchable_gates_are_required(self):
        denied = self.call(activation_expected=activation(outcome='denied', current_inputs=()),
                           activation_actual=activation(outcome='denied', current_inputs=()))
        self.assertEqual(denied.reason, 'activation-outcome-not-active')
        unresolved = self.call(
            dispatchability_expected=dispatchability(outcome='unresolved', current_inputs=()),
            dispatchability_actual=dispatchability(outcome='unresolved', current_inputs=()),
        )
        self.assertEqual(unresolved.reason, 'dispatchability-outcome-not-dispatchable')

    def test_dispatchability_failure_precedes_oad(self):
        result = self.call(dispatchability_actual=dispatchability(operation_ref='other'))
        self.assertEqual(result.reason, 'dispatchability-dispatchability-decision-drift')
        self.assertTrue(result.activation_revalidated)
        self.assertFalse(result.dispatchability_revalidated)

    def test_oad_source_current_failure_follows_gates(self):
        result = self.call(observation=observation(source_statuses=('revoked', 'current')))
        self.assertEqual(result.reason, 'oad-source-current-source-current-current-source-not-current')
        self.assertTrue(result.activation_revalidated)
        self.assertTrue(result.dispatchability_revalidated)
        self.assertFalse(result.oad_source_current_revalidated)

    def test_runtime_cross_layer_binding_is_exact(self):
        cases = (
            ('activation_ref', {'activation_expected': activation(activation_ref='other'),
                                'activation_actual': activation(activation_ref='other')}),
            ('binding_ref', {'activation_expected': activation(binding_ref='other'),
                             'activation_actual': activation(binding_ref='other')}),
            ('configuration_ref', {'activation_expected': activation(configuration_ref='other'),
                                   'activation_actual': activation(configuration_ref='other')}),
            ('scope', {'activation_expected': activation(scope=('other', 'provider-use')),
                       'activation_actual': activation(scope=('other', 'provider-use'))}),
            ('purpose', {'activation_expected': activation(purpose='other'),
                         'activation_actual': activation(purpose='other')}),
            ('expected_current', {'activation_expected': activation(expected_current='other'),
                                  'activation_actual': activation(expected_current='other')}),
            ('dispatchability_ref', {
                'dispatchability_expected': dispatchability(dispatchability_ref='other'),
                'dispatchability_actual': dispatchability(dispatchability_ref='other'),
            }),
            ('activation_ref-dispatch', {
                'dispatchability_expected': dispatchability(activation_ref='other'),
                'dispatchability_actual': dispatchability(activation_ref='other'),
            }),
            ('operation_ref', {
                'dispatchability_expected': dispatchability(operation_ref='other'),
                'dispatchability_actual': dispatchability(operation_ref='other'),
            }),
            ('port_profile_ref', {
                'dispatchability_expected': dispatchability(port_profile_ref='other'),
                'dispatchability_actual': dispatchability(port_profile_ref='other'),
            }),
            ('scope_ref', {
                'dispatchability_expected': dispatchability(scope_ref='other'),
                'dispatchability_actual': dispatchability(scope_ref='other'),
            }),
        )
        for field, kwargs in cases:
            with self.subTest(field=field):
                self.assertEqual(self.call(**kwargs).reason, 'runtime-checkpoint-binding')


if __name__ == '__main__':
    unittest.main()
