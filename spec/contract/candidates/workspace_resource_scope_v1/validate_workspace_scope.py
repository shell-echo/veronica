#!/usr/bin/env python3
"""Unissued BP04 namespace and initial planned predecessor; no live grants."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT117 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

c = launcher.native_context()
common, Rejection, need = c.common, c.Rejection, c.need
ROOT = Path(__file__).resolve().parent
VERSION = 'ct117.workspace-resource-scope.v1'
OWNER = 'BP04-ResourceLifecycle'
CONTEXT_AUTHORITY = 'BP01-Context'
BOUNDARY = 'workspace.merge.single-use'
NO_GRANTS = dict(operation_authorized=False, writer_assigned=False, workspace_write=False,
                 lease_allocated=False, execution_admitted=False, resource_use_admitted=False,
                 physical_writer=False, physical_fenced=False, suspension_complete=False,
                 global_current=False, contract_issued=False, platform_gate=False)


def check_source():
    launcher.blueprint_check()
    c.check_source()


def contract_inputs():
    names = ('run.py', 'pins.py', 'validate_workspace_scope.py', 'schemas/workspace_scope.schema.json')
    hashes = {}
    for name in names:
        path = ROOT / name
        if any(p.is_symlink() for p in (path, *path.parents)):
            raise RuntimeError('CT116 local source path')
        data = path.read_bytes()
        need(len(data) <= 1048576, 'local-source-bound')
        hashes[name] = hashlib.sha256(data).hexdigest()
    return dict(revision='ct117-unissued-workspace-resource-scope-v1', digest=c.digest(hashes),
                blueprint=launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key):
    return c.digest([VERSION, 'authorization', key])


def planning_authorization_id(key):
    return c.digest([VERSION, 'planning-authorization', key])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/workspace_scope.schema.json')
        need(data['$id'] == 'urn:veronica:ct117:unissued:workspace-resource-scope'
             and data['$schema'] == common.DIALECT, 'schema-identity')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)
        self.native = c.Schemas()

    def check(self, event, definition=None):
        common.canonical_json(event)
        validator = self.validator if definition is None else self.validator.evolve(
            schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(validator.iter_errors(event), None) is None, 'scope-schema')


def _producer(producer, schemas):
    need(type(producer) is dict and set(producer) == {'seed', 'fork'}, 'scope-producer-shape')
    for value in producer.values():
        common.canonical_json(value)  # Native primitive budget before copying/reconstruction.
    seed, fork = producer['seed'], producer['fork']
    schemas.native.check(fork)
    database = c.Database(seed, schemas.native)
    q = fork['request']
    need(q['operation'] == 'fork' and q['expected'] is None, 'scope-native-fork')
    need(not any(row['ref']['kind'] == 'workspace' and row['ref']['id'] == q['target_id']
                 for row in database.data['records']), 'scope-selected-workspace-not-absent')
    owner = c.WorkspaceModel(seed, schemas.native)
    result = owner.apply(fork)
    need(result['applied'] and result['disposition'] == 'forked', 'scope-native-fork-not-applied')
    row = next(row for row in owner.snapshot()['records'] if row['ref'] == result['head'])
    return owner, row


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    """One protected complete namespace journal; no global authority authentication."""
    def __init__(self, producer, inputs, history=()):
        need(type(history) in (list, tuple) and len(history) <= 2, 'scope-history-limit')
        for event in history:
            common.canonical_json(event)
        self.schemas = Schemas()
        _, row = _producer(producer, self.schemas)
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'scope-contract-inputs')
        self._producer = copy.deepcopy(producer)
        self._inputs = copy.deepcopy(inputs)
        self._workspace = row['ref']
        self._key = dict(context_authority=CONTEXT_AUTHORITY, lineage=row['payload']['lineage'],
                         workspace=row['ref']['id'], boundary=BOUNDARY)
        self._current = None
        self._lifecycle = None
        self._publication = None
        self._claims = {}
        self._history = []
        self._seal()
        for event in history:
            before = len(self._history)
            need(type(event) is dict and type(event.get('request')) is dict, 'scope-history-event')
            if event['request'].get('operation') == 'plan-workspace-resource':
                self.plan(event)
            else:
                self.claim(event)
            need(len(self._history) == before + 1, 'scope-duplicate-history')

    def _view(self):
        return {k: v for k, v in self.__dict__.items() if k not in ('schemas', '_sealed')}

    def _check_view(self, view):
        need(set(view) == {'_producer', '_inputs', '_workspace', '_key', '_current', '_lifecycle',
                           '_publication', '_claims', '_history'}, 'scope-state-fields')
        need(type(view['_producer']) is dict and set(view['_producer']) == {'seed', 'fork'}, 'scope-state-producer')
        canonical = {'_producer': {name: common.canonical_json(value)
                                   for name, value in view['_producer'].items()}}
        history = view['_history']
        need(type(history) is list and len(history) <= 2, 'scope-state-history')
        canonical['_history'] = [common.canonical_json(event) for event in history]
        for k, value in view.items():
            if k not in ('_producer', '_history'):
                canonical[k] = common.canonical_json(value)
        return canonical

    def _seal(self):
        self._check_view(self._view())
        self._sealed = copy.deepcopy(self._view())

    def _integrity(self):
        view = self._view()
        need(self._check_view(view) == self._check_view(self._sealed), 'scope-owned-state-integrity')

    def key(self):
        self._integrity()
        return copy.deepcopy(self._key)

    def workspace(self):
        self._integrity()
        return copy.deepcopy(self._workspace)

    def source_basis(self):
        self._integrity()
        return {name: c.digest(value) for name, value in self._producer.items()}

    def current(self):
        self._integrity()
        return copy.deepcopy(self._current['ref'] if self._current else None)

    def lifecycle_current(self):
        self._integrity()
        return copy.deepcopy(self._lifecycle['ref'] if self._lifecycle else None)

    def pending_basis(self, scope, predecessor):
        self._integrity()
        for ref in (scope, predecessor):
            self.schemas.native.check(ref, 'ref')
        need(self._current is not None and self._current['ref'] == scope
             and self._lifecycle is not None and self._lifecycle['ref'] == predecessor,
             'scope-pending-predecessor')
        result = dict(key=self._key, scope=self._current, lifecycle=self._lifecycle,
                      expected=self._lifecycle['ref'], lease=None, grants=NO_GRANTS)
        self.schemas.check(result, 'pending_basis')
        return copy.deepcopy(result)

    def resolve(self, ref):
        self._integrity()
        self.schemas.native.check(ref, 'ref')
        for row in (self._current, self._lifecycle):
            if row is not None and row['ref'] == ref:
                return copy.deepcopy(row['payload'])
        need(False, 'scope-unowned-reference')

    def publication(self):
        self._integrity()
        return copy.deepcopy(self._publication)

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._view())

    def _validate(self, event, planning):
        self.schemas.check(event, 'planning_envelope' if planning else 'claim_envelope')
        q, read, authorization = event['request'], event['read'], event['authorization']
        for ref in (q['workspace'], q['resource'], q['policy'], q['actor']):
            self.schemas.native.check(ref, 'ref')
        if planning:
            self.schemas.native.check(q['scope'], 'ref')
            need(self._current is not None and self._current['ref'] == q['scope'], 'scope-planning-claim')
            need(all(q[field] == self._current['payload'][field]
                     for field in ('resource', 'policy', 'actor', 'purpose')), 'scope-planning-mapping')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        need(q['resource']['kind'] in ('worker', 'runtime', 'sandbox', 'provider-session', 'external-resource')
             and q['policy']['kind'] == 'resource-lifecycle-policy' and q['actor']['kind'] == 'actor', 'scope-reference-kind')
        need(q['workspace'] == self._workspace and q['read_digest'] == c.digest(read), 'scope-source-binding')
        self.schemas.native.check(read)
        r = read['request']
        need(r['operation'] == 'read' and r['source'] == r['expected'] == self._workspace
             and r['target_id'] == self._key['workspace'] and r['target_lineage'] == self._key['lineage']
             and r['actor'] == q['actor'] == self._producer['fork']['request']['actor']
             and r['purpose'] == q['purpose'], 'scope-read-binding')
        a = authorization['payload']
        ref = authorization['ref']
        self.schemas.native.check(ref, 'ref')
        kind = 'workspace-plan-authorization' if planning else 'workspace-scope-authorization'
        identity = planning_authorization_id(self._key) if planning else authorization_id(self._key)
        need(ref['kind'] == kind and ref['id'] == identity
             and int(ref['revision']) >= 1 and c.record(ref['kind'], ref['id'], a, ref['revision']) == authorization,
             'scope-authorization-record')
        need(a == dict(issuer='BP03-Authorization', key=self._key, command=command_digest(q),
                       source_basis=self.source_basis(), current=True, allowed=True), 'scope-authorization-denied')
        owner, _ = _producer(self._producer, self.schemas)
        view = owner.snapshot()
        rows = [row for row in read['database']['records'] if row['ref']['kind'] == 'workspace']
        need(sorted(rows, key=lambda x: c.common.canonical_json(x['ref'])) ==
             sorted(view['records'], key=lambda x: c.common.canonical_json(x['ref'])), 'scope-owned-source-records')
        current = [ref for ref in read['database']['current'] if ref['kind'] == 'workspace']
        need(sorted(current, key=c.common.canonical_json) ==
             sorted(view['heads'].values(), key=c.common.canonical_json), 'scope-owned-source-current')
        checked = owner.apply(read)
        need(checked['disposition'] == 'read' and not checked['applied'] and checked['head'] == self._workspace,
             'scope-native-read-not-current')
        return checked

    def claim(self, event, fault=None):
        return self._apply(event, False, fault)

    def plan(self, event, fault=None):
        return self._apply(event, True, fault)

    def _apply(self, event, planning, fault):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'scope-fault')
        checked = self._validate(event, planning)
        event = copy.deepcopy(event)
        q = event['request']
        digest = command_digest(q)
        old = self._claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == digest, 'scope-idempotency-conflict')
            return copy.deepcopy(dict(old['result'], historical=True))
        target = '_lifecycle' if planning else '_current'
        need(getattr(self, target) is None and q['expected'] is None, 'scope-already-claimed')
        payload = dict(version=VERSION, inputs=self._inputs, issuer=OWNER, key=self._key, generation=1, previous=None,
                       resource=q['resource'], policy=q['policy'], actor=q['actor'], purpose=q['purpose'],
                       workspace=self._workspace, source_basis=self.source_basis(),
                       read_digest=q['read_digest'], native_read_digest=c.digest(checked),
                       command=digest, authorization=event['authorization']['ref'], publication=q['idempotency'])
        if planning:
            payload.update(scope=self._current['ref'], state='planned', lease=None)
        kind = 'workspace-resource-lifecycle' if planning else 'workspace-resource-scope'
        row = c.record(kind, c.digest([VERSION, 'lifecycle' if planning else 'key', self._key]), payload)
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', self._key, q['idempotency']]),
                               dict(issuer=OWNER, source=row['ref'], command=digest, state='not-sent'))
        result = dict(record=row, publication=publication, current=row['ref'], key=self._key,
                      historical=False, grants=NO_GRANTS)
        self.schemas.check(result, 'planning_result' if planning else 'result')
        staged = copy.deepcopy(self._view())
        staged[target] = row
        staged['_publication'] = publication
        staged['_claims'][q['idempotency']] = dict(digest=digest, result=result)
        staged['_history'].append(event)
        self._check_view(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        # One logical BP04 transaction; no durable storage or distributed atomicity claim.
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)
        return copy.deepcopy(result)
