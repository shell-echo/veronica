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

from dataclasses import asdict, dataclass
import secrets
from typing import Any, Dict, List

from veronica.adapters.sandbox_provider_adapters import (
    SandboxFencingRejectedError,
    SandboxIdempotencyConflictError,
    compute_exec_request_digest,
)
from veronica.sandbox_contract import (
    NeutralSandboxExecPort,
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            'adapter_kind': self.adapter_kind,
            'provider_name': self.provider_name,
            'provider_version': self.provider_version,
            'declared_guarantee_tier': self.declared_guarantee_tier,
            'observed_guarantee_tier': self.observed_guarantee_tier,
            'endpoint_fencing_proven': self.endpoint_fencing_proven,
            'all_required_passed': self.all_required_passed,
            'observed_qualification_candidate': self.observed_qualification_candidate,
            'formal_admission_granted': False,
            'checks': [asdict(c) for c in self.checks],
        }


def verify_sandbox_adapter(adapter: NeutralSandboxWorkspacePort) -> SandboxCtkReport:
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
        checks.append(CtkCheckResult(
            name='endpoint_fencing_enforcement',
            passed=endpoint_fencing_proven,
            detail=f'stale_token_rejected={stale_rejected}',
        ))

    # 6. Fenced cleanup destroy with strict physical-deletion receipt (HTTP 200/204 + receipt_id)
    destroy_res = adapter.destroy_workspace(
        remote_ws_id,
        expected_generation=gen,
        fencing_token=11 if has_exec else 10,
        operation_id=f'ctk_destroy_{secrets.token_hex(6)}',
        cleanup_binding_id='ctk_cleanup_binding',
    )
    destroy_ok = (
        destroy_res.get('verified_deleted') is True
        and destroy_res.get('http_status') in (200, 204)
        and bool(str(destroy_res.get('deletion_receipt_id') or '').strip())
    )
    checks.append(CtkCheckResult(
        name='fenced_destroy_cleanup',
        passed=destroy_ok,
        detail=(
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
    )
