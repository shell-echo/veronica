from dataclasses import dataclass, field
import unittest

from provider_source import SourceEvidence, verify


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))


def evidence(ref='source/1', **changes):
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


class ProviderSource(unittest.TestCase):
    def test_complete_binding_remains_unresolved(self):
        result = verify((evidence(),), (evidence(),), ('source/1',))
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertFalse(result.source_verified)
        self.assertFalse(result.current_verified)

    def test_typed_and_empty_inputs_fail_closed(self):
        self.assertEqual(verify([], [], ('source/1',)).reason, 'typed-source-evidence')
        self.assertEqual(verify((), (), ()).reason, 'empty-source-evidence')
        self.assertEqual(verify((object(),), (object(),), ('source/1',)).reason, 'typed-source-evidence-item')

    def test_refs_cover_exact_order(self):
        second = evidence('source/2')
        self.assertEqual(verify((evidence(),), (evidence(),), ('source/1', 'source/2')).reason, 'source-coverage-or-order')
        self.assertEqual(verify((second, evidence()), (second, evidence()), ('source/1', 'source/2')).reason, 'source-coverage-or-order')
        self.assertEqual(verify((evidence(), second), (evidence(), second), ('source/1', 'source/2')).state, 'revalidated')

    def test_duplicate_and_foreign_refs_fail_closed(self):
        duplicate = evidence('source/1')
        self.assertEqual(verify((evidence(), duplicate), (evidence(), duplicate), ('source/1', 'source/1')).reason, 'duplicate-source-ref')
        foreign = evidence('foreign/source')
        self.assertEqual(verify((foreign,), (foreign,), ('source/1',)).reason, 'source-coverage-or-order')

    def test_source_identity_revision_issuer_and_digest_are_required(self):
        for changes in (
            {'issuer': ''},
            {'source_identity': ''},
            {'source_revision': ''},
            {'integrity': 'sha256:' + 'G' * 64},
            {'integrity': 1},
        ):
            self.assertEqual(verify((evidence(**changes),), (evidence(**changes),), ('source/1',)).reason, 'incomplete-source-evidence')

    def test_lineage_is_complete_and_ordered(self):
        self.assertEqual(verify((evidence(lineage=LINEAGE[:-1]),), (evidence(lineage=LINEAGE[:-1]),), ('source/1',)).reason, 'incomplete-source-evidence')
        reversed_lineage = tuple(reversed(LINEAGE))
        self.assertEqual(verify((evidence(lineage=reversed_lineage),), (evidence(lineage=reversed_lineage),), ('source/1',)).reason, 'incomplete-source-evidence')
        malformed_lineage = ((),) + LINEAGE[1:]
        self.assertEqual(verify((evidence(lineage=malformed_lineage),), (evidence(lineage=malformed_lineage),), ('source/1',)).reason, 'incomplete-source-evidence')

    def test_verification_and_currentness_fail_closed(self):
        self.assertEqual(verify((evidence(verification='unknown'),), (evidence(verification='unknown'),), ('source/1',)).reason, 'source-not-verified')
        self.assertEqual(verify((evidence(currentness='stale'),), (evidence(currentness='stale'),), ('source/1',)).reason, 'source-not-current')
        self.assertEqual(verify((evidence(verification=[]),), (evidence(verification=[]),), ('source/1',)).reason, 'incomplete-source-evidence')
        self.assertEqual(verify((evidence(currentness=[]),), (evidence(currentness=[]),), ('source/1',)).reason, 'incomplete-source-evidence')

    def test_lawful_disclosure_is_explicit(self):
        self.assertEqual(verify((evidence(lawful_disclosure=False),), (evidence(lawful_disclosure=False),), ('source/1',)).reason, 'lawful-disclosure-missing')
        self.assertEqual(verify((evidence(lawful_disclosure=1),), (evidence(lawful_disclosure=1),), ('source/1',)).reason, 'lawful-disclosure-missing')

    def test_observed_disclosure_requires_a_boolean_even_when_equal_to_true(self):
        expected = (evidence(),)
        for numeric in (1, 1.0):
            with self.subTest(numeric=numeric):
                actual = (evidence(lawful_disclosure=numeric),)
                result = verify(expected, actual, ('source/1',))
                self.assertEqual(result.state, 'unresolved')
                self.assertEqual(result.reason, 'lawful-disclosure-missing')
        for previously_rejected in (False, 0, None):
            with self.subTest(previously_rejected=previously_rejected):
                actual = (evidence(lawful_disclosure=previously_rejected),)
                self.assertEqual(verify(expected, actual, ('source/1',)).reason,
                                 'expected-source-evidence-drift')
        self.assertEqual(verify(expected, expected, ('source/1',)).state, 'revalidated')

    def test_observed_false_is_rejected_even_if_equality_omits_disclosure(self):
        @dataclass(frozen=True)
        class SourceObservation(SourceEvidence):
            lawful_disclosure: bool = field(compare=False)

        declared = evidence()
        expected = (SourceObservation(**vars(declared)),)
        actual = (SourceObservation(**{**vars(declared), 'lawful_disclosure': False}),)
        self.assertEqual(expected, actual)
        result = verify(expected, actual, ('source/1',))
        self.assertEqual(result.state, 'unresolved')
        self.assertEqual(result.reason, 'expected-source-evidence-drift')

    def test_expected_actual_content_drift_does_not_pass(self):
        self.assertEqual(verify((evidence(),), (evidence(issuer='other'),), ('source/1',)).reason, 'expected-source-evidence-drift')


if __name__ == '__main__':
    unittest.main()
