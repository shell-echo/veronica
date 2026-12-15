"""Fail-closed C7 ContractArtifactGate & ApplicationDependencyLockGate submission bundler (CT675).

Cryptographically binds the 4 immutable upstream evidence pillars into a single
tamper-evident submission bundle for independent Gate reviewers and the repository owner:
  1. Live C5 closure manifest (`blueprint_revision`, `blueprint_digest`, `manifest_digest`);
  2. Dependency lock baseline + Option A2 tri-platform candidate lock (`requirements.a2.lock.json`);
  3. Optional external target-environment 3-report `handoff_packet` (verified fail-closed and
     cross-checked against live `manifest_digest` and `blueprint_digest`);
  4. Optional external Linux Option A2 read-only Docker `uvicorn`+Ed25519+`SIGKILL` report.

Pure Python 3.9+ standard library, zero unlocked third-party deps, zero test-module imports.
Honesty boundary: building or verifying this submission bundle does NOT issue a formal
GateResult (`formal_contract_gate_passed = False`, `contract_issued = False`,
`application_dependency_lock_passed = False`, `production_approved = False`).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Optional

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.dependency_lock_verifier import (
    collect_dependency_lock_baseline,
    verify_runtime_candidate_lock,
)
from veronica.handoff_packet import verify_handoff_packet


GATE_SUBMISSION_FORMAT = 'veronica-c7-and-lock-gate-submission-v1'
_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}$')

_A2_DOCKER_KEYS = frozenset((
    'verified',
    'platform',
    'readonly_rootfs_verified',
    'ed25519_auth_verified',
    'body_limit_413_verified',
    'sigkill_recovery_verified',
    'audit_snapshot_digest',
    'module_audit_snapshot_digest',
))

_SUBMISSION_BODY_KEYS = frozenset((
    'format',
    'blueprint_revision',
    'blueprint_digest',
    'manifest_digest',
    'dependency_lock_baseline',
    'runtime_candidate_lock',
    'external_target_env_handoff',
    'external_a2_docker_evidence',
    'signoff_checklist',
    'maturity',
))

_EXPECTED_C7_BLOCKERS = (
    'original_parents_open:8600',
    'r36_new_architecture_requirements_unexecuted:49',
    'target_environment_evidence_missing',
)


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _honest_maturity() -> dict:
    return {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'contract_issued': False,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


def _validate_a2_docker_report(report: object) -> dict:
    _require(type(report) is dict and set(report.keys()) == _A2_DOCKER_KEYS, 'submission-a2-docker-shape')
    for flag in (
        'verified',
        'readonly_rootfs_verified',
        'ed25519_auth_verified',
        'body_limit_413_verified',
        'sigkill_recovery_verified',
    ):
        _require(report[flag] is True, f'submission-a2-docker-flag:{flag}')
    _require(type(report['platform']) is str and bool(report['platform']), 'submission-a2-docker-platform')
    for dig_key in ('audit_snapshot_digest', 'module_audit_snapshot_digest'):
        val = report[dig_key]
        _require(type(val) is str and _SHA256_RE.fullmatch(val) is not None, f'submission-a2-docker-{dig_key}')
    normalized = {k: report[k] for k in sorted(_A2_DOCKER_KEYS)}
    return dict(normalized, a2_docker_report_digest=_canonical_digest(normalized))


_A3_CONTAINER_LIVE_KEYS = frozenset((
    'format',
    'blueprint_revision',
    'mode',
    'verified',
    'contracts_verified',
    'lock_package_count',
    'postgres_backend_verified',
    'ed25519_auth_verified',
    'unsigned_rejected_401',
    'cross_tenant_rejected_403',
    'read_only_rootfs_verified',
    'sigkill_cold_recovery_verified',
    'agent_audit_snapshot_digest',
    'contract_digests',
    'maturity',
))
_A3_CONTRACT_DIGEST_KEYS = frozenset((
    'compose_a3_sha256',
    'dockerfile_a3_sha256',
    'dockerignore_a3_sha256',
    'requirements_a3_lock_sha256',
    'runtime_lock_summary_digest',
))
_A3_MATURITY_KEYS = frozenset((
    'formal_contract_gate_passed',
    'application_dependency_lock_passed',
    'platform_integration_gate_passed',
    'deployment_qualified',
    'production_approved',
    'original_parents_open',
    'r36_49_formal_status',
))


def _validate_a3_container_report(report: object) -> dict:
    _require(type(report) is dict, 'submission-a3-container-shape')
    declared = report.get('a3_container_stack_digest')
    _require(type(declared) is str and _SHA256_RE.fullmatch(declared) is not None, 'submission-a3-container-digest-format')
    body = {k: v for k, v in report.items() if k != 'a3_container_stack_digest'}
    _require(set(body.keys()) == _A3_CONTAINER_LIVE_KEYS, 'submission-a3-container-shape')
    _require(body['format'] == 'veronica-ap00-a3-container-stack-v1', 'submission-a3-container-format')
    _require(body['blueprint_revision'] == 'veronica-blueprint-kernel-v1-revision-0036', 'submission-a3-container-blueprint')
    _require(body['mode'] == 'live_a3_container_stack', 'submission-a3-container-mode')
    _require(type(body['lock_package_count']) is int and body['lock_package_count'] == 14, 'submission-a3-container-lock-count')
    for flag in (
        'verified',
        'contracts_verified',
        'postgres_backend_verified',
        'ed25519_auth_verified',
        'unsigned_rejected_401',
        'cross_tenant_rejected_403',
        'read_only_rootfs_verified',
        'sigkill_cold_recovery_verified',
    ):
        _require(body[flag] is True, f'submission-a3-container-flag:{flag}')
    _require(
        type(body['agent_audit_snapshot_digest']) is str
        and _SHA256_RE.fullmatch(body['agent_audit_snapshot_digest']) is not None,
        'submission-a3-container-agent-audit-digest',
    )
    cd = body['contract_digests']
    _require(type(cd) is dict and set(cd.keys()) == _A3_CONTRACT_DIGEST_KEYS, 'submission-a3-container-contract-digests')
    for k in _A3_CONTRACT_DIGEST_KEYS:
        _require(type(cd[k]) is str and _SHA256_RE.fullmatch(cd[k]) is not None, f'submission-a3-container-contract-digest:{k}')
    mat = body['maturity']
    _require(type(mat) is dict and set(mat.keys()) == _A3_MATURITY_KEYS, 'submission-a3-container-maturity')
    for flag in (
        'formal_contract_gate_passed',
        'application_dependency_lock_passed',
        'platform_integration_gate_passed',
        'deployment_qualified',
        'production_approved',
    ):
        _require(mat[flag] is False, 'submission-a3-container-maturity')
    _require(type(mat['original_parents_open']) is int and mat['original_parents_open'] == 8600, 'submission-a3-container-maturity')
    _require(mat['r36_49_formal_status'] == 'not_executed', 'submission-a3-container-maturity')
    _require(_canonical_digest(body) == declared, 'submission-bundle-a3-container-digest-tampered')
    return dict(body, a3_container_stack_digest=declared)


def build_gate_submission_bundle(
    repo_root: Path,
    *,
    runtime_lock_path: Optional[Path] = None,
    handoff_packet: Optional[dict] = None,
    a2_docker_report: Optional[dict] = None,
    a3_container_report: Optional[dict] = None,
) -> dict:
    """Build a tamper-evident C7 & ApplicationDependencyLockGate independent review submission bundle."""
    root = Path(repo_root).resolve(strict=True)
    rt_lock = Path(runtime_lock_path) if runtime_lock_path is not None else (root / 'tools' / 'runtime' / 'requirements.a2.lock.json')

    lock_baseline = collect_dependency_lock_baseline(root, require_artifacts=False)
    runtime_lock_summary = verify_runtime_candidate_lock(rt_lock)

    bound_handoff = None
    if handoff_packet is not None:
        h_ver = verify_handoff_packet(handoff_packet)
        _require(h_ver.get('verified') is True, 'submission-handoff-not-verified')
        _require(
            handoff_packet['blueprint']['digest'] == lock_baseline['blueprint_digest']
            and handoff_packet['contract_closure']['manifest_digest'] == lock_baseline['manifest_digest'],
            'submission-handoff-manifest-mismatch',
        )
        attached = handoff_packet.get('attached_runtime_evidence') or {}
        bound_handoff = {
            'verified': True,
            'handoff_packet_digest': handoff_packet['handoff_packet_digest'],
            'target_env_present': attached.get('target_env') is not None,
            'container_stack_present': attached.get('container_stack') is not None,
            'multitenant_container_present': attached.get('multitenant_container') is not None,
        }

    bound_a2_docker = _validate_a2_docker_report(a2_docker_report) if a2_docker_report is not None else None
    bound_a3_container = _validate_a3_container_report(a3_container_report) if a3_container_report is not None else None

    adl_checklist = {
        'status': 'pending_independent_signoff',
        'application_dependency_lock_passed': False,
        'stack_option': runtime_lock_summary['stack_option'],
        'target_platforms': runtime_lock_summary['target_platforms'],
        'total_package_count': runtime_lock_summary['total_package_count'],
        'external_a2_docker_attached': bound_a2_docker is not None,
    }
    if bound_a3_container is not None:
        adl_checklist['external_a3_container_attached'] = True

    signoff_checklist = {
        'c7_contract_artifact_gate': {
            'status': 'pending_independent_signoff',
            'formal_gate_passed': False,
            'contract_issued': False,
            'explicit_blockers': list(_EXPECTED_C7_BLOCKERS),
            'external_handoff_attached': bound_handoff is not None,
        },
        'application_dependency_lock_gate': adl_checklist,
    }

    body = {
        'format': GATE_SUBMISSION_FORMAT,
        'blueprint_revision': lock_baseline['blueprint_revision'],
        'blueprint_digest': lock_baseline['blueprint_digest'],
        'manifest_digest': lock_baseline['manifest_digest'],
        'dependency_lock_baseline': {
            'lock_baseline_digest': lock_baseline['lock_baseline_digest'],
            'pyproject_sha256': lock_baseline['pyproject_sha256'],
            'lock_file_sha256': lock_baseline['lock_file_sha256'],
            'runtime_dependency_count': lock_baseline['runtime_dependency_count'],
            'locked_wheel_count': lock_baseline['locked_wheel_count'],
        },
        'runtime_candidate_lock': {
            'runtime_lock_sha256': runtime_lock_summary['runtime_lock_sha256'],
            'runtime_lock_summary_digest': runtime_lock_summary['runtime_lock_summary_digest'],
            'stack_option': runtime_lock_summary['stack_option'],
            'target_python': runtime_lock_summary['target_python'],
            'target_platforms': runtime_lock_summary['target_platforms'],
            'direct_package_count': runtime_lock_summary['direct_package_count'],
            'total_package_count': runtime_lock_summary['total_package_count'],
            'lock_status': runtime_lock_summary['lock_status'],
        },
        'external_target_env_handoff': bound_handoff,
        'external_a2_docker_evidence': bound_a2_docker,
        'signoff_checklist': signoff_checklist,
        'maturity': _honest_maturity(),
    }
    if bound_a3_container is not None:
        body['external_a3_container_evidence'] = bound_a3_container
    return dict(body, submission_bundle_digest=_canonical_digest(body))


def verify_gate_submission_bundle(bundle: dict) -> dict:
    """Offline fail-closed verification of a C7 & ApplicationDependencyLockGate submission bundle."""
    _require(type(bundle) is dict, 'submission-bundle-shape')
    declared_digest = bundle.get('submission_bundle_digest')
    _require(
        type(declared_digest) is str and _SHA256_RE.fullmatch(declared_digest) is not None,
        'submission-bundle-digest-format',
    )
    body = {k: v for k, v in bundle.items() if k != 'submission_bundle_digest'}
    a3_attached = 'external_a3_container_evidence' in body
    expected_keys = _SUBMISSION_BODY_KEYS | ({'external_a3_container_evidence'} if a3_attached else set())
    _require(set(body.keys()) == expected_keys, 'submission-bundle-keys')
    _require(body['format'] == GATE_SUBMISSION_FORMAT, 'submission-bundle-format')
    _require(type(body['blueprint_revision']) is str and bool(body['blueprint_revision']), 'submission-bundle-blueprint')
    for dig_key in ('blueprint_digest', 'manifest_digest'):
        val = body[dig_key]
        _require(type(val) is str and _SHA256_RE.fullmatch(val) is not None, f'submission-bundle-{dig_key}')

    dlb = body['dependency_lock_baseline']
    _require(type(dlb) is dict, 'submission-bundle-dlb-shape')
    _require(
        type(dlb.get('runtime_dependency_count')) is int and dlb['runtime_dependency_count'] == 0,
        'submission-bundle-unlocked-runtime-deps',
    )
    _require(
        type(dlb.get('locked_wheel_count')) is int and dlb['locked_wheel_count'] > 0,
        'submission-bundle-wheel-count',
    )
    for k in ('lock_baseline_digest', 'pyproject_sha256', 'lock_file_sha256'):
        _require(type(dlb.get(k)) is str and _SHA256_RE.fullmatch(dlb[k]) is not None, f'submission-bundle-dlb-{k}')

    rcl = body['runtime_candidate_lock']
    _require(type(rcl) is dict, 'submission-bundle-rcl-shape')
    _require(rcl.get('lock_status') == 'candidate_locked_pending_gate', 'submission-bundle-rcl-status')
    for k in ('runtime_lock_sha256', 'runtime_lock_summary_digest'):
        _require(type(rcl.get(k)) is str and _SHA256_RE.fullmatch(rcl[k]) is not None, f'submission-bundle-rcl-{k}')

    handoff = body['external_target_env_handoff']
    if handoff is not None:
        _require(
            type(handoff) is dict
            and handoff.get('verified') is True
            and type(handoff.get('handoff_packet_digest')) is str
            and _SHA256_RE.fullmatch(handoff['handoff_packet_digest']) is not None,
            'submission-bundle-handoff-invalid',
        )

    a2_doc = body['external_a2_docker_evidence']
    if a2_doc is not None:
        _require(type(a2_doc) is dict, 'submission-bundle-a2-docker-shape')
        declared_a2_dig = a2_doc.get('a2_docker_report_digest')
        raw_a2 = {k: v for k, v in a2_doc.items() if k != 'a2_docker_report_digest'}
        rechecked = _validate_a2_docker_report(raw_a2)
        _require(declared_a2_dig == rechecked['a2_docker_report_digest'], 'submission-bundle-a2-docker-digest-tampered')

    a3_doc = body.get('external_a3_container_evidence') if a3_attached else None
    if a3_attached:
        _validate_a3_container_report(a3_doc)

    checklist = body['signoff_checklist']
    _require(type(checklist) is dict and set(checklist.keys()) == {'c7_contract_artifact_gate', 'application_dependency_lock_gate'}, 'submission-bundle-checklist-keys')
    c7 = checklist['c7_contract_artifact_gate']
    adl = checklist['application_dependency_lock_gate']
    _require(
        type(c7) is dict
        and c7.get('status') == 'pending_independent_signoff'
        and c7.get('formal_gate_passed') is False
        and c7.get('contract_issued') is False
        and c7.get('explicit_blockers') == list(_EXPECTED_C7_BLOCKERS)
        and c7.get('external_handoff_attached') is (handoff is not None),
        'submission-bundle-c7-checklist-violation',
    )
    adl_a3_ok = (
        type(adl) is dict
        and (
            adl.get('external_a3_container_attached') is True
            if a3_attached
            else 'external_a3_container_attached' not in adl
        )
    )
    _require(
        type(adl) is dict
        and adl.get('status') == 'pending_independent_signoff'
        and adl.get('application_dependency_lock_passed') is False
        and adl.get('external_a2_docker_attached') is (a2_doc is not None)
        and adl_a3_ok,
        'submission-bundle-adl-checklist-violation',
    )

    expected_maturity = _honest_maturity()
    actual_maturity = body['maturity']
    _require(
        type(actual_maturity) is dict
        and set(actual_maturity.keys()) == set(expected_maturity.keys())
        and all(type(actual_maturity[k]) is type(v) and actual_maturity[k] == v for k, v in expected_maturity.items()),
        'submission-bundle-maturity-violation',
    )

    expected_digest = _canonical_digest(body)
    _require(declared_digest == expected_digest, 'submission-bundle-digest-tampered')

    res = {
        'verified': True,
        'submission_bundle_digest': declared_digest,
        'manifest_digest': body['manifest_digest'],
        'external_handoff_attached': handoff is not None,
        'external_a2_docker_attached': a2_doc is not None,
        'maturity': actual_maturity,
    }
    if a3_attached:
        res['external_a3_container_attached'] = True
    return res
