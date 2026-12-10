"""One owner-local SQLite history for a selected synthetic trust policy class."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
import hashlib
import json
import sqlite3

from .model import DIGEST, OWNER, Ref, TrustPolicy, _policy, _ref, _token


FORMAT = 'r36-evidence-trust-policy-local-fixture-v1'
TABLES = frozenset(('binding', 'events'))
BP03_POLICY_OWNER = 'BP03 Authorization Authority'
POLICY_REFERENCES = ('reference', 'issuer', 'key', 'verification', 'bp03_policy', 'revocation')
MAX_EVENTS = 128
MAX_EVENT_BYTES = 16_384


@dataclass(frozen=True)
class Change:
    request: str
    action: str
    policy: TrustPolicy
    previous: str | None
    observed_at: int
    authority: Ref
    authorization: Ref
    bp03_current: Ref
    revocation_reason: Ref | None = None


@dataclass(frozen=True)
class Receipt:
    checkpoint: str
    change: Change
    historical: bool
    domain_operation_granted: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _valid_checkpoint(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def _decode(raw):
    document = json.loads(raw)
    values = document['change']
    policy = values['policy']
    for name in POLICY_REFERENCES:
        policy[name] = Ref(**policy[name])
    values['policy'] = TrustPolicy(**policy)
    values['authority'] = Ref(**values['authority'])
    values['authorization'] = Ref(**values['authorization'])
    values['bp03_current'] = Ref(**values['bp03_current'])
    if values['revocation_reason'] is not None:
        values['revocation_reason'] = Ref(**values['revocation_reason'])
    return Change(**values)


class PolicyStore:
    """Bind a dedicated connection to one policy identity and artifact class."""

    def __init__(self, db, *, identity, artifact_class, authority, create=False):
        _require(isinstance(db, sqlite3.Connection) and type(create) is bool
                 and _token(identity) and _token(artifact_class)
                 and _ref(authority) and authority.owner == OWNER, 'policy-store-key')
        self._db = db
        self._binding = (FORMAT, identity, artifact_class, authority.owner,
                         authority.identity, authority.revision, authority.digest)
        self._identity = identity
        self._artifact_class = artifact_class
        self._authority = authority
        with self._transaction(write=create):
            if create:
                _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(), 'policy-store-not-empty')
                db.execute('''CREATE TABLE main.binding (
                    format TEXT PRIMARY KEY, identity TEXT NOT NULL, artifact_class TEXT NOT NULL,
                    owner TEXT NOT NULL, actor TEXT NOT NULL, revision TEXT NOT NULL, digest TEXT NOT NULL
                )''')
                db.execute('''CREATE TABLE main.events (
                    sequence INTEGER PRIMARY KEY,
                    request TEXT NOT NULL UNIQUE,
                    checkpoint TEXT NOT NULL UNIQUE,
                    content BLOB NOT NULL
                )''')
                db.execute('INSERT INTO main.binding VALUES (?, ?, ?, ?, ?, ?, ?)', self._binding)
            self._history()

    @contextmanager
    def _transaction(self, *, write):
        db = self._db
        _require(db.isolation_level is None and not db.in_transaction, 'policy-store-transaction')
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'policy-store-isolation')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            if write:
                mode, = db.execute('PRAGMA main.journal_mode').fetchone()
                path = next(row[2] for row in db.execute('PRAGMA database_list') if row[1] == 'main')
                _require(mode in ('delete', 'truncate', 'persist', 'wal') or (mode == 'memory' and not path),
                         'policy-store-journal')
                _require(not path or db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3),
                         'policy-store-durability')
            yield
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                try:
                    db.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
            raise

    def _encode(self, change):
        _require(type(change) is Change and _token(change.request) and _policy(change.policy)
                 and type(change.action) is str and change.action in ('issue', 'replace', 'revoke')
                 and type(change.observed_at) is int and 0 <= change.observed_at < 2**63
                 and _ref(change.authority) and change.authority == self._authority
                 and _ref(change.authorization) and _ref(change.bp03_current)
                 and change.bp03_current.owner == BP03_POLICY_OWNER,
                 'policy-change-input')
        _require(change.policy.reference.identity == self._identity
                 and change.policy.artifact_class == self._artifact_class, 'policy-change-scope')
        if change.action == 'issue':
            _require(change.previous is None, 'policy-expected-absence')
        else:
            _require(_valid_checkpoint(change.previous), 'policy-expected-current')
        if change.action == 'revoke':
            _require(_ref(change.revocation_reason), 'policy-revocation-reason')
        else:
            _require(change.revocation_reason is None
                     and change.bp03_current == change.policy.bp03_policy
                     and change.policy.valid_from <= change.observed_at < change.policy.expires_at,
                     'policy-change-validity')
        document = {'format': FORMAT, 'change': asdict(change)}
        raw = json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii')
        _require(len(raw) <= MAX_EVENT_BYTES, 'policy-event-size')
        return raw

    @staticmethod
    def _transition(change, head, revisions):
        if head is None:
            _require(change.action == 'issue', 'policy-expected-absence')
        else:
            _require(change.action != 'issue' and change.previous == head.checkpoint, 'policy-expected-current')
            _require(change.observed_at >= head.change.observed_at, 'policy-observation-regression')
        if change.action == 'revoke':
            _require(head.change.action != 'revoke' and head.change.policy == change.policy, 'policy-revoke-current')
        else:
            _require(change.policy.reference.revision not in revisions, 'policy-revision-claimed')

    def _history(self):
        db = self._db
        _require({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")} == TABLES,
                 'policy-store-tables')
        _require(db.execute('SELECT * FROM main.binding LIMIT 2').fetchall() == [self._binding], 'policy-store-binding')
        _require(not db.execute('''SELECT 1 FROM main.events
            WHERE typeof(content) <> 'blob' OR length(content) > ? LIMIT 1''', (MAX_EVENT_BYTES,)).fetchone(),
            'policy-event-size')
        rows = db.execute('SELECT sequence, request, checkpoint, content FROM main.events ORDER BY sequence LIMIT ?',
                          (MAX_EVENTS + 1,)).fetchall()
        _require(len(rows) <= MAX_EVENTS, 'policy-history-limit')
        head, entries, revisions = None, {}, set()
        for ordinal, (sequence, request, checkpoint, raw) in enumerate(rows, 1):
            try:
                change = _decode(raw)
            except (KeyError, TypeError, ValueError, RecursionError) as error:
                raise ValueError('policy-event-content') from error
            _require(self._encode(change) == raw and sequence == ordinal and request == change.request
                     and request not in entries and checkpoint == self._checkpoint(raw), 'policy-event-integrity')
            self._transition(change, head, revisions)
            head = Receipt(checkpoint, change, historical=True)
            entries[request] = raw, head
            revisions.add(change.policy.reference.revision)
        return head, entries, revisions

    @staticmethod
    def _checkpoint(raw):
        return 'sha256:' + hashlib.sha256(raw).hexdigest()

    def apply(self, *, selected, observed):
        """Commit an exact fixture command or return its original historical receipt."""
        raw = self._encode(observed)
        _require(raw == self._encode(selected), 'policy-change-selection')
        with self._transaction(write=True):
            head, entries, revisions = self._history()
            existing = entries.get(observed.request)
            if existing is not None:
                _require(existing[0] == raw, 'policy-request-conflict')
                return existing[1]
            _require(len(entries) < MAX_EVENTS, 'policy-history-limit')
            self._transition(observed, head, revisions)
            checkpoint = self._checkpoint(raw)
            self._db.execute('INSERT INTO main.events VALUES (?, ?, ?, ?)',
                             (len(entries) + 1, observed.request, checkpoint, raw))
            stored, _, _ = self._history()
            _require(stored.checkpoint == checkpoint, 'policy-commit-checkpoint')
            return Receipt(checkpoint, observed, historical=False)

    def recover(self, *, request, expected_checkpoint):
        """Read an exact historical receipt without extending its validity."""
        _require(_token(request) and _valid_checkpoint(expected_checkpoint),
                 'policy-recovery-input')
        with self._transaction(write=False):
            _, entries, _ = self._history()
            existing = entries.get(request)
            _require(existing is not None and existing[1].checkpoint == expected_checkpoint, 'policy-recovery-selection')
            return existing[1]

    def read_current(self, *, expected_policy, expected_checkpoint, now):
        """Read the active policy at the selected local head, at the given fixture tick."""
        _require(_policy(expected_policy) and _valid_checkpoint(expected_checkpoint) and type(now) is int,
                 'policy-current-input')
        with self._transaction(write=False):
            head, _, _ = self._history()
            _require(head is not None and head.checkpoint == expected_checkpoint
                     and head.change.action != 'revoke' and head.change.policy == expected_policy,
                     'policy-current-selection')
            _require(max(head.change.observed_at, expected_policy.valid_from) <= now < expected_policy.expires_at,
                     'policy-current-validity')
            return head.change.policy
