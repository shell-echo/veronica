"""Pure-stdlib r36 non-circular KernelBaselineRevision & 8-Predecessor Gate-Chain Verifier (CT714).

Implements accepted r36 Blueprint (`11_ARCHITECTURE_ACCEPTANCE.md` & `12_EXTENSION_AND_KERNEL_FREEZE.md`):
  - `KernelBaselineRevision` (`veronica-r36-kernel-baseline-revision-v1`): immutable, lifecycle-neutral
    content subject binding C5 manifest, dependency locks (A2/A3), K8s contracts, explicit public-target
    declaration (`[]` for zero targets), explicit first-baseline rule, and honest 8-flag subject maturity.
    Enforces the non-circular subject/evidence rule: future GateResults or freeze decisions can NEVER be
    embedded inside the baseline subject digest.
  - External typed `GateResult` (`veronica-r36-gate-result-v1`) covering the closed 8-predecessor Kernel
    Freeze catalog + `KernelFreezeGate` in exact table order with directed dependency, exact subject,
    extension-target closure, non-revocation, required applicability, and validity-window checks.
  - `evaluate_kernel_freeze_chain()` & offline fail-closed `verify_kernel_freeze_chain_report()`:
    evaluates freeze eligibility while preserving `public_activation_created = False` and
    `production_approved = False` (freeze eligibility is NEVER public activation or production traffic grant).

Pure Python 3.9+ stdlib, zero unlocked third-party deps, zero test-module imports.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.container_verifier import validate_k8s_a3_deployment_contracts
from veronica.dependency_lock_verifier import (
    collect_dependency_lock_baseline,
    verify_runtime_candidate_lock,
)


KERNEL_BASELINE_FORMAT = 'veronica-r36-kernel-baseline-revision-v1'
GATE_RESULT_FORMAT = 'veronica-r36-gate-result-v1'
KERNEL_FREEZE_CHAIN_FORMAT = 'veronica-r36-kernel-freeze-chain-v1'

KERNEL_FREEZE_PREDECESSOR_GATES: Tuple[str, ...] = (
    'ContractArtifactGate',
    'ApplicationDependencyLockGate',
    'ApplicationBaselineGate',
    'PlatformIntegrationGate',
    'ExtensionFreezeGate',
    'ReliabilityGate',
    'SecurityGate',
    'CompatibilityEvolutionGate',
)
KERNEL_FREEZE_GATE_NAME = 'KernelFreezeGate'
ALL_KERNEL_FREEZE_CHAIN_GATES: Tuple[str, ...] = KERNEL_FREEZE_PREDECESSOR_GATES + (KERNEL_FREEZE_GATE_NAME,)

GATE_SUBJECT_BRANCHES: Dict[str, str] = {
    'ContractArtifactGate': 'ContractRevision',
    'ApplicationDependencyLockGate': 'ApplicationDependencyLockRevision',
    'ApplicationBaselineGate': 'ApplicationBaselineRevision',
    'PlatformIntegrationGate': 'PlatformIntegrationRevision',
    'ExtensionFreezeGate': 'ExtensionQualificationSubjectRevision',
    'ReliabilityGate': 'KernelBaselineRevision',
    'SecurityGate': 'KernelBaselineRevision',
    'CompatibilityEvolutionGate': 'KernelBaselineRevision',
    'KernelFreezeGate': 'KernelBaselineRevision',
}

GATE_REQUIRED_PREDECESSORS: Dict[str, Tuple[str, ...]] = {
    'ContractArtifactGate': (),
    'ApplicationDependencyLockGate': ('ContractArtifactGate',),
    'ApplicationBaselineGate': ('ContractArtifactGate', 'ApplicationDependencyLockGate'),
    'PlatformIntegrationGate': (
        'ContractArtifactGate',
        'ApplicationDependencyLockGate',
        'ApplicationBaselineGate',
    ),
    'ExtensionFreezeGate': ('ApplicationBaselineGate', 'PlatformIntegrationGate'),
    'ReliabilityGate': ('PlatformIntegrationGate',),
    'SecurityGate': ('PlatformIntegrationGate',),
    'CompatibilityEvolutionGate': ('PlatformIntegrationGate',),
    'KernelFreezeGate': KERNEL_FREEZE_PREDECESSOR_GATES,
}

DEFAULT_SUPPORTED_PLATFORMS: Tuple[str, ...] = ('darwin/arm64', 'linux/amd64', 'linux/arm64')

_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}\Z')
_UTC_ISO_RE = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z')
_TARGET_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z')
_PLATFORM_RE = re.compile(r'^[a-z0-9_]+/[a-z0-9_]+\Z')

_ALLOWED_APPLICABILITIES = frozenset(('required', 'not-applicable', 'unresolved'))
_ALLOWED_OUTCOMES = frozenset(('passed', 'failed', 'unresolved'))
_ALLOWED_EVAL_STATUSES = frozenset(('passed', 'missing', 'invalid', 'revoked', 'expired', 'failed', 'unresolved'))

_BASELINE_BODY_KEYS = frozenset((
    'format',
    'blueprint_revision',
    'blueprint_digest',
    'contract_manifest_digest',
    'canonical_package_count',
    'lock_baseline_digest',
    'runtime_lock_digests',
    'k8s_a3_contracts_digest',
    'public_extension_targets',
    'first_baseline_rule',
    'supported_predecessor_digests',
    'supported_platforms',
    'maturity',
))

_GATE_RESULT_BODY_KEYS = frozenset((
    'format',
    'gate_name',
    'subject_branch',
    'kernel_baseline_digest',
    'subject_digest',
    'applicability',
    'outcome',
    'revoked',
    'issuer_authority',
    'evidence_manifest_digest',
    'predecessor_result_digests',
    'public_extension_targets',
    'valid_from_utc',
    'valid_until_utc',
))

_CHAIN_EVAL_BODY_KEYS = frozenset((
    'format',
    'as_of_utc',
    'kernel_baseline',
    'gate_evaluations',
    'passed_predecessor_count',
    'missing_predecessor_gates',
    'failing_or_invalid_predecessor_gates',
    'all_eight_predecessors_passed',
    'kernel_freeze_gate_passed',
    'eligible_for_freeze_decision',
    'public_activation_created',
    'production_approved',
    'maturity',
))

_EVAL_ENTRY_KEYS = frozenset((
    'gate_name',
    'subject_branch',
    'status',
    'active_passed',
    'reason',
    'gate_result_digest',
))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _parse_utc_iso8601(ts: Any, label: str) -> datetime:
    _require(type(ts) is str and _UTC_ISO_RE.fullmatch(ts) is not None, f'{label}-format')
    try:
        dt = datetime.strptime(ts, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(f'{label}-invalid-calendar-time') from exc
    # Format with explicit 04d year padding instead of strftime('%Y'), which
    # omits leading zeros for years < 1000 on GNU glibc.
    _require(
        f'{dt.year:04d}-{dt.month:02d}-{dt.day:02d}T{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}Z' == ts,
        f'{label}-format',
    )
    return dt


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


def _validate_honest_maturity(actual: Any, prefix: str) -> None:
    expected = _honest_maturity()
    _require(
        type(actual) is dict
        and set(actual.keys()) == set(expected.keys())
        and all(type(actual[k]) is type(v) and actual[k] == v for k, v in expected.items()),
        f'{prefix}-maturity-violation',
    )


def _validate_sorted_unique_strings(val: Any, pattern: re.Pattern, reason: str, *, allow_empty: bool) -> List[str]:
    _require(type(val) is list, reason)
    if not allow_empty:
        _require(len(val) > 0, reason)
    for item in val:
        _require(type(item) is str and pattern.fullmatch(item) is not None, reason)
    _require(val == sorted(set(val)), reason)
    return list(val)


def _load_c5_manifest(repo_root: Path) -> dict:
    import sys

    source_inputs = (repo_root / 'spec' / 'contract' / 'source_inputs').resolve()
    _require(source_inputs.is_dir(), 'kernel-baseline-source-inputs-missing')
    si_str = str(source_inputs)
    added = False
    if si_str not in sys.path:
        sys.path.insert(0, si_str)
        added = True
    try:
        from contract_closure_r36.closure_manifest import build_closure_manifest

        return build_closure_manifest(repo_root)
    finally:
        if added and si_str in sys.path:
            sys.path.remove(si_str)


def _normalize_string_sequence(val: Any, pattern: re.Pattern, reason: str, *, allow_empty: bool) -> List[str]:
    _require(isinstance(val, (list, tuple)), reason)
    items = list(val)
    if not allow_empty:
        _require(len(items) > 0, reason)
    for item in items:
        _require(type(item) is str and pattern.fullmatch(item) is not None, reason)
    unique_sorted = sorted(set(items))
    _require(len(unique_sorted) == len(items), f'{reason}-duplicate')
    return unique_sorted


def build_kernel_baseline_revision(
    repo_root: Path,
    *,
    public_extension_targets: Sequence[str] = (),
    first_baseline_rule: bool = True,
    supported_predecessor_digests: Sequence[str] = (),
    supported_platforms: Sequence[str] = DEFAULT_SUPPORTED_PLATFORMS,
) -> dict:
    """Build an immutable, non-circular r36 `KernelBaselineRevision` from live repository inputs."""
    root = Path(repo_root).resolve(strict=True)
    _require(type(first_baseline_rule) is bool, 'kernel-baseline-first-rule-type')

    targets = _normalize_string_sequence(
        public_extension_targets, _TARGET_ID_RE, 'kernel-baseline-targets', allow_empty=True
    )
    preds = _normalize_string_sequence(
        supported_predecessor_digests, _SHA256_RE, 'kernel-baseline-predecessors', allow_empty=True
    )
    if first_baseline_rule:
        _require(len(preds) == 0, 'kernel-baseline-first-rule-forbids-predecessors')
    else:
        _require(len(preds) > 0, 'kernel-baseline-non-first-requires-predecessors')

    plats = _normalize_string_sequence(
        supported_platforms, _PLATFORM_RE, 'kernel-baseline-platforms', allow_empty=False
    )

    manifest = _load_c5_manifest(root)
    lock_baseline = collect_dependency_lock_baseline(root)
    a2_lock = verify_runtime_candidate_lock(root / 'tools' / 'runtime' / 'requirements.a2.lock.json')
    a3_lock = verify_runtime_candidate_lock(root / 'tools' / 'runtime' / 'requirements.a3.lock.json')
    k8s_report = validate_k8s_a3_deployment_contracts(root)

    body = {
        'format': KERNEL_BASELINE_FORMAT,
        'blueprint_revision': manifest['blueprint']['revision'],
        'blueprint_digest': manifest['blueprint']['digest'],
        'contract_manifest_digest': manifest['manifest_digest'],
        'canonical_package_count': len(manifest['packages']),
        'lock_baseline_digest': lock_baseline['lock_baseline_digest'],
        'runtime_lock_digests': {
            'A2': a2_lock['runtime_lock_summary_digest'],
            'A3': a3_lock['runtime_lock_summary_digest'],
        },
        'k8s_a3_contracts_digest': k8s_report['k8s_a3_contracts_digest'],
        'public_extension_targets': targets,
        'first_baseline_rule': first_baseline_rule,
        'supported_predecessor_digests': preds,
        'supported_platforms': plats,
        'maturity': _honest_maturity(),
    }
    baseline = dict(body, kernel_baseline_digest=_canonical_digest(body))
    verify_kernel_baseline_revision(baseline)
    return baseline


def verify_kernel_baseline_revision(baseline: Any) -> dict:
    """Offline fail-closed verification of an immutable non-circular `KernelBaselineRevision`."""
    _require(type(baseline) is dict, 'kernel-baseline-shape')
    declared_digest = baseline.get('kernel_baseline_digest')
    _require(
        type(declared_digest) is str and _SHA256_RE.fullmatch(declared_digest) is not None,
        'kernel-baseline-digest-format',
    )
    body = {k: v for k, v in baseline.items() if k != 'kernel_baseline_digest'}
    _require(set(body.keys()) == _BASELINE_BODY_KEYS, 'kernel-baseline-keys')
    _require(body['format'] == KERNEL_BASELINE_FORMAT, 'kernel-baseline-format')
    _require(type(body['blueprint_revision']) is str and bool(body['blueprint_revision'].strip()), 'kernel-baseline-bp-rev')
    for dig_key in ('blueprint_digest', 'contract_manifest_digest', 'lock_baseline_digest', 'k8s_a3_contracts_digest'):
        _require(
            type(body[dig_key]) is str and _SHA256_RE.fullmatch(body[dig_key]) is not None,
            f'kernel-baseline-{dig_key}',
        )
    _require(
        type(body['canonical_package_count']) is int and body['canonical_package_count'] > 0,
        'kernel-baseline-package-count',
    )
    rt_locks = body['runtime_lock_digests']
    _require(type(rt_locks) is dict and set(rt_locks.keys()) == {'A2', 'A3'}, 'kernel-baseline-runtime-locks')
    for k in ('A2', 'A3'):
        _require(
            type(rt_locks[k]) is str and _SHA256_RE.fullmatch(rt_locks[k]) is not None,
            f'kernel-baseline-runtime-lock-{k}',
        )
    _validate_sorted_unique_strings(
        body['public_extension_targets'], _TARGET_ID_RE, 'kernel-baseline-targets', allow_empty=True
    )
    _require(type(body['first_baseline_rule']) is bool, 'kernel-baseline-first-rule')
    preds = _validate_sorted_unique_strings(
        body['supported_predecessor_digests'], _SHA256_RE, 'kernel-baseline-predecessors', allow_empty=True
    )
    if body['first_baseline_rule']:
        _require(len(preds) == 0, 'kernel-baseline-first-rule-forbids-predecessors')
    else:
        _require(len(preds) > 0, 'kernel-baseline-non-first-requires-predecessors')
    _require(declared_digest not in preds, 'kernel-baseline-self-predecessor-cycle')
    _validate_sorted_unique_strings(
        body['supported_platforms'], _PLATFORM_RE, 'kernel-baseline-platforms', allow_empty=False
    )
    _validate_honest_maturity(body['maturity'], 'kernel-baseline')
    _require(_canonical_digest(body) == declared_digest, 'kernel-baseline-digest-tampered')
    return {
        'verified': True,
        'format': KERNEL_BASELINE_FORMAT,
        'kernel_baseline_digest': declared_digest,
        'public_extension_target_count': len(body['public_extension_targets']),
        'first_baseline_rule': body['first_baseline_rule'],
    }


def build_gate_result(
    *,
    gate_name: str,
    kernel_baseline_digest: str,
    subject_digest: str,
    issuer_authority: str,
    evidence_manifest_digest: str,
    valid_from_utc: str,
    valid_until_utc: str,
    predecessor_result_digests: Optional[Dict[str, str]] = None,
    public_extension_targets: Sequence[str] = (),
    applicability: str = 'required',
    outcome: str = 'passed',
    revoked: bool = False,
) -> dict:
    """Build an external immutable r36 `GateResult` binding an existing subject digest from outside."""
    _require(type(gate_name) is str and gate_name in GATE_SUBJECT_BRANCHES, f'gate-result-unknown-gate:{gate_name}')
    _require(
        predecessor_result_digests is None or type(predecessor_result_digests) is dict,
        'gate-result-predecessors-type',
    )
    preds_map = dict(predecessor_result_digests or {})
    targets = _normalize_string_sequence(
        public_extension_targets, _TARGET_ID_RE, 'gate-result-targets', allow_empty=True
    )
    body = {
        'format': GATE_RESULT_FORMAT,
        'gate_name': gate_name,
        'subject_branch': GATE_SUBJECT_BRANCHES[gate_name],
        'kernel_baseline_digest': kernel_baseline_digest,
        'subject_digest': subject_digest,
        'applicability': applicability,
        'outcome': outcome,
        'revoked': revoked,
        'issuer_authority': issuer_authority,
        'evidence_manifest_digest': evidence_manifest_digest,
        'predecessor_result_digests': preds_map,
        'public_extension_targets': targets,
        'valid_from_utc': valid_from_utc,
        'valid_until_utc': valid_until_utc,
    }
    res = dict(body, gate_result_digest=_canonical_digest(body))
    verify_gate_result(res)
    return res


def verify_gate_result(result: Any) -> dict:
    """Offline fail-closed verification of a single external r36 `GateResult`."""
    _require(type(result) is dict, 'gate-result-shape')
    declared_digest = result.get('gate_result_digest')
    _require(
        type(declared_digest) is str and _SHA256_RE.fullmatch(declared_digest) is not None,
        'gate-result-digest-format',
    )
    body = {k: v for k, v in result.items() if k != 'gate_result_digest'}
    _require(set(body.keys()) == _GATE_RESULT_BODY_KEYS, 'gate-result-keys')
    _require(body['format'] == GATE_RESULT_FORMAT, 'gate-result-format')
    gate_name = body['gate_name']
    _require(type(gate_name) is str and gate_name in GATE_SUBJECT_BRANCHES, 'gate-result-gate-name')
    _require(body['subject_branch'] == GATE_SUBJECT_BRANCHES[gate_name], 'gate-result-subject-branch')
    for dig_key in ('kernel_baseline_digest', 'subject_digest', 'evidence_manifest_digest'):
        _require(
            type(body[dig_key]) is str and _SHA256_RE.fullmatch(body[dig_key]) is not None,
            f'gate-result-{dig_key}',
        )
    if body['subject_branch'] == 'KernelBaselineRevision':
        _require(
            body['subject_digest'] == body['kernel_baseline_digest'],
            'gate-result-kernel-subject-mismatch',
        )
    else:
        _require(
            body['subject_digest'] != body['kernel_baseline_digest'],
            'gate-result-cross-branch-subject-reuse',
        )
    _require(
        type(body['applicability']) is str and body['applicability'] in _ALLOWED_APPLICABILITIES,
        'gate-result-applicability',
    )
    _require(type(body['outcome']) is str and body['outcome'] in _ALLOWED_OUTCOMES, 'gate-result-outcome')
    _require(type(body['revoked']) is bool, 'gate-result-revoked-type')
    _require(
        type(body['issuer_authority']) is str and bool(body['issuer_authority'].strip()),
        'gate-result-issuer-authority',
    )
    vf = _parse_utc_iso8601(body['valid_from_utc'], 'gate-result-valid-from')
    vu = _parse_utc_iso8601(body['valid_until_utc'], 'gate-result-valid-until')
    _require(vu > vf, 'gate-result-validity-window-inverted')

    preds = body['predecessor_result_digests']
    expected_preds = set(GATE_REQUIRED_PREDECESSORS[gate_name])
    _require(type(preds) is dict and set(preds.keys()) == expected_preds, 'gate-result-predecessors-keys')
    for p_name, p_dig in preds.items():
        _require(type(p_dig) is str and _SHA256_RE.fullmatch(p_dig) is not None, f'gate-result-pred-digest:{p_name}')
        _require(p_dig != declared_digest, 'gate-result-self-cycle')

    _validate_sorted_unique_strings(
        body['public_extension_targets'], _TARGET_ID_RE, 'gate-result-targets', allow_empty=True
    )
    _require(_canonical_digest(body) == declared_digest, 'gate-result-digest-tampered')
    return {
        'verified': True,
        'gate_name': gate_name,
        'gate_result_digest': declared_digest,
        'outcome': body['outcome'],
        'revoked': body['revoked'],
    }


def _expected_bound_subject_digest(baseline: dict, gate_name: str) -> Optional[str]:
    if gate_name == 'ContractArtifactGate':
        return baseline['contract_manifest_digest']
    if gate_name == 'ApplicationDependencyLockGate':
        return baseline['lock_baseline_digest']
    if GATE_SUBJECT_BRANCHES[gate_name] == 'KernelBaselineRevision':
        return baseline['kernel_baseline_digest']
    return None


def evaluate_kernel_freeze_chain(
    baseline: dict,
    gate_results: Sequence[dict],
    *,
    as_of_utc: str,
) -> dict:
    """Evaluate all 8 ordered Kernel Freeze predecessors + KernelFreezeGate against one KernelBaselineRevision."""
    verify_kernel_baseline_revision(baseline)
    as_of_dt = _parse_utc_iso8601(as_of_utc, 'chain-as-of-utc')
    _require(isinstance(gate_results, (list, tuple)), 'kernel-freeze-gate-results-type')

    by_gate: Dict[str, dict] = {}
    for raw_gr in gate_results:
        verify_gate_result(raw_gr)
        gname = raw_gr['gate_name']
        _require(gname not in by_gate, f'kernel-freeze-duplicate-gate-head:{gname}')
        by_gate[gname] = raw_gr

    evaluations: List[dict] = []
    active_passed_digests: Dict[str, str] = {}

    for gname in ALL_KERNEL_FREEZE_CHAIN_GATES:
        branch = GATE_SUBJECT_BRANCHES[gname]
        gr = by_gate.get(gname)
        if gr is None:
            evaluations.append({
                'gate_name': gname,
                'subject_branch': branch,
                'status': 'missing',
                'active_passed': False,
                'reason': 'gate-result-missing',
                'gate_result_digest': '',
            })
            continue

        gr_digest = gr['gate_result_digest']
        status = 'passed'
        reason = 'ok'

        if gr['kernel_baseline_digest'] != baseline['kernel_baseline_digest']:
            status, reason = 'invalid', 'wrong-kernel-baseline-subject'
        else:
            expected_subj = _expected_bound_subject_digest(baseline, gname)
            forbidden_other_branch = (
                expected_subj is None
                and gr['subject_digest']
                in (
                    baseline['contract_manifest_digest'],
                    baseline['lock_baseline_digest'],
                    baseline['kernel_baseline_digest'],
                )
            )
            if (expected_subj is not None and gr['subject_digest'] != expected_subj) or forbidden_other_branch:
                status, reason = 'invalid', 'wrong-typed-subject-digest'
            elif gname in ('ExtensionFreezeGate', KERNEL_FREEZE_GATE_NAME) and (
                gr['public_extension_targets'] != baseline['public_extension_targets']
            ):
                status, reason = 'invalid', 'inconsistent-extension-target-closure'
            elif gr['revoked']:
                status, reason = 'revoked', 'gate-result-revoked'
            elif gr['applicability'] != 'required':
                status, reason = 'invalid', f"non-required-applicability:{gr['applicability']}"
            else:
                vf = _parse_utc_iso8601(gr['valid_from_utc'], 'gate-result-valid-from')
                vu = _parse_utc_iso8601(gr['valid_until_utc'], 'gate-result-valid-until')
                if as_of_dt < vf or as_of_dt > vu:
                    status, reason = 'expired', 'gate-result-outside-validity-window'
                elif gr['outcome'] != 'passed':
                    status, reason = gr['outcome'], f"gate-outcome-{gr['outcome']}"
                else:
                    for pred_name in GATE_REQUIRED_PREDECESSORS[gname]:
                        expected_pred_dig = active_passed_digests.get(pred_name)
                        if expected_pred_dig is None or gr['predecessor_result_digests'].get(pred_name) != expected_pred_dig:
                            status, reason = 'invalid', f'predecessor-invalid:{pred_name}'
                            break

        active_ok = status == 'passed' and reason == 'ok'
        if active_ok:
            active_passed_digests[gname] = gr_digest
        evaluations.append({
            'gate_name': gname,
            'subject_branch': branch,
            'status': status,
            'active_passed': active_ok,
            'reason': reason,
            'gate_result_digest': gr_digest,
        })

    pred_evals = evaluations[: len(KERNEL_FREEZE_PREDECESSOR_GATES)]
    kf_eval = evaluations[-1]
    passed_pred_count = sum(1 for e in pred_evals if e['active_passed'])
    missing_preds = [e['gate_name'] for e in pred_evals if e['status'] == 'missing']
    failing_preds = [e['gate_name'] for e in pred_evals if not e['active_passed'] and e['status'] != 'missing']
    all_eight = passed_pred_count == len(KERNEL_FREEZE_PREDECESSOR_GATES)
    kf_passed = bool(kf_eval['active_passed'])
    eligible = all_eight and kf_passed

    body = {
        'format': KERNEL_FREEZE_CHAIN_FORMAT,
        'as_of_utc': as_of_utc,
        'kernel_baseline': baseline,
        'gate_evaluations': evaluations,
        'passed_predecessor_count': passed_pred_count,
        'missing_predecessor_gates': missing_preds,
        'failing_or_invalid_predecessor_gates': failing_preds,
        'all_eight_predecessors_passed': all_eight,
        'kernel_freeze_gate_passed': kf_passed,
        'eligible_for_freeze_decision': eligible,
        'public_activation_created': False,
        'production_approved': False,
        'maturity': _honest_maturity(),
    }
    report = dict(body, chain_evaluation_digest=_canonical_digest(body))
    verify_kernel_freeze_chain_report(report)
    return report


def verify_kernel_freeze_chain_report(report: Any) -> dict:
    """Pure offline fail-closed verification of a `veronica-r36-kernel-freeze-chain-v1` report."""
    _require(type(report) is dict, 'kernel-freeze-chain-shape')
    declared_digest = report.get('chain_evaluation_digest')
    _require(
        type(declared_digest) is str and _SHA256_RE.fullmatch(declared_digest) is not None,
        'kernel-freeze-chain-digest-format',
    )
    body = {k: v for k, v in report.items() if k != 'chain_evaluation_digest'}
    _require(set(body.keys()) == _CHAIN_EVAL_BODY_KEYS, 'kernel-freeze-chain-keys')
    _require(body['format'] == KERNEL_FREEZE_CHAIN_FORMAT, 'kernel-freeze-chain-format')
    _parse_utc_iso8601(body['as_of_utc'], 'chain-as-of-utc')

    baseline_ver = verify_kernel_baseline_revision(body['kernel_baseline'])

    evals = body['gate_evaluations']
    _require(
        type(evals) is list and len(evals) == len(ALL_KERNEL_FREEZE_CHAIN_GATES),
        'kernel-freeze-chain-evals-length',
    )
    active_by_gate: Dict[str, bool] = {}
    seen_result_digests = set()
    for idx, entry in enumerate(evals):
        expected_gate = ALL_KERNEL_FREEZE_CHAIN_GATES[idx]
        expected_branch = GATE_SUBJECT_BRANCHES[expected_gate]
        _require(type(entry) is dict and set(entry.keys()) == _EVAL_ENTRY_KEYS, f'kernel-freeze-eval-keys:{idx}')
        _require(entry['gate_name'] == expected_gate, f'kernel-freeze-eval-order:{idx}')
        _require(entry['subject_branch'] == expected_branch, f'kernel-freeze-eval-branch:{expected_gate}')
        _require(
            type(entry['status']) is str and entry['status'] in _ALLOWED_EVAL_STATUSES,
            f'kernel-freeze-eval-status:{expected_gate}',
        )
        _require(type(entry['active_passed']) is bool, f'kernel-freeze-eval-active-type:{expected_gate}')
        _require(type(entry['reason']) is str and bool(entry['reason'].strip()), f'kernel-freeze-eval-reason:{expected_gate}')
        dig = entry['gate_result_digest']
        if entry['status'] == 'missing':
            _require(dig == '', f'kernel-freeze-eval-missing-digest:{expected_gate}')
            _require(entry['reason'] == 'gate-result-missing', f'kernel-freeze-eval-missing-reason:{expected_gate}')
        else:
            _require(
                type(dig) is str and _SHA256_RE.fullmatch(dig) is not None,
                f'kernel-freeze-eval-present-digest:{expected_gate}',
            )
            _require(
                dig != baseline_ver['kernel_baseline_digest'],
                f'kernel-freeze-eval-baseline-digest-borrowed:{expected_gate}',
            )
            _require(dig not in seen_result_digests, f'kernel-freeze-eval-duplicate-digest:{expected_gate}')
            seen_result_digests.add(dig)
        if entry['status'] == 'passed':
            _require(
                entry['reason'] == 'ok' and entry['active_passed'] is True,
                f'kernel-freeze-eval-passed-consistency:{expected_gate}',
            )
        else:
            _require(
                entry['reason'] != 'ok' and entry['active_passed'] is False,
                f'kernel-freeze-eval-nonpassed-consistency:{expected_gate}',
            )
        if entry['active_passed']:
            for pred in GATE_REQUIRED_PREDECESSORS[expected_gate]:
                _require(active_by_gate.get(pred) is True, f'kernel-freeze-eval-pred-order-violation:{expected_gate}')
        active_by_gate[expected_gate] = entry['active_passed']

    pred_evals = evals[: len(KERNEL_FREEZE_PREDECESSOR_GATES)]
    kf_eval = evals[-1]
    expected_passed_count = sum(1 for e in pred_evals if e['active_passed'])
    expected_missing = [e['gate_name'] for e in pred_evals if e['status'] == 'missing']
    expected_failing = [e['gate_name'] for e in pred_evals if not e['active_passed'] and e['status'] != 'missing']
    expected_all_eight = expected_passed_count == len(KERNEL_FREEZE_PREDECESSOR_GATES)
    expected_kf = bool(kf_eval['active_passed'])
    expected_eligible = expected_all_eight and expected_kf

    _require(
        type(body['passed_predecessor_count']) is int and body['passed_predecessor_count'] == expected_passed_count,
        'kernel-freeze-chain-passed-count',
    )
    _require(body['missing_predecessor_gates'] == expected_missing, 'kernel-freeze-chain-missing-list')
    _require(body['failing_or_invalid_predecessor_gates'] == expected_failing, 'kernel-freeze-chain-failing-list')
    _require(body['all_eight_predecessors_passed'] is expected_all_eight, 'kernel-freeze-chain-all-eight')
    _require(body['kernel_freeze_gate_passed'] is expected_kf, 'kernel-freeze-chain-kf-passed')
    _require(body['eligible_for_freeze_decision'] is expected_eligible, 'kernel-freeze-chain-eligible')
    _require(body['public_activation_created'] is False, 'kernel-freeze-chain-public-activation-violation')
    _require(body['production_approved'] is False, 'kernel-freeze-chain-production-approved-violation')
    _validate_honest_maturity(body['maturity'], 'kernel-freeze-chain')
    _require(_canonical_digest(body) == declared_digest, 'kernel-freeze-chain-digest-tampered')

    return {
        'verified': True,
        'format': KERNEL_FREEZE_CHAIN_FORMAT,
        'kernel_baseline_digest': baseline_ver['kernel_baseline_digest'],
        'chain_evaluation_digest': declared_digest,
        'passed_predecessor_count': expected_passed_count,
        'all_eight_predecessors_passed': expected_all_eight,
        'eligible_for_freeze_decision': expected_eligible,
        'public_activation_created': False,
        'production_approved': False,
    }
