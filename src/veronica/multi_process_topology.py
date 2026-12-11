"""Multi-process per-owner service topology (BP01/BP02/BP03/BP04 + read-only B18 Gateway) for CT617.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: demonstrates process-level per-owner SQLite directory isolation, cross-process
HMAC-SHA256 authentication with replay protection, and single-process SIGKILL crash recovery locally;
does NOT constitute formal ContractArtifactGate, PlatformIntegrationGate, DeploymentQualificationGate,
or ProductionApproval.
"""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from typing import Dict, Optional
from urllib import error as urlerror, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.http_server import MAX_BODY_BYTES, _VeronicaThreadingHTTPServer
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
from evidence_trust_r36.model import Ref
from execution_lifecycle_r36 import execution_store as es
from observation_r36 import projector as obs
from operability_reliability_r36 import ops_stores as ops
from provider_convergence_r36 import convergence_store as convs
from resource_cleanup_r36 import cleanup_store as cln
from shared_store_r36.sqlite_tx import open_uri_transaction
from technical_accounting_r36 import budget_settlement_store as bdg
from technical_accounting_r36 import common as acc
from technical_accounting_r36 import usage_store as usg


TOPOLOGY_FORMAT = 'veronica-ap00-multiprocess-topology-v1'
SECRET_ENV_VAR = 'VERONICA_INTERSERVICE_SECRET'
ALLOWED_ROLES = frozenset(('bp01', 'bp02', 'bp03', 'bp04', 'gateway'))
EXPECTED_STORE_COUNTS = {'bp03': 8, 'bp01': 2, 'bp02': 1, 'bp04': 6, 'gateway': 0}
MAX_CLOCK_SKEW_SECONDS = 60


def _validate_secret(secret: str) -> bytes:
    if not isinstance(secret, str) or len(secret) < 16:
        raise ValueError('interservice-secret-invalid')
    return secret.encode('utf-8')


def _canonical_sig_input(method: str, path: str, timestamp: str, nonce: str, body: bytes) -> bytes:
    body_hash = hashlib.sha256(body).hexdigest()
    return f'{method.upper()}\n{path}\n{timestamp}\n{nonce}\n{body_hash}'.encode('utf-8')


def sign_interservice_headers(secret: str, method: str, path: str, body: bytes, *, now: Optional[int] = None) -> dict:
    key = _validate_secret(secret)
    ts = str(int(time.time()) if now is None else int(now))
    nonce = secrets.token_hex(16)
    mac = hmac.new(key, _canonical_sig_input(method, path, ts, nonce, body), hashlib.sha256).hexdigest()
    return {
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce,
        'X-Veronica-Signature': 'sha256:' + mac,
    }


class InterserviceAuthVerifier:
    """Fail-closed HMAC-SHA256 + timestamp-window + nonce replay verifier."""

    def __init__(self, secret: str) -> None:
        self._key = _validate_secret(secret)
        self._lock = threading.Lock()
        self._seen_nonces: Dict[str, int] = {}

    def verify(self, method: str, path: str, headers, body: bytes) -> None:
        ts_raw = headers.get('X-Veronica-Timestamp')
        nonce = headers.get('X-Veronica-Nonce')
        sig = headers.get('X-Veronica-Signature')
        if not ts_raw or not nonce or not sig:
            raise PermissionError('auth-headers-missing')
        try:
            ts = int(ts_raw)
        except (TypeError, ValueError) as err:
            raise PermissionError('auth-timestamp-invalid') from err
        now = int(time.time())
        if abs(now - ts) > MAX_CLOCK_SKEW_SECONDS:
            raise PermissionError('auth-timestamp-expired')
        if not isinstance(nonce, str) or len(nonce) < 16 or len(nonce) > 128:
            raise PermissionError('auth-nonce-invalid')
        expected = 'sha256:' + hmac.new(
            self._key, _canonical_sig_input(method, path, ts_raw, nonce, body), hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, str(sig)):
            raise PermissionError('auth-signature-invalid')
        with self._lock:
            cutoff = now - (MAX_CLOCK_SKEW_SECONDS * 2)
            expired = [k for k, v in self._seen_nonces.items() if v < cutoff]
            for k in expired:
                del self._seen_nonces[k]
            if nonce in self._seen_nonces:
                raise PermissionError('auth-nonce-replayed')
            self._seen_nonces[nonce] = ts


def _decode_ref(data: dict) -> Ref:
    if not isinstance(data, dict):
        raise ValueError('invalid-ref-payload')
    return Ref(
        owner=data['owner'],
        identity=data['identity'],
        revision=data['revision'],
        digest=data['digest'],
    )


def _signed_http_json(
    secret: str,
    method: str,
    base_url: str,
    path: str,
    payload: Optional[dict] = None,
    *,
    timeout: float = 15.0,
) -> tuple:
    body = b'' if payload is None else json.dumps(payload, sort_keys=True).encode('utf-8')
    headers = sign_interservice_headers(secret, method, path, body)
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    req = urlrequest.Request(f'{base_url}{path}', data=(body if method == 'POST' else None), headers=headers, method=method)
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as err:
        raw = err.read().decode('utf-8', errors='replace')
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw}
        return err.code, parsed


def _plain_http_json(method: str, url: str, payload: Optional[dict] = None, *, timeout: float = 10.0) -> tuple:
    body = None if payload is None else json.dumps(payload, sort_keys=True).encode('utf-8')
    headers = {'Content-Type': 'application/json'} if body is not None else {}
    req = urlrequest.Request(url, data=body, headers=headers, method=method)
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as err:
        raw = err.read().decode('utf-8', errors='replace')
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw}
        return err.code, parsed


class _SharedIdentityFixtures:
    """Deterministic canonical identities shared across independent owner processes."""

    def __init__(self, work_order_identity: str = 'wo-mp-1') -> None:
        self.work_order_identity = work_order_identity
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
        self.actor = ref('Operation Actor Authority', 'actor-mp-1')
        self.bp03_issuer = ref(dhc.BP03_AUTH_OWNER, 'bp03-issuer-mp')

        self.adm_scope = ref('BP03 Admission Domain', 'adm-domain-mp')
        self.adm_auth = ref(adm.ADMISSION_OWNER, 'bp03-adm-auth-mp')
        self.proj_auth = ref(adm.COMMERCIAL_PROJECTION_OWNER, 'bp03-proj-mp')
        self.comm_issuer = ref('BusinessApplication Authority', 'ba-comm-mp')

        self.grant_scope = ref('BP03 Grant Domain', 'grant-domain-mp')
        self.grant_auth = ref(gs.GRANT_OWNER, 'bp03-grant-auth-mp')

        self.exec_scope = ref('BP01 Execution Scope', 'exec-scope-mp')
        self.exec_auth = ref(es.BP01_OWNER, 'bp01-exec-auth-mp')
        self.ctrl_auth = ref(es.CONTROL_OWNER, 'bp01-ctrl-auth-mp')
        self.ctx_scope = ref('BP01 Context Scope', 'ctx-scope-mp')
        self.ctx_auth = ref(ctxs.CONTEXT_OWNER, 'bp01-ctx-auth-mp')

        self.cred_scope = ref('BP03 Credential Scope', 'cred-scope-mp')
        self.cred_auth = ref(creds.CREDENTIAL_OWNER, 'bp03-cred-auth-mp')
        self.handling_scope = ref('BP03R2 Handling Scope', 'handling-scope-mp')
        self.handling_auth = ref(dhc.HANDLING_OWNER, 'bp03r2-handling-auth-mp')

        self.art_scope = ref('Artifact Governance Scope', 'art-scope-mp')
        self.scan_auth = ref(art.SCAN_OWNER, 'bp03r3-scan-auth-mp')
        self.elig_auth = ref(art.ELIGIBILITY_OWNER, 'bp02-elig-auth-mp')
        self.art_dh_auth = ref(art.BP03R2_OWNER, 'bp03r2-art-dh-auth-mp')

        self.acct_scope = ref('Accounting Scope Authority', 'scope-acct-mp')
        self.usage_auth = ref(acc.USAGE_OWNER, 'bp03-usage-auth-mp')
        self.budget_auth = ref(acc.BUDGET_OWNER, 'bp03-budget-auth-mp')
        self.settlement_auth = ref(acc.SETTLEMENT_OWNER, 'bp03-settlement-auth-mp')
        self.bp04_exec = ref(acc.BP04_EXECUTOR_OWNER, 'bp04-executor-mp')
        self.dim_unit = acc.DimensionUnit(
            ref('Dimension Registry', 'dim-compute-units'),
            ref('Unit Registry', 'unit-millicpu-sec'),
            ref('Normalization Registry', 'norm-rule-v1'),
        )
        self.budget_account = ref(acc.BUDGET_OWNER, 'budget-account-mp')
        self.budget_policy_rev = ref(acc.BUDGET_OWNER, 'budget-policy-v1')
        self.settlement_scope_rev = ref(acc.SETTLEMENT_OWNER, 'settlement-scope-v1')

        self.cap_scope = ref('BP04 Capacity Scope', 'cap-scope-mp')
        self.cap_auth = ref(caps.CAPACITY_OWNER, 'bp04-cap-auth-mp')
        self.disp_scope = ref('BP04 Dispatch Scope', 'disp-scope-mp')
        self.disp_auth = ref(disps.DISPATCH_OWNER, 'bp04-disp-auth-mp')
        self.conv_scope = ref('BP04 Convergence Scope', 'conv-scope-mp')
        self.conv_auth = ref(convs.CONVERGENCE_OWNER, 'bp04-conv-auth-mp')
        self.handoff_scope = ref('BP04 Handoff Scope', 'handoff-scope-mp')
        self.handoff_auth = ref(ops.HANDOFF_OWNER, 'bp04-handoff-auth-mp')
        self.cleanup_scope = ref('Workspace Scope Authority', 'ws-cleanup-scope-mp')
        self.cleanup_lc_auth = ref(cln.LIFECYCLE_OWNER, 'bp04-cleanup-lc-auth-mp')
        self.cleanup_dp_auth = ref(cln.DISPATCH_OWNER, 'bp04-cleanup-dp-auth-mp')


class OwnerRoleService:
    """Process-isolated service mounting ONLY its own owner's SQLite stores."""

    def __init__(self, role: str, data_dir: Optional[Path], *, peers: Optional[dict] = None, secret: str = '') -> None:
        if role not in ALLOWED_ROLES:
            raise ValueError(f'invalid-role:{role}')
        self.role = role
        self._lock = threading.RLock()
        self.ids = _SharedIdentityFixtures()
        self.trust = LocalHmacTrustRuntime() if role != 'gateway' else None
        self.peers = dict(peers or {})
        self.secret = secret
        self.role_dir: Optional[Path] = None

        if role != 'gateway':
            if data_dir is None:
                raise ValueError('role-data-dir-required')
            self.role_dir = (Path(data_dir).resolve() / role)
            self.role_dir.mkdir(parents=True, exist_ok=True)
            self._init_role_stores()

    def _init_role_stores(self) -> None:
        d = self.role_dir
        assert d is not None
        if self.role == 'bp03':
            self.adm_store = adm.WorkOrderAdmissionStore(
                d / 'bp03_admission.sqlite',
                scope=self.ids.adm_scope, authority=self.ids.adm_auth, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_admission.sqlite').exists(),
            )
            self.grant_store = gs.TwoTierGrantStore(
                d / 'bp03_grants.sqlite',
                scope=self.ids.grant_scope, authority=self.ids.grant_auth,
                work_order_identity=self.ids.work_order_identity, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_grants.sqlite').exists(),
            )
            self.cred_store = creds.CredentialGrantStore(
                d / 'bp03_credential.sqlite',
                scope=self.ids.cred_scope, authority=self.ids.cred_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp03_credential.sqlite').exists(),
            )
            self.handling_store = dhs.DataHandlingStore(
                d / 'bp03r2_handling.sqlite',
                scope=self.ids.handling_scope, authority=self.ids.handling_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp03r2_handling.sqlite').exists(),
            )
            self.scan_store = art.ArtifactScanStore(
                d / 'bp03r3_artifact_scan.sqlite',
                scope=self.ids.art_scope, authority=self.ids.scan_auth, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03r3_artifact_scan.sqlite').exists(),
            )
            self.usage_store = usg.UsageLedgerStore(
                d / 'bp03_technical_usage.sqlite',
                scope=self.ids.acct_scope, authority=self.ids.usage_auth,
                bp04_executor=self.ids.bp04_exec, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_technical_usage.sqlite').exists(),
            )
            self.budget_store = bdg.BudgetLedgerStore(
                d / 'bp03_budget_ledger.sqlite',
                scope=self.ids.acct_scope, authority=self.ids.budget_auth,
                bp04_executor=self.ids.bp04_exec, account=self.ids.budget_account,
                policy_revision=self.ids.budget_policy_rev, dimension_unit=self.ids.dim_unit,
                limit_amount=100, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_budget_ledger.sqlite').exists(),
            )
            self.settlement_store = bdg.SettlementStore(
                d / 'bp03_settlement.sqlite',
                scope=self.ids.acct_scope, authority=self.ids.settlement_auth,
                bp04_executor=self.ids.bp04_exec, scope_revision=self.ids.settlement_scope_rev,
                lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_settlement.sqlite').exists(),
            )
        elif self.role == 'bp01':
            self.exec_store = es.ExecutionLifecycleStore(
                d / 'bp01_execution.sqlite',
                scope=self.ids.exec_scope, authority=self.ids.exec_auth, control_authority=self.ids.ctrl_auth,
                lineage=self.ids.exec_lineage,
                create=not (d / 'bp01_execution.sqlite').exists(),
            )
            self.ctx_store = ctxs.ContextHistoryStore(
                d / 'bp01_context.sqlite',
                scope=self.ids.ctx_scope, authority=self.ids.ctx_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp01_context.sqlite').exists(),
            )
        elif self.role == 'bp02':
            self.elig_store = art.ArtifactEligibilityStore(
                d / 'bp02_artifact_eligibility.sqlite',
                scope=self.ids.art_scope, authority=self.ids.elig_auth,
                scan_authority=self.ids.scan_auth, data_handling_authority=self.ids.art_dh_auth,
                lineage=self.ids.acc_lineage,
                create=not (d / 'bp02_artifact_eligibility.sqlite').exists(),
            )
        elif self.role == 'bp04':
            self.cap_store = caps.CapacityReservationStore(
                d / 'bp04_capacity.sqlite',
                scope=self.ids.cap_scope, authority=self.ids.cap_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_capacity.sqlite').exists(),
            )
            self.disp_store = disps.DispatchKnowledgeStore(
                d / 'bp04_dispatch.sqlite',
                scope=self.ids.disp_scope, authority=self.ids.disp_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_dispatch.sqlite').exists(),
            )
            self.conv_store = convs.ProviderConvergenceStore(
                d / 'bp04_convergence.sqlite',
                scope=self.ids.conv_scope, authority=self.ids.conv_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_convergence.sqlite').exists(),
            )
            self.handoff_store = ops.ResourceHandoffStore(
                d / 'bp04_handoff.sqlite',
                scope=self.ids.handoff_scope, authority=self.ids.handoff_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_handoff.sqlite').exists(),
            )
            self.cleanup_lc_store = cln.ResourceLifecycleCleanupStore(
                d / 'bp04_resource_cleanup.sqlite',
                scope=self.ids.cleanup_scope, authority=self.ids.cleanup_lc_auth,
                resource_key='rkey-ws-mp-1', lineage=self.ids.acc_lineage,
                create=not (d / 'bp04_resource_cleanup.sqlite').exists(),
            )
            self.cleanup_dp_store = cln.CleanupDispatchStore(
                d / 'bp04_cleanup_dispatch.sqlite',
                scope=self.ids.cleanup_scope, authority=self.ids.cleanup_dp_auth,
                lineage=self.ids.acc_lineage,
                create=not (d / 'bp04_cleanup_dispatch.sqlite').exists(),
            )

    def close(self) -> None:
        with self._lock:
            if self.trust is not None:
                self.trust.close()

    def health(self) -> dict:
        count = 0 if self.role_dir is None else len(list(self.role_dir.glob('*.sqlite')))
        return {
            'status': 'ok',
            'role': self.role,
            'sqlite_store_count': count,
        }

    def bp03_admit_and_grant(self, now: int = 20) -> dict:
        with self._lock, self.trust.frame_scope():
            comm_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 10, 10, 200)
            req_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 8, 15, 180)
            intent = seal_with(adm.CommercialIntentSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'intent-mp'), self.ids.proj_auth, self.ids.comm_issuer,
                self.ids.acc_lineage, 'work-order-exec', comm_bounds, 20, 150,
            ), adm.admission_digest)
            grant_snap = seal_with(gs.CommercialGrantSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gsnap-mp'), self.ids.proj_auth, self.ids.comm_issuer,
                self.ids.acc_lineage, comm_bounds, 'active', 20, 150,
            ), gs.grant_digest)
            grant_status = seal_with(adm.CommercialGrantStatusSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gstat-mp'), self.ids.proj_auth, self.ids.comm_issuer,
                grant_snap.reference, self.ids.acc_lineage, 'active', 20, 150,
            ), adm.admission_digest)
            policy = seal_with(adm.AdmissionPolicyRecord(
                ref(adm.ADMISSION_OWNER, 'pol-mp'), self.ids.adm_auth, self.ids.adm_scope,
                self.ids.acc_lineage, comm_bounds, 'allow', 10, 190,
            ), adm.admission_digest)
            adm_req = seal_with(adm.WorkOrderAdmissionRequest(
                ref(adm.ADMISSION_OWNER, 'cmd-adm-mp'), self.ids.adm_scope, self.ids.adm_auth, self.ids.acc_lineage,
                self.ids.actor, self.ids.work_order_identity, 'adm-dec-mp', intent.reference, grant_snap.reference,
                grant_status.reference, policy.reference, 'work-order-exec', req_bounds,
                'req-adm-mp', None, now,
            ), adm.admission_digest)
            adm_eval_auth = seal_with(adm.AdmissionEvaluationAuthorization(
                ref(adm.ADMISSION_OWNER, 'auth-adm-mp'), self.ids.adm_auth, adm_req.reference,
                self.ids.acc_lineage, now, now + 50, 'allowed',
            ), adm.admission_digest)
            adm_common = dict(
                policy_ref=self.ids.adm_scope, scope=adm_req.reference, execution=self.ids.adm_auth,
                purpose=adm.EVALUATE_PURPOSE, reader=self.ids.adm_auth,
                lineage_principal=self.ids.acc_lineage.principal, now=now,
            )
            adm_rec = self.adm_store.evaluate_admission(
                selected=adm_req, observed=adm_req,
                authorization=adm_eval_auth,
                authorization_frame=self.trust.make_frame(
                    artifact=adm_eval_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
                    issuer=self.ids.adm_auth, **adm_common,
                ),
                intent_snapshot=intent,
                intent_frame=self.trust.make_frame(
                    artifact=intent.reference, artifact_class='CommercialIntentSnapshot',
                    issuer=self.ids.proj_auth, **adm_common,
                ),
                grant_snapshot=grant_snap,
                grant_frame=self.trust.make_frame(
                    artifact=grant_snap.reference, artifact_class='CommercialGrantSnapshot',
                    issuer=self.ids.proj_auth, **adm_common,
                ),
                grant_status=grant_status,
                grant_status_frame=self.trust.make_frame(
                    artifact=grant_status.reference, artifact_class='CommercialGrantStatusSnapshot',
                    issuer=self.ids.proj_auth, **adm_common,
                ),
                policy=policy,
                policy_frame=self.trust.make_frame(
                    artifact=policy.reference, artifact_class='AdmissionPolicyRecord',
                    issuer=self.ids.adm_auth, **adm_common,
                ),
                now=now, verify=self.trust.verify,
            )
            wo_gcmd = seal_with(gs.IssueWorkOrderGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-wog-mp'), self.ids.grant_scope, self.ids.grant_auth, self.ids.acc_lineage,
                self.ids.work_order_identity, 'wo-grant-mp', grant_snap.reference, self.ids.actor,
                ref('BP03 Proposal', 'prop-wo-mp'), req_bounds, 'wo-grant', 'req-wog-mp', now,
            ), gs.grant_digest)
            wo_gov = seal_with(gs.GrantGovernanceAuthorization(
                ref(gs.GRANT_OWNER, 'gov-wog-mp'), self.ids.grant_auth, wo_gcmd.reference,
                self.ids.acc_lineage, now, now + 50, 'allowed',
            ), gs.grant_digest)
            wo_grec = self.grant_store.issue_work_order_grant(
                selected=wo_gcmd, observed=wo_gcmd, commercial_snapshot=grant_snap, authorization=wo_gov,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.grant_auth, scope=self.ids.grant_scope, execution=wo_gcmd.reference,
                    artifact=wo_gov.reference, artifact_class='grant-authorization',
                    issuer=self.ids.grant_auth, purpose=gs.ISSUE_WO_PURPOSE, reader=self.ids.grant_auth,
                    lineage_principal=self.ids.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
            )
            root_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 4, 18, 160)
            root_gcmd = seal_with(gs.IssueRunGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-rg-mp'), self.ids.grant_scope, self.ids.grant_auth, self.ids.acc_lineage,
                self.ids.work_order_identity, 'run-root-1', 'root', None, 'root-grant-mp',
                grant_snap.reference, wo_grec.grant.reference, None, self.ids.actor,
                ref('BP03 Proposal', 'prop-root-mp'), root_bounds, 'root-grant', 'req-rg-mp', now,
            ), gs.grant_digest)
            root_gov = seal_with(gs.GrantGovernanceAuthorization(
                ref(gs.GRANT_OWNER, 'gov-rg-mp'), self.ids.grant_auth, root_gcmd.reference,
                self.ids.acc_lineage, now, now + 50, 'allowed',
            ), gs.grant_digest)
            root_grec = self.grant_store.issue_run_grant(
                selected=root_gcmd, observed=root_gcmd, commercial_snapshot=grant_snap, authorization=root_gov,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.grant_auth, scope=self.ids.grant_scope, execution=root_gcmd.reference,
                    artifact=root_gov.reference, artifact_class='grant-authorization',
                    issuer=self.ids.grant_auth, purpose=gs.ISSUE_RUN_PURPOSE, reader=self.ids.grant_auth,
                    lineage_principal=self.ids.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp03',
                'admission_ref': asdict(adm_rec.decision.reference),
                'wo_grant_ref': asdict(wo_grec.grant.reference),
                'root_grant_ref': asdict(root_grec.grant.reference),
                'historical': bool(adm_rec.historical and wo_grec.historical and root_grec.historical),
            }

    def bp02_evaluate(self) -> dict:
        with self._lock:
            return {
                'role': 'bp02',
                'store_count': len(list(self.role_dir.glob('*.sqlite'))),
                'eligibility_ready': True,
            }

    def bp01_create_work_order(self, admission_ref: Ref, wo_grant_ref: Ref, root_grant_ref: Ref, now: int = 20) -> dict:
        with self._lock, self.trust.frame_scope():
            adm_dec = seal_with(es.AdmissionDecision(
                ref(es.BP01_OWNER, f'bp01-{admission_ref.identity}'), self.ids.exec_auth, self.ids.exec_scope,
                self.ids.exec_lineage, wo_grant_ref, root_grant_ref, 'admitted', now, now + 130,
            ), es.content_digest)
            cmd = seal_with(es.CreateWorkOrderCommand(
                ref(es.BP01_OWNER, 'cmd-wo-mp'), self.ids.exec_scope, self.ids.exec_auth, self.ids.exec_lineage,
                adm_dec.reference, wo_grant_ref, root_grant_ref,
                self.ids.work_order_identity, 'run-root-1', 'req-wo-mp', None, now,
            ), es.content_digest)
            authz = seal_with(es.ExecutionAuthorization(
                ref(es.BP03_POLICY_OWNER, 'auth-wo-mp'), self.ids.bp03_issuer,
                cmd.reference, self.ids.exec_lineage, now, now + 50, 'allowed',
            ), es.content_digest)
            rcpt = self.exec_store.create_work_order(
                selected=cmd, observed=cmd, admission=adm_dec, authorization=authz,
                admission_frame=self.trust.make_frame(
                    policy_ref=self.ids.exec_auth, scope=self.ids.exec_scope, execution=cmd.reference,
                    artifact=adm_dec.reference, artifact_class='execution-admission',
                    issuer=self.ids.exec_auth, purpose=es.CREATE_PURPOSE, reader=self.ids.exec_auth,
                    lineage_principal=self.ids.exec_lineage.principal, now=now,
                ),
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.exec_auth, scope=self.ids.exec_scope, execution=cmd.reference,
                    artifact=authz.reference, artifact_class='execution-authorization',
                    issuer=self.ids.bp03_issuer, purpose=es.CREATE_PURPOSE,
                    reader=self.ids.exec_auth, lineage_principal=self.ids.exec_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.exec_lineage.principal,
                now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp01',
                'work_order_identity': rcpt.work_order.identity,
                'phase': rcpt.work_order.phase,
                'historical': rcpt.historical,
            }

    def bp01_observation(self, now: int = 25) -> dict:
        with self._lock:
            uri = (self.role_dir / 'bp01_execution.sqlite').resolve().as_uri()
            with open_uri_transaction(
                uri, write=False, create=False,
                isolation_reason='b18-read-iso', durability_reason='b18-read-dur',
                set_synchronous=True, read_commit=True,
            ) as db:
                _, _, _, receipts_map, _, _, _ = self.exec_store._history(db)
                receipts = tuple(receipts_map.values())
            vis = obs.VisibilityPolicy(
                client_application=self.ids.exec_lineage.client_application,
                lineage=self.ids.exec_lineage,
                exposed_fields=(),
            )
            snap = obs.project_execution_observation(
                receipts,
                scope=self.ids.exec_scope,
                authority=self.ids.exec_auth,
                lineage=self.ids.exec_lineage,
                work_order_identity=self.ids.work_order_identity,
                visibility=vis,
                current_head_ref=receipts[-1].reference,
            )
            return {
                'role': 'bp01',
                'work_order_identity': snap.work_order_identity,
                'latest_sequence': snap.latest_sequence,
                'observation_digest': snap.observation_digest,
                'is_current_cut': snap.is_current_cut,
            }

    def bp04_reserve_capacity(self, now: int = 25) -> dict:
        with self._lock, self.trust.frame_scope():
            cmd = caps.AdmitCapacityCommand(
                reference=ref('Caller', 'cmd-cap-mp'),
                request='req-cap-mp',
                scope=self.ids.cap_scope,
                authority=self.ids.cap_auth,
                lineage=self.ids.data_lineage,
                reservation_identity='cap-res-mp-1',
                bucket_id='tenant-1-exec',
                bucket_limit=10,
                requested_units=4,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            authz = dhc.seal_record(dhc.ActionAuthorization(
                reference=ref(dhc.BP03_AUTH_OWNER, 'auth-cap-mp'),
                issuer=self.ids.bp03_issuer,
                command=cmd.reference,
                lineage=self.ids.data_lineage,
                observed_at=now,
                expires_at=now + 50,
                outcome='allowed',
            ), self.cap_store.FORMAT)
            frame = self.trust.make_frame(
                policy_ref=self.ids.cap_auth, scope=self.ids.cap_scope, execution=cmd.reference,
                artifact=authz.reference, artifact_class=self.cap_store.AUTH_CLASS,
                issuer=self.ids.bp03_issuer, purpose='bp04-capacity-admit',
                reader=self.ids.cap_auth, lineage_principal=self.ids.data_lineage.principal, now=now,
            )
            rcpt = self.cap_store.admit(
                selected=cmd, observed=cmd, authorization=authz, auth_frame=frame,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp04',
                'reservation_identity': rcpt.entity.reservation_identity,
                'state': rcpt.entity.state,
                'historical': rcpt.historical,
            }

    def gateway_health(self) -> dict:
        peer_health = {}
        for role in ('bp03', 'bp02', 'bp01', 'bp04'):
            url = self.peers.get(role)
            if not url:
                raise ValueError(f'missing-peer:{role}')
            st, body = _plain_http_json('GET', f'{url}/health')
            if st != 200 or body.get('status') != 'ok':
                raise RuntimeError(f'peer-unhealthy:{role}:{st}:{body}')
            peer_health[role] = body
        return {'status': 'ok', 'role': 'gateway', 'sqlite_store_count': 0, 'peers': peer_health}

    def gateway_run_topology(self) -> dict:
        st3, r3 = _signed_http_json(self.secret, 'POST', self.peers['bp03'], '/v1/bp03/admit-and-grant', {})
        if st3 != 200:
            raise RuntimeError(f'bp03-failed:{st3}:{r3}')
        st2, r2 = _signed_http_json(self.secret, 'POST', self.peers['bp02'], '/v1/bp02/evaluate', {})
        if st2 != 200:
            raise RuntimeError(f'bp02-failed:{st2}:{r2}')
        st1, r1 = _signed_http_json(self.secret, 'POST', self.peers['bp01'], '/v1/bp01/create-work-order', {
            'admission_ref': r3['admission_ref'],
            'wo_grant_ref': r3['wo_grant_ref'],
            'root_grant_ref': r3['root_grant_ref'],
        })
        if st1 != 200:
            raise RuntimeError(f'bp01-failed:{st1}:{r1}')
        st4, r4 = _signed_http_json(self.secret, 'POST', self.peers['bp04'], '/v1/bp04/reserve-capacity', {})
        if st4 != 200:
            raise RuntimeError(f'bp04-failed:{st4}:{r4}')
        sto, obs_body = _signed_http_json(self.secret, 'GET', self.peers['bp01'], '/v1/bp01/observation', None)
        if sto != 200:
            raise RuntimeError(f'bp01-obs-failed:{sto}:{obs_body}')
        return {
            'format': TOPOLOGY_FORMAT,
            'bp03': r3,
            'bp02': r2,
            'bp01': r1,
            'bp04': r4,
            'observation': obs_body,
            'maturity': {
                'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
                'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
                'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
                'deployment_qualified': False,
                'production_approved': PRODUCTION_APPROVED,
            },
        }


def _make_role_handler(service: OwnerRoleService, verifier: InterserviceAuthVerifier):
    class RoleHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, status: int, body: dict) -> None:
            raw = json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            try:
                if self.path == '/health':
                    self._send_json(200, service.health())
                    return
                verifier.verify('GET', self.path, self.headers, b'')
                if service.role == 'bp01' and self.path == '/v1/bp01/observation':
                    self._send_json(200, service.bp01_observation())
                    return
                if service.role == 'gateway' and self.path == '/v1/topology/health':
                    self._send_json(200, service.gateway_health())
                    return
                self._send_json(404, {'error': 'not-found', 'role': service.role, 'path': self.path})
            except PermissionError as exc:
                self._send_json(401, {'error': str(exc)})
            except ValueError as exc:
                self._send_json(400, {'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'error': f'internal-error:{type(exc).__name__}'})

        def do_POST(self) -> None:
            raw_len = self.headers.get('Content-Length', '0')
            try:
                length = int(raw_len)
            except (TypeError, ValueError):
                self._send_json(400, {'error': 'invalid-content-length'})
                return
            if length < 0 or length > MAX_BODY_BYTES:
                self._send_json(400, {'error': 'invalid-content-length'})
                return
            raw_body = self.rfile.read(length) if length > 0 else b''
            try:
                verifier.verify('POST', self.path, self.headers, raw_body)
            except PermissionError as exc:
                self._send_json(401, {'error': str(exc)})
                return
            try:
                payload = json.loads(raw_body.decode('utf-8')) if raw_body else {}
            except Exception:
                self._send_json(400, {'error': 'invalid-json-body'})
                return
            if not isinstance(payload, dict):
                self._send_json(400, {'error': 'json-body-must-be-object'})
                return

            try:
                if service.role == 'bp03' and self.path == '/v1/bp03/admit-and-grant':
                    self._send_json(200, service.bp03_admit_and_grant())
                    return
                if service.role == 'bp02' and self.path == '/v1/bp02/evaluate':
                    self._send_json(200, service.bp02_evaluate())
                    return
                if service.role == 'bp01' and self.path == '/v1/bp01/create-work-order':
                    self._send_json(200, service.bp01_create_work_order(
                        _decode_ref(payload.get('admission_ref')),
                        _decode_ref(payload.get('wo_grant_ref')),
                        _decode_ref(payload.get('root_grant_ref')),
                    ))
                    return
                if service.role == 'bp04' and self.path == '/v1/bp04/reserve-capacity':
                    self._send_json(200, service.bp04_reserve_capacity())
                    return
                if service.role == 'gateway' and self.path == '/v1/topology/run':
                    self._send_json(200, service.gateway_run_topology())
                    return
                self._send_json(404, {'error': 'not-found', 'role': service.role, 'path': self.path})
            except ValueError as exc:
                self._send_json(400, {'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'error': f'internal-error:{type(exc).__name__}'})

    return RoleHandler


def serve_role(
    role: str,
    *,
    data_dir: Optional[Path] = None,
    host: str = '127.0.0.1',
    port: int = 8080,
    peers: Optional[dict] = None,
    secret: Optional[str] = None,
) -> None:
    resolved_secret = os.environ.get(SECRET_ENV_VAR, '') if secret is None else secret
    verifier = InterserviceAuthVerifier(resolved_secret)
    service = OwnerRoleService(role, data_dir, peers=peers, secret=resolved_secret)
    server = None
    try:
        server = _VeronicaThreadingHTTPServer((host, port), _make_role_handler(service, verifier))

        def _handle_stop(signum, frame):
            raise SystemExit(0)

        signal.signal(signal.SIGTERM, _handle_stop)
        signal.signal(signal.SIGINT, _handle_stop)
        try:
            server.serve_forever(poll_interval=0.1)
        except (KeyboardInterrupt, SystemExit):
            pass
    finally:
        if server is not None:
            server.server_close()
        service.close()


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def _wait_role_health(base_url: str, proc: subprocess.Popen, expected_role: str, timeout: float = 15.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            err = proc.stderr.read().decode('utf-8', errors='replace') if proc.stderr else ''
            raise RuntimeError(f'role-process-exited:{expected_role}:{proc.returncode}:{err}')
        try:
            st, body = _plain_http_json('GET', f'{base_url}/health', timeout=2.0)
            if st == 200 and body.get('status') == 'ok' and body.get('role') == expected_role:
                return body
        except Exception:
            pass
        time.sleep(0.1)
    raise RuntimeError(f'role-health-timeout:{expected_role}')


def _stop_proc(proc: subprocess.Popen, *, sig: int = signal.SIGTERM) -> int:
    try:
        if proc.poll() is None:
            proc.send_signal(sig)
            try:
                proc.wait(timeout=10.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5.0)
        return int(proc.returncode if proc.returncode is not None else -1)
    finally:
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass


def verify_multiprocess_topology(
    data_dir: Path,
    *,
    python_executable: Optional[str] = None,
) -> dict:
    """Launch all 5 real OS processes, verify HMAC auth, isolation, and single-process SIGKILL recovery."""
    root_data = Path(data_dir).resolve()
    if root_data.exists() and any(root_data.iterdir()):
        raise ValueError('multiprocess-data-dir-not-empty')
    root_data.mkdir(parents=True, exist_ok=True)

    py = python_executable or sys.executable
    secret = secrets.token_hex(24)
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join([
        str((repo_root / 'src').resolve()),
        str((repo_root / 'spec/contract/source_inputs').resolve()),
    ])
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env[SECRET_ENV_VAR] = secret

    ports = {role: _find_free_port() for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')}
    urls = {role: f'http://127.0.0.1:{ports[role]}' for role in ports}
    peers_json = json.dumps({r: urls[r] for r in ('bp03', 'bp02', 'bp01', 'bp04')}, sort_keys=True)

    procs: Dict[str, subprocess.Popen] = {}

    def _spawn(role: str) -> subprocess.Popen:
        cmd = [
            py, '-B', '-m', 'veronica.cli', 'serve-role',
            '--role', role, '--host', '127.0.0.1', '--port', str(ports[role]),
        ]
        if role == 'gateway':
            cmd.extend(['--peers-json', peers_json])
        else:
            cmd.extend(['--data-dir', str(root_data)])
        return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            procs[role] = _spawn(role)
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            _wait_role_health(urls[role], procs[role], role)

        # 1. Unsigned request to protected backend endpoint MUST fail closed with 401
        st_unauth, _ = _plain_http_json('POST', f'{urls["bp03"]}/v1/bp03/admit-and-grant', {})
        if st_unauth != 401:
            raise RuntimeError(f'expected-401-unsigned:{st_unauth}')

        # 2. Tampered signature MUST fail closed with 401
        st_tamper, _ = _signed_http_json('wrong-secret-0123456789', 'POST', urls['bp03'], '/v1/bp03/admit-and-grant', {})
        if st_tamper != 401:
            raise RuntimeError(f'expected-401-tampered:{st_tamper}')

        # 3. Replay of exact signed headers MUST fail closed with 401
        body_bytes = b'{}'
        replay_headers = sign_interservice_headers(secret, 'POST', '/v1/bp02/evaluate', body_bytes)
        replay_headers['Content-Type'] = 'application/json'
        req_first = urlrequest.Request(f'{urls["bp02"]}/v1/bp02/evaluate', data=body_bytes, headers=replay_headers, method='POST')
        with urlrequest.urlopen(req_first, timeout=10.0) as resp:
            if resp.status != 200:
                raise RuntimeError(f'bp02-first-failed:{resp.status}')
        req_replay = urlrequest.Request(f'{urls["bp02"]}/v1/bp02/evaluate', data=body_bytes, headers=replay_headers, method='POST')
        try:
            urlrequest.urlopen(req_replay, timeout=10.0)
            raise RuntimeError('expected-401-nonce-replay')
        except urlerror.HTTPError as err:
            if err.code != 401:
                raise RuntimeError(f'expected-401-nonce-replay:{err.code}')

        # 4. Execute full 5-process cross-owner flow via gateway
        st_run1, run1 = _signed_http_json(secret, 'POST', urls['gateway'], '/v1/topology/run', {})
        if st_run1 != 200:
            raise RuntimeError(f'topology-run1-failed:{st_run1}:{run1}')
        obs_digest1 = run1['observation']['observation_digest']
        if not isinstance(obs_digest1, str) or not obs_digest1:
            raise RuntimeError('topology-obs-digest-missing')

        # 5. Hard-kill ONLY bp01 with SIGKILL (-9) while bp02/bp03/bp04/gateway stay alive, then restart ONLY bp01
        _stop_proc(procs['bp01'], sig=signal.SIGKILL)
        procs['bp01'] = _spawn('bp01')
        _wait_role_health(urls['bp01'], procs['bp01'], 'bp01')

        # 6. Re-run full flow via gateway -> bp01 recovers from disk idempotently with identical observation_digest
        st_run2, run2 = _signed_http_json(secret, 'POST', urls['gateway'], '/v1/topology/run', {})
        if st_run2 != 200:
            raise RuntimeError(f'topology-run2-failed:{st_run2}:{run2}')
        if run2['bp01'].get('historical') is not True:
            raise RuntimeError(f'bp01-expected-historical-after-sigkill:{run2["bp01"]}')
        if run2['observation']['observation_digest'] != obs_digest1:
            raise RuntimeError('bp01-observation-digest-drift-after-sigkill')

        # 7. Verify strict physical per-role SQLite isolation on disk
        actual_counts = {
            role: (
                0 if not (root_data / role).exists() else len(list((root_data / role).glob('*.sqlite')))
            )
            for role in ('bp03', 'bp01', 'bp02', 'bp04', 'gateway')
        }
        if actual_counts != EXPECTED_STORE_COUNTS:
            raise RuntimeError(f'store-isolation-mismatch:{actual_counts}')
        if (root_data / 'gateway').exists():
            raise RuntimeError('gateway-created-data-dir')

        exit_codes = {role: _stop_proc(proc, sig=signal.SIGTERM) for role, proc in procs.items()}
        procs.clear()
        if any(code != 0 for code in exit_codes.values()):
            raise RuntimeError(f'unclean-sigterm-exit:{exit_codes}')
    finally:
        for proc in procs.values():
            _stop_proc(proc, sig=signal.SIGTERM)

    return {
        'format': TOPOLOGY_FORMAT,
        'verified': True,
        'processes_verified': 5,
        'auth_guards_verified': {
            'unsigned_rejected_401': True,
            'tampered_rejected_401': True,
            'nonce_replay_rejected_401': True,
        },
        'bp01_sigkill_isolated_recovery_verified': True,
        'observation_digest': obs_digest1,
        'per_role_sqlite_counts': actual_counts,
        'total_sqlite_stores': sum(actual_counts.values()),
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
        },
    }
