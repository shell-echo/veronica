import unittest

from convergence import Control, Inputs, Observation, Reconciliation, Registry, Attempt


DIGEST = 'sha256:' + '0' * 64


def inputs(**changes):
    value = dict(
        operation_ref='operation/1', payload_digest=DIGEST, attempt_ref='attempt/1',
        provider_ref='provider/1', binding_ref='binding/1', configuration_ref='configuration/1',
        provider_identity_ref='provider-identity/1', callback_endpoint_ref='callback/1',
        poll_cursor_ref='cursor/1', authentication_ref='auth/1', runtime_status='current',
        oad_status='current', lease_status='current', lease_generation=1, lease_token='fence-1',
    )
    value.update(changes)
    return Inputs(**value)


def attempt(**changes):
    value = dict(
        attempt_ref='attempt/1', operation_ref='operation/1', payload_digest=DIGEST,
        provider_ref='provider/1', binding_ref='binding/1', configuration_ref='configuration/1',
        lease_generation=1, lease_token='fence-1',
    )
    value.update(changes)
    return Attempt(**value)


def observation(signal='succeeded', **changes):
    value = dict(
        observation_ref='observation/' + signal, channel='callback',
        provider_identity_ref='provider-identity/1', locator_ref='callback/1', authentication_ref='auth/1',
        source_identity='provider-source/1', sequence=1, observed_at=10, attempt_ref='attempt/1',
        operation_ref='operation/1', payload_digest=DIGEST, provider_ref='provider/1',
        binding_ref='binding/1', configuration_ref='configuration/1', lease_generation=1,
        lease_token='fence-1', signal=signal,
    )
    value.update(changes)
    return Observation(**value)


def control(event='cancel', **changes):
    value = dict(control_ref='control/' + event, event=event, attempt_ref='attempt/1',
                 operation_ref='operation/1', payload_digest=DIGEST, previous_ref=None,
                 provider_ref='provider/1', binding_ref='binding/1', configuration_ref='configuration/1',
                 authentication_ref='auth/1', lease_generation=1, lease_token='fence-1')
    value.update(changes)
    return Control(**value)


def reconciliation(head, refs, controls=(), **changes):
    value = dict(reconciliation_ref='reconciliation/1', head_ref=head, attempt_ref='attempt/1',
                 observation_refs=refs, control_refs=controls, outcome='unknown',
                 reason='unknown-requires-review', safe_action='hold', operation_ref='operation/1',
                 payload_digest=DIGEST)
    value.update(changes)
    return Reconciliation(**value)


class ProviderConvergenceR36(unittest.TestCase):
    def registered(self, registry=None):
        registry = registry or Registry(inputs())
        result = registry.register_attempt(attempt())
        self.assertEqual(result.state, 'revalidated')
        return registry, result

    def test_registration_requires_exact_attempt_and_current_inputs(self):
        registry = Registry(inputs(oad_status='unknown'))
        self.assertEqual(registry.register_attempt(attempt()).reason, 'authority-input-not-current')
        registry = Registry(inputs())
        self.assertEqual(registry.register_attempt(attempt(provider_ref='provider/foreign')).reason,
                         'attempt-binding')

    def test_pending_before_registration_is_retained_and_promoted(self):
        registry = Registry(inputs())
        pending = registry.observe(observation())
        self.assertTrue(pending.pending)
        self.assertEqual(pending.reason, 'pending-before-registration')
        registered = registry.register_attempt(attempt())
        self.assertEqual(registered.reason, 'attempt-registered-with-pending-observations')
        self.assertEqual(registered.outcome, 'succeeded')
        self.assertEqual(registry.knowledge()['pending'], ())

    def test_callback_and_poll_locator_are_exact(self):
        registry, _ = self.registered()
        bad = registry.observe(observation(locator_ref='cursor/foreign'))
        self.assertEqual(bad.reason, 'observation-binding')
        poll = observation(channel='poll', locator_ref='cursor/1', observation_ref='observation/poll')
        self.assertEqual(registry.observe(poll).outcome, 'succeeded')

    def test_duplicate_is_idempotent_and_same_sequence_conflict_rejects(self):
        registry, _ = self.registered()
        first = registry.observe(observation())
        self.assertEqual(first.outcome, 'succeeded')
        self.assertEqual(registry.observe(observation()).reason, 'observation-replay')
        changed = observation(observation_ref='observation/other', signal='failed')
        self.assertEqual(registry.observe(changed).reason, 'observation-identity-conflict')

    def test_changed_observation_ref_payload_is_conflict(self):
        registry, _ = self.registered()
        registry.observe(observation())
        changed = observation(observation_ref='observation/succeeded', payload_digest='sha256:' + '1' * 64)
        self.assertEqual(registry.observe(changed).reason, 'observation-identity-conflict')

    def test_terminal_conflict_is_unknown(self):
        registry, _ = self.registered()
        first = registry.observe(observation())
        second = observation(signal='failed', observation_ref='observation/failed', sequence=2)
        result = registry.observe(second)
        self.assertEqual(result.outcome, 'unknown')
        self.assertNotEqual(result.current, first.current)

    def test_cancel_control_is_separate_and_late_success_is_retained(self):
        registry, _ = self.registered()
        current = registry.control(control()).current
        late = observation(signal='succeeded', observation_ref='observation/late', sequence=1)
        result = registry.observe(late)
        self.assertEqual(result.outcome, 'unknown')
        self.assertNotEqual(result.current, current)
        self.assertFalse(registry.knowledge()['semantic_completion'])

    def test_control_chain_requires_current_previous(self):
        registry, _ = self.registered()
        first = registry.control(control())
        second = control(event='disconnect', control_ref='control/disconnect', previous_ref='control/foreign')
        self.assertEqual(registry.control(second).reason, 'control-current-drift')
        second = control(event='disconnect', control_ref='control/disconnect', previous_ref='control/cancel')
        self.assertEqual(registry.control(second).reason, 'control-recorded')
        self.assertNotEqual(first.current, registry.knowledge()['current'])
        self.assertEqual(registry.control(second).reason, 'control-replay')

    def test_reconciliation_requires_exact_unknown_cut(self):
        registry, _ = self.registered()
        observed = registry.observe(observation(signal='failed'))
        self.assertEqual(observed.outcome, 'failed')
        self.assertEqual(registry.reconcile(reconciliation(observed.current, ('observation/failed',))).reason,
                         'reconciliation-requires-unknown')
        registry = Registry(inputs())
        registry.register_attempt(attempt())
        observed = registry.observe(observation(signal='succeeded'))
        current = registry.control(control()).current
        refs = ('observation/succeeded',)
        result = registry.reconcile(reconciliation(current, refs, ('control/cancel',)))
        self.assertTrue(result.reconciliation_created)

    def test_reconciliation_identity_and_cut_are_immutable(self):
        registry, _ = self.registered()
        registry.control(control())
        observed = registry.observe(observation(signal='succeeded'))
        # Control after success makes the current normalized knowledge unknown.
        current = registry.control(control(event='disconnect', control_ref='control/disconnect',
                                           previous_ref='control/cancel')).current
        recon = reconciliation(current, ('observation/succeeded',), ('control/cancel', 'control/disconnect'))
        first = registry.reconcile(recon)
        self.assertTrue(first.reconciliation_created)
        changed = Reconciliation(**{**recon.__dict__, 'safe_action': 'retry'})
        self.assertEqual(registry.reconcile(changed).reason, 'reconciliation-identity-conflict')

    def test_reconciliation_operation_and_payload_are_exact(self):
        registry, _ = self.registered()
        registry.observe(observation(signal='succeeded'))
        registry.control(control())
        current = registry.knowledge()['current']
        bad = reconciliation(current, ('observation/succeeded',), ('control/cancel',),
                             operation_ref='operation/foreign')
        self.assertEqual(registry.reconcile(bad).reason, 'reconciliation-binding')
        bad = reconciliation(current, ('observation/succeeded',), ('control/cancel',),
                             payload_digest='sha256:' + '1' * 64)
        self.assertEqual(registry.reconcile(bad).reason, 'reconciliation-binding')

    def test_late_observation_and_control_do_not_rewrite_reconciliation_successor(self):
        registry, _ = self.registered()
        registry.observe(observation())
        current = registry.control(control()).current
        recon = reconciliation(current, ('observation/succeeded',), ('control/cancel',))
        resolved = registry.reconcile(recon)
        late = observation(signal='failed', observation_ref='observation/late', sequence=2)
        self.assertEqual(registry.observe(late).reason, 'late-observation-retained')
        late_control = control(event='disconnect', control_ref='control/disconnect', previous_ref='control/cancel')
        self.assertEqual(registry.control(late_control).reason, 'late-control-retained')
        self.assertEqual(registry.knowledge()['current'], resolved.current)

    def test_all_physical_and_cross_owner_flags_remain_false(self):
        registry, _ = self.registered()
        registry.observe(observation())
        knowledge = registry.knowledge()
        self.assertEqual({knowledge[key] for key in
                          ('physical_delivery', 'dispatch_outcome', 'semantic_completion', 'bp01_recovery')},
                         {False})

    def test_late_observation_and_control_require_complete_new_cut(self):
        registry, _ = self.registered()
        registry.observe(observation())
        current = registry.control(control()).current
        first = registry.reconcile(reconciliation(current, ('observation/succeeded',), ('control/cancel',)))
        before = registry.knowledge()['outcome']
        registry.observe(observation(signal='failed', observation_ref='observation/late', sequence=2))
        late_control = registry.control(control(event='revoked', control_ref='control/revoke', previous_ref='control/cancel'))
        self.assertEqual(late_control.reason, 'late-control-retained')
        self.assertTrue(registry.knowledge()['pending_evidence'])
        self.assertEqual(registry.knowledge()['outcome'], before)
        stale = reconciliation(first.current, ('observation/succeeded',), ('control/cancel',),
                               reconciliation_ref='reconciliation/stale', outcome='succeeded', safe_action='complete')
        self.assertEqual(registry.reconcile(stale).reason, 'reconciliation-cut')
        complete = reconciliation(first.current, ('observation/succeeded', 'observation/late'),
                                  ('control/cancel', 'control/revoke'), reconciliation_ref='reconciliation/complete')
        result = registry.reconcile(complete)
        self.assertTrue(result.reconciliation_created)
        self.assertFalse(registry.knowledge()['pending_evidence'])
        self.assertEqual(before['control_refs'], ('control/cancel',))


if __name__ == '__main__':
    unittest.main()
