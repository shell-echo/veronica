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
import unittest
from typing import Any, Dict, Iterator, List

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
        'revoked_connections': [],
        'released_leases': [],
        'destroyed_workspaces': [],
        'frame_seq': 0,
        'exec_fail': False,
        'destroy_error': False,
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
                    'slots': [{'capability': c, 'slot_id': f'sl-{c}', 'state': 'running', 'slot_generation': 1} for c in caps],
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
                gw = 'ws://127.0.0.1:8086/live/terminal' if proto == 'product-terminal.v1' else 'http://127.0.0.1:8086/live/desktop'
                doc = {
                    'connection_id': cid,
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

            if len(parts) == 6 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'slots' and parts[5] == 'control-leases':
                ws_id, slot = parts[2], parts[4]
                if ws_id not in state['workspaces']:
                    self._send_json(404, {'success': False, 'message': 'workspace not found'})
                    return
                lid = f'clease-{len(state["control_leases"]) + 1}'
                lease = {
                    'control_lease_id': lid,
                    'workspace_id': ws_id,
                    'slot': slot,
                    'control_fence': len(state['control_leases']) + 1,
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


if __name__ == '__main__':
    unittest.main()
