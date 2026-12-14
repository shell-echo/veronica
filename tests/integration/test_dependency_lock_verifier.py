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
    _canonical_digest,
    collect_dependency_lock_baseline,
    verify_lock_baseline_report,
    verify_runtime_candidate_lock,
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
            with self.assertRaisesRegex(ValueError, 'verify-file-cannot-combine-with-build-options'):
                cli_main(['verify-lock-baseline', '--verify-file', str(out_file), '--output', str(out_file)])
            with self.assertRaisesRegex(ValueError, 'verify-file-cannot-combine-with-build-options'):
                cli_main(['verify-lock-baseline', '--verify-file', str(out_file), '--repo-root', str(REPO_ROOT)])

    def test_unlocked_runtime_dependency_and_pyproject_edge_cases_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _make_synthetic_repo(Path(td), include_artifacts=True)
            pyproject = repo / 'pyproject.toml'
            orig = pyproject.read_text(encoding='utf-8')

            # Multiline with extras brackets `[standard]` must still report unlocked dependency.
            pyproject.write_text(
                orig.replace('dependencies = []', 'dependencies = [\n  "fastapi[standard]>=0.115",\n]'),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'lock-baseline-unlocked-runtime-dependency'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            # Empty quoted entry must fail closed instead of returning [].
            pyproject.write_text(orig.replace('dependencies = []', 'dependencies = [""]'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-invalid-dependency-entry'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            # Duplicate dependencies key.
            pyproject.write_text(
                orig.replace('dependencies = []', 'dependencies = []\ndependencies = []'),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'lock-baseline-duplicate-dependencies-key'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            # Missing dependencies key.
            pyproject.write_text(orig.replace('dependencies = []', ''), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-pyproject-dependencies-missing'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            # Missing [project] section.
            pyproject.write_text('[build-system]\nrequires = []\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-pyproject-project-section-missing'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

    def test_tampered_artifact_size_sha256_duplicate_lock_and_missing_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _make_synthetic_repo(Path(td), include_artifacts=True)
            wh_path = repo / 'tools' / 'contract' / 'artifacts' / 'jsonschema-4.26.0-py3-none-any.whl'
            orig_bytes = wh_path.read_bytes()

            wh_path.write_bytes(orig_bytes + b'extra')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-artifact-size-mismatch'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            wh_path.write_bytes(b'X' * len(orig_bytes))
            with self.assertRaisesRegex(ValueError, 'lock-baseline-artifact-sha256-mismatch'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            wh_path.unlink()
            with self.assertRaisesRegex(ValueError, 'lock-baseline-artifact-missing'):
                collect_dependency_lock_baseline(repo, require_artifacts=True)

            lock_path = repo / 'tools' / 'contract' / 'requirements.lock'
            doc = json.loads(lock_path.read_text(encoding='utf-8'))
            dup_name = copy.deepcopy(doc)
            dup_name['wheels'].append(dict(doc['wheels'][0], filename='jsonschema-other.whl'))
            lock_path.write_text(json.dumps(dup_name), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-duplicate-wheel'):
                collect_dependency_lock_baseline(repo, require_artifacts=False)

            dup_fname = copy.deepcopy(doc)
            dup_fname['wheels'].append(dict(doc['wheels'][0], name='other-pkg'))
            lock_path.write_text(json.dumps(dup_fname), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-duplicate-filename'):
                collect_dependency_lock_baseline(repo, require_artifacts=False)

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

            # Symlinked requirements.lock and pyproject.toml must also fail closed.
            lock_path = repo / 'tools' / 'contract' / 'requirements.lock'
            outside_lock = tmp / 'outside.lock'
            outside_lock.write_text(lock_path.read_text(encoding='utf-8'), encoding='utf-8')
            lock_path.unlink()
            lock_path.symlink_to(outside_lock)
            with self.assertRaisesRegex(ValueError, 'lock-baseline-symlink-rejected'):
                collect_dependency_lock_baseline(repo, require_artifacts=False)
            lock_path.unlink()
            lock_path.write_text(outside_lock.read_text(encoding='utf-8'), encoding='utf-8')

            pyproject_path = repo / 'pyproject.toml'
            outside_pyp = tmp / 'outside_pyproject.toml'
            outside_pyp.write_text(pyproject_path.read_text(encoding='utf-8'), encoding='utf-8')
            pyproject_path.unlink()
            pyproject_path.symlink_to(outside_pyp)
            with self.assertRaisesRegex(ValueError, 'lock-baseline-symlink-rejected'):
                collect_dependency_lock_baseline(repo, require_artifacts=False)
            pyproject_path.unlink()
            pyproject_path.write_text(outside_pyp.read_text(encoding='utf-8'), encoding='utf-8')

            doc = json.loads(lock_path.read_text(encoding='utf-8'))
            doc['wheels'][0]['filename'] = '../escape.whl'
            lock_path.write_text(json.dumps(doc), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'lock-baseline-unsafe-artifact-filename'):
                collect_dependency_lock_baseline(repo, require_artifacts=False)

    def test_offline_report_tampering_rehashed_contradictions_and_maturity_forgery_rejected(self) -> None:
        report = collect_dependency_lock_baseline(REPO_ROOT, require_artifacts=False)

        def _rehash(mutated: dict) -> dict:
            body = {k: v for k, v in mutated.items() if k != 'lock_baseline_digest'}
            return dict(body, lock_baseline_digest=_canonical_digest(body))

        tampered_count = copy.deepcopy(report)
        tampered_count['locked_wheel_count'] = 99
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-wheel-count'):
            verify_lock_baseline_report(tampered_count)

        tampered_manifest = copy.deepcopy(report)
        tampered_manifest['manifest_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-digest-tampered'):
            verify_lock_baseline_report(tampered_manifest)

        forged_maturity = copy.deepcopy(report)
        forged_maturity['maturity']['application_dependency_lock_passed'] = True
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-maturity-violation'):
            verify_lock_baseline_report(_rehash(forged_maturity))

        # Re-hashed bool-as-int and int-as-bool type confusions must fail closed.
        bool_as_int = copy.deepcopy(report)
        bool_as_int['runtime_dependency_count'] = False
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-runtime-deps'):
            verify_lock_baseline_report(_rehash(bool_as_int))

        maturity_type = copy.deepcopy(report)
        maturity_type['maturity']['formal_contract_gate_passed'] = 0
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-maturity-violation'):
            verify_lock_baseline_report(_rehash(maturity_type))

        # Re-hashed duplicate wheel and extra entry key must fail closed.
        dup_wheel = copy.deepcopy(report)
        dup_wheel['locked_wheels'].append(copy.deepcopy(dup_wheel['locked_wheels'][0]))
        dup_wheel['locked_wheel_count'] = len(dup_wheel['locked_wheels'])
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-duplicate-wheel'):
            verify_lock_baseline_report(_rehash(dup_wheel))

        extra_key = copy.deepcopy(report)
        extra_key['locked_runtime']['extra'] = 'nope'
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-runtime-keys'):
            verify_lock_baseline_report(_rehash(extra_key))

        # Re-hashed contradictory artifacts_dir_present=False and bogus/duplicate missing filenames.
        contradict = copy.deepcopy(report)
        contradict['artifacts_dir_present'] = False
        contradict['artifacts_required'] = True
        contradict['verified_artifact_count'] = 1 + len(contradict['locked_wheels'])
        contradict['missing_artifact_filenames'] = []
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-missing-required-artifacts'):
            verify_lock_baseline_report(_rehash(contradict))

        contradict_unreq = copy.deepcopy(report)
        contradict_unreq['artifacts_dir_present'] = False
        contradict_unreq['artifacts_required'] = False
        contradict_unreq['verified_artifact_count'] = 1 + len(contradict_unreq['locked_wheels'])
        contradict_unreq['missing_artifact_filenames'] = []
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-artifacts-dir-contradiction'):
            verify_lock_baseline_report(_rehash(contradict_unreq))

        bogus_missing = copy.deepcopy(report)
        bogus_missing['artifacts_dir_present'] = False
        bogus_missing['artifacts_required'] = False
        bogus_missing['verified_artifact_count'] = 0
        bogus_missing['missing_artifact_filenames'] = [f'bogus-{i}.whl' for i in range(1 + len(bogus_missing['locked_wheels']))]
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-unknown-missing-artifact'):
            verify_lock_baseline_report(_rehash(bogus_missing))

        dup_missing = copy.deepcopy(report)
        dup_missing['artifacts_dir_present'] = False
        dup_missing['artifacts_required'] = False
        dup_missing['verified_artifact_count'] = 0
        dup_missing['missing_artifact_filenames'] = [dup_missing['locked_runtime']['filename']] * (1 + len(dup_missing['locked_wheels']))
        with self.assertRaisesRegex(ValueError, 'lock-baseline-report-duplicate-missing'):
            verify_lock_baseline_report(_rehash(dup_missing))

    def test_a2_triplatform_runtime_candidate_lock_and_negative_guards(self) -> None:
        a2_lock = REPO_ROOT / 'tools' / 'runtime' / 'requirements.a2.lock.json'
        summary = verify_runtime_candidate_lock(a2_lock)
        self.assertTrue(summary['verified'])
        self.assertEqual(summary['stack_option'], 'A2')
        self.assertEqual(summary['target_platforms'], ['darwin/arm64', 'linux/amd64', 'linux/arm64'])
        self.assertEqual(summary['direct_package_count'], 4)
        self.assertEqual(summary['total_package_count'], 13)
        self.assertEqual(summary['lock_status'], 'candidate_locked_pending_gate')
        self.assertFalse(summary['maturity']['application_dependency_lock_passed'])

        # CLI integration with --runtime-lock and mutual exclusion with --verify-file.
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(['verify-lock-baseline', '--runtime-lock', str(a2_lock)])
        self.assertEqual(rc, 0)
        cli_out = json.loads(buf.getvalue())
        self.assertEqual(
            cli_out['runtime_candidate_lock']['runtime_lock_summary_digest'],
            summary['runtime_lock_summary_digest'],
        )
        with self.assertRaisesRegex(ValueError, 'verify-file-cannot-combine-with-build-options'):
            cli_main(['verify-lock-baseline', '--verify-file', str(a2_lock), '--runtime-lock', str(a2_lock)])

        base_doc = json.loads(a2_lock.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)

            # Disallowed license (e.g., LGPL-3.0-only) rejected.
            bad_lic = copy.deepcopy(base_doc)
            bad_lic['packages'][0]['license'] = 'LGPL-3.0-only'
            p = tmp / 'bad_lic.json'
            p.write_text(json.dumps(bad_lic), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'runtime-lock-disallowed-license'):
                verify_runtime_candidate_lock(p)

            # Missing platform coverage rejected.
            bad_plat = copy.deepcopy(base_doc)
            del bad_plat['packages'][0]['wheels_by_platform']['linux/arm64']
            p = tmp / 'bad_plat.json'
            p.write_text(json.dumps(bad_plat), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'runtime-lock-platform-coverage'):
                verify_runtime_candidate_lock(p)

            # Unclosed dependency graph rejected.
            bad_dep = copy.deepcopy(base_doc)
            bad_dep['packages'][0]['requires'].append('ghost-pkg')
            p = tmp / 'bad_dep.json'
            p.write_text(json.dumps(bad_dep), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'runtime-lock-unclosed-dependency'):
                verify_runtime_candidate_lock(p)

            # Orphan transitive package rejected.
            orphan = copy.deepcopy(base_doc)
            extra_pkg = copy.deepcopy(orphan['packages'][0])
            extra_pkg['name'] = 'orphan-pkg'
            extra_pkg['role'] = 'transitive'
            extra_pkg['requires'] = []
            orphan['packages'].append(extra_pkg)
            p = tmp / 'orphan.json'
            p.write_text(json.dumps(orphan), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'runtime-lock-orphan-package'):
                verify_runtime_candidate_lock(p)

            # Maturity forgery rejected.
            forged = copy.deepcopy(base_doc)
            forged['maturity']['application_dependency_lock_passed'] = True
            p = tmp / 'forged.json'
            p.write_text(json.dumps(forged), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'runtime-lock-maturity-violation'):
                verify_runtime_candidate_lock(p)

            # Symlinked runtime lock rejected.
            sym = tmp / 'sym_lock.json'
            sym.symlink_to(a2_lock)
            with self.assertRaisesRegex(ValueError, 'runtime-lock-symlink-rejected'):
                verify_runtime_candidate_lock(sym)


if __name__ == '__main__':
    unittest.main()
