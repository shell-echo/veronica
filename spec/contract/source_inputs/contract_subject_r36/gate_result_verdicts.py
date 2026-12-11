"""Compare verdicts and validity of one unissued dependency-lock result fixture."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.model import Ref, Result, _ref, _token, _window

from .artifact_assessment import _canonical
from .artifact_result import OUTCOMES
from .gate_policy import TICK_LIMIT, _tick
from .gate_result_closure import _compare_result_closure
from .subject import digest_bytes


@dataclass(frozen=True)
class ObligationVerdict:
    identity: str
    outcome: str
    reason: str


@dataclass(frozen=True)
class VerdictCandidate:
    reference: Ref
    closure: Ref
    producer: Ref
    completed_at: int
    verdicts: tuple
    outcome: str
    reason: str
    valid_from: int
    expires_at: int


def candidate_digest(candidate):
    content = asdict(candidate)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-gate-result-verdict-candidate-fixture-v1', 'content': content}))


def verdict_bytes(execution, obligation, producer, completed_at, verdict):
    """Encode the bounded assertion made by the selected assessment producer."""
    return _canonical({
        'profile': 'r36-gate-result-verdict-fixture-v1',
        'execution': asdict(execution.reference), 'obligation': obligation.identity,
        'predicate': asdict(obligation.predicate), 'evidence_rule': asdict(obligation.evidence_rule),
        'producer': asdict(producer), 'completed_at': completed_at,
        'outcome': verdict.outcome, 'reason': verdict.reason,
    })


def _verdict(value):
    return (type(value) is ObligationVerdict and _token(value.identity) and type(value.outcome) is str
            and value.outcome in OUTCOMES and _token(value.reason))


def _candidate(value):
    return (type(value) is VerdictCandidate and all(_ref(ref) for ref in (value.reference, value.closure, value.producer))
            and type(value.verdicts) is tuple and all(_verdict(verdict) for verdict in value.verdicts)
            and type(value.outcome) is str and value.outcome in OUTCOMES and _token(value.reason)
            and _tick(value.completed_at) and _window(value.valid_from, value.expires_at) and value.expires_at < TICK_LIMIT
            and value.reference.owner == value.closure.owner and value.reference.digest == candidate_digest(value))


def compare_verdict_candidate(gate, subject, selected, observed, closure, binding, applicability, policy, predecessor,
                              evidence, *, producer, reader, lineage, now, root, verify):
    """Verify a selected result's verdict assertions without issuing a GateResult."""
    return _compare_verdict_candidate(gate, subject, selected, observed, closure, binding, applicability, policy,
                                      predecessor, evidence, producer=producer, result_issuer=reader, reader=reader,
                                      lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify)


def _compare_verdict_candidate(gate, subject, selected, observed, closure, binding, applicability, policy, predecessor,
                               evidence, *, producer, result_issuer, reader, lineage, evaluation_at, now, root, verify):
    if not _candidate(selected) or not _candidate(observed) or selected != observed:
        return Result('unresolved', 'gate-result-verdict-selection')
    if not _ref(producer) or observed.producer != producer or not _tick(now):
        return Result('unresolved', 'gate-result-verdict-inputs')

    checked = _compare_result_closure(gate, subject, closure, closure, binding, applicability, policy, predecessor,
                                      evidence, result_issuer=result_issuer, reader=reader, lineage=lineage,
                                      evaluation_at=evaluation_at, now=now, root=root, verify=verify)
    if checked.state != 'revalidated':
        return checked
    if observed.closure != closure.reference or observed.reference.owner != result_issuer.owner:
        return Result('unresolved', 'gate-result-verdict-binding')

    execution = policy.observed.execution
    if not execution.starts_at <= observed.completed_at <= observed.valid_from <= evaluation_at <= now < observed.expires_at:
        return Result('unresolved', 'gate-result-verdict-validity')
    obligations = gate.definition.rules.obligations
    if tuple(verdict.identity for verdict in observed.verdicts) != tuple(row.identity for row in obligations):
        return Result('unresolved', 'gate-result-verdict-coverage')
    for obligation, verdict, item, payload in zip(obligations, observed.verdicts, evidence.manifest.items,
                                                  evidence.payloads):
        if item.producer != producer or payload.content != verdict_bytes(execution, obligation, producer,
                                                                         observed.completed_at, verdict):
            return Result('unresolved', 'gate-result-verdict-content')

    outcomes = {verdict.outcome for verdict in observed.verdicts}
    if 'failed' in outcomes:
        outcome, reason = 'failed', 'fixture-obligation-violation'
    elif 'unresolved' in outcomes:
        outcome, reason = 'unresolved', 'fixture-obligation-gap'
    else:
        outcome, reason = 'passed', 'fixture-obligations-passed'
    if (observed.outcome, observed.reason) != (outcome, reason):
        return Result('unresolved', 'gate-result-verdict-outcome')
    return Result('revalidated', 'gate-result-verdict-fixture-only')
