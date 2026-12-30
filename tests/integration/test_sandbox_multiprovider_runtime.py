"""End-to-end ASGI integration test for multi-provider sandbox runtime, connection management & reconciliation."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters import (
    HmacSignatureAdapter,
    MultiTenantAsgiAdapter,
    StaticTenantRbacPolicy,
)
from veronica.adapters.sandbox_egress_boundary import SafeEgressPolicy
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime
from tests.integration.test_sandbox_stage3_dual_adapters_ctk import (
    _MinimalIndependentNeutralServer,
    _ShellEchoProviderServer,
)


async def _asgi_call(
    app: MultiTenantAsgiAdapter,
    secret: str,
    method: str,
    path: str,
    tenant: str,
    principal: str,
    body: dict | None = None,
) -> tuple[int, dict]:
    raw = json.dumps(body).encode('utf-8') if body is not None else b''
    hdrs = sign_interservice_headers(
        secret,
        method,
        path,
        raw,
        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
        sig_version=2,
    )
    if body is not None:
        hdrs['Content-Type'] = 'application/json'
    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'http_version': '1.1',
        'method': method,
        'scheme': 'http',
        'path': path,
        'raw_path': path.encode('utf-8'),
        'query_string': b'',
        'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in hdrs.items()],
    }
    sent = False
    status_code = 0
    chunks: list[bytes] = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {'type': 'http.request', 'body': raw, 'more_body': False}
        return {'type': 'http.disconnect'}

    async def send(msg):
        nonlocal status_code
        if msg['type'] == 'http.response.start':
            status_code = msg['status']
        elif msg['type'] == 'http.response.body':
            chunks.append(msg.get('body', b''))

    await app(scope, receive, send)
    return status_code, json.loads(b''.join(chunks).decode('utf-8'))


class TestMultiProviderSandboxRuntimeE2E(unittest.TestCase):
    def test_end_to_end_dual_provider_connection_management_exec_freeze_reconcile_and_cleanup(self) -> None:
        hmac_secret = 'multiprovider-e2e-hmac-secret-0123456789'
        se_srv = _ShellEchoProviderServer(api_token='se-api-tok', cleanup_token='se-cln-tok')
        se_srv.start()
        self.addCleanup(se_srv.stop)

        min_srv = _MinimalIndependentNeutralServer(api_token='min-api-tok', cleanup_token='min-cln-tok')
        min_srv.start()
        self.addCleanup(min_srv.stop)

        rbac = StaticTenantRbacPolicy({
            'acme': {
                'admin': ['tenant_admin'],
                'op': ['agent_operator'],
            }
        })
        egress = SafeEgressPolicy(
            allowed_schemes=('http',),
            allowed_ports=(se_srv.port, min_srv.port),
            allow_loopback_hosts=('127.0.0.1',),
        )

        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                data_dir=Path(td),
                rbac_policy=rbac,
                sandbox_egress_policy=egress,
            )
            self.addCleanup(rt.close)
            se_srv.bind_authority_runtime(rt)
            min_srv.bind_authority_runtime(rt)

            # Deployment-admin pre-registers purpose-bound logical secrets
            rt.register_sandbox_secret('se-key', tenant_id='acme', service_identity=se_srv.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='se-api-tok')
            rt.register_sandbox_secret('se-key-cleanup', tenant_id='acme', service_identity=se_srv.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='se-cln-tok')
            rt.register_sandbox_secret('min-key', tenant_id='acme', service_identity=min_srv.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='min-api-tok')
            rt.register_sandbox_secret('min-key-cleanup', tenant_id='acme', service_identity=min_srv.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='min-cln-tok')

            app = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(hmac_secret)))

            def call(method: str, path: str, principal: str, body: dict | None = None):
                return asyncio.run(_asgi_call(app, hmac_secret, method, path, 'acme', principal, body))

            # 1. Secret metadata listing never leaks secret_value; operator denied (403)
            st_sec_op, _ = call('GET', '/v1/tenants/acme/sandbox/secrets', 'op')
            self.assertEqual(st_sec_op, 403)
            st_sec, sec_body = call('GET', '/v1/tenants/acme/sandbox/secrets', 'admin')
            self.assertEqual(st_sec, 200)
            self.assertEqual(len(sec_body['secrets']), 4)
            self.assertNotIn('se-api-tok', json.dumps(sec_body))

            # 2. Admin creates both draft connections; operator cannot create or see drafts
            st_op_create, _ = call('POST', '/v1/tenants/acme/sandbox/connections', 'op', {
                'connection_id': 'conn-se', 'adapter_kind': 'shell_echo_provider', 'endpoint_url': se_srv.base_url,
            })
            self.assertEqual(st_op_create, 403)

            # P0-1: Mismatched service_identity != endpoint_url origin fails closed (400)
            st_bad_si, _ = call('POST', '/v1/tenants/acme/sandbox/connections', 'admin', {
                'connection_id': 'conn-evil-si',
                'adapter_kind': 'neutral_http',
                'endpoint_url': min_srv.base_url,
                'service_identity': se_srv.base_url,
                'logical_secret_id': 'se-key',
            })
            self.assertEqual(st_bad_si, 400)

            st_c1, c1 = call('POST', '/v1/tenants/acme/sandbox/connections', 'admin', {
                'connection_id': 'conn-se',
                'adapter_kind': 'shell_echo_provider',
                'endpoint_url': se_srv.base_url,
                'logical_secret_id': 'se-key',
                'approved_profiles': ['workspace', 'exec'],
            })
            self.assertEqual(st_c1, 200)
            self.assertEqual(c1['connection']['state'], 'draft')
            # P0-2: Activating BEFORE server-side CTK probe fails closed (403), even if client sends formal_admitted=True!
            st_unprobed, _ = call('POST', '/v1/tenants/acme/sandbox/connections/conn-se/state', 'admin', {
                'state': 'active', 'expected_version': c1['connection']['version'], 'formal_admitted': True,
            })
            self.assertEqual(st_unprobed, 403)

            st_c2, c2 = call('POST', '/v1/tenants/acme/sandbox/connections', 'admin', {
                'connection_id': 'conn-min',
                'adapter_kind': 'neutral_http',
                'endpoint_url': min_srv.base_url,
                'service_identity': min_srv.base_url,
                'logical_secret_id': 'min-key',
                'approved_profiles': ['workspace', 'exec'],
            })
            self.assertEqual(st_c2, 200)

            st_list_op, list_op = call('GET', '/v1/tenants/acme/sandbox/connections', 'op')
            self.assertEqual(st_list_op, 200)
            self.assertEqual(list_op['connections'], [])

            # 3. Admin probes both via CTK -> proves fencing & durable_dedup_exec, then activates both!
            st_p1, p1 = call('POST', '/v1/tenants/acme/sandbox/connections/conn-se/probe', 'admin', {})
            self.assertEqual(st_p1, 200)
            self.assertTrue(p1['ctk_report']['all_required_passed'])
            self.assertTrue(p1['connection']['endpoint_fencing_proven'])
            self.assertEqual(p1['connection']['health_status'], 'healthy')

            st_a1, a1 = call('POST', '/v1/tenants/acme/sandbox/connections/conn-se/state', 'admin', {
                'state': 'active', 'expected_version': p1['connection']['version'],
            })
            self.assertEqual(st_a1, 200)
            self.assertEqual(a1['connection']['state'], 'active')

            # P1-8: Non-admin connection list hides endpoint_url & logical_secret_id!
            st_op_vis, op_vis = call('GET', '/v1/tenants/acme/sandbox/connections', 'op')
            self.assertEqual(st_op_vis, 200)
            self.assertEqual(len(op_vis['connections']), 1)
            self.assertNotIn('endpoint_url', op_vis['connections'][0])
            self.assertNotIn('logical_secret_id', op_vis['connections'][0])

            st_p2, p2 = call('POST', '/v1/tenants/acme/sandbox/connections/conn-min/probe', 'admin', {})
            self.assertEqual(st_p2, 200)
            self.assertTrue(p2['ctk_report']['all_required_passed'])
            st_a2, a2 = call('POST', '/v1/tenants/acme/sandbox/connections/conn-min/state', 'admin', {
                'state': 'active', 'expected_version': p2['connection']['version'],
            })
            self.assertEqual(st_a2, 200)

            # 4. Create grants & two sessions selecting DIFFERENT Sandbox Providers!
            self.assertEqual(call('POST', '/v1/tenants/acme/agent/grants', 'admin', {
                'grant_id': 'g-1', 'principal_id': 'op', 'allowed_models': ['m'], 'budget_token_limit': 100000,
            })[0], 200)
            self.assertEqual(call('POST', '/v1/tenants/acme/agent/sessions', 'op', {'session_id': 's1', 'grant_id': 'g-1'})[0], 200)
            self.assertEqual(call('POST', '/v1/tenants/acme/agent/sessions', 'op', {'session_id': 's2', 'grant_id': 'g-1'})[0], 200)

            # Session 1 -> Shell Echo Provider (validating real exec-request schema including multiline script encoding!)
            st_e1, e1 = call('POST', '/v1/tenants/acme/agent/sessions/s1/sandbox', 'op', {'connection_id': 'conn-se'})
            self.assertEqual(st_e1, 200)
            self.assertEqual(e1['connection_id'], 'conn-se')
            st_x1, x1 = call('POST', '/v1/tenants/acme/agent/sessions/s1/sandbox/exec', 'op', {
                'command': 'echo line1\necho line2',
                'request_ref': 'turn1:call1',
            })
            self.assertEqual(st_x1, 200, x1)
            self.assertTrue(x1['exec']['result']['ok'])

            # Session 2 -> Independent Minimal Neutral HTTP Server: response drop -> outcome_unknown freeze -> reconcile!
            st_e2, e2 = call('POST', '/v1/tenants/acme/agent/sessions/s2/sandbox', 'op', {'connection_id': 'conn-min'})
            self.assertEqual(st_e2, 200)
            self.assertEqual(e2['connection_id'], 'conn-min')

            runs_before = min_srv.exec_runs
            min_srv.drop_next_exec_response = True
            st_drop, drop_body = call('POST', '/v1/tenants/acme/agent/sessions/s2/sandbox/exec', 'op', {
                'command': 'touch /workspace/once',
                'request_ref': 'turn1:drop',
            })
            self.assertEqual(st_drop, 504)
            self.assertEqual(drop_body['error'], 'sandbox-exec-outcome-unknown')
            self.assertEqual(min_srv.exec_runs, runs_before + 1)

            # New exec is frozen (HTTP 409) until governed reconciliation!
            st_frz, frz_body = call('POST', '/v1/tenants/acme/agent/sessions/s2/sandbox/exec', 'op', {
                'command': 'echo blocked',
                'request_ref': 'turn2:blocked',
            })
            self.assertEqual(st_frz, 409)
            self.assertEqual(frz_body['error'], 'sandbox-scope-frozen-outcome-unknown')
            blocking_op_id = frz_body['blocking_operation_id']

            # P1-9: GET session sandbox accurately reports neutral provider attached & configured
            st_gs1, gs1 = call('GET', '/v1/tenants/acme/agent/sessions/s1/sandbox', 'op')
            self.assertEqual(st_gs1, 200)
            self.assertTrue(gs1['attached'])
            self.assertTrue(gs1['sandbox']['configured'])

            # P0-4: Retrying the exact same request_ref while outcome_unknown returns 409 (never re-dispatches!)
            st_same_ref, _ = call('POST', '/v1/tenants/acme/agent/sessions/s2/sandbox/exec', 'op', {
                'command': 'touch /workspace/once',
                'request_ref': 'turn1:drop',
            })
            self.assertEqual(st_same_ref, 409)
            self.assertEqual(min_srv.exec_runs, runs_before + 1)

            # P0-4: Operator cannot self-unfreeze via manual observed_status without remote probe (403)!
            st_self_unfrz, _ = call(
                'POST',
                f'/v1/tenants/acme/agent/sessions/s2/sandbox/operations/{blocking_op_id}/reconcile',
                'op',
                {'probe_remote': False, 'observed_status': 'completed'},
            )
            self.assertEqual(st_self_unfrz, 403)

            # List operations & reconcile via remote lookup -> ZERO duplicate exec!
            st_ops, ops_body = call('GET', '/v1/tenants/acme/agent/sessions/s2/sandbox/operations', 'op')
            self.assertEqual(st_ops, 200)
            self.assertEqual(ops_body['operations'][0]['status'], 'outcome_unknown')

            st_rec, rec_body = call(
                'POST', f'/v1/tenants/acme/agent/sessions/s2/sandbox/operations/{blocking_op_id}/reconcile', 'op', {}
            )
            self.assertEqual(st_rec, 200, rec_body)
            self.assertEqual(rec_body['operation']['status'], 'completed')
            self.assertEqual(min_srv.exec_runs, runs_before + 1)

            # Unfrozen! Next exec succeeds cleanly
            st_ok, ok_body = call('POST', '/v1/tenants/acme/agent/sessions/s2/sandbox/exec', 'op', {
                'command': 'echo unfrozen',
                'request_ref': 'turn2:after-reconcile',
            })
            self.assertEqual(st_ok, 200, ok_body)
            self.assertTrue(ok_body['exec']['result']['ok'])

            # P0-3: Disabling conn-se immediately blocks further exec on already-bound s1!
            st_dis, _ = call('POST', '/v1/tenants/acme/sandbox/connections/conn-se/state', 'admin', {
                'state': 'disabled', 'expected_version': a1['connection']['version'],
            })
            self.assertEqual(st_dis, 200)
            st_blk_dis, _ = call('POST', '/v1/tenants/acme/agent/sessions/s1/sandbox/exec', 'op', {
                'command': 'echo should-be-blocked',
            })
            self.assertEqual(st_blk_dis, 403)

            # 5. Operator without sandbox:cleanup cannot destroy; admin owning its own session completes BP04 cleanup!
            st_del_op, _ = call('DELETE', '/v1/tenants/acme/agent/sessions/s2/sandbox', 'op')
            self.assertEqual(st_del_op, 403)
            self.assertEqual(call('POST', '/v1/tenants/acme/agent/grants', 'admin', {
                'grant_id': 'g-adm', 'principal_id': 'admin', 'allowed_models': ['m'], 'budget_token_limit': 100000,
            })[0], 200)
            self.assertEqual(call('POST', '/v1/tenants/acme/agent/sessions', 'admin', {'session_id': 's-adm', 'grant_id': 'g-adm'})[0], 200)
            self.assertEqual(call('POST', '/v1/tenants/acme/agent/sessions/s-adm/sandbox', 'admin', {'connection_id': 'conn-min'})[0], 200)
            st_del, del_body = call('DELETE', '/v1/tenants/acme/agent/sessions/s-adm/sandbox', 'admin')
            self.assertEqual(st_del, 200, del_body)
            self.assertTrue(del_body['destroyed'])
            self.assertEqual(del_body['cleanup_obligation']['status'], 'completed')


if __name__ == '__main__':
    unittest.main()
