"""Automated r36 Deployment Qualification candidate verifier (CT738).

Pure Python 3.9+ standard library, zero third-party dependencies, zero test imports.
Executes 8 hermetic, deterministic deployment qualification checks (`DQ-01`..`DQ-08`)
and emits a tamper-evident `veronica-r36-deployment-qualification-v1` candidate evidence
report bound to `KernelBaselineRevision`, `k8s_a3_contracts_digest`, and the archived
r36 8+1 Ed25519 keyring / signed bundle digests.

Honesty boundary (r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`):
  Local/CI deployment qualification candidate evidence NEVER constitutes formal
  `DeploymentQualificationGate` approval, public activation, or `ProductionApproval`
  (`prototype_only: true`, `formal_deployment_qualification_passed: false`,
  `public_activation_created: false`, `production_approved: false`, and all 8 subject
  maturity flags preserved unchanged).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any, Dict, List, Optional, Tuple

from veronica.adapters.http_boundary import (
    HttpAdapterRequest,
    MultiTenantAsgiAdapter,
)
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.container_verifier import (
    validate_a3_container_contracts,
    validate_container_packaging_contracts,
    validate_k8s_a3_deployment_contracts,
    validate_multitenant_container_contracts,
    verify_a3_multi_replica_stack,
)
from veronica.dependency_lock_verifier import (
    collect_dependency_lock_baseline,
    verify_lock_baseline_report,
    verify_runtime_candidate_lock,
)
from veronica.gate_evidence_verifiers import (
    _canonical_digest,
    _hermetic_probe_env,
    _http_json_request,
    _pick_free_loopback_port,
    _run_check,
    _terminate_process_cleanly,
    _wait_for_ready,
    load_gate_evidence_file,
)
from veronica.governed_agent_runner import verify_agent_audit_snapshot
from veronica.kernel_freeze_chain import (
    ALL_KERNEL_FREEZE_CHAIN_GATES,
    _honest_maturity,
    _parse_utc_iso8601,
    build_kernel_baseline_revision,
    evaluate_kernel_freeze_chain,
    verify_kernel_baseline_revision,
    verify_kernel_freeze_chain_report,
)
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.signed_gate_bundle import (
    SIGNED_GATE_BUNDLE_FORMAT,
    _SIGNED_BUNDLE_BODY_KEYS,
    validate_keyring_separation_of_duties,
    verify_gate_keyring,
    verify_signed_gate_result,
)
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
)
from veronica.workbench_ui import WORKBENCH_CSP


DEPLOYMENT_QUALIFICATION_FORMAT = 'veronica-r36-deployment-qualification-v1'
DEPLOYMENT_QUALIFICATION_SUBJECT_BRANCH = 'DeploymentQualificationSubjectRevision'
EXPECTED_DQ_CHECK_IDS: Tuple[str, ...] = (
    'DQ-01',
    'DQ-02',
    'DQ-03',
    'DQ-04',
    'DQ-05',
    'DQ-06',
    'DQ-07',
    'DQ-08',
)

_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}\Z')
_CHECK_ENTRY_KEYS = frozenset(('check_id', 'domain', 'passed', 'detail'))
_DQ_BODY_KEYS = frozenset((
    'format',
    'subject_branch',
    'kernel_baseline_digest',
    'k8s_a3_contracts_digest',
    'archived_keyring_digest',
    'archived_signed_bundle_digest',
    'checks',
    'check_count',
    'passed_count',
    'failed_count',
    'all_checks_passed',
    'prototype_only',
    'formal_deployment_qualification_passed',
    'public_activation_created',
    'production_approved',
    'maturity',
))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _headers_lower_map(headers: Tuple[Tuple[str, str], ...]) -> Dict[str, str]:
    return {k.lower(): v for k, v in headers}


def _backup_sqlite_tree(src_root: Path, dst_root: Path) -> int:
    """Perform an atomic online SQLite backup (`sqlite3.Connection.backup`) of a tenant data tree."""
    _require(not src_root.is_symlink() and not dst_root.is_symlink(), 'dq-backup-symlink-rejected')
    sqlite_count = 0
    for dirpath, dirnames, filenames in os.walk(str(src_root), followlinks=False):
        cur_dir = Path(dirpath)
        _require(not cur_dir.is_symlink(), 'dq-backup-symlink-rejected')
        dirnames.sort()
        filenames.sort()
        for dname in dirnames:
            dpath = cur_dir / dname
            _require(not dpath.is_symlink(), 'dq-backup-symlink-rejected')
            rel = dpath.relative_to(src_root)
            target_dir = dst_root / rel
            _require(not target_dir.is_symlink(), 'dq-backup-symlink-rejected')
            target_dir.mkdir(parents=True, exist_ok=True)
        for fname in filenames:
            fpath = cur_dir / fname
            _require(not fpath.is_symlink(), 'dq-backup-symlink-rejected')
            if not fpath.is_file():
                continue
            if fname.endswith('-wal') or fname.endswith('-shm') or fname.endswith('-journal'):
                continue
            rel = fpath.relative_to(src_root)
            target = dst_root / rel
            _require(not target.is_symlink(), 'dq-backup-symlink-rejected')
            target.parent.mkdir(parents=True, exist_ok=True)
            if fname.endswith('.sqlite'):
                src_conn = sqlite3.connect(str(fpath))
                try:
                    dst_conn = sqlite3.connect(str(target))
                    try:
                        src_conn.backup(dst_conn)
                        qc = dst_conn.execute('PRAGMA quick_check').fetchall()
                        _require(qc == [('ok',)], f'dq-backup-integrity-failed:{fname}')
                    finally:
                        dst_conn.close()
                finally:
                    src_conn.close()
                sqlite_count += 1
            else:
                shutil.copyfile(str(fpath), str(target))
    return sqlite_count


def run_deployment_qualification_verifier(repo_root: Path) -> dict:
    """Execute 8 live, hermetic deployment qualification probes and emit a candidate report."""
    resolved_root = Path(repo_root).resolve(strict=True)
    baseline = build_kernel_baseline_revision(resolved_root)
    verify_kernel_baseline_revision(baseline)
    kernel_digest = baseline['kernel_baseline_digest']
    k8s_report = validate_k8s_a3_deployment_contracts(resolved_root)
    k8s_digest = k8s_report['k8s_a3_contracts_digest']

    signoff_dir = resolved_root / 'plans' / 'contract_foundation' / 'r36_8gate_signoff'
    archived_kr_path = signoff_dir / 'trusted_keyring.json'
    archived_bundle_path = signoff_dir / 'signed_gate_bundle.json'
    archived_kr = load_gate_evidence_file(archived_kr_path)
    kr_sod = validate_keyring_separation_of_duties(archived_kr)
    archived_kr_digest = kr_sod['keyring_digest']

    archived_bundle = load_gate_evidence_file(archived_bundle_path)
    _require(type(archived_bundle) is dict, 'dq-archived-bundle-must-be-object')
    archived_bundle_digest = archived_bundle.get('signed_gate_bundle_digest')
    _require(
        type(archived_bundle_digest) is str and _SHA256_RE.fullmatch(archived_bundle_digest) is not None,
        'dq-archived-bundle-digest-invalid',
    )

    modules_root = resolved_root / 'modules'
    stub_llm = DeterministicStubLlmAdapter(provider_id='veronica-stub-llm')
    checks: List[Dict[str, Any]] = []

    with _hermetic_probe_env(), TemporaryDirectory(prefix='veronica-dq-') as tmp:
        tmp_root = Path(tmp)

        # DQ-01: Production-hardened Kubernetes Option A3 manifests & zero-downtime contracts
        def _dq01() -> str:
            _require(k8s_report.get('verified') is True, 'k8s-contracts-not-verified')
            _require(k8s_report.get('file_count') == 6, f"unexpected k8s file_count {k8s_report.get('file_count')}")
            _require(k8s_report.get('replicas_configured') == 2, 'k8s-replicas-must-be-2')
            _require(k8s_report.get('readiness_probe_path') == '/ready', 'k8s-ready-probe-drift')
            _require(k8s_report.get('liveness_probe_path') == '/health', 'k8s-health-probe-drift')
            _require(k8s_report.get('zero_inline_secrets_verified') is True, 'k8s-inline-secret-found')
            _require(k8s_digest == baseline['k8s_a3_contracts_digest'], 'k8s-digest-baseline-mismatch')
            return 'k8s-6-files-verified,2-replicas,pdb-netpol-nonroot-rofs,zero-inline-secrets'

        checks.append(_run_check('DQ-01', 'k8s_production_hardening_contracts', _dq01))

        # DQ-02: Reverse-proxy/TLS ingress security headers, spoofed proxy header auth guard & 413 body cap
        def _dq02() -> str:
            secret = 'veronica-dq02-ingress-hmac-secret-0123456789'
            rt = MultiTenantPlatformRuntime(tmp_root / 'dq02', modules_root=modules_root, llm_provider=stub_llm)
            try:
                verifier = HmacSignatureAdapter(InterserviceAuthVerifier(secret))
                app = MultiTenantAsgiAdapter(rt, signature_verifier=verifier, max_body_bytes=256)

                ui_resp = app.handle_request(HttpAdapterRequest(method='GET', path='/ui', headers=(), body=b''))
                _require(ui_resp.status_code == 200, f'ui status {ui_resp.status_code}')
                ui_hdrs = _headers_lower_map(ui_resp.headers)
                _require(ui_hdrs.get('content-security-policy') == WORKBENCH_CSP, 'ui-csp-mismatch')
                _require(ui_hdrs.get('x-content-type-options') == 'nosniff', 'ui-nosniff-missing')
                _require('no-store' in ui_hdrs.get('cache-control', ''), 'ui-cache-control-missing')

                health_resp = app.handle_request(HttpAdapterRequest(method='GET', path='/health', headers=(), body=b''))
                _require(health_resp.status_code == 200, f'health status {health_resp.status_code}')
                health_raw = health_resp.body.decode('utf-8')
                health_doc = json.loads(health_raw)
                _require(health_doc.get('status') == 'ok', f'health doc {health_doc}')

                ready_resp = app.handle_request(HttpAdapterRequest(method='GET', path='/ready', headers=(), body=b''))
                _require(ready_resp.status_code == 200, f'ready status {ready_resp.status_code}')
                ready_raw = ready_resp.body.decode('utf-8')
                ready_doc = json.loads(ready_raw)
                _require(ready_doc.get('status') == 'ready', f'ready doc {ready_doc}')

                for forbidden in (secret, str(tmp_root), 't-ing', 'p-ing'):
                    _require(forbidden not in health_raw, f'health-pii-leaked:{forbidden}')
                    _require(forbidden not in ready_raw, f'ready-pii-leaked:{forbidden}')

                # Spoofed proxy headers without valid HMAC MUST fail closed 401
                spoof_resp = app.handle_request(HttpAdapterRequest(
                    method='GET',
                    path='/v1/tenants/t-ing/workorders',
                    headers=(
                        ('X-Forwarded-For', '127.0.0.1'),
                        ('X-Forwarded-Proto', 'https'),
                        ('X-Veronica-Tenant-Id', 't-ing'),
                        ('X-Veronica-Principal-Id', 'p-ing'),
                    ),
                    body=b'',
                ))
                _require(spoof_resp.status_code == 401, f'spoofed proxy expected 401 got {spoof_resp.status_code}')

                # Oversized body (> 256 bytes) MUST fail closed 413 even when validly signed
                oversized = b'{"x":"' + (b'A' * 300) + b'"}'
                sig_hdrs = sign_interservice_headers(
                    secret,
                    'POST',
                    '/v1/tenants/t-ing/workorders/wo-big/run',
                    oversized,
                    extra_headers={'X-Veronica-Tenant-Id': 't-ing', 'X-Veronica-Principal-Id': 'p-ing'},
                )
                big_resp = app.handle_request(HttpAdapterRequest(
                    method='POST',
                    path='/v1/tenants/t-ing/workorders/wo-big/run',
                    headers=tuple(sig_hdrs.items()),
                    body=oversized,
                ))
                _require(big_resp.status_code == 413, f'oversized expected 413 got {big_resp.status_code}')
                return 'ui-csp-nosniff-nostore,health-ready-200-zero-pii,proxy-spoof-401,oversized-body-413'
            finally:
                rt.close()

        checks.append(_run_check('DQ-02', 'ingress_security_headers_and_body_boundary', _dq02))

        # DQ-03: Zero-downtime 3-phase secret rotation (secret_a -> secret_a+secret_b + replay 401 -> secret_b only)
        def _dq03() -> str:
            sec_a = 'veronica-dq03-secret-a-0123456789abcdef'
            sec_b = 'veronica-dq03-secret-b-fedcba9876543210'
            rt = MultiTenantPlatformRuntime(tmp_root / 'dq03', modules_root=modules_root, llm_provider=stub_llm)
            try:
                path = '/v1/tenants/t-rot/workorders'
                extra = {'X-Veronica-Tenant-Id': 't-rot', 'X-Veronica-Principal-Id': 'p-rot'}

                # Phase 1: secret_a only
                app1 = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(sec_a)))
                h_a1 = sign_interservice_headers(sec_a, 'GET', path, b'', extra_headers=extra)
                r1 = app1.handle_request(HttpAdapterRequest(method='GET', path=path, headers=tuple(h_a1.items()), body=b''))
                _require(r1.status_code == 200, f'phase1 expected 200 got {r1.status_code}')

                # Phase 2: dual-secret overlap (sec_b primary + sec_a previous) + nonce replay blocked 401
                app2 = MultiTenantAsgiAdapter(
                    rt,
                    signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(sec_b, previous_secret=sec_a)),
                )
                h_a2 = sign_interservice_headers(sec_a, 'GET', path, b'', extra_headers=extra)
                r2a = app2.handle_request(HttpAdapterRequest(method='GET', path=path, headers=tuple(h_a2.items()), body=b''))
                _require(r2a.status_code == 200, f'phase2-a expected 200 got {r2a.status_code}')
                r2a_rep = app2.handle_request(HttpAdapterRequest(method='GET', path=path, headers=tuple(h_a2.items()), body=b''))
                _require(r2a_rep.status_code == 401, f'phase2 replay expected 401 got {r2a_rep.status_code}')

                h_b2 = sign_interservice_headers(sec_b, 'GET', path, b'', extra_headers=extra)
                r2b = app2.handle_request(HttpAdapterRequest(method='GET', path=path, headers=tuple(h_b2.items()), body=b''))
                _require(r2b.status_code == 200, f'phase2-b expected 200 got {r2b.status_code}')

                # Phase 3: cutover to sec_b only; sec_a immediately revoked 401
                app3 = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(sec_b)))
                h_a3 = sign_interservice_headers(sec_a, 'GET', path, b'', extra_headers=extra)
                r3a = app3.handle_request(HttpAdapterRequest(method='GET', path=path, headers=tuple(h_a3.items()), body=b''))
                _require(r3a.status_code == 401, f'phase3 old-secret expected 401 got {r3a.status_code}')
                h_b3 = sign_interservice_headers(sec_b, 'GET', path, b'', extra_headers=extra)
                r3b = app3.handle_request(HttpAdapterRequest(method='GET', path=path, headers=tuple(h_b3.items()), body=b''))
                _require(r3b.status_code == 200, f'phase3 new-secret expected 200 got {r3b.status_code}')
                return '3-phase-secret-rotation=200-overlap-replay401-revoked401-cutover200'
            finally:
                rt.close()

        checks.append(_run_check('DQ-03', 'zero_downtime_secret_rotation_and_replay', _dq03))

        # DQ-04: SQLite online backup, full directory wipe, restore & logical-state 3-domain audit continuity
        def _dq04() -> str:
            live_dir = tmp_root / 'dq04_live'
            backup_dir = tmp_root / 'dq04_backup'
            restored_dir = tmp_root / 'dq04_restored'
            rt1 = MultiTenantPlatformRuntime(live_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                rt1.run_work_order('t-bk', 'p-bk', 't-bk', 'wo-bk-1')
                rt1.admit_module('t-bk', 'p-bk', 't-bk', 'echo_governed_module')
                rt1.invoke_module('t-bk', 'p-bk', 't-bk', 'echo_governed_module', {'message': 'backup-check'})
                rt1.issue_agent_grant(
                    't-bk', 'p-bk', 't-bk',
                    {'grant_id': 'g-bk', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 30, 'max_tokens_per_call': 30},
                )
                rt1.execute_agent_turn(
                    't-bk', 'p-bk', 't-bk',
                    {
                        'grant_id': 'g-bk',
                        'work_order_id': 'wo-bk-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'backup continuity probe'}],
                        'max_tokens': 20,
                    },
                )
                wo_before = rt1.get_audit_snapshot('t-bk', 'p-bk', 't-bk', 'wo-bk-1')
                mod_before = rt1.get_module_audit_snapshot('t-bk', 'p-bk', 't-bk')
                agent_before = rt1.get_agent_audit_snapshot('t-bk', 'p-bk', 't-bk')

                # Online atomic backup while runtime is open
                backed_up_dbs = _backup_sqlite_tree(live_dir, backup_dir)
                _require(backed_up_dbs >= 21, f'expected >=21 sqlite dbs backed up got {backed_up_dbs}')
            finally:
                rt1.close()

            # Simulate total loss of live directory, restore from backup into clean directory
            shutil.rmtree(live_dir)
            _require(not live_dir.exists(), 'live-dir-wipe-failed')
            shutil.copytree(backup_dir, restored_dir)

            rt2 = MultiTenantPlatformRuntime(restored_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                wo_after = rt2.get_audit_snapshot('t-bk', 'p-bk', 't-bk', 'wo-bk-1')
                mod_after = rt2.get_module_audit_snapshot('t-bk', 'p-bk', 't-bk')
                agent_after = rt2.get_agent_audit_snapshot('t-bk', 'p-bk', 't-bk')
                _require(
                    wo_after['observation_digest'] == wo_before['observation_digest'],
                    'wo-observation-digest-drift-after-restore',
                )
                _require(verify_audit_snapshot(wo_after)['verified'] is True, 'restored-wo-audit-invalid')
                _require(
                    mod_after['modules'] == mod_before['modules']
                    and mod_after['module_count'] == mod_before['module_count'],
                    'module-audit-logical-state-drift-after-restore',
                )
                agent_before_logical = {
                    k: v for k, v in agent_before.items()
                    if k not in ('agent_audit_snapshot_digest', 'store_sha256s')
                }
                agent_after_logical = {
                    k: v for k, v in agent_after.items()
                    if k not in ('agent_audit_snapshot_digest', 'store_sha256s')
                }
                _require(
                    agent_after_logical == agent_before_logical,
                    'agent-audit-logical-state-drift-after-restore',
                )
                _require(verify_module_audit_snapshot(mod_after)['verified'] is True, 'restored-mod-audit-invalid')
                _require(verify_agent_audit_snapshot(agent_after)['verified'] is True, 'restored-agent-audit-invalid')

                # Post-restore BP03 budget enforcement MUST still block overdraft
                blocked = False
                try:
                    rt2.execute_agent_turn(
                        't-bk', 'p-bk', 't-bk',
                        {
                            'grant_id': 'g-bk',
                            'work_order_id': 'wo-bk-2',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'overdraft after restore'}],
                            'max_tokens': 30,
                        },
                    )
                except PermissionError as exc:
                    blocked = 'agent-budget-exceeded' in str(exc)
                _require(blocked, 'post-restore-budget-gate-not-enforced')
                return 'online-sqlite-backup-wipe-restore=3-domain-audits-verified-and-state-identical,post-restore-budget-enforced'
            finally:
                rt2.close()

        checks.append(_run_check('DQ-04', 'sqlite_online_backup_wipe_restore_continuity', _dq04))

        # DQ-05: Prometheus /metrics SLO telemetry, zero-PII enforcement & honest maturity gauges
        def _dq05() -> str:
            secret = 'veronica-dq05-prom-secret-0123456789'
            tenant_pii = 'tenant-pii-sentinel-dq05'
            principal_pii = 'principal-pii-sentinel-dq05'
            rt = MultiTenantPlatformRuntime(tmp_root / 'dq05', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)))
                # 1x 401 (unsigned)
                r401 = app.handle_request(HttpAdapterRequest(method='GET', path=f'/v1/tenants/{tenant_pii}/workorders', headers=(), body=b''))
                _require(r401.status_code == 401, f'expected 401 got {r401.status_code}')
                # 1x 403 (cross-tenant signed)
                h403 = sign_interservice_headers(
                    secret, 'GET', '/v1/tenants/other-tenant/workorders', b'',
                    extra_headers={'X-Veronica-Tenant-Id': tenant_pii, 'X-Veronica-Principal-Id': principal_pii},
                )
                r403 = app.handle_request(HttpAdapterRequest(
                    method='GET', path='/v1/tenants/other-tenant/workorders', headers=tuple(h403.items()), body=b'',
                ))
                _require(r403.status_code == 403, f'expected 403 got {r403.status_code}')
                # 1x 200 (valid tenant)
                h200 = sign_interservice_headers(
                    secret, 'GET', f'/v1/tenants/{tenant_pii}/workorders', b'',
                    extra_headers={'X-Veronica-Tenant-Id': tenant_pii, 'X-Veronica-Principal-Id': principal_pii},
                )
                r200 = app.handle_request(HttpAdapterRequest(
                    method='GET', path=f'/v1/tenants/{tenant_pii}/workorders', headers=tuple(h200.items()), body=b'',
                ))
                _require(r200.status_code == 200, f'expected 200 got {r200.status_code}')

                # Authenticated Prometheus exposition
                h_prom = sign_interservice_headers(secret, 'GET', '/metrics?format=prometheus', b'')
                r_prom = app.handle_request(HttpAdapterRequest(
                    method='GET', path='/metrics?format=prometheus', headers=tuple(h_prom.items()), body=b'',
                ))
                _require(r_prom.status_code == 200, f'prom expected 200 got {r_prom.status_code}')
                prom_hdrs = _headers_lower_map(r_prom.headers)
                _require('text/plain' in prom_hdrs.get('content-type', ''), f'unexpected prom content-type {prom_hdrs}')
                prom_text = r_prom.body.decode('utf-8')
                for required_metric in (
                    'veronica_requests_total 3',
                    'veronica_auth_rejections_401_total 1',
                    'veronica_isolation_rejections_403_total 1',
                    'veronica_formal_gate_passed{gate="deployment_qualified"} 0',
                    'veronica_formal_gate_passed{gate="production_approved"} 0',
                ):
                    _require(required_metric in prom_text, f'missing metric {required_metric}')
                for forbidden in (tenant_pii, principal_pii, secret, str(tmp_root)):
                    _require(forbidden not in prom_text, f'pii-leaked-in-prometheus:{forbidden}')

                # Unauthenticated /metrics MUST be rejected 401
                r_unauth_m = app.handle_request(HttpAdapterRequest(method='GET', path='/metrics?format=prometheus', headers=(), body=b''))
                _require(r_unauth_m.status_code == 401, f'unauth metrics expected 401 got {r_unauth_m.status_code}')
                return 'prometheus-auth-200,unauth-401,honesty-gauges-0,zero-pii-leak'
            finally:
                rt.close()

        checks.append(_run_check('DQ-05', 'prometheus_slo_telemetry_and_zero_pii', _dq05))

        # DQ-06: Container packaging, Option A2/A3 tri-platform locks & multi-replica supply-chain contracts
        def _dq06() -> str:
            pkg = validate_container_packaging_contracts(resolved_root)
            mt_pkg = validate_multitenant_container_contracts(resolved_root)
            a3_pkg = validate_a3_container_contracts(resolved_root)
            mr_pkg = verify_a3_multi_replica_stack(resolved_root, contracts_only=True)
            _require(pkg.get('contracts_verified') is True, 'container-packaging-unverified')
            _require(mt_pkg.get('contracts_verified') is True, 'multitenant-packaging-unverified')
            _require(a3_pkg.get('contracts_verified') is True, 'a3-container-contracts-unverified')
            _require(mr_pkg.get('contracts_verified') is True, 'a3-multi-replica-contracts-unverified')

            lock_base = collect_dependency_lock_baseline(resolved_root, require_artifacts=True)
            _require(verify_lock_baseline_report(lock_base)['verified'] is True, 'lock-baseline-unverified')
            a2_lock = verify_runtime_candidate_lock(resolved_root / 'tools' / 'runtime' / 'requirements.a2.lock.json')
            a3_lock = verify_runtime_candidate_lock(resolved_root / 'tools' / 'runtime' / 'requirements.a3.lock.json')
            _require(a2_lock['runtime_lock_summary_digest'] == baseline['runtime_lock_digests']['A2'], 'a2-lock-drift')
            _require(a3_lock['runtime_lock_summary_digest'] == baseline['runtime_lock_digests']['A3'], 'a3-lock-drift')
            return 'a2-a3-readonly-containers,multi-replica-contracts,triplatform-sha256-locks-verified'

        checks.append(_run_check('DQ-06', 'container_and_lock_supply_chain_contracts', _dq06))

        # DQ-07: Live subprocess SIGKILL crash recovery & missing/symlink storage /ready 503 fail-closed
        def _dq07() -> str:
            data_dir = tmp_root / 'dq07_srv'
            data_dir.mkdir(parents=True, exist_ok=True)
            secret = 'veronica-dq07-sigkill-secret-0123456789'
            srv_env = {k: v for k, v in os.environ.items() if not k.startswith('VERONICA_')}
            srv_env['PYTHONPATH'] = f"{resolved_root / 'src'}:{resolved_root / 'spec' / 'contract' / 'source_inputs'}"
            srv_env['PYTHONDONTWRITEBYTECODE'] = '1'
            srv_env['VERONICA_INTERSERVICE_SECRET'] = secret

            port1 = _pick_free_loopback_port()
            proc1: Optional[subprocess.Popen] = None
            proc2: Optional[subprocess.Popen] = None
            try:
                proc1 = subprocess.Popen(
                    [
                        sys.executable, '-B', '-m', 'veronica.cli', 'serve-multitenant',
                        '--data-dir', str(data_dir),
                        '--host', '127.0.0.1',
                        '--port', str(port1),
                        '--require-hmac',
                    ],
                    env=srv_env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                _wait_for_ready(port1, proc1, timeout_s=45.0)
                extra = {'X-Veronica-Tenant-Id': 't-dr', 'X-Veronica-Principal-Id': 'p-dr'}
                wo_path = '/v1/tenants/t-dr/workorders/wo-dr-1/run'
                h_wo = sign_interservice_headers(secret, 'POST', wo_path, b'{}', extra_headers=extra)
                st_wo, _ = _http_json_request('POST', f'http://127.0.0.1:{port1}{wo_path}', headers=h_wo, body=b'{}')
                _require(st_wo == 200, f'dq07 wo expected 200 got {st_wo}')

                aud_path = '/v1/tenants/t-dr/workorders/wo-dr-1/audit'
                h_a1 = sign_interservice_headers(secret, 'GET', aud_path, b'', extra_headers=extra)
                st_a1, body_a1 = _http_json_request('GET', f'http://127.0.0.1:{port1}{aud_path}', headers=h_a1)
                _require(st_a1 == 200 and isinstance(body_a1, dict), f'dq07 pre-kill audit failed {st_a1}')
                pre_digest = body_a1['audit_snapshot_digest']

                proc1.send_signal(signal.SIGKILL)
                kill_rc = proc1.wait(timeout=5.0)
                _require(kill_rc == -signal.SIGKILL, f'expected -9 got {kill_rc}')
                _terminate_process_cleanly(proc1)
                proc1 = None

                port2 = _pick_free_loopback_port()
                proc2 = subprocess.Popen(
                    [
                        sys.executable, '-B', '-m', 'veronica.cli', 'serve-multitenant',
                        '--data-dir', str(data_dir),
                        '--host', '127.0.0.1',
                        '--port', str(port2),
                        '--require-hmac',
                    ],
                    env=srv_env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                _wait_for_ready(port2, proc2, timeout_s=45.0)
                h_a2 = sign_interservice_headers(secret, 'GET', aud_path, b'', extra_headers=extra)
                st_a2, body_a2 = _http_json_request('GET', f'http://127.0.0.1:{port2}{aud_path}', headers=h_a2)
                _require(st_a2 == 200 and isinstance(body_a2, dict), f'dq07 post-kill audit failed {st_a2}')
                _require(body_a2['audit_snapshot_digest'] == pre_digest, 'dq07-sigkill-audit-digest-drift')
            finally:
                _terminate_process_cleanly(proc1)
                _terminate_process_cleanly(proc2)

            # Storage fault readiness probe: removed data dir and symlinked tenants dir MUST return fail-closed 503 with zero path leak
            ephemeral_dir = tmp_root / 'dq07_removed'
            rt_missing = MultiTenantPlatformRuntime(ephemeral_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                shutil.rmtree(ephemeral_dir)
                app_m = MultiTenantAsgiAdapter(rt_missing)
                resp_m = app_m.handle_request(HttpAdapterRequest(method='GET', path='/ready', headers=(), body=b''))
                _require(resp_m.status_code == 503, f'missing dir expected 503 got {resp_m.status_code}')
                raw_m = resp_m.body.decode('utf-8')
                _require(str(tmp_root) not in raw_m and str(ephemeral_dir) not in raw_m, 'ready-503-path-leaked')
            finally:
                rt_missing.close()

            sym_parent = tmp_root / 'dq07_sym_host'
            real_target = tmp_root / 'dq07_sym_target'
            real_target.mkdir(parents=True, exist_ok=True)
            rt_sym = MultiTenantPlatformRuntime(sym_parent, modules_root=modules_root, llm_provider=stub_llm)
            try:
                tenants_dir = sym_parent / 'tenants'
                shutil.rmtree(tenants_dir)
                tenants_dir.symlink_to(real_target)
                app_s = MultiTenantAsgiAdapter(rt_sym)
                resp_s = app_s.handle_request(HttpAdapterRequest(method='GET', path='/ready', headers=(), body=b''))
                _require(resp_s.status_code == 503, f'symlink tenants dir expected 503 got {resp_s.status_code}')
                raw_s = resp_s.body.decode('utf-8')
                _require(str(tmp_root) not in raw_s and str(real_target) not in raw_s, 'ready-503-symlink-path-leaked')
            finally:
                rt_sym.close()
            return 'sigkill-recovery=audit-digest-identical,ready-503-missing-and-symlink-zero-leak'

        checks.append(_run_check('DQ-07', 'sigkill_recovery_and_storage_fault_readiness', _dq07))

        # DQ-08: Upstream r36 KernelBaselineRevision + archived 9-authority SoD keyring & signed bundle anchor
        def _dq08() -> str:
            _require(kr_sod['separation_of_duties_verified'] is True, 'archived-keyring-sod-failed')
            _require(kr_sod['active_key_count'] == 9 and kr_sod['active_authority_count'] == 9, 'archived-keyring-count-drift')
            _require(
                tuple(kr_sod['covered_gates']) == tuple(sorted(ALL_KERNEL_FREEZE_CHAIN_GATES)),
                'archived-keyring-gates-coverage-incomplete',
            )
            b_body = {k: v for k, v in archived_bundle.items() if k != 'signed_gate_bundle_digest'}
            _require(set(b_body.keys()) == _SIGNED_BUNDLE_BODY_KEYS, 'archived-bundle-keys-invalid')
            _require(
                type(b_body['format']) is str and b_body['format'] == SIGNED_GATE_BUNDLE_FORMAT,
                'archived-bundle-format-drift',
            )
            _parse_utc_iso8601(b_body['as_of_utc'], 'as-of-utc')
            kb_ver = verify_kernel_baseline_revision(b_body['kernel_baseline'])
            _require(kb_ver['kernel_baseline_digest'] == kernel_digest, 'archived-bundle-baseline-drift')
            kr_ver = verify_gate_keyring(b_body['authority_keyring'])
            _require(kr_ver['keyring_digest'] == archived_kr_digest, 'archived-bundle-keyring-drift')

            entries = b_body['signed_gate_results']
            _require(type(entries) is list and len(entries) == len(ALL_KERNEL_FREEZE_CHAIN_GATES), 'archived-bundle-entries-invalid')
            _require(
                type(b_body['signed_result_count']) is int and b_body['signed_result_count'] == len(entries),
                'archived-bundle-result-count-drift',
            )
            seen_digests = set()
            unwrapped: List[dict] = []
            for entry in entries:
                ev = verify_signed_gate_result(
                    entry,
                    archived_kr,
                    expected_kernel_baseline_digest=kernel_digest,
                    verify_crypto=False,
                )
                gr_dig = ev['gate_result_digest']
                _require(gr_dig not in seen_digests, f'archived-bundle-duplicate-result:{gr_dig}')
                seen_digests.add(gr_dig)
                unwrapped.append(entry['gate_result'])

            chain_eval = b_body['chain_evaluation']
            chain_ver = verify_kernel_freeze_chain_report(chain_eval)
            _require(chain_ver['kernel_baseline_digest'] == kernel_digest, 'archived-chain-baseline-drift')
            recomputed_chain = evaluate_kernel_freeze_chain(
                b_body['kernel_baseline'],
                unwrapped,
                as_of_utc=b_body['as_of_utc'],
            )
            _require(
                chain_ver['chain_evaluation_digest'] == recomputed_chain['chain_evaluation_digest'],
                'archived-chain-recompute-mismatch',
            )
            _require(chain_ver['eligible_for_freeze_decision'] is True, 'archived-chain-not-eligible')
            _require(b_body['all_signatures_verified'] is True, 'archived-all-signatures-flag-invalid')
            _require(b_body['public_activation_created'] is False, 'archived-public-activation-drift')
            _require(b_body['production_approved'] is False, 'archived-production-approved-drift')

            b_mat = b_body['maturity']
            expected_mat = _honest_maturity()
            _require(
                type(b_mat) is dict and set(b_mat.keys()) == set(expected_mat.keys()),
                'archived-bundle-maturity-keys-invalid',
            )
            for mk, mv in expected_mat.items():
                _require(type(b_mat[mk]) is type(mv) and b_mat[mk] == mv, f'archived-bundle-maturity-mismatch:{mk}')

            _require(_canonical_digest(b_body) == archived_bundle_digest, 'archived-bundle-digest-tampered')
            return 'kernel-baseline-bound,archived-9key-9authority-sod-verified,signed-bundle-anchored'

        checks.append(_run_check('DQ-08', 'upstream_kernel_freeze_and_keyring_sod_anchor', _dq08))

    passed_count = sum(1 for c in checks if c['passed'] is True)
    failed_count = len(checks) - passed_count
    body = {
        'format': DEPLOYMENT_QUALIFICATION_FORMAT,
        'subject_branch': DEPLOYMENT_QUALIFICATION_SUBJECT_BRANCH,
        'kernel_baseline_digest': kernel_digest,
        'k8s_a3_contracts_digest': k8s_digest,
        'archived_keyring_digest': archived_kr_digest,
        'archived_signed_bundle_digest': archived_bundle_digest,
        'checks': checks,
        'check_count': len(checks),
        'passed_count': passed_count,
        'failed_count': failed_count,
        'all_checks_passed': (failed_count == 0 and len(checks) == len(EXPECTED_DQ_CHECK_IDS)),
        'prototype_only': True,
        'formal_deployment_qualification_passed': False,
        'public_activation_created': False,
        'production_approved': False,
        'maturity': _honest_maturity(),
    }
    return {**body, 'deployment_qualification_digest': _canonical_digest(body)}


def verify_deployment_qualification_bundle(bundle: Any) -> dict:
    """Offline fail-closed verification of a `veronica-r36-deployment-qualification-v1` document."""
    _require(type(bundle) is dict, 'dq-bundle-must-be-object')
    _require('deployment_qualification_digest' in bundle, 'dq-bundle-missing-digest')
    claimed = bundle['deployment_qualification_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'dq-bundle-invalid-digest-format')

    body = {k: v for k, v in bundle.items() if k != 'deployment_qualification_digest'}
    _require(set(body.keys()) == _DQ_BODY_KEYS, 'dq-bundle-unexpected-or-missing-keys')
    _require(
        type(body['format']) is str and body['format'] == DEPLOYMENT_QUALIFICATION_FORMAT,
        'dq-bundle-format-mismatch',
    )
    _require(
        type(body['subject_branch']) is str and body['subject_branch'] == DEPLOYMENT_QUALIFICATION_SUBJECT_BRANCH,
        'dq-bundle-subject-branch-mismatch',
    )
    for dkey in (
        'kernel_baseline_digest',
        'k8s_a3_contracts_digest',
        'archived_keyring_digest',
        'archived_signed_bundle_digest',
    ):
        val = body[dkey]
        _require(type(val) is str and _SHA256_RE.fullmatch(val) is not None, f'dq-bundle-invalid-{dkey}')

    _require(body['prototype_only'] is True, 'dq-bundle-prototype-only-must-be-true')
    _require(
        body['formal_deployment_qualification_passed'] is False,
        'dq-bundle-formal-dq-passed-must-be-false',
    )
    _require(body['public_activation_created'] is False, 'dq-bundle-public-activation-must-be-false')
    _require(body['production_approved'] is False, 'dq-bundle-production-approved-must-be-false')

    mat = body['maturity']
    expected_mat = _honest_maturity()
    _require(type(mat) is dict and set(mat.keys()) == set(expected_mat.keys()), 'dq-bundle-maturity-keys-invalid')
    for mk, mv in expected_mat.items():
        _require(type(mat[mk]) is type(mv) and mat[mk] == mv, f'dq-bundle-maturity-mismatch:{mk}')

    checks = body['checks']
    _require(type(checks) is list and len(checks) == len(EXPECTED_DQ_CHECK_IDS), 'dq-bundle-checks-count-invalid')
    calc_passed = 0
    for idx, item in enumerate(checks):
        _require(type(item) is dict and set(item.keys()) == _CHECK_ENTRY_KEYS, 'dq-bundle-check-entry-keys-invalid')
        expected_cid = EXPECTED_DQ_CHECK_IDS[idx]
        _require(
            type(item['check_id']) is str and item['check_id'] == expected_cid,
            f'dq-bundle-check-id-order-mismatch:{expected_cid}',
        )
        _require(type(item['domain']) is str and bool(item['domain'].strip()), 'dq-bundle-check-domain-invalid')
        _require(type(item['passed']) is bool, 'dq-bundle-check-passed-must-be-bool')
        _require(type(item['detail']) is str and bool(item['detail'].strip()), 'dq-bundle-check-detail-invalid')
        if item['passed']:
            calc_passed += 1

    calc_failed = len(checks) - calc_passed
    _require(type(body['check_count']) is int and body['check_count'] == len(checks), 'dq-bundle-check-count-mismatch')
    _require(type(body['passed_count']) is int and body['passed_count'] == calc_passed, 'dq-bundle-passed-count-mismatch')
    _require(type(body['failed_count']) is int and body['failed_count'] == calc_failed, 'dq-bundle-failed-count-mismatch')
    _require(
        type(body['all_checks_passed']) is bool and body['all_checks_passed'] == (calc_failed == 0),
        'dq-bundle-all-passed-mismatch',
    )

    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'dq-bundle-digest-tampered')
    return {
        'verified': True,
        'format': DEPLOYMENT_QUALIFICATION_FORMAT,
        'subject_branch': DEPLOYMENT_QUALIFICATION_SUBJECT_BRANCH,
        'kernel_baseline_digest': body['kernel_baseline_digest'],
        'k8s_a3_contracts_digest': body['k8s_a3_contracts_digest'],
        'archived_keyring_digest': body['archived_keyring_digest'],
        'archived_signed_bundle_digest': body['archived_signed_bundle_digest'],
        'check_count': len(checks),
        'passed_count': calc_passed,
        'failed_count': calc_failed,
        'all_checks_passed': body['all_checks_passed'],
        'deployment_qualification_digest': claimed,
        'prototype_only': True,
        'formal_deployment_qualification_passed': False,
        'public_activation_created': False,
        'production_approved': False,
    }
