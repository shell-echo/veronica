import unittest

from provider_current import Observation, Request, revalidate


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))


def observation(**changes):
    value = dict(
        binding_ref='binding/v1',
        configuration_ref='configuration/v1',
        decision_issuer='Provider Lifecycle Authority',
        decision_ref='decision/v1',
        decision_digest='sha256:' + '0' * 64,
        source_refs=('source/1', 'source/2'),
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


class ProviderCurrent(unittest.TestCase):
    def test_complete_revalidation_never_grants_current_or_use(self):
        result = revalidate(observation(), request())
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertFalse(result.current_verified)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.use_authorized)
        self.assertFalse(result.activation_authorized)

    def test_binding_configuration_scope_lineage_and_purpose_are_exact(self):
        for changes in (
            {'binding_ref': 'binding/other'},
            {'configuration_ref': 'configuration/other'},
            {'scope': ('tenant-b', 'provider-use')},
            {'lineage': tuple((name, value + '-other') for name, value in LINEAGE)},
            {'purpose': 'other'},
        ):
            self.assertEqual(revalidate(observation(), request(**changes)).state, 'blocked')
        self.assertEqual(revalidate(observation(binding_ref='binding/other'), request()).state, 'blocked')

    def test_revoked_stale_conflicting_unknown_currentness_blocks(self):
        for status in ('revoked', 'stale', 'conflicting', 'unknown', 'unavailable'):
            self.assertEqual(revalidate(observation(status=status), request()).reason, 'binding-not-current')

    def test_source_status_and_watermark_cardinality_is_required(self):
        for statuses, watermarks in (
            (('current',), ('wm/1',)),
            (('current', 'current', 'current'), ('wm/1', 'wm/2', 'wm/3')),
            (('current', 'current'), ('wm/1',)),
        ):
            self.assertEqual(revalidate(observation(source_statuses=statuses, source_watermarks=watermarks), request()).reason, 'source-observation-cardinality')

    def test_source_revocation_or_unknown_watermark_blocks(self):
        self.assertEqual(revalidate(observation(source_statuses=('revoked', 'current')), request()).reason, 'source-not-current')
        self.assertEqual(revalidate(observation(source_watermarks=('', 'wm/2')), request()).reason, 'unknown-source-watermark')
        self.assertEqual(revalidate(observation(source_watermarks=('wm/1', 2)), request()).reason, 'unknown-source-watermark')

    def test_duplicate_source_ref_is_unresolved(self):
        self.assertEqual(revalidate(observation(source_refs=('source/1', 'source/1')), request()).reason, 'duplicate-source-ref')

    def test_decision_authority_and_digest_are_exact(self):
        self.assertEqual(revalidate(observation(decision_issuer='Foreign Authority'), request()).reason, 'typed-current-input')
        self.assertEqual(revalidate(observation(decision_digest='sha256:' + 'G' * 64), request()).reason, 'typed-current-input')

    def test_malformed_observation_and_request_fail_closed(self):
        self.assertEqual(revalidate(None, request()).reason, 'typed-current-input')
        self.assertEqual(revalidate(observation(source_statuses=[]), request()).reason, 'typed-current-input')
        self.assertEqual(revalidate(observation(lineage=((),) + LINEAGE[1:]), request()).reason, 'typed-current-input')
        self.assertEqual(revalidate(observation(), None).reason, 'typed-current-input')


if __name__ == '__main__':
    unittest.main()
