#!/usr/bin/env python3
"""One-use BP04 admission and logical revoke on the actual Workspace-key owner."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT122 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

w = launcher.work()
a, c = w.v.a, w.c
s = a.s
common, need, ERRORS = c.common, c.need, w.ERRORS
SimulatedCrash = s.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct122.workspace-use.v1'
OWNER = a.OWNER
PREDICATES = (*w.PREDICATES, 'holder')
GRANTS = dict(w.GRANTS, resource_use_admitted=True)
NO_GRANTS = {name: False for name in GRANTS}
EXTRA = {'_work_source', '_work_admission', '_active_assignment', '_execution_obligation',
         '_use_inputs', '_use', '_use_obligation'}


def check_source():
    launcher.blueprint_check()
    w.check_source()


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_use.py', 'schemas/use.schema.json')}
    return dict(revision='ct122-unissued-workspace-use-v1', digest=c.digest(hashes),
                blueprint=w.v.p.launcher.scope_launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key, revoke=False):
    return c.digest([VERSION, 'revoke-authorization' if revoke else 'authorization', key])


def source_bytes(source):
    need(type(source) is dict and set(source) == {'source', 'history'}, 'use-source-shape')
    raw = w.source_bytes(source['source'])
    journal = w.journal_bytes(source['history'])
    need(sum(entry['type'] == 'admission' for entry in source['history']) == 1, 'use-work-required')
    raw['work'] = journal
    return raw


class Schemas(w.Schemas):
    def __init__(self):
        data = common.read_json(ROOT/'schemas/use.schema.json')
        need(data['$id'] == 'urn:veronica:ct122:unissued:workspace-use'
             and data['$schema'] == common.DIALECT, 'use-schema-identity')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve)
        for path in (s.ROOT/'schemas/workspace_scope.schema.json', a.p.ROOT/'schemas/pending.schema.json',
                     c.ROOT/'schemas/context.schema.json', a.ROOT/'schemas/allocation.schema.json',
                     w.v.ROOT/'schemas/active.schema.json'):
            schema = common.read_json(path)
            registry = registry.with_resource(schema['$id'], c.Resource.from_contents(schema))
        self.validator = c.Draft202012Validator(data, registry=registry.with_resource(
            data['$id'], c.Resource.from_contents(data)))


class Model(a.Model):
    """The inherited BP04 state, claims, journal and current; no parallel issuer."""
    def __init__(self, source, inputs, history=None):
        source_bytes(source)  # Count/shape/raw bounds before copying or reconstruction.
        prefix = source['source']['allocation_history']
        need(len(prefix) == 3, 'use-allocation-required')
        if history is None:
            history = prefix
        need(type(history) in (list, tuple) and 3 <= len(history) <= 5, 'use-history-limit')
        for event in history:
            common.canonical_json(event)
        need([common.canonical_json(event) for event in history[:3]] ==
             [common.canonical_json(event) for event in prefix], 'use-allocation-prefix')
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'use-contract-inputs')
        execution = w.Model(source['source'], w.contract_inputs(), source['history'])
        self._work_source = copy.deepcopy(source)
        self._work_admission, self._active_assignment = execution.admission(), execution.assignment()
        self._execution_obligation = execution.outstanding()
        need(self._work_admission is not None and self._execution_obligation is not None,
             'use-work-not-issued')
        self._use_inputs = copy.deepcopy(inputs)
        self._use = self._use_obligation = None
        self.use_schemas = Schemas()
        base = source['source']
        super().__init__(base['sources'], base['history'][:1], a.contract_inputs(), history[:3])
        self._joint_work()
        for event in history[3:]:
            before = len(self._history)
            self.apply(event)
            need(len(self._history) == before+1, 'use-duplicate-history')

    def _view(self):
        return {name: value for name, value in self.__dict__.items()
                if name not in ('schemas', 'allocation_schemas', 'use_schemas', '_sealed')}

    def _check_view(self, view):
        need(EXTRA <= set(view), 'use-owned-fields')
        history = view['_history']
        need(type(history) is list and len(history) <= 5, 'use-owned-history')
        legacy = {name: value for name, value in view.items() if name not in EXTRA}
        legacy['_history'] = history[:3]
        result = a.Model._check_view(self, legacy)
        result['_history'] = [common.canonical_json(event) for event in history]
        result['_work_source'] = source_bytes(view['_work_source'])
        for name in EXTRA-{'_work_source'}:
            result[name] = common.canonical_json(view[name])
        return result

    def _joint_work(self):
        self._integrity()
        active, work = self._active_assignment, self._work_admission
        bounds, payload = active['payload']['bounds'], work['payload']
        pending_ref, pending = self._joint_pending()
        need(bounds == pending['bounds'] and active['payload']['key'] == self._key
             and payload['assignment'] == active['ref'] and payload['state'] == 'admitted'
             and payload['merge'] == active['payload']['merge'] == pending['merge']
             and payload['merge_command_digest'] == c.digest(payload['merge'])
             and payload['merge_digest'] == bounds['merge_digest'] ==
                 c.digest(self._pending_sources['merge'])
             and payload['current_execution']['ownership'] == bounds['ownership']
             and self._execution_obligation['payload'] == dict(
                 issuer=w.OWNER, admission=work['ref'], current_execution=payload['current_execution'],
                 command=payload['merge_command_digest'], state='outstanding'), 'use-work-binding')
        allocation = next(claim['result']['record'] for claim in self._claims.values()
                          if claim['result']['record']['payload'].get('state') == 'allocated')
        need(all(payload[name] == active['payload'][name] == allocation['payload'][name]
                 for name in ('lease', 'holder_binding')) and
             payload['allocation'] == active['payload']['allocation'] == allocation['ref']
             and allocation['payload']['pending'] == pending_ref, 'use-allocation-binding')
        return bounds, payload, allocation

    def use_basis(self):
        self._integrity()
        return {name: (['sha256:'+hashlib.sha256(item).hexdigest() for item in value]
                       if type(value) is list else 'sha256:'+hashlib.sha256(value).hexdigest())
                for name, value in source_bytes(self._work_source).items()}

    def assignment(self):
        self._integrity()
        return copy.deepcopy(self._active_assignment)

    def work_admission(self):
        self._integrity()
        return copy.deepcopy(self._work_admission)

    def execution_obligation(self):
        self._integrity()
        return copy.deepcopy(self._execution_obligation)

    def use_admission(self):
        self._integrity()
        return copy.deepcopy(self._use)

    def outstanding(self):
        self._integrity()
        return copy.deepcopy(self._use_obligation)

    def resolve(self, ref):
        self._integrity()
        self.schemas.native.check(ref, 'ref')
        rows = [self._work_admission, self._active_assignment, self._execution_obligation,
                self._use, self._use_obligation, self._lease, self._holder_binding]
        for claim in self._claims.values():
            rows.extend(claim['result'].get(name) for name in
                        ('record', 'lease', 'holder_binding', 'obligation', 'publication'))
        for row in rows:
            if row is not None and row['ref'] == ref:
                return copy.deepcopy(row['payload'])
        need(False, 'use-unowned-reference')

    def apply(self, event, fault=None):
        common.canonical_json(event)
        need(type(event) is dict and type(event.get('request')) is dict, 'use-event-shape')
        operation = event['request'].get('operation')
        need(operation in ('admit-workspace-lease-use', 'revoke-workspace-lease'), 'use-operation')
        return (self.revoke if operation == 'revoke-workspace-lease' else self.admit)(event, fault)

    def _prepare(self, event, fault, revoke):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'use-fault')
        self.use_schemas.check(event, 'revoke_event' if revoke else 'use_event')
        q = event['request']
        bounds, work, allocation = self._joint_work()
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        digest = command_digest(q)
        need(q['resource'] == bounds['resource'] and q['holder'] == bounds['holder'], 'use-resource-holder')
        expected = dict(issuer='BP03-Authorization', key=self._key, command=digest,
                        source=c.digest(self.use_basis()), inputs=self._use_inputs,
                        current=True, allowed=True)
        if not revoke:
            need(q['work_admission'] == self._work_admission['ref']
                 and q['assignment'] == self._active_assignment['ref']
                 and q['merge'] == work['merge'] and q['ownership'] == bounds['ownership'],
                 'use-exact-work-command')
            expected.update(credential=self._holder_binding['payload']['credential'],
                            holder_policy=bounds['holder_policy'], authenticated=True,
                            predicates={name: True for name in PREDICATES})
        kind = 'workspace-lease-revoke-authorization' if revoke else 'workspace-lease-use-authorization'
        auth = self._decision(event['authorization'], kind, authorization_id(self._key, revoke))
        need(auth == expected, 'use-authorization-denied')
        old = self._claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == digest and old['result']['record']['payload']['version'] == VERSION
                 and old['result']['record']['payload']['state'] == ('revoked' if revoke else 'admitted'),
                 'use-idempotency-conflict')
            return q, digest, bounds, work, copy.deepcopy(dict(old['result'], historical=True, fresh=False))
        lease, binding = self._lease['payload'], self._holder_binding['payload']
        need(self._lifecycle['ref'] == q['expected'] == allocation['ref']
             and self._lifecycle['payload']['state'] == 'allocated' and lease['state'] == 'positive'
             and q['lease'] == self._lease['ref'] == allocation['payload']['lease']
             and q['holder_binding'] == self._holder_binding['ref'] == allocation['payload']['holder_binding']
             and q['generation'] == lease['generation'] == binding['lease_generation']
             and q['fencing_token'] == lease['fencing_token'] == binding['fencing_token']
             and lease['holder_binding'] == self._holder_binding['ref']
             and lease['bounds'] == binding['bounds'] == bounds
             and lease['scope'] == binding['scope'] == bounds['scope']
             and lease['key'] == binding['key'] == self._key
             and lease['pending'] == binding['pending'] == allocation['payload']['pending']
             and lease['merge'] == work['merge'], 'use-current-positive-binding')
        need(revoke or self._use is None, 'use-already-claimed')
        return q, digest, bounds, work, None

    def _commit_use(self, event, result, fault, **updates):
        staged = copy.deepcopy(self._view())
        staged.update(updates, _publication=result['publication'])
        staged['_claims'][event['request']['idempotency']] = dict(
            digest=command_digest(event['request']), result=copy.deepcopy(result))
        staged['_history'].append(copy.deepcopy(event))
        self._check_view(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)
        return copy.deepcopy(result)

    def _result(self, row, event, digest, **extra):
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', self._key,
                               event['request']['idempotency']]),
                               dict(issuer=OWNER, source=row['ref'], command=digest, state='not-sent'))
        return dict(record=row, publication=publication, key=self._key, historical=False, fresh=True,
                    workspace_applied=False, physical_fenced=False,
                    execution_obligation_retained=True, orphan_obligation_retained=True, **extra)

    def admit(self, event, fault=None):
        q, digest, bounds, work, old = self._prepare(event, fault, False)
        if old is not None:
            return old
        body = dict(version=VERSION, inputs=self._use_inputs, issuer=OWNER, key=self._key,
                    state='admitted', work_admission=q['work_admission'], assignment=q['assignment'],
                    allocation=q['expected'], lease=q['lease'], holder_binding=q['holder_binding'],
                    generation=q['generation'], fencing_token=q['fencing_token'], scope=bounds['scope'],
                    resource=q['resource'], holder=q['holder'], ownership=q['ownership'],
                    credential=self._holder_binding['payload']['credential'], holder_policy=bounds['holder_policy'],
                    merge=q['merge'], merge_digest=work['merge_digest'],
                    merge_command_digest=work['merge_command_digest'], current_execution=work['current_execution'],
                    source=c.digest(self.use_basis()), command=digest,
                    authorization=event['authorization']['ref'], idempotency=q['idempotency'])
        identity = c.digest([VERSION, 'admission', self._key, q['work_admission'], q['assignment'], c.digest(q['merge'])])
        row = c.record('workspace-lease-use-admission', identity, body)
        obligation = c.record('workspace-lease-use-obligation', c.digest([VERSION, 'obligation', identity]),
                             dict(issuer=OWNER, admission=row['ref'], key=self._key, lease=q['lease'],
                                  ownership=q['ownership'], command=c.digest(q['merge']), state='outstanding'))
        result = self._result(row, event, digest, obligation=obligation, grants=GRANTS)
        self.use_schemas.check(result, 'use_result')
        return self._commit_use(event, result, fault, _use=row, _use_obligation=obligation)

    def revoke(self, event, fault=None):
        q, digest, bounds, work, old = self._prepare(event, fault, True)
        if old is not None:
            return old
        lease_body = dict(self._lease['payload'], version=VERSION, inputs=self._use_inputs,
                          previous=self._lease['ref'], state='revoked', generation=str(int(q['generation'])+1),
                          fencing_token=str(int(q['fencing_token'])+1), command=digest,
                          authorization=event['authorization']['ref'])
        lease = c.record('workspace-write-lease', self._lease['ref']['id'], lease_body,
                         str(int(self._lease['ref']['revision'])+1))
        body = dict(self._lifecycle['payload'], version=VERSION, inputs=self._use_inputs,
                    allocation_inputs=self._allocation_inputs, previous=self._lifecycle['ref'],
                    state='revoked', generation=self._lifecycle['payload']['generation']+1,
                    lease=lease['ref'], command=digest, authorization=event['authorization']['ref'],
                    publication=q['idempotency'])
        row = c.record('workspace-resource-lifecycle', self._lifecycle['ref']['id'], body,
                       str(int(self._lifecycle['ref']['revision'])+1))
        result = self._result(row, event, digest, lease=lease, holder_binding=self._holder_binding,
                              current=row['ref'], grants=NO_GRANTS)
        self.use_schemas.check(result, 'revoke_result')
        return self._commit_use(event, result, fault, _lifecycle=row, _lease=lease)
