import unittest

from evidence_revalidation import Observation, Request
from read_admission import Decision
from read_admission_composition import compose
from source_evidence_successor import Evidence


def admission(**changes):
    values = dict(
        lineage_issuer='Lineage Authority',
        policy_issuer='BP03 Authorization Authority',
        source_issuer='Original Source Authority',
        reader_ref='reader/v1', target_cut_ref='cut/a', action_ref='read/v1',
        purpose_ref='purpose-1', representation_ref='repr-1',
        destination_ref='destination/v1', environment_ref='environment/v1',
        request_ref='request/v1', read_policy_ref='policy/v1',
        source_mapping_ref='mapping/v1', disclosure_ref='disclosure/v1',
        evidence_ref='evidence/v1', consumer_ref='consumer/v1', outcome='allowed',
        current_inputs=tuple((kind, 'current') for kind in (
            'lineage', 'read_policy', 'source_mapping', 'disclosure', 'evidence', 'consumer')),
        decision_digest='sha256:' + '0' * 64,
    )
    values.update(changes)
    return Decision(**values)


class ReadAdmissionComposition(unittest.TestCase):
    def setUp(self):
        self.cut = 'cut/a'
        self.records = ('record/a@1', 'record/b@1')
        self.request = Request('purpose-1', 'lineage-1', 'repr-1')
        predicates = tuple((key, 'allowed') for key in (
            'privacy', 'consent', 'retention', 'deletion', 'classification',
            'retrieval', 'export', 'isolation', 'audit'))
        self.observation = Observation(self.cut, self.records, ('current', 'current'),
                                       ('wm-a', 'wm-b'), predicates, True)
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
            admission_expected=admission(), admission_actual=admission(),
            cut_ref=self.cut, purpose_ref='purpose-1', representation_ref='repr-1',
            request_ref='request/v1', consumer_ref='consumer/v1', record_refs=self.records,
            declared_purpose='purpose-1', declared_lineage='lineage-1',
            declared_representation='repr-1', observation=self.observation,
            request=self.request, expected_evidence=self.evidence,
            actual_evidence=self.evidence, evidence_record_refs=self.records,
            evidence_cut_refs=(self.cut,),
        )
        values.update(changes)
        return compose(**values)

    def test_complete_composition_is_checkpoint_only(self):
        result = self.call()
        self.assertTrue(result.admission_revalidated)
        self.assertTrue(result.evidence_revalidated)
        self.assertTrue(result.consumer_revalidated)
        self.assertTrue(result.revalidated)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.bytes_returned)
        self.assertFalse(result.use_authorized)

    def test_admission_failure_precedes_consumer_or_evidence(self):
        result = self.call(admission_actual=admission(action_ref='other'))
        self.assertEqual(result.reason, 'admission-read-admission-drift')
        self.assertFalse(result.admission_revalidated)

    def test_denied_or_unresolved_admission_cannot_enter_read_composition(self):
        for outcome in ('denied', 'unresolved'):
            with self.subTest(outcome=outcome):
                result = self.call(
                    admission_expected=admission(outcome=outcome, current_inputs=()),
                    admission_actual=admission(outcome=outcome, current_inputs=()),
                )
                self.assertEqual(result.reason, 'admission-outcome-not-allowed')
                self.assertTrue(result.admission_revalidated)
                self.assertFalse(result.evidence_revalidated)

    def test_admission_consumer_bindings_are_exact(self):
        self.assertEqual(self.call(cut_ref='other').reason, 'admission-consumer-binding')
        self.assertEqual(self.call(consumer_ref='other').reason, 'admission-consumer-binding')
        self.assertEqual(self.call(
            admission_expected=admission(purpose_ref='purpose-2'),
            admission_actual=admission(purpose_ref='purpose-2'),
            purpose_ref='purpose-2',
        ).reason, 'admission-consumer-binding')
        self.assertEqual(self.call(
            admission_expected=admission(representation_ref='repr-2'),
            admission_actual=admission(representation_ref='repr-2'),
            representation_ref='repr-2',
        ).reason, 'admission-consumer-binding')

    def test_evidence_failure_precedes_consumer(self):
        revoked = Evidence('record/a@1', 'issuer/1', 'original-source', 'signed-ref',
                           'sha256:' + '0' * 64, 'revoked', True)
        result = self.call(expected_evidence=(revoked, self.evidence[1], self.evidence[2]),
                           actual_evidence=(revoked, self.evidence[1], self.evidence[2]))
        self.assertEqual(result.reason, 'evidence-evidence-source-not-current')
        self.assertTrue(result.admission_revalidated)
        self.assertFalse(result.evidence_revalidated)

    def test_consumer_failure_after_matching_evidence_remains_blocked(self):
        observation = Observation(self.cut, self.records, ('revoked', 'current'),
                                   self.observation.source_watermarks,
                                   self.observation.predicates, True)
        result = self.call(observation=observation)
        self.assertEqual(result.reason, 'consumer-consumer-source-not-current')
        self.assertTrue(result.admission_revalidated)
        self.assertTrue(result.evidence_revalidated)
        self.assertFalse(result.consumer_revalidated)

    def test_malformed_cache_and_lawful_read_fail_closed(self):
        self.assertEqual(self.call(admission_expected=None).reason, 'admission-typed-read-admission')
        cached = admission(current_inputs=admission().current_inputs + (('heartbeat', 'current'),))
        self.assertEqual(self.call(admission_expected=cached, admission_actual=cached).reason,
                         'admission-typed-read-admission')
        no_read = Observation(self.cut, self.records, ('current', 'current'),
                              self.observation.source_watermarks,
                              self.observation.predicates, False)
        self.assertEqual(self.call(observation=no_read).reason,
                         'consumer-consumer-lawful-read-missing')


if __name__ == '__main__':
    unittest.main()
