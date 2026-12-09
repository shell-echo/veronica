"""Compare eight selected r36 freeze predecessors in a bounded inline fixture."""

from dataclasses import asdict, dataclass
from typing import Optional, Union

from evidence_trust_r36.authenticated_inline import VerificationFrame, _matches, verify_inline
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, Result, _ref, _window

from .artifact_assessment import EvidenceInputs, _canonical
from .baseline_predecessors import _references
from .dependency_lock_predecessor import _consistent_versions
from .gate_applicability import _SUBJECT_OWNER
from .gate_definition import _FREEZE_INPUTS, compare_definition
from .gate_inputs import APPLICABILITY_OWNER
from .gate_policy import DefinitionInputs, Execution, _execution, _tick, content_digest
from .gate_result_verdicts import _verdict, verdict_bytes
from .subject import digest_bytes


READ_PURPOSE = 'kernel-freeze-predecessor-use'
DECISION_READ_PURPOSE = 'kernel-freeze-decision-use'
ASSESSMENT_PURPOSE = 'fixture-gate-assessment'
DECLARATION_OWNER = 'Capability Governance Authority'
FREEZE_DECISION_OWNER = 'BP05 Kernel Freeze Authority'


@dataclass(frozen=True)
class TargetDeclaration:
    reference: Ref
    targets: tuple


@dataclass(frozen=True)
class EmptyQualification:
    reference: Ref
    declaration: TargetDeclaration


@dataclass(frozen=True)
class FirstBaseline:
    rule: Ref


@dataclass(frozen=True)
class KernelProjection:
    reference: Ref
    contract: Ref
    lock: Ref
    baseline: Ref
    integration: Ref
    qualification: EmptyQualification
    lock_scope: Ref
    baseline_scope: Ref
    integration_scope: Ref
    reliability_scope: Ref
    security_scope: Ref
    compatibility_scope: Ref
    supported_predecessor: Union[Ref, FirstBaseline]
    support_policy: Ref
    environment_classes: Ref


@dataclass(frozen=True)
class ResultObservation:
    reference: Ref
    execution: Execution
    scope: Ref
    predecessors: tuple
    manifest: Ref
    bundle: Ref
    verdicts: tuple
    outcome: str
    completed_at: int
    valid_from: int
    expires_at: int
    exclusion: Optional[Ref] = None


@dataclass(frozen=True)
class CurrentObservation:
    reference: Ref
    result: Ref
    observed_at: int
    expires_at: int
    state: str


@dataclass(frozen=True)
class EvidenceContext:
    environment: Ref
    dependency: Ref


@dataclass(frozen=True)
class MigrationExclusion:
    reference: Ref
    issuer: Ref
    rule: Ref
    definition: Ref
    subject: Ref
    execution: Ref
    obligations: tuple
    decision_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class ExclusionCurrent:
    reference: Ref
    decision: Ref
    observed_at: int
    expires_at: int
    state: str


@dataclass(frozen=True)
class ExclusionInput:
    selected: Ref
    issuer: Ref
    observed: MigrationExclusion
    frame: VerificationFrame
    selected_current: Ref
    current: ExclusionCurrent
    current_frame: VerificationFrame


@dataclass(frozen=True)
class PredecessorInput:
    gate: DefinitionInputs
    selected_result: Ref
    result: ResultObservation
    selected_current: Ref
    current: CurrentObservation
    result_frame: VerificationFrame
    current_frame: VerificationFrame
    context: EvidenceContext
    evidence: EvidenceInputs
    exclusion: Optional[ExclusionInput] = None


@dataclass(frozen=True)
class FreezeDecisionGateBinding:
    reference: Ref
    kernel: Ref
    predecessors: tuple
    freeze_result: Ref
    qualification: Ref


def observation_digest(record):
    profiles = {
        TargetDeclaration: 'target-declaration',
        EmptyQualification: 'empty-qualification',
        KernelProjection: 'kernel-projection',
        ResultObservation: 'result-observation',
        CurrentObservation: 'current-observation',
        MigrationExclusion: 'first-baseline-exclusion',
        ExclusionCurrent: 'first-baseline-exclusion-current',
        FreezeDecisionGateBinding: 'decision-gate-binding',
    }
    content = asdict(record)
    del content['reference']['digest']
    if type(record) is ResultObservation and record.exclusion is None:
        del content['exclusion']
    return digest_bytes(_canonical({'profile': f'r36-freeze-{profiles[type(record)]}-fixture-v1', 'content': content}))


def execution_scope(gate, scope, context):
    digest = digest_bytes(_canonical({'gate': gate, 'scope': asdict(scope), 'evidence': asdict(context)}))
    return 'freeze-scope-' + digest.removeprefix('sha256:')


def _bound_digest(record):
    return record.reference.digest == observation_digest(record)


def _owned(ref, branch):
    return _ref(ref) and ref.owner == _SUBJECT_OWNER[branch]


def _predecessor_relation(relation, kernel):
    if type(relation) is FirstBaseline:
        return _ref(relation.rule)
    return (_owned(relation, 'KernelBaselineRevision')
            and (relation.identity, relation.revision) != (kernel.identity, kernel.revision))


def _kernel(value):
    if type(value) is not KernelProjection or type(value.qualification) is not EmptyQualification:
        return False
    qualification = value.qualification
    declaration = qualification.declaration
    subjects = (value.contract, value.lock, value.baseline, value.integration, qualification.reference)
    return (
        _owned(value.reference, 'KernelBaselineRevision')
        and all(_owned(ref, rule.branch) for ref, rule in zip(subjects, _FREEZE_INPUTS[:5]))
        and _predecessor_relation(value.supported_predecessor, value.reference)
        and all(_ref(ref) for ref in (
            value.lock_scope, value.baseline_scope, value.integration_scope, value.reliability_scope,
            value.security_scope, value.compatibility_scope, value.support_policy, value.environment_classes))
        and type(declaration) is TargetDeclaration and _ref(declaration.reference)
        and declaration.reference.owner == DECLARATION_OWNER
        and type(declaration.targets) is tuple and declaration.targets == ()
        and _bound_digest(declaration) and _bound_digest(qualification) and _bound_digest(value)
    )


def _required_obligations(definition, first_baseline):
    return tuple(row for row in definition.rules.obligations if not first_baseline or row.exclusion != 'first-baseline')


def _exclusion_problem(source, definition, first_baseline, now):
    result = source.result
    evidence = source.exclusion
    if first_baseline is None:
        if evidence is not None or result.exclusion is not None:
            return 'freeze-predecessor-unexpected-exclusion'
        return None

    if type(evidence) is not ExclusionInput or type(evidence.observed) is not MigrationExclusion:
        return 'freeze-first-baseline-exclusion-required'
    record, current = evidence.observed, evidence.current
    if type(current) is not ExclusionCurrent:
        return 'freeze-first-baseline-exclusion-current-input'
    if not all(_ref(ref) for ref in (
        evidence.issuer, evidence.selected, record.reference, record.issuer, record.rule,
        record.definition, record.subject, record.execution, evidence.selected_current, current.reference, current.decision,
    )):
        return 'freeze-first-baseline-exclusion-input'
    if (type(record.obligations) is not tuple
            or not all(type(identity) is str for identity in record.obligations)
            or not all(_tick(tick) for tick in (record.decision_at, record.expires_at,
                                               current.observed_at, current.expires_at))
            or type(current.state) is not str or type(record.outcome) is not str):
        return 'freeze-first-baseline-exclusion-input'
    if (evidence.issuer.owner != APPLICABILITY_OWNER or record.issuer != evidence.issuer
            or record.reference.owner != evidence.issuer.owner or record.reference != evidence.selected
            or result.exclusion != record.reference or not _bound_digest(record)
            or current.reference.owner != evidence.issuer.owner or current.reference != evidence.selected_current
            or not _bound_digest(current)):
        return 'freeze-first-baseline-exclusion-selection'

    execution = result.execution
    if ((record.rule, record.definition, record.subject, record.execution) != (
            definition.rules.applicability, definition.reference, execution.subject, execution.reference)
            or record.rule != first_baseline.rule
            or current.decision != record.reference or len({(ref.owner, ref.identity) for ref in (
                record.rule, record.reference, current.reference
            )}) != 3):
        return 'freeze-first-baseline-exclusion-binding'
    if (current.state, record.outcome) != ('current', 'not-applicable') or not (
        record.decision_at < execution.starts_at <= now == current.observed_at
        < min(current.expires_at, record.expires_at)
    ):
        return 'freeze-first-baseline-exclusion-current'
    excluded = tuple(row.identity for row in definition.rules.obligations if row.exclusion == 'first-baseline')
    if not excluded or record.obligations != excluded:
        return 'freeze-first-baseline-exclusion-coverage'
    return None


def _observation_problem(source, definition, subject, scope, first_baseline, now):
    result, current = source.result, source.current
    if type(result) is not ResultObservation or type(current) is not CurrentObservation:
        return 'freeze-predecessor-observation-input'
    issuer = definition.rules.result_issuer
    if (not all(_ref(ref) for ref in (result.reference, current.reference, current.result, result.scope,
                                     result.manifest, result.bundle))
            or result.exclusion is not None and not _ref(result.exclusion)
            or type(result.predecessors) is not tuple or not all(_ref(ref) for ref in result.predecessors)
            or type(result.verdicts) is not tuple or not all(_verdict(verdict) for verdict in result.verdicts)
            or not _execution(result.execution) or not _tick(result.completed_at)
            or not _window(result.valid_from, result.expires_at) or not _tick(result.expires_at)
            or not _window(current.observed_at, current.expires_at) or not _tick(current.expires_at)
            or type(result.outcome) is not str or type(current.state) is not str):
        return 'freeze-predecessor-observation-input'
    if (not _ref(source.selected_result) or not _ref(source.selected_current)
            or (result.reference, current.reference) != (source.selected_result, source.selected_current)
            or (result.reference.owner, current.reference.owner) != (issuer.owner, issuer.owner)
            or not _bound_digest(result) or not _bound_digest(current)):
        return 'freeze-predecessor-observation-selection'

    execution = result.execution
    context = source.context
    if type(context) is not EvidenceContext or not all(_ref(ref) for ref in (context.environment, context.dependency)):
        return 'freeze-predecessor-evidence-context'
    if (result.scope != scope
            or (execution.definition, execution.subject, execution.branch, execution.evaluator,
                execution.fixture, execution.policy, execution.profile, execution.scope, execution.purpose) != (
                definition.reference, subject, definition.branch, definition.rules.evaluator,
                definition.rules.fixture, definition.rules.policy, definition.rules.profile,
                execution_scope(definition.gate, scope, context), ASSESSMENT_PURPOSE)
            or execution.reference.digest != content_digest(execution)):
        return 'freeze-predecessor-subject'
    if (current.result, current.state, result.outcome) != (result.reference, 'current', 'passed'):
        return 'freeze-predecessor-current-passed'
    if not execution.starts_at <= result.completed_at <= result.valid_from <= now < result.expires_at:
        return 'freeze-predecessor-validity'
    if not current.observed_at == now < current.expires_at:
        return 'freeze-predecessor-currentness'
    problem = _exclusion_problem(source, definition, first_baseline, now)
    if problem is not None:
        return problem
    required = _required_obligations(definition, first_baseline is not None)
    if (tuple(verdict.identity for verdict in result.verdicts) != tuple(row.identity for row in required)
            or any(verdict.outcome != 'passed' for verdict in result.verdicts)):
        return 'freeze-predecessor-verdicts'
    return None


def _proofs(source, definition, *, reader, lineage, now, read_purpose, verify):
    result, current, evidence = source.result, source.current, source.evidence
    execution = result.execution
    evaluation = Evaluation(definition.reference, execution.subject, execution.reference, execution.scope)
    if type(evidence) is not EvidenceInputs or type(evidence.frames) is not tuple:
        return Result('unresolved', 'freeze-predecessor-evidence-input')
    issuer = definition.rules.result_issuer
    observations = [(source.result_frame, 'freeze-result', result.reference, issuer),
                    (source.current_frame, 'freeze-current', current.reference, issuer)]
    if source.exclusion is not None:
        exclusion = source.exclusion
        observations.append((exclusion.frame, 'freeze-first-baseline-exclusion', exclusion.observed.reference,
                             exclusion.issuer))
        observations.append((exclusion.current_frame, 'freeze-first-baseline-exclusion-current',
                             exclusion.current.reference, exclusion.issuer))
    for frame, artifact_class, reference, producer in observations:
        if not _matches(frame, evaluation, artifact_class, reference, execution.reference, producer):
            return Result('unresolved', 'freeze-predecessor-issuer')

    frames = tuple(frame for frame, _, _, _ in observations) + evidence.frames
    for frame in frames:
        request = getattr(frame, 'request', None)
        if not _request(request) or (request.reader, request.lineage, request.purpose) != (reader, lineage, read_purpose):
            return Result('unresolved', 'freeze-predecessor-read-context')

    for frame, _, _, _ in observations:
        checked = verify_current(
            frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
            request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
            expected_authorization=frame.selected_authorization, authorization=frame.authorization, now=now, verify=verify,
        )
        if checked.state != 'revalidated':
            return checked

    checked = verify_inline(
        evidence.selected_manifest, evidence.manifest, evidence.selected_bundle, evidence.bundle,
        evidence.payloads, evidence.frames, reader=reader, lineage=lineage, now=now, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    manifest, bundle = evidence.manifest, evidence.bundle
    if (manifest.reference, bundle.reference, manifest.evaluation) != (result.manifest, result.bundle, evaluation):
        return Result('unresolved', 'freeze-predecessor-evidence-binding')
    if tuple(item.obligation for item in manifest.items) != tuple(verdict.identity for verdict in result.verdicts):
        return Result('unresolved', 'freeze-predecessor-evidence-coverage')
    required = _required_obligations(definition, source.exclusion is not None)
    for row, verdict, item, payload in zip(required, result.verdicts, manifest.items, evidence.payloads):
        if ((item.execution, item.evaluator, item.fixture) != (execution.reference, execution.evaluator, execution.fixture)
                or (item.environment, item.dependency) != (source.context.environment, source.context.dependency)
                or not item.valid_from <= result.valid_from < item.expires_at
                or payload.content != verdict_bytes(execution, row, item.producer, result.completed_at, verdict)):
            return Result('unresolved', 'freeze-predecessor-verdict-evidence')

    return Result('revalidated', 'freeze-predecessor-proof-fixture-only')


def compare_freeze_predecessors(gate, selected, observed, inputs, *, reader, lineage, now, root, verify):
    """Verify a Kernel's exact zero-target predecessor comparison."""
    return _compare_sources(gate, selected, observed, inputs, None, None, reader=reader, lineage=lineage,
                            now=now, root=root, read_purpose=READ_PURPOSE, verify=verify)


def _decision_binding(value):
    return (type(value) is FreezeDecisionGateBinding
            and all(_ref(ref) for ref in (value.reference, value.kernel, value.freeze_result, value.qualification))
            and value.reference.owner == FREEZE_DECISION_OWNER
            and type(value.predecessors) is tuple and len(value.predecessors) == len(_FREEZE_INPUTS)
            and all(_ref(ref) for ref in value.predecessors)
            and _bound_digest(value))


def compare_freeze_decision_inputs(gate, selected_kernel, kernel, inputs, freeze_result, selected, observed, *,
                                   reader, lineage, now, root, verify):
    """Revalidate the independently selected Gate inputs for a freeze decision fixture."""
    if not _ref(reader) or reader.owner != FREEZE_DECISION_OWNER:
        return Result('unresolved', 'freeze-decision-reader')
    if not _decision_binding(selected) or not _decision_binding(observed) or observed != selected:
        return Result('unresolved', 'freeze-decision-binding-selection')
    if type(freeze_result) is not PredecessorInput or freeze_result.gate != gate:
        return Result('unresolved', 'freeze-decision-result-input')
    return _compare_sources(gate, selected_kernel, kernel, inputs, freeze_result, observed, reader=reader,
                            lineage=lineage, now=now, root=root, read_purpose=DECISION_READ_PURPOSE, verify=verify)


def _source_frames(source):
    frames = (source.result_frame, source.current_frame, *source.evidence.frames)
    if source.exclusion is not None:
        frames += (source.exclusion.frame, source.exclusion.current_frame)
    return frames


def _frame_consistency_problem(frames, records, *, now, prefix):
    observed_records = {}
    observed_heads = {}
    referenced_records = []
    for frame in frames:
        referenced = (frame.policy, frame.request, frame.handling, frame.authorization)
        for record in referenced:
            previous = observed_records.setdefault(record.reference, record)
            if previous != record:
                return prefix + '-record-conflict'
        referenced_records.extend((*referenced, frame.cut))
    if not _consistent_versions(_references((*records, *referenced_records))):
        return prefix + '-version-conflict'
    for frame in frames:
        policy = frame.policy
        policy_binding = (policy.reference.owner, policy.reference.identity, policy.artifact_class)
        head = (policy.reference, frame.request.checkpoint)
        if observed_heads.setdefault(policy_binding, head) != head:
            return prefix + '-trust-head-conflict'
    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None for frame in frames):
        return prefix + '-trust-changed'
    return None


def _compare_sources(gate, selected, observed, inputs, freeze_result, binding, *, reader, lineage, now, root,
                     read_purpose, verify):
    if not _tick(now) or not _ref(reader) or not _ref(lineage) or not all(_kernel(k) for k in (selected, observed)):
        return Result('unresolved', 'freeze-kernel-input')
    if selected != observed:
        return Result('unresolved', 'freeze-kernel-selection')
    if type(inputs) is not tuple or len(inputs) != len(_FREEZE_INPUTS) or not all(
        type(source) is PredecessorInput for source in inputs
    ):
        return Result('unresolved', 'freeze-predecessor-count')

    kernel = observed
    subjects = (kernel.contract, kernel.lock, kernel.baseline, kernel.integration, kernel.qualification.reference,
                kernel.reference, kernel.reference, kernel.reference)
    scopes = (kernel.contract, kernel.lock_scope, kernel.baseline_scope, kernel.integration_scope,
              kernel.qualification.reference, kernel.reliability_scope, kernel.security_scope, kernel.compatibility_scope)
    gate_names = tuple(rule.gate for rule in _FREEZE_INPUTS)
    definitions = {}
    for selection, gate_name in ((gate, 'KernelFreezeGate'), *(
        (source.gate, rule.gate) for source, rule in zip(inputs, _FREEZE_INPUTS)
    )):
        if type(selection) is not DefinitionInputs:
            return Result('unresolved', 'freeze-predecessor-definition')
        checked = compare_definition(selection.selected, selection.definition, selection.rules, selection.selected_contract,
                                     selection.contract, selection.members, root=root)
        if checked.state != 'revalidated':
            return checked
        definition = selection.definition
        if (definition.gate, definition.contract) != (gate_name, kernel.contract):
            return Result('unresolved', 'freeze-predecessor-definition')
        definitions[gate_name] = definition

    if freeze_result is not None:
        inputs = (*inputs, freeze_result)
        gate_names = (*gate_names, 'KernelFreezeGate')
        subjects = (*subjects, kernel.reference)
        scopes = (*scopes, kernel.support_policy)

    results = {}
    output_identities = set()
    if binding is not None:
        output_identities.add((binding.reference.owner, binding.reference.identity))
    for source, gate_name, subject, scope in zip(inputs, gate_names, subjects, scopes):
        definition = definitions[gate_name]
        first_baseline = (kernel.supported_predecessor if gate_name == 'CompatibilityEvolutionGate'
                          and type(kernel.supported_predecessor) is FirstBaseline else None)
        problem = _observation_problem(source, definition, subject, scope, first_baseline, now)
        if problem is not None:
            return Result('unresolved', problem)
        for ref in (source.result.reference, source.current.reference, source.result.execution.reference):
            identity = (ref.owner, ref.identity)
            if identity in output_identities:
                return Result('unresolved', 'freeze-predecessor-duplicate-identity')
            output_identities.add(identity)
        results[gate_name] = source.result

    if any((ref.owner, ref.identity) in output_identities for ref in _references(kernel)):
        return Result('unresolved', 'freeze-kernel-output-cycle')
    for source, gate_name in zip(inputs, gate_names):
        definition = definitions[gate_name]
        # The explicit empty qualification has no test depending on a baseline or integration.
        required = tuple(results[row.gate] for row in definition.predecessors if row.condition == 'required')
        if source.result.predecessors != tuple(result.reference for result in required):
            return Result('unresolved', 'freeze-predecessor-result-composition')
        if any(not prior.valid_from <= source.result.execution.starts_at <= source.result.valid_from < prior.expires_at
               for prior in required):
            return Result('unresolved', 'freeze-predecessor-result-order')

    if binding is not None:
        predecessors = tuple(results[rule.gate].reference for rule in _FREEZE_INPUTS)
        if (binding.kernel, binding.predecessors, binding.freeze_result, binding.qualification) != (
            kernel.reference, predecessors, results['KernelFreezeGate'].reference, kernel.qualification.reference
        ):
            return Result('unresolved', 'freeze-decision-binding-composition')

    frames = []
    records = [kernel, tuple(definitions.values())]
    if binding is not None:
        records.append(binding)
    for source, gate_name in zip(inputs, gate_names):
        checked = _proofs(source, definitions[gate_name], reader=reader, lineage=lineage, now=now,
                          read_purpose=read_purpose, verify=verify)
        if checked.state != 'revalidated':
            return checked
        frames.extend(_source_frames(source))
        records.extend((source.result, source.current, source.context, source.evidence.manifest, source.evidence.bundle))
        if source.exclusion is not None:
            records.extend((source.exclusion.observed, source.exclusion.current))
    problem = _frame_consistency_problem(frames, records, now=now, prefix='freeze-predecessor')
    if problem is not None:
        return Result('unresolved', problem)
    if binding is not None:
        return Result('revalidated', 'freeze-decision-gate-inputs-fixture-only')
    return Result('revalidated', 'freeze-predecessors-fixture-only')
