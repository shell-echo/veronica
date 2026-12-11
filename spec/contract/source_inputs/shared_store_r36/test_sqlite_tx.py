"""Unit tests for the shared r36 SQLite transaction and canonical JSON/digest layer."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import tempfile
import unittest

from shared_store_r36.sqlite_tx import (
    canonical_json,
    existing_conn_transaction,
    init_event_outbox_tables,
    load_event_outbox_rows,
    open_uri_transaction,
    sha256_digest,
)


class SharedSqliteTxTest(unittest.TestCase):
    def test_canonical_json_and_sha256_digest(self):
        raw = canonical_json({'b': 2, 'a': [1, 'x']})
        self.assertEqual(raw, b'{"a":[1,"x"],"b":2}')
        self.assertEqual(sha256_digest(raw), 'sha256:' + __import__('hashlib').sha256(raw).hexdigest())
        with self.assertRaises(ValueError):
            canonical_json({'bad': float('nan')})
        with self.assertRaises(TypeError):
            sha256_digest('not-bytes')

    def test_open_uri_transaction_create_read_and_rollback_on_error(self):
        with tempfile.TemporaryDirectory() as folder:
            uri = (Path(folder) / 'store.sqlite').resolve().as_uri()
            binding = canonical_json({'scope': 'test'})
            with open_uri_transaction(uri, write=True, create=True) as db:
                init_event_outbox_tables(db, binding, not_empty_reason='not-empty')
                db.execute('INSERT INTO main.events VALUES (1, ?, ?)', ('req-1', b'ev-1'))
                db.execute('INSERT INTO main.outbox VALUES (1, ?)', (b'msg-1',))
                db.execute('UPDATE main.binding SET event_count = 1, head = ?', ('h1',))

            with self.assertRaisesRegex(RuntimeError, 'boom'):
                with open_uri_transaction(uri, write=True) as db:
                    db.execute('INSERT INTO main.events VALUES (2, ?, ?)', ('req-2', b'ev-2'))
                    raise RuntimeError('boom')

            with open_uri_transaction(uri, write=False, read_commit=False, read_statement='BEGIN DEFERRED') as db:
                stored, events, outbox = load_event_outbox_rows(
                    db,
                    binding,
                    max_record=1024,
                    max_events=8,
                    tables_reason='bad-tables',
                    binding_reason='bad-binding',
                    record_size_reason='bad-size',
                    history_count_reason='bad-count',
                )
            self.assertEqual(stored, (binding, 1, 'h1'))
            self.assertEqual(events, [(1, 'req-1', b'ev-1')])
            self.assertEqual(outbox, [(1, b'msg-1')])

    def test_open_uri_transaction_open_reason_and_durability_guards(self):
        with tempfile.TemporaryDirectory() as folder:
            missing_uri = (Path(folder) / 'does-not-exist.sqlite').resolve().as_uri()
            with self.assertRaisesRegex(ValueError, 'custom-open'):
                with open_uri_transaction(missing_uri, write=False, open_reason='custom-open'):
                    pass

            with self.assertRaisesRegex(ValueError, 'sqlite-store-mode'):
                with open_uri_transaction(missing_uri, write=False, create=True):
                    pass

            with self.assertRaisesRegex(ValueError, 'sqlite-store-read-statement'):
                with open_uri_transaction(missing_uri, write=False, read_statement='BEGIN EXCLUSIVE'):
                    pass

            with self.assertRaisesRegex(ValueError, 'sqlite-store-busy-timeout'):
                with open_uri_transaction(missing_uri, write=False, busy_timeout_ms=True):
                    pass

            wal_path = Path(folder) / 'wal-default.sqlite'
            wconn = sqlite3.connect(str(wal_path), isolation_level=None)
            try:
                wconn.execute('PRAGMA journal_mode = WAL')
                wconn.execute('PRAGMA main.synchronous = NORMAL')
                wconn.execute('CREATE TABLE t (id INTEGER)')
            finally:
                wconn.close()
            # With set_synchronous=True, open_uri_transaction upgrades synchronous to FULL and succeeds.
            with open_uri_transaction(wal_path.resolve().as_uri(), write=True, set_synchronous=True) as db:
                self.assertIn(db.execute('PRAGMA main.synchronous').fetchone()[0], (2, 3))

    def test_existing_conn_transaction_guards(self):
        conn = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(conn.close)

        with existing_conn_transaction(
            conn,
            write=True,
            tx_reason='tx-err',
            isolation_reason='iso-err',
            journal_reason='journal-err',
            synchronous_reason='sync-err',
            allow_memory_journal='memory_only',
            check_synchronous=True,
        ):
            conn.execute('CREATE TABLE t (id INTEGER)')

        with self.assertRaisesRegex(ValueError, 'sqlite-store-memory-journal-policy'):
            with existing_conn_transaction(conn, write=False, allow_memory_journal='invalid-policy'):
                pass

        with self.assertRaisesRegex(ValueError, 'journal-err'):
            with existing_conn_transaction(
                conn,
                write=True,
                journal_reason='journal-err',
                allow_memory_journal='never',
            ):
                pass

        conn.execute('PRAGMA main.synchronous = NORMAL')
        with self.assertRaisesRegex(ValueError, 'sync-err'):
            with existing_conn_transaction(
                conn,
                write=True,
                synchronous_reason='sync-err',
                allow_memory_journal='memory_only',
                check_synchronous=True,
            ):
                pass

        with self.assertRaisesRegex(ValueError, 'sync-err'):
            with existing_conn_transaction(
                conn,
                write=False,
                synchronous_reason='sync-err',
                journal_reason='journal-err',
                allow_memory_journal='never',
                check_durability_on_read=True,
                synchronous_first=True,
            ):
                pass

        with existing_conn_transaction(
            conn,
            write=True,
            synchronous_reason='sync-err',
            allow_memory_journal='memory_only',
            check_synchronous=True,
            check_synchronous_on_memory=False,
        ):
            pass

        conn.execute('PRAGMA main.synchronous = FULL')
        conn.execute('PRAGMA read_uncommitted = 1')
        with self.assertRaisesRegex(ValueError, 'iso-err'):
            with existing_conn_transaction(conn, write=False, isolation_reason='iso-err'):
                pass

        conn.execute('PRAGMA read_uncommitted = 0')
        conn.execute('BEGIN')
        try:
            with self.assertRaisesRegex(ValueError, 'tx-err'):
                with existing_conn_transaction(conn, write=False, tx_reason='tx-err'):
                    pass
        finally:
            conn.execute('ROLLBACK')

        class CustomReject(ValueError):
            def __init__(self, code):
                super().__init__('prefixed:' + code)
                self.code = code

        with self.assertRaises(CustomReject) as ctx:
            with existing_conn_transaction(
                conn,
                write=True,
                journal_reason='unsafe-journal',
                allow_memory_journal='never',
                error_factory=CustomReject,
            ):
                pass
        self.assertEqual(ctx.exception.code, 'unsafe-journal')

        conn.execute('PRAGMA main.synchronous = NORMAL')
        with self.assertRaises(CustomReject) as ctx:
            with existing_conn_transaction(
                conn,
                write=False,
                synchronous_reason='unsafe-synchronous',
                allow_memory_journal='memory_only',
                check_durability_on_read=True,
                synchronous_first=True,
                error_factory=CustomReject,
            ):
                pass
        self.assertEqual(ctx.exception.code, 'unsafe-synchronous')
        conn.execute('PRAGMA main.synchronous = FULL')

        conn.execute('PRAGMA read_uncommitted = 1')
        with self.assertRaises(CustomReject) as ctx:
            with existing_conn_transaction(
                conn,
                write=False,
                isolation_reason='unsafe-isolation',
                error_factory=CustomReject,
            ):
                pass
        self.assertEqual(ctx.exception.code, 'unsafe-isolation')
        conn.execute('PRAGMA read_uncommitted = 0')

        conn.execute('BEGIN')
        try:
            with self.assertRaises(CustomReject) as ctx:
                with existing_conn_transaction(
                    conn,
                    write=False,
                    tx_reason='connection-transaction',
                    error_factory=CustomReject,
                ):
                    pass
            self.assertEqual(ctx.exception.code, 'connection-transaction')
        finally:
            conn.execute('ROLLBACK')

    def test_load_event_outbox_rows_rejects_extra_table_oversize_and_count(self):
        with tempfile.TemporaryDirectory() as folder:
            uri = (Path(folder) / 'tables.sqlite').resolve().as_uri()
            binding = canonical_json({'scope': 'tables'})
            with open_uri_transaction(uri, write=True, create=True) as db:
                init_event_outbox_tables(db, binding, not_empty_reason='not-empty')
                db.execute('CREATE TABLE main.unexpected (id INTEGER)')

            with open_uri_transaction(uri, write=False) as db:
                with self.assertRaisesRegex(ValueError, 'extra-tables'):
                    load_event_outbox_rows(
                        db,
                        binding,
                        max_record=64,
                        max_events=4,
                        tables_reason='extra-tables',
                        binding_reason='bad-binding',
                        record_size_reason='bad-size',
                        history_count_reason='bad-count',
                    )

            with open_uri_transaction(uri, write=True) as db:
                db.execute('DROP TABLE main.unexpected')
                db.execute('INSERT INTO main.events VALUES (1, ?, ?)', ('r1', b'x' * 65))
                db.execute('INSERT INTO main.outbox VALUES (1, ?)', (b'm1',))

            with open_uri_transaction(uri, write=False) as db:
                with self.assertRaisesRegex(ValueError, 'bad-size'):
                    load_event_outbox_rows(
                        db,
                        binding,
                        max_record=64,
                        max_events=4,
                        tables_reason='extra-tables',
                        binding_reason='bad-binding',
                        record_size_reason='bad-size',
                        history_count_reason='bad-count',
                    )

            with open_uri_transaction(uri, write=True) as db:
                db.execute('UPDATE main.events SET content = ? WHERE sequence = 1', (b'ok',))
                db.execute('INSERT INTO main.events VALUES (2, ?, ?)', ('r2', b'ok2'))
                db.execute('INSERT INTO main.outbox VALUES (2, ?)', (b'm2',))

            with open_uri_transaction(uri, write=False) as db:
                with self.assertRaisesRegex(ValueError, 'bad-count'):
                    load_event_outbox_rows(
                        db,
                        binding,
                        max_record=64,
                        max_events=1,
                        tables_reason='extra-tables',
                        binding_reason='bad-binding',
                        record_size_reason='bad-size',
                        history_count_reason='bad-count',
                    )


if __name__ == '__main__':
    unittest.main()
