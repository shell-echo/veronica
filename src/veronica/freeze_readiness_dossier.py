"""r36 8-Gate Formal Signoff Readiness Dossier builder & offline verifier (CT728).

Pure Python 3.9+ standard library, zero third-party dependencies, zero test imports.
Cryptographically binds in a single tamper-evident `veronica-r36-freeze-readiness-dossier-v1`:
  1. Immutable non-circular `KernelBaselineRevision` (`verify_kernel_baseline_revision`).
  2. Verified summaries of all 3 post-integration candidate Gate evidence bundles
     (`SecurityGate`, `ReliabilityGate`, `CompatibilityEvolutionGate`) bound to the exact
     same `kernel_baseline_digest`.
  3. Ordered 8+1 Gate external signoff matrix (`ALL_KERNEL_FREEZE_CHAIN_GATES`), mapping
     each gate's `subject_branch`, `required_predecessors`, `bound_subject_digest`,
     `local_candidate_evidence_digest`, and explicit `formal_gate_status = "not_issued"`.

Honesty boundary (r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`):
  This dossier is a reproducible candidate readiness package for independent Gate
  authorities. It NEVER issues formal GateResults, KernelFreezeGate approval, public
  activation, or production traffic authorization (`prototype_only: true`,
  `formal_kernel_freeze_passed: false`, `public_activation_created: false`,
  `production_approved: false`, and all 8 subject maturity flags preserved unchanged).
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from veronica.gate_evidence_verifiers import (
    GATE_EVIDENCE_FORMAT,
    SUPPORTED_EVIDENCE_GATES,
    _canonical_digest,
    run_compatibility_gate_evidence,
    run_reliability_gate_evidence,
    run_security_gate_evidence,
    verify_gate_evidence_bundle,
)
from veronica.kernel_freeze_chain import (
    ALL_KERNEL_FREEZE_CHAIN_GATES,
    GATE_REQUIRED_PREDECESSORS,
    GATE_SUBJECT_BRANCHES,
    _expected_bound_subject_digest,
    _honest_maturity,
    build_kernel_baseline_revision,
    verify_kernel_baseline_revision,
)


FREEZE_READINESS_DOSSIER_FORMAT = 'veronica-r36-freeze-readiness-dossier-v1'
_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}\Z')

_DOSSIER_BODY_KEYS = frozenset((
    'format',
    'kernel_baseline',
    'candidate_gate_evidences',
    'eight_predecessor_gates_matrix',
    'candidate_evidence_gate_count',
    'total_candidate_checks',
    'passed_candidate_checks',
    'all_candidate_evidence_passed',
    'prototype_only',
    'formal_kernel_freeze_passed',
    'public_activation_created',
    'production_approved',
    'maturity',
))

_CANDIDATE_SUMMARY_KEYS = frozenset((
    'format',
    'gate_name',
    'kernel_baseline_digest',
    'check_count',
    'passed_count',
    'failed_count',
    'all_checks_passed',
    'evidence_digest',
    'prototype_only',
    'formal_gate_passed',
))

_MATRIX_ENTRY_KEYS = frozenset((
    'gate_name',
    'subject_branch',
    'required_predecessors',
    'bound_subject_digest',
    'local_candidate_evidence_digest',
    'formal_gate_status',
    'requires_independent_external_signoff',
))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _summarize_verified_evidence(bundle: Any, expected_gate: str, kernel_baseline_digest: str) -> Dict[str, Any]:
    ver = verify_gate_evidence_bundle(bundle, expected_gate_name=expected_gate)
    _require(
        ver['kernel_baseline_digest'] == kernel_baseline_digest,
        f'freeze-dossier-evidence-baseline-mismatch:{expected_gate}',
    )
    return {
        'format': GATE_EVIDENCE_FORMAT,
        'gate_name': expected_gate,
        'kernel_baseline_digest': kernel_baseline_digest,
        'check_count': ver['check_count'],
        'passed_count': ver['passed_count'],
        'failed_count': ver['failed_count'],
        'all_checks_passed': ver['all_checks_passed'],
        'evidence_digest': ver['evidence_digest'],
        'prototype_only': True,
        'formal_gate_passed': False,
    }


def build_freeze_readiness_dossier(
    repo_root: Path,
    *,
    security_evidence: Optional[dict] = None,
    reliability_evidence: Optional[dict] = None,
    compatibility_evidence: Optional[dict] = None,
) -> dict:
    """Build a tamper-evident `veronica-r36-freeze-readiness-dossier-v1` bound to `KernelBaselineRevision`."""
    resolved_root = Path(repo_root).resolve(strict=True)
    kernel_baseline = build_kernel_baseline_revision(resolved_root)
    verify_kernel_baseline_revision(kernel_baseline)
    kb_digest = kernel_baseline['kernel_baseline_digest']

    raw_map: Tuple[Tuple[str, Optional[dict], Any], ...] = (
        ('SecurityGate', security_evidence, run_security_gate_evidence),
        ('ReliabilityGate', reliability_evidence, run_reliability_gate_evidence),
        ('CompatibilityEvolutionGate', compatibility_evidence, run_compatibility_gate_evidence),
    )
    candidate_evidences: Dict[str, Dict[str, Any]] = {}
    for gate_name, supplied, runner in raw_map:
        raw_doc = supplied if supplied is not None else runner(resolved_root)
        candidate_evidences[gate_name] = _summarize_verified_evidence(raw_doc, gate_name, kb_digest)

    matrix: List[Dict[str, Any]] = []
    for gate_name in ALL_KERNEL_FREEZE_CHAIN_GATES:
        local_digest = (
            candidate_evidences[gate_name]['evidence_digest']
            if gate_name in candidate_evidences
            else None
        )
        matrix.append({
            'gate_name': gate_name,
            'subject_branch': GATE_SUBJECT_BRANCHES[gate_name],
            'required_predecessors': list(GATE_REQUIRED_PREDECESSORS[gate_name]),
            'bound_subject_digest': _expected_bound_subject_digest(kernel_baseline, gate_name),
            'local_candidate_evidence_digest': local_digest,
            'formal_gate_status': 'not_issued',
            'requires_independent_external_signoff': True,
        })

    total_checks = sum(candidate_evidences[g]['check_count'] for g in SUPPORTED_EVIDENCE_GATES)
    passed_checks = sum(candidate_evidences[g]['passed_count'] for g in SUPPORTED_EVIDENCE_GATES)
    all_passed = all(candidate_evidences[g]['all_checks_passed'] is True for g in SUPPORTED_EVIDENCE_GATES)

    body = {
        'format': FREEZE_READINESS_DOSSIER_FORMAT,
        'kernel_baseline': kernel_baseline,
        'candidate_gate_evidences': candidate_evidences,
        'eight_predecessor_gates_matrix': matrix,
        'candidate_evidence_gate_count': len(SUPPORTED_EVIDENCE_GATES),
        'total_candidate_checks': total_checks,
        'passed_candidate_checks': passed_checks,
        'all_candidate_evidence_passed': all_passed,
        'prototype_only': True,
        'formal_kernel_freeze_passed': False,
        'public_activation_created': False,
        'production_approved': False,
        'maturity': _honest_maturity(),
    }
    return {**body, 'freeze_readiness_dossier_digest': _canonical_digest(body)}


def verify_freeze_readiness_dossier(dossier: Any) -> dict:
    """Offline fail-closed verification of a `veronica-r36-freeze-readiness-dossier-v1` document."""
    _require(type(dossier) is dict, 'freeze-dossier-must-be-object')
    _require('freeze_readiness_dossier_digest' in dossier, 'freeze-dossier-missing-digest')
    claimed = dossier['freeze_readiness_dossier_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'freeze-dossier-invalid-digest-format')

    body = {k: v for k, v in dossier.items() if k != 'freeze_readiness_dossier_digest'}
    _require(set(body.keys()) == _DOSSIER_BODY_KEYS, 'freeze-dossier-unexpected-or-missing-keys')
    _require(
        type(body['format']) is str and body['format'] == FREEZE_READINESS_DOSSIER_FORMAT,
        'freeze-dossier-format-mismatch',
    )

    kb = body['kernel_baseline']
    kb_ver = verify_kernel_baseline_revision(kb)
    kb_digest = kb_ver['kernel_baseline_digest']

    ev_map = body['candidate_gate_evidences']
    _require(
        type(ev_map) is dict and set(ev_map.keys()) == set(SUPPORTED_EVIDENCE_GATES),
        'freeze-dossier-candidate-evidences-keys-invalid',
    )
    calc_total = 0
    calc_passed = 0
    calc_all_passed = True
    seen_ev_digests = set()
    for gate_name in SUPPORTED_EVIDENCE_GATES:
        summary = ev_map[gate_name]
        _require(
            type(summary) is dict and set(summary.keys()) == _CANDIDATE_SUMMARY_KEYS,
            f'freeze-dossier-summary-keys-invalid:{gate_name}',
        )
        _require(
            type(summary['format']) is str and summary['format'] == GATE_EVIDENCE_FORMAT,
            f'freeze-dossier-summary-format-invalid:{gate_name}',
        )
        _require(
            type(summary['gate_name']) is str and summary['gate_name'] == gate_name,
            f'freeze-dossier-summary-gate-mismatch:{gate_name}',
        )
        _require(
            type(summary['kernel_baseline_digest']) is str and summary['kernel_baseline_digest'] == kb_digest,
            f'freeze-dossier-summary-baseline-mismatch:{gate_name}',
        )
        ev_digest = summary['evidence_digest']
        _require(
            type(ev_digest) is str and _SHA256_RE.fullmatch(ev_digest) is not None,
            f'freeze-dossier-summary-digest-invalid:{gate_name}',
        )
        _require(ev_digest != kb_digest, f'freeze-dossier-summary-digest-self-cycle:{gate_name}')
        _require(ev_digest not in seen_ev_digests, f'freeze-dossier-duplicate-evidence-digest:{gate_name}')
        seen_ev_digests.add(ev_digest)
        cnt = summary['check_count']
        pcnt = summary['passed_count']
        fcnt = summary['failed_count']
        _require(type(cnt) is int and cnt > 0, f'freeze-dossier-summary-check-count-invalid:{gate_name}')
        _require(type(pcnt) is int and 0 <= pcnt <= cnt, f'freeze-dossier-summary-passed-count-invalid:{gate_name}')
        _require(type(fcnt) is int and fcnt == cnt - pcnt, f'freeze-dossier-summary-failed-count-invalid:{gate_name}')
        _require(
            type(summary['all_checks_passed']) is bool and summary['all_checks_passed'] == (fcnt == 0),
            f'freeze-dossier-summary-all-passed-mismatch:{gate_name}',
        )
        _require(summary['prototype_only'] is True, f'freeze-dossier-summary-prototype-only:{gate_name}')
        _require(summary['formal_gate_passed'] is False, f'freeze-dossier-summary-formal-gate:{gate_name}')
        calc_total += cnt
        calc_passed += pcnt
        if not summary['all_checks_passed']:
            calc_all_passed = False

    matrix = body['eight_predecessor_gates_matrix']
    _require(
        type(matrix) is list and len(matrix) == len(ALL_KERNEL_FREEZE_CHAIN_GATES),
        'freeze-dossier-matrix-length-invalid',
    )
    for idx, expected_gate in enumerate(ALL_KERNEL_FREEZE_CHAIN_GATES):
        row = matrix[idx]
        _require(
            type(row) is dict and set(row.keys()) == _MATRIX_ENTRY_KEYS,
            f'freeze-dossier-matrix-keys-invalid:{expected_gate}',
        )
        _require(
            type(row['gate_name']) is str and row['gate_name'] == expected_gate,
            f'freeze-dossier-matrix-order-invalid:{expected_gate}',
        )
        _require(
            type(row['subject_branch']) is str and row['subject_branch'] == GATE_SUBJECT_BRANCHES[expected_gate],
            f'freeze-dossier-matrix-branch-invalid:{expected_gate}',
        )
        preds = row['required_predecessors']
        expected_preds = list(GATE_REQUIRED_PREDECESSORS[expected_gate])
        _require(
            type(preds) is list and all(type(p) is str for p in preds) and preds == expected_preds,
            f'freeze-dossier-matrix-predecessors-invalid:{expected_gate}',
        )
        expected_bound = _expected_bound_subject_digest(kb, expected_gate)
        if expected_bound is None:
            _require(row['bound_subject_digest'] is None, f'freeze-dossier-matrix-bound-digest-invalid:{expected_gate}')
        else:
            _require(
                type(row['bound_subject_digest']) is str and row['bound_subject_digest'] == expected_bound,
                f'freeze-dossier-matrix-bound-digest-invalid:{expected_gate}',
            )
        if expected_gate in ev_map:
            expected_local = ev_map[expected_gate]['evidence_digest']
            _require(
                type(row['local_candidate_evidence_digest']) is str
                and row['local_candidate_evidence_digest'] == expected_local,
                f'freeze-dossier-matrix-local-evidence-mismatch:{expected_gate}',
            )
        else:
            _require(
                row['local_candidate_evidence_digest'] is None,
                f'freeze-dossier-matrix-unexpected-local-evidence:{expected_gate}',
            )
        _require(
            type(row['formal_gate_status']) is str and row['formal_gate_status'] == 'not_issued',
            f'freeze-dossier-matrix-formal-status-invalid:{expected_gate}',
        )
        _require(
            row['requires_independent_external_signoff'] is True,
            f'freeze-dossier-matrix-signoff-flag-invalid:{expected_gate}',
        )

    _require(
        type(body['candidate_evidence_gate_count']) is int
        and body['candidate_evidence_gate_count'] == len(SUPPORTED_EVIDENCE_GATES),
        'freeze-dossier-gate-count-mismatch',
    )
    _require(
        type(body['total_candidate_checks']) is int and body['total_candidate_checks'] == calc_total,
        'freeze-dossier-total-checks-mismatch',
    )
    _require(
        type(body['passed_candidate_checks']) is int and body['passed_candidate_checks'] == calc_passed,
        'freeze-dossier-passed-checks-mismatch',
    )
    _require(
        type(body['all_candidate_evidence_passed']) is bool
        and body['all_candidate_evidence_passed'] == calc_all_passed,
        'freeze-dossier-all-passed-mismatch',
    )
    _require(body['prototype_only'] is True, 'freeze-dossier-prototype-only-must-be-true')
    _require(body['formal_kernel_freeze_passed'] is False, 'freeze-dossier-formal-freeze-must-be-false')
    _require(body['public_activation_created'] is False, 'freeze-dossier-public-activation-must-be-false')
    _require(body['production_approved'] is False, 'freeze-dossier-production-approved-must-be-false')

    mat = body['maturity']
    expected_mat = _honest_maturity()
    _require(type(mat) is dict and set(mat.keys()) == set(expected_mat.keys()), 'freeze-dossier-maturity-keys-invalid')
    for mk, mv in expected_mat.items():
        _require(type(mat[mk]) is type(mv) and mat[mk] == mv, f'freeze-dossier-maturity-mismatch:{mk}')

    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'freeze-dossier-digest-tampered')
    return {
        'verified': True,
        'format': FREEZE_READINESS_DOSSIER_FORMAT,
        'kernel_baseline_digest': kb_digest,
        'candidate_evidence_gate_count': len(SUPPORTED_EVIDENCE_GATES),
        'total_candidate_checks': calc_total,
        'passed_candidate_checks': calc_passed,
        'all_candidate_evidence_passed': calc_all_passed,
        'freeze_readiness_dossier_digest': claimed,
        'prototype_only': True,
        'formal_kernel_freeze_passed': False,
        'public_activation_created': False,
        'production_approved': False,
    }
