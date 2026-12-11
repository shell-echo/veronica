"""Finite composition of source evidence and Memory use revalidation; no read/use authority."""
from dataclasses import dataclass

from memory_use import Observation, Request, revalidate
from source_evidence_successor import verify


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    evidence_revalidated: bool = False
    revalidated: bool = False
    unresolved: bool = True
    eligible: bool = False
    read_authorized: bool = False
    use_authorized: bool = False


def compose(cut_ref, record_refs, declared_purpose, declared_lineage, declared_representation,
            observation, request, expected_evidence, actual_evidence, evidence_record_refs,
            evidence_cut_refs):
    """Require evidence and consumer checks in sequence; never grant permission."""
    evidence = verify(expected_evidence, actual_evidence, evidence_record_refs, evidence_cut_refs)
    if evidence.state != 'revalidated':
        return Result(evidence.state, 'evidence-' + evidence.reason)
    if evidence_record_refs != record_refs or evidence_cut_refs != (cut_ref,):
        return Result('unresolved', 'evidence-consumer-binding')
    consumer = revalidate(cut_ref, record_refs, declared_purpose, declared_lineage,
                          declared_representation, observation, request)
    if not consumer.revalidated:
        return Result(consumer.state, 'consumer-' + consumer.reason,
                      evidence_revalidated=True)
    return Result('revalidated', 'evidence-and-consumer-checkpoint-only',
                  evidence_revalidated=True, revalidated=True)
