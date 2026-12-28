"""Integration tests for CT677 GovernedAgentLlmRunner over 3 independent SQLite stores."""

from __future__ import annotations

import copy
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from veronica.adapters import (
    AgentStorePort,
    DeterministicStubLlmAdapter,
    Ed25519SignatureAdapter,
    HmacSignatureAdapter,
    HttpAdapterRequest,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderError,
    LlmToolCall,
    LlmToolDefinition,
    LlmUsageRecord,
    MultiTenantAsgiAdapter,
    OpenAICompatibleHttpAdapter,
    SqliteAgentStoreBundle,
    sign_ed25519_request,
)
from veronica.governed_agent_runner import (
    GovernedAgentLlmRunner,
    verify_agent_audit_snapshot,
)
from veronica.module_host import GovernedModuleHost
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime


HAS_A2_STACK = all(
    importlib.util.find_spec(mod) is not None
    for mod in ('uvicorn', 'httpx', 'cryptography')
)


class _CountingLlmProvider:
    def __init__(self, inner) -> None:
        self._inner = inner
        self.call_count = 0

    def complete(self, request: LlmCompletionRequest):
        self.call_count += 1
        return self._inner.complete(request)


class TestGovernedAgentLlmRunner(unittest.TestCase):
    def test_governed_turn_budget_revocation_cold_restart_and_audit_tamper_resistance(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            provider = _CountingLlmProvider(DeterministicStubLlmAdapter(provider_id='stub-gov'))
            runner = GovernedAgentLlmRunner(data_dir, 'tenant-alpha', provider)
            try:
                runner.issue_grant(
                    grant_id='grant-1',
                    principal_id='principal-a',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=32,
                    max_tokens_per_call=30,
                )

                # 1. Cross-tenant, cross-principal, disallowed model, max_tokens_per_call all fail BEFORE calling provider!
                req_ok = LlmCompletionRequest(
                    model='gpt-4o-mini',
                    messages=(LlmMessage(role='user', content='summarize status'),),
                    max_tokens=25,
                )
                with self.assertRaisesRegex(PermissionError, 'agent-grant-tenant-mismatch'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-beta',
                        caller_principal_id='principal-a',
                        grant_id='grant-1',
                        work_order_id='wo-1',
                        request=req_ok,
                    )
                with self.assertRaisesRegex(PermissionError, 'agent-grant-principal-mismatch'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-evil',
                        grant_id='grant-1',
                        work_order_id='wo-1',
                        request=req_ok,
                    )
                with self.assertRaisesRegex(PermissionError, 'agent-model-not-allowed'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='grant-1',
                        work_order_id='wo-1',
                        request=LlmCompletionRequest(
                            model='forbidden-model',
                            messages=(LlmMessage(role='user', content='hi'),),
                            max_tokens=10,
                        ),
                    )
                with self.assertRaisesRegex(PermissionError, 'agent-max-tokens-exceeded'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='grant-1',
                        work_order_id='wo-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hi'),),
                            max_tokens=40,
                        ),
                    )
                self.assertEqual(provider.call_count, 0)

                # 2. Authorized turn executes and commits across 3 independent SQLite stores.
                t1 = runner.execute_turn(
                    caller_tenant_id='tenant-alpha',
                    caller_principal_id='principal-a',
                    grant_id='grant-1',
                    work_order_id='wo-1',
                    request=req_ok,
                )
                self.assertEqual(provider.call_count, 1)
                self.assertEqual(t1['status'], 'completed')
                used_t1 = t1['response']['usage']['total_tokens']
                self.assertGreater(used_t1, 0)
                self.assertEqual(t1['remaining_budget_tokens'], 32 - used_t1)

                # 3. Over-budget turn fails closed BEFORE calling provider.
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='grant-1',
                        work_order_id='wo-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='too big'),),
                            max_tokens=30,
                        ),
                    )
                self.assertEqual(provider.call_count, 1)

                snap_before = runner.export_audit_snapshot(caller_tenant_id='tenant-alpha')
                ver_before = verify_agent_audit_snapshot(snap_before)
                self.assertTrue(ver_before['verified'])
                self.assertEqual(ver_before['completed_turn_count'], 1)
                self.assertEqual(ver_before['total_tokens_used'], used_t1)
            finally:
                runner.close()

            # 4. Cold restart preserves grant, usage ledger, audit digest, and enforces revocation.
            runner2 = GovernedAgentLlmRunner(data_dir, 'tenant-alpha', provider)
            try:
                snap_after = runner2.export_audit_snapshot(caller_tenant_id='tenant-alpha')
                self.assertEqual(snap_after['agent_audit_snapshot_digest'], snap_before['agent_audit_snapshot_digest'])

                runner2.revoke_grant(grant_id='grant-1', caller_tenant_id='tenant-alpha', caller_principal_id='principal-a')
                with self.assertRaisesRegex(PermissionError, 'agent-grant-revoked'):
                    runner2.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='grant-1',
                        work_order_id='wo-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='after revoke'),),
                            max_tokens=5,
                        ),
                    )
                self.assertEqual(provider.call_count, 1)

                # Tampered snapshot rejected offline.
                tampered = copy.deepcopy(snap_after)
                tampered['total_tokens_used'] = 0
                with self.assertRaisesRegex(ValueError, 'agent-audit-digest-tampered'):
                    verify_agent_audit_snapshot(tampered)
            finally:
                runner2.close()

    def test_openai_compatible_http_adapter_through_governed_runner_and_failure_provenance(self) -> None:
        state = {'fail_next': False}

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                if length > 0:
                    self.rfile.read(length)
                if state['fail_next']:
                    body = b'{"error":"upstream_down"}'
                    self.send_response(503)
                else:
                    body = json.dumps({
                        'model': 'gpt-4o-mini',
                        'choices': [{'message': {'role': 'assistant', 'content': 'Governed reply.'}, 'finish_reason': 'stop'}],
                        'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15},
                    }).encode('utf-8')
                    self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        srv = HTTPServer(('127.0.0.1', 0), _Handler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                adapter = OpenAICompatibleHttpAdapter(
                    base_url=f'http://127.0.0.1:{port}/v1',
                    api_key='sk-loopback-test-key',
                    provider_id='openai-compat-live',
                )
                runner = GovernedAgentLlmRunner(Path(td), 'tenant-alpha', adapter)
                try:
                    runner.issue_grant(
                        grant_id='g-http',
                        principal_id='principal-a',
                        allowed_models=['gpt-4o-mini'],
                        budget_token_limit=100,
                        max_tokens_per_call=50,
                    )
                    res = runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='g-http',
                        work_order_id='wo-http-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hello'),),
                            max_tokens=30,
                        ),
                    )
                    self.assertEqual(res['response']['content'], 'Governed reply.')
                    self.assertEqual(res['remaining_budget_tokens'], 85)

                    # Upstream 503 failure must record a failed turn receipt without losing provenance.
                    state['fail_next'] = True
                    with self.assertRaisesRegex(LlmProviderError, 'llm-provider-http-error:503'):
                        runner.execute_turn(
                            caller_tenant_id='tenant-alpha',
                            caller_principal_id='principal-a',
                            grant_id='g-http',
                            work_order_id='wo-http-1',
                            request=LlmCompletionRequest(
                                model='gpt-4o-mini',
                                messages=(LlmMessage(role='user', content='fail'),),
                                max_tokens=30,
                            ),
                        )

                    snap = runner.export_audit_snapshot(caller_tenant_id='tenant-alpha')
                    ver = verify_agent_audit_snapshot(snap)
                    self.assertEqual(ver['completed_turn_count'], 1)
                    self.assertEqual(ver['failed_turn_count'], 1)
                    self.assertEqual(ver['total_tokens_used'], 15)
                finally:
                    runner.close()
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=5.0)

    def test_ct677_p3_hardening_bare_string_models_and_invalid_provider_response(self) -> None:
        class _BadProvider:
            def complete(self, request):
                return {'not': 'a-valid-response'}

        with tempfile.TemporaryDirectory() as td:
            runner = GovernedAgentLlmRunner(Path(td), 'tenant-alpha', _BadProvider())
            try:
                with self.assertRaisesRegex(ValueError, 'agent-grant-invalid-models'):
                    runner.issue_grant(
                        grant_id='g-bad',
                        principal_id='principal-a',
                        allowed_models='gpt-4o-mini',  # bare str must be rejected
                        budget_token_limit=50,
                        max_tokens_per_call=20,
                    )
                with self.assertRaisesRegex(ValueError, 'agent-grant-invalid-models'):
                    runner.issue_grant(
                        grant_id='g-bad-bytes',
                        principal_id='principal-a',
                        allowed_models=b'gpt-4o-mini',  # bare bytes must be rejected
                        budget_token_limit=50,
                        max_tokens_per_call=20,
                    )
                runner.issue_grant(
                    grant_id='g-ok',
                    principal_id='principal-a',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=50,
                    max_tokens_per_call=20,
                )
                with self.assertRaisesRegex(LlmProviderError, 'agent-invalid-provider-response'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='g-ok',
                        work_order_id='wo-bad-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hi'),),
                            max_tokens=10,
                        ),
                    )
                snap = runner.export_audit_snapshot(caller_tenant_id='tenant-alpha')
                ver = verify_agent_audit_snapshot(snap)
                self.assertEqual(ver['completed_turn_count'], 0)
                self.assertEqual(ver['failed_turn_count'], 1)
            finally:
                runner.close()

    def test_multitenant_asgi_governed_agent_endpoints_isolation_and_cold_restart(self) -> None:
        secret = 'ct678-test-hmac-secret-32bytes-ok'

        class _FlakyProvider:
            def __init__(self) -> None:
                self._stub = DeterministicStubLlmAdapter(provider_id='stub-mt')
                self.fail_next = False

            def complete(self, request):
                if self.fail_next:
                    self.fail_next = False
                    raise LlmProviderError('llm-provider-http-error:503')
                return self._stub.complete(request)

        def _signed_req(method: str, path: str, tenant: str, principal: str, body_obj=None) -> HttpAdapterRequest:
            raw = b'' if body_obj is None else json.dumps(body_obj, sort_keys=True).encode('utf-8')
            base_headers = {
                'X-Veronica-Tenant-Id': tenant,
                'X-Veronica-Principal-Id': principal,
            }
            signed = sign_interservice_headers(
                secret,
                method,
                path,
                raw,
                extra_headers=base_headers,
            )
            all_headers = {**base_headers, **signed}
            return HttpAdapterRequest(
                method=method,
                path=path,
                headers=tuple((k.lower(), v) for k, v in all_headers.items()),
                body=raw,
            )

        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            provider = _FlakyProvider()
            rt = MultiTenantPlatformRuntime(data_dir, llm_provider=provider)
            adapter = MultiTenantAsgiAdapter(
                rt,
                signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)),
            )
            try:
                # 1. Unsigned request -> 401
                r_unauth = adapter.handle_request(
                    HttpAdapterRequest(
                        method='GET',
                        path='/v1/tenants/tenant-alpha/agent/audit',
                        headers=(('x-veronica-tenant-id', 'tenant-alpha'), ('x-veronica-principal-id', 'principal-a')),
                        body=b'',
                    )
                )
                self.assertEqual(r_unauth.status_code, 401)

                # 2. Issue grant -> 200
                r_grant = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/grants',
                        'tenant-alpha',
                        'principal-a',
                        {
                            'grant_id': 'g-mt-1',
                            'allowed_models': ['gpt-4o-mini'],
                            'budget_token_limit': 32,
                            'max_tokens_per_call': 30,
                        },
                    )
                )
                self.assertEqual(r_grant.status_code, 200)
                self.assertEqual(json.loads(r_grant.body)['state'], 'active')

                # 3. Cross-tenant turn attempt -> 403
                r_xtenant = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/turns',
                        'tenant-beta',
                        'principal-a',
                        {
                            'grant_id': 'g-mt-1',
                            'work_order_id': 'wo-mt-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'steal'}],
                            'max_tokens': 10,
                        },
                    )
                )
                self.assertEqual(r_xtenant.status_code, 403)

                # 4. Authorized turn -> 200
                r_turn = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/turns',
                        'tenant-alpha',
                        'principal-a',
                        {
                            'grant_id': 'g-mt-1',
                            'work_order_id': 'wo-mt-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'summarize status'}],
                            'max_tokens': 20,
                        },
                    )
                )
                self.assertEqual(r_turn.status_code, 200)
                turn_body = json.loads(r_turn.body)
                self.assertEqual(turn_body['status'], 'completed')
                self.assertEqual(turn_body['maturity']['formal_contract_gate_passed'], False)

                # 5. Over-budget turn -> 403
                r_over = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/turns',
                        'tenant-alpha',
                        'principal-a',
                        {
                            'grant_id': 'g-mt-1',
                            'work_order_id': 'wo-mt-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'too big'}],
                            'max_tokens': 30,
                        },
                    )
                )
                self.assertEqual(r_over.status_code, 403)

                # 6. Upstream provider failure -> 502 + failure provenance recorded
                provider.fail_next = True
                r_502 = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/turns',
                        'tenant-alpha',
                        'principal-a',
                        {
                            'grant_id': 'g-mt-1',
                            'work_order_id': 'wo-mt-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'outage'}],
                            'max_tokens': 10,
                        },
                    )
                )
                self.assertEqual(r_502.status_code, 502)

                # 7. Audit snapshot -> 200 & offline verified
                r_audit = adapter.handle_request(
                    _signed_req('GET', '/v1/tenants/tenant-alpha/agent/audit', 'tenant-alpha', 'principal-a')
                )
                self.assertEqual(r_audit.status_code, 200)
                snap_before = json.loads(r_audit.body)
                ver_before = verify_agent_audit_snapshot(snap_before)
                self.assertEqual(ver_before['completed_turn_count'], 1)
                self.assertEqual(ver_before['failed_turn_count'], 1)

                # 8. Metrics includes agent_turns_total == 1 and zero tenant PII
                m_signed = sign_interservice_headers(secret, 'GET', '/metrics', b'')
                r_metrics = adapter.handle_request(
                    HttpAdapterRequest(
                        method='GET',
                        path='/metrics',
                        headers=tuple((k.lower(), v) for k, v in m_signed.items()),
                        body=b'',
                    )
                )
                self.assertEqual(r_metrics.status_code, 200)
                m_body = json.loads(r_metrics.body)
                self.assertEqual(m_body['agent_turns_total'], 1)
                self.assertNotIn('tenant-alpha', r_metrics.body.decode('utf-8'))

                # 9. Revoke grant -> subsequent turn 403
                r_rev = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/grants/g-mt-1/revoke',
                        'tenant-alpha',
                        'principal-a',
                        {},
                    )
                )
                self.assertEqual(r_rev.status_code, 200)
                self.assertEqual(json.loads(r_rev.body)['state'], 'revoked')
                r_list = adapter.handle_request(
                    _signed_req(
                        'GET',
                        '/v1/tenants/tenant-alpha/agent/grants',
                        'tenant-alpha',
                        'principal-a',
                    )
                )
                self.assertEqual(r_list.status_code, 200)
                list_body = json.loads(r_list.body)
                self.assertEqual(list_body['grant_count'], 1)
                self.assertEqual(list_body['grants'][0]['grant_id'], 'g-mt-1')
                self.assertEqual(list_body['grants'][0]['state'], 'revoked')
                self.assertGreater(list_body['grants'][0]['used_tokens'], 0)
                r_after_rev = adapter.handle_request(
                    _signed_req(
                        'POST',
                        '/v1/tenants/tenant-alpha/agent/turns',
                        'tenant-alpha',
                        'principal-a',
                        {
                            'grant_id': 'g-mt-1',
                            'work_order_id': 'wo-mt-1',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'blocked'}],
                            'max_tokens': 5,
                        },
                    )
                )
                self.assertEqual(r_after_rev.status_code, 403)
            finally:
                rt.close()

            # 10. Cold restart preserves exact audit snapshot digest & revoked grant state.
            rt2 = MultiTenantPlatformRuntime(data_dir, llm_provider=DeterministicStubLlmAdapter())
            adapter2 = MultiTenantAsgiAdapter(
                rt2,
                signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)),
            )
            try:
                r_audit2 = adapter2.handle_request(
                    _signed_req('GET', '/v1/tenants/tenant-alpha/agent/audit', 'tenant-alpha', 'principal-a')
                )
                self.assertEqual(r_audit2.status_code, 200)
                snap_after = json.loads(r_audit2.body)
                self.assertEqual(snap_after['active_grant_count'], 0)
                self.assertEqual(snap_after['completed_turn_count'], 1)
                self.assertEqual(snap_after['failed_turn_count'], 1)
                self.assertTrue(verify_agent_audit_snapshot(snap_after)['verified'])
            finally:
                rt2.close()

    def test_ct678_p3_malformed_digest_usage_seq_recovery_and_symlink_init_cleanup(self) -> None:
        class _BadDigestProvider:
            def complete(self, request):
                return LlmCompletionResponse(
                    provider_id='bad',
                    model=request.model,
                    content='hi',
                    finish_reason='stop',
                    usage=LlmUsageRecord(
                        provider_id='bad',
                        model=request.model,
                        prompt_tokens=1,
                        completion_tokens=1,
                        total_tokens=2,
                    ),
                    response_digest='not-a-sha256',
                )

        # 1. Malformed response_digest rejected and recorded as failed turn.
        with tempfile.TemporaryDirectory() as td:
            runner = GovernedAgentLlmRunner(Path(td), 'tenant-alpha', _BadDigestProvider())
            try:
                runner.issue_grant(
                    grant_id='g-dig',
                    principal_id='principal-a',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=50,
                    max_tokens_per_call=20,
                )
                with self.assertRaisesRegex(LlmProviderError, 'agent-invalid-provider-response'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-alpha',
                        caller_principal_id='principal-a',
                        grant_id='g-dig',
                        work_order_id='wo-dig-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hi'),),
                            max_tokens=10,
                        ),
                    )
            finally:
                runner.close()

        # 2. usage_max_seq > turn_max_seq avoids turn_id collision after partial crash.
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            runner = GovernedAgentLlmRunner(data_dir, 'tenant-alpha', DeterministicStubLlmAdapter())
            try:
                runner.issue_grant(
                    grant_id='g-seq',
                    principal_id='principal-a',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=100,
                    max_tokens_per_call=20,
                )
                # Simulate orphaned usage row at seq=1 with no corresponding turn row.
                conn = sqlite3.connect(str(data_dir / 'bp03r1_llm_usage_ledger.sqlite'))
                try:
                    conn.execute(
                        """
                        INSERT INTO llm_usage_ledger (
                            turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                            prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                        ) VALUES ('wo-seq-1-turn-0001', 'g-seq', 'tenant-alpha', 'wo-seq-1',
                                  'stub', 'gpt-4o-mini', 1, 1, 2, ?, ?)
                        """,
                        ('sha256:' + 'a' * 64, 'sha256:' + 'b' * 64),
                    )
                    conn.commit()
                finally:
                    conn.close()
                res = runner.execute_turn(
                    caller_tenant_id='tenant-alpha',
                    caller_principal_id='principal-a',
                    grant_id='g-seq',
                    work_order_id='wo-seq-1',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='hello'),),
                        max_tokens=10,
                    ),
                )
                self.assertEqual(res['turn_id'], 'wo-seq-1-turn-0002')
            finally:
                runner.close()

        # 3. Symlink on 2nd store fails closed during __init__ without leaking open handles.
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            decoy = d / 'decoy.sqlite'
            decoy.write_bytes(b'')
            (d / 'bp03r1_llm_usage_ledger.sqlite').symlink_to(decoy)
            with self.assertRaisesRegex(ValueError, 'agent-store-symlink-rejected'):
                GovernedAgentLlmRunner(d, 'tenant-alpha', DeterministicStubLlmAdapter())

    @unittest.skipUnless(HAS_A2_STACK, 'Requires isolated Option A2 venv (tools/runtime/.venv)')
    def test_live_uvicorn_ed25519_governed_agent_endpoints(self) -> None:
        import httpx
        import uvicorn
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

        sk = Ed25519PrivateKey.generate()
        sk_raw = sk.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        pk_raw = sk.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            port = int(s.getsockname()[1])

        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), llm_provider=DeterministicStubLlmAdapter(provider_id='stub-a2'))
            app = MultiTenantAsgiAdapter(rt, signature_verifier=Ed25519SignatureAdapter({'k1': pk_raw}))
            server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=port, lifespan='on', log_level='error'))
            server.install_signal_handlers = lambda: None
            t = threading.Thread(target=server.run, daemon=True)
            t.start()
            base = f'http://127.0.0.1:{port}'
            try:
                for _ in range(50):
                    try:
                        if httpx.get(f'{base}/health', timeout=0.5).status_code == 200:
                            break
                    except Exception:
                        time.sleep(0.05)

                def _ed_post(path: str, tenant: str, principal: str, payload: dict):
                    raw = json.dumps(payload, sort_keys=True).encode('utf-8')
                    extra = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
                    hdrs = {**extra, **sign_ed25519_request('k1', sk_raw, 'POST', path, raw, extra_headers=extra)}
                    return httpx.post(f'{base}{path}', content=raw, headers=hdrs, timeout=5.0)

                def _ed_get(path: str, tenant: str, principal: str):
                    extra = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
                    hdrs = {**extra, **sign_ed25519_request('k1', sk_raw, 'GET', path, b'', extra_headers=extra)}
                    return httpx.get(f'{base}{path}', headers=hdrs, timeout=5.0)

                r1 = _ed_post(
                    '/v1/tenants/tenant-live/agent/grants',
                    'tenant-live',
                    'principal-live',
                    {'grant_id': 'g-live-1', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50, 'max_tokens_per_call': 25},
                )
                self.assertEqual(r1.status_code, 200)
                r2 = _ed_post(
                    '/v1/tenants/tenant-live/agent/turns',
                    'tenant-live',
                    'principal-live',
                    {
                        'grant_id': 'g-live-1',
                        'work_order_id': 'wo-live-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'ping over ed25519'}],
                        'max_tokens': 15,
                    },
                )
                self.assertEqual(r2.status_code, 200)
                self.assertEqual(r2.json()['status'], 'completed')
                self.assertEqual(r2.json()['maturity']['formal_contract_gate_passed'], False)

                r3 = _ed_get('/v1/tenants/tenant-live/agent/audit', 'tenant-live', 'principal-live')
                self.assertEqual(r3.status_code, 200)
                self.assertTrue(verify_agent_audit_snapshot(r3.json())['verified'])

                r4 = _ed_post('/v1/tenants/tenant-live/agent/grants/g-live-1/revoke', 'tenant-live', 'principal-live', {})
                self.assertEqual(r4.status_code, 200)
                r5 = _ed_post(
                    '/v1/tenants/tenant-live/agent/turns',
                    'tenant-live',
                    'principal-live',
                    {
                        'grant_id': 'g-live-1',
                        'work_order_id': 'wo-live-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'blocked'}],
                        'max_tokens': 10,
                    },
                )
                self.assertEqual(r5.status_code, 403)
            finally:
                server.should_exit = True
                t.join(timeout=5.0)
                rt.close()

    def test_ct680_import_order_isolation_and_agent_cli_commands(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        env = dict(os.environ)
        env['PYTHONPATH'] = str(repo_root / 'src')
        env.pop('VERONICA_LLM_BASE_URL', None)
        env.pop('VERONICA_LLM_API_KEY', None)

        # 1. Importing tenant_runtime BEFORE adapters must not trigger circular import.
        for stmt in (
            'import veronica.tenant_runtime, veronica.adapters; print("OK")',
            'import veronica.adapters, veronica.tenant_runtime; print("OK")',
        ):
            proc = subprocess.run(
                [sys.executable, '-B', '-c', stmt],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(proc.stdout.strip(), 'OK')

        # 2. run-agent-demo + verify-agent-audit-snapshot CLI end-to-end (offline stub).
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td) / 'data'
            audit_file = Path(td) / 'agent_audit.json'
            demo = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'run-agent-demo',
                    '--data-dir',
                    str(data_dir),
                    '--audit-output',
                    str(audit_file),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(demo.returncode, 0, msg=demo.stderr)
            demo_out = json.loads(demo.stdout)
            self.assertEqual(demo_out['turn']['status'], 'completed')
            self.assertTrue(demo_out['audit_verification']['verified'])
            self.assertTrue(audit_file.is_file())

            ver = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-agent-audit-snapshot',
                    '--file',
                    str(audit_file),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ver.returncode, 0, msg=ver.stderr)
            self.assertTrue(json.loads(ver.stdout)['verified'])

            # Symlink to snapshot file must fail closed.
            sym = Path(td) / 'sym_audit.json'
            sym.symlink_to(audit_file)
            ver_sym = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'verify-agent-audit-snapshot',
                    '--file',
                    str(sym),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(ver_sym.returncode, 0)
            self.assertIn('agent-audit-snapshot-file-symlink-rejected', ver_sym.stderr)

    def test_ct684_dual_gated_tool_calling_loop_with_real_b08_module_host_and_http_wire(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        modules_root = repo_root / 'modules'
        echo_tool = LlmToolDefinition(
            name='echo_governed_module',
            description='Echo a payload through the B08-admitted Veronica governed module.',
            parameters_json=json.dumps({
                'type': 'object',
                'properties': {'message': {'type': 'string'}},
                'required': ['message'],
            }),
        )

        # 1. Dual-gated BP03 Grant + B08 FormalAdmissionStore tool loop (stub LLM + real module host).
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            mod_host = GovernedModuleHost(tmp / 'mod_data', modules_root, tenant_identity='tenant-tool')
            runner = GovernedAgentLlmRunner(tmp / 'agent_data', 'tenant-tool', DeterministicStubLlmAdapter())
            try:
                mod_host.admit_and_activate('echo_governed_module', now=20)
                runner.issue_grant(
                    grant_id='g-tool-1',
                    principal_id='principal-t',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=400,
                    max_tokens_per_call=50,
                )

                loop_res = runner.execute_tool_loop(
                    caller_tenant_id='tenant-tool',
                    caller_principal_id='principal-t',
                    grant_id='g-tool-1',
                    work_order_id='wo-tool-1',
                    model='gpt-4o-mini',
                    messages=(LlmMessage(role='user', content='echo governed ping'),),
                    tools=(echo_tool,),
                    tool_executor=lambda name, args: mod_host.invoke_module(name, args, now=21),
                    allowed_tools=['echo_governed_module'],
                    max_steps=4,
                    max_tokens=40,
                )
                self.assertEqual(loop_res['status'], 'completed')
                self.assertEqual(loop_res['step_count'], 2)
                self.assertEqual(len(loop_res['tool_invocations']), 1)
                self.assertEqual(loop_res['tool_invocations'][0]['tool_name'], 'echo_governed_module')
                self.assertTrue(loop_res['loop_receipt_digest'].startswith('sha256:'))

                snap = runner.export_audit_snapshot(caller_tenant_id='tenant-tool')
                ver = verify_agent_audit_snapshot(snap)
                self.assertTrue(ver['verified'])
                self.assertEqual(ver['completed_turn_count'], 2)

                # Disallowed tool rejected BEFORE invoking module host.
                called = {'count': 0}

                def _should_not_run(name, args):
                    called['count'] += 1
                    return {}

                with self.assertRaisesRegex(PermissionError, 'agent-tool-not-allowed:echo_governed_module'):
                    runner.execute_tool_loop(
                        caller_tenant_id='tenant-tool',
                        caller_principal_id='principal-t',
                        grant_id='g-tool-1',
                        work_order_id='wo-tool-2',
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='blocked tool'),),
                        tools=(echo_tool,),
                        tool_executor=_should_not_run,
                        allowed_tools=['other_module'],
                        max_steps=4,
                        max_tokens=40,
                    )
                self.assertEqual(called['count'], 0)

                # max_steps=1 exhausted while LLM requests tool -> fails closed WITHOUT invoking tool_executor!
                exec_on_exhaust = {'count': 0}

                def _track_exhaust(name, args):
                    exec_on_exhaust['count'] += 1
                    return mod_host.invoke_module(name, args, now=21)

                with self.assertRaisesRegex(ValueError, 'agent-tool-loop-max-steps-exceeded'):
                    runner.execute_tool_loop(
                        caller_tenant_id='tenant-tool',
                        caller_principal_id='principal-t',
                        grant_id='g-tool-1',
                        work_order_id='wo-tool-3',
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='one step only'),),
                        tools=(echo_tool,),
                        tool_executor=_track_exhaust,
                        max_steps=1,
                        max_tokens=40,
                    )
                self.assertEqual(exec_on_exhaust['count'], 0)

                # Cumulative multi-turn budget exhaustion on step 2 fails closed with agent-budget-exceeded.
                runner.issue_grant(
                    grant_id='g-tight-budget',
                    principal_id='principal-t',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=22,
                    max_tokens_per_call=20,
                )
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner.execute_tool_loop(
                        caller_tenant_id='tenant-tool',
                        caller_principal_id='principal-t',
                        grant_id='g-tight-budget',
                        work_order_id='wo-tool-tight',
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='tight budget multi turn check'),),
                        tools=(echo_tool,),
                        tool_executor=lambda name, args: mod_host.invoke_module(name, args, now=21),
                        max_steps=4,
                        max_tokens=20,
                    )

                # DTO validation negatives for tool calling.
                with self.assertRaisesRegex(ValueError, 'llm-tool-parameters-must-be-object'):
                    LlmToolDefinition(name='bad_schema', description='x', parameters_json='[]')
                with self.assertRaisesRegex(ValueError, 'llm-tool-call-arguments-must-be-object'):
                    LlmToolCall(call_id='c1', name='echo_governed_module', arguments_json='"not-obj"')
                with self.assertRaisesRegex(ValueError, 'llm-message-tool-call-id-required'):
                    LlmMessage(role='tool', content='ok')
                with self.assertRaisesRegex(ValueError, 'llm-request-duplicate-tool-names'):
                    LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='hi'),),
                        tools=(echo_tool, echo_tool),
                    )

                # Revoking module in B08 FormalAdmissionStore blocks tool call fail-closed!
                mod_host.revoke_module('echo_governed_module', now=22)
                with self.assertRaisesRegex(ValueError, 'formal-admission-revoked'):
                    runner.execute_tool_loop(
                        caller_tenant_id='tenant-tool',
                        caller_principal_id='principal-t',
                        grant_id='g-tool-1',
                        work_order_id='wo-tool-4',
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='after revoke'),),
                        tools=(echo_tool,),
                        tool_executor=lambda name, args: mod_host.invoke_module(name, args, now=23),
                        max_steps=4,
                        max_tokens=40,
                    )
            finally:
                runner.close()
                mod_host.close()

        # 2. Loopback OpenAI-compatible HTTP wire protocol with content=null + tool_calls -> role=tool.
        wire_state = {'requests': []}

        class _ToolCallHandler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                body = json.loads(self.rfile.read(length).decode('utf-8'))
                wire_state['requests'].append(body)
                if len(wire_state['requests']) == 1:
                    resp = {
                        'model': 'deepseek-chat',
                        'choices': [{
                            'finish_reason': 'tool_calls',
                            'message': {
                                'role': 'assistant',
                                'content': None,
                                'tool_calls': [{
                                    'id': 'call_http_1',
                                    'type': 'function',
                                    'function': {
                                        'name': 'echo_governed_module',
                                        'arguments': '{"message":"wire-ping"}',
                                    },
                                }],
                            },
                        }],
                        'usage': {'prompt_tokens': 12, 'completion_tokens': 8, 'total_tokens': 20},
                    }
                else:
                    resp = {
                        'model': 'deepseek-chat',
                        'choices': [{
                            'finish_reason': 'stop',
                            'message': {'role': 'assistant', 'content': 'Tool echoed wire-ping.'},
                        }],
                        'usage': {'prompt_tokens': 20, 'completion_tokens': 6, 'total_tokens': 26},
                    }
                raw = json.dumps(resp).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        srv = HTTPServer(('127.0.0.1', 0), _ToolCallHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv.server_port}/v1',
                api_key='sk-loopback-tool-test',
                provider_id='openai-compat',
            )
            with tempfile.TemporaryDirectory() as td:
                runner = GovernedAgentLlmRunner(Path(td), 'tenant-wire', adapter)
                try:
                    runner.issue_grant(
                        grant_id='g-wire-1',
                        principal_id='principal-w',
                        allowed_models=['deepseek-chat'],
                        budget_token_limit=200,
                        max_tokens_per_call=50,
                    )
                    res = runner.execute_tool_loop(
                        caller_tenant_id='tenant-wire',
                        caller_principal_id='principal-w',
                        grant_id='g-wire-1',
                        work_order_id='wo-wire-1',
                        model='deepseek-chat',
                        messages=(LlmMessage(role='user', content='run echo tool'),),
                        tools=(echo_tool,),
                        tool_executor=lambda name, args: {'echoed': args['message'], 'module': name},
                        max_steps=4,
                        max_tokens=40,
                    )
                    self.assertEqual(res['final_response']['content'], 'Tool echoed wire-ping.')
                    self.assertEqual(res['total_tokens_used_in_loop'], 46)
                    self.assertEqual(res['remaining_budget_tokens'], 154)
                    self.assertEqual(len(wire_state['requests']), 2)
                    self.assertEqual(wire_state['requests'][0]['tools'][0]['function']['name'], 'echo_governed_module')
                    self.assertEqual(wire_state['requests'][1]['messages'][-1]['role'], 'tool')
                    self.assertEqual(wire_state['requests'][1]['messages'][-1]['tool_call_id'], 'call_http_1')
                finally:
                    runner.close()
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=5.0)

    def test_ct685_multitenant_asgi_tool_turns_endpoint_and_cli_tool_demo(self) -> None:
        secret = 'ct685-hmac-tool-turns-secret-ok'
        repo_root = Path(__file__).resolve().parents[2]

        def _signed(method: str, path: str, tenant: str, principal: str, body_obj=None) -> HttpAdapterRequest:
            raw = b'' if body_obj is None else json.dumps(body_obj, sort_keys=True).encode('utf-8')
            extra = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
            hdrs = {**extra, **sign_interservice_headers(secret, method, path, raw, extra_headers=extra)}
            return HttpAdapterRequest(
                method=method,
                path=path,
                headers=tuple((k.lower(), v) for k, v in hdrs.items()),
                body=raw,
            )

        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), llm_provider=DeterministicStubLlmAdapter())
            adapter = MultiTenantAsgiAdapter(
                rt,
                signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)),
            )
            try:
                # 1. Admit B08 module + issue BP03 grant -> POST /agent/tool-turns -> 200
                r_adm = adapter.handle_request(
                    _signed('POST', '/v1/tenants/tenant-t5/modules/echo_governed_module/admit', 'tenant-t5', 'principal-5', {})
                )
                self.assertEqual(r_adm.status_code, 200)
                r_gr = adapter.handle_request(
                    _signed(
                        'POST',
                        '/v1/tenants/tenant-t5/agent/grants',
                        'tenant-t5',
                        'principal-5',
                        {'grant_id': 'g-t5', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 400, 'max_tokens_per_call': 50},
                    )
                )
                self.assertEqual(r_gr.status_code, 200)

                r_loop = adapter.handle_request(
                    _signed(
                        'POST',
                        '/v1/tenants/tenant-t5/agent/tool-turns',
                        'tenant-t5',
                        'principal-5',
                        {
                            'grant_id': 'g-t5',
                            'work_order_id': 'wo-t5',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'asgi tool call'}],
                            'tools': [{
                                'name': 'echo_governed_module',
                                'description': 'Echo via governed module.',
                                'parameters': {'type': 'object', 'properties': {'message': {'type': 'string'}}},
                            }],
                            'allowed_tools': ['echo_governed_module'],
                            'max_steps': 4,
                            'max_tokens': 40,
                        },
                    )
                )
                self.assertEqual(r_loop.status_code, 200, msg=r_loop.body.decode('utf-8'))
                loop_body = json.loads(r_loop.body)
                self.assertEqual(loop_body['step_count'], 2)
                self.assertEqual(len(loop_body['tool_invocations']), 1)
                self.assertEqual(loop_body['maturity']['formal_contract_gate_passed'], False)

                # Cross-tenant -> 403
                r_xt = adapter.handle_request(
                    _signed(
                        'POST',
                        '/v1/tenants/tenant-t5/agent/tool-turns',
                        'tenant-evil',
                        'principal-5',
                        {
                            'grant_id': 'g-t5',
                            'work_order_id': 'wo-t5',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': 'steal'}],
                            'tools': [{'name': 'echo_governed_module', 'description': 'Echo.'}],
                        },
                    )
                )
                self.assertEqual(r_xt.status_code, 403)
            finally:
                rt.close()

        # 2. CLI run-agent-tool-demo end-to-end (offline deterministic stub).
        env = dict(os.environ)
        env['PYTHONPATH'] = os.pathsep.join([str(repo_root / 'src'), str(repo_root / 'spec/contract/source_inputs')])
        env.pop('VERONICA_LLM_BASE_URL', None)
        env.pop('VERONICA_LLM_API_KEY', None)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            a_out = tmp / 'agent_audit.json'
            m_out = tmp / 'module_audit.json'
            proc = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'run-agent-tool-demo',
                    '--data-dir',
                    str(tmp / 'data'),
                    '--agent-audit-output',
                    str(a_out),
                    '--module-audit-output',
                    str(m_out),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out['tool_loop']['step_count'], 2)
            self.assertEqual(len(out['tool_loop']['tool_invocations']), 1)
            self.assertTrue(out['agent_audit_verification']['verified'])
            self.assertTrue(out['module_audit_verification']['verified'])
            self.assertTrue(a_out.is_file() and m_out.is_file())

    def test_ct690_agent_store_port_decoupling_and_custom_backend_injection(self) -> None:
        # 1. GovernedAgentLlmRunner and its decomposed mixins must have zero direct sqlite3 imports.
        src_dir = Path(__file__).resolve().parents[2] / 'src' / 'veronica'
        for fname in (
            'governed_agent_runner.py',
            'agent_turn_fencing.py',
            'agent_tool_loop.py',
            'agent_stream_orchestrator.py',
        ):
            runner_src = (src_dir / fname).read_text(encoding='utf-8')
            self.assertNotIn('import sqlite3', runner_src, msg=f'direct sqlite3 import in {fname}')

        # 2. SqliteAgentStoreBundle satisfies AgentStorePort.
        with tempfile.TemporaryDirectory() as td:
            bundle = SqliteAgentStoreBundle(Path(td))
            try:
                self.assertIsInstance(bundle, AgentStorePort)
            finally:
                bundle.close()

        # 3. Invalid store port or missing data_dir fails closed.
        with self.assertRaisesRegex(ValueError, 'agent-invalid-store-port'):
            GovernedAgentLlmRunner(None, 'tenant-p', DeterministicStubLlmAdapter(), store='not-a-store')  # type: ignore[arg-type]
        with self.assertRaisesRegex(ValueError, 'agent-data-dir-required'):
            GovernedAgentLlmRunner(None, 'tenant-p', DeterministicStubLlmAdapter())

        # 4. Injected custom AgentStorePort runs full grant -> turn -> audit without touching filesystem!
        class _DictStorePort:
            def __init__(self) -> None:
                self.grants = {}
                self.usage = []
                self.turns = []
                self.closed = False

            def issue_grant(self, *, grant_id, tenant_id, principal_id, allowed_models, budget_token_limit, max_tokens_per_call):
                if grant_id in self.grants:
                    raise ValueError(f'agent-grant-already-exists:{grant_id}')
                self.grants[grant_id] = {
                    'tenant_id': tenant_id,
                    'principal_id': principal_id,
                    'allowed_models': list(allowed_models),
                    'budget_token_limit': budget_token_limit,
                    'max_tokens_per_call': max_tokens_per_call,
                    'state': 'active',
                }

            def revoke_grant(self, *, grant_id, caller_tenant_id, caller_principal_id, allow_tenant_admin_override=False):
                g = self.grants.get(grant_id)
                if g is None:
                    raise ValueError(f'agent-grant-not-found:{grant_id}')
                if g['tenant_id'] != caller_tenant_id:
                    raise PermissionError('agent-grant-tenant-mismatch')
                if not allow_tenant_admin_override and g['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-grant-principal-mismatch')
                g['state'] = 'revoked'

            def get_grant(self, grant_id):
                return self.grants.get(grant_id)

            def list_grants(self, *, principal_id):
                return [
                    {'grant_id': gid, **g}
                    for gid, g in sorted(self.grants.items())
                    if g['principal_id'] == principal_id
                ]

            def used_tokens_for_grant(self, grant_id):
                return sum(u['total_tokens'] for u in self.usage if u['grant_id'] == grant_id)

            def next_turn_seq(self):
                return max(len(self.turns), len(self.usage)) + 1

            def record_failed_turn(self, **kw):
                self.turns.append({**kw, 'status': 'failed'})

            def record_usage_entry(self, **kw):
                self.usage.append(dict(kw))

            def record_completed_turn(self, **kw):
                self.turns.append({**kw, 'status': 'completed'})

            def export_store_audit_stats(self):
                sha = 'sha256:' + 'e' * 64
                return {
                    'store_sha256s': {
                        'bp03_agent_grant.sqlite': sha,
                        'bp03r1_llm_usage_ledger.sqlite': sha,
                        'bp01_agent_turn_log.sqlite': sha,
                    },
                    'grant_count': len(self.grants),
                    'active_grant_count': sum(1 for g in self.grants.values() if g['state'] == 'active'),
                    'completed_turn_count': sum(1 for t in self.turns if t['status'] == 'completed'),
                    'failed_turn_count': sum(1 for t in self.turns if t['status'] == 'failed'),
                    'total_tokens_used': sum(u['total_tokens'] for u in self.usage),
                }

            def close(self):
                self.closed = True

        custom_store = _DictStorePort()
        self.assertIsInstance(custom_store, AgentStorePort)
        runner = GovernedAgentLlmRunner(None, 'tenant-port', DeterministicStubLlmAdapter(), store=custom_store)
        try:
            runner.issue_grant(
                grant_id='g-port-1',
                principal_id='p-port',
                allowed_models=['gpt-4o-mini'],
                budget_token_limit=100,
                max_tokens_per_call=30,
            )
            res = runner.execute_turn(
                caller_tenant_id='tenant-port',
                caller_principal_id='p-port',
                grant_id='g-port-1',
                work_order_id='wo-port-1',
                request=LlmCompletionRequest(
                    model='gpt-4o-mini',
                    messages=(LlmMessage(role='user', content='portability check'),),
                    max_tokens=20,
                ),
            )
            self.assertEqual(res['status'], 'completed')
            listed = runner.list_grants(caller_tenant_id='tenant-port', caller_principal_id='p-port')
            self.assertEqual(listed['grant_count'], 1)
            self.assertEqual(listed['grants'][0]['grant_id'], 'g-port-1')
            self.assertGreater(listed['grants'][0]['used_tokens'], 0)
            self.assertEqual(
                listed['grants'][0]['used_tokens'] + listed['grants'][0]['remaining_tokens'],
                100,
            )
            # Different principal within same tenant sees zero grants (strict principal isolation)
            other_listed = runner.list_grants(caller_tenant_id='tenant-port', caller_principal_id='p-other')
            self.assertEqual(other_listed['grant_count'], 0)
            self.assertEqual(other_listed['grants'], [])
            with self.assertRaisesRegex(PermissionError, 'agent-grant-tenant-mismatch'):
                runner.list_grants(caller_tenant_id='tenant-other', caller_principal_id='p-port')
            snap = runner.export_audit_snapshot(caller_tenant_id='tenant-port')
            self.assertTrue(verify_agent_audit_snapshot(snap)['verified'])
            # Custom AgentStorePort without AgentSessionStorePort fails closed on session operations
            with self.assertRaisesRegex(RuntimeError, 'agent-session-store-unsupported'):
                runner.list_sessions(caller_tenant_id='tenant-port', caller_principal_id='p-port')
        finally:
            runner.close()
        self.assertTrue(custom_store.closed)

    def test_ct716_persistent_sessions_multiturn_tools_cold_restart_and_bp03r2_erasure(self) -> None:
        from veronica.adapters import AgentSessionStorePort, LlmCompletionResponse, LlmToolCall, LlmToolDefinition, LlmUsageRecord
        from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME

        seen_histories: list = []

        class _RecordingToolLlm:
            def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                seen_histories.append([(m.role, m.content, m.tool_call_id, len(m.tool_calls)) for m in req.messages])
                if req.tools and not any(m.role == 'tool' for m in req.messages):
                    tc = LlmToolCall(
                        call_id='call-s-1',
                        name='echo_governed_module',
                        arguments_json='{"message":"SESSION_TOOL_PING"}',
                    )
                    return LlmCompletionResponse(
                        provider_id='recording-stub',
                        model=req.model,
                        content='',
                        finish_reason='tool_calls',
                        usage=LlmUsageRecord(
                            provider_id='recording-stub',
                            model=req.model,
                            prompt_tokens=6,
                            completion_tokens=4,
                            total_tokens=10,
                        ),
                        response_digest='sha256:' + '1' * 64,
                        tool_calls=(tc,),
                    )
                reply = f'ack-history-len:{len(req.messages)}'
                return LlmCompletionResponse(
                    provider_id='recording-stub',
                    model=req.model,
                    content=reply,
                    finish_reason='stop',
                    usage=LlmUsageRecord(
                        provider_id='recording-stub',
                        model=req.model,
                        prompt_tokens=5,
                        completion_tokens=5,
                        total_tokens=10,
                    ),
                    response_digest='sha256:' + '2' * 64,
                )

        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            secret_msg = 'TOP_SECRET_BP03R2_PHRASE_9911'
            secret_sys = 'SECRET_SYSTEM_PROMPT_7788'

            rt1 = MultiTenantPlatformRuntime(data_dir, llm_provider=_RecordingToolLlm())
            try:
                rt1.admit_module('tenant-s', 'p-owner', 'tenant-s', 'echo_governed_module')
                rt1.issue_agent_grant(
                    'tenant-s',
                    'p-owner',
                    'tenant-s',
                    {
                        'grant_id': 'g-sess-1',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 400,
                        'max_tokens_per_call': 40,
                    },
                )
                created = rt1.create_agent_session(
                    'tenant-s',
                    'p-owner',
                    'tenant-s',
                    {
                        'session_id': 'sess-1',
                        'grant_id': 'g-sess-1',
                        'system_prompt': secret_sys,
                    },
                )
                self.assertEqual(created['state'], 'active')
                self.assertEqual(created['message_count'], 0)
                with self.assertRaisesRegex(ValueError, 'agent-session-already-exists:sess-1'):
                    rt1.create_agent_session(
                        'tenant-s',
                        'p-owner',
                        'tenant-s',
                        {'session_id': 'sess-1', 'grant_id': 'g-sess-1'},
                    )

                # Turn 1: plain chat turn persisted
                t1 = rt1.execute_agent_session_turn(
                    'tenant-s',
                    'p-owner',
                    'tenant-s',
                    'sess-1',
                    {
                        'work_order_id': 'wo-s1',
                        'model': 'gpt-4o-mini',
                        'message': secret_msg,
                        'max_tokens': 20,
                    },
                )
                self.assertEqual(t1['message_count'], 2)
                self.assertEqual(seen_histories[-1][0][0], 'system')
                self.assertEqual(seen_histories[-1][1][1], secret_msg)

                # Failed turn (over max_tokens_per_call) must NOT pollute persisted session history
                with self.assertRaisesRegex(PermissionError, 'agent-max-tokens-exceeded'):
                    rt1.execute_agent_session_turn(
                        'tenant-s',
                        'p-owner',
                        'tenant-s',
                        'sess-1',
                        {
                            'work_order_id': 'wo-s-bad',
                            'model': 'gpt-4o-mini',
                            'message': 'SHOULD_NOT_BE_PERSISTED',
                            'max_tokens': 99,
                        },
                    )
                g_before_restart = rt1.get_agent_session('tenant-s', 'p-owner', 'tenant-s', 'sess-1')
                self.assertEqual(g_before_restart['message_count'], 2)
                self.assertNotIn('SHOULD_NOT_BE_PERSISTED', json.dumps(g_before_restart))
            finally:
                rt1.close()

            # Cold restart: reopen runtime over same data_dir and execute Turn 2 WITH B08 tool-calling
            rt2 = MultiTenantPlatformRuntime(data_dir, llm_provider=_RecordingToolLlm())
            try:
                # Turn 2 WITH B08 tool-calling and OMITTED allowed_tools (must default to declared tools, P2-1 parity)
                t2 = rt2.execute_agent_session_turn(
                    'tenant-s',
                    'p-owner',
                    'tenant-s',
                    'sess-1',
                    {
                        'work_order_id': 'wo-s2',
                        'model': 'gpt-4o-mini',
                        'message': 'run echo tool in session',
                        'max_tokens': 20,
                        'tools': [{
                            'name': 'echo_governed_module',
                            'description': 'Echo tool',
                            'parameters': {'type': 'object', 'properties': {'message': {'type': 'string'}}},
                        }],
                    },
                )
                # Turn 2 saw prior Turn 1 history (system + user + assistant + new user = 4 messages)
                self.assertEqual(len(seen_histories[-2]), 4)
                self.assertEqual(seen_histories[-2][1][1], secret_msg)
                # Persisted messages now: 2 (turn 1) + 4 (user + assistant(tool_calls) + tool + assistant) = 6
                self.assertEqual(t2['message_count'], 6)
                self.assertEqual(len(t2['tool_invocations']), 1)

                # Principal isolation: another principal in same tenant is denied 403
                with self.assertRaisesRegex(PermissionError, 'agent-session-principal-mismatch'):
                    rt2.get_agent_session('tenant-s', 'p-other', 'tenant-s', 'sess-1')
                with self.assertRaisesRegex(PermissionError, 'agent-session-principal-mismatch'):
                    rt2.delete_agent_session('tenant-s', 'p-other', 'tenant-s', 'sess-1')

                # BP03R2 explicit deletion physically erases messages & system prompt, leaving immutable tombstone
                deleted = rt2.delete_agent_session(
                    'tenant-s',
                    'p-owner',
                    'tenant-s',
                    'sess-1',
                    {'reason': 'bp03r2-subject-erasure'},
                )
                self.assertEqual(deleted['state'], 'deleted')
                self.assertEqual(deleted['erased_message_count'], 6)
                self.assertEqual(deleted['deleted_by_principal_id'], 'p-owner')
                self.assertEqual(deleted['deleted_reason'], 'bp03r2-subject-erasure')
                self.assertTrue(deleted['tombstone_digest'].startswith('sha256:'))

                # Idempotent re-delete preserves original tombstone_digest and erased_message_count
                deleted_again = rt2.delete_agent_session(
                    'tenant-s',
                    'p-owner',
                    'tenant-s',
                    'sess-1',
                    {'reason': 'second-call-ignored'},
                )
                self.assertEqual(deleted_again['tombstone_digest'], deleted['tombstone_digest'])
                self.assertEqual(deleted_again['erased_message_count'], 6)

                # Post-delete GET returns tombstone with zero messages/system_prompt; post-delete turn blocked
                after_del = rt2.get_agent_session('tenant-s', 'p-owner', 'tenant-s', 'sess-1')
                self.assertEqual(after_del['state'], 'deleted')
                self.assertEqual(after_del['messages'], [])
                self.assertEqual(after_del['system_prompt'], '')
                with self.assertRaisesRegex(PermissionError, 'agent-session-deleted'):
                    rt2.execute_agent_session_turn(
                        'tenant-s',
                        'p-owner',
                        'tenant-s',
                        'sess-1',
                        {'work_order_id': 'wo-s3', 'model': 'gpt-4o-mini', 'message': 'after delete', 'max_tokens': 10},
                    )

                # 3-store agent audit snapshot remains 100% compatible
                snap = rt2.get_agent_audit_snapshot('tenant-s', 'p-owner', 'tenant-s')
                self.assertTrue(verify_agent_audit_snapshot(snap)['verified'])
            finally:
                rt2.close()

            # Verify raw SQLite session DB + WAL contain ZERO remaining message rows or plaintext bytes (P1-1 secure_delete)
            sess_db_path = data_dir / 'tenants' / 'tenant-s' / 'agent' / AGENT_SESSION_STORE_FILENAME
            self.assertTrue(sess_db_path.is_file())
            conn = sqlite3.connect(str(sess_db_path))
            try:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM agent_session_messages').fetchone()[0], 0)
                sp = conn.execute('SELECT system_prompt FROM agent_sessions WHERE session_id = ?', ('sess-1',)).fetchone()[0]
                self.assertEqual(sp, '')
            finally:
                conn.close()
            raw_db_bytes = sess_db_path.read_bytes()
            wal_path = Path(str(sess_db_path) + '-wal')
            raw_wal_bytes = wal_path.read_bytes() if wal_path.is_file() else b''
            self.assertNotIn(secret_msg.encode('utf-8'), raw_db_bytes + raw_wal_bytes)
            self.assertNotIn(secret_sys.encode('utf-8'), raw_db_bytes + raw_wal_bytes)

            check_bundle = SqliteAgentStoreBundle(data_dir / 'tenants' / 'tenant-s' / 'agent')
            try:
                self.assertIsInstance(check_bundle, AgentSessionStorePort)
            finally:
                check_bundle.close()

            # Stdlib HTTP do_DELETE parity check (405 on /health, 413 > MAX_BODY_BYTES, 401 on tampered signed DELETE)
            from http.server import ThreadingHTTPServer
            import urllib.error
            import urllib.request
            from veronica.multi_process_topology import InterserviceAuthVerifier
            from veronica.tenant_runtime import MAX_BODY_BYTES, _make_multitenant_handler, sign_interservice_headers

            secret_http = 'ct716-http-del-secret-1234567890'
            rt_http = MultiTenantPlatformRuntime(data_dir / 'http_del', llm_provider=DeterministicStubLlmAdapter())
            srv = ThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt_http, hmac_verifier=InterserviceAuthVerifier(secret_http)),
            )
            port = srv.server_address[1]
            t_srv = threading.Thread(target=srv.serve_forever, daemon=True)
            t_srv.start()
            try:
                def _http_req(method: str, path: str, body: bytes = b'', headers: Optional[dict] = None) -> tuple:
                    req = urllib.request.Request(f'http://127.0.0.1:{port}{path}', data=body if body else None, method=method)
                    for k, v in (headers or {}).items():
                        req.add_header(k, v)
                    try:
                        with urllib.request.urlopen(req, timeout=5) as resp:
                            return resp.status, json.loads(resp.read().decode('utf-8'))
                    except urllib.error.HTTPError as exc:
                        return exc.code, json.loads(exc.read().decode('utf-8'))

                st_405, b_405 = _http_req('DELETE', '/health')
                self.assertEqual(st_405, 405)
                self.assertEqual(b_405['error'], 'method-not-allowed')

                oversized = b'x' * (MAX_BODY_BYTES + 16)
                st_413, b_413 = _http_req('DELETE', '/v1/tenants/tenant-h/agent/sessions/s1', body=oversized)
                self.assertEqual(st_413, 413)
                self.assertEqual(b_413['error'], 'request-body-too-large')

                del_payload = b'{"reason":"http-test"}'
                hdrs_bad = sign_interservice_headers(
                    secret_http, 'DELETE', '/v1/tenants/tenant-h/agent/sessions/s1', del_payload,
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-h', 'X-Veronica-Principal-Id': 'p-h'},
                )
                st_401, _ = _http_req(
                    'DELETE', '/v1/tenants/tenant-h/agent/sessions/s1',
                    body=b'{"reason":"tampered"}', headers=hdrs_bad,
                )
                self.assertEqual(st_401, 401)
            finally:
                srv.shutdown()
                srv.server_close()
                t_srv.join(timeout=3.0)
                rt_http.close()

    def test_p1_01_combined_prompt_plus_output_budget_and_post_call_overage_hard_failure(self) -> None:
        """Regression for P1-01: combined pre-call budget reserve, stub max_tokens cap, and post-call overage guard."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            stub = _CountingLlmProvider(DeterministicStubLlmAdapter(provider_id='stub-p1'))
            runner = GovernedAgentLlmRunner(root / 'stub', 'tenant-p1', stub)
            try:
                runner.issue_grant(
                    grant_id='g-10',
                    principal_id='p-1',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=10,
                    max_tokens_per_call=10,
                )
                # 6-word prompt + max_tokens=7 -> combined 13 > 10 MUST fail BEFORE provider call.
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-p1',
                        caller_principal_id='p-1',
                        grant_id='g-10',
                        work_order_id='wo-p1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='one two three four five six'),),
                            max_tokens=7,
                        ),
                    )
                self.assertEqual(stub.call_count, 0)

                # 6-word (27-byte -> 7 est tokens) prompt + max_tokens=3 -> combined 10 <= 10 succeeds,
                # and stub strictly honors max_tokens=3.
                ok = runner.execute_turn(
                    caller_tenant_id='tenant-p1',
                    caller_principal_id='p-1',
                    grant_id='g-10',
                    work_order_id='wo-p1',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='one two three four five six'),),
                        max_tokens=3,
                    ),
                )
                self.assertEqual(ok['status'], 'completed')
                self.assertLessEqual(ok['response']['usage']['completion_tokens'], 3)
                self.assertLessEqual(ok['response']['usage']['total_tokens'], 10)
                self.assertGreaterEqual(ok['remaining_budget_tokens'], 0)

                # Caller-supplied large assistant messages MUST NOT bypass pre-call budget via any free byte allowance.
                runner.issue_grant(
                    grant_id='g-50',
                    principal_id='p-1',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=50,
                    max_tokens_per_call=10,
                )
                calls_before = stub.call_count
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner.execute_turn(
                        caller_tenant_id='tenant-p1',
                        caller_principal_id='p-1',
                        grant_id='g-50',
                        work_order_id='wo-p1-asst',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=tuple(LlmMessage(role='assistant', content='x' * 1024) for _ in range(5)),
                            max_tokens=1,
                        ),
                    )
                self.assertEqual(stub.call_count, calls_before)
            finally:
                runner.close()

            # Upstream provider over-reporting actual usage beyond budget MUST record truthful usage,
            # mark the turn FAILED (not completed), expose overage_tokens, and raise agent-budget-exceeded.
            class _OverReportingProvider:
                def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                    return LlmCompletionResponse(
                        provider_id='over-llm',
                        model=request.model,
                        content='oversized reply',
                        finish_reason='stop',
                        usage=LlmUsageRecord(
                            provider_id='over-llm',
                            model=request.model,
                            prompt_tokens=8,
                            completion_tokens=7,
                            total_tokens=15,
                        ),
                        response_digest='sha256:' + ('b' * 64),
                    )

            runner_over = GovernedAgentLlmRunner(root / 'over', 'tenant-over', _OverReportingProvider())
            try:
                runner_over.issue_grant(
                    grant_id='g-over',
                    principal_id='p-1',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=10,
                    max_tokens_per_call=5,
                )
                with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                    runner_over.execute_turn(
                        caller_tenant_id='tenant-over',
                        caller_principal_id='p-1',
                        grant_id='g-over',
                        work_order_id='wo-over',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hi'),),
                            max_tokens=5,
                        ),
                    )
                grants = runner_over.list_grants(caller_tenant_id='tenant-over', caller_principal_id='p-1')
                self.assertEqual(grants['grants'][0]['used_tokens'], 15)
                self.assertEqual(grants['grants'][0]['remaining_tokens'], 0)
                self.assertEqual(grants['grants'][0]['overage_tokens'], 5)

                snap = runner_over.export_audit_snapshot(caller_tenant_id='tenant-over')
                ver = verify_agent_audit_snapshot(snap)
                self.assertEqual(ver['completed_turn_count'], 0)
                self.assertEqual(ver['failed_turn_count'], 1)
                self.assertEqual(ver['total_tokens_used'], 15)

                runner_over.issue_grant(grant_id='g-stream-over', principal_id='p-1',
                    allowed_models=['gpt-4o-mini'], budget_token_limit=10, max_tokens_per_call=5)
                auth = dict(caller_tenant_id='tenant-over', caller_principal_id='p-1', session_id='s-over')
                runner_over.create_session(**auth, grant_id='g-stream-over', system_prompt='')
                events = list(runner_over.stream_session_turn(**auth, work_order_id='wo-stream-over',
                    model='gpt-4o-mini', user_message='hi', max_tokens=5))
                self.assertEqual(events[-1].event_type, 'error')
                self.assertEqual(events[-1].payload['turn_usage'], dict(calls=1, input=8, output=7, total=15))
            finally:
                runner_over.close()

    def test_p1_03_crash_reconciliation_and_p1_02_erasure_guarantee_metadata(self) -> None:
        """Regression for P1-03 (split-commit crash recovery) and P1-02 (honest erasure guarantee metadata)."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data_dir = root / 'reconcile'

            # 1. Crash BETWEEN BP03R1 usage commit and BP01 completed turn commit -> reconciled to completed!
            class _CrashAfterUsageStore(SqliteAgentStoreBundle):
                def __init__(self, path: Path) -> None:
                    super().__init__(path)
                    self.crash_completed = True

                def record_completed_turn(self, **kwargs):
                    if self.crash_completed:
                        raise RuntimeError('simulated-crash-before-bp01-complete')
                    return super().record_completed_turn(**kwargs)

            crash_store = _CrashAfterUsageStore(data_dir)
            runner1 = GovernedAgentLlmRunner(None, 'tenant-rec', DeterministicStubLlmAdapter(), store=crash_store)
            try:
                runner1.issue_grant(
                    grant_id='g-rec',
                    principal_id='p-rec',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=100,
                    max_tokens_per_call=30,
                )
                with self.assertRaisesRegex(RuntimeError, 'simulated-crash-before-bp01-complete'):
                    runner1.execute_turn(
                        caller_tenant_id='tenant-rec',
                        caller_principal_id='p-rec',
                        grant_id='g-rec',
                        work_order_id='wo-rec-1',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='hello crash'),),
                            max_tokens=20,
                        ),
                    )
                # Usage was committed in BP03R1 while BP01 turn remained pending.
                self.assertGreater(crash_store.used_tokens_for_grant('g-rec'), 0)
                self.assertEqual(len(crash_store.list_pending_turns()), 1)
            finally:
                runner1.close()

            # 2. Cold restart & reconcile deterministically promotes pending turn to completed with exact receipt!
            runner2 = GovernedAgentLlmRunner(data_dir, 'tenant-rec', DeterministicStubLlmAdapter())
            try:
                rec = runner2.reconcile_pending_turns()
                self.assertEqual(rec['reconciled_completed'], 1)
                self.assertEqual(rec['reconciled_failed'], 0)
                # Idempotent second reconcile does nothing.
                self.assertEqual(runner2.reconcile_pending_turns()['reconciled_total'], 0)
                snap = runner2.export_audit_snapshot(caller_tenant_id='tenant-rec')
                ver = verify_agent_audit_snapshot(snap)
                self.assertEqual(ver['completed_turn_count'], 1)
                self.assertEqual(ver['failed_turn_count'], 0)
                self.assertGreater(ver['total_tokens_used'], 0)

                # 3. Simulate crash BEFORE usage commit (provider died with unexpected exception) -> reconciled to failed!
                runner2._store.record_pending_turn(
                    turn_id='wo-rec-2-turn-0002',
                    grant_id='g-rec',
                    tenant_id='tenant-rec',
                    work_order_id='wo-rec-2',
                    request_digest='sha256:' + ('c' * 64),
                )
                # export_audit_snapshot automatically reconciles pending turns!
                snap2 = runner2.export_audit_snapshot(caller_tenant_id='tenant-rec')
                ver2 = verify_agent_audit_snapshot(snap2)
                self.assertEqual(ver2['completed_turn_count'], 1)
                self.assertEqual(ver2['failed_turn_count'], 1)

                # 4. Unexpected non-LlmProviderError exception immediately finalizes pending turn as failed.
                class _UnexpectedBoomProvider:
                    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                        raise TimeoutError('socket-hangup')

                runner_boom = GovernedAgentLlmRunner(root / 'boom', 'tenant-boom', _UnexpectedBoomProvider())
                try:
                    runner_boom.issue_grant(
                        grant_id='g-boom',
                        principal_id='p-b',
                        allowed_models=['gpt-4o-mini'],
                        budget_token_limit=50,
                        max_tokens_per_call=20,
                    )
                    with self.assertRaisesRegex(TimeoutError, 'socket-hangup'):
                        runner_boom.execute_turn(
                            caller_tenant_id='tenant-boom',
                            caller_principal_id='p-b',
                            grant_id='g-boom',
                            work_order_id='wo-boom',
                            request=LlmCompletionRequest(
                                model='gpt-4o-mini',
                                messages=(LlmMessage(role='user', content='boom'),),
                                max_tokens=10,
                            ),
                        )
                    self.assertEqual(runner_boom._store.list_pending_turns(), [])
                    snap_b = runner_boom.export_audit_snapshot(caller_tenant_id='tenant-boom')
                    self.assertEqual(snap_b['failed_turn_count'], 1)
                    self.assertEqual(snap_b['completed_turn_count'], 0)
                finally:
                    runner_boom.close()

                # 5. P1-02: SQLite session erasure explicitly declares sqlite-secure-delete-and-wal-checkpoint.
                runner2.create_session(
                    session_id='sess-erasure-meta',
                    caller_tenant_id='tenant-rec',
                    caller_principal_id='p-rec',
                    grant_id='g-rec',
                    system_prompt='secret prompt',
                )
                deleted = runner2.delete_session(
                    session_id='sess-erasure-meta',
                    caller_tenant_id='tenant-rec',
                    caller_principal_id='p-rec',
                    reason='p1-02-check',
                )
                self.assertEqual(deleted['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                fetched = runner2.get_session(
                    session_id='sess-erasure-meta',
                    caller_tenant_id='tenant-rec',
                    caller_principal_id='p-rec',
                )
                self.assertEqual(fetched['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')

                # 6. P1-NEW-01: When WAL checkpoint is blocked by an active reader during delete_session,
                #    delete_session MUST fail closed, get_session MUST report pending checkpoint (NOT full erasure),
                #    retry while still blocked MUST fail closed, and retry after reader closes MUST finalize erasure.
                runner2.create_session(
                    session_id='sess-wal-blocked',
                    caller_tenant_id='tenant-rec',
                    caller_principal_id='p-rec',
                    grant_id='g-rec',
                    system_prompt='wal-blocked-secret',
                )
                from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME

                sess_db_path = data_dir / AGENT_SESSION_STORE_FILENAME
                # Shorten busy_timeout on store session connection so WAL contention fails fast in test.
                runner2._store._session_db.execute('PRAGMA busy_timeout = 50')
                holder = sqlite3.connect(str(sess_db_path))
                try:
                    holder.execute('BEGIN')
                    self.assertIsNotNone(
                        holder.execute("SELECT state FROM agent_sessions WHERE session_id = 'sess-wal-blocked'").fetchone()
                    )
                    with self.assertRaisesRegex(RuntimeError, 'agent-store-wal-checkpoint-incomplete'):
                        runner2.delete_session(
                            session_id='sess-wal-blocked',
                            caller_tenant_id='tenant-rec',
                            caller_principal_id='p-rec',
                            reason='blocked-checkpoint-test',
                        )
                    pending_view = runner2.get_session(
                        session_id='sess-wal-blocked',
                        caller_tenant_id='tenant-rec',
                        caller_principal_id='p-rec',
                    )
                    self.assertEqual(pending_view['state'], 'deleted')
                    self.assertEqual(pending_view['erasure_guarantee'], 'sqlite-logical-delete-checkpoint-pending')

                    # Retrying delete_session while reader STILL holds WAL must still fail closed.
                    with self.assertRaisesRegex(RuntimeError, 'agent-store-wal-checkpoint-incomplete'):
                        runner2.delete_session(
                            session_id='sess-wal-blocked',
                            caller_tenant_id='tenant-rec',
                            caller_principal_id='p-rec',
                            reason='blocked-checkpoint-test',
                        )
                finally:
                    holder.close()

                # Once reader releases WAL, retrying delete_session completes checkpoint and promotes guarantee.
                finalized = runner2.delete_session(
                    session_id='sess-wal-blocked',
                    caller_tenant_id='tenant-rec',
                    caller_principal_id='p-rec',
                    reason='blocked-checkpoint-test',
                )
                self.assertEqual(finalized['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                final_view = runner2.get_session(
                    session_id='sess-wal-blocked',
                    caller_tenant_id='tenant-rec',
                    caller_principal_id='p-rec',
                )
                self.assertEqual(final_view['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
            finally:
                runner2.close()

    def test_p1_r2_01_legacy_sqlite_migration_keeps_unverified_tombstones_pending_until_checkpoint(self) -> None:
        """Regression for P1-R2-01: upgrading legacy DB without verification column must NOT mark old tombstones verified."""
        from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME, compute_session_tombstone_digest

        with tempfile.TemporaryDirectory() as td:
            agent_dir = Path(td) / 'legacy_agent'
            agent_dir.mkdir(parents=True, exist_ok=True)
            session_db_path = agent_dir / AGENT_SESSION_STORE_FILENAME
            marker = b'LEGACY_SECRET_MARKER_MUST_NOT_CLAIM_ERASED'

            legacy_conn = sqlite3.connect(str(session_db_path), isolation_level=None, check_same_thread=False)
            legacy_conn.execute('PRAGMA journal_mode=WAL')
            legacy_conn.execute('PRAGMA secure_delete=ON')
            legacy_conn.execute(
                """
                CREATE TABLE agent_sessions (
                    session_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    system_prompt TEXT NOT NULL,
                    erased_message_count INTEGER NOT NULL DEFAULT 0,
                    deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                    deleted_reason TEXT NOT NULL DEFAULT '',
                    tombstone_digest TEXT NOT NULL DEFAULT ''
                )
                """
            )
            legacy_conn.execute(
                """
                CREATE TABLE agent_session_messages (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            tombstone = compute_session_tombstone_digest(
                tenant_id='tenant-leg',
                session_id='sess-legacy-del',
                owner_principal_id='p-leg',
                grant_id='g-leg',
                erased_message_count=0,
                deleted_by_principal_id='p-leg',
                deleted_reason='legacy-delete',
            )
            # Simulate an uncheckpointed legacy DB: active prompt checkpointed into main DB,
            # old reader holds WAL snapshot, then legacy logical tombstone written in WAL only.
            legacy_conn.execute(
                "INSERT INTO agent_sessions VALUES ('sess-legacy-del', 'tenant-leg', 'p-leg', 'g-leg', 'active', ?, 0, '', '', '')",
                (marker.decode('ascii'),),
            )
            legacy_conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            holder = sqlite3.connect(str(session_db_path), isolation_level=None, check_same_thread=False)
            try:
                holder.execute('BEGIN')
                holder.execute('SELECT COUNT(*) FROM agent_sessions').fetchone()
                legacy_conn.execute(
                    "UPDATE agent_sessions SET state='deleted', system_prompt='', deleted_by_principal_id='p-leg', deleted_reason='legacy-delete', tombstone_digest=? WHERE session_id='sess-legacy-del'",
                    (tombstone,),
                )
                legacy_conn.close()

                # Upgrade with concurrent SqliteAgentStoreBundle openings while reader still holds WAL.
                stores = [SqliteAgentStoreBundle(agent_dir) for _ in range(4)]
                try:
                    for st in stores:
                        view = st.get_session('sess-legacy-del')
                        self.assertIsNotNone(view)
                        self.assertEqual(view['state'], 'deleted')
                        self.assertEqual(view['erasure_guarantee'], 'sqlite-logical-delete-checkpoint-pending')
                    self.assertIn(marker, session_db_path.read_bytes())

                    # Retrying delete_session while reader blocks checkpoint must fail closed.
                    stores[0]._session_db.execute('PRAGMA busy_timeout = 50')
                    with self.assertRaisesRegex(RuntimeError, 'agent-store-wal-checkpoint-incomplete'):
                        stores[0].delete_session(
                            session_id='sess-legacy-del',
                            caller_tenant_id='tenant-leg',
                            caller_principal_id='p-leg',
                            reason='legacy-delete',
                        )
                finally:
                    for st in stores:
                        st.close()
            finally:
                holder.close()

            # Once old reader releases, retrying delete_session completes checkpoint and promotes guarantee.
            final_store = SqliteAgentStoreBundle(agent_dir)
            try:
                res = final_store.delete_session(
                    session_id='sess-legacy-del',
                    caller_tenant_id='tenant-leg',
                    caller_principal_id='p-leg',
                    reason='legacy-delete',
                )
                self.assertEqual(res['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                view_done = final_store.get_session('sess-legacy-del')
                self.assertEqual(view_done['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                self.assertNotIn(marker, session_db_path.read_bytes())
                wal_path = Path(str(session_db_path) + '-wal')
                if wal_path.exists():
                    self.assertNotIn(marker, wal_path.read_bytes())
            finally:
                final_store.close()

    def test_p1_r3_01_intermediate_migration_verified_one_without_proof_version_resets_to_pending(self) -> None:
        """Regression for P1-R3-01: 3-stage upgrade via an intermediate DEFAULT-1 schema MUST demote unverified deleted tombstones to pending."""
        from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME, compute_session_tombstone_digest

        with tempfile.TemporaryDirectory() as td:
            agent_dir = Path(td) / 'three_stage_agent'
            agent_dir.mkdir(parents=True, exist_ok=True)
            session_db_path = agent_dir / AGENT_SESSION_STORE_FILENAME
            marker = b'THREE_STAGE_UPGRADE_SECRET_MARKER'

            conn = sqlite3.connect(str(session_db_path), isolation_level=None, check_same_thread=False)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA secure_delete=ON')
            conn.execute(
                """
                CREATE TABLE agent_sessions (
                    session_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    system_prompt TEXT NOT NULL,
                    erased_message_count INTEGER NOT NULL DEFAULT 0,
                    deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                    deleted_reason TEXT NOT NULL DEFAULT '',
                    tombstone_digest TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE agent_session_messages (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            tombstone = compute_session_tombstone_digest(
                tenant_id='tenant-3s',
                session_id='sess-3stage',
                owner_principal_id='p-3s',
                grant_id='g-3s',
                erased_message_count=0,
                deleted_by_principal_id='p-3s',
                deleted_reason='three-stage',
            )
            conn.execute(
                "INSERT INTO agent_sessions VALUES ('sess-3stage', 'tenant-3s', 'p-3s', 'g-3s', 'active', ?, 0, '', '', '')",
                (marker.decode('ascii'),),
            )
            conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')

            holder = sqlite3.connect(str(session_db_path), isolation_level=None, check_same_thread=False)
            try:
                holder.execute('BEGIN')
                holder.execute('SELECT COUNT(*) FROM agent_sessions').fetchone()
                # Stage 1 -> Stage 2: old deleted row left in WAL + intermediate DEFAULT-1 column without proof version.
                conn.execute(
                    "UPDATE agent_sessions SET state='deleted', system_prompt='', deleted_by_principal_id='p-3s', deleted_reason='three-stage', tombstone_digest=? WHERE session_id='sess-3stage'",
                    (tombstone,),
                )
                conn.execute('ALTER TABLE agent_sessions ADD COLUMN erasure_checkpoint_verified INTEGER NOT NULL DEFAULT 1')
                conn.close()

                # Stage 3: concurrent openings with old reader still open MUST reset verified=1 to pending!
                stores = [SqliteAgentStoreBundle(agent_dir) for _ in range(4)]
                try:
                    for st in stores:
                        view = st.get_session('sess-3stage')
                        self.assertIsNotNone(view)
                        self.assertEqual(view['state'], 'deleted')
                        self.assertEqual(view['erasure_guarantee'], 'sqlite-logical-delete-checkpoint-pending')
                    self.assertIn(marker, session_db_path.read_bytes())

                    stores[0]._session_db.execute('PRAGMA busy_timeout = 50')
                    with self.assertRaisesRegex(RuntimeError, 'agent-store-wal-checkpoint-incomplete'):
                        stores[0].delete_session(
                            session_id='sess-3stage',
                            caller_tenant_id='tenant-3s',
                            caller_principal_id='p-3s',
                            reason='three-stage',
                        )
                finally:
                    for st in stores:
                        st.close()
            finally:
                holder.close()

            # Once old reader releases, retry completes checkpoint and persists proof_version >= 1 across reopen.
            s_fin = SqliteAgentStoreBundle(agent_dir)
            try:
                done = s_fin.delete_session(
                    session_id='sess-3stage',
                    caller_tenant_id='tenant-3s',
                    caller_principal_id='p-3s',
                    reason='three-stage',
                )
                self.assertEqual(done['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
            finally:
                s_fin.close()

            s_reopen = SqliteAgentStoreBundle(agent_dir)
            try:
                re_view = s_reopen.get_session('sess-3stage')
                self.assertEqual(re_view['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                self.assertNotIn(marker, session_db_path.read_bytes())
                wal_path = Path(str(session_db_path) + '-wal')
                if wal_path.exists():
                    self.assertNotIn(marker, wal_path.read_bytes())
            finally:
                s_reopen.close()

    def test_stage1_budget_reservations_crash_fencing_legacy_upgrade_and_tool_claims(self) -> None:
        """Stage 1 (R01-R04, R09): BP03R1 reservations, lease fencing, legacy DB freeze scope, and atomic tool claims."""
        import concurrent.futures
        import sqlite3
        import time

        from veronica.adapters.store_boundary import AGENT_STORE_FILENAMES

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # 1. Legacy upgrade: pending turn without usage/reservation freezes ONLY affected grant.
            legacy_dir = root / 'legacy-upg'
            legacy_dir.mkdir(parents=True)
            turn_db_path = legacy_dir / AGENT_STORE_FILENAMES[2]
            c_leg = sqlite3.connect(str(turn_db_path))
            c_leg.execute(
                """
                CREATE TABLE agent_turn_log (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    turn_id TEXT NOT NULL UNIQUE,
                    grant_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    work_order_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    response_digest TEXT NOT NULL,
                    usage_entry_digest TEXT NOT NULL,
                    error_code TEXT NOT NULL,
                    receipt_digest TEXT NOT NULL
                )
                """
            )
            c_leg.execute(
                """
                INSERT INTO agent_turn_log (
                    turn_id, grant_id, tenant_id, work_order_id, status,
                    request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                ) VALUES ('wo-leg-turn-0001', 'g-affected', 'tenant-leg', 'wo-leg', 'pending', 'sha256:' || printf('%064d', 1), '', '', '', '')
                """
            )
            c_leg.commit()
            c_leg.close()

            r_leg = GovernedAgentLlmRunner(legacy_dir, 'tenant-leg', DeterministicStubLlmAdapter())
            try:
                r_leg.issue_grant(
                    grant_id='g-affected',
                    principal_id='p-leg',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=100,
                    max_tokens_per_call=30,
                )
                r_leg.issue_grant(
                    grant_id='g-healthy',
                    principal_id='p-leg',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=100,
                    max_tokens_per_call=30,
                )
                rec = r_leg.reconcile_pending_turns()
                self.assertEqual(rec['reconciled_failed'], 1)
                turn_row = r_leg._store.get_turn_record('wo-leg-turn-0001')
                self.assertEqual(turn_row['status'], 'failed')
                self.assertEqual(turn_row['error_code'], 'agent-turn-legacy-usage-unresolved')
                self.assertTrue(r_leg._store.get_grant('g-affected')['budget_frozen'])
                self.assertFalse(r_leg._store.get_grant('g-healthy')['budget_frozen'])
                with self.assertRaisesRegex(PermissionError, 'agent-grant-budget-frozen-pending-reconciliation'):
                    r_leg.execute_turn(
                        caller_tenant_id='tenant-leg',
                        caller_principal_id='p-leg',
                        grant_id='g-affected',
                        work_order_id='wo-leg-next',
                        request=LlmCompletionRequest(
                            model='gpt-4o-mini',
                            messages=(LlmMessage(role='user', content='blocked'),),
                            max_tokens=10,
                        ),
                    )
                # Unaffected sibling grant still works.
                ok_res = r_leg.execute_turn(
                    caller_tenant_id='tenant-leg',
                    caller_principal_id='p-leg',
                    grant_id='g-healthy',
                    work_order_id='wo-leg-ok',
                    request=LlmCompletionRequest(
                        model='gpt-4o-mini',
                        messages=(LlmMessage(role='user', content='healthy'),),
                        max_tokens=10,
                    ),
                )
                self.assertEqual(ok_res['status'], 'completed')
            finally:
                r_leg.close()

            # 2. Crash breakpoints & R01 closure:
            #    (a) Crash between BP01 fail(not_dispatched) and BP03R1 release -> reconciler releases active reservation!
            crash_rel_dir = root / 'crash-release'
            s_rel = SqliteAgentStoreBundle(crash_rel_dir)
            r_rel = GovernedAgentLlmRunner(None, 'tenant-cr', DeterministicStubLlmAdapter(), store=s_rel)
            try:
                r_rel.issue_grant(
                    grant_id='g-cr',
                    principal_id='p-cr',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=50,
                    max_tokens_per_call=20,
                )
                s_rel.record_pending_turn(
                    turn_id='wo-cr-turn-0001',
                    grant_id='g-cr',
                    tenant_id='tenant-cr',
                    work_order_id='wo-cr',
                    request_digest='sha256:' + ('a' * 64),
                    execution_id='exec-cr-1',
                    owner_id='worker-1',
                    owner_epoch=2,
                    lease_expires_at=0.0,
                    dispatch_state='not_dispatched',
                )
                s_rel.reserve_budget_tokens(
                    turn_id='wo-cr-turn-0001',
                    grant_id='g-cr',
                    tenant_id='tenant-cr',
                    execution_id='exec-cr-1',
                    reserved_tokens=20,
                    budget_limit=50,
                )
                s_rel.record_failed_turn(
                    turn_id='wo-cr-turn-0001',
                    grant_id='g-cr',
                    tenant_id='tenant-cr',
                    work_order_id='wo-cr',
                    request_digest='sha256:' + ('a' * 64),
                    error_code='agent-turn-cancelled',
                    receipt_digest='sha256:' + ('b' * 64),
                    expected_execution_id='exec-cr-1',
                    expected_owner_epoch=2,
                    terminal_status='failed',
                )
                self.assertEqual(s_rel.reserved_tokens_for_grant('g-cr'), 20)
                r_rel.reconcile_pending_turns()
                self.assertEqual(s_rel.reserved_tokens_for_grant('g-cr'), 0)
                self.assertEqual(s_rel.get_budget_reservation('wo-cr-turn-0001')['state'], 'released')

                # (b) Crash AFTER dispatch before usage -> unresolved (NOT released); late usage -> single settled!
                s_rel.record_pending_turn(
                    turn_id='wo-cr-turn-0002',
                    grant_id='g-cr',
                    tenant_id='tenant-cr',
                    work_order_id='wo-cr2',
                    request_digest='sha256:' + ('c' * 64),
                    execution_id='exec-cr-2',
                    owner_id='worker-1',
                    owner_epoch=1,
                    lease_expires_at=time.time() + 10.0,
                    dispatch_state='not_dispatched',
                )
                s_rel.reserve_budget_tokens(
                    turn_id='wo-cr-turn-0002',
                    grant_id='g-cr',
                    tenant_id='tenant-cr',
                    execution_id='exec-cr-2',
                    reserved_tokens=15,
                    budget_limit=50,
                )
                s_rel.authorize_turn_dispatch(
                    turn_id='wo-cr-turn-0002',
                    execution_id='exec-cr-2',
                    owner_epoch=1,
                    lease_expires_at=time.time() + 10.0,
                )
                s_rel.release_turn_lease(
                    turn_id='wo-cr-turn-0002',
                    execution_id='exec-cr-2',
                    owner_epoch=1,
                )
                r_rel.reconcile_pending_turns()
                self.assertEqual(s_rel.get_budget_reservation('wo-cr-turn-0002')['state'], 'unresolved')
                self.assertEqual(s_rel.reserved_tokens_for_grant('g-cr'), 15)
                # Disallowed unresolved -> released transition must raise!
                with self.assertRaisesRegex(ValueError, 'agent-budget-invalid-transition:unresolved->released'):
                    s_rel.transition_reservation_state(
                        turn_id='wo-cr-turn-0002',
                        grant_id='g-cr',
                        tenant_id='tenant-cr',
                        target_state='released',
                    )
                # Stale worker attempt after reconciler takeover MUST fail with agent-execution-fenced!
                with self.assertRaisesRegex(ValueError, 'agent-execution-fenced'):
                    s_rel.renew_turn_lease(
                        turn_id='wo-cr-turn-0002',
                        execution_id='exec-cr-2',
                        owner_epoch=1,
                        lease_expires_at=time.time() + 10.0,
                    )
                # Direct late worker settlement without explicit reconciliation opt-in MUST be fenced!
                with self.assertRaisesRegex(ValueError, 'agent-execution-fenced'):
                    s_rel.commit_usage_and_settle_reservation(
                        turn_id='wo-cr-turn-0002',
                        grant_id='g-cr',
                        tenant_id='tenant-cr',
                        work_order_id='wo-cr2',
                        provider_id='stub',
                        model='gpt-4o-mini',
                        prompt_tokens=3,
                        completion_tokens=4,
                        total_tokens=7,
                        response_digest='sha256:' + ('d' * 64),
                        entry_digest='sha256:' + ('e' * 64),
                        execution_id='exec-cr-2',
                        owner_epoch=1,
                    )
                # Explicit reconciler with wrong execution_id/epoch MUST STILL be fenced!
                with self.assertRaisesRegex(ValueError, 'agent-execution-fenced'):
                    s_rel.commit_usage_and_settle_reservation(
                        turn_id='wo-cr-turn-0002',
                        grant_id='g-cr',
                        tenant_id='tenant-cr',
                        work_order_id='wo-cr2',
                        provider_id='stub',
                        model='gpt-4o-mini',
                        prompt_tokens=3,
                        completion_tokens=4,
                        total_tokens=7,
                        response_digest='sha256:' + ('d' * 64),
                        entry_digest='sha256:' + ('e' * 64),
                        execution_id='wrong-exec',
                        owner_epoch=88,
                        allow_unresolved_reconcile=True,
                    )
                # Explicit reconciler settlement with exact reservation identity arrives -> single idempotent settlement (`unresolved -> settled`).
                s_rel.commit_usage_and_settle_reservation(
                    turn_id='wo-cr-turn-0002',
                    grant_id='g-cr',
                    tenant_id='tenant-cr',
                    work_order_id='wo-cr2',
                    provider_id='stub',
                    model='gpt-4o-mini',
                    prompt_tokens=3,
                    completion_tokens=4,
                    total_tokens=7,
                    response_digest='sha256:' + ('d' * 64),
                    entry_digest='sha256:' + ('e' * 64),
                    execution_id='exec-cr-2',
                    owner_epoch=1,
                    allow_unresolved_reconcile=True,
                )
                self.assertEqual(s_rel.get_budget_reservation('wo-cr-turn-0002')['state'], 'settled')
                self.assertEqual(s_rel.reserved_tokens_for_grant('g-cr'), 0)
                self.assertEqual(s_rel.used_tokens_for_grant('g-cr'), 7)
            finally:
                r_rel.close()

            # 3. Active lease protection & concurrent last-budget race (no overspend + reconcile skips active turn).
            race_dir = root / 'race-dir'
            entered = threading.Event()
            release_provider = threading.Event()

            class _SlowRaceProvider:
                def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                    entered.set()
                    release_provider.wait(timeout=5.0)
                    return LlmCompletionResponse(
                        provider_id='slow-race',
                        model=request.model,
                        content='ok',
                        finish_reason='stop',
                        usage=LlmUsageRecord(
                            provider_id='slow-race',
                            model=request.model,
                            prompt_tokens=2,
                            completion_tokens=3,
                            total_tokens=5,
                        ),
                        response_digest='sha256:' + ('1' * 64),
                    )

            r_race = GovernedAgentLlmRunner(race_dir, 'tenant-race', _SlowRaceProvider(), lease_ttl_seconds=10.0)
            try:
                r_race.issue_grant(
                    grant_id='g-race',
                    principal_id='p-race',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=12,
                    max_tokens_per_call=6,
                )
                req_r = LlmCompletionRequest(
                    model='gpt-4o-mini',
                    messages=(LlmMessage(role='user', content='hi'),),
                    max_tokens=6,
                )
                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                    fut1 = pool.submit(
                        r_race.execute_turn,
                        caller_tenant_id='tenant-race',
                        caller_principal_id='p-race',
                        grant_id='g-race',
                        work_order_id='wo-race-1',
                        request=req_r,
                    )
                    self.assertTrue(entered.wait(timeout=3.0))
                    # Active lease must NOT be aborted by reconcile_pending_turns() or export_audit_snapshot().
                    self.assertEqual(r_race.reconcile_pending_turns()['reconciled_total'], 0)
                    # Second concurrent turn competing for remaining budget must see active reservation & fail budget check!
                    with self.assertRaisesRegex(PermissionError, 'agent-budget-exceeded'):
                        r_race.execute_turn(
                            caller_tenant_id='tenant-race',
                            caller_principal_id='p-race',
                            grant_id='g-race',
                            work_order_id='wo-race-2',
                            request=req_r,
                        )
                    release_provider.set()
                    res1 = fut1.result(timeout=5.0)
                    self.assertEqual(res1['status'], 'completed')

                # 4. Atomic tool-call claim prevents duplicate execution on same (tenant, turn, call_id).
                c1 = r_race._store.claim_tool_call_execution(
                    tenant_id='tenant-race',
                    turn_id='wo-tc-turn-1',
                    tool_call_id='tc-1',
                    tool_name='transform.echo',
                    args_digest='sha256:' + ('f' * 64),
                    execution_id='exec-a',
                )
                self.assertTrue(c1['claimed'])
                c2 = r_race._store.claim_tool_call_execution(
                    tenant_id='tenant-race',
                    turn_id='wo-tc-turn-1',
                    tool_call_id='tc-1',
                    tool_name='transform.echo',
                    args_digest='sha256:' + ('f' * 64),
                    execution_id='exec-b',
                )
                self.assertFalse(c2['claimed'])
                self.assertEqual(c2['status'], 'claimed')
            finally:
                release_provider.set()
                r_race.close()

    def test_stage2_branching_session_tree_cas_migration_and_bp03r2_v2_erasure(self) -> None:
        """Stage 2 (R05, R06): tree branching, incomplete tool-call reject, CAS conflict, legacy matrix, and v2 erasure."""
        import concurrent.futures
        import sqlite3

        from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME, compute_session_tombstone_digest

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)

            # 1. Legacy migration matrix: active session migrated, v1 verified kept v1, deleted residual & orphan purged.
            mig_dir = root / 'tree-mig'
            mig_dir.mkdir(parents=True)
            sdb_path = mig_dir / AGENT_SESSION_STORE_FILENAME
            c_mig = sqlite3.connect(str(sdb_path))
            c_mig.execute(
                """
                CREATE TABLE agent_sessions (
                    session_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    system_prompt TEXT NOT NULL,
                    erased_message_count INTEGER NOT NULL DEFAULT 0,
                    deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                    deleted_reason TEXT NOT NULL DEFAULT '',
                    tombstone_digest TEXT NOT NULL DEFAULT '',
                    erasure_checkpoint_verified INTEGER NOT NULL DEFAULT 0,
                    erasure_proof_version INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            c_mig.execute(
                """
                CREATE TABLE agent_session_messages (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            c_mig.execute(
                "INSERT INTO agent_sessions VALUES ('s-act', 't-m', 'p-m', 'g-m', 'active', 'SYS_KEEP', 0, '', '', '', 0, 0)"
            )
            c_mig.execute("INSERT INTO agent_session_messages VALUES (1, 's-act', 'user', 'hi-1', '', '[]')")
            c_mig.execute("INSERT INTO agent_session_messages VALUES (2, 's-act', 'assistant', 'ans-1', '', '[]')")
            v1_tomb = compute_session_tombstone_digest(
                tenant_id='t-m',
                session_id='s-v1',
                owner_principal_id='p-m',
                grant_id='g-m',
                erased_message_count=1,
                deleted_by_principal_id='p-m',
                deleted_reason='old',
            )
            c_mig.execute(
                "INSERT INTO agent_sessions VALUES ('s-v1', 't-m', 'p-m', 'g-m', 'deleted', '', 1, 'p-m', 'old', ?, 1, 1)",
                (v1_tomb,),
            )
            c_mig.execute(
                "INSERT INTO agent_sessions VALUES ('s-del-res', 't-m', 'p-m', 'g-m', 'deleted', 'LEAK', 1, 'p-m', 'old', 'sha256:' || printf('%064d', 2), 1, 1)"
            )
            c_mig.execute("INSERT INTO agent_session_messages VALUES (3, 's-del-res', 'user', 'RESIDUAL_SECRET', '', '[]')")
            c_mig.execute("INSERT INTO agent_session_messages VALUES (4, 's-orphan', 'user', 'ORPHAN_SECRET', '', '[]')")
            c_mig.commit()
            c_mig.close()

            st_mig = SqliteAgentStoreBundle(mig_dir)
            try:
                tree_act = st_mig.get_session_tree(
                    session_id='s-act',
                    caller_tenant_id='t-m',
                    caller_principal_id='p-m',
                )
                self.assertEqual(len(tree_act['active_path']), 2)
                self.assertEqual(tree_act['active_leaf_id'], 's-act:legacy:2')
                # Verified v1 row stays v1 (`erasure_proof_version=1`, NOT auto-promoted to 2).
                v1_row = st_mig._session_db.execute(
                    'SELECT erasure_checkpoint_verified, erasure_proof_version FROM agent_sessions WHERE session_id = ?',
                    ('s-v1',),
                ).fetchone()
                self.assertEqual((int(v1_row[0]), int(v1_row[1])), (1, 1))
                # Residual deleted session had residual wiped and reset to pending until re-verified.
                res_view = st_mig.get_session('s-del-res')
                self.assertEqual(res_view['erasure_guarantee'], 'sqlite-logical-delete-checkpoint-pending')
                self.assertEqual(st_mig.list_session_messages('s-del-res'), [])
                # Orphan messages were never migrated into active entries.
                orphan_cnt = st_mig._session_db.execute(
                    "SELECT COUNT(*) FROM agent_session_messages WHERE session_id = 's-orphan'"
                ).fetchone()[0]
                self.assertEqual(int(orphan_cnt), 0)
            finally:
                st_mig.close()

            # 2. Branching, unclosed tool_calls block, CAS conflict mid-turn, and v2 full-tree raw erasure.
            tree_dir = root / 'tree-cas'
            entered_turn = threading.Event()
            release_turn = threading.Event()

            class _PausableProvider:
                def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
                    if any(m.content == 'slow-turn' for m in request.messages):
                        entered_turn.set()
                        release_turn.wait(timeout=5.0)
                    return LlmCompletionResponse(
                        provider_id='tree-prov',
                        model=request.model,
                        content='branch-reply',
                        finish_reason='stop',
                        usage=LlmUsageRecord(
                            provider_id='tree-prov',
                            model=request.model,
                            prompt_tokens=2,
                            completion_tokens=3,
                            total_tokens=5,
                        ),
                        response_digest='sha256:' + ('2' * 64),
                    )

            runner = GovernedAgentLlmRunner(tree_dir, 't-tree', _PausableProvider())
            try:
                runner.issue_grant(
                    grant_id='g-tree',
                    principal_id='p-tree',
                    allowed_models=['gpt-4o-mini'],
                    budget_token_limit=200,
                    max_tokens_per_call=30,
                )
                runner.create_session(
                    caller_tenant_id='t-tree',
                    caller_principal_id='p-tree',
                    session_id='sess-tree',
                    grant_id='g-tree',
                    system_prompt='TREE_SYS',
                )
                t1 = runner.execute_session_turn(
                    caller_tenant_id='t-tree',
                    caller_principal_id='p-tree',
                    session_id='sess-tree',
                    work_order_id='wo-t1',
                    model='gpt-4o-mini',
                    user_message='root-question',
                    max_tokens=10,
                )
                first_leaf = t1['active_leaf_id']

                # Add an open assistant tool_call entry and confirm switching onto it is rejected.
                cas_open = runner._store.append_session_entries_cas(
                    session_id='sess-tree',
                    tenant_id='t-tree',
                    expected_version=t1['version'],
                    expected_active_leaf_id=first_leaf,
                    entries=[{
                        'role': 'assistant',
                        'content': '',
                        'tool_calls': [{'call_id': 'tc-open', 'name': 'transform.echo', 'arguments_json': '{}'}],
                        'reasoning_content': 'SECRET_REASONING_MARKER',
                    }],
                )
                open_tc_leaf = cas_open['active_leaf_id']
                with self.assertRaisesRegex(ValueError, 'agent-session-incomplete-tool-call-branch'):
                    runner.branch_session(
                        caller_tenant_id='t-tree',
                        caller_principal_id='p-tree',
                        session_id='sess-tree',
                        target_entry_id=open_tc_leaf,
                    )
                # Close the tool call cleanly, then switch back to `first_leaf` to fork a sibling branch.
                cas_closed = runner._store.append_session_entries_cas(
                    session_id='sess-tree',
                    tenant_id='t-tree',
                    expected_version=cas_open['version'],
                    expected_active_leaf_id=open_tc_leaf,
                    entries=[{'role': 'tool', 'content': '{"ok":true}', 'tool_call_id': 'tc-open'}],
                )
                self.assertEqual(cas_closed['active_path_count'], 4)
                branched = runner.branch_session(
                    caller_tenant_id='t-tree',
                    caller_principal_id='p-tree',
                    session_id='sess-tree',
                    target_entry_id=first_leaf,
                    expected_version=cas_closed['version'],
                )
                self.assertEqual(branched['active_leaf_id'], first_leaf)
                self.assertEqual(len(runner._store.list_session_messages('sess-tree')), 2)

                # Active turn slot blocks concurrent branch_session mid-flight (zero side-effect races),
                # while explicit stale CAS version at append_session_entries_cas still rejects cleanly!
                used_before_slow = runner._store.used_tokens_for_grant('g-tree')
                stale_ver = int(cas_closed['version']) - 1
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    fut = pool.submit(
                        runner.execute_session_turn,
                        caller_tenant_id='t-tree',
                        caller_principal_id='p-tree',
                        session_id='sess-tree',
                        work_order_id='wo-slow',
                        model='gpt-4o-mini',
                        user_message='slow-turn',
                        max_tokens=10,
                    )
                    self.assertTrue(entered_turn.wait(timeout=3.0))
                    with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                        runner.branch_session(
                            caller_tenant_id='t-tree',
                            caller_principal_id='p-tree',
                            session_id='sess-tree',
                            target_entry_id=cas_closed['active_leaf_id'],
                        )
                    release_turn.set()
                    slow_res = fut.result(timeout=5.0)
                self.assertGreater(runner._store.used_tokens_for_grant('g-tree'), used_before_slow)
                with self.assertRaisesRegex(ValueError, 'agent-session-cas-conflict'):
                    runner._store.append_session_entries_cas(
                        session_id='sess-tree',
                        tenant_id='t-tree',
                        expected_version=stale_ver,
                        expected_active_leaf_id=first_leaf,
                        entries=[{'role': 'user', 'content': 'stale-write', 'turn_id': slow_res['turn_id']}],
                    )

                # Non-reasoning get_session_tree hides reasoning_content; delete_session erases ALL branches + reasoning_content!
                tree_pub = runner.get_session_tree(
                    caller_tenant_id='t-tree',
                    caller_principal_id='p-tree',
                    session_id='sess-tree',
                )
                self.assertGreaterEqual(len(tree_pub['entries']), 4)
                for e in tree_pub['entries']:
                    self.assertNotIn('reasoning_content', e)

                deleted = runner.delete_session(
                    caller_tenant_id='t-tree',
                    caller_principal_id='p-tree',
                    session_id='sess-tree',
                    reason='tree-v2-wipe',
                )
                self.assertEqual(deleted['erasure_proof_version'], 2)
                self.assertEqual(deleted['erasure_guarantee'], 'sqlite-secure-delete-and-wal-checkpoint')
                self.assertEqual(deleted['erased_entry_count'], 6)
                db_bytes = (tree_dir / AGENT_SESSION_STORE_FILENAME).read_bytes()
                self.assertNotIn(b'SECRET_REASONING_MARKER', db_bytes)
                self.assertNotIn(b'root-question', db_bytes)
                self.assertNotIn(b'TREE_SYS', db_bytes)
            finally:
                release_turn.set()
                runner.close()


if __name__ == '__main__':
    unittest.main()
