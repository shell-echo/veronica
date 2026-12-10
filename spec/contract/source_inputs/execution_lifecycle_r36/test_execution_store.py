from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from contract_subject_r36 import test_kernel_freeze_decision_store as decision_fixture
from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.test_model import ref

from . import execution_store as ex


def seal(record):
    return pred_fixture.seal(record, ex.content_digest)


class ExecutionLifecycleStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'execution.sqlite3'
        self.scope = ref(ex.BP01_OWNER, 'execution-scope-1')
        self.authority = ref(ex.BP01_OWNER, 'execution-authority')
        self.control_authority = ref(ex.CONTROL_OWNER, 'control-authority')
        self.issuer = ref('BP03 Authorization Authority', 'bp03-execution-issuer')
        self.lineage_ref = ref(ex.LINEAGE_OWNER, 'lineage-cut-1')
        self.lineage = ex.ExecutionLineage(
            ref(ex.LINEAGE_OWNER, 'business-app-1'),
            ref(ex.LINEAGE_OWNER, 'client-app-1'),
            ref(ex.LINEAGE_OWNER, 'tenant-1'),
            ref(ex.LINEAGE_OWNER, 'principal-1'),
        )
        self.keys = {}
        self.store = self.open_store(create=True)

    def open_store(self, *, create=False):
        return ex.ExecutionLifecycleStore(
            self.path, scope=self.scope, authority=self.authority,
            control_authority=self.control_authority, lineage=self.lineage, create=create,
        )

    def frame(self, *, execution, artifact, artifact_class, issuer, purpose, reader=None, now=20):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(self.authority, self.scope, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        proof.reader = self.authority if reader is None else reader
        proof.lineage = self.lineage_ref
        proof.secrets, proof.store_by_class = {}, {}

        def policy_for(kind, signer):
            db = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(db.close)
            tag_id = execution.digest.split(':')[1][:12]
            identity = f'{kind}-{execution.identity}-{tag_id}-policy'
            key = ref('Fixture Key Custodian', f'{kind}-{execution.identity}-{tag_id}-key')
            proof.secrets[key] = bytes([(len(self.keys) % 200) + 1]) * 32
            from evidence_trust_r36.model import TrustPolicy
            from evidence_trust_r36.policy_store import Change, PolicyStore
            policy = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity), kind, purpose, signer, 'fixture-hmac-sha256',
                key, ref('Fixture Key Custodian', f'{kind}-{execution.identity}-{tag_id}-ver'), proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 80,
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

    def auth_for(self, command, *, purpose, now=20, lineage=None, outcome='allowed'):
        authorization = seal(ex.ExecutionAuthorization(
            ref(self.issuer.owner, 'auth-' + command.request), self.issuer, command.reference,
            self.lineage if lineage is None else lineage, now, now + 2, outcome,
        ))
        auth_frame = self.frame(
            execution=command.reference, artifact=authorization.reference,
            artifact_class='execution-authorization', issuer=authorization.issuer, purpose=purpose, now=now,
        )
        return authorization, auth_frame

    def create_args(self, *, request='req-create', wo_id='wo-1', root_id='run-root', now=20,
                    lineage=None, admission_outcome='admitted'):
        lin = self.lineage if lineage is None else lineage
        wo_grant = ref(self.issuer.owner, 'grant-' + wo_id)
        root_grant = ref(self.issuer.owner, 'grant-' + root_id)
        admission = seal(ex.AdmissionDecision(
            ref(ex.BP01_OWNER, 'adm-' + request), self.authority, self.scope, lin,
            wo_grant, root_grant, admission_outcome, now, now + 5,
        ))
        command = seal(ex.CreateWorkOrderCommand(
            ref(ex.BP01_OWNER, 'cmd-' + request), self.scope, self.authority, lin,
            admission.reference, wo_grant, root_grant, wo_id, root_id, request, None, now,
        ))
        admission_frame = self.frame(
            execution=command.reference, artifact=admission.reference,
            artifact_class='execution-admission', issuer=admission.authority, purpose=ex.CREATE_PURPOSE, now=now,
        )
        authorization, auth_frame = self.auth_for(command, purpose=ex.CREATE_PURPOSE, now=now, lineage=lin)
        return dict(
            selected=command, observed=command, admission=admission, admission_frame=admission_frame,
            authorization=authorization, auth_frame=auth_frame, lineage_ref=self.lineage_ref,
            now=now, verify=self.verify,
        )

    def activate_args(self, wo_id, run_state, *, request, now):
        command = seal(ex.ActivateRunCommand(
            ref(ex.BP01_OWNER, 'cmd-' + request), self.scope, self.authority, self.lineage,
            wo_id, run_state.identity, request, run_state.reference, now,
        ))
        authorization, auth_frame = self.auth_for(command, purpose=ex.ACTIVATE_PURPOSE, now=now)
        return dict(selected=command, observed=command, authorization=authorization, auth_frame=auth_frame,
                    lineage_ref=self.lineage_ref, now=now, verify=self.verify)

    def spawn_args(self, wo_id, parent_state, *, child_id, request, now):
        child_grant = ref(self.issuer.owner, 'grant-' + child_id)
        command = seal(ex.SpawnChildCommand(
            ref(ex.BP01_OWNER, 'cmd-' + request), self.scope, self.authority, self.lineage,
            wo_id, parent_state.identity, child_id, child_grant, request, parent_state.reference, None, now,
        ))
        authorization, auth_frame = self.auth_for(command, purpose=ex.SPAWN_PURPOSE, now=now)
        return dict(selected=command, observed=command, authorization=authorization, auth_frame=auth_frame,
                    lineage_ref=self.lineage_ref, now=now, verify=self.verify)

    def control_args(self, target_kind, wo_id, target_state, *, action, request, now, reason='operator-stop'):
        command = seal(ex.ControlCommand(
            ref(ex.BP01_OWNER, 'cmd-' + request), self.scope, self.authority, self.control_authority, self.lineage,
            target_kind, wo_id, target_state.identity, action, reason, request, target_state.reference, now,
        ))
        authorization, auth_frame = self.auth_for(command, purpose=ex.CONTROL_PURPOSE, now=now)
        return dict(selected=command, observed=command, authorization=authorization, auth_frame=auth_frame,
                    lineage_ref=self.lineage_ref, now=now, verify=self.verify)

    def settle_args(self, wo_id, run_state, *, outcome, has_unknown_effects=False, request, now, reason='done'):
        command = seal(ex.SettleRunCommand(
            ref(ex.BP01_OWNER, 'cmd-' + request), self.scope, self.authority, self.lineage,
            wo_id, run_state.identity, outcome, has_unknown_effects, reason, request, run_state.reference, now,
        ))
        authorization, auth_frame = self.auth_for(command, purpose=ex.SETTLE_PURPOSE, now=now)
        return dict(selected=command, observed=command, authorization=authorization, auth_frame=auth_frame,
                    lineage_ref=self.lineage_ref, now=now, verify=self.verify)

    def close_args(self, wo_state, *, outcome, request, now, reason='closed'):
        command = seal(ex.CloseWorkOrderCommand(
            ref(ex.BP01_OWNER, 'cmd-' + request), self.scope, self.authority, self.lineage,
            wo_state.identity, outcome, reason, request, wo_state.reference, now,
        ))
        authorization, auth_frame = self.auth_for(command, purpose=ex.CLOSE_PURPOSE, now=now)
        return dict(selected=command, observed=command, authorization=authorization, auth_frame=auth_frame,
                    lineage_ref=self.lineage_ref, now=now, verify=self.verify)

    def test_full_lifecycle_create_activate_spawn_settle_close_and_reopen(self):
        created = self.store.create_work_order(**self.create_args())
        self.assertEqual((created.work_order.phase, created.target_run.phase), ('created', 'created'))
        self.assertEqual((created.work_order.reference.revision, created.target_run.reference.revision), ('1', '1'))
        self.assertFalse(created.billing_settled or created.artifact_delivered
                         or created.cleanup_completed or created.operation_authorization_created)

        activated_root = self.store.activate_run(**self.activate_args('wo-1', created.target_run, request='act-root', now=21))
        self.assertEqual((activated_root.work_order.phase, activated_root.target_run.phase), ('active', 'active'))
        self.assertEqual((activated_root.work_order.reference.revision, activated_root.target_run.reference.revision),
                         ('2', '2'))

        spawned = self.store.spawn_child(**self.spawn_args('wo-1', activated_root.target_run,
                                                           child_id='run-child-1', request='spawn-1', now=22))
        self.assertEqual((spawned.target_run.role, spawned.target_run.parent_identity, spawned.target_run.phase),
                         ('child', 'run-root', 'created'))

        act_child = self.store.activate_run(**self.activate_args('wo-1', spawned.target_run, request='act-child', now=23))
        # Parent cannot succeed while child is still active.
        with self.assertRaisesRegex(ValueError, 'execution-children-not-terminal'):
            self.store.settle_run(**self.settle_args('wo-1', activated_root.target_run,
                                                     outcome='succeeded', request='bad-root-early', now=24))

        settled_child = self.store.settle_run(**self.settle_args('wo-1', act_child.target_run,
                                                                 outcome='succeeded', request='settle-child', now=24))
        settled_root = self.store.settle_run(**self.settle_args('wo-1', activated_root.target_run,
                                                                outcome='succeeded', request='settle-root', now=25))
        closed = self.store.close_work_order(**self.close_args(settled_root.work_order,
                                                               outcome='succeeded', request='close-wo', now=26))
        self.assertEqual((closed.work_order.phase, closed.work_order.reference.revision), ('succeeded', '3'))
        self.assertFalse(closed.billing_settled or closed.artifact_delivered
                         or closed.cleanup_completed or closed.operation_authorization_created)

        reopened = self.open_store()
        reader = ref('Fixture Reader', 'wo-reader')
        read_frame = self.frame(
            execution=closed.work_order.reference, artifact=closed.work_order.reference,
            artifact_class='execution-current-work_order', issuer=self.authority,
            purpose=ex.READ_CURRENT_PURPOSE, reader=reader, now=27,
        )
        self.assertEqual(
            reopened.read_current(target_kind='work_order', expected=closed.work_order.reference,
                                  frame=read_frame, reader=reader, lineage_ref=self.lineage_ref,
                                  now=27, verify=self.verify),
            closed.work_order,
        )
        rec_frame = self.frame(
            execution=created.command.reference, artifact=created.reference,
            artifact_class='execution-history-receipt', issuer=self.authority,
            purpose=ex.READ_HISTORY_PURPOSE, reader=reader, now=27,
        )
        self.assertEqual(
            reopened.recover(command=created.command, expected=created.reference, frame=rec_frame,
                             reader=reader, lineage_ref=self.lineage_ref, now=27, verify=self.verify),
            replace(created, historical=True),
        )

    def test_cross_lineage_and_non_admitted_inputs_are_rejected(self):
        other_tenant = replace(self.lineage, tenant=ref(ex.LINEAGE_OWNER, 'tenant-other'))
        other_principal = replace(self.lineage, principal=ref(ex.LINEAGE_OWNER, 'principal-other'))
        for bad_lineage in (other_tenant, other_principal):
            with self.assertRaisesRegex(ValueError, 'execution-admission|execution-lineage-mismatch'):
                self.store.create_work_order(**self.create_args(lineage=bad_lineage))
        with self.assertRaisesRegex(ValueError, 'execution-admission'):
            self.store.create_work_order(**self.create_args(admission_outcome='denied'))

    def test_monotonic_cancellation_propagates_to_subtree_and_blocks_new_work_and_success(self):
        created = self.store.create_work_order(**self.create_args())
        act_root = self.store.activate_run(**self.activate_args('wo-1', created.target_run, request='act-root', now=21))
        child = self.store.spawn_child(**self.spawn_args('wo-1', act_root.target_run,
                                                         child_id='run-child-1', request='spawn-1', now=22))
        act_child = self.store.activate_run(**self.activate_args('wo-1', child.target_run, request='act-child', now=23))

        cancelled = self.store.apply_control(**self.control_args(
            'work_order', 'wo-1', act_child.work_order, action='cancel', request='ctrl-cancel', now=24,
        ))
        self.assertEqual(cancelled.work_order.phase, 'cancelling')
        self.assertEqual({item.identity: item.phase for item in cancelled.affected_runs},
                         {'run-root': 'cancelling', 'run-child-1': 'cancelling'})
        affected_by_id = {item.identity: item for item in cancelled.affected_runs}

        # Cannot spawn new child or succeed cancelled runs/work_order.
        with self.assertRaisesRegex(ValueError, 'execution-cancelled-blocks-new-work'):
            self.store.spawn_child(**self.spawn_args('wo-1', affected_by_id['run-root'],
                                                     child_id='run-child-2', request='spawn-after-cancel', now=25))
        with self.assertRaisesRegex(ValueError, 'execution-cancelled-cannot-succeed'):
            self.store.settle_run(**self.settle_args('wo-1', affected_by_id['run-child-1'],
                                                     outcome='succeeded', request='bad-succeed', now=25))

        settled_child = self.store.settle_run(**self.settle_args('wo-1', affected_by_id['run-child-1'],
                                                                 outcome='cancelled', request='cancel-child', now=25))
        settled_root = self.store.settle_run(**self.settle_args('wo-1', affected_by_id['run-root'],
                                                                outcome='cancelled', request='cancel-root', now=26))
        closed = self.store.close_work_order(**self.close_args(cancelled.work_order,
                                                               outcome='cancelled', request='close-cancelled', now=27))
        self.assertEqual(closed.work_order.phase, 'cancelled')
        # Terminal state is immutable.
        with self.assertRaisesRegex(ValueError, 'execution-terminal-immutable'):
            self.store.apply_control(**self.control_args(
                'work_order', 'wo-1', closed.work_order, action='cancel', request='cancel-again', now=28,
            ))

    def test_unknown_effects_block_terminal_and_keep_explicit_unresolved(self):
        created = self.store.create_work_order(**self.create_args())
        act_root = self.store.activate_run(**self.activate_args('wo-1', created.target_run, request='act-root', now=21))
        with self.assertRaisesRegex(ValueError, 'execution-unknown-effect-blocks-terminal'):
            self.store.settle_run(**self.settle_args('wo-1', act_root.target_run, outcome='succeeded',
                                                     has_unknown_effects=True, request='fake-success', now=22))
        unresolved_run = self.store.settle_run(**self.settle_args('wo-1', act_root.target_run, outcome='unresolved',
                                                                  has_unknown_effects=True, request='mark-unresolved', now=22))
        self.assertEqual(unresolved_run.target_run.phase, 'unresolved')
        with self.assertRaisesRegex(ValueError, 'execution-unresolved-run'):
            self.store.close_work_order(**self.close_args(act_root.work_order,
                                                          outcome='succeeded', request='bad-close', now=23))
        closed = self.store.close_work_order(**self.close_args(act_root.work_order,
                                                               outcome='unresolved', request='close-unresolved', now=23))
        self.assertEqual(closed.work_order.phase, 'unresolved')

    def test_idempotent_replay_conflict_rollback_extra_table_and_concurrency(self):
        create1_args = self.create_args()
        first = self.store.create_work_order(**create1_args)
        self.assertEqual(self.store.create_work_order(**create1_args), replace(first, historical=True))

        # Conflicting request payload fails.
        conflict = self.create_args(request='req-create', wo_id='wo-other')
        with self.assertRaisesRegex(ValueError, 'execution-request-conflict'):
            self.store.create_work_order(**conflict)

        # Replay with conflicting frame reference against persisted history fails.
        bad_replay = dict(create1_args)
        conflict_ref = replace(first.work_order.reference, digest='sha256:' + 'd' * 64)
        bad_replay['auth_frame'] = decision_fixture.with_request_ref(create1_args['auth_frame'], conflict_ref)
        with self.assertRaisesRegex(ValueError, 'execution-version-conflict'):
            self.store.create_work_order(**bad_replay)

        # Outbox trigger failure rolls back entire write transaction.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TRIGGER fail_outbox AFTER INSERT ON outbox
                          WHEN NEW.sequence = 2 BEGIN SELECT RAISE(ABORT, 'outbox-fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'outbox-fault'):
            self.store.activate_run(**self.activate_args('wo-1', first.target_run, request='act-fault', now=21))
        with closing(sqlite3.connect(self.path)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (1,))
            db.execute('DROP TRIGGER fail_outbox')

        # Competing writers creating the same work_order_identity yield exactly one creation.
        barrier = Barrier(2, timeout=5)

        def contend(tag):
            local = ExecutionLifecycleStoreTest()
            local.setUp()
            try:
                local.path = self.path
                local.store = local.open_store()
                args = local.create_args(request='race-' + tag, wo_id='wo-race', root_id='root-race-' + tag, now=22)
                barrier.wait()
                try:
                    return local.store.create_work_order(**args).kind
                except ValueError as error:
                    return str(error)
            finally:
                local.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(contend, ('a', 'b')))
        self.assertCountEqual(results, ('work-order-created', 'execution-identity-claimed'))

        # Extra table fails closed on reopen.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('CREATE TABLE unexpected (id INTEGER PRIMARY KEY)')
        with self.assertRaisesRegex(ValueError, 'execution-store-tables'):
            self.open_store()

    def test_authority_cross_work_order_stale_head_and_protected_read_guards(self):
        wo1 = self.store.create_work_order(**self.create_args(request='c-wo1', wo_id='wo-1', root_id='run-1', now=20))
        wo2 = self.store.create_work_order(**self.create_args(request='c-wo2', wo_id='wo-2', root_id='run-2', now=21))
        act1 = self.store.activate_run(**self.activate_args('wo-1', wo1.target_run, request='a-1', now=22))

        # Cross-WorkOrder spawn fails closed.
        with self.assertRaisesRegex(ValueError, 'execution-unknown-target'):
            self.store.spawn_child(**self.spawn_args('wo-2', act1.target_run, child_id='run-cross',
                                                     request='sp-cross', now=23))

        # Stale expected_previous fails closed.
        with self.assertRaisesRegex(ValueError, 'execution-stale-head'):
            self.store.settle_run(**self.settle_args('wo-1', wo1.target_run, outcome='succeeded',
                                                     request='stale-settle', now=23))

        # Wrong control_authority fails closed.
        bad_ctrl = self.control_args('work_order', 'wo-1', act1.work_order, action='suspend',
                                     request='bad-ctrl-auth', now=23)
        wrong_cmd = seal(replace(bad_ctrl['observed'], control_authority=ref(ex.CONTROL_OWNER, 'other-ctrl')))
        bad_auth, bad_frame = self.auth_for(wrong_cmd, purpose=ex.CONTROL_PURPOSE, now=23)
        with self.assertRaisesRegex(ValueError, 'execution-control-authority'):
            self.store.apply_control(selected=wrong_cmd, observed=wrong_cmd, authorization=bad_auth,
                                     auth_frame=bad_frame, lineage_ref=self.lineage_ref, now=23, verify=self.verify)

        # Valid suspend transition works; closing while run is non-terminal fails closed.
        susp = self.store.apply_control(**self.control_args('work_order', 'wo-1', act1.work_order,
                                                            action='suspend', request='susp-wo1', now=23))
        self.assertEqual(susp.work_order.phase, 'suspended')
        with self.assertRaisesRegex(ValueError, 'execution-runs-not-terminal'):
            self.store.close_work_order(**self.close_args(susp.work_order, outcome='succeeded',
                                                          request='early-close', now=24))

        # Unauthorized read (wrong reader) fails closed without exposing state.
        reader = ref('Fixture Reader', 'wo-reader')
        other_reader = ref('Fixture Reader', 'other-reader')
        read_frame = self.frame(
            execution=susp.work_order.reference, artifact=susp.work_order.reference,
            artifact_class='execution-current-work_order', issuer=self.authority,
            purpose=ex.READ_CURRENT_PURPOSE, reader=reader, now=24,
        )
        with self.assertRaisesRegex(ValueError, 'execution-read-proof'):
            self.store.read_current(target_kind='work_order', expected=susp.work_order.reference,
                                    frame=read_frame, reader=other_reader, lineage_ref=self.lineage_ref,
                                    now=24, verify=self.verify)


if __name__ == '__main__':
    unittest.main()
