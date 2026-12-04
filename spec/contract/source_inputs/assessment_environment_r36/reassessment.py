"""Compare selected readiness dependencies against one locally current deployment."""

from dataclasses import dataclass

from evidence_trust_r36.model import Ref, Result, _ref

from .current_use import _read_local
from .deployment import EVALUATION_OWNER, _current, _deployment_binding, _matches, compare_deployment_evaluation
from .gate_evidence_use import DEFINITION_OWNER


APPLICABILITY_OWNER = 'BP05 Gate Applicability Authority'


@dataclass(frozen=True)
class SelectedDefinitions:
    evaluation: Ref
    evaluation_issuer: Ref
    readiness: Ref
    readiness_issuer: Ref
    readiness_rules: Ref


@dataclass(frozen=True)
class Applicability:
    reference: Ref
    definition: Ref
    deployment: Ref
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
                definitions.evaluation, definitions.evaluation_issuer, definitions.readiness,
                definitions.readiness_issuer, definitions.readiness_rules))
            or definitions.evaluation.owner != DEFINITION_OWNER or definitions.readiness.owner != DEFINITION_OWNER
            or definitions.evaluation == definitions.readiness):
        return Result('unresolved', 'readiness-definition-selection')
    if type(selected) is not ReadinessInputs or type(observed) is not ReadinessInputs:
        return Result('unresolved', 'readiness-inputs')

    applicability, decision, result, readiness = (
        observed.applicability, observed.decision, observed.evaluation, observed.readiness,
    )
    if not _matches(selected.applicability, applicability, Applicability, owner=APPLICABILITY_OWNER):
        return Result('unresolved', 'readiness-applicability-selection')
    if not _matches(selected.decision, decision, EvaluationDecision, owner=EVALUATION_OWNER):
        return Result('unresolved', 'readiness-evaluation-decision-selection')
    if not _matches(selected.evaluation, result, EvaluationResult, owner=definitions.evaluation_issuer.owner):
        return Result('unresolved', 'readiness-evaluation-result-selection')
    if not _matches(selected.readiness, readiness, ReadinessResult, owner=definitions.readiness_issuer.owner):
        return Result('unresolved', 'readiness-result-selection')

    deployment = qualification.deployment
    environment, activation = deployment.environment, deployment.formal_activation
    if (applicability.definition, applicability.deployment, applicability.environment, applicability.rules) != (
            definitions.readiness, deployment.reference, environment, definitions.readiness_rules):
        return Result('unresolved', 'readiness-applicability-binding')
    if (decision.profile, decision.subject, decision.execution, decision.environment, decision.formal_activation) != (
            evaluation.profile.reference, evaluation.subject.reference, evaluation.execution.reference,
            environment, activation):
        return Result('unresolved', 'readiness-evaluation-decision-binding')
    if ((result.definition, result.issuer, result.subject, result.environment, result.formal_activation) != (
            definitions.evaluation, definitions.evaluation_issuer, evaluation.subject.reference,
            environment, activation) or (result.qualification, result.decision) != (
                qualification.result.reference, decision.reference)):
        return Result('unresolved', 'readiness-evaluation-result-binding')
    if (_deployment_binding(readiness) != (deployment.reference, environment, activation)
            or (readiness.definition, readiness.issuer, readiness.applicability) != (
                definitions.readiness, definitions.readiness_issuer, applicability.reference)
            or (readiness.qualification, readiness.evaluation, readiness.decision) != (
                qualification.result.reference, result.reference, decision.reference)):
        return Result('unresolved', 'readiness-result-binding')

    stages = ((applicability, 'required'), (decision, 'satisfied'), (result, 'passed'), (readiness, 'passed'))
    if any(record.outcome != outcome or not _current(record, now) for record, outcome in stages):
        return Result('unresolved', 'readiness-stage-current')
    if (not evaluation.execution.observed_at <= decision.observed_at <= result.observed_at <= readiness.observed_at
            or qualification.result.observed_at > result.observed_at
            or applicability.observed_at > readiness.observed_at):
        return Result('unresolved', 'readiness-stage-order')
    if not _read_local(store, qualification.declaration, qualification.checkpoint, now=now,
                       required_since=applicability.observed_at):
        return Result('unresolved', 'readiness-environment-local-current')
    return Result('revalidated', 'readiness-environment-fixture-only')
