"""Finite r36 Credential grant/use relation without secret material or a resolver."""
from dataclasses import dataclass
import re


LINEAGE = ('business_application', 'client_application', 'tenant', 'principal')
AUTHORIZATION_AUTHORITY = 'BP03 Authorization Authority'
CREDENTIAL_AUTHORITY = 'BP03 Credential Authority'
APPROVAL_AUTHORITY = 'BP03 Approval/Control Authority'
RECONCILIATION_AUTHORITY = 'BP04 Reliability Authority'
RELEASE_AUTHORITY = 'Protected Credential Resolver'
DEFAULT_ALLOCATION = 'credential-authority-allocation/1'
CURRENT = {'current'}
STALE = {'stale', 'revoked', 'rotated', 'superseded', 'expired', 'unknown', 'unavailable', 'conflicting'}
DECISIONS = {'granted', 'denied', 'unresolved'}
AUTHORIZATION = {'authorized'}
APPROVAL = {'not-required', 'granted'}
RELEASE = {'consumed', 'released', 'unknown'}


@dataclass(frozen=True)
class Request:
    decision_ref: str
    decision_revision: str
    decision_outcome: str
    grant_identity_ref: str
    authority_allocation_ref: str
    authority_allocation_status: str
    actor_ref: str
    scope: tuple
    lineage: tuple
    work_order_ref: str
    agent_run_ref: str
    operation_ref: str
    port_ref: str
    profile_ref: str
    provider_ref: str
    binding_ref: str
    credential_revision_ref: str
    credential_revision_identity: str
    credential_revision_version: str
    credential_revision_integrity: str
    credential_ref: str
    credential_authority: str
    purpose: str
    resource: str
    action: str
    protocol: str
    direction: str
    authorization_ref: str
    authorization_authority: str
    authorization_status: str
    authorization_current: str
    approval_ref: object
    approval_authority: object
    approval_status: str
    approval_current: str
    credential_status: str
    revocation_status: str
    validity_status: str
    valid_from: int
    expires_at: int
    max_uses: int
    idempotency: str
    payload_digest: str
    expected_current: str


@dataclass(frozen=True)
class Reservation:
    reservation_ref: str
    grant_ref: str
    operation_ref: str
    purpose: str
    idempotency: str
    remaining_use: int
    expected_current: str
    payload_digest: str
    status: str = 'reserved'


@dataclass(frozen=True)
class ReleaseObservation:
    reservation_ref: str
    authority: str
    observer_ref: str
    observation_revision: str
    grant_ref: str
    operation_ref: str
    purpose: str
    expected_current: str
    outcome: str
    payload_digest: str


@dataclass(frozen=True)
class Reconciliation:
    reservation_ref: str
    authority: str
    authority_ref: str
    reconciliation_revision: str
    outcome: str
    payload_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    unresolved: bool = True
    usable: bool = False
    synthetic_grant: bool = False
    reservation_created: bool = False
    grant_ref: object = None
    reservation_ref: object = None
    use_outcome: object = None
    material_released: bool = False
    attempt_created: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _scope(value):
    return type(value) is tuple and len(value) == 2 and all(_text(item) for item in value)


def _lineage(value):
    return (
        type(value) is tuple
        and len(value) == len(LINEAGE)
        and all(type(item) is tuple and len(item) == 2 and _text(item[0]) and _text(item[1]) for item in value)
        and tuple(item[0] for item in value) == LINEAGE
    )


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None


def _valid_request(value):
    if not isinstance(value, Request):
        return False
    fields = (
        'decision_ref', 'decision_revision', 'grant_identity_ref', 'authority_allocation_ref',
        'authority_allocation_status', 'actor_ref', 'work_order_ref', 'agent_run_ref',
        'operation_ref', 'port_ref', 'profile_ref', 'provider_ref', 'binding_ref',
        'credential_revision_ref', 'credential_revision_identity', 'credential_revision_version',
        'credential_ref', 'credential_authority', 'purpose', 'resource', 'action', 'protocol', 'direction',
        'authorization_ref', 'authorization_authority', 'authorization_status',
        'authorization_current', 'approval_status', 'approval_current', 'credential_status',
        'revocation_status', 'validity_status', 'idempotency', 'expected_current',
    )
    if any(not _text(getattr(value, field)) for field in fields):
        return False
    return (
        value.decision_outcome in DECISIONS
        and value.authorization_status in {'authorized', 'denied', 'unresolved'}
        and value.approval_status in {'not-required', 'granted', 'denied', 'unresolved'}
        and value.authorization_current in CURRENT | STALE
        and value.authority_allocation_status in CURRENT | STALE
        and value.approval_current in CURRENT | STALE
        and value.credential_status in CURRENT | STALE
        and value.revocation_status in CURRENT | STALE
        and value.validity_status in CURRENT | STALE
        and _digest(value.credential_revision_integrity)
        and (value.approval_status == 'not-required') == (value.approval_ref is None)
        and (value.approval_status == 'not-required') == (value.approval_authority is None)
        and (value.approval_status != 'not-required' and _text(value.approval_ref) or value.approval_ref is None)
        and (value.approval_status != 'not-required' and value.approval_authority == APPROVAL_AUTHORITY or value.approval_authority is None)
        and _scope(value.scope)
        and _lineage(value.lineage)
        and type(value.valid_from) is int
        and type(value.expires_at) is int
        and value.valid_from < value.expires_at
        and type(value.max_uses) is int
        and value.max_uses == 1
        and _digest(value.payload_digest)
    )


def _status(value):
    for field, label in (
        ('authorization_current', 'authorization-not-current'),
        ('authority_allocation_status', 'authority-allocation-not-current'),
        ('approval_current', 'approval-not-current'),
        ('credential_status', 'credential-not-current'),
        ('revocation_status', 'credential-revoked-or-unknown'),
        ('validity_status', 'credential-validity-not-current'),
    ):
        status = getattr(value, field)
        if status in STALE:
            return label
    if value.authorization_status != 'authorized':
        return 'authorization-not-authorized'
    if value.approval_status not in APPROVAL:
        return 'approval-not-granted'
    return None


def _valid_reservation(value):
    return (
        isinstance(value, Reservation)
        and all(_text(getattr(value, field)) for field in
                ('reservation_ref', 'grant_ref', 'operation_ref', 'purpose', 'idempotency', 'expected_current'))
        and type(value.remaining_use) is int
        and value.remaining_use == 1
        and _digest(value.payload_digest)
        and value.status == 'reserved'
    )


def _valid_release(value):
    return (
        isinstance(value, ReleaseObservation)
        and value.authority == RELEASE_AUTHORITY
        and all(_text(getattr(value, field)) for field in
                ('reservation_ref', 'authority', 'observer_ref', 'observation_revision', 'grant_ref',
                 'operation_ref', 'purpose', 'expected_current'))
        and value.outcome in RELEASE
        and _digest(value.payload_digest)
    )


def _valid_reconciliation(value):
    return (
        isinstance(value, Reconciliation)
        and value.authority == RECONCILIATION_AUTHORITY
        and all(_text(getattr(value, field)) for field in
                ('reservation_ref', 'authority', 'authority_ref', 'reconciliation_revision'))
        and value.outcome in RELEASE
        and _digest(value.payload_digest)
    )


class Registry:
    """Serial finite relation; no secret bytes, resolver, network or persistence."""

    def __init__(self, allocation_ref=DEFAULT_ALLOCATION, allocation_claims=None, grant_refs=None):
        if not _text(allocation_ref):
            raise ValueError('malformed-authority-allocation')
        self._allocation_ref = allocation_ref
        self._grants = {}
        self._reservations = {}
        self._reservation_inputs = {}
        self._idem = {}
        self._payloads = {}
        self._grant_allocations = allocation_claims
        self._grant_refs = grant_refs

    def _claim(self, stage, identity, digest, payload):
        key = (stage, identity)
        previous = self._idem.get(key)
        if previous is not None and (previous != digest or self._payloads[key] != payload):
            return False, 'idempotency-payload-conflict'
        self._idem[key] = digest
        self._payloads[key] = payload
        return True, None

    def decide(self, request):
        if not _valid_request(request):
            return Result('unresolved', 'malformed-credential-request')
        if request.authority_allocation_ref != self._allocation_ref:
            return Result('blocked', 'authority-allocation-mismatch')
        if self._grant_allocations is None or self._grant_refs is None:
            return Result('unresolved', 'unknown-authority-allocation-state')
        if type(self._grant_allocations) is not dict or type(self._grant_refs) is not dict:
            return Result('unresolved', 'malformed-authority-allocation-state')
        claimed, reason = self._claim('decision', request.idempotency, request.payload_digest, request)
        if not claimed:
            return Result('blocked', reason)
        status = _status(request)
        if status is not None:
            return Result('blocked', status)
        if request.authorization_authority != AUTHORIZATION_AUTHORITY:
            return Result('unresolved', 'authorization-authority-mismatch')
        if request.credential_authority != CREDENTIAL_AUTHORITY:
            return Result('unresolved', 'credential-authority-mismatch')
        assigned = self._grant_allocations.get(request.grant_identity_ref)
        if assigned is not None and assigned != request.authority_allocation_ref:
            return Result('blocked', 'grant-allocation-conflict')
        if request.decision_outcome != 'granted':
            return Result(request.decision_outcome, 'decision-not-granted')
        grant_ref = 'grant/' + request.idempotency
        existing_ref = self._grant_refs.get(request.grant_identity_ref)
        if existing_ref is not None and existing_ref != grant_ref:
            return Result('blocked', 'grant-identity-conflict')
        if grant_ref in self._grants:
            return Result('revalidated', 'decision-replay', synthetic_grant=True, grant_ref=grant_ref)
        if assigned is not None or existing_ref is not None:
            return Result('unresolved', 'unknown-grant-history')
        self._grant_allocations[request.grant_identity_ref] = request.authority_allocation_ref
        self._grant_refs[request.grant_identity_ref] = grant_ref
        self._grants[grant_ref] = (request, 'active', 1)
        return Result('revalidated', 'synthetic-grant-checkpoint', synthetic_grant=True, grant_ref=grant_ref)

    def reserve(self, grant_ref, reservation):
        if not _text(grant_ref) or not _valid_reservation(reservation):
            return Result('unresolved', 'malformed-reservation')
        if reservation.grant_ref != grant_ref:
            return Result('blocked', 'reservation-grant-drift')
        previous_input = self._reservation_inputs.get(reservation.reservation_ref)
        if previous_input is not None:
            if previous_input != reservation:
                if previous_input.idempotency == reservation.idempotency:
                    return Result('blocked', 'idempotency-payload-conflict')
                return Result('blocked', 'reservation-identity-conflict')
            current = self._reservations[reservation.reservation_ref]
            if current.status == 'unknown':
                return Result('blocked', 'unknown-release-quarantined', reservation_ref=reservation.reservation_ref)
            if current.status == 'consumed':
                return Result('blocked', 'reservation-already-consumed', reservation_ref=reservation.reservation_ref)
            if current.status == 'released':
                return Result('blocked', 'reservation-already-released', reservation_ref=reservation.reservation_ref)
            return Result('revalidated', 'reservation-replay', reservation_created=True,
                          reservation_ref=reservation.reservation_ref)
        claimed, reason = self._claim('reservation', reservation.idempotency, reservation.payload_digest, reservation)
        if not claimed:
            return Result('blocked', reason)
        grant = self._grants.get(grant_ref)
        if grant is None:
            return Result('blocked', 'unknown-grant')
        request, status, remaining = grant
        if reservation.operation_ref != request.operation_ref or reservation.purpose != request.purpose:
            return Result('blocked', 'reservation-context-drift')
        if reservation.expected_current != request.expected_current:
            return Result('blocked', 'reservation-expected-current-drift')
        if any(
            existing.grant_ref == grant_ref and existing.status in {'reserved', 'unknown', 'consumed'}
            for existing in self._reservations.values()
        ):
            return Result('blocked', 'grant-exhausted-or-not-current')
        if status != 'active' or remaining != 1:
            return Result('blocked', 'grant-exhausted-or-not-current')
        self._reservation_inputs[reservation.reservation_ref] = reservation
        self._reservations[reservation.reservation_ref] = reservation
        return Result('revalidated', 'reservation-checkpoint', reservation_created=True,
                      reservation_ref=reservation.reservation_ref)

    def resolve(self, observation):
        if not _valid_release(observation):
            return Result('unresolved', 'malformed-release-observation')
        reservation = self._reservations.get(observation.reservation_ref)
        if reservation is None:
            return Result('blocked', 'unknown-reservation')
        grant = self._grants.get(reservation.grant_ref)
        if grant is None:
            return Result('blocked', 'unknown-grant')
        request, _, _ = grant
        if (
            observation.grant_ref,
            observation.operation_ref,
            observation.purpose,
            observation.expected_current,
        ) != (
            reservation.grant_ref,
            request.operation_ref,
            request.purpose,
            request.expected_current,
        ):
            return Result('blocked', 'release-context-drift', reservation_ref=reservation.reservation_ref)
        claimed, reason = self._claim('release', observation.reservation_ref, observation.payload_digest, observation)
        if not claimed:
            return Result('blocked', reason)
        if reservation.status == 'unknown':
            return Result('blocked', 'unknown-release-quarantined', reservation_ref=reservation.reservation_ref)
        if reservation.status in {'consumed', 'released'}:
            return Result('revalidated', 'release-replay', reservation_ref=reservation.reservation_ref,
                          use_outcome=reservation.status)
        if observation.outcome == 'unknown':
            self._reservations[observation.reservation_ref] = Reservation(**{**reservation.__dict__, 'status': 'unknown'})
            return Result('blocked', 'release-unknown-quarantined', reservation_ref=reservation.reservation_ref,
                          use_outcome='unknown')
        if observation.outcome == 'consumed':
            self._consume(reservation)
            return Result('revalidated', 'release-consumed-one-use', reservation_ref=reservation.reservation_ref,
                          use_outcome='consumed')
        self._reservations[observation.reservation_ref] = Reservation(**{**reservation.__dict__, 'status': 'released'})
        return Result('revalidated', 'release-failed-before-material', reservation_ref=reservation.reservation_ref,
                      use_outcome='released')

    def reconcile(self, reconciliation):
        if not _valid_reconciliation(reconciliation):
            return Result('unresolved', 'malformed-reconciliation')
        reservation = self._reservations.get(reconciliation.reservation_ref)
        if reservation is None:
            return Result('blocked', 'unknown-reservation')
        if reservation.status != 'unknown':
            return Result('blocked', 'reconciliation-not-required')
        claimed, reason = self._claim('reconciliation', reconciliation.reservation_ref,
                                      reconciliation.payload_digest, reconciliation)
        if not claimed:
            return Result('blocked', reason)
        if reconciliation.outcome == 'unknown':
            return Result('blocked', 'reconciliation-still-unknown', reservation_ref=reservation.reservation_ref,
                          use_outcome='unknown')
        if reconciliation.outcome == 'consumed':
            self._consume(reservation)
            return Result('revalidated', 'reconciled-consumed', reservation_ref=reservation.reservation_ref,
                          use_outcome='consumed')
        self._reservations[reservation.reservation_ref] = Reservation(**{**reservation.__dict__, 'status': 'released'})
        return Result('revalidated', 'reconciled-released', reservation_ref=reservation.reservation_ref,
                      use_outcome='released')

    def _consume(self, reservation):
        self._reservations[reservation.reservation_ref] = Reservation(**{**reservation.__dict__, 'status': 'consumed'})
        request, _, _ = self._grants[reservation.grant_ref]
        self._grants[reservation.grant_ref] = (request, 'consumed', 0)
