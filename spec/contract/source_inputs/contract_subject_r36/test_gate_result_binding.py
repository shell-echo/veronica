from dataclasses import asdict, replace
import hashlib
import json
import unittest
from unittest.mock import Mock

from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import test_gate_applicability, test_gate_policy
from .gate_result_binding import (
    ApplicabilityInputs, PolicyInputs, ResultBinding, binding_digest, compare_result_binding,
)
from .test_subject import REPO


def seal(value):
    return replace(value, reference=replace(value.reference, digest=binding_digest(value)))


class GateResultBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_applicability.GateApplicabilityTest.setUpClass()

    def setUp(self):
        self.policy_case = test_gate_policy.GatePolicyTest()
        self.policy_case.setUp()
        self.addCleanup(self.policy_case.doCleanups)
        self.applicability_case = test_gate_applicability.GateApplicabilityTest()
        self.applicability_case.setUp()
        self.addCleanup(self.applicability_case.doCleanups)
        self.gate, self.decision, self.cut, self.use = self.fixture('EvaluationGate')
        self.binding = self.result_for(self.gate, self.decision, self.cut, self.use)

    def fixture(self, gate_name):
        base, decision, cut = self.applicability_case.fixture(gate_name)
        policy = test_gate_policy.seal(replace(self.policy_case.policy, gate=gate_name))
        gate = self.policy_case.gate_for(base.definition, policy)
        definition = gate.definition
        decision = test_gate_applicability.seal(replace(decision, definition=definition.reference))
        cut = test_gate_applicability.seal(replace(cut, definition=definition.reference))
        use = replace(self.policy_case.use, policy=policy)
        use = self.with_execution(use, definition=definition.reference, subject=decision.subject.reference,
                                  branch=definition.branch, evaluator=definition.rules.evaluator,
                                  fixture=definition.rules.fixture, policy=policy.reference,
                                  profile=definition.rules.profile, scope=decision.scope, purpose=decision.subject.purpose)
        return gate, decision, cut, use

    def with_execution(self, use, **changes):
        execution = test_gate_policy.seal(replace(use.execution, **changes))
        return replace(use, execution=execution,
                       selection=self.policy_case.observation(execution, 'pre-execution', 10),
                       current=self.policy_case.observation(execution, 'consumption', 20))

    def result_for(self, gate, decision, cut, use):
        issuer = gate.definition.rules.result_issuer
        return seal(ResultBinding(ref(issuer.owner, 'result'), issuer, gate.definition.reference,
                                  decision.subject, decision.reference, cut.reference, use.policy.reference,
                                  use.selection.reference, use.current.reference, use.execution.reference))

    def proofs(self, gate, decision, cut, use):
        reader = gate.definition.rules.result_issuer
        trust, verify_applicability = self.applicability_case.proofs(decision, cut, reader)
        policy_frames, verify_policy = self.policy_case.frames_for(use)
        applicability = ApplicabilityInputs(decision, decision, cut, decision.issuer, cut.issuer, trust.frames)
        policy = PolicyInputs(use, use, use.policy.issuer, policy_frames)

        def verify(*args):
            if args[0] in tuple(frame.request for frame in trust.frames):
                return verify_applicability(*args)
            return verify_policy(*args)

        return applicability, policy, Mock(side_effect=verify)

    def check(self, reason='gate-result-binding-fixture-only', *, fixture=None, binding=None, proofs=None, **changes):
        gate, decision, cut, use = fixture if fixture is not None else (self.gate, self.decision, self.cut, self.use)
        binding = self.result_for(gate, decision, cut, use) if binding is None else binding
        applicability, policy, verifier = self.proofs(gate, decision, cut, use) if proofs is None else proofs
        args = dict(gate=gate, subject=decision.subject, selected=binding, observed=binding,
                    applicability=applicability, policy=policy, reader=gate.definition.rules.result_issuer,
                    lineage=self.policy_case.lineage, now=20, root=REPO, verify=verifier)
        args.update(changes)
        result = compare_result_binding(**args)
        state = 'revalidated' if reason == 'gate-result-binding-fixture-only' else 'unresolved'
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return verifier

    def test_two_gate_branches_bind_the_same_four_source_proofs(self):
        for name in ('EvaluationGate', 'ContractArtifactGate'):
            with self.subTest(name=name):
                gate, decision, cut, use = self.fixture(name)
                verifier = self.check(fixture=(gate, decision, cut, use))
                self.assertEqual(tuple(call.args[0].evidence.artifact for call in verifier.call_args_list),
                                 (decision.reference, cut.reference, use.selection.reference, use.current.reference))

    def test_selected_result_payload_and_content_digest(self):
        new_execution = ref(self.binding.execution.owner, 'other-execution')
        changed = seal(replace(self.binding, execution=new_execution))
        self.check('gate-result-binding-selection', observed=changed).assert_not_called()
        changed = replace(self.binding, execution=new_execution)
        self.check('gate-result-binding-selection', binding=changed).assert_not_called()

    def test_each_result_reference_must_match_its_original_verified_input(self):
        cases = {
            'definition': 'gate-result-binding-applicability',
            'applicability': 'gate-result-binding-applicability',
            'applicability_rule_cut': 'gate-result-binding-applicability',
            'policy': 'gate-result-binding-policy-execution',
            'policy_selection': 'gate-result-binding-policy-execution',
            'policy_current': 'gate-result-binding-policy-execution',
            'execution': 'gate-result-binding-policy-execution',
        }
        for field, reason in cases.items():
            with self.subTest(field=field):
                original = getattr(self.binding, field)
                other = replace(original, digest='sha256:' + 'f' * 64)
                self.check(reason, binding=seal(replace(self.binding, **{field: other})))

    def test_subject_and_definition_designated_authority_are_independently_selected(self):
        other_subject = replace(self.binding.subject, purpose='production-approval')
        self.check('gate-result-binding-context', binding=seal(replace(self.binding, subject=other_subject)))
        self.check('gate-applicability-purpose', binding=seal(replace(self.binding, subject=other_subject)),
                   subject=other_subject,
                   fixture=(self.gate, test_gate_applicability.seal(replace(self.decision, subject=other_subject)),
                            self.cut, self.use))
        other_issuer = ref(self.binding.issuer.owner, 'other-issuer')
        self.check('gate-applicability-consumer', binding=seal(replace(self.binding, issuer=other_issuer)),
                   reader=other_issuer).assert_not_called()

    def test_independently_valid_execution_proofs_cannot_move_subject_purpose_or_scope(self):
        another_subject = ref(self.use.execution.subject.owner, 'another-subject')
        for changes in ({'subject': another_subject}, {'scope': 'other-scope'},
                        {'purpose': 'another-purpose'}, {'purpose': None}):
            with self.subTest(changes=changes):
                use = self.with_execution(self.use, **changes)
                verifier = self.check('gate-result-binding-execution-context',
                                      fixture=(self.gate, self.decision, self.cut, use))
                self.assertEqual(verifier.call_count, 4)

    def test_contract_applicability_proofs_with_another_purpose_cannot_reuse_policy_proofs(self):
        gate, decision, cut, use = self.fixture('ContractArtifactGate')
        proofs = self.proofs(gate, decision, cut, use)
        subject = replace(decision.subject, purpose='other-purpose')
        decision = test_gate_applicability.seal(replace(decision, subject=subject))
        applicability, _, verifier = self.proofs(gate, decision, cut, use)
        self.assertEqual(applicability.frames[0].selected_evidence.subject, use.execution.subject)
        self.check('gate-result-binding-execution-context', fixture=(gate, decision, cut, use),
                   proofs=(applicability, proofs[1], verifier))
        self.assertEqual(verifier.call_count, 4)

    def test_execution_purpose_changes_the_digest_and_legacy_execution_keeps_its_encoding(self):
        execution = self.policy_case.execution
        content = asdict(execution)
        del content['purpose']
        del content['reference']['digest']
        payload = json.dumps({'profile': 'r36-gate-policy-use-fixture-v1', 'kind': 'Execution', 'content': content},
                             sort_keys=True, separators=(',', ':')).encode('ascii')
        self.assertEqual(execution.reference.digest, 'sha256:' + hashlib.sha256(payload).hexdigest())
        changed_without_resealing = replace(self.use.execution, purpose='other-purpose')
        self.check('gate-policy-record', fixture=(self.gate, self.decision, self.cut,
                                                  replace(self.use, execution=changed_without_resealing)))

    def test_unknown_applicability_and_revoked_policy_cut_stop_result_binding(self):
        unknown = test_gate_applicability.seal(replace(self.decision, outcome='unresolved'))
        verifier = self.check('gate-applicability-source-unresolved', fixture=(self.gate, unknown, self.cut, self.use))
        self.assertEqual(verifier.call_count, 2)
        current = test_gate_policy.seal(replace(self.use.current, disposition='revoked'))
        verifier = self.check('gate-policy-source-current', fixture=(self.gate, self.decision, self.cut,
                                                                     replace(self.use, current=current)))
        self.assertEqual(verifier.call_count, 2)

    def test_policy_verification_can_invalidate_an_earlier_applicability_proof(self):
        applicability, policy, verify = self.proofs(self.gate, self.decision, self.cut, self.use)
        first = applicability.frames[0]

        def verify_and_revoke(*args):
            verified = verify(*args)
            if args[0] == policy.frames[-1].request:
                authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
                change = Change('revoke-applicability', 'revoke', first.policy, first.request.checkpoint, 20,
                                authority, ref('Fixture Authorization', 'revoke-applicability'), first.policy.bp03_policy,
                                ref('BP05 Evidence Trust Authority', 'revocation-reason'))
                receipt = first.store.apply(selected=change, observed=change)
                self.assertFalse(receipt.historical)
            return verified

        self.check('gate-result-binding-trust-changed', proofs=(applicability, policy, verify_and_revoke))
        self.assertEqual(verify.call_count, 4)
