"""Integration tests for CT667 strict Adapter boundary and pure-stdlib ASGI 3.0 bridge."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters import (
    HmacSignatureAdapter,
    HttpAdapterRequest,
    MultiTenantAsgiAdapter,
    SignatureVerifierPort,
)
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


async def _asgi_call(
    app: MultiTenantAsgiAdapter,
    method: str,
    path: str,
    *,
    headers: dict = None,
    body_chunks: list = None,
    query_string: bytes = b'',
) -> tuple:
    raw_headers = [
        (k.lower().encode('latin-1'), v.encode('latin-1'))
        for k, v in (headers or {}).items()
    ]
    chunks = list(body_chunks) if body_chunks is not None else [b'']
    idx = 0

    async def receive():
        nonlocal idx
        if idx < len(chunks):
            chunk = chunks[idx]
            idx += 1
            return {'type': 'http.request', 'body': chunk, 'more_body': idx < len(chunks)}
        return {'type': 'http.request', 'body': b'', 'more_body': False}

    sent = []

    async def send(event):
        sent.append(event)

    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'http_version': '1.1',
        'method': method,
        'path': path,
        'query_string': query_string,
        'headers': raw_headers,
    }
    await app(scope, receive, send)
    start = next(e for e in sent if e['type'] == 'http.response.start')
    body = b''.join(e.get('body', b'') for e in sent if e['type'] == 'http.response.body')
    return start['status'], json.loads(body.decode('utf-8'))


async def _asgi_lifespan(app: MultiTenantAsgiAdapter) -> list:
    events = iter([{'type': 'lifespan.startup'}, {'type': 'lifespan.shutdown'}])
    sent = []

    async def receive():
        return next(events)

    async def send(event):
        sent.append(event)

    await app({'type': 'lifespan', 'asgi': {'version': '3.0'}}, receive, send)
    return sent


class TestMultiTenantAsgiAdapter(unittest.TestCase):
    def _signed_headers(
        self,
        secret: str,
        method: str,
        path: str,
        body: bytes = b'',
        *,
        tenant_id: str = None,
        principal_id: str = None,
    ) -> dict:
        hdrs = {}
        extra = ()
        if tenant_id is not None and principal_id is not None:
            hdrs['X-Veronica-Tenant-Id'] = tenant_id
            hdrs['X-Veronica-Principal-Id'] = principal_id
            extra = ('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id')
        sig_hdrs = sign_interservice_headers(
            secret,
            method,
            path,
            body,
            extra_headers={k: hdrs[k] for k in extra},
        )
        hdrs.update(sig_hdrs)
        return hdrs

    def test_asgi_full_multitenant_workorder_modules_hmac_and_lifespan(self) -> None:
        secret = 'ct667-asgi-test-secret-0123456789abcdef'
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), modules_root=REPO_ROOT / 'modules')
            verifier = HmacSignatureAdapter(InterserviceAuthVerifier(secret))
            self.assertIsInstance(verifier, SignatureVerifierPort)
            app = MultiTenantAsgiAdapter(rt, signature_verifier=verifier)

            # 1. Health + readiness + method-not-allowed + unsupported scope.
            st, body = asyncio.run(_asgi_call(app, 'GET', '/health'))
            self.assertEqual(st, 200)
            self.assertEqual(body['status'], 'ok')

            st_r, body_r = asyncio.run(_asgi_call(app, 'GET', '/ready'))
            self.assertEqual(st_r, 200)
            self.assertEqual(body_r['status'], 'ready')
            self.assertEqual(body_r['agent_store_backend'], 'sqlite')
            self.assertEqual(body_r['rbac_enabled'], False)
            self.assertEqual(body_r['checks'], {'data_dir': 'ok', 'sqlite': 'ok'})
            self.assertEqual(body_r['maturity']['formal_contract_gate_passed'], False)
            self.assertNotIn(td, json.dumps(body_r))

            st, body = asyncio.run(_asgi_call(app, 'DELETE', '/health'))
            self.assertEqual(st, 405)
            self.assertEqual(body['error'], 'method-not-allowed')

            with self.assertRaisesRegex(ValueError, 'asgi-unsupported-scope-type:unknown'):
                asyncio.run(app({'type': 'unknown'}, None, None))

            # 2. /metrics requires HMAC when verifier configured.
            st, _ = asyncio.run(_asgi_call(app, 'GET', '/metrics'))
            self.assertEqual(st, 401)

            m_hdrs = self._signed_headers(secret, 'GET', '/metrics')
            st, m_body = asyncio.run(_asgi_call(app, 'GET', '/metrics', headers=m_hdrs))
            self.assertEqual(st, 200)
            self.assertTrue(m_body['hmac_required'])
            self.assertEqual(m_body['work_order_runs_total'], 0)
            # Replaying the exact same HMAC nonce must fail with 401.
            st, _ = asyncio.run(_asgi_call(app, 'GET', '/metrics', headers=m_hdrs))
            self.assertEqual(st, 401)

            # 3. Run workorder + cross-tenant 403 + /audit offline verify.
            wo_path = '/v1/tenants/tenant-alpha/workorders/wo-asgi-1/run'
            h_run = self._signed_headers(secret, 'POST', wo_path, b'', tenant_id='tenant-alpha', principal_id='principal-a')
            st, run_res = asyncio.run(_asgi_call(app, 'POST', wo_path, headers=h_run))
            self.assertEqual(st, 200)
            self.assertEqual(run_res['tenant_id'], 'tenant-alpha')

            audit_path = '/v1/tenants/tenant-alpha/workorders/wo-asgi-1/audit'
            h_cross = self._signed_headers(secret, 'GET', audit_path, b'', tenant_id='tenant-beta', principal_id='principal-b')
            st, _ = asyncio.run(_asgi_call(app, 'GET', audit_path, headers=h_cross))
            self.assertEqual(st, 403)

            h_audit = self._signed_headers(secret, 'GET', audit_path, b'', tenant_id='tenant-alpha', principal_id='principal-a')
            st, snap = asyncio.run(_asgi_call(app, 'GET', audit_path, headers=h_audit))
            self.assertEqual(st, 200)
            verified_wo = verify_audit_snapshot(snap)
            self.assertTrue(verified_wo['verified'])

            # 4. Governed module lifecycle + /modules/audit offline verify.
            admit_path = '/v1/tenants/tenant-alpha/modules/echo_governed_module/admit'
            h_admit = self._signed_headers(secret, 'POST', admit_path, b'', tenant_id='tenant-alpha', principal_id='principal-a')
            st, admit_res = asyncio.run(_asgi_call(app, 'POST', admit_path, headers=h_admit))
            self.assertEqual(st, 200)
            self.assertEqual(admit_res['state'], 'active')

            inv_path = '/v1/tenants/tenant-alpha/modules/echo_governed_module/invoke'
            inv_body = json.dumps({'message': 'hello-asgi'}).encode('utf-8')
            h_inv = self._signed_headers(secret, 'POST', inv_path, inv_body, tenant_id='tenant-alpha', principal_id='principal-a')
            st, inv_res = asyncio.run(_asgi_call(app, 'POST', inv_path, headers=h_inv, body_chunks=[inv_body[:6], inv_body[6:]]))
            self.assertEqual(st, 200)
            self.assertEqual(inv_res['result']['echo'], 'hello-asgi')

            mod_audit_path = '/v1/tenants/tenant-alpha/modules/audit'
            h_ma = self._signed_headers(secret, 'GET', mod_audit_path, b'', tenant_id='tenant-alpha', principal_id='principal-a')
            st, ma_snap = asyncio.run(_asgi_call(app, 'GET', mod_audit_path, headers=h_ma))
            self.assertEqual(st, 200)
            self.assertTrue(verify_module_audit_snapshot(ma_snap)['verified'])

            dep_path = '/v1/tenants/tenant-alpha/modules/echo_governed_module/deprecate'
            h_dep = self._signed_headers(secret, 'POST', dep_path, b'', tenant_id='tenant-alpha', principal_id='principal-a')
            st, dep_res = asyncio.run(_asgi_call(app, 'POST', dep_path, headers=h_dep))
            self.assertEqual(st, 200)
            self.assertEqual(dep_res['state'], 'deprecated')

            rev_path = '/v1/tenants/tenant-alpha/modules/echo_governed_module/revoke'
            h_rev = self._signed_headers(secret, 'POST', rev_path, b'', tenant_id='tenant-alpha', principal_id='principal-a')
            st, rev_res = asyncio.run(_asgi_call(app, 'POST', rev_path, headers=h_rev))
            self.assertEqual(st, 200)
            self.assertEqual(rev_res['state'], 'revoked')

            # 5. Metrics reflect workorder run, module invocation, 2 audit snapshots, and response status counters.
            m2_hdrs = self._signed_headers(secret, 'GET', '/metrics')
            st, m2 = asyncio.run(_asgi_call(app, 'GET', '/metrics', headers=m2_hdrs))
            self.assertEqual(st, 200)
            self.assertEqual(m2['work_order_runs_total'], 1)
            self.assertEqual(m2['module_invocations_total'], 1)
            self.assertEqual(m2['audit_snapshots_total'], 2)
            self.assertEqual(m2['auth_rejections_401'], 2)
            self.assertEqual(m2['isolation_rejections_403'], 1)
            self.assertGreaterEqual(m2['requests_total'], 13)
            self.assertEqual(m2['requests_by_status'].get('401'), 2)
            self.assertEqual(m2['requests_by_status'].get('403'), 1)
            self.assertEqual(m2['requests_by_status'].get('405'), 1)

            # 6. Lifespan startup & shutdown cleanly closes runtime.
            ls = asyncio.run(_asgi_lifespan(app))
            self.assertEqual([e['type'] for e in ls], ['lifespan.startup.complete', 'lifespan.shutdown.complete'])

    def test_asgi_413_body_limit_and_malformed_json_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), modules_root=REPO_ROOT / 'modules')
            try:
                app = MultiTenantAsgiAdapter(rt, max_body_bytes=32)

                # Chunked body exceeding max_body_bytes returns 413 immediately.
                st, body = asyncio.run(
                    _asgi_call(
                        app,
                        'POST',
                        '/v1/tenants/tenant-alpha/modules/echo_governed_module/invoke',
                        headers={'X-Veronica-Tenant-Id': 'tenant-alpha', 'X-Veronica-Principal-Id': 'principal-a'},
                        body_chunks=[b'a' * 20, b'b' * 20],
                    )
                )
                self.assertEqual(st, 413)
                self.assertEqual(body['error'], 'request-body-too-large')

                # Direct sync DTO dispatch also enforces 413 and JSON object validation.
                resp_413 = app.handle_request(
                    HttpAdapterRequest(
                        method='POST',
                        path='/v1/tenants/tenant-alpha/modules/echo_governed_module/invoke',
                        body=b'x' * 33,
                    )
                )
                self.assertEqual(resp_413.status_code, 413)

                resp_arr = app.handle_request(
                    HttpAdapterRequest(
                        method='POST',
                        path='/v1/tenants/tenant-alpha/modules/echo_governed_module/invoke',
                        body=b'[1, 2, 3]',
                    )
                )
                self.assertEqual(resp_arr.status_code, 400)
                self.assertEqual(json.loads(resp_arr.body.decode('utf-8'))['error'], 'json-body-must-be-object')

                # 413 responses must be recorded in /metrics.
                st_m, metrics_body = asyncio.run(_asgi_call(app, 'GET', '/metrics'))
                self.assertEqual(st_m, 200)
                self.assertEqual(metrics_body['requests_by_status'].get('413'), 2)

                # Mid-body http.disconnect must abort cleanly without executing handler or calling send.
                disconnect_events = iter([
                    {'type': 'http.request', 'body': b'{"message":', 'more_body': True},
                    {'type': 'http.disconnect'},
                ])
                sent_on_disconnect = []

                async def _recv_disc():
                    return next(disconnect_events)

                async def _send_disc(ev):
                    sent_on_disconnect.append(ev)

                asyncio.run(
                    app(
                        {
                            'type': 'http',
                            'method': 'POST',
                            'path': '/v1/tenants/tenant-alpha/workorders/wo-disc/run',
                            'query_string': b'',
                            'headers': [
                                (b'x-veronica-tenant-id', b'tenant-alpha'),
                                (b'x-veronica-principal-id', b'principal-a'),
                            ],
                        },
                        _recv_disc,
                        _send_disc,
                    )
                )
                self.assertEqual(sent_on_disconnect, [])

                with self.assertRaisesRegex(ValueError, 'asgi-invalid-max-body-bytes'):
                    MultiTenantAsgiAdapter(rt, max_body_bytes=0)

                # Missing storage root must fail-closed with 503 on GET /ready (ASGI & stdlib HTTP, zero path leakage).
                with tempfile.TemporaryDirectory() as td_fail:
                    rt_fail = MultiTenantPlatformRuntime(Path(td_fail) / 'rt', modules_root=REPO_ROOT / 'modules')
                    try:
                        from veronica.http_server import _VeronicaThreadingHTTPServer
                        from veronica.tenant_runtime import _make_multitenant_handler
                        import threading
                        from urllib import error as urlerror, request as urlrequest

                        app_fail = MultiTenantAsgiAdapter(rt_fail)
                        st_ok, _ = asyncio.run(_asgi_call(app_fail, 'GET', '/ready'))
                        self.assertEqual(st_ok, 200)

                        srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), _make_multitenant_handler(rt_fail))
                        srv_t = threading.Thread(target=srv.serve_forever, daemon=True)
                        srv_t.start()
                        try:
                            port = srv.server_address[1]
                            with urlrequest.urlopen(f'http://127.0.0.1:{port}/ready', timeout=3) as resp_http_ok:
                                self.assertEqual(resp_http_ok.status, 200)
                                http_ok_body = json.loads(resp_http_ok.read().decode('utf-8'))
                                self.assertEqual(http_ok_body['status'], 'ready')
                                self.assertNotIn(td_fail, json.dumps(http_ok_body))

                            (Path(td_fail) / 'rt' / 'tenants').rmdir()
                            st_503, body_503 = asyncio.run(_asgi_call(app_fail, 'GET', '/ready'))
                            self.assertEqual(st_503, 503)
                            self.assertEqual(body_503['status'], 'not_ready')
                            self.assertEqual(body_503['checks']['data_dir'], 'storage-unavailable')
                            self.assertNotIn(td_fail, json.dumps(body_503))

                            with self.assertRaises(urlerror.HTTPError) as http_err:
                                urlrequest.urlopen(f'http://127.0.0.1:{port}/ready', timeout=3)
                            self.assertEqual(http_err.exception.code, 503)
                            http_503_body = json.loads(http_err.exception.read().decode('utf-8'))
                            self.assertEqual(http_503_body['status'], 'not_ready')
                            self.assertNotIn(td_fail, json.dumps(http_503_body))

                            # Symlinked tenants root must also fail-closed with 503.
                            sym_target = Path(td_fail) / 'real_tenants_target'
                            sym_target.mkdir()
                            (Path(td_fail) / 'rt' / 'tenants').symlink_to(sym_target)
                            st_sym_503, body_sym_503 = asyncio.run(_asgi_call(app_fail, 'GET', '/ready'))
                            self.assertEqual(st_sym_503, 503)
                            self.assertEqual(body_sym_503['status'], 'not_ready')
                            self.assertEqual(body_sym_503['checks']['data_dir'], 'storage-unavailable')
                            self.assertNotIn(td_fail, json.dumps(body_sym_503))
                        finally:
                            srv.shutdown()
                            srv.server_close()
                            srv_t.join(timeout=3)
                    finally:
                        rt_fail.close()
            finally:
                rt.close()

    def test_prometheus_metrics_and_openapi_contract_endpoints(self) -> None:
        secret = 'ct687-prom-openapi-hmac-secret-ok'
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), modules_root=REPO_ROOT / 'modules')
            try:
                app = MultiTenantAsgiAdapter(
                    rt,
                    signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)),
                )

                # 1. Unsigned Prometheus request -> 401
                unauth_prom = app.handle_request(HttpAdapterRequest(method='GET', path='/metrics?format=prometheus'))
                self.assertEqual(unauth_prom.status_code, 401)

                # 2. Signed ASGI __call__ with query_string=b'format=prometheus' -> 200 text/plain
                h_prom = self._signed_headers(secret, 'GET', '/metrics?format=prometheus')
                sent = []

                async def _recv():
                    return {'type': 'http.request', 'body': b'', 'more_body': False}

                async def _send(ev):
                    sent.append(ev)

                asyncio.run(
                    app(
                        {
                            'type': 'http',
                            'method': 'GET',
                            'path': '/metrics',
                            'query_string': b'format=prometheus',
                            'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in h_prom.items()],
                        },
                        _recv,
                        _send,
                    )
                )
                self.assertEqual(sent[0]['status'], 200)
                hdrs_out = {k.decode('latin-1').lower(): v.decode('latin-1') for k, v in sent[0]['headers']}
                self.assertIn('text/plain', hdrs_out.get('content-type', ''))
                prom_text = sent[1]['body'].decode('utf-8')
                self.assertIn('# TYPE veronica_tenants_count gauge', prom_text)
                self.assertIn('# TYPE veronica_work_orders_count gauge', prom_text)
                self.assertIn('# TYPE veronica_requests_total counter', prom_text)
                self.assertIn('veronica_auth_rejections_401_total 1', prom_text)
                self.assertIn('veronica_agent_turns_total 0', prom_text)
                self.assertIn('veronica_formal_gate_passed{gate="formal_contract_gate_passed"} 0', prom_text)
                self.assertIn('veronica_formal_gate_passed{gate="production_approved"} 0', prom_text)

                # 3. Signed Accept: text/plain -> 200 text/plain
                h_acc = self._signed_headers(secret, 'GET', '/metrics')
                resp_acc = app.handle_request(
                    HttpAdapterRequest(
                        method='GET',
                        path='/metrics',
                        headers=tuple((k.lower(), v) for k, v in {**h_acc, 'Accept': 'text/plain'}.items()),
                    )
                )
                self.assertEqual(resp_acc.status_code, 200)
                self.assertIn('veronica_uptime_seconds ', resp_acc.body.decode('utf-8'))

                # 4. GET /openapi.json -> 200 OpenAPI 3.1.0 with all routes & honest maturity, zero PII.
                st_oa, oa = asyncio.run(_asgi_call(app, 'GET', '/openapi.json'))
                self.assertEqual(st_oa, 200)
                self.assertEqual(oa['openapi'], '3.1.0')
                self.assertEqual(oa['x-veronica-maturity']['formal_contract_gate_passed'], False)
                self.assertEqual(oa['x-veronica-maturity']['original_parents_open'], 8600)
                self.assertEqual(oa['x-veronica-maturity']['r36_49_formal_status'], 'not_executed')
                for expected_path in (
                    '/health',
                    '/ready',
                    '/openapi.json',
                    '/ui',
                    '/metrics',
                    '/v1/tenants/{tenant_id}/workorders/{work_order_id}/audit',
                    '/v1/tenants/{tenant_id}/modules/audit',
                    '/v1/tenants/{tenant_id}/agent/grants',
                    '/v1/tenants/{tenant_id}/agent/turns',
                    '/v1/tenants/{tenant_id}/agent/tool-turns',
                    '/v1/tenants/{tenant_id}/agent/sessions',
                    '/v1/tenants/{tenant_id}/agent/sessions/{session_id}',
                    '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns',
                    '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns/stream',
                    '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/tree',
                    '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/branch',
                    '/v1/tenants/{tenant_id}/agent/runs/{run_id}/cancel',
                    '/v1/tenants/{tenant_id}/agent/audit',
                    '/v1/tenants/{tenant_id}/openai/v1/models',
                    '/v1/tenants/{tenant_id}/openai/v1/chat/completions',
                    '/v1/tenants/{tenant_id}/openai/v1/responses',
                    '/v1/tenants/{tenant_id}/mcp',
                    '/v1/tenants/{tenant_id}/rbac/whoami',
                    '/v1/platform/whoami',
                    '/v1/platform/health',
                    '/v1/platform/tenants',
                    '/v1/platform/tenants/{tenant_id}',
                    '/v1/platform/tenants/{tenant_id}/suspend',
                    '/v1/platform/tenants/{tenant_id}/resume',
                    '/v1/platform/tenants/{tenant_id}/archive',
                    '/v1/platform/rbac/policy',
                    '/v1/platform/tenants/{tenant_id}/rbac/policy',
                    '/v1/platform/tenants/{tenant_id}/budget/reservations',
                    '/v1/platform/tenants/{tenant_id}/budget/grants/{grant_id}/freeze',
                    '/v1/platform/tenants/{tenant_id}/budget/reservations/{turn_id}/reconcile',
                    '/v1/platform/tenants/{tenant_id}/sessions/{session_id}',
                    '/v1/platform/audit',
                    '/v1/platform/providers',
                    '/v1/platform/providers/{provider_id}',
                    '/v1/platform/providers/{provider_id}/health',
                    '/v1/platform/providers/{provider_id}/circuit/reset',
                    '/v1/platform/model-roles',
                    '/v1/platform/model-roles/{role_id}',
                    '/v1/platform/model-offerings',
                    '/v1/platform/model-offerings/{offering_id}',
                    '/v1/platform/model-offerings/resolve',
                    '/v1/platform/routing-rules',
                    '/v1/platform/routing-rules/{rule_id}',
                    '/v1/platform/routing-rules/evaluate',
                    '/v1/platform/routing-decisions',
                    '/v1/platform/routing-analytics',
                    '/v1/tenants/{tenant_id}/routing/catalog',
                    '/v1/tenants/{tenant_id}/routing/explain',
                    '/v1/tenants/{tenant_id}/routing/decisions',
                    '/v1/tenants/{tenant_id}/routing/analytics',
                    '/v1/tenants/{tenant_id}/preview/resolve',
                    '/v1/tenants/{tenant_id}/preview/shares',
                    '/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/annotations',
                    '/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/office-patch',
                    '/v1/tenants/{tenant_id}/projects',
                    '/v1/tenants/{tenant_id}/storage/connections',
                    '/v1/tenants/{tenant_id}/sandbox/connections',
                    '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer',
                    '/v1/office/wopi/files/{file_id}',
                ):
                    self.assertIn(expected_path, oa['paths'])
                self.assertGreaterEqual(len(oa['paths']), 150)
                for suffix, method in [('', 'post'), ('/{upload_id}/chunks', 'post'),
                                       ('/{upload_id}/complete', 'post'), ('/{upload_id}', 'delete')]:
                    self.assertIn(method, oa['paths']['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/uploads' + suffix])
                for suffix in ('', '/{revision}', '/{revision}/content', '/{revision}/preview', '/{revision}/assets/{asset_id}'):
                    path = '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts' + suffix
                    self.assertIn('get', oa['paths'][path])
                self.assertIn('delete', oa['paths']['/v1/tenants/{tenant_id}/agent/sessions/{session_id}'])
                self.assertIn('503', oa['paths']['/ready']['get']['responses'])
                self.assertIn('get', oa['paths']['/v1/tenants/{tenant_id}/agent/grants'])
                self.assertIn('post', oa['paths']['/v1/tenants/{tenant_id}/agent/grants'])
                # Verify GET /v1/tenants/<t>/agent/grants enforces HMAC auth & principal isolation.
                st_unauth_g, _ = asyncio.run(_asgi_call(app, 'GET', '/v1/tenants/tenant-m/agent/grants'))
                self.assertEqual(st_unauth_g, 401)
                g_body = json.dumps({
                    'grant_id': 'g-asgi-list-1',
                    'allowed_models': ['gpt-4o-mini'],
                    'budget_token_limit': 120,
                    'max_tokens_per_call': 40,
                }).encode('utf-8')
                hdr_p1_post = sign_interservice_headers(
                    secret, 'POST', '/v1/tenants/tenant-m/agent/grants', g_body,
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m1'},
                )
                hdr_p1_post['Content-Type'] = 'application/json'
                st_ig, _ = asyncio.run(_asgi_call(app, 'POST', '/v1/tenants/tenant-m/agent/grants', headers=hdr_p1_post, body_chunks=[g_body]))
                self.assertEqual(st_ig, 200)
                hdr_p1_get = sign_interservice_headers(
                    secret, 'GET', '/v1/tenants/tenant-m/agent/grants', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m1'},
                )
                st_lg1, lg1 = asyncio.run(_asgi_call(app, 'GET', '/v1/tenants/tenant-m/agent/grants', headers=hdr_p1_get))
                self.assertEqual(st_lg1, 200)
                self.assertEqual(lg1['grant_count'], 1)

                # Verify CT716 ASGI /agent/sessions lifecycle (POST create -> POST turn -> GET -> DELETE BP03R2 erasure -> 403 post-delete)
                sess_body = json.dumps({
                    'session_id': 'sess-asgi-1',
                    'grant_id': 'g-asgi-list-1',
                    'system_prompt': 'You are a governed Veronica assistant.',
                }).encode('utf-8')
                hdr_s_post = sign_interservice_headers(
                    secret, 'POST', '/v1/tenants/tenant-m/agent/sessions', sess_body,
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m1'},
                )
                hdr_s_post['Content-Type'] = 'application/json'
                st_cs, cs = asyncio.run(_asgi_call(app, 'POST', '/v1/tenants/tenant-m/agent/sessions', headers=hdr_s_post, body_chunks=[sess_body]))
                self.assertEqual(st_cs, 200)
                self.assertEqual(cs['state'], 'active')

                turn_body = json.dumps({
                    'work_order_id': 'wo-sess-1',
                    'model': 'gpt-4o-mini',
                    'message': 'remember code word ORION-716',
                    'max_tokens': 20,
                }).encode('utf-8')
                hdr_st = sign_interservice_headers(
                    secret, 'POST', '/v1/tenants/tenant-m/agent/sessions/sess-asgi-1/turns', turn_body,
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m1'},
                )
                hdr_st['Content-Type'] = 'application/json'
                st_t1, t1 = asyncio.run(_asgi_call(app, 'POST', '/v1/tenants/tenant-m/agent/sessions/sess-asgi-1/turns', headers=hdr_st, body_chunks=[turn_body]))
                self.assertEqual(st_t1, 200)
                self.assertEqual(t1['message_count'], 2)

                del_body = json.dumps({'reason': 'bp03r2-erasure-test'}).encode('utf-8')
                hdr_del = sign_interservice_headers(
                    secret, 'DELETE', '/v1/tenants/tenant-m/agent/sessions/sess-asgi-1', del_body,
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m1'},
                )
                hdr_del['Content-Type'] = 'application/json'
                st_del, del_res = asyncio.run(_asgi_call(app, 'DELETE', '/v1/tenants/tenant-m/agent/sessions/sess-asgi-1', headers=hdr_del, body_chunks=[del_body]))
                self.assertEqual(st_del, 200)
                self.assertEqual(del_res['state'], 'deleted')
                self.assertEqual(del_res['erased_message_count'], 2)
                self.assertTrue(del_res['tombstone_digest'].startswith('sha256:'))

                # Post-delete turn must fail closed with 403 agent-session-deleted
                hdr_st2 = sign_interservice_headers(
                    secret, 'POST', '/v1/tenants/tenant-m/agent/sessions/sess-asgi-1/turns', turn_body,
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m1'},
                )
                hdr_st2['Content-Type'] = 'application/json'
                st_t2, t2 = asyncio.run(_asgi_call(app, 'POST', '/v1/tenants/tenant-m/agent/sessions/sess-asgi-1/turns', headers=hdr_st2, body_chunks=[turn_body]))
                self.assertEqual(st_t2, 403)
                self.assertEqual(t2['error'], 'agent-session-deleted')
                self.assertEqual(lg1['grants'][0]['grant_id'], 'g-asgi-list-1')
                self.assertEqual(lg1['grants'][0]['remaining_tokens'], 120)
                hdr_p2_get = sign_interservice_headers(
                    secret, 'GET', '/v1/tenants/tenant-m/agent/grants', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-m', 'X-Veronica-Principal-Id': 'principal-m2'},
                )
                st_lg2, lg2 = asyncio.run(_asgi_call(app, 'GET', '/v1/tenants/tenant-m/agent/grants', headers=hdr_p2_get))
                self.assertEqual(st_lg2, 200)
                self.assertEqual(lg2['grant_count'], 0)
                # Verify OpenAPI 3.1.0 §4.7.8 path-templating parameters and security bindings on every route.
                import re
                for path_key, path_item in oa['paths'].items():
                    tpl_vars = re.findall(r'\{([A-Za-z0-9_]+)\}', path_key)
                    declared_path_params = [
                        p['name'] for p in path_item.get('parameters', [])
                        if p.get('in') == 'path' and p.get('required') is True
                    ]
                    self.assertEqual(declared_path_params, tpl_vars, msg=path_key)
                    if path_key.startswith('/v1/tenants/'):
                        ops = [
                            path_item[m]
                            for m in ('get', 'post', 'put', 'patch', 'delete', 'head')
                            if m in path_item
                        ]
                        self.assertTrue(ops, msg=f'no HTTP operations declared for {path_key}')
                        for op in ops:
                            self.assertIn({'VeronicaEd25519': []}, op.get('security', []), msg=path_key)
                            self.assertIn({'$ref': '#/components/parameters/TenantHeader'}, op.get('parameters', []), msg=path_key)
            finally:
                rt.close()

    def test_probe_query_string_and_ed25519_pubkey_placeholder_guards(self) -> None:
        from veronica.adapters.ed25519_boundary import load_ed25519_public_keys_file

        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td) / 'rt', modules_root=REPO_ROOT / 'modules')
            try:
                app = MultiTenantAsgiAdapter(rt)
                resp_h = app.handle_request(HttpAdapterRequest(method='GET', path='/health?probe=1'))
                self.assertEqual(resp_h.status_code, 200)
                resp_r = app.handle_request(HttpAdapterRequest(method='GET', path='/ready?probe=1'))
                self.assertEqual(resp_r.status_code, 200)
            finally:
                rt.close()

            zero_kr = Path(td) / 'zero.json'
            zero_kr.write_text(json.dumps({'keys': {'k0': '00' * 32}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-placeholder-public-key-rejected:k0'):
                load_ed25519_public_keys_file(zero_kr)

            upper_kr = Path(td) / 'upper.json'
            upper_kr.write_text(json.dumps({'keys': {'k1': 'AA' * 32}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-pubkeys-invalid-hex:k1'):
                load_ed25519_public_keys_file(upper_kr)

            ws_kr = Path(td) / 'ws.json'
            ws_kr.write_text(json.dumps({'keys': {'k1': '11 ' + '22' * 31}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-pubkeys-invalid-hex:k1'):
                load_ed25519_public_keys_file(ws_kr)

            # _handle_get maps FileNotFoundError to HTTP 404 (matching _handle_post).
            class _MissingSessionRuntime:
                def get_agent_session(self, *args, **kwargs):
                    raise FileNotFoundError('agent-session-not-found')

            missing_app = MultiTenantAsgiAdapter(_MissingSessionRuntime())
            resp_404 = missing_app.handle_request(
                HttpAdapterRequest(
                    method='GET',
                    path='/v1/tenants/t1/agent/sessions/s-missing',
                    headers=(('X-Veronica-Tenant-Id', 't1'), ('X-Veronica-Principal-Id', 'p1')),
                )
            )
            self.assertEqual(resp_404.status_code, 404)
            self.assertEqual(json.loads(resp_404.body.decode('utf-8'))['error'], 'agent-session-not-found')


if __name__ == '__main__':
    unittest.main()
