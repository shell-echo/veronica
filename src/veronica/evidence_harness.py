"""Machine-verifiable evidence harness for the 49 r36 architecture requirements and all 8 first-loop targets.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: this harness collects reproducible LOCAL prototype/contract evidence;
it NEVER claims formal ContractArtifactGate, ApplicationDependencyLockGate,
PlatformIntegrationGate, target-environment verification, or production approval.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.first_loop_runtime import FirstLoopPlatformRuntime


EXPECTED_R36_49_IDS: Tuple[str, ...] = (
    *(f'M{i}' for i in range(1, 8)),
    *(f'P{i}' for i in range(1, 8)),
    *(f'A{i}' for i in range(1, 16)),
    *(f'S{i}' for i in range(1, 21)),
)

_ROW_RE = re.compile(r'^\|\s*`([MPAS]\d+)`\s*\|([^|]+)\|([^|]+)\|\s*`([^`]+)`\s*\|([^|]+)\|\s*$')
_CODE_SPAN_RE = re.compile(r'`([^`]+)`')


def _canonical_digest(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _resolve_safe_source_path(source_root: Path, rel_path: str) -> Tuple[Path, str]:
    if not rel_path or rel_path.startswith('/') or '..' in Path(rel_path).parts:
        raise ValueError(f'unsafe-mapped-path:{rel_path}')
    candidate = (source_root / rel_path).resolve()
    root_resolved = source_root.resolve()
    try:
        norm_rel = candidate.relative_to(root_resolved).as_posix()
    except ValueError as exc:
        raise ValueError(f'escaped-mapped-path:{rel_path}') from exc
    if not candidate.is_file():
        raise ValueError(f'missing-mapped-path:{rel_path}')
    if not norm_rel.endswith('.py'):
        raise ValueError(f'non-python-test-path:{norm_rel}')
    return candidate, norm_rel


def parse_r36_49_requirements_map(repo_root: Path) -> dict:
    """Parse and validate all 49 r36 architecture requirement rows and mapped test paths."""
    root = Path(repo_root).resolve()
    map_path = root / 'plans' / 'contract_foundation' / 'R36_49_REQUIREMENTS_COVERAGE_MAP.md'
    source_root = root / 'spec' / 'contract' / 'source_inputs'
    if not map_path.is_file():
        raise ValueError('missing-r36-49-requirements-map')
    if not source_root.is_dir():
        raise ValueError('missing-contract-source-inputs')

    entries: List[dict] = []
    seen_ids: Dict[str, dict] = {}
    unique_test_files: List[str] = []
    seen_files = set()
    total_path_refs = 0

    for line in map_path.read_text(encoding='utf-8').splitlines():
        match = _ROW_RE.match(line.strip())
        if not match:
            continue
        req_id, summary, tests_col, formal_status, gap = (part.strip() for part in match.groups())
        if req_id in seen_ids:
            raise ValueError(f'duplicate-requirement-id:{req_id}')
        raw_spans = _CODE_SPAN_RE.findall(tests_col)
        if not raw_spans:
            raise ValueError(f'empty-test-mapping:{req_id}')

        resolved_rel_paths: List[str] = []
        current_dir: Optional[str] = None
        for span in raw_spans:
            if '/' in span:
                rel = span
                current_dir = str(Path(span).parent)
            else:
                if current_dir is None:
                    raise ValueError(f'unresolved-relative-test-path:{req_id}:{span}')
                rel = f'{current_dir}/{span}'
            _, norm_rel = _resolve_safe_source_path(source_root, rel)
            resolved_rel_paths.append(norm_rel)
            total_path_refs += 1
            if norm_rel not in seen_files:
                seen_files.add(norm_rel)
                unique_test_files.append(norm_rel)

        item = {
            'id': req_id,
            'summary': summary,
            'formal_status': formal_status,
            'mapped_test_files': resolved_rel_paths,
            'target_env_gap': gap,
        }
        seen_ids[req_id] = item
        entries.append(item)

    expected_set = set(EXPECTED_R36_49_IDS)
    actual_set = set(seen_ids.keys())
    if actual_set != expected_set:
        missing = sorted(expected_set - actual_set)
        extra = sorted(actual_set - expected_set)
        raise ValueError(f'r36-49-id-mismatch:missing={missing}:extra={extra}')

    ordered_entries = [seen_ids[req_id] for req_id in EXPECTED_R36_49_IDS]
    return {
        'requirement_count': len(ordered_entries),
        'total_mapped_path_refs': total_path_refs,
        'unique_mapped_test_files': sorted(unique_test_files),
        'unique_mapped_test_file_count': len(unique_test_files),
        'all_formal_status_not_executed': all(item['formal_status'] == 'not_executed' for item in ordered_entries),
        'requirements': ordered_entries,
    }


def _file_to_module(rel_path: str) -> str:
    if not rel_path.endswith('.py'):
        raise ValueError(f'non-python-test-path:{rel_path}')
    return rel_path[:-3].replace('/', '.')


def _run_contract_test_modules(
    source_root: Path,
    rel_paths: List[str],
    *,
    python_executable: Optional[str] = None,
    timeout_seconds: int = 180,
) -> dict:
    py_exe = python_executable or sys.executable
    base_env = dict(os.environ)
    existing_pp = base_env.get('PYTHONPATH', '')

    results: List[dict] = []
    passed = 0
    failed = 0
    for rel in rel_paths:
        parts = Path(rel).parts
        env = dict(base_env)
        if len(parts) == 3 and parts[1] == 'tests':
            pkg_dir = source_root / parts[0]
            tests_dir = pkg_dir / 'tests'
            pp_parts = [str(tests_dir), str(pkg_dir), str(source_root)]
            cwd = pkg_dir
            cmd = [py_exe, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', parts[2]]
        else:
            pp_parts = [str(source_root)]
            cwd = source_root
            cmd = [py_exe, '-B', '-m', 'unittest', _file_to_module(rel)]
        if existing_pp:
            pp_parts.append(existing_pp)
        env['PYTHONPATH'] = os.pathsep.join(pp_parts)

        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        ok = proc.returncode == 0
        if ok:
            passed += 1
        else:
            failed += 1
        results.append({
            'file': rel,
            'module': _file_to_module(rel),
            'passed': ok,
            'returncode': proc.returncode,
        })
    return {
        'executed': True,
        'modules_run': len(results),
        'modules_passed': passed,
        'modules_failed': failed,
        'results': results,
    }


def collect_local_evidence_bundle(
    repo_root: Path,
    data_dir: Path,
    *,
    run_contract_tests: bool = False,
    test_module_limit: Optional[int] = None,
    python_executable: Optional[str] = None,
    timeout_seconds: int = 180,
) -> dict:
    """Execute 49-requirement mapping verification + all 8 first-loop targets and emit an honest evidence bundle."""
    root = Path(repo_root).resolve()
    req_map = parse_r36_49_requirements_map(root)

    data_root = Path(data_dir).resolve()
    if any((data_root / name).exists() for name in FirstLoopPlatformRuntime.STORE_FILES):
        raise ValueError('evidence-data-dir-not-empty')

    # Execute all 8 fixed functional targets + negative guards in an isolated fresh data_dir
    rt = FirstLoopPlatformRuntime(data_root)
    try:
        cross_tenant_rejected = False
        try:
            rt.step2_governed_credential_and_capacity(cross_tenant=True)
        except ValueError as exc:
            cross_tenant_rejected = 'credential-grant-command-scope' in str(exc)

        unknown_cleanup_blocked_reuse = False
        try:
            rt.step8_handoff_and_protected_release(attempt_reuse_while_unknown=True)
        except ValueError as exc:
            unknown_cleanup_blocked_reuse = 'cleanup-unknown-blocks-reuse' in str(exc)

        demo = rt.run_full_demo()
        stores_on_disk = all((Path(data_dir).resolve() / name).is_file() for name in FirstLoopPlatformRuntime.STORE_FILES)
        frame_scope_zero_leak = (len(rt.trust._keys) == 0 and len(rt.trust._cleanups) == 0)
    finally:
        rt.close()

    if not cross_tenant_rejected:
        raise ValueError('evidence-guard-failed:cross-tenant-not-rejected')
    if not unknown_cleanup_blocked_reuse:
        raise ValueError('evidence-guard-failed:unknown-cleanup-did-not-block-reuse')
    if not stores_on_disk:
        raise ValueError('evidence-guard-failed:missing-independent-store-files')
    if not frame_scope_zero_leak:
        raise ValueError('evidence-guard-failed:frame-scope-leak-detected')

    contract_test_summary: dict = {
        'executed': False,
        'modules_run': 0,
        'modules_passed': 0,
        'modules_failed': 0,
        'results': [],
    }
    if run_contract_tests:
        selected_files = list(req_map['unique_mapped_test_files'])
        if test_module_limit is not None:
            if type(test_module_limit) is not int or test_module_limit < 1:
                raise ValueError('invalid-test-module-limit')
            selected_files = selected_files[:test_module_limit]
        contract_test_summary = _run_contract_test_modules(
            root / 'spec' / 'contract' / 'source_inputs',
            selected_files,
            python_executable=python_executable,
            timeout_seconds=timeout_seconds,
        )

    # Strip volatile data_dir path from health when computing deterministic digest
    health_deterministic = dict(demo['health'])
    health_deterministic.pop('data_dir', None)
    demo_deterministic = dict(demo)
    demo_deterministic['health'] = health_deterministic

    core_payload = {
        'format': 'veronica-ap00-local-evidence-bundle-v1',
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'production_approved': PRODUCTION_APPROVED,
            'target_environment_verified': False,
            'original_parents_open': 8600,
            'r36_49_formal_status': 'not_executed',
        },
        'r36_49_requirements': {
            'requirement_count': req_map['requirement_count'],
            'total_mapped_path_refs': req_map['total_mapped_path_refs'],
            'unique_mapped_test_file_count': req_map['unique_mapped_test_file_count'],
            'all_formal_status_not_executed': req_map['all_formal_status_not_executed'],
            'requirement_ids': list(EXPECTED_R36_49_IDS),
        },
        'first_loop_8_targets': {
            'independent_store_count': len(FirstLoopPlatformRuntime.STORE_FILES),
            'all_independent_stores_on_disk': stores_on_disk,
            'cross_tenant_rejected': cross_tenant_rejected,
            'unknown_cleanup_blocked_reuse': unknown_cleanup_blocked_reuse,
            'frame_scope_zero_leak': frame_scope_zero_leak,
            'demo': demo_deterministic,
        },
        'contract_tests': contract_test_summary,
    }
    return {
        **core_payload,
        'bundle_digest': _canonical_digest(core_payload),
    }
