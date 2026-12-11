"""Compare an unissued artifact result fixture with freshly verified assessment evidence."""

from dataclasses import asdict, dataclass
import json

from evidence_trust_r36.inline_closure import _valid_bundle, _valid_manifest
from evidence_trust_r36.model import Ref, Result, _ref, _token, _window

from .artifact_assessment import EvidenceInputs, GateInputs, Verdict, _assess, _assessment
from .gate_inputs import AREAS, _applicability, _definition
from .subject import digest_bytes


OUTCOMES = ('passed', 'failed', 'unresolved')


@dataclass(frozen=True)
class Candidate:
    reference: Ref
    issuer: Ref
    definition: Ref
    subject: Ref
    applicability: Ref
    policy: Ref
    current_inputs: tuple
    assessment: Ref
    predecessors: tuple
    manifest: Ref
    bundle: Ref
    verdicts: tuple
    outcome: str
    reason: str
    valid_from: int
    expires_at: int


@dataclass(frozen=True)
class IssuerObservation:
    issuer: Ref
    definition: Ref
    candidate: Ref
    assessment: Ref
    observation: Ref
    authorization: Ref
    status: str
    observed_at: int
    expires_at: int


def candidate_digest(candidate):
    content = asdict(candidate)
    del content['reference']['digest']
    body = {'profile': 'r36-artifact-result-candidate-fixture-v1', 'content': content}
    return digest_bytes(json.dumps(body, sort_keys=True, separators=(',', ':')).encode('ascii'))


def _candidate(value):
    return (type(value) is Candidate and all(_ref(ref) for ref in (
            value.reference, value.issuer, value.definition, value.subject, value.applicability,
            value.policy, value.assessment, value.manifest, value.bundle))
            and type(value.current_inputs) is tuple and len(value.current_inputs) == 3
            and all(_ref(ref) for ref in value.current_inputs)
            and type(value.predecessors) is tuple and not value.predecessors
            and type(value.verdicts) is tuple and len(value.verdicts) == len(AREAS)
            and all(type(verdict) is Verdict and _token(verdict.area) and type(verdict.outcome) is str
                    and verdict.outcome in OUTCOMES and _token(verdict.reason) for verdict in value.verdicts)
            and type(value.outcome) is str and value.outcome in OUTCOMES and _token(value.reason)
            and _window(value.valid_from, value.expires_at) and value.expires_at < 2**63)


def _issuer(value, candidate, now):
    return (type(value) is IssuerObservation and all(_ref(ref) for ref in (
            value.issuer, value.definition, value.candidate, value.assessment, value.observation, value.authorization))
            and (value.issuer, value.definition, value.candidate, value.assessment) == (
                candidate.issuer, candidate.definition, candidate.reference, candidate.assessment)
            and type(value.status) is str and value.status == 'authorized-current'
            and _window(value.observed_at, value.expires_at) and value.observed_at == now)


def compare_result(selected_candidate, candidate, selected_issuer, issuer, gate, selected_assessment, assessment,
                   evidence, *, reader, lineage, now, root, verify):
    """Revalidate the fixture assessment before comparing its unissued result candidate."""
    return _compare_result(selected_candidate, candidate, selected_issuer, issuer, gate, selected_assessment, assessment,
                           evidence, reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify)


def _compare_result(selected_candidate, candidate, selected_issuer, issuer, gate, selected_assessment, assessment,
                    evidence, *, reader, lineage, evaluation_at, now, root, verify):
    if (not _candidate(selected_candidate) or not _candidate(candidate) or selected_candidate != candidate
            or candidate.reference.digest != candidate_digest(candidate)):
        return Result('unresolved', 'artifact-result-selection')
    if (type(gate) is not GateInputs or not _definition(gate.definition) or not _applicability(gate.applicability)
            or not _assessment(assessment) or type(evidence) is not EvidenceInputs
            or not _valid_manifest(evidence.manifest) or not _valid_bundle(evidence.bundle)):
        return Result('unresolved', 'artifact-result-inputs')
    definition = gate.definition
    current_inputs = (definition.applicability_rules, definition.validity, definition.revocation)
    if (candidate.definition, candidate.subject, candidate.applicability, candidate.issuer, candidate.policy,
        candidate.current_inputs, candidate.assessment, candidate.manifest, candidate.bundle) != (
            definition.reference, definition.contract, gate.applicability.reference, definition.result_issuer,
            definition.policy, current_inputs, assessment.reference, evidence.manifest.reference, evidence.bundle.reference):
        return Result('unresolved', 'artifact-result-binding')
    if type(now) is not int or not assessment.completed_at <= candidate.valid_from <= now < candidate.expires_at:
        return Result('unresolved', 'artifact-result-validity')
    if (candidate.reference.owner != candidate.issuer.owner or not _issuer(selected_issuer, candidate, now)
            or not _issuer(issuer, candidate, now) or selected_issuer != issuer):
        return Result('unresolved', 'artifact-result-issuer')

    verified = _assess(gate, selected_assessment, assessment, evidence, reader=reader, lineage=lineage,
                       evaluation_at=evaluation_at, proof_at=now, root=root, verify=verify)
    if not verified.verdicts:
        return Result('unresolved', verified.reason)
    outcome = 'passed' if verified.state == 'revalidated' else verified.state
    if (candidate.verdicts, candidate.outcome, candidate.reason) != (verified.verdicts, outcome, verified.reason):
        return Result('unresolved', 'artifact-result-verdicts')
    return Result('revalidated', 'artifact-result-candidate-fixture-only')
