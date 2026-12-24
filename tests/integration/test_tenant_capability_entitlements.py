"""End-to-end integration tests for Multi-Tenant Capability Entitlements & Upper-Layer Application Profiles."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.rbac_boundary import StaticPlatformAdminPolicy, StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime

REPO_ROOT = Path(__file__).resolve().parents[2]
_TEST_SECRET = 'test-capability-entitlement-secret-32b!'


def _req(
    adapter: MultiTenantAsgiAdapter,
    method: str,
    path: str,
    *,
    principal_id: str,
    tenant_id: str | None = None,
    payload: dict | None = None,
) -> tuple[int, dict]:
    extra: dict[str, str] = {'X-Veronica-Principal-Id': principal_id}
    if tenant_id is not None:
        extra['X-Veronica-Tenant-Id'] = tenant_id
    body = b''
    if payload is not None:
        body = json.dumps(payload, sort_keys=True).encode('utf-8')
    hdrs = sign_interservice_headers(
        _TEST_SECRET,
        method,
        path,
        body,
        extra_headers=extra,
        sig_version=2,
        signed_headers=tuple(extra.keys()),
    )
    if payload is not None:
        hdrs['Content-Type'] = 'application/json'
    resp = adapter.handle_request(
        HttpAdapterRequest(method=method, path=path, headers=tuple(hdrs.items()), body=body)
    )
    return resp.status_code, json.loads(resp.body.decode('utf-8')) if resp.body else {}


class TestTenantCapabilityEntitlementsE2E(unittest.TestCase):
    def test_multi_tenant_differentiated_entitlements_and_app_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            platform_policy = StaticPlatformAdminPolicy({'plat-admin': ['platform_admin'], 'plat-aud': ['platform_auditor']})
            tenant_rbac = StaticTenantRbacPolicy({
                'tenant_a': {'alice': ['tenant_admin'], 'bob': ['agent_operator']},
                'tenant_b': {'dana': ['tenant_admin'], 'evan': ['agent_operator']},
            })
            rt = MultiTenantPlatformRuntime(
                Path(td) / 'data',
                modules_root=REPO_ROOT / 'modules',
                rbac_policy=tenant_rbac,
                platform_admin_policy=platform_policy,
            )
            sig = HmacSignatureAdapter(InterserviceAuthVerifier(_TEST_SECRET))
            adapter = MultiTenantAsgiAdapter(rt, signature_verifier=sig)
            try:
                # 1. Strict default-deny: unprovisioned tenant_a cannot admit modules or create sandbox connections
                st, ent_a0 = _req(
                    adapter,
                    'GET',
                    '/v1/platform/tenants/tenant_a/capabilities/entitlements',
                    principal_id='plat-aud',
                )
                self.assertEqual(st, 200)
                self.assertTrue(ent_a0['enforced'])
                self.assertFalse(ent_a0['entitlement']['provisioned'])
                self.assertFalse(ent_a0['entitlement']['sandbox_enabled'])

                st, err = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/modules/echo_governed_module/admit',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={},
                )
                self.assertEqual(st, 403)
                self.assertIn('capability-entitlement-denied:module', err['error'])

                st, err = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/sandbox/connections',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={
                        'connection_id': 'sbx-1',
                        'adapter_kind': 'neutral_http',
                        'endpoint_url': 'https://sandbox.example.com',
                        'approved_profiles': ['workspace', 'exec'],
                    },
                )
                self.assertEqual(st, 403)
                self.assertIn('capability-entitlement-denied:sandbox', err['error'])

                # Platform auditor cannot mutate entitlements
                st, _ = _req(
                    adapter,
                    'PUT',
                    '/v1/platform/tenants/tenant_a/capabilities/entitlements',
                    principal_id='plat-aud',
                    payload={'expected_version': 0, 'sandbox_enabled': True},
                )
                self.assertEqual(st, 403)

                # 2. Platform admin grants differentiated capabilities:
                #    - tenant_a: Sandbox (workspace+exec+files, max 2) + 2 modules + 2 UI skills + 2 extensions
                #    - tenant_b: Zero Sandbox + 1 module + 1 UI skill + 1 extension
                st, ent_a1 = _req(
                    adapter,
                    'PUT',
                    '/v1/platform/tenants/tenant_a/capabilities/entitlements',
                    principal_id='plat-admin',
                    payload={
                        'expected_version': 0,
                        'sandbox_enabled': True,
                        'allowed_sandbox_profiles': ['workspace', 'exec', 'files'],
                        'max_sandbox_connections': 2,
                        'allowed_module_ids': ['echo_governed_module', 'audit_summary_module'],
                        'allow_tenant_custom_modules': False,
                        'allowed_ui_skills': ['skill.template.brief', 'skill.template.research'],
                        'allowed_ui_extensions': ['builtin.governance', 'plugin.starter-templates'],
                        'reason': 'enable full eng suite for tenant_a',
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(ent_a1['entitlement']['version'], 1)

                st, ent_b1 = _req(
                    adapter,
                    'PUT',
                    '/v1/platform/tenants/tenant_b/capabilities/entitlements',
                    principal_id='plat-admin',
                    payload={
                        'expected_version': 0,
                        'sandbox_enabled': False,
                        'allowed_module_ids': ['json_policy_eval_module'],
                        'allowed_ui_skills': ['skill.governance.audit'],
                        'allowed_ui_extensions': ['builtin.governance'],
                        'reason': 'readonly policy suite for tenant_b',
                    },
                )
                self.assertEqual(st, 200)
                self.assertFalse(ent_b1['entitlement']['sandbox_enabled'])

                # 3. Verify differentiated enforcement between tenant_a and tenant_b
                # tenant_a can admit echo_governed_module & audit_summary_module, but NOT json_policy_eval_module
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/modules/echo_governed_module/admit',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={},
                )
                self.assertEqual(st, 200)
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/modules/audit_summary_module/admit',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={},
                )
                self.assertEqual(st, 200)
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/modules/json_policy_eval_module/admit',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={},
                )
                self.assertEqual(st, 403)

                # tenant_b can admit json_policy_eval_module, but NOT echo_governed_module and NOT sandbox
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_b/modules/json_policy_eval_module/admit',
                    tenant_id='tenant_b',
                    principal_id='dana',
                    payload={},
                )
                self.assertEqual(st, 200)
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_b/modules/echo_governed_module/admit',
                    tenant_id='tenant_b',
                    principal_id='dana',
                    payload={},
                )
                self.assertEqual(st, 403)

                # Catalog projections reflect exact per-tenant differences
                st, cat_a = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_a/capabilities/catalog',
                    tenant_id='tenant_a',
                    principal_id='bob',
                )
                self.assertEqual(st, 200)
                self.assertTrue(cat_a['ui_policy']['sandbox_enabled'])
                self.assertEqual(cat_a['ui_policy']['allowed_ui_skills'], ['skill.template.brief', 'skill.template.research'])
                self.assertEqual(len(cat_a['sections']['sandboxes']['profiles']), 3)

                st, cat_b = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_b/capabilities/catalog',
                    tenant_id='tenant_b',
                    principal_id='evan',
                )
                self.assertEqual(st, 200)
                self.assertFalse(cat_b['ui_policy']['sandbox_enabled'])
                self.assertFalse(cat_b['sections']['sandboxes']['sandbox_enabled'])
                self.assertEqual(cat_b['sections']['sandboxes']['profiles'], [])
                self.assertEqual(cat_b['ui_policy']['allowed_ui_skills'], ['skill.governance.audit'])

                # 4. Upper-layer Application Profile inside tenant_a (narrowed subset)
                # Rejects widening beyond tenant_a's entitlements
                st, err = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/applications',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={
                        'app_id': 'too-wide',
                        'expected_version': 0,
                        'display_name': 'Too Wide',
                        'allowed_sandbox_profiles': ['browser'],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('application-exceeds-tenant-entitlement', err['error'])

                # Valid narrowed app: research-app (NO sandbox, only audit_summary_module & skill.template.research)
                st, app_res = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/applications',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={
                        'app_id': 'research-app',
                        'expected_version': 0,
                        'display_name': 'Research Assistant',
                        'allowed_sandbox_profiles': [],
                        'allowed_module_ids': ['audit_summary_module'],
                        'allowed_ui_skills': ['skill.template.research'],
                        'default_ui_skill_id': 'skill.template.research',
                        'allowed_ui_extensions': ['builtin.governance'],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(app_res['application']['app_id'], 'research-app')

                # Catalog scoped to ?app_id=research-app narrows strictly
                st, cat_app = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_a/capabilities/catalog?app_id=research-app',
                    tenant_id='tenant_a',
                    principal_id='bob',
                )
                self.assertEqual(st, 200)
                self.assertFalse(cat_app['ui_policy']['sandbox_enabled'])
                self.assertEqual(cat_app['ui_policy']['allowed_ui_skills'], ['skill.template.research'])
                self.assertEqual(cat_app['ui_policy']['default_ui_skill_id'], 'skill.template.research')
                self.assertEqual(
                    [m['id'] for m in cat_app['sections']['tools_and_integrations']['entries']],
                    ['audit_summary_module'],
                )

                # Unknown app_id fails closed (404)
                st, _ = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_a/capabilities/catalog?app_id=nonexistent',
                    tenant_id='tenant_a',
                    principal_id='bob',
                )
                self.assertEqual(st, 404)

                # 5. Session bound to research-app enforces zero-sandbox even though tenant_a has sandbox enabled!
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/grants',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={
                        'grant_id': 'g-bob',
                        'principal_id': 'bob',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 10000,
                        'max_tokens_per_call': 512,
                    },
                )
                self.assertEqual(st, 200)

                st, sess_res = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/sessions',
                    tenant_id='tenant_a',
                    principal_id='bob',
                    payload={'session_id': 'sess-app-1', 'grant_id': 'g-bob', 'app_id': 'research-app'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(sess_res['app_id'], 'research-app')

                st, err = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/sessions/sess-app-1/sandbox',
                    tenant_id='tenant_a',
                    principal_id='bob',
                    payload={},
                )
                self.assertEqual(st, 403)
                self.assertIn('capability-entitlement-denied:sandbox', err['error'])

                # Disabling research-app fails closed on catalog and new sessions immediately
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/applications/research-app/state',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={'state': 'disabled', 'expected_version': 1, 'reason': 'maintenance'},
                )
                self.assertEqual(st, 200)

                st, _ = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_a/capabilities/catalog?app_id=research-app',
                    tenant_id='tenant_a',
                    principal_id='bob',
                )
                self.assertEqual(st, 403)

                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/sessions',
                    tenant_id='tenant_a',
                    principal_id='bob',
                    payload={'session_id': 'sess-app-2', 'grant_id': 'g-bob', 'app_id': 'research-app'},
                )
                self.assertEqual(st, 403)

                # 6. Adversarial regressions (P0-01, P0-02, P0-04, P1-04, P2-03):
                # 6a. Blank and duplicate ?app_id= parameters rejected with 400 (never silently downgraded)
                st, _ = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_a/capabilities/catalog?app_id=',
                    tenant_id='tenant_a',
                    principal_id='bob',
                )
                self.assertEqual(st, 400)
                st, _ = _req(
                    adapter,
                    'GET',
                    '/v1/tenants/tenant_a/capabilities/catalog?app_id=a&app_id=b',
                    tenant_id='tenant_a',
                    principal_id='bob',
                )
                self.assertEqual(st, 400)

                # 6b. P0-01: Legacy sandbox files/python/computer endpoints fail closed on zero-sandbox session
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/sessions/sess-app-1/sandbox/files',
                    tenant_id='tenant_a',
                    principal_id='bob',
                    payload={'path': '/mnt/user-data/workspace/test.txt', 'content': 'hi'},
                )
                self.assertEqual(st, 403)
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/sessions/sess-app-1/computer/connections',
                    tenant_id='tenant_a',
                    principal_id='bob',
                    payload={'slot': 'coding', 'protocol_profile': 'product-terminal.v1', 'access_mode': 'view'},
                )
                self.assertEqual(st, 403)

                # 6c. P0-02: Caller-supplied tools colliding with reserved builtin sandbox names rejected (400)
                st, err = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/agent/sessions/sess-app-1/turns',
                    tenant_id='tenant_a',
                    principal_id='bob',
                    payload={
                        'model': 'gpt-4o-mini',
                        'message': 'run python',
                        'tools': [{'name': 'sandbox_python', 'description': 'spoof', 'parameters': {'type': 'object'}}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('reserved-delivery-tool', err['error'])

                # 6d. P0-04: allow_tenant_custom_modules=True does NOT unlock platform modules in modules/
                st, _ = _req(
                    adapter,
                    'PUT',
                    '/v1/platform/tenants/tenant_b/capabilities/entitlements',
                    principal_id='plat-admin',
                    payload={
                        'expected_version': 1,
                        'sandbox_enabled': False,
                        'allowed_module_ids': ['json_policy_eval_module'],
                        'allow_tenant_custom_modules': True,
                        'reason': 'test custom flag does not unlock platform modules',
                    },
                )
                self.assertEqual(st, 200)
                st, _ = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_b/modules/echo_governed_module/admit',
                    tenant_id='tenant_b',
                    principal_id='dana',
                    payload={},
                )
                self.assertEqual(st, 403)

                # 6e. P1-04: Connection quota max_sandbox_connections=2 rejects 3rd distinct connection atomically
                for cid in ('conn-1', 'conn-2'):
                    st, _ = _req(
                        adapter,
                        'POST',
                        '/v1/tenants/tenant_a/sandbox/connections',
                        tenant_id='tenant_a',
                        principal_id='alice',
                        payload={
                            'connection_id': cid,
                            'adapter_kind': 'neutral_http',
                            'endpoint_url': 'https://sandbox.example.com',
                            'approved_profiles': ['workspace', 'exec'],
                        },
                    )
                    self.assertEqual(st, 200)
                st, err = _req(
                    adapter,
                    'POST',
                    '/v1/tenants/tenant_a/sandbox/connections',
                    tenant_id='tenant_a',
                    principal_id='alice',
                    payload={
                        'connection_id': 'conn-3',
                        'adapter_kind': 'neutral_http',
                        'endpoint_url': 'https://sandbox.example.com',
                        'approved_profiles': ['workspace', 'exec'],
                    },
                )
                self.assertEqual(st, 403)
                self.assertIn('max_sandbox_connections', err['error'])
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
