"""CT118 pending assignment: actual BP04, CT06 and CT07 producers stay separate."""

import copy
import unittest

import validate_pending as v


c, e, s = v.c, v.e, v.s


def source_case():
    scope_fixtures = v.launcher.scope_fixtures()
    context_fixtures = s.launcher.context_fixtures()
    execution_fixtures = v.launcher.execution_fixtures()
    producer, read, builder, head = scope_fixtures.native_case()
    scope_owner = s.Model(copy.deepcopy(producer), s.contract_inputs())
    claim = scope_fixtures.claim_event(scope_owner, read, context_fixtures,
                                      identity='ct118-scope-claim')
    scope_result = scope_owner.claim(copy.deepcopy(claim))
    plan = scope_fixtures.plan_event(scope_owner, read, identity='ct118-scope-plan')
    plan_result = scope_owner.plan(copy.deepcopy(plan))
    basis = scope_owner.pending_basis(scope_result['current'], plan_result['current'])

    # Derive a complete merge from the actual fork successor, rather than
    # relabeling CT07's independent merge-to-a fixture.
    merge_builder = copy.deepcopy(builder)
    fork_row = next(row for row in merge_builder.records if row['ref'] == head)
    source_ref = merge_builder.ref('workspace', 'a')
    source_row = next(row for row in merge_builder.records if row['ref'] == source_ref)
    target_cut, contribution = fork_row['payload']['cut'], source_row['payload']['cut']
    target_sources = next(row['payload']['sources'] for row in merge_builder.records
                          if row['ref'] == target_cut)
    added_sources = next(row['payload']['sources'] for row in merge_builder.records
                         if row['ref'] == contribution)
    union = copy.deepcopy(target_sources)
    for ref in added_sources:
        if ref not in union:
            union.append(copy.deepcopy(ref))
    result_cut = merge_builder.add('cut', 'ct118-union', {
        'lineage': copy.deepcopy(fork_row['payload']['lineage']), 'sources': union})
    merge_builder.request.update(operation='merge', idempotency='ct118-merge',
                                 source=source_ref, target_id=head['id'], expected=head,
                                 contribution=contribution, result_cut=result_cut,
                                 policy=context_fixtures.ext('merge-policy', 'ct118-policy'),
                                 outcome='merged')
    merge = merge_builder.envelope()
    workspace_native = c.WorkspaceModel(copy.deepcopy(producer['seed']))
    fork_result = workspace_native.apply(copy.deepcopy(producer['fork']))
    if fork_result['head'] != head or not fork_result['applied']:
        raise AssertionError('original CT07 fork source is not applied')
    merge_result = workspace_native.apply(copy.deepcopy(merge))
    if merge_result['disposition'] != 'merged' or not merge_result['applied']:
        raise AssertionError('same-head CT07 merge counterfactual is not native-valid')

    lineage = fork_row['payload']['lineage']
    actor = c.digest(merge['request']['actor'])
    purpose = merge['request']['purpose']
    criterion = execution_fixtures.criteria(roles=[])
    criterion['purpose'] = purpose
    criterion['ref']['digest'] = e.digest({k: value for k, value in criterion.items() if k != 'ref'})
    machine = e.Machine()
    create_request = execution_fixtures.request(machine, 'wo.create',
        data={'criteria': criterion, 'cuts': [target_cut]}, identity='ct118-create')
    create_request['actor'] = actor
    create_request['lineage'] = [lineage[k] for k in ('business', 'client', 'tenant', 'principal')]
    create = execution_fixtures.oracle(create_request)
    create_result = machine.apply(copy.deepcopy(create))
    if create_result['path'] != 'A' or len(create_result['successors']) != 2:
        raise AssertionError('original CT06 create did not issue WorkOrder/root facts')
    activate_request = execution_fixtures.request(machine, 'run.activate',
                                                  identity='ct118-activate')
    activate_request['actor'] = actor
    activate_request['lineage'] = copy.deepcopy(create_request['lineage'])
    activate = execution_fixtures.oracle(activate_request)
    activation_result = machine.apply(copy.deepcopy(activate))
    if activation_result['path'] != 'A' or len(activation_result['successors']) != 1:
        raise AssertionError('original CT06 activation did not issue running Run fact')
    native_state = machine.snapshot()
    workorder = native_state['current']['workorder:' + create_request['workorder']]
    run = native_state['current']['run:' + activate_request['run']]
    sources = {'workspace': {'producer': producer, 'history': [claim, plan]},
               'execution': [create, activate], 'merge': merge}
    return {'sources': sources, 'scope_basis': basis, 'head': head,
            'fork_cut': target_cut, 'merge_builder': merge_builder,
            'fork_result': fork_result, 'merge_result': merge_result,
            'create_result': create_result, 'activation_result': activation_result,
            'workorder': workorder, 'run': run, 'native_state': native_state,
            'scope_fixtures': scope_fixtures, 'context_fixtures': context_fixtures,
            'execution_fixtures': execution_fixtures}


def execution_variant(case, *, create_actor=None, activate_actor=None,
                      lineage=None, purpose=None, cut=None):
    fixtures = case['execution_fixtures']
    merge = case['sources']['merge']
    expected_actor = c.digest(merge['request']['actor'])
    selected_lineage = (lineage if lineage is not None else
                        [case['scope_basis']['key']['lineage'][name]
                         for name in ('business', 'client', 'tenant', 'principal')])
    criterion = fixtures.criteria(roles=[])
    criterion['purpose'] = merge['request']['purpose'] if purpose is None else purpose
    criterion['ref']['digest'] = e.digest({k: value for k, value in criterion.items() if k != 'ref'})
    machine = e.Machine()
    q0 = fixtures.request(machine, 'wo.create', data={
        'criteria': criterion, 'cuts': [case['fork_cut'] if cut is None else cut]},
        identity='ct118-create')
    q0['actor'] = expected_actor if create_actor is None else create_actor
    q0['lineage'] = copy.deepcopy(selected_lineage)
    first = fixtures.oracle(q0)
    if machine.apply(copy.deepcopy(first))['path'] != 'A':
        raise AssertionError('CT06 variant create must be native A')
    q1 = fixtures.request(machine, 'run.activate', identity='ct118-activate')
    q1['actor'] = expected_actor if activate_actor is None else activate_actor
    q1['lineage'] = copy.deepcopy(selected_lineage)
    second = fixtures.oracle(q1)
    if machine.apply(copy.deepcopy(second))['path'] != 'A':
        raise AssertionError('CT06 variant activate must be native A')
    return [first, second]


def pending_event(owner, case, *, identity='ct118-pending-1', request_edit=None):
    basis = case['scope_basis']
    merge = case['sources']['merge']
    q = {
        'operation': 'propose-workspace-writer', 'idempotency': identity,
        'expected': None, 'scope': basis['scope']['ref'],
        'bp04_predecessor': basis['lifecycle']['ref'],
        'workorder': copy.deepcopy(case['workorder']),
        'run': copy.deepcopy(case['run']),
        'ownership': case['native_state']['runs']['root']['ownership'],
        'originating_execution': copy.deepcopy(case['run']),
        'workspace': copy.deepcopy(case['head']),
        'actor': copy.deepcopy(merge['request']['actor']),
        'lineage': copy.deepcopy(owner.key()['lineage']),
        'purpose': merge['request']['purpose'],
        'resource': copy.deepcopy(basis['scope']['payload']['resource']),
        'holder': case['context_fixtures'].ext('worker', 'ct118-holder'),
        'holder_policy': case['context_fixtures'].ext(
            'holder-authentication-policy', 'ct118-holder-policy'),
        'merge_digest': c.digest(merge),
    }
    if request_edit:
        request_edit(q)
    authorization = c.record('workspace-pending-authorization',
                             v.authorization_id(owner.key()), {
                                 'issuer': 'BP03-Authorization', 'key': owner.key(),
                                 'command': v.command_digest(q),
                                 'source_basis': owner.source_basis(),
                                 'current': True, 'allowed': True}, revision='1')
    return {'request': q, 'authorization': authorization}


class PendingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        cls.case = source_case()

    def owner(self, sources=None, history=()):
        return v.Model(copy.deepcopy(self.case['sources'] if sources is None else sources),
                       copy.deepcopy(v.contract_inputs()), copy.deepcopy(history))

    def event(self, owner, **changes):
        return pending_event(owner, self.case, **changes)

    def rejected(self, owner, event):
        before = owner.snapshot()
        with self.assertRaises(v.ERRORS):
            owner.propose(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)

    def source_rejected(self, change):
        sources = copy.deepcopy(self.case['sources'])
        change(sources)
        with self.assertRaises(v.ERRORS):
            self.owner(sources)

    def test_real_three_owner_chain_and_unexecuted_pending(self):
        owner = self.owner()
        event = self.event(owner)
        raw_before = copy.deepcopy(self.case['sources'])
        result = owner.propose(event)
        self.assertEqual(self.case['sources'], raw_before)
        self.assertIs(result['historical'], False)
        self.assertIs(result['workspace_applied'], False)
        self.assertEqual(result['record']['ref']['kind'], 'workspace-writer-assignment')
        self.assertEqual(result['record']['payload']['state'], 'pending')
        self.assertEqual(result['record']['payload']['generation'], 1)
        self.assertIsNone(result['record']['payload']['previous'])
        self.assertEqual(result['record']['payload']['bounds'], event['request'])
        self.assertEqual(result['record']['payload']['merge'],
                         self.case['sources']['merge']['request'])
        self.assertEqual(result['record']['payload']['native_execution'],
                         c.digest(self.case['activation_result']))
        self.assertEqual(result['record']['payload']['native_merge'],
                         c.digest(self.case['merge_result']))
        self.assertEqual(result['record']['payload']['fork_source'],
                         self.case['sources']['workspace']['producer']['fork']['request']['source'])
        self.assertEqual(result['record']['payload']['workspace_cut'], self.case['fork_cut'])
        self.assertEqual(result['current'], owner.current())
        self.assertEqual(owner.resolve(result['current']), result['record']['payload'])
        self.assertEqual(owner.publication(), result['publication'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(len(owner.history()), 1)
        self.assertEqual(result['grants'], v.NO_GRANTS)

    def test_source_basis_commits_all_seven_raw_segments(self):
        owner = self.owner()
        sources = self.case['sources']
        expected = {
            'seed': c.digest(sources['workspace']['producer']['seed']),
            'fork': c.digest(sources['workspace']['producer']['fork']),
            'claim': c.digest(sources['workspace']['history'][0]),
            'plan': c.digest(sources['workspace']['history'][1]),
            'create': c.digest(sources['execution'][0]),
            'activate': c.digest(sources['execution'][1]),
            'merge': c.digest(sources['merge']),
        }
        self.assertEqual(owner.source_basis(), expected)
        result = owner.propose(self.event(owner))
        self.assertEqual(result['record']['payload']['source_basis'], expected)
        self.assertEqual(result['record']['payload']['key'], owner.key())
        self.assertEqual(result['record']['payload']['inputs'], v.contract_inputs())

    def test_actual_workorder_run_facts_ownership_and_revision_are_distinct(self):
        state = self.case['native_state']
        wo, run = self.case['workorder'], self.case['run']
        self.assertEqual(wo['revision'], '1')
        self.assertEqual(run['revision'], '2')
        fact = state['runs'][run['id']]
        self.assertEqual(fact['phase'], 'running')
        self.assertEqual(fact['ownership'], '1')
        self.assertEqual(state['workorder']['phase'], 'open')
        self.assertEqual(fact['cuts'], [self.case['fork_cut']])
        self.assertEqual(state['workorder']['cuts'], [self.case['fork_cut']])
        issued = [row for row in state['history'] if row['ref'] == run]
        self.assertEqual(len(issued), 1)
        self.assertEqual(issued[0]['payload']['predecessor'],
                         self.case['create_result']['successors'][1])
        self.assertEqual(issued[0]['payload']['decision'],
                         self.case['sources']['execution'][1]['decision']['ref'])
        owner = self.owner()
        self.assertEqual(self.event(owner)['request']['originating_execution'], run)

    def test_actual_counterfactual_merge_preserves_source_head(self):
        sources = self.case['sources']
        native = c.WorkspaceModel(copy.deepcopy(sources['workspace']['producer']['seed']))
        fork = native.apply(copy.deepcopy(sources['workspace']['producer']['fork']))
        before = native.snapshot()
        merged = native.apply(copy.deepcopy(sources['merge']))
        self.assertEqual(merged['disposition'], 'merged')
        self.assertIs(merged['applied'], True)
        self.assertEqual(fork['head'], self.case['head'])
        self.assertNotEqual(native.snapshot(), before)
        owner = self.owner()
        before_sources = copy.deepcopy(sources)
        result = owner.propose(self.event(owner))
        self.assertEqual(result['workspace_applied'], False)
        self.assertEqual(sources, before_sources)

    def test_pending_never_issues_lease_assignment_or_work_rights(self):
        owner = self.owner()
        result = owner.propose(self.event(owner))
        self.assertTrue(all(value is False for value in result['grants'].values()))
        self.assertIsNone(self.case['scope_basis']['lease'])
        self.assertEqual(self.case['scope_basis']['lifecycle']['payload']['state'], 'planned')
        self.assertEqual(result['record']['payload']['state'], 'pending')
        self.assertFalse(result['workspace_applied'])
        self.assertNotIn('active', result['record']['payload'])
        self.assertNotIn('lease', result['record']['payload'])

    def test_bp04_claim_alone_and_fabricated_plan_cannot_be_source(self):
        def claim_only(sources):
            sources['workspace']['history'].pop()

        def fake_plan(sources):
            sources['workspace']['history'][1] = c.record(
                'workspace-resource-lifecycle', 'caller-receipt', {})

        def reverse(sources):
            sources['workspace']['history'].reverse()

        for change in (claim_only, fake_plan, reverse):
            with self.subTest(change=change):
                self.source_rejected(change)

    def test_bp04_planned_predecessor_and_scope_must_be_owned(self):
        for change in (
            lambda raw: raw['workspace']['history'][1]['request'].update(
                scope=self.case['head']),
            lambda raw: raw['workspace']['history'][1]['request'].update(
                expected=self.case['head']),
            lambda raw: raw['workspace']['history'][0]['request'].update(
                resource=self.case['context_fixtures'].ext('sandbox', 'other')),
        ):
            with self.subTest(change=change):
                self.source_rejected(change)
        owner = self.owner()
        for field, ref in (('scope', self.case['head']),
                           ('bp04_predecessor', self.case['scope_basis']['scope']['ref'])):
            with self.subTest(field=field):
                self.rejected(owner, self.event(owner, request_edit=lambda q: q.update({field: ref})))

    def test_native_valid_execution_actor_mismatch_is_jointly_rejected(self):
        actor = c.digest(self.case['sources']['merge']['request']['actor'])
        variants = (
            execution_variant(self.case, activate_actor=c.digest(['other-actor'])),
            execution_variant(self.case, create_actor=c.digest(['other-actor']),
                              activate_actor=c.digest(['other-actor'])),
        )
        for history in variants:
            with self.subTest(create=history[0]['request']['actor'],
                              activate=history[1]['request']['actor']):
                self.assertNotEqual((history[0]['request']['actor'], history[1]['request']['actor']),
                                    (actor, actor))
                self.source_rejected(lambda raw: raw.update(execution=history))

    def test_native_valid_lineage_purpose_and_fork_cut_mismatch_reject(self):
        foreign_lineage = copy.deepcopy(self.case['sources']['execution'][0]['request']['lineage'])
        foreign_lineage[2] = 'another-tenant'
        alternatives = (
            execution_variant(self.case, lineage=foreign_lineage),
            execution_variant(self.case, purpose='another-purpose'),
            execution_variant(self.case, cut=self.case['merge_builder'].ref('cut', 'cut1')),
        )
        for history in alternatives:
            with self.subTest(history=history[0]['request']['data']):
                self.source_rejected(lambda raw: raw.update(execution=history))

    def test_execution_denial_stale_decision_and_wrong_prefix_reject(self):
        original = self.case['sources']['execution']
        denied = copy.deepcopy(original)
        denied[1] = self.case['execution_fixtures'].oracle(
            copy.deepcopy(original[1]['request']), {'ownership': 'unresolved'})
        native = e.Machine()
        self.assertEqual(native.apply(copy.deepcopy(denied[0]))['path'], 'A')
        self.assertNotEqual(native.apply(copy.deepcopy(denied[1]))['path'], 'A')
        self.source_rejected(lambda raw: raw.update(execution=denied))
        stale = copy.deepcopy(original)
        stale[1]['decision']['current'] = False
        stale[1]['decision']['ref']['digest'] = e.digest({
            name: value for name, value in stale[1]['decision'].items() if name != 'ref'})
        self.source_rejected(lambda raw: raw.update(execution=stale))
        self.source_rejected(lambda raw: raw.update(execution=list(reversed(original))))

    def test_merge_wrong_head_and_source_identity_reject(self):
        cases = (
            lambda raw: raw['merge']['request'].update(expected=self.case['sources']['merge']['request']['source']),
            lambda raw: raw['merge']['request'].update(target_id='a'),
            lambda raw: raw['merge']['request'].update(source=self.case['sources']['workspace']['producer']['fork']['request']['source']),
        )
        for change in cases:
            with self.subTest(change=change):
                self.source_rejected(change)

    def test_merge_nonmerged_and_independent_native_proofs_reject(self):
        builder = copy.deepcopy(self.case['merge_builder'])
        builder.request['outcome'] = 'conflict'
        conflict = builder.envelope()
        native = c.WorkspaceModel(copy.deepcopy(self.case['sources']['workspace']['producer']['seed']))
        self.assertTrue(native.apply(copy.deepcopy(self.case['sources']['workspace']['producer']['fork']))['applied'])
        self.assertIs(native.apply(copy.deepcopy(conflict))['applied'], False)
        self.source_rejected(lambda raw: raw.update(merge=conflict))
        missing = copy.deepcopy(self.case['sources']['merge'])
        missing['proofs'].pop()
        self.source_rejected(lambda raw: raw.update(merge=missing))
        stale = copy.deepcopy(self.case['sources']['merge'])
        stale['database']['current'].remove(self.case['head'])
        self.source_rejected(lambda raw: raw.update(merge=stale))
        rebound = copy.deepcopy(self.case['sources']['merge'])
        row = next(r for r in rebound['database']['records'] if r['ref'] == self.case['head'])
        row['payload']['publication'] = 'foreign'
        self.source_rejected(lambda raw: raw.update(merge=rebound))

    def test_pending_authorization_denials_are_independent(self):
        owner = self.owner()
        for field, value in (('allowed', False), ('current', False),
                             ('issuer', 'BP04-Resource'), ('command', c.digest('wrong'))):
            with self.subTest(field=field):
                event = self.event(owner)
                auth = event['authorization']
                auth['payload'][field] = value
                event['authorization'] = c.record(auth['ref']['kind'], auth['ref']['id'],
                                                  auth['payload'], auth['ref']['revision'])
                self.rejected(owner, event)

    def test_authorization_key_basis_kind_and_claim_authorization_do_not_transfer(self):
        owner = self.owner()
        claim = self.case['sources']['workspace']['history'][0]['authorization']
        foreign_key = owner.key()
        foreign_key['workspace'] = 'foreign-workspace'
        foreign_basis = owner.source_basis()
        foreign_basis['seed'] = c.digest('foreign-seed')
        for field, value in (('key', foreign_key), ('source_basis', foreign_basis)):
            with self.subTest(field=field):
                event = self.event(owner)
                auth = event['authorization']
                auth['payload'][field] = value
                event['authorization'] = c.record(auth['ref']['kind'], auth['ref']['id'],
                                                  auth['payload'], auth['ref']['revision'])
                self.rejected(owner, event)
        event = self.event(owner)
        event['authorization'] = copy.deepcopy(claim)
        self.rejected(owner, event)
        event = self.event(owner)
        event['authorization']['ref']['id'] = 'foreign-authorization'
        self.rejected(owner, event)

    def test_request_projection_and_holder_are_exact(self):
        owner = self.owner()
        base = self.event(owner)['request']
        wrong = self.case['context_fixtures'].ext('workspace', 'foreign')
        variants = (
            ('workorder', wrong), ('run', wrong), ('originating_execution', wrong),
            ('workspace', wrong), ('actor', wrong), ('resource', wrong),
            ('ownership', '2'), ('lineage', dict(base['lineage'], tenant='foreign')),
            ('purpose', 'foreign'), ('merge_digest', c.digest('foreign')),
            ('holder', self.case['context_fixtures'].ext('sandbox', 'foreign')),
            ('holder_policy', self.case['context_fixtures'].ext('resource-policy', 'foreign')),
        )
        for field, value in variants:
            with self.subTest(field=field):
                self.rejected(owner, self.event(owner, request_edit=lambda q: q.update({field: value})))

    def test_single_slot_same_key_competitor_and_changed_same_id_reject(self):
        owner = self.owner()
        original = self.event(owner)
        first = owner.propose(copy.deepcopy(original))
        alternate = self.case['context_fixtures'].ext('worker', 'another-worker')
        for identity, holder in (('ct118-pending-2', original['request']['holder']),
                                 ('ct118-pending-2', alternate),
                                 (original['request']['idempotency'], alternate)):
            with self.subTest(identity=identity, holder=holder):
                event = self.event(owner, identity=identity,
                                   request_edit=lambda q: q.update(holder=holder))
                self.rejected(owner, event)
        self.assertEqual(owner.current(), first['current'])
        self.assertEqual(len(owner.history()), 1)

    def test_exact_replay_returns_historical_without_new_publication(self):
        owner = self.owner()
        event = self.event(owner)
        original = owner.propose(copy.deepcopy(event))
        before = owner.snapshot()
        replay = owner.propose(copy.deepcopy(event))
        self.assertTrue(replay['historical'])
        self.assertEqual({k: value for k, value in replay.items() if k != 'historical'},
                         {k: value for k, value in original.items() if k != 'historical'})
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), [event])
        self.assertEqual(owner.publication(), original['publication'])

    def test_full_one_event_restore_list_tuple_and_invalid_journals(self):
        owner = self.owner()
        event = self.event(owner)
        result = owner.propose(copy.deepcopy(event))
        for history in ([event], (event,)):
            with self.subTest(container=type(history).__name__):
                restored = self.owner(history=history)
                self.assertEqual(restored.snapshot(), owner.snapshot())
                self.assertEqual(restored.current(), result['current'])
                self.assertEqual(restored.resolve(result['current']), result['record']['payload'])
                self.assertEqual(restored.propose(copy.deepcopy(event))['historical'], True)
        for history in ([event, event], [result], [dict(event, request=dict(event['request'],
                                                                   idempotency='different'))]):
            with self.subTest(history=history):
                with self.assertRaises(v.ERRORS):
                    self.owner(history=history)
        changed_source = copy.deepcopy(self.case['sources'])
        changed_source['merge']['request']['idempotency'] = 'foreign-merge'
        with self.assertRaises(v.ERRORS):
            self.owner(changed_source, [event])

    def test_precommit_and_postcommit_crash_replay(self):
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(fault=fault):
                owner = self.owner()
                event = self.event(owner)
                before = owner.snapshot()
                with self.assertRaises(v.SimulatedCrash) as caught:
                    owner.propose(copy.deepcopy(event), fault=fault)
                self.assertIs(caught.exception.committed, committed)
                if not committed:
                    self.assertEqual(owner.snapshot(), before)
                    self.assertFalse(owner.propose(copy.deepcopy(event))['historical'])
                else:
                    committed_snapshot = owner.snapshot()
                    self.assertEqual(len(owner.history()), 1)
                    self.assertTrue(owner.propose(copy.deepcopy(event))['historical'])
                    self.assertEqual(owner.snapshot(), committed_snapshot)

    def test_views_inputs_result_and_unowned_reference_are_detached(self):
        sources = copy.deepcopy(self.case['sources'])
        inputs = copy.deepcopy(v.contract_inputs())
        owner = v.Model(sources, inputs)
        event = self.event(owner)
        original_event = copy.deepcopy(event)
        result = owner.propose(event)
        baseline = owner.snapshot()
        sources.clear()
        inputs.clear()
        result['record']['payload']['bounds']['purpose'] = 'mutated-return'
        result['publication']['payload']['state'] = 'sent'
        result['grants']['active_assignment'] = True
        event['request']['purpose'] = 'mutated-caller'
        owner.history()[0]['request']['purpose'] = 'mutated-history'
        owner.publication()['payload']['state'] = 'mutated-publication'
        owner.resolve(owner.current())['bounds']['purpose'] = 'mutated-resolve'
        owner.snapshot()['_current']['payload']['state'] = 'mutated-snapshot'
        self.assertEqual(owner.snapshot(), baseline)
        self.assertEqual(owner.history(), [original_event])
        with self.assertRaises(v.ERRORS):
            owner.resolve(self.case['head'])
        another = self.owner(history=[original_event])
        self.assertEqual(another.snapshot(), baseline)

    def test_owned_state_typed_alias_and_hidden_cache_drift_reject(self):
        mutators = (
            lambda m: m._current['payload'].update(generation=True),
            lambda m: m._history[0]['authorization']['payload'].update(allowed=1),
            lambda m: m._claims['ct118-pending-1']['result']['grants'].update(active_assignment=0),
            lambda m: m._sources['merge']['request'].update(purpose='foreign'),
            lambda m: m._key.update(workspace='foreign'),
            lambda m: m._sealed['_current']['payload'].update(state='foreign'),
        )
        for mutate in mutators:
            with self.subTest(mutate=mutate):
                owner = self.owner()
                owner.propose(self.event(owner))
                mutate(owner)
                with self.assertRaises(v.ERRORS):
                    owner.current()

    def test_all_raw_segments_and_event_primitive_bounds(self):
        selectors = (
            lambda raw: raw['workspace']['producer']['seed'],
            lambda raw: raw['workspace']['producer']['fork'],
            lambda raw: raw['workspace']['history'][0],
            lambda raw: raw['workspace']['history'][1],
            lambda raw: raw['execution'][0],
            lambda raw: raw['execution'][1],
            lambda raw: raw['merge'],
        )
        for select in selectors:
            with self.subTest(segment=select):
                self.source_rejected(lambda raw: select(raw).update(unexpected='x' * 65537))
        owner = self.owner()
        event = self.event(owner)
        before = owner.snapshot()
        event['request']['purpose'] = ['cycle']
        event['request']['purpose'].append(event['request']['purpose'])
        with self.assertRaises(v.ERRORS):
            owner.propose(event)
        self.assertEqual(owner.snapshot(), before)
        extra = self.event(owner)
        extra['request']['extra'] = 'unrecognized'
        self.rejected(owner, extra)
        with self.assertRaises(v.ERRORS):
            self.owner(history=[None])


if __name__ == '__main__':
    unittest.main()
