from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36.test_model import ref

from . import test_artifact_result_store
from .artifact_predecessor import LockBinding, PURPOSE, UseObservation, compare_current_predecessor, lock_binding_digest
from .test_subject import REPO


def seal_lock(binding):
    return replace(binding, reference=replace(binding.reference, digest=lock_binding_digest(binding)))


class ArtifactPredecessor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_artifact_result_store.ResultHistory.setUpClass()

    def setUp(self):
        self.history = test_artifact_result_store.ResultHistory()
        self.history.addCleanup = self.addCleanup
        self.history.setUp()

    def prepare(self, *, outcome='passed', now=21, purpose=PURPOSE):
        arguments = self.history.prepare('issue', outcome=outcome)
        receipt = self.history.store.record(**arguments)
        candidate = receipt.change.candidate
        evidence = arguments['evidence']
        frames = []
        for frame in evidence.frames:
            request = replace(frame.request, purpose=purpose,
                              reference=ref(frame.request.reference.owner, frame.request.reference.identity + '-lock'))
            handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 1,
                               reference=ref(frame.handling.reference.owner, frame.handling.reference.identity + '-lock'))
            authorization = replace(frame.authorization, request=request, handling=handling.reference,
                                    observed_at=now, expires_at=now + 1,
                                    reference=ref(frame.authorization.reference.owner,
                                                  frame.authorization.reference.identity + '-lock'))
            frames.append(replace(frame, request=request, cut=replace(frame.cut, observed_at=now, expires_at=now + 1),
                                  selected_handling=handling, handling=handling,
                                  selected_authorization=authorization, authorization=authorization))
        evidence = replace(evidence, frames=tuple(frames))
        publisher = self.history.case.fixture
        publisher.auth.frames = evidence.frames
        publisher.verify.reset_mock()
        issuer = replace(arguments['issuer'], observed_at=now, expires_at=now + 1,
                         observation=ref('Fixture Trust Authority', 'lock-use-issuer'))
        access = tuple((frame.request.reference, frame.handling.reference, frame.authorization.reference)
                       for frame in frames)
        lock = seal_lock(LockBinding(ref('Fixture Dependency Lock Authority', 'lock-revision'),
                                     'ApplicationDependencyLockRevision', candidate.subject))
        use = UseObservation(lock.reference, lock.contract, candidate.reference,
                             receipt.checkpoint, candidate.definition, candidate.applicability, candidate.policy,
                             candidate.current_inputs, arguments['reader'], arguments['lineage'],
                             ref('Fixture Lock Consumer', 'selected-observation'),
                             ref('Fixture Authorization', 'selected-permit'), access, 'authorized-current',
                             now, now + 1)
        inputs = dict(store=self.history.store, selected_lock=lock, selected=use, observed=use,
                      selected_issuer=issuer, issuer=issuer,
                      gate=arguments['gate'], selected_assessment=arguments['selected_assessment'],
                      assessment=arguments['assessment'], evidence=evidence, now=now, root=REPO, verify=publisher.verify)
        return receipt, inputs

    def assert_state(self, actual, state, reason):
        self.assertEqual((actual.state, actual.reason), (state, reason))
        self.assertFalse(actual.gate_passed or actual.domain_operation_granted)

    def test_current_use_revalidates_original_bytes_after_evaluation_tick(self):
        receipt, inputs = self.prepare()
        self.assertEqual(receipt.change.observed_at, 20)
        self.assertEqual(inputs['now'], 21)
        checked = compare_current_predecessor(**inputs)
        self.assert_state(checked, 'revalidated', 'artifact-predecessor-fixture-only')
        self.assertEqual(inputs['verify'].call_count, 8)
        self.assertEqual(tuple(call.args[0].purpose for call in inputs['verify'].call_args_list), (PURPOSE,) * 8)

    def test_lock_selection_contract_and_current_revisions_are_checked_separately(self):
        _, inputs = self.prepare()
        use = inputs['selected']
        cases = (
            (dict(observed=replace(use, lock=ref(use.lock.owner, 'other-lock'))), 'artifact-predecessor-use-selection'),
            (dict(observed=replace(use, authorization=ref(use.authorization.owner, 'other-permit'))),
             'artifact-predecessor-use-selection'),
        )
        for change, reason in cases:
            with self.subTest(reason=reason, change=change):
                self.assert_state(compare_current_predecessor(**dict(inputs, **change)), 'unresolved', reason)
        for field in ('definition', 'applicability', 'policy', 'current_inputs'):
            value = use.current_inputs[::-1] if field == 'current_inputs' else ref('Other Authority', field)
            with self.subTest(field=field):
                wrong = replace(use, **{field: value})
                self.assert_state(compare_current_predecessor(**dict(inputs, selected=wrong, observed=wrong)),
                                  'unresolved', 'artifact-predecessor-current-composition')
        inputs['verify'].assert_not_called()

    def test_independent_lock_bytes_pin_branch_identity_and_exact_contract(self):
        _, inputs = self.prepare()
        lock, use = inputs['selected_lock'], inputs['selected']
        borrowed = replace(use, lock=lock.contract)
        other = ref(lock.contract.owner, 'other-contract')
        mismatched = replace(use, contract=other)
        for binding, observation in (
            (lock, borrowed),
            (replace(lock, reference=lock.contract), borrowed),
            (seal_lock(replace(lock, branch='ContractRevision')), use),
            (lock, mismatched),
            (replace(lock, contract=other), mismatched),
        ):
            with self.subTest(branch=binding.branch, lock=observation.lock, contract=observation.contract):
                checked = compare_current_predecessor(**dict(inputs, selected_lock=binding,
                                                              selected=observation, observed=observation))
                self.assert_state(checked, 'unresolved', 'artifact-predecessor-lock-binding')
        changed = seal_lock(replace(lock, contract=other))
        mismatched = replace(mismatched, lock=changed.reference)
        checked = compare_current_predecessor(**dict(inputs, selected_lock=changed, selected=mismatched, observed=mismatched))
        self.assert_state(checked, 'unresolved', 'artifact-predecessor-current-composition')
        inputs['verify'].assert_not_called()

    def test_exact_current_read_and_reused_historical_receipt(self):
        receipt, inputs = self.prepare()
        self.history.revoke(self.history.revocation(receipt))
        self.assert_state(compare_current_predecessor(**inputs), 'unresolved', 'artifact-predecessor-local-current')
        recovered = self.history.store.recover(request='issue', expected_checkpoint=receipt.checkpoint)
        self.assertTrue(recovered.historical)
        self.assertEqual(recovered.change.candidate, receipt.change.candidate)
        inputs['verify'].assert_not_called()

    def test_lost_applicability_validity_blocks_even_while_result_is_valid(self):
        receipt, inputs = self.prepare(now=22)
        self.assertEqual(self.history.read(receipt, now=22), receipt)
        self.assert_state(compare_current_predecessor(**inputs), 'unresolved', 'artifact-predecessor-applicability-window')
        inputs['verify'].assert_not_called()

    def test_current_failed_result_is_not_a_usable_predecessor(self):
        receipt, inputs = self.prepare(outcome='failed')
        self.assertEqual(self.history.read(receipt, now=21), receipt)
        self.assert_state(compare_current_predecessor(**inputs), 'unresolved', 'artifact-predecessor-outcome')
        inputs['verify'].assert_not_called()

    def test_wrong_evidence_read_purpose_is_blocked_before_verification(self):
        _, inputs = self.prepare(purpose='gate-evidence')
        self.assert_state(compare_current_predecessor(**inputs), 'unresolved', 'artifact-predecessor-evidence-access')
        inputs['verify'].assert_not_called()

    def test_current_issuer_observation_and_each_evidence_proof_are_required(self):
        _, inputs = self.prepare()
        issuer = replace(inputs['issuer'], observed_at=20)
        checked = compare_current_predecessor(**dict(inputs, selected_issuer=issuer, issuer=issuer))
        self.assert_state(checked, 'unresolved', 'artifact-result-issuer')
        inputs['verify'].assert_not_called()
        evidence = inputs['evidence']
        damaged = replace(evidence.frames[-1], tag=b'\x00' * 32)
        checked = compare_current_predecessor(**dict(inputs, evidence=replace(evidence, frames=(*evidence.frames[:-1],
                                                                                               damaged))))
        self.assert_state(checked, 'unresolved', 'evidence-proof-unverified')

    def test_reads_new_evidence_access_at_consumption_tick(self):
        _, inputs = self.prepare()
        evidence = inputs['evidence']
        frame = evidence.frames[-1]
        stale = replace(frame.handling, observed_at=20)
        frames = (*evidence.frames[:-1], replace(frame, handling=stale, selected_handling=stale))
        checked = compare_current_predecessor(**dict(inputs, evidence=replace(evidence, frames=frames)))
        self.assert_state(checked, 'unresolved', 'verification-read-handling')

    def test_observed_revocation_during_evidence_check_blocks_consumption(self):
        receipt, inputs = self.prepare()
        verify = inputs['verify']
        revoke = self.history.revocation(receipt)

        def verify_after_revoke(*args):
            if guarded.call_count == 1:
                self.history.revoke(revoke)
            return verify(*args)

        guarded = Mock(side_effect=verify_after_revoke)
        checked = compare_current_predecessor(**dict(inputs, verify=guarded))
        self.assert_state(checked, 'unresolved', 'artifact-predecessor-changed')
        self.assertEqual(guarded.call_count, 8)
