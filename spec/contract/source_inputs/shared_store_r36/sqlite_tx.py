"""Shared SQLite transaction, canonical JSON, digest, and event/outbox helpers for r36 stores."""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import sqlite3


DURABLE_JOURNAL_MODES = frozenset(('delete', 'truncate', 'persist', 'wal'))
EVENT_OUTBOX_TABLES = frozenset(('binding', 'events', 'outbox'))


def _require(condition, reason, error_factory=ValueError):
    if not condition:
        raise error_factory(reason)


def canonical_json(value) -> bytes:
    """Serialize a JSON-compatible value into deterministic ASCII bytes without NaN."""
    return json.dumps(
        value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False,
    ).encode('ascii')


def sha256_digest(data: bytes) -> str:
    """Return the canonical sha256:<hex> digest string for bytes."""
    if type(data) is not bytes:
        raise TypeError('digest input must be bytes')
    return 'sha256:' + hashlib.sha256(data).hexdigest()


@contextmanager
def open_uri_transaction(
    uri,
    *,
    write=False,
    create=False,
    isolation_reason='sqlite-store-isolation',
    durability_reason='sqlite-store-durability',
    journal_reason=None,
    open_reason=None,
    set_synchronous=True,
    busy_timeout_ms=None,
    read_commit=True,
    read_statement='BEGIN',
    timeout=None,
):
    """Open a URI-backed SQLite connection with isolation, durability, and rollback guards."""
    _require(not (create and not write), 'sqlite-store-mode')
    _require(read_statement in ('BEGIN', 'BEGIN DEFERRED'), 'sqlite-store-read-statement')
    if busy_timeout_ms is not None:
        _require(type(busy_timeout_ms) is int and busy_timeout_ms >= 0, 'sqlite-store-busy-timeout')
    mode = 'rwc' if create else ('rw' if write else 'ro')
    connect_kwargs = {'uri': True, 'isolation_level': None}
    if timeout is not None:
        connect_kwargs['timeout'] = timeout
    try:
        db = sqlite3.connect(f'{uri}?mode={mode}', **connect_kwargs)
    except sqlite3.Error as error:
        if open_reason is not None:
            raise ValueError(open_reason) from error
        raise

    in_tx = False
    try:
        if busy_timeout_ms is not None:
            db.execute(f'PRAGMA busy_timeout = {int(busy_timeout_ms)}')
        _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), isolation_reason)
        if write and set_synchronous:
            db.execute('PRAGMA main.synchronous = FULL')
        db.execute('BEGIN IMMEDIATE' if write else read_statement)
        in_tx = True
        if write:
            journal_row = db.execute('PRAGMA main.journal_mode').fetchone()
            journal_ok = (
                journal_row is not None
                and str(journal_row[0]).lower() in DURABLE_JOURNAL_MODES
            )
            sync_row = db.execute('PRAGMA main.synchronous').fetchone()
            sync_ok = sync_row is not None and sync_row[0] in (2, 3)
            if journal_reason is not None:
                _require(sync_ok, durability_reason)
                _require(journal_ok, journal_reason)
            else:
                _require(journal_ok and sync_ok, durability_reason)
        yield db
        if in_tx:
            db.execute('COMMIT' if (write or read_commit) else 'ROLLBACK')
            in_tx = False
    except BaseException:
        if in_tx or db.in_transaction:
            try:
                db.execute('ROLLBACK')
            except sqlite3.Error:
                pass
        raise
    finally:
        db.close()


@contextmanager
def existing_conn_transaction(
    db,
    *,
    write=False,
    tx_reason='sqlite-store-transaction',
    isolation_reason='sqlite-store-isolation',
    journal_reason='sqlite-store-journal',
    synchronous_reason='sqlite-store-synchronous',
    allow_memory_journal='never',
    check_synchronous=True,
    check_durability_on_read=False,
    synchronous_first=False,
    check_synchronous_on_memory=True,
    error_factory=ValueError,
):
    """Run a guarded transaction on an existing autocommit SQLite connection."""
    _require(allow_memory_journal in ('never', 'memory_only', 'always'), 'sqlite-store-memory-journal-policy')
    _require(db.isolation_level is None and not db.in_transaction, tx_reason, error_factory)
    _require(db.execute('PRAGMA read_uncommitted').fetchone() == (0,), isolation_reason, error_factory)
    db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
    try:
        if write or check_durability_on_read:
            filename = next(r[2] for r in db.execute('PRAGMA database_list') if r[1] == 'main')

            def _check_journal():
                mode_row = db.execute('PRAGMA main.journal_mode').fetchone()
                mode = '' if mode_row is None else str(mode_row[0]).lower()
                if mode in DURABLE_JOURNAL_MODES:
                    journal_ok = True
                elif mode == 'memory' and allow_memory_journal == 'always':
                    journal_ok = True
                elif mode == 'memory' and allow_memory_journal == 'memory_only':
                    journal_ok = not filename
                else:
                    journal_ok = False
                _require(journal_ok, journal_reason, error_factory)

            def _check_sync():
                if not check_synchronous:
                    return
                if not check_synchronous_on_memory and not filename:
                    return
                sync_row = db.execute('PRAGMA main.synchronous').fetchone()
                _require(sync_row is not None and sync_row[0] in (2, 3), synchronous_reason, error_factory)

            if synchronous_first:
                _check_sync()
                _check_journal()
            else:
                _check_journal()
                _check_sync()
        yield db
        db.execute('COMMIT')
    except BaseException:
        if db.in_transaction:
            try:
                db.execute('ROLLBACK')
            except sqlite3.Error:
                pass
        raise


def init_event_outbox_tables(db, binding_bytes, *, not_empty_reason):
    """Initialize canonical main.binding, main.events, and main.outbox tables in an empty store."""
    _require(not db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone(), not_empty_reason)
    db.execute('CREATE TABLE main.binding (content BLOB NOT NULL, event_count INTEGER NOT NULL, head TEXT)')
    db.execute('''CREATE TABLE main.events (
        sequence INTEGER PRIMARY KEY, request TEXT NOT NULL UNIQUE, content BLOB NOT NULL
    )''')
    db.execute('CREATE TABLE main.outbox (sequence INTEGER PRIMARY KEY, message BLOB NOT NULL)')
    db.execute('INSERT INTO main.binding VALUES (?, 0, NULL)', (binding_bytes,))


def load_event_outbox_rows(
    db,
    expected_binding,
    *,
    max_record,
    max_events,
    binding_reason,
    record_size_reason,
    history_count_reason,
    tables_reason=None,
    check_tables=True,
):
    """Verify table set, binding row, record blob sizes, and return bounded (binding, events, outbox)."""
    if check_tables:
        _require(
            {row[0] for row in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
            == EVENT_OUTBOX_TABLES,
            tables_reason or binding_reason,
        )
    stored = db.execute('SELECT content, event_count, head FROM main.binding LIMIT 2').fetchall()
    _require(len(stored) == 1 and stored[0][0] == expected_binding, binding_reason)
    _require(
        not db.execute(
            "SELECT 1 FROM main.events WHERE typeof(content) <> 'blob' OR length(content) > ? LIMIT 1",
            (max_record,),
        ).fetchone()
        and not db.execute(
            "SELECT 1 FROM main.outbox WHERE typeof(message) <> 'blob' OR length(message) > ? LIMIT 1",
            (max_record,),
        ).fetchone(),
        record_size_reason,
    )
    events = db.execute(
        'SELECT sequence, request, content FROM main.events ORDER BY sequence LIMIT ?',
        (max_events + 1,),
    ).fetchall()
    outbox = db.execute(
        'SELECT sequence, message FROM main.outbox ORDER BY sequence LIMIT ?',
        (max_events + 1,),
    ).fetchall()
    _require(len(events) == len(outbox) <= max_events, history_count_reason)
    return stored[0], events, outbox
