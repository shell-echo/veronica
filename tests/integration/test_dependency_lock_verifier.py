"""Integration tests for CT665 automated dependency lock baseline verifier and CLI."""

from __future__ import annotations

import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout

from veronica.cli import main as cli_main
from veronica.dependency_lock_verifier import (
    DEPENDENCY_LOCK_BASELINE_FORMAT,
    collect_dependency_lock_baseline,
    verify_lock_baseline_report,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_synthetic_repo(tmp_dir: Path, *, include_artifacts: bool = True) -> Path:
    """Create a minimal synthetic repo for negative fail-closed lock/artifact tests."""
    repo = tmp_dir / 'repo'
    repo.mkdir()
    shutil.copy2(REPO_ROOT / 'pyproject.toml', repo / 'pyproject.toml')

    tc_dir = repo / 'tools' / 'contract'
    tc_dir.mkdir(parents=True)

    rt_bytes = b'fake-cpython-runtime-tarball'
    wh_bytes = b'fake-wheel-bytes'
    lock_doc = {
        'runtime': {
            'name': 'CPython',
            'version': '3.13.16',
            'platform': 'aarch64-apple-darwin',
            'filename': 'cpython-3.13.16-test.tar.gz',
            'sha256': hashlib.sha256(rt_bytes).hexdigest(),
            'size': len(rt_bytes),
        },
        'wheels': [
            {
                'name': 'jsonschema',
                'version': '4.26.0',
                'license': 'MIT',
                'filename': 'jsonschema-4.26.0-py3-none-any.whl',
                'sha256': hashlib.sha256(wh_bytes).hexdigest(),
                'size': len(wh_bytes),
            }
        ],
    }
    (tc_dir / 'requirements.lock').write_text(json.dumps(lock_doc, indent=2), encoding='utf-8')
    if include_artifacts:
        art = tc_dir / 'artifacts'
        art.mkdir()
        (art / 'cpython-3.13.16-test.tar.gz').write_bytes(rt_bytes)
        (art / 'jsonschema-4.26.0-py3-none-any.whl').write_bytes(wh_bytes)
    return repo


class TestDependencyLockBaselineVerifier(unittest.TestCase):
    def test_live_repo_baseline_and_offline_verification(self) -> None:
        report = collect_dependency_lock_baseline(REPO_ROOT, require_artifacts=False)
        self.assertEqual(report['format'], DEPENDENCY_LOCK_BASELINE_FORMAT)
        self.assertEqual(report['runtime_dependencies'], [])
        self.assertEqual(report['runtime_dependency_count'], 0)
        self.assertEqual(report['locked_wheel_count'], 8)
        self.assertEqual(report['locked_runtime']['name'], 'CPython')
        self.assertEqual(report['locked_runtime']['version'], '3.13.16')
        self.assertFalse(report['maturity']['formal_contract_gate_passed'])
        self.assertFalse(report['maturity']['application_dependency_lock_passed'])
        self.assertFalse(report['maturity']['production_approved'])
        self.assertEqual(report['maturity']['original_parents_open'], 8600)
        self.assertEqual(report['maturity']['r36_49_formal_status'], 'not_executed')

        verified = verify_lock_baseline_report(report)
        self.assertTrue(verified['verified'])
        self.assertEqual(verified['lock_baseline_digest'], report['lock_baseline_digest'])
        self.assertEqual(verified['manifest_digest'], report['manifest_digest'])

    def test_live_repo_cli_roundtrip_and_optional_artifacts(self) -> None:
        has_local_artifacts = (REPO_ROOT / 'tools' / 'contract' / 'artifacts').is_dir()
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / 'lock_report.json'
            argv = [
                'verify-lock-baseline',
                '--repo-root', str(REPO_ROOT),
                '--output', str(out_file),
            ]
            if has_local_artifacts:
                argv.append('--require-artifacts')

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(argv)
            self.assertEqual(rc, 0)
            written = json.loads(out_file.read_text(encoding='utf-8'))
            if has_local_artifacts:
                self.assertEqual(written['verified_artifact_count'], 9)
                self.assertEqual(written['missing_artifact_filenames'], [])
                self.assertTrue(written['artifacts_required'])
            else:
                self.assertEqual(written['verified_artifact_count'], 0)
                self.assertEqual(len(written['missing_artifact_filenames']), 9)
                self.assertFalse(written['artifacts_required'])

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(['verify-lock-baseline', '--verify-file', str(out_file)])
            self.assertEqual(rc2, 0)
            v_out = json.loads(buf2.getvalue())
            self.assertTrue(v_out['verified'])
            self.assertEqual(v_out['lock_baseline_digest'], written['lock_baseline_digest'])

            with self.assertRaisesRegex(ValueError, 'verify-file-cannot-combine-with-build-options'):
                cli_main(['verify-lock-baseline', '--verify-file', str(out_file), '--require-artifacts'])

    def test_unlocked_runtime_dependency_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _make_synthetic_repo(Path(td), include_artifacts=True)
            pyproject = repo / 'pyproject.toml'
            pyproject.write_text(
                pyproject.read_text(encoding='utf-8').replace('dependencies = []', 'dependencies = [\n  "fastapi>=0.115",\n]'),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'lock-baseline-unlocked-runtime-dependency'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

    def test_tampered_artifact_sha256_and_missing_required_artifact_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _make_synthetic_repo(Path(td), include_artifacts=True)
            wh_path = repo / 'tools' / 'contract' / 'artifacts' / 'jsonschema-4.26.0-py3-none-any.whl'
            wh_path.write_bytes(b'X' * len(wh_path.read_bytes()))
            with self.assertRaisesRegex(ValueError, 'lock-baseline-artifact-sha256-mismatch'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            wh_path.unlink()
            with self.assertRaisesRegex(ValueError, 'lock-baseline-artifact-missing'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

    def test_symlink_and_unsafe_filename_rejected_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _make_synthetic_repo(tmp, include_artifacts=True)
            wh_path = repo / 'tools' / 'contract' / 'artifacts' / 'jsonschema-4.26.0-py3-none-any.whl'
            outside = tmp / 'outside.whl'
            outside.write_bytes(wh_path.read_bytes())
            wh_path.unlink()
            wh_path.symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'lock-baseline-symlink-rejected'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            lock_path = repo / 'tools' / 'contract' / 'requirements.lock'
            doc = json.loads(lock_path.read_text(encoding='utf-8'))
            doc['wheels'][0]['filename'] = '../escape.whl'
            lock_path.write_text(json.dumps(doc), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-unsafe-artifact-filename'):
                collect_dependency_lock_baseline(repo, require_artifacts=False)

    def test_offline_report_tampering_and_maturity_forgery_rejected(self) -> None:
        report = collect_dependency_lock_baseline(REPO_ROOT, require_artifacts=False)

        tampered_digest = copy.deepcopy(report)
        tampered_digest['locked_wheel_count'] = 99
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-wheel-count'):
            verify_lock_baseline_report(tampered_digest)

        tampered_manifest = copy.deepcopy(report)
        tampered_manifest['manifest_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-digest-tampered'):
            verify_lock_baseline_report(tampered_manifest)

        forged_maturity = copy.deepcopy(report)
        forged_maturity['maturity']['application_dependency_lock_passed'] = True
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-maturity-violation'):
            verify_lock_baseline_report(forged_maturity)


if __name__ == '__main__':
    unittest.main()
