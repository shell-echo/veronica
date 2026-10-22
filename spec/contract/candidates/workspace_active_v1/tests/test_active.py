"""CT120: actual CT119, CT06 and CT07 sources for one Context activation."""

import copy
import unittest

import validate_active as v


c, p, a, e = v.c, v.p, v.a, v.e


def execution_tail(case, operations, *, data_edits=None, request_edit=None):
    """Continue the exact CT118 create/activate on its original CT06 owner."""
    fixtures = case['execution_fixtures']
    machine = e.Machine()
    for original in case['sources']['execution']:
        assert machine.apply(copy.deepcopy(original))['path'] == 'A'
    events = []
    for index, operation in enumerate(operations):
        data = ({'cuts': [case['fork_cut']]} if operation in (
            'run.record-progress', 'run.await', 'run.continue-wait',
            'run.confirm-suspend', 'run.resume') else {})
        if data_edits and index in data_edits:
            data.update(copy.deepcopy(data_edits[index]))
        request = fixtures.request(machine, operation, data=data,
                                   identity='ct120-tail-%d-%s' % (index, operation))
        request['actor'] = case['sources']['execution'][0]['request']['actor']
        request['lineage'] = copy.deepcopy(case['sources']['execution'][0]['request']['lineage'])
        if request_edit:
            request_edit(index, request)
        event = fixtures.oracle(request)
        result = machine.apply(copy.deepcopy(event))
        assert result['path'] == 'A' and result['disposition'] == 'applied', (operation, result)
        events.append(event)
    return events, machine.snapshot()


def fresh_read(case, *, merged=False, request_edit=None, return_result=False):
    """Read the actual fork or merge head with its complete native proof view."""
    producer = case['sources']['workspace']['producer']
    native = c.WorkspaceModel(copy.deepcopy(producer['seed']))
    assert native.apply(copy.deepcopy(producer['fork']))['applied']
    builder = copy.deepcopy(case['merge_builder'])
    head = copy.deepcopy(case['head'])
    if merged:
        result = native.apply(copy.deepcopy(case['sources']['merge']))
        assert result['applied'] and result['disposition'] == 'merged'
        head = result['head']
        # The successor refers to a merge-policy predicate in this full envelope.
        merge = case['sources']['merge']
        builder.records = copy.deepcopy(merge['database']['records'])
        builder.current = copy.deepcopy(merge['database']['current'])
        produced = next(row for row in native.snapshot()['records'] if row['ref'] == head)
        builder.records.append(copy.deepcopy(produced))
        builder.current = [ref for ref in builder.current if c.slot(ref) != c.slot(head)] + [head]
    row = next(row for row in native.snapshot()['records'] if row['ref'] == head)
    builder.request.update(operation='read', idempotency='ct120-fresh-%s' % merged,
                           source=head, expected=head, contribution=row['payload']['cut'],
                           result_cut=row['payload']['cut'])
    builder.request.pop('policy', None)
    builder.request.pop('outcome', None)
    if request_edit:
        request_edit(builder.request)
    read = builder.envelope()
    observed = native.apply(copy.deepcopy(read))
    assert observed['disposition'] == 'read' and not observed['applied'] and observed['head'] == head
    return (read, observed) if return_result else read


def activation_event(owner, case, snapshot, *, identity='ct120-active', request_edit=None):
    allocation = case['allocation_result']
    request = dict(operation='activate-workspace-writer', idempotency=identity,
                   expected=case['pending_result']['current'],
                   allocation=allocation['current'], lease=allocation['lease']['ref'],
                   holder_binding=allocation['holder_binding']['ref'],
                   current_workorder=snapshot['current']['workorder:work'],
                   current_run=snapshot['current']['run:root'],
                   ownership=snapshot['runs']['root']['ownership'], workspace=case['head'])
    if request_edit:
        request_edit(request)
    authorization = c.record('workspace-active-authorization', v.authorization_id(owner.key()),
                             dict(issuer='BP03-Authorization', key=owner.key(),
                                  command=v.command_digest(request),
                                  source_basis=owner.activation_basis(), current=True, allowed=True))
    return dict(request=request, authorization=authorization)


def reseal(event):
    row = event['authorization']
    event['authorization'] = c.record(row['ref']['kind'], row['ref']['id'], row['payload'],
                                      row['ref']['revision'])
    return event


class ActiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        fixtures = a.launcher.pending_fixtures()
        case = fixtures.source_case()
        pending = p.Model(copy.deepcopy(case['sources']), p.contract_inputs())
        pending_event = fixtures.pending_event(pending, case)
        pending_result = pending.propose(copy.deepcopy(pending_event))
        case.update(pending_event=pending_event, pending_result=pending_result)
        allocation = a.Model(copy.deepcopy(case['sources']), [pending_event], a.contract_inputs())
        allocation_event = v.launcher.allocation_fixtures().allocation_event(
            allocation, case, pending_result)
        allocation_result = allocation.allocate(copy.deepcopy(allocation_event))
        case.update(allocation_event=allocation_event, allocation_result=allocation_result,
                    allocation_owner=allocation)
        tail, snapshot = execution_tail(case, ['run.record-progress'])
        cls.case = case
        cls.progress_snapshot = snapshot
        read, cls.native_read_result = fresh_read(case, return_result=True)
        cls.current_sources = dict(execution=tail, workspace=[], read=read)
        cls.base = v.Model(copy.deepcopy(case['sources']), allocation.history(),
                           copy.deepcopy(cls.current_sources), v.contract_inputs(), [pending_event])

    def owner(self, current=None, allocation_history=None, history=None):
        if current is None and allocation_history is None and history is None:
            return copy.deepcopy(self.base)
        return v.Model(copy.deepcopy(self.case['sources']),
                       copy.deepcopy(self.case['allocation_owner'].history() if allocation_history is None
                                     else allocation_history),
                       copy.deepcopy(self.current_sources if current is None else current),
                       v.contract_inputs(),
                       copy.deepcopy([self.case['pending_event']] if history is None else history))

    def event(self, owner, snapshot=None, **kwargs):
        return activation_event(owner, self.case,
                                self.progress_snapshot if snapshot is None else snapshot, **kwargs)

    def rejected(self, owner, event):
        before = owner.snapshot()
        with self.assertRaises(v.ERRORS):
            owner.activate(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)

    def constructor_rejected(self, *, current=None, allocation_history=None, history=None):
        with self.assertRaises(v.ERRORS):
            self.owner(current, allocation_history, history)

    def test_actual_chain_same_context_identity_and_running_progress(self):
        owner = self.owner()
        result = owner.activate(self.event(owner))
        pending = self.case['pending_result']
        self.assertEqual(result['record']['ref']['id'], pending['current']['id'])
        self.assertEqual(result['current']['revision'], '2')
        self.assertEqual(result['record']['payload']['previous'], pending['current'])
        self.assertEqual(result['record']['payload']['bounds']['run']['revision'], '2')
        self.assertEqual(result['record']['payload']['current_execution']['run']['revision'], '3')
        self.assertEqual(result['record']['payload']['current_execution']['ownership'], '1')
        self.assertEqual(owner.current(), result['current'])
        self.assertEqual(owner.resolve(pending['current']), pending['record']['payload'])
        self.assertEqual(owner.resolve(result['current']), result['record']['payload'])

    def test_active_bounds_exact_bp04_refs_and_limited_grants(self):
        owner = self.owner()
        event = self.event(owner)
        result = owner.activate(copy.deepcopy(event))
        payload = result['record']['payload']
        pending = self.case['pending_result']['record']['payload']
        allocation = self.case['allocation_result']
        for field in ('bounds', 'merge', 'fork_source', 'workspace_cut', 'source_basis',
                      'native_execution', 'native_merge'):
            self.assertEqual(payload[field], pending[field])
        self.assertEqual((payload['allocation'], payload['lease'], payload['holder_binding']),
                         (allocation['current'], allocation['lease']['ref'],
                          allocation['holder_binding']['ref']))
        self.assertEqual(payload['activation_basis'], owner.activation_basis())
        self.assertEqual(payload['native_read_digest'], c.digest(self.native_read_result))
        self.assertEqual(payload['authorization'], event['authorization']['ref'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(result['publication'], owner.publication())
        self.assertFalse(result['workspace_applied'])
        self.assertTrue(result['bp04_obligation_retained'])
        self.assertEqual(result['grants'], v.GRANTS)
        self.assertTrue(all(value is True for name, value in result['grants'].items()
                            if name in ('lease_allocated', 'holder_bound', 'writer_assigned', 'active_assignment')))
        self.assertTrue(all(value is False for name, value in result['grants'].items()
                            if name not in ('lease_allocated', 'holder_bound', 'writer_assigned', 'active_assignment')))

    def test_empty_tail_still_uses_actual_initial_running_cut(self):
        events, snapshot = execution_tail(self.case, [])
        self.assertEqual(events, [])
        current = dict(execution=[], workspace=[], read=copy.deepcopy(self.current_sources['read']))
        owner = self.owner(current)
        result = owner.activate(self.event(owner, snapshot))
        self.assertEqual(result['record']['payload']['current_execution']['run'], self.case['run'])
        self.assertEqual(result['record']['payload']['current_execution']['ownership'], '1')

    def test_full_bp04_journal_and_foreign_pending_are_not_sources(self):
        original = self.case['allocation_owner'].history()
        self.assertEqual(len(original), 3)
        self.assertEqual(original[:2], self.case['sources']['workspace']['history'])
        self.assertEqual(original[2], self.case['allocation_event'])
        self.constructor_rejected(allocation_history=original[:2])
        altered = copy.deepcopy(original)
        altered[1], altered[2] = altered[2], altered[1]
        self.constructor_rejected(allocation_history=altered)
        parent = p.Model(copy.deepcopy(self.case['sources']), p.contract_inputs())
        other = a.launcher.pending_fixtures().pending_event(parent, self.case,
            request_edit=lambda q: q.update(holder=self.case['context_fixtures'].ext('worker', 'foreign')))
        self.assertEqual(parent.propose(copy.deepcopy(other))['record']['payload']['state'], 'pending')
        foreign = self.owner(history=[other])
        self.rejected(foreign, self.event(foreign))

    def test_fresh_read_proofs_and_complete_workspace_view_are_required(self):
        read = self.current_sources['read']
        self.assertTrue(read['proofs'])
        self.assertEqual(read['request']['source'], self.case['head'])
        def remove_head(envelope):
            envelope['database']['records'] = [row for row in envelope['database']['records']
                                               if row['ref'] != self.case['head']]
        for damage in (lambda x: x['proofs'].pop(),
                       lambda x: x['database']['current'].remove(self.case['head']),
                       remove_head):
            current = copy.deepcopy(self.current_sources)
            damage(current['read'])
            owner = self.owner(current)
            self.rejected(owner, self.event(owner))

    def test_fresh_read_actor_lineage_and_purpose_are_independent_bounds(self):
        changes = (
            lambda q: q.update(actor=self.case['context_fixtures'].ext('actor', 'other')),
            lambda q: q['target_lineage'].update(principal='another-principal'),
            lambda q: q.update(purpose='another bounded purpose'),
        )
        for change in changes:
            with self.subTest(change=change):
                current = copy.deepcopy(self.current_sources)
                current['read'] = fresh_read(self.case, request_edit=change)
                owner = self.owner(current)
                self.rejected(owner, self.event(owner))

    def test_actual_merge_changed_head_with_fresh_valid_read_rejects(self):
        current = dict(execution=[], workspace=[copy.deepcopy(self.case['sources']['merge'])],
                       read=fresh_read(self.case, merged=True))
        owner = self.owner(current)
        _, snapshot = execution_tail(self.case, [])
        before_bp04 = self.case['allocation_owner'].snapshot()
        self.rejected(owner, self.event(owner, snapshot))
        self.assertEqual(self.case['allocation_owner'].snapshot(), before_bp04)

    def test_actual_waiting_rejects_then_resolved_wait_can_be_running(self):
        waiting, wait_state = execution_tail(self.case, ['run.await'])
        current = dict(execution=waiting, workspace=[], read=copy.deepcopy(self.current_sources['read']))
        owner = self.owner(current)
        self.rejected(owner, self.event(owner, wait_state))
        resumed, state = execution_tail(self.case, ['run.await', 'run.continue-wait'])
        current['execution'] = resumed
        owner = self.owner(current)
        result = owner.activate(self.event(owner, state))
        self.assertEqual(result['record']['payload']['current_execution']['run'],
                         state['current']['run:root'])

    def test_suspending_suspended_and_resumed_ready_are_ineligible(self):
        for operations, phase in ((['run.request-suspend'], 'suspending'),
                                  (['run.request-suspend', 'run.confirm-suspend'], 'suspended'),
                                  (['run.request-suspend', 'run.confirm-suspend', 'run.resume'], 'ready')):
            with self.subTest(phase=phase):
                events, state = execution_tail(self.case, operations)
                self.assertEqual(state['runs']['root']['phase'], phase)
                owner = self.owner(dict(execution=events, workspace=[],
                                        read=copy.deepcopy(self.current_sources['read'])))
                self.rejected(owner, self.event(owner, state))

    def test_workorder_termination_stopping_and_closed_are_ineligible(self):
        for operations, phase in ((['wo.begin-termination'], 'stopping'),
                                  (['wo.begin-termination', 'run.close'], 'closed'),
                                  (['wo.begin-termination', 'run.close', 'wo.close'], 'closed')):
            with self.subTest(operations=operations):
                events, state = execution_tail(self.case, operations)
                self.assertEqual(state['runs']['root']['phase'], phase)
                self.assertEqual(state['workorder']['phase'],
                                 'closed' if operations[-1] == 'wo.close' else 'closing')
                owner = self.owner(dict(execution=events, workspace=[],
                                        read=copy.deepcopy(self.current_sources['read'])))
                self.rejected(owner, self.event(owner, state))

    def test_actual_four_tail_resume_and_activate_changes_ownership(self):
        events, state = execution_tail(self.case, ['run.request-suspend', 'run.confirm-suspend',
                                                   'run.resume', 'run.activate'])
        self.assertEqual(len(events), 4)
        self.assertEqual(state['runs']['root']['phase'], 'running')
        self.assertEqual(state['runs']['root']['ownership'], '2')
        owner = self.owner(dict(execution=events, workspace=[],
                                read=copy.deepcopy(self.current_sources['read'])))
        self.rejected(owner, self.event(owner, state))

    def test_native_execution_replays_cut_drift_and_actor_mismatch_reject(self):
        progress = self.current_sources['execution'][0]
        _, initial = execution_tail(self.case, [])
        for events, state in (([progress, copy.deepcopy(progress)], self.progress_snapshot),
                              ([self.case['sources']['execution'][-1]], initial),
                              ([progress, self.case['sources']['execution'][-1]], self.progress_snapshot)):
            with self.subTest(replayed_tail=events):
                machine = e.Machine()
                for event in self.case['sources']['execution'] + events:
                    before = machine.current()
                    applied = machine.apply(copy.deepcopy(event))
                    self.assertEqual(applied['path'], 'A')
                self.assertEqual(machine.current(), before)
                owner = self.owner(dict(execution=copy.deepcopy(events), workspace=[],
                                        read=copy.deepcopy(self.current_sources['read'])))
                self.rejected(owner, self.event(owner, state))
        edits = (
            dict(data_edits={0: {'cuts': [self.case['execution_fixtures'].entity('cut', 'different')]}}),
            dict(request_edit=lambda i, q: q.update(actor='another-actor')),
        )
        for change in edits:
            with self.subTest(change=change):
                events, state = execution_tail(self.case, ['run.record-progress'], **change)
                owner = self.owner(dict(execution=events, workspace=[],
                                        read=copy.deepcopy(self.current_sources['read'])))
                self.rejected(owner, self.event(owner, state))

    def test_independent_active_authorization_current_allowed_and_issuer(self):
        owner = self.owner()
        for field, value in (('current', False), ('allowed', False),
                             ('issuer', 'BP04-ResourceLifecycle')):
            with self.subTest(field=field):
                event = self.event(owner)
                event['authorization']['payload'][field] = value
                self.rejected(owner, reseal(event))

    def test_validly_rehashed_authorization_key_basis_and_command_reject(self):
        owner = self.owner()
        wrong_key = owner.key()
        wrong_key['workspace'] = 'foreign-workspace'
        wrong_basis = owner.activation_basis()
        wrong_basis['execution'][0] = c.digest('foreign-tail')
        for field, value in (('key', wrong_key), ('source_basis', wrong_basis),
                             ('command', c.digest('foreign-command'))):
            with self.subTest(field=field):
                event = self.event(owner)
                event['authorization']['payload'][field] = value
                self.rejected(owner, reseal(event))

    def test_pending_allocation_holder_authorizations_cannot_replace_active(self):
        owner = self.owner()
        prior = (self.case['pending_event']['authorization'],
                 self.case['allocation_event']['authorization'],
                 self.case['allocation_event']['holder_authorization'])
        for row in prior:
            with self.subTest(kind=row['ref']['kind']):
                event = self.event(owner)
                event['authorization'] = copy.deepcopy(row)
                self.rejected(owner, event)
        event = self.event(owner)
        event['authorization']['ref']['kind'] = 'workspace-pending-authorization'
        self.rejected(owner, reseal(event))

    def test_command_exact_refs_missing_and_extra_fields_reject(self):
        owner = self.owner()
        wrong = self.case['pending_result']['current']
        for field in ('expected', 'allocation', 'lease', 'holder_binding',
                      'current_workorder', 'current_run', 'workspace'):
            with self.subTest(field=field):
                substitute = (self.case['allocation_result']['current'] if field == 'expected' else wrong)
                self.rejected(owner, self.event(owner,
                    request_edit=lambda q: q.update({field: substitute})))
        self.rejected(owner, self.event(owner, request_edit=lambda q: q.update(ownership='2')))
        event = self.event(owner)
        event['request'].pop('current_run')
        self.rejected(owner, event)
        event = self.event(owner)
        event['request']['unexpected'] = True
        self.rejected(owner, event)

    def test_same_key_cas_competition_and_pending_identity_conflict(self):
        owner = self.owner()
        first = owner.activate(self.event(owner))
        self.rejected(owner, self.event(owner, identity='ct120-competing-active'))
        self.rejected(owner, self.event(owner,
            identity=self.case['pending_event']['request']['idempotency']))
        self.assertEqual(owner.current(), first['current'])
        self.assertEqual(len(owner.history()), 2)

    def test_exact_active_and_pending_replays_do_not_refresh_current(self):
        owner = self.owner()
        active_event = self.event(owner)
        result = owner.activate(copy.deepcopy(active_event))
        before = owner.snapshot()
        active_replay = owner.activate(copy.deepcopy(active_event))
        pending_replay = owner.propose(copy.deepcopy(self.case['pending_event']))
        self.assertTrue(active_replay['historical'])
        self.assertTrue(pending_replay['historical'])
        self.assertEqual({k: x for k, x in active_replay.items() if k != 'historical'},
                         {k: x for k, x in result.items() if k != 'historical'})
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.publication(), result['publication'])

    def test_complete_list_tuple_restore_and_incomplete_journals_reject(self):
        owner = self.owner()
        event = self.event(owner)
        owner.activate(copy.deepcopy(event))
        history = owner.history()
        for variant in (history, tuple(history)):
            restored = self.owner(history=variant)
            self.assertEqual(restored.snapshot(), owner.snapshot())
            self.assertEqual(restored.current(), owner.current())
            self.assertTrue(restored.activate(copy.deepcopy(event))['historical'])
        for variant in ([], [event], list(reversed(history)), history[:1] + history[:1],
                        [self.case['pending_result'], event], history + [event]):
            with self.subTest(variant=variant):
                self.constructor_rejected(history=variant)

    def test_both_fault_windows_preserve_bp04_orphan_and_context_atomicity(self):
        source = self.case['allocation_owner']
        before_bp04 = source.snapshot()
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(fault=fault):
                owner = self.owner()
                event = self.event(owner)
                before = owner.snapshot()
                with self.assertRaises(p.SimulatedCrash) as captured:
                    owner.activate(copy.deepcopy(event), fault=fault)
                self.assertIs(captured.exception.committed, committed)
                if committed:
                    self.assertEqual(owner.current()['revision'], '2')
                    self.assertTrue(owner.activate(copy.deepcopy(event))['historical'])
                else:
                    self.assertEqual(owner.snapshot(), before)
                    self.assertFalse(owner.activate(copy.deepcopy(event))['historical'])
                self.assertEqual(source.snapshot(), before_bp04)
                self.assertTrue(source.resolve(self.case['allocation_result']['current'])['orphan_obligation'])

    def test_constructor_output_detachment_and_typed_seal_drift(self):
        sources = copy.deepcopy(self.case['sources'])
        current = copy.deepcopy(self.current_sources)
        allocation = copy.deepcopy(self.case['allocation_owner'].history())
        history = [copy.deepcopy(self.case['pending_event'])]
        owner = v.Model(sources, allocation, current, v.contract_inputs(), history)
        before = owner.snapshot()
        sources['execution'].clear()
        current['execution'].clear()
        allocation.clear()
        history.clear()
        self.assertEqual(owner.snapshot(), before)
        result = owner.activate(self.event(owner))
        stable = owner.snapshot()
        result['record']['payload']['state'] = 'mutated'
        owner.current()['id'] = 'mutated'
        owner.history().clear()
        owner.resolve(self.case['pending_result']['current'])['state'] = 'mutated'
        self.assertEqual(owner.snapshot(), stable)
        damaged = copy.deepcopy(owner)
        damaged._current_sources['execution'].clear()
        with self.assertRaises(v.ERRORS):
            damaged.activation_basis()
        damaged = copy.deepcopy(owner)
        damaged._claims['ct120-active']['result']['record']['payload']['state'] = 'mutated'
        with self.assertRaises(v.ERRORS):
            damaged.current()

    def test_fifteen_raw_segments_count_shape_size_and_tail_limits(self):
        events, _ = execution_tail(self.case, ['run.record-progress'] * 4)
        maximum = dict(execution=events, workspace=[copy.deepcopy(self.case['sources']['merge'])],
                       read=fresh_read(self.case, merged=True))
        raw = v.source_bytes(self.case['sources'], self.case['pending_event'],
                             self.case['allocation_owner'].history(), maximum)
        self.assertEqual(len(raw) - 2 + len(raw['execution']) + len(raw['workspace']), 15)
        self.assertTrue(all(len(segment) <= 65536 for value in raw.values()
                            for segment in (value if type(value) is list else [value])))
        for changed in (dict(execution=events + events[:1], workspace=[], read=maximum['read']),
                        dict(execution=[], workspace=maximum['workspace'] * 2, read=maximum['read']),
                        dict(execution=(), workspace=[], read=maximum['read']),
                        dict(execution=[], workspace=[], read=maximum['read'], extra=True)):
            self.constructor_rejected(current=changed)
        oversized = copy.deepcopy(self.current_sources)
        oversized['read']['padding'] = 'x' * 65537
        self.constructor_rejected(current=oversized)
        cyclic = copy.deepcopy(self.current_sources)
        cyclic['execution'].append(cyclic)
        self.constructor_rejected(current=cyclic)
