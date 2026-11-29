"""Owner-local reserve-only transaction profile for one Operation Authorization key."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
import re
import sqlite3

import allocation as a


PROFILE = 'approval-reservation-local-v1'
MAX_EVENTS = 64
MAX_EVENT_BYTES = 65_536
TABLES = frozenset({'approval_meta', 'approval_events', 'approval_grant_current',
                    'approval_reservation_current', 'approval_publication'})


@dataclass(frozen=True)
class Checkpoint:
    sequence: int
    digest: str


@dataclass(frozen=True)
class GrantLimit:
    binding: a.GrantBinding
    maximum_uses: int
    disposition: str


@dataclass(frozen=True)
class Request:
    namespace: a.Identity
    identity: a.Identity
    actor: a.Identity
    payload_digest: str
    expected_watermark: str | None


@dataclass(frozen=True)
class Receipt:
    checkpoint: Checkpoint
    watermark: str
    remaining: int
    publication: str
    historical_retry: bool = False
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


class ReservationRejected(ValueError):
    pass


def _need(value, reason):
    if not value:
        raise ReservationRejected(reason)


def _bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')


def _sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None


def _valid_checkpoint(value):
    return (type(value) is Checkpoint and type(value.sequence) is int
            and 0 <= value.sequence <= MAX_EVENTS and _digest(value.digest))


def empty_checkpoint(key):
    _need(a._key(key), 'allocation-key')
    return Checkpoint(0, _sha(_bytes({'profile': PROFILE, 'key': asdict(key)})))


def _request(value):
    return (type(value) is Request and a._identity(value.namespace) and a._identity(value.identity)
            and a._identity(value.actor) and _digest(value.payload_digest)
            and (value.expected_watermark is None or _digest(value.expected_watermark)))


def _limit(value):
    return (type(value) is GrantLimit and type(value.maximum_uses) is int
            and 0 <= value.maximum_uses <= MAX_EVENTS
            and type(value.disposition) is str and value.disposition == 'current'
            and type(value.binding) is a.GrantBinding)


def _claim(key, request):
    return _bytes({
        'allocation': key,
        'kind': 'reserve',
        'namespace': request['namespace'],
        'request': request['identity'],
    })


def _event(key, command, previous, prior):
    reservation = command['reservation']
    maximum = command['maximum_uses']
    request = command['request']
    expected_watermark = request['expected_watermark']
    _need(type(maximum) is int and 0 <= maximum <= MAX_EVENTS, 'grant-use-bound')
    grant = reservation['grant']
    if prior is None:
        _need(expected_watermark is None, 'unknown-grant-watermark')
        count = 0
    else:
        old_command, old_receipt = prior
        _need(old_command['reservation']['grant'] == grant
              and old_command['maximum_uses'] == maximum, 'grant-continuity-mismatch')
        _need(expected_watermark == old_receipt.watermark, 'stale-grant-watermark')
        count = maximum - old_receipt.remaining
    _need(count < maximum, 'grant-capacity-exhausted')

    publication = _sha(_bytes({
        'profile': PROFILE, 'key': key, 'previous': previous.digest, 'command': command,
    }))
    body = _bytes({
        'profile': PROFILE,
        'key': key,
        'sequence': previous.sequence + 1,
        'previous': previous.digest,
        'command': command,
        'reservation_current': reservation['reservation'],
        'use_state': {'grant': grant, 'watermark': publication, 'consumed': 0,
                      'outstanding': count + 1, 'remaining': maximum - count - 1},
        'request_disposition': 'reserved',
        'publication': {'event': publication, 'state': 'pending'},
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, Receipt(Checkpoint(previous.sequence + 1, _sha(body)),
                         publication, maximum - count - 1, publication)


class ReservationStore:
    """Compare local history and commit reservation-only transitions on an assigned connection."""

    def __init__(self, connection, key, checkpoint, *, create=False):
        _need(type(connection) is sqlite3.Connection and type(create) is bool
              and _valid_checkpoint(checkpoint), 'store-input')
        self.connection = connection
        self.key = key
        self.root = empty_checkpoint(key)
        self._wire_key = asdict(key)
        with self._transaction(write=create):
            if create:
                _need(checkpoint == self.root, 'nonempty-checkpoint')
                self._initialize()
            history, _, _, _ = self._history()
            _need(history[-1] == checkpoint, 'independent-recovery-checkpoint')
        self._observed_checkpoint = checkpoint

    @contextmanager
    def _transaction(self, *, write):
        db = self.connection
        _need(db.isolation_level is None and not db.in_transaction, 'connection-transaction')
        _need(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'unsafe-isolation')
        _need(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'unsafe-synchronous')
        mode = db.execute('PRAGMA main.journal_mode').fetchone()[0]
        path = next(row[2] for row in db.execute('PRAGMA database_list') if row[1] == 'main')
        _need(mode in ('delete', 'truncate', 'persist', 'wal')
              or (mode == 'memory' and not path), 'unsafe-journal')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            yield
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                db.execute('ROLLBACK')
            raise

    def _initialize(self):
        db = self.connection
        _need(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(), 'nonempty-store')
        db.execute('CREATE TABLE main.approval_meta (allocation BLOB PRIMARY KEY NOT NULL, cut TEXT NOT NULL)')
        db.execute('''CREATE TABLE main.approval_events (
            ordinal INTEGER PRIMARY KEY, claim BLOB UNIQUE NOT NULL, event BLOB NOT NULL
        )''')
        db.execute('CREATE TABLE main.approval_grant_current (grant_key BLOB PRIMARY KEY NOT NULL, event TEXT NOT NULL)')
        db.execute('CREATE TABLE main.approval_reservation_current (reservation BLOB PRIMARY KEY NOT NULL, event TEXT NOT NULL)')
        db.execute("CREATE TABLE main.approval_publication (event TEXT PRIMARY KEY NOT NULL, state TEXT CHECK (state = 'pending'))")
        db.execute('INSERT INTO main.approval_meta VALUES (?,?)', (_bytes(self._wire_key), self.root.digest))

    def _history(self):
        db = self.connection
        _need({row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
              == TABLES, 'store-tables')
        _need(not db.execute('''SELECT 1 FROM main.approval_events
            WHERE typeof(event) <> 'blob' OR length(event) > ? LIMIT 1''',
                             (MAX_EVENT_BYTES,)).fetchone(), 'stored-event-budget')
        rows = db.execute('SELECT ordinal, claim, event FROM main.approval_events ORDER BY ordinal LIMIT ?',
                          (MAX_EVENTS + 1,)).fetchall()
        _need(len(rows) <= MAX_EVENTS, 'history-budget')
        history = [self.root]
        grants, reservations, claims = {}, {}, {}
        for ordinal, claim, raw in rows:
            _need(ordinal == len(history), 'history-sequence')
            try:
                value = json.loads(raw)
                command = value['command']
                reservation = command['reservation']
                grant_key = _bytes(reservation['grant']['identity'])
                reservation_id = _bytes(reservation['reservation']['identity'])
                _need(reservation['key'] == self._wire_key, 'history-allocation')
                _need(claim == _claim(self._wire_key, command['request'])
                      and claim not in claims and reservation_id not in reservations, 'history-claim')
                expected, receipt = _event(self._wire_key, command, history[-1], grants.get(grant_key))
            except (KeyError, TypeError, UnicodeError, json.JSONDecodeError) as exc:
                raise ReservationRejected('history-event') from exc
            _need(raw == expected, 'history-event')
            history.append(receipt.checkpoint)
            claims[claim] = (command, receipt)
            grants[grant_key] = (command, receipt)
            reservations[reservation_id] = receipt.watermark

        _need(db.execute('SELECT allocation, cut FROM main.approval_meta LIMIT 2').fetchall()
              == [(_bytes(self._wire_key), history[-1].digest)], 'history-cut')
        self._check_rows('approval_grant_current',
                         {(key, receipt.watermark) for key, (_, receipt) in grants.items()})
        self._check_rows('approval_reservation_current', set(reservations.items()))
        self._check_rows('approval_publication',
                         {(receipt.publication, 'pending') for _, receipt in claims.values()})
        return history, grants, reservations, claims

    def _check_rows(self, table, expected):
        rows = self.connection.execute('SELECT * FROM main.' + table + ' LIMIT ?',
                                       (MAX_EVENTS + 1,)).fetchall()
        _need(len(rows) == len(expected) and set(rows) == expected, 'history-' + table)

    @staticmethod
    def _known_checkpoint(history, expected):
        _need(_valid_checkpoint(expected) and expected.sequence < len(history)
              and history[expected.sequence] == expected, 'independent-recovery-checkpoint')

    def _checked_history(self):
        snapshot = self._history()
        history = snapshot[0]
        self._known_checkpoint(history, self._observed_checkpoint)
        self._observed_checkpoint = history[-1]
        return snapshot

    def _command(self, request, reservation, *, expected_request, assignment_expected,
                 assignment_observed, expected_limit, observed_limit):
        _need(_request(expected_request) and _request(request)
              and _limit(expected_limit) and _limit(observed_limit), 'request-or-grant-limit')
        _need(expected_request == request, 'request-observation-drift')
        _need(type(reservation) is a.ReservationBinding, 'typed-reservation-binding')
        result = a.bind_reservation(reservation.boundary, assignment_expected, assignment_observed,
                                    expected_limit.binding, observed_limit.binding, reservation)
        _need(result.key is not None, result.reason)
        _need(result.key == self.key, 'store-allocation-mismatch')
        _need(expected_limit == observed_limit, 'grant-limit-drift')
        return {
            'request': asdict(request),
            'reservation': asdict(reservation),
            'maximum_uses': observed_limit.maximum_uses,
            'governance': asdict(assignment_expected.governance),
        }

    def reserve(self, request, reservation, *, checkpoint, expected_request, assignment_expected,
                assignment_observed, expected_limit, observed_limit):
        """Commit one local reservation or return the original result of the exact request."""
        command = self._command(
            request, reservation, expected_request=expected_request,
            assignment_expected=assignment_expected, assignment_observed=assignment_observed,
            expected_limit=expected_limit, observed_limit=observed_limit,
        )
        claim = _claim(self._wire_key, command['request'])
        grant_key = _bytes(command['reservation']['grant']['identity'])
        reservation_id = _bytes(command['reservation']['reservation']['identity'])
        db = self.connection
        with self._transaction(write=True):
            history, grants, reservations, claims = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(command == old_command, 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(reservation_id not in reservations, 'reservation-identity-already-claimed')
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            body, receipt = _event(self._wire_key, command, history[-1], grants.get(grant_key))
            db.execute('INSERT INTO main.approval_events VALUES (?,?,?)',
                       (receipt.checkpoint.sequence, claim, body))
            db.execute('''INSERT INTO main.approval_grant_current VALUES (?,?)
                ON CONFLICT(grant_key) DO UPDATE SET event=excluded.event''', (grant_key, receipt.watermark))
            db.execute('INSERT INTO main.approval_reservation_current VALUES (?,?)',
                       (reservation_id, receipt.watermark))
            db.execute("INSERT INTO main.approval_publication VALUES (?, 'pending')",
                       (receipt.publication,))
            updated = db.execute('UPDATE main.approval_meta SET cut=? WHERE allocation=? AND cut=?',
                                 (receipt.checkpoint.digest, _bytes(self._wire_key), history[-1].digest))
            _need(updated.rowcount == 1 and self._history()[0][-1] == receipt.checkpoint, 'commit-cut')
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    def recover(self, request, reservation, *, checkpoint, original_maximum_uses, original_governance):
        """Retrieve a historical result using the original inputs and an independent local cut."""
        _need(_request(request) and a._reservation(reservation) and reservation.key == self.key
              and reservation.disposition == 'reserved', 'historical-request')
        _need(type(original_maximum_uses) is int and 0 <= original_maximum_uses <= MAX_EVENTS
              and a._ref(original_governance, a.AUTHORIZATION, a.GOVERNANCE), 'historical-grant-or-governance')
        command = {
            'request': asdict(request),
            'reservation': asdict(reservation),
            'maximum_uses': original_maximum_uses,
            'governance': asdict(original_governance),
        }
        claim = _claim(self._wire_key, command['request'])
        with self._transaction(write=False):
            history, _, _, claims = self._checked_history()
            _need(_valid_checkpoint(checkpoint) and history[-1] == checkpoint,
                  'independent-recovery-checkpoint')
            _need(claim in claims, 'unknown-request')
            original, receipt = claims[claim]
            _need(command == original, 'request-payload-conflict')
            return replace(receipt, historical_retry=True)
