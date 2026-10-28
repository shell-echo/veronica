#!/usr/bin/env python3
"""Unissued CT78: current committed root result -> original native WorkOrder close."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT78 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

p = launcher.load_base()
c, e, s, need, Rejection = p.c, p.e, p.s, p.need, p.Rejection
ROOT = Path(__file__).resolve().parent


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_workorder_result.py')}
    return dict(revision='ct78-unissued-workorder-root-result-v1', digest=c.digest(hashes),
                root_contract=p.contract_inputs(), root_files=c.digest(launcher.pins.FILES))


def workorder_results_proof(request, witness):
    p.bounded(request)
    p.bounded(witness)
    body = dict(role='results', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    identity = c.digest(['ct78.workorder-results-proof.v1', p.journal_digest(witness), body['request_digest']])
    return dict(ref=e.ref('predicate', identity, '1', body), **body)


class Model(p.Model):
    """One owner/journal; only the explicitly new entry selects WorkOrder close."""
    def __init__(self, config, admission, source_config, inputs, history=()):
        p.bounded(inputs)
        need(s.same(inputs, contract_inputs()), 'workorder-contract-inputs')
        self._workorder_inputs = copy.deepcopy(inputs)
        super().__init__(config, admission, source_config, history)

    def _view(self):
        return dict(super()._view(), workorder_inputs=self._workorder_inputs)

    def _seal(self):
        need(self._bytes + p.bounded(self._workorder_inputs) <= p.MAX_TOTAL_BYTES, 'composite-journal-limit')
        super()._seal()

    def _workorder_witness(self):
        cfg, src, state = self._config, self._source, self._execution.snapshot()
        wo, root = state['workorder'], state['runs'][cfg['run']]
        need(wo['phase'] == 'closing' and root['phase'] == 'closed', 'closed-root-required')
        need(wo['root'] == cfg['run'] and len(state['runs']) == 1 and not root['children'], 'single-root-tree')
        need(root['criteria']['ref'] == cfg['criteria'] and root['result'] is not None, 'root-result-required')
        root_ref = state['current']['run:' + cfg['run']]
        rows = [x for x in state['history'] if x['ref'] == root_ref]
        need(len(rows) == 1 and s.same(rows[0]['payload']['fact'], root), 'root-terminal-fact')
        payload = rows[0]['payload']
        application = payload['idempotency']
        matches = [(i, x) for i, x in enumerate(self._history)
                   if x['entry'] == 'execution' and x['envelope']['request']['idempotency'] == application]
        need(len(matches) == 1, 'root-close-application')
        close_index, event = matches[0]
        envelope, original = event['envelope'], event['witness']
        request = envelope['request']
        applied = state['applied_dispositions'].get(application)
        need(request['operation'] == 'run.close' and applied is not None and applied['path'] == 'A'
             and applied['successors'] == [root_ref] and payload['decision'] == envelope['decision']['ref'], 'root-close-commit')
        need(original is not None and root['result'] == request['data']['result'] == p.result_reference(original), 'root-result-binding')
        need(s.same(original['criteria'], root['criteria']) and original['invocation'] == self._invocation, 'root-criteria-invocation')
        # Journal position is an owning-model ordering boundary, not physical or
        # cross-owner time. A historical positive replay appends no new event.
        source_events = [(i, x) for i, x in enumerate(self._history) if x['entry'] == 'source']
        need(bool(source_events) and source_events[-1][0] > close_index, 'post-root-consume-required')
        last = source_events[-1][1]['envelope']
        need(s.same(last, src._history[-1]) and last['request']['action'] == 'consume', 'current-consume-required')
        command = src._resolve(src._head, 'capability-completion-command')
        receipt_ref = command['decision']
        receipt = src._resolve(receipt_ref, 'capability-completion-consumption')
        need(receipt['outcome'] == 'conformant' and receipt['operation'] == src._operation
             and receipt['completion'] == src._completion, 'current-consume-conformant')
        need(src._operation == original['operation'] and src._completion == original['completion'], 'root-source-current')
        operation = src._resolve(src._operation, 'capability-operation-revision')
        need(operation['invocation'] == original['invocation'] and operation['sources'] == original['sources']
             and operation['source_cut'] == original['source_cut'], 'root-source-cut')
        need(receipt['outputs'] == [original['output']] and not original['output']['partial'], 'root-output-current')
        proof = last['artifacts']
        need(proof is not None, 'artifact-current-required')
        artifact = s.a.Model(proof['history'], s.UPSTREAM.artifact)
        content = s.a.Database(proof['content'], s.UPSTREAM.artifact)
        version, logical, source = artifact.source_for(content, original['output']['subject'], src.config['scope'], True)
        need(artifact._versions[version['artifact']['id']] == original['output']['subject'], 'artifact-current-required')
        need(s.same(version, original['artifact_revision']) and s.same(logical, original['artifact'])
             and s.same(source, original['content']) and source['content_length'] > 0, 'root-content-current')
        witness = dict(version='ct78.bp01-workorder-root-result-witness.v1', issuer='BP01',
                       inputs=self._workorder_inputs, execution_base=self._base,
                       workorder=state['current']['workorder:' + cfg['workorder']], root=root_ref,
                       tree_cut=[root_ref], outcome=root['outcome'], result=root['result'], criteria=root['criteria'],
                       actor=cfg['actor'], scope=cfg['scope'], source_scope=src.config['scope'], invocation=self._invocation,
                       root_close_application=application, root_close_request=e.digest(request),
                       root_close_decision=payload['decision'], root_result_witness=original,
                       current_command=src._head, current_consumption=receipt_ref,
                       current_journal_cut=p.journal_digest(['ct78.native-current.v1', src.config, src._history]))
        p.bounded(witness)
        return copy.deepcopy(witness)

    def workorder_witness(self):
        self._integrity()
        return self._workorder_witness()

    def _execute(self, event):
        if type(event) is not dict or event.get('entry') != 'workorder':
            return super()._execute(event)
        size = p.bounded(event)
        need(set(event) == {'entry', 'envelope', 'witness'}, 'event-shape')
        envelope = event['envelope']
        self._execution.schemas.check(envelope)
        q = envelope['request']
        identity = q['idempotency']
        need(identity != self._admission['request']['idempotency'], 'reserved-application')
        old = self._claims.get(identity)
        if old is not None:
            need(s.same(event, old['event']), 'application-payload-conflict')
            return dict(copy.deepcopy(old['result']), historical_replay=True)
        need(len(self._history) < p.MAX_EVENTS and self._bytes + size + p.bounded(self._workorder_inputs) <= p.MAX_TOTAL_BYTES,
             'composite-journal-limit')
        self._context(q)
        need(q['operation'] == 'wo.close', 'workorder-operation-profile')
        witness = self._workorder_witness()
        need(s.same(event['witness'], witness), 'workorder-witness-binding')
        results = [x for x in envelope['proofs'] if x['role'] == 'results']
        need(s.same(results, [workorder_results_proof(q, witness)]), 'workorder-results-proof-binding')
        result = self._execution.apply(envelope)
        wrapped = dict(entry='workorder', native=result, historical_replay=False, grants=p.NO_GRANTS)
        self._history.append(copy.deepcopy(event))
        self._bytes += size
        self._claims[identity] = dict(event=copy.deepcopy(event), result=copy.deepcopy(wrapped))
        p.bounded(self._view(), p.MAX_TOTAL_BYTES, owned=True)
        return copy.deepcopy(wrapped)

    def apply_workorder(self, envelope, witness, fail_at=None):
        return self._apply(dict(entry='workorder', envelope=envelope, witness=witness), fail_at)
