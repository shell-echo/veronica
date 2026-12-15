"""Integration tests for CT724-CT727 r36 post-integration Gate evidence verifiers."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.gate_evidence_verifiers import (
    GATE_EVIDENCE_FORMAT,
    _build_evidence_bundle,
    _verify_go_mod_zero_dependencies,
    run_compatibility_gate_evidence,
    run_reliability_gate_evidence,
    run_security_gate_evidence,
    verify_gate_evidence_bundle,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestGateEvidenceVerifiers(unittest.TestCase):
    def test_security_gate_live_evidence_determinism_and_offline_tamper_guards(self) -> None:
        b1 = run_security_gate_evidence(REPO_ROOT)
        b2 = run_security_gate_evidence(REPO_ROOT)

        self.assertEqual(b1['format'], GATE_EVIDENCE_FORMAT)
        self.assertEqual(b1['gate_name'], 'SecurityGate')
        self.assertEqual(b1['subject_branch'], 'KernelBaselineRevision')
        self.assertEqual(b1['check_count'], 10)
        self.assertEqual(b1['passed_count'], 10)
        self.assertEqual(b1['failed_count'], 0)
        self.assertTrue(b1['all_checks_passed'])
        self.assertTrue(b1['prototype_only'])
        self.assertFalse(b1['formal_gate_passed'])
        self.assertFalse(b1['maturity']['formal_contract_gate_passed'])
        self.assertFalse(b1['maturity']['production_approved'])
        self.assertEqual(b1['maturity']['original_parents_open'], 8600)
        self.assertEqual(b1['maturity']['r36_49_formal_status'], 'not_executed')
        self.assertEqual([c['check_id'] for c in b1['checks']], [f'SEC-{i:02d}' for i in range(1, 11)])
        # Strictly deterministic across repeated runs (zero temp-path / nonce / timestamp drift)
        self.assertEqual(b1['evidence_digest'], b2['evidence_digest'])

        ver = verify_gate_evidence_bundle(b1)
        self.assertTrue(ver['verified'])
        self.assertEqual(ver['evidence_digest'], b1['evidence_digest'])

        # Negative tamper & contract enforcement cases
        tampered_detail = copy.deepcopy(b1)
        tampered_detail['checks'][0]['detail'] = 'tampered'
        with self.assertRaisesRegex(ValueError, 'gate-evidence-digest-mismatch'):
            verify_gate_evidence_bundle(tampered_detail)

        extra_key = copy.deepcopy(b1)
        extra_key['injected'] = 1
        with self.assertRaisesRegex(ValueError, 'gate-evidence-unexpected-or-missing-keys'):
            verify_gate_evidence_bundle(extra_key)

        bad_formal = copy.deepcopy(b1)
        bad_formal['formal_gate_passed'] = True
        with self.assertRaisesRegex(ValueError, 'gate-evidence-formal-gate-must-be-false'):
            verify_gate_evidence_bundle(bad_formal)

        bad_proto = copy.deepcopy(b1)
        bad_proto['prototype_only'] = False
        with self.assertRaisesRegex(ValueError, 'gate-evidence-prototype-only-must-be-true'):
            verify_gate_evidence_bundle(bad_proto)

        bad_mat = copy.deepcopy(b1)
        bad_mat['maturity']['formal_contract_gate_passed'] = True
        with self.assertRaisesRegex(ValueError, 'gate-evidence-maturity-mismatch'):
            verify_gate_evidence_bundle(bad_mat)

        dup_id = copy.deepcopy(b1)
        dup_id['checks'][1]['check_id'] = dup_id['checks'][0]['check_id']
        with self.assertRaisesRegex(ValueError, 'gate-evidence-duplicate-check-id'):
            verify_gate_evidence_bundle(dup_id)

        bool_count = copy.deepcopy(b1)
        bool_count['check_count'] = True
        with self.assertRaisesRegex(ValueError, 'gate-evidence-check-count-mismatch'):
            verify_gate_evidence_bundle(bool_count)

        bad_gate = copy.deepcopy(b1)
        bad_gate['gate_name'] = 'ProductionApproval'
        with self.assertRaisesRegex(ValueError, 'gate-evidence-unsupported-gate'):
            verify_gate_evidence_bundle(bad_gate)

        # Cross-gate substitution must fail closed when expected_gate_name is enforced
        rel_bundle = _build_evidence_bundle(
            'ReliabilityGate',
            b1['kernel_baseline_digest'],
            [{'check_id': 'REL-01', 'domain': 'concurrency', 'passed': True, 'detail': 'ok'}],
        )
        self.assertTrue(verify_gate_evidence_bundle(rel_bundle, expected_gate_name='ReliabilityGate')['verified'])
        with self.assertRaisesRegex(ValueError, 'gate-evidence-gate-name-mismatch'):
            verify_gate_evidence_bundle(rel_bundle, expected_gate_name='SecurityGate')

        # Ambient operator env vars must NOT affect offline determinism or leak out
        polluted_keys = {
            'VERONICA_LLM_BASE_URL': 'http://127.0.0.1:1/unreachable',
            'VERONICA_LLM_API_KEY': 'dummy-unused-key',
            'VERONICA_LLM_PROVIDER_ID': 'polluted-provider',
            'VERONICA_AGENT_POSTGRES_DSN': 'postgresql://u:p@127.0.0.1:1/db',
            'VERONICA_RBAC_POLICY_FILE': '/nonexistent/rbac_policy.json',
        }
        saved_env = {k: os.environ.get(k) for k in polluted_keys}
        try:
            for k, v in polluted_keys.items():
                os.environ[k] = v
            b_env = run_security_gate_evidence(REPO_ROOT)
            self.assertEqual(b_env['evidence_digest'], b1['evidence_digest'])
            for k, v in polluted_keys.items():
                self.assertEqual(os.environ.get(k), v)
        finally:
            for k, prev in saved_env.items():
                if prev is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = prev

    def test_cli_verify_security_gate_roundtrip_and_strict_file_guards(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"

        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            out_path = tmp_dir / 'security_gate_evidence.json'
            sym_path = tmp_dir / 'sym_evidence.json'
            sym_path.symlink_to(out_path)
            sub_dir = tmp_dir / 'a_dir'
            sub_dir.mkdir()

            p_run = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--output', str(out_path)],
                capture_output=True, text=True, env=env, timeout=30, check=False,
            )
            self.assertEqual(p_run.returncode, 0, msg=p_run.stderr)
            doc = json.loads(p_run.stdout)
            self.assertTrue(doc['all_checks_passed'])
            self.assertTrue(out_path.is_file())

            p_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(out_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            ver = json.loads(p_ver.stdout)
            self.assertTrue(ver['verified'])
            self.assertEqual(ver['evidence_digest'], doc['evidence_digest'])

            # Cross-gate bundle rejected by verify-security-gate --verify-file
            rel_path = tmp_dir / 'rel_evidence.json'
            rel_doc = _build_evidence_bundle(
                'ReliabilityGate',
                doc['kernel_baseline_digest'],
                [{'check_id': 'REL-01', 'domain': 'concurrency', 'passed': True, 'detail': 'ok'}],
            )
            rel_path.write_text(json.dumps(rel_doc), encoding='utf-8')
            p_x = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(rel_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_x.returncode, 0)
            self.assertIn('gate-evidence-gate-name-mismatch', p_x.stderr)

            # Duplicate JSON keys rejected fail-closed
            dup_path = tmp_dir / 'dup_keys.json'
            raw_json = out_path.read_text(encoding='utf-8').strip()
            dup_json = '{"formal_gate_passed": true, ' + raw_json[1:]
            dup_path.write_text(dup_json, encoding='utf-8')
            p_dup = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(dup_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_dup.returncode, 0)
            self.assertIn('gate-evidence-duplicate-json-key', p_dup.stderr)

            # Non-finite JSON constants (NaN/Infinity) rejected fail-closed
            nan_path = tmp_dir / 'nan_val.json'
            nan_path.write_text('{"check_count": NaN}', encoding='utf-8')
            p_nan = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(nan_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_nan.returncode, 0)
            self.assertIn('gate-evidence-non-finite-json-constant', p_nan.stderr)

            # Non-object JSON rejected fail-closed
            arr_path = tmp_dir / 'arr.json'
            arr_path.write_text('[]', encoding='utf-8')
            p_arr = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(arr_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_arr.returncode, 0)
            self.assertIn('gate-evidence-must-be-object', p_arr.stderr)

            # Directory & FIFO rejected fail-closed without blocking
            p_dir_in = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(sub_dir)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_dir_in.returncode, 0)
            self.assertIn('gate-evidence-file-must-be-regular', p_dir_in.stderr)

            p_dir_out = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--output', str(sub_dir)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_dir_out.returncode, 0)
            self.assertIn('gate-evidence-output-must-be-regular', p_dir_out.stderr)

            if hasattr(os, 'mkfifo'):
                fifo_path = tmp_dir / 'evidence.fifo'
                os.mkfifo(str(fifo_path))
                p_fifo = subprocess.run(
                    [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(fifo_path)],
                    capture_output=True, text=True, env=env, timeout=10, check=False,
                )
                self.assertNotEqual(p_fifo.returncode, 0)
                self.assertIn('gate-evidence-file-must-be-regular', p_fifo.stderr)

            # Symlink input & output rejected fail-closed
            p_sym_in = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(sym_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym_in.returncode, 0)
            self.assertIn('gate-evidence-file-symlink-rejected', p_sym_in.stderr)

            p_sym_out = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--output', str(sym_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_sym_out.returncode, 0)
            self.assertIn('gate-evidence-output-symlink-rejected', p_sym_out.stderr)

            p_mix = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-security-gate', '--verify-file', str(out_path), '--output', str(out_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_mix.returncode, 0)
            self.assertIn('verify-file-cannot-combine-with-build-options', p_mix.stderr)

    def test_reliability_gate_live_evidence_determinism_and_cli_roundtrip(self) -> None:
        b1 = run_reliability_gate_evidence(REPO_ROOT)
        b2 = run_reliability_gate_evidence(REPO_ROOT)

        self.assertEqual(b1['format'], GATE_EVIDENCE_FORMAT)
        self.assertEqual(b1['gate_name'], 'ReliabilityGate')
        self.assertEqual(b1['subject_branch'], 'KernelBaselineRevision')
        self.assertEqual(b1['check_count'], 8)
        self.assertEqual(b1['passed_count'], 8, msg=json.dumps(b1['checks'], indent=2))
        self.assertEqual(b1['failed_count'], 0)
        self.assertTrue(b1['all_checks_passed'])
        self.assertTrue(b1['prototype_only'])
        self.assertFalse(b1['formal_gate_passed'])
        self.assertEqual([c['check_id'] for c in b1['checks']], [f'REL-{i:02d}' for i in range(1, 9)])
        self.assertEqual(b1['evidence_digest'], b2['evidence_digest'])

        ver = verify_gate_evidence_bundle(b1, expected_gate_name='ReliabilityGate')
        self.assertTrue(ver['verified'])
        self.assertEqual(ver['evidence_digest'], b1['evidence_digest'])
        with self.assertRaisesRegex(ValueError, 'gate-evidence-gate-name-mismatch'):
            verify_gate_evidence_bundle(b1, expected_gate_name='SecurityGate')

        # Polluted VERONICA_* and HTTP_PROXY env vars must not break REL-04 or alter digest
        polluted_rel = {
            'VERONICA_LLM_BASE_URL': 'http://127.0.0.1:1/unreachable',
            'VERONICA_AGENT_POSTGRES_DSN': 'postgresql://u:p@127.0.0.1:1/db',
            'VERONICA_INTERSERVICE_SECRET': 'polluted-interservice-secret-0123456789',
            'VERONICA_RBAC_POLICY_FILE': '/nonexistent/rbac.json',
            'HTTP_PROXY': 'http://127.0.0.1:1',
            'http_proxy': 'http://127.0.0.1:1',
        }
        saved_rel = {k: os.environ.get(k) for k in polluted_rel}
        try:
            for k, v in polluted_rel.items():
                os.environ[k] = v
            b_env = run_reliability_gate_evidence(REPO_ROOT)
            self.assertEqual(b_env['evidence_digest'], b1['evidence_digest'])
            for k, v in polluted_rel.items():
                self.assertEqual(os.environ.get(k), v)
        finally:
            for k, prev in saved_rel.items():
                if prev is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = prev

        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        with TemporaryDirectory() as tmp:
            out_path = Path(tmp) / 'reliability_gate_evidence.json'
            p_run = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-reliability-gate', '--output', str(out_path)],
                capture_output=True, text=True, env=env, timeout=45, check=False,
            )
            self.assertEqual(p_run.returncode, 0, msg=p_run.stderr)
            doc = json.loads(p_run.stdout)
            self.assertEqual(doc['evidence_digest'], b1['evidence_digest'])

            p_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-reliability-gate', '--verify-file', str(out_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            self.assertEqual(json.loads(p_ver.stdout)['evidence_digest'], doc['evidence_digest'])

            # Cross-gate substitution rejected by verify-reliability-gate --verify-file
            sec_path = Path(tmp) / 'sec_evidence.json'
            sec_doc = _build_evidence_bundle(
                'SecurityGate',
                doc['kernel_baseline_digest'],
                [{'check_id': 'SEC-01', 'domain': 'isolation', 'passed': True, 'detail': 'ok'}],
            )
            sec_path.write_text(json.dumps(sec_doc), encoding='utf-8')
            p_x = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-reliability-gate', '--verify-file', str(sec_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_x.returncode, 0)
            self.assertIn('gate-evidence-gate-name-mismatch', p_x.stderr)

    def test_compatibility_gate_live_evidence_determinism_and_cli_roundtrip(self) -> None:
        b1 = run_compatibility_gate_evidence(REPO_ROOT)
        b2 = run_compatibility_gate_evidence(REPO_ROOT)

        self.assertEqual(b1['format'], GATE_EVIDENCE_FORMAT)
        self.assertEqual(b1['gate_name'], 'CompatibilityEvolutionGate')
        self.assertEqual(b1['subject_branch'], 'KernelBaselineRevision')
        self.assertEqual(b1['check_count'], 8)
        self.assertEqual(b1['passed_count'], 8, msg=json.dumps(b1['checks'], indent=2))
        self.assertEqual(b1['failed_count'], 0)
        self.assertTrue(b1['all_checks_passed'])
        self.assertTrue(b1['prototype_only'])
        self.assertFalse(b1['formal_gate_passed'])
        self.assertEqual([c['check_id'] for c in b1['checks']], [f'CMP-{i:02d}' for i in range(1, 9)])
        self.assertEqual(b1['evidence_digest'], b2['evidence_digest'])

        ver = verify_gate_evidence_bundle(b1, expected_gate_name='CompatibilityEvolutionGate')
        self.assertTrue(ver['verified'])
        self.assertEqual(ver['evidence_digest'], b1['evidence_digest'])
        with self.assertRaisesRegex(ValueError, 'gate-evidence-gate-name-mismatch'):
            verify_gate_evidence_bundle(b1, expected_gate_name='SecurityGate')

        # Ambient VERONICA_* pollution must not affect CompatibilityEvolutionGate determinism
        polluted_cmp = {
            'VERONICA_LLM_BASE_URL': 'http://127.0.0.1:1/unreachable',
            'VERONICA_AGENT_POSTGRES_DSN': 'postgresql://u:p@127.0.0.1:1/db',
            'VERONICA_RBAC_POLICY_FILE': '/nonexistent/rbac.json',
        }
        saved_cmp = {k: os.environ.get(k) for k in polluted_cmp}
        try:
            for k, v in polluted_cmp.items():
                os.environ[k] = v
            b_env = run_compatibility_gate_evidence(REPO_ROOT)
            self.assertEqual(b_env['evidence_digest'], b1['evidence_digest'])
            for k, v in polluted_cmp.items():
                self.assertEqual(os.environ.get(k), v)
        finally:
            for k, prev in saved_cmp.items():
                if prev is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = prev

        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        with TemporaryDirectory() as tmp:
            out_path = Path(tmp) / 'compatibility_gate_evidence.json'
            p_run = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-compatibility-gate', '--output', str(out_path)],
                capture_output=True, text=True, env=env, timeout=45, check=False,
            )
            self.assertEqual(p_run.returncode, 0, msg=p_run.stderr)
            doc = json.loads(p_run.stdout)
            self.assertEqual(doc['evidence_digest'], b1['evidence_digest'])

            p_ver = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-compatibility-gate', '--verify-file', str(out_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertEqual(p_ver.returncode, 0, msg=p_ver.stderr)
            self.assertEqual(json.loads(p_ver.stdout)['evidence_digest'], doc['evidence_digest'])

            # Cross-gate substitution rejected by verify-compatibility-gate --verify-file
            rel_path = Path(tmp) / 'rel_evidence.json'
            rel_doc = _build_evidence_bundle(
                'ReliabilityGate',
                doc['kernel_baseline_digest'],
                [{'check_id': 'REL-01', 'domain': 'concurrency', 'passed': True, 'detail': 'ok'}],
            )
            rel_path.write_text(json.dumps(rel_doc), encoding='utf-8')
            p_x = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-compatibility-gate', '--verify-file', str(rel_path)],
                capture_output=True, text=True, env=env, timeout=20, check=False,
            )
            self.assertNotEqual(p_x.returncode, 0)
            self.assertIn('gate-evidence-gate-name-mismatch', p_x.stderr)

            # Negative tests for strict allowlist _verify_go_mod_zero_dependencies
            good_dir = Path(tmp) / 'gomod_ok'
            good_dir.mkdir()
            good_mod = good_dir / 'go.mod'
            good_mod.write_text('module example.com/w\n\ngo 1.26.10\n', encoding='utf-8')
            _verify_go_mod_zero_dependencies(good_mod)

            bad_cases = [
                ('require', 'module example.com/w\ngo 1.26.10\nrequire example.com/dep v1.0.0\n', 'go-mod-disallowed-directive:require'),
                ('replace', 'module example.com/w\ngo 1.26.10\nreplace example.com/a => ./a\n', 'go-mod-disallowed-directive:replace'),
                ('tool', 'module example.com/w\ngo 1.26.10\ntool example.com/cmd\n', 'go-mod-disallowed-directive:tool'),
                ('bom', '\ufeffmodule example.com/w\ngo 1.26.10\n', 'go-mod-utf8-bom-rejected'),
                ('empty', '', 'go-mod-missing-module-or-go-directive'),
            ]
            for label, content, err_pat in bad_cases:
                case_dir = Path(tmp) / f'gomod_{label}'
                case_dir.mkdir()
                m = case_dir / 'go.mod'
                m.write_text(content, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, err_pat):
                    _verify_go_mod_zero_dependencies(m)

            sym_dir = Path(tmp) / 'gomod_sym'
            sym_dir.mkdir()
            sym_mod = sym_dir / 'go.mod'
            sym_mod.symlink_to(good_mod)
            with self.assertRaisesRegex(ValueError, 'go-mod-symlink-rejected'):
                _verify_go_mod_zero_dependencies(sym_mod)

            (good_dir / 'go.sum').write_text('', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'go-sum-forbidden-for-zero-dep-module'):
                _verify_go_mod_zero_dependencies(good_mod)


if __name__ == '__main__':
    unittest.main()
