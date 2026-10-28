#!/usr/bin/env python3
"""BP01 active successor from real scoped allocation and current native sources."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT120 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

a = launcher.allocation()
p, s, c = a.p, a.s, a.c
e = p.e
common, need, Rejection, ERRORS = c.common, c.need, c.Rejection, p.ERRORS
ROOT = Path(__file__).resolve().parent
VERSION = 'ct120.workspace-active.v1'
OWNER = p.OWNER
GRANTS = dict(a.GRANTS, writer_assigned=True, active_assignment=True)
EXTRA = {'_allocation_history', '_current_sources', '_activation_inputs'}
TAIL_OPERATIONS = {'run.record-progress', 'run.await', 'run.continue-wait', 'run.request-suspend',
                   'run.confirm-suspend', 'run.resume', 'run.activate', 'run.request-stop',
                   'run.record-drain', 'run.close', 'wo.begin-termination', 'wo.request-cancel',
                   'wo.record-convergence', 'wo.close'}


def check_source():
    launcher.blueprint_check()
    a.check_source()


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_active.py', 'schemas/active.schema.json')}
    return dict(revision='ct120-unissued-workspace-active-v1', digest=c.digest(hashes),
                blueprint=p.launcher.scope_launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key):
    return c.digest([VERSION, 'authorization', key])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT/'schemas/active.schema.json')
        need(data['$id'] == 'urn:veronica:ct120:unissued:workspace-active'
             and data['$schema'] == common.DIALECT, 'active-schema-identity')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve)
        for schema in (common.read_json(s.ROOT/'schemas/workspace_scope.schema.json'),
                       common.read_json(p.ROOT/'schemas/pending.schema.json'),
                       common.read_json(c.ROOT/'schemas/context.schema.json'), data):
            registry = registry.with_resource(schema['$id'], c.Resource.from_contents(schema))
        self.validator = c.Draft202012Validator(data, registry=registry)

    def check(self, value, definition=None):
        common.canonical_json(value)
        validator = self.validator if definition is None else self.validator.evolve(
            schema={'$ref': self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value), None) is None, 'active-schema')


def source_bytes(sources, pending, allocation_history, current):
    need(type(allocation_history) in (list, tuple) and len(allocation_history) == 3,
         'active-allocation-history')
    need(type(current) is dict and set(current) == {'execution', 'workspace', 'read'}, 'active-current-shape')
    need(type(current['execution']) is list and len(current['execution']) <= 4
         and type(current['workspace']) is list and len(current['workspace']) <= 1, 'active-current-limit')
    raw = p.source_bytes(sources)
    prefix = [common.canonical_json(event) for event in allocation_history[:2]]
    need(prefix == [raw['claim'], raw['plan']], 'active-allocation-prefix')
    raw.update(pending=common.canonical_json(pending), allocation=common.canonical_json(allocation_history[2]),
               read=common.canonical_json(current['read']),
               execution=[common.canonical_json(event) for event in current['execution']],
               workspace=[common.canonical_json(event) for event in current['workspace']])
    return raw


def _workspace_view(owner, envelope):
    view = owner.snapshot()
    rows = [row for row in envelope['database']['records'] if row['ref']['kind'] == 'workspace']
    heads = [ref for ref in envelope['database']['current'] if ref['kind'] == 'workspace']
    need(sorted(rows, key=common.canonical_json) == sorted(view['records'], key=common.canonical_json)
         and sorted(heads, key=common.canonical_json) == sorted(view['heads'].values(), key=common.canonical_json),
         'active-workspace-source-view')
    return view


def current_sources(sources, current, bounds, key, workspace_cut):
    workspace, _ = s._producer(sources['workspace']['producer'], s.Schemas())
    for event in current['workspace']:
        workspace.schemas.check(event)
        q = event['request']
        need(q['operation'] == 'merge' and q['target_id'] == key['workspace']
             and q['target_lineage'] == key['lineage'] and q['actor'] == bounds['actor']
             and q['purpose'] == bounds['purpose'], 'active-workspace-tail')
        _workspace_view(workspace, event)
        result = workspace.apply(event)
        need(result['applied'] and result['disposition'] == 'merged', 'active-workspace-tail-not-applied')
    read = current['read']
    workspace.schemas.check(read)
    view = _workspace_view(workspace, read)
    head = view['heads'][key['workspace']]
    q = read['request']
    need(q['operation'] == 'read' and q['source'] == q['expected'] == head
         and q['target_id'] == key['workspace'] and q['target_lineage'] == key['lineage']
         and q['actor'] == bounds['actor'] and q['purpose'] == bounds['purpose'], 'active-read-bounds')
    checked = workspace.apply(read)
    need(not checked['applied'] and checked['disposition'] == 'read' and checked['head'] == head,
         'active-native-read')
    need(head == bounds['workspace'], 'active-workspace-head-changed')

    machine = e.Machine()
    for event in sources['execution'] + current['execution']:
        need(type(event) is dict and type(event.get('request')) is dict, 'active-execution-event')
        q = event['request']
        need(q.get('operation') in TAIL_OPERATIONS | {'wo.create'}, 'active-execution-profile')
        before = machine.current()
        result = machine.apply(event)
        need(result['path'] == 'A' and result['disposition'] == 'applied'
             and machine.current() != before, 'active-execution-not-newly-applied')
        need(q['actor'] == c.digest(bounds['actor']) and q['lineage'] ==
             [key['lineage'][name] for name in p.LINEAGE_FIELDS]
             and q['workorder'] == bounds['workorder']['id'] and q['run'] == bounds['run']['id'],
             'active-execution-bounds')
    snapshot = machine.snapshot()
    wo = snapshot['workorder']
    need(wo is not None and set(snapshot['runs']) == {wo['root']}, 'active-execution-root')
    run = snapshot['runs'][wo['root']]
    try:
        e.Machine._can_work(snapshot, run)
    except e.NotApplied:
        need(False, 'active-run-cannot-work')
    need(run['phase'] == 'running' and run['wait'] is None and run['outcome'] is None
         and run['parent'] is None and not run['children'] and run['ownership'] == bounds['ownership'],
         'active-run-eligibility-ownership')
    need(wo['criteria']['purpose'] == run['criteria']['purpose'] == bounds['purpose']
         and wo['cuts'] == run['cuts'] == [workspace_cut], 'active-execution-context')
    execution = dict(workorder=snapshot['current']['workorder:'+wo['id']],
                     run=snapshot['current']['run:'+run['id']], ownership=run['ownership'])
    return execution, c.digest(checked), head


class Model(p.Model):
    """One inherited Context assignment owner; allocation remains a source."""
    def __init__(self, sources, allocation_history, current, inputs, history):
        need(type(history) in (list, tuple) and 1 <= len(history) <= 2, 'active-history-limit')
        for event in history:
            common.canonical_json(event)
        source_bytes(sources, history[0], allocation_history, current)  # Up to15 raw bounded segments.
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'active-contract-inputs')
        self.activation_schemas = Schemas()
        self._allocation_history = copy.deepcopy(list(allocation_history))
        self._current_sources = copy.deepcopy(current)
        self._activation_inputs = copy.deepcopy(inputs)
        super().__init__(sources, p.contract_inputs(), history[:1])
        for event in history[1:]:
            before = len(self._history)
            self.activate(event)
            need(len(self._history) == before+1, 'active-duplicate-history')

    def _view(self):
        return {name: value for name, value in self.__dict__.items()
                if name not in ('schemas', 'activation_schemas', '_sealed')}

    def _bytes(self, view):
        need(EXTRA <= set(view) and type(view['_allocation_history']) is list, 'active-owned-fields')
        history = view['_history']
        need(type(history) is list and len(history) <= 2, 'active-owned-history')
        legacy = {name: value for name, value in view.items() if name not in EXTRA}
        legacy['_history'] = history[:1]
        result = p.Model._bytes(self, legacy)
        result['_history'] = [common.canonical_json(event) for event in history]
        # During original pending construction history is initially empty. The
        # pending raw event is validated once the inherited producer commits it.
        if history:
            result['_current_sources'] = source_bytes(view['_sources'], history[0],
                                                       view['_allocation_history'], view['_current_sources'])
        else:
            result['_current_sources'] = dict(read=common.canonical_json(view['_current_sources']['read']),
                execution=[common.canonical_json(event) for event in view['_current_sources']['execution']],
                workspace=[common.canonical_json(event) for event in view['_current_sources']['workspace']])
        result['_allocation_history'] = [common.canonical_json(event) for event in view['_allocation_history']]
        result['_activation_inputs'] = common.canonical_json(view['_activation_inputs'])
        return result

    def activation_basis(self):
        self._integrity()
        raw = source_bytes(self._sources, self._history[0], self._allocation_history, self._current_sources)
        return {name: (['sha256:'+hashlib.sha256(item).hexdigest() for item in value]
                       if type(value) is list else 'sha256:'+hashlib.sha256(value).hexdigest())
                for name, value in raw.items()}

    def resolve(self, ref):
        self._integrity()
        self.schemas.native.check(ref, 'ref')
        for claim in self._claims.values():
            row = claim['result']['record']
            if row['ref'] == ref:
                return copy.deepcopy(row['payload'])
        need(False, 'active-unowned-reference')

    def _allocation(self):
        prefix = self._history[:1]
        pending = self._claims[prefix[0]['request']['idempotency']]['result']['record']
        owner = a.Model(self._sources, prefix, a.contract_inputs(), self._allocation_history)
        decision = owner.resolve(owner.lifecycle_current())
        lease, binding = owner.lease(), owner.holder_binding()
        bounds, pending_ref = pending['payload']['bounds'], pending['ref']
        need(owner.key() == self._key and owner.current() == bounds['scope']
             and decision['state'] == 'allocated' and decision['pending'] == pending_ref
             and decision['previous'] == bounds['bp04_predecessor'] and lease is not None and binding is not None,
             'active-allocation-source')
        lp, bp = lease['payload'], binding['payload']
        need(decision['lease'] == lease['ref'] and decision['holder_binding'] == lp['holder_binding'] == binding['ref']
             and lp['pending'] == bp['pending'] == pending_ref and lp['state'] == 'positive'
             and lp['bounds'] == bp['bounds'] == bounds and lp['merge'] == pending['payload']['merge']
             and lp['generation'] == bp['lease_generation'] and lp['fencing_token'] == bp['fencing_token'],
             'active-lease-binding-bounds')
        return pending, owner.lifecycle_current(), lease['ref'], binding['ref']

    def activate(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'active-fault')
        self.activation_schemas.check(event)
        q, authorization = event['request'], event['authorization']
        pending, allocation, lease, binding = self._allocation()
        previous = pending['ref']
        payload = pending['payload']
        execution, native_read, head = current_sources(self._sources, self._current_sources,
                                                       payload['bounds'], self._key, payload['workspace_cut'])
        need(q['expected'] == previous and q['allocation'] == allocation and q['lease'] == lease
             and q['holder_binding'] == binding and q['workspace'] == head
             and q['current_workorder'] == execution['workorder'] and q['current_run'] == execution['run']
             and q['ownership'] == execution['ownership'], 'active-command-bounds')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        digest = command_digest(q)
        ref, auth = authorization['ref'], authorization['payload']
        self.schemas.native.check(ref, 'ref')
        need(ref['kind'] == 'workspace-active-authorization' and ref['id'] == authorization_id(self._key)
             and int(ref['revision']) >= 1 and c.record(ref['kind'], ref['id'], auth, ref['revision']) == authorization,
             'active-authorization-record')
        basis = self.activation_basis()
        need(auth == dict(issuer='BP03-Authorization', key=self._key, command=digest,
                          source_basis=basis, current=True, allowed=True), 'active-authorization-denied')
        old = self._claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == digest, 'active-idempotency-conflict')
            return copy.deepcopy(dict(old['result'], historical=True))
        need(self._current is not None and self._current['ref'] == previous
             and self._current['payload']['state'] == 'pending', 'active-not-pending-current')
        active = dict(version=VERSION, inputs=self._activation_inputs, pending_inputs=payload['inputs'], issuer=OWNER,
                      key=self._key, state='active', generation=2, previous=previous,
                      allocation=allocation, lease=lease, holder_binding=binding,
                      activation_basis=basis, current_execution=execution, native_read_digest=native_read,
                      command=digest, authorization=ref, publication=q['idempotency'])
        active.update({name: payload[name] for name in ('bounds', 'merge', 'fork_source', 'workspace_cut',
                                                      'source_basis', 'native_execution', 'native_merge')})
        row = c.record('workspace-writer-assignment', previous['id'], active, revision='2')
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', self._key, q['idempotency']]),
                               dict(issuer=OWNER, source=row['ref'], command=digest, state='not-sent'))
        result = dict(record=row, publication=publication, current=row['ref'], key=self._key, historical=False,
                      workspace_applied=False, bp04_obligation_retained=True, grants=GRANTS)
        self.activation_schemas.check(result, 'result')
        staged = copy.deepcopy(self._view())
        staged.update(_current=row, _publication=publication)
        staged['_claims'][q['idempotency']] = dict(digest=digest, result=result)
        staged['_history'].append(copy.deepcopy(event))
        self._bytes(staged)
        if fault == 'before-commit':
            raise p.SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise p.SimulatedCrash(True)
        return copy.deepcopy(result)
