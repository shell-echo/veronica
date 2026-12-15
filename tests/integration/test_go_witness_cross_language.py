"""Cross-language integration tests: Python generates real Veronica audit snapshots, Go Witness verifies (CT681)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from veronica.adapters import DeterministicStubLlmAdapter
from veronica.container_verifier import validate_a3_container_contracts
from veronica.gate_submission_bundle import build_gate_submission_bundle, verify_gate_submission_bundle
from veronica.governed_agent_runner import verify_agent_audit_snapshot
from veronica.handoff_packet import build_handoff_packet, verify_handoff_packet
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
WITNESS_GO_DIR = REPO_ROOT / 'tools' / 'witness_go'


def _resolve_go_command() -> list:
    go_bin = shutil.which('go')
    if go_bin:
        probe = subprocess.run([go_bin, 'version'], capture_output=True, text=True, check=False)
        if probe.returncode == 0:
            return [go_bin]
    mise_bin = shutil.which('mise')
    if mise_bin:
        probe = subprocess.run(
            [mise_bin, 'exec', 'go@1.26.10', '--', 'go', 'version'],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0:
            return [mise_bin, 'exec', 'go@1.26.10', '--', 'go']
    return []


GO_CMD = _resolve_go_command()


class TestGoSecondLanguageKernelWitness(unittest.TestCase):
    def test_go_mod_has_zero_third_party_dependencies(self) -> None:
        mod_text = (WITNESS_GO_DIR / 'go.mod').read_text(encoding='utf-8')
        self.assertIn('module veronica-witness-go', mod_text)
        self.assertNotIn('require', mod_text)

    @unittest.skipUnless(bool(GO_CMD), 'Go toolchain not available on PATH or mise')
    def test_python_to_go_cross_language_audit_verification_and_tamper_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            bin_path = tmp / 'veronica-witness-go'
            build = subprocess.run(
                [*GO_CMD, 'build', '-o', str(bin_path), '.'],
                cwd=str(WITNESS_GO_DIR),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(build.returncode, 0, msg=build.stderr)

            # Generate all 3 real audit snapshots via Python MultiTenantPlatformRuntime.
            rt = MultiTenantPlatformRuntime(tmp / 'data', llm_provider=DeterministicStubLlmAdapter())
            try:
                rt.run_work_order('tenant-xlang', 'principal-x', 'tenant-xlang', 'wo-xlang-1')
                wo_snap = rt.get_audit_snapshot('tenant-xlang', 'principal-x', 'tenant-xlang', 'wo-xlang-1')
                self.assertTrue(verify_audit_snapshot(wo_snap)['verified'])

                rt.admit_module('tenant-xlang', 'principal-x', 'tenant-xlang', 'echo_governed_module')
                mod_snap = rt.get_module_audit_snapshot('tenant-xlang', 'principal-x', 'tenant-xlang')
                self.assertTrue(verify_module_audit_snapshot(mod_snap)['verified'])

                rt.issue_agent_grant(
                    'tenant-xlang',
                    'principal-x',
                    'tenant-xlang',
                    {
                        'grant_id': 'grant-xlang-1',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 100,
                        'max_tokens_per_call': 40,
                    },
                )
                rt.execute_agent_turn(
                    'tenant-xlang',
                    'principal-x',
                    'tenant-xlang',
                    {
                        'grant_id': 'grant-xlang-1',
                        'work_order_id': 'wo-xlang-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'cross-language <check> & 中文'}],
                        'max_tokens': 20,
                    },
                )
                agent_snap = rt.get_agent_audit_snapshot('tenant-xlang', 'principal-x', 'tenant-xlang')
                self.assertTrue(verify_agent_audit_snapshot(agent_snap)['verified'])
            finally:
                rt.close()

            forged_sha = 'sha256:' + '0' * 64
            cases = (
                ('verify-workorder-audit', wo_snap, 'audit_snapshot_digest', 'observation_digest', forged_sha, 'audit-snapshot-digest-tampered'),
                ('verify-module-audit', mod_snap, 'module_audit_snapshot_digest', 'bp02_store_sha256', forged_sha, 'module-audit-snapshot-digest-tampered'),
                ('verify-agent-audit', agent_snap, 'agent_audit_snapshot_digest', 'total_tokens_used', 0, 'agent-audit-digest-tampered'),
            )
            for cmd, snap, digest_key, tamper_key, tamper_val, expected_err in cases:
                good_path = tmp / f'{cmd}_good.json'
                good_path.write_text(json.dumps(snap, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                res = subprocess.run([str(bin_path), cmd, str(good_path)], capture_output=True, text=True, check=False)
                self.assertEqual(res.returncode, 0, msg=f'{cmd} failed: {res.stderr}')
                parsed = json.loads(res.stdout)
                self.assertTrue(parsed['verified'])
                self.assertEqual(parsed['witness_language'], 'go')
                self.assertEqual(parsed[digest_key], snap[digest_key])

                tampered = copy.deepcopy(snap)
                tampered[tamper_key] = tamper_val
                bad_path = tmp / f'{cmd}_bad.json'
                bad_path.write_text(json.dumps(tampered, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                bad_res = subprocess.run([str(bin_path), cmd, str(bad_path)], capture_output=True, text=True, check=False)
                self.assertNotEqual(bad_res.returncode, 0, msg=f'{cmd} failed to reject tamper')
                self.assertIn(expected_err, bad_res.stderr)

            # 4. Real build_handoff_packet & build_gate_submission_bundle verified cross-language by Go Witness.
            handoff = build_handoff_packet(REPO_ROOT)
            self.assertTrue(verify_handoff_packet(handoff)['verified'])
            a2_sample = {
                'verified': True,
                'platform': 'linux/arm64',
                'readonly_rootfs_verified': True,
                'ed25519_auth_verified': True,
                'body_limit_413_verified': True,
                'sigkill_recovery_verified': True,
                'audit_snapshot_digest': wo_snap['audit_snapshot_digest'],
                'module_audit_snapshot_digest': mod_snap['module_audit_snapshot_digest'],
            }
            sub_bundle = build_gate_submission_bundle(
                REPO_ROOT,
                runtime_lock_path=REPO_ROOT / 'tools' / 'runtime' / 'requirements.a2.lock.json',
                handoff_packet=handoff,
                a2_docker_report=a2_sample,
            )
            self.assertTrue(verify_gate_submission_bundle(sub_bundle)['verified'])

            a3_contracts = validate_a3_container_contracts(REPO_ROOT)
            extra_cases = (
                ('verify-handoff-packet', handoff, 'handoff_packet_digest', 'handoff-packet-tampered'),
                ('verify-gate-submission', sub_bundle, 'submission_bundle_digest', 'submission-bundle-digest-tampered'),
                ('verify-a3-container-stack', a3_contracts, 'a3_container_stack_digest', 'a3-container-stack-digest-tampered'),
            )
            for cmd, doc, digest_key, expected_err in extra_cases:
                gp = tmp / f'{cmd}_good.json'
                gp.write_text(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                res = subprocess.run([str(bin_path), cmd, str(gp)], capture_output=True, text=True, check=False)
                self.assertEqual(res.returncode, 0, msg=f'{cmd} failed: {res.stderr}')
                parsed = json.loads(res.stdout)
                self.assertTrue(parsed['verified'])
                self.assertEqual(parsed['witness_language'], 'go')
                self.assertEqual(parsed[digest_key], doc[digest_key])

                tampered = copy.deepcopy(doc)
                if cmd == 'verify-handoff-packet':
                    tampered['blueprint']['revision'] = 'forged-rev'
                elif cmd == 'verify-a3-container-stack':
                    tampered['contract_digests']['compose_a3_sha256'] = forged_sha
                else:
                    tampered['blueprint_revision'] = 'forged-rev'
                bp = tmp / f'{cmd}_bad.json'
                bp.write_text(json.dumps(tampered, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                bad_res = subprocess.run([str(bin_path), cmd, str(bp)], capture_output=True, text=True, check=False)
                self.assertNotEqual(bad_res.returncode, 0, msg=f'{cmd} failed to reject tamper')
                self.assertIn(expected_err, bad_res.stderr)

            # 5. Submission bundle with optional A3 container evidence verified cross-language by Go Witness.
            a3_live_body = {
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
                'agent_audit_snapshot_digest': agent_snap['agent_audit_snapshot_digest'],
                'contract_digests': a3_contracts['contract_digests'],
                'maturity': a3_contracts['maturity'],
            }
            import hashlib
            a3_live_digest = 'sha256:' + hashlib.sha256(
                json.dumps(a3_live_body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            ).hexdigest()
            a3_live = dict(a3_live_body, a3_container_stack_digest=a3_live_digest)
            a3_sub = build_gate_submission_bundle(
                REPO_ROOT,
                runtime_lock_path=REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json',
                a3_container_report=a3_live,
            )
            self.assertTrue(verify_gate_submission_bundle(a3_sub)['verified'])
            a3_sub_path = tmp / 'a3_sub_bundle.json'
            a3_sub_path.write_text(json.dumps(a3_sub, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            a3_sub_res = subprocess.run([str(bin_path), 'verify-gate-submission', str(a3_sub_path)], capture_output=True, text=True, check=False)
            self.assertEqual(a3_sub_res.returncode, 0, msg=a3_sub_res.stderr)
            a3_sub_parsed = json.loads(a3_sub_res.stdout)
            self.assertTrue(a3_sub_parsed['verified'])
            self.assertTrue(a3_sub_parsed['external_a3_container_attached'])

            # 6. C7 3-blocker closure dossier verified cross-language by Go Witness (positive + tamper negative).
            from veronica.c7_blocker_verifier import (
                collect_c7_blocker_closure_dossier,
                verify_c7_blocker_closure_dossier,
            )

            c7_dossier = collect_c7_blocker_closure_dossier(REPO_ROOT, handoff_packet=handoff)
            self.assertTrue(verify_c7_blocker_closure_dossier(c7_dossier)['verified'])
            c7_path = tmp / 'c7_dossier_good.json'
            c7_path.write_text(json.dumps(c7_dossier, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            c7_res = subprocess.run([str(bin_path), 'verify-c7-blockers', str(c7_path)], capture_output=True, text=True, check=False)
            self.assertEqual(c7_res.returncode, 0, msg=c7_res.stderr)
            c7_parsed = json.loads(c7_res.stdout)
            self.assertTrue(c7_parsed['verified'])
            self.assertEqual(c7_parsed['witness_language'], 'go')
            self.assertEqual(c7_parsed['c7_blocker_dossier_digest'], c7_dossier['c7_blocker_dossier_digest'])
            self.assertTrue(c7_parsed['external_handoff_attached'])

            c7_bad = copy.deepcopy(c7_dossier)
            c7_bad['blocker_b1_original_parents']['inventory_sha256'] = forged_sha
            c7_bad_path = tmp / 'c7_dossier_bad.json'
            c7_bad_path.write_text(json.dumps(c7_bad, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            c7_bad_res = subprocess.run([str(bin_path), 'verify-c7-blockers', str(c7_bad_path)], capture_output=True, text=True, check=False)
            self.assertNotEqual(c7_bad_res.returncode, 0)
            self.assertIn('c7-dossier-digest-tampered', c7_bad_res.stderr)


if __name__ == '__main__':
    unittest.main()
