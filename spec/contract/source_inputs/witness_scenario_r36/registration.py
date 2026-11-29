"""Owner-internal synthetic registration adapter, never a lawful source service.

SQLite state is private implementation data. Independent checkpoint authenticity,
actual writer exclusion, authority and operation admission remain external inputs.
"""
from contextlib import contextmanager
from dataclasses import dataclass, field
import re
import sqlite3

import native as n

s, _ = n.relations()
c = n.n.c
PROFILE = 'scenario-registration-local-v1'
TABLES = {'scenario_meta', 'scenario_facts', 'scenario_members', 'scenario_claims',
          'scenario_requests', 'scenario_publication', 'scenario_expected_audit'}
MAX_FACTS = 8
MAX_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True)
class Checkpoint:
    key: s.AuthorityKey
    sequence: int
    digest: str


@dataclass(frozen=True)
class Outcome:
    receipt: bytes
    checkpoint: Checkpoint
    historical_retry: bool
    unresolved: bool = field(default=True, init=False)
    source_authenticated: bool = field(default=False, init=False)
    source_current: bool = field(default=False, init=False)
    read_authorized: bool = field(default=False, init=False)
    use_authorized: bool = field(default=False, init=False)
    witness_execution: bool = field(default=False, init=False)
    witness_passed: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)


@dataclass(frozen=True)
class PendingPublication:
    """Registration obligation retained in the owner-local store."""

    event: str
    registration_receipt: bytes


def need(value, code):
    s.need(value, 'scenario-registration-' + code)


def key_wire(key):
    s._key(key)
    return dict(authority=key.authority, identity={name: getattr(key.identity, name)
                for name in ('space', 'namespace_owner', 'local_identity')})


def ref_wire(ref):
    s._ref(ref)
    return dict(type=ref.type, issuer=ref.issuer, identity={name: getattr(ref.identity, name)
                for name in ('space', 'namespace_owner', 'local_identity')}, revision=ref.revision, digest=ref.digest)


def _checkpoint(key, receipts):
    raw = c.canonical_json(dict(profile=PROFILE, key=key_wire(key), receipts=[c.parse_json(raw) for raw in receipts]))
    return Checkpoint(key, len(receipts), n.n.b.digest(raw))


def _check_checkpoint(value, key):
    need(type(value) is Checkpoint and value.key == key, 'checkpoint-key')
    need(type(value.sequence) is int and 0 <= value.sequence <= MAX_FACTS, 'checkpoint-sequence')
    # Reuse the exact digest domain without accepting this dummy Ref as a fact.
    s._ref(s.Ref('WitnessScenarioRevision', key.authority, key.identity, 'checkpoint-shape', value.digest))


def _payload(key, ref, context_digest):
    s._ref(s.Ref('WitnessScenarioRevision', key.authority, key.identity, 'context-shape', context_digest))
    return c.canonical_json(dict(profile=PROFILE, action='register', key=key_wire(key),
                                 scenario=ref_wire(ref), context_digest=context_digest))


def _receipt(key, sequence, request, payload, ref):
    base = dict(profile=PROFILE, sequence=sequence, key=key_wire(key), action='register', request=request,
                payload_digest=n.n.b.digest(payload), scenario=ref_wire(ref))
    event = n.n.b.digest(c.canonical_json(base))
    return c.canonical_json(dict(base, publication=dict(event=event, state='unsent'),
                                expected_audit=dict(event=event, destination_authority='Audit Append Authority', state='pending')))


class LocalStore:
    """One exclusively assigned connection and one independently selected logical key.

    create is explicit fixture/storage allocation, never authority provisioning.
    No absent/corrupt storage is auto-reinitialized or merged with another key.
    """
    def __init__(self, connection, key, expected_checkpoint, *, create=False):
        need(type(connection) is sqlite3.Connection, 'connection')
        need(type(create) is bool, 'create-type')
        s._key(key)
        _check_checkpoint(expected_checkpoint, key)
        self.connection, self.key = connection, key
        if create:
            need(expected_checkpoint == _checkpoint(key, ()), 'nonempty-recovery-not-create')
            with self.transaction(write=True):
                need(not connection.execute('SELECT name FROM main.sqlite_master').fetchall(), 'foreign-database')
                connection.execute('CREATE TABLE main.scenario_meta (authority_key BLOB NOT NULL, sequence INTEGER NOT NULL, checkpoint TEXT NOT NULL)')
                connection.execute('CREATE TABLE main.scenario_facts (revision TEXT PRIMARY KEY, root BLOB NOT NULL)')
                connection.execute('CREATE TABLE main.scenario_members (revision TEXT NOT NULL, kind TEXT NOT NULL, ordinal INTEGER NOT NULL, raw BLOB NOT NULL, PRIMARY KEY(revision,kind,ordinal))')
                connection.execute('CREATE TABLE main.scenario_claims (revision TEXT PRIMARY KEY, digest TEXT NOT NULL)')
                connection.execute('CREATE TABLE main.scenario_requests (request_id TEXT PRIMARY KEY, sequence INTEGER UNIQUE NOT NULL, revision TEXT UNIQUE NOT NULL, payload BLOB NOT NULL, receipt BLOB NOT NULL)')
                connection.execute('CREATE TABLE main.scenario_publication (event TEXT PRIMARY KEY, receipt BLOB NOT NULL, state TEXT NOT NULL)')
                connection.execute('CREATE TABLE main.scenario_expected_audit (event TEXT PRIMARY KEY, receipt BLOB NOT NULL, destination TEXT NOT NULL, state TEXT NOT NULL)')
                connection.execute('INSERT INTO main.scenario_meta VALUES (?,?,?)',
                                   (c.canonical_json(key_wire(key)), 0, expected_checkpoint.digest))
        with self.transaction():
            checkpoint, _ = self._snapshot()
            need(checkpoint == expected_checkpoint, 'independent-recovery-checkpoint')

    @contextmanager
    def transaction(self, *, write=False):
        db = self.connection
        need(db.isolation_level is None and not db.in_transaction, 'connection-transaction')
        need(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), 'unsafe-isolation')
        need(db.execute('PRAGMA main.synchronous').fetchone()[0] in (2, 3), 'unsafe-synchronous')
        mode = db.execute('PRAGMA main.journal_mode').fetchone()[0]
        main = next(row for row in db.execute('PRAGMA database_list') if row[1] == 'main')
        need(mode in ('delete', 'truncate', 'persist', 'wal') or (mode == 'memory' and main[2] == ''), 'unsafe-journal')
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
        names = {row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
        need(names == TABLES, 'store-tables')
        # Bound persisted rows before materializing their blobs. SQL identifiers
        # here are fixed implementation constants, never source-provided text.
        limits = (
            ('scenario_meta', 1, (('authority_key', 'blob', 65536), ('sequence', 'integer', MAX_FACTS), ('checkpoint', 'text', 71))),
            ('scenario_facts', MAX_FACTS, (('revision', 'text', 800), ('root', 'blob', 65536))),
            ('scenario_members', MAX_FACTS * 79, (('revision', 'text', 800), ('kind', 'text', 6), ('ordinal', 'integer', 78), ('raw', 'blob', 65536))),
            ('scenario_claims', MAX_FACTS, (('revision', 'text', 800), ('digest', 'text', 71))),
            ('scenario_requests', MAX_FACTS, (('request_id', 'text', 800), ('sequence', 'integer', MAX_FACTS), ('revision', 'text', 800), ('payload', 'blob', 65536), ('receipt', 'blob', 65536))),
            ('scenario_publication', MAX_FACTS, (('event', 'text', 71), ('receipt', 'blob', 65536), ('state', 'text', 6))),
            ('scenario_expected_audit', MAX_FACTS, (('event', 'text', 71), ('receipt', 'blob', 65536), ('destination', 'text', 800), ('state', 'text', 7))),
        )
        for table, maximum, fields in limits:
            need(db.execute('SELECT COUNT(*) FROM main.' + table).fetchone()[0] <= maximum, 'stored-row-budget')
            for name, storage, bound in fields:
                # Non-STRICT tables accept other storage classes. length(TEXT)
                # counts characters and stops at NUL; measure actual bytes only
                # after requiring the exact storage class, before fetching values.
                condition = ('typeof(' + name + ') != ? OR ' + name + ' < 0 OR ' + name + ' > ?'
                             if storage == 'integer' else
                             'typeof(' + name + ') != ? OR length(CAST(' + name + ' AS BLOB)) > ?')
                need(db.execute('SELECT COUNT(*) FROM main.' + table + ' WHERE ' + condition,
                                (storage, bound)).fetchone()[0] == 0, 'stored-field-type-or-budget')
        meta = db.execute('SELECT authority_key,sequence,checkpoint FROM main.scenario_meta').fetchall()
        need(len(meta) == 1 and meta[0][0] == c.canonical_json(key_wire(self.key)), 'store-key')
        count, size = db.execute('SELECT COUNT(*),COALESCE(SUM(length(root)),0) FROM main.scenario_facts').fetchone()
        member_count, member_size = db.execute('SELECT COUNT(*),COALESCE(SUM(length(raw)),0) FROM main.scenario_members').fetchone()
        need(count <= MAX_FACTS and member_count <= MAX_FACTS * 79 and size + member_size <= MAX_BYTES, 'store-budget')
        facts = {}
        for revision, raw in db.execute('SELECT revision,root FROM main.scenario_facts'):
            groups = {}
            for kind in ('branch', 'row'):
                members = db.execute('SELECT ordinal,raw FROM main.scenario_members WHERE revision=? AND kind=? ORDER BY ordinal',
                                     (revision, kind)).fetchall()
                need([row[0] for row in members] == list(range(len(members))), 'member-order')
                groups[kind] = tuple(row[1] for row in members)
            root, _ = n.n._closure(raw, groups['branch'], groups['row'])
            ref = n._ref(root, raw)
            need(ref.revision == revision and ref.identity == self.key.identity, 'fact-key')
            facts[revision] = ref
        need(db.execute('SELECT COUNT(*) FROM main.scenario_members').fetchone()[0] ==
             sum(len(c.parse_json(raw)['branches']) + 15 for (raw,) in db.execute('SELECT root FROM main.scenario_facts')), 'orphan-members')
        claim_rows = db.execute('SELECT revision,digest FROM main.scenario_claims').fetchall()
        claims = dict(claim_rows)
        need(len(claim_rows) == len(claims), 'duplicate-claim')
        need(claims == {revision: ref.digest for revision, ref in facts.items()}, 'permanent-claims')
        receipts, requests = [], {}
        rows = db.execute('SELECT request_id,sequence,revision,payload,receipt FROM main.scenario_requests ORDER BY sequence').fetchall()
        need(len(rows) == len(facts), 'request-fact-cardinality')
        expected_publication, expected_audit, registered = {}, {}, set()
        for request, sequence, revision, payload, receipt in rows:
            s._text(request)
            need(request not in requests and revision not in registered, 'duplicate-request-or-version')
            registered.add(revision)
            need(type(sequence) is int and sequence == len(receipts) + 1 and revision in facts, 'request-sequence')
            value = c.parse_json(payload)
            need(type(value) is dict and 'context_digest' in value and
                 payload == _payload(self.key, facts[revision], value['context_digest']), 'request-payload')
            need(receipt == _receipt(self.key, sequence, request, payload, facts[revision]), 'historical-receipt')
            detail = c.parse_json(receipt)
            event = detail['publication']['event']
            expected_publication[event] = (receipt, 'unsent')
            expected_audit[event] = (receipt, 'Audit Append Authority', 'pending')
            receipts.append(receipt)
            requests[request] = (payload, receipt, _checkpoint(self.key, tuple(receipts)))
        publication_rows = db.execute('SELECT event,receipt,state FROM main.scenario_publication').fetchall()
        audit_rows = db.execute('SELECT event,receipt,destination,state FROM main.scenario_expected_audit').fetchall()
        actual_publication = {row[0]: row[1:] for row in publication_rows}
        actual_audit = {row[0]: row[1:] for row in audit_rows}
        need(len(publication_rows) == len(actual_publication) and len(audit_rows) == len(actual_audit), 'duplicate-obligation')
        need(actual_publication == expected_publication, 'durable-publication')
        need(actual_audit == expected_audit, 'expected-audit')
        checkpoint = _checkpoint(self.key, tuple(receipts))
        need(type(meta[0][1]) is int and meta[0][1:] == (checkpoint.sequence, checkpoint.digest), 'committed-checkpoint')
        return checkpoint, requests

    def checkpoint(self):
        """Owner-internal claim only; not an authenticated read or Scenario current."""
        with self.transaction():
            return self._snapshot()[0]

    def recover_registration(self, expected_checkpoint, request, scenario_ref, context_digest):
        """Recover an existing receipt against an independently selected store checkpoint."""
        _check_checkpoint(expected_checkpoint, self.key)
        s._text(request)
        s._ref(scenario_ref)
        need(scenario_ref.identity == self.key.identity, 'writer-key')
        payload = _payload(self.key, scenario_ref, context_digest)
        with self.transaction():
            checkpoint, requests = self._snapshot()
            need(checkpoint == expected_checkpoint, 'independent-recovery-checkpoint')
            need(request in requests, 'unknown-recovery-request')
            old_payload, receipt, historical_checkpoint = requests[request]
            need(payload == old_payload, 'idempotency-payload-conflict')
            return Outcome(receipt, historical_checkpoint, True)

    def recover_pending_publication(self, expected_checkpoint, event, registration_receipt_digest):
        """Read one exact registration obligation from the validated store snapshot."""
        _check_checkpoint(expected_checkpoint, self.key)
        for value in (event, registration_receipt_digest):
            need(type(value) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value) is not None,
                 'publication-recovery-digest-format')
        with self.transaction():
            checkpoint, _ = self._snapshot()
            need(checkpoint == expected_checkpoint, 'independent-recovery-checkpoint')
            row = self.connection.execute(
                'SELECT receipt FROM main.scenario_publication WHERE event=?', (event,)
            ).fetchone()
            need(row is not None, 'unknown-publication-obligation')
            (receipt,) = row
            need(n.n.b.digest(receipt) == registration_receipt_digest, 'publication-recovery-receipt')
            return PendingPublication(event, receipt)

    def register(self, request, context_digest, *, native_inputs):
        s._text(request)
        need(type(native_inputs) is dict, 'native-inputs')
        selection = n.compare(**native_inputs)
        need(native_inputs['expected_key'] == self.key and native_inputs['actual_key'] == self.key, 'writer-key')
        payload = _payload(self.key, selection.ref, context_digest)
        with self.transaction(write=True):
            previous, requests = self._snapshot()
            if request in requests:
                old_payload, receipt, historical_checkpoint = requests[request]
                need(payload == old_payload, 'idempotency-payload-conflict')
                return Outcome(receipt, historical_checkpoint, True)
            need(not self.connection.execute('SELECT revision FROM main.scenario_claims WHERE revision=?',
                                            (selection.ref.revision,)).fetchall(), 'version-already-claimed')
            need(previous.sequence < MAX_FACTS, 'store-budget')
            receipt = _receipt(self.key, previous.sequence + 1, request, payload, selection.ref)
            event = c.parse_json(receipt)['publication']['event']
            revision = selection.ref.revision
            self.connection.execute('INSERT INTO main.scenario_facts VALUES (?,?)', (revision, native_inputs['raw']))
            for kind, field_name in (('branch', 'branch_contents'), ('row', 'row_contents')):
                self.connection.executemany('INSERT INTO main.scenario_members VALUES (?,?,?,?)',
                                           ((revision, kind, index, raw) for index, raw in enumerate(native_inputs[field_name])))
            self.connection.execute('INSERT INTO main.scenario_claims VALUES (?,?)', (revision, selection.ref.digest))
            self.connection.execute('INSERT INTO main.scenario_requests VALUES (?,?,?,?,?)',
                                    (request, previous.sequence + 1, revision, payload, receipt))
            self.connection.execute('INSERT INTO main.scenario_publication VALUES (?,?,?)', (event, receipt, 'unsent'))
            self.connection.execute('INSERT INTO main.scenario_expected_audit VALUES (?,?,?,?)',
                                    (event, receipt, 'Audit Append Authority', 'pending'))
            all_receipts = tuple(row[0] for row in self.connection.execute('SELECT receipt FROM main.scenario_requests ORDER BY sequence'))
            candidate = _checkpoint(self.key, all_receipts)
            updated = self.connection.execute('UPDATE main.scenario_meta SET sequence=?,checkpoint=? WHERE sequence=? AND checkpoint=?',
                                              (candidate.sequence, candidate.digest, previous.sequence, previous.digest))
            need(updated.rowcount == 1, 'checkpoint-comparison')
            # Re-read the whole committed candidate before COMMIT. Every member,
            # claim, request and durable obligation must be present together.
            need(self._snapshot()[0] == candidate, 'candidate-checkpoint')
            return Outcome(receipt, candidate, False)
