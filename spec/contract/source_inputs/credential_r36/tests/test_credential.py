import unittest
from dataclasses import replace

from credential import Registry, Request, Reservation, ReleaseObservation, Reconciliation


LINEAGE = tuple((name, name + '-id') for name in (
    'business_application', 'client_application', 'tenant', 'principal'))
DIGEST = 'sha256:' + '0' * 64


def new_registry(allocation='credential-authority-allocation/1', claims=None, refs=None):
    return Registry(allocation, {} if claims is None else claims, {} if refs is None else refs)


def request(**changes):
    value = dict(
        decision_ref='decision/1',
        decision_revision='r1',
        decision_outcome='granted',
        grant_identity_ref='credential-grant/1',
        authority_allocation_ref='credential-authority-allocation/1',
        authority_allocation_status='current',
        actor_ref='actor/1',
        scope=('tenant', 'tenant-id'),
        lineage=LINEAGE,
        work_order_ref='work-order/1',
        agent_run_ref='agent-run/1',
        operation_ref='operation/1',
        port_ref='port/1',
        profile_ref='profile/1',
        provider_ref='provider/1',
        binding_ref='binding/1',
        credential_revision_ref='credential-revision/1',
        credential_revision_identity='credential/1',
        credential_revision_version='r1',
        credential_revision_integrity=DIGEST,
        credential_ref='credential-ref/1',
        credential_authority='BP03 Credential Authority',
        purpose='approved-purpose',
        resource='resource/1',
        action='read',
        protocol='fixture-protocol',
        direction='outbound',
        authorization_ref='oad/1',
        authorization_authority='BP03 Authorization Authority',
        authorization_status='authorized',
        authorization_current='current',
        approval_ref=None,
        approval_authority=None,
        approval_status='not-required',
        approval_current='current',
        credential_status='current',
        revocation_status='current',
        validity_status='current',
        valid_from=10,
        expires_at=20,
        max_uses=1,
        idempotency='decision/idem-1',
        payload_digest=DIGEST,
        expected_current='absent',
    )
    value.update(changes)
    return Request(**value)


def reservation(grant_ref='grant/decision/idem-1', **changes):
    value = dict(
        reservation_ref='reservation/1',
        grant_ref=grant_ref,
        operation_ref='operation/1',
        purpose='approved-purpose',
        idempotency='reservation/idem-1',
        remaining_use=1,
        expected_current='absent',
        payload_digest=DIGEST,
    )
    value.update(changes)
    return Reservation(**value)


def observation(reservation_ref='reservation/1', outcome='consumed', **changes):
    value = dict(
        reservation_ref=reservation_ref,
        authority='Protected Credential Resolver',
        observer_ref='protected-observation/1',
        observation_revision='r1',
        grant_ref='grant/decision/idem-1',
        operation_ref='operation/1',
        purpose='approved-purpose',
        expected_current='absent',
        outcome=outcome,
        payload_digest=DIGEST,
    )
    value.update(changes)
    return ReleaseObservation(**value)


def reconciliation(reservation_ref='reservation/1', outcome='consumed', **changes):
    value = dict(
        reservation_ref=reservation_ref,
        authority='BP04 Reliability Authority',
        authority_ref='BP04-reconciliation/1',
        reconciliation_revision='r1',
        outcome=outcome,
        payload_digest=DIGEST,
    )
    value.update(changes)
    return Reconciliation(**value)


class CredentialR36(unittest.TestCase):
    def test_existing_claim_without_use_history_cannot_reinitialize_capacity(self):
        for state in ('active', 'reserved', 'consumed', 'unknown', 'released'):
            with self.subTest(state=state):
                claims, refs = {}, {}
                first = new_registry(claims=claims, refs=refs)
                grant = first.decide(request())
                if state != 'active':
                    first.reserve(grant.grant_ref, reservation())
                if state in ('consumed', 'unknown', 'released'):
                    first.resolve(observation(outcome=state))
                second = new_registry(claims=claims, refs=refs)
                replay = second.decide(request())
                self.assertEqual(replay.reason, 'unknown-grant-history')
                self.assertFalse(replay.synthetic_grant)
                self.assertFalse(second.reserve(grant.grant_ref, reservation()).reservation_created)

    def issue(self, registry=None, **changes):
        registry = registry or new_registry()
        result = registry.decide(request(**changes))
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.synthetic_grant)
        self.assertFalse(result.usable)
        return registry, result.grant_ref

    def test_grant_checkpoint_requires_exact_current_authorization(self):
        registry, grant_ref = self.issue()
        self.assertEqual(grant_ref, 'grant/decision/idem-1')
        self.assertFalse(registry.decide(request(authorization_status='denied')).synthetic_grant)
        self.assertEqual(registry.decide(request(authorization_current='stale', idempotency='decision/stale',
                                           payload_digest='sha256:' + '1' * 64)).reason,
                         'authorization-not-current')

    def test_denied_and_unresolved_decisions_create_no_grant(self):
        registry = new_registry()
        for outcome in ('denied', 'unresolved'):
            result = registry.decide(request(decision_outcome=outcome, idempotency='decision/' + outcome,
                                             payload_digest='sha256:' + ('1' if outcome == 'denied' else '2') * 64))
            self.assertEqual(result.state, outcome)
            self.assertFalse(result.synthetic_grant)
            self.assertIsNone(result.grant_ref)

    def test_malformed_status_digest_and_lineage_fail_closed(self):
        registry = new_registry()
        self.assertEqual(registry.decide(request(authorization_current=[])).reason,
                         'malformed-credential-request')
        self.assertEqual(registry.decide(request(payload_digest='sha256:' + 'G' * 64)).reason,
                         'malformed-credential-request')
        self.assertEqual(registry.decide(request(lineage=tuple(reversed(LINEAGE)))).reason,
                         'malformed-credential-request')
        self.assertEqual(Registry().decide(request()).reason, 'unknown-authority-allocation-state')
        self.assertEqual(Registry('credential-authority-allocation/2').decide(
            request(authority_allocation_ref='credential-authority-allocation/2')).reason,
            'unknown-authority-allocation-state')
        self.assertEqual(Registry('credential-authority-allocation/1', [], {}).decide(request()).reason,
                         'malformed-authority-allocation-state')
        self.assertEqual(Registry('credential-authority-allocation/1', {}, []).decide(request()).reason,
                         'malformed-authority-allocation-state')

    def test_approval_is_required_when_declared(self):
        registry = new_registry()
        missing = registry.decide(request(approval_status='granted'))
        self.assertEqual(missing.reason, 'malformed-credential-request')
        denied = registry.decide(request(approval_ref='approval/1', approval_authority='BP03 Approval/Control Authority',
                                         approval_status='denied',
                                         idempotency='decision/approval-denied',
                                         payload_digest='sha256:' + '1' * 64))
        self.assertEqual(denied.reason, 'approval-not-granted')

    def test_rotation_revocation_expiry_and_unknown_fence_grant(self):
        registry = new_registry()
        for field in ('credential_status', 'revocation_status', 'validity_status', 'approval_current'):
            result = registry.decide(request(**{field: 'revoked' if field != 'approval_current' else 'unknown',
                                                'idempotency': 'decision/' + field,
                                                'payload_digest': 'sha256:' + '1' * 64}))
            self.assertEqual(result.state, 'blocked')

    def test_same_grant_cannot_cross_authority_allocations(self):
        claims, refs = {}, {}
        registry, _ = self.issue(new_registry('credential-authority-allocation/1', claims, refs))
        result = registry.decide(request(grant_identity_ref='credential-grant/1',
                                         authority_allocation_ref='credential-authority-allocation/2',
                                         idempotency='decision/allocation-2',
                                         payload_digest='sha256:' + '3' * 64))
        self.assertEqual(result.reason, 'authority-allocation-mismatch')
        other_allocation = new_registry('credential-authority-allocation/2', claims, refs)
        self.assertEqual(other_allocation.decide(request(authority_allocation_ref='credential-authority-allocation/2')).reason,
                         'grant-allocation-conflict')
        self.assertEqual(Registry('credential-authority-allocation/2').decide(request()).reason,
                         'authority-allocation-mismatch')

    def test_grant_identity_cannot_create_two_current_grants(self):
        registry, _ = self.issue()
        result = registry.decide(request(idempotency='decision/second',
                                         payload_digest='sha256:' + '4' * 64))
        self.assertEqual(result.reason, 'grant-identity-conflict')
        consumed = new_registry()
        grant_ref = self.issue(consumed)[1]
        consumed.reserve(grant_ref, reservation())
        consumed.resolve(observation(outcome='consumed'))
        self.assertEqual(consumed.decide(request(idempotency='decision/after-consume',
                                                 payload_digest='sha256:' + '5' * 64)).reason,
                         'grant-identity-conflict')

    def test_reservation_binds_grant_operation_purpose_and_expected_current(self):
        registry, grant_ref = self.issue()
        self.assertTrue(registry.reserve(grant_ref, reservation()).reservation_created)
        self.assertEqual(registry.reserve(grant_ref, reservation(reservation_ref='reservation/context',
                                                                  operation_ref='operation/other',
                                                                  idempotency='reservation/other',
                                                                  payload_digest='sha256:' + '1' * 64)).reason,
                         'reservation-context-drift')
        self.assertEqual(registry.reserve(grant_ref, reservation(reservation_ref='reservation/current', expected_current='r2',
                                                                  idempotency='reservation/r2',
                                                                  payload_digest='sha256:' + '2' * 64)).reason,
                         'reservation-expected-current-drift')

    def test_unknown_grant_and_competing_reservations_fail_closed(self):
        registry = new_registry()
        self.assertEqual(registry.reserve('grant/missing', reservation(grant_ref='grant/missing')).reason,
                         'unknown-grant')
        registry, grant_ref = self.issue()
        self.assertEqual(registry.reserve(grant_ref, reservation(status='consumed')).reason,
                         'malformed-reservation')
        registry.reserve(grant_ref, reservation())
        self.assertEqual(registry.reserve(grant_ref, reservation(reservation_ref='reservation/2',
                                                                  idempotency='reservation/2',
                                                                  payload_digest='sha256:' + '2' * 64)).reason,
                         'grant-exhausted-or-not-current')

    def test_reservation_replay_and_payload_conflict(self):
        registry, grant_ref = self.issue()
        first = registry.reserve(grant_ref, reservation())
        self.assertTrue(first.reservation_created)
        replay = registry.reserve(grant_ref, reservation())
        self.assertEqual(replay.reason, 'reservation-replay')
        conflict = registry.reserve(grant_ref, reservation(payload_digest='sha256:' + '1' * 64))
        self.assertEqual(conflict.reason, 'idempotency-payload-conflict')
        identity_conflict = registry.reserve(grant_ref, reservation(idempotency='reservation/other',
                                                                     payload_digest='sha256:' + '2' * 64))
        self.assertEqual(identity_conflict.reason, 'reservation-identity-conflict')

    def test_consumed_release_is_one_use_and_never_restored(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        result = registry.resolve(observation())
        self.assertEqual(result.use_outcome, 'consumed')
        self.assertFalse(result.material_released)
        self.assertFalse(result.attempt_created)
        replay = registry.resolve(observation())
        self.assertEqual(replay.reason, 'release-replay')
        self.assertEqual(registry.resolve(observation(outcome='released', payload_digest='sha256:' + '1' * 64)).reason,
                         'idempotency-payload-conflict')

    def test_failure_before_release_returns_capacity_without_material(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        self.assertEqual(registry.resolve(observation(outcome='released')).use_outcome, 'released')
        next_reservation = reservation(reservation_ref='reservation/2', idempotency='reservation/2',
                                       payload_digest='sha256:' + '2' * 64)
        self.assertTrue(registry.reserve(grant_ref, next_reservation).reservation_created)

    def test_unknown_release_is_quarantined_until_reconciliation(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        unknown = registry.resolve(observation(outcome='unknown'))
        self.assertEqual(unknown.use_outcome, 'unknown')
        self.assertEqual(registry.resolve(observation(outcome='unknown')).reason,
                         'unknown-release-quarantined')
        self.assertEqual(registry.reconcile(reconciliation(outcome='unknown')).reason,
                         'reconciliation-still-unknown')
        self.assertEqual(registry.reserve(grant_ref, reservation()).reason,
                         'unknown-release-quarantined')

    def test_terminal_reservation_replay_cannot_recreate_use(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        registry.resolve(observation(outcome='consumed'))
        self.assertEqual(registry.reserve(grant_ref, reservation()).reason,
                         'reservation-already-consumed')

    def test_reconciliation_consumed_keeps_use_consumed(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        registry.resolve(observation(outcome='unknown'))
        result = registry.reconcile(reconciliation(outcome='consumed'))
        self.assertEqual(result.use_outcome, 'consumed')
        self.assertEqual(registry.reconcile(reconciliation(outcome='released', payload_digest='sha256:' + '1' * 64)).reason,
                         'reconciliation-not-required')

    def test_reconciliation_released_allows_a_new_reservation(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        registry.resolve(observation(outcome='unknown'))
        self.assertEqual(registry.reconcile(reconciliation(outcome='released')).use_outcome, 'released')
        next_reservation = reservation(reservation_ref='reservation/2', idempotency='reservation/2',
                                       payload_digest='sha256:' + '2' * 64)
        self.assertTrue(registry.reserve(grant_ref, next_reservation).reservation_created)

    def test_foreign_release_and_reconciliation_refs_fail_closed(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        self.assertEqual(registry.resolve(observation('reservation/foreign')).reason, 'unknown-reservation')
        self.assertEqual(registry.reconcile(reconciliation('reservation/foreign')).reason, 'unknown-reservation')

    def test_release_observation_authority_and_context_are_exact(self):
        registry, grant_ref = self.issue()
        registry.reserve(grant_ref, reservation())
        self.assertEqual(registry.resolve(observation(authority='caller')).reason,
                         'malformed-release-observation')
        self.assertEqual(registry.resolve(observation(grant_ref='grant/other')).reason,
                         'release-context-drift')
        self.assertEqual(registry.resolve(observation(operation_ref='operation/other')).reason,
                         'release-context-drift')

    def test_grant_context_does_not_widen(self):
        for field in ('scope', 'operation_ref', 'binding_ref', 'purpose', 'resource', 'action', 'direction'):
            changes = {field: ('tenant', 'other') if field == 'scope' else 'other'}
            result = new_registry().decide(request(**changes))
            self.assertEqual(result.state, 'revalidated', field)
            self.assertFalse(result.usable)


if __name__ == '__main__':
    unittest.main()
