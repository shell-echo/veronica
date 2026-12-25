"""Unit tests for non-root sandbox fast-fail guard and shell-echo/sandbox lifecycle client methods."""

from __future__ import annotations

import tempfile
import time
import unittest
from typing import Any, Dict, List, Tuple

from veronica.adapters.sandbox_boundary import SandboxBoundaryError, ShellEchoSandboxAdapter
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
from veronica.adapters.tool_result_store import ToolResultStore
from veronica.tool_execution_guard import (
    ToolExecutionGuard,
    detect_disallowed_sandbox_command,
    detect_sandbox_env_constraint_from_result,
)


class SandboxCommandConstraintDetectionTests(unittest.TestCase):
    def test_detects_mutating_system_package_and_privilege_commands_including_wrappers(self) -> None:
        samples = [
            ('apt-get update && apt-get install -y wkhtmltopdf', 'apt'),
            ('apt -o Dpkg::Options::=--force-confnew install -y python3-weasyprint', 'apt'),
            ('DEBIAN_FRONTEND=noninteractive apt-get -qq install -y pandoc', 'apt'),
            ('env FOO=bar /usr/bin/apt-get install -y curl', 'apt'),
            ('command "apt-get" install -y jq', 'apt'),
            ('echo $(apt-get install -y foo)', 'apt'),
            ('sudo apt-get install -y ffmpeg', 'sudo'),
            ('/usr/bin/sudo ls /root', 'sudo'),
            ('apk add --no-cache chromium', 'apk'),
            ('yum install -y libreoffice', 'yum/dnf'),
            ('dnf --enablerepo=epel install -y poppler-utils', 'yum/dnf'),
            ('dpkg -i foo.deb', 'dpkg'),
            ('rpm -ivh foo.rpm', 'rpm'),
            ('pacman -S --noconfirm graphviz', 'pacman'),
            ('zypper install -y jq', 'zypper'),
            ('brew install pandoc', 'brew'),
            ('systemctl restart nginx', 'service-mgmt'),
            ('echo hi && sudo ls /root', 'sudo'),
            ('cat <<EOF\n$(apt-get install -y x)\nEOF', 'apt'),
        ]
        for cmd, expected_tool in samples:
            res = detect_disallowed_sandbox_command(cmd)
            self.assertIsNotNone(res, f'Expected detection for: {cmd}')
            assert res is not None
            self.assertEqual(res[0], 'nonroot-system-package')
            self.assertEqual(res[1], expected_tool)

    def test_allows_readonly_queries_comments_quoted_text_and_heredocs(self) -> None:
        safe_cmds = [
            'dpkg -l | grep python',
            'dpkg -I pkg.deb',
            'rpm -qa',
            'rpm -qi bash',
            'pacman -Ss foo',
            'apt-get -s install curl',
            'apt-cache policy python3',
            'sudo-helper --version',
            'echo hi # comment; sudo ls /root',
            'which apt-get || true',
            'python3 -c "print(\'apt-get install foo\')"',
            'echo "sudo apt-get install -y bar" > /mnt/user-data/workspace/note.txt',
            'echo "not a heredoc <<EOF" && echo safe',
            'grep -rn "apt-get install" /mnt/user-data/workspace/',
            "cat <<'EOF' > /mnt/user-data/workspace/README.md\nRun apt-get install -y foo locally\n$(sudo ls)\nEOF",
            'echo "hello\u2028sudo ls"',
            'pip install --user pypdf',
            'python3 -m venv /mnt/user-data/workspace/.venv',
        ]
        for cmd in safe_cmds:
            self.assertIsNone(detect_disallowed_sandbox_command(cmd), f'False positive on safe cmd: {cmd}')

    def test_linear_time_with_many_quoted_env_assignments_no_redos(self) -> None:
        # Regression for P1-01: 60 quoted env assignments followed by a benign command must run in <50ms.
        prefix = ' '.join(f'VAR_{i}="val_{i}"' for i in range(60))
        cmd = f'{prefix} python3 -c "print(123)"'
        t0 = time.perf_counter()
        self.assertIsNone(detect_disallowed_sandbox_command(cmd))
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertLess(elapsed_ms, 50.0, f'Parser too slow ({elapsed_ms:.2f} ms)')

    def test_sandbox_exec_intercepts_before_container_call_with_zero_execs(self) -> None:
        exec_calls: List[dict] = []

        def fake_exec(**kwargs: Any) -> Dict[str, Any]:
            exec_calls.append(kwargs)
            return {'exec': {'capability': 'coding', 'result': {'exit_code': 0, 'stdout': 'ok', 'stderr': ''}}}

        with tempfile.TemporaryDirectory() as tmp:
            dispatch = build_autonomous_tool_dispatcher(
                sandbox_ops={'exec': fake_exec},
                on_plan_update=lambda p: p,
                fallback_executor=lambda name, args: {'ok': False, 'error': f'unknown:{name}'},
                enable_sandbox=True,
                enable_planner=True,
                result_store=ToolResultStore(tmp).session('t1', 's1', 'e1'),
            )

            res = dispatch('sandbox_exec', {'command': 'apt-get update && apt-get install -y pandoc'})
            self.assertFalse(res['ok'])
            self.assertEqual(res['error'], 'sandbox-nonroot-system-package-disallowed')
            self.assertEqual(res['blocked_command'], 'apt')
            self.assertIn('/mnt/user-data/workspace', res['guidance'])
            self.assertIn('replan_hint', res)
            self.assertEqual(len(exec_calls), 0)

            ok_res = dispatch('sandbox_exec', {'command': 'python3 -c "print(1+1)"'})
            self.assertTrue(ok_res['ok'])
            self.assertEqual(len(exec_calls), 1)

    def test_guard_progress_resets_env_counter_and_never_masks_stagnation_block(self) -> None:
        guard = ToolExecutionGuard(no_progress_window=4, no_progress_threshold=4)

        # Two env warnings interrupted by genuine progress must reset the env streak (P2-04).
        args1 = {'command': 'apt-get install -y wkhtmltopdf'}
        dec1 = guard.after_result('sandbox_exec', args1, {
            'ok': False, 'error': 'sandbox-nonroot-system-package-disallowed', 'blocked_command': 'apt',
        })
        self.assertEqual(dec1.action, 'warning')
        self.assertEqual(dec1.attempts, 1)

        # Genuine progress resets consecutive env constraint count
        guard.after_result('sandbox_write_file', {'path': '/mnt/user-data/workspace/a.py'}, {
            'ok': True, 'path': '/mnt/user-data/workspace/a.py', 'sha256': 'a' * 64,
        })
        args2 = {'command': 'apk add chromium'}
        dec2 = guard.after_result('sandbox_exec', args2, {
            'ok': False, 'error': 'sandbox-nonroot-system-package-disallowed', 'blocked_command': 'apk',
        })
        self.assertEqual(dec2.action, 'warning')
        self.assertEqual(dec2.attempts, 1)

        # P2-05: Stagnation block takes precedence over an env warning!
        guard2 = ToolExecutionGuard(no_progress_window=4, no_progress_threshold=10)
        for i in range(3):
            guard2.after_result('sandbox_exec', {'command': f'echo {i}'}, {'ok': True, 'exit_code': 0, 'stdout': ''})
        dec_stag = guard2.after_result('sandbox_exec', {'command': 'apt-get install -y foo'}, {
            'ok': False, 'error': 'sandbox-nonroot-system-package-disallowed', 'blocked_command': 'apt',
        })
        self.assertEqual(dec_stag.action, 'blocked')
        self.assertEqual(dec_stag.reason, 'no-effective-progress')

    def test_guard_blocks_repeated_variant_system_pkg_attempts_before_dispatch(self) -> None:
        guard = ToolExecutionGuard()
        args1 = {'command': 'apt-get install -y wkhtmltopdf'}
        self.assertEqual(guard.before_dispatch('sandbox_exec', args1).action, 'allow')
        dec1 = guard.after_result('sandbox_exec', args1, {
            'ok': False, 'error': 'sandbox-nonroot-system-package-disallowed', 'blocked_command': 'apt',
        })
        self.assertEqual(dec1.action, 'warning')

        args2 = {'command': 'apk add chromium'}
        dec2 = guard.after_result('sandbox_exec', args2, {
            'ok': False, 'error': 'sandbox-nonroot-system-package-disallowed', 'blocked_command': 'apk',
        })
        self.assertEqual(dec2.action, 'warning')
        self.assertEqual(dec2.attempts, 2)

        args3 = {'command': 'dnf install -y libreoffice'}
        pre3 = guard.before_dispatch('sandbox_exec', args3)
        self.assertEqual(pre3.action, 'blocked')
        self.assertEqual(pre3.reason, 'sandbox-env-constraint-loop')

    def test_post_exec_readonly_fs_and_strict_offline_pip_detection(self) -> None:
        c1 = detect_sandbox_env_constraint_from_result(
            'sandbox_exec',
            {'command': 'touch /usr/local/bin/tool'},
            {'ok': False, 'exit_code': 1, 'stderr': "touch: cannot touch '/usr/local/bin/tool': Read-only file system"},
        )
        self.assertEqual(c1, ('nonroot-readonly-fs', 'permission-or-readonly-fs'))

        # Typo / nonexistent package without network error must NOT be classified as offline
        c_typo = detect_sandbox_env_constraint_from_result(
            'sandbox_exec',
            {'command': 'pip install --user non_existent_pkg_xyz'},
            {'ok': False, 'exit_code': 1, 'stderr': 'ERROR: No matching distribution found for non_existent_pkg_xyz'},
        )
        self.assertIsNone(c_typo)

        # True DNS / connection failure on pip install IS classified as offline
        c2 = detect_sandbox_env_constraint_from_result(
            'sandbox_exec',
            {'command': 'pip install --user weasyprint'},
            {'ok': False, 'exit_code': 1, 'stderr': 'NewConnectionError: Failed to establish a new connection: Temporary failure in name resolution'},
        )
        self.assertEqual(c2, ('offline-package-install', 'package-registry-unreachable'))

        # Stdout mentioning Read-only file system without stderr error is ignored
        c_stdout = detect_sandbox_env_constraint_from_result(
            'sandbox_exec',
            {'command': 'grep Read-only doc.txt'},
            {'ok': False, 'exit_code': 1, 'stdout': 'Read-only file system', 'stderr': ''},
        )
        self.assertIsNone(c_stdout)


class SandboxLifecycleClientTests(unittest.TestCase):
    def _make_stub_adapter(self) -> Tuple[ShellEchoSandboxAdapter, List[Tuple[str, str, Any]]]:
        calls: List[Tuple[str, str, Any]] = []
        adapter = ShellEchoSandboxAdapter('http://127.0.0.1:8081', bearer_token='test-token')

        def fake_request(method: str, path: str, *, body: Any = None, extra_headers: Any = None):
            calls.append((method, path, body))
            if path.endswith('/hibernate'):
                return {'workspace_id': 'vrn-abc', 'state': 'HIBERNATED', 'hibernation_generation': 1}, {}
            if path.endswith('/hydrate'):
                return {'workspace_id': 'vrn-abc', 'state': 'READY', 'hibernation_generation': 1}, {}
            if path.endswith('/hibernation'):
                return {'workspace_id': 'vrn-abc', 'state': 'HIBERNATED', 'hibernation_generation': 1}, {}
            if path.endswith('/erase'):
                return {
                    'receipt_id': 'rcpt-1',
                    'workspace_id': 'vrn-abc',
                    'workspace_generation': 2,
                    'state': 'ERASED',
                    'remaining_volumes': 0,
                    'remaining_snapshots': 0,
                    'digest_sha256': 'a' * 64,
                }, {}
            if '/erasure' in path:
                return {'workspace_id': 'vrn-abc', 'workspace_generation': 2, 'state': 'ERASED'}, {}
            if '/metering/events' in path:
                return {'records': [], 'next_seq': 10, 'has_more': False, 'stats': {'pending': 0}}, {}
            if path.endswith('/metering/ack'):
                return {'acknowledged': True, 'stats': {'pending': 0}}, {}
            return {}, {}

        adapter._request = fake_request  # type: ignore[method-assign]
        return adapter, calls

    def test_hibernation_erasure_and_metering_wire_contract(self) -> None:
        adapter, calls = self._make_stub_adapter()

        h = adapter.hibernate_workspace('vrn-abc', expected_generation=2)
        self.assertEqual(h['state'], 'HIBERNATED')
        self.assertEqual(calls[-1], ('POST', '/composable/workspaces/vrn-abc/hibernate', {'expected_generation': 2}))

        hy = adapter.hydrate_workspace('vrn-abc', expected_generation=1)
        self.assertEqual(hy['state'], 'READY')
        self.assertEqual(calls[-1], ('POST', '/composable/workspaces/vrn-abc/hydrate', {'expected_generation': 1}))

        hs = adapter.get_hibernation_status('vrn-abc')
        self.assertEqual(hs['hibernation_generation'], 1)

        er = adapter.erase_workspace('vrn-abc', expected_generation=2, kms_key_id='kms-key-1')
        self.assertEqual(er['receipt_id'], 'rcpt-1')
        self.assertEqual(er['state'], 'ERASED')
        self.assertEqual(
            calls[-1],
            ('POST', '/composable/workspaces/vrn-abc/erase', {'expected_generation': 2, 'kms_key_id': 'kms-key-1'}),
        )

        es = adapter.get_erasure_status('vrn-abc', generation=2)
        self.assertEqual(es['state'], 'ERASED')
        self.assertEqual(calls[-1], ('GET', '/composable/workspaces/vrn-abc/erasure?generation=2', None))

        me = adapter.read_metering_events(after_seq=5, limit=100)
        self.assertEqual(me['next_seq'], 10)

        ack = adapter.ack_metering_events(10)
        self.assertTrue(ack['acknowledged'])

    def test_rejects_invalid_inputs_and_malformed_upstream_dtos(self) -> None:
        adapter, _ = self._make_stub_adapter()
        # Rejects `..` in workspace ID, missing/out-of-range uint64, non-str/oversized UTF-8 KMS ID
        with self.assertRaises(ValueError):
            adapter.hibernate_workspace('vrn..bad')
        with self.assertRaises(ValueError):
            adapter.hibernate_workspace('vrn-abc', expected_generation=(1 << 64))
        with self.assertRaises(TypeError):
            adapter.erase_workspace('vrn-abc')  # type: ignore[call-arg]
        with self.assertRaises(ValueError):
            adapter.erase_workspace('vrn-abc', expected_generation=0)
        with self.assertRaises(ValueError):
            adapter.erase_workspace('vrn-abc', expected_generation=1, kms_key_id='你' * 100)
        with self.assertRaises(ValueError):
            adapter.erase_workspace('vrn-abc', expected_generation=1, kms_key_id=123)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            adapter.read_metering_events(after_seq=(1 << 64))
        with self.assertRaises(ValueError):
            adapter.ack_metering_events(0)

        # Rejects malformed/mismatched upstream erasure receipt (generation mismatch / remaining volumes)
        bad_adapter = ShellEchoSandboxAdapter('http://127.0.0.1:8081', bearer_token='test-token')
        bad_adapter._request = lambda *a, **kw: (  # type: ignore[method-assign]
            {'receipt_id': 'r1', 'workspace_id': 'vrn-abc', 'workspace_generation': 99, 'state': 'ERASED', 'digest_sha256': 'a' * 64},
            {},
        )
        with self.assertRaises(SandboxBoundaryError):
            bad_adapter.erase_workspace('vrn-abc', expected_generation=2)

        bad_ack = ShellEchoSandboxAdapter('http://127.0.0.1:8081', bearer_token='test-token')
        bad_ack._request = lambda *a, **kw: ({'acknowledged': False}, {})  # type: ignore[method-assign]
        with self.assertRaises(SandboxBoundaryError):
            bad_ack.ack_metering_events(1)


if __name__ == '__main__':
    unittest.main()
