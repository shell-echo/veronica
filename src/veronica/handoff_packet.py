"""Tamper-evident formal-Gate handoff packet builder & verifier (CT623/CT624).

Aggregates and cross-checks all local machine-verifiable readiness artifacts in a
single deterministic JSON packet for independent Gate executors and repository owners:
  1. Approved toolchain lockfile audit (`tools/contract/requirements.lock`: runtime + wheels
     64-hex SHA256 and licenses) and `pyproject.toml` `[project]` zero unlocked runtime deps;
  2. Live C5 `ContractManifest` (`build_closure_manifest`) cross-checked against
     `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md` (fail-closed on drift);
  3. 49 r36 new architecture requirement mappings (`parse_r36_49_requirements_map`);
  4. 5-service read-only container packaging contracts (`validate_container_packaging_contracts`);
  5. Optional cryptographic attachment & anti-tamper re-verification of live
     `veronica verify-target-env` and `veronica verify-container-stack` reports, including
     cross-OS `observation_digest` equality and container `contract_digests` drift checks;
  6. Explicit remaining formal Gate blockers checklist and honest negative maturity flags.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: builds a submission/handoff packet only; does NOT constitute formal
ContractArtifactGate, ApplicationDependencyLockGate, PlatformIntegrationGate,
DeploymentQualificationGate, or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Optional

from contract_closure_r36.closure_manifest import build_closure_manifest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.container_verifier import (
    CONTAINER_STACK_FORMAT,
    MULTITENANT_CONTAINER_FORMAT,
    validate_container_packaging_contracts,
    validate_multitenant_container_contracts,
    verify_container_stack,
    verify_multitenant_container,
)
from veronica.evidence_harness import parse_r36_49_requirements_map
from veronica.target_env_runner import (
    TARGET_ENV_BUNDLE_FORMAT,
    collect_target_env_acceptance_bundle,
)


HANDOFF_PACKET_FORMAT = 'veronica-handoff-packet-v1'
FULL_HANDOFF_RUN_FORMAT = 'veronica-full-handoff-run-v1'
_HEX64_RE = re.compile(r'^[0-9a-f]{64}\Z')
_BASELINE_MANIFEST_RE = re.compile(r'\|\s*`manifest_digest`\s*\|\s*`(sha256:[0-9a-f]{64})`\s*\|')
_TABLE_HEADER_RE = re.compile(r'^\s*\[([^\[\]]+)\]\s*(?:#.*)?$')
_ARRAY_TABLE_HEADER_RE = re.compile(r'^\s*\[\[([^\[\]]+)\]\]\s*(?:#.*)?$')
_EMPTY_DEPS_ASSIGN_RE = re.compile(r'^\s*dependencies\s*=\s*\[\s*\]\s*(?:#.*)?$')
_ANY_DEPS_ASSIGN_RE = re.compile(r'^\s*dependencies\s*=')

_REQUIRED_NEGATIVE_MATURITY_FLAGS = (
    'ready_for_formal_gate',
    'formal_contract_gate_passed',
    'contract_issued',
    'application_dependency_lock_passed',
    'platform_integration_gate_passed',
    'deployment_qualified',
    'production_approved',
)
_REPORT_NEGATIVE_MATURITY_FLAGS = (
    'formal_contract_gate_passed',
    'application_dependency_lock_passed',
    'platform_integration_gate_passed',
    'deployment_qualified',
    'production_approved',
)
_EXPECTED_STATEFUL_ROLES = ['bp01', 'bp03', 'bp02', 'bp04']


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _is_valid_sha256_digest(val: object) -> bool:
    return isinstance(val, str) and val.startswith('sha256:') and bool(_HEX64_RE.match(val[7:]))


def _audit_toolchain_lockfile(repo_root: Path) -> dict:
    lock_path = repo_root / 'tools' / 'contract' / 'requirements.lock'
    if not lock_path.is_file():
        raise ValueError('handoff-missing-contract-lockfile')
    raw_bytes = lock_path.read_bytes()
    try:
        lock_data = json.loads(raw_bytes.decode('utf-8'))
    except Exception as err:
        raise ValueError('handoff-invalid-contract-lockfile-json') from err
    if not isinstance(lock_data, dict):
        raise ValueError('handoff-invalid-contract-lockfile-json')

    runtime = lock_data.get('runtime')
    if not isinstance(runtime, dict):
        raise ValueError('handoff-lockfile-missing-runtime')
    rt_sha = runtime.get('sha256')
    if not isinstance(rt_sha, str) or not _HEX64_RE.match(rt_sha):
        raise ValueError('handoff-lockfile-invalid-runtime-sha256')
    rt_name = runtime.get('name')
    rt_ver = runtime.get('version')
    if not isinstance(rt_name, str) or not rt_name.strip() or not isinstance(rt_ver, str) or not rt_ver.strip():
        raise ValueError('handoff-lockfile-invalid-runtime-metadata')

    wheels = lock_data.get('wheels')
    if not isinstance(wheels, list) or not wheels:
        raise ValueError('handoff-lockfile-missing-wheels')

    wheel_summaries = []
    for item in wheels:
        if not isinstance(item, dict):
            raise ValueError('handoff-lockfile-invalid-wheel-entry')
        w_name = item.get('name')
        w_ver = item.get('version')
        w_sha = item.get('sha256')
        w_lic = item.get('license')
        if (
            not isinstance(w_name, str) or not w_name.strip()
            or not isinstance(w_ver, str) or not w_ver.strip()
            or not isinstance(w_sha, str) or not _HEX64_RE.match(w_sha)
            or not isinstance(w_lic, str) or not w_lic.strip()
        ):
            raise ValueError(f'handoff-lockfile-invalid-wheel-entry:{w_name}')
        wheel_summaries.append({
            'name': w_name,
            'version': w_ver,
            'sha256': w_sha,
            'license': w_lic,
        })
    wheel_summaries.sort(key=lambda w: (w['name'], w['version']))

    return {
        'lockfile_path': 'tools/contract/requirements.lock',
        'lockfile_sha256': 'sha256:' + hashlib.sha256(raw_bytes).hexdigest(),
        'runtime': {
            'name': rt_name,
            'version': rt_ver,
            'sha256': rt_sha,
        },
        'wheel_count': len(wheel_summaries),
        'wheels': wheel_summaries,
    }


def _check_pyproject_project_deps_empty(text: str) -> bool:
    try:
        import tomllib  # Python >= 3.11 stdlib
    except ImportError:
        tomllib = None

    if tomllib is not None:
        try:
            parsed = tomllib.loads(text)
        except Exception:
            return False
        project = parsed.get('project')
        return isinstance(project, dict) and project.get('dependencies') == []

    # Section-scoped fallback for Python 3.9/3.10
    current_section = None
    found_empty_in_project = False
    for line in text.splitlines():
        arr_header = _ARRAY_TABLE_HEADER_RE.match(line)
        if arr_header is not None:
            current_section = f'[[{arr_header.group(1).strip()}]]'
            continue
        header = _TABLE_HEADER_RE.match(line)
        if header is not None:
            current_section = header.group(1).strip()
            continue
        if current_section == 'project' and _ANY_DEPS_ASSIGN_RE.match(line):
            if _EMPTY_DEPS_ASSIGN_RE.match(line):
                found_empty_in_project = True
            else:
                return False
    return found_empty_in_project


def _audit_pyproject_zero_runtime_deps(repo_root: Path) -> dict:
    pyproject_path = repo_root / 'pyproject.toml'
    if not pyproject_path.is_file():
        raise ValueError('handoff-missing-pyproject')
    text = pyproject_path.read_text(encoding='utf-8')
    if not _check_pyproject_project_deps_empty(text):
        raise ValueError('handoff-pyproject-unlocked-dependencies')
    return {
        'pyproject_path': 'pyproject.toml',
        'pyproject_sha256': 'sha256:' + hashlib.sha256(text.encode('utf-8')).hexdigest(),
        'runtime_dependencies': [],
        'zero_unlocked_runtime_dependencies': True,
    }


def _extract_baseline_manifest_digest(repo_root: Path) -> str:
    baseline_path = repo_root / 'plans' / 'contract_foundation' / 'R36_C6_C7_PREFLIGHT_BASELINE.md'
    if not baseline_path.is_file():
        raise ValueError('handoff-missing-c6-c7-baseline')
    text = baseline_path.read_text(encoding='utf-8')
    match = _BASELINE_MANIFEST_RE.search(text)
    if match is None:
        raise ValueError('handoff-baseline-manifest-digest-not-found')
    return match.group(1)


def _validate_target_env_report(report: dict) -> dict:
    if not isinstance(report, dict) or report.get('format') != TARGET_ENV_BUNDLE_FORMAT:
        raise ValueError('handoff-target-env-report-format-invalid')
    if report.get('all_checks_passed') is not True:
        raise ValueError('handoff-target-env-report-not-passed')

    claimed_det = report.get('deterministic_evidence_digest')
    claimed_full = report.get('target_evidence_bundle_digest')
    if not isinstance(claimed_det, str) or not isinstance(claimed_full, str):
        raise ValueError('handoff-target-env-report-digest-missing')

    det_body = {
        k: v for k, v in report.items()
        if k not in ('host_environment', 'deterministic_evidence_digest', 'target_evidence_bundle_digest')
    }
    if _canonical_digest(det_body) != claimed_det:
        raise ValueError('handoff-target-env-report-deterministic-digest-tampered')

    full_body = {k: v for k, v in report.items() if k != 'target_evidence_bundle_digest'}
    if _canonical_digest(full_body) != claimed_full:
        raise ValueError('handoff-target-env-report-bundle-digest-tampered')

    maturity = report.get('maturity')
    if (
        not isinstance(maturity, dict)
        or any(maturity.get(k) is not False for k in _REPORT_NEGATIVE_MATURITY_FLAGS)
        or maturity.get('original_parents_open') != 8600
        or maturity.get('r36_49_formal_status') != 'not_executed'
    ):
        raise ValueError('handoff-target-env-report-maturity-invalid')

    mp = report.get('multiprocess_topology')
    if not isinstance(mp, dict):
        raise ValueError('handoff-target-env-report-missing-multiprocess')
    obs_digest = mp.get('observation_digest')
    if not _is_valid_sha256_digest(obs_digest):
        raise ValueError('handoff-target-env-report-observation-digest-invalid')

    mt = report.get('multitenant_isolation')
    if (
        not isinstance(mt, dict)
        or mt.get('verified') is not True
        or type(mt.get('total_sqlite_stores')) is not int
        or mt.get('total_sqlite_stores') != 68
        or type(mt.get('work_orders_verified')) is not int
        or mt.get('work_orders_verified') != 4
        or mt.get('cold_restart_recovery_verified') is not True
    ):
        raise ValueError('handoff-target-env-report-multitenant-invalid')

    gm = report.get('governed_module_lifecycle')
    if (
        not isinstance(gm, dict)
        or gm.get('verified') is not True
        or gm.get('cascading_revocation_blocked') is not True
        or gm.get('cold_restart_invocation_verified') is not True
        or gm.get('bp02_store_exists') is not True
        or not _is_valid_sha256_digest(gm.get('module_lifecycle_report_digest'))
    ):
        raise ValueError('handoff-target-env-report-governed-module-invalid')

    return {
        'target_evidence_bundle_digest': claimed_full,
        'deterministic_evidence_digest': claimed_det,
        'observation_digest': obs_digest,
        'host_environment': dict(report.get('host_environment') or {}),
        'targets_verified': list(mp.get('targets_verified') or []),
        'total_sqlite_stores': int(mp.get('total_sqlite_stores', 0)),
        'multitenant_work_orders_verified': mt['work_orders_verified'],
        'multitenant_total_sqlite_stores': mt['total_sqlite_stores'],
        'governed_module_lifecycle_report_digest': gm['module_lifecycle_report_digest'],
    }


def _validate_container_stack_report(report: dict, expected_contract_digests: dict) -> dict:
    if not isinstance(report, dict) or report.get('format') != CONTAINER_STACK_FORMAT:
        raise ValueError('handoff-container-report-format-invalid')
    if report.get('mode') != 'live_5_containers' or report.get('verified') is not True:
        raise ValueError('handoff-container-report-not-live-verified')
    if report.get('stateful_containers_sigkill_recovery_verified') != _EXPECTED_STATEFUL_ROLES:
        raise ValueError('handoff-container-report-sigkill-coverage-incomplete')
    if report.get('gateway_read_only_rootfs_verified') is not True:
        raise ValueError('handoff-container-report-readonly-not-verified')

    claimed = report.get('container_stack_digest')
    if not isinstance(claimed, str) or not claimed.startswith('sha256:'):
        raise ValueError('handoff-container-report-digest-missing')
    body = {k: v for k, v in report.items() if k != 'container_stack_digest'}
    if _canonical_digest(body) != claimed:
        raise ValueError('handoff-container-report-tampered')

    if report.get('contract_digests') != expected_contract_digests:
        raise ValueError('handoff-container-report-contract-drift')

    maturity = report.get('maturity')
    if (
        not isinstance(maturity, dict)
        or any(maturity.get(k) is not False for k in _REPORT_NEGATIVE_MATURITY_FLAGS)
        or maturity.get('original_parents_open') != 8600
        or maturity.get('r36_49_formal_status') != 'not_executed'
    ):
        raise ValueError('handoff-container-report-maturity-invalid')

    obs_digest = report.get('observation_digest')
    if not _is_valid_sha256_digest(obs_digest):
        raise ValueError('handoff-container-report-observation-digest-invalid')

    return {
        'container_stack_digest': claimed,
        'observation_digest': obs_digest,
        'services_verified': list(report.get('services_verified') or []),
        'stateful_containers_sigkill_recovery_verified': list(
            report.get('stateful_containers_sigkill_recovery_verified') or []
        ),
        'gateway_read_only_rootfs_verified': True,
    }


def _validate_multitenant_container_report(report: dict, expected_contract_digests: dict) -> dict:
    if not isinstance(report, dict) or report.get('format') != MULTITENANT_CONTAINER_FORMAT:
        raise ValueError('handoff-mt-container-report-format-invalid')
    if report.get('mode') != 'live_multitenant_container' or report.get('verified') is not True:
        raise ValueError('handoff-mt-container-report-not-live-verified')
    if report.get('sigkill_cold_recovery_verified') is not True:
        raise ValueError('handoff-mt-container-report-sigkill-not-verified')
    if report.get('read_only_rootfs_verified') is not True:
        raise ValueError('handoff-mt-container-report-readonly-not-verified')
    if report.get('governed_modules_verified') is not True:
        raise ValueError('handoff-mt-container-report-governed-modules-not-verified')
    if report.get('module_audit_verified') is not True:
        raise ValueError('handoff-mt-container-report-module-audit-not-verified')
    auth_iso = report.get('auth_and_isolation_verified')
    if (
        not isinstance(auth_iso, dict)
        or auth_iso.get('unsigned_rejected_401') is not True
        or auth_iso.get('forged_principal_rejected_401') is not True
        or auth_iso.get('cross_tenant_rejected_403') is not True
    ):
        raise ValueError('handoff-mt-container-report-auth-isolation-invalid')
    if (
        type(report.get('tenants_verified')) is not int
        or report.get('tenants_verified') != 2
        or type(report.get('work_orders_verified')) is not int
        or report.get('work_orders_verified') != 2
    ):
        raise ValueError('handoff-mt-container-report-counts-invalid')

    claimed = report.get('multitenant_container_digest')
    if not _is_valid_sha256_digest(claimed):
        raise ValueError('handoff-mt-container-report-digest-missing')
    body = {k: v for k, v in report.items() if k != 'multitenant_container_digest'}
    if _canonical_digest(body) != claimed:
        raise ValueError('handoff-mt-container-report-tampered')

    if report.get('contract_digests') != expected_contract_digests:
        raise ValueError('handoff-mt-container-report-contract-drift')

    maturity = report.get('maturity')
    if (
        not isinstance(maturity, dict)
        or any(maturity.get(k) is not False for k in _REPORT_NEGATIVE_MATURITY_FLAGS)
        or maturity.get('original_parents_open') != 8600
        or maturity.get('r36_49_formal_status') != 'not_executed'
    ):
        raise ValueError('handoff-mt-container-report-maturity-invalid')

    return {
        'multitenant_container_digest': claimed,
        'tenants_verified': report['tenants_verified'],
        'work_orders_verified': report['work_orders_verified'],
        'sigkill_cold_recovery_verified': True,
        'read_only_rootfs_verified': True,
        'governed_modules_verified': True,
        'module_audit_verified': True,
    }


def build_handoff_packet(
    repo_root: Path,
    *,
    target_env_report: Optional[dict] = None,
    container_stack_report: Optional[dict] = None,
    multitenant_container_report: Optional[dict] = None,
) -> dict:
    """Build a deterministic, tamper-evident handoff packet for formal Gate executors."""
    root = Path(repo_root).resolve()

    lock_audit = _audit_toolchain_lockfile(root)
    pyproject_audit = _audit_pyproject_zero_runtime_deps(root)

    manifest = build_closure_manifest(root)
    live_manifest_digest = manifest['manifest_digest']
    baseline_manifest_digest = _extract_baseline_manifest_digest(root)
    if live_manifest_digest != baseline_manifest_digest:
        raise ValueError(
            f'handoff-baseline-manifest-digest-drift:live={live_manifest_digest}:baseline={baseline_manifest_digest}'
        )

    req_map = parse_r36_49_requirements_map(root)
    container_contracts = validate_container_packaging_contracts(root)
    mt_container_contracts = validate_multitenant_container_contracts(root)

    attached_runtime_evidence: dict = {
        'target_env': None,
        'container_stack': None,
        'multitenant_container': None,
        'cross_report_observation_digest_matched': None,
    }
    if target_env_report is not None:
        attached_runtime_evidence['target_env'] = _validate_target_env_report(target_env_report)
    if container_stack_report is not None:
        attached_runtime_evidence['container_stack'] = _validate_container_stack_report(
            container_stack_report,
            container_contracts['contract_digests'],
        )
    if multitenant_container_report is not None:
        attached_runtime_evidence['multitenant_container'] = _validate_multitenant_container_report(
            multitenant_container_report,
            mt_container_contracts['contract_digests'],
        )
    if attached_runtime_evidence['target_env'] is not None and attached_runtime_evidence['container_stack'] is not None:
        te_obs = attached_runtime_evidence['target_env']['observation_digest']
        cs_obs = attached_runtime_evidence['container_stack']['observation_digest']
        if te_obs != cs_obs:
            raise ValueError(f'handoff-cross-report-observation-digest-mismatch:target_env={te_obs}:container={cs_obs}')
        attached_runtime_evidence['cross_report_observation_digest_matched'] = True

    maturity = {
        'ready_for_formal_gate': False,
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'contract_issued': False,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }

    body = {
        'format': HANDOFF_PACKET_FORMAT,
        'blueprint': {
            'revision': manifest['blueprint']['revision'],
            'digest': manifest['blueprint']['digest'],
        },
        'contract_closure': {
            'package_count': len(manifest['packages']),
            'manifest_digest': live_manifest_digest,
            'baseline_manifest_digest_matched': True,
            'c4_migration_summary': manifest['c4_migration_summary'],
        },
        'r36_49_requirements': {
            'requirement_count': req_map['requirement_count'],
            'total_mapped_path_refs': req_map['total_mapped_path_refs'],
            'unique_mapped_test_file_count': req_map['unique_mapped_test_file_count'],
            'all_formal_status_not_executed': req_map['all_formal_status_not_executed'],
        },
        'supply_chain_audit': {
            'contract_toolchain_lockfile': lock_audit,
            'runtime_packaging': pyproject_audit,
        },
        'container_packaging_contracts': {
            'contracts_verified': container_contracts['contracts_verified'],
            'services': container_contracts['services'],
            'volumes': container_contracts['volumes'],
            'contract_digests': container_contracts['contract_digests'],
            'container_stack_digest': container_contracts['container_stack_digest'],
        },
        'multitenant_container_contracts': {
            'contracts_verified': mt_container_contracts['contracts_verified'],
            'service': mt_container_contracts['service'],
            'volume': mt_container_contracts['volume'],
            'contract_digests': mt_container_contracts['contract_digests'],
            'multitenant_container_digest': mt_container_contracts['multitenant_container_digest'],
        },
        'attached_runtime_evidence': attached_runtime_evidence,
        'remaining_formal_gates': [
            {
                'gate': 'C7_ContractArtifactGate',
                'status': 'not_executed',
                'explicit_blockers': [
                    'original_parents_open:8600',
                    'r36_new_architecture_requirements_unexecuted:49',
                    'target_environment_evidence_missing',
                ],
            },
            {'gate': 'ApplicationDependencyLockGate', 'status': 'not_executed'},
            {'gate': 'ApplicationBaselineGate', 'status': 'not_executed'},
            {'gate': 'PlatformIntegrationGate', 'status': 'not_executed'},
            {'gate': 'DeploymentQualificationGate', 'status': 'not_executed'},
            {'gate': 'ProductionApproval', 'status': 'not_executed'},
        ],
        'maturity': maturity,
    }
    return {
        **body,
        'handoff_packet_digest': _canonical_digest(body),
    }


def verify_handoff_packet(packet: dict) -> dict:
    """Fail-closed anti-tamper & honesty verification of a serialized handoff packet."""
    if not isinstance(packet, dict) or packet.get('format') != HANDOFF_PACKET_FORMAT:
        raise ValueError('handoff-packet-format-invalid')
    claimed = packet.get('handoff_packet_digest')
    if not isinstance(claimed, str) or not claimed.startswith('sha256:'):
        raise ValueError('handoff-packet-digest-missing')
    body = {k: v for k, v in packet.items() if k != 'handoff_packet_digest'}
    actual = _canonical_digest(body)
    if actual != claimed:
        raise ValueError('handoff-packet-tampered')

    maturity = packet.get('maturity')
    if not isinstance(maturity, dict):
        raise ValueError('handoff-packet-maturity-invalid')
    for key in _REQUIRED_NEGATIVE_MATURITY_FLAGS:
        if maturity.get(key) is not False:
            raise ValueError(f'handoff-packet-maturity-flag-invalid:{key}')
    if maturity.get('original_parents_open') != 8600 or maturity.get('r36_49_formal_status') != 'not_executed':
        raise ValueError('handoff-packet-maturity-counts-invalid')

    return {
        'verified': True,
        'format': HANDOFF_PACKET_FORMAT,
        'handoff_packet_digest': claimed,
    }


def run_full_handoff_pipeline(
    repo_root: Path,
    work_dir: Path,
    *,
    python_executable: Optional[str] = None,
    skip_docker: bool = False,
) -> dict:
    """One-shot turnkey pipeline: target-env + optional live Docker stacks -> bound handoff packet -> verify."""
    root = Path(repo_root).resolve()
    raw_work = Path(work_dir)
    if raw_work.is_symlink() and not raw_work.exists():
        raise ValueError('full-handoff-work-dir-broken-symlink')
    resolved_work = raw_work.resolve()
    try:
        resolved_work.relative_to(root)
        inside_repo = True
    except ValueError:
        inside_repo = False
    if inside_repo:
        raise ValueError('full-handoff-work-dir-inside-repo')
    if resolved_work.exists():
        if not resolved_work.is_dir():
            raise ValueError('full-handoff-work-dir-not-directory')
        if any(resolved_work.iterdir()):
            raise ValueError('full-handoff-work-dir-not-empty')
    resolved_work.mkdir(parents=True, exist_ok=True)

    te_work = resolved_work / 'target_env_work'
    te_report = collect_target_env_acceptance_bundle(root, te_work, python_executable=python_executable)
    te_path = resolved_work / 'target_env_report.json'
    te_path.write_text(json.dumps(te_report, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')

    cs_report = None
    mt_report = None
    cs_path = None
    mt_path = None
    if not skip_docker:
        cs_report = verify_container_stack(root)
        cs_path = resolved_work / 'container_stack_report.json'
        cs_path.write_text(json.dumps(cs_report, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')

        mt_report = verify_multitenant_container(root)
        mt_path = resolved_work / 'multitenant_container_report.json'
        mt_path.write_text(json.dumps(mt_report, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')

    packet = build_handoff_packet(
        root,
        target_env_report=te_report,
        container_stack_report=cs_report,
        multitenant_container_report=mt_report,
    )
    packet_path = resolved_work / 'handoff_packet.json'
    packet_path.write_text(json.dumps(packet, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    reloaded_packet = json.loads(packet_path.read_text(encoding='utf-8'))
    verification = verify_handoff_packet(reloaded_packet)

    return {
        'format': FULL_HANDOFF_RUN_FORMAT,
        'verified': bool(verification['verified']),
        'mode': 'host_only' if skip_docker else 'full_cross_os',
        'handoff_packet_digest': packet['handoff_packet_digest'],
        'cross_report_observation_digest_matched': packet['attached_runtime_evidence']['cross_report_observation_digest_matched'],
        'artifacts': {
            'target_env_report': str(te_path),
            'container_stack_report': str(cs_path) if cs_path is not None else None,
            'multitenant_container_report': str(mt_path) if mt_path is not None else None,
            'handoff_packet': str(packet_path),
        },
        'maturity': dict(packet['maturity']),
    }
