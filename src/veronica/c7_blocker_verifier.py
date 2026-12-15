"""Fail-closed C7 ContractArtifactGate 3-blocker machine readiness verifier (CT689).

Audits the 3 explicit C7 blockers into a tamper-evident dossier for independent Gate reviewers:
  - B1 (`original_parents_open:8600`): parses `r36_parent_disposition_inventory.csv`
    (13 tables, 8,600/8,600 unique parents with `r36_named_rows == original_rows`,
    `no_named_disposition_rows == 0`, `c3_status == 'open_not_reclassified'`) and binds
    live C5 `manifest_digest` (31 canonical packages).
  - B2 (`r36_new_architecture_requirements_unexecuted:49`): invokes
    `parse_r36_49_requirements_map(repo_root)` verifying all 49 requirements, mapped path refs,
    and honest `all_formal_status_not_executed == True`.
  - B3 (`target_environment_evidence_missing`): optionally binds and fail-closed verifies an
    external target-environment `handoff_packet` against live C5 `manifest_digest` & `blueprint_digest`.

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

    source_inputs = (repo_root / 'spec' / 'contract' / 'source_inputs').resolve()
    if str(source_inputs) not in sys.path:
        sys.path.insert(0, str(source_inputs))
    from contract_closure_r36.closure_manifest import build_closure_manifest

    return build_closure_manifest(repo_root)


def _audit_b1_original_parents(repo_root: Path) -> dict:
    inv_path = repo_root / 'plans' / 'contract_foundation' / 'traceability' / 'r36_parent_disposition_inventory.csv'
    _require(inv_path.is_file() and not inv_path.is_symlink(), 'c7-b1-inventory-missing')
    tables = []
    total_original = 0
    total_r36_named = 0
    total_unmapped = 0
    all_c3_open = True
    with inv_path.open('r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            orig = int(row['original_rows'])
            named = int(row['r36_named_rows'])
            unmapped = int(row['no_named_disposition_rows'])
            c3_st = row['c3_status'].strip()
            total_original += orig
            total_r36_named += named
            total_unmapped += unmapped
            if c3_st != 'open_not_reclassified':
                all_c3_open = False
            tables.append({
                'original_table': row['original_table'].strip(),
                'original_rows': orig,
                'r36_named_rows': named,
                'no_named_disposition_rows': unmapped,
                'c3_status': c3_st,
            })
    _require(len(tables) == 13, 'c7-b1-table-count-invalid')
    _require(total_original == 8600, 'c7-b1-parent-count-invalid')
    _require(total_r36_named == 8600 and total_unmapped == 0, 'c7-b1-unmapped-parents')
    _require(all_c3_open, 'c7-b1-unexpected-c3-reclassification')
    return {
        'blocker_id': 'original_parents_open:8600',
        'inventory_sha256': _file_sha256(inv_path),
        'table_count': len(tables),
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
        b3 = {
            'blocker_id': 'target_environment_evidence_missing',
            'external_handoff_attached': True,
            'handoff_packet_digest': ver_hp['handoff_packet_digest'],
            'formal_status': 'not_executed',
            'ready_for_independent_c7_signoff': True,
        }
    else:
        b3 = {
            'blocker_id': 'target_environment_evidence_missing',
            'external_handoff_attached': False,
            'handoff_packet_digest': None,
            'formal_status': 'not_executed',
            'ready_for_independent_c7_signoff': False,
        }

    body = {
        'format': C7_BLOCKER_DOSSIER_FORMAT,
        'decision_sequence': 'G1-A+G2-A',
        'target_environment_scope': 'option-a2-readonly-container-linux-arm64-amd64',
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
    _require(type(body['blueprint_revision']) is str and bool(body['blueprint_revision']), 'c7-dossier-blueprint')
    for dk in ('blueprint_digest', 'manifest_digest'):
        _require(type(body[dk]) is str and _SHA256_RE.fullmatch(body[dk]) is not None, f'c7-dossier-{dk}')
    _require(type(body['canonical_package_count']) is int and body['canonical_package_count'] == 31, 'c7-dossier-pkg-count')

    b1 = body['blocker_b1_original_parents']
    _require(
        type(b1) is dict
        and b1.get('blocker_id') == 'original_parents_open:8600'
        and type(b1.get('inventory_sha256')) is str
        and _SHA256_RE.fullmatch(b1['inventory_sha256']) is not None
        and b1.get('table_count') == 13
        and b1.get('unique_parents_total') == 8600
        and b1.get('r36_named_parents_total') == 8600
        and b1.get('unmapped_parents_total') == 0
        and b1.get('formal_status') == 'open',
        'c7-dossier-b1-invalid',
    )

    b2 = body['blocker_b2_r36_49_requirements']
    _require(
        type(b2) is dict
        and b2.get('blocker_id') == 'r36_new_architecture_requirements_unexecuted:49'
        and type(b2.get('coverage_map_sha256')) is str
        and _SHA256_RE.fullmatch(b2['coverage_map_sha256']) is not None
        and b2.get('requirement_count') == 49
        and type(b2.get('total_mapped_path_refs')) is int
        and b2['total_mapped_path_refs'] > 0
        and b2.get('formal_status') == 'not_executed',
        'c7-dossier-b2-invalid',
    )

    b3 = body['blocker_b3_target_environment']
    _require(
        type(b3) is dict
        and b3.get('blocker_id') == 'target_environment_evidence_missing'
        and type(b3.get('external_handoff_attached')) is bool
        and b3.get('formal_status') == 'not_executed',
        'c7-dossier-b3-invalid',
    )
    if b3['external_handoff_attached']:
        _require(
            type(b3.get('handoff_packet_digest')) is str
            and _SHA256_RE.fullmatch(b3['handoff_packet_digest']) is not None
            and b3.get('ready_for_independent_c7_signoff') is True,
            'c7-dossier-b3-handoff-invalid',
        )
    else:
        _require(b3.get('handoff_packet_digest') is None, 'c7-dossier-b3-handoff-invalid')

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
        'all_three_blockers_ready_for_signoff': bool(
            b1.get('ready_for_independent_c7_signoff')
            and b2.get('ready_for_independent_c7_signoff')
            and b3.get('ready_for_independent_c7_signoff')
        ),
    }
