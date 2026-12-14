"""Tamper-evident formal-Gate handoff packet builder & verifier (CT623).

Aggregates and cross-checks all local machine-verifiable readiness artifacts in a
single deterministic JSON packet for independent Gate executors and repository owners:
  1. Approved toolchain lockfile audit (`tools/contract/requirements.lock`: runtime + wheels
     64-hex SHA256 and licenses) and `pyproject.toml` zero unlocked runtime dependencies;
  2. Live C5 `ContractManifest` (`build_closure_manifest`) cross-checked against
     `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md` (fail-closed on drift);
  3. 49 r36 new architecture requirement mappings (`parse_r36_49_requirements_map`);
  4. 5-service read-only container packaging contracts (`validate_container_packaging_contracts`);
  5. Explicit remaining formal Gate blockers checklist and honest negative maturity flags.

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

from contract_closure_r36.closure_manifest import build_closure_manifest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.container_verifier import validate_container_packaging_contracts
from veronica.evidence_harness import parse_r36_49_requirements_map


HANDOFF_PACKET_FORMAT = 'veronica-handoff-packet-v1'
_HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
_BASELINE_MANIFEST_RE = re.compile(r'\|\s*`manifest_digest`\s*\|\s*`(sha256:[0-9a-f]{64})`\s*\|')
_PYPROJECT_EMPTY_DEPS_RE = re.compile(r'(?m)^\s*dependencies\s*=\s*\[\s*\]\s*$')

_REQUIRED_NEGATIVE_MATURITY_FLAGS = (
    'ready_for_formal_gate',
    'formal_contract_gate_passed',
    'contract_issued',
    'application_dependency_lock_passed',
    'platform_integration_gate_passed',
    'deployment_qualified',
    'production_approved',
)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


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
    if not isinstance(runtime.get('name'), str) or not isinstance(runtime.get('version'), str):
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
            not isinstance(w_name, str) or not w_name
            or not isinstance(w_ver, str) or not w_ver
            or not isinstance(w_sha, str) or not _HEX64_RE.match(w_sha)
            or not isinstance(w_lic, str) or not w_lic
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
            'name': runtime['name'],
            'version': runtime['version'],
            'sha256': rt_sha,
        },
        'wheel_count': len(wheel_summaries),
        'wheels': wheel_summaries,
    }


def _audit_pyproject_zero_runtime_deps(repo_root: Path) -> dict:
    pyproject_path = repo_root / 'pyproject.toml'
    if not pyproject_path.is_file():
        raise ValueError('handoff-missing-pyproject')
    text = pyproject_path.read_text(encoding='utf-8')
    if not _PYPROJECT_EMPTY_DEPS_RE.search(text):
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


def build_handoff_packet(repo_root: Path) -> dict:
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
