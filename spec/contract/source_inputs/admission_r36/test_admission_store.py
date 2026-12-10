"""Unit and 3-store integration tests for r36 B02 WorkOrderAdmissionStore."""

from __future__ import annotations

from dataclasses import replace
import hmac
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from capability_grant_r36 import grant_store as gs
from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref
from execution_lifecycle_r36 import execution_store as es
from technical_accounting_r36 import common as acc

from . import admission_store as adm


def seal_adm(record):
    return pred_fixture.seal(record, adm.admission_digest)


def seal_grant(record):
    return pred_fixture.seal(record, gs.grant_digest)


def seal_exec(record):
    return pred_fixture.seal(record, es.content_digest)


class WorkOrderAdmissionStoreTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder / 'admission.sqlite3'
        self.scope = ref('BP03 Admission Domain', 'admission-domain-1')
        self.authority = ref(adm.ADMISSION_OWNER, 'bp03-admission-authority')
        self.proj_authority = ref(adm.COMMERCIAL_PROJECTION_OWNER, 'bp03-commercial-proj')
        self.commercial_issuer = ref('BusinessApplication Authority', 'ba-commercial-1')
        self.actor = ref('Operation Actor Authority', 'actor-1')
        self.lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.other_lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-2'),
            ref(acc.LINEAGE_OWNER, 'principal-2'),
        )
        self.comm_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1', 'tgt-2'), 10, 10, 80)
        self.req_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 8, 15, 70)
        self.policy_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1', 'tgt-2'), 9, 10, 75)
        self.keys = {}
        self.seq = 0
        self.store = self.open_store(create=True)

    def open_store(self, *, create=False):
        return adm.WorkOrderAdmissionStore(
            self.path, scope=self.scope, authority=self.authority, lineage=self.lineage, create=create,
        )

    def frame(self, *, scope, subject, execution, artifact, artifact_class, issuer, purpose,
              reader, lineage, now=20):
        self.seq += 1
        uid = f'f{self.seq}'
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(scope, subject, execution, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', f'policy-actor-{uid}')
        proof.bp03 = ref(adm.ADMISSION_OWNER, f'bp03-policy-{uid}')
        proof.reader = reader
        proof.lineage = lineage
        proof.secrets, proof.store_by_class = {}, {}

        def policy_for(kind, signer):
            db = sqlite3.connect(':memory:', isolation_level=None)
            self.addCleanup(db.close)
            identity = f'{kind}-{uid}-policy'
            key = ref('Fixture Key Custodian', f'{kind}-{uid}-key')
            proof.secrets[key] = bytes([(self.seq % 200) + 1]) * 32
            policy = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity), kind, purpose, signer, 'fixture-hmac-sha256',
                key, ref('Fixture Key Custodian', f'{kind}-{uid}-ver'), proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 90,
            )
            store = PolicyStore(db, identity=identity, artifact_class=kind, authority=proof.authority, create=True)
            change = Change('issue', 'issue', policy, None, 10, proof.authority,
                            ref('Fixture Authorization', f'issue-{uid}'), proof.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            return policy, store, checkpoint

        proof.policy_for = policy_for
        frame = proof.frame(artifact_class, artifact, execution, issuer)
        request = replace(frame.request, purpose=purpose,
                          reference=ref(frame.request.reference.owner, f'{artifact_class}-{uid}-read'))
        handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 5,
                           reference=ref(frame.handling.reference.owner, f'{artifact_class}-{uid}-h'))
        authorization = replace(
            frame.authorization, request=request, handling=handling.reference, observed_at=now, expires_at=now + 5,
            reference=ref(frame.authorization.reference.owner, f'{artifact_class}-{uid}-a'),
        )
        cut = replace(frame.cut, observed_at=now, expires_at=now + 5)
        self.keys[(frame.policy.scope, frame.policy.key)] = proof.secrets[frame.policy.key]
        return replace(frame, request=request, cut=cut, handling=handling, selected_handling=handling,
                       authorization=authorization, selected_authorization=authorization)

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        secret = self.keys[(request.evidence.scope, key)]
        return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)

    def make_inputs(
        self,
        *,
        suffix='1',
        planned_wo='wo-1',
        decision_id='adm-dec-1',
        idem='req-adm-1',
        now=20,
        intent_bounds=None,
        grant_bounds=None,
        policy_bounds=None,
        req_bounds=None,
        grant_status_val='active',
        snap_status_val='active',
        policy_decision='allow',
        intent_issuer=None,
        grant_issuer=None,
        status_expires=60,
        lineage=None,
    ):
        lin = self.lineage if lineage is None else lineage
        intent = seal_adm(adm.CommercialIntentSnapshot(
            ref(adm.COMMERCIAL_PROJECTION_OWNER, f'intent-{suffix}'),
            self.proj_authority,
            self.commercial_issuer if intent_issuer is None else intent_issuer,
            lin,
            'work-order-exec',
            self.comm_bounds if intent_bounds is None else intent_bounds,
            now,
            60,
        ))
        grant_snap = seal_grant(gs.CommercialGrantSnapshot(
            ref(adm.COMMERCIAL_PROJECTION_OWNER, f'grant-snap-{suffix}'),
            self.proj_authority,
            self.commercial_issuer if grant_issuer is None else grant_issuer,
            lin,
            self.comm_bounds if grant_bounds is None else grant_bounds,
            snap_status_val,
            now,
            60,
        ))
        grant_status = seal_adm(adm.CommercialGrantStatusSnapshot(
            ref(adm.COMMERCIAL_PROJECTION_OWNER, f'grant-status-{suffix}'),
            self.proj_authority,
            self.commercial_issuer if grant_issuer is None else grant_issuer,
            grant_snap.reference,
            lin,
            grant_status_val,
            now,
            status_expires,
        ))
        policy = seal_adm(adm.AdmissionPolicyRecord(
            ref(adm.ADMISSION_OWNER, f'policy-{suffix}'),
            self.authority,
            self.scope,
            lin,
            self.policy_bounds if policy_bounds is None else policy_bounds,
            policy_decision,
            10,
            65,
        ))
        req = seal_adm(adm.WorkOrderAdmissionRequest(
            ref(adm.ADMISSION_OWNER, f'cmd-adm-{suffix}'),
            self.scope,
            self.authority,
            lin,
            self.actor,
            planned_wo,
            decision_id,
            intent.reference,
            grant_snap.reference,
            grant_status.reference,
            policy.reference,
            'work-order-exec',
            self.req_bounds if req_bounds is None else req_bounds,
            idem,
            None,
            now,
        ))
        auth = seal_adm(adm.AdmissionEvaluationAuthorization(
            ref(adm.ADMISSION_OWNER, f'auth-adm-{suffix}'),
            self.authority,
            req.reference,
            lin,
            now,
            now + 5,
            'allowed',
        ))
        common_frame = dict(
            scope=self.scope, subject=req.reference, execution=self.authority,
            purpose=adm.EVALUATE_PURPOSE, reader=self.authority, lineage=lin.principal, now=now,
        )
        return dict(
            selected=req,
            observed=req,
            authorization=auth,
            authorization_frame=self.frame(
                artifact=auth.reference, artifact_class='AdmissionEvaluationAuthorization',
                issuer=auth.issuer, **common_frame,
            ),
            intent_snapshot=intent,
            intent_frame=self.frame(
                artifact=intent.reference, artifact_class='CommercialIntentSnapshot',
                issuer=intent.projection_authority, **common_frame,
            ),
            grant_snapshot=grant_snap,
            grant_frame=self.frame(
                artifact=grant_snap.reference, artifact_class='CommercialGrantSnapshot',
                issuer=grant_snap.projection_authority, **common_frame,
            ),
            grant_status=grant_status,
            grant_status_frame=self.frame(
                artifact=grant_status.reference, artifact_class='CommercialGrantStatusSnapshot',
                issuer=grant_status.projection_authority, **common_frame,
            ),
            policy=policy,
            policy_frame=self.frame(
                artifact=policy.reference, artifact_class='AdmissionPolicyRecord',
                issuer=policy.authority, **common_frame,
            ),
            now=now,
            verify=self.verify,
        )

    def read_frame(self, head_ref, *, purpose, artifact_class, reader=None, now=20):
        return self.frame(
            scope=self.scope, subject=self.authority, execution=self.authority,
            artifact=head_ref, artifact_class=artifact_class, issuer=self.authority,
            purpose=purpose, reader=self.actor if reader is None else reader,
            lineage=self.lineage.principal, now=now,
        )

    def test_admitted_decision_negative_flags_and_protected_read(self):
        kwargs = self.make_inputs(suffix='ok')
        receipt = self.store.evaluate_admission(**kwargs)
        self.assertFalse(receipt.historical)
        self.assertEqual(receipt.kind, 'work-order-admission-recorded')
        self.assertEqual(receipt.decision.outcome, 'admitted')
        self.assertEqual(receipt.decision.reason, 'all-prerequisites-satisfied')
        self.assertEqual(receipt.decision.expires_at, 60)
        self.assertFalse(receipt.work_order_created)
        self.assertFalse(receipt.execution_grant_created)
        self.assertFalse(receipt.capacity_reservation_created)
        self.assertFalse(receipt.credential_grant_created)
        self.assertFalse(receipt.commercial_fact_mutated)

        current = self.store.read_current_admitted(
            'adm-dec-1',
            reader=self.actor,
            now=25,
            read_frame=self.read_frame(
                receipt.reference, purpose=adm.READ_CURRENT_PURPOSE,
                artifact_class='WorkOrderAdmissionReadProof', now=25,
            ),
            verify=self.verify,
        )
        self.assertEqual(current, receipt.decision)

        reopened = self.open_store(create=False)
        history = reopened.recover(
            reader=self.actor,
            now=25,
            read_frame=self.read_frame(
                receipt.reference, purpose=adm.READ_HISTORY_PURPOSE,
                artifact_class='WorkOrderAdmissionHistoryProof', now=25,
            ),
            verify=self.verify,
        )
        self.assertEqual(len(history), 1)
        self.assertTrue(history[0].historical)
        self.assertEqual(history[0].decision, receipt.decision)

    def test_rejected_by_policy_inactive_status_or_widened_bounds(self):
        r1 = self.store.evaluate_admission(**self.make_inputs(
            suffix='pol', decision_id='adm-pol', idem='req-pol', policy_decision='deny',
        ))
        self.assertEqual((r1.decision.outcome, r1.decision.reason), ('rejected', 'admission-policy-denied'))

        r2 = self.store.evaluate_admission(**self.make_inputs(
            suffix='rev', decision_id='adm-rev', idem='req-rev', grant_status_val='revoked',
        ))
        self.assertEqual((r2.decision.outcome, r2.decision.reason), ('rejected', 'commercial-grant-inactive'))

        widened = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 10, 15, 70)
        r3 = self.store.evaluate_admission(**self.make_inputs(
            suffix='wide', decision_id='adm-wide', idem='req-wide', req_bounds=widened,
        ))
        self.assertEqual((r3.decision.outcome, r3.decision.reason), ('rejected', 'requested-bounds-exceed-upstream'))

        with self.assertRaisesRegex(ValueError, 'admission-not-admitted'):
            self.store.read_current_admitted(
                'adm-pol',
                reader=self.actor,
                now=20,
                read_frame=self.read_frame(
                    r3.reference, purpose=adm.READ_CURRENT_PURPOSE,
                    artifact_class='WorkOrderAdmissionReadProof', now=20,
                ),
                verify=self.verify,
            )

    def test_unresolved_status_blocks_read_and_allows_later_admitted_retry(self):
        u1 = self.store.evaluate_admission(**self.make_inputs(
            suffix='unres', planned_wo='wo-retry', decision_id='adm-u1', idem='req-u1',
            grant_status_val='unavailable',
        ))
        self.assertEqual((u1.decision.outcome, u1.decision.reason), ('unresolved', 'commercial-status-unavailable'))

        with self.assertRaisesRegex(ValueError, 'admission-not-admitted'):
            self.store.read_current_admitted(
                'adm-u1',
                reader=self.actor,
                now=20,
                read_frame=self.read_frame(
                    u1.reference, purpose=adm.READ_CURRENT_PURPOSE,
                    artifact_class='WorkOrderAdmissionReadProof', now=20,
                ),
                verify=self.verify,
            )

        ok = self.store.evaluate_admission(**self.make_inputs(
            suffix='retry-ok', planned_wo='wo-retry', decision_id='adm-u2', idem='req-u2',
            grant_status_val='active', now=21,
        ))
        self.assertEqual(ok.decision.outcome, 'admitted')

    def test_idempotent_replay_conflict_and_competing_planned_work_order(self):
        kwargs = self.make_inputs(suffix='idem1', planned_wo='wo-idem', decision_id='adm-idem-1', idem='req-idem-1')
        first = self.store.evaluate_admission(**kwargs)
        replay = self.store.evaluate_admission(**self.make_inputs(
            suffix='idem1', planned_wo='wo-idem', decision_id='adm-idem-1', idem='req-idem-1',
        ))
        self.assertTrue(replay.historical)
        self.assertEqual(replay.reference, first.reference)

        with self.assertRaisesRegex(ValueError, 'admission-request-conflict'):
            self.store.evaluate_admission(**self.make_inputs(
                suffix='idem-conflict', planned_wo='wo-other', decision_id='adm-idem-2', idem='req-idem-1',
            ))

        with self.assertRaisesRegex(ValueError, 'admission-planned-identity-claimed'):
            self.store.evaluate_admission(**self.make_inputs(
                suffix='compete', planned_wo='wo-idem', decision_id='adm-compete', idem='req-compete',
            ))

    def test_cross_lineage_cross_issuer_and_expired_snapshot_rejected(self):
        with self.assertRaisesRegex(ValueError, 'admission-lineage-mismatch'):
            self.store.evaluate_admission(**self.make_inputs(
                suffix='xlin', decision_id='adm-xlin', idem='req-xlin', lineage=self.other_lineage,
            ))

        with self.assertRaisesRegex(ValueError, 'admission-grant-snapshot-invalid'):
            self.store.evaluate_admission(**self.make_inputs(
                suffix='xiss', decision_id='adm-xiss', idem='req-xiss',
                grant_issuer=ref('BusinessApplication Authority', 'ba-other'),
            ))

        with self.assertRaisesRegex(ValueError, 'admission-grant-status-invalid'):
            self.store.evaluate_admission(**self.make_inputs(
                suffix='exp', decision_id='adm-exp', idem='req-exp', now=25, status_expires=25,
            ))

    def test_revocation_and_expiry_block_current_read(self):
        first = self.store.evaluate_admission(**self.make_inputs(suffix='r1', decision_id='adm-r1', idem='req-r1'))
        with self.assertRaisesRegex(ValueError, 'admission-expired'):
            self.store.read_current_admitted(
                'adm-r1',
                reader=self.actor,
                now=60,
                read_frame=self.read_frame(
                    first.reference, purpose=adm.READ_CURRENT_PURPOSE,
                    artifact_class='WorkOrderAdmissionReadProof', now=60,
                ),
                verify=self.verify,
            )

        rev_cmd = seal_adm(adm.RevokeAdmissionCommand(
            ref(adm.ADMISSION_OWNER, 'cmd-revoke-r1'),
            self.scope,
            self.authority,
            self.lineage,
            self.actor,
            'adm-r1',
            first.decision.reference,
            'commercial-revocation',
            'req-revoke-r1',
            22,
        ))
        rev_auth = seal_adm(adm.AdmissionEvaluationAuthorization(
            ref(adm.ADMISSION_OWNER, 'auth-revoke-r1'),
            self.authority,
            rev_cmd.reference,
            self.lineage,
            22,
            27,
            'allowed',
        ))
        rev_frame = self.frame(
            scope=self.scope, subject=rev_cmd.reference, execution=self.authority,
            artifact=rev_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
            issuer=rev_auth.issuer, purpose=adm.REVOKE_PURPOSE, reader=self.authority,
            lineage=self.lineage.principal, now=22,
        )
        rev_receipt = self.store.revoke_admission(
            selected=rev_cmd, observed=rev_cmd, authorization=rev_auth,
            authorization_frame=rev_frame, now=22, verify=self.verify,
        )
        self.assertEqual(rev_receipt.kind, 'work-order-admission-revoked')
        self.assertTrue(rev_receipt.decision.revoked)

        with self.assertRaisesRegex(ValueError, 'admission-revoked'):
            self.store.read_current_admitted(
                'adm-r1',
                reader=self.actor,
                now=23,
                read_frame=self.read_frame(
                    rev_receipt.reference, purpose=adm.READ_CURRENT_PURPOSE,
                    artifact_class='WorkOrderAdmissionReadProof', now=23,
                ),
                verify=self.verify,
            )

    def test_end_to_end_three_store_chain_admission_to_grants_to_execution(self):
        # 1. Store 1 (BP03 B02): WorkOrderAdmissionStore issues admitted decision for wo-1.
        adm_inputs = self.make_inputs(suffix='e2e', planned_wo='wo-1', decision_id='adm-e2e', idem='req-adm-e2e', now=20)
        adm_receipt = self.store.evaluate_admission(**adm_inputs)
        admitted = self.store.read_current_admitted(
            'adm-e2e',
            reader=self.actor,
            now=20,
            read_frame=self.read_frame(
                adm_receipt.reference, purpose=adm.READ_CURRENT_PURPOSE,
                artifact_class='WorkOrderAdmissionReadProof', now=20,
            ),
            verify=self.verify,
        )
        self.assertEqual(admitted.outcome, 'admitted')

        # 2. Store 2 (BP03 B03): TwoTierGrantStore consumes the SAME CommercialGrantSnapshot
        #    to issue WorkOrder grant + contracted root AgentRun grant.
        grant_scope = ref('BP03 Grant Domain', 'grant-domain-e2e')
        grant_auth = ref(gs.GRANT_OWNER, 'bp03-grant-authority-e2e')
        grant_store = gs.TwoTierGrantStore(
            self.folder / 'grants.sqlite3',
            scope=grant_scope, authority=grant_auth, work_order_identity='wo-1',
            lineage=self.lineage, create=True,
        )
        comm_snap = adm_inputs['grant_snapshot']
        wo_grant_cmd = seal_grant(gs.IssueWorkOrderGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-wo-grant'), grant_scope, grant_auth, self.lineage,
            'wo-1', 'wo-grant-1', comm_snap.reference, self.actor,
            ref('BP03 Proposal', 'prop-wo-1'), self.req_bounds, 'admitted-wo', 'req-wo-grant', 20,
        ))
        wo_gov = seal_grant(gs.GrantGovernanceAuthorization(
            ref(gs.GRANT_OWNER, 'gov-wo-grant'), grant_auth, wo_grant_cmd.reference, self.lineage, 20, 25, 'allowed',
        ))
        wo_grant_receipt = grant_store.issue_work_order_grant(
            selected=wo_grant_cmd, observed=wo_grant_cmd,
            commercial_snapshot=comm_snap,
            authorization=wo_gov,
            auth_frame=self.frame(
                scope=grant_auth, subject=grant_scope, execution=wo_grant_cmd.reference,
                artifact=wo_gov.reference, artifact_class='grant-authorization',
                issuer=grant_auth, purpose=gs.ISSUE_WO_PURPOSE, reader=grant_auth,
                lineage=self.lineage.principal, now=20,
            ),
            lineage_ref=self.lineage.principal,
            now=20, verify=self.verify,
        )

        root_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 4, 18, 60)
        root_grant_cmd = seal_grant(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-root-grant'), grant_scope, grant_auth, self.lineage,
            'wo-1', 'run-root-1', 'root', None, 'root-grant-1',
            comm_snap.reference, wo_grant_receipt.grant.reference, None, self.actor,
            ref('BP03 Proposal', 'prop-root-1'), root_bounds, 'admitted-root', 'req-root-grant', 20,
        ))
        root_gov = seal_grant(gs.GrantGovernanceAuthorization(
            ref(gs.GRANT_OWNER, 'gov-root-grant'), grant_auth, root_grant_cmd.reference, self.lineage, 20, 25, 'allowed',
        ))
        root_grant_receipt = grant_store.issue_run_grant(
            selected=root_grant_cmd, observed=root_grant_cmd,
            commercial_snapshot=comm_snap,
            authorization=root_gov,
            auth_frame=self.frame(
                scope=grant_auth, subject=grant_scope, execution=root_grant_cmd.reference,
                artifact=root_gov.reference, artifact_class='grant-authorization',
                issuer=grant_auth, purpose=gs.ISSUE_RUN_PURPOSE, reader=grant_auth,
                lineage=self.lineage.principal, now=20,
            ),
            lineage_ref=self.lineage.principal,
            now=20, verify=self.verify,
        )

        # 3. Store 3 (BP01 B04): ExecutionLifecycleStore consumes admitted decision + both grants
        #    to atomically create WorkOrder wo-1 and root AgentRun run-root-1.
        exec_scope = ref('BP01 Execution Scope', 'exec-scope-e2e')
        exec_auth_owner = ref(es.BP01_OWNER, 'bp01-exec-authority-e2e')
        ctrl_owner = ref(es.CONTROL_OWNER, 'bp01-ctrl-authority-e2e')
        exec_lineage = es.ExecutionLineage(
            self.lineage.business_application, self.lineage.client_application,
            self.lineage.tenant, self.lineage.principal,
        )
        exec_store = es.ExecutionLifecycleStore(
            self.folder / 'execution.sqlite3',
            scope=exec_scope, authority=exec_auth_owner, control_authority=ctrl_owner,
            lineage=exec_lineage, create=True,
        )
        bp01_admission = seal_exec(es.AdmissionDecision(
            ref(es.BP01_OWNER, 'bp01-adm-consume-1'),
            exec_auth_owner,
            exec_scope,
            exec_lineage,
            wo_grant_receipt.grant.reference,
            root_grant_receipt.grant.reference,
            admitted.outcome,
            20,
            admitted.expires_at,
        ))
        create_cmd = seal_exec(es.CreateWorkOrderCommand(
            ref(es.BP01_OWNER, 'cmd-create-wo-1'),
            exec_scope,
            exec_auth_owner,
            exec_lineage,
            bp01_admission.reference,
            wo_grant_receipt.grant.reference,
            root_grant_receipt.grant.reference,
            admitted.planned_work_order_identity,
            'run-root-1',
            'req-create-wo-1',
            None,
            20,
        ))
        exec_authz = seal_exec(es.ExecutionAuthorization(
            ref(gs.GRANT_OWNER, 'exec-authz-1'),
            grant_auth,
            create_cmd.reference,
            exec_lineage,
            20,
            25,
            'allowed',
        ))
        create_receipt = exec_store.create_work_order(
            selected=create_cmd,
            observed=create_cmd,
            admission=bp01_admission,
            admission_frame=self.frame(
                scope=exec_auth_owner, subject=exec_scope, execution=create_cmd.reference,
                artifact=bp01_admission.reference, artifact_class='execution-admission',
                issuer=exec_auth_owner, purpose=es.CREATE_PURPOSE, reader=exec_auth_owner,
                lineage=exec_lineage.principal, now=20,
            ),
            authorization=exec_authz,
            auth_frame=self.frame(
                scope=exec_auth_owner, subject=exec_scope, execution=create_cmd.reference,
                artifact=exec_authz.reference, artifact_class='execution-authorization',
                issuer=grant_auth, purpose=es.CREATE_PURPOSE, reader=exec_auth_owner,
                lineage=exec_lineage.principal, now=20,
            ),
            lineage_ref=exec_lineage.principal,
            now=20,
            verify=self.verify,
        )
        self.assertEqual(create_receipt.work_order.identity, 'wo-1')
        self.assertEqual(create_receipt.work_order.phase, 'created')
        self.assertEqual(create_receipt.target_run.identity, 'run-root-1')
        self.assertEqual(create_receipt.target_run.phase, 'created')

    def test_identity_collision_with_input_ref_does_not_brick_store_and_future_window_rejected(self):
        # P1-1 regression: command.reference colliding with self.authority identity at another revision
        # must fail closed and leave the store healthy.
        inputs = self.make_inputs(suffix='collide', planned_wo='wo-col', decision_id='adm-col', idem='req-col')
        bad_req = seal_adm(replace(
            inputs['observed'],
            reference=ref(adm.ADMISSION_OWNER, self.authority.identity, revision='2'),
        ))
        bad_auth = seal_adm(replace(inputs['authorization'], command=bad_req.reference))
        common_frame = dict(
            scope=self.scope, subject=bad_req.reference, execution=self.authority,
            purpose=adm.EVALUATE_PURPOSE, reader=self.authority, lineage=self.lineage.principal, now=20,
        )
        with self.assertRaisesRegex(ValueError, 'admission-history-reference-conflict'):
            self.store.evaluate_admission(
                selected=bad_req,
                observed=bad_req,
                authorization=bad_auth,
                authorization_frame=self.frame(
                    artifact=bad_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
                    issuer=bad_auth.issuer, **common_frame,
                ),
                intent_snapshot=inputs['intent_snapshot'],
                intent_frame=self.frame(
                    artifact=inputs['intent_snapshot'].reference, artifact_class='CommercialIntentSnapshot',
                    issuer=inputs['intent_snapshot'].projection_authority, **common_frame,
                ),
                grant_snapshot=inputs['grant_snapshot'],
                grant_frame=self.frame(
                    artifact=inputs['grant_snapshot'].reference, artifact_class='CommercialGrantSnapshot',
                    issuer=inputs['grant_snapshot'].projection_authority, **common_frame,
                ),
                grant_status=inputs['grant_status'],
                grant_status_frame=self.frame(
                    artifact=inputs['grant_status'].reference, artifact_class='CommercialGrantStatusSnapshot',
                    issuer=inputs['grant_status'].projection_authority, **common_frame,
                ),
                policy=inputs['policy'],
                policy_frame=self.frame(
                    artifact=inputs['policy'].reference, artifact_class='AdmissionPolicyRecord',
                    issuer=inputs['policy'].authority, **common_frame,
                ),
                now=20,
                verify=self.verify,
            )

        # Store must remain healthy and unbricked after rollback.
        reopened = self.open_store(create=False)

        # P2-1 regression: future requested_bounds.valid_from > now must not be admitted or readable.
        future_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 4, 50, 70)
        fut = reopened.evaluate_admission(**self.make_inputs(
            suffix='fut', planned_wo='wo-fut', decision_id='adm-fut', idem='req-fut',
            now=20, req_bounds=future_bounds,
        ))
        self.assertEqual((fut.decision.outcome, fut.decision.reason), ('rejected', 'admission-window-not-active'))
        with self.assertRaisesRegex(ValueError, 'admission-not-admitted'):
            reopened.read_current_admitted(
                'adm-fut',
                reader=self.actor,
                now=20,
                read_frame=self.read_frame(
                    fut.reference, purpose=adm.READ_CURRENT_PURPOSE,
                    artifact_class='WorkOrderAdmissionReadProof', now=20,
                ),
                verify=self.verify,
            )

    def test_revoked_admitted_blocks_planned_wo_reuse_and_revoke_replay_and_extra_table(self):
        first = self.store.evaluate_admission(**self.make_inputs(
            suffix='rev-wo', planned_wo='wo-once', decision_id='adm-once', idem='req-once',
        ))
        rev_cmd = seal_adm(adm.RevokeAdmissionCommand(
            ref(adm.ADMISSION_OWNER, 'cmd-rev-once'),
            self.scope, self.authority, self.lineage, self.actor,
            'adm-once', first.decision.reference, 'revoke-once', 'req-rev-once', 22,
        ))
        rev_auth = seal_adm(adm.AdmissionEvaluationAuthorization(
            ref(adm.ADMISSION_OWNER, 'auth-rev-once'),
            self.authority, rev_cmd.reference, self.lineage, 22, 27, 'allowed',
        ))
        rev_frame = self.frame(
            scope=self.scope, subject=rev_cmd.reference, execution=self.authority,
            artifact=rev_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
            issuer=rev_auth.issuer, purpose=adm.REVOKE_PURPOSE, reader=self.authority,
            lineage=self.lineage.principal, now=22,
        )
        rev1 = self.store.revoke_admission(
            selected=rev_cmd, observed=rev_cmd, authorization=rev_auth,
            authorization_frame=rev_frame, now=22, verify=self.verify,
        )
        # Idempotent revoke replay
        rev_replay = self.store.revoke_admission(
            selected=rev_cmd, observed=rev_cmd, authorization=rev_auth,
            authorization_frame=rev_frame, now=22, verify=self.verify,
        )
        self.assertTrue(rev_replay.historical)
        self.assertEqual(rev_replay.reference, rev1.reference)

        # Even after revocation, planned_work_order_identity 'wo-once' cannot be re-admitted.
        with self.assertRaisesRegex(ValueError, 'admission-planned-identity-claimed'):
            self.store.evaluate_admission(**self.make_inputs(
                suffix='reuse-wo', planned_wo='wo-once', decision_id='adm-once-2', idem='req-once-2', now=23,
            ))

        # Extra unexpected table fails closed.
        conn = sqlite3.connect(str(self.path), isolation_level=None)
        try:
            conn.execute('CREATE TABLE main.rogue (id INTEGER PRIMARY KEY)')
        finally:
            conn.close()
        with self.assertRaisesRegex(ValueError, 'admission-store-tables'):
            self.open_store(create=False)


if __name__ == '__main__':
    unittest.main()
