import unittest
from dataclasses import replace

from provider_current import Observation, Request
from provider_source import SourceEvidence
from source_current_composition import compose


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))
SOURCE_REFS = ('source/1', 'source/2')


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
        purpose='provider-use',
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
        purpose='provider-use',
    )
    value.update(changes)
    return Request(**value)


class ProviderSourceCurrentComposition(unittest.TestCase):
    def setUp(self):
        self.source = (
            evidence('source/1'),
            evidence('source/2', integrity='sha256:' + '1' * 64),
        )

    def call(self, **changes):
        values = dict(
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
        self.assertTrue(result.source_revalidated)
        self.assertTrue(result.current_revalidated)
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertFalse(result.source_verified)
        self.assertFalse(result.current_verified)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.use_authorized)
        self.assertFalse(result.activation_authorized)

    def test_source_failure_precedes_cross_layer_or_current_failure(self):
        revoked = evidence('source/1', currentness='revoked')
        result = self.call(
            source_expected=(revoked, self.source[1]),
            source_actual=(revoked, self.source[1]),
            observation=observation(source_statuses=('revoked', 'current')),
        )
        self.assertEqual(result.reason, 'source-source-not-current')
        self.assertFalse(result.source_revalidated)

    def test_source_refs_must_bind_current_observation(self):
        result = self.call(observation=observation(source_refs=('source/1', 'other')))
        self.assertEqual(result.reason, 'source-current-binding')
        self.assertTrue(result.source_revalidated)
        self.assertFalse(result.current_revalidated)

    def test_source_lineage_must_bind_current_request(self):
        foreign = tuple((name, name + '-foreign') for name in (
            'business_application', 'client_application', 'tenant', 'principal'))
        source = (
            evidence('source/1', lineage=foreign),
            self.source[1],
        )
        result = self.call(source_expected=source, source_actual=source)
        self.assertEqual(result.reason, 'source-current-binding')
        self.assertTrue(result.source_revalidated)
        self.assertFalse(result.current_revalidated)

        request_result = self.call(
            request=request(lineage=foreign),
        )
        self.assertEqual(request_result.reason, 'source-current-binding')
        self.assertTrue(request_result.source_revalidated)
        self.assertFalse(request_result.current_revalidated)

        observation_result = self.call(
            observation=observation(lineage=foreign),
        )
        self.assertEqual(observation_result.reason, 'source-current-binding')
        self.assertTrue(observation_result.source_revalidated)
        self.assertFalse(observation_result.current_revalidated)

    def test_current_failure_follows_matching_source(self):
        result = self.call(observation=observation(source_statuses=('current', 'stale')))
        self.assertEqual(result.reason, 'current-source-not-current')
        self.assertTrue(result.source_revalidated)
        self.assertFalse(result.current_revalidated)

    def test_invalid_observed_disclosure_stops_before_current_revalidation(self):
        for index, original in enumerate(self.source):
            with self.subTest(source_ref=original.ref):
                actual = list(self.source)
                actual[index] = replace(original, lawful_disclosure=1)
                result = self.call(source_actual=tuple(actual))
                self.assertEqual(result.reason, 'source-lawful-disclosure-missing')
                self.assertTrue(result.unresolved)
                self.assertFalse(result.source_revalidated)
                self.assertFalse(result.current_revalidated)
                self.assertFalse(result.revalidated)

    def test_malformed_and_lawful_disclosure_fail_closed(self):
        self.assertEqual(self.call(source_expected=None).reason,
                         'source-typed-source-evidence')
        unlawful = evidence('source/1', lawful_disclosure=False)
        result = self.call(
            source_expected=(unlawful, self.source[1]),
            source_actual=(unlawful, self.source[1]),
        )
        self.assertEqual(result.reason, 'source-lawful-disclosure-missing')


if __name__ == '__main__':
    unittest.main()
