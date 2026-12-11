from copy import deepcopy
from dataclasses import replace
import unittest

import provider
from projection_source_binding import ProjectionInput, bind
from test_provider import fact
from test_provider_source import evidence
from test_source_trust_read import item


def fixture(**payload_changes):
    payload = {'service': 'example', 'source': 'source/1', **payload_changes}
    value = fact(kind='ExternalProviderServiceRef', payload=payload)
    lineage = tuple(
        (name, provider.canonical(identity).decode('utf-8'))
        for name, identity in value['lineage'].items()
    )
    source = evidence(lineage=lineage)
    read = item(
        source_owner=source.issuer,
        source_ref=source.ref,
        target_ref=source.ref,
        purpose=value['scope']['purpose'],
        scope=(value['scope']['visibility'], dict(lineage)['tenant']),
        lineage=lineage,
    )
    return ProjectionInput(provider.encode(value), source, read), provider.canonical(provider.key(value))


class ProjectionSourceBinding(unittest.TestCase):
    def setUp(self):
        self.selected, self.key = fixture()

    def verify(self, expected, actual):
        return bind(expected, actual, expected_key=self.key)

    def test_valid_shared_source_yields_unresolved_checkpoint(self):
        actual, key = fixture()
        result = self.verify(self.selected, actual)
        self.assertEqual(self.key, key)
        self.assertEqual(result.state, 'revalidated')
        self.assertRegex(result.checkpoint_digest, r'\Asha256:[0-9a-f]{64}\Z')
        self.assertTrue(result.unresolved)
        self.assertFalse(any((result.usable, result.source_authenticated, result.source_current,
                              result.read_authorized, result.projection_issued)))
        self.assertEqual(result, self.verify(self.selected, actual))

    def test_projection_content_key_and_kind_are_exact(self):
        name_drift, _ = fixture(service='other')
        self.assertEqual(self.verify(self.selected, name_drift).reason, 'projection-content-drift')
        self.assertEqual(bind(self.selected, self.selected, expected_key=b'foreign').reason,
                         'projection-key-drift')
        wrong_kind = replace(self.selected, projection=provider.encode(fact()))
        self.assertEqual(self.verify(wrong_kind, wrong_kind).reason, 'malformed-projection-content')

    def test_canonical_projection_bytes_are_required(self):
        for raw in (b'', b'[]', self.selected.projection + b' ', b'{' * 65_537):
            with self.subTest(raw=raw[:12]):
                bad = replace(self.selected, projection=raw)
                result = self.verify(bad, bad)
                self.assertEqual(result.reason, 'malformed-projection-content')
                self.assertIsNone(result.checkpoint_digest)

    def test_projection_cannot_select_wrong_original_source_ref(self):
        wrong_ref, key = fixture(source='source/2')
        result = bind(wrong_ref, wrong_ref, expected_key=key)
        self.assertEqual(result.reason, 'source-source-coverage-or-order')
        self.assertIsNone(result.checkpoint_digest)

    def test_separately_valid_source_and_read_must_describe_one_original(self):
        for field, replacement in (
            ('source_ref', 'source/other'),
            ('source_owner', 'Different Original Owner'),
            ('source_identity', 'different-service'),
            ('source_revision', 'r2'),
            ('source_integrity', 'sha256:' + 'a' * 64),
        ):
            with self.subTest(field=field):
                other = replace(self.selected, read=replace(self.selected.read, **{field: replacement}))
                result = self.verify(other, other)
                self.assertEqual(result.reason, 'projection-source-read-mismatch')
                self.assertIsNone(result.checkpoint_digest)

    def test_same_name_and_integrity_do_not_grant_original_source_authority(self):
        owner = 'Provider Lifecycle Authority'
        self_attested = replace(self.selected, source=replace(self.selected.source, issuer=owner),
                                read=replace(self.selected.read, source_owner=owner))
        self.assertEqual(self.verify(self_attested, self_attested).reason,
                         'original-source-owner-required')

    def test_lineage_comparison_includes_space_and_namespace_owner(self):
        for identity_field in ('space', 'namespace_owner'):
            with self.subTest(identity_field=identity_field):
                foreign = deepcopy(fact()['lineage']['tenant'])
                foreign[identity_field] = 'foreign'
                lineage = tuple(
                    (name, provider.canonical(foreign).decode('utf-8') if name == 'tenant' else identity)
                    for name, identity in self.selected.source.lineage
                )
                other = replace(self.selected, source=replace(self.selected.source, lineage=lineage),
                                read=replace(self.selected.read, lineage=lineage))
                self.assertEqual(self.verify(other, other).reason, 'projection-lineage-mismatch')
        other_read = replace(self.selected.read, lineage=tuple(
            (name, 'other') if name == 'tenant' else (name, identity)
            for name, identity in self.selected.read.lineage
        ))
        other = replace(self.selected, read=other_read)
        self.assertEqual(self.verify(other, other).reason, 'projection-lineage-mismatch')

    def test_read_target_action_scope_and_purpose_match_local_profile(self):
        for field, wrong in (
            ('target_ref', 'future-projection/1'),
            ('action', 'write'),
            ('purpose', 'different-purpose'),
            ('scope', ('tenant', 'another-tenant')),
        ):
            with self.subTest(field=field):
                other = replace(self.selected, read=replace(self.selected.read, **{field: wrong}))
                self.assertEqual(self.verify(other, other).reason, 'projection-read-boundary-mismatch')

    def test_missing_revoked_or_unknown_inputs_cannot_refresh_checkpoint(self):
        self.assertIsNotNone(self.verify(self.selected, self.selected).checkpoint_digest)
        for field, replacement in (
            ('trust_status', 'revoked'),
            ('reader_auth_status', 'unknown'),
            ('source_auth_status', 'unknown'),
            ('source_mapping_ref', ''),
            ('source_status', 'stale'),
            ('disclosure_status', 'unknown'),
        ):
            with self.subTest(field=field):
                other = replace(self.selected, read=replace(self.selected.read, **{field: replacement}))
                result = self.verify(self.selected, other)
                self.assertNotEqual(result.state, 'revalidated')
                self.assertIsNone(result.checkpoint_digest)
                self.assertFalse(result.source_current or result.read_authorized)
        for field, replacement in (
            ('verification', 'unknown'), ('currentness', 'revoked'), ('lawful_disclosure', False),
        ):
            with self.subTest(field=field):
                other = replace(self.selected, source=replace(self.selected.source, **{field: replacement}))
                self.assertIsNone(self.verify(self.selected, other).checkpoint_digest)

    def test_observed_disclosure_requires_literal_true(self):
        for malformed in (1, 1.0):
            with self.subTest(malformed=malformed):
                source = replace(self.selected.source, lawful_disclosure=malformed)
                observed = replace(self.selected, source=source)
                result = self.verify(self.selected, observed)
                self.assertEqual(result.reason, 'source-lawful-disclosure-missing')
                self.assertIsNone(result.checkpoint_digest)

    def test_unencodable_source_or_read_observation_returns_unresolved(self):
        malformed = '\ud800'
        invalid_read = replace(self.selected, read=replace(self.selected.read, destination=malformed))
        invalid_source = replace(self.selected,
                                 source=replace(self.selected.source, source_identity=malformed),
                                 read=replace(self.selected.read, source_identity=malformed))
        for observation in (invalid_read, invalid_source):
            with self.subTest(observation=observation):
                result = self.verify(observation, observation)
                self.assertEqual(result.state, 'unresolved')
                self.assertEqual(result.reason, 'unencodable-projection-observation')
                self.assertIsNone(result.checkpoint_digest)

    def test_read_observation_is_bound_to_the_checkpoint(self):
        other = replace(self.selected, read=replace(self.selected.read, trust_revision='r2'))
        result = self.verify(self.selected, other)
        self.assertEqual(result.reason, 'read-trust-read-input-drift')
        first = self.verify(self.selected, self.selected)
        renewed = self.verify(other, other)
        self.assertNotEqual(first.checkpoint_digest, renewed.checkpoint_digest)
        self.assertTrue(renewed.unresolved)


if __name__ == '__main__':
    unittest.main()
