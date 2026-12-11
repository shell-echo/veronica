"""Independent BP04 Resource Lifecycle Authority SQLite store for r36 Workspace allocation, scope, and single lease-use.

Covers:
- workspace_allocation_v1: monotonic generation, single active holder per (workspace, resource_key), unique fencing token.
- workspace_resource_scope_v1: zero-writer segment-boundary-safe scope claim & window verification.
- workspace_use_v1: strict single lease-use admission per allocation, settlement, and open-use-guarded release.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Optional
from unicodedata import is_normalized

from approval_use_r36.allocation import Boundary, Identity, Ref, _boundary, _text
from shared_store_r36.sqlite_tx import canonical_json, open_uri_transaction, sha256_digest

from . import merge_admissions as merge


LEASE_STORE_FORMAT = 'r36-b15-workspace-lease-store-v1'
MAX_TICK = (1 << 63) - 1
ALLOCATION_STATES = frozenset(('active', 'released'))
USE_STATES = frozenset(('admitted', 'settled', 'revoked'))
SETTLE_OUTCOMES = frozenset(('settled', 'revoked'))


def _require(condition, reason: str):
    if not condition:
        raise ValueError(reason)


def _valid_tick(value) -> bool:
    return type(value) is int and 0 <= value <= MAX_TICK


def _valid_scope_path(path) -> bool:
    if type(path) is not str or not path or not is_normalized('NFC', path):
        return False
    if '\\' in path or path.startswith('/') or path.endswith('/'):
        return False
    for ch in path:
        code = ord(ch)
        if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
            return False
    segments = path.split('/')
    for seg in segments:
        if not seg or seg in ('.', '..') or seg.strip() != seg:
            return False
    return True


def _validate_path_tuple(paths, *, err_prefix: str):
    _require(type(paths) is tuple and len(paths) >= 1, f'{err_prefix}-empty')
    seen = set()
    for p in paths:
        _require(_valid_scope_path(p), f'{err_prefix}-invalid')
        _require(p not in seen, f'{err_prefix}-duplicate')
        seen.add(p)


def _path_within_prefixes(path: str, prefixes: tuple) -> bool:
    for prefix in prefixes:
        if path == prefix or path.startswith(prefix + '/'):
            return True
    return False


def _identity_key(ident: Identity) -> tuple:
    return (ident.space, ident.namespace_owner, ident.local_identity)


def _logical_ref_key(r: Ref) -> tuple:
    return (r.issuer, r.kind, _identity_key(r.identity))


def _ref_key(r: Ref) -> tuple:
    return (r.issuer, r.kind, _identity_key(r.identity), r.revision, r.digest)


def _decode_identity(data: dict) -> Identity:
    return Identity(
        space=data['space'],
        namespace_owner=data['namespace_owner'],
        local_identity=data['local_identity'],
    )


def _decode_ref(data: dict) -> Ref:
    return Ref(
        kind=data['kind'],
        issuer=data['issuer'],
        identity=_decode_identity(data['identity']),
        revision=data['revision'],
        digest=data['digest'],
    )


def _decode_boundary(data: dict) -> Boundary:
    return Boundary(
        business_application=_decode_identity(data['business_application']),
        client_application=_decode_identity(data['client_application']),
        tenant=_decode_identity(data['tenant']),
        principal=_decode_identity(data['principal']),
        operation=_decode_ref(data['operation']),
    )


def _decode_lease_binding(data: dict) -> merge.LeaseBinding:
    return merge.LeaseBinding(
        key=_decode_ref(data['key']),
        allocation=_decode_ref(data['allocation']),
        lease=_decode_ref(data['lease']),
        holder_binding=_decode_ref(data['holder_binding']),
        holder=_decode_ref(data['holder']),
        generation=data['generation'],
        fencing_token=data['fencing_token'],
    )


def _valid_lease_binding(binding) -> bool:
    return (
        type(binding) is merge.LeaseBinding
        and merge._ref(binding.key)
        and merge._ref(binding.allocation, merge.RESOURCE)
        and merge._ref(binding.lease, merge.RESOURCE)
        and merge._ref(binding.holder_binding, merge.RESOURCE)
        and merge._ref(binding.holder)
        and type(binding.generation) is int and binding.generation >= 1
        and _text(binding.fencing_token)
    )


@dataclass(frozen=True)
class WorkspaceAllocationRecord:
    format: str
    workspace: Ref
    lease_binding: merge.LeaseBinding
    boundary: Boundary
    allowed_scope_prefixes: tuple
    valid_from: int
    expires_at: int
    state: str
    issued_at: int
    released_at: Optional[int]
    release_reason: Optional[str]
    record_digest: str
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ResourceScopeClaimVerification:
    format: str
    workspace: Ref
    allocation_ref: Ref
    lease_ref: Ref
    holder_ref: Ref
    generation: int
    fencing_token: str
    boundary: Boundary
    claimed_resource_paths: tuple
    checked_at: int
    verified: bool
    claim_digest: str
    authoritative_writer_created: bool = field(default=False, init=False)
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class WorkspaceLeaseUseRecord:
    format: str
    use_ref: Ref
    workspace: Ref
    allocation_ref: Ref
    lease_ref: Ref
    holder_ref: Ref
    generation: int
    fencing_token: str
    boundary: Boundary
    work_order: Ref
    originating_run: Ref
    assignment_ref: Ref
    claimed_resource_paths: tuple
    state: str
    admitted_at: int
    settled_at: Optional[int]
    record_digest: str
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


@dataclass(frozen=True)
class LeaseStoreReceipt:
    sequence: int
    request_id: str
    kind: str
    entity: object
    event_digest: str
    historical: bool
    bp01_mutated: bool = field(default=False, init=False)
    context_merged: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)
    cleanup_settled: bool = field(default=False, init=False)


def _allocation_digest(
    *,
    workspace: Ref,
    lease_binding: merge.LeaseBinding,
    boundary: Boundary,
    allowed_scope_prefixes: tuple,
    valid_from: int,
    expires_at: int,
    state: str,
    issued_at: int,
    released_at: Optional[int],
    release_reason: Optional[str],
) -> str:
    return sha256_digest(canonical_json({
        'format': LEASE_STORE_FORMAT,
        'kind': 'WorkspaceAllocationRecord',
        'workspace': asdict(workspace),
        'lease_binding': asdict(lease_binding),
        'boundary': asdict(boundary),
        'allowed_scope_prefixes': list(allowed_scope_prefixes),
        'valid_from': valid_from,
        'expires_at': expires_at,
        'state': state,
        'issued_at': issued_at,
        'released_at': released_at,
        'release_reason': release_reason,
    }))


def _use_digest(
    *,
    use_ref: Ref,
    workspace: Ref,
    allocation_ref: Ref,
    lease_ref: Ref,
    holder_ref: Ref,
    generation: int,
    fencing_token: str,
    boundary: Boundary,
    work_order: Ref,
    originating_run: Ref,
    assignment_ref: Ref,
    claimed_resource_paths: tuple,
    state: str,
    admitted_at: int,
    settled_at: Optional[int],
) -> str:
    return sha256_digest(canonical_json({
        'format': LEASE_STORE_FORMAT,
        'kind': 'WorkspaceLeaseUseRecord',
        'use_ref': asdict(use_ref),
        'workspace': asdict(workspace),
        'allocation_ref': asdict(allocation_ref),
        'lease_ref': asdict(lease_ref),
        'holder_ref': asdict(holder_ref),
        'generation': generation,
        'fencing_token': fencing_token,
        'boundary': asdict(boundary),
        'work_order': asdict(work_order),
        'originating_run': asdict(originating_run),
        'assignment_ref': asdict(assignment_ref),
        'claimed_resource_paths': list(claimed_resource_paths),
        'state': state,
        'admitted_at': admitted_at,
        'settled_at': settled_at,
    }))


def _init_tables(conn):
    conn.execute(
        'CREATE TABLE IF NOT EXISTS workspace_lease_events ('
        'seq INTEGER PRIMARY KEY AUTOINCREMENT, '
        'request_id TEXT NOT NULL UNIQUE, '
        'kind TEXT NOT NULL, '
        'payload_json TEXT NOT NULL, '
        'event_digest TEXT NOT NULL'
        ')'
    )


class _ReplayedState:
    def __init__(self):
        self.allocations = {}          # _ref_key(allocation_ref) -> WorkspaceAllocationRecord
        self.used_alloc_logical = set()  # _logical_ref_key(allocation_ref)
        self.active_by_slot = {}       # (_logical_ref_key(workspace), _logical_ref_key(key)) -> _ref_key(allocation_ref)
        self.max_gen_by_slot = {}      # (_logical_ref_key(workspace), _logical_ref_key(key)) -> int
        self.used_lease_logical = set()  # _logical_ref_key(lease_ref)
        self.used_tokens = set()       # fencing_token
        self.uses = {}                 # _ref_key(use_ref) -> WorkspaceLeaseUseRecord
        self.use_by_allocation = {}    # _ref_key(allocation_ref) -> _ref_key(use_ref)
        self.requests = {}             # request_id -> (seq, kind, payload_json, event_digest, entity)
        self.last_at = -1


class WorkspaceLeaseStore:
    """Independent per-owner SQLite store for Workspace allocation, scope, and single lease-use."""

    def __init__(self, db_path):
        self._db_path = Path(db_path).resolve()
        self._uri = self._db_path.as_uri()
        with open_uri_transaction(self._uri, write=True, create=True) as conn:
            _init_tables(conn)

    def _apply_payload(self, state: _ReplayedState, kind: str, payload: dict):
        if kind == 'allocate':
            workspace = _decode_ref(payload['workspace'])
            binding = _decode_lease_binding(payload['lease_binding'])
            boundary = _decode_boundary(payload['boundary'])
            prefixes = tuple(payload['allowed_scope_prefixes'])
            valid_from = payload['valid_from']
            expires_at = payload['expires_at']
            now = payload['now']

            _require(merge._ref(workspace), 'lease-workspace-ref')
            _require(_valid_lease_binding(binding), 'lease-binding-invalid')
            _require(_boundary(boundary), 'lease-boundary-invalid')
            _validate_path_tuple(prefixes, err_prefix='lease-scope-prefix')
            _require(_valid_tick(valid_from) and _valid_tick(expires_at) and valid_from < expires_at, 'lease-window')
            _require(_valid_tick(now) and now >= state.last_at, 'lease-time-regression')

            alloc_key = _ref_key(binding.allocation)
            alloc_logical = _logical_ref_key(binding.allocation)
            lease_logical = _logical_ref_key(binding.lease)
            slot = (_logical_ref_key(workspace), _logical_ref_key(binding.key))
            _require(
                alloc_key not in state.allocations
                and alloc_logical not in state.used_alloc_logical
                and lease_logical not in state.used_lease_logical,
                'lease-allocation-conflict',
            )
            _require(binding.fencing_token not in state.used_tokens, 'lease-fencing-token-conflict')
            _require(slot not in state.active_by_slot, 'lease-active-conflict')
            _require(binding.generation > state.max_gen_by_slot.get(slot, 0), 'lease-generation-regression')

            rec = WorkspaceAllocationRecord(
                format=LEASE_STORE_FORMAT,
                workspace=workspace,
                lease_binding=binding,
                boundary=boundary,
                allowed_scope_prefixes=prefixes,
                valid_from=valid_from,
                expires_at=expires_at,
                state='active',
                issued_at=now,
                released_at=None,
                release_reason=None,
                record_digest=_allocation_digest(
                    workspace=workspace,
                    lease_binding=binding,
                    boundary=boundary,
                    allowed_scope_prefixes=prefixes,
                    valid_from=valid_from,
                    expires_at=expires_at,
                    state='active',
                    issued_at=now,
                    released_at=None,
                    release_reason=None,
                ),
            )
            state.allocations[alloc_key] = rec
            state.used_alloc_logical.add(alloc_logical)
            state.active_by_slot[slot] = alloc_key
            state.max_gen_by_slot[slot] = binding.generation
            state.used_lease_logical.add(lease_logical)
            state.used_tokens.add(binding.fencing_token)
            state.last_at = now
            return rec

        if kind == 'admit_use':
            use_ref = _decode_ref(payload['use_ref'])
            allocation_ref = _decode_ref(payload['allocation_ref'])
            binding = _decode_lease_binding(payload['lease_binding'])
            boundary = _decode_boundary(payload['boundary'])
            work_order = _decode_ref(payload['work_order'])
            originating_run = _decode_ref(payload['originating_run'])
            assignment_ref = _decode_ref(payload['assignment_ref'])
            claimed_paths = tuple(payload['claimed_resource_paths'])
            now = payload['now']

            _require(merge._ref(use_ref, merge.RESOURCE), 'lease-use-ref')
            _require(merge._ref(allocation_ref, merge.RESOURCE), 'lease-allocation-ref')
            _require(_valid_lease_binding(binding), 'lease-binding-invalid')
            _require(_boundary(boundary), 'lease-boundary-invalid')
            _require(
                merge._ref(work_order) and merge._ref(originating_run) and merge._ref(assignment_ref),
                'lease-use-causal-refs',
            )
            _validate_path_tuple(claimed_paths, err_prefix='lease-claimed-path')
            _require(_valid_tick(now) and now >= state.last_at, 'lease-time-regression')

            alloc_key = _ref_key(allocation_ref)
            use_key = _ref_key(use_ref)
            _require(alloc_key in state.allocations, 'lease-allocation-not-found')
            alloc = state.allocations[alloc_key]
            _require(alloc.state == 'active', 'lease-allocation-inactive')
            _require(alloc.boundary == boundary, 'lease-boundary-mismatch')
            _require(alloc.lease_binding == binding, 'lease-binding-mismatch')
            _require(alloc.valid_from <= now < alloc.expires_at, 'lease-window-inactive')
            for p in claimed_paths:
                _require(_path_within_prefixes(p, alloc.allowed_scope_prefixes), 'lease-scope-out-of-bounds')
            _require(use_key not in state.uses, 'lease-use-ref-conflict')
            _require(alloc_key not in state.use_by_allocation, 'lease-use-already-consumed')

            rec = WorkspaceLeaseUseRecord(
                format=LEASE_STORE_FORMAT,
                use_ref=use_ref,
                workspace=alloc.workspace,
                allocation_ref=allocation_ref,
                lease_ref=binding.lease,
                holder_ref=binding.holder,
                generation=binding.generation,
                fencing_token=binding.fencing_token,
                boundary=boundary,
                work_order=work_order,
                originating_run=originating_run,
                assignment_ref=assignment_ref,
                claimed_resource_paths=claimed_paths,
                state='admitted',
                admitted_at=now,
                settled_at=None,
                record_digest=_use_digest(
                    use_ref=use_ref,
                    workspace=alloc.workspace,
                    allocation_ref=allocation_ref,
                    lease_ref=binding.lease,
                    holder_ref=binding.holder,
                    generation=binding.generation,
                    fencing_token=binding.fencing_token,
                    boundary=boundary,
                    work_order=work_order,
                    originating_run=originating_run,
                    assignment_ref=assignment_ref,
                    claimed_resource_paths=claimed_paths,
                    state='admitted',
                    admitted_at=now,
                    settled_at=None,
                ),
            )
            state.uses[use_key] = rec
            state.use_by_allocation[alloc_key] = use_key
            state.last_at = now
            return rec

        if kind == 'settle_use':
            use_ref = _decode_ref(payload['use_ref'])
            outcome = payload['outcome']
            now = payload['now']

            _require(merge._ref(use_ref, merge.RESOURCE), 'lease-use-ref')
            _require(type(outcome) is str and outcome in SETTLE_OUTCOMES, 'lease-settle-outcome')
            _require(_valid_tick(now) and now >= state.last_at, 'lease-time-regression')

            use_key = _ref_key(use_ref)
            _require(use_key in state.uses, 'lease-use-not-found')
            prev = state.uses[use_key]
            _require(prev.state == 'admitted', 'lease-use-not-admitted')

            rec = WorkspaceLeaseUseRecord(
                format=LEASE_STORE_FORMAT,
                use_ref=prev.use_ref,
                workspace=prev.workspace,
                allocation_ref=prev.allocation_ref,
                lease_ref=prev.lease_ref,
                holder_ref=prev.holder_ref,
                generation=prev.generation,
                fencing_token=prev.fencing_token,
                boundary=prev.boundary,
                work_order=prev.work_order,
                originating_run=prev.originating_run,
                assignment_ref=prev.assignment_ref,
                claimed_resource_paths=prev.claimed_resource_paths,
                state=outcome,
                admitted_at=prev.admitted_at,
                settled_at=now,
                record_digest=_use_digest(
                    use_ref=prev.use_ref,
                    workspace=prev.workspace,
                    allocation_ref=prev.allocation_ref,
                    lease_ref=prev.lease_ref,
                    holder_ref=prev.holder_ref,
                    generation=prev.generation,
                    fencing_token=prev.fencing_token,
                    boundary=prev.boundary,
                    work_order=prev.work_order,
                    originating_run=prev.originating_run,
                    assignment_ref=prev.assignment_ref,
                    claimed_resource_paths=prev.claimed_resource_paths,
                    state=outcome,
                    admitted_at=prev.admitted_at,
                    settled_at=now,
                ),
            )
            state.uses[use_key] = rec
            state.last_at = now
            return rec

        if kind == 'release_allocation':
            allocation_ref = _decode_ref(payload['allocation_ref'])
            reason = payload['reason']
            now = payload['now']

            _require(merge._ref(allocation_ref, merge.RESOURCE), 'lease-allocation-ref')
            _require(_text(reason), 'lease-release-reason')
            _require(_valid_tick(now) and now >= state.last_at, 'lease-time-regression')

            alloc_key = _ref_key(allocation_ref)
            _require(alloc_key in state.allocations, 'lease-allocation-not-found')
            prev = state.allocations[alloc_key]
            _require(prev.state == 'active', 'lease-allocation-not-active')

            bound_use_key = state.use_by_allocation.get(alloc_key)
            if bound_use_key is not None:
                _require(state.uses[bound_use_key].state != 'admitted', 'lease-release-blocked-by-open-use')

            rec = WorkspaceAllocationRecord(
                format=LEASE_STORE_FORMAT,
                workspace=prev.workspace,
                lease_binding=prev.lease_binding,
                boundary=prev.boundary,
                allowed_scope_prefixes=prev.allowed_scope_prefixes,
                valid_from=prev.valid_from,
                expires_at=prev.expires_at,
                state='released',
                issued_at=prev.issued_at,
                released_at=now,
                release_reason=reason,
                record_digest=_allocation_digest(
                    workspace=prev.workspace,
                    lease_binding=prev.lease_binding,
                    boundary=prev.boundary,
                    allowed_scope_prefixes=prev.allowed_scope_prefixes,
                    valid_from=prev.valid_from,
                    expires_at=prev.expires_at,
                    state='released',
                    issued_at=prev.issued_at,
                    released_at=now,
                    release_reason=reason,
                ),
            )
            state.allocations[alloc_key] = rec
            slot = (_logical_ref_key(prev.workspace), _logical_ref_key(prev.lease_binding.key))
            state.active_by_slot.pop(slot, None)
            state.last_at = now
            return rec

        raise ValueError('lease-store-corrupted')

    def _replay_conn(self, conn) -> _ReplayedState:
        rows = conn.execute(
            'SELECT seq, request_id, kind, payload_json, event_digest '
            'FROM workspace_lease_events ORDER BY seq ASC'
        ).fetchall()
        state = _ReplayedState()
        for expected_seq, (seq, req_id, kind, payload_json, event_digest) in enumerate(rows, 1):
            if seq != expected_seq:
                raise ValueError('lease-store-corrupted')
            try:
                payload = json.loads(payload_json)
            except Exception as err:
                raise ValueError('lease-store-corrupted') from err
            expected_digest = sha256_digest(canonical_json({
                'format': LEASE_STORE_FORMAT,
                'request_id': req_id,
                'kind': kind,
                'payload': payload,
            }))
            if event_digest != expected_digest:
                raise ValueError('lease-store-corrupted')
            try:
                entity = self._apply_payload(state, kind, payload)
            except (AttributeError, KeyError, TypeError, ValueError) as err:
                raise ValueError('lease-store-corrupted') from err
            state.requests[req_id] = (seq, kind, payload_json, event_digest, entity)
        return state

    def _commit(self, *, request_id: str, kind: str, payload: dict) -> LeaseStoreReceipt:
        _require(_text(request_id), 'lease-request-id')
        payload_bytes = canonical_json(payload)
        payload_json = payload_bytes.decode('utf-8')
        event_digest = sha256_digest(canonical_json({
            'format': LEASE_STORE_FORMAT,
            'request_id': request_id,
            'kind': kind,
            'payload': payload,
        }))
        with open_uri_transaction(self._uri, write=True, create=False) as conn:
            _init_tables(conn)
            state = self._replay_conn(conn)
            existing = state.requests.get(request_id)
            if existing is not None:
                seq, prev_kind, prev_json, prev_digest, prev_entity = existing
                _require(
                    prev_kind == kind and prev_json == payload_json and prev_digest == event_digest,
                    'lease-request-conflict',
                )
                return LeaseStoreReceipt(
                    sequence=seq,
                    request_id=request_id,
                    kind=prev_kind,
                    entity=prev_entity,
                    event_digest=prev_digest,
                    historical=True,
                )
            entity = self._apply_payload(state, kind, payload)
            cur = conn.execute(
                'INSERT INTO workspace_lease_events (request_id, kind, payload_json, event_digest) '
                'VALUES (?, ?, ?, ?)',
                (request_id, kind, payload_json, event_digest),
            )
            return LeaseStoreReceipt(
                sequence=int(cur.lastrowid),
                request_id=request_id,
                kind=kind,
                entity=entity,
                event_digest=event_digest,
                historical=False,
            )

    def allocate_workspace_lease(
        self,
        *,
        request_id: str,
        workspace: Ref,
        lease_binding: merge.LeaseBinding,
        boundary: Boundary,
        allowed_scope_prefixes: tuple,
        valid_from: int,
        expires_at: int,
        now: int,
    ) -> LeaseStoreReceipt:
        _require(merge._ref(workspace), 'lease-workspace-ref')
        _require(_valid_lease_binding(lease_binding), 'lease-binding-invalid')
        _require(_boundary(boundary), 'lease-boundary-invalid')
        _validate_path_tuple(allowed_scope_prefixes, err_prefix='lease-scope-prefix')
        _require(_valid_tick(valid_from) and _valid_tick(expires_at) and valid_from < expires_at, 'lease-window')
        _require(_valid_tick(now), 'lease-time-regression')
        return self._commit(
            request_id=request_id,
            kind='allocate',
            payload={
                'workspace': asdict(workspace),
                'lease_binding': asdict(lease_binding),
                'boundary': asdict(boundary),
                'allowed_scope_prefixes': list(allowed_scope_prefixes),
                'valid_from': valid_from,
                'expires_at': expires_at,
                'now': now,
            },
        )

    def verify_resource_scope_claim(
        self,
        *,
        allocation_ref: Ref,
        lease_binding: merge.LeaseBinding,
        boundary: Boundary,
        claimed_resource_paths: tuple,
        now: int,
    ) -> ResourceScopeClaimVerification:
        """Zero-writer verification of allocation holder binding, window, boundary, and resource scope claim."""
        _require(merge._ref(allocation_ref, merge.RESOURCE), 'lease-allocation-ref')
        _require(_valid_lease_binding(lease_binding), 'lease-binding-invalid')
        _require(_boundary(boundary), 'lease-boundary-invalid')
        _validate_path_tuple(claimed_resource_paths, err_prefix='lease-claimed-path')
        _require(_valid_tick(now), 'lease-window-inactive')

        with open_uri_transaction(self._uri, write=False, create=False) as conn:
            state = self._replay_conn(conn)
        alloc_key = _ref_key(allocation_ref)
        _require(alloc_key in state.allocations, 'lease-allocation-not-found')
        alloc = state.allocations[alloc_key]
        _require(alloc.state == 'active', 'lease-allocation-inactive')
        _require(alloc.boundary == boundary, 'lease-boundary-mismatch')
        _require(alloc.lease_binding == lease_binding, 'lease-binding-mismatch')
        _require(alloc.valid_from <= now < alloc.expires_at, 'lease-window-inactive')
        for p in claimed_resource_paths:
            _require(_path_within_prefixes(p, alloc.allowed_scope_prefixes), 'lease-scope-out-of-bounds')

        claim_digest = sha256_digest(canonical_json({
            'format': LEASE_STORE_FORMAT,
            'kind': 'ResourceScopeClaimVerification',
            'workspace': asdict(alloc.workspace),
            'allocation_ref': asdict(allocation_ref),
            'lease_ref': asdict(lease_binding.lease),
            'holder_ref': asdict(lease_binding.holder),
            'generation': lease_binding.generation,
            'fencing_token': lease_binding.fencing_token,
            'boundary': asdict(boundary),
            'claimed_resource_paths': list(claimed_resource_paths),
            'checked_at': now,
            'verified': True,
        }))
        return ResourceScopeClaimVerification(
            format=LEASE_STORE_FORMAT,
            workspace=alloc.workspace,
            allocation_ref=allocation_ref,
            lease_ref=lease_binding.lease,
            holder_ref=lease_binding.holder,
            generation=lease_binding.generation,
            fencing_token=lease_binding.fencing_token,
            boundary=boundary,
            claimed_resource_paths=claimed_resource_paths,
            checked_at=now,
            verified=True,
            claim_digest=claim_digest,
        )

    def admit_single_lease_use(
        self,
        *,
        request_id: str,
        use_ref: Ref,
        allocation_ref: Ref,
        lease_binding: merge.LeaseBinding,
        boundary: Boundary,
        work_order: Ref,
        originating_run: Ref,
        assignment_ref: Ref,
        claimed_resource_paths: tuple,
        now: int,
    ) -> LeaseStoreReceipt:
        _require(merge._ref(use_ref, merge.RESOURCE), 'lease-use-ref')
        _require(merge._ref(allocation_ref, merge.RESOURCE), 'lease-allocation-ref')
        _require(_valid_lease_binding(lease_binding), 'lease-binding-invalid')
        _require(_boundary(boundary), 'lease-boundary-invalid')
        _require(
            merge._ref(work_order) and merge._ref(originating_run) and merge._ref(assignment_ref),
            'lease-use-causal-refs',
        )
        _validate_path_tuple(claimed_resource_paths, err_prefix='lease-claimed-path')
        _require(_valid_tick(now), 'lease-time-regression')
        return self._commit(
            request_id=request_id,
            kind='admit_use',
            payload={
                'use_ref': asdict(use_ref),
                'allocation_ref': asdict(allocation_ref),
                'lease_binding': asdict(lease_binding),
                'boundary': asdict(boundary),
                'work_order': asdict(work_order),
                'originating_run': asdict(originating_run),
                'assignment_ref': asdict(assignment_ref),
                'claimed_resource_paths': list(claimed_resource_paths),
                'now': now,
            },
        )

    def settle_lease_use(
        self,
        *,
        request_id: str,
        use_ref: Ref,
        outcome: str,
        now: int,
    ) -> LeaseStoreReceipt:
        _require(merge._ref(use_ref, merge.RESOURCE), 'lease-use-ref')
        _require(type(outcome) is str and outcome in SETTLE_OUTCOMES, 'lease-settle-outcome')
        _require(_valid_tick(now), 'lease-time-regression')
        return self._commit(
            request_id=request_id,
            kind='settle_use',
            payload={
                'use_ref': asdict(use_ref),
                'outcome': outcome,
                'now': now,
            },
        )

    def release_allocation(
        self,
        *,
        request_id: str,
        allocation_ref: Ref,
        reason: str,
        now: int,
    ) -> LeaseStoreReceipt:
        _require(merge._ref(allocation_ref, merge.RESOURCE), 'lease-allocation-ref')
        _require(_text(reason), 'lease-release-reason')
        _require(_valid_tick(now), 'lease-time-regression')
        return self._commit(
            request_id=request_id,
            kind='release_allocation',
            payload={
                'allocation_ref': asdict(allocation_ref),
                'reason': reason,
                'now': now,
            },
        )

    def recover(self) -> dict:
        """Verify full persisted log integrity and return immutable snapshots of allocations and lease uses."""
        with open_uri_transaction(self._uri, write=False, create=False) as conn:
            state = self._replay_conn(conn)
        return {
            'allocations': tuple(state.allocations.values()),
            'uses': tuple(state.uses.values()),
            'event_count': len(state.requests),
        }
