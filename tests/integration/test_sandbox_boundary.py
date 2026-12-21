"""Integration & security tests for Veronica's shell-echo/sandbox default security sandbox adapter."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from typing import Any, Dict, List

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.sandbox_boundary import (
    SandboxBoundaryError,
    ShellEchoSandboxAdapter,
    UnconfiguredSandboxAdapter,
    derive_sandbox_workspace_id,
    validate_sandbox_base_url,
    validate_sandbox_grant_url,
)
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class _MockShellEchoSandboxServer:
    """In-process mock implementing shell-echo/sandbox Composable Workspaces HTTP contract."""

    def __init__(self, expected_bearer: str) -> None:
        self.expected_bearer = expected_bearer
        self.workspaces: Dict[str, Dict[str, Any]] = {}
        self.grants: Dict[str, Dict[str, Any]] = {}
        self.revoked_grants: List[str] = []
        self.destroyed_workspaces: List[str] = []
        self.exec_calls: List[Dict[str, Any]] = []
        self._grant_seq = 0
        self._lock = threading.Lock()

        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def _send(self, code: int, payload: Any, *, etag: str | None = None) -> None:
                raw = json.dumps(payload).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                if etag:
                    self.send_header('ETag', etag)
                self.end_headers()
                self.wfile.write(raw)

            def _check_auth(self) -> bool:
                auth = self.headers.get('Authorization', '')
                if auth != f'Bearer {parent.expected_bearer}':
                    self._send(401, {'success': False, 'code': 'unauthorized', 'message': 'bad bearer token'})
                    return False
                return True

            def _read_json(self) -> Dict[str, Any]:
                length = int(self.headers.get('Content-Length', '0') or '0')
                if length <= 0:
                    return {}
                return json.loads(self.rfile.read(length).decode('utf-8'))

            def do_GET(self) -> None:
                if not self._check_auth():
                    return
                parts = [p for p in self.path.split('?', 1)[0].split('/') if p]
                if parts == ['composable', 'network-policies']:
                    self._send(
                        200,
                        {
                            'success': True,
                            'data': [
                                {
                                    'ref': 'public-research',
                                    'mode': 'public_web',
                                    'allowed_hosts': [],
                                    'denied_hosts': ['internal.example.com'],
                                    'allowed_ports': [80, 443],
                                    'allow_redirects': True,
                                },
                                {
                                    'ref': 'dev-approved-web',
                                    'mode': 'allowlist',
                                    'allowed_hosts': ['docs.python.org'],
                                    'denied_hosts': [],
                                    'allowed_ports': [443],
                                    'allow_redirects': False,
                                },
                            ],
                        },
                    )
                    return
                if parts == ['composable', 'capabilities']:
                    self._send(
                        200,
                        {
                            'success': True,
                            'data': [
                                {'id': 'coding', 'adapter': 'docker', 'workspace_mount_mode': 'rw', 'web_accessible': False, 'category': 'core'},
                                {'id': 'browser', 'adapter': 'docker', 'workspace_mount_mode': 'rw', 'web_accessible': True, 'category': 'web'},
                                {'id': 'desktop', 'adapter': 'docker', 'workspace_mount_mode': 'rw', 'web_accessible': True, 'category': 'gui'},
                                {'id': 'vscode', 'adapter': 'docker', 'workspace_mount_mode': 'rw', 'web_accessible': True, 'category': 'ide'},
                            ],
                        },
                    )
                    return
                if len(parts) == 3 and parts[:2] == ['composable', 'workspaces']:
                    ws_id = parts[2]
                    with parent._lock:
                        ws = parent.workspaces.get(ws_id)
                    if ws is None:
                        self._send(404, {'success': False, 'message': 'workspace not found'})
                        return
                    self._send(200, {'success': True, 'data': ws}, etag=f'"{ws["generation"]}"')
                    return
                self._send(404, {'success': False, 'message': 'not found'})

            def do_POST(self) -> None:
                if not self._check_auth():
                    return
                parts = [p for p in self.path.split('?', 1)[0].split('/') if p]
                body = self._read_json()
                if parts == ['composable', 'workspaces']:
                    ws_id = str(body.get('id', ''))
                    caps = list(body.get('capabilities') or ['coding'])
                    np_ref = str(body.get('network_policy_ref') or '').strip()
                    with parent._lock:
                        if ws_id in parent.workspaces:
                            self._send(409, {'success': False, 'message': 'already exists'})
                            return
                        ws = {
                            'id': ws_id,
                            'generation': 1,
                            'state': 'ready',
                            'slots': [
                                {
                                    'capability': cap,
                                    'slot_id': f'slot-{cap}',
                                    'state': 'running',
                                    'web_accessible': cap in ('browser', 'desktop', 'vscode'),
                                    'created_at': '2026-12-19T00:00:00Z',
                                    'access_mode': 'control',
                                }
                                for cap in caps
                            ],
                            'created_at': '2026-12-19T00:00:00Z',
                            'updated_at': '2026-12-19T00:00:00Z',
                        }
                        if np_ref:
                            ws['network_policy_ref'] = np_ref
                        parent.workspaces[ws_id] = ws
                    self._send(201, {'success': True, 'data': ws}, etag='"1"')
                    return

                if len(parts) == 6 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'capabilities' and parts[5] == 'ensure':
                    ws_id, cap = parts[2], parts[4]
                    with parent._lock:
                        ws = parent.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        existing = next((s for s in ws['slots'] if s['capability'] == cap), None)
                        attached = False
                        if existing is None:
                            existing = {
                                'capability': cap,
                                'slot_id': f'slot-{cap}',
                                'state': 'running',
                                'web_accessible': cap in ('browser', 'desktop', 'vscode'),
                                'created_at': '2026-12-19T00:00:01Z',
                                'access_mode': body.get('access_mode') or 'view',
                            }
                            ws['slots'].append(existing)
                            ws['generation'] += 1
                            attached = True
                        gen = ws['generation']
                    self._send(
                        200,
                        {
                            'success': True,
                            'data': {
                                'workspace_id': ws_id,
                                'workspace_generation': gen,
                                'capability': cap,
                                'attached': attached,
                                'slot': existing,
                            },
                        },
                        etag=f'"{gen}"',
                    )
                    return

                if len(parts) == 4 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'exec':
                    ws_id = parts[2]
                    with parent._lock:
                        ws = parent.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        parent.exec_calls.append({'workspace_id': ws_id, **body})
                        gen = ws['generation']
                    cmd = str(body.get('command', ''))
                    cap = str(body.get('capability') or 'coding')
                    self._send(
                        200,
                        {
                            'success': True,
                            'data': {
                                'workspace_id': ws_id,
                                'workspace_generation': gen,
                                'capability': cap,
                                'provided_by': cap,
                                'slot_id': f'slot-{cap}',
                                'auto_attached': False,
                                'result': {
                                    'stdout': f'ran:{cmd}\n',
                                    'stderr': '',
                                    'exit_code': 0,
                                },
                            },
                        },
                        etag=f'"{gen}"',
                    )
                    return

                if len(parts) == 6 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'slots' and parts[5] == 'grants':
                    ws_id, cap = parts[2], parts[4]
                    with parent._lock:
                        ws = parent.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        parent._grant_seq += 1
                        gid = f'grt-{parent._grant_seq}'
                        mode = str(body.get('access_mode') or 'view')
                        grant = {
                            'grant_id': gid,
                            'grant_token': f'tok-{gid}',
                            'origin': f'http://127.0.0.1:{parent.port}',
                            'redeem_url': f'http://127.0.0.1:{parent.port}/redeem/{gid}',
                            'expires_at': '2026-12-19T01:00:00Z',
                            'access_mode': mode,
                        }
                        parent.grants[gid] = grant
                    self._send(200, {'success': True, 'data': grant})
                    return

                self._send(404, {'success': False, 'message': 'not found'})

            def do_DELETE(self) -> None:
                if not self._check_auth():
                    return
                parts = [p for p in self.path.split('?', 1)[0].split('/') if p]
                if len(parts) == 5 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'slots':
                    ws_id, cap = parts[2], parts[4]
                    with parent._lock:
                        ws = parent.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        ws['slots'] = [s for s in ws['slots'] if s.get('capability') != cap]
                        ws['generation'] += 1
                        gen = ws['generation']
                    self._send(
                        200,
                        {'success': True, 'data': {'workspace_id': ws_id, 'capability': cap}},
                        etag=f'"{gen}"',
                    )
                    return

                if len(parts) == 3 and parts[:2] == ['composable', 'grants']:
                    gid = parts[2]
                    with parent._lock:
                        parent.grants.pop(gid, None)
                        parent.revoked_grants.append(gid)
                    self._send(200, {'success': True, 'data': {'grant_id': gid, 'revoked': True}})
                    return
                if len(parts) == 3 and parts[:2] == ['composable', 'workspaces']:
                    ws_id = parts[2]
                    with parent._lock:
                        removed = parent.workspaces.pop(ws_id, None)
                        if removed is None:
                            self._send(404, {'success': False, 'message': 'not found'})
                            return
                        parent.destroyed_workspaces.append(ws_id)
                    self._send(200, {'success': True, 'data': {'id': ws_id}})
                    return
                self._send(404, {'success': False, 'message': 'not found'})

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.server.server_address[1]
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f'http://127.0.0.1:{self.port}'

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class SandboxBoundaryIntegrationTest(unittest.TestCase):
    def test_ssrf_url_validation_and_deterministic_workspace_ids(self) -> None:
        self.assertEqual(validate_sandbox_base_url('http://127.0.0.1:8081/'), 'http://127.0.0.1:8081')
        self.assertEqual(validate_sandbox_base_url('https://sandbox.internal.example'), 'https://sandbox.internal.example')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('http://169.254.169.254')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('https://169.254.169.254')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('https://0.0.0.0:8081')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('https://sandbox.internal.example?foo=1')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('http://example.com:8081')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('https://user:pass@sandbox.example.com')
        with self.assertRaises(ValueError):
            validate_sandbox_base_url('file:///etc/passwd')

        # Grant redeem URL XSS/SSRF guard
        self.assertEqual(
            validate_sandbox_grant_url('https://sandbox.example/redeem/g1?token=abc'),
            'https://sandbox.example/redeem/g1?token=abc',
        )
        self.assertEqual(
            validate_sandbox_grant_url('http://127.0.0.1:8081/redeem/g1'),
            'http://127.0.0.1:8081/redeem/g1',
        )
        for bad_url in ('javascript:alert(1)', 'data:text/html,<script>1</script>', 'http://evil.example/r'):
            with self.assertRaises(ValueError):
                validate_sandbox_grant_url(bad_url)

        # Length-prefixed workspace ID derivation prevents delimiter collisions
        self.assertNotEqual(
            derive_sandbox_workspace_id('a:b', 'c'),
            derive_sandbox_workspace_id('a', 'b:c'),
        )

        id_a = derive_sandbox_workspace_id('acme', 'sess-1')
        id_b = derive_sandbox_workspace_id('globex', 'sess-1')
        self.assertTrue(id_a.startswith('vrn-'))
        self.assertNotEqual(id_a, id_b)
        self.assertEqual(id_a, derive_sandbox_workspace_id('acme', 'sess-1'))

    def test_unconfigured_sandbox_fails_closed_honestly(self) -> None:
        adapter = UnconfiguredSandboxAdapter()
        self.assertFalse(adapter.is_configured())
        health = adapter.health()
        self.assertFalse(health['configured'])
        self.assertFalse(health['reachable'])
        with self.assertRaises(SandboxBoundaryError) as ctx:
            adapter.create_workspace('vrn-123', ['coding'])
        self.assertEqual(ctx.exception.status_code, 503)
        self.assertEqual(ctx.exception.error_code, 'sandbox-not-configured')

    def test_end_to_end_sig_v2_sandbox_lifecycle_isolation_and_bp03r2_teardown(self) -> None:
        mock = _MockShellEchoSandboxServer(expected_bearer='test-sandbox-secret-token')
        mock.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                secret = 'veronica-test-hmac-secret-0123456789'
                adapter = ShellEchoSandboxAdapter(mock.base_url, bearer_token='test-sandbox-secret-token')
                runtime = MultiTenantPlatformRuntime(Path(tmp), sandbox_provider=adapter)
                try:
                    verifier = HmacSignatureAdapter(
                        InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
                    )
                    asgi = MultiTenantAsgiAdapter(runtime, signature_verifier=verifier)

                    def call_signed(
                        method: str,
                        path: str,
                        tenant: str,
                        principal: str,
                        body: dict | None = None,
                        *,
                        sig_version: int = 2,
                    ):
                        raw = json.dumps(body, separators=(',', ':')).encode('utf-8') if body is not None else b''
                        caller_hdrs = {
                            'X-Veronica-Tenant-Id': tenant,
                            'X-Veronica-Principal-Id': principal,
                        }
                        if raw:
                            caller_hdrs['Content-Type'] = 'application/json; charset=utf-8'
                        sig_hdrs = sign_interservice_headers(
                            secret,
                            method,
                            path,
                            raw,
                            extra_headers=caller_hdrs,
                            sig_version=sig_version,
                        )
                        hdrs = {**caller_hdrs, **sig_hdrs}
                        req = HttpAdapterRequest(
                            method=method,
                            path=path,
                            headers=tuple((k.lower(), v) for k, v in hdrs.items()),
                            body=raw,
                        )
                        resp = asgi.handle_request(req)
                        return resp.status_code, json.loads(resp.body.decode('utf-8'))

                    def call_v2(method: str, path: str, tenant: str, principal: str, body: dict | None = None):
                        return call_signed(method, path, tenant, principal, body, sig_version=2)

                    # 0. Sig v1 must be rejected on sandbox endpoints (Sig v2 required!)
                    st_v1, _ = call_signed('GET', '/v1/tenants/acme/sandbox/capabilities', 'acme', 'alice', sig_version=1)
                    self.assertEqual(st_v1, 401)

                    # 1. Issue grants & sessions for alice and bob in tenant acme
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/grants',
                        'acme',
                        'alice',
                        {'grant_id': 'g-alice', 'principal_id': 'alice', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 10000},
                    )
                    self.assertEqual(st, 200)
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions',
                        'acme',
                        'alice',
                        {'session_id': 'sess-a1', 'grant_id': 'g-alice'},
                    )
                    self.assertEqual(st, 200)

                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/grants',
                        'acme',
                        'bob',
                        {'grant_id': 'g-bob', 'principal_id': 'bob', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 10000},
                    )
                    self.assertEqual(st, 200)
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions',
                        'acme',
                        'bob',
                        {'session_id': 'sess-b1', 'grant_id': 'g-bob'},
                    )
                    self.assertEqual(st, 200)

                    # 2. Discover sandbox capabilities (must not leak internal base_url)
                    st, cap_data = call_v2('GET', '/v1/tenants/acme/sandbox/capabilities', 'acme', 'alice')
                    self.assertEqual(st, 200)
                    self.assertTrue(cap_data['sandbox']['configured'])
                    self.assertTrue(cap_data['sandbox']['reachable'])
                    self.assertNotIn('base_url', cap_data['sandbox'])
                    self.assertEqual(len(cap_data['capabilities']), 4)

                    # 2b. Capabilities fan-out cap (>16 distinct capabilities rejected)
                    st_cap_dos, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox',
                        'acme',
                        'alice',
                        {'capabilities': [f'cap-{i}' for i in range(20)]},
                    )
                    self.assertEqual(st_cap_dos, 400)

                    # 3. Inspect unattached session sandbox
                    st, sb_state = call_v2('GET', '/v1/tenants/acme/agent/sessions/sess-a1/sandbox', 'acme', 'alice')
                    self.assertEqual(st, 200)
                    self.assertFalse(sb_state['attached'])

                    # 4. Provision sandbox workspace + hot-attach desktop slot + run bounded exec
                    st, prov = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox',
                        'acme',
                        'alice',
                        {'capabilities': ['coding']},
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(prov['attached'])
                    ws_id = prov['workspace_id']
                    self.assertEqual(ws_id, derive_sandbox_workspace_id('acme', 'sess-a1'))

                    st, ensured = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox/capabilities/desktop/ensure',
                        'acme',
                        'alice',
                        {'access_mode': 'view'},
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(ensured['ensured']['attached'])
                    self.assertEqual(ensured['capability'], 'desktop')

                    st, exec_res = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox/exec',
                        'acme',
                        'alice',
                        {'command': 'python3 --version', 'capability': 'coding', 'timeout_seconds': 15},
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(exec_res['exec']['result']['stdout'], 'ran:python3 --version\n')

                    # 5. Issue Web Gateway grant for desktop slot
                    st, grant_res = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox/grants',
                        'acme',
                        'alice',
                        {'capability': 'desktop', 'access_mode': 'view', 'auto_attach': True},
                    )
                    self.assertEqual(st, 200)
                    grant_id = grant_res['grant']['grant_id']
                    self.assertTrue(grant_id.startswith('grt-'))

                    # 6. Cross-principal / cross-session isolation checks (fail-closed 403!)
                    st, _ = call_v2(
                        'GET',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox',
                        'acme',
                        'bob',
                    )
                    self.assertEqual(st, 403)

                    st, err_idor = call_v2(
                        'DELETE',
                        f'/v1/tenants/acme/agent/sessions/sess-b1/sandbox/grants/{grant_id}',
                        'acme',
                        'bob',
                    )
                    self.assertEqual(st, 403)
                    self.assertEqual(err_idor['error'], 'sandbox-grant-not-owned-by-session')

                    # 6b. Detach hot-attached desktop slot cleanly (and reject cross-principal detach)
                    st, _ = call_v2(
                        'DELETE',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox/capabilities/desktop',
                        'acme',
                        'bob',
                    )
                    self.assertEqual(st, 403)
                    st, det_res = call_v2(
                        'DELETE',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox/capabilities/desktop',
                        'acme',
                        'alice',
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(det_res['capability'], 'desktop')
                    st, sb_after_detach = call_v2(
                        'GET',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox',
                        'acme',
                        'alice',
                    )
                    self.assertEqual(st, 200)
                    self.assertNotIn('desktop', [s['capability'] for s in sb_after_detach['workspace']['slots']])

                    # 7. BP03R2 session erasure automatically revokes active grants & destroys sandbox workspace!
                    st, del_res = call_v2(
                        'DELETE',
                        '/v1/tenants/acme/agent/sessions/sess-a1',
                        'acme',
                        'alice',
                        {'reason': 'bp03r2-teardown-test'},
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(del_res['sandbox_teardown'], 'destroyed')
                    self.assertIn(grant_id, mock.revoked_grants)
                    self.assertIn(ws_id, mock.destroyed_workspaces)

                    # 8. Erased session cannot provision a new sandbox
                    st, err_erased = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-a1/sandbox',
                        'acme',
                        'alice',
                        {'capabilities': ['coding']},
                    )
                    self.assertEqual(st, 403)
                    self.assertEqual(err_erased['error'], 'sandbox-session-erased')

                    # 9. Revoked agent grant blocks sandbox exec/provision while allowing teardown
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-b1/sandbox',
                        'acme',
                        'bob',
                        {'capabilities': ['coding']},
                    )
                    self.assertEqual(st, 200)
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/grants/g-bob/revoke',
                        'acme',
                        'bob',
                        {},
                    )
                    self.assertEqual(st, 200)
                    st, err_rev = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-b1/sandbox/exec',
                        'acme',
                        'bob',
                        {'command': 'echo blocked'},
                    )
                    self.assertEqual(st, 403)
                    self.assertEqual(err_rev['error'], 'sandbox-grant-revoked')
                    st, tear_b = call_v2(
                        'DELETE',
                        '/v1/tenants/acme/agent/sessions/sess-b1/sandbox',
                        'acme',
                        'bob',
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(tear_b['destroyed'])

                    # 10. Expired short-lived sandbox grants are pruned and do not permanently exhaust the 32-grant cap
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/grants',
                        'acme',
                        'alice',
                        {'grant_id': 'g-alice-exp', 'principal_id': 'alice', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 10000},
                    )
                    self.assertEqual(st, 200)
                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions',
                        'acme',
                        'alice',
                        {'session_id': 'sess-exp', 'grant_id': 'g-alice-exp'},
                    )
                    self.assertEqual(st, 200)
                    with runtime._sandbox_grants_lock:
                        runtime._sandbox_session_grants[('acme', 'sess-exp')] = {
                            f'grant-old-{i}': 1.0 for i in range(32)
                        }
                    st, fresh_grant = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-exp/sandbox/grants',
                        'acme',
                        'alice',
                        {'capability': 'browser', 'access_mode': 'view', 'auto_attach': True},
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(bool(fresh_grant['grant']['grant_id']))
                    with runtime._sandbox_grants_lock:
                        self.assertEqual(
                            set(runtime._sandbox_session_grants[('acme', 'sess-exp')].keys()),
                            {fresh_grant['grant']['grant_id']},
                        )

                    # 11. Network policy discovery (`mode`, `denied_hosts`), explicit selection, and fail-closed unknown ref
                    st, cap_info = call_v2('GET', '/v1/tenants/acme/sandbox/capabilities', 'acme', 'alice')
                    self.assertEqual(st, 200)
                    policies = cap_info.get('network_policies', [])
                    self.assertEqual([p['ref'] for p in policies], ['public-research', 'dev-approved-web'])
                    self.assertEqual(policies[0]['mode'], 'public_web')
                    self.assertEqual(policies[0]['denied_hosts'], ['internal.example.com'])

                    st, _ = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions',
                        'acme',
                        'alice',
                        {'session_id': 'sess-np', 'grant_id': 'g-alice-exp'},
                    )
                    self.assertEqual(st, 200)
                    st, bad_np = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-np/sandbox',
                        'acme',
                        'alice',
                        {'capabilities': ['coding'], 'network_policy_ref': 'nonexistent-policy'},
                    )
                    self.assertEqual(st, 400)
                    self.assertIn('sandbox-unknown-network-policy-ref', bad_np['error'])

                    st, ok_np = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-np/sandbox',
                        'acme',
                        'alice',
                        {'capabilities': ['coding'], 'network_policy_ref': 'public-research'},
                    )
                    self.assertEqual(st, 200)
                    self.assertEqual(ok_np['workspace'].get('network_policy_ref'), 'public-research')
                finally:
                    runtime.close()
        finally:
            mock.close()

    def test_read_workspace_file_chunks_large_utf8_within_exec_stdout_cap(self) -> None:
        """Reading >160 KiB files chunks safely under 256 KiB exec stdout cap and preserves truncated UTF-8."""
        import base64
        import shlex
        from veronica.adapters.sandbox_boundary import (
            MAX_FILE_READ_BYTES,
            ShellEchoSandboxAdapter,
            _READ_CHUNK_RAW_BYTES,
        )

        # Build a 300 KiB Chinese UTF-8 payload (3 bytes/char) so truncation at 256 KiB lands mid-codepoint.
        payload = ('你好世界\n' * 25_000).encode('utf-8')
        self.assertGreater(len(payload), MAX_FILE_READ_BYTES)
        calls: list[tuple[int, int]] = []

        provider = ShellEchoSandboxAdapter(
            base_url='http://127.0.0.1:1',
            bearer_token='tok-test',
        )

        def fake_exec(ws_id: str, command: str, **kwargs: Any) -> dict:
            tokens = shlex.split(command)
            off = int(tokens[-2])
            lim = int(tokens[-1])
            calls.append((off, lim))
            self.assertLessEqual(lim, _READ_CHUNK_RAW_BYTES)
            chunk = payload[off : off + lim]
            more = (off + lim) < len(payload)
            stdout = json.dumps({
                'path': tokens[-3],
                'exists': True,
                'size': len(payload),
                'more': more,
                'content_base64': base64.b64encode(chunk).decode('ascii'),
            })
            # Guarantee every chunk's JSON stdout fits strictly below sandbox's 256 KiB exec output ceiling.
            self.assertLess(len(stdout.encode('utf-8')), 256 * 1024)
            return {'result': {'exit_code': 0, 'stdout': stdout, 'stderr': ''}}

        provider.exec_in_workspace = fake_exec  # type: ignore[method-assign]
        res = provider.read_workspace_file('ws-large', '/mnt/user-data/workspace/big.html')
        self.assertEqual(len(calls), 2)
        self.assertTrue(res['truncated'])
        self.assertEqual(res['size'], len(payload))
        self.assertTrue(res['is_text'])
        self.assertIsInstance(res['content'], str)
        self.assertTrue(res['content'].startswith('你好世界'))

    def test_read_workspace_file_preview_cap_reads_large_binary_up_to_1mib(self) -> None:
        """Preview reads with max_bytes up to 1 MiB stream intact across 160 KiB chunks and clamp safely."""
        import base64
        import shlex
        from veronica.adapters.sandbox_boundary import (
            MAX_PREVIEW_FILE_READ_BYTES,
            ShellEchoSandboxAdapter,
            _READ_CHUNK_RAW_BYTES,
        )

        # 400 KiB synthetic PNG-like binary payload (>256 KiB default tool cap, <1 MiB preview cap)
        payload = b'\x89PNG\r\n\x1a\n' + (bytes(range(256)) * 1600)
        self.assertGreater(len(payload), 256 * 1024)
        self.assertLess(len(payload), MAX_PREVIEW_FILE_READ_BYTES)
        calls: list[tuple[int, int]] = []

        provider = ShellEchoSandboxAdapter(
            base_url='http://127.0.0.1:1',
            bearer_token='tok-test',
        )

        def fake_exec(ws_id: str, command: str, **kwargs: Any) -> dict:
            tokens = shlex.split(command)
            off = int(tokens[-2])
            lim = int(tokens[-1])
            calls.append((off, lim))
            self.assertLessEqual(lim, _READ_CHUNK_RAW_BYTES)
            chunk = payload[off : off + lim]
            more = (off + lim) < len(payload)
            stdout = json.dumps({
                'path': tokens[-3],
                'exists': True,
                'size': len(payload),
                'more': more,
                'content_base64': base64.b64encode(chunk).decode('ascii'),
            })
            self.assertLess(len(stdout.encode('utf-8')), 256 * 1024)
            return {'result': {'exit_code': 0, 'stdout': stdout, 'stderr': ''}}

        provider.exec_in_workspace = fake_exec  # type: ignore[method-assign]
        res = provider.read_workspace_file(
            'ws-preview-bin',
            '/mnt/user-data/workspace/chart.png',
            max_bytes=MAX_PREVIEW_FILE_READ_BYTES,
        )
        self.assertEqual(len(calls), 3)
        self.assertFalse(res['truncated'])
        self.assertFalse(res['is_text'])
        self.assertIsNone(res['content'])
        self.assertEqual(base64.b64decode(res['content_base64']), payload)

        # Oversized requests clamp to MAX_PREVIEW_FILE_READ_BYTES (1 MiB)
        giant = b'\xff' * (MAX_PREVIEW_FILE_READ_BYTES + 1024)
        payload = giant
        calls.clear()
        clamped = provider.read_workspace_file(
            'ws-preview-bin',
            '/mnt/user-data/workspace/giant.bin',
            max_bytes=MAX_PREVIEW_FILE_READ_BYTES * 5,
        )
        self.assertTrue(clamped['truncated'])
        self.assertEqual(len(base64.b64decode(clamped['content_base64'])), MAX_PREVIEW_FILE_READ_BYTES)


if __name__ == '__main__':
    unittest.main()
