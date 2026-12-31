"""End-to-end governed Agent demo: Sig v2 + OpenAI SSE + token budget circuit breaker + cryptographic session erasure.

Runs completely offline with Python 3.14+ standard library only (zero external packages).

Usage:
    PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_openai_sse_demo.py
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
import time
import urllib.error
import urllib.request
from pathlib import Path

HMAC_SECRET = 'veronica-example-hmac-secret-0123456789'


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def sign_v2_headers(
    method: str,
    path_and_query: str,
    body_bytes: bytes,
    *,
    tenant_id: str,
    principal_id: str,
    extra_bound_headers: dict[str, str] | None = None,
) -> dict[str, str]:
    """Compute canonical X-Veronica-Sig-Version: 2 HMAC-SHA256 headers (veronica-hmac-req-v2)."""
    ts = str(int(time.time()))
    nonce = secrets.token_hex(16)
    body_sha = hashlib.sha256(body_bytes).hexdigest()
    bound_headers: dict[str, str] = {
        'X-Veronica-Tenant-Id': tenant_id,
        'X-Veronica-Principal-Id': principal_id,
    }
    if extra_bound_headers:
        bound_headers.update(extra_bound_headers)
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
        path_and_query,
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


def call_api(
    base_url: str,
    method: str,
    path: str,
    payload: dict | None = None,
    *,
    tenant_id: str,
    principal_id: str,
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, str]:
    body_bytes = json.dumps(payload, separators=(',', ':')).encode('utf-8') if payload is not None else b''
    headers = sign_v2_headers(
        method,
        path,
        body_bytes,
        tenant_id=tenant_id,
        principal_id=principal_id,
        extra_bound_headers=extra_headers,
    )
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
            return resp.status, resp.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode('utf-8', errors='replace')


def main() -> None:
    port = _free_port()
    base_url = f'http://127.0.0.1:{port}'
    with tempfile.TemporaryDirectory(prefix='veronica-sse-demo-') as tmpdir:
        tmp = Path(tmpdir)
        data_dir = tmp / 'data'
        data_dir.mkdir()
        rbac_file = tmp / 'rbac.json'
        rbac_file.write_text(
            json.dumps(
                {
                    'format': 'veronica-rbac-policy-v1',
                    'tenants': {
                        'acme': {
                            'alice': ['tenant_admin'],
                            'bob': ['agent_operator'],
                            'carol': ['auditor'],
                        }
                    },
                }
            ),
            encoding='utf-8',
        )

        env = os.environ.copy()
        env['VERONICA_INTERSERVICE_SECRET'] = HMAC_SECRET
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
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(160):
                try:
                    with urllib.request.urlopen(f'{base_url}/health', timeout=1) as resp:
                        if resp.status == 200:
                            break
                except Exception:
                    if proc.poll() is not None:
                        raise RuntimeError(proc.stdout.read().decode('utf-8', 'replace'))
                    time.sleep(0.15)
            else:
                raise RuntimeError('Veronica server did not become healthy within 24s')

            print('=== 1. Tenant Admin (alice) issues Agent Grant for Bob ===')
            status, body = call_api(
                base_url,
                'POST',
                '/v1/tenants/acme/agent/grants',
                {
                    'grant_id': 'grant-demo-01',
                    'principal_id': 'bob',
                    'allowed_models': ['gpt-4o-mini'],
                    'budget_token_limit': 120,
                    'max_tokens_per_call': 120,
                },
                tenant_id='acme',
                principal_id='alice',
            )
            print(f'HTTP {status}: {body}\n')
            assert status == 200

            print('=== 2. Bob runs governed OpenAI Chat Completions SSE stream ===')
            status, sse_text = call_api(
                base_url,
                'POST',
                '/v1/tenants/acme/openai/v1/chat/completions',
                {
                    'model': 'gpt-4o-mini',
                    'stream': True,
                    'max_tokens': 32,
                    'messages': [{'role': 'user', 'content': 'Summarize Veronica governance invariants.'}],
                },
                tenant_id='acme',
                principal_id='bob',
                extra_headers={'X-Veronica-Grant-Id': 'grant-demo-01'},
            )
            print(f'HTTP {status} (first 4 SSE lines):')
            for line in [ln for ln in sse_text.splitlines() if ln.strip()][:4]:
                print(f'  {line}')
            print()
            assert status == 200 and '[DONE]' in sse_text

            print('=== 3. Model allowlist violation fails closed (403) ===')
            status, body = call_api(
                base_url,
                'POST',
                '/v1/tenants/acme/openai/v1/chat/completions',
                {
                    'model': 'unapproved-model-xl',
                    'max_tokens': 16,
                    'messages': [{'role': 'user', 'content': 'Try forbidden model'}],
                },
                tenant_id='acme',
                principal_id='bob',
                extra_headers={'X-Veronica-Grant-Id': 'grant-demo-01'},
            )
            print(f'HTTP {status}: {body}\n')
            assert status == 403

            print('=== 4. Hard token budget circuit breaker fails closed (403) ===')
            status, body = call_api(
                base_url,
                'POST',
                '/v1/tenants/acme/openai/v1/chat/completions',
                {
                    'model': 'gpt-4o-mini',
                    'max_tokens': 110,
                    'messages': [{'role': 'user', 'content': 'Exceed remaining grant budget'}],
                },
                tenant_id='acme',
                principal_id='bob',
                extra_headers={'X-Veronica-Grant-Id': 'grant-demo-01'},
            )
            print(f'HTTP {status}: {body}\n')
            assert status == 403

            print('=== 5. Governed branching session + v2 cryptographic erasure ===')
            status, _ = call_api(
                base_url,
                'POST',
                '/v1/tenants/acme/agent/sessions',
                {'session_id': 'sess-demo', 'grant_id': 'grant-demo-01'},
                tenant_id='acme',
                principal_id='bob',
            )
            assert status in (200, 201)
            status, erased = call_api(
                base_url,
                'DELETE',
                '/v1/tenants/acme/agent/sessions/sess-demo',
                {'reason': 'user-requested-erasure'},
                tenant_id='acme',
                principal_id='bob',
            )
            print(f'HTTP {status}: {erased}\n')
            assert status == 200

            print('=== 6. Read-only Auditor (carol) exports & offline-verifies Agent audit snapshot ===')
            status, audit_json = call_api(
                base_url,
                'GET',
                '/v1/tenants/acme/agent/audit',
                None,
                tenant_id='acme',
                principal_id='carol',
            )
            assert status == 200
            audit_file = tmp / 'agent_audit.json'
            audit_file.write_text(audit_json, encoding='utf-8')
            verify_out = subprocess.check_output(
                [sys.executable, '-B', '-m', 'veronica.cli', 'verify-agent-audit-snapshot', '--file', str(audit_file)],
                env=env,
                text=True,
            )
            verify_doc = json.loads(verify_out)
            print(f'Offline verifier result: verified={verify_doc.get("verified")} tenant={verify_doc.get("tenant_id")}')
            assert verify_doc.get('verified') is True
            print('\nDEMO_PASSED: Sig v2 + SSE + budget circuit breaker + cryptographic erasure + offline audit verified.')
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()


if __name__ == '__main__':
    main()
