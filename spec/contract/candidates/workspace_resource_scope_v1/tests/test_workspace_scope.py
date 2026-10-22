"""CT116: a bounded BP04 namespace claim over an actual CT07 Workspace fork."""

import copy
import unittest

import validate_workspace_scope as v


c = v.c


def native_case():
    fixtures = v.launcher.context_fixtures()
    builder = fixtures.workspace_fixture('fork')
    seed = builder.database()
    fork = builder.envelope()
    native = c.WorkspaceModel(copy.deepcopy(seed))
    result = native.apply(copy.deepcopy(fork))
    if result['disposition'] != 'forked' or result['applied'] is not True:
        raise AssertionError('the original CT07 fork did not produce the source head')

    # The fork successor depends on its original predicate rows. Preserve the
    # entire fork envelope's database before asking CT07 for a fresh read.
    builder.records = copy.deepcopy(fork['database']['records'])
    builder.current = copy.deepcopy(fork['database']['current'])
    produced = next(row for row in native._records if row['ref'] == result['head'])
    builder.records.append(copy.deepcopy(produced))
    builder.current.append(copy.deepcopy(result['head']))
    builder.request.update(operation='read', idempotency='ct116-current-read',
                           source=copy.deepcopy(result['head']),
                           expected=copy.deepcopy(result['head']))
    read = builder.envelope()
    observed = native.apply(copy.deepcopy(read))
    if observed['disposition'] != 'read' or observed['head'] != result['head']:
        raise AssertionError('the original CT07 read did not observe the fork head')
    return {'seed': seed, 'fork': fork}, read, builder, result['head']


def claim_event(owner, read, fixtures, *, identity='ct116-claim-1',
                resource=None, policy=None, request_edit=None, authorization_edit=None):
    request = {
        'operation': 'claim-workspace-scope',
        'idempotency': identity,
        'expected': None,
        'workspace': owner.workspace(),
        'resource': copy.deepcopy(resource or fixtures.ext('sandbox', 'sandbox-one')),
        'policy': copy.deepcopy(policy or fixtures.ext('resource-lifecycle-policy', 'policy-one')),
        'actor': copy.deepcopy(read['request']['actor']),
        'purpose': read['request']['purpose'],
        'read_digest': c.digest(read),
    }
    if request_edit:
        request_edit(request)
    authorization = c.record('workspace-scope-authorization',
                             v.authorization_id(owner.key()), {
                                 'issuer': 'BP03-Authorization',
                                 'key': owner.key(),
                                 'command': v.command_digest(request),
                                 'source_basis': owner.source_basis(),
                                 'current': True,
                                 'allowed': True,
                             }, revision='1')
    if authorization_edit:
        authorization_edit(authorization)
    return {'request': request, 'read': copy.deepcopy(read),
            'authorization': authorization}


class WorkspaceScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        cls.producer, cls.read, cls.builder, cls.head = native_case()
        cls.fixtures = v.launcher.context_fixtures()

    def owner(self, producer=None, history=()):
        return v.Model(copy.deepcopy(self.producer if producer is None else producer),
                       copy.deepcopy(v.contract_inputs()), copy.deepcopy(history))

    def event(self, owner, read=None, **changes):
        return claim_event(owner, self.read if read is None else read,
                           self.fixtures, **changes)

    def rejected(self, owner, event, error=v.Rejection):
        before = owner.snapshot()
        with self.assertRaises(error):
            owner.claim(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)

    def test_real_fork_read_claim_and_owned_current(self):
        owner = self.owner()
        self.assertIsNone(owner.current())
        self.assertEqual(owner.workspace(), self.head)
        event = self.event(owner)
        original = copy.deepcopy(event)
        result = owner.claim(event)
        self.assertEqual(event, original)
        self.assertIs(result['historical'], False)
        self.assertEqual(result['key'], owner.key())
        self.assertEqual(result['current'], owner.current())
        self.assertEqual(owner.resolve(result['current']), result['record']['payload'])
        self.assertEqual(owner.publication(), result['publication'])
        self.assertEqual(len(owner.history()), 1)
        self.assertTrue(all(value is False for value in result['grants'].values()))

    def test_key_and_source_basis_are_independent_of_command(self):
        owner = self.owner()
        key = owner.key()
        self.assertEqual(key, {
            'context_authority': 'BP01-Context',
            'lineage': copy.deepcopy(self.fixtures.LINEAGE),
            'workspace': self.head['id'],
            'boundary': 'workspace.merge.single-use',
        })
        self.assertEqual(owner.source_basis(), {
            'seed': c.digest(self.producer['seed']),
            'fork': c.digest(self.producer['fork']),
        })
        for resource, policy, identity in (
            (self.fixtures.ext('worker', 'worker-x'), None, 'other-worker'),
            (self.fixtures.ext('runtime', 'runtime-x'),
             self.fixtures.ext('resource-lifecycle-policy', 'other'), 'other-policy'),
        ):
            event = self.event(owner, resource=resource, policy=policy, identity=identity)
            self.assertEqual(owner.key(), key)
            self.assertEqual(event['authorization']['payload']['key'], key)
            self.assertEqual(owner.current(), None)

    def test_fresh_read_purpose_changes_command_but_not_namespace(self):
        changed_builder = copy.deepcopy(self.builder)
        changed_builder.request['purpose'] = 'a second bounded read purpose'
        changed_builder.request['idempotency'] = 'ct116-second-read-purpose'
        changed_read = changed_builder.envelope()
        native = c.WorkspaceModel(copy.deepcopy(self.producer['seed']))
        self.assertTrue(native.apply(copy.deepcopy(self.producer['fork']))['applied'])
        self.assertEqual(native.apply(copy.deepcopy(changed_read))['disposition'], 'read')
        first = self.owner()
        other = self.owner()
        first_event = self.event(first)
        changed_event = self.event(other, changed_read)
        self.assertEqual(first.key(), other.key())
        self.assertNotEqual(v.command_digest(first_event['request']),
                            v.command_digest(changed_event['request']))
        self.assertEqual(first.claim(first_event)['key'], other.claim(changed_event)['key'])

    def test_initial_claim_is_one_scope_record_and_unsent_intent(self):
        owner = self.owner()
        result = owner.claim(self.event(owner))
        state = owner.snapshot()
        self.assertEqual(result['record']['ref'], owner.current())
        self.assertEqual(result['publication'], owner.publication())
        self.assertEqual(state['_history'], owner.history())
        self.assertEqual(len(owner.history()), 1)
        self.assertNotEqual(result['publication']['ref'], result['record']['ref'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(result['record']['payload']['source_basis'], owner.source_basis())
        self.assertEqual(result['record']['payload']['workspace'], self.head)
        self.assertTrue(all(value is False for value in result['grants'].values()))

    def test_same_key_second_resource_or_policy_cannot_select_new_slot(self):
        owner = self.owner()
        owner.claim(self.event(owner))
        for changed in ({'resource': self.fixtures.ext('sandbox', 'another')},
                        {'policy': self.fixtures.ext('resource-lifecycle-policy', 'another')}):
            with self.subTest(changed=changed):
                event = self.event(owner, identity='other-claim', **changed)
                self.rejected(owner, event)
        self.assertEqual(len(owner.history()), 1)

    def test_exact_replay_has_no_new_event_publication_or_rights(self):
        owner = self.owner()
        event = self.event(owner)
        first = owner.claim(event)
        before = owner.snapshot()
        repeat = owner.claim(copy.deepcopy(event))
        self.assertEqual(repeat['record'], first['record'])
        self.assertEqual(repeat['publication'], first['publication'])
        self.assertIs(repeat['historical'], True)
        self.assertEqual(owner.snapshot(), before)
        self.assertTrue(all(value is False for value in repeat['grants'].values()))

    def test_changed_same_idempotency_is_not_a_replay(self):
        owner = self.owner()
        event = self.event(owner)
        owner.claim(event)
        changed = self.event(owner, resource=self.fixtures.ext('sandbox', 'changed'))
        self.rejected(owner, changed)

    def test_native_read_current_and_predicate_closure_are_required(self):
        owner = self.owner()
        bad = copy.deepcopy(self.read)
        bad['request']['expected'] = self.producer['fork']['request']['source']
        event = self.event(owner, bad)
        self.rejected(owner, event)
        bad = copy.deepcopy(self.read)
        bad['proofs'].pop()
        self.rejected(owner, self.event(owner, bad))

    def test_native_read_workspace_records_and_current_must_match_source(self):
        owner = self.owner()
        bad = copy.deepcopy(self.read)
        bad['database']['current'] = [ref for ref in bad['database']['current']
                                      if ref != self.head]
        self.rejected(owner, self.event(owner, bad))
        bad = copy.deepcopy(self.read)
        position = next(i for i, row in enumerate(bad['database']['records'])
                        if row['ref'] == self.head)
        changed = copy.deepcopy(bad['database']['records'][position]['payload'])
        changed['publication'] = 'invented-publication'
        bad['database']['records'][position] = c.record('workspace', self.head['id'],
                                                         changed, self.head['revision'])
        self.rejected(owner, self.event(owner, bad))

    def test_producer_must_be_exact_seed_and_actual_applied_fork(self):
        def seed_selected_target(producer):
            original = next(row for row in producer['seed']['records']
                            if row['ref'] == producer['fork']['request']['source'])
            selected = c.record('workspace', producer['fork']['request']['target_id'],
                                copy.deepcopy(original['payload']))
            producer['seed']['records'].append(selected)
            producer['seed']['current'].append(selected['ref'])

        for mutation in (
            lambda p: p['fork']['request'].update(outcome='merged'),
            lambda p: p['fork']['request'].update(expected=p['fork']['request']['source']),
            seed_selected_target,
            lambda p: p['seed']['records'].pop(),
        ):
            with self.subTest(mutation=mutation):
                producer = copy.deepcopy(self.producer)
                mutation(producer)
                with self.assertRaises(v.Rejection):
                    self.owner(producer)
        inputs = v.contract_inputs()
        inputs['native_inputs'] = c.digest(['foreign-native-inputs'])
        with self.assertRaises(v.Rejection):
            v.Model(copy.deepcopy(self.producer), inputs)

    def test_authorization_current_issuer_and_allowed_are_independent(self):
        for change in (
            lambda a: a['payload'].update(current=False),
            lambda a: a['payload'].update(allowed=False),
            lambda a: a['payload'].update(issuer='BP01-Context'),
        ):
            with self.subTest(change=change):
                owner = self.owner()
                event = self.event(owner)
                change(event['authorization'])
                a = event['authorization']
                event['authorization'] = c.record(a['ref']['kind'], a['ref']['id'],
                                                   a['payload'], a['ref']['revision'])
                self.rejected(owner, event)

    def test_authorization_binds_key_command_source_and_record_bytes(self):
        for change in (
            lambda a: a['payload']['key'].update(workspace='foreign-workspace'),
            lambda a: a['payload'].update(command=c.digest(['foreign-command'])),
            lambda a: a['payload'].update(source_basis={
                'seed': c.digest(['foreign-seed']), 'fork': c.digest(['foreign-fork'])}),
        ):
            with self.subTest(change=change):
                owner = self.owner()
                event = self.event(owner)
                change(event['authorization'])
                a = event['authorization']
                event['authorization'] = c.record(a['ref']['kind'], a['ref']['id'],
                                                   a['payload'], a['ref']['revision'])
                self.rejected(owner, event)
        owner = self.owner()
        event = self.event(owner)
        event['authorization']['ref']['digest'] = 'sha256:' + '0' * 64
        self.rejected(owner, event)

    def test_request_scope_actor_purpose_expected_and_digest_are_closed(self):
        changes = (
            lambda q: q.update(expected=self.head),
            lambda q: q.update(workspace=self.producer['fork']['request']['source']),
            lambda q: q.update(actor=self.fixtures.ext('actor', 'foreign')),
            lambda q: q.update(purpose='foreign-purpose'),
            lambda q: q.update(read_digest=c.digest(['foreign-read'])),
            lambda q: q.update(operation='claim-other-scope'),
        )
        for change in changes:
            with self.subTest(change=change):
                owner = self.owner()
                self.rejected(owner, self.event(owner, request_edit=change))

    def test_wrong_resource_policy_and_shape_reject(self):
        for changed in ({'resource': self.fixtures.ext('workspace', 'not-a-resource')},
                        {'policy': self.fixtures.ext('policy', 'wrong-kind')}):
            with self.subTest(changed=changed):
                owner = self.owner()
                self.rejected(owner, self.event(owner, **changed))
        owner = self.owner()
        event = self.event(owner)
        event['request']['extra'] = 'unclosed'
        self.rejected(owner, event)

    def test_restore_from_full_source_and_one_event_list_or_tuple(self):
        owner = self.owner()
        event = self.event(owner)
        expected = owner.claim(event)
        for journal in (list(owner.history()), tuple(owner.history())):
            with self.subTest(container=type(journal)):
                restored = self.owner(history=journal)
                self.assertEqual(restored.snapshot(), owner.snapshot())
                self.assertEqual(restored.resolve(expected['current']), expected['record']['payload'])
                self.assertEqual(restored.claim(event)['historical'], True)

    def test_restore_rejects_duplicate_or_fabricated_journal(self):
        owner = self.owner()
        owner.claim(self.event(owner))
        journal = owner.history()
        for broken in (journal + journal, [c.record('workspace-resource-scope', 'fake', {})],
                       [copy.deepcopy(journal[0])]):
            with self.subTest(broken=broken):
                candidate = copy.deepcopy(broken)
                if candidate == journal:
                    candidate[0]['request']['idempotency'] = 'fabricated'
                with self.assertRaises(v.Rejection):
                    self.owner(history=candidate)

    def test_before_and_after_commit_failures_have_distinct_retry(self):
        for stage, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(stage=stage):
                owner = self.owner()
                event = self.event(owner)
                with self.assertRaises(v.SimulatedCrash) as caught:
                    owner.claim(event, fault=stage)
                self.assertIs(caught.exception.committed, committed)
                self.assertEqual(len(owner.history()), 1 if committed else 0)
                retried = owner.claim(event)
                self.assertIs(retried['historical'], committed)
                self.assertEqual(len(owner.history()), 1)

    def test_detached_inputs_results_and_public_views(self):
        source = copy.deepcopy(self.producer)
        owner = self.owner(source)
        read = copy.deepcopy(self.read)
        event = self.event(owner, read)
        expected = owner.claim(event)
        baseline = owner.snapshot()
        source.clear(); read.clear(); event.clear()
        for exposed in (expected, owner.publication(), owner.history(), owner.snapshot(),
                        owner.key(), owner.source_basis(), owner.workspace()):
            exposed.clear()
        self.assertEqual(owner.snapshot(), baseline)

    def test_unowned_resolution_and_current_fact_cannot_be_backfilled(self):
        owner = self.owner()
        with self.assertRaises(v.Rejection):
            owner.resolve(self.head)
        result = owner.claim(self.event(owner))
        with self.assertRaises(v.Rejection):
            owner.resolve(self.producer['fork']['request']['source'])
        self.assertEqual(owner.current(), result['current'])

    def test_primitive_and_bounded_inputs_reject_without_commit(self):
        owner = self.owner()
        for mutate in (
            lambda event: event['request'].update(purpose='x' * 65537),
            lambda event: event['request'].update(purpose={'non': 'string'}),
            lambda event: event['request'].update(purpose=None),
        ):
            with self.subTest(mutate=mutate):
                event = self.event(owner)
                mutate(event)
                self.rejected(owner, event)
        cyclic = self.event(owner)
        cyclic['request']['cycle'] = cyclic
        before = owner.snapshot()
        with self.assertRaises(v.Rejection):
            owner.claim(cyclic)
        self.assertEqual(owner.snapshot(), before)

    def test_producer_segments_preflight_before_native_replay(self):
        for segment in ('seed', 'fork'):
            with self.subTest(segment=segment):
                producer = copy.deepcopy(self.producer)
                producer[segment]['unexpected'] = 'x' * 65537
                with self.assertRaises(v.Rejection):
                    self.owner(producer)

    def test_owned_source_journal_publication_and_seal_drift_reject(self):
        for damage in (
            lambda owner: owner._producer['fork']['request'].update(idempotency='changed'),
            lambda owner: owner._history[0]['request'].update(idempotency='changed'),
            lambda owner: owner._claims.clear(),
            lambda owner: owner._publication['payload'].update(state='sent'),
            lambda owner: owner._sealed['_key'].update(boundary='foreign'),
        ):
            with self.subTest(damage=damage):
                owner = self.owner()
                owner.claim(self.event(owner))
                damage(owner)
                with self.assertRaises(v.Rejection):
                    owner.current()

    def test_json_type_aliases_cannot_pass_owned_state_seal(self):
        def generation(owner):
            self.assertEqual(owner._current['payload']['generation'], 1)
            owner._current['payload']['generation'] = True

        def authorization(owner):
            payload = owner._history[0]['authorization']['payload']
            self.assertIs(payload['allowed'], True)
            payload['allowed'] = 1

        def grant(owner):
            result = next(iter(owner._claims.values()))['result']
            field = next(iter(result['grants']))
            self.assertIs(result['grants'][field], False)
            result['grants'][field] = 0

        for label, damage in (('generation', generation),
                              ('authorization', authorization), ('grant', grant)):
            with self.subTest(field=label):
                owner = self.owner()
                owner.claim(self.event(owner))
                damage(owner)
                # Python considers each pair equal; their canonical JSON differs.
                self.assertEqual(owner._view(), owner._sealed)
                with self.assertRaises(v.Rejection):
                    owner.current()


if __name__ == '__main__':
    unittest.main()
