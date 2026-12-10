"""BP01 Execution Authority local SQLite lifecycle for r36 WorkOrder and AgentRun."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
import sqlite3
from typing import Optional

from contract_subject_r36.artifact_assessment import _canonical
from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from contract_subject_r36.subject import digest_bytes
from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import BP03_POLICY_OWNER, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, _ref, _token, _window


FORMAT = 'r36-bp01-execution-lifecycle-fixture-v1'
BP01_OWNER = 'BP01 Execution Authority'
CONTROL_OWNER = 'BP01 Control Authority'
LINEAGE_OWNER = 'Lineage Authority'
CREATE_PURPOSE = 'execution-work-order-create'
ACTIVATE_PURPOSE = 'execution-agent-run-activate'
SPAWN_PURPOSE = 'execution-agent-run-spawn'
CONTROL_PURPOSE = 'execution-control-command'
SETTLE_PURPOSE = 'execution-agent-run-settle'
CLOSE_PURPOSE = 'execution-work-order-close'
READ_CURRENT_PURPOSE = 'execution-current-read'
READ_HISTORY_PURPOSE = 'execution-history-read'
TERMINAL_PHASES = frozenset(('succeeded', 'failed', 'cancelled'))
OUTCOME_PHASES = frozenset(('succeeded', 'failed', 'cancelled', 'unresolved'))
CONTROL_ACTIONS = frozenset(('cancel', 'suspend', 'resume'))
MAX_EVENTS = 128
MAX_RECORD = 32_768
TABLES = frozenset(('binding', 'events', 'outbox'))


@dataclass(frozen=True)
class ExecutionLineage:
    business_application: Ref
    client_application: Ref
    tenant: Ref
    principal: Ref


@dataclass(frozen=True)
class AdmissionDecision:
    reference: Ref
    authority: Ref
    scope: Ref
    lineage: ExecutionLineage
    work_order_grant: Ref
    root_run_grant: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class ExecutionAuthorization:
    reference: Ref
    issuer: Ref
    command: Ref
    lineage: ExecutionLineage
    observed_at: int
    expires_at: int
    outcome: str


@dataclass(frozen=True)
class CreateWorkOrderCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    admission: Ref
    work_order_grant: Ref
    root_run_grant: Ref
    work_order_identity: str
    root_run_identity: str
    request: str
    expected_previous: Optional[Ref]
    issued_at: int


@dataclass(frozen=True)
class ActivateRunCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    work_order_identity: str
    run_identity: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class SpawnChildCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    work_order_identity: str
    parent_identity: str
    child_identity: str
    child_grant: Ref
    request: str
    expected_parent: Ref
    expected_previous: Optional[Ref]
    issued_at: int


@dataclass(frozen=True)
class ControlCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    control_authority: Ref
    lineage: ExecutionLineage
    target_kind: str
    work_order_identity: str
    target_identity: str
    action: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class SettleRunCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    work_order_identity: str
    run_identity: str
    outcome: str
    has_unknown_effects: bool
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class CloseWorkOrderCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: ExecutionLineage
    work_order_identity: str
    outcome: str
    reason: str
    request: str
    expected_previous: Ref
    issued_at: int


@dataclass(frozen=True)
class WorkOrderState:
    reference: Ref
    identity: str
    phase: str
    root_run_identity: str
    lineage: ExecutionLineage
    admission: Ref
    grant: Ref
    cancellation_requested: bool


@dataclass(frozen=True)
class AgentRunState:
    reference: Ref
    identity: str
    work_order_identity: str
    role: str
    parent_identity: Optional[str]
    phase: str
    lineage: ExecutionLineage
    grant: Ref
    cancellation_requested: bool


@dataclass(frozen=True)
class ExecutionReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    work_order: WorkOrderState
    target_run: Optional[AgentRunState]
    affected_runs: tuple
    publication: bytes
    historical: bool
    billing_settled: bool = field(default=False, init=False)
    artifact_delivered: bool = field(default=False, init=False)
    cleanup_completed: bool = field(default=False, init=False)
    operation_authorization_created: bool = field(default=False, init=False)


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'format': FORMAT, 'kind': type(record).__name__, 'content': content}))


def _bp01_ref(ref):
    return _ref(ref) and ref.owner == BP01_OWNER


def _control_ref(ref):
    return _ref(ref) and ref.owner == CONTROL_OWNER


def _lineage_valid(lineage):
    return (
        type(lineage) is ExecutionLineage
        and all(_ref(ref) and ref.owner == LINEAGE_OWNER for ref in (
            lineage.business_application, lineage.client_application, lineage.tenant, lineage.principal,
        ))
    )


def _admission_valid(admission):
    return (
        type(admission) is AdmissionDecision
        and _bp01_ref(admission.reference) and _bp01_ref(admission.authority)
        and _ref(admission.scope) and _lineage_valid(admission.lineage)
        and _ref(admission.work_order_grant) and _ref(admission.root_run_grant)
        and admission.work_order_grant.owner == BP03_POLICY_OWNER
        and admission.root_run_grant.owner == BP03_POLICY_OWNER
        and type(admission.outcome) is str and admission.outcome == 'admitted'
        and _window(admission.observed_at, admission.expires_at) and _tick(admission.expires_at)
        and admission.reference.digest == content_digest(admission)
    )


def _authorization_valid(authorization):
    return (
        type(authorization) is ExecutionAuthorization
        and _ref(authorization.reference) and _ref(authorization.issuer) and _bp01_ref(authorization.command)
        and authorization.reference.owner == authorization.issuer.owner == BP03_POLICY_OWNER
        and _lineage_valid(authorization.lineage)
        and _window(authorization.observed_at, authorization.expires_at) and _tick(authorization.expires_at)
        and type(authorization.outcome) is str and authorization.outcome == 'allowed'
        and authorization.reference.digest == content_digest(authorization)
    )


def _command_valid(command):
    if not hasattr(command, 'reference') or not _bp01_ref(command.reference):
        return False
    if not (_ref(command.scope) and _bp01_ref(command.authority) and _lineage_valid(command.lineage)):
        return False
    if not (_token(command.request) and _tick(command.issued_at)):
        return False
    if type(command) is CreateWorkOrderCommand:
        ok = (
            _bp01_ref(command.admission)
            and _ref(command.work_order_grant) and command.work_order_grant.owner == BP03_POLICY_OWNER
            and _ref(command.root_run_grant) and command.root_run_grant.owner == BP03_POLICY_OWNER
            and _token(command.work_order_identity) and _token(command.root_run_identity)
            and command.expected_previous is None
            and len({command.reference.identity, command.work_order_identity, command.root_run_identity}) == 3
            and _bp01_ref(Ref(BP01_OWNER, command.work_order_identity, '1', command.reference.digest))
            and _bp01_ref(Ref(BP01_OWNER, command.root_run_identity, '1', command.reference.digest))
        )
    elif type(command) is ActivateRunCommand:
        ok = (
            _token(command.work_order_identity) and _token(command.run_identity)
            and _bp01_ref(command.expected_previous)
            and command.expected_previous.identity == command.run_identity
            and command.reference.identity not in (command.work_order_identity, command.run_identity)
        )
    elif type(command) is SpawnChildCommand:
        ok = (
            all(_token(v) for v in (command.work_order_identity, command.parent_identity, command.child_identity))
            and _ref(command.child_grant) and command.child_grant.owner == BP03_POLICY_OWNER
            and _bp01_ref(command.expected_parent) and command.expected_parent.identity == command.parent_identity
            and command.expected_previous is None
            and len({command.reference.identity, command.work_order_identity,
                     command.parent_identity, command.child_identity}) == 4
            and _bp01_ref(Ref(BP01_OWNER, command.child_identity, '1', command.reference.digest))
        )
    elif type(command) is ControlCommand:
        ok = (
            _control_ref(command.control_authority)
            and type(command.target_kind) is str and command.target_kind in ('work_order', 'agent_run')
            and all(_token(v) for v in (command.work_order_identity, command.target_identity, command.reason))
            and type(command.action) is str and command.action in CONTROL_ACTIONS
            and _bp01_ref(command.expected_previous) and command.expected_previous.identity == command.target_identity
            and (command.target_kind != 'work_order' or command.target_identity == command.work_order_identity)
            and command.reference.identity not in (command.work_order_identity, command.target_identity)
        )
    elif type(command) is SettleRunCommand:
        ok = (
            all(_token(v) for v in (command.work_order_identity, command.run_identity, command.reason))
            and type(command.outcome) is str and command.outcome in OUTCOME_PHASES
            and type(command.has_unknown_effects) is bool
            and _bp01_ref(command.expected_previous) and command.expected_previous.identity == command.run_identity
            and command.reference.identity not in (command.work_order_identity, command.run_identity)
        )
    elif type(command) is CloseWorkOrderCommand:
        ok = (
            all(_token(v) for v in (command.work_order_identity, command.reason))
            and type(command.outcome) is str and command.outcome in OUTCOME_PHASES
            and _bp01_ref(command.expected_previous)
            and command.expected_previous.identity == command.work_order_identity
            and command.reference.identity != command.work_order_identity
        )
    else:
        return False
    return ok and command.reference.digest == content_digest(command)


def _verify_frame(frame, artifact, artifact_class, issuer, *, policy, subject, execution, reader, lineage, now,
                  purpose, verify, reason):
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


@contextmanager
def _open_transaction(uri, *, write=False, create=False):
    mode = 'rwc' if create else ('rw' if write else 'ro')
    db = sqlite3.connect(f'{uri}?mode={mode}', uri=True, isolation_level=None)
    try:
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'execution-store-isolation')
        if write:
            db.execute('PRAGMA main.synchronous=FULL')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        if write:
            _require(
                db.execute('PRAGMA main.journal_mode').fetchone()[0] in ('delete', 'truncate', 'persist', 'wal')
                and db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3),
                'execution-store-durability',
            )
        yield db
        db.execute('COMMIT')
    except BaseException:
        if db.in_transaction:
            try:
                db.execute('ROLLBACK')
            except sqlite3.Error:
                pass
        raise
    finally:
        db.close()


def _state_ref(identity, revision_num, payload):
    return Ref(BP01_OWNER, identity, str(revision_num), digest_bytes(_canonical(payload)))


def _next_rev(ref):
    return int(ref.revision) + 1


def _encode_event(command, authorization):
    return _canonical({
        'format': FORMAT, 'kind': type(command).__name__,
        'command': asdict(command), 'authorization': asdict(authorization),
    })


def _decode_lineage(data):
    return ExecutionLineage(*(Ref(**data[k]) for k in (
        'business_application', 'client_application', 'tenant', 'principal',
    )))


def _decode_event(raw):
    document = json.loads(raw)
    kind = document['kind']
    cmd = document['command']
    cmd['reference'] = Ref(**cmd['reference'])
    cmd['scope'] = Ref(**cmd['scope'])
    cmd['authority'] = Ref(**cmd['authority'])
    cmd['lineage'] = _decode_lineage(cmd['lineage'])
    if cmd['expected_previous'] is not None:
        cmd['expected_previous'] = Ref(**cmd['expected_previous'])
    if kind == 'CreateWorkOrderCommand':
        for name in ('admission', 'work_order_grant', 'root_run_grant'):
            cmd[name] = Ref(**cmd[name])
        command = CreateWorkOrderCommand(**cmd)
    elif kind == 'ActivateRunCommand':
        command = ActivateRunCommand(**cmd)
    elif kind == 'SpawnChildCommand':
        cmd['child_grant'] = Ref(**cmd['child_grant'])
        cmd['expected_parent'] = Ref(**cmd['expected_parent'])
        command = SpawnChildCommand(**cmd)
    elif kind == 'ControlCommand':
        cmd['control_authority'] = Ref(**cmd['control_authority'])
        command = ControlCommand(**cmd)
    elif kind == 'SettleRunCommand':
        command = SettleRunCommand(**cmd)
    elif kind == 'CloseWorkOrderCommand':
        command = CloseWorkOrderCommand(**cmd)
    else:
        raise ValueError('execution-record-kind')
    return command, Ref(**document['authorization'])


def _descendants(runs, root_identity):
    order = []
    queue = [root_identity]
    while queue:
        current = queue.pop(0)
        children = sorted(
            identity for identity, run in runs.items() if run.parent_identity == current
        )
        order.extend(children)
        queue.extend(children)
    return tuple(order)


def _ancestors(runs, run_identity):
    chain, seen = [], {run_identity}
    parent_id = runs[run_identity].parent_identity
    while parent_id is not None and parent_id not in seen:
        seen.add(parent_id)
        parent = runs[parent_id]
        chain.append(parent)
        parent_id = parent.parent_identity
    return tuple(chain)


class ExecutionLifecycleStore:
    """Owner-local SQLite store for one BP01 scope and single ExecutionLineage."""

    def __init__(self, path, *, scope, authority, control_authority, lineage, create=False):
        _require(
            _ref(scope) and _bp01_ref(authority) and _control_ref(control_authority)
            and _lineage_valid(lineage) and type(create) is bool,
            'execution-store-input',
        )
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._control_authority = control_authority
        self._lineage = lineage
        self._binding = _canonical({
            'format': FORMAT, 'scope': asdict(scope), 'authority': asdict(authority),
            'control_authority': asdict(control_authority), 'lineage': asdict(lineage),
        })
        with _open_transaction(self._uri, write=create, create=create) as db:
            if create:
                _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
                         'execution-store-not-empty')
                db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
                db.execute('''CREATE TABLE main.events (
                    sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE, content BLOB NOT NULL
                )''')
                db.execute('CREATE TABLE main.outbox (sequence INTEGER PRIMARY KEY, message BLOB NOT NULL)')
                db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (self._binding,))
            self._history(db)

    def _check_command_scope(self, command):
        _require(_command_valid(command), 'execution-command-selection')
        _require(command.lineage == self._lineage, 'execution-lineage-mismatch')
        _require((command.scope, command.authority) == (self._scope, self._authority), 'execution-command-scope')
        if type(command) is ControlCommand:
            _require(command.control_authority == self._control_authority, 'execution-control-authority')

    @staticmethod
    def _apply_step(command, authorization, raw, work_orders, runs, claimed_identities, last_issued_at):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'execution-time-regression')
        _require(command.reference.identity not in claimed_identities, 'execution-identity-claimed')
        affected_runs = []
        target_run = None
        if type(command) is CreateWorkOrderCommand:
            _require(
                command.work_order_identity not in work_orders
                and command.work_order_identity not in claimed_identities
                and command.root_run_identity not in runs
                and command.root_run_identity not in claimed_identities,
                'execution-identity-claimed',
            )
            wo_ref = _state_ref(command.work_order_identity, 1, {
                'entity': 'WorkOrder', 'identity': command.work_order_identity, 'phase': 'created',
                'cancellation_requested': False, 'root': command.root_run_identity,
                'command': asdict(command.reference),
            })
            wo = WorkOrderState(
                wo_ref, command.work_order_identity, 'created', command.root_run_identity,
                command.lineage, command.admission, command.work_order_grant, False,
            )
            run_ref = _state_ref(command.root_run_identity, 1, {
                'entity': 'AgentRun', 'identity': command.root_run_identity,
                'work_order': command.work_order_identity, 'role': 'root', 'parent': None,
                'phase': 'created', 'cancellation_requested': False, 'command': asdict(command.reference),
            })
            root = AgentRunState(
                run_ref, command.root_run_identity, command.work_order_identity, 'root', None,
                'created', command.lineage, command.root_run_grant, False,
            )
            work_orders[wo.identity] = wo
            runs[root.identity] = root
            target_run = root
            affected_runs.append(root)
            claimed_identities.update((command.reference.identity, wo.identity, root.identity))
            kind = 'work-order-created'
        elif type(command) is ActivateRunCommand:
            wo = work_orders.get(command.work_order_identity)
            run = runs.get(command.run_identity)
            _require(wo is not None and run is not None and run.work_order_identity == wo.identity,
                     'execution-unknown-target')
            _require(run.reference == command.expected_previous, 'execution-stale-head')
            ancestors = _ancestors(runs, run.identity)
            _require(
                not wo.cancellation_requested and not run.cancellation_requested
                and not any(item.cancellation_requested for item in ancestors),
                'execution-cancelled-blocks-new-work',
            )
            _require(
                wo.phase in ('created', 'active') and run.phase == 'created'
                and all(item.phase == 'active' for item in ancestors),
                'execution-invalid-transition',
            )
            new_run_ref = _state_ref(run.identity, _next_rev(run.reference), {
                'entity': 'AgentRun', 'identity': run.identity, 'previous': asdict(run.reference),
                'phase': 'active', 'cancellation_requested': False, 'command': asdict(command.reference),
            })
            run = replace(run, reference=new_run_ref, phase='active')
            runs[run.identity] = run
            if wo.phase == 'created':
                new_wo_ref = _state_ref(wo.identity, _next_rev(wo.reference), {
                    'entity': 'WorkOrder', 'identity': wo.identity, 'previous': asdict(wo.reference),
                    'phase': 'active', 'cancellation_requested': False, 'command': asdict(command.reference),
                })
                wo = replace(wo, reference=new_wo_ref, phase='active')
                work_orders[wo.identity] = wo
            target_run = run
            affected_runs.append(run)
            claimed_identities.add(command.reference.identity)
            kind = 'agent-run-activated'
        elif type(command) is SpawnChildCommand:
            wo = work_orders.get(command.work_order_identity)
            parent = runs.get(command.parent_identity)
            _require(wo is not None and parent is not None and parent.work_order_identity == wo.identity,
                     'execution-unknown-target')
            _require(parent.reference == command.expected_parent, 'execution-stale-head')
            ancestors = _ancestors(runs, parent.identity)
            _require(
                not wo.cancellation_requested and not parent.cancellation_requested
                and not any(item.cancellation_requested for item in ancestors),
                'execution-cancelled-blocks-new-work',
            )
            _require(
                wo.phase == 'active' and parent.phase == 'active'
                and all(item.phase == 'active' for item in ancestors),
                'execution-invalid-transition',
            )
            _require(command.child_identity not in runs and command.child_identity not in claimed_identities,
                     'execution-identity-claimed')
            child_ref = _state_ref(command.child_identity, 1, {
                'entity': 'AgentRun', 'identity': command.child_identity, 'work_order': wo.identity,
                'role': 'child', 'parent': parent.identity, 'phase': 'created',
                'cancellation_requested': False, 'command': asdict(command.reference),
            })
            child = AgentRunState(
                child_ref, command.child_identity, wo.identity, 'child', parent.identity,
                'created', command.lineage, command.child_grant, False,
            )
            runs[child.identity] = child
            target_run = child
            affected_runs.append(child)
            claimed_identities.update((command.reference.identity, child.identity))
            kind = 'agent-run-spawned'
        elif type(command) is ControlCommand:
            wo = work_orders.get(command.work_order_identity)
            _require(wo is not None, 'execution-unknown-target')
            if command.target_kind == 'work_order':
                _require(wo.reference == command.expected_previous, 'execution-stale-head')
                _require(wo.phase not in TERMINAL_PHASES, 'execution-terminal-immutable')
                if command.action == 'cancel':
                    _require(wo.phase != 'cancelling', 'execution-already-cancelling')
                    new_phase, new_cancelled = 'cancelling', True
                    propagate_ids = sorted(
                        ident for ident, item in runs.items()
                        if item.work_order_identity == wo.identity
                        and item.phase not in TERMINAL_PHASES
                        and (item.phase != 'cancelling' or not item.cancellation_requested)
                    )
                elif command.action == 'suspend':
                    _require(not wo.cancellation_requested, 'execution-cancelled-blocks-new-work')
                    _require(wo.phase == 'active', 'execution-invalid-transition')
                    new_phase, new_cancelled, propagate_ids = 'suspended', False, []
                else:
                    _require(not wo.cancellation_requested, 'execution-cancelled-blocks-new-work')
                    _require(wo.phase == 'suspended', 'execution-invalid-transition')
                    new_phase, new_cancelled, propagate_ids = 'active', False, []
                new_wo_ref = _state_ref(wo.identity, _next_rev(wo.reference), {
                    'entity': 'WorkOrder', 'identity': wo.identity, 'previous': asdict(wo.reference),
                    'phase': new_phase, 'cancellation_requested': new_cancelled,
                    'command': asdict(command.reference),
                })
                wo = replace(wo, reference=new_wo_ref, phase=new_phase, cancellation_requested=new_cancelled)
                work_orders[wo.identity] = wo
                for ident in propagate_ids:
                    item = runs[ident]
                    ref = _state_ref(ident, _next_rev(item.reference), {
                        'entity': 'AgentRun', 'identity': ident, 'previous': asdict(item.reference),
                        'phase': 'cancelling', 'cancellation_requested': True,
                        'command': asdict(command.reference),
                    })
                    updated = replace(item, reference=ref, phase='cancelling', cancellation_requested=True)
                    runs[ident] = updated
                    affected_runs.append(updated)
            else:
                run = runs.get(command.target_identity)
                _require(run is not None and run.work_order_identity == wo.identity, 'execution-unknown-target')
                _require(run.reference == command.expected_previous, 'execution-stale-head')
                _require(run.phase not in TERMINAL_PHASES, 'execution-terminal-immutable')
                ancestors = _ancestors(runs, run.identity)
                if command.action == 'cancel':
                    _require(run.phase != 'cancelling', 'execution-already-cancelling')
                    new_phase, new_cancelled = 'cancelling', True
                    descendants = [
                        ident for ident in _descendants(runs, run.identity)
                        if runs[ident].phase not in TERMINAL_PHASES
                        and (runs[ident].phase != 'cancelling' or not runs[ident].cancellation_requested)
                    ]
                elif command.action == 'suspend':
                    _require(
                        not wo.cancellation_requested and not run.cancellation_requested
                        and not any(item.cancellation_requested for item in ancestors),
                        'execution-cancelled-blocks-new-work',
                    )
                    _require(
                        wo.phase == 'active' and run.phase == 'active'
                        and all(item.phase == 'active' for item in ancestors),
                        'execution-invalid-transition',
                    )
                    new_phase, new_cancelled, descendants = 'suspended', False, []
                else:
                    _require(
                        not wo.cancellation_requested and not run.cancellation_requested
                        and not any(item.cancellation_requested for item in ancestors),
                        'execution-cancelled-blocks-new-work',
                    )
                    _require(
                        wo.phase == 'active' and run.phase == 'suspended'
                        and all(item.phase == 'active' for item in ancestors),
                        'execution-invalid-transition',
                    )
                    new_phase, new_cancelled, descendants = 'active', False, []
                ref = _state_ref(run.identity, _next_rev(run.reference), {
                    'entity': 'AgentRun', 'identity': run.identity, 'previous': asdict(run.reference),
                    'phase': new_phase, 'cancellation_requested': new_cancelled,
                    'command': asdict(command.reference),
                })
                run = replace(run, reference=ref, phase=new_phase, cancellation_requested=new_cancelled)
                runs[run.identity] = run
                target_run = run
                affected_runs.append(run)
                for ident in descendants:
                    item = runs[ident]
                    d_ref = _state_ref(ident, _next_rev(item.reference), {
                        'entity': 'AgentRun', 'identity': ident, 'previous': asdict(item.reference),
                        'phase': 'cancelling', 'cancellation_requested': True,
                        'command': asdict(command.reference),
                    })
                    updated = replace(item, reference=d_ref, phase='cancelling', cancellation_requested=True)
                    runs[ident] = updated
                    affected_runs.append(updated)
                if (
                    command.action == 'cancel' and run.identity == wo.root_run_identity
                    and wo.phase not in TERMINAL_PHASES
                    and (wo.phase != 'cancelling' or not wo.cancellation_requested)
                ):
                    new_wo_ref = _state_ref(wo.identity, _next_rev(wo.reference), {
                        'entity': 'WorkOrder', 'identity': wo.identity, 'previous': asdict(wo.reference),
                        'phase': 'cancelling', 'cancellation_requested': True,
                        'command': asdict(command.reference),
                    })
                    wo = replace(wo, reference=new_wo_ref, phase='cancelling', cancellation_requested=True)
                    work_orders[wo.identity] = wo
            claimed_identities.add(command.reference.identity)
            kind = 'execution-control-' + command.action
        elif type(command) is SettleRunCommand:
            wo = work_orders.get(command.work_order_identity)
            run = runs.get(command.run_identity)
            _require(wo is not None and run is not None and run.work_order_identity == wo.identity,
                     'execution-unknown-target')
            _require(run.reference == command.expected_previous, 'execution-stale-head')
            _require(run.phase not in TERMINAL_PHASES, 'execution-terminal-immutable')
            ancestors = _ancestors(runs, run.identity)
            if command.outcome in TERMINAL_PHASES:
                _require(not command.has_unknown_effects, 'execution-unknown-effect-blocks-terminal')
                child_ids = _descendants(runs, run.identity)
                _require(all(runs[cid].phase in TERMINAL_PHASES for cid in child_ids),
                         'execution-children-not-terminal')
                if command.outcome == 'succeeded':
                    _require(
                        not wo.cancellation_requested and not run.cancellation_requested
                        and not any(item.cancellation_requested for item in ancestors),
                        'execution-cancelled-cannot-succeed',
                    )
                    _require(
                        wo.phase in ('active', 'unresolved') and run.phase in ('active', 'unresolved')
                        and all(item.phase == 'active' for item in ancestors),
                        'execution-invalid-transition',
                    )
                elif command.outcome == 'cancelled':
                    _require(
                        wo.cancellation_requested or run.cancellation_requested
                        or any(item.cancellation_requested for item in ancestors),
                        'execution-invalid-transition',
                    )
            new_run_ref = _state_ref(run.identity, _next_rev(run.reference), {
                'entity': 'AgentRun', 'identity': run.identity, 'previous': asdict(run.reference),
                'phase': command.outcome, 'cancellation_requested': run.cancellation_requested,
                'unknown_effects': command.has_unknown_effects, 'command': asdict(command.reference),
            })
            run = replace(run, reference=new_run_ref, phase=command.outcome)
            runs[run.identity] = run
            target_run = run
            affected_runs.append(run)
            claimed_identities.add(command.reference.identity)
            kind = 'agent-run-settled'
        else:
            wo = work_orders.get(command.work_order_identity)
            _require(wo is not None, 'execution-unknown-target')
            _require(wo.reference == command.expected_previous, 'execution-stale-head')
            _require(wo.phase not in TERMINAL_PHASES, 'execution-terminal-immutable')
            wo_runs = [item for item in runs.values() if item.work_order_identity == wo.identity]
            if command.outcome in TERMINAL_PHASES:
                if command.outcome == 'succeeded':
                    _require(not wo.cancellation_requested, 'execution-cancelled-cannot-succeed')
                    _require(wo.phase in ('active', 'unresolved'), 'execution-invalid-transition')
                elif command.outcome == 'cancelled':
                    _require(wo.cancellation_requested, 'execution-invalid-transition')
                _require(not any(item.phase == 'unresolved' for item in wo_runs), 'execution-unresolved-run')
                _require(all(item.phase in TERMINAL_PHASES for item in wo_runs), 'execution-runs-not-terminal')
                _require(runs[wo.root_run_identity].phase == command.outcome, 'execution-work-order-outcome-mismatch')
            new_wo_ref = _state_ref(wo.identity, _next_rev(wo.reference), {
                'entity': 'WorkOrder', 'identity': wo.identity, 'previous': asdict(wo.reference),
                'phase': command.outcome, 'cancellation_requested': wo.cancellation_requested,
                'command': asdict(command.reference),
            })
            wo = replace(wo, reference=new_wo_ref, phase=command.outcome)
            work_orders[wo.identity] = wo
            claimed_identities.add(command.reference.identity)
            kind = 'work-order-closed'

        event_identity = 'event-' + command.reference.identity
        _require(_token(event_identity) and event_identity not in claimed_identities, 'execution-identity-claimed')
        claimed_identities.add(event_identity)
        event_ref = Ref(BP01_OWNER, event_identity, '1', digest_bytes(raw))
        publication = _canonical({
            'format': FORMAT, 'kind': kind, 'event': asdict(event_ref),
            'work_order': asdict(wo.reference), 'work_order_phase': wo.phase,
            'work_order_cancellation_requested': wo.cancellation_requested,
            'affected_runs': [{
                'reference': asdict(item.reference), 'phase': item.phase,
                'cancellation_requested': item.cancellation_requested,
            } for item in affected_runs],
            'billing_settled': False, 'artifact_delivered': False,
            'cleanup_completed': False, 'operation_authorization_created': False,
        })
        return ExecutionReceipt(
            event_ref, kind, command, authorization, wo, target_run, tuple(affected_runs), publication, False,
        )

    def _history(self, db):
        _require({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
                 == TABLES, 'execution-store-tables')
        stored = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
        _require(len(stored) == 1 and stored[0][0] == self._binding, 'execution-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.events WHERE typeof(content) <> 'blob'
                                  OR length(content) > ? LIMIT 1''', (MAX_RECORD,)).fetchone()
                 and not db.execute('''SELECT 1 FROM main.outbox WHERE typeof(message) <> 'blob'
                                      OR length(message) > ? LIMIT 1''', (MAX_RECORD,)).fetchone(),
                 'execution-record-size')
        events = db.execute('SELECT sequence, request, content FROM main.events ORDER BY sequence LIMIT ?',
                            (MAX_EVENTS + 1,)).fetchall()
        outbox = db.execute('SELECT sequence, message FROM main.outbox ORDER BY sequence LIMIT ?',
                            (MAX_EVENTS + 1,)).fetchall()
        _require(len(events) == len(outbox) <= MAX_EVENTS, 'execution-history-count')
        work_orders, runs, receipts, claimed_identities = {}, {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('execution-record-content') from error
            self._check_command_scope(command)
            _require(
                _ref(authorization) and authorization.owner == BP03_POLICY_OWNER
                and raw == _encode_event(command, authorization)
                and sequence == msg_seq == ordinal and request == command.request and request not in receipts,
                'execution-record-integrity',
            )
            head = self._apply_step(command, authorization, raw, work_orders, runs, claimed_identities, last_issued_at)
            _require(message == head.publication, 'execution-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            input_refs = [command.scope, command.authority, authorization]
            if type(command) is CreateWorkOrderCommand:
                input_refs.extend((command.admission, command.work_order_grant, command.root_run_grant))
            elif type(command) is SpawnChildCommand:
                input_refs.append(command.child_grant)
            elif type(command) is ControlCommand:
                input_refs.append(command.control_authority)
            history_inputs.update(ref.identity for ref in input_refs if ref.owner == BP01_OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.work_order.reference,
                                 *(item.reference for item in head.affected_runs)))
        _require(not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
                 'execution-history-version-conflict')
        _require(stored[0][1:] == (len(events), head.reference.digest if head else None), 'execution-store-head')
        return head, work_orders, runs, receipts, claimed_identities, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose, lineage_ref, now, verify,
                extra_frames=(), extra_records=()):
        self._check_command_scope(selected)
        self._check_command_scope(observed)
        command = observed
        _require(selected == observed and _tick(now) and command.issued_at == now and _ref(lineage_ref),
                 'execution-command-selection')
        _require(
            _authorization_valid(authorization) and authorization.command == command.reference
            and authorization.lineage == self._lineage and authorization.observed_at == now,
            'execution-authorization',
        )
        _verify_frame(
            auth_frame, authorization.reference, 'execution-authorization', authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='execution-auth-proof',
        )
        frames = (auth_frame, *extra_frames)
        with _open_transaction(self._uri, write=True) as db:
            _, work_orders, runs, receipts, claimed_identities, history_refs, last_issued_at = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'execution-request-conflict',
                )
                replay_access_refs = tuple(_references(_access_records(frames)))
                _require(
                    not any(ref.owner == BP01_OWNER and ref.identity in claimed_identities
                            for ref in replay_access_refs),
                    'execution-output-identity-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                    now=now, prefix='execution',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'execution-history-count')
            raw = _encode_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'execution-record-size')
            receipt = self._apply_step(
                command, authorization.reference, raw, work_orders, runs, claimed_identities, last_issued_at,
            )
            outputs = {command.reference.identity, receipt.reference.identity}
            if type(command) is CreateWorkOrderCommand:
                outputs.update((command.work_order_identity, command.root_run_identity))
            elif type(command) is SpawnChildCommand:
                outputs.add(command.child_identity)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames), *extra_records,
            )))
            _require(not any(ref.owner == BP01_OWNER and ref.identity in outputs for ref in existing_refs),
                     'execution-output-identity-conflict')
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.work_order.reference,
                         *(item.reference for item in receipt.affected_runs)),
                now=now, prefix='execution',
            )
            _require(problem is None, problem)
            sequence = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (sequence, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (sequence, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (sequence, receipt.publication))
            stored, _, _, written, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == sequence, 'execution-commit-integrity')
            return receipt

    def create_work_order(self, *, selected, observed, admission, admission_frame, authorization, auth_frame,
                          lineage_ref, now, verify):
        _require(type(observed) is CreateWorkOrderCommand and type(selected) is CreateWorkOrderCommand,
                 'execution-command-selection')
        _require(
            _admission_valid(admission) and admission.reference == observed.admission
            and admission.authority == self._authority and admission.scope == self._scope
            and admission.lineage == self._lineage
            and (admission.work_order_grant, admission.root_run_grant) == (
                observed.work_order_grant, observed.root_run_grant
            )
            and admission.observed_at <= now < admission.expires_at,
            'execution-admission',
        )
        _verify_frame(
            admission_frame, admission.reference, 'execution-admission', admission.authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=CREATE_PURPOSE,
            verify=verify, reason='execution-admission-proof',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=CREATE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(admission_frame,), extra_records=(admission,),
        )

    def activate_run(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is ActivateRunCommand and type(selected) is ActivateRunCommand,
                 'execution-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=ACTIVATE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def spawn_child(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is SpawnChildCommand and type(selected) is SpawnChildCommand,
                 'execution-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=SPAWN_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def apply_control(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is ControlCommand and type(selected) is ControlCommand,
                 'execution-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=CONTROL_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def settle_run(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is SettleRunCommand and type(selected) is SettleRunCommand,
                 'execution-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=SETTLE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def close_work_order(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is CloseWorkOrderCommand and type(selected) is CloseWorkOrderCommand,
                 'execution-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=CLOSE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, target_kind, expected, frame, reader, lineage_ref, now, verify):
        """Read the current WorkOrder or AgentRun state under protected proof."""
        _require(
            type(target_kind) is str and target_kind in ('work_order', 'agent_run')
            and _bp01_ref(expected) and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'execution-read-selection',
        )
        _verify_frame(
            frame, expected, 'execution-current-' + target_kind, self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_CURRENT_PURPOSE,
            verify=verify, reason='execution-read-proof',
        )
        with _open_transaction(self._uri) as db:
            _, work_orders, runs, _, _, history_refs, _ = self._history(db)
            current = (work_orders if target_kind == 'work_order' else runs).get(expected.identity)
            _require(current is not None and current.reference == expected, 'execution-read-current')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='execution-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected, frame, reader, lineage_ref, now, verify):
        """Read one historical execution receipt under protected proof."""
        self._check_command_scope(command)
        _require(
            _bp01_ref(expected) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and _ref(lineage_ref) and _tick(now),
            'execution-recovery-selection',
        )
        _require(now >= command.issued_at, 'execution-recovery-time')
        _verify_frame(
            frame, expected, 'execution-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=READ_HISTORY_PURPOSE,
            verify=verify, reason='execution-recovery-proof',
        )
        with _open_transaction(self._uri) as db:
            _, _, _, receipts, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'execution-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='execution-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
