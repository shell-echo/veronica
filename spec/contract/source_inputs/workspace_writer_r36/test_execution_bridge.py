"""Tests for B04 workspace_writer_r36 zero-writer BP01 execution work & completion settlement bridge."""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from approval_use_r36.allocation import Boundary, Identity, Ref

from . import execution_bridge as eb
from . import merge_admissions as merge
from . import workspace_lease_store as wls


def _ident(space, owner, local):
    return Identity(space=space, namespace_owner=owner, local_identity=local)


def _r(issuer, kind, local_id, revision='1', digest='sha256:' + 'a' * 64):
    return Ref(kind=kind, issuer=issuer, identity=_ident(kind, issuer, local_id), revision=revision, digest=digest)


class WorkspaceExecutionBridgeTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = wls.WorkspaceLeaseStore(Path(folder.name) / 'bp04_lease_bridge.sqlite')
        self.boundary = Boundary(
            business_application=_ident('BusinessApplication', 'Lineage Authority', 'ba-1'),
            client_application=_ident('ClientApplication', 'Lineage Authority', 'ca-1'),
            tenant=_ident('Tenant', 'Lineage Authority', 'tenant-1'),
            principal=_ident('Principal', 'Lineage Authority', 'principal-1'),
            operation=_r(merge.CONTEXT, 'WorkspaceMerge', 'op-1'),
        )
        self.other_boundary = Boundary(
            business_application=_ident('BusinessApplication', 'Lineage Authority', 'ba-1'),
            client_application=_ident('ClientApplication', 'Lineage Authority', 'ca-2'),
            tenant=_ident('Tenant', 'Lineage Authority', 'tenant-2'),
            principal=_ident('Principal', 'Lineage Authority', 'principal-2'),
            operation=_r(merge.CONTEXT, 'WorkspaceMerge', 'op-2'),
        )
        self.workspace = _r(merge.CONTEXT, 'Workspace', 'ws-1')
        self.wo = _r(merge.EXECUTION, 'WorkOrder', 'wo-1')
        self.run = _r(merge.EXECUTION, 'AgentRun', 'run-1')
        self.cut = _r(merge.EXECUTION, 'ExecutionCut', 'cut-1')
        self.assign = _r(merge.CONTEXT, merge.ASSIGNMENT, 'assign-1')
        self.receipt = _r(merge.CONTEXT, merge.RECEIPT, 'rcpt-1')
        self.use_ref = _r(merge.RESOURCE, merge.USE, 'use-1')
        self.binding = merge.LeaseBinding(
            key=_r(merge.RESOURCE, 'ResourceKey', 'rk-1'),
            allocation=_r(merge.RESOURCE, 'WorkspaceAllocation', 'alloc-1'),
            lease=_r(merge.RESOURCE, 'WorkspaceLease', 'lease-1'),
            holder_binding=_r(merge.RESOURCE, 'HolderBinding', 'hb-1'),
            holder=self.run,
            generation=1,
            fencing_token='fence-1',
        )
        self.alloc = self.store.allocate_workspace_lease(
            request_id='req-a1', workspace=self.workspace, lease_binding=self.binding,
            boundary=self.boundary, allowed_scope_prefixes=('src',), valid_from=10, expires_at=100, now=10,
        ).entity
        self.use_admitted = self.store.admit_single_lease_use(
            request_id='req-u1', use_ref=self.use_ref, allocation_ref=self.binding.allocation,
            lease_binding=self.binding, boundary=self.boundary, work_order=self.wo,
            originating_run=self.run, assignment_ref=self.assign, claimed_resource_paths=('src/a.py',), now=20,
        ).entity

    def test_workspace_work_admission_and_completion_settlement_bridge(self):
        prem = eb.seal_workspace_work_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            bp01_phase='running', cancellation_requested=False,
            boundary=self.boundary, execution_cut_ref=self.cut,
        )
        dec = eb.verify_workspace_work_admission(prem, self.alloc, self.use_admitted, now=25)
        self.assertTrue(dec.admitted)
        self.assertFalse(dec.bp01_mutated)
        self.assertFalse(dec.context_merged)

        # Cancelled / non-running BP01 phase rejected
        prem_cancel = eb.seal_workspace_work_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            bp01_phase='running', cancellation_requested=True,
            boundary=self.boundary, execution_cut_ref=self.cut,
        )
        with self.assertRaisesRegex(ValueError, 'work-bp01-not-runnable'):
            eb.verify_workspace_work_admission(prem_cancel, self.alloc, self.use_admitted, now=25)

        # Cross-boundary & expired window rejected
        prem_other = eb.seal_workspace_work_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            bp01_phase='running', cancellation_requested=False,
            boundary=self.other_boundary, execution_cut_ref=self.cut,
        )
        with self.assertRaisesRegex(ValueError, 'work-boundary-mismatch'):
            eb.verify_workspace_work_admission(prem_other, self.alloc, self.use_admitted, now=25)
        with self.assertRaisesRegex(ValueError, 'work-window-inactive'):
            eb.verify_workspace_work_admission(prem, self.alloc, self.use_admitted, now=100)

        # Completion settlement rejected while lease use is still admitted
        c_prem = eb.seal_completion_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            use_ref=self.use_ref, merge_receipt_ref=self.receipt,
            workspace_outcome='committed', boundary=self.boundary,
        )
        with self.assertRaisesRegex(ValueError, 'completion-use-not-settled'):
            eb.verify_execution_completion_settlement(c_prem, self.use_admitted)

        # Settle lease use -> committed & aborted succeed; revoked outcome mismatched with settled use rejected
        use_settled = self.store.settle_lease_use(
            request_id='req-s1', use_ref=self.use_ref, outcome='settled', now=30,
        ).entity
        c_dec = eb.verify_execution_completion_settlement(c_prem, use_settled)
        self.assertEqual(c_dec.bp01_settlement_action, 'record_workspace_committed')

        c_prem_abort = eb.seal_completion_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            use_ref=self.use_ref, merge_receipt_ref=self.receipt,
            workspace_outcome='aborted', boundary=self.boundary,
        )
        self.assertEqual(
            eb.verify_execution_completion_settlement(c_prem_abort, use_settled).bp01_settlement_action,
            'record_workspace_aborted',
        )

        c_prem_rev = eb.seal_completion_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            use_ref=self.use_ref, merge_receipt_ref=self.receipt,
            workspace_outcome='revoked', boundary=self.boundary,
        )
        with self.assertRaisesRegex(ValueError, 'completion-outcome-use-mismatch'):
            eb.verify_execution_completion_settlement(c_prem_rev, use_settled)

        # Revoked lease use -> record_workspace_revoked succeeds (P3-3)
        self.store.release_allocation(
            request_id='req-rel-1', allocation_ref=self.binding.allocation, reason='done', now=35,
        )
        b2 = merge.LeaseBinding(
            key=self.binding.key,
            allocation=_r(merge.RESOURCE, 'WorkspaceAllocation', 'alloc-2'),
            lease=_r(merge.RESOURCE, 'WorkspaceLease', 'lease-2'),
            holder_binding=_r(merge.RESOURCE, 'HolderBinding', 'hb-2'),
            holder=self.run,
            generation=2,
            fencing_token='fence-2',
        )
        self.store.allocate_workspace_lease(
            request_id='req-a2', workspace=self.workspace, lease_binding=b2,
            boundary=self.boundary, allowed_scope_prefixes=('src',), valid_from=40, expires_at=200, now=40,
        )
        use2_ref = _r(merge.RESOURCE, merge.USE, 'use-2')
        self.store.admit_single_lease_use(
            request_id='req-u2', use_ref=use2_ref, allocation_ref=b2.allocation,
            lease_binding=b2, boundary=self.boundary, work_order=self.wo,
            originating_run=self.run, assignment_ref=self.assign, claimed_resource_paths=('src/a.py',), now=45,
        )
        use2_revoked = self.store.settle_lease_use(
            request_id='req-s2', use_ref=use2_ref, outcome='revoked', now=50,
        ).entity
        c_prem_rev2 = eb.seal_completion_premise(
            work_order=self.wo, originating_run=self.run, assignment_ref=self.assign,
            use_ref=use2_ref, merge_receipt_ref=self.receipt,
            workspace_outcome='revoked', boundary=self.boundary,
        )
        self.assertEqual(
            eb.verify_execution_completion_settlement(c_prem_rev2, use2_revoked).bp01_settlement_action,
            'record_workspace_revoked',
        )

        # Tampered allocation / use / premise digests rejected (P3-3)
        with self.assertRaisesRegex(ValueError, 'work-allocation-digest-mismatch'):
            eb.verify_workspace_work_admission(
                prem, replace(self.alloc, record_digest='sha256:' + '0' * 64), self.use_admitted, now=25,
            )
        with self.assertRaisesRegex(ValueError, 'work-use-digest-mismatch'):
            eb.verify_execution_completion_settlement(
                c_prem, replace(use_settled, record_digest='sha256:' + '0' * 64),
            )
        with self.assertRaisesRegex(ValueError, 'completion-premise-digest-mismatch'):
            eb.verify_execution_completion_settlement(replace(c_prem, premise_digest='sha256:' + '0' * 64), use_settled)

        for obj in (prem, dec, c_prem, c_dec):
            self.assertFalse(obj.authoritative_writer_created)
            self.assertFalse(obj.bp01_mutated)
            self.assertFalse(obj.context_merged)
            with self.assertRaises((ValueError, TypeError)):
                replace(obj, context_merged=True)

        # AST guard: zero sqlite3 imports
        src = Path(__file__).resolve().parent / 'execution_bridge.py'
        tree = ast.parse(src.read_text(encoding='utf-8'))
        imported = {
            alias.name.split('.')[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        } | {
            node.module.split('.')[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        }
        self.assertNotIn('sqlite3', imported)


if __name__ == '__main__':
    unittest.main()
