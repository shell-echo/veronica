#!/usr/bin/env python3
"""Unissued CT83: actual current child result + BP03 consumption -> parent wait use."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT83 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

r = launcher.native('child_result_consumption_v1', 'validate_child_result.py')
n = launcher.native('execution_authority_v1', 'validate_consumption.py')
p, c, e, s, need = r.p, r.c, n.e, r.s, r.need
Rejection = tuple(dict.fromkeys((*r.Rejection, n.Rejection, e.Rejection)))
ROOT = Path(__file__).resolve().parent
NO_GRANTS = dict(p.NO_GRANTS, fixture_execution_applied=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_parent_continuation.py')}
    return dict(revision='ct83-unissued-parent-result-continuation-v1', digest=c.digest(hashes),
                child_inputs=r.contract_inputs(), parent_files=c.digest(launcher.pins.FILES))


def result_witness(source, state, inputs):
    """Bind a real committed child close to a post-close current native consumption."""
    cfg, src = source._config, source._source
    frozen = source.execution()
    parent, child = state['runs'][cfg['parent']], state['runs'][cfg['run']]
    child_ref = state['current']['run:' + cfg['run']]
    need(state['workorder'] == frozen['workorder'] and state['workorder']['phase'] == 'open', 'open-workorder')
    need(child == frozen['runs'][cfg['run']] and child_ref == frozen['current']['run:' + cfg['run']], 'child-terminal-cut')
    need(child['phase'] == 'closed' and child['outcome'] == 'succeeded' and child['result'] is not None, 'successful-child-required')
    need(parent['phase'] == 'waiting' and parent['wait'] == frozen['runs'][cfg['parent']]['wait'] and
         parent['wait']['kind'] == 'handoff' and parent['wait']['child'] == cfg['run'], 'current-handoff-wait')
    need(parent['wait']['origin'] not in state['wait_uses'], 'wait-already-consumed')
    row = next(x for x in frozen['history'] if x['ref'] == child_ref)
    application = row['payload']['idempotency']
    matches = [(i, event) for i, event in enumerate(source.history()) if event['entry'] == 'execution'
               and event['envelope']['request']['idempotency'] == application]
    need(len(matches) == 1, 'child-close-application')
    index, event = matches[0]; original = event['witness']; q = event['envelope']['request']
    applied = frozen['applied_dispositions'].get(application)
    need(q['operation'] == 'run.close' and q['run'] == cfg['run'] and applied is not None and
         applied['path'] == 'A' and applied['successors'] == [child_ref], 'child-close-commit')
    need(original is not None and child['result'] == q['data']['result'] == p.result_reference(original), 'child-result-binding')
    observations = [(i, event) for i, event in enumerate(source.history()) if event['entry'] == 'source']
    need(bool(observations) and observations[-1][0] > index, 'post-child-consume-required')
    last = observations[-1][1]['envelope']
    need(s.same(last, src._history[-1]) and last['request']['action'] == 'consume', 'current-consume-required')
    command = src._resolve(src._head, 'capability-completion-command')
    receipt_ref = command['decision']; receipt = src._resolve(receipt_ref, 'capability-completion-consumption')
    need(receipt['outcome'] == 'conformant' and receipt['operation'] == src._operation == original['operation']
         and receipt['completion'] == src._completion == original['completion'], 'current-child-source')
    operation = src._resolve(src._operation, 'capability-operation-revision')
    need(operation['invocation'] == original['invocation'] == source._invocation and
         operation['sources'] == original['sources'] and operation['source_cut'] == original['source_cut'], 'child-source-cut')
    need(receipt['outputs'] == [original['output']] and not original['output']['partial'], 'child-output-current')
    proof = last['artifacts']; need(proof is not None, 'artifact-current-required')
    artifact = s.a.Model(proof['history'], s.UPSTREAM.artifact)
    content = s.a.Database(proof['content'], s.UPSTREAM.artifact)
    version, logical, body = artifact.source_for(content, original['output']['subject'], src.config['scope'], True)
    need(artifact._versions[version['artifact']['id']] == original['output']['subject'], 'artifact-current-required')
    need(s.same((version, logical, body), (original['artifact_revision'], original['artifact'], original['content']))
         and body['content_length'] > 0, 'child-content-current')
    result = dict(version='ct83.parent-child-current-result.v1', issuer='BP01', inputs=inputs,
                  execution_base=source._base, current=state['current'], parent=cfg['parent'], child=child_ref,
                  wait=parent['wait'], result=child['result'], child_close=event, original_witness=original,
                  current_command=src._head, current_consumption=receipt_ref,
                  current_source=p.journal_digest(['ct83.current-source.v1', src.config, src._history]))
    p.bounded(result)
    return copy.deepcopy(result)


def result_cut(witness):
    digest = p.journal_digest(witness)
    return e.ref('cut', 'ct83:' + digest, '1', ['ct83.parent-result-cut.v1', digest])


def wait_proof(request, witness):
    p.bounded(request)
    body = dict(role='wait_resolved', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    return dict(ref=e.ref('predicate', 'ct83:' + c.digest([result_cut(witness), body]), '1', body), **body)


def authority_state(model):
    """Retain all mutable owner caches/high-water/replays, excluding schema mechanics."""
    def fields(obj, exclude): return {k: v for k, v in obj.__dict__.items() if k not in exclude}
    authority = model._authority; auth = authority._auth; commercial = auth._commercial
    need(auth.owner is authority, 'authority-owner-link')
    need(not any(commercial._bp01.__dict__.values()), 'commercial-execution-outside-profile')
    lineage = commercial._lineage
    commercial_view = dict(fields(commercial, {'schemas', '_lineage', '_bp01'}),
                           lineage=None if lineage is None else fields(lineage, {'_schemas'}), bp01=commercial._bp01.__dict__)
    auth_view = dict(fields(auth, {'schemas', '_commercial', 'owner'}), commercial=commercial_view)
    authority_view = dict(fields(authority, {'schemas', '_auth'}), authorization=auth_view)
    return dict(fields(model, {'_authority', '_machine'}), authority=authority_view,
                machine=fields(model._machine, {'schemas'}))


def clone(model):
    a = model._authority._authority
    schemas = [model._source._source.schemas, model._source._execution.schemas,
               model._authority._machine.schemas, a.schemas, a._auth.schemas, a._auth._commercial.schemas]
    if a._auth._commercial._lineage is not None: schemas.append(a._auth._commercial._lineage._schemas)
    return copy.deepcopy(model, {id(x): x for x in schemas})


def bound_state(view):
    """Three fixed complete owner segments; shared bytes, no expansion discount."""
    wrapper = {k: val for k, val in view.items() if k not in ('source', 'authority')}
    remaining = p.MAX_TOTAL_BYTES // 2
    for segment in (view['source'], view['authority'], wrapper):
        remaining -= p.bounded(segment, remaining, owned=True)


class Model:
    def __init__(self, source, authority_source, inputs, history=()):
        total = p.bounded(dict(source=source, authority_source=authority_source, inputs=inputs), p.MAX_TOTAL_BYTES)
        need(type(source) is dict and set(source) == {'config', 'execution_history', 'source_config', 'history'}, 'source-bootstrap')
        need(s.same(inputs, contract_inputs()), 'parent-contract-inputs')
        self._source = r.Model(**copy.deepcopy(source))
        state = self._source.execution(); cfg = source['config']
        need(state['runs'][cfg['run']]['phase'] == 'closed' and state['runs'][cfg['run']]['outcome'] == 'succeeded', 'successful-child-required')
        execution = list(source['execution_history']) + [x['envelope'] for x in source['history'] if x['entry'] == 'execution']
        self._authority = n.Model(execution, cfg['scope'], cfg['actor'], authority_source)
        need(s.same(state, self._authority.snapshot()['execution']), 'execution-handoff-exact')
        self._bootstrap = copy.deepcopy(dict(source=source, authority_source=authority_source, inputs=inputs))
        self._reserved = {x['request']['idempotency'] for x in execution} | {x['envelope']['request']['idempotency'] for x in source['history']}
        self._history, self._claims, self._bytes = [], {}, total
        need(type(history) in (list, tuple) and len(history) <= p.MAX_EVENTS, 'history-limit')
        for event in history:
            count = len(self._history); self._accept(event)
            need(len(self._history) == count + 1, 'duplicate-history-event')
        self._seal()

    def _view(self):
        return dict(bootstrap=self._bootstrap, source=self._source.snapshot(), authority=authority_state(self._authority),
                    reserved=self._reserved, history=self._history, claims=self._claims, bytes=self._bytes)

    def _seal(self):
        view = self._view(); bound_state(view)
        self._sealed = copy.deepcopy(view)

    def _integrity(self):
        view = self._view(); bound_state(view)
        bound_state(self._sealed)
        need(s.same(view, self._sealed), 'composition-state-integrity')

    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def execution(self): self._integrity(); return self._authority.snapshot()['execution']
    def prepare(self):
        self._integrity()
        witness = result_witness(self._source, self._authority.snapshot()['execution'], self._bootstrap['inputs'])
        return dict(witness=witness, cut=result_cut(witness))

    def _accept(self, event):
        size = p.bounded(event)
        need(type(event) is dict and event.get('kind') in ('source', 'authority', 'continue'), 'event-kind')
        kind = event['kind']
        need(set(event) == ({'kind', 'transition', 'witness'} if kind == 'continue' else {'kind', 'envelope'}), 'event-shape')
        if kind == 'continue':
            transition = event['transition']; need(type(transition) is dict and transition.get('kind') == 'transition', 'transition-kind')
            need(set(transition) == {'kind', 'execution', 'database', 'decision', 'command', 'now'}, 'transition-shape')
            envelope = transition['execution']; self._authority._machine.schemas.check(envelope)
        else:
            envelope = event['envelope']
            need(type(envelope) is dict, 'event-envelope')
        if kind == 'authority':
            need(set(envelope) == {'kind', 'owner', 'event'} and envelope.get('kind') == 'authority' and
                 envelope.get('owner') in ('authorization', 'approval'), 'authority-only')
            owner = self._authority._authority
            (owner._auth.schemas if envelope['owner'] == 'authorization' else owner.schemas).check(envelope['event'])
            q = envelope['event']['request']
        else:
            if kind == 'source': self._source._source.schemas.check(envelope, 'envelope')
            q = envelope['request']
        identity = q['idempotency']
        need(type(identity) is str and identity not in self._reserved, 'reserved-source-identity')
        prior = self._claims.get(identity)
        if prior is not None:
            need(s.same(event, prior['event']), 'application-payload-conflict')
            return dict(grants=NO_GRANTS, historical_replay=True, fixture_execution_applied=False,
                        historical_result=copy.deepcopy(prior['result']))
        need(len(self._history) < p.MAX_EVENTS and self._bytes + size <= p.MAX_TOTAL_BYTES, 'history-limit')
        if kind == 'source': result = self._source.observe(envelope)
        elif kind == 'authority': result = self._authority.apply(envelope)
        else:
            cfg = self._bootstrap['source']['config']
            need(q['operation'] == 'run.continue-wait' and q['run'] == cfg['parent'] and
                 q['workorder'] == cfg['workorder'] and q['peer'] is None, 'parent-operation-profile')
            witness = result_witness(self._source, self._authority.snapshot()['execution'], self._bootstrap['inputs'])
            need(s.same(event['witness'], witness), 'parent-witness-binding')
            need(q['data']['child_result'] == witness['child'] and q['data']['cuts'] == [result_cut(witness)], 'parent-result-cut')
            need([x for x in envelope['proofs'] if x['role'] == 'wait_resolved'] == [wait_proof(q, witness)], 'wait-proof-binding')
            before = self._authority.snapshot()['execution']
            result = self._authority.apply(transition)
            after = self._authority.snapshot()['execution']
            need(s.same(before['workorder'], after['workorder']) and s.same(before['runs'][cfg['run']], after['runs'][cfg['run']]), 'child-workorder-preserved')
        wrapped = dict(native=result, grants=NO_GRANTS, historical_replay=False)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._claims[identity] = dict(event=copy.deepcopy(event), result=copy.deepcopy(wrapped))
        bound_state(self._view())
        return copy.deepcopy(wrapped)

    def apply(self, event, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); staged = clone(self); result = staged._accept(event); staged._seal()
        if result['historical_replay']: return copy.deepcopy(result)
        if fail_at == 'before_commit': raise s.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise s.SimulatedCrash(True)
        return result
