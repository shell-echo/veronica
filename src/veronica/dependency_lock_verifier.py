"""Fail-closed dependency lock baseline verifier for ApplicationDependencyLockGate pre-checks (CT665).

Verifies:
  1. `pyproject.toml` declares zero unlocked third-party runtime dependencies (`dependencies = []`);
  2. `tools/contract/requirements.lock` satisfies strict schema, license, and 64-hex SHA256 invariants;
  3. Any locally staged artifacts under `tools/contract/artifacts/` (or all locked artifacts when
     `require_artifacts=True`) are regular non-symlink files matching exact byte size and SHA256;
  4. Live C5 closure manifest (`blueprint_revision`, `blueprint_digest`, `manifest_digest`) is
     cryptographically bound into a tamper-evident canonical report.

Pure Python standard library (CPython 3.9+ compatible), zero test-module imports.
Honesty boundary: this pre-check does NOT constitute formal ContractArtifactGate,
ApplicationDependencyLockGate, PlatformIntegrationGate, DeploymentQualificationGate,
or ProductionApproval.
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


DEPENDENCY_LOCK_BASELINE_FORMAT = 'veronica-dependency-lock-baseline-v1'
RUNTIME_CANDIDATE_LOCK_FORMAT = 'veronica-runtime-candidate-lock-v1'
_ALLOWED_RUNTIME_LICENSES = frozenset((
    'MIT',
    'MIT-0',
    'BSD-3-Clause',
    'BSD-2-Clause',
    'Apache-2.0',
    'Apache-2.0 OR BSD-3-Clause',
    'MIT OR Apache-2.0',
    'PSF-2.0',
    'MPL-2.0',
))
_RUNTIME_LOCK_TOP_KEYS = frozenset((
    'format',
    'stack_option',
    'stack_description',
    'target_python',
    'target_platforms',
    'lock_status',
    'maturity',
    'direct_packages',
    'packages',
))
_RUNTIME_PKG_KEYS = frozenset((
    'name',
    'version',
    'role',
    'license',
    'requires_python',
    'requires',
    'project_url',
    'adapter_boundary',
    'wheels_by_platform',
))
_RUNTIME_WHEEL_KEYS = frozenset(('filename', 'url', 'sha256', 'size'))
_RUNTIME_LOCK_MATURITY = {
    'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
    'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
    'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
    'production_approved': PRODUCTION_APPROVED,
}
_HEX64_RE = re.compile(r'^[0-9a-f]{64}$')
_SHA256_PREFIX_RE = re.compile(r'^sha256:[0-9a-f]{64}$')
_SECTION_RE = re.compile(r'^\s*\[([^\]]+)\]\s*$')
_DEPS_ASSIGN_RE = re.compile(r'^\s*dependencies\s*=\s*(.*)$')

_REPORT_BODY_KEYS = frozenset((
    'format',
    'blueprint_revision',
    'blueprint_digest',
    'manifest_digest',
    'pyproject_sha256',
    'runtime_dependencies',
    'runtime_dependency_count',
    'lock_file_sha256',
    'locked_runtime',
    'locked_wheel_count',
    'locked_wheels',
    'artifacts_dir_present',
    'artifacts_required',
    'verified_artifact_count',
    'missing_artifact_filenames',
    'maturity',
))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _file_sha256_hex(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _strip_toml_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_double and ch == '\\':
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == '#' and not in_single and not in_double:
            return line[:idx]
    return line


def _has_unquoted_rbracket(text: str) -> bool:
    in_single = False
    in_double = False
    escaped = False
    for ch in text:
        if escaped:
            escaped = False
            continue
        if in_double and ch == '\\':
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ']' and not in_single and not in_double:
            return True
    return False


def _parse_pyproject_runtime_dependencies(pyproject_path: Path) -> list:
    """Minimal Python 3.9+ stdlib parser for `[project].dependencies` in pyproject.toml."""
    _require(not pyproject_path.is_symlink(), 'lock-baseline-symlink-rejected')
    _require(pyproject_path.is_file(), 'lock-baseline-pyproject-missing')
    lines = pyproject_path.read_text(encoding='utf-8').splitlines()

    in_project = False
    found_project = False
    collecting = False
    buf_parts = []
    deps_found = False

    for raw_line in lines:
        line = _strip_toml_comment(raw_line).strip()
        if not line:
            continue
        if not collecting:
            sec_match = _SECTION_RE.match(line)
            if sec_match is not None:
                in_project = sec_match.group(1).strip() == 'project'
                if in_project:
                    found_project = True
                continue
            if not in_project:
                continue
            dep_match = _DEPS_ASSIGN_RE.match(line)
            if dep_match is not None:
                _require(not deps_found, 'lock-baseline-duplicate-dependencies-key')
                deps_found = True
                rhs = dep_match.group(1).strip()
                _require(rhs.startswith('['), 'lock-baseline-dependencies-not-list')
                buf_parts.append(rhs)
                collecting = not _has_unquoted_rbracket(rhs)
        else:
            buf_parts.append(line)
            if _has_unquoted_rbracket(line):
                collecting = False

    _require(found_project, 'lock-baseline-pyproject-project-section-missing')
    _require(deps_found, 'lock-baseline-pyproject-dependencies-missing')
    _require(not collecting, 'lock-baseline-pyproject-dependencies-unterminated')

    joined = ' '.join(buf_parts).strip()
    _require(joined.startswith('[') and joined.endswith(']'), 'lock-baseline-dependencies-not-list')
    inner = joined[1:-1].strip()
    if not inner:
        return []
    # Any non-empty content inside `[project].dependencies = [...]` must fail closed.
    raw_items = [part.strip() for part in inner.split(',')]
    cleaned = [part.strip('"').strip("'") for part in raw_items if part]
    non_empty = [item for item in cleaned if item]
    _require(len(non_empty) > 0, 'lock-baseline-invalid-dependency-entry')
    return non_empty


def _validate_safe_filename(filename: object, reason_prefix: str) -> str:
    _require(type(filename) is str and bool(filename), f'{reason_prefix}-filename')
    _require(
        '/' not in filename and '\\' not in filename and filename not in ('.', '..') and Path(filename).name == filename,
        'lock-baseline-unsafe-artifact-filename',
    )
    return filename


def _validate_lock_entry(entry: object, *, require_license: bool, require_platform: bool, prefix: str) -> dict:
    _require(type(entry) is dict, f'{prefix}-shape')
    name = entry.get('name')
    version = entry.get('version')
    sha256_hex = entry.get('sha256')
    size = entry.get('size')
    _require(type(name) is str and bool(name), f'{prefix}-name')
    _require(type(version) is str and bool(version), f'{prefix}-version')
    filename = _validate_safe_filename(entry.get('filename'), prefix)
    _require(type(sha256_hex) is str and _HEX64_RE.fullmatch(sha256_hex) is not None, f'{prefix}-sha256')
    _require(type(size) is int and size > 0, f'{prefix}-size')

    normalized = {
        'name': name,
        'version': version,
        'filename': filename,
        'sha256': sha256_hex,
        'size': size,
    }
    if require_platform:
        platform = entry.get('platform')
        _require(type(platform) is str and bool(platform), f'{prefix}-platform')
        normalized['platform'] = platform
    if require_license:
        lic = entry.get('license')
        _require(type(lic) is str and bool(lic), f'{prefix}-license')
        normalized['license'] = lic
    return normalized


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


def collect_dependency_lock_baseline(
    repo_root: Path,
    *,
    require_artifacts: bool = False,
) -> dict:
    """Collect and fail-closed verify the repository's dependency lock baseline."""
    root = Path(repo_root).resolve(strict=True)
    pyproject_path = root / 'pyproject.toml'
    lock_path = root / 'tools' / 'contract' / 'requirements.lock'
    artifacts_dir = root / 'tools' / 'contract' / 'artifacts'

    runtime_deps = _parse_pyproject_runtime_dependencies(pyproject_path)
    _require(len(runtime_deps) == 0, f'lock-baseline-unlocked-runtime-dependency:{",".join(runtime_deps)}')
    pyproject_sha256 = 'sha256:' + _file_sha256_hex(pyproject_path)

    _require(not lock_path.is_symlink(), 'lock-baseline-symlink-rejected')
    _require(lock_path.is_file(), 'lock-baseline-requirements-lock-missing')
    lock_file_sha256 = 'sha256:' + _file_sha256_hex(lock_path)

    try:
        lock_doc = json.loads(lock_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise ValueError('lock-baseline-invalid-json') from exc

    _require(type(lock_doc) is dict, 'lock-baseline-lock-shape')
    locked_runtime = _validate_lock_entry(
        lock_doc.get('runtime'),
        require_license=False,
        require_platform=True,
        prefix='lock-baseline-runtime',
    )
    wheels_raw = lock_doc.get('wheels')
    _require(type(wheels_raw) is list and len(wheels_raw) > 0, 'lock-baseline-wheels-empty')

    seen_names = set()
    seen_filenames = {locked_runtime['filename']}
    locked_wheels = []
    for raw_wheel in wheels_raw:
        wheel = _validate_lock_entry(
            raw_wheel,
            require_license=True,
            require_platform=False,
            prefix='lock-baseline-wheel',
        )
        _require(wheel['name'] not in seen_names, f"lock-baseline-duplicate-wheel:{wheel['name']}")
        _require(wheel['filename'] not in seen_filenames, f"lock-baseline-duplicate-filename:{wheel['filename']}")
        seen_names.add(wheel['name'])
        seen_filenames.add(wheel['filename'])
        locked_wheels.append(wheel)
    locked_wheels.sort(key=lambda item: (item['name'], item['version']))

    if artifacts_dir.is_symlink():
        raise ValueError('lock-baseline-symlink-rejected')
    artifacts_dir_present = artifacts_dir.is_dir()
    if require_artifacts:
        _require(artifacts_dir_present, 'lock-baseline-artifacts-dir-missing')

    verified_artifact_count = 0
    missing_artifact_filenames = []
    all_entries = [locked_runtime] + locked_wheels
    artifacts_root_resolved: Optional[Path] = artifacts_dir.resolve(strict=True) if artifacts_dir_present else None

    for entry in sorted(all_entries, key=lambda item: item['filename']):
        fname = entry['filename']
        if not artifacts_dir_present:
            missing_artifact_filenames.append(fname)
            continue
        candidate = artifacts_dir / fname
        if candidate.is_symlink():
            raise ValueError('lock-baseline-symlink-rejected')
        if not candidate.exists():
            if require_artifacts:
                raise ValueError(f'lock-baseline-artifact-missing:{fname}')
            missing_artifact_filenames.append(fname)
            continue
        _require(candidate.is_file(), f'lock-baseline-artifact-not-regular-file:{fname}')
        resolved_candidate = candidate.resolve(strict=True)
        _require(
            artifacts_root_resolved is not None and resolved_candidate.parent == artifacts_root_resolved,
            'lock-baseline-artifact-path-escape',
        )
        actual_size = resolved_candidate.stat().st_size
        _require(actual_size == entry['size'], f'lock-baseline-artifact-size-mismatch:{fname}')
        actual_sha = _file_sha256_hex(resolved_candidate)
        _require(actual_sha == entry['sha256'], f'lock-baseline-artifact-sha256-mismatch:{fname}')
        verified_artifact_count += 1

    manifest = build_closure_manifest(root)
    body = {
        'format': DEPENDENCY_LOCK_BASELINE_FORMAT,
        'blueprint_revision': manifest['blueprint']['revision'],
        'blueprint_digest': manifest['blueprint']['digest'],
        'manifest_digest': manifest['manifest_digest'],
        'pyproject_sha256': pyproject_sha256,
        'runtime_dependencies': [],
        'runtime_dependency_count': 0,
        'lock_file_sha256': lock_file_sha256,
        'locked_runtime': locked_runtime,
        'locked_wheel_count': len(locked_wheels),
        'locked_wheels': locked_wheels,
        'artifacts_dir_present': artifacts_dir_present,
        'artifacts_required': bool(require_artifacts),
        'verified_artifact_count': verified_artifact_count,
        'missing_artifact_filenames': missing_artifact_filenames,
        'maturity': _honest_maturity(),
    }
    return dict(body, lock_baseline_digest=_canonical_digest(body))


def verify_lock_baseline_report(report: dict) -> dict:
    """Offline fail-closed verification of a dependency lock baseline report."""
    _require(type(report) is dict, 'lock-baseline-report-shape')
    declared_digest = report.get('lock_baseline_digest')
    _require(
        type(declared_digest) is str and _SHA256_PREFIX_RE.fullmatch(declared_digest) is not None,
        'lock-baseline-report-digest-format',
    )
    body = {k: v for k, v in report.items() if k != 'lock_baseline_digest'}
    _require(set(body.keys()) == _REPORT_BODY_KEYS, 'lock-baseline-report-keys')
    _require(body['format'] == DEPENDENCY_LOCK_BASELINE_FORMAT, 'lock-baseline-report-format')

    for digest_key in ('blueprint_digest', 'manifest_digest', 'pyproject_sha256', 'lock_file_sha256'):
        val = body[digest_key]
        _require(type(val) is str and _SHA256_PREFIX_RE.fullmatch(val) is not None, f'lock-baseline-report-{digest_key}')
    _require(type(body['blueprint_revision']) is str and bool(body['blueprint_revision']), 'lock-baseline-report-blueprint')

    _require(
        type(body['runtime_dependencies']) is list
        and body['runtime_dependencies'] == []
        and type(body['runtime_dependency_count']) is int
        and body['runtime_dependency_count'] == 0,
        'lock-baseline-report-runtime-deps',
    )
    norm_rt = _validate_lock_entry(
        body['locked_runtime'],
        require_license=False,
        require_platform=True,
        prefix='lock-baseline-report-runtime',
    )
    _require(set(body['locked_runtime'].keys()) == set(norm_rt.keys()), 'lock-baseline-report-runtime-keys')

    wheels = body['locked_wheels']
    _require(type(wheels) is list and len(wheels) > 0, 'lock-baseline-report-wheels')
    _require(type(body['locked_wheel_count']) is int and body['locked_wheel_count'] == len(wheels), 'lock-baseline-report-wheel-count')
    seen_names = set()
    seen_filenames = {norm_rt['filename']}
    for wheel in wheels:
        norm_w = _validate_lock_entry(wheel, require_license=True, require_platform=False, prefix='lock-baseline-report-wheel')
        _require(set(wheel.keys()) == set(norm_w.keys()), 'lock-baseline-report-wheel-keys')
        _require(norm_w['name'] not in seen_names, 'lock-baseline-report-duplicate-wheel')
        _require(norm_w['filename'] not in seen_filenames, 'lock-baseline-report-duplicate-filename')
        seen_names.add(norm_w['name'])
        seen_filenames.add(norm_w['filename'])

    _require(type(body['artifacts_dir_present']) is bool, 'lock-baseline-report-artifacts-present')
    _require(type(body['artifacts_required']) is bool, 'lock-baseline-report-artifacts-required')
    _require(type(body['verified_artifact_count']) is int and body['verified_artifact_count'] >= 0, 'lock-baseline-report-verified-count')
    missing = body['missing_artifact_filenames']
    _require(type(missing) is list and all(type(x) is str and bool(x) for x in missing), 'lock-baseline-report-missing-list')
    _require(len(set(missing)) == len(missing), 'lock-baseline-report-duplicate-missing')
    _require(set(missing) <= seen_filenames, 'lock-baseline-report-unknown-missing-artifact')

    total_expected = 1 + len(wheels)
    _require(body['verified_artifact_count'] + len(missing) == total_expected, 'lock-baseline-report-artifact-accounting')
    if body['artifacts_required']:
        _require(
            body['artifacts_dir_present'] is True and len(missing) == 0 and body['verified_artifact_count'] == total_expected,
            'lock-baseline-report-missing-required-artifacts',
        )
    if not body['artifacts_dir_present']:
        _require(
            body['verified_artifact_count'] == 0 and set(missing) == seen_filenames,
            'lock-baseline-report-artifacts-dir-contradiction',
        )

    expected_maturity = _honest_maturity()
    actual_maturity = body['maturity']
    _require(
        type(actual_maturity) is dict
        and set(actual_maturity.keys()) == set(expected_maturity.keys())
        and all(type(actual_maturity[k]) is type(v) and actual_maturity[k] == v for k, v in expected_maturity.items()),
        'lock-baseline-report-maturity-violation',
    )
    expected_digest = _canonical_digest(body)
    _require(declared_digest == expected_digest, 'lock-baseline-report-digest-tampered')

    return {
        'verified': True,
        'lock_baseline_digest': declared_digest,
        'manifest_digest': body['manifest_digest'],
        'locked_wheel_count': body['locked_wheel_count'],
        'verified_artifact_count': body['verified_artifact_count'],
        'maturity': body['maturity'],
    }


def verify_runtime_candidate_lock(lock_path: Path) -> dict:
    """Fail-closed verification of a multi-platform runtime candidate lock (e.g. A2)."""
    path = Path(lock_path)
    _require(not path.is_symlink(), 'runtime-lock-symlink-rejected')
    _require(path.is_file(), 'runtime-lock-missing')
    lock_sha256 = 'sha256:' + _file_sha256_hex(path)

    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise ValueError('runtime-lock-invalid-json') from exc

    _require(type(doc) is dict and set(doc.keys()) == _RUNTIME_LOCK_TOP_KEYS, 'runtime-lock-top-keys')
    _require(doc['format'] == RUNTIME_CANDIDATE_LOCK_FORMAT, 'runtime-lock-format')
    _require(doc['stack_option'] in ('A1', 'A2', 'A3'), 'runtime-lock-stack-option')
    _require(type(doc['stack_description']) is str and bool(doc['stack_description']), 'runtime-lock-description')
    _require(type(doc['target_python']) is str and bool(doc['target_python']), 'runtime-lock-target-python')
    _require(doc['lock_status'] == 'candidate_locked_pending_gate', 'runtime-lock-status-violation')

    maturity = doc['maturity']
    _require(
        type(maturity) is dict
        and set(maturity.keys()) == set(_RUNTIME_LOCK_MATURITY.keys())
        and all(type(maturity[k]) is type(v) and maturity[k] == v for k, v in _RUNTIME_LOCK_MATURITY.items()),
        'runtime-lock-maturity-violation',
    )

    platforms = doc['target_platforms']
    _require(
        type(platforms) is list and len(platforms) > 0 and all(type(p) is str and bool(p) for p in platforms),
        'runtime-lock-target-platforms',
    )
    _require(len(set(platforms)) == len(platforms), 'runtime-lock-duplicate-platform')
    platform_set = set(platforms)

    direct_packages = doc['direct_packages']
    _require(
        type(direct_packages) is list
        and len(direct_packages) > 0
        and all(type(p) is str and bool(p) for p in direct_packages)
        and len(set(direct_packages)) == len(direct_packages),
        'runtime-lock-direct-packages',
    )
    direct_set = set(direct_packages)

    packages = doc['packages']
    _require(type(packages) is list and len(packages) > 0, 'runtime-lock-packages-empty')

    by_name = {}
    declared_direct_roles = set()
    for pkg in packages:
        _require(type(pkg) is dict and set(pkg.keys()) == _RUNTIME_PKG_KEYS, 'runtime-lock-package-keys')
        name = pkg['name']
        _require(type(name) is str and bool(name), 'runtime-lock-package-name')
        _require(name not in by_name, f'runtime-lock-duplicate-package:{name}')
        _require(type(pkg['version']) is str and bool(pkg['version']), f'runtime-lock-package-version:{name}')
        role = pkg['role']
        _require(role in ('direct', 'transitive'), f'runtime-lock-package-role:{name}')
        if role == 'direct':
            declared_direct_roles.add(name)
        lic = pkg['license']
        _require(type(lic) is str and lic in _ALLOWED_RUNTIME_LICENSES, f'runtime-lock-disallowed-license:{name}:{lic}')
        _require(type(pkg['requires_python']) is str and bool(pkg['requires_python']), f'runtime-lock-requires-python:{name}')
        _require(
            type(pkg['project_url']) is str and pkg['project_url'].startswith('https://'),
            f'runtime-lock-project-url:{name}',
        )
        _require(type(pkg['adapter_boundary']) is str and bool(pkg['adapter_boundary']), f'runtime-lock-adapter-boundary:{name}')

        reqs = pkg['requires']
        _require(
            type(reqs) is list and all(type(r) is str and bool(r) for r in reqs) and len(set(reqs)) == len(reqs),
            f'runtime-lock-requires:{name}',
        )
        _require(name not in reqs, f'runtime-lock-self-dependency:{name}')

        wbp = pkg['wheels_by_platform']
        _require(type(wbp) is dict and set(wbp.keys()) == platform_set, f'runtime-lock-platform-coverage:{name}')
        for plat, wh in wbp.items():
            _require(type(wh) is dict and set(wh.keys()) == _RUNTIME_WHEEL_KEYS, f'runtime-lock-wheel-keys:{name}:{plat}')
            fname = _validate_safe_filename(wh['filename'], f'runtime-lock-wheel:{name}:{plat}')
            _require(fname.endswith('.whl'), f'runtime-lock-wheel-extension:{name}:{plat}')
            _require(
                type(wh['url']) is str and wh['url'].startswith('https://files.pythonhosted.org/'),
                f'runtime-lock-wheel-url:{name}:{plat}',
            )
            _require(
                type(wh['sha256']) is str and _HEX64_RE.fullmatch(wh['sha256']) is not None,
                f'runtime-lock-wheel-sha256:{name}:{plat}',
            )
            _require(type(wh['size']) is int and wh['size'] > 0, f'runtime-lock-wheel-size:{name}:{plat}')
        by_name[name] = pkg

    _require(declared_direct_roles == direct_set, 'runtime-lock-direct-role-mismatch')

    # Verify closed dependency graph and zero orphan packages.
    for name, pkg in by_name.items():
        for dep in pkg['requires']:
            _require(dep in by_name, f'runtime-lock-unclosed-dependency:{name}->{dep}')

    reachable = set()
    stack = list(direct_set)
    while stack:
        curr = stack.pop()
        if curr in reachable:
            continue
        reachable.add(curr)
        stack.extend(by_name[curr]['requires'])
    _require(reachable == set(by_name.keys()), 'runtime-lock-orphan-package')

    summary_body = {
        'verified': True,
        'runtime_lock_sha256': lock_sha256,
        'stack_option': doc['stack_option'],
        'target_python': doc['target_python'],
        'target_platforms': sorted(platforms),
        'direct_package_count': len(direct_set),
        'total_package_count': len(by_name),
        'lock_status': doc['lock_status'],
        'maturity': maturity,
    }
    return dict(summary_body, runtime_lock_summary_digest=_canonical_digest(summary_body))
