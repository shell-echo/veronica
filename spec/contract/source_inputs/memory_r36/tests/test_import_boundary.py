import unittest

from import_boundary import ImportInput, validate


def item(**changes):
    values = dict(
        source_allocation='source-allocation',
        source_identity='source-record',
        source_revision='source-v1',
        source_ref='source-ref/v1',
        source_lineage='source-lineage/v1',
        destination_allocation='destination-allocation',
        destination_identity='destination-record',
        destination_lineage='destination-lineage/v1',
        provenance_ref='provenance/source-ref-v1',
        purpose='import-purpose/v1',
        source_current=True,
        lawful_disclosure=True,
        authorized=True,
    )
    values.update(changes)
    return ImportInput(**values)


class CrossProductImport(unittest.TestCase):
    def test_exact_authorized_import_is_only_a_new_destination_checkpoint(self):
        result = validate(item(), item())
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.destination_new)
        self.assertFalse(result.import_applied)
        self.assertFalse(result.source_reparented)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.use_authorized)

    def test_each_identity_and_provenance_field_is_exact(self):
        for field in (
            'source_allocation', 'source_identity', 'source_revision', 'source_ref',
            'source_lineage', 'destination_allocation', 'destination_identity',
            'destination_lineage', 'provenance_ref', 'purpose',
        ):
            with self.subTest(field=field):
                self.assertEqual(validate(item(), item(**{field: 'other'})).reason, 'import-drift')

    def test_same_allocation_or_identity_cannot_reparent(self):
        self.assertEqual(validate(item(destination_allocation='source-allocation'),
                                  item(destination_allocation='source-allocation')).reason,
                         'destination-allocation-reuse')
        self.assertEqual(validate(item(destination_identity='source-record'),
                                  item(destination_identity='source-record')).reason,
                         'destination-identity-reuse')

    def test_current_disclosure_and_authorization_are_independent_gates(self):
        for field, reason in (
            ('source_current', 'source-not-current'),
            ('lawful_disclosure', 'lawful-disclosure-missing'),
            ('authorized', 'import-not-authorized'),
        ):
            with self.subTest(field=field):
                self.assertEqual(validate(item(**{field: False}), item(**{field: False})).reason, reason)

    def test_malformed_typed_wildcard_and_unknown_inputs_fail_closed(self):
        self.assertEqual(validate(None, item()).reason, 'typed-import')
        self.assertEqual(validate(item(), []).reason, 'typed-import')
        self.assertEqual(validate(item(destination_identity='*'), item(destination_identity='*')).reason,
                         'typed-import')
        self.assertEqual(validate(item(purpose=' '), item(purpose=' ')).reason, 'typed-import')
        self.assertEqual(validate(item(source_current='unknown'), item(source_current='unknown')).reason,
                         'typed-import')


if __name__ == '__main__':
    unittest.main()
