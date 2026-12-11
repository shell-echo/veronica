"""Normative r36 B07 definitions, self-sealed validators, and deterministic selection helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.gate_policy import _tick
from data_handling_r36.common import (
    DataLineage,
    content_digest,
    lineage_valid,
    owner_ref,
    token_tuple_valid,
    window_active,
)
from evidence_trust_r36.model import Ref, _ref, _token, _window


CAPABILITY_GOV_OWNER = 'Capability Governance Authority'
TRANSFORMATION_OWNER = 'Transformation Semantics Authority'
OFFERING_OWNER = 'Offering Authority'
SELECTION_OWNER = 'Selection Authority'
CAPABILITY_OP_OWNER = 'Capability Operation Authority'

CAPABILITY_GOV_FORMAT = 'r36-bp02-capability-governance-store-v1'
TRANSFORMATION_FORMAT = 'r36-bp02-transformation-semantics-store-v1'
OFFERING_FORMAT = 'r36-bp02-offering-authority-store-v1'
SELECTION_FORMAT = 'r36-bp02-selection-authority-store-v1'
CAPABILITY_OP_FORMAT = 'r36-bp02-capability-operation-store-v1'

SELECTION_OUTCOMES = frozenset(('selected', 'denied', 'unresolved'))
COMPLETION_OUTCOMES = frozenset(('succeeded', 'failed', 'unresolved'))


@dataclass(frozen=True)
class CapabilityDefinition:
    reference: Ref
    capability_identity: str
    scope_ref: Ref
    lineage: DataLineage
    operations: tuple
    discoverable: bool
    resolvable: bool
    source_command_ref: Ref


@dataclass(frozen=True)
class SkillDefinition:
    reference: Ref
    skill_identity: str
    capability_ref: Ref
    lineage: DataLineage
    declared_operations: tuple
    source_command_ref: Ref


@dataclass(frozen=True)
class TransformationDefinition:
    reference: Ref
    transformation_identity: str
    lineage: DataLineage
    input_schema_ref: Ref
    output_schema_ref: Ref
    deterministic: bool
    source_command_ref: Ref


@dataclass(frozen=True)
class OfferingDeclaration:
    reference: Ref
    offering_identity: str
    capability_ref: Ref
    provider_binding_ref: Ref
    lineage: DataLineage
    priority: int
    valid_from: int
    expires_at: int
    active: bool
    source_command_ref: Ref


@dataclass(frozen=True)
class SelectionDecision:
    reference: Ref
    decision_identity: str
    capability_ref: Ref
    selected_offering_ref: Optional[Ref]
    candidate_offering_refs: tuple
    lineage: DataLineage
    outcome: str
    valid_from: int
    expires_at: int
    revoked: bool
    revocation_reason: Optional[str]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class CapabilityCompletionRecord:
    reference: Ref
    completion_identity: str
    selection_ref: Ref
    capability_ref: Ref
    offering_ref: Ref
    operation: str
    lineage: DataLineage
    has_unknown_effects: bool
    outcome: str
    result_ref: Optional[Ref]
    source_command_ref: Ref


def ref_sort_key(item: Ref) -> tuple:
    return (item.owner, item.identity, item.revision, item.digest)


def canonical_ref_tuple(refs, *, expected_owner: Optional[str] = None, allow_empty: bool = False) -> bool:
    if type(refs) is not tuple:
        return False
    if not allow_empty and len(refs) == 0:
        return False
    for item in refs:
        if expected_owner is not None:
            if not owner_ref(item, expected_owner):
                return False
        elif not _ref(item):
            return False
    keys = [ref_sort_key(item) for item in refs]
    return len(set(keys)) == len(keys) and keys == sorted(keys)


def capability_definition_valid(record) -> bool:
    return (
        type(record) is CapabilityDefinition
        and owner_ref(record.reference, CAPABILITY_GOV_OWNER)
        and record.reference.revision == '1'
        and _token(record.capability_identity)
        and record.reference.identity == record.capability_identity
        and _ref(record.scope_ref)
        and lineage_valid(record.lineage)
        and token_tuple_valid(record.operations, allow_empty=False)
        and type(record.discoverable) is bool
        and type(record.resolvable) is bool
        and owner_ref(record.source_command_ref, CAPABILITY_GOV_OWNER)
        and record.reference.digest == content_digest(record, CAPABILITY_GOV_FORMAT)
    )


def skill_definition_valid(record) -> bool:
    return (
        type(record) is SkillDefinition
        and owner_ref(record.reference, CAPABILITY_GOV_OWNER)
        and record.reference.revision == '1'
        and _token(record.skill_identity)
        and record.reference.identity == record.skill_identity
        and owner_ref(record.capability_ref, CAPABILITY_GOV_OWNER)
        and lineage_valid(record.lineage)
        and token_tuple_valid(record.declared_operations, allow_empty=False)
        and owner_ref(record.source_command_ref, CAPABILITY_GOV_OWNER)
        and record.reference.digest == content_digest(record, CAPABILITY_GOV_FORMAT)
    )


def transformation_definition_valid(record) -> bool:
    return (
        type(record) is TransformationDefinition
        and owner_ref(record.reference, TRANSFORMATION_OWNER)
        and record.reference.revision == '1'
        and _token(record.transformation_identity)
        and record.reference.identity == record.transformation_identity
        and lineage_valid(record.lineage)
        and _ref(record.input_schema_ref)
        and _ref(record.output_schema_ref)
        and record.input_schema_ref != record.output_schema_ref
        and type(record.deterministic) is bool
        and owner_ref(record.source_command_ref, TRANSFORMATION_OWNER)
        and record.reference.digest == content_digest(record, TRANSFORMATION_FORMAT)
    )


def offering_declaration_valid(record) -> bool:
    return (
        type(record) is OfferingDeclaration
        and owner_ref(record.reference, OFFERING_OWNER)
        and record.reference.revision == '1'
        and _token(record.offering_identity)
        and record.reference.identity == record.offering_identity
        and owner_ref(record.capability_ref, CAPABILITY_GOV_OWNER)
        and _ref(record.provider_binding_ref)
        and lineage_valid(record.lineage)
        and type(record.priority) is int and 0 <= record.priority <= 10_000
        and _window(record.valid_from, record.expires_at)
        and type(record.active) is bool
        and owner_ref(record.source_command_ref, OFFERING_OWNER)
        and record.reference.digest == content_digest(record, OFFERING_FORMAT)
    )


def selection_decision_valid(record) -> bool:
    if type(record) is not SelectionDecision or not owner_ref(record.reference, SELECTION_OWNER):
        return False
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None and record.revoked is False)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, SELECTION_OWNER)
            and record.previous_ref.identity == record.decision_identity
            and record.revoked is True
        )
    )
    selected_ok = (
        (
            record.outcome == 'selected'
            and owner_ref(record.selected_offering_ref, OFFERING_OWNER)
            and record.selected_offering_ref in record.candidate_offering_refs
        )
        or (record.outcome in ('denied', 'unresolved') and record.selected_offering_ref is None)
    )
    return (
        _token(record.decision_identity)
        and record.reference.identity == record.decision_identity
        and owner_ref(record.capability_ref, CAPABILITY_GOV_OWNER)
        and canonical_ref_tuple(record.candidate_offering_refs, expected_owner=OFFERING_OWNER, allow_empty=True)
        and lineage_valid(record.lineage)
        and type(record.outcome) is str and record.outcome in SELECTION_OUTCOMES
        and selected_ok
        and _window(record.valid_from, record.expires_at)
        and type(record.revoked) is bool
        and (
            (record.revoked is False and record.revocation_reason is None)
            or (record.revoked is True and _token(record.revocation_reason))
        )
        and rev_ok
        and owner_ref(record.source_command_ref, SELECTION_OWNER)
        and record.reference.digest == content_digest(record, SELECTION_FORMAT)
    )


def completion_record_valid(record) -> bool:
    return (
        type(record) is CapabilityCompletionRecord
        and owner_ref(record.reference, CAPABILITY_OP_OWNER)
        and record.reference.revision == '1'
        and _token(record.completion_identity)
        and record.reference.identity == record.completion_identity
        and owner_ref(record.selection_ref, SELECTION_OWNER)
        and owner_ref(record.capability_ref, CAPABILITY_GOV_OWNER)
        and owner_ref(record.offering_ref, OFFERING_OWNER)
        and _token(record.operation)
        and lineage_valid(record.lineage)
        and type(record.has_unknown_effects) is bool
        and type(record.outcome) is str and record.outcome in COMPLETION_OUTCOMES
        and (not record.has_unknown_effects or record.outcome == 'unresolved')
        and (record.result_ref is None or _ref(record.result_ref))
        and owner_ref(record.source_command_ref, CAPABILITY_OP_OWNER)
        and record.reference.digest == content_digest(record, CAPABILITY_OP_FORMAT)
    )


def choose_deterministic_offering(
    capability: CapabilityDefinition,
    offerings: tuple,
    *,
    lineage: DataLineage,
    now: int,
) -> Optional[OfferingDeclaration]:
    """Deterministically pick the highest-priority (lowest integer, then lexical identity) eligible offering."""
    _require(capability_definition_valid(capability), 'selection-invalid-capability')
    _require(lineage_valid(lineage) and capability.lineage == lineage, 'selection-lineage-mismatch')
    _require(_tick(now), 'selection-invalid-time')
    _require(type(offerings) is tuple, 'selection-offerings-type')
    if not capability.resolvable:
        return None
    eligible = []
    seen_ids = set()
    for off in offerings:
        _require(offering_declaration_valid(off), 'selection-invalid-offering')
        _require(off.offering_identity not in seen_ids, 'selection-duplicate-offering')
        seen_ids.add(off.offering_identity)
        if (
            off.active
            and off.capability_ref == capability.reference
            and off.lineage == lineage
            and window_active(off.valid_from, off.expires_at, now)
        ):
            eligible.append(off)
    if not eligible:
        return None
    eligible.sort(key=lambda item: (item.priority, item.offering_identity))
    return eligible[0]


def verify_selection_consumption(
    decision: SelectionDecision,
    *,
    expected_capability: Ref,
    expected_offering: Ref,
    lineage: DataLineage,
    now: int,
) -> bool:
    """Fail-closed consumption check for downstream B09/B07 consumers of SelectionDecision."""
    _require(selection_decision_valid(decision), 'selection-consume-invalid-decision')
    _require(owner_ref(expected_capability, CAPABILITY_GOV_OWNER), 'selection-consume-capability')
    _require(owner_ref(expected_offering, OFFERING_OWNER), 'selection-consume-offering')
    _require(lineage_valid(lineage) and decision.lineage == lineage, 'selection-consume-lineage')
    _require(_tick(now), 'selection-consume-time')
    _require(not decision.revoked, 'selection-consume-revoked')
    _require(decision.outcome == 'selected', 'selection-consume-not-selected')
    _require(decision.capability_ref == expected_capability, 'selection-consume-capability-mismatch')
    _require(decision.selected_offering_ref == expected_offering, 'selection-consume-offering-mismatch')
    _require(window_active(decision.valid_from, decision.expires_at, now), 'selection-consume-window-inactive')
    return True
