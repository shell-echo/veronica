"""Finite independent read-admission seam; no reader auth or data disclosure."""
from dataclasses import dataclass
import re

OUTCOMES = {'allowed', 'denied', 'unresolved'}
INPUT_KINDS = {'lineage', 'read_policy', 'source_mapping', 'disclosure', 'evidence', 'consumer'}


@dataclass(frozen=True)
class Decision:
    lineage_issuer: str
    policy_issuer: str
    source_issuer: str
    reader_ref: str
    target_cut_ref: str
    action_ref: str
    purpose_ref: str
    representation_ref: str
    destination_ref: str
    environment_ref: str
    request_ref: str
    read_policy_ref: str
    source_mapping_ref: str
    disclosure_ref: str
    evidence_ref: str
    consumer_ref: str
    outcome: str
    current_inputs: tuple
    decision_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    revalidated: bool = False
    read_authorized: bool = False
    bytes_returned: bool = False
    use_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _inputs(value):
    return type(value) is tuple and all(
        type(item) is tuple and len(item) == 2 and _text(item[0]) and item[0] in INPUT_KINDS
        and _text(item[1]) for item in value
    )


def _valid(decision):
    if not isinstance(decision, Decision):
        return False
    if decision.lineage_issuer != 'Lineage Authority' or decision.policy_issuer != 'BP03 Authorization Authority':
        return False
    refs = (
        'source_issuer', 'reader_ref', 'target_cut_ref', 'action_ref', 'purpose_ref',
        'representation_ref', 'destination_ref', 'environment_ref', 'request_ref',
        'read_policy_ref', 'source_mapping_ref', 'disclosure_ref', 'evidence_ref',
        'consumer_ref',
    )
    if not all(_text(getattr(decision, field)) for field in refs):
        return False
    if not _inputs(decision.current_inputs):
        return False
    if type(decision.outcome) is not str or decision.outcome not in OUTCOMES:
        return False
    return type(decision.decision_digest) is str and re.fullmatch(
        r'sha256:[0-9a-f]{64}', decision.decision_digest
    ) is not None


def validate(expected, actual):
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-read-admission')
    if expected != actual:
        return Result('unresolved', 'read-admission-drift')
    names = {kind for kind, _ in expected.current_inputs}
    if len(names) != len(expected.current_inputs):
        return Result('unresolved', 'duplicate-current-input')
    if expected.outcome == 'allowed':
        if names != INPUT_KINDS:
            return Result('unresolved', 'missing-current-input')
        if any(status != 'current' for _, status in expected.current_inputs):
            return Result('unresolved', 'current-input-not-current')
    return Result('revalidated', 'read-admission-seam-only', revalidated=True)
