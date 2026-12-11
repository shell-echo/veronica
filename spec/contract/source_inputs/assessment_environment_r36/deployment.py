"""Compare the environment bindings of one synthetic deployment and evaluation."""

from dataclasses import asdict, dataclass, fields

from evidence_trust_r36.model import Ref, Result, _ref

from .current_use import _read_local
from .declaration import (
    SOURCE_OWNERS, EnvironmentRevision, SourceReference, compare_declarations,
)
from .restricted_test import (
    DeclaredSourceObservation, _declared_sources_problem, _digest, _observation_identity,
    _valid_window,
)

EVALUATION_OWNER = 'BP05 Evaluation Authority'
DEPLOYMENT_PURPOSE = 'deployment'


@dataclass(frozen=True)
class Deployment:
    reference: Ref
    environment: Ref
    formal_activation: Ref


@dataclass(frozen=True)
class QualificationEvidence:
    reference: Ref
    gate_definition: Ref
    deployment: Ref
    environment: Ref
    formal_activation: Ref
    purpose: str


@dataclass(frozen=True)
class QualificationResult:
    reference: Ref
    gate_definition: Ref
    gate_kind: str
    deployment: Ref
    environment: Ref
    formal_activation: Ref
    evidence: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class EvaluationProfile:
    reference: Ref
    deployment: Ref
    environment: Ref
    formal_activation: Ref


@dataclass(frozen=True)
class EvaluationSubject:
    reference: Ref
    deployment: Ref
    environment: Ref
    formal_activation: Ref
    profile: Ref
    covered_execution: Ref


@dataclass(frozen=True)
class EvaluationExecution:
    reference: Ref
    deployment: Ref
    environment: Ref
    formal_activation: Ref
    profile: Ref
    subject: Ref
    execution: Ref
    purpose: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class QualificationInputs:
    deployment: Deployment
    declaration: EnvironmentRevision
    checkpoint: str
    result: QualificationResult
    evidence: QualificationEvidence
    sources: tuple[DeclaredSourceObservation, ...]


@dataclass(frozen=True)
class EvaluationInputs:
    profile: EvaluationProfile
    subject: EvaluationSubject
    execution: EvaluationExecution
    sources: tuple[DeclaredSourceObservation, ...]


def projection_digest(value):
    content = asdict(value)
    del content['reference']['digest']
    return _digest({'encoding': 'r36-deployment-environment-fixture-v1',
                    'kind': type(value).__name__, 'content': content})


def _matches(selected, observed, kind, *, owner=None):
    for record in (selected, observed):
        if type(record) is not kind:
            return False
        for field in fields(kind):
            value = getattr(record, field.name)
            if type(value) is not field.type:
                return False
            if field.type is Ref and not _ref(value):
                return False
        if owner is not None and record.reference.owner != owner:
            return False
        if record.reference.digest != projection_digest(record):
            return False
    return selected == observed


def _deployment_binding(value):
    return value.deployment, value.environment, value.formal_activation


def _current(value, now):
    return _valid_window(value.observed_at, value.expires_at) and value.observed_at <= now < value.expires_at


def _deployment_environment_problem(deployment, declaration):
    if declaration.purpose != DEPLOYMENT_PURPOSE or deployment.environment != declaration.reference:
        return 'deployment-environment'
    activation = deployment.formal_activation
    activation_source = SourceReference('FormalProviderActivationSetRevision', activation.owner,
                                        activation.identity, activation.revision, activation.digest)
    activation_claim = next(claim.value for claim in declaration.claims if claim.name == 'activation')
    if activation_claim.references != (activation_source,):
        return 'deployment-activation'
    return None


def _qualification_problem(store, selected, observed, now):
    if type(selected) is not QualificationInputs or type(observed) is not QualificationInputs:
        return 'qualification-inputs'
    if not _matches(selected.deployment, observed.deployment, Deployment,
                    owner=SOURCE_OWNERS['DeploymentRevision']):
        return 'deployment-selection'
    declared = compare_declarations(selected.declaration, observed.declaration, now=now)
    if declared.state != 'revalidated':
        return declared.reason
    deployment, declaration = observed.deployment, observed.declaration
    problem = _deployment_environment_problem(deployment, declaration)
    if problem is not None:
        return problem

    result, evidence = observed.result, observed.evidence
    if not _matches(selected.result, result, QualificationResult):
        return 'qualification-result-selection'
    if not _matches(selected.evidence, evidence, QualificationEvidence):
        return 'qualification-evidence-selection'
    binding = deployment.reference, deployment.environment, deployment.formal_activation
    if (result.gate_kind != 'DeploymentQualificationGate'
            or _deployment_binding(result) != binding or _deployment_binding(evidence) != binding
            or result.evidence != evidence.reference or result.gate_definition != evidence.gate_definition):
        return 'qualification-binding'
    if evidence.purpose != DEPLOYMENT_PURPOSE:
        return 'qualification-evidence-purpose'
    if result.outcome != 'passed' or not _current(result, now):
        return 'qualification-result-current'
    problem = _declared_sources_problem(selected.sources, observed.sources, declaration, result.reference,
                                        'deployment-qualification', now)
    if problem is not None:
        return 'qualification-' + problem
    if (type(observed.checkpoint) is not str or type(selected.checkpoint) is not str
            or selected.checkpoint != observed.checkpoint
            or not _read_local(store, declaration, observed.checkpoint, now=now, required_since=result.observed_at)):
        return 'deployment-environment-local-current'
    return None


def compare_deployment_qualification(store, selected, observed, *, now):
    """Check an existing fixture result against its own selected deployment inputs."""
    problem = _qualification_problem(store, selected, observed, now)
    if problem is not None:
        return Result('unresolved', problem)
    return Result('revalidated', 'deployment-qualification-fixture-only')


def compare_deployment_evaluation(store, selected, observed, *,
                                  selected_qualification, qualification, now):
    """Compare a fixture execution and independently revalidate its qualification input."""
    problem = _qualification_problem(store, selected_qualification, qualification, now)
    if problem is not None:
        return Result('unresolved', problem)
    if type(selected) is not EvaluationInputs or type(observed) is not EvaluationInputs:
        return Result('unresolved', 'evaluation-inputs')
    profile, subject, execution = observed.profile, observed.subject, observed.execution
    if not _matches(selected.profile, profile, EvaluationProfile, owner=EVALUATION_OWNER):
        return Result('unresolved', 'evaluation-profile-selection')
    if not _matches(selected.subject, subject, EvaluationSubject, owner=EVALUATION_OWNER):
        return Result('unresolved', 'evaluation-subject-selection')
    if not _matches(selected.execution, execution, EvaluationExecution):
        return Result('unresolved', 'evaluation-execution-selection')
    deployment = qualification.deployment
    binding = deployment.reference, deployment.environment, deployment.formal_activation
    if any(_deployment_binding(record) != binding for record in (profile, subject, execution)):
        return Result('unresolved', 'evaluation-deployment-binding')
    if ((subject.profile, execution.profile, execution.subject, execution.execution) !=
            (profile.reference, profile.reference, subject.reference, subject.covered_execution)):
        return Result('unresolved', 'evaluation-execution-binding')
    if execution.purpose != DEPLOYMENT_PURPOSE or not _current(execution, now):
        return Result('unresolved', 'evaluation-execution-current')
    declaration = qualification.declaration
    problem = _declared_sources_problem(selected.sources, observed.sources, declaration, execution.reference,
                                        'deployment-evaluation', now)
    if problem is not None:
        return Result('unresolved', 'evaluation-' + problem)
    qualification_sources = {_observation_identity(source.reference) for source in qualification.sources}
    if any(_observation_identity(source.reference) in qualification_sources for source in observed.sources):
        return Result('unresolved', 'deployment-source-observation-conflict')
    if not _read_local(store, declaration, qualification.checkpoint, now=now, required_since=execution.observed_at):
        return Result('unresolved', 'evaluation-environment-local-current')
    return Result('revalidated', 'deployment-evaluation-fixture-only')
