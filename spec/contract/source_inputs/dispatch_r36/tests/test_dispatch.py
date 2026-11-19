import unittest

from dispatch import AuthorityInputs, Observation, Reconciliation, Registry, Request


DIGEST = 'sha256:' + '0' * 64
LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))


def inputs(**changes):
    value = dict(
        operation_ref='operation/1', operation_kind='capability-invocation', payload_digest=DIGEST,
        actor_ref='actor/1', scope=('tenant', 'tenant-1'), lineage=LINEAGE, purpose='approved-purpose',
        provider_ref='provider/1', binding_ref='binding/1', configuration_ref='configuration/1',
        authentication_ref='auth/1', cursor_ref='cursor/1',
        runtime_ref='runtime-checkpoint/1', oad_ref='oad/1', grant_ref='grant/1', lease_ref='lease/1',
        runtime_status='current', oad_status='current', grant_status='current', lease_status='current',
        lease_generation=1, lease_token='fence-1',
    )
    value.update(changes)
    return AuthorityInputs(**value)


def request(command='begin', expected=None, **changes):
    value = dict(
        command=command, request_ref=command + '/request', idempotency=command + '/idem',
        expected_current=expected, operation_ref='operation/1', operation_kind='capability-invocation',
        payload_digest=DIGEST, actor_ref='actor/1', scope=('tenant', 'tenant-1'), lineage=LINEAGE,
        purpose='approved-purpose', provider_ref='provider/1', binding_ref='binding/1',
        configuration_ref='configuration/1', runtime_ref='runtime-checkpoint/1', oad_ref='oad/1',
        authentication_ref='auth/1', cursor_ref='cursor/1',
        grant_ref='grant/1', lease_ref='lease/1', lease_generation=1, lease_token='fence-1', now=10,
        attempt_ref=None, observation=None, reconciliation=None,
    )
    value.update(changes)
    return Request(**value)


def observation(attempt, signal='response_lost', **changes):
    source = 'provider' if signal in {'succeeded', 'failed', 'cancelled'} else 'transport'
    issuer = ('BP04 Provider Convergence Authority' if source == 'provider'
              else 'Protected Transport Authority')
    value = dict(
        observation_ref='observation/' + signal, source=source, issuer=issuer,
        source_identity=source + '/1', sequence=1, attempt_ref=attempt, operation_ref='operation/1',
        payload_digest=DIGEST, provider_ref='provider/1', binding_ref='binding/1',
        configuration_ref='configuration/1', authentication_ref='auth/1', cursor_ref='cursor/1',
        observed_at=10, lease_generation=1, lease_token='fence-1', signal=signal,
    )
    value.update(changes)
    return Observation(**value)


def reconciliation(head, attempt, refs, **changes):
    value = dict(
        reconciliation_ref='reconciliation/1', issuer='BP04 Dispatch Reliability Authority',
        head_ref=head, attempt_ref=attempt, observation_refs=refs, disposition='dispatched',
        outcome='unknown', policy_ref='policy/1', reason='response-loss-requires-review',
        safe_action='hold', operation_ref='operation/1', payload_digest=DIGEST,
    )
    value.update(changes)
    return Reconciliation(**value)


class DispatchR36(unittest.TestCase):
    def begin(self, registry=None, **changes):
        registry = registry or Registry(inputs())
        result = registry.begin(request(**changes))
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.attempt_created)
        self.assertFalse(result.physical_call)
        return registry, result

    def test_begin_is_unknown_and_has_no_effect(self):
        registry, result = self.begin()
        self.assertEqual(result.disposition, 'possibly_dispatched')
        self.assertEqual(result.outcome, 'unknown')
        self.assertFalse(registry.knowledge()['physical_effect'])

    def test_exact_replay_and_changed_payload_conflict(self):
        registry, result = self.begin()
        replay = registry.begin(request(expected=None))
        self.assertEqual(replay.current, result.current)
        self.assertFalse(replay.attempt_created)
        conflict = registry.begin(request(expected=None, payload_digest='sha256:' + '1' * 64))
        self.assertEqual(conflict.reason, 'idempotency-payload-conflict')

    def test_begin_requires_current_composed_inputs(self):
        registry = Registry(inputs(oad_status='unknown'))
        self.assertEqual(registry.begin(request()).reason, 'authority-input-not-current')
        registry = Registry(inputs())
        bad = registry.begin(request(runtime_ref='runtime/foreign'))
        self.assertEqual(bad.reason, 'malformed-dispatch-request')

    def test_observation_is_bound_and_terminal_result_is_normalized(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref, signal='succeeded')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=row))
        self.assertEqual(result.disposition, 'dispatched')
        self.assertEqual(result.outcome, 'succeeded')
        self.assertFalse(result.semantic_completion)

    def test_provider_cancelled_is_a_distinct_normalized_outcome(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref, signal='cancelled', source='provider',
                          issuer='BP04 Provider Convergence Authority', source_identity='provider/1')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=row, idempotency='observe/cancelled'))
        self.assertEqual(result.disposition, 'dispatched')
        self.assertEqual(result.outcome, 'cancelled')
        self.assertFalse(result.semantic_completion)

    def test_complete_reconciliation_can_normalize_cancelled_without_completion(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row, idempotency='observe/complete-cancel'))
        recon = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',),
                               outcome='cancelled', safe_action='complete',
                               reconciliation_ref='reconciliation/cancelled')
        result = registry.reconcile(request('reconcile', expected=observed.current,
                                            attempt_ref=begun.attempt_ref, reconciliation=recon,
                                            idempotency='reconcile/cancelled'))
        self.assertTrue(result.reconciliation_created)
        self.assertEqual(result.outcome, 'cancelled')
        self.assertFalse(result.semantic_completion)

    def test_no_send_is_not_dispatched_but_response_loss_is_unknown(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref, signal='not_sent')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=row, idempotency='observe/not-sent'))
        self.assertEqual(result.disposition, 'not_dispatched')
        self.assertEqual(result.outcome, 'failed')
        other = Registry(inputs())
        started, second = self.begin(other)
        lost = observation(second.attempt_ref, signal='response_lost')
        result = started.observe(request('observe', expected=second.current, attempt_ref=second.attempt_ref,
                                         observation=lost, idempotency='observe/lost'))
        self.assertEqual(result.disposition, 'dispatched')
        self.assertEqual(result.outcome, 'unknown')

    def test_conflicting_terminal_observations_remain_unknown(self):
        registry, begun = self.begin()
        first = observation(begun.attempt_ref, signal='succeeded')
        current = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                           observation=first, idempotency='observe/success')).current
        second = observation(begun.attempt_ref, signal='failed', observation_ref='observation/failed',
                             source_identity='provider/1', sequence=2, source='provider',
                             issuer='BP04 Provider Convergence Authority')
        result = registry.observe(request('observe', expected=current, attempt_ref=begun.attempt_ref,
                                          observation=second, idempotency='observe/failure'))
        self.assertEqual(result.disposition, 'possibly_dispatched')
        self.assertEqual(result.outcome, 'unknown')

    def test_no_send_conflicting_with_provider_terminal_remains_unknown(self):
        registry, begun = self.begin()
        no_send = observation(begun.attempt_ref, signal='not_sent')
        current = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                           observation=no_send, idempotency='observe/no-send')).current
        terminal = observation(begun.attempt_ref, signal='succeeded', source='provider',
                               issuer='BP04 Provider Convergence Authority', source_identity='provider/1',
                               observation_ref='observation/provider-success', sequence=1)
        result = registry.observe(request('observe', expected=current, attempt_ref=begun.attempt_ref,
                                          observation=terminal, idempotency='observe/provider-success'))
        self.assertEqual(result.disposition, 'possibly_dispatched')
        self.assertEqual(result.outcome, 'unknown')

    def test_reconciliation_requires_complete_current_unknown_cut(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row))
        recon = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',))
        result = registry.reconcile(request('reconcile', expected=observed.current,
                                            attempt_ref=begun.attempt_ref, reconciliation=recon))
        self.assertTrue(result.reconciliation_created)
        self.assertEqual(result.outcome, 'unknown')
        self.assertFalse(result.physical_effect)

    def test_reconciliation_can_explicitly_permit_one_retry(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row))
        recon = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',),
                               safe_action='retry')
        resolved = registry.reconcile(request('reconcile', expected=observed.current,
                                              attempt_ref=begun.attempt_ref, reconciliation=recon))
        self.assertTrue(resolved.retry_permitted)
        retried = registry.begin(request(expected=resolved.current, idempotency='begin/retry', request_ref='begin/retry'))
        self.assertTrue(retried.attempt_created)
        self.assertEqual(len(registry.knowledge()['attempts']), 2)

    def test_retry_without_successor_and_known_success_are_blocked(self):
        registry, begun = self.begin()
        blocked = registry.begin(request(expected=begun.current, idempotency='begin/retry'))
        self.assertEqual(blocked.reason, 'retry-requires-reconciliation')
        success = observation(begun.attempt_ref, signal='succeeded')
        done = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                        observation=success, idempotency='observe/success'))
        blocked = registry.begin(request(expected=done.current, idempotency='begin/after-success'))
        self.assertEqual(blocked.reason, 'known-success-cannot-retry')

    def test_late_observation_and_foreign_lease_fail_closed(self):
        registry, begun = self.begin()
        late = observation(begun.attempt_ref, signal='succeeded', observation_ref='observation/late',
                           source='provider', issuer='BP04 Provider Convergence Authority',
                           source_identity='provider/late')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=late, lease_token='other', idempotency='observe/foreign'))
        self.assertEqual(result.reason, 'malformed-dispatch-request')
        self.assertEqual(registry.knowledge()['observations'], ())

    def test_foreign_provider_identity_and_binding_are_rejected(self):
        registry, begun = self.begin()
        foreign = observation(begun.attempt_ref, signal='succeeded', source='provider',
                              issuer='BP04 Provider Convergence Authority',
                              source_identity='provider/foreign', observation_ref='observation/foreign')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=foreign, idempotency='observe/foreign-provider'))
        self.assertEqual(result.reason, 'provider-source-identity')
        drift = observation(begun.attempt_ref, observation_ref='observation/drift', binding_ref='binding/foreign')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=drift, idempotency='observe/foreign-binding'))
        self.assertEqual(result.reason, 'observation-binding')
        auth_drift = observation(begun.attempt_ref, observation_ref='observation/auth-drift',
                                 authentication_ref='auth/foreign')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=auth_drift, idempotency='observe/auth-drift'))
        self.assertEqual(result.reason, 'observation-binding')
        cursor_drift = observation(begun.attempt_ref, observation_ref='observation/cursor-drift',
                                   cursor_ref='cursor/foreign')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=cursor_drift, idempotency='observe/cursor-drift'))
        self.assertEqual(result.reason, 'observation-binding')

    def test_stale_current_and_duplicate_source_identity_fail_closed(self):
        registry, begun = self.begin()
        stale = registry.observe(request('observe', expected='outcome/foreign',
                                         attempt_ref=begun.attempt_ref, observation=observation(begun.attempt_ref),
                                         idempotency='observe/stale'))
        self.assertEqual(stale.reason, 'expected-current-drift')
        row = observation(begun.attempt_ref)
        first = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                         observation=row, idempotency='observe/first'))
        conflicting = observation(begun.attempt_ref, observation_ref='observation/other')
        result = registry.observe(request('observe', expected=first.current, attempt_ref=begun.attempt_ref,
                                          observation=conflicting, idempotency='observe/other'))
        self.assertEqual(result.reason, 'observation-identity-conflict')

    def test_same_observation_ref_changed_payload_is_a_conflict(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        first = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                         observation=row, idempotency='observe/first'))
        changed = observation(begun.attempt_ref, observation_ref=row.observation_ref,
                              payload_digest='sha256:' + '1' * 64)
        result = registry.observe(request('observe', expected=first.current, attempt_ref=begun.attempt_ref,
                                          observation=changed, idempotency='observe/changed'))
        self.assertEqual(result.reason, 'observation-payload-conflict')

    def test_reconciliation_rejects_incomplete_cut_and_terminalizes_nothing(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row))
        wrong = reconciliation(observed.current, begun.attempt_ref, ())
        result = registry.reconcile(request('reconcile', expected=observed.current,
                                            attempt_ref=begun.attempt_ref, reconciliation=wrong))
        self.assertEqual(result.reason, 'reconciliation-cut')
        self.assertEqual(registry.knowledge()['outcome']['outcome'], 'unknown')

    def test_reconciliation_identity_and_attempt_are_immutable(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row))
        recon = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',))
        first = registry.reconcile(request('reconcile', expected=observed.current,
                                           attempt_ref=begun.attempt_ref, reconciliation=recon))
        self.assertTrue(first.reconciliation_created)
        changed = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',),
                                 reason='changed', safe_action='retry')
        changed = Reconciliation(**{**changed.__dict__, 'reconciliation_ref': recon.reconciliation_ref})
        replay = registry.reconcile(request('reconcile', expected=first.current,
                                            attempt_ref=begun.attempt_ref, reconciliation=changed,
                                            idempotency='reconcile/changed'))
        self.assertEqual(replay.reason, 'reconciliation-identity-conflict')
        foreign = reconciliation(observed.current, 'attempt/foreign', ('observation/response_lost',),
                                 reconciliation_ref='reconciliation/foreign')
        result = registry.reconcile(request('reconcile', expected=first.current, attempt_ref='attempt/foreign',
                                            reconciliation=foreign, idempotency='reconcile/foreign'))
        self.assertEqual(result.reason, 'reconciliation-binding')

    def test_late_old_attempt_observation_is_retained_without_rewriting_retry_head(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row))
        recon = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',),
                               safe_action='retry')
        resolved = registry.reconcile(request('reconcile', expected=observed.current,
                                              attempt_ref=begun.attempt_ref, reconciliation=recon))
        retried = registry.begin(request(expected=resolved.current, idempotency='begin/retry', request_ref='begin/retry'))
        late = observation(begun.attempt_ref, signal='succeeded', source='provider',
                           issuer='BP04 Provider Convergence Authority', source_identity='provider/1',
                           observation_ref='observation/late-success', sequence=2)
        result = registry.observe(request('observe', expected=retried.current, attempt_ref=begun.attempt_ref,
                                          observation=late, idempotency='observe/late-success'))
        self.assertEqual(result.reason, 'late-observation-retained')
        self.assertEqual(registry.knowledge()['current'], retried.current)

    def test_late_same_attempt_observation_does_not_rewrite_hold_successor(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref)
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=row))
        recon = reconciliation(observed.current, begun.attempt_ref, ('observation/response_lost',),
                               safe_action='hold')
        resolved = registry.reconcile(request('reconcile', expected=observed.current,
                                              attempt_ref=begun.attempt_ref, reconciliation=recon))
        late = observation(begun.attempt_ref, signal='succeeded', source='provider',
                           issuer='BP04 Provider Convergence Authority', source_identity='provider/1',
                           observation_ref='observation/late-hold-success', sequence=2)
        result = registry.observe(request('observe', expected=resolved.current, attempt_ref=begun.attempt_ref,
                                          observation=late, idempotency='observe/late-hold-success'))
        self.assertEqual(result.reason, 'late-observation-retained')
        self.assertEqual(registry.knowledge()['current'], resolved.current)
        self.assertEqual(registry.knowledge()['outcome']['reconciliation_ref'], recon.reconciliation_ref)

    def test_control_observation_does_not_become_provider_completion(self):
        registry, begun = self.begin()
        row = observation(begun.attempt_ref, signal='cancel_requested', source='control',
                          issuer='BP03 Control Authority', source_identity='control/1')
        result = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                          observation=row))
        self.assertEqual(result.disposition, 'possibly_dispatched')
        self.assertEqual(result.outcome, 'unknown')

    def test_all_flags_remain_false(self):
        registry, begun = self.begin()
        self.assertEqual({registry.knowledge()[key] for key in
                          ('physical_call', 'physical_effect', 'semantic_completion')}, {False})
        self.assertFalse(begun.physical_call)
        self.assertFalse(begun.physical_effect)

    def test_late_evidence_invalidates_retry_and_requires_complete_successor_cut(self):
        registry, begun = self.begin()
        observed = registry.observe(request('observe', expected=begun.current, attempt_ref=begun.attempt_ref,
                                            observation=observation(begun.attempt_ref)))
        refs = ('observation/response_lost',)
        recon = reconciliation(observed.current, begun.attempt_ref, refs, safe_action='retry')
        recon_request = request('reconcile', expected=observed.current, attempt_ref=begun.attempt_ref,
                                reconciliation=recon)
        resolved = registry.reconcile(recon_request)
        before = registry.knowledge()['outcome']
        late = observation(begun.attempt_ref, signal='succeeded', observation_ref='observation/late', sequence=2)
        registry.observe(request('observe', expected=resolved.current, attempt_ref=begun.attempt_ref,
                                 observation=late, idempotency='observe/late'))
        self.assertTrue(registry.knowledge()['pending_evidence'])
        self.assertFalse(registry.knowledge()['retry_permitted'])
        self.assertFalse(registry.reconcile(recon_request).retry_permitted)
        retry = registry.begin(request(expected=resolved.current, idempotency='begin/after-late'))
        self.assertEqual(retry.reason, 'late-evidence-requires-reconciliation')
        self.assertFalse(retry.attempt_created)
        self.assertEqual(registry.knowledge()['outcome'], before)
        stale = reconciliation(resolved.current, begun.attempt_ref, refs, reconciliation_ref='reconciliation/stale')
        denied = registry.reconcile(request('reconcile', expected=resolved.current, attempt_ref=begun.attempt_ref,
                                           reconciliation=stale, idempotency='reconcile/stale'))
        self.assertEqual(denied.reason, 'reconciliation-cut')
        complete = reconciliation(resolved.current, begun.attempt_ref, refs + ('observation/late',),
                                  reconciliation_ref='reconciliation/complete')
        successor = registry.reconcile(request('reconcile', expected=resolved.current, attempt_ref=begun.attempt_ref,
                                              reconciliation=complete, idempotency='reconcile/complete'))
        self.assertTrue(successor.reconciliation_created)
        self.assertFalse(registry.knowledge()['pending_evidence'])
        self.assertEqual(before['observation_refs'], refs)


if __name__ == '__main__':
    unittest.main()
