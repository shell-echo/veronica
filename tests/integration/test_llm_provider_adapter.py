"""Integration tests for CT676 framework-free LlmProviderPort and OpenAI-compatible HTTP Adapter."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import unittest

from veronica.adapters import (
    DeterministicStubLlmAdapter,
    LlmCompletionRequest,
    LlmMessage,
    LlmProviderError,
    LlmProviderPort,
    OpenAICompatibleHttpAdapter,
)


class _MockOpenAIServer:
    def __init__(self, handler_fn) -> None:
        self._handler_fn = handler_fn
        self.received_requests = []

        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get('Content-Length', '0'))
                raw = self.rfile.read(length) if length > 0 else b''
                outer.received_requests.append({
                    'path': self.path,
                    'auth': self.headers.get('Authorization'),
                    'body': json.loads(raw.decode('utf-8')) if raw else {},
                })
                status, headers, body = outer._handler_fn(self.path, raw)
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = HTTPServer(('127.0.0.1', 0), _Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> '_MockOpenAIServer':
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5.0)


class TestLlmProviderAdapter(unittest.TestCase):
    def test_length_discards_invalid_batch_only_for_partial_responses(self):
        def handler(path, raw):
            msg = {'content': 'fragment', 'tool_calls': [
                {'id': 'c1', 'function': {'name': 'write', 'arguments': '{}'}},
                {'id': 'c2', 'function': {'name': 'write', 'arguments': '{"x":'}},
            ]}
            return 200, {}, json.dumps({'choices': [{'message': msg, 'finish_reason': reason}],
                'usage': {'prompt_tokens': 2, 'completion_tokens': 5, 'total_tokens': 7}}).encode()

        with _MockOpenAIServer(handler) as srv:
            adapter = OpenAICompatibleHttpAdapter(base_url=f'http://127.0.0.1:{srv.port}/v1', api_key='test')
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='go'),))
            reason = 'length'
            res = adapter.complete(req)
            self.assertEqual((res.content, res.tool_calls, res.usage.total_tokens), ('fragment', (), 7))
            reason = 'tool_calls'
            with self.assertRaisesRegex(LlmProviderError, 'invalid-tool-calls'):
                adapter.complete(req)

    def test_stream_overflow_drains_to_length_or_rejects_normal_completion(self):
        def handler(path, raw):
            events = [{'choices': [{'index': 0, 'delta': {'content': 'fragment'}}]}]
            for n in range(34):
                call = {'index': 0, 'id': 'c', 'function': {'name': 'write', 'arguments': 'a' * 8000}}
                events.append({'choices': [{'index': 0, 'delta': {'tool_calls': [call]}}]})
            events.append({'choices': [{'index': 0, 'delta': {}, 'finish_reason': reason}],
                           'usage': {'prompt_tokens': 2, 'completion_tokens': 5, 'total_tokens': 7}})
            body = ''.join('data: ' + json.dumps(e) + '\n\n' for e in events) + 'data: [DONE]\n\n'
            return 200, {'Content-Type': 'text/event-stream'}, body.encode()

        with _MockOpenAIServer(handler) as srv:
            adapter = OpenAICompatibleHttpAdapter(base_url=f'http://127.0.0.1:{srv.port}/v1', api_key='test')
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='go'),))
            reason = 'length'
            end = list(adapter.stream(req))[-1]
            self.assertEqual((end.finish_reason, end.tool_calls, end.usage.total_tokens), ('length', (), 7))
            reason = 'tool_calls'
            with self.assertRaisesRegex(LlmProviderError, 'args-too-large'):
                list(adapter.stream(req))

    def test_deterministic_stub_adapter_and_port_compliance(self) -> None:
        stub = DeterministicStubLlmAdapter(provider_id='stub-v1')
        self.assertIsInstance(stub, LlmProviderPort)
        req = LlmCompletionRequest(
            model='veronica-test-model',
            messages=(
                LlmMessage(role='system', content='You are Veronica.'),
                LlmMessage(role='user', content='summarize audit status'),
            ),
            max_tokens=128,
            temperature=0.0,
            tenant_id='tenant-alpha',
            work_order_id='wo-1',
        )
        r1 = stub.complete(req)
        r2 = stub.complete(req)
        self.assertEqual(r1.response_digest, r2.response_digest)
        self.assertEqual(r1.usage.total_tokens, r1.usage.prompt_tokens + r1.usage.completion_tokens)
        self.assertIn('summarize audit status', r1.content)

    def test_openai_compatible_http_adapter_wire_protocol_and_usage_normalization(self) -> None:
        secret_key = 'sk-veronica-super-secret-never-leak-9999'

        def _ok_handler(path, raw):
            resp = {
                'id': 'chatcmpl-test-1',
                'model': 'gpt-4o-mini',
                'choices': [
                    {
                        'index': 0,
                        'message': {'role': 'assistant', 'content': 'All 17 owner stores healthy.'},
                        'finish_reason': 'stop',
                    }
                ],
                'usage': {'prompt_tokens': 14, 'completion_tokens': 6, 'total_tokens': 20},
            }
            return 200, {'Content-Type': 'application/json'}, json.dumps(resp).encode('utf-8')

        with _MockOpenAIServer(_ok_handler) as srv:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv.port}/v1',
                api_key=secret_key,
                provider_id='openai-loopback',
            )
            self.assertIsInstance(adapter, LlmProviderPort)
            self.assertNotIn(secret_key, repr(adapter))

            req = LlmCompletionRequest(
                model='gpt-4o-mini',
                messages=(LlmMessage(role='user', content='check health'),),
                max_tokens=64,
                temperature=0.2,
            )
            res = adapter.complete(req)
            self.assertEqual(res.content, 'All 17 owner stores healthy.')
            self.assertEqual(res.finish_reason, 'stop')
            self.assertEqual(res.provider_id, 'openai-loopback')
            self.assertEqual(res.usage.prompt_tokens, 14)
            self.assertEqual(res.usage.completion_tokens, 6)
            self.assertEqual(res.usage.total_tokens, 20)
            self.assertNotIn(secret_key, json.dumps(res.to_dict()))
            self.assertEqual(len(srv.received_requests), 1)
            self.assertEqual(srv.received_requests[0]['path'], '/v1/chat/completions')
            self.assertEqual(srv.received_requests[0]['auth'], f'Bearer {secret_key}')

    def test_security_guards_cleartext_http_redirects_oversized_and_error_secret_redaction(self) -> None:
        secret_key = 'sk-never-appear-in-error-123456'

        # Non-loopback cleartext HTTP must fail closed.
        with self.assertRaisesRegex(ValueError, 'llm-provider-cleartext-http-rejected'):
            OpenAICompatibleHttpAdapter(base_url='http://api.example.com/v1', api_key=secret_key)

        # HTTP 429 error must fail closed without leaking api_key.
        def _err_429(path, raw):
            return 429, {'Content-Type': 'application/json'}, b'{"error": "rate_limited"}'

        with _MockOpenAIServer(_err_429) as srv:
            adapter = OpenAICompatibleHttpAdapter(base_url=f'http://127.0.0.1:{srv.port}/v1', api_key=secret_key)
            req = LlmCompletionRequest(model='gpt-4o-mini', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaises(LlmProviderError) as ctx:
                adapter.complete(req)
            self.assertIn('llm-provider-http-error:429', str(ctx.exception))
            self.assertNotIn(secret_key, str(ctx.exception))

        # HTTP 302 redirect must be denied to prevent Bearer token forwarding.
        def _redir(path, raw):
            return 302, {'Location': 'https://evil.example.com/steal'}, b''

        with _MockOpenAIServer(_redir) as srv:
            adapter = OpenAICompatibleHttpAdapter(base_url=f'http://127.0.0.1:{srv.port}/v1', api_key=secret_key)
            req = LlmCompletionRequest(model='gpt-4o-mini', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-redirect-rejected:302'):
                adapter.complete(req)

        # Oversized response must fail closed.
        def _huge(path, raw):
            return 200, {'Content-Type': 'application/json'}, b'x' * 512

        with _MockOpenAIServer(_huge) as srv:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv.port}/v1',
                api_key=secret_key,
                max_response_bytes=128,
            )
            req = LlmCompletionRequest(model='gpt-4o-mini', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-response-too-large'):
                adapter.complete(req)

        # Missing usage block must fail closed.
        def _no_usage(path, raw):
            body = json.dumps({'choices': [{'message': {'role': 'assistant', 'content': 'ok'}}]}).encode('utf-8')
            return 200, {'Content-Type': 'application/json'}, body

        with _MockOpenAIServer(_no_usage) as srv:
            adapter = OpenAICompatibleHttpAdapter(base_url=f'http://127.0.0.1:{srv.port}/v1', api_key=secret_key)
            req = LlmCompletionRequest(model='gpt-4o-mini', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-missing-usage'):
                adapter.complete(req)


if __name__ == '__main__':
    unittest.main()
