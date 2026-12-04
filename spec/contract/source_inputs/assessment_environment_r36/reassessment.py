"""Compare selected readiness dependencies against one locally current deployment."""

from dataclasses import dataclass

from evidence_trust_r36.model import Ref, Result, _ref

from .current_use import _read_local
from .deployment import EVALUATION_OWNER, _current, _deployment_binding, _matches, compare_deployment_evaluation
from .gate_evidence_use import DEFINITION_OWNER
from .restricted_test import _observation_identity


APPLICABILITY_OWNER = 'BP05 Gate Applicability Authority'


@dataclass(frozen=True)
class SelectedDefinitions:
    evaluation: Ref
    evaluation_issuer: Ref
    evaluation_rules: Ref
    readiness: Ref
    readiness_issuer: Ref
    readiness_rules: Ref


@dataclass(frozen=True)
class Applicability:
    reference: Ref
    definition: Ref
    subject: Ref
    environment: Ref
    rules: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class EvaluationDecision:
    reference: Ref
    profile: Ref
    subject: Ref
    execution: Ref
    environment: Ref
    formal_activation: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class EvaluationResult:
    reference: Ref
    definition: Ref
    issuer: Ref
    subject: Ref
    environment: Ref
    formal_activation: Ref
    applicability: Ref
    qualification: Ref
    decision: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class ReadinessResult:
    reference: Ref
    definition: Ref
    issuer: Ref
    deployment: Ref
    environment: Ref
    formal_activation: Ref
    applicability: Ref
    qualification: Ref
    evaluation: Ref
    decision: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class ReadinessInputs:
    applicability: Applicability
    evaluation_applicability: Applicability
    decision: EvaluationDecision
    evaluation: EvaluationResult
    readiness: ReadinessResult


def compare_readiness_environment(store, selected, observed, *, definitions, selected_qualification, qualification,
                                  selected_evaluation, evaluation, now):
    """Check existing owner projections, including local currentness of the original environment."""
    checked = compare_deployment_evaluation(
        store, selected_evaluation, evaluation, selected_qualification=selected_qualification,
        qualification=qualification, now=now,
    )
    if checked.state != 'revalidated':
        return checked
    if (type(definitions) is not SelectedDefinitions
            or not all(_ref(reference) for reference in (
                definitions.evaluation, definitions.evaluation_issuer, definitions.evaluation_rules, definitions.readiness,
                definitions.readiness_issuer, definitions.readiness_rules))
            or definitions.evaluation.owner != DEFINITION_OWNER or definitions.readiness.owner != DEFINITION_OWNER):
        return Result('unresolved', 'readiness-definition-selection')
    gate_versions = qualification.result.gate_definition, definitions.evaluation, definitions.readiness
    if len({_observation_identity(reference) for reference in gate_versions}) != len(gate_versions):
        return Result('unresolved', 'readiness-definition-selection')
    if type(selected) is not ReadinessInputs or type(observed) is not ReadinessInputs:
        return Result('unresolved', 'readiness-inputs')

    applicability, evaluation_applicability, decision, result, readiness = (
        observed.applicability, observed.evaluation_applicability, observed.decision, observed.evaluation, observed.readiness,
    )
    if not _matches(selected.applicability, applicability, Applicability, owner=APPLICABILITY_OWNER):
        return Result('unresolved', 'readiness-applicability-selection')
    if not _matches(selected.evaluation_applicability, evaluation_applicability, Applicability,
                    owner=APPLICABILITY_OWNER):
        return Result('unresolved', 'readiness-evaluation-applicability-selection')
    if not _matches(selected.decision, decision, EvaluationDecision, owner=EVALUATION_OWNER):
        return Result('unresolved', 'readiness-evaluation-decision-selection')
    if not _matches(selected.evaluation, result, EvaluationResult, owner=definitions.evaluation_issuer.owner):
        return Result('unresolved', 'readiness-evaluation-result-selection')
    if not _matches(selected.readiness, readiness, ReadinessResult, owner=definitions.readiness_issuer.owner):
        return Result('unresolved', 'readiness-result-selection')

    for versions in ((applicability.reference, evaluation_applicability.reference),
                     (qualification.result.reference, result.reference, readiness.reference)):
        if len({_observation_identity(reference) for reference in versions}) != len(versions):
            return Result('unresolved', 'readiness-version-conflict')

    deployment = qualification.deployment
    environment, activation = deployment.environment, deployment.formal_activation
    if (applicability.definition, applicability.subject, applicability.environment, applicability.rules) != (
            definitions.readiness, deployment.reference, environment, definitions.readiness_rules):
        return Result('unresolved', 'readiness-applicability-binding')
    if ((evaluation_applicability.definition, evaluation_applicability.subject,
         evaluation_applicability.environment, evaluation_applicability.rules) != (
            definitions.evaluation, evaluation.subject.reference, environment, definitions.evaluation_rules)):
        return Result('unresolved', 'readiness-evaluation-applicability-binding')
    if (decision.profile, decision.subject, decision.execution, decision.environment, decision.formal_activation) != (
            evaluation.profile.reference, evaluation.subject.reference, evaluation.execution.reference,
            environment, activation):
        return Result('unresolved', 'readiness-evaluation-decision-binding')
    if ((result.definition, result.issuer, result.subject, result.environment, result.formal_activation) != (
            definitions.evaluation, definitions.evaluation_issuer, evaluation.subject.reference,
            environment, activation) or (result.applicability, result.qualification, result.decision) != (
                evaluation_applicability.reference, qualification.result.reference, decision.reference)):
        return Result('unresolved', 'readiness-evaluation-result-binding')
    if (_deployment_binding(readiness) != (deployment.reference, environment, activation)
            or (readiness.definition, readiness.issuer, readiness.applicability) != (
                definitions.readiness, definitions.readiness_issuer, applicability.reference)
            or (readiness.qualification, readiness.evaluation, readiness.decision) != (
                qualification.result.reference, result.reference, decision.reference)):
        return Result('unresolved', 'readiness-result-binding')

    stages = ((applicability, 'required'), (evaluation_applicability, 'required'),
              (decision, 'satisfied'), (result, 'passed'), (readiness, 'passed'))
    if any(record.outcome != outcome or not _current(record, now) for record, outcome in stages):
        return Result('unresolved', 'readiness-stage-current')
    if (not evaluation.execution.observed_at <= decision.observed_at <= result.observed_at <= readiness.observed_at
            or qualification.result.observed_at > result.observed_at
            or evaluation_applicability.observed_at > result.observed_at
            or applicability.observed_at > readiness.observed_at):
        return Result('unresolved', 'readiness-stage-order')
    applicability_tick = min(applicability.observed_at, evaluation_applicability.observed_at)
    if not _read_local(store, qualification.declaration, qualification.checkpoint, now=now,
                       required_since=applicability_tick):
        return Result('unresolved', 'readiness-environment-local-current')
    return Result('revalidated', 'readiness-environment-fixture-only')
