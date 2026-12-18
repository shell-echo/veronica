"""Integration tests for CT699 multi-tenant RBAC separation-of-duties policy layer."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import tempfile
from typing import Optional
import unittest
from unittest import mock

from veronica.adapters import (
    DeterministicStubLlmAdapter,
    HmacSignatureAdapter,
    MultiTenantAsgiAdapter,
    RBAC_POLICY_ENV_VAR,
    RBAC_POLICY_FORMAT,
    RbacPolicyPort,
    StaticTenantRbacPolicy,
    load_rbac_policy_file,
)
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime


async def _asgi_req(
    app: MultiTenantAsgiAdapter,
    secret: str,
    method: str,
    path: str,
    tenant: str,
    principal: str,
    body: Optional[dict] = None,
    *,
    sig_version: int = 1,
) -> tuple:
    raw = json.dumps(body).encode('utf-8') if body is not None else b''
    hdrs = sign_interservice_headers(
        secret,
        method,
        path,
        raw,
        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
        sig_version=sig_version,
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
    chunks = []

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


class TestMultiTenantRbacPolicy(unittest.TestCase):
    def test_policy_loader_validation_and_symlink_rejection(self) -> None:
        with self.assertRaisesRegex(ValueError, 'rbac-invalid-role:superuser'):
            StaticTenantRbacPolicy({'tenant-a': {'p-1': ['superuser']}})
        with self.assertRaisesRegex(ValueError, 'rbac-invalid-roles'):
            StaticTenantRbacPolicy({'tenant-a': {'p-1': 'auditor'}})  # type: ignore[dict-item]

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            real_path = root / 'rbac.json'
            real_path.write_text(
                json.dumps({
                    'format': RBAC_POLICY_FORMAT,
                    'tenants': {'tenant-a': {'p-audit': ['auditor']}},
                }),
                encoding='utf-8',
            )
            policy = load_rbac_policy_file(real_path)
            self.assertIsInstance(policy, RbacPolicyPort)
            policy.authorize(tenant_id='tenant-a', principal_id='p-audit', permission='agent:audit')
            with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:agent:grant:write'):
                policy.authorize(tenant_id='tenant-a', principal_id='p-audit', permission='agent:grant:write')
            with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:agent:audit'):
                policy.authorize(tenant_id='tenant-a', principal_id='p-unknown', permission='agent:audit')

            link_path = root / 'rbac_link.json'
            os.symlink(real_path, link_path)
            with self.assertRaisesRegex(ValueError, 'rbac-policy-symlink-rejected'):
                load_rbac_policy_file(link_path)

            bad_fmt = root / 'bad_fmt.json'
            bad_fmt.write_text(json.dumps({'format': 'wrong', 'tenants': {}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'rbac-policy-invalid-format'):
                load_rbac_policy_file(bad_fmt)

    def test_separation_of_duties_over_asgi_and_env_loader(self) -> None:
        secret = 'ct699-rbac-hmac-secret-test-0123456789'
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            policy_file = root / 'rbac_policy.json'
            policy_file.write_text(
                json.dumps({
                    'format': RBAC_POLICY_FORMAT,
                    'tenants': {
                        'tenant-sec': {
                            'p-admin': ['tenant_admin'],
                            'p-mod': ['module_operator'],
                            'p-agent': ['agent_operator'],
                            'p-agent-2': ['agent_operator'],
                            'p-audit': ['auditor'],
                        }
                    },
                }),
                encoding='utf-8',
            )

            with mock.patch.dict(os.environ, {RBAC_POLICY_ENV_VAR: str(policy_file)}):
                rt = MultiTenantPlatformRuntime(root / 'data', llm_provider=DeterministicStubLlmAdapter())
            app = MultiTenantAsgiAdapter(
                rt,
                signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)),
            )
            try:
                # 1. tenant_admin delegates an Agent grant to p-agent -> 200
                st, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/grants',
                    'tenant-sec', 'p-admin',
                    {
                        'grant_id': 'g-rbac-1',
                        'principal_id': 'p-agent',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 200,
                        'max_tokens_per_call': 50,
                    },
                ))
                self.assertEqual(st, 200)

                # 2. module_operator admits echo_governed_module -> 200; cannot issue agent grant -> 403
                st_adm, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/modules/echo_governed_module/admit',
                    'tenant-sec', 'p-mod', {},
                ))
                self.assertEqual(st_adm, 200)
                st_mod_g, mod_g_err = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/grants',
                    'tenant-sec', 'p-mod',
                    {'grant_id': 'g-forbid', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50},
                ))
                self.assertEqual(st_mod_g, 403)
                self.assertIn('rbac-permission-denied:agent:grant:write', json.dumps(mod_g_err))

                # 3. agent_operator lists own grant & executes turn -> 200; cannot revoke module or issue grant -> 403
                st_lg, lg = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/agent/grants',
                    'tenant-sec', 'p-agent',
                ))
                self.assertEqual(st_lg, 200)
                self.assertEqual(lg['grant_count'], 1)

                st_turn, turn = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/turns',
                    'tenant-sec', 'p-agent',
                    {
                        'grant_id': 'g-rbac-1',
                        'work_order_id': 'wo-rbac-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'rbac allowed turn'}],
                        'max_tokens': 20,
                    },
                ))
                self.assertEqual(st_turn, 200)
                self.assertEqual(turn['status'], 'completed')

                st_ag_rev_mod, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/modules/echo_governed_module/revoke',
                    'tenant-sec', 'p-agent', {},
                ))
                self.assertEqual(st_ag_rev_mod, 403)

                st_ag_issue, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/grants',
                    'tenant-sec', 'p-agent',
                    {'grant_id': 'g-self', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50},
                ))
                self.assertEqual(st_ag_issue, 403)

                # 4. auditor can read module/agent audit snapshots & list workorders -> 200; cannot write/execute -> 403
                for get_path in (
                    '/v1/tenants/tenant-sec/workorders',
                    '/v1/tenants/tenant-sec/modules',
                    '/v1/tenants/tenant-sec/modules/audit',
                    '/v1/tenants/tenant-sec/agent/grants',
                    '/v1/tenants/tenant-sec/agent/audit',
                ):
                    st_a, _ = asyncio.run(_asgi_req(app, secret, 'GET', get_path, 'tenant-sec', 'p-audit'))
                    self.assertEqual(st_a, 200, msg=get_path)

                st_au_wo, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/workorders/wo-forbid/run',
                    'tenant-sec', 'p-audit', {},
                ))
                self.assertEqual(st_au_wo, 403)

                st_au_turn, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/turns',
                    'tenant-sec', 'p-audit',
                    {
                        'grant_id': 'g-rbac-1',
                        'work_order_id': 'wo-rbac-1',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'blocked'}],
                        'max_tokens': 10,
                    },
                ))
                self.assertEqual(st_au_turn, 403)

                # 5. Unlisted principal inside same tenant is default-denied -> 403
                st_unk, _ = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/modules',
                    'tenant-sec', 'p-unlisted',
                ))
                self.assertEqual(st_unk, 403)

                # 6. Read-only GET /v1/tenants/<t>/rbac/whoami permission introspection (zero cross-principal PII)
                st_wa, wa = asyncio.run(_asgi_req(app, secret, 'GET', '/v1/tenants/tenant-sec/rbac/whoami', 'tenant-sec', 'p-admin'))
                self.assertEqual(st_wa, 200)
                self.assertTrue(wa['rbac_enabled'])
                self.assertIn('agent:grant:write', wa['permissions'])
                st_wg, wg = asyncio.run(_asgi_req(app, secret, 'GET', '/v1/tenants/tenant-sec/rbac/whoami', 'tenant-sec', 'p-agent'))
                self.assertEqual(st_wg, 200)
                self.assertIn('agent:turn:execute', wg['permissions'])
                self.assertNotIn('agent:grant:write', wg['permissions'])
                st_wu, wu = asyncio.run(_asgi_req(app, secret, 'GET', '/v1/tenants/tenant-sec/rbac/whoami', 'tenant-sec', 'p-unlisted'))
                self.assertEqual(st_wu, 200)
                self.assertEqual(wu['permissions'], [])
                st_wx, _ = asyncio.run(_asgi_req(app, secret, 'GET', '/v1/tenants/tenant-sec/rbac/whoami', 'tenant-other', 'p-admin'))
                self.assertEqual(st_wx, 403)

                # 6b. CT716 RBAC separation of duties on /agent/sessions:
                #     - p-agent creates session and runs a turn;
                #     - p-audit cannot create/turn/delete (403) and gets non-PII metadata only on GET (messages==[], system_prompt=='');
                #     - p-admin can inspect non-PII metadata and emergency-delete p-agent's session (BP03R2 erasure)
                st_sc_aud, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/sessions',
                    'tenant-sec', 'p-audit', {'session_id': 's-aud-deny', 'grant_id': 'g-rbac-1'},
                ))
                self.assertEqual(st_sc_aud, 403)
                st_sc, sc = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/sessions',
                    'tenant-sec', 'p-agent',
                    {'session_id': 's-rbac-1', 'grant_id': 'g-rbac-1', 'system_prompt': 'PRIVATE_RBAC_PROMPT'},
                ))
                self.assertEqual(st_sc, 200)
                st_st, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1/turns',
                    'tenant-sec', 'p-agent',
                    {'work_order_id': 'wo-rbac-s1', 'model': 'gpt-4o-mini', 'message': 'PRIVATE_USER_TEXT', 'max_tokens': 10},
                ))
                self.assertEqual(st_st, 200)
                st_saud, saud = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1',
                    'tenant-sec', 'p-audit',
                ))
                self.assertEqual(st_saud, 200)
                self.assertEqual(saud['messages'], [])
                self.assertEqual(saud['system_prompt'], '')
                self.assertNotIn('PRIVATE_USER_TEXT', json.dumps(saud))
                self.assertNotIn('PRIVATE_RBAC_PROMPT', json.dumps(saud))
                # Auditor session listing must not leak system_prompt
                st_slist_aud, slist_aud = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/agent/sessions',
                    'tenant-sec', 'p-audit',
                ))
                self.assertEqual(st_slist_aud, 200)
                self.assertNotIn('PRIVATE_RBAC_PROMPT', json.dumps(slist_aud))
                for s_item in slist_aud.get('sessions', []):
                    self.assertNotIn('system_prompt', s_item)
                # /tree isolation: owner sees entries; peer agent_operator gets 403; auditor/admin get metadata only
                st_tree_own, tree_own = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1/tree',
                    'tenant-sec', 'p-agent', sig_version=2,
                ))
                self.assertEqual(st_tree_own, 200)
                self.assertIn('PRIVATE_USER_TEXT', json.dumps(tree_own))
                st_tree_peer, _ = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1/tree',
                    'tenant-sec', 'p-agent-2', sig_version=2,
                ))
                self.assertEqual(st_tree_peer, 403)
                for priv_caller in ('p-audit', 'p-admin'):
                    st_tree_priv, tree_priv = asyncio.run(_asgi_req(
                        app, secret, 'GET', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1/tree',
                        'tenant-sec', priv_caller, sig_version=2,
                    ))
                    self.assertEqual(st_tree_priv, 200)
                    self.assertEqual(tree_priv['entries'], [])
                    self.assertEqual(tree_priv['active_path'], [])
                    self.assertNotIn('PRIVATE_USER_TEXT', json.dumps(tree_priv))
                    self.assertNotIn('PRIVATE_RBAC_PROMPT', json.dumps(tree_priv))
                st_sdel_aud, _ = asyncio.run(_asgi_req(
                    app, secret, 'DELETE', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1',
                    'tenant-sec', 'p-audit', {'reason': 'auditor-forbidden'},
                ))
                self.assertEqual(st_sdel_aud, 403)
                # Second agent_operator must be denied 403 on p-agent's session GET & DELETE
                st_sg_other, _ = asyncio.run(_asgi_req(
                    app, secret, 'GET', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1',
                    'tenant-sec', 'p-agent-2',
                ))
                self.assertEqual(st_sg_other, 403)
                st_sd_other, _ = asyncio.run(_asgi_req(
                    app, secret, 'DELETE', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1',
                    'tenant-sec', 'p-agent-2', {'reason': 'other-agent-forbidden'},
                ))
                self.assertEqual(st_sd_other, 403)
                st_sdel_adm, sdel_adm = asyncio.run(_asgi_req(
                    app, secret, 'DELETE', '/v1/tenants/tenant-sec/agent/sessions/s-rbac-1',
                    'tenant-sec', 'p-admin', {'reason': 'admin-emergency-erasure'},
                ))
                self.assertEqual(st_sdel_adm, 200)
                self.assertEqual(sdel_adm['state'], 'deleted')
                self.assertEqual(sdel_adm['deleted_by_principal_id'], 'p-admin')
                self.assertEqual(sdel_adm['erased_message_count'], 2)

                # 7. Emergency revoke: tenant_admin revokes delegated p-agent grant -> subsequent p-agent turn blocked 403
                st_erev, erev = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/grants/g-rbac-1/revoke',
                    'tenant-sec', 'p-admin', {},
                ))
                self.assertEqual(st_erev, 200)
                self.assertEqual(erev['state'], 'revoked')
                st_post_rev, _ = asyncio.run(_asgi_req(
                    app, secret, 'POST', '/v1/tenants/tenant-sec/agent/turns',
                    'tenant-sec', 'p-agent',
                    {
                        'grant_id': 'g-rbac-1',
                        'work_order_id': 'wo-rbac-2',
                        'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'must be blocked after emergency revoke'}],
                        'max_tokens': 10,
                    },
                ))
                self.assertEqual(st_post_rev, 403)

                # 8. Readiness probe reflects RUNNING -> DRAINING -> CLOSED lifecycle transitions
                r_ok, r_pay = rt.readiness()
                self.assertTrue(r_ok)
                self.assertNotIn('lifecycle', r_pay['checks'])
                rt.begin_drain()
                r_drain, r_drain_pay = rt.readiness()
                self.assertFalse(r_drain)
                self.assertEqual(r_drain_pay['status'], 'not_ready')
                self.assertEqual(r_drain_pay['checks']['lifecycle'], 'draining')
            finally:
                rt.close()
            r_closed, r_closed_pay = rt.readiness()
            self.assertFalse(r_closed)
            self.assertEqual(r_closed_pay['status'], 'not_ready')
            self.assertEqual(r_closed_pay['checks']['lifecycle'], 'closed')


if __name__ == '__main__':
    unittest.main()
