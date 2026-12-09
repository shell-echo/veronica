"""Compare eight selected r36 freeze predecessors in a bounded inline fixture."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.authenticated_inline import VerificationFrame, _matches, verify_inline
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Ref, Result, _ref, _window

from .artifact_assessment import EvidenceInputs, _canonical
from .baseline_predecessors import _references
from .dependency_lock_predecessor import _consistent_versions
from .gate_applicability import _SUBJECT_OWNER
from .gate_definition import _FREEZE_INPUTS, compare_definition
from .gate_policy import DefinitionInputs, Execution, _execution, _tick, content_digest
from .gate_result_verdicts import _verdict, verdict_bytes
from .subject import digest_bytes


READ_PURPOSE = 'kernel-freeze-predecessor-use'
ASSESSMENT_PURPOSE = 'fixture-gate-assessment'
DECLARATION_OWNER = 'Capability Governance Authority'


@dataclass(frozen=True)
class TargetDeclaration:
    reference: Ref
    targets: tuple


@dataclass(frozen=True)
class EmptyQualification:
    reference: Ref
    declaration: TargetDeclaration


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
    supported_predecessor: Ref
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


def observation_digest(record):
    profiles = {
        TargetDeclaration: 'target-declaration',
        EmptyQualification: 'empty-qualification',
        KernelProjection: 'kernel-projection',
        ResultObservation: 'result-observation',
        CurrentObservation: 'current-observation',
    }
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': f'r36-freeze-{profiles[type(record)]}-fixture-v1', 'content': content}))


def execution_scope(gate, scope, context):
    digest = digest_bytes(_canonical({'gate': gate, 'scope': asdict(scope), 'evidence': asdict(context)}))
    return 'freeze-scope-' + digest.removeprefix('sha256:')


def _bound_digest(record):
    return record.reference.digest == observation_digest(record)


def _owned(ref, branch):
    return _ref(ref) and ref.owner == _SUBJECT_OWNER[branch]


def _kernel(value):
    if type(value) is not KernelProjection or type(value.qualification) is not EmptyQualification:
        return False
    qualification = value.qualification
    declaration = qualification.declaration
    subjects = (value.contract, value.lock, value.baseline, value.integration, qualification.reference)
    return (
        _owned(value.reference, 'KernelBaselineRevision')
        and all(_owned(ref, rule.branch) for ref, rule in zip(subjects, _FREEZE_INPUTS[:5]))
        and _owned(value.supported_predecessor, 'KernelBaselineRevision')
        and (value.supported_predecessor.identity, value.supported_predecessor.revision) != (
            value.reference.identity, value.reference.revision)
        and all(_ref(ref) for ref in (
            value.lock_scope, value.baseline_scope, value.integration_scope, value.reliability_scope,
            value.security_scope, value.compatibility_scope, value.support_policy, value.environment_classes))
        and type(declaration) is TargetDeclaration and _ref(declaration.reference)
        and declaration.reference.owner == DECLARATION_OWNER
        and type(declaration.targets) is tuple and declaration.targets == ()
        and _bound_digest(declaration) and _bound_digest(qualification) and _bound_digest(value)
    )


def _observation_problem(source, definition, subject, scope, now):
    result, current = source.result, source.current
    if type(result) is not ResultObservation or type(current) is not CurrentObservation:
        return 'freeze-predecessor-observation-input'
    issuer = definition.rules.result_issuer
    if (not all(_ref(ref) for ref in (result.reference, current.reference, current.result, result.scope,
                                     result.manifest, result.bundle))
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
    if tuple(verdict.identity for verdict in result.verdicts) != tuple(
        row.identity for row in definition.rules.obligations
    ) or any(verdict.outcome != 'passed' for verdict in result.verdicts):
        return 'freeze-predecessor-verdicts'
    return None


def _proofs(source, definition, *, reader, lineage, now, verify):
    result, current, evidence = source.result, source.current, source.evidence
    execution = result.execution
    evaluation = Evaluation(definition.reference, execution.subject, execution.reference, execution.scope)
    if type(evidence) is not EvidenceInputs or type(evidence.frames) is not tuple:
        return Result('unresolved', 'freeze-predecessor-evidence-input')
    observations = ((source.result_frame, 'freeze-result', result.reference),
                    (source.current_frame, 'freeze-current', current.reference))
    for frame, artifact_class, reference in observations:
        if not _matches(frame, evaluation, artifact_class, reference, execution.reference, definition.rules.result_issuer):
            return Result('unresolved', 'freeze-predecessor-issuer')

    frames = (source.result_frame, source.current_frame) + evidence.frames
    for frame in frames:
        request = getattr(frame, 'request', None)
        if not _request(request) or (request.reader, request.lineage, request.purpose) != (reader, lineage, READ_PURPOSE):
            return Result('unresolved', 'freeze-predecessor-read-context')

    for frame, _, _ in observations:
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
    for row, verdict, item, payload in zip(definition.rules.obligations, result.verdicts, manifest.items, evidence.payloads):
        if ((item.execution, item.evaluator, item.fixture) != (execution.reference, execution.evaluator, execution.fixture)
                or (item.environment, item.dependency) != (source.context.environment, source.context.dependency)
                or not item.valid_from <= result.valid_from < item.expires_at
                or payload.content != verdict_bytes(execution, row, item.producer, result.completed_at, verdict)):
            return Result('unresolved', 'freeze-predecessor-verdict-evidence')

    return Result('revalidated', 'freeze-predecessor-proof-fixture-only')


def compare_freeze_predecessors(gate, selected, observed, inputs, *, reader, lineage, now, root, verify):
    """Verify a successor Kernel's exact zero-target predecessor comparison."""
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

    results = {}
    output_identities = set()
    for source, rule, subject, scope in zip(inputs, _FREEZE_INPUTS, subjects, scopes):
        definition = definitions[rule.gate]
        problem = _observation_problem(source, definition, subject, scope, now)
        if problem is not None:
            return Result('unresolved', problem)
        for ref in (source.result.reference, source.current.reference, source.result.execution.reference):
            identity = (ref.owner, ref.identity)
            if identity in output_identities:
                return Result('unresolved', 'freeze-predecessor-duplicate-identity')
            output_identities.add(identity)
        results[rule.gate] = source.result

    if any((ref.owner, ref.identity) in output_identities for ref in _references(kernel)):
        return Result('unresolved', 'freeze-kernel-output-cycle')
    for source, rule in zip(inputs, _FREEZE_INPUTS):
        definition = definitions[rule.gate]
        # The explicit empty qualification has no test depending on a baseline or integration.
        required = tuple(results[row.gate] for row in definition.predecessors if row.condition == 'required')
        if source.result.predecessors != tuple(result.reference for result in required):
            return Result('unresolved', 'freeze-predecessor-result-composition')
        if any(not prior.valid_from <= source.result.execution.starts_at <= source.result.valid_from < prior.expires_at
               for prior in required):
            return Result('unresolved', 'freeze-predecessor-result-order')

    frames = []
    records = [kernel, tuple(definitions.values())]
    for source, rule in zip(inputs, _FREEZE_INPUTS):
        checked = _proofs(source, definitions[rule.gate], reader=reader, lineage=lineage, now=now, verify=verify)
        if checked.state != 'revalidated':
            return checked
        frames.extend((source.result_frame, source.current_frame, *source.evidence.frames))
        records.extend((source.result, source.current, source.context, source.evidence.manifest, source.evidence.bundle))

    observed_records = {}
    observed_heads = {}
    for frame in frames:
        referenced = (frame.policy, frame.request, frame.handling, frame.authorization)
        for record in referenced:
            previous = observed_records.setdefault(record.reference, record)
            if previous != record:
                return Result('unresolved', 'freeze-predecessor-record-conflict')
        records.append((*referenced, frame.cut))
    if not _consistent_versions(_references(tuple(records))):
        return Result('unresolved', 'freeze-predecessor-version-conflict')
    for frame in frames:
        policy = frame.policy
        binding = (policy.reference.owner, policy.reference.identity, policy.artifact_class)
        head = (policy.reference, frame.request.checkpoint)
        if observed_heads.setdefault(binding, head) != head:
            return Result('unresolved', 'freeze-predecessor-trust-head-conflict')
    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None for frame in frames):
        return Result('unresolved', 'freeze-predecessor-trust-changed')
    return Result('revalidated', 'freeze-predecessors-fixture-only')
