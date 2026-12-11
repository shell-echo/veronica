"""Compose local policy currentness and a selected fixture verification request."""

from dataclasses import dataclass
import sqlite3

from .model import Evidence, Ref, Result, _evidence, _policy, _ref, _token, _window, compare
from .policy_store import BP03_POLICY_OWNER, PolicyStore, _valid_checkpoint


ACTION = 'verify-artifact-proof'
HANDLING_OWNER = 'Data Handling Authority'


@dataclass(frozen=True)
class ReadRequest:
    reference: Ref
    reader: Ref
    lineage: Ref
    action: str
    purpose: str
    representation: str
    destination: str
    environment: Ref
    evidence: Evidence
    verification: Ref
    checkpoint: str


@dataclass(frozen=True)
class HandlingObservation:
    reference: Ref
    request: ReadRequest
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class AuthorizationObservation:
    reference: Ref
    request: ReadRequest
    handling: Ref
    policy: Ref
    observed_at: int
    expires_at: int
    outcome: str


def _request(request, *, action=ACTION):
    return (type(request) is ReadRequest and all(_ref(ref) for ref in (
            request.reference, request.reader, request.lineage, request.environment, request.verification))
            and type(request.action) is str and request.action == action
            and all(_token(value) for value in (request.purpose, request.representation, request.destination))
            and _evidence(request.evidence) and _valid_checkpoint(request.checkpoint))


def _current_observation(observation, request, owner, now, action):
    return (_ref(observation.reference) and observation.reference.owner == owner
            and _request(observation.request, action=action) and observation.request == request
            and _window(observation.observed_at, observation.expires_at)
            and observation.observed_at == now and type(observation.outcome) is str
            and observation.outcome == 'allowed')


def _read_policy(store, expected, request, now):
    try:
        return store.read_current(expected_policy=expected, expected_checkpoint=request.checkpoint, now=now)
    except (LookupError, OSError, ValueError, sqlite3.Error):
        return None


def _access_problem(request, expected_handling, handling, expected_authorization, authorization, *, policy, now, action):
    if (type(expected_handling) is not HandlingObservation or type(handling) is not HandlingObservation
            or not _current_observation(expected_handling, request, HANDLING_OWNER, now, action)
            or not _current_observation(handling, request, HANDLING_OWNER, now, action) or handling != expected_handling):
        return 'verification-read-handling'
    if (type(expected_authorization) is not AuthorizationObservation or type(authorization) is not AuthorizationObservation
            or not _current_observation(expected_authorization, request, BP03_POLICY_OWNER, now, action)
            or not _current_observation(authorization, request, BP03_POLICY_OWNER, now, action)
            or not _ref(authorization.handling) or not _ref(authorization.policy)
            or not _ref(expected_authorization.handling) or not _ref(expected_authorization.policy)
            or authorization.handling != handling.reference or authorization.policy != policy
            or authorization != expected_authorization):
        return 'verification-read-authorization'
    return None


def verify_current(store, expected_policy, expected_evidence, observed_evidence, cut, tag, *,
                   request, expected_handling, handling, expected_authorization, authorization, now, verify):
    """Verify a selected artifact and re-read the policy before using that result."""
    if (type(store) is not PolicyStore or not _policy(expected_policy) or not _evidence(expected_evidence)
            or not _request(request)
            or type(now) is not int or request.evidence != expected_evidence
            or request.verification != expected_policy.verification):
        return Result('unresolved', 'verification-read-selection')
    problem = _access_problem(request, expected_handling, handling, expected_authorization, authorization,
                              policy=expected_policy.bp03_policy, now=now, action=ACTION)
    if problem is not None:
        return Result('unresolved', problem)

    observed_policy = _read_policy(store, expected_policy, request, now)
    if observed_policy is None:
        return Result('unresolved', 'verification-local-current-policy')
    if not callable(verify):
        return Result('unresolved', 'evidence-proof-unavailable')

    def verify_bound(method, key, verification, message, proof):
        return verify(request, handling.reference, authorization.reference, method, key, verification, message, proof)

    result = compare(expected_policy, observed_policy, expected_evidence, observed_evidence, cut, tag,
                     now=now, verify=verify_bound)
    if result.state != 'revalidated':
        return result
    if _read_policy(store, expected_policy, request, now) is None:
        return Result('unresolved', 'verification-local-policy-changed')
    return Result('revalidated', 'evidence-verification-local-fixture-only')
