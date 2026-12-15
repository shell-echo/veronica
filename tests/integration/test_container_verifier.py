"""Integration tests for CT620 5-service read-only container stack verifier."""

from __future__ import annotations

import json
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
            for name in ('Dockerfile', 'compose.yaml', '.dockerignore'):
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
            comp = (root / 'compose.yaml').read_text(encoding='utf-8').replace('read_only: true', 'read_only: false', 1)
            (root / 'compose.yaml').write_text(comp, encoding='utf-8')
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

        # Missing --require-hmac in compose.multitenant.yaml fails closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('Dockerfile', 'compose.yaml', 'compose.multitenant.yaml', '.dockerignore'):
                shutil.copy2(REPO_ROOT / name, root / name)
            mt_comp = (root / 'compose.multitenant.yaml').read_text(encoding='utf-8').replace('--require-hmac', '')
            (root / 'compose.multitenant.yaml').write_text(mt_comp, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'multitenant-container-contract-compose-missing:--require-hmac'):
                validate_multitenant_container_contracts(root)

        # Missing compose.multitenant.yaml fails closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('Dockerfile', 'compose.yaml', '.dockerignore'):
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

        # Missing read_only in compose.a3.yaml fails closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'tools' / 'runtime').mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / 'Dockerfile.a3', root / 'Dockerfile.a3')
            shutil.copy2(REPO_ROOT / 'Dockerfile.a3.dockerignore', root / 'Dockerfile.a3.dockerignore')
            shutil.copy2(REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json', root / 'tools' / 'runtime' / 'requirements.a3.lock.json')
            bad_compose = (REPO_ROOT / 'compose.a3.yaml').read_text(encoding='utf-8').replace('read_only: true', '')
            (root / 'compose.a3.yaml').write_text(bad_compose, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'a3-container-contract-compose-missing:read_only: true'):
                validate_a3_container_contracts(root)

        # --no-build without --image-tag fails fast before touching Docker
        with self.assertRaisesRegex(ValueError, 'a3-container-no-build-requires-image-tag'):
            verify_a3_container_stack(REPO_ROOT, build=False, image_tag=None)

        # CI workflow includes live Option A3 container stack + Go Witness cross-language verification
        ci_text = (REPO_ROOT / '.github' / 'workflows' / 'veronica-ci.yml').read_text(encoding='utf-8')
        for token in (
            'a3-container-stack:',
            'verify-a3-container-stack',
            'go run . verify-a3-container-stack',
        ):
            self.assertIn(token, ci_text)


if __name__ == '__main__':
    unittest.main()
