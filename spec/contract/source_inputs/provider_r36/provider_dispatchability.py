"""Finite BP02 Dispatchability checkpoint; no attempt or final authorization."""
from dataclasses import dataclass
import re

OUTCOMES = {'dispatchable', 'denied', 'unresolved'}
INPUT_KINDS = {
    'activation', 'resolution', 'bp03', 'budget', 'capacity', 'lease', 'fencing',
    'side_effect_policy',
}


@dataclass(frozen=True)
class Decision:
    decision_issuer: str
    dispatchability_ref: str
    port_profile_ref: str
    scope_ref: str
    operation_ref: str
    activation_ref: str
    resolution_ref: str
    outcome: str
    current_inputs: tuple
    decision_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    revalidated: bool = False
    unresolved: bool = True
    dispatchable: bool = False
    attempt_created: bool = False
    final_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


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
    if decision.decision_issuer != 'Capability Governance Authority':
        return False
    if not all(_text(getattr(decision, field)) for field in (
        'dispatchability_ref', 'port_profile_ref', 'scope_ref', 'operation_ref',
        'activation_ref', 'resolution_ref',
    )):
        return False
    if type(decision.outcome) is not str or decision.outcome not in OUTCOMES:
        return False
    if not _inputs(decision.current_inputs):
        return False
    return type(decision.decision_digest) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', decision.decision_digest) is not None


def validate(expected, actual):
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-dispatchability-decision')
    if expected != actual:
        return Result('unresolved', 'dispatchability-decision-drift')
    names = {kind for kind, _ in expected.current_inputs}
    if len(names) != len(expected.current_inputs):
        return Result('unresolved', 'duplicate-current-input')
    if expected.outcome == 'dispatchable':
        if names != INPUT_KINDS:
            return Result('unresolved', 'missing-current-input')
        if any(status != 'current' for _, status in expected.current_inputs):
            return Result('blocked', 'current-input-not-current')
    return Result('revalidated', 'dispatchability-checkpoint-only', revalidated=True)
