#!/usr/bin/env python3
"""One distinct Dispatch Reliability journal; conservative knowledge, no transport."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT136 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

r = launcher.resource()
v, p, c, common, need = r.v, r.p, r.c, r.common, r.need
OWNER = 'BP04-DispatchReliability'
VERSION = 'ct136.cleanup-dispatch-attempt.v1'
ROOT = Path(__file__).resolve().parent
ERRORS, SimulatedCrash = r.ERRORS, r.SimulatedCrash
ROLE_PREDICATES = copy.deepcopy(r.ADMISSION_PREDICATES)
COMMAND_PREDICATES = (*r.CLEANUP_PREDICATES, 'admission', 'dispatch_policy')
FIELDS = {'_source', '_inputs', '_key', '_admission', '_source_digest', '_history', '_claim', '_bindings', '_publication'}
REQUEST_FIELDS = {'operation', 'idempotency', 'basis', 'effect_authorization', 'identity_source', 'route_source'}
ENTRY_LIMIT = 1048576


def contract_inputs():
    hashes = {n: hashlib.sha256(launcher.subject_bytes(ROOT/n)).hexdigest()
              for n in ('run.py', 'pins.py', 'validate_dispatch.py')}
    return dict(revision='ct136-unissued-cleanup-dispatch-attempt-v1', digest=c.digest(hashes),
                blueprint=launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def check_source():
    launcher.blueprint_check()
    r.check_source()


def source_bytes(source):
    need(type(source) is dict and set(source) == {'inbox', 'inputs', 'history'} and
         type(source['history']) is list, 'cleanup-dispatch-source')
    return dict(inbox=v.source_bytes(source['inbox']), inputs=common.canonical_json(source['inputs']),
                history=r.history_bytes(source['history']))


def resource_history_digest(history):
    return c.digest([hashlib.sha256(raw).hexdigest() for raw in r.history_bytes(history)])


def history_bytes(history):
    need(type(history) in (list, tuple) and len(history) <= 1, 'cleanup-dispatch-history-limit')
    result = []
    for entry in history:
        need(type(entry) is dict and set(entry) == {'event', 'resource_history', 'resource_read', 'read', 'result'},
             'cleanup-dispatch-history-entry')
        parts = {k: common.canonical_json(entry[k]) for k in ('event', 'resource_read', 'read', 'result')}
        parts['resource_history'] = r.history_bytes(entry['resource_history'])
        size = sum(len(raw) for raw in parts['resource_history'])
        size += sum(len(raw) for k, raw in parts.items() if k != 'resource_history')
        need(size <= ENTRY_LIMIT, 'cleanup-dispatch-entry-limit')
        result.append(parts)
    return result


class Model:
    """One protected serial Dispatch owner per actual stable Resource/admission key."""
    def __init__(self, source, inputs, history=()):
        source_bytes(source); history_bytes(history)
        need(p.same_state(inputs, contract_inputs()), 'cleanup-dispatch-inputs')
        resource = r.Model(copy.deepcopy(source['inbox']), copy.deepcopy(source['inputs']), copy.deepcopy(source['history']))
        admissions = [entry['result']['record'] for entry in resource.history() if entry['type'] == 'admission']
        need(len(admissions) == 1, 'cleanup-dispatch-no-real-admission')
        self._source, self._inputs = copy.deepcopy(source), copy.deepcopy(inputs)
        self._key, self._admission = resource.key(), copy.deepcopy(admissions[0])
        self._source_digest = c.digest([resource.source_digest(), source['inputs'],
                                       resource_history_digest(source['history'])])
        self._history, self._claim, self._bindings, self._publication = [], None, {}, None
        # Foreign raw facts retain their original owners' reference namespaces.
        r.u.w.e.Machine._bind_references(self._admission['ref'], self._bindings)
        self._seal()
        for entry in history:
            current = r.Model(copy.deepcopy(source['inbox']), copy.deepcopy(source['inputs']),
                              copy.deepcopy(entry['resource_history']))
            before = len(self._history)
            result = self.claim(entry['event'], current, entry['resource_read'], entry['read'])
            need(len(self._history) == before+1 and p.same_state(result, entry['result']),
                 'cleanup-dispatch-history-outcome')

    def _view(self):
        return {k: value for k, value in self.__dict__.items() if k != '_sealed'}

    def _check_view(self, view):
        need(set(view) == FIELDS and type(view['_history']) is list and type(view['_bindings']) is dict,
             'cleanup-dispatch-state-fields')
        values = dict(source=source_bytes(view['_source']), history=history_bytes(view['_history']))
        for k in FIELDS-{'_source', '_history'}:
            values[k] = common.canonical_json(view[k])
        return values

    def _seal(self):
        self._check_view(self._view())
        self._sealed = copy.deepcopy(self._view())

    def _integrity(self):
        need(self._check_view(self._view()) == self._check_view(self._sealed), 'cleanup-dispatch-state-integrity')

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._view())

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def _joint(self, resource, resource_read):
        self._integrity()
        need(type(resource) is r.Model, 'cleanup-dispatch-resource-owner')
        resource._integrity()
        need(p.same_state(resource._inbox_source, self._source['inbox']) and
             p.same_state(resource._completion_inputs, self._source['inputs']) and
             p.same_state(resource.key(), self._key), 'cleanup-dispatch-resource-source')
        history = resource.history()
        need(p.same_state(history[:len(self._source['history'])], self._source['history']),
             'cleanup-dispatch-resource-prefix')
        admission = resource.cleanup_execution_admission(resource_read)
        need(admission is not None and p.same_state(admission['record'], self._admission),
             'cleanup-dispatch-resource-admission')
        return admission, history

    def basis(self, resource, resource_read):
        admission, history = self._joint(resource, resource_read)
        need(admission['owner_cut_matches'] is True, 'cleanup-dispatch-stale-admission')
        binding = next(entry['result']['record'] for entry in history if entry['type'] == 'binding')
        return copy.deepcopy(dict(version=VERSION, key=self._key, admission=admission['record']['ref'], binding=binding['ref'],
                    proposal=admission['record']['payload']['proposal'],
                    resource={name: row['ref'] for name, row in resource.resource().items()},
                    resource_history=resource_history_digest(history), resource_source=resource.source_digest(),
                    resource_inputs=resource._completion_inputs))

    def authority_payload(self, basis, role):
        """Expected independently verified fixture bytes, not a BP03/BP02 issuer."""
        self._integrity()
        need(type(role) is str and role in ROLE_PREDICATES, 'cleanup-dispatch-source-role')
        return copy.deepcopy(dict(version=VERSION, issuer='BP02-CapabilityProvider' if role == 'route' else 'BP03-Authorization',
                    purpose='cleanup-dispatch-'+role, admission=self._admission['ref'], key=self._key,
                    basis=c.digest(basis), source=self._source_digest, inputs=self._inputs,
                    predicates={name: True for name in ROLE_PREDICATES[role]}, current=True, allowed=True))

    def command_payload(self, request):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', command=c.digest([VERSION, request]),
                    source=self._source_digest, inputs=self._inputs, key=self._key,
                    predicates={name: True for name in COMMAND_PREDICATES}, current=True, allowed=True))

    def read_payload(self, query):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', command=c.digest([VERSION, 'read', query]),
                    source=self._source_digest, inputs=self._inputs, key=self._key, claim=self._claim,
                    predicates={name: True for name in r.READ_PREDICATES}, current=True, allowed=True))

    def _guard(self, row, expected, role):
        v.record_check(row, 'cleanup-dispatch-authorization', c.digest([VERSION, role, expected]))
        need(p.same_state(row['payload'], expected), 'cleanup-dispatch-'+role+'-denied')
        r.u.w.e.Machine._bind_references(row, copy.deepcopy(self._bindings))

    def claim(self, event, resource, resource_read, read, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'cleanup-dispatch-fault')
        common.canonical_json(event)
        need(type(event) is dict and set(event) == {'request', 'authorization'}, 'cleanup-dispatch-event')
        q = event['request']
        need(type(q) is dict and set(q) == REQUEST_FIELDS and q['operation'] == 'claim-cleanup-dispatch',
             'cleanup-dispatch-request')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        self._guard(event['authorization'], self.command_payload(q), 'command')
        self._guard(read, self.read_payload(event), 'read')
        _, resource_history = self._joint(resource, resource_read)
        if self._claim is not None:
            need(q['idempotency'] == self._claim['identity'] and c.digest(event) == self._claim['digest'],
                 'cleanup-dispatch-second-or-conflict')
            return copy.deepcopy(dict(self._history[0]['result'], historical=True, fresh=False))
        expected_basis = self.basis(resource, resource_read)
        need(p.same_state(q['basis'], expected_basis), 'cleanup-dispatch-owned-basis')
        sources = {}
        for role in ROLE_PREDICATES:
            name = 'effect_authorization' if role == 'effect' else role+'_source'
            expected = self.authority_payload(expected_basis, role)
            v.record_check(q[name], 'cleanup-dispatch-'+role+'-authorization', c.digest([VERSION, role, expected]))
            need(p.same_state(q[name]['payload'], expected), 'cleanup-dispatch-source-denied')
            sources[name] = q[name]['ref']
        row = c.record('workspace-cleanup-dispatch-attempt',
                       c.digest([VERSION, self._key, self._admission['ref']]),
                       dict(issuer=OWNER, basis=expected_basis, command_authorization=event['authorization']['ref'],
                            disposition='possibly-dispatched', outcome='unknown', **sources))
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', row['ref']]),
                               dict(issuer=OWNER, source=row['ref'], state='not-sent'))
        result = dict(record=row, publication=publication, historical=False, fresh=True,
                      call_proven=False, non_dispatch_proven=False, dispatch_allowed=False, retry_allowed=False,
                      physical_cleanup=False, physical_fenced=False, reuse_allowed=False,
                      orphan_obligation_retained=True, grants=copy.deepcopy(r.m.NO_GRANTS))
        staged = copy.deepcopy(self._view())
        staged.update(_claim=dict(identity=q['idempotency'], digest=c.digest(event), ref=row['ref']),
                      _publication=copy.deepcopy(publication))
        r.u.w.e.Machine._bind_references([event['authorization'], read,
                    *[q['effect_authorization' if role == 'effect' else role+'_source'] for role in ROLE_PREDICATES],
                    row['ref'], publication], staged['_bindings'])
        staged['_history'].append(dict(event=copy.deepcopy(event), resource_history=resource_history,
                                      resource_read=copy.deepcopy(resource_read), read=copy.deepcopy(read), result=copy.deepcopy(result)))
        self._check_view(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged)); self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)
        return copy.deepcopy(result)

    def knowledge(self, read):
        self._guard(read, self.read_payload(dict(operation='read-cleanup-dispatch-knowledge', version=VERSION)), 'read')
        return None if self._claim is None else copy.deepcopy(dict(self._history[0]['result'], historical=True, fresh=False))
