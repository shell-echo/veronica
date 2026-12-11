from dataclasses import replace
import hashlib
import hmac
import unittest
from unittest.mock import Mock

from .model import Evidence, Ref, TrustCut, TrustPolicy, compare


def ref(owner, identity, revision='1'):
    digest = hashlib.sha256(f'{owner}\n{identity}\n{revision}'.encode('ascii')).hexdigest()
    return Ref(owner, identity, revision, 'sha256:' + digest)


class EvidenceTrust(unittest.TestCase):
    def setUp(self):
        self.secret = bytes(range(32))
        self.policy = TrustPolicy(
            reference=ref('BP05 Evidence Trust Authority', 'trust-policy'),
            artifact_class='manifest', scope='scope-one', issuer=ref('Fixture Authority', 'manifest-issuer'),
            method='fixture-hmac-sha256', key=ref('Fixture Custodian', 'test-key'),
            verification=ref('Fixture Custodian', 'protected-verification'),
            bp03_policy=ref('BP03 Authorization Authority', 'policy'),
            revocation=ref('BP05 Evidence Trust Authority', 'revocation-rule'), valid_from=10, expires_at=50,
        )
        self.evidence = Evidence(
            artifact=ref('Fixture Authority', 'manifest'), artifact_class='manifest', issuer=self.policy.issuer,
            definition=ref('BP05 Gate Definition Authority', 'contract-artifact-gate'),
            subject=ref('Contract revision authority', 'contract-one'), execution=ref('Fixture Runner', 'execution'),
            scope='scope-one',
        )
        self.cut = TrustCut(
            policy=self.policy.reference, issuer=self.policy.issuer, key=self.policy.key,
            verification=self.policy.verification, bp03_policy=self.policy.bp03_policy, revocation=self.policy.revocation,
            observed_at=20, expires_at=21, policy_state='current', key_state='current', verification_state='allowed',
        )
        self.tag = bytes.fromhex('eb0f29555d78fc857221294731afe59a697c1383dddd1d93e2402306fd0443a4')
        self.verifier = Mock(side_effect=self.verify)

    def verify(self, method, key, verification, message, tag):
        self.assertEqual((method, key, verification), ('fixture-hmac-sha256', self.policy.key, self.policy.verification))
        return hmac.compare_digest(hmac.digest(self.secret, message, 'sha256'), tag)

    def check(self, **changes):
        args = dict(expected_policy=self.policy, observed_policy=self.policy, expected_evidence=self.evidence,
                    observed_evidence=self.evidence, cut=self.cut, tag=self.tag, now=20, verify=self.verifier)
        args.update(changes)
        return compare(**args)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_independent_test_verifier_accepts_exact_current_artifact_binding(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-trust-fixture-only'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        self.verifier.assert_called_once()

    def test_unknown_or_drifted_policy_is_unresolved_before_verification(self):
        self.assert_unresolved(self.check(observed_policy=None), 'evidence-policy-unavailable')
        self.assert_unresolved(self.check(observed_policy=replace(self.policy, method='unsigned')),
                               'evidence-policy-unavailable')
        for field, value in (
            ('artifact_class', 'bundle'), ('issuer', ref('Fixture Authority', 'another-issuer')),
            ('key', ref('Fixture Custodian', 'another-key')), ('revocation', ref('Fixture Authority', 'another-rule')),
            ('verification', ref('Fixture Custodian', 'different-read')),
            ('bp03_policy', ref('BP03 Authorization Authority', 'different-policy')),
        ):
            with self.subTest(field=field):
                self.assert_unresolved(self.check(observed_policy=replace(self.policy, **{field: value})),
                                       'evidence-policy-selection')
        self.verifier.assert_not_called()

    def test_exact_evidence_scope_and_issuer_are_required(self):
        self.assert_unresolved(self.check(observed_evidence=replace(self.evidence, issuer=None)),
                               'evidence-issuer-or-context-missing')
        for field, value in (
            ('artifact_class', 'bundle'), ('scope', 'scope-two'),
            ('issuer', ref('Fixture Authority', 'another-issuer')),
        ):
            with self.subTest(field=field):
                drifted = replace(self.evidence, **{field: value})
                self.assert_unresolved(self.check(expected_evidence=drifted, observed_evidence=drifted),
                                       'evidence-issuer-or-context-mismatch')
        self.verifier.assert_not_called()

    def test_validity_and_current_observations_fail_closed(self):
        for when in (False, 9, 50):
            with self.subTest(when=when):
                self.assert_unresolved(self.check(now=when), 'evidence-policy-validity')
        self.assert_unresolved(self.check(cut=replace(self.cut, observed_at=19)), 'evidence-trust-cut-unavailable')
        for change in ({'key_state': 'revoked'}, {'policy_state': 'unknown'}, {'verification_state': 'denied'}):
            with self.subTest(change=change):
                self.assert_unresolved(self.check(cut=replace(self.cut, **change)), 'evidence-trust-cut-restricted')
        for change in ({'issuer': ref('Fixture Authority', 'unverified')},
                       {'bp03_policy': ref('BP03 Authorization Authority', 'old-policy')},
                       {'key': ref('Fixture Custodian', 'old-key')}):
            with self.subTest(change=change):
                self.assert_unresolved(self.check(cut=replace(self.cut, **change)), 'evidence-trust-cut-mismatch')
        self.verifier.assert_not_called()

    def test_proof_cannot_be_reused_on_changed_exact_context(self):
        for field in ('definition', 'subject', 'execution', 'artifact'):
            with self.subTest(field=field):
                current = getattr(self.evidence, field)
                drifted = replace(self.evidence, **{field: ref(current.owner, current.identity, '2')})
                self.assert_unresolved(self.check(expected_evidence=drifted, observed_evidence=drifted),
                                       'evidence-proof-unverified')
        self.assertEqual(self.verifier.call_count, 4)

    def test_observed_evidence_must_match_the_independent_selection_before_verifying(self):
        for field in ('artifact', 'subject', 'definition', 'execution'):
            with self.subTest(field=field):
                current = getattr(self.evidence, field)
                drifted = replace(self.evidence, **{field: ref(current.owner, current.identity, '2')})
                self.assert_unresolved(self.check(observed_evidence=drifted), 'evidence-issuer-or-context-mismatch')
        self.verifier.assert_not_called()

    def test_absent_unverifiable_or_unavailable_verifier_does_not_grant(self):
        self.assert_unresolved(self.check(verify=None), 'evidence-proof-unavailable')
        self.assert_unresolved(self.check(tag=b'bad'), 'evidence-proof-unavailable')
        self.verifier.assert_not_called()
        self.assert_unresolved(self.check(tag=b'\x00' * 32), 'evidence-proof-unverified')
        self.assert_unresolved(self.check(verify=lambda *args: 1), 'evidence-proof-unverified')
        self.assert_unresolved(self.check(verify=Mock(side_effect=OSError())), 'evidence-proof-unavailable')

    def test_unregistered_protected_verification_reference_is_unresolved(self):
        registry = {ref('Fixture Custodian', 'other-verification'): self.verify}

        def verify_registered(method, key, verification, message, tag):
            return registry[verification](method, key, verification, message, tag)

        verifier = Mock(side_effect=verify_registered)
        self.assert_unresolved(self.check(verify=verifier), 'evidence-proof-unavailable')
        verifier.assert_called_once()
