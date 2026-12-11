"""Finite composition of read admission and Memory evidence/consumer checks."""
from dataclasses import dataclass

from evidence_revalidation import compose as compose_evidence
from read_admission import validate as validate_admission


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    admission_revalidated: bool = False
    evidence_revalidated: bool = False
    consumer_revalidated: bool = False
    revalidated: bool = False
    unresolved: bool = True
    read_authorized: bool = False
    bytes_returned: bool = False
    use_authorized: bool = False


def compose(admission_expected, admission_actual, *, cut_ref, purpose_ref,
            representation_ref, request_ref, consumer_ref, record_refs,
            declared_purpose, declared_lineage, declared_representation,
            observation, request, expected_evidence, actual_evidence,
            evidence_record_refs, evidence_cut_refs):
    admission = validate_admission(admission_expected, admission_actual)
    if admission.state != 'revalidated':
        return Result(admission.state, 'admission-' + admission.reason)
    if admission_expected.outcome != 'allowed':
        return Result('blocked', 'admission-outcome-not-allowed', admission_revalidated=True)
    if (
        admission_expected.target_cut_ref != cut_ref
        or admission_expected.purpose_ref != purpose_ref
        or admission_expected.representation_ref != representation_ref
        or admission_expected.purpose_ref != declared_purpose
        or admission_expected.representation_ref != declared_representation
        or admission_expected.request_ref != request_ref
        or admission_expected.consumer_ref != consumer_ref
    ):
        return Result('unresolved', 'admission-consumer-binding', admission_revalidated=True)
    evidence = compose_evidence(
        cut_ref, record_refs, declared_purpose, declared_lineage,
        declared_representation, observation, request, expected_evidence,
        actual_evidence, evidence_record_refs, evidence_cut_refs,
    )
    if not evidence.evidence_revalidated:
        return Result(evidence.state, 'evidence-' + evidence.reason,
                      admission_revalidated=True)
    if not evidence.revalidated:
        return Result(evidence.state, 'consumer-' + evidence.reason,
                      admission_revalidated=True, evidence_revalidated=True)
    return Result(
        'revalidated', 'admission-evidence-consumer-checkpoint-only',
        admission_revalidated=True, evidence_revalidated=True,
        consumer_revalidated=True, revalidated=True,
    )
