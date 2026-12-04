"""Owner-local SQLite fixture for a BP05 environment lifecycle."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
import json
import sqlite3
from typing import Optional

from evidence_trust_r36.model import DIGEST, Ref, _ref

from .declaration import (
    CLAIM_TYPES, ENVIRONMENT_OWNER, Claim, CutDescription, EnvironmentRevision, Gap,
    IdentityClaim, ReferenceClaim, SourceCuts, SourceReference, VersionIdentity,
    _identity, compare_declarations,
)
from .restricted_test import AUTHORIZATION_OWNER, _canonical, _digest, _owned_ref, _valid_tick, _valid_window


FORMAT = 'r36-assessment-environment-lifecycle-fixture-v1'
MAX_EVENTS = 128
MAX_EVENT_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class Scope:
    identity: str
    tenant: str
    principal: str
    lineage: tuple[str, ...]
    purpose: str


@dataclass(frozen=True)
class Head:
    reference: Ref
    disposition: str
    checkpoint: str


@dataclass(frozen=True)
class Change:
    request: str
    action: str
    scope: Scope
    previous: Optional[Head]
    revision: Optional[EnvironmentRevision]
    actor: Ref
    observed_at: int


@dataclass(frozen=True)
class Authorization:
    reference: Ref
    change: str
    actor: Ref
    purpose: str
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class Receipt:
    head: Head
    change: Change
    historical: bool = False


def change_digest(change):
    return _digest({'format': FORMAT, 'change': asdict(change)})


def authorization_digest(authorization):
    content = asdict(authorization)
    del content['reference']['digest']
    return _digest({'format': FORMAT, 'authorization': content})


def revision_scope(revision):
    return Scope(revision.reference.identity, revision.tenant, revision.principal, revision.lineage, revision.purpose)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _checkpoint(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def _valid_scope(scope):
    return (type(scope) is Scope and all(_identity(value) for value in (
        scope.identity, scope.tenant, scope.principal, scope.purpose))
        and type(scope.lineage) is tuple and 0 < len(scope.lineage) <= 16
        and all(_identity(value) for value in scope.lineage))


def _valid_head(head):
    return (type(head) is Head and _owned_ref(head.reference, ENVIRONMENT_OWNER)
            and type(head.disposition) is str and head.disposition in ('current', 'revoked')
            and _checkpoint(head.checkpoint))


def _source_or_gap(value):
    return Gap(**value) if 'reason' in value else SourceReference(**value)


def _decode_claim(record):
    name, value = record['name'], record['value']
    if 'reason' in value:
        return Claim(name, Gap(**value))
    kind = CLAIM_TYPES[name]
    if kind is ReferenceClaim:
        value['references'] = tuple(SourceReference(**item) for item in value['references'])
    else:
        value['sources'] = tuple(SourceReference(**item) for item in value['sources'])
    if kind is IdentityClaim:
        value['identities'] = tuple(VersionIdentity(**item) for item in value['identities'])
    return Claim(name, kind(**value))


def _decode_revision(value):
    value['reference'] = Ref(**value['reference'])
    value['lineage'] = tuple(value['lineage'])
    value['claims'] = tuple(_decode_claim(item) for item in value['claims'])
    entries = []
    for entry in value['source_cuts']:
        cuts = tuple(CutDescription(
            Gap(**cut['encoding']) if type(cut['encoding']) is dict else cut['encoding'],
            _source_or_gap(cut['reference']),
        ) for cut in entry['cuts'])
        entries.append(SourceCuts(SourceReference(**entry['source']), cuts))
    value['source_cuts'] = tuple(entries)
    return EnvironmentRevision(**value)


def _decode(raw):
    document = json.loads(raw)
    change, authorization = document['change'], document['authorization']
    change['scope']['lineage'] = tuple(change['scope']['lineage'])
    change['scope'] = Scope(**change['scope'])
    change['actor'] = Ref(**change['actor'])
    if change['previous'] is not None:
        change['previous']['reference'] = Ref(**change['previous']['reference'])
        change['previous'] = Head(**change['previous'])
    if change['revision'] is not None:
        change['revision'] = _decode_revision(change['revision'])
    authorization['reference'] = Ref(**authorization['reference'])
    authorization['actor'] = Ref(**authorization['actor'])
    return Change(**change), Authorization(**authorization)


def _pending(receipt, authorization, raw):
    return _canonical({
        'format': FORMAT,
        'destination': 'assessment-environment-consumers',
        'source': asdict(receipt.head),
        'actor': asdict(receipt.change.actor),
        'authorization': asdict(authorization.reference),
        'purpose': receipt.change.scope.purpose,
        'request': receipt.change.request,
        'payload_bytes': len(raw),
    })


class EnvironmentStore:
    def __init__(self, db, *, scope, create=False):
        _require(type(db) is sqlite3.Connection and type(create) is bool and _valid_scope(scope),
                 'environment-store-input')
        self._db = db
        self._scope = scope
        self._binding = _canonical({'format': FORMAT, 'scope': asdict(scope)})
        with self._transaction(write=create):
            if create:
                self._initialize()
            self._history()

    def _initialize(self):
        db = self._db
        _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(), 'environment-store-not-empty')
        db.execute('''CREATE TABLE main.environment_binding (
            slot INTEGER PRIMARY KEY CHECK (slot = 1), content BLOB NOT NULL,
            event_count INTEGER NOT NULL, head TEXT
        )''')
        db.execute('''CREATE TABLE main.environment_events (
            sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE,
            checkpoint TEXT NOT NULL UNIQUE, content BLOB NOT NULL
        )''')
        db.execute('''CREATE TABLE main.environment_pending (
            checkpoint TEXT PRIMARY KEY NOT NULL, content BLOB NOT NULL
        )''')
        db.execute('INSERT INTO main.environment_binding VALUES (1, ?, 0, NULL)', (self._binding,))

    @contextmanager
    def _transaction(self, *, write):
        db = self._db
        _require(db.isolation_level is None and not db.in_transaction, 'environment-store-transaction')
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'environment-store-isolation')
        if write:
            _require(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'environment-store-synchronous')
            mode, = db.execute('PRAGMA main.journal_mode').fetchone()
            file = next(row[2] for row in db.execute('PRAGMA database_list') if row[1] == 'main')
            _require(mode in ('delete', 'truncate', 'persist', 'wal') or (mode == 'memory' and not file),
                     'environment-store-journal')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            yield
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                db.execute('ROLLBACK')
            raise

    def _encode(self, change, authorization):
        _require(type(change) is Change and _identity(change.request) and _valid_tick(change.observed_at)
                 and _valid_scope(change.scope) and change.scope == self._scope and _ref(change.actor)
                 and type(change.action) is str and change.action in ('issue', 'replace', 'revoke'),
                 'environment-change-input')
        if change.action == 'issue':
            _require(change.previous is None, 'environment-expected-absence')
        else:
            _require(_valid_head(change.previous), 'environment-expected-current')
        if change.action == 'revoke':
            _require(change.revision is None, 'environment-revoke-revision')
        else:
            revision = change.revision
            _require(compare_declarations(revision, revision, now=change.observed_at).state == 'revalidated'
                     and revision_scope(revision) == self._scope, 'environment-change-revision')
        _require(type(authorization) is Authorization and _owned_ref(authorization.reference, AUTHORIZATION_OWNER)
                 and _ref(authorization.actor) and authorization.actor == change.actor
                 and type(authorization.purpose) is str and authorization.purpose == change.scope.purpose
                 and type(authorization.status) is str and authorization.status == 'authorized-current'
                 and _valid_window(authorization.observed_at, authorization.expires_at)
                 and authorization.observed_at == change.observed_at
                 and _checkpoint(authorization.change) and authorization.change == change_digest(change)
                 and authorization.reference.digest == authorization_digest(authorization),
                 'environment-change-authorization')
        raw = _canonical({'format': FORMAT, 'change': asdict(change), 'authorization': asdict(authorization)})
        _require(len(raw) <= MAX_EVENT_BYTES, 'environment-event-size')
        return raw

    @staticmethod
    def _transition(change, current, revisions):
        if change.action == 'issue':
            _require(current is None, 'environment-expected-absence')
        else:
            _require(current is not None and change.previous == current.head, 'environment-expected-current')
            _require(change.observed_at >= current.change.observed_at, 'environment-observation-regression')
        if change.action == 'revoke':
            _require(current.head.disposition == 'current', 'environment-revoke-current')
        else:
            _require(change.revision.reference.revision not in revisions, 'environment-revision-claimed')

    @staticmethod
    def _receipt(change, authorization):
        checkpoint = _digest({'format': FORMAT, 'change': asdict(change), 'authorization': asdict(authorization)})
        if change.action == 'revoke':
            return Receipt(Head(change.previous.reference, 'revoked', checkpoint), change)
        return Receipt(Head(change.revision.reference, 'current', checkpoint), change)

    def _history(self):
        db = self._db
        binding = db.execute('SELECT slot, content, event_count, head FROM main.environment_binding LIMIT 2').fetchall()
        _require(len(binding) == 1 and binding[0][:2] == (1, self._binding), 'environment-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.environment_events
            WHERE typeof(content) <> 'blob' OR length(content) > ? LIMIT 1''', (MAX_EVENT_BYTES,)).fetchone(),
            'environment-event-size')
        rows = db.execute('''SELECT sequence, request, checkpoint, content FROM main.environment_events
            ORDER BY sequence LIMIT ?''', (MAX_EVENTS + 1,)).fetchall()
        _require(len(rows) <= MAX_EVENTS, 'environment-history-limit')
        current, entries, revisions, expected_pending = None, {}, set(), {}
        authorizations = set()
        for ordinal, (sequence, request, checkpoint, raw) in enumerate(rows, 1):
            try:
                change, authorization = _decode(raw)
                canonical = self._encode(change, authorization)
            except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as error:
                raise ValueError('environment-event-content') from error
            _require(canonical == raw and sequence == ordinal and request == change.request and request not in entries,
                     'environment-event-integrity')
            ref = authorization.reference
            identity = (ref.owner, ref.identity, ref.revision)
            _require(identity not in authorizations, 'environment-authorization-identity')
            authorizations.add(identity)
            self._transition(change, current, revisions)
            current = self._receipt(change, authorization)
            _require(checkpoint == current.head.checkpoint, 'environment-event-checkpoint')
            entries[request] = current
            revisions.add(current.head.reference.revision)
            expected_pending[checkpoint] = _pending(current, authorization, raw)
        _require(binding[0][2:] == (len(rows), current.head.checkpoint if current else None), 'environment-store-head')
        _require(not db.execute('''SELECT 1 FROM main.environment_pending
            WHERE typeof(content) <> 'blob' OR length(content) > ? LIMIT 1''', (MAX_EVENT_BYTES,)).fetchone(),
            'environment-store-publication')
        pending = db.execute('SELECT checkpoint, content FROM main.environment_pending LIMIT ?',
                             (MAX_EVENTS + 1,)).fetchall()
        _require(len(pending) == len(expected_pending) and dict(pending) == expected_pending,
                 'environment-store-publication')
        return current, entries, revisions

    def apply(self, *, selected, observed, selected_authorization, authorization, now):
        """Commit a complete selected fixture change or recover an identical historical receipt."""
        raw = self._encode(observed, authorization)
        _require(_valid_tick(now) and self._encode(selected, selected_authorization) == raw,
                 'environment-change-selection')
        db = self._db
        with self._transaction(write=True):
            current, entries, revisions = self._history()
            existing = entries.get(observed.request)
            if existing is not None:
                _require(existing.change == observed, 'environment-request-conflict')
                return replace(existing, historical=True)
            _require(observed.observed_at == now, 'environment-change-current')
            limit = MAX_EVENTS if observed.action == 'revoke' else MAX_EVENTS - 1
            _require(len(entries) < limit, 'environment-history-limit')
            self._transition(observed, current, revisions)
            receipt = self._receipt(observed, authorization)
            checkpoint = receipt.head.checkpoint
            ordinal = len(entries) + 1
            db.execute('INSERT INTO main.environment_events VALUES (?,?,?,?)',
                       (ordinal, observed.request, checkpoint, raw))
            previous = current.head.checkpoint if current else None
            updated = db.execute('''UPDATE main.environment_binding SET event_count = ?, head = ?
                WHERE slot = 1 AND event_count = ? AND head IS ?''', (ordinal, checkpoint, ordinal - 1, previous))
            _require(updated.rowcount == 1, 'environment-current-cas')
            db.execute('INSERT INTO main.environment_pending VALUES (?,?)',
                       (checkpoint, _pending(receipt, authorization, raw)))
            stored, _, _ = self._history()
            _require(stored == receipt, 'environment-commit-head')
            return receipt

    def recover(self, *, request, expected):
        _require(_identity(request) and _valid_head(expected), 'environment-recovery-input')
        with self._transaction(write=False):
            _, entries, _ = self._history()
            existing = entries.get(request)
            _require(existing is not None and existing.head == expected, 'environment-recovery-selection')
            return replace(existing, historical=True)

    def read_current(self, *, expected, now, required_since=None):
        _require(_valid_head(expected) and _valid_tick(now), 'environment-current-input')
        since = now if required_since is None else required_since
        _require(_valid_tick(since) and since <= now, 'environment-current-input')
        with self._transaction(write=False):
            current, _, _ = self._history()
            _require(current is not None and current.head == expected and current.head.disposition == 'current',
                     'environment-current-selection')
            revision = current.change.revision
            _require(current.change.observed_at <= since
                     and compare_declarations(revision, revision, now=now).state == 'revalidated',
                     'environment-current-validity')
            return revision
