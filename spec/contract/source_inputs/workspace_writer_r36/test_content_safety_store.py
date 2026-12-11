from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest

from . import content_safety_store as storage
from . import safety_source_access as reads
from . import test_merge_preconditions as fixtures
from . import test_safety_source_access as source_fixtures


class ContentSafetyStoreTests(unittest.TestCase):
    def setUp(self):
        self.merge = fixtures.MergePreconditionsTests()
        self.merge.setUp()
        self.scope = self.merge.action.merge.request
        self.identity = self.merge.handling_predicates[-1].selection.source.subject.identity

    def open_store(self, path=':memory:', *, create=True):
        connection = sqlite3.connect(path, isolation_level=None)
        self.addCleanup(connection.close)
        return connection, storage.ContentSafetyStore(connection, scope=self.scope, identity=self.identity,
                                                      create=create)

    def command(self, revision='r1', *, outcome='satisfied', issued_at=10):
        original = self.merge.handling_predicates[-1]
        source = original.selection.source
        changed = replace(original, outcome=outcome, issued_at=issued_at,
                          selection=replace(original.selection, source=replace(
                              source, subject=replace(source.subject, revision=revision),
                          )))
        observed = self.merge.rehash_content_safety(changed)
        request = replace(self.merge.handling_selection, predicates=(
            *self.merge.handling_selection.predicates[:-1], observed.selection,
        ))
        return dict(request=request, selected=observed, observed=observed)

    def query(self, source, *, now=15):
        return reads.ReadRequest(self.merge.action, self.merge.handling_selection.environment,
                                 (source,), now, self.scope.actor, self.merge.action.endpoint)

    def test_persisted_head_is_recovered_with_exact_source_cut(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'content-safety.db'
            connection, store = self.open_store(path)
            first = store.apply('initial', **self.command(), predecessor=None)
            self.assertFalse(first.historical)
            connection.close()
            _, reopened = self.open_store(path, create=False)
            self.assertEqual(reopened.read_head_payload(self.query(first.source)),
                             reads.head_payload(first.source.cut, (first.source.subject,)))

    def test_successor_cas_and_replay_preserve_history_without_current_permission(self):
        _, store = self.open_store()
        first = store.apply('initial', **self.command(), predecessor=None)
        with self.assertRaisesRegex(ValueError, 'predecessor'):
            store.apply('new-initial', **self.command('r2'), predecessor=None)
        with self.assertRaisesRegex(ValueError, 'idempotency-conflict'):
            store.apply('initial', **self.command('r2'), predecessor=None)
        wrong = replace(first.source.subject, digest='sha256:' + '0' * 64)
        with self.assertRaisesRegex(ValueError, 'predecessor'):
            store.apply('deny', **self.command('r2', outcome='denied', issued_at=12), predecessor=wrong)
        second = store.apply('deny', **self.command('r2', outcome='denied', issued_at=12),
                             predecessor=first.source.subject)
        replay = store.apply('initial', **self.command(), predecessor=None)
        self.assertEqual(replay, storage.Receipt(first.source, True))
        with self.assertRaisesRegex(ValueError, 'head-current'):
            store.read_head_payload(self.query(first.source))
        with self.assertRaisesRegex(ValueError, 'head-validity'):
            store.read_head_payload(self.query(second.source, now=11))
        with self.assertRaisesRegex(ValueError, 'head-validity'):
            store.read_head_payload(self.query(second.source, now=20))
        self.assertEqual(store.read_head_payload(self.query(second.source)),
                         reads.head_payload(second.source.cut, (second.source.subject,)))

    def test_failure_updating_head_rolls_back_immutable_event_and_claim(self):
        db, store = self.open_store()
        first = store.apply('initial', **self.command(), predecessor=None)
        db.execute('CREATE TRIGGER fail_head BEFORE UPDATE ON binding BEGIN SELECT RAISE(ABORT, \'test\'); END')
        with self.assertRaises(sqlite3.IntegrityError):
            store.apply('next', **self.command('r2'), predecessor=first.source.subject)
        self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (1,))
        self.assertEqual(store.read_head_payload(self.query(first.source)),
                         reads.head_payload(first.source.cut, (first.source.subject,)))
        db.execute('DROP TRIGGER fail_head')
        self.assertFalse(store.apply('next', **self.command('r2'), predecessor=first.source.subject).historical)

    def test_damaged_current_head_stops_reads_and_successors(self):
        db, store = self.open_store()
        initial = store.apply('initial', **self.command(), predecessor=None)
        db.execute('UPDATE binding SET head = NULL')
        with self.assertRaisesRegex(ValueError, 'head-integrity'):
            store.read_head_payload(self.query(initial.source))
        with self.assertRaisesRegex(ValueError, 'head-integrity'):
            store.apply('next', **self.command('r2'), predecessor=initial.source.subject)

    def test_competing_first_and_successor_writers_cannot_both_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'content-safety.db'
            db, _ = self.open_store(path)

            def compete(predecessor, revisions):
                barrier = Barrier(2, timeout=10)
                commands = [(revision, self.command(revision)) for revision in revisions]

                def run(entry):
                    revision, command = entry
                    conn = sqlite3.connect(path, isolation_level=None, timeout=10)
                    try:
                        store = storage.ContentSafetyStore(conn, scope=self.scope, identity=self.identity)
                        barrier.wait()
                        return store.apply(revision, **command, predecessor=predecessor).source.subject
                    except ValueError as error:
                        self.assertEqual(str(error), 'content-safety-predecessor')
                        return None
                    finally:
                        conn.close()

                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = [entry for entry in pool.map(run, commands) if entry is not None]
                self.assertEqual(len(results), 1)
                return results[0]

            admitted = compete(None, ('first-a', 'first-b'))
            compete(admitted, ('second-a', 'second-b'))
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (2,))

    def test_protected_source_adapter_reads_database_and_rejects_replaced_or_unavailable_head(self):
        connection, store = self.open_store()
        first = store.apply('initial', **self.command(), predecessor=None)
        authority = source_fixtures.SafetySourceReadTests()
        authority.setUp()

        def read_source(query, disclosure, current, trust_checkpoint):
            if query.targets[0].subject.issuer != storage.OWNER:
                return authority.read_source(query, disclosure, current, trust_checkpoint)
            payload = store.read_head_payload(query)
            response = reads.ReadResponse(disclosure, current, trust_checkpoint, payload, b'')
            trust = authority.read_trust(storage.OWNER, query)
            proof = authority.sign(trust.material, reads.source_message(query, response, trust))
            return replace(response, proof=proof)

        access = replace(authority.access, read_source=read_source)
        original = self.merge.handling_predicates[-1]
        observed = replace(original, selection=replace(original.selection, source=first.source))
        result = self.merge.compare_content_safety(observed, rebind=True, safety_reads=access)
        self.assertEqual(result.state, 'revalidated')
        store.apply('next', **self.command('r2', outcome='denied'), predecessor=first.source.subject)
        result = self.merge.compare_content_safety(observed, rebind=True, safety_reads=access)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-safety-source-reads'))
        connection.close()
        result = self.merge.compare_content_safety(observed, rebind=True, safety_reads=access)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-safety-source-reads'))

    def test_wal_pinned_cursor_sees_latest_head_and_rejects_extra_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'safety-wal.sqlite'
            writer_conn, writer_store = self.open_store(path, create=True)
            writer_conn.execute('PRAGMA journal_mode = WAL')
            writer_conn.execute('PRAGMA main.synchronous = FULL')
            first = writer_store.apply('first', **self.command('r1', outcome='satisfied'), predecessor=None)

            reader_conn, reader_store = self.open_store(path, create=False)
            pinned_cursor = reader_conn.execute('SELECT sequence FROM main.events')
            self.assertEqual(pinned_cursor.fetchone(), (1,))
            self.addCleanup(pinned_cursor.close)

            second = writer_store.apply('second', **self.command('r2', outcome='denied'), predecessor=first.source.subject)
            with self.assertRaisesRegex(ValueError, 'content-safety-head-current'):
                reader_store.read_head_payload(self.query(first.source))
            self.assertIsInstance(reader_store.read_head_payload(self.query(second.source)), bytes)

            writer_conn.execute('CREATE TABLE main.unexpected (id INTEGER PRIMARY KEY)')
            with self.assertRaisesRegex(ValueError, 'content-safety-store-tables'):
                reader_store.read_head_payload(self.query(second.source))
