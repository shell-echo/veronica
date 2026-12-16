"""Fail-closed C7 ContractArtifactGate 3-blocker machine readiness verifier (CT689).

Audits the 3 explicit C7 blockers into a tamper-evident dossier for independent Gate reviewers:
  - B1 (`original_parents_open:8600`): parses `r36_parent_disposition_inventory.csv`
    (13 unique tables, 8,600/8,600 unique parents with per-row `r36_named_rows == original_rows`,
    `no_named_disposition_rows == 0`, `c3_status == 'open_not_reclassified'`) and binds
    live C5 `manifest_digest` (31 canonical packages).
  - B2 (`r36_new_architecture_requirements_unexecuted:49`): invokes
    `parse_r36_49_requirements_map(repo_root)` verifying all 49 requirements, mapped path refs,
    and honest `all_formal_status_not_executed == True`.
  - B3 (`target_environment_evidence_missing`): optionally binds and fail-closed verifies an
    external target-environment `handoff_packet` against live C5 `manifest_digest` & `blueprint_digest`,
    recording `target_env_evidence_attached` from `attached_runtime_evidence.target_env`.

Pure Python 3.9+ standard library, zero unlocked third-party deps, zero test-module imports.
Honesty boundary: auditing blocker readiness does NOT close C7 or issue a formal GateResult.
"""

from __future__ import annotations

import csv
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
from veronica.evidence_harness import parse_r36_49_requirements_map
from veronica.handoff_packet import verify_handoff_packet


C7_BLOCKER_DOSSIER_FORMAT = 'veronica-c7-blocker-closure-dossier-v1'
TARGET_ENV_SCOPE_A2 = 'option-a2-readonly-container-linux-arm64-amd64'
_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}$')
_DOSSIER_BODY_KEYS = frozenset((
    'format',
    'decision_sequence',
    'target_environment_scope',
    'blueprint_revision',
    'blueprint_digest',
    'manifest_digest',
    'canonical_package_count',
    'blocker_b1_original_parents',
    'blocker_b2_r36_49_requirements',
    'blocker_b3_target_environment',
    'maturity',
))
_B1_KEYS = frozenset((
    'blocker_id',
    'inventory_sha256',
    'table_count',
    'unique_parents_total',
    'r36_named_parents_total',
    'unmapped_parents_total',
    'formal_status',
    'ready_for_independent_c7_signoff',
))
_B2_KEYS = frozenset((
    'blocker_id',
    'coverage_map_sha256',
    'requirement_count',
    'total_mapped_path_refs',
    'unique_mapped_test_file_count',
    'formal_status',
    'ready_for_independent_c7_signoff',
))
_B3_KEYS = frozenset((
    'blocker_id',
    'external_handoff_attached',
    'target_env_evidence_attached',
    'handoff_packet_digest',
    'formal_status',
    'ready_for_independent_c7_signoff',
))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return 'sha256:' + h.hexdigest()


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


def _load_c5_manifest(repo_root: Path) -> dict:
    import sys

    source_inputs = str((repo_root / 'spec' / 'contract' / 'source_inputs').resolve())
    inserted = False
    if source_inputs not in sys.path:
        sys.path.insert(0, source_inputs)
        inserted = True
    try:
        from contract_closure_r36.closure_manifest import build_closure_manifest

        return build_closure_manifest(repo_root)
    finally:
        if inserted:
            try:
                sys.path.remove(source_inputs)
            except ValueError:
                pass


def _audit_b1_original_parents(repo_root: Path) -> dict:
    inv_path = repo_root / 'plans' / 'contract_foundation' / 'traceability' / 'r36_parent_disposition_inventory.csv'
    _require(inv_path.is_file() and not inv_path.is_symlink(), 'c7-b1-inventory-missing')
    seen_tables = set()
    total_original = 0
    total_r36_named = 0
    total_unmapped = 0
    with inv_path.open('r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tbl = row['original_table'].strip()
            _require(bool(tbl) and tbl not in seen_tables, 'c7-b1-duplicate-or-empty-table')
            seen_tables.add(tbl)
            orig = int(row['original_rows'])
            named = int(row['r36_named_rows'])
            unmapped = int(row['no_named_disposition_rows'])
            c3_st = row['c3_status'].strip()
            _require(orig > 0 and named == orig and unmapped == 0, 'c7-b1-row-invariant-failed')
            _require(c3_st == 'open_not_reclassified', 'c7-b1-unexpected-c3-reclassification')
            total_original += orig
            total_r36_named += named
            total_unmapped += unmapped
    _require(len(seen_tables) == 13, 'c7-b1-table-count-invalid')
    _require(total_original == 8600, 'c7-b1-parent-count-invalid')
    _require(total_r36_named == 8600 and total_unmapped == 0, 'c7-b1-unmapped-parents')
    return {
        'blocker_id': 'original_parents_open:8600',
        'inventory_sha256': _file_sha256(inv_path),
        'table_count': len(seen_tables),
        'unique_parents_total': total_original,
        'r36_named_parents_total': total_r36_named,
        'unmapped_parents_total': total_unmapped,
        'formal_status': 'open',
        'ready_for_independent_c7_signoff': True,
    }


def _audit_b2_r36_49_requirements(repo_root: Path) -> dict:
    cov_path = repo_root / 'plans' / 'contract_foundation' / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md'
    _require(cov_path.is_file() and not cov_path.is_symlink(), 'c7-b2-coverage-map-missing')
    parsed = parse_r36_49_requirements_map(repo_root)
    _require(parsed['requirement_count'] == 49, 'c7-b2-requirement-count-invalid')
    _require(parsed['all_formal_status_not_executed'] is True, 'c7-b2-formal-status-invalid')
    return {
        'blocker_id': 'r36_new_architecture_requirements_unexecuted:49',
        'coverage_map_sha256': _file_sha256(cov_path),
        'requirement_count': parsed['requirement_count'],
        'total_mapped_path_refs': parsed['total_mapped_path_refs'],
        'unique_mapped_test_file_count': parsed['unique_mapped_test_file_count'],
        'formal_status': 'not_executed',
        'ready_for_independent_c7_signoff': True,
    }


def collect_c7_blocker_closure_dossier(
    repo_root: Path,
    *,
    handoff_packet: Optional[dict] = None,
) -> dict:
    """Collect a tamper-evident C7 3-blocker closure readiness dossier (honest maturity)."""
    root = Path(repo_root).resolve()
    manifest = _load_c5_manifest(root)
    bp_rev = manifest['blueprint']['revision']
    bp_dig = manifest['blueprint']['digest']
    man_dig = manifest['manifest_digest']
    pkg_count = len(manifest['packages'])
    _require(pkg_count == 31, 'c7-canonical-package-count-invalid')

    b1 = _audit_b1_original_parents(root)
    b2 = _audit_b2_r36_49_requirements(root)

    if handoff_packet is not None:
        ver_hp = verify_handoff_packet(handoff_packet)
        _require(
            handoff_packet.get('contract_closure', {}).get('manifest_digest') == man_dig,
            'c7-b3-handoff-manifest-drift',
        )
        _require(
            handoff_packet.get('blueprint', {}).get('digest') == bp_dig,
            'c7-b3-handoff-blueprint-drift',
        )
        attached = handoff_packet.get('attached_runtime_evidence')
        target_env_present = isinstance(attached, dict) and attached.get('target_env') is not None
        b3 = {
            'blocker_id': 'target_environment_evidence_missing',
            'external_handoff_attached': True,
            'target_env_evidence_attached': target_env_present,
            'handoff_packet_digest': ver_hp['handoff_packet_digest'],
            'formal_status': 'not_executed',
            'ready_for_independent_c7_signoff': target_env_present,
        }
    else:
        b3 = {
            'blocker_id': 'target_environment_evidence_missing',
            'external_handoff_attached': False,
            'target_env_evidence_attached': False,
            'handoff_packet_digest': None,
            'formal_status': 'not_executed',
            'ready_for_independent_c7_signoff': False,
        }

    body = {
        'format': C7_BLOCKER_DOSSIER_FORMAT,
        'decision_sequence': 'G1-A+G2-A',
        'target_environment_scope': TARGET_ENV_SCOPE_A2,
        'blueprint_revision': bp_rev,
        'blueprint_digest': bp_dig,
        'manifest_digest': man_dig,
        'canonical_package_count': pkg_count,
        'blocker_b1_original_parents': b1,
        'blocker_b2_r36_49_requirements': b2,
        'blocker_b3_target_environment': b3,
        'maturity': _honest_maturity(),
    }
    return dict(body, c7_blocker_dossier_digest=_canonical_digest(body))


def verify_c7_blocker_closure_dossier(dossier: dict) -> dict:
    """Offline fail-closed verification of a serialized C7 blocker closure dossier."""
    _require(type(dossier) is dict, 'c7-dossier-shape')
    declared = dossier.get('c7_blocker_dossier_digest')
    _require(type(declared) is str and _SHA256_RE.fullmatch(declared) is not None, 'c7-dossier-digest-format')
    body = {k: v for k, v in dossier.items() if k != 'c7_blocker_dossier_digest'}
    _require(set(body.keys()) == _DOSSIER_BODY_KEYS, 'c7-dossier-keys')
    _require(body['format'] == C7_BLOCKER_DOSSIER_FORMAT, 'c7-dossier-format')
    _require(body['decision_sequence'] == 'G1-A+G2-A', 'c7-dossier-decision-sequence')
    _require(body['target_environment_scope'] == TARGET_ENV_SCOPE_A2, 'c7-dossier-target-scope')
    _require(type(body['blueprint_revision']) is str and bool(body['blueprint_revision']), 'c7-dossier-blueprint')
    for dk in ('blueprint_digest', 'manifest_digest'):
        _require(type(body[dk]) is str and _SHA256_RE.fullmatch(body[dk]) is not None, f'c7-dossier-{dk}')
    _require(type(body['canonical_package_count']) is int and body['canonical_package_count'] == 31, 'c7-dossier-pkg-count')

    b1 = body['blocker_b1_original_parents']
    _require(
        type(b1) is dict
        and set(b1.keys()) == _B1_KEYS
        and b1['blocker_id'] == 'original_parents_open:8600'
        and type(b1['inventory_sha256']) is str
        and _SHA256_RE.fullmatch(b1['inventory_sha256']) is not None
        and type(b1['table_count']) is int
        and b1['table_count'] == 13
        and type(b1['unique_parents_total']) is int
        and b1['unique_parents_total'] == 8600
        and type(b1['r36_named_parents_total']) is int
        and b1['r36_named_parents_total'] == 8600
        and type(b1['unmapped_parents_total']) is int
        and b1['unmapped_parents_total'] == 0
        and b1['formal_status'] == 'open'
        and b1['ready_for_independent_c7_signoff'] is True,
        'c7-dossier-b1-invalid',
    )

    b2 = body['blocker_b2_r36_49_requirements']
    _require(
        type(b2) is dict
        and set(b2.keys()) == _B2_KEYS
        and b2['blocker_id'] == 'r36_new_architecture_requirements_unexecuted:49'
        and type(b2['coverage_map_sha256']) is str
        and _SHA256_RE.fullmatch(b2['coverage_map_sha256']) is not None
        and type(b2['requirement_count']) is int
        and b2['requirement_count'] == 49
        and type(b2['total_mapped_path_refs']) is int
        and b2['total_mapped_path_refs'] > 0
        and type(b2['unique_mapped_test_file_count']) is int
        and b2['unique_mapped_test_file_count'] > 0
        and b2['formal_status'] == 'not_executed'
        and b2['ready_for_independent_c7_signoff'] is True,
        'c7-dossier-b2-invalid',
    )

    b3 = body['blocker_b3_target_environment']
    _require(
        type(b3) is dict
        and set(b3.keys()) == _B3_KEYS
        and b3['blocker_id'] == 'target_environment_evidence_missing'
        and type(b3['external_handoff_attached']) is bool
        and type(b3['target_env_evidence_attached']) is bool
        and type(b3['ready_for_independent_c7_signoff']) is bool
        and b3['formal_status'] == 'not_executed',
        'c7-dossier-b3-invalid',
    )
    if b3['external_handoff_attached']:
        _require(
            type(b3['handoff_packet_digest']) is str
            and _SHA256_RE.fullmatch(b3['handoff_packet_digest']) is not None
            and b3['ready_for_independent_c7_signoff'] is b3['target_env_evidence_attached'],
            'c7-dossier-b3-handoff-invalid',
        )
    else:
        _require(
            b3['handoff_packet_digest'] is None
            and b3['target_env_evidence_attached'] is False
            and b3['ready_for_independent_c7_signoff'] is False,
            'c7-dossier-b3-handoff-invalid',
        )

    expected_maturity = _honest_maturity()
    actual_maturity = body['maturity']
    _require(
        type(actual_maturity) is dict
        and set(actual_maturity.keys()) == set(expected_maturity.keys())
        and all(type(actual_maturity[k]) is type(v) and actual_maturity[k] == v for k, v in expected_maturity.items()),
        'c7-dossier-maturity-violation',
    )

    _require(_canonical_digest(body) == declared, 'c7-dossier-digest-tampered')
    return {
        'verified': True,
        'format': C7_BLOCKER_DOSSIER_FORMAT,
        'decision_sequence': body['decision_sequence'],
        'c7_blocker_dossier_digest': declared,
        'manifest_digest': body['manifest_digest'],
        'external_handoff_attached': b3['external_handoff_attached'],
        'target_env_evidence_attached': b3['target_env_evidence_attached'],
        'all_three_blockers_ready_for_signoff': bool(
            b1['ready_for_independent_c7_signoff']
            and b2['ready_for_independent_c7_signoff']
            and b3['ready_for_independent_c7_signoff']
        ),
    }
