"""Local application of one committed Workspace completion per owner."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import re
import sqlite3

from . import merge_admissions as merge
from .completion_delivery import CompletionInboxReader, completion_message
from .context_merge_store import ContextMergeStore, _sqlite_transaction
from .context_source_store import _reference as _decode_ref
from .handling_coverage import _digest, _encode


OWNERS = {
    merge.EXECUTION: ('WorkspaceWorkObligation', merge.WORK, 'work', 'read Workspace work completion'),
    merge.RESOURCE: ('WorkspaceLeaseUseObligation', merge.USE, 'lease_use', 'read Workspace Lease-use completion'),
}


@dataclass(frozen=True)
class SettlementSelection:
    context_read: merge.HistoryRequest
    admission: merge.Source
    obligation: merge.Source
    authorization: merge.Ref


@dataclass(frozen=True)
class OutstandingObligation:
    source: merge.Source
    admission: merge.Source


@dataclass(frozen=True)
class SettlementAuthorization:
    selection: SettlementSelection
    state: str


@dataclass(frozen=True)
class SettlementHistoryRequest:
    selection: SettlementSelection
    reader: merge.Ref
    purpose: str
    handling: merge.Ref
    authorization: merge.Ref


@dataclass(frozen=True)
class SettlementHistoryAdmission:
    request: SettlementHistoryRequest
    state: str


@dataclass(frozen=True)
class SettlementReceipt:
    owner: str
    completion: merge.Source
    original_admission: merge.Source
    predecessor: merge.Source
    authorization: merge.Ref
    context_handling: merge.Ref
    context_authorization: merge.Ref
    source_watermark: str
    digest: str
    inbox_attempt: str | None = None


def _owner(selection):
    if (type(selection) is not SettlementSelection or type(selection.obligation) is not merge.Source
            or not merge._ref(selection.obligation.subject) or not merge._history_request(selection.context_read)
            or not merge._ref(selection.authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')):
        return None
    owner = selection.obligation.subject.issuer
    if owner not in OWNERS or selection.authorization == selection.context_read.authorization:
        return None
    obligation_kind, admission_kind, _, read_purpose = OWNERS[owner]
    if not (selection.context_read.purpose == read_purpose
            and merge._ref(selection.context_read.reader, owner, 'OperationActorRef')
            and merge._source(selection.admission, owner, admission_kind)
            and merge._source(selection.obligation, owner, obligation_kind)):
        return None
    return owner


def _history_request(request):
    return (
        type(request) is SettlementHistoryRequest and _owner(request.selection) is not None
        and merge._ref(request.reader, request.selection.obligation.subject.issuer, 'OperationActorRef')
        and merge._canonical_text(request.purpose)
        and merge._ref(request.handling, merge.HANDLING, 'DataHandlingDecision')
        and merge._ref(request.authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
        and request.authorization not in (request.selection.authorization, request.selection.context_read.authorization)
    )


class CompletionStore:
    """Pull a committed Context publication and settle one configured obligation."""

    def __init__(self, path, *, context, selection, history, create=False, original=None, delivery=None):
        owner = _owner(selection)
        if (type(context) is not ContextMergeStore or type(create) is not bool or owner is None
                or not _history_request(history) or history.selection != selection
                or (not create and original is not None)
                or (create and context.requires_outbox and delivery is None)):
            raise ValueError('workspace-completion-selection')
        if delivery is not None and (
                type(delivery) is not CompletionInboxReader
                or delivery.message.destination.issuer != owner
                or not delivery.matches_consumer(selection.context_read, selection.admission)
                or (context.requires_outbox and not delivery.matches_outbox(context))):
            raise ValueError('workspace-completion-delivery-route')
        obligation_kind, admission_kind, self._admission_field, _ = OWNERS[owner]
        if create and (type(original) is not OutstandingObligation
                       or not merge._source(original.source, owner, obligation_kind)
                       or not merge._source(original.admission, owner, admission_kind)):
            raise ValueError('workspace-completion-original-obligation')
        self._uri = Path(path).resolve().as_uri()
        self._context = context
        self._owner = owner
        self._selection = selection
        self._history = history
        self._delivery = delivery
        self._predecessor = _encode(asdict(OutstandingObligation(selection.obligation, selection.admission)))
        binding = {
            'format': 'r36-workspace-completion-v1',
            'source': asdict(selection.context_read.source),
            'merge': asdict(selection.context_read.merge),
            'context_reader': asdict(selection.context_read.reader),
            'context_purpose': selection.context_read.purpose,
            'admission': asdict(selection.admission),
            'obligation': asdict(selection.obligation),
            'history_reader': asdict(history.reader),
            'history_purpose': history.purpose,
        }
        if delivery is not None:
            binding.update(
                format='r36-workspace-completion-v2', message=asdict(delivery.message),
                delivery_journal=delivery.journal_binding,
            )
        self._binding = _encode(binding)
        if create:
            with _sqlite_transaction(self._uri, write=True, create=True) as db:
                self._initialize(db, original)

    def _completion(self, authorization, context_handling, context_authorization, inbox_attempt, message):
        selection = self._selection
        watermark = {'route': self._owner, 'completion': asdict(selection.context_read.source), 'sequence': 1}
        if message is not None:
            watermark['message'] = message
        receipt = SettlementReceipt(
            self._owner, selection.context_read.source, selection.admission, selection.obligation,
            authorization, context_handling, context_authorization, _digest(watermark), '', inbox_attempt,
        )
        body = asdict(receipt)
        del body['digest']
        if inbox_attempt is None:
            del body['inbox_attempt']
        receipt = replace(receipt, digest=_digest({'profile': 'r36-workspace-inbox-receipt-v1', 'receipt': body}))
        rows = (
            _encode({**body, 'digest': receipt.digest}),
            _encode(watermark),
            _encode({'owner': self._owner, 'state': 'pending', 'receipt': receipt.digest}),
        )
        return receipt, rows

    def _initialize(self, db, original):
        if db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone():
            raise ValueError('workspace-completion-store-not-empty')
        db.execute('''CREATE TABLE completion_slot (
            singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
            binding BLOB NOT NULL, original BLOB NOT NULL, state TEXT NOT NULL
        )''')
        db.execute('''CREATE TABLE completion_inbox (
            singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
            receipt BLOB NOT NULL, watermark BLOB NOT NULL, publication BLOB NOT NULL
        )''')
        db.execute("INSERT INTO main.completion_slot VALUES (1, ?, ?, 'outstanding')",
                   (self._binding, _encode(asdict(original))))

    def _message_identity(self, raw_binding, *, history):
        if raw_binding == self._binding:
            if self._context.requires_outbox and self._delivery is None:
                raise ValueError('workspace-completion-history-outbox')
            return self._delivery.message.identity if self._delivery is not None else None
        if not history or self._delivery is not None:
            raise ValueError('workspace-completion-store-binding')
        try:
            binding = json.loads(raw_binding)
            message = binding.pop('message')
            uri, identity = binding.pop('delivery_journal')
            destination = _decode_ref(message['destination'])
            selected = self._selection
            entry = self._context._outbox_for(destination)
            if self._context.requires_outbox and entry is None:
                raise ValueError('workspace-completion-history-outbox')
            outbox_identity = self._context._outbox_message_identity(entry) if entry is not None else None
            expected = completion_message(selected.context_read, destination, selected.admission, outbox_entry=entry,
                                          outbox_identity=outbox_identity)
            if (binding.pop('format') != 'r36-workspace-completion-v2'
                    or _encode({**binding, 'format': 'r36-workspace-completion-v1'}) != self._binding
                    or not merge._ref(destination, self._owner, 'WorkspaceCompletionEndpoint')
                    or type(uri) is not str or not uri.startswith('file:')
                    or type(identity) is not str or re.fullmatch(r'[a-f0-9]{64}', identity) is None
                    or _encode(message) != _encode(asdict(expected))):
                raise ValueError('workspace-completion-history-binding')
        except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as error:
            raise ValueError('workspace-completion-history-record') from error
        return expected.identity

    def _state(self, db, *, history=False):
        slot = db.execute('SELECT binding, original, state FROM main.completion_slot WHERE singleton = 1').fetchone()
        inbox = db.execute(
            'SELECT receipt, watermark, publication FROM main.completion_inbox WHERE singleton = 1',
        ).fetchone()
        if slot is None or slot[1] != self._predecessor:
            raise ValueError('workspace-completion-store-integrity')
        message = self._message_identity(slot[0], history=history)
        if slot[2] == 'outstanding' and inbox is None:
            return None
        if slot[2] != 'settled' or inbox is None:
            raise ValueError('workspace-completion-store-integrity')
        try:
            record = json.loads(inbox[0])
            authorization = _decode_ref(record['authorization'])
            handling = _decode_ref(record['context_handling'])
            read_authorization = _decode_ref(record['context_authorization'])
            inbox_attempt = record.get('inbox_attempt')
            if (not merge._ref(authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
                    or not merge._ref(read_authorization, merge.AUTHORIZATION, 'OperationAuthorizationDecision')
                    or authorization == read_authorization
                    or not merge._ref(handling, merge.HANDLING, 'DataHandlingDecision')):
                raise ValueError('workspace-completion-receipt-proofs')
            if ((message is None and inbox_attempt is not None)
                    or (message is not None and (
                        type(inbox_attempt) is not str or re.fullmatch(r'sha256:[a-f0-9]{64}', inbox_attempt) is None))):
                raise ValueError('workspace-completion-receipt-inbox')
            receipt, expected = self._completion(authorization, handling, read_authorization, inbox_attempt, message)
            if inbox != expected:
                raise ValueError('workspace-completion-receipt-integrity')
        except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as error:
            raise ValueError('workspace-completion-receipt-record') from error
        return receipt

    def settle(self, context_admission, authorization, *, inbox_attempt=None):
        """Commit the exact route locally under independent BP03 fixture authorization."""
        selected = self._selection
        if (type(authorization) is not SettlementAuthorization
                or _owner(authorization.selection) is None or authorization.selection != selected
                or type(authorization.state) is not str or authorization.state != 'authorized'):
            return merge.Result('unresolved', 'workspace-completion-authorization')
        if self._context.requires_outbox and self._delivery is None:
            return merge.Result('unresolved', 'workspace-completion-inbox')
        if (self._context.requires_outbox
                and {selected.authorization.identity, selected.context_read.authorization.identity}
                .intersection(self._context._outbox_authorizations())):
            return merge.Result('unresolved', 'workspace-completion-authorization')
        try:
            with _sqlite_transaction(self._uri, write=True) as db:
                previous = self._state(db)
                source = self._context.history(selected.context_read, context_admission)
                if source.state != 'historical':
                    return source
                if getattr(source.historical_receipt.outcome, self._admission_field) != selected.admission:
                    return merge.Result('blocked', 'workspace-completion-admission')
                inbox_digest = None
                if self._delivery is not None:
                    inbox_digest = self._delivery.inbox_digest(inbox_attempt)
                    if inbox_digest is None:
                        return merge.Result('unresolved', 'workspace-completion-inbox')
                if previous is not None:
                    return merge.Result('blocked', 'workspace-completion-already-settled')
                receipt, rows = self._completion(
                    selected.authorization, selected.context_read.handling, selected.context_read.authorization,
                    inbox_digest,
                    self._delivery.message.identity if self._delivery is not None else None,
                )
                db.execute('INSERT INTO main.completion_inbox VALUES (1, ?, ?, ?)', rows)
                db.execute("UPDATE main.completion_slot SET state = 'settled' WHERE singleton = 1")
                if self._state(db) != receipt:
                    raise ValueError('workspace-completion-store-write')
            return merge.Result('settled', 'workspace-completion-applied')
        except (sqlite3.Error, ValueError):
            return merge.Result('unresolved', 'workspace-completion-store-unavailable')

    def history(self, request, admission):
        """Read the local final receipt under its separate current admission."""
        if (not _history_request(request) or request != self._history
                or type(admission) is not SettlementHistoryAdmission or not _history_request(admission.request)
                or admission.request != request or type(admission.state) is not str or admission.state != 'allowed'):
            return None
        try:
            with _sqlite_transaction(self._uri) as db:
                receipt = self._state(db, history=True)
                if receipt is not None and request.authorization not in (
                        receipt.authorization, receipt.context_authorization):
                    return receipt
        except (sqlite3.Error, ValueError):
            return None
        return None
