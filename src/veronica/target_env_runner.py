"""Target-environment integrated acceptance evidence collector (CT619/CT633/CT652).

Orchestrates all five AP00 local/target-environment verification layers in a single
fail-closed command:
  1. Single-process 49-requirement r36 mapping + all 8 fixed functional targets (17 SQLite stores);
  2. 5-process per-owner physical SQLite isolation + signed HMAC-SHA256 + all-5-role SIGKILL recovery;
  3. Multi-tenant / multi-work-order concurrent isolation + 401/403/400 guards + cold restart (68 SQLite stores);
  4. Self-contained .git-free deployment bundle staging, full-tree anti-tamper verification,
     and live HTTP + SIGTERM exit-0 cold-restart smoke test;
  5. Governed pluggable multi-module B08 FormalAdmissionStore lifecycle, transitive dependency
     closure, cold restart, and cascading revocation verification.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: produces deterministic local/target-environment acceptance evidence for the
AP00 prototype; does NOT constitute formal ContractArtifactGate, ApplicationDependencyLockGate,
PlatformIntegrationGate, DeploymentQualificationGate, or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from typing import Optional

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.deployment_bundle import stage_deployment_bundle, verify_deployment_bundle
from veronica.evidence_harness import collect_local_evidence_bundle
from veronica.module_host import verify_module_lifecycle_prototype
from veronica.multi_process_topology import verify_multiprocess_topology
from veronica.tenant_runtime import verify_multitenant_isolation


TARGET_ENV_BUNDLE_FORMAT = 'veronica-ap00-target-env-acceptance-v1'
BLUEPRINT_REVISION = 'veronica-blueprint-kernel-v1-revision-0036'


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _detect_python_version(python_executable: str) -> str:
    if Path(python_executable).resolve() == Path(sys.executable).resolve():
        return platform.python_version()
    proc = subprocess.run(
        [python_executable, '-B', '-c', 'import platform; print(platform.python_version())'],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    return proc.stdout.strip()


def collect_target_env_acceptance_bundle(
    repo_root: Path,
    work_dir: Path,
    *,
    python_executable: Optional[str] = None,
    run_contract_tests: bool = False,
) -> dict:
    """Run all AP00 verification suites in isolated subdirectories and emit an honest acceptance bundle."""
    root = Path(repo_root).resolve()
    raw_work = Path(work_dir)
    if raw_work.is_symlink() and not raw_work.exists():
        raise ValueError('target-env-work-dir-broken-symlink')
    work = raw_work.resolve()
    if work == root or root in work.parents:
        raise ValueError('target-env-work-dir-nested-in-repo')
    if work.exists():
        if not work.is_dir() or any(work.iterdir()):
            raise ValueError('target-env-work-dir-not-empty')
    else:
        work.mkdir(parents=True, exist_ok=True)

    py = python_executable or sys.executable

    single_dir = work / 'single_process'
    mp_dir = work / 'multiprocess'
    mt_dir = work / 'multitenant'
    deploy_dir = work / 'deploy_bundle'
    modules_dir = work / 'governed_modules'

    single_process_evidence = collect_local_evidence_bundle(
        root,
        single_dir,
        run_contract_tests=run_contract_tests,
        python_executable=py,
    )
    multiprocess_topology = verify_multiprocess_topology(
        mp_dir,
        python_executable=py,
    )
    multitenant_isolation = verify_multitenant_isolation(
        mt_dir,
        python_executable=py,
    )
    deploy_manifest = stage_deployment_bundle(root, deploy_dir)
    deploy_verification = verify_deployment_bundle(
        deploy_dir,
        python_executable=py,
        run_http_smoke=True,
    )
    governed_module_lifecycle = verify_module_lifecycle_prototype(root, modules_dir)

    deploy_http_smoke = deploy_verification.get('http_smoke') or {}
    all_checks_passed = (
        single_process_evidence.get('contract_tests', {}).get('modules_failed') == 0
        and single_process_evidence.get('r36_49_requirements', {}).get('requirement_count') == 49
        and multiprocess_topology.get('verified') is True
        and multiprocess_topology.get('targets_verified') == [1, 2, 3, 4, 5, 6, 7, 8]
        and multiprocess_topology.get('total_sqlite_stores') == 17
        and multitenant_isolation.get('verified') is True
        and multitenant_isolation.get('total_sqlite_stores') == 68
        and deploy_verification.get('verified') is True
        and deploy_verification.get('manifest_digest') == deploy_manifest.get('manifest_digest')
        and deploy_http_smoke.get('http_smoke_passed') is True
        and deploy_http_smoke.get('sqlite_store_count') == 17
        and governed_module_lifecycle.get('verified') is True
        and governed_module_lifecycle.get('cascading_revocation_blocked') is True
        and governed_module_lifecycle.get('cold_restart_invocation_verified') is True
        and governed_module_lifecycle.get('bp02_store_exists') is True
    )

    maturity = {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }

    deploy_verification_deterministic = {
        k: v for k, v in deploy_verification.items() if k != 'bundle_dir'
    }
    deterministic_body = {
        'format': TARGET_ENV_BUNDLE_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'all_checks_passed': all_checks_passed,
        'maturity': maturity,
        'single_process_evidence': single_process_evidence,
        'multiprocess_topology': multiprocess_topology,
        'multitenant_isolation': multitenant_isolation,
        'deployment_bundle': {
            'manifest': deploy_manifest,
            'verification': deploy_verification_deterministic,
        },
        'governed_module_lifecycle': governed_module_lifecycle,
    }
    deterministic_evidence_digest = _canonical_digest(deterministic_body)

    host_environment = {
        'platform_system': platform.system(),
        'platform_machine': platform.machine(),
        'python_version': _detect_python_version(py),
    }

    full_body = {
        **deterministic_body,
        'host_environment': host_environment,
        'deterministic_evidence_digest': deterministic_evidence_digest,
    }
    return {
        **full_body,
        'target_evidence_bundle_digest': _canonical_digest(full_body),
    }
