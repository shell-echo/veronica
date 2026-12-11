from dataclasses import replace
import hmac
import sqlite3
import unittest
from unittest.mock import Mock

from . import test_inline_closure
from .authenticated_inline import VerificationFrame, verify_inline
from .current_verification import AuthorizationObservation, HandlingObservation, ReadRequest
from .model import Evidence, TrustCut, TrustPolicy, proof_message
from .policy_store import Change, PolicyStore
from .test_model import ref


class AuthenticatedInline(unittest.TestCase):
    def setUp(self):
        self.inline = test_inline_closure.InlineClosure()
        self.inline.setUp()
        case = self.inline
        self.evaluation = case.evaluation
        self.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        self.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        self.reader = ref('Lineage Authority', 'reader')
        self.lineage = ref('Lineage Authority', 'lineage')
        self.store_by_class = {}
        self.secrets = {}
        self.frames = (
            self.frame('manifest', case.manifest.reference, self.evaluation.execution,
                       ref('Fixture Assembler', 'manifest-issuer')),
            self.frame('bundle', case.bundle.reference, self.evaluation.execution,
                       ref('Fixture Packager', 'bundle-issuer')),
            *(self.frame('member', item.reference, item.execution, item.producer) for item in case.items),
        )
        self.verifier = Mock(side_effect=self.verify)

    def frame(self, artifact_class, artifact, execution, issuer):
        policy, store, checkpoint = self.policy_for(artifact_class, issuer)
        evidence = Evidence(artifact, artifact_class, issuer, self.evaluation.definition,
                            self.evaluation.subject, execution, self.evaluation.scope)
        request = ReadRequest(
            ref('Fixture Runner', 'request-' + artifact.identity), self.reader, self.lineage,
            'verify-artifact-proof', 'gate-evidence', 'proof-projection',
            'local-runner', ref('BP05 Assessment Environment Authority', 'environment'),
            evidence, policy.verification, checkpoint,
        )
        handling = HandlingObservation(ref('Data Handling Authority', 'handling-' + artifact.identity),
                                       request, 20, 22, 'allowed')
        authorization = AuthorizationObservation(
            ref('BP03 Authorization Authority', 'oad-' + artifact.identity), request, handling.reference,
            self.bp03, 20, 22, 'allowed',
        )
        cut = TrustCut(policy.reference, policy.issuer, policy.key, policy.verification, self.bp03,
                       policy.revocation, 20, 22, 'current', 'current', 'allowed')
        tag = hmac.digest(self.secrets[policy.key], proof_message(policy, evidence), 'sha256')
        return VerificationFrame(store, policy, evidence, evidence, cut, tag, request,
                                 handling, handling, authorization, authorization)

    def policy_for(self, artifact_class, issuer):
        if artifact_class not in self.store_by_class:
            db = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(db.close)
            identity = f'{artifact_class}-policy'
            key = ref('Fixture Key Custodian', f'{artifact_class}-key')
            self.secrets[key] = bytes([len(self.secrets) + 1]) * 32
            policy = TrustPolicy(ref('BP05 Evidence Trust Authority', identity), artifact_class, self.evaluation.scope,
                                 issuer, 'fixture-hmac-sha256', key,
                                 ref('Fixture Key Custodian', f'{artifact_class}-verification'), self.bp03,
                                 ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 80)
            store = PolicyStore(db, identity=identity, artifact_class=artifact_class,
                                authority=self.authority, create=True)
            change = Change(f'issue-{artifact_class}', 'issue', policy, None, 20, self.authority,
                            ref('Fixture Authorization', f'issue-{artifact_class}'), self.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            self.store_by_class[artifact_class] = (policy, store, checkpoint)
        return self.store_by_class[artifact_class]

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        frame = next(frame for frame in self.frames if frame.request == request)
        self.assertEqual((handling, authorization), (frame.handling.reference, frame.authorization.reference))
        self.assertEqual((method, key, verification), ('fixture-hmac-sha256', frame.policy.key, frame.policy.verification))
        return hmac.compare_digest(hmac.digest(self.secrets[key], message, 'sha256'), tag)

    def check(self, **changes):
        case = self.inline
        args = dict(expected_manifest=case.selected_manifest, observed_manifest=case.manifest,
                    expected_bundle=case.selected_bundle, observed_bundle=case.bundle,
                    payloads=case.payloads, frames=self.frames, reader=self.reader, lineage=self.lineage,
                    now=20, verify=self.verifier)
        args.update(changes)
        return verify_inline(**args)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_all_envelopes_and_members_have_separate_verified_frames(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-inline-verification-fixture-only'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        self.assertEqual([call.args[0].evidence.artifact for call in self.verifier.call_args_list],
                         [frame.selected_evidence.artifact for frame in self.frames])

    def test_bad_content_stops_before_any_verification(self):
        first, second = self.inline.payloads
        self.assert_unresolved(self.check(payloads=(replace(first, content=b'wrong-A'), second)),
                               'evidence-member-integrity')
        self.verifier.assert_not_called()

    def test_missing_extra_swapped_or_repeated_proof_frames_are_rejected(self):
        manifest, bundle, first, second = self.frames
        for frames, reason in (
            ((manifest, first, second), 'evidence-frame-closure'),
            ((*self.frames, second), 'evidence-frame-closure'),
            ((bundle, manifest, first, second), 'evidence-frame-context'),
            ((manifest, bundle, first, first), 'evidence-frame-context'),
        ):
            with self.subTest(reason=reason):
                self.assert_unresolved(self.check(frames=frames), reason)
        self.verifier.assert_not_called()

    def test_each_frame_binds_the_exact_kind_subject_execution_and_issuer(self):
        frame = self.frames[-1]
        for change in (
            {'artifact_class': 'bundle'}, {'subject': ref('Contract revision authority', 'other-subject')},
            {'execution': self.evaluation.execution}, {'issuer': ref('Fixture Producer', 'other-issuer')},
        ):
            with self.subTest(change=change):
                evidence = replace(frame.selected_evidence, **change)
                bad = replace(frame, selected_evidence=evidence, observed_evidence=evidence)
                self.assert_unresolved(self.check(frames=(*self.frames[:-1], bad)), 'evidence-frame-context')
        self.verifier.assert_not_called()

    def test_failed_proof_for_any_artifact_blocks_the_entire_closure(self):
        for index, frame in enumerate(self.frames):
            with self.subTest(index=index):
                self.verifier.reset_mock()
                frames = (*self.frames[:index], replace(frame, tag=b'\x00' * 32), *self.frames[index + 1:])
                self.assert_unresolved(self.check(frames=frames), 'evidence-proof-unverified')
                self.assertEqual(self.verifier.call_count, index + 1)

    def test_every_frame_must_belong_to_the_independently_selected_consumer(self):
        for field in ('reader', 'lineage'):
            with self.subTest(field=field):
                other = ref('Lineage Authority', 'different-' + field)
                rebound = []
                for frame in self.frames:
                    request = replace(frame.request, **{field: other})
                    handling = replace(frame.handling, request=request)
                    authorization = replace(frame.authorization, request=request)
                    rebound.append(replace(frame, request=request, selected_handling=handling, handling=handling,
                                           selected_authorization=authorization, authorization=authorization))
                one_changed = (*self.frames[:-1], rebound[-1])
                self.assert_unresolved(self.check(frames=one_changed), 'evidence-frame-consumer')
                self.assert_unresolved(self.check(frames=tuple(rebound)), 'evidence-frame-consumer')
        self.verifier.assert_not_called()

    def test_later_verification_can_invalidate_earlier_local_policy(self):
        manifest = self.frames[0]

        def verify_and_revoke(*args):
            verified = self.verify(*args)
            if args[0] == self.frames[-1].request:
                revoke = Change('revoke-manifest', 'revoke', manifest.policy, manifest.request.checkpoint,
                                20, self.authority, ref('Fixture Authorization', 'revoke-permit'), self.bp03,
                                ref('BP05 Evidence Trust Authority', 'revocation-reason'))
                manifest.store.apply(selected=revoke, observed=revoke)
            return verified

        verifier = Mock(side_effect=verify_and_revoke)
        self.assert_unresolved(self.check(verify=verifier), 'evidence-frame-policy-changed')
        self.assertEqual(verifier.call_count, 4)

    def test_later_frame_admission_failure_and_read_ref_conflict_stop_before_verifier(self):
        last = self.frames[-1]
        denied_auth = replace(last.authorization, outcome='denied')
        bad_auth_frame = replace(last, selected_authorization=denied_auth, authorization=denied_auth)
        self.assert_unresolved(self.check(frames=(*self.frames[:-1], bad_auth_frame)),
                               'verification-read-authorization')
        self.verifier.assert_not_called()

        first = self.frames[0]
        shared_req = replace(last.request, reference=first.request.reference)
        shared_handling = replace(last.handling, request=shared_req)
        shared_auth = replace(last.authorization, request=shared_req)
        conflict_frame = replace(
            last, request=shared_req, selected_handling=shared_handling, handling=shared_handling,
            selected_authorization=shared_auth, authorization=shared_auth,
        )
        self.assert_unresolved(self.check(frames=(*self.frames[:-1], conflict_frame)),
                               'evidence-frame-read-reference-conflict')
        self.verifier.assert_not_called()

    def test_manifest_and_bundle_cannot_share_owner_and_identity(self):
        case = self.inline
        same_identity = replace(case.bundle.reference, owner=case.manifest.reference.owner,
                                identity=case.manifest.reference.identity)
        rebound_bundle = replace(case.bundle, reference=same_identity)
        from .inline_closure import content_digest
        rebound_bundle = replace(rebound_bundle, reference=replace(same_identity, digest=content_digest(rebound_bundle)))
        bundle_frame = self.frame('bundle', rebound_bundle.reference, self.evaluation.execution,
                                  ref(same_identity.owner, 'bundle-issuer'))
        frames = (self.frames[0], bundle_frame, *self.frames[2:])
        self.assert_unresolved(self.check(expected_bundle=rebound_bundle, observed_bundle=rebound_bundle,
                                          frames=frames), 'evidence-frame-identity')
        self.verifier.assert_not_called()
