"""Adversarial integration tests for real-time streaming, Responses API, MCP revisions,
X-Veronica-Sig-Version: 2 signing, ASGI WebSocket, backpressure, cooperative cancel,
and DRAINING shutdown lifecycle (Stages 3-5).
"""

from __future__ import annotations

import asyncio
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import sqlite3
import threading
import time
from tempfile import TemporaryDirectory
import unittest
from unittest import mock
from urllib import error as urlerror, request as urlrequest

from veronica.adapters.http_boundary import (
    HttpAdapterRequest,
    MultiTenantAsgiAdapter,
    SignatureVerificationError,
)
from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderError,
    LlmStreamEvent,
    LlmToolCall,
    LlmToolDefinition,
    LlmUsageRecord,
    ModelCompatibility,
    OpenAICompatibleHttpAdapter,
    ToolCallChunkAggregator,
    iter_sse_events,
    resolve_model_compatibility,
    strict_parse_json_object,
)
from veronica.adapters.mcp_server_boundary import (
    MCP_SUPPORTED_VERSIONS,
    validate_mcp_protocol_header,
)
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import (
    HmacSignatureAdapter,
    InMemoryNonceStore,
)
from veronica.adapters.store_boundary import (
    SqliteAgentStoreBundle,
    _assert_wal_checkpoint_complete,
)
from veronica.governed_agent_runner import GovernedAgentLlmRunner
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.multi_process_topology import (
    InterserviceAuthVerifier,
    sign_interservice_headers,
)
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    _make_multitenant_handler,
)

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from veronica.adapters.ed25519_boundary import (
        Ed25519SignatureAdapter,
        canonical_ed25519_signing_input,
    )

    _HAS_CRYPTO = True
except ImportError:
    _HAS_CRYPTO = False


def _asgi_http_call(
    app: MultiTenantAsgiAdapter,
    method: str,
    path: str,
    *,
    headers: dict = None,
    raw_headers: list = None,
    body: bytes = b'',
) -> tuple:
    async def _run():
        hdr_list = []
        if raw_headers is not None:
            for k, v in raw_headers:
                hdr_list.append((k.encode('latin-1'), v.encode('latin-1')))
        elif headers:
            for k, v in headers.items():
                hdr_list.append((k.encode('latin-1'), str(v).encode('latin-1')))
        sent_chunks = []
        state = {'status': 0, 'headers': {}}

        async def receive():
            return {'type': 'http.request', 'body': body, 'more_body': False}

        async def send(msg):
            if msg['type'] == 'http.response.start':
                state['status'] = int(msg['status'])
                state['headers'] = {
                    k.decode('latin-1').lower(): v.decode('latin-1')
                    for k, v in msg.get('headers', [])
                }
            elif msg['type'] == 'http.response.body':
                sent_chunks.append(msg.get('body', b''))

        p, _, qs = path.partition('?')
        await app(
            {
                'type': 'http',
                'asgi': {'version': '3.0'},
                'method': method.upper(),
                'path': p,
                'query_string': qs.encode('latin-1'),
                'headers': hdr_list,
            },
            receive,
            send,
        )
        raw_body = b''.join(sent_chunks)
        try:
            parsed = json.loads(raw_body.decode('utf-8'))
        except Exception:
            parsed = raw_body
        return state['status'], state['headers'], parsed

    return asyncio.run(_run())


def _ws_run_session(
    app: MultiTenantAsgiAdapter,
    path: str,
    *,
    query_string: str = '',
    headers: list = None,
    client_events: list = None,
) -> list:
    async def _run():
        q = list(client_events or [])
        q.insert(0, {'type': 'websocket.connect'})
        sent = []

        async def receive():
            if q:
                nxt = dict(q.pop(0))
                delay = nxt.pop('_delay', 0.0)
                if delay:
                    await asyncio.sleep(delay)
                return nxt
            await asyncio.sleep(0.05)
            return {'type': 'websocket.disconnect', 'code': 1000}

        async def send(msg):
            sent.append(msg)

        await app(
            {
                'type': 'websocket',
                'asgi': {'version': '3.0'},
                'path': path,
                'query_string': query_string.encode('latin-1'),
                'headers': [(k.encode('latin-1'), v.encode('latin-1')) for k, v in (headers or [])],
            },
            receive,
            send,
        )
        return sent

    return asyncio.run(_run())


def _sign_ed25519_v2(
    priv_key,
    key_id: str,
    method: str,
    path: str,
    body: bytes,
    tenant_id: str,
    principal_id: str,
) -> dict:
    import secrets

    ts = str(int(time.time()))
    nonce = secrets.token_hex(16)
    bound = {
        'x-veronica-principal-id': principal_id,
        'x-veronica-sig-version': '2',
        'x-veronica-signed-headers': 'x-veronica-principal-id,x-veronica-tenant-id',
        'x-veronica-tenant-id': tenant_id,
    }
    msg = canonical_ed25519_signing_input(
        key_id,
        method,
        path,
        ts,
        nonce,
        body,
        sig_version='2',
        v2_bound_headers=bound,
    )
    sig_hex = priv_key.sign(msg).hex()
    return {
        'X-Veronica-Key-Id': key_id,
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce,
        'X-Veronica-Ed25519-Signature': sig_hex,
        'X-Veronica-Sig-Version': '2',
        'X-Veronica-Signed-Headers': 'x-veronica-principal-id,x-veronica-tenant-id',
        'X-Veronica-Tenant-Id': tenant_id,
        'X-Veronica-Principal-Id': principal_id,
    }


class TestRealtimeStreamingAndProtocols(unittest.TestCase):
    def test_sse_parser_utf8_split_crlf_caps_redirects_and_incomplete_stream(self) -> None:
        # 1. CRLF + multi-line data + comment + UTF-8 multi-byte split across raw byte chunks.
        rocket = '🚀'.encode('utf-8')  # 4 bytes
        raw = (
            b': keepalive\r\n\r\n'
            b'event: response.output_text.delta\r\n'
            b'data: {"line1":"a",\r\n'
            b'data: "emoji":"' + rocket[:2]
        )
        tail = rocket[2:] + b'"}\r\n\r\ndata: [DONE]\r\n\r\n'
        combined = raw + tail
        chunk_bytes = [combined[:12], combined[12:len(raw)], tail[:5], tail[5:]]

        events = list(iter_sse_events(iter(chunk_bytes)))
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]['event'], 'response.output_text.delta')
        parsed_first = json.loads(events[0]['data'])
        self.assertEqual(parsed_first['line1'], 'a')
        self.assertEqual(parsed_first['emoji'], '🚀')
        self.assertEqual(events[1]['data'], '[DONE]')

        # 2. 64 KiB single event cap fail-closed.
        oversized_ev = b'data: ' + (b'x' * (64 * 1024 + 10)) + b'\n\n'
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-sse-event-too-large'):
            list(iter_sse_events(iter([oversized_ev])))

        # 3. 2 MiB aggregate response cap fail-closed.
        chunk_60k = b'data: {"a":"' + (b'y' * (60 * 1024)) + b'"}\n\n'
        many_chunks = [chunk_60k for _ in range(40)]
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
            list(iter_sse_events(iter(many_chunks)))

        # 4. True TCP HTTP server: redirect deny, missing usage unresolved vs truncated EOF, dup terminal reject.
        mode = {'kind': 'redirect'}

        class _UpstreamHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                _ = self.rfile.read(length)
                if mode['kind'] == 'redirect':
                    self.send_response(302)
                    self.send_header('Location', 'http://127.0.0.1:1/evil')
                    self.end_headers()
                    return
                if mode['kind'] == 'done_no_usage':
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/event-stream')
                    self.end_headers()
                    self.wfile.write(
                        b'data: {"id":"c1","model":"gpt-4.1","choices":[{"index":0,"delta":{"content":"hi"},"finish_reason":"stop"}]}\n\n'
                    )
                    self.wfile.flush()
                    self.wfile.write(b'data: [DONE]\n\n')
                    self.wfile.flush()
                    return
                if mode['kind'] == 'eof_no_done':
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/event-stream')
                    self.end_headers()
                    self.wfile.write(
                        b'data: {"id":"c2","model":"gpt-4.1","choices":[{"delta":{"content":"part"}}]}\n\n'
                    )
                    self.wfile.flush()
                    return
                if mode['kind'] == 'dup_terminal':
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/event-stream')
                    self.end_headers()
                    self.wfile.write(
                        b'data: {"id":"c3","model":"gpt-4.1","choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
                    )
                    self.wfile.write(
                        b'data: {"id":"c3","model":"gpt-4.1","choices":[{"delta":{},"finish_reason":"length"}]}\n\n'
                    )
                    self.wfile.write(b'data: [DONE]\n\n')
                    self.wfile.flush()

        srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), _UpstreamHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            host, port = srv.server_address[:2]
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://{host}:{port}',
                api_key='sk-test-secret',
                timeout_seconds=3.0,
            )
            msgs = (LlmMessage(role='user', content='hello'),)
            req_obj = LlmCompletionRequest(model='gpt-4.1', messages=msgs, max_tokens=16)

            mode['kind'] = 'redirect'
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-redirect-rejected:302'):
                list(adapter.stream(req_obj))

            mode['kind'] = 'done_no_usage'
            ev_list = list(adapter.stream(req_obj))
            final_ev = ev_list[-1]
            self.assertEqual(final_ev.event_type, 'completed')
            self.assertIsNone(final_ev.usage)

            mode['kind'] = 'eof_no_done'
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-stream-eof-before-done'):
                list(adapter.stream(req_obj))

            mode['kind'] = 'dup_terminal'
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-duplicate-terminal-event'):
                list(adapter.stream(req_obj))
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=2.0)

    def test_tool_call_aggregator_strict_json_and_zero_partial_execution(self) -> None:
        agg = ToolCallChunkAggregator()
        agg.add_delta(slot_key=(0,), tool_call_id='call_1', name='echo', arguments_delta='{"text":')
        agg.add_delta(slot_key=(0,), arguments_delta='"ok"}')
        built = agg.finalize()
        self.assertEqual(len(built), 1)
        self.assertEqual(built[0].name, 'echo')
        self.assertEqual(json.loads(built[0].arguments_json), {'text': 'ok'})

        # Duplicate JSON key rejected strictly.
        with self.assertRaisesRegex(ValueError, 'llm-json-duplicate-key:a'):
            strict_parse_json_object('{"a": 1, "a": 2}')

        # Slot ID conflict rejected fail-closed.
        bad_id = ToolCallChunkAggregator()
        bad_id.add_delta(slot_key=(0,), tool_call_id='call_1', name='echo', arguments_delta='{}')
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-tool-call-id-conflict'):
            bad_id.add_delta(slot_key=(0,), tool_call_id='call_2', arguments_delta='')

        # Duplicate tool_call_id across slots rejected.
        dup_id = ToolCallChunkAggregator()
        dup_id.add_delta(slot_key=(0,), tool_call_id='call_dup', name='echo', arguments_delta='{}')
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-duplicate-tool-call-id'):
            dup_id.add_delta(slot_key=(1,), tool_call_id='call_dup', name='echo', arguments_delta='{}')

        # Name conflict rejected.
        bad_name = ToolCallChunkAggregator()
        bad_name.add_delta(slot_key=(0,), tool_call_id='c1', name='a', arguments_delta='{}')
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-tool-name-conflict'):
            bad_name.add_delta(slot_key=(0,), name='b')

        # Incomplete JSON before finalization fails closed without invoking any module tool.
        broken_agg = ToolCallChunkAggregator()
        broken_agg.add_delta(slot_key=(0,), tool_call_id='c0', name='echo_governed_module', arguments_delta='{"text":"x"}')
        broken_agg.add_delta(slot_key=(1,), tool_call_id='c1', name='echo_governed_module', arguments_delta='{"broken":')
        with self.assertRaisesRegex(LlmProviderError, 'llm-provider-invalid-tool-calls'):
            broken_agg.finalize()

    def test_model_compatibility_and_reasoning_trisplit_isolation(self) -> None:
        custom_compat = ModelCompatibility(
            compat_id='deepseek-reasoner',
            wire_protocol='openai_chat',
            capture_reasoning=True,
            reasoning_replay='same_turn',
            expose_reasoning_to_client=False,
        )
        resolved = resolve_model_compatibility(
            'deepseek-reasoner',
            policy_overrides={'deepseek-reasoner': custom_compat},
        )
        self.assertTrue(resolved.capture_reasoning)
        self.assertFalse(resolved.expose_reasoning_to_client)

        with TemporaryDirectory() as td:
            secret = 'stage345-secret-key-at-least-32-chars!!'
            rt = MultiTenantPlatformRuntime(
                Path(td),
                model_compat_map={'veronica-stub-v1': custom_compat},
            )
            try:
                rt.issue_agent_grant(
                    't1',
                    'p1',
                    't1',
                    {
                        'grant_id': 'g1',
                        'allowed_models': ['veronica-stub-v1'],
                        'budget_token_limit': 500,
                    },
                )
                secret_thought = 'INTERNAL_SECRET_THOUGHT_998877'
                with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                    def _stub_think_complete(*args, **kwargs):
                        return LlmCompletionResponse(
                            content='Visible answer',
                            finish_reason='stop',
                            model='veronica-stub-v1',
                            provider_id='stub',
                            usage=LlmUsageRecord(
                                prompt_tokens=10,
                                completion_tokens=15,
                                total_tokens=25,
                                provider_id='stub',
                                model='veronica-stub-v1',
                            ),
                            response_digest='sha256:' + ('a' * 64),
                            reasoning_content=secret_thought,
                        )

                    runner._provider.complete = _stub_think_complete

                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-reason-1', 'grant_id': 'g1'})
                # Verify SSE session turn also hides internal_reasoning_content when expose=False.
                c0, it0 = rt.open_agent_session_turn_stream(
                    't1',
                    'p1',
                    't1',
                    sess['session_id'],
                    {'work_order_id': 'wo-reason-0', 'model': 'veronica-stub-v1', 'message': 'Think privately', 'stream': True},
                )
                sse_all = (c0 + b''.join(it0)).decode('utf-8')
                self.assertNotIn(secret_thought, sse_all)
                self.assertNotIn('internal_reasoning_content', sse_all)

                turn_res = rt.execute_agent_session_turn(
                    't1',
                    'p1',
                    't1',
                    sess['session_id'],
                    {'work_order_id': 'wo-reason-1', 'model': 'veronica-stub-v1', 'message': 'Think privately'},
                )
                # 1. Client output hides reasoning_content when expose_reasoning_to_client=False.
                self.assertNotIn(secret_thought, json.dumps(turn_res))
                # 2. Tree read, audit snapshot, and metrics NEVER expose reasoning_content.
                tree_res = rt.get_agent_session_tree('t1', 'p1', 't1', sess['session_id'])
                self.assertNotIn(secret_thought, json.dumps(tree_res))
                audit = rt.get_agent_audit_snapshot('t1', 'p1', 't1')
                self.assertNotIn(secret_thought, json.dumps(audit))
                app = MultiTenantAsgiAdapter(
                    rt,
                    signature_verifier=HmacSignatureAdapter(
                        InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
                    ),
                )
                m_hdrs = sign_interservice_headers(secret, 'GET', '/metrics?format=prometheus', b'')
                st_m, _, prom_raw = _asgi_http_call(
                    app, 'GET', '/metrics?format=prometheus', headers=m_hdrs
                )
                self.assertEqual(st_m, 200)
                prom_txt = prom_raw.decode('utf-8') if isinstance(prom_raw, bytes) else str(prom_raw)
                self.assertNotIn(secret_thought, prom_txt)

                # 3. BP03R2 v2 erasure removes the DB bytes including reasoning_content.
                rt.delete_agent_session('t1', 'p1', 't1', sess['session_id'])
                db_bytes = (Path(td) / 'tenants' / 't1' / 'agent' / 'bp01_agent_sessions.sqlite').read_bytes()
                self.assertNotIn(secret_thought.encode('utf-8'), db_bytes)
            finally:
                rt.close()

    def test_mcp_revisions_headers_annotations_and_rbac_boundary(self) -> None:
        self.assertIsNone(validate_mcp_protocol_header(()))
        self.assertEqual(
            validate_mcp_protocol_header([('MCP-Protocol-Version', '2025-11-25')]),
            '2025-11-25',
        )
        with self.assertRaisesRegex(ValueError, 'mcp-unsupported-protocol-version'):
            validate_mcp_protocol_header([('MCP-Protocol-Version', '1999-01-01')])
        with self.assertRaisesRegex(ValueError, 'mcp-duplicate-protocol-version-header'):
            validate_mcp_protocol_header([
                ('MCP-Protocol-Version', '2025-11-25'),
                ('mcp-protocol-version', '2025-06-18'),
            ])

        with TemporaryDirectory() as td:
            policy = StaticTenantRbacPolicy(
                {
                    't1': {
                        'admin1': ('tenant_admin',),
                        'op1': ('agent_operator',),
                        'aud1': ('auditor',),
                    }
                }
            )
            rt = MultiTenantPlatformRuntime(Path(td), rbac_policy=policy)
            try:
                rt.admit_module('t1', 'admin1', 't1', 'echo_governed_module')
                app = MultiTenantAsgiAdapter(rt)

                for proto, expect_struct in (('2025-03-26', False), ('2025-11-25', True)):
                    init_body = json.dumps({
                        'jsonrpc': '2.0',
                        'id': 1,
                        'method': 'initialize',
                        'params': {'protocolVersion': proto},
                    }).encode('utf-8')
                    st, hdrs, res = _asgi_http_call(
                        app,
                        'POST',
                        '/v1/tenants/t1/mcp',
                        headers={
                            'X-Veronica-Tenant-Id': 't1',
                            'X-Veronica-Principal-Id': 'admin1',
                        },
                        body=init_body,
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(hdrs.get('mcp-protocol-version'), proto)
                    self.assertEqual(res['result']['protocolVersion'], proto)

                    call_body = json.dumps({
                        'jsonrpc': '2.0',
                        'id': 2,
                        'method': 'tools/call',
                        'params': {'name': 'echo_governed_module', 'arguments': {'message': 'hi'}},
                    }).encode('utf-8')
                    st2, hdrs2, res2 = _asgi_http_call(
                        app,
                        'POST',
                        '/v1/tenants/t1/mcp',
                        headers={
                            'X-Veronica-Tenant-Id': 't1',
                            'X-Veronica-Principal-Id': 'admin1',
                            'MCP-Protocol-Version': proto,
                        },
                        body=call_body,
                    )
                    self.assertEqual(st2, 200)
                    self.assertEqual(hdrs2.get('mcp-protocol-version'), proto)
                    if expect_struct:
                        self.assertIn('structuredContent', res2['result'])
                    else:
                        self.assertNotIn('structuredContent', res2['result'])

                # Advisory annotations NEVER bypass RBAC:
                # auditor can tools/list (200) but cannot tools/call (403); agent_operator lacks module:read (403).
                list_aud = json.dumps({'jsonrpc': '2.0', 'id': 30, 'method': 'tools/list'}).encode('utf-8')
                st_al, _, _ = _asgi_http_call(
                    app,
                    'POST',
                    '/v1/tenants/t1/mcp',
                    headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'aud1'},
                    body=list_aud,
                )
                self.assertEqual(st_al, 200)
                st_ol, _, _ = _asgi_http_call(
                    app,
                    'POST',
                    '/v1/tenants/t1/mcp',
                    headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'op1'},
                    body=list_aud,
                )
                self.assertEqual(st_ol, 403)
                call_aud = json.dumps({
                    'jsonrpc': '2.0',
                    'id': 3,
                    'method': 'tools/call',
                    'params': {'name': 'echo_governed_module', 'arguments': {'message': 'deny'}},
                }).encode('utf-8')
                st_deny, _, _ = _asgi_http_call(
                    app,
                    'POST',
                    '/v1/tenants/t1/mcp',
                    headers={
                        'X-Veronica-Tenant-Id': 't1',
                        'X-Veronica-Principal-Id': 'aud1',
                        'MCP-Protocol-Version': '2025-11-25',
                    },
                    body=call_aud,
                )
                self.assertEqual(st_deny, 403)
                self.assertEqual(MCP_SUPPORTED_VERSIONS[0], '2025-11-25')
            finally:
                rt.close()

    def test_v2_signing_anti_downgrade_duplicate_headers_and_stdlib_http_413(self) -> None:
        secret = 'stage345-v2-signing-secret-32chars!'
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td))
            try:
                rt.issue_agent_grant(
                    't1',
                    'p1',
                    't1',
                    {
                        'grant_id': 'g1',
                        'allowed_models': ['veronica-stub-v1'],
                        'budget_token_limit': 500,
                    },
                )
                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-v2-1', 'grant_id': 'g1'})
                app = MultiTenantAsgiAdapter(
                    rt,
                    signature_verifier=HmacSignatureAdapter(
                        InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
                    ),
                    max_body_bytes=512,
                )
                resp_path = '/v1/tenants/t1/openai/v1/responses'
                resp_body = json.dumps({
                    'model': 'veronica-stub-v1',
                    'input': 'hello',
                    'grant_id': 'g1',
                }).encode('utf-8')

                # 1. Downgrade attempt using v1 signature on v2-required route must fail with 401.
                v1_hdrs = sign_interservice_headers(
                    secret,
                    'POST',
                    resp_path,
                    resp_body,
                    extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                    sig_version=1,
                )
                st_down, _, body_down = _asgi_http_call(app, 'POST', resp_path, headers=v1_hdrs, body=resp_body)
                self.assertEqual(st_down, 401)
                self.assertEqual(body_down['error'], 'auth-signature-v2-required')

                # 2. v2 missing required sensitive header in X-Veronica-Signed-Headers fails with 401.
                bad_v2 = sign_interservice_headers(
                    secret,
                    'POST',
                    resp_path,
                    resp_body,
                    extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                    sig_version=2,
                    signed_headers=('x-veronica-tenant-id',),
                )
                st_om, _, body_om = _asgi_http_call(app, 'POST', resp_path, headers=bad_v2, body=resp_body)
                self.assertEqual(st_om, 401)
                self.assertIn('auth-signed-header-missing:x-veronica-principal-id', body_om['error'])

                # 3. Duplicate X-Veronica-Tenant-Id fails with 401 auth-duplicate-header.
                good_v2 = sign_interservice_headers(
                    secret,
                    'POST',
                    resp_path,
                    resp_body,
                    extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                    sig_version=2,
                )
                dup_pairs = list(good_v2.items()) + [('X-Veronica-Tenant-Id', 't2')]
                st_dup, _, body_dup = _asgi_http_call(app, 'POST', resp_path, raw_headers=dup_pairs, body=resp_body)
                self.assertEqual(st_dup, 401)
                self.assertEqual(body_dup['error'], 'auth-duplicate-header:x-veronica-tenant-id')

                # 4. Valid v2 passes on Responses & enforces v2 on Tree.
                ok_v2 = sign_interservice_headers(
                    secret,
                    'POST',
                    resp_path,
                    resp_body,
                    extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                    sig_version=2,
                )
                st_ok, _, res_ok = _asgi_http_call(app, 'POST', resp_path, headers=ok_v2, body=resp_body)
                self.assertEqual(st_ok, 200)
                self.assertEqual(res_ok['object'], 'response')

                tree_path = f"/v1/tenants/t1/agent/sessions/{sess['session_id']}/tree"
                tree_v1 = sign_interservice_headers(
                    secret,
                    'GET',
                    tree_path,
                    b'',
                    extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                    sig_version=1,
                )
                st_td, _, _ = _asgi_http_call(app, 'GET', tree_path, headers=tree_v1)
                self.assertEqual(st_td, 401)

                # 5. Live TCP stdlib HTTP server returns crisp 413 on oversized POST body.
                handler_cls = _make_multitenant_handler(rt, hmac_verifier=None)
                srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), handler_cls)
                th = threading.Thread(target=srv.serve_forever, daemon=True)
                th.start()
                try:
                    host, port = srv.server_address[:2]
                    with mock.patch('veronica.tenant_runtime.MAX_BODY_BYTES', 128):
                        req = urlrequest.Request(
                            f'http://{host}:{port}/v1/tenants/t1/openai/v1/responses',
                            data=b'{"x":"' + (b'a' * 300) + b'"}',
                            headers={
                                'Content-Type': 'application/json',
                                'X-Veronica-Tenant-Id': 't1',
                                'X-Veronica-Principal-Id': 'p1',
                            },
                            method='POST',
                        )
                        with self.assertRaises(urlerror.HTTPError) as cm:
                            urlrequest.urlopen(req, timeout=3.0)
                        self.assertEqual(cm.exception.code, 413)
                        cm.exception.close()
                finally:
                    srv.shutdown()
                    srv.server_close()
                    th.join(timeout=2.0)
            finally:
                rt.close()

    @unittest.skipUnless(_HAS_CRYPTO, 'cryptography required for Ed25519 v2 test')
    def test_ed25519_v2_signing_and_anti_downgrade(self) -> None:
        priv = Ed25519PrivateKey.generate()
        pub_bytes = priv.public_key().public_bytes_raw()
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td))
            try:
                rt.issue_agent_grant(
                    't1',
                    'p1',
                    't1',
                    {
                        'grant_id': 'g1',
                        'allowed_models': ['veronica-stub-v1'],
                        'budget_token_limit': 500,
                    },
                )
                app = MultiTenantAsgiAdapter(
                    rt,
                    signature_verifier=Ed25519SignatureAdapter({'k1': pub_bytes}, nonce_store=InMemoryNonceStore()),
                )
                path = '/v1/tenants/t1/openai/v1/responses'
                body = json.dumps({'model': 'veronica-stub-v1', 'input': 'ed25519 v2', 'grant_id': 'g1'}).encode('utf-8')
                hdrs = _sign_ed25519_v2(priv, 'k1', 'POST', path, body, 't1', 'p1')
                st, _, res = _asgi_http_call(app, 'POST', path, headers=hdrs, body=body)
                self.assertEqual(st, 200)
                self.assertEqual(res['object'], 'response')

                st_rep, _, _ = _asgi_http_call(app, 'POST', path, headers=hdrs, body=body)
                self.assertEqual(st_rep, 401)
            finally:
                rt.close()

    def test_stream_backpressure_429_slow_consumer_and_disconnect_cancel(self) -> None:
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                max_streams_per_principal=1,
                max_streams_per_tenant=2,
                max_streams_global=3,
            )
            try:
                rt.issue_agent_grant(
                    't1',
                    'p1',
                    't1',
                    {
                        'grant_id': 'g1',
                        'allowed_models': ['veronica-stub-v1'],
                        'budget_token_limit': 1000,
                    },
                )
                first_entered = threading.Event()
                release_first = threading.Event()
                with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                    orig_stream = runner._provider.stream

                    def _slow_stream(*args, **kwargs):
                        first_entered.set()
                        release_first.wait(timeout=5.0)
                        return orig_stream(*args, **kwargs)

                    runner._provider.stream = _slow_stream

                async def _exercise_clean():
                    app = MultiTenantAsgiAdapter(rt, stream_queue_maxsize=2, stream_send_timeout=0.15)
                    p_body = json.dumps({'model': 'veronica-stub-v1', 'input': 'one', 'stream': True, 'grant_id': 'g1'}).encode('utf-8')
                    hdrs = [
                        (b'x-veronica-tenant-id', b't1'),
                        (b'x-veronica-principal-id', b'p1'),
                    ]
                    first_done = asyncio.Event()

                    async def _mk_recv():
                        sent_body = {'done': False}

                        async def _recv():
                            if not sent_body['done']:
                                sent_body['done'] = True
                                return {'type': 'http.request', 'body': p_body, 'more_body': False}
                            await first_done.wait()
                            return {'type': 'http.disconnect'}

                        return _recv

                    t1 = asyncio.create_task(
                        app(
                            {
                                'type': 'http',
                                'asgi': {'version': '3.0'},
                                'method': 'POST',
                                'path': '/v1/tenants/t1/openai/v1/responses',
                                'query_string': b'',
                                'headers': hdrs,
                            },
                            await _mk_recv(),
                            lambda m: asyncio.sleep(0),
                        )
                    )
                    for _ in range(100):
                        if first_entered.is_set():
                            break
                        await asyncio.sleep(0.02)
                    self.assertTrue(first_entered.is_set())

                    st2_res = {'status': 0}

                    async def _send2(m):
                        if m['type'] == 'http.response.start':
                            st2_res['status'] = m['status']

                    await app(
                        {
                            'type': 'http',
                            'asgi': {'version': '3.0'},
                            'method': 'POST',
                            'path': '/v1/tenants/t1/openai/v1/responses',
                            'query_string': b'',
                            'headers': hdrs,
                        },
                        await _mk_recv(),
                        _send2,
                    )
                    self.assertEqual(st2_res['status'], 429)

                    release_first.set()
                    first_done.set()
                    await t1

                    with rt._lease_agent_runner('t1', 'p1', 't1') as r_reset:
                        r_reset._provider.stream = orig_stream

                    async def _stalled_send(m):
                        if m['type'] == 'http.response.body' and m.get('more_body'):
                            await asyncio.sleep(1.5)

                    await asyncio.wait_for(
                        app(
                            {
                                'type': 'http',
                                'asgi': {'version': '3.0'},
                                'method': 'POST',
                                'path': '/v1/tenants/t1/openai/v1/responses',
                                'query_string': b'',
                                'headers': hdrs,
                            },
                            await _mk_recv(),
                            _stalled_send,
                        ),
                        timeout=4.0,
                    )

                asyncio.run(_exercise_clean())
            finally:
                rt.close()

    def test_asgi_websocket_security_gates_concurrent_streams_and_cancel(self) -> None:
        secret = 'stage345-ws-secret-key-32-chars!!'
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td))
            try:
                rt.issue_agent_grant(
                    't1',
                    'p1',
                    't1',
                    {
                        'grant_id': 'g1',
                        'allowed_models': ['veronica-stub-v1'],
                        'budget_token_limit': 1000,
                    },
                )
                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-ws-1', 'grant_id': 'g1'})
                app = MultiTenantAsgiAdapter(
                    rt,
                    signature_verifier=HmacSignatureAdapter(
                        InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
                    ),
                    ws_allowed_origins=('https://console.example',),
                    ws_max_message_bytes=1024,
                    ws_idle_timeout=0.35,
                    ws_max_connections=4,
                )
                ws_path = '/v1/tenants/t1/agent/ws'
                good_hdrs = list(
                    sign_interservice_headers(
                        secret,
                        'GET',
                        ws_path,
                        b'',
                        extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                        sig_version=2,
                    ).items()
                ) + [('Origin', 'https://console.example'), ('Host', 'api.example')]

                # 1a. Query secret forbidden
                s_q = _ws_run_session(app, ws_path, query_string='token=leak', headers=good_hdrs)
                self.assertEqual(s_q[0]['type'], 'websocket.close')
                self.assertEqual(s_q[0]['code'], 1008)
                self.assertEqual(s_q[0]['reason'], 'ws-query-secrets-forbidden')

                # 1b. Origin: null forbidden
                bad_null = [(k, v) for k, v in good_hdrs if k.lower() != 'origin'] + [('Origin', 'null')]
                s_null = _ws_run_session(app, ws_path, headers=bad_null)
                self.assertEqual(s_null[0]['code'], 1008)
                self.assertEqual(s_null[0]['reason'], 'ws-origin-null-forbidden')

                # 1c. Disallowed Origin rejected
                bad_orig = [(k, v) for k, v in good_hdrs if k.lower() != 'origin'] + [('Origin', 'https://evil.example')]
                s_orig = _ws_run_session(app, ws_path, headers=bad_orig)
                self.assertEqual(s_orig[0]['code'], 1008)
                self.assertEqual(s_orig[0]['reason'], 'ws-origin-not-allowed')

                # 1d. Downgraded v1 signature rejected pre-accept
                v1_ws = list(
                    sign_interservice_headers(
                        secret,
                        'GET',
                        ws_path,
                        b'',
                        extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                        sig_version=1,
                    ).items()
                ) + [('Origin', 'https://console.example')]
                s_v1 = _ws_run_session(app, ws_path, headers=v1_ws)
                self.assertEqual(s_v1[0]['code'], 1008)

                # 2. Valid handshake -> ping/pong + turn.create + oversized message -> 1009.
                valid_hdrs = list(
                    sign_interservice_headers(
                        secret,
                        'GET',
                        ws_path,
                        b'',
                        extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                        sig_version=2,
                    ).items()
                ) + [('Origin', 'https://console.example')]
                s_ok = _ws_run_session(
                    app,
                    ws_path,
                    headers=valid_hdrs,
                    client_events=[
                        {'type': 'websocket.receive', 'text': json.dumps({'type': 'ping', 'id': 7})},
                        {
                            'type': 'websocket.receive',
                            'text': json.dumps({
                                'type': 'turn.create',
                                'session_id': sess['session_id'],
                                'work_order_id': 'wo-ws-1',
                                'model': 'veronica-stub-v1',
                                'message': 'ws hello',
                            }),
                        },
                        {'type': 'websocket.receive', '_delay': 0.15, 'text': 'x' * 2000},
                    ],
                )
                self.assertEqual(s_ok[0]['type'], 'websocket.accept')
                texts = [json.loads(m['text']) for m in s_ok if m['type'] == 'websocket.send']
                self.assertTrue(any(t.get('type') == 'pong' and t.get('id') == 7 for t in texts))
                self.assertTrue(any(t.get('type') == 'agent_end' for t in texts))
                self.assertEqual(s_ok[-1]['type'], 'websocket.close')
                self.assertEqual(s_ok[-1]['code'], 1009)

                # 3. Idle timeout closes 1001.
                idle_hdrs = list(
                    sign_interservice_headers(
                        secret,
                        'GET',
                        ws_path,
                        b'',
                        extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                        sig_version=2,
                    ).items()
                ) + [('Origin', 'https://console.example')]
                s_idle = _ws_run_session(
                    app,
                    ws_path,
                    headers=idle_hdrs,
                    client_events=[{'_delay': 0.7, 'type': 'websocket.disconnect', 'code': 1000}],
                )
                self.assertEqual(s_idle[0]['type'], 'websocket.accept')
                self.assertEqual(s_idle[-1]['code'], 1001)
                self.assertEqual(s_idle[-1]['reason'], 'ws-idle-timeout')

                # 4. >2 concurrent WS streams rejected with 1008.
                stream_release = threading.Event()
                with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                    orig_stream = runner._provider.stream

                    def _slow_ws_stream(*args, **kwargs):
                        stream_release.wait(timeout=3.0)
                        return orig_stream(*args, **kwargs)

                    runner._provider.stream = _slow_ws_stream

                try:
                    ws_resp_path = '/v1/tenants/t1/openai/v1/responses'
                    conc_hdrs = list(
                        sign_interservice_headers(
                            secret,
                            'GET',
                            ws_resp_path,
                            b'',
                            extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                            sig_version=2,
                        ).items()
                    ) + [('Origin', 'https://console.example')]
                    s_conc = _ws_run_session(
                        app,
                        ws_resp_path,
                        headers=conc_hdrs,
                        client_events=[
                            {
                                'type': 'websocket.receive',
                                'text': json.dumps({
                                    'type': 'response.create',
                                    'stream_id': 's1',
                                    'model': 'veronica-stub-v1',
                                    'input': 'one',
                                    'grant_id': 'g1',
                                }),
                            },
                            {
                                'type': 'websocket.receive',
                                'text': json.dumps({
                                    'type': 'response.create',
                                    'stream_id': 's2',
                                    'model': 'veronica-stub-v1',
                                    'input': 'two',
                                    'grant_id': 'g1',
                                }),
                            },
                            {
                                'type': 'websocket.receive',
                                '_delay': 0.05,
                                'text': json.dumps({
                                    'type': 'response.create',
                                    'stream_id': 's3',
                                    'model': 'veronica-stub-v1',
                                    'input': 'three',
                                    'grant_id': 'g1',
                                }),
                            },
                        ],
                    )
                    self.assertEqual(s_conc[0]['type'], 'websocket.accept')
                    self.assertEqual(s_conc[-1]['type'], 'websocket.close')
                    self.assertEqual(s_conc[-1]['code'], 1008)
                    self.assertEqual(s_conc[-1]['reason'], 'ws-too-many-concurrent-streams')
                finally:
                    stream_release.set()
                    with rt._lease_agent_runner('t1', 'p1', 't1') as r_reset:
                        r_reset._provider.stream = orig_stream

                # 5. Cooperative HTTP cancel endpoint cancels an active run cleanly.
                run_id = 'run-coop-cancel-1'
                with rt._lease_agent_runner('t1', 'p1', 't1') as r_cancel:
                    r_cancel.register_run_intent(
                        run_id=run_id,
                        principal_id='p1',
                        session_id=sess['session_id'],
                    )
                cancel_path = f'/v1/tenants/t1/agent/runs/{run_id}/cancel'
                c_body = json.dumps({'reason': 'user-aborted'}).encode('utf-8')
                c_hdrs = sign_interservice_headers(
                    secret,
                    'POST',
                    cancel_path,
                    c_body,
                    extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                    sig_version=2,
                )
                st_c, _, res_c = _asgi_http_call(app, 'POST', cancel_path, headers=c_hdrs, body=c_body)
                self.assertEqual(st_c, 200)
                self.assertTrue(res_c['cancel_requested'])
                with rt._lease_agent_runner('t1', 'p1', 't1') as r_chk:
                    self.assertTrue(r_chk.is_run_cancelled(run_id))
            finally:
                rt.close()

    def test_drain_timeout_safety_stays_draining_and_never_double_closes(self) -> None:
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td))
            entered = threading.Event()
            release = threading.Event()
            close_count = {'n': 0}
            with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                orig_close = runner.close

                def _spy_close():
                    close_count['n'] += 1
                    orig_close()

                runner.close = _spy_close

            def _in_flight():
                with rt._lease_operation():
                    with rt._lease_agent_runner('t1', 'p1', 't1'):
                        entered.set()
                        release.wait(timeout=3.0)

            t = threading.Thread(target=_in_flight, daemon=True)
            t.start()
            self.assertTrue(entered.wait(timeout=2.0))

            rt.close(drain_timeout_seconds=0.05)
            self.assertEqual(rt.lifecycle_state(), 'DRAINING')
            self.assertEqual(close_count['n'], 0)
            with self.assertRaisesRegex(RuntimeError, 'multitenant-runtime-closed'):
                rt.list_modules('t1', 'p1', 't1')

            release.set()
            t.join(timeout=2.0)

            rt.close(drain_timeout_seconds=1.0)
            self.assertEqual(rt.lifecycle_state(), 'CLOSED')
            rt.close(drain_timeout_seconds=1.0)
            self.assertEqual(close_count['n'], 1)

    def test_remediation_runner_store_fencing_erasure_and_cancellation_invariants(self) -> None:
        # Covers P1-01..P1-10 and P2-01..P2-16 invariants in real SQLite + runner + ASGI/provider boundaries.
        with TemporaryDirectory() as td:
            root = Path(td)
            secret = 'adversarial-remediation-secret-123456'

            # 1. P2-08 & P2-09: Reject 1e999 in strict JSON/LlmToolCall, truncated SSE EOF, and post-finish deltas.
            with self.assertRaisesRegex(ValueError, 'llm-json-nonfinite-float'):
                strict_parse_json_object('{"limit": 1e999}')
            with self.assertRaisesRegex(ValueError, 'llm-json-nonfinite-float'):
                LlmToolCall(call_id='call-inf', name='echo_governed_module', arguments_json='{"x": -1e999}')
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-stream-incomplete'):
                list(iter_sse_events(iter([b'data: {"truncated":'])))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-stream-incomplete'):
                list(iter_sse_events(iter([b'data: [DONE]\n'])))

            class _BadStreamServer(BaseHTTPRequestHandler):
                mode = 'post_finish_delta'

                def log_message(self, fmt, *args):
                    return

                def do_POST(self):
                    length = int(self.headers.get('Content-Length', '0'))
                    _ = self.rfile.read(length)
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/event-stream')
                    self.end_headers()
                    if self.mode == 'post_finish_delta':
                        frames = (
                            b'data: {"choices":[{"index":0,"delta":{"content":"hi"},"finish_reason":"stop"}]}\n\n'
                            b'data: {"choices":[{"index":0,"delta":{"content":"evil"}}]}\n\n'
                            b'data: [DONE]\n\n'
                        )
                    elif self.mode == 'no_choice_done':
                        frames = (
                            b'data: {"choices":[],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}\n\n'
                            b'data: [DONE]\n\n'
                        )
                    elif self.mode == 'no_finish_reason_done':
                        frames = (
                            b'data: {"choices":[{"index":0,"delta":{"content":"hi"}}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}\n\n'
                            b'data: [DONE]\n\n'
                        )
                    else:
                        frames = (
                            b'data: {"choices":[{"index":0,"delta":{"content":"hi"},"finish_reason":"stop"}]}\n\n'
                            b'data: {"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\n'
                            b'data: [DONE]\n\n'
                        )
                    self.wfile.write(frames)

            srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), _BadStreamServer)
            srv_port = srv.server_address[1]
            t_srv = threading.Thread(target=srv.serve_forever, daemon=True)
            t_srv.start()
            try:
                adapter = OpenAICompatibleHttpAdapter(
                    base_url=f'http://127.0.0.1:{srv_port}/v1',
                    api_key='sk-test',
                )
                req = LlmCompletionRequest(model='m-test', messages=(LlmMessage(role='user', content='hi'),))
                _BadStreamServer.mode = 'post_finish_delta'
                with self.assertRaisesRegex(LlmProviderError, 'llm-provider-data-after-finish'):
                    list(adapter.stream(req))
                _BadStreamServer.mode = 'no_choice_done'
                with self.assertRaisesRegex(LlmProviderError, 'llm-provider-missing-choices'):
                    list(adapter.stream(req))
                _BadStreamServer.mode = 'no_finish_reason_done'
                with self.assertRaisesRegex(LlmProviderError, 'llm-provider-stream-incomplete'):
                    list(adapter.stream(req))
                _BadStreamServer.mode = 'dup_finish'
                with self.assertRaisesRegex(LlmProviderError, 'llm-provider-duplicate-terminal-event'):
                    list(adapter.stream(req))
            finally:
                srv.shutdown()
                srv.server_close()
                t_srv.join(timeout=2.0)

            # P1-03: Lock-wait expiry inside SQLite trace callback MUST fence expired lease cleanly!
            st_fence = SqliteAgentStoreBundle(root / 'fence-wait')
            try:
                st_fence.record_pending_turn(
                    turn_id='t-wait-1',
                    grant_id='g-w',
                    tenant_id='t-w',
                    work_order_id='wo-w',
                    request_digest='sha256:' + ('a' * 64),
                    execution_id='exec-w',
                    owner_id='w1',
                    owner_epoch=1,
                    lease_expires_at=time.time() + 0.08,
                    dispatch_state='not_dispatched',
                )
                st_fence._turn_db.set_trace_callback(
                    lambda sql: time.sleep(0.12) if 'FROM agent_turn_log' in sql else None
                )
                with self.assertRaisesRegex(ValueError, 'agent-execution-fenced'):
                    st_fence.authorize_turn_dispatch(
                        turn_id='t-wait-1',
                        execution_id='exec-w',
                        owner_epoch=1,
                        lease_expires_at=time.time() + 5.0,
                    )
                st_fence._turn_db.set_trace_callback(None)
            finally:
                st_fence.close()

            # 2. P2-06 & P2-07: Non-WAL checkpoint rejection & strict unclosed tool call path guard.
            non_wal_db = sqlite3.connect(str(root / 'delete_mode.sqlite'))
            try:
                non_wal_db.execute('PRAGMA journal_mode=DELETE')
                with self.assertRaisesRegex(RuntimeError, 'journal_mode=delete'):
                    _assert_wal_checkpoint_complete(non_wal_db, 'test')
            finally:
                non_wal_db.close()

            st_guard = SqliteAgentStoreBundle(root / 'guard-store')
            try:
                st_guard.issue_grant(
                    grant_id='g-g1',
                    tenant_id='t-guard',
                    principal_id='p-g1',
                    allowed_models=['m-same'],
                    budget_token_limit=500,
                    max_tokens_per_call=100,
                )
                st_guard.create_session(
                    session_id='s-g1',
                    tenant_id='t-guard',
                    principal_id='p-g1',
                    grant_id='g-g1',
                    system_prompt='',
                )
                res_tc = st_guard.append_session_entries_cas(
                    session_id='s-g1',
                    tenant_id='t-guard',
                    expected_version=1,
                    expected_active_leaf_id=None,
                    entries=[
                        {'role': 'user', 'content': 'u1', 'turn_id': 't1'},
                        {
                            'role': 'assistant',
                            'content': '',
                            'turn_id': 't1',
                            'tool_calls': [{'call_id': 'c1', 'name': 'echo', 'arguments_json': '{}'}],
                        },
                    ],
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-incomplete-tool-call-branch'):
                    st_guard.switch_session_leaf(
                        session_id='s-g1',
                        caller_tenant_id='t-guard',
                        caller_principal_id='p-g1',
                        target_entry_id=res_tc['active_leaf_id'],
                    )
            finally:
                st_guard.close()

            # 3. P1-01, P1-02, P1-03, P1-04, P1-05, P1-06, P1-07, P1-08, P1-09, P2-01, P2-03, P2-05:
            class _MultiStepScriptProvider:
                def __init__(self) -> None:
                    self.calls: list = []

                def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                    return LlmCompletionResponse(
                        provider_id='script',
                        model=request.model,
                        content='sync',
                        finish_reason='stop',
                        usage=LlmUsageRecord(
                            provider_id='script',
                            model=request.model,
                            prompt_tokens=2,
                            completion_tokens=2,
                            total_tokens=4,
                        ),
                        response_digest='sha256:' + ('a' * 64),
                    )

                def stream(self, request: LlmCompletionRequest, *, cancel_event=None, compat=None):
                    self.calls.append([(m.role, m.reasoning_content) for m in request.messages])
                    if request.messages and request.messages[-1].role != 'tool' and any(
                        'turn2' in (m.content or '') for m in request.messages if m.role == 'user'
                    ) and len([m for m in request.messages if m.role == 'user']) >= 2:
                        # Turn 2 step 1 triggers a tool call so Turn 2 step 2 checks same_turn isolation!
                        yield LlmStreamEvent(event_type='thinking_delta', thinking_delta='secret-turn2-r1', model=request.model)
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            choice_index=0,
                            tool_call_index=0,
                            tool_call_id='call-t2-1',
                            tool_name='echo_governed_module',
                            arguments_delta='{"message":"hi"}',
                            model=request.model,
                        )
                        u = LlmUsageRecord(provider_id='script', model=request.model, prompt_tokens=3, completion_tokens=3, total_tokens=6)
                        yield LlmStreamEvent(event_type='usage', usage=u, model=request.model)
                        yield LlmStreamEvent(event_type='completed', finish_reason='tool_calls', usage=u, model=request.model)
                        return
                    if request.tools and request.messages[-1].role != 'tool':
                        yield LlmStreamEvent(event_type='thinking_delta', thinking_delta='secret-turn1-r1', model=request.model)
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            choice_index=0,
                            tool_call_index=0,
                            tool_call_id='call-t1-1',
                            tool_name='echo_governed_module',
                            arguments_delta='{"message":"hi"}',
                            model=request.model,
                        )
                        u = LlmUsageRecord(provider_id='script', model=request.model, prompt_tokens=3, completion_tokens=3, total_tokens=6)
                        yield LlmStreamEvent(event_type='usage', usage=u, model=request.model)
                        yield LlmStreamEvent(event_type='completed', finish_reason='tool_calls', usage=u, model=request.model)
                        return
                    yield LlmStreamEvent(event_type='text_delta', text_delta='final-ok', model=request.model)
                    u2 = LlmUsageRecord(provider_id='script', model=request.model, prompt_tokens=3, completion_tokens=3, total_tokens=6)
                    yield LlmStreamEvent(event_type='usage', usage=u2, model=request.model)
                    yield LlmStreamEvent(event_type='completed', finish_reason='stop', usage=u2, model=request.model)

            prov = _MultiStepScriptProvider()
            runner = GovernedAgentLlmRunner(
                root / 'runner-rem',
                't-rem',
                prov,
                model_compat_map={
                    'm-rem': ModelCompatibility(
                        capture_reasoning=True,
                        expose_reasoning_to_client=False,
                        reasoning_replay='same_turn',
                    ),
                },
            )
            try:
                runner.issue_grant(
                    grant_id='g-rem',
                    principal_id='p-owner',
                    allowed_models=['m-rem'],
                    budget_token_limit=500,
                    max_tokens_per_call=100,
                )
                runner.create_session(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    grant_id='g-rem',
                )
                tool_def = LlmToolDefinition(name='echo_governed_module', description='Echo')

                # Complete Turn 1 with tool call + secret-turn1-r1 reasoning
                evs1 = list(runner.stream_session_turn(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    work_order_id='wo-r1',
                    model='m-rem',
                    user_message='turn1',
                    max_tokens=64,
                    tools=(tool_def,),
                    tool_executor=lambda n, a: {'echo': a.get('message')},
                ))
                self.assertEqual(evs1[-1].event_type, 'agent_end', evs1[-1].to_dict())

                # Complete Turn 2: on step 2, Turn 1's 'secret-turn1-r1' MUST NEVER leak onto wire!
                evs2 = list(runner.stream_session_turn(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    work_order_id='wo-r2',
                    model='m-rem',
                    user_message='turn2',
                    max_tokens=64,
                    tools=(tool_def,),
                    tool_executor=lambda n, a: {'echo': a.get('message')},
                ))
                self.assertEqual(evs2[-1].event_type, 'agent_end', evs2[-1].to_dict())
                turn2_step2_wire = prov.calls[-1]
                wired_reasonings = [rc for _, rc in turn2_step2_wire if rc]
                self.assertEqual(wired_reasonings, ['secret-turn2-r1'])

                # P1-05: Large wire reasoning_content causes pre-call budget reserve rejection
                runner.issue_grant(
                    grant_id='g-tight',
                    principal_id='p-owner',
                    allowed_models=['m-rem'],
                    budget_token_limit=20,
                    max_tokens_per_call=10,
                )
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner.execute_turn(
                        caller_tenant_id='t-rem',
                        caller_principal_id='p-owner',
                        grant_id='g-tight',
                        work_order_id='wo-tight-r',
                        request=LlmCompletionRequest(
                            model='m-rem',
                            messages=(
                                LlmMessage(role='assistant', content='a', reasoning_content='x' * 200),
                                LlmMessage(role='user', content='hi'),
                            ),
                            max_tokens=5,
                        ),
                    )

                # P1-02: register_run_intent conflict rejects wrong principal without clobbering active event
                ev_owner = runner.register_run_intent(
                    run_id='run-keep-owner',
                    principal_id='p-owner',
                    session_id='s-rem',
                    execution_id='exec-keep-1',
                )
                with self.assertRaises(PermissionError):
                    runner.register_run_intent(
                        run_id='run-keep-owner',
                        principal_id='p-attacker',
                        session_id='s-rem',
                        execution_id='exec-keep-2',
                    )
                # P1-01: Non-owner delete_session MUST reject BEFORE cancelling owner's active run!
                with self.assertRaisesRegex(PermissionError, 'agent-session-principal-mismatch'):
                    runner.delete_session(
                        caller_tenant_id='t-rem',
                        caller_principal_id='p-attacker',
                        session_id='s-rem',
                    )
                self.assertFalse(ev_owner.is_set())
                self.assertFalse(runner.is_run_cancelled('run-keep-owner'))

                # P1-07: Cancelling inside `tool_call_start` cancels claim and skips `tool_executor`!
                tool_called = {'n': 0}

                def _never_tool(name, args):
                    tool_called['n'] += 1
                    return {'ok': True}

                gen_cancel = runner.stream_session_turn(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    work_order_id='wo-rcancel',
                    model='m-rem',
                    user_message='turn-cancel-mid',
                    max_tokens=64,
                    tools=(tool_def,),
                    tool_executor=_never_tool,
                    run_id='run-mid-cancel',
                )
                seen_mid = []
                for ev in gen_cancel:
                    seen_mid.append(ev.event_type)
                    if ev.event_type == 'tool_call_start':
                        runner.request_run_cancellation(
                            run_id='run-mid-cancel',
                            caller_tenant_id='t-rem',
                            caller_principal_id='p-owner',
                            reason='mid-tool-abort',
                        )
                self.assertEqual(tool_called['n'], 0)
                self.assertEqual(seen_mid[-1], 'cancelled')

                # P1-08: Active session turn slot blocks both second concurrent turn AND mid-flight branch_session!
                slot_tool_calls = {'n': 0}

                def _slot_tool(name, args):
                    slot_tool_calls['n'] += 1
                    return {'ok': True}

                gen_slot = runner.stream_session_turn(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    work_order_id='wo-slot',
                    model='m-rem',
                    user_message='turn1',
                    max_tokens=64,
                    tools=(tool_def,),
                    tool_executor=_slot_tool,
                )
                first_ev = next(gen_slot)
                self.assertEqual(first_ev.event_type, 'agent_start')
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    next(
                        runner.stream_session_turn(
                            caller_tenant_id='t-rem',
                            caller_principal_id='p-owner',
                            session_id='s-rem',
                            work_order_id='wo-slot-2',
                            model='m-rem',
                            user_message='turn1',
                            max_tokens=64,
                        )
                    )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    runner.branch_session(
                        caller_tenant_id='t-rem',
                        caller_principal_id='p-owner',
                        session_id='s-rem',
                        target_entry_id=None,
                        expected_version=runner.get_session_tree(
                            caller_tenant_id='t-rem',
                            caller_principal_id='p-owner',
                            session_id='s-rem',
                        )['version'],
                    )
                gen_slot.close()
                self.assertEqual(slot_tool_calls['n'], 0)

                # P1-07 (GeneratorExit at tool_call_start): closing generator MUST NOT leave claim in 'claimed'!
                gen_close_claim = runner.stream_session_turn(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    work_order_id='wo-close-claim',
                    model='m-rem',
                    user_message='turn1',
                    max_tokens=64,
                    tools=(tool_def,),
                    tool_executor=_never_tool,
                )
                for ev in gen_close_claim:
                    if ev.event_type == 'tool_call_start':
                        gen_close_claim.close()
                        break
                self.assertEqual(tool_called['n'], 0)
                leftover_claimed = runner._store._turn_db.execute(
                    "SELECT COUNT(*) FROM agent_tool_call_claims WHERE turn_id LIKE 'wo-close-claim%' AND status = 'claimed'"
                ).fetchone()[0]
                self.assertEqual(leftover_claimed, 0)

                # P1-01 & P1-09: Owner delete_session purges `agent_tool_call_claims` in turn log DB & cancels owner run
                del_res = runner.delete_session(
                    caller_tenant_id='t-rem',
                    caller_principal_id='p-owner',
                    session_id='s-rem',
                    reason='purge-claims-check',
                )
                self.assertEqual(del_res['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                self.assertTrue(ev_owner.is_set())
                self.assertEqual(
                    runner._store._turn_db.execute(
                        "SELECT COUNT(*) FROM agent_tool_call_claims WHERE session_id = 's-rem'"
                    ).fetchone()[0],
                    0,
                )
            finally:
                runner.close()

            # 4. P1-10, P2-11, P2-14, P2-15: v2 on stream Chat/Turns, Responses order parity, WS stream_id/cancel, dup headers
            class _ToolFirstResponsesRuntime(MultiTenantPlatformRuntime):
                pass

            with TemporaryDirectory() as td_rt:
                rt2 = _ToolFirstResponsesRuntime(Path(td_rt))
                try:
                    with rt2._lease_agent_runner('t1', 'p1', 't1') as r2:
                        r2.issue_grant(
                            grant_id='g1',
                            principal_id='p1',
                            allowed_models=['veronica-stub-v1'],
                            budget_token_limit=2000,
                            max_tokens_per_call=300,
                        )
                        sess_w = r2.create_session(
                            caller_tenant_id='t1',
                            caller_principal_id='p1',
                            session_id='s-w1',
                            grant_id='g1',
                        )

                        def _tool_then_text_stream(request, *, cancel_event=None, compat=None):
                            yield LlmStreamEvent(
                                event_type='tool_call_delta',
                                choice_index=0,
                                tool_call_index=0,
                                tool_call_id='call-first-1',
                                tool_name='echo_governed_module',
                                arguments_delta='{"a":1}',
                                model=request.model,
                            )
                            yield LlmStreamEvent(event_type='text_delta', text_delta='after-tool', model=request.model)
                            u = LlmUsageRecord(provider_id='t-first', model=request.model, prompt_tokens=2, completion_tokens=2, total_tokens=4)
                            yield LlmStreamEvent(event_type='usage', usage=u, model=request.model)
                            yield LlmStreamEvent(event_type='completed', finish_reason='tool_calls', usage=u, model=request.model)

                        r2._provider.stream = _tool_then_text_stream

                    # Responses SSE output_index ordering matches output items & msg_<turn_id> IDs (P2-11)
                    first_b, rest_b = rt2.open_openai_responses_stream(
                        't1',
                        'p1',
                        't1',
                        {'model': 'veronica-stub-v1', 'input': 'hi2', 'grant_id': 'g1', 'stream': True},
                    )
                    full_sse = (first_b + b''.join(rest_b)).decode('utf-8')
                    completed_line = [ln[6:] for ln in full_sse.splitlines() if '"response.completed"' in ln][0]
                    comp_doc = json.loads(completed_line)['response']
                    self.assertEqual([it['type'] for it in comp_doc['output']], ['function_call', 'message'])
                    self.assertTrue(comp_doc['output'][1]['id'].startswith('msg_'))
                    self.assertTrue(comp_doc['output'][0]['id'].startswith('fc_'))

                    verifier = InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
                    app2 = MultiTenantAsgiAdapter(rt2, signature_verifier=HmacSignatureAdapter(verifier))

                    # P1-10: v1 signature rejected on Chat Completions & Session Turns when stream=True
                    for spath, spayload in (
                        ('/v1/tenants/t1/openai/v1/chat/completions', {'model': 'veronica-stub-v1', 'messages': [{'role': 'user', 'content': 'hi'}], 'stream': True}),
                        (f'/v1/tenants/t1/agent/sessions/{sess_w["session_id"]}/turns', {'work_order_id': 'wo-v1', 'model': 'veronica-stub-v1', 'message': 'hi', 'stream': True}),
                    ):
                        sbody = json.dumps(spayload).encode('utf-8')
                        sh1 = sign_interservice_headers(
                            secret,
                            'POST',
                            spath,
                            sbody,
                            extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1', 'X-Veronica-Grant-Id': 'g1'},
                            sig_version=1,
                        )
                        st_v1, _, res_v1 = _asgi_http_call(app2, 'POST', spath, headers=sh1, body=sbody)
                        self.assertEqual(st_v1, 401)
                        self.assertIn('auth-signature-v2-required', str(res_v1))

                    # P2-15: Duplicate caller header rejected even without verifier
                    app_no_auth = MultiTenantAsgiAdapter(rt2, signature_verifier=None)
                    req_dup = HttpAdapterRequest(
                        method='GET',
                        path='/v1/tenants/t1/agent/sessions',
                        headers=(('x-veronica-tenant-id', 't1'), ('x-veronica-tenant-id', 't1'), ('x-veronica-principal-id', 'p1')),
                    )
                    resp_dup = app_no_auth.handle_request(req_dup)
                    self.assertEqual(resp_dup.status_code, 401)

                    # P2-12: ASGI SSE client disconnect BEFORE first chunk cancels producer immediately without hang
                    early_cancel_seen = threading.Event()

                    async def _early_disconnect_test() -> list:
                        sent_ev: list = []
                        calls = {'n': 0}

                        async def _recv() -> dict:
                            calls['n'] += 1
                            if calls['n'] == 1:
                                return {'type': 'http.request', 'body': b'', 'more_body': False}
                            await asyncio.sleep(0.05)
                            return {'type': 'http.disconnect'}

                        async def _snd(msg: dict) -> None:
                            sent_ev.append(msg)

                        def _slow_factory(cancel_ev: threading.Event):
                            if not cancel_ev.wait(timeout=3.0):
                                raise RuntimeError('expected-early-disconnect')
                            early_cancel_seen.set()
                            raise ValueError('agent-turn-cancelled')

                        await asyncio.wait_for(
                            app_no_auth._send_asgi_sse(_slow_factory, _recv, _snd),
                            timeout=3.0,
                        )
                        return sent_ev

                    asyncio.run(_early_disconnect_test())
                    self.assertTrue(early_cancel_seen.is_set())

                    # P2-14: Dual-stream WS attaches stream_id and targeted run.cancel leaves sibling stream intact
                    app_ws = MultiTenantAsgiAdapter(
                        rt2,
                        signature_verifier=HmacSignatureAdapter(verifier),
                        ws_allowed_origins=('https://console.example',),
                    )
                    ws_p = '/v1/tenants/t1/openai/v1/responses'
                    ws_hdrs = list(
                        sign_interservice_headers(
                            secret,
                            'GET',
                            ws_p,
                            b'',
                            extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                            sig_version=2,
                        ).items()
                    ) + [('Origin', 'https://console.example')]
                    s1_hold = threading.Event()

                    with rt2._lease_agent_runner('t1', 'p1', 't1') as r_ws:
                        def _dual_stream(request, *, cancel_event=None, compat=None):
                            last_msg = request.messages[-1].content
                            if 'slow-one' in last_msg:
                                for _ in range(40):
                                    if cancel_event is not None and cancel_event.is_set():
                                        raise LlmProviderError('llm-provider-stream-cancelled')
                                    if s1_hold.wait(timeout=0.05):
                                        break
                            yield LlmStreamEvent(event_type='text_delta', text_delta='done:' + last_msg, model=request.model)
                            u = LlmUsageRecord(provider_id='ws-dual', model=request.model, prompt_tokens=1, completion_tokens=1, total_tokens=2)
                            yield LlmStreamEvent(event_type='usage', usage=u, model=request.model)
                            yield LlmStreamEvent(event_type='completed', finish_reason='stop', usage=u, model=request.model)

                        r_ws._provider.stream = _dual_stream

                    ws_out = _ws_run_session(
                        app_ws,
                        ws_p,
                        headers=ws_hdrs,
                        client_events=[
                            {
                                'type': 'websocket.receive',
                                'text': json.dumps({
                                    'type': 'response.create',
                                    'stream_id': 'st-a',
                                    'model': 'veronica-stub-v1',
                                    'input': 'slow-one',
                                    'grant_id': 'g1',
                                }),
                            },
                            {
                                'type': 'websocket.receive',
                                'text': json.dumps({
                                    'type': 'response.create',
                                    'stream_id': 'st-b',
                                    'model': 'veronica-stub-v1',
                                    'input': 'fast-two',
                                    'grant_id': 'g1',
                                }),
                            },
                            {
                                'type': 'websocket.receive',
                                '_delay': 0.15,
                                'text': json.dumps({
                                    'type': 'run.cancel',
                                    'stream_id': 'nonexistent-stream',
                                }),
                            },
                            {
                                'type': 'websocket.receive',
                                '_delay': 0.05,
                                'text': json.dumps({
                                    'type': 'run.cancel',
                                    'stream_id': 'st-a',
                                }),
                            },
                            {'type': 'websocket.disconnect', '_delay': 0.35},
                        ],
                    )
                    s1_hold.set()
                    ws_jsons = [json.loads(m['text']) for m in ws_out if m.get('type') == 'websocket.send']
                    self.assertTrue(any(j.get('type') == 'error' and 'ws-stream-not-found:nonexistent-stream' in str(j.get('error')) for j in ws_jsons))
                    self.assertTrue(any(j.get('stream_id') == 'st-b' and j.get('type') == 'response.completed' for j in ws_jsons))

                    # P2-15: Malformed Origin with path/query rejected fail-closed (1008 ws-origin-invalid)
                    bad_origin_hdrs = [
                        (k, v) for k, v in ws_hdrs if k.lower() != 'origin'
                    ] + [('Origin', 'https://console.example/path?bad=1')]
                    ws_bad_orig = _ws_run_session(app_ws, ws_p, headers=bad_origin_hdrs)
                    self.assertEqual(ws_bad_orig[0]['code'], 1008)
                    self.assertEqual(ws_bad_orig[0]['reason'], 'ws-origin-invalid')

                    # P2-14: Cancelling by exact response.created.response.id succeeds and cancels slow stream!
                    s1_hold.clear()
                    resp_id_holder: dict = {'id': ''}
                    sent_rid_test: list = []
                    ws_hdrs_rid = list(
                        sign_interservice_headers(
                            secret,
                            'GET',
                            ws_p,
                            b'',
                            extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'p1'},
                            sig_version=2,
                        ).items()
                    ) + [('Origin', 'https://console.example')]

                    async def _cancel_by_response_id() -> None:
                        q_in: asyncio.Queue = asyncio.Queue()
                        await q_in.put({'type': 'websocket.connect'})
                        await q_in.put({
                            'type': 'websocket.receive',
                            'text': json.dumps({
                                'type': 'response.create',
                                'stream_id': 'st-rid',
                                'model': 'veronica-stub-v1',
                                'input': 'slow-one',
                                'grant_id': 'g1',
                            }),
                        })

                        async def _recv() -> dict:
                            return await q_in.get()

                        async def _snd(msg: dict) -> None:
                            sent_rid_test.append(msg)
                            if msg.get('type') == 'websocket.send':
                                obj = json.loads(msg['text'])
                                if obj.get('type') == 'response.created' and not resp_id_holder['id']:
                                    resp_id_holder['id'] = obj['response']['id']
                                    await q_in.put({
                                        'type': 'websocket.receive',
                                        'text': json.dumps({
                                            'type': 'response.cancel',
                                            'response_id': resp_id_holder['id'],
                                        }),
                                    })
                                elif obj.get('type') == 'run.cancelled':
                                    await q_in.put({'type': 'websocket.disconnect'})

                        await asyncio.wait_for(
                            app_ws(
                                {'type': 'websocket', 'path': ws_p, 'query_string': b'', 'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in ws_hdrs_rid]},
                                _recv,
                                _snd,
                            ),
                            timeout=4.0,
                        )

                    asyncio.run(_cancel_by_response_id())
                    s1_hold.set()
                    rid_objs = [json.loads(m['text']) for m in sent_rid_test if m.get('type') == 'websocket.send']
                    self.assertTrue(any(o.get('type') == 'run.cancelled' and o.get('cancel_requested') is True for o in rid_objs))

                    # P2-11 & P3-04: Late tool identity sync + usage_unresolved increments on eof-before-done
                    with rt2._lease_agent_runner('t1', 'p1', 't1') as r_late:
                        def _late_id_stream(request, *, cancel_event=None, compat=None):
                            yield LlmStreamEvent(
                                event_type='tool_call_delta',
                                choice_index=0,
                                tool_call_index=0,
                                tool_call_id='',
                                tool_name='',
                                arguments_delta='{"a":',
                                model=request.model,
                            )
                            yield LlmStreamEvent(
                                event_type='tool_call_delta',
                                choice_index=0,
                                tool_call_index=0,
                                tool_call_id='call-late-99',
                                tool_name='echo_governed_module',
                                arguments_delta='1}',
                                model=request.model,
                            )
                            u = LlmUsageRecord(provider_id='late', model=request.model, prompt_tokens=1, completion_tokens=1, total_tokens=2)
                            yield LlmStreamEvent(event_type='usage', usage=u, model=request.model)
                            yield LlmStreamEvent(event_type='completed', finish_reason='tool_calls', usage=u, model=request.model)

                        r_late._provider.stream = _late_id_stream
                    fb_late, rb_late = rt2.open_openai_responses_stream(
                        't1', 'p1', 't1',
                        {'model': 'veronica-stub-v1', 'input': 'late-id', 'grant_id': 'g1', 'stream': True},
                    )
                    late_txt = (fb_late + b''.join(rb_late)).decode('utf-8')
                    done_lines = [json.loads(ln[6:]) for ln in late_txt.splitlines() if '"response.output_item.done"' in ln]
                    self.assertEqual(done_lines[0]['item']['call_id'], 'call-late-99')
                    self.assertEqual(done_lines[0]['item']['name'], 'echo_governed_module')

                    unres_before = rt2.runtime_counts()['usage_unresolved_total']
                    with rt2._lease_agent_runner('t1', 'p1', 't1') as r_eof:
                        def _eof_err_stream(request, *, cancel_event=None, compat=None):
                            yield LlmStreamEvent(event_type='text_delta', text_delta='part', model=request.model)
                            raise LlmProviderError('llm-provider-stream-eof-before-done')

                        r_eof._provider.stream = _eof_err_stream
                    fb_eof, rb_eof = rt2.open_openai_responses_stream(
                        't1', 'p1', 't1',
                        {'model': 'veronica-stub-v1', 'input': 'eof-test', 'grant_id': 'g1', 'stream': True},
                    )
                    _ = fb_eof + b''.join(rb_eof)
                    self.assertGreater(rt2.runtime_counts()['usage_unresolved_total'], unres_before)
                finally:
                    rt2.close()

    def test_round3_cas_slot_drain_serialization_and_no_typeerror_masking(self) -> None:
        with TemporaryDirectory() as td:
            root = Path(td)
            store = SqliteAgentStoreBundle(root)
            try:
                store.issue_grant(
                    grant_id='g-r3',
                    tenant_id='t1',
                    principal_id='p1',
                    allowed_models=['veronica-stub-v1'],
                    budget_token_limit=5000,
                    max_tokens_per_call=200,
                )
                sess = store.create_session(
                    session_id='s-r3',
                    tenant_id='t1',
                    principal_id='p1',
                    grant_id='g-r3',
                    system_prompt='r3-prompt',
                )
                v0 = int(sess['version'])
                leaf0 = sess['active_leaf_id']

                # 1. P1-08: Expired slot A taken over by B then released (active_turn_exec_id == '')
                # still leaves version/leaf unchanged, yet late CAS write by A or expired C must fail.
                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-active-legacy',
                    lease_expires_at=time.time() + 60.0,
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    store.append_session_messages(
                        session_id='s-r3',
                        tenant_id='t1',
                        messages=[{'role': 'user', 'content': 'legacy-append-blocked'}],
                    )
                with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                    store.acquire_session_turn_slot(
                        session_id='s-r3',
                        caller_tenant_id='t1',
                        caller_principal_id='p1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        execution_id='',
                        lease_expires_at=time.time() + 10.0,
                    )
                self.assertFalse(store.verify_session_turn_slot(session_id='s-r3', execution_id='', expected_version=v0))
                with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                    store.append_session_entries_cas(
                        session_id='s-r3',
                        tenant_id='t1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        entries=[{'role': 'user', 'content': 'empty-exec', 'tool_calls': []}],
                        execution_id='',
                    )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-active-legacy')

                # Mid-transaction lease expiry after precheck must fail final UPDATE and roll back entries.
                entries_before_mid = int(
                    store._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                        ('s-r3',),
                    ).fetchone()[0]
                )
                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-mid',
                    lease_expires_at=time.time() + 0.06,
                )
                slept_mid = {'done': False}

                def _delay_on_insert(sql_text: str) -> None:
                    if not slept_mid['done'] and 'INSERT INTO agent_session_entries' in sql_text:
                        slept_mid['done'] = True
                        time.sleep(0.12)

                store._session_db.set_trace_callback(_delay_on_insert)
                try:
                    with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                        store.append_session_entries_cas(
                            session_id='s-r3',
                            tenant_id='t1',
                            expected_version=v0,
                            expected_active_leaf_id=leaf0,
                            entries=[{'role': 'user', 'content': 'mid-tx-expire', 'tool_calls': []}],
                            execution_id='exec-slot-mid',
                        )
                finally:
                    store._session_db.set_trace_callback(None)
                tree_mid = store.get_session_tree(session_id='s-r3', caller_tenant_id='t1', caller_principal_id='p1')
                self.assertEqual(int(tree_mid['version']), v0)
                self.assertEqual(tree_mid['active_leaf_id'], leaf0)
                self.assertEqual(
                    int(store._session_db.execute('SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?', ('s-r3',)).fetchone()[0]),
                    entries_before_mid,
                )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-mid')

                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-A',
                    lease_expires_at=time.time() - 5.0,
                )
                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-active-legacy',
                    lease_expires_at=time.time() + 60.0,
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    store.append_session_messages(
                        session_id='s-r3',
                        tenant_id='t1',
                        messages=[{'role': 'user', 'content': 'legacy-append-blocked'}],
                    )
                with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                    store.acquire_session_turn_slot(
                        session_id='s-r3',
                        caller_tenant_id='t1',
                        caller_principal_id='p1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        execution_id='',
                        lease_expires_at=time.time() + 10.0,
                    )
                self.assertFalse(store.verify_session_turn_slot(session_id='s-r3', execution_id='', expected_version=v0))
                with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                    store.append_session_entries_cas(
                        session_id='s-r3',
                        tenant_id='t1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        entries=[{'role': 'user', 'content': 'empty-exec', 'tool_calls': []}],
                        execution_id='',
                    )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-active-legacy')

                # Mid-transaction lease expiry after precheck must fail final UPDATE and roll back entries.
                entries_before_mid = int(
                    store._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                        ('s-r3',),
                    ).fetchone()[0]
                )
                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-mid',
                    lease_expires_at=time.time() + 0.06,
                )
                slept_mid = {'done': False}

                def _delay_on_insert(sql_text: str) -> None:
                    if not slept_mid['done'] and 'INSERT INTO agent_session_entries' in sql_text:
                        slept_mid['done'] = True
                        time.sleep(0.12)

                store._session_db.set_trace_callback(_delay_on_insert)
                try:
                    with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                        store.append_session_entries_cas(
                            session_id='s-r3',
                            tenant_id='t1',
                            expected_version=v0,
                            expected_active_leaf_id=leaf0,
                            entries=[{'role': 'user', 'content': 'mid-tx-expire', 'tool_calls': []}],
                            execution_id='exec-slot-mid',
                        )
                finally:
                    store._session_db.set_trace_callback(None)
                tree_mid = store.get_session_tree(session_id='s-r3', caller_tenant_id='t1', caller_principal_id='p1')
                self.assertEqual(int(tree_mid['version']), v0)
                self.assertEqual(tree_mid['active_leaf_id'], leaf0)
                self.assertEqual(
                    int(store._session_db.execute('SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?', ('s-r3',)).fetchone()[0]),
                    entries_before_mid,
                )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-mid')

                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-B',
                    lease_expires_at=time.time() + 60.0,
                )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-B')
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    store.append_session_entries_cas(
                        session_id='s-r3',
                        tenant_id='t1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        entries=[{'role': 'user', 'content': 'stale-A', 'tool_calls': []}],
                        execution_id='exec-slot-A',
                    )
                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-active-legacy',
                    lease_expires_at=time.time() + 60.0,
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    store.append_session_messages(
                        session_id='s-r3',
                        tenant_id='t1',
                        messages=[{'role': 'user', 'content': 'legacy-append-blocked'}],
                    )
                with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                    store.acquire_session_turn_slot(
                        session_id='s-r3',
                        caller_tenant_id='t1',
                        caller_principal_id='p1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        execution_id='',
                        lease_expires_at=time.time() + 10.0,
                    )
                self.assertFalse(store.verify_session_turn_slot(session_id='s-r3', execution_id='', expected_version=v0))
                with self.assertRaisesRegex(ValueError, 'agent-invalid-execution-id'):
                    store.append_session_entries_cas(
                        session_id='s-r3',
                        tenant_id='t1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        entries=[{'role': 'user', 'content': 'empty-exec', 'tool_calls': []}],
                        execution_id='',
                    )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-active-legacy')

                # Mid-transaction lease expiry after precheck must fail final UPDATE and roll back entries.
                entries_before_mid = int(
                    store._session_db.execute(
                        'SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?',
                        ('s-r3',),
                    ).fetchone()[0]
                )
                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-mid',
                    lease_expires_at=time.time() + 0.06,
                )
                slept_mid = {'done': False}

                def _delay_on_insert(sql_text: str) -> None:
                    if not slept_mid['done'] and 'INSERT INTO agent_session_entries' in sql_text:
                        slept_mid['done'] = True
                        time.sleep(0.12)

                store._session_db.set_trace_callback(_delay_on_insert)
                try:
                    with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                        store.append_session_entries_cas(
                            session_id='s-r3',
                            tenant_id='t1',
                            expected_version=v0,
                            expected_active_leaf_id=leaf0,
                            entries=[{'role': 'user', 'content': 'mid-tx-expire', 'tool_calls': []}],
                            execution_id='exec-slot-mid',
                        )
                finally:
                    store._session_db.set_trace_callback(None)
                tree_mid = store.get_session_tree(session_id='s-r3', caller_tenant_id='t1', caller_principal_id='p1')
                self.assertEqual(int(tree_mid['version']), v0)
                self.assertEqual(tree_mid['active_leaf_id'], leaf0)
                self.assertEqual(
                    int(store._session_db.execute('SELECT COUNT(*) FROM agent_session_entries WHERE session_id = ?', ('s-r3',)).fetchone()[0]),
                    entries_before_mid,
                )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-mid')

                store.acquire_session_turn_slot(
                    session_id='s-r3',
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    expected_version=v0,
                    expected_active_leaf_id=leaf0,
                    execution_id='exec-slot-C',
                    lease_expires_at=time.time() - 1.0,
                )
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    store.append_session_entries_cas(
                        session_id='s-r3',
                        tenant_id='t1',
                        expected_version=v0,
                        expected_active_leaf_id=leaf0,
                        entries=[{'role': 'user', 'content': 'expired-C', 'tool_calls': []}],
                        execution_id='exec-slot-C',
                    )
                store.release_session_turn_slot(session_id='s-r3', execution_id='exec-slot-C')

                # 2. Unserializable tool output fails tool claim cleanly instead of leaving 'claimed'.
                class _ToolCallingProvider:
                    def complete(self, request, *, compat=None):
                        return LlmCompletionResponse(
                            provider_id='stub',
                            model=request.model,
                            content='',
                            finish_reason='tool_calls',
                            tool_calls=(
                                LlmToolCall(
                                    call_id='call-bad-ser-1',
                                    name='bad_ser_tool',
                                    arguments_json='{}',
                                ),
                            ),
                            usage=LlmUsageRecord(
                                provider_id='stub',
                                model=request.model,
                                prompt_tokens=2,
                                completion_tokens=2,
                                total_tokens=4,
                            ),
                            response_digest='sha256:' + ('1' * 64),
                        )

                    def stream(self, request, *, cancel_event=None, compat=None):
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            choice_index=0,
                            tool_call_index=0,
                            tool_call_id='call-bad-ser-2',
                            tool_name='bad_ser_tool',
                            arguments_delta='{}',
                            model=request.model,
                        )
                        u = LlmUsageRecord(
                            provider_id='stub',
                            model=request.model,
                            prompt_tokens=2,
                            completion_tokens=2,
                            total_tokens=4,
                        )
                        yield LlmStreamEvent(event_type='usage', usage=u, model=request.model)
                        yield LlmStreamEvent(event_type='completed', finish_reason='tool_calls', usage=u, model=request.model)

                runner = GovernedAgentLlmRunner(root, 't1', _ToolCallingProvider(), store=store)
                with self.assertRaises(TypeError):
                    runner.execute_tool_loop(
                        caller_tenant_id='t1',
                        caller_principal_id='p1',
                        grant_id='g-r3',
                        work_order_id='wo-bad-ser-1',
                        model='veronica-stub-v1',
                        messages=(LlmMessage(role='user', content='go'),),
                        tools=(LlmToolDefinition(name='bad_ser_tool', description='bad'),),
                        allowed_tools=['bad_ser_tool'],
                        tool_executor=lambda _n, _a: {'unserializable': {1, 2}},
                        max_tokens=30,
                    )
                gen = runner.stream_session_turn(
                    caller_tenant_id='t1',
                    caller_principal_id='p1',
                    session_id='s-r3',
                    work_order_id='wo-bad-ser-2',
                    model='veronica-stub-v1',
                    user_message='go',
                    tools=(LlmToolDefinition(name='bad_ser_tool', description='bad'),),
                    allowed_tools=['bad_ser_tool'],
                    tool_executor=lambda _n, _a: {'unserializable': {3, 4}},
                    max_tokens=30,
                )
                stream_events = list(gen)
                self.assertTrue(any(ev.event_type == 'error' for ev in stream_events))
                claims = store._turn_db.execute(
                    'SELECT tool_call_id, status FROM agent_tool_call_claims WHERE tenant_id = ?',
                    ('t1',),
                ).fetchall()
                self.assertEqual(sorted(claims), [('call-bad-ser-1', 'failed'), ('call-bad-ser-2', 'failed')])

                # 3. Internal TypeError inside store/verifier adapters matching expected kwargs must propagate once.
                class _BuggyTypeErrorStore(SqliteAgentStoreBundle):
                    def __init__(self, data_dir: Path) -> None:
                        super().__init__(data_dir)
                        self.record_calls: list = []
                        self.cas_calls: list = []

                    def record_completed_turn(
                        self,
                        *,
                        turn_id,
                        grant_id,
                        tenant_id,
                        work_order_id,
                        request_digest,
                        response_digest,
                        usage_entry_digest,
                        receipt_digest,
                        expected_execution_id=None,
                        expected_owner_epoch=None,
                    ):
                        self.record_calls.append(expected_execution_id is not None)
                        raise TypeError('internal-store-typeerror-bug')

                class _BuggyCasStore(SqliteAgentStoreBundle):
                    def __init__(self, data_dir: Path) -> None:
                        super().__init__(data_dir)
                        self.cas_calls: list = []

                    def append_session_entries_cas(
                        self,
                        *,
                        session_id,
                        tenant_id,
                        expected_version,
                        expected_active_leaf_id,
                        entries,
                        execution_id=None,
                    ):
                        self.cas_calls.append(execution_id is not None)
                        raise TypeError('internal-cas-typeerror-bug')

                class _OkProvider:
                    def complete(self, request, *, compat=None):
                        return LlmCompletionResponse(
                            provider_id='stub',
                            model=request.model,
                            content='ok',
                            finish_reason='stop',
                            usage=LlmUsageRecord(
                                provider_id='stub',
                                model=request.model,
                                prompt_tokens=1,
                                completion_tokens=1,
                                total_tokens=2,
                            ),
                            response_digest='sha256:' + ('2' * 64),
                        )

                bug_root = root / 'bug_store'
                bug_root.mkdir()
                buggy_store = _BuggyTypeErrorStore(bug_root)
                try:
                    buggy_store.issue_grant(
                        grant_id='g-bug',
                        tenant_id='t1',
                        principal_id='p1',
                        allowed_models=['veronica-stub-v1'],
                        budget_token_limit=500,
                        max_tokens_per_call=50,
                    )
                    runner_bug = GovernedAgentLlmRunner(bug_root, 't1', _OkProvider(), store=buggy_store)
                    with self.assertRaisesRegex(TypeError, 'internal-store-typeerror-bug'):
                        runner_bug.execute_turn(
                            caller_tenant_id='t1',
                            caller_principal_id='p1',
                            grant_id='g-bug',
                            work_order_id='wo-bug-te',
                            request=LlmCompletionRequest(model='veronica-stub-v1', messages=(LlmMessage(role='user', content='hi'),), max_tokens=20),
                        )
                    self.assertEqual(buggy_store.record_calls, [True])
                finally:
                    buggy_store.close()

                cas_root = root / 'cas_bug_store'
                cas_root.mkdir()
                cas_store = _BuggyCasStore(cas_root)
                try:
                    cas_store.issue_grant(
                        grant_id='g-cas-bug',
                        tenant_id='t1',
                        principal_id='p1',
                        allowed_models=['veronica-stub-v1'],
                        budget_token_limit=500,
                        max_tokens_per_call=50,
                    )
                    cas_store.create_session(
                        session_id='s-cas-bug',
                        tenant_id='t1',
                        principal_id='p1',
                        grant_id='g-cas-bug',
                        system_prompt='sys',
                    )
                    runner_cas = GovernedAgentLlmRunner(cas_root, 't1', _OkProvider(), store=cas_store)
                    with self.assertRaisesRegex(TypeError, 'internal-cas-typeerror-bug'):
                        runner_cas.execute_session_turn(
                            caller_tenant_id='t1',
                            caller_principal_id='p1',
                            session_id='s-cas-bug',
                            work_order_id='wo-cas-bug',
                            model='veronica-stub-v1',
                            user_message='hello',
                            max_tokens=20,
                        )
                    self.assertEqual(cas_store.cas_calls, [True])
                finally:
                    cas_store.close()

                class _BuggyV2Verifier:
                    def __init__(self) -> None:
                        self.calls: list = []

                    def verify_request(
                        self,
                        method: str,
                        path: str,
                        headers,
                        body: bytes,
                        *,
                        extra_signed_headers=(),
                        require_v2: bool = False,
                    ) -> None:
                        self.calls.append(require_v2)
                        raise TypeError('internal-verifier-typeerror-bug')

                rt_v = MultiTenantPlatformRuntime(root / 'rt_v')
                v_bug = _BuggyV2Verifier()
                try:
                    app_v = MultiTenantAsgiAdapter(rt_v, signature_verifier=v_bug)
                    with self.assertRaisesRegex(TypeError, 'internal-verifier-typeerror-bug'):
                        app_v._verify_signature(
                            HttpAdapterRequest(method='GET', path='/v1/tenants/t1/workorders', headers=(), body=b''),
                            {},
                            b'',
                            bind_caller_headers=False,
                        )
                    self.assertEqual(v_bug.calls, [False])
                finally:
                    rt_v.close()
            finally:
                store.close()

    def test_adapter_originated_stream_mode_observability_all_paths(self) -> None:
        from veronica.adapters.llm_provider_boundary import (
            DeterministicStubLlmAdapter,
            RoutingLlmProviderAdapter,
            _build_normalized_response,
        )

        class _SyncOnlyProvider:
            def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                return _build_normalized_response(
                    content='sync fallback body',
                    finish_reason='stop',
                    model=request.model,
                    provider_id='sync-only-provider',
                    prompt_tokens=3,
                    completion_tokens=3,
                    total_tokens=6,
                )

        class _UnspecifiedModeStreamingProvider:
            def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                return _build_normalized_response(
                    content='a b c',
                    finish_reason='stop',
                    model=request.model,
                    provider_id='opaque-stream-provider',
                    prompt_tokens=2,
                    completion_tokens=3,
                    total_tokens=5,
                )

            def stream(self, request: LlmCompletionRequest, *, cancel_event=None, compat=None):
                # Emits multiple text_delta chunks WITHOUT declaring stream_mode -> must report 'unknown', never guess!
                resp = self.complete(request)
                for tok in ('a', ' ', 'b', ' ', 'c'):
                    yield LlmStreamEvent(event_type='text_delta', text_delta=tok, model=resp.model, provider_id='opaque-stream-provider')
                yield LlmStreamEvent(event_type='usage', usage=resp.usage, model=resp.model, provider_id='opaque-stream-provider')
                yield LlmStreamEvent(
                    event_type='completed',
                    finish_reason='stop',
                    usage=resp.usage,
                    response_digest=resp.response_digest,
                    content=resp.content,
                    model=resp.model,
                    provider_id='opaque-stream-provider',
                )

        class _FailingStreamProvider:
            def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                raise LlmProviderError('boom')

            def stream(self, request: LlmCompletionRequest, *, cancel_event=None, compat=None):
                raise LlmProviderError('upstream-stream-boom')
                yield  # pragma: no cover

        def _run_session_stream(provider, root_dir: Path, *, cancel_before: bool = False):
            runner = GovernedAgentLlmRunner(root_dir, 't-sm', provider)
            try:
                runner.issue_grant(
                    grant_id='g-sm',
                    principal_id='p-sm',
                    allowed_models=['m-1'],
                    budget_token_limit=500,
                    max_tokens_per_call=64,
                )
                runner.create_session(
                    caller_tenant_id='t-sm',
                    caller_principal_id='p-sm',
                    session_id='s-sm',
                    grant_id='g-sm',
                    system_prompt='sys',
                )
                cancel_ev = threading.Event()
                if cancel_before:
                    cancel_ev.set()
                return list(
                    runner.stream_session_turn(
                        caller_tenant_id='t-sm',
                        caller_principal_id='p-sm',
                        session_id='s-sm',
                        work_order_id='wo-sm',
                        model='m-1',
                        user_message='hello world',
                        max_tokens=32,
                        cancel_event=cancel_ev,
                    )
                )
            finally:
                runner.close()

        with TemporaryDirectory() as tmp:
            base = Path(tmp)

            # 1. Direct streaming provider -> turn_end & agent_end report 'incremental'
            evs_inc = _run_session_stream(DeterministicStubLlmAdapter(provider_id='stub-inc'), base / 'inc')
            turn_end_inc = [e for e in evs_inc if e.event_type == 'turn_end']
            agent_end_inc = [e for e in evs_inc if e.event_type == 'agent_end']
            self.assertEqual(len(turn_end_inc), 1)
            self.assertEqual(turn_end_inc[0].payload['stream_mode'], 'incremental')
            self.assertEqual(agent_end_inc[0].payload['stream_mode'], 'incremental')

            # 2. Direct non-streaming fallback -> turn_start, turn_end & agent_end report 'buffered_fallback'
            evs_sync = _run_session_stream(_SyncOnlyProvider(), base / 'sync')
            turn_start_sync = [e for e in evs_sync if e.event_type == 'turn_start']
            turn_end_sync = [e for e in evs_sync if e.event_type == 'turn_end']
            agent_end_sync = [e for e in evs_sync if e.event_type == 'agent_end']
            self.assertEqual(turn_start_sync[0].payload['stream_mode'], 'buffered_fallback')
            self.assertEqual(turn_end_sync[0].payload['stream_mode'], 'buffered_fallback')
            self.assertEqual(agent_end_sync[0].payload['stream_mode'], 'buffered_fallback')

            # 3. Routed adapter internal sync fallback (_stream_single -> selected.complete) -> 'buffered_fallback'
            routed_sync = RoutingLlmProviderAdapter(
                tenant_id='t-sm',
                resolve_provider_fn=lambda _t, _m: None,
                fallback_provider=_SyncOnlyProvider(),
            )
            evs_routed = _run_session_stream(routed_sync, base / 'routed_sync')
            turn_end_routed = [e for e in evs_routed if e.event_type == 'turn_end']
            agent_end_routed = [e for e in evs_routed if e.event_type == 'agent_end']
            self.assertEqual(turn_end_routed[0].payload['stream_mode'], 'buffered_fallback')
            self.assertEqual(agent_end_routed[0].payload['stream_mode'], 'buffered_fallback')

            # 4. Opaque custom streaming adapter with many deltas -> stays 'unknown' (never guessed from delta count)
            evs_unk = _run_session_stream(_UnspecifiedModeStreamingProvider(), base / 'unk')
            turn_end_unk = [e for e in evs_unk if e.event_type == 'turn_end']
            agent_end_unk = [e for e in evs_unk if e.event_type == 'agent_end']
            self.assertEqual(turn_end_unk[0].payload['stream_mode'], 'unknown')
            self.assertEqual(agent_end_unk[0].payload['stream_mode'], 'unknown')

            # 5. Cancelled and error paths must NEVER emit turn_end or fabricate 'incremental'
            evs_cancel = _run_session_stream(DeterministicStubLlmAdapter(provider_id='stub-c'), base / 'cancel', cancel_before=True)
            self.assertFalse(any(e.event_type == 'turn_end' for e in evs_cancel))
            self.assertTrue(any(e.event_type == 'cancelled' for e in evs_cancel))
            for ev in evs_cancel:
                self.assertNotEqual((ev.payload or {}).get('stream_mode'), 'incremental')

            evs_err = _run_session_stream(_FailingStreamProvider(), base / 'err')
            self.assertFalse(any(e.event_type == 'turn_end' for e in evs_err))
            self.assertTrue(any(e.event_type == 'error' for e in evs_err))
            for ev in evs_err:
                self.assertNotEqual((ev.payload or {}).get('stream_mode'), 'incremental')

            # 6. Mid-stream cancel after first text_delta must NOT emit turn_end or fabricate incremental agent_end
            class _MidCancelStreamingProvider:
                def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                    raise AssertionError('should stream')

                def stream(self, request: LlmCompletionRequest, *, cancel_event=None, compat=None):
                    yield LlmStreamEvent(
                        event_type='text_delta',
                        text_delta='partial ',
                        model=request.model,
                        provider_id='mid-cancel-provider',
                        stream_mode='incremental',
                    )
                    if cancel_event is not None:
                        cancel_event.set()
                    yield LlmStreamEvent(
                        event_type='text_delta',
                        text_delta='tail',
                        model=request.model,
                        provider_id='mid-cancel-provider',
                        stream_mode='incremental',
                    )

            evs_mid_cancel = _run_session_stream(_MidCancelStreamingProvider(), base / 'mid_cancel')
            self.assertFalse(any(e.event_type == 'turn_end' for e in evs_mid_cancel))
            self.assertFalse(any(e.event_type == 'agent_end' for e in evs_mid_cancel))
            self.assertTrue(any(e.event_type == 'cancelled' for e in evs_mid_cancel))
            for ev in evs_mid_cancel:
                self.assertNotEqual((ev.payload or {}).get('stream_mode'), 'incremental')
