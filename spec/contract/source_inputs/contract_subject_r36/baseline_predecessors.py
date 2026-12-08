"""Compare the two required local predecessor results of a baseline fixture."""

from dataclasses import asdict, dataclass, fields, is_dataclass

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, Result, _ref

from .artifact_assessment import _canonical
from .artifact_predecessor import UseObservation, _compare_current_artifact, _read as _read_artifact, _use as _artifact_use
from .dependency_lock_predecessor import _read as _read_lock, _compare_current_lock
from .gate_policy import TICK_LIMIT, _version
from .gate_result_closure import ArtifactPredecessorInputs
from .subject import digest_bytes


PURPOSE = 'baseline-contract-artifact-predecessor'


@dataclass(frozen=True)
class ArtifactUse:
    reference: Ref
    issuer: Ref
    baseline_definition: Ref
    baseline: Ref
    # Includes the exact result, checkpoint, Contract, lock, reader and access references.
    use: UseObservation


@dataclass(frozen=True)
class BaselineArtifactInputs:
    selected: ArtifactUse
    observed: ArtifactUse
    predecessor: ArtifactPredecessorInputs
    issuer_frame: VerificationFrame


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-baseline-artifact-use-fixture-v1', 'content': content}))


def _valid_use(record, now):
    return (type(record) is ArtifactUse
            and all(_ref(ref) for ref in (record.reference, record.issuer, record.baseline_definition, record.baseline))
            and record.reference.owner == record.issuer.owner
            and _artifact_use(record.use, now) and record.use.expires_at < TICK_LIMIT
            and record.reference.digest == content_digest(record))


def _access_refs(frames):
    return tuple(reference for frame in frames for reference in (
        frame.request.reference, frame.handling.reference, frame.authorization.reference))


def _references(value):
    """Collect Refs from already validated fixture records."""
    if type(value) is Ref:
        yield value
    elif type(value) is tuple:
        for item in value:
            yield from _references(item)
    elif is_dataclass(value):
        for field in fields(value):
            yield from _references(getattr(value, field.name))


def _reference_versions(value):
    return (_version(reference) for reference in _references(value))


def compare_baseline_predecessors(store, baseline_gate, selected_baseline, baseline, selected, observed, *, gate,
                                  applicability, policy, predecessor, evidence, current_applicability, current_policy,
                                  issuer_frame, producer, direct, now, root, verify):
    """Revalidate the baseline's lock and independent Contract uses, then reread both."""
    return _compare_baseline_predecessors(
        store, baseline_gate, selected_baseline, baseline, selected, observed, gate=gate,
        applicability=applicability, policy=policy, predecessor=predecessor, evidence=evidence,
        current_applicability=current_applicability, current_policy=current_policy, issuer_frame=issuer_frame,
        producer=producer, direct=direct, now=now, root=root, verify=verify, proof_reader=None,
    )


def _compare_baseline_predecessors(store, baseline_gate, selected_baseline, baseline, selected, observed, *, gate,
                                   applicability, policy, predecessor, evidence, current_applicability, current_policy,
                                   issuer_frame, producer, direct, now, root, verify, proof_reader):
    checked = _compare_current_lock(
        store, baseline_gate, selected_baseline, baseline, selected, observed, gate=gate,
        applicability=applicability, policy=policy, predecessor=predecessor, evidence=evidence,
        current_applicability=current_applicability, current_policy=current_policy, issuer_frame=issuer_frame,
        producer=producer, now=now, root=root, verify=verify, proof_reader=proof_reader,
    )
    if checked.state != 'revalidated':
        return checked
    if (type(direct) is not BaselineArtifactInputs or not _valid_use(direct.selected, now)
            or not _valid_use(direct.observed, now) or direct.selected != direct.observed
            or type(direct.predecessor) is not ArtifactPredecessorInputs):
        return Result('unresolved', 'baseline-artifact-selection')

    source = direct.predecessor
    record = direct.observed
    use = record.use
    original = predecessor.observed
    if ((record.baseline_definition, record.baseline, use.lock, use.contract, use.reader, use.lineage) != (
            baseline_gate.definition.reference, baseline.reference, baseline.lock, baseline.contract,
            observed.reader, observed.lineage)
            or source.selected != use or source.observed != use):
        return Result('unresolved', 'baseline-artifact-binding')
    if (use.result, use.checkpoint) != (original.result, original.checkpoint):
        return Result('unresolved', 'baseline-artifact-result-composition')

    checked = _compare_current_artifact(
        source.store, selected_lock=source.lock, selected=source.selected, observed=source.observed,
        selected_issuer=source.selected_issuer, issuer=source.issuer, gate=source.gate,
        selected_assessment=source.selected_assessment, assessment=source.assessment,
        evidence=source.evidence, now=now, root=root, verify=verify, purpose=PURPOSE,
    )
    if checked.state != 'revalidated':
        return checked
    receipt = _read_artifact(source.store, use, now)
    original_receipt = _read_artifact(predecessor.store, original, now)
    lock_receipt = _read_lock(store, observed, now)
    if receipt is None or receipt != original_receipt or lock_receipt is None:
        return Result('unresolved', 'baseline-predecessor-current')
    candidate = receipt.change.candidate
    if record.issuer != candidate.issuer:
        return Result('unresolved', 'baseline-artifact-issuer')

    proof = Evidence(record.reference, 'baseline-artifact-result-use', candidate.issuer,
                     record.baseline_definition, record.baseline, candidate.assessment,
                     policy.observed.execution.scope)
    frame = direct.issuer_frame
    if (type(frame) is not VerificationFrame or not _request(frame.request)
            or frame.selected_evidence != proof or frame.observed_evidence != proof
            or (frame.request.reader, frame.request.lineage, frame.request.purpose) != (
                observed.reader, observed.lineage, PURPOSE)):
        return Result('unresolved', 'baseline-artifact-issuer-proof')
    checked = verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence,
        frame.cut, frame.tag, request=frame.request, expected_handling=frame.selected_handling,
        handling=frame.handling, expected_authorization=frame.selected_authorization,
        authorization=frame.authorization, now=now, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    if (_read_artifact(source.store, use, now) != receipt
            or _read_artifact(predecessor.store, original, now) != original_receipt
            or _read_lock(store, observed, now) != lock_receipt):
        return Result('unresolved', 'baseline-predecessor-changed')
    lock_frames = (applicability.frames + policy.frames + predecessor.evidence.frames + evidence.frames
                   + current_applicability.frames + current_policy.frames + (issuer_frame,))
    direct_frames = source.evidence.frames + (frame,)
    prior_records = (
        baseline, baseline_gate.definition, gate.definition, observed,
        lock_receipt.change, receipt.change, original, predecessor.issuer, source.issuer,
        predecessor.gate.definition, predecessor.gate.applicability, predecessor.assessment,
        source.gate.definition, source.gate.applicability, source.assessment,
        applicability.observed, applicability.rule_cut, policy.observed,
        current_applicability.observed, current_applicability.rule_cut, current_policy.observed,
        evidence.manifest, evidence.bundle, predecessor.evidence.manifest, predecessor.evidence.bundle,
        source.evidence.manifest, source.evidence.bundle, lock_frames,
    )
    # The direct proof intentionally names the new use record as its artifact.
    # Its other context and trust references must still be distinct from new access records.
    direct_context = tuple((item.policy, item.cut, item.request.reader, item.request.lineage,
                            item.request.environment, item.request.verification, item.authorization.policy,
                            item.selected_evidence.issuer, item.selected_evidence.definition,
                            item.selected_evidence.subject, item.selected_evidence.execution)
                           for item in direct_frames)
    prior_versions = set(_reference_versions((prior_records, direct_context)))
    # Different use records cannot assign new content or purposes to an existing version.
    direct_refs = (record.reference, use.observation, use.authorization, *_access_refs(direct_frames))
    direct_versions = {_version(ref) for ref in direct_refs}
    if len(direct_versions) != len(direct_refs) or direct_versions.intersection(prior_versions):
        return Result('unresolved', 'baseline-artifact-use-version-conflict')
    if any(_read_policy(item.store, item.policy, item.request, now) is None for item in lock_frames + direct_frames):
        return Result('unresolved', 'baseline-predecessor-trust-changed')
    return Result('revalidated', 'baseline-predecessors-fixture-only')
