#!/usr/bin/env python3
"""One distinct Dispatch Reliability journal; conservative knowledge, no transport."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT138 verified launcher')
import copy
import hashlib
import re
from pathlib import Path
import run as launcher

r = launcher.resource()
v, p, c, common, need = r.v, r.p, r.c, r.common, r.need
OWNER = 'BP04-DispatchReliability'
VERSION = 'ct138.cleanup-reconciliation-basis.v1'
ROOT = Path(__file__).resolve().parent
ERRORS, SimulatedCrash = r.ERRORS, r.SimulatedCrash
ROLE_PREDICATES = copy.deepcopy(r.ADMISSION_PREDICATES)
COMMAND_PREDICATES = (*r.CLEANUP_PREDICATES, 'admission', 'dispatch_policy')
FIELDS = {'_source', '_inputs', '_key', '_admission', '_source_digest', '_history', '_claim', '_bindings', '_publication', '_observations', '_resolution', '_knowledge_claims'}
REQUEST_FIELDS = {'operation', 'idempotency', 'basis', 'effect_authorization', 'identity_source', 'route_source'}
OBSERVE_FIELDS = {'operation', 'idempotency', 'attempt', 'observation', 'source_authorization'}
RECONCILE_FIELDS = {'operation', 'idempotency', 'attempt', 'observations', 'outcome'}
KNOWLEDGE_PREDICATES = ('collection', 'source', 'handling', 'policy', 'scope', 'dispatch_knowledge', 'no_effect')
OBSERVATION_VALUES = {'transport': ('response-lost', 'acknowledged'),
                      'endpoint-report': ('accepted',),
                      'technical-outcome': ('succeeded', 'failed', 'cancelled', 'unknown')}
ENTRY_LIMIT = 1048576


def contract_inputs():
    hashes = {n: hashlib.sha256(launcher.subject_bytes(ROOT/n)).hexdigest()
              for n in ('run.py', 'pins.py', 'validate_dispatch.py')}
    return dict(revision='ct138-unissued-cleanup-reconciliation-basis-v1', digest=c.digest(hashes),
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
    need(type(history) in (list, tuple) and len(history) <= 4, 'cleanup-dispatch-history-limit')
    result = []
    for entry in history:
        need(type(entry) is dict and set(entry) == {'event', 'resource_history', 'resource_read', 'read', 'result'},
             'cleanup-dispatch-history-entry')
        need(type(entry['event']) is dict and type(entry['event'].get('request')) is dict,
             'cleanup-dispatch-history-event')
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
        self._observations, self._resolution, self._knowledge_claims = [], None, {}
        # Foreign raw facts retain their original owners' reference namespaces.
        r.u.w.e.Machine._bind_references(self._admission['ref'], self._bindings)
        self._seal()
        for entry in history:
            current = r.Model(copy.deepcopy(source['inbox']), copy.deepcopy(source['inputs']),
                              copy.deepcopy(entry['resource_history']))
            before = len(self._history)
            operation = entry['event'].get('request', {}).get('operation')
            methods = {'claim-cleanup-dispatch': self.claim, 'observe-cleanup-dispatch': self.observe,
                       'reconcile-cleanup-dispatch': self.reconcile}
            need(type(operation) is str and operation in methods, 'cleanup-dispatch-history-operation')
            result = methods[operation](entry['event'], current, entry['resource_read'], entry['read'])
            need(len(self._history) == before+1 and p.same_state(result, entry['result']),
                 'cleanup-dispatch-history-outcome')

    def _view(self):
        return {k: value for k, value in self.__dict__.items() if k != '_sealed'}

    def _check_view(self, view):
        need(set(view) == FIELDS and type(view['_history']) is list and type(view['_bindings']) is dict and
             type(view['_observations']) is list and len(view['_observations']) <= 2 and
             type(view['_knowledge_claims']) is dict and len(view['_knowledge_claims']) <= 3,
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
                    predicates={name: True for name in (COMMAND_PREDICATES if
                        request.get('operation') == 'claim-cleanup-dispatch' else KNOWLEDGE_PREDICATES)},
                    current=True, allowed=True))

    def read_payload(self, query):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', command=c.digest([VERSION, 'read', query]),
                    source=self._source_digest, inputs=self._inputs, key=self._key, claim=self._claim, knowledge=self._cut(),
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
        return self._commit(staged, event, resource_history, resource_read, read, result, fault)

    def _commit(self, staged, event, resource_history, resource_read, read, result, fault):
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

    def _cut(self):
        return dict(observations=[row['ref'] for row in self._observations],
                    resolution=None if self._resolution is None else self._resolution['ref'])

    def observation_basis(self):
        self._integrity()
        need(self._claim is not None, 'cleanup-dispatch-unclaimed')
        attempt = self._history[0]['result']['record']
        return copy.deepcopy(dict(attempt=attempt['ref'], basis=attempt['payload']['basis']))

    def source_payload(self, observation):
        """Expected protected collection proof only; no real producer/authenticator."""
        owned = self.observation_basis()
        return copy.deepcopy(dict(issuer='BP03-Authorization', purpose='cleanup-dispatch-observation',
                    version=VERSION, key=self._key, inputs=self._inputs, source=self._source_digest,
                    attempt=owned['attempt'], basis=c.digest(owned['basis']),
                    producer=observation['payload']['source'], policy=observation['payload']['policy'],
                    observation=observation['ref'], content=c.digest(observation),
                    predicates={name: True for name in ('source', 'authenticated', 'handling', 'policy',
                                                       'scope', 'credential', 'collection')},
                    current=True, allowed=True))

    def _knowledge_prepare(self, event, resource, resource_read, read, fault, fields, operation):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'cleanup-dispatch-fault')
        common.canonical_json(event)
        need(type(event) is dict and set(event) == {'request', 'authorization'}, 'cleanup-dispatch-event')
        q = event['request']
        need(type(q) is dict and set(q) == fields and q['operation'] == operation, 'cleanup-dispatch-knowledge-request')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        self._guard(event['authorization'], self.command_payload(q), 'command')
        self._guard(read, self.read_payload(event), 'read')
        _, history = self._joint(resource, resource_read)
        need(self._claim is not None and p.same_state(q['attempt'], self._claim['ref']), 'cleanup-dispatch-knowledge-attempt')
        old = self._knowledge_claims.get(q['idempotency'])
        if old is not None:
            need(c.digest(event) == old['digest'], 'cleanup-dispatch-knowledge-replay-conflict')
            return q, history, copy.deepcopy(dict(self._history[old['index']]['result'], historical=True, fresh=False))
        need(q['idempotency'] != self._claim['identity'], 'cleanup-dispatch-knowledge-identity-conflict')
        return q, history, None

    def _knowledge_commit(self, event, history, resource_read, read, record, fault, **updates):
        publication = c.record('publication-intent', c.digest([VERSION, 'publication', record['ref']]),
                               dict(issuer=OWNER, source=record['ref'], attempt=self._claim['ref'], state='not-sent'))
        result = dict(record=record, publication=publication, historical=False, fresh=True,
                      dispatch_allowed=False, retry_allowed=False, call_proven=False, non_dispatch_proven=False,
                      physical_cleanup=False, physical_fenced=False, reuse_allowed=False,
                      orphan_obligation_retained=True, grants=copy.deepcopy(r.m.NO_GRANTS))
        staged = copy.deepcopy(self._view()); staged.update(copy.deepcopy(updates), _publication=copy.deepcopy(publication))
        staged['_knowledge_claims'][event['request']['idempotency']] = dict(digest=c.digest(event), index=len(self._history))
        refs = [event['authorization'], read, record['ref'], publication]
        if event['request']['operation'] == 'observe-cleanup-dispatch':
            refs += [event['request']['source_authorization'], record['payload']['source'], record['payload']['policy']]
        r.u.w.e.Machine._bind_references(refs, staged['_bindings'])
        return self._commit(staged, event, history, resource_read, read, result, fault)

    def observe(self, event, resource, resource_read, read, fault=None):
        q, history, old = self._knowledge_prepare(event, resource, resource_read, read, fault,
                                                 OBSERVE_FIELDS, 'observe-cleanup-dispatch')
        if old is not None:
            return old
        row = q['observation']
        need(type(row) is dict and set(row) == {'ref', 'payload'} and type(row['payload']) is dict,
             'cleanup-dispatch-observation-shape')
        body = row['payload']
        need(set(body) == {'issuer', 'attempt', 'basis', 'source', 'policy', 'sequence', 'raw_digest', 'kind', 'value'},
             'cleanup-dispatch-observation-fields')
        owned = self.observation_basis()
        need(body['issuer'] == 'protected-cleanup-observer' and p.same_state(body['attempt'], owned['attempt']) and
             p.same_state(body['basis'], owned['basis']), 'cleanup-dispatch-observation-bounds')
        for name, kind in (('source', 'cleanup-dispatch-producer'), ('policy', 'cleanup-dispatch-observation-policy')):
            p.Schemas().check(body[name], 'ref')
            need(body[name]['kind'] == kind, 'cleanup-dispatch-observation-source-kind')
        need(type(body['sequence']) is str and re.fullmatch('[1-9][0-9]{0,5}', body['sequence']) is not None and
             type(body['raw_digest']) is str and re.fullmatch('sha256:[0-9a-f]{64}', body['raw_digest']) is not None and
             type(body['kind']) is str and body['kind'] in OBSERVATION_VALUES and
             type(body['value']) is str and body['value'] in OBSERVATION_VALUES[body['kind']],
             'cleanup-dispatch-observation-value')
        identity = c.digest([VERSION, owned['attempt'], body['source'], body['sequence']])
        v.record_check(row, 'cleanup-dispatch-observation', identity)
        need(row['ref']['revision'] == '1', 'cleanup-dispatch-observation-immutable')
        expected = self.source_payload(row)
        v.record_check(q['source_authorization'], 'cleanup-dispatch-source-authorization', c.digest([VERSION, 'source', expected]))
        need(p.same_state(q['source_authorization']['payload'], expected), 'cleanup-dispatch-collection-denied')
        need(len(self._observations) < 2 and not any(p.same_state(row['ref'], prior['ref']) for prior in self._observations),
             'cleanup-dispatch-observation-duplicate-or-limit')
        return self._knowledge_commit(event, history, resource_read, read, row, fault,
                                      _observations=self._observations+[row])

    def reconcile(self, event, resource, resource_read, read, fault=None):
        q, history, old = self._knowledge_prepare(event, resource, resource_read, read, fault,
                                                 RECONCILE_FIELDS, 'reconcile-cleanup-dispatch')
        if old is not None:
            return old
        cut = self._cut()['observations']
        need(self._resolution is None and cut and p.same_state(q['observations'], cut), 'cleanup-dispatch-resolution-cut')
        values = {row['payload']['value'] for row in self._observations if row['payload']['kind'] == 'technical-outcome'}
        expected = next(iter(values)) if len(values) == 1 and 'unknown' not in values else 'unknown'
        need(type(q['outcome']) is str and q['outcome'] == expected, 'cleanup-dispatch-resolution-outcome')
        owned = self.observation_basis()
        row = c.record('cleanup-dispatch-normalized-outcome', c.digest([VERSION, 'outcome', self._claim['ref']]),
                       dict(version=VERSION, issuer=OWNER, attempt=owned['attempt'], basis=owned['basis'],
                            previous=self._claim['ref'], observations=cut, outcome=expected,
                            disposition='possibly-dispatched' if expected == 'unknown' else 'dispatched',
                            authorization=event['authorization']['ref']))
        return self._knowledge_commit(event, history, resource_read, read, row, fault, _resolution=row)

    def current_knowledge(self, read):
        self._guard(read, self.read_payload(dict(operation='read-cleanup-dispatch-current', version=VERSION)), 'read')
        return self._current_knowledge()

    def _current_knowledge(self):
        if self._claim is None:
            return None
        cut = self._cut()['observations']
        covered = self._resolution is not None and p.same_state(cut, self._resolution['payload']['observations'])
        return copy.deepcopy(dict(attempt=self._history[0]['result']['record'], observations=self._observations,
                    resolution=self._resolution, cut_unreconciled=not covered,
                    outcome=self._resolution['payload']['outcome'] if covered else 'unknown',
                    disposition=self._resolution['payload']['disposition'] if covered else 'possibly-dispatched',
                    dispatch_allowed=False, retry_allowed=False,
                    call_proven=False, non_dispatch_proven=False, physical_cleanup=False, physical_fenced=False,
                    reuse_allowed=False, orphan_obligation_retained=True, grants=r.m.NO_GRANTS))

    def reconciliation_read_payload(self, admission_read, resource_basis_read):
        """Expected own read assertion bytes, not a BP03 authorization issuer."""
        return self.read_payload(dict(operation='read-cleanup-reconciliation-basis', version=VERSION,
                    admission_read=c.digest(admission_read), resource_basis_read=c.digest(resource_basis_read)))

    def reconciliation_basis(self, resource, admission_read, resource_basis_read, read):
        self._guard(read, self.reconciliation_read_payload(admission_read, resource_basis_read), 'read')
        need(self._claim is not None, 'cleanup-reconciliation-unclaimed')
        admission, history = self._joint(resource, admission_read)
        prepared = resource.cleanup_dispatch_basis(resource_basis_read)
        native, original = prepared['basis'], self.observation_basis()['basis']
        need(p.same_state(native['key'], self._key) and
             p.same_state(native['start']['attempt']['ref'], original['proposal']['attempt']) and
             p.same_state(native['command'], original['proposal']['command']), 'cleanup-reconciliation-source-binding')
        dispatch = self._current_knowledge()
        knowledge, lease = native['knowledge'], native['resource']['lease']['payload']
        view = dict(version=VERSION, key=self._key, source=self._source_digest, inputs=self._inputs,
                    attempt=self._claim['ref'], original=original,
                    original_owner_cut_matches=admission['owner_cut_matches'],
                    dispatch=dict(observations=[row['ref'] for row in dispatch['observations']],
                        resolution=None if dispatch['resolution'] is None else dispatch['resolution']['ref'],
                        outcome=dispatch['outcome'], disposition=dispatch['disposition'],
                        cut_unreconciled=dispatch['cut_unreconciled']),
                    resource=dict(source=native['source'], inputs=native['inputs'],
                        history=resource_history_digest(history), basis_digest=prepared['digest'],
                        current={name: row['ref'] for name, row in native['resource'].items()},
                        generation=lease['generation'], fencing_token=lease['fencing_token'],
                        use=native['use']['ref'], use_obligation=native['use_obligation']['ref'],
                        cleanup_obligation=knowledge['obligation']['ref'],
                        observations=[row['ref'] for row in knowledge['observations']],
                        resolution=None if knowledge['resolution'] is None else knowledge['resolution']['ref'],
                        outcome=knowledge['outcome'], cut_unreconciled=knowledge['cut_unreconciled']),
                    read_authorizations=dict(dispatch=read['ref'], admission=admission_read['ref'],
                                             resource_basis=resource_basis_read['ref']),
                    preparation_only=True, globally_atomic=False, reconciliation_allowed=False,
                    dispatch_allowed=False, retry_allowed=False, call_proven=False, non_dispatch_proven=False,
                    physical_cleanup=False, physical_fenced=False, reuse_allowed=False,
                    orphan_obligation_retained=True, grants=r.m.NO_GRANTS)
        common.canonical_json(view)
        return copy.deepcopy(view)
