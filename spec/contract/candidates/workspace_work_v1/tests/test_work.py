"""CT121: work admission and native restrictions on one actual Execution owner."""

import copy
import hashlib
import unittest

import validate_work as w


c, e = w.c, w.e


def work_event(owner, identity='ct121-work'):
    """A new BP03 decision over the exact active command and native current."""
    state = owner.snapshot()
    run = state['runs']['root']
    request = dict(operation='admit-workspace-merge', idempotency=identity,
                   assignment=owner.assignment()['ref'],
                   merge=owner.assignment()['payload']['merge'],
                   current_workorder=state['current']['workorder:work'],
                   current_run=state['current']['run:root'],
                   ownership=run['ownership'])
    payload = dict(issuer='BP03-Authorization', key=owner.key(),
                   command=w.command_digest(request), source=c.digest(owner.source_basis()),
                   inputs=w.contract_inputs(), grant=run['grant'], accounting=run['accounting'],
                   predicates={name: True for name in w.PREDICATES}, current=True, allowed=True)
    return dict(request=request, authorization=c.record(
        'workspace-work-authorization', w.authorization_id(owner.key()), payload))


def reseal(event):
    row = event['authorization']
    event['authorization'] = c.record(row['ref']['kind'], row['ref']['id'], row['payload'],
                                      row['ref']['revision'])
    return event


def native_event(owner, case, operation, *, identity=None, data=None):
    """Original CT06 request/oracle, with the actual CT118 actor and lineage."""
    if data is None and operation in ('run.record-progress', 'run.await', 'run.continue-wait',
                                      'run.confirm-suspend', 'run.resume'):
        data = {'cuts': [case['fork_cut']]}
    fixture = case['execution_fixtures']
    request = fixture.request(owner, operation, data=data, identity=identity)
    request['actor'] = case['sources']['execution'][0]['request']['actor']
    request['lineage'] = copy.deepcopy(case['sources']['execution'][0]['request']['lineage'])
    return fixture.oracle(request)


class WorkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        w.check_source()
        fixtures = w.launcher.active_fixtures()
        fixtures.ActiveTests.setUpClass()
        cls.active_fixture = fixtures.ActiveTests()
        cls.active_case = cls.active_fixture.case
        active_owner = cls.active_fixture.owner()
        cls.active_result = active_owner.activate(cls.active_fixture.event(active_owner))
        cls.source = dict(sources=copy.deepcopy(cls.active_case['sources']),
                          allocation_history=cls.active_case['allocation_owner'].history(),
                          current=copy.deepcopy(cls.active_fixture.current_sources),
                          history=active_owner.history())
        cls.base = w.Model(copy.deepcopy(cls.source), w.contract_inputs())

    def owner(self, source=None, history=()):
        if source is None and not history:
            return copy.deepcopy(self.base)
        return w.Model(copy.deepcopy(self.source if source is None else source),
                       w.contract_inputs(), copy.deepcopy(history))

    def reject(self, owner, event, *, native=False):
        before, journal = owner.snapshot(), owner.history()
        with self.assertRaises(w.ERRORS):
            (owner.apply if native else owner.admit)(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), journal)

    def native(self, owner, operation, *, identity=None, data=None):
        event = native_event(owner, self.active_case, operation, identity=identity, data=data)
        return event, owner.apply(copy.deepcopy(event))

    def test_actual_active_source_and_one_inherited_owner(self):
        owner = self.owner()
        self.assertIsInstance(owner, e.Machine)
        self.assertEqual(len(self.source['allocation_history']), 3)
        self.assertEqual(len(self.source['history']), 2)
        self.assertEqual(owner.assignment()['ref'], self.active_result['current'])
        progress_current = self.active_fixture.progress_snapshot['current']
        self.assertEqual(owner.current(), [progress_current[key] for key in sorted(progress_current)])
        self.assertEqual(owner.snapshot()['runs']['root']['phase'], 'running')
        self.assertEqual(owner.snapshot()['runs']['root']['ownership'], '1')
        self.assertEqual(owner.snapshot()['current']['run:root']['revision'], '3')
        self.assertEqual(self.active_result['record']['payload']['bounds']
                         ['originating_execution']['revision'], '2')
        self.assertIsNone(owner.admission())
        self.assertIsNone(owner.outstanding())
        for change in ('allocation', 'active', 'pending'):
            with self.subTest(change=change):
                invalid = copy.deepcopy(self.source)
                if change == 'allocation':
                    invalid['allocation_history'] = invalid['allocation_history'][:-1]
                elif change == 'active':
                    invalid['history'] = invalid['history'][:1]
                else:
                    invalid['history'] = invalid['history'][1:]
                with self.assertRaises(w.ERRORS):
                    self.owner(source=invalid)

    def test_exact_command_record_causality_and_limited_grants(self):
        owner = self.owner()
        before = owner.current()
        before_slots = owner.snapshot()['current']
        event = work_event(owner)
        result = owner.admit(copy.deepcopy(event))
        payload = result['record']['payload']
        active = owner.assignment()['payload']
        self.assertEqual(payload['assignment'], owner.assignment()['ref'])
        self.assertEqual(payload['merge'], active['merge'])
        self.assertEqual(payload['merge_digest'], active['bounds']['merge_digest'])
        self.assertEqual(payload['merge_digest'], c.digest(self.source['sources']['merge']))
        self.assertEqual(payload['merge_command_digest'], c.digest(event['request']['merge']))
        self.assertNotEqual(payload['merge_digest'], payload['merge_command_digest'])
        self.assertEqual(payload['originating_execution'], active['bounds']['originating_execution'])
        self.assertEqual(payload['active_execution'], active['current_execution'])
        self.assertEqual(payload['current_execution'], dict(workorder=before_slots['workorder:work'],
                                                              run=before_slots['run:root'], ownership='1'))
        for name in ('allocation', 'lease', 'holder_binding'):
            self.assertEqual(payload[name], active[name])
        raw = w.source_bytes(self.source)
        expected_basis = {
            name: (['sha256:' + hashlib.sha256(segment).hexdigest() for segment in value]
                   if type(value) is list else 'sha256:' + hashlib.sha256(value).hexdigest())
            for name, value in raw.items()}
        self.assertEqual(owner.source_basis(), expected_basis)
        self.assertEqual(payload['source'], c.digest(expected_basis))
        self.assertEqual(payload['command'], w.command_digest(event['request']))
        self.assertEqual(payload['authorization'], event['authorization']['ref'])
        self.assertEqual(result['obligation']['payload']['command'],
                         payload['merge_command_digest'])
        self.assertEqual(result['grants'], w.GRANTS)
        self.assertEqual({name for name, granted in result['grants'].items() if granted},
                         {'lease_allocated', 'holder_bound', 'writer_assigned',
                          'active_assignment', 'execution_admitted'})
        self.assertTrue(all(type(value) is bool for value in result['grants'].values()))
        self.assertFalse(result['workspace_applied'])
        self.assertTrue(result['bp04_obligation_retained'])
        self.assertEqual(owner.current(), before)

    def test_admission_outstanding_publication_and_no_phase_advance(self):
        owner = self.owner()
        before = owner.snapshot()
        result = owner.admit(work_event(owner))
        after = owner.snapshot()
        self.assertEqual(owner.admission(), result['record'])
        self.assertEqual(owner.outstanding(), result['obligation'])
        self.assertEqual(owner.publication(), result['publication'])
        self.assertEqual(owner.resolve(result['record']['ref']), result['record']['payload'])
        self.assertEqual(owner.resolve(result['obligation']['ref']), result['obligation']['payload'])
        self.assertEqual(result['obligation']['payload']['state'], 'outstanding')
        self.assertEqual(result['obligation']['payload']['admission'], result['record']['ref'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(after['current'], before['current'])
        self.assertEqual(after['runs'], before['runs'])
        self.assertEqual(after['workorder'], before['workorder'])
        self.assertEqual(after['history'][-2:], [result['record'], result['obligation']])
        self.assertEqual([x['type'] for x in owner.history()], ['admission'])

    def test_same_owner_progress_refreshes_current_before_admission(self):
        owner = self.owner()
        old = owner.snapshot()['current']['run:root']
        event, native = self.native(owner, 'run.record-progress')
        self.assertEqual(native['path'], 'A')
        self.assertEqual(native['disposition'], 'applied')
        self.assertEqual(owner.snapshot()['current']['run:root']['revision'], '4')
        self.assertNotEqual(owner.snapshot()['current']['run:root'], old)
        self.assertEqual(owner.snapshot()['runs']['root']['ownership'], '1')
        result = owner.admit(work_event(owner))
        self.assertEqual(result['record']['payload']['current_execution']['run'],
                         owner.snapshot()['current']['run:root'])
        self.assertEqual([x['type'] for x in owner.history()], ['native', 'admission'])
        self.assertEqual(owner.history()[0]['event'], event)

    def test_stale_current_refs_and_ownership_reject_with_rehashed_decision(self):
        for field in ('current_run', 'current_workorder', 'ownership'):
            with self.subTest(field=field):
                owner = self.owner()
                stale = work_event(owner)
                _, applied = self.native(owner, 'run.record-progress')
                self.assertEqual(applied['path'], 'A')
                event = work_event(owner)
                event['request'][field] = (stale['request'][field] if field == 'current_run'
                                           else self.active_case['execution_fixtures'].entity(
                                               'workorder', 'foreign') if field == 'current_workorder'
                                           else '2')
                event['authorization']['payload']['command'] = w.command_digest(event['request'])
                self.reject(owner, reseal(event))
        owner = self.owner()
        event = work_event(owner)
        event['request']['merge']['idempotency'] = 'other-merge'
        event['authorization']['payload']['command'] = w.command_digest(event['request'])
        self.reject(owner, reseal(event))
        event = work_event(owner)
        event['request']['assignment'] = self.active_case['pending_result']['current']
        event['authorization']['payload']['command'] = w.command_digest(event['request'])
        self.reject(owner, reseal(event))
        for changed in (dict(work_event(owner)['request'], extra=True),
                        {k: v for k, v in work_event(owner)['request'].items() if k != 'merge'}):
            event = work_event(owner)
            event['request'] = changed
            self.reject(owner, event)
        drift = self.owner()
        _, advanced = self.native(drift, 'run.record-progress', data={
            'cuts': [self.active_case['execution_fixtures'].entity('cut', 'other-cut')]})
        self.assertEqual(advanced['path'], 'A')
        self.reject(drift, work_event(drift))
        actor_owner = self.owner()
        request = self.active_case['execution_fixtures'].request(
            actor_owner, 'run.record-progress', data={'cuts': [self.active_case['fork_cut']]})
        request['actor'] = 'foreign-actor'
        request['lineage'] = copy.deepcopy(self.active_case['sources']['execution'][0]
                                           ['request']['lineage'])
        self.reject(actor_owner, self.active_case['execution_fixtures'].oracle(request), native=True)

    def test_waiting_rejects_then_native_continue_wait_permits(self):
        owner = self.owner()
        _, waiting = self.native(owner, 'run.await')
        self.assertEqual(waiting['path'], 'A')
        self.assertEqual(owner.snapshot()['runs']['root']['phase'], 'waiting')
        self.reject(owner, work_event(owner))
        _, resumed = self.native(owner, 'run.continue-wait')
        self.assertEqual(resumed['path'], 'A')
        self.assertEqual(owner.snapshot()['runs']['root']['phase'], 'running')
        self.assertTrue(owner.admit(work_event(owner))['fresh'])

    def test_suspend_checkpoint_ready_and_new_ownership_reject(self):
        owner = self.owner()
        phases = [('run.request-suspend', 'suspending'),
                  ('run.confirm-suspend', 'suspended'),
                  ('run.resume', 'ready'), ('run.activate', 'running')]
        for operation, phase in phases:
            event, result = self.native(owner, operation)
            self.assertEqual(result['path'], 'A', event)
            self.assertEqual(owner.snapshot()['runs']['root']['phase'], phase)
            self.reject(owner, work_event(owner))
        self.assertEqual(owner.snapshot()['runs']['root']['ownership'], '2')
        self.assertEqual(len(owner.history()), 4)

    def test_workorder_closing_stopping_and_closed_reject(self):
        owner = self.owner()
        for operation, run_phase, wo_phase in (
                ('wo.begin-termination', 'stopping', 'closing'),
                ('run.close', 'closed', 'closing'),
                ('wo.close', 'closed', 'closed')):
            _, result = self.native(owner, operation)
            self.assertEqual(result['path'], 'A')
            self.assertEqual(owner.snapshot()['runs']['root']['phase'], run_phase)
            self.assertEqual(owner.snapshot()['workorder']['phase'], wo_phase)
            self.reject(owner, work_event(owner))

    def test_each_bp03_predicate_independently_required(self):
        self.assertEqual(len(w.PREDICATES), 8)
        for name in w.PREDICATES:
            with self.subTest(predicate=name):
                owner = self.owner()
                event = work_event(owner)
                event['authorization']['payload']['predicates'][name] = False
                self.reject(owner, reseal(event))
        for damage in ('unknown', 'missing', 'extra'):
            with self.subTest(closed_predicate_shape=damage):
                owner = self.owner()
                event = work_event(owner)
                predicates = event['authorization']['payload']['predicates']
                if damage == 'unknown':
                    predicates['operation'] = None
                elif damage == 'missing':
                    del predicates['policy']
                else:
                    predicates['extra'] = True
                self.reject(owner, reseal(event))

    def test_bp03_current_allowed_key_source_command_and_inputs(self):
        for field, changed in (
                ('current', False), ('allowed', False),
                ('key', dict(self.base.key(), workorder='foreign')),
                ('source', c.digest('wrong-source')), ('command', c.digest('wrong-command')),
                ('inputs', dict(w.contract_inputs(), digest=c.digest('wrong-inputs')))):
            with self.subTest(field=field):
                owner = self.owner()
                event = work_event(owner)
                event['authorization']['payload'][field] = changed
                self.reject(owner, reseal(event))

    def test_bp03_grant_accounting_and_old_authorizations_cannot_substitute(self):
        for field in ('grant', 'accounting'):
            with self.subTest(field=field):
                owner = self.owner()
                event = work_event(owner)
                event['authorization']['payload'][field] = self.active_case['execution_fixtures'].entity(field, 'foreign')
                self.reject(owner, reseal(event))
        for old in (self.active_case['pending_event']['authorization'],
                    self.active_case['allocation_event']['authorization'],
                    self.active_case['allocation_event']['holder_authorization'],
                    self.source['history'][1]['authorization']):
            owner = self.owner()
            event = work_event(owner)
            event['authorization'] = copy.deepcopy(old)
            self.reject(owner, event)

    def test_restriction_first_prevents_new_admission(self):
        for operation in ('run.request-suspend', 'run.request-stop', 'wo.begin-termination'):
            with self.subTest(operation=operation):
                owner = self.owner()
                _, result = self.native(owner, operation)
                self.assertEqual(result['path'], 'A')
                self.reject(owner, work_event(owner))
                self.assertIsNone(owner.outstanding())

    def test_admission_first_allows_restriction_and_keeps_obligation(self):
        for operation in ('run.request-suspend', 'run.request-stop', 'wo.begin-termination'):
            with self.subTest(operation=operation):
                owner = self.owner()
                admitted = owner.admit(work_event(owner))
                _, native = self.native(owner, operation)
                self.assertEqual(native['path'], 'A')
                self.assertEqual(owner.outstanding(), admitted['obligation'])
                self.assertEqual(owner.admission(), admitted['record'])
                self.assertEqual(owner.snapshot()['workspace_work']['result']['obligation'],
                                 admitted['obligation'])

    def test_positive_old_owner_fence_cannot_confirm_with_outstanding_work(self):
        owner = self.owner()
        admitted = owner.admit(work_event(owner))
        _, reduction = self.native(owner, 'run.request-suspend')
        self.assertEqual(reduction['path'], 'A')
        before = owner.current()
        event, result = self.native(owner, 'run.confirm-suspend')
        self.assertEqual(result['path'], 'B')
        self.assertEqual(result['disposition'], 'unresolved')
        self.assertEqual(result['code'], 'workspace-work-outstanding')
        self.assertTrue(next(proof for proof in event['proofs']
                             if proof['role'] == 'old_owner_fenced')['status'] == 'satisfied')
        self.assertEqual(owner.current(), before)
        self.assertIsNone(owner.snapshot()['runs']['root']['checkpoint'])
        self.assertEqual(owner.outstanding(), admitted['obligation'])

    def test_positive_effects_cannot_close_run_or_workorder(self):
        owner = self.owner()
        admitted = owner.admit(work_event(owner))
        _, reduction = self.native(owner, 'wo.begin-termination')
        self.assertEqual(reduction['path'], 'A')
        before = owner.current()
        for operation in ('run.close', 'wo.close'):
            event, result = self.native(owner, operation)
            self.assertEqual((result['path'], result['disposition'], result['code']),
                             ('B', 'unresolved', 'workspace-work-outstanding'))
            self.assertEqual(next(proof for proof in event['proofs']
                                  if proof['role'] == 'effects')['status'], 'satisfied')
            self.assertEqual(owner.current(), before)
            self.assertEqual(owner.outstanding(), admitted['obligation'])
        self.assertEqual(owner.snapshot()['runs']['root']['phase'], 'stopping')
        self.assertEqual(owner.snapshot()['workorder']['phase'], 'closing')

    def test_exact_retries_are_historical_even_after_restriction(self):
        owner = self.owner()
        event = work_event(owner)
        first = owner.admit(copy.deepcopy(event))
        reduction, reduced = self.native(owner, 'run.request-suspend')
        self.assertEqual(reduced['path'], 'A')
        journal, current, publication = owner.history(), owner.current(), owner.publication()
        replay = owner.admit(copy.deepcopy(event))
        self.assertEqual(replay, dict(first, fresh=False, historical=True))
        native_replay = owner.apply(copy.deepcopy(reduction))
        self.assertEqual(native_replay, dict(reduced, historical=True))
        self.assertEqual(owner.history(), journal)
        self.assertEqual(owner.current(), current)
        self.assertEqual(owner.publication(), publication)

    def test_second_work_identity_and_native_identity_collision_reject(self):
        owner = self.owner()
        first = work_event(owner, 'ct121-one')
        owner.admit(copy.deepcopy(first))
        self.reject(owner, work_event(owner, 'ct121-two'))
        self.reject(owner, native_event(owner, self.active_case, 'run.record-progress',
                                        identity='ct121-one'), native=True)
        other = self.owner()
        native, result = self.native(other, 'run.record-progress', identity='ct121-taken')
        self.assertEqual(result['path'], 'A')
        self.reject(other, work_event(other, 'ct121-taken'))
        self.assertEqual(other.history()[0]['event'], native)

    def test_complete_mixed_restore_and_native_b_knowledge(self):
        owner = self.owner()
        progress, applied = self.native(owner, 'run.record-progress')
        self.assertEqual(applied['path'], 'A')
        work = work_event(owner)
        admitted = owner.admit(copy.deepcopy(work))
        suspension, restricted = self.native(owner, 'run.request-suspend')
        self.assertEqual(restricted['path'], 'A')
        blocked, unresolved = self.native(owner, 'run.confirm-suspend')
        self.assertEqual(unresolved['path'], 'B')
        journal = owner.history()
        self.assertEqual([x['type'] for x in journal], ['native', 'admission', 'native', 'native'])
        for variant in (journal, tuple(journal)):
            restored = self.owner(history=variant)
            self.assertEqual(restored.snapshot(), owner.snapshot())
            self.assertEqual(restored.current(), owner.current())
            self.assertEqual(restored.outstanding(), admitted['obligation'])
            self.assertEqual(restored.admit(copy.deepcopy(work))['historical'], True)
            self.assertEqual(restored.apply(copy.deepcopy(blocked))['historical'], True)
            self.assertEqual(restored.history(), journal)
        for invalid in (list(reversed(journal)), journal[:1] + journal[:1],
                        journal + [journal[-1]],
                        journal[:1] + [dict(journal[1], result=applied)] + journal[2:]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(w.ERRORS):
                    self.owner(history=invalid)
        self.assertEqual(journal[0]['event'], progress)
        self.assertEqual(journal[2]['event'], suspension)

    def test_fault_windows_and_detached_typed_seals(self):
        source = copy.deepcopy(self.source)
        owner = self.owner(source=source)
        source['sources']['execution'].clear()
        self.assertEqual(owner.snapshot(), self.base.snapshot())
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(fault=fault):
                owner = self.owner()
                event = work_event(owner)
                before = owner.snapshot()
                with self.assertRaises(w.SimulatedCrash) as caught:
                    owner.admit(copy.deepcopy(event), fault=fault)
                self.assertIs(caught.exception.committed, committed)
                self.assertEqual(owner.outstanding() is not None, committed)
                if not committed:
                    self.assertEqual(owner.snapshot(), before)
                    self.assertTrue(owner.admit(copy.deepcopy(event))['fresh'])
                else:
                    self.assertTrue(owner.admit(copy.deepcopy(event))['historical'])
                returned = owner.admission()
                stable = owner.snapshot()
                returned['payload']['state'] = 'changed'
                owner.history().clear()
                owner.current()[0]['id'] = 'changed'
                self.assertEqual(owner.snapshot(), stable)
        damaged = self.owner()
        damaged._source['history'].clear()
        with self.assertRaises(w.ERRORS):
            damaged.current()
        damaged = self.owner()
        damaged._state['workspace_work'] = {'forged': True}
        with self.assertRaises(w.ERRORS):
            damaged.snapshot()
        damaged = self.owner()
        damaged.admit(work_event(damaged))
        damaged._state['workspace_work']['result']['grants']['execution_admitted'] = 1
        with self.assertRaises(w.ERRORS):
            damaged.current()
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(native_fault=fault):
                owner = self.owner()
                event = native_event(owner, self.active_case, 'run.record-progress')
                before = owner.current()
                with self.assertRaises(w.SimulatedCrash) as caught:
                    owner.apply(copy.deepcopy(event), fault=fault)
                self.assertIs(caught.exception.committed, committed)
                self.assertEqual(owner.current() != before, committed)
                self.assertEqual(len(owner.history()), int(committed))
                replay = owner.apply(copy.deepcopy(event))
                self.assertEqual(replay['historical'], committed)
                self.assertEqual(replay['path'], 'A')

    def test_twenty_one_raw_segments_and_bounded_structures(self):
        actual = self.owner()
        for _ in range(4):
            _, result = self.native(actual, 'run.record-progress')
            self.assertEqual(result['path'], 'A')
        actual.admit(work_event(actual))
        self.assertEqual(len(w.journal_bytes(actual.history())), 5)
        max_tail, _ = w.launcher.active_fixtures().execution_tail(
            self.active_case, ['run.record-progress'] * 4)
        maximum = copy.deepcopy(self.source)
        maximum['current'] = dict(execution=max_tail,
                                  workspace=[copy.deepcopy(self.active_case['sources']['merge'])],
                                  read=w.launcher.active_fixtures().fresh_read(self.active_case, merged=True))
        raw = w.source_bytes(maximum)
        count = sum(len(value) if type(value) is list else 1 for value in raw.values())
        self.assertEqual(count, 16)
        self.assertEqual(count + len(w.journal_bytes(actual.history())), 21)
        self.assertTrue(all(len(segment) <= 65536 for value in raw.values()
                            for segment in (value if type(value) is list else [value])))
        self.assertTrue(all(len(segment) <= 65536 for segment in w.journal_bytes(actual.history())))
        with self.assertRaises(w.ERRORS):
            self.owner(source=maximum)
        journal = actual.history()
        for history in (journal + journal[:1],
                        journal[:3] + [journal[4], journal[4]],
                        journal[:4] + journal[:1],
                        [dict(type='bogus', event={}, result={})],
                        [dict(type='native', event={}, result={}, extra=True)]):
            with self.subTest(history=history):
                with self.assertRaises(w.ERRORS):
                    w.journal_bytes(history)
        cyclic = copy.deepcopy(self.source)
        cyclic['current']['execution'].append(cyclic)
        with self.assertRaises(w.ERRORS):
            w.source_bytes(cyclic)
        oversized = copy.deepcopy(self.source)
        oversized['current']['read']['padding'] = 'x' * 65537
        with self.assertRaises(w.ERRORS):
            self.owner(source=oversized)


if __name__ == '__main__':
    unittest.main()
