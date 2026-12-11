"""Compare the independently selected allocation at OAD and approval-use boundaries."""

from __future__ import annotations

from dataclasses import dataclass, field
import re

AUTHORIZATION = 'BP03 Authorization Authority'
APPROVAL = 'Approval/Control Authority'
KEY_DOMAIN = 'Operation Authorization'
GOVERNANCE = 'allocation-assignment'
GRANT = 'ApprovalGrant'
RESERVATION = 'ApprovalUseReservation'
OAD = 'OperationAuthorizationDecision'


@dataclass(frozen=True)
class Identity:
    space: str
    namespace_owner: str
    local_identity: str


@dataclass(frozen=True)
class Ref:
    kind: str
    issuer: str
    identity: Identity
    revision: str
    digest: str


@dataclass(frozen=True)
class Boundary:
    business_application: Identity
    client_application: Identity
    tenant: Identity
    principal: Identity
    operation: Ref


@dataclass(frozen=True)
class AuthorityKey:
    domain: str
    authority: Identity
    allocation: Identity


@dataclass(frozen=True)
class Assignment:
    authority: str
    boundary: Boundary
    key: AuthorityKey
    governance: Ref
    disposition: str


@dataclass(frozen=True)
class GrantBinding:
    grant: Ref
    key: AuthorityKey


@dataclass(frozen=True)
class ReservationBinding:
    reservation: Ref
    grant: Ref
    key: AuthorityKey
    boundary: Boundary
    disposition: str


@dataclass(frozen=True)
class OADBinding:
    oad: Ref
    boundary: Boundary
    key: AuthorityKey
    grant: Ref | None
    reservation: Ref | None


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    key: AuthorityKey | None = None
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)
    authorized: bool = field(default=False, init=False)


def _text(value):
    return (type(value) is str and bool(value) and value.strip() == value
            and '*' not in value and all(not char.isspace() or char == ' ' for char in value)
            and '\0' not in value)


def _identity(value):
    return type(value) is Identity and all(_text(part) for part in (
        value.space, value.namespace_owner, value.local_identity,
    ))


def _ref(value, issuer=None, kind=None):
    return (type(value) is Ref and _identity(value.identity) and _text(value.issuer)
            and _text(value.kind) and (kind is None or value.kind == kind)
            and (issuer is None or value.issuer == issuer)
            and value.identity.namespace_owner == value.issuer
            and _text(value.revision) and type(value.digest) is str
            and re.fullmatch(r'sha256:[a-f0-9]{64}', value.digest) is not None)


def _boundary(value):
    return type(value) is Boundary and _ref(value.operation) and all(
        _identity(part) for part in (value.business_application, value.client_application,
                                      value.tenant, value.principal)
    )


def _key(value):
    return (type(value) is AuthorityKey and type(value.domain) is str
            and value.domain == KEY_DOMAIN and _identity(value.authority)
            and _identity(value.allocation)
            and value.authority.namespace_owner == AUTHORIZATION
            and value.allocation.namespace_owner == AUTHORIZATION)


def _assignment(value):
    return (type(value) is Assignment and type(value.authority) is str and value.authority == AUTHORIZATION
            and _boundary(value.boundary) and _key(value.key)
            and _ref(value.governance, AUTHORIZATION, GOVERNANCE)
            and _text(value.disposition))


def select_assignment(boundary, expected, observed):
    """Consume one exact independently selected governance assignment for this boundary."""
    if not _boundary(boundary) or not _assignment(expected) or type(observed) is not tuple:
        return Result('unresolved', 'typed-governance-input')
    if not observed:
        return Result('unresolved', 'missing-assignment')
    if len(observed) != 1:
        return Result('unresolved', 'ambiguous-assignment')
    (current,) = observed
    if not _assignment(current):
        return Result('unresolved', 'typed-governance-input')
    if expected.disposition != 'current' or current.disposition != 'current':
        return Result('unresolved', 'assignment-not-current')
    if expected.boundary != boundary or current.boundary != boundary:
        return Result('blocked', 'assignment-boundary-mismatch')
    if current != expected:
        return Result('blocked', 'assignment-selection-drift')
    return Result('revalidated', 'allocation-only', current.key)


def _grant(expected, observed, key):
    for grant in (expected, observed):
        if type(grant) is not GrantBinding or not _ref(grant.grant, APPROVAL, GRANT) or not _key(grant.key):
            return Result('unresolved', 'required-grant-allocation-binding')
    if expected != observed:
        return Result('blocked', 'grant-selection-drift')
    if observed.key != key:
        return Result('blocked', 'grant-allocation-mismatch')
    return Result('revalidated', 'grant-allocation-only', key)


def _reservation(value):
    return (type(value) is ReservationBinding and _ref(value.reservation, AUTHORIZATION, RESERVATION)
            and _ref(value.grant, APPROVAL, GRANT) and _key(value.key)
            and _boundary(value.boundary) and _text(value.disposition))


def bind_reservation(boundary, assignment_expected, assignment_observed, grant_expected, grant_observed,
                     reservation):
    """Validate allocation and references for one proposed reservation."""
    assignment = select_assignment(boundary, assignment_expected, assignment_observed)
    if assignment.key is None:
        return assignment
    grant = _grant(grant_expected, grant_observed, assignment.key)
    if grant.key is None:
        return grant
    if not _reservation(reservation) or reservation.disposition != 'reserved':
        return Result('unresolved', 'typed-reservation-binding')
    if reservation.boundary != boundary:
        return Result('blocked', 'reservation-boundary-mismatch')
    if reservation.key != grant.key or reservation.grant != grant_observed.grant:
        return Result('blocked', 'reservation-allocation-or-grant-mismatch')
    return Result('revalidated', 'reservation-allocation-only', grant.key)


def bind_oad(boundary, assignment_expected, assignment_observed, oad, *, expected_finite, observed_finite,
             grant_expected=None, grant_observed=None, reservation_expected=None, reservation_observed=None):
    """Validate an OAD's own allocation against the selected approval branch and references."""
    assignment = select_assignment(boundary, assignment_expected, assignment_observed)
    if assignment.key is None:
        return assignment
    if type(expected_finite) is not bool or type(observed_finite) is not bool:
        return Result('unresolved', 'required-finite-approval-selection')
    if expected_finite is not observed_finite:
        return Result('blocked', 'finite-approval-selection-drift')
    if type(oad) is not OADBinding or not _ref(oad.oad, AUTHORIZATION, OAD) or not _boundary(oad.boundary) or not _key(oad.key):
        return Result('unresolved', 'typed-oad-binding')
    if oad.boundary != boundary or oad.key != assignment.key:
        return Result('blocked', 'oad-allocation-or-boundary-mismatch')
    if not observed_finite:
        if any(item is not None for item in (grant_expected, grant_observed, reservation_expected,
                                             reservation_observed, oad.grant, oad.reservation)):
            return Result('blocked', 'unexpected-finite-approval-binding')
        return Result('revalidated', 'oad-allocation-only', assignment.key)

    grant = _grant(grant_expected, grant_observed, assignment.key)
    if grant.key is None:
        return grant
    if not _reservation(reservation_expected) or not _reservation(reservation_observed):
        return Result('unresolved', 'required-reservation-binding')
    if reservation_expected != reservation_observed:
        return Result('blocked', 'reservation-selection-drift')
    if reservation_observed.disposition != 'reserved':
        return Result('blocked', 'reservation-not-reserved')
    if reservation_observed.boundary != boundary:
        return Result('blocked', 'reservation-boundary-mismatch')
    if reservation_observed.key != grant.key or reservation_observed.grant != grant_observed.grant:
        return Result('blocked', 'reservation-allocation-or-grant-mismatch')
    if not _ref(oad.grant, APPROVAL, GRANT) or not _ref(oad.reservation, AUTHORIZATION, RESERVATION):
        return Result('unresolved', 'required-oad-approval-inputs')
    if oad.grant != grant_observed.grant or oad.reservation != reservation_observed.reservation:
        return Result('blocked', 'oad-approval-reference-mismatch')
    return Result('revalidated', 'finite-oad-allocation-only', assignment.key)
