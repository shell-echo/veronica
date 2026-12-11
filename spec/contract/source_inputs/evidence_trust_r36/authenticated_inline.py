"""Verify each envelope and member of one independently selected inline fixture."""

from dataclasses import dataclass

from .current_verification import (
    ACTION, AuthorizationObservation, HandlingObservation, ReadRequest,
    _access_problem, _read_policy, _request, verify_current,
)
from .inline_closure import compare_inline
from .model import Evidence, Result, TrustCut, TrustPolicy, _evidence, _policy, _ref
from .policy_store import PolicyStore


@dataclass(frozen=True)
class VerificationFrame:
    store: PolicyStore
    policy: TrustPolicy
    selected_evidence: Evidence
    observed_evidence: Evidence
    cut: TrustCut
    tag: bytes
    request: ReadRequest
    selected_handling: HandlingObservation
    handling: HandlingObservation
    selected_authorization: AuthorizationObservation
    authorization: AuthorizationObservation


def _matches(frame, evaluation, artifact_class, reference, execution, producer):
    if type(frame) is not VerificationFrame:
        return False
    evidence = frame.selected_evidence
    return (_evidence(evidence) and _evidence(frame.observed_evidence) and evidence == frame.observed_evidence
            and evidence.artifact == reference and evidence.artifact_class == artifact_class
            and evidence.definition == evaluation.definition and evidence.subject == evaluation.subject
            and evidence.scope == evaluation.scope and evidence.execution == execution
            and (evidence.issuer.owner == reference.owner if producer is None else evidence.issuer == producer))


def verify_inline(expected_manifest, observed_manifest, expected_bundle, observed_bundle, payloads, frames, *,
                  reader, lineage, now, verify):
    """Keep closure and per-artifact verification separate until both are checked."""
    closure = compare_inline(expected_manifest, observed_manifest, expected_bundle, observed_bundle, payloads, now=now)
    if closure.state != 'revalidated':
        return closure

    evaluation = expected_manifest.evaluation
    targets = [('manifest', expected_manifest.reference, evaluation.execution, None),
               ('bundle', expected_bundle.reference, evaluation.execution, None)]
    targets.extend(('member', item.reference, item.execution, item.producer) for item in expected_manifest.items)
    if type(frames) is not tuple or len(frames) != len(targets):
        return Result('unresolved', 'evidence-frame-closure')
    if len({(reference.owner, reference.identity) for _, reference, _, _ in targets}) != len(targets):
        return Result('unresolved', 'evidence-frame-identity')
    if not all(_matches(frame, evaluation, *target) for frame, target in zip(frames, targets)):
        return Result('unresolved', 'evidence-frame-context')
    if not _ref(reader) or not _ref(lineage) or not all(
        _request(frame.request) and (frame.request.reader, frame.request.lineage) == (reader, lineage)
        for frame in frames
    ):
        return Result('unresolved', 'evidence-frame-consumer')
    if type(now) is not int:
        return Result('unresolved', 'verification-read-selection')
    for frame in frames:
        if (type(frame.store) is not PolicyStore or not _policy(frame.policy)
                or frame.request.evidence != frame.selected_evidence
                or frame.request.verification != frame.policy.verification):
            return Result('unresolved', 'verification-read-selection')
        problem = _access_problem(
            frame.request, frame.selected_handling, frame.handling,
            frame.selected_authorization, frame.authorization,
            policy=frame.policy.bp03_policy, now=now, action=ACTION,
        )
        if problem is not None:
            return Result('unresolved', problem)
    references = ((frame.request.reference, frame.handling.reference, frame.authorization.reference) for frame in frames)
    for kind in zip(*references):
        if len({(ref.owner, ref.identity, ref.revision) for ref in kind}) != len(frames):
            return Result('unresolved', 'evidence-frame-read-reference-conflict')

    for frame in frames:
        checked = verify_current(
            frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
            request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
            expected_authorization=frame.selected_authorization, authorization=frame.authorization,
            now=now, verify=verify,
        )
        if checked.state != 'revalidated':
            return checked

    # This catches changes visible between the separate local store reads.
    for frame in frames:
        if _read_policy(frame.store, frame.policy, frame.request, now) is None:
            return Result('unresolved', 'evidence-frame-policy-changed')
    return Result('revalidated', 'evidence-inline-verification-fixture-only')
