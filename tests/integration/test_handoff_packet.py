"""Integration tests for CT623 formal-Gate handoff packet builder & anti-tamper verifier."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from veronica.handoff_packet import (
    HANDOFF_PACKET_FORMAT,
    _audit_pyproject_zero_runtime_deps,
    _audit_toolchain_lockfile,
    build_handoff_packet,
    verify_handoff_packet,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestHandoffPacket(unittest.TestCase):
    def test_cli_build_and_verify_handoff_packet_is_deterministic_and_honest(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct623-') as tmp:
            out_path = Path(tmp) / 'handoff_packet.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-handoff-packet',
                    '--repo-root', str(REPO_ROOT),
                    '--output', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            packet = json.loads(out_path.read_text(encoding='utf-8'))

            self.assertEqual(packet['format'], HANDOFF_PACKET_FORMAT)
            self.assertEqual(packet['contract_closure']['package_count'], 31)
            self.assertTrue(packet['contract_closure']['baseline_manifest_digest_matched'])
            self.assertEqual(packet['r36_49_requirements']['requirement_count'], 49)
            self.assertEqual(packet['supply_chain_audit']['contract_toolchain_lockfile']['wheel_count'], 8)
            self.assertTrue(packet['supply_chain_audit']['runtime_packaging']['zero_unlocked_runtime_dependencies'])
            self.assertTrue(packet['container_packaging_contracts']['contracts_verified'])
            self.assertTrue(packet['handoff_packet_digest'].startswith('sha256:'))

            # Deterministic across repeated calls
            packet2 = build_handoff_packet(REPO_ROOT)
            self.assertEqual(packet['handoff_packet_digest'], packet2['handoff_packet_digest'])

            # CLI --verify-file passes on untampered packet
            proc_ver = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-handoff-packet',
                    '--verify-file', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(proc_ver.returncode, 0, msg=f'stdout={proc_ver.stdout}\nstderr={proc_ver.stderr}')
            ver_out = json.loads(proc_ver.stdout)
            self.assertTrue(ver_out['verified'])
            self.assertEqual(ver_out['handoff_packet_digest'], packet['handoff_packet_digest'])

            # All honest negative maturity flags remain False
            maturity = packet['maturity']
            for key in (
                'ready_for_formal_gate',
                'formal_contract_gate_passed',
                'contract_issued',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertIs(maturity[key], False)
            self.assertEqual(maturity['original_parents_open'], 8600)
            self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')

    def test_tamper_and_supply_chain_guards_fail_closed(self) -> None:
        packet = build_handoff_packet(REPO_ROOT)

        # 1. Tampered field rejected
        tampered = json.loads(json.dumps(packet))
        tampered['contract_closure']['package_count'] = 99
        with self.assertRaisesRegex(ValueError, 'handoff-packet-tampered'):
            verify_handoff_packet(tampered)

        # 2. Forged positive maturity flag even with recomputed digest rejected
        from veronica.handoff_packet import _canonical_digest
        forged = json.loads(json.dumps(packet))
        forged['maturity']['production_approved'] = True
        body = {k: v for k, v in forged.items() if k != 'handoff_packet_digest'}
        forged['handoff_packet_digest'] = _canonical_digest(body)
        with self.assertRaisesRegex(ValueError, 'handoff-packet-maturity-flag-invalid:production_approved'):
            verify_handoff_packet(forged)

        # 3. Unlocked runtime dependency in pyproject.toml rejected
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'pyproject.toml').write_text('[project]\ndependencies = ["requests>=2.0"]\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'handoff-pyproject-unlocked-dependencies'):
                _audit_pyproject_zero_runtime_deps(root)

        # 4. Corrupted wheel sha256 in requirements.lock rejected
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lock_dir = root / 'tools' / 'contract'
            lock_dir.mkdir(parents=True)
            (lock_dir / 'requirements.lock').write_text(
                json.dumps({
                    'runtime': {'name': 'CPython', 'version': '3.13.16', 'sha256': 'a' * 64},
                    'wheels': [{'name': 'foo', 'version': '1.0', 'sha256': 'not-hex', 'license': 'MIT'}],
                }),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'handoff-lockfile-invalid-wheel-entry:foo'):
                _audit_toolchain_lockfile(root)


if __name__ == '__main__':
    unittest.main()
