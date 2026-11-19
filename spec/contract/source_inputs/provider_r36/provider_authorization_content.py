"""Finite OAD content binding; no issuance, Credential, or BP04 effect."""
from dataclasses import dataclass
import re

OUTCOMES = {'authorized', 'denied', 'unresolved'}
INPUT_KINDS = {
    'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
    'operation_policy',
}
LINEAGE_KINDS = ('business_application', 'client_application', 'tenant', 'principal')


@dataclass(frozen=True)
class Decision:
    decision_issuer: str
    operation_authorization_ref: str
    port_profile_ref: str
    scope_ref: str
    operation_ref: str
    binding_ref: str
    configuration_ref: str
    activation_ref: str
    dispatchability_ref: str
    actor_ref: str
    lineage_refs: tuple
    purpose_ref: str
    time_boundary_ref: str
    use_boundary_ref: str
    idempotency_ref: str
    source_cut_ref: str
    expected_current_ref: str
    outcome: str
    current_inputs: tuple
    decision_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    revalidated: bool = False
    authorized: bool = False
    attempt_created: bool = False
    credential_issued: bool = False
    effect_permitted: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _lineage(value):
    return (
        type(value) is tuple and len(value) == len(LINEAGE_KINDS)
        and all(type(item) is tuple and len(item) == 2 for item in value)
        and tuple(item[0] for item in value) == LINEAGE_KINDS
        and all(_text(item[0]) and _text(item[1]) for item in value)
    )


def _inputs(value):
    if type(value) is not tuple:
        return False
    return all(
        type(item) is tuple and len(item) == 2 and _text(item[0]) and item[0] in INPUT_KINDS
        and _text(item[1]) for item in value
    )


def _valid(decision):
    if not isinstance(decision, Decision):
        return False
    if decision.decision_issuer != 'BP03 Authorization Authority':
        return False
    refs = (
        'operation_authorization_ref', 'port_profile_ref', 'scope_ref', 'operation_ref',
        'binding_ref', 'configuration_ref', 'activation_ref', 'dispatchability_ref',
        'actor_ref', 'purpose_ref', 'time_boundary_ref', 'use_boundary_ref',
        'idempotency_ref', 'source_cut_ref', 'expected_current_ref',
    )
    if not all(_text(getattr(decision, field)) for field in refs):
        return False
    if not _lineage(decision.lineage_refs) or not _inputs(decision.current_inputs):
        return False
    if type(decision.outcome) is not str or decision.outcome not in OUTCOMES:
        return False
    return type(decision.decision_digest) is str and re.fullmatch(
        r'sha256:[0-9a-f]{64}', decision.decision_digest
    ) is not None


def validate(expected, actual):
    """Check complete OAD content equality without issuing or consuming permission."""
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-operation-authorization-content')
    if expected != actual:
        return Result('unresolved', 'operation-authorization-content-drift')
    names = {kind for kind, _ in expected.current_inputs}
    if len(names) != len(expected.current_inputs):
        return Result('unresolved', 'duplicate-current-input')
    if expected.outcome == 'authorized':
        if names != INPUT_KINDS:
            return Result('unresolved', 'missing-current-input')
        if any(status != 'current' for _, status in expected.current_inputs):
            return Result('unresolved', 'current-input-not-current')
    return Result('revalidated', 'authorization-content-checkpoint-only', revalidated=True)
