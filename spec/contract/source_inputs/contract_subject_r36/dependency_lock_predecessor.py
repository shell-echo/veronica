"""Revalidate a local dependency-lock result for one selected baseline fixture."""

from dataclasses import asdict, dataclass
import sqlite3

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, Result, _ref, _window

from .artifact_assessment import _canonical
from .artifact_predecessor import _read as _read_artifact
from .artifact_result_store import _checkpoint
from .dependency_lock_result_store import LockResultStore
from .gate_applicability import _compare_applicability, _SUBJECT_OWNER
from .gate_definition import compare_definition
from .gate_policy import DefinitionInputs, _compare_policy_use, _tick, _version, TICK_LIMIT
from .gate_result_binding import ApplicabilityInputs, PolicyInputs
from .gate_result_verdicts import _compare_verdict_candidate
from .subject import digest_bytes


PURPOSE = 'baseline-dependency-lock-predecessor'


@dataclass(frozen=True)
class BaselineBinding:
    reference: Ref
    contract: Ref
    lock: Ref


@dataclass(frozen=True)
class ComponentBinding:
    reference: Ref
    implementation: Ref
    build_output: Ref


@dataclass(frozen=True)
class BaselineRevision:
    reference: Ref
    contract: Ref
    lock: Ref
    implementation: Ref
    build_output: Ref
    operating_profile: Ref
    components: tuple


@dataclass(frozen=True)
class UseObservation:
    reference: Ref
    issuer: Ref
    definition: Ref
    baseline: Ref
    lock: Ref
    result: Ref
    checkpoint: str
    reader: Ref
    lineage: Ref
    status: str
    observed_at: int
    expires_at: int


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-lock-predecessor-use-fixture-v1',
                                    'kind': type(record).__name__, 'content': content}))


def _baseline(value):
    if (type(value) not in (BaselineBinding, BaselineRevision)
            or not all(_ref(ref) for ref in (value.reference, value.contract, value.lock))
            or value.reference.owner != _SUBJECT_OWNER['ApplicationBaselineRevision']
            or value.lock.owner != _SUBJECT_OWNER['ApplicationDependencyLockRevision']):
        return False
    if type(value) is BaselineRevision:
        if (value.contract.owner != _SUBJECT_OWNER['ContractRevision']
                or not all(_ref(ref) for ref in (value.implementation, value.build_output, value.operating_profile))
                or type(value.components) is not tuple or not 0 < len(value.components) <= 6
                or not all(type(component) is ComponentBinding and all(_ref(ref) for ref in (
                    component.reference, component.implementation, component.build_output))
                           for component in value.components)
                or len({(component.reference.owner, component.reference.identity)
                        for component in value.components}) != len(value.components)):
            return False
    return value.reference.digest == content_digest(value)


def _use(value, now):
    return (type(value) is UseObservation and all(_ref(ref) for ref in (
            value.reference, value.issuer, value.definition, value.baseline, value.lock, value.result,
            value.reader, value.lineage)) and _checkpoint(value.checkpoint)
            and value.reference.owner == value.issuer.owner
            and type(value.status) is str and value.status == 'authorized-current'
            and _window(value.observed_at, value.expires_at) and value.expires_at < TICK_LIMIT
            and value.observed_at == now and value.reference.digest == content_digest(value))


def _read(store, use, now):
    try:
        return store.read_current(expected_result=use.result, expected_checkpoint=use.checkpoint, now=now)
    except (OSError, ValueError, sqlite3.Error, AttributeError):
        return None


def _consistent_versions(references):
    versions = {}
    for reference in references:
        previous = versions.setdefault(_version(reference), reference.digest)
        if previous != reference.digest:
            return False
    return True


def compare_current_lock(store, baseline_gate, selected_baseline, baseline, selected, observed, *, gate,
                         applicability, policy, predecessor, evidence, current_applicability, current_policy,
                         issuer_frame, producer, now, root, verify):
    """Compare the original result and the independent current source observations."""
    return _compare_current_lock(
        store, baseline_gate, selected_baseline, baseline, selected, observed, gate=gate,
        applicability=applicability, policy=policy, predecessor=predecessor, evidence=evidence,
        current_applicability=current_applicability, current_policy=current_policy, issuer_frame=issuer_frame,
        producer=producer, now=now, root=root, verify=verify, proof_reader=None,
    )


def _compare_current_lock(store, baseline_gate, selected_baseline, baseline, selected, observed, *, gate,
                          applicability, policy, predecessor, evidence, current_applicability, current_policy,
                          issuer_frame, producer, now, root, verify, proof_reader):
    if (type(store) is not LockResultStore or not _tick(now) or not _use(selected, now) or not _use(observed, now)
            or selected != observed or not _baseline(selected_baseline) or not _baseline(baseline)
            or selected_baseline != baseline or type(baseline_gate) is not DefinitionInputs
            or type(gate) is not DefinitionInputs):
        return Result('unresolved', 'lock-predecessor-selection')
    definition = baseline_gate.definition
    checked = compare_definition(baseline_gate.selected, definition, baseline_gate.rules,
                                 baseline_gate.selected_contract, baseline_gate.contract, baseline_gate.members, root=root)
    if checked.state != 'revalidated':
        return checked
    if (definition.gate != 'ApplicationBaselineGate' or definition.contract != baseline.contract
            or (observed.definition, observed.baseline, observed.lock, observed.reader) != (
                definition.reference, baseline.reference, baseline.lock,
                definition.rules.result_issuer if proof_reader is None else proof_reader)):
        return Result('unresolved', 'lock-predecessor-baseline-binding')
    receipt = _read(store, observed, now)
    if receipt is None:
        return Result('unresolved', 'lock-predecessor-local-current')
    candidate = receipt.change.candidate
    if candidate.verdict.outcome != 'passed':
        return Result('unresolved', 'lock-predecessor-outcome')
    if (candidate.subject, candidate.issuer) != (baseline.lock, observed.issuer):
        return Result('unresolved', 'lock-predecessor-result-binding')
    reader, lineage = observed.reader, observed.lineage
    checked = _revalidate_lock_receipt(
        receipt, baseline, definition.reference, gate, applicability, policy, predecessor, evidence,
        current_applicability, current_policy, producer=producer, reader=reader, lineage=lineage,
        now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    current = current_policy.observed

    issuer_evidence = Evidence(observed.reference, 'lock-result-use', candidate.issuer, definition.reference,
                               baseline.reference, candidate.assessment, current.execution.scope)
    if (type(issuer_frame) is not VerificationFrame or not _request(issuer_frame.request)
            or issuer_frame.selected_evidence != issuer_evidence or issuer_frame.observed_evidence != issuer_evidence
            or (issuer_frame.request.reader, issuer_frame.request.lineage, issuer_frame.request.purpose) != (
                reader, lineage, PURPOSE)):
        return Result('unresolved', 'lock-predecessor-issuer-proof')
    checked = verify_current(
        issuer_frame.store, issuer_frame.policy, issuer_frame.selected_evidence, issuer_frame.observed_evidence,
        issuer_frame.cut, issuer_frame.tag, request=issuer_frame.request, expected_handling=issuer_frame.selected_handling,
        handling=issuer_frame.handling, expected_authorization=issuer_frame.selected_authorization,
        authorization=issuer_frame.authorization, now=now, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked

    if _read(store, observed, now) != receipt or _read_artifact(predecessor.store, predecessor.observed, now) is None:
        return Result('unresolved', 'lock-predecessor-local-changed')
    frames = (applicability.frames + policy.frames + predecessor.evidence.frames + evidence.frames
              + current_applicability.frames + current_policy.frames + (issuer_frame,))
    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None for frame in frames):
        return Result('unresolved', 'lock-predecessor-trust-changed')
    return Result('revalidated', 'lock-predecessor-fixture-only')


def _revalidate_lock_receipt(receipt, baseline, consumer_definition, gate, applicability, policy, predecessor, evidence,
                             current_applicability, current_policy, *, producer, reader, lineage, now, root, verify):
    """Revalidate the exact original lock result and newly observed source inputs."""
    candidate = receipt.change.candidate
    subject = candidate.binding.subject

    checked = _compare_verdict_candidate(
        gate, subject, candidate.verdict, candidate.verdict, candidate.closure, candidate.binding,
        applicability, policy, predecessor, evidence, producer=producer, result_issuer=candidate.issuer,
        reader=reader, lineage=lineage, evaluation_at=receipt.change.observed_at, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    if gate.definition.contract != baseline.contract:
        return Result('unresolved', 'lock-predecessor-contract-binding')
    if type(current_applicability) is not ApplicabilityInputs or type(current_policy) is not PolicyInputs:
        return Result('unresolved', 'lock-predecessor-current-inputs')
    checked = _compare_applicability(
        gate, subject, current_applicability.selected, current_applicability.observed, current_applicability.rule_cut,
        issuer=applicability.issuer, rule_issuer=applicability.rule_issuer, frames=current_applicability.frames,
        result_issuer=candidate.issuer, reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    if ((current_applicability.issuer, current_applicability.rule_issuer, current_applicability.observed.scope) != (
            applicability.issuer, applicability.rule_issuer, applicability.observed.scope)
            or current_applicability.observed.rules != applicability.observed.rules):
        return Result('unresolved', 'lock-predecessor-applicability-drift')
    checked = _compare_policy_use(
        gate, current_policy.selected, current_policy.observed, policy_issuer=policy.issuer, frames=current_policy.frames,
        result_issuer=candidate.issuer, reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    original, current = policy.observed, current_policy.observed
    if (current_policy.issuer, current.policy, current.execution, current.selection) != (
            policy.issuer, original.policy, original.execution, original.selection):
        return Result('unresolved', 'lock-predecessor-policy-drift')
    references = (consumer_definition, candidate.definition, predecessor.observed.definition,
                  applicability.observed.reference, applicability.rule_cut.reference, original.selection.reference,
                  original.current.reference, current_applicability.observed.reference,
                  current_applicability.rule_cut.reference, current.current.reference)
    if not _consistent_versions(references):
        return Result('unresolved', 'lock-predecessor-version-conflict')

    return Result('revalidated', 'lock-predecessor-evidence-fixture-only')
