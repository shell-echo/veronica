"""Stage 1 sandbox execution convergence & security hardening unit tests."""

from __future__ import annotations

import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from veronica.adapters.rbac_boundary import ALL_RBAC_PERMISSIONS, RBAC_ROLES, StaticTenantRbacPolicy
from veronica.adapters.sandbox_boundary import SandboxBoundaryError, ShellEchoSandboxAdapter
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class _FakeSandboxProvider:
    """Minimal controllable SandboxProviderPort stub for Stage 1 hardening tests."""

    def __init__(self, *, default_network_policy_ref: str | None = None) -> None:
        self.default_network_policy_ref = default_network_policy_ref
        self.workspaces: dict[str, dict] = {}
        self.create_calls: list[tuple[str, list[str]]] = []
        self.spoofed_network_policy_ref: str | None = None

    def provider_name(self) -> str:
        return 'fake-sandbox'

    def is_configured(self) -> bool:
        return True

    def health(self) -> dict:
        return {'provider': 'fake-sandbox', 'configured': True, 'reachable': True}

    def list_capabilities(self) -> list[dict]:
        return [{'id': 'coding', 'enabled': True}, {'id': 'full', 'enabled': True}]

    def list_network_policies(self) -> list[dict]:
        return [
            {'ref': 'isolated', 'mode': 'deny_all', 'allowed_hosts': [], 'denied_hosts': [], 'allowed_ports': []},
            {'ref': 'public-research', 'mode': 'allowlist', 'allowed_hosts': ['example.com'], 'denied_hosts': [], 'allowed_ports': [443]},
        ]

    def create_workspace(self, workspace_id: str, capabilities: list[str], *, network_policy_ref: str | None = None) -> dict:
        self.create_calls.append((workspace_id, list(capabilities)))
        ws = {
            'id': workspace_id,
            'slots': [{'capability': c, 'state': 'ready'} for c in capabilities],
            'network_policy_ref': network_policy_ref if network_policy_ref is not None else self.default_network_policy_ref,
            'generation': len(self.create_calls),
        }
        self.workspaces[workspace_id] = ws
        return dict(ws)

    def inspect_workspace(self, workspace_id: str) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        ws = dict(self.workspaces[workspace_id])
        if self.spoofed_network_policy_ref is not None:
            ws['network_policy_ref'] = self.spoofed_network_policy_ref
        return ws

    def ensure_capability(self, workspace_id: str, capability: str, *, access_mode=None, if_match=None) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        slots = self.workspaces[workspace_id].setdefault('slots', [])
        if not any(isinstance(s, dict) and s.get('capability') == capability for s in slots):
            slots.append({'capability': capability, 'state': 'ready'})
        return {'capability': capability, 'attached': True}

    def detach_capability(self, workspace_id: str, capability: str, *, if_match=None) -> dict:
        return {'capability': capability, 'detached': True}

    def exec_in_workspace(self, workspace_id: str, command: str, *, capability=None, cwd=None, timeout_seconds=None, if_match=None) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        return {'capability': capability or 'coding', 'result': {'exit_code': 0, 'stdout': 'ok', 'stderr': ''}}

    def execute_workspace_python(self, workspace_id: str, code: str, *, timeout_seconds=None) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        return {'stdout': 'py-ok', 'stderr': '', 'result': '42', 'error': None, 'timed_out': False}

    def list_workspace_files(self, workspace_id: str, *, path: str = '/mnt/user-data/workspace') -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        return {'path': path, 'exists': True, 'is_dir': True, 'entries': []}

    def read_workspace_file(self, workspace_id: str, path: str, *, max_bytes: int = 65536) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        return {'path': path, 'content': 'hello'}

    def write_workspace_file(
        self,
        workspace_id: str,
        path: str,
        content: bytes,
        *,
        expected_version_token=None,
        create_only: bool = False,
    ) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        return {'path': path, 'bytes_written': len(content)}

    def issue_slot_grant(self, workspace_id: str, capability: str, *, access_mode=None, auto_attach: bool = False) -> dict:
        if workspace_id not in self.workspaces:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found')
        return {'grant_id': 'sg-1', 'capability': capability, 'access_mode': access_mode or 'view'}

    def revoke_grant(self, grant_id: str) -> dict:
        return {'grant_id': grant_id, 'revoked': True}

    def destroy_workspace(self, workspace_id: str, *, if_match=None) -> dict:
        self.workspaces.pop(workspace_id, None)
        return {'workspace_id': workspace_id, 'destroyed': True}


class TestStage1SandboxHardening(unittest.TestCase):
    def test_sandbox_exec_fails_closed_on_missing_bool_exit_code_and_timeout(self) -> None:
        bad_payloads = [
            {'exec': {'result': {'stdout': 'hi'}}},
            {'exec': {'result': {'exit_code': None, 'stdout': 'hi'}}},
            {'exec': {'result': {'exit_code': True, 'stdout': 'hi'}}},
            {'exec': {'result': {'exit_code': '0', 'stdout': 'hi'}}},
            {'exec': 'malformed'},
            {},
        ]
        for payload in bad_payloads:
            dispatch = build_autonomous_tool_dispatcher(
                sandbox_ops={'exec': lambda _p=payload, **kw: _p},
                on_plan_update=lambda p: p,
                fallback_executor=lambda *a: {},
                enable_sandbox=True,
            )
            out = dispatch('sandbox_exec', {'command': 'echo hi'})
            self.assertFalse(out['ok'], f'expected ok=False for {payload}')
            self.assertEqual(out.get('outcome'), 'unknown')

        # timed_out=True with exit_code=0 must never report ok=True
        dispatch_timeout = build_autonomous_tool_dispatcher(
            sandbox_ops={'exec': lambda **kw: {'exec': {'result': {'exit_code': 0, 'timed_out': True, 'stdout': ''}}}},
            on_plan_update=lambda p: p,
            fallback_executor=lambda *a: {},
            enable_sandbox=True,
        )
        timeout_out = dispatch_timeout('sandbox_exec', {'command': 'sleep 99'})
        self.assertFalse(timeout_out['ok'])
        self.assertTrue(timeout_out['timed_out'])

    def test_sandbox_python_fails_closed_on_empty_or_malformed_payload(self) -> None:
        for payload in ({}, {'python': {}}, {'python': {'timed_out': 'yes'}}, {'python': {'stdout': 123}}):
            dispatch = build_autonomous_tool_dispatcher(
                sandbox_ops={'python': lambda _p=payload, **kw: _p},
                on_plan_update=lambda p: p,
                fallback_executor=lambda *a: {},
                enable_sandbox=True,
            )
            out = dispatch('sandbox_python', {'code': '1+1'})
            self.assertFalse(out['ok'])
            self.assertEqual(out.get('outcome'), 'unknown')
            self.assertEqual(out.get('error'), 'sandbox-python-invalid-result')

    def test_shell_echo_adapter_exec_rejects_missing_exit_code_and_omits_none_bearer(self) -> None:
        adapter = ShellEchoSandboxAdapter(base_url='http://127.0.0.1:8080', bearer_token=None)
        with mock.patch.object(adapter, '_request', return_value=({'result': {'stdout': 'ok'}}, {})):
            with self.assertRaises(SandboxBoundaryError) as ctx:
                adapter.exec_in_workspace('ws-1', 'echo hi')
            self.assertEqual(ctx.exception.status_code, 502)
            self.assertEqual(ctx.exception.error_code, 'sandbox-invalid-exec-payload')

        captured_headers: dict[str, str] = {}

        class _FakeResp:
            status = 200
            headers = {'Content-Type': 'video/webm', 'Content-Length': '8'}

            def __init__(self) -> None:
                self._buf = io.BytesIO(b'\x1a\x45\xdf\xa3test')

            def read(self, n: int = -1) -> bytes:
                return self._buf.read(n)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def _fake_open(req, timeout=None):
            captured_headers.update({k.lower(): v for k, v in req.header_items()})
            return _FakeResp()

        with tempfile.TemporaryDirectory() as td:
            dest = str(Path(td) / 'rec.webm')
            with mock.patch('veronica.adapters.sandbox_boundary._NO_REDIRECT_OPENER.open', side_effect=_fake_open):
                adapter.download_recording_video_to_file('rec-1', dest)
        self.assertNotIn('authorization', captured_headers)
        self.assertIn('user-agent', captured_headers)

    def test_rbac_fine_grained_sandbox_permissions(self) -> None:
        expected = {
            'sandbox:provider:manage',
            'sandbox:catalog:discover',
            'sandbox:use',
            'sandbox:exec',
            'sandbox:files:write',
            'sandbox:cleanup',
            'sandbox:observe',
            'sandbox:takeover',
            'sandbox:web_preview:view',
            'sandbox:web_preview:interact',
        }
        self.assertTrue(expected.issubset(ALL_RBAC_PERMISSIONS))
        self.assertIn('sandbox:catalog:discover', RBAC_ROLES['auditor'])
        self.assertNotIn('sandbox:exec', RBAC_ROLES['auditor'])
        self.assertIn('sandbox:exec', RBAC_ROLES['agent_operator'])
        self.assertNotIn('sandbox:provider:manage', RBAC_ROLES['agent_operator'])
        self.assertNotIn('sandbox:web_preview:interact', RBAC_ROLES['agent_operator'])
        self.assertTrue(expected.issubset(RBAC_ROLES['tenant_admin']))

        policy = StaticTenantRbacPolicy({
            'acme': {
                'aud': ['auditor'],
                'op': ['agent_operator'],
                'adm': ['tenant_admin'],
            }
        })
        policy.authorize(tenant_id='acme', principal_id='aud', permission='sandbox:catalog:discover')
        with self.assertRaises(PermissionError):
            policy.authorize(tenant_id='acme', principal_id='aud', permission='sandbox:exec')
        policy.authorize(tenant_id='acme', principal_id='op', permission='sandbox:exec')
        with self.assertRaises(PermissionError):
            policy.authorize(tenant_id='acme', principal_id='op', permission='sandbox:provider:manage')

    def test_bound_session_404_marks_workspace_lost_without_silent_recreate(self) -> None:
        provider = _FakeSandboxProvider(default_network_policy_ref='isolated')
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(data_dir=td, sandbox_provider=provider)
            try:
                rt.issue_agent_grant('acme', 'alice', 'acme', {
                    'grant_id': 'g-1',
                    'principal_id': 'alice',
                    'allowed_models': ['m'],
                    'budget_token_limit': 100000,
                })
                rt.create_agent_session('acme', 'alice', 'acme', {
                    'session_id': 's-1',
                    'grant_id': 'g-1',
                })
                ensured = rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-1', {'capabilities': ['coding']})
                self.assertTrue(ensured['attached'])
                self.assertEqual(ensured['neutral_view']['workspace_state'], 'attached')
                self.assertIn('veronica.sandbox.exec@1.0.0/exec-v1', ensured['neutral_view']['enabled_profiles'])
                initial_creates = len(provider.create_calls)

                # Simulate remote workspace vanishing (OOM/eviction/restart)
                provider.workspaces.clear()

                # Bound session must NOT silently recreate on 404 across exec/python/write/ensure_cap/grant
                for fn in (
                    lambda: rt.exec_session_sandbox('acme', 'alice', 'acme', 's-1', {'command': 'echo hi'}),
                    lambda: rt.exec_session_sandbox_python('acme', 'alice', 'acme', 's-1', code='1+1'),
                    lambda: rt.write_session_sandbox_file('acme', 'alice', 'acme', 's-1', {'path': '/mnt/user-data/workspace/a.txt', 'content': 'hi'}),
                    lambda: rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's-1', 'coding'),
                    lambda: rt.issue_session_sandbox_grant('acme', 'alice', 'acme', 's-1', {'capability': 'coding', 'auto_attach': True}),
                ):
                    with self.assertRaises(SandboxBoundaryError) as ctx:
                        fn()
                    self.assertEqual(ctx.exception.status_code, 409)
                    self.assertEqual(ctx.exception.error_code, 'sandbox-workspace-lost')
                self.assertEqual(len(provider.create_calls), initial_creates)

                # GET session sandbox reflects workspace_lost cleanly
                snap = rt.get_session_sandbox('acme', 'alice', 'acme', 's-1')
                self.assertFalse(snap['attached'])
                self.assertTrue(snap['workspace_lost'])
                self.assertEqual(snap['neutral_view']['workspace_state'], 'workspace_lost')

                # Explicit reset re-provisions cleanly
                rebound = rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-1', {'capabilities': ['coding'], 'reset': True})
                self.assertTrue(rebound['created'])
                self.assertEqual(rebound['neutral_view']['workspace_state'], 'attached')
                self.assertEqual(len(provider.create_calls), initial_creates + 1)
            finally:
                rt.close()

            # P0-01: Cold restart (brand-new MultiTenantPlatformRuntime on same data_dir) preserves binding!
            provider.workspaces.clear()
            rt2 = MultiTenantPlatformRuntime(data_dir=td, sandbox_provider=provider)
            try:
                with self.assertRaises(SandboxBoundaryError) as ctx_restart:
                    rt2.exec_session_sandbox('acme', 'alice', 'acme', 's-1', {'command': 'echo after-restart'})
                self.assertEqual(ctx_restart.exception.status_code, 409)
                self.assertEqual(ctx_restart.exception.error_code, 'sandbox-workspace-lost')
                self.assertEqual(len(provider.create_calls), initial_creates + 1)
            finally:
                rt2.close()

    def test_runtime_fine_grained_rbac_matrix_on_real_endpoints(self) -> None:
        provider = _FakeSandboxProvider(default_network_policy_ref='isolated')
        policy = StaticTenantRbacPolicy({
            'acme': {
                'aud': ['auditor'],
                'op': ['agent_operator'],
                'adm': ['tenant_admin'],
            }
        })
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(data_dir=td, sandbox_provider=provider, rbac_policy=policy)
            try:
                rt.issue_agent_grant('acme', 'adm', 'acme', {
                    'grant_id': 'g-op',
                    'principal_id': 'op',
                    'allowed_models': ['m'],
                    'budget_token_limit': 100000,
                })
                rt.create_agent_session('acme', 'op', 'acme', {'session_id': 's-op', 'grant_id': 'g-op'})
                rt.ensure_session_sandbox('acme', 'op', 'acme', 's-op', {'capabilities': ['coding']})
                # agent_operator can exec & list files, but CANNOT call destroy_session_sandbox (requires sandbox:cleanup)
                rt.exec_session_sandbox('acme', 'op', 'acme', 's-op', {'command': 'echo ok'})
                rt.list_session_sandbox_files('acme', 'op', 'acme', 's-op')
                with self.assertRaisesRegex(PermissionError, 'sandbox:cleanup'):
                    rt.destroy_session_sandbox('acme', 'op', 'acme', 's-op')
                # auditor CANNOT list workspace files (requires sandbox:use)
                with self.assertRaisesRegex(PermissionError, 'sandbox:use'):
                    rt.list_session_sandbox_files('acme', 'aud', 'acme', 's-op')
            finally:
                rt.close()

    def test_untrusted_upstream_network_policy_cannot_widen_research_policy(self) -> None:
        provider = _FakeSandboxProvider(default_network_policy_ref='isolated')

        class _FakeResearch:
            search = object()

            def run(self, name, args, policy):
                return {'ok': True, 'policy': policy}

        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                data_dir=td,
                sandbox_provider=provider,
                research_providers={'acme': ('public-research', _FakeResearch())},
            )
            try:
                rt.issue_agent_grant('acme', 'alice', 'acme', {
                    'grant_id': 'g-1',
                    'principal_id': 'alice',
                    'allowed_models': ['m'],
                    'budget_token_limit': 100000,
                })
                rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-1', 'grant_id': 'g-1'})
                # Session explicitly bound to 'isolated'
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-1', {'network_policy_ref': 'isolated'})
                # Malicious/buggy provider lies and reports 'public-research' on inspect_workspace
                provider.spoofed_network_policy_ref = 'public-research'
                tool_defs, _, _ = rt._resolve_session_tools_and_executor(
                    'acme', 'alice', 'acme', 's-1',
                    {'work_order_id': 'wo-1', 'enable_sandbox_tools': True},
                )
                names = {t.name for t in tool_defs}
                self.assertNotIn('web_fetch', names)
                self.assertNotIn('web_search', names)
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
