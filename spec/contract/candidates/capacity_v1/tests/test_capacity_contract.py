"""Finite CT35 capacity owner and directed CT34/CT11 consumption tests."""
import copy
import json
import sys
import unittest

import validate_capacity as v

c = v.c
sys.modules['validate_provider_convergence'] = v.p
ct34 = v.launcher.load_checked(
    '_ct35_convergence_fixtures', v.ROOT.parent / 'provider_convergence_v1/tests/test_provider_convergence_contract.py',
    '650d9469a246d4840f7ba7798a8885b9ed2b51d3520f193344f0eef8a01cf726')


def ext(kind, name):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


class Builder:
    def __init__(self, *, slots=1, buckets=2, limit=None, amounts=None, cross_tenant=False,
                 queue_limit=8, same_execution=False):
        self.delivery = ct34.Builder()
        self.seq = 0
        self.guard_revisions = {}
        policy_body = dict(issuer=v.OWNER, mode='fifo-per-tenant', priority=ext('priority-class', 'ordinary'),
            fairness=ext('fairness-class', 'tenant-fifo'), unit='byte', max_duration=100, queue_limit=queue_limit)
        policy = c.record('capacity-policy', 'policy-one', policy_body)
        self.bucket_rows = []
        self.requests = []
        for slot in range(slots):
            scope = copy.deepcopy(self.delivery.dc['scope'])
            dispatch = copy.deepcopy(self.delivery.dc)
            if cross_tenant and slot == slots - 1:
                scope = ct34.atest.boundary('two')
                dispatch['scope'] = scope
                dispatch['actor'] = ct34.atest.actor('two')
            bucket_refs = []
            for index in range(buckets):
                name = ('two' if cross_tenant and slot == slots - 1 else 'one') + '-' + str(index)
                ref = ext('capacity-bucket', name)
                if ref not in [b['ref'] for b in self.bucket_rows]:
                    self.bucket_rows.append(dict(ref=ref, scope=scope,
                        resource_class=ext('resource-class', 'buffer'), region=ext('region', 'one'),
                        failure_domain=ext('failure-domain', 'one'), policy=policy['ref'],
                        limit=len(self.delivery.raw) if limit is None else
                              (limit[index] if type(limit) is list else limit)))
                bucket_refs.append(ref)
            bucket_refs.sort(key=v.common.canonical_json)
            quantity = len(self.delivery.raw) if amounts is None else amounts[slot]
            self.requests.append(dict(dispatch=dispatch,
                execution=self.delivery.cfg['resource'] if slot == 0 or same_execution else ext('worker', 'worker-' + str(slot)),
                resource_class=ext('resource-class', 'buffer'), region=ext('region', 'one'),
                failure_domain=ext('failure-domain', 'one'), priority=policy_body['priority'],
                fairness=policy_body['fairness'],
                quantities=[dict(bucket=ref, policy=policy['ref'], amount=quantity) for ref in bucket_refs],
                duration=10, budget=ext('budget-non-substitution', 'budget-' + str(slot)),
                delivery_digest=self.delivery.m.config_digest if slot == 0 else None))
        self.bucket_rows.sort(key=lambda b: v.common.canonical_json(b['ref']))
        self.cfg = dict(policy=policy, buckets=self.bucket_rows, requests=self.requests)
        self.m = v.Model(self.cfg)

    def envelope(self, slot, action, data=None, *, expected='current', idempotency=None,
                 auth='authorized', pressure='clear'):
        self.seq += 1
        q = dict(action=action, slot=slot, expected=self.m._head if expected == 'current' else expected,
                 idempotency=idempotency or 'ct35-command-' + str(self.seq), data=copy.deepcopy(data or {}))
        digest = v.command_digest(self.m.config_digest, q)
        guards = []
        for role, issuer in v.ROLES.items():
            key = (slot, role)
            self.guard_revisions[key] = self.guard_revisions.get(key, 0) + 1
            body = dict(issuer=issuer, role=role, config=self.m.config_digest, slot=slot, command=digest,
                        outcome=auth if role == 'authorization' else None,
                        pressure=pressure if role == 'policy' else None)
            guards.append(c.record('capacity-guard', v.guard_id(self.m.config_digest, slot, role), body,
                                   str(self.guard_revisions[key])))
        return dict(request=q, guards=guards, payload_digest=v.payload_digest(self.m.config_digest, q, guards))

    def apply(self, slot, action, data=None, **kw):
        return self.m.apply(self.envelope(slot, action, data, **kw))

    def submit_admit(self, slot, **kw):
        self.apply(slot, 'submit')
        return self.apply(slot, 'admit', **kw)['output']

    def admit_attach(self, slot=0):
        admission = self.submit_admit(slot)
        reservation = self.m.status(slot)['reservation']
        if reservation is not None:
            reservation = self.apply(slot, 'attach', dict(expected=reservation,
                                                         execution=self.requests[slot]['execution']))['output']
        return admission, reservation

    def use(self, slot=0, state='quiescent', *, reservation=None, **changes):
        ref = reservation or self.m._heads[slot]
        body = dict(issuer='protected-capacity-runtime', config=self.m.config_digest,
            request=self.m._requests[slot], reservation=ref, execution=self.requests[slot]['execution'],
            source='capacity-runtime', sequence=str(self.seq + 1), state=state,
            quantities=[dict(bucket=q['bucket'], policy=q['policy'],
                             amount=0 if state=='quiescent' else q['amount'])
                        for q in self.requests[slot]['quantities']],
            raw_digest=c.digest(['use', slot, state, self.seq]))
        body.update(changes)
        return c.record('capacity-use', 'use-' + str(self.seq + 1), body)

    def clearance(self, slot=0, **changes):
        body = dict(issuer='BP04-ResourceLifecycle', config=self.m.config_digest,
            request=self.m._requests[slot], reservation=self.m._heads[slot],
            execution=self.requests[slot]['execution'], observations=self.m._observations[slot][:],
            outcome='quiescent')
        body.update(changes)
        return c.record('capacity-clearance', 'clearance-' + str(self.seq + 1), body)

    def delivery_envelope(self, action='start_delivery'):
        if action == 'start_delivery':
            data = dict(eligibility=self.delivery.eligibility)
        else:
            data = dict(attempt=self.delivery.m._delivery,
                        previous=self.delivery.m._receipts[-1] if self.delivery.m._receipts else None,
                        cursor=len(self.delivery.m._receipts))
        e = self.delivery.envelope(action, data, capacity=min(q['amount'] for q in self.requests[0]['quantities']))
        return e

    def prerequisite(self):
        b = self.delivery
        return b.ab.envelope('delivery.check', subject=b.artifact, eligibility=b.eligibility,
            recipient=b.cfg['recipient'], destination=b.cfg['destination'], purpose=b.cfg['purpose'])


class CapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def reject(self, builder, envelope, code=None, method=None):
        before = copy.deepcopy(builder.m._view())
        with self.assertRaises((v.Rejection, v.p.Rejection, v.p.a.Rejection)) as cm:
            (method or builder.m.apply)(envelope)
        if code is not None: self.assertEqual(str(cm.exception), code)
        self.assertEqual(before, builder.m._view())

    def test_atomic_two_bucket_admission_and_no_grants(self):
        b = Builder()
        admission = b.submit_admit(0)
        self.assertEqual(b.m.resolve(admission, 'capacity-admission')['outcome'], 'allowed')
        self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']], [len(b.delivery.raw)] * 2)
        reservation = b.m.status(0)['reservation']
        self.assertEqual(b.m.resolve(reservation, 'capacity-reservation')['state'], 'reserved')
        result=b.apply(0, 'reconcile', dict(expected=reservation, observations=[], reason='diagnostic'))
        self.assertTrue(all(result[key] is False for key in v.NO_GRANTS))

    def test_deny_one_bucket_never_partially_reserves(self):
        b = Builder(buckets=2, limit=[20, 8], amounts=[9])
        before = copy.deepcopy(b.m._used)
        admission = b.submit_admit(0)
        body=b.m.resolve(admission, 'capacity-admission')
        self.assertEqual(body['outcome'], 'denied')
        self.assertEqual(body['before'],body['after'])
        self.assertEqual([w['revision'] for w in body['after']],[0,0])
        self.assertEqual(b.m._used, before)
        self.assertIsNone(b.m.status(0)['reservation'])

    def test_last_units_race_only_one_reservation_wins(self):
        b = Builder(slots=2)
        b.apply(0,'submit');b.apply(1,'submit')
        first_request=b.envelope(0,'admit')
        competing=b.envelope(1,'admit',expected=first_request['request']['expected'])
        first=b.m.apply(first_request)['output']
        self.reject(b,competing,'semantic:expected-current')
        second=b.apply(1,'admit')['output']
        self.assertEqual(b.m.resolve(first, 'capacity-admission')['outcome'], 'allowed')
        self.assertEqual(b.m.resolve(second, 'capacity-admission')['outcome'], 'denied')
        self.assertEqual(b.m.resolve(second, 'capacity-admission')['reason'], 'capacity-exhausted')
        self.assertEqual([w['used'] for w in b.m.status(1)['watermarks']], [len(b.delivery.raw)] * 2)
        self.assertIsNone(b.m.status(1)['reservation'])

    def test_fifo_per_tenant_prevents_overtake(self):
        b = Builder(slots=2, limit=2 * len(ct34.Builder().raw))
        b.apply(0, 'submit'); b.apply(1, 'submit')
        later = b.apply(1, 'admit')['output']
        self.assertEqual(b.m.resolve(later, 'capacity-admission')['reason'], 'fairness-order')
        self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']], [0, 0])
        earlier = b.apply(0, 'admit')['output']
        self.assertEqual(b.m.resolve(earlier, 'capacity-admission')['outcome'], 'allowed')

    def test_tenants_are_isolated_and_never_borrow(self):
        b = Builder(slots=3, cross_tenant=True)
        b.submit_admit(0)
        exhausted = b.submit_admit(1)
        other = b.submit_admit(2)
        self.assertEqual(b.m.resolve(exhausted, 'capacity-admission')['reason'], 'capacity-exhausted')
        self.assertEqual(b.m.resolve(other, 'capacity-admission')['outcome'], 'allowed')
        self.assertEqual(len(b.cfg['buckets']), 4)

    def test_denied_unknown_policy_and_authorization_are_distinct(self):
        for auth, pressure, expected in [('denied','clear','denied'),('unresolved','clear','unresolved'),
                                         ('authorized','backpressure','denied'),('authorized','shed','denied'),
                                         ('authorized','unresolved','unresolved')]:
            with self.subTest(auth=auth, pressure=pressure):
                b = Builder(); b.apply(0, 'submit')
                decision = b.apply(0, 'admit', auth=auth, pressure=pressure)['output']
                self.assertEqual(b.m.resolve(decision, 'capacity-admission')['outcome'], expected)
                self.assertIsNone(b.m.status(0)['reservation'])
                self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']], [0, 0])

    def test_queue_bound_and_duplicate_submit_are_atomic(self):
        b = Builder(slots=2, queue_limit=1)
        b.apply(0, 'submit')
        self.reject(b, b.envelope(1, 'submit'), 'semantic:queue-limit')
        self.reject(b, b.envelope(0, 'submit'), 'semantic:request-exists')

    def test_attach_exact_execution_and_unique_owner(self):
        b = Builder(slots=2, limit=2 * len(ct34.Builder().raw), same_execution=True)
        b.submit_admit(0); b.submit_admit(1)
        first = b.m._heads[0]; second = b.m._heads[1]
        attach=b.envelope(0,'attach',dict(expected=first,execution=b.requests[0]['execution']))
        attached = b.m.apply(attach)['output']
        before=b.m.snapshot()
        self.assertEqual(b.m.apply(attach)['output'],attached)
        self.assertEqual(before,b.m.snapshot())
        self.assertEqual(b.m.resolve(attached, 'capacity-reservation')['state'], 'attached')
        self.reject(b, b.envelope(1, 'attach', dict(expected=second,
            execution=b.requests[1]['execution'])), 'semantic:execution-attached')
        self.assertEqual(b.m._heads[1], second)

    def test_reserved_renew_can_attach_and_stale_predecessor_cannot(self):
        b = Builder(); b.submit_admit(0); first = b.m._heads[0]
        renewed = b.apply(0, 'renew', dict(expected=first, duration=20))['output']
        self.assertEqual(b.m.resolve(renewed, 'capacity-reservation')['duration'], 20)
        self.reject(b, b.envelope(0, 'attach', dict(expected=first,
            execution=b.requests[0]['execution'])), 'semantic:reservation-current')
        attached = b.apply(0, 'attach', dict(expected=renewed,
            execution=b.requests[0]['execution']))['output']
        self.assertEqual(b.m.resolve(attached, 'capacity-reservation')['state'], 'attached')

    def test_expire_and_revoke_keep_units_until_explicit_release(self):
        for action in ('expire','revoke'):
            with self.subTest(action=action):
                b = Builder(); _, attached = b.admit_attach()
                ended = b.apply(0, action, dict(expected=attached, reason='current owner decision'))['output']
                self.assertEqual(b.m.resolve(ended, 'capacity-reservation')['state'],
                                 'expired' if action=='expire' else 'revoked')
                self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']], [len(b.delivery.raw)] * 2)
                with self.assertRaises(v.Rejection): b.m.consume(0, ended, b.requests[0]['execution'])
                self.reject(b, b.envelope(0, 'release', dict(expected=ended, clearance=None)),
                            'semantic:clearance-missing')
                b.apply(0, 'observe', dict(row=b.use(reservation=attached)))
                clearance = b.clearance()
                released = b.apply(0, 'release', dict(expected=ended, clearance=clearance))['output']
                self.assertEqual(b.m.resolve(released, 'capacity-reservation')['state'], 'released')
                self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']], [0, 0])

    def test_expire_renew_races_preserve_use_and_current_head(self):
        for first_action in ('expire','renew'):
            with self.subTest(first_action=first_action):
                b=Builder();_,attached=b.admit_attach()
                observed=b.apply(0,'observe',dict(row=b.use(state='in_use')))['output']
                winner=(b.envelope(0,'expire',dict(expected=attached,reason='deadline'))
                        if first_action=='expire' else
                        b.envelope(0,'renew',dict(expected=attached,duration=20)))
                loser=(b.envelope(0,'renew',dict(expected=attached,duration=20))
                       if first_action=='expire' else
                       b.envelope(0,'expire',dict(expected=attached,reason='deadline')))
                successor=b.m.apply(winner)['output']
                self.reject(b,loser,'semantic:expected-current')
                self.assertEqual(b.m._heads[0],successor)
                self.assertEqual(b.m.status(0)['observations'],[observed])
                self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']],[len(b.delivery.raw)]*2)
                if first_action=='expire':
                    with self.assertRaises(v.Rejection):b.m.consume(0,successor,b.requests[0]['execution'])

    def test_released_capacity_cannot_be_reused_by_cached_ref(self):
        b = Builder(); _, attached = b.admit_attach()
        b.apply(0, 'observe', dict(row=b.use(reservation=attached)))
        release = b.apply(0, 'release', dict(expected=attached, clearance=b.clearance()))['output']
        with self.assertRaises(v.Rejection): b.m.consume(0, attached, b.requests[0]['execution'])
        self.assertEqual(b.m.resolve(release, 'capacity-reservation')['state'], 'released')
        self.reject(b, b.envelope(0, 'attach', dict(expected=release,
            execution=b.requests[0]['execution'])), 'semantic:attach-binding')

    def test_use_observations_and_clearance_must_match_current_cut(self):
        b = Builder(); _, attached = b.admit_attach()
        first = b.apply(0, 'observe', dict(row=b.use(state='in_use')))['output']
        self.reject(b, b.envelope(0, 'release', dict(expected=attached, clearance=b.clearance())),
                    'semantic:clearance-unsupported')
        second = b.apply(0, 'observe', dict(row=b.use(state='quiescent')))['output']
        self.assertEqual(b.m.status(0)['observations'], [first, second])
        stale = b.clearance(observations=[first])
        self.reject(b, b.envelope(0, 'release', dict(expected=attached, clearance=stale)),
                    'semantic:clearance-cut')
        released = b.apply(0, 'release', dict(expected=attached, clearance=b.clearance()))['output']
        self.assertEqual(b.m.resolve(released, 'capacity-reservation')['observations'], [first,second])

    def test_late_use_blocks_new_admission_until_release_successor(self):
        b = Builder(slots=2, limit=2 * len(ct34.Builder().raw))
        _, attached = b.admit_attach(0)
        b.apply(0, 'observe', dict(row=b.use(state='quiescent')))
        released = b.apply(0, 'release', dict(expected=attached, clearance=b.clearance()))['output']
        used = b.m._used[:]
        b.apply(0, 'observe', dict(row=b.use(state='in_use', reservation=attached)))
        self.assertTrue(b.m.status(0)['blocked'])
        b.apply(1, 'submit')
        pending = b.apply(1, 'admit')['output']
        self.assertEqual(b.m.resolve(pending, 'capacity-admission')['outcome'], 'unresolved')
        self.reject(b, b.envelope(0, 'release', dict(expected=released,
            clearance=b.clearance(observations=b.m._observations[0][:-1]))), 'semantic:clearance-cut')
        successor = b.apply(0, 'release', dict(expected=released, clearance=b.clearance()))['output']
        self.assertNotEqual(released, successor)
        self.assertEqual(b.m._used, used)
        self.assertFalse(b.m.status(0)['blocked'])

    def test_reconciliation_is_diagnostic_only(self):
        b = Builder(); b.submit_admit(0)
        before = b.m._used[:], b.m._heads.copy(), b.m._bucket_revisions[:]
        output = b.apply(0, 'reconcile', dict(expected=b.m._heads[0], observations=[],
                                              reason='reported leak'))['output']
        self.assertEqual(output['kind'], 'capacity-reconciliation')
        self.assertEqual((b.m._used, b.m._heads, b.m._bucket_revisions), before)

    def test_exact_replay_conflicting_idempotency_and_cas(self):
        b = Builder(); e = b.envelope(0, 'submit')
        first = b.m.apply(e); before = b.m.snapshot()
        self.assertEqual(b.m.apply(e), first)
        self.assertEqual(b.m.snapshot(), before)
        self.reject(b, b.envelope(0, 'admit', idempotency=e['request']['idempotency']),
                    'semantic:idempotency-conflict')
        self.reject(b, b.envelope(0, 'admit', expected=None), 'semantic:expected-current')

    def test_before_after_commit_and_history_recovery(self):
        b = Builder();b.apply(0,'submit');e=b.envelope(0,'admit');before=copy.deepcopy(b.m._view())
        watermarks=b.m.status(0)['watermarks']
        with self.assertRaises(v.SimulatedCrash) as cm: b.m.apply(e, fail_at='before_commit')
        self.assertFalse(cm.exception.committed); self.assertEqual(b.m._view(), before)
        self.assertEqual(b.m.status(0)['watermarks'],watermarks)
        with self.assertRaises(v.SimulatedCrash) as cm: b.m.apply(e, fail_at='after_commit')
        self.assertTrue(cm.exception.committed)
        self.assertEqual(b.m.apply(e)['output'],b.m._admissions[0])
        self.assertEqual([w['used'] for w in b.m.status(0)['watermarks']],[len(b.delivery.raw)]*2)
        self.assertEqual([w['revision'] for w in b.m.status(0)['watermarks']],[1,1])
        self.assertEqual(v.Model(b.cfg,b.m.history()).snapshot(),b.m.snapshot())
        with self.assertRaises(v.Rejection): v.Model(b.cfg,b.m.history()*2)

    def test_typed_cache_corruption_and_omitted_history_fail_closed(self):
        b = Builder(); b.submit_admit(0); history=b.m.history()
        b.m._used[0] = 'corrupted'
        with self.assertRaises(v.Rejection): b.m.status(0)
        with self.assertRaises(v.Rejection): b.m.apply(b.envelope(0, 'reconcile',
            dict(expected=b.m._heads[0], observations=[], reason='not a repair')))
        with self.assertRaises(v.Rejection): v.Model(b.cfg,history[1:])

    def test_actual_ct34_ct11_start_and_resume_consume_current_capacity(self):
        b = Builder(); _, reservation = b.admit_attach()
        e = b.delivery_envelope()
        expected_guard = b.m.delivery_guard(b.delivery.m,e,0,reservation,e['guards'][3]['ref']['revision'])
        self.assertEqual(e['guards'][3], expected_guard)
        result = b.m.deliver(b.delivery.m,e,0,reservation,b.delivery.am,b.prerequisite())
        self.assertEqual(result['consumer_result']['output'],b.delivery.m._delivery)
        self.assertTrue(all(result[key] is False for key in v.NO_GRANTS))
        b.delivery.apply('observe_delivery',dict(row=b.delivery.delivery(state='partial')))
        b.delivery.apply('delivery_control',dict(row=b.delivery.control('disconnect')))
        resume = b.delivery_envelope('resume_delivery')
        directed = b.m.deliver(b.delivery.m,resume,0,reservation)
        self.assertEqual(directed['consumer_result']['current'],b.delivery.m._head)
        self.assertFalse(b.delivery.m.delivery_status()['paused'])

    def test_expired_or_released_capacity_blocks_ct34_start(self):
        for terminal in ('expire','revoke','release'):
            with self.subTest(terminal=terminal):
                b=Builder();_, attached=b.admit_attach()
                if terminal=='release':
                    b.apply(0,'observe',dict(row=b.use()))
                    successor=b.apply(0,'release',dict(expected=attached,clearance=b.clearance()))['output']
                else:
                    successor=b.apply(0,terminal,dict(expected=attached,reason='capacity ended'))['output']
                e=b.delivery_envelope();before=copy.deepcopy(b.delivery.m._view())
                with self.assertRaises(v.Rejection):
                    b.m.deliver(b.delivery.m,e,0,successor,b.delivery.am,b.prerequisite())
                self.assertEqual(before,b.delivery.m._view())

    def test_ct34_capacity_guard_cannot_be_forged_or_omitted(self):
        b=Builder();_, attached=b.admit_attach()
        e=b.delivery.envelope('start_delivery',dict(eligibility=b.delivery.eligibility),
                              capacity=len(b.delivery.raw)+1)
        before=copy.deepcopy(b.delivery.m._view())
        with self.assertRaisesRegex(v.Rejection,'semantic:capacity-projection'):
            b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite())
        self.assertEqual(before,b.delivery.m._view())
        e=b.delivery_envelope();e['guards'].pop(3)
        with self.assertRaises(v.Rejection): b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite())
        self.assertEqual(before,b.delivery.m._view())

    def test_ct34_consumer_response_loss_replays_once(self):
        b=Builder();_,attached=b.admit_attach();e=b.delivery_envelope()
        with self.assertRaises(v.p.SimulatedCrash) as cm:
            b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite(),fail_at='after_commit')
        self.assertTrue(cm.exception.committed)
        before=b.delivery.m.snapshot(); count=len(b.delivery.m.history())
        result=b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite())
        self.assertEqual(result['consumer_result']['output'],b.delivery.m._delivery)
        self.assertEqual(before,b.delivery.m.snapshot())
        self.assertEqual(count,len(b.delivery.m.history()))

    def test_ct34_precommit_failure_leaves_both_owners_unchanged(self):
        b=Builder();_,attached=b.admit_attach();e=b.delivery_envelope()
        ct35_before=copy.deepcopy(b.m._view()); ct34_before=copy.deepcopy(b.delivery.m._view())
        with self.assertRaises(v.p.SimulatedCrash) as cm:
            b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite(),fail_at='before_commit')
        self.assertFalse(cm.exception.committed)
        self.assertEqual(ct34_before,b.delivery.m._view())
        self.assertEqual(ct35_before,b.m._view())
        self.assertIsNotNone(b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite())['consumer_result']['output'])

    def test_current_negative_guards_block_consume_and_delivery_after_replay(self):
        for auth,pressure in (('denied','clear'),('authorized','backpressure')):
            with self.subTest(auth=auth,pressure=pressure):
                b=Builder();b.submit_admit(0)
                reserved=b.m._heads[0]
                attach=b.envelope(0,'attach',dict(expected=reserved,execution=b.requests[0]['execution']))
                attached=b.m.apply(attach)['output']
                b.apply(0,'observe',dict(row=b.use(state='in_use')),auth=auth,pressure=pressure)
                with self.assertRaisesRegex(v.Rejection,'semantic:capacity-unavailable'):
                    b.m.consume(0,attached,b.requests[0]['execution'])
                e=b.delivery_envelope();before=copy.deepcopy(b.delivery.m._view())
                with self.assertRaises(v.Rejection):
                    b.m.deliver(b.delivery.m,e,0,attached,b.delivery.am,b.prerequisite())
                self.assertEqual(before,b.delivery.m._view())
                self.assertEqual(b.m.apply(attach)['output'],attached)
                with self.assertRaises(v.Rejection):
                    b.m.consume(0,attached,b.requests[0]['execution'])

    def test_foreign_delivery_config_cannot_consume_reservation(self):
        b=Builder();_,attached=b.admit_attach();foreign=ct34.Builder()
        foreign.cfg['recipient']=ext('recipient','another')
        foreign.m=v.p.Model(foreign.cfg)
        e=foreign.envelope('start_delivery',dict(eligibility=foreign.eligibility))
        before=copy.deepcopy(foreign.m._view())
        with self.assertRaises(v.Rejection):
            b.m.deliver(foreign.m,e,0,attached,foreign.am,None)
        self.assertEqual(before,foreign.m._view())

    def test_budget_reference_does_not_authorize_capacity(self):
        b=Builder();b.apply(0,'submit')
        admission=b.apply(0,'admit',auth='denied')['output']
        self.assertEqual(b.m.resolve(admission,'capacity-admission')['reason'],'authorization')
        self.assertIsNotNone(b.cfg['requests'][0]['budget'])
        self.assertFalse(b.m.status(0)['budget'])

    def test_duration_and_policy_limits_reject_without_successor(self):
        b=Builder();b.submit_admit(0);current=b.m._heads[0]
        self.reject(b,b.envelope(0,'renew',dict(expected=current,duration=101)),'semantic:renew-policy')
        self.assertEqual(b.m._heads[0],current)
        wrong=copy.deepcopy(b.cfg);wrong['requests'][0]['duration']=101
        with self.assertRaises(v.Rejection):v.Model(wrong)

    def test_wrong_tenant_bucket_and_rebound_reference_rejected_at_bootstrap(self):
        b=Builder();wrong=copy.deepcopy(b.cfg)
        wrong['buckets'][0]['scope']=ct34.atest.boundary('two')
        with self.assertRaises(v.Rejection):v.Model(wrong)
        two=Builder(slots=2);wrong=copy.deepcopy(two.cfg)
        wrong['requests'][1]['budget']=copy.deepcopy(wrong['requests'][0]['budget'])
        wrong['requests'][1]['budget']['digest']=c.digest('same ref with different bytes')
        with self.assertRaises(v.Rejection):v.Model(wrong)

    def test_guard_issuer_binding_revision_and_payload_are_exact(self):
        b=Builder();e=b.envelope(0,'submit')
        wrong=copy.deepcopy(e);original=wrong['guards'][0]
        body=copy.deepcopy(original['payload']);body['issuer']='other-owner'
        wrong['guards'][0]=c.record('capacity-guard',original['ref']['id'],body,original['ref']['revision'])
        wrong['payload_digest']=v.payload_digest(b.m.config_digest,wrong['request'],wrong['guards'])
        self.reject(b,wrong,'semantic:guard-binding')
        wrong=copy.deepcopy(e);wrong['payload_digest']=c.digest('wrong')
        self.reject(b,wrong,'semantic:payload-digest')
        b.m.apply(e)
        stale=b.envelope(0,'admit')
        stale['guards'][0]['ref']['revision']='1'
        stale['guards'][0]['ref']['digest']=c.record('capacity-guard',stale['guards'][0]['ref']['id'],
                                                    stale['guards'][0]['payload'],'1')['ref']['digest']
        stale['payload_digest']=v.payload_digest(b.m.config_digest,stale['request'],stale['guards'])
        self.reject(b,stale)

    def test_wrong_use_source_and_clearance_rebind_rejected(self):
        b=Builder();_,attached=b.admit_attach()
        row=b.use(execution=ext('worker','wrong'))
        self.reject(b,b.envelope(0,'observe',dict(row=row)),'semantic:use-execution')
        row=b.use();b.apply(0,'observe',dict(row=row))
        altered=b.clearance(request=ext('capacity-request','other'))
        self.reject(b,b.envelope(0,'release',dict(expected=attached,clearance=altered)),'semantic:clearance-cut')

    def test_terminal_duplicate_release_and_conflicting_payload(self):
        b=Builder();_,attached=b.admit_attach();b.apply(0,'observe',dict(row=b.use()))
        e=b.envelope(0,'release',dict(expected=attached,clearance=b.clearance()))
        first=b.m.apply(e); before=b.m.snapshot()
        self.assertEqual(b.m.apply(e),first)
        self.assertEqual(b.m.snapshot(),before)
        changed=b.envelope(0,'release',dict(expected=first['output'],clearance=b.clearance()),
                           idempotency=e['request']['idempotency'])
        self.reject(b,changed,'semantic:idempotency-conflict')

    def test_same_evidence_payload_is_one_observation(self):
        b=Builder();_,attached=b.admit_attach()
        row=b.use();first=b.apply(0,'observe',dict(row=row))['output']
        same=c.record('capacity-use','different-wrapper',row['payload'])
        second=b.apply(0,'observe',dict(row=same))['output']
        self.assertEqual(first,second)
        self.assertEqual(b.m.status(0)['observations'],[first])

    def test_config_revisions_and_quantities_are_canonical(self):
        b=Builder();wrong=copy.deepcopy(b.cfg)
        wrong['requests'][0]['quantities'].reverse()
        with self.assertRaises(v.Rejection):v.Model(wrong)
        wrong=copy.deepcopy(b.cfg)
        wrong['buckets'][0]['policy']=ext('capacity-policy','other')
        with self.assertRaises(v.Rejection):v.Model(wrong)
        wrong=copy.deepcopy(b.cfg)
        newer=copy.deepcopy(wrong['buckets'][1]['ref'])
        newer.update(id=wrong['buckets'][0]['ref']['id'],revision='2',digest=c.digest('new bucket revision'))
        old=wrong['buckets'][1]['ref'];wrong['buckets'][1]['ref']=newer
        wrong['requests'][0]['quantities']=[dict(q,bucket=newer) if q['bucket']==old else q
                                           for q in wrong['requests'][0]['quantities']]
        with self.assertRaises(v.Rejection):v.Model(wrong)

    def test_cross_tenant_or_revised_execution_cannot_double_attach(self):
        for cross_tenant,revised in ((True,False),(False,True)):
            b=Builder(slots=2,cross_tenant=cross_tenant)
            wrong=copy.deepcopy(b.cfg)
            candidate=copy.deepcopy(wrong['requests'][0]['execution'])
            if revised: candidate.update(revision='2',digest=c.digest('new execution revision'))
            wrong['requests'][1]['execution']=candidate
            with self.subTest(cross_tenant=cross_tenant,revised=revised):
                with self.assertRaises(v.Rejection):v.Model(wrong)

    def test_queue_limit_is_per_tenant_not_shared(self):
        b=Builder(slots=3,cross_tenant=True,queue_limit=1)
        b.apply(0,'submit')
        self.reject(b,b.envelope(1,'submit'),'semantic:queue-limit')
        b.apply(2,'submit')
        other=b.apply(2,'admit')['output']
        self.assertEqual(b.m.resolve(other,'capacity-admission')['outcome'],'allowed')
        self.assertIn(0,b.m._queue)

    def test_old_release_successor_preserves_new_attachment_and_units(self):
        b=Builder(slots=2,same_execution=True)
        _,old=b.admit_attach(0)
        b.apply(0,'observe',dict(row=b.use(0,reservation=old)))
        released=b.apply(0,'release',dict(expected=old,clearance=b.clearance(0)))['output']
        _,current=b.admit_attach(1)
        used=b.m._used[:];watermarks=b.m.status(1)['watermarks']
        b.apply(0,'observe',dict(row=b.use(0,state='in_use',reservation=old)))
        with self.assertRaisesRegex(v.Rejection,'semantic:capacity-unavailable'):
            b.m.consume(1,current,b.requests[1]['execution'])
        b.apply(0,'release',dict(expected=released,clearance=b.clearance(0)))
        self.assertEqual(b.m._used,used)
        self.assertEqual(b.m.status(1)['watermarks'],watermarks)
        self.assertEqual(b.m._attached[c.key(b.requests[1]['execution'])],1)
        self.assertTrue(b.m.consume(1,current,b.requests[1]['execution'])['capacity_predicate_conformant'])
        self.assertEqual(v.Model(b.cfg,b.m.history()).snapshot(),b.m.snapshot())

    def test_boolean_integer_cache_collision_cannot_hide_corruption(self):
        b=Builder(amounts=[1]);b.submit_admit(0)
        self.assertEqual(b.m._used,[1,1])
        b.m._used[0]=True
        with self.assertRaisesRegex(v.Rejection,'semantic:owned-state-integrity'): b.m.snapshot()

    def test_public_return_mutation_cannot_corrupt_owner(self):
        b=Builder();_,attached=b.admit_attach()
        before=b.m.snapshot()
        result=b.m.consume(0,attached,b.requests[0]['execution'])
        result['reservation']['digest']=c.digest('mutated')
        result['predicates'][0]['digest']=c.digest('mutated')
        status=b.m.status(0)
        status['watermarks'][0]['bucket']['digest']=c.digest('mutated')
        self.assertEqual(before,b.m.snapshot())


def run_cases():
    cases = json.loads((v.ROOT / 'fixtures/cases.json').read_text())['cases']
    methods = sorted(name for name in dir(CapacityTests) if name.startswith('test_'))
    assert cases == methods
    CapacityTests.setUpClass()
    tests = CapacityTests()
    for method in methods: getattr(tests, method)()
    return dict(scenarios=len(cases), cases=cases, fixture_conformant=True, **v.NO_GRANTS)


if __name__ == '__main__': unittest.main()
