from dataclasses import replace
import unittest

from allocation import (
    APPROVAL, AUTHORIZATION, GOVERNANCE, GRANT, KEY_DOMAIN, OAD, RESERVATION, Assignment,
    AuthorityKey, Boundary, GrantBinding, Identity, OADBinding, Ref, ReservationBinding,
    bind_oad, bind_reservation, select_assignment,
)


def identity(value, owner='Lineage Authority', space='test'):
    return Identity(space, owner, value)


def ref(kind, owner, name, revision='one', digest='sha256:' + 'a' * 64):
    return Ref(kind, owner, identity(name, owner), revision, digest)


def authority_key(name):
    return AuthorityKey(KEY_DOMAIN, identity('authority-' + name, AUTHORIZATION),
                        identity('allocation-' + name, AUTHORIZATION))


class AllocationBinding(unittest.TestCase):
    def setUp(self):
        self.key = authority_key('original')
        self.other_key = authority_key('other')
        self.boundary = Boundary(
            identity('business'), identity('client'), identity('tenant'), identity('actor'),
            ref('operation', 'Operation Owner', 'operation'),
        )
        self.assignment = Assignment(
            AUTHORIZATION, self.boundary, self.key,
            ref(GOVERNANCE, AUTHORIZATION, 'governance'), 'current',
        )
        self.grant = GrantBinding(ref(GRANT, APPROVAL, 'grant'), self.key)
        self.reservation = ReservationBinding(
            ref(RESERVATION, AUTHORIZATION, 'reservation'), self.grant.grant, self.key, self.boundary, 'reserved',
        )
        self.oad = OADBinding(ref(OAD, AUTHORIZATION, 'oad'), self.boundary, self.key,
                              self.grant.grant, self.reservation.reservation)

    def reserve(self, **changes):
        inputs = dict(boundary=self.boundary, assignment_expected=self.assignment,
                      assignment_observed=(self.assignment,), grant_expected=self.grant,
                      grant_observed=self.grant, reservation=self.reservation)
        inputs.update(changes)
        return bind_reservation(**inputs)

    def authorize(self, **changes):
        inputs = dict(boundary=self.boundary, assignment_expected=self.assignment,
                      assignment_observed=(self.assignment,), oad=self.oad,
                      expected_finite=True, observed_finite=True,
                      grant_expected=self.grant, grant_observed=self.grant,
                      reservation_expected=self.reservation, reservation_observed=self.reservation)
        inputs.update(changes)
        return bind_oad(**inputs)

    def test_exact_assignment_grant_reservation_and_oad_revalidate_only(self):
        for result in (self.reserve(), self.authorize()):
            self.assertEqual(result.key, self.key)
            self.assertEqual(result.state, 'revalidated')
            self.assertTrue(result.unresolved)
            self.assertFalse(result.usable or result.authorized)
        self.assertEqual(self.authorize(), self.authorize())

    def test_missing_duplicate_or_conflicting_assignment_never_selects_key(self):
        alternate = replace(self.assignment, key=self.other_key)
        for observed, reason in (
            ((), 'missing-assignment'),
            ((self.assignment, self.assignment), 'ambiguous-assignment'),
            ((self.assignment, alternate), 'ambiguous-assignment'),
            ((alternate,), 'assignment-selection-drift'),
        ):
            with self.subTest(observed=observed):
                result = select_assignment(self.boundary, self.assignment, observed)
                self.assertEqual(result.reason, reason)
                self.assertIsNone(result.key)

    def test_existing_oad_or_reservation_cannot_supply_its_own_governance(self):
        for fact_ref in (self.oad.oad, self.reservation.reservation):
            with self.subTest(kind=fact_ref.kind):
                assignment = replace(self.assignment, governance=fact_ref)
                result = select_assignment(self.boundary, assignment, (assignment,))
                self.assertEqual(result.reason, 'typed-governance-input')
                self.assertIsNone(result.key)

    def test_stale_revoked_or_unknown_assignment_cannot_be_used(self):
        for status in ('stale', 'revoked', 'unknown'):
            with self.subTest(status=status):
                observed = replace(self.assignment, disposition=status)
                result = self.reserve(assignment_observed=(observed,))
                self.assertEqual(result.reason, 'assignment-not-current')
                self.assertIsNone(result.key)

    def test_exact_lineage_includes_namespace_and_exact_operation_revision(self):
        boundary_changes = {
            'business_application': identity('other-business'),
            'client_application': identity('other-client'),
            'tenant': replace(self.boundary.tenant, namespace_owner='foreign'),
            'principal': identity('other-actor'),
            'operation': replace(self.boundary.operation, revision='two'),
        }
        for field, value in boundary_changes.items():
            with self.subTest(field=field):
                wrong = replace(self.boundary, **{field: value})
                result = self.reserve(boundary=wrong)
                self.assertEqual(result.reason, 'assignment-boundary-mismatch')
                self.assertIsNone(result.key)

    def test_original_grant_can_match_only_one_independently_selected_allocation(self):
        self.assertEqual(self.reserve().key, self.key)
        second_assignment = replace(self.assignment, key=self.other_key)
        alternate = replace(self.reservation, key=self.other_key)
        result = self.reserve(assignment_expected=second_assignment,
                              assignment_observed=(second_assignment,), reservation=alternate)
        self.assertEqual(result.reason, 'grant-allocation-mismatch')
        self.assertIsNone(result.key)
        result = self.reserve(grant_observed=replace(self.grant, key=self.other_key))
        self.assertEqual(result.reason, 'grant-selection-drift')
        self.assertIsNone(result.key)

    def test_legacy_grant_without_binding_and_different_approval_fact_reject(self):
        self.assertEqual(self.reserve(grant_expected=None).reason,
                         'required-grant-allocation-binding')
        decision = replace(self.grant, grant=replace(self.grant.grant, kind='ApprovalDecision'))
        self.assertEqual(self.reserve(grant_expected=decision, grant_observed=decision).reason,
                         'required-grant-allocation-binding')

    def test_reservation_checks_its_own_authority_allocation_and_grant(self):
        for key in (
            replace(self.key, authority=self.other_key.authority),
            replace(self.key, allocation=self.other_key.allocation),
        ):
            with self.subTest(key=key):
                attempt = replace(self.reservation, key=key)
                self.assertEqual(self.reserve(reservation=attempt).reason,
                                 'reservation-allocation-or-grant-mismatch')
        other_grant = replace(self.grant.grant, digest='sha256:' + 'b' * 64)
        attempt = replace(self.reservation, grant=other_grant)
        self.assertEqual(self.reserve(reservation=attempt).reason,
                         'reservation-allocation-or-grant-mismatch')

    def test_oad_checks_its_own_key_even_with_exact_current_reservation(self):
        for key in (
            replace(self.key, authority=self.other_key.authority),
            replace(self.key, allocation=self.other_key.allocation),
        ):
            with self.subTest(key=key):
                result = self.authorize(oad=replace(self.oad, key=key))
                self.assertEqual(result.reason, 'oad-allocation-or-boundary-mismatch')
                self.assertIsNone(result.key)

    def test_finite_oad_compares_exact_reservation_and_its_reserved_state(self):
        self.assertEqual(self.authorize(reservation_observed=None).reason, 'required-reservation-binding')
        for state in ('released', 'consumed', 'unknown'):
            with self.subTest(state=state):
                invalid = replace(self.reservation, disposition=state)
                self.assertEqual(self.authorize(reservation_observed=invalid).reason,
                                 'reservation-selection-drift')
                result = self.authorize(reservation_expected=invalid, reservation_observed=invalid)
                self.assertEqual(result.reason, 'reservation-not-reserved')
        other = replace(self.oad, reservation=replace(self.oad.reservation, revision='two'))
        self.assertEqual(self.authorize(oad=other).reason, 'oad-approval-reference-mismatch')

    def test_matching_key_does_not_transfer_reservation_between_operations(self):
        other_boundary = replace(self.boundary, operation=replace(self.boundary.operation, revision='two'))
        wrong = replace(self.reservation, boundary=other_boundary)
        self.assertEqual(self.reserve(reservation=wrong).reason, 'reservation-boundary-mismatch')
        self.assertEqual(self.authorize(reservation_expected=wrong, reservation_observed=wrong).reason,
                         'reservation-boundary-mismatch')

    def test_other_context_key_or_wrong_oad_kind_is_rejected(self):
        for key in (replace(self.key, domain='WorkOrder Grant'),
                    replace(self.key, authority=identity('foreign', 'BP01'))):
            with self.subTest(key=key):
                self.assertEqual(self.authorize(oad=replace(self.oad, key=key)).reason,
                                 'typed-oad-binding')
        other = replace(self.oad, oad=replace(self.oad.oad, kind=RESERVATION))
        self.assertEqual(self.authorize(oad=other).reason, 'typed-oad-binding')

    def test_oad_without_finite_approval_keeps_common_key_without_use_facts(self):
        oad = replace(self.oad, grant=None, reservation=None)
        selected = dict(expected_finite=False, observed_finite=False,
                        grant_expected=None, grant_observed=None,
                        reservation_expected=None, reservation_observed=None)
        self.assertEqual(self.authorize(oad=oad, **selected).key, self.key)
        self.assertEqual(self.authorize(**selected).reason, 'unexpected-finite-approval-binding')
        self.assertEqual(self.authorize(oad=replace(oad, key=self.other_key), **selected).reason,
                         'oad-allocation-or-boundary-mismatch')
        self.assertEqual(self.authorize(expected_finite=False).reason, 'finite-approval-selection-drift')
        self.assertEqual(self.authorize(observed_finite=1).reason, 'required-finite-approval-selection')


if __name__ == '__main__':
    unittest.main()
