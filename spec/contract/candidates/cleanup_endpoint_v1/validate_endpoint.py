#!/usr/bin/env python3
"""One protected serial endpoint fixture; local acceptance is not a physical effect."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT139 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

d = launcher.dispatch()
r, v, p, c, common, need = d.r, d.v, d.p, d.c, d.common, d.need
ERRORS, SimulatedCrash = d.ERRORS, d.SimulatedCrash
VERSION, OWNER = 'ct139.cleanup-endpoint-acceptance.v1', 'protected-cleanup-endpoint-model'
ROOT = Path(__file__).resolve().parent
ACCEPT, FENCE = 'accept-cleanup-at-endpoint', 'install-cleanup-endpoint-fence'
READS = {'admission', 'resource_basis', 'dispatch'}
FIELDS = {'_source', '_inputs', '_source_digest', '_key', '_attempt', '_admission', '_endpoint',
          '_watermark', '_history', '_accepted', '_fence', '_bindings'}
ROLE_PREDICATES = dict(effect=(*r.ADMISSION_PREDICATES['effect'], 'endpoint_acceptance'),
    identity=(*r.ADMISSION_PREDICATES['identity'], 'endpoint_authenticated', 'complete_endpoint_coverage'),
    route=r.ADMISSION_PREDICATES['route'],
    fence=('current_resource', 'endpoint', 'scope', 'monotonic', 'complete_endpoint_coverage', 'installation_policy'))
ENTRY_LIMIT = 5 * 1048576


def contract_inputs():
    hashes = {n: hashlib.sha256(launcher.subject_bytes(ROOT/n)).hexdigest()
              for n in ('run.py', 'pins.py', 'validate_endpoint.py')}
    return dict(revision='ct139-unissued-cleanup-endpoint-acceptance-v1', digest=c.digest(hashes),
                blueprint=launcher.REVISION, native_inputs=c.digest(launcher.pins.FILES))


def check_source():
    launcher.blueprint_check()
    d.check_source()


def source_bytes(source):
    need(type(source) is dict and set(source) == {'source', 'inputs', 'history'}, 'endpoint-source')
    return dict(source=d.source_bytes(source['source']), inputs=common.canonical_json(source['inputs']),
                history=d.history_bytes(source['history']))


def dispatch_history_digest(history):
    hashes = []
    for parts in d.history_bytes(history):
        hashes.append({k: ([hashlib.sha256(raw).hexdigest() for raw in value] if k == 'resource_history'
                          else hashlib.sha256(value).hexdigest()) for k, value in parts.items()})
    return c.digest(hashes)


def history_bytes(history):
    need(type(history) in (list, tuple) and len(history) <= 2, 'endpoint-history-limit')
    parts, counts = [], {ACCEPT: 0, FENCE: 0}
    for entry in history:
        need(type(entry) is dict and set(entry) == {'event', 'dispatch_history', 'resource_history', 'reads', 'read', 'result'},
             'endpoint-history-entry')
        need(type(entry['event']) is dict and type(entry['event'].get('request')) is dict and
             type(entry['event']['request'].get('operation')) is str and
             entry['event']['request']['operation'] in counts, 'endpoint-history-operation')
        counts[entry['event']['request']['operation']] += 1
        need(type(entry['reads']) is dict and set(entry['reads']) == READS, 'endpoint-history-reads')
        local = [common.canonical_json(entry[k]) for k in ('event', 'read', 'result')]
        local += [common.canonical_json(entry['reads'][k]) for k in sorted(READS)]
        foreign = d.history_bytes(entry['dispatch_history'])
        resource = r.history_bytes(entry['resource_history'])
        size = sum(map(len, local)) + sum(map(len, resource))
        for row in foreign:
            size += sum(len(value) if k != 'resource_history' else sum(map(len, value)) for k, value in row.items())
        need(size <= ENTRY_LIMIT, 'endpoint-history-bytes')
        parts.append(dict(local=local, dispatch=foreign, resource=resource))
    need(all(n <= 1 for n in counts.values()), 'endpoint-history-count')
    return parts


class Model:
    """A distinct endpoint serialization point; no Resource or Dispatch fact writer."""
    def __init__(self, source, inputs, history=()):
        source_bytes(source); history_bytes(history)
        need(p.same_state(inputs, contract_inputs()), 'endpoint-inputs')
        dispatch = d.Model(copy.deepcopy(source['source']), copy.deepcopy(source['inputs']), copy.deepcopy(source['history']))
        need(len(dispatch.history()) == 1 and dispatch._claim is not None, 'endpoint-initial-dispatch-claim')
        original = dispatch.observation_basis()
        proposal = original['basis']['proposal']
        self._source, self._inputs = copy.deepcopy(source), copy.deepcopy(inputs)
        self._source_digest = c.digest([dispatch._source_digest, source['inputs'], dispatch_history_digest(source['history'])])
        self._key, self._attempt = dispatch._key, original['attempt']
        self._admission, self._endpoint = original['basis']['admission'], proposal['selection']['endpoint']
        self._watermark = {k: proposal['resource'][k] for k in ('generation', 'fencing_token')}
        self._history, self._accepted, self._fence, self._bindings = [], None, None, {}
        self._seal()
        for entry in history:
            actual_dispatch = d.Model(copy.deepcopy(source['source']), copy.deepcopy(source['inputs']), copy.deepcopy(entry['dispatch_history']))
            native = source['source']
            resource = r.Model(copy.deepcopy(native['inbox']), copy.deepcopy(native['inputs']), copy.deepcopy(entry['resource_history']))
            before = len(self._history)
            result = self.apply(entry['event'], actual_dispatch, resource, entry['reads'], entry['read'])
            need(len(self._history) == before+1 and p.same_state(result, entry['result']), 'endpoint-history-outcome')

    def _view(self):
        return {k: value for k, value in self.__dict__.items() if k != '_sealed'}

    def _check_view(self, view):
        need(set(view) == FIELDS and type(view['_history']) is list and type(view['_bindings']) is dict, 'endpoint-state-fields')
        values = dict(source=source_bytes(view['_source']), history=history_bytes(view['_history']))
        for k in FIELDS-{'_source', '_history'}:
            values[k] = common.canonical_json(view[k])
        return values

    def _seal(self):
        self._check_view(self._view())
        self._sealed = copy.deepcopy(self._view())

    def _integrity(self):
        need(self._check_view(self._view()) == self._check_view(self._sealed), 'endpoint-state-integrity')

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._view())

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def _joint(self, dispatch, resource, reads):
        self._integrity()
        need(type(dispatch) is d.Model and type(reads) is dict and set(reads) == READS, 'endpoint-dispatch-owner-reads')
        dispatch._integrity()
        need(p.same_state(dispatch._source, self._source['source']) and p.same_state(dispatch._inputs, self._source['inputs']) and
             p.same_state(dispatch._key, self._key), 'endpoint-dispatch-source')
        history = dispatch.history()
        need(p.same_state(history[:len(self._source['history'])], self._source['history']), 'endpoint-dispatch-prefix')
        basis = dispatch.reconciliation_basis(resource, reads['admission'], reads['resource_basis'], reads['dispatch'])
        need(p.same_state(basis['attempt'], self._attempt) and p.same_state(basis['original']['admission'], self._admission) and
             p.same_state(basis['original']['proposal']['selection']['endpoint'], self._endpoint), 'endpoint-original-binding')
        return basis, history, resource.history()

    def basis(self, dispatch, resource, reads):
        """Preparation only; the three native read purposes are independently enforced."""
        return self._joint(dispatch, resource, reads)[0]

    def authority_payload(self, basis, role):
        """Expected independently authenticated fixture inputs; never an authority issuer."""
        self._integrity()
        need(type(role) is str and role in ROLE_PREDICATES, 'endpoint-source-role')
        proposal = basis['original']['proposal']
        return copy.deepcopy(dict(version=VERSION, issuer='BP02-CapabilityProvider' if role == 'route' else 'BP03-Authorization',
            purpose='cleanup-endpoint-'+role, source=self._source_digest, inputs=self._inputs, key=self._key,
            admission=self._admission, attempt=self._attempt, binding=basis['original']['binding'], basis=c.digest(basis),
            actor=proposal['selection']['actor'], endpoint=self._endpoint, bounds=proposal['bounds'],
            route=proposal['selection']['route'], current_resource=basis['resource']['current'],
            generation=basis['resource']['generation'], fencing_token=basis['resource']['fencing_token'],
            predicates={name: True for name in ROLE_PREDICATES[role]}, current=True, allowed=True))

    def command_payload(self, request):
        self._integrity()
        return copy.deepcopy(dict(version=VERSION, issuer='BP03-Authorization', source=self._source_digest, inputs=self._inputs,
            key=self._key, endpoint=self._endpoint, command=c.digest([VERSION, request]),
            predicates={name: True for name in ('actor', 'scope', 'command', 'policy')}, current=True, allowed=True))

    def read_payload(self, body):
        payload = self.command_payload(body)
        payload.update(command=c.digest([VERSION, 'read', body]), watermark=copy.deepcopy(self._watermark),
            accepted=copy.deepcopy(self._accepted), fence=copy.deepcopy(self._fence),
            predicates={name: True for name in r.READ_PREDICATES})
        return payload

    def _guard(self, row, expected):
        v.record_check(row, 'cleanup-endpoint-authorization', c.digest([VERSION, expected]))
        need(p.same_state(row['payload'], expected), 'endpoint-authorization-denied')

    def apply(self, event, dispatch, resource, reads, read, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'endpoint-fault')
        common.canonical_json(event)
        need(type(event) is dict and set(event) == {'request', 'authorization'}, 'endpoint-event')
        q = event['request']
        need(type(q) is dict and type(q.get('operation')) is str and q['operation'] in (ACCEPT, FENCE), 'endpoint-operation')
        roles = ('effect', 'identity', 'route') if q['operation'] == ACCEPT else ('fence',)
        names = {role: role+'_source' for role in roles}
        need(set(q) == {'operation', 'idempotency', 'basis', *names.values()}, 'endpoint-request')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        self._guard(event['authorization'], self.command_payload(q)); self._guard(read, self.read_payload(event))
        basis, dispatch_history, resource_history = self._joint(dispatch, resource, reads)
        old = self._accepted if q['operation'] == ACCEPT else self._fence
        if old is not None:
            need(q['idempotency'] == old['identity'] and c.digest(event) == old['digest'], 'endpoint-second-or-conflict')
            return copy.deepcopy(dict(self._history[old['index']]['result'], historical=True, fresh=False))
        need(all(row['event']['request']['idempotency'] != q['idempotency'] for row in self._history), 'endpoint-identity-conflict')
        need(p.same_state(q['basis'], basis), 'endpoint-owned-current-basis')
        sources = {}
        for role, name in names.items():
            expected = self.authority_payload(basis, role)
            v.record_check(q[name], 'cleanup-endpoint-'+role+'-authorization', c.digest([VERSION, role, expected]))
            need(p.same_state(q[name]['payload'], expected), 'endpoint-source-denied')
            sources[role] = q[name]['ref']
        current = basis['resource']
        watermark = {k: current[k] for k in ('generation', 'fencing_token')}
        if q['operation'] == ACCEPT:
            original = basis['original']
            need(basis['original_owner_cut_matches'] is True and p.same_state(current['current'], original['resource']) and
                 not basis['dispatch']['observations'] and basis['dispatch']['resolution'] is None,
                 'endpoint-current-eligibility')
            need(p.same_state(watermark, {k: original['proposal']['resource'][k] for k in watermark}) and
                 int(watermark['fencing_token']) >= int(self._watermark['fencing_token']) and
                 int(watermark['generation']) >= int(self._watermark['generation']), 'endpoint-stale-fence')
        else:
            need(int(watermark['fencing_token']) > int(self._watermark['fencing_token']) and
                 int(watermark['generation']) >= int(self._watermark['generation']), 'endpoint-fence-not-advanced')
        row = c.record('cleanup-endpoint-acceptance' if q['operation'] == ACCEPT else 'cleanup-endpoint-fence',
            c.digest([VERSION, q['operation'], self._key, self._admission, self._endpoint]),
            dict(version=VERSION, issuer=OWNER, key=self._key, admission=self._admission, attempt=self._attempt,
                endpoint=self._endpoint, binding=basis['original']['binding'], basis=c.digest(basis),
                command=c.digest(basis['original']['proposal']['command']), watermark=watermark,
                original_fence={k: basis['original']['proposal']['resource'][k] for k in watermark},
                sources=sources, authorization=event['authorization']['ref'], modeled_only=True,
                state='in-flight' if q['operation'] == ACCEPT else 'local-watermark', effect='unknown'))
        intent = c.record('publication-intent', c.digest([VERSION, 'publication', row['ref']]),
            dict(issuer=OWNER, source=row['ref'], state='not-sent'))
        result = dict(record=row, publication=intent, historical=False, fresh=True, modeled_only=True,
            globally_atomic=False, call_proven=False, physical_acceptance=False, physical_cleanup=False,
            physical_fenced=False, dispatch_allowed=False, retry_allowed=False, reuse_allowed=False,
            orphan_obligation_retained=True, grants=copy.deepcopy(r.m.NO_GRANTS))
        staged = copy.deepcopy(self._view())
        staged['_accepted' if q['operation'] == ACCEPT else '_fence'] = dict(identity=q['idempotency'], digest=c.digest(event),
            ref=row['ref'], index=len(self._history))
        staged['_watermark'] = watermark
        r.u.w.e.Machine._bind_references([event['authorization']['ref'], read['ref'], *sources.values(), row['ref'], intent['ref']], staged['_bindings'])
        staged['_history'].append(dict(event=copy.deepcopy(event), dispatch_history=dispatch_history, resource_history=resource_history,
            reads=copy.deepcopy(reads), read=copy.deepcopy(read), result=copy.deepcopy(result)))
        self._check_view(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged)); self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)
        return copy.deepcopy(result)

    def knowledge(self, read):
        self._guard(read, self.read_payload(dict(operation='read-cleanup-endpoint-current', version=VERSION)))
        return copy.deepcopy(dict(accepted=self._accepted, fence=self._fence, watermark=self._watermark,
            modeled_only=True, effect='unknown', physical_acceptance=False, physical_cleanup=False, physical_fenced=False,
            retry_allowed=False, reuse_allowed=False, grants=r.m.NO_GRANTS))
