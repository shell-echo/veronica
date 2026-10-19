#!/usr/bin/env python3
"""Unissued CT77: explicit BP01 consumption of one current native CT43 result cut."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT77 verified launcher')
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

s = launcher.native('capability_completion_v1', 'validate_capability_completion.py')
e = launcher.native('execution_v1', 'validate_execution.py')
c, need = s.c, s.need
Rejection = (*s.Rejection, e.Rejection)
ROOT = Path(__file__).resolve().parent
MAX_EVENT_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024
MAX_NODES = 100000
MAX_DEPTH = 48
MAX_STRING = 262144
MAX_EVENTS = 64
NO_GRANTS = dict(s.NO_GRANTS, contract_issued=False)
OPERATIONS = ('run.activate', 'run.request-stop', 'run.record-drain', 'run.close')


def bounded(value, byte_limit=MAX_EVENT_BYTES, owned=False):
    """Count each expanded occurrence and escaped UTF-8 before whole-value encoding."""
    active = set()
    nodes = 0
    size = 0

    def add(n):
        nonlocal size
        size += n
        need(size <= byte_limit, 'composite-byte-limit')

    def string(x):
        need(len(x) <= MAX_STRING, 'composite-string-limit')
        add(2)
        for offset in range(0, len(x), 4096):
            # Each allocation is bounded even for escaping and multi-byte Unicode.
            try:
                add(len(json.dumps(x[offset:offset + 4096], ensure_ascii=False).encode('utf-8')) - 2)
            except UnicodeError:
                need(False, 'composite-unicode')

    def walk(x, depth):
        nonlocal nodes
        nodes += 1
        need(nodes <= MAX_NODES and depth <= MAX_DEPTH, 'composite-structure-limit')
        kind = type(x)
        if kind in ((dict, list, tuple, set) if owned else (dict, list)):
            need(id(x) not in active, 'composite-cycle')
            active.add(id(x))
            add(2 + max(0, len(x) - 1))
            if kind is dict:
                for k, v in x.items():
                    need(owned or type(k) is str, 'composite-key')
                    walk(k, depth + 1)
                    add(1)
                    walk(v, depth + 1)
            else:
                for v in x:
                    walk(v, depth + 1)
            active.remove(id(x))
        elif kind is str:
            string(x)
        elif x is None:
            add(4)
        elif kind is bool:
            add(4 if x else 5)
        elif kind is int:
            need(abs(x) <= 9007199254740991, 'composite-integer')
            add(len(str(x)))
        else:
            need(False, 'composite-json-type')
    walk(value, 0)
    return size


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_result_consumption.py')}
    return dict(revision='ct77-unissued-result-source-v1', digest=c.digest(hashes),
                native_inputs=c.digest(launcher.pins.FILES))


def journal_digest(value):
    # The primitive has an independent 64-KiB document limit. This explicitly
    # selected composite boundary validates its own locked budget first, then
    # uses the same admitted JCS encoder over the complete value.
    bounded(value, MAX_TOTAL_BYTES)
    return 'sha256:' + hashlib.sha256(c.common.rfc8785.dumps(value)).hexdigest()


def invocation_reference(config, admission, initial, source_config):
    body = dict(issuer='BP01', creation=admission['request'], initial=initial,
                scope=config['scope'], source_scope=source_config['scope'],
                source_config=c.digest(source_config), purpose=source_config['purpose'],
                actor=config['actor'], criteria=config['criteria'])
    return dict(kind='capability-invocation', id=c.digest(['ct77.invocation-id.v1', body]),
                revision='1', digest=c.digest(['ct77.invocation.v1', body]))


def result_reference(witness):
    bounded(witness)
    return e.ref('result', c.digest(['ct77.result-id.v1', witness]), '1',
                 ['ct77.result.v1', witness])


def results_proof(request, witness):
    """Results evidence only; the independent full execution decision is caller-owned."""
    bounded(request)
    body = dict(role='results', issuer='BP01', request_digest=e.digest(request),
                current=True, status='satisfied')
    identity = c.digest(['ct77.results-proof.v1', result_reference(witness), body['request_digest']])
    return dict(ref=e.ref('predicate', identity, '1', body), **body)


def clone(model):
    schemas = [model._source.schemas, model._execution.schemas]
    return copy.deepcopy(model, {id(x): x for x in schemas})


class Model:
    """Finite protected owner inputs; no caller state import or external side effect."""
    def __init__(self, config, admission, source_config, history=()):
        total = sum(bounded(x) for x in (config, admission, source_config))
        need(total <= MAX_TOTAL_BYTES, 'composite-journal-limit')
        need(type(config) is dict and set(config) == {'scope', 'actor', 'workorder', 'run', 'criteria', 'inputs'}, 'config-shape')
        need(config['inputs'] == contract_inputs(), 'contract-inputs')
        self._source = s.Model(source_config)
        lineage = c.reuse.Snapshot(source_config['lineage'], c.reuse.Schemas())
        lineage.scope(config['scope'])
        lineage.actor(config['actor'])
        need(config['actor']['kind'] == 'tenant_principal' and config['scope']['kind'] == 'principal', 'principal-profile')
        need(config['actor'] == source_config['actor'] and lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope')
        lineage.contraction(source_config['scope'], config['scope'])
        self._execution = e.Machine()
        applied = self._execution.apply(admission)
        q = admission['request']
        need(q['operation'] == 'wo.create' and applied['path'] == 'A', 'admission-required')
        state = self._execution.snapshot()
        self._config = copy.deepcopy(config)
        self._context(q)
        wo, run = state['workorder'], state['runs'][config['run']]
        need(wo['root'] == config['run'] and len(state['runs']) == 1 and run['parent'] is None, 'single-root')
        criteria = run['criteria']
        need(criteria['ref'] == config['criteria'] and criteria['child_roles'] == [] and not criteria['allow_no_result'], 'immutable-required-result')
        need(criteria['purpose'] == source_config['purpose'], 'criteria-purpose')
        self._admission = copy.deepcopy(admission)
        self._source_config = copy.deepcopy(source_config)
        self._initial = self._execution.current()
        self._invocation = invocation_reference(config, admission, self._initial, source_config)
        self._base = c.digest([config, admission, source_config])
        self._history, self._claims = [], {}
        self._bytes = total
        need(type(history) in (tuple, list) and len(history) <= MAX_EVENTS, 'composite-history-limit')
        for event in history:
            before = len(self._history)
            self._execute(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')
        self._seal()

    def _context(self, q):
        cfg = self._config
        lineage = [c.digest(cfg['scope'][k]) for k in ('business_application', 'client_application', 'tenant', 'principal')]
        need(q['workorder'] == cfg['workorder'] and q['run'] == cfg['run'] and q['peer'] is None, 'execution-target')
        need(q['lineage'] == lineage and q['actor'] == c.digest(cfg['actor']), 'execution-actor-lineage')

    def _view(self):
        return dict(config=self._config, admission=self._admission, source_config=self._source_config,
                    initial=self._initial, invocation=self._invocation, base=self._base,
                    history=self._history, claims=self._claims, bytes=self._bytes,
                    source=self._source._view(), execution=self._execution.__dict__ | {'schemas': None})

    def _integrity(self):
        bounded(self._view(), MAX_TOTAL_BYTES // 2, owned=True)
        bounded(self._sealed, MAX_TOTAL_BYTES // 2, owned=True)
        need(s.same(self._view(), self._sealed), 'composite-state-integrity')

    def _seal(self):
        # A seal is created only from native-reduced owned state, including at
        # the end of complete recovery. Never import a caller's seal or state.
        view = self._view()
        bounded(view, MAX_TOTAL_BYTES // 2, owned=True)
        self._sealed = copy.deepcopy(view)

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._view())

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def execution(self):
        self._integrity()
        return self._execution.snapshot()

    def invocation(self):
        self._integrity()
        return copy.deepcopy(self._invocation)

    def _profile(self, envelope):
        if envelope['request']['action'] != 'revise':
            return
        need(self._source._revision is None, 'single-operation-revision')
        body = envelope['request']['data']['operation']['payload']
        need(body['mode'] == 'generic' and body['transformation'] is None and not body['no_output'], 'source-profile')
        need(len(body['targets']) == 1 and body['targets'][0]['required'] and not body['targets'][0]['eligibility_required'], 'required-output-profile')
        need(body['invocation'] == self._invocation, 'invocation-association')

    def _witness(self):
        cfg, src = self._config, self._source
        state = self._execution.snapshot()
        run = state['runs'][cfg['run']]
        need(run['phase'] == 'stopping' and run['criteria']['ref'] == cfg['criteria'], 'result-execution-current')
        need(bool(src._history), 'current-consume-required')
        last = src._history[-1]
        q = last['request']
        need(q['action'] == 'consume', 'current-consume-required')
        command = src._resolve(src._head, 'capability-completion-command')
        receipt_ref = command['decision']
        receipt = src._resolve(receipt_ref, 'capability-completion-consumption')
        need(receipt['outcome'] == 'conformant' and receipt['operation'] == src._operation
             and receipt['completion'] == src._completion, 'current-consume-conformant')
        operation = src._resolve(src._operation, 'capability-operation-revision')
        need(operation['invocation'] == self._invocation, 'invocation-association')
        outputs = receipt['outputs']
        need(len(outputs) == 1 and not outputs[0]['partial'], 'final-output-required')
        proof = last['artifacts']
        need(proof is not None, 'artifact-current-required')
        artifact = s.a.Model(proof['history'], s.UPSTREAM.artifact)
        content = s.a.Database(proof['content'], s.UPSTREAM.artifact)
        version, logical, source = artifact.source_for(content, outputs[0]['subject'], src.config['scope'], True)
        need(artifact._versions[version['artifact']['id']] == outputs[0]['subject'], 'artifact-current-required')
        need(source['content_length'] > 0, 'nonempty-content-required')
        body = dict(version='ct77.bp01-result-source-witness.v1', issuer='BP01', base=self._base,
                    workorder=state['current']['workorder:' + cfg['workorder']],
                    run=state['current']['run:' + cfg['run']], criteria=copy.deepcopy(run['criteria']),
                    actor=cfg['actor'], scope=cfg['scope'], source_scope=src.config['scope'],
                    invocation=self._invocation, source_config=src.config_digest,
                    journal_cut=journal_digest(['ct77.native-history.v1', src.config, src._history]),
                    command=src._head, consumption=receipt_ref, completion=src._completion,
                    operation=src._operation, sources=operation['sources'], source_cut=operation['source_cut'],
                    output=outputs[0], artifact_revision=version, artifact=logical, content=source)
        bounded(body)
        return copy.deepcopy(body)

    def witness(self):
        self._integrity()
        return self._witness()

    def _execute(self, event):
        size = bounded(event)
        need(type(event) is dict and set(event) == {'entry', 'envelope', 'witness'}, 'event-shape')
        entry, envelope = event['entry'], event['envelope']
        need(entry in ('source', 'execution'), 'event-entry')
        need(type(envelope) is dict and type(envelope.get('request')) is dict, 'event-request')
        if entry == 'source':
            self._source.schemas.check(envelope, 'envelope')
            self._source.schemas.check(envelope['request']['data'], envelope['request']['action'])
        else:
            self._execution.schemas.check(envelope)
        identity = envelope['request']['idempotency']
        need(type(identity) is str and identity != self._admission['request']['idempotency'], 'reserved-application')
        old = self._claims.get(identity)
        if old is not None:
            need(s.same(event, old['event']), 'application-payload-conflict')
            return dict(copy.deepcopy(old['result']), historical_replay=True)
        need(len(self._history) < MAX_EVENTS and self._bytes + size <= MAX_TOTAL_BYTES, 'composite-journal-limit')
        if entry == 'source':
            need(event['witness'] is None, 'unexpected-witness')
            self._profile(envelope)
            # Owned staging already checked composite integrity. Native _execute
            # is the identical reducer used by its own apply/recovery entry points.
            result = self._source._execute(envelope)
        else:
            q = envelope['request']
            self._context(q)
            need(q['operation'] in OPERATIONS, 'execution-profile')
            if q['operation'] == 'run.close':
                witness = self._witness()
                need(s.same(event['witness'], witness), 'result-witness-binding')
                need(q['data']['result'] == result_reference(witness), 'result-reference-binding')
                matches = [p for p in envelope['proofs'] if p['role'] == 'results']
                need(matches == [results_proof(q, witness)], 'result-proof-binding')
            else:
                need(event['witness'] is None, 'unexpected-witness')
            result = self._execution.apply(envelope)
        wrapped = dict(entry=entry, native=result, historical_replay=False, grants=NO_GRANTS)
        self._history.append(copy.deepcopy(event))
        self._bytes += size
        self._claims[identity] = dict(event=copy.deepcopy(event), result=copy.deepcopy(wrapped))
        # Guard full retained state as well as input bytes, including duplicated
        # references/receipts. No truncation or favorable observation replacement.
        bounded(self._view(), MAX_TOTAL_BYTES, owned=True)
        return copy.deepcopy(wrapped)

    def _apply(self, event, fail_at):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity()
        staged = clone(self)
        result = staged._execute(event)
        staged._seal()
        if fail_at == 'before_commit':
            raise s.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit':
            raise s.SimulatedCrash(True)
        return result

    def observe(self, envelope, fail_at=None):
        return self._apply(dict(entry='source', envelope=envelope, witness=None), fail_at)

    def apply(self, envelope, witness=None, fail_at=None):
        return self._apply(dict(entry='execution', envelope=envelope, witness=witness), fail_at)
