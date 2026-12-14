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
from veronica.trust_runtime import LocalHmacTrustRuntime, make_ref as ref, seal_with

from admission_r36 import admission_store as adm
from artifact_eligibility_r36 import eligibility_store as art
from capability_grant_r36 import grant_store as gs
from capacity_r36 import capacity_store as caps
from context_r36 import context_store as ctxs
from credential_r36 import credential_store as creds
from data_handling_r36 import common as dhc
from data_handling_r36 import handling_store as dhs
from dispatch_r36 import dispatch_store as disps
from execution_lifecycle_r36 import execution_store as es
from observation_r36 import projector as obs
from operability_reliability_r36 import ops_stores as ops
from provider_convergence_r36 import convergence_store as convs
from resource_cleanup_r36 import cleanup_store as cln
from shared_store_r36.sqlite_tx import open_uri_transaction
from technical_accounting_r36 import budget_settlement_store as bdg
from technical_accounting_r36 import common as acc
from technical_accounting_r36 import usage_store as usg


def _seal_adm(record):
    return seal_with(record, adm.admission_digest)


def _seal_grant(record):
    return seal_with(record, gs.grant_digest)


def _seal_exec(record):
    return seal_with(record, es.content_digest)


def _seal_scan(record):
    return seal_with(record, art.scan_digest)


def _seal_elig(record):
    return seal_with(record, art.eligibility_digest)


def _seal_usage(record):
    return seal_with(record, usg.usage_digest)


def _seal_budget(record):
    return seal_with(record, bdg.budget_digest)


def _seal_settlement(record):
    return seal_with(record, bdg.settlement_digest)


def _seal_cln_lc(record):
    return seal_with(record, cln.lifecycle_digest)


def _seal_cln_dp(record):
    return seal_with(record, cln.dispatch_digest)


class FirstLoopPlatformRuntime:
    """Orchestrates 17 independent per-owner SQLite stores + derived-only B18 observation.

    Covers all 8 fixed functional targets of CONTRACT_CLOSEOUT.md. Each authority owns its
    dedicated SQLite file (zero shared write DB, zero cross-owner joint transactions).
    Reopening an existing data_dir verifies every store via full history replay.
    """

    STORE_FILES = (
        'bp03_admission.sqlite',
        'bp03_grants.sqlite',
        'bp01_execution.sqlite',
        'bp03_credential.sqlite',
        'bp03r2_handling.sqlite',
        'bp01_context.sqlite',
        'bp03r3_artifact_scan.sqlite',
        'bp02_artifact_eligibility.sqlite',
        'bp03_technical_usage.sqlite',
        'bp03_budget_ledger.sqlite',
        'bp03_settlement.sqlite',
        'bp04_capacity.sqlite',
        'bp04_dispatch.sqlite',
        'bp04_convergence.sqlite',
        'bp04_handoff.sqlite',
        'bp04_resource_cleanup.sqlite',
        'bp04_cleanup_dispatch.sqlite',
    )

    def __init__(
        self,
        data_dir: Path,
        *,
        work_order_identity: str = 'wo-loop-1',
        tenant_identity: str = 'tenant-1',
        principal_identity: str = 'principal-1',
        business_application_identity: str = 'biz-app-1',
        client_application_identity: str = 'client-app-1',
    ) -> None:
        self.data_dir = Path(data_dir).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.work_order_identity = work_order_identity
        self.tenant_identity = tenant_identity
        self.principal_identity = principal_identity
        self._lock = threading.RLock()
        self.trust = LocalHmacTrustRuntime()

        # Canonical shared lineage (single tenant/principal for positive path; separate other_lineage for negative isolation)
        self.acc_lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, business_application_identity),
            ref(acc.LINEAGE_OWNER, client_application_identity),
            ref(acc.LINEAGE_OWNER, tenant_identity),
            ref(acc.LINEAGE_OWNER, principal_identity),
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
        other_tenant = 'tenant-2' if tenant_identity != 'tenant-2' else 'tenant-other-2'
        other_principal = 'principal-2' if principal_identity != 'principal-2' else 'principal-other-2'
        self.other_data_lineage = dhc.DataLineage(
            ref(acc.LINEAGE_OWNER, 'biz-app-2'),
            ref(acc.LINEAGE_OWNER, 'client-app-2'),
            ref(acc.LINEAGE_OWNER, other_tenant),
            ref(acc.LINEAGE_OWNER, other_principal),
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

        # Target 4: Artifact scan/eligibility & technical accounting scopes/authorities
        self.art_scope = ref('Artifact Governance Scope', 'art-scope-loop')
        self.scan_auth = ref(art.SCAN_OWNER, 'bp03r3-scan-auth-loop')
        self.elig_auth = ref(art.ELIGIBILITY_OWNER, 'bp02-elig-auth-loop')
        self.art_dh_auth = ref(art.BP03R2_OWNER, 'bp03r2-art-dh-auth-loop')
        self.art_rev = ref('BP02 Artifact Authority', 'art-rev-loop-1')
        self.scan_pol_rev = ref('BP03R3 Policy Authority', 'scan-pol-v1')
        self.scan_rule_rev = ref('BP03R3 Policy Authority', 'scan-rules-v1')
        self.scan_prof_rev = ref('BP03R3 Policy Authority', 'scan-prof-v1')

        self.acct_scope = ref('Accounting Scope Authority', 'scope-acct-loop')
        self.usage_auth = ref(acc.USAGE_OWNER, 'bp03-usage-auth-loop')
        self.budget_auth = ref(acc.BUDGET_OWNER, 'bp03-budget-auth-loop')
        self.settlement_auth = ref(acc.SETTLEMENT_OWNER, 'bp03-settlement-auth-loop')
        self.bp04_exec = ref(acc.BP04_EXECUTOR_OWNER, 'bp04-executor-loop')
        self.dim_unit = acc.DimensionUnit(
            ref('Dimension Registry', 'dim-compute-units'),
            ref('Unit Registry', 'unit-millicpu-sec'),
            ref('Normalization Registry', 'norm-rule-v1'),
        )
        self.budget_account = ref(acc.BUDGET_OWNER, 'budget-account-loop')
        self.budget_policy_rev = ref(acc.BUDGET_OWNER, 'budget-policy-v1')
        self.settlement_scope_rev = ref(acc.SETTLEMENT_OWNER, 'settlement-scope-v1')

        # Target 8: Resource cleanup lifecycle & cleanup dispatch scopes/authorities
        self.cleanup_scope = ref('Workspace Scope Authority', 'ws-cleanup-scope-loop')
        self.cleanup_lc_auth = ref(cln.LIFECYCLE_OWNER, 'bp04-cleanup-lc-auth-loop')
        self.cleanup_dp_auth = ref(cln.DISPATCH_OWNER, 'bp04-cleanup-dp-auth-loop')
        self.cleanup_route = cln.CleanupRoute(
            ref('BP02 Capability Registry', 'cap-cleanup-v1'),
            ref('BP02 Provider Registry', 'prov-binding-v1'),
            ref('BP02 Provider Registry', 'prov-config-v1'),
            ref('Protected Endpoint Registry', 'endpoint-sandbox-1'),
        )
        self.former_holder = ref('BP04 Holder Binding', 'holder-binding-old')
        self.cleanup_actor = ref('Cleanup Actor Registry', 'cleanup-actor-loop')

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
        self.scan_store = art.ArtifactScanStore(
            self.data_dir / 'bp03r3_artifact_scan.sqlite',
            scope=self.art_scope, authority=self.scan_auth, lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp03r3_artifact_scan.sqlite').exists(),
        )
        self.elig_store = art.ArtifactEligibilityStore(
            self.data_dir / 'bp02_artifact_eligibility.sqlite',
            scope=self.art_scope, authority=self.elig_auth,
            scan_authority=self.scan_auth, data_handling_authority=self.art_dh_auth,
            lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp02_artifact_eligibility.sqlite').exists(),
        )
        self.usage_store = usg.UsageLedgerStore(
            self.data_dir / 'bp03_technical_usage.sqlite',
            scope=self.acct_scope, authority=self.usage_auth,
            bp04_executor=self.bp04_exec, lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp03_technical_usage.sqlite').exists(),
        )
        self.budget_store = bdg.BudgetLedgerStore(
            self.data_dir / 'bp03_budget_ledger.sqlite',
            scope=self.acct_scope, authority=self.budget_auth,
            bp04_executor=self.bp04_exec, account=self.budget_account,
            policy_revision=self.budget_policy_rev, dimension_unit=self.dim_unit,
            limit_amount=100, lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp03_budget_ledger.sqlite').exists(),
        )
        self.settlement_store = bdg.SettlementStore(
            self.data_dir / 'bp03_settlement.sqlite',
            scope=self.acct_scope, authority=self.settlement_auth,
            bp04_executor=self.bp04_exec, scope_revision=self.settlement_scope_rev,
            lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp03_settlement.sqlite').exists(),
        )
        self.cleanup_lc_store = cln.ResourceLifecycleCleanupStore(
            self.data_dir / 'bp04_resource_cleanup.sqlite',
            scope=self.cleanup_scope, authority=self.cleanup_lc_auth,
            resource_key='rkey-ws-loop-1', lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp04_resource_cleanup.sqlite').exists(),
        )
        self.cleanup_dp_store = cln.CleanupDispatchStore(
            self.data_dir / 'bp04_cleanup_dispatch.sqlite',
            scope=self.cleanup_scope, authority=self.cleanup_dp_auth,
            lineage=self.acc_lineage,
            create=not (self.data_dir / 'bp04_cleanup_dispatch.sqlite').exists(),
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

    def _acct_app_args(self, decision, *, format_tag: str, authority, artifact_class: str, purpose: str, now: int) -> dict:
        app = seal_with(
            acc.ApplicationAuthorization(
                ref(acc.BP04_EXECUTOR_OWNER, 'app-' + decision.request),
                self.bp04_exec,
                decision.reference,
                self.acc_lineage,
                now,
                now + 50,
                'allowed',
            ),
            lambda r: acc.content_digest(r, format_tag),
        )
        app_frame = self.trust.make_frame(
            policy_ref=authority,
            scope=self.acct_scope,
            execution=decision.reference,
            artifact=app.reference,
            artifact_class=artifact_class,
            issuer=app.executor,
            purpose=purpose,
            reader=authority,
            lineage_principal=self.acc_lineage.principal,
            now=now,
        )
        return dict(
            selected=decision,
            observed=decision,
            application=app,
            app_frame=app_frame,
            lineage_ref=self.acc_lineage.principal,
            now=now,
            verify=self.trust.verify,
        )

    def _cleanup_auth_args(self, cmd, *, format_tag: str, authority, artifact_class: str, stage: str, purpose: str, now: int) -> dict:
        auth = seal_with(
            cln.CleanupAuthorization(
                ref(cln.BP03_AUTH_OWNER, 'cauth-' + cmd.request),
                self.bp03_issuer,
                stage,
                cmd.reference,
                self.acc_lineage,
                now,
                now + 50,
                'allowed',
            ),
            lambda r: acc.content_digest(r, format_tag),
        )
        auth_frame = self.trust.make_frame(
            policy_ref=authority,
            scope=self.cleanup_scope,
            execution=cmd.reference,
            artifact=auth.reference,
            artifact_class=artifact_class,
            issuer=auth.issuer,
            purpose=purpose,
            reader=authority,
            lineage_principal=self.acc_lineage.principal,
            now=now,
        )
        return dict(
            selected=cmd,
            observed=cmd,
            authorization=auth,
            auth_frame=auth_frame,
            lineage_ref=self.acc_lineage.principal,
            now=now,
            verify=self.trust.verify,
        )

    # ------------------------------------------------------------------
    # Target 4: Artifact Scan/Eligibility & Technical Accounting (Usage/Budget/Settlement)
    # ------------------------------------------------------------------
    def step4_artifact_eligibility_and_accounting(self, *, now: int = 32) -> dict:
        with self._lock, self.trust.frame_scope():
            # 1. ArtifactScanStore -> passed
            scan_cmd = _seal_scan(art.ArtifactScanCommand(
                ref(art.SCAN_OWNER, 'cmd-loop-scan-1'), self.art_scope, self.scan_auth, self.acc_lineage,
                'scan-loop-1', self.art_rev, 'dg-bytes-loop-1', 1024, 'application-pdf', 'cls-loop-1',
                'deliver-artifact', self.scan_pol_rev, self.scan_rule_rev, self.scan_prof_rev,
                ref('Scanner Attestation', 'att-loop-1'), ref('BP03R3 ContentSafety', 'cs-loop-1'),
                ref('BP03R3 InterpretationSafety', 'is-loop-1'), ref(art.BP03R2_OWNER, 'pred-loop-1'),
                True, False, False, False, 'passed', 10, 500, None, 'scan-clean', 'req-loop-scan-1', now,
            ))
            scan_auth = seal_with(
                art.ActionAuthorization(
                    ref(art.BP03_AUTH_OWNER, 'sauth-loop-scan-1'), self.bp03_issuer,
                    scan_cmd.reference, self.acc_lineage, now, now + 50, 'allowed',
                ),
                lambda r: acc.content_digest(r, art.SCAN_FORMAT),
            )
            scan_rcpt = self.scan_store.record_scan_decision(
                selected=scan_cmd, observed=scan_cmd, authorization=scan_auth,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.scan_auth, scope=self.art_scope, execution=scan_cmd.reference,
                    artifact=scan_auth.reference, artifact_class='scan-authorization',
                    issuer=scan_auth.issuer, purpose=art.SCAN_RECORD_PURPOSE, reader=self.scan_auth,
                    lineage_principal=self.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.acc_lineage.principal, now=now, verify=self.trust.verify,
            )

            # 2. ArtifactEligibilityStore -> eligible (consuming scan_record + data_handling_record)
            dh_rec = _seal_elig(art.DataHandlingDecisionRecord(
                ref(art.BP03R2_OWNER, 'dh-loop-elig-1'), self.art_dh_auth, self.art_rev,
                'deliver-artifact', scan_rcpt.record.reference, self.acc_lineage, 'allowed', 10, 500,
            ))
            elig_cmd = _seal_elig(art.EvaluateArtifactEligibilityCommand(
                ref(art.ELIGIBILITY_OWNER, 'cmd-loop-elig-1'), self.art_scope, self.elig_auth, self.acc_lineage,
                'elig-loop-1', self.art_rev, 'dg-bytes-loop-1', 1024, 'application-pdf', 'cls-loop-1',
                'deliver-artifact', self.scan_pol_rev, self.scan_rule_rev, self.scan_prof_rev,
                scan_rcpt.record.reference, dh_rec.reference, 'eligible', None, 'elig-clean', 'req-loop-elig-1', now + 1,
            ))
            elig_auth = seal_with(
                art.ActionAuthorization(
                    ref(art.BP03_AUTH_OWNER, 'eauth-loop-elig-1'), self.bp03_issuer,
                    elig_cmd.reference, self.acc_lineage, now + 1, now + 51, 'authorized',
                ),
                lambda r: acc.content_digest(r, art.ELIGIBILITY_FORMAT),
            )
            elig_rcpt = self.elig_store.evaluate_eligibility(
                selected=elig_cmd, observed=elig_cmd,
                scan_record=scan_rcpt.record,
                scan_frame=self.trust.make_frame(
                    policy_ref=self.elig_auth, scope=self.art_scope, execution=elig_cmd.reference,
                    artifact=scan_rcpt.record.reference, artifact_class='artifact-scan-decision',
                    issuer=self.scan_auth, purpose=art.ELIGIBILITY_EVAL_PURPOSE, reader=self.elig_auth,
                    lineage_principal=self.acc_lineage.principal, now=now + 1,
                ),
                data_handling_record=dh_rec,
                data_handling_frame=self.trust.make_frame(
                    policy_ref=self.elig_auth, scope=self.art_scope, execution=elig_cmd.reference,
                    artifact=dh_rec.reference, artifact_class='data-handling-decision',
                    issuer=self.art_dh_auth, purpose=art.ELIGIBILITY_EVAL_PURPOSE, reader=self.elig_auth,
                    lineage_principal=self.acc_lineage.principal, now=now + 1,
                ),
                authorization=elig_auth,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.elig_auth, scope=self.art_scope, execution=elig_cmd.reference,
                    artifact=elig_auth.reference, artifact_class='eligibility-authorization',
                    issuer=elig_auth.issuer, purpose=art.ELIGIBILITY_EVAL_PURPOSE, reader=self.elig_auth,
                    lineage_principal=self.acc_lineage.principal, now=now + 1,
                ),
                lineage_ref=self.acc_lineage.principal, now=now + 1, verify=self.trust.verify,
            )

            # 3. TechnicalUsageStore -> register op + observation + allowed recognition
            op_dec = _seal_usage(usg.PlatformTechnicalOperation(
                ref(acc.USAGE_OWNER, 'op-loop-1'), self.acct_scope, self.usage_auth, self.acc_lineage,
                ref(es.BP01_OWNER, self.work_order_identity), ref(es.BP01_OWNER, 'run-root-1'),
                ref(dhc.BP03_AUTH_OWNER, 'op-auth-loop-1'), ref('Capability Registry', 'cap-prof-1'),
                'op-1', 'req-loop-uop-1', now,
            ))
            self.usage_store.register_operation(**self._acct_app_args(
                op_dec, format_tag=usg.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=usg.REGISTER_OP_PURPOSE, now=now,
            ))
            obs_dec = _seal_usage(usg.TechnicalUsageSourceObservation(
                ref(acc.USAGE_OWNER, 'uobs-loop-1'), self.acct_scope, self.usage_auth, self.acc_lineage,
                'op-1', 'src-runtime-1', 'runtime-meter', ref('Runtime Collector', 'col-r'),
                ref('Evidence Store', 'raw-u-1'), self.dim_unit, 40, 'req-loop-uobs-1', now + 1,
            ))
            self.usage_store.register_observation(**self._acct_app_args(
                obs_dec, format_tag=usg.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=usg.REGISTER_OBS_PURPOSE, now=now + 1,
            ))
            rec_dec = _seal_usage(usg.TechnicalUsageRecognitionDecision(
                ref(acc.USAGE_OWNER, 'urec-loop-1'), self.acct_scope, self.usage_auth, self.acc_lineage,
                'op-1', ('src-runtime-1',), 'occ-loop-1', 'entry-loop-1',
                self.dim_unit, 40, 'allowed', False, None, 'reconciled-usage', 'req-loop-urec-1', now + 2,
            ))
            u_rcpt = self.usage_store.apply_recognition(**self._acct_app_args(
                rec_dec, format_tag=usg.USAGE_FORMAT, authority=self.usage_auth,
                artifact_class='usage-application', purpose=usg.RECOGNIZE_PURPOSE, now=now + 2,
            ))

            # 4. BudgetLedgerStore -> authorize(60) -> reserve(60) -> consume(40) -> release(20)
            b_auth = _seal_budget(bdg.BudgetAuthorizationDecision(
                ref(acc.BUDGET_OWNER, 'bauth-loop-1'), self.acct_scope, self.budget_auth, self.acc_lineage,
                self.budget_account, self.budget_policy_rev, ref(dhc.BP03_AUTH_OWNER, 'op-auth-loop-1'),
                self.dim_unit, 'bauth-1', 60, 'authorized', None, 'budget-ok', 'req-loop-bauth-1', now,
            ))
            self.budget_store.record_authorization(**self._acct_app_args(
                b_auth, format_tag=bdg.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_AUTH_PURPOSE, now=now,
            ))
            b_res = _seal_budget(bdg.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'bres-loop-1'), self.acct_scope, self.budget_auth, self.acc_lineage,
                self.budget_account, self.dim_unit, 'reserve', 'res-loop-1', 'bauth-1',
                None, None, None, 60, 'not_dispatched', None, 'allowed', 'reserve-loop', 'req-loop-bres-1', now + 1,
            ))
            r_res = self.budget_store.apply_transition(**self._acct_app_args(
                b_res, format_tag=bdg.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_TRANSITION_PURPOSE, now=now + 1,
            ))
            b_cons = _seal_budget(bdg.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'bcons-loop-1'), self.acct_scope, self.budget_auth, self.acc_lineage,
                self.budget_account, self.dim_unit, 'consume', 'cons-loop-1', None, 'res-loop-1',
                r_res.entry.reference, r_res.watermark, 40, 'known_committed', None, 'allowed',
                'consume-actual', 'req-loop-bcons-1', now + 2,
            ))
            r_cons = self.budget_store.apply_transition(**self._acct_app_args(
                b_cons, format_tag=bdg.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_TRANSITION_PURPOSE, now=now + 2,
            ))
            b_rel = _seal_budget(bdg.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'brel-loop-1'), self.acct_scope, self.budget_auth, self.acc_lineage,
                self.budget_account, self.dim_unit, 'release', 'rel-loop-1', None, 'res-loop-1',
                r_cons.entry.reference, r_cons.watermark, 20, 'known_not_committed', 'reconciled',
                'allowed', 'release-unused', 'req-loop-brel-1', now + 3,
            ))
            r_rel = self.budget_store.apply_transition(**self._acct_app_args(
                b_rel, format_tag=bdg.BUDGET_FORMAT, authority=self.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_TRANSITION_PURPOSE, now=now + 3,
            ))

            # 5. SettlementStore -> closure consuming usage_watermark & budget_watermark
            cl_dec = _seal_settlement(bdg.SettlementClosureDecision(
                ref(acc.SETTLEMENT_OWNER, 'close-loop-1'), self.acct_scope, self.settlement_auth, self.acc_lineage,
                self.settlement_scope_rev, None, u_rcpt.watermark, r_rel.watermark,
                ref(es.BP01_OWNER, 'op-cut-loop-1'), ref(acc.USAGE_OWNER, 'src-cut-loop-1'),
                ref(acc.BP04_EXECUTOR_OWNER, 'rec-cut-loop-1'),
                False, False, False, False, False, 0, False, False, 'closed', 'all-clear', 'req-loop-close-1', now + 4,
            ))
            s_rcpt = self.settlement_store.apply_closure(**self._acct_app_args(
                cl_dec, format_tag=bdg.SETTLEMENT_FORMAT, authority=self.settlement_auth,
                artifact_class='settlement-application', purpose=bdg.CLOSURE_PURPOSE, now=now + 4,
            ))
            return {
                'target': 4,
                'scan_outcome': scan_rcpt.record.outcome,
                'eligibility_outcome': elig_rcpt.record.outcome,
                'usage_recognized_quantity': u_rcpt.entry.quantity,
                'budget_reserved_total': r_rel.reserved_total,
                'budget_consumed_total': r_rel.consumed_total,
                'settlement_phase': s_rcpt.state.phase,
                'eligibility_historical': elig_rcpt.historical,
                'settlement_historical': s_rcpt.historical,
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
    # Target 8: Governed Resource Handoff, Protected Cleanup & Unknown-Blocks-Reuse
    # ------------------------------------------------------------------
    def step8_handoff_and_protected_release(
        self, *, now: int = 45, attempt_reuse_while_unknown: bool = False,
    ) -> dict:
        with self._lock, self.trust.frame_scope():
            # 1. Governed Resource Handoff (propose -> accepted)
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

            # 2. Protected Cleanup Lifecycle + Cleanup Dispatch (timeout stays unknown -> blocks reuse!)
            neg = _seal_cln_lc(cln.NegativeCleanupLifecycleCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-loop-cneg-1'), self.cleanup_scope, self.cleanup_lc_auth,
                'rkey-ws-loop-1', self.acc_lineage, ref('BP04 Allocation', 'alloc-loop-1'),
                self.former_holder, 1, 'fence-tok-loop-1', None, 'orphan-cleanup', 'req-loop-cneg-1', now,
            ))
            r_neg = self.cleanup_lc_store.record_negative_lifecycle(**self._cleanup_auth_args(
                neg, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='negative_lifecycle',
                purpose=cln.NEGATIVE_PURPOSE, now=now,
            ))

            bind = _seal_cln_lc(cln.IssueCleanupBindingCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-loop-cbind-1'), self.cleanup_scope, self.cleanup_lc_auth,
                'rkey-ws-loop-1', self.acc_lineage, 'catt-loop-1', 'cbind-loop-1',
                self.cleanup_actor, self.cleanup_route, 'cmd-digest-loop-1',
                r_neg.state.head, 'bind-executor', 'req-loop-cbind-1', now + 1,
            ))
            r_bind = self.cleanup_lc_store.issue_executor_binding(**self._cleanup_auth_args(
                bind, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cln.BINDING_PURPOSE, now=now + 1,
            ))

            cadm = _seal_cln_lc(cln.IssueCleanupAdmissionCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-loop-cadm-1'), self.cleanup_scope, self.cleanup_lc_auth,
                'rkey-ws-loop-1', self.acc_lineage, 'catt-loop-1', 'cadm-loop-1', 'cbind-loop-1',
                r_bind.binding.reference, r_bind.state.head, 'cmd-digest-loop-1',
                'admit-cleanup', 'req-loop-cadm-1', now + 2,
            ))
            r_cadm = self.cleanup_lc_store.issue_cleanup_admission(**self._cleanup_auth_args(
                cadm, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='cleanup_effect',
                purpose=cln.ADMISSION_PURPOSE, now=now + 2,
            ))

            dp_cmd = _seal_cln_dp(cln.CommitDispatchAttemptCommand(
                ref(cln.DISPATCH_OWNER, 'cmd-loop-cdp-1'), self.cleanup_scope, self.cleanup_dp_auth,
                self.acc_lineage, 'catt-loop-1', r_cadm.admission.reference, r_bind.binding.reference,
                self.cleanup_actor, self.cleanup_route, 'cmd-digest-loop-1', 'req-loop-cdp-1', now + 3,
            ))
            r_dp = self.cleanup_dp_store.commit_dispatch_attempt(**self._cleanup_auth_args(
                dp_cmd, format_tag=cln.DISPATCH_FORMAT, authority=self.cleanup_dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_commit',
                purpose=cln.DISPATCH_COMMIT_PURPOSE, now=now + 3,
            ))

            obs_to = _seal_cln_dp(cln.RecordDispatchObservationCommand(
                ref(cln.DISPATCH_OWNER, 'cmd-loop-cobs-to'), self.cleanup_scope, self.cleanup_dp_auth,
                self.acc_lineage, 'catt-loop-1', r_dp.attempt.reference, 'timeout',
                ref('Transport', 'tx-loop-1'), ref('Evidence Store', 'raw-cto-1'), 'req-loop-cobs-to', now + 4,
            ))
            r_to = self.cleanup_dp_store.record_dispatch_observation(**self._cleanup_auth_args(
                obs_to, format_tag=cln.DISPATCH_FORMAT, authority=self.cleanup_dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_observation',
                purpose=cln.DISPATCH_OBS_PURPOSE, now=now + 4,
            ))

            rec_unk = _seal_cln_lc(cln.ReconcileCleanupCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-loop-crec-unk'), self.cleanup_scope, self.cleanup_lc_auth,
                'rkey-ws-loop-1', self.acc_lineage, 'cadm-loop-1', r_cadm.admission.reference,
                r_to.reference, r_cadm.state.head, 'unknown', False, False, False, 'unknown',
                'timeout-unknown', 'req-loop-crec-unk', now + 5,
            ))
            r_rec_unk = self.cleanup_lc_store.reconcile_cleanup(**self._cleanup_auth_args(
                rec_unk, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='reconciliation',
                purpose=cln.RECONCILE_PURPOSE, now=now + 5,
            ))

            if attempt_reuse_while_unknown:
                # Fail-closed guard: cleanup_unknown MUST trigger cleanup-unknown-blocks-reuse!
                bad_reuse = _seal_cln_lc(cln.AuthorizeScopeReuseCommand(
                    ref(cln.LIFECYCLE_OWNER, 'cmd-loop-reuse-bad'), self.cleanup_scope, self.cleanup_lc_auth,
                    'rkey-ws-loop-1', self.acc_lineage, ref('BP04 Allocation', 'alloc-loop-premature'),
                    r_rec_unk.state.head, 'premature-reuse', 'req-loop-reuse-bad', now + 6,
                ))
                self.cleanup_lc_store.authorize_scope_reuse(**self._cleanup_auth_args(
                    bad_reuse, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                    artifact_class='cleanup-authorization', stage='reuse_authorization',
                    purpose=cln.REUSE_PURPOSE, now=now + 6,
                ))

            obs_ok = _seal_cln_dp(cln.RecordDispatchObservationCommand(
                ref(cln.DISPATCH_OWNER, 'cmd-loop-cobs-ok'), self.cleanup_scope, self.cleanup_dp_auth,
                self.acc_lineage, 'catt-loop-1', r_to.attempt.reference, 'physical_succeeded',
                ref('Protected Endpoint', 'ep-loop-1'), ref('Evidence Store', 'raw-cok-1'), 'req-loop-cobs-ok', now + 6,
            ))
            r_obs_ok = self.cleanup_dp_store.record_dispatch_observation(**self._cleanup_auth_args(
                obs_ok, format_tag=cln.DISPATCH_FORMAT, authority=self.cleanup_dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_observation',
                purpose=cln.DISPATCH_OBS_PURPOSE, now=now + 6,
            ))

            rec_ok = _seal_cln_lc(cln.ReconcileCleanupCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-loop-crec-ok'), self.cleanup_scope, self.cleanup_lc_auth,
                'rkey-ws-loop-1', self.acc_lineage, 'cadm-loop-1', r_cadm.admission.reference,
                r_obs_ok.reference, r_rec_unk.state.head, 'succeeded', True, True, False, 'succeeded',
                'full-release-proof', 'req-loop-crec-ok', now + 7,
            ))
            r_rec = self.cleanup_lc_store.reconcile_cleanup(**self._cleanup_auth_args(
                rec_ok, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='reconciliation',
                purpose=cln.RECONCILE_PURPOSE, now=now + 7,
            ))

            reuse = _seal_cln_lc(cln.AuthorizeScopeReuseCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-loop-reuse-ok'), self.cleanup_scope, self.cleanup_lc_auth,
                'rkey-ws-loop-1', self.acc_lineage, ref('BP04 Allocation', 'alloc-loop-2'),
                r_rec.state.head, 'reuse-after-release', 'req-loop-reuse-ok', now + 8,
            ))
            r_reuse = self.cleanup_lc_store.authorize_scope_reuse(**self._cleanup_auth_args(
                reuse, format_tag=cln.LIFECYCLE_FORMAT, authority=self.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='reuse_authorization',
                purpose=cln.REUSE_PURPOSE, now=now + 8,
            ))
            return {
                'target': 8,
                'handoff_state': a_rcpt.entity.state,
                'handoff_fence_token': a_rcpt.entity.fence_token,
                'cleanup_phase': r_reuse.state.phase,
                'cleanup_reuse_blocked': r_reuse.state.reuse_blocked,
                'historical': a_rcpt.historical,
                'cleanup_historical': r_reuse.historical,
            }

    def run_full_demo(self) -> dict:
        return {
            'health': self.health(),
            'step1': self.step1_admit_grant_and_create_work_order(),
            'step2': self.step2_governed_credential_and_capacity(),
            'step3': self.step3_governed_context_and_handling(),
            'step4': self.step4_artifact_eligibility_and_accounting(),
            'step5_observation': self.derive_work_order_observation(),
            'step6_and_7': self.step6_and_7_dispatch_cancel_and_convergence(),
            'step8': self.step8_handoff_and_protected_release(),
        }
