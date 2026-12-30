"""Offline Sandbox Provider Conformance Test Kit (CTK) & Qualification Evidence Collector.

Verifies ANY implementation behind `NeutralSandboxWorkspacePort` + `NeutralSandboxExecPort`
against Veronica's DR-05/DR-06/DR-07/DR-08/DR-09 invariants:
  1. Manifest & neutral profile verification
  2. Idempotent workspace allocation & inspect
  3. Bounded UTF-8 command execution & strict operation digest/result reconciliation
  4. Durable operation deduplication & explicit `SandboxIdempotencyConflictError` rejection
  5. Real endpoint fencing enforcement (explicit `SandboxFencingRejectedError` on stale fencing_token)
  6. Fenced cleanup termination with verified physical-deletion receipt (HTTP 200/204 + receipt ID)

Honesty boundary: CTK produces observed behavioral evidence ONLY; it NEVER fabricates formal
governance admission (`formal_admitted`) or tenant explicit grant facts.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import secrets
from typing import Any, Dict, List

from veronica.adapters.sandbox_boundary import SandboxBoundaryError
from veronica.adapters.sandbox_provider_adapters import (
    SandboxFencingRejectedError,
    SandboxIdempotencyConflictError,
    compute_exec_request_digest,
)
from veronica.sandbox_contract import (
    NeutralSandboxCapabilityPort,
    NeutralSandboxCleanupReceiptPort,
    NeutralSandboxExecPort,
    NeutralSandboxLifecyclePort,
    NeutralSandboxWorkspacePort,
    VALID_EXECUTION_GUARANTEES,
)


@dataclass(frozen=True)
class CtkCheckResult:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class SandboxCtkReport:
    adapter_kind: str
    provider_name: str
    provider_version: str
    declared_guarantee_tier: str
    observed_guarantee_tier: str
    endpoint_fencing_proven: bool
    all_required_passed: bool
    observed_qualification_candidate: str
    checks: tuple[CtkCheckResult, ...]
    endpoint_evidence: Dict[str, bool] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'adapter_kind': self.adapter_kind,
            'provider_name': self.provider_name,
            'provider_version': self.provider_version,
            'declared_guarantee_tier': self.declared_guarantee_tier,
            'observed_guarantee_tier': self.observed_guarantee_tier,
            'endpoint_fencing_proven': self.endpoint_fencing_proven,
            'endpoint_evidence': dict(self.endpoint_evidence),
            'all_required_passed': self.all_required_passed,
            'observed_qualification_candidate': self.observed_qualification_candidate,
            'formal_admission_granted': False,
            'checks': [asdict(c) for c in self.checks],
        }


def verify_sandbox_adapter(
    adapter: NeutralSandboxWorkspacePort,
    *,
    cleanup_auth_fixture: Optional[Any] = None,
) -> SandboxCtkReport:
    """Execute the offline conformance test kit against a sandbox adapter instance."""
    checks: List[CtkCheckResult] = []
    if not isinstance(adapter, NeutralSandboxWorkspacePort):
        raise TypeError('ctk-adapter-missing-workspace-port')
    has_exec = isinstance(adapter, NeutralSandboxExecPort)

    # 1. Manifest check
    manifest = adapter.manifest()
    adapter_kind = str(manifest.get('adapter_kind') or adapter.adapter_kind())
    provider_name = str(manifest.get('provider_name') or 'unknown')
    provider_version = str(manifest.get('provider_version') or '0.0.0')
    declared_tier = str(manifest.get('guarantee_tier') or 'single_dispatch_attempt')
    profiles = list(manifest.get('profiles') or [])
    manifest_ok = declared_tier in VALID_EXECUTION_GUARANTEES and bool(profiles)
    checks.append(CtkCheckResult(
        name='manifest_and_profiles',
        passed=manifest_ok,
        detail=f'tier={declared_tier} profiles={len(profiles)} version={provider_version}',
    ))

    # 2. Idempotent workspace creation + inspect
    alloc_id = f'ctk_alloc_{secrets.token_hex(6)}'
    idem_create = f'ctk_create_{secrets.token_hex(6)}'
    ws1 = adapter.create_workspace(
        allocation_id=alloc_id,
        idempotency_key=idem_create,
        fencing_token=10,
        profiles=['workspace', 'exec'] if has_exec else ['workspace'],
    )
    ws2 = adapter.create_workspace(
        allocation_id=alloc_id,
        idempotency_key=idem_create,
        fencing_token=10,
        profiles=['workspace', 'exec'] if has_exec else ['workspace'],
    )
    remote_ws_id = ws1['remote_workspace_id']
    gen = int(ws1.get('generation') or 1)
    inspected = adapter.inspect_workspace(remote_ws_id)
    create_ok = (ws2['remote_workspace_id'] == remote_ws_id) and (inspected['remote_workspace_id'] == remote_ws_id)
    checks.append(CtkCheckResult(
        name='workspace_lifecycle_and_idempotency',
        passed=create_ok,
        detail=f'remote_workspace_id={remote_ws_id} gen={gen}',
    ))

    endpoint_fencing_proven = False
    dedup_proven = False
    reconcile_proven = False
    attach_fencing_proven = False
    detach_fencing_proven = False
    hibernate_fencing_proven = False
    hydrate_fencing_proven = False
    cleanup_receipt_proven = False
    cur_fencing = 10

    if has_exec:
        exec_port: NeutralSandboxExecPort = adapter  # type: ignore[assignment]
        # 3. Exec + bounded output + strict operation identity & digest reconciliation
        op_id = f'ctk_op_{secrets.token_hex(6)}'
        idem_exec = f'ctk_idem_{secrets.token_hex(6)}'
        cmd = 'echo ctk-ok'
        digest = compute_exec_request_digest(command=cmd, cwd=None, timeout_seconds=15)
        res1 = exec_port.submit_exec(
            remote_ws_id,
            operation_id=op_id,
            attempt_id='att-1',
            idempotency_key=idem_exec,
            request_digest=digest,
            expected_generation=gen,
            fencing_token=10,
            command=cmd,
            timeout_seconds=15,
        )
        op_lookup = exec_port.get_operation(res1['remote_operation_id'])
        lookup_exec = op_lookup.get('exec') if isinstance(op_lookup.get('exec'), dict) else {}
        reconcile_proven = (
            op_lookup.get('remote_operation_id') == res1.get('remote_operation_id')
            and op_lookup.get('status') == 'completed'
            and op_lookup.get('request_digest') == digest
            and lookup_exec.get('exit_code') == 0
        )
        exec_ok = (
            res1.get('ok') is True
            and type(res1.get('exit_code')) is int
            and res1.get('exit_code') == 0
            and reconcile_proven
        )
        checks.append(CtkCheckResult(
            name='exec_and_reconciliation',
            passed=exec_ok,
            detail=f'exit_code={res1.get("exit_code")} op_status={op_lookup.get("status")} digest_matched={op_lookup.get("request_digest") == digest}',
        ))

        # 4. Durable operation deduplication + EXPLICIT SandboxIdempotencyConflictError
        res_dup = exec_port.submit_exec(
            remote_ws_id,
            operation_id=op_id,
            attempt_id='att-2',
            idempotency_key=idem_exec,
            request_digest=digest,
            expected_generation=gen,
            fencing_token=10,
            command=cmd,
            timeout_seconds=15,
        )
        conflict_rejected = False
        try:
            exec_port.submit_exec(
                remote_ws_id,
                operation_id=op_id,
                attempt_id='att-3',
                idempotency_key=idem_exec,
                request_digest=compute_exec_request_digest(command='echo DIFFERENT', cwd=None, timeout_seconds=15),
                expected_generation=gen,
                fencing_token=10,
                command='echo DIFFERENT',
                timeout_seconds=15,
            )
        except SandboxIdempotencyConflictError:
            conflict_rejected = True
        dedup_proven = (
            res_dup.get('remote_operation_id') == res1.get('remote_operation_id')
            and bool(res_dup.get('deduplicated', False))
            and conflict_rejected
        )
        checks.append(CtkCheckResult(
            name='durable_operation_dedup',
            passed=dedup_proven,
            detail=f'deduplicated={res_dup.get("deduplicated")} conflict_rejected={conflict_rejected}',
        ))

        # 5. Actual endpoint fencing enforcement — requires explicit SandboxFencingRejectedError!
        op_fence_hi = f'ctk_fence_hi_{secrets.token_hex(6)}'
        res_hi = exec_port.submit_exec(
            remote_ws_id,
            operation_id=op_fence_hi,
            attempt_id='att-1',
            idempotency_key=op_fence_hi,
            request_digest=digest,
            expected_generation=gen,
            fencing_token=11,
            command=cmd,
            timeout_seconds=15,
        )
        stale_rejected = False
        if res_hi.get('ok') is True:
            op_fence_stale = f'ctk_fence_stale_{secrets.token_hex(6)}'
            try:
                exec_port.submit_exec(
                    remote_ws_id,
                    operation_id=op_fence_stale,
                    attempt_id='att-1',
                    idempotency_key=op_fence_stale,
                    request_digest=digest,
                    expected_generation=gen,
                    fencing_token=10,
                    command=cmd,
                    timeout_seconds=15,
                )
            except SandboxFencingRejectedError:
                stale_rejected = True
        endpoint_fencing_proven = stale_rejected
        cur_fencing = 11
        checks.append(CtkCheckResult(
            name='endpoint_fencing_enforcement',
            passed=endpoint_fencing_proven,
            detail=f'stale_token_rejected={stale_rejected}',
        ))

    # Optional extension CTK checks (ONLY run when manifest explicitly declares strict bool True)
    if manifest.get('dynamic_capabilities_supported') is True and isinstance(adapter, NeutralSandboxCapabilityPort):
        cap_port: NeutralSandboxCapabilityPort = adapter
        target_profile = next((p for p in profiles if 'exec' not in p and 'workspace' not in p), 'document_render')
        cur_fencing += 1
        attach_stale_rejected = False
        try:
            att_ok = cap_port.attach_capability(
                remote_ws_id,
                capability_profile_ref=target_profile,
                operation_id=f'ctk_att_{secrets.token_hex(6)}',
                idempotency_key=f'ctk_att_idem_{secrets.token_hex(6)}',
                expected_generation=gen,
                fencing_token=cur_fencing,
            )
            if att_ok.get('attached') is True:
                try:
                    cap_port.attach_capability(
                        remote_ws_id,
                        capability_profile_ref=target_profile,
                        operation_id=f'ctk_att_stale_{secrets.token_hex(6)}',
                        idempotency_key=f'ctk_att_stale_idem_{secrets.token_hex(6)}',
                        expected_generation=gen,
                        fencing_token=cur_fencing - 1,
                    )
                except SandboxFencingRejectedError:
                    attach_stale_rejected = True
        except Exception:
            attach_stale_rejected = False
        attach_fencing_proven = attach_stale_rejected
        checks.append(CtkCheckResult(
            name='dynamic_capability_attach_fencing',
            passed=attach_fencing_proven,
            detail=f'stale_token_rejected={attach_stale_rejected}',
        ))

        cur_fencing += 1
        detach_stale_rejected = False
        try:
            det_ok = cap_port.detach_capability(
                remote_ws_id,
                capability_profile_ref=target_profile,
                operation_id=f'ctk_det_{secrets.token_hex(6)}',
                idempotency_key=f'ctk_det_idem_{secrets.token_hex(6)}',
                expected_generation=gen,
                fencing_token=cur_fencing,
            )
            if det_ok.get('detached') is True:
                try:
                    cap_port.detach_capability(
                        remote_ws_id,
                        capability_profile_ref=target_profile,
                        operation_id=f'ctk_det_stale_{secrets.token_hex(6)}',
                        idempotency_key=f'ctk_det_stale_idem_{secrets.token_hex(6)}',
                        expected_generation=gen,
                        fencing_token=cur_fencing - 1,
                    )
                except SandboxFencingRejectedError:
                    detach_stale_rejected = True
        except Exception:
            detach_stale_rejected = False
        detach_fencing_proven = detach_stale_rejected
        checks.append(CtkCheckResult(
            name='dynamic_capability_detach_fencing',
            passed=detach_fencing_proven,
            detail=f'stale_token_rejected={detach_stale_rejected}',
        ))

    if manifest.get('hibernation_supported') is True and isinstance(adapter, NeutralSandboxLifecyclePort):
        lc_port: NeutralSandboxLifecyclePort = adapter
        cur_fencing += 1
        hib_stale_rejected = False
        hgen = 0
        try:
            hib_res = lc_port.hibernate_workspace(
                remote_ws_id,
                operation_id=f'ctk_hib_{secrets.token_hex(6)}',
                idempotency_key=f'ctk_hib_idem_{secrets.token_hex(6)}',
                expected_generation=gen,
                fencing_token=cur_fencing,
            )
            hgen = int(hib_res.get('hibernation_generation') or 0)
            if hib_res.get('state') == 'HIBERNATED' and hgen > 0:
                try:
                    lc_port.hibernate_workspace(
                        remote_ws_id,
                        operation_id=f'ctk_hib_stale_{secrets.token_hex(6)}',
                        idempotency_key=f'ctk_hib_stale_idem_{secrets.token_hex(6)}',
                        expected_generation=gen,
                        fencing_token=cur_fencing - 1,
                    )
                except SandboxFencingRejectedError:
                    hib_stale_rejected = True
        except Exception:
            hib_stale_rejected = False
        hibernate_fencing_proven = hib_stale_rejected
        checks.append(CtkCheckResult(
            name='lifecycle_hibernate_fencing',
            passed=hibernate_fencing_proven,
            detail=f'stale_token_rejected={hib_stale_rejected} hgen={hgen}',
        ))

        cur_fencing += 1
        hyd_stale_rejected = False
        if hgen > 0:
            try:
                hyd_res = lc_port.hydrate_workspace(
                    remote_ws_id,
                    operation_id=f'ctk_hyd_{secrets.token_hex(6)}',
                    idempotency_key=f'ctk_hyd_idem_{secrets.token_hex(6)}',
                    expected_hibernation_generation=hgen,
                    fencing_token=cur_fencing,
                )
                if hyd_res.get('state') in ('READY', 'ACTIVE'):
                    gen = int(hyd_res.get('generation') or gen)
                    try:
                        lc_port.hydrate_workspace(
                            remote_ws_id,
                            operation_id=f'ctk_hyd_stale_{secrets.token_hex(6)}',
                            idempotency_key=f'ctk_hyd_stale_idem_{secrets.token_hex(6)}',
                            expected_hibernation_generation=hgen,
                            fencing_token=cur_fencing - 1,
                        )
                    except SandboxFencingRejectedError:
                        hyd_stale_rejected = True
            except Exception:
                hyd_stale_rejected = False
        hydrate_fencing_proven = hyd_stale_rejected
        checks.append(CtkCheckResult(
            name='lifecycle_hydrate_fencing',
            passed=hydrate_fencing_proven,
            detail=f'stale_token_rejected={hyd_stale_rejected}',
        ))

    # 6. Fenced cleanup destroy with strict 5-case effect-boundary auth probes + real second workspace + deletion receipt
    # Create a real second workspace so cross-workspace scope tests use genuinely valid auth for a DIFFERENT live workspace!
    other_ws_id = ''
    other_gen = 1
    other_fence = 10
    try:
        other_ws = adapter.create_workspace(
            allocation_id=f'ctk_other_alloc_{secrets.token_hex(6)}',
            idempotency_key=f'ctk_other_create_{secrets.token_hex(6)}',
            fencing_token=10,
            profiles=['workspace'],
        )
        other_ws_id = str(other_ws.get('remote_workspace_id') or '')
        other_gen = int(other_ws.get('generation') or 1)
    except Exception:
        other_ws_id = ''

    def _opaque_tuple() -> tuple[str, str, str]:
        tag = secrets.token_hex(6)
        return (
            f'clnb_{secrets.token_hex(12)}',
            f'bp04:adm:acme:ctk:r1:{tag}',
            f'bp03:eff:acme:ctk:r1:{tag}:{secrets.token_hex(6)}',
        )

    def _fixture_call(method_name: str, ws_target: str) -> tuple[str, str, str]:
        fn = getattr(cleanup_auth_fixture, method_name, None) if cleanup_auth_fixture is not None else None
        if callable(fn):
            res = fn(ws_target)
            return str(res[0]), str(res[1]), str(res[2])
        # Fail-closed opaque fallback when no authority fixture is supplied (zero hardcoded magic tokens!).
        return _opaque_tuple()

    valid_cb_id, valid_adm_ref, valid_eff_ref = _fixture_call('issue_valid', remote_ws_id)
    if other_ws_id:
        other_cb_id, other_adm_ref, other_eff_ref = _fixture_call('issue_valid', other_ws_id)
    else:
        other_cb_id, other_adm_ref, other_eff_ref = _opaque_tuple()

    cleanup_stale_rejected = False
    try:
        adapter.destroy_workspace(
            remote_ws_id,
            expected_generation=gen,
            fencing_token=max(1, cur_fencing - 1),
            operation_id=f'ctk_destroy_stale_{secrets.token_hex(6)}',
            cleanup_binding_id=valid_cb_id,
            bp04_admission_ref=valid_adm_ref,
            bp03_effect_auth_ref=valid_eff_ref,
        )
    except SandboxFencingRejectedError:
        cleanup_stale_rejected = True
    except SandboxBoundaryError:
        cleanup_stale_rejected = False

    def _probe_auth_rejected(*, cb: str, adm: str, eff: str, tag: str) -> bool:
        try:
            adapter.destroy_workspace(
                remote_ws_id,
                expected_generation=gen,
                fencing_token=cur_fencing,
                operation_id=f'ctk_destroy_{tag}_{secrets.token_hex(6)}',
                cleanup_binding_id=cb,
                bp04_admission_ref=adm,
                bp03_effect_auth_ref=eff,
            )
            return False
        except SandboxFencingRejectedError:
            # Fencing conflict (409) MUST NOT masquerade as authorization rejection!
            return False
        except SandboxBoundaryError as exc:
            return exc.status_code in (401, 403)
        except Exception:
            return False

    # Probe 5 distinct effect-boundary auth failures (strictly HTTP 401/403, NOT 409!):
    #   a) missing/empty auth
    #   b) same-format opaque unissued auth (ZERO negative keywords — catches format-only validators!)
    #   c) valid auth issued for a DIFFERENT real workspace (cross-workspace scope isolation)
    #   d) distinct revoked auth (opaque via authority fixture)
    #   e) distinct expired auth (opaque via authority fixture)
    cleanup_missing_auth_rejected = _probe_auth_rejected(cb='', adm='', eff='', tag='missing')
    unissued_cb, unissued_adm, unissued_eff = _fixture_call('make_unissued', remote_ws_id)
    cleanup_unissued_auth_rejected = _probe_auth_rejected(
        cb=unissued_cb,
        adm=unissued_adm,
        eff=unissued_eff,
        tag='unissued',
    )
    cleanup_wrong_scope_rejected = bool(other_ws_id) and _probe_auth_rejected(
        cb=other_cb_id,
        adm=other_adm_ref,
        eff=other_eff_ref,
        tag='scope',
    )
    revoked_cb, revoked_adm, revoked_eff = _fixture_call('issue_revoked', remote_ws_id)
    cleanup_revoked_auth_rejected = _probe_auth_rejected(
        cb=revoked_cb,
        adm=revoked_adm,
        eff=revoked_eff,
        tag='revoked',
    )
    expired_cb, expired_adm, expired_eff = _fixture_call('issue_expired', remote_ws_id)
    cleanup_expired_auth_rejected = _probe_auth_rejected(
        cb=expired_cb,
        adm=expired_adm,
        eff=expired_eff,
        tag='expired',
    )
    # Confirm negative probes did NOT actually delete the workspace!
    ws_alive_after_neg = False
    try:
        post_neg = adapter.inspect_workspace(remote_ws_id)
        ws_alive_after_neg = (
            isinstance(post_neg, dict)
            and str(post_neg.get('remote_workspace_id') or '') == remote_ws_id
        )
    except Exception:
        ws_alive_after_neg = False

    cleanup_auth_rejected = (
        cleanup_missing_auth_rejected
        and cleanup_unissued_auth_rejected
        and cleanup_wrong_scope_rejected
        and cleanup_revoked_auth_rejected
        and cleanup_expired_auth_rejected
        and ws_alive_after_neg
    )

    destroy_op_id = f'ctk_destroy_{secrets.token_hex(6)}'
    destroy_res: Dict[str, Any] = {}
    destroy_err = ''
    try:
        destroy_res = adapter.destroy_workspace(
            remote_ws_id,
            expected_generation=gen,
            fencing_token=cur_fencing,
            operation_id=destroy_op_id,
            cleanup_binding_id=valid_cb_id,
            bp04_admission_ref=valid_adm_ref,
            bp03_effect_auth_ref=valid_eff_ref,
        )
    except SandboxBoundaryError as exc:
        destroy_err = exc.error_code
        destroy_res = {'verified_deleted': False, 'http_status': exc.status_code}
    # Best-effort teardown of the auxiliary cross-workspace CTK probe workspace using its own valid auth
    if other_ws_id:
        try:
            adapter.destroy_workspace(
                other_ws_id,
                expected_generation=other_gen,
                fencing_token=other_fence,
                operation_id=f'ctk_destroy_other_{secrets.token_hex(6)}',
                cleanup_binding_id=other_cb_id,
                bp04_admission_ref=other_adm_ref,
                bp03_effect_auth_ref=other_eff_ref,
            )
        except Exception:
            pass
    destroy_ok = (
        cleanup_stale_rejected
        and cleanup_auth_rejected
        and not destroy_err
        and destroy_res.get('verified_deleted') is True
        and destroy_res.get('http_status') in (200, 204)
        and type(destroy_res.get('deletion_receipt_id')) is str
        and bool(destroy_res.get('deletion_receipt_id'))
        and destroy_res.get('deletion_receipt_id') == destroy_res.get('deletion_receipt_id').strip()
        and destroy_res.get('remote_workspace_id') == remote_ws_id
        and destroy_res.get('operation_id') == destroy_op_id
        and destroy_res.get('cleanup_binding_id') == valid_cb_id
        and int(destroy_res.get('remote_generation') or 0) == gen
        and int(destroy_res.get('fencing_token') or 0) == cur_fencing
        and type(destroy_res.get('executor_identity')) is str
        and bool(destroy_res.get('executor_identity'))
    )
    cleanup_receipt_proven = destroy_ok
    if destroy_ok and isinstance(adapter, NeutralSandboxCleanupReceiptPort):
        try:
            rcpt = adapter.get_cleanup_receipt(
                remote_ws_id,
                operation_id=destroy_op_id,
                expected_generation=gen,
                cleanup_binding_id=valid_cb_id,
            )
            if rcpt.get('http_status') != 404:
                cleanup_receipt_proven = bool(
                    rcpt.get('verified_deleted') is True
                    and type(rcpt.get('deletion_receipt_id')) is str
                    and bool(rcpt.get('deletion_receipt_id'))
                    and int(rcpt.get('fencing_token') or 0) == cur_fencing
                )
        except Exception:
            cleanup_receipt_proven = False
    checks.append(CtkCheckResult(
        name='fenced_destroy_cleanup',
        passed=destroy_ok,
        detail=(
            f'stale_rejected={cleanup_stale_rejected} '
            f'missing_auth={cleanup_missing_auth_rejected} '
            f'unissued_auth={cleanup_unissued_auth_rejected} '
            f'wrong_scope={cleanup_wrong_scope_rejected} '
            f'revoked_auth={cleanup_revoked_auth_rejected} '
            f'expired_auth={cleanup_expired_auth_rejected} '
            f'alive_after_neg={ws_alive_after_neg} '
            f'http_status={destroy_res.get("http_status")} '
            f'verified_deleted={destroy_res.get("verified_deleted")} '
            f'receipt={bool(destroy_res.get("deletion_receipt_id"))}'
        ),
    ))

    if dedup_proven and reconcile_proven:
        observed_tier = 'durable_dedup_exec'
    elif reconcile_proven:
        observed_tier = 'reconcilable_exec'
    else:
        observed_tier = 'single_dispatch_attempt'

    all_passed = all(c.passed for c in checks)
    # P1-10: Never recommend a qualification tier if ANY required check failed or fencing is unproven.
    if not all_passed or not endpoint_fencing_proven or adapter_kind == 'legacy_composable':
        candidate = 'offline_evaluation_only'
    elif observed_tier == 'durable_dedup_exec':
        candidate = 'ha_production_candidate_pending_formal_admission'
    else:
        candidate = 'restricted_execution_candidate_pending_formal_admission'

    endpoint_evidence = {
        'exec_fencing_proven': endpoint_fencing_proven,
        'attach_capability_fencing_proven': attach_fencing_proven,
        'detach_capability_fencing_proven': detach_fencing_proven,
        'hibernate_fencing_proven': hibernate_fencing_proven,
        'hydrate_fencing_proven': hydrate_fencing_proven,
        'cleanup_missing_auth_rejected': cleanup_missing_auth_rejected,
        'cleanup_unissued_auth_rejected': cleanup_unissued_auth_rejected,
        'cleanup_wrong_scope_rejected': cleanup_wrong_scope_rejected,
        'cleanup_revoked_auth_rejected': cleanup_revoked_auth_rejected,
        'cleanup_expired_auth_rejected': cleanup_expired_auth_rejected,
        'cleanup_auth_rejected': cleanup_auth_rejected,
        'cleanup_receipt_proven': cleanup_receipt_proven,
    }

    return SandboxCtkReport(
        adapter_kind=adapter_kind,
        provider_name=provider_name,
        provider_version=provider_version,
        declared_guarantee_tier=declared_tier,
        observed_guarantee_tier=observed_tier,
        endpoint_fencing_proven=endpoint_fencing_proven,
        all_required_passed=all_passed,
        observed_qualification_candidate=candidate,
        checks=tuple(checks),
        endpoint_evidence=endpoint_evidence,
    )
