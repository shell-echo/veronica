"""Resolve the exact protected member references in one selected fixture bundle."""

from dataclasses import asdict, dataclass
import hashlib
import json

from .current_verification import AuthorizationObservation, HandlingObservation, ReadRequest, _access_problem, _request
from .inline_closure import InlineMember, MAX_MEMBERS, _manifest_item_problem, _payload_problem, _valid_manifest, content_digest
from .model import Ref, Result, _ref, _token
from .policy_store import BP03_POLICY_OWNER


ACTION = 'resolve-evidence-artifact'


@dataclass(frozen=True)
class ProtectedEntry:
    member: Ref
    locator: Ref
    representation: str
    bp03_policy: Ref


@dataclass(frozen=True)
class ProtectedBundle:
    reference: Ref
    manifest: Ref
    entries: tuple


@dataclass(frozen=True)
class ResolutionFrame:
    request: ReadRequest
    selected_handling: HandlingObservation
    handling: HandlingObservation
    selected_authorization: AuthorizationObservation
    authorization: AuthorizationObservation


@dataclass(frozen=True)
class ResolvedMember:
    locator: Ref
    representation: str
    payload: InlineMember


def protected_digest(bundle):
    """Hash the protected bundle envelope in its own fixture domain."""
    content = asdict(bundle)
    del content['reference']['digest']
    document = {'profile': 'r36-evidence-bundle-protected-fixture-v1', 'content': content}
    raw = json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _valid_bundle(bundle):
    return (type(bundle) is ProtectedBundle and _ref(bundle.reference) and _ref(bundle.manifest)
            and type(bundle.entries) is tuple and 0 < len(bundle.entries) <= MAX_MEMBERS
            and all(type(entry) is ProtectedEntry and _ref(entry.member) and _ref(entry.locator)
                    and _ref(entry.bp03_policy) and entry.bp03_policy.owner == BP03_POLICY_OWNER
                    and _token(entry.representation) for entry in bundle.entries))


def _request_matches(request, item, entry, evaluation, bundle_ref, reader, lineage):
    if not _request(request, action=ACTION):
        return False
    evidence = request.evidence
    return (request.reader == reader and request.lineage == lineage and request.checkpoint == bundle_ref.digest
            and request.verification == entry.locator and request.representation == entry.representation
            and evidence.artifact_class == 'member' and evidence.artifact == item.reference
            and evidence.issuer == item.producer and evidence.execution == item.execution
            and evidence.definition == evaluation.definition and evidence.subject == evaluation.subject
            and evidence.scope == evaluation.scope)


def _revision_key(ref):
    return ref.owner, ref.identity, ref.revision


def resolve_protected(expected_manifest, observed_manifest, expected_bundle, observed_bundle, frames, *,
                      reader, lineage, now, load):
    """Check the selected closure and read premises before invoking the fixture resolver."""
    if not _valid_manifest(expected_manifest) or not _valid_manifest(observed_manifest):
        return Result('unresolved', 'evidence-manifest-input')
    if not _valid_bundle(expected_bundle) or not _valid_bundle(observed_bundle):
        return Result('unresolved', 'evidence-protected-bundle-input')
    if expected_manifest != observed_manifest or expected_bundle != observed_bundle:
        return Result('unresolved', 'evidence-protected-selection')
    manifest, bundle = observed_manifest, observed_bundle
    if manifest.reference.digest != content_digest(manifest) or bundle.reference.digest != protected_digest(bundle):
        return Result('unresolved', 'evidence-protected-integrity')
    if (bundle.manifest != manifest.reference
            or tuple(entry.member for entry in bundle.entries) != tuple(item.reference for item in manifest.items)):
        return Result('unresolved', 'evidence-protected-order')
    locator_revisions = {}
    locator_representations = set()
    for entry in bundle.entries:
        revision = _revision_key(entry.locator)
        representation = (revision, entry.representation)
        prior_locator = locator_revisions.setdefault(revision, entry.locator)
        if prior_locator != entry.locator or representation in locator_representations:
            return Result('unresolved', 'evidence-protected-locator-conflict')
        locator_representations.add(representation)
    problem = _manifest_item_problem(manifest, now)
    if problem is not None:
        return Result('unresolved', problem)
    if not _ref(reader) or not _ref(lineage) or type(frames) is not tuple or len(frames) != len(manifest.items):
        return Result('unresolved', 'evidence-protected-requests')
    for item, entry, frame in zip(manifest.items, bundle.entries, frames):
        if (type(frame) is not ResolutionFrame
                or not _request_matches(frame.request, item, entry, manifest.evaluation, bundle.reference, reader, lineage)):
            return Result('unresolved', 'evidence-protected-context')
        problem = _access_problem(frame.request, frame.selected_handling, frame.handling,
                                  frame.selected_authorization, frame.authorization,
                                  policy=entry.bp03_policy, now=now, action=ACTION)
        if problem is not None:
            return Result('unresolved', problem)
    references = ((frame.request.reference, frame.handling.reference, frame.authorization.reference) for frame in frames)
    for kind in zip(*references):
        if len({_revision_key(ref) for ref in kind}) != len(frames):
            return Result('unresolved', 'evidence-protected-read-reference-conflict')

    if not callable(load):
        return Result('unresolved', 'evidence-protected-unavailable')
    for item, entry, frame in zip(manifest.items, bundle.entries, frames):
        try:
            loaded = load(frame.request, frame.handling.reference, frame.authorization.reference)
        except (LookupError, OSError, ValueError):
            return Result('unresolved', 'evidence-protected-unavailable')
        if type(loaded) is not ResolvedMember:
            return Result('unresolved', 'evidence-protected-unavailable')
        if (not _ref(loaded.locator) or loaded.locator != entry.locator
                or type(loaded.representation) is not str or loaded.representation != entry.representation):
            return Result('unresolved', 'evidence-protected-response')
        problem = _payload_problem(item, loaded.payload)
        if problem is not None:
            return Result('unresolved', problem)
    return Result('revalidated', 'evidence-protected-resolution-fixture-only')
