"""CLI entry point for the Veronica AP00 Option A first runnable business-loop prototype."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from typing import Optional

from veronica.adapters import (
    DEFAULT_MAX_BODY_BYTES,
    serve_multitenant_asgi,
    verify_ed25519_key_rotation,
)
from veronica.c7_blocker_verifier import (
    collect_c7_blocker_closure_dossier,
    verify_c7_blocker_closure_dossier,
)
from veronica.container_verifier import (
    validate_k8s_a3_deployment_contracts,
    validate_k8s_preview_contracts,
    verify_a3_container_stack,
    verify_a3_multi_replica_stack,
    verify_container_stack,
    verify_multitenant_container,
)
from veronica.dependency_lock_verifier import (
    collect_dependency_lock_baseline,
    verify_lock_baseline_report,
    verify_runtime_candidate_lock,
)
from veronica.deployment_bundle import stage_deployment_bundle, verify_deployment_bundle
from veronica.evidence_harness import collect_local_evidence_bundle
from veronica.first_loop_runtime import FirstLoopPlatformRuntime
from veronica.gate_preflight_cli import run_gate_preflight_report
from veronica.gate_submission_bundle import build_gate_submission_bundle, verify_gate_submission_bundle
from veronica.governed_agent_runner import verify_agent_audit_snapshot
from veronica.handoff_packet import build_handoff_packet, run_full_handoff_pipeline, verify_handoff_packet
from veronica.http_server import serve_http
from veronica.kernel_freeze_chain import (
    build_kernel_baseline_revision,
    evaluate_kernel_freeze_chain,
    verify_kernel_freeze_chain_report,
)
from veronica.module_host import verify_module_lifecycle_prototype
from veronica.multi_process_topology import (
    serve_role,
    verify_live_secret_rotation_multiprocess,
    verify_multiprocess_concurrent_burst,
    verify_multiprocess_topology,
)
from veronica.openapi_schema import build_openapi_schema
from veronica.reproducible_check import verify_reproducible_without_git
from veronica.target_env_runner import collect_target_env_acceptance_bundle
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    serve_multitenant_http,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
    verify_multitenant_fault_isolation,
    verify_multitenant_isolation,
    verify_multitenant_secret_rotation,
)


def _atomic_write_text_file(target: Path, text: str) -> bytes:
    """Atomically write UTF-8 text to a non-symlink regular file path (stdlib only)."""
    if target.is_symlink():
        raise ValueError('openapi-export-output-symlink-rejected')
    if target.parent.is_symlink():
        raise ValueError('openapi-export-output-parent-symlink-rejected')
    try:
        st = os.lstat(str(target))
    except FileNotFoundError:
        st = None
    if st is not None:
        if stat.S_ISLNK(st.st_mode):
            raise ValueError('openapi-export-output-symlink-rejected')
        if not stat.S_ISREG(st.st_mode):
            raise ValueError('openapi-export-output-must-be-regular')
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = text.encode('utf-8')
    fd, tmp_name = tempfile.mkstemp(prefix=f'.{target.name}.', suffix='.tmp', dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        view = memoryview(payload)
        written = 0
        while written < len(payload):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise OSError('short write while exporting openapi schema')
            written += n
        os.fsync(fd)
        os.close(fd)
        fd = -1
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, target)
    except BaseException:
        if fd >= 0:
            os.close(fd)
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return payload


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='veronica', description='Veronica first runnable business-loop prototype')
    sub = parser.add_subparsers(dest='command', required=True)

    p_demo = sub.add_parser('demo-first-loop', help='Execute full first-loop demo over independent SQLite stores')
    p_demo.add_argument('--data-dir', type=Path, required=True, help='Directory for per-owner SQLite stores')

    p_serve = sub.add_parser('serve', help='Run local HTTP JSON server over per-owner SQLite stores')
    p_serve.add_argument('--data-dir', type=Path, required=True, help='Directory for per-owner SQLite stores')
    p_serve.add_argument('--host', default='127.0.0.1')
    p_serve.add_argument('--port', type=int, default=8080)

    p_ev = sub.add_parser(
        'verify-evidence',
        help='Verify 49 r36 requirement mappings and execute all 8 first-loop targets into a deterministic evidence bundle',
    )
    p_ev.add_argument('--data-dir', type=Path, required=True, help='Directory for per-owner SQLite stores')
    p_ev.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing plans/ and spec/contract/source_inputs/',
    )
    p_ev.add_argument(
        '--run-contract-tests',
        action='store_true',
        help='Also execute mapped r36 contract test modules via subprocess unittest (full 48 modules require tools/contract/.venv/bin/python)',
    )
    p_ev.add_argument(
        '--python',
        dest='python_executable',
        default=None,
        help='Optional Python interpreter for --run-contract-tests (e.g. tools/contract/.venv/bin/python)',
    )
    p_ev.add_argument(
        '--output',
        type=Path,
        default=None,
        help='Optional file path to write the JSON evidence bundle',
    )

    p_rep = sub.add_parser(
        'verify-reproducible',
        help='Stage a .git-free isolated copy and verify byte-for-byte reproducible tree & evidence digests',
    )
    p_rep.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root',
    )
    p_rep.add_argument(
        '--python',
        dest='python_executable',
        default=None,
        help='Optional Python interpreter for isolated subprocess execution',
    )
    p_rep.add_argument(
        '--output',
        type=Path,
        default=None,
        help='Optional file path to write the JSON reproducibility report',
    )

    p_dep = sub.add_parser(
        'verify-deploy-bundle',
        help='Stage a .git-free deployment bundle with manifest and verify integrity + HTTP/SIGTERM smoke',
    )
    p_dep.add_argument('--bundle-dir', type=Path, required=True, help='Empty target directory to stage the bundle')
    p_dep.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root',
    )
    p_dep.add_argument(
        '--python',
        dest='python_executable',
        default=None,
        help='Optional Python interpreter for isolated HTTP smoke verification',
    )
    p_dep.add_argument(
        '--skip-http-smoke',
        action='store_true',
        help='Verify staged bundle manifest and tree digest without launching HTTP subprocesses',
    )
    p_dep.add_argument(
        '--output',
        type=Path,
        default=None,
        help='Optional file path to write the JSON verification report',
    )

    p_role = sub.add_parser(
        'serve-role',
        help='Run a single process-isolated owner service (bp01, bp02, bp03, bp04, or stateless gateway)',
    )
    p_role.add_argument('--role', choices=('bp01', 'bp02', 'bp03', 'bp04', 'gateway'), required=True)
    p_role.add_argument('--data-dir', type=Path, default=None, help='Root data directory (unused for gateway)')
    p_role.add_argument('--host', default='127.0.0.1')
    p_role.add_argument('--port', type=int, default=8080)
    p_role.add_argument('--peers-json', default=None, help='JSON map of peer base URLs for gateway role')

    p_mp = sub.add_parser(
        'verify-multiprocess',
        help='Launch all 5 owner processes, verify HMAC auth, isolation, and bp01 SIGKILL recovery',
    )
    p_mp.add_argument('--data-dir', type=Path, required=True, help='Empty directory for per-role SQLite stores')
    p_mp.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_mp.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_rot = sub.add_parser(
        'verify-secret-rotation',
        help='Verify 4-phase zero-downtime HMAC secret rotation and old-secret revocation across 5 live processes',
    )
    p_rot.add_argument('--data-dir', type=Path, required=True, help='Empty directory for per-role SQLite stores')
    p_rot.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_rot.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_burst = sub.add_parser(
        'verify-burst',
        help='Launch 5 owner processes and run a synchronized N-thread signed HTTP concurrency burst',
    )
    p_burst.add_argument('--data-dir', type=Path, required=True, help='Empty directory for per-role SQLite stores')
    p_burst.add_argument('--concurrency', type=int, default=16, help='Concurrent signed request count (2-64)')
    p_burst.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_burst.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_smt = sub.add_parser(
        'serve-multitenant',
        help='Run dynamic multi-tenant / multi-work-order HTTP server over isolated per-work-order SQLite store sets',
    )
    p_smt.add_argument('--data-dir', type=Path, required=True, help='Root directory for per-tenant isolated SQLite stores')
    p_smt.add_argument('--host', default='127.0.0.1')
    p_smt.add_argument('--port', type=int, default=8080)
    p_smt.add_argument(
        '--require-hmac',
        action='store_true',
        help='Require HMAC-SHA256 interservice signature headers on all /v1/tenants/* requests',
    )
    p_smt.add_argument(
        '--rbac-policy-file',
        type=Path,
        default=None,
        help='Optional JSON RBAC policy file (veronica-rbac-policy-v1) enforcing per-tenant role separation',
    )
    p_smt.add_argument(
        '--platform-admin-policy-file',
        type=Path,
        default=None,
        help='Optional JSON Platform Admin RBAC policy file (veronica-platform-admin-policy-v1) for /v1/platform/* routes',
    )
    p_smt.add_argument(
        '--require-registered-tenant',
        action='store_true',
        default=None,
        help='Fail closed with HTTP 404 when a tenant_id is not registered in the control plane tenant registry',
    )

    p_vmt = sub.add_parser(
        'verify-multitenant',
        help='Verify concurrent multi-tenant / multi-work-order isolation, 403/401/400 guards, and SIGTERM cold restart',
    )
    p_vmt.add_argument('--data-dir', type=Path, required=True, help='Empty directory for isolated multi-tenant stores')
    p_vmt.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_vmt.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_vmtr = sub.add_parser(
        'verify-multitenant-rotation',
        help='Verify 3-phase zero-downtime HMAC dual-secret rotation and principal-header binding on multi-tenant server',
    )
    p_vmtr.add_argument('--data-dir', type=Path, required=True, help='Empty directory for isolated multi-tenant stores')
    p_vmtr.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_vmtr.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_vedr = sub.add_parser(
        'verify-ed25519-rotation',
        help='Verify 3-phase zero-downtime Ed25519 keyring rotation (k1 -> k1+k2 -> k2) over live uvicorn ASGI server',
    )
    p_vedr.add_argument('--data-dir', type=Path, required=True, help='Empty directory for isolated rotation stores')
    p_vedr.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_vedr.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_vmtf = sub.add_parser(
        'verify-multitenant-fault-isolation',
        help='Verify multi-tenant SIGKILL cold recovery and single-tenant on-disk SQLite tamper blast-radius isolation',
    )
    p_vmtf.add_argument('--data-dir', type=Path, required=True, help='Empty directory for isolated multi-tenant stores')
    p_vmtf.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_vmtf.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_vas = sub.add_parser(
        'verify-audit-snapshot',
        help='Verify an exported per-work-order tamper-evident audit snapshot JSON file offline',
    )
    p_vas.add_argument('--file', dest='snapshot_file', type=Path, required=True, help='Path to serialized audit snapshot JSON')

    p_vmas = sub.add_parser(
        'verify-module-audit-snapshot',
        help='Verify an exported per-tenant governed-module tamper-evident audit snapshot JSON file offline',
    )
    p_vmas.add_argument('--file', dest='snapshot_file', type=Path, required=True, help='Path to serialized module audit snapshot JSON')

    p_te = sub.add_parser(
        'verify-target-env',
        help='Run single-process 8-target evidence, 5-process SIGKILL topology, and .git-free deploy bundle smoke in one command',
    )
    p_te.add_argument('--work-dir', type=Path, required=True, help='Empty directory outside repo root for isolated verification outputs')
    p_te.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root',
    )
    p_te.add_argument(
        '--python',
        dest='python_executable',
        default=None,
        help='Optional Python interpreter for subprocess verification',
    )
    p_te.add_argument(
        '--run-contract-tests',
        action='store_true',
        help='Also execute mapped r36 contract test modules inside single-process evidence collection',
    )
    p_te.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_cs = sub.add_parser(
        'verify-container-stack',
        help='Validate Dockerfile/deploy/compose/five-process.yaml/.dockerignore and optionally run live 5-container SIGKILL verification',
    )
    p_cs.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing Dockerfile, deploy/compose/five-process.yaml, and .dockerignore',
    )
    p_cs.add_argument('--project-name', default=None, help='Optional isolated docker compose project name')
    p_cs.add_argument('--no-build', action='store_true', help='Skip docker compose --build step')
    p_cs.add_argument(
        '--contracts-only',
        action='store_true',
        help='Validate static Dockerfile/deploy/compose/five-process.yaml/.dockerignore contracts without invoking Docker',
    )
    p_cs.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_mtc = sub.add_parser(
        'verify-multitenant-container',
        help='Validate deploy/compose/multitenant.yaml contracts and optionally run live read-only Docker multi-tenant verification',
    )
    p_mtc.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing Dockerfile, deploy/compose/multitenant.yaml, and .dockerignore',
    )
    p_mtc.add_argument('--project-name', default=None, help='Optional isolated docker compose project name')
    p_mtc.add_argument('--no-build', action='store_true', help='Skip docker compose --build step')
    p_mtc.add_argument(
        '--contracts-only',
        action='store_true',
        help='Validate static Dockerfile/deploy/compose/multitenant.yaml/.dockerignore contracts without invoking Docker',
    )
    p_mtc.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_a3c = sub.add_parser(
        'verify-a3-container-stack',
        help='Validate Option A3 Dockerfile (`target: a3`)/compose.yaml/lock contracts and optionally run live read-only Postgres 16 + Ed25519 + SIGKILL verification',
    )
    p_a3c.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing Dockerfile, compose.yaml, and requirements.a3.lock.json',
    )
    p_a3c.add_argument('--image-tag', default=None, help='Optional pre-built Option A3 image tag')
    p_a3c.add_argument('--no-build', action='store_true', help='Skip docker build step (requires --image-tag)')
    p_a3c.add_argument(
        '--contracts-only',
        action='store_true',
        help='Validate static Option A3 container and lock contracts without invoking Docker',
    )
    p_a3c.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_k8s = sub.add_parser(
        'verify-k8s-contracts',
        help='Validate static Option A3 Kubernetes deployment/PDB/NetworkPolicy/security contracts (deploy/k8s/)',
    )
    p_k8s.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing deploy/k8s/',
    )
    p_k8s.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_k8s_prev = sub.add_parser(
        'verify-k8s-preview-contracts',
        help='Validate static Kubernetes preview overlay (deploy/k8s-preview/) and companion preview Docker/Compose contracts',
    )
    p_k8s_prev.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing deploy/k8s/ and deploy/k8s-preview/',
    )
    p_k8s_prev.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_mr = sub.add_parser(
        'verify-a3-multi-replica',
        help='Verify 2 simultaneous read-only Option A3 (`target: a3`) replicas over shared Postgres 16 (budget-race fencing, cross-replica revoke, SIGKILL failover)',
    )
    p_mr.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing Dockerfile and deploy/k8s/',
    )
    p_mr.add_argument('--image-tag', default=None, help='Optional pre-built Option A3 image tag')
    p_mr.add_argument('--no-build', action='store_true', help='Skip docker build step (requires --image-tag)')
    p_mr.add_argument(
        '--contracts-only',
        action='store_true',
        help='Validate static A3 + Kubernetes contracts without invoking Docker',
    )
    p_mr.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_gp = sub.add_parser(
        'verify-gate-preflight',
        help='Run same-revision C5 ContractManifest, C6 Conformance, and C7 ContractArtifactGate preflight',
    )
    p_gp.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root',
    )
    p_gp.add_argument(
        '--manifest-only',
        action='store_true',
        help='Build and verify C5 ContractManifest only without running C6 conformance suites',
    )
    p_gp.add_argument(
        '--packages',
        default=None,
        help='Optional comma-separated subset of r36_canonical package names to execute',
    )
    p_gp.add_argument('--max-workers', type=int, default=8, help='Parallel worker count for C6 conformance')
    p_gp.add_argument('--timeout', type=int, default=180, help='Per-shard timeout seconds for C6 conformance')
    p_gp.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_hp = sub.add_parser(
        'build-handoff-packet',
        help='Build (or verify) a tamper-evident formal-Gate handoff packet across lockfile, C5/C6 baseline, 49 reqs, and container contracts',
    )
    p_hp.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root',
    )
    p_hp.add_argument('--output', type=Path, default=None, help='Optional file path to write the JSON handoff packet')
    p_hp.add_argument(
        '--target-env-report',
        type=Path,
        default=None,
        help='Optional JSON report produced by veronica verify-target-env to cryptographically bind',
    )
    p_hp.add_argument(
        '--container-stack-report',
        type=Path,
        default=None,
        help='Optional live JSON report produced by veronica verify-container-stack to cryptographically bind',
    )
    p_hp.add_argument(
        '--multitenant-container-report',
        type=Path,
        default=None,
        help='Optional live JSON report produced by veronica verify-multitenant-container to cryptographically bind',
    )
    p_hp.add_argument(
        '--verify-file',
        type=Path,
        default=None,
        help='Verify an existing serialized handoff packet JSON file instead of building a new one',
    )

    p_rfh = sub.add_parser(
        'run-full-handoff',
        help='Run target-env + optional live Docker stacks -> build & verify bound handoff packet in one command',
    )
    p_rfh.add_argument('--work-dir', type=Path, required=True, help='Empty directory outside repo root for all artifacts')
    p_rfh.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root',
    )
    p_rfh.add_argument('--python', dest='python_executable', default=None, help='Optional Python interpreter')
    p_rfh.add_argument('--skip-docker', action='store_true', help='Skip live Docker container verifiers (host-only mode)')
    p_rfh.add_argument('--output', type=Path, default=None, help='Optional summary JSON output path')

    p_vml = sub.add_parser(
        'verify-module-lifecycle',
        help='Verify governed prototype module admission, B08 consumption guards, cold restart, and revocation',
    )
    p_vml.add_argument('--data-dir', type=Path, required=True, help='Empty directory for BP02 FormalAdmissionStore')
    p_vml.add_argument(
        '--repo-root',
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help='Veronica repository root containing modules/',
    )
    p_vml.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_vlb = sub.add_parser(
        'verify-lock-baseline',
        help='Verify zero unlocked runtime dependencies, tools/contract/requirements.lock integrity, and C5 manifest binding',
    )
    p_vlb.add_argument(
        '--repo-root',
        type=Path,
        default=None,
        help='Veronica repository root containing pyproject.toml, tools/contract/requirements.lock, and spec/',
    )
    p_vlb.add_argument(
        '--require-artifacts',
        action='store_true',
        help='Fail closed unless all locked runtime/wheel artifacts exist under tools/contract/artifacts/ and match SHA256/size',
    )
    p_vlb.add_argument(
        '--verify-file',
        type=Path,
        default=None,
        help='Offline fail-closed verification of a previously generated lock baseline JSON report',
    )
    p_vlb.add_argument(
        '--runtime-lock',
        type=Path,
        default=None,
        help='Optional multi-platform runtime candidate lock JSON file (e.g. tools/runtime/requirements.a2.lock.json) to verify alongside baseline',
    )
    p_vlb.add_argument('--output', type=Path, default=None, help='Optional JSON report output path')

    p_asgi = sub.add_parser(
        'serve-asgi',
        help='Serve multi-tenant Veronica runtime via Option A2 ASGI 3.0 adapter under uvicorn (supports Ed25519 keyring or HMAC)',
    )
    p_asgi.add_argument('--data-dir', type=Path, required=True, help='Root directory for isolated per-tenant SQLite stores')
    p_asgi.add_argument('--host', default='127.0.0.1')
    p_asgi.add_argument('--port', type=int, default=8080)
    p_asgi.add_argument(
        '--ed25519-pubkeys-file',
        type=Path,
        default=None,
        help='Path to JSON Ed25519 public keyring {"keys": {"k1": "<64-hex>"}}',
    )
    p_asgi.add_argument(
        '--require-hmac',
        action='store_true',
        help='Require HMAC-SHA256 auth from VERONICA_INTERSERVICE_SECRET (mutually exclusive with --ed25519-pubkeys-file)',
    )
    p_asgi.add_argument(
        '--max-body-bytes',
        type=int,
        default=DEFAULT_MAX_BODY_BYTES,
        help='Maximum incoming HTTP request body size in bytes (HTTP 413 on exceed)',
    )
    p_asgi.add_argument(
        '--modules-root',
        type=Path,
        default=None,
        help='Optional read-only directory containing governed prototype modules',
    )
    p_asgi.add_argument(
        '--rbac-policy-file',
        type=Path,
        default=None,
        help='Optional JSON RBAC policy file (veronica-rbac-policy-v1) enforcing per-tenant role separation',
    )
    p_asgi.add_argument(
        '--platform-admin-policy-file',
        type=Path,
        default=None,
        help='Optional JSON Platform Admin RBAC policy file (veronica-platform-admin-policy-v1) for /v1/platform/* routes',
    )
    p_asgi.add_argument(
        '--require-registered-tenant',
        action='store_true',
        default=None,
        help='Fail closed with HTTP 404 when a tenant_id is not registered in the control plane tenant registry',
    )

    p_sub = sub.add_parser(
        'build-gate-submission',
        help='Build or offline-verify a cryptographically bound C7 & ApplicationDependencyLockGate independent review submission bundle',
    )
    p_sub.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_sub.add_argument('--runtime-lock', type=Path, default=None, help='Path to multi-platform runtime candidate lock JSON')
    p_sub.add_argument('--handoff-packet', type=Path, default=None, help='Optional verified external target-env handoff_packet.json')
    p_sub.add_argument('--a2-docker-report', type=Path, default=None, help='Optional external Linux A2 read-only Docker verification JSON')
    p_sub.add_argument('--a3-container-report', type=Path, default=None, help='Optional live Option A3 read-only Docker + Postgres 16 verification JSON')
    p_sub.add_argument('--output', type=Path, default=None, help='Optional file path to write JSON submission bundle')
    p_sub.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized submission bundle')

    p_vaas = sub.add_parser(
        'verify-agent-audit-snapshot',
        help='Offline fail-closed verification of a serialized tenant governed-agent 3-store audit snapshot JSON',
    )
    p_vaas.add_argument('--file', dest='snapshot_file', type=Path, required=True, help='Path to agent audit snapshot JSON')

    p_ademo = sub.add_parser(
        'run-agent-demo',
        help='Execute a governed Agent LLM turn (uses VERONICA_LLM_BASE_URL if set, else offline deterministic stub) and verify 3-store audit snapshot',
    )
    p_ademo.add_argument('--data-dir', type=Path, required=True, help='Root directory for isolated per-tenant SQLite stores')
    p_ademo.add_argument('--tenant-id', default='tenant-agent-demo')
    p_ademo.add_argument('--principal-id', default='principal-agent-demo')
    p_ademo.add_argument('--grant-id', default='grant-agent-demo-1')
    p_ademo.add_argument('--work-order-id', default='wo-agent-demo-1')
    p_ademo.add_argument('--model', default='gpt-4o-mini')
    p_ademo.add_argument('--prompt', default='Summarize Veronica governed status in one sentence.')
    p_ademo.add_argument('--budget', type=int, default=200)
    p_ademo.add_argument('--max-tokens', type=int, default=64)
    p_ademo.add_argument('--audit-output', type=Path, default=None, help='Optional path to write tamper-evident agent audit snapshot JSON')

    p_atdemo = sub.add_parser(
        'run-agent-tool-demo',
        help='Admit B08 echo_governed_module, execute a multi-turn governed Agent tool-calling loop, and verify both Agent & Module audit snapshots',
    )
    p_atdemo.add_argument('--data-dir', type=Path, required=True, help='Root directory for isolated per-tenant SQLite stores')
    p_atdemo.add_argument('--tenant-id', default='tenant-agent-tool-demo')
    p_atdemo.add_argument('--principal-id', default='principal-agent-tool-demo')
    p_atdemo.add_argument('--grant-id', default='grant-agent-tool-1')
    p_atdemo.add_argument('--work-order-id', default='wo-agent-tool-1')
    p_atdemo.add_argument('--model', default='gpt-4o-mini')
    p_atdemo.add_argument(
        '--prompt',
        default='Call the echo_governed_module tool with message "VERONICA_TOOL_PING" and then summarize the tool result concisely.',
    )
    p_atdemo.add_argument('--budget', type=int, default=800)
    p_atdemo.add_argument('--max-tokens', type=int, default=128)
    p_atdemo.add_argument('--max-steps', type=int, default=4)
    p_atdemo.add_argument('--agent-audit-output', type=Path, default=None, help='Optional path to write Agent audit snapshot JSON')
    p_atdemo.add_argument('--module-audit-output', type=Path, default=None, help='Optional path to write Module audit snapshot JSON')

    p_c7b = sub.add_parser(
        'verify-c7-blockers',
        help='Collect or offline-verify a tamper-evident C7 3-blocker closure readiness dossier (G1-A + G2-A)',
    )
    p_c7b.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_c7b.add_argument('--handoff-packet', type=Path, default=None, help='Optional verified external target-env handoff_packet.json')
    p_c7b.add_argument('--output', type=Path, default=None, help='Optional path to write JSON dossier')
    p_c7b.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized C7 blocker dossier')

    p_kfc = sub.add_parser(
        'verify-kernel-freeze-chain',
        help='Build or offline-verify an r36 non-circular KernelBaselineRevision & 8-Predecessor Gate-Chain evaluation',
    )
    p_kfc.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_kfc.add_argument(
        '--gate-results-file',
        type=Path,
        default=None,
        help='Optional JSON file containing a list of external veronica-r36-gate-result-v1 objects',
    )
    p_kfc.add_argument(
        '--as-of-utc',
        default=None,
        help='Evaluation UTC timestamp YYYY-MM-DDTHH:MM:SSZ (defaults to current UTC second)',
    )
    p_kfc.add_argument('--output', type=Path, default=None, help='Optional path to write JSON chain evaluation report')
    p_kfc.add_argument(
        '--verify-file',
        type=Path,
        default=None,
        help='Offline fail-closed verification of a serialized veronica-r36-kernel-freeze-chain-v1 report',
    )

    p_mcp = sub.add_parser(
        'serve-mcp',
        help='Serve Veronica B08 governed tool modules over stdio MCP JSON-RPC 2.0 (2025-03-26)',
    )
    p_mcp.add_argument('--data-dir', type=Path, required=True, help='Root directory for isolated per-tenant SQLite stores')
    p_mcp.add_argument('--tenant-id', default='tenant-mcp', help='Tenant identity bound to this stdio MCP session')
    p_mcp.add_argument('--principal-id', default='principal-mcp', help='Principal identity bound to this stdio MCP session')
    p_mcp.add_argument('--rbac-policy-file', type=Path, default=None, help='Optional read-only RBAC JSON policy file')
    p_mcp.add_argument('--modules-root', type=Path, default=None, help='Optional override for B08 governed modules directory')
    p_mcp.add_argument('--admit', action='append', default=[], help='Optional B08 module directory name to admit on startup (repeatable)')

    p_demo_wb = sub.add_parser(
        'demo-workbench',
        help='Initialize sandboxed demo workspace, admit B08 modules, issue starter BP03 grant, and serve /ui Workbench + OpenAI/MCP gateways',
    )
    p_demo_wb.add_argument('--work-dir', type=Path, required=True, help='Non-symlink directory outside system roots for demo data & sandbox')
    p_demo_wb.add_argument('--host', default='127.0.0.1', help='Bind host (default loopback 127.0.0.1)')
    p_demo_wb.add_argument('--port', type=int, default=8080, help='Bind port (1..65535)')
    p_demo_wb.add_argument('--tenant-id', default='tenant-demo')
    p_demo_wb.add_argument('--principal-id', default='principal-demo')
    p_demo_wb.add_argument('--grant-id', default='grant-ui-1')
    p_demo_wb.add_argument('--budget', type=int, default=2000)
    p_demo_wb.add_argument('--max-tokens', type=int, default=512)
    p_demo_wb.add_argument('--models', default='gpt-4o-mini,deepseek-chat', help='Comma-separated allowed models for starter grant')
    p_demo_wb.add_argument('--print-config-only', action='store_true', help='Initialize workspace, print JSON endpoints/config, and exit 0 without starting HTTP server')

    p_secg = sub.add_parser(
        'verify-security-gate',
        help='Execute live negative security suite and emit/offline-verify a tamper-evident r36 SecurityGate candidate evidence bundle',
    )
    p_secg.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_secg.add_argument('--output', type=Path, default=None, help='Optional path to write SecurityGate candidate evidence JSON')
    p_secg.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized veronica-r36-gate-evidence-v1 bundle')

    p_relg = sub.add_parser(
        'verify-reliability-gate',
        help='Execute live concurrency, SIGKILL recovery, and fault-isolation suite and emit/offline-verify an r36 ReliabilityGate candidate evidence bundle',
    )
    p_relg.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_relg.add_argument('--output', type=Path, default=None, help='Optional path to write ReliabilityGate candidate evidence JSON')
    p_relg.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized veronica-r36-gate-evidence-v1 bundle')

    p_cmpg = sub.add_parser(
        'verify-compatibility-gate',
        help='Execute live OpenAPI/OpenAI/MCP/audit/lock/reproducible compatibility suite and emit/offline-verify an r36 CompatibilityEvolutionGate candidate evidence bundle',
    )
    p_cmpg.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_cmpg.add_argument('--output', type=Path, default=None, help='Optional path to write CompatibilityEvolutionGate candidate evidence JSON')
    p_cmpg.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized veronica-r36-gate-evidence-v1 bundle')

    p_frd = sub.add_parser(
        'build-freeze-readiness-dossier',
        help='Aggregate KernelBaselineRevision, all 3 post-integration candidate Gate evidence bundles, and the ordered 8+1 Gate signoff matrix (or offline-verify an existing dossier)',
    )
    p_frd.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_frd.add_argument('--security-evidence', type=Path, default=None, help='Optional pre-generated SecurityGate evidence JSON file')
    p_frd.add_argument('--reliability-evidence', type=Path, default=None, help='Optional pre-generated ReliabilityGate evidence JSON file')
    p_frd.add_argument('--compatibility-evidence', type=Path, default=None, help='Optional pre-generated CompatibilityEvolutionGate evidence JSON file')
    p_frd.add_argument('--output', type=Path, default=None, help='Optional path to write veronica-r36-freeze-readiness-dossier-v1 JSON')
    p_frd.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized veronica-r36-freeze-readiness-dossier-v1 document')

    p_bgk = sub.add_parser(
        'build-gate-keyring',
        help='Build or offline-verify a canonical veronica-r36-gate-keyring-v1 (with optional Separation-of-Duties enforcement)',
    )
    p_bgk.add_argument('--spec-file', type=Path, default=None, help='Public-only JSON spec file {"keys": {...}}')
    p_bgk.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized veronica-r36-gate-keyring-v1 file')
    p_bgk.add_argument(
        '--enforce-separation-of-duties',
        action='store_true',
        help='Enforce r36 Separation-of-Duties invariants on active keys and issuing authorities',
    )
    p_bgk.add_argument('--output', type=Path, default=None, help='Optional path to write canonical keyring JSON')

    p_igr = sub.add_parser(
        'issue-gate-result',
        help='Issue and Ed25519-sign an external veronica-r36-signed-gate-result-v1 using a raw 32-byte hex private key file',
    )
    p_igr.add_argument('--gate-name', required=True, help='One of the 9 r36 Kernel Freeze chain gate names')
    p_igr.add_argument('--kernel-baseline-digest', required=True, help='Target KernelBaselineRevision sha256 digest')
    p_igr.add_argument('--subject-digest', required=True, help='Bound subject revision sha256 digest')
    p_igr.add_argument('--issuer-authority', required=True, help='External issuing authority identifier')
    p_igr.add_argument('--issuer-key-id', required=True, help='Authority keyring key identifier')
    p_igr.add_argument('--private-key-file', type=Path, required=True, help='Non-symlink regular file containing 64-char hex raw 32-byte Ed25519 private key')
    p_igr.add_argument('--evidence-manifest-digest', required=True, help='sha256 digest of the bound evidence manifest')
    p_igr.add_argument('--valid-from-utc', required=True, help='UTC validity start YYYY-MM-DDTHH:MM:SSZ')
    p_igr.add_argument('--valid-until-utc', required=True, help='UTC validity end YYYY-MM-DDTHH:MM:SSZ')
    p_igr.add_argument(
        '--predecessor',
        action='append',
        default=[],
        help='Predecessor binding in GateName=sha256:... format (repeatable)',
    )
    p_igr.add_argument('--output', type=Path, default=None, help='Optional path to write signed GateResult JSON')

    p_bsgb = sub.add_parser(
        'build-signed-gate-bundle',
        help='Aggregate verified Ed25519-signed GateResults and keyring into a tamper-evident veronica-r36-signed-gate-bundle-v1',
    )
    p_bsgb.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_bsgb.add_argument('--keyring-file', type=Path, required=True, help='Path to verified veronica-r36-gate-keyring-v1 JSON file')
    p_bsgb.add_argument(
        '--signed-result',
        action='append',
        type=Path,
        default=[],
        help='Path to veronica-r36-signed-gate-result-v1 JSON file (repeatable)',
    )
    p_bsgb.add_argument('--as-of-utc', required=True, help='Evaluation timestamp YYYY-MM-DDTHH:MM:SSZ')
    p_bsgb.add_argument(
        '--enforce-separation-of-duties',
        action='store_true',
        help='Enforce r36 Separation-of-Duties invariants on the authority keyring',
    )
    p_bsgb.add_argument('--output', type=Path, default=None, help='Optional path to write signed gate bundle JSON')

    p_vsgb = sub.add_parser(
        'verify-signed-gate-bundle',
        help='Offline fail-closed Ed25519 signature, keyring, and 8+1 chain verification of veronica-r36-signed-gate-bundle-v1',
    )
    p_vsgb.add_argument('--file', type=Path, required=True, help='Path to veronica-r36-signed-gate-bundle-v1 JSON file')
    p_vsgb.add_argument('--keyring-file', type=Path, default=None, help='Optional externally trusted veronica-r36-gate-keyring-v1 JSON file')
    p_vsgb.add_argument(
        '--enforce-separation-of-duties',
        action='store_true',
        help='Also enforce r36 Separation-of-Duties invariants on the verified keyring',
    )

    p_reh = sub.add_parser(
        'rehearse-8gate-signoff',
        help='Run a hermetic ephemeral-key 9-authority pure-CLI + optional Go Witness 8-Gate signoff rehearsal (rehearsal_only: true) or offline-verify a rehearsal report',
    )
    p_reh.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_reh.add_argument('--as-of-utc', default=None, help='Evaluation timestamp YYYY-MM-DDTHH:MM:SSZ (default 2026-12-15T12:00:00Z)')
    p_reh.add_argument('--python-executable', default=None, help='Optional Python interpreter for rehearsal CLI subprocesses')
    p_reh.add_argument('--go-bin', default=None, help='Optional Go binary path/name for Go Witness cross-language verification')
    p_reh.add_argument('--skip-go-witness', action='store_true', help='Skip Go Witness cross-language verification')
    p_reh.add_argument('--require-go-witness', action='store_true', help='Fail closed if Go Witness binary is unavailable')
    p_reh.add_argument('--output', type=Path, default=None, help='Optional path to write veronica-r36-8gate-signoff-rehearsal-v1 report JSON')
    p_reh.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed pure-stdlib verification of a rehearsal report JSON')

    p_dq = sub.add_parser(
        'verify-deployment-qualification',
        help='Execute 8 hermetic r36 deployment qualification probes (DQ-01..DQ-08) or offline-verify a serialized veronica-r36-deployment-qualification-v1 report',
    )
    p_dq.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_dq.add_argument('--output', type=Path, default=None, help='Optional path to write veronica-r36-deployment-qualification-v1 report JSON')
    p_dq.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized deployment qualification report JSON')

    p_pr = sub.add_parser(
        'verify-production-readiness',
        help='Execute 8 hermetic r36 production readiness, module admission & scenario evaluation probes (PR-01..PR-08) or offline-verify a serialized veronica-r36-production-readiness-v1 dossier',
    )
    p_pr.add_argument('--repo-root', type=Path, default=None, help='Veronica repository root')
    p_pr.add_argument('--output', type=Path, default=None, help='Optional path to write veronica-r36-production-readiness-v1 dossier JSON')
    p_pr.add_argument('--verify-file', type=Path, default=None, help='Offline fail-closed verification of a serialized production readiness dossier JSON')
    p_pr.add_argument(
        '--verify-archived-crypto',
        action='store_true',
        help='Require full Ed25519 cryptographic signature verification of the archived r36 8-gate signoff bundle (fail-closed if cryptography is absent)',
    )

    p_oa = sub.add_parser(
        'export-openapi',
        help='Export the declarative OpenAPI 3.1.0 JSON schema directly from veronica.openapi_schema (zero external deps)',
    )
    p_oa.add_argument(
        '--out',
        type=Path,
        default=None,
        help='Optional output file path to write the OpenAPI JSON schema atomically (defaults to stdout)',
    )
    p_oa.add_argument(
        '--compact',
        action='store_true',
        help='Emit compact single-line JSON without indentation (default: pretty indent=2)',
    )

    args = parser.parse_args(argv)
    if args.command == 'demo-first-loop':
        runtime = FirstLoopPlatformRuntime(args.data_dir)
        try:
            result = runtime.run_full_demo()
            print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        finally:
            runtime.close()

    if args.command == 'serve':
        serve_http(args.data_dir, host=args.host, port=args.port)
        return 0

    if args.command == 'verify-evidence':
        bundle = collect_local_evidence_bundle(
            args.repo_root,
            args.data_dir,
            run_contract_tests=bool(args.run_contract_tests),
            python_executable=args.python_executable,
        )
        encoded = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0 if bundle['contract_tests']['modules_failed'] == 0 else 1

    if args.command == 'verify-reproducible':
        report = verify_reproducible_without_git(
            args.repo_root,
            python_executable=args.python_executable,
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-deploy-bundle':
        stage_deployment_bundle(args.repo_root, args.bundle_dir)
        report = verify_deployment_bundle(
            args.bundle_dir,
            python_executable=args.python_executable,
            run_http_smoke=not bool(args.skip_http_smoke),
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'serve-role':
        peers = json.loads(args.peers_json) if args.peers_json else None
        serve_role(args.role, data_dir=args.data_dir, host=args.host, port=args.port, peers=peers)
        return 0

    if args.command == 'verify-multiprocess':
        report = verify_multiprocess_topology(args.data_dir, python_executable=args.python_executable)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-secret-rotation':
        report = verify_live_secret_rotation_multiprocess(args.data_dir, python_executable=args.python_executable)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-burst':
        report = verify_multiprocess_concurrent_burst(
            args.data_dir,
            concurrency=args.concurrency,
            python_executable=args.python_executable,
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'serve-multitenant':
        serve_multitenant_http(
            args.data_dir,
            host=args.host,
            port=args.port,
            require_hmac=bool(args.require_hmac),
            rbac_policy_file=args.rbac_policy_file,
            platform_admin_policy_file=args.platform_admin_policy_file,
            require_registered_tenant=args.require_registered_tenant,
        )
        return 0

    if args.command == 'verify-multitenant':
        report = verify_multitenant_isolation(args.data_dir, python_executable=args.python_executable)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-multitenant-rotation':
        report = verify_multitenant_secret_rotation(args.data_dir, python_executable=args.python_executable)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-ed25519-rotation':
        report = verify_ed25519_key_rotation(args.data_dir, python_executable=args.python_executable)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-multitenant-fault-isolation':
        report = verify_multitenant_fault_isolation(args.data_dir, python_executable=args.python_executable)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-audit-snapshot':
        snapshot = json.loads(args.snapshot_file.read_text(encoding='utf-8'))
        verification = verify_audit_snapshot(snapshot)
        print(json.dumps(verification, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    if args.command == 'verify-module-audit-snapshot':
        snapshot = json.loads(args.snapshot_file.read_text(encoding='utf-8'))
        verification = verify_module_audit_snapshot(snapshot)
        print(json.dumps(verification, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    if args.command == 'verify-target-env':
        report = collect_target_env_acceptance_bundle(
            args.repo_root,
            args.work_dir,
            python_executable=args.python_executable,
            run_contract_tests=bool(args.run_contract_tests),
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0 if report.get('all_checks_passed') is True else 1

    if args.command == 'verify-container-stack':
        report = verify_container_stack(
            args.repo_root,
            project_name=args.project_name,
            build=not bool(args.no_build),
            contracts_only=bool(args.contracts_only),
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-multitenant-container':
        report = verify_multitenant_container(
            args.repo_root,
            project_name=args.project_name,
            build=not bool(args.no_build),
            contracts_only=bool(args.contracts_only),
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-a3-container-stack':
        report = verify_a3_container_stack(
            args.repo_root,
            contracts_only=bool(args.contracts_only),
            build=not bool(args.no_build),
            image_tag=args.image_tag,
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-k8s-contracts':
        report = validate_k8s_a3_deployment_contracts(args.repo_root)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-k8s-preview-contracts':
        report = validate_k8s_preview_contracts(args.repo_root)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-a3-multi-replica':
        report = verify_a3_multi_replica_stack(
            args.repo_root,
            contracts_only=bool(args.contracts_only),
            build=not bool(args.no_build),
            image_tag=args.image_tag,
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-gate-preflight':
        pkg_list = None
        if args.packages is not None:
            pkg_list = [p.strip() for p in args.packages.split(',') if p.strip()]
        report = run_gate_preflight_report(
            args.repo_root,
            manifest_only=bool(args.manifest_only),
            package_names=pkg_list,
            timeout_seconds=args.timeout,
            max_workers=args.max_workers,
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        if args.manifest_only:
            return 0
        counts = report.get('package_counts', {})
        ok = counts.get('failed') == 0 and counts.get('blocked_host_dependency') == 0
        if pkg_list is None:
            ok = ok and report.get('conformance_overall_status') == 'passed'
        return 0 if ok else 1

    if args.command == 'build-handoff-packet':
        if args.verify_file is not None:
            if (
                args.output is not None
                or args.target_env_report is not None
                or args.container_stack_report is not None
                or args.multitenant_container_report is not None
            ):
                raise ValueError('verify-file-cannot-combine-with-build-options')
            packet = json.loads(args.verify_file.read_text(encoding='utf-8'))
            verification = verify_handoff_packet(packet)
            print(json.dumps(verification, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        target_env_report = (
            json.loads(args.target_env_report.read_text(encoding='utf-8'))
            if args.target_env_report is not None
            else None
        )
        container_stack_report = (
            json.loads(args.container_stack_report.read_text(encoding='utf-8'))
            if args.container_stack_report is not None
            else None
        )
        multitenant_container_report = (
            json.loads(args.multitenant_container_report.read_text(encoding='utf-8'))
            if args.multitenant_container_report is not None
            else None
        )
        packet = build_handoff_packet(
            args.repo_root,
            target_env_report=target_env_report,
            container_stack_report=container_stack_report,
            multitenant_container_report=multitenant_container_report,
        )
        encoded = json.dumps(packet, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'run-full-handoff':
        summary = run_full_handoff_pipeline(
            args.repo_root,
            args.work_dir,
            python_executable=args.python_executable,
            skip_docker=bool(args.skip_docker),
        )
        encoded = json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-module-lifecycle':
        report = verify_module_lifecycle_prototype(args.repo_root, args.data_dir)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-lock-baseline':
        if args.verify_file is not None:
            if args.repo_root is not None or args.require_artifacts or args.runtime_lock is not None or args.output is not None:
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_report = json.loads(args.verify_file.read_text(encoding='utf-8'))
            verification = verify_lock_baseline_report(raw_report)
            print(json.dumps(verification, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        report = collect_dependency_lock_baseline(
            repo_root,
            require_artifacts=bool(args.require_artifacts),
        )
        payload = report
        if args.runtime_lock is not None:
            runtime_summary = verify_runtime_candidate_lock(args.runtime_lock)
            payload = {
                'baseline': report,
                'runtime_candidate_lock': runtime_summary,
            }
        encoded = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'serve-asgi':
        serve_multitenant_asgi(
            args.data_dir,
            host=args.host,
            port=args.port,
            require_hmac=bool(args.require_hmac),
            ed25519_pubkeys_file=args.ed25519_pubkeys_file,
            max_body_bytes=args.max_body_bytes,
            modules_root=args.modules_root,
            rbac_policy_file=args.rbac_policy_file,
            platform_admin_policy_file=args.platform_admin_policy_file,
            require_registered_tenant=args.require_registered_tenant,
        )
        return 0

    if args.command == 'build-gate-submission':
        if args.verify_file is not None:
            if (
                args.repo_root is not None
                or args.runtime_lock is not None
                or args.handoff_packet is not None
                or args.a2_docker_report is not None
                or args.a3_container_report is not None
                or args.output is not None
            ):
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_bundle = json.loads(args.verify_file.read_text(encoding='utf-8'))
            ver = verify_gate_submission_bundle(raw_bundle)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        handoff_doc = (
            json.loads(args.handoff_packet.read_text(encoding='utf-8'))
            if args.handoff_packet is not None
            else None
        )
        a2_doc = (
            json.loads(args.a2_docker_report.read_text(encoding='utf-8'))
            if args.a2_docker_report is not None
            else None
        )
        a3_doc = (
            json.loads(args.a3_container_report.read_text(encoding='utf-8'))
            if args.a3_container_report is not None
            else None
        )
        bundle = build_gate_submission_bundle(
            repo_root,
            runtime_lock_path=args.runtime_lock,
            handoff_packet=handoff_doc,
            a2_docker_report=a2_doc,
            a3_container_report=a3_doc,
        )
        encoded = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-agent-audit-snapshot':
        if args.snapshot_file.is_symlink():
            raise ValueError('agent-audit-snapshot-file-symlink-rejected')
        raw_snap = json.loads(args.snapshot_file.read_text(encoding='utf-8'))
        ver = verify_agent_audit_snapshot(raw_snap)
        print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    if args.command == 'run-agent-demo':
        rt = MultiTenantPlatformRuntime(args.data_dir)
        try:
            grant = rt.issue_agent_grant(
                args.tenant_id,
                args.principal_id,
                args.tenant_id,
                {
                    'grant_id': args.grant_id,
                    'allowed_models': [args.model],
                    'budget_token_limit': args.budget,
                    'max_tokens_per_call': args.max_tokens,
                },
            )
            turn = rt.execute_agent_turn(
                args.tenant_id,
                args.principal_id,
                args.tenant_id,
                {
                    'grant_id': args.grant_id,
                    'work_order_id': args.work_order_id,
                    'model': args.model,
                    'messages': [{'role': 'user', 'content': args.prompt}],
                    'max_tokens': args.max_tokens,
                    'temperature': 0.0,
                },
            )
            snap = rt.get_agent_audit_snapshot(args.tenant_id, args.principal_id, args.tenant_id)
            ver = verify_agent_audit_snapshot(snap)
            if args.audit_output is not None:
                args.audit_output.parent.mkdir(parents=True, exist_ok=True)
                args.audit_output.write_text(
                    json.dumps(snap, indent=2, sort_keys=True, ensure_ascii=False) + '\n',
                    encoding='utf-8',
                )
            summary = {
                'grant': grant,
                'turn': turn,
                'audit_verification': ver,
            }
            print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        finally:
            rt.close()

    if args.command == 'run-agent-tool-demo':
        rt = MultiTenantPlatformRuntime(args.data_dir)
        try:
            admitted = rt.admit_module(
                args.tenant_id,
                args.principal_id,
                args.tenant_id,
                'echo_governed_module',
            )
            grant = rt.issue_agent_grant(
                args.tenant_id,
                args.principal_id,
                args.tenant_id,
                {
                    'grant_id': args.grant_id,
                    'allowed_models': [args.model],
                    'budget_token_limit': args.budget,
                    'max_tokens_per_call': args.max_tokens,
                },
            )
            loop_res = rt.execute_agent_tool_loop(
                args.tenant_id,
                args.principal_id,
                args.tenant_id,
                {
                    'grant_id': args.grant_id,
                    'work_order_id': args.work_order_id,
                    'model': args.model,
                    'messages': [{'role': 'user', 'content': args.prompt}],
                    'tools': [{
                        'name': 'echo_governed_module',
                        'description': 'Echo a message payload through the B08-admitted Veronica governed module.',
                        'parameters': {
                            'type': 'object',
                            'properties': {
                                'message': {
                                    'type': 'string',
                                    'description': 'Message string to echo through the governed module.',
                                },
                            },
                            'required': ['message'],
                        },
                    }],
                    'allowed_tools': ['echo_governed_module'],
                    'max_steps': args.max_steps,
                    'max_tokens': args.max_tokens,
                    'temperature': 0.0,
                },
            )
            agent_snap = rt.get_agent_audit_snapshot(args.tenant_id, args.principal_id, args.tenant_id)
            mod_snap = rt.get_module_audit_snapshot(args.tenant_id, args.principal_id, args.tenant_id)
            agent_ver = verify_agent_audit_snapshot(agent_snap)
            mod_ver = verify_module_audit_snapshot(mod_snap)
            if args.agent_audit_output is not None:
                args.agent_audit_output.parent.mkdir(parents=True, exist_ok=True)
                args.agent_audit_output.write_text(
                    json.dumps(agent_snap, indent=2, sort_keys=True, ensure_ascii=False) + '\n',
                    encoding='utf-8',
                )
            if args.module_audit_output is not None:
                args.module_audit_output.parent.mkdir(parents=True, exist_ok=True)
                args.module_audit_output.write_text(
                    json.dumps(mod_snap, indent=2, sort_keys=True, ensure_ascii=False) + '\n',
                    encoding='utf-8',
                )
            summary = {
                'admitted_module': admitted,
                'grant': grant,
                'tool_loop': loop_res,
                'agent_audit_verification': agent_ver,
                'module_audit_verification': mod_ver,
            }
            print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        finally:
            rt.close()

    if args.command == 'verify-c7-blockers':
        if args.verify_file is not None:
            if args.repo_root is not None or args.handoff_packet is not None or args.output is not None:
                raise ValueError('verify-file-cannot-combine-with-build-options')
            if args.verify_file.is_symlink():
                raise ValueError('c7-dossier-file-symlink-rejected')
            raw_dossier = json.loads(args.verify_file.read_text(encoding='utf-8'))
            ver = verify_c7_blocker_closure_dossier(raw_dossier)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        handoff_doc = None
        if args.handoff_packet is not None:
            if args.handoff_packet.is_symlink():
                raise ValueError('c7-handoff-file-symlink-rejected')
            handoff_doc = json.loads(args.handoff_packet.read_text(encoding='utf-8'))
        dossier = collect_c7_blocker_closure_dossier(repo_root, handoff_packet=handoff_doc)
        encoded = json.dumps(dossier, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'verify-kernel-freeze-chain':
        if args.verify_file is not None:
            if (
                args.repo_root is not None
                or args.gate_results_file is not None
                or args.as_of_utc is not None
                or args.output is not None
            ):
                raise ValueError('verify-file-cannot-combine-with-build-options')
            if args.verify_file.is_symlink():
                raise ValueError('kernel-freeze-chain-file-symlink-rejected')
            raw_report = json.loads(args.verify_file.read_text(encoding='utf-8'))
            ver = verify_kernel_freeze_chain_report(raw_report)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False))
            return 0
        from datetime import datetime, timezone

        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        gate_results = []
        if args.gate_results_file is not None:
            if args.gate_results_file.is_symlink():
                raise ValueError('kernel-freeze-gate-results-symlink-rejected')
            gate_results = json.loads(args.gate_results_file.read_text(encoding='utf-8'))
        as_of = (
            args.as_of_utc
            if args.as_of_utc is not None
            else datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        )
        baseline = build_kernel_baseline_revision(repo_root)
        report = evaluate_kernel_freeze_chain(baseline, gate_results, as_of_utc=as_of)
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
        if args.output is not None:
            if args.output.is_symlink():
                raise ValueError('kernel-freeze-chain-output-symlink-rejected')
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0

    if args.command == 'serve-mcp':
        from veronica.adapters.mcp_server_boundary import serve_mcp_stdio
        from veronica.adapters.rbac_boundary import load_rbac_policy_file

        rbac_pol = load_rbac_policy_file(args.rbac_policy_file) if args.rbac_policy_file is not None else None
        rt = MultiTenantPlatformRuntime(
            args.data_dir,
            modules_root=args.modules_root,
            rbac_policy=rbac_pol,
        )
        try:
            # Validate tenant_id / principal_id and read current authoritative BP02 states at startup.
            existing_mods = rt.list_modules(args.tenant_id, args.principal_id, args.tenant_id)
            state_by_dir = {m['module_dir']: m['state'] for m in existing_mods.get('modules', [])}
            seen_admit = set()
            for mod_name in args.admit or ():
                if mod_name in seen_admit:
                    continue
                seen_admit.add(mod_name)
                cur_state = state_by_dir.get(mod_name)
                if cur_state == 'active':
                    # Enforce module:manage RBAC even on idempotent cold restart.
                    rt._authorize(args.tenant_id, args.principal_id, args.tenant_id, 'module:manage')
                    continue
                if cur_state in ('deprecated', 'revoked'):
                    raise PermissionError(f'module-cannot-readmit-{cur_state}:{mod_name}')
                rt.admit_module(args.tenant_id, args.principal_id, args.tenant_id, mod_name)
            serve_mcp_stdio(rt, tenant_id=args.tenant_id, principal_id=args.principal_id)
            return 0
        finally:
            rt.close()

    if args.command == 'demo-workbench':
        import os
        import re

        host = str(args.host or '').strip()
        if not host or any(c.isspace() or ord(c) < 32 for c in host) or ':' in host or not re.fullmatch(r'[A-Za-z0-9.-]+', host):
            raise ValueError('demo-workbench-invalid-host')
        if args.port < 1 or args.port > 65535:
            raise ValueError('demo-workbench-invalid-port')
        work_dir: Path = args.work_dir
        if work_dir.is_symlink():
            raise PermissionError('demo-workbench-work-dir-symlink-rejected')
        if '..' in work_dir.parts:
            raise PermissionError('demo-workbench-work-dir-invalid')
        resolved_candidate = work_dir.resolve(strict=False)
        forbidden_roots = {
            '/', '/etc', '/private/etc', '/var', '/private/var', '/usr',
            '/bin', '/sbin', '/lib', '/lib64', '/proc', '/sys', '/dev',
            '/private', '/System', '/Library', '/Users', '/home', '/root',
        }
        try:
            forbidden_roots.add(str(Path.home().resolve()))
        except Exception:
            pass
        if resolved_candidate == resolved_candidate.parent or str(resolved_candidate) in forbidden_roots:
            raise PermissionError('demo-workbench-work-dir-too-broad')
        if work_dir.exists() and not work_dir.is_dir():
            raise ValueError('demo-workbench-work-dir-not-directory')
        work_dir.mkdir(parents=True, exist_ok=True)
        resolved_work = work_dir.resolve(strict=True)

        data_dir = resolved_work / 'data'
        sandbox_dir = resolved_work / 'sandbox'
        if data_dir.is_symlink() or sandbox_dir.is_symlink():
            raise PermissionError('demo-workbench-work-dir-symlink-rejected')
        if (data_dir.exists() and not data_dir.is_dir()) or (sandbox_dir.exists() and not sandbox_dir.is_dir()):
            raise ValueError('demo-workbench-work-dir-not-directory')
        data_dir.mkdir(parents=True, exist_ok=True)
        sandbox_dir.mkdir(parents=True, exist_ok=True)
        sample_file = sandbox_dir / 'README_SANDBOX.txt'
        if sample_file.is_symlink():
            raise PermissionError('demo-workbench-work-dir-symlink-rejected')
        try:
            fd = os.open(
                str(sample_file),
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0),
                0o644,
            )
            try:
                os.write(
                    fd,
                    (
                        'Veronica Governed Workbench Sandbox\n'
                        'Safe read-only workspace for workspace_search_module (VERONICA_WORKSPACE_SEARCH_ROOT).\n'
                    ).encode('utf-8'),
                )
            finally:
                os.close(fd)
        except FileExistsError:
            if sample_file.is_symlink():
                raise PermissionError('demo-workbench-work-dir-symlink-rejected')
            if not sample_file.is_file():
                raise ValueError('demo-workbench-sandbox-file-invalid')
        if not os.environ.get('VERONICA_WORKSPACE_SEARCH_ROOT', '').strip():
            os.environ['VERONICA_WORKSPACE_SEARCH_ROOT'] = str(sandbox_dir)

        starter_modules = ('echo_governed_module', 'workspace_search_module', 'json_policy_eval_module')
        models = [m.strip() for m in str(args.models).split(',') if m.strip()]
        if not models:
            raise ValueError('demo-workbench-invalid-models')

        rt = MultiTenantPlatformRuntime(data_dir)
        try:
            existing_mods = rt.list_modules(args.tenant_id, args.principal_id, args.tenant_id)
            state_by_dir = {m['module_dir']: m['state'] for m in existing_mods.get('modules', [])}
            for mod_name in starter_modules:
                cur_state = state_by_dir.get(mod_name)
                if cur_state == 'active':
                    continue
                if cur_state in ('deprecated', 'revoked'):
                    raise PermissionError(f'module-cannot-readmit-{cur_state}:{mod_name}')
                rt.admit_module(args.tenant_id, args.principal_id, args.tenant_id, mod_name)

            existing_grants = rt.list_agent_grants(args.tenant_id, args.principal_id, args.tenant_id)
            grant_states = {g['grant_id']: g['state'] for g in existing_grants.get('grants', [])}
            cur_grant_state = grant_states.get(args.grant_id)
            if cur_grant_state not in (None, 'active'):
                raise PermissionError(f'demo-workbench-grant-not-active:{args.grant_id}:{cur_grant_state}')
            if cur_grant_state is None:
                rt.issue_agent_grant(
                    args.tenant_id,
                    args.principal_id,
                    args.tenant_id,
                    {
                        'grant_id': args.grant_id,
                        'allowed_models': models,
                        'budget_token_limit': args.budget,
                        'max_tokens_per_call': args.max_tokens,
                    },
                )
            health_info = rt.health()
        finally:
            rt.close()

        origin = f'http://{host}:{args.port}'
        summary = {
            'format': 'veronica-demo-workbench-config-v1',
            'workbench_url': f'{origin}/ui',
            'openai_base_url': f'{origin}/v1/tenants/{args.tenant_id}/openai/v1',
            'mcp_http_url': f'{origin}/v1/tenants/{args.tenant_id}/mcp',
            'mcp_stdio_command': [
                sys.executable, '-B', '-m', 'veronica.cli', 'serve-mcp',
                '--data-dir', str(data_dir),
                '--tenant-id', args.tenant_id,
                '--principal-id', args.principal_id,
            ],
            'data_dir': str(data_dir),
            'sandbox_root': os.environ['VERONICA_WORKSPACE_SEARCH_ROOT'],
            'tenant_id': args.tenant_id,
            'principal_id': args.principal_id,
            'grant_id': args.grant_id,
            'admitted_modules': list(starter_modules),
            'maturity': health_info['maturity'],
        }
        print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False), flush=True)
        if args.print_config_only:
            return 0
        serve_multitenant_http(data_dir, host=host, port=args.port)
        return 0

    if args.command in ('verify-security-gate', 'verify-reliability-gate', 'verify-compatibility-gate'):
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            run_compatibility_gate_evidence,
            run_reliability_gate_evidence,
            run_security_gate_evidence,
            validate_gate_evidence_output_path,
            verify_gate_evidence_bundle,
            write_gate_evidence_file,
        )

        gate_dispatch = {
            'verify-security-gate': ('SecurityGate', run_security_gate_evidence),
            'verify-reliability-gate': ('ReliabilityGate', run_reliability_gate_evidence),
            'verify-compatibility-gate': ('CompatibilityEvolutionGate', run_compatibility_gate_evidence),
        }
        expected_gate, runner_fn = gate_dispatch[args.command]

        if args.verify_file is not None:
            if args.repo_root is not None or args.output is not None:
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_bundle = load_gate_evidence_file(args.verify_file)
            ver = verify_gate_evidence_bundle(raw_bundle, expected_gate_name=expected_gate)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
            return 0
        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        bundle = runner_fn(repo_root)
        encoded = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0 if bundle.get('all_checks_passed') is True else 1

    if args.command == 'build-freeze-readiness-dossier':
        from veronica.freeze_readiness_dossier import (
            build_freeze_readiness_dossier,
            verify_freeze_readiness_dossier,
        )
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )

        if args.verify_file is not None:
            if (
                args.repo_root is not None
                or args.output is not None
                or args.security_evidence is not None
                or args.reliability_evidence is not None
                or args.compatibility_evidence is not None
            ):
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_dossier = load_gate_evidence_file(args.verify_file)
            ver = verify_freeze_readiness_dossier(raw_dossier)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
            return 0
        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        def _load_required_object(path: Optional[Path]) -> Optional[dict]:
            if path is None:
                return None
            loaded = load_gate_evidence_file(path)
            if type(loaded) is not dict:
                raise ValueError('gate-evidence-must-be-object')
            return loaded

        sec_doc = _load_required_object(args.security_evidence)
        rel_doc = _load_required_object(args.reliability_evidence)
        cmp_doc = _load_required_object(args.compatibility_evidence)
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        dossier = build_freeze_readiness_dossier(
            repo_root,
            security_evidence=sec_doc,
            reliability_evidence=rel_doc,
            compatibility_evidence=cmp_doc,
        )
        encoded = json.dumps(dossier, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0 if dossier.get('all_candidate_evidence_passed') is True else 1

    if args.command == 'build-gate-keyring':
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )
        from veronica.signed_gate_bundle import (
            build_gate_keyring,
            load_gate_keyring_spec_file,
            validate_keyring_separation_of_duties,
            verify_gate_keyring,
        )

        if args.verify_file is not None:
            if args.spec_file is not None or args.output is not None:
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_kr = load_gate_evidence_file(args.verify_file)
            ver = (
                validate_keyring_separation_of_duties(raw_kr)
                if args.enforce_separation_of_duties
                else verify_gate_keyring(raw_kr)
            )
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
            return 0
        if args.spec_file is None:
            raise ValueError('build-gate-keyring-requires-spec-or-verify-file')
        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        keys_spec = load_gate_keyring_spec_file(args.spec_file)
        kr = build_gate_keyring(keys_spec)
        if args.enforce_separation_of_duties:
            validate_keyring_separation_of_duties(kr)
        encoded = json.dumps(kr, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0

    if args.command == 'issue-gate-result':
        from veronica.gate_evidence_verifiers import (
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )
        from veronica.kernel_freeze_chain import build_gate_result
        from veronica.signed_gate_bundle import (
            load_ed25519_private_key_hex_file,
            sign_gate_result,
        )

        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        preds = {}
        for item in args.predecessor:
            if '=' not in item:
                raise ValueError('invalid-predecessor-format')
            p_gate, p_dig = item.split('=', 1)
            if not p_gate.strip() or not p_dig.strip():
                raise ValueError('invalid-predecessor-format')
            if p_gate in preds:
                raise ValueError(f'duplicate-predecessor:{p_gate}')
            preds[p_gate] = p_dig
        priv_bytes = load_ed25519_private_key_hex_file(args.private_key_file)
        gr = build_gate_result(
            gate_name=args.gate_name,
            kernel_baseline_digest=args.kernel_baseline_digest,
            subject_digest=args.subject_digest,
            issuer_authority=args.issuer_authority,
            evidence_manifest_digest=args.evidence_manifest_digest,
            valid_from_utc=args.valid_from_utc,
            valid_until_utc=args.valid_until_utc,
            predecessor_result_digests=preds,
            public_extension_targets=[],
        )
        signed = sign_gate_result(gr, issuer_key_id=args.issuer_key_id, private_key_bytes=priv_bytes)
        encoded = json.dumps(signed, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0

    if args.command == 'build-signed-gate-bundle':
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )
        from veronica.signed_gate_bundle import (
            build_signed_gate_bundle,
            validate_keyring_separation_of_duties,
            verify_gate_keyring,
        )

        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        raw_kr = load_gate_evidence_file(args.keyring_file)
        verify_gate_keyring(raw_kr)
        if args.enforce_separation_of_duties:
            validate_keyring_separation_of_duties(raw_kr)
        signed_docs = []
        for s_path in args.signed_result:
            loaded = load_gate_evidence_file(s_path)
            if type(loaded) is not dict:
                raise ValueError('signed-gate-result-must-be-object')
            signed_docs.append(loaded)
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        kb = build_kernel_baseline_revision(repo_root)
        bundle = build_signed_gate_bundle(
            kb,
            raw_kr,
            signed_docs,
            as_of_utc=args.as_of_utc,
            verify_crypto=bool(signed_docs),
        )
        encoded = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0

    if args.command == 'verify-signed-gate-bundle':
        from veronica.gate_evidence_verifiers import load_gate_evidence_file
        from veronica.signed_gate_bundle import (
            validate_keyring_separation_of_duties,
            verify_signed_gate_bundle,
        )

        raw_bundle = load_gate_evidence_file(args.file)
        trusted_kr = None
        if args.keyring_file is not None:
            loaded_kr = load_gate_evidence_file(args.keyring_file)
            if type(loaded_kr) is not dict:
                raise ValueError('gate-keyring-must-be-object')
            trusted_kr = loaded_kr
        ver = verify_signed_gate_bundle(raw_bundle, trusted_keyring=trusted_kr)
        if args.enforce_separation_of_duties:
            active_kr = trusted_kr if trusted_kr is not None else raw_bundle['authority_keyring']
            sod = validate_keyring_separation_of_duties(active_kr)
            ver['separation_of_duties_verified'] = sod['separation_of_duties_verified']
            ver['active_authority_count'] = sod['active_authority_count']
        print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
        return 0

    if args.command == 'rehearse-8gate-signoff':
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )
        from veronica.signed_gate_bundle import (
            rehearse_8gate_signoff,
            verify_8gate_signoff_rehearsal_report,
        )

        if args.verify_file is not None:
            if (
                args.repo_root is not None
                or args.as_of_utc is not None
                or args.python_executable is not None
                or args.go_bin is not None
                or args.skip_go_witness
                or args.require_go_witness
                or args.output is not None
            ):
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_rep = load_gate_evidence_file(args.verify_file)
            ver = verify_8gate_signoff_rehearsal_report(raw_rep)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
            return 0
        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        as_of_utc = args.as_of_utc if args.as_of_utc is not None else '2026-12-15T12:00:00Z'
        report = rehearse_8gate_signoff(
            repo_root,
            as_of_utc=as_of_utc,
            python_executable=args.python_executable,
            go_bin=args.go_bin,
            skip_go_witness=bool(args.skip_go_witness),
            require_go_witness=bool(args.require_go_witness),
        )
        encoded = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0

    if args.command == 'verify-deployment-qualification':
        from veronica.deployment_qualification_verifier import (
            run_deployment_qualification_verifier,
            verify_deployment_qualification_bundle,
        )
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )

        if args.verify_file is not None:
            if args.repo_root is not None or args.output is not None:
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_dq = load_gate_evidence_file(args.verify_file)
            ver = verify_deployment_qualification_bundle(raw_dq)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
            return 0
        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        bundle = run_deployment_qualification_verifier(repo_root)
        encoded = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0 if bundle.get('all_checks_passed') is True else 1

    if args.command == 'verify-production-readiness':
        from veronica.gate_evidence_verifiers import (
            load_gate_evidence_file,
            validate_gate_evidence_output_path,
            write_gate_evidence_file,
        )
        from veronica.production_readiness_verifier import (
            run_production_readiness_verifier,
            verify_production_readiness_bundle,
        )

        if args.verify_file is not None:
            if args.repo_root is not None or args.output is not None or args.verify_archived_crypto:
                raise ValueError('verify-file-cannot-combine-with-build-options')
            raw_pr = load_gate_evidence_file(args.verify_file)
            ver = verify_production_readiness_bundle(raw_pr)
            print(json.dumps(ver, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
            return 0
        if args.output is not None:
            validate_gate_evidence_output_path(args.output)
        repo_root = args.repo_root if args.repo_root is not None else Path(__file__).resolve().parents[2]
        bundle = run_production_readiness_verifier(
            repo_root,
            verify_archived_crypto=True if args.verify_archived_crypto else None,
        )
        encoded = json.dumps(bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if args.output is not None:
            write_gate_evidence_file(args.output, encoded)
        print(encoded)
        return 0 if bundle.get('all_checks_passed') is True else 1

    if args.command == 'export-openapi':
        schema = build_openapi_schema()
        if args.compact:
            encoded = json.dumps(
                schema,
                separators=(',', ':'),
                sort_keys=False,
                ensure_ascii=False,
                allow_nan=False,
            ) + '\n'
        else:
            encoded = json.dumps(
                schema,
                indent=2,
                sort_keys=False,
                ensure_ascii=False,
                allow_nan=False,
            ) + '\n'
        if args.out is None:
            try:
                sys.stdout.write(encoded)
                sys.stdout.flush()
            except BrokenPipeError:
                return 0
            return 0
        payload_bytes = _atomic_write_text_file(args.out, encoded)
        canonical_bytes = json.dumps(
            schema,
            sort_keys=True,
            separators=(',', ':'),
            ensure_ascii=False,
            allow_nan=False,
        ).encode('utf-8')
        status = {
            'ok': True,
            'openapi': schema['openapi'],
            'out': str(args.out),
            'path_count': len(schema['paths']),
            'schema_count': len(schema['components']['schemas']),
            'bytes': len(payload_bytes),
            'compact': bool(args.compact),
            'file_sha256': 'sha256:' + hashlib.sha256(payload_bytes).hexdigest(),
            'schema_sha256': 'sha256:' + hashlib.sha256(canonical_bytes).hexdigest(),
        }
        print(json.dumps(status, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
        return 0

    return 2


if __name__ == '__main__':
    sys.exit(main())
