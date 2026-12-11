import unittest

from oad_source_current_composition import compose
from provider_authorization_content import Decision
from provider_current import Observation, Request
from provider_source import SourceEvidence


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))
SOURCE_REFS = ('source/1', 'source/2')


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
        lineage_refs=LINEAGE,
        purpose_ref='purpose/v1',
        time_boundary_ref='time/v1',
        use_boundary_ref='use/v1',
        idempotency_ref='idempotency/v1',
        source_cut_ref='source-cut/v1',
        expected_current_ref='decision/v1',
        outcome='authorized',
        current_inputs=tuple((kind, 'current') for kind in (
            'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
            'operation_policy')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


def evidence(ref, **changes):
    value = dict(
        ref=ref,
        issuer='External Provider Authority',
        source_identity='external-service',
        source_revision='r1',
        integrity='sha256:' + '0' * 64,
        lineage=LINEAGE,
        verification='verified',
        currentness='current',
        lawful_disclosure=True,
    )
    value.update(changes)
    return SourceEvidence(**value)


def observation(**changes):
    value = dict(
        binding_ref='binding/v1',
        configuration_ref='configuration/v1',
        decision_issuer='Provider Lifecycle Authority',
        decision_ref='decision/v1',
        decision_digest='sha256:' + '0' * 64,
        source_refs=SOURCE_REFS,
        source_statuses=('current', 'current'),
        source_watermarks=('wm/1', 'wm/2'),
        scope=('tenant-a', 'provider-use'),
        lineage=LINEAGE,
        purpose='purpose/v1',
        status='current',
    )
    value.update(changes)
    return Observation(**value)


def request(**changes):
    value = dict(
        binding_ref='binding/v1',
        configuration_ref='configuration/v1',
        scope=('tenant-a', 'provider-use'),
        lineage=LINEAGE,
        purpose='purpose/v1',
    )
    value.update(changes)
    return Request(**value)


class ProviderOadSourceCurrentComposition(unittest.TestCase):
    def setUp(self):
        self.source = (
            evidence('source/1'),
            evidence('source/2', integrity='sha256:' + '1' * 64),
        )

    def call(self, **changes):
        values = dict(
            oad_expected=decision(),
            oad_actual=decision(),
            source_cut_ref='source-cut/v1',
            source_expected=self.source,
            source_actual=self.source,
            source_refs=SOURCE_REFS,
            observation=observation(),
            request=request(),
        )
        values.update(changes)
        return compose(**values)

    def test_complete_composition_is_checkpoint_only(self):
        result = self.call()
        self.assertTrue(result.oad_revalidated)
        self.assertTrue(result.source_current_revalidated)
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.authorized)
        self.assertFalse(result.credential_issued)
        self.assertFalse(result.attempt_created)
        self.assertFalse(result.effect_permitted)

    def test_oad_failure_precedes_source_current(self):
        result = self.call(oad_actual=decision(actor_ref='other'))
        self.assertEqual(result.reason, 'oad-operation-authorization-content-drift')
        self.assertFalse(result.oad_revalidated)

    def test_only_authorized_oad_enters_composition(self):
        for outcome in ('denied', 'unresolved'):
            with self.subTest(outcome=outcome):
                result = self.call(
                    oad_expected=decision(outcome=outcome, current_inputs=()),
                    oad_actual=decision(outcome=outcome, current_inputs=()),
                )
                self.assertEqual(result.reason, 'oad-outcome-not-authorized')
                self.assertTrue(result.oad_revalidated)
                self.assertFalse(result.source_current_revalidated)

    def test_source_current_failure_follows_oad(self):
        result = self.call(observation=observation(source_statuses=('revoked', 'current')))
        self.assertEqual(result.reason, 'source-current-current-source-not-current')
        self.assertTrue(result.oad_revalidated)
        self.assertFalse(result.source_current_revalidated)

    def test_cross_layer_refs_are_exact(self):
        foreign_lineage = tuple((name, name + '-other') for name in (
            'business_application', 'client_application', 'tenant', 'principal'))
        for field, value in (
            ('binding_ref', 'binding/other'),
            ('configuration_ref', 'configuration/other'),
            ('lineage_refs', foreign_lineage),
            ('purpose_ref', 'purpose/other'),
            ('source_cut_ref', 'source-cut/other'),
            ('expected_current_ref', 'decision/other'),
        ):
            with self.subTest(field=field):
                kwargs = {'oad_expected': decision(**{field: value}),
                          'oad_actual': decision(**{field: value})}
                self.assertEqual(self.call(**kwargs).reason,
                                 'oad-source-current-binding')

    def test_malformed_or_unlawful_source_remains_blocked(self):
        self.assertEqual(self.call(oad_expected=None).reason,
                         'oad-typed-operation-authorization-content')
        unlawful = evidence('source/1', lawful_disclosure=False)
        result = self.call(
            source_expected=(unlawful, self.source[1]),
            source_actual=(unlawful, self.source[1]),
        )
        self.assertEqual(result.reason, 'source-current-source-lawful-disclosure-missing')


if __name__ == '__main__':
    unittest.main()
