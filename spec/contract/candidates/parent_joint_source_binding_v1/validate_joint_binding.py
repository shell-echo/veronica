#!/usr/bin/env python3
"""Finite Context and Workspace consumption -> one original parent continuation."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT96 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.native('parent_context_binding_v1', 'validate_context_binding.py')
w = launcher.native('parent_workspace_binding_v1', 'validate_workspace_binding.py')
x, a = v.x, v.a
z = w.c
p, c, e, need = x.p, x.c, a.e, x.need
ERRORS = tuple(dict.fromkeys((*x.ERRORS, *a.Rejection, *w.ERRORS)))
SimulatedCrash = x.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct96.parent-joint-source.v1'
MAX_STATE, MAX_EVENTS, MAX_TOTAL = 16 * 1024 * 1024, 64, 16 * 1024 * 1024
NO_GRANTS = dict(a.NO_GRANTS, fixture_context_consumable=False,
                 fixture_observation_current=False, fixture_full_run_observation_current=False)
UNKNOWN = ['effects', 'leases', 'provider', 'provider_checkpoint', 'plan', 'step']


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_joint_binding.py')}
    return dict(revision='ct96-unissued-parent-joint-source-v1', digest=c.digest(files),
                context=v.contract_inputs(), workspace=w.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


def source_proof(request, witness):
    p.bounded(witness)
    need(type(witness) is dict and witness.get('qualified') is True, 'qualified-joint-sources-required')
    body = dict(role='source_cuts', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    return dict(ref=e.ref('predicate', 'ct96:' + p.journal_digest([VERSION, witness, body]), '1', body), **body)


def parent_parts(view):
    return [view['source'], view['authority'],
            {k: v for k, v in view.items() if k not in ('source', 'authority')}]


def bootstrap_parts(context, parent):
    need(type(context) is dict and set(context) == {'source', 'assembly', 'history'}, 'context-bootstrap')
    source = context['source']
    need(type(source) is dict and set(source) == {'producer', 'consumer', 'inputs', 'history'}, 'context-source')
    need(type(source['consumer']) is dict and set(source['consumer']) == {'governance', 'safety'}, 'context-consumer')
    need(type(parent) is dict and set(parent) == {'source', 'authority_source', 'inputs', 'history'}, 'parent-bootstrap')
    return [source['producer'], source['consumer']['governance'], source['consumer']['safety'],
            dict(inputs=source['inputs'], initial=source['history'], assembly=context['assembly'], history=context['history']),
            parent['source'], parent['authority_source'], dict(inputs=parent['inputs'], history=parent['history'])]


def bound(parts, owned=True):
    need(sum(p.bounded(part, MAX_STATE, owned=owned) for part in parts) <= MAX_STATE, 'binding-state-limit')


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy({k: v for k, v in model.__dict__.items() if k not in ('_context', '_parent', '_workspace')})
    staged._context = copy.deepcopy(model._context)
    staged._parent = a.clone(model._parent)
    staged._workspace = copy.deepcopy(model._workspace, {id(model._workspace.schemas): model._workspace.schemas})
    return staged


class Model:
    def __init__(self, context, parent, workspace, inputs, history=()):
        parts = bootstrap_parts(context, parent)
        bound(parts + [workspace, inputs], owned=False)
        need(a.s.same(inputs, contract_inputs()), 'binding-contract-inputs')
        self._context = x.Model(**copy.deepcopy(context))
        need(self._context._issued is not None, 'issued-context-required')
        self._parent = a.Model(**copy.deepcopy(parent))
        need(not any(event['kind'] == 'continue' for event in self._parent.history()), 'new-parent-continuation-only')
        self._workspace = z.WorkspaceModel(copy.deepcopy(workspace))
        self._fork = None
        self._bootstrap = copy.deepcopy(dict(context=context, parent=parent, workspace=workspace))
        self._inputs = copy.deepcopy(inputs)
        self._history, self._claims, self._mappings = [], {}, {}
        self._bytes = sum(p.bounded(part, MAX_STATE) for part in parts) + p.bounded(workspace) + p.bounded(inputs)
        self._profile()
        self._seal()
        need(type(history) in (list, tuple) and len(history) <= MAX_EVENTS, 'history-limit')
        for event in history:
            before = len(self._history); self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')

    def _wrapper(self):
        return dict(inputs=self._inputs, history=self._history, claims=self._claims,
                    mappings=self._mappings, bytes=self._bytes)

    def _parts(self):
        return (self._context._parts() + self._context._sealed + parent_parts(self._parent._view()) +
                parent_parts(self._parent._sealed) +
                bootstrap_parts(self._bootstrap['context'], self._bootstrap['parent']) + [self._wrapper(),
                w.workspace_state(self._workspace), self._bootstrap['workspace'], self._fork])

    def _seal(self):
        self._context._integrity(); self._parent._integrity()
        parts = self._parts(); need(len(parts) == 35, 'state-segments'); bound(parts)
        self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == {'_context', '_parent', '_workspace', '_fork', '_bootstrap', '_inputs', '_history', '_claims', '_mappings', '_bytes', '_sealed'}, 'state-shape')
        need(type(self._context) is x.Model and type(self._parent) is a.Model and
             set(self._parent.__dict__) == {'_source', '_authority', '_bootstrap', '_reserved', '_history', '_claims', '_bytes', '_sealed'}, 'native-state-shape')
        need(type(self._parent._source) is a.r.Model and type(self._parent._authority) is a.n.Model and
             type(self._bootstrap) is dict and set(self._bootstrap) == {'context', 'parent', 'workspace'} and
             type(self._workspace) is z.WorkspaceModel and
             set(self._workspace.__dict__) == {'schemas', '_records', '_heads', '_workspace_ids', '_bindings', '_replays'}, 'native-state-shape')
        self._context._integrity(); self._parent._integrity()
        need(type(self._sealed) is list and len(self._sealed) == 35, 'state-seal')
        bound(self._parts()); bound(self._sealed)
        need(a.s.same(self._parts(), self._sealed), 'state-integrity')
        need(a.s.same(self._inputs, contract_inputs()), 'contract-input-drift')

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(dict(context=self._context.snapshot(), parent=self._parent.snapshot(),
                                  workspace=w.workspace_state(self._workspace), fork=self._fork,
                                  bootstrap=self._bootstrap, **self._wrapper()))

    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def execution(self): self._integrity(); return self._parent.execution()

    def _profile(self):
        ctx = self._context; cfg = self._bootstrap['parent']['source']['config']
        state = self._parent.execution(); parent = state['runs'][cfg['parent']]
        issued = ctx._issued; need(issued is not None, 'issued-context-required')
        row = issued['context']; body = row['payload']; raw = ctx._source._inputs
        need(raw == dict(scope=cfg['scope'], actor=cfg['actor']), 'principal-actor-profile')
        need(body['lineage'] == dict(zip(('business', 'client', 'tenant', 'principal'), parent['lineage'])) and
             body['lineage'] == x.k.g.lineage(cfg['scope']), 'principal-lineage-profile')
        need(body['actor'] == x.k.g.project_ref('actor', cfg['actor']) and
             body['purpose'] == self._bootstrap['parent']['source']['source_config']['purpose'], 'actor-purpose-profile')
        need(body['attempt'] == ctx._assembly['attempt'] and issued['current'] == row['ref'], 'context-current-profile')
        return cfg, state, issued

    def _basis(self):
        ctx = self._context; source = ctx._source
        raw = dict(producer=source._producer, governance=source._consumer['governance'], safety=source._consumer['safety'],
                   inputs=source._inputs, initial_history=ctx._initial, assembly=ctx._assembly,
                   history=ctx.history(), contract=ctx._contract)
        cuts = {name: p.journal_digest(value) for name, value in raw.items()}
        return dict(components=cuts, root=c.digest(['ct95.context-basis.v1', cuts]))

    def _context_prepare(self, transition, consume):
        q = self._transition_request(transition)
        envelope = transition['transition']['execution']
        self._parent._authority._machine.schemas.check(envelope)
        cfg, state, issued = self._profile()
        original = self._parent.prepare()
        need(q['operation'] == 'run.continue-wait' and q['run'] == cfg['parent'] and
             q['workorder'] == cfg['workorder'] and q['peer'] is None, 'parent-operation-profile')
        need(transition['witness'] == original['witness'] and q['data']['cuts'] == [original['cut']] and
             q['data']['child_result'] == original['witness']['child'], 'original-parent-result-cut')
        need(type(consume) is dict and set(consume) == {'kind', 'event'} and consume['kind'] == 'consume', 'fresh-context-consume')
        result = self._context.apply(consume)
        need(not result['historical_replay'], 'fresh-context-consume')
        qualified = result['fixture_context_consumable'] is True
        if qualified: need(result['context'] == issued['context']['ref'], 'same-issued-context')
        binding = dict(version=v.VERSION, inputs=v.contract_inputs(), request=e.digest(q), parent=state['current']['run:' + cfg['parent']],
                       result_cut=original['cut'], result_witness=p.journal_digest(original['witness']),
                       context=issued['context']['ref'], context_issuance=issued['issuance']['ref'],
                       history=issued['issuance']['payload']['history'], history_issuance=issued['issuance']['payload']['history_issuance'],
                       attempt=issued['context']['payload']['attempt'], lineage=issued['context']['payload']['lineage'],
                       actor=issued['context']['payload']['actor'], purpose=issued['context']['payload']['purpose'],
                       source_basis=self._basis(), consume=p.journal_digest(consume),
                       consumption=p.journal_digest(result), context_consumable=qualified)
        c.common.canonical_json(binding)
        return binding, result

    def _workspace_request(self, envelope, operation):
        return w.Model._workspace_request(self, envelope, operation)

    def _prepare(self, transition, consume, read):
        need(self._fork is not None, 'joint-produced-workspace-required')
        context, result = self._context_prepare(transition, consume)
        workspace = w.Model._prepare(self, transition, read) if context['context_consumable'] else None
        if workspace is not None:
            need(workspace['parent'] == context['parent'] and workspace['request'] == context['request'] and
                 workspace['result_cut'] == context['result_cut'] and
                 workspace['result_witness'] == context['result_witness'], 'joint-same-parent-request')
        binding = dict(version=VERSION, inputs=self._inputs, context=context, workspace=workspace,
                       qualified=context['context_consumable'] and workspace is not None)
        p.bounded(binding)
        return binding, result

    def prepare(self, transition, consume, read):
        self._integrity(); p.bounded(dict(transition=transition, consume=consume, read=read))
        return copy.deepcopy(clone(self)._prepare(copy.deepcopy(transition), copy.deepcopy(consume), copy.deepcopy(read))[0])

    def _transition_request(self, transition):
        need(type(transition) is dict and set(transition) == {'kind', 'transition', 'witness'} and
             transition['kind'] == 'continue', 'parent-continuation')
        inner = transition['transition']
        need(type(inner) is dict and set(inner) == {'kind', 'execution', 'database', 'decision', 'command', 'now'} and
             inner['kind'] == 'transition', 'parent-transition-shape')
        need(type(inner['execution']) is dict and type(inner['execution'].get('request')) is dict,
             'parent-request-shape')
        return inner['execution']['request']

    def _key(self, event):
        need(type(event) is dict and event.get('kind') in ('context', 'parent', 'workspace', 'continue'), 'binding-event')
        kind = event['kind']
        need(set(event) == ({'kind', 'transition', 'consume', 'read', 'binding'} if kind == 'continue' else {'kind', 'envelope'}), 'binding-event-shape')
        if kind == 'workspace':
            native = event['envelope']
            need(type(native) is dict and type(native.get('request')) is dict, 'workspace-event-shape')
            key = native['request'].get('idempotency')
        elif kind == 'context':
            native = event['envelope']
            need(type(native) is dict and native.get('kind') == 'source', 'context-owner-observation-only')
            key = self._context._key(native)
        elif kind == 'parent':
            native = event['envelope']
            need(type(native) is dict and set(native) == {'kind', 'envelope'} and
                 native['kind'] in ('source', 'authority') and type(native['envelope']) is dict, 'parent-owner-only')
            envelope = native['envelope']
            if native['kind'] == 'authority':
                need(type(envelope.get('event')) is dict, 'parent-authority-shape')
                envelope = envelope['event']
            need(type(envelope.get('request')) is dict, 'parent-request-shape')
            key = envelope['request'].get('idempotency')
        else:
            key = self._transition_request(event['transition']).get('idempotency')
        need(type(key) is str and 0 < len(key) <= 256, 'binding-event-identity')
        return c.digest(['ct96.' + kind, key])

    def _accept(self, event):
        size = p.bounded(event); key = self._key(event)
        if key in self._claims:
            need(a.s.same(self._history[self._claims[key]], event), 'idempotency-conflict')
            return dict(historical_replay=True, native=None, context_result=None, mapping=None, grants=copy.deepcopy(NO_GRANTS))
        need(len(self._history) < MAX_EVENTS and self._bytes + size <= MAX_TOTAL, 'journal-limit')
        context_result, native, mapping = None, None, None
        if event['kind'] == 'workspace':
            need(self._fork is None, 'joint-single-fork')
            self._workspace_request(event['envelope'], 'fork')
            native = self._workspace.apply(event['envelope'])
            need(native['applied'] and native['disposition'] == 'forked', 'joint-native-fork')
            self._fork = copy.deepcopy(dict(envelope=event['envelope'], result=native))
        elif event['kind'] == 'context': native = self._context.apply(event['envelope'])
        elif event['kind'] == 'parent': native = self._parent.apply(event['envelope'])
        else:
            binding, context_result = self._prepare(event['transition'], event['consume'], event['read'])
            need(a.s.same(binding, event['binding']), 'joint-binding-witness')
            if binding['qualified']:
                envelope = event['transition']['transition']['execution']; q = envelope['request']
                proof = source_proof(q, binding)
                need([v for v in envelope['proofs'] if v['role'] == 'source_cuts'] == [proof], 'joint-source-proof')
                native = self._parent.apply(event['transition'])
                applied = native['native']
                if not native['historical_replay'] and applied.get('path') == 'A' and applied.get('fixture_execution_applied'):
                    need(len(applied['successors']) == 1, 'single-parent-successor')
                    successor = applied['successors'][0]
                    row = [r for r in self._parent.execution()['history'] if r['ref'] == successor]
                    need(len(row) == 1 and row[0]['payload']['predecessor'] == binding['context']['parent'] and
                         row[0]['payload']['decision'] == envelope['decision']['ref'] and
                         proof['ref'] in row[0]['payload']['inputs'] and
                         row[0]['payload']['fact']['cuts'] == [binding['context']['result_cut']], 'committed-joint-binding')
                    mapping = dict(witness=binding, successor=successor, decision=envelope['decision']['ref'], proof=proof['ref'])
                    self._mappings[key] = copy.deepcopy(mapping)
        if native is not None: need(not native.get('historical_replay'), 'fresh-native-event')
        self._claims[key] = len(self._history); self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal()
        return copy.deepcopy(dict(historical_replay=False, native=native, context_result=context_result,
                                  mapping=mapping, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity(); p.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-point')
        staged = clone(self); result = staged._accept(copy.deepcopy(event))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, cut, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'context', 'parent', 'workspace', 'inputs', 'history'}, 'resolve-bootstrap')
    p.bounded(cut); p.bounded(inputs)
    need(a.s.same(inputs, contract_inputs()) and a.s.same(inputs, bootstrap['inputs']), 'resolve-contract-inputs')
    model = Model(**bootstrap)
    matches = [v for v in model._mappings.values() if a.s.same(v['witness']['context']['result_cut'], cut)]
    need(len(matches) == 1, 'unresolved-joint-binding')
    result = dict(version=VERSION, historical_provenance=True, mapping=matches[0],
                  unknown_source_dimensions=UNKNOWN.copy(), unknown_execution_attempt_assignment=True,
                  original_cut_namespace_compatible=False, source_bundle=None, projection=None,
                  grants=copy.deepcopy(NO_GRANTS))
    c.common.canonical_json(result)
    return copy.deepcopy(result)


def check_source():
    launcher.verify_sources(); x.check_source(); a.launcher.verify_sources(); a.r.check_source(); a.n.check_source()
    w.check_source()
    return dict(protected_joint_source_binding_only=True, execution_attempt_assignment=False,
                original_full_run_observation=False, contract_issued=False, platform_gate=False)
