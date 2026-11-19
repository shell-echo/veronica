import unittest

from evidence_revalidation import compose
from memory_use import Observation, Request
from source_evidence_successor import Evidence


class EvidenceRevalidation(unittest.TestCase):
    def setUp(self):
        self.cut = 'cut/a'
        self.records = ('record/a@1', 'record/b@1')
        self.request = Request('purpose-1', 'lineage-1', 'repr-1')
        self.predicates = tuple((key, 'allowed') for key in (
            'privacy', 'consent', 'retention', 'deletion', 'classification',
            'retrieval', 'export', 'isolation', 'audit'))
        self.observation = Observation(self.cut, self.records, ('current', 'current'),
                                       ('wm-a', 'wm-b'), self.predicates, True)
        self.evidence_refs = self.records
        self.evidence_cut_refs = (self.cut,)
        self.evidence = (
            Evidence('record/a@1', 'issuer/1', 'original-source', 'signed-ref',
                     'sha256:' + '0' * 64, 'current', True),
            Evidence('record/b@1', 'issuer/1', 'original-source', 'signed-ref',
                     'sha256:' + '1' * 64, 'current', True),
            Evidence(self.cut, 'issuer/1', 'source-cut', 'cut-proof',
                     'sha256:' + '2' * 64, 'current', True),
        )

    def call(self, **changes):
        values = dict(
            cut_ref=self.cut, record_refs=self.records,
            declared_purpose='purpose-1', declared_lineage='lineage-1',
            declared_representation='repr-1', observation=self.observation,
            request=self.request, expected_evidence=self.evidence,
            actual_evidence=self.evidence, evidence_record_refs=self.evidence_refs,
            evidence_cut_refs=self.evidence_cut_refs,
        )
        values.update(changes)
        return compose(**values)

    def test_complete_composition_remains_unresolved_and_unusable(self):
        result = self.call()
        self.assertTrue(result.evidence_revalidated)
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.eligible)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.use_authorized)

    def test_evidence_failure_precedes_consumer(self):
        bad = Evidence('record/a@1', 'issuer/1', 'original-source', 'signed-ref',
                       'sha256:' + '0' * 64, 'revoked', True)
        bad_evidence = (bad, self.evidence[1], self.evidence[2])
        result = self.call(expected_evidence=bad_evidence, actual_evidence=bad_evidence)
        self.assertEqual(result.reason, 'evidence-source-not-current')
        self.assertFalse(result.evidence_revalidated)
        self.assertFalse(result.revalidated)

    def test_consumer_failure_is_not_masked_by_matching_evidence(self):
        result = self.call(observation=Observation(self.cut, self.records,
                                                    ('revoked', 'current'), ('wm-a', 'wm-b'),
                                                    self.predicates, True))
        self.assertEqual(result.reason, 'consumer-source-not-current')
        self.assertTrue(result.evidence_revalidated)
        self.assertFalse(result.revalidated)

    def test_evidence_drift_and_typed_inputs_fail_closed(self):
        actual = Evidence('record/a@1', 'issuer/1', 'original-source', 'other',
                          'sha256:' + '0' * 64, 'current', True)
        actual_evidence = (actual, self.evidence[1], self.evidence[2])
        self.assertEqual(self.call(actual_evidence=actual_evidence).reason,
                         'evidence-expected-source-evidence-drift')
        self.assertEqual(self.call(observation=None).reason, 'consumer-typed-input')

    def test_evidence_refs_must_bind_exact_consumer_cut_and_records(self):
        foreign_refs = ('foreign/a', 'foreign/b')
        foreign_cut = ('foreign-cut',)
        foreign_evidence = (
            Evidence('foreign/a', 'issuer/1', 'original-source', 'signed-ref',
                     'sha256:' + '0' * 64, 'current', True),
            Evidence('foreign/b', 'issuer/1', 'original-source', 'signed-ref',
                     'sha256:' + '1' * 64, 'current', True),
            Evidence('foreign-cut', 'issuer/1', 'source-cut', 'cut-proof',
                     'sha256:' + '2' * 64, 'current', True),
        )
        self.assertEqual(self.call(expected_evidence=foreign_evidence,
                                   actual_evidence=foreign_evidence,
                                   evidence_record_refs=foreign_refs,
                                   evidence_cut_refs=foreign_cut).reason,
                         'evidence-consumer-binding')

    def test_lawful_read_and_predicate_gaps_remain_blocked(self):
        no_read = Observation(self.cut, self.records, ('current', 'current'),
                              ('wm-a', 'wm-b'), self.predicates, False)
        self.assertEqual(self.call(observation=no_read).reason, 'consumer-lawful-read-missing')
        missing = self.predicates[:-1]
        blocked = Observation(self.cut, self.records, ('current', 'current'),
                              ('wm-a', 'wm-b'), missing, True)
        self.assertEqual(self.call(observation=blocked).reason,
                         'consumer-duplicate-or-incomplete-bp03-predicates')


if __name__ == '__main__':
    unittest.main()
