#!/usr/bin/env python3
"""Unissued CT87: actual CT86 root result and closed child -> native WorkOrder close."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT87 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

b = launcher.load_base()
p, c, e, s, need, Rejection = b.p, b.c, b.e, b.s, b.need, b.Rejection
ROOT = Path(__file__).resolve().parent


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_tree_workorder_result.py')}
    return dict(revision='ct87-unissued-tree-workorder-result-v1', digest=c.digest(hashes),
                root_inputs=b.contract_inputs(), root_files=c.digest(launcher.pins.FILES))


def workorder_results_proof(request, witness):
    p.bounded(request); p.bounded(witness)
    body = dict(role='results', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    identity = c.digest(['ct87.workorder-tree-results.v1', p.journal_digest(witness), body['request_digest']])
    return dict(ref=e.ref('predicate', identity, '1', body), **body)


class Model(b.Model):
    def __init__(self, source, authority_source, continuation_history, source_config, inputs, history=()):
        size = p.bounded(inputs)
        need(s.same(inputs, contract_inputs()), 'tree-workorder-contract-inputs')
        self._workorder_inputs = copy.deepcopy(inputs)
        # Original CT86 constructs exactly the same CT83/58 writer and empty
        # parent source. This entry reduces the complete shared journal below.
        super().__init__(source, authority_source, continuation_history, source_config, b.contract_inputs())
        self._bytes += size
        need(self._bytes <= p.MAX_TOTAL_BYTES, 'history-limit')
        need(type(history) in (list, tuple) and len(history) <= p.MAX_EVENTS, 'history-limit')
        for event in history:
            count = len(self._history); self._accept(event)
            need(len(self._history) == count + 1, 'duplicate-history-event')
        self._seal()

    def _view(self):
        return dict(super()._view(), workorder_inputs=self._workorder_inputs)

    def _workorder_witness(self):
        cfg, src = self._bootstrap['source']['config'], self._parent_source
        state = self._authority.snapshot()['execution']; wo = state['workorder']
        root, child = state['runs'][cfg['parent']], state['runs'][cfg['run']]
        need(wo['phase'] == 'closing' and root['phase'] == 'closed', 'closed-root-required')
        need(wo['root'] == cfg['parent'] and len(state['runs']) == 2 and
             root['children'] == {'required': cfg['run']} and child['parent'] == cfg['parent'] and
             child['phase'] == 'closed' and child['outcome'] == 'succeeded', 'closed-required-child-tree')
        need(root['outcome'] in ('succeeded', 'failed') and root['result'] is not None, 'root-result-profile')
        root_ref = state['current']['run:' + cfg['parent']]
        rows = [x for x in state['history'] if x['ref'] == root_ref]
        need(len(rows) == 1 and s.same(rows[0]['payload']['fact'], root), 'root-terminal-fact')
        payload = rows[0]['payload']; application = payload['idempotency']
        matches = [(i, x) for i, x in enumerate(self._history) if x['kind'] == 'execution' and
                   x['transition']['execution']['request']['idempotency'] == application]
        need(len(matches) == 1, 'root-close-application')
        close_index, event = matches[0]
        envelope, original = event['transition']['execution'], event['witness']; q = envelope['request']
        applied = state['applied_dispositions'].get(application)
        need(q['operation'] == 'run.close' and q['run'] == cfg['parent'] and applied is not None and
             applied['path'] == 'A' and applied['successors'] == [root_ref] and
             payload['decision'] == envelope['decision']['ref'], 'root-close-commit')
        need(original is not None and root['result'] == q['data']['result'] == b.result_reference(original), 'root-result-binding')
        need(original['inputs'] == self._bootstrap['inputs'] and original['criteria'] == root['criteria'] and
             original['invocation'] == self._invocation and original['wait_uses'] == state['wait_uses'], 'root-criteria-invocation')
        observations = [(i, x) for i, x in enumerate(self._history) if x['kind'] == 'parent-source']
        need(bool(observations) and observations[-1][0] > close_index, 'post-root-consume-required')
        last = observations[-1][1]['envelope']
        need(s.same(last, src._history[-1]) and last['request']['action'] == 'consume', 'current-consume-required')
        command = src._resolve(src._head, 'capability-completion-command'); receipt_ref = command['decision']
        receipt = src._resolve(receipt_ref, 'capability-completion-consumption')
        need(receipt['outcome'] == 'conformant' and receipt['operation'] == src._operation and
             receipt['completion'] == src._completion, 'current-consume-conformant')
        need(src._operation == original['operation'] and src._completion == original['completion'], 'root-source-current')
        operation = src._resolve(src._operation, 'capability-operation-revision')
        need(operation['invocation'] == original['invocation'] == self._invocation and
             operation['sources'] == original['sources'] and operation['source_cut'] == original['source_cut'], 'root-source-cut')
        need(receipt['outputs'] == [original['output']] and not original['output']['partial'], 'root-output-current')
        proof = last['artifacts']; need(proof is not None, 'artifact-current-required')
        artifact = s.a.Model(proof['history'], s.UPSTREAM.artifact); content = s.a.Database(proof['content'], s.UPSTREAM.artifact)
        version, logical, body = artifact.source_for(content, original['output']['subject'], src.config['scope'], True)
        need(artifact._versions[version['artifact']['id']] == original['output']['subject'], 'artifact-current-required')
        need(s.same((version, logical, body), (original['artifact_revision'], original['artifact'], original['content'])) and
             body['content_length'] > 0, 'root-content-current')
        witness = dict(version='ct87.workorder-tree-current-result.v1', issuer='BP01', inputs=self._workorder_inputs,
                       execution_base=self._base, workorder=state['current']['workorder:' + cfg['workorder']],
                       root=root_ref, tree_cut=[state['current']['run:' + key] for key in sorted(state['runs'])],
                       current=state['current'], outcome=root['outcome'], result=root['result'], criteria=root['criteria'],
                       wait_uses=state['wait_uses'], actor=cfg['actor'], scope=cfg['scope'], source_scope=src.config['scope'],
                       invocation=self._invocation, root_close=application, root_request=e.digest(q),
                       root_decision=payload['decision'], root_result_witness=original, current_command=src._head,
                       current_consumption=receipt_ref, current_journal=p.journal_digest(['ct87.parent-current.v1', src.config, src._history]))
        p.bounded(witness)
        return copy.deepcopy(witness)

    def workorder_witness(self):
        self._integrity(); return self._workorder_witness()

    def _accept(self, event):
        if type(event) is not dict or event.get('kind') != 'workorder': return super()._accept(event)
        size = p.bounded(event)
        need(set(event) == {'kind', 'transition', 'witness'}, 'event-shape')
        transition = event['transition']
        need(type(transition) is dict and set(transition) == {'kind', 'execution', 'database', 'decision', 'command', 'now'} and
             transition['kind'] == 'transition', 'transition-shape')
        envelope = transition['execution']; self._authority._machine.schemas.check(envelope); q = envelope['request']
        identity = q['idempotency']
        need(type(identity) is str and identity not in self._reserved, 'reserved-source-identity')
        old = self._claims.get(identity)
        if old is not None:
            need(s.same(event, old['event']), 'application-payload-conflict')
            return copy.deepcopy(dict(grants=b.NO_GRANTS, historical_replay=True, fixture_execution_applied=False,
                                      historical_result=old['result']))
        need(len(self._history) < p.MAX_EVENTS and self._bytes + size <= p.MAX_TOTAL_BYTES, 'history-limit')
        cfg = self._bootstrap['source']['config']
        need(q['operation'] == 'wo.close' and q['run'] == cfg['parent'] and
             q['workorder'] == cfg['workorder'] and q['peer'] is None, 'workorder-operation-profile')
        lineage = [c.digest(cfg['scope'][k]) for k in ('business_application', 'client_application', 'tenant', 'principal')]
        need(q['actor'] == c.digest(cfg['actor']) and q['lineage'] == lineage, 'workorder-actor-lineage')
        self._preserved(); witness = self._workorder_witness()
        need(s.same(event['witness'], witness), 'workorder-witness-binding')
        need([x for x in envelope['proofs'] if x['role'] == 'results'] == [workorder_results_proof(q, witness)], 'workorder-results-proof-binding')
        before = self._authority.snapshot()['execution']; result = self._authority.apply(transition)
        after = self._authority.snapshot()['execution']
        need(after['runs'] == before['runs'] and after['wait_uses'] == before['wait_uses'], 'runs-wait-preserved')
        self._preserved()
        wrapped = dict(native=result, grants=b.NO_GRANTS, historical_replay=False)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._claims[identity] = dict(event=copy.deepcopy(event), result=copy.deepcopy(wrapped))
        b.bound_state(self._view())
        return copy.deepcopy(wrapped)
