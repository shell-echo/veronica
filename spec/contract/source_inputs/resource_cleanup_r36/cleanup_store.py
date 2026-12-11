"""BP04 Resource Lifecycle and Dispatch Reliability local SQLite stores for r36 F07 cleanup."""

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
    verify_protected_frame,
)


LIFECYCLE_OWNER = 'BP04 Resource Lifecycle Authority'
DISPATCH_OWNER = 'BP04 Dispatch Reliability Authority'
BP03_AUTH_OWNER = 'BP03 Authorization Authority'

LIFECYCLE_FORMAT = 'r36-bp04-resource-cleanup-lifecycle-fixture-v1'
DISPATCH_FORMAT = 'r36-bp04-cleanup-dispatch-fixture-v1'

NEGATIVE_PURPOSE = 'cleanup-negative-lifecycle-record'
BINDING_PURPOSE = 'cleanup-executor-binding-issue'
ADMISSION_PURPOSE = 'cleanup-execution-admission-issue'
RECONCILE_PURPOSE = 'cleanup-reconciliation-apply'
REUSE_PURPOSE = 'cleanup-scope-reuse-authorize'
LIFECYCLE_READ_PURPOSE = 'cleanup-lifecycle-current-read'
LIFECYCLE_RECOVER_PURPOSE = 'cleanup-lifecycle-history-read'

DISPATCH_COMMIT_PURPOSE = 'cleanup-dispatch-attempt-commit'
DISPATCH_OBS_PURPOSE = 'cleanup-dispatch-observation-record'
DISPATCH_READ_PURPOSE = 'cleanup-dispatch-current-read'
DISPATCH_RECOVER_PURPOSE = 'cleanup-dispatch-history-read'

CLEANUP_OUTCOMES = frozenset(('succeeded', 'failed', 'unknown'))
OBSERVATION_KINDS = frozenset((
    'transport_ack', 'endpoint_accepted', 'physical_succeeded',
    'physical_failed', 'timeout', 'response_lost', 'unknown',
))
AUTH_STAGES = frozenset((
    'negative_lifecycle', 'binding_creation', 'cleanup_effect',
    'reconciliation', 'reuse_authorization', 'dispatch_commit', 'dispatch_observation',
))


@dataclass(frozen=True)
class CleanupRoute:
    capability_port_profile: Ref
    provider_binding: Ref
    provider_config: Ref
    protected_endpoint: Ref


@dataclass(frozen=True)
class CleanupAuthorization:
    reference: Ref
    issuer: Ref
    stage: str
    decision: Ref
    lineage: AccountingLineage
    observed_at: int
    expires_at: int
    outcome: str


def _route_valid(route):
    return (
        type(route) is CleanupRoute
        and _ref(route.capability_port_profile) and _ref(route.provider_binding)
        and _ref(route.provider_config) and _ref(route.protected_endpoint)
    )


def _decode_route(raw):
    return CleanupRoute(
        Ref(**raw['capability_port_profile']),
        Ref(**raw['provider_binding']),
        Ref(**raw['provider_config']),
        Ref(**raw['protected_endpoint']),
    )


def _auth_valid(auth, format_tag, expected_stage):
    return (
        type(auth) is CleanupAuthorization
        and owner_ref(auth.reference, BP03_AUTH_OWNER)
        and owner_ref(auth.issuer, BP03_AUTH_OWNER)
        and auth.stage == expected_stage and auth.stage in AUTH_STAGES
        and _ref(auth.decision) and lineage_valid(auth.lineage)
        and _window(auth.observed_at, auth.expires_at)
        and auth.outcome == 'allowed'
        and auth.reference.digest == content_digest(auth, format_tag)
    )


# --- Resource Lifecycle Cleanup Store ---


@dataclass(frozen=True)
class NegativeCleanupLifecycleCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    resource_key: str
    lineage: AccountingLineage
    allocation_ref: Ref
    former_holder_binding: Ref
    generation: int
    fencing_token: str
    expected_previous: Optional[Ref]
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class IssueCleanupBindingCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    resource_key: str
    lineage: AccountingLineage
    cleanup_attempt_identity: str
    binding_identity: str
    cleanup_actor: Ref
    route: CleanupRoute
    command_digest: str
    expected_lifecycle_head: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class IssueCleanupAdmissionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    resource_key: str
    lineage: AccountingLineage
    cleanup_attempt_identity: str
    admission_identity: str
    binding_identity: str
    expected_binding: Ref
    expected_lifecycle_head: Ref
    command_digest: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class ReconcileCleanupCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    resource_key: str
    lineage: AccountingLineage
    admission_identity: str
    expected_admission: Ref
    dispatch_observation: Ref
    expected_lifecycle_head: Ref
    physical_outcome: str
    fence_acknowledged: bool
    all_endpoints_covered: bool
    has_conflicting_effects: bool
    outcome: str
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class AuthorizeScopeReuseCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    resource_key: str
    lineage: AccountingLineage
    new_allocation_ref: Ref
    expected_lifecycle_head: Ref
    reason: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class CleanupExecutorBinding:
    reference: Ref
    identity: str
    cleanup_attempt_identity: str
    lifecycle_head: Ref
    binding_authorization: Ref
    former_holder_binding: Ref
    cleanup_actor: Ref
    route: CleanupRoute
    command_digest: str
    generation: int
    fencing_token: str


@dataclass(frozen=True)
class CleanupExecutionAdmission:
    reference: Ref
    identity: str
    cleanup_attempt_identity: str
    lifecycle_head: Ref
    binding_ref: Ref
    effect_authorization: Ref
    command_digest: str
    generation: int
    fencing_token: str


@dataclass(frozen=True)
class LifecycleCleanupState:
    phase: str
    head: Optional[Ref]
    generation: int
    fencing_token: Optional[str]
    former_holder_binding: Optional[Ref]
    orphan_obligation_open: bool
    reuse_blocked: bool


@dataclass(frozen=True)
class LifecycleCleanupReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    state: LifecycleCleanupState
    binding: Optional[CleanupExecutorBinding]
    admission: Optional[CleanupExecutionAdmission]
    publication: bytes
    historical: bool
    workspace_content_mutated: bool = field(default=False, init=False)
    positive_lease_created: bool = field(default=False, init=False)
    business_work_created: bool = field(default=False, init=False)
    former_holder_authority_granted: bool = field(default=False, init=False)
    expected_absence_fabricated: bool = field(default=False, init=False)


def lifecycle_digest(record):
    return content_digest(record, LIFECYCLE_FORMAT)


def _lifecycle_cmd_valid(cmd):
    if type(cmd) is NegativeCleanupLifecycleCommand:
        ok = (
            owner_ref(cmd.reference, LIFECYCLE_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, LIFECYCLE_OWNER) and _token(cmd.resource_key)
            and lineage_valid(cmd.lineage) and _ref(cmd.allocation_ref) and _ref(cmd.former_holder_binding)
            and is_int(cmd.generation) and cmd.generation > 0 and _token(cmd.fencing_token)
            and (cmd.expected_previous is None or owner_ref(cmd.expected_previous, LIFECYCLE_OWNER))
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
        )
    elif type(cmd) is IssueCleanupBindingCommand:
        ok = (
            owner_ref(cmd.reference, LIFECYCLE_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, LIFECYCLE_OWNER) and _token(cmd.resource_key)
            and lineage_valid(cmd.lineage) and _token(cmd.cleanup_attempt_identity)
            and _token(cmd.binding_identity) and _ref(cmd.cleanup_actor) and _route_valid(cmd.route)
            and _token(cmd.command_digest) and owner_ref(cmd.expected_lifecycle_head, LIFECYCLE_OWNER)
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
        )
    elif type(cmd) is IssueCleanupAdmissionCommand:
        ok = (
            owner_ref(cmd.reference, LIFECYCLE_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, LIFECYCLE_OWNER) and _token(cmd.resource_key)
            and lineage_valid(cmd.lineage) and _token(cmd.cleanup_attempt_identity)
            and _token(cmd.admission_identity) and _token(cmd.binding_identity)
            and owner_ref(cmd.expected_binding, LIFECYCLE_OWNER)
            and owner_ref(cmd.expected_lifecycle_head, LIFECYCLE_OWNER)
            and _token(cmd.command_digest) and _token(cmd.reason) and _token(cmd.request)
            and _tick(cmd.issued_at)
        )
    elif type(cmd) is ReconcileCleanupCommand:
        ok = (
            owner_ref(cmd.reference, LIFECYCLE_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, LIFECYCLE_OWNER) and _token(cmd.resource_key)
            and lineage_valid(cmd.lineage) and _token(cmd.admission_identity)
            and owner_ref(cmd.expected_admission, LIFECYCLE_OWNER)
            and owner_ref(cmd.dispatch_observation, DISPATCH_OWNER)
            and owner_ref(cmd.expected_lifecycle_head, LIFECYCLE_OWNER)
            and cmd.physical_outcome in CLEANUP_OUTCOMES
            and all(type(flag) is bool for flag in (
                cmd.fence_acknowledged, cmd.all_endpoints_covered, cmd.has_conflicting_effects,
            ))
            and cmd.outcome in CLEANUP_OUTCOMES and _token(cmd.reason) and _token(cmd.request)
            and _tick(cmd.issued_at)
        )
    elif type(cmd) is AuthorizeScopeReuseCommand:
        ok = (
            owner_ref(cmd.reference, LIFECYCLE_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, LIFECYCLE_OWNER) and _token(cmd.resource_key)
            and lineage_valid(cmd.lineage) and _ref(cmd.new_allocation_ref)
            and owner_ref(cmd.expected_lifecycle_head, LIFECYCLE_OWNER)
            and _token(cmd.reason) and _token(cmd.request) and _tick(cmd.issued_at)
        )
    else:
        return False
    return ok and cmd.reference.digest == lifecycle_digest(cmd)


def _encode_lifecycle(cmd, auth):
    return _canonical({
        'format': LIFECYCLE_FORMAT, 'kind': type(cmd).__name__,
        'command': asdict(cmd), 'authorization': asdict(auth),
    })


def _decode_lifecycle(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == LIFECYCLE_FORMAT, 'cleanup-record-content')
    kind, rec = doc['kind'], dict(doc['command'])
    rec['reference'] = Ref(**rec['reference'])
    rec['scope'] = Ref(**rec['scope'])
    rec['authority'] = Ref(**rec['authority'])
    rec['lineage'] = decode_lineage(rec['lineage'])
    if kind == 'NegativeCleanupLifecycleCommand':
        rec['allocation_ref'] = Ref(**rec['allocation_ref'])
        rec['former_holder_binding'] = Ref(**rec['former_holder_binding'])
        rec['expected_previous'] = None if rec['expected_previous'] is None else Ref(**rec['expected_previous'])
        cmd = NegativeCleanupLifecycleCommand(**rec)
    elif kind == 'IssueCleanupBindingCommand':
        rec['cleanup_actor'] = Ref(**rec['cleanup_actor'])
        rec['route'] = _decode_route(rec['route'])
        rec['expected_lifecycle_head'] = Ref(**rec['expected_lifecycle_head'])
        cmd = IssueCleanupBindingCommand(**rec)
    elif kind == 'IssueCleanupAdmissionCommand':
        rec['expected_binding'] = Ref(**rec['expected_binding'])
        rec['expected_lifecycle_head'] = Ref(**rec['expected_lifecycle_head'])
        cmd = IssueCleanupAdmissionCommand(**rec)
    elif kind == 'ReconcileCleanupCommand':
        rec['expected_admission'] = Ref(**rec['expected_admission'])
        rec['dispatch_observation'] = Ref(**rec['dispatch_observation'])
        rec['expected_lifecycle_head'] = Ref(**rec['expected_lifecycle_head'])
        cmd = ReconcileCleanupCommand(**rec)
    elif kind == 'AuthorizeScopeReuseCommand':
        rec['new_allocation_ref'] = Ref(**rec['new_allocation_ref'])
        rec['expected_lifecycle_head'] = Ref(**rec['expected_lifecycle_head'])
        cmd = AuthorizeScopeReuseCommand(**rec)
    else:
        raise ValueError('cleanup-record-kind')
    return cmd, Ref(**doc['authorization'])


class ResourceLifecycleCleanupStore:
    """BP04 Resource Lifecycle Authority SQLite store under one stable resource_key."""

    def __init__(self, path, *, scope, authority, resource_key, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, LIFECYCLE_OWNER) and _token(resource_key)
            and lineage_valid(lineage) and type(create) is bool,
            'cleanup-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._resource_key = resource_key
        self._lineage = lineage
        self._binding = _canonical({
            'format': LIFECYCLE_FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'resource_key': resource_key, 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='cleanup') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='cleanup')
            self._history(db)

    def _check_scope(self, cmd):
        _require(_lifecycle_cmd_valid(cmd), 'cleanup-command-selection')
        _require(cmd.lineage == self._lineage, 'cleanup-lineage-mismatch')
        _require(
            (cmd.scope, cmd.authority, cmd.resource_key) == (self._scope, self._authority, self._resource_key),
            'cleanup-scope-mismatch',
        )

    @staticmethod
    def _apply_step(cmd, auth, raw, state, bindings, bound_attempts, admissions, admitted_attempts,
                    claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= cmd.issued_at, 'cleanup-time-regression')
        _require(cmd.reference.identity not in claimed_identities, 'cleanup-identity-claimed')
        binding_out, admission_out = None, None
        if type(cmd) is NegativeCleanupLifecycleCommand:
            _require(state.phase in ('absent', 'reused'), 'cleanup-invalid-transition')
            _require(cmd.expected_previous == state.head, 'cleanup-stale-head')
            _require(cmd.generation > state.generation, 'cleanup-generation-regression')
            new_head = state_ref(LIFECYCLE_OWNER, 'lifecycle-head',
                                 1 if state.head is None else next_rev(state.head), {
                                     'entity': 'CleanupLifecycleHead', 'phase': 'cleanup_required',
                                     'generation': cmd.generation, 'fencing_token': cmd.fencing_token,
                                     'previous': None if state.head is None else asdict(state.head),
                                     'command': asdict(cmd.reference),
                                 })
            state = LifecycleCleanupState(
                'cleanup_required', new_head, cmd.generation, cmd.fencing_token,
                cmd.former_holder_binding, True, True,
            )
            claimed_identities.add(cmd.reference.identity)
            kind = 'cleanup-negative-lifecycle-recorded'
        elif type(cmd) is IssueCleanupBindingCommand:
            _require(state.phase in ('cleanup_required', 'cleanup_failed', 'cleanup_unknown'),
                     'cleanup-invalid-transition')
            _require(cmd.expected_lifecycle_head == state.head, 'cleanup-stale-head')
            _require(cmd.binding_identity not in bindings and cmd.binding_identity not in claimed_identities,
                     'cleanup-identity-claimed')
            _require(
                cmd.cleanup_attempt_identity not in bound_attempts
                and cmd.cleanup_attempt_identity not in admitted_attempts,
                'cleanup-attempt-already-bound',
            )
            _require(
                (cmd.cleanup_actor.owner, cmd.cleanup_actor.identity)
                != (state.former_holder_binding.owner, state.former_holder_binding.identity),
                'cleanup-former-holder-forbidden',
            )
            b_ref = state_ref(LIFECYCLE_OWNER, cmd.binding_identity, 1, {
                'entity': 'CleanupExecutorBinding', 'identity': cmd.binding_identity,
                'attempt': cmd.cleanup_attempt_identity, 'lifecycle_head': asdict(state.head),
                'actor': asdict(cmd.cleanup_actor), 'route': asdict(cmd.route),
                'command_digest': cmd.command_digest, 'generation': state.generation,
                'fencing_token': state.fencing_token, 'command': asdict(cmd.reference),
            })
            binding_out = CleanupExecutorBinding(
                b_ref, cmd.binding_identity, cmd.cleanup_attempt_identity, state.head, auth,
                state.former_holder_binding, cmd.cleanup_actor, cmd.route, cmd.command_digest,
                state.generation, state.fencing_token,
            )
            bindings[binding_out.identity] = binding_out
            bound_attempts.add(cmd.cleanup_attempt_identity)
            claimed_identities.update((cmd.reference.identity, binding_out.identity))
            kind = 'cleanup-executor-binding-issued'
        elif type(cmd) is IssueCleanupAdmissionCommand:
            _require(state.phase in ('cleanup_required', 'cleanup_failed', 'cleanup_unknown'),
                     'cleanup-invalid-transition')
            _require(cmd.expected_lifecycle_head == state.head, 'cleanup-stale-head')
            bound = bindings.get(cmd.binding_identity)
            _require(
                bound is not None and bound.reference == cmd.expected_binding
                and bound.cleanup_attempt_identity == cmd.cleanup_attempt_identity
                and bound.command_digest == cmd.command_digest,
                'cleanup-binding-mismatch',
            )
            _require(bound.lifecycle_head == state.head, 'cleanup-binding-stale')
            _require(auth != bound.binding_authorization, 'cleanup-effect-auth-must-be-distinct')
            _require(cmd.cleanup_attempt_identity not in admitted_attempts, 'cleanup-attempt-already-admitted')
            _require(cmd.admission_identity not in admissions and cmd.admission_identity not in claimed_identities,
                     'cleanup-identity-claimed')
            a_ref = state_ref(LIFECYCLE_OWNER, cmd.admission_identity, 1, {
                'entity': 'CleanupExecutionAdmission', 'identity': cmd.admission_identity,
                'attempt': cmd.cleanup_attempt_identity, 'lifecycle_head': asdict(state.head),
                'binding': asdict(bound.reference), 'effect_auth': asdict(auth),
                'command_digest': cmd.command_digest, 'generation': state.generation,
                'fencing_token': state.fencing_token, 'command': asdict(cmd.reference),
            })
            admission_out = CleanupExecutionAdmission(
                a_ref, cmd.admission_identity, cmd.cleanup_attempt_identity, state.head,
                bound.reference, auth, cmd.command_digest, state.generation, state.fencing_token,
            )
            admissions[admission_out.identity] = admission_out
            admitted_attempts.add(cmd.cleanup_attempt_identity)
            claimed_identities.update((cmd.reference.identity, admission_out.identity))
            kind = 'cleanup-execution-admission-issued'
        elif type(cmd) is ReconcileCleanupCommand:
            _require(state.phase in ('cleanup_required', 'cleanup_failed', 'cleanup_unknown'),
                     'cleanup-invalid-transition')
            _require(cmd.expected_lifecycle_head == state.head, 'cleanup-stale-head')
            admitted = admissions.get(cmd.admission_identity)
            _require(
                admitted is not None and admitted.reference == cmd.expected_admission
                and admitted.generation == state.generation,
                'cleanup-admission-mismatch',
            )
            if cmd.outcome == 'succeeded':
                _require(
                    cmd.physical_outcome == 'succeeded' and cmd.fence_acknowledged is True
                    and cmd.all_endpoints_covered is True and not cmd.has_conflicting_effects,
                    'cleanup-insufficient-release-proof',
                )
                new_phase, orphan_open, reuse_blocked = 'released_reusable', False, False
            elif cmd.outcome == 'failed':
                _require(cmd.physical_outcome == 'failed' and not cmd.has_conflicting_effects,
                         'cleanup-reconcile-outcome-mismatch')
                new_phase, orphan_open, reuse_blocked = 'cleanup_failed', True, True
            else:
                new_phase, orphan_open, reuse_blocked = 'cleanup_unknown', True, True
            new_head = state_ref(LIFECYCLE_OWNER, 'lifecycle-head', next_rev(state.head), {
                'entity': 'CleanupLifecycleHead', 'phase': new_phase, 'outcome': cmd.outcome,
                'orphan_obligation_open': orphan_open, 'reuse_blocked': reuse_blocked,
                'previous': asdict(state.head), 'admission': asdict(admitted.reference),
                'dispatch_observation': asdict(cmd.dispatch_observation), 'command': asdict(cmd.reference),
            })
            state = replace(
                state, phase=new_phase, head=new_head,
                orphan_obligation_open=orphan_open, reuse_blocked=reuse_blocked,
            )
            claimed_identities.add(cmd.reference.identity)
            kind = 'cleanup-reconciled-' + cmd.outcome
        else:
            _require(cmd.expected_lifecycle_head == state.head, 'cleanup-stale-head')
            if state.phase == 'cleanup_unknown':
                raise ValueError('cleanup-unknown-blocks-reuse')
            _require(
                state.phase == 'released_reusable' and not state.orphan_obligation_open
                and not state.reuse_blocked,
                'cleanup-obligation-open',
            )
            new_head = state_ref(LIFECYCLE_OWNER, 'lifecycle-head', next_rev(state.head), {
                'entity': 'CleanupLifecycleHead', 'phase': 'reused',
                'previous': asdict(state.head), 'new_allocation': asdict(cmd.new_allocation_ref),
                'command': asdict(cmd.reference),
            })
            state = replace(state, phase='reused', head=new_head)
            claimed_identities.add(cmd.reference.identity)
            kind = 'cleanup-scope-reuse-authorized'

        event_identity = 'event-' + cmd.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'cleanup-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(LIFECYCLE_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': LIFECYCLE_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'phase': state.phase, 'head': None if state.head is None else asdict(state.head),
            'orphan_obligation_open': state.orphan_obligation_open, 'reuse_blocked': state.reuse_blocked,
            'workspace_content_mutated': False, 'positive_lease_created': False,
            'business_work_created': False, 'former_holder_authority_granted': False,
            'expected_absence_fabricated': False,
        })
        return (
            LifecycleCleanupReceipt(event_ref, kind, cmd, auth, state, binding_out, admission_out, publication, False),
            state,
        )

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='cleanup')
        state = LifecycleCleanupState('absent', None, 0, None, None, False, False)
        bindings, bound_attempts, admissions, admitted_attempts = {}, set(), {}, set()
        receipts, claimed_identities, history_refs = {}, {'lifecycle-head'}, []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                cmd, auth = _decode_lifecycle(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('cleanup-record-content') from error
            self._check_scope(cmd)
            _require(
                owner_ref(auth, BP03_AUTH_OWNER)
                and raw == _encode_lifecycle(cmd, auth)
                and sequence == msg_seq == ordinal and request == cmd.request and request not in receipts,
                'cleanup-record-integrity',
            )
            head, state = self._apply_step(
                cmd, auth, raw, state, bindings, bound_attempts, admissions, admitted_attempts,
                claimed_identities, last_issued_at,
            )
            _require(message == head.publication, 'cleanup-publication-integrity')
            receipts[request] = head
            last_issued_at = cmd.issued_at
            history_refs.extend((*_references(cmd), auth, head.reference))
            if state.head is not None:
                history_refs.append(state.head)
            if head.binding is not None:
                history_refs.append(head.binding.reference)
            if head.admission is not None:
                history_refs.append(head.admission.reference)
        _require(_consistent_versions(history_refs), 'cleanup-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'cleanup-store-head')
        return (head, state, bindings, bound_attempts, admissions, admitted_attempts, receipts,
                claimed_identities, history_refs, last_issued_at)

    def _commit(self, *, selected, observed, authorization, auth_frame, stage, purpose, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        cmd = observed
        _require(selected == observed and _tick(now) and cmd.issued_at == now and _ref(lineage_ref),
                 'cleanup-command-selection')
        _require(
            _auth_valid(authorization, LIFECYCLE_FORMAT, stage)
            and authorization.decision == cmd.reference
            and authorization.lineage == self._lineage and authorization.observed_at == now,
            'cleanup-authorization',
        )
        verify_protected_frame(
            auth_frame, authorization.reference, 'cleanup-authorization', authorization.issuer,
            policy=self._authority, subject=self._scope, execution=cmd.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='cleanup-auth-proof',
        )
        frames = (auth_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='cleanup') as db:
            (_, state, bindings, bound_attempts, admissions, admitted_attempts, receipts,
             claimed_identities, history_refs, last_issued_at) = self._history(db)
            if cmd.request in receipts:
                existing = receipts[cmd.request]
                _require(
                    existing.command == cmd and existing.authorization == authorization.reference,
                    'cleanup-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == LIFECYCLE_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'cleanup-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, cmd, authorization, lineage_ref), now=now, prefix='cleanup',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'cleanup-history-count')
            raw = _encode_lifecycle(cmd, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'cleanup-record-size')
            receipt, new_state = self._apply_step(
                cmd, authorization.reference, raw, state, bindings, bound_attempts, admissions, admitted_attempts,
                claimed_identities, last_issued_at,
            )
            outputs = {'lifecycle-head', cmd.reference.identity, receipt.reference.identity}
            if receipt.binding is not None:
                outputs.add(receipt.binding.identity)
            if receipt.admission is not None:
                outputs.add(receipt.admission.identity)
            existing_refs = tuple(_references((
                cmd.scope, cmd.authority, cmd.lineage, authorization.reference,
                authorization.issuer, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == LIFECYCLE_OWNER and ref.identity in outputs for ref in existing_refs),
                     'cleanup-output-identity-conflict')
            extra_out = [ref for ref in (
                new_state.head,
                None if receipt.binding is None else receipt.binding.reference,
                None if receipt.admission is None else receipt.admission.reference,
            ) if ref is not None]
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, cmd, receipt.reference, *extra_out),
                now=now, prefix='cleanup',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, cmd.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, _, _, _, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'cleanup-commit-integrity')
            return receipt

    def record_negative_lifecycle(self, **kwargs):
        _require(type(kwargs.get('observed')) is NegativeCleanupLifecycleCommand
                 and type(kwargs.get('selected')) is NegativeCleanupLifecycleCommand, 'cleanup-command-selection')
        return self._commit(stage='negative_lifecycle', purpose=NEGATIVE_PURPOSE, **kwargs)

    def issue_executor_binding(self, **kwargs):
        _require(type(kwargs.get('observed')) is IssueCleanupBindingCommand
                 and type(kwargs.get('selected')) is IssueCleanupBindingCommand, 'cleanup-command-selection')
        return self._commit(stage='binding_creation', purpose=BINDING_PURPOSE, **kwargs)

    def issue_cleanup_admission(self, **kwargs):
        _require(type(kwargs.get('observed')) is IssueCleanupAdmissionCommand
                 and type(kwargs.get('selected')) is IssueCleanupAdmissionCommand, 'cleanup-command-selection')
        return self._commit(stage='cleanup_effect', purpose=ADMISSION_PURPOSE, **kwargs)

    def reconcile_cleanup(self, **kwargs):
        _require(type(kwargs.get('observed')) is ReconcileCleanupCommand
                 and type(kwargs.get('selected')) is ReconcileCleanupCommand, 'cleanup-command-selection')
        return self._commit(stage='reconciliation', purpose=RECONCILE_PURPOSE, **kwargs)

    def authorize_scope_reuse(self, **kwargs):
        _require(type(kwargs.get('observed')) is AuthorizeScopeReuseCommand
                 and type(kwargs.get('selected')) is AuthorizeScopeReuseCommand, 'cleanup-command-selection')
        return self._commit(stage='reuse_authorization', purpose=REUSE_PURPOSE, **kwargs)

    def read_current(self, *, expected, frame, reader, lineage_ref, now, verify):
        _require(owner_ref(expected, LIFECYCLE_OWNER) and _ref(reader) and _ref(lineage_ref) and _tick(now),
                 'cleanup-read-selection')
        verify_protected_frame(
            frame, expected, 'cleanup-lifecycle-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=LIFECYCLE_READ_PURPOSE,
            verify=verify, reason='cleanup-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='cleanup') as db:
            _, state, _, _, _, _, _, _, history_refs, _ = self._history(db)
            _require(state.head is not None and state.head == expected, 'cleanup-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='cleanup-read')
            _require(problem is None, problem)
            return state

    def recover(self, *, command, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(command)
        _require(
            owner_ref(expected, LIFECYCLE_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'cleanup-recovery-selection',
        )
        _require(now >= command.issued_at, 'cleanup-recovery-time')
        verify_protected_frame(
            frame, expected, 'cleanup-lifecycle-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=LIFECYCLE_RECOVER_PURPOSE,
            verify=verify, reason='cleanup-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='cleanup') as db:
            _, _, _, _, _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'cleanup-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='cleanup-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)


# --- Dispatch Reliability Cleanup Store ---


@dataclass(frozen=True)
class CommitDispatchAttemptCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    cleanup_attempt_identity: str
    admission_ref: Ref
    binding_ref: Ref
    cleanup_actor: Ref
    route: CleanupRoute
    command_digest: str
    request: str
    issued_at: int


@dataclass(frozen=True)
class RecordDispatchObservationCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: AccountingLineage
    cleanup_attempt_identity: str
    expected_attempt_head: Ref
    observation_kind: str
    producer: Ref
    raw_evidence: Ref
    request: str
    issued_at: int


@dataclass(frozen=True)
class CleanupDispatchAttemptState:
    reference: Ref
    cleanup_attempt_identity: str
    admission_ref: Ref
    binding_ref: Ref
    disposition: str
    endpoint_accepted: bool
    physical_outcome: str
    conflicting_observations: bool


@dataclass(frozen=True)
class DispatchReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    attempt: CleanupDispatchAttemptState
    publication: bytes
    historical: bool
    workspace_content_mutated: bool = field(default=False, init=False)
    positive_lease_created: bool = field(default=False, init=False)
    business_work_created: bool = field(default=False, init=False)
    former_holder_authority_granted: bool = field(default=False, init=False)
    expected_absence_fabricated: bool = field(default=False, init=False)


def dispatch_digest(record):
    return content_digest(record, DISPATCH_FORMAT)


def _dispatch_cmd_valid(cmd):
    if type(cmd) is CommitDispatchAttemptCommand:
        ok = (
            owner_ref(cmd.reference, DISPATCH_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, DISPATCH_OWNER) and lineage_valid(cmd.lineage)
            and _token(cmd.cleanup_attempt_identity) and owner_ref(cmd.admission_ref, LIFECYCLE_OWNER)
            and owner_ref(cmd.binding_ref, LIFECYCLE_OWNER) and _ref(cmd.cleanup_actor)
            and _route_valid(cmd.route) and _token(cmd.command_digest)
            and _token(cmd.request) and _tick(cmd.issued_at)
        )
    elif type(cmd) is RecordDispatchObservationCommand:
        ok = (
            owner_ref(cmd.reference, DISPATCH_OWNER) and _ref(cmd.scope)
            and owner_ref(cmd.authority, DISPATCH_OWNER) and lineage_valid(cmd.lineage)
            and _token(cmd.cleanup_attempt_identity) and owner_ref(cmd.expected_attempt_head, DISPATCH_OWNER)
            and cmd.observation_kind in OBSERVATION_KINDS and _ref(cmd.producer) and _ref(cmd.raw_evidence)
            and _token(cmd.request) and _tick(cmd.issued_at)
        )
    else:
        return False
    return ok and cmd.reference.digest == dispatch_digest(cmd)


def _encode_dispatch(cmd, auth):
    return _canonical({
        'format': DISPATCH_FORMAT, 'kind': type(cmd).__name__,
        'command': asdict(cmd), 'authorization': asdict(auth),
    })


def _decode_dispatch(raw):
    doc = json.loads(raw.decode('utf-8'))
    _require(type(doc) is dict and doc.get('format') == DISPATCH_FORMAT, 'dispatch-record-content')
    kind, rec = doc['kind'], dict(doc['command'])
    rec['reference'] = Ref(**rec['reference'])
    rec['scope'] = Ref(**rec['scope'])
    rec['authority'] = Ref(**rec['authority'])
    rec['lineage'] = decode_lineage(rec['lineage'])
    if kind == 'CommitDispatchAttemptCommand':
        rec['admission_ref'] = Ref(**rec['admission_ref'])
        rec['binding_ref'] = Ref(**rec['binding_ref'])
        rec['cleanup_actor'] = Ref(**rec['cleanup_actor'])
        rec['route'] = _decode_route(rec['route'])
        cmd = CommitDispatchAttemptCommand(**rec)
    elif kind == 'RecordDispatchObservationCommand':
        rec['expected_attempt_head'] = Ref(**rec['expected_attempt_head'])
        rec['producer'] = Ref(**rec['producer'])
        rec['raw_evidence'] = Ref(**rec['raw_evidence'])
        cmd = RecordDispatchObservationCommand(**rec)
    else:
        raise ValueError('dispatch-record-kind')
    return cmd, Ref(**doc['authorization'])


class CleanupDispatchStore:
    """Independent BP04 Dispatch Reliability Authority SQLite store for cleanup attempts."""

    def __init__(self, path, *, scope, authority, lineage, create=False):
        _require(
            _ref(scope) and owner_ref(authority, DISPATCH_OWNER)
            and lineage_valid(lineage) and type(create) is bool,
            'dispatch-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = _canonical({
            'format': DISPATCH_FORMAT, 'scope': asdict(scope),
            'authority': asdict(authority), 'lineage': asdict(lineage),
        })
        with open_sqlite_tx(self._uri, write=create, create=create, reason_prefix='dispatch') as db:
            if create:
                init_store_tables(db, self._binding, reason_prefix='dispatch')
            self._history(db)

    def _check_scope(self, cmd):
        _require(_dispatch_cmd_valid(cmd), 'dispatch-command-selection')
        _require(cmd.lineage == self._lineage, 'dispatch-lineage-mismatch')
        _require((cmd.scope, cmd.authority) == (self._scope, self._authority), 'dispatch-scope-mismatch')

    @staticmethod
    def _apply_step(cmd, auth, raw, attempts, claimed_admissions, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= cmd.issued_at, 'dispatch-time-regression')
        _require(cmd.reference.identity not in claimed_identities, 'dispatch-identity-claimed')
        if type(cmd) is CommitDispatchAttemptCommand:
            _require(
                cmd.cleanup_attempt_identity not in attempts
                and cmd.cleanup_attempt_identity not in claimed_identities,
                'dispatch-attempt-claimed',
            )
            _require(cmd.admission_ref not in claimed_admissions, 'dispatch-admission-claimed')
            a_ref = state_ref(DISPATCH_OWNER, cmd.cleanup_attempt_identity, 1, {
                'entity': 'CleanupDispatchAttempt', 'attempt': cmd.cleanup_attempt_identity,
                'admission': asdict(cmd.admission_ref), 'binding': asdict(cmd.binding_ref),
                'disposition': 'possibly_dispatched', 'endpoint_accepted': False,
                'physical_outcome': 'unknown', 'conflicting_observations': False,
                'command': asdict(cmd.reference),
            })
            attempt = CleanupDispatchAttemptState(
                a_ref, cmd.cleanup_attempt_identity, cmd.admission_ref, cmd.binding_ref,
                'possibly_dispatched', False, 'unknown', False,
            )
            attempts[attempt.cleanup_attempt_identity] = attempt
            claimed_admissions.add(cmd.admission_ref)
            claimed_identities.update((cmd.reference.identity, attempt.cleanup_attempt_identity))
            kind = 'cleanup-dispatch-attempt-committed'
        else:
            attempt = attempts.get(cmd.cleanup_attempt_identity)
            _require(attempt is not None, 'dispatch-unknown-attempt')
            _require(attempt.reference == cmd.expected_attempt_head, 'dispatch-stale-head')
            # Timeout, response_lost, transport_ack, and unknown NEVER prove non-dispatch.
            endpoint_accepted = attempt.endpoint_accepted
            physical_outcome = attempt.physical_outcome
            disposition = attempt.disposition
            conflicting = attempt.conflicting_observations
            if cmd.observation_kind == 'endpoint_accepted':
                endpoint_accepted = True
            elif cmd.observation_kind in ('physical_succeeded', 'physical_failed'):
                reported = 'succeeded' if cmd.observation_kind == 'physical_succeeded' else 'failed'
                if conflicting or (physical_outcome in ('succeeded', 'failed') and physical_outcome != reported):
                    conflicting = True
                    physical_outcome = 'unknown'
                    disposition = 'conflicting'
                elif reported == 'succeeded':
                    endpoint_accepted = True
                    physical_outcome = 'succeeded'
                    disposition = 'observed_terminal'
                else:
                    physical_outcome = 'failed'
                    disposition = 'observed_terminal'
            new_ref = state_ref(DISPATCH_OWNER, attempt.cleanup_attempt_identity, next_rev(attempt.reference), {
                'entity': 'CleanupDispatchAttempt', 'attempt': attempt.cleanup_attempt_identity,
                'previous': asdict(attempt.reference), 'observation_kind': cmd.observation_kind,
                'disposition': disposition, 'endpoint_accepted': endpoint_accepted,
                'physical_outcome': physical_outcome, 'conflicting_observations': conflicting,
                'command': asdict(cmd.reference),
            })
            attempt = replace(
                attempt, reference=new_ref, disposition=disposition,
                endpoint_accepted=endpoint_accepted, physical_outcome=physical_outcome,
                conflicting_observations=conflicting,
            )
            attempts[attempt.cleanup_attempt_identity] = attempt
            claimed_identities.add(cmd.reference.identity)
            kind = 'cleanup-dispatch-observation-' + cmd.observation_kind

        event_identity = 'event-' + cmd.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'dispatch-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(DISPATCH_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': DISPATCH_FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'attempt': asdict(attempt.reference), 'disposition': attempt.disposition,
            'endpoint_accepted': attempt.endpoint_accepted, 'physical_outcome': attempt.physical_outcome,
            'conflicting_observations': attempt.conflicting_observations,
            'workspace_content_mutated': False, 'positive_lease_created': False,
            'business_work_created': False, 'former_holder_authority_granted': False,
            'expected_absence_fabricated': False,
        })
        return DispatchReceipt(event_ref, kind, cmd, auth, attempt, publication, False)

    def _history(self, db):
        binding_row, events, outbox = load_store_rows(db, self._binding, reason_prefix='dispatch')
        attempts, claimed_admissions, receipts, claimed_identities, history_refs = {}, set(), {}, set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                cmd, auth = _decode_dispatch(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('dispatch-record-content') from error
            self._check_scope(cmd)
            _require(
                owner_ref(auth, BP03_AUTH_OWNER)
                and raw == _encode_dispatch(cmd, auth)
                and sequence == msg_seq == ordinal and request == cmd.request and request not in receipts,
                'dispatch-record-integrity',
            )
            head = self._apply_step(cmd, auth, raw, attempts, claimed_admissions, claimed_identities, last_issued_at)
            _require(message == head.publication, 'dispatch-publication-integrity')
            receipts[request] = head
            last_issued_at = cmd.issued_at
            history_refs.extend((*_references(cmd), auth, head.reference, head.attempt.reference))
        _require(_consistent_versions(history_refs), 'dispatch-history-version-conflict')
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'dispatch-store-head')
        return head, attempts, claimed_admissions, receipts, claimed_identities, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, stage, purpose, lineage_ref, now, verify):
        self._check_scope(selected)
        self._check_scope(observed)
        cmd = observed
        _require(selected == observed and _tick(now) and cmd.issued_at == now and _ref(lineage_ref),
                 'dispatch-command-selection')
        _require(
            _auth_valid(authorization, DISPATCH_FORMAT, stage)
            and authorization.decision == cmd.reference
            and authorization.lineage == self._lineage and authorization.observed_at == now,
            'dispatch-authorization',
        )
        verify_protected_frame(
            auth_frame, authorization.reference, 'dispatch-authorization', authorization.issuer,
            policy=self._authority, subject=self._scope, execution=cmd.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='dispatch-auth-proof',
        )
        frames = (auth_frame,)
        with open_sqlite_tx(self._uri, write=True, reason_prefix='dispatch') as db:
            _, attempts, claimed_admissions, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            if cmd.request in receipts:
                existing = receipts[cmd.request]
                _require(
                    existing.command == cmd and existing.authorization == authorization.reference,
                    'dispatch-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == DISPATCH_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'dispatch-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, cmd, authorization, lineage_ref), now=now, prefix='dispatch',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'dispatch-history-count')
            raw = _encode_dispatch(cmd, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'dispatch-record-size')
            receipt = self._apply_step(
                cmd, authorization.reference, raw, attempts, claimed_admissions, claimed_identities, last_issued_at,
            )
            outputs = {cmd.reference.identity, receipt.reference.identity}
            if type(cmd) is CommitDispatchAttemptCommand:
                outputs.add(cmd.cleanup_attempt_identity)
            existing_refs = tuple(_references((
                cmd.scope, cmd.authority, cmd.lineage, authorization.reference,
                authorization.issuer, lineage_ref, _access_records(frames),
            )))
            _require(not any(ref.owner == DISPATCH_OWNER and ref.identity in outputs for ref in existing_refs),
                     'dispatch-output-identity-conflict')
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, cmd, receipt.reference, receipt.attempt.reference),
                now=now, prefix='dispatch',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, cmd.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'dispatch-commit-integrity')
            return receipt

    def commit_dispatch_attempt(self, **kwargs):
        _require(type(kwargs.get('observed')) is CommitDispatchAttemptCommand
                 and type(kwargs.get('selected')) is CommitDispatchAttemptCommand, 'dispatch-command-selection')
        return self._commit(stage='dispatch_commit', purpose=DISPATCH_COMMIT_PURPOSE, **kwargs)

    def record_dispatch_observation(self, **kwargs):
        _require(type(kwargs.get('observed')) is RecordDispatchObservationCommand
                 and type(kwargs.get('selected')) is RecordDispatchObservationCommand, 'dispatch-command-selection')
        return self._commit(stage='dispatch_observation', purpose=DISPATCH_OBS_PURPOSE, **kwargs)

    def read_current(self, *, expected, frame, reader, lineage_ref, now, verify):
        _require(owner_ref(expected, DISPATCH_OWNER) and _ref(reader) and _ref(lineage_ref) and _tick(now),
                 'dispatch-read-selection')
        verify_protected_frame(
            frame, expected, 'cleanup-dispatch-current', self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=DISPATCH_READ_PURPOSE,
            verify=verify, reason='dispatch-read-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='dispatch') as db:
            _, attempts, _, _, _, history_refs, _ = self._history(db)
            attempt = attempts.get(expected.identity)
            _require(attempt is not None and attempt.reference == expected, 'dispatch-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='dispatch-read')
            _require(problem is None, problem)
            return attempt

    def recover(self, *, command, expected, frame, reader, lineage_ref, now, verify):
        self._check_scope(command)
        _require(
            owner_ref(expected, DISPATCH_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'dispatch-recovery-selection',
        )
        _require(now >= command.issued_at, 'dispatch-recovery-time')
        verify_protected_frame(
            frame, expected, 'cleanup-dispatch-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=DISPATCH_RECOVER_PURPOSE,
            verify=verify, reason='dispatch-recovery-proof',
        )
        with open_sqlite_tx(self._uri, reason_prefix='dispatch') as db:
            _, _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'dispatch-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='dispatch-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
