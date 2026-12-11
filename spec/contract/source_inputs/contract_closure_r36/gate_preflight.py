"""Fail-closed C7 ContractArtifactGate preflight evaluator bridging C5 manifest and C6 conformance."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from .closure_manifest import DIGEST_RE, verify_closure_manifest
from .conformance_runner import verify_conformance_bundle


PREFLIGHT_FORMAT = 'r36-c7-contract-artifact-gate-preflight-v1'
ORIGINAL_OPEN_PARENTS = 8600
R36_UNEXECUTED_NEW_REQUIREMENTS = 49

PREFLIGHT_TOP_KEYS = frozenset((
    'format',
    'manifest_digest',
    'conformance_bundle_digest',
    'blueprint_revision',
    'blueprint_digest',
    'package_count',
    'passed_packages',
    'failed_packages',
    'blocked_packages',
    'total_tests_run',
    'pending_c4_migrations',
    'open_original_parents',
    'unexecuted_r36_requirements',
    'conformance_overall_status',
    'blockers',
    'blocker_count',
    'ready_for_formal_gate',
    'formal_gate_passed',
    'contract_issued',
))


@dataclass(frozen=True)
class GatePreflightVerificationResult:
    state: str
    reason: str
    preflight_digest: str
    manifest_digest: str
    conformance_bundle_digest: str
    blocker_count: int
    ready_for_formal_gate: bool
    formal_gate_passed: bool = field(default=False, init=False)
    contract_issued: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _compute_blockers(manifest: dict, conformance_bundle: dict) -> list:
    blockers = []
    pending_c4 = manifest['c4_migration_summary']['pending_c4_r36_migration']
    if pending_c4 > 0:
        blockers.append(f'pending_c4_migrations:{pending_c4}')
    if not conformance_bundle['full_closure']:
        blockers.append('conformance_not_full_closure')
    if conformance_bundle['failed_packages'] > 0:
        blockers.append(f"conformance_failed_packages:{conformance_bundle['failed_packages']}")
    if conformance_bundle['blocked_packages'] > 0:
        blockers.append(f"conformance_blocked_host_dependencies:{conformance_bundle['blocked_packages']}")
    if ORIGINAL_OPEN_PARENTS > 0:
        blockers.append(f'original_parents_open:{ORIGINAL_OPEN_PARENTS}')
    if R36_UNEXECUTED_NEW_REQUIREMENTS > 0:
        blockers.append(f'r36_new_architecture_requirements_unexecuted:{R36_UNEXECUTED_NEW_REQUIREMENTS}')
    blockers.append('target_environment_evidence_missing')
    return sorted(set(blockers))


def evaluate_gate_preflight(root, manifest: dict, conformance_bundle: dict) -> dict:
    """Evaluate C7 ContractArtifactGate preflight readiness from verified C5 and C6 artifacts."""
    root_path = Path(root).resolve(strict=True)
    m_res = verify_closure_manifest(root_path, manifest)
    c_res = verify_conformance_bundle(root_path, conformance_bundle)

    _require(c_res.manifest_digest == m_res.manifest_digest, 'preflight-manifest-mismatch')
    _require(
        conformance_bundle['blueprint_revision'] == manifest['blueprint']['revision']
        and conformance_bundle['blueprint_digest'] == manifest['blueprint']['digest'],
        'preflight-blueprint-mismatch',
    )

    blockers = _compute_blockers(manifest, conformance_bundle)
    body = {
        'format': PREFLIGHT_FORMAT,
        'manifest_digest': m_res.manifest_digest,
        'conformance_bundle_digest': c_res.bundle_digest,
        'blueprint_revision': manifest['blueprint']['revision'],
        'blueprint_digest': manifest['blueprint']['digest'],
        'package_count': conformance_bundle['package_count'],
        'passed_packages': conformance_bundle['passed_packages'],
        'failed_packages': conformance_bundle['failed_packages'],
        'blocked_packages': conformance_bundle['blocked_packages'],
        'total_tests_run': conformance_bundle['total_tests_run'],
        'pending_c4_migrations': manifest['c4_migration_summary']['pending_c4_r36_migration'],
        'open_original_parents': ORIGINAL_OPEN_PARENTS,
        'unexecuted_r36_requirements': R36_UNEXECUTED_NEW_REQUIREMENTS,
        'conformance_overall_status': conformance_bundle['overall_status'],
        'blockers': blockers,
        'blocker_count': len(blockers),
        'ready_for_formal_gate': len(blockers) == 0,
        'formal_gate_passed': False,
        'contract_issued': False,
    }
    return dict(body, preflight_digest=sha256_digest(canonical_json(body)))


def verify_preflight_report(
    root,
    manifest: dict,
    conformance_bundle: dict,
    report: dict,
) -> GatePreflightVerificationResult:
    """Fail-closed verification of a C7 preflight report against live C5 manifest and C6 bundle."""
    _require(type(report) is dict, 'preflight-report-shape')
    declared_digest = report.get('preflight_digest')
    _require(
        type(declared_digest) is str and DIGEST_RE.fullmatch(declared_digest) is not None,
        'preflight-report-digest',
    )
    body = {k: v for k, v in report.items() if k != 'preflight_digest'}
    _require(set(body.keys()) == PREFLIGHT_TOP_KEYS, 'preflight-report-shape')
    _require(body['format'] == PREFLIGHT_FORMAT, 'preflight-report-format')
    _require(
        body['formal_gate_passed'] is False and body['contract_issued'] is False,
        'preflight-maturity-violation',
    )
    _require(type(body['ready_for_formal_gate']) is bool, 'preflight-ready-type')
    for str_field in (
        'manifest_digest',
        'conformance_bundle_digest',
        'blueprint_revision',
        'blueprint_digest',
        'conformance_overall_status',
    ):
        _require(type(body[str_field]) is str and bool(body[str_field]), 'preflight-report-shape')
    _require(
        type(body['blockers']) is list and all(type(item) is str and bool(item) for item in body['blockers']),
        'preflight-report-shape',
    )
    for int_field in (
        'package_count',
        'passed_packages',
        'failed_packages',
        'blocked_packages',
        'total_tests_run',
        'pending_c4_migrations',
        'open_original_parents',
        'unexecuted_r36_requirements',
        'blocker_count',
    ):
        _require(type(body[int_field]) is int and body[int_field] >= 0, 'preflight-count-type')
    _require(sha256_digest(canonical_json(body)) == declared_digest, 'preflight-report-digest')

    expected = evaluate_gate_preflight(root, manifest, conformance_bundle)
    _require(body['manifest_digest'] == expected['manifest_digest'], 'preflight-manifest-mismatch')
    _require(
        body['conformance_bundle_digest'] == expected['conformance_bundle_digest'],
        'preflight-bundle-mismatch',
    )
    _require(
        body['blockers'] == expected['blockers']
        and body['blocker_count'] == expected['blocker_count']
        and body['ready_for_formal_gate'] is expected['ready_for_formal_gate'],
        'preflight-blockers-mismatch',
    )
    _require(body == {k: v for k, v in expected.items() if k != 'preflight_digest'}, 'preflight-content-mismatch')

    return GatePreflightVerificationResult(
        state='verified',
        reason='preflight-verified',
        preflight_digest=declared_digest,
        manifest_digest=body['manifest_digest'],
        conformance_bundle_digest=body['conformance_bundle_digest'],
        blocker_count=body['blocker_count'],
        ready_for_formal_gate=body['ready_for_formal_gate'],
    )
