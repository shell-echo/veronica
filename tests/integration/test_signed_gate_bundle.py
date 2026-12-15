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
    SIGNED_GATE_BUNDLE_FORMAT,
    build_gate_keyring,
    build_signed_gate_bundle,
    load_ed25519_private_key_hex_file,
    sign_gate_result,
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
                ],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            cli_ver = json.loads(p_ver.stdout)
            self.assertTrue(cli_ver['verified'])
            self.assertTrue(cli_ver['eligible_for_freeze_decision'])
            self.assertEqual(cli_ver['signed_gate_bundle_digest'], bundle['signed_gate_bundle_digest'])


if __name__ == '__main__':
    unittest.main()
