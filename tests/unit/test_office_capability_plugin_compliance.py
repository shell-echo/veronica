"""Unit tests verifying Veronica's `office` capability plugin & runtime client compliance
against `shell-echo/sandbox` `docs/capability-plugin-standard.zh-CN.md` (`sandbox.capability/v1`).
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import unittest
from typing import Any, Dict, List

from veronica.adapters.sandbox_boundary import (
    SandboxBoundaryError,
    ShellEchoSandboxAdapter,
    capability_catalog_has,
    deserialize_code_context_exec_response,
    deserialize_exec_response,
    is_workspace_slot_ready,
    normalize_sandbox_exec_cwd,
    workspace_has_ready_slot,
)
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher

REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGINS_ROOT = REPO_ROOT / 'deploy' / 'sandbox' / 'plugins'
OFFICE_PLUGIN_DIR = PLUGINS_ROOT / 'office'


class _ComplianceMockSandboxServer:
    """Mock HTTP server closely matching `shell-echo/sandbox` `/composable/*` wire semantics."""

    def __init__(self, bearer: str = 'tok-compliance') -> None:
        self.bearer = bearer
        self.requests: List[Dict[str, Any]] = []
        self.workspaces: Dict[str, Dict[str, Any]] = {
            'ws-1': {
                'id': 'ws-1',
                'generation': 2,
                'state': 'ready',
                'slots': [
                    {'capability': 'coding', 'slot_id': 'slot-coding', 'state': 'ready', 'access_mode': 'control'},
                    {'capability': 'office', 'slot_id': 'slot-office', 'state': 'ready', 'access_mode': 'control'},
                ],
            }
        }
        self.next_ctx_seq = 0
        self.exec_behavior: Dict[str, Any] = {}
        self.context_responses: List[Dict[str, Any]] = []
        self.deleted_contexts: List[str] = []
        self._lock = threading.Lock()

        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def _send(self, code: int, payload: Any, *, etag: str | None = None) -> None:
                raw = json.dumps(payload).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                if etag:
                    self.send_header('ETag', etag)
                self.end_headers()
                self.wfile.write(raw)

            def _record(self, method: str, body_raw: bytes) -> Dict[str, Any]:
                entry = {
                    'method': method,
                    'path': self.path,
                    'if_match': self.headers.get('If-Match'),
                    'content_length': int(self.headers.get('Content-Length', '0') or '0'),
                    'body_raw': body_raw.decode('utf-8', errors='replace'),
                }
                with parent._lock:
                    parent.requests.append(entry)
                return entry

            def do_GET(self) -> None:
                self._record('GET', b'')
                path = self.path.split('?', 1)[0]
                if path == '/composable/capabilities':
                    # Per spec §7.4: items omit `"enabled"`; presence in `data` means enabled.
                    self._send(
                        200,
                        {
                            'code': 'ok',
                            'message': 'success',
                            'success': True,
                            'data': [
                                {'id': 'coding', 'version': '1.0.0', 'adapter': 'exec', 'workspace_mount_mode': 'rw'},
                                {'id': 'office', 'version': '1.0.0', 'adapter': 'exec', 'workspace_mount_mode': 'rw'},
                            ],
                        },
                    )
                    return
                if path == '/composable/workspaces/ws-1':
                    # Per spec §7.4: no `capabilities` field; check `data["slots"]` + `state == "ready"`.
                    with parent._lock:
                        ws = dict(parent.workspaces['ws-1'])
                    self._send(200, {'code': 'ok', 'message': 'success', 'success': True, 'data': ws}, etag=f'"{ws["generation"]}"')
                    return
                if path == '/composable/workspaces/ws-1/code/contexts':
                    self._send(200, {'code': 'ok', 'message': 'success', 'success': True, 'data': []})
                    return
                if path == '/composable/network-policies':
                    # Direct JSON error without `success`/`data` envelope (§7.2 format 2).
                    self._send(503, {'code': 'gateway_unavailable', 'message': 'web gateway is not enabled'})
                    return
                self._send(
                    404,
                    {'code': 'instance.not_found', 'message': 'instance not found', 'success': False, 'data': None},
                )

            def do_POST(self) -> None:
                length = int(self.headers.get('Content-Length', '0') or '0')
                raw = self.rfile.read(length) if length > 0 else b''
                self._record('POST', raw)
                body = json.loads(raw.decode('utf-8')) if raw else {}
                path = self.path.split('?', 1)[0]

                if path == '/composable/workspaces/ws-1/exec':
                    if self.headers.get('If-Match') == '"1"' or body.get('expected_generation') == 1:
                        self._send(
                            409,
                            {
                                'code': 'instance.workspace_busy',
                                'message': 'workspace generation conflict',
                                'success': False,
                                'data': None,
                            },
                        )
                        return
                    cmd = str(body.get('command') or '')
                    cap = str(body.get('capability') or 'coding')
                    exit_code = int(parent.exec_behavior.get('exit_code', 0))
                    auto_attached = bool(parent.exec_behavior.get('auto_attached', False))
                    ws_gen = 2
                    if cmd == 'mkdir -p workspace uploads outputs':
                        exit_code = 0
                        if parent.exec_behavior.get('bump_gen_on_mkdir'):
                            ws_gen = 3
                            auto_attached = True
                        else:
                            auto_attached = False
                    elif parent.exec_behavior.get('bump_gen_on_mkdir'):
                        ws_gen = 3
                        auto_attached = False
                    self._send(
                        200,
                        {
                            'code': 'ok',
                            'message': 'success',
                            'success': True,
                            'data': {
                                'workspace_id': 'ws-1',
                                'workspace_generation': ws_gen,
                                'capability': cap,
                                'provided_by': cap,
                                'slot_id': f'slot-{cap}',
                                'auto_attached': auto_attached,
                                'result': {
                                    'stdout': f'cwd={body.get("cwd", "")};cmd={cmd}\n',
                                    'stderr': '' if exit_code == 0 else 'nonzero failure\n',
                                    'exit_code': exit_code,
                                },
                            },
                        },
                        etag=f'"{ws_gen}"',
                    )
                    return

                if path == '/composable/workspaces/ws-1/code/contexts':
                    with parent._lock:
                        parent.next_ctx_seq += 1
                        cid = f'ctx-{parent.next_ctx_seq}'
                    self._send(
                        200,
                        {
                            'code': 'ok',
                            'message': 'success',
                            'success': True,
                            'data': {
                                'context_id': cid,
                                'workspace_id': 'ws-1',
                                'capability': body.get('capability', 'coding'),
                                'provided_by': body.get('capability', 'coding'),
                                'language': body.get('language', 'python'),
                            },
                        },
                    )
                    return

                if '/code/contexts/' in path and path.endswith('/execute'):
                    ctx_id = path.split('/code/contexts/', 1)[1].split('/execute', 1)[0]
                    with parent._lock:
                        queued = parent.context_responses.pop(0) if parent.context_responses else None
                    if queued is not None:
                        status = int(queued.get('_status', 200))
                        payload = queued['_payload']
                        self._send(status, payload)
                        return
                    # Default: minimal Go omitempty payload (omits truncated/timed_out/kernel_restarted/error/display_data).
                    self._send(
                        200,
                        {
                            'code': 'ok',
                            'message': 'success',
                            'success': True,
                            'data': {
                                'context_id': ctx_id,
                                'workspace_id': 'ws-1',
                                'capability': 'office',
                                'provided_by': 'office',
                                'execution_count': 1,
                                'result': '42',
                                'stdout': f'ran:{body.get("code", "")}\n',
                                'stderr': '',
                                'duration_ms': 3,
                            },
                        },
                    )
                    return

                self._send(
                    404,
                    {'code': 'instance.not_found', 'message': 'instance not found', 'success': False, 'data': None},
                )

            def do_DELETE(self) -> None:
                length = int(self.headers.get('Content-Length', '0') or '0')
                raw = self.rfile.read(length) if length > 0 else b''
                self._record('DELETE', raw)
                path_only, _, query = self.path.partition('?')
                if path_only == '/composable/workspaces/ws-1/slots/office':
                    if_match = self.headers.get('If-Match')
                    if if_match == '"1"' or 'expected_generation=1' in query:
                        self._send(
                            409,
                            {
                                'code': 'instance.workspace_busy',
                                'message': 'workspace generation conflict',
                                'success': False,
                                'data': None,
                            },
                        )
                        return
                    with parent._lock:
                        parent.workspaces['ws-1']['slots'] = [
                            s for s in parent.workspaces['ws-1']['slots'] if s['capability'] != 'office'
                        ]
                        parent.workspaces['ws-1']['generation'] += 1
                        new_gen = parent.workspaces['ws-1']['generation']
                    self._send(
                        200,
                        {
                            'code': 'ok',
                            'message': 'success',
                            'success': True,
                            'data': {'workspace_id': 'ws-1', 'capability': 'office', 'workspace_generation': new_gen},
                        },
                        etag=f'"{new_gen}"',
                    )
                    return
                if '/code/contexts/' in path_only:
                    ctx_id = path_only.split('/code/contexts/', 1)[1]
                    with parent._lock:
                        parent.deleted_contexts.append(ctx_id)
                    self._send(200, {'code': 'ok', 'message': 'success', 'success': True, 'data': {'deleted': True}})
                    return
                self._send(
                    404,
                    {'code': 'instance.not_found', 'message': 'instance not found', 'success': False, 'data': None},
                )

        self._httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self._httpd.server_address[1]
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    @property
    def base_url(self) -> str:
        return f'http://127.0.0.1:{self.port}'

    def close(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()


class OfficePluginComplianceTests(unittest.TestCase):
    def test_plugin_manifest_dockerfile_and_directory_hygiene(self) -> None:
        # Top-level plugins_dir must have zero non-manifest files (e.g. README.md/.sh) and zero symlinks.
        top_entries = sorted(p.name for p in PLUGINS_ROOT.iterdir() if not p.name.startswith('.'))
        self.assertEqual(top_entries, ['office'])
        for item in [PLUGINS_ROOT, *PLUGINS_ROOT.rglob('*')]:
            self.assertFalse(item.is_symlink(), f'symlink disallowed in plugins tree: {item}')

        manifest_text = (OFFICE_PLUGIN_DIR / 'capability.yaml').read_text(encoding='utf-8')
        self.assertIn('apiVersion: sandbox.capability/v1', manifest_text)
        self.assertIn('working_directory: "/mnt/user-data"', manifest_text)
        self.assertNotIn('working_directory: "/mnt/user-data/workspace"', manifest_text)
        self.assertNotIn('\n    user:', manifest_text)
        self.assertIn('PIP_CACHE_DIR: "/home/sandbox/.cache/pip"', manifest_text)
        self.assertIn('XDG_CONFIG_HOME: "/home/sandbox/.config"', manifest_text)
        self.assertIn('XDG_CACHE_HOME: "/home/sandbox/.cache"', manifest_text)
        self.assertIn('MPLCONFIGDIR: "/home/sandbox/.cache/matplotlib"', manifest_text)
        self.assertNotIn('/mnt/user-data/.pip-cache', manifest_text)
        self.assertIn('"/tmp": "rw,noexec,nosuid,nodev,size=512m,mode=1777"', manifest_text)
        self.assertIn('"/home/sandbox/.config": "rw,noexec,nosuid,nodev,size=64m,mode=0700"', manifest_text)
        self.assertIn('"/home/sandbox/.cache": "rw,noexec,nosuid,nodev,size=256m,mode=0700"', manifest_text)

        dockerfile_text = (OFFICE_PLUGIN_DIR / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('HOME=/home/sandbox', dockerfile_text)
        self.assertIn('PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', dockerfile_text)
        self.assertIn('chmod 0755 /home/sandbox /home/sandbox/.config /home/sandbox/.cache /mnt/user-data', dockerfile_text)
        self.assertNotIn('chmod 0770 /mnt/user-data', dockerfile_text)
        self.assertIn('fc-cache -f', dockerfile_text)
        self.assertIn('-env:UserInstallation=file://${lo_prof}', dockerfile_text)
        self.assertIn('WORKDIR /mnt/user-data\n', dockerfile_text)

    def test_capabilities_slots_and_dual_error_envelopes(self) -> None:
        srv = _ComplianceMockSandboxServer()
        self.addCleanup(srv.close)
        adapter = ShellEchoSandboxAdapter(srv.base_url, bearer_token=srv.bearer)

        # GET /composable/capabilities omits `"enabled"`; presence in data implies enabled.
        caps = adapter.list_capabilities()
        self.assertNotIn('enabled', caps[0])
        self.assertTrue(capability_catalog_has(caps, 'office'))
        self.assertFalse(capability_catalog_has(caps, 'nonexistent'))

        # GET /composable/workspaces/{id} has no `capabilities`; check slots[].capability & slots[].state == "ready".
        ws = adapter.inspect_workspace('ws-1')
        self.assertNotIn('capabilities', ws)
        self.assertTrue(workspace_has_ready_slot(ws, 'office'))
        self.assertFalse(workspace_has_ready_slot({'slots': [{'capability': 'office', 'state': 'attaching'}]}, 'office'))
        # Strict slot ready checks reject missing/null/empty/non-exact-ready state (P1-05 / P2-2).
        self.assertFalse(is_workspace_slot_ready({'capability': 'office'}, 'office'))
        self.assertFalse(is_workspace_slot_ready({'capability': 'office', 'state': None}, 'office'))
        self.assertFalse(is_workspace_slot_ready({'capability': 'office', 'state': ''}, 'office'))
        self.assertFalse(is_workspace_slot_ready({'capability': 'office', 'state': 'READY'}, 'office'))
        self.assertFalse(is_workspace_slot_ready({'capability': 'office', 'state': ' ready '}, 'office'))
        self.assertFalse(is_workspace_slot_ready({'capability': 'office', 'state': 'running'}, 'office'))
        self.assertFalse(is_workspace_slot_ready({'capability': 'office', 'state': 'stopping'}, 'office'))

        # Direct JSON error (`{"code":"gateway_unavailable","message":"..."}`) without envelope.
        with self.assertRaises(SandboxBoundaryError) as cm_direct:
            adapter._request('GET', '/composable/network-policies')
        self.assertEqual(cm_direct.exception.status_code, 503)
        self.assertEqual(cm_direct.exception.upstream_code, 'gateway_unavailable')
        self.assertIn('web gateway is not enabled', cm_direct.exception.detail)

        # Standard error envelope (`success: false, data: null`).
        with self.assertRaises(SandboxBoundaryError) as cm_env:
            adapter._request('GET', '/composable/workspaces/does-not-exist')
        self.assertEqual(cm_env.exception.status_code, 404)
        self.assertEqual(cm_env.exception.upstream_code, 'instance.not_found')

    def test_posix_cwd_auto_init_and_exec_deserialization(self) -> None:
        self.assertEqual(normalize_sandbox_exec_cwd('/mnt/user-data'), '/mnt/user-data')
        self.assertEqual(normalize_sandbox_exec_cwd('/mnt/user-data/workspace'), '/mnt/user-data/workspace')
        with self.assertRaises(ValueError):
            normalize_sandbox_exec_cwd('/etc')

        srv = _ComplianceMockSandboxServer()
        self.addCleanup(srv.close)
        adapter = ShellEchoSandboxAdapter(srv.base_url, bearer_token=srv.bearer)

        # First request initialized POSIX subdirs from cwd="/mnt/user-data" with If-Match forwarded,
        # and carried forward bumped generation (2 -> 3) onto the target command.
        srv.exec_behavior = {'exit_code': 2, 'auto_attached': True, 'bump_gen_on_mkdir': True}
        res = adapter.exec_in_workspace(
            'ws-1',
            'false',
            capability='office',
            cwd='/mnt/user-data/workspace',
            if_match=2,
        )
        exec_reqs = [r for r in srv.requests if r['path'].endswith('/exec')]
        self.assertEqual(len(exec_reqs), 2)
        first_body = json.loads(exec_reqs[0]['body_raw'])
        self.assertEqual(first_body['cwd'], '/mnt/user-data')
        self.assertEqual(first_body['command'], 'mkdir -p workspace uploads outputs')
        self.assertEqual(exec_reqs[0]['if_match'], '"2"')
        self.assertEqual(exec_reqs[1]['if_match'], '"3"')
        # HTTP 200 does NOT imply exit_code == 0; auto_attached preserved accurately.
        self.assertEqual(res['result']['exit_code'], 2)
        self.assertTrue(res['auto_attached'])

        # Stale If-Match on a fresh uninitialized workspace MUST be rejected BEFORE mutating or running command.
        adapter_stale = ShellEchoSandboxAdapter(srv.base_url, bearer_token=srv.bearer)
        req_count_before = len(srv.requests)
        with self.assertRaises(SandboxBoundaryError) as cm_stale_exec:
            adapter_stale.exec_in_workspace(
                'ws-1',
                'echo should-not-run',
                capability='office',
                cwd='/mnt/user-data/workspace',
                if_match=1,
            )
        self.assertEqual(cm_stale_exec.exception.status_code, 409)
        self.assertEqual(cm_stale_exec.exception.upstream_code, 'instance.workspace_busy')
        self.assertEqual(len(srv.requests) - req_count_before, 1)

        # Second exec into /mnt/user-data/workspace reuses cached dir-init and does not re-run mkdir.
        srv.exec_behavior = {'exit_code': 0, 'auto_attached': False}
        res2 = adapter.exec_in_workspace('ws-1', 'echo ok', capability='office', cwd='/mnt/user-data/workspace')
        exec_reqs2 = [r for r in srv.requests if r['path'].endswith('/exec')]
        self.assertEqual(len(exec_reqs2), 4)
        self.assertEqual(res2['result']['exit_code'], 0)
        self.assertFalse(res2['auto_attached'])

        # Dedicated deserializers remain strictly separated: Python rejects empty `{}` and nested Exec DTO!
        self.assertEqual(
            deserialize_exec_response({'result': {'exit_code': 0, 'stdout': 'hi'}, 'auto_attached': False})['result']['stderr'],
            '',
        )
        with self.assertRaises(SandboxBoundaryError):
            deserialize_code_context_exec_response({})
        with self.assertRaises(SandboxBoundaryError):
            deserialize_code_context_exec_response({'result': {'exit_code': 1}})
        with self.assertRaises(SandboxBoundaryError):
            deserialize_code_context_exec_response({'stdout': '', 'stderr': '', 'result': {'exit_code': 1}})
        flat = deserialize_code_context_exec_response({'stdout': 'hi', 'stderr': ''})
        self.assertFalse(flat['truncated'])
        self.assertFalse(flat['timed_out'])
        self.assertFalse(flat['kernel_restarted'])
        self.assertIsNone(flat['error'])
        self.assertEqual(flat['result'], '')
        self.assertEqual(flat['display_data'], [])

    def test_code_context_omitempty_python_exception_and_recovery(self) -> None:
        srv = _ComplianceMockSandboxServer()
        self.addCleanup(srv.close)
        adapter = ShellEchoSandboxAdapter(srv.base_url, bearer_token=srv.bearer)

        # 1. Normal success with Go omitempty (missing booleans/error/display_data).
        r1 = adapter.execute_workspace_python(
            'ws-1',
            'x = 42',
            capability='office',
            state_replay_code='x = 42',
        )
        self.assertEqual(r1['context_id'], 'ctx-1')
        self.assertFalse(r1['truncated'])
        self.assertFalse(r1['timed_out'])
        self.assertFalse(r1['kernel_restarted'])
        self.assertIsNone(r1['error'])

        # 2. Python exception still returns HTTP 200 with non-empty `error` -> sandbox_python reports ok=False.
        srv.context_responses.append({
            '_status': 200,
            '_payload': {
                'code': 'ok',
                'message': 'success',
                'success': True,
                'data': {
                    'context_id': 'ctx-1',
                    'stdout': '',
                    'stderr': 'Traceback...',
                    'error': 'ZeroDivisionError: division by zero',
                },
            },
        })
        executor = build_autonomous_tool_dispatcher(
            enable_sandbox=True,
            enable_planner=False,
            sandbox_ops={
                'python': lambda **kw: {'python': adapter.execute_workspace_python('ws-1', **kw)},
            },
            on_plan_update=lambda p: p,
            fallback_executor=lambda n, a: {'ok': False},
        )
        py_tool_res = executor('sandbox_python', {'code': '1/0', 'capability': 'office'})
        self.assertFalse(py_tool_res['ok'])
        self.assertIn('ZeroDivisionError', str(py_tool_res['error']))
        self.assertFalse(py_tool_res['timed_out'])
        self.assertFalse(py_tool_res['kernel_restarted'])

        # 2b. Tool layer also rejects nested Exec DTO / missing stdout/stderr as invalid result (P1-04).
        bad_exec_dto_executor = build_autonomous_tool_dispatcher(
            enable_sandbox=True,
            enable_planner=False,
            sandbox_ops={'python': lambda **kw: {'python': {'result': {'exit_code': 1}}}},
            on_plan_update=lambda p: p,
            fallback_executor=lambda n, a: {'ok': False},
        )
        bad_py = bad_exec_dto_executor('sandbox_python', {'code': '1+1', 'capability': 'office'})
        self.assertFalse(bad_py['ok'])
        self.assertEqual(bad_py['error'], 'sandbox-python-invalid-result')

        # 2c. Non-bool retry_on_kernel_restart (e.g. string "false") and oversized state_replay_code are rejected upfront (P1-R01 / P2-3).
        bad_retry_res = executor('sandbox_python', {'code': '1+1', 'capability': 'office', 'retry_on_kernel_restart': 'false'})
        self.assertFalse(bad_retry_res['ok'])
        self.assertEqual(bad_retry_res['error'], 'sandbox-python-invalid-retry-flag')
        with self.assertRaises(ValueError):
            adapter.execute_workspace_python('ws-1', '1+1', capability='office', retry_on_kernel_restart='false')  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            adapter.execute_workspace_python('ws-1', '1+1', capability='office', state_replay_code='a' * (256 * 1024 + 1))

        # 3. HTTP 404 (`instance.not_found`) triggers auto-recreate + state replay + re-execution.
        srv.context_responses.extend([
            {
                '_status': 404,
                '_payload': {
                    'code': 'instance.not_found',
                    'message': 'context not found',
                    'success': False,
                    'data': None,
                },
            },
            # Replay call on fresh ctx-2
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-2', 'stdout': '', 'stderr': ''}},
            },
            # Re-execution of user code on fresh ctx-2
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-2', 'result': '84', 'stdout': '84\n', 'stderr': ''}},
            },
        ])
        r3 = adapter.execute_workspace_python('ws-1', 'x * 2', capability='office')
        self.assertTrue(r3['context_recreated'])
        self.assertEqual(r3['recovery_reason'], 'instance.not_found')
        self.assertTrue(r3['state_restored'])
        self.assertEqual(r3['context_id'], 'ctx-2')
        self.assertEqual(r3['result'], '84')

        # 4a. `kernel_restarted == True` with safe default (`retry_on_kernel_restart=False`) MUST NOT double-execute
        # arbitrary side-effectful code (`append_record()`), rebuilds + restores context, and marks outcome_uncertain=True (P1-02).
        srv.context_responses.extend([
            {
                '_status': 200,
                '_payload': {
                    'code': 'ok',
                    'message': 'success',
                    'success': True,
                    'data': {'context_id': 'ctx-2', 'stdout': '', 'stderr': '', 'kernel_restarted': True},
                },
            },
            # Replay call on fresh ctx-3
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-3', 'stdout': '', 'stderr': ''}},
            },
        ])
        r4a = adapter.execute_workspace_python('ws-1', 'append_record()', capability='office')
        self.assertIn('ctx-2', srv.deleted_contexts)
        self.assertTrue(r4a['context_recreated'])
        self.assertEqual(r4a['recovery_reason'], 'kernel_restarted')
        self.assertTrue(r4a['state_restored'])
        self.assertTrue(r4a['outcome_uncertain'])
        self.assertEqual(r4a['context_id'], 'ctx-3')
        append_calls = [
            r for r in srv.requests
            if r['method'] == 'POST' and '/execute' in r['path'] and 'append_record()' in r['body_raw']
        ]
        self.assertEqual(len(append_calls), 1)

        # 4b. Explicit `retry_on_kernel_restart=True` retries idempotent snippet once after state restore.
        srv.context_responses.extend([
            {
                '_status': 200,
                '_payload': {
                    'code': 'ok',
                    'message': 'success',
                    'success': True,
                    'data': {'context_id': 'ctx-3', 'stdout': '', 'stderr': '', 'kernel_restarted': True},
                },
            },
            # Replay call on fresh ctx-4
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-4', 'stdout': '', 'stderr': ''}},
            },
            # Re-execution on fresh ctx-4
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-4', 'result': '126', 'stdout': '126\n', 'stderr': ''}},
            },
        ])
        r4b = adapter.execute_workspace_python('ws-1', 'x * 3', capability='office', retry_on_kernel_restart=True)
        self.assertIn('ctx-3', srv.deleted_contexts)
        self.assertTrue(r4b['context_recreated'])
        self.assertEqual(r4b['recovery_reason'], 'kernel_restarted')
        self.assertTrue(r4b['state_restored'])
        self.assertEqual(r4b['context_id'], 'ctx-4')
        self.assertEqual(r4b['result'], '126')

        # 4c. Explicit `retry_on_kernel_restart=True` where the retry ITSELF restarts again stops retrying,
        # evicts dead context, and marks outcome_uncertain=True (P1-R01).
        srv.context_responses.extend([
            {
                '_status': 200,
                '_payload': {
                    'code': 'ok',
                    'message': 'success',
                    'success': True,
                    'data': {'context_id': 'ctx-4', 'stdout': '', 'stderr': '', 'kernel_restarted': True},
                },
            },
            # Replay call on fresh ctx-5
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-5', 'stdout': '', 'stderr': ''}},
            },
            # Retry itself crashes/restarts kernel again!
            {
                '_status': 200,
                '_payload': {
                    'code': 'ok',
                    'message': 'success',
                    'success': True,
                    'data': {'context_id': 'ctx-5', 'stdout': '', 'stderr': '', 'kernel_restarted': True},
                },
            },
        ])
        r4c = adapter.execute_workspace_python('ws-1', 'crash_twice()', capability='office', retry_on_kernel_restart=True)
        self.assertIn('ctx-5', srv.deleted_contexts)
        self.assertTrue(r4c['outcome_uncertain'])
        self.assertFalse(r4c['state_restored'])
        crash_calls = [
            r for r in srv.requests
            if r['method'] == 'POST' and '/execute' in r['path'] and 'crash_twice()' in r['body_raw']
        ]
        self.assertEqual(len(crash_calls), 2)

        # 5. State replay failure FAILS CLOSED on BOTH the triggering call AND subsequent calls until replay succeeds (P1-R02).
        # At this point ctx_key already has pending_recovery=True from 4c; force replay failure twice and confirm dependent_step() NEVER runs!
        srv.context_responses.extend([
            {
                '_status': 200,
                '_payload': {
                    'code': 'ok',
                    'message': 'success',
                    'success': True,
                    'data': {'context_id': 'ctx-6', 'stdout': '', 'stderr': '', 'error': 'ImportError: broken state'},
                },
            },
            {
                '_status': 200,
                '_payload': {
                    'code': 'ok',
                    'message': 'success',
                    'success': True,
                    'data': {'context_id': 'ctx-7', 'stdout': '', 'stderr': '', 'error': 'ImportError: still broken'},
                },
            },
        ])
        with self.assertRaises(SandboxBoundaryError) as cm_replay_fail_1:
            adapter.execute_workspace_python('ws-1', 'dependent_step()', capability='office')
        self.assertEqual(cm_replay_fail_1.exception.error_code, 'sandbox-python-state-restore-failed')
        self.assertIn('ctx-6', srv.deleted_contexts)

        # Follow-up call (even with explicit `context_id="other"`) MUST NOT bypass pending recovery!
        with self.assertRaises(SandboxBoundaryError) as cm_replay_fail_2:
            adapter.execute_workspace_python('ws-1', 'dependent_step()', capability='office', context_id='other')
        self.assertEqual(cm_replay_fail_2.exception.error_code, 'sandbox-python-state-restore-failed')
        self.assertIn('ctx-7', srv.deleted_contexts)
        dep_calls = [
            r for r in srv.requests
            if r['method'] == 'POST' and '/execute' in r['path'] and 'dependent_step()' in r['body_raw']
        ]
        self.assertEqual(len(dep_calls), 0)

        # Once replay succeeds on ctx-8, dependent_step() finally executes cleanly and clears pending_recovery.
        srv.context_responses.extend([
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-8', 'stdout': '', 'stderr': ''}},
            },
            {
                '_status': 200,
                '_payload': {'code': 'ok', 'message': 'success', 'success': True, 'data': {'context_id': 'ctx-8', 'result': 'ok-recovered', 'stdout': '', 'stderr': ''}},
            },
        ])
        r5_ok = adapter.execute_workspace_python('ws-1', 'dependent_step()', capability='office')
        self.assertTrue(r5_ok['state_restored'])
        self.assertEqual(r5_ok['result'], 'ok-recovered')

        # 6. Python code > 32 KiB (up to 256 KiB) is accepted per §7.4 (P2-03).
        large_code = 'y = "' + ('a' * 40000) + '"\nlen(y)'
        r6 = adapter.execute_workspace_python('ws-1', large_code, capability='office')
        self.assertEqual(r6['result'], '42')

    def test_detach_slot_path_no_body_optimistic_lock_and_409_workspace_busy(self) -> None:
        srv = _ComplianceMockSandboxServer()
        self.addCleanup(srv.close)
        adapter = ShellEchoSandboxAdapter(srv.base_url, bearer_token=srv.bearer)

        # Conflicting If-Match vs expected_generation rejected fail-closed before HTTP call.
        with self.assertRaises(ValueError):
            adapter.detach_capability('ws-1', 'office', if_match='"2"', expected_generation=3)

        # Stale generation returns 409 instance.workspace_busy.
        with self.assertRaises(SandboxBoundaryError) as cm_409:
            adapter.detach_capability('ws-1', 'office', if_match=1)
        self.assertEqual(cm_409.exception.status_code, 409)
        self.assertEqual(cm_409.exception.error_code, 'sandbox-conflict')
        self.assertEqual(cm_409.exception.upstream_code, 'instance.workspace_busy')

        # Valid detach uses capability ID `"office"`, sends no body, passes If-Match & optional expected_generation.
        det = adapter.detach_capability('ws-1', 'office', if_match=2, expected_generation=2)
        self.assertEqual(det['capability'], 'office')
        del_req = [r for r in srv.requests if r['method'] == 'DELETE' and '/slots/office' in r['path']][-1]
        self.assertEqual(del_req['path'], '/composable/workspaces/ws-1/slots/office?expected_generation=2')
        self.assertEqual(del_req['if_match'], '"2"')
        self.assertEqual(del_req['content_length'], 0)
        self.assertEqual(del_req['body_raw'], '')

        ws_after = adapter.inspect_workspace('ws-1')
        self.assertFalse(workspace_has_ready_slot(ws_after, 'office'))

    def test_service_conditional_expected_generation_forbids_auto_create_on_404(self) -> None:
        """P1-R03: Service-layer exec with explicit `expected_generation` or `if_match` must NOT auto-create a missing workspace."""
        from types import SimpleNamespace
        from veronica.sandbox_service import SandboxServiceMixin

        class _StubProvider:
            def __init__(self) -> None:
                self.create_called = False
                self.exec_calls: list[dict] = []

            def exec_in_workspace(self, workspace_id: str, command: str, **kwargs):
                self.exec_calls.append({'workspace_id': workspace_id, 'command': command, **kwargs})
                raise SandboxBoundaryError(404, 'sandbox-not-found', 'workspace not found')

            def create_workspace(self, workspace_id: str, capabilities):
                self.create_called = True
                return {'workspace_id': workspace_id}

        class _ConditionalExecHarness(SandboxServiceMixin):
            def __init__(self) -> None:
                self._sandbox_provider = _StubProvider()

            def _require_session_for_sandbox(self, *_args, **_kwargs):
                return 'acme', 'sess-1'

            def _resolve_effective_capability_policy(self, *_args, **_kwargs):
                return SimpleNamespace(enforced=False, default_sandbox_connection_id=None)

            def _require_sandbox_capability_entitlement(self, *_args, **_kwargs) -> None:
                return None

            def _resolve_session_neutral_connection(self, *_args, **_kwargs):
                return None

            def _sync_provider_default_cap(self, *_args, **_kwargs):
                return 'coding'

        harness = _ConditionalExecHarness()
        with self.assertRaises(SandboxBoundaryError) as cm_exp:
            harness.exec_session_sandbox(
                'acme',
                'user-1',
                'acme',
                'sess-1',
                {'command': 'echo hi', 'expected_generation': 99},
                auto_create=True,
            )
        self.assertEqual(cm_exp.exception.status_code, 404)
        self.assertFalse(harness._sandbox_provider.create_called)
        self.assertEqual(harness._sandbox_provider.exec_calls[-1].get('expected_generation'), 99)

        with self.assertRaises(SandboxBoundaryError) as cm_ifm:
            harness.exec_session_sandbox(
                'acme',
                'user-1',
                'acme',
                'sess-1',
                {'command': 'echo hi', 'if_match': '"99"'},
                auto_create=True,
            )
        self.assertEqual(cm_ifm.exception.status_code, 404)
        self.assertFalse(harness._sandbox_provider.create_called)
        self.assertEqual(harness._sandbox_provider.exec_calls[-1].get('if_match'), '"99"')


if __name__ == '__main__':
    unittest.main()
