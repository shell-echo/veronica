"""Unissued BP03-local journal mechanics. No authentication, disclosure or OAD issuance."""
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import importlib.util
from pathlib import Path
import sqlite3
import unicodedata

ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('_oad_local_launcher', ROOT / 'run.py')
launcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher)
_b = launcher.binding()
c = launcher.load_checked('_oad_local_json', launcher.REPO / 'spec/contract/candidates/identity_v1/validate.py', _b['codec_sha256'])
Rejection = c.Rejection
AUTHORITY = 'BP03 Authorization Authority'
ENCODING = 'veronica-oad-local-cut-jcs-v1'


def need(value, code):
    if not value:
        raise Rejection('oad-local-source', code)


def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def validators():
    schema = c.parse_json(launcher.checked(ROOT / 'local.schema.json'))
    c.Draft202012Validator.check_schema(schema)
    registry = c.Registry(retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema))
    return {kind: c.Draft202012Validator({'$ref': schema['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in ('Ref', 'Command', 'Cut')}


def scalar_domain(value):
    if type(value) is str:
        need(value == unicodedata.normalize('NFC', value), 'noncanonical-unicode')
    elif type(value) is dict:
        for k, v in value.items():
            scalar_domain(k)
            scalar_domain(v)
    elif type(value) is list:
        for v in value:
            scalar_domain(v)
    elif value is not None:
        need(type(value) is int, 'integer-domain')


def encode(kind, value):
    c.json_value(value)
    scalar_domain(value)
    need(kind in validators(), 'kind')
    need(not list(validators()[kind].iter_errors(value)), 'schema')
    return c.canonical_json(value)


def decode(kind, raw):
    need(type(raw) is bytes, 'bytes-required')
    value = c.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def empty(context):
    result = dict(encoding=ENCODING, authority=AUTHORITY, context_digest=context, events=[])
    encode('Cut', result)
    return result


def version_key(ref):
    return tuple(ref['identity'][k] for k in ('space', 'namespace_owner', 'local_identity', 'revision'))


def replay(cut):
    """Validate the full bounded local history; no interpretation of native OAD outcome."""
    encode('Cut', cut)
    # Hash canonical event prefixes incrementally. The closed cut's events array
    # is last in JCS order; derive its prefix using the existing encoder and
    # verify the final bytes' digest, rather than introducing another codec.
    empty_raw = encode('Cut', empty(cut['context_digest']))
    need(empty_raw.endswith(b'[]}'), 'canonical-cut-layout')
    prefix_hash = hashlib.sha256(empty_raw[:-2])
    refs, restricted, successors, requests = {}, set(), {}, set()
    for index, event in enumerate(cut['events'], 1):
        q = event['request']
        need(event['sequence'] == index, 'sequence')
        need(q['context_digest'] == cut['context_digest'], 'context')
        closed_prefix = prefix_hash.copy()
        closed_prefix.update(b']}')
        need(q['expected_cut'] == 'sha256:' + closed_prefix.hexdigest(), 'predecessor-cut')
        need(q['idempotency'] not in requests, 'duplicate-idempotency')
        requests.add(q['idempotency'])
        need(event['request_digest'] == digest(c.canonical_json(q)), 'request-digest')
        base = {k: event[k] for k in ('sequence', 'request', 'request_digest')}
        need(event['intent']['event_digest'] == digest(c.canonical_json(base)), 'intent-binding')
        need(event['expected_audit']['event_digest'] == digest(c.canonical_json(base)), 'audit-obligation-binding')
        target, successor = q['target'], q['successor']
        key = version_key(target)
        need(key not in refs or refs[key] == target, 'reference-rebind')
        if q['action'] == 'register':
            need(key not in refs, 'already-registered')
            need(not any(k[:3] == key[:3] for k in refs), 'unrelated-version')
            refs[key] = target
        else:
            need(key in refs, 'unknown-target')
            if q['action'] == 'restrict':
                restricted.add(key)
            else:
                next_key = version_key(successor)
                need(key not in successors, 'competing-successor')
                need(next_key not in refs, 'successor-reuse-or-cycle')
                need(not any(k[:3] == next_key[:3] for k in refs) or key[:3] == next_key[:3], 'successor-identity-conflict')
                refs[next_key] = successor
                successors[key] = next_key
        if index > 1:
            prefix_hash.update(b',')
        prefix_hash.update(c.canonical_json(event))
    prefix_hash.update(b']}')
    need('sha256:' + prefix_hash.hexdigest() == digest(c.canonical_json(cut)), 'canonical-cut-digest')
    return refs, restricted, successors


@dataclass(frozen=True)
class LocalDisposition:
    disposition: str
    cut_digest: str


def verify_cut(raw, *, expected_context, expected_cut, requested):
    """Expected cut must be independently supplied; equality does not authenticate it."""
    cut = decode('Cut', raw)
    encode('Ref', requested)
    need(cut['context_digest'] == expected_context, 'context')
    need(digest(raw) == expected_cut, 'cut-mismatch')
    refs, restricted, successors = replay(cut)
    key = version_key(requested)
    need(key not in refs or refs[key] == requested, 'requested-reference-rebind')
    state = ('unknown' if key not in refs else 'restricted' if key in restricted else
             'superseded' if key in successors else 'no-local-restriction')
    return LocalDisposition(state, expected_cut)


class LocalStore:
    """Owner-internal SQLite adapter; connection is an exclusively assigned storage resource.

    No connection, path or SQL object appears in the normalized source encoding.
    The caller owns connection lifetime and actual authority/authentication boundaries.
    """
    def __init__(self, connection, context_digest, *, create=False):
        need(type(connection) is sqlite3.Connection, 'connection')
        need(connection.isolation_level is None and not connection.in_transaction, 'connection-transaction')
        empty(context_digest)
        self.connection, self.context = connection, context_digest
        connection.execute('PRAGMA main.synchronous=FULL')
        if create:
            with self.transaction(write=True):
                need(not connection.execute('SELECT name FROM main.sqlite_master').fetchall(), 'foreign-database')
                connection.execute('CREATE TABLE main.local_meta (context TEXT NOT NULL, encoding TEXT NOT NULL, sequence INTEGER NOT NULL, cut_digest TEXT NOT NULL)')
                connection.execute('CREATE TABLE main.local_events (sequence INTEGER PRIMARY KEY, request_id TEXT NOT NULL UNIQUE, event BLOB NOT NULL)')
                connection.execute('INSERT INTO main.local_meta VALUES (?, ?, ?, ?)',
                                   (self.context, ENCODING, 0, digest(encode('Cut', empty(self.context)))))
        self.snapshot()

    @contextmanager
    def transaction(self, *, write=False):
        db = self.connection
        need(db.isolation_level is None and not db.in_transaction, 'connection-transaction')
        need(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'unsafe-read-isolation')
        need(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'unsafe-synchronous')
        mode = db.execute('PRAGMA main.journal_mode').fetchone()[0]
        main = next(row for row in db.execute('PRAGMA database_list') if row[1] == 'main')
        need(mode in ('delete', 'truncate', 'persist', 'wal') or
             (mode == 'memory' and main[2] == ''), 'unsafe-journal-mode')
        db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            yield
            db.execute('COMMIT')
        except BaseException:
            if db.in_transaction:
                db.execute('ROLLBACK')
            raise

    def _snapshot(self):
        db = self.connection
        metadata = db.execute('SELECT context, encoding, sequence, cut_digest FROM main.local_meta').fetchall()
        need(len(metadata) == 1 and metadata[0][:2] == (self.context, ENCODING), 'store-context')
        last_sequence, committed_cut = metadata[0][2:]
        count, size = db.execute('SELECT COUNT(*), COALESCE(SUM(length(event)), 0) FROM main.local_events').fetchone()
        need(count <= 64 and size <= 65536, 'store-budget')
        cut = empty(self.context)
        for index, request_id, raw in db.execute('SELECT sequence, request_id, event FROM main.local_events ORDER BY sequence'):
            need(type(raw) is bytes, 'event-bytes')
            event = c.parse_json(raw)
            need(type(event) is dict and type(event.get('request')) is dict, 'stored-event-shape')
            need(c.canonical_json(event) == raw and event.get('sequence') == index and
                 event.get('request', {}).get('idempotency') == request_id, 'stored-event-binding')
            cut['events'].append(event)
        replay(cut)
        raw = encode('Cut', cut)
        need(type(last_sequence) is int and last_sequence == len(cut['events']) and committed_cut == digest(raw), 'committed-cut-anchor')
        return raw

    def snapshot(self):
        with self.transaction():
            return self._snapshot()

    def apply(self, command_raw):
        q = decode('Command', command_raw)
        need(q['context_digest'] == self.context, 'context')
        with self.transaction(write=True):
            current = self._snapshot()
            cut = decode('Cut', current)
            for i, event in enumerate(cut['events']):
                if event['request']['idempotency'] == q['idempotency']:
                    need(event['request'] == q, 'idempotency-conflict')
                    cut['events'] = cut['events'][:i + 1]
                    return encode('Cut', cut)  # Historical receipt only; never restores current eligibility.
            need(q['expected_cut'] == digest(current), 'predecessor-cut')
            event = dict(sequence=len(cut['events']) + 1, request=q, request_digest=digest(command_raw))
            event_digest = digest(c.canonical_json(event))
            event['intent'] = dict(event_digest=event_digest, state='unsent')
            event['expected_audit'] = dict(event_digest=event_digest, destination_authority='Audit Append Authority', state='pending')
            cut['events'].append(event)
            replay(cut)
            candidate = encode('Cut', cut)  # Full cut budget checked before any state change.
            self.connection.execute('INSERT INTO main.local_events VALUES (?, ?, ?)',
                                    (event['sequence'], q['idempotency'], c.canonical_json(event)))
            updated = self.connection.execute('UPDATE main.local_meta SET sequence=?, cut_digest=? WHERE cut_digest=?',
                                              (event['sequence'], digest(candidate), digest(current)))
            need(updated.rowcount == 1, 'committed-cut-comparison')
            return candidate

    def check_current(self, candidate_raw, requested):
        with self.transaction():
            actual = self._snapshot()
            return verify_cut(candidate_raw, expected_context=self.context,
                              expected_cut=digest(actual), requested=requested)

    def read_current(self, requested):
        """Internal exact-Ref query, not an authenticated or lawful A/B response."""
        requested = decode('Ref', encode('Ref', requested))
        with self.transaction():
            actual = self._snapshot()
            return verify_cut(actual, expected_context=self.context,
                              expected_cut=digest(actual), requested=requested)
