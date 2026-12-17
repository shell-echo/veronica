"""Integration tests for CT720 OpenAI-compatible governed gateway endpoints."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from urllib import error as urlerror, request as urlrequest

from veronica.adapters.http_boundary import MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmToolCall,
    LlmUsageRecord,
)
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.governed_agent_runner import verify_agent_audit_snapshot
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime, _make_multitenant_handler


async def _asgi_json(
    app: MultiTenantAsgiAdapter,
    method: str,
    path: str,
    *,
    headers: dict | list | None = None,
    body_bytes: bytes = b'',
) -> tuple:
    status_holder = {'status': 0}
    chunks = []
    sent = False

    async def receive() -> dict:
        nonlocal sent
        if sent:
            return {'type': 'http.request', 'body': b'', 'more_body': False}
        sent = True
        return {'type': 'http.request', 'body': body_bytes, 'more_body': False}

    async def send(msg: dict) -> None:
        if msg['type'] == 'http.response.start':
            status_holder['status'] = int(msg['status'])
        elif msg['type'] == 'http.response.body':
            chunks.append(msg.get('body', b''))

    pairs = headers.items() if isinstance(headers, dict) else (headers or ())
    raw_headers = [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in pairs]
    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'method': method,
        'path': path,
        'query_string': b'',
        'headers': raw_headers,
    }
    await app(scope, receive, send)
    raw = b''.join(chunks)
    return status_holder['status'], json.loads(raw.decode('utf-8'))


def _http_json(method: str, url: str, *, headers: dict | None = None, body_bytes: bytes | None = None) -> tuple:
    req = urlrequest.Request(url, data=body_bytes, headers=headers or {}, method=method)
    try:
        with urlrequest.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as exc:
        body = json.loads(exc.read().decode('utf-8'))
        exc.close()
        return exc.code, body


class _ToolPassThroughProvider:
    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        if request.tools and not any(m.role == 'tool' for m in request.messages):
            return LlmCompletionResponse(
                provider_id='stub-openai-gw',
                model=request.model,
                content='',
                finish_reason='tool_calls',
                usage=LlmUsageRecord(
                    provider_id='stub-openai-gw',
                    model=request.model,
                    prompt_tokens=10,
                    completion_tokens=10,
                    total_tokens=20,
                ),
                response_digest='sha256:' + 'c' * 64,
                tool_calls=(
                    LlmToolCall(call_id='call_gw_1', name='get_weather', arguments_json='{"city":"Tokyo"}'),
                ),
            )
        return LlmCompletionResponse(
            provider_id='stub-openai-gw',
            model=request.model,
            content=f'GW_REPLY:{request.messages[-1].content}',
            finish_reason='stop',
            usage=LlmUsageRecord(
                provider_id='stub-openai-gw',
                model=request.model,
                prompt_tokens=15,
                completion_tokens=15,
                total_tokens=30,
            ),
            response_digest='sha256:' + 'd' * 64,
        )


class TestOpenAiGovernedGateway(unittest.TestCase):
    def test_openai_gateway_http_asgi_hmac_rbac_budget_revocation_tools_and_audit(self) -> None:
        secret = 'ct720-openai-gateway-hmac-secret-0123456789abcdef'
        rbac = StaticTenantRbacPolicy({
            'tenant-gw': {
                'admin-1': ('tenant_admin',),
                'agent-1': ('agent_operator',),
                'auditor-1': ('auditor',),
            }
        })

        def _sign(method: str, path: str, body_b: bytes, principal: str, extra_unverified: dict | None = None) -> dict:
            hdrs = sign_interservice_headers(
                secret,
                method,
                path,
                body_b,
                extra_headers={'X-Veronica-Tenant-Id': 'tenant-gw', 'X-Veronica-Principal-Id': principal},
            )
            if body_b:
                hdrs['Content-Type'] = 'application/json'
            if extra_unverified:
                hdrs.update(extra_unverified)
            return hdrs

        with TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(
                Path(tmp) / 'rt',
                llm_provider=_ToolPassThroughProvider(),
                rbac_policy=rbac,
            )
            hmac_v = InterserviceAuthVerifier(secret)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=hmac_v),
            )
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            asgi = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(hmac_v))
            try:
                base = f'http://127.0.0.1:{port}'
                # 1. tenant_admin issues delegated grant for agent-1 (budget 70 tokens, max_tokens_per_call 40)
                rt.issue_agent_grant(
                    'tenant-gw', 'admin-1', 'tenant-gw',
                    {
                        'grant_id': 'grant-gw-1',
                        'principal_id': 'agent-1',
                        'allowed_models': ['gpt-4o-mini', 'deepseek-chat'],
                        'budget_token_limit': 90,
                        'max_tokens_per_call': 40,
                    },
                )

                # 2. GET /openai/v1/models over stdlib HTTP & ASGI — strictly principal-scoped
                models_path = '/v1/tenants/tenant-gw/openai/v1/models'
                st_m1, m1 = _http_json('GET', base + models_path, headers=_sign('GET', models_path, b'', 'agent-1'))
                self.assertEqual(st_m1, 200)
                self.assertEqual(m1['object'], 'list')
                self.assertEqual([x['id'] for x in m1['data']], ['deepseek-chat', 'gpt-4o-mini'])
                self.assertFalse(m1['x_veronica']['maturity']['formal_contract_gate_passed'])

                # auditor-1 owns no grants -> sees zero models (zero cross-principal leakage)
                st_ma, ma = asyncio.run(_asgi_json(asgi, 'GET', models_path, headers=_sign('GET', models_path, b'', 'auditor-1')))
                self.assertEqual(st_ma, 200)
                self.assertEqual(ma['data'], [])

                # 3. POST /openai/v1/chat/completions via Authorization: Bearer <grant_id> (HTTP)
                chat_path = '/v1/tenants/tenant-gw/openai/v1/chat/completions'
                # Unauthenticated request fails closed 401 even with Authorization: Bearer <grant_id>
                st_unauth, _ = _http_json(
                    'POST', base + chat_path,
                    headers={'Authorization': 'Bearer grant-gw-1', 'Content-Type': 'application/json'},
                    body_bytes=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}]}',
                )
                self.assertEqual(st_unauth, 401)

                # auditor-1 blocked 403 by RBAC
                aud_body = json.dumps({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}]}).encode('utf-8')
                st_aud, _ = _http_json(
                    'POST', base + chat_path,
                    headers=_sign('POST', chat_path, aud_body, 'auditor-1', {'Authorization': 'Bearer grant-gw-1'}),
                    body_bytes=aud_body,
                )
                self.assertEqual(st_aud, 403)

                # Valid OpenAI tool-calling turn #1 (20 tokens used, 50 remaining) via Bearer header
                req1_body = json.dumps({
                    'model': 'gpt-4o-mini',
                    'messages': [{'role': 'user', 'content': 'Weather in Tokyo?'}],
                    'max_completion_tokens': 32,
                    'tools': [
                        {
                            'type': 'function',
                            'function': {
                                'name': 'get_weather',
                                'description': '',
                                'parameters': None,
                            },
                        }
                    ],
                }).encode('utf-8')
                st_c1, c1 = _http_json(
                    'POST', base + chat_path,
                    headers=_sign('POST', chat_path, req1_body, 'agent-1', {'Authorization': 'Bearer grant-gw-1'}),
                    body_bytes=req1_body,
                )
                self.assertEqual(st_c1, 200)
                self.assertEqual(c1['object'], 'chat.completion')
                self.assertTrue(c1['id'].startswith('chatcmpl-'))
                self.assertEqual(c1['choices'][0]['finish_reason'], 'tool_calls')
                self.assertIsNone(c1['choices'][0]['message']['content'])
                self.assertEqual(c1['choices'][0]['message']['tool_calls'][0]['function']['name'], 'get_weather')
                self.assertEqual(c1['usage']['total_tokens'], 20)
                self.assertEqual(c1['x_veronica']['remaining_budget_tokens'], 70)
                self.assertFalse(c1['x_veronica']['maturity']['formal_contract_gate_passed'])

                # Follow-up turn #2 with role="tool" over ASGI via X-Veronica-Grant-Id (30 tokens used, 20 remaining)
                req2_body = json.dumps({
                    'model': 'deepseek-chat',
                    'messages': [
                        {'role': 'user', 'content': 'Weather in Tokyo?'},
                        {
                            'role': 'assistant',
                            'content': None,
                            'tool_calls': [
                                {
                                    'id': 'call_gw_1',
                                    'type': 'function',
                                    'function': {'name': 'get_weather', 'arguments': '{"city":"Tokyo"}'},
                                }
                            ],
                        },
                        {'role': 'tool', 'tool_call_id': 'call_gw_1', 'content': '{"temp_c":22}'},
                    ],
                    'max_tokens': 32,
                    'user': 'wo-openai-user-1',
                }).encode('utf-8')
                st_c2, c2 = asyncio.run(
                    _asgi_json(
                        asgi, 'POST', chat_path,
                        headers=_sign('POST', chat_path, req2_body, 'agent-1', {'X-Veronica-Grant-Id': 'grant-gw-1'}),
                        body_bytes=req2_body,
                    )
                )
                self.assertEqual(st_c2, 200)
                self.assertEqual(c2['choices'][0]['finish_reason'], 'stop')
                self.assertIn('22', c2['choices'][0]['message']['content'])
                self.assertEqual(c2['x_veronica']['work_order_id'], 'wo-openai-user-1')
                self.assertEqual(c2['x_veronica']['remaining_budget_tokens'], 40)

                # 4. Budget exhaustion fail-closed 403 (50 used + est prompt + 40 requested > 90 limit)
                req3_body = json.dumps({
                    'model': 'gpt-4o-mini',
                    'messages': [{'role': 'user', 'content': 'Too expensive'}],
                    'max_tokens': 40,
                    'grant_id': 'grant-gw-1',
                }).encode('utf-8')
                st_c3, c3 = asyncio.run(
                    _asgi_json(asgi, 'POST', chat_path, headers=_sign('POST', chat_path, req3_body, 'agent-1'), body_bytes=req3_body)
                )
                self.assertEqual(st_c3, 403)
                self.assertIn('agent-budget-exceeded', c3['error'])

                # 5. Disallowed model fails closed 403
                req_bad_m = json.dumps({
                    'model': 'gpt-4-unauthorized',
                    'messages': [{'role': 'user', 'content': 'Hi'}],
                    'max_tokens': 10,
                    'grant_id': 'grant-gw-1',
                }).encode('utf-8')
                st_bm, bm = asyncio.run(
                    _asgi_json(asgi, 'POST', chat_path, headers=_sign('POST', chat_path, req_bad_m, 'agent-1'), body_bytes=req_bad_m)
                )
                self.assertEqual(st_bm, 403)
                self.assertIn('agent-model-not-allowed', bm['error'])

                # 6. Negative protocol validations fail closed 400 (while stream=True now serves Chat Completions SSE!)
                bad_cases = [
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'stream': 'invalid', 'grant_id': 'grant-gw-1'}, None, 'openai-gateway-invalid-stream'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'n': 2, 'grant_id': 'grant-gw-1'}, None, 'openai-gateway-invalid-n'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'max_tokens': 10, 'max_completion_tokens': 20, 'grant_id': 'grant-gw-1'}, None, 'openai-gateway-conflicting-max-tokens'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}]}, None, 'openai-gateway-grant-id-required'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'grant_id': 'grant-gw-1'}, {'Authorization': 'Bearer other-grant'}, 'openai-gateway-conflicting-grant-id'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}]}, {'Authorization': 'Basic dXNlcjpwYXNz'}, 'openai-gateway-invalid-authorization-header'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'work_order_id': 'wo-a', 'grant_id': 'grant-gw-1'}, {'X-Veronica-Work-Order-Id': 'wo-b'}, 'openai-gateway-conflicting-work-order-id'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'work_order_id': 'wo..1', 'grant_id': 'grant-gw-1'}, None, 'openai-gateway-work-order-id-invalid'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}], 'temperature': 10**400, 'grant_id': 'grant-gw-1'}, None, 'agent-turn-temperature-invalid'),
                    ({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': 'hi'}]}], 'grant_id': 'grant-gw-1'}, None, 'openai-gateway-content-must-be-string'),
                ]
                for body_obj, extra_hdr, expected_err in bad_cases:
                    b = json.dumps(body_obj).encode('utf-8')
                    st_b, err_b = asyncio.run(
                        _asgi_json(asgi, 'POST', chat_path, headers=_sign('POST', chat_path, b, 'agent-1', extra_hdr), body_bytes=b)
                    )
                    self.assertEqual(st_b, 400, msg=f'expected 400 for {expected_err}, got {st_b} {err_b}')
                    self.assertIn(expected_err, err_b['error'])

                # Duplicate/conflicting headers via raw ASGI pairs must fail closed 400 (never silently collapse)
                dup_body = json.dumps({'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'hi'}]}).encode('utf-8')
                dup_auth_hdrs = list(_sign('POST', chat_path, dup_body, 'agent-1').items()) + [
                    ('Authorization', 'Bearer grant-gw-1'),
                    ('Authorization', 'Bearer other-grant'),
                ]
                st_da, err_da = asyncio.run(_asgi_json(asgi, 'POST', chat_path, headers=dup_auth_hdrs, body_bytes=dup_body))
                self.assertEqual(st_da, 400)
                self.assertIn('openai-gateway-conflicting-authorization-header', err_da['error'])

                dup_gid_hdrs = list(_sign('POST', chat_path, dup_body, 'agent-1').items()) + [
                    ('X-Veronica-Grant-Id', 'grant-gw-1'),
                    ('X-Veronica-Grant-Id', 'grant-other'),
                ]
                st_dg, err_dg = asyncio.run(_asgi_json(asgi, 'POST', chat_path, headers=dup_gid_hdrs, body_bytes=dup_body))
                self.assertEqual(st_dg, 400)
                self.assertIn('openai-gateway-conflicting-grant-id', err_dg['error'])

                # 7. Emergency revoke immediately hides models and blocks completions with 403
                rt.revoke_agent_grant('tenant-gw', 'admin-1', 'tenant-gw', 'grant-gw-1')
                st_m2, m2 = asyncio.run(_asgi_json(asgi, 'GET', models_path, headers=_sign('GET', models_path, b'', 'agent-1')))
                self.assertEqual(st_m2, 200)
                self.assertEqual(m2['data'], [])

                req_after_rev = json.dumps({
                    'model': 'gpt-4o-mini',
                    'messages': [{'role': 'user', 'content': 'hi'}],
                    'max_tokens': 10,
                    'grant_id': 'grant-gw-1',
                }).encode('utf-8')
                st_rev, rev_b = asyncio.run(
                    _asgi_json(asgi, 'POST', chat_path, headers=_sign('POST', chat_path, req_after_rev, 'agent-1'), body_bytes=req_after_rev)
                )
                self.assertEqual(st_rev, 403)
                self.assertIn('agent-grant-revoked', rev_b['error'])

                # 8. 3-store tamper-evident audit snapshot remains 100% verifiable
                snap = rt.get_agent_audit_snapshot('tenant-gw', 'auditor-1', 'tenant-gw')
                self.assertEqual(snap['completed_turn_count'], 2)
                self.assertEqual(snap['total_tokens_used'], 50)
                self.assertTrue(verify_agent_audit_snapshot(snap)['verified'])
            finally:
                server.shutdown()
                server.server_close()
                t.join(timeout=5)
                rt.close()


if __name__ == '__main__':
    unittest.main()
