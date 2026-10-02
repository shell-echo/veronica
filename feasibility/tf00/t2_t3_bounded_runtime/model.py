"""Synthetic owner-side state for TF00 experiments, never a platform Contract.

SQLite is an experiment-local commit oracle. Framework timers/history are not
inputs to the authoritative projection. Durable-engine behavior is tested by a
separate adapter; passing these functions alone does not establish T2/T3 pass.
"""
import hashlib
import json
import sqlite3
from pathlib import Path

T2_FIELDS = ('lifecycle_revision', 'lease_id', 'generation', 'fencing_token',
             'cancellation_revision', 'completion_revision', 'platform_watermark')
T3_FIELDS = ('lifecycle_revision', 'cancellation_revision', 'delivery_revision',
             'partial_delivery_digest', 'final_receipt_digest', 'usage_revision', 'resume_cursor')
CHECKPOINT_V1 = 'veronica-tf00-t2-checkpoint-v1'
CHECKPOINT_V2 = 'veronica-tf00-t2-checkpoint-v2'
MAX_CHUNKS = 8
MAX_QUEUE = 2


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def digest(value):
    return 'sha256:' + hashlib.sha256(canonical(value).encode()).hexdigest()


def initial(hypothesis):
    if hypothesis == 'T2':
        return dict(lifecycle_revision=0, lease_id='synthetic-lease-a', generation=1,
                    fencing_token='synthetic-fence-1', cancellation_revision=0,
                    completion_revision=0, platform_watermark=0, phase='active',
                    checkpoint_format=CHECKPOINT_V1)
    if hypothesis == 'T3':
        return dict(lifecycle_revision=0, cancellation_revision=0, delivery_revision=0,
                    partial_delivery_digest=digest([]), final_receipt_digest=None,
                    usage_revision=0, resume_cursor=0, phase='active', chunks=[], queue=[],
                    usage_ids=[], chunk_ids={})
    raise ValueError('unknown hypothesis')


def projection(hypothesis, state):
    fields = T2_FIELDS if hypothesis == 'T2' else T3_FIELDS
    return {key: state[key] for key in fields}


def evolve(hypothesis, state, event):
    """Return an independent successor and outcome; rejection never mutates input."""
    next_state = json.loads(canonical(state))
    operation = event.get('op')
    if hypothesis == 'T2':
        if operation == 'observe':
            return next_state, 'observation-only'
        if event.get('generation') != state['generation'] or event.get('fencing_token') != state['fencing_token']:
            return next_state, 'stale-fence'
        if event.get('expected_revision') != state['lifecycle_revision']:
            return next_state, 'stale-revision'
        if operation == 'cancel' and state['phase'] in ('active', 'paused'):
            next_state['phase'] = 'cancelled'
            next_state['cancellation_revision'] = state['lifecycle_revision'] + 1
            next_state['generation'] += 1
            next_state['fencing_token'] = 'synthetic-fence-' + str(next_state['generation'])
        elif operation == 'pause' and state['phase'] == 'active':
            next_state['phase'] = 'paused'
        elif operation == 'resume' and state['phase'] == 'paused':
            next_state['phase'] = 'active'
        elif operation == 'checkpoint' and state['phase'] == 'active':
            pass
        elif operation == 'complete' and state['phase'] == 'active':
            next_state['phase'] = 'complete'
            next_state['completion_revision'] = state['lifecycle_revision'] + 1
        else:
            return next_state, 'lifecycle-rejected'
        next_state['lifecycle_revision'] += 1
        next_state['platform_watermark'] += 1
        return next_state, 'applied'
    if hypothesis != 'T3':
        raise ValueError('unknown hypothesis')
    if operation in ('disconnect', 'reconnect', 'observe'):
        return next_state, 'observation-only'
    if operation == 'usage':
        if event['usage_id'] in state['usage_ids']:
            return next_state, 'duplicate-usage'
        if len(state['usage_ids']) >= MAX_CHUNKS:
            return next_state, 'usage-capacity'
        next_state['usage_ids'].append(event['usage_id'])
        next_state['usage_revision'] += 1
        return next_state, 'usage-applied'
    if operation == 'cancel':
        if state['phase'] != 'active':
            return next_state, 'lifecycle-rejected'
        next_state['phase'] = 'cancelled'
        next_state['lifecycle_revision'] += 1
        next_state['cancellation_revision'] = next_state['lifecycle_revision']
        next_state['queue'] = []
        return next_state, 'cancelled'
    if state['phase'] != 'active':
        return next_state, 'lifecycle-rejected'
    if operation == 'resume':
        if event.get('cursor') != state['resume_cursor'] or event.get('digest') != state['partial_delivery_digest']:
            return next_state, 'cursor-mismatch'
        return next_state, 'resume-accepted'
    if operation == 'enqueue':
        if len(state['queue']) >= MAX_QUEUE:
            return next_state, 'backpressure'
        next_state['queue'].append(event['chunk'])
        return next_state, 'queued'
    if operation == 'drop-queue':
        next_state['queue'] = []
        return next_state, 'queue-cleaned'
    if operation == 'final':
        if state['queue'] or event.get('cursor') != state['resume_cursor'] or event.get('digest') != state['partial_delivery_digest']:
            return next_state, 'final-rejected'
        next_state['phase'] = 'complete'
        next_state['lifecycle_revision'] += 1
        next_state['final_receipt_digest'] = digest({'chunks': state['chunks'], 'cursor': state['resume_cursor']})
        return next_state, 'final-applied'
    if operation != 'chunk':
        return next_state, 'operation-rejected'
    chunk_id, payload = event.get('chunk_id'), event.get('payload')
    if not isinstance(chunk_id, str) or not isinstance(payload, str) or len(payload.encode()) > 1024:
        return next_state, 'payload-rejected'
    binding = digest({'payload': payload, 'offset': event.get('offset')})
    if chunk_id in state['chunk_ids']:
        return next_state, 'duplicate-chunk' if state['chunk_ids'][chunk_id] == binding else 'chunk-conflict'
    if event.get('offset') != state['resume_cursor']:
        return next_state, 'offset-mismatch'
    if len(state['chunks']) >= MAX_CHUNKS:
        return next_state, 'delivery-capacity'
    next_state['chunk_ids'][chunk_id] = binding
    next_state['chunks'].append(payload)
    next_state['resume_cursor'] += len(payload.encode())
    next_state['delivery_revision'] += 1
    next_state['partial_delivery_digest'] = digest(next_state['chunks'])
    return next_state, 'chunk-applied'


class Store:
    """Single owner, parameterized SQL and exact event identity/digest receipts."""
    def __init__(self, path):
        self.path = Path(path)
        self.connection = sqlite3.connect(str(path), timeout=2)
        self.connection.execute('PRAGMA journal_mode=WAL')
        self.connection.execute('PRAGMA synchronous=FULL')
        self.connection.executescript('''
            CREATE TABLE IF NOT EXISTS state (subject TEXT PRIMARY KEY, hypothesis TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS receipt (subject TEXT NOT NULL, identity TEXT NOT NULL, digest TEXT NOT NULL,
                result TEXT NOT NULL, PRIMARY KEY(subject, identity));
        ''')
        self.connection.commit()

    def close(self):
        self.connection.close()

    def read(self, subject):
        row = self.connection.execute('SELECT hypothesis,payload FROM state WHERE subject=?', (subject,)).fetchone()
        if row is None:
            raise KeyError(subject)
        return row[0], json.loads(row[1])

    def create(self, subject, hypothesis, exported=None):
        state = initial(hypothesis) if exported is None else json.loads(canonical(exported))
        if set(state)!=set(initial(hypothesis)):
            raise ValueError('checkpoint field set')
        if hypothesis == 'T2' and state.get('checkpoint_format') not in (CHECKPOINT_V1, CHECKPOINT_V2):
            raise ValueError('unsupported checkpoint')
        with self.connection:
            self.connection.execute('INSERT INTO state VALUES (?,?,?)', (subject, hypothesis, canonical(state)))

    def export_checkpoint(self, subject):
        hypothesis, state = self.read(subject)
        if hypothesis != 'T2' or state['phase'] != 'active':
            raise ValueError('unsupported checkpoint lifecycle')
        return {'schema':state['checkpoint_format'], 'authority':projection(hypothesis,state)}

    def restore(self, subject, hypothesis, exported):
        if not isinstance(exported,dict):
            raise ValueError('export unavailable')
        if hypothesis != 'T2' or set(exported) != {'schema','authority'}:
            raise ValueError('checkpoint envelope')
        if exported['schema'] not in (CHECKPOINT_V1,CHECKPOINT_V2):
            raise ValueError('unsupported checkpoint')
        fields = exported['authority']
        if not isinstance(fields,dict) or set(fields) != set(T2_FIELDS):
            raise ValueError('checkpoint authority field set')
        # This fixed fixture exports exactly its first active checkpoint. A generic
        # lifecycle importer would need separately accepted semantics; do not infer one.
        wanted = projection('T2',initial('T2'))
        wanted.update(lifecycle_revision=1,platform_watermark=1)
        if fields != wanted or any(type(fields[k]) is not type(wanted[k]) for k in wanted):
            raise ValueError('unsupported checkpoint lifecycle')
        state = initial('T2')
        state.update(fields)
        state['checkpoint_format'] = exported['schema']
        self.create(subject,hypothesis,state)

    def apply(self, subject, identity, event, crash=None, checkpoint_format=None):
        if not isinstance(identity, str) or not 1 <= len(identity) <= 64:
            raise ValueError('event identity')
        if not isinstance(event, dict) or len(canonical(event)) > 4096:
            raise ValueError('event size')
        c = self.connection
        c.execute('BEGIN IMMEDIATE')
        try:
            prior = c.execute('SELECT digest,result FROM receipt WHERE subject=? AND identity=?', (subject, identity)).fetchone()
            binding = digest(event)
            if prior:
                if prior[0] != binding:
                    raise ValueError('event identity conflict')
                c.rollback()
                return json.loads(prior[1])
            hypothesis, before = self.read(subject)
            after, outcome = evolve(hypothesis, before, event)
            if checkpoint_format is not None and hypothesis=='T2' and outcome=='applied':
                if checkpoint_format not in (CHECKPOINT_V1,CHECKPOINT_V2):
                    raise ValueError('checkpoint format')
                after['checkpoint_format']=checkpoint_format
            result = {'outcome': outcome, 'before': projection(hypothesis, before),
                      'after': projection(hypothesis, after)}
            c.execute('UPDATE state SET payload=? WHERE subject=?', (canonical(after), subject))
            c.execute('INSERT INTO receipt VALUES (?,?,?,?)', (subject, identity, binding, canonical(result)))
            if crash:
                crash('before-commit')
            c.commit()
            if crash:
                crash('after-commit')
            return result
        except BaseException:
            c.rollback()
            raise
