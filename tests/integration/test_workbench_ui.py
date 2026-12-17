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
            'openAiConnectSnippet',
            'mcpConnectSnippet',
            '/openai/v1/models',
            '/mcp',
            'probeOpenAiBtn',
            'probeMcpBtn',
            'streamTurnChk',
            'stopTurnBtn',
            'AbortController',
            'branchSelect',
            'switchBranchBtn',
            'veronica-hmac-req-v2',
        ):
            self.assertIn(expected, html)
        self.assertNotIn('--snapshot', html)
        # Ensure renderConnectSnippets never reads #hmacInput
        m_fn = re.search(r'function renderConnectSnippets\(\).*?^\s{6}\}', html, re.S | re.M)
        self.assertIsNotNone(m_fn)
        self.assertNotIn('hmacInput', m_fn.group(0))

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
                        self.assertNotIn('unsafe-inline', WORKBENCH_CSP)
                        self.assertIn("'sha256-", WORKBENCH_CSP)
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

                # 5. OpenAPI 3.1.0 includes /ui with honest maturity flags intact
                oa = build_openapi_schema()
                self.assertIn('/ui', oa['paths'])
                self.assertGreaterEqual(len(oa['paths']), 22)
                self.assertFalse(oa['x-veronica-maturity']['formal_contract_gate_passed'])
                self.assertEqual(oa['x-veronica-maturity']['original_parents_open'], 8600)
                self.assertEqual(oa['x-veronica-maturity']['r36_49_formal_status'], 'not_executed')
            finally:
                server.shutdown()
                server.server_close()
                t.join(timeout=5)
                rt.close()

    def test_ct722_demo_workbench_cli_init_idempotency_guards_and_live_serve(self) -> None:
        import os
        import signal
        import socket
        import subprocess
        import sys
        import time

        repo_src = str(Path(__file__).resolve().parents[2] / 'src')
        env = dict(os.environ)
        env['PYTHONPATH'] = repo_src
        env.pop('VERONICA_WORKSPACE_SEARCH_ROOT', None)

        with TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            work = tmp_root / 'wb_demo'
            sym_work = tmp_root / 'sym_wb'
            sym_work.symlink_to(tmp_root)

            # 1. Symlink and broad-root work-dir rejected fail-closed
            for bad_dir, exp_err in (
                (str(sym_work), 'demo-workbench-work-dir-symlink-rejected'),
                ('/', 'demo-workbench-work-dir-too-broad'),
                (str(Path.home()), 'demo-workbench-work-dir-too-broad'),
            ):
                p_bad = subprocess.run(
                    [sys.executable, '-B', '-m', 'veronica.cli', 'demo-workbench', '--work-dir', bad_dir, '--print-config-only'],
                    capture_output=True, text=True, env=env, timeout=45, check=False,
                )
                self.assertNotEqual(p_bad.returncode, 0)
                self.assertIn(exp_err, p_bad.stderr)

            # 1b. P2-1 & P2-2 regressions: dangling symlink README_SANDBOX.txt & invalid/empty/IPv6 --host
            dang_work = tmp_root / 'dang_wb'
            (dang_work / 'sandbox').mkdir(parents=True)
            ext_target = tmp_root / 'outside_never_create.txt'
            (dang_work / 'sandbox' / 'README_SANDBOX.txt').symlink_to(ext_target)
            p_dang = subprocess.run(
                [sys.executable, '-B', '-m', 'veronica.cli', 'demo-workbench', '--work-dir', str(dang_work), '--print-config-only'],
                capture_output=True, text=True, env=env, timeout=45, check=False,
            )
            self.assertNotEqual(p_dang.returncode, 0)
            self.assertIn('demo-workbench-work-dir-symlink-rejected', p_dang.stderr)
            self.assertFalse(ext_target.exists())

            for bad_host in ('', '   ', '::1', '127.0.0.1/evil'):
                p_bh = subprocess.run(
                    [sys.executable, '-B', '-m', 'veronica.cli', 'demo-workbench', '--work-dir', str(work), '--host', bad_host, '--print-config-only'],
                    capture_output=True, text=True, env=env, timeout=45, check=False,
                )
                self.assertNotEqual(p_bh.returncode, 0)
                self.assertIn('demo-workbench-invalid-host', p_bh.stderr)

            # 2. --print-config-only initializes sandbox/modules/grant and is idempotent on repeat run
            cmd_cfg = [
                sys.executable, '-B', '-m', 'veronica.cli', 'demo-workbench',
                '--work-dir', str(work),
                '--port', '18722',
                '--print-config-only',
            ]
            p1 = subprocess.run(cmd_cfg, capture_output=True, text=True, env=env, timeout=45, check=False)
            self.assertEqual(p1.returncode, 0, msg=p1.stderr)
            cfg1 = json.loads(p1.stdout)
            self.assertEqual(cfg1['format'], 'veronica-demo-workbench-config-v1')
            self.assertEqual(cfg1['workbench_url'], 'http://127.0.0.1:18722/ui')
            self.assertFalse(cfg1['maturity']['formal_contract_gate_passed'])
            self.assertTrue((Path(cfg1['sandbox_root']) / 'README_SANDBOX.txt').is_file())

            p2 = subprocess.run(cmd_cfg, capture_output=True, text=True, env=env, timeout=45, check=False)
            self.assertEqual(p2.returncode, 0, msg=p2.stderr)
            self.assertEqual(json.loads(p2.stdout)['workbench_url'], cfg1['workbench_url'])

            # 3. Live serve smoke on free port: GET /ui + GET /openai/v1/models + POST /mcp + clean SIGTERM
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', 0))
                free_port = s.getsockname()[1]

            proc = subprocess.Popen(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'demo-workbench',
                    '--work-dir', str(work),
                    '--host', '127.0.0.1',
                    '--port', str(free_port),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
            )
            try:
                base = f'http://127.0.0.1:{free_port}'
                ready = False
                deadline = time.monotonic() + 30.0
                while time.monotonic() < deadline:
                    if proc.poll() is not None:
                        break
                    try:
                        with urlrequest.urlopen(f'{base}/ready', timeout=1) as resp:
                            if resp.status == 200:
                                ready = True
                                break
                    except Exception:
                        time.sleep(0.1)
                self.assertTrue(ready, 'demo-workbench failed to become ready')

                with urlrequest.urlopen(f'{base}/ui', timeout=5) as resp_ui:
                    self.assertEqual(resp_ui.status, 200)
                    self.assertIn(b'Connect External Clients', resp_ui.read())

                caller_hdrs = {
                    'X-Veronica-Tenant-Id': 'tenant-demo',
                    'X-Veronica-Principal-Id': 'principal-demo',
                }
                req_m = urlrequest.Request(f'{base}/v1/tenants/tenant-demo/openai/v1/models', headers=caller_hdrs)
                with urlrequest.urlopen(req_m, timeout=5) as resp_m:
                    models_data = json.loads(resp_m.read().decode('utf-8'))
                    self.assertEqual([x['id'] for x in models_data['data']], ['deepseek-chat', 'gpt-4o-mini'])

                mcp_body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}).encode('utf-8')
                req_mcp = urlrequest.Request(
                    f'{base}/v1/tenants/tenant-demo/mcp',
                    data=mcp_body,
                    headers={**caller_hdrs, 'Content-Type': 'application/json'},
                    method='POST',
                )
                with urlrequest.urlopen(req_mcp, timeout=5) as resp_mcp:
                    mcp_data = json.loads(resp_mcp.read().decode('utf-8'))
                    tool_names = [x['name'] for x in mcp_data['result']['tools']]
                    self.assertEqual(
                        tool_names,
                        ['echo_governed_module', 'json_policy_eval_module', 'workspace_search_module'],
                    )
            finally:
                if proc.poll() is None:
                    proc.send_signal(signal.SIGTERM)
                out_b, err_b = proc.communicate(timeout=20)
            self.assertEqual(proc.returncode, 0, msg=err_b.decode('utf-8', errors='replace'))
            self.assertIn('veronica-demo-workbench-config-v1', out_b.decode('utf-8', errors='replace'))

            # 4. P3-1/P3-3 regression: fail closed on repeat run if starter grant or starter module was revoked
            rt_rev = MultiTenantPlatformRuntime(work / 'data')
            try:
                rt_rev.revoke_agent_grant('tenant-demo', 'principal-demo', 'tenant-demo', 'grant-ui-1')
            finally:
                rt_rev.close()
            p_grev = subprocess.run(cmd_cfg, capture_output=True, text=True, env=env, timeout=45, check=False)
            self.assertNotEqual(p_grev.returncode, 0)
            self.assertIn('demo-workbench-grant-not-active', p_grev.stderr)

            rt_rev2 = MultiTenantPlatformRuntime(work / 'data')
            try:
                rt_rev2.revoke_module('tenant-demo', 'principal-demo', 'tenant-demo', 'echo_governed_module')
            finally:
                rt_rev2.close()
            p_mrev = subprocess.run(cmd_cfg, capture_output=True, text=True, env=env, timeout=45, check=False)
            self.assertNotEqual(p_mrev.returncode, 0)
            self.assertIn('module-cannot-readmit-revoked', p_mrev.stderr)


if __name__ == '__main__':
    unittest.main()
