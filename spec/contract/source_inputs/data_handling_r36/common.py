"""Shared types, validation helpers, and SQLite/proof utilities for r36 B13 data governance."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.gate_policy import _tick
from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import (
    canonical_json,
    init_event_outbox_tables,
    load_event_outbox_rows,
    open_uri_transaction,
    sha256_digest,
)


HANDLING_OWNER = 'BP03R2 Data Handling Authority'
PRIVACY_OWNER = 'BP03R2 Privacy Access Authority'
LIFECYCLE_OWNER = 'BP03R2 Data Lifecycle Authority'
EXPORT_OWNER = 'BP03R2 Export Governance Authority'

CLASSIFICATION_OWNER = 'BP03R2 Data Classification Authority'
CONSENT_OWNER = 'BP03R2 Consent Projection Authority'
BP03_AUTH_OWNER = 'BP03 Authorization Authority'
LINEAGE_OWNER = 'Lineage Authority'

DECISION_OUTCOMES = frozenset(('permitted', 'denied', 'unresolved'))
CONSENT_STATUSES = frozenset(('granted', 'revoked', 'absent', 'unresolved'))
CLASSIFICATION_TIERS = frozenset(('public', 'internal', 'confidential', 'restricted'))

MAX_EVENTS = 128
MAX_RECORD = 32_768


@dataclass(frozen=True)
class DataLineage:
    business_application: Ref
    client_application: Ref
    tenant: Ref
    principal: Ref


@dataclass(frozen=True)
class ConsentProjection:
    reference: Ref
    authority: Ref
    subject_ref: Ref
    lineage: DataLineage
    status: str
    allowed_purposes: tuple
    valid_from: int
    expires_at: int


@dataclass(frozen=True)
class ActionAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    lineage: DataLineage
    observed_at: int
    expires_at: int
    outcome: str


def owner_ref(value, owner: str) -> bool:
    return _ref(value) and value.owner == owner


def lineage_valid(lineage) -> bool:
    return (
        type(lineage) is DataLineage
        and all(owner_ref(item, LINEAGE_OWNER) for item in (
            lineage.business_application,
            lineage.client_application,
            lineage.tenant,
            lineage.principal,
        ))
    )


def token_tuple_valid(items, *, allow_empty: bool = False) -> bool:
    if type(items) is not tuple:
        return False
    if not allow_empty and len(items) == 0:
        return False
    if not all(_token(item) for item in items):
        return False
    return len(set(items)) == len(items) and tuple(sorted(items)) == items


def window_active(valid_from: int, expires_at: int, now: int) -> bool:
    return _window(valid_from, expires_at) and _tick(now) and valid_from <= now < expires_at


def content_digest(record, format_tag: str) -> str:
    content = asdict(record)
    del content['reference']['digest']
    return sha256_digest(canonical_json({
        'format': format_tag,
        'kind': type(record).__name__,
        'content': content,
    }))


def seal_record(record, format_tag: str):
    return replace(record, reference=replace(record.reference, digest=content_digest(record, format_tag)))


def state_ref(owner: str, identity: str, revision: int, payload: dict) -> Ref:
    return Ref(owner, identity, str(revision), sha256_digest(canonical_json(payload)))


def next_rev(reference: Ref) -> int:
    return int(reference.revision) + 1


def decode_ref(data: dict) -> Ref:
    return Ref(
        owner=data['owner'],
        identity=data['identity'],
        revision=data['revision'],
        digest=data['digest'],
    )


def decode_lineage(data: dict) -> DataLineage:
    return DataLineage(
        business_application=decode_ref(data['business_application']),
        client_application=decode_ref(data['client_application']),
        tenant=decode_ref(data['tenant']),
        principal=decode_ref(data['principal']),
    )


def consent_projection_valid(record, format_tag: str) -> bool:
    return (
        type(record) is ConsentProjection
        and owner_ref(record.reference, CONSENT_OWNER)
        and owner_ref(record.authority, CONSENT_OWNER)
        and _ref(record.subject_ref)
        and lineage_valid(record.lineage)
        and type(record.status) is str and record.status in CONSENT_STATUSES
        and token_tuple_valid(record.allowed_purposes, allow_empty=(record.status != 'granted'))
        and _window(record.valid_from, record.expires_at)
        and record.reference.digest == content_digest(record, format_tag)
    )


def action_auth_valid(auth, format_tag: str) -> bool:
    return (
        type(auth) is ActionAuthorization
        and owner_ref(auth.reference, BP03_AUTH_OWNER)
        and owner_ref(auth.issuer, BP03_AUTH_OWNER)
        and _ref(auth.command)
        and lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at)
        and auth.outcome == 'allowed'
        and auth.reference.digest == content_digest(auth, format_tag)
    )


def verify_frame(
    frame,
    artifact: Ref,
    artifact_class: str,
    issuer: Ref,
    *,
    policy: Ref,
    subject: Ref,
    execution: Ref,
    reader: Ref,
    lineage: Ref,
    now: int,
    purpose: str,
    verify,
    reason: str,
):
    evidence = Evidence(artifact, artifact_class, issuer, policy, subject, execution, purpose)
    _require(
        type(frame) is VerificationFrame and _request(frame.request)
        and frame.selected_evidence == frame.observed_evidence == evidence
        and (frame.request.reader, frame.request.lineage, frame.request.purpose) == (reader, lineage, purpose),
        reason,
    )
    checked = verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
        request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
        expected_authorization=frame.selected_authorization, authorization=frame.authorization,
        now=now, verify=verify,
    )
    _require(checked.state == 'revalidated', checked.reason)


def open_b13_tx(uri: str, *, write: bool = False, create: bool = False, prefix: str):
    return open_uri_transaction(
        uri,
        write=write,
        create=create,
        isolation_reason=prefix + '-store-isolation',
        durability_reason=prefix + '-store-durability',
        set_synchronous=True,
        read_commit=True,
    )


def init_b13_tables(db, binding: str, *, prefix: str):
    init_event_outbox_tables(db, binding, not_empty_reason=prefix + '-store-not-empty')


def load_b13_rows(db, binding: str, *, prefix: str):
    return load_event_outbox_rows(
        db,
        binding,
        max_record=MAX_RECORD,
        max_events=MAX_EVENTS,
        tables_reason=prefix + '-store-tables',
        binding_reason=prefix + '-store-binding',
        record_size_reason=prefix + '-record-size',
        history_count_reason=prefix + '-history-count',
    )
