"""Tests for Git-free self-contained C5 ContractManifest candidate builder and verifier."""

from __future__ import annotations

import copy
from pathlib import Path
import shutil
import tempfile
import unittest

from shared_store_r36.sqlite_tx import canonical_json, sha256_digest

from . import closure_manifest as cm


REPO_ROOT = Path(__file__).resolve().parents[4]
BLUEPRINT_REL = Path('spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036')


def _rehash(manifest: dict) -> dict:
    body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
    return dict(body, manifest_digest=sha256_digest(canonical_json(body)))


def _copy_git_free_tree(dest_root: Path, package_names):
    shutil.copytree(REPO_ROOT / BLUEPRINT_REL, dest_root / BLUEPRINT_REL,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'))
    for rel in (cm.SOURCE_INVENTORY_REL, cm.CANDIDATE_SELECTION_REL):
        target = dest_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / rel, target)
    for pkg in package_names:
        shutil.copytree(
            REPO_ROOT / cm.SOURCE_INPUTS_REL / pkg,
            dest_root / cm.SOURCE_INPUTS_REL / pkg,
            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.DS_Store'),
        )


class ClosureManifestTest(unittest.TestCase):
    def test_live_repo_manifest_is_deterministic_and_verifies(self):
        m1 = cm.build_closure_manifest(REPO_ROOT)
        m2 = cm.build_closure_manifest(REPO_ROOT)
        self.assertEqual(m1['manifest_digest'], m2['manifest_digest'])
        self.assertEqual(canonical_json(m1), canonical_json(m2))
        self.assertFalse(m1['contract_issued'])
        self.assertFalse(m1['gate_passed'])
        self.assertEqual(m1['public_extension_stable_targets'], [])
        self.assertEqual(m1['application_facing_surfaces'], list(cm.APPLICATION_FACING_SURFACES))
        self.assertEqual(len(m1['blueprint']['members']), 15)
        self.assertEqual(len(m1['blueprint']['adrs']), 60)
        self.assertEqual(m1['package_count'], 20)

        res = cm.verify_closure_manifest(REPO_ROOT, m1)
        self.assertEqual(res.state, 'verified')
        self.assertEqual(res.manifest_digest, m1['manifest_digest'])
        self.assertEqual(res.package_count, 20)
        self.assertFalse(res.contract_issued)
        self.assertFalse(res.gate_passed)

    def test_git_free_and_candidates_free_copy_resolves_identical_manifest(self):
        repo_manifest = cm.build_closure_manifest(REPO_ROOT)
        pkg_names = [entry['package'] for entry in repo_manifest['packages']]

        with tempfile.TemporaryDirectory() as folder:
            iso_root = Path(folder) / 'veronica_git_free'
            _copy_git_free_tree(iso_root, pkg_names)
            self.assertFalse((iso_root / '.git').exists())
            self.assertFalse((iso_root / 'spec/contract/candidates').exists())

            iso_manifest = cm.build_closure_manifest(iso_root)
            self.assertEqual(iso_manifest['manifest_digest'], repo_manifest['manifest_digest'])
            res = cm.verify_closure_manifest(iso_root, repo_manifest)
            self.assertEqual(res.state, 'verified')
            self.assertEqual(res.manifest_digest, repo_manifest['manifest_digest'])

    def test_negative_tamper_missing_extra_symlink_and_maturity_violations(self):
        repo_manifest = cm.build_closure_manifest(REPO_ROOT)
        pkg_names = [entry['package'] for entry in repo_manifest['packages']]

        # 1. Tampered manifest_digest
        bad_digest = copy.deepcopy(repo_manifest)
        bad_digest['manifest_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'closure-manifest-digest'):
            cm.verify_closure_manifest(REPO_ROOT, bad_digest)

        # 2. Maturity violation (even when re-hashed!)
        for field_name, bad_val in (
            ('contract_issued', True),
            ('gate_passed', True),
            ('public_extension_stable_targets', ['fake-port']),
        ):
            bad_mat = copy.deepcopy(repo_manifest)
            bad_mat[field_name] = bad_val
            bad_mat = _rehash(bad_mat)
            with self.assertRaisesRegex(ValueError, 'closure-maturity-violation'):
                cm.verify_closure_manifest(REPO_ROOT, bad_mat)

        # 3. Blueprint digest mismatch (even when re-hashed!)
        bad_bp = copy.deepcopy(repo_manifest)
        bad_bp['blueprint']['digest'] = 'sha256:' + ('f' * 64)
        bad_bp = _rehash(bad_bp)
        with self.assertRaisesRegex(ValueError, 'closure-blueprint-mismatch'):
            cm.verify_closure_manifest(REPO_ROOT, bad_bp)

        # 4-7. Filesystem tamper, missing file, extra file, and symlink escape on isolated copy
        with tempfile.TemporaryDirectory() as folder:
            iso_root = Path(folder) / 'iso'
            _copy_git_free_tree(iso_root, pkg_names)
            target_file = iso_root / 'spec/contract/source_inputs/shared_store_r36/README.md'
            original_bytes = target_file.read_bytes()

            # 4. Tamper 1 byte
            target_file.write_bytes(original_bytes + b' ')
            with self.assertRaisesRegex(ValueError, 'closure-file-digest-mismatch'):
                cm.verify_closure_manifest(iso_root, repo_manifest)
            target_file.write_bytes(original_bytes)

            # 5. Missing file
            target_file.unlink()
            with self.assertRaisesRegex(ValueError, 'closure-missing-files'):
                cm.verify_closure_manifest(iso_root, repo_manifest)
            target_file.write_bytes(original_bytes)

            # 6. Extra file
            extra_file = iso_root / 'spec/contract/source_inputs/shared_store_r36/unexpected.py'
            extra_file.write_text('# rogue\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'closure-extra-files'):
                cm.verify_closure_manifest(iso_root, repo_manifest)
            extra_file.unlink()

            # 7. Symlink escape
            link_file = iso_root / 'spec/contract/source_inputs/shared_store_r36/link.md'
            link_file.symlink_to(target_file)
            with self.assertRaisesRegex(ValueError, 'closure-unsafe-path'):
                cm.verify_closure_manifest(iso_root, repo_manifest)


if __name__ == '__main__':
    unittest.main()
