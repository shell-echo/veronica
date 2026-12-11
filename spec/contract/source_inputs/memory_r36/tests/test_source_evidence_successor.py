import unittest

from source_evidence_successor import Evidence, verify


class SourceEvidenceSuccessor(unittest.TestCase):
    def setUp(self):
        self.record_refs = ('src/1',)
        self.cut_refs = ()
        self.evidence = Evidence('src/1', 'issuer/1', 'original-source', 'signed-ref',
                                 'sha256:' + '0' * 64, 'current', True)

    def test_complete_evidence_remains_unresolved_and_unusable(self):
        result = verify((self.evidence,), (self.evidence,), self.record_refs, self.cut_refs)
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable)
        self.assertFalse(result.source_verified)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.use_authorized)

    def test_collections_and_items_fail_closed_before_field_access(self):
        self.assertEqual(verify([], [], self.record_refs, self.cut_refs).reason, 'typed-evidence-item')
        self.assertEqual(verify((object(),), (object(),), self.record_refs, self.cut_refs).reason,
                         'typed-evidence-item')
        self.assertEqual(verify((self.evidence,), (self.evidence,), None, self.cut_refs).reason,
                         'typed-evidence-refs')

    def test_refs_are_nonempty_unique_and_exactly_ordered(self):
        self.assertEqual(verify((self.evidence,), (self.evidence,), (), ()).reason,
                         'empty-evidence-refs')
        self.assertEqual(verify((self.evidence,), (self.evidence,), ('src/1',), ('src/1',)).reason,
                         'duplicate-evidence-ref')
        second = Evidence('src/2', 'issuer/2', 'original-source', 'signed-ref',
                          'sha256:' + '1' * 64, 'current', True)
        self.assertEqual(verify((self.evidence,), (self.evidence,), ('src/1', 'src/2'), ()).reason,
                         'evidence-coverage-or-order')
        self.assertEqual(verify((second, self.evidence), (second, self.evidence),
                                ('src/1', 'src/2'), ()).reason, 'evidence-coverage-or-order')

    def test_ref_text_rejects_empty_whitespace_and_wildcard(self):
        for refs in (('',), (' src/1',), ('*',)):
            self.assertEqual(verify((self.evidence,), (self.evidence,), refs, ()).reason,
                             'typed-evidence-refs')
        bad = Evidence('', 'issuer/1', 'original-source', 'signed-ref',
                       'sha256:' + '0' * 64, 'current', True)
        self.assertEqual(verify((bad,), (bad,), ('src/1',), ()).reason,
                         'evidence-coverage-or-order')

    def test_role_mechanism_integrity_and_lawful_are_required(self):
        cases = (
            Evidence('src/1', 'issuer/1', 'other', 'signed-ref', 'sha256:' + '0' * 64, 'current', True),
            Evidence('src/1', 'issuer/1', 'original-source', '', 'sha256:' + '0' * 64, 'current', True),
            Evidence('src/1', 'issuer/1', 'original-source', 'signed-ref', 'bad', 'current', True),
            Evidence('src/1', 'issuer/1', 'original-source', 'signed-ref', 1, 'current', True),
            Evidence('src/1', 'issuer/1', 'original-source', 'signed-ref', 'sha256:' + '0' * 64, 'current', 1),
        )
        for item in cases:
            self.assertIn(verify((item,), (item,), self.record_refs, self.cut_refs).reason,
                          ('incomplete-source-evidence', 'lawful-disclosure-missing'))

    def test_statuses_and_cut_role_fail_closed(self):
        for status in ('revoked', 'stale', 'deleted', 'unavailable', 'unknown'):
            item = Evidence('src/1', 'issuer/1', 'original-source', 'signed-ref',
                            'sha256:' + '0' * 64, status, True)
            self.assertEqual(verify((item,), (item,), self.record_refs, self.cut_refs).reason,
                             'source-not-current')
        cut = Evidence('src/1', 'issuer/1', 'source-cut', 'cut-proof',
                       'sha256:' + '0' * 64, 'current', True)
        self.assertEqual(verify((cut,), (cut,), (), ('src/1',)).state, 'revalidated')

    def test_expected_actual_drift_is_blocked(self):
        actual = Evidence('src/1', 'issuer/1', 'original-source', 'other-mechanism',
                          'sha256:' + '0' * 64, 'current', True)
        self.assertEqual(verify((self.evidence,), (actual,), self.record_refs, self.cut_refs).reason,
                         'expected-source-evidence-drift')
        malformed = Evidence('src/1', 'issuer/1', 'original-source', 'signed-ref', 1, 'current', True)
        self.assertEqual(verify((self.evidence,), (malformed,), self.record_refs, self.cut_refs).reason,
                         'incomplete-source-evidence')


if __name__ == '__main__':
    unittest.main()
