"""Integration tests for CT623/CT624 formal-Gate handoff packet builder & anti-tamper verifier."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from veronica.container_verifier import (
    CONTAINER_STACK_FORMAT,
    MULTITENANT_CONTAINER_FORMAT,
    validate_container_packaging_contracts,
    validate_multitenant_container_contracts,
)
from veronica.handoff_packet import (
    FULL_HANDOFF_RUN_FORMAT,
    HANDOFF_PACKET_FORMAT,
    _audit_pyproject_zero_runtime_deps,
    _audit_toolchain_lockfile,
    _canonical_digest,
    build_handoff_packet,
    run_full_handoff_pipeline,
    verify_handoff_packet,
)
from veronica.target_env_runner import TARGET_ENV_BUNDLE_FORMAT


REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_valid_target_env_report(obs_digest: str) -> dict:
    det_body = {
        'format': TARGET_ENV_BUNDLE_FORMAT,
        'all_checks_passed': True,
        'maturity': {
            'formal_contract_gate_passed': False,
            'application_dependency_lock_passed': False,
            'platform_integration_gate_passed': False,
            'deployment_qualified': False,
            'production_approved': False,
            'original_parents_open': 8600,
            'r36_49_formal_status': 'not_executed',
        },
        'multiprocess_topology': {
            'targets_verified': [1, 2, 3, 4, 5, 6, 7, 8],
            'total_sqlite_stores': 17,
            'observation_digest': obs_digest,
        },
        'multitenant_isolation': {
            'verified': True,
            'tenants_verified': 2,
            'work_orders_verified': 4,
            'total_sqlite_stores': 68,
            'cold_restart_recovery_verified': True,
        },
        'governed_module_lifecycle': {
            'verified': True,
            'module_id': 'echo-governed-module',
            'dependent_module_id': 'audit-summary-module',
            'cascading_revocation_blocked': True,
            'cold_restart_invocation_verified': True,
            'bp02_store_exists': True,
            'module_lifecycle_report_digest': 'sha256:' + 'ef' * 32,
        },
    }
    det_digest = _canonical_digest(det_body)
    full_body = {
        **det_body,
        'host_environment': {
            'platform_system': 'Darwin',
            'platform_machine': 'arm64',
            'python_version': '3.13.16',
        },
        'deterministic_evidence_digest': det_digest,
    }
    return {
        **full_body,
        'target_evidence_bundle_digest': _canonical_digest(full_body),
    }


def _make_valid_container_stack_report(obs_digest: str, contract_digests: dict) -> dict:
    body = {
        'format': CONTAINER_STACK_FORMAT,
        'mode': 'live_5_containers',
        'verified': True,
        'services_verified': ['bp03', 'bp02', 'bp01', 'bp04', 'gateway'],
        'stateful_containers_sigkill_recovery_verified': ['bp01', 'bp03', 'bp02', 'bp04'],
        'gateway_read_only_rootfs_verified': True,
        'observation_digest': obs_digest,
        'contract_digests': dict(contract_digests),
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
    return {
        **body,
        'container_stack_digest': _canonical_digest(body),
    }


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

            # CLI --verify-file combined with --output or --multitenant-container-report fails closed (CT623 P3-3 / CT639 P3-1)
            for extra_flag in ('--output', '--multitenant-container-report'):
                with self.subTest(mutual_exclusion=extra_flag):
                    proc_bad = subprocess.run(
                        [
                            sys.executable, '-B', '-m', 'veronica.cli', 'build-handoff-packet',
                            '--verify-file', str(out_path),
                            extra_flag, str(Path(tmp) / 'ignored.json'),
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                        timeout=30,
                    )
                    self.assertNotEqual(proc_bad.returncode, 0)
                    self.assertIn('verify-file-cannot-combine-with-build-options', proc_bad.stderr)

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

    def test_runtime_report_cryptographic_binding_and_cross_os_guards(self) -> None:
        obs_digest = 'sha256:' + 'ab' * 32
        contracts = validate_container_packaging_contracts(REPO_ROOT)
        mt_contracts = validate_multitenant_container_contracts(REPO_ROOT)
        te_report = _make_valid_target_env_report(obs_digest)
        cs_report = _make_valid_container_stack_report(obs_digest, contracts['contract_digests'])

        def _make_valid_mt_container_report(contract_digests: dict) -> dict:
            body = {
                'format': MULTITENANT_CONTAINER_FORMAT,
                'mode': 'live_multitenant_container',
                'verified': True,
                'tenants_verified': 2,
                'work_orders_verified': 2,
                'auth_and_isolation_verified': {
                    'unsigned_rejected_401': True,
                    'forged_principal_rejected_401': True,
                    'cross_tenant_rejected_403': True,
                },
                'sigkill_cold_recovery_verified': True,
                'read_only_rootfs_verified': True,
                'governed_modules_verified': True,
                'module_audit_verified': True,
                'contract_digests': dict(contract_digests),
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
            return {**body, 'multitenant_container_digest': _canonical_digest(body)}

        mt_report = _make_valid_mt_container_report(mt_contracts['contract_digests'])

        with tempfile.TemporaryDirectory(prefix='veronica-ct624-bind-') as tmp:
            te_path = Path(tmp) / 'te.json'
            cs_path = Path(tmp) / 'cs.json'
            mt_path = Path(tmp) / 'mt.json'
            out_path = Path(tmp) / 'bound_handoff.json'
            te_path.write_text(json.dumps(te_report), encoding='utf-8')
            cs_path.write_text(json.dumps(cs_report), encoding='utf-8')
            mt_path.write_text(json.dumps(mt_report), encoding='utf-8')

            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'build-handoff-packet',
                    '--repo-root', str(REPO_ROOT),
                    '--target-env-report', str(te_path),
                    '--container-stack-report', str(cs_path),
                    '--multitenant-container-report', str(mt_path),
                    '--output', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            bound = json.loads(out_path.read_text(encoding='utf-8'))
            attached = bound['attached_runtime_evidence']
            self.assertEqual(attached['target_env']['observation_digest'], obs_digest)
            self.assertEqual(attached['target_env']['multitenant_total_sqlite_stores'], 68)
            self.assertEqual(attached['target_env']['multitenant_work_orders_verified'], 4)
            self.assertEqual(
                attached['target_env']['governed_module_lifecycle_report_digest'],
                'sha256:' + 'ef' * 32,
            )
            self.assertEqual(attached['container_stack']['observation_digest'], obs_digest)
            self.assertEqual(
                attached['multitenant_container']['multitenant_container_digest'],
                mt_report['multitenant_container_digest'],
            )
            self.assertEqual(attached['multitenant_container']['tenants_verified'], 2)
            self.assertIs(attached['multitenant_container']['governed_modules_verified'], True)
            self.assertIs(attached['multitenant_container']['module_audit_verified'], True)
            self.assertIs(attached['cross_report_observation_digest_matched'], True)
            self.assertTrue(verify_handoff_packet(bound)['verified'])

        # Multitenant container report tamper / contract drift / readonly fail-closed (CT639)
        mt_tampered = json.loads(json.dumps(mt_report))
        mt_tampered['tenants_verified'] = 99
        with self.assertRaisesRegex(ValueError, 'handoff-mt-container-report-counts-invalid'):
            build_handoff_packet(REPO_ROOT, multitenant_container_report=mt_tampered)

        mt_bad_digest = json.loads(json.dumps(mt_report))
        mt_bad_digest['multitenant_container_digest'] = 'sha256:' + '00' * 32
        with self.assertRaisesRegex(ValueError, 'handoff-mt-container-report-tampered'):
            build_handoff_packet(REPO_ROOT, multitenant_container_report=mt_bad_digest)

        mt_stale_digests = dict(mt_contracts['contract_digests'])
        mt_stale_digests['compose_multitenant_sha256'] = 'sha256:' + '11' * 32
        with self.assertRaisesRegex(ValueError, 'handoff-mt-container-report-contract-drift'):
            build_handoff_packet(REPO_ROOT, multitenant_container_report=_make_valid_mt_container_report(mt_stale_digests))

        mt_no_ro = _make_valid_mt_container_report(mt_contracts['contract_digests'])
        mt_no_ro['read_only_rootfs_verified'] = False
        mt_no_ro_body = {k: v for k, v in mt_no_ro.items() if k != 'multitenant_container_digest'}
        mt_no_ro['multitenant_container_digest'] = _canonical_digest(mt_no_ro_body)
        with self.assertRaisesRegex(ValueError, 'handoff-mt-container-report-readonly-not-verified'):
            build_handoff_packet(REPO_ROOT, multitenant_container_report=mt_no_ro)

        # Fine-grained multitenant container negative cases (CT639 P3-1)
        def _resign_mt(rep: dict) -> dict:
            body = {k: v for k, v in rep.items() if k != 'multitenant_container_digest'}
            return {**body, 'multitenant_container_digest': _canonical_digest(body)}

        mt_bad_cases = (
            ('sigkill_false', lambda r: r.__setitem__('sigkill_cold_recovery_verified', False), 'handoff-mt-container-report-sigkill-not-verified'),
            ('auth_false', lambda r: r['auth_and_isolation_verified'].__setitem__('forged_principal_rejected_401', False), 'handoff-mt-container-report-auth-isolation-invalid'),
            ('maturity_forged', lambda r: r['maturity'].__setitem__('original_parents_open', 0), 'handoff-mt-container-report-maturity-invalid'),
            ('tenants_float', lambda r: r.__setitem__('tenants_verified', 2.0), 'handoff-mt-container-report-counts-invalid'),
            ('tenants_bool', lambda r: r.__setitem__('tenants_verified', True), 'handoff-mt-container-report-counts-invalid'),
            ('wo_float', lambda r: r.__setitem__('work_orders_verified', 2.0), 'handoff-mt-container-report-counts-invalid'),
            ('wo_bool', lambda r: r.__setitem__('work_orders_verified', True), 'handoff-mt-container-report-counts-invalid'),
            ('governed_modules_false', lambda r: r.__setitem__('governed_modules_verified', False), 'handoff-mt-container-report-governed-modules-not-verified'),
            ('governed_modules_missing', lambda r: r.pop('governed_modules_verified'), 'handoff-mt-container-report-governed-modules-not-verified'),
            ('module_audit_false', lambda r: r.__setitem__('module_audit_verified', False), 'handoff-mt-container-report-module-audit-not-verified'),
            ('module_audit_missing', lambda r: r.pop('module_audit_verified'), 'handoff-mt-container-report-module-audit-not-verified'),
        )
        for label, mutator, expected_err in mt_bad_cases:
            with self.subTest(mt_container_case=label):
                rep = _make_valid_mt_container_report(mt_contracts['contract_digests'])
                mutator(rep)
                with self.assertRaisesRegex(ValueError, expected_err):
                    build_handoff_packet(REPO_ROOT, multitenant_container_report=_resign_mt(rep))

        # Cross-OS observation_digest mismatch fails closed
        cs_mismatch = _make_valid_container_stack_report('sha256:' + 'cd' * 32, contracts['contract_digests'])
        with self.assertRaisesRegex(ValueError, 'handoff-cross-report-observation-digest-mismatch'):
            build_handoff_packet(REPO_ROOT, target_env_report=te_report, container_stack_report=cs_mismatch)

        # Stale container contract_digests fails closed
        stale_digests = dict(contracts['contract_digests'])
        stale_digests['dockerfile_sha256'] = 'sha256:' + '00' * 32
        cs_stale = _make_valid_container_stack_report(obs_digest, stale_digests)
        with self.assertRaisesRegex(ValueError, 'handoff-container-report-contract-drift'):
            build_handoff_packet(REPO_ROOT, container_stack_report=cs_stale)

        # Layer 5 governed_module_lifecycle negative cases fail closed (CT652)
        def _resign_te(rep: dict) -> dict:
            det = {
                k: v for k, v in rep.items()
                if k not in ('host_environment', 'deterministic_evidence_digest', 'target_evidence_bundle_digest')
            }
            full = {**det, 'host_environment': rep['host_environment'], 'deterministic_evidence_digest': _canonical_digest(det)}
            return {**full, 'target_evidence_bundle_digest': _canonical_digest(full)}

        gm_bad_cases = (
            ('missing_gm', lambda r: r.pop('governed_module_lifecycle')),
            ('gm_not_verified', lambda r: r['governed_module_lifecycle'].__setitem__('verified', False)),
            ('gm_no_cascade', lambda r: r['governed_module_lifecycle'].__setitem__('cascading_revocation_blocked', False)),
            ('gm_bad_digest', lambda r: r['governed_module_lifecycle'].__setitem__('module_lifecycle_report_digest', 'not-a-digest')),
        )
        for label, mutator in gm_bad_cases:
            with self.subTest(governed_module_case=label):
                rep = _make_valid_target_env_report(obs_digest)
                mutator(rep)
                with self.assertRaisesRegex(ValueError, 'handoff-target-env-report-governed-module-invalid'):
                    build_handoff_packet(REPO_ROOT, target_env_report=_resign_te(rep))

        # Tampered target_env report fails closed
        te_tampered = json.loads(json.dumps(te_report))
        te_tampered['multiprocess_topology']['total_sqlite_stores'] = 99
        with self.assertRaisesRegex(ValueError, 'handoff-target-env-report-deterministic-digest-tampered'):
            build_handoff_packet(REPO_ROOT, target_env_report=te_tampered)

        # Missing or invalid multitenant_isolation layer in target_env report fails closed (CT634 / CT635 P3-1, P3-2)
        def _resign_te(rep: dict) -> dict:
            det = {
                k: v for k, v in rep.items()
                if k not in ('host_environment', 'deterministic_evidence_digest', 'target_evidence_bundle_digest')
            }
            rep['deterministic_evidence_digest'] = _canonical_digest(det)
            full = {k: v for k, v in rep.items() if k != 'target_evidence_bundle_digest'}
            rep['target_evidence_bundle_digest'] = _canonical_digest(full)
            return rep

        te_no_mt = _make_valid_target_env_report(obs_digest)
        te_no_mt.pop('multitenant_isolation')
        with self.assertRaisesRegex(ValueError, 'handoff-target-env-report-multitenant-invalid'):
            build_handoff_packet(REPO_ROOT, target_env_report=_resign_te(te_no_mt))

        mt_bad_cases = (
            ('verified', False),
            ('total_sqlite_stores', 68.0),
            ('total_sqlite_stores', 67),
            ('total_sqlite_stores', True),
            ('cold_restart_recovery_verified', False),
            ('work_orders_verified', 0),
            ('work_orders_verified', None),
            ('work_orders_verified', True),
            ('work_orders_verified', 4.0),
        )
        for field, bad_val in mt_bad_cases:
            with self.subTest(mt_field=field, bad_val=bad_val):
                te_bad_mt = _make_valid_target_env_report(obs_digest)
                te_bad_mt['multitenant_isolation'][field] = bad_val
                with self.assertRaisesRegex(ValueError, 'handoff-target-env-report-multitenant-invalid'):
                    build_handoff_packet(REPO_ROOT, target_env_report=_resign_te(te_bad_mt))

        # Non-64-hex or trailing-newline observation_digest rejected even with recomputed digests (CT624 P3-2 / CT625 P3-2)
        cs_bad_obs = _make_valid_container_stack_report('sha256:not-64-hex', contracts['contract_digests'])
        with self.assertRaisesRegex(ValueError, 'handoff-container-report-observation-digest-invalid'):
            build_handoff_packet(REPO_ROOT, container_stack_report=cs_bad_obs)

        cs_nl_obs = _make_valid_container_stack_report('sha256:' + 'a' * 64 + '\n', contracts['contract_digests'])
        with self.assertRaisesRegex(ValueError, 'handoff-container-report-observation-digest-invalid'):
            build_handoff_packet(REPO_ROOT, container_stack_report=cs_nl_obs)

        # Forged original_parents_open in attached report rejected (CT624 P3-2)
        cs_forged_open = _make_valid_container_stack_report(obs_digest, contracts['contract_digests'])
        cs_forged_open['maturity']['original_parents_open'] = 0
        cs_forged_body = {k: v for k, v in cs_forged_open.items() if k != 'container_stack_digest'}
        cs_forged_open['container_stack_digest'] = _canonical_digest(cs_forged_body)
        with self.assertRaisesRegex(ValueError, 'handoff-container-report-maturity-invalid'):
            build_handoff_packet(REPO_ROOT, container_stack_report=cs_forged_open)

    def test_tamper_drift_and_supply_chain_guards_fail_closed(self) -> None:
        packet = build_handoff_packet(REPO_ROOT)

        # 1. Tampered field rejected
        tampered = json.loads(json.dumps(packet))
        tampered['contract_closure']['package_count'] = 99
        with self.assertRaisesRegex(ValueError, 'handoff-packet-tampered'):
            verify_handoff_packet(tampered)

        # 2. Forged positive maturity flag even with recomputed digest rejected
        forged = json.loads(json.dumps(packet))
        forged['maturity']['production_approved'] = True
        body = {k: v for k, v in forged.items() if k != 'handoff_packet_digest'}
        forged['handoff_packet_digest'] = _canonical_digest(body)
        with self.assertRaisesRegex(ValueError, 'handoff-packet-maturity-flag-invalid:production_approved'):
            verify_handoff_packet(forged)

        # 3. Baseline manifest_digest drift fails closed (CT623 P3-1)
        with mock.patch('veronica.handoff_packet._extract_baseline_manifest_digest', return_value='sha256:' + '00' * 32):
            with self.assertRaisesRegex(ValueError, 'handoff-baseline-manifest-digest-drift'):
                build_handoff_packet(REPO_ROOT)

        # 4. Section-scoped [project] dependencies check blocks spoofing from another TOML section or [[array]] table (CT623 P3-2 / CT624 P3-1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'pyproject.toml').write_text(
                '[tool.fake]\ndependencies = []\n\n[project]\ndependencies = ["requests>=2.0"]\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'handoff-pyproject-unlocked-dependencies'):
                _audit_pyproject_zero_runtime_deps(root)

            (root / 'pyproject.toml').write_text(
                '[project]\nname = "x"\n\n[[tool.items]]\ndependencies = []\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'handoff-pyproject-unlocked-dependencies'):
                _audit_pyproject_zero_runtime_deps(root)

            # Array-of-tables [[project]] must NOT satisfy [project] table check (CT625 P3-1)
            (root / 'pyproject.toml').write_text(
                '[[project]]\ndependencies = []\n',
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'handoff-pyproject-unlocked-dependencies'):
                _audit_pyproject_zero_runtime_deps(root)

        # 5. Empty runtime name or corrupted wheel sha256 in requirements.lock rejected (CT623 P3-2)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lock_dir = root / 'tools' / 'contract'
            lock_dir.mkdir(parents=True)
            (lock_dir / 'requirements.lock').write_text(
                json.dumps({
                    'runtime': {'name': '   ', 'version': '3.13.16', 'sha256': 'a' * 64},
                    'wheels': [{'name': 'foo', 'version': '1.0', 'sha256': 'b' * 64, 'license': 'MIT'}],
                }),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'handoff-lockfile-invalid-runtime-metadata'):
                _audit_toolchain_lockfile(root)

            (lock_dir / 'requirements.lock').write_text(
                json.dumps({
                    'runtime': {'name': 'CPython', 'version': '3.13.16', 'sha256': 'a' * 64},
                    'wheels': [{'name': 'foo', 'version': '1.0', 'sha256': 'not-hex', 'license': 'MIT'}],
                }),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'handoff-lockfile-invalid-wheel-entry:foo'):
                _audit_toolchain_lockfile(root)

    def test_run_full_handoff_cli_skip_docker_and_work_dir_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct646-rfh-') as tmp:
            work_dir = Path(tmp) / 'handoff_work'
            summary_out = Path(tmp) / 'summary.json'

            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'run-full-handoff',
                    '--repo-root', str(REPO_ROOT),
                    '--work-dir', str(work_dir),
                    '--python', sys.executable,
                    '--skip-docker',
                    '--output', str(summary_out),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=180,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            summary = json.loads(summary_out.read_text(encoding='utf-8'))
            self.assertEqual(summary['format'], FULL_HANDOFF_RUN_FORMAT)
            self.assertIs(summary['verified'], True)
            self.assertEqual(summary['mode'], 'host_only')
            self.assertTrue(summary['handoff_packet_digest'].startswith('sha256:'))
            self.assertIsNone(summary['artifacts']['container_stack_report'])
            self.assertIsNone(summary['artifacts']['multitenant_container_report'])

            packet_path = Path(summary['artifacts']['handoff_packet'])
            self.assertTrue(packet_path.is_file())
            self.assertTrue(Path(summary['artifacts']['target_env_report']).is_file())
            self.assertTrue(verify_handoff_packet(json.loads(packet_path.read_text(encoding='utf-8')))['verified'])
            self.assertIs(summary['maturity']['formal_contract_gate_passed'], False)
            self.assertIs(summary['maturity']['production_approved'], False)

            # Non-empty work_dir fails closed
            with self.assertRaisesRegex(ValueError, 'full-handoff-work-dir-not-empty'):
                run_full_handoff_pipeline(REPO_ROOT, work_dir, skip_docker=True)

            # Work dir inside repo root fails closed
            with self.assertRaisesRegex(ValueError, 'full-handoff-work-dir-inside-repo'):
                run_full_handoff_pipeline(REPO_ROOT, REPO_ROOT / 'plans', skip_docker=True)

            # Broken symlink & existing non-directory work_dir fail closed (CT646 P3-2)
            broken_link = Path(tmp) / 'broken_handoff_link'
            broken_link.symlink_to(Path(tmp) / 'does_not_exist_target')
            with self.assertRaisesRegex(ValueError, 'full-handoff-work-dir-broken-symlink'):
                run_full_handoff_pipeline(REPO_ROOT, broken_link, skip_docker=True)

            regular_file = Path(tmp) / 'not_a_dir.txt'
            regular_file.write_text('x', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'full-handoff-work-dir-not-directory'):
                run_full_handoff_pipeline(REPO_ROOT, regular_file, skip_docker=True)


if __name__ == '__main__':
    unittest.main()
