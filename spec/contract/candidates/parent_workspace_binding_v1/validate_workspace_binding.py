#!/usr/bin/env python3
"""Unissued CT92: new parent A commits a protected native Workspace relationship."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT92 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

a = launcher.native('parent_result_continuation_v1', 'validate_parent_continuation.py')
c = launcher.workspace()
p, e, need = a.p, a.e, a.need
ERRORS = tuple(dict.fromkeys((*a.Rejection, c.Rejection)))
ROOT = Path(__file__).resolve().parent
VERSION = 'ct92.parent-workspace-binding.v1'
NO_GRANTS = dict(a.NO_GRANTS, fixture_observation_current=False,
                 fixture_full_run_observation_current=False)
UNKNOWN = ['context', 'history', 'effects', 'leases', 'provider',
           'provider_checkpoint', 'plan', 'step']


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_workspace_binding.py')}
    return dict(revision='ct92-unissued-parent-workspace-binding-v1', digest=c.digest(files),
                parent=a.contract_inputs(), native_files=c.digest(launcher.pins.FILES))


def actor_reference(actor):
    # Private exact identity correspondence, not a new BP03 actor fact.
    return c.record('actor', 'ct92:' + c.digest(actor), actor)['ref']


def source_proof(request, witness):
    p.bounded(witness)
    body = dict(role='source_cuts', issuer='BP01', request_digest=e.digest(request),
                current=True, status='satisfied')
    return dict(ref=e.ref('predicate', 'ct92:' + p.journal_digest([VERSION, witness, body]), '1', body), **body)


def workspace_state(owner):
    return {key: value for key, value in owner.__dict__.items() if key != 'schemas'}


def bound_state(view):
    parent = view['parent']
    remaining = p.MAX_TOTAL_BYTES // 2
    # Fixed five complete segments; no native bound is enlarged or flattened.
    segments = (parent['source'], parent['authority'],
                {k: v for k, v in parent.items() if k not in ('source', 'authority')},
                view['workspace'], {k: v for k, v in view.items() if k not in ('parent', 'workspace')})
    for segment in segments:
        remaining -= p.bounded(segment, remaining, owned=True)


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy({k: v for k, v in model.__dict__.items() if k not in ('_parent', '_workspace')})
    staged._parent = a.clone(model._parent)
    staged._workspace = copy.deepcopy(model._workspace, {id(model._workspace.schemas): model._workspace.schemas})
    return staged


class Model:
    """Serial, protected in-memory composition; original CT58/06 alone writes execution."""
    def __init__(self, parent, workspace, inputs, history=()):
        total = p.bounded(dict(parent=parent, workspace=workspace, inputs=inputs), p.MAX_TOTAL_BYTES)
        need(type(parent) is dict and set(parent) == {'source', 'authority_source', 'inputs', 'history'}, 'binding-parent-bootstrap')
        need(a.s.same(inputs, contract_inputs()), 'binding-contract-inputs')
        self._parent = a.Model(**copy.deepcopy(parent))
        # Existing committed continuations cannot acquire a relationship later.
        need(not any(x['kind'] == 'continue' for x in self._parent.history()), 'binding-new-continuation-only')
        self._workspace = c.WorkspaceModel(copy.deepcopy(workspace))
        self._bootstrap = copy.deepcopy(dict(parent=parent, workspace=workspace, inputs=inputs))
        self._history, self._claims, self._bytes, self._fork = [], {}, total, None
        need(type(history) in (list, tuple) and len(history) <= p.MAX_EVENTS, 'history-limit')
        for event in history:
            count = len(self._history); self._accept(event)
            need(len(self._history) == count + 1, 'duplicate-history-event')
        self._seal()

    def _view(self):
        return dict(parent=self._parent.snapshot(), workspace=workspace_state(self._workspace),
                    bootstrap=self._bootstrap, history=self._history, claims=self._claims,
                    bytes=self._bytes, fork=self._fork)

    def _seal(self):
        view = self._view(); bound_state(view); self._sealed = copy.deepcopy(view)

    def _integrity(self):
        self._parent._integrity()
        view = self._view(); bound_state(view); bound_state(self._sealed)
        need(a.s.same(view, self._sealed), 'binding-state-integrity')

    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def execution(self): self._integrity(); return self._parent.execution()

    def _workspace_request(self, envelope, operation):
        self._workspace.schemas.check(envelope)
        q = envelope['request']; cfg = self._bootstrap['parent']['source']['config']
        lineage = dict(zip(('business', 'client', 'tenant', 'principal'),
                           self._parent.execution()['runs'][cfg['parent']]['lineage']))
        need(q['operation'] == operation and q['target_lineage'] == lineage, 'binding-workspace-lineage')
        need(q['actor'] == actor_reference(cfg['actor']) and
             q['purpose'] == self._bootstrap['parent']['source']['source_config']['purpose'], 'binding-workspace-actor-purpose')
        need(q['idempotency'] not in self._workspace._replays, 'binding-fresh-workspace-event')
        db = c.Database(envelope['database'], self._workspace.schemas)
        src = c.workspace(db, q['source'])
        need(src['lineage'] == lineage and c.cut(db, src['cut'])['lineage'] == lineage, 'binding-source-lineage')
        for ref in db.closure(q):
            if ref['kind'] in ('source', 'cut', 'workspace'):
                need(db.resolve(ref)['lineage'] == lineage, 'binding-source-lineage')
        need(self._workspace._heads.get(q['source']['id']) == q['source'], 'binding-current-source')
        return q

    def _prepare(self, transition, read):
        need(self._fork is not None, 'binding-produced-workspace-required')
        need(type(transition) is dict and transition.get('kind') == 'continue', 'binding-continuation')
        envelope = transition['transition']['execution']; self._parent._authority._machine.schemas.check(envelope)
        q = envelope['request']; prepared = self._parent.prepare()
        cfg = self._bootstrap['parent']['source']['config']
        need(q['operation'] == 'run.continue-wait' and q['run'] == cfg['parent'] and
             q['workorder'] == cfg['workorder'] and q['peer'] is None, 'binding-parent-profile')
        need(transition['witness'] == prepared['witness'] and q['data']['cuts'] == [prepared['cut']], 'binding-original-result-cut')
        rq = self._workspace_request(read, 'read')
        head = self._fork['result']['head']
        need(rq['source'] == head and rq['expected'] == head and rq['target_id'] == head['id'], 'binding-produced-head')
        result = self._workspace.apply(read)
        need(result['disposition'] == 'read' and not result['applied'] and result['head'] == head, 'binding-native-read')
        witness = dict(version=VERSION, request=e.digest(q), parent=prepared['witness']['current']['run:' + cfg['parent']],
            result_cut=prepared['cut'], result_witness=p.journal_digest(prepared['witness']),
            workspace=head, workspace_cut=rq['result_cut'], lineage=rq['target_lineage'],
            actor=rq['actor'], purpose=rq['purpose'], seed=p.journal_digest(self._bootstrap['workspace']),
            fork=p.journal_digest(self._fork), read=p.journal_digest(read))
        p.bounded(witness)
        return witness

    def prepare(self, transition, read):
        self._integrity(); p.bounded(dict(transition=transition, read=read))
        return copy.deepcopy(clone(self)._prepare(copy.deepcopy(transition), copy.deepcopy(read)))

    def _accept(self, event):
        size = p.bounded(event)
        need(type(event) is dict and event.get('kind') in ('workspace', 'parent', 'continue'), 'binding-event-kind')
        kind = event['kind']
        need(set(event) == ({'kind', 'transition', 'read', 'binding'} if kind == 'continue' else {'kind', 'envelope'}), 'binding-event-shape')
        if kind == 'workspace': identity = event['envelope']['request']['idempotency']
        elif kind == 'parent':
            native = event['envelope']; need(native.get('kind') in ('source', 'authority'), 'binding-parent-event')
            identity = (native['envelope']['event'] if native['kind'] == 'authority' else native['envelope'])['request']['idempotency']
        else: identity = event['transition']['transition']['execution']['request']['idempotency']
        need(type(identity) is str, 'binding-event-identity')
        prior = self._claims.get(identity)
        if prior is not None:
            need(a.s.same(event, prior['event']), 'binding-payload-conflict')
            return dict(historical_replay=True, grants=copy.deepcopy(NO_GRANTS), mapping=None)
        need(len(self._history) < p.MAX_EVENTS and self._bytes + size <= p.MAX_TOTAL_BYTES, 'history-limit')
        mapping = None
        if kind == 'workspace':
            need(self._fork is None, 'binding-single-fork')
            self._workspace_request(event['envelope'], 'fork')
            result = self._workspace.apply(event['envelope'])
            need(result['applied'] and result['disposition'] == 'forked', 'binding-native-fork')
            self._fork = copy.deepcopy(dict(envelope=event['envelope'], result=result))
        elif kind == 'parent': result = self._parent.apply(event['envelope'])
        else:
            witness = self._prepare(event['transition'], event['read'])
            need(a.s.same(event['binding'], witness), 'binding-witness')
            envelope = event['transition']['transition']['execution']; q = envelope['request']
            need([x for x in envelope['proofs'] if x['role'] == 'source_cuts'] == [source_proof(q, witness)], 'binding-source-proof')
            result = self._parent.apply(event['transition'])
            native = result['native']
            if not result['historical_replay'] and native.get('path') == 'A' and native.get('fixture_execution_applied'):
                state = self._parent.execution()
                need(len(native['successors']) == 1, 'binding-single-successor')
                successor = native['successors'][0]
                rows = [x for x in state['history'] if x['ref'] == successor]
                proof = source_proof(q, witness)['ref']
                need(len(rows) == 1 and rows[0]['payload']['predecessor'] == witness['parent'] and
                     rows[0]['payload']['decision'] == envelope['decision']['ref'] and
                     proof in rows[0]['payload']['inputs'] and
                     rows[0]['payload']['fact']['cuts'] == [witness['result_cut']], 'binding-committed-successor')
                mapping = dict(witness=copy.deepcopy(witness), successor=successor, decision=envelope['decision']['ref'], proof=proof)
        wrapped = dict(native=result, historical_replay=False, mapping=mapping, grants=copy.deepcopy(NO_GRANTS))
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._claims[identity] = copy.deepcopy(dict(event=event, result=wrapped))
        bound_state(self._view())
        return copy.deepcopy(wrapped)

    def apply(self, event, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        p.bounded(event)
        self._integrity(); staged = clone(self); result = staged._accept(copy.deepcopy(event)); staged._seal()
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise a.s.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise a.s.SimulatedCrash(True)
        return result


def resolve(bootstrap, cut, inputs):
    """Protected historical consumer; reconstruct all producers and the original A."""
    p.bounded(dict(bootstrap=bootstrap, cut=cut, inputs=inputs), p.MAX_TOTAL_BYTES)
    need(type(bootstrap) is dict and set(bootstrap) == {'parent', 'workspace', 'inputs', 'history'}, 'binding-resolve-bootstrap')
    need(a.s.same(inputs, contract_inputs()), 'binding-contract-inputs')
    owner = Model(**copy.deepcopy(bootstrap)); owner._integrity()
    matches = [x['result']['mapping'] for x in owner._claims.values() if x['result']['mapping'] is not None and
               a.s.same(x['result']['mapping']['witness']['result_cut'], cut)]
    need(len(matches) == 1, 'binding-unresolved')
    result = dict(version=VERSION, historical_provenance=True, mapping=matches[0],
                  unknown_source_dimensions=UNKNOWN.copy(), source_bundle=None,
                  projection=None, grants=copy.deepcopy(NO_GRANTS))
    c.common.canonical_json(result)
    return copy.deepcopy(result)


def check_source():
    launcher.verify_sources(); a.launcher.verify_sources(); a.r.check_source(); a.n.check_source(); c.check_source()
    return dict(protected_construction_only=True, workspace_only=True, contract_issued=False, platform_gate=False)
