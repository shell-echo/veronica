#!/usr/bin/env python3
"""Unissued CT84: exact failed/cancelled child result and authorized parent wait use."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT84 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

b = launcher.load_base()
r, n, p, c, e, s, need, Rejection = b.r, b.n, b.p, b.c, b.e, b.s, b.need, b.Rejection
NO_GRANTS = b.NO_GRANTS
ROOT = Path(__file__).resolve().parent


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_parent_terminal.py')}
    return dict(revision='ct84-unissued-parent-terminal-result-v1', digest=c.digest(hashes),
                parent_inputs=b.contract_inputs(), parent_files=c.digest(launcher.pins.FILES))


def result_witness(source, state, inputs):
    """Bind a real committed child close to a post-close current native consumption."""
    cfg, src = source._config, source._source
    frozen = source.execution()
    parent, child = state['runs'][cfg['parent']], state['runs'][cfg['run']]
    child_ref = state['current']['run:' + cfg['run']]
    need(state['workorder'] == frozen['workorder'] and state['workorder']['phase'] == 'open', 'open-workorder')
    need(child == frozen['runs'][cfg['run']] and child_ref == frozen['current']['run:' + cfg['run']], 'child-terminal-cut')
    need(child['phase'] == 'closed' and child['outcome'] in ('failed', 'cancelled') and child['result'] is not None, 'failed-cancelled-child-required')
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
    result = dict(version='ct84.parent-child-current-result.v1', issuer='BP01', inputs=inputs,
                  execution_base=source._base, current=state['current'], parent=cfg['parent'], child=child_ref,
                  wait=parent['wait'], outcome=child['outcome'], terminal=child, result=child['result'], child_close=event, original_witness=original,
                  current_command=src._head, current_consumption=receipt_ref,
                  current_source=p.journal_digest(['ct84.current-source.v1', src.config, src._history]))
    p.bounded(result)
    return copy.deepcopy(result)



def result_cut(witness):
    digest = p.journal_digest(witness)
    return e.ref('cut', 'ct84:' + digest, '1', ['ct84.parent-result-cut.v1', digest])



def wait_proof(request, witness):
    p.bounded(request)
    body = dict(role='wait_resolved', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    return dict(ref=e.ref('predicate', 'ct84:' + c.digest([result_cut(witness), body]), '1', body), **body)



class Model(b.Model):
    def __init__(self, source, authority_source, inputs, history=()):
        total = p.bounded(dict(source=source, authority_source=authority_source, inputs=inputs), p.MAX_TOTAL_BYTES)
        need(type(source) is dict and set(source) == {'config', 'execution_history', 'source_config', 'history'}, 'source-bootstrap')
        need(s.same(inputs, contract_inputs()), 'parent-contract-inputs')
        self._source = r.Model(**copy.deepcopy(source))
        state = self._source.execution(); cfg = source['config']
        need(state['runs'][cfg['run']]['phase'] == 'closed' and state['runs'][cfg['run']]['outcome'] in ('failed', 'cancelled'), 'failed-cancelled-child-required')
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


    def prepare(self):
        self._integrity()
        witness = result_witness(self._source, self._authority.snapshot()['execution'], self._bootstrap['inputs'])
        return dict(witness=witness, cut=result_cut(witness))


    def apply(self, event, fail_at=None):
        return copy.deepcopy(super().apply(event, fail_at=fail_at))


    def _accept(self, event):
        if type(event) is not dict or event.get('kind') != 'continue':
            return super()._accept(event)
        size = p.bounded(event)
        need(set(event) == {'kind', 'transition', 'witness'}, 'event-shape')
        transition = event['transition']
        need(type(transition) is dict and set(transition) == {'kind', 'execution', 'database', 'decision', 'command', 'now'}
             and transition['kind'] == 'transition', 'transition-shape')
        envelope = transition['execution']; self._authority._machine.schemas.check(envelope)
        q = envelope['request']; identity = q['idempotency']
        need(type(identity) is str and identity not in self._reserved, 'reserved-source-identity')
        prior = self._claims.get(identity)
        if prior is not None:
            need(s.same(event, prior['event']), 'application-payload-conflict')
            return dict(grants=NO_GRANTS, historical_replay=True, fixture_execution_applied=False,
                        historical_result=copy.deepcopy(prior['result']))
        need(len(self._history) < p.MAX_EVENTS and self._bytes + size <= p.MAX_TOTAL_BYTES, 'history-limit')
        cfg = self._bootstrap['source']['config']
        need(q['operation'] == 'run.continue-wait' and q['run'] == cfg['parent'] and
             q['workorder'] == cfg['workorder'] and q['peer'] is None, 'parent-operation-profile')
        witness = result_witness(self._source, self._authority.snapshot()['execution'], self._bootstrap['inputs'])
        need(s.same(event['witness'], witness), 'parent-witness-binding')
        need(q['data']['child_result'] == witness['child'] and q['data']['cuts'] == [result_cut(witness)], 'parent-result-cut')
        need([x for x in envelope['proofs'] if x['role'] == 'wait_resolved'] == [wait_proof(q, witness)], 'wait-proof-binding')
        before = self._authority.snapshot()['execution']; result = self._authority.apply(transition)
        after = self._authority.snapshot()['execution']
        need(s.same(before['workorder'], after['workorder']) and s.same(before['runs'][cfg['run']], after['runs'][cfg['run']]), 'child-workorder-preserved')
        wrapped = dict(native=result, grants=NO_GRANTS, historical_replay=False)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._claims[identity] = dict(event=copy.deepcopy(event), result=copy.deepcopy(wrapped))
        b.bound_state(self._view())
        return copy.deepcopy(wrapped)
