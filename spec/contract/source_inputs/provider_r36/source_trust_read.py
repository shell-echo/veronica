"""Finite BP03 source-trust/read binding; no real authentication or read."""
from dataclasses import dataclass
import re


TRUST_AUTHORITY = 'BP03 Authorization Authority'
READER_AUTHORITY = 'Lineage Authority'
LINEAGE = ('business_application', 'client_application', 'tenant', 'principal')
CURRENT = {'current'}
AUTHENTICATED = {'authenticated'}
DISCLOSURE_ALLOWED = {'allowed'}
NOT_CURRENT = {'stale', 'revoked', 'expired'}


@dataclass(frozen=True)
class TrustReadInput:
    trust_authority: str
    trust_ref: str
    trust_revision: str
    trust_material_ref: str
    trust_method: str
    trust_status: str
    reader_authority: str
    reader_ref: str
    reader_auth_ref: str
    reader_auth_status: str
    source_owner: str
    source_ref: str
    source_identity: str
    source_revision: str
    source_integrity: str
    source_auth_ref: str
    source_auth_status: str
    source_mapping_ref: str
    source_mapping_revision: str
    source_status: str
    disclosure_ref: str
    disclosure_revision: str
    disclosure_status: str
    target_ref: str
    action: str
    purpose: str
    representation: str
    destination: str
    environment: str
    scope: tuple
    lineage: tuple


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    unresolved: bool = True
    usable: bool = False
    trust_verified: bool = False
    reader_authenticated: bool = False
    source_authenticated: bool = False
    read_authorized: bool = False
    bytes_released: bool = False


def _text(value):
    return type(value) is str and bool(value) and value == value.strip() and '*' not in value


def _lineage(value):
    return (
        type(value) is tuple
        and len(value) == len(LINEAGE)
        and all(
            type(item) is tuple and len(item) == 2 and _text(item[0]) and _text(item[1])
            for item in value
        )
        and tuple(item[0] for item in value) == LINEAGE
    )


def _scope(value):
    return type(value) is tuple and len(value) == 2 and all(_text(item) for item in value)


def _valid(value):
    if not isinstance(value, TrustReadInput):
        return False
    text_fields = (
        'trust_authority', 'trust_ref', 'trust_revision', 'trust_material_ref',
        'trust_method', 'trust_status', 'reader_authority', 'reader_ref', 'reader_auth_ref',
        'reader_auth_status', 'source_owner', 'source_ref', 'source_identity',
        'source_revision', 'source_auth_ref', 'source_auth_status',
        'source_mapping_ref', 'source_mapping_revision', 'source_status',
        'disclosure_ref', 'disclosure_revision', 'disclosure_status', 'target_ref',
        'action', 'purpose', 'representation', 'destination', 'environment',
    )
    if any(not _text(getattr(value, field)) for field in text_fields):
        return False
    return (
        type(value.source_integrity) is str
        and re.fullmatch(r'sha256:[0-9a-f]{64}', value.source_integrity) is not None
        and _scope(value.scope)
        and _lineage(value.lineage)
    )


def _status(value):
    if value.trust_status in NOT_CURRENT:
        return 'trust-not-current'
    if value.trust_status not in CURRENT:
        return 'trust-status-unknown'
    if value.reader_auth_status in NOT_CURRENT:
        return 'reader-authentication-not-current'
    if value.reader_auth_status not in AUTHENTICATED:
        return 'reader-authentication-unknown'
    if value.source_auth_status in NOT_CURRENT:
        return 'source-authentication-not-current'
    if value.source_auth_status not in AUTHENTICATED:
        return 'source-authentication-unknown'
    if value.source_status in NOT_CURRENT:
        return 'source-not-current'
    if value.source_status not in CURRENT:
        return 'source-currentness-unknown'
    if value.disclosure_status in NOT_CURRENT:
        return 'lawful-disclosure-not-current'
    if value.disclosure_status not in DISCLOSURE_ALLOWED:
        return 'lawful-disclosure-unknown'
    return None


def _authority(value):
    if value.trust_authority != TRUST_AUTHORITY:
        return 'trust-authority-mismatch'
    if value.reader_authority != READER_AUTHORITY:
        return 'reader-authority-mismatch'
    return None


def bind(expected, actual):
    """Bind independently supplied trust/read inputs without authenticating them."""
    if not isinstance(expected, TrustReadInput) or not isinstance(actual, TrustReadInput):
        return Result('unresolved', 'typed-trust-read-input')
    if not _valid(expected) or not _valid(actual):
        return Result('unresolved', 'malformed-trust-read-input')
    for candidate in (expected, actual):
        reason = _authority(candidate)
        if reason is not None:
            return Result('unresolved', reason)
        reason = _status(candidate)
        if reason is not None:
            return Result('blocked', reason)
    if expected != actual:
        return Result('blocked', 'trust-read-input-drift')
    return Result('revalidated', 'trust-reader-source-binding-only')
