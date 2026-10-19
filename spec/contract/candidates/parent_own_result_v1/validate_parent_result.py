#!/usr/bin/env python3
"""Unissued CT86: independent parent result after exact CT83 continuation."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT86 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

b = launcher.load_base()
p, s, e, c, need, Rejection = b.p, b.s, b.e, b.c, b.need, b.Rejection
ROOT = Path(__file__).resolve().parent
NO_GRANTS = dict(b.NO_GRANTS)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_parent_result.py')}
    return dict(revision='ct86-unissued-parent-own-result-v1', digest=c.digest(hashes),
                continuation_inputs=b.contract_inputs(), parent_files=c.digest(launcher.pins.FILES))


def bound_state(view):
    """Four fixed complete segments; shared bytes, every expanded occurrence charged."""
    wrapper = {k: v for k, v in view.items() if k not in ('source', 'authority', 'parent_source')}
    remaining = p.MAX_TOTAL_BYTES // 2
    for segment in (view['source'], view['authority'], view['parent_source'], wrapper):
        remaining -= p.bounded(segment, remaining, owned=True)


def invocation_reference(base, current, criteria, config, source_config):
    body = dict(issuer='BP01', continuation=base, current=current, criteria=criteria,
                actor=config['actor'], scope=config['scope'], run=config['parent'],
                source_config=c.digest(source_config))
    return e.ref('capability-invocation', c.digest(['ct86.invocation-id.v1', body]), '1',
                 ['ct86.parent-invocation.v1', body])


def result_reference(witness):
    p.bounded(witness)
    return e.ref('result', c.digest(['ct86.parent-result-id.v1', witness]), '1',
                 ['ct86.parent-result.v1', witness])


def results_proof(request, witness):
    p.bounded(request)
    body = dict(role='results', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    return dict(ref=e.ref('predicate', c.digest(['ct86.results-proof.v1', result_reference(witness), body]), '1', body), **body)


def clone(model):
    a = model._authority._authority
    schemas = [model._source._source.schemas, model._source._execution.schemas,
               model._parent_source.schemas, model._authority._machine.schemas,
               a.schemas, a._auth.schemas, a._auth._commercial.schemas]
    if a._auth._commercial._lineage is not None: schemas.append(a._auth._commercial._lineage._schemas)
    return copy.deepcopy(model, {id(x): x for x in schemas})


def shared_bindings(child, parent):
    # Shared immutable inputs are allowed; a canonical revision cannot fork.
    need(all(child._bindings[k] == parent._bindings[k] for k in child._bindings.keys() & parent._bindings.keys()),
         'parent-child-reference-rebind')


class Model:
    def __init__(self, source, authority_source, continuation_history, source_config, inputs, history=()):
        bootstrap = dict(source=source, authority_source=authority_source, continuation_history=continuation_history,
                         source_config=source_config, inputs=inputs)
        total = p.bounded(bootstrap, p.MAX_TOTAL_BYTES)
        need(s.same(inputs, contract_inputs()), 'parent-own-contract-inputs')
        origin = b.Model(source, authority_source, b.contract_inputs(), continuation_history)
        state = origin.execution(); cfg = source['config']
        root, child = state['runs'][cfg['parent']], state['runs'][cfg['run']]
        continuations = [x for x in continuation_history if x['kind'] == 'continue']
        need(len(continuations) == 1 and root['phase'] == 'running' and root['wait'] is None and
             state['workorder']['phase'] == 'open' and not root['cancel'] and not root['failure'], 'continued-parent-profile')
        q = continuations[0]['transition']['execution']['request']
        need(state['applied_dispositions'].get(q['idempotency'], {}).get('path') == 'A' and
             list(state['wait_uses'].values()) == [q['idempotency']], 'applied-continuation-required')
        need(child['phase'] == 'closed' and child['outcome'] == 'succeeded' and
             root['children'] == {'required': cfg['run']} and len(state['runs']) == 2, 'successful-direct-child')
        parent_source = s.Model(source_config)
        need(source_config['owner_id'] != source['source_config']['owner_id'], 'independent-parent-operation')
        shared_bindings(origin._source._source, parent_source)
        lineage = c.reuse.Snapshot(source_config['lineage'], c.reuse.Schemas())
        need(source_config['actor'] == cfg['actor'] and lineage.actor_scope(cfg['actor']) == cfg['scope'], 'parent-source-actor-scope')
        lineage.contraction(source_config['scope'], cfg['scope'])
        need(source_config['purpose'] == root['criteria']['purpose'], 'parent-source-purpose')
        # One-way ownership transfer from fully replayed CT83, retaining its frozen
        # CT82 provenance and sole live CT58 execution writer. No snapshot import.
        self._source, self._authority = origin._source, origin._authority
        self._parent_source = parent_source
        self._bootstrap = copy.deepcopy(bootstrap)
        self._base = p.journal_digest(['ct86.continuation-base.v1', source, authority_source, continuation_history])
        self._initial = copy.deepcopy(state['current'])
        self._parent_fact, self._child_fact = copy.deepcopy(root), copy.deepcopy(child)
        self._wait_uses = copy.deepcopy(state['wait_uses'])
        self._invocation = invocation_reference(self._base, self._initial, root['criteria'], cfg, source_config)
        need(self._invocation != origin._source._invocation, 'independent-parent-invocation')
        self._reserved = set(origin._reserved) | set(origin._claims)
        self._history, self._claims, self._bytes = [], {}, total
        need(type(history) in (list, tuple) and len(history) <= p.MAX_EVENTS, 'history-limit')
        for event in history:
            count = len(self._history); self._accept(event)
            need(len(self._history) == count + 1, 'duplicate-history-event')
        self._seal()

    def _view(self):
        return dict(bootstrap=self._bootstrap, base=self._base, initial=self._initial, invocation=self._invocation,
                    parent_fact=self._parent_fact, child_fact=self._child_fact, wait_uses=self._wait_uses,
                    source=self._source.snapshot(), authority=b.authority_state(self._authority),
                    parent_source=self._parent_source._view(), reserved=self._reserved,
                    history=self._history, claims=self._claims, bytes=self._bytes)

    def _seal(self):
        view = self._view(); bound_state(view); self._sealed = copy.deepcopy(view)

    def _integrity(self):
        view = self._view(); bound_state(view); bound_state(self._sealed)
        need(s.same(view, self._sealed), 'composition-state-integrity')

    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def execution(self): self._integrity(); return self._authority.snapshot()['execution']
    def invocation(self): self._integrity(); return copy.deepcopy(self._invocation)

    def _witness(self):
        cfg, src = self._bootstrap['source']['config'], self._parent_source
        state = self._authority.snapshot()['execution']; root = state['runs'][cfg['parent']]
        need(root['phase'] == 'stopping' and root['criteria'] == self._parent_fact['criteria'], 'parent-result-current')
        stops = [(i, x) for i, x in enumerate(self._history) if x['kind'] == 'execution' and
                 x['transition']['execution']['request']['operation'] == 'run.request-stop' and
                 state['applied_dispositions'].get(x['transition']['execution']['request']['idempotency'], {}).get('path') == 'A']
        observations = [(i, x) for i, x in enumerate(self._history) if x['kind'] == 'parent-source']
        need(bool(stops) and bool(observations) and observations[-1][0] > stops[-1][0], 'post-parent-stop-consume-required')
        last = observations[-1][1]['envelope']
        need(s.same(last, src._history[-1]) and last['request']['action'] == 'consume', 'current-parent-consume-required')
        command = src._resolve(src._head, 'capability-completion-command')
        receipt_ref = command['decision']; receipt = src._resolve(receipt_ref, 'capability-completion-consumption')
        need(receipt['outcome'] == 'conformant' and receipt['operation'] == src._operation and
             receipt['completion'] == src._completion, 'current-parent-source')
        operation = src._resolve(src._operation, 'capability-operation-revision')
        need(operation['invocation'] == self._invocation and operation['invocation'] != self._source._invocation, 'parent-invocation-association')
        outputs = receipt['outputs']
        need(len(outputs) == 1 and not outputs[0]['partial'], 'parent-final-output-required')
        proof = last['artifacts']; need(proof is not None, 'artifact-current-required')
        artifact = s.a.Model(proof['history'], s.UPSTREAM.artifact)
        content = s.a.Database(proof['content'], s.UPSTREAM.artifact)
        version, logical, body = artifact.source_for(content, outputs[0]['subject'], src.config['scope'], True)
        need(artifact._versions[version['artifact']['id']] == outputs[0]['subject'] and body['content_length'] > 0, 'parent-content-current')
        witness = dict(version='ct86.parent-own-current-result.v1', issuer='BP01', inputs=self._bootstrap['inputs'],
                       base=self._base, initial=self._initial, current=state['current'], parent=cfg['parent'],
                       criteria=root['criteria'], child=state['current']['run:' + cfg['run']], wait_uses=state['wait_uses'],
                       actor=cfg['actor'], scope=cfg['scope'], source_scope=src.config['scope'], source_config=src.config_digest,
                       invocation=self._invocation, journal=p.journal_digest(['ct86.parent-source.v1', src.config, src._history]),
                       command=src._head, consumption=receipt_ref, operation=src._operation, completion=src._completion,
                       sources=operation['sources'], source_cut=operation['source_cut'], output=outputs[0],
                       artifact_revision=version, artifact=logical, content=body)
        p.bounded(witness)
        return copy.deepcopy(witness)

    def witness(self): self._integrity(); return self._witness()

    def _profile(self, envelope):
        if envelope['request']['action'] != 'revise': return
        need(self._parent_source._revision is None, 'single-parent-operation')
        body = envelope['request']['data']['operation']['payload']
        need(body['mode'] == 'generic' and body['transformation'] is None and not body['no_output'], 'parent-source-profile')
        need(len(body['targets']) == 1 and body['targets'][0]['required'] and not body['targets'][0]['eligibility_required'], 'parent-required-output')
        need(body['invocation'] == self._invocation, 'parent-invocation-association')

    def _preserved(self):
        state = self._authority.snapshot()['execution']; cfg = self._bootstrap['source']['config']
        need(state['runs'][cfg['run']] == self._child_fact and state['wait_uses'] == self._wait_uses and
             state['runs'][cfg['parent']]['criteria'] == self._parent_fact['criteria'], 'child-criteria-wait-preserved')

    def _accept(self, event):
        size = p.bounded(event)
        need(type(event) is dict and event.get('kind') in ('parent-source', 'authority', 'execution'), 'event-kind')
        kind = event['kind']
        need(set(event) == ({'kind', 'transition', 'witness'} if kind == 'execution' else {'kind', 'envelope'}), 'event-shape')
        if kind == 'execution':
            transition = event['transition']
            need(type(transition) is dict and set(transition) == {'kind', 'execution', 'database', 'decision', 'command', 'now'} and
                 transition['kind'] == 'transition', 'transition-shape')
            envelope = transition['execution']; self._authority._machine.schemas.check(envelope)
            q = envelope['request']
        elif kind == 'authority':
            envelope = event['envelope']
            need(type(envelope) is dict and set(envelope) == {'kind', 'owner', 'event'} and
                 envelope['kind'] == 'authority' and envelope['owner'] in ('authorization', 'approval'), 'authority-only')
            owner = self._authority._authority
            (owner._auth.schemas if envelope['owner'] == 'authorization' else owner.schemas).check(envelope['event'])
            q = envelope['event']['request']
        else:
            envelope = event['envelope']; self._parent_source.schemas.check(envelope, 'envelope')
            self._parent_source.schemas.check(envelope['request']['data'], envelope['request']['action'])
            q = envelope['request']
        identity = q['idempotency']
        need(type(identity) is str and identity not in self._reserved, 'reserved-source-identity')
        old = self._claims.get(identity)
        if old is not None:
            need(s.same(event, old['event']), 'application-payload-conflict')
            return copy.deepcopy(dict(grants=NO_GRANTS, historical_replay=True, fixture_execution_applied=False,
                                      historical_result=old['result']))
        need(len(self._history) < p.MAX_EVENTS and self._bytes + size <= p.MAX_TOTAL_BYTES, 'history-limit')
        self._preserved()
        if kind == 'parent-source':
            self._profile(envelope); result = self._parent_source._execute(envelope)
            shared_bindings(self._source._source, self._parent_source)
        elif kind == 'authority': result = self._authority.apply(envelope)
        else:
            cfg = self._bootstrap['source']['config']; op = q['operation']
            need(q['run'] == cfg['parent'] and q['workorder'] == cfg['workorder'] and q['peer'] is None and
                 op in ('run.request-stop', 'run.record-drain', 'run.close'), 'parent-convergence-profile')
            if op == 'run.request-stop':
                need(q['data']['reason'] in ('complete', 'failure') and q['data']['mode'] == 'protective' and
                     q['data']['cancellation_source'] is None, 'parent-protective-stop-only')
            if op == 'run.record-drain':
                need(q['data']['reason'] == 'none' and q['data']['mode'] == 'none' and
                     q['data']['cancellation_source'] is None, 'parent-no-new-control')
            if op == 'run.close':
                witness = self._witness()
                need(s.same(event['witness'], witness), 'parent-result-witness-binding')
                need(q['data']['result'] == result_reference(witness), 'parent-result-reference-binding')
                need([x for x in envelope['proofs'] if x['role'] == 'results'] == [results_proof(q, witness)], 'parent-results-proof-binding')
            else: need(event['witness'] is None, 'unexpected-witness')
            result = self._authority.apply(transition)
        self._preserved()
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
        return copy.deepcopy(result)
