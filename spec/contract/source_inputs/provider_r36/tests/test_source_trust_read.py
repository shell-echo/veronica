import unittest
from dataclasses import replace

from source_trust_read import TrustReadInput, bind


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))


def item(**changes):
    value = dict(
        trust_authority='BP03 Authorization Authority',
        trust_ref='trust/1',
        trust_revision='r1',
        trust_material_ref='material/1',
        trust_method='approved-verification-method',
        trust_status='current',
        reader_authority='Lineage Authority',
        reader_ref='reader/1',
        reader_auth_ref='reader-auth/1',
        reader_auth_status='authenticated',
        source_owner='Original Source Owner',
        source_ref='source/1',
        source_identity='external-service',
        source_revision='r1',
        source_integrity='sha256:' + '0' * 64,
        source_auth_ref='source-auth/1',
        source_auth_status='authenticated',
        source_mapping_ref='mapping/1',
        source_mapping_revision='r1',
        source_status='current',
        disclosure_ref='disclosure/1',
        disclosure_revision='r1',
        disclosure_status='allowed',
        target_ref='target/1',
        action='read',
        purpose='approved-purpose',
        representation='canonical-projection',
        destination='veronica-context',
        environment='env/1',
        scope=('tenant', 'tenant-id'),
        lineage=LINEAGE,
    )
    value.update(changes)
    return TrustReadInput(**value)


class SourceTrustRead(unittest.TestCase):
    def test_exact_binding_is_only_a_checkpoint(self):
        result = bind(item(), item())
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertFalse(result.trust_verified)
        self.assertFalse(result.reader_authenticated)
        self.assertFalse(result.source_authenticated)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.bytes_released)

    def test_typed_and_malformed_inputs_fail_closed(self):
        self.assertEqual(bind(object(), item()).reason, 'typed-trust-read-input')
        self.assertEqual(bind(item(source_integrity='sha256:' + 'G' * 64), item()).reason,
                         'malformed-trust-read-input')
        self.assertEqual(bind(item(lineage=LINEAGE[:-1]), item()).reason,
                         'malformed-trust-read-input')
        for field in ('trust_status', 'reader_auth_status', 'source_auth_status',
                      'source_status', 'disclosure_status'):
            with self.subTest(field=field):
                self.assertEqual(bind(item(**{field: []}), item()).reason,
                                 'malformed-trust-read-input')

    def test_trust_and_reader_authorities_are_closed(self):
        self.assertEqual(bind(item(trust_authority='caller'), item()).reason, 'trust-authority-mismatch')
        self.assertEqual(bind(item(reader_authority='caller'), item()).reason, 'reader-authority-mismatch')

    def test_trust_status_precedes_reader_and_source(self):
        result = bind(item(trust_status='revoked', reader_auth_status='unknown', source_status='stale'), item())
        self.assertEqual(result.reason, 'trust-not-current')
        self.assertEqual(result.state, 'blocked')

    def test_reader_and_source_authentication_are_independent(self):
        self.assertEqual(bind(item(reader_auth_status='unknown'), item()).reason,
                         'reader-authentication-unknown')
        self.assertEqual(bind(item(source_auth_status='revoked'), item()).reason,
                         'source-authentication-not-current')

    def test_currentness_and_disclosure_are_required(self):
        self.assertEqual(bind(item(source_status='stale'), item()).reason, 'source-not-current')
        self.assertEqual(bind(item(disclosure_status='denied'), item()).reason,
                         'lawful-disclosure-unknown')
        self.assertEqual(bind(item(disclosure_status='revoked'), item()).reason,
                         'lawful-disclosure-not-current')

    def test_context_is_exactly_bound(self):
        for field in ('reader_ref', 'source_ref', 'target_ref', 'scope', 'action', 'purpose',
                      'representation', 'destination', 'environment', 'trust_revision',
                      'source_mapping_revision', 'disclosure_revision', 'lineage'):
            value = 'other' if field not in ('scope', 'lineage') else (
                ('tenant', 'other-tenant') if field == 'scope' else
                LINEAGE[:-1] + (('principal', 'other-principal'),))
            result = bind(item(), replace(item(), **{field: value}))
            self.assertEqual(result.reason, 'trust-read-input-drift', field)

    def test_lineage_order_and_duplicate_names_fail_closed(self):
        self.assertEqual(bind(item(lineage=tuple(reversed(LINEAGE))), item()).reason,
                         'malformed-trust-read-input')
        duplicate = LINEAGE[:-1] + (('tenant', 'other-tenant'),)
        self.assertEqual(bind(item(lineage=duplicate), item()).reason,
                         'malformed-trust-read-input')

    def test_ref_and_identity_fields_cannot_be_blank_or_wildcard(self):
        for field in ('trust_ref', 'trust_material_ref', 'reader_auth_ref', 'source_ref',
                      'source_identity', 'source_auth_ref', 'source_mapping_ref',
                      'disclosure_ref', 'target_ref'):
            with self.subTest(field=field):
                self.assertEqual(bind(item(**{field: ' * '}), item()).reason,
                                 'malformed-trust-read-input')

    def test_authentication_material_and_disclosure_are_not_authority(self):
        value = item(trust_material_ref='caller-claim', source_auth_ref='caller-claim',
                     disclosure_ref='caller-claim')
        result = bind(value, value)
        self.assertEqual(result.state, 'revalidated')
        self.assertFalse(result.trust_verified)
        self.assertFalse(result.source_authenticated)
        self.assertFalse(result.read_authorized)

    def test_expected_actual_drift_fails_closed(self):
        self.assertEqual(bind(item(), item(source_identity='other')).reason, 'trust-read-input-drift')


if __name__ == '__main__':
    unittest.main()
