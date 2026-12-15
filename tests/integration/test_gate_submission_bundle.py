"""Integration tests for CT675 C7 & ApplicationDependencyLockGate submission bundler."""

from __future__ import annotations

import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout

from veronica.cli import main as cli_main
from veronica.gate_submission_bundle import (
    GATE_SUBMISSION_FORMAT,
    _canonical_digest,
    build_gate_submission_bundle,
    verify_gate_submission_bundle,
)
from veronica.handoff_packet import build_handoff_packet


REPO_ROOT = Path(__file__).resolve().parents[2]


def _sample_a2_docker_report() -> dict:
    return {
        'verified': True,
        'platform': 'linux/aarch64',
        'readonly_rootfs_verified': True,
        'ed25519_auth_verified': True,
        'body_limit_413_verified': True,
        'sigkill_recovery_verified': True,
        'audit_snapshot_digest': 'sha256:' + ('a' * 64),
        'module_audit_snapshot_digest': 'sha256:' + ('b' * 64),
    }


class TestGateSubmissionBundle(unittest.TestCase):
    def test_build_and_verify_submission_bundle_with_external_evidence_and_cli_roundtrip(self) -> None:
        handoff = build_handoff_packet(REPO_ROOT)
        a2_doc = _sample_a2_docker_report()

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            hp_file = tmp / 'handoff.json'
            a2_file = tmp / 'a2.json'
            out_file = tmp / 'submission.json'
            hp_file.write_text(json.dumps(handoff), encoding='utf-8')
            a2_file.write_text(json.dumps(a2_doc), encoding='utf-8')

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main([
                    'build-gate-submission',
                    '--repo-root', str(REPO_ROOT),
                    '--handoff-packet', str(hp_file),
                    '--a2-docker-report', str(a2_file),
                    '--output', str(out_file),
                ])
            self.assertEqual(rc, 0)
            bundle = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(bundle['format'], GATE_SUBMISSION_FORMAT)
            self.assertTrue(bundle['signoff_checklist']['c7_contract_artifact_gate']['external_handoff_attached'])
            self.assertTrue(bundle['signoff_checklist']['application_dependency_lock_gate']['external_a2_docker_attached'])
            self.assertFalse(bundle['maturity']['formal_contract_gate_passed'])
            self.assertFalse(bundle['maturity']['application_dependency_lock_passed'])
            self.assertFalse(bundle['maturity']['production_approved'])

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(['build-gate-submission', '--verify-file', str(out_file)])
            self.assertEqual(rc2, 0)
            ver = json.loads(buf2.getvalue())
            self.assertTrue(ver['verified'])
            self.assertEqual(ver['submission_bundle_digest'], bundle['submission_bundle_digest'])
            self.assertTrue(ver['external_handoff_attached'])
            self.assertTrue(ver['external_a2_docker_attached'])

            # Mutual exclusion checks for --verify-file.
            for extra_args in (
                ['--repo-root', str(REPO_ROOT)],
                ['--handoff-packet', str(hp_file)],
                ['--a2-docker-report', str(a2_file)],
                ['--a3-container-report', str(a2_file)],
                ['--output', str(out_file)],
            ):
                with self.assertRaisesRegex(ValueError, 'verify-file-cannot-combine-with-build-options'):
                    cli_main(['build-gate-submission', '--verify-file', str(out_file), *extra_args])

    def test_tampering_maturity_forgery_and_invalid_external_evidence_rejected(self) -> None:
        base = build_gate_submission_bundle(REPO_ROOT, a2_docker_report=_sample_a2_docker_report())

        def _rehash(mutated: dict) -> dict:
            body = {k: v for k, v in mutated.items() if k != 'submission_bundle_digest'}
            return dict(body, submission_bundle_digest=_canonical_digest(body))

        tampered = copy.deepcopy(base)
        tampered['manifest_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'submission-bundle-digest-tampered'):
            verify_gate_submission_bundle(tampered)

        forged_c7 = copy.deepcopy(base)
        forged_c7['maturity']['formal_contract_gate_passed'] = True
        with self.assertRaisesRegex(ValueError, 'submission-bundle-maturity-violation'):
            verify_gate_submission_bundle(_rehash(forged_c7))

        forged_adl = copy.deepcopy(base)
        forged_adl['signoff_checklist']['application_dependency_lock_gate']['application_dependency_lock_passed'] = True
        with self.assertRaisesRegex(ValueError, 'submission-bundle-adl-checklist-violation'):
            verify_gate_submission_bundle(_rehash(forged_adl))

        bad_a2 = _sample_a2_docker_report()
        bad_a2['sigkill_recovery_verified'] = False
        with self.assertRaisesRegex(ValueError, 'submission-a2-docker-flag:sigkill_recovery_verified'):
            build_gate_submission_bundle(REPO_ROOT, a2_docker_report=bad_a2)

        tampered_a2_in_bundle = copy.deepcopy(base)
        tampered_a2_in_bundle['external_a2_docker_evidence']['platform'] = 'linux/tampered'
        with self.assertRaisesRegex(ValueError, 'submission-bundle-a2-docker-digest-tampered'):
            verify_gate_submission_bundle(_rehash(tampered_a2_in_bundle))

        # Optional A3 container evidence binding (positive + tampered embedded A3 + checklist mismatch)
        sha = 'sha256:' + ('a' * 64)
        a3_body = {
            'format': 'veronica-ap00-a3-container-stack-v1',
            'blueprint_revision': 'veronica-blueprint-kernel-v1-revision-0036',
            'mode': 'live_a3_container_stack',
            'verified': True,
            'contracts_verified': True,
            'lock_package_count': 14,
            'postgres_backend_verified': True,
            'ed25519_auth_verified': True,
            'unsigned_rejected_401': True,
            'cross_tenant_rejected_403': True,
            'read_only_rootfs_verified': True,
            'sigkill_cold_recovery_verified': True,
            'agent_audit_snapshot_digest': sha,
            'contract_digests': {
                'compose_a3_sha256': sha,
                'dockerfile_a3_sha256': sha,
                'dockerignore_a3_sha256': sha,
                'requirements_a3_lock_sha256': sha,
                'runtime_lock_summary_digest': sha,
            },
            'maturity': {
                'formal_contract_gate_passed': False,
                'application_dependency_lock_passed': False,
                'platform_integration_gate_passed': False,
                'deployment_qualified': False,
                'production_approved': False,
                'original_parents_open': 8600,
                'r36_49_formal_status': 'not_executed',
            },
        }
        a3_report = dict(a3_body, a3_container_stack_digest=_canonical_digest(a3_body))
        a3_bundle = build_gate_submission_bundle(
            REPO_ROOT,
            runtime_lock_path=REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json',
            a3_container_report=a3_report,
        )
        ver_a3 = verify_gate_submission_bundle(a3_bundle)
        self.assertTrue(ver_a3['verified'])
        self.assertTrue(ver_a3['external_a3_container_attached'])
        self.assertNotIn('external_a3_container_evidence', base)

        tampered_a3 = copy.deepcopy(a3_bundle)
        tampered_a3['external_a3_container_evidence']['agent_audit_snapshot_digest'] = 'sha256:' + ('0' * 64)
        with self.assertRaisesRegex(ValueError, 'submission-bundle-a3-container-digest-tampered'):
            verify_gate_submission_bundle(_rehash(tampered_a3))

        bad_a3_flag = copy.deepcopy(a3_bundle)
        bad_a3_flag['signoff_checklist']['application_dependency_lock_gate']['external_a3_container_attached'] = False
        with self.assertRaisesRegex(ValueError, 'submission-bundle-adl-checklist-violation'):
            verify_gate_submission_bundle(_rehash(bad_a3_flag))


if __name__ == '__main__':
    unittest.main()
