"""Integration tests for CT689 C7 3-blocker closure verifier & CLI (`veronica verify-c7-blockers`)."""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veronica.c7_blocker_verifier import (
    C7_BLOCKER_DOSSIER_FORMAT,
    collect_c7_blocker_closure_dossier,
    verify_c7_blocker_closure_dossier,
)
from veronica.handoff_packet import build_handoff_packet


REPO_ROOT = Path(__file__).resolve().parents[2]


def _rehash(doc: dict) -> dict:
    body = {k: v for k, v in doc.items() if k != 'c7_blocker_dossier_digest'}
    raw = json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return dict(body, c7_blocker_dossier_digest='sha256:' + hashlib.sha256(raw).hexdigest())


class TestC7BlockerClosureVerifier(unittest.TestCase):
    def test_collect_and_verify_c7_blocker_dossier_with_and_without_handoff(self) -> None:
        # 1. Without external handoff packet: B1 & B2 ready, B3 not attached.
        d_no_hp = collect_c7_blocker_closure_dossier(REPO_ROOT)
        self.assertEqual(d_no_hp['format'], C7_BLOCKER_DOSSIER_FORMAT)
        self.assertEqual(d_no_hp['decision_sequence'], 'G1-A+G2-A')
        self.assertEqual(d_no_hp['canonical_package_count'], 31)
        self.assertEqual(d_no_hp['blocker_b1_original_parents']['unique_parents_total'], 8600)
        self.assertEqual(d_no_hp['blocker_b1_original_parents']['unmapped_parents_total'], 0)
        self.assertEqual(d_no_hp['blocker_b2_r36_49_requirements']['requirement_count'], 49)
        self.assertFalse(d_no_hp['blocker_b3_target_environment']['external_handoff_attached'])
        self.assertFalse(d_no_hp['blocker_b3_target_environment']['target_env_evidence_attached'])
        self.assertEqual(d_no_hp['maturity']['formal_contract_gate_passed'], False)
        self.assertEqual(d_no_hp['maturity']['contract_issued'], False)

        ver_no_hp = verify_c7_blocker_closure_dossier(d_no_hp)
        self.assertTrue(ver_no_hp['verified'])
        self.assertFalse(ver_no_hp['external_handoff_attached'])
        self.assertFalse(ver_no_hp['target_env_evidence_attached'])
        self.assertFalse(ver_no_hp['all_three_blockers_ready_for_signoff'])

        # 2. Bare handoff packet (target_env is None): attached=True but target_env_evidence_attached=False.
        hp_bare = build_handoff_packet(REPO_ROOT)
        d_bare_hp = collect_c7_blocker_closure_dossier(REPO_ROOT, handoff_packet=hp_bare)
        ver_bare_hp = verify_c7_blocker_closure_dossier(d_bare_hp)
        self.assertTrue(ver_bare_hp['verified'])
        self.assertTrue(ver_bare_hp['external_handoff_attached'])
        self.assertFalse(ver_bare_hp['target_env_evidence_attached'])
        self.assertFalse(ver_bare_hp['all_three_blockers_ready_for_signoff'])

        # 3. Fail-closed offline checks even when digest is recomputed!
        # 3a. B3 forged ready=True when external_handoff_attached=False
        forged_b3 = copy.deepcopy(d_no_hp)
        forged_b3['blocker_b3_target_environment']['ready_for_independent_c7_signoff'] = True
        with self.assertRaisesRegex(ValueError, 'c7-dossier-b3-handoff-invalid'):
            verify_c7_blocker_closure_dossier(_rehash(forged_b3))

        # 3b. Forged target_environment_scope
        forged_scope = copy.deepcopy(d_no_hp)
        forged_scope['target_environment_scope'] = 'invalid-scope'
        with self.assertRaisesRegex(ValueError, 'c7-dossier-target-scope'):
            verify_c7_blocker_closure_dossier(_rehash(forged_scope))

        # 3c. Bool disguised as int in B1 (False == 0 in Python)
        forged_bool = copy.deepcopy(d_no_hp)
        forged_bool['blocker_b1_original_parents']['unmapped_parents_total'] = False
        with self.assertRaisesRegex(ValueError, 'c7-dossier-b1-invalid'):
            verify_c7_blocker_closure_dossier(_rehash(forged_bool))

        # 3d. Extra key injected in B2
        forged_extra = copy.deepcopy(d_no_hp)
        forged_extra['blocker_b2_r36_49_requirements']['extra'] = 1
        with self.assertRaisesRegex(ValueError, 'c7-dossier-b2-invalid'):
            verify_c7_blocker_closure_dossier(_rehash(forged_extra))

        # 3e. Digest tamper & dishonest maturity
        tampered_b2 = copy.deepcopy(d_bare_hp)
        tampered_b2['blocker_b2_r36_49_requirements']['total_mapped_path_refs'] += 1
        with self.assertRaisesRegex(ValueError, 'c7-dossier-digest-tampered'):
            verify_c7_blocker_closure_dossier(tampered_b2)

        dishonest = copy.deepcopy(d_bare_hp)
        dishonest['maturity']['formal_contract_gate_passed'] = True
        with self.assertRaisesRegex(ValueError, 'c7-dossier-maturity-violation'):
            verify_c7_blocker_closure_dossier(_rehash(dishonest))

    def test_cli_verify_c7_blockers_roundtrip_and_guards(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = os.pathsep.join([str(REPO_ROOT / 'src'), str(REPO_ROOT / 'spec/contract/source_inputs')])
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            hp_path = tmp / 'handoff.json'
            hp_path.write_text(json.dumps(build_handoff_packet(REPO_ROOT)), encoding='utf-8')
            out_path = tmp / 'c7_dossier.json'

            build = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-c7-blockers',
                    '--handoff-packet', str(hp_path),
                    '--output', str(out_path),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(build.returncode, 0, msg=build.stderr)
            self.assertTrue(out_path.is_file())

            ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-c7-blockers', '--verify-file', str(out_path)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ver.returncode, 0, msg=ver.stderr)
            parsed = json.loads(ver.stdout)
            self.assertTrue(parsed['verified'])
            self.assertTrue(parsed['external_handoff_attached'])
            self.assertFalse(parsed['target_env_evidence_attached'])

            # Mutual exclusion guard & symlink rejection.
            bad_mix = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-c7-blockers',
                    '--verify-file', str(out_path), '--output', str(tmp / 'x.json'),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(bad_mix.returncode, 0)
            self.assertIn('verify-file-cannot-combine-with-build-options', bad_mix.stderr)

            sym = tmp / 'sym.json'
            sym.symlink_to(out_path)
            bad_sym = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-c7-blockers', '--verify-file', str(sym)],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(bad_sym.returncode, 0)
            self.assertIn('c7-dossier-file-symlink-rejected', bad_sym.stderr)


if __name__ == '__main__':
    unittest.main()
