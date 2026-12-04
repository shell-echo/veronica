from dataclasses import replace
import unittest

from . import test_deployment, test_gate_evidence_use, test_qualification
from .current_use import compare_local_admission, compare_local_execution
from .gate_evidence_use import DEFINITION_OWNER
from .lifecycle import Change, Head, revision_scope
from .qualification import environment_differences
from .reassessment import (
    APPLICABILITY_OWNER, Applicability, EvaluationDecision, EvaluationResult, ReadinessInputs,
    ReadinessResult, SelectedDefinitions, compare_readiness_environment,
)
from .test_current_use import execution_fixture
from .test_declaration import seal
from .test_deployment import observations, seal_projection
from .test_lifecycle import authorization_for
from .test_restricted_test import ref


def successor(declaration):
    return seal(replace(declaration, reference=replace(declaration.reference, revision='2')))


class ReadinessReassessmentTest(unittest.TestCase):
    def setUp(self):
        self.base = test_deployment.DeploymentEnvironmentTest()
        self.addCleanup(self.base.doCleanups)
        self.base.setUp()
        self.definitions = SelectedDefinitions(
            ref(DEFINITION_OWNER, 'evaluation'), ref('Fixture evaluation result authority', 'issuer'),
            ref(DEFINITION_OWNER, 'readiness'), ref('Fixture readiness result authority', 'issuer'),
            ref(APPLICABILITY_OWNER, 'readiness-rules'),
        )
        self.qualification = self.base.qualification
        self.evaluation = self.base.evaluation
        self.inputs = self.readiness_chain(self.qualification, self.evaluation, label='first',
                                           applicability_at=13, decision_at=16)

    def readiness_chain(self, qualification, evaluation, *, label, applicability_at, decision_at):
        deployment = qualification.deployment
        binding = deployment.reference, deployment.environment, deployment.formal_activation
        definitions = self.definitions
        applicability = seal_projection(Applicability(
            ref(APPLICABILITY_OWNER, label + '-applicability'), definitions.readiness, deployment.reference,
            deployment.environment, definitions.readiness_rules, 'required', applicability_at, 30,
        ))
        decision = seal_projection(EvaluationDecision(
            ref('BP05 Evaluation Authority', label + '-decision'), evaluation.profile.reference,
            evaluation.subject.reference, evaluation.execution.reference, deployment.environment,
            deployment.formal_activation, 'satisfied', decision_at, 30,
        ))
        evaluation_result = seal_projection(EvaluationResult(
            ref(definitions.evaluation_issuer.owner, label + '-evaluation-result'), definitions.evaluation,
            definitions.evaluation_issuer, evaluation.subject.reference, deployment.environment,
            deployment.formal_activation, qualification.result.reference, decision.reference,
            'passed', decision_at + 1, 30,
        ))
        readiness = seal_projection(ReadinessResult(
            ref(definitions.readiness_issuer.owner, label + '-readiness'), definitions.readiness,
            definitions.readiness_issuer, *binding, applicability.reference, qualification.result.reference,
            evaluation_result.reference, decision.reference, 'passed', decision_at + 2, 30,
        ))
        return ReadinessInputs(applicability, decision, evaluation_result, readiness)

    def change_environment(self, action='replace'):
        new = successor(self.base.declaration) if action == 'replace' else None
        receipt = self.base.apply(Change('next', action, self.base.scope, self.base.head, new, self.base.actor, 21))
        return new, receipt.head

    def new_evaluation_chain(self, declaration, head):
        old_qualification, old_evaluation = self.qualification, self.evaluation
        deployment = seal_projection(replace(
            old_qualification.deployment, reference=replace(old_qualification.deployment.reference, revision='2'),
            environment=declaration.reference,
        ))
        evidence = seal_projection(replace(
            old_qualification.evidence, reference=ref(old_qualification.evidence.reference.owner, 'new-evidence'),
            deployment=deployment.reference, environment=declaration.reference,
        ))
        result = seal_projection(replace(
            old_qualification.result, reference=ref(old_qualification.result.reference.owner, 'new-qualification'),
            deployment=deployment.reference, environment=declaration.reference, evidence=evidence.reference, observed_at=22,
        ))
        qualification = replace(
            old_qualification, deployment=deployment, declaration=declaration, checkpoint=head.checkpoint,
            result=result, evidence=evidence,
            sources=observations(declaration, result.reference, 'deployment-qualification', now=29),
        )
        profile = seal_projection(replace(
            old_evaluation.profile, reference=ref(old_evaluation.profile.reference.owner, 'new-profile'),
            deployment=deployment.reference, environment=declaration.reference,
        ))
        covered = ref(old_evaluation.execution.execution.owner, 'new-covered-run')
        subject = seal_projection(replace(
            old_evaluation.subject, reference=ref(old_evaluation.subject.reference.owner, 'new-subject'),
            deployment=deployment.reference, environment=declaration.reference,
            profile=profile.reference, covered_execution=covered,
        ))
        execution = seal_projection(replace(
            old_evaluation.execution, reference=ref(old_evaluation.execution.reference.owner, 'new-observation'),
            deployment=deployment.reference, environment=declaration.reference, observed_at=24,
            profile=profile.reference, subject=subject.reference, execution=covered,
        ))
        evaluation = replace(
            old_evaluation, profile=profile, subject=subject, execution=execution,
            sources=observations(declaration, execution.reference, 'deployment-evaluation', now=29),
        )
        return qualification, evaluation

    def check(self, expected_reason='readiness-environment-fixture-only', *, current=None, selected=None,
              qualification=None, evaluation=None, now=20):
        current = self.inputs if current is None else current
        selected = current if selected is None else selected
        qualification = self.qualification if qualification is None else qualification
        evaluation = self.evaluation if evaluation is None else evaluation
        result = compare_readiness_environment(
            self.base.store, selected, current, definitions=self.definitions, selected_qualification=qualification,
            qualification=qualification, selected_evaluation=evaluation, evaluation=evaluation, now=now,
        )
        self.assertEqual(result.reason, expected_reason)
        self.assertEqual(result.state, 'revalidated' if expected_reason.endswith('fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_replacement_preserves_history_and_requires_all_new_readiness_inputs(self):
        self.check()
        declaration, head = self.change_environment()
        old = self.qualification
        renewed_observations = replace(old, sources=observations(
            old.declaration, old.result.reference, 'deployment-qualification', now=29,
        ))
        self.check('deployment-environment-local-current', qualification=renewed_observations, now=29)
        historical = self.base.store.recover(request='issue', expected=self.base.head)
        self.assertTrue(historical.historical)
        self.assertEqual(historical.change.revision, old.declaration)

        qualification, evaluation = self.new_evaluation_chain(declaration, head)
        new = self.readiness_chain(qualification, evaluation, label='second', applicability_at=22, decision_at=25)
        self.check(current=new, qualification=qualification, evaluation=evaluation, now=29)
        for role, reason in (
            ('applicability', 'applicability-binding'), ('decision', 'evaluation-decision-binding'),
            ('evaluation', 'evaluation-result-binding'), ('readiness', 'result-binding'),
        ):
            with self.subTest(role=role):
                mixed = replace(new, **{role: getattr(self.inputs, role)})
                self.check('readiness-' + reason, current=mixed, qualification=qualification,
                           evaluation=evaluation, now=29)

    def test_revocation_leaves_old_inputs_unresolved_even_inside_validity_window(self):
        self.check()
        self.change_environment('revoke')
        renewal = replace(self.qualification, sources=observations(
            self.qualification.declaration, self.qualification.result.reference, 'deployment-qualification', now=22,
        ))
        self.check('deployment-environment-local-current', qualification=renewal, now=22)

    def test_local_head_must_have_existed_when_applicability_was_observed(self):
        early = self.readiness_chain(self.qualification, self.evaluation, label='early',
                                     applicability_at=9, decision_at=16)
        self.check('readiness-environment-local-current', current=early)

    def test_exact_designated_issuer_and_required_predecessors(self):
        def changed_readiness(**fields):
            return replace(self.inputs, readiness=seal_projection(replace(self.inputs.readiness, **fields)))

        for field in ('applicability', 'qualification', 'evaluation', 'decision', 'issuer'):
            with self.subTest(field=field):
                current = changed_readiness(**{field: ref(self.inputs.readiness.issuer.owner, 'other-' + field)})
                self.check('readiness-result-binding', current=current)

    def test_current_scope_keeps_nonpositive_and_out_of_order_results_unresolved(self):
        unknown = seal_projection(replace(self.inputs.readiness, outcome='unresolved'))
        self.check('readiness-stage-current', current=replace(self.inputs, readiness=unknown))
        expired = seal_projection(replace(self.inputs.readiness, expires_at=20))
        self.check('readiness-stage-current', current=replace(self.inputs, readiness=expired))
        premature = seal_projection(replace(self.inputs.readiness, observed_at=16))
        self.check('readiness-stage-order', current=replace(self.inputs, readiness=premature))

    def test_independent_selection_cannot_be_replaced_by_a_second_valid_projection(self):
        alternate = seal_projection(replace(
            self.inputs.readiness, reference=ref(self.definitions.readiness_issuer.owner, 'second-selected-candidate'),
        ))
        self.check('readiness-result-selection', current=replace(self.inputs, readiness=alternate), selected=self.inputs)
        self.check(current=replace(self.inputs, readiness=alternate))


class ConsumerReassessmentTest(unittest.TestCase):
    def test_test_admission_and_qualification_recheck_the_replaced_side(self):
        case = test_qualification.QualificationTest()
        self.addCleanup(case.doCleanups)
        case.setUp()
        left, right = case.pair
        left_store, right_store = case.stores
        self.assertEqual(case.compare().state, 'revalidated')
        _, left_execution = execution_fixture(left.declaration, case.actor, case.heads[0].checkpoint, label='left')
        _, right_execution = execution_fixture(right.declaration, case.actor, case.heads[1].checkpoint, label='right')
        changed = successor(left.declaration)
        command = Change('replace', 'replace', revision_scope(changed), case.heads[0], changed, case.actor, 20)
        authorization = authorization_for(command)
        head = left_store.apply(selected=command, observed=command, selected_authorization=authorization,
                                authorization=authorization, now=20).head
        self.assertEqual(case.compare().reason, 'restricted-test-environment-local-current')
        self.assertEqual(compare_local_execution(left_store, **left_execution).state, 'unresolved')
        self.assertEqual(compare_local_execution(right_store, **right_execution).state, 'revalidated')

        admission, execution = execution_fixture(
            changed, case.actor, head.checkpoint, admitted_at=20, label='left-successor',
        )
        self.assertEqual(compare_local_admission(left_store, **admission).state, 'revalidated')
        self.assertEqual(compare_local_execution(left_store, **execution).state, 'revalidated')
        new_run = case.run_for('left-successor', left.implementation, execution)
        new_pair = new_run, right
        self.assertEqual(case.compare(selected=new_pair, observed=new_pair,
                                      differences=environment_differences(changed, right.declaration)).state,
                         'revalidated')

    def test_replaced_test_environment_blocks_the_mixed_gate_but_not_deployment_only(self):
        case = test_gate_evidence_use.GateEvidenceUseTest()
        self.addCleanup(case.doCleanups)
        case.setUp()
        mixed = case.inputs()
        case.check(mixed)
        original = case.test_source
        changed = successor(original.environment)
        previous = Head(original.environment.reference, 'current', original.observation.checkpoint)
        head = case.apply(original.store, Change('replace', 'replace', revision_scope(changed), previous,
                                                 changed, case.actor, 20))
        case.check(mixed, 'gate-evidence-environment-local-current')
        deployment_only = test_gate_evidence_use.seal_definition(replace(
            case.definition, obligations=case.definition.obligations[:1],
        ))
        case.check(case.inputs(definition=deployment_only, sources=(case.deploy_source,)))

        origin = test_gate_evidence_use.seal_origin(replace(
            original.observation, environment=changed.reference, checkpoint=head.checkpoint, observed_at=20,
            source_fact=ref(original.observation.source_fact.owner, 'successor-observation'),
            execution=ref(original.observation.execution.owner, 'successor-execution'),
        ))
        old_capacity, old_test = case.definition.obligations
        definition = test_gate_evidence_use.seal_definition(replace(
            case.definition, reference=replace(case.definition.reference, revision='2'),
            obligations=(old_capacity, replace(old_test, environment=changed.reference)),
        ))
        source = replace(original, environment=changed, observation=origin)
        case.check(case.inputs(definition=definition, sources=(case.deploy_source, source)))
