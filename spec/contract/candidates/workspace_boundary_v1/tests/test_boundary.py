"""CT123: actual protected Context merge, assignment consumption and local fence."""

import copy
import unittest

import validate_boundary as b


c, u = b.c, b.u


def reseal(event, field='authorization'):
    row = event[field]
    event[field] = c.record(row['ref']['kind'], row['ref']['id'], row['payload'],
                            row['ref']['revision'])
    return event


def reauthorize(event):
    for field in ('authorization', 'read_authorization'):
        event[field]['payload']['command'] = b.command_digest(event['request'])
        reseal(event, field)
    return event


def boundary_event(owner, operation=b.CONSUME, identity=None, tail=(), resource=None):
    """Issue separate current BP03 decisions over the actual owned cut."""
    if identity is None:
        identity = {b.CONSUME: 'ct123-consume', b.FENCE: 'ct123-fence',
                    b.REVOKE: 'ct123-context-revoke'}[operation]
    tail = copy.deepcopy(list(tail))
    if resource is None:
        if tail:
            source = owner._boundary_source
            resource = u.Model(copy.deepcopy(source['source']), u.contract_inputs(),
                               copy.deepcopy(source['history'] + tail))
            current_resource = b.resource_facts(resource)
        else:
            current_resource = owner.resource()
    else:
        current_resource = b.resource_facts(resource)
    facts = owner.facts()
    active = facts['active']
    bounds = active['payload']['bounds']
    lease, binding = current_resource['lease'], current_resource['binding']
    if operation == b.CONSUME:
        q = dict(operation=operation, idempotency=identity, expected=owner.current(),
                 work_admission=facts['work']['ref'], use_admission=facts['use']['ref'],
                 merge=copy.deepcopy(facts['use']['payload']['merge']),
                 lease=lease['ref'], holder_binding=binding['ref'],
                 generation=lease['payload']['generation'],
                 fencing_token=lease['payload']['fencing_token'],
                 holder=copy.deepcopy(bounds['holder']),
                 credential=copy.deepcopy(binding['payload']['credential']),
                 ownership=bounds['ownership'],
                 expected_fence=owner.fence()['ref'] if owner.fence() else None)
    elif operation == b.FENCE:
        q = dict(operation=operation, idempotency=identity,
                 expected_fence=owner.fence()['ref'] if owner.fence() else None,
                 lifecycle=current_resource['lifecycle']['ref'], lease=lease['ref'],
                 holder_binding=binding['ref'], generation=lease['payload']['generation'],
                 fencing_token=lease['payload']['fencing_token'],
                 holder=copy.deepcopy(binding['payload']['bounds']['holder']),
                 resource=copy.deepcopy(binding['payload']['bounds']['resource']),
                 tail_digest=c.digest(tail))
    elif operation == b.REVOKE:
        q = dict(operation=operation, idempotency=identity, expected=owner.current())
    else:
        raise ValueError(operation)
    common = dict(issuer='BP03-Authorization', key=owner.key(),
                  command=b.command_digest(q), source=c.digest(owner.boundary_basis()),
                  inputs=b.contract_inputs(), current=True, allowed=True)
    payload = dict(common, predicates={name: True for name in
                   (b.PREDICATES if operation == b.CONSUME else b.ADMIN_PREDICATES)})
    if operation == b.CONSUME:
        payload.update(holder=copy.deepcopy(bounds['holder']),
                       credential=copy.deepcopy(binding['payload']['credential']),
                       holder_binding=binding['ref'], ownership=bounds['ownership'],
                       holder_policy=copy.deepcopy(bounds['holder_policy']),
                       authenticated=True)
    read = dict(common, predicates={name: True for name in b.READ_PREDICATES})
    event = dict(request=q, authorization=c.record('workspace-boundary-authorization',
                 b.authorization_id(owner.key(), operation), payload),
                 read_authorization=c.record('workspace-boundary-authorization',
                 b.authorization_id(owner.key(), 'read'), read))
    if operation == b.CONSUME:
        event['native'] = copy.deepcopy(owner._sources['merge'])
    elif operation == b.FENCE:
        event['bp04_tail'] = tail
    return event


class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b.check_source()
        fixtures = b.launcher.use_fixtures()
        fixtures.UseTests.setUpClass()
        cls.fixtures = fixtures
        cls.use_case = fixtures.UseTests()
        resource = cls.use_case.owner()
        cls.use_event = fixtures.use_event(resource)
        cls.use_result = resource.admit(copy.deepcopy(cls.use_event))
        cls.resource_owner = resource
        cls.source = dict(source=copy.deepcopy(cls.use_case.source),
                          history=resource.history())
        cls.base = b.Model(copy.deepcopy(cls.source), b.contract_inputs())
        fenced = copy.deepcopy(cls.base)
        cls.positive_fence_event = boundary_event(fenced, b.FENCE)
        cls.positive_fence_result = fenced.install_fence(copy.deepcopy(cls.positive_fence_event))
        cls.fenced = fenced
        revoked_resource = copy.deepcopy(resource)
        cls.bp04_revoke_event = fixtures.use_event(revoked_resource, revoke=True)
        cls.bp04_revoke_result = revoked_resource.revoke(copy.deepcopy(cls.bp04_revoke_event))
        cls.revoked_resource = revoked_resource

    def owner(self, fenced=False, source=None, history=None):
        if source is None and history is None:
            return copy.deepcopy(self.fenced if fenced else self.base)
        return b.Model(copy.deepcopy(self.source if source is None else source),
                       b.contract_inputs(), copy.deepcopy(history))

    def reject(self, owner, event, operation=None):
        before, journal, workspace = owner.snapshot(), owner.history(), owner.workspace()
        with self.assertRaises(b.ERRORS):
            (owner.apply if operation is None else operation)(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), journal)
        self.assertEqual(owner.workspace(), workspace)

    def test_actual_source_reconstructs_active_work_use_and_native_hidden_state(self):
        owner = self.owner()
        facts = owner.facts()
        self.assertIsInstance(owner, b.v.Model)
        self.assertEqual(facts['active']['ref'], owner.current())
        self.assertEqual(facts['work'], self.resource_owner.work_admission())
        self.assertEqual(facts['use'], self.use_result['record'])
        self.assertEqual(facts['execution_obligation'], self.resource_owner.execution_obligation())
        self.assertEqual(facts['resource_obligation'], self.use_result['obligation'])
        self.assertTrue(facts['orphan_obligation'])
        self.assertEqual(owner.resource()['lease'], self.resource_owner.lease())
        self.assertEqual(owner.workspace()['heads'][owner.key()['workspace']],
                         facts['active']['payload']['bounds']['workspace'])
        self.assertIs(type(owner._workspace_ids), set)
        self.assertTrue(all(type(key) is tuple for key in owner._bindings))
        self.assertTrue(all(type(value) is tuple for value in owner._replays.values()))
        self.assertEqual(len(owner.history()), 2)

    def test_positive_fence_installs_current_watermark_without_merge_or_physical_ack(self):
        owner = self.owner()
        event = boundary_event(owner, b.FENCE)
        prior_current, prior_workspace = owner.current(), owner.workspace()
        result = owner.install_fence(copy.deepcopy(event))
        fence = owner.fence()
        self.assertEqual(result['record'], fence)
        self.assertEqual(fence['payload']['state'], 'positive')
        self.assertEqual(fence['payload']['generation'], '1')
        self.assertEqual(fence['payload']['fencing_token'], '1')
        self.assertEqual(fence['payload']['lease'], self.resource_owner.lease()['ref'])
        self.assertEqual(fence['payload']['holder_binding'], self.resource_owner.holder_binding()['ref'])
        self.assertEqual(owner.current(), prior_current)
        self.assertEqual(owner.workspace(), prior_workspace)
        self.assertFalse(result['workspace_applied'])
        self.assertFalse(result['physical_fenced'])
        self.assertTrue(result['obligations_retained'])
        self.assertTrue(all(value is False for value in result['grants'].values()))
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')

    def test_real_native_merge_consumes_revision_three_and_retains_obligations(self):
        owner = self.owner(fenced=True)
        event = boundary_event(owner)
        prior = owner.workspace()
        result = owner.consume(copy.deepcopy(event))
        payload = result['record']['payload']
        self.assertEqual(result['record']['ref']['revision'], '3')
        self.assertEqual(result['record']['ref']['id'], owner.facts()['active']['ref']['id'])
        self.assertEqual(payload['state'], 'consumed')
        self.assertEqual(payload['previous'], owner.facts()['active']['ref'])
        self.assertEqual(payload['work_admission'], owner.facts()['work']['ref'])
        self.assertEqual(payload['use_admission'], owner.facts()['use']['ref'])
        self.assertEqual(payload['fence'], owner.fence()['ref'])
        self.assertNotEqual(owner.workspace(), prior)
        self.assertEqual(owner.workspace()['heads'][owner.key()['workspace']], payload['merged_workspace'])
        self.assertEqual(result['completion']['payload']['workspace'], payload['merged_workspace'])
        self.assertEqual(result['completion']['payload']['state'], 'merged')
        self.assertEqual(result['grants'], b.GRANTS)
        self.assertTrue(result['workspace_applied'])
        self.assertFalse(result['physical_fenced'])
        self.assertTrue(result['obligations_retained'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(owner.current(), result['current'])
        self.assertEqual(owner.resolve(result['current']), payload)
        self.assertEqual(owner.facts()['execution_obligation'], self.resource_owner.execution_obligation())
        self.assertEqual(owner.facts()['resource_obligation'], self.use_result['obligation'])

    def test_exact_command_and_native_envelope_are_separately_bound(self):
        owner = self.owner(fenced=True)
        event = boundary_event(owner)
        use = owner.facts()['use']['payload']
        self.assertEqual(event['request']['merge'], use['merge'])
        self.assertEqual(c.digest(event['request']['merge']), use['merge_command_digest'])
        self.assertEqual(c.digest(event['native']), use['merge_digest'])
        self.assertNotEqual(use['merge_command_digest'], use['merge_digest'])
        self.assertEqual(event['authorization']['payload']['command'], b.command_digest(event['request']))
        for name in ('expected', 'work_admission', 'use_admission', 'merge', 'native'):
            with self.subTest(name=name):
                candidate = self.owner(fenced=True)
                changed = boundary_event(candidate)
                if name == 'merge':
                    changed['request']['merge']['idempotency'] = 'foreign-merge'
                elif name == 'native':
                    changed['native']['request']['idempotency'] = 'foreign-merge'
                else:
                    changed['request'][name]['id'] = 'foreign'
                self.reject(candidate, reauthorize(changed))

    def test_no_fence_stale_fence_and_foreign_holder_cannot_merge(self):
        owner = self.owner()
        self.reject(owner, boundary_event(owner))
        for name in ('expected_fence', 'holder', 'credential', 'lease', 'holder_binding',
                     'generation', 'fencing_token', 'ownership'):
            with self.subTest(name=name):
                candidate = self.owner(fenced=True)
                event = boundary_event(candidate)
                if name in ('generation', 'fencing_token', 'ownership'):
                    event['request'][name] = '2'
                elif name == 'expected_fence':
                    event['request'][name] = None
                else:
                    event['request'][name]['id'] = 'foreign'
                self.reject(candidate, reauthorize(event))

    def test_fence_requires_actual_bp04_current_and_exact_tail(self):
        for name in ('expected_fence', 'lifecycle', 'lease', 'holder_binding',
                     'generation', 'fencing_token', 'holder', 'resource', 'tail_digest'):
            with self.subTest(name=name):
                owner = self.owner()
                event = boundary_event(owner, b.FENCE)
                if name in ('generation', 'fencing_token'):
                    event['request'][name] = '2'
                elif name == 'expected_fence':
                    event['request'][name] = owner.current()
                elif name == 'tail_digest':
                    event['request'][name] = c.digest(['foreign-tail'])
                else:
                    event['request'][name]['id'] = 'foreign'
                self.reject(owner, reauthorize(event))
        owner = self.owner(fenced=True)
        tail = [self.bp04_revoke_event]
        event = boundary_event(owner, b.FENCE, 'ct123-negative-fence', tail,
                               self.revoked_resource)
        self.assertEqual(event['request']['tail_digest'], c.digest(tail))
        self.assertEqual(event['request']['lifecycle'], self.revoked_resource.lifecycle_current())
        result = owner.install_fence(copy.deepcopy(event))
        self.assertEqual(result['record']['payload']['state'], 'revoked')
        self.assertEqual(owner.resource()['lease'], self.revoked_resource.lease())

    def test_negative_fence_advances_watermark_once_without_reset(self):
        owner = self.owner(fenced=True)
        positive = owner.fence()
        tail = [self.bp04_revoke_event]
        event = boundary_event(owner, b.FENCE, 'ct123-negative-fence', tail,
                               self.revoked_resource)
        result = owner.install_fence(copy.deepcopy(event))
        negative = owner.fence()
        self.assertEqual(negative['ref']['id'], positive['ref']['id'])
        self.assertEqual(negative['ref']['revision'], '2')
        self.assertEqual(negative['payload']['previous'], positive['ref'])
        self.assertEqual((negative['payload']['generation'], negative['payload']['fencing_token']), ('2', '2'))
        self.assertFalse(result['physical_fenced'])
        self.assertEqual(owner._resource_tail, tail)
        self.reject(owner, boundary_event(owner, b.FENCE, 'ct123-fence-reset'))
        self.reject(owner, boundary_event(owner, b.FENCE, 'ct123-fence-again', tail,
                                          self.revoked_resource))

    def test_negative_fence_first_blocks_old_admitted_use_at_boundary(self):
        owner = self.owner()
        tail = [self.bp04_revoke_event]
        negative = owner.install_fence(boundary_event(owner, b.FENCE,
                  'ct123-negative-first', tail, self.revoked_resource))
        self.assertEqual(negative['record']['payload']['state'], 'revoked')
        self.assertEqual(owner.facts()['use'], self.use_result['record'])
        self.assertEqual(owner.facts()['resource_obligation'], self.use_result['obligation'])
        self.reject(owner, boundary_event(owner))
        self.assertEqual(owner.current(), owner.facts()['active']['ref'])
        self.assertEqual(owner.workspace()['heads'][owner.key()['workspace']],
                         owner.facts()['active']['payload']['bounds']['workspace'])

    def test_merge_first_then_negative_fence_keeps_consumed_fact_and_read_replay(self):
        owner = self.owner(fenced=True)
        event = boundary_event(owner)
        consumed = owner.consume(copy.deepcopy(event))
        current, workspace = owner.current(), owner.workspace()
        tail = [self.bp04_revoke_event]
        owner.install_fence(boundary_event(owner, b.FENCE, 'ct123-negative-after',
                            tail, self.revoked_resource))
        self.assertEqual(owner.fence()['payload']['state'], 'revoked')
        self.assertEqual(owner.current(), current)
        self.assertEqual(owner.workspace(), workspace)
        event['authorization']['payload']['allowed'] = False
        reseal(event)
        before, history, publication = owner.snapshot(), owner.history(), owner.publication()
        self.assertEqual(owner.consume(copy.deepcopy(event)),
                         dict(consumed, historical=True, fresh=False))
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), history)
        self.assertEqual(owner.publication(), publication)

    def test_context_revoke_first_blocks_consumption_without_bp04_revoke(self):
        owner = self.owner(fenced=True)
        workspace, resource = owner.workspace(), owner.resource()
        result = owner.revoke(boundary_event(owner, b.REVOKE))
        self.assertEqual(result['record']['payload']['state'], 'revoked')
        self.assertEqual(result['record']['ref']['revision'], '3')
        self.assertFalse(result['workspace_applied'])
        self.assertIsNone(result['completion'])
        self.assertEqual(owner.workspace(), workspace)
        self.assertEqual(owner.resource(), resource)
        self.assertEqual(owner.fence()['payload']['state'], 'positive')
        self.reject(owner, boundary_event(owner))

    def test_consumption_first_cannot_be_context_revoked_or_reclaimed(self):
        owner = self.owner(fenced=True)
        consumed = owner.consume(boundary_event(owner))
        current, workspace = owner.current(), owner.workspace()
        self.reject(owner, boundary_event(owner, b.REVOKE))
        self.reject(owner, boundary_event(owner, b.CONSUME, 'ct123-second-consume'))
        self.assertEqual(owner.current(), current)
        self.assertEqual(owner.workspace(), workspace)
        self.assertEqual(owner.resolve(current), consumed['record']['payload'])

    def test_ten_mutation_predicates_each_independently_deny_merge(self):
        self.assertEqual(len(b.PREDICATES), 10)
        for name in b.PREDICATES:
            with self.subTest(predicate=name):
                owner = self.owner(fenced=True)
                event = boundary_event(owner)
                event['authorization']['payload']['predicates'][name] = False
                self.reject(owner, reseal(event))
        for variant in ('missing', 'extra', 'null'):
            with self.subTest(shape=variant):
                owner = self.owner(fenced=True)
                event = boundary_event(owner)
                predicates = event['authorization']['payload']['predicates']
                if variant == 'missing':
                    del predicates['purpose']
                elif variant == 'extra':
                    predicates['unissued'] = True
                else:
                    predicates['purpose'] = None
                self.reject(owner, reseal(event))

    def test_five_admin_predicates_each_deny_fence_and_context_revoke(self):
        self.assertEqual(len(b.ADMIN_PREDICATES), 5)
        for operation in (b.FENCE, b.REVOKE):
            for name in b.ADMIN_PREDICATES:
                with self.subTest(operation=operation, predicate=name):
                    owner = self.owner(fenced=(operation == b.REVOKE))
                    event = boundary_event(owner, operation)
                    event['authorization']['payload']['predicates'][name] = False
                    self.reject(owner, reseal(event))

    def test_five_read_predicates_govern_fresh_and_historical_access(self):
        self.assertEqual(len(b.READ_PREDICATES), 5)
        owner = self.owner(fenced=True)
        event = boundary_event(owner)
        owner.consume(copy.deepcopy(event))
        for name in b.READ_PREDICATES:
            with self.subTest(predicate=name):
                fresh_owner = self.owner(fenced=True)
                fresh = boundary_event(fresh_owner)
                fresh['read_authorization']['payload']['predicates'][name] = False
                self.reject(fresh_owner, reseal(fresh, 'read_authorization'))
                old = copy.deepcopy(event)
                old['read_authorization']['payload']['predicates'][name] = False
                self.reject(owner, reseal(old, 'read_authorization'))
        self.assertTrue(owner.consume(copy.deepcopy(event))['historical'])

    def test_authorization_source_command_holder_and_current_are_exact(self):
        for name, value in (('key', dict(self.base.key(), workspace='foreign')),
                            ('source', c.digest('foreign-source')),
                            ('inputs', dict(b.contract_inputs(), digest=c.digest('foreign'))),
                            ('command', c.digest('foreign-command')),
                            ('current', False), ('allowed', False),
                            ('authenticated', False), ('ownership', '2')):
            with self.subTest(field=name):
                owner = self.owner(fenced=True)
                event = boundary_event(owner)
                event['authorization']['payload'][name] = value
                self.reject(owner, reseal(event))
        for name in ('holder', 'credential', 'holder_binding', 'holder_policy'):
            with self.subTest(field=name):
                owner = self.owner(fenced=True)
                event = boundary_event(owner)
                event['authorization']['payload'][name]['id'] = 'foreign'
                self.reject(owner, reseal(event))
        owner = self.owner(fenced=True)
        event = boundary_event(owner)
        event['authorization'] = copy.deepcopy(self.use_event['authorization'])
        self.reject(owner, event)

    def test_exact_replays_and_competing_claims_do_not_repeat_native_write(self):
        owner = self.owner(fenced=True)
        event = boundary_event(owner)
        first = owner.consume(copy.deepcopy(event))
        native_replays = copy.deepcopy(owner._replays)
        before, journal, publication = owner.snapshot(), owner.history(), owner.publication()
        self.assertEqual(owner.apply(copy.deepcopy(event)),
                         dict(first, historical=True, fresh=False))
        self.assertEqual(owner._replays, native_replays)
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), journal)
        self.assertEqual(owner.publication(), publication)
        changed_native = copy.deepcopy(event)
        changed_native['native']['request']['idempotency'] = 'ct123-altered-native-replay'
        self.assertEqual(c.common.canonical_json(changed_native['request']),
                         c.common.canonical_json(event['request']))
        self.reject(owner, changed_native)
        self.assertEqual(owner._replays, native_replays)
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.history(), journal)
        changed = copy.deepcopy(event)
        changed['request']['ownership'] = '2'
        self.reject(owner, reauthorize(changed))
        self.reject(owner, boundary_event(owner, identity='ct123-other-claim'))
        other = self.owner()
        fence = boundary_event(other, b.FENCE, identity='ct123-shared-id')
        first_fence = other.install_fence(copy.deepcopy(fence))
        self.assertEqual(other.install_fence(copy.deepcopy(fence)),
                         dict(first_fence, historical=True, fresh=False))
        fence_before, fence_journal = other.snapshot(), other.history()
        fence_replays = copy.deepcopy(other._replays)
        changed_tail = copy.deepcopy(fence)
        changed_tail['bp04_tail'] = [copy.deepcopy(self.bp04_revoke_event)]
        self.assertEqual(c.common.canonical_json(changed_tail['request']),
                         c.common.canonical_json(fence['request']))
        self.reject(other, changed_tail)
        self.assertEqual(other.snapshot(), fence_before)
        self.assertEqual(other.history(), fence_journal)
        self.assertEqual(other._replays, fence_replays)
        self.reject(other, boundary_event(other, b.CONSUME, identity='ct123-shared-id'))

    def test_full_five_event_restore_and_invalid_journal_orders(self):
        owner = self.owner()
        positive = boundary_event(owner, b.FENCE)
        owner.install_fence(copy.deepcopy(positive))
        consume = boundary_event(owner)
        owner.consume(copy.deepcopy(consume))
        tail = [self.bp04_revoke_event]
        negative = boundary_event(owner, b.FENCE, 'ct123-negative-after',
                                  tail, self.revoked_resource)
        owner.install_fence(copy.deepcopy(negative))
        history = owner.history()
        self.assertEqual(len(history), 5)
        for variant in (history, tuple(history)):
            restored = self.owner(history=variant)
            self.assertEqual(restored.snapshot(), owner.snapshot())
            self.assertEqual(restored.workspace(), owner.workspace())
            self.assertEqual(restored.history(), history)
            self.assertTrue(restored.consume(copy.deepcopy(consume))['historical'])
            self.assertTrue(restored.install_fence(copy.deepcopy(positive))['historical'])
            self.assertTrue(restored.install_fence(copy.deepcopy(negative))['historical'])
        self.assertIsNone(self.owner(history=history[:2]).fence())
        self.assertEqual(self.owner(history=history[:3]).fence()['payload']['state'], 'positive')
        for invalid in (history[:2]+[history[3], history[2], history[4]],
                        history[:2]+[history[2], history[2]],
                        history[:2]+[history[4]], history+[history[-1]],
                        history[:2]+[owner.fence()]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(b.ERRORS):
                    self.owner(history=invalid)

    def test_before_and_after_commit_faults_preserve_or_commit_all_fields(self):
        for operation in (b.FENCE, b.CONSUME, b.REVOKE):
            for fault, committed in (('before-commit', False), ('after-commit', True)):
                with self.subTest(operation=operation, fault=fault):
                    owner = self.owner(fenced=(operation != b.FENCE))
                    event = boundary_event(owner, operation)
                    before, workspace, history = owner.snapshot(), owner.workspace(), owner.history()
                    with self.assertRaises(b.SimulatedCrash) as caught:
                        owner.apply(copy.deepcopy(event), fault=fault)
                    self.assertIs(caught.exception.committed, committed)
                    if not committed:
                        self.assertEqual(owner.snapshot(), before)
                        self.assertEqual(owner.workspace(), workspace)
                        self.assertEqual(owner.history(), history)
                    retry = owner.apply(copy.deepcopy(event))
                    self.assertIs(retry['historical'], committed)
                    self.assertEqual(len(owner.history()), len(history)+1)
                    self.assertEqual(retry['workspace_applied'], operation == b.CONSUME)

    def test_detached_views_and_typed_seal_protect_hidden_native_knowledge(self):
        source = copy.deepcopy(self.source)
        owner = self.owner(source=source)
        source['history'].clear()
        self.assertEqual(owner.snapshot(), self.base.snapshot())
        stable = owner.snapshot()
        owner.workspace()['heads'].clear()
        owner.facts()['active']['payload']['state'] = 'forged'
        owner.resource()['lease']['payload']['state'] = 'forged'
        owner.history().clear()
        self.assertEqual(owner.snapshot(), stable)
        for damage in ('identities', 'binding-key', 'replay-tuple', 'bool-alias', 'source'):
            with self.subTest(damage=damage):
                damaged = self.owner()
                if damage == 'identities':
                    damaged._workspace_ids.add(1)
                elif damage == 'binding-key':
                    damaged._bindings[(True, 'foreign', '1')] = c.digest('foreign')
                elif damage == 'replay-tuple':
                    key = next(iter(damaged._replays))
                    damaged._replays[key] = list(damaged._replays[key])
                elif damage == 'bool-alias':
                    damaged._boundary_source['history'][3]['authorization']['payload']['allowed'] = 1
                else:
                    damaged._boundary_source['history'].clear()
                with self.assertRaises(b.ERRORS):
                    damaged.snapshot()

    def test_raw_source_event_history_and_shape_bounds_are_enforced(self):
        raw = b.source_bytes(self.source)
        count = sum(len(value) if type(value) is list else 1 for value in raw.values())
        self.assertLessEqual(count, 23)
        self.assertEqual(len(self.source['history']), 4)
        self.assertEqual(self.source['history'][:3],
                         self.source['source']['source']['allocation_history'])
        self.assertTrue(all(len(item) <= 65536 for value in raw.values()
                            for item in (value if type(value) is list else [value])))
        for invalid in (dict(self.source, extra=True),
                        dict(source=self.source['source'], history=[]),
                        dict(source=self.source['source'], history='invalid')):
            with self.assertRaises(b.ERRORS):
                b.source_bytes(invalid)
        with self.assertRaises(b.ERRORS):
            self.owner(source=dict(self.source, history=self.source['history'][:3]))
        for operation in (b.FENCE, b.CONSUME, b.REVOKE):
            with self.subTest(operation=operation):
                owner = self.owner(fenced=(operation != b.FENCE))
                event = boundary_event(owner, operation)
                event['request']['padding'] = 'x' * 65537
                self.reject(owner, event)
        owner = self.owner()
        event = boundary_event(owner, b.FENCE)
        event['bp04_tail'] = [self.bp04_revoke_event, self.bp04_revoke_event]
        self.reject(owner, event)
        with self.assertRaises(b.ERRORS):
            self.owner(history=self.base.history()+[event, event, event, event])


if __name__ == '__main__':
    unittest.main()
