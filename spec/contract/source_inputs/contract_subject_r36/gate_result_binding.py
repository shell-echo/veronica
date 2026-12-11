"""Compare the definition, subject and execution bindings of one unissued result fixture."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.current_verification import _read_policy
from evidence_trust_r36.model import Ref, Result, _ref

from .artifact_assessment import _canonical
from .gate_applicability import Applicability, RuleObservation, Subject, _subject, _compare_applicability
from .gate_policy import PolicyUse, _tick, _compare_policy_use
from .subject import digest_bytes


@dataclass(frozen=True)
class ApplicabilityInputs:
    selected: Applicability
    observed: Applicability
    rule_cut: RuleObservation
    issuer: Ref
    rule_issuer: Ref
    frames: tuple


@dataclass(frozen=True)
class PolicyInputs:
    selected: PolicyUse
    observed: PolicyUse
    issuer: Ref
    frames: tuple


@dataclass(frozen=True)
class ResultBinding:
    reference: Ref
    issuer: Ref
    definition: Ref
    subject: Subject
    applicability: Ref
    applicability_rule_cut: Ref
    policy: Ref
    policy_selection: Ref
    policy_current: Ref
    execution: Ref


def binding_digest(binding):
    content = asdict(binding)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-gate-result-binding-fixture-v1', 'content': content}))


def _binding(value):
    return (type(value) is ResultBinding and _subject(value.subject)
            and all(_ref(ref) for ref in (value.reference, value.issuer, value.definition, value.applicability,
                                        value.applicability_rule_cut, value.policy, value.policy_selection,
                                        value.policy_current, value.execution))
            and value.reference.owner == value.issuer.owner and value.reference.digest == binding_digest(value))


def compare_result_binding(gate, subject, selected, observed, applicability, policy, *, reader, lineage, now, root,
                           verify):
    """Revalidate both groups of fixture inputs against one selected result binding."""
    return _compare_result_binding(gate, subject, selected, observed, applicability, policy, result_issuer=reader,
                                    reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify)


def _compare_result_binding(gate, subject, selected, observed, applicability, policy, *, result_issuer, reader,
                            lineage, evaluation_at, now, root, verify):
    if type(applicability) is not ApplicabilityInputs or type(policy) is not PolicyInputs or not _tick(now):
        return Result('unresolved', 'gate-result-binding-inputs')
    if not _binding(selected) or not _binding(observed) or selected != observed:
        return Result('unresolved', 'gate-result-binding-selection')
    if observed.issuer != result_issuer or observed.subject != subject:
        return Result('unresolved', 'gate-result-binding-context')

    checked = _compare_applicability(
        gate, subject, applicability.selected, applicability.observed, applicability.rule_cut,
        issuer=applicability.issuer, rule_issuer=applicability.rule_issuer, frames=applicability.frames,
        result_issuer=result_issuer, reader=reader, lineage=lineage, evaluation_at=evaluation_at,
        now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    decision = applicability.observed
    if (observed.definition, observed.applicability, observed.applicability_rule_cut) != (
            decision.definition, decision.reference, applicability.rule_cut.reference):
        return Result('unresolved', 'gate-result-binding-applicability')

    checked = _compare_policy_use(gate, policy.selected, policy.observed, policy_issuer=policy.issuer,
                                  frames=policy.frames, result_issuer=result_issuer, reader=reader, lineage=lineage,
                                  evaluation_at=evaluation_at, now=now, root=root, verify=verify)
    if checked.state != 'revalidated':
        return checked
    use = policy.observed
    execution = use.execution
    if (execution.subject, execution.branch, execution.purpose, execution.scope) != (
            subject.reference, subject.branch, subject.purpose, decision.scope):
        return Result('unresolved', 'gate-result-binding-execution-context')
    if (observed.policy, observed.policy_selection, observed.policy_current, observed.execution) != (
            use.policy.reference, use.selection.reference, use.current.reference, execution.reference):
        return Result('unresolved', 'gate-result-binding-policy-execution')

    # The policy-use verification may have invalidated an earlier applicability proof.
    for frame in applicability.frames + policy.frames:
        if _read_policy(frame.store, frame.policy, frame.request, now) is None:
            return Result('unresolved', 'gate-result-binding-trust-changed')
    return Result('revalidated', 'gate-result-binding-fixture-only')
