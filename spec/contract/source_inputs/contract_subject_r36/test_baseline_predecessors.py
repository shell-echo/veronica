from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36.model import Evidence
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import test_dependency_lock_predecessor
from .baseline_predecessors import (
    ArtifactUse, BaselineArtifactInputs, PURPOSE, compare_baseline_predecessors, content_digest,
)
from .test_subject import REPO


def seal(record):
    return replace(record, reference=replace(record.reference, digest=content_digest(record)))


class BaselinePredecessorsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_dependency_lock_predecessor.LockPredecessorTest.setUpClass()

    def setUp(self):
        case = test_dependency_lock_predecessor.LockPredecessorTest()
        case.setUp()
        self.addCleanup(case.doCleanups)
        self.case = case
        previous = case.predecessor
        frames = case.frames(tuple((frame.selected_evidence, PURPOSE) for frame in previous.evidence.frames),
                             'baseline-contract-evidence')
        use = replace(previous.observed, observation=ref('Fixture Consumer', 'direct-observation'),
                      authorization=ref('Fixture Authorization', 'direct-permit'),
                      access=tuple((frame.request.reference, frame.handling.reference, frame.authorization.reference)
                                   for frame in frames))
        receipt = previous.store.read_current(expected_result=use.result, expected_checkpoint=use.checkpoint, now=21)
        self.artifact_candidate = receipt.change.candidate
        record = seal(ArtifactUse(ref(self.artifact_candidate.issuer.owner, 'direct-baseline-use'),
                                  self.artifact_candidate.issuer, case.baseline_gate.definition.reference,
                                  case.baseline.reference, use))
        self.direct = BaselineArtifactInputs(
            record, record, replace(previous, selected=use, observed=use,
                                   evidence=replace(previous.evidence, frames=frames)),
            self.proof(record),
        )

    def proof(self, record):
        proof = Evidence(record.reference, 'baseline-artifact-result-use', record.issuer,
                         record.baseline_definition, record.baseline, self.artifact_candidate.assessment,
                         self.case.policy.observed.execution.scope)
        return self.case.frames(((proof, PURPOSE),), 'direct-issuer')[0]

    def check(self, reason='baseline-predecessors-fixture-only', **changes):
        case = self.case

        def verify(*args):
            return case.verifiers[args[0]](*args)

        args = dict(store=case.history.store, baseline_gate=case.baseline_gate, selected_baseline=case.baseline,
                    baseline=case.baseline, selected=case.use, observed=case.use, gate=case.gate,
                    applicability=case.applicability, policy=case.policy, predecessor=case.predecessor,
                    evidence=case.evidence, current_applicability=case.current_applicability,
                    current_policy=case.current_policy, issuer_frame=case.issuer_frame,
                    producer=case.options['producer'], direct=self.direct, now=21, root=REPO,
                    verify=Mock(side_effect=verify))
        args.update(changes)
        checked = compare_baseline_predecessors(**args)
        self.assertEqual((checked.state, checked.reason),
                         ('revalidated' if reason == 'baseline-predecessors-fixture-only' else 'unresolved', reason))
        self.assertFalse(checked.gate_passed or checked.domain_operation_granted)
        return args['verify']

    def with_use(self, **changes):
        use = replace(self.direct.observed.use, **changes)
        record = seal(replace(self.direct.observed, use=use))
        return replace(self.direct, selected=record, observed=record,
                       predecessor=replace(self.direct.predecessor, selected=use, observed=use))

    def test_both_predecessors_require_independent_current_proofs(self):
        verifier = self.check()
        self.assertEqual(verifier.call_count, 33)
        direct_calls = [call for call in verifier.call_args_list if call.args[0].purpose == PURPOSE]
        self.assertEqual(len(direct_calls), 9)
        self.assertTrue(all(call.args[0].reader == self.case.reader for call in verifier.call_args_list))
        self.assertTrue(all(call.args[0].lineage == self.case.lineage for call in verifier.call_args_list))

    def test_direct_predecessor_is_required_and_cannot_use_lock_evidence(self):
        self.check('baseline-artifact-selection', direct=None)
        previous = self.case.predecessor
        record = seal(replace(self.direct.observed, use=previous.observed))
        direct = replace(self.direct, selected=record, observed=record, predecessor=previous)
        self.check('artifact-predecessor-evidence-access', direct=direct)

    def test_binding_must_match_exact_containing_subject_and_use(self):
        for name in ('contract', 'lock', 'reader', 'lineage'):
            original = getattr(self.direct.observed.use, name)
            with self.subTest(name=name):
                self.check('baseline-artifact-binding', direct=self.with_use(**{name: ref(original.owner, 'other')}))
        for name in ('baseline', 'baseline_definition'):
            original = getattr(self.direct.observed, name)
            record = seal(replace(self.direct.observed, **{name: ref(original.owner, 'other')}))
            self.check('baseline-artifact-binding', direct=replace(self.direct, selected=record, observed=record))

    def test_direct_result_must_match_lock_predecessor(self):
        use = self.direct.observed.use
        self.check('baseline-artifact-result-composition',
                   direct=self.with_use(result=ref(use.result.owner, 'other-result')))
        self.check('baseline-artifact-result-composition',
                   direct=self.with_use(checkpoint='sha256:' + 'f' * 64))

    def test_direct_issuer_and_access_are_independently_verified(self):
        record = seal(replace(self.direct.observed, issuer=ref(self.artifact_candidate.issuer.owner, 'other')))
        self.check('baseline-artifact-issuer', direct=replace(self.direct, selected=record, observed=record))
        self.check('baseline-artifact-issuer-proof', direct=self.with_use(expires_at=23))
        self.check('evidence-proof-unverified', direct=replace(self.direct,
                   issuer_frame=replace(self.direct.issuer_frame, tag=bytes(32))))

    def test_use_record_version_cannot_conflict_with_result(self):
        record = seal(replace(self.direct.observed, reference=self.artifact_candidate.reference))
        self.assertNotEqual(record.reference.digest, self.artifact_candidate.reference.digest)
        self.check('baseline-artifact-use-version-conflict', direct=replace(
            self.direct, selected=record, observed=record, issuer_frame=self.proof(record)))

    def test_independent_access_cannot_reassign_original_use_version(self):
        source = self.direct.predecessor
        frames = self.case.frames(tuple((frame.selected_evidence, PURPOSE) for frame in source.evidence.frames),
                                   'contract-evidence')
        use = replace(source.observed, access=tuple(
            (frame.request.reference, frame.handling.reference, frame.authorization.reference) for frame in frames))
        self.assertEqual(use.access, self.case.predecessor.observed.access)
        record = seal(replace(self.direct.observed, use=use))
        direct = replace(self.direct, selected=record, observed=record, issuer_frame=self.proof(record),
                         predecessor=replace(source, selected=use, observed=use,
                                             evidence=replace(source.evidence, frames=frames)))
        self.check('baseline-artifact-use-version-conflict', direct=direct)

    def test_direct_observation_cannot_reassign_selected_evidence_or_binding_version(self):
        case = self.case
        for reference in (case.evidence.manifest.reference, case.evidence.bundle.reference,
                          case.evidence.manifest.items[0].reference, case.candidate.binding.applicability,
                          case.candidate.binding.policy_current):
            with self.subTest(reference=reference):
                changed_ref = replace(reference, digest='sha256:' + 'f' * 64)
                direct = self.with_use(observation=changed_ref)
                self.check('baseline-artifact-use-version-conflict',
                           direct=replace(direct, issuer_frame=self.proof(direct.observed)))

    def test_stale_direct_observation_stops_even_with_current_lock(self):
        self.check('baseline-artifact-selection', direct=self.with_use(observed_at=20))
        source = self.direct.predecessor
        first, *rest = source.evidence.frames
        stale = replace(first.handling, observed_at=20)
        evidence = replace(source.evidence, frames=(replace(first, handling=stale, selected_handling=stale), *rest))
        self.check('verification-read-handling', direct=replace(self.direct, predecessor=replace(source, evidence=evidence)))

    def test_lock_revoked_during_direct_verification_stops_composition(self):
        request = self.direct.issuer_frame.request
        verify = self.case.verifiers[request]

        def revoke(*args):
            self.case.history.revoke(self.case.receipt)
            return verify(*args)

        self.case.verifiers[request] = revoke
        self.check('baseline-predecessor-changed')
        self.check('lock-predecessor-local-current')

    def test_contract_revoked_during_direct_issuer_verification_stops_composition(self):
        request = self.direct.issuer_frame.request
        verify = self.case.verifiers[request]
        history = self.case.history.fixture.case

        def revoke(*args):
            history.history.revoke(history.history.revocation(history.receipt))
            return verify(*args)

        self.case.verifiers[request] = revoke
        self.check('baseline-predecessor-changed')
        self.check('artifact-predecessor-local-current')

    def test_lock_trust_revoked_after_lock_check_stops_composition(self):
        request = self.direct.issuer_frame.request
        verify = self.case.verifiers[request]
        frame = self.case.applicability.frames[0]

        def revoke(*args):
            change = Change('revoke-proof', 'revoke', frame.policy, frame.request.checkpoint, 21,
                            ref('BP05 Evidence Trust Authority', 'policy-actor'),
                            ref('Fixture Authorization', 'revoke-permit'), frame.policy.bp03_policy,
                            ref('BP05 Evidence Trust Authority', 'revocation-reason'))
            frame.store.apply(selected=change, observed=change)
            return verify(*args)

        self.case.verifiers[request] = revoke
        self.check('baseline-predecessor-trust-changed')
