from dataclasses import replace
import hmac
import sqlite3
import unittest
from unittest.mock import Mock

from .current_verification import AuthorizationObservation, HandlingObservation, ReadRequest, verify_current
from .model import Evidence, TrustCut, TrustPolicy, proof_message
from .policy_store import Change, PolicyStore
from .test_model import ref


class CurrentVerification(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(self.db.close)
        actor = ref('BP05 Evidence Trust Authority', 'policy-actor')
        self.policy = TrustPolicy(
            ref('BP05 Evidence Trust Authority', 'policy'), 'manifest', 'scope-one',
            ref('Fixture Issuer', 'issuer'), 'fixture-hmac-sha256', ref('Fixture Custodian', 'key'),
            ref('Fixture Custodian', 'verification'), ref('BP03 Authorization Authority', 'bp03-policy'),
            ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 80,
        )
        self.store = PolicyStore(self.db, identity='policy', artifact_class='manifest', authority=actor, create=True)
        self.issue = Change('issue', 'issue', self.policy, None, 20, actor,
                            ref('Fixture Authorization', 'issue-permit'), self.policy.bp03_policy)
        self.head = self.store.apply(selected=self.issue, observed=self.issue).checkpoint
        self.evidence = Evidence(
            ref('Fixture Issuer', 'manifest'), 'manifest', self.policy.issuer,
            ref('BP05 Gate Definition Authority', 'definition'), ref('Contract revision authority', 'contract'),
            ref('Fixture Runner', 'execution'), 'scope-one',
        )
        self.request = ReadRequest(
            ref('Fixture Runner', 'request'), ref('Lineage Authority', 'reader'), ref('Lineage Authority', 'lineage'),
            'verify-artifact-proof', 'gate-evidence', 'proof-projection', 'local-runner',
            ref('BP05 Assessment Environment Authority', 'environment'), self.evidence, self.policy.verification,
            self.head,
        )
        self.handling = HandlingObservation(ref('Data Handling Authority', 'handling'), self.request, 20, 22, 'allowed')
        self.authorization = AuthorizationObservation(
            ref('BP03 Authorization Authority', 'oad'), self.request, self.handling.reference,
            self.policy.bp03_policy, 20, 22, 'allowed',
        )
        self.cut = TrustCut(
            self.policy.reference, self.policy.issuer, self.policy.key, self.policy.verification,
            self.policy.bp03_policy, self.policy.revocation, 20, 22, 'current', 'current', 'allowed',
        )
        self.secret = bytes(range(32))
        self.tag = hmac.digest(self.secret, proof_message(self.policy, self.evidence), 'sha256')
        self.verifier = Mock(side_effect=self.verify)

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        self.assertEqual((request, handling, authorization),
                         (self.request, self.handling.reference, self.authorization.reference))
        self.assertEqual((method, key, verification), ('fixture-hmac-sha256', self.policy.key, self.policy.verification))
        return hmac.compare_digest(hmac.digest(self.secret, message, 'sha256'), tag)

    def check(self, **changes):
        arguments = dict(store=self.store, expected_policy=self.policy, expected_evidence=self.evidence,
                         observed_evidence=self.evidence, cut=self.cut, tag=self.tag, request=self.request,
                         expected_handling=self.handling, handling=self.handling,
                         expected_authorization=self.authorization, authorization=self.authorization,
                         now=20, verify=self.verifier)
        arguments.update(changes)
        return verify_current(**arguments)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def revoke(self):
        change = Change('revoke', 'revoke', self.policy, self.head, 20, self.issue.authority,
                        ref('Fixture Authorization', 'revoke-permit'), self.policy.bp03_policy,
                        ref('BP05 Evidence Trust Authority', 'revocation-reason'))
        return self.store.apply(selected=change, observed=change)

    def test_verified_fixture_uses_current_policy_and_the_exact_two_access_references(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-verification-local-fixture-only'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        self.verifier.assert_called_once()

    def test_missing_denied_wrong_owner_or_stale_access_observation_blocks(self):
        for change in (None, replace(self.handling, outcome='denied'), replace(self.handling, observed_at=19),
                       replace(self.handling, reference=ref('Fixture Authority', 'wrong-handling'))):
            with self.subTest(handling=change):
                self.assert_unresolved(self.check(handling=change), 'verification-read-handling')
        for change in (None, replace(self.authorization, outcome='unresolved'), replace(self.authorization, observed_at=19),
                       replace(self.authorization, reference=ref('Fixture Authority', 'wrong-oad'))):
            with self.subTest(authorization=change):
                self.assert_unresolved(self.check(authorization=change), 'verification-read-authorization')
        self.verifier.assert_not_called()

    def test_access_observations_cannot_be_reused_for_another_request(self):
        for field, value in (
            ('reader', ref('Lineage Authority', 'reader-two')), ('lineage', ref('Lineage Authority', 'lineage-two')),
            ('purpose', 'other-purpose'), ('representation', 'other-projection'), ('destination', 'other-runner'),
            ('environment', ref('BP05 Assessment Environment Authority', 'other-environment')),
        ):
            with self.subTest(field=field):
                request = replace(self.request, **{field: value})
                self.assert_unresolved(self.check(request=request), 'verification-read-handling')
                handling = replace(self.handling, request=request)
                self.assert_unresolved(self.check(request=request, expected_handling=handling, handling=handling),
                                       'verification-read-authorization')
        self.verifier.assert_not_called()

    def test_oad_requires_the_exact_handling_and_bp03_policy_even_when_independently_selected(self):
        for change in ({'handling': ref('Data Handling Authority', 'other-handling')},
                       {'policy': ref('BP03 Authorization Authority', 'older-policy')}):
            with self.subTest(change=change):
                authorization = replace(self.authorization, **change)
                self.assert_unresolved(self.check(expected_authorization=authorization, authorization=authorization),
                                       'verification-read-authorization')
        self.verifier.assert_not_called()

    def test_revoke_blocks_historical_and_current_revocation_heads_before_verifier(self):
        revoked = self.revoke()
        self.assert_unresolved(self.check(), 'verification-local-current-policy')
        request = replace(self.request, checkpoint=revoked.checkpoint)
        handling = replace(self.handling, request=request)
        authorization = replace(self.authorization, request=request)
        self.assert_unresolved(self.check(request=request, expected_handling=handling, handling=handling,
                                          expected_authorization=authorization, authorization=authorization),
                               'verification-local-current-policy')
        self.verifier.assert_not_called()

    def test_revocation_observed_after_the_verifier_discards_the_result(self):
        def verify_then_revoke(*args):
            self.assertTrue(self.verify(*args))
            self.revoke()
            return True

        verifier = Mock(side_effect=verify_then_revoke)
        self.assert_unresolved(self.check(verify=verifier), 'verification-local-policy-changed')
        verifier.assert_called_once()

    def test_policy_unavailable_and_proof_failure_stay_unresolved(self):
        self.assert_unresolved(self.check(tag=b'\x00' * 32), 'evidence-proof-unverified')
        self.verifier.assert_called_once()
        unavailable = Mock(side_effect=OSError())
        self.assert_unresolved(self.check(verify=unavailable), 'evidence-proof-unavailable')
        unavailable.assert_called_once()
        self.db.close()
        self.verifier.reset_mock()
        self.assert_unresolved(self.check(), 'verification-local-current-policy')
        self.verifier.assert_not_called()
