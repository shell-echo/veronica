"""Reuse the local result history for one bounded dependency-lock fixture."""

from dataclasses import dataclass
import json

from evidence_trust_r36.model import Ref, _ref, _window

from .artifact_result_store import Change, ResultStore, _require
from .gate_applicability import Subject, _SUBJECT_OWNER
from .gate_result_binding import ResultBinding, _binding
from .gate_result_closure import ResultClosure, _closure
from .gate_result_verdicts import ObligationVerdict, VerdictCandidate, _candidate, compare_verdict_candidate


@dataclass(frozen=True)
class LockResult:
    binding: ResultBinding
    closure: ResultClosure
    verdict: VerdictCandidate

    @property
    def reference(self):
        return self.verdict.reference

    @property
    def definition(self):
        return self.binding.definition

    @property
    def subject(self):
        return self.binding.subject.reference

    @property
    def issuer(self):
        return self.binding.issuer

    @property
    def assessment(self):
        return self.binding.execution

    @property
    def valid_from(self):
        return self.verdict.valid_from

    @property
    def expires_at(self):
        return self.verdict.expires_at


@dataclass(frozen=True)
class LockChange(Change):
    candidate: LockResult


@dataclass(frozen=True)
class IssuanceObservation:
    issuer: Ref
    command: LockChange
    status: str
    observed_at: int
    expires_at: int


def _decode_bound_result(raw, result_type, closure_type, change_type):
    change = json.loads(raw)['change']
    candidate = change['candidate']
    binding, closure, verdict = (candidate[name] for name in ('binding', 'closure', 'verdict'))
    subject = binding.pop('subject')
    subject['reference'] = Ref(**subject['reference'])
    binding = ResultBinding(
        subject=Subject(**subject), **{name: Ref(**value) for name, value in binding.items()})
    closure = closure_type(**{name: Ref(**value) for name, value in closure.items()})
    for name in ('reference', 'closure', 'producer'):
        verdict[name] = Ref(**verdict[name])
    verdict['verdicts'] = tuple(ObligationVerdict(**row) for row in verdict['verdicts'])
    change['candidate'] = result_type(binding, closure, VerdictCandidate(**verdict))
    for name in ('observation', 'authorization'):
        change[name] = Ref(**change[name])
    if change['revocation_reason'] is not None:
        change['revocation_reason'] = Ref(**change['revocation_reason'])
    return change_type(**change)


def _decode(raw):
    return _decode_bound_result(raw, LockResult, ResultClosure, LockChange)


class LockResultStore(ResultStore):
    """Keep one independent dependency-lock history with the shared journal rules."""

    _format = 'r36-dependency-lock-result-history-fixture-v1'
    _change_type = LockChange
    _decode_change = staticmethod(_decode)

    @staticmethod
    def _candidate_valid(candidate):
        return (type(candidate) is LockResult and _binding(candidate.binding) and _closure(candidate.closure)
                and _candidate(candidate.verdict) and candidate.closure.binding == candidate.binding.reference
                and candidate.verdict.closure == candidate.closure.reference
                and candidate.binding.subject.branch == 'ApplicationDependencyLockRevision'
                and candidate.subject.owner == _SUBJECT_OWNER['ApplicationDependencyLockRevision']
                and candidate.verdict.completed_at <= candidate.valid_from)

    def record(self, *, selected, observed, selected_issuer, issuer, gate, subject, applicability, policy,
               predecessor, evidence, producer, reader, lineage, now, root, verify):
        """Append a candidate only after rechecking the exact result and evidence."""
        _require(type(observed) is LockChange and observed.action in ('issue', 'replace'), 'result-record-action')

        def verify_new():
            candidate = observed.candidate
            for observation in (selected_issuer, issuer):
                _require(type(observation) is IssuanceObservation and _ref(observation.issuer)
                         and observation.issuer == candidate.issuer
                         and type(observation.status) is str and observation.status == 'authorized-current'
                         and _window(observation.observed_at, observation.expires_at)
                         and observation.observed_at == now
                         and self._encode(observation.command) == self._encode(observed),
                         'result-change-issuer')
            _require(selected_issuer == issuer, 'result-change-issuer')
            checked = compare_verdict_candidate(
                gate, subject, selected.candidate.verdict, candidate.verdict, candidate.closure, candidate.binding,
                applicability, policy, predecessor, evidence, producer=producer, reader=reader,
                lineage=lineage, now=now, root=root, verify=verify,
            )
            _require(checked.state == 'revalidated', checked.reason)

        return self._append(selected, observed, now, verify_new)
