"""Compare exact manifest, bundle, and member bytes for an inline fixture."""

from dataclasses import asdict, dataclass
import hashlib
import json

from .model import Ref, Result, _ref, _token, _window


MAX_MEMBERS = 32
MAX_MEMBER_BYTES = 65_536


@dataclass(frozen=True)
class Evaluation:
    definition: Ref
    subject: Ref
    execution: Ref
    scope: str


@dataclass(frozen=True)
class Item:
    reference: Ref
    producer: Ref
    execution: Ref
    subject: Ref
    obligation: str
    source_fact: Ref
    source_decision: Ref
    source_cut: Ref
    collection: Ref
    evaluator: Ref
    fixture: Ref
    environment: Ref
    dependency: Ref
    classification: Ref
    export: Ref
    retention: Ref
    valid_from: int
    expires_at: int
    gaps: tuple
    length: int


@dataclass(frozen=True)
class Manifest:
    reference: Ref
    evaluation: Evaluation
    items: tuple


@dataclass(frozen=True)
class Bundle:
    reference: Ref
    manifest: Ref
    members: tuple


@dataclass(frozen=True)
class InlineMember:
    reference: Ref
    content: bytes


def _digest(content):
    return 'sha256:' + hashlib.sha256(content).hexdigest()


def content_digest(record):
    """Hash one bounded profile envelope with its own Digest field omitted."""
    profile = 'r36-evidence-manifest-inline-fixture-v1' if type(record) is Manifest else 'r36-evidence-bundle-inline-fixture-v1'
    content = asdict(record)
    del content['reference']['digest']
    payload = json.dumps({'profile': profile, 'content': content}, sort_keys=True, separators=(',', ':')).encode('ascii')
    return _digest(payload)


def _valid_item(item):
    return (type(item) is Item and all(_ref(reference) for reference in (
            item.reference, item.producer, item.execution, item.subject, item.source_fact, item.source_decision,
            item.source_cut, item.collection, item.evaluator, item.fixture, item.environment, item.dependency,
            item.classification, item.export, item.retention))
            and _token(item.obligation) and _window(item.valid_from, item.expires_at) and item.expires_at < 2**63
            and type(item.gaps) is tuple and len(item.gaps) <= MAX_MEMBERS and all(_token(gap) for gap in item.gaps)
            and type(item.length) is int and 0 <= item.length <= MAX_MEMBER_BYTES)


def _valid_manifest(record):
    if type(record) is not Manifest or not _ref(record.reference) or type(record.evaluation) is not Evaluation:
        return False
    evaluation = record.evaluation
    return (all(_ref(ref) for ref in (evaluation.definition, evaluation.subject, evaluation.execution))
            and _token(evaluation.scope) and type(record.items) is tuple and 0 < len(record.items) <= MAX_MEMBERS
            and all(_valid_item(item) for item in record.items))


def _valid_bundle(record):
    return (type(record) is Bundle and _ref(record.reference) and _ref(record.manifest)
            and type(record.members) is tuple and 0 < len(record.members) <= MAX_MEMBERS
            and all(_ref(ref) for ref in record.members))


def _manifest_item_problem(manifest, now):
    identities = {(item.reference.owner, item.reference.identity) for item in manifest.items}
    if len(identities) != len(manifest.items):
        return 'evidence-duplicate-member'
    if type(now) is not int or any(not item.valid_from <= now < item.expires_at for item in manifest.items):
        return 'evidence-item-validity'
    if any(item.subject != manifest.evaluation.subject for item in manifest.items):
        return 'evidence-item-subject'
    if any(item.gaps for item in manifest.items):
        return 'evidence-item-gap'
    return None


def _payload_problem(item, payload):
    if type(payload) is not InlineMember or not _ref(payload.reference) or type(payload.content) is not bytes:
        return 'evidence-member-input'
    if payload.reference != item.reference:
        return 'evidence-member-reference'
    if len(payload.content) != item.length or _digest(payload.content) != item.reference.digest:
        return 'evidence-member-integrity'
    return None


def compare_inline(expected_manifest, observed_manifest, expected_bundle, observed_bundle, payloads, *, now):
    """Compare selected inline closure without authenticating or issuing evidence."""
    if not _valid_manifest(expected_manifest) or not _valid_manifest(observed_manifest):
        return Result('unresolved', 'evidence-manifest-input')
    if not _valid_bundle(expected_bundle) or not _valid_bundle(observed_bundle):
        return Result('unresolved', 'evidence-bundle-input')
    if expected_manifest != observed_manifest or expected_bundle != observed_bundle:
        return Result('unresolved', 'evidence-closure-selection')
    manifest, bundle = observed_manifest, observed_bundle
    if manifest.reference.digest != content_digest(manifest) or bundle.reference.digest != content_digest(bundle):
        return Result('unresolved', 'evidence-closure-integrity')
    if bundle.manifest != manifest.reference or bundle.members != tuple(item.reference for item in manifest.items):
        return Result('unresolved', 'evidence-bundle-member-order')
    problem = _manifest_item_problem(manifest, now)
    if problem is not None:
        return Result('unresolved', problem)
    if type(payloads) is not tuple or len(payloads) != len(manifest.items):
        return Result('unresolved', 'evidence-member-closure')
    for item, payload in zip(manifest.items, payloads):
        problem = _payload_problem(item, payload)
        if problem is not None:
            return Result('unresolved', problem)
    return Result('revalidated', 'evidence-inline-fixture-only')
