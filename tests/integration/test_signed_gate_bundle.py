"""Integration tests for CT731 r36 external 8-Gate Ed25519 signed bundle & authority keyring."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.adapters.ed25519_boundary import (
    derive_ed25519_public_bytes,
    sign_ed25519_message,
    verify_ed25519_message,
)
from veronica.adapters.signature_boundary import SignatureVerificationError
from veronica.gate_evidence_verifiers import _canonical_digest
from veronica.kernel_freeze_chain import (
    ALL_KERNEL_FREEZE_CHAIN_GATES,
    GATE_REQUIRED_PREDECESSORS,
    build_gate_result,
    build_kernel_baseline_revision,
)
from veronica.signed_gate_bundle import (
    GATE_KEYRING_FORMAT,
    SIGNED_GATE_BUNDLE_FORMAT,
    SIGNOFF_REHEARSAL_FORMAT,
    build_gate_keyring,
    build_signed_gate_bundle,
    load_ed25519_private_key_hex_file,
    load_gate_keyring_spec_file,
    rehearse_8gate_signoff,
    sign_gate_result,
    validate_keyring_separation_of_duties,
    verify_8gate_signoff_rehearsal_report,
    verify_gate_keyring,
    verify_signed_gate_bundle,
    verify_signed_gate_result,
)


REPO_ROOT = Path(__file__).resolve().parents[2]

try:
    import cryptography  # noqa: F401
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


def _resign_bundle(bundle: dict) -> dict:
    body = {k: v for k, v in bundle.items() if k != 'signed_gate_bundle_digest'}
    return {**body, 'signed_gate_bundle_digest': _canonical_digest(body)}


def _deterministic_seed(idx: int) -> bytes:
    return bytes([(idx * 17 + i) % 256 for i in range(32)])


class TestSignedGateBundle(unittest.TestCase):
    def test_keyring_invariants_and_fail_closed_without_cryptography(self) -> None:
        pub_a = 'a' * 64
        kr = build_gate_keyring({
            'sec-key-1': {
                'public_key_hex': pub_a,
                'issuer_authority': 'veronica-security-board',
                'allowed_gates': ['SecurityGate', 'ReliabilityGate'],
                'revoked': False,
            },
        })
        self.assertTrue(verify_gate_keyring(kr)['verified'])
        # allowed_gates normalized to sorted order
        self.assertEqual(kr['keys']['sec-key-1']['allowed_gates'], ['ReliabilityGate', 'SecurityGate'])

        # Negative: tampered keyring digest
        bad_kr = copy.deepcopy(kr)
        bad_kr['keys']['sec-key-1']['revoked'] = True
        with self.assertRaisesRegex(ValueError, 'gate-keyring-digest-tampered'):
            verify_gate_keyring(bad_kr)

        # Negative: unsorted allowed_gates even when re-signed
        unsorted_kr = copy.deepcopy(kr)
        unsorted_kr['keys']['sec-key-1']['allowed_gates'] = ['SecurityGate', 'ReliabilityGate']
        unsorted_kr_body = {k: v for k, v in unsorted_kr.items() if k != 'keyring_digest'}
        unsorted_kr['keyring_digest'] = _canonical_digest(unsorted_kr_body)
        with self.assertRaisesRegex(ValueError, 'gate-keyring-allowed-gates-not-sorted-unique'):
            verify_gate_keyring(unsorted_kr)

        # Structural verification of empty 0-gate bundle works in bare stdlib Python
        kb = build_kernel_baseline_revision(REPO_ROOT)
        empty_bundle = build_signed_gate_bundle(
            kb, kr, [], as_of_utc='2026-12-15T12:00:00Z', verify_crypto=False
        )
        self.assertEqual(empty_bundle['format'], SIGNED_GATE_BUNDLE_FORMAT)
        self.assertEqual(empty_bundle['signed_result_count'], 0)
        self.assertFalse(empty_bundle['public_activation_created'])
        self.assertFalse(empty_bundle['production_approved'])
        ver = verify_signed_gate_bundle(empty_bundle, trusted_keyring=kr, verify_crypto=False)
        self.assertTrue(ver['verified'])
        self.assertFalse(ver['eligible_for_freeze_decision'])

        # Negative: trusted keyring mismatch (anti-self-signing)
        other_kr = build_gate_keyring({
            'other-key': {
                'public_key_hex': 'b' * 64,
                'issuer_authority': 'rogue',
                'allowed_gates': ['SecurityGate'],
                'revoked': False,
            },
        })
        with self.assertRaisesRegex(ValueError, 'signed-bundle-keyring-mismatch'):
            verify_signed_gate_bundle(empty_bundle, trusted_keyring=other_kr, verify_crypto=False)

        # Negative: unknown key entry typo ('revoke': True) rejected by build_gate_keyring
        with self.assertRaisesRegex(ValueError, 'gate-keyring-entry-unexpected-keys:sec-key-1'):
            build_gate_keyring({
                'sec-key-1': {
                    'public_key_hex': pub_a,
                    'issuer_authority': 'veronica-security-board',
                    'allowed_gates': ['SecurityGate'],
                    'revoke': True,
                },
            })

        # Negative: non-string key ID raises ValueError (not TypeError)
        with self.assertRaisesRegex(ValueError, 'signed-gate-invalid-key-id'):
            build_gate_keyring({
                123: {  # type: ignore[dict-item]
                    'public_key_hex': pub_a,
                    'issuer_authority': 'veronica-security-board',
                    'allowed_gates': ['SecurityGate'],
                },
            })

        # Negative: verify_crypto=False rejected for non-empty bundles
        sample_gr = build_gate_result(
            gate_name='SecurityGate',
            kernel_baseline_digest=kb['kernel_baseline_digest'],
            subject_digest=kb['kernel_baseline_digest'],
            issuer_authority='veronica-security-board',
            evidence_manifest_digest='sha256:' + '9' * 64,
            valid_from_utc='2026-12-01T00:00:00Z',
            valid_until_utc='2027-01-01T00:00:00Z',
            predecessor_result_digests={'PlatformIntegrationGate': 'sha256:' + '2' * 64},
            public_extension_targets=[],
        )
        fake_signed = {
            'format': 'veronica-r36-signed-gate-result-v1',
            'gate_result': sample_gr,
            'issuer_key_id': 'sec-key-1',
            'signature_algorithm': 'ed25519',
            'signature_hex': '00' * 64,
        }
        with self.assertRaisesRegex(ValueError, 'signed-bundle-crypto-verification-required'):
            build_signed_gate_bundle(
                kb, kr, [fake_signed], as_of_utc='2026-12-15T12:00:00Z', verify_crypto=False
            )

        # Negative: private key loader rejects symlink, directory, invalid hex, non-UTF-8 binary (zero byte leak), oversized, FIFO
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            real_k = tdir / 'k.hex'
            real_k.write_text('11' * 32 + '\n', encoding='utf-8')
            self.assertEqual(load_ed25519_private_key_hex_file(real_k), bytes.fromhex('11' * 32))

            sym_k = tdir / 'sym.hex'
            sym_k.symlink_to(real_k)
            with self.assertRaisesRegex(ValueError, 'ed25519-key-file-symlink-rejected'):
                load_ed25519_private_key_hex_file(sym_k)

            sub_d = tdir / 'dir'
            sub_d.mkdir()
            with self.assertRaisesRegex(ValueError, 'ed25519-key-file-must-be-regular'):
                load_ed25519_private_key_hex_file(sub_d)

            bad_k = tdir / 'bad.hex'
            bad_k.write_text('not-hex', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-private-key-hex-invalid'):
                load_ed25519_private_key_hex_file(bad_k)

            bin_k = tdir / 'bin.key'
            bin_k.write_bytes(b'\xff\xfe\xfa' + b'\xaa' * 29)
            with self.assertRaises(ValueError) as bin_ctx:
                load_ed25519_private_key_hex_file(bin_k)
            self.assertEqual(str(bin_ctx.exception), 'ed25519-private-key-hex-invalid')
            self.assertIsNone(bin_ctx.exception.__cause__)

            big_k = tdir / 'big.hex'
            big_k.write_text('a' * 5000, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-key-file-too-large'):
                load_ed25519_private_key_hex_file(big_k)

            if hasattr(os, 'mkfifo'):
                fifo_k = tdir / 'key.fifo'
                os.mkfifo(str(fifo_k))
                with self.assertRaisesRegex(ValueError, 'ed25519-key-file-must-be-regular'):
                    load_ed25519_private_key_hex_file(fifo_k)

        # When cryptography is absent, Ed25519 signing/verification MUST fail closed
        if not HAS_CRYPTOGRAPHY:
            with self.assertRaisesRegex(RuntimeError, 'ed25519-cryptography-dependency-missing'):
                sign_ed25519_message(_deterministic_seed(1), b'test')
            with self.assertRaisesRegex(RuntimeError, 'ed25519-cryptography-dependency-missing'):
                verify_ed25519_message(b'\x00' * 32, b'test', b'\x00' * 64)
            with self.assertRaisesRegex(RuntimeError, 'ed25519-cryptography-dependency-missing'):
                verify_signed_gate_result(fake_signed, kr, verify_crypto=True)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography package not installed in bare stdlib environment')
    def test_live_ed25519_8plus1_sign_verify_separation_revocation_and_cli(self) -> None:
        kb = build_kernel_baseline_revision(REPO_ROOT)
        # 3 independent authorities enforcing per-Gate separation of duties
        sk_contract = _deterministic_seed(1)
        sk_sec_rel = _deterministic_seed(2)
        sk_owner = _deterministic_seed(3)

        kr = build_gate_keyring({
            'authority-contract-k1': {
                'public_key_hex': derive_ed25519_public_bytes(sk_contract).hex(),
                'issuer_authority': 'veronica-contract-authority',
                'allowed_gates': [
                    'ContractArtifactGate',
                    'ApplicationDependencyLockGate',
                    'ApplicationBaselineGate',
                    'PlatformIntegrationGate',
                    'ExtensionFreezeGate',
                ],
                'revoked': False,
            },
            'authority-postgate-k1': {
                'public_key_hex': derive_ed25519_public_bytes(sk_sec_rel).hex(),
                'issuer_authority': 'veronica-assurance-authority',
                'allowed_gates': [
                    'ReliabilityGate',
                    'SecurityGate',
                    'CompatibilityEvolutionGate',
                ],
                'revoked': False,
            },
            'authority-freeze-owner-k1': {
                'public_key_hex': derive_ed25519_public_bytes(sk_owner).hex(),
                'issuer_authority': 'veronica-release-owner',
                'allowed_gates': ['KernelFreezeGate'],
                'revoked': False,
            },
        })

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
        signer_map = {}
        for g in ('ContractArtifactGate', 'ApplicationDependencyLockGate', 'ApplicationBaselineGate', 'PlatformIntegrationGate', 'ExtensionFreezeGate'):
            signer_map[g] = ('authority-contract-k1', 'veronica-contract-authority', sk_contract)
        for g in ('ReliabilityGate', 'SecurityGate', 'CompatibilityEvolutionGate'):
            signer_map[g] = ('authority-postgate-k1', 'veronica-assurance-authority', sk_sec_rel)
        signer_map['KernelFreezeGate'] = ('authority-freeze-owner-k1', 'veronica-release-owner', sk_owner)

        issued_digests = {}
        signed_entries = []
        for gname in ALL_KERNEL_FREEZE_CHAIN_GATES:
            kid, auth, sk = signer_map[gname]
            preds = {p: issued_digests[p] for p in GATE_REQUIRED_PREDECESSORS[gname]}
            gr = build_gate_result(
                gate_name=gname,
                kernel_baseline_digest=kb['kernel_baseline_digest'],
                subject_digest=subj_map[gname],
                issuer_authority=auth,
                evidence_manifest_digest='sha256:' + '9' * 64,
                valid_from_utc='2026-12-01T00:00:00Z',
                valid_until_utc='2027-01-01T00:00:00Z',
                predecessor_result_digests=preds,
                public_extension_targets=[],
            )
            signed = sign_gate_result(gr, issuer_key_id=kid, private_key_bytes=sk)
            issued_digests[gname] = gr['gate_result_digest']
            signed_entries.append(signed)

        bundle = build_signed_gate_bundle(
            kb, kr, signed_entries, as_of_utc='2026-12-15T12:00:00Z', verify_crypto=True
        )
        ver = verify_signed_gate_bundle(bundle, trusted_keyring=kr, verify_crypto=True)
        self.assertTrue(ver['verified'])
        self.assertTrue(ver['crypto_verified'])
        self.assertEqual(ver['signed_result_count'], 9)
        self.assertEqual(ver['passed_predecessor_count'], 8)
        self.assertTrue(ver['eligible_for_freeze_decision'])
        self.assertFalse(ver['public_activation_created'])
        self.assertFalse(ver['production_approved'])

        # Negative 1: forged signature bit flip fails closed
        bad_sig = copy.deepcopy(bundle)
        orig_hex = bad_sig['signed_gate_results'][0]['signature_hex']
        flipped = ('0' if orig_hex[0] != '0' else '1') + orig_hex[1:]
        bad_sig['signed_gate_results'][0]['signature_hex'] = flipped
        with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-signature-invalid'):
            verify_signed_gate_bundle(_resign_bundle(bad_sig), trusted_keyring=kr, verify_crypto=True)

        # Negative 2: separation of duties — assurance key tries to sign KernelFreezeGate
        kf_gr = signed_entries[-1]['gate_result']
        forged_sod = sign_gate_result(kf_gr, issuer_key_id='authority-postgate-k1', private_key_bytes=sk_sec_rel)
        with self.assertRaisesRegex(ValueError, 'signed-gate-key-not-authorized-for-gate'):
            verify_signed_gate_result(forged_sod, kr, verify_crypto=True)

        # Negative 3: revoked key fails closed immediately & external newly-revoked trusted_keyring rejects unrevoked bundle
        revoked_kr_keys = copy.deepcopy(kr['keys'])
        revoked_kr_keys['authority-postgate-k1']['revoked'] = True
        revoked_kr = build_gate_keyring(revoked_kr_keys)
        with self.assertRaisesRegex(ValueError, 'signed-gate-key-revoked:authority-postgate-k1'):
            verify_signed_gate_result(signed_entries[5], revoked_kr, verify_crypto=True)
        with self.assertRaisesRegex(ValueError, 'signed-bundle-keyring-mismatch'):
            verify_signed_gate_bundle(bundle, trusted_keyring=revoked_kr, verify_crypto=True)

        # Negative 3b: issuer_authority mismatch against keyring entry fails closed
        wrong_auth_gr = build_gate_result(
            gate_name='SecurityGate',
            kernel_baseline_digest=kb['kernel_baseline_digest'],
            subject_digest=kb['kernel_baseline_digest'],
            issuer_authority='impersonated-authority',
            evidence_manifest_digest='sha256:' + '9' * 64,
            valid_from_utc='2026-12-01T00:00:00Z',
            valid_until_utc='2027-01-01T00:00:00Z',
            predecessor_result_digests={'PlatformIntegrationGate': issued_digests['PlatformIntegrationGate']},
            public_extension_targets=[],
        )
        wrong_auth_signed = sign_gate_result(wrong_auth_gr, issuer_key_id='authority-postgate-k1', private_key_bytes=sk_sec_rel)
        with self.assertRaisesRegex(ValueError, 'signed-gate-issuer-authority-mismatch:authority-postgate-k1'):
            verify_signed_gate_result(wrong_auth_signed, kr, verify_crypto=True)

        # Negative 4: tampered chain_evaluation vs signed_gate_results fails closed
        bad_chain = copy.deepcopy(bundle)
        bad_chain['signed_gate_results'] = bad_chain['signed_gate_results'][:-1]
        bad_chain['signed_result_count'] = 8
        with self.assertRaisesRegex(ValueError, 'signed-bundle-chain-evaluation-mismatch'):
            verify_signed_gate_bundle(_resign_bundle(bad_chain), trusted_keyring=kr, verify_crypto=True)

        # Negative 5: dishonest public_activation_created=True fails closed
        bad_pub = copy.deepcopy(bundle)
        bad_pub['public_activation_created'] = True
        with self.assertRaisesRegex(ValueError, 'signed-bundle-public-activation-must-be-false'):
            verify_signed_gate_bundle(_resign_bundle(bad_pub), trusted_keyring=kr, verify_crypto=True)

        # CLI roundtrip: issue-gate-result + verify-signed-gate-bundle (--keyring-file)
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            sk_path = tdir / 'contract.key.hex'
            sk_path.write_text(sk_contract.hex() + '\n', encoding='utf-8')
            issued_out = tdir / 'cag_signed.json'

            p_issue = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'issue-gate-result',
                    '--gate-name', 'ContractArtifactGate',
                    '--kernel-baseline-digest', kb['kernel_baseline_digest'],
                    '--subject-digest', kb['contract_manifest_digest'],
                    '--issuer-authority', 'veronica-contract-authority',
                    '--issuer-key-id', 'authority-contract-k1',
                    '--private-key-file', str(sk_path),
                    '--evidence-manifest-digest', 'sha256:' + '9' * 64,
                    '--valid-from-utc', '2026-12-01T00:00:00Z',
                    '--valid-until-utc', '2027-01-01T00:00:00Z',
                    '--output', str(issued_out),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_issue.returncode, 0, msg=p_issue.stderr)
            self.assertNotIn(sk_contract.hex(), p_issue.stdout)
            self.assertNotIn(sk_contract.hex(), p_issue.stderr)
            cli_signed = json.loads(p_issue.stdout)
            self.assertTrue(verify_signed_gate_result(cli_signed, kr, verify_crypto=True)['verified'])

            # CLI issue-gate-result with --predecessor & fail-fast on malformed --predecessor
            p_issue_pred = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'issue-gate-result',
                    '--gate-name', 'ApplicationDependencyLockGate',
                    '--kernel-baseline-digest', kb['kernel_baseline_digest'],
                    '--subject-digest', kb['lock_baseline_digest'],
                    '--issuer-authority', 'veronica-contract-authority',
                    '--issuer-key-id', 'authority-contract-k1',
                    '--private-key-file', str(sk_path),
                    '--evidence-manifest-digest', 'sha256:' + '9' * 64,
                    '--valid-from-utc', '2026-12-01T00:00:00Z',
                    '--valid-until-utc', '2027-01-01T00:00:00Z',
                    '--predecessor', f"ContractArtifactGate={cli_signed['gate_result']['gate_result_digest']}",
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_issue_pred.returncode, 0, msg=p_issue_pred.stderr)
            self.assertTrue(verify_signed_gate_result(json.loads(p_issue_pred.stdout), kr, verify_crypto=True)['verified'])

            p_bad_pred = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'issue-gate-result',
                    '--gate-name', 'ApplicationDependencyLockGate',
                    '--kernel-baseline-digest', kb['kernel_baseline_digest'],
                    '--subject-digest', kb['lock_baseline_digest'],
                    '--issuer-authority', 'veronica-contract-authority',
                    '--issuer-key-id', 'authority-contract-k1',
                    '--private-key-file', str(tdir / 'nonexistent.key'),
                    '--evidence-manifest-digest', 'sha256:' + '9' * 64,
                    '--valid-from-utc', '2026-12-01T00:00:00Z',
                    '--valid-until-utc', '2027-01-01T00:00:00Z',
                    '--predecessor', 'ContractArtifactGate=',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_bad_pred.returncode, 0)
            self.assertIn('invalid-predecessor-format', p_bad_pred.stderr)

            bundle_p = tdir / 'signed_bundle.json'
            kr_p = tdir / 'trusted_keyring.json'
            bundle_p.write_text(json.dumps(bundle, sort_keys=True), encoding='utf-8')
            kr_p.write_text(json.dumps(kr, sort_keys=True), encoding='utf-8')

            p_ver = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                    '--file', str(bundle_p),
                    '--keyring-file', str(kr_p),
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            cli_ver = json.loads(p_ver.stdout)
            self.assertTrue(cli_ver['verified'])
            self.assertTrue(cli_ver['eligible_for_freeze_decision'])
            self.assertTrue(cli_ver['separation_of_duties_verified'])
            self.assertEqual(cli_ver['active_authority_count'], 3)
            self.assertEqual(cli_ver['signed_gate_bundle_digest'], bundle['signed_gate_bundle_digest'])

    def test_sod_policy_and_pure_cli_keyring_and_empty_bundle_without_cryptography(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"

        # Valid 2-authority SoD keyring
        sod_kr = build_gate_keyring({
            'pre-k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'veronica-predecessor-board',
                'allowed_gates': ['ContractArtifactGate', 'SecurityGate'],
                'revoked': False,
            },
            'freeze-k1': {
                'public_key_hex': '2' * 64,
                'issuer_authority': 'veronica-freeze-owner',
                'allowed_gates': ['KernelFreezeGate'],
                'revoked': False,
            },
        })
        sod_summary = validate_keyring_separation_of_duties(sod_kr)
        self.assertTrue(sod_summary['separation_of_duties_verified'])
        self.assertEqual(sod_summary['active_key_count'], 2)
        self.assertEqual(sod_summary['active_authority_count'], 2)

        # Negative: single active key (second revoked)
        revoked_kr = build_gate_keyring({
            'pre-k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'veronica-predecessor-board',
                'allowed_gates': ['ContractArtifactGate'],
                'revoked': False,
            },
            'freeze-k1': {
                'public_key_hex': '2' * 64,
                'issuer_authority': 'veronica-freeze-owner',
                'allowed_gates': ['KernelFreezeGate'],
                'revoked': True,
            },
        })
        with self.assertRaisesRegex(ValueError, 'sod-insufficient-active-keys'):
            validate_keyring_separation_of_duties(revoked_kr)

        # Negative: duplicate active public_key_hex alias bypass
        dup_pub_kr = build_gate_keyring({
            'pre-k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'veronica-predecessor-board',
                'allowed_gates': ['ContractArtifactGate'],
                'revoked': False,
            },
            'freeze-k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'veronica-freeze-owner',
                'allowed_gates': ['KernelFreezeGate'],
                'revoked': False,
            },
        })
        with self.assertRaisesRegex(ValueError, 'sod-duplicate-active-public-key:'):
            validate_keyring_separation_of_duties(dup_pub_kr)

        # Negative: single key combining KernelFreezeGate and predecessor
        combo_key_kr = build_gate_keyring({
            'combo-k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'veronica-board-a',
                'allowed_gates': ['SecurityGate', 'KernelFreezeGate'],
                'revoked': False,
            },
            'other-k2': {
                'public_key_hex': '2' * 64,
                'issuer_authority': 'veronica-board-b',
                'allowed_gates': ['ReliabilityGate'],
                'revoked': False,
            },
        })
        with self.assertRaisesRegex(ValueError, 'sod-key-cannot-combine-freeze-and-predecessor:combo-k1'):
            validate_keyring_separation_of_duties(combo_key_kr)

        # Negative: same authority (case/whitespace variant) holding both freeze and predecessor via 2 keys
        combo_auth_kr = build_gate_keyring({
            'k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'Veronica-Board',
                'allowed_gates': ['SecurityGate'],
                'revoked': False,
            },
            'k2': {
                'public_key_hex': '2' * 64,
                'issuer_authority': ' veronica-board ',
                'allowed_gates': ['KernelFreezeGate'],
                'revoked': False,
            },
            'k3': {
                'public_key_hex': '3' * 64,
                'issuer_authority': 'veronica-other-board',
                'allowed_gates': ['ReliabilityGate'],
                'revoked': False,
            },
        })
        with self.assertRaisesRegex(ValueError, 'sod-authority-cannot-combine-freeze-and-predecessor:veronica-board'):
            validate_keyring_separation_of_duties(combo_auth_kr)

        # Negative: 2 active keys with distinct pubkeys under the same authority (no freeze gate) -> sod-insufficient-active-authorities
        same_auth_kr = build_gate_keyring({
            'k1': {
                'public_key_hex': '1' * 64,
                'issuer_authority': 'veronica-single-board',
                'allowed_gates': ['SecurityGate'],
                'revoked': False,
            },
            'k2': {
                'public_key_hex': '2' * 64,
                'issuer_authority': 'veronica-single-board',
                'allowed_gates': ['ReliabilityGate'],
                'revoked': False,
            },
        })
        with self.assertRaisesRegex(ValueError, 'sod-insufficient-active-authorities'):
            validate_keyring_separation_of_duties(same_auth_kr)

        # Negative: Unicode invisible/control chars (Cf/Cc) rejected, and NFC/NFD, NFKC fullwidth, and internal whitespace cannot bypass SoD
        for bad_auth in ('veronica-board\u200b', '\ufeffveronica-board', 'veronica-board\x00', 'veronica-board\x1b', 'veronica-board\u202e', 'veronica\tboard'):
            bad_char_kr = build_gate_keyring({
                'k1': {
                    'public_key_hex': '1' * 64,
                    'issuer_authority': 'veronica-board',
                    'allowed_gates': ['SecurityGate'],
                    'revoked': False,
                },
                'k2': {
                    'public_key_hex': '2' * 64,
                    'issuer_authority': bad_auth,
                    'allowed_gates': ['KernelFreezeGate'],
                    'revoked': False,
                },
            })
            with self.assertRaisesRegex(ValueError, 'sod-authority-disallowed-characters:k2'):
                validate_keyring_separation_of_duties(bad_char_kr)

        for equiv_a, equiv_b in (
            ('veronica board', 'veronica  board'),
            ('caf\u00e9-board', 'cafe\u0301-board'),
            ('veronica-board', '\uff56eronica-board'),
        ):
            equiv_kr = build_gate_keyring({
                'k1': {
                    'public_key_hex': '1' * 64,
                    'issuer_authority': equiv_a,
                    'allowed_gates': ['SecurityGate'],
                    'revoked': False,
                },
                'k2': {
                    'public_key_hex': '2' * 64,
                    'issuer_authority': equiv_b,
                    'allowed_gates': ['KernelFreezeGate'],
                    'revoked': False,
                },
            })
            with self.assertRaisesRegex(ValueError, 'sod-insufficient-active-authorities'):
                validate_keyring_separation_of_duties(equiv_kr)

        # CLI tests for build-gate-keyring and build-signed-gate-bundle (0-gate works in bare stdlib)
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            spec_p = tdir / 'spec.json'
            spec_p.write_text(json.dumps({
                'keys': {
                    'pre-k1': {
                        'public_key_hex': '1' * 64,
                        'issuer_authority': 'veronica-predecessor-board',
                        'allowed_gates': ['SecurityGate', 'ContractArtifactGate'],
                        'revoked': False,
                    },
                    'freeze-k1': {
                        'public_key_hex': '2' * 64,
                        'issuer_authority': 'veronica-freeze-owner',
                        'allowed_gates': ['KernelFreezeGate'],
                        'revoked': False,
                    },
                },
            }), encoding='utf-8')
            self.assertEqual(set(load_gate_keyring_spec_file(spec_p).keys()), {'pre-k1', 'freeze-k1'})

            # Negative spec checks: unexpected top-level key, non-dict keys, empty keys, private_key_hex entry, non-dict entry, invalid JSON, duplicate keys, NaN, symlink, FIFO
            bad_spec = tdir / 'bad_spec.json'
            bad_spec.write_text(json.dumps({'keys': {}, 'extra': 1}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'gate-keyring-spec-keys-invalid'):
                load_gate_keyring_spec_file(bad_spec)

            bad_keys_type = tdir / 'bad_keys_type.json'
            bad_keys_type.write_text(json.dumps({'keys': []}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'gate-keyring-spec-empty'):
                load_gate_keyring_spec_file(bad_keys_type)

            empty_keys = tdir / 'empty_keys.json'
            empty_keys.write_text(json.dumps({'keys': {}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'gate-keyring-spec-empty'):
                load_gate_keyring_spec_file(empty_keys)

            priv_entry_spec = tdir / 'priv_entry.json'
            priv_entry_spec.write_text(json.dumps({'keys': {'k1': {'public_key_hex': '1' * 64, 'private_key_hex': '2' * 64}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'gate-keyring-entry-unexpected-keys:k1'):
                load_gate_keyring_spec_file(priv_entry_spec)

            nondict_entry_spec = tdir / 'nondict_entry.json'
            nondict_entry_spec.write_text(json.dumps({'keys': {'k1': 'not-a-dict'}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'gate-keyring-entry-invalid:k1'):
                load_gate_keyring_spec_file(nondict_entry_spec)

            invalid_json_spec = tdir / 'invalid.json'
            invalid_json_spec.write_text('{bad json', encoding='utf-8')
            with self.assertRaises(ValueError):
                load_gate_keyring_spec_file(invalid_json_spec)

            dup_key_spec = tdir / 'dup_key.json'
            dup_key_spec.write_text('{"keys": {"k1": {}, "k1": {}}}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'duplicate-json-key'):
                load_gate_keyring_spec_file(dup_key_spec)

            nan_spec = tdir / 'nan.json'
            nan_spec.write_text('{"keys": NaN}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'gate-evidence-non-finite-json-constant:NaN'):
                load_gate_keyring_spec_file(nan_spec)

            sym_spec = tdir / 'sym_spec.json'
            sym_spec.symlink_to(spec_p)
            with self.assertRaisesRegex(ValueError, 'gate-evidence-file-symlink-rejected'):
                load_gate_keyring_spec_file(sym_spec)

            if hasattr(os, 'mkfifo'):
                fifo_spec = tdir / 'spec.fifo'
                os.mkfifo(str(fifo_spec))
                with self.assertRaisesRegex(ValueError, 'gate-evidence-file-must-be-regular'):
                    load_gate_keyring_spec_file(fifo_spec)

            kr_out = tdir / 'keyring.json'
            p_bgk = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--spec-file', str(spec_p),
                    '--enforce-separation-of-duties',
                    '--output', str(kr_out),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_bgk.returncode, 0, msg=p_bgk.stderr)
            kr_doc = json.loads(p_bgk.stdout)
            self.assertEqual(kr_doc['format'], GATE_KEYRING_FORMAT)
            self.assertEqual(kr_doc['keyring_digest'], sod_kr['keyring_digest'])

            # --verify-file with --enforce-separation-of-duties
            p_vkr = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--verify-file', str(kr_out),
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_vkr.returncode, 0, msg=p_vkr.stderr)
            vkr_doc = json.loads(p_vkr.stdout)
            self.assertTrue(vkr_doc['verified'])
            self.assertTrue(vkr_doc['separation_of_duties_verified'])

            # Mutual exclusion (--verify-file with --spec-file or --output), symlink --output fail-fast, & missing argument fail closed
            p_mutex = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--verify-file', str(kr_out),
                    '--spec-file', str(spec_p),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_mutex.returncode, 0)
            self.assertIn('verify-file-cannot-combine-with-build-options', p_mutex.stderr)

            p_mutex_out = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--verify-file', str(kr_out),
                    '--output', str(tdir / 'unused.json'),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_mutex_out.returncode, 0)
            self.assertIn('verify-file-cannot-combine-with-build-options', p_mutex_out.stderr)

            sym_out = tdir / 'sym_out.json'
            sym_out.symlink_to(tdir / 'target_out.json')
            p_sym_out = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--spec-file', str(spec_p),
                    '--output', str(sym_out),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym_out.returncode, 0)
            self.assertIn('gate-evidence-output-symlink-rejected', p_sym_out.stderr)

            p_missing = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring'],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_missing.returncode, 0)
            self.assertIn('build-gate-keyring-requires-spec-or-verify-file', p_missing.stderr)

            # build-signed-gate-bundle 0-gate + verify-signed-gate-bundle --enforce-separation-of-duties
            bundle_out = tdir / 'empty_bundle.json'
            p_bsgb = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
                    '--keyring-file', str(kr_out),
                    '--as-of-utc', '2026-12-15T12:00:00Z',
                    '--enforce-separation-of-duties',
                    '--output', str(bundle_out),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_bsgb.returncode, 0, msg=p_bsgb.stderr)
            empty_doc = json.loads(p_bsgb.stdout)
            self.assertEqual(empty_doc['signed_result_count'], 0)
            self.assertFalse(empty_doc['public_activation_created'])
            self.assertFalse(empty_doc['production_approved'])

            p_vempty = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                    '--file', str(bundle_out),
                    '--keyring-file', str(kr_out),
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_vempty.returncode, 0, msg=p_vempty.stderr)
            vempty_doc = json.loads(p_vempty.stdout)
            self.assertTrue(vempty_doc['verified'])
            self.assertTrue(vempty_doc['separation_of_duties_verified'])

            # Negative: non-object --signed-result rejected
            null_res = tdir / 'null.json'
            null_res.write_text('null\n', encoding='utf-8')
            p_null = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
                    '--keyring-file', str(kr_out),
                    '--signed-result', str(null_res),
                    '--as-of-utc', '2026-12-15T12:00:00Z',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_null.returncode, 0)
            self.assertIn('signed-gate-result-must-be-object', p_null.stderr)

            # Negative: single-key keyring rejected by --enforce-separation-of-duties on build-gate-keyring, build-signed-gate-bundle, and verify-signed-gate-bundle
            single_spec = tdir / 'single_spec.json'
            single_spec.write_text(json.dumps({
                'keys': {
                    'solo-k1': {
                        'public_key_hex': '3' * 64,
                        'issuer_authority': 'veronica-solo-board',
                        'allowed_gates': ['SecurityGate'],
                        'revoked': False,
                    },
                },
            }), encoding='utf-8')
            p_solo_sod = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--spec-file', str(single_spec),
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_solo_sod.returncode, 0)
            self.assertIn('sod-insufficient-active-keys', p_solo_sod.stderr)

            solo_kr_p = tdir / 'solo_kr.json'
            p_solo_kr = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--spec-file', str(single_spec),
                    '--output', str(solo_kr_p),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_solo_kr.returncode, 0, msg=p_solo_kr.stderr)

            solo_bundle_p = tdir / 'solo_bundle.json'
            p_solo_b_sod = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
                    '--keyring-file', str(solo_kr_p),
                    '--as-of-utc', '2026-12-15T12:00:00Z',
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_solo_b_sod.returncode, 0)
            self.assertIn('sod-insufficient-active-keys', p_solo_b_sod.stderr)

            p_solo_b = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
                    '--keyring-file', str(solo_kr_p),
                    '--as-of-utc', '2026-12-15T12:00:00Z',
                    '--output', str(solo_bundle_p),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_solo_b.returncode, 0, msg=p_solo_b.stderr)

            p_solo_v = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                    '--file', str(solo_bundle_p),
                    '--keyring-file', str(solo_kr_p),
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_solo_v.returncode, 0)
            self.assertIn('sod-insufficient-active-keys', p_solo_v.stderr)

            # In bare stdlib (no cryptography), build-signed-gate-bundle MUST fail closed on non-empty --signed-result
            if not HAS_CRYPTOGRAPHY:
                kb_bare = build_kernel_baseline_revision(REPO_ROOT)
                gr_bare = build_gate_result(
                    gate_name='SecurityGate',
                    kernel_baseline_digest=kb_bare['kernel_baseline_digest'],
                    subject_digest=kb_bare['kernel_baseline_digest'],
                    issuer_authority='veronica-predecessor-board',
                    evidence_manifest_digest='sha256:' + '9' * 64,
                    valid_from_utc='2026-12-01T00:00:00Z',
                    valid_until_utc='2027-01-01T00:00:00Z',
                    predecessor_result_digests={'PlatformIntegrationGate': 'sha256:' + '2' * 64},
                    public_extension_targets=[],
                )
                signed_obj_p = tdir / 'signed_obj.json'
                signed_obj_p.write_text(json.dumps({
                    'format': 'veronica-r36-signed-gate-result-v1',
                    'gate_result': gr_bare,
                    'issuer_key_id': 'pre-k1',
                    'signature_algorithm': 'ed25519',
                    'signature_hex': '00' * 64,
                }), encoding='utf-8')
                p_nocrypto = subprocess.run(
                    [
                        sys.executable, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
                        '--keyring-file', str(kr_out),
                        '--signed-result', str(signed_obj_p),
                        '--as-of-utc', '2026-12-15T12:00:00Z',
                    ],
                    capture_output=True, text=True, env=env, timeout=20, check=False,
                )
                self.assertNotEqual(p_nocrypto.returncode, 0)
                self.assertIn('ed25519-cryptography-dependency-missing', p_nocrypto.stderr)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography package not installed in bare stdlib environment')
    def test_pure_cli_zero_python_glue_9gate_ed25519_ceremony(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        kb = build_kernel_baseline_revision(REPO_ROOT)

        sk_contract = _deterministic_seed(11)
        sk_assurance = _deterministic_seed(12)
        sk_owner = _deterministic_seed(13)
        subj_map = {
            'ContractArtifactGate': kb['contract_manifest_digest'],
            'ApplicationDependencyLockGate': kb['lock_baseline_digest'],
            'ApplicationBaselineGate': 'sha256:' + 'a' * 64,
            'PlatformIntegrationGate': 'sha256:' + 'b' * 64,
            'ExtensionFreezeGate': 'sha256:' + 'c' * 64,
            'ReliabilityGate': kb['kernel_baseline_digest'],
            'SecurityGate': kb['kernel_baseline_digest'],
            'CompatibilityEvolutionGate': kb['kernel_baseline_digest'],
            'KernelFreezeGate': kb['kernel_baseline_digest'],
        }
        signer_map = {}
        for g in ('ContractArtifactGate', 'ApplicationDependencyLockGate', 'ApplicationBaselineGate', 'PlatformIntegrationGate', 'ExtensionFreezeGate'):
            signer_map[g] = ('cli-contract-k1', 'veronica-cli-contract-board', 'contract.hex')
        for g in ('ReliabilityGate', 'SecurityGate', 'CompatibilityEvolutionGate'):
            signer_map[g] = ('cli-assurance-k1', 'veronica-cli-assurance-board', 'assurance.hex')
        signer_map['KernelFreezeGate'] = ('cli-owner-k1', 'veronica-cli-release-owner', 'owner.hex')

        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / 'contract.hex').write_text(sk_contract.hex() + '\n', encoding='utf-8')
            (tdir / 'assurance.hex').write_text(sk_assurance.hex() + '\n', encoding='utf-8')
            (tdir / 'owner.hex').write_text(sk_owner.hex() + '\n', encoding='utf-8')

            spec_p = tdir / 'keyring_spec.json'
            spec_p.write_text(json.dumps({
                'keys': {
                    'cli-contract-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_contract).hex(),
                        'issuer_authority': 'veronica-cli-contract-board',
                        'allowed_gates': [
                            'ContractArtifactGate',
                            'ApplicationDependencyLockGate',
                            'ApplicationBaselineGate',
                            'PlatformIntegrationGate',
                            'ExtensionFreezeGate',
                        ],
                        'revoked': False,
                    },
                    'cli-assurance-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_assurance).hex(),
                        'issuer_authority': 'veronica-cli-assurance-board',
                        'allowed_gates': [
                            'ReliabilityGate',
                            'SecurityGate',
                            'CompatibilityEvolutionGate',
                        ],
                        'revoked': False,
                    },
                    'cli-owner-k1': {
                        'public_key_hex': derive_ed25519_public_bytes(sk_owner).hex(),
                        'issuer_authority': 'veronica-cli-release-owner',
                        'allowed_gates': ['KernelFreezeGate'],
                        'revoked': False,
                    },
                },
            }), encoding='utf-8')

            kr_p = tdir / 'trusted_keyring.json'
            p_kr = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-gate-keyring',
                    '--spec-file', str(spec_p),
                    '--enforce-separation-of-duties',
                    '--output', str(kr_p),
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_kr.returncode, 0, msg=p_kr.stderr)

            issued_digests = {}
            signed_paths = []
            for idx, gate in enumerate(ALL_KERNEL_FREEZE_CHAIN_GATES):
                kid, auth, sk_file = signer_map[gate]
                out_p = tdir / f'{idx:02d}_{gate}.json'
                cmd = [
                    sys.executable, '-B', '-m', 'veronica.cli', 'issue-gate-result',
                    '--gate-name', gate,
                    '--kernel-baseline-digest', kb['kernel_baseline_digest'],
                    '--subject-digest', subj_map[gate],
                    '--issuer-authority', auth,
                    '--issuer-key-id', kid,
                    '--private-key-file', str(tdir / sk_file),
                    '--evidence-manifest-digest', 'sha256:' + f'{idx + 1:064x}',
                    '--valid-from-utc', '2026-12-01T00:00:00Z',
                    '--valid-until-utc', '2027-06-01T00:00:00Z',
                    '--output', str(out_p),
                ]
                for pred_gate in GATE_REQUIRED_PREDECESSORS[gate]:
                    cmd.extend(['--predecessor', f'{pred_gate}={issued_digests[pred_gate]}'])
                p_iss = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=20, check=False)
                self.assertEqual(p_iss.returncode, 0, msg=f'{gate}: {p_iss.stderr}')
                issued_doc = json.loads(p_iss.stdout)
                issued_digests[gate] = issued_doc['gate_result']['gate_result_digest']
                signed_paths.append(out_p)

            bundle_p = tdir / 'signed_gate_bundle.json'
            b_cmd = [
                sys.executable, '-B', '-m', 'veronica.cli', 'build-signed-gate-bundle',
                '--keyring-file', str(kr_p),
                '--as-of-utc', '2026-12-15T12:00:00Z',
                '--enforce-separation-of-duties',
                '--output', str(bundle_p),
            ]
            for sp in signed_paths:
                b_cmd.extend(['--signed-result', str(sp)])
            p_b = subprocess.run(b_cmd, capture_output=True, text=True, env=env, timeout=30, check=False)
            self.assertEqual(p_b.returncode, 0, msg=p_b.stderr)
            bundle_doc = json.loads(p_b.stdout)
            self.assertEqual(bundle_doc['signed_result_count'], 9)
            self.assertTrue(bundle_doc['chain_evaluation']['eligible_for_freeze_decision'])
            self.assertFalse(bundle_doc['public_activation_created'])
            self.assertFalse(bundle_doc['production_approved'])

            p_v = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-signed-gate-bundle',
                    '--file', str(bundle_p),
                    '--keyring-file', str(kr_p),
                    '--enforce-separation-of-duties',
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_v.returncode, 0, msg=p_v.stderr)
            ver_doc = json.loads(p_v.stdout)
            self.assertTrue(ver_doc['verified'])
            self.assertTrue(ver_doc['crypto_verified'])
            self.assertTrue(ver_doc['eligible_for_freeze_decision'])
            self.assertTrue(ver_doc['separation_of_duties_verified'])
            self.assertEqual(ver_doc['active_authority_count'], 3)
            self.assertFalse(ver_doc['public_activation_created'])
            self.assertFalse(ver_doc['production_approved'])

    def test_rehearsal_report_verifier_and_bare_fail_closed(self) -> None:
        from veronica.kernel_freeze_chain import _honest_maturity

        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        kb = build_kernel_baseline_revision(REPO_ROOT)

        def _make_report(*, go_exec: bool = True, go_ver: bool = True) -> dict:
            body = {
                'format': SIGNOFF_REHEARSAL_FORMAT,
                'as_of_utc': '2026-12-15T12:00:00Z',
                'kernel_baseline_digest': kb['kernel_baseline_digest'],
                'rehearsal_authority_count': 9,
                'rehearsal_signed_gate_count': 9,
                'rehearsal_keyring_digest': 'sha256:' + '1' * 64,
                'rehearsal_bundle_digest': 'sha256:' + '2' * 64,
                'separation_of_duties_verified': True,
                'python_cli_verified': True,
                'tamper_rejection_verified': True,
                'rogue_keyring_rejection_verified': True,
                'go_witness_executed': go_exec,
                'go_witness_verified': go_ver,
                'rehearsal_only': True,
                'prototype_only': True,
                'formal_kernel_freeze_passed': False,
                'public_activation_created': False,
                'production_approved': False,
                'maturity': _honest_maturity(),
            }
            return {**body, 'rehearsal_report_digest': _canonical_digest(body)}

        def _resign(rep: dict) -> dict:
            b = {k: v for k, v in rep.items() if k != 'rehearsal_report_digest'}
            return {**b, 'rehearsal_report_digest': _canonical_digest(b)}

        good_go = _make_report(go_exec=True, go_ver=True)
        ver_go = verify_8gate_signoff_rehearsal_report(good_go)
        self.assertTrue(ver_go['verified'])
        self.assertTrue(ver_go['rehearsal_only'])
        self.assertTrue(ver_go['go_witness_verified'])
        self.assertFalse(ver_go['formal_kernel_freeze_passed'])
        self.assertFalse(ver_go['public_activation_created'])
        self.assertFalse(ver_go['production_approved'])

        good_nogo = _make_report(go_exec=False, go_ver=False)
        ver_nogo = verify_8gate_signoff_rehearsal_report(good_nogo)
        self.assertTrue(ver_nogo['verified'])
        self.assertFalse(ver_nogo['go_witness_executed'])
        self.assertFalse(ver_nogo['go_witness_verified'])

        # Negative: tampered digest
        bad_dig = copy.deepcopy(good_go)
        bad_dig['rehearsal_keyring_digest'] = 'sha256:' + '9' * 64
        with self.assertRaisesRegex(ValueError, 'rehearsal-report-digest-tampered'):
            verify_8gate_signoff_rehearsal_report(bad_dig)

        # Negative: honesty flag mutations even when outer digest re-signed
        for key, bad_val, err in (
            ('rehearsal_only', False, 'rehearsal-report-flag-must-be-true:rehearsal_only'),
            ('prototype_only', False, 'rehearsal-report-flag-must-be-true:prototype_only'),
            ('formal_kernel_freeze_passed', True, 'rehearsal-report-flag-must-be-false:formal_kernel_freeze_passed'),
            ('public_activation_created', True, 'rehearsal-report-flag-must-be-false:public_activation_created'),
            ('production_approved', True, 'rehearsal-report-flag-must-be-false:production_approved'),
        ):
            mut = copy.deepcopy(good_go)
            mut[key] = bad_val
            with self.assertRaisesRegex(ValueError, err):
                verify_8gate_signoff_rehearsal_report(_resign(mut))

        with self.assertRaisesRegex(ValueError, 'rehearsal-report-go-witness-cannot-be-verified-when-not-executed'):
            verify_8gate_signoff_rehearsal_report(_make_report(go_exec=False, go_ver=True))
        with self.assertRaisesRegex(ValueError, 'rehearsal-report-go-witness-must-be-verified-when-executed'):
            verify_8gate_signoff_rehearsal_report(_make_report(go_exec=True, go_ver=False))

        bad_mat = copy.deepcopy(good_go)
        bad_mat['maturity']['production_approved'] = True
        with self.assertRaisesRegex(ValueError, 'rehearsal-report-maturity-mismatch:production_approved'):
            verify_8gate_signoff_rehearsal_report(_resign(bad_mat))

        extra_key = copy.deepcopy(good_go)
        extra_key['unexpected'] = True
        with self.assertRaisesRegex(ValueError, 'rehearsal-report-unexpected-or-missing-keys'):
            verify_8gate_signoff_rehearsal_report(_resign(extra_key))

        with self.assertRaisesRegex(ValueError, 'rehearsal-report-must-be-object'):
            verify_8gate_signoff_rehearsal_report(None)

        # Direct API fail-fast guards (mutexes, year bounds, nonexistent python/go)
        with self.assertRaisesRegex(ValueError, 'rehearsal-go-flags-mutually-exclusive'):
            rehearse_8gate_signoff(REPO_ROOT, skip_go_witness=True, require_go_witness=True)
        with self.assertRaisesRegex(ValueError, 'rehearsal-go-bin-cannot-combine-with-skip'):
            rehearse_8gate_signoff(REPO_ROOT, skip_go_witness=True, go_bin='go')
        for bad_ts in ('9999-12-31T00:00:00Z', '0001-01-01T00:00:00Z', '1000-01-01T00:00:00Z'):
            with self.assertRaisesRegex(ValueError, 'as-of-utc-out-of-range'):
                rehearse_8gate_signoff(REPO_ROOT, as_of_utc=bad_ts, skip_go_witness=True)
        with self.assertRaisesRegex(ValueError, 'rehearsal-python-executable-not-found'):
            rehearse_8gate_signoff(REPO_ROOT, python_executable='/nonexistent/veronica-python', skip_go_witness=True)
        with self.assertRaisesRegex(ValueError, 'rehearsal-go-binary-not-found'):
            rehearse_8gate_signoff(REPO_ROOT, go_bin='/nonexistent/veronica-go')

        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            rep_p = tdir / 'rehearsal.json'
            rep_p.write_text(json.dumps(good_go, sort_keys=True) + '\n', encoding='utf-8')

            p_vf = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff', '--verify-file', str(rep_p)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_vf.returncode, 0, msg=p_vf.stderr)
            self.assertTrue(json.loads(p_vf.stdout)['verified'])

            for extra_args in (['--output', str(tdir / 'x.json')], ['--skip-go-witness']):
                p_mx = subprocess.run(
                    [sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff', '--verify-file', str(rep_p)] + extra_args,
                    capture_output=True, text=True, env=env, timeout=20, check=False,
                )
                self.assertNotEqual(p_mx.returncode, 0)
                self.assertIn('verify-file-cannot-combine-with-build-options', p_mx.stderr)

            sym_out = tdir / 'sym_rep.json'
            sym_out.symlink_to(tdir / 'target_rep.json')
            p_sym = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff', '--skip-go-witness', '--output', str(sym_out)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym.returncode, 0)
            self.assertIn('gate-evidence-output-symlink-rejected', p_sym.stderr)

            if not HAS_CRYPTOGRAPHY:
                p_nocry = subprocess.run(
                    [sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff', '--skip-go-witness'],
                    capture_output=True, text=True, env=env, timeout=20, check=False,
                )
                self.assertNotEqual(p_nocry.returncode, 0)
                self.assertIn('ed25519-cryptography-dependency-missing', p_nocry.stderr)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, 'cryptography package not installed in bare stdlib environment')
    def test_live_rehearse_8gate_signoff_cli_with_go_witness(self) -> None:
        import shutil

        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        candidates = []
        which_go = shutil.which('go')
        if which_go is not None:
            candidates.append(which_go)
        mise_go = Path.home() / '.local' / 'share' / 'mise' / 'installs' / 'go' / '1.26.10' / 'bin' / 'go'
        if mise_go.is_file():
            candidates.append(str(mise_go))
        go_bin = None
        for cand in candidates:
            probe = subprocess.run([cand, 'version'], capture_output=True, text=True, timeout=10, check=False)
            if probe.returncode == 0:
                go_bin = cand
                break

        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            rep_path = tdir / 'live_rehearsal.json'
            cmd = [
                sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff',
                '--as-of-utc', '2026-12-15T12:00:00Z',
                '--output', str(rep_path),
            ]
            if go_bin is not None:
                # Pass a relative symlink wrapper to prove relative --go-bin survives cwd=tools/witness_go
                go_link = tdir / 'go_wrapper'
                go_link.symlink_to(go_bin)
                rel_go = os.path.relpath(str(go_link), start=str(REPO_ROOT))
                cmd.extend(['--require-go-witness', '--go-bin', rel_go])
            else:
                cmd.append('--skip-go-witness')

            p_run = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, env=env, timeout=300, check=False)
            self.assertEqual(p_run.returncode, 0, msg=p_run.stderr)
            doc = json.loads(p_run.stdout)
            self.assertEqual(doc['format'], SIGNOFF_REHEARSAL_FORMAT)
            self.assertEqual(doc['rehearsal_authority_count'], 9)
            self.assertEqual(doc['rehearsal_signed_gate_count'], 9)
            self.assertTrue(doc['separation_of_duties_verified'])
            self.assertTrue(doc['python_cli_verified'])
            self.assertTrue(doc['tamper_rejection_verified'])
            self.assertTrue(doc['rogue_keyring_rejection_verified'])
            self.assertTrue(doc['rehearsal_only'])
            self.assertTrue(doc['prototype_only'])
            self.assertFalse(doc['formal_kernel_freeze_passed'])
            self.assertFalse(doc['public_activation_created'])
            self.assertFalse(doc['production_approved'])
            if go_bin is not None:
                self.assertTrue(doc['go_witness_executed'])
                self.assertTrue(doc['go_witness_verified'])

            p_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff', '--verify-file', str(rep_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            ver = json.loads(p_ver.stdout)
            self.assertTrue(ver['verified'])
            self.assertEqual(ver['rehearsal_report_digest'], doc['rehearsal_report_digest'])

            # Also verify --skip-go-witness path cleanly records go_witness_executed=False
            skip_path = tdir / 'skip_go_rehearsal.json'
            p_skip = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'rehearse-8gate-signoff',
                    '--skip-go-witness',
                    '--output', str(skip_path),
                ],
                capture_output=True, text=True, env=env, timeout=240, check=False,
            )
            self.assertEqual(p_skip.returncode, 0, msg=p_skip.stderr)
            skip_doc = json.loads(p_skip.stdout)
            self.assertFalse(skip_doc['go_witness_executed'])
            self.assertFalse(skip_doc['go_witness_verified'])
            self.assertTrue(verify_8gate_signoff_rehearsal_report(skip_doc)['verified'])


if __name__ == '__main__':
    unittest.main()
