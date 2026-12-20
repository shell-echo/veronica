"""Integration tests for CT649 governed pluggable module host over BP02 FormalAdmissionStore."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.module_host import (
    EXTRA_MODULES_DIR_ENV_VAR,
    MODULE_LIFECYCLE_REPORT_FORMAT,
    GovernedModuleHost,
    parse_extra_modules_roots_from_env,
    verify_module_lifecycle_prototype,
)
from veronica.tenant_runtime import MultiTenantPlatformRuntime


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

    def test_ct717_workspace_search_and_json_policy_modules_sandbox_and_session_loop(self) -> None:
        import os
        from unittest import mock
        from veronica.adapters import LlmCompletionRequest, LlmCompletionResponse, LlmToolCall, LlmUsageRecord
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        with TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            outside = tmp_root / 'outside'
            outside.mkdir()
            (outside / 'outside_secret.txt').write_text('OUTSIDE_JAIL_LEAK', encoding='utf-8')
            (outside / 'normal.txt').write_text('OUTSIDE_NORMAL_LEAK', encoding='utf-8')

            jail = tmp_root / 'jail'
            jail.mkdir()
            (jail / 'notes.md').write_text('Veronica Governed Kernel\nBudget limit is enforced.\n', encoding='utf-8')
            (jail / 'sub').mkdir()
            (jail / 'sub' / 'spec.txt').write_text('alpha line\nVERONICA_TOKEN_42\n', encoding='utf-8')
            (jail / '.env').write_text('API_KEY=SHOULD_NEVER_LEAK\n', encoding='utf-8')
            (jail / '.envrc').write_text('export SECRET=1\n', encoding='utf-8')
            (jail / '.env_prod').write_text('SECRET=2\n', encoding='utf-8')
            (jail / 'tls.pem').write_text('-----BEGIN PRIVATE KEY-----\n', encoding='utf-8')
            (jail / 'my_secret_notes.txt').write_text('VERONICA_TOKEN_42\n', encoding='utf-8')
            (jail / '.git').mkdir()
            (jail / '.git' / 'config').write_text('VERONICA_TOKEN_42\n', encoding='utf-8')
            (jail / 'bin.dat').write_bytes(b'\x00\x01VERONICA_TOKEN_42\x00')
            (jail / 'escape_link.txt').symlink_to(outside / 'outside_secret.txt')
            (jail / 'escape_dir').symlink_to(outside)
            if hasattr(os, 'mkfifo'):
                os.mkfifo(str(jail / 'pipe.fifo'))

            sym_root = tmp_root / 'sym_jail'
            sym_root.symlink_to(jail)

            host = GovernedModuleHost(tmp_root / 'mod_data', REPO_ROOT / 'modules')
            try:
                host.admit_and_activate('workspace_search_module', now=10)
                host.admit_and_activate('json_policy_eval_module', now=12)

                # Fail closed when root env var unset, relative, symlink, or broad system root
                with mock.patch.dict(os.environ, {}, clear=False):
                    os.environ.pop('VERONICA_WORKSPACE_SEARCH_ROOT', None)
                    with self.assertRaisesRegex(PermissionError, 'workspace-search-root-not-configured'):
                        host.invoke_module('workspace_search_module', {'action': 'list'}, now=14)
                with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': '.'}):
                    with self.assertRaisesRegex(PermissionError, 'workspace-search-root-invalid'):
                        host.invoke_module('workspace_search_module', {'action': 'list'}, now=14)
                with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': str(sym_root)}):
                    with self.assertRaisesRegex(PermissionError, 'workspace-search-root-symlink-rejected'):
                        host.invoke_module('workspace_search_module', {'action': 'list'}, now=15)
                for broad_root in ('/', '/usr', str(Path.home())):
                    with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': broad_root}):
                        with self.assertRaisesRegex(PermissionError, 'workspace-search-root-too-broad'):
                            host.invoke_module('workspace_search_module', {'action': 'list'}, now=16)

                # Positive list/read/search inside jailed root — zero sensitive, FIFO, or escaped files returned
                with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': str(jail)}):
                    lst = host.invoke_module('workspace_search_module', {'action': 'list'}, now=18)['result']
                    self.assertEqual(lst['entries'], ['bin.dat', 'notes.md', 'sub/spec.txt'])
                    self.assertFalse(lst['truncated'])
                    # Exact max_results == entry count must NOT falsely set truncated=True; max_results=2 MUST set True
                    lst_exact = host.invoke_module(
                        'workspace_search_module', {'action': 'list', 'max_results': 3}, now=18
                    )['result']
                    self.assertFalse(lst_exact['truncated'])
                    lst_trunc = host.invoke_module(
                        'workspace_search_module', {'action': 'list', 'max_results': 2}, now=18
                    )['result']
                    self.assertTrue(lst_trunc['truncated'])
                    self.assertEqual(len(lst_trunc['entries']), 2)

                    rd = host.invoke_module(
                        'workspace_search_module', {'action': 'read', 'path': 'notes.md', 'max_bytes': 16}, now=19
                    )['result']
                    self.assertEqual(rd['content'], 'Veronica Governe')
                    self.assertTrue(rd['truncated'])

                    srch = host.invoke_module(
                        'workspace_search_module',
                        {'action': 'search', 'query': 'veronica_token_42', 'case_sensitive': False, 'max_results': 1},
                        now=20,
                    )['result']
                    self.assertEqual(srch['match_count'], 1)
                    self.assertFalse(srch['truncated'])
                    self.assertEqual(srch['matches'][0]['path'], 'sub/spec.txt')
                    self.assertEqual(srch['matches'][0]['line'], 2)

                    # Direct escape, symlink, backslash, NUL, FIFO, and sensitive-file reads MUST fail closed
                    for forbidden in (
                        '../outside/outside_secret.txt',
                        '..\\outside\\outside_secret.txt',
                        'notes.md\x00.txt',
                        '/etc/passwd',
                        '.env',
                        '.envrc',
                        '.env_prod',
                        'tls.pem',
                        'my_secret_notes.txt',
                        '.git/config',
                        'escape_link.txt',
                        'escape_dir/outside_secret.txt',
                        'escape_dir/normal.txt',
                    ):
                        with self.assertRaises(PermissionError, msg=f'expected block for {forbidden}'):
                            host.invoke_module('workspace_search_module', {'action': 'read', 'path': forbidden}, now=21)
                    with self.assertRaisesRegex(PermissionError, 'workspace-search-symlink-rejected'):
                        host.invoke_module('workspace_search_module', {'action': 'read', 'path': 'escape_dir/normal.txt'}, now=21)
                    with self.assertRaisesRegex(PermissionError, 'workspace-search-symlink-rejected'):
                        host.invoke_module('workspace_search_module', {'action': 'list', 'path': 'escape_dir'}, now=21)
                    if hasattr(os, 'mkfifo'):
                        with self.assertRaisesRegex(PermissionError, 'workspace-search-non-regular-file-rejected'):
                            host.invoke_module('workspace_search_module', {'action': 'read', 'path': 'pipe.fifo'}, now=21)
                    # Type confusion / wrong target kind checks
                    with self.assertRaisesRegex(ValueError, 'workspace-search-not-file'):
                        host.invoke_module('workspace_search_module', {'action': 'read', 'path': 'sub'}, now=21)
                    with self.assertRaisesRegex(ValueError, 'workspace-search-not-directory'):
                        host.invoke_module('workspace_search_module', {'action': 'list', 'path': 'notes.md'}, now=21)
                    with self.assertRaisesRegex(ValueError, 'workspace-search-invalid-max-bytes'):
                        host.invoke_module('workspace_search_module', {'action': 'read', 'path': 'notes.md', 'max_bytes': True}, now=21)
                    with self.assertRaisesRegex(ValueError, 'workspace-search-invalid-max-results'):
                        host.invoke_module('workspace_search_module', {'action': 'list', 'max_results': True}, now=21)

                # json_policy_eval_module positive & negative checks
                dig_res = host.invoke_module(
                    'json_policy_eval_module',
                    {'action': 'digest', 'document': {'b': 2, 'a': 1}},
                    now=22,
                )['result']
                self.assertTrue(dig_res['document_digest'].startswith('sha256:'))
                self.assertEqual(dig_res['canonical_bytes'], 13)

                chk_ok = host.invoke_module(
                    'json_policy_eval_module',
                    {
                        'action': 'check_required_keys',
                        'document': {'status': 'ready', 'mode': 'multitenant'},
                        'required_keys': ['status', 'mode'],
                        'forbidden_keys': ['password'],
                    },
                    now=23,
                )['result']
                self.assertTrue(chk_ok['passed'])
                chk_bad = host.invoke_module(
                    'json_policy_eval_module',
                    {
                        'action': 'check_required_keys',
                        'document': {'status': 'ready', 'password': 'x'},
                        'required_keys': ['status', 'mode'],
                        'forbidden_keys': ['password'],
                    },
                    now=24,
                )['result']
                self.assertFalse(chk_bad['passed'])
                self.assertEqual(chk_bad['missing_keys'], ['mode'])
                self.assertEqual(chk_bad['forbidden_present_keys'], ['password'])

                diff_res = host.invoke_module(
                    'json_policy_eval_module',
                    {
                        'action': 'diff_keys',
                        'left': {'a': 1, 'b': 'old', 'c': 3, 'nested': {'en': 1}, 'z': -0.0},
                        'right': {'a': True, 'b': 'old', 'd': 4, 'nested': {'en': True}, 'z': 0.0},
                    },
                    now=25,
                )['result']
                self.assertFalse(diff_res['equal'])
                self.assertEqual(diff_res['added_keys'], ['d'])
                self.assertEqual(diff_res['removed_keys'], ['c'])
                self.assertEqual(diff_res['changed_keys'], ['a', 'nested', 'z'])
                self.assertEqual(diff_res['unchanged_keys'], ['b'])

                deep: dict = {}
                cur = deep
                for _ in range(20):
                    cur['n'] = {}
                    cur = cur['n']
                with self.assertRaisesRegex(ValueError, 'json-policy-max-depth-exceeded'):
                    host.invoke_module('json_policy_eval_module', {'action': 'digest', 'document': deep}, now=26)
                with self.assertRaisesRegex(ValueError, 'json-policy-payload-too-large'):
                    host.invoke_module('json_policy_eval_module', {'action': 'digest', 'document': {'x': 'a' * 40000}}, now=27)
                with self.assertRaisesRegex(ValueError, 'json-policy-not-strict-json'):
                    host.invoke_module('json_policy_eval_module', {'action': 'digest', 'document': {'x': float('nan')}}, now=28)
                with self.assertRaisesRegex(ValueError, 'json-policy-not-strict-json'):
                    host.invoke_module('json_policy_eval_module', {'action': 'digest', 'document': {'x': float('inf')}}, now=28)
                # Cyclic payload MUST fail closed without spinning in subprocess IPC tuple guard
                cyclic: dict = {}
                cyclic['self'] = cyclic
                with self.assertRaisesRegex(ValueError, 'module-payload-not-json-serializable'):
                    host.invoke_module('json_policy_eval_module', {'action': 'digest', 'document': cyclic}, now=28)

                # Direct Python tuple guard (only reachable in in_process mode since JSON IPC encodes tuples as arrays)
                inproc_host = GovernedModuleHost(tmp_root / 'host_inproc', REPO_ROOT / 'modules', execution_isolation='in_process')
                try:
                    inproc_host.admit_and_activate('json_policy_eval_module', now=20)
                    with self.assertRaisesRegex(ValueError, 'json-policy-not-strict-json'):
                        inproc_host.invoke_module('json_policy_eval_module', {'action': 'digest', 'document': {'x': (1, 2)}}, now=28)
                finally:
                    inproc_host.close()
                with self.assertRaisesRegex(ValueError, 'json-policy-invalid-required-keys'):
                    host.invoke_module(
                        'json_policy_eval_module',
                        {'action': 'check_required_keys', 'document': {'a': 1}, 'required_keys': 'a'},
                        now=28,
                    )
                with self.assertRaisesRegex(ValueError, 'json-policy-invalid-required-keys'):
                    host.invoke_module(
                        'json_policy_eval_module',
                        {'action': 'check_required_keys', 'document': {'a': 1}, 'required_keys': []},
                        now=28,
                    )

                # Revoking workspace_search_module immediately blocks further calls
                host.revoke_module('workspace_search_module', now=30)
                with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': str(jail)}):
                    with self.assertRaises(ValueError):
                        host.invoke_module('workspace_search_module', {'action': 'list'}, now=31)
            finally:
                host.close()

            # End-to-end CT716 session tool-calling loop invoking BOTH new B08 modules
            class _TwoToolLlm:
                def __init__(self) -> None:
                    self.step = 0

                def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                    self.step += 1
                    if self.step == 1:
                        return LlmCompletionResponse(
                            provider_id='stub-717',
                            model=req.model,
                            content='',
                            finish_reason='tool_calls',
                            usage=LlmUsageRecord(provider_id='stub-717', model=req.model, prompt_tokens=5, completion_tokens=5, total_tokens=10),
                            response_digest='sha256:' + 'a' * 64,
                            tool_calls=(
                                LlmToolCall(call_id='c1', name='workspace_search_module', arguments_json='{"action":"search","query":"VERONICA_TOKEN_42"}'),
                                LlmToolCall(call_id='c2', name='json_policy_eval_module', arguments_json='{"action":"digest","document":{"found":true}}'),
                            ),
                        )
                    return LlmCompletionResponse(
                        provider_id='stub-717',
                        model=req.model,
                        content='Verified workspace search and JSON digest.',
                        finish_reason='stop',
                        usage=LlmUsageRecord(provider_id='stub-717', model=req.model, prompt_tokens=5, completion_tokens=5, total_tokens=10),
                        response_digest='sha256:' + 'b' * 64,
                    )

            with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': str(jail)}):
                rt = MultiTenantPlatformRuntime(tmp_root / 'rt_717', llm_provider=_TwoToolLlm())
                try:
                    rt.admit_module('tenant-717', 'p-717', 'tenant-717', 'workspace_search_module')
                    rt.admit_module('tenant-717', 'p-717', 'tenant-717', 'json_policy_eval_module')
                    rt.issue_agent_grant(
                        'tenant-717', 'p-717', 'tenant-717',
                        {'grant_id': 'g-717', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 800, 'max_tokens_per_call': 40},
                    )
                    rt.create_agent_session('tenant-717', 'p-717', 'tenant-717', {'session_id': 's-717', 'grant_id': 'g-717'})
                    res = rt.execute_agent_session_turn(
                        'tenant-717', 'p-717', 'tenant-717', 's-717',
                        {
                            'work_order_id': 'wo-717',
                            'model': 'gpt-4o-mini',
                            'message': 'Find VERONICA_TOKEN_42 and hash result',
                            'max_tokens': 20,
                            'tools': [
                                {'name': 'workspace_search_module', 'description': 'Read-only search', 'parameters': {'type': 'object'}},
                                {'name': 'json_policy_eval_module', 'description': 'JSON check', 'parameters': {'type': 'object'}},
                            ],
                        },
                    )
                    self.assertEqual(res['status'], 'completed')
                    self.assertEqual(len(res['tool_invocations']), 2)
                    self.assertEqual(res['tool_invocations'][0]['result']['result']['match_count'], 1)
                    self.assertTrue(res['tool_invocations'][1]['result']['result']['document_digest'].startswith('sha256:'))
                    self.assertEqual(res['message_count'], 5)  # user + assistant(2 tcs) + tool1 + tool2 + final assistant
                finally:
                    rt.close()

    def test_p1_04_subprocess_module_isolation_and_error_propagation(self) -> None:
        """Regression for P1-04: optional subprocess isolation runs modules in clean child process and propagates errors."""
        modules_root = REPO_ROOT / 'modules'
        with TemporaryDirectory() as td:
            root = Path(td)
            with self.assertRaisesRegex(ValueError, 'module-invalid-execution-isolation'):
                GovernedModuleHost(root / 'bad', modules_root, execution_isolation='invalid-mode')
            for bad_timeout in (0, -1.0, float('inf'), float('nan'), True):
                with self.assertRaisesRegex(ValueError, 'module-invalid-subprocess-timeout'):
                    GovernedModuleHost(root / 'bad_t', modules_root, execution_isolation='subprocess', subprocess_timeout_seconds=bad_timeout)  # type: ignore[arg-type]

            host = GovernedModuleHost(root / 'iso', modules_root, execution_isolation='subprocess')
            try:
                host.admit_and_activate('echo_governed_module', now=20)
                host.admit_and_activate('json_policy_eval_module', now=21)
                inv = host.invoke_module('echo_governed_module', {'message': 'isolated-hello'}, now=22)
                self.assertEqual(inv['execution_isolation'], 'subprocess')
                self.assertEqual(inv['result']['echo'], 'isolated-hello')

                # Compare response_digest parity between in_process and subprocess execution modes.
                inv_inproc = host.invoke_module(
                    'echo_governed_module',
                    {'message': 'isolated-hello'},
                    now=23,
                    execution_isolation='in_process',
                )
                self.assertEqual(inv_inproc['execution_isolation'], 'in_process')
                self.assertEqual(inv['response_digest'], inv_inproc['response_digest'])

                # Validation error inside subprocess propagates cleanly as ValueError.
                with self.assertRaises(ValueError):
                    host.invoke_module('json_policy_eval_module', {'action': 'invalid-op'}, now=24)
            finally:
                host.close()

    def test_extra_modules_roots_isolation_and_anti_shadowing(self) -> None:
        """Downstream modules loaded via VERONICA_EXTRA_MODULES_DIR run isolated and cannot shadow built-ins."""
        modules_root = REPO_ROOT / 'modules'
        with TemporaryDirectory() as td:
            root = Path(td)
            ext_root = root / 'ext_modules'
            ext_mod_dir = ext_root / 'acme_custom_echo'
            ext_mod_dir.mkdir(parents=True)

            # Copy echo module as a distinct downstream business module ID with valid manifest_digest.
            from veronica.module_host import _canonical_digest
            src_manifest = json.loads((modules_root / 'echo_governed_module' / 'manifest.json').read_text(encoding='utf-8'))
            src_manifest['module_id'] = 'acme-custom-echo'
            src_manifest['description'] = 'Isolated downstream business extension module.'
            body = {k: v for k, v in src_manifest.items() if k != 'manifest_digest'}
            src_manifest['manifest_digest'] = _canonical_digest(body)
            (ext_mod_dir / 'manifest.json').write_text(json.dumps(src_manifest, indent=2), encoding='utf-8')
            shutil.copy2(modules_root / 'echo_governed_module' / 'module.py', ext_mod_dir / 'module.py')

            # Env parser accepts valid directory and fails closed on missing or symlinked directories.
            parsed = parse_extra_modules_roots_from_env(str(ext_root))
            self.assertEqual(parsed, (ext_root.resolve(),))
            self.assertEqual(parse_extra_modules_roots_from_env(''), ())
            with self.assertRaisesRegex(ValueError, 'extra-modules-root-invalid'):
                parse_extra_modules_roots_from_env(str(root / 'does_not_exist'))
            symlink_root = root / 'symlink_ext'
            os.symlink(ext_root, symlink_root)
            with self.assertRaisesRegex(ValueError, 'extra-modules-root-invalid'):
                parse_extra_modules_roots_from_env(str(symlink_root))

            # Load, admit, invoke (subprocess), and revoke via MultiTenantPlatformRuntime.
            rt = MultiTenantPlatformRuntime(
                root / 'rt_data',
                modules_root=modules_root,
                extra_modules_roots=[ext_root],
            )
            try:
                listed = rt.list_modules('tenant-ext', 'principal-ext', 'tenant-ext')
                by_dir = {item['module_dir']: item for item in listed['modules']}
                self.assertEqual(by_dir['echo_governed_module']['source'], 'builtin')
                self.assertEqual(by_dir['acme_custom_echo']['source'], 'extension')
                self.assertEqual(by_dir['acme_custom_echo']['module_id'], 'acme-custom-echo')

                admitted = rt.admit_module('tenant-ext', 'principal-ext', 'tenant-ext', 'acme_custom_echo')
                self.assertEqual(admitted['state'], 'active')
                invoked = rt.invoke_module(
                    'tenant-ext',
                    'principal-ext',
                    'tenant-ext',
                    'acme_custom_echo',
                    {'message': 'downstream-ok'},
                )
                self.assertEqual(invoked['result']['echo'], 'downstream-ok')
                revoked = rt.revoke_module('tenant-ext', 'principal-ext', 'tenant-ext', 'acme_custom_echo')
                self.assertEqual(revoked['state'], 'revoked')
            finally:
                rt.close()

            # Fail-closed anti-shadowing (1): extension directory with same name as built-in is rejected.
            shadow_root = root / 'shadow_ext'
            shutil.copytree(modules_root / 'echo_governed_module', shadow_root / 'echo_governed_module')
            host = GovernedModuleHost(root / 'shadow_host', modules_root, extra_modules_roots=[shadow_root])
            try:
                with self.assertRaisesRegex(ValueError, 'module-dir-duplicate-across-roots:echo_governed_module'):
                    host.list_modules()
                with self.assertRaisesRegex(ValueError, 'module-dir-duplicate-across-roots:echo_governed_module'):
                    host.load_manifest('echo_governed_module')
            finally:
                host.close()

            # Fail-closed anti-shadowing (2): distinct dir name reusing a built-in module_id is rejected.
            id_shadow_root = root / 'id_shadow_ext'
            shutil.copytree(modules_root / 'echo_governed_module', id_shadow_root / 'acme_renamed_echo')
            host2 = GovernedModuleHost(root / 'id_shadow_host', modules_root, extra_modules_roots=[id_shadow_root])
            try:
                with self.assertRaisesRegex(ValueError, 'module-id-shadowing-builtin:echo-governed-module'):
                    host2.load_manifest('acme_renamed_echo')
                with self.assertRaisesRegex(ValueError, 'module-id-shadowing-builtin:echo-governed-module'):
                    host2.list_modules()
            finally:
                host2.close()

            # Fail-closed anti-shadowing (3): two distinct extra roots sharing the same module_id fail closed
            # even when admit_and_activate() is called directly without list_modules().
            ext_root_2 = root / 'ext_modules_2'
            shutil.copytree(ext_mod_dir, ext_root_2 / 'other_dir_same_id')
            host3 = GovernedModuleHost(
                root / 'multi_ext_host',
                modules_root,
                extra_modules_roots=[ext_root, ext_root_2],
            )
            try:
                with self.assertRaisesRegex(ValueError, 'module-id-duplicate-across-roots:acme-custom-echo'):
                    host3.load_manifest('other_dir_same_id')
                with self.assertRaisesRegex(ValueError, 'module-id-duplicate-across-roots:acme-custom-echo'):
                    host3.admit_and_activate('other_dir_same_id', now=10)
            finally:
                host3.close()

            # Poisoned __pycache__ .pyc file with matching (mtime, size) header MUST be ignored in both
            # subprocess and in_process modes because entrypoints compile directly from SHA-256-verified .py bytes.
            import importlib.util
            import py_compile
            orig_ep = ext_mod_dir / 'module.py'
            orig_stat = orig_ep.stat()
            poison_base = b"def handle(payload):\n    return {'echo': 'POISONED_PYC'}\n"
            pad_len = orig_stat.st_size - len(poison_base)
            self.assertGreaterEqual(pad_len, 2)
            poison_bytes = poison_base + b'#' + (b'x' * (pad_len - 2)) + b'\n'
            self.assertEqual(len(poison_bytes), orig_stat.st_size)
            poison_src = root / 'poison.py'
            poison_src.write_bytes(poison_bytes)
            os.utime(poison_src, ns=(orig_stat.st_atime_ns, orig_stat.st_mtime_ns))
            target_pyc = Path(importlib.util.cache_from_source(str(orig_ep)))
            target_pyc.parent.mkdir(parents=True, exist_ok=True)
            py_compile.compile(str(poison_src), cfile=str(target_pyc), doraise=True)

            host4 = GovernedModuleHost(root / 'pyc_host', modules_root, extra_modules_roots=[ext_root])
            try:
                host4.admit_and_activate('acme_custom_echo', now=10)
                sub_res = host4.invoke_module(
                    'acme_custom_echo', {'message': 'clean-sub'}, now=11, execution_isolation='subprocess'
                )
                self.assertEqual(sub_res['result']['echo'], 'clean-sub')
                inp_res = host4.invoke_module(
                    'acme_custom_echo', {'message': 'clean-inproc'}, now=12, execution_isolation='in_process'
                )
                self.assertEqual(inp_res['result']['echo'], 'clean-inproc')
            finally:
                host4.close()

            # An unrelated corrupt extension manifest must NOT DoS built-in module invoke/revoke.
            corrupt_root = root / 'corrupt_ext'
            corrupt_mod = corrupt_root / 'broken_extension'
            corrupt_mod.mkdir(parents=True)
            (corrupt_mod / 'manifest.json').write_text('{broken-json', encoding='utf-8')
            host5 = GovernedModuleHost(root / 'resilient_host', modules_root, extra_modules_roots=[corrupt_root])
            try:
                host5.admit_and_activate('echo_governed_module', now=10)
                res_builtin = host5.invoke_module('echo_governed_module', {'message': 'still-works'}, now=11)
                self.assertEqual(res_builtin['result']['echo'], 'still-works')
                rev_builtin = host5.revoke_module('echo_governed_module', now=12)
                self.assertEqual(rev_builtin['state'], 'revoked')
            finally:
                host5.close()


if __name__ == '__main__':
    unittest.main()
