"""Integration tests for CT620 5-service read-only container stack verifier."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from veronica.container_verifier import (
    A3_CONTAINER_STACK_FORMAT,
    BLUEPRINT_REVISION,
    CONTAINER_STACK_FORMAT,
    MULTITENANT_CONTAINER_FORMAT,
    validate_a3_container_contracts,
    validate_container_packaging_contracts,
    validate_multitenant_container_contracts,
    verify_a3_container_stack,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestContainerVerifier(unittest.TestCase):
    def test_cli_contracts_only_is_deterministic_and_honest(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct620-cli-') as tmp:
            out_path = Path(tmp) / 'container_contracts.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-container-stack',
                    '--repo-root', str(REPO_ROOT),
                    '--contracts-only',
                    '--output', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            report = json.loads(out_path.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], CONTAINER_STACK_FORMAT)
            self.assertEqual(report['blueprint_revision'], BLUEPRINT_REVISION)
            self.assertEqual(report['mode'], 'contracts_only')
            self.assertTrue(report['contracts_verified'])
            self.assertTrue(report['container_stack_digest'].startswith('sha256:'))

            # Deterministic across repeated calls
            report2 = validate_container_packaging_contracts(REPO_ROOT)
            self.assertEqual(report['container_stack_digest'], report2['container_stack_digest'])

            # All 5 honest negative maturity flags
            maturity = report['maturity']
            for key in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertIs(maturity[key], False)
            self.assertEqual(maturity['original_parents_open'], 8600)
            self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')

    def test_static_contract_tamper_guards_fail_closed(self) -> None:
        def _stage_copy(tmp_dir: Path) -> Path:
            (tmp_dir / 'deploy' / 'compose').mkdir(parents=True, exist_ok=True)
            for name in ('Dockerfile', 'deploy/compose/five-process.yaml', '.dockerignore'):
                shutil.copy2(REPO_ROOT / name, tmp_dir / name)
            return tmp_dir

        # 1. Forbidden pip install in Dockerfile
        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_copy(Path(tmp))
            df = (root / 'Dockerfile').read_text(encoding='utf-8') + '\nRUN pip install requests\n'
            (root / 'Dockerfile').write_text(df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-forbidden-pip-install'):
                validate_container_packaging_contracts(root)

        # 1b. Missing COPY modules /app/modules in Dockerfile (CT653)
        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_copy(Path(tmp))
            df = (root / 'Dockerfile').read_text(encoding='utf-8').replace('COPY modules /app/modules\n', '')
            (root / 'Dockerfile').write_text(df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-missing:COPY modules /app/modules'):
                validate_container_packaging_contracts(root)

        # 2. Writable /app in Dockerfile
        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_copy(Path(tmp))
            df = (root / 'Dockerfile').read_text(encoding='utf-8') + '\nRUN chown -R veronica:veronica /app\n'
            (root / 'Dockerfile').write_text(df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-app-must-be-readonly'):
                validate_container_packaging_contracts(root)

        # 3. Missing read_only: true on one service
        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_copy(Path(tmp))
            comp_p = root / 'deploy' / 'compose' / 'five-process.yaml'
            comp = comp_p.read_text(encoding='utf-8').replace('read_only: true', 'read_only: false', 1)
            comp_p.write_text(comp, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-read-only'):
                validate_container_packaging_contracts(root)

        # 4. Missing .dockerignore
        with tempfile.TemporaryDirectory() as tmp:
            root = _stage_copy(Path(tmp))
            (root / '.dockerignore').unlink()
            with self.assertRaisesRegex(ValueError, 'container-contract-missing-dockerignore'):
                validate_container_packaging_contracts(root)

    def test_multitenant_container_contracts_cli_and_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory(prefix='veronica-ct638-mt-cli-') as tmp:
            out_path = Path(tmp) / 'mt_container_contracts.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-multitenant-container',
                    '--repo-root', str(REPO_ROOT),
                    '--contracts-only',
                    '--output', str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            report = json.loads(out_path.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], MULTITENANT_CONTAINER_FORMAT)
            self.assertEqual(report['blueprint_revision'], BLUEPRINT_REVISION)
            self.assertEqual(report['mode'], 'contracts_only')
            self.assertTrue(report['contracts_verified'])
            self.assertTrue(report['multitenant_container_digest'].startswith('sha256:'))
            self.assertEqual(
                report['multitenant_container_digest'],
                validate_multitenant_container_contracts(REPO_ROOT)['multitenant_container_digest'],
            )
            maturity = report['maturity']
            for key in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertIs(maturity[key], False)
            self.assertEqual(maturity['original_parents_open'], 8600)
            self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')

        # Missing --require-hmac in deploy/compose/multitenant.yaml fails closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'deploy' / 'compose').mkdir(parents=True, exist_ok=True)
            for name in ('Dockerfile', 'deploy/compose/five-process.yaml', 'deploy/compose/multitenant.yaml', '.dockerignore'):
                shutil.copy2(REPO_ROOT / name, root / name)
            mt_p = root / 'deploy' / 'compose' / 'multitenant.yaml'
            mt_comp = mt_p.read_text(encoding='utf-8').replace('--require-hmac', '')
            mt_p.write_text(mt_comp, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-missing:--require-hmac'):
                validate_multitenant_container_contracts(root)

        # Missing deploy/compose/multitenant.yaml fails closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'deploy' / 'compose').mkdir(parents=True, exist_ok=True)
            for name in ('Dockerfile', 'deploy/compose/five-process.yaml', '.dockerignore'):
                shutil.copy2(REPO_ROOT / name, root / name)
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-missing-compose'):
                validate_multitenant_container_contracts(root)

    def test_a3_container_contracts_and_cli_contracts_only(self) -> None:
        report = validate_a3_container_contracts(REPO_ROOT)
        self.assertEqual(report['format'], A3_CONTAINER_STACK_FORMAT)
        self.assertEqual(report['mode'], 'contracts_only')
        self.assertTrue(report['verified'])
        self.assertTrue(report['contracts_verified'])
        self.assertEqual(report['lock_package_count'], 14)
        self.assertTrue(report['a3_container_stack_digest'].startswith('sha256:'))
        for key in (
            'formal_contract_gate_passed',
            'application_dependency_lock_passed',
            'platform_integration_gate_passed',
            'deployment_qualified',
            'production_approved',
        ):
            self.assertIs(report['maturity'][key], False)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / 'a3_contracts.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-a3-container-stack',
                    '--repo-root', str(REPO_ROOT),
                    '--contracts-only',
                    '--output', str(out_path),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            cli_report = json.loads(out_path.read_text(encoding='utf-8'))
            self.assertEqual(cli_report['a3_container_stack_digest'], report['a3_container_stack_digest'])

        # Missing read_only in compose.yaml (Option A3) fails closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'tools' / 'runtime').mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / 'Dockerfile', root / 'Dockerfile')
            shutil.copy2(REPO_ROOT / '.dockerignore', root / '.dockerignore')
            shutil.copy2(REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json', root / 'tools' / 'runtime' / 'requirements.a3.lock.json')
            bad_compose = (REPO_ROOT / 'compose.yaml').read_text(encoding='utf-8').replace('read_only: true', '')
            (root / 'compose.yaml').write_text(bad_compose, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:read_only: true'):
                validate_a3_container_contracts(root)

        # --no-build without --image-tag fails fast before touching Docker
        with self.assertRaisesRegex(ValueError, 'a3-container-no-build-requires-image-tag'):
            verify_a3_container_stack(REPO_ROOT, build=False, image_tag=None)

        # CI workflow includes job-scoped static K8s/multi-replica checks and live A3 + 2-replica + Go Witness checks
        ci_text = (REPO_ROOT / '.github' / 'workflows' / 'veronica-ci.yml').read_text(encoding='utf-8')
        verify_job_section = ci_text.split('  container-stack:', 1)[0]
        a3_job_section = ci_text.split('  a3-container-stack:', 1)[1]
        for token in (
            'tests.integration.test_kernel_freeze_chain',
            'verify-k8s-contracts',
            'verify-a3-multi-replica --contracts-only',
            'verify-kernel-freeze-chain',
        ):
            self.assertIn(token, verify_job_section)
        for token in (
            'verify-a3-container-stack',
            'go run . verify-a3-container-stack',
            'verify-a3-multi-replica',
            'veronica-a3-multi-replica-report.json',
        ):
            self.assertIn(token, a3_job_section)
        self.assertNotIn('--contracts-only', a3_job_section)

    def test_k8s_a3_deployment_contracts_positive_and_negative(self) -> None:
        from veronica.container_verifier import (
            K8S_A3_CONTRACTS_FORMAT,
            validate_k8s_a3_deployment_contracts,
        )

        report = validate_k8s_a3_deployment_contracts(REPO_ROOT)
        self.assertEqual(report['format'], K8S_A3_CONTRACTS_FORMAT)
        self.assertTrue(report['verified'])
        self.assertEqual(report['file_count'], 6)
        self.assertEqual(report['replicas_configured'], 2)
        self.assertEqual(report['readiness_probe_path'], '/ready')
        self.assertEqual(report['liveness_probe_path'], '/health')
        self.assertTrue(report['zero_inline_secrets_verified'])
        self.assertTrue(report['hardened_security_context_verified'])
        self.assertTrue(report['pdb_and_networkpolicy_verified'])
        self.assertEqual(report['maturity']['formal_contract_gate_passed'], False)
        self.assertEqual(report['maturity']['original_parents_open'], 8600)
        self.assertTrue(report['k8s_a3_contracts_digest'].startswith('sha256:'))

        # CLI verify-k8s-contracts with --output matches library digest
        with tempfile.TemporaryDirectory() as td_out:
            out_file = Path(td_out) / 'k8s_contracts_report.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-k8s-contracts',
                    '--repo-root', str(REPO_ROOT),
                    '--output', str(out_file),
                ],
                capture_output=True,
                text=True,
                check=False,
                env={**os.environ, 'PYTHONPATH': f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"},
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            cli_report = json.loads(proc.stdout)
            file_report = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(cli_report['k8s_a3_contracts_digest'], report['k8s_a3_contracts_digest'])
            self.assertEqual(file_report, cli_report)

        # Negative guards: unlisted files, quoted Secret, PEM private key, inline DSN value, single readOnly mount, invalid JSON, symlink
        with tempfile.TemporaryDirectory() as td:
            fake_root = Path(td)
            fake_k8s = fake_root / 'deploy' / 'k8s'
            shutil.copytree(REPO_ROOT / 'deploy' / 'k8s', fake_k8s)
            self.assertEqual(
                validate_k8s_a3_deployment_contracts(fake_root)['k8s_a3_contracts_digest'],
                report['k8s_a3_contracts_digest'],
            )

            # 1. Unlisted secret.yaml under deploy/k8s/ rejected (closed manifest set)
            extra_secret = fake_k8s / 'secret.yaml'
            extra_secret.write_text('apiVersion: v1\nkind: Secret\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-contracts-unexpected-entry:secret.yaml'):
                validate_k8s_a3_deployment_contracts(fake_root)
            extra_secret.unlink()

            # 2. Inline postgres credentials rejected
            dep_path = fake_k8s / 'deployment.yaml'
            orig_dep = dep_path.read_text(encoding='utf-8')
            dep_path.write_text(orig_dep + '\n# postgresql://user:pass@pg:5432/db\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-contracts-inline-postgres-creds-forbidden'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 3. Committed kind: "Secret" # comment rejected
            dep_path.write_text(orig_dep + '\n---\nkind: "Secret" # committed secret\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-contracts-committed-secret-forbidden'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 4. Embedded PEM private key rejected
            dep_path.write_text(orig_dep + '\n# -----BEGIN PRIVATE KEY-----\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-contracts-private-key-forbidden'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 5. Inline value: on VERONICA_AGENT_POSTGRES_DSN rejected
            dep_path.write_text(
                orig_dep.replace(
                    '- name: VERONICA_AGENT_POSTGRES_DSN\n              valueFrom:',
                    '- name: VERONICA_AGENT_POSTGRES_DSN\n              value: "host=pg password=secret"\n              # valueFrom:',
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'k8s-a3-deployment-inline-dsn-value-forbidden'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 6. Missing readOnly: true on one of the two config mounts rejected
            dep_path.write_text(orig_dep.replace('readOnly: true', 'readOnly: false', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-deployment-config-mounts-must-be-readonly'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 7. Missing readOnlyRootFilesystem rejected
            dep_path.write_text(orig_dep.replace('readOnlyRootFilesystem: true', 'readOnlyRootFilesystem: false'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-deployment-missing:readOnlyRootFilesystem: true'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 8. Missing /ready probe rejected
            dep_path.write_text(orig_dep.replace('path: /ready', 'path: /health'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-deployment-missing:path: /ready'):
                validate_k8s_a3_deployment_contracts(fake_root)

            # 9. Malformed embedded JSON in configmap.example.yaml rejected
            dep_path.write_text(orig_dep, encoding='utf-8')
            cm_path = fake_k8s / 'configmap.example.yaml'
            orig_cm = cm_path.read_text(encoding='utf-8')
            cm_path.write_text(orig_cm.replace('"keys": {', '"keys": { BROKEN'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-a3-configmap-invalid-json'):
                validate_k8s_a3_deployment_contracts(fake_root)
            cm_path.write_text(orig_cm, encoding='utf-8')

            # 10. Symlinked manifest rejected
            target_copy = fake_root / 'real_dep.yaml'
            target_copy.write_text(orig_dep, encoding='utf-8')
            dep_path.unlink()
            dep_path.symlink_to(target_copy)
            with self.assertRaisesRegex(ValueError, 'k8s-a3-contracts-symlink-rejected:deployment.yaml'):
                validate_k8s_a3_deployment_contracts(fake_root)

    def test_a3_multi_replica_contracts_only_cli_and_no_build_guard(self) -> None:
        from veronica.container_verifier import (
            A3_MULTI_REPLICA_FORMAT,
            verify_a3_multi_replica_stack,
        )

        report = verify_a3_multi_replica_stack(REPO_ROOT, contracts_only=True)
        self.assertEqual(report['format'], A3_MULTI_REPLICA_FORMAT)
        self.assertEqual(report['mode'], 'contracts_only')
        self.assertTrue(report['verified'])
        self.assertTrue(report['contracts_verified'])
        self.assertEqual(report['replicas_configured'], 2)
        self.assertNotIn('replicas_verified', report)
        self.assertTrue(report['a3_container_contracts_digest'].startswith('sha256:'))
        self.assertTrue(report['k8s_a3_contracts_digest'].startswith('sha256:'))
        self.assertTrue(report['a3_multi_replica_digest'].startswith('sha256:'))
        self.assertEqual(report['maturity']['formal_contract_gate_passed'], False)
        self.assertEqual(report['maturity']['original_parents_open'], 8600)

        with self.assertRaisesRegex(ValueError, 'a3-multi-replica-no-build-requires-image-tag'):
            verify_a3_multi_replica_stack(REPO_ROOT, contracts_only=False, build=False, image_tag=None)

        with tempfile.TemporaryDirectory() as td_out:
            out_file = Path(td_out) / 'mr_contracts.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-a3-multi-replica',
                    '--repo-root', str(REPO_ROOT),
                    '--contracts-only',
                    '--output', str(out_file),
                ],
                capture_output=True,
                text=True,
                check=False,
                env={**os.environ, 'PYTHONPATH': f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"},
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            cli_report = json.loads(proc.stdout)
            file_report = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(cli_report['a3_multi_replica_digest'], report['a3_multi_replica_digest'])
            self.assertEqual(file_report, cli_report)

    def test_cleanup_container_bind_dirs_skips_empty_and_clears_populated(self) -> None:
        from veronica.container_verifier import _cleanup_container_bind_dirs

        calls = []

        def fake_run_docker(args, *, timeout=0.0):
            calls.append((list(args), timeout))
            return subprocess.CompletedProcess(['docker', *args], 0, '', '')

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            empty_dir = root / 'empty'
            empty_dir.mkdir()
            missing_dir = root / 'missing'
            populated_dir = root / 'populated'
            (populated_dir / 'tenants' / 't1').mkdir(parents=True)
            (populated_dir / 'tenants' / 't1' / 'ptr.json').write_text('{}', encoding='utf-8')

            _cleanup_container_bind_dirs(fake_run_docker, 'veronica-a3:test', (empty_dir, missing_dir))
            self.assertEqual(calls, [])

            _cleanup_container_bind_dirs(fake_run_docker, 'veronica-a3:test', (empty_dir, populated_dir, missing_dir))
            self.assertEqual(len(calls), 1)
            args, timeout = calls[0]
            self.assertEqual(timeout, 30.0)
            self.assertIn('--cap-drop=ALL', args)
            self.assertIn('--security-opt=no-new-privileges', args)
            self.assertIn(f'{populated_dir}:/tmp/veronica_cleanup_0', args)
            self.assertNotIn(str(empty_dir), ' '.join(args))
            self.assertEqual(args[-1], '/tmp/veronica_cleanup_0')

            # Non-zero docker exit fails closed with container-cleanup-failed
            def failing_run_docker(args, *, timeout=0.0):
                return subprocess.CompletedProcess(['docker', *args], 1, '', 'rm error')

            with self.assertRaisesRegex(RuntimeError, 'container-cleanup-failed:1:rm error'):
                _cleanup_container_bind_dirs(failing_run_docker, 'veronica-a3:test', (populated_dir,))

            # Symlinked mount root is rejected before invoking docker
            sym_root = root / 'sym_root'
            sym_root.symlink_to(populated_dir)
            calls.clear()
            with self.assertRaisesRegex(ValueError, 'container-cleanup-symlink-root-forbidden'):
                _cleanup_container_bind_dirs(fake_run_docker, 'veronica-a3:test', (sym_root,))
            self.assertEqual(calls, [])

    def test_stage_aware_dockerfile_and_per_service_compose_negative_guards(self) -> None:
        def _stage_a3_copy(tmp_dir: Path) -> Path:
            (tmp_dir / 'tools' / 'runtime').mkdir(parents=True, exist_ok=True)
            for name in ('Dockerfile', '.dockerignore', 'compose.yaml', 'tools/runtime/requirements.a3.lock.json'):
                shutil.copy2(REPO_ROOT / name, tmp_dir / name)
            return tmp_dir

        for copy in ('', 'COPY extensions /app/extensions', 'COPY extensions/skills /app/modules'):
            with tempfile.TemporaryDirectory() as td:
                root = _stage_a3_copy(Path(td))
                df = root / 'Dockerfile'
                df.write_text(df.read_text().replace('COPY extensions/skills /app/extensions/skills', copy))
                with self.assertRaisesRegex(ValueError, 'unexpected-copy'):
                    validate_a3_container_contracts(root)

        # 1. Appending USER root to stage a3 must fail even though earlier stages set USER veronica
        with tempfile.TemporaryDirectory() as td:
            root = _stage_a3_copy(Path(td))
            df = (root / 'Dockerfile').read_text(encoding='utf-8') + '\nUSER root\n'
            (root / 'Dockerfile').write_text(df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-required:root'):
                validate_a3_container_contracts(root)

        # 2. Removing a3 stage HEALTHCHECK must fail even though core and a2 define HEALTHCHECK
        with tempfile.TemporaryDirectory() as td:
            root = _stage_a3_copy(Path(td))
            df_text = (root / 'Dockerfile').read_text(encoding='utf-8')
            head, a3_tail = df_text.split('FROM app-base AS a3', 1)
            a3_lines = [line for line in a3_tail.splitlines() if not line.startswith('HEALTHCHECK') and not line.strip().startswith('CMD ["/opt/veronica-a3-venv')]
            (root / 'Dockerfile').write_text(head + 'FROM app-base AS a3' + '\n'.join(a3_lines) + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:HEALTHCHECK'):
                validate_a3_container_contracts(root)

        # 3. Changing one service in five-process.yaml from target: core to target: a2 must fail
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'deploy' / 'compose').mkdir(parents=True, exist_ok=True)
            for name in ('Dockerfile', '.dockerignore', 'deploy/compose/five-process.yaml'):
                shutil.copy2(REPO_ROOT / name, root / name)
            comp_p = root / 'deploy' / 'compose' / 'five-process.yaml'
            comp_p.write_text(comp_p.read_text(encoding='utf-8').replace('target: core', 'target: a2', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-target-core'):
                validate_container_packaging_contracts(root)

        # 4. Lowercase `from core as final` appended to Dockerfile must fail default-target check
        with tempfile.TemporaryDirectory() as td:
            root = _stage_a3_copy(Path(td))
            df = (root / 'Dockerfile').read_text(encoding='utf-8') + '\nfrom core as final\n'
            (root / 'Dockerfile').write_text(df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-default-target-must-be-a3'):
                validate_a3_container_contracts(root)

        # 5. Comment-spoofed Compose target / cap_drop / security_opt must fail closed
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'deploy' / 'compose').mkdir(parents=True, exist_ok=True)
            for name in ('Dockerfile', '.dockerignore', 'deploy/compose/five-process.yaml'):
                shutil.copy2(REPO_ROOT / name, root / name)
            comp_p = root / 'deploy' / 'compose' / 'five-process.yaml'
            spoofed = comp_p.read_text(encoding='utf-8').replace('target: core', 'target: a2 # target: core', 1)
            comp_p.write_text(spoofed, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-target-core'):
                validate_container_packaging_contracts(root)

            spoofed2 = (REPO_ROOT / 'deploy' / 'compose' / 'five-process.yaml').read_text(encoding='utf-8').replace(
                '    cap_drop:\n      - ALL',
                '    # cap_drop:\n    #   - ALL',
                1,
            )
            comp_p.write_text(spoofed2, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-cap-drop:bp03'):
                validate_container_packaging_contracts(root)

        # 6. Nested build.args.target spoofing must fail across five-process, multitenant, and A3;
        #    valid zero-extra-indent YAML lists (`cap_drop:\n    - ALL`) must be accepted.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'deploy' / 'compose').mkdir(parents=True, exist_ok=True)
            (root / 'tools' / 'runtime').mkdir(parents=True, exist_ok=True)
            for name in (
                'Dockerfile',
                '.dockerignore',
                'compose.yaml',
                'deploy/compose/five-process.yaml',
                'deploy/compose/multitenant.yaml',
                'tools/runtime/requirements.a3.lock.json',
            ):
                shutil.copy2(REPO_ROOT / name, root / name)

            # Valid zero-extra-indent sequence under mapping keys passes cleanly
            fp_p = root / 'deploy' / 'compose' / 'five-process.yaml'
            orig_fp = fp_p.read_text(encoding='utf-8')
            fp_zero_indent = orig_fp.replace('    cap_drop:\n      - ALL', '    cap_drop:\n    - ALL')
            fp_p.write_text(fp_zero_indent, encoding='utf-8')
            validate_container_packaging_contracts(root)

            # Nested build.args.target spoofing rejected for five-process
            fp_p.write_text(orig_fp.replace('target: core', 'target: a2\n      args:\n        target: core', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-target-core'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')

            # Nested build.args.target spoofing rejected for multitenant
            mt_p = root / 'deploy' / 'compose' / 'multitenant.yaml'
            orig_mt = mt_p.read_text(encoding='utf-8')
            mt_p.write_text(orig_mt.replace('target: core', 'target: a2\n      args:\n        target: core', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-missing:target: core'):
                validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt, encoding='utf-8')

            # Nested build.args.target spoofing rejected for A3 compose.yaml
            a3_p = root / 'compose.yaml'
            orig_a3 = a3_p.read_text(encoding='utf-8')
            a3_p.write_text(orig_a3.replace('target: a3', 'target: a2\n      args:\n        target: a3', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:target: a3'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            # Quoted YAML mapping keys (`"FOO": bar`, `"BAR" : baz`) in environment accepted cleanly,
            # while direct dockerfile spoofing via `build.args.dockerfile` and Unicode `\u00a0` tricks fail closed.
            fp_p.write_text(
                orig_fp.replace(
                    'VERONICA_INTERSERVICE_PREVIOUS_SECRET: ${VERONICA_INTERSERVICE_PREVIOUS_SECRET:-}',
                    'VERONICA_INTERSERVICE_PREVIOUS_SECRET: ${VERONICA_INTERSERVICE_PREVIOUS_SECRET:-}\n      "FOO": bar\n      "BAR" : baz',
                    1,
                ),
                encoding='utf-8',
            )
            validate_container_packaging_contracts(root)

            fp_p.write_text(orig_fp.replace('- ALL', '- ALL\u00a0', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-cap-drop:bp03'):
                validate_container_packaging_contracts(root)

            fp_p.write_text(
                orig_fp.replace('dockerfile: Dockerfile', 'dockerfile: Otherfile\n      args:\n        dockerfile: Dockerfile', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-dockerfile:bp03'):
                validate_container_packaging_contracts(root)

            fp_p.write_text(orig_fp.replace('target: core', 'target: core\u00a0#x', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-target-core'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')

            mt_p.write_text(
                orig_mt.replace('dockerfile: Dockerfile', 'dockerfile: Otherfile\n      args:\n        dockerfile: Dockerfile', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-missing:dockerfile: Dockerfile'):
                validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt, encoding='utf-8')

            # F3: Quoted trailing ASCII whitespace in list items and space before `=` in env list fail closed
            fp_p.write_text(orig_fp.replace('- ALL', '- "ALL "', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-cap-drop:bp03'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(
                orig_fp.replace('security_opt:\n      - no-new-privileges:true', 'security_opt:\n      - "no-new-privileges:true "', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-nnp:bp03'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(
                orig_fp.replace(
                    '    environment:\n      VERONICA_INTERSERVICE_SECRET: ${VERONICA_INTERSERVICE_SECRET:?set VERONICA_INTERSERVICE_SECRET (>=16 chars)}\n      VERONICA_INTERSERVICE_PREVIOUS_SECRET: ${VERONICA_INTERSERVICE_PREVIOUS_SECRET:-}',
                    '    environment:\n      - VERONICA_INTERSERVICE_SECRET =value',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-secret-env'):
                validate_container_packaging_contracts(root)

            # F5: Comment mentioning gateway_data does not cause false rejection
            fp_p.write_text(orig_fp + '\n# gateway_data is forbidden\n', encoding='utf-8')
            validate_container_packaging_contracts(root)

            # F4: Escaped $${VERONICA_ED25519_PUBKEYS_FILE:?...} and nested fallback ${ALT:-...} fail closed
            a3_p.write_text(
                orig_a3.replace('${VERONICA_ED25519_PUBKEYS_FILE:', './$${VERONICA_ED25519_PUBKEYS_FILE:', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:VERONICA_ED25519_PUBKEYS_FILE:\\?'):
                validate_a3_container_contracts(root)

            a3_p.write_text(
                orig_a3.replace(
                    '${VERONICA_POSTGRES_PASSWORD:?set VERONICA_POSTGRES_PASSWORD}',
                    '${ALT:-${VERONICA_POSTGRES_PASSWORD:?set VERONICA_POSTGRES_PASSWORD}}',
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:VERONICA_POSTGRES_PASSWORD:\\?'):
                validate_a3_container_contracts(root)

            # F5 N2/N3: Flow-list volumes on gateway (`["./gateway_data:/state"]`, `["bp01_data:/state"]`)
            # and YAML double-quoted escapes (`"gateway\x5fdata"`) fail closed.
            for inline_vols in ('    volumes: ["./gateway_data:/state"]\n', '    volumes: ["bp01_data:/state"]\n'):
                fp_p.write_text(
                    orig_fp.replace('    depends_on:\n', inline_vols + '    depends_on:\n', 1),
                    encoding='utf-8',
                )
                with self.assertRaisesRegex(ValueError, 'container-contract-compose-gateway-must-be-stateless'):
                    validate_container_packaging_contracts(root)

            fp_p.write_text(orig_fp + '  "gateway\\x5fdata":\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'compose-yaml-double-quoted-escape-unsupported'):
                validate_container_packaging_contracts(root)

            # N1-R1, N2-R1/R2, N3-R1, N4: DSN query-param injection, YAML merge keys,
            # invalid flow syntax (`["a" "b"]`, `[a: b]`, `- [a,,b]`, `- {type: ...}`),
            # `!!str` tagged escape keys fail closed, while valid `labels: ['test=it''s']` passes.
            fp_p.write_text(orig_fp.replace('    read_only: true\n', '    labels: [\'test=it\'\'s\']\n    read_only: true\n', 1), encoding='utf-8')
            validate_container_packaging_contracts(root)

            for bad_flow in (
                '    labels: ["a" "b"]\n',
                '    labels: [a: b]\n',
                '    environment:\n      - [a,,b]\n',
                '    volumes:\n      - {type: volume, source: "bp01\\x5fdata", target: /state}\n',
                '    <<:\n      volumes: ["bp01_data:/state"]\n',
                '    !!str "vol\\x75mes": ["bp01_data:/state"]\n',
            ):
                fp_p.write_text(orig_fp.replace('    depends_on:\n', bad_flow + '    depends_on:\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'compose-yaml-'):
                    validate_container_packaging_contracts(root)

            a3_p.write_text(
                orig_a3.replace('${VERONICA_POSTGRES_DB:-veronica}', '${VERONICA_POSTGRES_DB:-veronica?host=other&password=fixed}'),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:VERONICA_POSTGRES_PASSWORD:\\?'):
                validate_a3_container_contracts(root)

            # F1-F4 regressions: long-form mapping entry `- target: 8080` fails closed cleanly,
            # unconsumed trailing YAML tokens raise `compose-yaml-unparsed-trailing-token`, `[a[b]` flow tokens,
            # `extends`/`volumes_from` on gateway, and duplicate mapping keys all fail closed.
            from veronica.container_verifier import _parse_compose_doc

            long_ports_plus_evil = (
                orig_fp.replace(
                    '    ports:\n      - "127.0.0.1:${VERONICA_GATEWAY_PORT:-8080}:8080"\n',
                    '    ports:\n      - target: 8080\n        published: "8080"\n        host_ip: 127.0.0.1\n    !!str "vol\\x75mes": [bp01_data:/state]\n',
                    1,
                )
            )
            fp_p.write_text(long_ports_plus_evil, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'compose-yaml-unsupported-mapping-or-colon:target: 8080'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'compose-yaml-unparsed-trailing-token'):
                _parse_compose_doc('services:\n  veronica-a3:\n    read_only: true\n      trailing_orphan: 1\n')

            fp_p.write_text(orig_fp.replace('    read_only: true\n', '    labels: [a[b]\n    read_only: true\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'compose-yaml-unsupported-flow'):
                validate_container_packaging_contracts(root)

            for indirect_gw in ('    extends:\n      service: bp01\n', '    volumes_from: [bp01]\n'):
                fp_p.write_text(orig_fp.replace('    depends_on:\n', indirect_gw + '    depends_on:\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'container-contract-compose-gateway-must-be-stateless'):
                    validate_container_packaging_contracts(root)

            fp_p.write_text(orig_fp.replace('    read_only: true\n', '    read_only: true\n    read_only: false\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'compose-yaml-duplicate-key:read_only'):
                validate_container_packaging_contracts(root)

            # R1, R2, and least-privilege defense-in-depth regressions
            for bad_scalar in (
                '    x-test:\n      - labels: [a[b]\n',
                '    x-test:\n      - item: {build: a, build: b}\n',
                '    labels: [@bad]\n',
                '    labels: [%bad]\n',
                '    labels: [- bad]\n',
                '    labels: bad: value\n',
            ):
                fp_p.write_text(orig_fp.replace('    read_only: true\n', bad_scalar + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'compose-yaml-'):
                    validate_container_packaging_contracts(root)

            for priv_cfg, err_re in (
                ('    privileged: true\n', 'container-contract-compose-privileged-forbidden:bp03'),
                ('    privileged: True\n', 'container-contract-compose-privileged-forbidden:bp03'),
                ('    privileged: ${REVIEW_FLAG:-true}\n', 'container-contract-compose-privileged-forbidden:bp03'),
                ('    cap_add: [SYS_ADMIN]\n', 'container-contract-compose-cap-add-forbidden:bp03'),
                ('    extends:\n      service: bp02\n', 'container-contract-compose-extends-forbidden:bp03'),
                ('    user: "0"\n', 'container-contract-compose-user-forbidden:bp03'),
            ):
                fp_p.write_text(orig_fp.replace('    read_only: true\n', priv_cfg + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, err_re):
                    validate_container_packaging_contracts(root)
            fp_p.write_text('include:\n  - other.yaml\n' + orig_fp, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-include-forbidden'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp.replace('    read_only: true\n', '    privileged: false\n    read_only: true\n', 1), encoding='utf-8')
            validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')

            for priv_cfg, err_re in (
                ('    privileged: true\n', 'multitenant-container-contract-compose-privileged-forbidden'),
                ('    privileged: True\n', 'multitenant-container-contract-compose-privileged-forbidden'),
                ('    privileged: ${REVIEW_FLAG:-true}\n', 'multitenant-container-contract-compose-privileged-forbidden'),
                ('    cap_add: [SYS_ADMIN]\n', 'multitenant-container-contract-compose-cap-add-forbidden'),
                ('    extends:\n      service: base\n', 'multitenant-container-contract-compose-extends-forbidden'),
                ('    user: root\n', 'multitenant-container-contract-compose-user-forbidden'),
            ):
                mt_p.write_text(orig_mt.replace('    read_only: true\n', priv_cfg + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, err_re):
                    validate_multitenant_container_contracts(root)
            mt_p.write_text('include:\n  - other.yaml\n' + orig_mt, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-include-forbidden'):
                validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt.replace('    read_only: true\n', '    privileged: false\n    read_only: true\n', 1), encoding='utf-8')
            validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt, encoding='utf-8')

            for priv_cfg, err_re in (
                ('    privileged: true\n', 'a3-container-contract-compose-privileged-forbidden'),
                ('    privileged: True\n', 'a3-container-contract-compose-privileged-forbidden'),
                ('    privileged: ${REVIEW_FLAG:-true}\n', 'a3-container-contract-compose-privileged-forbidden'),
                ('    cap_add: [SYS_ADMIN]\n', 'a3-container-contract-compose-cap-add-forbidden'),
                ('    extends:\n      service: veronica-postgres\n', 'a3-container-contract-compose-extends-forbidden'),
                ('    user: "0:0"\n', 'a3-container-contract-compose-user-forbidden'),
            ):
                a3_p.write_text(orig_a3.replace('    read_only: true\n', priv_cfg + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, err_re):
                    validate_a3_container_contracts(root)
            a3_p.write_text('include:\n  - other.yaml\n' + orig_a3, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-include-forbidden'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3.replace('    read_only: true\n', '    privileged: false\n    read_only: true\n', 1), encoding='utf-8')
            validate_a3_container_contracts(root)
            for pg_priv_cfg, err_re in (
                ('    privileged: true\n', 'a3-container-contract-compose-privileged-forbidden:veronica-postgres'),
                ('    cap_add: [SYS_ADMIN]\n', 'a3-container-contract-compose-cap-add-forbidden:veronica-postgres'),
                ('    extends:\n      service: base\n', 'a3-container-contract-compose-extends-forbidden:veronica-postgres'),
                ('    build:\n      context: .\n      privileged: true\n', 'a3-container-contract-compose-postgres-build-forbidden'),
            ):
                a3_p.write_text(orig_a3.replace('    image: postgres:18-alpine\n', '    image: postgres:18-alpine\n' + pg_priv_cfg, 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, err_re):
                    validate_a3_container_contracts(root)
            # PostgreSQL service keeps upstream image identity flexibility (`user` is allowed on veronica-postgres).
            a3_p.write_text(orig_a3.replace('    image: postgres:18-alpine\n', '    image: postgres:18-alpine\n    user: postgres\n', 1), encoding='utf-8')
            validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            for gw_extra in ('    configs: [c1]\n', '    secrets: [s1]\n'):
                fp_p.write_text(orig_fp.replace('    depends_on:\n', gw_extra + '    depends_on:\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'container-contract-compose-gateway-must-be-stateless'):
                    validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp.replace('    depends_on:\n', '    user: "0"\n    depends_on:\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-user-forbidden:gateway'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')

            # Build context binding guards across all 7 application services (`bp03..gateway`, `multitenant`, `veronica-a3`)
            for bad_ctx in ('./other', '/tmp', '${CTX:-../..}', '../', '~/../../..', './../..', ''):
                mutated = orig_fp.replace('      context: ../..\n', f'      context: {bad_ctx}\n') if bad_ctx else orig_fp.replace('      context: ../..\n', '')
                # Replace one occurrence per service in order (`bp03`, `bp02`, `bp01`, `bp04`, `gateway`)
                lines_orig = orig_fp.splitlines(keepends=True)
                ctx_idxs = [i for i, ln in enumerate(lines_orig) if ln == '      context: ../..\n']
                self.assertEqual(len(ctx_idxs), 5)
                for idx_i, svc_name in zip(ctx_idxs, ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')):
                    mod_lines = list(lines_orig)
                    mod_lines[idx_i] = f'      context: {bad_ctx}\n' if bad_ctx else ''
                    fp_p.write_text(''.join(mod_lines), encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, f'container-contract-compose-invalid-build-context:{svc_name}'):
                        validate_container_packaging_contracts(root)
                fp_p.write_text(orig_fp, encoding='utf-8')
                mt_p.write_text(orig_mt.replace('      context: ../..\n', f'      context: {bad_ctx}\n' if bad_ctx else '', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-invalid-build-context'):
                    validate_multitenant_container_contracts(root)
                a3_bad = {'../': '..', '~/../../..': '~/..', './../..': './.'}.get(bad_ctx, bad_ctx)
                a3_p.write_text(orig_a3.replace('      context: .\n', f'      context: {a3_bad}\n' if a3_bad else '', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-invalid-build-context'):
                    validate_a3_container_contracts(root)
            fp_p.write_text(orig_fp.replace('      dockerfile: Dockerfile\n', '      dockerfile: Dockerfile\n      dockerfile_inline: FROM alpine\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-dockerfile:bp03'):
                validate_container_packaging_contracts(root)
            for build_guard_snippet, err_suffix in (
                ('      args:\n        FOO: bar\n', ':args-forbidden'),
                ('      args:\n        - BUILDKIT_SYNTAX=docker/dockerfile:1\n', ':args-forbidden'),
                ('      args:\n        - "${NAME:-BUILDKIT_SYNTAX}=docker/dockerfile:1"\n', ':args-forbidden'),
                ('      args:\n        - FOO\n', ':args-forbidden'),
                ('      privileged: false\n', ':privileged-forbidden'),
                ('      privileged: true\n', ':privileged-forbidden'),
                ('      network: host\n', ':unsupported-build-key:network'),
            ):
                fp_p.write_text(orig_fp.replace('      dockerfile: Dockerfile\n', '      dockerfile: Dockerfile\n' + build_guard_snippet, 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'container-contract-compose-missing-dockerfile:bp03' + err_suffix):
                    validate_container_packaging_contracts(root)
                fp_p.write_text(orig_fp, encoding='utf-8')
                mt_p.write_text(orig_mt.replace('      dockerfile: Dockerfile\n', '      dockerfile: Dockerfile\n' + build_guard_snippet, 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-missing:dockerfile: Dockerfile' + err_suffix):
                    validate_multitenant_container_contracts(root)
                mt_p.write_text(orig_mt, encoding='utf-8')
                a3_p.write_text(orig_a3.replace('      dockerfile: Dockerfile\n', '      dockerfile: Dockerfile\n' + build_guard_snippet, 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:dockerfile: Dockerfile' + err_suffix):
                    validate_a3_container_contracts(root)
                a3_p.write_text(orig_a3, encoding='utf-8')
            fp_p.write_text(orig_fp, encoding='utf-8')
            mt_p.write_text(orig_mt, encoding='utf-8')
            a3_p.write_text(orig_a3, encoding='utf-8')

            # Dockerfile line continuation, BOM, dangling EOF continuation, and unparseable USER fail-closed guards on `core` and `a3`
            df_p = root / 'Dockerfile'
            orig_df = df_p.read_text(encoding='utf-8')
            df_core_prefix, df_core_rest = orig_df.split('FROM app-base AS core\n', 1)
            for evil_user, core_err, a3_err in (
                ('USE\\\nR root\n', 'container-contract-dockerfile-multiline-user-forbidden:', 'container-contract-dockerfile-multiline-user-forbidden:'),
                ('USER vero\\\nnica\n', 'container-contract-dockerfile-multiline-user-forbidden:', 'container-contract-dockerfile-multiline-user-forbidden:'),
                ('USER \\\n# mid-comment\n  root\n', 'container-contract-dockerfile-multiline-user-forbidden:', 'container-contract-dockerfile-multiline-user-forbidden:'),
                ('USER\\\n  0\n', 'container-contract-dockerfile-multiline-user-forbidden:', 'container-contract-dockerfile-multiline-user-forbidden:'),
                ('USER veronica:root\n', 'container-contract-dockerfile-nonroot-required:core:veronica:root', 'a3-container-contract-dockerfile-nonroot-required:veronica:root'),
                ('USER root # inline\n', 'container-contract-dockerfile-invalid-user:', 'container-contract-dockerfile-invalid-user:'),
                ('USER root\nCOPY <<EOF /tmp/data\nUSER veronica\nEOF\n', 'container-contract-dockerfile-unsupported-heredoc:', 'container-contract-dockerfile-unsupported-heredoc:'),
                ('ONBUILD USER root\n', 'container-contract-dockerfile-unsupported-onbuild:', 'container-contract-dockerfile-unsupported-onbuild:'),
                ('RUN true \\\\\\\nUSER root\n', 'container-contract-dockerfile-ambiguous-backslash:', 'container-contract-dockerfile-ambiguous-backslash:'),
                ('USER root\rUSER veronica\n', 'container-contract-dockerfile-unsupported-cr', 'container-contract-dockerfile-unsupported-cr'),
            ):
                df_p.write_bytes((df_core_prefix + 'FROM app-base AS core\n' + evil_user + df_core_rest).encode('utf-8'))
                with self.assertRaisesRegex(ValueError, core_err):
                    validate_container_packaging_contracts(root)
                df_p.write_bytes((orig_df + '\n' + evil_user).encode('utf-8'))
                with self.assertRaisesRegex(ValueError, a3_err):
                    validate_a3_container_contracts(root)
            df_p.write_bytes((orig_df + '\nUSER veronica\\').encode('utf-8'))
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-dangling-continuation'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-dangling-continuation'):
                validate_a3_container_contracts(root)
            df_p.write_bytes(b'\xef\xbb\xbf# syntax=docker/dockerfile:1\n' + orig_df.encode('utf-8'))
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-bom'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-bom'):
                validate_a3_container_contracts(root)
            df_p.write_text('# escape=`\n' + orig_df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-escape:'):
                validate_container_packaging_contracts(root)
            df_p.write_text('# syntax=docker/dockerfile:1\n' + orig_df, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-syntax:'):
                validate_container_packaging_contracts(root)
            df_p.write_text(
                orig_df.replace('FROM app-base AS core\n', 'FROM app-base AS core\nUSER vero\\\nnica\n', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-multiline-user-forbidden:'):
                validate_container_packaging_contracts(root)
            df_p.write_text(
                orig_df.replace('FROM app-base AS a3\n', 'FROM app-base AS a3\nUSER vero\\\nnica\n', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-multiline-user-forbidden:'):
                validate_a3_container_contracts(root)
            df_p.write_text(
                orig_df.replace('FROM app-base AS core\n', 'FROM app-base AS core\nUSER root:bad:extra\n', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-invalid-user:'):
                validate_container_packaging_contracts(root)
            df_p.write_text(orig_df.replace('FROM app-base AS core\n', 'FROM app-base AS core\nONBUILD USER root\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-onbuild:'):
                validate_a3_container_contracts(root)
            df_p.write_text(orig_df, encoding='utf-8')

            # Strict Compose service-set allowlist and lifecycle-hook / host-namespace guards across all 3 stacks
            extra_svc = '\n  evil_helper:\n    image: alpine:3.20\n    privileged: true\n'
            fp_p.write_text(orig_fp.replace('\nvolumes:\n', extra_svc + '\nvolumes:\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-unexpected-service:evil_helper'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')
            mt_p.write_text(orig_mt.replace('\nvolumes:\n', extra_svc + '\nvolumes:\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-unexpected-service:evil_helper'):
                validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt, encoding='utf-8')
            a3_p.write_text(orig_a3.replace('\nvolumes:\n', extra_svc + '\nvolumes:\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-unexpected-service:evil_helper'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            for hook_key, err_key in (
                ('    post_start:\n      -\n        command: [id]\n        user: root\n        privileged: true\n', 'post-start-forbidden'),
                ('    pre_stop:\n      -\n        command: [id]\n        user: "0"\n', 'pre-stop-forbidden'),
                ('    network_mode: host\n', 'network-mode-forbidden'),
                ('    pid: host\n', 'pid-forbidden'),
            ):
                fp_p.write_text(orig_fp.replace('    read_only: true\n', hook_key + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'container-contract-compose-{err_key}:bp03'):
                    validate_container_packaging_contracts(root)
                fp_p.write_text(orig_fp, encoding='utf-8')
                mt_p.write_text(orig_mt.replace('    read_only: true\n', hook_key + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'multitenant-container-contract-compose-{err_key}'):
                    validate_multitenant_container_contracts(root)
                mt_p.write_text(orig_mt, encoding='utf-8')
                a3_p.write_text(orig_a3.replace('    read_only: true\n', hook_key + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'a3-container-contract-compose-{err_key}'):
                    validate_a3_container_contracts(root)
                a3_p.write_text(orig_a3.replace('    image: postgres:18-alpine\n', '    image: postgres:18-alpine\n' + hook_key, 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'a3-container-contract-compose-{err_key}:veronica-postgres'):
                    validate_a3_container_contracts(root)
                a3_p.write_text(orig_a3, encoding='utf-8')

            # Strict `security_opt` allowlist (`no-new-privileges:true` only) across all 8 managed services
            lines_sec = orig_fp.splitlines(keepends=True)
            nnp_idxs = [i for i, ln in enumerate(lines_sec) if ln == '      - no-new-privileges:true\n']
            self.assertEqual(len(nnp_idxs), 5)
            for bad_opt in ('seccomp:unconfined', 'seccomp=unconfined', 'apparmor=unconfined', 'label=disable', '${SEC:-seccomp:unconfined}'):
                for idx_i, svc_name in zip(nnp_idxs, ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')):
                    mod_lines = list(lines_sec)
                    mod_lines[idx_i] = f'      - no-new-privileges:true\n      - {bad_opt}\n'
                    fp_p.write_text(''.join(mod_lines), encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, f'container-contract-compose-security-opt-unconfined-forbidden:{svc_name}'):
                        validate_container_packaging_contracts(root)
                fp_p.write_text(orig_fp, encoding='utf-8')
                mt_p.write_text(
                    orig_mt.replace('      - no-new-privileges:true\n', f'      - no-new-privileges:true\n      - {bad_opt}\n', 1),
                    encoding='utf-8',
                )
                with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-security-opt-unconfined-forbidden'):
                    validate_multitenant_container_contracts(root)
                mt_p.write_text(orig_mt, encoding='utf-8')
                a3_p.write_text(
                    orig_a3.replace('      - no-new-privileges:true\n', f'      - no-new-privileges:true\n      - {bad_opt}\n', 1),
                    encoding='utf-8',
                )
                with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-security-opt-unconfined-forbidden'):
                    validate_a3_container_contracts(root)
                a3_p.write_text(
                    orig_a3.replace('    image: postgres:18-alpine\n', f'    image: postgres:18-alpine\n    security_opt:\n      - {bad_opt}\n', 1),
                    encoding='utf-8',
                )
                with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-security-opt-unconfined-forbidden:veronica-postgres'):
                    validate_a3_container_contracts(root)
                a3_p.write_text(orig_a3, encoding='utf-8')
            a3_p.write_text(
                orig_a3.replace('    image: postgres:18-alpine\n', '    image: postgres:18-alpine\n    security_opt: []\n', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-security-opt-unconfined-forbidden:veronica-postgres'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            # Application services forbid external `image:` override alongside `build`
            for idx_i, svc_name in zip(nnp_idxs, ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')):
                mod_lines = list(lines_sec)
                mod_lines[idx_i] = '      - no-new-privileges:true\n    image: evil/app:latest\n'
                fp_p.write_text(''.join(mod_lines), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'container-contract-compose-image-forbidden:{svc_name}'):
                    validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')
            mt_p.write_text(orig_mt.replace('    read_only: true\n', '    image: evil/app:latest\n    read_only: true\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-image-forbidden'):
                validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt, encoding='utf-8')
            a3_p.write_text(orig_a3.replace('    read_only: true\n', '    image: evil/app:latest\n    read_only: true\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-image-forbidden'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            # P2-01 UID 0 / usermod tampering, P2-02 per-role volume ownership, P3-01 COPY/ENTRYPOINT, and P3-02 A3 base image regressions
            df_p.write_text(orig_df.replace('--uid 10001', '--non-unique --uid 0', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nRUN usermod -u 0 veronica\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-tampered'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df.replace('COPY modules /app/modules\n', 'COPY modules /app/modules-old\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-missing:COPY modules /app/modules'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:COPY modules /app/modules'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nENTRYPOINT ["python", "--version"]\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:ENTRYPOINT'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df.replace('FROM python:3.14-slim AS app-base', 'FROM python:3.12-slim AS app-base', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:FROM python:3.14-slim'):
                validate_a3_container_contracts(root)
            df_p.write_text(orig_df, encoding='utf-8')

            # Five-process per-role volume ownership & top-level volume options: swapping bp01 -> bp02_data or volume `name:` fails closed
            fp_p.write_text(orig_fp.replace('      - bp01_data:/var/lib/veronica\n', '      - bp02_data:/var/lib/veronica\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-invalid-volume-binding:bp01'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp.replace('  bp01_data:\n', '  bp01_data:\n    name: shared_review\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-compose-volume-options-forbidden:bp01_data'):
                validate_container_packaging_contracts(root)
            fp_p.write_text(orig_fp, encoding='utf-8')

            mt_p.write_text(orig_mt.replace('  multitenant_data:\n', '  multitenant_data:\n    name: shared_review\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-volume-options-forbidden:multitenant_data'):
                validate_multitenant_container_contracts(root)
            mt_p.write_text(orig_mt, encoding='utf-8')

            a3_p.write_text(orig_a3.replace('  veronica_a3_data:\n', '  veronica_a3_data:\n    name: shared_review\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-invalid-top-volumes'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            # Compose `tmpfs` and `entrypoint` overrides rejected across all 3 Compose stacks
            for extra_svc_opt, err_code in (
                ('    tmpfs: [/app]\n', 'tmpfs-forbidden'),
                ('    entrypoint: [python, --version]\n', 'entrypoint-forbidden'),
            ):
                fp_p.write_text(orig_fp.replace('    read_only: true\n', extra_svc_opt + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'container-contract-compose-{err_code}:bp03'):
                    validate_container_packaging_contracts(root)
                fp_p.write_text(orig_fp, encoding='utf-8')
                mt_p.write_text(orig_mt.replace('    read_only: true\n', extra_svc_opt + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'multitenant-container-contract-compose-{err_code}'):
                    validate_multitenant_container_contracts(root)
                mt_p.write_text(orig_mt, encoding='utf-8')
                a3_p.write_text(orig_a3.replace('    read_only: true\n', extra_svc_opt + '    read_only: true\n', 1), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, f'a3-container-contract-compose-{err_code}'):
                    validate_a3_container_contracts(root)
                a3_p.write_text(orig_a3, encoding='utf-8')

            # Dockerfile echo-spoofed UID, /etc/passwd COPY, legacy ENV, ENV=0 override, A3 copy flags, and builder-a3 chain
            df_p.write_text(
                orig_df.replace(
                    'RUN useradd --create-home --uid 10001 veronica',
                    'RUN echo "useradd --uid 10001 veronica" && useradd --create-home --uid 10002 veronica',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nCOPY evil /etc/passwd\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-tampered'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df.replace('PYTHONDONTWRITEBYTECODE=1', 'NOTE PYTHONDONTWRITEBYTECODE=1', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-missing:PYTHONDONTWRITEBYTECODE=1'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:PYTHONDONTWRITEBYTECODE=1'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nENV PYTHONDONTWRITEBYTECODE=0\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:PYTHONDONTWRITEBYTECODE=1'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    'COPY --from=builder-a3 /opt/veronica-a3-venv /opt/veronica-a3-venv',
                    'COPY --from=builder-a3 /build /opt/veronica-a3-venv',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:COPY --from=builder-a3'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace('FROM builder-base AS builder-a3', 'FROM python:3.12-slim AS builder-a3', 1),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:FROM builder-base AS builder-a3'):
                validate_a3_container_contracts(root)

            # P2-01a conditional shell execution, P2-01b parent-dir /etc/passwd normalization, P3-01 a3 COPY overwrite, P3-02 installer guard, and A3 volumes_from
            df_p.write_text(
                orig_df.replace(
                    'RUN useradd --create-home --uid 10001 veronica',
                    'RUN false && useradd --create-home --uid 10001 veronica',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nCOPY evil /tmp/../etc/passwd\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-tampered'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nCOPY evil /opt/veronica-a3-venv/lib/python3.14/site-packages/pwn.py\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:requirements.a3.lock.json'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    'RUN python -B /build/tools/runtime/install_a2_container_wheels.py \\\n    --lock-file /build/tools/runtime/requirements.a3.lock.json',
                    'RUN python --version && python -B /build/tools/runtime/install_a2_container_wheels.py \\\n    --lock-file /build/tools/runtime/requirements.a3.lock.json',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:install_a2_container_wheels.py'):
                validate_a3_container_contracts(root)
            df_p.write_text(orig_df, encoding='utf-8')

            a3_p.write_text(orig_a3.replace('    read_only: true\n', '    volumes_from: [veronica-postgres]\n    read_only: true\n', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-volumes-from-forbidden'):
                validate_a3_container_contracts(root)
            a3_p.write_text(orig_a3, encoding='utf-8')

            # P2-01 SHELL instruction forbidden in app-base, builder-base (inherited), and builder-a3
            df_p.write_text(
                orig_df.replace(
                    'FROM python:3.14-slim AS app-base\n',
                    'FROM python:3.14-slim AS app-base\nSHELL ["/bin/sh", "-c"]\n',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-shell'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-shell'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    'FROM python:3.14-slim AS builder-base\n',
                    'FROM python:3.14-slim AS builder-base\nSHELL ["/bin/echo"]\n',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-shell'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    'FROM builder-base AS builder-a3\n',
                    'FROM builder-base AS builder-a3\nSHELL ["/bin/echo"]\n',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-shell'):
                validate_a3_container_contracts(root)

            # P3-01 trailing/dangling && rejected in RUN allowlists
            df_p.write_text(
                orig_df.replace(
                    '    && chown -R veronica:veronica /var/lib/veronica\n',
                    '    && chown -R veronica:veronica /var/lib/veronica &&\n',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-nonroot-uid-10001-required'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    '    --venv-dir /opt/veronica-a3-venv\n',
                    '    --venv-dir /opt/veronica-a3-venv && \n',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:install_a2_container_wheels.py'):
                validate_a3_container_contracts(root)

            # P3-02 unparseable COPY rejected and file-vs-directory trailing slash preserved
            df_p.write_text(orig_df + '\nCOPY invalid\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-invalid-copy'):
                validate_a3_container_contracts(root)

            df_p.write_text(orig_df + '\nCOPY "unclosed /app\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-invalid-copy'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    'COPY tools/runtime/requirements.a3.lock.json /build/tools/runtime/requirements.a3.lock.json',
                    'COPY tools/runtime/requirements.a3.lock.json /build/tools/runtime/requirements.a3.lock.json/',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:requirements.a3.lock.json'):
                validate_a3_container_contracts(root)

            df_p.write_text(
                orig_df.replace(
                    'COPY tools/runtime/requirements.a3.lock.json /app/tools/runtime/requirements.a3.lock.json',
                    'COPY tools/runtime/requirements.a3.lock.json /app/tools/runtime/requirements.a3.lock.json/',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-dockerfile-missing:requirements.a3.lock.json'):
                validate_a3_container_contracts(root)

            # P2-02 VOLUME forbidden across stages (app-base, core, a3)
            df_p.write_text(
                orig_df.replace(
                    'FROM app-base AS core\n',
                    'FROM app-base AS core\nVOLUME ["/var/lib/veronica"]\n',
                    1,
                ),
                encoding='utf-8',
            )
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-volume'):
                validate_container_packaging_contracts(root)
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-volume'):
                validate_multitenant_container_contracts(root)

            df_p.write_text(orig_df + '\nVOLUME ["/var/lib/veronica"]\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-unsupported-volume'):
                validate_a3_container_contracts(root)

            # P3-02 pre-FROM uniform rejection (only global ARG permitted), invalid COPY flags, and empty operands
            df_p.write_text('ARG BASE_TAG=1\n' + orig_df, encoding='utf-8')
            validate_a3_container_contracts(root)

            for pre_from_stmt in (
                'COPY "unfinished dest',
                'RUN true',
                'USER root',
                'USER vero\\\nnica',
                'SHELL ["sh"]',
                'ONBUILD RUN true',
                'VOLUME /data',
                'COPY <<EOF /tmp/',
                'RUN pip install requests',
                'RUN chown -R veronica:veronica /app',
            ):
                df_p.write_text(pre_from_stmt + '\n' + orig_df, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-instruction-before-from'):
                    validate_container_packaging_contracts(root)
                with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-instruction-before-from'):
                    validate_multitenant_container_contracts(root)
                with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-instruction-before-from'):
                    validate_a3_container_contracts(root)

            for bad_copy_line in (
                'COPY --from="unclosed /a /b',
                'COPY --=x a b',
                'COPY --from= a b',
                'COPY --from="" a b',
                'COPY --unknown a b',
                'COPY ["modules", ""]',
                'COPY modules ""',
            ):
                df_p.write_text(
                    orig_df.replace('FROM app-base AS a2\n', f'FROM app-base AS a2\n{bad_copy_line}\n', 1),
                    encoding='utf-8',
                )
                with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-invalid-copy'):
                    validate_container_packaging_contracts(root)
                with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-invalid-copy'):
                    validate_multitenant_container_contracts(root)
                with self.assertRaisesRegex(ValueError, 'container-contract-dockerfile-invalid-copy'):
                    validate_a3_container_contracts(root)
            df_p.write_text(orig_df, encoding='utf-8')

    def test_teardown_isolation_and_nonroot_image_uid_check(self) -> None:
        from veronica.container_verifier import _assert_a3_image_nonroot, _teardown_a3_resources

        seen = []

        def fake_docker(args, *, timeout=0.0):
            seen.append(list(args))
            if args[:2] == ['network', 'rm']:
                return subprocess.CompletedProcess(['docker', *args], 1, '', 'net timeout')
            return subprocess.CompletedProcess(['docker', *args], 0, '', '')

        with tempfile.TemporaryDirectory() as td:
            pop = Path(td) / 'data_a'
            pop.mkdir()
            (pop / 'state.txt').write_text('x', encoding='utf-8')

            # Earlier rm-network failure does not skip bind-dir cleanup or rmi, and raises teardown error if no primary error
            with self.assertRaisesRegex(RuntimeError, 'a3-multi-replica-cleanup-failed:rm-network'):
                _teardown_a3_resources(
                    fake_docker,
                    containers=['c1'],
                    net_name='n1',
                    network_created=True,
                    bind_dirs=(pop,),
                    image_tag='tag:1',
                    remove_image=True,
                    image_built=True,
                    prefix='a3-multi-replica',
                )
            flat = [' '.join(cmd) for cmd in seen]
            self.assertTrue(any('veronica_cleanup_0' in s for s in flat))
            self.assertTrue(any('rmi -f tag:1' in s for s in flat))

            # Inside an active exception, teardown preserves the primary error instead of masking it
            try:
                try:
                    raise ValueError('primary-probe-failure')
                finally:
                    _teardown_a3_resources(
                        fake_docker,
                        containers=['c1'],
                        net_name='n1',
                        network_created=True,
                        bind_dirs=(pop,),
                        image_tag='tag:1',
                        remove_image=True,
                        image_built=True,
                        prefix='a3-multi-replica',
                    )
            except ValueError as err:
                self.assertEqual(str(err), 'primary-probe-failure')

        # Custom --image-tag running as uid 0 or non-10001 fails closed
        def uid0_docker(args, *, timeout=0.0):
            return subprocess.CompletedProcess(['docker', *args], 0, '0\n', '')

        def uid10002_docker(args, *, timeout=0.0):
            return subprocess.CompletedProcess(['docker', *args], 0, '10002\n', '')

        with self.assertRaisesRegex(RuntimeError, 'a3-multi-replica-image-must-be-nonroot-uid-10001'):
            _assert_a3_image_nonroot(uid0_docker, 'bad:tag', 'a3-multi-replica')
        with self.assertRaisesRegex(RuntimeError, 'a3-multi-replica-image-must-be-nonroot-uid-10001'):
            _assert_a3_image_nonroot(uid10002_docker, 'bad2:tag', 'a3-multi-replica')


if __name__ == '__main__':
    unittest.main()
