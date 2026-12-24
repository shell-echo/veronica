"""Local, disposable context projections. The session tree and usage ledger remain authoritative."""
import json
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class ContextStore:
    def __init__(self, root: Path):
        self.path = root / 'context_insights.sqlite'
        self.legacy = root / 'context_checkpoints.json'

    @contextmanager
    def transaction(self):
        try:
            with self._transaction() as db:
                yield db
        except (sqlite3.Error, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise OSError('context-projection-unavailable') from exc

    @contextmanager
    def _transaction(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.execute('PRAGMA secure_delete=ON')
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS projections (sid TEXT PRIMARY KEY, body TEXT, erased INTEGER)')
            yield db

    def _read(self, db, sid):
        row = db.execute('SELECT body, erased FROM projections WHERE sid=?', (sid,)).fetchone()
        if row:
            return {} if row[1] else json.loads(row[0])
        # Legacy anchors have no reliable branch scope. Replay the immutable messages.
        return {}

    def read(self, sid):
        if not self.path.exists():
            return {}
        try:
            with closing(sqlite3.connect(self.path.absolute().as_uri() + '?mode=ro', uri=True, timeout=0.25)) as db:
                return self._read(db, sid)
        except (sqlite3.Error, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise OSError('context-projection-unavailable') from exc

    def update(self, sid, change):
        with self.transaction() as db:
            if db.execute('SELECT 1 FROM projections WHERE sid=? AND erased=1', (sid,)).fetchone():
                return False
            prior = self._read(db, sid)
            state = change(prior)
            db.execute('INSERT OR REPLACE INTO projections VALUES (?, ?, 0)',
                       (sid, json.dumps(state, separators=(',', ':'))))
            return True

    def clear(self, sid, *, erase):
        with self.transaction() as db:
            if erase:
                # Fence late writes independently of any unreadable legacy metadata.
                db.execute('INSERT OR REPLACE INTO projections VALUES (?, NULL, 1)', (sid,))
                removed = True
            else:
                prior = self._read(db, sid)
                removed = bool(prior.get('checkpoints'))
                if prior:
                    db.execute('INSERT OR REPLACE INTO projections VALUES (?, ?, 0)',
                               (sid, json.dumps(dict(records=prior.get('records', []), checkpoints=[],
                                                generation=prior.get('generation', 0) + 1))))
        if self.legacy.exists():
            with self.transaction():
                data = json.loads(self.legacy.read_text(encoding='utf-8'))
                if not isinstance(data, dict):
                    raise OSError('invalid-legacy-context-store')
                if sid in data:
                    del data[sid]
                    removed = True
                    tmp = self.legacy.with_suffix('.json.tmp')
                    tmp.write_text(json.dumps(data), encoding='utf-8')
                    os.replace(tmp, self.legacy)
        return removed
