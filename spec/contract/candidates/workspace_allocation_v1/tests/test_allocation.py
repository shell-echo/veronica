"""CT119: one BP04 scoped allocation consuming an actual CT118 pending fact."""

import copy
import unittest

import validate_allocation as v


c, p, s = v.c, v.p, v.s


def allocation_event(owner, case, pending, *, identity='ct119-allocation', request_edit=None):
    q = dict(operation='allocate-workspace-writer', idempotency=identity,
             expected=copy.deepcopy(case['scope_basis']['expected']),
             scope=copy.deepcopy(case['scope_basis']['scope']['ref']),
             pending=copy.deepcopy(pending['current']))
    for name in ('resource', 'holder', 'holder_policy'):
        q[name] = copy.deepcopy(case['pending_event']['request'][name])
    if request_edit:
        request_edit(q)
    decision = dict(issuer='BP03-Authorization', key=owner.key(),
                    command=v.command_digest(q), source_basis=owner.allocation_basis(),
                    current=True, allowed=True)
    holder = dict(decision, bounds=copy.deepcopy(case['pending_event']['request']),
                  credential=case['context_fixtures'].ext('holder-credential', 'ct119-credential'),
                  authenticated=True)
    return dict(request=q,
                authorization=c.record('workspace-allocation-authorization',
                                       v.authorization_id(owner.key()), decision),
                holder_authorization=c.record('workspace-holder-authorization',
                                              v.holder_authorization_id(owner.key()), holder))


def reseal(event, field):
    """Keep a protected decision structurally valid while changing one premise."""
    row = event[field]
    event[field] = c.record(row['ref']['kind'], row['ref']['id'], row['payload'],
                            row['ref']['revision'])
    return event


class AllocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        fixtures = v.launcher.pending_fixtures()
        case = fixtures.source_case()
        pending_owner = p.Model(copy.deepcopy(case['sources']), p.contract_inputs())
        pending_event = fixtures.pending_event(pending_owner, case)
        pending_result = pending_owner.propose(copy.deepcopy(pending_event))
        case['pending_event'] = pending_event
        case['pending_result'] = pending_result
        case['pending_owner'] = pending_owner
        cls.case = case
        cls.base = v.Model(copy.deepcopy(case['sources']), [copy.deepcopy(pending_event)],
                           v.contract_inputs())

    def owner(self):
        return copy.deepcopy(self.base)

    def event(self, owner, **kwargs):
        return allocation_event(owner, self.case, self.case['pending_result'], **kwargs)

    def rejected(self, owner, event):
        before = owner.snapshot()
        with self.assertRaises(v.ERRORS):
            owner.allocate(copy.deepcopy(event))
        self.assertEqual(owner.snapshot(), before)

    def source_rejected(self, sources=None, pending_history=None, history=None):
        raw = copy.deepcopy(self.case['sources'] if sources is None else sources)
        pending = copy.deepcopy([self.case['pending_event']] if pending_history is None
                                else pending_history)
        with self.assertRaises(v.ERRORS):
            v.Model(raw, pending, v.contract_inputs(), history)

    def test_real_pending_allocation_reuses_one_bp04_owner_and_current(self):
        owner = self.owner()
        event = self.event(owner)
        before = owner.snapshot()
        result = owner.allocate(copy.deepcopy(event))
        self.assertEqual(owner.current(), before['_current']['ref'])
        self.assertEqual(result['key'], owner.key())
        self.assertEqual(result['current'], owner.lifecycle_current())
        self.assertEqual(result['record']['ref']['id'], before['_lifecycle']['ref']['id'])
        self.assertEqual(result['record']['ref']['revision'], '2')
        self.assertEqual(result['record']['payload']['previous'], before['_lifecycle']['ref'])
        self.assertEqual(owner.resolve(before['_lifecycle']['ref'])['state'], 'planned')
        self.assertEqual(len(owner.history()), 3)
        self.assertEqual(owner.history()[:2], self.case['sources']['workspace']['history'])
        self.assertEqual(owner.history()[2], event)
        self.assertEqual(self.case['pending_owner'].current(), self.case['pending_result']['current'])
        with self.assertRaises(v.ERRORS):
            owner.pending_basis(owner.current(), owner.lifecycle_current())

    def test_allocation_lease_binding_and_entire_merge_bounds_are_exact(self):
        owner = self.owner()
        event = self.event(owner)
        result = owner.allocate(copy.deepcopy(event))
        lease, binding = result['lease'], result['holder_binding']
        pending = self.case['pending_result']
        for row in (lease, binding, result['record']):
            self.assertEqual(row['payload']['pending'], pending['current'])
            self.assertEqual(row['payload']['scope'], event['request']['scope'])
            self.assertEqual(row['payload']['key'], owner.key())
            self.assertEqual(row['payload']['previous'], event['request']['expected'])
            self.assertEqual(owner.resolve(row['ref']), row['payload'])
        self.assertEqual(binding['payload']['bounds'], pending['record']['payload']['bounds'])
        self.assertEqual(binding['payload']['credential'], event['holder_authorization']['payload']['credential'])
        self.assertEqual(binding['payload']['holder_authorization'], event['holder_authorization']['ref'])
        self.assertEqual(binding['payload']['lease_generation'], '1')
        self.assertEqual(binding['payload']['fencing_token'], '1')
        self.assertEqual(lease['payload']['merge'], pending['record']['payload']['merge'])
        self.assertEqual(lease['payload']['holder_binding'], binding['ref'])
        self.assertEqual(lease['payload']['generation'], '1')
        self.assertEqual(lease['payload']['fencing_token'], '1')
        self.assertEqual(lease['payload']['state'], 'positive')
        self.assertEqual(result['record']['payload']['lease'], lease['ref'])
        self.assertEqual(result['record']['payload']['holder_binding'], binding['ref'])

    def test_eight_raw_source_digests_are_independent_commitments(self):
        owner = self.owner()
        raw = self.case['sources']
        expected = dict(seed=c.digest(raw['workspace']['producer']['seed']),
                        fork=c.digest(raw['workspace']['producer']['fork']),
                        claim=c.digest(raw['workspace']['history'][0]),
                        plan=c.digest(raw['workspace']['history'][1]),
                        create=c.digest(raw['execution'][0]),
                        activate=c.digest(raw['execution'][1]), merge=c.digest(raw['merge']),
                        pending=c.digest(self.case['pending_event']))
        self.assertEqual(owner.allocation_basis(), expected)
        event = self.event(owner)
        self.assertEqual(event['authorization']['payload']['source_basis'], expected)
        self.assertEqual(event['holder_authorization']['payload']['source_basis'], expected)
        result = owner.allocate(event)
        for name in ('record', 'lease', 'holder_binding'):
            self.assertEqual(result[name]['payload']['source_basis'], expected)

    def test_orphan_allocation_is_not_active_writer_or_use_admission(self):
        owner = self.owner()
        result = owner.allocate(self.event(owner))
        self.assertIs(result['record']['payload']['orphan_obligation'], True)
        self.assertIs(result['workspace_applied'], False)
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(owner.publication(), result['publication'])
        self.assertEqual(owner.lease(), result['lease'])
        self.assertEqual(owner.holder_binding(), result['holder_binding'])
        self.assertEqual(result['grants'], v.GRANTS)
        self.assertIs(result['grants']['lease_allocated'], True)
        self.assertIs(result['grants']['holder_bound'], True)
        self.assertTrue(all(value is False for key, value in result['grants'].items()
                            if key not in ('lease_allocated', 'holder_bound')))
        self.assertNotIn('active_assignment', result['record']['payload'])

    def test_planned_predecessor_null_foreign_and_stale_are_rejected(self):
        owner = self.owner()
        wrong = self.case['pending_result']['current']
        variants = (('expected', None), ('expected', wrong),
                    ('expected', self.case['scope_basis']['scope']['ref']),
                    ('scope', wrong), ('pending', self.case['scope_basis']['expected']))
        for field, value in variants:
            with self.subTest(field=field, value=value):
                self.rejected(owner, self.event(owner, request_edit=lambda q: q.update({field: value})))
        self.assertIsNone(owner.lease())
        self.assertEqual(owner.lifecycle_current(), self.case['scope_basis']['expected'])

    def test_pending_must_be_actual_owned_current_and_source_complete(self):
        self.source_rejected(pending_history=[])
        self.source_rejected(pending_history=[self.case['pending_result']['record']])
        changed = copy.deepcopy(self.case['pending_event'])
        changed['authorization']['payload']['allowed'] = False
        self.source_rejected(pending_history=[changed])
        owner = self.owner()
        event = self.event(owner)
        event['request']['pending'] = self.case['scope_basis']['scope']['ref']
        self.rejected(owner, event)

    def test_valid_alternate_pending_and_native_source_mismatch_reject(self):
        case = self.case
        parent = p.Model(copy.deepcopy(case['sources']), p.contract_inputs())
        alternate = case['context_fixtures'].ext('worker', 'another-holder')
        alternate_event = v.launcher.pending_fixtures().pending_event(
            parent, case, request_edit=lambda q: q.update(holder=alternate))
        alternative = parent.propose(copy.deepcopy(alternate_event))
        self.assertNotEqual(alternative['current'], case['pending_result']['current'])
        owner = v.Model(copy.deepcopy(case['sources']), [alternate_event], v.contract_inputs())
        original_event = self.event(owner)
        self.rejected(owner, original_event)
        self.assertEqual(owner.allocation_basis()['pending'], c.digest(alternate_event))
        actor = c.digest(['different-actor'])
        variant = v.launcher.pending_fixtures().execution_variant(
            case, create_actor=actor, activate_actor=actor)
        raw = copy.deepcopy(case['sources'])
        raw['execution'] = variant
        self.source_rejected(sources=raw)
        raw = copy.deepcopy(case['sources'])
        raw['merge']['request']['expected'] = case['sources']['merge']['request']['source']
        self.source_rejected(sources=raw)

    def test_allocation_authorization_current_allowed_issuer_independently_reject(self):
        owner = self.owner()
        for field, value in (('current', False), ('allowed', False),
                             ('issuer', 'BP04-ResourceLifecycle')):
            with self.subTest(field=field):
                event = self.event(owner)
                event['authorization']['payload'][field] = value
                self.rejected(owner, reseal(event, 'authorization'))

    def test_allocation_authorization_key_basis_command_are_exact(self):
        owner = self.owner()
        key = owner.key(); key['workspace'] = 'other-workspace'
        basis = owner.allocation_basis(); basis['pending'] = c.digest('other-pending')
        variants = (('key', key), ('source_basis', basis), ('command', c.digest('other-command')))
        for field, value in variants:
            with self.subTest(field=field):
                event = self.event(owner)
                event['authorization']['payload'][field] = value
                self.rejected(owner, reseal(event, 'authorization'))

    def test_holder_authorization_has_independent_current_permission_and_authentication(self):
        owner = self.owner()
        for field, value in (('current', False), ('allowed', False),
                             ('authenticated', False), ('issuer', 'BP04-ResourceLifecycle')):
            with self.subTest(field=field):
                event = self.event(owner)
                event['holder_authorization']['payload'][field] = value
                self.rejected(owner, reseal(event, 'holder_authorization'))
        foreign_key = owner.key(); foreign_key['workspace'] = 'other-workspace'
        foreign_basis = owner.allocation_basis(); foreign_basis['pending'] = c.digest('other-pending')
        for field, value in (('key', foreign_key), ('source_basis', foreign_basis),
                             ('command', c.digest('other-command'))):
            with self.subTest(binding=field):
                event = self.event(owner)
                event['holder_authorization']['payload'][field] = value
                self.rejected(owner, reseal(event, 'holder_authorization'))

    def test_holder_bounds_credential_and_required_policy_cannot_drift(self):
        owner = self.owner()
        event = self.event(owner)
        edits = (
            lambda h: h['bounds'].update(ownership='2'),
            lambda h: h['bounds'].update(merge_digest=c.digest('other-merge')),
            lambda h: h['bounds'].update(holder_policy=self.case['context_fixtures'].ext('holder-authentication-policy', 'foreign')),
            lambda h: h.update(credential=self.case['context_fixtures'].ext('worker', 'not-credential')),
            lambda h: h.update(credential=dict(h['credential'], revision='0')),
        )
        for edit in edits:
            with self.subTest(edit=edit):
                changed = copy.deepcopy(event)
                edit(changed['holder_authorization']['payload'])
                self.rejected(owner, reseal(changed, 'holder_authorization'))
        self.rejected(owner, self.event(owner, request_edit=lambda q: q.update(
            holder_policy=self.case['context_fixtures'].ext('worker', 'wrong-policy-kind'))))
        for name in ('holder', 'holder_policy'):
            with self.subTest(positive_revision=name):
                pending_owner = p.Model(copy.deepcopy(self.case['sources']), p.contract_inputs())
                original = v.launcher.pending_fixtures().pending_event(
                    pending_owner, self.case, request_edit=lambda q: q.update({
                        name: dict(q[name], revision='0')}))
                issued = pending_owner.propose(copy.deepcopy(original))
                self.assertEqual(issued['current'], pending_owner.current())
                source_case = dict(self.case, pending_event=original, pending_result=issued)
                allocation_owner = v.Model(copy.deepcopy(self.case['sources']), [original],
                                           v.contract_inputs())
                self.rejected(allocation_owner,
                              allocation_event(allocation_owner, source_case, issued))

    def test_prior_claim_plan_or_pending_authorization_cannot_substitute(self):
        owner = self.owner()
        old = (self.case['sources']['workspace']['history'][0]['authorization'],
               self.case['sources']['workspace']['history'][1]['authorization'],
               self.case['pending_event']['authorization'])
        for row in old:
            with self.subTest(kind=row['ref']['kind']):
                event = self.event(owner)
                event['authorization'] = copy.deepcopy(row)
                self.rejected(owner, event)
                event = self.event(owner)
                event['holder_authorization'] = copy.deepcopy(row)
                self.rejected(owner, event)

    def test_competing_allocation_under_same_inherited_key_cannot_open_second_slot(self):
        owner = self.owner()
        first = owner.allocate(self.event(owner))
        for identity, holder in (('ct119-second', self.case['pending_event']['request']['holder']),
                                 ('ct119-second', self.case['context_fixtures'].ext('worker', 'other'))):
            with self.subTest(identity=identity, holder=holder):
                self.rejected(owner, self.event(owner, identity=identity,
                    request_edit=lambda q: q.update(holder=holder)))
        self.assertEqual(owner.lifecycle_current(), first['current'])
        self.assertEqual(owner.lease(), first['lease'])
        self.assertEqual(len(owner.history()), 3)

    def test_idempotency_is_shared_with_claim_plan_and_changed_allocation(self):
        owner = self.owner()
        claim_identity = self.case['sources']['workspace']['history'][0]['request']['idempotency']
        plan_identity = self.case['sources']['workspace']['history'][1]['request']['idempotency']
        for identity in (claim_identity, plan_identity):
            with self.subTest(identity=identity):
                self.rejected(owner, self.event(owner, identity=identity))
        event = self.event(owner)
        owner.allocate(copy.deepcopy(event))
        changed = self.event(owner, request_edit=lambda q: q.update(
            resource=self.case['context_fixtures'].ext('sandbox', 'different')))
        self.rejected(owner, changed)

    def test_allocation_retry_and_earlier_claim_plan_replay_do_not_refresh_current(self):
        owner = self.owner()
        event = self.event(owner)
        result = owner.allocate(copy.deepcopy(event))
        before = owner.snapshot()
        replay = owner.allocate(copy.deepcopy(event))
        self.assertTrue(replay['historical'])
        self.assertEqual({k: value for k, value in replay.items() if k != 'historical'},
                         {k: value for k, value in result.items() if k != 'historical'})
        for old, call in ((owner.history()[0], owner.claim),
                          (owner.history()[1], owner.plan)):
            self.assertTrue(call(copy.deepcopy(old))['historical'])
        self.assertEqual(owner.snapshot(), before)
        self.assertEqual(owner.current(), self.case['scope_basis']['scope']['ref'])

    def test_complete_three_event_restore_list_and_tuple_is_same_owner(self):
        owner = self.owner()
        event = self.event(owner)
        result = owner.allocate(copy.deepcopy(event))
        for history in (owner.history(), tuple(owner.history())):
            with self.subTest(container=type(history).__name__):
                restored = v.Model(copy.deepcopy(self.case['sources']),
                                   [copy.deepcopy(self.case['pending_event'])],
                                   v.contract_inputs(), history)
                self.assertEqual(restored.snapshot(), owner.snapshot())
                self.assertEqual(restored.current(), owner.current())
                self.assertEqual(restored.lease(), result['lease'])
                self.assertEqual(restored.holder_binding(), result['holder_binding'])
                self.assertTrue(restored.allocate(copy.deepcopy(event))['historical'])

    def test_missing_reordered_duplicate_or_receipt_seeded_history_rejects(self):
        owner = self.owner()
        event = self.event(owner)
        result = owner.allocate(copy.deepcopy(event))
        history = owner.history()
        variants = ([], [event], history[:1], list(reversed(history)), history[:2]+history[1:2],
                    history[:2]+[result], history+[event])
        for variant in variants:
            with self.subTest(size=len(variant), last=variant[-1]['request']['operation'] if variant and 'request' in variant[-1] else 'receipt'):
                self.source_rejected(history=variant)
        changed = copy.deepcopy(history)
        changed[2]['authorization']['payload']['current'] = False
        self.source_rejected(history=changed)

    def test_both_fault_windows_and_after_commit_exact_retry(self):
        for fault, committed in (('before-commit', False), ('after-commit', True)):
            with self.subTest(fault=fault):
                owner = self.owner()
                event = self.event(owner)
                before = owner.snapshot()
                with self.assertRaises(s.SimulatedCrash) as caught:
                    owner.allocate(copy.deepcopy(event), fault=fault)
                self.assertIs(caught.exception.committed, committed)
                if committed:
                    committed_state = owner.snapshot()
                    self.assertEqual(len(owner.history()), 3)
                    self.assertTrue(owner.allocate(copy.deepcopy(event))['historical'])
                    self.assertEqual(owner.snapshot(), committed_state)
                else:
                    self.assertEqual(owner.snapshot(), before)
                    self.assertFalse(owner.allocate(copy.deepcopy(event))['historical'])

    def test_caller_owned_sources_pending_history_inputs_and_event_are_detached(self):
        sources = copy.deepcopy(self.case['sources'])
        pending = [copy.deepcopy(self.case['pending_event'])]
        inputs = copy.deepcopy(v.contract_inputs())
        owner = v.Model(sources, pending, inputs)
        event = self.event(owner)
        owner.allocate(event)
        baseline = owner.snapshot()
        sources.clear(); pending.clear(); inputs.clear(); event.clear()
        self.assertEqual(owner.snapshot(), baseline)
        self.assertEqual(len(owner.history()), 3)

    def test_public_views_receipt_and_unowned_ref_are_detached(self):
        owner = self.owner()
        result = owner.allocate(self.event(owner))
        before = owner.snapshot()
        result['lease']['payload']['state'] = 'negative'
        result['holder_binding']['payload']['bounds']['purpose'] = 'changed-result'
        result['record']['payload']['orphan_obligation'] = False
        result['grants']['lease_allocated'] = False
        owner.lease()['payload']['state'] = 'changed-view'
        owner.holder_binding()['payload']['credential']['id'] = 'changed-view'
        owner.resolve(owner.lifecycle_current())['state'] = 'changed-resolve'
        owner.history()[2]['request']['idempotency'] = 'changed-history'
        owner.snapshot()['_lifecycle']['payload']['state'] = 'changed-snapshot'
        self.assertEqual(owner.snapshot(), before)
        with self.assertRaises(v.ERRORS):
            owner.resolve(self.case['pending_result']['current'])

    def test_typed_alias_hidden_cache_and_inherited_history_drift_reject(self):
        edits = (
            lambda m: m._lifecycle['payload'].update(generation=True),
            lambda m: m._lease['payload'].update(generation=1),
            lambda m: m._holder_binding['payload'].update(lease_generation=1),
            lambda m: m._history[2]['authorization']['payload'].update(allowed=1),
            lambda m: m._pending_history[0]['authorization']['payload'].update(allowed=1),
            lambda m: setattr(m, '_pending_history', tuple(m._pending_history)),
            lambda m: m._claims['ct119-allocation']['result']['grants'].update(holder_bound=1),
            lambda m: m._sealed['_lease']['payload'].update(state='changed'),
        )
        for edit in edits:
            with self.subTest(edit=edit):
                owner = self.owner()
                owner.allocate(self.event(owner))
                edit(owner)
                with self.assertRaises(v.ERRORS):
                    owner.lease()

    def test_all_eight_raw_segments_and_third_event_primitive_limits(self):
        sources = self.case['sources']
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
                raw = copy.deepcopy(sources)
                select(raw)['extra'] = 'x' * 65537
                self.source_rejected(sources=raw)
        pending = copy.deepcopy(self.case['pending_event'])
        pending['extra'] = 'x' * 65537
        self.source_rejected(pending_history=[pending])
        owner = self.owner()
        before = owner.snapshot()
        event = self.event(owner)
        event['request']['idempotency'] = 'x' * 65537
        with self.assertRaises(v.ERRORS):
            owner.allocate(event)
        for change in (lambda q: q.update(extra='unrecognized'),
                       lambda q: q.pop('holder_policy')):
            with self.subTest(request_shape=change):
                malformed = self.event(owner)
                change(malformed['request'])
                self.rejected(owner, malformed)
        cyclic = self.event(owner)
        cyclic['request']['extra'] = []
        cyclic['request']['extra'].append(cyclic['request']['extra'])
        with self.assertRaises(v.ERRORS):
            owner.allocate(cyclic)
        self.assertEqual(owner.snapshot(), before)


if __name__ == '__main__':
    unittest.main()
