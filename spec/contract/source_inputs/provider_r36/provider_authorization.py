"""Finite BP03 operation-authorization consumption; no BP04 effect."""
from dataclasses import dataclass
import re

OUTCOMES = {'authorized', 'denied', 'unresolved'}
INPUT_KINDS = {
    'dispatchability', 'activation', 'configuration', 'binding', 'bp03',
    'operation_policy',
}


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
    fields = (
        'operation_authorization_ref', 'port_profile_ref', 'scope_ref', 'operation_ref',
        'binding_ref', 'configuration_ref', 'activation_ref', 'dispatchability_ref',
    )
    if not all(_text(getattr(decision, field)) for field in fields):
        return False
    if type(decision.outcome) is not str or decision.outcome not in OUTCOMES:
        return False
    if not _inputs(decision.current_inputs):
        return False
    return type(decision.decision_digest) is str and re.fullmatch(
        r'sha256:[0-9a-f]{64}', decision.decision_digest
    ) is not None


def validate(expected, actual):
    """Revalidate an exact OAD relation without issuing permission or doing work."""
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-operation-authorization-decision')
    if expected != actual:
        return Result('unresolved', 'operation-authorization-decision-drift')
    names = {kind for kind, _ in expected.current_inputs}
    if len(names) != len(expected.current_inputs):
        return Result('unresolved', 'duplicate-current-input')
    if expected.outcome == 'authorized':
        if names != INPUT_KINDS:
            return Result('unresolved', 'missing-current-input')
        if any(status != 'current' for _, status in expected.current_inputs):
            return Result('unresolved', 'current-input-not-current')
    return Result('revalidated', 'authorization-consumption-checkpoint-only', revalidated=True)
