"""Compare one restricted-test admission, environment and execution fixture."""

from dataclasses import asdict, dataclass, replace
import hashlib
import json
from typing import Optional

from evidence_trust_r36.model import Ref, Result, _ref, _token, _window


ADMISSION_OWNER = 'BP02 Test Admission Authority'
ENVIRONMENT_OWNER = 'BP05 Assessment Environment Authority'
AUTHORIZATION_OWNER = 'BP03 Authorization Authority'
CONTRACT_OWNER = 'Contract revision authority'
PROFILE = 'r36-restricted-test-environment-fixture-v1'
STATUSES = ('admitted', 'denied', 'unresolved')
TICK_LIMIT = 2**63


@dataclass(frozen=True)
class Admission:
    reference: Ref
    package: Ref
    environment: Ref
    profile: Ref
    fixture: Ref
    purpose: str
    scope: str
    status: str
    observed_at: int
    expires_at: int
    environment_observations: Optional[tuple[Ref, Ref]] = None


@dataclass(frozen=True)
class Execution:
    reference: Ref
    admission: Ref
    package: Ref
    environment: Ref
    profile: Ref
    fixture: Ref
    purpose: str
    scope: str
    actor: Ref
    authorization: Ref
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class AdmissionObservation:
    reference: Ref
    admission: Ref
    environment: Ref
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class EnvironmentObservation:
    revision: Ref
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class EnvironmentDeclaration:
    revision: Ref
    package: Ref
    package_cut: Ref
    purpose: str
    scope: str


@dataclass(frozen=True)
class EnvironmentSourceObservation:
    reference: Ref
    environment: Ref
    execution: Ref
    package: Ref
    package_cut: Ref
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class AdmissionEnvironmentObservation:
    reference: Ref
    admission: Ref
    environment: Ref
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class AdmissionSourceObservation:
    reference: Ref
    admission: Ref
    environment: Ref
    package: Ref
    package_cut: Ref
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class AdmissionEnvironmentInputs:
    selected_environment: AdmissionEnvironmentObservation
    environment: AdmissionEnvironmentObservation
    selected_source: AdmissionSourceObservation
    source: AdmissionSourceObservation


@dataclass(frozen=True)
class AuthorizationObservation:
    authorization: Ref
    execution: Ref
    environment: Ref
    actor: Ref
    status: str
    observed_at: int
    expires_at: int


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


def _digest(document):
    return 'sha256:' + hashlib.sha256(_canonical(document)).hexdigest()


def _record_digest(value, kind, ref_field='reference', *, omit=()):
    content = asdict(value)
    del content[ref_field]['digest']
    for field in omit:
        del content[field]
    return _digest({'profile': PROFILE + '-' + kind, 'content': content})


def admission_digest(value):
    omit = ('environment_observations',) if value.environment_observations is None else ()
    return _record_digest(value, 'admission', omit=omit)


def admission_subject_ref(value):
    """Bind the admission subject before selecting its two observation references."""
    digest = _record_digest(value, 'admission-environment-subject', omit=('environment_observations',))
    return replace(value.reference, digest=digest)


def execution_digest(value):
    return _record_digest(value, 'execution')


def environment_digest(value):
    return _record_digest(value, 'declaration', ref_field='revision')


def source_observation_digest(value):
    return _record_digest(value, 'source-observation')


def admission_environment_digest(value):
    return _record_digest(value, 'admission-environment-observation')


def admission_source_digest(value):
    return _record_digest(value, 'admission-source-observation')


def _owned_ref(value, owner):
    return _ref(value) and value.owner == owner


def _valid_window(observed_at, expires_at):
    return _window(observed_at, expires_at) and expires_at < TICK_LIMIT


def _valid_observation(observed_at, expires_at, now):
    return _valid_window(observed_at, expires_at) and observed_at == now


def _valid_tick(now):
    return type(now) is int and 0 <= now < TICK_LIMIT


def _valid_admission(value):
    if type(value) is not Admission:
        return False
    observations = value.environment_observations
    return (_owned_ref(value.reference, ADMISSION_OWNER)
            and all(_ref(ref) for ref in (value.package, value.environment, value.profile, value.fixture))
            and (observations is None or (
                type(observations) is tuple and len(observations) == 2
                and _owned_ref(observations[0], ENVIRONMENT_OWNER)
                and _owned_ref(observations[1], CONTRACT_OWNER)))
            and all(_token(text) for text in (value.purpose, value.scope))
            and type(value.status) is str and value.status in STATUSES
            and _valid_window(value.observed_at, value.expires_at)
            and value.reference.digest == admission_digest(value))


def _valid_execution(value):
    return (type(value) is Execution and _ref(value.reference)
            and all(_ref(ref) for ref in (value.admission, value.package, value.environment, value.profile,
                                          value.fixture, value.actor))
            and _owned_ref(value.authorization, AUTHORIZATION_OWNER)
            and all(_token(text) for text in (value.purpose, value.scope, value.status))
            and value.status in ('prepared', 'failed', 'unresolved')
            and _valid_window(value.observed_at, value.expires_at)
            and value.reference.digest == execution_digest(value))


def _valid_admission_observation(value, now):
    return (type(value) is AdmissionObservation and _owned_ref(value.reference, ADMISSION_OWNER)
            and _ref(value.admission) and _ref(value.environment)
            and type(value.status) is str and value.status in STATUSES
            and _valid_observation(value.observed_at, value.expires_at, now))


def _valid_environment_observation(value, now):
    return (type(value) is EnvironmentObservation and _owned_ref(value.revision, ENVIRONMENT_OWNER)
            and type(value.status) is str and value.status in ('authorized-current', 'revoked', 'unresolved')
            and _valid_observation(value.observed_at, value.expires_at, now))


def _valid_declaration(value):
    return (type(value) is EnvironmentDeclaration and _owned_ref(value.revision, ENVIRONMENT_OWNER)
            and _owned_ref(value.package, CONTRACT_OWNER) and _owned_ref(value.package_cut, CONTRACT_OWNER)
            and value.package != value.package_cut and _token(value.purpose) and _token(value.scope)
            and value.revision.digest == environment_digest(value))


def _matches_declaration(declaration, consumer):
    return (_valid_declaration(declaration)
            and (declaration.revision, declaration.package, declaration.purpose, declaration.scope) == (
                consumer.environment, consumer.package, consumer.purpose, consumer.scope))


def _valid_source_fields(value, now):
    return (_owned_ref(value.reference, CONTRACT_OWNER)
            and all(_ref(ref) for ref in (value.environment, value.package, value.package_cut))
            and value.reference not in (value.package, value.package_cut)
            and type(value.status) is str and value.status in ('authorized-current', 'revoked', 'missing', 'unresolved')
            and _valid_observation(value.observed_at, value.expires_at, now))


def _valid_source_observation(value, now):
    return (type(value) is EnvironmentSourceObservation and _valid_source_fields(value, now)
            and _ref(value.execution)
            and value.reference.digest == source_observation_digest(value))


def _valid_admission_environment(value, now):
    return (type(value) is AdmissionEnvironmentObservation and _owned_ref(value.reference, ENVIRONMENT_OWNER)
            and _owned_ref(value.environment, ENVIRONMENT_OWNER) and value.reference != value.environment
            and _owned_ref(value.admission, ADMISSION_OWNER)
            and type(value.status) is str and value.status in ('authorized-current', 'revoked', 'unresolved')
            and _valid_observation(value.observed_at, value.expires_at, now)
            and value.reference.digest == admission_environment_digest(value))


def _valid_admission_source(value, now):
    return (type(value) is AdmissionSourceObservation and _valid_source_fields(value, now)
            and _owned_ref(value.admission, ADMISSION_OWNER)
            and value.reference.digest == admission_source_digest(value))


def _admission_environment_problem(admission, declaration, inputs, now):
    if admission.observed_at != now or admission.status != 'admitted':
        return 'admission-environment-phase'
    if not _matches_declaration(declaration, admission):
        return 'admission-environment-declaration'
    if type(inputs) is not AdmissionEnvironmentInputs:
        return 'admission-environment-inputs'
    environment = inputs.environment
    if (not _valid_admission_environment(inputs.selected_environment, now)
            or not _valid_admission_environment(environment, now)
            or inputs.selected_environment != environment):
        return 'admission-environment-selection'
    subject = admission_subject_ref(admission)
    if (environment.admission, environment.environment) != (subject, declaration.revision):
        return 'admission-environment-binding'
    if environment.status != 'authorized-current':
        return 'admission-environment-current'
    source = inputs.source
    if (not _valid_admission_source(inputs.selected_source, now) or not _valid_admission_source(source, now)
            or inputs.selected_source != source):
        return 'admission-environment-source-selection'
    if (source.admission, source.environment, source.package, source.package_cut) != (
            subject, declaration.revision, declaration.package, declaration.package_cut):
        return 'admission-environment-source-binding'
    if source.status != 'authorized-current':
        return 'admission-environment-source-current'
    if admission.environment_observations != (environment.reference, source.reference):
        return 'admission-environment-observation-references'
    return None


def compare_admission_environment(selected, admission, *, declaration, inputs, now):
    """Compare the selected BP02 candidate's environment inputs at issuance."""
    if not _valid_tick(now):
        return Result('unresolved', 'admission-environment-tick')
    if not _valid_admission(selected) or not _valid_admission(admission) or selected != admission:
        return Result('unresolved', 'admission-environment-candidate')
    problem = _admission_environment_problem(admission, declaration, inputs, now)
    if problem is not None:
        return Result('unresolved', problem)
    return Result('revalidated', 'admission-environment-fixture-only')


def _valid_authorization_observation(value, now):
    return (type(value) is AuthorizationObservation and _owned_ref(value.authorization, AUTHORIZATION_OWNER)
            and all(_ref(ref) for ref in (value.execution, value.environment, value.actor))
            and type(value.status) is str and value.status in ('authorized-current', 'denied', 'unresolved')
            and _valid_observation(value.observed_at, value.expires_at, now))


def compare_restricted_test(selected, execution, selected_admission, admission,
                            selected_admission_observation, admission_observation,
                            selected_environment, environment,
                            selected_authorization, authorization, *, now,
                            declaration=None, selected_source=None, source=None, admission_environment=None):
    """Compare a fixture execution at its current admission and environment cut."""
    if not _valid_tick(now):
        return Result('unresolved', 'restricted-test-tick')
    if not _valid_execution(selected) or not _valid_execution(execution) or selected != execution:
        return Result('unresolved', 'restricted-test-execution-selection')
    if not _valid_admission(selected_admission) or not _valid_admission(admission) or selected_admission != admission:
        return Result('unresolved', 'restricted-test-admission-selection')
    if (not _valid_admission_observation(selected_admission_observation, now)
            or not _valid_admission_observation(admission_observation, now)
            or selected_admission_observation != admission_observation):
        return Result('unresolved', 'restricted-test-admission-observation-selection')
    if (not _valid_environment_observation(selected_environment, now)
            or not _valid_environment_observation(environment, now)
            or selected_environment != environment):
        return Result('unresolved', 'restricted-test-environment-selection')
    if (not _valid_authorization_observation(selected_authorization, now)
            or not _valid_authorization_observation(authorization, now)
            or selected_authorization != authorization):
        return Result('unresolved', 'restricted-test-authorization-selection')
    if (selected_admission.reference, selected_admission.environment, selected_admission.package,
        selected_admission.profile, selected_admission.fixture, selected_admission.purpose,
        selected_admission.scope) != (
            execution.admission, execution.environment, execution.package, execution.profile,
            execution.fixture, execution.purpose, execution.scope):
        return Result('unresolved', 'restricted-test-binding')
    if selected_environment.revision != execution.environment:
        return Result('unresolved', 'restricted-test-environment-revision')
    if selected_admission.status != 'admitted' or selected_admission_observation.status != 'admitted':
        return Result('unresolved', 'restricted-test-admission-outcome')
    if execution.status != 'prepared':
        return Result('unresolved', 'restricted-test-execution-state')
    if selected_environment.status != 'authorized-current':
        return Result('unresolved', 'restricted-test-environment-current')
    if selected_authorization.status != 'authorized-current':
        return Result('unresolved', 'restricted-test-authorization-outcome')
    if (selected_admission_observation.reference == selected_admission.reference
            or selected_admission_observation.admission != selected_admission.reference
            or selected_admission_observation.environment != selected_environment.revision
            or selected_authorization.execution != execution.reference
            or selected_authorization.authorization != execution.authorization
            or selected_authorization.environment != execution.environment
            or selected_authorization.actor != execution.actor):
        return Result('unresolved', 'restricted-test-observation-binding')
    if not selected_admission.observed_at <= now < selected_admission.expires_at or execution.observed_at != now:
        return Result('unresolved', 'restricted-test-validity')
    if not _matches_declaration(declaration, execution):
        return Result('unresolved', 'restricted-test-environment-declaration')
    if (not _valid_source_observation(selected_source, now) or not _valid_source_observation(source, now)
            or selected_source != source):
        return Result('unresolved', 'restricted-test-environment-source-selection')
    if (source.environment, source.execution, source.package, source.package_cut) != (
            declaration.revision, execution.reference, declaration.package, declaration.package_cut):
        return Result('unresolved', 'restricted-test-environment-source-binding')
    if source.status != 'authorized-current':
        return Result('unresolved', 'restricted-test-environment-source-current')
    problem = _admission_environment_problem(admission, declaration, admission_environment, admission.observed_at)
    if problem is not None:
        return Result('unresolved', problem)
    return Result('revalidated', 'restricted-test-environment-fixture-only')
