"""Owner-internal current reads; no authenticated or lawful cross-boundary endpoint."""
from dataclasses import asdict
from pathlib import Path
import sqlite3
import tempfile
import unittest

import local as m
from test_local import CTX, command, connection, ref


class CurrentReadTests(unittest.TestCase):
    def setUp(self):
        self.db = connection()
        self.addCleanup(self.db.close)
        self.store = m.LocalStore(self.db, CTX, create=True)

    def test_target_read_keeps_other_references_and_obligations_inside_adapter(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, target=ref('private-other-oad'), key='private-intent'))
        before = self.db.total_changes
        result = self.store.read_current(ref())
        self.assertEqual(result.disposition, 'no-local-restriction')
        self.assertEqual(set(asdict(result)), {'disposition', 'cut_digest'})
        self.assertEqual(result.cut_digest, m.digest(self.store.snapshot()))
        for private in ['private-other-oad', 'private-intent', 'expected_audit', 'unsent', 'request']:
            self.assertNotIn(private, repr(result))
        self.assertEqual(self.db.total_changes, before)
        self.assertFalse(self.db.in_transaction)
        self.assertFalse(hasattr(result, 'authorized'))

    def test_unknown_target_needs_no_caller_cut_and_stays_unknown(self):
        self.assertEqual(self.store.read_current(ref()).disposition, 'unknown')
        self.store.apply(command(self.store, target=ref('other')))
        self.assertEqual(self.store.read_current(ref()).disposition, 'unknown')

    def test_exact_reference_and_invalid_input_before_source_access(self):
        self.store.apply(command(self.store))
        with self.assertRaises(m.Rejection):
            self.store.read_current(dict(ref(), digest=m.digest(b'rebound')))
        self.assertEqual(self.store.read_current(ref(revision='unknown-revision')).disposition, 'unknown')
        statements = []
        self.db.set_trace_callback(statements.append)
        bad = [dict(ref(), authority='Lineage Authority'), dict(ref(), type='ExecutionGrant'),
               dict(ref(), current=True), None, b'caller-selected-cut']
        try:
            for value in bad:
                with self.assertRaises(m.Rejection):
                    self.store.read_current(value)
            self.assertEqual(statements, [])
        finally:
            self.db.set_trace_callback(None)

    def test_reread_observes_restriction_without_rewriting_historical_result(self):
        self.store.apply(command(self.store))
        first = self.store.read_current(ref())
        self.store.apply(command(self.store, 'restrict', key='restrict'))
        current = self.store.read_current(ref())
        self.assertEqual(current.disposition, 'restricted')
        self.assertNotEqual(current.cut_digest, first.cut_digest)
        self.assertEqual(first.disposition, 'no-local-restriction')

    def test_explicit_successor_and_late_old_restriction(self):
        old, new = ref(revision='z-first'), ref(revision='a-later')
        self.store.apply(command(self.store, target=old))
        self.store.apply(command(self.store, 'supersede', target=old, successor=new, key='next'))
        self.assertEqual(self.store.read_current(old).disposition, 'superseded')
        self.assertEqual(self.store.read_current(new).disposition, 'no-local-restriction')
        self.store.apply(command(self.store, 'restrict', target=old, key='old-restrict'))
        self.assertEqual(self.store.read_current(old).disposition, 'restricted')
        self.assertEqual(self.store.read_current(new).disposition, 'no-local-restriction')

    def test_unrelated_corruption_cannot_be_hidden_by_filtering_target(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, target=ref('other'), key='other'))
        self.db.execute('UPDATE main.local_events SET event=? WHERE sequence=2', (b'[]',))
        with self.assertRaises(m.Rejection):
            self.store.read_current(ref())
        self.assertFalse(self.db.in_transaction)

    def test_independent_read_only_connection_returns_current_without_full_cut(self):
        with tempfile.TemporaryDirectory(prefix='veronica-ct185-') as d:
            path = Path(d) / 'owner.sqlite'
            writer_db = connection(str(path))
            reader_db = None
            try:
                writer = m.LocalStore(writer_db, CTX, create=True)
                writer.apply(command(writer))
                reader_db = connection(path.as_uri() + '?mode=ro', uri=True)
                reader = m.LocalStore(reader_db, CTX)
                self.assertEqual(reader.read_current(ref()).disposition, 'no-local-restriction')
                writer.apply(command(writer, 'restrict', key='restrict'))
                self.assertEqual(reader.read_current(ref()).disposition, 'restricted')
                self.assertEqual(reader_db.total_changes, 0)
                with self.assertRaises(sqlite3.OperationalError):
                    reader_db.execute('DELETE FROM main.local_events')
            finally:
                if reader_db is not None:
                    reader_db.close()
                writer_db.close()

    def test_request_alias_is_fixed_before_transaction_reads(self):
        self.store.apply(command(self.store))
        self.store.apply(command(self.store, 'restrict', key='restrict'))
        requested = ref()
        changed = []
        def mutate(sql):
            if sql.startswith('SELECT context') and not changed:
                requested['identity']['local_identity'] = 'different-target'
                changed.append(True)
        self.db.set_trace_callback(mutate)
        try:
            result = self.store.read_current(requested)
        finally:
            self.db.set_trace_callback(None)
        self.assertEqual(changed, [True])
        self.assertEqual(result.disposition, 'restricted')
        self.assertEqual(self.store.read_current(requested).disposition, 'unknown')

    def test_wal_read_is_one_cut_and_later_commit_requires_reread(self):
        with tempfile.TemporaryDirectory(prefix='veronica-ct185-') as d:
            path = str(Path(d) / 'owner.sqlite')
            writer_db, reader_db = connection(path), connection(path)
            try:
                writer_db.execute('PRAGMA journal_mode=WAL')
                writer = m.LocalStore(writer_db, CTX, create=True)
                raw = writer.apply(command(writer))
                reader = m.LocalStore(reader_db, CTX)
                commits, errors = [], []
                def restrict(sql):
                    if sql.startswith('SELECT COUNT') and not commits:
                        commits.append(True)
                        try:
                            writer.apply(command(writer, 'restrict', key='concurrent-restrict'))
                        except Exception as error:
                            errors.append(error)
                reader_db.set_trace_callback(restrict)
                result = reader.read_current(ref())
                reader_db.set_trace_callback(None)
                self.assertEqual(commits, [True])
                self.assertEqual(errors, [])
                self.assertEqual(result.disposition, 'no-local-restriction')
                self.assertEqual(result.cut_digest, m.digest(raw))
                self.assertEqual(reader.read_current(ref()).disposition, 'restricted')
                self.assertFalse(reader_db.in_transaction)
            finally:
                reader_db.set_trace_callback(None)
                reader_db.close()
                writer_db.close()

    def test_read_rejects_unsafe_isolation_and_keeps_domain_state(self):
        self.store.apply(command(self.store))
        before = self.db.total_changes
        self.db.execute('PRAGMA read_uncommitted=ON')
        with self.assertRaises(m.Rejection):
            self.store.read_current(ref())
        self.db.execute('PRAGMA read_uncommitted=OFF')
        self.assertEqual(self.store.read_current(ref()).disposition, 'no-local-restriction')
        self.assertEqual(self.db.total_changes, before)

    def test_database_read_failure_ends_transaction_without_repair(self):
        self.store.apply(command(self.store))
        before = self.db.total_changes
        def deny(action, table, column, database, trigger):
            return sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_READ and table == 'local_events' else sqlite3.SQLITE_OK
        self.db.set_authorizer(deny)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                self.store.read_current(ref())
        finally:
            self.db.set_authorizer(None)
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.db.total_changes, before)
        self.assertEqual(self.store.read_current(ref()).disposition, 'no-local-restriction')


if __name__ == '__main__':
    unittest.main()
