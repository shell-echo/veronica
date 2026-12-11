"""BP01 Context Authority local SQLite store for r36 B05 Context, HistoryCut, and ParentJointBinding."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
from pathlib import Path
from typing import Optional

from contract_subject_r36.artifact_result_store import _require
from contract_subject_r36.baseline_predecessors import _references
from contract_subject_r36.dependency_lock_predecessor import _consistent_versions
from contract_subject_r36.gate_policy import _tick
from contract_subject_r36.kernel_freeze_decision_store import _access_records
from contract_subject_r36.kernel_freeze_predecessors import _frame_consistency_problem
from data_handling_r36.common import (
    BP03_AUTH_OWNER,
    HANDLING_OWNER,
    DataLineage,
    MAX_EVENTS,
    MAX_RECORD,
    action_auth_valid,
    content_digest,
    decode_lineage,
    decode_ref,
    init_b13_tables,
    lineage_valid,
    load_b13_rows,
    next_rev,
    open_b13_tx,
    owner_ref,
    seal_record,
    verify_frame,
    window_active,
)
from data_handling_r36.handling_store import DataHandlingDecision, handling_decision_valid
from evidence_trust_r36.model import Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


CONTEXT_OWNER = 'BP01 Context Authority'
BP01_EXEC_OWNER = 'BP01 Execution Authority'
CONTEXT_FORMAT = 'r36-bp01-context-history-store-v1'

CUT_ISSUE_PURPOSE = 'context-history-cut-issue'
CONTEXT_ISSUE_PURPOSE = 'context-revision-issue'
PARENT_BIND_PURPOSE = 'context-parent-joint-bind'
CONTEXT_READ_PURPOSE = 'context-current-read'
CONTEXT_RECOVER_PURPOSE = 'context-history-read'

READ_TARGET_KINDS = frozenset(('history_cut', 'context_revision', 'parent_joint_binding'))


def _ref_key(item: Ref) -> tuple:
    return (item.owner, item.identity, item.revision, item.digest)


def _canonical_ref_tuple(refs) -> bool:
    if type(refs) is not tuple or len(refs) == 0:
        return False
    if not all(_ref(item) for item in refs):
        return False
    keys = [_ref_key(item) for item in refs]
    return len(set(keys)) == len(keys) and keys == sorted(keys)


@dataclass(frozen=True)
class IssueHistoryCutCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    work_order_identity: str
    cut_identity: str
    source_refs: tuple
    watermark_sequence: int
    valid_from: int
    expires_at: int
    request: str
    issued_at: int


@dataclass(frozen=True)
class IssueContextRevisionCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    work_order_identity: str
    context_identity: str
    content_ref: Ref
    handling_ref: Ref
    purpose: str
    history_cut_ref: Optional[Ref]
    expected_previous: Optional[Ref]
    request: str
    issued_at: int


@dataclass(frozen=True)
class BindParentJointSourceCommand:
    reference: Ref
    scope: Ref
    authority: Ref
    lineage: DataLineage
    work_order_identity: str
    binding_identity: str
    parent_run_ref: Ref
    child_run_ref: Ref
    parent_context_ref: Ref
    history_cut_ref: Ref
    workspace_assignment_ref: Ref
    request: str
    issued_at: int


@dataclass(frozen=True)
class HistoryCut:
    reference: Ref
    cut_identity: str
    work_order_identity: str
    lineage: DataLineage
    source_refs: tuple
    watermark_sequence: int
    valid_from: int
    expires_at: int
    source_command_ref: Ref


@dataclass(frozen=True)
class ContextRevision:
    reference: Ref
    context_identity: str
    work_order_identity: str
    lineage: DataLineage
    content_ref: Ref
    handling_ref: Ref
    purpose: str
    history_cut_ref: Optional[Ref]
    previous_ref: Optional[Ref]
    source_command_ref: Ref


@dataclass(frozen=True)
class ParentJointBinding:
    reference: Ref
    binding_identity: str
    work_order_identity: str
    lineage: DataLineage
    parent_run_ref: Ref
    child_run_ref: Ref
    parent_context_ref: Ref
    history_cut_ref: Ref
    workspace_assignment_ref: Ref
    source_command_ref: Ref


@dataclass(frozen=True)
class ContextReceipt:
    reference: Ref
    kind: str
    command: object
    authorization: Ref
    target_kind: str
    entity: object
    publication: bytes
    historical: bool
    execution_mutated: bool = field(default=False, init=False)
    resource_mutated: bool = field(default=False, init=False)
    workspace_merged: bool = field(default=False, init=False)
    read_policy_issued: bool = field(default=False, init=False)
    billing_settled: bool = field(default=False, init=False)


def history_cut_valid(record) -> bool:
    return (
        type(record) is HistoryCut
        and owner_ref(record.reference, CONTEXT_OWNER)
        and record.reference.revision == '1'
        and _token(record.cut_identity)
        and record.reference.identity == record.cut_identity
        and _token(record.work_order_identity)
        and lineage_valid(record.lineage)
        and _canonical_ref_tuple(record.source_refs)
        and type(record.watermark_sequence) is int and record.watermark_sequence >= 1
        and _window(record.valid_from, record.expires_at)
        and owner_ref(record.source_command_ref, CONTEXT_OWNER)
        and record.reference.digest == content_digest(record, CONTEXT_FORMAT)
    )


def context_revision_valid(record) -> bool:
    rev_ok = (
        (record.reference.revision == '1' and record.previous_ref is None)
        or (
            record.reference.revision != '1'
            and owner_ref(record.previous_ref, CONTEXT_OWNER)
            and record.previous_ref.identity == record.context_identity
        )
    ) if type(record) is ContextRevision and owner_ref(record.reference, CONTEXT_OWNER) else False
    return (
        type(record) is ContextRevision
        and owner_ref(record.reference, CONTEXT_OWNER)
        and _token(record.context_identity)
        and record.reference.identity == record.context_identity
        and _token(record.work_order_identity)
        and lineage_valid(record.lineage)
        and _ref(record.content_ref)
        and owner_ref(record.handling_ref, HANDLING_OWNER)
        and _token(record.purpose)
        and (record.history_cut_ref is None or owner_ref(record.history_cut_ref, CONTEXT_OWNER))
        and rev_ok
        and owner_ref(record.source_command_ref, CONTEXT_OWNER)
        and record.reference.digest == content_digest(record, CONTEXT_FORMAT)
    )


def parent_joint_binding_valid(record) -> bool:
    return (
        type(record) is ParentJointBinding
        and owner_ref(record.reference, CONTEXT_OWNER)
        and record.reference.revision == '1'
        and _token(record.binding_identity)
        and record.reference.identity == record.binding_identity
        and _token(record.work_order_identity)
        and lineage_valid(record.lineage)
        and owner_ref(record.parent_run_ref, BP01_EXEC_OWNER)
        and owner_ref(record.child_run_ref, BP01_EXEC_OWNER)
        and record.parent_run_ref.identity != record.child_run_ref.identity
        and owner_ref(record.parent_context_ref, CONTEXT_OWNER)
        and owner_ref(record.history_cut_ref, CONTEXT_OWNER)
        and _ref(record.workspace_assignment_ref)
        and owner_ref(record.source_command_ref, CONTEXT_OWNER)
        and record.reference.digest == content_digest(record, CONTEXT_FORMAT)
    )


def _context_command_valid(command) -> bool:
    if type(command) not in (
        IssueHistoryCutCommand,
        IssueContextRevisionCommand,
        BindParentJointSourceCommand,
    ):
        return False
    common = (
        owner_ref(command.reference, CONTEXT_OWNER)
        and command.reference.revision == '1'
        and _ref(command.scope)
        and owner_ref(command.authority, CONTEXT_OWNER)
        and lineage_valid(command.lineage)
        and _token(command.work_order_identity)
        and _token(command.request)
        and _tick(command.issued_at)
    )
    if not common:
        return False
    if type(command) is IssueHistoryCutCommand:
        ok = (
            _token(command.cut_identity)
            and command.reference.identity != command.cut_identity
            and _canonical_ref_tuple(command.source_refs)
            and type(command.watermark_sequence) is int and command.watermark_sequence >= 1
            and window_active(command.valid_from, command.expires_at, command.issued_at)
        )
    elif type(command) is IssueContextRevisionCommand:
        ok = (
            _token(command.context_identity)
            and command.reference.identity != command.context_identity
            and _ref(command.content_ref)
            and owner_ref(command.handling_ref, HANDLING_OWNER)
            and _token(command.purpose)
            and (command.history_cut_ref is None or owner_ref(command.history_cut_ref, CONTEXT_OWNER))
            and (
                command.expected_previous is None
                or (
                    owner_ref(command.expected_previous, CONTEXT_OWNER)
                    and command.expected_previous.identity == command.context_identity
                )
            )
        )
    else:
        ok = (
            _token(command.binding_identity)
            and command.reference.identity != command.binding_identity
            and owner_ref(command.parent_run_ref, BP01_EXEC_OWNER)
            and owner_ref(command.child_run_ref, BP01_EXEC_OWNER)
            and command.parent_run_ref.identity != command.child_run_ref.identity
            and owner_ref(command.parent_context_ref, CONTEXT_OWNER)
            and owner_ref(command.history_cut_ref, CONTEXT_OWNER)
            and _ref(command.workspace_assignment_ref)
        )
    return ok and command.reference.digest == content_digest(command, CONTEXT_FORMAT)


def _encode_context_event(command, authorization: Ref) -> bytes:
    return canonical_json({
        'format': CONTEXT_FORMAT,
        'kind': type(command).__name__,
        'command': asdict(command),
        'authorization': asdict(authorization),
    })


def _decode_context_event(raw: bytes):
    doc = json.loads(raw.decode('ascii'))
    _require(type(doc) is dict and set(doc.keys()) == {'format', 'kind', 'command', 'authorization'},
             'context-record-content')
    _require(doc['format'] == CONTEXT_FORMAT, 'context-record-content')
    kind = doc['kind']
    cmd = dict(doc['command'])
    cmd['reference'] = decode_ref(cmd['reference'])
    cmd['scope'] = decode_ref(cmd['scope'])
    cmd['authority'] = decode_ref(cmd['authority'])
    cmd['lineage'] = decode_lineage(cmd['lineage'])
    if kind == 'IssueHistoryCutCommand':
        cmd['source_refs'] = tuple(decode_ref(item) for item in cmd['source_refs'])
        command = IssueHistoryCutCommand(**cmd)
    elif kind == 'IssueContextRevisionCommand':
        cmd['content_ref'] = decode_ref(cmd['content_ref'])
        cmd['handling_ref'] = decode_ref(cmd['handling_ref'])
        cmd['history_cut_ref'] = None if cmd['history_cut_ref'] is None else decode_ref(cmd['history_cut_ref'])
        cmd['expected_previous'] = None if cmd['expected_previous'] is None else decode_ref(cmd['expected_previous'])
        command = IssueContextRevisionCommand(**cmd)
    elif kind == 'BindParentJointSourceCommand':
        cmd['parent_run_ref'] = decode_ref(cmd['parent_run_ref'])
        cmd['child_run_ref'] = decode_ref(cmd['child_run_ref'])
        cmd['parent_context_ref'] = decode_ref(cmd['parent_context_ref'])
        cmd['history_cut_ref'] = decode_ref(cmd['history_cut_ref'])
        cmd['workspace_assignment_ref'] = decode_ref(cmd['workspace_assignment_ref'])
        command = BindParentJointSourceCommand(**cmd)
    else:
        raise ValueError('context-record-kind')
    return command, decode_ref(doc['authorization'])


class ContextHistoryStore:
    """Authoritative local SQLite store for BP01 Context Authority (B05)."""

    def __init__(self, path, *, scope: Ref, authority: Ref, lineage: DataLineage, create: bool = False):
        _require(_ref(scope) and owner_ref(authority, CONTEXT_OWNER) and lineage_valid(lineage), 'context-store-init')
        self._uri = Path(path).resolve().as_uri()
        self._scope = scope
        self._authority = authority
        self._lineage = lineage
        self._binding = sha256_digest(canonical_json({
            'format': CONTEXT_FORMAT,
            'scope': asdict(scope),
            'authority': asdict(authority),
            'lineage': asdict(lineage),
        }))
        if create:
            with open_b13_tx(self._uri, write=True, create=True, prefix='context') as db:
                init_b13_tables(db, self._binding, prefix='context')
        else:
            with open_b13_tx(self._uri, prefix='context') as db:
                self._history(db)

    def _check_scope(self, command):
        _require(
            _context_command_valid(command)
            and command.scope == self._scope
            and command.authority == self._authority
            and command.lineage == self._lineage,
            'context-command-scope',
        )

    @staticmethod
    def _apply_step(
        command,
        authorization: Ref,
        raw: bytes,
        cuts: dict,
        contexts: dict,
        bindings: dict,
        claimed_identities: set,
        last_issued_at,
    ):
        _require(last_issued_at is None or last_issued_at <= command.issued_at, 'context-time-regression')
        _require(command.reference.identity not in claimed_identities, 'context-identity-claimed')
        if type(command) is IssueHistoryCutCommand:
            _require(
                command.cut_identity not in cuts and command.cut_identity not in claimed_identities,
                'context-identity-claimed',
            )
            entity = seal_record(HistoryCut(
                reference=Ref(CONTEXT_OWNER, command.cut_identity, '1', 'sha256:' + ('0' * 64)),
                cut_identity=command.cut_identity,
                work_order_identity=command.work_order_identity,
                lineage=command.lineage,
                source_refs=command.source_refs,
                watermark_sequence=command.watermark_sequence,
                valid_from=command.valid_from,
                expires_at=command.expires_at,
                source_command_ref=command.reference,
            ), CONTEXT_FORMAT)
            cuts[entity.cut_identity] = entity
            claimed_identities.update((command.reference.identity, entity.cut_identity))
            target_kind = 'history_cut'
            kind = 'history-cut-issued'
        elif type(command) is IssueContextRevisionCommand:
            if command.history_cut_ref is not None:
                cut = cuts.get(command.history_cut_ref.identity)
                _require(
                    cut is not None
                    and cut.reference == command.history_cut_ref
                    and cut.work_order_identity == command.work_order_identity,
                    'context-cut-not-found-or-cross-work-order',
                )
                _require(window_active(cut.valid_from, cut.expires_at, command.issued_at), 'context-cut-window-inactive')
            existing = contexts.get(command.context_identity)
            if command.expected_previous is None:
                _require(
                    existing is None and command.context_identity not in claimed_identities,
                    'context-identity-claimed',
                )
                rev_num = 1
                claimed_identities.add(command.context_identity)
            else:
                _require(existing is not None, 'context-unknown-revision')
                _require(existing.work_order_identity == command.work_order_identity, 'context-cross-work-order')
                _require(existing.reference == command.expected_previous, 'context-stale-head')
                rev_num = next_rev(existing.reference)
            entity = seal_record(ContextRevision(
                reference=Ref(CONTEXT_OWNER, command.context_identity, str(rev_num), 'sha256:' + ('0' * 64)),
                context_identity=command.context_identity,
                work_order_identity=command.work_order_identity,
                lineage=command.lineage,
                content_ref=command.content_ref,
                handling_ref=command.handling_ref,
                purpose=command.purpose,
                history_cut_ref=command.history_cut_ref,
                previous_ref=command.expected_previous,
                source_command_ref=command.reference,
            ), CONTEXT_FORMAT)
            contexts[entity.context_identity] = entity
            claimed_identities.add(command.reference.identity)
            target_kind = 'context_revision'
            kind = 'context-revision-issued'
        else:
            _require(
                command.binding_identity not in bindings and command.binding_identity not in claimed_identities,
                'context-identity-claimed',
            )
            parent_ctx = contexts.get(command.parent_context_ref.identity)
            _require(
                parent_ctx is not None
                and parent_ctx.reference == command.parent_context_ref
                and parent_ctx.work_order_identity == command.work_order_identity,
                'context-parent-context-invalid',
            )
            cut = cuts.get(command.history_cut_ref.identity)
            _require(
                cut is not None
                and cut.reference == command.history_cut_ref
                and cut.work_order_identity == command.work_order_identity,
                'context-parent-cut-invalid',
            )
            _require(window_active(cut.valid_from, cut.expires_at, command.issued_at), 'context-cut-window-inactive')
            entity = seal_record(ParentJointBinding(
                reference=Ref(CONTEXT_OWNER, command.binding_identity, '1', 'sha256:' + ('0' * 64)),
                binding_identity=command.binding_identity,
                work_order_identity=command.work_order_identity,
                lineage=command.lineage,
                parent_run_ref=command.parent_run_ref,
                child_run_ref=command.child_run_ref,
                parent_context_ref=command.parent_context_ref,
                history_cut_ref=command.history_cut_ref,
                workspace_assignment_ref=command.workspace_assignment_ref,
                source_command_ref=command.reference,
            ), CONTEXT_FORMAT)
            bindings[entity.binding_identity] = entity
            claimed_identities.update((command.reference.identity, entity.binding_identity))
            target_kind = 'parent_joint_binding'
            kind = 'parent-joint-source-bound'

        event_id = 'event-' + command.reference.identity
        _require(_token(event_id) and event_id not in claimed_identities, 'context-identity-claimed')
        claimed_identities.add(event_id)
        event_ref = Ref(CONTEXT_OWNER, event_id, '1', sha256_digest(raw))
        publication = canonical_json({
            'format': CONTEXT_FORMAT,
            'kind': kind,
            'event': asdict(event_ref),
            'target_kind': target_kind,
            'entity': asdict(entity.reference),
            'work_order_identity': command.work_order_identity,
            'execution_mutated': False,
            'resource_mutated': False,
            'workspace_merged': False,
            'read_policy_issued': False,
            'billing_settled': False,
        })
        return ContextReceipt(event_ref, kind, command, authorization, target_kind, entity, publication, False)

    @staticmethod
    def _external_input_refs(command, authorization: Ref):
        in_refs = [command.scope, command.authority, authorization]
        if type(command) is IssueHistoryCutCommand:
            in_refs.extend(command.source_refs)
        elif type(command) is IssueContextRevisionCommand:
            in_refs.extend((command.content_ref, command.handling_ref))
        else:
            in_refs.extend((command.parent_run_ref, command.child_run_ref, command.workspace_assignment_ref))
        return in_refs

    def _history(self, db):
        binding_row, events, outbox = load_b13_rows(db, self._binding, prefix='context')
        cuts, contexts, bindings, receipts, claimed_identities = {}, {}, {}, {}, set()
        history_inputs, history_refs = set(), []
        head, last_issued_at = None, None
        for ordinal, ((sequence, request, raw), (msg_seq, message)) in enumerate(zip(events, outbox), 1):
            try:
                command, authorization = _decode_context_event(raw)
            except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('context-record-content') from error
            self._check_scope(command)
            _require(
                owner_ref(authorization, BP03_AUTH_OWNER)
                and raw == _encode_context_event(command, authorization)
                and sequence == msg_seq == ordinal
                and request == command.request
                and request not in receipts,
                'context-record-integrity',
            )
            head = self._apply_step(
                command, authorization, raw, cuts, contexts, bindings, claimed_identities, last_issued_at,
            )
            _require(message == head.publication, 'context-publication-integrity')
            receipts[request] = head
            last_issued_at = command.issued_at
            in_refs = self._external_input_refs(command, authorization)
            history_inputs.update(r.identity for r in in_refs if r.owner == CONTEXT_OWNER)
            history_refs.extend((*_references(command), authorization, head.reference, head.entity.reference))
        _require(
            not claimed_identities.intersection(history_inputs) and _consistent_versions(history_refs),
            'context-history-version-conflict',
        )
        _require(binding_row[1:] == (len(events), head.reference.digest if head else None), 'context-store-head')
        return head, cuts, contexts, bindings, receipts, claimed_identities, history_inputs, history_refs, last_issued_at

    def _commit(self, *, selected, observed, authorization, auth_frame, purpose: str, lineage_ref: Ref, now: int, verify,
                extra_frames=(), extra_records=()):
        self._check_scope(selected)
        self._check_scope(observed)
        command = observed
        _require(
            selected == observed and _tick(now) and command.issued_at == now
            and lineage_ref == self._lineage.principal,
            'context-command-selection',
        )
        _require(
            action_auth_valid(authorization, CONTEXT_FORMAT)
            and authorization.command == command.reference
            and authorization.lineage == self._lineage
            and authorization.observed_at <= now < authorization.expires_at,
            'context-authorization',
        )
        verify_frame(
            auth_frame, authorization.reference, 'context-authority-authorization', authorization.issuer,
            policy=command.authority, subject=command.scope, execution=command.reference,
            reader=command.authority, lineage=lineage_ref, now=now, purpose=purpose,
            verify=verify, reason='context-authorization-proof',
        )
        frames = (auth_frame, *extra_frames)
        with open_b13_tx(self._uri, write=True, prefix='context') as db:
            (
                _, cuts, contexts, bindings, receipts,
                claimed_identities, history_inputs, history_refs, last_issued_at,
            ) = self._history(db)
            if command.request in receipts:
                existing = receipts[command.request]
                _require(
                    existing.command == command and existing.authorization == authorization.reference,
                    'context-request-conflict',
                )
                problem = _frame_consistency_problem(
                    frames, (*history_refs, command, authorization, lineage_ref, *extra_records),
                    now=now, prefix='context',
                )
                _require(problem is None, problem)
                return replace(existing, historical=True)
            _require(len(receipts) < MAX_EVENTS, 'context-history-count')
            raw = _encode_context_event(command, authorization.reference)
            _require(len(raw) <= MAX_RECORD, 'context-record-size')
            receipt = self._apply_step(
                command, authorization.reference, raw, cuts, contexts, bindings, claimed_identities, last_issued_at,
            )
            outputs = {command.reference.identity, receipt.reference.identity}
            if type(command) is IssueHistoryCutCommand:
                outputs.add(command.cut_identity)
            elif type(command) is IssueContextRevisionCommand and command.expected_previous is None:
                outputs.add(command.context_identity)
            elif type(command) is BindParentJointSourceCommand:
                outputs.add(command.binding_identity)
            existing_refs = tuple(_references((
                command.scope, command.authority, command.lineage, authorization.reference, authorization.issuer,
                lineage_ref, _access_records(frames), *extra_records,
            )))
            new_inputs = {r.identity for r in existing_refs if r.owner == CONTEXT_OWNER}
            for ext_ref in self._external_input_refs(command, authorization.reference):
                if ext_ref.owner == CONTEXT_OWNER:
                    new_inputs.add(ext_ref.identity)
            _require(
                not outputs.intersection(new_inputs) and not claimed_identities.intersection(history_inputs | new_inputs),
                'context-output-identity-conflict',
            )
            problem = _frame_consistency_problem(
                frames, (*history_refs, *existing_refs, command, receipt.reference, receipt.entity.reference),
                now=now, prefix='context',
            )
            _require(problem is None, problem)
            seq = len(receipts) + 1
            db.execute('INSERT INTO main.events VALUES (?, ?, ?)', (seq, command.request, raw))
            db.execute('UPDATE main.binding SET event_count = ?, head = ?', (seq, receipt.reference.digest))
            db.execute('INSERT INTO main.outbox VALUES (?, ?)', (seq, receipt.publication))
            stored, _, _, _, written, _, _, _, _ = self._history(db)
            _require(stored == receipt and len(written) == seq, 'context-commit-integrity')
            return receipt

    def issue_history_cut(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is IssueHistoryCutCommand and type(selected) is IssueHistoryCutCommand,
                 'context-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=CUT_ISSUE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def issue_context_revision(
        self,
        *,
        selected,
        observed,
        handling: DataHandlingDecision,
        handling_authority: Ref,
        handling_frame,
        authorization,
        auth_frame,
        lineage_ref: Ref,
        now: int,
        verify,
    ):
        _require(type(observed) is IssueContextRevisionCommand and type(selected) is IssueContextRevisionCommand,
                 'context-command-selection')
        _require(
            handling_decision_valid(handling)
            and owner_ref(handling_authority, HANDLING_OWNER)
            and handling.reference == observed.handling_ref
            and handling.subject_ref == observed.content_ref
            and handling.lineage == self._lineage,
            'context-handling-input',
        )
        verify_frame(
            handling_frame, handling.reference, 'data-handling-decision-current', handling_authority,
            policy=self._authority, subject=self._scope, execution=observed.reference,
            reader=self._authority, lineage=lineage_ref, now=now, purpose=CONTEXT_ISSUE_PURPOSE,
            verify=verify, reason='context-handling-proof',
        )
        _require(
            handling.outcome == 'permitted'
            and not handling.revoked
            and observed.purpose in handling.allowed_purposes
            and window_active(handling.valid_from, handling.expires_at, now),
            'context-guard-handling-blocks-issue',
        )
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=CONTEXT_ISSUE_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
            extra_frames=(handling_frame,), extra_records=(handling,),
        )

    def bind_parent_joint_source(self, *, selected, observed, authorization, auth_frame, lineage_ref, now, verify):
        _require(type(observed) is BindParentJointSourceCommand and type(selected) is BindParentJointSourceCommand,
                 'context-command-selection')
        return self._commit(
            selected=selected, observed=observed, authorization=authorization, auth_frame=auth_frame,
            purpose=PARENT_BIND_PURPOSE, lineage_ref=lineage_ref, now=now, verify=verify,
        )

    def read_current(self, *, target_kind: str, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify):
        _require(
            type(target_kind) is str and target_kind in READ_TARGET_KINDS
            and owner_ref(expected, CONTEXT_OWNER) and _ref(reader)
            and lineage_ref == self._lineage.principal and _tick(now),
            'context-read-selection',
        )
        verify_frame(
            frame, expected, 'context-current-' + target_kind, self._authority,
            policy=self._authority, subject=self._scope, execution=expected,
            reader=reader, lineage=lineage_ref, now=now, purpose=CONTEXT_READ_PURPOSE,
            verify=verify, reason='context-read-proof',
        )
        with open_b13_tx(self._uri, prefix='context') as db:
            _, cuts, contexts, bindings, _, _, _, history_refs, _ = self._history(db)
            table = {'history_cut': cuts, 'context_revision': contexts, 'parent_joint_binding': bindings}[target_kind]
            current = table.get(expected.identity)
            _require(current is not None and current.reference == expected, 'context-read-current')
            if target_kind == 'history_cut':
                _require(window_active(current.valid_from, current.expires_at, now), 'context-cut-window-inactive')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='context-read')
            _require(problem is None, problem)
            return current

    def recover(self, *, command, expected: Ref, frame, reader: Ref, lineage_ref: Ref, now: int, verify) -> ContextReceipt:
        self._check_scope(command)
        _require(
            owner_ref(expected, CONTEXT_OWNER) and expected.identity == 'event-' + command.reference.identity
            and _ref(reader) and lineage_ref == self._lineage.principal and _tick(now) and now >= command.issued_at,
            'context-recovery-selection',
        )
        verify_frame(
            frame, expected, 'context-history-receipt', self._authority,
            policy=self._authority, subject=self._scope, execution=command.reference,
            reader=reader, lineage=lineage_ref, now=now, purpose=CONTEXT_RECOVER_PURPOSE,
            verify=verify, reason='context-recovery-proof',
        )
        with open_b13_tx(self._uri, prefix='context') as db:
            _, _, _, _, receipts, _, _, history_refs, _ = self._history(db)
            receipt = receipts.get(command.request)
            _require(receipt is not None and receipt.command == command and receipt.reference == expected,
                     'context-recovery-selection')
            problem = _frame_consistency_problem((frame,), history_refs, now=now, prefix='context-recovery')
            _require(problem is None, problem)
            return replace(receipt, historical=True)
