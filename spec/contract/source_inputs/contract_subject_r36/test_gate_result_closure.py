from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_authenticated_inline, test_inline_closure
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import (
    test_artifact_assessment, test_artifact_predecessor, test_gate_applicability, test_gate_inputs,
    test_gate_result_binding,
)
from .artifact_assessment import EvidenceInputs
from .gate_result_closure import ArtifactPredecessorInputs, ResultClosure, closure_digest, compare_result_closure
from .test_subject import REPO


def seal(value):
    return replace(value, reference=replace(value.reference, digest=closure_digest(value)))


class GateResultClosureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_artifact_predecessor.ArtifactPredecessor.setUpClass()
        test_gate_result_binding.GateResultBindingTest.setUpClass()

    def setUp(self):
        predecessor_case = test_artifact_predecessor.ArtifactPredecessor()
        predecessor_case.setUp()
        self.addCleanup(predecessor_case.doCleanups)
        self.history = predecessor_case.history
        binding_case = test_gate_result_binding.GateResultBindingTest()
        binding_case.setUp()
        self.addCleanup(binding_case.doCleanups)
        gate, decision, cut, use = binding_case.fixture('ApplicationDependencyLockGate')
        self.gate = gate
        self.reader = gate.definition.rules.result_issuer
        self.lineage = binding_case.policy_case.lineage
        artifact_fixture = self.history.case.fixture
        artifact_fixture.auth.reader = self.reader
        # The multi-hop fixture covers a later baseline consumer at tick 22.
        decision_at_artifact = test_gate_inputs.sealed(replace(artifact_fixture.gate.applicability, expires_at=23))
        artifact_fixture.gate = replace(artifact_fixture.gate, selected_applicability=decision_at_artifact,
                                        applicability=decision_at_artifact)
        artifact_fixture.assessment = test_artifact_assessment.seal_assessment(replace(
            artifact_fixture.assessment, applicability=decision_at_artifact.reference))
        self.receipt, previous = predecessor_case.prepare(now=20)
        self.predecessor_verify = previous['verify']
        lock = previous['selected_lock']
        lock_ref = replace(lock.reference, owner='Application dependency-lock authority')
        lock = test_artifact_predecessor.seal_lock(replace(lock, reference=lock_ref))
        previous_use = replace(previous['observed'], lock=lock.reference)
        self.predecessor = ArtifactPredecessorInputs(
            previous['store'], lock, previous_use, previous_use, previous['selected_issuer'], previous['issuer'],
            previous['gate'], previous['selected_assessment'], previous['assessment'], previous['evidence'],
        )
        self.subject = replace(decision.subject, reference=lock.reference)
        decision = test_gate_applicability.seal(replace(decision, subject=self.subject))
        use = binding_case.with_execution(use, subject=lock.reference)
        self.binding = binding_case.result_for(gate, decision, cut, use)
        self.applicability, self.policy, self.binding_verify = binding_case.proofs(gate, decision, cut, use)
        self.inline = test_inline_closure.InlineClosure()
        self.execution = use.execution
        self.evaluation = Evaluation(self.binding.definition, self.subject.reference,
                                     self.binding.execution, self.execution.scope)

    def evidence_for(self, *, evaluation=None, omit_last=False, item_change=None, reverse_members=False, contents=None):
        evaluation = self.evaluation if evaluation is None else evaluation
        self.inline.evaluation = evaluation
        obligations = self.gate.definition.rules.obligations
        if omit_last:
            obligations = obligations[:-1]
        payloads = tuple(self.inline.payload(row.identity, row.identity.encode('ascii') if contents is None
                                             else contents[row.identity]) for row in obligations)
        items = tuple(replace(self.inline.item(payload, row.identity), execution=self.execution.reference,
                              fixture=self.execution.fixture, evaluator=self.execution.evaluator)
                      for payload, row in zip(payloads, obligations))
        if item_change is not None:
            items = (replace(items[0], **item_change), *items[1:])
        manifest, bundle = self.inline.wrap(items)
        # These are the dependency-lock evidence envelopes, independent of the Contract predecessor.
        manifest = test_inline_closure.sealed(replace(
            manifest, reference=ref('Fixture Assembler', 'lock-manifest')))
        bundle = test_inline_closure.sealed(replace(
            bundle, reference=ref('Fixture Packager', 'lock-bundle'), manifest=manifest.reference))
        if reverse_members:
            bundle = test_inline_closure.sealed(replace(bundle, members=bundle.members[::-1]))
        trust = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(trust.doCleanups)
        trust.reader, trust.lineage, trust.evaluation = self.reader, self.lineage, evaluation
        trust.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        trust.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        trust.store_by_class, trust.secrets = {}, {}
        trust.frames = (
            trust.frame('manifest', manifest.reference, evaluation.execution, ref('Fixture Assembler', 'manifest-issuer')),
            trust.frame('bundle', bundle.reference, evaluation.execution, ref('Fixture Packager', 'bundle-issuer')),
            *(trust.frame('member', item.reference, item.execution, item.producer) for item in items),
        )
        self.evidence_verify = Mock(side_effect=trust.verify)
        return EvidenceInputs(manifest, manifest, bundle, bundle, payloads, trust.frames)

    def check(self, reason='gate-result-closure-fixture-only', *, evidence=None, transform=None, **changes):
        evidence = self.evidence_for() if evidence is None else evidence
        closure = seal(ResultClosure(ref(self.reader.owner, 'result-closure'), self.binding.reference,
                                     self.predecessor.observed.result, evidence.manifest.reference,
                                     evidence.bundle.reference))
        if transform is not None:
            closure = transform(closure)
        own = {frame.request for frame in evidence.frames}
        previous = {frame.request for frame in self.predecessor.evidence.frames}

        def verify(*args):
            if args[0] in own:
                return self.evidence_verify(*args)
            if args[0] in previous:
                return self.predecessor_verify(*args)
            return self.binding_verify(*args)

        args = dict(gate=self.gate, subject=self.subject, selected=closure, observed=closure, binding=self.binding,
                    applicability=self.applicability, policy=self.policy, predecessor=self.predecessor, evidence=evidence,
                    reader=self.reader, lineage=self.lineage, now=20, root=REPO, verify=Mock(side_effect=verify))
        args.update(changes)
        result = compare_result_closure(**args)
        state = 'revalidated' if reason == 'gate-result-closure-fixture-only' else 'unresolved'
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_exact_current_predecessor_and_two_evidence_sets_are_revalidated(self):
        self.check()
        self.assertEqual(self.predecessor_verify.call_count, 8)
        self.assertEqual(self.binding_verify.call_count, 4)
        self.assertEqual(self.evidence_verify.call_count, 7)

    def test_candidate_cannot_substitute_independent_references(self):
        for field, reason in (('binding', 'gate-result-closure-binding'),
                              ('predecessor', 'gate-result-closure-predecessor-binding'),
                              ('manifest', 'gate-result-closure-evidence-binding'),
                              ('bundle', 'gate-result-closure-evidence-binding')):
            with self.subTest(field=field):
                def change(value):
                    original = getattr(value, field)
                    return seal(replace(value, **{field: replace(original, digest='sha256:' + 'f' * 64)}))

                self.check(reason, transform=change)

    def test_predecessor_lock_contract_reader_and_lineage_are_independent(self):
        use = self.predecessor.observed
        for field in ('lock', 'contract', 'reader', 'lineage'):
            with self.subTest(field=field):
                other = replace(use, **{field: ref(getattr(use, field).owner, 'other-' + field)})
                self.check('gate-result-closure-predecessor-binding',
                           predecessor=replace(self.predecessor, selected=other, observed=other))
        self.predecessor_verify.assert_not_called()

    def test_signed_own_evidence_cannot_move_to_another_execution(self):
        other_execution = ref(self.execution.reference.owner, 'other-execution')
        evidence = self.evidence_for(evaluation=replace(self.evaluation, execution=other_execution))
        self.check('gate-result-closure-evidence-context', evidence=evidence)
        self.evidence_verify.assert_not_called()
        evidence = self.evidence_for(item_change={'execution': other_execution})
        self.check('gate-result-closure-item-binding', evidence=evidence)
        self.evidence_verify.assert_not_called()

    def test_own_evidence_requires_exact_obligations_member_order_bytes_and_proofs(self):
        self.check('gate-result-closure-obligation-coverage', evidence=self.evidence_for(omit_last=True))
        self.check('evidence-bundle-member-order', evidence=self.evidence_for(reverse_members=True))
        evidence = self.evidence_for()
        first, *rest = evidence.payloads
        self.check('evidence-member-integrity', evidence=replace(evidence, payloads=(replace(first, content=b'x'), *rest)))
        first, *rest = evidence.frames
        self.check('evidence-proof-unverified', evidence=replace(evidence, frames=(replace(first, tag=bytes(32)), *rest)))

    def test_current_predecessor_evidence_is_reverified(self):
        evidence = self.predecessor.evidence
        *first, last = evidence.frames
        broken = replace(evidence, frames=(*first, replace(last, tag=bytes(32))))
        self.check('evidence-proof-unverified', predecessor=replace(self.predecessor, evidence=broken))
        self.evidence_verify.assert_not_called()

    def test_predecessor_revocation_while_verifying_own_evidence_breaks_closure(self):
        evidence = self.evidence_for()
        revoke = self.history.revocation(self.receipt)
        verifier = self.evidence_verify

        def verify(*args):
            if args[0] == evidence.frames[-1].request:
                self.history.revoke(revoke)
            return verifier(*args)

        self.evidence_verify = verify
        self.check('gate-result-closure-predecessor-changed', evidence=evidence)
        recovered = self.history.store.recover(request='issue', expected_checkpoint=self.receipt.checkpoint)
        self.assertTrue(recovered.historical)

    def test_earlier_predecessor_evidence_trust_is_rechecked_after_own_evidence(self):
        evidence = self.evidence_for()
        previous = self.predecessor.evidence.frames[0]
        verifier = self.evidence_verify

        def verify(*args):
            if args[0] == evidence.frames[-1].request:
                change = Change('revoke-original-proof', 'revoke', previous.policy, previous.request.checkpoint, 20,
                                ref('BP05 Evidence Trust Authority', 'policy-actor'),
                                ref('Fixture Authorization', 'revoke-permit'), previous.policy.bp03_policy,
                                ref('BP05 Evidence Trust Authority', 'revocation-reason'))
                previous.store.apply(selected=change, observed=change)
            return verifier(*args)

        self.evidence_verify = verify
        self.check('gate-result-closure-trust-changed', evidence=evidence)

    def test_current_failed_predecessor_breaks_closure(self):
        predecessor_case = test_artifact_predecessor.ArtifactPredecessor()
        predecessor_case.setUp()
        self.addCleanup(predecessor_case.doCleanups)
        predecessor_case.history.case.fixture.auth.reader = self.reader
        _, previous = predecessor_case.prepare(now=20, outcome='failed')
        use = replace(previous['observed'], lock=self.subject.reference)
        predecessor = replace(self.predecessor, store=previous['store'], selected=use, observed=use,
                              evidence=previous['evidence'], selected_issuer=previous['selected_issuer'],
                              issuer=previous['issuer'])
        self.check('artifact-predecessor-outcome', predecessor=predecessor,
                   transform=lambda result: seal(replace(result, predecessor=use.result)))
