"""Enterprise Control Plane demo: dynamic Model Provider routing, tenant lifecycle & hash-chained audit.

Runs completely offline with Python 3.14+ standard library only (zero external packages).

Usage:
    PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/provider_routing_and_rbac_demo.py
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HMAC_SECRET = 'veronica-cp-example-hmac-secret-0123456789'


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


class _MockOpenAiServer(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        if self.path.endswith('/models'):
            body = json.dumps({'data': [{'id': 'deepseek-chat'}, {'id': 'llama3-8b'}]}).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self) -> None:
        length = int(self.headers.get('Content-Length', '0') or '0')
        req = json.loads(self.rfile.read(length).decode('utf-8') or '{}')
        auth = self.headers.get('Authorization', '')
        tag = 'authenticated-global' if auth else 'keyless-local-override'
        body = json.dumps(
            {
                'id': 'chatcmpl-cp-demo',
                'object': 'chat.completion',
                'model': req.get('model', 'deepseek-chat'),
                'choices': [
                    {
                        'index': 0,
                        'message': {'role': 'assistant', 'content': f'Served via {tag} provider.'},
                        'finish_reason': 'stop',
                    }
                ],
                'usage': {'prompt_tokens': 10, 'completion_tokens': 8, 'total_tokens': 18},
            }
        ).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def sign_v2(
    method: str,
    path: str,
    body_bytes: bytes,
    *,
    principal_id: str,
    tenant_id: str | None = None,
) -> dict[str, str]:
    ts = str(int(time.time()))
    nonce = secrets.token_hex(16)
    body_sha = hashlib.sha256(body_bytes).hexdigest()
    bound_headers: dict[str, str] = {'X-Veronica-Principal-Id': principal_id}
    if tenant_id is not None:
        bound_headers['X-Veronica-Tenant-Id'] = tenant_id
    norm_extra = {k.strip().lower(): v.strip() for k, v in bound_headers.items()}
    signed_headers_val = ','.join(sorted(norm_extra.keys()))
    v2_map = {
        'x-veronica-sig-version': '2',
        'x-veronica-signed-headers': signed_headers_val,
        **norm_extra,
    }
    lines = [
        'veronica-hmac-req-v2',
        method.upper(),
        path,
        ts,
        nonce,
        body_sha,
        *(f'{k}:{v2_map[k]}' for k in sorted(v2_map.keys())),
    ]
    sig = hmac.new(HMAC_SECRET.encode('utf-8'), '\n'.join(lines).encode('utf-8'), hashlib.sha256).hexdigest()
    return {
        'X-Veronica-Sig-Version': '2',
        'X-Veronica-Signed-Headers': signed_headers_val,
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce,
        'X-Veronica-Signature': f'sha256:{sig}',
        **bound_headers,
    }


def call_json(
    base_url: str,
    method: str,
    path: str,
    payload: dict | None = None,
    *,
    principal_id: str,
    tenant_id: str | None = None,
) -> tuple[int, dict]:
    body_bytes = json.dumps(payload, separators=(',', ':')).encode('utf-8') if payload is not None else b''
    headers = sign_v2(method, path, body_bytes, principal_id=principal_id, tenant_id=tenant_id)
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(
        f'{base_url}{path}',
        data=body_bytes if body_bytes else None,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode('utf-8'))


def main() -> None:
    mock = HTTPServer(('127.0.0.1', 0), _MockOpenAiServer)
    mock_port = mock.server_address[1]
    threading.Thread(target=mock.serve_forever, daemon=True).start()

    port = _free_port()
    base = f'http://127.0.0.1:{port}'
    env_key = 'VERONICA_LLM_KEY_DEMO_PROVIDER'

    with tempfile.TemporaryDirectory(prefix='veronica-cp-demo-') as tmpdir:
        tmp = Path(tmpdir)
        data_dir = tmp / 'data'
        data_dir.mkdir()
        rbac_file = tmp / 'rbac.json'
        rbac_file.write_text(
            json.dumps({'format': 'veronica-rbac-policy-v1', 'tenants': {'acme': {'alice': ['tenant_admin']}}}),
            encoding='utf-8',
        )
        plat_file = tmp / 'platform_rbac.json'
        plat_file.write_text(
            json.dumps({'format': 'veronica-platform-admin-policy-v1', 'principals': {'plat-admin': ['platform_admin']}}),
            encoding='utf-8',
        )

        env = os.environ.copy()
        env['VERONICA_INTERSERVICE_SECRET'] = HMAC_SECRET
        env[env_key] = 'demo-provider-bearer-token'
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        proc = subprocess.Popen(
            [
                sys.executable,
                '-B',
                '-m',
                'veronica.cli',
                'serve-multitenant',
                '--data-dir',
                str(data_dir),
                '--host',
                '127.0.0.1',
                '--port',
                str(port),
                '--require-hmac',
                '--rbac-policy-file',
                str(rbac_file),
                '--platform-admin-policy-file',
                str(plat_file),
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

        try:
            for _ in range(160):
                try:
                    with urllib.request.urlopen(f'{base}/health', timeout=1) as resp:
                        if resp.status == 200:
                            break
                except Exception:
                    if proc.poll() is not None:
                        raise RuntimeError(proc.stdout.read().decode('utf-8', 'replace'))
                    time.sleep(0.15)
            else:
                raise RuntimeError('Veronica server did not become healthy within 24s')

            print('=== 1. Register tenant `acme` in Platform Control Plane ===')
            st, tenant = call_json(
                base,
                'POST',
                '/v1/platform/tenants',
                {'tenant_id': 'acme', 'display_name': 'Acme Corp'},
                principal_id='plat-admin',
            )
            print(f'HTTP {st}: state={tenant["tenant"]["state"]} version={tenant["tenant"]["version"]}\n')
            assert st == 201

            print('=== 2. Reject internal secret exfiltration & register global provider (env-var ref only) ===')
            st_bad, err_bad = call_json(
                base,
                'POST',
                '/v1/platform/providers',
                {
                    'provider_id': 'bad-exfil',
                    'display_name': 'Forbidden',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{mock_port}/v1',
                    'api_key_env_var': 'VERONICA_INTERSERVICE_SECRET',
                    'models': ['deepseek-*'],
                },
                principal_id='plat-admin',
            )
            print(f'Forbidden env var rejected -> HTTP {st_bad}: {err_bad["error"]}')
            assert st_bad == 400

            st, _ = call_json(
                base,
                'POST',
                '/v1/platform/providers',
                {
                    'provider_id': 'deepseek-global',
                    'display_name': 'DeepSeek Global',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{mock_port}/v1',
                    'api_key_env_var': env_key,
                    'models': ['deepseek-*'],
                },
                principal_id='plat-admin',
            )
            assert st == 201
            st, probe = call_json(base, 'POST', '/v1/platform/providers/deepseek-global/health', {}, principal_id='plat-admin')
            print(f'Global provider health probe -> HTTP {st}: reachable={probe["probe"]["reachable"]} models={probe["probe"]["model_count"]}\n')
            assert st == 200 and probe['probe']['reachable'] is True

            print('=== 3. Execute tenant turn routed to global provider, then override with keyless tenant provider ===')
            st, _ = call_json(
                base,
                'POST',
                '/v1/tenants/acme/agent/grants',
                {'grant_id': 'g-routing', 'allowed_models': ['deepseek-chat'], 'budget_token_limit': 500},
                principal_id='alice',
                tenant_id='acme',
            )
            assert st == 200
            st, turn1 = call_json(
                base,
                'POST',
                '/v1/tenants/acme/agent/turns',
                {
                    'grant_id': 'g-routing',
                    'work_order_id': 'wo-1',
                    'model': 'deepseek-chat',
                    'messages': [{'role': 'user', 'content': 'hi'}],
                },
                principal_id='alice',
                tenant_id='acme',
            )
            print(f'Turn 1 routed to provider={turn1["response"]["provider_id"]}: {turn1["response"]["content"]}')
            assert st == 200 and turn1['response']['provider_id'] == 'deepseek-global'

            st, _ = call_json(
                base,
                'POST',
                '/v1/platform/providers',
                {
                    'provider_id': 'acme-ollama-override',
                    'display_name': 'Acme Local Override',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{mock_port}/v1',
                    'api_key_env_var': '',
                    'models': ['deepseek-chat'],
                    'tenant_scope': 'acme',
                },
                principal_id='plat-admin',
            )
            assert st == 201
            st, turn2 = call_json(
                base,
                'POST',
                '/v1/tenants/acme/agent/turns',
                {
                    'grant_id': 'g-routing',
                    'work_order_id': 'wo-2',
                    'model': 'deepseek-chat',
                    'messages': [{'role': 'user', 'content': 'hi again'}],
                },
                principal_id='alice',
                tenant_id='acme',
            )
            print(f'Turn 2 routed to provider={turn2["response"]["provider_id"]}: {turn2["response"]["content"]}\n')
            assert st == 200 and turn2['response']['provider_id'] == 'acme-ollama-override'

            print('=== 4. Suspend tenant (HTTP 423) & inspect hash-chained Platform Audit Ledger ===')
            st, _ = call_json(
                base,
                'POST',
                '/v1/platform/tenants/acme/suspend',
                {'expected_version': 1, 'reason': 'incident-containment'},
                principal_id='plat-admin',
            )
            assert st == 200
            st_locked, locked_err = call_json(
                base,
                'POST',
                '/v1/tenants/acme/agent/turns',
                {
                    'grant_id': 'g-routing',
                    'work_order_id': 'wo-3',
                    'model': 'deepseek-chat',
                    'messages': [{'role': 'user', 'content': 'blocked'}],
                },
                principal_id='alice',
                tenant_id='acme',
            )
            print(f'Suspended tenant turn blocked -> HTTP {st_locked}: {locked_err["error"]}')
            assert st_locked == 423

            st, audit = call_json(base, 'GET', '/v1/platform/audit?limit=10', None, principal_id='plat-admin')
            items = audit.get('items', [])
            chain_ok = all(
                items[i]['previous_digest'] == items[i - 1]['event_digest']
                for i in range(1, len(items))
            )
            print(
                f'Platform audit ledger -> HTTP {st}: items={len(items)} '
                f'latest_action={items[-1]["action"] if items else "none"} '
                f'hash_chain_linked={chain_ok}'
            )
            assert st == 200 and len(items) >= 4 and chain_ok
            print('\nDEMO_PASSED: Provider routing, tenant override, suspension (423), and audit chain verified.')
        finally:
            mock.shutdown()
            mock.server_close()
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()


if __name__ == '__main__':
    main()
