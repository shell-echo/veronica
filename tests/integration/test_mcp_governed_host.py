"""Integration tests for CT721 pure-stdlib MCP JSON-RPC 2.0 governed tool host."""

from __future__ import annotations

import asyncio
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest import mock
from urllib import error as urlerror, request as urlrequest

from veronica.adapters.http_boundary import MultiTenantAsgiAdapter
from veronica.adapters.mcp_server_boundary import (
    JSONRPC_GOVERNANCE_DENIED,
    JSONRPC_INVALID_PARAMS,
    JSONRPC_INVALID_REQUEST,
    JSONRPC_METHOD_NOT_FOUND,
    JSONRPC_PARSE_ERROR,
    MCP_PROTOCOL_VERSION,
    serve_mcp_stdio_streams,
)
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    _make_multitenant_handler,
    verify_module_audit_snapshot,
)


async def _asgi_post(app: MultiTenantAsgiAdapter, path: str, headers: dict, body_bytes: bytes) -> tuple:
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

    raw_headers = [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in headers.items()]
    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'method': 'POST',
        'path': path,
        'query_string': b'',
        'headers': raw_headers,
    }
    await app(scope, receive, send)
    raw = b''.join(chunks)
    return status_holder['status'], (json.loads(raw.decode('utf-8')) if raw else None)


def _http_post(url: str, headers: dict, body_bytes: bytes) -> tuple:
    req = urlrequest.Request(url, data=body_bytes, headers=headers, method='POST')
    try:
        with urlrequest.urlopen(req, timeout=5) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw.decode('utf-8')) if raw else None)
    except urlerror.HTTPError as exc:
        raw = exc.read()
        exc.close()
        return exc.code, (json.loads(raw.decode('utf-8')) if raw else None)


class TestMcpGovernedHost(unittest.TestCase):
    def test_mcp_http_asgi_rbac_b08_lifecycle_sandbox_and_audit(self) -> None:
        secret = 'ct721-mcp-hmac-secret-0123456789abcdef'
        rbac = StaticTenantRbacPolicy({
            'tenant-mcp': {
                'mod-op': ('module_operator',),
                'aud-1': ('auditor',),
            }
        })

        def _sign(path: str, payload: object, principal: str) -> tuple:
            raw = json.dumps(payload).encode('utf-8')
            hdrs = sign_interservice_headers(
                secret, 'POST', path, raw,
                extra_headers={'X-Veronica-Tenant-Id': 'tenant-mcp', 'X-Veronica-Principal-Id': principal},
            )
            hdrs['Content-Type'] = 'application/json'
            return hdrs, raw

        with TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            jail = tmp_root / 'jail'
            jail.mkdir()
            (jail / 'guide.txt').write_text('Veronica MCP Governed Host\nMCP_MARKER_721\n', encoding='utf-8')
            (jail / '.env').write_text('SECRET=NEVER\n', encoding='utf-8')

            rt = MultiTenantPlatformRuntime(tmp_root / 'rt', rbac_policy=rbac)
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
                mcp_path = '/v1/tenants/tenant-mcp/mcp'
                base_url = f'http://127.0.0.1:{port}{mcp_path}'

                # 1. Unauthenticated request rejected 401
                st_401, _ = _http_post(base_url, {'Content-Type': 'application/json'}, b'{"jsonrpc":"2.0","id":1,"method":"ping"}')
                self.assertEqual(st_401, 401)

                # 1b. P1-1 regression: cross-tenant caller MUST get 403 even on empty body or list-params notification
                victim_path = '/v1/tenants/tenant-victim/mcp'
                for bad_raw in (
                    b'',
                    b'{"jsonrpc":"2.0","method":"notifications/initialized","params":[]}',
                    b'{"jsonrpc":"1.0","id":1,"method":"ping"}',
                ):
                    hdrs_ct = sign_interservice_headers(
                        secret, 'POST', victim_path, bad_raw,
                        extra_headers={'X-Veronica-Tenant-Id': 'tenant-mcp', 'X-Veronica-Principal-Id': 'mod-op'},
                    )
                    hdrs_ct['Content-Type'] = 'application/json'
                    st_ct, _ = asyncio.run(_asgi_post(asgi, victim_path, hdrs_ct, bad_raw))
                    self.assertEqual(st_ct, 403, msg=f'expected 403 for cross-tenant payload {bad_raw!r}')

                # 2. initialize + notification (202 empty body) + ping over HTTP & ASGI
                h_init, b_init = _sign(mcp_path, {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2024-11-05'}}, 'mod-op')
                st_i, res_i = _http_post(base_url, h_init, b_init)
                self.assertEqual(st_i, 200)
                self.assertEqual(res_i['result']['protocolVersion'], '2024-11-05')
                self.assertFalse(res_i['result']['_meta']['maturity']['formal_contract_gate_passed'])

                h_notif, b_notif = _sign(mcp_path, {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, 'mod-op')
                st_n_http, body_n_http = _http_post(base_url, h_notif, b_notif)
                self.assertEqual(st_n_http, 202)
                self.assertIsNone(body_n_http)

                h_notif2, b_notif2 = _sign(mcp_path, {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, 'mod-op')
                st_n_asgi, body_n_asgi = asyncio.run(_asgi_post(asgi, mcp_path, h_notif2, b_notif2))
                self.assertEqual(st_n_asgi, 202)
                self.assertIsNone(body_n_asgi)

                # 3. tools/list returns ZERO tools before B08 admission
                h_l0, b_l0 = _sign(mcp_path, {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'}, 'mod-op')
                st_l0, res_l0 = asyncio.run(_asgi_post(asgi, mcp_path, h_l0, b_l0))
                self.assertEqual(st_l0, 200)
                self.assertEqual(res_l0['result']['tools'], [])

                # 4. Calling unadmitted module fails closed with JSON-RPC -32003
                h_un, b_un = _sign(mcp_path, {
                    'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call',
                    'params': {'name': 'echo_governed_module', 'arguments': {'message': 'hi'}},
                }, 'mod-op')
                st_un, res_un = asyncio.run(_asgi_post(asgi, mcp_path, h_un, b_un))
                self.assertEqual(st_un, 200)
                self.assertEqual(res_un['error']['code'], JSONRPC_GOVERNANCE_DENIED)
                self.assertIn('module-not-admitted', res_un['error']['message'])

                # 5. Admit workspace_search_module & json_policy_eval_module -> visible in tools/list
                rt.admit_module('tenant-mcp', 'mod-op', 'tenant-mcp', 'workspace_search_module')
                rt.admit_module('tenant-mcp', 'mod-op', 'tenant-mcp', 'json_policy_eval_module')
                h_l1, b_l1 = _sign(mcp_path, {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/list'}, 'mod-op')
                st_l1, res_l1 = _http_post(base_url, h_l1, b_l1)
                self.assertEqual(st_l1, 200)
                tool_names = [x['name'] for x in res_l1['result']['tools']]
                self.assertEqual(tool_names, ['json_policy_eval_module', 'workspace_search_module'])

                # 6. tools/call on both sandboxed B08 modules + sandbox escape blocked with isError=True
                with mock.patch.dict(os.environ, {'VERONICA_WORKSPACE_SEARCH_ROOT': str(jail)}):
                    h_ws, b_ws = _sign(mcp_path, {
                        'jsonrpc': '2.0', 'id': 'call-1', 'method': 'tools/call',
                        'params': {'name': 'workspace_search_module', 'arguments': {'action': 'search', 'query': 'MCP_MARKER_721'}},
                    }, 'mod-op')
                    st_ws, res_ws = _http_post(base_url, h_ws, b_ws)
                    self.assertEqual(st_ws, 200)
                    self.assertFalse(res_ws['result']['isError'])
                    self.assertEqual(res_ws['result']['structuredContent']['match_count'], 1)
                    self.assertTrue(res_ws['result']['_meta']['response_digest'].startswith('sha256:'))

                    h_esc, b_esc = _sign(mcp_path, {
                        'jsonrpc': '2.0', 'id': 'call-esc', 'method': 'tools/call',
                        'params': {'name': 'workspace_search_module', 'arguments': {'action': 'read', 'path': '.env'}},
                    }, 'mod-op')
                    st_esc, res_esc = asyncio.run(_asgi_post(asgi, mcp_path, h_esc, b_esc))
                    self.assertEqual(st_esc, 200)
                    self.assertTrue(res_esc['result']['isError'])
                    self.assertIn('workspace-search-sensitive-path-blocked', res_esc['result']['content'][0]['text'])

                h_jp, b_jp = _sign(mcp_path, {
                    'jsonrpc': '2.0', 'id': 'call-2', 'method': 'tools/call',
                    'params': {'name': 'json_policy_eval_module', 'arguments': {'action': 'digest', 'document': {'k': 1}}},
                }, 'mod-op')
                st_jp, res_jp = asyncio.run(_asgi_post(asgi, mcp_path, h_jp, b_jp))
                self.assertEqual(st_jp, 200)
                self.assertFalse(res_jp['result']['isError'])
                self.assertTrue(res_jp['result']['structuredContent']['document_digest'].startswith('sha256:'))

                # 7. RBAC: auditor can tools/list (200) but tools/call fails closed HTTP 403
                h_al, b_al = _sign(mcp_path, {'jsonrpc': '2.0', 'id': 10, 'method': 'tools/list'}, 'aud-1')
                st_al, _ = asyncio.run(_asgi_post(asgi, mcp_path, h_al, b_al))
                self.assertEqual(st_al, 200)
                h_ac, b_ac = _sign(mcp_path, {
                    'jsonrpc': '2.0', 'id': 11, 'method': 'tools/call',
                    'params': {'name': 'json_policy_eval_module', 'arguments': {'action': 'digest', 'document': {'k': 1}}},
                }, 'aud-1')
                st_ac, res_ac = asyncio.run(_asgi_post(asgi, mcp_path, h_ac, b_ac))
                self.assertEqual(st_ac, 403)
                self.assertIn('rbac-permission-denied:module:invoke', res_ac['error'])

                # 8. Deprecating & revoking modules immediately removes them from tools/list and blocks tools/call (-32003)
                rt.admit_module('tenant-mcp', 'mod-op', 'tenant-mcp', 'echo_governed_module')
                # P2-2 regression: active echo_governed_module invalid input returns MCP isError=True (NOT -32003)
                h_ebad, b_ebad = _sign(mcp_path, {
                    'jsonrpc': '2.0', 'id': 119, 'method': 'tools/call',
                    'params': {'name': 'echo_governed_module', 'arguments': {'message': ''}},
                }, 'mod-op')
                st_ebad, res_ebad = asyncio.run(_asgi_post(asgi, mcp_path, h_ebad, b_ebad))
                self.assertEqual(st_ebad, 200)
                self.assertNotIn('error', res_ebad)
                self.assertTrue(res_ebad['result']['isError'])
                self.assertIn('module-message-invalid', res_ebad['result']['content'][0]['text'])

                rt.deprecate_module('tenant-mcp', 'mod-op', 'tenant-mcp', 'echo_governed_module')
                h_dep, b_dep = _sign(mcp_path, {
                    'jsonrpc': '2.0', 'id': 120, 'method': 'tools/call',
                    'params': {'name': 'echo_governed_module', 'arguments': {'message': 'hi'}},
                }, 'mod-op')
                _, res_dep = asyncio.run(_asgi_post(asgi, mcp_path, h_dep, b_dep))
                self.assertEqual(res_dep['error']['code'], JSONRPC_GOVERNANCE_DENIED)

                rt.revoke_module('tenant-mcp', 'mod-op', 'tenant-mcp', 'workspace_search_module')
                h_l2, b_l2 = _sign(mcp_path, {'jsonrpc': '2.0', 'id': 12, 'method': 'tools/list'}, 'mod-op')
                _, res_l2 = asyncio.run(_asgi_post(asgi, mcp_path, h_l2, b_l2))
                self.assertEqual([x['name'] for x in res_l2['result']['tools']], ['json_policy_eval_module'])

                h_rv, b_rv = _sign(mcp_path, {
                    'jsonrpc': '2.0', 'id': 13, 'method': 'tools/call',
                    'params': {'name': 'workspace_search_module', 'arguments': {'action': 'list'}},
                }, 'mod-op')
                _, res_rv = asyncio.run(_asgi_post(asgi, mcp_path, h_rv, b_rv))
                self.assertEqual(res_rv['error']['code'], JSONRPC_GOVERNANCE_DENIED)

                # 9. JSON-RPC negative protocol validations (including float id, empty body, batch array)
                for bad_req, exp_code in (
                    ({'jsonrpc': '1.0', 'id': 1, 'method': 'ping'}, JSONRPC_INVALID_REQUEST),
                    ({'jsonrpc': '2.0', 'id': True, 'method': 'ping'}, JSONRPC_INVALID_REQUEST),
                    ({'jsonrpc': '2.0', 'id': 1.5, 'method': 'ping'}, JSONRPC_INVALID_REQUEST),
                    ({'jsonrpc': '2.0', 'id': 2, 'method': 'unknown/op'}, JSONRPC_METHOD_NOT_FOUND),
                    ({'jsonrpc': '2.0', 'id': 3, 'method': 'ping', 'params': ['bad']}, JSONRPC_INVALID_PARAMS),
                    ({'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': '../etc', 'arguments': {}}}, JSONRPC_INVALID_PARAMS),
                ):
                    hb, bb = _sign(mcp_path, bad_req, 'mod-op')
                    st_e, res_e = asyncio.run(_asgi_post(asgi, mcp_path, hb, bb))
                    self.assertEqual(st_e, 200)
                    self.assertEqual(res_e['error']['code'], exp_code, msg=res_e)

                # Empty body -> parsed as {} -> JSON-RPC -32600; JSON array -> 400 from ASGI body validator
                h_empty = sign_interservice_headers(
                    secret, 'POST', mcp_path, b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'tenant-mcp', 'X-Veronica-Principal-Id': 'mod-op'},
                )
                st_emp, res_emp = asyncio.run(_asgi_post(asgi, mcp_path, h_empty, b''))
                self.assertEqual(st_emp, 200)
                self.assertEqual(res_emp['error']['code'], JSONRPC_INVALID_REQUEST)

                h_arr, b_arr = _sign(mcp_path, [], 'mod-op')
                st_arr, _ = asyncio.run(_asgi_post(asgi, mcp_path, h_arr, b_arr))
                self.assertEqual(st_arr, 400)

                # 10. Module audit snapshot remains tamper-evident and verified
                snap = rt.get_module_audit_snapshot('tenant-mcp', 'aud-1', 'tenant-mcp')
                self.assertTrue(verify_module_audit_snapshot(snap)['verified'])
            finally:
                server.shutdown()
                server.server_close()
                t.join(timeout=5)
                rt.close()

    def test_mcp_stdio_subprocess_and_frame_size_limit(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            jail = tmp_root / 'jail'
            jail.mkdir()
            (jail / 'note.txt').write_text('STDIO_MCP_OK_721\n', encoding='utf-8')

            env = dict(os.environ)
            env['PYTHONPATH'] = str(Path(__file__).resolve().parents[2] / 'src')
            env['VERONICA_WORKSPACE_SEARCH_ROOT'] = str(jail)

            frames = [
                json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': MCP_PROTOCOL_VERSION}}),
                json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}),
                json.dumps({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'}),
                json.dumps({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'workspace_search_module', 'arguments': {'action': 'search', 'query': 'STDIO_MCP_OK_721'}}}),
                '{malformed json',
            ]
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'serve-mcp',
                    '--data-dir', str(tmp_root / 'mcp_data'),
                    '--tenant-id', 'tenant-stdio',
                    '--principal-id', 'principal-stdio',
                    '--admit', 'workspace_search_module',
                    '--admit', 'json_policy_eval_module',
                ],
                input=('\n'.join(frames) + '\n').encode('utf-8'),
                capture_output=True,
                env=env,
                timeout=20,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr.decode('utf-8', errors='replace'))
            out_lines = [ln for ln in proc.stdout.decode('utf-8').splitlines() if ln.strip()]
            # 4 responses (notification produces 0 lines!)
            self.assertEqual(len(out_lines), 4, msg=out_lines)
            r1, r2, r3, r4 = [json.loads(ln) for ln in out_lines]
            self.assertEqual(r1['id'], 1)
            self.assertEqual(r1['result']['protocolVersion'], MCP_PROTOCOL_VERSION)
            self.assertEqual([t['name'] for t in r2['result']['tools']], ['json_policy_eval_module', 'workspace_search_module'])
            self.assertEqual(r3['id'], 3)
            self.assertFalse(r3['result']['isError'])
            self.assertEqual(r3['result']['structuredContent']['match_count'], 1)
            self.assertEqual(r4['error']['code'], JSONRPC_PARSE_ERROR)

            # P2-1 regression: cold restart with same --data-dir and repeated --admit MUST be idempotent
            proc_restart = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'serve-mcp',
                    '--data-dir', str(tmp_root / 'mcp_data'),
                    '--tenant-id', 'tenant-stdio',
                    '--principal-id', 'principal-stdio',
                    '--admit', 'workspace_search_module',
                    '--admit', 'workspace_search_module',
                ],
                input=(json.dumps({'jsonrpc': '2.0', 'id': 77, 'method': 'tools/list'}) + '\n').encode('utf-8'),
                capture_output=True,
                env=env,
                timeout=20,
                check=False,
            )
            self.assertEqual(proc_restart.returncode, 0, msg=proc_restart.stderr.decode('utf-8', errors='replace'))
            r_restart = json.loads(proc_restart.stdout.decode('utf-8').strip())
            self.assertEqual([t['name'] for t in r_restart['result']['tools']], ['json_policy_eval_module', 'workspace_search_module'])

            # Revoking workspace_search_module -> serve-mcp --admit workspace_search_module MUST fail closed
            rt_rev = MultiTenantPlatformRuntime(tmp_root / 'mcp_data')
            try:
                rt_rev.revoke_module('tenant-stdio', 'principal-stdio', 'tenant-stdio', 'workspace_search_module')
            finally:
                rt_rev.close()
            proc_rev = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'serve-mcp',
                    '--data-dir', str(tmp_root / 'mcp_data'),
                    '--tenant-id', 'tenant-stdio',
                    '--principal-id', 'principal-stdio',
                    '--admit', 'workspace_search_module',
                ],
                input=b'',
                capture_output=True,
                env=env,
                timeout=20,
                check=False,
            )
            self.assertNotEqual(proc_rev.returncode, 0)
            self.assertIn('module-cannot-readmit-revoked', proc_rev.stderr.decode('utf-8', errors='replace'))

            # Oversized line (exact boundary, +1 with/without \n), invalid UTF-8, and NaN strict JSON checks
            exact_ok = b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n'  # 41 bytes <= 64
            over_nl = b'{"jsonrpc":"2.0","id":2,"x":"' + b'a' * 35 + b'"}\n'  # 67 bytes > 64 with \n
            over_long = b'{"x":"' + b'b' * 120 + b'"}\n'  # 129 bytes > 64 draining
            bad_utf8 = b'\xff\xfe\n'
            nan_frame = b'{"jsonrpc":"2.0","id":3,"method":"ping","params":{"x":NaN}}\n'
            ok_after = b'{"jsonrpc":"2.0","id":9,"method":"ping"}\n'
            in_buf = io.BytesIO(exact_ok + over_nl + over_long + bad_utf8 + nan_frame + ok_after)
            out_buf = io.BytesIO()
            serve_mcp_stdio_streams(
                in_buf,
                out_buf,
                lambda obj: {'jsonrpc': '2.0', 'id': obj.get('id'), 'result': {}},
                max_line_bytes=64,
            )
            lines = [json.loads(ln) for ln in out_buf.getvalue().decode('utf-8').splitlines()]
            self.assertEqual(len(lines), 6)
            self.assertEqual(lines[0]['id'], 1)
            self.assertEqual(lines[1]['error']['message'], 'mcp-frame-too-large')
            self.assertEqual(lines[2]['error']['message'], 'mcp-frame-too-large')
            self.assertEqual(lines[3]['error']['code'], JSONRPC_PARSE_ERROR)
            self.assertEqual(lines[4]['error']['code'], JSONRPC_PARSE_ERROR)
            self.assertEqual(lines[5]['id'], 9)

    def test_mcp_self_describing_module_protocol_version_matrix(self) -> None:
        import hashlib
        from veronica.module_host import _canonical_digest

        with TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            ext_root = tmp_root / 'ext_mcp'
            mod_dir = ext_root / 'custom_mcp_tool'
            mod_dir.mkdir(parents=True)
            ep = mod_dir / 'module.py'
            ep.write_text('def handle(payload):\n    return {"echo": payload.get("text", "")}\n', encoding='utf-8')
            ep_sha = 'sha256:' + hashlib.sha256(ep.read_bytes()).hexdigest()
            schema = {
                'type': 'object',
                'properties': {'text': {'type': 'string', 'minLength': 1}},
                'required': ['text'],
                'additionalProperties': False,
            }
            annotations = {
                'title': 'Custom MCP Echo',
                'readOnlyHint': True,
                'destructiveHint': False,
                'idempotentHint': True,
                'openWorldHint': False,
            }
            body = {
                'format': 'veronica-module-manifest-v1',
                'module_id': 'custom-mcp-tool',
                'version': '0.2.0',
                'entrypoint': 'module.py',
                'entrypoint_sha256': ep_sha,
                'dependency_ids': [],
                'prototype_only': True,
                'description': 'Custom MCP self-describing tool.',
                'side_effect_level': 'read_only',
                'annotations': annotations,
                'input_schema': schema,
            }
            (mod_dir / 'manifest.json').write_text(
                json.dumps({**body, 'manifest_digest': _canonical_digest(body)}, indent=2),
                encoding='utf-8',
            )

            rt = MultiTenantPlatformRuntime(tmp_root / 'rt_mcp_sd', extra_modules_roots=[ext_root])
            try:
                rt.admit_module('t-sd', 'p-1', 't-sd', 'custom_mcp_tool')
                # 2024-11-05 omits annotations and structuredContent
                r_2024 = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'},
                    protocol_version='2024-11-05',
                )
                t_2024 = r_2024['result']['tools'][0]
                self.assertEqual(t_2024['description'], 'Custom MCP self-describing tool.')
                self.assertEqual(t_2024['inputSchema'], schema)
                self.assertNotIn('annotations', t_2024)

                # 2025-03-26 includes annotations, omits structuredContent
                r_2025_03 = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
                    protocol_version='2025-03-26',
                )
                t_2025_03 = r_2025_03['result']['tools'][0]
                self.assertEqual(t_2025_03['annotations'], annotations)
                c_2025_03 = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'custom_mcp_tool', 'arguments': {'text': 'ok'}}},
                    protocol_version='2025-03-26',
                )
                self.assertNotIn('structuredContent', c_2025_03['result'])

                # 2025-06-18 includes both annotations and structuredContent
                r_2025_06 = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 35, 'method': 'tools/list'},
                    protocol_version='2025-06-18',
                )
                t_2025_06 = r_2025_06['result']['tools'][0]
                self.assertEqual(t_2025_06['description'], 'Custom MCP self-describing tool.')
                self.assertEqual(t_2025_06['inputSchema'], schema)
                self.assertEqual(t_2025_06['annotations'], annotations)
                self.assertEqual(t_2025_06['_meta']['side_effect_level'], 'read_only')
                c_2025_06 = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 36, 'method': 'tools/call', 'params': {'name': 'custom_mcp_tool', 'arguments': {'text': 'mid'}}},
                    protocol_version='2025-06-18',
                )
                self.assertEqual(c_2025_06['result']['structuredContent'], {'echo': 'mid'})

                # 2025-11-25 includes both annotations and structuredContent
                c_2025_11 = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'custom_mcp_tool', 'arguments': {'text': 'ok'}}},
                    protocol_version='2025-11-25',
                )
                self.assertEqual(c_2025_11['result']['structuredContent'], {'echo': 'ok'})

                # Revoking hides it immediately
                rt.revoke_module('t-sd', 'p-1', 't-sd', 'custom_mcp_tool')
                r_after = rt.handle_mcp_jsonrpc(
                    't-sd', 'p-1', 't-sd',
                    {'jsonrpc': '2.0', 'id': 5, 'method': 'tools/list'},
                    protocol_version='2025-11-25',
                )
                self.assertEqual(r_after['result']['tools'], [])
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
