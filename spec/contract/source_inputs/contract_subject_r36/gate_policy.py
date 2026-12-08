"""Verify the pre-execution policy selection and a separate current observation."""

from dataclasses import asdict, dataclass
from typing import Optional

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, Result, _ref, _token, _window

from .artifact_assessment import _canonical
from .gate_definition import Definition, SelectedRules, compare_definition
from .subject import Subject, digest_bytes


READ_PURPOSE = 'gate-policy-use'
TICK_LIMIT = 2**63


@dataclass(frozen=True)
class DefinitionInputs:
    selected: Definition
    definition: Definition
    rules: SelectedRules
    selected_contract: Subject
    contract: Subject
    members: tuple


@dataclass(frozen=True)
class PolicyRevision:
    reference: Ref
    issuer: Ref
    gate: str
    contract: Ref
    threshold: int
    repetitions: int
    issued_at: int
    expires_at: int


@dataclass(frozen=True)
class Execution:
    reference: Ref
    definition: Ref
    subject: Ref
    branch: str
    evaluator: Ref
    fixture: Ref
    policy: Ref
    profile: Ref
    scope: str
    starts_at: int
    purpose: Optional[str] = None


@dataclass(frozen=True)
class PolicyObservation:
    reference: Ref
    issuer: Ref
    policy: Ref
    definition: Ref
    subject: Ref
    execution: Ref
    phase: str
    disposition: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class PolicyUse:
    policy: PolicyRevision
    execution: Execution
    selection: PolicyObservation
    current: PolicyObservation


def content_digest(value):
    content = asdict(value)
    del content['reference']['digest']
    if type(value) is Execution and value.purpose is None:
        del content['purpose']  # Preserve the original fixture encoding.
    return digest_bytes(_canonical({
        'profile': 'r36-gate-policy-use-fixture-v1', 'kind': type(value).__name__, 'content': content,
    }))


def _tick(value):
    return type(value) is int and 0 <= value < TICK_LIMIT


def _policy(value):
    return (type(value) is PolicyRevision and all(_ref(ref) for ref in (value.reference, value.issuer, value.contract))
            and value.reference.owner == value.issuer.owner and _token(value.gate)
            and _tick(value.threshold) and _tick(value.repetitions) and value.repetitions > 0
            and _window(value.issued_at, value.expires_at) and value.expires_at < TICK_LIMIT
            and value.reference.digest == content_digest(value))


def _execution(value):
    return (type(value) is Execution and all(_ref(ref) for ref in (
            value.reference, value.definition, value.subject, value.evaluator, value.fixture, value.policy, value.profile))
            and _token(value.branch) and _token(value.scope) and _tick(value.starts_at)
            and (value.purpose is None or _token(value.purpose))
            and value.reference.digest == content_digest(value))


def _observation(value):
    return (type(value) is PolicyObservation and all(_ref(ref) for ref in (
            value.reference, value.issuer, value.policy, value.definition, value.subject, value.execution))
            and value.reference.owner == value.issuer.owner and type(value.phase) is str
            and type(value.disposition) is str and _window(value.observed_at, value.expires_at)
            and value.expires_at < TICK_LIMIT and value.reference.digest == content_digest(value))


def _version(reference):
    return reference.owner, reference.identity, reference.revision


def _use_problem(selected, observed, definition, issuer, now):
    if (type(selected) is not PolicyUse or type(observed) is not PolicyUse or not _ref(issuer)
            or not _tick(now)):
        return 'gate-policy-input'
    for value in (selected, observed):
        if not _policy(value.policy) or not _execution(value.execution):
            return 'gate-policy-record'
        if not _observation(value.selection) or not _observation(value.current):
            return 'gate-policy-observation'
    if selected != observed:
        return 'gate-policy-selection'

    policy, execution = observed.policy, observed.execution
    selected_at, current = observed.selection, observed.current
    rules = definition.rules
    if (policy.reference, policy.issuer, policy.gate, policy.contract) != (
            rules.policy, issuer, definition.gate, definition.contract):
        return 'gate-policy-definition-binding'
    if ((execution.definition, execution.branch, execution.evaluator, execution.fixture,
         execution.policy, execution.profile) != (
            definition.reference, definition.branch, rules.evaluator, rules.fixture, policy.reference, rules.profile)
            or definition.branch == 'ContractRevision' and execution.subject != definition.contract):
        return 'gate-policy-execution-binding'

    for observation, phase in ((selected_at, 'pre-execution'), (current, 'consumption')):
        if (observation.issuer, observation.policy, observation.definition, observation.subject,
            observation.execution, observation.phase) != (
                issuer, policy.reference, definition.reference, execution.subject, execution.reference, phase):
            return 'gate-policy-observation-binding'
        if observation.disposition != 'current':
            return 'gate-policy-source-current'
    if len({_version(ref) for ref in (policy.reference, selected_at.reference, current.reference)}) != 3:
        return 'gate-policy-version-conflict'
    if (not policy.issued_at <= selected_at.observed_at < execution.starts_at <= now < policy.expires_at
            or execution.starts_at >= selected_at.expires_at or current.observed_at != now):
        return 'gate-policy-order-or-validity'
    return None


def compare_policy_use(gate, selected, observed, *, policy_issuer, frames, reader, lineage, now, root, verify):
    """Compare exact policy versions and pre-execution and current source proofs."""
    return _compare_policy_use(gate, selected, observed, policy_issuer=policy_issuer, frames=frames,
                               result_issuer=reader, reader=reader, lineage=lineage, evaluation_at=now,
                               now=now, root=root, verify=verify)


def _compare_policy_use(gate, selected, observed, *, policy_issuer, frames, result_issuer, reader, lineage,
                        evaluation_at, now, root, verify):
    if type(gate) is not DefinitionInputs:
        return Result('unresolved', 'gate-policy-definition-input')
    checked = compare_definition(gate.selected, gate.definition, gate.rules, gate.selected_contract,
                                 gate.contract, gate.members, root=root)
    if checked.state != 'revalidated':
        return checked
    problem = _use_problem(selected, observed, gate.definition, policy_issuer, evaluation_at)
    if problem is not None:
        return Result('unresolved', problem)
    if (not _ref(reader) or result_issuer != gate.definition.rules.result_issuer or not _ref(lineage)
            or not _tick(now) or evaluation_at > now):
        return Result('unresolved', 'gate-policy-consumer')
    if type(frames) is not tuple or len(frames) != 2:
        return Result('unresolved', 'gate-policy-proof-coverage')

    execution = observed.execution
    for frame, observation in zip(frames, (observed.selection, observed.current)):
        evidence = Evidence(observation.reference, 'gate-policy-observation', policy_issuer,
                            execution.definition, execution.subject, execution.reference, execution.scope)
        if (type(frame) is not VerificationFrame or not _request(frame.request)
                or frame.selected_evidence != evidence or frame.observed_evidence != evidence
                or (frame.request.reader, frame.request.lineage, frame.request.purpose) != (
                    reader, lineage, READ_PURPOSE)):
            return Result('unresolved', 'gate-policy-proof-binding')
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
            return Result('unresolved', 'gate-policy-trust-changed')
    return Result('revalidated', 'gate-policy-use-fixture-only')
