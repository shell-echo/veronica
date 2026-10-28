"""CT122: one-use Lease admission and revoke on the original BP04 owner."""

import copy
import hashlib
import unittest

import validate_use as u


c, a, w = u.c, u.a, u.w


def use_event(owner, identity='ct122-use', revoke=False):
    """Issue an independent protected BP03 decision over this BP04 owner's current."""
    if revoke and identity == 'ct122-use':
        identity = 'ct122-revoke'
    bounds = owner.assignment()['payload']['bounds']
    lease = owner.lease()
    request = dict(operation='revoke-workspace-lease' if revoke else 'admit-workspace-lease-use',
                   idempotency=identity, expected=owner.lifecycle_current(),
                   lease=lease['ref'], holder_binding=owner.holder_binding()['ref'],
                   generation=lease['payload']['generation'],
                   fencing_token=lease['payload']['fencing_token'],
                   resource=copy.deepcopy(bounds['resource']), holder=copy.deepcopy(bounds['holder']))
    if not revoke:
        work = owner.work_admission()['payload']
        request.update(work_admission=owner.work_admission()['ref'],
                       assignment=owner.assignment()['ref'], merge=copy.deepcopy(work['merge']),
                       ownership=work['current_execution']['ownership'])
    payload = dict(issuer='BP03-Authorization', key=owner.key(),
                   command=u.command_digest(request), source=c.digest(owner.use_basis()),
                   inputs=u.contract_inputs(), current=True, allowed=True)
    if not revoke:
        payload.update(credential=owner.holder_binding()['payload']['credential'],
                       holder_policy=bounds['holder_policy'], authenticated=True,
                       predicates={name: True for name in u.PREDICATES})
    return dict(request=request, authorization=c.record(
        'workspace-lease-revoke-authorization' if revoke else 'workspace-lease-use-authorization',
        u.authorization_id(owner.key(), revoke), payload))


def reseal(event):
    row = event['authorization']
    event['authorization'] = c.record(row['ref']['kind'], row['ref']['id'], row['payload'],
                                      row['ref']['revision'])
    return event


def reauthorize(event):
    event['authorization']['payload']['command'] = u.command_digest(event['request'])
    return reseal(event)


class UseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        u.check_source()
        fixtures = u.launcher.work_fixtures()
        fixtures.WorkTests.setUpClass()
        cls.work_fixtures = fixtures
        cls.work_case = fixtures.WorkTests()
        work_owner = cls.work_case.owner()
        cls.work_event = fixtures.work_event(work_owner)
        cls.work_result = work_owner.admit(copy.deepcopy(cls.work_event))
        cls.source = dict(source=copy.deepcopy(cls.work_case.source), history=work_owner.history())
        cls.allocation_result = cls.work_case.active_case['allocation_result']
        cls.base = u.Model(copy.deepcopy(cls.source), u.contract_inputs())

    def owner(self, source=None, history=None):
        if source is None and history is None:
            return copy.deepcopy(self.base)
        return u.Model(copy.deepcopy(self.source if source is None else source),
                       u.contract_inputs(), copy.deepcopy(history))

    def reject(self, owner, event, *, revoke=False):
        before, history = owner.snapshot(), owner.history()
        with self.assertRaises(u.ERRORS):
            (owner.revoke if revoke else owner.admit)(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), history)

    def test_actual_work_source_and_inherited_bp04_prefix(self):
        owner = self.owner()
        original = self.work_case.active_case['allocation_owner']
        self.assertIsInstance(owner, a.Model)
        self.assertEqual(len(self.source['source']['allocation_history']), 3)
        self.assertEqual(len(self.source['history']), 1)
        self.assertEqual([entry['type'] for entry in self.source['history']], ['admission'])
        self.assertEqual(owner.history(), original.history())
        self.assertEqual(owner.key(), original.key())
        self.assertEqual(owner.current(), original.current())
        self.assertEqual(owner.lifecycle_current(), original.lifecycle_current())
        self.assertEqual(owner.lease(), original.lease())
        self.assertEqual(owner.holder_binding(), original.holder_binding())
        self.assertEqual(owner.work_admission(), self.work_result['record'])
        self.assertEqual(owner.execution_obligation(), self.work_result['obligation'])
        self.assertIsNone(owner.use_admission())

    def test_incomplete_foreign_and_receipt_seeded_source_reject(self):
        for change in ('missing-work', 'duplicate-work', 'missing-allocation', 'foreign-allocation',
                       'receipt'):
            with self.subTest(change=change):
                source = copy.deepcopy(self.source)
                if change == 'missing-work':
                    source['history'].clear()
                elif change == 'duplicate-work':
                    source['history'].append(copy.deepcopy(source['history'][0]))
                elif change == 'missing-allocation':
                    source['source']['allocation_history'].pop()
                elif change == 'foreign-allocation':
                    source['source']['allocation_history'][2]['request']['idempotency'] = 'foreign'
                else:
                    source['history'] = [copy.deepcopy(self.work_result)]
                with self.assertRaises(u.ERRORS):
                    self.owner(source=source)

    def test_use_exact_work_assignment_merge_and_two_digests(self):
        owner = self.owner()
        event = use_event(owner)
        result = owner.admit(copy.deepcopy(event))
        payload = result['record']['payload']
        work = owner.work_admission()['payload']
        self.assertEqual(payload['work_admission'], owner.work_admission()['ref'])
        self.assertEqual(payload['assignment'], owner.assignment()['ref'])
        self.assertEqual(payload['merge'], work['merge'])
        self.assertEqual(payload['merge_digest'], c.digest(self.source['source']['sources']['merge']))
        self.assertEqual(payload['merge_command_digest'], c.digest(event['request']['merge']))
        self.assertNotEqual(payload['merge_digest'], payload['merge_command_digest'])
        self.assertEqual(payload['current_execution'], work['current_execution'])
        self.assertEqual(payload['ownership'], work['current_execution']['ownership'])
        self.assertEqual(payload['source'], c.digest(owner.use_basis()))
        self.assertEqual(payload['command'], u.command_digest(event['request']))
        self.assertEqual(payload['authorization'], event['authorization']['ref'])
        self.assertEqual(result['obligation']['payload']['command'], payload['merge_command_digest'])

    def test_use_binds_current_positive_lease_without_renewal(self):
        owner = self.owner()
        before_current, before_lifecycle = owner.current(), owner.lifecycle_current()
        before_lease, before_binding = owner.lease(), owner.holder_binding()
        result = owner.admit(use_event(owner))
        payload = result['record']['payload']
        self.assertEqual(payload['allocation'], before_lifecycle)
        self.assertEqual(payload['lease'], before_lease['ref'])
        self.assertEqual(payload['holder_binding'], before_binding['ref'])
        self.assertEqual((payload['generation'], payload['fencing_token']), ('1', '1'))
        self.assertEqual(payload['scope'], before_lease['payload']['scope'])
        self.assertEqual(payload['resource'], before_binding['payload']['bounds']['resource'])
        self.assertEqual(payload['holder'], before_binding['payload']['bounds']['holder'])
        self.assertEqual(payload['credential'], before_binding['payload']['credential'])
        self.assertEqual(payload['holder_policy'], before_binding['payload']['bounds']['holder_policy'])
        self.assertEqual(owner.current(), before_current)
        self.assertEqual(owner.lifecycle_current(), before_lifecycle)
        self.assertEqual(owner.lease(), before_lease)
        self.assertEqual(owner.holder_binding(), before_binding)
        self.assertEqual(len(owner.history()), 4)
        self.assertEqual(owner.outstanding(), result['obligation'])

    def test_actual_execution_restriction_keeps_previously_admitted_use_eligible(self):
        work_owner = self.work_case.owner()
        admitted = work_owner.admit(self.work_fixtures.work_event(work_owner))
        native, reduction = self.work_case.native(work_owner, 'run.request-suspend')
        self.assertEqual(reduction['path'], 'A')
        source = dict(source=copy.deepcopy(self.work_case.source), history=work_owner.history())
        owner = self.owner(source=source)
        self.assertEqual(owner.execution_obligation(), admitted['obligation'])
        self.assertEqual(source['history'][-1]['event'], native)
        self.assertEqual(owner.work_admission(), admitted['record'])
        result = owner.admit(use_event(owner))
        self.assertTrue(result['fresh'])
        self.assertEqual(owner.execution_obligation(), admitted['obligation'])
        self.assertEqual(owner.outstanding(), result['obligation'])

    def test_work_command_resource_holder_and_ownership_drift_reject(self):
        for field in ('work_admission', 'assignment', 'merge', 'resource', 'holder', 'ownership'):
            with self.subTest(field=field):
                owner = self.owner()
                event = use_event(owner)
                if field == 'merge':
                    event['request'][field]['idempotency'] = 'other-merge'
                elif field == 'ownership':
                    event['request'][field] = '2'
                else:
                    event['request'][field]['id'] = 'foreign'
                self.reject(owner, reauthorize(event))

    def test_stale_current_lease_binding_generation_and_token_reject(self):
        for field in ('expected', 'lease', 'holder_binding', 'generation', 'fencing_token'):
            with self.subTest(field=field):
                owner = self.owner()
                event = use_event(owner)
                if field in ('generation', 'fencing_token'):
                    event['request'][field] = '2'
                else:
                    event['request'][field]['id'] = 'foreign'
                self.reject(owner, reauthorize(event))

    def test_nine_independent_use_predicates_and_unknown_shape(self):
        self.assertEqual(len(u.PREDICATES), 9)
        for name in u.PREDICATES:
            with self.subTest(predicate=name):
                owner = self.owner()
                event = use_event(owner)
                event['authorization']['payload']['predicates'][name] = False
                self.reject(owner, reseal(event))
        for change in ('null', 'missing', 'extra'):
            with self.subTest(shape=change):
                owner = self.owner()
                event = use_event(owner)
                predicates = event['authorization']['payload']['predicates']
                if change == 'null':
                    predicates['holder'] = None
                elif change == 'missing':
                    del predicates['holder']
                else:
                    predicates['unknown'] = True
                self.reject(owner, reseal(event))

    def test_use_authorization_key_source_inputs_credential_policy_and_current(self):
        for field, changed in (
                ('key', dict(self.base.key(), workspace='foreign')),
                ('source', c.digest('foreign-source')),
                ('inputs', dict(u.contract_inputs(), digest=c.digest('foreign-inputs'))),
                ('credential', dict(self.base.holder_binding()['payload']['credential'], id='foreign')),
                ('holder_policy', dict(self.base.assignment()['payload']['bounds']['holder_policy'],
                                       id='foreign')),
                ('authenticated', False), ('current', False), ('allowed', False),
                ('command', c.digest('foreign-command'))):
            with self.subTest(field=field):
                owner = self.owner()
                event = use_event(owner)
                event['authorization']['payload'][field] = changed
                self.reject(owner, reseal(event))

    def test_old_work_active_allocation_and_holder_authorizations_cannot_use(self):
        source = self.source['source']
        previous = (self.source['history'][0]['event']['authorization'],
                    source['history'][1]['authorization'],
                    source['allocation_history'][2]['authorization'],
                    source['allocation_history'][2]['holder_authorization'])
        for old in previous:
            with self.subTest(kind=old['ref']['kind']):
                owner = self.owner()
                event = use_event(owner)
                event['authorization'] = copy.deepcopy(old)
                self.reject(owner, event)

    def test_actual_revoke_issues_negative_same_identity_successors(self):
        owner = self.owner()
        prior_current, prior_scope = owner.lifecycle_current(), owner.current()
        prior_lease, prior_binding = owner.lease(), owner.holder_binding()
        event = use_event(owner, revoke=True)
        result = owner.revoke(copy.deepcopy(event))
        self.assertEqual(result['record']['ref']['id'], prior_current['id'])
        self.assertEqual(result['record']['ref']['revision'], '3')
        self.assertEqual(result['record']['payload']['state'], 'revoked')
        self.assertEqual(result['record']['payload']['previous'], prior_current)
        self.assertEqual(result['lease']['ref']['id'], prior_lease['ref']['id'])
        self.assertEqual(result['lease']['ref']['revision'], '2')
        self.assertEqual(result['lease']['payload']['state'], 'revoked')
        self.assertEqual(result['lease']['payload']['previous'], prior_lease['ref'])
        self.assertEqual((result['lease']['payload']['generation'],
                          result['lease']['payload']['fencing_token']), ('2', '2'))
        self.assertEqual(result['holder_binding'], prior_binding)
        self.assertEqual(owner.holder_binding(), prior_binding)
        self.assertEqual(owner.resolve(prior_lease['ref'])['state'], 'positive')
        self.assertEqual(owner.lease(), result['lease'])
        self.assertEqual(owner.lifecycle_current(), result['current'])
        self.assertEqual(owner.current(), prior_scope)
        self.assertFalse(result['physical_fenced'])

    def test_revoke_exact_current_and_independent_authorization_reject(self):
        for field in ('expected', 'lease', 'holder_binding', 'generation', 'fencing_token',
                      'resource', 'holder'):
            with self.subTest(field=field):
                owner = self.owner()
                event = use_event(owner, revoke=True)
                if field in ('generation', 'fencing_token'):
                    event['request'][field] = '2'
                else:
                    event['request'][field]['id'] = 'foreign'
                self.reject(owner, reauthorize(event), revoke=True)
        for field, changed in (('current', False), ('allowed', False),
                               ('key', dict(self.base.key(), workspace='foreign')),
                               ('source', c.digest('foreign-source')),
                               ('command', c.digest('foreign-command'))):
            with self.subTest(authorization=field):
                owner = self.owner()
                event = use_event(owner, revoke=True)
                event['authorization']['payload'][field] = changed
                self.reject(owner, reseal(event), revoke=True)

    def test_revoke_first_forbids_old_and_fresh_use_attempts(self):
        owner = self.owner()
        old_use = use_event(owner)
        result = owner.revoke(use_event(owner, revoke=True))
        self.assertEqual(result['lease']['payload']['state'], 'revoked')
        self.reject(owner, old_use)
        self.reject(owner, use_event(owner))
        self.assertIsNone(owner.use_admission())
        self.assertIsNone(owner.outstanding())
        self.assertEqual(len(owner.history()), 4)

    def test_use_first_revoke_retains_all_three_source_obligations(self):
        owner = self.owner()
        execution = owner.execution_obligation()
        prior_allocation = self.allocation_result['current']
        use = owner.admit(use_event(owner))
        revoke = owner.revoke(use_event(owner, revoke=True))
        self.assertEqual(owner.execution_obligation(), execution)
        self.assertEqual(owner.outstanding(), use['obligation'])
        self.assertEqual(owner.use_admission(), use['record'])
        self.assertTrue(owner.resolve(prior_allocation)['orphan_obligation'])
        self.assertEqual(use['obligation']['payload']['state'], 'outstanding')
        self.assertTrue(revoke['execution_obligation_retained'])
        self.assertTrue(revoke['orphan_obligation_retained'])
        self.assertEqual(len(owner.history()), 5)

    def test_use_grants_only_resource_admission_and_revoke_grants_nothing(self):
        owner = self.owner()
        admitted = owner.admit(use_event(owner))
        self.assertEqual(admitted['grants'], u.GRANTS)
        self.assertEqual({name for name, value in admitted['grants'].items() if value},
                         {'lease_allocated', 'holder_bound', 'writer_assigned',
                          'active_assignment', 'execution_admitted', 'resource_use_admitted'})
        revoked = owner.revoke(use_event(owner, revoke=True))
        for result in (admitted, revoked):
            self.assertFalse(result['workspace_applied'])
            self.assertFalse(result['physical_fenced'])
            self.assertTrue(result['execution_obligation_retained'])
            self.assertTrue(result['orphan_obligation_retained'])
            self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(owner.publication()['payload']['state'], 'not-sent')
        self.assertTrue(all(value is False for value in revoked['grants'].values()))

    def test_exact_historical_retries_claims_and_cross_operation_identity(self):
        owner = self.owner()
        use = use_event(owner)
        first = owner.admit(copy.deepcopy(use))
        revoke = use_event(owner, revoke=True)
        second = owner.revoke(copy.deepcopy(revoke))
        before, history, publication = owner.snapshot(), owner.history(), owner.publication()
        self.assertEqual(owner.admit(copy.deepcopy(use)), dict(first, historical=True, fresh=False))
        self.assertEqual(owner.revoke(copy.deepcopy(revoke)), dict(second, historical=True, fresh=False))
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), history)
        self.assertEqual(owner.publication(), publication)
        other = self.owner()
        other.admit(use_event(other, 'ct122-claim'))
        self.reject(other, use_event(other, 'ct122-second'))
        self.reject(other, use_event(other, 'ct122-claim', revoke=True), revoke=True)
        changed = use_event(other, 'ct122-claim')
        changed['request']['holder']['id'] = 'foreign'
        self.reject(other, reauthorize(changed))

    def test_complete_five_event_restore_and_invalid_histories(self):
        owner = self.owner()
        use = use_event(owner)
        owner.admit(copy.deepcopy(use))
        revoke = use_event(owner, revoke=True)
        owner.revoke(copy.deepcopy(revoke))
        history = owner.history()
        self.assertEqual(len(history), 5)
        self.assertEqual(history[:3], self.source['source']['allocation_history'])
        for variant in (history, tuple(history)):
            restored = self.owner(history=variant)
            self.assertEqual(restored.snapshot(), owner.snapshot())
            self.assertEqual(restored.use_admission(), owner.use_admission())
            self.assertEqual(restored.outstanding(), owner.outstanding())
            self.assertTrue(restored.admit(copy.deepcopy(use))['historical'])
            self.assertTrue(restored.revoke(copy.deepcopy(revoke))['historical'])
            self.assertEqual(restored.history(), history)
        self.assertIsNone(self.owner(history=history[:3]).use_admission())
        self.assertIsNotNone(self.owner(history=history[:4]).use_admission())
        for invalid in (history[:3] + [history[4], history[3]],
                        history[:3] + [history[3], history[3]],
                        history[:2] + history[3:],
                        history[:3] + [owner.use_admission()],
                        history + history[-1:]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(u.ERRORS):
                    self.owner(history=invalid)

    def test_use_fault_windows_are_atomic_and_retryable(self):
        original = self.work_case.active_case['allocation_owner']
        prior_original = original.snapshot()
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(fault=fault):
                owner = self.owner()
                event = use_event(owner)
                before = owner.snapshot()
                with self.assertRaises(u.SimulatedCrash) as caught:
                    owner.admit(copy.deepcopy(event), fault=fault)
                self.assertIs(caught.exception.committed, committed)
                self.assertEqual(owner.use_admission() is not None, committed)
                self.assertEqual(owner.outstanding() is not None, committed)
                if not committed:
                    self.assertEqual(owner.snapshot(), before)
                self.assertEqual(owner.admit(copy.deepcopy(event))['historical'], committed)
                self.assertEqual(original.snapshot(), prior_original)

    def test_revoke_fault_windows_detachment_and_typed_seals(self):
        source = copy.deepcopy(self.source)
        owner = self.owner(source=source)
        source['history'].clear()
        self.assertEqual(owner.snapshot(), self.base.snapshot())
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(fault=fault):
                owner = self.owner()
                admitted = owner.admit(use_event(owner))
                event = use_event(owner, revoke=True)
                before = owner.snapshot()
                with self.assertRaises(u.SimulatedCrash) as caught:
                    owner.revoke(copy.deepcopy(event), fault=fault)
                self.assertIs(caught.exception.committed, committed)
                self.assertEqual(owner.lease()['payload']['state'] == 'revoked', committed)
                self.assertEqual(owner.outstanding(), admitted['obligation'])
                if not committed:
                    self.assertEqual(owner.snapshot(), before)
                self.assertEqual(owner.revoke(copy.deepcopy(event))['historical'], committed)
                stable = owner.snapshot()
                returned = owner.lease()
                returned['payload']['state'] = 'forged'
                owner.history().clear()
                owner.use_admission()['payload']['state'] = 'forged'
                self.assertEqual(owner.snapshot(), stable)
        damaged = self.owner()
        damaged._work_source['history'].clear()
        with self.assertRaises(u.ERRORS):
            damaged.use_basis()
        damaged = self.owner()
        damaged._use_inputs['digest'] = c.digest('forged')
        with self.assertRaises(u.ERRORS):
            damaged.lifecycle_current()
        damaged = self.owner()
        damaged._work_source['history'][0]['result']['fresh'] = 1
        with self.assertRaises(u.ERRORS):
            damaged.snapshot()

    def test_twenty_three_raw_segments_and_primitive_limits(self):
        work_owner = self.work_case.owner()
        for _ in range(4):
            _, applied = self.work_case.native(work_owner, 'run.record-progress')
            self.assertEqual(applied['path'], 'A')
        work_owner.admit(self.work_fixtures.work_event(work_owner))
        self.assertEqual(len(work_owner.history()), 5)
        maximum = dict(source=copy.deepcopy(self.work_case.source), history=work_owner.history())
        active_fixtures = w.launcher.active_fixtures()
        tail, _ = active_fixtures.execution_tail(
            self.work_case.active_case, ['run.record-progress'] * 4)
        maximum['source']['current'] = dict(
            execution=tail,
            workspace=[copy.deepcopy(self.work_case.active_case['sources']['merge'])],
            read=active_fixtures.fresh_read(self.work_case.active_case, merged=True))
        raw = u.source_bytes(maximum)
        source_count = sum(len(value) if type(value) is list else 1 for value in raw.values())
        self.assertEqual(source_count, 21)
        owner = self.owner()
        owner.admit(use_event(owner))
        owner.revoke(use_event(owner, revoke=True))
        suffix = owner.history()[3:]
        self.assertEqual(len(suffix), 2)
        self.assertEqual(source_count + len(suffix), 23)
        self.assertTrue(all(len(segment) <= 65536 for value in raw.values()
                            for segment in (value if type(value) is list else [value])))
        self.assertTrue(all(len(c.common.canonical_json(event)) <= 65536 for event in suffix))
        with self.assertRaises(u.ERRORS):
            self.owner(source=maximum)
        with self.assertRaises(u.ERRORS):
            self.owner(history=owner.history() + owner.history()[-1:])
        for invalid in (dict(self.source, extra=True),
                        dict(source=self.source['source'], history=[]),
                        dict(source=self.source['source'], history='not-a-journal')):
            with self.subTest(invalid=invalid):
                with self.assertRaises(u.ERRORS):
                    u.source_bytes(invalid)
        oversized = copy.deepcopy(self.source)
        oversized['source']['current']['read']['padding'] = 'x' * 65537
        with self.assertRaises(u.ERRORS):
            self.owner(source=oversized)
        cyclic = copy.deepcopy(self.source)
        cyclic['history'][0]['event']['request']['merge']['cycle'] = cyclic
        with self.assertRaises(u.ERRORS):
            u.source_bytes(cyclic)
        for revoke in (False, True):
            with self.subTest(oversized_event=revoke):
                fresh = self.owner()
                event = use_event(fresh, revoke=revoke)
                event['request']['padding'] = 'x' * 65537
                self.reject(fresh, event, revoke=revoke)
        for shape in ('extra', 'null', 'missing'):
            with self.subTest(request_shape=shape):
                fresh = self.owner()
                event = use_event(fresh)
                if shape == 'extra':
                    event['request']['extra'] = True
                elif shape == 'null':
                    event['request']['lease'] = None
                else:
                    del event['request']['holder']
                self.reject(fresh, reauthorize(event))


if __name__ == '__main__':
    unittest.main()
