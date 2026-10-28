"""CT33 bounded resource ownership, time and directed dispatch assertions."""
import copy
import sys
import unittest

import validate_resource_lifecycle as v


c = v.c
sys.modules['validate_dispatch'] = v.d
d = v.launcher.load_checked(
    '_ct33_dispatch_fixtures',
    v.ROOT.parent / 'dispatch_v1/tests/test_dispatch_contract.py',
    '64a8c5d20e35b4d5f2038ab749f051cac88f49f5ba5e779f8e7a7e8cf476d32a',
)


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def config(dispatch=None):
    source = dispatch or d.config()
    return dict(lineage=copy.deepcopy(source['lineage']), scope=copy.deepcopy(source['scope']),
        actor=copy.deepcopy(source['actor']), resource=ext('sandbox', 'sandbox-one'),
        subject=copy.deepcopy(source['operation']), capability=copy.deepcopy(source['capability']),
        profile=copy.deepcopy(source['profile']), provider=copy.deepcopy(source['provider']),
        configuration=copy.deepcopy(source['configuration']), purpose=source['purpose'],
        payload_digest=c.digest(source['payload']), policy=ext('resource-lifecycle-policy', 'policy-one'),
        holders=sorted([ext('worker', x) for x in ('A', 'B', 'C')], key=v.common.canonical_json))


_UNSET = object()


class Builder:
    def __init__(self, cfg=None):
        self.config = copy.deepcopy(cfg if cfg is not None else config())
        self.m = v.Model(self.config)
        self.sequence = 0
        self.authorization_revision = 0
        self.time_sequence = 0
        self.effect_sequence = 0

    def envelope(self, operation='plan', *, holder=_UNSET, generation=_UNSET, token=_UNSET,
                 expected=_UNSET, observations=_UNSET, evidence=None, outcome=None,
                 allowed=True, idempotency=None, policy=None, reason='governed owner decision'):
        self.sequence += 1
        self.authorization_revision += 1
        old = self.m.proof() if self.m._head else None
        observing = operation in ('observe-time', 'observe-effect')
        q = dict(operation=operation, issuer=v.OWNER,
            idempotency=idempotency or 'ct33-command-' + str(self.sequence),
            expected=self.m._head if expected is _UNSET else expected,
            holder=(None if observing else old['holder'] if old else self.config['holders'][0]) if holder is _UNSET else holder,
            generation=(None if observing else old['generation'] if old else None) if generation is _UNSET else generation,
            token=(None if observing else old['token'] if old else None) if token is _UNSET else token,
            policy=self.config['policy'] if policy is None else policy,
            observations=copy.deepcopy(self.m._observations) if observations is _UNSET else observations,
            evidence=evidence, outcome=outcome, reason=reason)
        body = dict(issuer='BP03-Authorization', config=self.m.config_digest,
            command=v.command_digest(self.m.config_digest, q), allowed=allowed)
        authorization = c.record('resource-authorization', v.authorization_id(self.m.config_digest),
                                 body, str(self.authorization_revision))
        return dict(request=q, authorization=authorization,
                    payload_digest=v.payload_digest(self.m.config_digest, q, authorization))

    def apply(self, operation='plan', *, fail_at=None, **fields):
        return self.m.apply(self.envelope(operation, **fields), fail_at=fail_at)

    def time(self, *, wall=100, monotonic=100, epoch='epoch-one', process=None,
             event='heartbeat', uncertainty=0, sequence=None):
        self.time_sequence += 1
        number = sequence or str(self.time_sequence)
        body = dict(issuer='protected-local-clock', config=self.m.config_digest,
            process=process or ext('process', 'worker-process'), epoch=epoch,
            sequence=number, wall=wall, monotonic=monotonic,
            event=event, uncertainty=uncertainty)
        return c.record('protected-resource-time', 'time-' + str(self.time_sequence), body)

    def effect(self, outcome='succeeded', *, source='sandbox-runtime', sequence=None, **changes):
        self.effect_sequence += 1
        number = sequence or str(self.effect_sequence)
        attempt = self.m._attempt
        p = self.m.resolve(attempt, 'resource-effect-attempt')
        body = dict(issuer='protected-resource-runtime', config=self.m.config_digest,
            attempt=attempt, resource=self.config['resource'], holder=p['holder'],
            generation=p['generation'], token=p['token'], source=source,
            sequence=number, outcome=outcome, raw_digest=c.digest(['raw-effect', source, number, outcome]))
        body.update(changes)
        return c.record('protected-resource-effect', 'effect-' + str(self.effect_sequence), body)

    def resolution(self, outcome='succeeded', **changes):
        body = dict(issuer=v.OWNER, config=self.m.config_digest, decision=self.m._head,
            attempt=self.m._attempt, observations=self.m._effect_cut(), outcome=outcome)
        body.update(changes)
        return c.record('protected-resource-resolution', 'resolution-' + str(self.sequence + 1), body)

    def activated(self):
        self.apply('plan')
        self.apply('activate')
        return self


class ResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def state(self, m): return copy.deepcopy(m._view())

    def reject(self, b, envelope, code=None):
        before = self.state(b.m)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.state(b.m), before)

    def dispatch_envelope(self, resource, consumer, operation='begin', **fields):
        envelope = consumer.envelope(operation, **fields)
        proof = resource.m.proof()
        old = envelope['guards'][4]
        envelope['guards'][4] = resource.m.dispatch_guard(
            consumer.m, envelope['request'], old['ref']['revision'], proof)
        envelope['payload_digest'] = v.d.payload_digest(consumer.m.config_digest,
                                                       envelope['request'], envelope['guards'])
        return envelope

    def test_plan_activate_and_exact_positive_lease(self):
        b = Builder()
        planned = b.apply('plan')
        self.assertIsNone(planned['lease'])
        with self.assertRaises(v.Rejection): b.m.check_use(b.m.proof())
        active = b.apply('activate')
        self.assertEqual(b.m.resolve(active['current'], 'resource-lifecycle')['state'], 'active')
        self.assertEqual(b.m.resolve(active['lease'], 'resource-lease')['decision'], active['current'])
        self.assertTrue(b.m.check_use(b.m.proof())['lease_use_conformant'])
        self.assertFalse(any(active[k] for k in v.NO_GRANTS))

    def test_renew_and_competing_revoke_are_cas_serialized(self):
        b = Builder().activated()
        old = b.m.proof()
        stale_revoke = b.envelope('revoke')
        renewed = b.apply('renew')
        self.assertEqual(b.m.resolve(renewed['current'], 'resource-lifecycle')['generation'], old['generation'] + 1)
        self.assertNotEqual(b.m.proof()['token'], old['token'])
        self.reject(b, stale_revoke, 'authorization-stale')
        self.reject(b, b.envelope('revoke', expected=old['decision']), 'expected-current')
        with self.assertRaises(v.Rejection): b.m.check_use(old)
        b.apply('revoke')
        with self.assertRaises(v.Rejection): b.m.check_use(b.m.proof())

    def test_time_observations_do_not_renew_or_expire_lease(self):
        b = Builder().activated()
        prior = b.m.proof()
        for evidence in (b.time(wall=1000, monotonic=8, event='clock-jump', uncertainty=50),
                         b.time(wall=-1000, monotonic=9, event='heartbeat')):
            b.apply('observe-time', evidence=evidence, allowed=False)
            self.assertEqual(b.m.proof(), prior)
        self.assertTrue(b.m.check_use(prior)['lease_use_conformant'])

    def test_cleanup_requires_explicit_effect_reconciliation(self):
        b = Builder().activated()
        b.apply('drain')
        b.apply('cleanup')
        proof = b.m.proof()
        with self.assertRaises(v.Rejection): b.m.reuse(proof)
        with self.assertRaises(v.Rejection): b.apply('recover')
        b.apply('observe-effect', evidence=b.effect('succeeded'), allowed=False)
        with self.assertRaises(v.Rejection): b.m.reuse(b.m.proof())
        b.apply('reconcile', evidence=b.resolution('succeeded'), outcome='succeeded')
        self.assertTrue(b.m.reuse(b.m.proof())['reuse_predicate_conformant'])
        b.apply('recover')
        self.assertTrue(b.m.check_use(b.m.proof())['lease_use_conformant'])

    def test_old_worker_fence_rejected_after_renewal_to_another_worker(self):
        b = Builder()
        a, other, third = (ext('worker', x) for x in ('A', 'B', 'C'))
        b.apply('plan', holder=a)
        b.apply('activate', holder=a)
        old = b.m.proof()
        b.apply('renew', holder=other)
        next_proof = b.m.proof()
        self.assertEqual(next_proof['holder'], other)
        self.assertEqual(next_proof['generation'], old['generation'] + 1)
        self.assertNotEqual(next_proof['token'], old['token'])
        with self.assertRaises(v.Rejection) as caught: b.m.check_use(old)
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        self.assertTrue(b.m.check_use(next_proof)['lease_use_conformant'])
        race = b.envelope('renew', holder=third, expected=old['decision'],
                          generation=old['generation'], token=old['token'])
        self.reject(b, race, 'expected-current')

    def test_transition_matrix_and_unauthorized_decision_are_atomic(self):
        b = Builder()
        self.reject(b, b.envelope('activate'), 'expected-absence')
        self.reject(b, b.envelope('plan', allowed=False), 'authorization-denied')
        b.apply('plan')
        self.reject(b, b.envelope('renew'), 'transition')
        b.apply('activate')
        self.reject(b, b.envelope('activate'), 'transition')
        b.apply('drain')
        self.reject(b, b.envelope('renew'), 'transition')

    def test_missing_or_wrong_holder_generation_and_token_rejected(self):
        b = Builder().activated()
        prior = b.m.proof()
        self.reject(b, b.envelope('renew', holder=ext('worker', 'unknown')), 'holder-missing')
        self.reject(b, b.envelope('renew', generation=prior['generation'] - 1), 'stale-fence')
        self.reject(b, b.envelope('renew', token='forged-token'), 'stale-fence')
        self.assertTrue(b.m.check_use(prior)['lease_use_conformant'])

    def test_wall_clock_jump_epoch_and_monotonic_elapsed_are_observation_only(self):
        b = Builder().activated()
        head = b.m._head
        first = b.time(wall=5000, monotonic=30, event='heartbeat')
        b.apply('observe-time', evidence=first)
        second = b.time(wall=-5000, monotonic=45, event='clock-jump', uncertainty=1000)
        b.apply('observe-time', evidence=second)
        self.assertEqual(b.m.elapsed(first['ref'], second['ref'])['elapsed'], 15)
        self.assertEqual(b.m._head, head)
        other_epoch = b.time(wall=0, monotonic=1, epoch='epoch-two', event='suspension')
        b.apply('observe-time', evidence=other_epoch)
        with self.assertRaises(v.Rejection) as caught: b.m.elapsed(first['ref'], other_epoch['ref'])
        self.assertEqual(caught.exception.code, 'process-epoch-mismatch')
        with self.assertRaises(v.Rejection) as caught: b.m.elapsed(second['ref'], first['ref'])
        self.assertEqual(caught.exception.code, 'negative-elapsed')

    def test_time_source_rebind_and_evidence_digest_reject_atomically(self):
        b = Builder().activated()
        first = b.time(sequence='1', event='heartbeat')
        b.apply('observe-time', evidence=first)
        duplicate_source = b.time(sequence='1', event='timeout')
        self.reject(b, b.envelope('observe-time', evidence=duplicate_source), 'source-rebind')
        forged = b.time(sequence='2', event='expiry')
        forged['payload']['wall'] = 999
        self.reject(b, b.envelope('observe-time', evidence=forged), 'evidence-digest')

    def test_failed_and_unknown_cleanup_never_imply_absence(self):
        for result in ('failed', 'unknown'):
            with self.subTest(result=result):
                b = Builder().activated(); b.apply('revoke'); b.apply('cleanup')
                b.apply('observe-effect', evidence=b.effect(result))
                b.apply('reconcile', evidence=b.resolution(result), outcome=result)
                with self.assertRaises(v.Rejection): b.m.reuse(b.m.proof())
                with self.assertRaises(v.Rejection): b.apply('recover')

    def test_cleanup_resolution_requires_supported_complete_effect_cut(self):
        b = Builder().activated(); b.apply('release'); b.apply('cleanup')
        b.apply('observe-effect', evidence=b.effect('failed'))
        self.reject(b, b.envelope('reconcile', evidence=b.resolution('succeeded'), outcome='succeeded'),
                    'unsupported-cleanup-result')
        first = b.m._effect_cut()[0]
        b.apply('observe-effect', evidence=b.effect('failed'))
        omitted = b.resolution('failed', observations=[first])
        self.reject(b, b.envelope('reconcile', evidence=omitted, outcome='failed'), 'reconciliation-cut')
        b.apply('reconcile', evidence=b.resolution('failed'), outcome='failed')

    def test_late_effect_invalidates_reconciled_success_until_new_resolution(self):
        b = Builder().activated(); b.apply('revoke'); b.apply('cleanup')
        b.apply('observe-effect', evidence=b.effect('succeeded'))
        b.apply('reconcile', evidence=b.resolution('succeeded'), outcome='succeeded')
        proof = b.m.proof()
        self.assertTrue(b.m.reuse(proof)['reuse_predicate_conformant'])
        b.apply('observe-time', evidence=b.time(event='timeout'))
        self.assertTrue(b.m.reuse(proof)['reuse_predicate_conformant'])
        b.apply('observe-effect', evidence=b.effect('failed'))
        with self.assertRaises(v.Rejection): b.m.reuse(proof)
        with self.assertRaises(v.Rejection): b.apply('recover')
        b.apply('reconcile', evidence=b.resolution('unknown'), outcome='unknown')
        with self.assertRaises(v.Rejection): b.m.reuse(b.m.proof())

    def test_destroy_is_terminal_and_cannot_recreate_logical_identity(self):
        b = Builder().activated(); b.apply('revoke'); b.apply('destroy')
        b.apply('observe-effect', evidence=b.effect('succeeded'))
        b.apply('reconcile', evidence=b.resolution('succeeded'), outcome='succeeded')
        self.assertEqual(b.m.resolve(b.m._head, 'resource-lifecycle')['state'], 'destroyed')
        self.assertTrue(b.m.reuse(b.m.proof())['reuse_predicate_conformant'])
        for operation in ('plan', 'activate', 'renew', 'recover'):
            with self.subTest(operation=operation): self.reject(b, b.envelope(operation))

    def test_real_ct32_begin_consumes_current_lease_without_grant(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        proof = b.m.proof()
        envelope = self.dispatch_envelope(b, consumer)
        before = b.m.snapshot()
        result = b.m.dispatch(consumer.m, envelope, proof)
        attempt = consumer.m.resolve(result['consumer_result']['attempt'], 'attempt')
        self.assertEqual((attempt['lease']['generation'], attempt['lease']['token']),
                         (proof['generation'], proof['token']))
        self.assertEqual(consumer.m.resolve(result['consumer_result']['current'], 'bp04-outcome')['outcome'], 'unknown')
        self.assertEqual(b.m.snapshot(), before)
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_old_ct32_holder_fence_cannot_be_reused_after_b_renewal(self):
        dc = d.config(contract=True)
        b, consumer = Builder(config(dc)), d.Builder(dc)
        worker_a, worker_b = ext('worker', 'A'), ext('worker', 'B')
        b.apply('plan', holder=worker_a); b.apply('activate', holder=worker_a)
        old = b.m.proof()
        b.m.dispatch(consumer.m, self.dispatch_envelope(b, consumer), old)
        b.apply('renew', holder=worker_b)
        fresh = b.m.proof()
        attempt = consumer.envelope()
        with self.assertRaises(v.Rejection) as caught:
            b.m.dispatch_guard(consumer.m, attempt['request'], attempt['guards'][4]['ref']['revision'], old)
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        envelope = self.dispatch_envelope(b, consumer)
        result = b.m.dispatch(consumer.m, envelope, fresh)
        self.assertEqual(consumer.m.resolve(result['consumer_result']['attempt'], 'attempt')['lease']['token'],
                         fresh['token'])

    def test_forged_ct32_guard_and_stale_proof_rejected_before_consumer_apply(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        proof = b.m.proof()
        correct = self.dispatch_envelope(b, consumer)
        before = consumer.m.snapshot()
        for change in ('token', 'allowed', 'interval', 'command'):
            with self.subTest(change=change):
                envelope = copy.deepcopy(correct)
                row = envelope['guards'][4]
                payload = copy.deepcopy(row['payload'])
                if change == 'token': payload['token'] = 'forged'
                if change == 'allowed': payload['allowed'] = False
                if change == 'interval': payload['expires_at'] += 1
                if change == 'command': payload['command'] = c.digest('other-command')
                envelope['guards'][4] = c.record('dispatch-guard', row['ref']['id'], payload, row['ref']['revision'])
                envelope['payload_digest'] = v.d.payload_digest(consumer.m.config_digest,
                                                               envelope['request'], envelope['guards'])
                with self.assertRaises(v.Rejection) as caught: b.m.dispatch(consumer.m, envelope, proof)
                self.assertEqual(caught.exception.code, 'lease-source-binding')
                self.assertEqual(consumer.m.snapshot(), before)
        b.apply('renew')
        with self.assertRaises(v.Rejection): b.m.dispatch(consumer.m, correct, proof)
        self.assertEqual(consumer.m.snapshot(), before)

    def test_negative_current_lease_blocks_new_begin_but_keeps_late_ct32_evidence(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        b.m.dispatch(consumer.m, self.dispatch_envelope(b, consumer), b.m.proof())
        attempt = consumer.m._attempts[-1]
        b.apply('revoke')
        proof = b.m.proof()
        denied = self.dispatch_envelope(b, consumer)
        before = consumer.m.snapshot()
        with self.assertRaises(v.Rejection) as caught: b.m.dispatch(consumer.m, denied, proof)
        self.assertEqual(caught.exception.code, 'predicate-denied')
        self.assertEqual(consumer.m.snapshot(), before)
        evidence = consumer.evidence(attempt, 'callback', 'succeeded')
        late = self.dispatch_envelope(b, consumer, 'observe', evidence=evidence)
        result = b.m.dispatch(consumer.m, late, proof)
        self.assertEqual(consumer.m.resolve(result['consumer_result']['current'], 'bp04-outcome')['outcome'], 'succeeded')
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_clock_observation_alone_does_not_change_directed_dispatch_lease(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        proof = b.m.proof()
        b.apply('observe-time', evidence=b.time(wall=-10000, monotonic=900,
                                               event='clock-jump', uncertainty=20000))
        envelope = self.dispatch_envelope(b, consumer)
        self.assertTrue(envelope['guards'][4]['payload']['allowed'])
        result = b.m.dispatch(consumer.m, envelope, proof)
        self.assertEqual(result['lease_source'], proof)

    def test_precommit_rollback_postcommit_loss_and_exact_replay(self):
        b = Builder()
        envelope = b.envelope('plan')
        before = self.state(b.m)
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(envelope, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.state(b.m), before)
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(envelope, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        history = b.m.history()
        result = b.m.apply(envelope)
        self.assertEqual(result, b.m._replays[envelope['request']['idempotency']]['result'])
        self.assertEqual(b.m.history(), history)
        changed = b.envelope('plan', idempotency=envelope['request']['idempotency'])
        self.reject(b, changed, 'idempotency-conflict')
        self.assertEqual(v.Model(b.config, history).snapshot(), b.m.snapshot())

    def test_duplicate_history_and_typed_internal_corruption_rejected(self):
        b = Builder().activated(); b.apply('observe-time', evidence=b.time())
        history = b.m.history()
        with self.assertRaises(v.Rejection) as caught: v.Model(b.config, history + [history[-1]])
        self.assertEqual(caught.exception.code, 'duplicate-history-command')
        for field, value in (('_lease', dict(forged='lease')),
                             ('_observations', tuple(b.m._observations)),
                             ('_sources', {}), ('_replays', {})):
            with self.subTest(field=field):
                recovered = v.Model(b.config, history)
                setattr(recovered, field, value)
                with self.assertRaises(v.Rejection) as caught: recovered.knowledge()
                self.assertEqual(caught.exception.code, 'owned-state-integrity')

    def test_payload_authorization_and_policy_tampering_reject_atomically(self):
        b = Builder()
        e = b.envelope('plan')
        damaged = copy.deepcopy(e); damaged['payload_digest'] = c.digest('other')
        self.reject(b, damaged, 'payload-digest')
        damaged = copy.deepcopy(e); damaged['authorization']['payload']['allowed'] = False
        damaged['payload_digest'] = v.payload_digest(b.m.config_digest, damaged['request'], damaged['authorization'])
        self.reject(b, damaged, 'evidence-digest')
        self.reject(b, b.envelope('plan', policy=ext('resource-lifecycle-policy', 'other')), 'lifecycle-owner')
        self.assertIsNone(b.m._head)

    def test_observation_cut_cannot_be_omitted_from_transition(self):
        b = Builder().activated()
        before = b.m.proof()
        b.apply('observe-time', evidence=b.time(event='heartbeat'))
        self.reject(b, b.envelope('renew', observations=[]), 'observation-cut')
        self.assertEqual(b.m.proof(), before)
        b.apply('renew')

    def test_effect_source_rebind_and_attempt_fence_mismatch_are_atomic(self):
        b = Builder().activated(); b.apply('release'); b.apply('cleanup')
        b.apply('observe-effect', evidence=b.effect('failed', source='runtime', sequence='1'))
        repeated = b.effect('succeeded', source='runtime', sequence='1')
        self.reject(b, b.envelope('observe-effect', evidence=repeated), 'source-rebind')
        for field, value in (('resource', ext('sandbox', 'other')),
                             ('holder', ext('worker', 'B')),
                             ('generation', 99), ('token', 'other-token')):
            with self.subTest(field=field):
                row = b.effect('unknown', **{field: value})
                self.reject(b, b.envelope('observe-effect', evidence=row), 'effect-binding')

    def test_one_cleanup_attempt_bound_after_recovery(self):
        b = Builder().activated(); b.apply('revoke'); b.apply('cleanup')
        b.apply('observe-effect', evidence=b.effect('succeeded'))
        b.apply('reconcile', evidence=b.resolution('succeeded'), outcome='succeeded')
        b.apply('recover'); b.apply('revoke')
        self.reject(b, b.envelope('cleanup'), 'effect-attempt-limit')

    def test_forged_proof_and_wrong_consumer_binding_rejected(self):
        dc = d.config()
        b = Builder(config(dc)).activated()
        consumer = d.Builder(dc)
        proof = b.m.proof()
        for mutation in (dict(token='forged'), dict(holder=ext('worker', 'other')),
                         dict(lease=ext('resource-lease', 'forged'))):
            with self.subTest(mutation=mutation):
                forged = dict(proof, **mutation)
                with self.assertRaises(v.Rejection) as caught: b.m.dispatch_guard(
                    consumer.m, consumer.envelope()['request'], '1', forged)
                self.assertEqual(caught.exception.code, 'stale-lease-proof')
        for field, value in (('operation', ext('capability-invocation', 'other')),
                             ('payload', dict(input='other')),
                             ('provider', ext('provider-binding', 'other'))):
            with self.subTest(field=field):
                altered = copy.deepcopy(dc); altered[field] = value
                other = d.Builder(altered)
                with self.assertRaises(v.Rejection): b.m.dispatch_guard(
                    other.m, other.envelope()['request'], '1', proof)

    def test_dispatch_precommit_failure_does_not_mutate_either_owner(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        proof = b.m.proof()
        envelope = self.dispatch_envelope(b, consumer)
        left, right = b.m.snapshot(), consumer.m.snapshot()
        with self.assertRaises(v.d.SimulatedCrash) as caught:
            b.m.dispatch(consumer.m, envelope, proof, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(b.m.snapshot(), left)
        self.assertEqual(consumer.m.snapshot(), right)
        self.assertEqual(b.m.dispatch(consumer.m, envelope, proof)['consumer_result']['attempt'],
                         consumer.m._attempts[-1])

    def test_revoked_source_cannot_represent_historical_ct32_replay_as_current_use(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        old_proof = b.m.proof()
        envelope = self.dispatch_envelope(b, consumer)
        issued = b.m.dispatch(consumer.m, envelope, old_proof)
        before = consumer.m.snapshot()
        b.apply('revoke')
        with self.assertRaises(v.Rejection) as caught: b.m.dispatch(consumer.m, envelope, old_proof)
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        self.assertEqual(consumer.m.snapshot(), before)
        self.assertEqual(consumer.m.apply(envelope), issued['consumer_result'])
        self.assertEqual(consumer.m.snapshot(), before)

    def test_directed_dispatch_guard_rejects_unrepresentable_interval(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        envelope = consumer.envelope(now=1000000)
        with self.assertRaises(v.Rejection) as caught:
            b.m.dispatch_guard(consumer.m, envelope['request'], envelope['guards'][4]['ref']['revision'], b.m.proof())
        self.assertEqual(caught.exception.code, 'guard-interval-limit')
        self.assertEqual(consumer.m.history(), [])


    def test_competing_expected_absence_and_activation_preserve_one_head(self):
        b = Builder()
        a, other = ext('worker', 'A'), ext('worker', 'B')
        b.apply('plan', holder=a)
        head = b.m._head
        self.reject(b, b.envelope('plan', holder=other, expected=None,
                                 generation=None, token=None), 'expected-current')
        b.apply('activate', holder=a)
        self.reject(b, b.envelope('activate', holder=other, expected=head), 'expected-current')
        self.assertEqual(b.m.proof()['holder'], a)
        self.assertEqual(b.m.proof()['generation'], 2)

    def test_expiry_renew_race_in_both_orders_and_late_heartbeat(self):
        for winner, loser in (('renew', 'revoke'), ('revoke', 'renew')):
            with self.subTest(winner=winner):
                b = Builder().activated()
                b.apply('observe-time', evidence=b.time(wall=100000, monotonic=40,
                                                       event='expiry', uncertainty=500))
                old = b.m.proof()
                b.apply(winner, reason='policy evaluates observed expiry against renewal')
                selected = b.m.proof()
                self.reject(b, b.envelope(loser, expected=old['decision'],
                            generation=old['generation'], token=old['token']), 'expected-current')
                b.apply('observe-time', evidence=b.time(wall=10, monotonic=20, event='heartbeat'))
                self.assertEqual(b.m.proof(), selected)
                if winner == 'revoke':
                    with self.assertRaises(v.Rejection): b.m.check_use(selected)
                else: self.assertTrue(b.m.check_use(selected)['lease_use_conformant'])
        destroyed = Builder().activated(); destroyed.apply('revoke'); destroyed.apply('destroy')
        destroyed.apply('observe-time', evidence=destroyed.time(event='timeout'))
        self.assertEqual(destroyed.m.knowledge()['decision']['outcome'], 'unknown')
        with self.assertRaises(v.Rejection): destroyed.m.reuse(destroyed.m.proof())

    def test_late_cleanup_conflict_blocks_recovered_use_and_actual_dispatch(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        b.apply('revoke'); b.apply('cleanup')
        b.apply('observe-effect', evidence=b.effect('succeeded'))
        b.apply('reconcile', evidence=b.resolution('succeeded'), outcome='succeeded')
        b.apply('recover'); proof = b.m.proof()
        self.assertTrue(b.m.check_use(proof)['lease_use_conformant'])
        b.apply('observe-effect', evidence=b.effect('failed'))
        self.assertEqual(b.m.proof(), proof)
        with self.assertRaises(v.Rejection): b.m.check_use(proof)
        envelope = self.dispatch_envelope(b, consumer)
        self.assertFalse(envelope['guards'][4]['payload']['allowed'])
        with self.assertRaises(v.Rejection): b.m.dispatch(consumer.m, envelope, proof)
        self.assertEqual(consumer.m.history(), [])
        b.apply('reconcile', evidence=b.resolution('unknown'), outcome='unknown')
        self.assertEqual(b.m.knowledge()['decision']['state'], 'cleanup')
        self.assertGreater(b.m.proof()['generation'], proof['generation'])

    def test_dispatch_response_loss_preserves_only_consumer_commit(self):
        dc = d.config()
        b, consumer = Builder(config(dc)).activated(), d.Builder(dc)
        proof = b.m.proof(); before = b.m.snapshot()
        envelope = self.dispatch_envelope(b, consumer)
        with self.assertRaises(v.d.SimulatedCrash) as caught:
            b.m.dispatch(consumer.m, envelope, proof, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        committed = consumer.m.snapshot()
        result = b.m.dispatch(consumer.m, envelope, proof)
        self.assertEqual(consumer.m.snapshot(), committed)
        self.assertEqual(b.m.snapshot(), before)
        self.assertEqual(result['consumer_result']['attempt'], consumer.m._attempts[-1])
        restored = v.d.Model(consumer.config, consumer.m.history())
        self.assertEqual(restored.snapshot(), committed)

    def test_authorization_revision_rebind_and_typed_proof_rejected(self):
        b = Builder().activated()
        e = b.envelope('renew')
        row = e['authorization']
        e['authorization'] = c.record('resource-authorization', row['ref']['id'], row['payload'],
                                      b.m._authorization['revision'])
        e['payload_digest'] = v.payload_digest(b.m.config_digest, e['request'], e['authorization'])
        self.reject(b, e, 'reference-rebind')
        p = Builder(); p.apply('plan')
        proof = p.m.proof(); proof['generation'] = True
        with self.assertRaises(v.Rejection): p.m.check_use(proof)


def run_cases():
    names = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    expected = sorted(n for n in dir(ResourceTests) if n.startswith('test_'))
    assert len(names) == len(set(names)) and sorted(names) == expected
    tests = ResourceTests()
    for name in names: getattr(tests, name)()
    return dict(scenarios=len(names), fixture_conformant=True, **v.NO_GRANTS)
