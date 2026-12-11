from dataclasses import replace
import sqlite3
import unittest

from .declaration import Claim, ReferenceClaim
from .deployment import (
    Deployment, EvaluationExecution, EvaluationInputs, EvaluationProfile, EvaluationSubject,
    QualificationEvidence, QualificationInputs, QualificationResult,
    compare_deployment_evaluation, compare_deployment_qualification, projection_digest,
)
from .lifecycle import Change, EnvironmentStore, revision_scope
from .restricted_test import DeclaredSourceObservation, declared_source_observation_digest
from .test_declaration import complete_declaration, seal, source
from .test_lifecycle import authorization_for
from .test_restricted_test import ref


def seal_projection(value):
    return replace(value, reference=replace(value.reference, digest=projection_digest(value)))


def seal_observation(value):
    return replace(value, reference=replace(value.reference, digest=declared_source_observation_digest(value)))


def observations(declaration, consumer, phase, *, now=20):
    return tuple(seal_observation(DeclaredSourceObservation(
        ref(cut.source.owner, phase + '-' + str(index)), declaration.reference, consumer,
        phase, cut, 'authorized-current', now, 30,
    )) for index, cut in enumerate(declaration.source_cuts))


def declaration_for(purpose):
    declaration = complete_declaration(purpose=purpose, validity=(2, 60))
    sources = {row.source.kind: row.source for row in declaration.source_cuts}
    old_configuration = sources['DeploymentRevision']
    old_activation = sources['FixtureLifecycle']
    configuration = source('DeploymentConfigurationRevision', old_configuration.owner, 'configuration')
    activation = source('FormalProviderActivationSetRevision', old_activation.owner, 'formal')
    original = {claim.name: claim.value for claim in declaration.claims}
    replacements = {
        'configuration': ReferenceClaim((configuration,)),
        'activation': ReferenceClaim((activation,)),
        'validity': replace(original['validity'], sources=(configuration,)),
    }
    claims = tuple(Claim(claim.name, replacements.get(claim.name, claim.value)) for claim in declaration.claims)
    source_replacements = {old_configuration: configuration, old_activation: activation}
    cuts = [replace(row, source=source_replacements.get(row.source, row.source))
            for row in declaration.source_cuts]
    cuts = tuple(sorted(cuts, key=lambda row: row.source.kind))
    return seal(replace(declaration, claims=claims, source_cuts=cuts)), ref(activation.owner, activation.identity)


class DeploymentEnvironmentTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(self.db.close)
        self.declaration, activation = declaration_for('deployment')
        self.scope = revision_scope(self.declaration)
        self.store = EnvironmentStore(self.db, scope=self.scope, create=True)
        self.actor = ref('Fixture actor', 'actor')
        self.head = self.apply(Change('issue', 'issue', self.scope, None, self.declaration, self.actor, 10)).head

        deployment = seal_projection(Deployment(
            ref('Deployment configuration authority', 'deployment'), self.declaration.reference, activation,
        ))
        binding = deployment.reference, deployment.environment, deployment.formal_activation
        definition = ref('Fixture Gate definition authority', 'deployment-qualification')
        evidence = seal_projection(QualificationEvidence(
            ref('Fixture deployment witness', 'evidence'), definition, *binding, 'deployment',
        ))
        result = seal_projection(QualificationResult(
            ref('Fixture Gate result authority', 'qualification'), definition, 'DeploymentQualificationGate',
            *binding, evidence.reference, 'passed', 12, 30,
        ))
        self.qualification = QualificationInputs(deployment, self.declaration, self.head.checkpoint, result,
                                                 evidence, observations(self.declaration, result.reference,
                                                                        'deployment-qualification'))
        profile = seal_projection(EvaluationProfile(ref('BP05 Evaluation Authority', 'profile'), *binding))
        run = ref('Fixture evaluation executor', 'covered-run')
        subject = seal_projection(EvaluationSubject(
            ref('BP05 Evaluation Authority', 'subject'), *binding, profile.reference, run,
        ))
        execution = seal_projection(EvaluationExecution(
            ref('Fixture evaluation executor', 'execution'), *binding,
            profile.reference, subject.reference, run, 'deployment', 15, 30,
        ))
        self.evaluation = EvaluationInputs(profile, subject, execution, observations(
            self.declaration, execution.reference, 'deployment-evaluation',
        ))

    def apply(self, change):
        authorization = authorization_for(change)
        return self.store.apply(selected=change, observed=change, selected_authorization=authorization,
                                authorization=authorization, now=change.observed_at)

    def qualify(self, value=None, *, selected=None, now=20):
        observed = self.qualification if value is None else value
        return compare_deployment_qualification(
            self.store, observed if selected is None else selected, observed, now=now,
        )

    def evaluate(self, value=None, *, qualification=None, now=20):
        observed = self.evaluation if value is None else value
        candidate = self.qualification if qualification is None else qualification
        return compare_deployment_evaluation(
            self.store, observed, observed, selected_qualification=candidate, qualification=candidate, now=now,
        )

    def expect(self, result, reason, *, accepted=False):
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if accepted else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_independent_qualification_and_later_evaluation(self):
        early = replace(self.qualification, sources=observations(
            self.declaration, self.qualification.result.reference, 'deployment-qualification', now=12,
        ))
        self.expect(self.qualify(early, now=12), 'deployment-qualification-fixture-only', accepted=True)
        self.expect(self.evaluate(), 'deployment-evaluation-fixture-only', accepted=True)

    def test_deployment_substitutions_fail_even_when_resealed(self):
        for field, change, reason in (
            ('environment', ref(self.declaration.reference.owner, self.declaration.reference.identity),
             'deployment-environment'),
            ('formal_activation', ref('Fixture activation owner', 'different-formal-set'), 'deployment-activation'),
        ):
            with self.subTest(field=field):
                deployment = seal_projection(replace(self.qualification.deployment, **{field: change}))
                self.expect(self.qualify(replace(self.qualification, deployment=deployment)), reason)

    def test_selected_result_cannot_be_replaced_with_another_self_consistent_result(self):
        result = seal_projection(replace(self.qualification.result,
                                         reference=ref('Other Fixture Gate issuer', 'qualification')))
        altered = replace(self.qualification, result=result, sources=observations(
            self.declaration, result.reference, 'deployment-qualification',
        ))
        self.expect(self.qualify(altered, selected=self.qualification), 'qualification-result-selection')
        self.expect(self.qualify(altered), 'deployment-qualification-fixture-only', accepted=True)

    def test_qualification_result_must_bind_its_deployment_and_gate(self):
        for field, change in (
            ('deployment', ref('Deployment configuration authority', 'other-deployment')),
            ('environment', ref(self.declaration.reference.owner, 'other-environment')),
            ('formal_activation', ref('Fixture activation owner', 'other-formal-set')),
            ('gate_kind', 'EvaluationGate'),
            ('gate_definition', ref('Fixture Gate definition authority', 'different-gate')),
            ('evidence', ref('Fixture deployment witness', 'other-evidence')),
        ):
            with self.subTest(field=field):
                result = seal_projection(replace(self.qualification.result, **{field: change}))
                self.expect(self.qualify(replace(self.qualification, result=result)), 'qualification-binding')

    def test_qualification_rejects_resealed_test_evidence(self):
        evidence = seal_projection(replace(self.qualification.evidence, purpose='restricted-test'))
        result = seal_projection(replace(self.qualification.result, evidence=evidence.reference))
        altered = replace(self.qualification, result=result, evidence=evidence, sources=observations(
            self.declaration, result.reference, 'deployment-qualification',
        ))
        self.expect(self.qualify(altered), 'qualification-evidence-purpose')

    def test_deployment_cannot_bind_an_exact_restricted_test_environment(self):
        declaration, _ = declaration_for('restricted-test')
        deployment = seal_projection(replace(self.qualification.deployment, environment=declaration.reference))
        altered = replace(self.qualification, declaration=declaration, deployment=deployment)
        self.expect(self.qualify(altered), 'deployment-environment')

    def test_qualification_result_expires_and_nonpositive_results_do_not_match(self):
        self.expect(self.qualify(now=30), 'qualification-result-current')
        for state in ('failed', 'revoked', 'unresolved'):
            with self.subTest(state=state):
                result = seal_projection(replace(self.qualification.result, outcome=state))
                self.expect(self.qualify(replace(self.qualification, result=result)), 'qualification-result-current')

    def test_every_evaluation_record_requires_exact_deployment_environment_and_activation(self):
        for carrier in ('profile', 'subject', 'execution'):
            for field, other in (
                ('deployment', ref('Deployment configuration authority', 'other-deployment')),
                ('environment', ref(self.declaration.reference.owner, 'other-environment')),
                ('formal_activation', ref('Fixture activation owner', 'other-formal-set')),
            ):
                with self.subTest(carrier=carrier, field=field):
                    changed = seal_projection(replace(getattr(self.evaluation, carrier), **{field: other}))
                    self.expect(self.evaluate(replace(self.evaluation, **{carrier: changed})),
                                'evaluation-deployment-binding')

    def test_execution_requires_exact_subject_profile_and_deployment_purpose(self):
        for field, other in (
            ('subject', ref('BP05 Evaluation Authority', 'other-subject')),
            ('profile', ref('BP05 Evaluation Authority', 'other-profile')),
            ('purpose', 'restricted-test'),
        ):
            with self.subTest(field=field):
                changed = seal_projection(replace(self.evaluation.execution, **{field: other}))
                reason = 'evaluation-execution-current' if field == 'purpose' else 'evaluation-execution-binding'
                self.expect(self.evaluate(replace(self.evaluation, execution=changed)), reason)

    def test_new_observation_and_sources_cannot_cover_an_unlisted_execution(self):
        execution = self.evaluation.execution
        substitute = seal_projection(replace(
            execution, reference=ref(execution.reference.owner, 'other-observation'),
            execution=ref(execution.execution.owner, 'other-run'),
        ))
        sources = observations(self.declaration, substitute.reference, 'deployment-evaluation')
        self.expect(self.evaluate(replace(self.evaluation, execution=substitute, sources=sources)),
                    'evaluation-execution-binding')

    def test_exact_source_coverage_currentness_and_phase(self):
        q_sources = self.qualification.sources
        self.expect(self.qualify(replace(self.qualification, sources=q_sources[1:])),
                    'qualification-source-coverage')
        bad = seal_observation(replace(q_sources[0], status='revoked'))
        self.expect(self.qualify(replace(self.qualification, sources=(bad, *q_sources[1:]))),
                    'qualification-source-current')
        sources = self.evaluation.sources
        bad = seal_observation(replace(sources[0], phase='deployment-qualification'))
        self.expect(self.evaluate(replace(self.evaluation, sources=(bad, *sources[1:]))),
                    'evaluation-source-binding')

    def test_reused_observation_identity_conflicts_across_phases(self):
        sources = self.evaluation.sources
        bad = seal_observation(replace(sources[0], reference=self.qualification.sources[0].reference))
        self.expect(self.evaluate(replace(self.evaluation, sources=(bad, *sources[1:]))),
                    'deployment-source-observation-conflict')

    def test_same_environment_label_after_replacement_cannot_keep_prior_qualification(self):
        successor = seal(replace(self.declaration, reference=replace(self.declaration.reference, revision='2')))
        self.apply(Change('replace', 'replace', self.scope, self.head, successor, self.actor, 18))
        self.expect(self.qualify(), 'deployment-environment-local-current')
        self.expect(self.evaluate(), 'deployment-environment-local-current')

    def test_current_environment_must_have_existed_at_evaluation_execution(self):
        early = seal_projection(replace(self.evaluation.execution, observed_at=9))
        altered = replace(self.evaluation, execution=early,
                          sources=observations(self.declaration, early.reference, 'deployment-evaluation'))
        self.expect(self.evaluate(altered), 'evaluation-environment-local-current')
