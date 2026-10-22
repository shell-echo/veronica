#!/usr/bin/env python3
"""One-use work admission on the existing native Execution authority instance."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT121 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.active()
e, c = v.e, v.c
common, need, ERRORS = c.common, c.need, v.ERRORS
SimulatedCrash = v.p.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct121.workspace-work.v1'
OWNER = 'BP01-Execution'
PREDICATES = ('operation', 'grant', 'accounting', 'handling', 'policy', 'credential', 'approval', 'sharing')
GRANTS = dict(v.GRANTS, execution_admitted=True)
FIELDS = {'_source', '_active', '_inputs', '_key', '_journal', '_state', '_dispositions',
          '_decision_bindings', '_audits'}


def check_source():
    launcher.blueprint_check()
    v.check_source()


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_work.py', 'schemas/work.schema.json')}
    return dict(revision='ct121-unissued-workspace-work-v1', digest=c.digest(hashes),
                blueprint=v.p.launcher.scope_launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key):
    return c.digest([VERSION, 'authorization', key])


def source_bytes(source):
    need(type(source) is dict and set(source) == {'sources', 'allocation_history', 'current', 'history'},
         'work-source-shape')
    history = source['history']
    need(type(history) in (list, tuple) and len(history) == 2, 'work-context-history')
    raw = v.source_bytes(source['sources'], history[0], source['allocation_history'], source['current'])
    raw['active'] = common.canonical_json(history[1])
    return raw


def journal_bytes(history):
    need(type(history) in (list, tuple) and len(history) <= 5, 'work-history-limit')
    counts = dict(native=0, admission=0)
    raw = []
    for entry in history:
        need(type(entry) is dict and set(entry) == {'type', 'event', 'result'}
             and type(entry['type']) is str and entry['type'] in counts, 'work-history-entry')
        counts[entry['type']] += 1
        raw.append(common.canonical_json(entry))
    need(counts['native'] <= 4 and counts['admission'] <= 1, 'work-history-count')
    return raw


class Schemas(v.Schemas):
    def __init__(self):
        data = common.read_json(ROOT/'schemas/work.schema.json')
        need(data['$id'] == 'urn:veronica:ct121:unissued:workspace-work'
             and data['$schema'] == common.DIALECT, 'work-schema-identity')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve)
        for path in (v.s.ROOT/'schemas/workspace_scope.schema.json',
                     v.p.ROOT/'schemas/pending.schema.json', c.ROOT/'schemas/context.schema.json',
                     v.ROOT/'schemas/active.schema.json'):
            schema = common.read_json(path)
            registry = registry.with_resource(schema['$id'], c.Resource.from_contents(schema))
        registry = registry.with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)


class Model(e.Machine):
    """Same native WorkOrder owner; work and restriction share its candidate state."""
    def __init__(self, source, inputs, history=()):
        source_bytes(source)
        journal_bytes(history)
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'work-contract-inputs')
        context = v.Model(source['sources'], source['allocation_history'], source['current'],
                          v.contract_inputs(), source['history'])
        ref = context.current()
        payload = context.resolve(ref)
        need(payload['state'] == 'active', 'work-source-not-active')
        self._active = c.record(ref['kind'], ref['id'], payload, ref['revision'])
        need(self._active['ref'] == ref, 'work-active-reference')
        self._source, self._inputs = copy.deepcopy(source), copy.deepcopy(inputs)
        self._key = dict(lineage=payload['key']['lineage'], workorder=payload['bounds']['workorder']['id'])
        self._journal = []
        self.work_schemas = Schemas()
        super().__init__()
        self._state['workspace_work'] = None
        self._seal()
        for event in source['sources']['execution'] + source['current']['execution']:
            before = e.Machine.current(self)
            result = e.Machine.apply(self, event)
            need(result['path'] == 'A' and e.Machine.current(self) != before, 'work-native-prefix')
            self._seal()
        for entry in history:
            before = len(self._journal)
            result = (self.apply if entry['type'] == 'native' else self.admit)(entry['event'])
            need(len(self._journal) == before+1 and common.canonical_json(result) ==
                 common.canonical_json(entry['result']), 'work-history-outcome')

    def _view(self):
        return {name: value for name, value in self.__dict__.items()
                if name not in ('schemas', 'work_schemas', '_sealed')}

    def _bytes(self, view):
        need(set(view) == FIELDS, 'work-owned-fields')
        result = dict(_source=source_bytes(view['_source']), _journal=journal_bytes(view['_journal']))
        for name, value in view.items():
            if name not in result:
                if name == '_decision_bindings':
                    need(type(value) is dict and all(type(key) is tuple and len(key) == 2
                         and all(type(part) is str for part in key) for key in value), 'work-decision-binding-keys')
                    value = [[*key, item] for key, item in sorted(value.items())]
                result[name] = common.canonical_json(value)
        return result

    def _seal(self):
        self._bytes(self._view())
        self._sealed = copy.deepcopy(self._view())

    def _integrity(self):
        need(self._bytes(self._view()) == self._bytes(self._sealed), 'work-owned-state-integrity')

    def _stage(self):
        staged = copy.copy(self)
        staged.__dict__.update(copy.deepcopy(self._view()))
        return staged

    def _commit(self, staged, fault):
        self._bytes(staged._view())
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged._view()))
        self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)

    def snapshot(self):
        self._integrity()
        return e.Machine.snapshot(self)

    def current(self):
        self._integrity()
        return e.Machine.current(self)

    def key(self):
        self._integrity()
        return copy.deepcopy(self._key)

    def assignment(self):
        self._integrity()
        return copy.deepcopy(self._active)

    def source_basis(self):
        self._integrity()
        return {name: (['sha256:'+hashlib.sha256(item).hexdigest() for item in value]
                       if type(value) is list else 'sha256:'+hashlib.sha256(value).hexdigest())
                for name, value in source_bytes(self._source).items()}

    def history(self):
        self._integrity()
        return copy.deepcopy(self._journal)

    def _issued(self, name):
        self._integrity()
        slot = self._state['workspace_work']
        return copy.deepcopy(slot['result'][name]) if slot else None

    def admission(self):
        return self._issued('record')

    def outstanding(self):
        return self._issued('obligation')

    def publication(self):
        return self._issued('publication')

    def resolve(self, ref):
        self._integrity()
        for row in (self.admission(), self.outstanding()):
            if row is not None and row['ref'] == ref:
                return copy.deepcopy(row['payload'])
        need(False, 'work-unowned-reference')

    def audit(self, *args):
        need(False, 'work-audit-out-of-profile')

    def observation(self, observation):
        self._integrity()
        return e.Machine.observation(self, observation)

    def _transition(self, state, request, statuses):
        if state['workspace_work'] is not None and request['operation'] in (
                'run.confirm-suspend', 'run.close', 'wo.close'):
            e.need(False, 'workspace-work-outstanding', True)
        return e.Machine._transition(self, state, request, statuses)

    def apply(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'work-fault')
        common.canonical_json(event)
        self.schemas.check(event)
        q = event['request']
        bounds = self._active['payload']['bounds']
        need(q['operation'] in v.TAIL_OPERATIONS and q['actor'] == c.digest(bounds['actor'])
             and q['lineage'] == [bounds['lineage'][name] for name in v.p.LINEAGE_FIELDS]
             and q['workorder'] == self._key['workorder'] and q['run'] == bounds['run']['id'],
             'work-native-bounds')
        slot = self._state['workspace_work']
        need(slot is None or slot['identity'] != q['idempotency'], 'work-native-identity-conflict')
        if q['idempotency'] in self._dispositions:
            return copy.deepcopy(dict(e.Machine.apply(self, event), historical=True))
        need(sum(entry['type'] == 'native' for entry in self._journal) < 4, 'work-native-limit')
        staged = self._stage()
        before = e.Machine.current(staged)
        native = e.Machine.apply(staged, event)
        need(native['path'] != 'A' or e.Machine.current(staged) != before, 'work-native-not-new')
        result = dict(native, historical=False)
        staged._journal.append(dict(type='native', event=copy.deepcopy(event), result=copy.deepcopy(result)))
        self._commit(staged, fault)
        return copy.deepcopy(result)

    def admit(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'work-fault')
        self.work_schemas.check(event)
        q, authorization = event['request'], event['authorization']
        payload = self._active['payload']
        bounds = payload['bounds']
        need(q['assignment'] == self._active['ref'] and q['merge'] == payload['merge']
             and c.digest(self._source['sources']['merge']) == bounds['merge_digest'], 'work-exact-command')
        merge_command = c.digest(q['merge'])
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        digest = command_digest(q)
        ref, auth = authorization['ref'], authorization['payload']
        need(ref['kind'] == 'workspace-work-authorization' and ref['id'] == authorization_id(self._key)
             and int(ref['revision']) >= 1 and c.record(ref['kind'], ref['id'], auth, ref['revision']) == authorization,
             'work-authorization-record')
        run = self._state['runs'][bounds['run']['id']]
        need(auth == dict(issuer='BP03-Authorization', key=self._key, command=digest,
                          source=c.digest(self.source_basis()), inputs=self._inputs,
                          grant=run['grant'], accounting=run['accounting'],
                          predicates={name: True for name in PREDICATES}, current=True, allowed=True),
             'work-authorization-denied')
        slot = self._state['workspace_work']
        if slot is not None:
            need(slot['identity'] == q['idempotency'] and slot['digest'] == digest, 'work-already-claimed')
            return copy.deepcopy(dict(slot['result'], historical=True, fresh=False))
        need(q['idempotency'] not in self._dispositions, 'work-native-identity-conflict')
        wo = self._state['workorder']
        try:
            e.Machine._can_work(self._state, run)
        except e.NotApplied:
            need(False, 'work-cannot-start')
        need(set(self._state['runs']) == {wo['root']} and run['parent'] is None and not run['children']
             and run['phase'] == 'running' and run['wait'] is None and run['outcome'] is None
             and run['ownership'] == bounds['ownership'], 'work-run-eligibility-ownership')
        execution = dict(workorder=self._state['current']['workorder:'+wo['id']],
                         run=self._state['current']['run:'+run['id']], ownership=run['ownership'])
        need(q['current_workorder'] == execution['workorder'] and q['current_run'] == execution['run']
             and q['ownership'] == execution['ownership'], 'work-current-binding')
        need(wo['criteria']['purpose'] == run['criteria']['purpose'] == bounds['purpose']
             and wo['cuts'] == run['cuts'] == [payload['workspace_cut']], 'work-current-context')
        identity = c.digest([VERSION, 'admission', self._key, self._active['ref'], merge_command])
        body = dict(version=VERSION, inputs=self._inputs, issuer=OWNER, key=self._key, state='admitted',
                    assignment=self._active['ref'], originating_execution=bounds['originating_execution'],
                    active_execution=payload['current_execution'], current_execution=execution,
                    merge=q['merge'], merge_digest=bounds['merge_digest'], merge_command_digest=merge_command,
                    source=c.digest(self.source_basis()),
                    allocation=payload['allocation'], lease=payload['lease'], holder_binding=payload['holder_binding'],
                    command=digest, authorization=ref, idempotency=q['idempotency'])
        row = c.record('workspace-work-admission', identity, body)
        obligation = c.record('workspace-work-obligation', c.digest([VERSION, 'obligation', identity]),
                             dict(issuer=OWNER, admission=row['ref'], current_execution=execution,
                                  command=merge_command, state='outstanding'))
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', identity]),
                              dict(issuer=OWNER, source=row['ref'], command=digest, state='not-sent'))
        result = dict(record=row, obligation=obligation, publication=publication, key=self._key,
                      historical=False, fresh=True, grants=GRANTS, workspace_applied=False,
                      bp04_obligation_retained=True)
        self.work_schemas.check(result, 'result')
        staged = self._stage()
        staged._state['workspace_work'] = dict(identity=q['idempotency'], digest=digest, result=copy.deepcopy(result))
        staged._state['history'].extend(copy.deepcopy([row, obligation]))
        staged._state['publications'].append(dict(source=row['ref'], intent=publication['ref'], transaction=q['idempotency']))
        e.Machine._bind_references([row, obligation, publication], staged._state['reference_bindings'])
        staged._journal.append(dict(type='admission', event=copy.deepcopy(event), result=copy.deepcopy(result)))
        self._commit(staged, fault)
        return copy.deepcopy(result)
