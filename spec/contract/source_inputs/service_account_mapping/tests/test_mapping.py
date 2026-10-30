"""Synthetic original mappings with real SQLite transactions; no authentication."""
from contextlib import contextmanager
from pathlib import Path
import json
import os
import select
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import local as m


def identity(space, name):
    return dict(space=space, namespace_owner=m.AUTHORITY, local_identity=name)


def context(client='client-one', service='service-one'):
    return dict(business_application=identity('BusinessApplication', 'business-one'),
                client_application=identity('ClientApplication', client),
                service_principal=identity('ClientApplicationServicePrincipal', service))


def selector():
    return dict(issuer='https://issuer.example.invalid/realm', subject='synthetic-subject',
                client_id='synthetic-client', audience='synthetic-audience')


def binding(ctx=None, selection=None):
    return dict(context=context() if ctx is None else ctx, selector=selector() if selection is None else selection)


def connection(path=':memory:', **options):
    return sqlite3.connect(path, isolation_level=None, timeout=0, **options)


@contextmanager
def private_database():
    checks = m.launcher.REPO / 'plans/contract_foundation/.checks/ct204-20261030'
    m.need(not any(p.is_symlink() for p in (checks, *checks.parents)), 'unsafe-test-root')
    checks.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sqlite-', dir=checks) as directory:
        yield str(Path(directory) / 'mapping.sqlite')


def command(store, action='record', *, key='record-one', value=None, expected=None):
    return m.encode('Command', dict(encoding='veronica-service-account-local-command-jcs-v1',
        action=action, idempotency=key, binding=value or binding(),
        expected_cut=expected or m.digest(store.snapshot()), source_digest=m.digest(b'synthetic original owner record'),
        observed_at=1234))


def fork_observation(callback, *, timeout=10):
    """Only our child; never finalize or use an inherited SQLite connection."""
    read_fd, write_fd = os.pipe()
    try:
        child = os.fork()
    except BaseException:
        os.close(read_fd)
        os.close(write_fd)
        raise
    if child == 0:
        os.close(read_fd)
        try:
            raw = json.dumps(callback()).encode('ascii')
            if len(raw) > 4096 or os.write(write_fd, raw) != len(raw):
                os._exit(2)
        except BaseException:
            os._exit(3)
        os._exit(0)
    os.close(write_fd)
    reaped, raw = False, b''
    deadline = time.monotonic() + timeout
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([read_fd], [], [], remaining)[0]:
                raise TimeoutError('owned fork observation')
            part = os.read(read_fd, 4097 - len(raw))
            if not part:
                break
            raw += part
            if len(raw) > 4096:
                raise AssertionError('owned fork output budget')
        while True:
            found, status = os.waitpid(child, os.WNOHANG)
            if found:
                reaped = True
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('owned fork reap')
            time.sleep(0.01)
        if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
            raise AssertionError('owned child failed: ' + str(status))
        return json.loads(raw)
    finally:
        os.close(read_fd)
        if not reaped:
            for action in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.kill(child, action)
                except ProcessLookupError:
                    pass
                stop = time.monotonic() + 2
                while time.monotonic() < stop:
                    found, _ = os.waitpid(child, os.WNOHANG)
                    if found:
                        reaped = True
                        break
                    time.sleep(0.01)
                if reaped:
                    break
            if not reaped:
                raise RuntimeError('owned child not reaped: ' + str(child))


class ConnectionTripwire:
    def __init__(self):
        self.accesses = []

    def __getattr__(self, name):
        self.accesses.append(name)
        raise AssertionError('inherited SQLite must not be touched')


class TransactionProbe:
    """Pure Python transaction recording, including property reads; no SQLite I/O."""
    isolation_level = None

    def __init__(self):
        self.calls, self.rows, self.active = [], [], False

    @property
    def in_transaction(self):
        self.calls.append('in_transaction')
        return self.active

    def execute(self, sql):
        self.calls.append(sql)
        self.rows = {'PRAGMA read_uncommitted': [(0,)], 'PRAGMA main.synchronous': [(2,)],
                     'PRAGMA main.journal_mode': [('memory',)],
                     'PRAGMA database_list': [(0, 'main', '')]}.get(sql, [])
        if sql.startswith('BEGIN'):
            self.active = True
        elif sql in ('COMMIT', 'ROLLBACK'):
            self.active = False
        return self

    def fetchone(self):
        return self.rows[0]

    def __iter__(self):
        return iter(self.rows)


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.db = connection()
        self.addCleanup(self.db.close)
        self.storage = m.MappingStorage(self.db, create=True)
        self.store = self.storage.allocate(context())

    def test_forked_reference_match_does_not_admit_an_inherited_root(self):
        self.store.apply(command(self.store))
        before = self.store.snapshot()
        parent = os.getpid()
        def observe():
            tripwire = ConnectionTripwire()
            self.storage._connection = tripwire
            result = dict(foreign_process=os.getpid() != parent,
                          same_reference=self.store._storage is self.storage, rejected=False)
            try:
                self.store.read_current(binding(), expected_storage=self.storage)
            except m.Rejection:
                result['rejected'] = True
            except BaseException as error:
                result['error'] = type(error).__name__
            result['connection_accesses'] = tripwire.accesses
            return result
        self.assertEqual(fork_observation(observe), dict(foreign_process=True,
            same_reference=True, rejected=True, connection_accesses=[]))
        self.assertEqual(self.store.snapshot(), before)

    def test_forked_root_rejects_public_access_without_connection_inspection(self):
        request = command(self.store)
        def observe():
            tripwire = ConnectionTripwire()
            self.storage._connection = tripwire
            def enter_transaction():
                with self.storage.transaction(write=True):
                    pass
            operations = dict(root_connection=lambda: self.storage.connection,
                journal_connection=lambda: self.store.connection,
                allocate=lambda: self.storage.allocate(context()),
                open=lambda: self.storage.open(context()), snapshot=self.store.snapshot,
                read=lambda: self.store.read_current(binding(), expected_storage=self.storage),
                apply=lambda: self.store.apply(request), transaction=enter_transaction)
            rejected = {}
            for name, operation in operations.items():
                try:
                    operation()
                except m.Rejection:
                    rejected[name] = True
                except BaseException:
                    rejected[name] = False
                else:
                    rejected[name] = False
            return dict(rejected=rejected, connection_accesses=tripwire.accesses)
        result = fork_observation(observe)
        self.assertEqual(result['connection_accesses'], [])
        self.assertEqual(result['rejected'], dict.fromkeys(
            ('root_connection', 'journal_connection', 'allocate', 'open', 'snapshot',
             'read', 'apply', 'transaction'), True))
        self.store.apply(request)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'local-binding-match')

    def test_fork_observation_timeout_reaps_its_owned_child(self):
        with self.assertRaises(TimeoutError):
            fork_observation(lambda: time.sleep(60), timeout=0.1)
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'unrecorded')

    def test_fork_after_transaction_entry_cannot_commit_or_rollback(self):
        probe = TransactionProbe()
        with patch.object(self.storage, '_connection', probe):
            manager = self.storage.transaction(write=True)
            manager.__enter__()
            def observe():
                start, rejected = len(probe.calls), False
                try:
                    manager.__exit__(None, None, None)
                except m.Rejection:
                    rejected = True
                return dict(rejected=rejected, connection_accesses=probe.calls[start:])
            try:
                self.assertEqual(fork_observation(observe), dict(rejected=True, connection_accesses=[]))
            finally:
                manager.__exit__(None, None, None)
            self.assertFalse(probe.active)
            self.assertEqual(probe.calls.count('COMMIT'), 1)
            self.assertNotIn('ROLLBACK', probe.calls)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'unrecorded')

    def test_forked_transaction_body_error_propagates_without_sqlite_cleanup(self):
        probe = TransactionProbe()
        with patch.object(self.storage, '_connection', probe):
            manager = self.storage.transaction(write=True)
            manager.__enter__()
            def observe():
                start = len(probe.calls)
                swallowed = manager.__exit__(RuntimeError, RuntimeError('synthetic body failure'), None)
                return dict(propagates=swallowed is False, connection_accesses=probe.calls[start:])
            try:
                self.assertEqual(fork_observation(observe), dict(propagates=True, connection_accesses=[]))
            finally:
                manager.__exit__(None, None, None)
            self.assertFalse(probe.active)
            self.assertNotIn('ROLLBACK', probe.calls)
        self.assertFalse(self.db.in_transaction)

    def test_fresh_exec_process_opens_its_own_connection_and_parent_observes_restriction(self):
        with private_database() as path:
            db = connection(path)
            self.addCleanup(db.close)
            owner = m.MappingStorage(db, create=True)
            source = owner.allocate(context())
            first = source.apply(command(source))
            request = command(source, 'restrict', key='restriction')
            site = str(Path(sys.modules['jsonschema'].__file__).resolve().parent.parent)
            code = '''import sys,os,json,sqlite3
sys.path.extend(sys.argv[1:3])
import local as m
db=sqlite3.connect(sys.argv[3],isolation_level=None,timeout=0)
owner=m.MappingStorage(db)
expected=m.decode('Binding',bytes.fromhex(sys.argv[4]))
source=owner.open(expected['context'])
source.apply(bytes.fromhex(sys.argv[5]))
result=source.read_current(expected,expected_storage=owner)
db.close()
print(json.dumps(dict(disposition=result.disposition,foreign_process=os.getpid()!=int(sys.argv[6]))))
'''
            result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code,
                site, str(m.ROOT), path, m.encode('Binding', binding()).hex(), request.hex(), str(os.getpid())],
                cwd=m.launcher.REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'},
                capture_output=True, text=True, close_fds=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), dict(disposition='restricted', foreign_process=True))
            self.assertEqual(source.read_current(binding(), expected_storage=owner).disposition, 'restricted')
            with self.assertRaises(m.Rejection):
                source.read_current(binding(), expected_storage=owner, candidate_raw=first)

    def test_unbound_same_context_source_cannot_omit_the_expected_root(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        other.apply(command(other))
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        self.assertEqual(other.read_current(binding(), expected_storage=other_storage).disposition, 'local-binding-match')
        trace = []
        db.set_trace_callback(trace.append)
        try:
            with self.assertRaises(TypeError):
                other.read_current(binding())
            self.assertEqual(trace, [])
        finally:
            db.set_trace_callback(None)

    def test_same_context_other_root_is_rejected_before_any_source_observation(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        positive = other.apply(command(other))
        for source, expected_root, database in ((other, self.storage, db),
                                                (self.store, other_storage, self.db)):
            trace = []
            database.set_trace_callback(trace.append)
            try:
                with patch.object(source, '_snapshot', side_effect=AssertionError('wrong root must not be read')):
                    with self.assertRaises(m.Rejection):
                        source.read_current(binding(), expected_storage=expected_root, candidate_raw=positive)
                self.assertEqual(trace, [])
            finally:
                database.set_trace_callback(None)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        self.assertEqual(other.read_current(binding(), expected_storage=other_storage).disposition, 'local-binding-match')

    def test_invalid_root_claims_cannot_default_to_the_source_root(self):
        class RootSubclass(m.MappingStorage):
            pass
        self.store.apply(command(self.store))
        invalid = (None, self.db, self.store, object(), m.MappingStorage, RootSubclass(self.db))
        trace = []
        self.db.set_trace_callback(trace.append)
        try:
            for expected_root in invalid:
                with self.subTest(expected_root=type(expected_root).__name__):
                    with patch.object(self.store, '_snapshot', side_effect=AssertionError('invalid root must not be read')):
                        with self.assertRaises(m.Rejection):
                            self.store.read_current(binding(), expected_storage=expected_root)
            self.assertEqual(trace, [])
        finally:
            self.db.set_trace_callback(None)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'local-binding-match')

    def test_same_database_wrapper_is_not_an_implicit_expected_root_alias(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        another_owner = m.MappingStorage(self.db)
        another = another_owner.open(context())
        self.assertEqual(another.snapshot(), self.store.snapshot())
        trace = []
        self.db.set_trace_callback(trace.append)
        try:
            with self.assertRaises(m.Rejection):
                another.read_current(binding(), expected_storage=self.storage)
            with self.assertRaises(m.Rejection):
                self.store.read_current(binding(), expected_storage=another_owner)
            self.assertEqual(trace, [])
        finally:
            self.db.set_trace_callback(None)
        self.assertEqual(another.read_current(binding(), expected_storage=another_owner).disposition, 'restricted')
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')

    def test_disk_reopen_requires_the_explicit_new_owner_session_root(self):
        with private_database() as path:
            original_db = connection(path)
            self.addCleanup(original_db.close)
            original_owner = m.MappingStorage(original_db, create=True)
            original = original_owner.allocate(context())
            original.apply(command(original))
            original.apply(command(original, 'restrict', key='restriction'))
            original_db.close()
            reopened_db = connection(path)
            self.addCleanup(reopened_db.close)
            reopened_owner = m.MappingStorage(reopened_db)
            reopened = reopened_owner.open(context())
            trace = []
            reopened_db.set_trace_callback(trace.append)
            try:
                with self.assertRaises(m.Rejection):
                    reopened.read_current(binding(), expected_storage=original_owner)
                self.assertEqual(trace, [])
            finally:
                reopened_db.set_trace_callback(None)
            self.assertEqual(reopened.read_current(binding(), expected_storage=reopened_owner).disposition, 'restricted')

    def test_raw_connection_cannot_choose_another_same_context_source(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        other.apply(command(other))
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        self.assertEqual(other.read_current(binding(), expected_storage=other_storage).disposition, 'local-binding-match')
        with self.assertRaises(m.Rejection):
            m.MappingStore(db, context())

    def test_repeated_allocation_and_new_instances_keep_known_restriction(self):
        self.store.apply(command(self.store))
        restricted = self.store.apply(command(self.store, 'restrict', key='restriction'))
        another_owner = m.MappingStorage(self.db)
        for expected_root, another in ((self.storage, self.storage.allocate(context())),
                                     (self.storage, self.storage.open(context())),
                                     (another_owner, another_owner.open(context()))):
            self.assertIsNot(another, self.store)
            self.assertEqual(another.snapshot(), restricted)
            self.assertEqual(another.read_current(binding(), expected_storage=expected_root).disposition, 'restricted')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_meta').fetchone(), (1,))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_events').fetchone(), (2,))
        with self.assertRaises(sqlite3.Error):
            self.db.execute('INSERT INTO main.mapping_meta VALUES (?, 0, ?)',
                            (m.encode('Context', context()), m.digest(b'another-head')))

    def test_missing_open_never_allocates_or_chooses_another_database(self):
        before = self.db.total_changes
        absent = context('client-absent', 'service-absent')
        with self.assertRaises(m.Rejection):
            self.storage.open(absent)
        self.assertEqual(self.db.total_changes, before)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_meta').fetchone(), (1,))
        with self.assertRaises(TypeError):
            self.storage.open(context(), connection=self.db)
        with self.assertRaises(TypeError):
            m.MappingStore(self.storage, context(), create=True)

    def test_contexts_share_owner_root_without_sharing_idempotency_or_current(self):
        ctx = context('client-two', 'service-two')
        other = self.storage.allocate(ctx)
        first = self.store.apply(command(self.store))
        other_first = other.apply(command(other, value=binding(ctx)))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.assertEqual(other.snapshot(), other_first)
        self.assertEqual(other.read_current(binding(ctx), expected_storage=self.storage).disposition, 'local-binding-match')
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        other.apply(command(other, 'restrict', key='restriction', value=binding(ctx)))
        self.assertEqual(other.read_current(binding(ctx), expected_storage=self.storage).disposition, 'restricted')
        self.assertEqual(self.store.apply(command(self.store, expected=m.digest(m.encode('Cut', m.empty(context()))))), first)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_meta').fetchone(), (2,))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_events').fetchone(), (4,))
        with self.assertRaises(m.Rejection):
            other.read_current(binding(), candidate_raw=first, expected_storage=self.storage)

    def test_disk_allocation_competition_and_reopen_use_the_same_journal(self):
        with private_database() as path:
            a, b = connection(path), connection(path)
            self.addCleanup(a.close)
            self.addCleanup(b.close)
            owner = m.MappingStorage(a, create=True)
            competitor = m.MappingStorage(b)
            a.execute('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError):
                competitor.allocate(context())
            a.execute('ROLLBACK')
            one = owner.allocate(context())
            two = competitor.allocate(context())
            self.assertEqual(one.snapshot(), two.snapshot())
            one.apply(command(one))
            two.apply(command(two, 'restrict', key='restriction'))
            self.assertEqual(owner.allocate(context()).read_current(binding(), expected_storage=owner).disposition, 'restricted')
            a.close()
            b.close()
            reopened_db = connection(path)
            self.addCleanup(reopened_db.close)
            reopened = m.MappingStorage(reopened_db)
            self.assertEqual(reopened.open(context()).read_current(binding(), expected_storage=reopened).disposition, 'restricted')
            self.assertEqual(reopened.allocate(context()).read_current(binding(), expected_storage=reopened).disposition, 'restricted')
            self.assertEqual(reopened_db.execute('SELECT COUNT(*) FROM main.mapping_meta').fetchone(), (1,))
            with self.assertRaises(m.Rejection):
                m.MappingStorage(reopened_db, create=True)

    def test_failed_allocation_rolls_back_and_damaged_allocations_are_not_repaired(self):
        ctx = context('client-two', 'service-two')
        raw = m.encode('Context', ctx)
        for trigger in ("BEFORE INSERT ON mapping_meta BEGIN SELECT RAISE(IGNORE); END",
                        "AFTER INSERT ON mapping_meta BEGIN UPDATE mapping_meta SET cut_digest='wrong' WHERE context=NEW.context; END"):
            self.db.execute('CREATE TRIGGER main.bad_allocation ' + trigger)
            with self.assertRaises(m.Rejection):
                self.storage.allocate(ctx)
            self.assertFalse(self.db.in_transaction)
            self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_meta WHERE context=?', (raw,)).fetchone(), (0,))
            self.db.execute('DROP TRIGGER main.bad_allocation')
        self.store.apply(command(self.store))
        self.db.execute("UPDATE main.mapping_meta SET cut_digest='wrong'")
        for operation in (self.storage.open, self.storage.allocate):
            with self.assertRaises(m.Rejection):
                operation(context())
        self.assertEqual(self.db.execute('SELECT cut_digest FROM main.mapping_meta').fetchone(), ('wrong',))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_events').fetchone(), (1,))

    def test_readonly_root_opens_existing_allocation_without_writing(self):
        with private_database() as path:
            writer_db = connection(path)
            self.addCleanup(writer_db.close)
            owner = m.MappingStorage(writer_db, create=True)
            source = owner.allocate(context())
            source.apply(command(source))
            reader_db = connection('file:' + path + '?mode=ro', uri=True)
            self.addCleanup(reader_db.close)
            reader = m.MappingStorage(reader_db)
            self.assertEqual(reader.open(context()).read_current(binding(), expected_storage=reader).disposition, 'local-binding-match')
            self.assertEqual(reader_db.total_changes, 0)
            with self.assertRaises(m.Rejection):
                reader.open(context('missing'))
            with self.assertRaises(sqlite3.OperationalError):
                reader.allocate(context('missing'))
            self.assertFalse(reader_db.in_transaction)
            self.assertEqual(writer_db.execute('SELECT COUNT(*) FROM main.mapping_meta').fetchone(), (1,))

    def test_owner_root_connection_is_fixed_and_context_input_is_frozen(self):
        db = connection()
        self.addCleanup(db.close)
        with self.assertRaises(AttributeError):
            self.storage.connection = db
        with self.assertRaises(AttributeError):
            del self.storage.connection
        ctx = context('client-two', 'service-two')
        source = self.storage.allocate(ctx)
        ctx['client_application']['local_identity'] = 'mutated'
        requested = binding(context('client-two', 'service-two'))
        with patch.object(m.MappingStorage, 'connection', property(lambda instance: db)):
            source.apply(command(source, value=requested))
            self.assertEqual(source.read_current(requested, expected_storage=self.storage).disposition, 'local-binding-match')
        self.assertIs(self.storage.connection, self.db)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM main.sqlite_master').fetchone(), (0,))

    def test_same_instance_cannot_replace_restriction_with_another_context_equal_database(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        other.apply(command(other))
        self.assertEqual(other.read_current(binding(), expected_storage=other_storage).disposition, 'local-binding-match')
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        try:
            self.store.connection = db
        except AttributeError:
            pass
        else:
            observed = self.store.read_current(binding(), expected_storage=self.storage).disposition
            self.fail('public rebinding changed restricted source to ' + observed)
        self.assertIs(self.store.connection, self.db)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')

    def test_public_connection_cannot_be_deleted_or_redirect_writes(self):
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        before = other.snapshot()
        with self.assertRaises(AttributeError):
            self.store.connection = db
        with self.assertRaises(AttributeError):
            del self.store.connection
        self.store.apply(command(self.store))
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'local-binding-match')
        self.assertEqual(other.snapshot(), before)
        self.assertIs(self.store.connection, self.db)

    def test_connection_presentation_getter_does_not_select_internal_storage(self):
        self.store.apply(command(self.store))
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        before = other.snapshot()
        request = command(self.store, 'restrict', key='restriction')
        with patch.object(m.MappingStore, 'connection', property(lambda instance: db)):
            self.assertIs(self.store.connection, db)
            self.store.apply(request)
            self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        self.assertIs(self.store.connection, self.db)
        self.assertEqual(other.snapshot(), before)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')

    def test_readonly_store_cannot_upgrade_by_replacing_owner_connection(self):
        with private_database() as path:
            writer_db = connection(path)
            self.addCleanup(writer_db.close)
            writer_storage = m.MappingStorage(writer_db, create=True)
            writer = writer_storage.allocate(context())
            writer.apply(command(writer))
            reader_db = connection('file:' + path + '?mode=ro', uri=True)
            self.addCleanup(reader_db.close)
            reader_storage = m.MappingStorage(reader_db)
            reader = reader_storage.open(context())
            request = command(reader, 'restrict', key='restriction')
            with self.assertRaises(AttributeError):
                reader.connection = writer_db
            with self.assertRaises(sqlite3.OperationalError):
                reader.apply(request)
            self.assertFalse(reader_db.in_transaction)
            self.assertEqual(writer.read_current(binding(), expected_storage=writer_storage).disposition, 'local-binding-match')
            writer.apply(request)
            self.assertEqual(reader.read_current(binding(), expected_storage=reader_storage).disposition, 'restricted')
            self.assertIs(reader.connection, reader_db)

    def test_closed_owner_connection_fails_without_fallback(self):
        request = command(self.store)
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(context())
        before = other.snapshot()
        self.db.close()
        with self.assertRaises(AttributeError):
            self.store.connection = db
        for operation in (self.store.snapshot, lambda: self.store.read_current(binding(), expected_storage=self.storage),
                          lambda: self.store.apply(request)):
            with self.subTest(operation=operation), self.assertRaises(sqlite3.ProgrammingError):
                operation()
        self.assertEqual(other.snapshot(), before)
        self.assertIs(self.store.connection, self.db)

    def test_selector_only_read_cannot_omit_the_consumers_canonical_context(self):
        self.store.apply(command(self.store))
        with self.assertRaises(m.Rejection):
            self.store.read_current(selector(), expected_storage=self.storage)

    def test_every_canonical_dimension_is_checked_before_sqlite_observation(self):
        self.store.apply(command(self.store))
        for field in context():
            request = binding()
            request['context'][field]['local_identity'] += '-other'
            trace = []
            self.db.set_trace_callback(trace.append)
            try:
                with self.subTest(field=field), self.assertRaises(m.Rejection):
                    self.store.read_current(request, expected_storage=self.storage)
                self.assertEqual(trace, [])
            finally:
                self.db.set_trace_callback(None)

    def test_malformed_or_partial_binding_never_falls_back_to_store_context(self):
        requests = [{'selector': selector()}, {'context': context()},
                    dict(binding(), authenticated=1)]
        partial = binding()
        del partial['context']['service_principal']
        requests.append(partial)
        invented = binding()
        invented['context']['tenant'] = identity('Tenant', 'invented')
        requests.append(invented)
        for request in requests:
            with patch.object(self.store, '_snapshot', side_effect=AssertionError('source must not be read')):
                with self.assertRaises(m.Rejection):
                    self.store.read_current(request, expected_storage=self.storage)

    def test_same_external_selector_in_two_contexts_cannot_exchange_local_matches(self):
        other_context = context('client-two', 'service-two')
        db = connection()
        self.addCleanup(db.close)
        other_storage = m.MappingStorage(db, create=True)
        other = other_storage.allocate(other_context)
        self.store.apply(command(self.store))
        other_raw = other.apply(command(other, value=binding(other_context)))
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'local-binding-match')
        self.assertEqual(other.read_current(binding(other_context), candidate_raw=other_raw, expected_storage=other_storage).disposition, 'local-binding-match')
        with self.assertRaises(m.Rejection):
            self.store.read_current(binding(other_context), expected_storage=self.storage)
        with self.assertRaises(m.Rejection):
            other.read_current(binding(), expected_storage=other_storage)
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        with patch.object(other, '_snapshot', side_effect=AssertionError('wrong source must not be read')):
            with self.assertRaises(m.Rejection):
                other.read_current(binding(), candidate_raw=other_raw, expected_storage=other_storage)
        self.assertEqual(other.read_current(binding(other_context), expected_storage=other_storage).disposition, 'local-binding-match')

    def test_complete_expected_binding_is_frozen_before_transactional_read(self):
        self.store.apply(command(self.store))
        expected = binding()
        snapshot = self.store._snapshot
        def mutate_input():
            expected['context']['client_application']['local_identity'] = 'changed-after-call'
            expected['selector']['subject'] = 'changed-after-call'
            return snapshot()
        with patch.object(self.store, '_snapshot', side_effect=mutate_input):
            result = self.store.read_current(expected, expected_storage=self.storage)
        self.assertEqual(result.disposition, 'local-binding-match')
        with self.assertRaises(m.Rejection):
            self.store.read_current(expected, expected_storage=self.storage)

    def test_independent_known_encoding_and_closed_scope(self):
        raw = b'{"audience":"synthetic-audience","client_id":"synthetic-client","issuer":"https://issuer.example.invalid/realm","subject":"synthetic-subject"}'
        self.assertEqual(m.encode('Selector', selector()), raw)
        self.assertEqual(m.decode('Selector', raw), selector())
        for key in ['tenant', 'principal', 'authenticated', 'authorized']:
            value = context()
            value[key] = 'fabricated'
            with self.assertRaises(m.Rejection):
                m.encode('Context', value)
        value = context()
        value['service_principal']['space'] = 'Principal'
        with self.assertRaises(m.Rejection):
            m.encode('Context', value)

    def test_unrecorded_then_local_match_has_no_permission_or_actor(self):
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'unrecorded')
        raw = self.store.apply(command(self.store))
        result = self.store.read_current(binding(), candidate_raw=raw, expected_storage=self.storage)
        self.assertEqual(result.disposition, 'local-binding-match')
        self.assertEqual(result.cut_digest, m.digest(raw))
        self.assertEqual(set(vars(result)), {'disposition', 'cut_digest'})
        self.assertFalse(hasattr(result, 'authenticated') or hasattr(result, 'authorized'))
        event = m.decode('Cut', raw)['events'][0]
        self.assertEqual(event['intent']['state'], 'unsent')
        self.assertEqual(event['intent']['event_digest'], m.digest(m.c.canonical_json({k:event[k] for k in ['sequence','request','request_digest']})))

    def test_all_four_external_binding_dimensions_are_exact(self):
        self.store.apply(command(self.store))
        for field in selector():
            wrong = selector()
            wrong[field] += '-other'
            self.assertEqual(self.store.read_current(binding(selection=wrong), expected_storage=self.storage).disposition, 'mapping-mismatch')
        for field in selector():
            missing = selector()
            del missing[field]
            with self.assertRaises(m.Rejection):
                self.store.read_current(binding(selection=missing), expected_storage=self.storage)

    def test_case_space_and_unicode_are_not_aliases(self):
        self.store.apply(command(self.store))
        for subject in ['Synthetic-subject', 'synthetic-subject ', ' synthetic-subject']:
            value = selector()
            value['subject'] = subject
            self.assertEqual(self.store.read_current(binding(selection=value), expected_storage=self.storage).disposition, 'mapping-mismatch')
        value = selector()
        value['subject'] = 'e\u0301'
        with self.assertRaises(m.Rejection):
            self.store.read_current(binding(selection=value), expected_storage=self.storage)

    def test_local_restriction_blocks_old_cut_and_retry_cannot_restore(self):
        q = command(self.store)
        first = self.store.apply(q)
        current = self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        with self.assertRaises(m.Rejection):
            self.store.read_current(binding(), candidate_raw=first, expected_storage=self.storage)
        self.assertEqual(self.store.apply(q), first)
        self.assertEqual(self.store.snapshot(), current)
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'restricted')
        historical = m.verify_cut(first, expected_context=context(), expected_cut=m.digest(first), selector=selector())
        self.assertEqual(historical.disposition, 'local-binding-match')  # Historical bytes only.

    def test_record_and_restrict_cannot_rebind_selector_or_target(self):
        self.store.apply(command(self.store))
        for action in ['record', 'restrict']:
            value = binding()
            value['selector']['subject'] = 'other-subject'
            with self.assertRaises(m.Rejection):
                self.store.apply(command(self.store, action, key='different', value=value))
        for field in ['business_application', 'client_application', 'service_principal']:
            value = binding()
            value['context'][field]['local_identity'] += '-other'
            with self.assertRaises(m.Rejection):
                self.store.apply(command(self.store, 'restrict', key='other-context', value=value))

    def test_no_restriction_without_binding_or_extra_recovery_transition(self):
        with self.assertRaises(m.Rejection):
            self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restriction'))
        for action in ['record', 'restrict']:
            with self.assertRaises(m.Rejection):
                self.store.apply(command(self.store, action, key='third'))
        value = m.decode('Command', command(self.store))
        value['action'] = 'restore'
        with self.assertRaises(m.Rejection):
            m.encode('Command', value)

    def test_idempotency_payload_conflict_and_stale_predecessor(self):
        q = command(self.store)
        first = self.store.apply(q)
        changed = m.decode('Command', q)
        changed['observed_at'] += 1
        with self.assertRaises(m.Rejection):
            self.store.apply(m.encode('Command', changed))
        with self.assertRaises(m.Rejection):
            self.store.apply(command(self.store, 'restrict', key='restriction', expected=m.digest(m.encode('Cut', m.empty(context())))))
        self.assertEqual(self.store.snapshot(), first)

    def test_context_input_and_decoded_payload_aliases_cannot_change_store(self):
        ctx = context()
        db = connection()
        self.addCleanup(db.close)
        storage = m.MappingStorage(db, create=True)
        store = storage.allocate(ctx)
        ctx['client_application']['local_identity'] = 'other'
        view = store.context
        view['service_principal']['local_identity'] = 'other'
        q = command(store)
        first = store.apply(q)
        decoded = m.decode('Cut', first)
        decoded['events'][0]['request']['binding']['selector']['subject'] = 'other'
        self.assertEqual(store.snapshot(), first)
        self.assertEqual(store.read_current(binding(), expected_storage=storage).disposition, 'local-binding-match')

    def test_current_comparison_and_wrong_context_never_guess_a_winner(self):
        raw = self.store.apply(command(self.store))
        with self.assertRaises(m.Rejection):
            m.verify_cut(raw, expected_context=context('client-other'), expected_cut=m.digest(raw), selector=selector())
        with self.assertRaises(m.Rejection):
            self.storage.open(context('client-other'))
        with self.assertRaises(m.Rejection):
            m.verify_cut(raw, expected_context=context(), expected_cut=m.digest(b'wrong'), selector=selector())

    def test_failed_event_or_anchor_update_rolls_back_every_member(self):
        empty = self.store.snapshot()
        self.db.execute("CREATE TRIGGER main.reject_anchor BEFORE UPDATE ON mapping_meta BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.apply(command(self.store))
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.store.snapshot(), empty)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM main.mapping_events').fetchone(), (0,))
        self.db.execute('DROP TRIGGER main.reject_anchor')
        self.db.execute("CREATE TRIGGER main.reject_event BEFORE INSERT ON mapping_events BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.apply(command(self.store))
        self.assertEqual(self.store.snapshot(), empty)

    def test_missing_committed_suffix_or_rebound_event_is_corruption(self):
        self.store.apply(command(self.store))
        current = self.store.apply(command(self.store, 'restrict', key='restriction'))
        self.db.execute('DELETE FROM main.mapping_events WHERE sequence=2')
        with self.assertRaises(m.Rejection):
            self.store.read_current(binding(), expected_storage=self.storage)
        with self.assertRaises(m.Rejection):
            self.storage.open(context())
        self.db.execute('INSERT INTO main.mapping_events VALUES (?, 2, ?, ?)', (m.encode('Context', context()), 'wrong-id', m.c.canonical_json(m.decode('Cut', current)['events'][1])))
        with self.assertRaises(m.Rejection):
            self.store.read_current(binding(), expected_storage=self.storage)

    def test_schema_noncanonical_duplicate_and_reported_authentication_rejected(self):
        raw = m.encode('Selector', selector())
        for bad in [b' ' + raw, raw[:-1] + b',"subject":"other"}', b'{"subject":NaN}', b'[]']:
            with self.assertRaises(m.Rejection):
                m.decode('Selector', bad)
        for key, value in [('active', True), ('authenticated', 1), ('token', 'fake-token')]:
            data = selector()
            data[key] = value
            with self.assertRaises(m.Rejection):
                self.store.read_current(binding(selection=data), expected_storage=self.storage)
        q = m.decode('Command', command(self.store))
        q['observed_at'] = True
        with self.assertRaises(m.Rejection):
            m.encode('Command', q)

    def test_tampering_publication_and_predecessor_or_order_is_rejected(self):
        self.store.apply(command(self.store))
        raw = self.store.apply(command(self.store, 'restrict', key='restriction'))
        for mutate in [lambda x: x['events'].reverse(),
                       lambda x: x['events'][0]['intent'].update(state='sent'),
                       lambda x: x['events'][0]['intent'].update(event_digest=m.digest(b'wrong')),
                       lambda x: x['events'][1]['request'].update(expected_cut=m.digest(b'wrong'))]:
            cut = m.decode('Cut', raw)
            mutate(cut)
            with self.assertRaises(m.Rejection):
                m.verify_cut(m.c.canonical_json(cut), expected_context=context(), expected_cut=m.digest(m.c.canonical_json(cut)), selector=selector())

    def test_unsafe_connection_isolation_sync_journal_and_nested_transaction(self):
        for pragma in ['PRAGMA read_uncommitted=1', 'PRAGMA main.synchronous=OFF', 'PRAGMA main.journal_mode=OFF']:
            db = connection()
            try:
                storage = m.MappingStorage(db, create=True)
                store = storage.allocate(context())
                db.execute(pragma)
                with self.assertRaises(m.Rejection):
                    store.read_current(binding(), expected_storage=storage)
            finally:
                db.close()
        self.db.execute('BEGIN')
        with self.assertRaises(m.Rejection):
            self.store.snapshot()
        self.db.execute('ROLLBACK')

    def test_temp_tables_cannot_impersonate_main(self):
        self.store.apply(command(self.store))
        self.db.execute('CREATE TEMP TABLE mapping_meta (context, sequence, cut_digest)')
        self.db.execute('CREATE TEMP TABLE mapping_events (sequence, request_id, event)')
        self.assertEqual(self.store.read_current(binding(), expected_storage=self.storage).disposition, 'local-binding-match')

    def test_real_disk_restart_competing_record_and_restriction(self):
        with private_database() as path:
            a, b = connection(path), connection(path)
            try:
                owner = m.MappingStorage(a, create=True)
                one = owner.allocate(context())
                competitor = m.MappingStorage(b)
                two = competitor.open(context())
                q1 = command(one)
                q2 = command(two, key='competitor')
                first = one.apply(q1)
                with self.assertRaises(m.Rejection):
                    two.apply(q2)
                a.execute('BEGIN IMMEDIATE')
                with self.assertRaises(sqlite3.OperationalError):
                    two.apply(command(two, 'restrict', key='restriction'))
                a.execute('ROLLBACK')
                two.apply(command(two, 'restrict', key='restriction'))
                with self.assertRaises(m.Rejection):
                    one.read_current(binding(), candidate_raw=first, expected_storage=owner)
            finally:
                a.close()
                b.close()
            c = connection(path)
            try:
                reopened_storage = m.MappingStorage(c)
                reopened = reopened_storage.open(context())
                self.assertEqual(reopened.read_current(binding(), expected_storage=reopened_storage).disposition, 'restricted')
            finally:
                c.close()

    def test_real_wal_snapshot_is_not_a_future_fence(self):
        with private_database() as path:
            a, b = connection(path), connection(path)
            try:
                a.execute('PRAGMA main.journal_mode=WAL')
                owner = m.MappingStorage(a, create=True)
                one = owner.allocate(context())
                competitor = m.MappingStorage(b)
                two = competitor.open(context())
                first = one.apply(command(one))
                with one.transaction():
                    snap = one._snapshot()
                    two.apply(command(two, 'restrict', key='restriction'))
                    self.assertEqual(one._snapshot(), snap)
                self.assertEqual(one.read_current(binding(), expected_storage=owner).disposition, 'restricted')
                with self.assertRaises(m.Rejection):
                    one.read_current(binding(), candidate_raw=first, expected_storage=owner)
            finally:
                a.close()
                b.close()

    def test_independent_source_and_helper_pin_drift_stops_loading(self):
        with patch.object(m.launcher, 'HELPER_SHA', '0' * 64), self.assertRaises(ValueError):
            m.launcher.helpers()
        changed = dict(m.launcher.EXPECTED, blueprint_revision='veronica-blueprint-kernel-v1-revision-0030')
        with patch.object(m.launcher, 'EXPECTED', changed), self.assertRaises(ValueError):
            m.launcher.helpers()

    def test_owner_readonly_connection_and_disk_memory_journal_boundary(self):
        with private_database() as path:
            writer = connection(path)
            reader = None
            try:
                writer_storage = m.MappingStorage(writer, create=True)
                store = writer_storage.allocate(context())
                store.apply(command(store))
                reader = connection('file:' + path + '?mode=ro', uri=True)
                reader_storage = m.MappingStorage(reader)
                read = reader_storage.open(context())
                self.assertEqual(read.read_current(binding(), expected_storage=reader_storage).disposition, 'local-binding-match')
                with self.assertRaises(sqlite3.OperationalError):
                    read.apply(command(read, 'restrict', key='readonly'))
                store.apply(command(store, 'restrict', key='restriction'))
                self.assertEqual(read.read_current(binding(), expected_storage=reader_storage).disposition, 'restricted')
                writer.execute('PRAGMA main.journal_mode=MEMORY')
                with self.assertRaises(m.Rejection):
                    store.snapshot()
            finally:
                if reader is not None:
                    reader.close()
                writer.close()

    def test_preconfigured_unsafe_synchronization_is_rejected_without_mutation(self):
        for mode in [0, 1]:
            with self.subTest(mode=mode):
                db = connection()
                try:
                    db.execute('PRAGMA main.synchronous=' + str(mode))
                    with self.assertRaises(m.Rejection):
                        m.MappingStorage(db, create=True).allocate(context())
                    self.assertEqual(db.execute('PRAGMA main.synchronous').fetchone(), (mode,))
                    self.assertEqual(db.execute('SELECT name FROM main.sqlite_master').fetchall(), [])
                finally:
                    db.close()

    def test_ignored_or_rewritten_event_cannot_return_a_success_cut(self):
        triggers = ["BEFORE INSERT ON mapping_events BEGIN SELECT RAISE(IGNORE); END",
                    "AFTER INSERT ON mapping_events BEGIN UPDATE mapping_events SET event=x'7b7d' WHERE sequence=NEW.sequence; END"]
        for trigger in triggers:
            with self.subTest(trigger_kind=trigger.split()[0]):
                db = connection()
                try:
                    storage = m.MappingStorage(db, create=True)
                    store = storage.allocate(context())
                    before = store.snapshot()
                    db.execute('CREATE TRIGGER main.sabotage ' + trigger)
                    with self.assertRaises(m.Rejection):
                        store.apply(command(store))
                    self.assertFalse(db.in_transaction)
                    self.assertEqual(store.snapshot(), before)
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM main.mapping_events').fetchone(), (0,))
                finally:
                    db.close()

    def test_control_characters_and_digest_suffix_are_rejected_at_all_boundaries(self):
        for suffix in ['\n', '\u0085', '\u009f']:
            for kind in ['Selector', 'Context', 'Command']:
                with self.subTest(kind=kind, suffix=ascii(suffix)):
                    value = selector() if kind == 'Selector' else context() if kind == 'Context' else m.decode('Command', command(self.store))
                    if kind == 'Selector':
                        value['subject'] += suffix
                    elif kind == 'Context':
                        value['service_principal']['local_identity'] += suffix
                    else:
                        value['idempotency'] += suffix
                    with self.assertRaises(m.Rejection):
                        m.encode(kind, value)
                    if kind == 'Selector':
                        with self.assertRaises(m.Rejection):
                            self.store.read_current(binding(selection=value), expected_storage=self.storage)
        value = m.decode('Command', command(self.store))
        value['source_digest'] += '\n'
        self.assertTrue(list(m.validators()['Command'].iter_errors(value)))
        with self.assertRaises(m.Rejection):
            m.encode('Command', value)
        value = selector()
        value['subject'] = 'é'
        self.assertEqual(m.decode('Selector', m.encode('Selector', value)), value)


if __name__ == '__main__':
    unittest.main()
