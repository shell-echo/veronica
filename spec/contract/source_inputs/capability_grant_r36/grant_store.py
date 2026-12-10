"""BP03 Authorization Authority local SQLite store for r36 two-tier Capability Grants."""

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from contract_subject_r36.artifact_assessment import _canonical
from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from contract_subject_r36.subject import digest_bytes
from evidence_trust_r36.model import Ref, _ref, _token, _window
from technical_accounting_r36.common import (
    MAX_EVENTS,
    MAX_RECORD,
    AccountingLineage,
    content_digest,
    decode_lineage,
    init_store_tables,
    is_int,
    lineage_valid,
    load_store_rows,
    next_rev,
    open_sqlite_tx,
    owner_ref,
    state_ref,
    validate_token_list,
    verify_protected_frame,
)


GRANT_OWNER = 'BP03 Authorization Authority'
COMMERCIAL_PROJECTION_OWNER = 'BP03 Commercial Projection Authority'
GRANT_FORMAT = 'r36-bp03-two-tier-grant-fixture-v1'

ISSUE_WO_PURPOSE = 'grant-work-order-issue'
ISSUE_RUN_PURPOSE = 'grant-agent-run-issue'
NARROW_PURPOSE = 'grant-narrow'
REVOKE_PURPOSE = 'grant-revoke'
READ_CURRENT_PURPOSE = 'grant-current-consumable-read'
READ_HISTORY_PURPOSE = 'grant-history-read'

COMMERCIAL_STATUSES = frozenset(('active', 'revoked', 'expired', 'superseded', 'unavailable'))
RUN_ROLES = frozenset(('root', 'child'))
TARGET_KINDS = frozenset(('work_order', 'agent_run'))


@dataclass(frozen=True)
class GrantBounds:
    capabilities: tuple
    operations: tuple
    targets: tuple
    max_uses: int
    valid_from: int
    valid_until: int


@dataclass(frozen=True)
class CommercialGrantSnapshot:
    reference: Ref
    projection_authority: Ref
    commercial_issuer: Ref
    lineage: AccountingLineage
    bounds: GrantBounds
    issuer_status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class GrantGovernanceAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    lineage: AccountingLineage
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class IssueWorkOrderGrantCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    work_order_identity: str
    grant_identity: str
    commercial_snapshot: Ref
    actor: Ref
    proposal_ref: Ref
    bounds: GrantBounds
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class IssueRunGrantCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    work_order_identity: str
    agent_run_identity: str
    role: str
    parent_run_identity: Optional[str]
    grant_identity: str
    commercial_snapshot: Ref
    expected_work_order_grant: Ref
    expected_parent_run_grant: Optional[Ref]
    actor: Ref
    proposal_ref: Ref
    bounds: GrantBounds
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class NarrowGrantCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    work_order_identity: str
    target_kind: str
    target_identity: str
    expected_previous: Ref
    expected_ancestor_chain: tuple
    commercial_snapshot: Ref
    new_bounds: GrantBounds
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class RevokeGrantCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    work_order_identity: str
    target_kind: str
    target_identity: str
    expected_previous: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class CapabilityGrantRecord:
    reference: Ref
    kind: str
    grant_identity: str
    work_order_identity: str
    agent_run_identity: Optional[str]
    role: Optional[str]
    parent_run_identity: Optional[str]
    status: str
    bounds: GrantBounds
    commercial_snapshot: Ref
    ancestor_chain: tuple
    lineage: AccountingLineage


@dataclass(frozen=True)
class GrantReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    grant: CapabilityGrantRecord
    publication: bytes
    historical: bool
    execution_created: bool = field(default=False, init=False)
    operation_dispatched: bool = field(default=False, init=False)
    capacity_reserved: bool = field(default=False, init=False)
    credential_minted: bool = field(default=False, init=False)
    commercial_fact_mutated: bool = field(default=False, init=False)


def grant_digest(record):
    return content_digest(record, GRANT_FORMAT)


def _bounds_valid(bounds):
    return (
        type(bounds) is GrantBounds
        and validate_token_list(bounds.capabilities)
        and validate_token_list(bounds.operations)
        and validate_token_list(bounds.targets)
        and is_int(bounds.max_uses) and bounds.max_uses > 0
        and _window(bounds.valid_from, bounds.valid_until)
    )


def _contracts(child, parent):
    return (
        set(child.capabilities) <= set(parent.capabilities)
        and set(child.operations) <= set(parent.operations)
        and set(child.targets) <= set(parent.targets)
        and child.max_uses <= parent.max_uses
        and child.valid_from >= parent.valid_from
        and child.valid_until <= parent.valid_until
    )


def _decode_bounds(raw):
    return GrantBounds(
        tuple(raw['capabilities']), tuple(raw['operations']), tuple(raw['targets']),
        raw['max_uses'], raw['valid_from'], raw['valid_until'],
    )


def _snapshot_valid(snapshot):
    return (
        type(snapshot) is CommercialGrantSnapshot
        and owner_ref(snapshot.reference, COMMERCIAL_PROJECTION_OWNER)
        and owner_ref(snapshot.projection_authority, COMMERCIAL_PROJECTION_OWNER)
        and _ref(snapshot.commercial_issuer)
        and lineage_valid(snapshot.lineage) and _bounds_valid(snapshot.bounds)
        and snapshot.issuer_status in COMMERCIAL_STATUSES
        and _window(snapshot.observed_at, snapshot.expires_at)
        and snapshot.reference.digest == grant_digest(snapshot)
    )


def _gov_auth_valid(auth):
    return (
        type(auth) is GrantGovernanceAuthorization
        and owner_ref(auth.reference, GRANT_OWNER) and owner_ref(auth.issuer, GRANT_OWNER)
        and owner_ref(auth.command, GRANT_OWNER) and lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at) and auth.outcome == 'allowed'
        and auth.reference.digest == grant_digest(auth)
    )


def _cmd_valid(cmd):
    if type(cmd) is IssueWorkOrderGrantCommand:
        ok = (
            owner_ref(cmd.reference, GRANT_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, GRANT_OWNER) and lineage_valid(cmd.lineage)
            and _token(cmd.work_order_identity) and _token(cmd.grant_identity)
            and owner_ref(cmd.commercial_snapshot, COMMERCIAL_PROJECTION_OWNER)
            and _ref(cmd.actor) and _ref(cmd.proposal_ref) and _bounds_valid(cmd.bounds)
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
        )
    elif type(cmd) is IssueRunGrantCommand:
        role_ok = (
            (cmd.role == 'root' and cmd.parent_run_identity is None and cmd.expected_parent_run_grant is None)
            or (cmd.role == 'child' and _token(cmd.parent_run_identity)
                and cmd.parent_run_identity != cmd.agent_run_identity
                and owner_ref(cmd.expected_parent_run_grant, GRANT_OWNER))
        )
        ok = (
            owner_ref(cmd.reference, GRANT_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, GRANT_OWNER) and lineage_valid(cmd.lineage)
            and _token(cmd.work_order_identity) and _token(cmd.agent_run_identity)
            and cmd.role in RUN_ROLES and role_ok and _token(cmd.grant_identity)
            and owner_ref(cmd.commercial_snapshot, COMMERCIAL_PROJECTION_OWNER)
            and owner_ref(cmd.expected_work_order_grant, GRANT_OWNER)
            and _ref(cmd.actor) and _ref(cmd.proposal_ref) and _bounds_valid(cmd.bounds)
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
        )
    elif type(cmd) is NarrowGrantCommand:
        anc_ok = (
            type(cmd.expected_ancestor_chain) is tuple
            and all(owner_ref(item, GRANT_OWNER) for item in cmd.expected_ancestor_chain)
            and (
                (cmd.target_kind == 'work_order' and len(cmd.expected_ancestor_chain) == 0)
                or (cmd.target_kind == 'agent_run' and len(cmd.expected_ancestor_chain) > 0)
            )
        )
        ok = (
            owner_ref(cmd.reference, GRANT_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, GRANT_OWNER) and lineage_valid(cmd.lineage)
            and _token(cmd.work_order_identity) and cmd.target_kind in TARGET_KINDS
            and _token(cmd.target_identity) and owner_ref(cmd.expected_previous, GRANT_OWNER)
            and anc_ok and owner_ref(cmd.commercial_snapshot, COMMERCIAL_PROJECTION_OWNER)
            and _bounds_valid(cmd.new_bounds)
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
            and (cmd.target_kind != 'work_order' or cmd.target_identity == cmd.work_order_identity)
        )
    elif type(cmd) is RevokeGrantCommand:
        ok = (
            owner_ref(cmd.reference, GRANT_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, GRANT_OWNER) and lineage_valid(cmd.lineage)
            and _token(cmd.work_order_identity) and cmd.target_kind in TARGET_KINDS
            and _token(cmd.target_identity) and owner_ref(cmd.expected_previous, GRANT_OWNER)
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
            and (cmd.target_kind != 'work_order' or cmd.target_identity == cmd.work_order_identity)
        )
    else:
        return False
    return ok and cmd.reference.digest == grant_digest(cmd)


def _encode_event(cmd, auth):
    return _canonical({
        'format': GRANT_FORMAT, 'kind': type(cmd).__name__,
        'command': asdict(cmd), 'authorization': asdict(auth),
    })


def _decode_event(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == GRANT_FORMAT, 'grant-record-content')
    kind, rec = doc['kind'], dict(doc['command'])
    rec['reference'] = Ref(**rec['reference'])
    rec['scope'] = Ref(**rec['scope'])
    rec['authority'] = Ref(**rec['authority'])
    rec['lineage'] = decode_lineage(rec['lineage'])
    if kind == 'IssueWorkOrderGrantCommand':
        rec['commercial_snapshot'] = Ref(**rec['commercial_snapshot'])
        rec['actor'] = Ref(**rec['actor'])
        rec['proposal_ref'] = Ref(**rec['proposal_ref'])
        rec['bounds'] = _decode_bounds(rec['bounds'])
        cmd = IssueWorkOrderGrantCommand(**rec)
    elif kind == 'IssueRunGrantCommand':
        rec['commercial_snapshot'] = Ref(**rec['commercial_snapshot'])
        rec['expected_work_order_grant'] = Ref(**rec['expected_work_order_grant'])
        rec['expected_parent_run_grant'] = (
            None if rec['expected_parent_run_grant'] is None else Ref(**rec['expected_parent_run_grant'])
        )
        rec['actor'] = Ref(**rec['actor'])
        rec['proposal_ref'] = Ref(**rec['proposal_ref'])
        rec['bounds'] = _decode_bounds(rec['bounds'])
        cmd = IssueRunGrantCommand(**rec)
    elif kind == 'NarrowGrantCommand':
        rec['expected_previous'] = Ref(**rec['expected_previous'])
        rec['expected_ancestor_chain'] = tuple(Ref(**item) for item in rec['expected_ancestor_chain'])
        rec['commercial_snapshot'] = Ref(**rec['commercial_snapshot'])
        rec['new_bounds'] = _decode_bounds(rec['new_bounds'])
        cmd = NarrowGrantCommand(**rec)
    elif kind == 'RevokeGrantCommand':
        rec['expected_previous'] = Ref(**rec['expected_previous'])
        cmd = RevokeGrantCommand(**rec)
    else:
        raise ValueError('grant-record-kind')
    return cmd, Ref(**doc['authorization'])


def _current_ancestors(wo_slot, run_slots, run_grant):
    chain = []
    parent_id = run_grant.parent_run_identity
    seen = {run_grant.agent_run_identity}
    while parent_id is not None and parent_id not in seen:
        seen.add(parent_id)
        parent = run_slots[parent_id]
        chain.append(parent)
        parent_id = parent.parent_run_identity
    chain.append(wo_slot)
    return tuple(chain)


def _ancestor_chain_intact(ancestors):
    return all(
        ancestors[idx].ancestor_chain == tuple(item.reference for item in ancestors[idx + 1:])
        for idx in range(len(ancestors))
    )


class TwoTierGrantStore:
    """BP03 Authorization Authority SQLite store for one BP03 WorkOrder grant key."""

    def __init__(self, path, *, scope, authority, work_order_identity, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, GRANT_OWNER) and _token(work_order_identity)
            and lineage_valid(lineage) and type(create) is bool,
            'grant-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._work_order_identity = work_order_identity
        self._lineage = lineage
        self._binding = _canonical({
            'format': GRANT_FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'work_order_identity': work_order_identity, 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='grant') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='grant')
            self._history(db)

    def _check_scope(self, cmd):
        _require(_cmd_valid(cmd), 'grant-command-selection')
        _require(cmd.lineage == self._lineage, 'grant-lineage-mismatch')
        _require(
            (cmd.scope, cmd.authority, cmd.work_order_identity)
            == (self._scope, self._authority, self._work_order_identity),
            'grant-scope-mismatch',
        )

    @staticmethod
    def _apply_step(cmd, auth, raw, wo_holder, run_slots, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= cmd.issued_at, 'grant-time-regression')
        _require(cmd.reference.identity not in claimed_identities, 'grant-identity-claimed')
        if type(cmd) is IssueWorkOrderGrantCommand:
            _require(wo_holder['grant'] is None, 'grant-slot-occupied')
            _require(cmd.grant_identity != cmd.reference.identity
                     and cmd.grant_identity not in claimed_identities, 'grant-identity-claimed')
            _require(cmd.issued_at < cmd.bounds.valid_until, 'grant-expired')
            g_ref = state_ref(GRANT_OWNER, cmd.grant_identity, 1, {
                'entity': 'WorkOrderCapabilityGrant', 'identity': cmd.grant_identity,
                'work_order': cmd.work_order_identity, 'status': 'active',
                'bounds': asdict(cmd.bounds), 'commercial_snapshot': asdict(cmd.commercial_snapshot),
                'command': asdict(cmd.reference),
            })
            grant = CapabilityGrantRecord(
                g_ref, 'WorkOrderCapabilityGrant', cmd.grant_identity, cmd.work_order_identity,
                None, None, None, 'active', cmd.bounds, cmd.commercial_snapshot, (), cmd.lineage,
            )
            wo_holder['grant'] = grant
            claimed_identities.update((cmd.reference.identity, grant.grant_identity))
            kind = 'work-order-grant-issued'
        elif type(cmd) is IssueRunGrantCommand:
            wo_grant = wo_holder['grant']
            _require(wo_grant is not None and wo_grant.reference == cmd.expected_work_order_grant,
                     'grant-parent-stale-or-missing')
            _require(wo_grant.status == 'active', 'grant-ancestor-revoked')
            _require(cmd.commercial_snapshot.identity == wo_grant.commercial_snapshot.identity,
                     'grant-commercial-source-mismatch')
            _require(cmd.issued_at < wo_grant.bounds.valid_until and cmd.issued_at < cmd.bounds.valid_until,
                     'grant-expired')
            _require(cmd.agent_run_identity not in run_slots, 'grant-slot-occupied')
            _require(cmd.grant_identity != cmd.reference.identity
                     and cmd.grant_identity not in claimed_identities, 'grant-identity-claimed')
            if cmd.role == 'root':
                _require(not any(item.role == 'root' for item in run_slots.values()), 'grant-root-slot-occupied')
                _require(_contracts(cmd.bounds, wo_grant.bounds), 'grant-widening-forbidden')
                ancestor_chain = (wo_grant.reference,)
            else:
                parent = run_slots.get(cmd.parent_run_identity)
                _require(parent is not None and parent.reference == cmd.expected_parent_run_grant,
                         'grant-parent-stale-or-missing')
                ancestors = (parent, *_current_ancestors(wo_grant, run_slots, parent))
                _require(all(item.status == 'active' for item in ancestors), 'grant-ancestor-revoked')
                _require(all(cmd.issued_at < item.bounds.valid_until for item in ancestors), 'grant-expired')
                _require(_ancestor_chain_intact(ancestors), 'grant-ancestor-drifted')
                _require(all(_contracts(cmd.bounds, item.bounds) for item in ancestors), 'grant-widening-forbidden')
                ancestor_chain = tuple(item.reference for item in ancestors)
            g_ref = state_ref(GRANT_OWNER, cmd.grant_identity, 1, {
                'entity': 'AgentRunCapabilityGrant', 'identity': cmd.grant_identity,
                'work_order': cmd.work_order_identity, 'agent_run': cmd.agent_run_identity,
                'role': cmd.role, 'parent_run': cmd.parent_run_identity, 'status': 'active',
                'bounds': asdict(cmd.bounds), 'commercial_snapshot': asdict(cmd.commercial_snapshot),
                'ancestor_chain': [asdict(item) for item in ancestor_chain], 'command': asdict(cmd.reference),
            })
            grant = CapabilityGrantRecord(
                g_ref, 'AgentRunCapabilityGrant', cmd.grant_identity, cmd.work_order_identity,
                cmd.agent_run_identity, cmd.role, cmd.parent_run_identity, 'active',
                cmd.bounds, cmd.commercial_snapshot, ancestor_chain, cmd.lineage,
            )
            run_slots[cmd.agent_run_identity] = grant
            claimed_identities.update((cmd.reference.identity, grant.grant_identity))
            kind = 'agent-run-grant-issued'
        elif type(cmd) is NarrowGrantCommand:
            wo_grant = wo_holder['grant']
            if cmd.target_kind == 'work_order':
                current = wo_grant
                _require(current is not None and current.reference == cmd.expected_previous, 'grant-stale-head')
                _require(current.status == 'active', 'grant-revoked-immutable')
                _require(cmd.commercial_snapshot.identity == current.commercial_snapshot.identity,
                         'grant-commercial-source-mismatch')
                _require(cmd.issued_at < current.bounds.valid_until and cmd.issued_at < cmd.new_bounds.valid_until,
                         'grant-expired')
                _require(_contracts(cmd.new_bounds, current.bounds), 'grant-widening-forbidden')
                new_ancestors = ()
            else:
                current = run_slots.get(cmd.target_identity)
                _require(current is not None and current.reference == cmd.expected_previous, 'grant-stale-head')
                _require(current.status == 'active', 'grant-revoked-immutable')
                _require(cmd.commercial_snapshot.identity == wo_grant.commercial_snapshot.identity,
                         'grant-commercial-source-mismatch')
                ancestors = _current_ancestors(wo_grant, run_slots, current)
                _require(tuple(item.reference for item in ancestors) == cmd.expected_ancestor_chain,
                         'grant-parent-stale-or-missing')
                _require(all(item.status == 'active' for item in ancestors), 'grant-ancestor-revoked')
                _require(
                    cmd.issued_at < current.bounds.valid_until and cmd.issued_at < cmd.new_bounds.valid_until
                    and all(cmd.issued_at < item.bounds.valid_until for item in ancestors),
                    'grant-expired',
                )
                _require(_ancestor_chain_intact(ancestors), 'grant-ancestor-drifted')
                _require(_contracts(cmd.new_bounds, current.bounds)
                         and all(_contracts(cmd.new_bounds, item.bounds) for item in ancestors),
                         'grant-widening-forbidden')
                new_ancestors = tuple(item.reference for item in ancestors)
            g_ref = state_ref(GRANT_OWNER, current.grant_identity, next_rev(current.reference), {
                'entity': current.kind, 'identity': current.grant_identity,
                'previous': asdict(current.reference), 'status': 'active',
                'bounds': asdict(cmd.new_bounds), 'commercial_snapshot': asdict(cmd.commercial_snapshot),
                'ancestor_chain': [asdict(item) for item in new_ancestors], 'command': asdict(cmd.reference),
            })
            grant = replace(
                current, reference=g_ref, bounds=cmd.new_bounds,
                commercial_snapshot=cmd.commercial_snapshot, ancestor_chain=new_ancestors,
            )
            if cmd.target_kind == 'work_order':
                wo_holder['grant'] = grant
            else:
                run_slots[cmd.target_identity] = grant
            claimed_identities.add(cmd.reference.identity)
            kind = 'grant-narrowed'
        else:
            if cmd.target_kind == 'work_order':
                current = wo_holder['grant']
            else:
                current = run_slots.get(cmd.target_identity)
            _require(current is not None and current.reference == cmd.expected_previous, 'grant-stale-head')
            _require(current.status == 'active', 'grant-revoked-immutable')
            g_ref = state_ref(GRANT_OWNER, current.grant_identity, next_rev(current.reference), {
                'entity': current.kind, 'identity': current.grant_identity,
                'previous': asdict(current.reference), 'status': 'revoked',
                'command': asdict(cmd.reference),
            })
            grant = replace(current, reference=g_ref, status='revoked')
            if cmd.target_kind == 'work_order':
                wo_holder['grant'] = grant
            else:
                run_slots[cmd.target_identity] = grant
            claimed_identities.add(cmd.reference.identity)
            kind = 'grant-revoked'

        event_identity = 'event-' + cmd.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'grant-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(GRANT_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': GRANT_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'grant': asdict(grant.reference), 'status': grant.status,
            'execution_created': False, 'operation_dispatched': False,
            'capacity_reserved': False, 'credential_minted': False,
            'commercial_fact_mutated': False,
        })
        return GrantReceipt(event_ref, kind, cmd, auth, grant, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='grant')
        wo_holder = {'grant': None}
        run_slots, receipts, claimed_identities, history_refs = {}, {}, set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                cmd, auth = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('grant-record-content') from error
            self._check_scope(cmd)
            _require(
                owner_ref(auth, GRANT_OWNER)
                and raw == _encode_event(cmd, auth)
                and sequence == msg_seq == ordinal and request == cmd.request and request not in receipts,
                'grant-record-integrity',
            )
            head = self._apply_step(cmd, auth, raw, wo_holder, run_slots, claimed_identities, last_issued_at)
            _require(message == head.publication, 'grant-publication-integrity')
            receipts[request] = head
            last_issued_at = cmd.issued_at
            history_refs.extend((*_references(cmd), auth, head.reference, head.grant.reference))
        _require(_consistent_versions(history_refs), 'grant-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'grant-store-head')
        return head, wo_holder, run_slots, receipts, claimed_identities, history_refs, last_issued_at

    def _check_commercial(self, snapshot, expected_ref, bounds, now, *, expected_identity=None):
        _require(
            _snapshot_valid(snapshot)
            and (expected_ref is None or snapshot.reference == expected_ref)
            and (expected_identity is None or snapshot.reference.identity == expected_identity)
            and snapshot.lineage == self._lineage
            and snapshot.issuer_status == 'active'
            and snapshot.observed_at <= now < snapshot.expires_at,
            'grant-commercial-source-invalid',
        )
        _require(_contracts(bounds, snapshot.bounds), 'grant-widening-forbidden')

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose, lineage_ref, now, verify,
                extra_records=()):
        self._check_scope(selected)
        self._check_scope(observed)
        cmd = observed
        _require(selected == observed and _tick(now) and cmd.issued_at == now and _ref(lineage_ref),
                 'grant-command-selection')
        _require(
            _gov_auth_valid(authorization) and authorization.command == cmd.reference
            and authorization.lineage == self._lineage and authorization.observed_at == now,
            'grant-authorization',
        )
        verify_protected_frame(
            auth_frame, authorization.reference, 'grant-authorization', authorization.issuer,
            policy=self._authority, subject=self._scope, execution=cmd.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='grant-auth-proof',
        )
        frames = (auth_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='grant') as db:
            _, wo_holder, run_slots, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            if cmd.request in receipts:
                existing = receipts[cmd.request]
                _require(
                    existing.command == cmd and existing.authorization == authorization.reference,
                    'grant-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == GRANT_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'grant-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, cmd, authorization, lineage_ref, *extra_records),
                    now=now, prefix='grant',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'grant-history-count')
            raw = _encode_event(cmd, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'grant-record-size')
            receipt = self._apply_step(
                cmd, authorization.reference, raw, wo_holder, run_slots, claimed_identities, last_issued_at,
            )
            outputs = {cmd.reference.identity, receipt.reference.identity}
            if type(cmd) in (IssueWorkOrderGrantCommand, IssueRunGrantCommand):
                outputs.add(cmd.grant_identity)
            existing_refs = tuple(_references((
                cmd.scope, cmd.authority, cmd.lineage, authorization.reference,
                authorization.issuer, lineage_ref, _access_records(frames), *extra_records,
            )))
            _require(not any(ref.owner == GRANT_OWNER and ref.identity in outputs for ref in existing_refs),
                     'grant-output-identity-conflict')
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, cmd, receipt.reference, receipt.grant.reference),
                now=now, prefix='grant',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, cmd.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'grant-commit-integrity')
            return receipt

    def issue_work_order_grant(self, *, selected, observed, commercial_snapshot, authorization, auth_frame,
                               lineage_ref, now, verify):
        _require(type(observed) is IssueWorkOrderGrantCommand and type(selected) is IssueWorkOrderGrantCommand,
                 'grant-command-selection')
        self._check_commercial(commercial_snapshot, observed.commercial_snapshot, observed.bounds, now)
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=ISSUE_WO_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_records=(commercial_snapshot,),
        )

    def issue_run_grant(self, *, selected, observed, commercial_snapshot, authorization, auth_frame,
                        lineage_ref, now, verify):
        _require(type(observed) is IssueRunGrantCommand and type(selected) is IssueRunGrantCommand,
                 'grant-command-selection')
        self._check_commercial(commercial_snapshot, observed.commercial_snapshot, observed.bounds, now)
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=ISSUE_RUN_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_records=(commercial_snapshot,),
        )

    def narrow_grant(self, *, selected, observed, commercial_snapshot, authorization, auth_frame,
                     lineage_ref, now, verify):
        _require(type(observed) is NarrowGrantCommand and type(selected) is NarrowGrantCommand,
                 'grant-command-selection')
        self._check_commercial(commercial_snapshot, observed.commercial_snapshot, observed.new_bounds, now)
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=NARROW_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_records=(commercial_snapshot,),
        )

    def revoke_grant(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is RevokeGrantCommand and type(selected) is RevokeGrantCommand,
                 'grant-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=REVOKE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current_consumable(self, *, target_kind, target_identity, expected, commercial_snapshot,
                                frame, reader, lineage_ref, now, verify):
        """Read current consumable grant and verify full active ancestor chain & commercial source."""
        _require(
            target_kind in TARGET_KINDS and _token(target_identity) and owner_ref(expected, GRANT_OWNER)
            and (target_kind != 'work_order' or target_identity == self._work_order_identity)
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'grant-read-selection',
        )
        verify_protected_frame(
            frame, expected, 'grant-current-' + target_kind, self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='grant-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='grant') as db:
            _, wo_holder, run_slots, _, _, history_refs, _ = self._history(db)
            current = wo_holder['grant'] if target_kind == 'work_order' else run_slots.get(target_identity)
            _require(current is not None and current.reference == expected, 'grant-read-current')
            _require(current.status == 'active', 'grant-revoked-blocks-consumption')
            _require(current.bounds.valid_from <= now < current.bounds.valid_until, 'grant-expired')
            ancestors = () if target_kind == 'work_order' else _current_ancestors(wo_holder['grant'], run_slots, current)
            _require(all(item.status == 'active' for item in ancestors), 'grant-ancestor-revoked')
            _require(all(item.bounds.valid_from <= now < item.bounds.valid_until for item in ancestors),
                     'grant-expired')
            _require(
                tuple(item.reference for item in ancestors) == current.ancestor_chain
                and _ancestor_chain_intact(ancestors),
                'grant-ancestor-drifted',
            )
            self._check_commercial(
                commercial_snapshot, None, current.bounds, now,
                expected_identity=current.commercial_snapshot.identity,
            )
            problem = _frame_consistency_problem(
                (frame,), (*history_refs, commercial_snapshot), now=now, prefix='grant-read',
            )
            _require(problem is None, problem)
            return current, tuple(item.reference for item in ancestors)

    def recover(self, *, command, expected, frame, reader, lineage_ref, now, verify):
        """Read one historical grant receipt under protected proof (even after revocation)."""
        self._check_scope(command)
        _require(
            owner_ref(expected, GRANT_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'grant-recovery-selection',
        )
        _require(now >= command.issued_at, 'grant-recovery-time')
        verify_protected_frame(
            frame, expected, 'grant-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_HISTORY_PURPOSE,
            verify=verify, reason='grant-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='grant') as db:
            _, _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'grant-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='grant-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
