"""Revalidate one Gate applicability record for its exact fixture consumer."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, Result, _ref, _token, _window

from .artifact_assessment import _canonical
from .gate_definition import _FREEZE_INPUTS, compare_definition
from .gate_inputs import APPLICABILITY_OWNER
from .gate_policy import DefinitionInputs, TICK_LIMIT, _tick, _version
from .subject import OWNER as CONTRACT_OWNER, digest_bytes


READ_PURPOSE = 'gate-applicability-use'
FREEZE_PREDECESSORS = frozenset(predecessor.gate for predecessor in _FREEZE_INPUTS)

# Subject owners from the branch table in r36 member11, using fixture Ref spellings.
_SUBJECT_OWNER = {
    'ContractRevision': CONTRACT_OWNER,
    'ApplicationDependencyLockRevision': 'Application dependency-lock authority',
    'ApplicationBaselineRevision': 'Application baseline authority',
    'PlatformIntegrationRevision': 'Application integration authority',
    'ExtensionQualificationSubjectRevision': 'BP02 qualification authority',
    'KernelBaselineRevision': 'BP05 Kernel baseline authority',
    'ModulePackageRevision': 'BP02 Module authority',
    'DeploymentRevision': 'Deployment configuration authority',
    'EvaluationSubjectRevision': 'BP05 Evaluation Authority',
}

# Fixture labels for the post-freeze purposes specified in r36 member11.
_POST_FREEZE_PURPOSE = {
    'ModuleAdmissionGate': 'formal-module-admission',
    'DeploymentQualificationGate': 'deployment-qualification',
    'EvaluationGate': 'production-readiness',
    'ProductionReadinessGate': 'production-readiness',
}


@dataclass(frozen=True)
class Subject:
    reference: Ref
    branch: str
    purpose: str


@dataclass(frozen=True)
class Applicability:
    reference: Ref
    issuer: Ref
    definition: Ref
    subject: Subject
    rules: Ref
    scope: str
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class RuleObservation:
    reference: Ref
    issuer: Ref
    definition: Ref
    rules: Ref
    observed_at: int
    expires_at: int
    disposition: str


def content_digest(value):
    content = asdict(value)
    del content['reference']['digest']
    return digest_bytes(_canonical({
        'profile': 'r36-gate-applicability-fixture-v1', 'kind': type(value).__name__, 'content': content,
    }))


def _subject(value):
    return (type(value) is Subject and _ref(value.reference)
            and _token(value.branch) and _token(value.purpose))


def _record(value):
    return (all(_ref(ref) for ref in (value.reference, value.issuer, value.definition, value.rules))
            and value.reference.owner == value.issuer.owner
            and _window(value.observed_at, value.expires_at) and value.expires_at < TICK_LIMIT)


def _decision(value):
    return (type(value) is Applicability and _record(value) and _subject(value.subject) and _token(value.scope)
            and type(value.outcome) is str and value.outcome in ('required', 'not-applicable', 'unresolved')
            and value.reference.digest == content_digest(value))


def _rule_cut(value):
    return (type(value) is RuleObservation and _record(value) and type(value.disposition) is str
            and value.disposition in ('current', 'revoked', 'unknown')
            and value.reference.digest == content_digest(value))


def _input_problem(definition, subject, selected, observed, rule_cut, issuer, rule_issuer, now):
    if not _subject(subject) or not _tick(now):
        return 'gate-applicability-input'
    if (not _ref(issuer) or issuer.owner != APPLICABILITY_OWNER
            or not _ref(rule_issuer) or rule_issuer.owner != definition.rules.applicability.owner):
        return 'gate-applicability-authority'
    if not _decision(selected) or not _decision(observed) or selected != observed:
        return 'gate-applicability-selection'
    if (observed.issuer, observed.definition, observed.subject, observed.rules) != (
            issuer, definition.reference, subject, definition.rules.applicability):
        return 'gate-applicability-binding'
    if (subject.branch != definition.branch or subject.reference.owner != _SUBJECT_OWNER[definition.branch]
            or definition.branch == 'ContractRevision' and subject.reference != definition.contract):
        return 'gate-applicability-subject'
    purpose = _POST_FREEZE_PURPOSE.get(definition.gate)
    if purpose is not None and subject.purpose != purpose:
        return 'gate-applicability-purpose'
    if (not _rule_cut(rule_cut) or (rule_cut.issuer, rule_cut.definition, rule_cut.rules) != (
            rule_issuer, definition.reference, observed.rules)):
        return 'gate-applicability-rule-binding'
    if len({_version(ref) for ref in (observed.reference, rule_cut.reference, observed.rules)}) != 3:
        return 'gate-applicability-version-conflict'
    if (observed.observed_at != now or rule_cut.observed_at != now or rule_cut.disposition != 'current'):
        return 'gate-applicability-current'
    return None


def compare_applicability(gate, subject, selected, observed, rule_cut, *, issuer, rule_issuer,
                          frames, reader, lineage, now, root, verify):
    """Compare a current fixture decision and the rule authority's independent observation."""
    return _compare_applicability(gate, subject, selected, observed, rule_cut, issuer=issuer, rule_issuer=rule_issuer,
                                  frames=frames, result_issuer=reader, reader=reader, lineage=lineage,
                                  evaluation_at=now, now=now, root=root, verify=verify)


def _compare_applicability(gate, subject, selected, observed, rule_cut, *, issuer, rule_issuer,
                           frames, result_issuer, reader, lineage, evaluation_at, now, root, verify):
    if type(gate) is not DefinitionInputs:
        return Result('unresolved', 'gate-applicability-definition-input')
    definition = gate.definition
    checked = compare_definition(gate.selected, definition, gate.rules, gate.selected_contract,
                                 gate.contract, gate.members, root=root)
    if checked.state != 'revalidated':
        return checked
    problem = _input_problem(definition, subject, selected, observed, rule_cut, issuer, rule_issuer, evaluation_at)
    if problem is not None:
        return Result('unresolved', problem)
    if (not _ref(reader) or result_issuer != definition.rules.result_issuer or not _ref(lineage)
            or not _tick(now) or evaluation_at > now):
        return Result('unresolved', 'gate-applicability-consumer')
    if type(frames) is not tuple or len(frames) != 2:
        return Result('unresolved', 'gate-applicability-proof-coverage')

    for frame, record, kind in zip(frames, (observed, rule_cut), ('gate-applicability', 'gate-rule-observation')):
        # Before Gate execution, the proof context uses the exact decision reference.
        evidence = Evidence(record.reference, kind, record.issuer, definition.reference,
                            subject.reference, observed.reference, observed.scope)
        if (type(frame) is not VerificationFrame or not _request(frame.request)
                or frame.selected_evidence != evidence or frame.observed_evidence != evidence
                or (frame.request.reader, frame.request.lineage, frame.request.purpose) != (
                    reader, lineage, READ_PURPOSE)):
            return Result('unresolved', 'gate-applicability-proof-binding')
        checked = verify_current(
            frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
            request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
            expected_authorization=frame.selected_authorization, authorization=frame.authorization,
            now=now, verify=verify,
        )
        if checked.state != 'revalidated':
            return checked
    for frame in frames:
        if _read_policy(frame.store, frame.policy, frame.request, now) is None:
            return Result('unresolved', 'gate-applicability-trust-changed')

    if observed.outcome == 'unresolved':
        return Result('unresolved', 'gate-applicability-source-unresolved')
    if observed.outcome == 'not-applicable':
        if definition.gate in FREEZE_PREDECESSORS:
            return Result('unresolved', 'gate-applicability-mandatory')
        return Result('unresolved', 'gate-applicability-exclusion-unproved')
    return Result('revalidated', 'gate-applicability-required-fixture-only')
