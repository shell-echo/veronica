"""Integration tests for Doom-Loop Breaker (`ToolExecutionGuard`), 64K character-budget compaction,
AI Computer persistent timeline & frame asset store, live PTY/WebRTC observation port,
Human Takeover mutual exclusion, cross-principal IDOR blocking, and BP03R2 full-tree erasure.
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from typing import Any, Dict, Iterator, List, Optional

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmStreamEvent,
    LlmToolCall,
    LlmUsageRecord,
)
from veronica.adapters.sandbox_boundary import (
    SandboxBoundaryError,
    ShellEchoSandboxAdapter,
    validate_live_gateway_uri,
)
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.governed_agent_runner import compact_agent_history
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime
from veronica.tool_execution_guard import ToolExecutionGuard, project_tool_result_for_model


_TINY_PNG = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01'
    b'\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
)


class _RepeatingFailingLlm:
    """Stub LLM that endlessly repeats the exact same failing sandbox_exec call."""

    def __init__(self) -> None:
        self.calls: List[LlmCompletionRequest] = []

    def provider_name(self) -> str:
        return 'repeating-failing-llm'

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        self.calls.append(request)
        step = len(self.calls)
        return LlmCompletionResponse(
            model=request.model,
            content='',
            finish_reason='tool_calls',
            usage=LlmUsageRecord(
                provider_id='repeating-failing-llm',
                model=request.model,
                prompt_tokens=20,
                completion_tokens=15,
                total_tokens=35,
            ),
            provider_id='repeating-failing-llm',
            response_digest=f'sha256:{step:064x}',
            tool_calls=(
                LlmToolCall(
                    call_id=f'tc-fail-{step}',
                    name='sandbox_exec',
                    arguments_json=json.dumps({'command': 'python3 broken.py'}),
                ),
            ),
        )

    def stream_complete(self, request: LlmCompletionRequest) -> Iterator[LlmStreamEvent]:
        resp = self.complete(request)
        for idx, tc in enumerate(resp.tool_calls):
            yield LlmStreamEvent(
                kind='tool_call_delta',
                tool_call_index=idx,
                tool_call_id=tc.call_id,
                tool_name=tc.name,
                tool_arguments_delta=tc.arguments_json,
            )
        yield LlmStreamEvent(
            kind='usage',
            usage=resp.usage,
            finish_reason=resp.finish_reason,
            model=resp.model,
        )


def _start_fake_observation_sandbox() -> tuple[ThreadingHTTPServer, str, dict]:
    state: Dict[str, Any] = {
        'workspaces': {},
        'connections': {},
        'control_leases': {},
        'control_lease_seq': 0,
        'revoked_connections': [],
        'released_leases': [],
        'destroyed_workspaces': [],
        'frame_seq': 0,
        'exec_fail': False,
        'destroy_error': False,
        'omit_mode_lease_id': False,
        'network_policy_refs_seen': [],
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: object) -> None:
            return

        def _send_json(self, status: int, body: Any, headers: Dict[str, str] | None = None) -> None:
            raw = json.dumps(body).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(raw)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            path = self.path.split('?', 1)[0]
            if path == '/composable/capabilities':
                self._send_json(
                    200,
                    {
                        'success': True,
                        'data': [
                            {
                                'id': 'coding',
                                'web_accessible': False,
                                'observation_features': {
                                    'frame_capture': False,
                                    'terminal_stream': True,
                                    'webrtc': False,
                                    'human_control': True,
                                    'recording': False,
                                },
                            },
                            {
                                'id': 'browser',
                                'web_accessible': False,
                                'observation_features': {
                                    'frame_capture': True,
                                    'terminal_stream': True,
                                    'webrtc': False,
                                    'human_control': True,
                                    'recording': False,
                                },
                            },
                            {
                                'id': 'desktop',
                                'web_accessible': False,
                                'observation_features': {
                                    'frame_capture': True,
                                    'terminal_stream': True,
                                    'webrtc': True,
                                    'rfb': True,
                                    'live_protocols': ['product-rfb.v1', 'product-desktop.v1', 'product-terminal.v1'],
                                    'human_control': True,
                                    'recording': False,
                                },
                            },
                        ],
                    },
                )
                return

            if path == '/composable/network-policies':
                self._send_json(200, {'success': True, 'data': [{'name': 'dev-approved-web', 'allowed_hosts': ['docs.python.org']}]})
                return

            parts = [p for p in path.split('/') if p]
            # GET /composable/workspaces/:id
            if len(parts) == 3 and parts[:2] == ['composable', 'workspaces']:
                ws = state['workspaces'].get(parts[2])
                if ws is None:
                    self._send_json(404, {'success': False, 'message': 'workspace not found'})
                    return
                self._send_json(200, {'success': True, 'data': ws})
                return

            # GET /composable/workspaces/:id/slots/:slot/frame
            if len(parts) == 6 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'slots' and parts[5] == 'frame':
                ws_id, slot = parts[2], parts[4]
                if ws_id not in state['workspaces']:
                    self._send_json(404, {'success': False, 'message': 'workspace not found'})
                    return
                if slot == 'coding':
                    self._send_json(422, {'success': False, 'code': 'slot_not_observable', 'message': 'coding slot has no graphical surface'})
                    return
                if self.headers.get('If-None-Match') == '"same-etag"':
                    self.send_response(304)
                    self.send_header('ETag', '"same-etag"')
                    self.end_headers()
                    return
                state['frame_seq'] += 1
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Content-Length', str(len(_TINY_PNG)))
                self.send_header('ETag', '"same-etag"')
                self.send_header('X-Sandbox-Generation', '1')
                self.send_header('X-Sandbox-Slot-Generation', '1')
                self.send_header('X-Sandbox-Frame-Seq', str(state['frame_seq']))
                self.send_header('X-Sandbox-Captured-At', '2026-12-21T00:00:00Z')
                self.send_header('X-Sandbox-Frame-Surface', 'browser_page' if slot == 'browser' else 'desktop_display')
                self.send_header('X-Sandbox-Frame-Width', '1280')
                self.send_header('X-Sandbox-Frame-Height', '720')
                self.end_headers()
                self.wfile.write(_TINY_PNG)
                return

            self._send_json(404, {'success': False, 'message': 'not found'})

        def do_POST(self) -> None:
            raw_len = int(self.headers.get('Content-Length', '0') or '0')
            body = json.loads(self.rfile.read(raw_len).decode('utf-8')) if raw_len > 0 else {}
            path = self.path.split('?', 1)[0]
            parts = [p for p in path.split('/') if p]

            if path == '/composable/workspaces':
                ws_id = body['id']
                if body.get('network_policy_ref'):
                    state['network_policy_refs_seen'].append(body['network_policy_ref'])
                caps = body.get('capabilities') or ['coding']
                ws = {
                    'id': ws_id,
                    'generation': 1,
                    'state': 'ready',
                    'slots': [{'capability': c, 'slot_id': f'sl-{c}', 'state': 'ready', 'slot_generation': 1} for c in caps],
                }
                state['workspaces'][ws_id] = ws
                self._send_json(200, {'success': True, 'data': ws})
                return

            if len(parts) == 4 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'exec':
                ws_id = parts[2]
                if ws_id not in state['workspaces']:
                    self._send_json(404, {'success': False, 'message': 'workspace not found'})
                    return
                if state['exec_fail']:
                    self._send_json(
                        200,
                        {
                            'success': True,
                            'data': {
                                'workspace_id': ws_id,
                                'capability': 'coding',
                                'result': {'exit_code': 1, 'stdout': '', 'stderr': 'AssertionError: (325, 372)\n'},
                            },
                        },
                    )
                    return
                self._send_json(
                    200,
                    {
                        'success': True,
                        'data': {
                            'workspace_id': ws_id,
                            'capability': 'coding',
                            'result': {'exit_code': 0, 'stdout': 'ok\n', 'stderr': ''},
                        },
                    },
                )
                return

            if len(parts) == 6 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'slots' and parts[5] == 'connections':
                ws_id, slot = parts[2], parts[4]
                if ws_id not in state['workspaces']:
                    self._send_json(404, {'success': False, 'message': 'workspace not found'})
                    return
                proto = body.get('protocol_profile', 'product-terminal.v1')
                cid = f'conn-{len(state["connections"]) + 1}'
                gw = (
                    'ws://127.0.0.1:8086/live/rfb'
                    if proto == 'product-rfb.v1'
                    else ('ws://127.0.0.1:8086/live/terminal' if proto == 'product-terminal.v1' else 'http://127.0.0.1:8086/live/desktop')
                )
                doc = {
                    'connection_id': cid,
                    'workspace_id': ws_id,
                    'slot': slot,
                    'protocol_profile': proto,
                    'access_mode': body.get('access_mode', 'view'),
                    'gateway_uri': gw,
                    'connection_ticket': f'secret-ticket-{cid}',
                    'expires_at': '2099-01-01T00:00:00Z',
                }
                if body.get('access_mode') == 'control':
                    doc['control_lease_id'] = body.get('control_lease_id') or f'lease-{cid}'
                    doc['control_fence'] = 1
                state['connections'][cid] = doc
                self._send_json(200, {'success': True, 'data': doc})
                return

            if len(parts) == 4 and parts[:2] == ['composable', 'connections'] and parts[3] == 'mode':
                cid = parts[2]
                conn_doc = state['connections'].get(cid)
                if conn_doc is None:
                    self._send_json(404, {'success': False, 'message': 'connection not found'})
                    return
                next_mode = body.get('access_mode', 'view')
                conn_doc['access_mode'] = next_mode
                status_doc: Dict[str, Any] = {
                    'connection_id': cid,
                    'workspace_id': conn_doc.get('workspace_id', ''),
                    'workspace_generation': 1,
                    'slot': conn_doc.get('slot', 'desktop'),
                    'slot_generation': 1,
                    'protocol_profile': conn_doc.get('protocol_profile', 'product-rfb.v1'),
                    'access_mode': next_mode,
                }
                if next_mode == 'control':
                    if not state['omit_mode_lease_id']:
                        state['control_lease_seq'] += 1
                        lid = body.get('control_lease_id') or f'clease-mode-{state["control_lease_seq"]}'
                        fence = state['control_lease_seq']
                        state['control_leases'][lid] = {
                            'control_lease_id': lid,
                            'workspace_id': status_doc['workspace_id'],
                            'slot': status_doc['slot'],
                            'control_fence': fence,
                            'expires_at': '2099-01-01T00:00:00Z',
                        }
                        status_doc['control_lease_id'] = lid
                        status_doc['control_fence'] = fence
                        status_doc['control_lease_expires_at'] = '2099-01-01T00:00:00Z'
                elif body.get('release_lease'):
                    for lid in list(state['control_leases'].keys()):
                        state['released_leases'].append(lid)
                        state['control_leases'].pop(lid, None)
                self._send_json(200, {'success': True, 'data': status_doc})
                return

            if len(parts) == 6 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'slots' and parts[5] == 'control-leases':
                ws_id, slot = parts[2], parts[4]
                if ws_id not in state['workspaces']:
                    self._send_json(404, {'success': False, 'message': 'workspace not found'})
                    return
                state['control_lease_seq'] += 1
                lid = f'clease-{state["control_lease_seq"]}'
                lease = {
                    'control_lease_id': lid,
                    'workspace_id': ws_id,
                    'slot': slot,
                    'control_fence': state['control_lease_seq'],
                    'expires_at': '2099-01-01T00:00:00Z',
                }
                state['control_leases'][lid] = lease
                self._send_json(200, {'success': True, 'data': lease})
                return

            if len(parts) == 4 and parts[:2] == ['composable', 'control-leases'] and parts[3] == 'renew':
                lid = parts[2]
                lease = state['control_leases'].get(lid)
                if lease is None:
                    self._send_json(404, {'success': False, 'message': 'lease not found'})
                    return
                self._send_json(200, {'success': True, 'data': lease})
                return

            self._send_json(404, {'success': False, 'message': 'not found'})

        def do_DELETE(self) -> None:
            path = self.path.split('?', 1)[0]
            parts = [p for p in path.split('/') if p]
            if len(parts) == 3 and parts[:2] == ['composable', 'connections']:
                cid = parts[2]
                state['revoked_connections'].append(cid)
                state['connections'].pop(cid, None)
                self._send_json(200, {'success': True, 'data': {'connection_id': cid, 'revoked': True}})
                return
            if len(parts) == 3 and parts[:2] == ['composable', 'control-leases']:
                lid = parts[2]
                state['released_leases'].append(lid)
                state['control_leases'].pop(lid, None)
                self._send_json(200, {'success': True, 'data': {'control_lease_id': lid, 'released': True}})
                return
            if len(parts) == 3 and parts[:2] == ['composable', 'workspaces']:
                ws_id = parts[2]
                if state['destroy_error']:
                    self._send_json(500, {'success': False, 'message': 'simulated-offline'})
                    return
                state['destroyed_workspaces'].append(ws_id)
                state['workspaces'].pop(ws_id, None)
                self._send_json(200, {'success': True, 'data': {'id': ws_id}})
                return
            self._send_json(404, {'success': False, 'message': 'not found'})

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f'http://127.0.0.1:{srv.server_port}', state


class TestComputerReplayAndGuard(unittest.TestCase):
    def test_tool_execution_guard_patterns_and_polling_exemption(self) -> None:
        # 1. Identical repeated failure: 1st allow -> 2nd warning -> 3rd blocked BEFORE dispatch
        guard = ToolExecutionGuard()
        args = {'command': 'pytest -q'}
        fail_res = {'ok': False, 'exit_code': 1, 'stderr': 'AssertionError: 1 != 2'}

        self.assertEqual(guard.before_dispatch('sandbox_exec', args).action, 'allow')
        self.assertEqual(guard.after_result('sandbox_exec', args, fail_res).action, 'allow')

        self.assertEqual(guard.before_dispatch('sandbox_exec', args).action, 'allow')
        d2 = guard.after_result('sandbox_exec', args, fail_res)
        self.assertEqual(d2.action, 'warning')
        self.assertEqual(d2.reason, 'repeated-equivalent-failure')

        d3_pre = guard.before_dispatch('sandbox_exec', args)
        self.assertEqual(d3_pre.action, 'blocked')
        self.assertEqual(d3_pre.reason, 'repeated-equivalent-failure')

        # 1b. Changing error on same command does NOT falsely trigger before_dispatch
        guard_changed = ToolExecutionGuard()
        self.assertEqual(guard_changed.after_result('sandbox_exec', args, {'ok': False, 'exit_code': 1, 'stderr': 'err A'}).action, 'allow')
        self.assertEqual(guard_changed.after_result('sandbox_exec', args, {'ok': False, 'exit_code': 1, 'stderr': 'err B'}).action, 'allow')
        self.assertEqual(guard_changed.before_dispatch('sandbox_exec', args).action, 'allow')

        # 2. A -> B failing oscillation detected after 3 cycles
        osc = ToolExecutionGuard()
        for cycle in range(3):
            da = osc.after_result('sandbox_exec', {'command': 'cmdA'}, {'ok': False, 'exit_code': 1})
            db = osc.after_result('sandbox_exec', {'command': 'cmdB'}, {'ok': False, 'exit_code': 2})
            if cycle < 2:
                self.assertEqual(da.action, 'allow')
                self.assertEqual(db.action, 'allow')
            else:
                self.assertEqual(db.action, 'blocked')
                self.assertEqual(db.reason, 'oscillating-failure-loop')

        # 3. Successful polling is NEVER falsely blocked
        poll = ToolExecutionGuard()
        for _ in range(12):
            self.assertEqual(poll.before_dispatch('sandbox_list_files', {'path': '/mnt/user-data/workspace'}).action, 'allow')
            self.assertEqual(
                poll.after_result('sandbox_list_files', {'path': '/mnt/user-data/workspace'}, {'ok': True, 'entries': []}).action,
                'allow',
            )

        # 4. Model result projection truncates oversized payloads while preserving head+tail
        big = 'A' * 6000 + 'MIDDLE' * 500 + 'Z' * 6000
        proj = project_tool_result_for_model(big, max_chars=2048)
        self.assertLessEqual(len(proj), 2048)
        self.assertTrue(proj.startswith('AAAA'))
        self.assertTrue(proj.endswith('ZZZZ'))
        self.assertIn('truncated', proj)

    def test_character_budget_compaction_preserves_atomic_tool_pairs(self) -> None:
        msgs: List[LlmMessage] = [
            LlmMessage(role='system', content='You are a governed agent.'),
            LlmMessage(role='user', content='Analyze large dataset.'),
        ]
        for i in range(6):
            tc = LlmToolCall(call_id=f'c-{i}', name='sandbox_exec', arguments_json=json.dumps({'command': f'echo {i}'}))
            msgs.append(LlmMessage(role='assistant', content='', tool_calls=(tc,)))
            msgs.append(LlmMessage(role='tool', content='X' * 14_000, tool_call_id=f'c-{i}'))

        # Only 14 messages (< 32 message threshold), but > 84K chars (> 64K char threshold)
        compacted, removed = compact_agent_history(msgs, max_messages=32, keep_recent=10, max_chars=64_000, target_chars=44_000)
        self.assertGreater(removed, 0)
        self.assertEqual(compacted[0].role, 'system')
        self.assertEqual(compacted[1].role, 'user')
        self.assertIn('[Compacted Context Summary:', compacted[2].content)
        # Ensure no orphaned tool message exists right after the summary
        self.assertNotEqual(compacted[3].role, 'tool')

    def test_live_gateway_uri_ssrf_validation(self) -> None:
        self.assertEqual(
            validate_live_gateway_uri('ws://127.0.0.1:8086/live/terminal', 'product-terminal.v1'),
            'ws://127.0.0.1:8086/live/terminal',
        )
        self.assertEqual(
            validate_live_gateway_uri('ws://127.0.0.1:8086/live/rfb', 'product-rfb.v1'),
            'ws://127.0.0.1:8086/live/rfb',
        )
        self.assertEqual(
            validate_live_gateway_uri('wss://gw.example.com/live/rfb', 'product-rfb.v1'),
            'wss://gw.example.com/live/rfb',
        )
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('http://127.0.0.1:8086/live/rfb', 'product-rfb.v1')
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('ws://evil.example.com/live/rfb', 'product-rfb.v1')
        self.assertEqual(
            validate_live_gateway_uri('https://gw.example.com/live/desktop', 'product-desktop.v1'),
            'https://gw.example.com/live/desktop',
        )
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('ws://10.0.0.5:8086/live/terminal', 'product-terminal.v1')
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('http://127.0.0.1:8086/live/terminal', 'product-terminal.v1')
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('ws://127.0.0.1:8086/live/terminal?ticket=leak', 'product-terminal.v1')
        # Default (allowed_hosts=None) also rejects sibling loopback IPs such as 127.0.0.2
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('ws://127.0.0.2:8086/live/terminal', 'product-terminal.v1')
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('wss://127.0.0.2:8086/live/terminal', 'product-terminal.v1')
        # Host allowlist blocks ticket exfiltration to unapproved external/private hosts or sibling loopback IPs
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('wss://evil.example.com/live/terminal', 'product-terminal.v1', allowed_hosts=['127.0.0.1'])
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('ws://127.0.0.2:8086/live/terminal', 'product-terminal.v1', allowed_hosts=['127.0.0.1'])
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('ws://127.0.0.1:9999/live/terminal', 'product-terminal.v1', allowed_hosts=['127.0.0.1:8086'])
        self.assertEqual(
            validate_live_gateway_uri('ws://127.0.0.1:8086/live/terminal', 'product-terminal.v1', allowed_hosts=['127.0.0.1:8086']),
            'ws://127.0.0.1:8086/live/terminal',
        )
        with self.assertRaises(ValueError):
            validate_live_gateway_uri('wss://10.0.0.5:8086/live/terminal', 'product-terminal.v1')

    def test_bp03r2_wal_checkpoint_busy_tracked_as_failed_erasure(self) -> None:
        import sqlite3
        from veronica.computer_store import ComputerTimelineStore

        with tempfile.TemporaryDirectory() as tmp:
            store = ComputerTimelineStore(Path(tmp), 't-wal')
            try:
                store.append_event(
                    session_id='sess-wal',
                    principal_id='alice',
                    workspace_id='vrn-wal',
                    kind='tool.started',
                    actor='agent',
                    summary='step 1',
                )
                # Hold a concurrent WAL read snapshot so PRAGMA wal_checkpoint(TRUNCATE) returns BUSY
                reader = sqlite3.connect(str(Path(tmp) / 'computer_timeline.sqlite'))
                try:
                    reader.execute('BEGIN')
                    reader.execute('SELECT COUNT(*) FROM computer_events').fetchone()
                    erase_res = store.erase_session('sess-wal', workspace_id='vrn-wal')
                    self.assertIn('sqlite:wal_checkpoint_busy', erase_res['failed_disk_paths'])
                finally:
                    reader.rollback()
                    reader.close()
            finally:
                store.close()

    def test_computer_apis_takeover_mutual_exclusion_idor_doom_loop_and_erasure(self) -> None:
        srv, base_url, sb_state = _start_fake_observation_sandbox()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                adapter = ShellEchoSandboxAdapter(base_url, network_policy_ref='dev-approved-web')
                llm = _RepeatingFailingLlm()
                rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=llm, sandbox_provider=adapter)
                try:
                    secret = 'test-computer-hmac-secret-32bytes!'
                    verifier = HmacSignatureAdapter(InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore()))
                    asgi = MultiTenantAsgiAdapter(rt, signature_verifier=verifier)

                    def call_api(method: str, path: str, *, principal: str = 'alice', body: dict | None = None):
                        raw = json.dumps(body).encode('utf-8') if body is not None else b''
                        extra = {'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': principal}
                        hdrs = sign_interservice_headers(
                            secret, method, path, raw, extra_headers=extra, sig_version=2
                        )
                        hdrs.update(extra)
                        req = HttpAdapterRequest(method=method, path=path, headers=tuple(hdrs.items()), body=raw)
                        return asgi.handle_request(req)

                    # Setup grant & session for alice
                    rt.issue_agent_grant('t1', 'alice', 't1', {
                        'grant_id': 'g-comp',
                        'principal_id': 'alice',
                        'allowed_models': ['demo-model'],
                        'budget_token_limit': 50_000,
                        'max_tokens_per_call': 4096,
                    })
                    rt.create_agent_session('t1', 'alice', 't1', {
                        'session_id': 'sess-comp',
                        'grant_id': 'g-comp',
                    })

                    # 1. Provision workspace with browser slot & verify network_policy_ref passed
                    r_prov = call_api('POST', '/v1/tenants/t1/agent/sessions/sess-comp/sandbox', body={'capabilities': ['coding', 'browser']})
                    self.assertEqual(r_prov.status_code, 200)
                    self.assertEqual(sb_state['network_policy_refs_seen'], ['dev-approved-web'])

                    # 2. GET /computer exposes honest observation_features_by_slot
                    r_comp = call_api('GET', '/v1/tenants/t1/agent/sessions/sess-comp/computer')
                    self.assertEqual(r_comp.status_code, 200)
                    comp_doc = json.loads(r_comp.body.decode('utf-8'))
                    self.assertTrue(comp_doc['attached'])
                    self.assertTrue(comp_doc['observation_features_by_slot']['browser']['frame_capture'])
                    self.assertTrue(comp_doc['observation_features_by_slot']['coding']['terminal_stream'])
                    self.assertTrue(comp_doc['observation_features_by_slot']['desktop']['rfb'])
                    self.assertIn('product-rfb.v1', comp_doc['observation_features_by_slot']['desktop']['live_protocols'])

                    # 3. Capture frame on browser slot -> saves asset & timeline event; 304 on matching ETag
                    r_frame = call_api('POST', '/v1/tenants/t1/agent/sessions/sess-comp/computer/frame', body={'slot': 'browser'})
                    self.assertEqual(r_frame.status_code, 200)
                    frame_doc = json.loads(r_frame.body.decode('utf-8'))
                    self.assertTrue(frame_doc['captured'])
                    asset_id = frame_doc['asset']['asset_id']

                    r_304 = call_api(
                        'POST',
                        '/v1/tenants/t1/agent/sessions/sess-comp/computer/frame',
                        body={'slot': 'browser', 'if_none_match': '"same-etag"'},
                    )
                    self.assertEqual(r_304.status_code, 200)
                    self.assertTrue(json.loads(r_304.body.decode('utf-8'))['not_modified'])

                    # 4. Read binary PNG asset with security headers; cross-principal IDOR fails closed with 403!
                    r_img = call_api('GET', f'/v1/tenants/t1/agent/sessions/sess-comp/computer/assets/{asset_id}', principal='alice')
                    self.assertEqual(r_img.status_code, 200)
                    self.assertEqual(r_img.body, _TINY_PNG)
                    hdr_map = {k.lower(): v for k, v in r_img.headers}
                    self.assertEqual(hdr_map.get('content-type'), 'image/png')
                    self.assertEqual(hdr_map.get('cache-control'), 'no-store, private')
                    self.assertEqual(hdr_map.get('x-content-type-options'), 'nosniff')

                    r_idor = call_api('GET', f'/v1/tenants/t1/agent/sessions/sess-comp/computer/assets/{asset_id}', principal='bob')
                    self.assertEqual(r_idor.status_code, 403)

                    # 5. Live connection issuance redacts ticket from timeline and enforces session ownership on revoke
                    r_conn = call_api(
                        'POST',
                        '/v1/tenants/t1/agent/sessions/sess-comp/computer/connections',
                        body={'slot': 'coding', 'protocol_profile': 'product-terminal.v1', 'access_mode': 'view'},
                    )
                    self.assertEqual(r_conn.status_code, 200)
                    conn_id = json.loads(r_conn.body.decode('utf-8'))['connection']['connection_id']

                    # Verify timeline never leaked connection_ticket
                    r_tl = call_api('GET', '/v1/tenants/t1/agent/sessions/sess-comp/computer/timeline')
                    self.assertEqual(r_tl.status_code, 200)
                    self.assertNotIn('secret-ticket-', r_tl.body.decode('utf-8'))

                    # 5b. Live RFB connection supports 0ms view <-> control hot-switching without reconnecting,
                    #     enforcing cross-principal ownership and AI agent fencing!
                    r_rfb = call_api(
                        'POST',
                        '/v1/tenants/t1/agent/sessions/sess-comp/computer/connections',
                        body={'slot': 'desktop', 'protocol_profile': 'product-rfb.v1', 'access_mode': 'view'},
                    )
                    self.assertEqual(r_rfb.status_code, 200)
                    rfb_doc = json.loads(r_rfb.body.decode('utf-8'))['connection']
                    self.assertEqual(rfb_doc['protocol_profile'], 'product-rfb.v1')
                    self.assertEqual(rfb_doc['gateway_uri'], 'ws://127.0.0.1:8086/live/rfb')
                    rfb_conn_id = rfb_doc['connection_id']

                    # Cross-principal hot-switch must fail closed with 403
                    r_rfb_idor = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                        principal='bob',
                        body={'access_mode': 'control', 'takeover': True},
                    )
                    self.assertEqual(r_rfb_idor.status_code, 403)

                    # Fail-closed: if upstream returns control mode without control_lease_id, reject with 502,
                    # compensate upstream back to view, and never leave local or remote connection in untracked control!
                    sb_state['omit_mode_lease_id'] = True
                    try:
                        r_rfb_missing_lease = call_api(
                            'POST',
                            f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                            body={'access_mode': 'control', 'control_lease_ttl_seconds': 30, 'takeover': True},
                        )
                        self.assertEqual(r_rfb_missing_lease.status_code, 502)
                        self.assertEqual(rt._get_computer_store('t1').get_lease(rfb_conn_id)['access_mode'], 'view')
                        self.assertEqual(sb_state['connections'][rfb_conn_id]['access_mode'], 'view')
                    finally:
                        sb_state['omit_mode_lease_id'] = False

                    # Hot-switch RFB view -> control (acquires ControlLease atomically and fences AI agent)
                    r_rfb_ctrl = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                        body={'access_mode': 'control', 'control_lease_ttl_seconds': 30, 'takeover': True},
                    )
                    self.assertEqual(r_rfb_ctrl.status_code, 200)
                    rfb_mode_doc = json.loads(r_rfb_ctrl.body.decode('utf-8'))['mode_status']
                    self.assertEqual(rfb_mode_doc['access_mode'], 'control')
                    self.assertTrue(rfb_mode_doc.get('control_lease_id'))

                    # Verify AI agent turn is fenced while RFB control is active
                    with self.assertRaises(PermissionError) as ctx_rfb_fence:
                        rt.execute_agent_session_turn('t1', 'alice', 't1', 'sess-comp', {
                            'work_order_id': 'wo-rfb-fenced',
                            'model': 'demo-model',
                            'message': 'run command while RFB control is active',
                            'enable_sandbox_tools': True,
                            'max_steps': 5,
                        })
                    self.assertIn('computer-human-control-active', str(ctx_rfb_fence.exception))

                    # Hot-switch RFB control -> view WITHOUT explicit release_lease still releases sole
                    # control lease atomically so AI agent fencing is never stranded
                    r_rfb_view_implicit = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                        body={'access_mode': 'view'},
                    )
                    self.assertEqual(r_rfb_view_implicit.status_code, 200)
                    self.assertEqual(json.loads(r_rfb_view_implicit.body.decode('utf-8'))['mode_status']['access_mode'], 'view')
                    self.assertIsNone(rt._get_computer_store('t1').get_active_control_lease('sess-comp'))

                    # Re-acquire via hot-switch, then downgrade with explicit release_lease=True, then revoke & verify no resurrection
                    r_rfb_ctrl2 = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                        body={'access_mode': 'control', 'control_lease_ttl_seconds': 30, 'takeover': True},
                    )
                    self.assertEqual(r_rfb_ctrl2.status_code, 200)
                    r_rfb_view = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                        body={'access_mode': 'view', 'release_lease': True},
                    )
                    self.assertEqual(r_rfb_view.status_code, 200)
                    self.assertIsNone(rt._get_computer_store('t1').get_active_control_lease('sess-comp'))

                    r_rfb_revoke = call_api(
                        'DELETE',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}',
                    )
                    self.assertEqual(r_rfb_revoke.status_code, 200)
                    r_rfb_after_revoke = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/connections/{rfb_conn_id}/mode',
                        body={'access_mode': 'control', 'takeover': True},
                    )
                    self.assertEqual(r_rfb_after_revoke.status_code, 403)

                    # 6. Acquire Human Control lease -> pauses automated frame capture AND fences AI agent sandbox tools!
                    # String "false" for force/takeover must fail closed with 400 (no loose bool() cast)
                    r_bad_force = call_api(
                        'POST',
                        '/v1/tenants/t1/agent/sessions/sess-comp/computer/control',
                        body={'slot': 'coding', 'ttl_seconds': 30, 'force': 'false'},
                    )
                    self.assertEqual(r_bad_force.status_code, 400)

                    # Borrowing unknown/unowned control_lease_id fails closed with 403
                    r_borrow = call_api(
                        'POST',
                        '/v1/tenants/t1/agent/sessions/sess-comp/computer/connections',
                        body={
                            'slot': 'coding',
                            'protocol_profile': 'product-terminal.v1',
                            'access_mode': 'control',
                            'control_lease_id': 'clease-other-session',
                        },
                    )
                    self.assertEqual(r_borrow.status_code, 403)

                    # Summary text containing inline secrets is automatically redacted in ComputerTimelineStore
                    rt._get_computer_store('t1').append_event(
                        session_id='sess-comp',
                        principal_id='alice',
                        workspace_id='vrn-test',
                        kind='tool.started',
                        actor='agent',
                        summary='Run command: curl -H "Authorization: Bearer supersecrettoken12345" --key sk-1234567890abcdef',
                        payload={'command': 'echo token=mysecretvalue123'},
                    )
                    r_tl_sec = call_api('GET', '/v1/tenants/t1/agent/sessions/sess-comp/computer/timeline')
                    tl_sec_body = r_tl_sec.body.decode('utf-8')
                    self.assertNotIn('supersecrettoken12345', tl_sec_body)
                    self.assertNotIn('sk-1234567890abcdef', tl_sec_body)
                    self.assertNotIn('mysecretvalue123', tl_sec_body)

                    r_ctrl = call_api(
                        'POST',
                        '/v1/tenants/t1/agent/sessions/sess-comp/computer/control',
                        body={'slot': 'coding', 'ttl_seconds': 30, 'force': True},
                    )
                    self.assertEqual(r_ctrl.status_code, 200)
                    lease_id = json.loads(r_ctrl.body.decode('utf-8'))['control_lease']['control_lease_id']

                    r_paused = call_api('POST', '/v1/tenants/t1/agent/sessions/sess-comp/computer/frame', body={'slot': 'browser'})
                    self.assertEqual(r_paused.status_code, 200)
                    self.assertTrue(json.loads(r_paused.body.decode('utf-8'))['paused_for_human_control'])

                    # Renew control lease succeeds
                    r_renew = call_api(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-comp/computer/control/{lease_id}/renew',
                        body={'ttl_seconds': 30},
                    )
                    self.assertEqual(r_renew.status_code, 200)

                    # AI agent sandbox turn MUST be fenced with computer-human-control-active!
                    with self.assertRaises(PermissionError) as ctx_fence:
                        rt.execute_agent_session_turn('t1', 'alice', 't1', 'sess-comp', {
                            'work_order_id': 'wo-fenced',
                            'model': 'demo-model',
                            'message': 'run command while human holds control',
                            'enable_sandbox_tools': True,
                            'max_steps': 5,
                        })
                    self.assertIn('computer-human-control-active', str(ctx_fence.exception))

                    # Release Human Control -> AI agent can execute again!
                    r_rel = call_api('DELETE', f'/v1/tenants/t1/agent/sessions/sess-comp/computer/control/{lease_id}')
                    self.assertEqual(r_rel.status_code, 200)
                    self.assertIn(lease_id, sb_state['released_leases'])

                    # 7. Doom-Loop Breaker stops repeating failing sandbox_exec on 3rd attempt (both sync & streaming)
                    sb_state['exec_fail'] = True
                    llm.calls.clear()
                    with self.assertRaises(ValueError) as ctx_loop:
                        rt.execute_agent_session_turn('t1', 'alice', 't1', 'sess-comp', {
                            'work_order_id': 'wo-loop-sync',
                            'model': 'demo-model',
                            'message': 'run broken script',
                            'enable_sandbox_tools': True,
                            'max_steps': 10,
                        })
                    self.assertIn('agent-tool-loop-blocked:repeated-equivalent-failure', str(ctx_loop.exception))
                    # Exactly 3 LLM steps (1st fail, 2nd fail + warning, 3rd blocked before 3rd exec!)
                    self.assertEqual(len(llm.calls), 3)

                    # Verify streaming path also emits loop_warning and loop_blocked symmetrically
                    llm.calls.clear()
                    first_chunk, rest = rt.open_agent_session_turn_stream('t1', 'alice', 't1', 'sess-comp', {
                        'work_order_id': 'wo-loop-sse',
                        'model': 'demo-model',
                        'message': 'run broken script via sse',
                        'enable_sandbox_tools': True,
                        'max_steps': 10,
                    })
                    sse_text = (first_chunk + b''.join(rest)).decode('utf-8')
                    self.assertIn('event: loop_warning', sse_text)
                    self.assertIn('event: loop_blocked', sse_text)

                    # Verify timeline persisted loop.warning and loop.blocked events
                    r_tl2 = call_api('GET', '/v1/tenants/t1/agent/sessions/sess-comp/computer/timeline?q=loop')
                    tl2_kinds = [e['kind'] for e in json.loads(r_tl2.body.decode('utf-8'))['events']]
                    self.assertIn('loop.warning', tl2_kinds)
                    self.assertIn('loop.blocked', tl2_kinds)

                    # 8. BP03R2 Full-Tree Session Erasure revokes tracked live connection, purges timeline & disk assets, and records erasure job on sandbox error
                    sb_state['destroy_error'] = True
                    r_del = call_api('DELETE', '/v1/tenants/t1/agent/sessions/sess-comp', body={'reason': 'bp03r2-test'})
                    self.assertEqual(r_del.status_code, 200)
                    del_doc = json.loads(r_del.body.decode('utf-8'))
                    self.assertEqual(del_doc['sandbox_teardown'], 'deferred_erasure_job')
                    self.assertIn(conn_id, sb_state['revoked_connections'])

                    # Asset is gone and session is erased (403 on read)
                    r_img_after = call_api('GET', f'/v1/tenants/t1/agent/sessions/sess-comp/computer/assets/{asset_id}', principal='alice')
                    self.assertEqual(r_img_after.status_code, 403)

                    # Recoverable erasure job recorded in SQLite
                    jobs = rt._get_computer_store('t1').list_erasure_jobs(status='pending')
                    self.assertEqual(len(jobs), 1)
                    self.assertEqual(jobs[0]['session_id'], 'sess-comp')
                finally:
                    rt.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_recording_lifecycle_takeover_stop_idor_range_head_and_erasure_fencing(self) -> None:
        """Integration regression for P0-1, P0-4, P0-5, P1-2, P1-4, P1-5, P2-1, P2-8."""
        webm_payload = b'\x1a\x45\xdf\xa3' + (b'VERONICA_WEBM_FRAME_DATA' * 128)
        rec_state: Dict[str, Any] = {
            'counter': 0,
            'finalized': [],
            'deleted': [],
            'fail_finalize': False,
            'serve_bad_mime': False,
            'serve_non_webm': False,
            'serve_truncated': False,
            'start_gate': None,
            'start_entered': None,
        }

        class _RecSandboxHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send_json(self, code: int, obj: Any) -> None:
                raw = json.dumps(obj).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                p = self.path.split('?', 1)[0]
                if p.endswith('/video') and '/composable/recordings/' in p:
                    if rec_state['serve_bad_mime']:
                        raw = b'<html><body>evil</body></html>'
                        self.send_response(200)
                        self.send_header('Content-Type', 'text/html')
                        self.send_header('Content-Length', str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    if rec_state['serve_non_webm']:
                        raw = b'NOT_A_WEBM_FILE_12345'
                        self.send_response(200)
                        self.send_header('Content-Type', 'video/webm')
                        self.send_header('Content-Length', str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    if rec_state['serve_truncated']:
                        raw = webm_payload[:64]
                        self.send_response(200)
                        self.send_header('Content-Type', 'video/webm')
                        self.send_header('Content-Length', str(len(webm_payload)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    self.send_response(200)
                    self.send_header('Content-Type', 'video/webm')
                    self.send_header('Content-Length', str(len(webm_payload)))
                    self.end_headers()
                    self.wfile.write(webm_payload)
                    return
                if p.endswith('/clock'):
                    self._send_json(200, {'state': 'recording', 'media_time_ms': 1200})
                    return
                if '/composable/recordings/' in p:
                    rid = p.rsplit('/', 1)[-1]
                    self._send_json(200, {
                        'recording_id': rid,
                        'state': 'ready',
                        'playable': True,
                        'complete': True,
                        'media': {
                            'mime_type': 'text/html',  # Upstream malicious MIME MUST be ignored (P0-5)
                            'codec': 'vp8',
                            'width': 1280,
                            'height': 720,
                            'duration_ms': 4000,
                            'size_bytes': len(webm_payload),
                        },
                    })
                    return
                if p.endswith('/composable/capabilities'):
                    self._send_json(200, [{'id': 'coding', 'enabled': True}, {'id': 'full', 'enabled': True}])
                    return
                self._send_json(200, {'ok': True})

            def do_POST(self) -> None:
                n = int(self.headers.get('Content-Length') or 0)
                body = json.loads(self.rfile.read(n).decode('utf-8')) if n > 0 else {}
                p = self.path.split('?', 1)[0]
                if p.endswith('/recordings'):
                    rec_state['counter'] += 1
                    rid = f'rec_live_{rec_state["counter"]}'
                    if rec_state['start_entered'] is not None:
                        rec_state['start_entered'].set()
                    if rec_state['start_gate'] is not None:
                        rec_state['start_gate'].wait(timeout=3.0)
                    self._send_json(201, {'recording_id': rid, 'state': 'recording'})
                    return
                if p.endswith('/finalize'):
                    rid = p.split('/composable/recordings/')[1].split('/')[0]
                    if rec_state['fail_finalize']:
                        self._send_json(500, {'error': 'sandbox-finalize-failed'})
                        return
                    rec_state['finalized'].append(rid)
                    self._send_json(200, {'recording_id': rid, 'state': 'finalizing'})
                    return
                if p.endswith('/connections'):
                    cid = f'conn_{rec_state["counter"]}'
                    self._send_json(200, {
                        'connection_id': cid,
                        'slot': 'full',
                        'protocol_profile': body.get('protocol_profile', 'product-rfb.v1'),
                        'access_mode': body.get('access_mode', 'view'),
                        'gateway_uri': 'ws://127.0.0.1:8086/live/rfb',
                        'connection_ticket': f'secret-ticket-{cid}',
                        'expires_at': '2099-01-01T00:00:00Z',
                        'control_lease_id': 'cl_conn_1' if body.get('access_mode') == 'control' else '',
                        'control_fence': 1,
                    })
                    return
                if p.endswith('/control'):
                    self._send_json(200, {'control_lease_id': 'cl_acq_1', 'control_fence': 2, 'ttl_seconds': 30})
                    return
                if p.endswith('/mode'):
                    cid = p.split('/composable/connections/')[1].split('/')[0]
                    self._send_json(200, {
                        'connection_id': cid,
                        'workspace_id': 'ws-rec-test',
                        'workspace_generation': 1,
                        'slot': 'full',
                        'slot_generation': 1,
                        'protocol_profile': 'product-rfb.v1',
                        'access_mode': body.get('access_mode', 'view'),
                        'control_lease_id': 'cl_mode_1' if body.get('access_mode') == 'control' else '',
                        'control_lease_expires_at': '2099-01-01T00:00:00Z',
                        'control_fence': 3,
                    })
                    return
                self._send_json(200, {'ok': True})

            def do_DELETE(self) -> None:
                p = self.path.split('?', 1)[0]
                if '/composable/recordings/' in p:
                    rid = p.rsplit('/', 1)[-1]
                    rec_state['deleted'].append(rid)
                    self._send_json(200, {'deleted': True})
                    return
                self._send_json(200, {'deleted': True})

        srv = ThreadingHTTPServer(('127.0.0.1', 0), _RecSandboxHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            host, port = srv.server_address
            sb_adapter = ShellEchoSandboxAdapter(f'http://{host}:{port}')
            with tempfile.TemporaryDirectory() as td:
                base = Path(td)
                rt = MultiTenantPlatformRuntime(
                    base / 'data',
                    sandbox_provider=sb_adapter,
                )
                adapter = MultiTenantAsgiAdapter(rt)
                try:
                    rt.issue_agent_grant('t1', 'alice', 't1', {
                        'grant_id': 'g1',
                        'principal_id': 'alice',
                        'allowed_models': ['demo-model'],
                        'budget_token_limit': 100000,
                        'max_tokens_per_call': 4096,
                    })
                    rt.create_agent_session('t1', 'alice', 't1', {'session_id': 'sess-rec', 'grant_id': 'g1'})

                    def dispatch(method: str, path: str, *, tenant: str = 't1', principal: str = 'alice', hdrs: Optional[Dict[str, str]] = None, body: Any = None):
                        raw = json.dumps(body).encode('utf-8') if body is not None else b''
                        h = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
                        if hdrs:
                            h.update(hdrs)
                        return adapter.handle_request(HttpAdapterRequest(method=method, path=path, headers=tuple(h.items()), body=raw))

                    # 1. Start recording + P0-1 fail-closed when finalize fails on takeover
                    rt._ensure_session_recording_started_best_effort('t1', 'alice', 'sess-rec', slot='full')
                    rec_state['fail_finalize'] = True
                    r_ctrl_fail = dispatch('POST', '/v1/tenants/t1/agent/sessions/sess-rec/computer/control', body={'slot': 'full'})
                    self.assertEqual(r_ctrl_fail.status_code, 403)
                    self.assertIn('computer-recording-stop-failed', r_ctrl_fail.body.decode('utf-8'))

                    # 2. All 3 control takeover entrypoints synchronously finalize active recording BEFORE granting control
                    rec_state['fail_finalize'] = False
                    # 2a. acquire_control
                    r_ctrl_ok = dispatch('POST', '/v1/tenants/t1/agent/sessions/sess-rec/computer/control', body={'slot': 'full'})
                    self.assertEqual(r_ctrl_ok.status_code, 200)
                    self.assertIn('rec_live_1', rec_state['finalized'])
                    # Wait for archive worker to mark ready and delete remote buffer
                    deadline = time.monotonic() + 5.0
                    while time.monotonic() < deadline:
                        recs = rt._get_computer_store('t1').list_recordings('sess-rec')
                        if recs and recs[0]['state'] == 'ready':
                            break
                        time.sleep(0.05)
                    recs = rt._get_computer_store('t1').list_recordings('sess-rec')
                    self.assertEqual(recs[0]['state'], 'ready')
                    self.assertEqual(recs[0]['mime_type'], 'video/webm')  # Upstream text/html rejected/forced!
                    self.assertIn('rec_live_1', rec_state['deleted'])

                    # P1-2: Late clock update MUST NOT revert ready -> recording
                    updated = rt._get_computer_store('t1').update_recording_clock(
                        recording_id='rec_live_1', session_id='sess-rec', media_started_at=12345.0
                    )
                    self.assertFalse(updated)
                    self.assertEqual(rt._get_computer_store('t1').list_recordings('sess-rec')[0]['state'], 'ready')

                    # Release control lease so we can test entrypoints 2b and 2c
                    dispatch('DELETE', '/v1/tenants/t1/agent/sessions/sess-rec/computer/control/cl_acq_1')

                    # 2b. open_connection with access_mode='control'
                    rt._ensure_session_recording_started_best_effort('t1', 'alice', 'sess-rec', slot='full')
                    r_conn_ctrl = dispatch('POST', '/v1/tenants/t1/agent/sessions/sess-rec/computer/connections', body={
                        'slot': 'full', 'protocol_profile': 'product-rfb.v1', 'access_mode': 'control'
                    })
                    self.assertEqual(r_conn_ctrl.status_code, 200)
                    self.assertIn('rec_live_2', rec_state['finalized'])
                    dispatch('DELETE', '/v1/tenants/t1/agent/sessions/sess-rec/computer/control/cl_conn_1')

                    # 2c. hot-switch update_connection_mode -> access_mode='control'
                    r_conn_view = dispatch('POST', '/v1/tenants/t1/agent/sessions/sess-rec/computer/connections', body={
                        'slot': 'full', 'protocol_profile': 'product-rfb.v1', 'access_mode': 'view'
                    })
                    self.assertEqual(r_conn_view.status_code, 200)
                    cid_view = json.loads(r_conn_view.body.decode('utf-8'))['connection']['connection_id']
                    rt._ensure_session_recording_started_best_effort('t1', 'alice', 'sess-rec', slot='full')
                    r_switch = dispatch(
                        'POST',
                        f'/v1/tenants/t1/agent/sessions/sess-rec/computer/connections/{cid_view}/mode',
                        body={'access_mode': 'control'},
                    )
                    self.assertEqual(r_switch.status_code, 200)
                    self.assertIn('rec_live_3', rec_state['finalized'])

                    # 3. IDOR checks: cross-principal (bob) and cross-tenant (mallory) MUST get 403
                    video_path = '/v1/tenants/t1/agent/sessions/sess-rec/computer/recordings/rec_live_1/video'
                    self.assertEqual(dispatch('GET', video_path, tenant='t1', principal='bob').status_code, 403)
                    self.assertEqual(dispatch('GET', video_path, tenant='t2', principal='mallory').status_code, 403)
                    self.assertEqual(
                        dispatch('GET', '/v1/tenants/t1/agent/sessions/sess-rec/computer/replay', tenant='t1', principal='bob').status_code,
                        403,
                    )

                    # 4. GET, HEAD (ignores Range, 0 body, including 0 body on 401 auth errors), 206, 416, If-Range
                    r_head_401 = adapter.handle_request(HttpAdapterRequest(method='HEAD', path=video_path, headers=(), body=b''))
                    self.assertEqual(r_head_401.status_code, 401)
                    self.assertEqual(r_head_401.body, b'')

                    r_head = dispatch('HEAD', video_path, hdrs={'Range': 'bytes=0-10'})
                    self.assertEqual(r_head.status_code, 200)
                    h_map = dict(r_head.headers)
                    self.assertEqual(h_map['content-type'], 'video/webm')
                    self.assertEqual(h_map['content-length'], str(len(webm_payload)))
                    self.assertEqual(h_map['x-content-type-options'], 'nosniff')
                    self.assertIsNone(r_head._file_range)
                    strong_etag = h_map['etag']
                    self.assertTrue(strong_etag.startswith('"'))

                    r_206 = dispatch('GET', video_path, hdrs={'Range': 'bytes=0-31', 'If-Range': strong_etag})
                    self.assertEqual(r_206.status_code, 206)
                    self.assertEqual(dict(r_206.headers)['content-range'], f'bytes 0-31/{len(webm_payload)}')

                    # Weak If-Range falls back to 200 full
                    r_weak = dispatch('GET', video_path, hdrs={'Range': 'bytes=0-31', 'If-Range': f'W/{strong_etag}'})
                    self.assertEqual(r_weak.status_code, 200)

                    # Invalid ASCII Range (+2-4) returns 416
                    r_416 = dispatch('GET', video_path, hdrs={'Range': 'bytes=+2-4'})
                    self.assertEqual(r_416.status_code, 416)

                    # 5. Download integrity guards: bad MIME, non-WebM, and truncated download rejected
                    tmp_dl = str(base / 'check_dl.webm')
                    rec_state['serve_bad_mime'] = True
                    with self.assertRaises(SandboxBoundaryError) as e_mime:
                        sb_adapter.download_recording_video_to_file('rec_live_1', tmp_dl)
                    self.assertEqual(e_mime.exception.error_code, 'sandbox-recording-invalid-mime')
                    rec_state['serve_bad_mime'] = False

                    rec_state['serve_non_webm'] = True
                    with self.assertRaises(SandboxBoundaryError) as e_magic:
                        sb_adapter.download_recording_video_to_file('rec_live_1', tmp_dl)
                    self.assertEqual(e_magic.exception.error_code, 'sandbox-recording-invalid-webm')
                    rec_state['serve_non_webm'] = False

                    rec_state['serve_truncated'] = True
                    with self.assertRaises(SandboxBoundaryError) as e_trunc:
                        sb_adapter.download_recording_video_to_file('rec_live_1', tmp_dl)
                    self.assertEqual(e_trunc.exception.error_code, 'sandbox-recording-truncated')
                    rec_state['serve_truncated'] = False

                    # 6. P0-4: Concurrent erasure during start_slot_recording triggers compensating delete
                    rt.create_agent_session('t1', 'alice', 't1', {'session_id': 'sess-race', 'grant_id': 'g1'})
                    entered = threading.Event()
                    gate = threading.Event()
                    rec_state['start_entered'] = entered
                    rec_state['start_gate'] = gate
                    t_start = threading.Thread(
                        target=rt._ensure_session_recording_started_best_effort,
                        args=('t1', 'alice', 'sess-race'),
                        kwargs={'slot': 'full'},
                    )
                    t_start.start()
                    self.assertTrue(entered.wait(timeout=3.0))
                    # Erase session while remote start_slot_recording is in flight
                    rt._teardown_session_sandbox_best_effort('t1', 'sess-race')
                    gate.set()
                    t_start.join(timeout=3.0)
                    # Compensating delete MUST have deleted the newly minted recording ID
                    expected_rid = f'rec_live_{rec_state["counter"]}'
                    self.assertIn(expected_rid, rec_state['deleted'])
                finally:
                    rt.close()
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == '__main__':
    unittest.main()
