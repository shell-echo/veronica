"""Compose one finite ContractArtifactGate assessment with its verified evidence."""

from dataclasses import asdict, dataclass
import json

from evidence_trust_r36.authenticated_inline import verify_inline
from evidence_trust_r36.inline_closure import Bundle, Manifest, _valid_manifest
from evidence_trust_r36.model import Ref, Result, _ref, _token

from .gate_inputs import Applicability, Definition, compare_inputs
from .subject import Subject, digest_bytes


@dataclass(frozen=True)
class GateInputs:
    selected_definition: Definition
    definition: Definition
    selected_applicability: Applicability
    applicability: Applicability
    selected_contract: Subject
    contract: Subject
    members: tuple


@dataclass(frozen=True)
class Assessment:
    reference: Ref
    definition: Ref
    subject: Ref
    applicability: Ref
    evaluator: Ref
    producer: Ref
    fixture: Ref
    policy: Ref
    profile: Ref
    environment: Ref
    scope: str
    completed_at: int


@dataclass(frozen=True)
class EvidenceInputs:
    selected_manifest: Manifest
    manifest: Manifest
    selected_bundle: Bundle
    bundle: Bundle
    payloads: tuple
    frames: tuple


@dataclass(frozen=True)
class Verdict:
    area: str
    outcome: str
    reason: str


@dataclass(frozen=True)
class AssessmentResult(Result):
    verdicts: tuple = ()


def _canonical(document):
    return json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii')


def assessment_digest(assessment):
    content = asdict(assessment)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-artifact-assessment-fixture-v1', 'content': content}))


def _assessment(value):
    return (type(value) is Assessment and all(_ref(ref) for ref in (
            value.reference, value.definition, value.subject, value.applicability, value.evaluator, value.producer,
            value.fixture, value.policy, value.profile, value.environment))
            and _token(value.scope) and type(value.completed_at) is int and 0 <= value.completed_at < 2**63)


def verdict_bytes(assessment, obligation, producer, outcome, reason):
    return _canonical({
        'profile': 'r36-artifact-verdict-fixture-v1', 'assessment': asdict(assessment.reference),
        'area': obligation.area, 'predicate': asdict(obligation.predicate),
        'evidence_rule': asdict(obligation.evidence_rule), 'producer': asdict(producer),
        'outcome': outcome, 'reason': reason,
    })


def _verdict(assessment, obligation, item, payload):
    try:
        document = json.loads(payload.content.decode('ascii'))
        outcome = document['outcome']
        reason = document['reason']
    except (KeyError, TypeError, ValueError, RecursionError):
        return None
    if (type(outcome) is not str or outcome not in ('passed', 'failed', 'unresolved')
            or not _token(reason) or payload.content != verdict_bytes(assessment, obligation, item.producer, outcome, reason)):
        return None
    return Verdict(obligation.area, outcome, reason)


def assess(gate, selected_assessment, assessment, evidence, *, reader, lineage, now, root, verify):
    """Compare one assessment's exact fixture inputs and all verified verdicts."""
    return _assess(gate, selected_assessment, assessment, evidence, reader=reader, lineage=lineage,
                   evaluation_at=now, proof_at=now, root=root, verify=verify)


def _assess(gate, selected_assessment, assessment, evidence, *, reader, lineage, evaluation_at, proof_at, root, verify):
    if type(gate) is not GateInputs or type(evidence) is not EvidenceInputs:
        return AssessmentResult('unresolved', 'artifact-assessment-arguments')
    checked = compare_inputs(gate.selected_definition, gate.definition, gate.selected_applicability, gate.applicability,
                             gate.selected_contract, gate.contract, gate.members, now=evaluation_at, root=root)
    if checked.state != 'revalidated':
        return AssessmentResult('unresolved', checked.reason)
    if (not _assessment(selected_assessment) or not _assessment(assessment) or selected_assessment != assessment
            or assessment.reference.digest != assessment_digest(assessment)):
        return AssessmentResult('unresolved', 'artifact-assessment-selection')
    definition = gate.definition
    if (assessment.definition, assessment.subject, assessment.applicability, assessment.evaluator,
        assessment.fixture, assessment.policy, assessment.profile, assessment.completed_at) != (
            definition.reference, definition.contract, gate.applicability.reference, definition.evaluator,
            definition.fixture, definition.policy, definition.profile, evaluation_at):
        return AssessmentResult('unresolved', 'artifact-assessment-binding')

    if not _valid_manifest(evidence.manifest):
        return AssessmentResult('unresolved', 'evidence-manifest-input')
    evaluation = evidence.manifest.evaluation
    if (evaluation.definition, evaluation.subject, evaluation.execution, evaluation.scope) != (
            assessment.definition, assessment.subject, assessment.reference, assessment.scope):
        return AssessmentResult('unresolved', 'artifact-assessment-evidence-context')
    if tuple(item.obligation for item in evidence.manifest.items) != tuple(item.area for item in definition.obligations):
        return AssessmentResult('unresolved', 'artifact-assessment-obligation-closure')
    for item in evidence.manifest.items:
        if (item.environment, item.evaluator, item.fixture, item.execution, item.producer) != (
                assessment.environment, assessment.evaluator, assessment.fixture, assessment.reference, assessment.producer):
            return AssessmentResult('unresolved', 'artifact-assessment-item-inputs')

    checked = verify_inline(evidence.selected_manifest, evidence.manifest, evidence.selected_bundle, evidence.bundle,
                            evidence.payloads, evidence.frames, reader=reader, lineage=lineage, now=proof_at,
                            verify=verify)
    if checked.state != 'revalidated':
        return AssessmentResult('unresolved', checked.reason)
    verdicts = []
    for obligation, item, payload in zip(definition.obligations, evidence.manifest.items, evidence.payloads):
        verdict = _verdict(assessment, obligation, item, payload)
        if verdict is None:
            return AssessmentResult('unresolved', 'artifact-assessment-verdict-content')
        verdicts.append(verdict)
    verdicts = tuple(verdicts)
    if any(verdict.outcome == 'failed' for verdict in verdicts):
        return AssessmentResult('failed', 'artifact-assessment-fixture-violation', verdicts)
    if any(verdict.outcome == 'unresolved' for verdict in verdicts):
        return AssessmentResult('unresolved', 'artifact-assessment-fixture-gap', verdicts)
    return AssessmentResult('revalidated', 'artifact-assessment-fixture-only', verdicts)
