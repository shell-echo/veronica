"""Integration tests for CT649 governed pluggable module host over BP02 FormalAdmissionStore."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.module_host import (
    MODULE_LIFECYCLE_REPORT_FORMAT,
    GovernedModuleHost,
    verify_module_lifecycle_prototype,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class GovernedModuleHostTest(unittest.TestCase):
    def test_cli_verify_module_lifecycle_cold_restart_and_revocation(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mod_data'
            out_json = Path(tmp) / 'mod_report.json'
            rc = cli_main([
                'verify-module-lifecycle',
                '--repo-root', str(REPO_ROOT),
                '--data-dir', str(data_dir),
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], MODULE_LIFECYCLE_REPORT_FORMAT)
            self.assertIs(report['verified'], True)
            self.assertEqual(report['module_id'], 'echo-governed-module')
            self.assertEqual(report['dependent_module_id'], 'audit-summary-module')
            self.assertIs(report['unadmitted_invocation_blocked'], True)
            self.assertIs(report['dependent_module_missing_dep_blocked'], True)
            self.assertEqual(report['admitted_and_activated_state'], 'active')
            self.assertIs(report['cold_restart_invocation_verified'], True)
            self.assertTrue(report['dependent_module_response_digest'].startswith('sha256:'))
            self.assertEqual(report['revoked_state'], 'revoked')
            self.assertIs(report['revoked_invocation_blocked'], True)
            self.assertIs(report['cascading_revocation_blocked'], True)
            self.assertIs(report['bp02_store_exists'], True)
            self.assertTrue(report['module_lifecycle_report_digest'].startswith('sha256:'))

            maturity = report['maturity']
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
                'module_formally_admitted_for_production',
            ):
                self.assertIs(maturity[flag], False)
            self.assertEqual(maturity['original_parents_open'], 8600)
            self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')

            # Non-empty data_dir must fail closed
            with self.assertRaisesRegex(ValueError, 'module-lifecycle-data-dir-not-empty'):
                verify_module_lifecycle_prototype(REPO_ROOT, data_dir)

    def test_manifest_entrypoint_tamper_and_symlink_fail_closed(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mods_root = tmp_path / 'modules'
            shutil.copytree(REPO_ROOT / 'modules' / 'echo_governed_module', mods_root / 'echo_governed_module')

            host = GovernedModuleHost(tmp_path / 'data', mods_root)
            try:
                host.admit_and_activate('echo_governed_module', now=20)
                ok = host.invoke_module('echo_governed_module', {'message': 'ping'}, now=25)
                self.assertEqual(ok['result']['echo'], 'ping')

                # 1. Tampering module.py on disk fails closed immediately
                ep = mods_root / 'echo_governed_module' / 'module.py'
                orig_code = ep.read_text(encoding='utf-8')
                ep.write_text(orig_code + '\n# tampered\n', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'module-entrypoint-tampered'):
                    host.invoke_module('echo_governed_module', {'message': 'ping'}, now=26)
                ep.write_text(orig_code, encoding='utf-8')

                # 2. Tampering manifest.json fails closed immediately
                mf = mods_root / 'echo_governed_module' / 'manifest.json'
                orig_mf = mf.read_text(encoding='utf-8')
                parsed = json.loads(orig_mf)
                parsed['version'] = '9.9.9'
                mf.write_text(json.dumps(parsed), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'module-manifest-tampered'):
                    host.invoke_module('echo_governed_module', {'message': 'ping'}, now=27)
                mf.write_text(orig_mf, encoding='utf-8')

                # 3. Symlinked module directory rejected fail-closed
                sym_mod = mods_root / 'symlink_module'
                sym_mod.symlink_to(mods_root / 'echo_governed_module')
                with self.assertRaisesRegex(ValueError, 'module-dir-missing-or-symlink'):
                    host.load_manifest('symlink_module')
            finally:
                host.close()

    def test_multi_module_dependency_closure_and_cascading_revocation(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'dep_data'
            mods_root = REPO_ROOT / 'modules'

            host1 = GovernedModuleHost(data_dir, mods_root)
            try:
                # 1. Admitting dependent module BEFORE its dependency is active fails closed (CT649 P3-1)
                with self.assertRaisesRegex(PermissionError, 'module-dependency-not-active:echo-governed-module'):
                    host1.admit_and_activate('audit_summary_module', now=20)

                # 2. Admit & activate dependency first, then dependent module
                host1.admit_and_activate('echo_governed_module', now=20)
                dep_adm = host1.admit_and_activate('audit_summary_module', now=22)
                self.assertEqual(dep_adm['state'], 'active')

                inv1 = host1.invoke_module('audit_summary_module', {'entries': ['evt-1', 'evt-2']}, now=25)
                self.assertEqual(inv1['result']['entry_count'], 2)
                self.assertTrue(inv1['result']['summary_digest'].startswith('sha256:'))
            finally:
                host1.close()

            # 3. Cold restart preserves multi-module activation set & identical response_digest
            host2 = GovernedModuleHost(data_dir, mods_root)
            try:
                inv2 = host2.invoke_module('audit_summary_module', {'entries': ['evt-1', 'evt-2']}, now=26)
                self.assertEqual(inv2['response_digest'], inv1['response_digest'])

                # 4. Tampered pointer in revoke_module cannot cross-revoke another module (CT649 P3-2)
                saved_ptr = dict(host2._pointers['audit-summary-module'])
                host2._pointers['audit-summary-module'] = dict(host2._pointers['echo-governed-module'])
                with self.assertRaisesRegex(ValueError, 'module-revoke-pointer-mismatch'):
                    host2.revoke_module('audit_summary_module', now=28)
                host2._pointers['audit-summary-module'] = saved_ptr

                # 5. Revoking downstream echo-governed-module immediately blocks upstream audit-summary-module
                host2.revoke_module('echo_governed_module', now=30)
                with self.assertRaisesRegex(ValueError, 'formal-lifecycle-state-blocked'):
                    host2.invoke_module('audit_summary_module', {'entries': ['evt-1']}, now=35)
            finally:
                host2.close()

    def test_deprecation_lifecycle_and_monotonic_guards(self) -> None:
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'dep_data'
            mods_root = REPO_ROOT / 'modules'
            host = GovernedModuleHost(data_dir, mods_root)
            try:
                # 1. Unadmitted module cannot be deprecated
                with self.assertRaisesRegex(PermissionError, 'module-not-admitted:echo-governed-module'):
                    host.deprecate_module('echo_governed_module', now=20)

                # 2. Admit echo_governed_module then deprecate it (active -> deprecated)
                host.admit_and_activate('echo_governed_module', now=20)
                dep_res = host.deprecate_module('echo_governed_module', now=24)
                self.assertEqual(dep_res['state'], 'deprecated')

                # 3. Deprecated module blocks new dependent admission & direct invocation
                with self.assertRaisesRegex(PermissionError, 'module-dependency-not-active:echo-governed-module'):
                    host.admit_and_activate('audit_summary_module', now=26)
                with self.assertRaisesRegex(ValueError, 'formal-lifecycle-state-blocked'):
                    host.invoke_module('echo_governed_module', {'message': 'blocked'}, now=26)

                # 4. Monotonic transition deprecated -> revoked succeeds; revoked -> deprecated fails closed
                rev_res = host.revoke_module('echo_governed_module', now=30)
                self.assertEqual(rev_res['state'], 'revoked')
                with self.assertRaises(ValueError):
                    host.deprecate_module('echo_governed_module', now=32)
            finally:
                host.close()


if __name__ == '__main__':
    unittest.main()
