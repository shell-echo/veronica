"""Finite Provider current revalidation; no source, read, or activation authority."""
from dataclasses import dataclass
import re

LINEAGE = ('business_application', 'client_application', 'tenant', 'principal')
CURRENT = {'current'}
BLOCKED = {'stale', 'revoked', 'conflicting', 'unknown', 'unavailable'}


@dataclass(frozen=True)
class Observation:
    binding_ref: str
    configuration_ref: str
    decision_issuer: str
    decision_ref: str
    decision_digest: str
    source_refs: tuple
    source_statuses: tuple
    source_watermarks: tuple
    scope: tuple
    lineage: tuple
    purpose: str
    status: str


@dataclass(frozen=True)
class Request:
    binding_ref: str
    configuration_ref: str
    scope: tuple
    lineage: tuple
    purpose: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    revalidated: bool = False
    unresolved: bool = True
    usable: bool = False
    current_verified: bool = False
    read_authorized: bool = False
    use_authorized: bool = False
    activation_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _lineage(value):
    if type(value) is not tuple or len(value) != len(LINEAGE):
        return False
    if any(
        type(item) is not tuple or len(item) != 2
        or not _text(item[0]) or not _text(item[1])
        for item in value
    ):
        return False
    return tuple(item[0] for item in value) == LINEAGE


def _scope(value):
    return type(value) is tuple and len(value) == 2 and all(_text(item) for item in value)


def _refs(value):
    return type(value) is tuple and bool(value) and all(_text(item) for item in value)


def _watermarks(value):
    return _refs(value)


def _valid_observation(value):
    return (
        isinstance(value, Observation)
        and _text(value.binding_ref)
        and _text(value.configuration_ref)
        and value.decision_issuer == 'Provider Lifecycle Authority'
        and _text(value.decision_ref)
        and type(value.decision_digest) is str
        and re.fullmatch(r'sha256:[0-9a-f]{64}', value.decision_digest) is not None
        and _refs(value.source_refs)
        and type(value.source_statuses) is tuple
        and type(value.source_watermarks) is tuple
        and _scope(value.scope)
        and _lineage(value.lineage)
        and _text(value.purpose)
        and type(value.status) is str
    )


def _valid_request(value):
    return (
        isinstance(value, Request)
        and _text(value.binding_ref)
        and _text(value.configuration_ref)
        and _scope(value.scope)
        and _lineage(value.lineage)
        and _text(value.purpose)
    )


def revalidate(observation, request):
    if not _valid_observation(observation) or not _valid_request(request):
        return Result('unresolved', 'typed-current-input')
    if (
        observation.binding_ref,
        observation.configuration_ref,
        observation.scope,
        observation.lineage,
        observation.purpose,
    ) != (
        request.binding_ref,
        request.configuration_ref,
        request.scope,
        request.lineage,
        request.purpose,
    ):
        return Result('blocked', 'current-binding-or-consumer-drift')
    if observation.status not in CURRENT:
        return Result('blocked', 'binding-not-current')
    if len(set(observation.source_refs)) != len(observation.source_refs):
        return Result('unresolved', 'duplicate-source-ref')
    if (
        len(observation.source_statuses) != len(observation.source_refs)
        or len(observation.source_watermarks) != len(observation.source_refs)
    ):
        return Result('unresolved', 'source-observation-cardinality')
    if any(type(status) is not str for status in observation.source_statuses):
        return Result('unresolved', 'typed-source-status')
    if any(status not in CURRENT for status in observation.source_statuses):
        return Result('blocked', 'source-not-current')
    if not _watermarks(observation.source_watermarks):
        return Result('unresolved', 'unknown-source-watermark')
    return Result('revalidated', 'current-revalidation-only', revalidated=True)
