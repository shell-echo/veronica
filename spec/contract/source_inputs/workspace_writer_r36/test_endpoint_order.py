from dataclasses import replace
import unittest
from unittest.mock import Mock

from . import endpoint_order as order
from . import merge_admissions as model
from . import test_merge_admissions as fixtures


class EndpointOrderTests(unittest.TestCase):
    def setUp(self):
        merge = fixtures.MergeAdmissionsTests()
        merge.setUp()
        self.merge = merge
        self.first = fixtures.ref('Mutation Authority', 'ProtectedMutationEndpoint', 'first')
        self.second = fixtures.ref('Mutation Authority', 'ProtectedMutationEndpoint', 'second')
        scope = order.EndpointScope(
            fixtures.ref(model.RESOURCE, 'WorkspaceEndpointSet', 'endpoints'),
            merge.selection.request.workspace, merge.selection.lease.key, (self.first, self.second),
        )
        sources = tuple(fixtures.source(endpoint.issuer, 'ScopedFenceInstallation', endpoint.identity.local_identity)
                        for endpoint in scope.endpoints)
        acknowledgements = (order.Acknowledgement(sources[0], 10), order.Acknowledgement(sources[1], 100))
        self.fence = order.FenceSelection(scope, 1, 'fence-1', acknowledgements)
        self.installations = (
            order.Installation(sources[0], self.first, scope, 1, 'fence-1', 10, 'installed'),
            order.Installation(sources[1], self.second, scope, 1, 'fence-1', 100, 'installed'),
        )
        self.action = order.ActionObservation(
            replace(fixtures.source(self.first.issuer, 'WorkspaceMutationOrder', 'action'), cut=sources[0].cut),
            self.first, scope, merge.selection, merge.selection.lease.holder, 11, 'pending',
        )

    def compare(self, *, selected=None, observed=None, installations=None, fence=None, observed_admissions=None):
        selected = self.action if selected is None else selected
        observed = selected if observed is None else observed
        result = order.compare_action(
            selected, observed, *(self.merge.observed if observed_admissions is None else observed_admissions),
            fence=self.fence if fence is None else fence,
            installations=self.installations if installations is None else installations,
        )
        self.assertFalse(result.mutation_granted)
        self.assertIsNone(result.historical_receipt)
        return result

    def later_fence(self):
        return (replace(self.fence, generation=2, token='fence-2'),
                tuple(replace(item, generation=2, token='fence-2') for item in self.installations))

    def test_each_endpoint_uses_its_own_order(self):
        self.assertEqual(self.compare().reason, 'workspace-action-order')
        second = replace(self.action, endpoint=self.second, sequence=101,
                         source=replace(self.action.source, cut=self.installations[1].source.cut))
        self.assertEqual(self.compare(selected=second, installations=self.installations[::-1]).state, 'revalidated')
        self.assertEqual(self.compare(selected=replace(second, sequence=11)).reason, 'workspace-fenced-action')

    def test_fence_coverage_requires_each_distinct_selected_endpoint(self):
        first, second = self.installations
        scoped = self.fence.scope
        positive = order.compare_fence_coverage(self.fence, self.installations)
        self.assertEqual(positive.state, 'revalidated')
        self.assertFalse(positive.mutation_granted)
        for installations in (
            (first,), (first, first), (first, replace(second, state='unknown')),
            (first, replace(second, source=replace(second.source, cut=first.source.cut))),
            (first, replace(second, source=first.source)),
            (replace(first, sequence=12), second),
            (first, replace(second, sequence=99)),
            (first, replace(second, token='earlier')),
            (first, replace(second, generation=2)),
            (first, replace(second, scope=replace(scoped, endpoints=(self.first,)))),
        ):
            with self.subTest(installations=installations):
                self.assertEqual(order.compare_fence_coverage(self.fence, installations).state, 'unresolved')
                self.assertEqual(self.compare(installations=installations).reason, 'workspace-fence-coverage')

    def test_an_unrelated_authority_cannot_select_the_resource_scope(self):
        foreign = fixtures.ref('Other Authority', 'WorkspaceEndpointSet', 'endpoints')
        scope = replace(self.fence.scope, reference=foreign)
        fence = replace(self.fence, scope=scope)
        installed = tuple(replace(item, scope=scope) for item in self.installations)
        action = replace(self.action, scope=scope)
        self.assertEqual(order.compare_fence_coverage(fence, installed).state, 'unresolved')
        self.assertEqual(self.compare(selected=action, fence=fence, installations=installed).state, 'unresolved')

    def test_only_exact_order_basis_can_compare(self):
        changed_scope = replace(self.action.scope, reference=replace(self.action.scope.reference, revision='r2'))
        changed_cut = replace(self.action.source.cut, revision='other')
        for action in (
            replace(self.action, scope=changed_scope),
            replace(self.action, source=replace(self.action.source, cut=changed_cut)),
            replace(self.action, sequence=10),
        ):
            with self.subTest(action=action):
                self.assertEqual(self.compare(selected=action).reason, 'workspace-fence-order')
        self.assertEqual(self.compare(observed=replace(self.action, sequence=12)).reason,
                         'workspace-action-observation')

    def test_new_attempt_rechecks_assignment_and_submitting_holder(self):
        revoked = replace(self.merge.assignment, state='revoked')
        self.assertEqual(self.compare(observed_admissions=(revoked, self.merge.work, self.merge.use)).reason,
                         'workspace-assignment-state')
        holder = replace(self.action.submitting_holder, revision='foreign')
        self.assertEqual(self.compare(selected=replace(self.action, submitting_holder=holder)).reason,
                         'workspace-action-observation')

    def test_fence_first_rejects_old_generation_and_wrong_token(self):
        fence, installed = self.later_fence()
        self.assertEqual(self.compare(fence=fence, installations=installed).reason, 'workspace-fenced-action')
        same_generation = replace(fence, generation=1)
        installed = tuple(replace(item, generation=1) for item in installed)
        self.assertEqual(self.compare(fence=same_generation, installations=installed).reason, 'workspace-fence-lease')

    def prior_commit(self, *, selected=None, observed=None, receipt=None, admission=None, reader=None,
                     installed_fence=None, original_admissions=None):
        fence, (first, _) = self.later_fence() if installed_fence is None else installed_fence
        action = replace(self.action, state='committed', sequence=9, receipt=self.merge.receipt.source)
        selected = action if selected is None else selected
        observed = selected if observed is None else observed
        receipt = self.merge.receipt if receipt is None else receipt
        request = replace(self.merge.read_request, source=receipt.source)
        admission = model.HistoryAdmission(request, 'allowed') if admission is None else admission
        original = self.merge.observed if original_admissions is None else original_admissions
        return order.compare_prior_commit(selected, observed, *original, fence=fence, installation=first,
                                          request=request, admission=admission,
                                          read_receipt=(lambda _: receipt) if reader is None else reader)

    def test_known_old_commit_is_retained_under_later_local_fence(self):
        for generation in (1, 2):
            with self.subTest(generation=generation):
                fence, installed = self.later_fence()
                fence = replace(fence, generation=generation, acknowledgements=(fence.acknowledgements[0], None))
                installed = tuple(replace(item, generation=generation) for item in installed)
                result = self.prior_commit(installed_fence=(fence, installed))
                self.assertEqual(result.state, 'historical')
                self.assertFalse(result.mutation_granted)
                self.assertEqual(result.historical_receipt, self.merge.receipt)
                self.assertEqual(order.compare_fence_coverage(fence, installed).state, 'unresolved')

    def test_order_conflict_and_denied_history_do_not_read(self):
        reader = Mock(return_value=self.merge.receipt)
        committed = replace(self.action, state='committed', receipt=self.merge.receipt.source)
        self.assertEqual(self.prior_commit(selected=committed, reader=reader).reason, 'workspace-commit-order')
        self.assertEqual(self.prior_commit(selected=replace(committed, sequence=10), reader=reader).reason,
                         'workspace-fence-order')
        denied = replace(self.merge.read_admission, state='denied')
        self.assertEqual(self.prior_commit(admission=denied, reader=reader).reason,
                         'workspace-history-read-admission')
        reader.assert_not_called()

    def test_later_fence_cannot_regress_the_known_generation(self):
        lease = replace(self.merge.selection.lease, generation=3, fencing_token='fence-3')
        selection = replace(self.merge.selection, lease=lease)
        original = (replace(self.merge.assignment, lease=lease), self.merge.work,
                    replace(self.merge.use, lease=lease))
        self.assertEqual(model.compare_admissions(selection, *original).state, 'revalidated')
        action = replace(self.action, merge=selection, sequence=9, state='committed',
                         receipt=self.merge.receipt.source)
        reader = Mock(return_value=self.merge.receipt)
        result = self.prior_commit(selected=action, original_admissions=original, reader=reader)
        self.assertEqual(result.reason, 'workspace-fence-generation-regression')
        reader.assert_not_called()
        receipt = model.compare_history(self.merge.read_request, self.merge.read_admission, read_receipt=reader)
        self.assertEqual(receipt.historical_receipt, self.merge.receipt)

    def test_known_commit_receipt_must_match_all_original_admissions(self):
        outcome = self.merge.receipt.outcome
        for field in ('assignment', 'work', 'lease_use'):
            with self.subTest(field=field):
                origin = getattr(outcome, field)
                changed = replace(outcome, **{field: replace(origin, cut=replace(origin.cut, revision='other'))})
                receipt = self.merge.receipt
                source = replace(receipt.source, subject=replace(receipt.source.subject,
                                                                 digest=model.outcome_digest(changed)))
                action = replace(self.action, state='committed', sequence=9, receipt=source)
                result = self.prior_commit(selected=action, receipt=replace(receipt, source=source, outcome=changed))
                self.assertEqual(result.reason, 'workspace-commit-receipt')
                self.assertIsNone(result.historical_receipt)

    def test_known_commit_cannot_substitute_original_holder_lease_or_execution_cut(self):
        reader = Mock(return_value=self.merge.receipt)
        action = replace(self.action, state='committed', sequence=9, receipt=self.merge.receipt.source)
        lease = action.merge.lease
        for changed in (
            replace(action.merge, lease=replace(lease, holder=replace(lease.holder, revision='foreign'))),
            replace(action.merge, lease=replace(lease, holder_binding=replace(lease.holder_binding, revision='old'))),
            replace(action.merge, lease=replace(lease, fencing_token='alternate')),
            replace(action.merge, execution_source=replace(action.merge.execution_source, revision='old')),
        ):
            with self.subTest(changed=changed):
                altered = replace(action, merge=changed, submitting_holder=changed.lease.holder)
                result = self.prior_commit(selected=altered, reader=reader)
                self.assertEqual(result.state, 'blocked')
                self.assertIsNone(result.historical_receipt)
        reader.assert_not_called()
