"""Reproducible no-Git isolated runtime & evidence verification helper (CT607).

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: verifies reproducible local execution without .git; does NOT
constitute formal ContractArtifactGate, ApplicationDependencyLockGate,
DeploymentQualificationGate, or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import List, Optional, Tuple

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)


_REQUIRED_RELATIVE_DIRS: Tuple[str, ...] = (
    'src/veronica',
    'spec/contract/source_inputs',
    'modules',
    'extensions/skills',
)

_REQUIRED_RELATIVE_FILES: Tuple[str, ...] = (
    'pyproject.toml',
    'plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md',
)


def _ignore_pycache(directory: str, names: List[str]) -> List[str]:
    return [name for name in names if name == '__pycache__' or name.endswith('.pyc') or name.endswith('.pyo')]


def _iter_runtime_files(repo_root: Path) -> List[Tuple[str, Path]]:
    root = Path(repo_root).resolve()
    items: List[Tuple[str, Path]] = []
    for rel_file in _REQUIRED_RELATIVE_FILES:
        path = (root / rel_file).resolve()
        if not path.is_file():
            raise ValueError(f'missing-reproducible-file:{rel_file}')
        items.append((rel_file, path))

    for rel_dir in _REQUIRED_RELATIVE_DIRS:
        base = (root / rel_dir).resolve()
        if not base.is_dir():
            raise ValueError(f'missing-reproducible-dir:{rel_dir}')
        for path in sorted(base.rglob('*')):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root)
            if '__pycache__' in rel_path.parts or rel_path.suffix in ('.pyc', '.pyo'):
                continue
            items.append((rel_path.as_posix(), path))

    items.sort(key=lambda pair: pair[0])
    return items


def compute_runtime_source_tree_digest(repo_root: Path) -> dict:
    """Compute a deterministic SHA-256 tree digest of the minimal self-contained runtime subset."""
    entries = []
    for rel, path in _iter_runtime_files(repo_root):
        digest = 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
        entries.append({'path': rel, 'digest': digest})
    raw = json.dumps(entries, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return {
        'file_count': len(entries),
        'source_tree_digest': 'sha256:' + hashlib.sha256(raw).hexdigest(),
    }


def _stage_no_git_copy(repo_root: Path, target_root: Path) -> None:
    root = Path(repo_root).resolve()
    for rel_file in _REQUIRED_RELATIVE_FILES:
        src = root / rel_file
        if not src.is_file():
            raise ValueError(f'missing-reproducible-file:{rel_file}')
        dst = target_root / rel_file
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    for rel_dir in _REQUIRED_RELATIVE_DIRS:
        src_dir = root / rel_dir
        if not src_dir.is_dir():
            raise ValueError(f'missing-reproducible-dir:{rel_dir}')
        shutil.copytree(src_dir, target_root / rel_dir, ignore=_ignore_pycache)

    if (target_root / '.git').exists():
        raise ValueError('isolated-copy-contains-git')


def _run_verify_evidence_subprocess(
    repo_root: Path,
    data_dir: Path,
    *,
    python_executable: str,
    timeout_seconds: int,
) -> dict:
    env = dict(os.environ)
    env['PYTHONPATH'] = os.pathsep.join([
        str((repo_root / 'src').resolve()),
        str((repo_root / 'spec' / 'contract' / 'source_inputs').resolve()),
    ])
    proc = subprocess.run(
        [
            python_executable,
            '-B',
            '-m',
            'veronica.cli',
            'verify-evidence',
            '--repo-root',
            str(repo_root),
            '--data-dir',
            str(data_dir),
        ],
        cwd=str(repo_root),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f'reproducible-subprocess-failed:{proc.returncode}:{proc.stderr.strip()}')
    return json.loads(proc.stdout)


def verify_reproducible_without_git(
    repo_root: Path,
    *,
    python_executable: Optional[str] = None,
    timeout_seconds: int = 60,
) -> dict:
    """Stage a .git-free isolated copy and verify byte-for-byte identical tree & evidence digests."""
    root = Path(repo_root).resolve()
    py_exe = python_executable or sys.executable
    host_tree = compute_runtime_source_tree_digest(root)

    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        isolated_repo = tmp / 'isolated_veronica'
        isolated_repo.mkdir(parents=True, exist_ok=True)
        _stage_no_git_copy(root, isolated_repo)

        isolated_has_git = (isolated_repo / '.git').exists()
        if isolated_has_git:
            raise ValueError('isolated-copy-contains-git')

        isolated_tree = compute_runtime_source_tree_digest(isolated_repo)
        if isolated_tree != host_tree:
            raise ValueError('reproducible-source-tree-digest-mismatch')

        host_evidence = _run_verify_evidence_subprocess(
            root, tmp / 'host_data', python_executable=py_exe, timeout_seconds=timeout_seconds,
        )
        isolated_evidence = _run_verify_evidence_subprocess(
            isolated_repo, tmp / 'isolated_data', python_executable=py_exe, timeout_seconds=timeout_seconds,
        )
        if host_evidence['bundle_digest'] != isolated_evidence['bundle_digest']:
            raise ValueError('reproducible-evidence-digest-mismatch')

        return {
            'format': 'veronica-ap00-reproducible-no-git-check-v1',
            'isolated_has_git': False,
            'file_count': host_tree['file_count'],
            'source_tree_digest': host_tree['source_tree_digest'],
            'source_tree_digest_matched': True,
            'evidence_bundle_digest': isolated_evidence['bundle_digest'],
            'evidence_bundle_digest_matched': True,
            'maturity': {
                'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
                'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
                'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
                'deployment_qualified': False,
                'production_approved': PRODUCTION_APPROVED,
            },
        }
