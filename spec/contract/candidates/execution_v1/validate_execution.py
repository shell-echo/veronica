#!/usr/bin/env python3
"""Unissued CT06 reference transitions over detached fixture facts; never permission."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT06 verified run.py bootstrap')
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
reuse = launcher.load_checked('_ct06_lineage_helpers', ROOT.parent / 'lineage_v1/validate_lineage.py', launcher.HELPER_SHA)
common, reject, Rejection = reuse.common, reuse.reject, reuse.Rejection
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource

MEMBER = '02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md'
MEMBER_SHA = '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26'
ACTIVE = ('ready', 'running', 'waiting')
REDUCED = ('suspending', 'suspended', 'stopping', 'closed')
RUN_EDGES = {
    'create-root': (('absent',), 'ready'), 'spawn': (('absent',), 'ready'),
    'activate': (('ready',), 'running'), 'await': (('running',), 'waiting'),
    'continue-wait': (('waiting',), 'running'), 'record-progress': (ACTIVE, 'same'),
    'handoff': (('running',), 'waiting'), 'request-suspend': (ACTIVE, 'suspending'),
    'confirm-suspend': (('suspending',), 'suspended'), 'resume': (('suspended',), 'ready/waiting'),
    'request-stop': (ACTIVE + ('suspending', 'suspended'), 'stopping'),
    'record-drain': (('stopping',), 'stopping'), 'close': (('stopping',), 'closed'),
}
WO_EDGES = {'create': (('absent',), 'open'), 'request-cancel': (('open', 'closing'), 'closing'),
            'begin-termination': (('open',), 'closing'), 'record-convergence': (('closing',), 'closing'),
            'close': (('closing',), 'closed')}
ISSUERS = {'admission': 'BP03', 'authorization': 'BP03', 'control': 'BP03', 'intervention': 'BP03',
           'grant': 'BP03', 'accounting': 'BP03', 'grant_contraction': 'BP03', 'accounting_contraction': 'BP03',
           'handling': 'BP03', 'capability': 'BP02', 'fencing': 'BP04', 'old_owner_fenced': 'BP04',
           'effects': 'BP04', 'cleanup': 'BP04', 'migration': 'BP04',
           'ownership': 'BP01', 'source_cuts': 'BP01', 'criteria': 'BP01', 'criteria_contraction': 'BP01',
           'failure': 'BP01', 'wait_resolved': 'BP01', 'protection': 'BP01', 'results': 'BP01'}


def digest(value):
    return 'sha256:' + hashlib.sha256(common.canonical_json(value)).hexdigest()


def ref(kind, identity, revision, body):
    return {'kind': kind, 'id': identity, 'revision': str(revision), 'digest': digest(body)}


def labels(value):
    if type(value) is str:
        common.identity_parts(['ct06.fixture', 'fixture.owner', value])
    elif type(value) is dict:
        for child in value.values(): labels(child)
    elif type(value) is list:
        for child in value: labels(child)


def no_retrieve(uri):
    raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, path=ROOT / 'schemas/execution.schema.json'):
        data = common.read_json(path)
        if data.get('$id') != 'urn:veronica:ct06:unissued:execution' or data.get('$schema') != common.DIALECT:
            reject('shape', 'schema-identity')
        def refs(value):
            if type(value) is dict:
                if 'format' in value or '$dynamicRef' in value: reject('shape', 'unknown-check')
                if '$ref' in value and not value['$ref'].startswith('#/$defs/'):
                    reject('shape', 'schema-reference')
                for child in value.values(): refs(child)
            elif type(value) is list:
                for child in value: refs(child)
        refs(data)
        Draft202012Validator.check_schema(data)
        registry = Registry(retrieve=no_retrieve).with_resource(data['$id'], Resource.from_contents(data))
        self.validator = Draft202012Validator(data, registry=registry)

    def check(self, value, definition=None):
        common.json_value(value)
        validator = self.validator
        if definition is not None:
            if definition not in validator.schema['$defs']: reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': 'urn:veronica:ct06:unissued:execution#/$defs/' + definition})
        if next(validator.iter_errors(value), None) is not None: reject('shape', 'schema')
        labels(value)


def check_source():
    source = launcher.checked(launcher.BLUEPRINT / MEMBER, MEMBER_SHA).decode('utf-8')
    expected = {'blueprint_revision': launcher.REVISION, 'member': MEMBER, 'content': source}
    if common.read_json(ROOT / 'catalog.json') != expected: reject('semantic', 'source-projection-drift')
    for marker, operations in [('### WorkOrder transition matrix', WO_EDGES), ('### AgentRun transition matrix', RUN_EDGES)]:
        section = source.split(marker, 1)[1].split('### ', 1)[0]
        rows = [line.split('|')[1].strip() for line in section.splitlines() if line.startswith('|')][2:]
        if rows != list(operations): reject('semantic', 'source-matrix-drift')
    return source


class NotApplied(Exception):
    def __init__(self, code, unresolved=False):
        self.code, self.unresolved = code, unresolved


def need(condition, code, unresolved=False):
    if not condition: raise NotApplied(code, unresolved)


def required_roles(request):
    op, data = request['operation'], request['data']
    roles = ['handling', 'source_cuts']
    if op == 'wo.create': roles += ['admission', 'grant', 'accounting', 'criteria']
    if op in ('run.spawn', 'run.activate', 'run.continue-wait', 'run.record-progress', 'run.handoff', 'run.resume'):
        roles += ['authorization', 'grant', 'accounting']
    if op == 'run.spawn': roles += ['grant_contraction', 'accounting_contraction', 'criteria_contraction']
    if op in ('run.activate', 'run.continue-wait', 'run.handoff', 'run.resume'): roles += ['capability', 'fencing']
    if op in ('run.activate', 'run.continue-wait', 'run.handoff'): roles += ['ownership']
    if op == 'run.continue-wait': roles += ['wait_resolved']
    if op == 'run.confirm-suspend': roles += ['old_owner_fenced']
    if op == 'run.resume' and data['migration'] != 'not-required': roles += ['migration']
    if op in ('run.close', 'wo.close'): roles += ['effects', 'cleanup', 'results', 'failure', 'criteria']
    reason = data.get('reason')
    if op in ('wo.request-cancel', 'run.request-suspend') or reason == 'cancel':
        mode = data.get('mode')
        if mode == 'control': roles += ['authorization', 'control']
        elif mode == 'intervention': roles += ['intervention']
        elif mode == 'protective': roles += ['protection']
    if op in ('wo.begin-termination', 'run.request-stop') or (op == 'run.record-drain' and reason == 'failure'):
        if reason == 'failure': roles += ['failure']
        if reason == 'complete': roles += ['criteria']
    return list(dict.fromkeys(roles))


class Machine:
    """One synthetic WorkOrder authority key. No loading of caller-supplied state."""
    def __init__(self, schemas=None):
        self.schemas = schemas or Schemas()
        self._state = {'workorder': None, 'runs': {}, 'current': {}, 'history': [],
                       'publications': [], 'checkpoints': {}, 'checkpoint_uses': {},
                       'wait_uses': {}, 'controls': {}, 'identity_claims': {}, 'admission_claim': None,
                       'applied_dispositions': {}, 'decisions': {}, 'reference_bindings': {}}
        self._dispositions, self._decision_bindings, self._audits = {}, {}, {}

    def snapshot(self):
        return copy.deepcopy(self._state)

    def current(self):
        return [copy.deepcopy(self._state['current'][key]) for key in sorted(self._state['current'])]

    def observation(self, observation):
        # Transport, model output, late accounting and callbacks have no state writer.
        return {'state_changed': False, 'operation_authorized': False, 'platform_gate': False,
                'requires_governed_result_recheck': observation == 'conflicting-evidence'}

    def audit(self, identity, application):
        """C binds one denied application/decision with its own immutable order."""
        value = self._dispositions.get(application)
        if value is None or value['result']['path'] == 'A': reject('semantic', 'audit-without-denial')
        payload = {'identity': identity, 'application': application, 'decision': value['decision'],
                   'request_digest': value['payload'], 'disposition': copy.deepcopy(value['result'])}
        previous = self._audits.get(identity)
        if previous is not None:
            if {k: v for k, v in previous.items() if k != 'order'} != payload:
                reject('semantic', 'audit-conflict')
            return copy.deepcopy(previous)
        record = {**payload, 'order': str(len(self._audits) + 1)}
        self._audits[identity] = record
        return copy.deepcopy(record)

    @staticmethod
    def _bind_references(value, bindings):
        if type(value) is dict:
            if set(value) == {'kind', 'id', 'revision', 'digest'}:
                key = common.canonical_json([value['kind'], value['id'], value['revision']]).decode('utf-8')
                if key in bindings and bindings[key] != value['digest']:
                    reject('semantic', 'reference-rebind')
                bindings[key] = value['digest']
            else:
                for child in value.values(): Machine._bind_references(child, bindings)
        elif type(value) is list:
            for child in value: Machine._bind_references(child, bindings)

    def apply(self, envelope):
        self.schemas.check(envelope)
        envelope = copy.deepcopy(envelope)
        request, decision, proofs = envelope['request'], envelope['decision'], envelope['proofs']
        request_hash, identity = digest(request), request['idempotency']
        prior = self._dispositions.get(identity)
        if prior is not None:
            if prior['payload'] != request_hash: reject('semantic', 'idempotency-payload-conflict')
            return copy.deepcopy(prior['result'])
        bindings = copy.deepcopy(self._state['reference_bindings'])
        self._bind_references(envelope, bindings)
        # Validate exact decision bytes before binding this application identity.
        body = {k: v for k, v in decision.items() if k != 'ref'}
        if decision['ref']['kind'] != 'decision' or decision['ref']['digest'] != digest(body):
            reject('semantic', 'decision-digest')
        dk = (decision['ref']['id'], decision['ref']['revision'])
        old = self._decision_bindings.get(dk)
        if old is not None and old != decision['ref']['digest']: reject('semantic', 'decision-rebind')
        candidate = copy.deepcopy(self._state)
        try:
            need(decision['request_digest'] == request_hash, 'decision-request-binding')
            need(decision['current'], 'stale-decision', True)
            need(decision['disposition'] == 'permit', 'decision-' + decision['disposition'], decision['disposition'] == 'unknown')
            statuses = self._proofs(request, decision, proofs)
            need(request['expected'] == self.current(), 'expected-current')
            changed = self._transition(candidate, request, statuses)
            actual_phases = [{'kind': k, 'id': i, 'phase': (candidate['workorder'] if k == 'workorder' else candidate['runs'][i])['phase']} for k, i in changed]
            need(request['result_phases'] == actual_phases, 'result-phase-binding')
            if request['operation'] == 'wo.create':
                candidate['admission_claim'] = {'source': next(p['ref'] for p in proofs if p['role'] == 'admission'),
                                                'workorder': request['workorder'], 'transaction': identity}
            candidate['decisions'][identity] = copy.deepcopy(decision)
            refs = self._publish(candidate, changed, request, decision)
            result = {'path': 'A', 'disposition': 'applied', 'code': 'transition-applied', 'successors': refs,
                      'operation_authorized': False, 'platform_gate': False}
            self._bind_references(candidate['history'][len(self._state['history']):], bindings)
            candidate['reference_bindings'] = bindings
            candidate['applied_dispositions'][identity] = copy.deepcopy(result)
            self._state = candidate
        except NotApplied as e:
            result = {'path': 'B', 'disposition': 'unresolved' if e.unresolved else 'denied',
                      'code': e.code, 'successors': [], 'operation_authorized': False, 'platform_gate': False}
        self._decision_bindings[dk] = decision['ref']['digest']
        self._dispositions[identity] = {'payload': request_hash, 'decision': copy.deepcopy(decision['ref']), 'result': copy.deepcopy(result)}
        return copy.deepcopy(result)

    def _proofs(self, request, decision, proofs):
        roles = required_roles(request)
        need([p['role'] for p in proofs] == roles, 'predicate-closure', True)
        need(decision['inputs'] == [p['ref'] for p in proofs], 'decision-input-binding')
        need(len({(p['ref']['id'], p['ref']['revision']) for p in proofs}) == len(proofs), 'duplicate-predicate')
        statuses = {}
        for p in proofs:
            body = {k: v for k, v in p.items() if k != 'ref'}
            need(p['ref']['kind'] == 'predicate' and p['ref']['digest'] == digest(body), 'predicate-digest')
            need(p['issuer'] == ISSUERS[p['role']] and p['request_digest'] == digest(request), 'predicate-binding')
            need(p['current'], 'stale-predicate', True)
            statuses[p['role']] = p['status']
            if request['operation'] in ('run.close', 'wo.close') and p['role'] in ('failure', 'criteria'):
                continue
            need(p['status'] == 'satisfied', 'predicate-' + p['role'], p['status'] == 'unresolved')
        return statuses

    @staticmethod
    def _typed(value, kind):
        need(value is not None and value['kind'] == kind, 'reference-kind')

    @staticmethod
    def _criteria(value):
        Machine._typed(value['ref'], 'criteria')
        need(value['ref']['digest'] == digest({k: v for k, v in value.items() if k != 'ref'}), 'criteria-digest')
        roles = [v['role'] for v in value['child_roles']]
        need(len(roles) == len(set(roles)), 'duplicate-child-role')

    @staticmethod
    def _ancestors(state, run):
        parent = run['parent']
        while parent is not None:
            yield state['runs'][parent]
            parent = state['runs'][parent]['parent']

    @staticmethod
    def _descendants(state, identity):
        return [r for r in state['runs'].values() if any(a['id'] == identity for a in Machine._ancestors(state, r))]

    @staticmethod
    def _can_work(state, run):
        need(state['workorder']['phase'] == 'open', 'workorder-restricted')
        need(not any(a['phase'] in REDUCED for a in Machine._ancestors(state, run)), 'ancestor-restricted')

    @staticmethod
    def _new_run(request, parent, data):
        Machine._criteria(data['criteria'])
        for name in ('grant', 'accounting'): Machine._typed(data[name], name)
        for cut in data['cuts']: Machine._typed(cut, 'cut')
        return {'id': request['run'], 'workorder': request['workorder'], 'parent': parent,
                'lineage': copy.deepcopy(request['lineage']), 'phase': 'ready', 'outcome': None,
                'generation': '0', 'ownership': None, 'fencing': None, 'criteria': copy.deepcopy(data['criteria']),
                'grant': data['grant'], 'accounting': data['accounting'], 'cuts': data['cuts'], 'children': {},
                'wait': None, 'checkpoint': None, 'cancel': False, 'cancel_sources': [], 'failure': False, 'result': None,
                'termination_inputs': [], 'role': data.get('role')}

    def _cancellation_origin(self, state, run, request):
        source = request['data']['cancellation_source']
        mode = request['data']['mode']
        if source is None:
            need(mode in ('control', 'intervention'), 'cancellation-authority')
            return request['idempotency']
        self._typed(source, 'decision')
        ancestors = list(self._ancestors(state, run))
        origins = {origin for ancestor in ancestors for origin in ancestor['cancel_sources']}
        matching = [origin for origin in origins if state['decisions'][origin]['ref'] == source]
        need(len(matching) == 1, 'cancellation-source')
        need(mode in ('protective', 'control', 'intervention'), 'cancellation-authority')
        return matching[0]

    def _transition(self, state, request, statuses):
        op, data = request['operation'], request['data']
        kind, action = op.split('.')
        wo, runs = state['workorder'], state['runs']
        if op == 'wo.create':
            need(wo is None and not runs, 'expected-absence')
            need(request['peer'] is None and request['control'] is None, 'unexpected-binding')
            root = self._new_run(request, None, data)
            state['runs'][request['run']] = root
            state['workorder'] = {'id': request['workorder'], 'lineage': request['lineage'], 'root': request['run'],
                                  'phase': 'open', 'outcome': None, 'generation': '0', 'criteria': data['criteria'],
                                  'cancel': False, 'cuts': data['cuts']}
            return [('workorder', request['workorder']), ('run', request['run'])]
        need(wo is not None and wo['id'] == request['workorder'], 'workorder-binding')
        need(wo['lineage'] == request['lineage'], 'lineage-binding')
        if op == 'run.create-root': raise NotApplied('root-only-inside-create')
        if kind == 'wo':
            need(request['run'] == wo['root'], 'root-binding')
            need(wo['phase'] in WO_EDGES[action][0], 'phase-edge')
        if op == 'run.spawn':
            need(request['control'] is None, 'unexpected-control')
            need(request['run'] not in runs, 'expected-absence')
            parent = runs.get(request['peer'])
            need(parent is not None and parent['phase'] == 'running', 'spawn-parent')
            self._can_work(state, parent)
            role = data['role']; roles = {v['role']: v['required'] for v in parent['criteria']['child_roles']}
            need(role in roles and role not in parent['children'], 'child-role')
            child = self._new_run(request, parent['id'], data)
            need(child['criteria']['purpose'] == parent['criteria']['purpose'], 'child-purpose')
            parent['children'][role] = child['id']; runs[child['id']] = child
            return [('run', parent['id']), ('run', child['id'])]
        run = runs.get(request['run'])
        need(run is not None, 'run-binding')
        if kind == 'run': need(run['phase'] in RUN_EDGES[action][0], 'phase-edge')
        if op not in ('run.handoff',): need(request['peer'] is None, 'unexpected-peer')
        changed = [('run', run['id'])] if kind == 'run' else [('workorder', wo['id'])]
        mode = data.get('mode')
        control_required = mode == 'control'
        need((request['control'] is not None) == control_required, 'control-binding')
        if control_required:
            key = request['control']['authority']
            number = int(request['control']['sequence'])
            need(number > int(state['controls'].get(key, '-1')), 'control-sequence')
            state['controls'][key] = str(number)
        if op in ('run.activate', 'run.continue-wait', 'run.record-progress', 'run.handoff', 'run.resume'):
            self._can_work(state, run)
        if op == 'run.activate':
            need(run['wait'] is None, 'wait-bypass')
            self._typed(data['fencing'], 'fencing')
            if run['ownership'] is None: run['ownership'], run['fencing'] = '1', data['fencing']
            else: need(run['fencing'] == data['fencing'], 'fencing-binding')
            run['phase'] = 'running'
        elif op == 'run.await':
            self._typed(data['wait'], 'wait')
            need(run['wait'] is None, 'existing-wait')
            run['phase'] = 'waiting'
            run['wait'] = {'kind': 'ordinary', 'ref': data['wait'], 'origin': request['idempotency']}
            run['cuts'] = data['cuts']
        elif op == 'run.continue-wait':
            wait = run['wait']; need(wait is not None and run['ownership'] is not None, 'wait-binding')
            if wait['kind'] == 'handoff':
                child = runs[wait['child']]
                need(child['phase'] == 'closed' and child['parent'] == run['id'], 'handoff-not-terminal', True)
                need(data['child_result'] == state['current']['run:' + child['id']], 'handoff-result-cut')
                need(wait['origin'] not in state['wait_uses'], 'wait-already-consumed')
                state['wait_uses'][wait['origin']] = request['idempotency']
            else: need(data['child_result'] is None, 'unexpected-child-result')
            run['wait'], run['phase'], run['cuts'] = None, 'running', data['cuts']
        elif op == 'run.record-progress':
            run['cuts'] = data['cuts']
        elif op == 'run.handoff':
            child = runs.get(request['peer'])
            need(child is not None and child['parent'] == run['id'] and child['phase'] == 'ready', 'direct-child')
            need(run['wait'] is None and child['wait'] is None, 'existing-wait')
            need(data['responsibility'] == child['role'], 'responsibility-binding')
            self._typed(data['fencing'], 'fencing')
            if child['ownership'] is None: child['ownership'], child['fencing'] = '1', data['fencing']
            else: need(child['fencing'] == data['fencing'], 'fencing-binding')
            run['phase'], child['phase'] = 'waiting', 'running'
            run['wait'] = {'kind': 'handoff', 'origin': request['idempotency'], 'child': child['id'],
                           'responsibility': data['responsibility'], 'original_parent_generation': str(int(self._state['current']['run:' + run['id']]['revision']) + 1)}
            changed.append(('run', child['id']))
        elif op == 'run.request-suspend':
            run['phase'] = 'suspending'
        elif op == 'run.confirm-suspend':
            need(all(r['phase'] in ('suspended', 'closed') for r in self._descendants(state, run['id'])), 'descendants-not-quiescent', True)
            checkpoint = {'run': state['current']['run:' + run['id']], 'cuts': data['cuts'],
                          'wait': run['wait'], 'ownership': run['ownership'], 'fencing': run['fencing'],
                          'side_effects': 'preserved-unresolved-until-owner-reconciliation'}
            cp = ref('checkpoint', 'checkpoint:' + request['idempotency'], '1', checkpoint)
            need(cp['id'] not in state['checkpoints'], 'checkpoint-identity')
            state['checkpoints'][cp['id']] = {'ref': cp, 'payload': checkpoint}
            run['checkpoint'], run['phase'], run['cuts'] = cp, 'suspended', data['cuts']
        elif op == 'run.resume':
            self._typed(data['checkpoint'], 'checkpoint'); self._typed(data['fencing'], 'fencing')
            cp = state['checkpoints'].get(data['checkpoint']['id'])
            need(cp is not None and data['checkpoint'] == run['checkpoint'] == cp['ref'], 'checkpoint-binding')
            need(cp['ref']['id'] not in state['checkpoint_uses'], 'checkpoint-already-consumed')
            current_record = next(r for r in state['history'] if r['ref'] == state['current']['run:' + run['id']])
            need(cp['payload']['run'] == current_record['payload']['predecessor'], 'checkpoint-predecessor')
            old_fencing = cp['payload']['fencing']
            need(old_fencing is None or (data['fencing']['id'], data['fencing']['revision']) != (old_fencing['id'], old_fencing['revision']), 'old-fencing')
            need(data['migration'] in ('not-required', 'succeeded'), 'migration-not-succeeded', True)
            need(run['wait'] == cp['payload']['wait'], 'checkpoint-wait')
            run['ownership'] = str(int(run['ownership'] or '0') + 1)
            run['fencing'], run['cuts'] = data['fencing'], data['cuts']
            run['phase'] = 'waiting' if run['wait'] is not None else 'ready'
            state['checkpoint_uses'][cp['ref']['id']] = request['idempotency']
        elif op in ('run.request-stop', 'wo.request-cancel', 'wo.begin-termination'):
            reason = 'cancel' if op == 'wo.request-cancel' else data['reason']
            need(run['phase'] != 'closed', 'closed-root')
            need(run['phase'] != 'stopping' or op == 'wo.request-cancel', 'phase-edge')
            if reason == 'cancel': origin = self._cancellation_origin(state, run, request)
            else: need(data.get('cancellation_source') is None, 'unexpected-cancellation-source')
            if reason in ('failure', 'complete') and kind == 'run': need(mode == 'protective', 'termination-authority')
            run['phase'] = 'stopping'
            run['cancel'] |= reason == 'cancel'; run['failure'] |= reason == 'failure'
            if reason == 'cancel' and origin not in run['cancel_sources']: run['cancel_sources'].append(origin)
            run['termination_inputs'].append(request['idempotency'])
            if run['parent'] is None:
                wo['phase'] = 'closing'; wo['cancel'] |= run['cancel']
                changed = [('workorder', wo['id']), ('run', run['id'])]
        elif op == 'run.record-drain':
            if data['reason'] == 'cancel':
                origin = self._cancellation_origin(state, run, request); run['cancel'] = True
                if origin not in run['cancel_sources']: run['cancel_sources'].append(origin)
            elif data['reason'] == 'failure':
                need(data['cancellation_source'] is None, 'unexpected-cancellation-source')
                need(mode == 'protective', 'termination-authority'); run['failure'] = True
            else:
                need(mode == 'none', 'unexpected-control')
                need(data['cancellation_source'] is None, 'unexpected-cancellation-source')
            run['cuts'] = data['cuts']; run['termination_inputs'].append(request['idempotency'])
            if run['parent'] is None and run['cancel'] and not wo['cancel']:
                wo['cancel'] = True; changed.insert(0, ('workorder', wo['id']))
        elif op == 'run.close':
            descendants = self._descendants(state, run['id'])
            need(all(r['phase'] == 'closed' for r in descendants), 'descendants-not-closed', True)
            for cut in run['cuts']: self._typed(cut, 'cut')
            cancelled = run['cancel'] or wo['cancel'] or any(a['cancel'] for a in self._ancestors(state, run))
            cancellation_sources = set(run['cancel_sources'])
            for ancestor in self._ancestors(state, run): cancellation_sources.update(ancestor['cancel_sources'])
            required_children = [v['role'] for v in run['criteria']['child_roles'] if v['required']]
            child_failed = any(runs[run['children'][role]]['outcome'] == 'failed' for role in required_children if role in run['children'])
            independent_cancel = any(runs[run['children'][role]]['outcome'] == 'cancelled' and not set(runs[run['children'][role]]['cancel_sources']).issubset(cancellation_sources) for role in required_children if role in run['children'])
            failure = run['failure'] or child_failed or independent_cancel or statuses['failure'] == 'satisfied'
            need(statuses['failure'] != 'unresolved' or failure, 'failure-unknown', True)
            if failure: outcome = 'failed'
            elif cancelled: outcome = 'cancelled'
            else:
                need(statuses['criteria'] == 'satisfied', 'criteria-unresolved', True)
                need(all(role in run['children'] and runs[run['children'][role]]['outcome'] == 'succeeded' for role in required_children), 'required-child-result', True)
                outcome = 'succeeded'
            if data['result'] is None: need(run['criteria']['allow_no_result'] or outcome != 'succeeded', 'result-required', True)
            else: self._typed(data['result'], 'result')
            run['phase'], run['outcome'], run['result'] = 'closed', outcome, data['result']
            run['cancel_sources'] = sorted(cancellation_sources)
        elif op == 'wo.record-convergence':
            wo['cuts'] = data['cuts']
        elif op == 'wo.close':
            need(run['phase'] == 'closed' and all(r['phase'] == 'closed' for r in runs.values()), 'tree-not-closed', True)
            need(statuses['failure'] != 'unresolved', 'failure-unknown', True)
            need(statuses['failure'] != 'satisfied' or run['outcome'] == 'failed', 'late-conflicting-evidence', True)
            if run['outcome'] == 'succeeded': need(statuses['criteria'] == 'satisfied', 'criteria-unresolved', True)
            # The exact root outcome is propagated, never recomputed by WorkOrder.
            wo['phase'], wo['outcome'] = 'closed', run['outcome']
        else: raise NotApplied('unlisted-operation')
        for cut in data.get('cuts', []): self._typed(cut, 'cut')
        return changed

    @staticmethod
    def _publish(state, changed, request, decision):
        successors = []
        for kind, identity in changed:
            fact = state['workorder'] if kind == 'workorder' else state['runs'][identity]
            key = kind + ':' + identity
            predecessor = state['current'].get(key)
            if predecessor is None:
                need(key not in state['identity_claims'], 'identity-already-claimed')
                state['identity_claims'][key] = request['idempotency']
            fact['generation'] = str(int(predecessor['revision']) + 1) if predecessor else '1'
            payload = {'fact': copy.deepcopy(fact), 'predecessor': predecessor, 'decision': decision['ref'],
                       'inputs': decision['inputs'], 'idempotency': request['idempotency'],
                       'publication': kind + ':' + identity + ':' + fact['generation']}
            binding = ref(kind, identity, fact['generation'], payload)
            state['history'].append({'ref': binding, 'payload': payload})
            state['current'][key] = binding
            state['publications'].append({'source': binding, 'intent': payload['publication'], 'transaction': request['idempotency']})
            successors.append(binding)
        return successors


def run_fixtures():
    # Trace materialization lives in the tests to avoid an oracle factory in the validator.
    import importlib.util
    path = ROOT / 'tests/test_execution_contract.py'
    spec = importlib.util.spec_from_file_location('_ct06_trace_runner', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module.execute_traces()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args(); check_source(); print(json.dumps(run_fixtures(), sort_keys=True))
