"""Finite owner-local issuance and recovery for one Provider definition key."""

from contextlib import contextmanager
from dataclasses import dataclass, field, replace
import json
import re
import sqlite3

import provider


AUTHORITY = 'Provider Lifecycle Authority'
KIND = 'ProviderDefinitionRef'
PROFILE = 'provider-definition-issuance-local-v1'
MAX_REVISIONS = 32
MAX_FACT_BYTES = 65_536
STATE_TABLES = frozenset({'definition_store', 'definition_claim', 'definition_revisions',
                          'definition_current', 'definition_requests', 'definition_publication'})


@dataclass(frozen=True)
class Head:
    revision: str
    event_digest: str


@dataclass(frozen=True)
class Receipt:
    head: Head
    fact_digest: str
    request: str
    publication_intent: str
    historical_retry: bool = False
    unresolved: bool = field(default=True, init=False)
    usable: bool = field(default=False, init=False)


def _text(value):
    return provider._text(value) and '\0' not in value and len(value.encode('utf-8')) <= 800


def _digest(value):
    return type(value) is str and re.fullmatch(r'sha256:[a-f0-9]{64}', value) is not None


def _check_head(head):
    provider.need(head is None or (
        type(head) is Head and _text(head.revision) and _digest(head.event_digest)
    ), 'definition-head')


def _encode_definition(value):
    provider.need(type(value) is dict and value.get('kind') == KIND, 'definition-kind')
    provider.need(set(value) == {'kind', 'issuer', 'allocation', 'identity', 'lineage',
                                'scope', 'payload', 'payload_digest'}, 'definition-fields')
    provider.need(type(value['scope']) is dict and set(value['scope']) == {'purpose', 'visibility'}
                  and all(_text(item) for item in value['scope'].values()), 'definition-scope')
    provider.need(type(value['payload']) is dict and set(value['payload']) == {'name', 'scope'}
                  and all(_text(item) for item in value['payload'].values()), 'definition-payload')
    provider.need(provider._identity(value['identity'], True)
                  and all(_text(item) for item in value['identity'].values()), 'definition-identity')
    raw = provider.encode(value)
    provider.need(len(raw) <= MAX_FACT_BYTES, 'definition-size')
    return raw


def _receipt(profile, key, fact, raw, request, context_digest, previous):
    fact_digest = provider.digest(raw)
    revision = fact['identity']['revision']
    event = provider.digest(provider.canonical({
        'profile': profile,
        'key': json.loads(key),
        'revision': revision,
        'fact_digest': fact_digest,
        'request': request,
        'context_digest': context_digest,
        'previous': None if previous is None else {
            'revision': previous.revision, 'event_digest': previous.event_digest,
        },
    }))
    return Receipt(Head(revision, event), fact_digest, request, event)


class _LocalIssuanceStore:
    """Maintain one Provider fact key using the existing owner-local journal format."""

    def __init__(self, connection, expected_key, *, create=False):
        provider.need(type(connection) is sqlite3.Connection, 'definition-connection')
        provider.need(type(create) is bool, 'definition-create')
        provider.need(type(expected_key) is dict
                      and set(expected_key) == {'kind', 'authority', 'allocation', 'identity'}
                      and expected_key['kind'] == self._kind and expected_key['authority'] == AUTHORITY,
                      'definition-writer-key')
        for value in (expected_key['allocation'], expected_key['identity']):
            provider.need(provider._identity(value)
                          and value['namespace_owner'] == AUTHORITY
                          and all(_text(item) for item in value.values()), 'definition-writer-key')
        self.connection = connection
        self._key = provider.canonical(expected_key)
        with self._transaction(write=create):
            if create:
                self._initialize()
            self._snapshot()

    @contextmanager
    def _transaction(self, *, write):
        db = self.connection
        provider.need(db.isolation_level is None and not db.in_transaction, 'definition-transaction')
        provider.need(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'definition-isolation')
        provider.need(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3),
                      'definition-synchronous')
        mode = db.execute('PRAGMA main.journal_mode').fetchone()[0]
        main_file = next(row[2] for row in db.execute('PRAGMA database_list') if row[1] == 'main')
        provider.need(mode in ('delete', 'truncate', 'persist', 'wal')
                      or (mode == 'memory' and not main_file), 'definition-journal')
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
        provider.need(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(),
                      'definition-nonempty-store')
        db.execute('CREATE TABLE main.definition_store (key BLOB NOT NULL PRIMARY KEY)')
        db.execute('CREATE TABLE main.definition_claim (key BLOB NOT NULL PRIMARY KEY)')
        db.execute('''CREATE TABLE main.definition_revisions (
            sequence INTEGER PRIMARY KEY, revision TEXT NOT NULL UNIQUE, fact BLOB NOT NULL,
            request TEXT NOT NULL, context_digest TEXT NOT NULL, previous TEXT,
            event TEXT NOT NULL UNIQUE
        )''')
        db.execute('''CREATE TABLE main.definition_current (
            slot INTEGER PRIMARY KEY CHECK (slot = 1), event TEXT NOT NULL
        )''')
        db.execute('''CREATE TABLE main.definition_requests (
            request TEXT NOT NULL PRIMARY KEY, event TEXT NOT NULL UNIQUE
        )''')
        db.execute('''CREATE TABLE main.definition_publication (
            event TEXT NOT NULL PRIMARY KEY, state TEXT NOT NULL CHECK (state = 'pending')
        )''')
        db.execute('INSERT INTO main.definition_store VALUES (?)', (self._store_binding(),))

    def _store_binding(self):
        return self._key

    def _snapshot(self):
        db = self.connection
        table_names = frozenset(name for (name,) in db.execute(
            "SELECT name FROM main.sqlite_master WHERE type = 'table'"
        ))
        provider.need(table_names == STATE_TABLES, 'definition-store-tables')
        provider.need(db.execute('SELECT key FROM main.definition_store LIMIT 2').fetchall()
                      == [(self._store_binding(),)], 'definition-store-key')
        provider.need(not db.execute('''SELECT 1 FROM main.definition_revisions
            WHERE typeof(fact) <> 'blob' OR length(fact) > ? LIMIT 1
        ''', (MAX_FACT_BYTES,)).fetchone(), 'definition-stored-fact-size')
        versions = db.execute('''SELECT sequence, revision, fact, request, context_digest,
            previous, event FROM main.definition_revisions ORDER BY sequence LIMIT ?
        ''', (MAX_REVISIONS + 1,)).fetchall()
        provider.need(len(versions) <= MAX_REVISIONS, 'definition-history-limit')
        receipts = {}
        publications = []
        head = None
        previous_fact = None
        for ordinal, (sequence, revision, raw, request, context_digest, previous, event) in enumerate(versions, 1):
            provider.need(sequence == ordinal and _text(request) and _digest(context_digest)
                          and request not in receipts, 'definition-history-request')
            fact = self._checked_fact(raw)
            provider.need(fact['identity']['revision'] == revision, 'definition-history-fact')
            provider.need(previous == (None if head is None else head.event_digest),
                          'definition-history-predecessor')
            if previous_fact is not None:
                self._check_scope(previous_fact, fact)
            receipt = _receipt(self._profile, self._key, fact, raw, request, context_digest, head)
            provider.need(event == receipt.head.event_digest, 'definition-history-event')
            receipts[request] = (raw, context_digest, head, receipt)
            publications.append((event, 'pending'))
            head, previous_fact = receipt.head, fact

        claim = [(self._key,)] if versions else []
        provider.need(db.execute('SELECT key FROM main.definition_claim LIMIT 2').fetchall() == claim,
                      'definition-history-claim')
        current = [(1, head.event_digest)] if head is not None else []
        provider.need(db.execute('SELECT slot, event FROM main.definition_current LIMIT 2').fetchall()
                      == current, 'definition-history-current')
        requests = db.execute('SELECT request, event FROM main.definition_requests LIMIT ?',
                              (MAX_REVISIONS + 1,)).fetchall()
        provider.need(len(requests) == len(receipts)
                      and dict(requests) == {request: value[3].head.event_digest
                                            for request, value in receipts.items()},
                      'definition-history-disposition')
        pending = db.execute('SELECT event, state FROM main.definition_publication LIMIT ?',
                             (MAX_REVISIONS + 1,)).fetchall()
        provider.need(len(pending) == len(publications) and set(pending) == set(publications),
                      'definition-history-publication')
        return head, previous_fact, receipts

    def _checked_fact(self, raw):
        selected = json.loads(raw)
        provider.need(self._encode_fact(selected) == raw, 'definition-canonical-input')
        provider.need(_text(selected['identity']['revision']), 'definition-head')
        provider.need(provider.canonical(provider._fact_key(selected)) == self._key, 'key-drift')
        return selected

    @staticmethod
    def _replay(entry, raw, context_digest, predecessor):
        provider.need(entry[:3] == (raw, context_digest, predecessor),
                      'definition-idempotency-conflict')
        return replace(entry[3], historical_retry=True)

    def _issue(self, request, context_digest, raw, predecessor):
        _check_head(predecessor)
        provider.need(_text(request) and _digest(context_digest), 'definition-request')
        fact = self._checked_fact(raw)
        db = self.connection
        with self._transaction(write=True):
            head, previous_fact, receipts = self._snapshot()
            if request in receipts:
                return self._replay(receipts[request], raw, context_digest, predecessor)
            provider.need(predecessor == head, 'definition-predecessor-conflict')
            provider.need(len(receipts) < MAX_REVISIONS, 'definition-history-limit')
            if head is not None:
                self._check_scope(previous_fact, fact)
            receipt = _receipt(self._profile, self._key, fact, raw, request, context_digest, predecessor)
            revision = receipt.head.revision
            provider.need(all(revision != entry[3].head.revision for entry in receipts.values()),
                          'definition-revision-already-claimed')
            event = receipt.head.event_digest
            previous = None if head is None else head.event_digest
            if head is None:
                db.execute('INSERT INTO main.definition_claim VALUES (?)', (self._key,))
            db.execute('INSERT INTO main.definition_revisions VALUES (?,?,?,?,?,?,?)',
                       (len(receipts) + 1, revision, raw, request, context_digest, previous, event))
            if head is None:
                db.execute('INSERT INTO main.definition_current VALUES (1,?)', (event,))
            else:
                changed = db.execute('UPDATE main.definition_current SET event = ? WHERE slot = 1 AND event = ?',
                                     (event, previous))
                provider.need(changed.rowcount == 1, 'definition-current-cas')
            db.execute('INSERT INTO main.definition_requests VALUES (?,?)', (request, event))
            db.execute("INSERT INTO main.definition_publication VALUES (?, 'pending')", (event,))
            provider.need(self._snapshot()[0] == receipt.head, 'definition-commit-head')
            return receipt

    def _recover(self, request, context_digest, raw, predecessor, expected_head):
        _check_head(expected_head)
        provider.need(expected_head is not None, 'definition-recovery-head')
        _check_head(predecessor)
        provider.need(_text(request) and _digest(context_digest), 'definition-request')
        self._checked_fact(raw)
        with self._transaction(write=False):
            head, _, receipts = self._snapshot()
            provider.need(head == expected_head, 'definition-recovery-head')
            provider.need(request in receipts, 'definition-unknown-request')
            return self._replay(receipts[request], raw, context_digest, predecessor)


class DefinitionStore(_LocalIssuanceStore):
    """Use a connection assigned to exactly one independently selected definition key."""

    _kind = KIND
    _profile = PROFILE

    @staticmethod
    def _encode_fact(fact):
        return _encode_definition(fact)

    @staticmethod
    def _check_scope(previous, actual):
        provider.need(previous['lineage'] == actual['lineage']
                      and previous['scope'] == actual['scope']
                      and previous['payload']['scope'] == actual['payload']['scope'],
                      'definition-lineage-or-scope-conflict')

    def issue(self, request, context_digest, *, expected, actual, predecessor):
        """Compare a selected predecessor and atomically record the finite issuance."""
        expected_raw = _encode_definition(expected)
        raw = _encode_definition(actual)
        provider.need(expected_raw == raw, 'expected-actual-drift')
        return self._issue(request, context_digest, raw, predecessor)

    def recover(self, request, context_digest, *, expected, actual, predecessor, expected_head):
        """Recover an original receipt and its pending intent against a selected local head."""
        expected_raw = _encode_definition(expected)
        raw = _encode_definition(actual)
        provider.need(expected_raw == raw, 'expected-actual-drift')
        return self._recover(request, context_digest, raw, predecessor, expected_head)
