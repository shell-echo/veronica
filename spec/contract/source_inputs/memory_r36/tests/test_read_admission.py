import unittest

from read_admission import Decision, validate


def decision(**changes):
    value = dict(
        lineage_issuer='Lineage Authority',
        policy_issuer='BP03 Authorization Authority',
        source_issuer='Original Source Authority',
        reader_ref='reader/v1',
        target_cut_ref='cut/v1',
        action_ref='read/v1',
        purpose_ref='purpose/v1',
        representation_ref='representation/v1',
        destination_ref='destination/v1',
        environment_ref='environment/v1',
        request_ref='request/v1',
        read_policy_ref='policy/v1',
        source_mapping_ref='mapping/v1',
        disclosure_ref='disclosure/v1',
        evidence_ref='evidence/v1',
        consumer_ref='consumer/v1',
        outcome='allowed',
        current_inputs=tuple((kind, 'current') for kind in (
            'lineage', 'read_policy', 'source_mapping', 'disclosure', 'evidence', 'consumer')),
        decision_digest='sha256:' + '0' * 64,
    )
    value.update(changes)
    return Decision(**value)


class ReadAdmission(unittest.TestCase):
    def test_allowed_seam_never_authorizes_or_returns_data(self):
        result = validate(decision(), decision())
        self.assertTrue(result.revalidated)
        self.assertFalse(result.read_authorized)
        self.assertFalse(result.bytes_returned)
        self.assertFalse(result.use_authorized)

    def test_exact_refs_and_issuers_fail_on_drift(self):
        for field in ('reader_ref', 'target_cut_ref', 'action_ref', 'purpose_ref',
                      'representation_ref', 'destination_ref', 'environment_ref',
                      'request_ref', 'read_policy_ref', 'source_mapping_ref',
                      'disclosure_ref', 'evidence_ref', 'consumer_ref'):
            self.assertEqual(validate(decision(), decision(**{field: 'other'})).reason,
                             'read-admission-drift')
        self.assertEqual(validate(decision(), decision(source_issuer='Other Authority')).reason,
                         'read-admission-drift')

    def test_authority_and_digest_types_are_closed(self):
        self.assertEqual(validate(decision(lineage_issuer='Other'), decision(lineage_issuer='Other')).reason,
                         'typed-read-admission')
        self.assertEqual(validate(decision(policy_issuer='Other'), decision(policy_issuer='Other')).reason,
                         'typed-read-admission')
        self.assertEqual(validate(decision(decision_digest='sha256:' + 'G' * 64),
                                  decision(decision_digest='sha256:' + 'G' * 64)).reason,
                         'typed-read-admission')

    def test_allowed_requires_six_unique_current_inputs(self):
        for missing in ('lineage', 'read_policy', 'source_mapping', 'disclosure', 'evidence', 'consumer'):
            inputs = tuple(item for item in decision().current_inputs if item[0] != missing)
            self.assertEqual(validate(decision(current_inputs=inputs), decision(current_inputs=inputs)).reason,
                             'missing-current-input')
        stale = tuple(('evidence', 'revoked') if kind == 'evidence' else (kind, 'current')
                      for kind, _ in decision().current_inputs)
        self.assertEqual(validate(decision(current_inputs=stale), decision(current_inputs=stale)).reason,
                         'current-input-not-current')
        duplicate = decision(current_inputs=decision().current_inputs + (('evidence', 'current'),))
        self.assertEqual(validate(duplicate, duplicate).reason, 'duplicate-current-input')

    def test_denied_and_unresolved_remain_non_authorizing(self):
        for outcome in ('denied', 'unresolved'):
            result = validate(decision(outcome=outcome, current_inputs=()),
                              decision(outcome=outcome, current_inputs=()))
            self.assertTrue(result.revalidated)
            self.assertFalse(result.read_authorized)
        self.assertEqual(validate(decision(outcome='unknown'), decision(outcome='unknown')).reason,
                         'typed-read-admission')
        self.assertEqual(validate(decision(outcome=[]), decision(outcome=[])).reason,
                         'typed-read-admission')

    def test_malformed_and_cache_inputs_fail_closed(self):
        self.assertEqual(validate(None, decision()).reason, 'typed-read-admission')
        heartbeat = decision(current_inputs=decision().current_inputs + (('heartbeat', 'current'),))
        self.assertEqual(validate(heartbeat, heartbeat).reason, 'typed-read-admission')
        self.assertEqual(validate(decision(reader_ref='*'), decision(reader_ref='*')).reason,
                         'typed-read-admission')


if __name__ == '__main__':
    unittest.main()
