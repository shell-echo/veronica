"""Owner-local history for one Workspace content safety decision key."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import sqlite3

from . import handling_coverage as handling
from . import merge_admissions as merge
from . import safety_source_access
from approval_use_r36.allocation import Identity


OWNER, KIND = handling.PREDICATE_SOURCES['content-safety']
FORMAT = 'workspace-content-safety-sqlite-v1'
TABLES = frozenset(('binding', 'events'))
MAX_EVENTS = 128
MAX_EVENT_BYTES = 131_072


@dataclass(frozen=True)
class Receipt:
    source: merge.Source
    historical: bool


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _tick(value):
    return type(value) is int and 0 <= value < 2**63


def _hash(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _decode_ref(value):
    return merge.Ref(value['kind'], value['issuer'], Identity(**value['identity']), value['revision'], value['digest'])


class ContentSafetyStore:
    """Commit previously selected content safety decisions for one exact command."""

    def __init__(self, connection, *, scope, identity, create=False):
        _require(type(connection) is sqlite3.Connection and type(create) is bool, 'content-safety-connection')
        _require(merge._request(scope) and merge._canonical_identity(identity, KIND)
                 and identity.namespace_owner == OWNER, 'content-safety-store-scope')
        self._db = connection
        self._scope = scope
        self._identity = identity
        self._binding = handling._encode(dict(format=FORMAT, scope=asdict(scope), identity=asdict(identity)))
        self._cut_identity = Identity('SourceCut', OWNER, _hash(self._binding))
        with self._transaction(write=create):
            if create:
                self._initialize()
            self._state()

    @contextmanager
    def _transaction(self, *, write):
        db = self._db
        _require(db.isolation_level is None and not db.in_transaction, 'content-safety-transaction')
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'content-safety-isolation')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            if write:
                mode, = db.execute('PRAGMA main.journal_mode').fetchone()
                filename = next(r[2] for r in db.execute('PRAGMA database_list') if r[1] == 'main')
                _require(mode in ('delete', 'truncate', 'persist', 'wal') or (mode == 'memory' and not filename),
                         'content-safety-journal-mode')
                _require(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'content-safety-synchronous')
            yield
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                try:
                    db.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
            raise

    def _initialize(self):
        db = self._db
        _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(), 'content-safety-store-not-empty')
        db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
        db.execute('''CREATE TABLE main.events (
            sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE,
            checkpoint TEXT NOT NULL UNIQUE, content BLOB NOT NULL
        )''')
        db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (self._binding,))

    def _event(self, request_id, request, value, predecessor):
        _require(merge._canonical_text(request_id) and (predecessor is None or merge._ref(predecessor, OWNER, KIND)),
                 'content-safety-command')
        _require(handling._request(request, self._scope) and type(value) is handling.ContentSafetyObservation,
                 'content-safety-command-shape')
        selected = request.predicates[-1]
        _require(selected.source is not None and selected.source.subject.identity == self._identity
                 and handling._at_action(value.action, value.action) and value.action.merge.request == self._scope
                 and handling._observes_predicate(value, selected, value.action, request), 'content-safety-command-value')
        payload = handling.content_safety_payload(request, value).decode('utf-8')
        raw = handling._encode(dict(request=request_id, reference=asdict(selected.source.subject), payload=payload,
                                    previous=None if predecessor is None else asdict(predecessor)))
        _require(len(raw) <= MAX_EVENT_BYTES, 'content-safety-event-size')
        return raw

    def _decode_event(self, raw):
        try:
            event = json.loads(raw)
            reference = _decode_ref(event['reference'])
            previous = None if event['previous'] is None else _decode_ref(event['previous'])
            payload = event['payload'].encode('utf-8')
            body = json.loads(payload)
            issued_at, expires_at = body['issued_at'], body['expires_at']
            normalized = dict(request=event['request'], reference=asdict(reference), payload=event['payload'],
                              previous=None if previous is None else asdict(previous))
            environment = _decode_ref(body['environment'])
            _require(raw == handling._encode(normalized) and payload == handling._encode(body)
                     and merge._ref(reference, OWNER, KIND) and reference.identity == self._identity
                     and reference.digest == _hash(payload)
                     and body['kind'] == KIND and body['issuer'] == OWNER
                     and body['identity'] == asdict(self._identity) and body['revision'] == reference.revision
                     and handling._encode(body['merge_request']) == handling._encode(asdict(self._scope))
                     and merge._ref(environment, kind='EnvironmentRevision') and body['environment'] == asdict(environment)
                     and body['outcome'] in handling.CONTENT_SAFETY_OUTCOMES
                     and _tick(issued_at) and _tick(expires_at) and issued_at < expires_at
                     and (previous is None or merge._ref(previous, OWNER, KIND))
                     and merge._canonical_text(event['request']), 'content-safety-event-integrity')
        except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as error:
            raise ValueError('content-safety-event-content') from error
        return event['request'], reference, previous, issued_at, expires_at, environment

    def _state(self, db=None):
        db = self._db if db is None else db
        _require({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")} == TABLES,
                 'content-safety-store-tables')
        bindings = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
        _require(len(bindings) == 1 and bindings[0][0] == self._binding, 'content-safety-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.events
            WHERE typeof(content) <> 'blob' OR length(content) > ? LIMIT 1''', (MAX_EVENT_BYTES,)).fetchone(),
            'content-safety-event-size')
        rows = db.execute('SELECT sequence, request, checkpoint, content FROM main.events ORDER BY sequence LIMIT ?',
                          (MAX_EVENTS + 1,)).fetchall()
        _require(len(rows) <= MAX_EVENTS, 'content-safety-history-limit')
        events, revisions = {}, set()
        head, last_issued_at = None, 0
        for ordinal, (sequence, request_id, checkpoint, raw) in enumerate(rows, 1):
            request, reference, previous, issued_at, expires_at, environment = self._decode_event(raw)
            _require(sequence == ordinal and request == request_id and request not in events
                     and checkpoint == _hash(raw) and previous == (head.subject if head is not None else None)
                     and reference.revision not in revisions and issued_at >= last_issued_at,
                     'content-safety-history-integrity')
            cut = merge.Ref('SourceCut', OWNER, self._cut_identity, str(ordinal), checkpoint)
            head = merge.Source(reference, cut)
            events[request] = raw, head, issued_at, expires_at, environment
            revisions.add(reference.revision)
            last_issued_at = issued_at
        _require(bindings[0][1:] == (len(rows), None if head is None else head.cut.digest), 'content-safety-head-integrity')
        return head, events, revisions, last_issued_at

    def apply(self, request_id, *, request, selected, observed, predecessor):
        """Commit a new decision or return the original receipt for an identical request."""
        raw = self._event(request_id, request, observed, predecessor)
        _require(raw == self._event(request_id, request, selected, predecessor), 'content-safety-selection')
        with self._transaction(write=True):
            head, events, revisions, last_issued_at = self._state()
            if request_id in events:
                existing, source, *_ = events[request_id]
                _require(existing == raw, 'content-safety-idempotency-conflict')
                return Receipt(source, historical=True)
            reference = observed.selection.source.subject
            _require(predecessor == (head.subject if head is not None else None)
                     and reference.revision not in revisions and observed.issued_at >= last_issued_at,
                     'content-safety-predecessor')
            _require(len(events) < MAX_EVENTS, 'content-safety-history-limit')
            next_sequence = len(events) + 1
            checkpoint = _hash(raw)
            self._db.execute('INSERT INTO main.events VALUES (?, ?, ?, ?)', (next_sequence, request_id, checkpoint, raw))
            self._db.execute('UPDATE main.binding SET event_count = ?, head = ?', (next_sequence, checkpoint))
            stored, _, _, _ = self._state()
            return Receipt(stored, historical=False)

    def read_head_payload(self, query):
        """Resolve one selected Content Safety head for a CT543 authorized read adapter."""
        _require(type(query) is safety_source_access.ReadRequest and handling._at_action(query.action, query.action)
                 and query.action.merge.request == self._scope and _tick(query.observed_at)
                 and merge._ref(query.reader, 'Lineage Authority', 'OperationActorRef') and query.reader == self._scope.actor
                 and merge._ref(query.destination, kind='ProtectedMutationEndpoint') and query.destination == query.action.endpoint
                 and merge._ref(query.environment, kind='EnvironmentRevision')
                 and type(query.operation) is str and query.operation == 'read'
                 and type(query.purpose) is str and query.purpose == 'verify workspace content safety'
                 and type(query.representation) is str and query.representation == 'workspace-source-observation'
                 and type(query.targets) is tuple and len(query.targets) == 1
                 and merge._source(query.targets[0], OWNER, KIND), 'content-safety-read-request')
        try:
            filename = next(r[2] for r in self._db.execute('PRAGMA database_list') if r[1] == 'main')
            if filename:
                uri = Path(filename).resolve().as_uri()
                reader = sqlite3.connect(f'{uri}?mode=ro', uri=True, isolation_level=None)
                try:
                    _require(reader.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'content-safety-isolation')
                    reader.execute('BEGIN')
                    head, events, _, _ = self._state(reader)
                    reader.execute('COMMIT')
                except BaseException:
                    if reader.in_transaction:
                        try:
                            reader.execute('ROLLBACK')
                        except sqlite3.Error:
                            pass
                    raise
                finally:
                    reader.close()
            else:
                with self._transaction(write=False):
                    head, events, _, _ = self._state()
            _require(head is not None and query.targets[0] == head, 'content-safety-head-current')
            _, _, issued_at, expires_at, environment = next(reversed(events.values()))
            _require(query.environment == environment, 'content-safety-head-environment')
            _require(issued_at <= query.observed_at < expires_at, 'content-safety-head-validity')
            return safety_source_access.head_payload(head.cut, (head.subject,))
        except sqlite3.Error as error:
            raise OSError('content-safety-source-unavailable') from error
