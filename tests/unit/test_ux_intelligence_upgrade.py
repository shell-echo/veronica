"""Unit & end-to-end tests for P0+P1 UX & Intelligence Upgrade (sandbox env, date/playbooks, soft-landing, plan reconciliation, outputs auto-harvest)."""

from __future__ import annotations

import base64
from dataclasses import replace
import json
import os
from pathlib import Path
import shlex
import tempfile
import unittest

from veronica.adapters.llm_provider_boundary import (
    DEFAULT_LLM_MAX_RESPONSE_BYTES,
    DEFAULT_LLM_MAX_STREAM_BYTES,
    DEFAULT_TOOL_ARGS_MAX_BYTES,
    DeterministicStubLlmAdapter,
    LlmCompletionRequest,
    LlmMessage,
    LlmProviderError,
    LlmToolCall,
    LlmToolDefinition,
    OpenAICompatibleHttpAdapter,
    ToolCallChunkAggregator,
    _build_normalized_response,
    strict_parse_json_object,
)
from veronica.adapters.sandbox_boundary import (
    MAX_EXEC_COMMAND_BYTES,
    ShellEchoSandboxAdapter,
    UnconfiguredSandboxAdapter,
)
from veronica.adapters.sandbox_file_worker import operate
from veronica.agent_tool_loop import _reconcile_plan_on_clean_completion
from veronica.sandbox_service import (
    SANDBOX_VENV_DIR,
    SANDBOX_WRITABLE_TMP_DIR,
    SANDBOX_WRITABLE_TMP_EXPORTS,
    _SANDBOX_ENV_PROBE_SCRIPT,
    build_autonomous_execution_guidance,
    format_sandbox_environment_summary,
    wrap_sandbox_python_with_tmp_env,
    wrap_sandbox_shell_command_with_tmp_env,
)
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class TestSandboxTmpEnvAndIntrospection(unittest.TestCase):
    def test_shell_wrapper_exports_all_writable_tmp_and_cache_vars_idempotently(self) -> None:
        wrapped = wrap_sandbox_shell_command_with_tmp_env('pip install openpyxl')
        self.assertIn('mkdir -p /mnt/user-data/.tmp', wrapped)
        for key, val in SANDBOX_WRITABLE_TMP_EXPORTS:
            self.assertIn(f'{key}={val}', wrapped)
        self.assertTrue(wrapped.endswith('pip install openpyxl'))
        # Idempotent
        self.assertEqual(wrap_sandbox_shell_command_with_tmp_env(wrapped), wrapped)
        # Near-limit command is left unmodified rather than failing size validation
        huge = 'echo ' + ('a' * (MAX_EXEC_COMMAND_BYTES - 16))
        self.assertEqual(wrap_sandbox_shell_command_with_tmp_env(huge), huge)
        # Empty / whitespace passes through safely
        self.assertEqual(wrap_sandbox_shell_command_with_tmp_env(''), '')

    def test_python_wrapper_preserves_future_imports_and_docstrings_and_compiles(self) -> None:
        src = (
            '#!/usr/bin/env python3\n'
            '"""Module docstring."""\n'
            'from __future__ import annotations\n'
            'import tempfile\n'
            'x: int = 1\n'
        )
        wrapped = wrap_sandbox_python_with_tmp_env(src)
        self.assertIn(SANDBOX_WRITABLE_TMP_DIR, wrapped)
        # Must compile cleanly without SyntaxError from __future__ ordering
        compile(wrapped, '<sandbox_python>', 'exec')
        self.assertLess(
            wrapped.index('from __future__ import annotations'),
            wrapped.index("import os as _v_os, tempfile as _v_tf"),
        )
        # Idempotent
        self.assertEqual(wrap_sandbox_python_with_tmp_env(wrapped), wrapped)

        # Multi-line docstring + __future__
        src_multi = '"""\nline 1\nline 2\n"""\nfrom __future__ import annotations\nprint(1)\n'
        wrapped_multi = wrap_sandbox_python_with_tmp_env(src_multi)
        compile(wrapped_multi, '<sandbox_python_multi>', 'exec')
        self.assertLess(
            wrapped_multi.index('from __future__ import annotations'),
            wrapped_multi.index("import os as _v_os, tempfile as _v_tf"),
        )

        # Parenthesized multi-line __future__, raw/single-quote docstrings, and no trailing newline
        edge_cases = [
            'from __future__ import (\n    annotations,\n)\nprint(1)\n',
            'r"""raw doc"""\nfrom __future__ import annotations\nprint(1)\n',
            '"single-line doc"\nfrom __future__ import annotations\nprint(1)\n',
            'from __future__ import annotations',
        ]
        for idx, edge in enumerate(edge_cases):
            wrapped_edge = wrap_sandbox_python_with_tmp_env(edge)
            compile(wrapped_edge, f'<sandbox_python_edge_{idx}>', 'exec')
            self.assertIn(SANDBOX_WRITABLE_TMP_DIR, wrapped_edge)

        # Syntactically invalid user code is preserved untouched so line numbers remain accurate
        invalid_src = 'def broken(:\n    pass\n'
        self.assertEqual(wrap_sandbox_python_with_tmp_env(invalid_src), invalid_src)

    def test_environment_probe_summary_is_cached_and_evicted_on_destroy(self) -> None:
        probe_calls = []

        class _ProbeSandbox(UnconfiguredSandboxAdapter):
            def provider_name(self):
                return 'probe-stub'

            def is_configured(self):
                return True

            def list_capabilities(self):
                return [{'id': 'coding', 'enabled': True}]

            def create_workspace(self, ws_id, caps, **kw):
                return {'id': ws_id, 'slots': [], 'generation': 1}

            def inspect_workspace(self, ws_id):
                return {'id': ws_id, 'slots': [], 'generation': 1}

            def destroy_workspace(self, ws_id, **kw):
                return {'workspace_id': ws_id, 'destroyed': True}

            def exec_in_workspace(self, ws_id, command, **kw):
                probe_calls.append(command)
                payload = {
                    'python': '3.12.7',
                    'node': 'v22.11.0',
                    'installed': ['openpyxl', 'pandas', 'matplotlib'],
                    'chromium': False,
                    'tmp_dir': '/mnt/user-data/.tmp',
                    'free_mb': 10240,
                    'egress_proxy': True,
                }
                return {'capability': 'coding', 'result': {'exit_code': 0, 'stdout': json.dumps(payload), 'stderr': ''}}

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), sandbox_provider=_ProbeSandbox())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-env', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 10000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-env', 'grant_id': 'g-env'})
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-env')

            s1 = rt._probe_sandbox_environment_summary('acme', 'alice', 'acme', 's-env')
            s2 = rt._probe_sandbox_environment_summary('acme', 'alice', 'acme', 's-env')
            self.assertIsNotNone(s1)
            self.assertEqual(s1, s2)
            self.assertEqual(len(probe_calls), 1)
            self.assertIn('Python 3.12.7', s1 or '')
            self.assertIn('openpyxl, pandas, matplotlib', s1 or '')
            self.assertIn('/mnt/user-data/.tmp', s1 or '')
            self.assertIn('do NOT waste steps installing Playwright', s1 or '')

            # Destroy evicts cache AND transitions binding to `revoked`; probe must NOT run or reactivate a revoked binding
            rt.destroy_session_sandbox('acme', 'alice', 'acme', 's-env')
            self.assertIsNone(rt._probe_sandbox_environment_summary('acme', 'alice', 'acme', 's-env'))
            self.assertEqual(len(probe_calls), 1)

            # Explicit re-provision establishes a fresh active binding and refreshes probe
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-env', {'reset': True})
            s3 = rt._probe_sandbox_environment_summary('acme', 'alice', 'acme', 's-env')
            self.assertEqual(len(probe_calls), 2)
            self.assertEqual(s3, s1)

    def test_format_summary_and_playbooks_cover_all_three_workflows(self) -> None:
        summary = format_sandbox_environment_summary({
            'python': '3.14.0',
            'node': '',
            'installed': [],
            'venv_path': '/mnt/user-data/.venv',
            'venv_installed': ['openpyxl', 'PIL'],
            'chromium': True,
            'tmp_dir': '/mnt/user-data/.tmp',
            'free_mb': 512,
            'egress_proxy': False,
        })
        self.assertEqual(SANDBOX_VENV_DIR, '/mnt/user-data/.venv')
        self.assertIn('stdlib only', summary)
        self.assertIn('Sandbox venv (/mnt/user-data/.venv) libs: openpyxl, Pillow', summary)
        self.assertIn('no HTTP_PROXY env', summary)
        self.assertIn('~512 MB free', summary)
        self.assertIn('Chromium present', summary)

        playbooks = build_autonomous_execution_guidance(sandbox_enabled=True, planner_enabled=True)
        self.assertIn('Data Analysis, Spreadsheets & Charts', playbooks)
        self.assertIn('/mnt/user-data/.venv', playbooks)
        self.assertIn('pip install matplotlib` OR `pip install pandas', playbooks)
        self.assertIn('NEVER retry a failed `pip install <pkg>` more than once', playbooks)
        self.assertIn('standalone SVG charts', playbooks)
        self.assertIn('Pillow PNG charts', playbooks)
        self.assertIn('openpyxl', playbooks)
        self.assertIn('Interactive Web Prototypes', playbooks)
        self.assertIn('PingFang SC', playbooks)
        self.assertIn('Microsoft YaHei', playbooks)
        self.assertIn('Google Fonts', playbooks)
        self.assertIn('localStorage', playbooks)
        self.assertIn('Deep Research & Reports', playbooks)
        self.assertIn('present_files', playbooks)
        self.assertIn('update_plan', playbooks)
        self.assertEqual(build_autonomous_execution_guidance(sandbox_enabled=False, planner_enabled=False), '')

    def test_alpine_musl_probe_and_summary_surface_chart_fallback_guidance(self) -> None:
        import subprocess
        import sys

        # Probe script must compile and execute cleanly, returning os/libc keys
        compile(_SANDBOX_ENV_PROBE_SCRIPT, '<sandbox_env_probe>', 'exec')
        proc = subprocess.run(
            [sys.executable, '-c', _SANDBOX_ENV_PROBE_SCRIPT],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        parsed = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertIn('os', parsed)
        self.assertIn('libc', parsed)
        self.assertIsInstance(parsed['os'], str)
        self.assertIsInstance(parsed['libc'], str)

        alpine_summary = format_sandbox_environment_summary({
            'python': '3.12.7',
            'node': 'v22.11.0',
            'os': 'alpine-3.20.3',
            'libc': 'musl',
            'installed': [],
            'chromium': False,
            'tmp_dir': '/mnt/user-data/.tmp',
            'free_mb': 2048,
            'egress_proxy': True,
        })
        self.assertIn('OS: alpine-3.20.3 (musl)', alpine_summary)
        self.assertIn('Alpine/musl Packaging Constraint', alpine_summary)
        self.assertIn('/mnt/user-data/.venv', alpine_summary)
        self.assertIn('Do NOT attempt `pip install matplotlib` OR `pip install pandas`', alpine_summary)
        self.assertIn('standalone SVG charts', alpine_summary)
        self.assertIn('Pillow PNG charts', alpine_summary)
        self.assertIn('native openpyxl embedded charts', alpine_summary)
        self.assertIn('numpy', alpine_summary)

        # Exercise the probe script's actual Alpine /etc/alpine-release, usr-merged musl, and primary/fallback venv branches
        import io
        from unittest import mock

        def _run_probe_with_mocks(*, existing_paths, files, globs, libc_ver_ret=('', ''), existing_dirs=()):
            out_buf = io.StringIO()
            real_open = open
            real_isdir = os.path.isdir

            def _fake_open(path, *args, **kwargs):
                if path in files:
                    return io.StringIO(files[path])
                return real_open(path, *args, **kwargs)

            def _fake_isdir(path):
                if path in ('/mnt/user-data/.venv', '/mnt/user-data/workspace/.venv'):
                    return path in existing_dirs
                return real_isdir(path)

            with (
                mock.patch('os.path.exists', side_effect=lambda p: p in existing_paths),
                mock.patch('os.path.isdir', side_effect=_fake_isdir),
                mock.patch('builtins.open', side_effect=_fake_open),
                mock.patch('glob.glob', side_effect=lambda pat: globs.get(pat, [])),
                mock.patch('platform.libc_ver', return_value=libc_ver_ret),
                mock.patch('sys.stdout', out_buf),
            ):
                exec(compile(_SANDBOX_ENV_PROBE_SCRIPT, '<sandbox_env_probe>', 'exec'), {})
            return json.loads(out_buf.getvalue().strip().splitlines()[-1])

        alpine_probe = _run_probe_with_mocks(
            existing_paths={'/etc/alpine-release'},
            files={'/etc/alpine-release': '3.20.3\n'},
            globs={},
            existing_dirs={'/mnt/user-data/.venv', '/mnt/user-data/workspace/.venv'},
        )
        self.assertEqual(alpine_probe['os'], 'alpine-3.20.3')
        self.assertEqual(alpine_probe['libc'], 'musl')
        # Primary /mnt/user-data/.venv takes precedence over legacy workspace/.venv
        self.assertEqual(alpine_probe['venv_path'], '/mnt/user-data/.venv')

        legacy_venv_probe = _run_probe_with_mocks(
            existing_paths=set(),
            files={},
            globs={},
            existing_dirs={'/mnt/user-data/workspace/.venv'},
        )
        # Secondary fallback to /mnt/user-data/workspace/.venv still works when present
        self.assertEqual(legacy_venv_probe['venv_path'], '/mnt/user-data/workspace/.venv')

        usr_musl_probe = _run_probe_with_mocks(
            existing_paths={'/etc/os-release'},
            files={'/etc/os-release': 'NAME="Custom"\nID="chimera"\n'},
            globs={'/usr/lib/ld-musl-*.so*': ['/usr/lib/ld-musl-aarch64.so.1']},
        )
        self.assertEqual(usr_musl_probe['os'], 'chimera')
        self.assertEqual(usr_musl_probe['libc'], 'musl')

        # glibc container should show OS/libc without the Alpine/musl constraint block
        debian_summary = format_sandbox_environment_summary({
            'python': '3.12.7',
            'node': 'v22.11.0',
            'os': 'debian',
            'libc': 'glibc',
            'installed': ['openpyxl', 'matplotlib'],
            'chromium': False,
            'tmp_dir': '/mnt/user-data/.tmp',
            'free_mb': 2048,
            'egress_proxy': True,
        })
        self.assertIn('OS: debian (glibc)', debian_summary)
        self.assertNotIn('Alpine/musl Packaging Constraint', debian_summary)


class TestAuthoritativeDateSoftLandingAndPlanReconcile(unittest.TestCase):
    def test_runtime_date_context_is_always_emitted_even_without_client_timezone(self) -> None:
        ctx_default = MultiTenantPlatformRuntime._build_runtime_date_context({})
        self.assertIn('Runtime Clock Context', ctx_default)
        self.assertIn('Authoritative current date and time', ctx_default)
        ctx_sh = MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 'Asia/Shanghai'})
        self.assertIn('Asia/Shanghai', ctx_sh)
        with self.assertRaises(ValueError):
            MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': None})  # type: ignore[dict-item]
        with self.assertRaises(ValueError):
            MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': ''})
        with self.assertRaises(ValueError):
            MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 123})  # type: ignore[dict-item]
        with self.assertRaises(ValueError):
            MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': True})  # type: ignore[dict-item]
        with self.assertRaises(ValueError):
            MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 'Not/AZone'})
        with self.assertRaises(ValueError):
            MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': '../UTC'})

    def test_turn_runtime_context_avoids_unsolicited_prompt_bloat_on_minimal_headless_turns(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            rt = MultiTenantPlatformRuntime(
                Path(tmpdir) / 'rt',
                llm_provider=DeterministicStubLlmAdapter(),
            )
            self.addCleanup(rt.close)
            self.assertIsNone(
                rt._build_turn_runtime_context(
                    'acme', 'alice', 'acme', 's1', {},
                    sandbox_enabled=False,
                    planner_enabled=False,
                )
            )
            with self.assertRaises(ValueError):
                rt._build_turn_runtime_context(
                    'acme', 'alice', 'acme', 's1', {'client_timezone': None},
                    sandbox_enabled=False,
                    planner_enabled=False,
                )
            ctx_tz = rt._build_turn_runtime_context(
                'acme', 'alice', 'acme', 's1', {'client_timezone': 'Asia/Shanghai'},
                sandbox_enabled=False,
                planner_enabled=False,
            )
            self.assertIsNotNone(ctx_tz)
            self.assertIn('Runtime Clock Context', ctx_tz or '')
            ctx_web = rt._build_turn_runtime_context(
                'acme', 'alice', 'acme', 's1', {'enable_web_search': True},
                sandbox_enabled=False,
                planner_enabled=False,
            )
            self.assertIsNotNone(ctx_web)
            self.assertIn('Runtime Clock Context', ctx_web or '')
            ctx_plan = rt._build_turn_runtime_context(
                'acme', 'alice', 'acme', 's1', {},
                sandbox_enabled=False,
                planner_enabled=True,
            )
            self.assertIsNotNone(ctx_plan)
            self.assertIn('Runtime Clock Context', ctx_plan or '')

    def test_reconcile_plan_marks_pending_and_in_progress_done_preserving_blocked_and_skipped(self) -> None:
        plan = {
            'goal': 'Research Agent Frameworks',
            'steps': [
                {'id': 's1', 'title': 'Collect data', 'status': 'done'},
                {'id': 's2', 'title': 'Write report', 'status': 'in_progress'},
                {'id': 's3', 'title': 'Publish', 'status': 'pending'},
                {'id': 's4', 'title': 'Skipped fallback', 'status': 'skipped'},
                {'id': 's5', 'title': 'Blocked check', 'status': 'blocked'},
            ],
        }
        entries = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c-plan', 'name': 'update_plan', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'c-plan', 'content': json.dumps({'ok': True, 'plan': plan})},
            {'role': 'assistant', 'content': 'All done.'},
        ]
        reconciled = _reconcile_plan_on_clean_completion(
            entries, plan, asked_clarification=False, turn_status='completed'
        )
        self.assertIsNotNone(reconciled)
        statuses = [s['status'] for s in reconciled['steps']]  # type: ignore[index]
        self.assertEqual(statuses, ['done', 'done', 'done', 'skipped', 'blocked'])
        self.assertTrue(reconciled['reconciled'])  # type: ignore[index]
        # Persisted tool entry content updated in-place
        persisted = json.loads(entries[1]['content'])
        self.assertEqual([s['status'] for s in persisted['plan']['steps']], ['done', 'done', 'done', 'skipped', 'blocked'])

        # Clarification pause or partial turn MUST NOT auto-reconcile
        entries2 = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c-plan', 'name': 'update_plan', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'c-plan', 'content': json.dumps({'ok': True, 'plan': plan})},
        ]
        self.assertIsNone(
            _reconcile_plan_on_clean_completion(entries2, plan, asked_clarification=True, turn_status='completed')
        )
        self.assertIsNone(
            _reconcile_plan_on_clean_completion(entries2, plan, asked_clarification=False, turn_status='partial')
        )

    def test_soft_landing_nudge_fires_at_remaining_two_steps_in_streaming_and_sync(self) -> None:
        observed_prompts: list[tuple[int, str, bool]] = []

        class _StepBudgetLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'soft-landing-stub'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                observed_prompts.append((self.calls, last_msg, bool(req.tools)))
                # Keep calling sandbox_exec until soft-landing nudge arrives, then finish cleanly
                if 'Tool budget soft-landing' not in last_msg and req.tools:
                    tc = LlmToolCall(
                        call_id=f'tc-{self.calls}',
                        name='sandbox_exec',
                        arguments_json=json.dumps({'command': f'echo step-{self.calls}'}),
                    )
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='soft-landing-stub',
                        prompt_tokens=20,
                        completion_tokens=10,
                        total_tokens=30,
                        tool_calls=(tc,),
                    )
                return _build_normalized_response(
                    content='Final wrapped summary.',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='soft-landing-stub',
                    prompt_tokens=20,
                    completion_tokens=15,
                    total_tokens=35,
                )

        with tempfile.TemporaryDirectory() as tmp:
            llm = _StepBudgetLlm()
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=llm)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-sl', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-sl', 'grant_id': 'g-sl'})

            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                td = LlmToolDefinition(
                    name='sandbox_exec',
                    description='run',
                    parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
                )
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-sl',
                    work_order_id='wo-sl',
                    model='m',
                    user_message='Do multi-step work',
                    max_steps=6,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=lambda name, args: {'ok': True, 'exit_code': 0, 'stdout': f"ran:{args.get('command')}"},
                ))
            self.assertTrue(any(ev.event_type == 'agent_end' for ev in events))
            self.assertTrue(any('Tool budget soft-landing' in msg for _, msg, _ in observed_prompts))


class TestAutoHarvestOutputsAndPlanEndToEnd(unittest.TestCase):
    def test_outputs_written_without_present_files_are_auto_harvested_and_plan_reconciled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb_root = root / 'sandbox'
            (sb_root / 'workspace').mkdir(parents=True)
            (sb_root / 'outputs').mkdir(parents=True)

            sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

            def fake_exec(ws_id, command, **kw):
                tokens = shlex.split(command)
                # Internal file_op / artifact_delivery snapshot uses sandbox_file_worker base64 JSON arg
                if len(tokens) >= 4 and tokens[0] == 'python3' and tokens[1] in ('-c', '-B'):
                    try:
                        req = json.loads(base64.b64decode(tokens[-1]))
                        if isinstance(req, dict) and 'operation' in req:
                            return {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, sb_root)), 'stderr': ''}}
                    except Exception:
                        pass
                    # Environment probe check
                    if 'importlib.util' in command:
                        return {'result': {'exit_code': 0, 'stdout': json.dumps({
                            'python': '3.14.8', 'node': 'v26.0.0', 'installed': ['openpyxl'],
                            'chromium': False, 'tmp_dir': '/mnt/user-data/.tmp', 'free_mb': 8192, 'egress_proxy': False,
                        }), 'stderr': ''}}
                # Simulated user command writes an HTML report AND a hidden temp file under /outputs
                if 'write-report' in command:
                    (sb_root / 'outputs' / 'analysis.html').write_text(
                        '<!doctype html><html><body><h1>2026 Report</h1></body></html>', encoding='utf-8'
                    )
                    (sb_root / 'outputs' / '.scratch.tmp').write_text('ignore me', encoding='utf-8')
                    return {'result': {'exit_code': 0, 'stdout': 'wrote analysis.html\n', 'stderr': ''}}
                return {'result': {'exit_code': 0, 'stdout': 'ok\n', 'stderr': ''}}

            def fake_list_files(ws_id, *, path='/mnt/user-data/workspace'):
                rel = path.replace('/mnt/user-data/', '').strip('/')
                target = sb_root / rel
                entries = []
                if target.is_dir():
                    for p in sorted(target.iterdir()):
                        entries.append({
                            'name': p.name,
                            'path': f'/mnt/user-data/{rel}/{p.name}',
                            'is_dir': p.is_dir(),
                            'size': p.stat().st_size if p.is_file() else 0,
                        })
                return {'path': path, 'exists': target.exists(), 'is_dir': target.is_dir(), 'entries': entries, 'truncated': False}

            sb.exec_in_workspace = fake_exec  # type: ignore[method-assign]
            sb.list_workspace_files = fake_list_files  # type: ignore[method-assign]
            sb.list_capabilities = lambda: [{'id': 'coding', 'enabled': True}]  # type: ignore[method-assign]

            class _ForgotPresentLlm:
                def __init__(self) -> None:
                    self.step = 0

                def provider_name(self) -> str:
                    return 'forgot-present-stub'

                def complete(self, req):
                    self.step += 1
                    if self.step == 1:
                        # Create plan with pending steps
                        tc = LlmToolCall(
                            call_id='c-plan',
                            name='update_plan',
                            arguments_json=json.dumps({
                                'goal': 'Generate HTML report',
                                'steps': [
                                    {'id': 's1', 'title': 'Write HTML report', 'status': 'in_progress'},
                                    {'id': 's2', 'title': 'Deliver report', 'status': 'pending'},
                                ],
                            }),
                        )
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='forgot-present-stub', prompt_tokens=20, completion_tokens=10, total_tokens=30,
                            tool_calls=(tc,),
                        )
                    if self.step == 2:
                        # Write file via sandbox_exec but intentionally NEVER call present_files or update_plan again
                        tc = LlmToolCall(
                            call_id='c-exec',
                            name='sandbox_exec',
                            arguments_json=json.dumps({'command': 'echo write-report'}),
                        )
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='forgot-present-stub', prompt_tokens=25, completion_tokens=10, total_tokens=35,
                            tool_calls=(tc,),
                        )
                    return _build_normalized_response(
                        content='Done! Generated analysis.html under /mnt/user-data/outputs/.',
                        finish_reason='stop', model=req.model,
                        provider_id='forgot-present-stub', prompt_tokens=30, completion_tokens=15, total_tokens=45,
                    )

            rt = MultiTenantPlatformRuntime(root / 'runtime', llm_provider=_ForgotPresentLlm(), sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-ah', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-ah', 'grant_id': 'g-ah'})

            # Run streaming turn (exact path used by Veronica Studio UI)
            first_chunk, rest_iter = rt.open_agent_session_turn_stream('acme', 'alice', 'acme', 's-ah', {
                'work_order_id': 'wo-ah',
                'model': 'm',
                'message': 'Generate an HTML report',
                'enable_sandbox_tools': True,
                'enable_planner': True,
                'max_steps': 8,
            })
            chunks = [first_chunk, *list(rest_iter)]
            raw_sse = b''.join(chunks).decode('utf-8')
            self.assertIn('event: artifact_published', raw_sse)
            self.assertIn('event: artifact_status_changed', raw_sse)
            self.assertIn('analysis.html', raw_sse)
            self.assertNotIn('.scratch.tmp', raw_sse)

            # Verify branch deliverables catalog contains analysis.html (and NOT .scratch.tmp)
            catalog = rt.session_artifacts('acme', 'alice', 'acme', 's-ah')
            filenames = [a['filename'] for a in catalog['artifacts']]
            self.assertEqual(filenames, ['analysis.html'])
            self.assertEqual(catalog['artifacts'][0]['status'], 'available')

            # Verify plan steps were auto-reconciled to 'done' in persisted branch state
            plan_state = rt.get_agent_session_plan('acme', 'alice', 'acme', 's-ah')
            self.assertIsNotNone(plan_state['plan'])
            self.assertEqual([s['status'] for s in plan_state['plan']['steps']], ['done', 'done'])

    def test_auto_harvest_recovers_after_rejected_present_files_and_scans_nested_subdir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb_root = root / 'sandbox'
            (sb_root / 'workspace').mkdir(parents=True)
            (sb_root / 'outputs').mkdir(parents=True)

            sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

            def fake_exec(ws_id, command, **kw):
                tokens = shlex.split(command)
                if len(tokens) >= 4 and tokens[0] == 'python3' and tokens[1] in ('-c', '-B'):
                    try:
                        req = json.loads(base64.b64decode(tokens[-1]))
                        if isinstance(req, dict) and 'operation' in req:
                            return {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, sb_root)), 'stderr': ''}}
                    except Exception:
                        pass
                if 'create-late-files' in command:
                    (sb_root / 'outputs' / 'late_report.html').write_text(
                        '<!doctype html><html><body>Late Report</body></html>', encoding='utf-8'
                    )
                    (sb_root / 'outputs' / 'charts').mkdir(parents=True, exist_ok=True)
                    (sb_root / 'outputs' / 'charts' / 'summary.md').write_text(
                        '# Chart Summary\n\nAll figures verified.\n', encoding='utf-8'
                    )
                    return {'result': {'exit_code': 0, 'stdout': 'created\n', 'stderr': ''}}
                return {'result': {'exit_code': 0, 'stdout': 'ok\n', 'stderr': ''}}

            def fake_list_files(ws_id, *, path='/mnt/user-data/workspace'):
                rel = path.replace('/mnt/user-data/', '').strip('/')
                target = sb_root / rel
                entries = []
                if target.is_dir():
                    for p in sorted(target.iterdir()):
                        entries.append({
                            'name': p.name,
                            'path': f'/mnt/user-data/{rel}/{p.name}',
                            'is_dir': p.is_dir(),
                            'size': p.stat().st_size if p.is_file() else 0,
                        })
                return {'path': path, 'exists': target.exists(), 'is_dir': target.is_dir(), 'entries': entries, 'truncated': False}

            sb.exec_in_workspace = fake_exec  # type: ignore[method-assign]
            sb.list_workspace_files = fake_list_files  # type: ignore[method-assign]
            sb.list_capabilities = lambda: [{'id': 'coding', 'enabled': True}]  # type: ignore[method-assign]

            class _PrematurePresentLlm:
                def __init__(self) -> None:
                    self.step = 0

                def provider_name(self) -> str:
                    return 'premature-present-stub'

                def complete(self, req):
                    self.step += 1
                    if self.step == 1:
                        # Premature present_files BEFORE the file exists (gets rejected)
                        tc = LlmToolCall(
                            call_id='c-premature',
                            name='present_files',
                            arguments_json=json.dumps({'files': [{'path': '/mnt/user-data/outputs/late_report.html'}]}),
                        )
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='premature-present-stub', prompt_tokens=15, completion_tokens=10, total_tokens=25,
                            tool_calls=(tc,),
                        )
                    if self.step == 2:
                        # Now actually create late_report.html and nested charts/summary.md, without re-calling present_files
                        tc = LlmToolCall(
                            call_id='c-exec2',
                            name='sandbox_exec',
                            arguments_json=json.dumps({'command': 'echo create-late-files'}),
                        )
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='premature-present-stub', prompt_tokens=20, completion_tokens=10, total_tokens=30,
                            tool_calls=(tc,),
                        )
                    return _build_normalized_response(
                        content='Created late_report.html and charts/summary.md.',
                        finish_reason='stop', model=req.model,
                        provider_id='premature-present-stub', prompt_tokens=20, completion_tokens=10, total_tokens=30,
                    )

            rt = MultiTenantPlatformRuntime(root / 'runtime', llm_provider=_PrematurePresentLlm(), sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-ah2', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-ah2', 'grant_id': 'g-ah2'})

            first_chunk, rest_iter = rt.open_agent_session_turn_stream('acme', 'alice', 'acme', 's-ah2', {
                'work_order_id': 'wo-ah2',
                'model': 'm',
                'message': 'Generate report and chart notes',
                'enable_sandbox_tools': True,
                'enable_planner': False,
                'max_steps': 6,
            })
            _ = b''.join([first_chunk, *list(rest_iter)])
            catalog = rt.session_artifacts('acme', 'alice', 'acme', 's-ah2')
            filenames = sorted(a['filename'] for a in catalog['artifacts'] if a['status'] == 'available')
            self.assertEqual(filenames, ['late_report.html', 'summary.md'])


class TestLlmStreamingWireByteBudget(unittest.TestCase):
    def _run_sse_server(self, chunk_generator):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                if length > 0:
                    _ = self.rfile.read(length)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Connection', 'close')
                self.end_headers()
                try:
                    for raw_chunk in chunk_generator():
                        self.wfile.write(raw_chunk)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

        srv = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        return srv, t

    def test_sse_stream_exceeding_2mib_wire_bytes_succeeds_for_compact_decoded_payload(self) -> None:
        self.assertEqual(DEFAULT_LLM_MAX_RESPONSE_BYTES, 2 * 1024 * 1024)
        self.assertEqual(DEFAULT_LLM_MAX_STREAM_BYTES, 16 * 1024 * 1024)

        # Simulate ~7,800 DeepSeek/OpenAI SSE token events (~340 B wire envelope each => ~2.65 MiB wire, ~23 KB decoded)
        token_count = 7800
        token_text = '<b>'  # 3 bytes per token => 23.4 KB decoded payload
        envelope = (
            'data: {"id":"chatcmpl-0123456789abcdef0123456789abcdef","object":"chat.completion.chunk",'
            '"created":1774800000,"model":"deepseek-chat","system_fingerprint":"fp_veronica_stream_test_0123456789",'
            '"choices":[{"index":0,"delta":{"content":"' + token_text + '"},"logprobs":null,"finish_reason":null}]}\n\n'
        ).encode('utf-8')
        total_wire = len(envelope) * token_count
        self.assertGreater(total_wire, DEFAULT_LLM_MAX_RESPONSE_BYTES)
        self.assertLess(total_wire, DEFAULT_LLM_MAX_STREAM_BYTES)

        finish_ev = (
            b'data: {"id":"chatcmpl-end","object":"chat.completion.chunk","created":1774800001,'
            b'"model":"deepseek-chat","choices":[{"index":0,"delta":{},"finish_reason":"stop"}],'
            b'"usage":{"prompt_tokens":100,"completion_tokens":7800,"total_tokens":7900}}\n\n'
            b'data: [DONE]\n\n'
        )

        def _gen():
            batch = envelope * 100
            for _ in range(token_count // 100):
                yield batch
            yield finish_ev

        srv, thread = self._run_sse_server(_gen)
        try:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv.server_address[1]}/v1',
                api_key='test-key',
                timeout_seconds=15.0,
            )
            req = LlmCompletionRequest(model='deepseek-chat', messages=(LlmMessage(role='user', content='build app'),))
            events = list(adapter.stream(req))
            completed = [ev for ev in events if ev.event_type == 'completed']
            self.assertEqual(len(completed), 1)
            self.assertEqual(len(completed[0].content), len(token_text) * token_count)
            self.assertEqual(completed[0].finish_reason, 'stop')
            self.assertIsNotNone(completed[0].usage)
            self.assertEqual(completed[0].usage.completion_tokens, 7800)  # type: ignore[union-attr]
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)

    def test_explicit_small_max_response_bytes_still_caps_streaming_and_16mib_default_fails_closed(self) -> None:
        # 1. Invalid max_stream_bytes rejected at construction
        for bad in (0, -1, True, '1024'):
            with self.assertRaisesRegex(ValueError, 'llm-provider-invalid-max-stream-bytes'):
                OpenAICompatibleHttpAdapter(
                    base_url='http://127.0.0.1:9999/v1',
                    api_key='test-key',
                    max_stream_bytes=bad,  # type: ignore[arg-type]
                )

        # 2. Explicit small max_response_bytes=128 without max_stream_bytes caps streaming fail-closed
        small_ev = (
            b'data: {"id":"c1","model":"m","choices":[{"index":0,"delta":{"content":"'
            + (b'a' * 200)
            + b'"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n'
        )
        srv1, t1 = self._run_sse_server(lambda: iter([small_ev]))
        try:
            adapter_small = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv1.server_address[1]}/v1',
                api_key='test-key',
                max_response_bytes=128,
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
                list(adapter_small.stream(req))
        finally:
            srv1.shutdown()
            srv1.server_close()
            t1.join(timeout=2)

        # 3. Decoded payload cap (max_response_bytes) is enforced even when max_stream_bytes is larger
        dense_ev = (
            b'data: {"id":"c2","model":"m","choices":[{"index":0,"delta":{"content":"'
            + (b'x' * 600)
            + b'"},"finish_reason":null}]}\n\n'
        )
        srv2, t2 = self._run_sse_server(lambda: iter([dense_ev, dense_ev, b'data: [DONE]\n\n']))
        try:
            adapter_decoded_cap = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv2.server_address[1]}/v1',
                api_key='test-key',
                max_response_bytes=1024,
                max_stream_bytes=65536,
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
                list(adapter_decoded_cap.stream(req))
        finally:
            srv2.shutdown()
            srv2.server_close()
            t2.join(timeout=2)

        # 4. Raw SSE wire stream exceeding default 16 MiB cap fails closed
        comment_chunk = b': ' + (b'k' * (60 * 1024)) + b'\n\n'
        chunks_over_16m = (DEFAULT_LLM_MAX_STREAM_BYTES // len(comment_chunk)) + 4
        srv3, t3 = self._run_sse_server(lambda: (comment_chunk for _ in range(chunks_over_16m)))
        try:
            adapter_default = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv3.server_address[1]}/v1',
                api_key='test-key',
                timeout_seconds=15.0,
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
                list(adapter_default.stream(req))
        finally:
            srv3.shutdown()
            srv3.server_close()
            t3.join(timeout=2)

    def test_sse_tool_call_stream_over_2mib_wire_succeeds_and_decoded_cap_applies_to_tool_args_and_reasoning(self) -> None:
        from veronica.adapters.llm_provider_boundary import ModelCompatibility

        # 1. Tool-call SSE stream exceeding 2 MiB wire bytes (~2.5 MiB) with ~24 KB decoded JSON args succeeds
        chunk_count = 7200
        prefix_ev = (
            'data: {"id":"chatcmpl-tc-0","object":"chat.completion.chunk","created":1774800000,'
            '"model":"deepseek-chat","system_fingerprint":"fp_veronica_tc_stream_0123456789",'
            '"choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"id":"call_html_1","type":"function",'
            '"function":{"name":"sandbox_write_file","arguments":"{\\"path\\":\\"/mnt/user-data/outputs/app.html\\",\\"content\\":\\""}}]},'
            '"logprobs":null,"finish_reason":null}]}\n\n'
        ).encode('utf-8')
        body_ev = (
            'data: {"id":"chatcmpl-tc-n","object":"chat.completion.chunk","created":1774800000,'
            '"model":"deepseek-chat","system_fingerprint":"fp_veronica_tc_stream_0123456789abcdef",'
            '"choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"function":{"arguments":"<p>"}}]},'
            '"logprobs":null,"finish_reason":null}]}\n\n'
        ).encode('utf-8')
        suffix_ev = (
            b'data: {"id":"chatcmpl-tc-end","object":"chat.completion.chunk","created":1774800001,'
            b'"model":"deepseek-chat","choices":[{"index":0,"delta":{"tool_calls":[{"index":0,'
            b'"function":{"arguments":"\\"}"}}]},"finish_reason":null}]}\n\n'
            b'data: {"id":"chatcmpl-tc-fin","object":"chat.completion.chunk","created":1774800002,'
            b'"model":"deepseek-chat","choices":[{"index":0,"delta":{},"finish_reason":"tool_calls"}],'
            b'"usage":{"prompt_tokens":120,"completion_tokens":7202,"total_tokens":7322}}\n\n'
            b'data: [DONE]\n\n'
        )
        self.assertGreater(len(prefix_ev) + len(body_ev) * chunk_count + len(suffix_ev), DEFAULT_LLM_MAX_RESPONSE_BYTES)

        def _gen_tc():
            yield prefix_ev
            batch = body_ev * 100
            for _ in range(chunk_count // 100):
                yield batch
            yield suffix_ev

        srv, thread = self._run_sse_server(_gen_tc)
        try:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv.server_address[1]}/v1',
                api_key='test-key',
                timeout_seconds=15.0,
            )
            req = LlmCompletionRequest(model='deepseek-chat', messages=(LlmMessage(role='user', content='build html'),))
            events = list(adapter.stream(req))
            completed = [ev for ev in events if ev.event_type == 'completed']
            self.assertEqual(len(completed), 1)
            self.assertEqual(completed[0].finish_reason, 'tool_calls')
            self.assertEqual(len(completed[0].tool_calls), 1)
            self.assertEqual(completed[0].tool_calls[0].name, 'sandbox_write_file')
            parsed_args = json.loads(completed[0].tool_calls[0].arguments_json)
            self.assertEqual(len(parsed_args['content']), 3 * chunk_count)
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=2)

        # 2. Decoded payload cap (max_response_bytes) fails closed on reasoning_content and tool_calls.arguments
        r_ev = (
            b'data: {"id":"r1","model":"m","choices":[{"index":0,"delta":{"reasoning_content":"'
            + (b'r' * 700)
            + b'"},"finish_reason":null}]}\n\n'
        )
        srv_r, t_r = self._run_sse_server(lambda: iter([r_ev, r_ev, b'data: [DONE]\n\n']))
        try:
            adapter_r = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv_r.server_address[1]}/v1',
                api_key='test-key',
                max_response_bytes=1024,
                max_stream_bytes=65536,
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='think'),))
            compat = ModelCompatibility(capture_reasoning=True)
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
                list(adapter_r.stream(req, compat=compat))
        finally:
            srv_r.shutdown()
            srv_r.server_close()
            t_r.join(timeout=2)

        tc_cap_ev1 = (
            b'data: {"id":"t1","model":"m","choices":[{"index":0,"delta":{"tool_calls":[{"index":0,"id":"c1",'
            b'"function":{"name":"sandbox_write_file","arguments":"{\\"content\\":\\"' + (b'a' * 600) + b'"}}]},'
            b'"finish_reason":null}]}\n\n'
        )
        tc_cap_ev2 = (
            b'data: {"id":"t2","model":"m","choices":[{"index":0,"delta":{"tool_calls":[{"index":0,'
            b'"function":{"arguments":"' + (b'b' * 600) + b'\\"}"}}]},"finish_reason":null}]}\n\n'
        )
        srv_t, t_t = self._run_sse_server(lambda: iter([tc_cap_ev1, tc_cap_ev2, b'data: [DONE]\n\n']))
        try:
            adapter_t = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv_t.server_address[1]}/v1',
                api_key='test-key',
                max_response_bytes=1024,
                max_stream_bytes=65536,
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='write'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
                list(adapter_t.stream(req))
        finally:
            srv_t.shutdown()
            srv_t.server_close()
            t_t.join(timeout=2)

    def test_stream_orchestrator_recovers_from_tool_args_too_large_instead_of_aborting(self) -> None:
        from veronica.adapters.llm_provider_boundary import LlmStreamEvent, LlmUsageRecord

        seen_prompts = []

        class _OverflowThenRecoverLlm:
            def __init__(self):
                self.calls = 0

            def complete(self, req):
                raise AssertionError('stream path expected')

            def stream(self, req, *, cancel_event=None, compat=None):
                self.calls += 1
                seen_prompts.append(req.messages[-1].content)
                if self.calls == 1:
                    raise LlmProviderError('llm-provider-tool-args-too-large')
                usage = LlmUsageRecord(
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                    provider_id='overflow-recover-stub',
                    model=req.model,
                )
                yield LlmStreamEvent(
                    event_type='text_delta',
                    text_delta='Generated compactly via Python script.',
                    choice_index=0,
                    model=req.model,
                    provider_id='overflow-recover-stub',
                )
                yield LlmStreamEvent(event_type='usage', usage=usage, model=req.model, provider_id='overflow-recover-stub')
                yield LlmStreamEvent(
                    event_type='completed',
                    finish_reason='stop',
                    usage=usage,
                    response_digest='sha256:' + ('0' * 64),
                    tool_calls=(),
                    content='Generated compactly via Python script.',
                    model=req.model,
                    provider_id='overflow-recover-stub',
                )

        class _MinimalSandbox(UnconfiguredSandboxAdapter):
            def provider_name(self):
                return 'minimal-stub'

            def is_configured(self):
                return True

            def list_capabilities(self):
                return [{'id': 'coding', 'enabled': True}]

            def create_workspace(self, ws_id, caps, **kw):
                return {'id': ws_id, 'slots': [], 'generation': 1}

            def inspect_workspace(self, ws_id):
                return {'id': ws_id, 'slots': [], 'generation': 1}

            def exec_in_workspace(self, ws_id, command, **kw):
                return {'capability': 'coding', 'result': {'exit_code': 0, 'stdout': '', 'stderr': ''}}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rt = MultiTenantPlatformRuntime(root / 'runtime', llm_provider=_OverflowThenRecoverLlm(), sandbox_provider=_MinimalSandbox())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-rec', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-rec', 'grant_id': 'g-rec'})

            first_chunk, rest_iter = rt.open_agent_session_turn_stream('acme', 'alice', 'acme', 's-rec', {
                'work_order_id': 'wo-rec',
                'model': 'm',
                'message': 'Build a large single-file HTML prototype',
                'enable_sandbox_tools': True,
                'enable_planner': False,
                'max_steps': 6,
            })
            raw_sse = b''.join([first_chunk, *list(rest_iter)]).decode('utf-8')
            self.assertIn('event: tool_call_recovered', raw_sse)
            self.assertIn('tool-call-args-too-large', raw_sse)
            self.assertIn('event: agent_end', raw_sse)
            self.assertIn('"status":"completed"', raw_sse)
            self.assertNotIn('event: error', raw_sse)
            self.assertEqual(len(seen_prompts), 2)
            self.assertIn('256 KiB per-tool-call', seen_prompts[1])
            self.assertIn('sandbox_python', seen_prompts[1])

    def test_tool_args_max_bytes_default_256kib_allows_large_html_and_enforces_bounds(self) -> None:
        self.assertEqual(DEFAULT_TOOL_ARGS_MAX_BYTES, 256 * 1024)

        # 64 KiB HTML payload (would fail old 32 KiB limit) parses cleanly with default aggregator & strict parser
        html_body = '<!doctype html><html><body>' + ('<div>Sales Dashboard 行数据</div>\n' * 1600) + '</body></html>'
        raw_args = json.dumps({'path': '/mnt/user-data/outputs/app.html', 'content': html_body}, ensure_ascii=False)
        self.assertGreater(len(raw_args.encode('utf-8')), 48 * 1024)
        self.assertLess(len(raw_args.encode('utf-8')), DEFAULT_TOOL_ARGS_MAX_BYTES)

        agg = ToolCallChunkAggregator()
        agg.add_delta(slot_key=(0, 0), tool_call_id='call_html', name='sandbox_write_file', arguments_delta=raw_args)
        self.assertFalse(agg.overflow)
        tcs = agg.finalize()
        self.assertEqual(len(tcs), 1)
        parsed = strict_parse_json_object(tcs[0].arguments_json)
        self.assertEqual(parsed['path'], '/mnt/user-data/outputs/app.html')
        self.assertEqual(parsed['content'], html_body)

        # Default 256 KiB cap still fails closed when exceeded
        oversized = json.dumps({'content': 'x' * (260 * 1024)})
        agg_over = ToolCallChunkAggregator()
        agg_over.add_delta(slot_key=(0, 0), tool_call_id='call_big', name='sandbox_write_file', arguments_delta=oversized)
        self.assertTrue(agg_over.overflow)
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-tool-args-too-large'):
            agg_over.finalize()

        # Explicit smaller max_arguments_bytes remains strictly enforced
        agg_small = ToolCallChunkAggregator(max_arguments_bytes=1024)
        agg_small.add_delta(
            slot_key=(0, 0),
            tool_call_id='call_small',
            name='sandbox_write_file',
            arguments_delta=json.dumps({'content': 'y' * 2048}),
        )
        self.assertTrue(agg_small.overflow)
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-tool-args-too-large'):
            agg_small.finalize()


class TestCapAndStagnationFinalSynthesis(unittest.TestCase):
    def test_soft_landing_headroom_fires_at_remaining_three_steps(self) -> None:
        nudge_steps: list[int] = []

        class _HeadroomLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'headroom-stub'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if 'Tool budget soft-landing' in last_msg:
                    nudge_steps.append(self.calls)
                    return _build_normalized_response(
                        content='Wrapped up with headroom.',
                        finish_reason='stop',
                        model=req.model,
                        provider_id='headroom-stub',
                        prompt_tokens=20,
                        completion_tokens=10,
                        total_tokens=30,
                    )
                tc = LlmToolCall(
                    call_id=f'tc-{self.calls}',
                    name='sandbox_exec',
                    arguments_json=json.dumps({'command': f'echo s{self.calls}'}),
                )
                return _build_normalized_response(
                    content='',
                    finish_reason='tool_calls',
                    model=req.model,
                    provider_id='headroom-stub',
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                    tool_calls=(tc,),
                )

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_HeadroomLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-hr', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-hr', 'grant_id': 'g-hr'})

            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                td = LlmToolDefinition(
                    name='sandbox_exec',
                    description='run',
                    parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
                )
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-hr',
                    work_order_id='wo-hr',
                    model='m',
                    user_message='Multi-step analysis',
                    max_steps=8,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=lambda name, args: {'ok': True, 'exit_code': 0, 'stdout': str(args.get('command'))},
                ))
            self.assertTrue(any(ev.event_type == 'agent_end' for ev in events))
            # With max_steps=8, remaining <= 3 triggers at step 5 (8 - 5 = 3)
            self.assertEqual(nudge_steps, [5])

    def test_streaming_and_sync_run_tool_free_synthesis_pass_on_empty_cap_reply(self) -> None:
        synth_calls: list[tuple[bool, str]] = []

        class _EmptyThenSynthLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'empty-then-synth'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if not req.tools and 'Tool execution for this turn has ended' in last_msg:
                    synth_calls.append((bool(req.tools), last_msg))
                    return _build_normalized_response(
                        content='已完成阶段性分析，输出文件位于 `/mnt/user-data/outputs/report.xlsx`。',
                        finish_reason='stop',
                        model=req.model,
                        provider_id='empty-then-synth',
                        prompt_tokens=20,
                        completion_tokens=20,
                        total_tokens=40,
                    )
                if self.calls == 1:
                    tc = LlmToolCall(
                        call_id='tc-write-1',
                        name='sandbox_write_file',
                        arguments_json=json.dumps({'path': '/mnt/user-data/workspace/gen.py', 'content': 'print(1)'}),
                    )
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='empty-then-synth',
                        prompt_tokens=20,
                        completion_tokens=10,
                        total_tokens=30,
                        tool_calls=(tc,),
                    )
                # Simulate empty content reply (e.g. length-truncated tool call discarded) after tool activity
                return _build_normalized_response(
                    content='',
                    finish_reason='length',
                    model=req.model,
                    provider_id='empty-then-synth',
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                )

        def _fake_exec(name, args):
            return {'ok': True, 'path': '/mnt/user-data/workspace/gen.py', 'bytes_written': 8}

        _fake_exec.list_sandbox_summary = lambda: {  # type: ignore[attr-defined]
            'outputs': ['/mnt/user-data/outputs/report.xlsx'],
            'workspace': ['/mnt/user-data/workspace/gen.py'],
        }

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_EmptyThenSynthLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-syn', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-syn', 'grant_id': 'g-syn'})
            td = LlmToolDefinition(
                name='sandbox_write_file',
                description='write',
                parameters_json='{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}}}',
            )
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-syn',
                    work_order_id='wo-syn',
                    model='m',
                    user_message='生成销售分析报告',
                    max_steps=6,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=_fake_exec,
                ))
            self.assertEqual(len(synth_calls), 1)
            self.assertFalse(synth_calls[0][0])  # tool-free synthesis pass
            self.assertIn('/mnt/user-data/outputs/report.xlsx', synth_calls[0][1])
            self.assertIn('/mnt/user-data/workspace/gen.py', synth_calls[0][1])
            end_ev = next(ev for ev in events if ev.event_type == 'agent_end')
            self.assertIn('report.xlsx', end_ev.payload['turn_result']['response']['content'])
            sess = rt.get_agent_session('acme', 'alice', 'acme', 's-syn')
            self.assertEqual(sess['messages'][-1]['role'], 'assistant')
            self.assertIn('report.xlsx', sess['messages'][-1]['content'])

    def test_concrete_fallback_summary_lists_workspace_and_outputs_when_synthesis_is_empty(self) -> None:
        class _AlwaysEmptyOnFinalLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'always-empty-final'

            def complete(self, req):
                self.calls += 1
                if self.calls == 1 and req.tools:
                    tc = LlmToolCall(
                        call_id='tc-1',
                        name='sandbox_write_file',
                        arguments_json=json.dumps({'path': '/mnt/user-data/workspace/gen_data.py', 'content': 'print(1)'}),
                    )
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='always-empty-final',
                        prompt_tokens=20,
                        completion_tokens=10,
                        total_tokens=30,
                        tool_calls=(tc,),
                    )
                # Both the final step and the tool-free synthesis pass return empty prose
                return _build_normalized_response(
                    content='',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='always-empty-final',
                    prompt_tokens=20,
                    completion_tokens=5,
                    total_tokens=25,
                )

        def _fake_exec(name, args):
            return {'ok': True, 'path': '/mnt/user-data/workspace/gen_data.py', 'bytes_written': 8}

        _fake_exec.list_sandbox_summary = lambda: {  # type: ignore[attr-defined]
            'outputs': ['/mnt/user-data/outputs/q1_sales.csv'],
            'workspace': ['/mnt/user-data/workspace/gen_data.py'],
        }

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_AlwaysEmptyOnFinalLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-fb', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-fb', 'grant_id': 'g-fb'})
            td = LlmToolDefinition(
                name='sandbox_write_file',
                description='write',
                parameters_json='{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}}}',
            )
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-fb',
                    work_order_id='wo-fb',
                    model='m',
                    user_message='帮我生成 Q1 销售报表',
                    max_steps=6,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=_fake_exec,
                ))
            deltas = ''.join(ev.payload.get('delta', '') for ev in events if ev.event_type == 'text_delta')
            self.assertIn('/mnt/user-data/outputs/q1_sales.csv', deltas)
            self.assertIn('/mnt/user-data/workspace/gen_data.py', deltas)
            sess = rt.get_agent_session('acme', 'alice', 'acme', 's-fb')
            self.assertEqual(sess['messages'][-1]['role'], 'assistant')
            self.assertIn('q1_sales.csv', sess['messages'][-1]['content'])
            self.assertIn('gen_data.py', sess['messages'][-1]['content'])

            # Sync path (execute_tool_loop) also produces concrete fallback summary instead of empty reply
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-fb-sync', 'grant_id': 'g-fb'})
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                runner._provider = _AlwaysEmptyOnFinalLlm()
                sync_res = runner.execute_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-fb-sync',
                    work_order_id='wo-fb-sync',
                    model='m',
                    user_message='Generate Q1 sales report',
                    max_steps=6,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=_fake_exec,
                )
            self.assertIn('q1_sales.csv', sync_res['final_response']['content'])
            self.assertIn('gen_data.py', sync_res['final_response']['content'])

    def test_step_cap_and_stagnation_streaming_synthesize_instead_of_aborting_or_bare_fallback(self) -> None:
        # Even if the model keeps trying to call tools at step cap, streaming does NOT lose work or emit bare empty reply
        class _RelentlessToolCallerLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'relentless-tool-caller'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if not req.tools and 'Tool execution for this turn has ended' in last_msg:
                    return _build_normalized_response(
                        content='已达到步骤上限，已生成 `/mnt/user-data/outputs/summary.csv`。',
                        finish_reason='stop',
                        model=req.model,
                        provider_id='relentless-tool-caller',
                        prompt_tokens=20,
                        completion_tokens=15,
                        total_tokens=35,
                    )
                # Deliberately emit a tool_call even on the final wrap-up step to simulate a non-compliant model
                tc = LlmToolCall(
                    call_id=f'tc-rel-{self.calls}',
                    name='sandbox_exec',
                    arguments_json=json.dumps({'command': f'echo work-{self.calls}'}),
                )
                return _build_normalized_response(
                    content='',
                    finish_reason='tool_calls',
                    model=req.model,
                    provider_id='relentless-tool-caller',
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                    tool_calls=(tc,),
                )

        def _fake_exec(name, args):
            return {'ok': True, 'exit_code': 0, 'stdout': f"ran:{args.get('command')}"}

        _fake_exec.list_sandbox_summary = lambda: {  # type: ignore[attr-defined]
            'outputs': ['/mnt/user-data/outputs/summary.csv'],
            'workspace': [],
        }

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_RelentlessToolCallerLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-cap', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-cap', 'grant_id': 'g-cap'})
            td = LlmToolDefinition(
                name='sandbox_exec',
                description='run',
                parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
            )
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-cap',
                    work_order_id='wo-cap',
                    model='m',
                    user_message='执行分析并输出 summary.csv',
                    max_steps=4,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=_fake_exec,
                ))
            self.assertFalse(any(ev.event_type == 'error' for ev in events))
            end_ev = next(ev for ev in events if ev.event_type == 'agent_end')
            self.assertIn('summary.csv', end_ev.payload['turn_result']['response']['content'])
            sess = rt.get_agent_session('acme', 'alice', 'acme', 's-cap')
            self.assertEqual(sess['messages'][-1]['role'], 'assistant')
            self.assertIn('summary.csv', sess['messages'][-1]['content'])

    def test_sandbox_write_file_transparently_chunks_large_html_up_to_256kib_and_enforces_bounds(self) -> None:
        import hashlib
        import subprocess
        import sys
        from veronica.adapters.sandbox_file_ops import execute_file_op, prepare_request
        from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
        from veronica.adapters.store_boundary import SqliteAgentStoreBundle

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = SqliteAgentStoreBundle(root)
            self.addCleanup(ledger.close)
            exec_count = 0

            def run_worker(command, **kwargs):
                nonlocal exec_count
                exec_count += 1
                tokens = shlex.split(command)
                self.assertEqual(tokens[:4], ['python3', '-B', '-I', '-c'])
                tokens[0] = sys.executable
                tokens[4] = tokens[4].replace("root='/mnt/user-data'", f'root={str(root)!r}')
                proc = subprocess.run(tokens, capture_output=True, text=True, check=True, timeout=10)
                return {'exec': {'result': {'exit_code': 0, 'stdout': proc.stdout}}}

            def file_op(req, call_id):
                return execute_file_op(req, run_worker, ledger=ledger, session=('acme', 's-big'), call_id=call_id)

            dispatch = build_autonomous_tool_dispatcher(
                sandbox_ops={'file_op': file_op},
                enable_sandbox=True,
                on_plan_update=dict,
                fallback_executor=self.fail,
            )

            # 1. Single-call ~60 KiB UTF-8/CJK + escaped-quotes HTML write succeeds cleanly
            html_app = (
                '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>Sales 看板</title></head><body>\n'
                + ('<div class="card" data-label="华东区\\"Q1\\"">销售额 ¥128,500</div>\n' * 850)
                + '</body></html>'
            )
            html_bytes = html_app.encode('utf-8')
            self.assertGreater(len(html_bytes), 55 * 1024)
            self.assertLess(len(html_bytes), 200 * 1024)

            # prepare_request itself still enforces 16 KiB per raw slice
            with self.assertRaisesRegex(ValueError, 'sandbox-file-slice-too-large'):
                prepare_request('sandbox_write_file', {'path': '/mnt/user-data/outputs/app.html', 'content': html_app})

            res = dispatch(
                'sandbox_write_file',
                {'path': '/mnt/user-data/outputs/app.html', 'content': html_app},
                tool_call_id='call-html-1',
            )
            self.assertTrue(res['ok'], res)
            self.assertEqual(res['size'], len(html_bytes))
            self.assertEqual(res['sha256'], hashlib.sha256(html_bytes).hexdigest())
            self.assertEqual((root / 'outputs' / 'app.html').read_bytes(), html_bytes)
            self.assertGreater(exec_count, 2)

            # 2. Optimistic lock expected_sha256 mismatch is still rejected on >16 KiB overwrite
            bad_res = dispatch(
                'sandbox_write_file',
                {
                    'path': '/mnt/user-data/outputs/app.html',
                    'content': html_app,
                    'expected_sha256': '0' * 64,
                },
                tool_call_id='call-html-bad',
            )
            self.assertFalse(bad_res['ok'])
            self.assertEqual(bad_res['error'], 'sandbox-file-source-changed')

            # 3. Large (>16 KiB) append with expected_sha256 succeeds and preserves exact bytes
            extra = '\n<!-- ' + ('附加说明' * 1800) + ' -->'
            app_res = dispatch(
                'sandbox_write_file',
                {
                    'path': '/mnt/user-data/outputs/app.html',
                    'content': extra,
                    'append': True,
                    'expected_sha256': res['sha256'],
                },
                tool_call_id='call-html-append',
            )
            self.assertTrue(app_res['ok'], app_res)
            expected_full = (html_app + extra).encode('utf-8')
            self.assertEqual((root / 'outputs' / 'app.html').read_bytes(), expected_full)
            self.assertEqual(app_res['sha256'], hashlib.sha256(expected_full).hexdigest())

            # 4. Payload exceeding 256 KiB still fails closed with sandbox-file-slice-too-large
            too_big = dispatch(
                'sandbox_write_file',
                {'path': '/mnt/user-data/outputs/huge.html', 'content': 'x' * (260 * 1024)},
                tool_call_id='call-huge',
            )
            self.assertFalse(too_big['ok'])
            self.assertEqual(too_big['error'], 'sandbox-file-slice-too-large')

    def test_shell_and_python_preambles_activate_sandbox_venv_cleanly(self) -> None:
        wrapped_shell = wrap_sandbox_shell_command_with_tmp_env('python3 /mnt/user-data/workspace/gen.py')
        self.assertIn('/mnt/user-data/.venv/bin/python3', wrapped_shell)
        self.assertIn('VIRTUAL_ENV=/mnt/user-data/.venv', wrapped_shell)
        self.assertTrue(wrapped_shell.endswith('python3 /mnt/user-data/workspace/gen.py'))

        wrapped_py = wrap_sandbox_python_with_tmp_env('answer = 42\n')
        self.assertIn("'/mnt/user-data/.venv'", wrapped_py)
        self.assertIn("'/mnt/user-data/workspace/.venv'", wrapped_py)
        ns: dict = {}
        exec(compile(wrapped_py, '<preamble_check>', 'exec'), ns)
        self.assertEqual(ns['answer'], 42)
        self.assertFalse([k for k in ns if k.startswith('_v_')])

    def test_parallel_tool_calls_hitting_no_effective_progress_preserve_paired_tool_replies(self) -> None:
        from unittest import mock
        from veronica.tool_execution_guard import GuardDecision, ToolExecutionGuard

        synth_seen_histories: list[tuple[LlmMessage, ...]] = []

        class _ParallelBatchLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'parallel-stagnant-stub'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if not req.tools and 'Tool execution for this turn has ended' in last_msg:
                    synth_seen_histories.append(req.messages)
                    return _build_normalized_response(
                        content='已安全汇总阶段性结果。',
                        finish_reason='stop',
                        model=req.model,
                        provider_id='parallel-stagnant-stub',
                        prompt_tokens=20,
                        completion_tokens=10,
                        total_tokens=30,
                    )
                tcs = (
                    LlmToolCall(call_id=f'tc-a-{self.calls}', name='sandbox_exec', arguments_json='{"command":"echo a"}'),
                    LlmToolCall(call_id=f'tc-b-{self.calls}', name='sandbox_exec', arguments_json='{"command":"echo b"}'),
                )
                return _build_normalized_response(
                    content='',
                    finish_reason='tool_calls',
                    model=req.model,
                    provider_id='parallel-stagnant-stub',
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                    tool_calls=tcs,
                )

        def _check_all_tool_calls_paired(msgs: tuple[LlmMessage, ...]) -> None:
            for idx, m in enumerate(msgs):
                if m.role == 'assistant' and m.tool_calls:
                    expected_ids = [tc.call_id for tc in m.tool_calls]
                    reply_ids = []
                    j = idx + 1
                    while j < len(msgs) and msgs[j].role == 'tool':
                        reply_ids.append(msgs[j].tool_call_id)
                        j += 1
                    self.assertEqual(reply_ids, expected_ids)

        td = LlmToolDefinition(
            name='sandbox_exec',
            description='run',
            parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
        )

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_ParallelBatchLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-par', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-par-stream', 'grant_id': 'g-par'})
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-par-sync', 'grant_id': 'g-par'})

            with mock.patch.object(
                ToolExecutionGuard,
                'after_result',
                return_value=GuardDecision('blocked', 'no-effective-progress', 10, 'stagnant'),
            ):
                with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                    events = list(runner.stream_session_turn(
                        caller_tenant_id='acme',
                        caller_principal_id='alice',
                        session_id='s-par-stream',
                        work_order_id='wo-par-1',
                        model='m',
                        user_message='执行并行工具调用',
                        max_steps=6,
                        max_tokens=128,
                        tools=(td,),
                        tool_executor=lambda name, args: {'ok': True, 'exit_code': 0, 'stdout': ''},
                    ))
                self.assertTrue(any(ev.event_type == 'agent_end' for ev in events))

                with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                    runner._provider = _ParallelBatchLlm()
                    sync_res = runner.execute_session_turn(
                        caller_tenant_id='acme',
                        caller_principal_id='alice',
                        session_id='s-par-sync',
                        work_order_id='wo-par-2',
                        model='m',
                        user_message='执行并行工具调用',
                        max_steps=6,
                        max_tokens=128,
                        tools=(td,),
                        tool_executor=lambda name, args: {'ok': True, 'exit_code': 0, 'stdout': ''},
                    )
                self.assertIn('已安全汇总', sync_res['final_response']['content'])

            self.assertEqual(len(synth_seen_histories), 2)
            for h in synth_seen_histories:
                _check_all_tool_calls_paired(h)

            for sid in ('s-par-stream', 's-par-sync'):
                sess = rt.get_agent_session('acme', 'alice', 'acme', sid)
                tool_replies = [m['tool_call_id'] for m in sess['messages'] if m['role'] == 'tool']
                self.assertEqual(tool_replies, ['tc-a-1', 'tc-b-1'])

    def test_sync_cap_with_pre_tool_prose_and_failed_synthesis_uses_concrete_fallback_and_clears_tool_calls(self) -> None:
        class _PreToolProseThenFailSynthLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'pre-prose-fail-synth'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if not req.tools and 'Tool execution for this turn has ended' in last_msg:
                    raise RuntimeError('transient-synth-failure')
                tc = LlmToolCall(
                    call_id=f'tc-p-{self.calls}',
                    name='sandbox_exec',
                    arguments_json=json.dumps({'command': f'echo step-{self.calls}'}),
                )
                return _build_normalized_response(
                    content='Let me run one more check...',
                    finish_reason='tool_calls',
                    model=req.model,
                    provider_id='pre-prose-fail-synth',
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                    tool_calls=(tc,),
                )

        def _fake_exec(name, args):
            return {'ok': True, 'exit_code': 0, 'stdout': 'ok'}

        _fake_exec.list_sandbox_summary = lambda: {  # type: ignore[attr-defined]
            'outputs': ['/mnt/user-data/outputs/result.xlsx'],
            'workspace': [],
        }

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_PreToolProseThenFailSynthLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-sync-cap', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-sync-cap', 'grant_id': 'g-sync-cap'})
            td = LlmToolDefinition(
                name='sandbox_exec',
                description='run',
                parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
            )
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                sync_res = runner.execute_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-sync-cap',
                    work_order_id='wo-sync-cap',
                    model='m',
                    user_message='Generate result.xlsx',
                    max_steps=4,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=_fake_exec,
                )
            self.assertEqual(sync_res['final_response']['tool_calls'], [])
            self.assertNotIn('Let me run one more check', sync_res['final_response']['content'])
            self.assertIn('/mnt/user-data/outputs/result.xlsx', sync_res['final_response']['content'])

    def test_cancellation_during_final_synthesis_aborts_without_persisting_fallback(self) -> None:
        import threading

        cancel_ev = threading.Event()

        class _CancelInSynthLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'cancel-in-synth'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if not req.tools and 'Tool execution for this turn has ended' in last_msg:
                    cancel_ev.set()
                    raise ConnectionResetError('client-cancelled-mid-synthesis')
                if self.calls == 1:
                    tc = LlmToolCall(
                        call_id='tc-c1',
                        name='sandbox_exec',
                        arguments_json='{"command":"echo hi"}',
                    )
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='cancel-in-synth',
                        prompt_tokens=20,
                        completion_tokens=10,
                        total_tokens=30,
                        tool_calls=(tc,),
                    )
                return _build_normalized_response(
                    content='',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='cancel-in-synth',
                    prompt_tokens=20,
                    completion_tokens=5,
                    total_tokens=25,
                )

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_CancelInSynthLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-can', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-can', 'grant_id': 'g-can'})
            td = LlmToolDefinition(
                name='sandbox_exec',
                description='run',
                parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
            )
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-can',
                    work_order_id='wo-can',
                    model='m',
                    user_message='执行任务',
                    max_steps=6,
                    max_tokens=128,
                    tools=(td,),
                    tool_executor=lambda name, args: {'ok': True, 'exit_code': 0, 'stdout': 'hi'},
                    cancel_event=cancel_ev,
                ))
            self.assertTrue(any(ev.event_type == 'cancelled' for ev in events))
            self.assertFalse(any(ev.event_type == 'agent_end' for ev in events))
            self.assertFalse(any(ev.event_type == 'text_delta' for ev in events))
            sess = rt.get_agent_session('acme', 'alice', 'acme', 's-can')
            self.assertEqual(sess['messages'], [])

    def test_dynamic_step_limit_expansion_retriggers_soft_landing_nudge_before_new_ceiling(self) -> None:
        nudge_steps: list[int] = []

        class _ExpandingLimitLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'expanding-limit-stub'

            def complete(self, req):
                self.calls += 1
                last_msg = req.messages[-1].content if req.messages else ''
                if 'Tool budget soft-landing' in last_msg:
                    nudge_steps.append(self.calls)
                    if len(nudge_steps) >= 2:
                        return _build_normalized_response(
                            content='Finished after expanded-ceiling soft-landing.',
                            finish_reason='stop',
                            model=req.model,
                            provider_id='expanding-limit-stub',
                            prompt_tokens=20,
                            completion_tokens=10,
                            total_tokens=30,
                        )
                # Steps 1..8: silent exec (no progress => cur_step_limit=12, nudge at step 9).
                # Steps 9..11: distinct sandbox_write_file calls (3 progress items => cur_step_limit expands to 21, nudge at step 18).
                if 9 <= self.calls <= 11:
                    tc = LlmToolCall(
                        call_id=f'tc-w-{self.calls}',
                        name='sandbox_write_file',
                        arguments_json=json.dumps({
                            'path': f'/mnt/user-data/workspace/f{self.calls}.txt',
                            'content': f'data-{self.calls}',
                        }),
                    )
                else:
                    tc = LlmToolCall(
                        call_id=f'tc-e-{self.calls}',
                        name='sandbox_exec',
                        arguments_json=json.dumps({'command': f'true {self.calls}'}),
                    )
                return _build_normalized_response(
                    content='',
                    finish_reason='tool_calls',
                    model=req.model,
                    provider_id='expanding-limit-stub',
                    prompt_tokens=20,
                    completion_tokens=10,
                    total_tokens=30,
                    tool_calls=(tc,),
                )

        def _fake_exec(name, args):
            if name == 'sandbox_write_file':
                path = args['path']
                return {'ok': True, 'path': path, 'sha256': f'{hash(path) & 0xFFFFFFFF:064x}', 'size': 8}
            return {'ok': True, 'exit_code': 0, 'stdout': ''}

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_ExpandingLimitLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-exp', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 100000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-exp', 'grant_id': 'g-exp'})
            tools = (
                LlmToolDefinition(
                    name='sandbox_exec',
                    description='run',
                    parameters_json='{"type":"object","properties":{"command":{"type":"string"}}}',
                ),
                LlmToolDefinition(
                    name='sandbox_write_file',
                    description='write',
                    parameters_json='{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}}}',
                ),
            )
            with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                events = list(runner.stream_session_turn(
                    caller_tenant_id='acme',
                    caller_principal_id='alice',
                    session_id='s-exp',
                    work_order_id='wo-exp',
                    model='m',
                    user_message='Long task with expanding step limit',
                    max_steps=21,
                    max_tokens=128,
                    tools=tools,
                    tool_executor=_fake_exec,
                ))
            self.assertTrue(any(ev.event_type == 'agent_end' for ev in events))
            # Soft-landing fires at step 9 (for limit 12) AND again at step 18 (after limit expands to 21)
            self.assertEqual(nudge_steps, [9, 18])

    def test_file_inventory_ignores_failed_and_rejected_paths_and_prefers_live_summary(self) -> None:
        from veronica.agent_tool_loop import _collect_sandbox_file_inventory

        entries = [
            {
                'role': 'tool',
                'content': json.dumps({
                    'ok': False,
                    'error': 'sandbox-file-session-quota',
                    'path': '/mnt/user-data/outputs/failed.html',
                }),
            },
            {
                'role': 'tool',
                'content': json.dumps({
                    'ok': True,
                    'files': [
                        {'path': '/mnt/user-data/outputs/missing.pdf', 'status': 'rejected'},
                        {'path': '/mnt/user-data/outputs/valid.csv', 'status': 'available'},
                    ],
                }),
            },
            {
                'role': 'tool',
                'content': json.dumps({
                    'ok': True,
                    'path': '/mnt/user-data/workspace/deleted_later.py',
                }),
            },
        ]

        # Without live summary: ignores ok=False and status=rejected, keeps valid entries
        inv_fallback = _collect_sandbox_file_inventory(entries)
        self.assertEqual(inv_fallback['outputs'], ['/mnt/user-data/outputs/valid.csv'])
        self.assertEqual(inv_fallback['workspace'], ['/mnt/user-data/workspace/deleted_later.py'])

        # With live summary: prefers ground-truth disk listing over stale historical tool entries
        class _LiveExec:
            @staticmethod
            def list_sandbox_summary():
                return {
                    'outputs': ['/mnt/user-data/outputs/real_disk.xlsx'],
                    'workspace': ['/mnt/user-data/workspace/keep.py'],
                }

        inv_live = _collect_sandbox_file_inventory(entries, tool_executor=_LiveExec())
        self.assertEqual(inv_live['outputs'], ['/mnt/user-data/outputs/real_disk.xlsx'])
        self.assertEqual(inv_live['workspace'], ['/mnt/user-data/workspace/keep.py'])


class TestColdSandboxProbeAndStreamCancelShortCircuit(unittest.TestCase):
    def test_probe_with_auto_create_false_does_not_create_cold_workspace_on_404(self) -> None:
        from veronica.adapters.sandbox_boundary import SandboxBoundaryError

        created_workspaces: list[tuple[str, list[str]]] = []
        exec_attempts: list[str] = []

        class _ColdAwareSandbox(UnconfiguredSandboxAdapter):
            def __init__(self) -> None:
                self.workspaces: set[str] = set()

            def provider_name(self):
                return 'cold-aware-stub'

            def is_configured(self):
                return True

            def list_capabilities(self):
                return [{'id': 'full', 'enabled': True}]

            def create_workspace(self, ws_id, caps, **kw):
                created_workspaces.append((ws_id, list(caps)))
                self.workspaces.add(ws_id)
                return {'id': ws_id, 'slots': []}

            def inspect_workspace(self, ws_id):
                if ws_id not in self.workspaces:
                    raise SandboxBoundaryError(404, 'workspace-not-found', 'not found')
                return {'id': ws_id, 'slots': []}

            def exec_in_workspace(self, ws_id, command, **kw):
                exec_attempts.append(ws_id)
                if ws_id not in self.workspaces:
                    raise SandboxBoundaryError(404, 'workspace-not-found', 'cold workspace')
                payload = {
                    'python': '3.12.7',
                    'node': 'v22.11.0',
                    'installed': ['openpyxl'],
                    'chromium': True,
                    'tmp_dir': '/mnt/user-data/.tmp',
                    'free_mb': 4096,
                    'egress_proxy': True,
                }
                return {'capability': 'full', 'result': {'exit_code': 0, 'stdout': json.dumps(payload), 'stderr': ''}}

        with tempfile.TemporaryDirectory() as tmp:
            sb = _ColdAwareSandbox()
            rt = MultiTenantPlatformRuntime(Path(tmp), sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-cold', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 10000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-cold', 'grant_id': 'g-cold'})

            # Direct exec_session_sandbox(..., auto_create=False) MUST fail with 404 and NOT call create_workspace
            with self.assertRaises(SandboxBoundaryError) as ctx:
                rt.exec_session_sandbox(
                    'acme', 'alice', 'acme', 's-cold',
                    {'command': 'echo hi'},
                    auto_create=False,
                )
            self.assertEqual(ctx.exception.status_code, 404)
            self.assertEqual(created_workspaces, [])

            # _probe_sandbox_environment_summary MUST return None on cold 404 without creating a workspace
            summary_cold = rt._probe_sandbox_environment_summary('acme', 'alice', 'acme', 's-cold')
            self.assertIsNone(summary_cold)
            self.assertEqual(created_workspaces, [])

            # Default auto_create=True still creates the workspace on demand when a real tool executes
            res = rt.exec_session_sandbox('acme', 'alice', 'acme', 's-cold', {'command': 'echo warm'})
            self.assertEqual(res['exec']['result']['exit_code'], 0)
            self.assertEqual(len(created_workspaces), 1)

            # Once warm, _probe_sandbox_environment_summary succeeds and caches without creating again
            summary_warm = rt._probe_sandbox_environment_summary('acme', 'alice', 'acme', 's-cold')
            self.assertIsNotNone(summary_warm)
            self.assertIn('Python 3.12.7', summary_warm or '')
            self.assertEqual(len(created_workspaces), 1)

    def test_open_agent_session_turn_stream_short_circuits_on_cancel_event(self) -> None:
        import threading

        llm_calls: list[str] = []
        ctx_calls: list[str] = []

        class _CountingLlm:
            def provider_name(self) -> str:
                return 'counting-stub'

            def complete(self, req):
                llm_calls.append(req.model)
                return _build_normalized_response(
                    content='should not run',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='counting-stub',
                    prompt_tokens=10,
                    completion_tokens=5,
                    total_tokens=15,
                )

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=_CountingLlm())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-can', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 10000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-can', 'grant_id': 'g-can'})

            orig_build_ctx = rt._build_turn_runtime_context

            # 1) Pre-set cancel_event short-circuits BEFORE _build_turn_runtime_context and runner.stream_session_turn
            def _spy_build_ctx(*args, **kwargs):
                ctx_calls.append('called')
                return orig_build_ctx(*args, **kwargs)

            rt._build_turn_runtime_context = _spy_build_ctx  # type: ignore[method-assign]
            pre_cancel = threading.Event()
            pre_cancel.set()
            first_c, rest_c = rt.open_agent_session_turn_stream(
                'acme', 'alice', 'acme', 's-can',
                {'work_order_id': 'wo-pre-cancel', 'model': 'm', 'message': 'hello'},
                cancel_event=pre_cancel,
            )
            raw_sse = b''.join([first_c, *list(rest_c)]).decode('utf-8')
            self.assertIn('event: cancelled', raw_sse)
            self.assertEqual(ctx_calls, [])
            self.assertEqual(llm_calls, [])

            # 2) cancel_event set DURING _build_turn_runtime_context short-circuits BEFORE runner.stream_session_turn
            mid_cancel = threading.Event()

            def _cancel_during_ctx(*args, **kwargs):
                ctx_calls.append('during')
                mid_cancel.set()
                return orig_build_ctx(*args, **kwargs)

            rt._build_turn_runtime_context = _cancel_during_ctx  # type: ignore[method-assign]
            first_c2, rest_c2 = rt.open_agent_session_turn_stream(
                'acme', 'alice', 'acme', 's-can',
                {'work_order_id': 'wo-mid-cancel', 'model': 'm', 'message': 'hello again'},
                cancel_event=mid_cancel,
            )
            raw_sse2 = b''.join([first_c2, *list(rest_c2)]).decode('utf-8')
            self.assertIn('event: cancelled', raw_sse2)
            self.assertEqual(ctx_calls, ['during'])
            self.assertEqual(llm_calls, [])

    def test_neutral_connection_exec_with_auto_create_false_fails_404_without_ensure(self) -> None:
        from unittest import mock
        from veronica.adapters.sandbox_boundary import SandboxBoundaryError

        ensure_calls: list[tuple] = []

        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp))
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-neu', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 10000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-neu', 'grant_id': 'g-neu'})

            fake_conn = {
                'connection_id': 'conn-neutral',
                'adapter_kind': 'neutral_http',
                'endpoint_url': 'https://sandbox.example.test',
                'service_identity': 'https://sandbox.example.test',
                'approved_profiles': ['veronica.sandbox.exec@1.0.0/exec-v1'],
                'state': 'active',
            }

            def _fail_if_ensure(*args, **kwargs):
                ensure_calls.append((args, kwargs))
                raise AssertionError('ensure_session_sandbox must not be called when auto_create=False')

            with (
                mock.patch.object(rt, '_resolve_session_neutral_connection', return_value=fake_conn),
                mock.patch.object(rt, 'ensure_session_sandbox', side_effect=_fail_if_ensure),
            ):
                # 1) State store not yet created -> immediate 404 without creating store or workspace
                with self.assertRaises(SandboxBoundaryError) as ctx1:
                    rt.exec_session_sandbox(
                        'acme', 'alice', 'acme', 's-neu',
                        {'command': 'echo hi'},
                        auto_create=False,
                    )
                self.assertEqual(ctx1.exception.status_code, 404)
                self.assertIsNone(rt._get_sandbox_state_store(create=False))
                self.assertEqual(ensure_calls, [])

                # 2) State store exists, but session has no binding -> immediate 404 without ensure_session_sandbox
                store = rt._get_sandbox_state_store(create=True)
                self.assertIsNotNone(store)
                with self.assertRaises(SandboxBoundaryError) as ctx2:
                    rt.exec_session_sandbox(
                        'acme', 'alice', 'acme', 's-neu',
                        {'command': 'echo hi'},
                        auto_create=False,
                    )
                self.assertEqual(ctx2.exception.status_code, 404)
                self.assertEqual(ensure_calls, [])


class TestCompactionBudgetFullSlotAndGuards(unittest.TestCase):
    def test_compaction_budget_caps_output_reservation_and_avoids_premature_l2_at_14k(self) -> None:
        from veronica.adapters.llm_provider_boundary import LlmMessage, LlmToolCall
        from veronica.context_compaction import (
            DEFAULT_MAX_MESSAGES,
            compact_history_tiered,
            compute_context_budget,
            micro_compact_history,
        )

        self.assertGreaterEqual(DEFAULT_MAX_MESSAGES, 100)
        # 128K window with 32K max_tokens must NOT reserve > 16K output tokens
        msgs = [LlmMessage(role='system', content='sys'), LlmMessage(role='user', content='Build deck')]
        snap = compute_context_budget(msgs, model='deepseek-chat', context_window=128_000, max_output_tokens=32_768)
        self.assertEqual(snap.reserved_output_tokens, 16_384)
        self.assertEqual(snap.available_input_tokens, 111_616)

        # 40 messages (~14K tokens) on a 128K window must NOT trigger destructive L2 compaction
        for i in range(19):
            cid = f'c-{i}'
            msgs.append(LlmMessage(role='assistant', content='', tool_calls=(LlmToolCall(call_id=cid, name='sandbox_exec', arguments_json='{"command":"echo ok"}'),)))
            msgs.append(LlmMessage(role='tool', tool_call_id=cid, content=json.dumps({'ok': True, 'stdout': 'data ' * 80})))
        out = compact_history_tiered(msgs, model='deepseek-chat', context_window=128_000, max_output_tokens=16_384)
        self.assertFalse(out.compacted)
        self.assertEqual(out.tier, 'none')

        # Protected tools (activate_skill, update_plan, present_files) must survive L1 micro-compaction
        prot_msgs = [
            LlmMessage(role='system', content='sys'),
            LlmMessage(role='user', content='do work'),
            LlmMessage(role='assistant', content='', tool_calls=(LlmToolCall(call_id='s1', name='activate_skill', arguments_json='{}'),)),
            LlmMessage(role='tool', tool_call_id='s1', content=json.dumps({'ok': True, 'guidance': 'G' * 3000})),
            LlmMessage(role='assistant', content='', tool_calls=(LlmToolCall(call_id='e1', name='sandbox_exec', arguments_json='{}'),)),
            LlmMessage(role='tool', tool_call_id='e1', content=json.dumps({'ok': True, 'stdout': 'X' * 3000})),
        ]
        pruned, n, _ = micro_compact_history(prot_msgs, keep_recent_tool_groups=0, min_chars=500)
        self.assertEqual(n, 1)
        self.assertIn('G' * 100, pruned[3].content)
        self.assertIn('_micro_compacted', pruned[5].content)

    def test_reconcile_plan_guards_incomplete_prose_and_trailing_failure(self) -> None:
        plan = {
            'goal': 'Build deck',
            'steps': [
                {'id': 's1', 'title': 'Check env', 'status': 'done'},
                {'id': 's2', 'title': 'Build pptx', 'status': 'in_progress'},
            ],
        }
        incomplete_entries = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'p1', 'name': 'update_plan', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'p1', 'content': json.dumps({'ok': True, 'plan': plan})},
            {'role': 'assistant', 'content': '工具调用额度已用尽，尚未生成最终文件。'},
        ]
        self.assertIsNone(_reconcile_plan_on_clean_completion(incomplete_entries, plan, asked_clarification=False, turn_status='completed'))

        trailing_fail_entries = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'p1', 'name': 'update_plan', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'p1', 'content': json.dumps({'ok': True, 'plan': plan})},
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'e1', 'name': 'sandbox_exec', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'e1', 'content': json.dumps({'ok': False, 'exit_code': 1})},
            {'role': 'assistant', 'content': 'Done checking.'},
        ]
        self.assertIsNone(_reconcile_plan_on_clean_completion(trailing_fail_entries, plan, asked_clarification=False, turn_status='completed'))

    def test_multi_source_shell_stderr_redirect_scrubs_without_killing_valid_stdout(self) -> None:
        from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher

        valid_stdout = json.dumps({'source': 'github', 'items': [{'name': f'repo-{i}', 'stars': 1000 + i} for i in range(15)]})
        disp = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'exec': lambda **kw: {
                    'exec': {
                        'capability': 'full',
                        'result': {
                            'exit_code': 0,
                            'stdout': valid_stdout,
                            'stderr': '< Location: https://wappass.baidu.com/static/captcha/tuxing.html\n',
                            'truncated': False,
                        },
                    }
                },
                'default_capability': lambda: 'full',
            },
            on_plan_update=dict,
            fallback_executor=lambda n, a: {'ok': False},
            enable_sandbox=True,
        )
        res = disp('sandbox_exec', {'command': 'curl -v https://baidu.com; curl https://api.github.com'})
        self.assertTrue(res['ok'])
        self.assertTrue(res.get('partial_source_verification_warning'))
        self.assertIn('github', res['stdout'])
        self.assertNotIn('wappass', res['stderr'])

        # When stdout is empty, stderr verification redirect still fails closed.
        disp_empty = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'exec': lambda **kw: {
                    'exec': {
                        'capability': 'full',
                        'result': {
                            'exit_code': 0,
                            'stdout': '',
                            'stderr': '< Location: https://wappass.baidu.com/static/captcha/tuxing.html\n',
                            'truncated': False,
                        },
                    }
                }
            },
            on_plan_update=dict,
            fallback_executor=lambda n, a: {'ok': False},
            enable_sandbox=True,
        )
        res2 = disp_empty('sandbox_exec', {'command': 'curl -v https://baidu.com'})
        self.assertFalse(res2['ok'])
        self.assertEqual(res2['error'], 'SOURCE_VERIFICATION_REQUIRED')

    def test_offering_context_window_uses_valid_list_model_offerings_signature(self) -> None:
        from veronica.adapters.control_plane_sqlite import SqliteControlPlaneStore
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        with tempfile.TemporaryDirectory() as td:
            cp = SqliteControlPlaneStore(Path(td) / 'control_plane.db')
            try:
                cp.seed_defaults(actor='admin') if hasattr(cp, 'seed_defaults') else None
                cp.create_model_provider(
                    provider_id='ds-test',
                    display_name='DS',
                    provider_kind='openai_compat',
                    base_url='https://api.deepseek.com',
                    models=['deepseek-chat'],
                    actor='admin',
                    request_digest='sha256:' + '1' * 64,
                )
                cp.create_model_offering(
                    offering_id='off-ds-128k',
                    provider_id='ds-test',
                    model_id='deepseek-chat',
                    display_name='DeepSeek 128K',
                    model_role='text_chat',
                    input_modalities=['text'],
                    output_modalities=['text', 'tool_call'],
                    completion_mode='sync',
                    usage_dimension='tokens',
                    context_window=128_000,
                    priority=1,
                    allow_tool_calls=True,
                    tenant_scope='',
                    enabled=True,
                    actor='admin',
                    request_digest='sha256:' + '2' * 64,
                )
                stub = object.__new__(MultiTenantPlatformRuntime)
                stub._get_control_plane_store = lambda create=False: cp
                self.assertEqual(stub._resolve_offering_context_window('acme', 'deepseek-chat', None), 128_000)
                self.assertEqual(
                    stub._resolve_offering_context_window(
                        'acme', 'deepseek-chat', {'offering_id': 'off-ds-128k', 'executed_model_id': 'deepseek-flash'}
                    ),
                    128_000,
                )
            finally:
                cp.close()

    def test_pptx_stdlib_jpeg_and_printer_settings_and_binary_read_strip(self) -> None:
        import io
        import struct
        import zipfile
        from veronica.adapters.artifact_scan_boundary import inspect_content, valid_image
        from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher

        # Build a minimal valid JFIF JPEG + SOF0 + SOS + EOI
        app0 = b'\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
        sof0 = b'\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00'
        sos = b'\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xaa\xbb'
        minimal_jpg = b'\xff\xd8' + app0 + sof0 + sos + b'\xff\xd9'
        self.assertTrue(valid_image(minimal_jpg, 'jpeg'))
        self.assertFalse(valid_image(b'\xff\xd8\xff\xd9', 'jpeg'))
        self.assertFalse(valid_image(minimal_jpg + b'trailing', 'jpeg'))

        # Build valid macOS PrintSettingsTicket blob matching python-pptx default.pptx format
        plist1 = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0"><dict><key>k</key><integer>1</integer></dict></plist>\n'
        ).encode('utf-8')
        printer_bin = struct.pack('<3I', 2, 1, len(plist1)) + plist1

        def _make_pptx(extra_name: str, extra_bytes: bytes) -> bytes:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as zf:
                zf.writestr(
                    '[Content_Types].xml',
                    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                    '<Default Extension="bin" ContentType="application/vnd.openxmlformats-officedocument.presentationml.printerSettings"/>'
                    '</Types>',
                )
                zf.writestr('_rels/.rels', '<Relationships><Relationship Target="ppt/presentation.xml"/></Relationships>')
                zf.writestr('ppt/presentation.xml', '<presentation/>')
                zf.writestr(
                    'ppt/_rels/presentation.xml.rels',
                    '<Relationships>'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/printerSettings" '
                    'Target="printerSettings/printerSettings1.bin"/>'
                    '</Relationships>',
                )
                zf.writestr('ppt/media/image1.jpg', minimal_jpg)
                zf.writestr(extra_name, extra_bytes)
            return buf.getvalue()

        ok_obs = inspect_content(_make_pptx('ppt/printerSettings/printerSettings1.bin', printer_bin), 'ooxml-pptx', subject='ok')
        self.assertEqual(ok_obs.outcome, 'passed', ok_obs)
        bad_obs = inspect_content(_make_pptx('ppt/printerSettings/evil.bin', b'random'), 'ooxml-pptx', subject='bad-name')
        self.assertEqual(bad_obs.outcome, 'unresolved')
        tampered_obs = inspect_content(
            _make_pptx('ppt/printerSettings/printerSettings1.bin', b'not-a-plist'), 'ooxml-pptx', subject='tampered'
        )
        self.assertEqual(tampered_obs.outcome, 'unresolved')

        # Verify sandbox_read_file strips content_base64 for binary image files
        disp = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'file_op': lambda req, call_id: {
                    'ok': True,
                    'path': req['path'],
                    'size': 2048,
                    'is_text': False,
                    'content_base64': 'QUJD' * 500,
                },
            },
            on_plan_update=dict,
            fallback_executor=lambda n, a: {'ok': False},
            enable_sandbox=True,
        )
        out = disp('sandbox_read_file', {'path': '/mnt/user-data/workspace/preview.png'})
        self.assertTrue(out['ok'])
        self.assertNotIn('content_base64', out)
        self.assertIn('Binary file', out.get('note', ''))

        # Verify _reconcile_plan_on_clean_completion guards 未生成 / 步数用尽
        plan = {'goal': 'Deck', 'steps': [{'id': 's1', 'title': 'HTML', 'status': 'pending'}]}
        entries = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'p1', 'name': 'update_plan', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'p1', 'content': json.dumps({'ok': True, 'plan': plan})},
            {'role': 'assistant', 'content': '原计划的单文件交互 HTML 演示因本轮工具步数用尽未生成；如需，可在下一轮补充。'},
        ]
        self.assertIsNone(_reconcile_plan_on_clean_completion(entries, plan, asked_clarification=False, turn_status='completed'))

    def test_self_contained_html_passes_scan_while_external_and_svg_scripts_stay_blocked(self) -> None:
        from veronica.adapters.artifact_scan_boundary import inspect_content

        safe_html = (
            b'<!doctype html><html><head><style>/* cover */ .a{color:#fff}</style></head>'
            b'<body><button onclick="go(1)">Next</button>'
            b'<a href="https://example.com/report">[1]</a>'
            b'<script>const go = (i) => console.log(i);</script></body></html>'
        )
        self.assertEqual(inspect_content(safe_html, 'utf8-html', subject='ok-html').outcome, 'passed')

        blocked_cases = [
            ('utf8-html', b'<script src="https://evil.example/x.js"></script>'),
            ('utf8-html', b'<img src="https://evil.example/x.png">'),
            ('utf8-html', b'<a href="javascript:alert(1)">bad</a>'),
            ('utf8-html', b'<iframe src="x.html"></iframe>'),
            ('utf8-html', b'<meta http-equiv="refresh" content="0;url=https://example.com">'),
            ('utf8-html', b'<style>/* Bearer ' + b'a' * 32 + b' */</style>'),
            ('utf8-svg', b'<svg><script>alert(1)</script></svg>'),
            ('utf8-svg', b'<svg onload="alert(1)"/>'),
            ('utf8-html', b'<style>/* unclosed comment'),
        ]
        for rep, raw in blocked_cases:
            self.assertNotEqual(inspect_content(raw, rep, subject='bad').outcome, 'passed', (rep, raw))

    def test_auto_harvest_detects_same_path_equal_length_content_change_via_digest(self) -> None:
        import hashlib
        from unittest.mock import patch
        from veronica.agent_tool_loop import _collect_presented_signatures

        sha_v1 = hashlib.sha256(b'100').hexdigest()
        sha_v2 = hashlib.sha256(b'200').hexdigest()
        self.assertEqual(len(b'100'), len(b'200'))
        self.assertNotEqual(sha_v1, sha_v2)

        turn_entries = [
            {
                'role': 'assistant',
                'content': '',
                'tool_calls': [
                    {
                        'call_id': 'p_1',
                        'name': 'present_files',
                        'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/report.csv'}]}),
                    }
                ],
            },
            {
                'role': 'tool',
                'tool_call_id': 'p_1',
                'content': json.dumps({
                    'files': [{
                        'delivery_id': 'del_v1',
                        'status': 'available',
                        'byte_length': 3,
                        'sha256': sha_v1,
                    }]
                }),
            },
        ]
        sigs = _collect_presented_signatures(turn_entries)
        self.assertEqual(sigs, [('/mnt/user-data/outputs/report.csv', 3, sha_v1)])

        # Verify _harvest_outputs compares actual file SHA-256 rather than only (path, size)
        with tempfile.TemporaryDirectory() as tmpdir:
            file_store = {'/mnt/user-data/outputs/report.csv': b'100'}

            class _DigestSandboxProvider(UnconfiguredSandboxAdapter):
                def provider_name(self) -> str:
                    return 'digest-stub'

                def is_configured(self) -> bool:
                    return True

                def list_capabilities(self) -> list:
                    return [{'id': 'coding', 'enabled': True}]

                def create_workspace(self, ws_id: str, caps, **kwargs) -> dict:
                    return {'id': ws_id, 'slots': []}

                def inspect_workspace(self, ws_id: str) -> dict:
                    return {'id': ws_id, 'slots': []}

                def destroy_workspace(self, ws_id: str, **kwargs) -> dict:
                    return {'workspace_id': ws_id, 'destroyed': True}

                def list_workspace_files(self, ws_id: str, *, path: str = '/mnt/user-data/outputs') -> dict:
                    entries_out = [
                        {
                            'name': os.path.basename(p),
                            'path': p,
                            'is_dir': False,
                            'size': len(raw),
                        }
                        for p, raw in file_store.items()
                        if p.startswith(path.rstrip('/') + '/')
                    ]
                    return {'path': path, 'exists': True, 'is_dir': True, 'entries': entries_out}

                def stat_digest_and_peek_workspace_file(self, ws_id: str, path: str, *, peek_bytes: int = 1) -> dict:
                    raw = file_store[path]
                    return {'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

                def exec_in_workspace(self, ws_id: str, command: str, **kwargs) -> dict:
                    return {'result': {'exit_code': 0, 'stdout': '', 'stderr': ''}}

            rt = MultiTenantPlatformRuntime(
                Path(tmpdir) / 'rt',
                llm_provider=DeterministicStubLlmAdapter(),
                sandbox_provider=_DigestSandboxProvider(),
            )
            self.addCleanup(rt.close)
            rt.issue_agent_grant(
                'acme', 'alice', 'acme',
                {'grant_id': 'g1', 'principal_id': 'alice', 'allowed_models': ['m'], 'budget_token_limit': 100000},
            )
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's1', 'grant_id': 'g1'})

            # Resolve tool executor with harvest_outputs enabled
            _, _, executor = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1',
                {'work_order_id': 'wo-1', 'enable_sandbox_tools': True},
            )
            self.assertTrue(callable(getattr(executor, 'harvest_outputs', None)))

            # Case A: Same path, same length (3), SAME digest (b'100') -> skipped (no duplicate publish)
            res_same = executor.harvest_outputs(
                turn_id='wo-1-turn-0001',
                call_id='h-same',
                execution_id='e-1',
                already_presented=sigs,
            )
            self.assertIsNone(res_same)

            # Case B: Overwrite b'100' -> b'200' (same path, SAME length=3, DIFFERENT digest!) -> MUST NOT skip!
            file_store['/mnt/user-data/outputs/report.csv'] = b'200'
            captured_calls: list = []
            orig_present_closure = executor.harvest_outputs
            # Patch delivery.present via reading what candidates reach it
            with patch('veronica.artifact_delivery.ArtifactDelivery.present') as mock_present:
                mock_present.return_value = {
                    'files': [{
                        'delivery_id': 'del_v2',
                        'path': '/mnt/user-data/outputs/report.csv',
                        'status': 'available',
                        'byte_length': 3,
                        'sha256': sha_v2,
                    }]
                }
                res_updated = orig_present_closure(
                    turn_id='wo-1-turn-0002',
                    call_id='h-upd',
                    execution_id='e-2',
                    already_presented=sigs,
                )
                self.assertIsNotNone(res_updated)
                self.assertEqual(mock_present.call_count, 1)
                self.assertEqual(
                    mock_present.call_args.args[0],
                    [{'path': '/mnt/user-data/outputs/report.csv', 'title': 'report.csv'}],
                )

            # Case C (A -> B -> A revert): History has A ('100') then B ('200'), workspace reverts back to A ('100').
            # Only the LATEST delivery per path ('200') may suppress duplicates, so reverting to A MUST deliver!
            file_store['/mnt/user-data/outputs/report.csv'] = b'100'
            sigs_a_then_b = [
                ('/mnt/user-data/outputs/report.csv', 3, sha_v1),
                ('/mnt/user-data/outputs/report.csv', 3, sha_v2),
            ]
            with patch('veronica.artifact_delivery.ArtifactDelivery.present') as mock_present_revert:
                mock_present_revert.return_value = {
                    'files': [{
                        'delivery_id': 'del_v3',
                        'path': '/mnt/user-data/outputs/report.csv',
                        'status': 'available',
                        'byte_length': 3,
                        'sha256': sha_v1,
                    }]
                }
                res_reverted = orig_present_closure(
                    turn_id='wo-1-turn-0003',
                    call_id='h-rev',
                    execution_id='e-3',
                    already_presented=sigs_a_then_b,
                )
                self.assertIsNotNone(res_reverted)
                self.assertEqual(mock_present_revert.call_count, 1)
                self.assertEqual(
                    mock_present_revert.call_args.args[0],
                    [{'path': '/mnt/user-data/outputs/report.csv', 'title': 'report.csv'}],
                )

            # Case D (Persisted branch catalog A -> B -> A revert across turns, ordered by branch messages)
            from veronica.agent_tool_loop import AgentToolLoopMixin
            orig_get_session = AgentToolLoopMixin.get_session
            branch_messages = [
                {'entry_id': 'ent-1', 'role': 'tool'},
                {'entry_id': 'ent-2', 'role': 'tool'},
            ]

            def _get_session_with_branch_messages(runner_self, *args, **kwargs):
                real_sess = orig_get_session(runner_self, *args, **kwargs)
                return {**real_sess, 'messages': branch_messages}

            mock_catalog_rows = [
                # Intentionally out of order to verify ordering by branch message position
                {'entry_id': 'ent-2', 'status': 'available', 'path': '/mnt/user-data/outputs/report.csv', 'byte_length': 3, 'sha256': sha_v2},
                {'entry_id': 'ent-1', 'status': 'available', 'path': '/mnt/user-data/outputs/report.csv', 'byte_length': 3, 'sha256': sha_v1},
            ]
            with patch('veronica.artifact_delivery.ArtifactDelivery.catalog', return_value=mock_catalog_rows), \
                 patch('veronica.agent_tool_loop.AgentToolLoopMixin.get_session', new=_get_session_with_branch_messages), \
                 patch('veronica.artifact_delivery.ArtifactDelivery.present') as mock_present_hist:
                mock_present_hist.return_value = {
                    'files': [{
                        'delivery_id': 'del_v4',
                        'path': '/mnt/user-data/outputs/report.csv',
                        'status': 'available',
                        'byte_length': 3,
                        'sha256': sha_v1,
                    }]
                }
                # Workspace holds A ('100'), latest persisted catalog entry (ent-2) is B ('200') -> MUST deliver!
                res_hist_revert = orig_present_closure(
                    turn_id='wo-1-turn-0004',
                    call_id='h-hist-rev',
                    execution_id='e-4',
                    already_presented=(),
                )
                self.assertIsNotNone(res_hist_revert)
                self.assertEqual(mock_present_hist.call_count, 1)
                # Workspace matches latest persisted catalog entry B ('200') -> skipped cleanly!
                file_store['/mnt/user-data/outputs/report.csv'] = b'200'
                res_hist_same = orig_present_closure(
                    turn_id='wo-1-turn-0005',
                    call_id='h-hist-same',
                    execution_id='e-5',
                    already_presented=(),
                )
                self.assertIsNone(res_hist_same)


if __name__ == '__main__':
    unittest.main()
