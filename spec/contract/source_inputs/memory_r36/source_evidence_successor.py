"""Successor finite source evidence binding; no authentication or read authority."""
from dataclasses import dataclass
import re

ROLES = {'original-source', 'source-cut'}
STATUSES = {'current'}


@dataclass(frozen=True)
class Evidence:
    ref: str
    issuer: str
    role: str
    mechanism: str
    integrity: str
    status: str
    lawful: bool


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    unresolved: bool = True
    usable: bool = False
    source_verified: bool = False
    read_authorized: bool = False
    use_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _text_tuple(value):
    return type(value) is tuple and all(_text(item) for item in value)


def _items(value):
    return type(value) is tuple and all(isinstance(item, Evidence) for item in value)

def _item_reason(item):
    if not all(_text(getattr(item, field)) for field in ('ref', 'issuer', 'role', 'mechanism', 'status')):
        return 'incomplete-source-evidence'
    if item.role not in ROLES:
        return 'incomplete-source-evidence'
    if type(item.integrity) is not str or not re.fullmatch(r'sha256:[0-9a-f]{64}', item.integrity):
        return 'incomplete-source-evidence'
    if item.status not in STATUSES:
        return 'source-not-current'
    if type(item.lawful) is not bool or item.lawful is not True:
        return 'lawful-disclosure-missing'
    return None


def verify(expected, actual, record_refs, cut_refs):
    """Compare independently supplied evidence tuples without authenticating them."""
    if not (_text_tuple(record_refs) and _text_tuple(cut_refs)):
        return Result('unresolved', 'typed-evidence-refs')
    refs = record_refs + cut_refs
    if not refs:
        return Result('unresolved', 'empty-evidence-refs')
    if len(set(refs)) != len(refs):
        return Result('unresolved', 'duplicate-evidence-ref')
    if not (_items(expected) and _items(actual)):
        return Result('unresolved', 'typed-evidence-item')
    if not expected:
        return Result('unresolved', 'empty-evidence')
    if len(expected) != len(actual):
        return Result('unresolved', 'evidence-cardinality')
    if tuple(item.ref for item in expected) != refs or tuple(item.ref for item in actual) != refs:
        return Result('unresolved', 'evidence-coverage-or-order')
    for item in expected + actual:
        reason = _item_reason(item)
        if reason == 'source-not-current':
            return Result('blocked', reason)
        if reason == 'lawful-disclosure-missing':
            return Result('blocked', reason)
        if reason is not None:
            return Result('unresolved', reason)
    if expected != actual:
        return Result('blocked', 'expected-source-evidence-drift')
    return Result('revalidated', 'evidence-only')
