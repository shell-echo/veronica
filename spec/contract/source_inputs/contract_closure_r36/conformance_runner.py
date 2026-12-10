"""Same-version C6 Conformance runner and fail-closed evidence verifier for r36."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from .closure_manifest import (
    DIGEST_RE,
    PKG_NAME_RE,
    SOURCE_INPUTS_REL,
    build_closure_manifest,
    verify_closure_manifest,
)


CONFORMANCE_FORMAT = 'r36-c6-same-version-conformance-evidence-v1'
VALID_PKG_STATUSES = frozenset(('passed', 'failed', 'blocked_host_dependency'))
VALID_OVERALL_STATUSES = frozenset((
    'passed',
    'partial_subset_passed',
    'incomplete_host_environment',
    'failed',
))
BUNDLE_TOP_KEYS = frozenset((
    'format',
    'manifest_digest',
    'blueprint_revision',
    'blueprint_digest',
    'python_version',
    'platform_system',
    'full_closure',
    'selected_packages',
    'package_count',
    'passed_packages',
    'failed_packages',
    'blocked_packages',
    'total_tests_run',
    'overall_status',
    'results',
    'contract_issued',
    'gate_passed',
    'formal_conformance_closed',
))
PKG_RESULT_KEYS = frozenset((
    'package',
    'package_digest',
    'layout',
    'status',
    'returncode',
    'tests_run',
    'failures',
    'errors',
    'skipped',
    'missing_modules',
))
VALID_LAYOUTS = frozenset(('top_level', 'tests_subdir'))

RAN_LINE_RE = re.compile(r'^Ran\s+(\d+)\s+tests?\s+in\s+[\d.]+s$', re.MULTILINE)
SUMMARY_LINE_RE = re.compile(r'^(OK|FAILED)(?:\s+\(([^)]+)\))?$', re.MULTILINE)
MISSING_MOD_RE = re.compile(r"ModuleNotFoundError:\s+No module named '([^']+)'")
BLOCK_SPLIT_RE = re.compile(r'^={70}\n', re.MULTILINE)


@dataclass(frozen=True)
class ConformanceVerificationResult:
    state: str
    reason: str
    bundle_digest: str
    manifest_digest: str
    overall_status: str
    package_count: int
    total_tests_run: int
    contract_issued: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)
    formal_conformance_closed: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _derive_overall_status(results, *, full_closure: bool) -> str:
    if any(r['status'] == 'failed' for r in results):
        return 'failed'
    if any(r['status'] == 'blocked_host_dependency' for r in results):
        return 'incomplete_host_environment'
    if full_closure:
        return 'passed'
    return 'partial_subset_passed'


def _discover_package_commands(source_root: Path, pkg_name: str, *, exclude_self_runner: bool):
    pkg_dir = source_root / pkg_name
    top_tests = sorted(
        p.stem for p in pkg_dir.glob('test_*.py')
        if not (exclude_self_runner and pkg_name == 'contract_closure_r36' and p.name == 'test_conformance_runner.py')
    )
    sub_dir = pkg_dir / 'tests'
    sub_tests = sorted(p.stem for p in sub_dir.glob('test_*.py')) if sub_dir.is_dir() else []
    if top_tests and sub_tests:
        raise ValueError(f'conformance-mixed-layout:{pkg_name}')
    if top_tests:
        cmds = [[sys.executable, '-B', '-m', 'unittest', f'{pkg_name}.{m}'] for m in top_tests]
        return 'top_level', cmds, source_root
    if sub_tests:
        cmd = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py']
        return 'tests_subdir', [cmd], pkg_dir
    raise ValueError(f'conformance-no-tests:{pkg_name}')


def _classify_unittest_output(stderr_text: str, rc: int, internal_packages):
    """Parse unittest stderr tail summary and classify passed / blocked_host_dependency / failed."""
    ran_matches = list(RAN_LINE_RE.finditer(stderr_text))
    tests_run = int(ran_matches[-1].group(1)) if ran_matches else 0
    tail = stderr_text[ran_matches[-1].end():] if ran_matches else stderr_text
    summary_matches = list(SUMMARY_LINE_RE.finditer(tail))
    failures = 0
    errors = 0
    skipped = 0
    if summary_matches:
        detail = summary_matches[-1].group(2) or ''
        for part in detail.split(','):
            part = part.strip()
            if part.startswith('failures='):
                failures = int(part.split('=', 1)[1])
            elif part.startswith('errors='):
                errors = int(part.split('=', 1)[1])
            elif part.startswith('skipped='):
                skipped = int(part.split('=', 1)[1])

    if rc == 0 and tests_run > 0 and skipped < tests_run and failures == 0 and errors == 0:
        return 'passed', tests_run, failures, errors, skipped, []

    if rc != 0 and failures == 0 and errors > 0:
        blocks = BLOCK_SPLIT_RE.split(stderr_text)[1:]
        error_blocks = [b for b in blocks if b.startswith('ERROR:')]
        external_missing = set()
        external_missing_blocks = 0
        for blk in error_blocks:
            found = MISSING_MOD_RE.findall(blk)
            if found:
                top_mods = [m.split('.')[0] for m in found]
                if all(top not in internal_packages for top in top_mods):
                    external_missing.update(found)
                    external_missing_blocks += 1
        if len(error_blocks) == errors and external_missing_blocks == errors and external_missing:
            return 'blocked_host_dependency', tests_run, failures, errors, skipped, sorted(external_missing)

    return 'failed', tests_run, failures, errors, skipped, []


def _aggregate_shard_results(shards):
    """Deterministically aggregate per-module shard tuples under fail-closed rules."""
    total_tests = sum(s[2] for s in shards)
    total_failures = sum(s[3] for s in shards)
    total_errors = sum(s[4] for s in shards)
    total_skipped = sum(s[5] for s in shards)

    if any(s[0] == 'failed' for s in shards):
        rc = next((s[1] for s in shards if s[0] == 'failed' and s[1] != 0), 1)
        return 'failed', rc, total_tests, total_failures, total_errors, total_skipped, []
    if any(s[0] == 'blocked_host_dependency' for s in shards):
        rc = next((s[1] for s in shards if s[0] == 'blocked_host_dependency' and s[1] != 0), 1)
        missing = sorted({m for s in shards if s[0] == 'blocked_host_dependency' for m in s[6]})
        return 'blocked_host_dependency', rc, total_tests, total_failures, total_errors, total_skipped, missing
    return 'passed', 0, total_tests, total_failures, total_errors, total_skipped, []


def _run_one_command(cmd, cwd: Path, env: dict, *, timeout_seconds: int, internal_packages):
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 'failed', -1, 0, 0, 0, 0, []
    status, tests_run, failures, errors, skipped, missing_mods = _classify_unittest_output(
        proc.stderr or '', proc.returncode, internal_packages,
    )
    return status, int(proc.returncode), tests_run, failures, errors, skipped, missing_mods


def _run_one_package(source_root: Path, pkg_name: str, pkg_digest: str, *, timeout_seconds: int,
                     exclude_self_runner: bool, internal_packages, max_workers: int) -> dict:
    layout, cmds, cwd = _discover_package_commands(
        source_root, pkg_name, exclude_self_runner=exclude_self_runner,
    )
    env = dict(os.environ)
    existing_py = env.get('PYTHONPATH', '')
    src_str = str(source_root)
    env['PYTHONPATH'] = src_str if not existing_py else (src_str + os.pathsep + existing_py)
    env['PYTHONDONTWRITEBYTECODE'] = '1'

    if len(cmds) == 1 or max_workers == 1:
        shards = [
            _run_one_command(cmd, cwd, env, timeout_seconds=timeout_seconds, internal_packages=internal_packages)
            for cmd in cmds
        ]
    else:
        workers = min(max_workers, len(cmds))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [
                pool.submit(
                    _run_one_command, cmd, cwd, env,
                    timeout_seconds=timeout_seconds, internal_packages=internal_packages,
                )
                for cmd in cmds
            ]
            shards = [f.result() for f in futures]

    status, rc, tests_run, failures, errors, skipped, missing_mods = _aggregate_shard_results(shards)
    return {
        'package': pkg_name,
        'package_digest': pkg_digest,
        'layout': layout,
        'status': status,
        'returncode': rc,
        'tests_run': tests_run,
        'failures': failures,
        'errors': errors,
        'skipped': skipped,
        'missing_modules': missing_mods,
    }


def run_conformance(root, *, packages=None, timeout_seconds=120, exclude_self_runner=True,
                    max_workers=None) -> dict:
    """Execute same-version C6 Conformance bound to one verified C5 manifest_digest."""
    _require(type(timeout_seconds) is int and timeout_seconds > 0, 'conformance-timeout-invalid')
    _require(type(exclude_self_runner) is bool, 'conformance-flag-invalid')
    if max_workers is None:
        workers = min(os.cpu_count() or 4, 6)
    else:
        _require(type(max_workers) is int and max_workers > 0, 'conformance-workers-invalid')
        workers = max_workers

    root_path = Path(root).resolve(strict=True)
    manifest = build_closure_manifest(root_path)
    verify_closure_manifest(root_path, manifest)

    pkg_digest_map = {entry['package']: entry['package_digest'] for entry in manifest['packages']}
    all_pkgs = sorted(pkg_digest_map.keys())
    if packages is None:
        selected = all_pkgs
    else:
        _require(type(packages) in (tuple, list) and len(packages) > 0, 'conformance-package-selection')
        selected = []
        for name in packages:
            _require(
                type(name) is str and PKG_NAME_RE.fullmatch(name) is not None and name in pkg_digest_map,
                'conformance-package-selection',
            )
            _require(name not in selected, 'conformance-package-duplicate')
            selected.append(name)
        selected.sort()

    full_closure = (selected == all_pkgs)
    source_root = (root_path / SOURCE_INPUTS_REL).resolve()
    internal_packages = frozenset(p.name for p in source_root.iterdir() if p.is_dir())

    results = [
        _run_one_package(
            source_root,
            pkg_name,
            pkg_digest_map[pkg_name],
            timeout_seconds=timeout_seconds,
            exclude_self_runner=exclude_self_runner,
            internal_packages=internal_packages,
            max_workers=workers,
        )
        for pkg_name in selected
    ]

    # Fail-closed post-run check: ensure no test mutated tracked closure files.
    verify_closure_manifest(root_path, manifest)

    passed_count = sum(1 for r in results if r['status'] == 'passed')
    failed_count = sum(1 for r in results if r['status'] == 'failed')
    blocked_count = sum(1 for r in results if r['status'] == 'blocked_host_dependency')
    total_tests = sum(r['tests_run'] for r in results)
    overall = _derive_overall_status(results, full_closure=full_closure)

    body = {
        'format': CONFORMANCE_FORMAT,
        'manifest_digest': manifest['manifest_digest'],
        'blueprint_revision': manifest['blueprint']['revision'],
        'blueprint_digest': manifest['blueprint']['digest'],
        'python_version': platform.python_version(),
        'platform_system': platform.system(),
        'full_closure': full_closure,
        'selected_packages': selected,
        'package_count': len(results),
        'passed_packages': passed_count,
        'failed_packages': failed_count,
        'blocked_packages': blocked_count,
        'total_tests_run': total_tests,
        'overall_status': overall,
        'results': results,
        'contract_issued': False,
        'gate_passed': False,
        'formal_conformance_closed': False,
    }
    return dict(body, bundle_digest=sha256_digest(canonical_json(body)))


def verify_conformance_bundle(root, bundle: dict) -> ConformanceVerificationResult:
    """Fail-closed verification of a C6 Conformance evidence bundle against live C5 manifest."""
    _require(type(bundle) is dict, 'conformance-bundle-shape')
    declared_digest = bundle.get('bundle_digest')
    _require(type(declared_digest) is str and DIGEST_RE.fullmatch(declared_digest) is not None,
             'conformance-bundle-digest')

    body = {k: v for k, v in bundle.items() if k != 'bundle_digest'}
    _require(set(body.keys()) == BUNDLE_TOP_KEYS, 'conformance-bundle-shape')
    _require(body['format'] == CONFORMANCE_FORMAT, 'conformance-bundle-format')
    _require(
        body['contract_issued'] is False
        and body['gate_passed'] is False
        and body['formal_conformance_closed'] is False,
        'conformance-maturity-violation',
    )
    _require(sha256_digest(canonical_json(body)) == declared_digest, 'conformance-bundle-digest')

    root_path = Path(root).resolve(strict=True)
    manifest = build_closure_manifest(root_path)
    verify_closure_manifest(root_path, manifest)

    _require(body['manifest_digest'] == manifest['manifest_digest'], 'conformance-manifest-mismatch')
    _require(
        body['blueprint_revision'] == manifest['blueprint']['revision']
        and body['blueprint_digest'] == manifest['blueprint']['digest'],
        'conformance-blueprint-mismatch',
    )
    _require(
        type(body['python_version']) is str and bool(body['python_version'])
        and type(body['platform_system']) is str and bool(body['platform_system'])
        and type(body['full_closure']) is bool,
        'conformance-env-shape',
    )
    for int_field in ('package_count', 'passed_packages', 'failed_packages', 'blocked_packages', 'total_tests_run'):
        _require(type(body[int_field]) is int and body[int_field] >= 0, 'conformance-count-type')

    pkg_digest_map = {entry['package']: entry['package_digest'] for entry in manifest['packages']}
    all_pkgs = sorted(pkg_digest_map.keys())
    selected = body['selected_packages']
    _require(
        type(selected) is list and len(selected) > 0
        and all(type(name) is str and name in pkg_digest_map for name in selected)
        and selected == sorted(set(selected)),
        'conformance-package-selection',
    )
    _require(body['full_closure'] == (selected == all_pkgs), 'conformance-closure-flag-mismatch')

    results = body['results']
    _require(type(results) is list and len(results) == len(selected) == body['package_count'],
             'conformance-results-count')

    seen_pkgs = []
    for item in results:
        _require(type(item) is dict and set(item.keys()) == PKG_RESULT_KEYS, 'conformance-result-shape')
        pkg = item['package']
        _require(type(pkg) is str and pkg in pkg_digest_map, 'conformance-result-package')
        _require(item['package_digest'] == pkg_digest_map[pkg], 'conformance-package-digest-mismatch')
        _require(item['layout'] in VALID_LAYOUTS, 'conformance-result-layout')
        _require(item['status'] in VALID_PKG_STATUSES, 'conformance-result-status')
        _require(
            type(item['returncode']) is int
            and type(item['tests_run']) is int and item['tests_run'] >= 0
            and type(item['failures']) is int and item['failures'] >= 0
            and type(item['errors']) is int and item['errors'] >= 0
            and type(item['skipped']) is int and 0 <= item['skipped'] <= item['tests_run'],
            'conformance-result-count-type',
        )
        _require(
            type(item['missing_modules']) is list
            and all(type(m) is str and bool(m) for m in item['missing_modules'])
            and item['missing_modules'] == sorted(set(item['missing_modules'])),
            'conformance-missing-modules-shape',
        )
        if item['status'] == 'passed':
            _require(
                item['returncode'] == 0
                and item['tests_run'] > item['skipped']
                and item['failures'] == 0
                and item['errors'] == 0
                and item['missing_modules'] == [],
                'conformance-passed-inconsistent',
            )
        elif item['status'] == 'blocked_host_dependency':
            _require(
                item['returncode'] != 0
                and item['failures'] == 0
                and item['errors'] > 0
                and len(item['missing_modules']) > 0,
                'conformance-blocked-inconsistent',
            )
        seen_pkgs.append(pkg)

    _require(seen_pkgs == selected, 'conformance-results-order')
    _require(body['passed_packages'] == sum(1 for r in results if r['status'] == 'passed'),
             'conformance-count-mismatch')
    _require(body['failed_packages'] == sum(1 for r in results if r['status'] == 'failed'),
             'conformance-count-mismatch')
    _require(body['blocked_packages'] == sum(1 for r in results if r['status'] == 'blocked_host_dependency'),
             'conformance-count-mismatch')
    _require(body['total_tests_run'] == sum(r['tests_run'] for r in results),
             'conformance-count-mismatch')

    expected_overall = _derive_overall_status(results, full_closure=body['full_closure'])
    _require(body['overall_status'] in VALID_OVERALL_STATUSES and body['overall_status'] == expected_overall,
             'conformance-overall-status-mismatch')

    return ConformanceVerificationResult(
        state='verified',
        reason='conformance-bundle-verified',
        bundle_digest=declared_digest,
        manifest_digest=body['manifest_digest'],
        overall_status=expected_overall,
        package_count=body['package_count'],
        total_tests_run=body['total_tests_run'],
    )


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    repo_root = Path(__file__).resolve().parents[4]
    selected = tuple(args) if args else None
    bundle = run_conformance(repo_root, packages=selected)
    verify_conformance_bundle(repo_root, bundle)
    print(json.dumps(bundle, indent=2, sort_keys=True))
    return 0 if bundle['overall_status'] in ('passed', 'partial_subset_passed') else 1


if __name__ == '__main__':
    raise SystemExit(main())
