"""Integration tests for CT617 5-process per-owner topology, HMAC auth, SIGKILL recovery, and Dockerfile."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.multi_process_topology import (
    EXPECTED_STORE_COUNTS,
    InterserviceAuthVerifier,
    sign_interservice_headers,
    verify_multiprocess_topology,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class MultiprocessOwnerTopologyTest(unittest.TestCase):
    def test_five_process_topology_hmac_isolation_and_bp01_sigkill_recovery(self):
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mp_data'
            out_json = Path(tmp) / 'mp_report.json'

            rc = cli_main([
                'verify-multiprocess',
                '--data-dir', str(data_dir),
                '--python', sys.executable,
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertTrue(report['verified'])
            self.assertEqual(report['processes_verified'], 5)
            self.assertEqual(report['per_role_sqlite_counts'], EXPECTED_STORE_COUNTS)
            self.assertEqual(report['total_sqlite_stores'], 17)
            self.assertTrue(report['auth_guards_verified']['unsigned_rejected_401'])
            self.assertTrue(report['auth_guards_verified']['tampered_rejected_401'])
            self.assertTrue(report['auth_guards_verified']['nonce_replay_rejected_401'])
            self.assertTrue(report['bp01_sigkill_isolated_recovery_verified'])
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertFalse(report['maturity'][flag])

            # Non-empty data_dir fails closed
            with self.assertRaisesRegex(ValueError, 'multiprocess-data-dir-not-empty'):
                verify_multiprocess_topology(data_dir, python_executable=sys.executable)

    def test_hmac_verifier_unit_guards_and_dockerfile_boundary(self):
        with self.assertRaisesRegex(ValueError, 'interservice-secret-invalid'):
            InterserviceAuthVerifier('too-short')

        secret = 'unit-test-secret-0123456789abcdef'
        verifier = InterserviceAuthVerifier(secret)
        headers = sign_interservice_headers(secret, 'POST', '/v1/test', b'{"a":1}')
        verifier.verify('POST', '/v1/test', headers, b'{"a":1}')

        # Replay of exact same nonce rejected
        with self.assertRaisesRegex(PermissionError, 'auth-nonce-replayed'):
            verifier.verify('POST', '/v1/test', headers, b'{"a":1}')

        # Expired timestamp rejected
        expired = sign_interservice_headers(secret, 'POST', '/v1/test', b'{}', now=1)
        with self.assertRaisesRegex(PermissionError, 'auth-timestamp-expired'):
            verifier.verify('POST', '/v1/test', expired, b'{}')

        # Dockerfile invariants: non-root user, zero pip install, HEALTHCHECK, veronica.cli entrypoint
        dockerfile = (REPO_ROOT / 'Dockerfile').read_text(encoding='utf-8')
        for snippet in (
            'FROM python:3.13-slim',
            'USER veronica',
            'HEALTHCHECK',
            'veronica.cli',
            'PYTHONDONTWRITEBYTECODE=1',
        ):
            self.assertIn(snippet, dockerfile)
        self.assertNotIn('pip install', dockerfile)


if __name__ == '__main__':
    unittest.main()
