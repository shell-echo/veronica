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

            # 7. r36 KernelBaselineRevision & 8-Predecessor Gate-Chain report verified cross-language by Go Witness.
            from veronica.kernel_freeze_chain import (
                ALL_KERNEL_FREEZE_CHAIN_GATES,
                GATE_REQUIRED_PREDECESSORS,
                build_gate_result,
                build_kernel_baseline_revision,
                evaluate_kernel_freeze_chain,
                verify_kernel_freeze_chain_report,
            )

            kb = build_kernel_baseline_revision(REPO_ROOT)
            chain_0 = evaluate_kernel_freeze_chain(kb, [], as_of_utc='2026-12-15T12:00:00Z')
            self.assertTrue(verify_kernel_freeze_chain_report(chain_0)['verified'])
            c0_path = tmp / 'kfc_0_good.json'
            c0_path.write_text(json.dumps(chain_0, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            c0_res = subprocess.run([str(bin_path), 'verify-kernel-freeze-chain', str(c0_path)], capture_output=True, text=True, check=False)
            self.assertEqual(c0_res.returncode, 0, msg=c0_res.stderr)
            c0_parsed = json.loads(c0_res.stdout)
            self.assertTrue(c0_parsed['verified'])
            self.assertEqual(c0_parsed['witness_language'], 'go')
            self.assertEqual(c0_parsed['chain_evaluation_digest'], chain_0['chain_evaluation_digest'])
            self.assertFalse(c0_parsed['eligible_for_freeze_decision'])
            self.assertFalse(c0_parsed['public_activation_created'])

            # Full 8+1 eligible chain verified cross-language by Go Witness
            issued_map: dict = {}
            full_gates = []
            subj_map = {
                'ContractArtifactGate': kb['contract_manifest_digest'],
                'ApplicationDependencyLockGate': kb['lock_baseline_digest'],
                'ApplicationBaselineGate': 'sha256:' + '1' * 64,
                'PlatformIntegrationGate': 'sha256:' + '2' * 64,
                'ExtensionFreezeGate': 'sha256:' + '3' * 64,
                'ReliabilityGate': kb['kernel_baseline_digest'],
                'SecurityGate': kb['kernel_baseline_digest'],
                'CompatibilityEvolutionGate': kb['kernel_baseline_digest'],
                'KernelFreezeGate': kb['kernel_baseline_digest'],
            }
            for gname in ALL_KERNEL_FREEZE_CHAIN_GATES:
                preds = {p: issued_map[p]['gate_result_digest'] for p in GATE_REQUIRED_PREDECESSORS[gname]}
                gr = build_gate_result(
                    gate_name=gname,
                    kernel_baseline_digest=kb['kernel_baseline_digest'],
                    subject_digest=subj_map[gname],
                    issuer_authority='bp05-xlang-test-authority',
                    evidence_manifest_digest='sha256:' + '4' * 64,
                    valid_from_utc='2026-12-01T00:00:00Z',
                    valid_until_utc='2027-01-01T00:00:00Z',
                    predecessor_result_digests=preds,
                    public_extension_targets=[],
                )
                issued_map[gname] = gr
                full_gates.append(gr)
            chain_8 = evaluate_kernel_freeze_chain(kb, full_gates, as_of_utc='2026-12-15T12:00:00Z')
            self.assertTrue(verify_kernel_freeze_chain_report(chain_8)['verified'])
            c8_path = tmp / 'kfc_8_good.json'
            c8_path.write_text(json.dumps(chain_8, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            c8_res = subprocess.run([str(bin_path), 'verify-kernel-freeze-chain', str(c8_path)], capture_output=True, text=True, check=False)
            self.assertEqual(c8_res.returncode, 0, msg=c8_res.stderr)
            c8_parsed = json.loads(c8_res.stdout)
            self.assertTrue(c8_parsed['verified'])
            self.assertEqual(c8_parsed['passed_predecessor_count'], 8)
            self.assertTrue(c8_parsed['eligible_for_freeze_decision'])
            self.assertFalse(c8_parsed['public_activation_created'])

            c8_bad = copy.deepcopy(chain_8)
            c8_bad['as_of_utc'] = '2026-12-15T12:00:01Z'
            c8_bad_path = tmp / 'kfc_8_bad.json'
            c8_bad_path.write_text(json.dumps(c8_bad, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            c8_bad_res = subprocess.run([str(bin_path), 'verify-kernel-freeze-chain', str(c8_bad_path)], capture_output=True, text=True, check=False)
            self.assertNotEqual(c8_bad_res.returncode, 0)
            self.assertIn('kernel-freeze-chain-digest-tampered', c8_bad_res.stderr)

            # 8. r36 Post-Integration Gate Evidence Bundles (CT724-CT727) verified cross-language by Go Witness.
            from veronica.gate_evidence_verifiers import (
                run_compatibility_gate_evidence,
                run_reliability_gate_evidence,
                run_security_gate_evidence,
                verify_gate_evidence_bundle,
            )

            gate_cases = (
                ('SecurityGate', 'ReliabilityGate', run_security_gate_evidence(REPO_ROOT)),
                ('ReliabilityGate', 'CompatibilityEvolutionGate', run_reliability_gate_evidence(REPO_ROOT)),
                ('CompatibilityEvolutionGate', 'SecurityGate', run_compatibility_gate_evidence(REPO_ROOT)),
            )
            for gate_name, wrong_gate, ev_doc in gate_cases:
                self.assertTrue(ev_doc['all_checks_passed'])
                self.assertTrue(verify_gate_evidence_bundle(ev_doc, expected_gate_name=gate_name)['verified'])
                ev_path = tmp / f'{gate_name}_good.json'
                ev_raw = json.dumps(ev_doc, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
                ev_path.write_text(ev_raw, encoding='utf-8')

                # Positive: Go Witness verifies exact digest & expected gate
                ev_res = subprocess.run(
                    [str(bin_path), 'verify-gate-evidence', '--expected-gate', gate_name, str(ev_path)],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(ev_res.returncode, 0, msg=f'{gate_name} Go verify failed: {ev_res.stderr}')
                ev_parsed = json.loads(ev_res.stdout)
                self.assertTrue(ev_parsed['verified'])
                self.assertEqual(ev_parsed['witness_language'], 'go')
                self.assertEqual(ev_parsed['gate_name'], gate_name)
                self.assertEqual(ev_parsed['evidence_digest'], ev_doc['evidence_digest'])
                self.assertTrue(ev_parsed['all_checks_passed'])
                self.assertTrue(ev_parsed['prototype_only'])
                self.assertFalse(ev_parsed['formal_gate_passed'])

                # Negative: cross-gate substitution rejected
                x_res = subprocess.run(
                    [str(bin_path), 'verify-gate-evidence', '--expected-gate', wrong_gate, str(ev_path)],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(x_res.returncode, 0)
                self.assertIn('gate-evidence-gate-name-mismatch', x_res.stderr)

                # Negative: tampered detail rejected
                ev_bad = copy.deepcopy(ev_doc)
                ev_bad['checks'][0]['detail'] = 'tampered-by-xlang-test'
                ev_bad_path = tmp / f'{gate_name}_bad.json'
                ev_bad_path.write_text(json.dumps(ev_bad, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                t_res = subprocess.run(
                    [str(bin_path), 'verify-gate-evidence', str(ev_bad_path)],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(t_res.returncode, 0)
                self.assertIn('gate-evidence-digest-tampered', t_res.stderr)

                # Negative: duplicate JSON key rejected by Go strict token decoder
                dup_path = tmp / f'{gate_name}_dup.json'
                dup_path.write_text('{"formal_gate_passed": true, ' + ev_raw.strip()[1:], encoding='utf-8')
                d_res = subprocess.run(
                    [str(bin_path), 'verify-gate-evidence', str(dup_path)],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(d_res.returncode, 0)
                self.assertIn('witness-duplicate-json-key', d_res.stderr)

            # 9. r36 8-Gate Freeze Readiness Dossier (CT728-CT729) verified cross-language by Go Witness.
            from veronica.freeze_readiness_dossier import (
                build_freeze_readiness_dossier,
                verify_freeze_readiness_dossier,
            )

            ev_by_gate = {g: doc for g, _, doc in gate_cases}
            dossier = build_freeze_readiness_dossier(
                REPO_ROOT,
                security_evidence=ev_by_gate['SecurityGate'],
                reliability_evidence=ev_by_gate['ReliabilityGate'],
                compatibility_evidence=ev_by_gate['CompatibilityEvolutionGate'],
            )
            self.assertTrue(verify_freeze_readiness_dossier(dossier)['verified'])
            frd_path = tmp / 'freeze_readiness_dossier_good.json'
            frd_raw = json.dumps(dossier, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
            frd_path.write_text(frd_raw, encoding='utf-8')

            frd_res = subprocess.run(
                [str(bin_path), 'verify-freeze-readiness-dossier', str(frd_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(frd_res.returncode, 0, msg=f'Go verify-freeze-readiness-dossier failed: {frd_res.stderr}')
            frd_parsed = json.loads(frd_res.stdout)
            self.assertTrue(frd_parsed['verified'])
            self.assertEqual(frd_parsed['witness_language'], 'go')
            self.assertEqual(frd_parsed['total_candidate_checks'], 26)
            self.assertTrue(frd_parsed['all_candidate_evidence_passed'])
            self.assertEqual(frd_parsed['freeze_readiness_dossier_digest'], dossier['freeze_readiness_dossier_digest'])
            self.assertFalse(frd_parsed['formal_kernel_freeze_passed'])
            self.assertFalse(frd_parsed['public_activation_created'])
            self.assertFalse(frd_parsed['production_approved'])

            # Negative: tampered outer dossier digest rejected
            frd_tamper = copy.deepcopy(dossier)
            frd_tamper['freeze_readiness_dossier_digest'] = forged_sha
            frd_tamper_path = tmp / 'freeze_readiness_dossier_tamper.json'
            frd_tamper_path.write_text(json.dumps(frd_tamper, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            frd_tamper_res = subprocess.run(
                [str(bin_path), 'verify-freeze-readiness-dossier', str(frd_tamper_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(frd_tamper_res.returncode, 0)
            self.assertIn('freeze-dossier-digest-tampered', frd_tamper_res.stderr)

            # Negative: tampered matrix formal_gate_status rejected
            frd_bad = copy.deepcopy(dossier)
            frd_bad['eight_predecessor_gates_matrix'][0]['formal_gate_status'] = 'passed'
            frd_bad_path = tmp / 'freeze_readiness_dossier_bad.json'
            frd_bad_path.write_text(json.dumps(frd_bad, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            frd_bad_res = subprocess.run(
                [str(bin_path), 'verify-freeze-readiness-dossier', str(frd_bad_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(frd_bad_res.returncode, 0)
            self.assertIn('freeze-dossier-matrix-formal-status-invalid', frd_bad_res.stderr)

            # Negative: duplicate JSON key rejected
            frd_dup_path = tmp / 'freeze_readiness_dossier_dup.json'
            frd_dup_path.write_text('{"formal_kernel_freeze_passed": true, ' + frd_raw.strip()[1:], encoding='utf-8')
            frd_dup_res = subprocess.run(
                [str(bin_path), 'verify-freeze-readiness-dossier', str(frd_dup_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(frd_dup_res.returncode, 0)
            self.assertIn('witness-duplicate-json-key', frd_dup_res.stderr)

            # 10. r36 External 8-Gate Ed25519 Signed Gate Bundle (CT731-CT732) verified cross-language by Go crypto/ed25519.
            from veronica.signed_gate_bundle import (
                build_gate_keyring,
                build_signed_gate_bundle,
                sign_gate_result,
                verify_signed_gate_bundle,
            )

            try:
                import cryptography  # noqa: F401
                has_crypto = True
            except ImportError:
                has_crypto = False

            if has_crypto:
                from veronica.adapters.ed25519_boundary import derive_ed25519_public_bytes

                sk_a = bytes([(11 + i) % 256 for i in range(32)])
                sk_b = bytes([(43 + i) % 256 for i in range(32)])
                sk_c = bytes([(79 + i) % 256 for i in range(32)])
                sg_kr = build_gate_keyring({
                    'xlang-contract-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_a).hex(),
                        'issuer_authority': 'bp05-xlang-test-authority',
                        'allowed_gates': [
                            'ContractArtifactGate',
                            'ApplicationDependencyLockGate',
                            'ApplicationBaselineGate',
                            'PlatformIntegrationGate',
                            'ExtensionFreezeGate',
                        ],
                        'revoked': False,
                    },
                    'xlang-post-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_b).hex(),
                        'issuer_authority': 'bp05-xlang-test-authority',
                        'allowed_gates': [
                            'ReliabilityGate',
                            'SecurityGate',
                            'CompatibilityEvolutionGate',
                        ],
                        'revoked': False,
                    },
                    'xlang-owner-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_c).hex(),
                        'issuer_authority': 'bp05-xlang-test-authority',
                        'allowed_gates': ['KernelFreezeGate'],
                        'revoked': False,
                    },
                })
                signed_9 = []
                for gr in full_gates:
                    gn = gr['gate_name']
                    if gn == 'KernelFreezeGate':
                        kid, sk = 'xlang-owner-k1', sk_c
                    elif gn in ('ReliabilityGate', 'SecurityGate', 'CompatibilityEvolutionGate'):
                        kid, sk = 'xlang-post-k1', sk_b
                    else:
                        kid, sk = 'xlang-contract-k1', sk_a
                    signed_9.append(sign_gate_result(gr, issuer_key_id=kid, private_key_bytes=sk))
                sg_bundle = build_signed_gate_bundle(
                    kb, sg_kr, signed_9, as_of_utc='2026-12-15T12:00:00Z', verify_crypto=True
                )
                self.assertTrue(verify_signed_gate_bundle(sg_bundle, trusted_keyring=sg_kr, verify_crypto=True)['verified'])
                sg_p = tmp / 'signed_bundle_9.json'
                sg_kr_p = tmp / 'signed_kr.json'
                sg_raw = json.dumps(sg_bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
                sg_p.write_text(sg_raw, encoding='utf-8')
                sg_kr_p.write_text(json.dumps(sg_kr, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False), encoding='utf-8')

                # Positive: Go crypto/ed25519 verifies all 9 Python-signed Ed25519 signatures + external --keyring
                sg_res = subprocess.run(
                    [str(bin_path), 'verify-signed-gate-bundle', '--keyring', str(sg_kr_p), str(sg_p)],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(sg_res.returncode, 0, msg=f'Go Ed25519 verify failed: {sg_res.stderr}')
                sg_parsed = json.loads(sg_res.stdout)
                self.assertTrue(sg_parsed['verified'])
                self.assertEqual(sg_parsed['witness_language'], 'go')
                self.assertEqual(sg_parsed['signed_result_count'], 9)
                self.assertTrue(sg_parsed['eligible_for_freeze_decision'])
                self.assertTrue(sg_parsed['crypto_verified'])
                self.assertFalse(sg_parsed['public_activation_created'])
                self.assertFalse(sg_parsed['production_approved'])
                self.assertEqual(sg_parsed['signed_gate_bundle_digest'], sg_bundle['signed_gate_bundle_digest'])

                # Negative: 1-bit signature flip rejected by Go crypto/ed25519
                sg_bad = copy.deepcopy(sg_bundle)
                s0 = sg_bad['signed_gate_results'][0]['signature_hex']
                sg_bad['signed_gate_results'][0]['signature_hex'] = ('0' if s0[0] != '0' else '1') + s0[1:]
                sg_bad_body = {k: v for k, v in sg_bad.items() if k != 'signed_gate_bundle_digest'}
                sg_bad['signed_gate_bundle_digest'] = 'sha256:' + hashlib.sha256(
                    json.dumps(sg_bad_body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
                ).hexdigest()
                sg_bad_p = tmp / 'signed_bundle_bad_sig.json'
                sg_bad_p.write_text(json.dumps(sg_bad, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                sg_bad_res = subprocess.run(
                    [str(bin_path), 'verify-signed-gate-bundle', '--keyring', str(sg_kr_p), str(sg_bad_p)],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(sg_bad_res.returncode, 0)
                self.assertIn('ed25519-signature-invalid', sg_bad_res.stderr)

                # Negative: mismatched external --keyring rejected (anti-self-signing)
                other_kr = build_gate_keyring({
                    'other-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_a).hex(),
                        'issuer_authority': 'other-authority',
                        'allowed_gates': ['ContractArtifactGate'],
                        'revoked': False,
                    },
                })
                other_kr_p = tmp / 'other_signed_kr.json'
                other_kr_p.write_text(json.dumps(other_kr, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                sg_kr_mis = subprocess.run(
                    [str(bin_path), 'verify-signed-gate-bundle', '--keyring', str(other_kr_p), str(sg_p)],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(sg_kr_mis.returncode, 0)
                self.assertIn('signed-bundle-keyring-mismatch', sg_kr_mis.stderr)

                # Negative: duplicate JSON key rejected by Go strict token decoder
                sg_dup_p = tmp / 'signed_bundle_dup.json'
                sg_dup_p.write_text('{"public_activation_created": true, ' + sg_raw.strip()[1:], encoding='utf-8')
                sg_dup_res = subprocess.run(
                    [str(bin_path), 'verify-signed-gate-bundle', str(sg_dup_p)],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(sg_dup_res.returncode, 0)
                self.assertIn('witness-duplicate-json-key', sg_dup_res.stderr)
            else:
                # Bare stdlib environment: 0-gate signed bundle verified cross-language by Go Witness
                empty_kr = build_gate_keyring({
                    'xlang-bare-k1': {
                        'public_key_hex': 'a' * 64,
                        'issuer_authority': 'bp05-xlang-test-authority',
                        'allowed_gates': ['ContractArtifactGate'],
                        'revoked': False,
                    },
                })
                empty_sg = build_signed_gate_bundle(
                    kb, empty_kr, [], as_of_utc='2026-12-15T12:00:00Z', verify_crypto=False
                )
                esg_p = tmp / 'signed_bundle_0.json'
                ekr_p = tmp / 'signed_kr_0.json'
                esg_p.write_text(json.dumps(empty_sg, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                ekr_p.write_text(json.dumps(empty_kr, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
                esg_res = subprocess.run(
                    [str(bin_path), 'verify-signed-gate-bundle', '--keyring', str(ekr_p), str(esg_p)],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(esg_res.returncode, 0, msg=f'Go 0-gate signed bundle verify failed: {esg_res.stderr}')
                esg_parsed = json.loads(esg_res.stdout)
                self.assertTrue(esg_parsed['verified'])
                self.assertEqual(esg_parsed['signed_result_count'], 0)
                self.assertFalse(esg_parsed['eligible_for_freeze_decision'])

            # 12. Deployment qualification candidate evidence bundle (CT738 / CT739)
            from veronica.deployment_qualification_verifier import (
                run_deployment_qualification_verifier,
                verify_deployment_qualification_bundle,
            )

            dq_bundle = run_deployment_qualification_verifier(REPO_ROOT)
            self.assertTrue(verify_deployment_qualification_bundle(dq_bundle)['verified'])
            dq_p = tmp / 'deployment_qualification.json'
            dq_raw = json.dumps(dq_bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
            dq_p.write_text(dq_raw, encoding='utf-8')

            dq_res = subprocess.run(
                [str(bin_path), 'verify-deployment-qualification', str(dq_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(dq_res.returncode, 0, msg=f'Go DQ verify failed: {dq_res.stderr}')
            dq_parsed = json.loads(dq_res.stdout)
            self.assertTrue(dq_parsed['verified'])
            self.assertEqual(dq_parsed['witness_language'], 'go')
            self.assertEqual(dq_parsed['passed_count'], 8)
            self.assertTrue(dq_parsed['all_checks_passed'])
            self.assertTrue(dq_parsed['prototype_only'])
            self.assertFalse(dq_parsed['formal_deployment_qualification_passed'])
            self.assertFalse(dq_parsed['public_activation_created'])
            self.assertFalse(dq_parsed['production_approved'])
            self.assertEqual(dq_parsed['deployment_qualification_digest'], dq_bundle['deployment_qualification_digest'])

            # Negative: 1-byte tamper, re-signed honesty flip, check-order swap, and duplicate JSON key
            dq_tampered = copy.deepcopy(dq_bundle)
            dq_tampered['checks'][0]['detail'] = 'tampered'
            dq_tamp_p = tmp / 'dq_tampered.json'
            dq_tamp_p.write_text(json.dumps(dq_tampered, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            dq_tamp_res = subprocess.run(
                [str(bin_path), 'verify-deployment-qualification', str(dq_tamp_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(dq_tamp_res.returncode, 0)
            self.assertIn('dq-bundle-digest-tampered', dq_tamp_res.stderr)

            dq_dishonest = copy.deepcopy(dq_bundle)
            dq_dishonest['formal_deployment_qualification_passed'] = True
            dq_dishonest_body = {k: v for k, v in dq_dishonest.items() if k != 'deployment_qualification_digest'}
            dq_dishonest['deployment_qualification_digest'] = 'sha256:' + hashlib.sha256(
                json.dumps(dq_dishonest_body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            ).hexdigest()
            dq_dis_p = tmp / 'dq_dishonest.json'
            dq_dis_p.write_text(json.dumps(dq_dishonest, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            dq_dis_res = subprocess.run(
                [str(bin_path), 'verify-deployment-qualification', str(dq_dis_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(dq_dis_res.returncode, 0)
            self.assertIn('dq-bundle-formal-dq-passed-must-be-false', dq_dis_res.stderr)

            dq_swapped = copy.deepcopy(dq_bundle)
            dq_swapped['checks'][0], dq_swapped['checks'][1] = dq_swapped['checks'][1], dq_swapped['checks'][0]
            dq_swapped_body = {k: v for k, v in dq_swapped.items() if k != 'deployment_qualification_digest'}
            dq_swapped['deployment_qualification_digest'] = 'sha256:' + hashlib.sha256(
                json.dumps(dq_swapped_body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            ).hexdigest()
            dq_swap_p = tmp / 'dq_swapped.json'
            dq_swap_p.write_text(json.dumps(dq_swapped, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            dq_swap_res = subprocess.run(
                [str(bin_path), 'verify-deployment-qualification', str(dq_swap_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(dq_swap_res.returncode, 0)
            self.assertIn('dq-bundle-check-id-order-mismatch:DQ-01', dq_swap_res.stderr)

            dq_dup_p = tmp / 'dq_dup.json'
            dq_dup_p.write_text('{"production_approved": true, ' + dq_raw.strip()[1:], encoding='utf-8')
            dq_dup_res = subprocess.run(
                [str(bin_path), 'verify-deployment-qualification', str(dq_dup_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(dq_dup_res.returncode, 0)
            self.assertIn('witness-duplicate-json-key', dq_dup_res.stderr)

            # 13. Production readiness dossier verified cross-language by Go Witness (CT742).
            from veronica.production_readiness_verifier import (
                run_production_readiness_verifier,
                verify_production_readiness_bundle,
            )

            pr_bundle = run_production_readiness_verifier(REPO_ROOT)
            self.assertTrue(verify_production_readiness_bundle(pr_bundle)['verified'])
            pr_p = tmp / 'production_readiness.json'
            pr_raw = json.dumps(pr_bundle, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
            pr_p.write_text(pr_raw, encoding='utf-8')

            pr_res = subprocess.run(
                [str(bin_path), 'verify-production-readiness', str(pr_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(pr_res.returncode, 0, msg=f'Go PR verify failed: {pr_res.stderr}')
            pr_parsed = json.loads(pr_res.stdout)
            self.assertTrue(pr_parsed['verified'])
            self.assertEqual(pr_parsed['witness_language'], 'go')
            self.assertEqual(pr_parsed['passed_count'], 8)
            self.assertTrue(pr_parsed['all_checks_passed'])
            self.assertTrue(pr_parsed['prototype_only'])
            self.assertFalse(pr_parsed['formal_module_admission_passed'])
            self.assertFalse(pr_parsed['formal_scenario_evaluation_passed'])
            self.assertFalse(pr_parsed['formal_production_readiness_passed'])
            self.assertFalse(pr_parsed['public_activation_created'])
            self.assertFalse(pr_parsed['production_approved'])
            self.assertEqual(pr_parsed['production_readiness_digest'], pr_bundle['production_readiness_digest'])
            self.assertEqual(pr_parsed['module_catalog_digest'], pr_bundle['module_catalog_digest'])
            self.assertEqual(pr_parsed['deployment_qualification_digest'], pr_bundle['deployment_qualification_digest'])

            # Negative: 1-byte tamper, re-signed honesty flip, check-order swap, and duplicate JSON key
            pr_tampered = copy.deepcopy(pr_bundle)
            pr_tampered['checks'][0]['detail'] = 'tampered'
            pr_tamp_p = tmp / 'pr_tampered.json'
            pr_tamp_p.write_text(json.dumps(pr_tampered, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            pr_tamp_res = subprocess.run(
                [str(bin_path), 'verify-production-readiness', str(pr_tamp_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(pr_tamp_res.returncode, 0)
            self.assertIn('pr-bundle-digest-tampered', pr_tamp_res.stderr)

            pr_dishonest = copy.deepcopy(pr_bundle)
            pr_dishonest['formal_production_readiness_passed'] = True
            pr_dishonest_body = {k: v for k, v in pr_dishonest.items() if k != 'production_readiness_digest'}
            pr_dishonest['production_readiness_digest'] = 'sha256:' + hashlib.sha256(
                json.dumps(pr_dishonest_body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            ).hexdigest()
            pr_dis_p = tmp / 'pr_dishonest.json'
            pr_dis_p.write_text(json.dumps(pr_dishonest, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            pr_dis_res = subprocess.run(
                [str(bin_path), 'verify-production-readiness', str(pr_dis_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(pr_dis_res.returncode, 0)
            self.assertIn('pr-bundle-formal-pr-passed-must-be-false', pr_dis_res.stderr)

            pr_swapped = copy.deepcopy(pr_bundle)
            pr_swapped['checks'][0], pr_swapped['checks'][1] = pr_swapped['checks'][1], pr_swapped['checks'][0]
            pr_swapped_body = {k: v for k, v in pr_swapped.items() if k != 'production_readiness_digest'}
            pr_swapped['production_readiness_digest'] = 'sha256:' + hashlib.sha256(
                json.dumps(pr_swapped_body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
            ).hexdigest()
            pr_swap_p = tmp / 'pr_swapped.json'
            pr_swap_p.write_text(json.dumps(pr_swapped, indent=2, sort_keys=True, ensure_ascii=False), encoding='utf-8')
            pr_swap_res = subprocess.run(
                [str(bin_path), 'verify-production-readiness', str(pr_swap_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(pr_swap_res.returncode, 0)
            self.assertIn('pr-bundle-check-id-order-mismatch:PR-01', pr_swap_res.stderr)

            pr_dup_p = tmp / 'pr_dup.json'
            pr_dup_p.write_text('{"production_approved": true, ' + pr_raw.strip()[1:], encoding='utf-8')
            pr_dup_res = subprocess.run(
                [str(bin_path), 'verify-production-readiness', str(pr_dup_p)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(pr_dup_res.returncode, 0)
            self.assertIn('witness-duplicate-json-key', pr_dup_res.stderr)

    def test_p2_09_python_and_go_canonical_json_conformance_parity(self) -> None:
        """Verify Python canonical JSON digest matches Go Witness across edge-case Unicode, control chars, and numbers."""
        conformance_payloads = [
            {
                'ctrl': '\x00\x01\x07\b\t\n\x0b\f\r\x1f',
                'q': '"quoted"\\slash',
            },
            {
                'β': 'emoji 🚀',
                'a': '<tag>&value</tag>',
                'Z': 'upper-before-lower',
                '中文键': '\u2028line\u2029sep',
            },
            {
                'neg': -9007199254740993,
                'zero': 0,
                'neg0': json.loads('-0'),
                'neg0f': json.loads('-0.0'),
                'sci0': json.loads('1e0'),
                'sci16': json.loads('1e16'),
                'scim4': json.loads('1e-4'),
                'scim5': json.loads('1e-5'),
                'big': 18446744073709551615,
                'nested': {'b': [None, False, True], 'a': {}},
            },
        ]
        expected_canonical = [
            r'{"ctrl":"\u0000\u0001\u0007\b\t\n\u000b\f\r\u001f","q":"\"quoted\"\\slash"}',
            '{"Z":"upper-before-lower","a":"<tag>&value</tag>","β":"emoji 🚀","中文键":"\u2028line\u2029sep"}',
            '{"big":18446744073709551615,"neg":-9007199254740993,"neg0":0,"neg0f":-0.0,"nested":{"a":{},"b":[null,false,true]},"sci0":1.0,"sci16":1e+16,"scim4":0.0001,"scim5":1e-05,"zero":0}',
        ]
        for obj, expected in zip(conformance_payloads, expected_canonical):
            got = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
            self.assertEqual(got, expected)

        # Unpaired Unicode surrogate cannot be UTF-8 encoded in Python, matching Go witness rejection.
        with self.assertRaises(UnicodeEncodeError):
            json.dumps(json.loads(r'{"s":"\ud800"}'), sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

        # Also verify Python refuses NaN/Infinity with allow_nan=False matching Go strict decoding.
        for bad_float in (float('nan'), float('inf'), float('-inf')):
            with self.assertRaises(ValueError):
                json.dumps({'x': bad_float}, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)

        # P3-R2-01: Python evidence loader and Go Witness MUST agree on 4300-digit int bound across Py 3.9/3.13.
        from veronica.gate_evidence_verifiers import MAX_JSON_INT_STR_DIGITS, load_gate_evidence_file
        with tempfile.TemporaryDirectory() as td:
            p_ok = Path(td) / 'int_ok.json'
            p_ok.write_text('{"n":' + ('9' * MAX_JSON_INT_STR_DIGITS) + '}', encoding='utf-8')
            loaded_ok = load_gate_evidence_file(p_ok)
            self.assertEqual(len(str(loaded_ok['n'])), MAX_JSON_INT_STR_DIGITS)

            p_bad = Path(td) / 'int_bad.json'
            p_bad.write_text('{"n":' + ('9' * (MAX_JSON_INT_STR_DIGITS + 1)) + '}', encoding='utf-8')
            with self.assertRaises(ValueError):
                load_gate_evidence_file(p_bad)

        # Also execute Go's TestCanonicalJSONConformanceVectors directly to confirm live parity.
        go_cmd = _resolve_go_command()
        if not go_cmd:
            self.skipTest('go toolchain not installed')
        proc = subprocess.run(
            [*go_cmd, 'test', '-count=1', '-run', 'TestCanonicalJSONConformanceVectors', './...'],
            cwd=str(WITNESS_GO_DIR),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)


if __name__ == '__main__':
    unittest.main()
