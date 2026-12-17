"""Integration tests for CT670 Ed25519 adapter and live uvicorn + httpx A2 TCP verification."""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from veronica.adapters import (
    Ed25519SignatureAdapter,
    MultiTenantAsgiAdapter,
    SignatureVerificationError,
    SignatureVerifierPort,
    load_ed25519_public_keys_file,
    serve_multitenant_asgi,
    sign_ed25519_request,
)
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
HAS_CRYPTOGRAPHY = importlib.util.find_spec('cryptography') is not None
HAS_UVICORN = importlib.util.find_spec('uvicorn') is not None
HAS_A2_STACK = all(
    importlib.util.find_spec(mod) is not None
    for mod in ('uvicorn', 'httpx', 'cryptography')
)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return int(s.getsockname()[1])


class TestA2Ed25519AndLiveUvicorn(unittest.TestCase):
    def test_ed25519_adapter_port_compliance_and_missing_dep_guard(self) -> None:
        dummy_pk = b'\x11' * 32
        adapter = Ed25519SignatureAdapter({'k1': dummy_pk})
        self.assertIsInstance(adapter, SignatureVerifierPort)

        with self.assertRaisesRegex(ValueError, 'ed25519-public-keys-empty'):
            Ed25519SignatureAdapter({})
        with self.assertRaisesRegex(ValueError, 'ed25519-invalid-public-key-length'):
            Ed25519SignatureAdapter({'k1': b'short'})
        with self.assertRaisesRegex(ValueError, 'ed25519-placeholder-public-key-rejected:zero'):
            Ed25519SignatureAdapter({'zero': b'\x00' * 32})
        with self.assertRaisesRegex(ValueError, 'ed25519-invalid-max-nonce-cache'):
            Ed25519SignatureAdapter({'k1': dummy_pk}, max_nonce_cache=0)

        if not HAS_CRYPTOGRAPHY:
            with self.assertRaisesRegex(RuntimeError, 'ed25519-cryptography-dependency-missing'):
                sign_ed25519_request('k1', b'\x22' * 32, 'GET', '/metrics', b'')
        if not HAS_UVICORN:
            with tempfile.TemporaryDirectory() as td:
                with self.assertRaisesRegex(RuntimeError, 'asgi-uvicorn-dependency-missing'):
                    serve_multitenant_asgi(Path(td))

    def test_ed25519_keyring_loader_and_auth_mode_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            valid = tmp / 'pubkeys.json'
            valid.write_text(json.dumps({'keys': {'k1': '11' * 32, 'k2': '22' * 32}}), encoding='utf-8')
            loaded = load_ed25519_public_keys_file(valid)
            self.assertEqual(set(loaded.keys()), {'k1', 'k2'})
            self.assertEqual(loaded['k1'], b'\x11' * 32)

            sym = tmp / 'sym.json'
            sym.symlink_to(valid)
            with self.assertRaisesRegex(ValueError, 'ed25519-pubkeys-symlink-rejected'):
                load_ed25519_public_keys_file(sym)

            bad_hex = tmp / 'bad_hex.json'
            bad_hex.write_text(json.dumps({'keys': {'k1': 'zzzz'}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-pubkeys-invalid-hex'):
                load_ed25519_public_keys_file(bad_hex)

            bad_len = tmp / 'bad_len.json'
            bad_len.write_text(json.dumps({'keys': {'k1': 'aa' * 16}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'ed25519-invalid-public-key-length'):
                load_ed25519_public_keys_file(bad_len)

            with self.assertRaisesRegex(ValueError, 'asgi-auth-modes-mutually-exclusive'):
                serve_multitenant_asgi(tmp / 'data', require_hmac=True, ed25519_pubkeys_file=valid)

    def test_a2_container_packaging_contracts(self) -> None:
        df = (REPO_ROOT / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('FROM python:3.13-slim AS builder-base', df)
        self.assertIn('FROM builder-base AS builder-a2', df)
        self.assertIn('install_a2_container_wheels.py', df)
        self.assertIn('FROM app-base AS a2', df)
        self.assertIn('USER veronica', df)
        self.assertIn('COPY modules /app/modules', df)
        self.assertIn('serve-asgi', df)

        comp = (REPO_ROOT / 'deploy' / 'compose' / 'a2.yaml').read_text(encoding='utf-8')
        self.assertIn('dockerfile: Dockerfile', comp)
        self.assertIn('target: a2', comp)
        self.assertIn('read_only: true', comp)
        self.assertIn('no-new-privileges:true', comp)
        self.assertIn('--ed25519-pubkeys-file', comp)
        self.assertIn(':ro', comp)

        a2_ignore = (REPO_ROOT / '.dockerignore').read_text(encoding='utf-8')
        self.assertIn('!tools/runtime/requirements.a2.lock.json', a2_ignore)
        self.assertIn('!tools/runtime/install_a2_container_wheels.py', a2_ignore)

    @unittest.skipUnless(HAS_A2_STACK, 'Requires isolated Option A2 venv (tools/runtime/.venv)')
    def test_live_uvicorn_server_httpx_and_real_ed25519_rotation(self) -> None:
        import httpx
        import uvicorn
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

        sk1 = Ed25519PrivateKey.generate()
        sk2 = Ed25519PrivateKey.generate()
        sk1_bytes = sk1.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        sk2_bytes = sk2.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        pk1_bytes = sk1.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        pk2_bytes = sk2.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

        def _headers(
            kid: str,
            sk_bytes: bytes,
            method: str,
            path: str,
            body: bytes = b'',
            *,
            tenant_id: str = None,
            principal_id: str = None,
        ) -> dict:
            hdrs = {}
            extra = None
            if tenant_id is not None and principal_id is not None:
                hdrs['X-Veronica-Tenant-Id'] = tenant_id
                hdrs['X-Veronica-Principal-Id'] = principal_id
                extra = {
                    'X-Veronica-Tenant-Id': tenant_id,
                    'X-Veronica-Principal-Id': principal_id,
                }
            hdrs.update(sign_ed25519_request(kid, sk_bytes, method, path, body, extra_headers=extra))
            return hdrs

        port = _find_free_port()
        with tempfile.TemporaryDirectory() as td, contextlib.closing(
            MultiTenantPlatformRuntime(Path(td), modules_root=REPO_ROOT / 'modules')
        ) as rt:
            verifier = Ed25519SignatureAdapter({'k1': pk1_bytes, 'k2': pk2_bytes})
            app = MultiTenantAsgiAdapter(rt, signature_verifier=verifier, max_body_bytes=128)

            config = uvicorn.Config(app, host='127.0.0.1', port=port, log_level='error', lifespan='on')
            server = uvicorn.Server(config)
            server.install_signal_handlers = lambda: None
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()

            base_url = f'http://127.0.0.1:{port}'
            deadline = time.time() + 10.0
            with httpx.Client(base_url=base_url, timeout=5.0) as client:
                while time.time() < deadline:
                    try:
                        r = client.get('/health')
                        if r.status_code == 200:
                            break
                    except Exception:
                        time.sleep(0.05)
                else:
                    raise RuntimeError('uvicorn-did-not-start')

                try:
                    # 1. /health OK, unsigned /metrics -> 401.
                    self.assertEqual(client.get('/health').json()['status'], 'ok')
                    self.assertEqual(client.get('/metrics').status_code, 401)

                    # 2. Signed /metrics with k1 -> 200, replay -> 401.
                    h_m1 = _headers('k1', sk1_bytes, 'GET', '/metrics')
                    self.assertEqual(client.get('/metrics', headers=h_m1).status_code, 200)
                    self.assertEqual(client.get('/metrics', headers=h_m1).status_code, 401)

                    # 3. Unknown key_id -> 401.
                    h_bad = _headers('unknown-k', sk1_bytes, 'GET', '/metrics')
                    self.assertEqual(client.get('/metrics', headers=h_bad).status_code, 401)

                    # 4. Run workorder signed with k1, read /audit signed with k2 (zero-downtime dual-key rotation!).
                    wo_path = '/v1/tenants/tenant-alpha/workorders/wo-uv-1/run'
                    r_wo = client.post(
                        wo_path,
                        headers=_headers('k1', sk1_bytes, 'POST', wo_path, b'', tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_wo.status_code, 200)

                    audit_path = '/v1/tenants/tenant-alpha/workorders/wo-uv-1/audit'
                    # Cross-tenant signed with valid k2 -> 403.
                    r_403 = client.get(
                        audit_path,
                        headers=_headers('k2', sk2_bytes, 'GET', audit_path, b'', tenant_id='tenant-beta', principal_id='principal-b'),
                    )
                    self.assertEqual(r_403.status_code, 403)

                    r_aud = client.get(
                        audit_path,
                        headers=_headers('k2', sk2_bytes, 'GET', audit_path, b'', tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_aud.status_code, 200)
                    self.assertTrue(verify_audit_snapshot(r_aud.json())['verified'])

                    # 5. Governed module admit/invoke/audit/deprecate/revoke over real TCP + Ed25519.
                    admit_p = '/v1/tenants/tenant-alpha/modules/echo_governed_module/admit'
                    self.assertEqual(
                        client.post(
                            admit_p,
                            headers=_headers('k2', sk2_bytes, 'POST', admit_p, b'', tenant_id='tenant-alpha', principal_id='principal-a'),
                        ).status_code,
                        200,
                    )
                    inv_p = '/v1/tenants/tenant-alpha/modules/echo_governed_module/invoke'
                    inv_body = json.dumps({'message': 'hello-uvicorn-ed25519'}).encode('utf-8')
                    r_inv = client.post(
                        inv_p,
                        content=inv_body,
                        headers=_headers('k2', sk2_bytes, 'POST', inv_p, inv_body, tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_inv.status_code, 200)
                    self.assertEqual(r_inv.json()['result']['echo'], 'hello-uvicorn-ed25519')

                    ma_p = '/v1/tenants/tenant-alpha/modules/audit'
                    r_ma = client.get(
                        ma_p,
                        headers=_headers('k1', sk1_bytes, 'GET', ma_p, b'', tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_ma.status_code, 200)
                    self.assertTrue(verify_module_audit_snapshot(r_ma.json())['verified'])

                    dep_p = '/v1/tenants/tenant-alpha/modules/echo_governed_module/deprecate'
                    r_dep = client.post(
                        dep_p,
                        headers=_headers('k1', sk1_bytes, 'POST', dep_p, b'', tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_dep.status_code, 200)
                    self.assertEqual(r_dep.json()['state'], 'deprecated')

                    rev_p = '/v1/tenants/tenant-alpha/modules/echo_governed_module/revoke'
                    r_rev = client.post(
                        rev_p,
                        headers=_headers('k2', sk2_bytes, 'POST', rev_p, b'', tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_rev.status_code, 200)
                    self.assertEqual(r_rev.json()['state'], 'revoked')

                    # 6. Direct Ed25519SignatureAdapter negative, FIFO nonce cap & lowercase-dict resilience checks.
                    direct_v = Ed25519SignatureAdapter({'k1': pk1_bytes}, max_skew_seconds=60, max_nonce_cache=2)
                    h_cap1 = sign_ed25519_request('k1', sk1_bytes, 'GET', '/cap', b'')
                    h_cap2 = sign_ed25519_request('k1', sk1_bytes, 'GET', '/cap', b'')
                    h_cap3 = sign_ed25519_request('k1', sk1_bytes, 'GET', '/cap', b'')
                    direct_v.verify_request('GET', '/cap', h_cap1, b'')
                    direct_v.verify_request('GET', '/cap', h_cap2, b'')
                    direct_v.verify_request('GET', '/cap', h_cap3, b'')
                    self.assertEqual(len(direct_v._seen_nonces), 2)
                    self.assertNotIn(f"k1:{h_cap1['X-Veronica-Nonce']}", direct_v._seen_nonces)
                    with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-nonce-replay'):
                        direct_v.verify_request('GET', '/cap', h_cap2, b'')
                    with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-nonce-replay'):
                        direct_v.verify_request('GET', '/cap', h_cap3, b'')
                    extra_h = {'X-Veronica-Tenant-Id': 'tenant-alpha', 'X-Veronica-Principal-Id': 'principal-a'}
                    sig_h = sign_ed25519_request('k1', sk1_bytes, 'POST', '/p', b'abc', extra_headers=extra_h)
                    lower_plain = {k.lower(): v for k, v in {**extra_h, **sig_h}.items()}
                    direct_v.verify_request(
                        'POST',
                        '/p',
                        lower_plain,
                        b'abc',
                        extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id'),
                    )
                    # Tampered body fails closed.
                    sig_h2 = sign_ed25519_request('k1', sk1_bytes, 'POST', '/p', b'abc', extra_headers=extra_h)
                    with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-signature-invalid'):
                        direct_v.verify_request(
                            'POST',
                            '/p',
                            {**extra_h, **sig_h2},
                            b'TAMPERED',
                            extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id'),
                        )
                    # Tampered bound header fails closed.
                    sig_h3 = sign_ed25519_request('k1', sk1_bytes, 'POST', '/p', b'abc', extra_headers=extra_h)
                    tampered_hdr = {**extra_h, **sig_h3, 'X-Veronica-Tenant-Id': 'tenant-evil'}
                    with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-signature-invalid'):
                        direct_v.verify_request(
                            'POST',
                            '/p',
                            tampered_hdr,
                            b'abc',
                            extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Principal-Id'),
                        )
                    # Expired timestamp fails closed.
                    old_sig = sign_ed25519_request('k1', sk1_bytes, 'GET', '/p', b'', now=int(time.time()) - 600)
                    with self.assertRaisesRegex(SignatureVerificationError, 'ed25519-timestamp-skew-exceeded'):
                        direct_v.verify_request('GET', '/p', old_sig, b'')

                    # 7. 413 oversized body over real TCP.
                    big_body = b'x' * 200
                    r_413 = client.post(
                        inv_p,
                        content=big_body,
                        headers=_headers('k2', sk2_bytes, 'POST', inv_p, big_body, tenant_id='tenant-alpha', principal_id='principal-a'),
                    )
                    self.assertEqual(r_413.status_code, 413)

                    # 8. Final /metrics check confirms 401/403/413/workorder/module/audit counters.
                    r_m2 = client.get('/metrics', headers=_headers('k2', sk2_bytes, 'GET', '/metrics'))
                    self.assertEqual(r_m2.status_code, 200)
                    m2 = r_m2.json()
                    self.assertEqual(m2['work_order_runs_total'], 1)
                    self.assertEqual(m2['module_invocations_total'], 1)
                    self.assertEqual(m2['audit_snapshots_total'], 2)
                    self.assertEqual(m2['auth_rejections_401'], 3)
                    self.assertEqual(m2['isolation_rejections_403'], 1)
                    self.assertEqual(m2['requests_by_status'].get('413'), 1)
                finally:
                    server.should_exit = True
                    thread.join(timeout=10.0)
                    self.assertFalse(thread.is_alive())

    @unittest.skipUnless(HAS_A2_STACK, 'Requires isolated Option A2 venv (tools/runtime/.venv)')
    def test_live_serve_asgi_cli_subprocess_ed25519_and_sigterm(self) -> None:
        import httpx
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

        sk = Ed25519PrivateKey.generate()
        sk_bytes = sk.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        pk_hex = sk.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        port = _find_free_port()

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            data_dir = tmp / 'data'
            pubkeys = tmp / 'pubkeys.json'
            pubkeys.write_text(json.dumps({'keys': {'cli-k1': pk_hex}}), encoding='utf-8')
            env = dict(os.environ)
            env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
            proc = subprocess.Popen(
                [
                    sys.executable,
                    '-B',
                    '-m',
                    'veronica.cli',
                    'serve-asgi',
                    '--data-dir', str(data_dir),
                    '--host', '127.0.0.1',
                    '--port', str(port),
                    '--ed25519-pubkeys-file', str(pubkeys),
                    '--modules-root', str(REPO_ROOT / 'modules'),
                ],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                base_url = f'http://127.0.0.1:{port}'
                deadline = time.time() + 10.0
                with httpx.Client(base_url=base_url, timeout=5.0) as client:
                    while time.time() < deadline:
                        try:
                            if client.get('/health').status_code == 200:
                                break
                        except Exception:
                            time.sleep(0.05)
                    else:
                        raise RuntimeError('serve-asgi-cli-did-not-start')

                    self.assertEqual(client.get('/metrics').status_code, 401)
                    sig_h = sign_ed25519_request('cli-k1', sk_bytes, 'GET', '/metrics', b'')
                    r_m = client.get('/metrics', headers=sig_h)
                    self.assertEqual(r_m.status_code, 200)
                    self.assertTrue(r_m.json()['hmac_required'])
            finally:
                proc.send_signal(signal.SIGTERM)
                rc = proc.wait(timeout=10)
                if proc.stdout is not None:
                    proc.stdout.close()
                if proc.stderr is not None:
                    proc.stderr.close()
                self.assertEqual(rc, 0)

    def test_verify_ed25519_rotation_cli_and_missing_dep_guard(self) -> None:
        from veronica.adapters import ED25519_ROTATION_REPORT_FORMAT, verify_ed25519_key_rotation

        with tempfile.TemporaryDirectory() as td:
            if not (HAS_CRYPTOGRAPHY and HAS_UVICORN):
                with self.assertRaisesRegex(RuntimeError, 'ed25519-rotation-deps-missing'):
                    verify_ed25519_key_rotation(Path(td) / 'rot')
                return

            out_file = Path(td) / 'ed25519_rotation_report.json'
            proc = subprocess.run(
                [
                    sys.executable, '-B', '-m', 'veronica.cli', 'verify-ed25519-rotation',
                    '--data-dir', str(Path(td) / 'rot'),
                    '--output', str(out_file),
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            report = json.loads(out_file.read_text(encoding='utf-8'))
            self.assertEqual(report['format'], ED25519_ROTATION_REPORT_FORMAT)
            self.assertTrue(report['verified'])
            self.assertEqual(report['sigterm_exit_codes'], [0, 0, 0])
            self.assertTrue(report['ed25519_rotation_digest'].startswith('sha256:'))
            self.assertTrue(all(report['phases_verified'].values()))
            self.assertIs(report['maturity']['formal_contract_gate_passed'], False)

            # Non-empty data-dir must fail closed.
            with self.assertRaisesRegex(ValueError, 'ed25519-rotation-data-dir-not-empty'):
                verify_ed25519_key_rotation(Path(td) / 'rot')


if __name__ == '__main__':
    unittest.main()
