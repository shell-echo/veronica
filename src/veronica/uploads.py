"""Private signed-upload transactions. Only verified complete files enter the workspace."""
import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import hashlib
import json
from pathlib import Path
import re
import shlex
import sqlite3
import threading
import time
from uuid import uuid4

from veronica.adapters.document_conversion_boundary import convert, FORMATS
from veronica.adapters.sandbox_boundary import MAX_EXEC_COMMAND_BYTES

CHUNK = 32768
LIMIT = 16 << 20


def upload_route(parts):
    return (len(parts) in (7, 8, 9) and parts[:2] == ['v1', 'tenants']
            and parts[3:5] == ['agent', 'sessions'] and parts[6] == 'uploads')


def put_file(execute, name, data):
    script = Path(__file__).with_name('adapters').joinpath('upload_worker.py').read_text()
    digest = hashlib.sha256(data).hexdigest()
    tmp = '.upload-' + hashlib.sha256(name.encode()).hexdigest()

    def send(offset, part, final):
        cmd = shlex.join(['python3', '-B', '-I', '-c', script, name, tmp, str(offset),
                          base64.b64encode(part).decode(), digest if final else ''])
        if len(cmd.encode()) > MAX_EXEC_COMMAND_BYTES:
            raise ValueError('upload-command-limit')
        runner = getattr(execute, 'cleanup', execute) if offset < 0 else execute
        result = runner(command=cmd, capability='coding', timeout_seconds=20)['exec']['result']
        if result.get('exit_code') != 0:
            raise ValueError('upload-install-failed')

    try:
        for pos in range(0, max(1, len(data)), 18 * 1024):
            part = data[pos:pos + 18 * 1024]
            send(pos, part, pos + len(part) == len(data))
    except Exception:
        try:
            send(-1, b'', False)
        except Exception:
            pass
        raise
    return '/mnt/user-data/uploads/' + name


def _enter_upload_lock(lock):
    """Support either a lock factory (re-acquiring from a ref-counted lock pool) or a direct context manager."""
    return lock() if callable(lock) else lock


class UploadStore:
    def __init__(self, root, clock=time.time, *, lifecycle=None):
        self.path = Path(root) / 'uploads.sqlite'
        self.clock = clock
        self._lifecycle = lifecycle
        self.pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='document')
        self.stop = threading.Event()
        self.guard = threading.Lock()
        self.worker = None
        if self._lifecycle is not None:
            self._lifecycle.register_drain_hook(self.signal_stop)
        if self.path.exists():
            with self.db():
                pass
            self._start()

    def signal_stop(self):
        self.stop.set()

    def _start(self):
        with self.guard:
            if self.worker is not None or self.stop.is_set():
                return
            lease = (
                self._lifecycle.try_acquire_background_lease(interruptible=True)
                if self._lifecycle is not None
                else None
            )
            if self._lifecycle is not None and lease is None:
                return

            def _sweep_entry():
                try:
                    self._sweep()
                finally:
                    if lease is not None:
                        lease.release()

            worker = threading.Thread(target=_sweep_entry, daemon=True, name='upload-expiry')
            try:
                worker.start()
            except BaseException:
                if lease is not None:
                    lease.release()
                raise
            self.worker = worker

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path, timeout=20)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('PRAGMA secure_delete=ON')
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS uploads (id TEXT PRIMARY KEY, tenant TEXT, sid TEXT, '
                       'principal TEXT, request TEXT, spec TEXT, expires INTEGER, result TEXT, grant_id TEXT, '
                       'UNIQUE(tenant,sid,principal,request))')
            db.execute('CREATE TABLE IF NOT EXISTS chunks (id TEXT REFERENCES uploads ON DELETE CASCADE, '
                       'idx INTEGER, data BLOB, PRIMARY KEY(id,idx))')
            now = int(self.clock())
            db.execute('DELETE FROM uploads WHERE expires<=?', (now,))
            db.execute("""UPDATE uploads SET result=json_set(result,'$.conversion','failed')
                          WHERE json_extract(result,'$.conversion')='pending'
                          AND json_extract(result,'$.deadline')<=?""", (now,))
            yield db

    def _sweep(self):
        while not self.stop.wait(60):
            try:
                with self.db():
                    pass
            except sqlite3.OperationalError:
                continue

    def close(self):
        self.stop.set()
        self.pool.shutdown(wait=False, cancel_futures=True)

    def erase(self, tenant, sid):
        if self.path.exists():
            with self.db() as db:
                db.execute('DELETE FROM uploads WHERE tenant=? AND sid=?', (tenant, sid))

    def revoke(self, tenant, grant):
        if self.path.exists():
            with self.db() as db:
                db.execute('DELETE FROM uploads WHERE tenant=? AND grant_id=?', (tenant, grant))

    def dispatch(self, owner, route, payload, execute, lock, authorize, *, delete=False):
        self._start()
        with _enter_upload_lock(lock):
            grant = authorize()
            if not route and not delete:
                return self._create(owner, payload, grant)
            uid = route[0]
            with self.db() as db:
                row = db.execute('SELECT * FROM uploads WHERE id=? AND tenant=? AND sid=? AND principal=?',
                                 (uid, *owner)).fetchone()
                if not row or row['grant_id'] != grant:
                    raise FileNotFoundError('upload-not-found')
                if delete and len(route) == 1:
                    if row['result']:
                        raise ValueError('upload-already-completed')
                    db.execute('DELETE FROM uploads WHERE id=?', (uid,))
                    return dict(cancelled=True)
                spec = json.loads(row['spec'])
                size = spec['size']
                if route[1:] == ['chunks'] and not delete:
                    if row['result'] or set(payload) != {'index', 'content_base64'}:
                        raise ValueError('invalid-upload-chunk')
                    index = payload['index']
                    encoded = payload['content_base64']
                    if type(index) is not int or not 0 <= index * CHUNK < size or not isinstance(encoded, str):
                        raise ValueError('invalid-upload-index')
                    raw = base64.b64decode(encoded, validate=True)
                    if len(raw) != min(CHUNK, size - index * CHUNK) or base64.b64encode(raw).decode() != encoded:
                        raise ValueError('invalid-upload-chunk-size')
                    db.execute('INSERT OR IGNORE INTO chunks VALUES (?,?,?)', (uid, index, raw))
                    if db.execute('SELECT data FROM chunks WHERE id=? AND idx=?', (uid, index)).fetchone()[0] != raw:
                        raise ValueError('upload-chunk-conflict')
                    return dict(upload_id=uid, index=index)
                if route[1:] != ['complete'] or payload or delete:
                    raise ValueError('invalid-upload-operation')
                if row['result']:
                    saved = json.loads(row['result'])
                    if saved['installation'] == 'ready':
                        return saved
                data = b''.join(r[0] for r in db.execute('SELECT data FROM chunks WHERE id=? ORDER BY idx', (uid,)))
                if len(data) != size or hashlib.sha256(data).hexdigest() != spec['sha256']:
                    raise ValueError('upload-incomplete-or-mismatch')

                # The upload is durably complete before any sandbox copy is attempted.
                # A retry can finish the installation without reopening chunk writes.
                db.execute('UPDATE uploads SET result=?, expires=? WHERE id=?',
                           (json.dumps(dict(installation='verified')), int(self.clock()) + 3600, uid))
            name = uid + '-' + spec['filename']
            path = put_file(execute, name, data)
            fmt = Path(name).suffix.lower()
            result = dict(upload_id=uid, installation='ready', deadline=int(self.clock()) + 300, path=path, byte_length=size, sha256=spec['sha256'],
                          conversion='pending' if fmt in FORMATS else 'unsupported', untrusted=True)
            with self.db() as db:
                receipt = db.execute('SELECT result FROM uploads WHERE id=?', (uid,)).fetchone()
                if not receipt:
                    raise ValueError('upload-expired')
                if json.loads(receipt[0])['installation'] == 'ready':
                    return json.loads(receipt[0])
                db.execute('UPDATE uploads SET result=? WHERE id=?', (json.dumps(result), uid))
                db.execute('DELETE FROM chunks WHERE id=?', (uid,))
            if fmt in FORMATS:
                lease = (
                    self._lifecycle.try_acquire_background_lease(interruptible=False)
                    if self._lifecycle is not None
                    else None
                )
                if self._lifecycle is None or lease is not None:
                    def _run_companion():
                        try:
                            if self.stop.is_set():
                                return
                            self._companion(fmt, data, name, execute, lock, authorize, dict(result))
                        finally:
                            if lease is not None:
                                lease.release()

                    try:
                        self.pool.submit(_run_companion)
                    except BaseException:
                        if lease is not None:
                            lease.release()
                        raise
            return result

    def _create(self, owner, payload, grant):
        if set(payload) != {'filename', 'size', 'sha256', 'idempotency_key'}:
            raise ValueError('invalid-upload')
        name, size, digest, key = (payload[k] for k in ('filename', 'size', 'sha256', 'idempotency_key'))
        if (not isinstance(name, str) or not re.fullmatch(r'[\w.() -]+', name) or name in ('.', '..')
                or len(name.encode()) > 160 or type(size) is not int or not 0 <= size <= LIMIT
                or not isinstance(key, str) or not re.fullmatch(r'[\w-]{1,100}', key)
                or not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest)):
            raise ValueError('invalid-upload-spec')
        spec = json.dumps(payload, sort_keys=True)
        with self.db() as db:
            rows = db.execute('SELECT * FROM uploads WHERE tenant=? AND sid=? AND principal=?', owner).fetchall()
            for row in rows:
                if row['request'] == key:
                    if row['spec'] != spec:
                        raise ValueError('upload-request-conflict')
                    return dict(upload_id=row['id'], expires=row['expires'], chunk_size=CHUNK)
            if len(rows) >= 64 or sum(json.loads(r['spec'])['size'] for r in rows) + size > 64 << 20:
                raise ValueError('upload-quota')
            uid, expires = 'up_' + uuid4().hex, int(self.clock()) + 3600
            db.execute('INSERT INTO uploads VALUES (?,?,?,?,?,?,?,NULL,?)', (uid, *owner, key, spec, expires, grant))
            return dict(upload_id=uid, expires=expires, chunk_size=CHUNK)

    def _companion(self, fmt, data, name, execute, lock, authorize, result):
        status, text = convert(data, fmt)
        with _enter_upload_lock(lock):
            if self.stop.is_set():
                return
            try:
                authorize()
                with self.db() as db:
                    if not db.execute("SELECT id FROM uploads WHERE id=? AND json_extract(result,'$.conversion')='pending'",
                                      (result['upload_id'],)).fetchone():
                        return
                if text:
                    result['companion'] = put_file(execute, name + '.md', text)
            except Exception:
                status = 'failed'
            with self.db() as db:
                db.execute('UPDATE uploads SET result=? WHERE id=?',
                           (json.dumps(dict(result, conversion=status)), result['upload_id']))
