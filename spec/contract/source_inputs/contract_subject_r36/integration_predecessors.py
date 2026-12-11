"""Independently verify the three exact current integration predecessor results."""

from dataclasses import dataclass

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, Result

from .artifact_assessment import EvidenceInputs
from .artifact_predecessor import _compare_current_artifact, _read as _read_artifact
from .baseline_assessment import BaselinePredecessorInputs, _predecessor_receipts
from .baseline_predecessors import _access_refs, _references, _reference_versions
from .baseline_result_store import BaselineResultStore
from .baseline_result_use import UseObservation, _use, compare_current_baseline
from .dependency_lock_predecessor import _consistent_versions, _read, _revalidate_lock_receipt
from .dependency_lock_result_store import LockResultStore
from .gate_policy import DefinitionInputs, _version
from .gate_result_binding import ApplicabilityInputs, PolicyInputs
from .gate_result_closure import ArtifactPredecessorInputs


LOCK_PURPOSE = 'integration-lock-predecessor'
CONTRACT_PURPOSE = 'integration-contract-predecessor'


@dataclass(frozen=True)
class BaselineInputs:
    store: BaselineResultStore
    selected: UseObservation
    observed: UseObservation
    gate: DefinitionInputs
    applicability: ApplicabilityInputs
    policy: PolicyInputs
    predicates: tuple
    measurements: tuple
    evidence: EvidenceInputs
    predecessors: BaselinePredecessorInputs
    current_applicability: ApplicabilityInputs
    current_policy: PolicyInputs
    issuer_frame: VerificationFrame
    producer: Ref


@dataclass(frozen=True)
class LockInputs:
    store: LockResultStore
    selected: UseObservation
    observed: UseObservation
    gate: DefinitionInputs
    applicability: ApplicabilityInputs
    policy: PolicyInputs
    predecessor: ArtifactPredecessorInputs
    evidence: EvidenceInputs
    current_applicability: ApplicabilityInputs
    current_policy: PolicyInputs
    issuer_frame: VerificationFrame
    producer: Ref


@dataclass(frozen=True)
class ContractInputs:
    selected: UseObservation
    observed: UseObservation
    source: ArtifactPredecessorInputs
    issuer_frame: VerificationFrame


def _lock_frames(source):
    return (source.applicability.frames + source.policy.frames + source.predecessor.evidence.frames
            + source.evidence.frames + source.current_applicability.frames + source.current_policy.frames
            + (source.issuer_frame,))


def _baseline_frames(source):
    previous = source.predecessors
    return (source.applicability.frames + source.policy.frames + source.evidence.frames
            + source.current_applicability.frames + source.current_policy.frames + (source.issuer_frame,)
            + _lock_frames(previous) + previous.direct.predecessor.evidence.frames + (previous.direct.issuer_frame,))


def _all_frames(baseline_input, lock_input, contract_input):
    return (_baseline_frames(baseline_input) + _lock_frames(lock_input)
            + contract_input.source.evidence.frames + (contract_input.issuer_frame,))


def _read_results(baseline_input, lock_input, contract_input, now):
    baseline_receipt = _read(baseline_input.store, baseline_input.observed, now)
    lock_receipt = _read(lock_input.store, lock_input.observed, now)
    contract_receipt = _read_artifact(contract_input.source.store, contract_input.source.observed, now)
    nested = _predecessor_receipts(baseline_input.predecessors, now)
    lock_contract = _read_artifact(lock_input.predecessor.store, lock_input.predecessor.observed, now)
    if (baseline_receipt is None or lock_receipt is None or contract_receipt is None
            or nested != (lock_receipt, contract_receipt) or lock_contract != contract_receipt):
        return None
    return contract_receipt, lock_receipt, baseline_receipt


def _same_use(source, expected, now):
    use = source.observed
    return (_use(source.selected, now) and _use(use, now) and source.selected == use
            and (use.definition, use.integration, use.baseline, use.contract, use.lock, use.reader, use.lineage) ==
            (expected.definition, expected.integration, expected.baseline, expected.contract, expected.lock,
             expected.reader, expected.lineage))


def _issuer(source, receipt, purpose, scope, *, now, verify):
    use = source.observed
    candidate = receipt.change.candidate
    frame = source.issuer_frame
    proof = Evidence(use.reference, purpose, candidate.issuer, use.definition,
                     use.integration, candidate.assessment, scope)
    if (use.issuer != candidate.issuer or type(frame) is not VerificationFrame or not _request(frame.request)
            or frame.selected_evidence != proof or frame.observed_evidence != proof
            or (frame.request.reader, frame.request.lineage, frame.request.purpose) != (
                use.reader, use.lineage, purpose)):
        return Result('unresolved', 'integration-predecessor-issuer-proof')
    return verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence,
        frame.cut, frame.tag, request=frame.request, expected_handling=frame.selected_handling,
        handling=frame.handling, expected_authorization=frame.selected_authorization,
        authorization=frame.authorization, now=now, verify=verify,
    )


def compare_integration_predecessors(gate, selected_integration, integration, selected_baseline, baseline,
                                     baseline_input, lock_input, contract_input, *, now, root, verify):
    """Check each independently selected positive predecessor, with separate current proof access."""
    if (type(baseline_input) is not BaselineInputs or type(lock_input) is not LockInputs
            or type(contract_input) is not ContractInputs or type(lock_input.store) is not LockResultStore
            or type(lock_input.predecessor) is not ArtifactPredecessorInputs
            or type(contract_input.source) is not ArtifactPredecessorInputs
            or type(lock_input.gate) is not DefinitionInputs or type(lock_input.evidence) is not EvidenceInputs):
        return Result('unresolved', 'integration-predecessor-input')

    source = baseline_input
    checked = compare_current_baseline(
        source.store, gate, selected_integration, integration, selected_baseline, baseline,
        source.selected, source.observed, gate=source.gate, applicability=source.applicability,
        policy=source.policy, predicates=source.predicates, measurements=source.measurements,
        evidence=source.evidence, predecessors=source.predecessors, current_applicability=source.current_applicability,
        current_policy=source.current_policy, issuer_frame=source.issuer_frame, producer=source.producer,
        now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    expected = source.observed
    if not _same_use(lock_input, expected, now) or not _same_use(contract_input, expected, now):
        return Result('unresolved', 'integration-predecessor-binding')
    reader, lineage = expected.reader, expected.lineage
    prior = source.predecessors
    lock_use, contract_use = lock_input.observed, contract_input.observed
    if ((lock_use.result, lock_use.checkpoint) != (prior.observed.result, prior.observed.checkpoint)
            or (contract_use.result, contract_use.checkpoint) != (
                prior.direct.observed.use.result, prior.direct.observed.use.checkpoint)):
        return Result('unresolved', 'integration-predecessor-result-composition')

    # The directly selected lock has its own evidence access and an independently checked
    # Contract predecessor. The common checker retains original issuance-time semantics.
    lock_receipt = _read(lock_input.store, lock_use, now)
    if (lock_receipt is None or lock_receipt.change.candidate.verdict.outcome != 'passed'
            or lock_receipt.change.candidate.subject != baseline.lock):
        return Result('unresolved', 'integration-lock-current')
    if (type(lock_input.evidence.frames) is not tuple or any(
            type(frame) is not VerificationFrame or not _request(frame.request)
            or frame.request.purpose != LOCK_PURPOSE for frame in lock_input.evidence.frames)):
        return Result('unresolved', 'integration-lock-evidence-purpose')
    checked = _revalidate_lock_receipt(
        lock_receipt, baseline, expected.definition, lock_input.gate, lock_input.applicability, lock_input.policy,
        lock_input.predecessor, lock_input.evidence, lock_input.current_applicability, lock_input.current_policy,
        producer=lock_input.producer, reader=reader, lineage=lineage, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    checked = _issuer(lock_input, lock_receipt, LOCK_PURPOSE, lock_input.policy.observed.execution.scope,
                      now=now, verify=verify)
    if checked.state != 'revalidated':
        return checked

    artifact = contract_input.source
    use = artifact.observed
    if ((getattr(use, 'lock', None), getattr(use, 'contract', None), getattr(use, 'result', None),
         getattr(use, 'checkpoint', None), getattr(use, 'reader', None), getattr(use, 'lineage', None)) != (
            baseline.lock, baseline.contract, contract_use.result, contract_use.checkpoint, reader, lineage)):
        return Result('unresolved', 'integration-contract-binding')
    checked = _compare_current_artifact(
        artifact.store, selected_lock=artifact.lock, selected=artifact.selected, observed=use,
        selected_issuer=artifact.selected_issuer, issuer=artifact.issuer, gate=artifact.gate,
        selected_assessment=artifact.selected_assessment, assessment=artifact.assessment, evidence=artifact.evidence,
        now=now, root=root, verify=verify, purpose=CONTRACT_PURPOSE,
    )
    if checked.state != 'revalidated':
        return checked
    contract_receipt = _read_artifact(artifact.store, use, now)
    if contract_receipt is None:
        return Result('unresolved', 'integration-contract-current')
    checked = _issuer(contract_input, contract_receipt, CONTRACT_PURPOSE, artifact.assessment.scope,
                      now=now, verify=verify)
    if checked.state != 'revalidated':
        return checked

    receipts = _read_results(source, lock_input, contract_input, now)
    if receipts is None or receipts[:2] != (contract_receipt, lock_receipt):
        return Result('unresolved', 'integration-predecessor-changed')
    old = (integration, baseline, gate, source, *(receipt.change for receipt in receipts))
    direct_frames = _lock_frames(lock_input) + artifact.evidence.frames + (contract_input.issuer_frame,)
    new_refs = (lock_use.reference, contract_use.reference, lock_input.predecessor.observed.observation,
                lock_input.predecessor.observed.authorization, use.observation, use.authorization,
                *_access_refs(direct_frames))
    versions = {_version(ref) for ref in new_refs}
    if (len(versions) != len(new_refs) or versions.intersection(_reference_versions(old))
            or not _consistent_versions(_references((old, lock_input, contract_input)))):
        return Result('unresolved', 'integration-predecessor-version-conflict')

    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None
           for frame in _all_frames(source, lock_input, contract_input)):
        return Result('unresolved', 'integration-predecessor-trust-changed')
    return Result('revalidated', 'integration-predecessors-fixture-only')
