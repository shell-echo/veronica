"""Git-free self-contained C5 ContractManifest candidate builder and verifier for r36."""

from __future__ import annotations

import collections
import csv
from dataclasses import asdict, dataclass, field
from pathlib import Path
import re

from contract_subject_r36.subject import accepted_blueprint
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


CLOSURE_FORMAT = 'r36-c5-self-contained-closure-manifest-v1'
COMPATIBILITY_VERSION = 'veronica-contract-compat-v1'
ENCODING_VERSION = 'veronica-contract-c14n-v1'
APPLICATION_FACING_SURFACES = ('A01', 'A02', 'A03', 'A04', 'A05', 'A06', 'A07', 'A08')
PUBLIC_EXTENSION_STABLE_TARGETS = ()

ALLOWED_EXTENSIONS = frozenset(('.py', '.json', '.md'))
VALID_ROLES = frozenset(('implementation', 'conformance', 'schema', 'doc'))
VALID_C4_STATUSES = frozenset((
    'migrated_r36_core',
    'migrated_r36_partial',
    'pending_c4_r36_migration',
    'reference_only',
    'excluded',
))
TOP_KEYS = frozenset((
    'format',
    'compatibility_version',
    'encoding_version',
    'blueprint',
    'application_facing_surfaces',
    'public_extension_stable_targets',
    'c4_migration_summary',
    'package_count',
    'file_count',
    'packages',
    'contract_issued',
    'gate_passed',
))
PKG_KEYS = frozenset(('package', 'route_buckets', 'file_count', 'package_digest', 'files'))
FILE_KEYS = frozenset(('path', 'role', 'sha256', 'length'))
DIGEST_RE = re.compile(r'^sha256:[a-f0-9]{64}$')
PKG_NAME_RE = re.compile(r'^[A-Za-z0-9_]+$')

SOURCE_INVENTORY_REL = Path('plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv')
CANDIDATE_SELECTION_REL = Path('plans/contract_foundation/traceability/r36_c4_candidate_selection.csv')
SOURCE_INPUTS_REL = Path('spec/contract/source_inputs')


@dataclass(frozen=True)
class ClosureVerificationResult:
    state: str
    reason: str
    manifest_digest: str
    package_count: int
    file_count: int
    contract_issued: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _role_for(path: Path) -> str:
    if path.suffix == '.json':
        return 'schema'
    if path.suffix == '.md':
        return 'doc'
    if path.name.startswith('test_'):
        return 'conformance'
    return 'implementation'


def _ensure_safe_subpath(root: Path, rel_path: Path, *, missing_reason: str):
    current = root
    for part in rel_path.parts:
        _require(part not in ('', '.', '..'), 'closure-unsafe-path')
        current = current / part
        if current.is_symlink():
            raise ValueError('closure-unsafe-path')
        _require(current.exists(), missing_reason)
    resolved = current.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ValueError('closure-unsafe-path') from error
    return current


def _load_csv_rows(root: Path, rel_path: Path, *, reason: str):
    path = _ensure_safe_subpath(root, rel_path, missing_reason=reason)
    _require(path.is_file() and not path.is_symlink(), reason)
    with path.open('r', encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def _load_canonical_packages(root: Path):
    rows = _load_csv_rows(root, SOURCE_INVENTORY_REL, reason='closure-inventory-missing')
    packages = []
    seen = set()
    for row in rows:
        name = row.get('module', '')
        tier = row.get('tier', '')
        _require(
            type(name) is str and PKG_NAME_RE.fullmatch(name) is not None and name not in seen,
            'closure-inventory-duplicate',
        )
        seen.add(name)
        if tier == 'r36_canonical':
            packages.append((name, row.get('route_buckets', '')))
    _require(len(packages) > 0, 'closure-no-canonical-packages')
    packages.sort(key=lambda item: item[0])
    return packages


def _load_c4_migration_summary(root: Path):
    rows = _load_csv_rows(root, CANDIDATE_SELECTION_REL, reason='closure-candidate-ledger-missing')
    _require(len(rows) > 0, 'closure-candidate-ledger-empty')
    seen = set()
    counts = collections.Counter()
    for row in rows:
        cand = row.get('candidate', '')
        status = row.get('c4_status', '')
        _require(type(cand) is str and bool(cand) and cand not in seen, 'closure-candidate-ledger-duplicate')
        _require(status in VALID_C4_STATUSES, 'closure-candidate-ledger-status')
        seen.add(cand)
        counts[status] += 1
    summary = {
        'total_legacy_candidates': len(rows),
        'migrated_r36_core': counts['migrated_r36_core'],
        'migrated_r36_partial': counts['migrated_r36_partial'],
        'pending_c4_r36_migration': counts['pending_c4_r36_migration'],
        'reference_only': counts['reference_only'],
        'excluded': counts['excluded'],
    }
    _require(
        sum(summary[k] for k in VALID_C4_STATUSES) == summary['total_legacy_candidates'],
        'closure-candidate-ledger-status',
    )
    return summary


def _scan_package_files(root: Path, pkg_name: str):
    _require(type(pkg_name) is str and PKG_NAME_RE.fullmatch(pkg_name) is not None, 'closure-unsafe-path')
    source_root = _ensure_safe_subpath(root, SOURCE_INPUTS_REL, missing_reason='closure-package-missing').resolve()
    pkg_dir = _ensure_safe_subpath(root, SOURCE_INPUTS_REL / pkg_name, missing_reason='closure-package-missing')
    _require(pkg_dir.is_dir() and not pkg_dir.is_symlink(), 'closure-package-missing')
    resolved_pkg = pkg_dir.resolve()
    _require(resolved_pkg.parent == source_root, 'closure-unsafe-path')

    entries = []
    for item in sorted(pkg_dir.rglob('*')):
        if '__pycache__' in item.parts or item.name == '.DS_Store':
            continue
        if item.is_symlink():
            raise ValueError('closure-unsafe-path')
        if item.is_dir():
            continue
        if item.suffix not in ALLOWED_EXTENSIONS:
            raise ValueError('closure-unexpected-extension')
        resolved_item = item.resolve()
        try:
            resolved_item.relative_to(resolved_pkg)
        except ValueError as error:
            raise ValueError('closure-unsafe-path') from error
        data = item.read_bytes()
        rel_posix = item.relative_to(root).as_posix()
        entries.append({
            'path': rel_posix,
            'role': _role_for(item),
            'sha256': sha256_digest(data),
            'length': len(data),
        })
    entries.sort(key=lambda e: e['path'])
    _require(len(entries) > 0, 'closure-empty-package')
    return entries


def _blueprint_dict(root: Path):
    bp = accepted_blueprint(root)
    raw = asdict(bp)
    raw['members'] = list(bp.members)
    raw['adrs'] = [[ident, dig] for ident, dig in bp.adrs]
    return raw


def build_closure_manifest(root) -> dict:
    """Build a deterministic, Git-free C5 ContractManifest candidate dictionary."""
    root_path = Path(root).resolve(strict=True)
    blueprint = _blueprint_dict(root_path)
    canonical_packages = _load_canonical_packages(root_path)
    c4_summary = _load_c4_migration_summary(root_path)

    package_entries = []
    total_files = 0
    for pkg_name, route_buckets in canonical_packages:
        files = _scan_package_files(root_path, pkg_name)
        total_files += len(files)
        package_entries.append({
            'package': pkg_name,
            'route_buckets': [b for b in route_buckets.split(';') if b],
            'file_count': len(files),
            'package_digest': sha256_digest(canonical_json(files)),
            'files': files,
        })

    body = {
        'format': CLOSURE_FORMAT,
        'compatibility_version': COMPATIBILITY_VERSION,
        'encoding_version': ENCODING_VERSION,
        'blueprint': blueprint,
        'application_facing_surfaces': list(APPLICATION_FACING_SURFACES),
        'public_extension_stable_targets': list(PUBLIC_EXTENSION_STABLE_TARGETS),
        'c4_migration_summary': c4_summary,
        'package_count': len(package_entries),
        'file_count': total_files,
        'packages': package_entries,
        'contract_issued': False,
        'gate_passed': False,
    }
    manifest_digest = sha256_digest(canonical_json(body))
    return dict(body, manifest_digest=manifest_digest)


def verify_closure_manifest(root, manifest: dict) -> ClosureVerificationResult:
    """Fail-closed verification of a C5 ContractManifest candidate without Git."""
    _require(type(manifest) is dict, 'closure-manifest-shape')
    declared_digest = manifest.get('manifest_digest')
    _require(type(declared_digest) is str and DIGEST_RE.fullmatch(declared_digest) is not None,
             'closure-manifest-digest')

    body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
    _require(set(body.keys()) == TOP_KEYS, 'closure-manifest-shape')
    _require(body.get('format') == CLOSURE_FORMAT, 'closure-manifest-format')
    _require(body.get('compatibility_version') == COMPATIBILITY_VERSION, 'closure-compat-version')
    _require(body.get('encoding_version') == ENCODING_VERSION, 'closure-encoding-version')
    _require(
        body.get('contract_issued') is False
        and body.get('gate_passed') is False
        and body.get('public_extension_stable_targets') == []
        and body.get('application_facing_surfaces') == list(APPLICATION_FACING_SURFACES),
        'closure-maturity-violation',
    )
    computed_digest = sha256_digest(canonical_json(body))
    _require(computed_digest == declared_digest, 'closure-manifest-digest')

    root_path = Path(root).resolve(strict=True)
    expected_blueprint = _blueprint_dict(root_path)
    _require(body.get('blueprint') == expected_blueprint, 'closure-blueprint-mismatch')

    expected_c4 = _load_c4_migration_summary(root_path)
    declared_c4 = body.get('c4_migration_summary')
    _require(
        type(declared_c4) is dict
        and all(type(v) is int for v in declared_c4.values())
        and declared_c4 == expected_c4,
        'closure-c4-summary-mismatch',
    )

    expected_packages = _load_canonical_packages(root_path)
    expected_pkg_map = {name: [b for b in buckets.split(';') if b] for name, buckets in expected_packages}

    declared_packages = body.get('packages')
    _require(
        type(body.get('package_count')) is int
        and type(body.get('file_count')) is int
        and type(declared_packages) is list
        and len(declared_packages) == body['package_count'],
        'closure-package-set-mismatch',
    )
    declared_pkg_names = [entry.get('package') for entry in declared_packages if type(entry) is dict]
    _require(
        len(declared_pkg_names) == len(declared_packages)
        and len(set(declared_pkg_names)) == len(declared_pkg_names)
        and declared_pkg_names == sorted(expected_pkg_map.keys()),
        'closure-package-set-mismatch',
    )

    total_files = 0
    for entry in declared_packages:
        _require(set(entry.keys()) == PKG_KEYS, 'closure-package-entry-shape')
        pkg_name = entry['package']
        _require(entry.get('route_buckets') == expected_pkg_map[pkg_name], 'closure-route-buckets-mismatch')
        declared_files = entry.get('files')
        _require(
            type(entry.get('file_count')) is int
            and type(declared_files) is list
            and len(declared_files) == entry['file_count'],
            'closure-file-count-mismatch',
        )
        actual_files = _scan_package_files(root_path, pkg_name)
        declared_by_path = {}
        declared_paths = []
        for fentry in declared_files:
            _require(
                type(fentry) is dict
                and set(fentry.keys()) == FILE_KEYS
                and type(fentry.get('path')) is str
                and fentry.get('role') in VALID_ROLES
                and type(fentry.get('sha256')) is str
                and DIGEST_RE.fullmatch(fentry['sha256']) is not None
                and type(fentry.get('length')) is int and fentry['length'] >= 0,
                'closure-file-entry-shape',
            )
            _require(fentry['path'] not in declared_by_path, 'closure-duplicate-file')
            declared_by_path[fentry['path']] = fentry
            declared_paths.append(fentry['path'])

        actual_by_path = {fentry['path']: fentry for fentry in actual_files}
        missing = set(declared_by_path.keys()) - set(actual_by_path.keys())
        extra = set(actual_by_path.keys()) - set(declared_by_path.keys())
        _require(not missing, 'closure-missing-files')
        _require(not extra, 'closure-extra-files')
        _require(declared_paths == [fentry['path'] for fentry in actual_files], 'closure-file-order-mismatch')
        for rel_path, expected_file in declared_by_path.items():
            actual_file = actual_by_path[rel_path]
            _require(
                actual_file['sha256'] == expected_file['sha256']
                and actual_file['length'] == expected_file['length']
                and actual_file['role'] == expected_file['role'],
                'closure-file-digest-mismatch',
            )
        expected_pkg_digest = sha256_digest(canonical_json(actual_files))
        _require(
            entry.get('package_digest') == expected_pkg_digest
            and sha256_digest(canonical_json(declared_files)) == expected_pkg_digest,
            'closure-package-digest-mismatch',
        )
        total_files += len(actual_files)

    _require(total_files == body['file_count'], 'closure-file-count-mismatch')
    return ClosureVerificationResult(
        state='verified',
        reason='closure-verified',
        manifest_digest=declared_digest,
        package_count=len(declared_packages),
        file_count=total_files,
    )
