"""Local application of one committed Workspace completion per owner."""

from dataclasses import asdict, dataclass
from pathlib import Path
import sqlite3

from . import merge_admissions as merge
from .context_merge_store import ContextMergeStore, _sqlite_transaction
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
    source_watermark: str
    digest: str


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

    def __init__(self, path, *, context, selection, history, create=False, original=None):
        owner = _owner(selection)
        if (type(context) is not ContextMergeStore or type(create) is not bool or owner is None
                or not _history_request(history) or history.selection != selection
                or (not create and original is not None)):
            raise ValueError('workspace-completion-selection')
        obligation_kind, admission_kind, self._admission_field, _ = OWNERS[owner]
        if create and (type(original) is not OutstandingObligation
                       or not merge._source(original.source, owner, obligation_kind)
                       or not merge._source(original.admission, owner, admission_kind)):
            raise ValueError('workspace-completion-original-obligation')
        self._uri = Path(path).resolve().as_uri()
        self._context = context
        self._selection = selection
        self._history = history
        self._predecessor = _encode(asdict(OutstandingObligation(selection.obligation, selection.admission)))
        self._binding = _encode({
            'format': 'r36-workspace-completion-v1',
            'selection': asdict(selection),
            'history_reader': asdict(history.reader),
            'history_purpose': history.purpose,
        })
        watermark = {'route': owner, 'completion': asdict(selection.context_read.source), 'sequence': 1}
        receipt_body = {
            'profile': 'r36-workspace-inbox-receipt-v1',
            'owner': owner,
            'completion': asdict(selection.context_read.source),
            'admission': asdict(selection.admission),
            'predecessor': asdict(selection.obligation),
            'authorization': asdict(selection.authorization),
            'watermark': _digest(watermark),
        }
        self._receipt = SettlementReceipt(
            owner, selection.context_read.source, selection.admission, selection.obligation,
            selection.authorization, receipt_body['watermark'], _digest(receipt_body),
        )
        self._commit = (
            _encode(asdict(self._receipt)),
            _encode(watermark),
            _encode({'owner': owner, 'state': 'pending', 'receipt': self._receipt.digest}),
        )
        if create:
            with _sqlite_transaction(self._uri, write=True, create=True) as db:
                self._initialize(db, original)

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

    def _state(self, db):
        slot = db.execute('SELECT binding, original, state FROM main.completion_slot WHERE singleton = 1').fetchone()
        inbox = db.execute(
            'SELECT receipt, watermark, publication FROM main.completion_inbox WHERE singleton = 1',
        ).fetchone()
        if slot == (self._binding, self._predecessor, 'outstanding') and inbox is None:
            return 'outstanding'
        if slot == (self._binding, self._predecessor, 'settled') and inbox == self._commit:
            return 'settled'
        raise ValueError('workspace-completion-store-integrity')

    def settle(self, context_admission, authorization):
        """Commit the exact route locally under independent BP03 fixture authorization."""
        selected = self._selection
        if (type(authorization) is not SettlementAuthorization
                or _owner(authorization.selection) is None or authorization.selection != selected
                or type(authorization.state) is not str or authorization.state != 'authorized'):
            return merge.Result('unresolved', 'workspace-completion-authorization')
        try:
            with _sqlite_transaction(self._uri, write=True) as db:
                status = self._state(db)
                source = self._context.history(selected.context_read, context_admission)
                if source.state != 'historical':
                    return source
                if getattr(source.historical_receipt.outcome, self._admission_field) != selected.admission:
                    return merge.Result('blocked', 'workspace-completion-admission')
                if status == 'settled':
                    return merge.Result('blocked', 'workspace-completion-already-settled')
                db.execute('INSERT INTO main.completion_inbox VALUES (1, ?, ?, ?)', self._commit)
                db.execute("UPDATE main.completion_slot SET state = 'settled' WHERE singleton = 1")
                if self._state(db) != 'settled':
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
                return self._receipt if self._state(db) == 'settled' else None
        except (sqlite3.Error, ValueError):
            return None
