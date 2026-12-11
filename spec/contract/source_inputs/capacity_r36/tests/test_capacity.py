from dataclasses import replace
import unittest

from capacity import Bucket, Clearance, Registry, Request, Result, UseObservation


DIGEST = 'sha256:' + '0' * 64


def buckets():
    return (
        Bucket('bucket/a', 'tenant/1', 'bytes', 'region/1', 'fd/1', 'capacity-policy/1', 3),
        Bucket('bucket/b', 'tenant/1', 'bytes', 'region/1', 'fd/1', 'capacity-policy/1', 3),
        Bucket('bucket/c', 'tenant/2', 'bytes', 'region/1', 'fd/1', 'capacity-policy/1', 2),
    )


def request(ref='request/1', tenant='tenant/1', quantity=1, **changes):
    value = dict(request_ref=ref, subject_ref='subject/' + ref, tenant_ref=tenant,
                 capability_ref='capability/1', product_ref='product/1', operation_ref='operation/1',
                 profile_ref='profile/1', binding_ref='binding/1', resource_class='bytes', region='region/1',
                 failure_domain='fd/1',
                 priority='normal', fairness='fifo-per-tenant', quantities=(('bucket/a', quantity),),
                 duration=10, authorization_ref='authz/' + ref, authorization_status='authorized',
                 budget_ref='budget/1', idempotency='idem/' + ref, payload_digest=DIGEST)
    value.update(changes)
    return Request(**value)


def observation(request_ref, execution_ref='execution/1', ref='observation/1', state='quiescent', **changes):
    value = dict(observation_ref=ref, request_ref=request_ref, execution_ref=execution_ref,
                 state=state, payload_digest=DIGEST)
    value.update(changes)
    return UseObservation(**value)


def clearance(request_ref, execution_ref='execution/1', refs=('observation/1',), **changes):
    value = dict(clearance_ref='clearance/1', request_ref=request_ref, execution_ref=execution_ref,
                 observation_refs=refs, quiescent=True, payload_digest=DIGEST)
    value.update(changes)
    return Clearance(**value)


class CapacityR36(unittest.TestCase):
    def setUp(self):
        self.registry = Registry(buckets())

    def submit(self, value=None):
        value = value or request()
        self.assertEqual(self.registry.submit(value).reason, 'submitted')
        return value

    def test_submit_requires_exact_bucket_tenant_region_and_policy(self):
        self.assertEqual(self.registry.submit(request(quantities=(('bucket/c', 1),))).reason,
                         'bucket-request-binding')
        self.assertEqual(self.registry.submit(request(quantities=(('bucket/a', 1),), region='region/2')).reason,
                         'bucket-request-binding')
        self.assertEqual(self.registry.submit(request(quantities=(('bucket/a', 1),),
                                                      binding_ref='binding/other')).reason, 'submitted')
        self.assertEqual(self.registry.submit(request(ref='request/priority', priority='high')).reason,
                         'priority-policy-binding')

    def test_submit_idempotency_binds_request_payload(self):
        first = request(); self.submit(first)
        same = self.registry.submit(first)
        self.assertEqual(same.reason, 'submitted')
        changed = request(ref='request/other', idempotency=first.idempotency)
        self.assertEqual(self.registry.submit(changed).reason, 'idempotency-payload-conflict')

    def test_multi_bucket_admission_is_atomic(self):
        value = request(quantities=(('bucket/a', 2), ('bucket/b', 2)))
        self.submit(value)
        result = self.registry.admit(value.request_ref, authorization_status='authorized')
        self.assertEqual(result.outcome, 'allowed')
        self.assertEqual(self.registry.knowledge(value.request_ref)['used']['bucket/a'], 2)
        self.assertEqual(self.registry.knowledge(value.request_ref)['used']['bucket/b'], 2)

    def test_capacity_exhaustion_changes_no_bucket(self):
        first = request(quantity=3)
        second = request(ref='request/2', quantity=1)
        self.submit(first); self.assertEqual(self.registry.admit(first.request_ref, authorization_status='authorized').outcome, 'allowed')
        self.submit(second)
        result = self.registry.admit(second.request_ref, authorization_status='authorized')
        self.assertEqual(result.outcome, 'denied')
        self.assertEqual(self.registry.knowledge(second.request_ref)['used']['bucket/a'], 3)

    def test_admission_replay_returns_historical_result_after_queue_removal(self):
        value = request(); self.submit(value)
        first = self.registry.admit(value.request_ref, authorization_status='authorized')
        replay = self.registry.admit(value.request_ref, authorization_status='authorized')
        self.assertEqual(replay.current, first.current)
        self.assertEqual(replay.reason, first.reason)

    def test_fifo_per_tenant_blocks_later_request(self):
        first = request(); second = request(ref='request/2')
        self.submit(first); self.submit(second)
        self.assertEqual(self.registry.admit(second.request_ref, authorization_status='authorized').reason, 'fairness-order')
        self.assertEqual(self.registry.admit(first.request_ref, authorization_status='authorized').outcome, 'allowed')

    def test_other_tenant_can_progress_on_own_bucket(self):
        first = request(); other = request(ref='request/2', tenant='tenant/2', quantities=(('bucket/c', 1),))
        self.submit(first); self.submit(other)
        self.assertEqual(self.registry.admit(other.request_ref, authorization_status='authorized').outcome, 'allowed')

    def test_denied_and_unresolved_do_not_allocate(self):
        denied = request(authorization_status='denied')
        unresolved = request(ref='request/2', authorization_status='unresolved')
        self.submit(denied); self.assertEqual(self.registry.admit(denied.request_ref, authorization_status='denied').outcome, 'denied')
        self.submit(unresolved); self.assertEqual(self.registry.admit(unresolved.request_ref, authorization_status='unresolved').outcome, 'unresolved')
        self.assertEqual(self.registry.knowledge(unresolved.request_ref)['used']['bucket/a'], 0)

    def test_policy_alias_does_not_bypass_current_policy(self):
        value = request(); self.submit(value)
        self.assertEqual(self.registry.admit(value.request_ref, authorization_status='authorized', policy_status='clear').reason,
                         'policy-not-current')

    def test_admission_requires_current_authorization_and_can_retry(self):
        value = request(); self.submit(value)
        self.assertEqual(self.registry.admit(value.request_ref).reason,
                         'authorization-current-required')
        self.assertEqual(self.registry.admit(value.request_ref, authorization_status='unknown').outcome,
                         'unresolved')
        self.assertEqual(self.registry.admit(value.request_ref, authorization_status='authorized').outcome,
                         'allowed')

    def test_expire_revoke_use_cas_successors_and_keep_history(self):
        value = request(); self.submit(value)
        admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
        expired = self.registry.expire(value.request_ref, expected_current=admitted.current, authorization_status='authorized')
        self.assertEqual(expired.reservation_state, 'expired')
        history = self.registry.knowledge(value.request_ref)['reservation_history']
        self.assertEqual(history[-1]['previous'], history[-2]['ref'])
        self.assertEqual(self.registry.expire(value.request_ref, expected_current=admitted.current, authorization_status='authorized').current,
                         expired.current)
        self.assertEqual(self.registry.revoke(value.request_ref, expected_current=admitted.current, authorization_status='authorized').reason,
                         'reservation-not-revocable')

        other = request(ref='request/revoke'); self.submit(other)
        admitted = self.registry.admit(other.request_ref, authorization_status='authorized')
        revoked = self.registry.revoke(other.request_ref, expected_current=admitted.current, authorization_status='authorized')
        self.assertEqual(revoked.reservation_state, 'revoked')

    def test_bucket_requires_exact_failure_domain(self):
        malformed = (Bucket('bucket/x', 'tenant/1', 'bytes', 'region/1', '', 'capacity-policy/1', 1),)
        with self.assertRaises(ValueError):
            Registry(malformed)

    def test_attach_renew_use_and_release_require_current_clearance(self):
        value = request(); self.submit(value); admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
        attached = self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted.current,
                                        idempotency='attach/1', authorization_status='authorized')
        self.assertEqual(attached.reservation_state, 'attached')
        renewed = self.registry.renew(value.request_ref, 20, expected_current=attached.current, authorization_status='authorized')
        self.assertEqual(renewed.reservation_state, 'renewed')
        self.assertEqual(self.registry.release(value.request_ref, clearance(value.request_ref),
                                               expected_current=renewed.current, idempotency='release/bad', authorization_status='authorized').reason,
                         'clearance-cut')
        self.assertEqual(self.registry.observe(observation(value.request_ref)).reason, 'observation-recorded')
        self.assertEqual(self.registry.observe(observation(value.request_ref, ref='observation/drift',
                                                          payload_digest='sha256:' + '1' * 64)).reason,
                         'observation-payload-binding')
        self.assertEqual(self.registry.release(value.request_ref,
                                               clearance(value.request_ref,
                                                         payload_digest='sha256:' + '1' * 64),
                                               expected_current=renewed.current, idempotency='release/foreign', authorization_status='authorized').reason,
                         'clearance-binding')
        released = self.registry.release(value.request_ref, clearance(value.request_ref),
                                         expected_current=renewed.current, idempotency='release/1', authorization_status='authorized')
        self.assertEqual(released.reservation_state, 'released')
        self.assertFalse(self.registry.knowledge(value.request_ref)['physical_capacity'])

    def test_stale_renew_and_foreign_execution_are_rejected(self):
        value = request(); self.submit(value); self.registry.admit(value.request_ref, authorization_status='authorized')
        admitted = self.registry.knowledge(value.request_ref)['head']
        self.assertEqual(self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted,
                                              idempotency='attach/1', authorization_status='authorized').reason, 'attached')
        self.assertEqual(self.registry.renew(value.request_ref, 20, expected_current='reservation/foreign', authorization_status='authorized').reason,
                         'renew-current-or-authorization')
        other = request(ref='request/2'); self.submit(other); self.registry.admit(other.request_ref, authorization_status='authorized')
        self.assertEqual(self.registry.attach(other.request_ref, 'execution/1',
                                              expected_current=self.registry.knowledge(other.request_ref)['head'],
                                              idempotency='attach/2', authorization_status='authorized').reason, 'execution-identity-conflict')

    def test_late_observation_after_release_blocks_reuse(self):
        value = request(); self.submit(value); self.registry.admit(value.request_ref, authorization_status='authorized')
        admitted = self.registry.knowledge(value.request_ref)['head']
        attached = self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted,
                                        idempotency='attach/1', authorization_status='authorized')
        self.registry.observe(observation(value.request_ref))
        self.registry.release(value.request_ref, clearance(value.request_ref), expected_current=attached.current,
                              idempotency='release/1', authorization_status='authorized')
        late = observation(value.request_ref, ref='observation/late')
        self.assertEqual(self.registry.observe(late).reason, 'observation-recorded')
        self.assertTrue(self.registry.knowledge(value.request_ref)['blocked'])
        other = request(ref='request/2')
        self.submit(other)
        self.assertEqual(self.registry.admit(other.request_ref, authorization_status='authorized').reason, 'release-cut-invalidated')

    def test_reconciliation_does_not_edit_reservation(self):
        value = request(); self.submit(value); result = self.registry.admit(value.request_ref, authorization_status='authorized')
        before = self.registry.knowledge(value.request_ref)['head']
        self.assertEqual(self.registry.reconcile(value.request_ref, 'capacity-mismatch',
                                                  expected_current=before, payload_digest=DIGEST, idempotency='reconcile/1').reason,
                         'reconciliation-recorded')
        self.assertEqual(self.registry.knowledge(value.request_ref)['head'], before)
        self.assertEqual(self.registry.reconcile('request/missing', 'foreign', expected_current=None, payload_digest=DIGEST).reason,
                         'reconciliation-binding')
        replay = self.registry.reconcile(value.request_ref, 'capacity-mismatch', expected_current=before,
                                         payload_digest=DIGEST)
        self.assertEqual(replay.reason, 'reconciliation-recorded')
        conflict = self.registry.reconcile(value.request_ref, 'different-mismatch', expected_current=before,
                                           payload_digest=DIGEST, idempotency='reconcile/1')
        self.assertEqual(conflict.reason, 'idempotency-payload-conflict')

    def test_all_cross_owner_grants_remain_false(self):
        value = request(); self.submit(value); self.registry.admit(value.request_ref, authorization_status='authorized')
        knowledge = self.registry.knowledge(value.request_ref)
        self.assertEqual({knowledge[key] for key in
                          ('physical_capacity', 'lease_issued', 'budget_available', 'provider_success', 'completion')},
                         {False})

    def test_partial_bucket_exhaustion_is_atomic(self):
        self.submit(request(quantities=(('bucket/b', 3),)))
        self.registry.admit('request/1', authorization_status='authorized')
        self.submit(request(ref='request/2', quantities=(('bucket/a', 1), ('bucket/b', 1))))
        self.assertEqual(self.registry.admit('request/2', authorization_status='authorized').outcome, 'denied')
        self.assertEqual(self.registry.knowledge('request/2')['used'],
                         {'bucket/a': 0, 'bucket/b': 3, 'bucket/c': 0})

    def test_lifecycle_replay_preserves_all_predecessors_and_digest_chain(self):
        value = self.submit()
        admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
        attached = self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted.current, authorization_status='authorized')
        self.assertEqual(self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted.current, authorization_status='authorized'), attached)
        renewed = self.registry.renew(value.request_ref, 20, expected_current=attached.current, authorization_status='authorized')
        self.assertEqual(self.registry.renew(value.request_ref, 20, expected_current=attached.current, authorization_status='authorized'), renewed)
        self.assertNotEqual(self.registry.attach(value.request_ref, 'execution/other',
                                                 expected_current=renewed.current, authorization_status='authorized').state, 'revalidated')
        self.registry.observe(observation(value.request_ref))
        released = self.registry.release(value.request_ref, clearance(value.request_ref), expected_current=renewed.current, authorization_status='authorized')
        self.assertEqual(self.registry.release(value.request_ref, clearance(value.request_ref),
                                               expected_current=renewed.current, authorization_status='authorized'), released)
        history = self.registry.knowledge(value.request_ref)['reservation_history']
        self.assertEqual([row['state'] for row in history], ['reserved', 'attached', 'renewed', 'released'])
        self.assertEqual([row['revision'] for row in history], [1, 2, 3, 4])
        self.assertEqual(len({row['payload_digest'] for row in history}), 4)
        for predecessor, successor in zip(history, history[1:]):
            self.assertEqual((successor['previous'], successor['previous_revision'], successor['previous_digest']),
                             (predecessor['ref'], predecessor['revision'], predecessor['payload_digest']))
        history[0]['request']['subject_ref'] = 'tampered'
        self.assertEqual(self.registry.knowledge(value.request_ref)['reservation_history'][0]['request']['subject_ref'],
                         value.subject_ref)

    def test_expired_or_revoked_reservation_releases_only_with_current_cut(self):
        for operation in ('expire', 'revoke'):
            with self.subTest(operation=operation):
                self.registry = Registry(buckets())
                value = self.submit()
                admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
                attached = self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted.current, authorization_status='authorized')
                terminal = getattr(self.registry, operation)(value.request_ref, expected_current=attached.current, authorization_status='authorized')
                self.assertEqual(self.registry.knowledge(value.request_ref)['used']['bucket/a'], 1)
                self.assertNotEqual(self.registry.release(value.request_ref, expected_current=terminal.current, authorization_status='authorized').state,
                                    'revalidated')
                self.registry.observe(observation(value.request_ref))
                result = self.registry.release(value.request_ref, clearance(value.request_ref),
                                               expected_current=terminal.current, authorization_status='authorized')
                self.assertEqual(result.reservation_state, 'released')
                self.assertEqual(self.registry.knowledge(value.request_ref)['used']['bucket/a'], 0)

    def test_idempotency_claim_conflict_precedes_other_historical_operation(self):
        value = self.submit()
        admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
        attached = self.registry.attach(value.request_ref, 'execution/1', expected_current=admitted.current,
                                        idempotency='shared/1', authorization_status='authorized')
        renewed = self.registry.renew(value.request_ref, 20, expected_current=attached.current, authorization_status='authorized')
        # A known operation must not bypass a claim already owned by attach.
        self.assertEqual(self.registry.renew(value.request_ref, 20, expected_current=attached.current,
                                            idempotency='shared/1', authorization_status='authorized').reason, 'idempotency-payload-conflict')
        for reason, key in [('one', 'reconcile/one'), ('two', 'reconcile/two')]:
            self.registry.reconcile(value.request_ref, reason, expected_current=renewed.current,
                                    payload_digest=DIGEST, idempotency=key)
        self.assertEqual(self.registry.reconcile(value.request_ref, 'two', expected_current=renewed.current,
                                                payload_digest=DIGEST, idempotency='reconcile/one').reason,
                         'idempotency-payload-conflict')
        self.assertEqual(len(self.registry.knowledge(value.request_ref)['reconciliations']), 2)

    def test_malformed_inputs_fail_closed_without_allocation(self):
        for field, value in [('idempotency', []), ('authorization_status', []), ('subject_ref', ''),
                             ('capability_ref', None), ('quantities', (('bucket/a', True),))]:
            with self.subTest(field=field):
                self.assertEqual(self.registry.submit(replace(request(), **{field: value})).state, 'unresolved')
        self.assertEqual(self.registry.admit([], authorization_status='authorized').state, 'unresolved')
        self.assertEqual(self.registry.knowledge('request/1')['used']['bucket/a'], 0)

    def test_capacity_denial_replays_after_units_become_available(self):
        value = self.submit(request(quantity=3))
        admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
        other = self.submit(request(ref='request/2'))
        denied = self.registry.admit(other.request_ref, authorization_status='authorized')
        self.assertEqual(denied.outcome, 'denied')
        self.registry.release(value.request_ref, expected_current=admitted.current, authorization_status='authorized')
        self.assertEqual(self.registry.admit(other.request_ref, authorization_status='authorized'), denied)
        self.assertEqual(self.registry.knowledge(other.request_ref)['used']['bucket/a'], 0)

    def test_each_lifecycle_requires_explicit_current_authorization(self):
        for operation in ('attach', 'renew', 'release', 'expire', 'revoke'):
            for auth in (None, 'unknown', 'stale'):
                with self.subTest(operation=operation, auth=auth):
                    self.registry = Registry(buckets())
                    value = self.submit()
                    admitted = self.registry.admit(value.request_ref, authorization_status='authorized')
                    current = admitted.current
                    args = (value.request_ref,)
                    if operation == 'attach':
                        args += ('execution/1',)
                    if operation == 'renew':
                        current = self.registry.attach(value.request_ref, 'execution/1', expected_current=current,
                                                       authorization_status='authorized').current
                        args += (20,)
                    before = self.registry.knowledge(value.request_ref)
                    kwargs = {'expected_current': current}
                    if auth is not None:
                        kwargs['authorization_status'] = auth
                    self.assertNotEqual(getattr(self.registry, operation)(*args, **kwargs).state, 'revalidated')
                    self.assertEqual(self.registry.knowledge(value.request_ref), before)
                    result = getattr(self.registry, operation)(*args, expected_current=current,
                                                               authorization_status='authorized')
                    self.assertEqual(result.state, 'revalidated')

    def test_late_evidence_blocks_already_admitted_attach_and_renew(self):
        for already_attached in (False, True):
            with self.subTest(already_attached=already_attached):
                self.registry = Registry(buckets())
                value = self.submit()
                first = self.registry.admit(value.request_ref, authorization_status='authorized')
                first = self.registry.attach(value.request_ref, 'execution/old', expected_current=first.current,
                                             authorization_status='authorized')
                self.registry.observe(observation(value.request_ref, execution_ref='execution/old'))
                self.registry.release(value.request_ref, clearance(value.request_ref, execution_ref='execution/old'),
                                      expected_current=first.current, authorization_status='authorized')
                other = self.submit(request(ref='request/2'))
                second = self.registry.admit(other.request_ref, authorization_status='authorized')
                if already_attached:
                    second = self.registry.attach(other.request_ref, 'execution/new', expected_current=second.current,
                                                  authorization_status='authorized')
                self.registry.observe(observation(value.request_ref, execution_ref='execution/old',
                                                  ref='observation/late', state='running'))
                before = self.registry.knowledge(other.request_ref)
                if already_attached:
                    result = self.registry.renew(other.request_ref, 20, expected_current=second.current,
                                                authorization_status='authorized')
                else:
                    result = self.registry.attach(other.request_ref, 'execution/new', expected_current=second.current,
                                                 authorization_status='authorized')
                self.assertEqual(result.reason, 'release-cut-invalidated')
                self.assertEqual(self.registry.knowledge(other.request_ref), before)

    def test_reservation_identity_cannot_collide_with_request_suffix(self):
        value = self.submit()
        first = self.registry.admit(value.request_ref, authorization_status='authorized')
        attached = self.registry.attach(value.request_ref, 'execution/1', expected_current=first.current,
                                        authorization_status='authorized')
        other = self.submit(request(ref=value.request_ref + '/r2'))
        second = self.registry.admit(other.request_ref, authorization_status='authorized')
        self.assertNotEqual(attached.current, second.current)
        self.assertEqual(self.registry.release(other.request_ref, expected_current=attached.current,
                                               authorization_status='authorized').reason, 'expected-current-drift')


if __name__ == '__main__':
    unittest.main()
