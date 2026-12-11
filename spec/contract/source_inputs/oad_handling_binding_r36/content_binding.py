"""Zero-writer content binding between Operation Payload, native OAD, Data Handling (DHD), and Classification (DCD)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from data_handling_r36.common import (
    BP03_AUTH_OWNER,
    CLASSIFICATION_OWNER,
    HANDLING_OWNER,
    DataLineage,
    lineage_valid,
    owner_ref,
)
from evidence_trust_r36.model import Ref, _ref, _token
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


DATA_HANDLING_OWNER = HANDLING_OWNER
DATA_CLASSIFICATION_OWNER = CLASSIFICATION_OWNER

OAD_OUTCOMES = frozenset(('authorized', 'denied', 'unresolved'))
DHD_OUTCOMES = frozenset(('allowed', 'denied', 'unresolved'))
DCD_OUTCOMES = frozenset(('classified', 'unresolved'))
ALLOWED_REPRESENTATIONS = frozenset(('native_projection_jcs',))


def _token_tuple(values, *, allow_empty: bool = False) -> bool:
    return (
        type(values) is tuple
        and (allow_empty or len(values) >= 1)
        and len(values) <= 32
        and all(_token(v) for v in values)
        and len(set(values)) == len(values)
    )


def _ref_tuple(values, *, allow_empty: bool = False) -> bool:
    return (
        type(values) is tuple
        and (allow_empty or len(values) >= 1)
        and len(values) <= 32
        and all(_ref(v) for v in values)
    )


# ---------------------------------------------------------------------------
# Operation Payload & OAD Binding Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OperationReadPayload:
    operation: str
    target_ref: Ref
    purpose: str
    representation: str
    destination: str
    environment: str


@dataclass(frozen=True)
class NativeOadDecision:
    reference: Ref
    operation: str
    target_ref: Ref
    purpose: str
    representation: str
    destination: str
    environment: str
    payload_digest: str
    handling_ref: Ref
    lineage: DataLineage
    outcome: str
    reason: str


@dataclass(frozen=True)
class ConsumerOperationRequest:
    payload: OperationReadPayload
    selected_oad_ref: Ref
    handling_ref: Ref
    lineage: DataLineage


@dataclass(frozen=True)
class OperationPayloadSelection:
    expected_payload: OperationReadPayload
    expected_oad_ref: Ref
    expected_handling_ref: Ref


@dataclass(frozen=True)
class OperationPayloadBindingResult:
    payload_digest: str
    oad_ref: Ref
    oad_outcome: str
    content_matches: bool
    permission_granted: bool = field(default=False, init=False)
    currentness_proved: bool = field(default=False, init=False)
    source_authenticated: bool = field(default=False, init=False)
    reservation_consumed: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# Data Handling (DHD) & Data Classification (DCD) Binding Types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProjectionHandlingDecision:
    reference: Ref
    action: str
    purpose: str
    representation: str
    destination: str
    environment: str
    coverage_refs: tuple
    classification_refs: tuple
    lineage: DataLineage
    outcome: str
    reason: str


@dataclass(frozen=True)
class HandlingSelection:
    expected_handling_ref: Ref
    expected_action: str
    expected_purpose: str
    expected_representation: str
    expected_destination: str
    expected_environment: str


@dataclass(frozen=True)
class ProjectionClassificationDecision:
    reference: Ref
    subject_ref: Ref
    source_ref: Ref
    representation: str
    classifier_policy_ref: Ref
    registry_ref: Ref
    evidence_refs: tuple
    outputs: tuple
    lineage: DataLineage
    outcome: str
    reason: str


@dataclass(frozen=True)
class ClassificationSelection:
    expected_ref: Ref
    expected_outcome: str
    expected_outputs: tuple
    expected_reason: str


@dataclass(frozen=True)
class FullProjectionBindingResult:
    payload_digest: str
    oad_ref: Ref
    oad_outcome: str
    handling_ref: Ref
    handling_outcome: str
    classification_refs: tuple
    content_matches: bool
    permission_granted: bool = field(default=False, init=False)
    currentness_proved: bool = field(default=False, init=False)
    source_authenticated: bool = field(default=False, init=False)
    reservation_consumed: bool = field(default=False, init=False)


# ---------------------------------------------------------------------------
# Validators & Zero-Writer Bind Functions
# ---------------------------------------------------------------------------


def payload_canonical_digest(payload: OperationReadPayload) -> str:
    _require(_payload_valid(payload), 'payload-binding-invalid-payload')
    return sha256_digest(canonical_json(asdict(payload)))


def _payload_valid(payload) -> bool:
    return (
        type(payload) is OperationReadPayload
        and payload.operation == 'read'
        and _ref(payload.target_ref)
        and _token(payload.purpose)
        and payload.representation in ALLOWED_REPRESENTATIONS
        and _token(payload.destination)
        and _token(payload.environment)
    )


def _sha256_token(value) -> bool:
    return (
        type(value) is str
        and value.startswith('sha256:')
        and len(value) == 71
        and all(ch in '0123456789abcdef' for ch in value[7:])
    )


def _unique_owner_identities(refs: tuple) -> bool:
    keys = [(r.owner, r.identity) for r in refs]
    return len(keys) == len(set(keys))


def _oad_valid(decision) -> bool:
    return (
        type(decision) is NativeOadDecision
        and owner_ref(decision.reference, BP03_AUTH_OWNER)
        and decision.operation == 'read'
        and _ref(decision.target_ref)
        and _token(decision.purpose)
        and decision.representation in ALLOWED_REPRESENTATIONS
        and _token(decision.destination)
        and _token(decision.environment)
        and _sha256_token(decision.payload_digest)
        and owner_ref(decision.handling_ref, DATA_HANDLING_OWNER)
        and lineage_valid(decision.lineage)
        and decision.outcome in OAD_OUTCOMES
        and _token(decision.reason)
    )


def _dhd_valid(handling) -> bool:
    return (
        type(handling) is ProjectionHandlingDecision
        and owner_ref(handling.reference, DATA_HANDLING_OWNER)
        and handling.action == 'read'
        and _token(handling.purpose)
        and handling.representation in ALLOWED_REPRESENTATIONS
        and _token(handling.destination)
        and _token(handling.environment)
        and _ref_tuple(handling.coverage_refs, allow_empty=False)
        and _unique_owner_identities(handling.coverage_refs)
        and _ref_tuple(handling.classification_refs, allow_empty=False)
        and _unique_owner_identities(handling.classification_refs)
        and all(owner_ref(r, DATA_CLASSIFICATION_OWNER) for r in handling.classification_refs)
        and lineage_valid(handling.lineage)
        and handling.outcome in DHD_OUTCOMES
        and _token(handling.reason)
    )


def _dcd_valid(dcd) -> bool:
    if not (
        type(dcd) is ProjectionClassificationDecision
        and owner_ref(dcd.reference, DATA_CLASSIFICATION_OWNER)
        and _ref(dcd.subject_ref)
        and _ref(dcd.source_ref)
        and dcd.representation in ALLOWED_REPRESENTATIONS
        and _ref(dcd.classifier_policy_ref)
        and _ref(dcd.registry_ref)
        and _ref_tuple(dcd.evidence_refs, allow_empty=(dcd.outcome != 'classified'))
        and _token_tuple(dcd.outputs, allow_empty=(dcd.outcome != 'classified'))
        and lineage_valid(dcd.lineage)
        and dcd.outcome in DCD_OUTCOMES
        and _token(dcd.reason)
    ):
        return False
    # Unresolved DCD must carry empty outputs; classified must carry non-empty outputs & evidence.
    if dcd.outcome == 'unresolved' and len(dcd.outputs) != 0:
        return False
    if dcd.outcome == 'classified' and (len(dcd.outputs) == 0 or len(dcd.evidence_refs) == 0):
        return False
    # Evidence must be unique by (owner, identity); forbid fabricating independence via two revisions of same identity.
    ev_keys = [(r.owner, r.identity) for r in dcd.evidence_refs]
    if len(ev_keys) != len(set(ev_keys)):
        return False
    return True


def bind_operation_payload(
    *,
    payload: OperationReadPayload,
    decision: NativeOadDecision,
    consumer: ConsumerOperationRequest,
    selection: OperationPayloadSelection,
) -> OperationPayloadBindingResult:
    _require(_payload_valid(payload), 'payload-binding-invalid-payload')
    _require(_oad_valid(decision), 'payload-binding-invalid-oad')
    _require(
        type(consumer) is ConsumerOperationRequest
        and _payload_valid(consumer.payload)
        and owner_ref(consumer.selected_oad_ref, BP03_AUTH_OWNER)
        and owner_ref(consumer.handling_ref, DATA_HANDLING_OWNER)
        and lineage_valid(consumer.lineage),
        'payload-binding-invalid-consumer',
    )
    _require(
        type(selection) is OperationPayloadSelection
        and _payload_valid(selection.expected_payload)
        and owner_ref(selection.expected_oad_ref, BP03_AUTH_OWNER)
        and owner_ref(selection.expected_handling_ref, DATA_HANDLING_OWNER),
        'payload-binding-invalid-selection',
    )

    p_digest = payload_canonical_digest(payload)
    _require(payload == selection.expected_payload == consumer.payload, 'payload-binding-payload-mismatch')
    _require(
        decision.reference == selection.expected_oad_ref == consumer.selected_oad_ref,
        'payload-binding-oad-ref-mismatch',
    )
    _require(
        decision.handling_ref == selection.expected_handling_ref == consumer.handling_ref,
        'payload-binding-handling-ref-mismatch',
    )
    _require(decision.lineage == consumer.lineage, 'payload-binding-lineage-mismatch')
    _require(
        decision.payload_digest == p_digest
        and decision.operation == payload.operation
        and decision.target_ref == payload.target_ref
        and decision.purpose == payload.purpose
        and decision.representation == payload.representation
        and decision.destination == payload.destination
        and decision.environment == payload.environment,
        'payload-binding-oad-fields-mismatch',
    )
    all_refs = tuple(_references((payload, decision, consumer, selection)))
    _require(_consistent_versions(all_refs), 'payload-binding-version-fork')

    return OperationPayloadBindingResult(
        payload_digest=p_digest,
        oad_ref=decision.reference,
        oad_outcome=decision.outcome,
        content_matches=True,
    )


def bind_operation_with_handling_and_classification(
    *,
    payload: OperationReadPayload,
    decision: NativeOadDecision,
    consumer: ConsumerOperationRequest,
    selection: OperationPayloadSelection,
    handling: ProjectionHandlingDecision,
    handling_selection: HandlingSelection,
    classifications: tuple,
    classification_selections: tuple,
) -> FullProjectionBindingResult:
    base = bind_operation_payload(
        payload=payload, decision=decision, consumer=consumer, selection=selection,
    )
    _require(_dhd_valid(handling), 'projection-binding-invalid-dhd')
    _require(
        type(handling_selection) is HandlingSelection
        and owner_ref(handling_selection.expected_handling_ref, DATA_HANDLING_OWNER)
        and handling_selection.expected_action == 'read'
        and _token(handling_selection.expected_purpose)
        and handling_selection.expected_representation in ALLOWED_REPRESENTATIONS
        and _token(handling_selection.expected_destination)
        and _token(handling_selection.expected_environment),
        'projection-binding-invalid-handling-selection',
    )
    _require(
        handling.reference == handling_selection.expected_handling_ref == decision.handling_ref,
        'projection-binding-handling-ref-mismatch',
    )
    _require(handling.lineage == decision.lineage, 'projection-binding-handling-lineage-mismatch')
    _require(
        handling.action == handling_selection.expected_action == payload.operation
        and handling.purpose == handling_selection.expected_purpose == payload.purpose
        and handling.representation == handling_selection.expected_representation == payload.representation
        and handling.destination == handling_selection.expected_destination == payload.destination
        and handling.environment == handling_selection.expected_environment == payload.environment,
        'projection-binding-handling-scope-mismatch',
    )
    _require(payload.target_ref in handling.coverage_refs, 'projection-binding-target-uncovered')

    # Authorized OAD cannot contradict a denied or unresolved DHD.
    _require(
        not (decision.outcome == 'authorized' and handling.outcome in ('denied', 'unresolved')),
        'oad-authorized-handling-conflict',
    )

    _require(
        type(classifications) is tuple
        and type(classification_selections) is tuple
        and len(classifications) >= 1
        and len(classifications) == len(classification_selections) == len(handling.classification_refs),
        'projection-binding-classification-count-mismatch',
    )
    for expected_ref, dcd, dcd_sel in zip(handling.classification_refs, classifications, classification_selections):
        _require(_dcd_valid(dcd), 'projection-binding-invalid-dcd')
        _require(
            type(dcd_sel) is ClassificationSelection
            and owner_ref(dcd_sel.expected_ref, DATA_CLASSIFICATION_OWNER)
            and dcd_sel.expected_outcome in DCD_OUTCOMES
            and _token_tuple(dcd_sel.expected_outputs, allow_empty=(dcd_sel.expected_outcome != 'classified'))
            and _token(dcd_sel.expected_reason),
            'projection-binding-invalid-dcd-selection',
        )
        _require(
            dcd.reference == dcd_sel.expected_ref == expected_ref,
            'projection-binding-dcd-ref-mismatch',
        )
        _require(dcd.lineage == handling.lineage, 'projection-binding-dcd-lineage-mismatch')
        _require(dcd.source_ref in handling.coverage_refs, 'projection-binding-dcd-source-uncovered')
        _require(
            not (
                (handling.outcome == 'allowed' or decision.outcome == 'authorized')
                and dcd.outcome != 'classified'
            ),
            'handling-allowed-classification-unresolved',
        )
        _require(
            dcd.representation == payload.representation
            and dcd.outcome == dcd_sel.expected_outcome
            and dcd.outputs == dcd_sel.expected_outputs
            and dcd.reason == dcd_sel.expected_reason,
            'projection-binding-dcd-content-mismatch',
        )

    _require(
        any(dcd.source_ref == payload.target_ref for dcd in classifications),
        'projection-binding-target-unclassified',
    )

    all_refs = tuple(_references((
        payload, decision, consumer, selection, handling, handling_selection,
        classifications, classification_selections,
    )))
    _require(_consistent_versions(all_refs), 'projection-binding-version-fork')

    return FullProjectionBindingResult(
        payload_digest=base.payload_digest,
        oad_ref=decision.reference,
        oad_outcome=decision.outcome,
        handling_ref=handling.reference,
        handling_outcome=handling.outcome,
        classification_refs=handling.classification_refs,
        content_matches=True,
    )
