#!/usr/bin/env python3
"""Initial BP04 allocation in the existing scoped lifecycle; no work/write grant."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT119 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

p = launcher.pending()
s, c = p.s, p.c
common, need, Rejection, ERRORS = c.common, c.need, c.Rejection, p.ERRORS
ROOT = Path(__file__).resolve().parent
VERSION = 'ct119.workspace-allocation.v1'
OWNER = s.OWNER
GRANTS = dict(p.NO_GRANTS, lease_allocated=True, holder_bound=True)
EXTRA = {'_pending_sources', '_pending_history', '_allocation_inputs', '_lease', '_holder_binding'}


def check_source():
    launcher.blueprint_check()
    p.check_source()


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_allocation.py', 'schemas/allocation.schema.json')}
    return dict(revision='ct119-unissued-workspace-allocation-v1', digest=c.digest(hashes),
                blueprint=p.launcher.scope_launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(key):
    return c.digest([VERSION, 'authorization', key])


def holder_authorization_id(key):
    return c.digest([VERSION, 'holder-authorization', key])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT/'schemas/allocation.schema.json')
        need(data['$id'] == 'urn:veronica:ct119:unissued:workspace-allocation'
             and data['$schema'] == common.DIALECT, 'allocation-schema-identity')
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
        need(next(validator.iter_errors(value), None) is None, 'allocation-schema')


def source_bytes(sources, pending_history):
    need(type(pending_history) in (list, tuple) and len(pending_history) == 1, 'allocation-pending-history')
    raw = p.source_bytes(sources)
    raw['pending'] = common.canonical_json(pending_history[0])
    return raw


class Model(s.Model):
    """One inherited BP04 owner, with allocation in its existing lifecycle slot."""
    def __init__(self, sources, pending_history, inputs, history=None):
        source_bytes(sources, pending_history)  # Eight raw segments before copies/replay.
        prefix = sources['workspace']['history']
        if history is None:
            history = prefix
        need(type(history) in (list, tuple) and 2 <= len(history) <= 3, 'allocation-history-limit')
        for event in history:
            common.canonical_json(event)
        need([common.canonical_json(event) for event in history[:2]] ==
             [common.canonical_json(event) for event in prefix], 'allocation-history-prefix')
        common.canonical_json(inputs)
        need(inputs == contract_inputs(), 'allocation-contract-inputs')
        self.allocation_schemas = Schemas()
        self._pending_sources = copy.deepcopy(sources)
        self._pending_history = copy.deepcopy(list(pending_history))
        self._allocation_inputs = copy.deepcopy(inputs)
        self._lease = self._holder_binding = None
        # Reuse original namespace/plan transitions, state and publication claims.
        super().__init__(sources['workspace']['producer'], s.contract_inputs(), history[:2])
        self._joint_pending()
        for event in history[2:]:
            before = len(self._history)
            self.allocate(event)
            need(len(self._history) == before+1, 'allocation-duplicate-history')

    def _view(self):
        return {name: value for name, value in self.__dict__.items()
                if name not in ('schemas', 'allocation_schemas', '_sealed')}

    def _check_view(self, view):
        need(EXTRA <= set(view), 'allocation-owned-fields')
        need(type(view['_pending_history']) is list, 'allocation-owned-pending-history')
        history = view['_history']
        need(type(history) is list and len(history) <= 3, 'allocation-owned-history')
        legacy = {name: value for name, value in view.items() if name not in EXTRA}
        legacy['_history'] = history[:2]
        result = s.Model._check_view(self, legacy)
        # Base primitive checks retain their original two-event budget. The new
        # event and fixed pending source have independent unchanged native limits.
        result['_history'] = [common.canonical_json(event) for event in history]
        result['_pending_sources'] = source_bytes(view['_pending_sources'], view['_pending_history'])
        for name in EXTRA-{'_pending_sources', '_pending_history'}:
            result[name] = common.canonical_json(view[name])
        return result

    def allocation_basis(self):
        self._integrity()
        return {name: 'sha256:'+hashlib.sha256(raw).hexdigest()
                for name, raw in source_bytes(self._pending_sources, self._pending_history).items()}

    def _joint_pending(self):
        self._integrity()
        sources = self._pending_sources
        workspace = sources['workspace']
        need(all(common.canonical_json(self._producer[name]) == common.canonical_json(workspace['producer'][name])
                 for name in ('seed', 'fork')) and
             [common.canonical_json(event) for event in self._history[:2]] ==
             [common.canonical_json(event) for event in workspace['history']], 'allocation-bp04-source')
        owner = p.Model(sources, p.contract_inputs(), self._pending_history)
        ref = owner.current()
        need(ref is not None and owner.key() == self._key, 'allocation-pending-key')
        payload = owner.resolve(ref)
        bounds = payload['bounds']
        need(bounds['scope'] == self._current['ref'] and bounds['workspace'] == self._workspace
             and bounds['resource'] == self._current['payload']['resource'], 'allocation-pending-scope')
        return ref, payload

    def lease(self):
        self._integrity()
        return copy.deepcopy(self._lease)

    def holder_binding(self):
        self._integrity()
        return copy.deepcopy(self._holder_binding)

    def resolve(self, ref):
        self._integrity()
        self.schemas.native.check(ref, 'ref')
        rows = [claim['result']['record'] for claim in self._claims.values()]
        rows += [row for row in (self._lease, self._holder_binding) if row is not None]
        for row in rows:
            if row['ref'] == ref:
                return copy.deepcopy(row['payload'])
        need(False, 'allocation-unowned-reference')

    def _decision(self, record, kind, identity):
        ref = record['ref']
        self.schemas.native.check(ref, 'ref')
        need(ref['kind'] == kind and ref['id'] == identity and int(ref['revision']) >= 1
             and c.record(kind, identity, record['payload'], ref['revision']) == record,
             'allocation-authorization-record')
        return record['payload']

    def allocate(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'allocation-fault')
        self.allocation_schemas.check(event)
        q = event['request']
        pending_ref, pending = self._joint_pending()
        bounds = pending['bounds']
        need(q['pending'] == pending_ref and q['expected'] == bounds['bp04_predecessor']
             and all(q[name] == bounds[name] for name in ('scope', 'resource', 'holder', 'holder_policy')),
             'allocation-pending-bounds')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        digest = command_digest(q)
        basis = self.allocation_basis()
        authorization = self._decision(event['authorization'], 'workspace-allocation-authorization',
                                       authorization_id(self._key))
        expected = dict(issuer='BP03-Authorization', key=self._key, command=digest,
                        source_basis=basis, current=True, allowed=True)
        need(authorization == expected, 'allocation-authorization-denied')
        holder = self._decision(event['holder_authorization'], 'workspace-holder-authorization',
                                holder_authorization_id(self._key))
        credential = holder['credential']
        self.schemas.native.check(credential, 'ref')
        need(credential['kind'] == 'holder-credential' and int(credential['revision']) >= 1,
             'allocation-holder-credential')
        need(int(bounds['holder']['revision']) >= 1 and int(bounds['holder_policy']['revision']) >= 1,
             'allocation-holder-policy-version')
        need(holder == dict(expected, bounds=bounds, credential=credential, authenticated=True),
             'allocation-holder-denied')
        old = self._claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == digest, 'allocation-idempotency-conflict')
            return copy.deepcopy(dict(old['result'], historical=True))
        need(self._lifecycle is not None and self._lifecycle['ref'] == q['expected']
             and self._lifecycle['payload']['state'] == 'planned'
             and self._lifecycle['payload']['lease'] is None
             and self._lifecycle['ref']['revision'] == '1'
             and self._lease is None and self._holder_binding is None, 'allocation-not-planned-current')
        shared = dict(version=VERSION, issuer=OWNER, key=self._key, scope=q['scope'], pending=pending_ref,
                      previous=q['expected'], source_basis=basis, command=digest)
        holder_auth = event['holder_authorization']['ref']
        authorization_ref = event['authorization']['ref']
        binding = c.record('workspace-holder-binding', c.digest([VERSION, 'binding', self._key]),
                           dict(shared, bounds=bounds, credential=credential,
                                holder_authorization=holder_auth, lease_generation='1', fencing_token='1'))
        lease = c.record('workspace-write-lease', c.digest([VERSION, 'lease', self._key]),
                         dict(shared, state='positive', generation='1', fencing_token='1', bounds=bounds,
                              merge=pending['merge'], holder_binding=binding['ref'],
                              authorization=authorization_ref, holder_authorization=holder_auth))
        payload = dict(shared, inputs=self._allocation_inputs, scope_inputs=self._inputs,
                       generation=2, state='allocated', lease=lease['ref'], holder_binding=binding['ref'],
                       authorization=authorization_ref, holder_authorization=holder_auth,
                       publication=q['idempotency'], orphan_obligation=True)
        row = c.record('workspace-resource-lifecycle', self._lifecycle['ref']['id'], payload, revision='2')
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', self._key, q['idempotency']]),
                               dict(issuer=OWNER, source=row['ref'], command=digest, state='not-sent'))
        result = dict(record=row, lease=lease, holder_binding=binding, publication=publication,
                      current=row['ref'], key=self._key, historical=False, workspace_applied=False, grants=GRANTS)
        self.allocation_schemas.check(result, 'result')
        staged = copy.deepcopy(self._view())
        staged.update(_lifecycle=row, _lease=lease, _holder_binding=binding, _publication=publication)
        staged['_claims'][q['idempotency']] = dict(digest=digest, result=result)
        staged['_history'].append(copy.deepcopy(event))
        self._check_view(staged)
        if fault == 'before-commit':
            raise s.SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise s.SimulatedCrash(True)
        return copy.deepcopy(result)
