"""Finite r36 ContractRevision content comparison with exact selected members."""

from __future__ import annotations

from argparse import Namespace
from dataclasses import asdict, dataclass, field
import hashlib
import json
from pathlib import Path
import re

from witness_scenario_r36.run import EXPECTED, checked, load


OWNER = 'Contract revision authority'
BRANCH = 'ContractRevision'
ROLES = frozenset({'schema', 'fixture', 'conformance'})
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
DIGEST = re.compile(r'sha256:[a-f0-9]{64}')


@dataclass(frozen=True)
class BlueprintSelection:
    revision: str
    digest: str
    authority: str
    acceptance_id: str
    acceptance_digest: str
    members: tuple[str, ...]
    adrs: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Member:
    role: str
    name: str
    digest: str
    length: int


@dataclass(frozen=True)
class MemberBytes:
    role: str
    name: str
    data: bytes


@dataclass(frozen=True)
class Subject:
    branch: str
    owner: str
    identity: str
    revision: str
    blueprint: BlueprintSelection
    compatibility_version: str
    encoding_version: str
    members: tuple[Member, ...]


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    checkpoint: str | None = None
    unresolved: bool = field(default=True, init=False)
    contract_issued: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)


def accepted_blueprint(root):
    """Resolve immutable r36 input against the existing independent acceptance tuple."""
    root = Path(root).resolve(strict=True)
    package = root / 'spec/blueprint/revisions' / EXPECTED['blueprint_revision']
    verifier = load('_contract_subject_r36_verifier', package / 'verify_revision.py',
                    EXPECTED['verifier_sha256'])
    options = Namespace(root=str(root), expected_revision_id=EXPECTED['blueprint_revision'],
                        expected_blueprint_digest=EXPECTED['blueprint_digest'], require_accepted=True)
    try:
        metadata, adrs, digest = verifier.verify_candidate(options)
        record = checked(package / 'ACCEPTANCE_RECORD')
        trust = verifier.parse_record(record, metadata.revision_id, digest, adrs)
    except verifier.VerificationError as error:
        raise ValueError('invalid r36 Blueprint selection') from error
    if trust != tuple(EXPECTED[key] for key in (
            'trusted_authority', 'trusted_record_id', 'trusted_record_digest')):
        raise ValueError('independent r36 acceptance tuple')
    return BlueprintSelection(metadata.revision_id, digest, *trust, metadata.members,
                              tuple((adr.identity, adr.digest) for adr in adrs))


def _identifier(value):
    return (type(value) is str and IDENTIFIER.fullmatch(value) is not None
            and value not in {'current', 'latest'})


def _valid_selection(value):
    return (type(value) is BlueprintSelection
            and all(type(item) is str for item in (value.revision, value.digest, value.authority,
                                                  value.acceptance_id, value.acceptance_digest))
            and type(value.members) is tuple and all(type(item) is str for item in value.members)
            and type(value.adrs) is tuple and all(
                type(item) is tuple and len(item) == 2 and all(type(part) is str for part in item)
                for item in value.adrs
            ))


def _valid_subject(value):
    return (type(value) is Subject and type(value.branch) is str and value.branch == BRANCH
            and type(value.owner) is str and value.owner == OWNER
            and all(_identifier(item) for item in (value.identity, value.revision,
                                                  value.compatibility_version, value.encoding_version))
            and _valid_selection(value.blueprint) and type(value.members) is tuple
            and all(type(member) is Member and type(member.role) is str and member.role in ROLES
                    and _identifier(member.name) and type(member.digest) is str
                    and DIGEST.fullmatch(member.digest) and type(member.length) is int and member.length >= 0
                    for member in value.members))


def digest_bytes(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def compare(expected, actual, payloads, *, root):
    """Compare a resolved r36 selection and one fixture closure without issuing it."""
    if not _valid_subject(expected) or not _valid_subject(actual):
        return Result('unresolved', 'typed-contract-subject')
    try:
        blueprint = accepted_blueprint(root)
    except (TypeError, ValueError, OSError):
        return Result('unresolved', 'contract-blueprint-resolution')
    if expected.blueprint != blueprint or actual.blueprint != blueprint:
        return Result('blocked', 'contract-blueprint-selection')
    if expected != actual:
        return Result('blocked', 'contract-subject-drift')
    keys = tuple((item.role, item.name) for item in actual.members)
    if {role for role, _ in keys} != ROLES or len(set(keys)) != len(keys):
        return Result('blocked', 'contract-member-declarations')
    if type(payloads) is not tuple or len(payloads) != len(actual.members):
        return Result('unresolved', 'contract-member-closure')
    for ref, payload in zip(actual.members, payloads):
        if (type(payload) is not MemberBytes or type(payload.role) is not str
                or type(payload.name) is not str or type(payload.data) is not bytes):
            return Result('unresolved', 'typed-contract-member-bytes')
        if (payload.role, payload.name) != (ref.role, ref.name):
            return Result('blocked', 'contract-member-reference')
        if len(payload.data) != ref.length or digest_bytes(payload.data) != ref.digest:
            return Result('blocked', 'contract-member-integrity')
    comparison = json.dumps({'profile': 'r36-contract-content-comparison-v1', 'subject': asdict(actual)},
                            sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')
    return Result('revalidated', 'contract-content-comparison-only', digest_bytes(comparison))
