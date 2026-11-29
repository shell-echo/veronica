"""Finite source binding for an ExternalProviderServiceRef projection."""
from dataclasses import dataclass
import re

LINEAGE = ('business_application', 'client_application', 'tenant', 'principal')
CURRENT = {'current'}
VERIFIED = {'verified'}


@dataclass(frozen=True)
class SourceEvidence:
    ref: str
    issuer: str
    source_identity: str
    source_revision: str
    integrity: str
    lineage: tuple
    verification: str
    currentness: str
    lawful_disclosure: bool


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    unresolved: bool = True
    usable: bool = False
    source_verified: bool = False
    current_verified: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _tuple(value):
    return type(value) is tuple


def _refs(value):
    return _tuple(value) and all(type(item) is str and bool(item) for item in value)


def _valid_lineage(value):
    if type(value) is not tuple or len(value) != len(LINEAGE):
        return False
    if any(
        type(item) is not tuple or len(item) != 2
        or not _text(item[0]) or not _text(item[1])
        for item in value
    ):
        return False
    return tuple(item[0] for item in value) == LINEAGE


def _valid_item(item):
    return (
        isinstance(item, SourceEvidence)
        and _text(item.ref)
        and _text(item.issuer)
        and _text(item.source_identity)
        and _text(item.source_revision)
        and type(item.integrity) is str
        and re.fullmatch(r'sha256:[0-9a-f]{64}', item.integrity) is not None
        and _valid_lineage(item.lineage)
        and type(item.verification) is str
        and type(item.currentness) is str
    )


def verify(expected, actual, source_refs):
    if not _tuple(expected) or not _tuple(actual) or not _refs(source_refs):
        return Result('unresolved', 'typed-source-evidence')
    if not expected or not actual or not source_refs:
        return Result('unresolved', 'empty-source-evidence')
    if any(not isinstance(item, SourceEvidence) for item in expected + actual):
        return Result('unresolved', 'typed-source-evidence-item')
    refs = tuple(item.ref for item in expected)
    actual_refs = tuple(item.ref for item in actual)
    if refs != source_refs or actual_refs != source_refs:
        return Result('unresolved', 'source-coverage-or-order')
    if len(expected) != len(actual):
        return Result('unresolved', 'source-evidence-cardinality')
    if len(set(source_refs)) != len(source_refs):
        return Result('unresolved', 'duplicate-source-ref')
    if any(not _valid_item(item) for item in expected + actual):
        return Result('unresolved', 'incomplete-source-evidence')
    for item in expected:
        if item.verification not in VERIFIED:
            return Result('unresolved', 'source-not-verified')
        if item.currentness not in CURRENT:
            return Result('unresolved', 'source-not-current')
        if type(item.lawful_disclosure) is not bool or item.lawful_disclosure is not True:
            return Result('unresolved', 'lawful-disclosure-missing')
    if expected != actual or any(item.lawful_disclosure is False for item in actual):
        return Result('unresolved', 'expected-source-evidence-drift')
    # An equal value may carry a numeric disclosure flag instead of True.
    if any(item.lawful_disclosure is not True for item in actual):
        return Result('unresolved', 'lawful-disclosure-missing')
    return Result('revalidated', 'source-binding-only')
