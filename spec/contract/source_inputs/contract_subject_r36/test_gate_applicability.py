from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import test_gate_definition
from .gate_applicability import Applicability, RuleObservation, Subject, compare_applicability, content_digest
from .gate_definition import SelectedRules
from .gate_policy import DefinitionInputs
from .test_subject import REPO


# Independent expected projection of the subject owner table in member11.
SUBJECT_OWNERS = {
    'ApplicationDependencyLockRevision': 'Application dependency-lock authority',
    'ApplicationBaselineRevision': 'Application baseline authority',
    'PlatformIntegrationRevision': 'Application integration authority',
    'ExtensionQualificationSubjectRevision': 'BP02 qualification authority',
    'KernelBaselineRevision': 'BP05 Kernel baseline authority',
    'ModulePackageRevision': 'BP02 Module authority',
    'DeploymentRevision': 'Deployment configuration authority',
    'EvaluationSubjectRevision': 'BP05 Evaluation Authority',
}


def seal(value):
    return replace(value, reference=replace(value.reference, digest=content_digest(value)))


class GateApplicabilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_gate_definition.GateDefinitionTest.setUpClass()

    def setUp(self):
        self.issuer = ref('BP05 Gate Applicability Authority', 'applicability-issuer')
        self.lineage = ref('Lineage Authority', 'lineage')
        self.gate, self.decision, self.cut = self.fixture('EvaluationGate')

    def fixture(self, gate_name, outcome='required', *, purpose=None):
        fixture = test_gate_definition.GateDefinitionTest()
        definition = fixture.definition(gate_name)
        rules = definition.rules
        gate = DefinitionInputs(definition, definition, SelectedRules(gate_name, definition.contract, rules),
                                fixture.contract, fixture.contract, fixture.payloads)
        subject_ref = definition.contract
        if definition.branch != 'ContractRevision':
            identity = 'empty-target' if gate_name == 'ExtensionFreezeGate' else 'subject'
            subject_ref = ref(SUBJECT_OWNERS[definition.branch], identity)
        if purpose is None:
            purpose = {
                'ModuleAdmissionGate': 'formal-module-admission',
                'DeploymentQualificationGate': 'deployment-qualification',
                'EvaluationGate': 'production-readiness',
                'ProductionReadinessGate': 'production-readiness',
            }.get(gate_name, 'exact-purpose')
        subject = Subject(subject_ref, definition.branch, purpose)
        decision = seal(Applicability(ref(self.issuer.owner, 'decision'), self.issuer, definition.reference,
                                      subject, rules.applicability, 'scope', 20, 30, outcome))
        issuer = ref(rules.applicability.owner, 'rule-issuer')
        cut = seal(RuleObservation(ref(issuer.owner, 'rule-observation'), issuer, definition.reference,
                                   rules.applicability, 20, 30, 'current'))
        return gate, decision, cut

    def proofs(self, decision, cut, reader):
        trust = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(trust.doCleanups)
        trust.reader, trust.lineage = reader, self.lineage
        trust.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        trust.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        trust.store_by_class, trust.secrets = {}, {}
        trust.evaluation = Evaluation(decision.definition, decision.subject.reference, decision.reference, decision.scope)
        frames = []
        for kind, record in (('gate-applicability', decision), ('gate-rule-observation', cut)):
            frame = trust.frame(kind, record.reference, decision.reference, record.issuer)
            request = replace(frame.request, purpose='gate-applicability-use')
            handling = replace(frame.handling, request=request)
            authorization = replace(frame.authorization, request=request)
            frames.append(replace(frame, request=request, handling=handling, selected_handling=handling,
                                  authorization=authorization, selected_authorization=authorization))
        trust.frames = tuple(frames)
        return trust, Mock(side_effect=trust.verify)

    def check(self, reason='gate-applicability-required-fixture-only', *, fixture=None, proofs=None, **changes):
        gate, decision, cut = fixture if fixture is not None else (self.gate, self.decision, self.cut)
        reader = gate.definition.rules.result_issuer
        trust, verifier = self.proofs(decision, cut, reader) if proofs is None else proofs
        args = dict(gate=gate, subject=decision.subject, selected=decision, observed=decision, rule_cut=cut,
                    issuer=self.issuer, rule_issuer=cut.issuer, frames=trust.frames, reader=reader,
                    lineage=self.lineage, now=20, root=REPO, verify=verifier)
        args.update(changes)
        result = compare_applicability(**args)
        state = 'revalidated' if reason.endswith('required-fixture-only') else 'unresolved'
        self.assertEqual((result.state, result.reason), (state, reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return verifier

    def test_required_checks_both_original_records(self):
        verifier = self.check()
        self.assertEqual(tuple(call.args[0].evidence.artifact for call in verifier.call_args_list),
                         (self.decision.reference, self.cut.reference))

    def test_exact_definition_subject_branch_and_purpose(self):
        subject = self.decision.subject
        for field, value in (('reference', ref(subject.reference.owner, 'other-subject')),
                             ('branch', 'DeploymentRevision'), ('purpose', 'other-purpose')):
            with self.subTest(field=field):
                self.check('gate-applicability-binding', subject=replace(subject, **{field: value})).assert_not_called()
        decision = seal(replace(self.decision, subject=replace(subject, branch='DeploymentRevision')))
        self.check('gate-applicability-subject', fixture=(self.gate, decision, self.cut)).assert_not_called()
        wrong_owner = ref('Deployment configuration authority', 'deployment-revision')
        decision = seal(replace(self.decision, subject=replace(subject, reference=wrong_owner)))
        self.check('gate-applicability-subject', fixture=(self.gate, decision, self.cut)).assert_not_called()
        decision = seal(replace(self.decision, definition=ref(self.decision.definition.owner, 'other-definition')))
        self.check('gate-applicability-binding', fixture=(self.gate, decision, self.cut)).assert_not_called()

    def test_contract_subject_has_to_be_its_bound_checkpoint(self):
        gate, decision, cut = self.fixture('ContractArtifactGate')
        self.check(fixture=(gate, decision, cut))
        subject = replace(decision.subject, reference=ref(decision.subject.reference.owner, 'other-contract'))
        decision = seal(replace(decision, subject=subject))
        self.check('gate-applicability-subject', fixture=(gate, decision, cut)).assert_not_called()

    def test_post_freeze_purpose_is_limited_to_the_named_gate_use(self):
        for name, other_use in (
            ('ModuleAdmissionGate', 'module-activation'),
            ('DeploymentQualificationGate', 'traffic-permission'),
            ('EvaluationGate', 'kernel-freeze'),
            ('ProductionReadinessGate', 'production-approval'),
        ):
            with self.subTest(gate=name):
                self.check(fixture=self.fixture(name))
                self.check('gate-applicability-purpose', fixture=self.fixture(name, purpose=other_use)).assert_not_called()

    def test_both_exact_source_identities_and_rule_revision(self):
        other_issuer = ref(self.issuer.owner, 'other-issuer')
        self.check('gate-applicability-binding', issuer=other_issuer).assert_not_called()
        other_rule_issuer = ref(self.cut.issuer.owner, 'other-rule-issuer')
        self.check('gate-applicability-rule-binding', rule_issuer=other_rule_issuer).assert_not_called()
        cut = seal(replace(self.cut, rules=ref(self.cut.rules.owner, 'other-rule')))
        self.check('gate-applicability-rule-binding', rule_cut=cut).assert_not_called()
        reused_version = seal(replace(self.cut, reference=self.cut.rules))
        self.check('gate-applicability-version-conflict', rule_cut=reused_version).assert_not_called()

    def test_only_the_independently_selected_decision_can_be_consumed(self):
        altered = seal(replace(self.decision, expires_at=31))
        self.check('gate-applicability-selection', observed=altered).assert_not_called()
        altered = replace(self.decision, expires_at=31)
        self.check('gate-applicability-selection', selected=altered, observed=altered).assert_not_called()
        self.check('gate-applicability-consumer', reader=ref('Fixture result authority', 'other-reader')).assert_not_called()

    def test_missing_older_revoked_or_unknown_current_inputs_stop_consumption(self):
        older = seal(replace(self.decision, observed_at=19))
        self.check('gate-applicability-current', fixture=(self.gate, older, self.cut)).assert_not_called()
        for changes in ({'observed_at': 19}, {'disposition': 'revoked'}, {'disposition': 'unknown'}):
            with self.subTest(changes=changes):
                cut = seal(replace(self.cut, **changes))
                self.check('gate-applicability-current', rule_cut=cut).assert_not_called()
        self.check('gate-applicability-rule-binding', rule_cut=None).assert_not_called()
        self.check('gate-applicability-source-unresolved', fixture=self.fixture('EvaluationGate', 'unresolved'))

    def test_each_freeze_predecessor_requires_a_gate_and_no_fixture_exclusion_waives_it(self):
        mandatory = ('ContractArtifactGate', 'ApplicationDependencyLockGate', 'ApplicationBaselineGate',
                     'PlatformIntegrationGate', 'ExtensionFreezeGate', 'ReliabilityGate', 'SecurityGate',
                     'CompatibilityEvolutionGate')
        for name in mandatory:
            with self.subTest(gate=name):
                self.check(fixture=self.fixture(name))
                self.check('gate-applicability-mandatory', fixture=self.fixture(name, 'not-applicable'))
        self.check('gate-applicability-exclusion-unproved', fixture=self.fixture('EvaluationGate', 'not-applicable'))

    def test_both_proofs_are_separate_and_bound_to_the_decision(self):
        proofs = self.proofs(self.decision, self.cut, self.gate.definition.rules.result_issuer)
        left, right = proofs[0].frames
        self.check('gate-applicability-proof-coverage', proofs=proofs, frames=(left,)).assert_not_called()
        self.check('gate-applicability-proof-binding', proofs=proofs, frames=(right, left)).assert_not_called()
        self.check('gate-applicability-proof-binding', proofs=proofs, frames=(left, left)).assert_called_once()
        for index in (0, 1):
            with self.subTest(proof=index):
                proofs = self.proofs(self.decision, self.cut, self.gate.definition.rules.result_issuer)
                frames = list(proofs[0].frames)
                frame = frames[index]
                frames[index] = replace(frame, tag=bytes([frame.tag[0] ^ 1]) + frame.tag[1:])
                self.check('evidence-proof-unverified', proofs=proofs, frames=tuple(frames))

    def test_revocation_visible_after_verifying_the_second_proof_stops_use(self):
        trust, _ = self.proofs(self.decision, self.cut, self.gate.definition.rules.result_issuer)
        left, right = trust.frames

        def verify(*args):
            verified = trust.verify(*args)
            if args[0] == right.request:
                change = Change('revoke-decision', 'revoke', left.policy, left.request.checkpoint, 20,
                                trust.authority, ref('Fixture Authorization', 'revoke-decision'), trust.bp03,
                                ref('BP05 Evidence Trust Authority', 'revocation-reason'))
                receipt = left.store.apply(selected=change, observed=change)
                self.assertFalse(receipt.historical)
            return verified

        self.check('gate-applicability-trust-changed', proofs=(trust, Mock(side_effect=verify)))
