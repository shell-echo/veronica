"""Independent expected traces and mutation/race checks for the CT06 finite model."""
import copy
import hashlib
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_execution as v
import run as launcher

COUNTER = 0


def entity(kind, name):
    return {'kind': kind, 'id': name, 'revision': '1', 'digest': v.digest({'fixture': kind, 'identity': name})}


def criteria(name='criteria', roles=None, allow_no_result=True):
    body = {'purpose': 'admitted-purpose', 'allow_no_result': allow_no_result,
            'child_roles': roles if roles is not None else [{'role': 'required', 'required': True}, {'role': 'optional', 'required': False}]}
    return {'ref': {'kind': 'criteria', 'id': name, 'revision': '1', 'digest': v.digest(body)}, **body}


def request(machine, op, run='root', peer=None, data=None, identity=None):
    global COUNTER
    COUNTER += 1
    state = machine.snapshot(); current_run = state['runs'].get(run, {})
    base = {
        'wo.create': {'criteria': criteria(roles=[]), 'grant': entity('grant', 'root-grant'), 'accounting': entity('accounting', 'root-accounting'), 'cuts': [entity('cut', 'initial')]},
        'run.create-root': {},
        'run.spawn': {'criteria': criteria('criteria-' + run, roles=[]), 'grant': entity('grant', 'child-grant'), 'accounting': entity('accounting', 'child-accounting'), 'cuts': [entity('cut', 'child')], 'role': 'required'},
        'run.activate': {'fencing': current_run.get('fencing') or entity('fencing', 'lease-' + run)},
        'run.await': {'wait': entity('wait', 'event'), 'cuts': [entity('cut', 'pending-effect')]},
        'run.continue-wait': {'child_result': None, 'cuts': [entity('cut', 'resolved')]},
        'run.record-progress': {'cuts': [entity('cut', 'updated')]},
        'run.handoff': {'fencing': entity('fencing', 'lease-child'), 'responsibility': 'required'},
        'run.request-suspend': {'mode': 'control'},
        'run.confirm-suspend': {'cuts': [entity('cut', 'checkpoint-cut')]},
        'run.resume': {'checkpoint': current_run.get('checkpoint') or entity('checkpoint', 'absent'), 'fencing': entity('fencing', 'new-lease-' + str(COUNTER)), 'cuts': [entity('cut', 'resumed')], 'migration': 'not-required'},
        'run.request-stop': {'reason': 'complete', 'mode': 'protective', 'cancellation_source': None},
        'run.record-drain': {'reason': 'none', 'mode': 'none', 'cancellation_source': None, 'cuts': [entity('cut', 'drained')]},
        'run.close': {'result': None}, 'wo.request-cancel': {'mode': 'control', 'cancellation_source': None},
        'wo.begin-termination': {'reason': 'complete'},
        'wo.record-convergence': {'cuts': [entity('cut', 'converged')]}, 'wo.close': {},
    }[op]
    if data: base.update(copy.deepcopy(data))
    control = {'authority': 'fixture-control', 'sequence': str(COUNTER)} if base.get('mode') == 'control' else None
    return {'idempotency': identity or 'application-' + str(COUNTER), 'operation': op,
            'workorder': 'work', 'run': run, 'peer': peer, 'lineage': ['business', 'client', 'tenant', 'principal'],
            'actor': 'fixture-actor', 'control': control, 'expected': machine.current(), 'data': base,
            'result_phases': phase_request(state, op, run, peer, base)}


def phase_request(state, op, run, peer, data):
    # Literal expected outputs for fixture requests, independent of reducer output.
    wo, runs = state['workorder'], state['runs']
    phase = runs.get(run, {}).get('phase', 'ready')
    pairs = {
        'wo.create': [('workorder', 'work', 'open'), ('run', run, 'ready')],
        'run.create-root': [('run', run, 'ready')],
        'run.spawn': [('run', peer or 'root', runs.get(peer, {}).get('phase', 'running')), ('run', run, 'ready')],
        'run.activate': [('run', run, 'running')], 'run.await': [('run', run, 'waiting')],
        'run.continue-wait': [('run', run, 'running')], 'run.record-progress': [('run', run, phase)],
        'run.handoff': [('run', run, 'waiting'), ('run', peer or 'child', 'running')],
        'run.request-suspend': [('run', run, 'suspending')], 'run.confirm-suspend': [('run', run, 'suspended')],
        'run.resume': [('run', run, 'waiting' if runs.get(run, {}).get('wait') else 'ready')],
        'run.request-stop': [('run', run, 'stopping')], 'run.record-drain': [('run', run, 'stopping')],
        'run.close': [('run', run, 'closed')],
        'wo.request-cancel': [('workorder', 'work', 'closing'), ('run', run, 'stopping')],
        'wo.begin-termination': [('workorder', 'work', 'closing'), ('run', run, 'stopping')],
        'wo.record-convergence': [('workorder', 'work', 'closing')], 'wo.close': [('workorder', 'work', 'closed')],
    }[op]
    if wo and run == wo['root'] and (op == 'run.request-stop' or (op == 'run.record-drain' and data['reason'] == 'cancel' and not wo['cancel'])):
        pairs = [('workorder', 'work', 'closing'), ('run', run, 'stopping')]
    return [{'kind': k, 'id': i, 'phase': p} for k, i, p in pairs]


# Independent fixture oracle roles, explicit rather than obtained from the model.
ORACLE_BASE = {
    'wo.create': ['admission', 'grant', 'accounting', 'criteria'],
    'run.create-root': [], 'run.spawn': ['authorization', 'grant', 'accounting', 'grant_contraction', 'accounting_contraction', 'criteria_contraction'],
    'run.activate': ['authorization', 'grant', 'accounting', 'capability', 'fencing', 'ownership'],
    'run.await': [], 'run.continue-wait': ['authorization', 'grant', 'accounting', 'capability', 'fencing', 'ownership', 'wait_resolved'],
    'run.record-progress': ['authorization', 'grant', 'accounting'],
    'run.handoff': ['authorization', 'grant', 'accounting', 'capability', 'fencing', 'ownership'],
    'run.request-suspend': [], 'run.confirm-suspend': ['old_owner_fenced'],
    'run.resume': ['authorization', 'grant', 'accounting', 'capability', 'fencing'],
    'run.request-stop': [], 'run.record-drain': [],
    'run.close': ['effects', 'cleanup', 'results', 'failure', 'criteria'],
    'wo.request-cancel': [], 'wo.begin-termination': [], 'wo.record-convergence': [],
    'wo.close': ['effects', 'cleanup', 'results', 'failure', 'criteria'],
}
ORACLE_OWNERS = {
    'handling': 'BP03', 'source_cuts': 'BP01', 'admission': 'BP03', 'grant': 'BP03', 'accounting': 'BP03',
    'ownership': 'BP01', 'criteria': 'BP01', 'authorization': 'BP03', 'capability': 'BP02', 'fencing': 'BP04',
    'grant_contraction': 'BP03', 'accounting_contraction': 'BP03', 'criteria_contraction': 'BP01',
    'wait_resolved': 'BP01', 'old_owner_fenced': 'BP04', 'migration': 'BP04', 'control': 'BP03',
    'intervention': 'BP03', 'protection': 'BP01', 'failure': 'BP01', 'effects': 'BP04', 'cleanup': 'BP04', 'results': 'BP01',
}


def oracle(req, overrides=None):
    roles = ['handling', 'source_cuts'] + ORACLE_BASE[req['operation']]
    op, data = req['operation'], req['data']
    if op == 'run.resume' and data['migration'] != 'not-required': roles += ['migration']
    if op in ('run.request-suspend', 'wo.request-cancel') or data.get('reason') == 'cancel':
        roles += {'control': ['authorization', 'control'], 'intervention': ['intervention'], 'protective': ['protection']}[data['mode']]
    if data.get('reason') == 'failure': roles += ['failure']
    if data.get('reason') == 'complete': roles += ['criteria']
    proofs = []
    for role in roles:
        body = {'role': role, 'issuer': ORACLE_OWNERS[role], 'request_digest': v.digest(req),
                'current': True, 'status': 'not-satisfied' if role == 'failure' and op.endswith('.close') else 'satisfied'}
        if overrides and role in overrides:
            value = overrides[role]
            body.update(value if type(value) is dict else {'status': value})
        proofs.append({'ref': v.ref('predicate', req['idempotency'] + ':' + role, '1', body), **body})
    decision = {'issuer': 'BP01', 'request_digest': v.digest(req), 'current': True,
                'disposition': 'permit', 'inputs': [p['ref'] for p in proofs]}
    decision = {'ref': v.ref('decision', req['idempotency'], '1', decision), **decision}
    return {'request': copy.deepcopy(req), 'decision': decision, 'proofs': proofs}


def seal_decision(envelope):
    decision = envelope['decision']; decision['ref']['digest'] = v.digest({k: val for k, val in decision.items() if k != 'ref'})


def step(machine, op, **kwargs):
    proof_status = kwargs.pop('proof_status', None)
    return machine.apply(oracle(request(machine, op, **kwargs), proof_status))


def machine_at(phase='ready', children=False):
    machine = v.Machine()
    data = {'criteria': criteria()} if children else None
    assert step(machine, 'wo.create', data=data)['path'] == 'A'
    if phase == 'ready': return machine
    assert step(machine, 'run.activate')['path'] == 'A'
    if phase == 'running': return machine
    if phase == 'waiting':
        assert step(machine, 'run.await')['path'] == 'A'; return machine
    if phase in ('suspending', 'suspended'):
        assert step(machine, 'run.request-suspend')['path'] == 'A'
        if phase == 'suspended': assert step(machine, 'run.confirm-suspend')['path'] == 'A'
        return machine
    assert step(machine, 'run.request-stop')['path'] == 'A'
    if phase == 'closed': assert step(machine, 'run.close')['path'] == 'A'
    return machine


def execute_traces():
    v.check_source()
    content = v.common.read_json(ROOT / 'fixtures/traces.json')
    v.Schemas().check(content, 'trace_fixture')
    assert len({t['id'] for t in content['traces']}) == len(content['traces'])
    count = 0
    for trace in content['traces']:
        machine = v.Machine()
        for entry in trace['steps']:
            kwargs = {k: copy.deepcopy(val) for k, val in entry.items() if k not in ('op', 'expect')}
            if kwargs.pop('ancestor_cancellation', False):
                state = machine.snapshot(); origin = state['runs']['root']['cancel_sources'][0]
                kwargs.setdefault('data', {})['cancellation_source'] = state['decisions'][origin]['ref']
            if kwargs.pop('child_terminal', False):
                kwargs.setdefault('data', {})['child_result'] = machine.snapshot()['current']['run:child']
            result = step(machine, entry['op'], **kwargs)
            expected = entry['expect']; count += 1
            assert result['disposition'] == expected['disposition'], (trace['id'], entry, result)
            if 'code' in expected: assert result['code'] == expected['code'], (trace['id'], result)
            state = machine.snapshot()
            target = state['workorder'] if entry['op'].startswith('wo.') else state['runs'].get(entry.get('run', 'root'))
            for key in ('phase', 'outcome'):
                if key in expected: assert target[key] == expected[key], (trace['id'], expected, target)
            assert result['operation_authorized'] is False and result['platform_gate'] is False
    return {'traces': len(content['traces']), 'transitions': count, 'operation_authorized': False, 'platform_gate': False}


def positive_cases():
    positives = {}
    for trace in v.common.read_json(ROOT / 'fixtures/traces.json')['traces']:
        machine = v.Machine()
        for entry in trace['steps']:
            kwargs = {k: copy.deepcopy(val) for k, val in entry.items() if k not in ('op', 'expect')}
            if kwargs.pop('ancestor_cancellation', False):
                state = machine.snapshot(); origin = state['runs']['root']['cancel_sources'][0]
                kwargs.setdefault('data', {})['cancellation_source'] = state['decisions'][origin]['ref']
            if kwargs.pop('child_terminal', False):
                kwargs.setdefault('data', {})['child_result'] = machine.snapshot()['current']['run:child']
            statuses = kwargs.pop('proof_status', None)
            envelope = oracle(request(machine, entry['op'], **kwargs), statuses)
            if entry['expect']['disposition'] == 'applied':
                positives.setdefault(entry['op'], (copy.deepcopy(machine), copy.deepcopy(envelope)))
            machine.apply(envelope)
    return positives


class ExecutionTests(unittest.TestCase):
    def rejects(self, code, fn, *args):
        with self.assertRaises(v.Rejection) as c: fn(*args)
        self.assertEqual(c.exception.code, code)

    def no_apply(self, machine, envelope, code=None):
        before = machine.snapshot(); result = machine.apply(envelope)
        self.assertEqual(result['path'], 'B'); self.assertEqual(machine.snapshot(), before)
        self.assertEqual(result['successors'], [])
        if code: self.assertEqual(result['code'], code)
        return result

    def test_source_and_trace_matrix_without_network(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = execute_traces()
        self.assertGreater(result['transitions'], 35)
        self.assertFalse(result['operation_authorized'])

    def test_source_catalog_is_byte_bound(self):
        data = v.common.read_json(ROOT / 'catalog.json'); data['content'] += ' changed'
        with patch.object(v.common, 'read_json', return_value=data):
            self.rejects('source-projection-drift', v.check_source)

    def test_all_matrix_operations_have_literal_oracle_requirements(self):
        self.assertEqual(len(ORACLE_BASE), 18)
        for op in ORACLE_BASE:
            m = machine_at('suspended'); req = request(m, op, peer='root' if op == 'run.spawn' else None)
            self.assertEqual(v.required_roles(req), [p['role'] for p in oracle(req)['proofs']])

    def test_all_unlisted_phase_edges_fail(self):
        allowed = {'activate': {'ready'}, 'await': {'running'}, 'continue-wait': {'waiting'},
                   'record-progress': {'ready', 'running', 'waiting'}, 'handoff': {'running'},
                   'request-suspend': {'ready', 'running', 'waiting'}, 'confirm-suspend': {'suspending'},
                   'resume': {'suspended'}, 'request-stop': {'ready', 'running', 'waiting', 'suspending', 'suspended'},
                   'record-drain': {'stopping'}, 'close': {'stopping'}}
        for phase in ('ready', 'running', 'waiting', 'suspending', 'suspended', 'stopping', 'closed'):
            for op, valid in allowed.items():
                if phase in valid: continue
                m = machine_at(phase)
                self.no_apply(m, oracle(request(m, 'run.' + op, peer='child' if op == 'handoff' else None)), 'phase-edge')

    def test_missing_or_stale_authority_and_each_predicate_fail_for_every_operation(self):
        positives = positive_cases()
        self.assertEqual(set(positives), set(ORACLE_BASE) - {'run.create-root'})
        for op, (m, envelope) in positives.items():
            for index in range(len(envelope['proofs'])):
                for mode in ('missing', 'stale', 'unresolved', 'wrong-issuer', 'wrong-digest', 'wrong-request'):
                    if mode == 'unresolved' and op.endswith('.close') and envelope['proofs'][index]['role'] in ('criteria', 'failure'): continue
                    candidate = copy.deepcopy(envelope)
                    if mode == 'missing': candidate['proofs'].pop(index)
                    else:
                        proof = candidate['proofs'][index]
                        if mode == 'stale': proof['current'] = False
                        if mode == 'unresolved': proof['status'] = 'unresolved'
                        if mode == 'wrong-issuer': proof['issuer'] = 'BP02' if proof['issuer'] != 'BP02' else 'BP01'
                        if mode == 'wrong-request': proof['request_digest'] = 'sha256:' + '0' * 64
                        if mode != 'wrong-digest': proof['ref']['digest'] = v.digest({k: val for k, val in proof.items() if k != 'ref'})
                        else: proof['ref']['digest'] = 'sha256:' + 'f' * 64
                    candidate['decision']['inputs'] = [p['ref'] for p in candidate['proofs']]; seal_decision(candidate)
                    fresh = copy.deepcopy(m)
                    self.no_apply(fresh, candidate)

    def test_creation_is_one_pair_and_admission_replay_cannot_create_second_root(self):
        m = v.Machine(); envelope = oracle(request(m, 'wo.create'))
        self.assertNotIn('authorization', [p['role'] for p in envelope['proofs']])
        result = m.apply(envelope); state = m.snapshot()
        self.assertEqual([r['kind'] for r in result['successors']], ['workorder', 'run'])
        self.assertEqual(len(state['publications']), 2)
        self.assertEqual(len({p['transaction'] for p in state['publications']}), 1)
        self.assertEqual(m.apply(envelope), result); self.assertEqual(m.snapshot(), state)
        self.no_apply(m, oracle(request(m, 'run.create-root', run='other-root')), 'root-only-inside-create')
        self.no_apply(m, oracle(request(m, 'wo.create', run='other-root')), 'expected-absence')

    def test_no_partial_atomic_members_or_mutable_return_alias(self):
        m = v.Machine(); result = step(m, 'wo.create'); state = m.snapshot()
        result['successors'].clear(); state['history'].clear()
        self.assertEqual(len(m.snapshot()['history']), 2)
        for entry in m.snapshot()['history']:
            self.assertEqual(entry['ref']['digest'], v.digest(entry['payload']))
            self.assertIn(entry['ref'], [p['source'] for p in m.snapshot()['publications']])

    def test_denial_unresolved_and_path_c_never_allocate_state(self):
        for disposition in ('refuse', 'unknown'):
            m = v.Machine(); envelope = oracle(request(m, 'wo.create'))
            envelope['decision']['disposition'] = disposition; seal_decision(envelope)
            result = self.no_apply(m, envelope)
            before = m.snapshot(); m.audit('audit', envelope['request']['idempotency'])
            self.assertEqual(m.snapshot(), before)
            repaired = copy.deepcopy(envelope); repaired['decision']['disposition'] = 'permit'; seal_decision(repaired)
            self.assertEqual(m.apply(repaired), result); self.assertEqual(m.snapshot(), before)

    def test_same_payload_replay_after_later_state_and_changed_payload_conflict(self):
        m = machine_at(); envelope = oracle(request(m, 'run.activate')); first = m.apply(envelope)
        step(m, 'run.record-progress'); before = m.snapshot()
        self.assertEqual(m.apply(envelope), first); self.assertEqual(m.snapshot(), before)
        changed = copy.deepcopy(envelope); changed['request']['actor'] = 'substituted'
        self.rejects('idempotency-payload-conflict', m.apply, changed)

    def test_competing_expected_current_has_single_successor(self):
        m = machine_at('running'); a = oracle(request(m, 'run.record-progress')); b = oracle(request(m, 'run.request-suspend'))
        self.assertEqual(m.apply(a)['path'], 'A'); self.no_apply(m, b, 'expected-current')

    def test_wrong_workorder_lineage_and_decision_binding(self):
        for field, value, code in [('workorder', 'other', 'workorder-binding'), ('lineage', ['business', 'client', 'tenant2', 'principal'], 'lineage-binding'), ('run', 'other', 'run-binding')]:
            m = machine_at(); req = request(m, 'run.activate'); req[field] = value
            self.no_apply(m, oracle(req), code)
        m = machine_at(); envelope = oracle(request(m, 'run.activate')); envelope['request']['actor'] = 'other'
        self.no_apply(m, envelope, 'decision-request-binding')

    def test_spawn_requires_predeclared_role_and_binds_parent_child_atomically(self):
        m = machine_at('running', children=True)
        result = step(m, 'run.spawn', run='child', peer='root')
        self.assertEqual([r['id'] for r in result['successors']], ['root', 'child'])
        self.assertEqual(m.snapshot()['runs']['child']['parent'], 'root')
        self.no_apply(m, oracle(request(m, 'run.spawn', run='child2', peer='root')), 'child-role')
        self.no_apply(m, oracle(request(m, 'run.spawn', run='child', peer='root')), 'expected-absence')
        self.no_apply(m, oracle(request(m, 'run.spawn', run='child2', peer='root', data={'role': 'invented'})), 'child-role')

    def test_handoff_only_direct_child_and_terminal_cut(self):
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root')
        for peer in ('root', 'missing'):
            self.no_apply(m, oracle(request(m, 'run.handoff', peer=peer)), 'direct-child')
        self.assertEqual(step(m, 'run.handoff', peer='child')['path'], 'A')
        self.no_apply(m, oracle(request(m, 'run.continue-wait')), 'handoff-not-terminal')
        step(m, 'run.request-stop', run='child'); step(m, 'run.close', run='child')
        self.no_apply(m, oracle(request(m, 'run.continue-wait', data={'child_result': entity('run', 'wrong')})), 'handoff-result-cut')
        result = step(m, 'run.continue-wait', data={'child_result': m.snapshot()['current']['run:child']})
        self.assertEqual(result['path'], 'A'); self.assertEqual(len(m.snapshot()['wait_uses']), 1)

    def test_handoff_wait_survives_pause_recovery_without_bypass(self):
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root'); step(m, 'run.handoff', peer='child')
        original = m.snapshot()['runs']['root']['wait']
        step(m, 'run.request-suspend'); step(m, 'run.request-suspend', run='child')
        self.no_apply(m, oracle(request(m, 'run.confirm-suspend')), 'descendants-not-quiescent')
        step(m, 'run.confirm-suspend', run='child'); step(m, 'run.confirm-suspend'); step(m, 'run.resume')
        run = m.snapshot()['runs']['root']; self.assertEqual(run['phase'], 'waiting'); self.assertEqual(run['wait'], original)
        self.no_apply(m, oracle(request(m, 'run.activate')), 'phase-edge')
        step(m, 'run.record-progress'); self.assertEqual(m.snapshot()['runs']['root']['wait'], original)
        step(m, 'run.request-stop', run='child'); step(m, 'run.close', run='child')
        self.assertEqual(step(m, 'run.continue-wait', data={'child_result': m.snapshot()['current']['run:child']})['path'], 'A')

    def test_ancestor_reduction_prevents_child_new_work(self):
        for reduction in ('wo.request-cancel', 'run.request-suspend'):
            m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root'); step(m, reduction)
            self.no_apply(m, oracle(request(m, 'run.activate', run='child')))
            self.no_apply(m, oracle(request(m, 'run.record-progress', run='child')))

    def test_checkpoint_requires_fencing_and_recovery_is_one_claim(self):
        m = machine_at('suspending')
        self.no_apply(m, oracle(request(m, 'run.confirm-suspend'), {'old_owner_fenced': 'unresolved'}), 'predicate-old_owner_fenced')
        step(m, 'run.confirm-suspend'); old = m.snapshot()['runs']['root']['fencing']
        self.no_apply(m, oracle(request(m, 'run.resume', data={'fencing': old})), 'old-fencing')
        envelope = oracle(request(m, 'run.resume')); before = copy.deepcopy(m)
        result = m.apply(envelope); after = m.snapshot()
        self.assertEqual(before.apply(envelope), result)  # crash before commit, same deterministic successor
        self.assertEqual(m.apply(envelope), result); self.assertEqual(m.snapshot(), after)  # crash after commit
        self.assertEqual(len(after['checkpoint_uses']), 1)
        self.assertEqual(after['runs']['root']['ownership'], '2')
        step(m, 'run.activate'); step(m, 'run.request-suspend'); step(m, 'run.confirm-suspend')
        self.no_apply(m, oracle(request(m, 'run.resume', data={'checkpoint': envelope['request']['data']['checkpoint']})), 'checkpoint-binding')

    def test_recovery_migration_unknown_or_failed_does_not_allocate(self):
        for outcome in ('failed', 'unresolved'):
            m = machine_at('suspended')
            self.no_apply(m, oracle(request(m, 'run.resume', data={'migration': outcome})), 'migration-not-succeeded')

    def test_optional_child_still_must_close_and_required_failure_wins_cancel(self):
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root', data={'role': 'optional'})
        step(m, 'wo.request-cancel'); self.no_apply(m, oracle(request(m, 'run.close')), 'descendants-not-closed')
        step(m, 'run.request-stop', run='child', data={'reason': 'failure'}); step(m, 'run.close', run='child')
        self.assertEqual(step(m, 'run.close')['path'], 'A'); self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'cancelled')
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root'); step(m, 'wo.request-cancel')
        step(m, 'run.request-stop', run='child', data={'reason': 'failure'}); step(m, 'run.close', run='child'); step(m, 'run.close')
        self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'failed')

    def test_unresolved_or_failed_cleanup_and_effects_never_mean_terminal(self):
        for role in ('cleanup', 'effects', 'results', 'handling'):
            for status in ('not-satisfied', 'unresolved'):
                m = machine_at('stopping')
                self.no_apply(m, oracle(request(m, 'run.close'), {role: status}), 'predicate-' + role)

    def test_close_needs_criteria_and_required_child_but_cancel_is_not_failure(self):
        m = machine_at('stopping'); self.no_apply(m, oracle(request(m, 'run.close'), {'criteria': 'unresolved'}), 'criteria-unresolved')
        m = machine_at('running', children=True); step(m, 'run.request-stop')
        self.no_apply(m, oracle(request(m, 'run.close')), 'required-child-result')
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root'); step(m, 'wo.request-cancel')
        origin = m.snapshot()['runs']['root']['cancel_sources'][0]
        source = m.snapshot()['decisions'][origin]['ref']
        step(m, 'run.request-stop', run='child', data={'reason': 'cancel', 'mode': 'protective', 'cancellation_source': source})
        step(m, 'run.close', run='child'); step(m, 'run.close')
        self.assertEqual(m.snapshot()['runs']['child']['outcome'], 'cancelled'); self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'cancelled')

    def test_cancel_close_race_and_closed_state_absorbing(self):
        m = machine_at('stopping'); cancel = oracle(request(m, 'wo.request-cancel')); close = oracle(request(m, 'run.close'))
        m.apply(cancel); self.no_apply(m, close, 'expected-current'); step(m, 'run.close')
        self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'cancelled')
        m = machine_at('stopping'); cancel = oracle(request(m, 'wo.request-cancel')); step(m, 'run.close')
        self.no_apply(m, cancel, 'expected-current'); self.no_apply(m, oracle(request(m, 'wo.request-cancel')), 'closed-root')
        step(m, 'wo.close'); self.assertEqual(m.snapshot()['workorder']['outcome'], 'succeeded')

    def test_pure_convergence_after_revocation_needs_handling_not_new_business_grant(self):
        m = machine_at('stopping'); env = oracle(request(m, 'run.close'))
        self.assertNotIn('authorization', [p['role'] for p in env['proofs']]); self.assertEqual(m.apply(env)['path'], 'A')
        m = machine_at('stopping'); self.no_apply(m, oracle(request(m, 'run.close'), {'handling': 'not-satisfied'}), 'predicate-handling')

    def test_progress_cannot_change_criteria_or_outcome_and_ownership_is_distinct(self):
        m = machine_at('running'); before = m.snapshot()['runs']['root']; step(m, 'run.record-progress'); after = m.snapshot()['runs']['root']
        self.assertEqual(before['ownership'], after['ownership']); self.assertNotEqual(before['generation'], after['generation'])
        envelope = oracle(request(m, 'run.record-progress')); envelope['request']['data']['criteria'] = criteria('relaxed')
        self.rejects('schema', m.apply, envelope)

    def test_observations_and_late_usage_cannot_reopen_or_finalize(self):
        m = machine_at('closed'); before = m.snapshot()
        for observation in ('late-usage', 'callback-success', 'client-disconnect', 'timeout', 'audit', 'model-completed'):
            self.assertFalse(m.observation(observation)['state_changed']); self.assertEqual(m.snapshot(), before)
        self.no_apply(m, oracle(request(m, 'wo.close'), {'failure': 'satisfied'}), 'late-conflicting-evidence')

    def test_control_sequence_is_current_and_intervention_reduces_only(self):
        m = machine_at('running'); first = request(m, 'run.request-suspend'); step_result = m.apply(oracle(first)); self.assertEqual(step_result['path'], 'A')
        step(m, 'run.confirm-suspend'); step(m, 'run.resume'); step(m, 'run.activate')
        req = request(m, 'run.request-suspend'); req['control'] = first['control']; self.no_apply(m, oracle(req), 'control-sequence')
        self.assertEqual(step(m, 'run.request-suspend', data={'mode': 'intervention'})['path'], 'A')

    def test_strict_json_and_closed_offline_schema(self):
        self.rejects('duplicate-key', v.common.parse_json, b'{"a":1,"a":2}')
        self.rejects('bom', v.common.parse_json, b'\xef\xbb\xbf{}')
        self.rejects('number-domain', v.common.parse_json, b'{"x":NaN}')
        m = machine_at(); env = oracle(request(m, 'run.activate')); env['extra'] = True
        self.rejects('schema', m.apply, env)
        env.pop('extra'); env['request']['expected'][0]['digest'] += '0'; self.rejects('schema', m.apply, env)
        data = v.common.read_json(ROOT / 'schemas/execution.schema.json'); data['$ref'] = 'https://untrusted/schema'
        with patch.object(v.common, 'read_json', return_value=data): self.rejects('schema-reference', v.Schemas)

    def test_requested_atomic_phase_set_must_be_exact(self):
        for mutation in ('missing', 'wrong', 'extra', 'reorder'):
            m = v.Machine(); req = request(m, 'wo.create')
            if mutation == 'missing': req['result_phases'].pop()
            elif mutation == 'wrong': req['result_phases'][0]['phase'] = 'closed'
            elif mutation == 'extra': req['result_phases'][0]['id'] = 'another-workorder'
            else: req['result_phases'].reverse()
            self.no_apply(m, oracle(req), 'result-phase-binding')
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root')
        req = request(m, 'run.handoff', peer='child'); req['result_phases'].pop()
        self.no_apply(m, oracle(req), 'result-phase-binding')

    def test_applied_snapshot_contains_all_claims_and_disposition(self):
        m = v.Machine(); req = request(m, 'wo.create'); env = oracle(req); result = m.apply(env); state = m.snapshot()
        self.assertEqual(set(state['identity_claims']), {'workorder:work', 'run:root'})
        self.assertEqual(state['admission_claim']['source'], next(p['ref'] for p in env['proofs'] if p['role'] == 'admission'))
        self.assertEqual(state['applied_dispositions'][req['idempotency']], result)
        self.assertEqual(state['decisions'][req['idempotency']], env['decision'])
        self.assertTrue(m.observation('conflicting-evidence')['requires_governed_result_recheck'])

    def test_decision_ref_is_verified_before_binding_and_stale_is_unresolved(self):
        m = v.Machine(); env = oracle(request(m, 'wo.create')); env['decision']['ref']['digest'] = 'sha256:' + 'f' * 64
        self.rejects('decision-digest', m.apply, env); self.assertIsNone(m.snapshot()['workorder'])
        env = oracle(request(m, 'wo.create')); env['decision']['current'] = False; seal_decision(env)
        result = self.no_apply(m, env, 'stale-decision'); self.assertEqual(result['disposition'], 'unresolved')

    def test_handoff_ancestor_sibling_and_grandchild_reject(self):
        m = machine_at('running', children=True)
        step(m, 'run.spawn', run='child', peer='root', data={'criteria': criteria('child-criteria')})
        step(m, 'run.spawn', run='sibling', peer='root', data={'role': 'optional'})
        step(m, 'run.activate', run='child')
        step(m, 'run.spawn', run='grandchild', peer='child')
        for run, peer in [('root', 'grandchild'), ('child', 'root'), ('child', 'sibling'), ('child', 'child')]:
            self.no_apply(m, oracle(request(m, 'run.handoff', run=run, peer=peer)), 'direct-child')

    def test_required_child_independent_cancel_is_not_hidden_by_later_parent_cancel(self):
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root')
        step(m, 'run.request-stop', run='child', data={'reason': 'cancel', 'mode': 'control'})
        step(m, 'run.close', run='child'); step(m, 'wo.request-cancel'); step(m, 'run.close')
        self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'failed')

    def test_child_purpose_and_negative_contraction_cannot_expand(self):
        m = machine_at('running', children=True)
        for role in ('grant_contraction', 'accounting_contraction', 'criteria_contraction'):
            self.no_apply(m, oracle(request(m, 'run.spawn', run='child', peer='root'), {role: 'not-satisfied'}), 'predicate-' + role)
        child_criteria = criteria('changed', roles=[]); child_criteria['purpose'] = 'different-purpose'
        child_criteria['ref']['digest'] = v.digest({k: value for k, value in child_criteria.items() if k != 'ref'})
        self.no_apply(m, oracle(request(m, 'run.spawn', run='child', peer='root', data={'criteria': child_criteria})), 'child-purpose')

    def test_exact_digest_tokens_for_all_opaque_refs_and_request_bindings(self):
        mutations = (lambda x: x + '\n', lambda x: x + '0', lambda x: x[:-1],
                     lambda x: 'sha256:' + 'A' * 64, lambda x: 'sha256:' + 'g' * 64)
        for op, phase, field in [('wo.create', None, 'grant'), ('wo.create', None, 'accounting'),
                                 ('run.activate', 'ready', 'fencing'), ('run.close', 'stopping', 'result')]:
            for mutate in mutations:
                m = machine_at(phase) if phase else v.Machine()
                req = request(m, op)
                if field == 'result': req['data'][field] = entity('result', 'result')
                req['data'][field]['digest'] = mutate(req['data'][field]['digest'])
                before = m.snapshot(); self.rejects('schema', m.apply, oracle(req)); self.assertEqual(m.snapshot(), before)
        for mutate in mutations:
            m = v.Machine(); req = request(m, 'wo.create')
            req['data']['cuts'][0]['digest'] = mutate(req['data']['cuts'][0]['digest'])
            self.rejects('schema', m.apply, oracle(req))
            for binding in ('decision', 'proof'):
                env = oracle(request(m, 'wo.create')); item = env['decision'] if binding == 'decision' else env['proofs'][0]
                item['request_digest'] = mutate(item['request_digest'])
                self.rejects('schema', m.apply, env)

    def test_decimal_revisions_and_control_sequences_reject_non_digits(self):
        for suffix in ('\n', '\r', ' ', '\t'):
            m = machine_at('running'); req = request(m, 'run.request-suspend'); req['control']['sequence'] += suffix
            self.rejects('schema', m.apply, oracle(req))
            req = request(m, 'run.activate'); req['data']['fencing']['revision'] += suffix
            self.rejects('schema', m.apply, oracle(req))

    def test_immutable_reference_binding_for_predicate_roles_and_opaque_inputs(self):
        m = v.Machine(); initial = oracle(request(m, 'wo.create')); m.apply(initial)
        for old_role in ('admission', 'source_cuts'):
            old = next(p['ref'] for p in initial['proofs'] if p['role'] == old_role)
            env = oracle(request(m, 'run.activate')); proof = next(p for p in env['proofs'] if p['role'] == 'authorization')
            proof['ref'].update(id=old['id'], revision=old['revision'])
            env['decision']['inputs'] = [p['ref'] for p in env['proofs']]; seal_decision(env)
            before = m.snapshot(); self.rejects('reference-rebind', m.apply, env); self.assertEqual(m.snapshot(), before)
        for field in ('grant', 'accounting'):
            m = machine_at('running', children=True)
            value = copy.deepcopy(m.snapshot()['runs']['root'][field]); value['digest'] = 'sha256:' + 'f' * 64
            env = oracle(request(m, 'run.spawn', run='child', peer='root', data={field: value}))
            before = m.snapshot(); self.rejects('reference-rebind', m.apply, env); self.assertEqual(m.snapshot(), before)
        m = machine_at('running'); cut = copy.deepcopy(m.snapshot()['runs']['root']['cuts'][0]); cut['digest'] = 'sha256:' + 'f' * 64
        self.rejects('reference-rebind', m.apply, oracle(request(m, 'run.record-progress', data={'cuts': [cut]})))
        same = copy.deepcopy(m.snapshot()['runs']['root']['cuts'])
        self.assertEqual(step(m, 'run.record-progress', data={'cuts': same})['path'], 'A')
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root')
        fence = copy.deepcopy(m.snapshot()['runs']['root']['fencing']); fence['digest'] = 'sha256:' + 'f' * 64
        self.rejects('reference-rebind', m.apply, oracle(request(m, 'run.handoff', peer='child', data={'fencing': fence})))
        step(m, 'run.request-stop', run='child'); result_ref = entity('result', 'shared-result')
        step(m, 'run.close', run='child', data={'result': result_ref}); step(m, 'run.request-stop')
        changed = copy.deepcopy(result_ref); changed['digest'] = 'sha256:' + 'f' * 64
        self.rejects('reference-rebind', m.apply, oracle(request(m, 'run.close', data={'result': changed})))
        self.assertEqual(step(m, 'run.close', data={'result': result_ref})['path'], 'A')

    def test_criteria_wait_and_checkpoint_reference_rebindings_fail(self):
        m = machine_at('running', children=True)
        step(m, 'run.spawn', run='child', peer='root')
        altered = copy.deepcopy(m.snapshot()['runs']['child']['criteria']); altered['allow_no_result'] = False
        altered['ref']['digest'] = v.digest({k: value for k, value in altered.items() if k != 'ref'})
        self.rejects('reference-rebind', m.apply, oracle(request(m, 'run.spawn', run='other', peer='root', data={'role': 'optional', 'criteria': altered})))
        m = machine_at('waiting'); old = copy.deepcopy(m.snapshot()['runs']['root']['wait']['ref']); step(m, 'run.continue-wait')
        old['digest'] = 'sha256:' + 'f' * 64
        self.rejects('reference-rebind', m.apply, oracle(request(m, 'run.await', data={'wait': old})))
        m = machine_at('suspended'); cp = copy.deepcopy(m.snapshot()['runs']['root']['checkpoint']); cp['digest'] = 'sha256:' + 'f' * 64
        self.rejects('reference-rebind', m.apply, oracle(request(m, 'run.resume', data={'checkpoint': cp})))

    def test_cancellation_propagation_uses_exact_committed_ancestor_source(self):
        for mode in ('protective', 'control', 'intervention'):
            m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root'); step(m, 'wo.request-cancel')
            origin = m.snapshot()['runs']['root']['cancel_sources'][0]; source = m.snapshot()['decisions'][origin]['ref']
            env = oracle(request(m, 'run.request-stop', run='child', data={'reason': 'cancel', 'mode': mode, 'cancellation_source': source}))
            self.assertEqual(m.apply(env)['path'], 'A'); step(m, 'run.close', run='child'); step(m, 'run.close')
            self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'cancelled')
        m = machine_at('running', children=True); step(m, 'run.spawn', run='child', peer='root'); step(m, 'wo.request-cancel')
        self.no_apply(m, oracle(request(m, 'run.request-stop', run='child', data={'reason': 'cancel', 'mode': 'protective', 'cancellation_source': entity('decision', 'foreign')})), 'cancellation-source')
        self.no_apply(m, oracle(request(m, 'run.request-stop', run='child', data={'reason': 'cancel', 'mode': 'protective'})), 'cancellation-authority')
        source = next(iter(m.snapshot()['decisions'].values()))['ref']  # creation, not cancellation
        self.no_apply(m, oracle(request(m, 'run.request-stop', run='child', data={'reason': 'cancel', 'mode': 'protective', 'cancellation_source': source})), 'cancellation-source')
        step(m, 'run.request-stop', run='child')
        origin = m.snapshot()['runs']['root']['cancel_sources'][0]; source = m.snapshot()['decisions'][origin]['ref']
        self.assertEqual(step(m, 'run.record-drain', run='child', data={'reason': 'cancel', 'mode': 'protective', 'cancellation_source': source})['path'], 'A')
        step(m, 'run.close', run='child'); step(m, 'run.close'); self.assertEqual(m.snapshot()['runs']['root']['outcome'], 'cancelled')

    def test_audit_identity_binds_source_and_order_not_equal_disposition_shape(self):
        m = v.Machine(); envelopes = [oracle(request(m, 'wo.create')) for _ in range(2)]
        for env in envelopes:
            env['decision']['disposition'] = 'refuse'; seal_decision(env); m.apply(env)
        before = m.snapshot(); one, two = [env['request']['idempotency'] for env in envelopes]
        first = m.audit('audit', one); self.assertEqual(m.audit('audit', one), first)
        self.rejects('audit-conflict', m.audit, 'audit', two)
        second = m.audit('audit-two', two)
        self.assertEqual((first['order'], second['order']), ('1', '2'))
        self.assertNotEqual(first['decision'], second['decision']); self.assertEqual(m.snapshot(), before)

    def test_every_positive_row_common_binding_decision_race_and_replay_negatives(self):
        positives = positive_cases(); self.assertEqual(len(positives), 17)
        for op, (original, positive) in positives.items():
            for field, value in [('run', 'wrong-run'), ('workorder', 'wrong-workorder'), ('lineage', ['b', 'c', 't', 'p'])]:
                m = copy.deepcopy(original); env = copy.deepcopy(positive); env['request'][field] = value
                self.no_apply(m, env, 'decision-request-binding')
            for disposition in ('refuse', 'unknown'):
                m = copy.deepcopy(original); env = copy.deepcopy(positive); env['decision']['disposition'] = disposition; seal_decision(env)
                self.no_apply(m, env, 'decision-' + disposition)
            m = copy.deepcopy(original); env = copy.deepcopy(positive); env['decision']['current'] = False; seal_decision(env)
            self.no_apply(m, env, 'stale-decision')
            m = copy.deepcopy(original); env = copy.deepcopy(positive); env['decision']['ref']['digest'] = 'sha256:' + '0' * 64
            self.rejects('decision-digest', m.apply, env); self.assertEqual(m.snapshot(), original.snapshot())
            m = copy.deepcopy(original); req = copy.deepcopy(positive['request'])
            if req['expected']: req['expected'].pop()
            else: req['expected'].append(entity('workorder', 'missing'))
            self.no_apply(m, oracle(req), 'expected-current')
            m = copy.deepcopy(original); first = m.apply(positive); self.assertEqual(first['path'], 'A')
            after = m.snapshot(); self.assertEqual(m.apply(positive), first); self.assertEqual(m.snapshot(), after)
            env = copy.deepcopy(positive); env['request']['actor'] = 'changed-actor'
            self.rejects('idempotency-payload-conflict', m.apply, env); self.assertEqual(m.snapshot(), after)

    def test_all_unlisted_workorder_phase_edges_fail(self):
        allowed = {'create': {'absent'}, 'request-cancel': {'open', 'closing'}, 'begin-termination': {'open'},
                   'record-convergence': {'closing'}, 'close': {'closing'}}
        for phase in ('absent', 'open', 'closing', 'closed'):
            for action, valid in allowed.items():
                if phase in valid: continue
                m = v.Machine() if phase == 'absent' else machine_at('ready' if phase == 'open' else 'stopping' if phase == 'closing' else 'closed')
                if phase == 'closed': step(m, 'wo.close')
                self.no_apply(m, oracle(request(m, 'wo.' + action)), 'expected-absence' if action == 'create' else 'workorder-binding' if phase == 'absent' else 'phase-edge')

    def test_launcher_exact_r27_and_no_historical_blueprint_fallback(self):
        self.assertEqual(launcher.REVISION, 'veronica-blueprint-kernel-v1-revision-0027')
        launcher.blueprint_check()
        self.assertEqual(hashlib.sha256((launcher.BLUEPRINT / 'verify_revision.py').read_bytes()).hexdigest(), launcher.VERIFIER_SHA)


if __name__ == '__main__': unittest.main()
