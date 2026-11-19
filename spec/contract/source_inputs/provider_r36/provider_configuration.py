"""Finite ProviderConfigurationDecision content; no activation authority."""
from dataclasses import dataclass
import re

ROLES = {'definition-bound-basis', 'binding-bound-runtime'}
OUTCOMES = {'active', 'inactive', 'denied', 'unresolved'}
BASIS_REF_KINDS = {
    'ProviderDefinitionRef', 'ExternalProviderServiceRef', 'CapabilityPortProfileRef',
    'CapabilityScopeRef', 'ProviderConfigurationRevision',
}
RUNTIME_REF_KINDS = {'ProviderConfigurationRevision'}


@dataclass(frozen=True)
class Decision:
    role: str
    configuration_ref: str
    decision_issuer: str
    binding_ref: object
    definition_ref: str
    basis_refs: tuple
    scope: tuple
    purpose: str
    outcome: str
    current_inputs: tuple
    decision_digest: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    revalidated: bool = False
    unresolved: bool = True
    configuration_authorized: bool = False
    activation_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _refs(value, allowed):
    if type(value) is not tuple or not value:
        return False
    if any(
        type(item) is not tuple or len(item) != 2 or not _text(item[0]) or not _text(item[1])
        or item[0] not in allowed
        for item in value
    ):
        return False
    return len(set(value)) == len(value)


def _scope(value):
    return type(value) is tuple and len(value) == 2 and all(_text(item) for item in value)


def _inputs(value):
    return (
        type(value) is tuple
        and all(type(item) is tuple and len(item) == 2 and _text(item[0]) and _text(item[1]) for item in value)
    )


def _valid(decision):
    if not isinstance(decision, Decision):
        return False
    if type(decision.role) is not str or decision.role not in ROLES or not _text(decision.configuration_ref):
        return False
    if decision.decision_issuer != 'Provider Lifecycle Authority':
        return False
    allowed = BASIS_REF_KINDS if decision.role == 'definition-bound-basis' else RUNTIME_REF_KINDS
    if not _text(decision.definition_ref) or not _refs(decision.basis_refs, allowed):
        return False
    if not _scope(decision.scope) or not _text(decision.purpose):
        return False
    if type(decision.outcome) is not str or decision.outcome not in OUTCOMES or not _inputs(decision.current_inputs):
        return False
    if type(decision.decision_digest) is not str or re.fullmatch(r'sha256:[0-9a-f]{64}', decision.decision_digest) is None:
        return False
    if decision.role == 'definition-bound-basis':
        if not BASIS_REF_KINDS <= {kind for kind, _ in decision.basis_refs}:
            return False
        if decision.binding_ref is not None:
            return False
    else:
        if not _text(decision.binding_ref) or not RUNTIME_REF_KINDS <= {kind for kind, _ in decision.basis_refs}:
            return False
    return True


def validate(expected, actual):
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-configuration-decision')
    if expected != actual:
        return Result('unresolved', 'configuration-decision-drift')
    names = tuple(name for name, _ in expected.current_inputs)
    if len(set(names)) != len(names):
        return Result('unresolved', 'duplicate-current-input')
    if expected.outcome == 'active':
        if expected.role == 'definition-bound-basis':
            return Result('blocked', 'basis-cannot-be-active')
        if not expected.current_inputs:
            return Result('unresolved', 'missing-current-input')
        if any(status != 'current' for _, status in expected.current_inputs):
            return Result('blocked', 'current-input-not-current')
        names = {name for name, _ in expected.current_inputs}
        if 'bp03' not in names or not {'installation', 'external_integration'} & names:
            return Result('unresolved', 'missing-current-input')
    return Result('revalidated', 'configuration-decision-only', revalidated=True)
