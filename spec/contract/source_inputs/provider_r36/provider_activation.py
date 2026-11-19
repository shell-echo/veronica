"""Finite ProviderActivationDecision content; no runtime activation authority."""
from dataclasses import dataclass
import re

OUTCOMES = {'active', 'draining', 'inactive', 'denied', 'unresolved'}
INPUT_KINDS = {'bp03', 'capacity', 'lease', 'fencing'}
REQUIRED_ACTIVE_INPUTS = INPUT_KINDS


@dataclass(frozen=True)
class Decision:
    activation_ref: str
    decision_issuer: str
    configuration_ref: str
    binding_ref: str
    instance_ref: str
    resource_ref: str
    admission_ref: str
    scope: tuple
    purpose: str
    expected_current: str
    outcome: str
    current_inputs: tuple
    decision_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    revalidated: bool = False
    unresolved: bool = True
    activation_authorized: bool = False
    dispatchable: bool = False
    final_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _scope(value):
    return type(value) is tuple and len(value) == 2 and all(_text(item) for item in value)


def _inputs(value):
    if type(value) is not tuple:
        return False
    return all(
        type(item) is tuple and len(item) == 2 and _text(item[0]) and item[0] in INPUT_KINDS and _text(item[1])
        for item in value
    )


def _valid(decision):
    if not isinstance(decision, Decision):
        return False
    if decision.decision_issuer != 'Provider Lifecycle Authority':
        return False
    if not all(_text(getattr(decision, field)) for field in (
        'activation_ref', 'configuration_ref', 'binding_ref', 'instance_ref',
        'resource_ref', 'admission_ref', 'purpose', 'expected_current',
    )):
        return False
    if not _scope(decision.scope) or type(decision.outcome) is not str or decision.outcome not in OUTCOMES:
        return False
    if not _inputs(decision.current_inputs):
        return False
    if type(decision.decision_digest) is not str or re.fullmatch(r'sha256:[0-9a-f]{64}', decision.decision_digest) is None:
        return False
    return len({kind for kind, _ in decision.current_inputs}) == len(decision.current_inputs)


def validate(expected, actual):
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-activation-decision')
    if expected != actual:
        return Result('unresolved', 'activation-decision-drift')
    if expected.outcome == 'active':
        names = {kind for kind, _ in expected.current_inputs}
        if names != REQUIRED_ACTIVE_INPUTS:
            return Result('unresolved', 'missing-current-input')
        if any(status != 'current' for _, status in expected.current_inputs):
            return Result('blocked', 'current-input-not-current')
    return Result('revalidated', 'activation-decision-only', revalidated=True)
