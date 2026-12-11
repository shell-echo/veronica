"""First runnable business-loop runtime (AP00 Option A) over independent per-owner r36 SQLite stores."""

from __future__ import annotations

from pathlib import Path
import threading

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.trust_runtime import LocalHmacTrustRuntime

from admission_r36 import admission_store as adm
from capability_grant_r36 import grant_store as gs
from capacity_r36 import capacity_store as caps
from context_r36 import context_store as ctxs
from contract_subject_r36 import test_kernel_freeze_predecessors as pred_fixture
from credential_r36 import credential_store as creds
from data_handling_r36 import common as dhc
from data_handling_r36 import handling_store as dhs
from dispatch_r36 import dispatch_store as disps
from evidence_trust_r36.test_model import ref
from execution_lifecycle_r36 import execution_store as es
from observation_r36 import projector as obs
from operability_reliability_r36 import ops_stores as ops
from provider_convergence_r36 import convergence_store as convs
from shared_store_r36.sqlite_tx import open_uri_transaction
from technical_accounting_r36 import common as acc


def _seal_adm(record):
    return pred_fixture.seal(record, adm.admission_digest)


def _seal_grant(record):
    return pred_fixture.seal(record, gs.grant_digest)


def _seal_exec(record):
    return pred_fixture.seal(record, es.content_digest)


class FirstLoopPlatformRuntime:
    """Orchestrates 10 independent per-owner SQLite stores + derived-only B18 observation.

    Each authority owns its own dedicated SQLite file (zero shared write DB, zero cross-owner
    joint transactions). Reopening an existing data_dir verifies every store via full history replay.
    """

    STORE_FILES = (
        'bp03_admission.sqlite',
        'bp03_grants.sqlite',
        'bp01_execution.sqlite',
        'bp03_credential.sqlite',
        'bp03r2_handling.sqlite',
        'bp01_context.sqlite',
        'bp04_capacity.sqlite',
        'bp04_dispatch.sqlite',
        'bp04_convergence.sqlite',
        'bp04_handoff.sqlite',
    )

    def __init__(self, data_dir: Path, *, work_order_identity: str = 'wo-loop-1') -> None:
        self.data_dir = Path(data_dir).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.work_order_identity = work_order_identity
        self._lock = threading.RLock()
        self.trust = LocalHmacTrustRuntime()

        # Canonical shared lineage (single tenant/principal for positive path; separate other_lineage for negative isolation)
        self.acc_lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'biz-app-1'),
            ref(acc.LINEAGE_OWNER, 'client-app-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.exec_lineage = es.ExecutionLineage(
            self.acc_lineage.business_application,
            self.acc_lineage.client_application,
            self.acc_lineage.tenant,
            self.acc_lineage.principal,
        )
        self.data_lineage = dhc.DataLineage(
            self.acc_lineage.business_application,
            self.acc_lineage.client_application,
            self.acc_lineage.tenant,
            self.acc_lineage.principal,
        )
        self.other_data_lineage = dhc.DataLineage(
            ref(acc.LINEAGE_OWNER, 'biz-app-2'),
            ref(acc.LINEAGE_OWNER, 'client-app-2'),
            ref(acc.LINEAGE_OWNER, 'tenant-2'),
            ref(acc.LINEAGE_OWNER, 'principal-2'),
        )

        self.actor = ref('Operation Actor Authority', 'actor-loop-1')
        self.reader = ref('First Loop Consumer', 'consumer-loop-1')
        self.bp03_issuer = ref(dhc.BP03_AUTH_OWNER, 'bp03-issuer-loop')

        # Per-owner scopes & authorities
        self.adm_scope = ref('BP03 Admission Domain', 'adm-domain-loop')
        self.adm_auth = ref(adm.ADMISSION_OWNER, 'bp03-adm-auth-loop')
        self.proj_auth = ref(adm.COMMERCIAL_PROJECTION_OWNER, 'bp03-proj-loop')
        self.comm_issuer = ref('BusinessApplication Authority', 'ba-comm-loop')

        self.grant_scope = ref('BP03 Grant Domain', 'grant-domain-loop')
        self.grant_auth = ref(gs.GRANT_OWNER, 'bp03-grant-auth-loop')

        self.exec_scope = ref('BP01 Execution Scope', 'exec-scope-loop')
        self.exec_auth = ref(es.BP01_OWNER, 'bp01-exec-auth-loop')
        self.ctrl_auth = ref(es.CONTROL_OWNER, 'bp01-ctrl-auth-loop')

        self.cred_scope = ref('BP03 Credential Scope', 'cred-scope-loop')
        self.cred_auth = ref(creds.CREDENTIAL_OWNER, 'bp03-cred-auth-loop')

        self.handling_scope = ref('BP03R2 Handling Scope', 'handling-scope-loop')
        self.handling_auth = ref(dhc.HANDLING_OWNER, 'bp03r2-handling-auth-loop')

        self.ctx_scope = ref('BP01 Context Scope', 'ctx-scope-loop')
        self.ctx_auth = ref(ctxs.CONTEXT_OWNER, 'bp01-ctx-auth-loop')

        self.cap_scope = ref('BP04 Capacity Scope', 'cap-scope-loop')
        self.cap_auth = ref(caps.CAPACITY_OWNER, 'bp04-cap-auth-loop')

        self.disp_scope = ref('BP04 Dispatch Scope', 'disp-scope-loop')
        self.disp_auth = ref(disps.DISPATCH_OWNER, 'bp04-disp-auth-loop')

        self.conv_scope = ref('BP04 Convergence Scope', 'conv-scope-loop')
        self.conv_auth = ref(convs.CONVERGENCE_OWNER, 'bp04-conv-auth-loop')

        self.handoff_scope = ref('BP04 Handoff Scope', 'handoff-scope-loop')
        self.handoff_auth = ref(ops.HANDOFF_OWNER, 'bp04-handoff-auth-loop')

        # Initialize or reopen each independent SQLite authority store
        self.adm_store = adm.WorkOrderAdmissionStore(
            self.data_dir / 'bp03_admission.sqlite',
            scope=self.adm_scope, authority=self.adm_auth, lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp03_admission.sqlite').exists(),
        )
        self.grant_store = gs.TwoTierGrantStore(
            self.data_dir / 'bp03_grants.sqlite',
            scope=self.grant_scope, authority=self.grant_auth,
            work_order_identity=self.work_order_identity, lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp03_grants.sqlite').exists(),
        )
        self.exec_store = es.ExecutionLifecycleStore(
            self.data_dir / 'bp01_execution.sqlite',
            scope=self.exec_scope, authority=self.exec_auth, control_authority=self.ctrl_auth,
            lineage=self.exec_lineage,
            create=not (self.data_dir / 'bp01_execution.sqlite').exists(),
        )
        self.cred_store = creds.CredentialGrantStore(
            self.data_dir / 'bp03_credential.sqlite',
            scope=self.cred_scope, authority=self.cred_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp03_credential.sqlite').exists(),
        )
        self.handling_store = dhs.DataHandlingStore(
            self.data_dir / 'bp03r2_handling.sqlite',
            scope=self.handling_scope, authority=self.handling_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp03r2_handling.sqlite').exists(),
        )
        self.ctx_store = ctxs.ContextHistoryStore(
            self.data_dir / 'bp01_context.sqlite',
            scope=self.ctx_scope, authority=self.ctx_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp01_context.sqlite').exists(),
        )
        self.cap_store = caps.CapacityReservationStore(
            self.data_dir / 'bp04_capacity.sqlite',
            scope=self.cap_scope, authority=self.cap_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp04_capacity.sqlite').exists(),
        )
        self.disp_store = disps.DispatchKnowledgeStore(
            self.data_dir / 'bp04_dispatch.sqlite',
            scope=self.disp_scope, authority=self.disp_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp04_dispatch.sqlite').exists(),
        )
        self.conv_store = convs.ProviderConvergenceStore(
            self.data_dir / 'bp04_convergence.sqlite',
            scope=self.conv_scope, authority=self.conv_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp04_convergence.sqlite').exists(),
        )
        self.handoff_store = ops.ResourceHandoffStore(
            self.data_dir / 'bp04_handoff.sqlite',
            scope=self.handoff_scope, authority=self.handoff_auth, lineage=self.data_lineage,
            create=not (self.data_dir / 'bp04_handoff.sqlite').exists(),
        )

    def close(self) -> None:
        with self._lock:
            self.trust.close()

    def _b13_auth(self, store, cmd, purpose: str, now: int, lineage=None, *, fmt: str = None, auth_class: str = None):
        lin = self.data_lineage if lineage is None else lineage
        record_fmt = store.FORMAT if fmt is None else fmt
        record_auth_class = store.AUTH_CLASS if auth_class is None else auth_class
        auth = dhc.seal_record(
            dhc.ActionAuthorization(
                ref(dhc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
                self.bp03_issuer,
                cmd.reference,
                lin,
                now,
                now + 50,
                'allowed',
            ),
            record_fmt,
        )
        frame = self.trust.make_frame(
            policy_ref=store._authority,
            scope=store._scope,
            execution=cmd.reference,
            artifact=auth.reference,
            artifact_class=record_auth_class,
            issuer=self.bp03_issuer,
            purpose=purpose,
            reader=store._authority,
            lineage_principal=lin.principal,
            now=now,
        )
        return auth, frame

    def health(self) -> dict:
        with self._lock:
            stores_present = [name for name in self.STORE_FILES if (self.data_dir / name).is_file()]
            return {
                'status': 'ok',
                'data_dir': str(self.data_dir),
                'independent_store_count': len(stores_present),
                'independent_stores': stores_present,
                'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
                'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
                'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
                'production_approved': PRODUCTION_APPROVED,
            }

    # ------------------------------------------------------------------
    # Target 1: Admission -> TwoTierGrant -> WorkOrder & root AgentRun
    # ------------------------------------------------------------------
    def step1_admit_grant_and_create_work_order(self, *, now: int = 20) -> dict:
        with self._lock, self.trust.frame_scope():
            comm_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 10, 10, 200)
            req_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 8, 15, 180)
            intent = _seal_adm(adm.CommercialIntentSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'intent-loop'), self.proj_auth, self.comm_issuer,
                self.acc_lineage, 'work-order-exec', comm_bounds, 20, 150,
            ))
            grant_snap = _seal_grant(gs.CommercialGrantSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gsnap-loop'), self.proj_auth, self.comm_issuer,
                self.acc_lineage, comm_bounds, 'active', 20, 150,
            ))
            grant_status = _seal_adm(adm.CommercialGrantStatusSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gstat-loop'), self.proj_auth, self.comm_issuer,
                grant_snap.reference, self.acc_lineage, 'active', 20, 150,
            ))
            policy = _seal_adm(adm.AdmissionPolicyRecord(
                ref(adm.ADMISSION_OWNER, 'pol-loop'), self.adm_auth, self.adm_scope,
                self.acc_lineage, comm_bounds, 'allow', 10, 190,
            ))
            adm_req = _seal_adm(adm.WorkOrderAdmissionRequest(
                ref(adm.ADMISSION_OWNER, 'cmd-adm-loop'), self.adm_scope, self.adm_auth, self.acc_lineage,
                self.actor, self.work_order_identity, 'adm-dec-loop', intent.reference, grant_snap.reference,
                grant_status.reference, policy.reference, 'work-order-exec', req_bounds,
                'req-adm-loop', None, now,
            ))
            adm_eval_auth = _seal_adm(adm.AdmissionEvaluationAuthorization(
                ref(adm.ADMISSION_OWNER, 'auth-adm-loop'), self.adm_auth, adm_req.reference,
                self.acc_lineage, now, now + 50, 'allowed',
            ))
            adm_common = dict(
                policy_ref=self.adm_scope, scope=adm_req.reference, execution=self.adm_auth,
                purpose=adm.EVALUATE_PURPOSE, reader=self.adm_auth,
                lineage_principal=self.acc_lineage.principal, now=now,
            )
            adm_receipt = self.adm_store.evaluate_admission(
                selected=adm_req, observed=adm_req,
                authorization=adm_eval_auth,
                authorization_frame=self.trust.make_frame(
                    artifact=adm_eval_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
                    issuer=self.adm_auth, **adm_common,
                ),
                intent_snapshot=intent,
                intent_frame=self.trust.make_frame(
                    artifact=intent.reference, artifact_class='CommercialIntentSnapshot',
                    issuer=self.proj_auth, **adm_common,
                ),
                grant_snapshot=grant_snap,
                grant_frame=self.trust.make_frame(
                    artifact=grant_snap.reference, artifact_class='CommercialGrantSnapshot',
                    issuer=self.proj_auth, **adm_common,
                ),
                grant_status=grant_status,
                grant_status_frame=self.trust.make_frame(
                    artifact=grant_status.reference, artifact_class='CommercialGrantStatusSnapshot',
                    issuer=self.proj_auth, **adm_common,
                ),
                policy=policy,
                policy_frame=self.trust.make_frame(
                    artifact=policy.reference, artifact_class='AdmissionPolicyRecord',
                    issuer=self.adm_auth, **adm_common,
                ),
                now=now, verify=self.trust.verify,
            )

            wo_gcmd = _seal_grant(gs.IssueWorkOrderGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-wog-loop'), self.grant_scope, self.grant_auth, self.acc_lineage,
                self.work_order_identity, 'wo-grant-loop', grant_snap.reference, self.actor,
                ref('BP03 Proposal', 'prop-wo-loop'), req_bounds, 'wo-grant', 'req-wog-loop', now,
            ))
            wo_gov = _seal_grant(gs.GrantGovernanceAuthorization(
                ref(gs.GRANT_OWNER, 'gov-wog-loop'), self.grant_auth, wo_gcmd.reference,
                self.acc_lineage, now, now + 50, 'allowed',
            ))
            wo_grec = self.grant_store.issue_work_order_grant(
                selected=wo_gcmd, observed=wo_gcmd, commercial_snapshot=grant_snap,
                authorization=wo_gov,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.grant_auth, scope=self.grant_scope, execution=wo_gcmd.reference,
                    artifact=wo_gov.reference, artifact_class='grant-authorization',
                    issuer=self.grant_auth, purpose=gs.ISSUE_WO_PURPOSE, reader=self.grant_auth,
                    lineage_principal=self.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.acc_lineage.principal, now=now, verify=self.trust.verify,
            )

            root_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 4, 18, 160)
            root_gcmd = _seal_grant(gs.IssueRunGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-rg-loop'), self.grant_scope, self.grant_auth, self.acc_lineage,
                self.work_order_identity, 'run-root-1', 'root', None, 'root-grant-loop',
                grant_snap.reference, wo_grec.grant.reference, None, self.actor,
                ref('BP03 Proposal', 'prop-root-loop'), root_bounds, 'root-grant', 'req-rg-loop', now,
            ))
            root_gov = _seal_grant(gs.GrantGovernanceAuthorization(
                ref(gs.GRANT_OWNER, 'gov-rg-loop'), self.grant_auth, root_gcmd.reference,
                self.acc_lineage, now, now + 50, 'allowed',
            ))
            root_grec = self.grant_store.issue_run_grant(
                selected=root_gcmd, observed=root_gcmd, commercial_snapshot=grant_snap,
                authorization=root_gov,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.grant_auth, scope=self.grant_scope, execution=root_gcmd.reference,
                    artifact=root_gov.reference, artifact_class='grant-authorization',
                    issuer=self.grant_auth, purpose=gs.ISSUE_RUN_PURPOSE, reader=self.grant_auth,
                    lineage_principal=self.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.acc_lineage.principal, now=now, verify=self.trust.verify,
            )

            bp01_adm = _seal_exec(es.AdmissionDecision(
                ref(es.BP01_OWNER, 'bp01-adm-loop'), self.exec_auth, self.exec_scope,
                self.exec_lineage, wo_grec.grant.reference, root_grec.grant.reference,
                adm_receipt.decision.outcome, now, adm_receipt.decision.expires_at,
            ))
            c1 = _seal_exec(es.CreateWorkOrderCommand(
                ref(es.BP01_OWNER, 'cmd-create-wo-1'), self.exec_scope, self.exec_auth, self.exec_lineage,
                bp01_adm.reference, wo_grec.grant.reference, root_grec.grant.reference,
                self.work_order_identity, 'run-root-1', 'req-create-wo-1', None, now,
            ))
            exec_authz = _seal_exec(es.ExecutionAuthorization(
                ref(es.BP03_POLICY_OWNER, 'auth-create-wo-1'), self.bp03_issuer,
                c1.reference, self.exec_lineage, now, now + 50, 'allowed',
            ))
            exec_rcpt = self.exec_store.create_work_order(
                selected=c1, observed=c1, admission=bp01_adm,
                admission_frame=self.trust.make_frame(
                    policy_ref=self.exec_auth, scope=self.exec_scope, execution=c1.reference,
                    artifact=bp01_adm.reference, artifact_class='execution-admission',
                    issuer=self.exec_auth, purpose=es.CREATE_PURPOSE, reader=self.exec_auth,
                    lineage_principal=self.exec_lineage.principal, now=now,
                ),
                authorization=exec_authz,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.exec_auth, scope=self.exec_scope, execution=c1.reference,
                    artifact=exec_authz.reference, artifact_class='execution-authorization',
                    issuer=self.bp03_issuer, purpose=es.CREATE_PURPOSE, reader=self.exec_auth,
                    lineage_principal=self.exec_lineage.principal, now=now,
                ),
                lineage_ref=self.exec_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'target': 1,
                'work_order_identity': self.work_order_identity,
                'admission_ref': adm_receipt.decision.reference.identity,
                'wo_grant_ref': wo_grec.grant.reference.identity,
                'root_grant_ref': root_grec.grant.reference.identity,
                'execution_event_ref': exec_rcpt.reference.identity,
                'historical': exec_rcpt.historical,
            }

    # ------------------------------------------------------------------
    # Target 2: Governed Credential & Capacity Allocation
    # ------------------------------------------------------------------
    def step2_governed_credential_and_capacity(self, *, now: int = 25, cross_tenant: bool = False) -> dict:
        with self._lock, self.trust.frame_scope():
            lin = self.other_data_lineage if cross_tenant else self.data_lineage
            cred_cmd = creds.IssueCredentialGrantCommand(
                reference=ref('Caller', 'cmd-loop-cred-1'),
                request='req-loop-cred-1',
                scope=self.cred_scope,
                authority=self.cred_auth,
                lineage=lin,
                grant_identity='cgrant-loop-1',
                credential_ref=ref('Credential Vault Owner', 'vault-cred-1'),
                work_order_ref=ref(es.BP01_OWNER, self.work_order_identity),
                agent_run_ref=ref(es.BP01_OWNER, 'run-root-1'),
                provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-loop-1'),
                purpose='provider-call',
                action='invoke',
                protocol='https-mtls',
                direction='outbound',
                one_use=True,
                remaining_uses=1,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            ca, cf = self._b13_auth(self.cred_store, cred_cmd, 'bp03-credential-grant-issue', now, lineage=lin)
            cred_rcpt = self.cred_store.issue_grant(
                selected=cred_cmd, observed=cred_cmd, authorization=ca, auth_frame=cf,
                lineage_ref=lin.principal, now=now, verify=self.trust.verify,
            )

            cap_cmd = caps.AdmitCapacityCommand(
                reference=ref('Caller', 'cmd-loop-cap-1'),
                request='req-loop-cap-1',
                scope=self.cap_scope,
                authority=self.cap_auth,
                lineage=self.data_lineage,
                reservation_identity='capres-loop-1',
                bucket_id='tenant-1-exec',
                bucket_limit=10,
                requested_units=4,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            cpa, cpf = self._b13_auth(self.cap_store, cap_cmd, 'bp04-capacity-admit', now)
            cap_rcpt = self.cap_store.admit(
                selected=cap_cmd, observed=cap_cmd, authorization=cpa, auth_frame=cpf,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'target': 2,
                'credential_state': cred_rcpt.entity.state,
                'credential_historical': cred_rcpt.historical,
                'capacity_state': cap_rcpt.entity.state,
                'capacity_held_units': cap_rcpt.entity.held_units,
                'capacity_historical': cap_rcpt.historical,
            }

    # ------------------------------------------------------------------
    # Target 3: B13 DataHandling Guard -> BP01 ContextHistory Cut & Revision
    # ------------------------------------------------------------------
    def step3_governed_context_and_handling(self, *, now: int = 30) -> dict:
        with self._lock, self.trust.frame_scope():
            subj = ref('Subject Owner', 'context-doc-1')
            dh_cmd = dhc.seal_record(
                dhs.IssueHandlingDecisionCommand(
                    reference=ref(dhs.HANDLING_OWNER, 'cmd-loop-dh-1'),
                    request='req-loop-dh-1',
                    scope=self.handling_scope,
                    authority=self.handling_auth,
                    lineage=self.data_lineage,
                    decision_identity='dh-loop-1',
                    subject_ref=subj,
                    classification_tier='internal',
                    allowed_purposes=('context-read',),
                    redaction_fields=('secret-note',),
                    outcome='permitted',
                    valid_from=10,
                    expires_at=500,
                    issued_at=now,
                ),
                dhs.HANDLING_FORMAT,
            )
            da, df = self._b13_auth(
                self.handling_store, dh_cmd, dhs.HANDLING_ISSUE_PURPOSE, now,
                fmt=dhs.HANDLING_FORMAT, auth_class='data-handling-authorization',
            )
            dh_rcpt = self.handling_store.issue_decision(
                selected=dh_cmd, observed=dh_cmd, authorization=da, auth_frame=df,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )

            cut_cmd = dhc.seal_record(
                ctxs.IssueHistoryCutCommand(
                    reference=ref(ctxs.CONTEXT_OWNER, 'cmd-loop-cut-1'),
                    request='req-loop-cut-1',
                    scope=self.ctx_scope,
                    authority=self.ctx_auth,
                    lineage=self.data_lineage,
                    work_order_identity=self.work_order_identity,
                    cut_identity='hcut-loop-1',
                    source_refs=(subj,),
                    watermark_sequence=1,
                    valid_from=10,
                    expires_at=500,
                    issued_at=now,
                ),
                ctxs.CONTEXT_FORMAT,
            )
            ca, cf = self._b13_auth(
                self.ctx_store, cut_cmd, ctxs.CUT_ISSUE_PURPOSE, now,
                fmt=ctxs.CONTEXT_FORMAT, auth_class='context-authority-authorization',
            )
            cut_rcpt = self.ctx_store.issue_history_cut(
                selected=cut_cmd, observed=cut_cmd, authorization=ca, auth_frame=cf,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )

            rev_cmd = dhc.seal_record(
                ctxs.IssueContextRevisionCommand(
                    reference=ref(ctxs.CONTEXT_OWNER, 'cmd-loop-ctxrev-1'),
                    request='req-loop-ctxrev-1',
                    scope=self.ctx_scope,
                    authority=self.ctx_auth,
                    lineage=self.data_lineage,
                    work_order_identity=self.work_order_identity,
                    context_identity='ctx-loop-1',
                    content_ref=subj,
                    handling_ref=dh_rcpt.decision.reference,
                    purpose='context-read',
                    history_cut_ref=cut_rcpt.entity.reference,
                    expected_previous=None,
                    issued_at=now,
                ),
                ctxs.CONTEXT_FORMAT,
            )
            ra, rf = self._b13_auth(
                self.ctx_store, rev_cmd, ctxs.CONTEXT_ISSUE_PURPOSE, now,
                fmt=ctxs.CONTEXT_FORMAT, auth_class='context-authority-authorization',
            )
            hf = self.trust.make_frame(
                policy_ref=self.ctx_auth,
                scope=self.ctx_scope,
                execution=rev_cmd.reference,
                artifact=dh_rcpt.decision.reference,
                artifact_class='data-handling-decision-current',
                issuer=self.handling_auth,
                purpose=ctxs.CONTEXT_ISSUE_PURPOSE,
                reader=self.ctx_auth,
                lineage_principal=self.data_lineage.principal,
                now=now,
            )
            rev_rcpt = self.ctx_store.issue_context_revision(
                selected=rev_cmd, observed=rev_cmd,
                handling=dh_rcpt.decision,
                handling_authority=self.handling_auth,
                handling_frame=hf,
                authorization=ra, auth_frame=rf,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'target': 3,
                'handling_outcome': dh_rcpt.decision.outcome,
                'history_cut_ref': cut_rcpt.entity.reference.identity,
                'context_revision_ref': rev_rcpt.entity.reference.identity,
                'historical': rev_rcpt.historical,
            }

    # ------------------------------------------------------------------
    # Target 5: Derived-Only B18 Observation from Persistent BP01 History
    # ------------------------------------------------------------------
    def _load_bp01_receipts_readonly(self) -> tuple:
        uri = (self.data_dir / 'bp01_execution.sqlite').resolve().as_uri()
        with open_uri_transaction(
            uri, write=False, create=False,
            isolation_reason='b18-read-iso', durability_reason='b18-read-dur',
            set_synchronous=True, read_commit=True,
        ) as db:
            _, _, _, receipts, _, _, _ = self.exec_store._history(db)
            return tuple(receipts.values())

    def derive_work_order_observation(self, *, after_sequence: int = 0) -> dict:
        with self._lock:
            receipts = self._load_bp01_receipts_readonly()
            vis = obs.VisibilityPolicy(
                client_application=self.exec_lineage.client_application,
                lineage=self.exec_lineage,
                exposed_fields=('reason',),
            )
            snap = obs.project_execution_observation(
                receipts,
                scope=self.exec_scope,
                authority=self.exec_auth,
                lineage=self.exec_lineage,
                work_order_identity=self.work_order_identity,
                visibility=vis,
                after_sequence=after_sequence,
            )
            ack = obs.record_client_ack(
                snap,
                ack_identity='ack-loop-1',
                client_application=self.exec_lineage.client_application,
            )
            return {
                'target': 5,
                'work_order_identity': snap.work_order_identity,
                'work_order_phase': snap.work_order_phase,
                'work_order_cancellation_requested': snap.work_order_cancellation_requested,
                'latest_sequence': snap.latest_sequence,
                'observation_digest': snap.observation_digest,
                'ack_fact_settled': ack.fact_settled,
                'derived_only_no_writer': True,
            }

    # ------------------------------------------------------------------
    # Target 6 & 7: Dispatch Attempt, Cancel/Control & Late Success Guard
    # ------------------------------------------------------------------
    def step6_and_7_dispatch_cancel_and_convergence(self, *, now: int = 35) -> dict:
        with self._lock, self.trust.frame_scope():
            # Open a governed dispatch attempt (starts in fail-closed possibly_dispatched knowledge)
            beg = disps.BeginDispatchAttemptCommand(
                reference=ref('Caller', 'cmd-loop-disp-1'),
                request='req-loop-disp-1',
                scope=self.disp_scope,
                authority=self.disp_auth,
                lineage=self.data_lineage,
                attempt_identity='disp-att-1',
                attempt_number=1,
                invocation_ref=ref('Dispatch Authority', 'inv-loop-1'),
                oad_ref=ref(dhc.BP03_AUTH_OWNER, 'oad-loop-1'),
                credential_ref=ref(creds.CREDENTIAL_OWNER, 'cgrant-loop-1'),
                lease_ref=ref('BP04 Resource Lifecycle Authority', 'lease-loop-1'),
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            ba, bf = self._b13_auth(self.disp_store, beg, 'bp04-dispatch-begin', now)
            b_rcpt = self.disp_store.begin_attempt(
                selected=beg, observed=beg, authorization=ba, auth_frame=bf,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )

            # Convergence open -> apply cancel control -> late succeeded CANNOT restore succeeded!
            op = convs.OpenConvergenceCommand(
                reference=ref('Caller', 'cmd-loop-conv-open'),
                request='req-loop-conv-open',
                scope=self.conv_scope,
                authority=self.conv_auth,
                lineage=self.data_lineage,
                convergence_identity='conv-loop-1',
                operation_ref=ref('Operation Authority', 'op-loop-1'),
                attempt_ref=b_rcpt.entity.reference,
                provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-loop-1'),
                lease_fence_token=1,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            oa, of = self._b13_auth(self.conv_store, op, 'bp04-provider-convergence-open', now)
            o_rcpt = self.conv_store.open_convergence(
                selected=op, observed=op, authorization=oa, auth_frame=of,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )

            ctrl = convs.ApplyConvergenceControlCommand(
                reference=ref('Caller', 'cmd-loop-conv-ctrl'),
                request='req-loop-conv-ctrl',
                scope=self.conv_scope,
                authority=self.conv_auth,
                lineage=self.data_lineage,
                convergence_identity='conv-loop-1',
                expected_previous=o_rcpt.entity.reference,
                control_ref=ref(es.CONTROL_OWNER, 'ctrl-cancel-1'),
                control_kind='cancel',
                reason='operator-cancelled',
                issued_at=now + 1,
            )
            ca, cf = self._b13_auth(self.conv_store, ctrl, 'bp04-provider-convergence-control', now + 1)
            c_rcpt = self.conv_store.apply_control(
                selected=ctrl, observed=ctrl, authorization=ca, auth_frame=cf,
                lineage_ref=self.data_lineage.principal, now=now + 1, verify=self.trust.verify,
            )

            late_ok = convs.RecordConvergenceObservationCommand(
                reference=ref('Caller', 'cmd-loop-conv-late'),
                request='req-loop-conv-late',
                scope=self.conv_scope,
                authority=self.conv_auth,
                lineage=self.data_lineage,
                convergence_identity='conv-loop-1',
                expected_previous=c_rcpt.entity.reference,
                channel='callback',
                source_ref=ref('Provider Callback Endpoint', 'cb-1'),
                source_sequence=1,
                payload_digest='sha256:' + ('a' * 64),
                reported_outcome='succeeded',
                observed_at=now + 2,
                issued_at=now + 2,
            )
            la, lf = self._b13_auth(self.conv_store, late_ok, 'bp04-provider-convergence-observe', now + 2)
            l_rcpt = self.conv_store.record_observation(
                selected=late_ok, observed=late_ok, authorization=la, auth_frame=lf,
                lineage_ref=self.data_lineage.principal, now=now + 2, verify=self.trust.verify,
            )
            return {
                'target': '6+7',
                'dispatch_knowledge': b_rcpt.entity.knowledge,
                'dispatch_historical': b_rcpt.historical,
                'convergence_state_after_late_success': l_rcpt.entity.state,
                'convergence_historical': l_rcpt.historical,
                'control_applied': l_rcpt.entity.control_applied,
                'permission_restored': l_rcpt.permission_restored,
            }

    # ------------------------------------------------------------------
    # Target 8 (Handoff Slice): Governed Resource Handoff
    # (Note: Target 4 artifact/accounting & Target 8 unknown-cleanup reuse
    #  blocking are explicitly deferred to follow-up slice CT603.)
    # ------------------------------------------------------------------
    def step8_handoff_and_protected_release(self, *, now: int = 45) -> dict:
        with self._lock, self.trust.frame_scope():
            prop = dhc.seal_record(
                ops.ProposeHandoffCommand(
                    reference=ref(ops.HANDOFF_OWNER, 'cmd-loop-ho-prop'),
                    request='req-loop-ho-prop',
                    scope=self.handoff_scope,
                    authority=self.handoff_auth,
                    lineage=self.data_lineage,
                    handoff_identity='handoff-loop-1',
                    resource_ref=ref('Resource Owner', 'res-loop-1'),
                    lease_ref=ref(ops.HANDOFF_OWNER, 'lease-loop-1'),
                    from_holder_ref=ref('Holder Owner', 'holder-a'),
                    to_holder_ref=ref('Holder Owner', 'holder-b'),
                    fence_token=1,
                    reason='planned-transfer',
                    issued_at=now,
                ),
                ops.HANDOFF_FORMAT,
            )
            pa, pf = self._b13_auth(self.handoff_store, prop, 'resource-handoff-propose', now)
            p_rcpt = self.handoff_store.propose_handoff(
                selected=prop, observed=prop, authorization=pa, auth_frame=pf,
                lineage_ref=self.data_lineage.principal, now=now, verify=self.trust.verify,
            )

            acc_cmd = dhc.seal_record(
                ops.ResolveHandoffCommand(
                    reference=ref(ops.HANDOFF_OWNER, 'cmd-loop-ho-acc'),
                    request='req-loop-ho-acc',
                    scope=self.handoff_scope,
                    authority=self.handoff_auth,
                    lineage=self.data_lineage,
                    handoff_identity='handoff-loop-1',
                    expected_previous=p_rcpt.entity.reference,
                    target_state='accepted',
                    reason='holder-confirmed',
                    issued_at=now + 1,
                ),
                ops.HANDOFF_FORMAT,
            )
            aa, af = self._b13_auth(self.handoff_store, acc_cmd, 'resource-handoff-resolve', now + 1)
            a_rcpt = self.handoff_store.resolve_handoff(
                selected=acc_cmd, observed=acc_cmd, authorization=aa, auth_frame=af,
                lineage_ref=self.data_lineage.principal, now=now + 1, verify=self.trust.verify,
            )
            return {
                'target': 8,
                'handoff_state': a_rcpt.entity.state,
                'handoff_fence_token': a_rcpt.entity.fence_token,
                'historical': a_rcpt.historical,
            }

    def run_full_demo(self) -> dict:
        return {
            'health': self.health(),
            'step1': self.step1_admit_grant_and_create_work_order(),
            'step2': self.step2_governed_credential_and_capacity(),
            'step3': self.step3_governed_context_and_handling(),
            'step5_observation': self.derive_work_order_observation(),
            'step6_and_7': self.step6_and_7_dispatch_cancel_and_convergence(),
            'step8': self.step8_handoff_and_protected_release(),
        }
