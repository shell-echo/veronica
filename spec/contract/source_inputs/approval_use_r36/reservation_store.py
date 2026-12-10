"""Owner-local approval-use transactions for one Operation Authorization key."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
import re
import sqlite3

import allocation as a
import consumption as c
import release as r
import nonpositive as n
import standalone as u
import restriction
import consumer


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
    consumed: int = 0
    expected_audit: str | None = None
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


@dataclass(frozen=True)
class OADReceipt:
    checkpoint: Checkpoint
    publication: str
    outcome: str
    historical_retry: bool = False
    expected_audit: str | None = None
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


@dataclass(frozen=True)
class RestrictionReceipt:
    checkpoint: Checkpoint
    publication: str
    expected_audit: str
    historical_retry: bool = False
    usable: bool = field(default=False, init=False)


@dataclass(frozen=True)
class _OADSlot:
    ref: a.Ref
    boundary: a.Boundary
    watermark: Checkpoint
    issued_at: int
    authorization: c.Authorization | None
    restricted: bool = False
    superseded: bool = False
    has_predecessor: bool = False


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


def _claim(key, request, kind='reserve'):
    return _bytes({
        'allocation': key,
        'kind': kind,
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
        consumed = 0
    else:
        old_command, old_receipt = prior
        _need(old_command['reservation']['grant'] == grant
              and old_command['maximum_uses'] == maximum, 'grant-continuity-mismatch')
        _need(expected_watermark == old_receipt.watermark, 'stale-grant-watermark')
        count = maximum - old_receipt.remaining
        consumed = old_receipt.consumed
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
        'use_state': {'grant': grant, 'watermark': publication, 'consumed': consumed,
                      'outstanding': count + 1 - consumed, 'remaining': maximum - count - 1},
        'request_disposition': 'reserved',
        'publication': {'event': publication, 'state': 'pending'},
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, Receipt(Checkpoint(previous.sequence + 1, _sha(body)),
                         publication, maximum - count - 1, publication, consumed=consumed)


def _consume_event(key, command, previous, prior, original):
    _need(type(command) is dict and set(command) == {
        'request', 'reservation', 'maximum_uses', 'governance', 'authorization',
        'successor', 'reservation_watermark',
    }, 'history-consumption-fields')
    maximum = command['maximum_uses']
    _need(type(maximum) is int and 0 <= maximum <= MAX_EVENTS, 'history-consumption-limit')
    _need(a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
          'history-consumption-governance')
    request = command['request']
    _need(_digest(command['reservation_watermark']), 'history-consumption-request')
    _need(prior is not None and original is not None, 'unknown-reservation')
    old_command, previous_receipt = prior
    reservation_command, reservation_receipt = original
    _need('authorization' not in reservation_command, 'reservation-already-consumed')
    _need('release' not in reservation_command, 'reservation-already-released')
    reservation = command['reservation']
    authorization = command['authorization']
    selected = c.read_authorization(authorization)
    _need(c.valid(selected) and authorization['oad']['key'] == key
          and authorization['oad']['boundary'] == reservation['boundary']
          and authorization['oad']['grant'] == reservation['grant']
          and authorization['oad']['reservation'] == reservation['reservation'],
          'history-authorization-content')
    _need(authorization['actor'] == request['actor']
          and authorization['request_namespace'] == request['namespace']
          and authorization['request_identity'] == request['identity']
          and authorization['payload_digest'] == request['payload_digest'],
          'history-authorization-request')
    _need(c.valid_successor(c.read_ref(command['successor']), selected.oad.reservation,
                            selected.oad.oad), 'history-consumed-successor')
    _need(reservation_command['reservation'] == reservation
          and reservation_command['request']['actor'] == request['actor']
          and reservation_command['request']['payload_digest'] == request['payload_digest'],
          'different-original-reservation')
    _need(command['reservation_watermark'] == reservation_receipt.watermark
          and request['expected_watermark'] == previous_receipt.watermark, 'stale-consumption-watermark')
    _need(old_command['reservation']['grant'] == reservation['grant']
          and old_command['maximum_uses'] == maximum, 'grant-continuity-mismatch')
    outstanding = maximum - previous_receipt.remaining - previous_receipt.consumed
    _need(outstanding > 0, 'no-outstanding-reservation')
    publication = _sha(_bytes({
        'profile': PROFILE, 'key': key, 'previous': previous.digest, 'command': command,
    }))
    audit = _sha(_bytes({'publication': publication, 'kind': 'expected-audit'})) if authorization['audit_required'] else None
    body = _bytes({
        'profile': PROFILE,
        'key': key,
        'sequence': previous.sequence + 1,
        'previous': previous.digest,
        'command': command,
        'reservation_current': command['successor'],
        'oad_current': authorization['oad']['oad'],
        'use_state': {'grant': reservation['grant'], 'watermark': publication,
                      'consumed': previous_receipt.consumed + 1, 'outstanding': outstanding - 1,
                      'remaining': previous_receipt.remaining},
        'request_disposition': 'authorized',
        'publication': {'event': publication, 'state': 'pending'},
        'expected_audit': None if audit is None else {
            'event': audit, 'destination': 'Audit Append Authority', 'state': 'pending',
        },
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, Receipt(Checkpoint(previous.sequence + 1, _sha(body)), publication,
                         previous_receipt.remaining, publication,
                         consumed=previous_receipt.consumed + 1, expected_audit=audit)


def _release_event(key, command, previous, prior, original):
    _need(type(command) is dict and set(command) == {
        'request', 'reservation', 'maximum_uses', 'governance', 'release',
        'successor', 'reservation_watermark',
    }, 'history-release-fields')
    maximum = command['maximum_uses']
    _need(type(maximum) is int and 0 <= maximum <= MAX_EVENTS, 'history-release-limit')
    _need(a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
          'history-release-governance')
    _need(prior is not None and original is not None, 'unknown-reservation')
    grant_command, grant_receipt = prior
    reservation_command, reservation_receipt = original
    _need('authorization' not in reservation_command, 'reservation-already-consumed')
    _need('release' not in reservation_command, 'reservation-already-released')
    reservation = command['reservation']
    request = command['request']
    decision = r.read_decision(command['release'])
    _need(r.valid(decision) and command['release']['reservation'] == reservation['reservation'],
          'release-decision')
    _need(command['release']['actor'] == request['actor']
          and command['release']['request_namespace'] == request['namespace']
          and command['release']['request_identity'] == request['identity']
          and command['release']['payload_digest'] == request['payload_digest'], 'release-request-mismatch')
    _need(r.valid_successor(c.read_ref(command['successor']), decision.reservation, decision.ref),
          'released-successor')
    _need(reservation_command['reservation'] == reservation, 'different-original-reservation')
    _need(command['reservation_watermark'] == reservation_receipt.watermark
          and request['expected_watermark'] == grant_receipt.watermark, 'stale-release-watermark')
    _need(grant_command['reservation']['grant'] == reservation['grant']
          and grant_command['maximum_uses'] == maximum, 'grant-continuity-mismatch')
    outstanding = maximum - grant_receipt.remaining - grant_receipt.consumed
    _need(outstanding > 0, 'no-outstanding-reservation')

    publication = _sha(_bytes({
        'profile': PROFILE, 'key': key, 'previous': previous.digest, 'command': command,
    }))
    body = _bytes({
        'profile': PROFILE, 'key': key, 'sequence': previous.sequence + 1,
        'previous': previous.digest, 'command': command,
        'reservation_current': command['successor'],
        'use_state': {'grant': reservation['grant'], 'watermark': publication,
                      'consumed': grant_receipt.consumed, 'outstanding': outstanding - 1,
                      'remaining': grant_receipt.remaining + 1},
        'request_disposition': 'released',
        'publication': {'event': publication, 'state': 'pending'},
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, Receipt(Checkpoint(previous.sequence + 1, _sha(body)), publication,
                         grant_receipt.remaining + 1, publication, consumed=grant_receipt.consumed)


def _nonpositive_event(key, command, previous, prior, original):
    _need(set(command) == {'request', 'reservation', 'maximum_uses', 'governance', 'nonpositive'},
          'history-nonpositive-fields')
    maximum = command['maximum_uses']
    _need(type(maximum) is int and 0 <= maximum <= MAX_EVENTS, 'history-nonpositive-limit')
    _need(a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
          'history-nonpositive-governance')
    _need(prior is not None and original is not None, 'unknown-reservation')
    grant_command, grant_receipt = prior
    reservation_command, _ = original
    _need('authorization' not in reservation_command and 'release' not in reservation_command,
          'reservation-not-reserved')
    reservation = command['reservation']
    request = command['request']
    decision = n.read_decision(command['nonpositive'])
    _need(n.valid(decision) and command['nonpositive']['oad']['key'] == key
          and command['nonpositive']['oad']['boundary'] == reservation['boundary']
          and command['nonpositive']['oad']['grant'] == reservation['grant']
          and command['nonpositive']['oad']['reservation'] == reservation['reservation'],
          'nonpositive-decision')
    _need(command['nonpositive']['actor'] == request['actor']
          and command['nonpositive']['request_namespace'] == request['namespace']
          and command['nonpositive']['request_identity'] == request['identity']
          and command['nonpositive']['payload_digest'] == request['payload_digest'], 'nonpositive-request-mismatch')
    _need(reservation_command['reservation'] == reservation
          and reservation_command['request']['actor'] == request['actor']
          and reservation_command['request']['payload_digest'] == request['payload_digest'],
          'different-original-reservation')
    _need(grant_command['reservation']['grant'] == reservation['grant']
          and grant_command['maximum_uses'] == maximum, 'grant-continuity-mismatch')
    _need(request['expected_watermark'] == grant_receipt.watermark, 'stale-observation-watermark')

    publication = _sha(_bytes({
        'profile': PROFILE, 'key': key, 'previous': previous.digest, 'command': command,
    }))
    body = _bytes({
        'profile': PROFILE, 'key': key, 'sequence': previous.sequence + 1,
        'previous': previous.digest, 'command': command,
        'oad_current': command['nonpositive']['oad']['oad'],
        'request_disposition': decision.outcome,
        'publication': {'event': publication, 'state': 'pending'},
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, OADReceipt(Checkpoint(previous.sequence + 1, _sha(body)), publication, decision.outcome)


def _standalone_event(key, command, previous, decision):
    _need(set(command) == {'request', 'governance', 'standalone'}, 'history-standalone-fields')
    _need(a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
          'history-standalone-governance')
    request = command['request']
    content = u.oad_content(decision)
    _need(u.valid(decision) and asdict(content.oad.key) == key, 'standalone-decision')
    _need(asdict(content.actor) == request['actor']
          and asdict(content.request_namespace) == request['namespace']
          and asdict(content.request_identity) == request['identity']
          and content.payload_digest == request['payload_digest']
          and request['expected_watermark'] is None, 'standalone-request-mismatch')

    publication = _sha(_bytes({
        'profile': PROFILE, 'key': key, 'previous': previous.digest, 'command': command,
    }))
    audit = _sha(_bytes({'publication': publication, 'kind': 'expected-audit'})) if content.audit_required else None
    body = _bytes({
        'profile': PROFILE, 'key': key, 'sequence': previous.sequence + 1,
        'previous': previous.digest, 'command': command,
        'oad_current': asdict(content.oad.oad), 'request_disposition': content.outcome,
        'publication': {'event': publication, 'state': 'pending'},
        'expected_audit': None if audit is None else {
            'event': audit, 'destination': 'Audit Append Authority', 'state': 'pending',
        },
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, OADReceipt(Checkpoint(previous.sequence + 1, _sha(body)), publication,
                            content.outcome, expected_audit=audit)


def _restriction_event(key, command, previous, selected, slot):
    _need(set(command) == {'request', 'governance', 'restriction'}
          and a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
          'history-restriction-fields')
    _need(restriction.valid(selected), 'restriction-command')
    _need(slot is not None and slot.ref == selected.oad and slot.boundary == selected.boundary,
          'restriction-target')
    _need(not slot.restricted and command['request']['expected_watermark'] == slot.watermark.digest,
          'restriction-current')
    return _oad_disposition_event(key, command, previous, selected.oad, 'restricted')


def _successor_event(key, command, previous, selected, slot, successor):
    _need(set(command) == {'request', 'governance', 'oad_successor'}
          and a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
          'history-successor-fields')
    _need(restriction.valid_successor(selected), 'successor-command')
    _need(slot is not None and slot.ref == selected.oad and slot.boundary == selected.boundary
          and successor is not None and successor.ref == selected.successor
          and successor.boundary == selected.boundary, 'successor-target')
    _need(not slot.superseded and not successor.restricted and not successor.superseded
          and not successor.has_predecessor and successor.issued_at > slot.issued_at
          and command['request']['expected_watermark'] == slot.watermark.digest
          and selected.successor_watermark == successor.watermark.digest, 'successor-current')
    return _oad_disposition_event(key, command, previous, selected.oad, 'superseded')


def _oad_disposition_event(key, command, previous, target, state):
    publication = _sha(_bytes({
        'profile': PROFILE, 'key': key, 'previous': previous.digest, 'command': command,
    }))
    audit = _sha(_bytes({'publication': publication, 'kind': 'expected-audit'}))
    body = _bytes({
        'profile': PROFILE, 'key': key, 'sequence': previous.sequence + 1,
        'previous': previous.digest, 'command': command,
        'oad_current': {'target': asdict(target), 'state': state},
        'request_disposition': state,
        'publication': {'event': publication, 'state': 'pending'},
        'expected_audit': {'event': audit, 'destination': 'Audit Append Authority', 'state': 'pending'},
    })
    _need(len(body) <= MAX_EVENT_BYTES, 'event-size')
    return body, RestrictionReceipt(Checkpoint(previous.sequence + 1, _sha(body)), publication, audit)


class ReservationStore:
    """Commit approval-use transitions on an assigned connection."""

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
            history, _, _, _, _ = self._history()
            _need(history[-1] == checkpoint, 'independent-recovery-checkpoint')
        self._observed_checkpoint = checkpoint

    @contextmanager
    def _transaction(self, *, write):
        db = self.connection
        _need(db.isolation_level is None and not db.in_transaction, 'connection-transaction')
        _need(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'unsafe-isolation')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            _need(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'unsafe-synchronous')
            mode = db.execute('PRAGMA main.journal_mode').fetchone()[0]
            path = next(row[2] for row in db.execute('PRAGMA database_list') if row[1] == 'main')
            _need(mode in ('delete', 'truncate', 'persist', 'wal')
                  or (mode == 'memory' and not path), 'unsafe-journal')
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
        grants, reservations, claims, oads = {}, {}, {}, {}
        for ordinal, claim, raw in rows:
            _need(ordinal == len(history), 'history-sequence')
            try:
                value = json.loads(raw)
                command = value['command']
                standalone = 'standalone' in command
                grant_key = reservation_id = None
                if 'oad_successor' in command:
                    kind = 'oad-successor'
                elif 'restriction' in command:
                    kind = 'oad-restriction'
                elif standalone:
                    kind = 'oad'
                else:
                    reservation = command['reservation']
                    grant_key = _bytes(reservation['grant']['identity'])
                    reservation_id = _bytes(reservation['reservation']['identity'])
                    _need(reservation['key'] == self._wire_key, 'history-allocation')
                    typed_reservation = c.read_reservation(reservation)
                    _need(a._reservation(typed_reservation) and typed_reservation.disposition == 'reserved',
                          'history-reservation-binding')
                    if 'release' in command:
                        kind = 'release'
                    elif 'authorization' in command or 'nonpositive' in command:
                        kind = 'oad'
                    else:
                        kind = 'reserve'
                request = command['request']
                typed_request = Request(**(request | {
                    name: a.Identity(**request[name]) for name in ('namespace', 'identity', 'actor')
                }))
                _need(_request(typed_request), 'history-request')
                _need(claim == _claim(self._wire_key, command['request'], kind)
                      and claim not in claims, 'history-claim')
                if kind == 'oad-successor':
                    selected = restriction.read_successor(command['oad_successor'])
                    oad_id = _bytes(asdict(selected.oad.identity))
                    successor_id = _bytes(asdict(selected.successor.identity))
                    slot, successor = oads.get(oad_id), oads.get(successor_id)
                    expected, receipt = _successor_event(self._wire_key, command, history[-1],
                                                         selected, slot, successor)
                    oads[oad_id] = replace(slot, superseded=True, watermark=receipt.checkpoint)
                    oads[successor_id] = replace(successor, has_predecessor=True, watermark=receipt.checkpoint)
                elif kind == 'oad-restriction':
                    selected = restriction.read_command(command['restriction'])
                    oad_id = _bytes(asdict(selected.oad.identity))
                    slot = oads.get(oad_id)
                    expected, receipt = _restriction_event(self._wire_key, command, history[-1], selected, slot)
                    oads[oad_id] = replace(slot, restricted=True, watermark=receipt.checkpoint)
                elif standalone:
                    decision = u.read_decision(command['standalone'])
                    expected, receipt = _standalone_event(self._wire_key, command, history[-1], decision)
                    binding = u.oad_content(decision).oad
                    oad_id = _bytes(asdict(binding.oad.identity))
                    _need(oad_id not in oads, 'oad-identity-already-claimed')
                    authorization = decision.authorization if type(decision) is u.Decision else None
                    oads[oad_id] = _OADSlot(binding.oad, binding.boundary, receipt.checkpoint, ordinal, authorization)
                elif kind == 'oad':
                    field = 'nonpositive' if 'nonpositive' in command else 'authorization'
                    binding = command[field]['oad']
                    oad_id = _bytes(binding['oad']['identity'])
                    _need(oad_id not in oads, 'oad-identity-already-claimed')
                    apply_event = _nonpositive_event if field == 'nonpositive' else _consume_event
                    expected, receipt = apply_event(
                        self._wire_key, command, history[-1],
                        grants.get(grant_key), reservations.get(reservation_id),
                    )
                    authorization = c.read_authorization(command[field]) if field == 'authorization' else None
                    oads[oad_id] = _OADSlot(c.read_ref(binding['oad']), c._read_boundary(binding['boundary']),
                                           receipt.checkpoint, ordinal, authorization)
                elif kind == 'release':
                    expected, receipt = _release_event(
                        self._wire_key, command, history[-1],
                        grants.get(grant_key), reservations.get(reservation_id),
                    )
                else:
                    _need(set(command) == {'request', 'reservation', 'maximum_uses', 'governance'}
                          and a._ref(c.read_ref(command['governance']), a.AUTHORIZATION, a.GOVERNANCE),
                          'history-reservation-command')
                    _need(reservation_id not in reservations, 'history-reservation-claim')
                    expected, receipt = _event(self._wire_key, command, history[-1], grants.get(grant_key))
            except ReservationRejected:
                raise
            except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as exc:
                raise ReservationRejected('history-event') from exc
            _need(raw == expected, 'history-event')
            history.append(receipt.checkpoint)
            claims[claim] = (command, receipt)
            if grant_key is not None and 'nonpositive' not in command:
                grants[grant_key] = (command, receipt)
                reservations[reservation_id] = (command, receipt)

        _need(db.execute('SELECT allocation, cut FROM main.approval_meta LIMIT 2').fetchall()
              == [(_bytes(self._wire_key), history[-1].digest)], 'history-cut')
        self._check_rows('approval_grant_current',
                         {(key, receipt.watermark) for key, (_, receipt) in grants.items()})
        self._check_rows('approval_reservation_current',
                         {(key, receipt.watermark) for key, (_, receipt) in reservations.items()})
        obligations = {(receipt.publication, 'pending') for _, receipt in claims.values()}
        obligations.update((receipt.expected_audit, 'pending') for _, receipt in claims.values()
                           if receipt.expected_audit is not None)
        self._check_rows('approval_publication', obligations, maximum=2 * MAX_EVENTS)
        return history, grants, reservations, claims, oads

    def _check_rows(self, table, expected, *, maximum=MAX_EVENTS):
        rows = self.connection.execute('SELECT * FROM main.' + table + ' LIMIT ?',
                                       (maximum + 1,)).fetchall()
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
        with self._transaction(write=True):
            history, grants, reservations, claims, _ = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(reservation_id not in reservations, 'reservation-identity-already-claimed')
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            body, receipt = _event(self._wire_key, command, history[-1], grants.get(grant_key))
            self._persist(claim, body, receipt, grant_key, reservation_id, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    def _consumption_fields(self, command, request, reservation, authorization, successor, reservation_watermark):
        _need(c.valid(authorization) and authorization.oad.key == self.key
              and authorization.oad.boundary == reservation.boundary
              and authorization.oad.reservation == reservation.reservation
              and authorization.oad.grant == reservation.grant, 'authorization-content')
        _need(authorization.actor == request.actor
              and authorization.request_namespace == request.namespace
              and authorization.request_identity == request.identity
              and authorization.payload_digest == request.payload_digest, 'authorization-request-mismatch')
        _need(c.valid_successor(successor, reservation.reservation, authorization.oad.oad),
              'consumed-successor')
        _need(_digest(reservation_watermark), 'reservation-watermark')
        return command | {
            'authorization': json.loads(_bytes(asdict(authorization))),
            'successor': asdict(successor),
            'reservation_watermark': reservation_watermark,
        }

    def consume(self, request, reservation, *, checkpoint, expected_request, assignment_expected,
                assignment_observed, expected_limit, observed_limit, expected_authorization,
                observed_authorization, successor, reservation_watermark):
        """Atomically record one eligible finite-use OAD and its consumed successor."""
        command = self._command(
            request, reservation, expected_request=expected_request,
            assignment_expected=assignment_expected, assignment_observed=assignment_observed,
            expected_limit=expected_limit, observed_limit=observed_limit,
        )
        _need(c.valid(expected_authorization) and c.valid(observed_authorization)
              and expected_authorization == observed_authorization, 'authorization-selection')
        checked = a.bind_oad(
            reservation.boundary, assignment_expected, assignment_observed, observed_authorization.oad,
            expected_finite=True, observed_finite=True, grant_expected=expected_limit.binding,
            grant_observed=observed_limit.binding, reservation_expected=reservation,
            reservation_observed=reservation,
        )
        _need(checked.key == self.key, checked.reason)
        command = self._consumption_fields(
            command, request, reservation, observed_authorization, successor, reservation_watermark,
        )
        claim = _claim(self._wire_key, command['request'], 'oad')
        grant_key = _bytes(command['reservation']['grant']['identity'])
        reservation_id = _bytes(command['reservation']['reservation']['identity'])
        with self._transaction(write=True):
            history, grants, reservations, claims, _ = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            body, receipt = _consume_event(
                self._wire_key, command, history[-1], grants.get(grant_key), reservations.get(reservation_id),
            )
            self._persist(claim, body, receipt, grant_key, reservation_id, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    def release(self, request, reservation, *, checkpoint, expected_request, assignment_expected,
                assignment_observed, original_maximum_uses, expected_decision, observed_decision,
                successor, reservation_watermark):
        """Commit a released successor when the same history has no authorized consumption."""
        _need(_request(expected_request) and expected_request == request, 'request-observation-drift')
        _need(a._reservation(reservation), 'typed-reservation-binding')
        selected = a.select_assignment(reservation.boundary, assignment_expected, assignment_observed)
        _need(selected.key is not None, selected.reason)
        _need(selected.key == self.key, 'store-allocation-mismatch')
        _need(r.valid(expected_decision) and r.valid(observed_decision)
              and expected_decision == observed_decision, 'release-selection')
        command = self._original_command(
            request, reservation, original_maximum_uses, assignment_expected.governance,
        )
        command = self._release_fields(command, observed_decision, successor, reservation_watermark)
        claim = _claim(self._wire_key, command['request'], 'release')
        grant_key = _bytes(command['reservation']['grant']['identity'])
        reservation_id = _bytes(command['reservation']['reservation']['identity'])
        with self._transaction(write=True):
            history, grants, reservations, claims, _ = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            body, receipt = _release_event(
                self._wire_key, command, history[-1], grants.get(grant_key), reservations.get(reservation_id),
            )
            self._persist(claim, body, receipt, grant_key, reservation_id, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    @staticmethod
    def _release_fields(command, decision, successor, reservation_watermark):
        _need(r.valid(decision) and _digest(reservation_watermark), 'release-history-inputs')
        _need(a._ref(successor, a.AUTHORIZATION, c.SUCCESSOR), 'released-successor')
        return command | {
            'release': asdict(decision),
            'successor': asdict(successor),
            'reservation_watermark': reservation_watermark,
        }

    def record_nonpositive(self, request, reservation, *, checkpoint, expected_request, assignment_expected,
                           assignment_observed, original_maximum_uses, expected_decision, observed_decision):
        _need(_request(expected_request) and expected_request == request, 'request-observation-drift')
        _need(a._reservation(reservation), 'typed-reservation-binding')
        selected = a.select_assignment(reservation.boundary, assignment_expected, assignment_observed)
        _need(selected.key is not None, selected.reason)
        _need(selected.key == self.key, 'store-allocation-mismatch')
        _need(n.valid(expected_decision) and n.valid(observed_decision)
              and expected_decision == observed_decision, 'nonpositive-selection')
        command = self._original_command(
            request, reservation, original_maximum_uses, assignment_expected.governance,
        ) | {'nonpositive': asdict(observed_decision)}
        claim = _claim(self._wire_key, command['request'], 'oad')
        grant_key = _bytes(command['reservation']['grant']['identity'])
        reservation_id = _bytes(command['reservation']['reservation']['identity'])
        with self._transaction(write=True):
            history, grants, reservations, claims, _ = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            body, receipt = _nonpositive_event(
                self._wire_key, command, history[-1], grants.get(grant_key), reservations.get(reservation_id),
            )
            self._persist(claim, body, receipt, None, None, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    def record_standalone(self, request, *, checkpoint, expected_request, assignment_expected,
                          assignment_observed, expected_decision, observed_decision):
        _need(_request(expected_request) and expected_request == request, 'request-observation-drift')
        _need(u.valid(expected_decision) and u.valid(observed_decision)
              and expected_decision == observed_decision, 'standalone-selection')
        oad = u.oad_content(observed_decision).oad
        result = a.bind_oad(
            oad.boundary, assignment_expected, assignment_observed, oad,
            expected_finite=expected_decision.finite_approval_required,
            observed_finite=observed_decision.finite_approval_required,
        )
        _need(result.key is not None, result.reason)
        _need(result.key == self.key, 'store-allocation-mismatch')
        command = self._standalone_command(request, assignment_expected.governance, observed_decision)
        claim = _claim(self._wire_key, command['request'], 'oad')
        with self._transaction(write=True):
            history, _, _, claims, _ = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            committed_content = u.read_decision(command['standalone'])
            body, receipt = _standalone_event(self._wire_key, command, history[-1], committed_content)
            self._persist(claim, body, receipt, None, None, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    def _standalone_command(self, request, governance, decision):
        _need(_request(request) and a._ref(governance, a.AUTHORIZATION, a.GOVERNANCE),
              'standalone-original-request')
        _need(u.valid(decision) and u.oad_content(decision).oad.key == self.key, 'standalone-decision')
        return {
            'request': asdict(request),
            'governance': asdict(governance),
            'standalone': json.loads(_bytes(asdict(decision))),
        }

    def recover_standalone(self, request, *, checkpoint, original_governance, decision):
        command = self._standalone_command(request, original_governance, decision)
        return self._recover_command(command, checkpoint, 'oad')

    def restrict_oad(self, request, *, checkpoint, expected_request, assignment_expected,
                     assignment_observed, expected_restriction, observed_restriction):
        _need(_request(expected_request) and expected_request == request, 'request-observation-drift')
        _need(restriction.valid(expected_restriction) and restriction.valid(observed_restriction)
              and expected_restriction == observed_restriction, 'restriction-selection')
        assignment = a.select_assignment(expected_restriction.boundary, assignment_expected, assignment_observed)
        _need(assignment.key is not None, assignment.reason)
        _need(assignment.key == self.key, 'store-allocation-mismatch')
        command = self._restriction_command(request, assignment_expected.governance, expected_restriction)
        claim = _claim(self._wire_key, command['request'], 'oad-restriction')
        with self._transaction(write=True):
            history, _, _, claims, oads = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            selected = restriction.read_command(command['restriction'])
            slot = oads.get(_bytes(asdict(selected.oad.identity)))
            body, receipt = _restriction_event(self._wire_key, command, history[-1], selected, slot)
            self._persist(claim, body, receipt, None, None, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    @staticmethod
    def _restriction_command(request, governance, selected):
        _need(_request(request) and request.expected_watermark is not None
              and a._ref(governance, a.AUTHORIZATION, a.GOVERNANCE), 'restriction-original-request')
        _need(restriction.valid(selected), 'restriction-command')
        return {'request': asdict(request), 'governance': asdict(governance), 'restriction': asdict(selected)}

    def recover_restriction(self, request, *, checkpoint, original_governance, selected):
        command = self._restriction_command(request, original_governance, selected)
        return self._recover_command(command, checkpoint, 'oad-restriction')

    def supersede_oad(self, request, *, checkpoint, expected_request, assignment_expected,
                      assignment_observed, expected_successor, observed_successor):
        _need(_request(expected_request) and expected_request == request, 'request-observation-drift')
        _need(restriction.valid_successor(expected_successor) and restriction.valid_successor(observed_successor)
              and expected_successor == observed_successor, 'successor-selection')
        assignment = a.select_assignment(expected_successor.boundary, assignment_expected, assignment_observed)
        _need(assignment.key is not None, assignment.reason)
        _need(assignment.key == self.key, 'store-allocation-mismatch')
        command = self._successor_command(request, assignment_expected.governance, expected_successor)
        claim = _claim(self._wire_key, command['request'], 'oad-successor')
        with self._transaction(write=True):
            history, _, _, claims, oads = self._checked_history()
            self._known_checkpoint(history, checkpoint)
            if claim in claims:
                old_command, receipt = claims[claim]
                _need(_bytes(command) == _bytes(old_command), 'request-payload-conflict')
                return replace(receipt, historical_retry=True)
            _need(len(history) <= MAX_EVENTS, 'history-budget')
            selected = restriction.read_successor(command['oad_successor'])
            slot = oads.get(_bytes(asdict(selected.oad.identity)))
            successor = oads.get(_bytes(asdict(selected.successor.identity)))
            body, receipt = _successor_event(self._wire_key, command, history[-1], selected, slot, successor)
            self._persist(claim, body, receipt, None, None, history[-1])
        self._observed_checkpoint = receipt.checkpoint
        return receipt

    @staticmethod
    def _successor_command(request, governance, selected):
        _need(_request(request) and request.expected_watermark is not None
              and a._ref(governance, a.AUTHORIZATION, a.GOVERNANCE), 'successor-original-request')
        _need(restriction.valid_successor(selected), 'successor-command')
        return {'request': asdict(request), 'governance': asdict(governance), 'oad_successor': asdict(selected)}

    def recover_successor(self, request, *, checkpoint, original_governance, selected):
        command = self._successor_command(request, original_governance, selected)
        return self._recover_command(command, checkpoint, 'oad-successor')

    def read_oad_disposition(self, ref):
        """Read the exact OAD's own disposition as of one checked local snapshot."""
        _need(a._ref(ref, a.AUTHORIZATION, a.OAD), 'oad-reference')
        with self._transaction(write=False):
            history, _, _, _, oads = self._checked_history()
            slot = oads.get(_bytes(asdict(ref.identity)))
            cut = history[-1].digest
            if slot is None:
                return restriction.LocalDisposition('unknown', cut, None)
            _need(slot.ref == ref, 'oad-reference-mismatch')
            state = 'restricted' if slot.restricted else 'superseded' if slot.superseded else 'no-local-restriction'
            return restriction.LocalDisposition(state, cut, slot.watermark.digest)

    def check_oad_use(self, use, *, expected_observation, observed):
        """Compare a proposed use against one complete owner-local snapshot."""
        if not consumer.valid_use(use):
            return consumer.Result('unresolved', 'typed-oad-use')
        if (not consumer.valid_observation(expected_observation, use)
                or not consumer.valid_observation(observed, use)
                or observed != expected_observation):
            return consumer.Result('unresolved', 'use-observation')
        with self._transaction(write=False):
            history, _, _, _, oads = self._checked_history()
            cut = history[-1].digest
            slot = oads.get(_bytes(asdict(use.oad.identity)))
            if slot is None:
                return consumer.Result('unresolved', 'unknown-oad', cut)
            if slot.ref != use.oad or slot.boundary != use.boundary:
                return consumer.Result('blocked', 'oad-use-mismatch', cut)
            if slot.restricted or slot.superseded:
                reason = 'oad-restricted' if slot.restricted else 'oad-superseded'
                return consumer.Result('blocked', reason, cut)
            authorization = slot.authorization
            if authorization is None:
                return consumer.Result('blocked', 'oad-outcome-not-authorized', cut)
            if authorization.actor != use.actor or authorization.payload_digest != use.payload_digest:
                return consumer.Result('blocked', 'oad-use-mismatch', cut)
            if use.handling_policy is not None and use.handling_policy != authorization.policy:
                return consumer.Result('unresolved', 'oad-handling-policy-mismatch', cut)
            committed_subjects = tuple(item.subject for item in authorization.current_inputs)
            if not set(use.required_current_subjects).issubset(committed_subjects):
                return consumer.Result('unresolved', 'oad-required-current-input', cut)
            if tuple(item.subject for item in observed.current) != committed_subjects:
                return consumer.Result('unresolved', 'oad-current-input-selection', cut)
            committed_handling = tuple(ref for ref in committed_subjects if ref.kind == consumer.HANDLING)
            selected_handling = tuple(ref for ref in use.required_current_subjects if ref.kind == consumer.HANDLING)
            if use.handling_policy is not None:
                applicability = observed.handling_applicability
                if applicability is None or applicability.outcome != 'required':
                    return consumer.Result('unresolved', 'oad-handling-applicability', cut)
                if selected_handling != (applicability.handling,):
                    return consumer.Result('unresolved', 'oad-handling-applicability-selection', cut)
            if committed_handling or selected_handling or use.handling_purpose is not None:
                if len(selected_handling) != 1 or selected_handling != committed_handling:
                    return consumer.Result('unresolved', 'oad-handling-selection', cut)
                handling = observed.handling
                if handling is None or handling.current.subject != selected_handling[0]:
                    return consumer.Result('unresolved', 'oad-handling-observation', cut)
                if handling.outcome == 'denied':
                    return consumer.Result('blocked', 'oad-handling-denied', cut)
                if handling.outcome != 'allowed':
                    return consumer.Result('unresolved', 'oad-handling-unresolved', cut)
            return consumer.Result('revalidated', 'oad-local-use-check-only', cut)

    def _persist(self, claim, body, receipt, grant_key, reservation_id, previous):
        db = self.connection
        db.execute('INSERT INTO main.approval_events VALUES (?,?,?)',
                   (receipt.checkpoint.sequence, claim, body))
        if grant_key is not None:
            db.execute('''INSERT INTO main.approval_grant_current VALUES (?,?)
                ON CONFLICT(grant_key) DO UPDATE SET event=excluded.event''', (grant_key, receipt.watermark))
            db.execute('''INSERT INTO main.approval_reservation_current VALUES (?,?)
                ON CONFLICT(reservation) DO UPDATE SET event=excluded.event''',
                       (reservation_id, receipt.watermark))
        db.execute("INSERT INTO main.approval_publication VALUES (?, 'pending')",
                   (receipt.publication,))
        if receipt.expected_audit is not None:
            db.execute("INSERT INTO main.approval_publication VALUES (?, 'pending')",
                       (receipt.expected_audit,))
        updated = db.execute('UPDATE main.approval_meta SET cut=? WHERE allocation=? AND cut=?',
                             (receipt.checkpoint.digest, _bytes(self._wire_key), previous.digest))
        _need(updated.rowcount == 1 and self._history()[0][-1] == receipt.checkpoint, 'commit-cut')

    def _original_command(self, request, reservation, original_maximum_uses, original_governance):
        _need(_request(request) and a._reservation(reservation) and reservation.key == self.key
              and reservation.disposition == 'reserved', 'historical-request')
        _need(type(original_maximum_uses) is int and 0 <= original_maximum_uses <= MAX_EVENTS
              and a._ref(original_governance, a.AUTHORIZATION, a.GOVERNANCE), 'historical-grant-or-governance')
        return {
            'request': asdict(request),
            'reservation': asdict(reservation),
            'maximum_uses': original_maximum_uses,
            'governance': asdict(original_governance),
        }

    def recover(self, request, reservation, *, checkpoint, original_maximum_uses, original_governance):
        """Retrieve an original reservation using its immutable inputs and an independent local cut."""
        command = self._original_command(request, reservation, original_maximum_uses, original_governance)
        return self._recover_command(command, checkpoint, 'reserve')

    def recover_consumption(self, request, reservation, *, checkpoint, original_maximum_uses,
                            original_governance, authorization, successor, reservation_watermark):
        """Retrieve the original OAD result and obligations without retaking its use."""
        command = self._original_command(request, reservation, original_maximum_uses, original_governance)
        command = self._consumption_fields(
            command, request, reservation, authorization, successor, reservation_watermark,
        )
        return self._recover_command(command, checkpoint, 'oad')

    def recover_release(self, request, reservation, *, checkpoint, original_maximum_uses, original_governance,
                        decision, successor, reservation_watermark):
        """Retrieve a committed release using the original request and local history cut."""
        command = self._original_command(request, reservation, original_maximum_uses, original_governance)
        command = self._release_fields(command, decision, successor, reservation_watermark)
        return self._recover_command(command, checkpoint, 'release')

    def recover_nonpositive(self, request, reservation, *, checkpoint, original_maximum_uses,
                            original_governance, decision):
        _need(n.valid(decision), 'nonpositive-history-inputs')
        command = self._original_command(request, reservation, original_maximum_uses, original_governance)
        return self._recover_command(command | {'nonpositive': asdict(decision)}, checkpoint, 'oad')

    def _recover_command(self, command, checkpoint, kind):
        claim = _claim(self._wire_key, command['request'], kind)
        with self._transaction(write=False):
            history, _, _, claims, _ = self._checked_history()
            _need(_valid_checkpoint(checkpoint) and history[-1] == checkpoint,
                  'independent-recovery-checkpoint')
            _need(claim in claims, 'unknown-request')
            original, receipt = claims[claim]
            _need(_bytes(command) == _bytes(original), 'request-payload-conflict')
            return replace(receipt, historical_retry=True)
