"""Unit and 4-stage first-business-loop tests for B18 observation_r36."""

from __future__ import annotations

from dataclasses import replace
import hmac
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from admission_r36 import admission_store as adm
from capability_grant_r36 import grant_store as gs
from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import TrustPolicy
from evidence_trust_r36.policy_store import Change, PolicyStore
from evidence_trust_r36.test_model import ref
from execution_lifecycle_r36 import execution_store as es
from technical_accounting_r36 import common as acc

from . import projector as obs


def seal_adm(record):
    return pred_fixture.seal(record, adm.admission_digest)


def seal_grant(record):
    return pred_fixture.seal(record, gs.grant_digest)


def seal_exec(record):
    return pred_fixture.seal(record, es.content_digest)


class ClientObservationProjectorTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.keys = {}
        self.seq = 0

        self.acc_lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'ba-1'),
            ref(acc.LINEAGE_OWNER, 'ca-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.exec_lineage = es.ExecutionLineage(
            self.acc_lineage.business_application,
            self.acc_lineage.client_application,
            self.acc_lineage.tenant,
            self.acc_lineage.principal,
        )
        self.other_lineage = es.ExecutionLineage(
            self.acc_lineage.business_application,
            ref(acc.LINEAGE_OWNER, 'ca-2'),
            ref(acc.LINEAGE_OWNER, 'tenant-2'),
            ref(acc.LINEAGE_OWNER, 'principal-2'),
        )
        self.exec_scope = ref('BP01 Execution Scope', 'exec-scope-b18')
        self.exec_authority = ref(es.BP01_OWNER, 'bp01-exec-authority-b18')
        self.ctrl_authority = ref(es.CONTROL_OWNER, 'bp01-ctrl-authority-b18')
        self.grant_authority = ref(gs.GRANT_OWNER, 'bp03-grant-authority-b18')
        self.actor = ref('Operation Actor Authority', 'actor-b18')
        self.default_visibility = obs.VisibilityPolicy(
            client_application=self.exec_lineage.client_application,
            lineage=self.exec_lineage,
            exposed_fields=(),
        )

    def frame(self, *, policy, subject, execution, artifact, artifact_class, issuer, purpose,
              reader, lineage, now=20):
        self.seq += 1
        uid = f'b18-{self.seq}'
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(policy, subject, execution, purpose)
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
            tp = TrustPolicy(
                ref('BP05 Evidence Trust Authority', identity), kind, purpose, signer, 'fixture-hmac-sha256',
                key, ref('Fixture Key Custodian', f'{kind}-{uid}-ver'), proof.bp03,
                ref('BP05 Evidence Trust Authority', 'revocation-rule'), 10, 90,
            )
            store = PolicyStore(db, identity=identity, artifact_class=kind, authority=proof.authority, create=True)
            change = Change('issue', 'issue', tp, None, 10, proof.authority,
                            ref('Fixture Authorization', f'issue-{uid}'), proof.bp03)
            checkpoint = store.apply(selected=change, observed=change).checkpoint
            return tp, store, checkpoint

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

    def _exec_auth(self, cmd, *, purpose, now):
        authz = seal_exec(es.ExecutionAuthorization(
            ref(gs.GRANT_OWNER, f'exec-auth-{cmd.request}'),
            self.grant_authority,
            cmd.reference,
            self.exec_lineage,
            now,
            now + 5,
            'allowed',
        ))
        auth_frame = self.frame(
            policy=self.exec_authority, subject=self.exec_scope, execution=cmd.reference,
            artifact=authz.reference, artifact_class='execution-authorization',
            issuer=self.grant_authority, purpose=purpose, reader=self.exec_authority,
            lineage=self.exec_lineage.principal, now=now,
        )
        return authz, auth_frame

    def _build_four_stage_history(self, *, settle_unresolved=False):
        # Stage 1 (B02): WorkOrderAdmissionStore
        adm_scope = ref('BP03 Admission Domain', 'adm-domain-b18')
        adm_auth = ref(adm.ADMISSION_OWNER, 'bp03-adm-auth-b18')
        proj_auth = ref(adm.COMMERCIAL_PROJECTION_OWNER, 'bp03-proj-b18')
        comm_issuer = ref('BusinessApplication Authority', 'ba-comm-b18')
        adm_store = adm.WorkOrderAdmissionStore(
            self.folder / 'admission.sqlite3',
            scope=adm_scope, authority=adm_auth, lineage=self.acc_lineage, create=True,
        )
        comm_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 10, 10, 80)
        req_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 8, 15, 70)
        intent = seal_adm(adm.CommercialIntentSnapshot(
            ref(adm.COMMERCIAL_PROJECTION_OWNER, 'intent-b18'), proj_auth, comm_issuer,
            self.acc_lineage, 'work-order-exec', comm_bounds, 20, 60,
        ))
        grant_snap = seal_grant(gs.CommercialGrantSnapshot(
            ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gsnap-b18'), proj_auth, comm_issuer,
            self.acc_lineage, comm_bounds, 'active', 20, 60,
        ))
        grant_status = seal_adm(adm.CommercialGrantStatusSnapshot(
            ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gstat-b18'), proj_auth, comm_issuer,
            grant_snap.reference, self.acc_lineage, 'active', 20, 60,
        ))
        policy = seal_adm(adm.AdmissionPolicyRecord(
            ref(adm.ADMISSION_OWNER, 'pol-b18'), adm_auth, adm_scope,
            self.acc_lineage, comm_bounds, 'allow', 10, 75,
        ))
        adm_req = seal_adm(adm.WorkOrderAdmissionRequest(
            ref(adm.ADMISSION_OWNER, 'cmd-adm-b18'), adm_scope, adm_auth, self.acc_lineage,
            self.actor, 'wo-1', 'adm-dec-b18', intent.reference, grant_snap.reference,
            grant_status.reference, policy.reference, 'work-order-exec', req_bounds,
            'req-adm-b18', None, 20,
        ))
        adm_eval_auth = seal_adm(adm.AdmissionEvaluationAuthorization(
            ref(adm.ADMISSION_OWNER, 'auth-adm-b18'), adm_auth, adm_req.reference,
            self.acc_lineage, 20, 25, 'allowed',
        ))
        adm_common = dict(
            policy=adm_scope, subject=adm_req.reference, execution=adm_auth,
            purpose=adm.EVALUATE_PURPOSE, reader=adm_auth, lineage=self.acc_lineage.principal, now=20,
        )
        adm_receipt = adm_store.evaluate_admission(
            selected=adm_req, observed=adm_req,
            authorization=adm_eval_auth,
            authorization_frame=self.frame(
                artifact=adm_eval_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
                issuer=adm_auth, **adm_common,
            ),
            intent_snapshot=intent,
            intent_frame=self.frame(
                artifact=intent.reference, artifact_class='CommercialIntentSnapshot',
                issuer=proj_auth, **adm_common,
            ),
            grant_snapshot=grant_snap,
            grant_frame=self.frame(
                artifact=grant_snap.reference, artifact_class='CommercialGrantSnapshot',
                issuer=proj_auth, **adm_common,
            ),
            grant_status=grant_status,
            grant_status_frame=self.frame(
                artifact=grant_status.reference, artifact_class='CommercialGrantStatusSnapshot',
                issuer=proj_auth, **adm_common,
            ),
            policy=policy,
            policy_frame=self.frame(
                artifact=policy.reference, artifact_class='AdmissionPolicyRecord',
                issuer=adm_auth, **adm_common,
            ),
            now=20, verify=self.verify,
        )
        admitted = adm_store.read_current_admitted(
            'adm-dec-b18', reader=self.actor, now=20,
            read_frame=self.frame(
                policy=adm_scope, subject=adm_auth, execution=adm_auth,
                artifact=adm_receipt.reference, artifact_class='WorkOrderAdmissionReadProof',
                issuer=adm_auth, purpose=adm.READ_CURRENT_PURPOSE, reader=self.actor,
                lineage=self.acc_lineage.principal, now=20,
            ),
            verify=self.verify,
        )

        # Stage 2 (B03): TwoTierGrantStore (WO grant + root grant + child grant)
        grant_scope = ref('BP03 Grant Domain', 'grant-domain-b18')
        grant_store = gs.TwoTierGrantStore(
            self.folder / 'grants.sqlite3',
            scope=grant_scope, authority=self.grant_authority, work_order_identity='wo-1',
            lineage=self.acc_lineage, create=True,
        )
        wo_gcmd = seal_grant(gs.IssueWorkOrderGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-wog'), grant_scope, self.grant_authority, self.acc_lineage,
            'wo-1', 'wo-grant-1', grant_snap.reference, self.actor,
            ref('BP03 Proposal', 'prop-wo'), req_bounds, 'wo-grant', 'req-wog', 20,
        ))
        wo_gov = seal_grant(gs.GrantGovernanceAuthorization(
            ref(gs.GRANT_OWNER, 'gov-wog'), self.grant_authority, wo_gcmd.reference, self.acc_lineage, 20, 25, 'allowed',
        ))
        wo_grec = grant_store.issue_work_order_grant(
            selected=wo_gcmd, observed=wo_gcmd, commercial_snapshot=grant_snap,
            authorization=wo_gov,
            auth_frame=self.frame(
                policy=self.grant_authority, subject=grant_scope, execution=wo_gcmd.reference,
                artifact=wo_gov.reference, artifact_class='grant-authorization',
                issuer=self.grant_authority, purpose=gs.ISSUE_WO_PURPOSE, reader=self.grant_authority,
                lineage=self.acc_lineage.principal, now=20,
            ),
            lineage_ref=self.acc_lineage.principal, now=20, verify=self.verify,
        )
        root_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 4, 18, 60)
        root_gcmd = seal_grant(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-rg'), grant_scope, self.grant_authority, self.acc_lineage,
            'wo-1', 'run-root-1', 'root', None, 'root-grant-1',
            grant_snap.reference, wo_grec.grant.reference, None, self.actor,
            ref('BP03 Proposal', 'prop-root'), root_bounds, 'root-grant', 'req-rg', 20,
        ))
        root_gov = seal_grant(gs.GrantGovernanceAuthorization(
            ref(gs.GRANT_OWNER, 'gov-rg'), self.grant_authority, root_gcmd.reference, self.acc_lineage, 20, 25, 'allowed',
        ))
        root_grec = grant_store.issue_run_grant(
            selected=root_gcmd, observed=root_gcmd, commercial_snapshot=grant_snap,
            authorization=root_gov,
            auth_frame=self.frame(
                policy=self.grant_authority, subject=grant_scope, execution=root_gcmd.reference,
                artifact=root_gov.reference, artifact_class='grant-authorization',
                issuer=self.grant_authority, purpose=gs.ISSUE_RUN_PURPOSE, reader=self.grant_authority,
                lineage=self.acc_lineage.principal, now=20,
            ),
            lineage_ref=self.acc_lineage.principal, now=20, verify=self.verify,
        )
        child_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 2, 18, 55)
        child_gcmd = seal_grant(gs.IssueRunGrantCommand(
            ref(gs.GRANT_OWNER, 'cmd-cg'), grant_scope, self.grant_authority, self.acc_lineage,
            'wo-1', 'run-child-1', 'child', 'run-root-1', 'child-grant-1',
            grant_snap.reference, wo_grec.grant.reference, root_grec.grant.reference, self.actor,
            ref('BP03 Proposal', 'prop-child'), child_bounds, 'child-grant', 'req-cg', 20,
        ))
        child_gov = seal_grant(gs.GrantGovernanceAuthorization(
            ref(gs.GRANT_OWNER, 'gov-cg'), self.grant_authority, child_gcmd.reference, self.acc_lineage, 20, 25, 'allowed',
        ))
        child_grec = grant_store.issue_run_grant(
            selected=child_gcmd, observed=child_gcmd, commercial_snapshot=grant_snap,
            authorization=child_gov,
            auth_frame=self.frame(
                policy=self.grant_authority, subject=grant_scope, execution=child_gcmd.reference,
                artifact=child_gov.reference, artifact_class='grant-authorization',
                issuer=self.grant_authority, purpose=gs.ISSUE_RUN_PURPOSE, reader=self.grant_authority,
                lineage=self.acc_lineage.principal, now=20,
            ),
            lineage_ref=self.acc_lineage.principal, now=20, verify=self.verify,
        )

        # Stage 3 (B04): ExecutionLifecycleStore
        exec_store = es.ExecutionLifecycleStore(
            self.folder / 'execution.sqlite3',
            scope=self.exec_scope, authority=self.exec_authority, control_authority=self.ctrl_authority,
            lineage=self.exec_lineage, create=True,
        )
        bp01_adm = seal_exec(es.AdmissionDecision(
            ref(es.BP01_OWNER, 'bp01-adm-b18'), self.exec_authority, self.exec_scope,
            self.exec_lineage, wo_grec.grant.reference, root_grec.grant.reference,
            admitted.outcome, 20, admitted.expires_at,
        ))
        c1 = seal_exec(es.CreateWorkOrderCommand(
            ref(es.BP01_OWNER, 'cmd-c1'), self.exec_scope, self.exec_authority, self.exec_lineage,
            bp01_adm.reference, wo_grec.grant.reference, root_grec.grant.reference,
            admitted.planned_work_order_identity, 'run-root-1', 'req-c1', None, 20,
        ))
        a1, af1 = self._exec_auth(c1, purpose=es.CREATE_PURPOSE, now=20)
        r1 = exec_store.create_work_order(
            selected=c1, observed=c1, admission=bp01_adm,
            admission_frame=self.frame(
                policy=self.exec_authority, subject=self.exec_scope, execution=c1.reference,
                artifact=bp01_adm.reference, artifact_class='execution-admission',
                issuer=self.exec_authority, purpose=es.CREATE_PURPOSE, reader=self.exec_authority,
                lineage=self.exec_lineage.principal, now=20,
            ),
            authorization=a1, auth_frame=af1, lineage_ref=self.exec_lineage.principal, now=20, verify=self.verify,
        )

        c2 = seal_exec(es.ActivateRunCommand(
            ref(es.BP01_OWNER, 'cmd-c2'), self.exec_scope, self.exec_authority, self.exec_lineage,
            'wo-1', 'run-root-1', 'req-c2', r1.target_run.reference, 21,
        ))
        a2, af2 = self._exec_auth(c2, purpose=es.ACTIVATE_PURPOSE, now=21)
        r2 = exec_store.activate_run(
            selected=c2, observed=c2, authorization=a2, auth_frame=af2,
            lineage_ref=self.exec_lineage.principal, now=21, verify=self.verify,
        )

        if settle_unresolved:
            cu = seal_exec(es.SettleRunCommand(
                ref(es.BP01_OWNER, 'cmd-cu'), self.exec_scope, self.exec_authority, self.exec_lineage,
                'wo-1', 'run-root-1', 'unresolved', True, 'unknown-provider-effect',
                'req-cu', r2.target_run.reference, 22,
            ))
            au, afu = self._exec_auth(cu, purpose=es.SETTLE_PURPOSE, now=22)
            ru = exec_store.settle_run(
                selected=cu, observed=cu, authorization=au, auth_frame=afu,
                lineage_ref=self.exec_lineage.principal, now=22, verify=self.verify,
            )
            return exec_store, (r1, r2, ru)

        c3 = seal_exec(es.SpawnChildCommand(
            ref(es.BP01_OWNER, 'cmd-c3'), self.exec_scope, self.exec_authority, self.exec_lineage,
            'wo-1', 'run-root-1', 'run-child-1', child_grec.grant.reference,
            'req-c3', r2.target_run.reference, None, 22,
        ))
        a3, af3 = self._exec_auth(c3, purpose=es.SPAWN_PURPOSE, now=22)
        r3 = exec_store.spawn_child(
            selected=c3, observed=c3, authorization=a3, auth_frame=af3,
            lineage_ref=self.exec_lineage.principal, now=22, verify=self.verify,
        )

        c4 = seal_exec(es.ActivateRunCommand(
            ref(es.BP01_OWNER, 'cmd-c4'), self.exec_scope, self.exec_authority, self.exec_lineage,
            'wo-1', 'run-child-1', 'req-c4', r3.target_run.reference, 23,
        ))
        a4, af4 = self._exec_auth(c4, purpose=es.ACTIVATE_PURPOSE, now=23)
        r4 = exec_store.activate_run(
            selected=c4, observed=c4, authorization=a4, auth_frame=af4,
            lineage_ref=self.exec_lineage.principal, now=23, verify=self.verify,
        )

        c5 = seal_exec(es.ControlCommand(
            ref(es.BP01_OWNER, 'cmd-c5'), self.exec_scope, self.exec_authority, self.ctrl_authority,
            self.exec_lineage, 'work_order', 'wo-1', 'wo-1', 'suspend', 'protective-pause',
            'req-c5', r4.work_order.reference, 24,
        ))
        a5, af5 = self._exec_auth(c5, purpose=es.CONTROL_PURPOSE, now=24)
        r5 = exec_store.apply_control(
            selected=c5, observed=c5, authorization=a5, auth_frame=af5,
            lineage_ref=self.exec_lineage.principal, now=24, verify=self.verify,
        )

        c6 = seal_exec(es.ControlCommand(
            ref(es.BP01_OWNER, 'cmd-c6'), self.exec_scope, self.exec_authority, self.ctrl_authority,
            self.exec_lineage, 'work_order', 'wo-1', 'wo-1', 'resume', 'resume-after-check',
            'req-c6', r5.work_order.reference, 25,
        ))
        a6, af6 = self._exec_auth(c6, purpose=es.CONTROL_PURPOSE, now=25)
        r6 = exec_store.apply_control(
            selected=c6, observed=c6, authorization=a6, auth_frame=af6,
            lineage_ref=self.exec_lineage.principal, now=25, verify=self.verify,
        )

        c7 = seal_exec(es.SettleRunCommand(
            ref(es.BP01_OWNER, 'cmd-c7'), self.exec_scope, self.exec_authority, self.exec_lineage,
            'wo-1', 'run-child-1', 'succeeded', False, 'child-done',
            'req-c7', r4.target_run.reference, 26,
        ))
        a7, af7 = self._exec_auth(c7, purpose=es.SETTLE_PURPOSE, now=26)
        r7 = exec_store.settle_run(
            selected=c7, observed=c7, authorization=a7, auth_frame=af7,
            lineage_ref=self.exec_lineage.principal, now=26, verify=self.verify,
        )

        c8 = seal_exec(es.SettleRunCommand(
            ref(es.BP01_OWNER, 'cmd-c8'), self.exec_scope, self.exec_authority, self.exec_lineage,
            'wo-1', 'run-root-1', 'succeeded', False, 'root-done',
            'req-c8', r2.target_run.reference, 27,
        ))
        a8, af8 = self._exec_auth(c8, purpose=es.SETTLE_PURPOSE, now=27)
        r8 = exec_store.settle_run(
            selected=c8, observed=c8, authorization=a8, auth_frame=af8,
            lineage_ref=self.exec_lineage.principal, now=27, verify=self.verify,
        )

        c9 = seal_exec(es.CloseWorkOrderCommand(
            ref(es.BP01_OWNER, 'cmd-c9'), self.exec_scope, self.exec_authority, self.exec_lineage,
            'wo-1', 'succeeded', 'wo-done', 'req-c9', r6.work_order.reference, 28,
        ))
        a9, af9 = self._exec_auth(c9, purpose=es.CLOSE_PURPOSE, now=28)
        r9 = exec_store.close_work_order(
            selected=c9, observed=c9, authorization=a9, auth_frame=af9,
            lineage_ref=self.exec_lineage.principal, now=28, verify=self.verify,
        )
        return exec_store, (r1, r2, r3, r4, r5, r6, r7, r8, r9)

    def test_four_stage_first_business_loop_and_cut_reconnect(self):
        _, receipts = self._build_four_stage_history()

        # Full current observation cut
        current = obs.project_execution_observation(
            receipts,
            scope=self.exec_scope,
            authority=self.exec_authority,
            lineage=self.exec_lineage,
            work_order_identity='wo-1',
            visibility=self.default_visibility,
            current_head_ref=receipts[-1].reference,
        )
        self.assertTrue(current.is_current_cut)
        self.assertFalse(current.historical)
        self.assertEqual(current.work_order_phase, 'succeeded')
        self.assertEqual(current.as_of_sequence, 9)
        self.assertEqual(current.latest_sequence, 9)
        self.assertEqual([r.identity for r in current.runs], ['run-child-1', 'run-root-1'])
        self.assertEqual(current.unresolved_runs, ())
        self.assertEqual([p.action for p in current.protective_intents], ['suspend', 'resume'])
        # Default visibility redacts private/restricted fields
        self.assertIsNone(current.admission_ref)
        self.assertIsNone(current.work_order_grant_ref)
        self.assertTrue(all(r.grant_ref is None for r in current.runs))
        self.assertTrue(all(p.reason is None for p in current.protective_intents))
        self.assertTrue(all(d.authorization_ref is None for d in current.delta_events))
        # Immutable negative invariants
        self.assertFalse(current.authoritative_writer_created)
        self.assertFalse(current.execution_mutated)
        self.assertFalse(current.cleanup_settled)
        self.assertFalse(current.billing_settled)
        self.assertFalse(current.operation_authorization_created)

        # Point-in-time historical cut at sequence 5 (protective suspend)
        hist = obs.project_execution_observation(
            receipts,
            scope=self.exec_scope,
            authority=self.exec_authority,
            lineage=self.exec_lineage,
            work_order_identity='wo-1',
            visibility=obs.VisibilityPolicy(
                self.exec_lineage.client_application, self.exec_lineage, ('grant_ref', 'reason'),
            ),
            as_of_sequence=5,
            current_head_ref=receipts[-1].reference,
        )
        self.assertFalse(hist.is_current_cut)
        self.assertTrue(hist.historical)
        self.assertEqual(hist.work_order_phase, 'suspended')
        self.assertEqual(len(hist.protective_intents), 1)
        self.assertEqual(hist.protective_intents[0].reason, 'protective-pause')
        self.assertIsNotNone(hist.work_order_grant_ref)
        self.assertIsNone(hist.admission_ref)

        # Reconnect delta from sequence 5 -> 9
        reconnected = obs.project_execution_observation(
            receipts,
            scope=self.exec_scope,
            authority=self.exec_authority,
            lineage=self.exec_lineage,
            work_order_identity='wo-1',
            visibility=self.default_visibility,
            after_sequence=5,
            current_head_ref=receipts[-1].reference,
        )
        self.assertEqual([ev.sequence for ev in reconnected.delta_events], [6, 7, 8, 9])
        self.assertTrue(reconnected.is_current_cut)

        # Client ack never settles facts, cleanup, or billing
        ack = obs.record_client_ack(
            reconnected, ack_identity='ack-wo1-9', client_application=self.exec_lineage.client_application,
        )
        self.assertEqual(ack.acknowledged_sequence, 9)
        self.assertFalse(ack.fact_settled)
        self.assertFalse(ack.cleanup_settled)
        self.assertFalse(ack.billing_settled)
        self.assertFalse(ack.authoritative_writer_created)

    def test_unresolved_run_preserved_and_not_promoted_to_terminal(self):
        _, receipts = self._build_four_stage_history(settle_unresolved=True)
        snap = obs.project_execution_observation(
            receipts,
            scope=self.exec_scope,
            authority=self.exec_authority,
            lineage=self.exec_lineage,
            work_order_identity='wo-1',
            visibility=self.default_visibility,
        )
        self.assertFalse(snap.is_current_cut)
        self.assertTrue(snap.historical)
        self.assertEqual(snap.unresolved_runs, ('run-root-1',))
        self.assertNotEqual(snap.work_order_phase, 'succeeded')

    def test_negative_validation_tamper_and_isolation_fail_closed(self):
        _, receipts = self._build_four_stage_history(settle_unresolved=True)

        # Empty history
        with self.assertRaisesRegex(ValueError, 'observation-empty-history'):
            obs.project_execution_observation(
                (), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1', visibility=self.default_visibility,
            )

        # Out-of-range after_sequence / as_of_sequence / bool sequence
        with self.assertRaisesRegex(ValueError, 'observation-after-out-of-range'):
            obs.project_execution_observation(
                receipts, scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility, after_sequence=99,
            )
        with self.assertRaisesRegex(ValueError, 'observation-after-sequence'):
            obs.project_execution_observation(
                receipts, scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility, after_sequence=True,
            )

        # Cross-lineage visibility rejected
        bad_vis = obs.VisibilityPolicy(self.other_lineage.client_application, self.other_lineage, ())
        with self.assertRaisesRegex(ValueError, 'observation-visibility-lineage'):
            obs.project_execution_observation(
                receipts, scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1', visibility=bad_vis,
            )

        # Tampered publication payload (e.g. billing_settled=True) rejected
        bad_pub_doc = json.loads(receipts[0].publication.decode('ascii'))
        bad_pub_doc['billing_settled'] = True
        tampered = replace(receipts[0], publication=json.dumps(bad_pub_doc).encode('ascii'))
        with self.assertRaisesRegex(ValueError, 'observation-receipt-integrity'):
            obs.project_execution_observation(
                (tampered,), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1', visibility=self.default_visibility,
            )

        # Duplicate event rejected
        with self.assertRaisesRegex(ValueError, 'observation-duplicate-event'):
            obs.project_execution_observation(
                (receipts[0], receipts[0]), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1', visibility=self.default_visibility,
            )

        # Cross-client ack rejected
        snap = obs.project_execution_observation(
            receipts, scope=self.exec_scope, authority=self.exec_authority,
            lineage=self.exec_lineage, work_order_identity='wo-1', visibility=self.default_visibility,
        )
        with self.assertRaisesRegex(ValueError, 'observation-ack-client-mismatch'):
            obs.record_client_ack(
                snap, ack_identity='ack-bad', client_application=self.other_lineage.client_application,
            )

    def test_review_regressions_p1_p2_p3_fail_closed(self):
        _, receipts = self._build_four_stage_history()

        # P1-1: Truncated history (only trailing CloseWorkOrder receipt) rejected
        with self.assertRaisesRegex(ValueError, 'observation-history-replay:execution-unknown-target'):
            obs.project_execution_observation(
                (receipts[-1],), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility, current_head_ref=receipts[-1].reference,
            )

        # P1-1: Skipped intermediate receipt (gap in expected_previous) rejected
        with self.assertRaisesRegex(ValueError, 'observation-history-replay:'):
            obs.project_execution_observation(
                (receipts[0], receipts[2]), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )

        # P1-1: Out-of-order receipts rejected
        with self.assertRaisesRegex(ValueError, 'observation-history-replay:execution-unknown-target'):
            obs.project_execution_observation(
                (receipts[1], receipts[0]), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )

        # P2-1: Tampered command field without recomputing command digest rejected
        tampered_cmd_receipt = replace(
            receipts[1],
            command=replace(receipts[1].command, issued_at=receipts[0].command.issued_at),
        )
        with self.assertRaisesRegex(ValueError, 'observation-receipt-command-invalid'):
            obs.project_execution_observation(
                (receipts[0], tampered_cmd_receipt), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )

        # P2-1: Forged authorization owner rejected
        bad_auth_receipt = replace(
            receipts[0],
            authorization=ref(es.BP01_OWNER, 'forged-auth'),
        )
        with self.assertRaisesRegex(ValueError, 'observation-receipt-authorization'):
            obs.project_execution_observation(
                (bad_auth_receipt,), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )

        # P2-1: Tampered WorkOrderState phase rejected
        tampered_wo_receipt = replace(
            receipts[0],
            work_order=replace(receipts[0].work_order, phase='succeeded'),
        )
        with self.assertRaisesRegex(ValueError, 'observation-receipt-integrity'):
            obs.project_execution_observation(
                (tampered_wo_receipt,), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )

        # P2-2: Unknown key injection and bool/int confusion in publication rejected
        injected_pub = json.loads(receipts[0].publication.decode('ascii'))
        injected_pub['injected_evil'] = {'production_ready': True}
        injected_pub['affected_runs'][0]['cancellation_requested'] = 0
        injected_receipt = replace(
            receipts[0],
            publication=json.dumps(injected_pub).encode('ascii'),
        )
        with self.assertRaisesRegex(ValueError, 'observation-receipt-integrity'):
            obs.project_execution_observation(
                (injected_receipt,), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )

        # P2-3: record_client_ack rejects tampered snapshot and bool as_of_sequence
        valid_snap = obs.project_execution_observation(
            receipts, scope=self.exec_scope, authority=self.exec_authority,
            lineage=self.exec_lineage, work_order_identity='wo-1',
            visibility=self.default_visibility, current_head_ref=receipts[-1].reference,
        )
        with self.assertRaisesRegex(ValueError, 'observation-ack-sequence'):
            obs.record_client_ack(
                replace(valid_snap, as_of_sequence=True),
                ack_identity='ack-bool',
                client_application=self.exec_lineage.client_application,
            )
        with self.assertRaisesRegex(ValueError, 'observation-ack-digest'):
            obs.record_client_ack(
                replace(valid_snap, work_order_phase='failed'),
                ack_identity='ack-tamper-phase',
                client_application=self.exec_lineage.client_application,
            )
        with self.assertRaisesRegex(ValueError, 'observation-ack-digest'):
            obs.record_client_ack(
                replace(valid_snap, observation_digest='bogus'),
                ack_identity='ack-tamper-digest',
                client_application=self.exec_lineage.client_application,
            )

        # P3-1: Duplicate request rejected even with distinct event reference
        dup_req_cmd = seal_exec(replace(
            receipts[1].command,
            reference=ref(es.BP01_OWNER, 'cmd-dup-req'),
            request=receipts[0].command.request,
        ))
        dup_req_receipt = replace(
            receipts[1],
            reference=ref(es.BP01_OWNER, 'event-cmd-dup-req'),
            command=dup_req_cmd,
        )
        with self.assertRaisesRegex(ValueError, 'observation-duplicate-request'):
            obs.project_execution_observation(
                (receipts[0], dup_req_receipt), scope=self.exec_scope, authority=self.exec_authority,
                lineage=self.exec_lineage, work_order_identity='wo-1',
                visibility=self.default_visibility,
            )


if __name__ == '__main__':
    unittest.main()
