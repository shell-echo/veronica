from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import test_gate_definition
from .gate_definition import SelectedRules
from .gate_policy import (
    DefinitionInputs, Execution, PolicyObservation, PolicyRevision, PolicyUse, compare_policy_use, content_digest,
)
from .test_subject import REPO


def seal(value):
    return replace(value, reference=replace(value.reference, digest=content_digest(value)))


class GatePolicyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_definition.GateDefinitionTest.setUpClass()

    def setUp(self):
        fixture = test_gate_definition.GateDefinitionTest()
        self.issuer = ref('Fixture threshold policy authority', 'issuer')
        self.lineage = ref('Lineage Authority', 'lineage')
        base = fixture.definition('EvaluationGate')
        self.policy = seal(PolicyRevision(
            ref(self.issuer.owner, 'evaluation-policy'), self.issuer, base.gate, base.contract, 70, 3, 5, 30,
        ))
        self.gate = self.gate_for(base, self.policy)
        self.reader = self.gate.definition.rules.result_issuer
        definition = self.gate.definition
        rules = definition.rules
        self.execution = seal(Execution(
            ref('Fixture runner', 'execution'), definition.reference,
            ref('BP05 Evaluation Authority', 'evaluation-subject'), definition.branch, rules.evaluator,
            rules.fixture, self.policy.reference, rules.profile, 'scope', 13,
        ))
        self.selection = self.observation(self.execution, 'pre-execution', 10)
        self.current = self.observation(self.execution, 'consumption', 20)
        self.use = PolicyUse(self.policy, self.execution, self.selection, self.current)

    def gate_for(self, base, policy):
        fixture = test_gate_definition.GateDefinitionTest()
        rules = replace(base.rules, policy=policy.reference)
        definition = test_gate_definition.seal(replace(base, rules=rules))
        return DefinitionInputs(definition, definition, SelectedRules(definition.gate, definition.contract, rules),
                                fixture.contract, fixture.contract, fixture.payloads)

    def observation(self, execution, phase, tick):
        return seal(PolicyObservation(
            ref(self.issuer.owner, phase), self.issuer, execution.policy, execution.definition,
            execution.subject, execution.reference, phase, 'current', tick, tick + 10,
        ))

    def frames_for(self, use):
        trust = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(trust.doCleanups)
        trust.reader = self.reader
        trust.lineage = self.lineage
        trust.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        trust.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        trust.store_by_class, trust.secrets = {}, {}
        execution = use.execution
        trust.evaluation = Evaluation(execution.definition, execution.subject, execution.reference, execution.scope)
        frames = []
        for observation in (use.selection, use.current):
            frame = trust.frame('gate-policy-observation', observation.reference, execution.reference,
                                observation.issuer)
            request = replace(frame.request, purpose='gate-policy-use')
            handling = replace(frame.handling, request=request)
            authorization = replace(frame.authorization, request=request)
            frames.append(replace(frame, request=request, handling=handling, selected_handling=handling,
                                  authorization=authorization, selected_authorization=authorization))
        trust.frames = tuple(frames)
        return trust.frames, Mock(side_effect=trust.verify)

    def check(self, reason='gate-policy-use-fixture-only', *, use=None, selected=None, gate=None, **overrides):
        use = self.use if use is None else use
        frames, verifier = self.frames_for(use)
        args = dict(gate=self.gate if gate is None else gate, selected=use if selected is None else selected,
                    observed=use, policy_issuer=self.issuer, frames=frames, reader=self.reader,
                    lineage=self.lineage, now=20, root=REPO, verify=verifier)
        args.update(overrides)
        result = compare_policy_use(**args)
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason.endswith('fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return verifier

    def test_policy_preselection_and_current_observation_have_separate_proofs(self):
        verifier = self.check()
        self.assertEqual(tuple(call.args[0].evidence.artifact for call in verifier.call_args_list),
                         (self.selection.reference, self.current.reference))

    def test_resealed_threshold_cannot_keep_the_old_definition_or_receipt(self):
        changed = seal(replace(self.policy, threshold=60))
        use = replace(self.use, policy=changed)
        self.check('gate-policy-definition-binding', use=use).assert_not_called()
        new_gate = self.gate_for(self.gate.definition, changed)
        execution = seal(replace(self.execution, definition=new_gate.definition.reference, policy=changed.reference))
        use = replace(use, execution=execution, current=self.observation(execution, 'consumption', 20))
        self.check('gate-policy-observation-binding', use=use, gate=new_gate).assert_not_called()
        revised = replace(use, selection=self.observation(execution, 'pre-execution', 10))
        self.check('gate-policy-selection', use=revised, selected=self.use, gate=new_gate).assert_not_called()

    def test_original_source_issuer_and_definition_are_independently_selected(self):
        other = ref(self.issuer.owner, 'another-issuer')
        self.check('gate-policy-definition-binding', policy_issuer=other).assert_not_called()
        definition = test_gate_definition.seal(replace(self.gate.definition,
                                                       branch='ContractRevision'))
        gate = replace(self.gate, selected=definition, definition=definition)
        self.check('gate-definition-catalog', gate=gate).assert_not_called()

    def test_actual_policy_bytes_and_execution_context_must_be_exact(self):
        unsealed = replace(self.policy, repetitions=2)
        self.check('gate-policy-record', use=replace(self.use, policy=unsealed)).assert_not_called()
        for field in ('definition', 'evaluator', 'fixture', 'policy', 'profile'):
            with self.subTest(field=field):
                execution = seal(replace(self.execution, **{field: ref('Fixture other owner', field)}))
                self.check('gate-policy-execution-binding', use=replace(self.use, execution=execution)).assert_not_called()

    def test_prior_observation_must_precede_start_and_cover_it(self):
        for observed_at, expires_at in ((4, 22), (13, 23), (14, 24), (10, 13)):
            with self.subTest(observed_at=observed_at, expires_at=expires_at):
                changed = seal(replace(self.selection, observed_at=observed_at, expires_at=expires_at))
                self.check('gate-policy-order-or-validity', use=replace(self.use, selection=changed)).assert_not_called()
        self.check('gate-policy-order-or-validity', now=30).assert_not_called()

    def test_current_source_requires_current_disposition_and_exact_tick(self):
        for disposition in ('revoked', 'replaced', 'unknown'):
            changed = seal(replace(self.current, disposition=disposition))
            self.check('gate-policy-source-current', use=replace(self.use, current=changed)).assert_not_called()
        changed = seal(replace(self.current, observed_at=19))
        self.check('gate-policy-order-or-validity', use=replace(self.use, current=changed)).assert_not_called()

    def test_no_observation_version_can_represent_both_phases(self):
        changed = seal(replace(self.current, reference=self.selection.reference))
        self.check('gate-policy-version-conflict', use=replace(self.use, current=changed)).assert_not_called()

    def test_each_proof_binds_exact_reader_and_original_issued_artifact(self):
        self.check('gate-policy-consumer', reader=ref(self.reader.owner, 'other')).assert_not_called()
        frames, verify = self.frames_for(self.use)
        self.check('gate-policy-proof-coverage', frames=frames[:1], verify=verify)
        self.check('gate-policy-proof-binding', frames=frames[::-1], verify=verify)
        verify.assert_not_called()
        for index, frame in enumerate(frames):
            with self.subTest(index=index):
                invalid = (*frames[:index], replace(frame, tag=b'\x00' * 32), *frames[index + 1:])
                self.check('evidence-proof-unverified', frames=invalid, verify=verify)

    def test_local_trust_revocation_invalidates_the_selected_proofs(self):
        frames, verify = self.frames_for(self.use)
        frame = frames[0]
        actor = ref('BP05 Evidence Trust Authority', 'policy-actor')
        revoke = Change('revoke', 'revoke', frame.policy, frame.request.checkpoint, 20, actor,
                        ref('Fixture Authorization', 'revoke-permit'), frame.policy.bp03_policy,
                        ref(actor.owner, 'revocation-reason'))
        frame.store.apply(selected=revoke, observed=revoke)
        self.check('verification-local-current-policy', frames=frames, verify=verify)
        verify.assert_not_called()
