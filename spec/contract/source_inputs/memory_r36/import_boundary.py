"""Finite M7 cross-product import checkpoint; no data read or destination write."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ImportInput:
    source_allocation: str
    source_identity: str
    source_revision: str
    source_ref: str
    source_lineage: str
    destination_allocation: str
    destination_identity: str
    destination_lineage: str
    provenance_ref: str
    purpose: str
    source_current: bool
    lawful_disclosure: bool
    authorized: bool


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    destination_new: bool = False
    import_applied: bool = False
    source_reparented: bool = False
    read_authorized: bool = False
    use_authorized: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _valid(value):
    if not isinstance(value, ImportInput):
        return False
    fields = (
        'source_allocation', 'source_identity', 'source_revision', 'source_ref',
        'source_lineage', 'destination_allocation', 'destination_identity',
        'destination_lineage', 'provenance_ref', 'purpose',
    )
    return all(_text(getattr(value, field)) for field in fields) and all(
        type(getattr(value, field)) is bool
        for field in ('source_current', 'lawful_disclosure', 'authorized')
    )


def validate(expected, actual):
    """Compare independently selected import inputs without applying an import."""
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'typed-import')
    if expected != actual:
        return Result('unresolved', 'import-drift')
    if expected.source_allocation == expected.destination_allocation:
        return Result('blocked', 'destination-allocation-reuse')
    if expected.source_identity == expected.destination_identity:
        return Result('blocked', 'destination-identity-reuse')
    if expected.source_current is not True:
        return Result('blocked', 'source-not-current')
    if expected.lawful_disclosure is not True:
        return Result('blocked', 'lawful-disclosure-missing')
    if expected.authorized is not True:
        return Result('blocked', 'import-not-authorized')
    return Result('revalidated', 'import-checkpoint-only', destination_new=True)
