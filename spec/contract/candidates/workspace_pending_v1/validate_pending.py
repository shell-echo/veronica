#!/usr/bin/env python3
"""Initial BP01 pending assignment from actual native producers; no write grant."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT118 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

s, e = launcher.scope(), launcher.execution()
c = s.c
common, need, Rejection = c.common, c.need, c.Rejection
ERRORS = tuple(dict.fromkeys((Rejection, e.Rejection)))
ROOT = Path(__file__).resolve().parent
VERSION = 'ct118.workspace-pending.v1'
OWNER = 'BP01-Context'
NO_GRANTS = dict(s.NO_GRANTS, active_assignment=False, holder_bound=False)
LINEAGE_FIELDS = ('business', 'client', 'tenant', 'principal')


def check_source():
    launcher.blueprint_check()
    s.check_source()
    e.check_source()


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_pending.py', 'schemas/pending.schema.json')}
    return dict(revision='ct118-unissued-workspace-pending-v1', digest=c.digest(hashes),
                blueprint=launcher.scope_launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key):
    return c.digest([VERSION, 'authorization', key])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT/'schemas/pending.schema.json')
        need(data['$id'] == 'urn:veronica:ct118:unissued:workspace-pending'
             and data['$schema'] == common.DIALECT, 'pending-schema-identity')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve)
        for schema in (common.read_json(s.ROOT/'schemas/workspace_scope.schema.json'),
                       common.read_json(c.ROOT/'schemas/context.schema.json'), data):
            registry = registry.with_resource(schema['$id'], c.Resource.from_contents(schema))
        self.validator = c.Draft202012Validator(data, registry=registry)
        self.native = c.Schemas()

    def check(self, value, definition=None):
        common.canonical_json(value)
        validator = self.validator if definition is None else self.validator.evolve(
            schema={'$ref': self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value), None) is None, 'pending-schema')


def source_bytes(sources):
    need(type(sources) is dict and set(sources) == {'workspace', 'execution', 'merge'}, 'pending-source-shape')
    w = sources['workspace']
    need(type(w) is dict and set(w) == {'producer', 'history'}, 'pending-workspace-source')
    p = w['producer']
    need(type(p) is dict and set(p) == {'seed', 'fork'}, 'pending-workspace-producer')
    need(type(w['history']) is list and len(w['history']) == 2
         and type(sources['execution']) is list and len(sources['execution']) == 2,
         'pending-source-prefix')
    segments = dict(seed=p['seed'], fork=p['fork'], claim=w['history'][0], plan=w['history'][1],
                    create=sources['execution'][0], activate=sources['execution'][1], merge=sources['merge'])
    return {name: common.canonical_json(value) for name, value in segments.items()}


def source_basis(sources):
    return {name: 'sha256:'+hashlib.sha256(raw).hexdigest() for name, raw in source_bytes(sources).items()}


def joint_sources(sources):
    source_bytes(sources)  # Each raw segment is bounded before any native copy/replay.
    w = sources['workspace']
    bp04 = s.Model(w['producer'], s.contract_inputs(), w['history'])
    basis = bp04.pending_basis(bp04.current(), bp04.lifecycle_current())
    key, scope = basis['key'], basis['scope']['payload']
    workspace = bp04.workspace()
    native, row = s._producer(w['producer'], s.Schemas())
    merge = sources['merge']
    native.schemas.check(merge)
    q = merge['request']
    need(q['operation'] == 'merge' and q['outcome'] == 'merged' and q['expected'] == workspace
         and q['target_id'] == key['workspace'] and q['target_lineage'] == key['lineage']
         and q['actor'] == scope['actor'] and q['purpose'] == scope['purpose'], 'pending-merge-bounds')
    view = native.snapshot()
    rows = [r for r in merge['database']['records'] if r['ref']['kind'] == 'workspace']
    current = [ref for ref in merge['database']['current'] if ref['kind'] == 'workspace']
    need(sorted(rows, key=common.canonical_json) == sorted(view['records'], key=common.canonical_json)
         and sorted(current, key=common.canonical_json) == sorted(view['heads'].values(), key=common.canonical_json),
         'pending-merge-source-view')
    checked_merge = native.apply(merge)  # Disposable counterfactual; no source owner is mutated.
    need(checked_merge['applied'] and checked_merge['disposition'] == 'merged', 'pending-merge-not-merged')

    machine = e.Machine()
    history = sources['execution']
    for event, operation in zip(history, ('wo.create', 'run.activate')):
        need(type(event) is dict and type(event.get('request')) is dict, 'pending-execution-event')
        request = event['request']
        need(request.get('operation') == operation, 'pending-execution-prefix')
        checked_execution = machine.apply(event)
        need(checked_execution['path'] == 'A' and checked_execution['disposition'] == 'applied',
             'pending-execution-not-applied')
        need(request['actor'] == c.digest(scope['actor'])
             and request['lineage'] == [key['lineage'][name] for name in LINEAGE_FIELDS], 'pending-execution-identity')
    snapshot = machine.snapshot()
    wo = snapshot['workorder']
    need(wo is not None and wo['phase'] == 'open' and set(snapshot['runs']) == {wo['root']}, 'pending-workorder')
    run = snapshot['runs'][wo['root']]
    need(run['parent'] is None and not run['children'] and run['phase'] == 'running'
         and run['ownership'] == '1' and run['generation'] == '2', 'pending-run-ownership')
    need(all(history[i]['request']['run'] == run['id'] and history[i]['request']['workorder'] == wo['id']
             for i in (0, 1)), 'pending-run-source')
    need(wo['criteria']['purpose'] == run['criteria']['purpose'] == q['purpose']
         and wo['cuts'] == run['cuts'] == [row['payload']['cut']], 'pending-run-context')
    wo_ref, run_ref = (snapshot['current'][kind+':'+identity]
                       for kind, identity in (('workorder', wo['id']), ('run', run['id'])))
    return dict(key=key, scope=basis['scope']['ref'], bp04_predecessor=basis['expected'],
                workorder=wo_ref, run=run_ref, ownership=run['ownership'], originating_execution=run_ref,
                workspace=workspace, actor=scope['actor'], lineage=key['lineage'], purpose=scope['purpose'],
                resource=scope['resource'], merge_digest=c.digest(merge),
                fork_source=w['producer']['fork']['request']['source'], workspace_cut=row['payload']['cut'],
                native_execution=c.digest(checked_execution), native_merge=c.digest(checked_merge))


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    """One protected complete assignment journal; never a global-current proof."""
    def __init__(self, sources, inputs, history=()):
        need(type(history) in (list, tuple) and len(history) <= 1, 'pending-history-limit')
        for event in history:
            common.canonical_json(event)
        derived = joint_sources(sources)
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'pending-contract-inputs')
        self.schemas = Schemas()
        self._sources = copy.deepcopy(sources)
        self._inputs = copy.deepcopy(inputs)
        self._key = copy.deepcopy(derived['key'])
        self._current = self._publication = None
        self._claims, self._history = {}, []
        self._seal()
        for event in history:
            before = len(self._history)
            self.propose(event)
            need(len(self._history) == before+1, 'pending-duplicate-history')

    def _view(self):
        return {name: value for name, value in self.__dict__.items() if name not in ('schemas', '_sealed')}

    def _bytes(self, view):
        need(set(view) == {'_sources', '_inputs', '_key', '_current', '_publication', '_claims', '_history'},
             'pending-owned-fields')
        result = {'_sources': source_bytes(view['_sources'])}
        for name, value in view.items():
            if name != '_sources':
                result[name] = common.canonical_json(value)
        return result

    def _seal(self):
        self._bytes(self._view())
        self._sealed = copy.deepcopy(self._view())

    def _integrity(self):
        need(self._bytes(self._view()) == self._bytes(self._sealed), 'pending-owned-state-integrity')

    def key(self):
        self._integrity()
        return copy.deepcopy(self._key)

    def source_basis(self):
        self._integrity()
        return source_basis(self._sources)

    def current(self):
        self._integrity()
        return copy.deepcopy(self._current['ref'] if self._current else None)

    def resolve(self, ref):
        self._integrity()
        self.schemas.native.check(ref, 'ref')
        need(self._current is not None and ref == self._current['ref'], 'pending-unowned-reference')
        return copy.deepcopy(self._current['payload'])

    def publication(self):
        self._integrity()
        return copy.deepcopy(self._publication)

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._view())

    def propose(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'pending-fault')
        self.schemas.check(event)
        q, authorization = event['request'], event['authorization']
        derived = joint_sources(self._sources)
        need(derived['key'] == self._key, 'pending-key-drift')
        fields = ('scope', 'bp04_predecessor', 'workorder', 'run', 'ownership', 'originating_execution',
                  'workspace', 'actor', 'lineage', 'purpose', 'resource', 'merge_digest')
        need(all(q[field] == derived[field] for field in fields), 'pending-joint-binding')
        for field, kind in (('holder', 'worker'), ('holder_policy', 'holder-authentication-policy')):
            self.schemas.native.check(q[field], 'ref')
            need(q[field]['kind'] == kind, 'pending-holder-bound')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        ref, payload = authorization['ref'], authorization['payload']
        self.schemas.native.check(ref, 'ref')
        digest = command_digest(q)
        need(ref['kind'] == 'workspace-pending-authorization' and ref['id'] == authorization_id(self._key)
             and int(ref['revision']) >= 1 and c.record(ref['kind'], ref['id'], payload, ref['revision']) == authorization,
             'pending-authorization-record')
        need(payload == dict(issuer='BP03-Authorization', key=self._key, command=digest,
                             source_basis=self.source_basis(), current=True, allowed=True), 'pending-authorization')
        old = self._claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == digest, 'pending-idempotency-conflict')
            return copy.deepcopy(dict(old['result'], historical=True))
        need(self._current is None and q['expected'] is None, 'pending-already-proposed')
        payload = dict(version=VERSION, inputs=self._inputs, issuer=OWNER, key=self._key, state='pending',
                       generation=1, previous=None, bounds=copy.deepcopy(q), merge=self._sources['merge']['request'],
                       source_basis=self.source_basis(), command=digest, authorization=ref, publication=q['idempotency'])
        payload.update({name: derived[name] for name in ('fork_source', 'workspace_cut', 'native_execution', 'native_merge')})
        row = c.record('workspace-writer-assignment', c.digest([VERSION, 'assignment', self._key]), payload)
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', self._key, q['idempotency']]),
                               dict(issuer=OWNER, source=row['ref'], command=digest, state='not-sent'))
        result = dict(record=row, publication=publication, current=row['ref'], key=self._key,
                      historical=False, workspace_applied=False, grants=NO_GRANTS)
        self.schemas.check(result, 'result')
        staged = copy.deepcopy(self._view())
        staged.update(_current=row, _publication=publication,
                      _claims={q['idempotency']: dict(digest=digest, result=result)}, _history=[copy.deepcopy(event)])
        self._bytes(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)
        return copy.deepcopy(result)
