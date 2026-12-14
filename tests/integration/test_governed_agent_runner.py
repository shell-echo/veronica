"""Integration tests for CT677 GovernedAgentLlmRunner over 3 independent SQLite stores."""

from __future__ import annotations

import copy
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest

from veronica.adapters import (
    DeterministicStubLlmAdapter,
    LlmCompletionRequest,
    LlmMessage,
    LlmProviderError,
    OpenAICompatibleHttpAdapter,
)
from veronica.governed_agent_runner import (
    GovernedAgentLlmRunner,
    verify_agent_audit_snapshot,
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


if __name__ == '__main__':
    unittest.main()
