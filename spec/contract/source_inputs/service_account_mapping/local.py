"""Finite Lineage-owner local mapping journal; never reader authentication."""
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import importlib.util
import os
from pathlib import Path
import sqlite3
import unicodedata

ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('_mapping_launcher', ROOT / 'run.py')
launcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher)
helper = launcher.helpers()
c = helper.load_checked('_mapping_codec', launcher.REPO / 'spec/contract/candidates/identity_v1/validate.py', launcher.EXPECTED['codec_sha256'])
Rejection = c.Rejection
AUTHORITY = 'Lineage Authority'
ENCODING = 'veronica-service-account-local-cut-jcs-v1'


def need(value, code):
    if not value:
        raise Rejection('local-service-account-mapping', code)


def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def validators():
    schema = c.parse_json(helper.checked(ROOT / 'local.schema.json'))
    c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema))
    return {kind: c.Draft202012Validator({'$ref': schema['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in ('Context', 'Selector', 'Binding', 'Command', 'Cut')}


def canonical_domain(value):
    if type(value) is str:
        need(value == unicodedata.normalize('NFC', value), 'noncanonical-unicode')
        need(not any(unicodedata.category(char) == 'Cc' for char in value), 'control-character')
    elif type(value) is dict:
        for k, v in value.items():
            canonical_domain(k)
            canonical_domain(v)
    elif type(value) is list:
        for v in value:
            canonical_domain(v)
    elif value is not None:
        need(type(value) is int, 'integer-domain')


def encode(kind, value):
    c.json_value(value)
    canonical_domain(value)
    need(kind in validators() and not list(validators()[kind].iter_errors(value)), 'schema')
    return c.canonical_json(value)


def decode(kind, raw):
    need(type(raw) is bytes, 'bytes-required')
    value = c.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def empty(context):
    value = dict(encoding=ENCODING, authority=AUTHORITY, context=context, events=[])
    encode('Cut', value)
    return value


def replay(cut):
    """At most one recorded mapping and one reduction-only restriction."""
    encode('Cut', cut)
    prefix = empty(cut['context'])
    binding, restricted, ids = None, False, set()
    for sequence, event in enumerate(cut['events'], 1):
        q = event['request']
        need(event['sequence'] == sequence and q['binding']['context'] == cut['context'], 'context-sequence')
        need(q['expected_cut'] == digest(encode('Cut', prefix)), 'predecessor-cut')
        need(q['idempotency'] not in ids, 'duplicate-idempotency')
        ids.add(q['idempotency'])
        need(event['request_digest'] == digest(encode('Command', q)), 'request-digest')
        base = dict(sequence=sequence, request=q, request_digest=event['request_digest'])
        need(event['intent']['event_digest'] == digest(c.canonical_json(base)), 'publication-binding')
        if q['action'] == 'record':
            need(binding is None and sequence == 1, 'mapping-already-recorded')
            binding = q['binding']
        else:
            need(binding is not None and not restricted and q['binding'] == binding, 'restriction-binding')
            restricted = True
        prefix['events'].append(event)
    return binding, restricted


@dataclass(frozen=True)
class LocalMatch:
    disposition: str
    cut_digest: str


def verify_cut(raw, *, expected_context, expected_cut, selector):
    """Independent expected cut is mandatory; a digest match is not source trust."""
    cut = decode('Cut', raw)
    expected_context = decode('Context', encode('Context', expected_context))
    selector = decode('Selector', encode('Selector', selector))
    need(cut['context'] == expected_context, 'context')
    need(digest(raw) == expected_cut, 'cut-mismatch')
    binding, restricted = replay(cut)
    state = ('unrecorded' if binding is None else 'restricted' if restricted else
             'mapping-mismatch' if binding['selector'] != selector else 'local-binding-match')
    return LocalMatch(state, expected_cut)


class MappingStorage:
    """One independently selected owner root; context allocations never choose a database."""
    def __init__(self, connection, *, create=False):
        need(type(connection) is sqlite3.Connection and connection.isolation_level is None
             and not connection.in_transaction, 'connection')
        self._connection = connection
        self._owner_pid = os.getpid()
        if create:
            with self.transaction(write=True):
                need(not connection.execute('SELECT name FROM main.sqlite_master').fetchall(), 'foreign-database')
                connection.execute('CREATE TABLE main.mapping_meta (context BLOB PRIMARY KEY NOT NULL, sequence INTEGER NOT NULL, cut_digest TEXT NOT NULL)')
                connection.execute('CREATE TABLE main.mapping_events (context BLOB NOT NULL, sequence INTEGER NOT NULL, request_id TEXT NOT NULL, event BLOB NOT NULL, PRIMARY KEY (context, sequence), UNIQUE (context, request_id))')

    @property
    def connection(self):
        self._check_process()
        return self._connection

    def _check_process(self):
        need(os.getpid() == self._owner_pid, 'owner-process')

    def allocate(self, context):
        store = MappingStore(self, context)
        with self.transaction(write=True):
            db = self._connection
            if not db.execute('SELECT context FROM main.mapping_meta WHERE context=?', (store._context_raw,)).fetchall():
                db.execute('INSERT INTO main.mapping_meta VALUES (?, 0, ?)',
                           (store._context_raw, digest(encode('Cut', empty(store.context)))))
            store._snapshot()  # Validate the allocation and all existing members before commit.
        return store

    def open(self, context):
        store = MappingStore(self, context)
        store.snapshot()  # Missing allocations fail; opening never creates or repairs one.
        return store

    @contextmanager
    def transaction(self, *, write=False):
        self._check_process()
        db = self._connection
        need(db.isolation_level is None and not db.in_transaction, 'connection-transaction')
        need(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'unsafe-isolation')
        need(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'unsafe-synchronous')
        mode = db.execute('PRAGMA main.journal_mode').fetchone()[0]
        main = next(row for row in db.execute('PRAGMA database_list') if row[1] == 'main')
        need(mode in ('delete', 'truncate', 'persist', 'wal') or
             (mode == 'memory' and main[2] == ''), 'unsafe-journal')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            yield
            self._check_process()
            db.execute('COMMIT')
        except BaseException:
            if os.getpid() == self._owner_pid and db.in_transaction:
                db.execute('ROLLBACK')
            raise


class MappingStore:
    """One context journal in its selected owner root; obtain via allocate/open."""
    def __init__(self, storage, context):
        need(type(storage) is MappingStorage, 'owner-storage-required')
        self._context_raw = encode('Context', context)
        self._storage = storage

    @property
    def context(self):
        return decode('Context', self._context_raw)

    @property
    def connection(self):
        self._storage._check_process()
        return self._storage._connection

    def transaction(self, *, write=False):
        return self._storage.transaction(write=write)

    def _snapshot(self):
        db = self._storage._connection
        meta = db.execute('SELECT context, sequence, cut_digest FROM main.mapping_meta WHERE context=?', (self._context_raw,)).fetchall()
        need(len(meta) == 1 and meta[0][0] == encode('Context', self.context), 'store-context')
        count, size = db.execute('SELECT COUNT(*), COALESCE(SUM(length(event)),0) FROM main.mapping_events WHERE context=?', (self._context_raw,)).fetchone()
        need(count <= 2 and size <= 65536, 'store-budget')
        cut = empty(self.context)
        for index, request_id, raw in db.execute('SELECT sequence, request_id, event FROM main.mapping_events WHERE context=? ORDER BY sequence', (self._context_raw,)):
            need(type(raw) is bytes, 'event-bytes')
            event = c.parse_json(raw)
            need(type(event) is dict and type(event.get('request')) is dict, 'stored-shape')
            need(c.canonical_json(event) == raw and event.get('sequence') == index
                 and event['request'].get('idempotency') == request_id, 'stored-binding')
            cut['events'].append(event)
        replay(cut)
        raw = encode('Cut', cut)
        need(type(meta[0][1]) is int and meta[0][1] == count and meta[0][2] == digest(raw), 'committed-anchor')
        return raw

    def snapshot(self):
        with self.transaction():
            return self._snapshot()

    def apply(self, command_raw):
        q = decode('Command', command_raw)
        need(q['binding']['context'] == self.context, 'context')
        with self.transaction(write=True):
            raw = self._snapshot()
            cut = decode('Cut', raw)
            for index, event in enumerate(cut['events']):
                if event['request']['idempotency'] == q['idempotency']:
                    need(event['request'] == q, 'idempotency-conflict')
                    cut['events'] = cut['events'][:index + 1]
                    return encode('Cut', cut)  # Historical receipt; cannot restore the current mapping.
            need(q['expected_cut'] == digest(raw), 'predecessor-cut')
            event = dict(sequence=len(cut['events']) + 1, request=q, request_digest=digest(command_raw))
            event['intent'] = dict(event_digest=digest(c.canonical_json(event)), state='unsent')
            cut['events'].append(event)
            replay(cut)
            result = encode('Cut', cut)
            self._storage._connection.execute('INSERT INTO main.mapping_events VALUES (?, ?, ?, ?)',
                                    (self._context_raw, event['sequence'], q['idempotency'], c.canonical_json(event)))
            changed = self._storage._connection.execute('UPDATE main.mapping_meta SET sequence=?, cut_digest=? WHERE context=? AND cut_digest=?',
                                              (event['sequence'], digest(result), self._context_raw, digest(raw)))
            need(changed.rowcount == 1, 'current-comparison')
            need(self._snapshot() == result, 'committed-members')
            return result

    def read_current(self, expected_binding, *, expected_storage, candidate_raw=None):
        """Require the independently selected live owner root and complete binding."""
        expected = decode('Binding', encode('Binding', expected_binding))
        need(type(expected_storage) is MappingStorage and self._storage is expected_storage, 'request-owner-root')
        need(expected['context'] == self.context, 'request-context')
        with self.transaction():
            actual = self._snapshot()
            return verify_cut(actual if candidate_raw is None else candidate_raw,
                              expected_context=expected['context'], expected_cut=digest(actual), selector=expected['selector'])
