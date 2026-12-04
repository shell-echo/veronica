"""Compare closed r36 environment declarations and their declared source cuts."""

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Optional, Union
import unicodedata

from evidence_trust_r36.model import Ref, Result, _ref, _token, _window

CONTRACT_OWNER = 'Contract revision authority'
ENVIRONMENT_OWNER = 'BP05 Assessment Environment Authority'
TICK_LIMIT = 2**63
MAX_DECLARED_SOURCES = 64
SOURCE_OWNERS = {
    'ContractRevision': CONTRACT_OWNER,
    'ApplicationDependencyLockRevision': 'Application dependency-lock authority',
    'ApplicationBaselineRevision': 'Application baseline authority',
    'PlatformIntegrationRevision': 'Application integration authority',
    'DeploymentRevision': 'Deployment configuration authority',
}
ENCODING = 'r36-environment-declaration-fixture-v1'


@dataclass(frozen=True)
class SourceReference:
    kind: str
    owner: str
    identity: str
    revision: Optional[str]
    digest: str


@dataclass(frozen=True)
class Gap:
    reason: str


@dataclass(frozen=True)
class VersionIdentity:
    owner: str
    identity: str
    revision: str


@dataclass(frozen=True)
class IdentityClaim:
    identities: tuple[VersionIdentity, ...]
    sources: tuple[SourceReference, ...]


@dataclass(frozen=True)
class ReferenceClaim:
    references: tuple[SourceReference, ...]


@dataclass(frozen=True)
class DescriptionClaim:
    description: str
    sources: tuple[SourceReference, ...]


@dataclass(frozen=True)
class OperationalOwnerClaim:
    authority: str
    identity: str
    sources: tuple[SourceReference, ...]


@dataclass(frozen=True)
class ValidityClaim:
    not_before: int
    not_after: int
    sources: tuple[SourceReference, ...]


ClaimValue = Union[Gap, IdentityClaim, ReferenceClaim, DescriptionClaim, OperationalOwnerClaim, ValidityClaim]


@dataclass(frozen=True)
class Claim:
    name: str
    value: ClaimValue


@dataclass(frozen=True)
class CutDescription:
    encoding: Union[str, Gap]
    reference: Union[SourceReference, Gap]


@dataclass(frozen=True)
class SourceCuts:
    source: SourceReference
    cuts: tuple[CutDescription, ...]


@dataclass(frozen=True)
class EnvironmentRevision:
    reference: Ref
    purpose: str
    tenant: str
    principal: str
    lineage: tuple[str, ...]
    claims: tuple[Claim, ...]
    source_cuts: tuple[SourceCuts, ...]


# Each slot retains its own claim even when several claims cite the same source.
CLAIM_TYPES = {
    'platform': IdentityClaim,
    'toolchain': IdentityClaim,
    'build': IdentityClaim,
    'dependencies': IdentityClaim,
    'components': IdentityClaim,
    'configuration': ReferenceClaim,
    'activation': ReferenceClaim,
    'isolation_policy': ReferenceClaim,
    'network_policy': ReferenceClaim,
    'file_policy': ReferenceClaim,
    'data_policy': ReferenceClaim,
    'resource_limits': ReferenceClaim,
    'resource_classes': ReferenceClaim,
    'clock_interfaces': ReferenceClaim,
    'observation_interfaces': ReferenceClaim,
    'topology': DescriptionClaim,
    'failure_domains': DescriptionClaim,
    'operational_owner': OperationalOwnerClaim,
    'validity': ValidityClaim,
}


def declaration_digest(value):
    content = asdict(value)
    del content['reference']['digest']
    raw = json.dumps({'encoding': ENCODING, 'content': content}, sort_keys=True, separators=(',', ':'))
    return 'sha256:' + hashlib.sha256(raw.encode('ascii')).hexdigest()


def _authority(value):
    return (type(value) is str and 0 < len(value) <= 128
            and value.isascii() and value.isprintable() and value == value.strip())


def _identity(value):
    return _token(value) and value not in ('current', 'latest')


def _source_reference(value):
    if type(value) is not SourceReference or not _identity(value.kind) or not _authority(value.owner):
        return False
    owner = SOURCE_OWNERS.get(value.kind)
    if owner is not None and (value.owner != owner or value.revision is None):
        return False
    revision = 'append' if value.revision is None else value.revision
    return _ref(Ref(value.owner, value.identity, revision, value.digest))


def _source_key(value):
    revision = '' if value.revision is None else value.revision
    return value.kind, value.owner, value.identity, revision


def _ordered_unique(values, key):
    keys = [key(value) for value in values]
    return keys == sorted(keys) and len(keys) == len(set(keys))


def _source_sequence(values):
    return (type(values) is tuple and 0 < len(values) <= 32
            and all(_source_reference(value) for value in values)
            and _ordered_unique(values, _source_key))


def _identities(values):
    return (type(values) is tuple and 0 < len(values) <= 16
            and all(type(value) is VersionIdentity and _authority(value.owner)
                    and _identity(value.identity) and _identity(value.revision) for value in values)
            and _ordered_unique(values, lambda value: (value.owner, value.identity, value.revision)))


def _text(value, limit):
    return (type(value) is str and 0 < len(value) <= limit and value.isprintable()
            and value == value.strip() and unicodedata.normalize('NFC', value) == value)


def _claim_sources(value):
    """Return exact direct sources for a valid claim, including reference values."""
    if type(value) is Gap:
        return () if _text(value.reason, 256) else None
    if type(value) is ReferenceClaim:
        return value.references if _source_sequence(value.references) else None
    if not _source_sequence(value.sources):
        return None
    if type(value) is IdentityClaim and not _identities(value.identities):
        return None
    if type(value) is DescriptionClaim and not _text(value.description, 512):
        return None
    if type(value) is OperationalOwnerClaim and not (_authority(value.authority) and _identity(value.identity)):
        return None
    if type(value) is ValidityClaim and not (_window(value.not_before, value.not_after) and value.not_after < TICK_LIMIT):
        return None
    return value.sources


def _declared_sources(claims):
    if type(claims) is not tuple or len(claims) != len(CLAIM_TYPES):
        return None
    found = {}
    for claim, (name, kind) in zip(claims, CLAIM_TYPES.items()):
        if (type(claim) is not Claim or type(claim.name) is not str
                or claim.name != name or type(claim.value) not in (kind, Gap)):
            return None
        sources = _claim_sources(claim.value)
        if sources is None:
            return None
        for source in sources:
            key = _source_key(source)
            if found.setdefault(key, source) != source:
                return None
    if len(found) > MAX_DECLARED_SOURCES:
        return None
    return tuple(found[key] for key in sorted(found))


def _has_valid_source_cuts(entries, sources):
    if type(entries) is not tuple or len(entries) != len(sources):
        return False
    seen = {_source_key(source): source for source in sources}
    for entry, source in zip(entries, sources):
        if type(entry) is not SourceCuts or not _source_reference(entry.source) or entry.source != source:
            return False
        if type(entry.cuts) is not tuple or not 0 < len(entry.cuts) <= 16:
            return False
        keys = []
        for cut in entry.cuts:
            if type(cut) is not CutDescription:
                return False
            encoding = cut.encoding
            if type(encoding) is Gap:
                if not _text(encoding.reason, 256):
                    return False
                encoding_key = (1, encoding.reason)
            else:
                if not _token(encoding):
                    return False
                encoding_key = (0, encoding)
            reference = cut.reference
            if type(reference) is Gap:
                if not _text(reference.reason, 256):
                    return False
                reference_key = (1, reference.reason)
            else:
                if not _source_reference(reference):
                    return False
                key = _source_key(reference)
                if seen.setdefault(key, reference) != reference:
                    return False
                reference_key = (0, *key)
            keys.append((encoding_key, reference_key))
        if keys != sorted(keys) or len(keys) != len(set(keys)):
            return False
    return True


def _valid_source_cut(value):
    return (type(value) is SourceCuts and _source_reference(value.source)
            and _has_valid_source_cuts((value,), (value.source,)))


def _problem(value):
    if (type(value) is not EnvironmentRevision or not _ref(value.reference) or value.reference.owner != ENVIRONMENT_OWNER
            or not all(_identity(part) for part in (value.tenant, value.principal))
            or not _token(value.purpose) or type(value.lineage) is not tuple or not 0 < len(value.lineage) <= 16
            or not all(_identity(part) for part in value.lineage)):
        return 'environment-declaration-identity'
    sources = _declared_sources(value.claims)
    if sources is None:
        return 'environment-declaration-claims'
    if not _has_valid_source_cuts(value.source_cuts, sources):
        return 'environment-declaration-source-closure'
    if value.reference.digest != declaration_digest(value):
        return 'environment-declaration-digest'
    return None


def compare_declarations(selected, observed, *, now):
    """Validate the selected declaration and all internally referenced source cuts."""
    if type(now) is not int or not 0 <= now < TICK_LIMIT:
        return Result('unresolved', 'environment-declaration-tick')
    candidates = (selected,) if selected is observed else (selected, observed)
    for value in candidates:
        problem = _problem(value)
        if problem is not None:
            return Result('unresolved', problem)
    if selected != observed:
        return Result('unresolved', 'environment-declaration-selection')
    if any(type(claim.value) is Gap for claim in selected.claims):
        return Result('unresolved', 'environment-declaration-claim-gap')
    if any(type(cut.encoding) is Gap or type(cut.reference) is Gap
           for entry in selected.source_cuts for cut in entry.cuts):
        return Result('unresolved', 'environment-declaration-cut-gap')
    validity = next(claim.value for claim in selected.claims if claim.name == 'validity')
    if not validity.not_before <= now < validity.not_after:
        return Result('unresolved', 'environment-declaration-validity')
    return Result('revalidated', 'environment-declaration-fixture-only')
