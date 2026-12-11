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

from . import cleanup_store as cl


def seal_lc(record):
    return pred_fixture.seal(record, cl.lifecycle_digest)


def seal_dp(record):
    return pred_fixture.seal(record, cl.dispatch_digest)


class ResourceCleanupStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.lc_path = self.root / 'lifecycle.sqlite3'
        self.dp_path = self.root / 'dispatch.sqlite3'

        self.scope = ref('Workspace Scope Authority', 'ws-scope-1')
        self.lc_auth = ref(cl.LIFECYCLE_OWNER, 'lifecycle-authority')
        self.dp_auth = ref(cl.DISPATCH_OWNER, 'dispatch-authority')
        self.bp03_issuer = ref(cl.BP03_AUTH_OWNER, 'bp03-cleanup-issuer')
        self.lineage_ref = ref(acc.LINEAGE_OWNER, 'lineage-cut-1')
        self.lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.route = cl.CleanupRoute(
            ref('BP02 Capability Registry', 'cap-cleanup-v1'),
            ref('BP02 Provider Registry', 'prov-binding-v1'),
            ref('BP02 Provider Registry', 'prov-config-v1'),
            ref('Protected Endpoint Registry', 'endpoint-sandbox-1'),
        )
        self.former_holder = ref('BP04 Holder Binding', 'holder-binding-old')
        self.cleanup_actor = ref('Cleanup Actor Registry', 'cleanup-actor-1')
        self.keys = {}

        self.lc_store = self.open_lc(create=True)
        self.dp_store = self.open_dp(create=True)

    def open_lc(self, *, create=False):
        return cl.ResourceLifecycleCleanupStore(
            self.lc_path, scope=self.scope, authority=self.lc_auth,
            resource_key='rkey-ws-1', lineage=self.lineage, create=create,
        )

    def open_dp(self, *, create=False):
        return cl.CleanupDispatchStore(
            self.dp_path, scope=self.scope, authority=self.dp_auth,
            lineage=self.lineage, create=create,
        )

    def frame(self, *, authority, execution, artifact, artifact_class, issuer, purpose, reader=None, now=20):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(authority, self.scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref(cl.BP03_AUTH_OWNER, 'bp03-policy')
        proof.reader = authority if reader is None else reader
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

    def auth_args(self, cmd, *, format_tag, authority, artifact_class, stage, purpose, now, lineage=None):
        lin = self.lineage if lineage is None else lineage
        auth = pred_fixture.seal(cl.CleanupAuthorization(
            ref(cl.BP03_AUTH_OWNER, 'auth-' + cmd.request), self.bp03_issuer,
            stage, cmd.reference, lin, now, now + 2, 'allowed',
        ), lambda r: acc.content_digest(r, format_tag))
        auth_frame = self.frame(
            authority=authority, execution=cmd.reference, artifact=auth.reference,
            artifact_class=artifact_class, issuer=auth.issuer, purpose=purpose, now=now,
        )
        return dict(
            selected=cmd, observed=cmd, authorization=auth, auth_frame=auth_frame,
            lineage_ref=self.lineage_ref, now=now, verify=self.verify,
        )

    def test_full_cleanup_pipeline_release_proof_and_scope_reuse(self):
        # 1. Negative cleanup lifecycle under stable resource_key.
        neg = seal_lc(cl.NegativeCleanupLifecycleCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-neg-1'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            ref('BP04 Allocation', 'alloc-1'), self.former_holder, 1, 'fence-tok-1', None,
            'orphan-cleanup', 'req-neg-1', 20,
        ))
        r_neg = self.lc_store.record_negative_lifecycle(**self.auth_args(
            neg, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='negative_lifecycle',
            purpose=cl.NEGATIVE_PURPOSE, now=20,
        ))
        self.assertEqual(r_neg.state.phase, 'cleanup_required')
        self.assertTrue(r_neg.state.orphan_obligation_open and r_neg.state.reuse_blocked)
        self.assertFalse(r_neg.workspace_content_mutated or r_neg.positive_lease_created
                         or r_neg.business_work_created or r_neg.former_holder_authority_granted
                         or r_neg.expected_absence_fabricated)

        # Former holder binding cannot act as cleanup actor.
        bad_bind = seal_lc(cl.IssueCleanupBindingCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-bind-bad'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-1', 'bind-bad', self.former_holder, self.route, 'cmd-digest-1',
            r_neg.state.head, 'former-holder-try', 'req-bind-bad', 21,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-former-holder-forbidden'):
            self.lc_store.issue_executor_binding(**self.auth_args(
                bad_bind, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cl.BINDING_PURPOSE, now=21,
            ))

        # 2. Separate local transaction: issue CleanupExecutorBinding (does not discharge orphan obligation).
        bind = seal_lc(cl.IssueCleanupBindingCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-bind-1'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-1', 'bind-1', self.cleanup_actor, self.route, 'cmd-digest-1',
            r_neg.state.head, 'bind-executor', 'req-bind-1', 21,
        ))
        r_bind = self.lc_store.issue_executor_binding(**self.auth_args(
            bind, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='binding_creation',
            purpose=cl.BINDING_PURPOSE, now=21,
        ))
        self.assertTrue(r_bind.state.orphan_obligation_open and r_bind.state.reuse_blocked)

        # 3. Separate local transaction: issue unique CleanupExecutionAdmission with distinct effect auth.
        adm = seal_lc(cl.IssueCleanupAdmissionCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-adm-1'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-1', 'adm-1', 'bind-1', r_bind.binding.reference, r_bind.state.head,
            'cmd-digest-1', 'admit-cleanup', 'req-adm-1', 22,
        ))
        adm_args = self.auth_args(
            adm, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='cleanup_effect',
            purpose=cl.ADMISSION_PURPOSE, now=22,
        )
        r_adm = self.lc_store.issue_cleanup_admission(**adm_args)
        # Exact replay returns historical record; second admission for same attempt fails closed.
        self.assertEqual(self.lc_store.issue_cleanup_admission(**adm_args), replace(r_adm, historical=True))
        adm2 = seal_lc(cl.IssueCleanupAdmissionCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-adm-2'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-1', 'adm-2', 'bind-1', r_bind.binding.reference, r_bind.state.head,
            'cmd-digest-1', 'second-try', 'req-adm-2', 22,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-attempt-already-admitted'):
            self.lc_store.issue_cleanup_admission(**self.auth_args(
                adm2, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='cleanup_effect',
                purpose=cl.ADMISSION_PURPOSE, now=22,
            ))

        # 4. Separate Dispatch Reliability store commits single pre-call claim in possibly_dispatched.
        dp_cmd = seal_dp(cl.CommitDispatchAttemptCommand(
            ref(cl.DISPATCH_OWNER, 'cmd-dp-1'), self.scope, self.dp_auth, self.lineage,
            'att-1', r_adm.admission.reference, r_bind.binding.reference,
            self.cleanup_actor, self.route, 'cmd-digest-1', 'req-dp-1', 23,
        ))
        dp_args = self.auth_args(
            dp_cmd, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_commit',
            purpose=cl.DISPATCH_COMMIT_PURPOSE, now=23,
        )
        r_dp = self.dp_store.commit_dispatch_attempt(**dp_args)
        self.assertEqual((r_dp.attempt.disposition, r_dp.attempt.endpoint_accepted, r_dp.attempt.physical_outcome),
                         ('possibly_dispatched', False, 'unknown'))
        # Replay returns historical; second attempt with different request fails closed.
        self.assertEqual(self.dp_store.commit_dispatch_attempt(**dp_args), replace(r_dp, historical=True))

        # Timeout and endpoint_accepted observations do NOT prove physical completion or non-dispatch.
        obs_to = seal_dp(cl.RecordDispatchObservationCommand(
            ref(cl.DISPATCH_OWNER, 'cmd-obs-to'), self.scope, self.dp_auth, self.lineage,
            'att-1', r_dp.attempt.reference, 'timeout', ref('Transport', 'tx-1'),
            ref('Evidence Store', 'raw-to'), 'req-obs-to', 24,
        ))
        r_to = self.dp_store.record_dispatch_observation(**self.auth_args(
            obs_to, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_observation',
            purpose=cl.DISPATCH_OBS_PURPOSE, now=24,
        ))
        self.assertEqual((r_to.attempt.disposition, r_to.attempt.physical_outcome), ('possibly_dispatched', 'unknown'))

        obs_ok = seal_dp(cl.RecordDispatchObservationCommand(
            ref(cl.DISPATCH_OWNER, 'cmd-obs-ok'), self.scope, self.dp_auth, self.lineage,
            'att-1', r_to.attempt.reference, 'physical_succeeded', ref('Protected Endpoint', 'ep-1'),
            ref('Evidence Store', 'raw-ok'), 'req-obs-ok', 25,
        ))
        r_obs_ok = self.dp_store.record_dispatch_observation(**self.auth_args(
            obs_ok, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_observation',
            purpose=cl.DISPATCH_OBS_PURPOSE, now=25,
        ))
        self.assertEqual(r_obs_ok.attempt.physical_outcome, 'succeeded')

        # 5. Insufficient release proof (partial endpoints or missing fence ack) blocks succeeded reconciliation!
        bad_rec = seal_lc(cl.ReconcileCleanupCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-rec-partial'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'adm-1', r_adm.admission.reference, r_obs_ok.reference, r_bind.state.head,
            'succeeded', True, False, False, 'succeeded', 'partial-ep', 'req-rec-partial', 26,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-insufficient-release-proof'):
            self.lc_store.reconcile_cleanup(**self.auth_args(
                bad_rec, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='reconciliation',
                purpose=cl.RECONCILE_PURPOSE, now=26,
            ))

        # Full proof discharges orphan obligation and enables scope reuse.
        rec_ok = seal_lc(cl.ReconcileCleanupCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-rec-ok'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'adm-1', r_adm.admission.reference, r_obs_ok.reference, r_bind.state.head,
            'succeeded', True, True, False, 'succeeded', 'full-proof', 'req-rec-ok', 26,
        ))
        r_rec = self.lc_store.reconcile_cleanup(**self.auth_args(
            rec_ok, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='reconciliation',
            purpose=cl.RECONCILE_PURPOSE, now=26,
        ))
        self.assertEqual(r_rec.state.phase, 'released_reusable')
        self.assertFalse(r_rec.state.orphan_obligation_open or r_rec.state.reuse_blocked)

        reuse = seal_lc(cl.AuthorizeScopeReuseCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-reuse-1'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            ref('BP04 Allocation', 'alloc-2'), r_rec.state.head, 'reuse-after-release', 'req-reuse-1', 27,
        ))
        r_reuse = self.lc_store.authorize_scope_reuse(**self.auth_args(
            reuse, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='reuse_authorization',
            purpose=cl.REUSE_PURPOSE, now=27,
        ))
        self.assertEqual(r_reuse.state.phase, 'reused')

        # Cold reopen + protected read_current and recover on both stores.
        reader = ref('Fixture Reader', 'cleanup-reader')
        lc_frame = self.frame(
            authority=self.lc_auth, execution=r_reuse.state.head, artifact=r_reuse.state.head,
            artifact_class='cleanup-lifecycle-current', issuer=self.lc_auth,
            purpose=cl.LIFECYCLE_READ_PURPOSE, reader=reader, now=28,
        )
        self.assertEqual(
            self.open_lc().read_current(expected=r_reuse.state.head, frame=lc_frame, reader=reader,
                                        lineage_ref=self.lineage_ref, now=28, verify=self.verify),
            r_reuse.state,
        )
        dp_frame = self.frame(
            authority=self.dp_auth, execution=r_obs_ok.attempt.reference, artifact=r_obs_ok.attempt.reference,
            artifact_class='cleanup-dispatch-current', issuer=self.dp_auth,
            purpose=cl.DISPATCH_READ_PURPOSE, reader=reader, now=28,
        )
        self.assertEqual(
            self.open_dp().read_current(expected=r_obs_ok.attempt.reference, frame=dp_frame, reader=reader,
                                        lineage_ref=self.lineage_ref, now=28, verify=self.verify),
            r_obs_ok.attempt,
        )

    def test_unknown_cleanup_blocks_reuse_and_concurrency_rollback_extra_table(self):
        neg = seal_lc(cl.NegativeCleanupLifecycleCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-n2'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            ref('BP04 Allocation', 'alloc-u'), self.former_holder, 1, 'fence-u', None,
            'orphan', 'req-n2', 20,
        ))
        r_neg = self.lc_store.record_negative_lifecycle(**self.auth_args(
            neg, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='negative_lifecycle',
            purpose=cl.NEGATIVE_PURPOSE, now=20,
        ))
        bind = seal_lc(cl.IssueCleanupBindingCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-b2'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-u', 'bind-u', self.cleanup_actor, self.route, 'cmd-du',
            r_neg.state.head, 'bind', 'req-b2', 21,
        ))
        r_bind = self.lc_store.issue_executor_binding(**self.auth_args(
            bind, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='binding_creation',
            purpose=cl.BINDING_PURPOSE, now=21,
        ))

        # Two concurrent admissions racing for the same cleanup_attempt_identity: at most one succeeds.
        barrier = Barrier(2, timeout=5)

        def race_admit(tag):
            local = ResourceCleanupStoreTest()
            local.setUp()
            try:
                local.lc_path = self.lc_path
                local.lc_store = local.open_lc()
                cmd = seal_lc(cl.IssueCleanupAdmissionCommand(
                    ref(cl.LIFECYCLE_OWNER, 'cmd-adm-' + tag), local.scope, local.lc_auth, 'rkey-ws-1',
                    local.lineage, 'att-u', 'adm-' + tag, 'bind-u', r_bind.binding.reference,
                    r_bind.state.head, 'cmd-du', 'race', 'req-adm-' + tag, 22,
                ))
                args = local.auth_args(
                    cmd, format_tag=cl.LIFECYCLE_FORMAT, authority=local.lc_auth,
                    artifact_class='cleanup-authorization', stage='cleanup_effect',
                    purpose=cl.ADMISSION_PURPOSE, now=22,
                )
                barrier.wait()
                try:
                    return local.lc_store.issue_cleanup_admission(**args).kind
                except ValueError as error:
                    return str(error)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = tuple(pool.map(race_admit, ('a', 'b')))
        self.assertCountEqual(outcomes, ('cleanup-execution-admission-issued', 'cleanup-attempt-already-admitted'))

        # Reconcile as unknown -> retains orphan obligation and strictly blocks scope reuse!
        reopened = self.open_lc()
        with cl.open_sqlite_tx(reopened._uri, reason_prefix='cleanup') as db:
            _, state, _, _, admissions, _, _, _, _, _ = reopened._history(db)
        won_adm = next(iter(admissions.values()))
        rec_unk = seal_lc(cl.ReconcileCleanupCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-rec-u'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            won_adm.identity, won_adm.reference, ref(cl.DISPATCH_OWNER, 'event-obs-unk'), state.head,
            'unknown', False, False, False, 'unknown', 'lost-response', 'req-rec-u', 23,
        ))
        r_unk = reopened.reconcile_cleanup(**self.auth_args(
            rec_unk, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='reconciliation',
            purpose=cl.RECONCILE_PURPOSE, now=23,
        ))
        self.assertEqual(r_unk.state.phase, 'cleanup_unknown')
        self.assertTrue(r_unk.state.orphan_obligation_open and r_unk.state.reuse_blocked)

        reuse_bad = seal_lc(cl.AuthorizeScopeReuseCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-reuse-u'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            ref('BP04 Allocation', 'alloc-bad'), r_unk.state.head, 'try-reuse', 'req-reuse-u', 24,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-unknown-blocks-reuse'):
            reopened.authorize_scope_reuse(**self.auth_args(
                reuse_bad, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='reuse_authorization',
                purpose=cl.REUSE_PURPOSE, now=24,
            ))

        # Outbox trigger failure rolls back transaction; extra table fails closed on reopen.
        with closing(sqlite3.connect(self.lc_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_cl_outbox AFTER INSERT ON outbox
                          WHEN NEW.sequence = 5 BEGIN SELECT RAISE(ABORT, 'outbox-fault'); END""")
        bind2 = seal_lc(cl.IssueCleanupBindingCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-b3'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-u2', 'bind-u2', self.cleanup_actor, self.route, 'cmd-du2',
            r_unk.state.head, 'retry-bind', 'req-b3', 25,
        ))
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'outbox-fault'):
            reopened.issue_executor_binding(**self.auth_args(
                bind2, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cl.BINDING_PURPOSE, now=25,
            ))
        with closing(sqlite3.connect(self.lc_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (4,))
            db.execute('DROP TRIGGER fail_cl_outbox')
            db.execute('CREATE TABLE rogue (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'cleanup-store-tables'):
            self.open_lc()

    def test_negative_guards_stage_separation_stale_binding_dispatch_and_recovery(self):
        # Cross-lineage rejected on both stores.
        other_lin = replace(self.lineage, tenant=ref(acc.LINEAGE_OWNER, 'tenant-other'))
        bad_neg = seal_lc(cl.NegativeCleanupLifecycleCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-xlin'), self.scope, self.lc_auth, 'rkey-ws-1', other_lin,
            ref('BP04 Allocation', 'alloc-x'), self.former_holder, 1, 'fence-x', None,
            'xlin', 'req-xlin', 20,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-lineage-mismatch'):
            self.lc_store.record_negative_lifecycle(**self.auth_args(
                bad_neg, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='negative_lifecycle',
                purpose=cl.NEGATIVE_PURPOSE, now=20, lineage=other_lin,
            ))
        bad_dp_lin = seal_dp(cl.CommitDispatchAttemptCommand(
            ref(cl.DISPATCH_OWNER, 'cmd-dp-xlin'), self.scope, self.dp_auth, other_lin,
            'att-x', ref(cl.LIFECYCLE_OWNER, 'adm-x'), ref(cl.LIFECYCLE_OWNER, 'bind-x'),
            self.cleanup_actor, self.route, 'cmd-dx', 'req-dp-xlin', 20,
        ))
        with self.assertRaisesRegex(ValueError, 'dispatch-lineage-mismatch'):
            self.dp_store.commit_dispatch_attempt(**self.auth_args(
                bad_dp_lin, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_commit',
                purpose=cl.DISPATCH_COMMIT_PURPOSE, now=20, lineage=other_lin,
            ))

        # P2-3: reserved 'lifecycle-head' identity cannot be claimed by a command.
        reserved_cmd = seal_lc(cl.NegativeCleanupLifecycleCommand(
            replace(ref(cl.LIFECYCLE_OWNER, 'lifecycle-head'), revision='2'),
            self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            ref('BP04 Allocation', 'alloc-res'), self.former_holder, 1, 'fence-res', None,
            'hijack', 'req-hijack', 20,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-identity-claimed'):
            self.lc_store.record_negative_lifecycle(**self.auth_args(
                reserved_cmd, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='negative_lifecycle',
                purpose=cl.NEGATIVE_PURPOSE, now=20,
            ))

        # Setup negative lifecycle + binding + admission.
        neg = seal_lc(cl.NegativeCleanupLifecycleCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-n3'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            ref('BP04 Allocation', 'alloc-3'), self.former_holder, 1, 'fence-3', None,
            'orphan', 'req-n3', 20,
        ))
        r_neg = self.lc_store.record_negative_lifecycle(**self.auth_args(
            neg, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='negative_lifecycle',
            purpose=cl.NEGATIVE_PURPOSE, now=20,
        ))
        bind = seal_lc(cl.IssueCleanupBindingCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-b3'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-3', 'bind-3', self.cleanup_actor, self.route, 'cmd-d3',
            r_neg.state.head, 'bind', 'req-b3', 21,
        ))
        r_bind = self.lc_store.issue_executor_binding(**self.auth_args(
            bind, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='binding_creation',
            purpose=cl.BINDING_PURPOSE, now=21,
        ))
        # P3-5: duplicate binding for same cleanup_attempt_identity and former holder with new revision fail closed.
        with self.assertRaisesRegex(ValueError, 'cleanup-attempt-already-bound'):
            self.lc_store.issue_executor_binding(**self.auth_args(
                seal_lc(cl.IssueCleanupBindingCommand(
                    ref(cl.LIFECYCLE_OWNER, 'cmd-b3-dup'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
                    'att-3', 'bind-3-dup', self.cleanup_actor, self.route, 'cmd-d3',
                    r_neg.state.head, 'dup-bind', 'req-b3-dup', 21,
                )), format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cl.BINDING_PURPOSE, now=21,
            ))
        with self.assertRaisesRegex(ValueError, 'cleanup-former-holder-forbidden'):
            self.lc_store.issue_executor_binding(**self.auth_args(
                seal_lc(cl.IssueCleanupBindingCommand(
                    ref(cl.LIFECYCLE_OWNER, 'cmd-b3-fh'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
                    'att-3-fh', 'bind-3-fh', replace(self.former_holder, revision='9'), self.route, 'cmd-d3',
                    r_neg.state.head, 'fh-rev', 'req-b3-fh', 21,
                )), format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cl.BINDING_PURPOSE, now=21,
            ))

        # Admission with wrong BP03 stage (binding_creation instead of cleanup_effect) fails closed.
        adm = seal_lc(cl.IssueCleanupAdmissionCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-a3'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-3', 'adm-3', 'bind-3', r_bind.binding.reference, r_bind.state.head,
            'cmd-d3', 'admit', 'req-a3', 22,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-authorization'):
            self.lc_store.issue_cleanup_admission(**self.auth_args(
                adm, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cl.ADMISSION_PURPOSE, now=22,
            ))

        r_adm = self.lc_store.issue_cleanup_admission(**self.auth_args(
            adm, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='cleanup_effect',
            purpose=cl.ADMISSION_PURPOSE, now=22,
        ))
        # Replay with conflicting payload on same request fails closed.
        conf_adm = seal_lc(replace(adm, reference=ref(cl.LIFECYCLE_OWNER, 'cmd-a3-conf'), reason='other'))
        with self.assertRaisesRegex(ValueError, 'cleanup-request-conflict'):
            self.lc_store.issue_cleanup_admission(**self.auth_args(
                conf_adm, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='cleanup_effect',
                purpose=cl.ADMISSION_PURPOSE, now=22,
            ))

        # Missing fence ack or conflicting effects block succeeded reconciliation; failed reconciliation blocks reuse.
        for fence_ack, conflict in ((False, False), (True, True)):
            bad_rec = seal_lc(cl.ReconcileCleanupCommand(
                ref(cl.LIFECYCLE_OWNER, f'cmd-rec-{fence_ack}-{conflict}'), self.scope, self.lc_auth,
                'rkey-ws-1', self.lineage, 'adm-3', r_adm.admission.reference,
                ref(cl.DISPATCH_OWNER, 'event-obs-3'), r_adm.state.head,
                'succeeded', fence_ack, True, conflict, 'succeeded', 'bad',
                f'req-rec-{fence_ack}-{conflict}', 23,
            ))
            with self.assertRaisesRegex(ValueError, 'cleanup-insufficient-release-proof'):
                self.lc_store.reconcile_cleanup(**self.auth_args(
                    bad_rec, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                    artifact_class='cleanup-authorization', stage='reconciliation',
                    purpose=cl.RECONCILE_PURPOSE, now=23,
                ))

        # P3-4: outcome='failed' requires physical_outcome=='failed' and no conflicting effects.
        with self.assertRaisesRegex(ValueError, 'cleanup-reconcile-outcome-mismatch'):
            self.lc_store.reconcile_cleanup(**self.auth_args(
                seal_lc(cl.ReconcileCleanupCommand(
                    ref(cl.LIFECYCLE_OWNER, 'cmd-rec-fbad'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
                    'adm-3', r_adm.admission.reference, ref(cl.DISPATCH_OWNER, 'event-obs-3'), r_adm.state.head,
                    'unknown', False, False, True, 'failed', 'mismatch', 'req-rec-fbad', 23,
                )), format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='reconciliation',
                purpose=cl.RECONCILE_PURPOSE, now=23,
            ))

        rec_fail = seal_lc(cl.ReconcileCleanupCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-rec-f'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'adm-3', r_adm.admission.reference, ref(cl.DISPATCH_OWNER, 'event-obs-3'), r_adm.state.head,
            'failed', False, False, False, 'failed', 'phys-fail', 'req-rec-f', 23,
        ))
        r_fail = self.lc_store.reconcile_cleanup(**self.auth_args(
            rec_fail, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
            artifact_class='cleanup-authorization', stage='reconciliation',
            purpose=cl.RECONCILE_PURPOSE, now=23,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-obligation-open'):
            self.lc_store.authorize_scope_reuse(**self.auth_args(
                seal_lc(cl.AuthorizeScopeReuseCommand(
                    ref(cl.LIFECYCLE_OWNER, 'cmd-reuse-f'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
                    ref('BP04 Allocation', 'alloc-f'), r_fail.state.head, 'try', 'req-reuse-f', 24,
                )), format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='reuse_authorization',
                purpose=cl.REUSE_PURPOSE, now=24,
            ))

        # Stale binding from earlier head cannot obtain new admission after lifecycle advanced.
        stale_adm = seal_lc(cl.IssueCleanupAdmissionCommand(
            ref(cl.LIFECYCLE_OWNER, 'cmd-a3-stale'), self.scope, self.lc_auth, 'rkey-ws-1', self.lineage,
            'att-3', 'adm-3-stale', 'bind-3', r_bind.binding.reference, r_fail.state.head,
            'cmd-d3', 'stale-bind', 'req-a3-stale', 24,
        ))
        with self.assertRaisesRegex(ValueError, 'cleanup-binding-stale'):
            self.lc_store.issue_cleanup_admission(**self.auth_args(
                stale_adm, format_tag=cl.LIFECYCLE_FORMAT, authority=self.lc_auth,
                artifact_class='cleanup-authorization', stage='cleanup_effect',
                purpose=cl.ADMISSION_PURPOSE, now=24,
            ))

        # Dispatch store: duplicate attempt claim fails; endpoint_accepted keeps physical_outcome unknown;
        # response_lost keeps possibly_dispatched; protected recover positive & negative.
        dp1 = seal_dp(cl.CommitDispatchAttemptCommand(
            ref(cl.DISPATCH_OWNER, 'cmd-dp3'), self.scope, self.dp_auth, self.lineage,
            'att-3', r_adm.admission.reference, r_bind.binding.reference,
            self.cleanup_actor, self.route, 'cmd-d3', 'req-dp3', 22,
        ))
        r_dp1 = self.dp_store.commit_dispatch_attempt(**self.auth_args(
            dp1, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_commit',
            purpose=cl.DISPATCH_COMMIT_PURPOSE, now=22,
        ))
        dp_dup = seal_dp(replace(dp1, reference=ref(cl.DISPATCH_OWNER, 'cmd-dp3-dup'), request='req-dp3-dup'))
        with self.assertRaisesRegex(ValueError, 'dispatch-attempt-claimed'):
            self.dp_store.commit_dispatch_attempt(**self.auth_args(
                dp_dup, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_commit',
                purpose=cl.DISPATCH_COMMIT_PURPOSE, now=22,
            ))
        # P2-1: changing cleanup_attempt_identity cannot bypass single dispatch claim for same admission_ref.
        dp_same_adm = seal_dp(replace(
            dp1, reference=ref(cl.DISPATCH_OWNER, 'cmd-dp3-same-adm'),
            cleanup_attempt_identity='att-3-other', request='req-dp3-same-adm',
        ))
        with self.assertRaisesRegex(ValueError, 'dispatch-admission-claimed'):
            self.dp_store.commit_dispatch_attempt(**self.auth_args(
                dp_same_adm, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_commit',
                purpose=cl.DISPATCH_COMMIT_PURPOSE, now=22,
            ))
        # Dispatch replay with conflicting payload fails closed.
        dp_conf = seal_dp(replace(dp1, reference=ref(cl.DISPATCH_OWNER, 'cmd-dp3-conf'), command_digest='other-dg'))
        with self.assertRaisesRegex(ValueError, 'dispatch-request-conflict'):
            self.dp_store.commit_dispatch_attempt(**self.auth_args(
                dp_conf, format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_commit',
                purpose=cl.DISPATCH_COMMIT_PURPOSE, now=22,
            ))

        r_ep = self.dp_store.record_dispatch_observation(**self.auth_args(
            seal_dp(cl.RecordDispatchObservationCommand(
                ref(cl.DISPATCH_OWNER, 'cmd-ep3'), self.scope, self.dp_auth, self.lineage,
                'att-3', r_dp1.attempt.reference, 'endpoint_accepted', ref('Protected Endpoint', 'ep-1'),
                ref('Evidence Store', 'raw-ep'), 'req-ep3', 23,
            )), format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_observation',
            purpose=cl.DISPATCH_OBS_PURPOSE, now=23,
        ))
        self.assertEqual((r_ep.attempt.endpoint_accepted, r_ep.attempt.physical_outcome, r_ep.attempt.disposition),
                         (True, 'unknown', 'possibly_dispatched'))
        r_rl = self.dp_store.record_dispatch_observation(**self.auth_args(
            seal_dp(cl.RecordDispatchObservationCommand(
                ref(cl.DISPATCH_OWNER, 'cmd-rl3'), self.scope, self.dp_auth, self.lineage,
                'att-3', r_ep.attempt.reference, 'response_lost', ref('Transport', 'tx-1'),
                ref('Evidence Store', 'raw-rl'), 'req-rl3', 23,
            )), format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_observation',
            purpose=cl.DISPATCH_OBS_PURPOSE, now=23,
        ))
        self.assertEqual((r_rl.attempt.disposition, r_rl.attempt.physical_outcome), ('possibly_dispatched', 'unknown'))

        # P2-2: conflicting physical_failed then physical_succeeded preserves conflict/unknown explicitly.
        r_pf = self.dp_store.record_dispatch_observation(**self.auth_args(
            seal_dp(cl.RecordDispatchObservationCommand(
                ref(cl.DISPATCH_OWNER, 'cmd-pf3'), self.scope, self.dp_auth, self.lineage,
                'att-3', r_rl.attempt.reference, 'physical_failed', ref('Protected Endpoint', 'ep-1'),
                ref('Evidence Store', 'raw-pf'), 'req-pf3', 23,
            )), format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_observation',
            purpose=cl.DISPATCH_OBS_PURPOSE, now=23,
        ))
        r_ps = self.dp_store.record_dispatch_observation(**self.auth_args(
            seal_dp(cl.RecordDispatchObservationCommand(
                ref(cl.DISPATCH_OWNER, 'cmd-ps3'), self.scope, self.dp_auth, self.lineage,
                'att-3', r_pf.attempt.reference, 'physical_succeeded', ref('Protected Endpoint', 'ep-1'),
                ref('Evidence Store', 'raw-ps'), 'req-ps3', 24,
            )), format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
            artifact_class='dispatch-authorization', stage='dispatch_observation',
            purpose=cl.DISPATCH_OBS_PURPOSE, now=24,
        ))
        self.assertEqual(
            (r_ps.attempt.conflicting_observations, r_ps.attempt.physical_outcome, r_ps.attempt.disposition),
            (True, 'unknown', 'conflicting'),
        )

        # Protected recover positive & negative on BOTH Lifecycle and Dispatch stores.
        reader = ref('Fixture Reader', 'rec-reader')
        other_reader = ref('Fixture Reader', 'other-reader')
        lc_rec_frame = self.frame(
            authority=self.lc_auth, execution=neg.reference, artifact=r_neg.reference,
            artifact_class='cleanup-lifecycle-receipt', issuer=self.lc_auth,
            purpose=cl.LIFECYCLE_RECOVER_PURPOSE, reader=reader, now=24,
        )
        self.assertEqual(
            self.open_lc().recover(command=neg, expected=r_neg.reference, frame=lc_rec_frame,
                                   reader=reader, lineage_ref=self.lineage_ref, now=24, verify=self.verify),
            replace(r_neg, historical=True),
        )
        with self.assertRaisesRegex(ValueError, 'cleanup-recovery-proof'):
            self.open_lc().recover(command=neg, expected=r_neg.reference, frame=lc_rec_frame,
                                   reader=other_reader, lineage_ref=self.lineage_ref, now=24, verify=self.verify)
        with self.assertRaisesRegex(ValueError, 'cleanup-recovery-time'):
            self.open_lc().recover(command=neg, expected=r_neg.reference, frame=lc_rec_frame,
                                   reader=reader, lineage_ref=self.lineage_ref, now=19, verify=self.verify)

        dp_rec_frame = self.frame(
            authority=self.dp_auth, execution=dp1.reference, artifact=r_dp1.reference,
            artifact_class='cleanup-dispatch-receipt', issuer=self.dp_auth,
            purpose=cl.DISPATCH_RECOVER_PURPOSE, reader=reader, now=24,
        )
        self.assertEqual(
            self.open_dp().recover(command=dp1, expected=r_dp1.reference, frame=dp_rec_frame,
                                   reader=reader, lineage_ref=self.lineage_ref, now=24, verify=self.verify),
            replace(r_dp1, historical=True),
        )
        with self.assertRaisesRegex(ValueError, 'dispatch-recovery-proof'):
            self.open_dp().recover(command=dp1, expected=r_dp1.reference, frame=dp_rec_frame,
                                   reader=other_reader, lineage_ref=self.lineage_ref, now=24, verify=self.verify)
        with self.assertRaisesRegex(ValueError, 'dispatch-recovery-time'):
            self.open_dp().recover(command=dp1, expected=r_dp1.reference, frame=dp_rec_frame,
                                   reader=reader, lineage_ref=self.lineage_ref, now=21, verify=self.verify)

        # Dispatch store outbox trigger rollback + extra table fail-closed.
        with closing(sqlite3.connect(self.dp_path)) as db, db:
            db.execute("""CREATE TRIGGER fail_dp_outbox AFTER INSERT ON outbox
                          WHEN NEW.sequence = 6 BEGIN SELECT RAISE(ABORT, 'dp-outbox-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'dp-outbox-fault'):
            self.dp_store.record_dispatch_observation(**self.auth_args(
                seal_dp(cl.RecordDispatchObservationCommand(
                    ref(cl.DISPATCH_OWNER, 'cmd-ta3'), self.scope, self.dp_auth, self.lineage,
                    'att-3', r_ps.attempt.reference, 'transport_ack', ref('Transport', 'tx-1'),
                    ref('Evidence Store', 'raw-ta'), 'req-ta3', 25,
                )), format_tag=cl.DISPATCH_FORMAT, authority=self.dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_observation',
                purpose=cl.DISPATCH_OBS_PURPOSE, now=25,
            ))
        with closing(sqlite3.connect(self.dp_path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (5,))
            db.execute('DROP TRIGGER fail_dp_outbox')
            db.execute('CREATE TABLE rogue_dp (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'dispatch-store-tables'):
            self.open_dp()


if __name__ == '__main__':
    unittest.main()
