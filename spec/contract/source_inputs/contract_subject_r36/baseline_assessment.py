"""Compare one complete bounded baseline assessment, including measured fixture values."""

from dataclasses import asdict, dataclass
from typing import Optional, Union

from evidence_trust_r36.authenticated_inline import VerificationFrame, verify_inline
from evidence_trust_r36.current_verification import _read_policy
from evidence_trust_r36.inline_closure import _valid_bundle, _valid_manifest
from evidence_trust_r36.model import Ref, Result, _ref

from .artifact_assessment import EvidenceInputs, _canonical
from .baseline_predecessors import (
    BaselineArtifactInputs, _access_refs, _references, _reference_versions, _compare_baseline_predecessors,
)
from .artifact_predecessor import _read as _read_artifact
from .dependency_lock_predecessor import (
    BaselineRevision, UseObservation, _baseline, _consistent_versions, _read as _read_lock,
)
from .dependency_lock_result_store import LockResultStore
from .gate_policy import DefinitionInputs, _tick, _version
from .gate_result_binding import (
    ApplicabilityInputs, PolicyInputs, ResultBinding, _compare_result_binding,
)
from .gate_result_closure import ArtifactPredecessorInputs
from .gate_result_verdicts import ObligationVerdict, _candidate
from .subject import digest_bytes


READ_PURPOSE = 'baseline-assessment-evidence'


AREAS = {
    'conformance': 'components',
    'resource': 'resources-errors-cleanup',
    'error': 'resources-errors-cleanup',
    'cleanup': 'resources-errors-cleanup',
    'dependency': 'dependency-consumption',
}


@dataclass(frozen=True)
class CheckValue:
    target: Ref
    value: Union[str, int, Ref, None]


@dataclass(frozen=True)
class DependencyExpectation:
    dependencies: tuple


@dataclass(frozen=True)
class Predicate:
    reference: Ref
    baseline: Ref
    component: Ref
    kind: str
    expected: Union[tuple, DependencyExpectation]


@dataclass(frozen=True)
class BuildRun:
    reference: Ref
    baseline: Ref
    component: Ref
    contract: Ref
    lock: Ref
    completed_at: int
    consumed: Optional[tuple]
    output: Optional[Ref]


@dataclass(frozen=True)
class Measurement:
    predicate: Ref
    values: tuple


@dataclass(frozen=True)
class BaselineClosure:
    reference: Ref
    binding: Ref
    contract_result: Ref
    lock_result: Ref
    manifest: Ref
    bundle: Ref


@dataclass(frozen=True)
class BaselinePredecessorInputs:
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
    direct: BaselineArtifactInputs


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-baseline-assessment-fixture-v1',
                                    'kind': type(record).__name__, 'content': content}))


def _distinct_refs(values):
    return (type(values) is tuple and all(_ref(value) for value in values)
            and len({(value.owner, value.identity) for value in values}) == len(values))


def _valid_value(kind, value, *, expected):
    if value is None:
        return not expected
    if kind == 'conformance':
        return type(value) is str and value in (('passed',) if expected else ('passed', 'failed'))
    if kind == 'cleanup':
        return type(value) is str and value in (('released',) if expected else ('released', 'retained'))
    if kind == 'resource':
        return _tick(value)
    return kind == 'error' and _ref(value)


def _values(kind, values, *, expected):
    return (type(values) is tuple and 0 < len(values) <= 32
            and all(type(row) is CheckValue and _ref(row.target) and _valid_value(kind, row.value, expected=expected)
                    for row in values)
            and _distinct_refs(tuple(row.target for row in values)))


def _predicate(value):
    if (type(value) is not Predicate or not all(_ref(ref) for ref in (
            value.reference, value.baseline, value.component)) or type(value.kind) is not str or value.kind not in AREAS):
        return False
    if value.kind == 'dependency':
        if (type(value.expected) is not DependencyExpectation
                or not _distinct_refs(value.expected.dependencies) or len(value.expected.dependencies) > 64):
            return False
    elif not _values(value.kind, value.expected, expected=True):
        return False
    return value.reference.digest == content_digest(value)


def _closure(value):
    return (type(value) is BaselineClosure and all(_ref(ref) for ref in (
        value.reference, value.binding, value.contract_result, value.lock_result, value.manifest, value.bundle))
        and value.reference.owner == value.binding.owner and value.reference.digest == content_digest(value))


def measurement_bytes(execution, obligation, predicate, measurement, producer, completed_at):
    """Canonical bytes authenticated for the exact required predicate and execution."""
    return _canonical({
        'profile': 'r36-baseline-measurement-fixture-v1',
        'execution': asdict(execution.reference),
        'obligation': obligation.identity,
        'predicate': asdict(predicate.reference),
        'evidence_rule': asdict(obligation.evidence_rule),
        'producer': asdict(producer),
        'completed_at': completed_at,
        'measurement_digest': digest_bytes(_canonical(asdict(measurement))),
    })


def _aggregate(outcomes):
    if 'failed' in outcomes:
        return 'failed'
    if 'unresolved' in outcomes:
        return 'unresolved'
    return 'passed'


def _value_outcome(kind, expected, observed):
    if observed is None:
        return 'unresolved'
    matches = observed <= expected if kind == 'resource' else observed == expected
    return 'passed' if matches else 'failed'


def _dependency_outcome(predicate, runs, baseline, component, use, completed_at):
    repetitions = use.policy.repetitions
    if not 2 <= repetitions <= 32 or len(runs) != repetitions:
        return None
    if not all(type(run) is BuildRun and all(_ref(ref) for ref in (
            run.reference, run.baseline, run.component, run.contract, run.lock))
            and _tick(run.completed_at) and use.execution.starts_at <= run.completed_at <= completed_at
            and (run.baseline, run.component, run.contract, run.lock) == (
                baseline.reference, component.reference, baseline.contract, baseline.lock)
            and (run.consumed is None or _distinct_refs(run.consumed) and len(run.consumed) <= 64)
            and (run.output is None or _ref(run.output))
            and run.reference.digest == content_digest(run) for run in runs):
        return None
    if not _distinct_refs(tuple(run.reference for run in runs)):
        return None
    outcomes = []
    for run in runs:
        outcomes.append(_value_outcome('dependency', frozenset(predicate.expected.dependencies),
                                       None if run.consumed is None else frozenset(run.consumed)))
        outcomes.append(_value_outcome('dependency', component.build_output, run.output))
    return _aggregate(outcomes)


def _measurement_outcome(predicate, measurement, baseline, component, use, completed_at):
    if (type(measurement) is not Measurement or measurement.predicate != predicate.reference
            or type(measurement.values) is not tuple):
        return None
    if predicate.kind == 'dependency':
        return _dependency_outcome(predicate, measurement.values, baseline, component, use, completed_at)
    if (not _values(predicate.kind, measurement.values, expected=False)
            or tuple(row.target for row in predicate.expected) != tuple(row.target for row in measurement.values)):
        return None
    return _aggregate(tuple(_value_outcome(predicate.kind, expected.value, observed.value)
                            for expected, observed in zip(predicate.expected, measurement.values)))


def _predecessor_receipts(previous, now):
    lock_receipt = _read_lock(previous.store, previous.observed, now)
    contract_receipt = _read_artifact(previous.predecessor.store, previous.predecessor.observed, now)
    direct_receipt = _read_artifact(previous.direct.predecessor.store, previous.direct.observed.use, now)
    if lock_receipt is None or contract_receipt is None or direct_receipt != contract_receipt:
        return None
    return lock_receipt, contract_receipt


def compare_baseline_assessment(gate, selected_baseline, baseline, selected, observed, closure, binding,
                                applicability, policy, predicates, measurements, evidence, predecessors, *,
                                producer, reader, lineage, now, root, verify):
    """Verify a bounded, unissued baseline result candidate and all its required inputs."""
    return _compare_baseline_assessment(
        gate, selected_baseline, baseline, selected, observed, closure, binding, applicability, policy,
        predicates, measurements, evidence, predecessors, producer=producer, result_issuer=reader,
        reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify,
    )


def _compare_baseline_assessment(gate, selected_baseline, baseline, selected, observed, closure, binding,
                                 applicability, policy, predicates, measurements, evidence, predecessors, *,
                                 producer, result_issuer, reader, lineage, evaluation_at, now, root, verify):
    if (type(baseline) is not BaselineRevision or not _baseline(baseline)
            or type(selected_baseline) is not BaselineRevision or selected_baseline != baseline
            or type(gate) is not DefinitionInputs or type(predecessors) is not BaselinePredecessorInputs
            or type(evidence) is not EvidenceInputs or type(binding) is not ResultBinding
            or not _tick(now) or not _ref(reader) or not _ref(lineage)):
        return Result('unresolved', 'baseline-assessment-input')
    if (not _candidate(selected) or not _candidate(observed) or selected != observed or not _closure(closure)
            or not _ref(producer) or observed.producer != producer):
        return Result('unresolved', 'baseline-assessment-selection')

    checked = _compare_result_binding(gate, binding.subject, binding, binding, applicability, policy,
                                      result_issuer=result_issuer, reader=reader, lineage=lineage,
                                      evaluation_at=evaluation_at, now=now, root=root, verify=verify)
    if checked.state != 'revalidated':
        return checked
    definition = gate.definition
    if (definition.gate != 'ApplicationBaselineGate' or definition.contract != baseline.contract
            or binding.subject.reference != baseline.reference or observed.closure != closure.reference
            or closure.binding != binding.reference or observed.reference.owner != result_issuer.owner):
        return Result('unresolved', 'baseline-assessment-binding')

    use = policy.observed
    if not use.execution.starts_at <= observed.completed_at <= observed.valid_from <= evaluation_at <= now < observed.expires_at:
        return Result('unresolved', 'baseline-assessment-validity')
    obligations = definition.rules.obligations
    components = {component.reference: component for component in baseline.components}
    if (type(predicates) is not tuple or len(predicates) != len(obligations)
            or type(measurements) is not tuple or len(measurements) != len(obligations)
            or not all(_predicate(predicate) for predicate in predicates)
            or len({_version(predicate.reference) for predicate in predicates}) != len(predicates)):
        return Result('unresolved', 'baseline-assessment-predicates')
    required = {(component, kind) for component in components for kind in AREAS}
    covered = {(predicate.component, predicate.kind) for predicate in predicates}
    if len(predicates) != len(required) or covered != required:
        return Result('unresolved', 'baseline-assessment-predicate-coverage')

    manifest, bundle = evidence.manifest, evidence.bundle
    if not _valid_manifest(manifest) or not _valid_bundle(bundle):
        return Result('unresolved', 'baseline-assessment-evidence-input')
    evaluation = manifest.evaluation
    execution = use.execution
    if ((closure.manifest, closure.bundle) != (manifest.reference, bundle.reference)
            or (evaluation.definition, evaluation.subject, evaluation.execution, evaluation.scope) != (
                binding.definition, baseline.reference, execution.reference, execution.scope)
            or tuple(item.obligation for item in manifest.items) != tuple(row.identity for row in obligations)):
        return Result('unresolved', 'baseline-assessment-evidence-binding')

    if (type(evidence.frames) is not tuple or any(
            type(frame) is not VerificationFrame or getattr(frame.request, 'purpose', None) != READ_PURPOSE
            for frame in evidence.frames)):
        return Result('unresolved', 'baseline-assessment-evidence-purpose')
    checked = verify_inline(evidence.selected_manifest, manifest, evidence.selected_bundle, bundle,
                            evidence.payloads, evidence.frames, reader=reader, lineage=lineage, now=now, verify=verify)
    if checked.state != 'revalidated':
        return checked

    verdicts = []
    for obligation, predicate, measurement, item, payload in zip(
            obligations, predicates, measurements, manifest.items, evidence.payloads):
        if ((predicate.reference, predicate.baseline, AREAS[predicate.kind]) != (
                obligation.predicate, baseline.reference, obligation.area)
                or (item.producer, item.execution, item.evaluator, item.fixture, item.dependency) != (
                    producer, execution.reference, execution.evaluator, execution.fixture, baseline.lock)):
            return Result('unresolved', 'baseline-assessment-measurement-binding')
        outcome = _measurement_outcome(predicate, measurement, baseline, components[predicate.component],
                                       use, observed.completed_at)
        if outcome is None:
            return Result('unresolved', 'baseline-assessment-measurement')
        if payload.content != measurement_bytes(execution, obligation, predicate, measurement, producer,
                                                observed.completed_at):
            return Result('unresolved', 'baseline-assessment-measurement-content')
        verdicts.append(ObligationVerdict(obligation.identity, outcome, f'{predicate.kind}-{outcome}'))

    aggregate = _aggregate(tuple(verdict.outcome for verdict in verdicts))
    if (observed.verdicts, observed.outcome, observed.reason) != (
            tuple(verdicts), aggregate, f'baseline-{aggregate}'):
        return Result('unresolved', 'baseline-assessment-verdict')

    previous = predecessors
    checked = _compare_baseline_predecessors(
        previous.store, gate, selected_baseline, baseline, previous.selected, previous.observed, gate=previous.gate,
        applicability=previous.applicability, policy=previous.policy, predecessor=previous.predecessor,
        evidence=previous.evidence, current_applicability=previous.current_applicability,
        current_policy=previous.current_policy, issuer_frame=previous.issuer_frame, producer=previous.producer,
        direct=previous.direct, now=now, root=root, verify=verify, proof_reader=reader,
    )
    if checked.state != 'revalidated':
        return checked
    if ((closure.contract_result, closure.lock_result, reader, lineage) != (
            previous.direct.observed.use.result, previous.observed.result, previous.observed.reader,
            previous.observed.lineage)):
        return Result('unresolved', 'baseline-assessment-predecessor-binding')
    receipts = _predecessor_receipts(previous, now)
    if receipts is None:
        return Result('unresolved', 'baseline-assessment-predecessor-changed')
    lock_receipt, contract_receipt = receipts
    own_frames = applicability.frames + policy.frames + evidence.frames
    new_records = (
        binding.reference, closure.reference, observed.reference, applicability.observed.reference,
        applicability.rule_cut.reference, use.policy.reference, use.selection.reference,
        use.current.reference, execution.reference, manifest.reference, bundle.reference,
        *(item.reference for item in manifest.items), *(predicate.reference for predicate in predicates),
        *(run.reference for predicate, measurement in zip(predicates, measurements)
          if predicate.kind == 'dependency' for run in measurement.values),
        *_access_refs(own_frames),
    )
    # The measurement, result and proof access records belong to this assessment.
    # They cannot reassign a selected predecessor's or baseline component's version.
    versions = {_version(reference) for reference in new_records}
    prior_records = (baseline, previous, lock_receipt.change, contract_receipt.change)
    prior_versions = set(_reference_versions(prior_records))
    own_records = (baseline, definition, binding, observed, closure, applicability.observed,
                   applicability.rule_cut, use, predicates, measurements, manifest, bundle, own_frames)
    if (len(versions) != len(new_records) or versions.intersection(prior_versions)
            or not _consistent_versions(_references((prior_records, own_records)))):
        return Result('unresolved', 'baseline-assessment-version-conflict')
    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None for frame in own_frames):
        return Result('unresolved', 'baseline-assessment-trust-changed')
    return Result('revalidated', 'baseline-assessment-fixture-only')
