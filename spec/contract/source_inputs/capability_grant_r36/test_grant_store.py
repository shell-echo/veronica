from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.test_model import ref
from technical_accounting_r36 import common as acc

from . import grant_store as gs


def seal(record):
    return pred_fixture.seal(record, gs.grant_digest)


class TwoTierGrantStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'grant.sqlite3'
        self.scope = ref('BP03 Grant Domain', 'grant-domain-1')
        self.authority = ref(gs.GRANT_OWNER, 'bp03-grant-authority')
        self.proj_authority = ref(gs.COMMERCIAL_PROJECTION_OWNER, 'bp03-commercial-proj')
        self.commercial_issuer = ref('BusinessApplication Authority', 'ba-commercial-1')
        self.actor = ref('Operation Actor Authority', 'actor-1')
        self.lineage_ref = ref(acc.LINEAGE_OWNER, 'lineage-cut-1')
        self.lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.comm_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1', 'tgt-2'), 10, 10, 80)
        self.wo_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 8, 15, 70)
        self.root_bounds = gs.GrantBounds(('cap-a',), ('op-read', 'op-write'), ('tgt-1',), 5, 18, 60)
        self.child_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 2, 20, 50)
        self.keys = {}
        self.store = self.open_store(create=True)

    def open_store(self, *, create=False):
        return gs.TwoTierGrantStore(
            self.path, scope=self.scope, authority=self.authority,
            work_order_identity='wo-1', lineage=self.lineage, create=create,
        )

    def snapshot(self, *, identity='snap-1', bounds=None, status='active', now=20, expires=60, lineage=None):
        return seal(gs.CommercialGrantSnapshot(
            ref(gs.COMMERCIAL_PROJECTION_OWNER, identity), self.proj_authority, self.commercial_issuer,
            self.lineage if lineage is None else lineage,
            self.comm_bounds if bounds is None else bounds, status, now, expires,
        ))

    def frame(self, *, execution, artifact, artifact_class, issuer, purpose, reader=None, now=20):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(self.authority, self.scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref(gs.GRANT_OWNER, 'bp03-policy')
        proof.reader = self.authority if reader is None else reader
        proof.lineage = self.lineage_ref
        proof.secrets, proof.store_by_class = {}, {}

        def policy_for(kind, signer):
            db = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(db.close)
            tag_id = f"{execution.digest.split(':')[1][:10]}-{artifact.digest.split(':')[1][:10]}"
            identity = f'{kind}-{execution.identity}-{tag_id}-policy'
            key = ref('Fixture Key Custodian', f'{kind}-{execution.identity}-{tag_id}-key')
            proof.secrets[key] = bytes([(len(self.keys) % 200) + 1]) * 32
            from evidence_trust_r36.model import TrustPolicy
            from evidence_trust_r36.policy_store import Change, PolicyStore
            policy = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity), kind, purpose, signer, 'fixture-hmac-sha256',
                key, ref('Fixture Key Custodian', f'{kind}-{execution.identity}-{tag_id}-ver'), proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 90,
            )
            store = PolicyStore(db, identity=identity, artifact_class=kind, authority=proof.authority, create=True)
            change = Change('issue', 'issue', policy, None, 10, proof.authority,
                            ref('Fixture Authorization', 'issue'), proof.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            return policy, store, checkpoint

        proof.policy_for = policy_for
        frame = proof.frame(artifact_class, artifact, execution, issuer)
        request = replace(frame.request, purpose=purpose,
                          reference=ref(frame.request.reference.owner, f'{artifact_class}-{execution.identity}-read'))
        handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 2,
                           reference=ref(frame.handling.reference.owner, f'{artifact_class}-{execution.identity}-h'))
        authorization = replace(
            frame.authorization, request=request, handling=handling.reference, observed_at=now, expires_at=now + 2,
            reference=ref(frame.authorization.reference.owner, f'{artifact_class}-{execution.identity}-a'),
        )
        cut = replace(frame.cut, observed_at=now, expires_at=now + 2)
        self.keys[(frame.policy.scope, frame.policy.key)] = proof.secrets[frame.policy.key]
        return replace(frame, request=request, cut=cut, handling=handling, selected_handling=handling,
                       authorization=authorization, selected_authorization=authorization)

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def gov_args(self, cmd, *, purpose, now, snapshot=None, lineage=None):
        lin = self.lineage if lineage is None else lineage
        auth = seal(gs.GrantGovernanceAuthorization(
            ref(gs.GRANT_OWNER, 'gov-' + cmd.request), self.authority, cmd.reference, lin, now, now + 2, 'allowed',
        ))
        auth_frame = self.frame(
            execution=cmd.reference, artifact=auth.reference,
            artifact_class='grant-authorization', issuer=auth.issuer, purpose=purpose, now=now,
        )
        out = dict(
            selected=cmd, observed=cmd, authorization=auth, auth_frame=auth_frame,
            lineage_ref=self.lineage_ref, now=now, verify=self.verify,
        )
        if snapshot is not None:
            out['commercial_snapshot'] = snapshot
        return out

    def test_two_tier_issuance_narrowing_revocation_ancestor_cut_and_recovery(self):
        snap = self.snapshot(now=20, expires=60)
        wo_cmd = seal(gs.IssueWorkOrderGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-wo'), self.scope, self.authority, self.lineage,
            'wo-1', 'g-wo-1', snap.reference, self.actor, ref('BP01 Proposal', 'prop-wo'),
            self.wo_bounds, 'issue-wo', 'req-wo', 20,
        ))
        r_wo = self.store.issue_work_order_grant(**self.gov_args(
            wo_cmd, purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
        ))
        self.assertEqual((r_wo.grant.kind, r_wo.grant.status), ('WorkOrderCapabilityGrant', 'active'))
        self.assertFalse(r_wo.execution_created or r_wo.operation_dispatched or r_wo.capacity_reserved
                         or r_wo.credential_minted or r_wo.commercial_fact_mutated)

        # Issue root Run grant and two independent sibling child Run grants.
        root_cmd = seal(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-root'), self.scope, self.authority, self.lineage,
            'wo-1', 'run-root', 'root', None, 'g-root', snap.reference, r_wo.grant.reference, None,
            self.actor, ref('BP01 Proposal', 'prop-root'), self.root_bounds, 'issue-root', 'req-root', 21,
        ))
        r_root = self.store.issue_run_grant(**self.gov_args(
            root_cmd, purpose=gs.ISSUE_RUN_PURPOSE, now=21, snapshot=snap,
        ))
        ch1_cmd = seal(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-ch1'), self.scope, self.authority, self.lineage,
            'wo-1', 'run-ch1', 'child', 'run-root', 'g-ch1', snap.reference, r_wo.grant.reference,
            r_root.grant.reference, self.actor, ref('BP01 Proposal', 'prop-ch1'),
            self.child_bounds, 'issue-ch1', 'req-ch1', 22,
        ))
        r_ch1 = self.store.issue_run_grant(**self.gov_args(
            ch1_cmd, purpose=gs.ISSUE_RUN_PURPOSE, now=22, snapshot=snap,
        ))
        ch2_cmd = seal(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-ch2'), self.scope, self.authority, self.lineage,
            'wo-1', 'run-ch2', 'child', 'run-root', 'g-ch2', snap.reference, r_wo.grant.reference,
            r_root.grant.reference, self.actor, ref('BP01 Proposal', 'prop-ch2'),
            self.child_bounds, 'issue-ch2', 'req-ch2', 22,
        ))
        r_ch2 = self.store.issue_run_grant(**self.gov_args(
            ch2_cmd, purpose=gs.ISSUE_RUN_PURPOSE, now=22, snapshot=snap,
        ))
        self.assertEqual(r_ch1.grant.ancestor_chain, (r_root.grant.reference, r_wo.grant.reference))
        self.assertEqual(r_ch2.grant.ancestor_chain, (r_root.grant.reference, r_wo.grant.reference))

        # Protected read_current_consumable succeeds while all ancestors & commercial snapshot are active.
        reader = ref('BP01 Consumer', 'consumer-1')
        ch1_frame = self.frame(
            execution=r_ch1.grant.reference, artifact=r_ch1.grant.reference,
            artifact_class='grant-current-agent_run', issuer=self.authority,
            purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=23,
        )
        got, anc = self.open_store().read_current_consumable(
            target_kind='agent_run', target_identity='run-ch1', expected=r_ch1.grant.reference,
            commercial_snapshot=snap, frame=ch1_frame, reader=reader, lineage_ref=self.lineage_ref,
            now=23, verify=self.verify,
        )
        self.assertEqual((got, anc), (r_ch1.grant, (r_root.grant.reference, r_wo.grant.reference)))

        # Narrowing root blocks consuming ch1 under old parent revision (grant-ancestor-drifted),
        # until ch1 itself is narrowed to bind the new parent revision!
        tight_root = replace(self.root_bounds, max_uses=3)
        n_root = seal(gs.NarrowGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-n-root'), self.scope, self.authority, self.lineage,
            'wo-1', 'agent_run', 'run-root', r_root.grant.reference, (r_wo.grant.reference,),
            snap.reference, tight_root, 'narrow-root', 'req-n-root', 24,
        ))
        r_nroot = self.store.narrow_grant(**self.gov_args(n_root, purpose=gs.NARROW_PURPOSE, now=24, snapshot=snap))
        ch1_frame2 = self.frame(
            execution=r_ch1.grant.reference, artifact=r_ch1.grant.reference,
            artifact_class='grant-current-agent_run', issuer=self.authority,
            purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=25,
        )
        with self.assertRaisesRegex(ValueError, 'grant-ancestor-drifted'):
            self.open_store().read_current_consumable(
                target_kind='agent_run', target_identity='run-ch1', expected=r_ch1.grant.reference,
                commercial_snapshot=snap, frame=ch1_frame2, reader=reader, lineage_ref=self.lineage_ref,
                now=25, verify=self.verify,
            )

        # Revoking root blocks consuming ch2 without rewriting ch2's history, while historical recover still works.
        rev_root = seal(gs.RevokeGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-rev-root'), self.scope, self.authority, self.lineage,
            'wo-1', 'agent_run', 'run-root', r_nroot.grant.reference, 'revoke-root', 'req-rev-root', 25,
        ))
        r_rev = self.store.revoke_grant(**self.gov_args(rev_root, purpose=gs.REVOKE_PURPOSE, now=25))
        self.assertEqual(r_rev.grant.status, 'revoked')
        ch2_frame = self.frame(
            execution=r_ch2.grant.reference, artifact=r_ch2.grant.reference,
            artifact_class='grant-current-agent_run', issuer=self.authority,
            purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=26,
        )
        with self.assertRaisesRegex(ValueError, 'grant-ancestor-revoked'):
            self.open_store().read_current_consumable(
                target_kind='agent_run', target_identity='run-ch2', expected=r_ch2.grant.reference,
                commercial_snapshot=snap, frame=ch2_frame, reader=reader, lineage_ref=self.lineage_ref,
                now=26, verify=self.verify,
            )
        rec_frame = self.frame(
            execution=ch2_cmd.reference, artifact=r_ch2.reference,
            artifact_class='grant-history-receipt', issuer=self.authority,
            purpose=gs.READ_HISTORY_PURPOSE, reader=reader, now=26,
        )
        self.assertEqual(
            self.open_store().recover(command=ch2_cmd, expected=r_ch2.reference, frame=rec_frame,
                                      reader=reader, lineage_ref=self.lineage_ref, now=26, verify=self.verify),
            replace(r_ch2, historical=True),
        )

    def test_widening_commercial_invalid_concurrency_replay_rollback_and_extra_table(self):
        snap = self.snapshot(now=20, expires=60)
        # Widening beyond commercial snapshot fails closed.
        wide_bounds = replace(self.wo_bounds, max_uses=11)
        with self.assertRaisesRegex(ValueError, 'grant-widening-forbidden'):
            self.store.issue_work_order_grant(**self.gov_args(
                seal(gs.IssueWorkOrderGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-wide'), self.scope, self.authority, self.lineage,
                    'wo-1', 'g-wide', snap.reference, self.actor, ref('BP01 Proposal', 'p-w'),
                    wide_bounds, 'wide', 'req-wide', 20,
                )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
            ))

        # Revoked commercial snapshot fails closed.
        rev_snap = self.snapshot(identity='snap-rev', status='revoked', now=20, expires=60)
        with self.assertRaisesRegex(ValueError, 'grant-commercial-source-invalid'):
            self.store.issue_work_order_grant(**self.gov_args(
                seal(gs.IssueWorkOrderGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-rs'), self.scope, self.authority, self.lineage,
                    'wo-1', 'g-rs', rev_snap.reference, self.actor, ref('BP01 Proposal', 'p-rs'),
                    self.wo_bounds, 'rev-snap', 'req-rs', 20,
                )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=rev_snap,
            ))

        # Issue WO + root, then test idempotent replay + conflicting replay.
        wo_cmd = seal(gs.IssueWorkOrderGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-wo2'), self.scope, self.authority, self.lineage,
            'wo-1', 'g-wo2', snap.reference, self.actor, ref('BP01 Proposal', 'p-wo2'),
            self.wo_bounds, 'ok', 'req-wo2', 20,
        ))
        wo_args = self.gov_args(wo_cmd, purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap)
        r_wo = self.store.issue_work_order_grant(**wo_args)
        self.assertEqual(self.store.issue_work_order_grant(**wo_args), replace(r_wo, historical=True))
        conf_wo = seal(replace(wo_cmd, reference=ref(gs.GRANT_OWNER, 'cmd-wo2-c'), reason='other'))
        with self.assertRaisesRegex(ValueError, 'grant-request-conflict'):
            self.store.issue_work_order_grant(**self.gov_args(
                conf_wo, purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
            ))

        root_cmd = seal(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-r2'), self.scope, self.authority, self.lineage,
            'wo-1', 'run-root', 'root', None, 'g-r2', snap.reference, r_wo.grant.reference, None,
            self.actor, ref('BP01 Proposal', 'p-r2'), self.root_bounds, 'ok', 'req-r2', 21,
        ))
        r_root = self.store.issue_run_grant(**self.gov_args(
            root_cmd, purpose=gs.ISSUE_RUN_PURPOSE, now=21, snapshot=snap,
        ))

        # Concurrent parent revoke vs child derivation under same BP03 grant key:
        # if revoke wins, child fails; if child wins, both commit cleanly and child is later blocked on consumption.
        barrier = Barrier(2, timeout=5)

        def worker(action):
            local = TwoTierGrantStoreTest()
            local.setUp()
            try:
                local.path = self.path
                local.store = local.open_store()
                if action == 'revoke':
                    cmd = seal(gs.RevokeGrantCommand(
                        ref(gs.GRANT_OWNER, 'cmd-race-rev'), local.scope, local.authority, local.lineage,
                        'wo-1', 'agent_run', 'run-root', r_root.grant.reference, 'race-rev', 'req-race-rev', 22,
                    ))
                    args = local.gov_args(cmd, purpose=gs.REVOKE_PURPOSE, now=22)
                    barrier.wait()
                    try:
                        return local.store.revoke_grant(**args).kind
                    except ValueError as err:
                        return str(err)
                else:
                    cmd = seal(gs.IssueRunGrantCommand(
                        ref(gs.GRANT_OWNER, 'cmd-race-ch'), local.scope, local.authority, local.lineage,
                        'wo-1', 'run-race-ch', 'child', 'run-root', 'g-race-ch', snap.reference,
                        r_wo.grant.reference, r_root.grant.reference, local.actor,
                        ref('BP01 Proposal', 'p-rc'), local.child_bounds, 'race-ch', 'req-race-ch', 22,
                    ))
                    args = local.gov_args(cmd, purpose=gs.ISSUE_RUN_PURPOSE, now=22, snapshot=snap)
                    barrier.wait()
                    try:
                        return local.store.issue_run_grant(**args).kind
                    except ValueError as err:
                        return str(err)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(worker, ('revoke', 'child')))
        self.assertIn('grant-revoked', outcomes)
        self.assertTrue(
            outcomes[1] in ('agent-run-grant-issued', 'grant-parent-stale-or-missing'),
            f'unexpected race outcomes: {outcomes}',
        )
        if outcomes[1] == 'agent-run-grant-issued':
            with gs.open_sqlite_tx(self.path.resolve().as_uri(), reason_prefix='grant') as db:
                _, _, slots, _, _, _, _ = self.open_store()._history(db)
            ch_grant = slots['run-race-ch']
            reader = ref('BP01 Consumer', 'race-reader')
            ch_frame = self.frame(
                execution=ch_grant.reference, artifact=ch_grant.reference,
                artifact_class='grant-current-agent_run', issuer=self.authority,
                purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=23,
            )
            with self.assertRaisesRegex(ValueError, 'grant-ancestor-revoked'):
                self.open_store().read_current_consumable(
                    target_kind='agent_run', target_identity='run-race-ch', expected=ch_grant.reference,
                    commercial_snapshot=snap, frame=ch_frame, reader=reader, lineage_ref=self.lineage_ref,
                    now=23, verify=self.verify,
                )

        # Outbox trigger fault rolls back transaction; extra table fails closed on reopen.
        with closing(sqlite3.connect(self.path)) as db, db:
            before = db.execute('SELECT count(*) FROM events').fetchone()[0]
            db.execute(f"""CREATE TRIGGER fail_g_outbox AFTER INSERT ON outbox
                           WHEN NEW.sequence = {before + 1} BEGIN SELECT RAISE(ABORT, 'g-outbox-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'g-outbox-fault'):
            self.store.revoke_grant(**self.gov_args(
                seal(gs.RevokeGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-rev-wo'), self.scope, self.authority, self.lineage,
                    'wo-1', 'work_order', 'wo-1', r_wo.grant.reference, 'fault', 'req-rev-wo', 23,
                )), purpose=gs.REVOKE_PURPOSE, now=23,
            ))
        with closing(sqlite3.connect(self.path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone()[0], before)
            db.execute('DROP TRIGGER fail_g_outbox')
            db.execute('CREATE TABLE rogue_g (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'grant-store-tables'):
            self.open_store()

    def test_negative_guards_empty_wildcard_lineage_expiry_revoked_immutable_and_reads(self):
        snap = self.snapshot(now=20, expires=60)
        # Empty dimension (no wildcard) fails closed.
        empty_bounds = replace(self.wo_bounds, capabilities=())
        with self.assertRaisesRegex(ValueError, 'grant-command-selection'):
            self.store.issue_work_order_grant(**self.gov_args(
                seal(gs.IssueWorkOrderGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-empty'), self.scope, self.authority, self.lineage,
                    'wo-1', 'g-empty', snap.reference, self.actor, ref('BP01 Proposal', 'p-e'),
                    empty_bounds, 'empty', 'req-empty', 20,
                )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
            ))

        # Cross-lineage fails closed on commercial snapshot AND directly on command scope.
        other_lin = replace(self.lineage, principal=ref(acc.LINEAGE_OWNER, 'principal-other'))
        other_snap = self.snapshot(identity='snap-other', now=20, expires=60, lineage=other_lin)
        with self.assertRaisesRegex(ValueError, 'grant-commercial-source-invalid'):
            self.store.issue_work_order_grant(**self.gov_args(
                seal(gs.IssueWorkOrderGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-xlin'), self.scope, self.authority, other_lin,
                    'wo-1', 'g-xlin', other_snap.reference, self.actor, ref('BP01 Proposal', 'p-x'),
                    self.wo_bounds, 'xlin', 'req-xlin', 20,
                )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=other_snap, lineage=other_lin,
            ))
        with self.assertRaisesRegex(ValueError, 'grant-lineage-mismatch'):
            self.store.revoke_grant(**self.gov_args(
                seal(gs.RevokeGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-xlin-rev'), self.scope, self.authority, other_lin,
                    'wo-1', 'work_order', 'wo-1', ref(gs.GRANT_OWNER, 'g-any'), 'xlin', 'req-xlin-rev', 20,
                )), purpose=gs.REVOKE_PURPOSE, now=20, lineage=other_lin,
            ))

        # Issue WO grant, verify expiry, revoked commercial snapshot, invalid snapshot=None,
        # and unauthorized read/recover guards.
        wo_cmd = seal(gs.IssueWorkOrderGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-wo3'), self.scope, self.authority, self.lineage,
            'wo-1', 'g-wo3', snap.reference, self.actor, ref('BP01 Proposal', 'p-wo3'),
            self.wo_bounds, 'ok', 'req-wo3', 20,
        ))
        r_wo = self.store.issue_work_order_grant(**self.gov_args(
            wo_cmd, purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
        ))
        reader = ref('BP01 Consumer', 'consumer-3')
        other_reader = ref('BP01 Consumer', 'other-consumer')
        rd_frame = self.frame(
            execution=r_wo.grant.reference, artifact=r_wo.grant.reference,
            artifact_class='grant-current-work_order', issuer=self.authority,
            purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=25,
        )
        with self.assertRaisesRegex(ValueError, 'grant-read-proof'):
            self.store.read_current_consumable(
                target_kind='work_order', target_identity='wo-1', expected=r_wo.grant.reference,
                commercial_snapshot=snap, frame=rd_frame, reader=other_reader, lineage_ref=self.lineage_ref,
                now=25, verify=self.verify,
            )
        with self.assertRaisesRegex(ValueError, 'grant-commercial-source-invalid'):
            self.store.read_current_consumable(
                target_kind='work_order', target_identity='wo-1', expected=r_wo.grant.reference,
                commercial_snapshot=None, frame=rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                now=25, verify=self.verify,
            )
        rev_snap = self.snapshot(identity='snap-rev3', status='revoked', now=25, expires=60)
        with self.assertRaisesRegex(ValueError, 'grant-commercial-source-invalid'):
            self.store.read_current_consumable(
                target_kind='work_order', target_identity='wo-1', expected=r_wo.grant.reference,
                commercial_snapshot=rev_snap, frame=rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                now=25, verify=self.verify,
            )
        # P2-1: unrelated active commercial snapshot identity cannot substitute for bound snapshot.
        other_snap_id = self.snapshot(identity='snap-unrelated', now=25, expires=60)
        with self.assertRaisesRegex(ValueError, 'grant-commercial-source-invalid'):
            self.store.read_current_consumable(
                target_kind='work_order', target_identity='wo-1', expected=r_wo.grant.reference,
                commercial_snapshot=other_snap_id, frame=rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                now=25, verify=self.verify,
            )
        # P1-2: cross-WorkOrder target_identity on read_current_consumable fails closed.
        with self.assertRaisesRegex(ValueError, 'grant-read-selection'):
            self.store.read_current_consumable(
                target_kind='work_order', target_identity='wo-wrong-999', expected=r_wo.grant.reference,
                commercial_snapshot=snap, frame=rd_frame, reader=reader, lineage_ref=self.lineage_ref,
                now=25, verify=self.verify,
            )
        # P2-2: expired grant cannot be consumed or narrowed.
        exp_frame = self.frame(
            execution=r_wo.grant.reference, artifact=r_wo.grant.reference,
            artifact_class='grant-current-work_order', issuer=self.authority,
            purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=70,
        )
        late_same_snap = self.snapshot(identity='snap-1', now=65, expires=80)
        with self.assertRaisesRegex(ValueError, 'grant-expired'):
            self.store.read_current_consumable(
                target_kind='work_order', target_identity='wo-1', expected=r_wo.grant.reference,
                commercial_snapshot=late_same_snap,
                frame=exp_frame, reader=reader, lineage_ref=self.lineage_ref, now=70, verify=self.verify,
            )
        with self.assertRaisesRegex(ValueError, 'grant-expired'):
            self.store.narrow_grant(**self.gov_args(
                seal(gs.NarrowGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-n-exp'), self.scope, self.authority, self.lineage,
                    'wo-1', 'work_order', 'wo-1', r_wo.grant.reference, (), late_same_snap.reference,
                    replace(self.wo_bounds, max_uses=2), 'exp-narrow', 'req-n-exp', 70,
                )), purpose=gs.NARROW_PURPOSE, now=70, snapshot=late_same_snap,
            ))

        # Revoked grant cannot be narrowed or revoked again.
        r_rev = self.store.revoke_grant(**self.gov_args(
            seal(gs.RevokeGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-rev3'), self.scope, self.authority, self.lineage,
                'wo-1', 'work_order', 'wo-1', r_wo.grant.reference, 'rev', 'req-rev3', 26,
            )), purpose=gs.REVOKE_PURPOSE, now=26,
        ))
        with self.assertRaisesRegex(ValueError, 'grant-revoked-immutable'):
            self.store.narrow_grant(**self.gov_args(
                seal(gs.NarrowGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-n-after-rev'), self.scope, self.authority, self.lineage,
                    'wo-1', 'work_order', 'wo-1', r_rev.grant.reference, (), snap.reference,
                    replace(self.wo_bounds, max_uses=1), 'try-narrow', 'req-n-after-rev', 27,
                )), purpose=gs.NARROW_PURPOSE, now=27, snapshot=snap,
            ))
        with self.assertRaisesRegex(ValueError, 'grant-revoked-immutable'):
            self.store.revoke_grant(**self.gov_args(
                seal(gs.RevokeGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-rev3-again'), self.scope, self.authority, self.lineage,
                    'wo-1', 'work_order', 'wo-1', r_rev.grant.reference, 'rev2', 'req-rev3-again', 27,
                )), purpose=gs.REVOKE_PURPOSE, now=27,
            ))

    def test_intermediate_ancestor_drift_slot_guards_all_widening_and_replay_conflicts(self):
        snap = self.snapshot(now=20, expires=60)
        # P2-3: cmd.grant_identity == cmd.reference.identity fails closed.
        with self.assertRaisesRegex(ValueError, 'grant-identity-claimed'):
            self.store.issue_work_order_grant(**self.gov_args(
                seal(gs.IssueWorkOrderGrantCommand(
                    replace(ref(gs.GRANT_OWNER, 'same-id'), revision='2'), self.scope, self.authority, self.lineage,
                    'wo-1', 'same-id', snap.reference, self.actor, ref('BP01 Proposal', 'p-same'),
                    self.wo_bounds, 'same', 'req-same', 20,
                )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
            ))

        # All 6 widening dimensions + commercial statuses & freshness.
        for bad_b in (
            replace(self.wo_bounds, capabilities=('cap-a', 'cap-c')),
            replace(self.wo_bounds, operations=('op-read', 'op-delete')),
            replace(self.wo_bounds, targets=('tgt-1', 'tgt-3')),
            replace(self.wo_bounds, valid_from=5),
            replace(self.wo_bounds, valid_until=85),
        ):
            with self.assertRaisesRegex(ValueError, 'grant-widening-forbidden'):
                self.store.issue_work_order_grant(**self.gov_args(
                    seal(gs.IssueWorkOrderGrantCommand(
                        ref(gs.GRANT_OWNER, 'cmd-w-dim'), self.scope, self.authority, self.lineage,
                        'wo-1', 'g-w-dim', snap.reference, self.actor, ref('BP01 Proposal', 'p-wd'),
                        bad_b, 'wide', 'req-wd', 20,
                    )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
                ))
        for bad_st in ('expired', 'superseded', 'unavailable'):
            bad_s = self.snapshot(identity='snap-' + bad_st, status=bad_st, now=20, expires=60)
            with self.assertRaisesRegex(ValueError, 'grant-commercial-source-invalid'):
                self.store.issue_work_order_grant(**self.gov_args(
                    seal(gs.IssueWorkOrderGrantCommand(
                        ref(gs.GRANT_OWNER, 'cmd-st-' + bad_st), self.scope, self.authority, self.lineage,
                        'wo-1', 'g-st', bad_s.reference, self.actor, ref('BP01 Proposal', 'p-st'),
                        self.wo_bounds, 'st', 'req-st-' + bad_st, 20,
                    )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=bad_s,
                ))

        # Issue wo_rev1 -> root_rev1, verify slot guards (duplicate WO, duplicate root).
        wo_cmd = seal(gs.IssueWorkOrderGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-wo4'), self.scope, self.authority, self.lineage,
            'wo-1', 'g-wo4', snap.reference, self.actor, ref('BP01 Proposal', 'p-wo4'),
            self.wo_bounds, 'ok', 'req-wo4', 20,
        ))
        wo_args = self.gov_args(wo_cmd, purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap)
        r_wo1 = self.store.issue_work_order_grant(**wo_args)
        # Replay with different authorization fails closed.
        diff_auth = seal(replace(wo_args['authorization'], reference=ref(gs.GRANT_OWNER, 'gov-diff')))
        diff_frame = self.frame(
            execution=wo_cmd.reference, artifact=diff_auth.reference,
            artifact_class='grant-authorization', issuer=diff_auth.issuer,
            purpose=gs.ISSUE_WO_PURPOSE, now=20,
        )
        with self.assertRaisesRegex(ValueError, 'grant-request-conflict'):
            self.store.issue_work_order_grant(**{**wo_args, 'authorization': diff_auth, 'auth_frame': diff_frame})
        # Duplicate WO slot fails closed.
        with self.assertRaisesRegex(ValueError, 'grant-slot-occupied'):
            self.store.issue_work_order_grant(**self.gov_args(
                seal(gs.IssueWorkOrderGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-wo4-dup'), self.scope, self.authority, self.lineage,
                    'wo-1', 'g-wo4-dup', snap.reference, self.actor, ref('BP01 Proposal', 'p-wo4d'),
                    self.wo_bounds, 'dup', 'req-wo4-dup', 20,
                )), purpose=gs.ISSUE_WO_PURPOSE, now=20, snapshot=snap,
            ))

        r_root1 = self.store.issue_run_grant(**self.gov_args(
            seal(gs.IssueRunGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-r4'), self.scope, self.authority, self.lineage,
                'wo-1', 'run-root', 'root', None, 'g-r4', snap.reference, r_wo1.grant.reference, None,
                self.actor, ref('BP01 Proposal', 'p-r4'), self.root_bounds, 'ok', 'req-r4', 21,
            )), purpose=gs.ISSUE_RUN_PURPOSE, now=21, snapshot=snap,
        ))
        with self.assertRaisesRegex(ValueError, 'grant-root-slot-occupied'):
            self.store.issue_run_grant(**self.gov_args(
                seal(gs.IssueRunGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-r4-dup'), self.scope, self.authority, self.lineage,
                    'wo-1', 'run-root-2', 'root', None, 'g-r4-dup', snap.reference, r_wo1.grant.reference, None,
                    self.actor, ref('BP01 Proposal', 'p-r4d'), self.root_bounds, 'dup', 'req-r4-dup', 21,
                )), purpose=gs.ISSUE_RUN_PURPOSE, now=21, snapshot=snap,
            ))

        # P1-1: narrow wo_rev1 -> wo_rev2; root_rev1 is now drifted -> spawning child from root_rev1 MUST fail!
        r_wo2 = self.store.narrow_grant(**self.gov_args(
            seal(gs.NarrowGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-n-wo4'), self.scope, self.authority, self.lineage,
                'wo-1', 'work_order', 'wo-1', r_wo1.grant.reference, (), snap.reference,
                replace(self.wo_bounds, max_uses=6), 'narrow-wo', 'req-n-wo4', 22,
            )), purpose=gs.NARROW_PURPOSE, now=22, snapshot=snap,
        ))
        with self.assertRaisesRegex(ValueError, 'grant-ancestor-drifted'):
            self.store.issue_run_grant(**self.gov_args(
                seal(gs.IssueRunGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-ch-drift'), self.scope, self.authority, self.lineage,
                    'wo-1', 'run-ch-drift', 'child', 'run-root', 'g-ch-drift', snap.reference,
                    r_wo2.grant.reference, r_root1.grant.reference, self.actor,
                    ref('BP01 Proposal', 'p-chd'), self.child_bounds, 'drift', 'req-ch-drift', 23,
                )), purpose=gs.ISSUE_RUN_PURPOSE, now=23, snapshot=snap,
            ))

        # Narrow root with stale expected_ancestor_chain=(wo_rev1,) fails; with (wo_rev2,) succeeds & allows child!
        with self.assertRaisesRegex(ValueError, 'grant-parent-stale-or-missing'):
            self.store.narrow_grant(**self.gov_args(
                seal(gs.NarrowGrantCommand(
                    ref(gs.GRANT_OWNER, 'cmd-nr-stale'), self.scope, self.authority, self.lineage,
                    'wo-1', 'agent_run', 'run-root', r_root1.grant.reference, (r_wo1.grant.reference,),
                    snap.reference, replace(self.root_bounds, max_uses=4), 'stale', 'req-nr-stale', 23,
                )), purpose=gs.NARROW_PURPOSE, now=23, snapshot=snap,
            ))
        r_root2 = self.store.narrow_grant(**self.gov_args(
            seal(gs.NarrowGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-nr-ok'), self.scope, self.authority, self.lineage,
                'wo-1', 'agent_run', 'run-root', r_root1.grant.reference, (r_wo2.grant.reference,),
                snap.reference, replace(self.root_bounds, max_uses=4), 'rebind', 'req-nr-ok', 23,
            )), purpose=gs.NARROW_PURPOSE, now=23, snapshot=snap,
        ))
        r_ch = self.store.issue_run_grant(**self.gov_args(
            seal(gs.IssueRunGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-ch-ok'), self.scope, self.authority, self.lineage,
                'wo-1', 'run-ch-ok', 'child', 'run-root', 'g-ch-ok', snap.reference,
                r_wo2.grant.reference, r_root2.grant.reference, self.actor,
                ref('BP01 Proposal', 'p-cho'), self.child_bounds, 'ok', 'req-ch-ok', 24,
            )), purpose=gs.ISSUE_RUN_PURPOSE, now=24, snapshot=snap,
        ))
        reader = ref('BP01 Consumer', 'consumer-4')
        ch_frame = self.frame(
            execution=r_ch.grant.reference, artifact=r_ch.grant.reference,
            artifact_class='grant-current-agent_run', issuer=self.authority,
            purpose=gs.READ_CURRENT_PURPOSE, reader=reader, now=25,
        )
        got, anc = self.open_store().read_current_consumable(
            target_kind='agent_run', target_identity='run-ch-ok', expected=r_ch.grant.reference,
            commercial_snapshot=snap, frame=ch_frame, reader=reader, lineage_ref=self.lineage_ref,
            now=25, verify=self.verify,
        )
        self.assertEqual((got, anc), (r_ch.grant, (r_root2.grant.reference, r_wo2.grant.reference)))


if __name__ == '__main__':
    unittest.main()
