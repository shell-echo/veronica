"""Compare a dependency-lock result fixture with its predecessor and inline evidence."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.authenticated_inline import verify_inline
from evidence_trust_r36.current_verification import _read_policy
from evidence_trust_r36.inline_closure import _valid_bundle, _valid_manifest
from evidence_trust_r36.model import Ref, Result, _ref

from .artifact_assessment import Assessment, EvidenceInputs, GateInputs, _canonical
from .artifact_predecessor import LockBinding, UseObservation, _read, compare_current_predecessor
from .artifact_result import IssuerObservation
from .artifact_result_store import ResultStore
from .gate_policy import DefinitionInputs, _tick
from .gate_result_binding import _compare_result_binding
from .subject import digest_bytes


@dataclass(frozen=True)
class ArtifactPredecessorInputs:
    store: ResultStore
    lock: LockBinding
    selected: UseObservation
    observed: UseObservation
    selected_issuer: IssuerObservation
    issuer: IssuerObservation
    gate: GateInputs
    selected_assessment: Assessment
    assessment: Assessment
    evidence: EvidenceInputs


@dataclass(frozen=True)
class ResultClosure:
    reference: Ref
    binding: Ref
    predecessor: Ref
    manifest: Ref
    bundle: Ref


def closure_digest(closure):
    content = asdict(closure)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-gate-result-inline-closure-fixture-v1', 'content': content}))


def _closure(value):
    return (type(value) is ResultClosure and all(_ref(ref) for ref in (
            value.reference, value.binding, value.predecessor, value.manifest, value.bundle))
            and value.reference.owner == value.binding.owner and value.reference.digest == closure_digest(value))


def compare_result_closure(gate, subject, selected, observed, binding, applicability, policy, predecessor, evidence, *,
                           reader, lineage, now, root, verify):
    """Resolve the exact local predecessor and one inline item per selected obligation."""
    return _compare_result_closure(gate, subject, selected, observed, binding, applicability, policy, predecessor,
                                    evidence, result_issuer=reader, reader=reader, lineage=lineage,
                                    evaluation_at=now, now=now, root=root, verify=verify)


def _compare_result_closure(gate, subject, selected, observed, binding, applicability, policy, predecessor, evidence, *,
                             result_issuer, reader, lineage, evaluation_at, now, root, verify):
    if (type(gate) is not DefinitionInputs or type(predecessor) is not ArtifactPredecessorInputs
            or type(evidence) is not EvidenceInputs or not _tick(now)):
        return Result('unresolved', 'gate-result-closure-inputs')
    if not _closure(selected) or not _closure(observed) or selected != observed:
        return Result('unresolved', 'gate-result-closure-selection')

    checked = _compare_result_binding(gate, subject, binding, binding, applicability, policy,
                                      result_issuer=result_issuer, reader=reader, lineage=lineage,
                                      evaluation_at=evaluation_at, now=now, root=root, verify=verify)
    if checked.state != 'revalidated':
        return checked
    definition = gate.definition
    if definition.gate != 'ApplicationDependencyLockGate':
        return Result('unresolved', 'gate-result-closure-branch')
    if observed.binding != binding.reference:
        return Result('unresolved', 'gate-result-closure-binding')

    use = predecessor.observed
    if (type(use) is not UseObservation or (use.lock, use.contract, use.result, use.reader, use.lineage) != (
            subject.reference, definition.contract, observed.predecessor, reader, lineage)):
        return Result('unresolved', 'gate-result-closure-predecessor-binding')
    checked = compare_current_predecessor(
        predecessor.store, selected_lock=predecessor.lock, selected=predecessor.selected, observed=use,
        selected_issuer=predecessor.selected_issuer, issuer=predecessor.issuer, gate=predecessor.gate,
        selected_assessment=predecessor.selected_assessment, assessment=predecessor.assessment,
        evidence=predecessor.evidence, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked

    manifest, bundle = evidence.manifest, evidence.bundle
    if not _valid_manifest(manifest) or not _valid_bundle(bundle):
        return Result('unresolved', 'gate-result-closure-evidence-inputs')
    if (observed.manifest, observed.bundle) != (manifest.reference, bundle.reference):
        return Result('unresolved', 'gate-result-closure-evidence-binding')
    execution = policy.observed.execution
    evaluation = manifest.evaluation
    if (evaluation.definition, evaluation.subject, evaluation.execution, evaluation.scope) != (
            binding.definition, subject.reference, execution.reference, execution.scope):
        return Result('unresolved', 'gate-result-closure-evidence-context')
    if tuple(item.obligation for item in manifest.items) != tuple(row.identity for row in definition.rules.obligations):
        return Result('unresolved', 'gate-result-closure-obligation-coverage')
    if any((item.execution, item.evaluator, item.fixture) != (execution.reference, execution.evaluator, execution.fixture)
           for item in manifest.items):
        return Result('unresolved', 'gate-result-closure-item-binding')

    checked = verify_inline(evidence.selected_manifest, manifest, evidence.selected_bundle, bundle,
                            evidence.payloads, evidence.frames, reader=reader, lineage=lineage, now=now, verify=verify)
    if checked.state != 'revalidated':
        return checked
    if _read(predecessor.store, use, now) is None:
        return Result('unresolved', 'gate-result-closure-predecessor-changed')
    frames = applicability.frames + policy.frames + predecessor.evidence.frames + evidence.frames
    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None for frame in frames):
        return Result('unresolved', 'gate-result-closure-trust-changed')
    return Result('revalidated', 'gate-result-closure-fixture-only')
