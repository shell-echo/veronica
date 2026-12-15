"""Integration tests for CT718 zero-CDN Governed Agent & Operator Workbench UI."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import threading
import unittest
from urllib import error as urlerror, request as urlrequest

from veronica.adapters.http_boundary import MultiTenantAsgiAdapter
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.multi_process_topology import InterserviceAuthVerifier
from veronica.tenant_runtime import MultiTenantPlatformRuntime, _make_multitenant_handler, build_openapi_schema
from veronica.workbench_ui import (
    WORKBENCH_CONTENT_TYPE,
    WORKBENCH_CSP,
    WORKBENCH_SECURITY_HEADERS,
    render_workbench_html,
)


async def _asgi_raw_call(app: MultiTenantAsgiAdapter, method: str, path: str) -> tuple:
    status_holder = {'status': 0, 'headers': {}}
    chunks = []

    async def receive() -> dict:
        return {'type': 'http.request', 'body': b'', 'more_body': False}

    async def send(msg: dict) -> None:
        if msg['type'] == 'http.response.start':
            status_holder['status'] = int(msg['status'])
            status_holder['headers'] = {
                k.decode('latin-1').lower(): v.decode('latin-1')
                for k, v in msg.get('headers', [])
            }
        elif msg['type'] == 'http.response.body':
            chunks.append(msg.get('body', b''))

    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'method': method,
        'path': path,
        'query_string': b'',
        'headers': [],
    }
    await app(scope, receive, send)
    return status_holder['status'], status_holder['headers'], b''.join(chunks)


class TestGovernedWorkbenchUi(unittest.TestCase):
    def test_static_html_security_zero_cdn_zero_storage_and_no_xss_sinks(self) -> None:
        html = render_workbench_html()
        self.assertTrue(html.startswith('<!DOCTYPE html>'))
        # Zero external CDN or remote URLs anywhere in HTML/CSS/JS
        self.assertIsNone(re.search(r'https?://', html, flags=re.IGNORECASE))
        self.assertNotIn('//cdn', html.lower())
        # Zero persistent client-side storage of secrets or caller data
        for forbidden_storage in ('localStorage', 'sessionStorage', 'document.cookie', 'indexedDB'):
            self.assertNotIn(forbidden_storage, html)
        # Zero unsafe DOM HTML-injection or dynamic eval sinks
        for forbidden_sink in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function'):
            self.assertNotIn(forbidden_sink, html)
        # Honest maturity disclosure & core governed API hooks present
        for expected in (
            'formal_contract_gate_passed',
            '/health',
            '/ready',
            '/openapi.json',
            '/rbac/whoami',
            '/modules',
            '/agent/grants',
            '/agent/sessions',
            '/agent/audit',
            '/modules/audit',
            'workspace_search_module',
            'json_policy_eval_module',
            "r.data.status === 'ready'",
            'total_tokens_used_in_loop',
            'refusing to send unsigned request',
            'go run . verify-agent-audit',
            'm.tool_call_id',
        ):
            self.assertIn(expected, html)
        self.assertNotIn('--snapshot', html)

    def test_stdlib_http_and_asgi_parity_security_headers_and_auth_boundary(self) -> None:
        expected_body = render_workbench_html().encode('utf-8')
        secret = 'ct718-workbench-hmac-secret-0123456789abcdef'

        with TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp) / 'rt')
            hmac_verifier = InterserviceAuthVerifier(secret)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=hmac_verifier),
            )
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                # 1. Stdlib HTTP GET /ui and /ui/ succeed with strict security headers even when HMAC is enabled
                for path in ('/ui', '/ui/'):
                    with urlrequest.urlopen(f'http://127.0.0.1:{port}{path}', timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        self.assertEqual(resp.headers.get('Content-Type'), WORKBENCH_CONTENT_TYPE)
                        self.assertEqual(resp.headers.get('Content-Security-Policy'), WORKBENCH_CSP)
                        self.assertEqual(resp.headers.get('X-Content-Type-Options'), 'nosniff')
                        self.assertEqual(resp.headers.get('X-Frame-Options'), 'DENY')
                        self.assertEqual(resp.headers.get('Referrer-Policy'), 'no-referrer')
                        self.assertEqual(resp.headers.get('Cache-Control'), 'no-store')
                        self.assertEqual(resp.read(), expected_body)

                # 2. Protected tenant API still strictly rejects unauthenticated requests (401)
                with self.assertRaises(urlerror.HTTPError) as ctx_401:
                    urlrequest.urlopen(f'http://127.0.0.1:{port}/v1/tenants/t1/agent/sessions', timeout=5)
                self.assertEqual(ctx_401.exception.code, 401)
                ctx_401.exception.close()

                # 3. Non-GET methods on /ui are rejected (401 on HMAC-protected POST, 405 on DELETE)
                req_post = urlrequest.Request(f'http://127.0.0.1:{port}/ui', data=b'{}', method='POST')
                with self.assertRaises(urlerror.HTTPError) as ctx_post:
                    urlrequest.urlopen(req_post, timeout=5)
                self.assertEqual(ctx_post.exception.code, 401)
                ctx_post.exception.close()

                req_del = urlrequest.Request(f'http://127.0.0.1:{port}/ui', method='DELETE')
                with self.assertRaises(urlerror.HTTPError) as ctx_del:
                    urlrequest.urlopen(req_del, timeout=5)
                self.assertEqual(ctx_del.exception.code, 405)
                ctx_del.exception.close()

                # 4. ASGI 3.0 adapter serves byte-identical HTML & identical security headers
                asgi_app = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(hmac_verifier))
                for path in ('/ui', '/ui/'):
                    st, hdrs, body = asyncio.run(_asgi_raw_call(asgi_app, 'GET', path))
                    self.assertEqual(st, 200)
                    self.assertEqual(hdrs.get('content-type'), WORKBENCH_CONTENT_TYPE)
                    for hk, hv in WORKBENCH_SECURITY_HEADERS:
                        self.assertEqual(hdrs.get(hk), hv)
                    self.assertEqual(body, expected_body)

                st_del, _, _ = asyncio.run(_asgi_raw_call(asgi_app, 'DELETE', '/ui'))
                self.assertEqual(st_del, 405)
                st_post, _, _ = asyncio.run(_asgi_raw_call(asgi_app, 'POST', '/ui'))
                self.assertEqual(st_post, 401)
                asgi_open = MultiTenantAsgiAdapter(rt)
                st_post_open, _, _ = asyncio.run(_asgi_raw_call(asgi_open, 'POST', '/ui'))
                self.assertEqual(st_post_open, 404)

                # 5. OpenAPI 3.1.0 includes /ui (22 paths) with honest maturity flags intact
                oa = build_openapi_schema()
                self.assertIn('/ui', oa['paths'])
                self.assertEqual(len(oa['paths']), 22)
                self.assertFalse(oa['x-veronica-maturity']['formal_contract_gate_passed'])
                self.assertEqual(oa['x-veronica-maturity']['original_parents_open'], 8600)
                self.assertEqual(oa['x-veronica-maturity']['r36_49_formal_status'], 'not_executed')
            finally:
                server.shutdown()
                server.server_close()
                t.join(timeout=5)
                rt.close()


if __name__ == '__main__':
    unittest.main()
