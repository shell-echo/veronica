"""Synthetic durable lease authority. Never a Veronica Contract."""
import json
import os
from pathlib import Path
import secrets
import sqlite3
import sys
import time


def allowed(state, grant, now):
    return (isinstance(grant, dict) and state is not None and state['active'] and
            type(now) is int and now < state['expires'] and
            all(grant.get(k) == state[k] for k in ('resource', 'subject', 'scope', 'generation', 'token', 'head')))


def step(state, request):
    op = request['op']; now = request['now']
    if type(now) is not int or now < 0:
        raise ValueError('invalid synthetic clock')
    head = 0 if state is None else state['head']
    if op == 'acquire':
        if request['expected'] != head or (state is not None and state['active']):
            return state, {'accepted': False, 'reason': 'cas-conflict'}
        state = dict(resource=request['resource'], subject=request['subject'], scope=request['scope'],
                     generation=1 if state is None else state['generation']+1, token=secrets.token_hex(16),
                     head=head+1, expires=now+10, active=True)
    elif op == 'expire':
        if state is None or request['expected'] != head or now < state['expires'] or not state['active']:
            return state, {'accepted': False, 'reason': 'expiry-cas-rejected'}
        state = dict(state, active=False, head=head+1, token='expired')
    elif op in ('authorize', 'renew'):
        if not allowed(state, request.get('grant'), now):
            return state, {'accepted': False, 'reason': 'authorization-rejected'}
        if op == 'renew':
            state = dict(state, head=head+1, generation=state['generation']+1,
                         token=secrets.token_hex(16), expires=now+10)
    else:
        raise ValueError('unknown operation')
    return state, {'accepted': True, 'state': state}


def serve(root):
    db = sqlite3.connect(str(root/'lease.db'), isolation_level=None)
    db.execute('PRAGMA synchronous=FULL'); db.execute('PRAGMA journal_mode=DELETE')
    db.execute('CREATE TABLE IF NOT EXISTS lease (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)')
    (root/'ready').write_text('ready\n')
    while True:
        for path in sorted(root.glob('req-*.json')):
            response = path.with_name(path.name.replace('req-', 'res-'))
            if response.exists():
                continue
            if path.is_symlink() or path.stat().st_size > 8192:
                raise ValueError('request boundary')
            request = json.loads(path.read_text())
            db.execute('BEGIN IMMEDIATE')
            try:
                row = db.execute('SELECT body FROM lease WHERE id=1').fetchone()
                state, result = step(None if row is None else json.loads(row[0]), request)
                if state is not None:
                    db.execute('INSERT OR REPLACE INTO lease VALUES (1,?)', (json.dumps(state),))
                db.execute('COMMIT')
            except BaseException:
                db.execute('ROLLBACK'); raise
            temporary = response.with_suffix('.tmp')
            with temporary.open('x') as out:
                json.dump(result, out, sort_keys=True); out.write('\n'); out.flush(); os.fsync(out.fileno())
            os.rename(temporary, response)
        time.sleep(.01)


if __name__ == '__main__':
    serve(Path(sys.argv[1]))
