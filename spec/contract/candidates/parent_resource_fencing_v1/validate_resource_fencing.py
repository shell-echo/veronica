#!/usr/bin/env python3
"""Finite native Resource Lease fencing for an anchored joint parent continuation."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT97 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

j = launcher.native('parent_joint_source_binding_v1', 'validate_joint_binding.py')
r = launcher.resource()
p, c, e, need = j.p, j.c, j.e, j.need
ERRORS = tuple(dict.fromkeys((*j.ERRORS, r.Rejection)))
SimulatedCrash = j.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct97.parent-resource-fencing.v1'
NO_GRANTS = dict(j.NO_GRANTS, **{k: v for k, v in r.NO_GRANTS.items() if k not in j.NO_GRANTS})
EXTRA = {'_resource', '_resource_bootstrap', '_anchor', '_activation', '_lease_inputs',
         '_outer_history', '_outer_claims', '_fence_mappings', '_outer_bytes'}
CORE = {'_context', '_parent', '_workspace', '_fork', '_bootstrap', '_inputs',
        '_history', '_claims', '_mappings', '_bytes', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_resource_fencing.py')}
    return dict(revision='ct97-unissued-parent-resource-fencing-v1', digest=c.digest(files),
                joint=j.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


def intent(scope, actor, purpose, workorder='work', run='root'):
    return dict(profile=VERSION, operations=['run.activate', 'run.continue-wait'],
                workorder=workorder, run=run, scope=copy.deepcopy(scope),
                actor=copy.deepcopy(actor), purpose=purpose)


def resource_owner(bootstrap):
    p.bounded(bootstrap)
    need(type(bootstrap) is dict and set(bootstrap) == {'config', 'history', 'intent'}, 'resource-bootstrap')
    history = bootstrap['history']
    need(type(history) is list and len(history) == 2 and
         all(type(row) is dict and type(row.get('request')) is dict for row in history) and
         [row['request'].get('operation') for row in history] == ['plan', 'activate'], 'resource-prefix')
    owner = r.Model(copy.deepcopy(bootstrap['config']), copy.deepcopy(history))
    use = bootstrap['intent']; cfg = owner.config
    need(type(use) is dict and set(use) == {'profile', 'operations', 'workorder', 'run', 'scope', 'actor', 'purpose'}, 'resource-intent')
    need(use == intent(cfg['scope'], cfg['actor'], cfg['purpose'], use['workorder'], use['run']) and
         cfg['payload_digest'] == e.digest(use), 'resource-bounded-use')
    need(cfg['subject']['kind'] == 'platform-technical-operation', 'resource-subject')
    owner.check_use(owner.proof())
    return owner


def source_basis(owner):
    # Full primitive input/journal reconstruct every native record and cache.
    return dict(config=p.journal_digest(owner.config), history=p.journal_digest(owner.history()))


def anchor_record(owner, bootstrap):
    proof = owner.proof(); checked = owner.check_use(proof)
    body = dict(version=VERSION, inputs=contract_inputs(), intent=bootstrap['intent'],
                bootstrap=p.journal_digest(bootstrap), source_basis=source_basis(owner),
                proof=proof, consumption=p.journal_digest(checked))
    return dict(ref=e.ref('fencing', 'ct97:' + p.journal_digest(body), '1', body), payload=body)


def anchor(bootstrap):
    return anchor_record(resource_owner(bootstrap), bootstrap)


def fencing_proof(request, witness):
    p.bounded(witness)
    body = dict(role='fencing', issuer='BP04', request_digest=e.digest(request), current=True, status='satisfied')
    return dict(ref=e.ref('predicate', 'ct97:' + p.journal_digest([VERSION, witness, body]), '1', body), **body)


def activation_witness(request, bootstrap, record):
    need(request['operation'] == 'run.activate' and request['run'] == bootstrap['intent']['run'] and
         request['workorder'] == bootstrap['intent']['workorder'] and
         request['data']['fencing'] == record['ref'], 'activation-fence')
    need(request['actor'] == e.digest(bootstrap['intent']['actor']) and
         request['lineage'] == [e.digest(bootstrap['intent']['scope'][k]) for k in
                              ('business_application', 'client_application', 'tenant', 'principal')], 'activation-identity')
    return dict(version=VERSION, phase='activation', inputs=contract_inputs(),
                request=e.digest(request), anchor=record['ref'], source=record['payload'])


def clone(model):
    staged = object.__new__(Model)
    excluded = {'_context', '_parent', '_workspace', '_resource'}
    staged.__dict__ = copy.deepcopy({k: v for k, v in model.__dict__.items() if k not in excluded})
    staged._context = copy.deepcopy(model._context)
    staged._parent = j.a.clone(model._parent)
    staged._workspace = copy.deepcopy(model._workspace, {id(model._workspace.schemas): model._workspace.schemas})
    staged._resource = copy.deepcopy(model._resource, {id(model._resource.schemas): model._resource.schemas})
    return staged


class Model(j.Model):
    def __init__(self, context, parent, workspace, resource, inputs, history=()):
        j.bound([resource, inputs], owned=False)
        need(j.a.s.same(inputs, contract_inputs()), 'resource-contract-inputs')
        self._resource = resource_owner(resource)
        self._resource_bootstrap = copy.deepcopy(resource)
        self._anchor = anchor_record(self._resource, resource)
        self._activation = None
        self._lease_inputs = copy.deepcopy(inputs)
        self._outer_history, self._outer_claims, self._fence_mappings = [], {}, {}
        self._outer_bytes = sum(p.bounded(x, j.MAX_STATE) for x in
            j.bootstrap_parts(context, parent) + [workspace, j.contract_inputs(), resource, inputs])
        j.Model.__init__(self, context, parent, workspace, j.contract_inputs())
        cfg = self._bootstrap['parent']['source']['config']
        expected = intent(cfg['scope'], cfg['actor'], self._bootstrap['parent']['source']['source_config']['purpose'],
                          cfg['workorder'], cfg['parent'])
        need(self._resource_bootstrap['intent'] == expected, 'resource-parent-use')
        prefix = self._bootstrap['parent']['source']['execution_history']
        starts = [row for row in prefix if row['request']['operation'] == 'run.activate' and
                  row['request']['run'] == cfg['parent']]
        need(len(starts) == 1, 'single-parent-activation')
        event = starts[0]; witness = activation_witness(event['request'], resource, self._anchor)
        proof = fencing_proof(event['request'], witness)
        need([x for x in event['proofs'] if x['role'] == 'fencing'] == [proof], 'activation-resource-proof')
        state = self._parent.execution()
        rows = [row for row in state['history'] if row['ref']['kind'] == 'run' and row['ref']['id'] == cfg['parent'] and
                row['payload']['idempotency'] == event['request']['idempotency']]
        need(len(rows) == 1 and rows[0]['payload']['decision'] == event['decision']['ref'] and
             proof['ref'] in rows[0]['payload']['inputs'] and
             rows[0]['payload']['fact']['fencing'] == self._anchor['ref'], 'committed-activation-fence')
        self._activation = copy.deepcopy(rows[0])
        self._parent_fence()
        self._seal()
        need(type(history) in (list, tuple) and len(history) <= j.MAX_EVENTS, 'outer-history-limit')
        for event in history:
            before = len(self._outer_history); self.apply(event)
            need(len(self._outer_history) == before + 1, 'duplicate-outer-history')

    def _control(self):
        return dict(inputs=self._lease_inputs, anchor=self._anchor, activation=self._activation,
                    history=self._outer_history, claims=self._outer_claims,
                    mappings=self._fence_mappings, bytes=self._outer_bytes)

    def _parts(self):
        return j.Model._parts(self) + [self._resource._view(), self._resource_bootstrap, self._control()]

    def _seal(self):
        self._context._integrity(); self._parent._integrity(); self._resource._integrity()
        parts = self._parts(); need(len(parts) == 38, 'resource-state-segments'); j.bound(parts)
        self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == CORE | EXTRA, 'resource-state-shape')
        need(type(self._context) is j.x.Model and type(self._parent) is j.a.Model and
             type(self._workspace) is j.z.WorkspaceModel and type(self._resource) is r.Model, 'resource-native-types')
        need(set(self._parent.__dict__) == {'_source', '_authority', '_bootstrap', '_reserved', '_history', '_claims', '_bytes', '_sealed'} and
             type(self._parent._source) is j.a.r.Model and type(self._parent._authority) is j.a.n.Model, 'parent-state-shape')
        need(set(self._bootstrap) == {'context', 'parent', 'workspace'} and
             set(self._workspace.__dict__) == {'schemas', '_records', '_heads', '_workspace_ids', '_bindings', '_replays'}, 'joint-state-shape')
        self._context._integrity(); self._parent._integrity(); self._resource._integrity()
        need(type(self._sealed) is list and len(self._sealed) == 38, 'resource-state-seal')
        j.bound(self._parts()); j.bound(self._sealed)
        need(j.a.s.same(self._parts(), self._sealed), 'resource-state-integrity')
        need(j.a.s.same(self._inputs, j.contract_inputs()) and
             j.a.s.same(self._lease_inputs, contract_inputs()), 'resource-input-drift')

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(dict(joint=j.Model.snapshot(self), resource=self._resource._view(),
                                  resource_bootstrap=self._resource_bootstrap, outer=self._control()))

    def history(self):
        self._integrity(); return copy.deepcopy(self._outer_history)

    def _parent_fence(self):
        cfg = self._bootstrap['parent']['source']['config']
        state = self._parent.execution(); fact = state['runs'][cfg['parent']]
        need(self._activation is not None and fact['fencing'] == self._anchor['ref'] and
             fact['ownership'] == self._activation['payload']['fact']['ownership'] and
             fact['ownership'] is not None, 'anchored-parent-fence')
        return cfg, state, fact

    def _current_witness(self, transition):
        q = self._transition_request(transition)
        cfg, state, fact = self._parent_fence()
        need(q['operation'] == 'run.continue-wait' and q['run'] == cfg['parent'] and
             q['workorder'] == cfg['workorder'], 'resource-continuation-target')
        proof = self._anchor['payload']['proof']
        checked = self._resource.check_use(proof)
        return dict(version=VERSION, phase='continuation', inputs=self._lease_inputs,
                    request=e.digest(q), parent=state['current']['run:' + cfg['parent']],
                    ownership=fact['ownership'], anchor=self._anchor['ref'], activation=self._activation['ref'],
                    proof=proof, source_basis=source_basis(self._resource), consumption=p.journal_digest(checked))

    def prepare(self, transition, consume, read):
        self._integrity(); p.bounded(dict(transition=transition, consume=consume, read=read))
        staged = clone(self)
        fence = staged._current_witness(transition)
        binding, _ = staged._prepare(copy.deepcopy(transition), copy.deepcopy(consume), copy.deepcopy(read))
        return copy.deepcopy(dict(binding=binding, fencing=fence))

    def _outer_key(self, event):
        need(type(event) is dict and event.get('kind') in ('resource', 'source', 'continue'), 'resource-event')
        kind = event['kind']
        need(set(event) == ({'kind', 'envelope'} if kind == 'resource' else
                            {'kind', 'event'} if kind == 'source' else {'kind', 'event', 'fencing'}), 'resource-event-shape')
        if kind == 'resource':
            self._resource.schemas.check(event['envelope'], 'envelope')
            key = event['envelope']['request']['idempotency']
        else:
            need(type(event['event']) is dict and event['event'].get('kind') in
                 (('context', 'parent', 'workspace') if kind == 'source' else ('continue',)), 'resource-core-event')
            key = j.Model._key(self, event['event'])
        need(type(key) is str and 0 < len(key) <= 256, 'resource-event-identity')
        return c.digest(['ct97.' + kind, key])

    def _accept_outer(self, event):
        size = p.bounded(event); key = self._outer_key(event)
        if key in self._outer_claims:
            need(j.a.s.same(self._outer_history[self._outer_claims[key]], event), 'outer-idempotency-conflict')
            return dict(historical_replay=True, native=None, mapping=None, grants=copy.deepcopy(NO_GRANTS))
        need(len(self._outer_history) < j.MAX_EVENTS and self._outer_bytes + size <= j.MAX_TOTAL, 'outer-journal-limit')
        mapping = None
        if event['kind'] == 'resource':
            need(sum(x['kind'] == 'resource' for x in self._outer_history) < 8, 'resource-command-limit')
            before = len(self._resource._history)
            native = self._resource.apply(event['envelope'])
            need(len(self._resource._history) == before + 1, 'fresh-resource-command')
        else:
            if event['kind'] == 'continue':
                witness = self._current_witness(event['event']['transition'])
                need(j.a.s.same(witness, event['fencing']), 'resource-current-witness')
                envelope = event['event']['transition']['transition']['execution']
                proof = fencing_proof(envelope['request'], witness)
                need([x for x in envelope['proofs'] if x['role'] == 'fencing'] == [proof], 'resource-current-proof')
            native = j.Model._accept(self, event['event'])
            need(not native['historical_replay'], 'fresh-joint-event')
            if event['kind'] == 'continue' and native['mapping'] is not None:
                core = native['mapping']; state = self._parent.execution()
                row = next(x for x in state['history'] if x['ref'] == core['successor'])
                need(row['payload']['predecessor'] == witness['parent'] and
                     proof['ref'] in row['payload']['inputs'] and core['proof'] in row['payload']['inputs'] and
                     row['payload']['fact']['fencing'] == self._anchor['ref'], 'committed-resource-fence')
                mapping = dict(joint=core, fencing=witness, proof=proof['ref'], successor=core['successor'])
                self._fence_mappings[key] = copy.deepcopy(mapping)
        self._outer_claims[key] = len(self._outer_history)
        self._outer_history.append(copy.deepcopy(event)); self._outer_bytes += size
        self._seal()
        return copy.deepcopy(dict(historical_replay=False, native=native, mapping=mapping, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity(); p.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'resource-fault-point')
        staged = clone(self); result = staged._accept_outer(copy.deepcopy(event))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, cut, inputs):
    p.bounded(cut); p.bounded(inputs)
    need(type(bootstrap) is dict and set(bootstrap) == {'context', 'parent', 'workspace', 'resource', 'inputs', 'history'}, 'resource-resolve-bootstrap')
    need(j.a.s.same(inputs, contract_inputs()) and j.a.s.same(inputs, bootstrap['inputs']), 'resource-resolve-inputs')
    model = Model(**bootstrap)
    matches = [x for x in model._fence_mappings.values() if j.a.s.same(x['joint']['witness']['context']['result_cut'], cut)]
    need(len(matches) == 1, 'unresolved-resource-fence')
    return copy.deepcopy(dict(version=VERSION, historical_provenance=True, mapping=matches[0],
        unknown_source_dimensions=j.UNKNOWN.copy(), unknown_lease_collection=True,
        unknown_execution_attempt_assignment=True, worker_execution_owner_equivalence=False,
        original_cut_namespace_compatible=False, source_bundle=None, projection=None, grants=NO_GRANTS))


def check_source():
    launcher.verify_sources(); j.check_source(); r.check_source()
    return dict(protected_resource_fencing_only=True, physical_assignment=False,
                complete_lease_collection=False, contract_issued=False, platform_gate=False)
