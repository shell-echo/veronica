"""Independent current checkpoint for a selected Workspace delivery journal."""

from dataclasses import dataclass
from pathlib import Path
import re
import secrets

from .context_merge_store import _sqlite_transaction


@dataclass(frozen=True)
class JournalCheckpoint:
    revision: int
    digest: str


class DeliveryCheckpointStore:
    """Retain a forward-only checkpoint in a separately selected SQLite file."""

    def __init__(self, path, *, identity=None, create=False):
        if (type(create) is not bool or (create and identity is not None)
                or (not create and (type(identity) is not str or re.fullmatch(r'[a-f0-9]{64}', identity) is None))):
            raise ValueError('workspace-checkpoint-store-selection')
        self._uri = Path(path).resolve().as_uri()
        self._identity = secrets.token_hex(32) if create else identity
        with _sqlite_transaction(self._uri, write=create, create=create) as db:
            if create:
                if db.execute('SELECT 1 FROM main.sqlite_master LIMIT 1').fetchone():
                    raise ValueError('workspace-checkpoint-store-not-empty')
                db.execute('CREATE TABLE checkpoint_binding (identity TEXT NOT NULL)')
                db.execute('INSERT INTO main.checkpoint_binding VALUES (?)', (self._identity,))
                db.execute('''CREATE TABLE delivery_checkpoint (
                    message TEXT PRIMARY KEY, journal_uri TEXT NOT NULL, journal_identity TEXT NOT NULL,
                    revision INTEGER NOT NULL, digest TEXT NOT NULL
                )''')
            self._bound(db)

    @property
    def binding(self):
        return self._uri, self._identity

    def _bound(self, db):
        if db.execute('SELECT identity FROM main.checkpoint_binding LIMIT 2').fetchall() != [(self._identity,)]:
            raise ValueError('workspace-checkpoint-store-binding')

    def _current(self, db, message, journal):
        self._bound(db)
        row = db.execute('''SELECT revision, digest FROM main.delivery_checkpoint
            WHERE message = ? AND journal_uri = ? AND journal_identity = ?''', (message, *journal)).fetchone()
        if row is None:
            raise ValueError('workspace-checkpoint-missing')
        return JournalCheckpoint(*row)

    def _enroll(self, message, journal, checkpoint):
        if checkpoint.revision != 0:
            raise ValueError('workspace-checkpoint-initial-revision')
        with _sqlite_transaction(self._uri, write=True) as db:
            self._bound(db)
            db.execute('INSERT INTO main.delivery_checkpoint VALUES (?, ?, ?, ?, ?)',
                       (message, *journal, checkpoint.revision, checkpoint.digest))
            if self._current(db, message, journal) != checkpoint:
                raise ValueError('workspace-checkpoint-enrollment')

    def _require_current(self, message, journal, checkpoint):
        with _sqlite_transaction(self._uri) as db:
            if self._current(db, message, journal) != checkpoint:
                raise ValueError('workspace-checkpoint-mismatch')

    def _advance(self, message, journal, predecessor, successor):
        if successor.revision != predecessor.revision + 1:
            raise ValueError('workspace-checkpoint-successor')
        with _sqlite_transaction(self._uri, write=True) as db:
            if self._current(db, message, journal) != predecessor:
                raise ValueError('workspace-checkpoint-predecessor')
            db.execute('UPDATE main.delivery_checkpoint SET revision = ?, digest = ? WHERE message = ?',
                       (successor.revision, successor.digest, message))
            if self._current(db, message, journal) != successor:
                raise ValueError('workspace-checkpoint-advance')
