#!/usr/bin/env python3
"""One Context reference boundary: native merge, consumption and local fencing."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT123 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

u = launcher.use()
v, c = u.w.v, u.c
s, common, need, ERRORS = u.s, c.common, c.need, u.ERRORS
SimulatedCrash = v.p.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct123.workspace-boundary.v1'
OWNER = v.OWNER
CONSUME = 'consume-workspace-assignment'
FENCE = 'install-workspace-boundary-fence'
REVOKE = 'revoke-workspace-assignment'
PREDICATES = (*u.PREDICATES, 'purpose')
ADMIN_PREDICATES = ('operation', 'grant', 'policy', 'handling', 'approval')
READ_PREDICATES = ('read', 'handling', 'policy', 'sharing', 'purpose')
GRANTS = dict(u.GRANTS, assignment_consumed=True, boundary_merge_committed=True)
NO_GRANTS = {name: False for name in GRANTS}
NATIVE = {'_heads', '_records', '_workspace_ids', '_bindings', '_replays'}
EXTRA = NATIVE | {'_boundary_source', '_boundary_inputs', '_admissions', '_resource',
                  '_resource_tail', '_fence'}


def check_source():
    launcher.blueprint_check()
    u.check_source()


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_boundary.py', 'schemas/boundary.schema.json')}
    return dict(revision='ct123-unissued-workspace-boundary-v1', digest=c.digest(hashes),
                blueprint=u.w.v.p.launcher.scope_launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key, operation):
    return c.digest([VERSION, 'authorization', key, operation])


def source_bytes(source):
    need(type(source) is dict and set(source) == {'source', 'history'}, 'boundary-source-shape')
    raw = u.source_bytes(source['source'])
    history = source['history']
    need(type(history) in (list, tuple) and 4 <= len(history) <= 5, 'boundary-resource-history')
    for event in history:
        common.canonical_json(event)
    prefix = source['source']['source']['allocation_history']
    need([common.canonical_json(event) for event in history[:3]] ==
         [common.canonical_json(event) for event in prefix], 'boundary-resource-prefix')
    raw['resource'] = [common.canonical_json(event) for event in history[3:]]
    return raw


class Schemas(v.Schemas):
    def __init__(self):
        data = common.read_json(ROOT/'schemas/boundary.schema.json')
        need(data['$id'] == 'urn:veronica:ct123:unissued:workspace-boundary'
             and data['$schema'] == common.DIALECT, 'boundary-schema-identity')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve)
        for path in (s.ROOT/'schemas/workspace_scope.schema.json', v.p.ROOT/'schemas/pending.schema.json',
                     c.ROOT/'schemas/context.schema.json', u.a.ROOT/'schemas/allocation.schema.json',
                     v.ROOT/'schemas/active.schema.json', u.ROOT/'schemas/use.schema.json'):
            schema = common.read_json(path)
            registry = registry.with_resource(schema['$id'], c.Resource.from_contents(schema))
        self.validator = c.Draft202012Validator(data, registry=registry.with_resource(
            data['$id'], c.Resource.from_contents(data)))


def native_values(view):
    """Encode types without replacing the actual reducer's set/tuple knowledge."""
    ids, bindings, replays = (view[name] for name in ('_workspace_ids', '_bindings', '_replays'))
    need(type(ids) is set and all(type(item) is str for item in ids), 'boundary-native-identities')
    need(type(bindings) is dict and all(type(key) is tuple and len(key) == 3 and
         all(type(part) is str for part in key) for key in bindings), 'boundary-native-bindings')
    need(type(replays) is dict and all(type(key) is str and type(value) is tuple and len(value) == 2
         for key, value in replays.items()), 'boundary-native-replays')
    return dict(_heads=view['_heads'], _records=view['_records'], _workspace_ids=sorted(ids),
                _bindings=[[*key, value] for key, value in sorted(bindings.items())],
                _replays={key: list(value) for key, value in replays.items()})


def resource_facts(owner):
    ref = owner.lifecycle_current()
    row = c.record(ref['kind'], ref['id'], owner.resolve(ref), ref['revision'])
    need(row['ref'] == ref, 'boundary-resource-reference')
    return dict(lifecycle=row, lease=owner.lease(), binding=owner.holder_binding())


class Model(v.Model):
    """One Context owner; native state and fence participate in its staged commit."""
    def __init__(self, source, inputs, history=None):
        source_bytes(source)
        original = source['source']['source']
        prefix = original['history']
        if history is None:
            history = prefix
        need(type(history) in (list, tuple) and 2 <= len(history) <= 5, 'boundary-history-limit')
        for event in history:
            common.canonical_json(event)
        need([common.canonical_json(event) for event in history[:2]] ==
             [common.canonical_json(event) for event in prefix], 'boundary-assignment-prefix')
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'boundary-contract-inputs')
        resource = u.Model(source['source'], u.contract_inputs(), source['history'])
        use = resource.use_admission()
        need(use is not None and resource.outstanding() is not None, 'boundary-use-required')
        self._boundary_source, self._boundary_inputs = copy.deepcopy(source), copy.deepcopy(inputs)
        self._admissions = dict(active=resource.assignment(), work=resource.work_admission(), use=use,
                               execution_obligation=resource.execution_obligation(),
                               resource_obligation=resource.outstanding(),
                               orphan_obligation=resource.resolve(use['payload']['allocation'])['orphan_obligation'])
        self._resource, self._resource_tail, self._fence = resource_facts(resource), [], None
        self._heads, self._records, self._workspace_ids, self._bindings, self._replays = {}, [], set(), {}, {}
        self.boundary_schemas = Schemas()
        self.native_schemas = c.Schemas()
        super().__init__(original['sources'], original['allocation_history'], original['current'],
                         v.contract_inputs(), history[:2])
        need(self._current == self._admissions['active'] and self._key == resource.key(), 'boundary-active-key')
        bounds = self._current['payload']['bounds']
        work, use = (self._admissions[name]['payload'] for name in ('work', 'use'))
        need(use['work_admission'] == self._admissions['work']['ref'] and
             work['assignment'] == use['assignment'] == self._current['ref'] and
             work['merge'] == use['merge'] == self._current['payload']['merge'] and
             work['merge_command_digest'] == use['merge_command_digest'] == c.digest(work['merge']) and
             work['merge_digest'] == use['merge_digest'] == bounds['merge_digest'] == c.digest(self._sources['merge'])
             and all(use[name] == self._current['payload'][name] for name in ('allocation', 'lease', 'holder_binding'))
             and use['ownership'] == bounds['ownership'] == work['current_execution']['ownership']
             and self._resource['binding']['ref'] == use['holder_binding'], 'boundary-admission-binding')
        native, _ = s._producer(self._sources['workspace']['producer'], s.Schemas())
        for name in NATIVE:
            setattr(self, name, copy.deepcopy(getattr(native, name)))
        need(self._heads[self._key['workspace']] == bounds['workspace'], 'boundary-native-head')
        self._seal()
        for event in history[2:]:
            before = len(self._history)
            self.apply(event)
            need(len(self._history) == before+1, 'boundary-duplicate-history')

    def _view(self):
        return {name: value for name, value in self.__dict__.items() if name not in
                ('schemas', 'activation_schemas', 'boundary_schemas', 'native_schemas', '_sealed')}

    def _bytes(self, view):
        need(EXTRA <= set(view), 'boundary-owned-fields')
        history = view['_history']
        need(type(history) is list and len(history) <= 5, 'boundary-owned-history')
        legacy = {name: value for name, value in view.items() if name not in EXTRA}
        legacy['_history'] = history[:2]
        result = v.Model._bytes(self, legacy)
        result['_history'] = [common.canonical_json(event) for event in history]
        result['_boundary_source'] = source_bytes(view['_boundary_source'])
        need(type(view['_resource_tail']) is list and len(view['_resource_tail']) <= 1, 'boundary-resource-tail')
        result['_resource_tail'] = [common.canonical_json(event) for event in view['_resource_tail']]
        for name, value in native_values(view).items():
            result[name] = common.canonical_json(value)
        for name in EXTRA-NATIVE-{'_boundary_source', '_resource_tail'}:
            result[name] = common.canonical_json(view[name])
        return result

    def snapshot(self):
        self._integrity()
        view = copy.deepcopy(self._view())
        view.update(copy.deepcopy(native_values(view)))
        return view

    def workspace(self):
        self._integrity()
        return c.WorkspaceModel.snapshot(self)

    def facts(self):
        self._integrity()
        return copy.deepcopy(self._admissions)

    def resource(self):
        self._integrity()
        return copy.deepcopy(self._resource)

    def fence(self):
        self._integrity()
        return copy.deepcopy(self._fence)

    def boundary_basis(self):
        self._integrity()
        return {name: (['sha256:'+hashlib.sha256(item).hexdigest() for item in value]
                       if type(value) is list else 'sha256:'+hashlib.sha256(value).hexdigest())
                for name, value in source_bytes(self._boundary_source).items()}

    def apply(self, event, fault=None):
        common.canonical_json(event)
        need(type(event) is dict and type(event.get('request')) is dict, 'boundary-event')
        operation = event['request'].get('operation')
        need(operation in (CONSUME, FENCE, REVOKE), 'boundary-operation')
        return {CONSUME: self.consume, FENCE: self.install_fence, REVOKE: self.revoke}[operation](event, fault)

    def _auth(self, event, read=False):
        q = event['request']
        operation = 'read' if read else q['operation']
        row = event['read_authorization' if read else 'authorization']
        ref = row['ref']
        need(ref['kind'] == 'workspace-boundary-authorization' and
             ref['id'] == authorization_id(self._key, operation) and int(ref['revision']) >= 1 and
             c.record(ref['kind'], ref['id'], row['payload'], ref['revision']) == row, 'boundary-authorization-record')
        predicates = READ_PREDICATES if read else PREDICATES if operation == CONSUME else ADMIN_PREDICATES
        expected = dict(issuer='BP03-Authorization', key=self._key, command=command_digest(q),
                        source=c.digest(self.boundary_basis()), inputs=self._boundary_inputs,
                        predicates={name: True for name in predicates}, current=True, allowed=True)
        if not read and operation == CONSUME:
            bounds = self._admissions['active']['payload']['bounds']
            expected.update(holder=bounds['holder'], credential=self._resource['binding']['payload']['credential'],
                            holder_binding=self._resource['binding']['ref'], ownership=bounds['ownership'],
                            holder_policy=bounds['holder_policy'], authenticated=True)
        need(common.canonical_json(row['payload']) == common.canonical_json(expected), 'boundary-authorization-denied')

    def _prepare(self, event, fault, operation):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'boundary-fault')
        self.boundary_schemas.check(event, {CONSUME:'consume_event', FENCE:'fence_event', REVOKE:'revoke_event'}[operation])
        q = event['request']
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        self._auth(event, read=True)
        # Immutable auxiliary input remains part of exact replay. These checks
        # grant no new mutation and do not require a historical cut to be current.
        if operation == CONSUME:
            need(c.digest(event['native']) == self._admissions['use']['payload']['merge_digest'] and
                 event['native']['request'] == q['merge'], 'boundary-exact-native-envelope')
        elif operation == FENCE:
            need(c.digest(event['bp04_tail']) == q['tail_digest'], 'boundary-exact-fence-tail')
        old = self._claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == command_digest(q) and
                 old['result']['record']['payload'].get('version') == VERSION and
                 old['result']['record']['payload'].get('operation') == operation, 'boundary-idempotency-conflict')
            return q, copy.deepcopy(dict(old['result'], historical=True, fresh=False))
        self._auth(event)
        return q, None

    def _commit(self, staged, event, result, fault):
        staged['_publication'] = result['publication']
        staged['_claims'][event['request']['idempotency']] = dict(digest=command_digest(event['request']), result=copy.deepcopy(result))
        staged['_history'].append(copy.deepcopy(event))
        self._bytes(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)
        return copy.deepcopy(result)

    def _result(self, row, event, applied=False, completion=None):
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', self._key,
                               event['request']['idempotency']]), dict(issuer=OWNER, source=row['ref'],
                               completion=completion['ref'] if completion else None,
                               command=command_digest(event['request']), state='not-sent'))
        result = dict(record=row, publication=publication, completion=completion,
                      current=(row['ref'] if event['request']['operation'] != FENCE else self.current()),
                      key=self._key, historical=False, fresh=True, workspace_applied=applied,
                      physical_fenced=False, obligations_retained=True, grants=GRANTS if applied else NO_GRANTS)
        self.boundary_schemas.check(result, 'result')
        return result

    def install_fence(self, event, fault=None):
        q, old = self._prepare(event, fault, FENCE)
        if old is not None:
            return old
        tail = event['bp04_tail']
        need(not self._resource_tail or tail == self._resource_tail, 'boundary-fence-tail')
        full = list(self._boundary_source['history']) + tail
        need(len(full) <= 5, 'boundary-fence-resource-limit')
        use = self._admissions['use']
        if tail == self._resource_tail:
            # Constructor/new-tail replay already validated this exact protected
            # cut; integrity sealed its facts. No new source means no new replay.
            facts = copy.deepcopy(self._resource)
        else:
            resource = u.Model(self._boundary_source['source'], u.contract_inputs(), full)
            facts = resource_facts(resource)
            need(resource.key() == self._key and resource.use_admission() == use and
                 resource.work_admission() == self._admissions['work'], 'boundary-fence-source')
        lease, binding = facts['lease'], facts['binding']
        need(binding['ref'] == use['payload']['holder_binding'], 'boundary-fence-binding')
        need(q['expected_fence'] == (self._fence['ref'] if self._fence else None) and
             q['lifecycle'] == facts['lifecycle']['ref'] and q['lease'] == lease['ref'] and
             q['holder_binding'] == binding['ref'] and q['generation'] == lease['payload']['generation'] and
             q['fencing_token'] == lease['payload']['fencing_token'] and q['holder'] == binding['payload']['bounds']['holder'] and
             q['resource'] == binding['payload']['bounds']['resource'], 'boundary-fence-current')
        need(lease['payload']['state'] in ('positive', 'revoked') and
             (self._fence is None or int(q['generation']) > int(self._fence['payload']['generation']) and
              int(q['fencing_token']) > int(self._fence['payload']['fencing_token'])), 'boundary-fence-monotonic')
        body = dict(version=VERSION, inputs=self._boundary_inputs, issuer=OWNER, key=self._key,
                    operation=FENCE, previous=q['expected_fence'], lifecycle=q['lifecycle'], lease=q['lease'],
                    holder_binding=q['holder_binding'], holder=q['holder'], resource=q['resource'],
                    generation=q['generation'], fencing_token=q['fencing_token'], state=lease['payload']['state'],
                    command=command_digest(q), authorization=event['authorization']['ref'], local_only=True,
                    use=use['ref'], obligations_retained=True)
        row = c.record('workspace-boundary-fence', c.digest([VERSION, 'fence', self._key]), body,
                       str(1 if self._fence is None else int(self._fence['ref']['revision'])+1))
        result = self._result(row, event)
        staged = copy.deepcopy(self._view())
        staged.update(_fence=row, _resource=facts, _resource_tail=copy.deepcopy(tail))
        return self._commit(staged, event, result, fault)

    def consume(self, event, fault=None):
        q, old = self._prepare(event, fault, CONSUME)
        if old is not None:
            return old
        active = self._admissions['active']
        bounds, use = active['payload']['bounds'], self._admissions['use']['payload']
        lease, binding = self._resource['lease'], self._resource['binding']
        need(self._current == active and q['expected'] == active['ref'], 'boundary-current-active')
        need(q['work_admission'] == self._admissions['work']['ref'] and
             q['use_admission'] == self._admissions['use']['ref'] and q['merge'] == use['merge'],
             'boundary-exact-command')
        need(lease['payload']['state'] == 'positive' and q['lease'] == lease['ref'] == use['lease'] and
             q['holder_binding'] == binding['ref'] == use['holder_binding'] and
             q['generation'] == lease['payload']['generation'] == binding['payload']['lease_generation'] == use['generation'] and
             q['fencing_token'] == lease['payload']['fencing_token'] == binding['payload']['fencing_token'] == use['fencing_token'] and
             q['holder'] == bounds['holder'] and q['credential'] == binding['payload']['credential'] and
             q['ownership'] == bounds['ownership'] == use['ownership'], 'boundary-current-holder-lease')
        need(self._fence is not None and q['expected_fence'] == self._fence['ref'] and
             self._fence['payload']['state'] == 'positive' and
             self._fence['payload']['lease'] == q['lease'] and
             self._fence['payload']['holder_binding'] == q['holder_binding'] and
             self._fence['payload']['generation'] == q['generation'] and
             self._fence['payload']['fencing_token'] == q['fencing_token'], 'boundary-fence-required')
        staged = copy.copy(self)
        staged.__dict__.update(copy.deepcopy(self._view()))
        assignment_schemas = staged.schemas
        try:
            staged.schemas = self.native_schemas
            native = c.WorkspaceModel.apply(staged, event['native'])
        finally:
            staged.schemas = assignment_schemas
        need(native['applied'] and native['disposition'] == 'merged' and
             native['head'] != bounds['workspace'], 'boundary-native-not-merged')
        body = dict(active['payload'], version=VERSION, inputs=self._boundary_inputs, operation=CONSUME,
                    state='consumed', generation=3, previous=active['ref'],
                    work_admission=q['work_admission'], use_admission=q['use_admission'],
                    merged_workspace=native['head'], fence=self._fence['ref'],
                    authenticated_holder=q['holder'], command=command_digest(q),
                    authorization=event['authorization']['ref'], publication=q['idempotency'])
        row = c.record('workspace-writer-assignment', active['ref']['id'], body, '3')
        completion = c.record('workspace-operation-completion', c.digest([VERSION, 'completion', self._key]),
                              dict(issuer=OWNER, assignment=row['ref'], work=q['work_admission'], use=q['use_admission'],
                                   workspace=native['head'], command=c.digest(q['merge']), state='merged'))
        result = self._result(row, event, True, completion)
        candidate = staged._view()
        candidate['_current'] = row
        return self._commit(candidate, event, result, fault)

    def revoke(self, event, fault=None):
        q, old = self._prepare(event, fault, REVOKE)
        if old is not None:
            return old
        active = self._admissions['active']
        need(self._current == active and q['expected'] == active['ref'], 'boundary-revoke-active')
        body = dict(active['payload'], version=VERSION, inputs=self._boundary_inputs, operation=REVOKE,
                    state='revoked', generation=3, previous=active['ref'], command=command_digest(q),
                    authorization=event['authorization']['ref'], publication=q['idempotency'])
        row = c.record('workspace-writer-assignment', active['ref']['id'], body, '3')
        result = self._result(row, event)
        staged = copy.deepcopy(self._view())
        staged['_current'] = row
        return self._commit(staged, event, result, fault)
