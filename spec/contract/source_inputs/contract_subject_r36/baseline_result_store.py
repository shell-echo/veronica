"""Local immutable history of the bounded baseline assessment candidate."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, _ref, _window

from .artifact_assessment import _canonical
from .artifact_result_store import Change, ResultStore, _require
from .baseline_assessment import BaselineClosure, _closure, _predecessor_receipts, compare_baseline_assessment
from .baseline_predecessors import _access_refs, _references, _reference_versions
from .dependency_lock_result_store import _decode_bound_result
from .gate_applicability import _SUBJECT_OWNER
from .gate_policy import TICK_LIMIT, _version
from .dependency_lock_predecessor import _consistent_versions
from .gate_result_binding import ResultBinding, _binding
from .gate_result_verdicts import VerdictCandidate, _candidate
from .subject import digest_bytes


ISSUE_PURPOSE = 'baseline-result-issuance'


@dataclass(frozen=True)
class BaselineResult:
    binding: ResultBinding
    closure: BaselineClosure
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
class BaselineChange(Change):
    candidate: BaselineResult


@dataclass(frozen=True)
class IssuanceObservation:
    reference: Ref
    issuer: Ref
    command: BaselineChange
    status: str
    observed_at: int
    expires_at: int


def issuance_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    del content['command']['observation']['digest']
    return digest_bytes(_canonical({'profile': 'r36-baseline-result-issuance-fixture-v1', 'content': content}))


def _decode(raw):
    return _decode_bound_result(raw, BaselineResult, BaselineClosure, BaselineChange)


class BaselineResultStore(ResultStore):
    """Preserve the exact three-layer result in its own journal format."""

    _format = 'r36-baseline-result-history-fixture-v1'
    _change_type = BaselineChange
    _decode_change = staticmethod(_decode)
    _max_event_bytes = 65_536
    _revocation_bytes = 4096

    @staticmethod
    def _candidate_valid(candidate):
        return (type(candidate) is BaselineResult and _binding(candidate.binding) and _closure(candidate.closure)
                and _candidate(candidate.verdict) and candidate.closure.binding == candidate.binding.reference
                and candidate.verdict.closure == candidate.closure.reference
                and candidate.binding.subject.branch == 'ApplicationBaselineRevision'
                and candidate.subject.owner == _SUBJECT_OWNER['ApplicationBaselineRevision']
                and 5 <= len(candidate.verdict.verdicts) <= 30
                and candidate.verdict.completed_at <= candidate.valid_from)

    def _history(self):
        head, entries, identities, evaluations = super()._history()
        _require(_consistent_versions(_references(tuple(receipt.change for _, receipt in entries.values()))),
                 'baseline-result-version-conflict')
        return head, entries, identities, evaluations

    def record(self, *, selected, observed, selected_issuer, issuer, issuer_frame, gate, selected_baseline, baseline,
               applicability, policy, predicates, measurements, evidence, predecessors, producer, reader, lineage,
               now, root, verify):
        """Verify the exact issuance command and all candidate inputs in the append transaction."""
        _require(type(observed) is BaselineChange and observed.action in ('issue', 'replace'), 'result-record-action')

        def verify_new():
            candidate = observed.candidate
            for observation in (selected_issuer, issuer):
                _require(type(observation) is IssuanceObservation and _ref(observation.reference)
                         and _ref(observation.issuer) and observation.issuer == candidate.issuer
                         and observation.reference.owner == candidate.issuer.owner
                         and observation.reference == observed.observation
                         and type(observation.status) is str and observation.status == 'authorized-current'
                         and _window(observation.observed_at, observation.expires_at)
                         and observation.observed_at == now and observation.expires_at < TICK_LIMIT
                         and self._encode(observation.command) == self._encode(observed)
                         and observation.reference.digest == issuance_digest(observation), 'result-change-issuer')
            _require(selected_issuer == issuer, 'result-change-issuer')
            # Use the result binding's selected execution and the verified policy scope.
            _require(type(issuer_frame) is VerificationFrame and _request(issuer_frame.request)
                     and (issuer_frame.request.reader, issuer_frame.request.lineage, issuer_frame.request.purpose) ==
                     (reader, lineage, ISSUE_PURPOSE), 'baseline-issuance-proof')
            proof = Evidence(issuer.reference, 'baseline-result-issuance', candidate.issuer, candidate.definition,
                             candidate.subject, candidate.assessment, issuer_frame.request.evidence.scope)
            _require(issuer_frame.selected_evidence == proof and issuer_frame.observed_evidence == proof,
                     'baseline-issuance-proof')
            checked = verify_current(
                issuer_frame.store, issuer_frame.policy, issuer_frame.selected_evidence, issuer_frame.observed_evidence,
                issuer_frame.cut, issuer_frame.tag, request=issuer_frame.request,
                expected_handling=issuer_frame.selected_handling, handling=issuer_frame.handling,
                expected_authorization=issuer_frame.selected_authorization, authorization=issuer_frame.authorization,
                now=now, verify=verify,
            )
            _require(checked.state == 'revalidated', checked.reason)
            checked = compare_baseline_assessment(
                gate, selected_baseline, baseline, selected.candidate.verdict, candidate.verdict, candidate.closure,
                candidate.binding, applicability, policy, predicates, measurements, evidence, predecessors,
                producer=producer, reader=reader, lineage=lineage, now=now, root=root, verify=verify,
            )
            _require(checked.state == 'revalidated', checked.reason)
            _require(proof.scope == policy.observed.execution.scope, 'baseline-issuance-proof')
            receipts = _predecessor_receipts(predecessors, now)
            _require(receipts is not None, 'baseline-issuance-predecessor-changed')
            prior = (baseline, gate, candidate, applicability, policy, predicates, measurements, evidence, predecessors,
                     *(receipt.change for receipt in receipts))
            new_refs = (observed.observation, observed.authorization, *_access_refs((issuer_frame,)))
            versions = {_version(ref) for ref in new_refs}
            _require(len(versions) == len(new_refs) and not versions.intersection(_reference_versions(prior))
                     and _consistent_versions(_references((prior, issuer, issuer_frame))),
                     'baseline-issuance-version-conflict')
            _require(_read_policy(issuer_frame.store, issuer_frame.policy, issuer_frame.request, now) is not None,
                     'baseline-issuance-trust-changed')

        return self._append(selected, observed, now, verify_new)
