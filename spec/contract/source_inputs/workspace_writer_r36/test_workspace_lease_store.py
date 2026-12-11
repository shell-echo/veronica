"""Tests for B15 workspace_writer_r36 independent WorkspaceLeaseStore (allocation, scope, single lease-use)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from approval_use_r36.allocation import Boundary, Identity, Ref

from . import merge_admissions as merge
from . import workspace_lease_store as wls


def _ident(space, owner, local):
    return Identity(space=space, namespace_owner=owner, local_identity=local)


def _r(issuer, kind, local_id, revision='1', digest='sha256:' + 'a' * 64):
    return Ref(
        kind=kind,
        issuer=issuer,
        identity=_ident(kind, issuer, local_id),
        revision=revision,
        digest=digest,
    )


class WorkspaceLeaseStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = Path(folder.name) / 'bp04_workspace_lease.sqlite'
        self.store = wls.WorkspaceLeaseStore(self.db_path)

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
        self.res_key = _r(merge.RESOURCE, 'ResourceKey', 'rk-1')
        self.holder1 = _r(merge.EXECUTION, 'AgentRun', 'run-1')
        self.holder2 = _r(merge.EXECUTION, 'AgentRun', 'run-2')
        self.wo1 = _r(merge.EXECUTION, 'WorkOrder', 'wo-1')
        self.wo2 = _r(merge.EXECUTION, 'WorkOrder', 'wo-2')
        self.assign1 = _r(merge.CONTEXT, merge.ASSIGNMENT, 'assign-1')
        self.assign2 = _r(merge.CONTEXT, merge.ASSIGNMENT, 'assign-2')

    def _binding(self, *, alloc_id='alloc-1', lease_id='lease-1', hb_id='hb-1', holder=None, gen=1, token='fence-1'):
        return merge.LeaseBinding(
            key=self.res_key,
            allocation=_r(merge.RESOURCE, 'WorkspaceAllocation', alloc_id),
            lease=_r(merge.RESOURCE, 'WorkspaceLease', lease_id),
            holder_binding=_r(merge.RESOURCE, 'HolderBinding', hb_id),
            holder=self.holder1 if holder is None else holder,
            generation=gen,
            fencing_token=token,
        )

    def test_full_lifecycle_allocation_scope_single_use_release_and_reallocate(self):
        b1 = self._binding(alloc_id='alloc-1', lease_id='lease-1', hb_id='hb-1', gen=1, token='fence-1')
        r_alloc = self.store.allocate_workspace_lease(
            request_id='req-alloc-1',
            workspace=self.workspace,
            lease_binding=b1,
            boundary=self.boundary,
            allowed_scope_prefixes=('src/app', 'docs'),
            valid_from=10,
            expires_at=100,
            now=10,
        )
        self.assertFalse(r_alloc.historical)
        self.assertEqual(r_alloc.entity.state, 'active')

        # Idempotent replay on same request_id
        r_alloc_replay = self.store.allocate_workspace_lease(
            request_id='req-alloc-1',
            workspace=self.workspace,
            lease_binding=b1,
            boundary=self.boundary,
            allowed_scope_prefixes=('src/app', 'docs'),
            valid_from=10,
            expires_at=100,
            now=10,
        )
        self.assertTrue(r_alloc_replay.historical)
        self.assertEqual(r_alloc_replay.event_digest, r_alloc.event_digest)

        # Conflicting payload on same request_id rejected
        with self.assertRaisesRegex(ValueError, 'lease-request-conflict'):
            self.store.allocate_workspace_lease(
                request_id='req-alloc-1',
                workspace=self.workspace,
                lease_binding=b1,
                boundary=self.boundary,
                allowed_scope_prefixes=('src/app',),
                valid_from=10,
                expires_at=100,
                now=10,
            )

        # Zero-writer scope claim verification (segment-boundary safe)
        claim = self.store.verify_resource_scope_claim(
            allocation_ref=b1.allocation,
            lease_binding=b1,
            boundary=self.boundary,
            claimed_resource_paths=('src/app/main.py', 'docs'),
            now=20,
        )
        self.assertTrue(claim.verified)
        self.assertFalse(claim.authoritative_writer_created)

        # Prefix-bypass ('src/app_evil/x.py') and '..' traversal rejected
        with self.assertRaisesRegex(ValueError, 'lease-scope-out-of-bounds'):
            self.store.verify_resource_scope_claim(
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.boundary,
                claimed_resource_paths=('src/app_evil/x.py',),
                now=20,
            )
        with self.assertRaisesRegex(ValueError, 'lease-claimed-path-invalid'):
            self.store.verify_resource_scope_claim(
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.boundary,
                claimed_resource_paths=('src/app/../secret.txt',),
                now=20,
            )
        # Control characters inside path segment rejected (P3-2)
        with self.assertRaisesRegex(ValueError, 'lease-claimed-path-invalid'):
            self.store.verify_resource_scope_claim(
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.boundary,
                claimed_resource_paths=('src/app/bad\nname.py',),
                now=20,
            )
        with self.assertRaisesRegex(ValueError, 'lease-boundary-mismatch'):
            self.store.verify_resource_scope_claim(
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.other_boundary,
                claimed_resource_paths=('docs/a.md',),
                now=20,
            )
        with self.assertRaisesRegex(ValueError, 'lease-window-inactive'):
            self.store.verify_resource_scope_claim(
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.boundary,
                claimed_resource_paths=('docs/a.md',),
                now=100,
            )

        # Single lease-use admission
        use1_ref = _r(merge.RESOURCE, merge.USE, 'use-1')
        r_use = self.store.admit_single_lease_use(
            request_id='req-use-1',
            use_ref=use1_ref,
            allocation_ref=b1.allocation,
            lease_binding=b1,
            boundary=self.boundary,
            work_order=self.wo1,
            originating_run=self.holder1,
            assignment_ref=self.assign1,
            claimed_resource_paths=('src/app/main.py',),
            now=25,
        )
        self.assertEqual(r_use.entity.state, 'admitted')

        # Second lease-use on the SAME allocation is strictly rejected (single-use)
        with self.assertRaisesRegex(ValueError, 'lease-use-already-consumed'):
            self.store.admit_single_lease_use(
                request_id='req-use-2',
                use_ref=_r(merge.RESOURCE, merge.USE, 'use-2'),
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.boundary,
                work_order=self.wo2,
                originating_run=self.holder2,
                assignment_ref=self.assign2,
                claimed_resource_paths=('docs/a.md',),
                now=26,
            )

        # Release blocked while lease use is still admitted (open)
        with self.assertRaisesRegex(ValueError, 'lease-release-blocked-by-open-use'):
            self.store.release_allocation(
                request_id='req-rel-early',
                allocation_ref=b1.allocation,
                reason='early-release',
                now=30,
            )

        # Settle lease use, then double-settle rejected
        r_settle = self.store.settle_lease_use(
            request_id='req-settle-1',
            use_ref=use1_ref,
            outcome='settled',
            now=35,
        )
        self.assertEqual(r_settle.entity.state, 'settled')
        with self.assertRaisesRegex(ValueError, 'lease-use-not-admitted'):
            self.store.settle_lease_use(
                request_id='req-settle-2',
                use_ref=use1_ref,
                outcome='revoked',
                now=36,
            )

        # Release allocation succeeds after settlement
        r_rel = self.store.release_allocation(
            request_id='req-rel-1',
            allocation_ref=b1.allocation,
            reason='work-settled',
            now=40,
        )
        self.assertEqual(r_rel.entity.state, 'released')

        # Scope claim against released allocation fails closed
        with self.assertRaisesRegex(ValueError, 'lease-allocation-inactive'):
            self.store.verify_resource_scope_claim(
                allocation_ref=b1.allocation,
                lease_binding=b1,
                boundary=self.boundary,
                claimed_resource_paths=('docs/a.md',),
                now=45,
            )

        # Re-allocation with non-increasing generation rejected
        b_bad_gen = self._binding(alloc_id='alloc-2', lease_id='lease-2', hb_id='hb-2', gen=1, token='fence-2')
        with self.assertRaisesRegex(ValueError, 'lease-generation-regression'):
            self.store.allocate_workspace_lease(
                request_id='req-alloc-bad-gen',
                workspace=self.workspace,
                lease_binding=b_bad_gen,
                boundary=self.boundary,
                allowed_scope_prefixes=('docs',),
                valid_from=45,
                expires_at=200,
                now=45,
            )

        # Re-allocation with higher generation and fresh fencing token succeeds
        b2 = self._binding(
            alloc_id='alloc-2', lease_id='lease-2', hb_id='hb-2', holder=self.holder2, gen=2, token='fence-2',
        )
        r_alloc2 = self.store.allocate_workspace_lease(
            request_id='req-alloc-2',
            workspace=self.workspace,
            lease_binding=b2,
            boundary=self.boundary,
            allowed_scope_prefixes=('docs',),
            valid_from=45,
            expires_at=200,
            now=45,
        )
        self.assertEqual(r_alloc2.entity.lease_binding.generation, 2)

        # Active conflict when another allocation is already active on same logical (workspace, key)
        # even if workspace revision/digest is bumped (P2-1)
        ws_rev2 = _r(merge.CONTEXT, 'Workspace', 'ws-1', revision='2', digest='sha256:' + 'b' * 64)
        b3 = self._binding(alloc_id='alloc-3', lease_id='lease-3', hb_id='hb-3', gen=3, token='fence-3')
        with self.assertRaisesRegex(ValueError, 'lease-active-conflict'):
            self.store.allocate_workspace_lease(
                request_id='req-alloc-3',
                workspace=ws_rev2,
                lease_binding=b3,
                boundary=self.boundary,
                allowed_scope_prefixes=('docs',),
                valid_from=50,
                expires_at=200,
                now=50,
            )

        # After releasing b2, generation regression is STILL blocked even if workspace revision is bumped (P2-1)
        self.store.release_allocation(
            request_id='req-rel-2',
            allocation_ref=b2.allocation,
            reason='release-b2',
            now=55,
        )
        b4_low_gen = self._binding(alloc_id='alloc-4', lease_id='lease-4', hb_id='hb-4', gen=2, token='fence-4')
        with self.assertRaisesRegex(ValueError, 'lease-generation-regression'):
            self.store.allocate_workspace_lease(
                request_id='req-alloc-4-low',
                workspace=ws_rev2,
                lease_binding=b4_low_gen,
                boundary=self.boundary,
                allowed_scope_prefixes=('docs',),
                valid_from=60,
                expires_at=200,
                now=60,
            )

    def test_cold_restart_recovery_tamper_detection_and_init_false(self):
        b1 = self._binding()
        r_alloc = self.store.allocate_workspace_lease(
            request_id='req-a1',
            workspace=self.workspace,
            lease_binding=b1,
            boundary=self.boundary,
            allowed_scope_prefixes=('src',),
            valid_from=1,
            expires_at=100,
            now=5,
        )
        claim = self.store.verify_resource_scope_claim(
            allocation_ref=b1.allocation,
            lease_binding=b1,
            boundary=self.boundary,
            claimed_resource_paths=('src/a.py',),
            now=6,
        )
        r_use = self.store.admit_single_lease_use(
            request_id='req-u1',
            use_ref=_r(merge.RESOURCE, merge.USE, 'use-1'),
            allocation_ref=b1.allocation,
            lease_binding=b1,
            boundary=self.boundary,
            work_order=self.wo1,
            originating_run=self.holder1,
            assignment_ref=self.assign1,
            claimed_resource_paths=('src/a.py',),
            now=7,
        )

        # Cold restart recovery succeeds
        reopened = wls.WorkspaceLeaseStore(self.db_path)
        recovered = reopened.recover()
        self.assertEqual(recovered['event_count'], 2)
        self.assertEqual(len(recovered['allocations']), 1)
        self.assertEqual(len(recovered['uses']), 1)

        # init=False negative maturity flags on all records
        for obj in (r_alloc, r_alloc.entity, claim, r_use, r_use.entity):
            self.assertFalse(obj.bp01_mutated)
            self.assertFalse(obj.context_merged)
            self.assertFalse(obj.billing_settled)
            self.assertFalse(obj.cleanup_settled)
            with self.assertRaises((ValueError, TypeError)):
                replace(obj, context_merged=True)

        # On-disk SQLite tamper (digest mismatch AND malformed payload with recomputed digest, P3-1) fails closed
        conn = sqlite3.connect(str(self.db_path))
        try:
            bad_payload = '{"broken":true}'
            bad_digest = wls.sha256_digest(wls.canonical_json({
                'format': wls.LEASE_STORE_FORMAT,
                'request_id': 'req-a1',
                'kind': 'allocate',
                'payload': {'broken': True},
            }))
            conn.execute(
                'UPDATE workspace_lease_events SET payload_json = ?, event_digest = ? WHERE seq = 1',
                (bad_payload, bad_digest),
            )
            conn.commit()
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'lease-store-corrupted'):
            reopened.recover()


if __name__ == '__main__':
    unittest.main()
