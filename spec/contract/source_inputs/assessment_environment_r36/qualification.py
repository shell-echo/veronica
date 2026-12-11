"""Compare the admitted environments and Witness inputs of one qualification pair."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.model import Ref, Result, _ref, _token

from .current_use import compare_local_execution
from .declaration import (
    CLAIM_TYPES, CONTRACT_OWNER, DescriptionClaim, EnvironmentRevision, IdentityClaim,
    OperationalOwnerClaim, ValidityClaim,
)
from .lifecycle import revision_scope
from .restricted_test import (
    Admission, AdmissionEnvironmentInputs, AdmissionObservation, AuthorizationObservation,
    DeclaredSourceObservation, EnvironmentObservation, Execution, _digest, _observation_identity,
    _valid_observation, _valid_tick,
)

RESTRICTED_TEST_PURPOSE = 'restricted-test'


@dataclass(frozen=True)
class Requirements:
    profile: Ref
    contract: Ref
    witness: Ref
    observer: Ref
    implementations: tuple[Ref, Ref]
    common_claims: tuple[str, ...]
    required_cases: tuple[str, ...]


@dataclass(frozen=True)
class Coverage:
    case: str
    outcome: str


@dataclass(frozen=True)
class WitnessObservation:
    reference: Ref
    observer: Ref
    requirements: str
    implementation: Ref
    admission: Ref
    execution: Ref
    environment: Ref
    checkpoint: str
    engine: Ref
    state_authority: Ref
    failure_evidence: Ref
    coverage: tuple[Coverage, ...]
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class ImplementationTest:
    implementation: Ref
    admission: Admission
    execution: Execution
    declaration: EnvironmentRevision
    admission_environment: AdmissionEnvironmentInputs
    current_admission: AdmissionObservation
    current_environment: EnvironmentObservation
    authorization: AuthorizationObservation
    current_sources: tuple[DeclaredSourceObservation, ...]
    witness: WitnessObservation


def requirements_digest(requirements):
    return _digest({'format': 'r36-qualification-environment-requirements-fixture-v1',
                    'requirements': asdict(requirements)})


def witness_digest(observation):
    content = asdict(observation)
    del content['reference']['digest']
    return _digest({'format': 'r36-qualification-environment-observation-fixture-v1', 'observation': content})


def _identity(reference):
    return reference.owner, reference.identity


def _names(values, limit):
    return (type(values) is tuple and 0 < len(values) <= limit
            and all(_token(value) for value in values) and values == tuple(sorted(set(values))))


def _valid_requirements(value):
    return (type(value) is Requirements
            and all(_ref(ref) for ref in (value.profile, value.contract, value.witness, value.observer))
            and value.contract.owner == CONTRACT_OWNER
            and type(value.implementations) is tuple and len(value.implementations) == 2
            and all(_ref(ref) for ref in value.implementations)
            and len({_identity(ref) for ref in value.implementations}) == 2
            and _names(value.common_claims, len(CLAIM_TYPES))
            and all(name in CLAIM_TYPES for name in value.common_claims)
            and _names(value.required_cases, 64))


def _witness_problem(observation, run, requirements, now):
    if (type(observation) is not WitnessObservation
            or not all(_ref(ref) for ref in (observation.reference, observation.observer, observation.implementation,
                                             observation.admission, observation.execution, observation.environment,
                                             observation.engine, observation.state_authority, observation.failure_evidence))
            or observation.observer != requirements.observer or observation.reference.owner != requirements.observer.owner
            or type(observation.requirements) is not str or observation.requirements != requirements_digest(requirements)
            or not _valid_observation(observation.observed_at, observation.expires_at, now)):
        return 'qualification-witness-input'
    if (type(observation.checkpoint) is not str
            or (observation.implementation, observation.admission, observation.execution,
                observation.environment, observation.checkpoint) != (
                    run.implementation, run.admission.reference, run.execution.reference,
                    run.declaration.reference, run.current_environment.checkpoint)):
        return 'qualification-witness-binding'
    coverage = observation.coverage
    if (type(coverage) is not tuple or len(coverage) != len(requirements.required_cases)
            or not all(type(row) is Coverage and _token(row.case) and type(row.outcome) is str
                       and row.outcome in ('satisfied', 'failed', 'unresolved') for row in coverage)
            or tuple(row.case for row in coverage) != requirements.required_cases):
        return 'qualification-witness-coverage'
    if observation.reference.digest != witness_digest(observation):
        return 'qualification-witness-digest'
    if any(row.outcome != 'satisfied' for row in coverage):
        return 'qualification-witness-outcome'
    return None


def _common_value(claim):
    if type(claim) is IdentityClaim:
        return claim.identities
    if type(claim) is DescriptionClaim:
        return claim.description
    if type(claim) is OperationalOwnerClaim:
        return claim.authority, claim.identity
    if type(claim) is ValidityClaim:
        return claim.not_before, claim.not_after
    return claim.references


def environment_differences(left, right):
    """Name every changed declaration field, including claim support and source cuts."""
    fields = ('reference', 'purpose', 'tenant', 'principal', 'lineage', 'source_cuts')
    changed = [field for field in fields if getattr(left, field) != getattr(right, field)]
    changed.extend(a.name for a, b in zip(left.claims, right.claims) if a != b)
    return tuple(sorted(changed))


def _pair_problem(selected, observed, stores, requirements, now):
    for implementation, expected, actual, store in zip(requirements.implementations, selected, observed, stores):
        if (type(expected) is not ImplementationTest or type(actual) is not ImplementationTest
                or not _ref(expected.implementation) or not _ref(actual.implementation)
                or expected.implementation != implementation or actual.implementation != implementation
                or type(expected.declaration) is not EnvironmentRevision or type(actual.declaration) is not EnvironmentRevision
                or expected.declaration != actual.declaration):
            return 'qualification-implementation-selection'
        result = compare_local_execution(
            store, expected.execution, actual.execution, expected.admission, actual.admission,
            expected.current_admission, actual.current_admission, expected.current_environment, actual.current_environment,
            expected.authorization, actual.authorization, now=now, declaration=actual.declaration,
            selected_source=expected.current_sources, source=actual.current_sources,
            admission_environment=actual.admission_environment,
        )
        if result.state != 'revalidated':
            return result.reason
        if actual.admission.purpose != RESTRICTED_TEST_PURPOSE:
            return 'qualification-test-purpose'
        if (actual.admission.profile != requirements.profile or actual.admission.package != requirements.contract
                or actual.admission_environment != expected.admission_environment):
            return 'qualification-profile-binding'
        for observation in (expected.witness, actual.witness):
            problem = _witness_problem(observation, actual, requirements, now)
            if problem is not None:
                return problem
        if expected.witness != actual.witness:
            return 'qualification-witness-selection'
    return None


def _observation_references(run):
    yield run.current_admission.reference
    yield run.admission_environment.environment.reference
    yield run.authorization.authorization
    yield run.witness.reference
    yield from (item.reference for item in run.admission_environment.source)
    yield from (item.reference for item in run.current_sources)


def compare_qualification(requirements, *, selected, observed, stores, differences, now):
    """Check an independently selected fixture pair without issuing a qualification result."""
    if not _valid_tick(now) or not _valid_requirements(requirements):
        return Result('unresolved', 'qualification-requirements')
    if any(type(pair) is not tuple or len(pair) != 2 for pair in (selected, observed, stores)):
        return Result('unresolved', 'qualification-pair')
    problem = _pair_problem(selected, observed, stores, requirements, now)
    if problem is not None:
        return Result('unresolved', problem)
    left, right = observed
    for a, b in ((left.admission.reference, right.admission.reference), (left.execution.reference, right.execution.reference),
                 (left.witness.reference, right.witness.reference), (left.witness.engine, right.witness.engine),
                 (left.witness.state_authority, right.witness.state_authority),
                 (left.witness.failure_evidence, right.witness.failure_evidence)):
        if _identity(a) == _identity(b):
            return Result('unresolved', 'qualification-shared-authority')
    observations = [_observation_identity(ref) for run in observed for ref in _observation_references(run)]
    if len(set(observations)) != len(observations):
        return Result('unresolved', 'qualification-observation-conflict')
    if (_observation_identity(left.declaration.reference) == _observation_identity(right.declaration.reference)
            and left.declaration != right.declaration):
        return Result('unresolved', 'qualification-environment-conflict')
    if (revision_scope(left.declaration) == revision_scope(right.declaration)
            and (left.declaration, left.current_environment.checkpoint) != (
                right.declaration, right.current_environment.checkpoint)):
        return Result('unresolved', 'qualification-environment-conflict')
    if (type(differences) is not tuple or not all(_token(name) for name in differences)
            or differences != environment_differences(left.declaration, right.declaration)):
        return Result('unresolved', 'qualification-differences')
    common = set(requirements.common_claims)
    for a, b in zip(left.declaration.claims, right.declaration.claims):
        if a.name in common and _common_value(a.value) != _common_value(b.value):
            return Result('unresolved', 'qualification-common-condition')
    return Result('revalidated', 'qualification-environment-fixture-only')
