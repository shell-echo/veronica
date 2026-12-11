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
        self.assertEqual(m1['package_count'], 28)

        res = cm.verify_closure_manifest(REPO_ROOT, m1)
        self.assertEqual(res.state, 'verified')
        self.assertEqual(res.manifest_digest, m1['manifest_digest'])
        self.assertEqual(res.package_count, 28)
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

            # 7. Symlink escape inside package
            link_file = iso_root / 'spec/contract/source_inputs/shared_store_r36/link.md'
            link_file.symlink_to(target_file)
            with self.assertRaisesRegex(ValueError, 'closure-unsafe-path'):
                cm.verify_closure_manifest(iso_root, repo_manifest)
            link_file.unlink()

    def test_p2_regressions_unknown_keys_order_types_ancestor_symlink_and_bad_c4_ledger(self):
        repo_manifest = cm.build_closure_manifest(REPO_ROOT)
        pkg_names = [entry['package'] for entry in repo_manifest['packages']]

        # P2-1: Unknown injected keys at top / package / file level
        inj_top = _rehash(dict(repo_manifest, injected_top={'production_ready': True}))
        with self.assertRaisesRegex(ValueError, 'closure-manifest-shape'):
            cm.verify_closure_manifest(REPO_ROOT, inj_top)

        inj_pkg = copy.deepcopy(repo_manifest)
        inj_pkg['packages'][0]['injected_pkg'] = True
        with self.assertRaisesRegex(ValueError, 'closure-package-entry-shape'):
            cm.verify_closure_manifest(REPO_ROOT, _rehash(inj_pkg))

        inj_file = copy.deepcopy(repo_manifest)
        inj_file['packages'][0]['files'][0]['injected_file'] = 'evil'
        with self.assertRaisesRegex(ValueError, 'closure-file-entry-shape'):
            cm.verify_closure_manifest(REPO_ROOT, _rehash(inj_file))

        # P2-2: Out-of-order packages or files rejected
        rev_pkgs = copy.deepcopy(repo_manifest)
        rev_pkgs['packages'].reverse()
        with self.assertRaisesRegex(ValueError, 'closure-package-set-mismatch'):
            cm.verify_closure_manifest(REPO_ROOT, _rehash(rev_pkgs))

        rev_files = copy.deepcopy(repo_manifest)
        rev_files['packages'][0]['files'].reverse()
        with self.assertRaisesRegex(ValueError, 'closure-file-order-mismatch'):
            cm.verify_closure_manifest(REPO_ROOT, _rehash(rev_files))

        # P2-3: Float/bool count confusion rejected
        float_cnt = copy.deepcopy(repo_manifest)
        float_cnt['package_count'] = float(float_cnt['package_count'])
        with self.assertRaisesRegex(ValueError, 'closure-package-set-mismatch'):
            cm.verify_closure_manifest(REPO_ROOT, _rehash(float_cnt))

        float_c4 = copy.deepcopy(repo_manifest)
        float_c4['c4_migration_summary']['total_legacy_candidates'] = float(
            float_c4['c4_migration_summary']['total_legacy_candidates']
        )
        with self.assertRaisesRegex(ValueError, 'closure-c4-summary-mismatch'):
            cm.verify_closure_manifest(REPO_ROOT, _rehash(float_c4))

        # P2-4 & P2-5: Ancestor symlink escape and empty/bogus C4 ledger rejected
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            iso_root = base / 'iso'
            _copy_git_free_tree(iso_root, pkg_names)

            external_src = base / 'external_source_inputs'
            shutil.move(str(iso_root / cm.SOURCE_INPUTS_REL), str(external_src))
            (iso_root / cm.SOURCE_INPUTS_REL).symlink_to(external_src)
            with self.assertRaisesRegex(ValueError, 'closure-unsafe-path'):
                cm.build_closure_manifest(iso_root)
            (iso_root / cm.SOURCE_INPUTS_REL).unlink()
            shutil.move(str(external_src), str(iso_root / cm.SOURCE_INPUTS_REL))

            cand_csv = iso_root / cm.CANDIDATE_SELECTION_REL
            cand_csv.write_text('candidate,c1_disposition,target_bucket,legacy_input_code,c4_status,selected_r36_module,notes\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'closure-candidate-ledger-empty'):
                cm.build_closure_manifest(iso_root)

            cand_csv.write_text(
                'candidate,c1_disposition,target_bucket,legacy_input_code,c4_status,selected_r36_module,notes\n'
                'foo_v1,选用改编,B00,P27,BOGUS_STATUS,,bad\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'closure-candidate-ledger-status'):
                cm.build_closure_manifest(iso_root)


if __name__ == '__main__':
    unittest.main()
