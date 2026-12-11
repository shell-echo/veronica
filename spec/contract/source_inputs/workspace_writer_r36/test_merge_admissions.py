from dataclasses import replace
import unittest
from unittest.mock import Mock

from approval_use_r36.allocation import Boundary, Identity, Ref
from . import merge_admissions as model


def ref(owner, kind, identity, revision='r1', digest='sha256:' + 'a' * 64):
    return Ref(kind, owner, Identity(kind, owner, identity), revision, digest)


def source(owner, kind, identity):
    return model.Source(ref(owner, kind, identity), ref(owner, 'SourceCut', 'cut-' + identity))


class MergeAdmissionsTests(unittest.TestCase):
    def setUp(self):
        context, execution, resource = model.CONTEXT, model.EXECUTION, model.RESOURCE
        lineage = tuple(Identity(kind, 'Lineage Authority', kind.lower())
                        for kind in ('BusinessApplication', 'ClientApplication', 'Tenant', 'Principal'))
        self.merge = model.MergeRequest(
            Boundary(*lineage, ref(context, 'WorkspaceMergeCommand', 'merge')),
            ref('Lineage Authority', 'OperationActorRef', 'actor'), 'apply candidate',
            ref(execution, 'WorkOrder', 'order'), ref(execution, 'AgentRun', 'run'), 1,
            ref(context, 'Workspace', 'workspace'), ref(context, 'WorkspaceRevision', 'head'),
            (ref(context, 'WorkspaceSourceCut', 'fork'), ref(context, 'WorkspaceSourceCut', 'contribution')),
            ref(context, 'WorkspaceMergePolicy', 'merge-policy'), 'merge-1',
        )
        lease = model.LeaseBinding(
            ref(resource, 'ResourceUseKey', 'key'), ref(resource, 'ResourceLifecycleDecision', 'allocation'),
            ref(resource, 'Lease', 'lease'), ref(resource, 'ResourceHolderBinding', 'binding'),
            ref('Lineage Authority', 'OperationActorRef', 'holder'), 1, 'fence-1',
        )
        self.selection = model.MergeSelection(
            self.merge, lease, source(context, model.ASSIGNMENT, 'assignment'),
            source(execution, model.WORK, 'work'), source(resource, model.USE, 'use'),
            ref(execution, 'ExecutionSourceCut', 'work-order-cut'),
        )
        selected = self.selection
        self.assignment = model.AssignmentObservation(selected.assignment, self.merge, lease, 'active')
        self.work = model.WorkObservation(
            selected.work, self.merge, selected.assignment, selected.execution_source, 'admitted',
        )
        self.use = model.LeaseUseObservation(
            selected.lease_use, self.merge, selected.assignment, selected.work, lease, 'admitted',
        )
        self.observed = (self.assignment, self.work, self.use)
        outcome = model.MergeOutcome(
            self.merge, selected.assignment, selected.work, selected.lease_use,
            ref(context, 'WorkspaceRevision', 'merged'),
        )
        history_source = source(context, model.RECEIPT, 'receipt')
        history_source = replace(history_source, subject=replace(
            history_source.subject, digest=model.outcome_digest(outcome),
        ))
        self.receipt = model.MergeReceipt(history_source, outcome)
        self.read_request = model.HistoryRequest(
            history_source, self.merge, self.merge.actor, 'recover committed merge',
            ref(model.HANDLING, 'DataHandlingDecision', 'read-handling'),
            ref(model.AUTHORIZATION, 'OperationAuthorizationDecision', 'read-authorization'),
        )
        self.read_admission = model.HistoryAdmission(self.read_request, 'allowed')

    def check_altered(self, index, observation):
        observed = list(self.observed)
        observed[index] = observation
        result = model.compare_admissions(self.selection, *observed)
        self.assertFalse(result.mutation_granted)
        self.assertIsNone(result.historical_receipt)
        return result

    def test_selected_sources_compare_without_creating_permission(self):
        result = model.compare_admissions(self.selection, *self.observed)
        self.assertEqual(result.state, 'revalidated')
        self.assertFalse(result.mutation_granted)
        self.assertIsNone(result.historical_receipt)

    def test_missing_nonpositive_and_unavailable_sources_are_independent(self):
        for index, observation in enumerate(self.observed):
            for changed in (None, replace(observation, state='unknown'),
                            replace(observation, state='revoked'), replace(observation, state='historical')):
                with self.subTest(index=index, changed=changed):
                    self.assertEqual(self.check_altered(index, changed).state, 'unresolved')
        self.assertEqual(self.work.state, 'admitted')
        self.assertEqual(self.use.state, 'admitted')

    def test_every_subject_and_cut_must_match_its_independent_selection(self):
        for index, observation in enumerate(self.observed):
            for slot in ('subject', 'cut'):
                exact = getattr(observation.source, slot)
                for drift in (replace(exact, revision='r2'), replace(exact, digest='sha256:' + 'b' * 64)):
                    with self.subTest(index=index, slot=slot, drift=drift):
                        changed = replace(observation, source=replace(observation.source, **{slot: drift}))
                        self.assertEqual(self.check_altered(index, changed).state, 'unresolved')
            foreign = source('Foreign Authority', observation.source.subject.kind, 'foreign')
            self.assertEqual(self.check_altered(index, replace(observation, source=foreign)).state, 'unresolved')

    def test_same_merge_and_immutable_bounds_are_required_in_each_record(self):
        intent = self.merge
        operation = replace(intent.boundary.operation, digest='sha256:' + 'f' * 64)
        for name, value in (
            ('boundary', replace(intent.boundary, tenant=replace(intent.boundary.tenant, local_identity='other'))),
            ('boundary', replace(intent.boundary, operation=operation)),
            ('actor', replace(intent.actor, revision='r2')),
            ('purpose', 'unrelated purpose'),
            ('work_order', replace(intent.work_order, revision='r2')),
            ('originating_run', replace(intent.originating_run, revision='r2')),
            ('ownership_generation', 2),
            ('workspace', replace(intent.workspace, revision='r2')),
            ('expected_head', replace(intent.expected_head, revision='r2')),
            ('contribution_cuts', tuple(reversed(intent.contribution_cuts))),
            ('policy', replace(intent.policy, revision='r2')),
            ('idempotency', 'merge-2'),
        ):
            for index, observation in enumerate(self.observed):
                with self.subTest(index=index, name=name):
                    changed = replace(observation, request=replace(intent, **{name: value}))
                    self.assertEqual(self.check_altered(index, changed).state, 'blocked')

    def test_extent_of_each_causal_edge_is_checked(self):
        previous_execution = replace(self.work.execution_source, revision='previous')
        self.assertEqual(self.check_altered(1, replace(self.work, execution_source=previous_execution)).reason,
                         'workspace-work-binding')
        for index, observation, field, reason in (
            (1, self.work, 'assignment', 'workspace-work-binding'),
            (2, self.use, 'assignment', 'workspace-lease-use-binding'),
            (2, self.use, 'work', 'workspace-lease-use-binding'),
        ):
            original = getattr(observation, field)
            for part in ('subject', 'cut'):
                with self.subTest(index=index, field=field, part=part):
                    stale_ref = replace(getattr(original, part), revision='previous')
                    stale = replace(original, **{part: stale_ref})
                    self.assertEqual(self.check_altered(index, replace(observation, **{field: stale})).reason,
                                     reason)
        for field, index, reason in (
            ('assignment', 0, 'workspace-work-binding'), ('work', 1, 'workspace-lease-use-binding'),
        ):
            with self.subTest(field=field):
                original = getattr(self.selection, field)
                changed = replace(original, cut=replace(original.cut, revision='other'))
                selected = replace(self.selection, **{field: changed})
                observed = list(self.observed)
                observed[index] = replace(observed[index], source=changed)
                self.assertEqual(model.compare_admissions(selected, *observed).reason, reason)
        lease = self.selection.lease
        for field, value in (
            ('key', replace(lease.key, revision='other')), ('allocation', replace(lease.allocation, revision='other')),
            ('lease', replace(lease.lease, revision='other')), ('holder_binding', replace(lease.holder_binding, revision='other')),
            ('holder', replace(lease.holder, revision='other')), ('generation', 2), ('fencing_token', 'fence-old'),
        ):
            with self.subTest(field=field):
                changed = replace(lease, **{field: value})
                self.assertEqual(self.check_altered(0, replace(self.assignment, lease=changed)).state, 'blocked')
                self.assertEqual(self.check_altered(2, replace(self.use, lease=changed)).state, 'blocked')

    def test_malformed_normalized_inputs_cannot_compare_equal(self):
        malformed = replace(self.merge, ownership_generation=True)
        selected = replace(self.selection, request=malformed)
        self.assertEqual(model.compare_admissions(selected, *self.observed).reason, 'workspace-selection')
        self.assertEqual(self.check_altered(0, replace(self.assignment, request=malformed)).state, 'blocked')
        malformed_lease = replace(self.use.lease, generation=True)
        self.assertEqual(self.check_altered(2, replace(self.use, lease=malformed_lease)).state, 'blocked')

    def test_matching_noncanonical_lineage_is_not_accepted(self):
        tenant = self.merge.boundary.tenant
        for identity in (
            replace(tenant, local_identity='Cafe\u0301'), replace(tenant, local_identity=chr(0xD800)),
            replace(tenant, space='UnregisteredSpace'), self.merge.boundary.principal,
        ):
            with self.subTest(identity=identity):
                lineage = replace(self.merge.boundary, tenant=identity)
                request = replace(self.merge, boundary=lineage)
                observed = tuple(replace(value, request=request) for value in self.observed)
                result = model.compare_admissions(replace(self.selection, request=request), *observed)
                self.assertEqual(result.reason, 'workspace-selection')

        operation = self.merge.boundary.operation
        wrong = replace(operation, identity=replace(operation.identity, space='UnregisteredSpace'))
        request = replace(self.merge, boundary=replace(self.merge.boundary, operation=wrong))
        observed = tuple(replace(value, request=request) for value in self.observed)
        self.assertEqual(model.compare_admissions(replace(self.selection, request=request), *observed).reason,
                         'workspace-selection')

    def test_history_requires_current_independent_admission_before_access(self):
        reader = Mock(return_value=self.receipt)
        for admission in (None, replace(self.read_admission, state='revoked'),
                          replace(self.read_admission, state='unknown'), replace(self.read_admission, state='denied')):
            with self.subTest(admission=admission):
                self.assertEqual(model.compare_history(self.read_request, admission, read_receipt=reader).state,
                                 'unresolved')
        request = self.read_request
        for name, value in (
            ('purpose', 'another read'), ('reader', replace(request.reader, revision='r2')),
            ('handling', replace(request.handling, revision='r2')),
            ('authorization', replace(request.authorization, revision='r2')),
            ('source', replace(request.source, cut=replace(request.source.cut, revision='r2'))),
            ('merge', replace(request.merge, idempotency='different')),
        ):
            with self.subTest(name=name):
                drifted = model.HistoryAdmission(replace(request, **{name: value}), 'allowed')
                self.assertEqual(model.compare_history(request, drifted, read_receipt=reader).state, 'unresolved')
        reader.assert_not_called()

    def test_history_repeats_original_receipt_without_consuming_active_inputs(self):
        reader = Mock(return_value=self.receipt)
        revoked = replace(self.assignment, state='revoked')
        self.assertEqual(self.check_altered(0, revoked).state, 'unresolved')
        for _ in range(2):
            result = model.compare_history(self.read_request, self.read_admission, read_receipt=reader)
            self.assertEqual(result.state, 'historical')
            self.assertEqual(result.historical_receipt, self.receipt)
            self.assertFalse(result.mutation_granted)
        self.assertEqual(reader.call_count, 2)
        reader.assert_called_with(self.read_request)

    def test_history_rejects_changed_source_outcome_and_idempotency(self):
        receipt, outcome = self.receipt, self.receipt.outcome
        body_changes = (replace(outcome, merge=replace(self.merge, idempotency='another')),
                        replace(outcome, merged=replace(outcome.merged, revision='r2')),
                        replace(outcome, work=replace(outcome.work, subject=replace(
                            outcome.work.subject, revision='other',
                        ))))
        wrong_source = replace(receipt, source=replace(receipt.source, cut=replace(receipt.source.cut, revision='r2')))
        causal_changes = tuple(replace(outcome, **{name: replace(source, cut=replace(source.cut, revision='other'))})
                               for name, source in (('assignment', outcome.assignment), ('work', outcome.work),
                                                    ('lease_use', outcome.lease_use)))
        for other in (wrong_source, *(replace(receipt, outcome=body) for body in body_changes + causal_changes)):
            with self.subTest(returned=other):
                result = model.compare_history(self.read_request, self.read_admission, read_receipt=lambda _: other)
                self.assertEqual(result.state, 'blocked')
                self.assertIsNone(result.historical_receipt)

    def test_history_reports_unavailable_for_missing_receipt_or_read_failure(self):
        for reader in (Mock(return_value=None), Mock(side_effect=OSError('unavailable'))):
            result = model.compare_history(self.read_request, self.read_admission, read_receipt=reader)
            self.assertEqual(result.reason, 'workspace-history-unavailable')
            self.assertIsNone(result.historical_receipt)
            reader.assert_called_once_with(self.read_request)

    def test_history_rejects_surrogates_and_preserves_unicode_receipts(self):
        outcome = self.receipt.outcome
        valid = replace(outcome, work=replace(outcome.work, subject=replace(
            outcome.work.subject, revision=chr(0x10000),
        )))
        subject = replace(self.receipt.source.subject, digest=model.outcome_digest(valid))
        source = replace(self.receipt.source, subject=subject)
        request = replace(self.read_request, source=source)
        admission = model.HistoryAdmission(request, 'allowed')
        receipt = model.MergeReceipt(source, valid)
        result = model.compare_history(request, admission, read_receipt=lambda _: receipt)
        self.assertEqual(result.historical_receipt, receipt)

        malformed = replace(valid, work=replace(valid.work, subject=replace(
            valid.work.subject, revision=chr(0xD800) + chr(0xDC00),
        )))
        altered = replace(receipt, outcome=malformed)
        result = model.compare_history(request, admission, read_receipt=lambda _: altered)
        self.assertEqual(result.state, 'blocked')
        self.assertIsNone(result.historical_receipt)

    def test_history_rejects_unencodable_fixture_payload(self):
        merge = replace(self.merge, ownership_generation=10 ** 5000)
        request = replace(self.read_request, merge=merge)
        admission = model.HistoryAdmission(request, 'allowed')
        receipt = replace(self.receipt, outcome=replace(self.receipt.outcome, merge=merge))
        result = model.compare_history(request, admission, read_receipt=lambda _: receipt)
        self.assertEqual(result.reason, 'workspace-history-binding')
        self.assertIsNone(result.historical_receipt)

    def test_history_requires_a_distinct_successor_revision(self):
        previous = self.merge.expected_head
        for revision, expected in ((previous.revision, 'blocked'), ('r2', 'historical')):
            with self.subTest(revision=revision):
                outcome = replace(self.receipt.outcome, merged=replace(
                    previous, revision=revision, digest='sha256:' + 'b' * 64,
                ))
                subject = replace(self.receipt.source.subject, digest=model.outcome_digest(outcome))
                source = replace(self.receipt.source, subject=subject)
                request = replace(self.read_request, source=source)
                receipt = model.MergeReceipt(source, outcome)
                result = model.compare_history(request, model.HistoryAdmission(request, 'allowed'),
                                               read_receipt=lambda _: receipt)
                self.assertEqual(result.state, expected)
                self.assertEqual(result.historical_receipt, receipt if expected == 'historical' else None)
