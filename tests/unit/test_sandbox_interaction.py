from __future__ import annotations

import asyncio
import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters.http_boundary import (
    HmacSignatureAdapter,
    MultiTenantAsgiAdapter,
)
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.sandbox_browser_cdp import _CONTAINER_CDP_DRIVER, build_container_browser_command
from veronica.adapters.sandbox_state_store import SandboxStateConflictError, SqliteSandboxStateStore
from veronica.sandbox_interaction import (
    CURRENT_SCHEMA_VERSION,
    SandboxInteractionPolicy,
    TENANT_DEFAULT_SCOPE_KEY,
    scope_key_for_app,
)
from veronica.tenant_runtime import (
    InterserviceAuthVerifier,
    MultiTenantPlatformRuntime,
    sign_interservice_headers,
)


async def _asgi_req(
    app: MultiTenantAsgiAdapter,
    secret: str,
    method: str,
    path_with_query: str,
    tenant: str,
    principal: str,
    body_obj: dict | None = None,
) -> tuple[int, dict]:
    raw_body = json.dumps(body_obj).encode('utf-8') if body_obj is not None else b''
    path_only, _, qs = path_with_query.partition('?')
    extra = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
    if body_obj is not None:
        extra['Content-Type'] = 'application/json'
    hdrs = sign_interservice_headers(
        secret,
        method,
        path_with_query,
        raw_body,
        extra_headers=extra,
        sig_version=2,
    )
    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'http_version': '1.1',
        'method': method,
        'scheme': 'http',
        'path': path_only,
        'raw_path': path_only.encode('utf-8'),
        'query_string': qs.encode('utf-8'),
        'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in hdrs.items()],
    }
    sent = False
    status_code = 0
    chunks: list[bytes] = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {'type': 'http.request', 'body': raw_body, 'more_body': False}
        return {'type': 'http.disconnect'}

    async def send(msg):
        nonlocal status_code
        if msg['type'] == 'http.response.start':
            status_code = msg['status']
        elif msg['type'] == 'http.response.body':
            chunks.append(msg.get('body', b''))

    await app(scope, receive, send)
    return status_code, json.loads(b''.join(chunks).decode('utf-8'))


class TestSandboxInteractionPolicyContract(unittest.TestCase):
    def test_presets_and_custom_normalization(self) -> None:
        inst = SandboxInteractionPolicy.from_preset('instant')
        self.assertEqual(inst.preset, 'instant')
        self.assertEqual(inst.cursor_visibility, 'hidden')
        self.assertEqual(inst.cursor_motion, 'instant')
        self.assertFalse(inst.click_feedback)
        self.assertEqual(inst.typing_cadence, 'instant')
        self.assertEqual(inst.scroll_motion, 'instant')
        self.assertEqual(inst.pre_action_pause_ms, 0)

        bal = SandboxInteractionPolicy.default()
        self.assertEqual(bal.preset, 'balanced')
        self.assertEqual(bal.cursor_visibility, 'page')
        self.assertEqual(bal.cursor_motion, 'smooth')
        self.assertEqual(bal.pre_action_pause_ms, 0)

        hum = SandboxInteractionPolicy.from_preset('humanized')
        self.assertEqual(hum.preset, 'humanized')
        self.assertEqual(hum.cursor_visibility, 'desktop_preferred')
        self.assertEqual(hum.cursor_motion, 'bezier')
        self.assertEqual(hum.typing_cadence, 'human')
        self.assertEqual(hum.pre_action_pause_ms, 120)

        custom = SandboxInteractionPolicy.from_payload({'preset': 'humanized', 'pre_action_pause_ms': 240})
        self.assertEqual(custom.preset, 'custom')
        self.assertEqual(custom.cursor_motion, 'bezier')
        self.assertEqual(custom.pre_action_pause_ms, 240)

        re_inferred = SandboxInteractionPolicy.from_payload({
            'preset': 'custom',
            'cursor_visibility': 'hidden',
            'cursor_motion': 'instant',
            'click_feedback': False,
            'typing_cadence': 'instant',
            'scroll_motion': 'instant',
            'pre_action_pause_ms': 0,
        })
        self.assertEqual(re_inferred.preset, 'instant')

    def test_fail_closed_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, 'unsupported-schema-version'):
            SandboxInteractionPolicy.from_payload({'schema_version': CURRENT_SCHEMA_VERSION + 1})
        with self.assertRaisesRegex(ValueError, 'invalid-range'):
            SandboxInteractionPolicy.from_payload({'pre_action_pause_ms': 999})
        with self.assertRaisesRegex(ValueError, 'invalid-range'):
            SandboxInteractionPolicy.from_payload({'pre_action_pause_ms': -1})
        with self.assertRaisesRegex(ValueError, 'invalid-enum:cursor_visibility'):
            SandboxInteractionPolicy.from_payload({'cursor_visibility': 'overlay_and_x11'})
        with self.assertRaisesRegex(ValueError, 'invalid-bool:click_feedback'):
            SandboxInteractionPolicy.from_payload({'click_feedback': 'yes'})
        with self.assertRaisesRegex(ValueError, 'invalid-app-id'):
            scope_key_for_app('   ')


class TestSandboxInteractionPersistence(unittest.TestCase):
    def test_monotonic_cas_and_inherit_tombstone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SqliteSandboxStateStore(Path(tmp) / 'sandbox_state.db')
            try:
                self.assertIsNone(
                    store.get_interaction_policy(tenant_id='acme', scope_key=TENANT_DEFAULT_SCOPE_KEY),
                )
                with self.assertRaises(SandboxStateConflictError):
                    store.upsert_interaction_policy(
                        tenant_id='acme',
                        scope_key=TENANT_DEFAULT_SCOPE_KEY,
                        policy={'preset': 'humanized'},
                        expected_version=1,
                    )

                r1 = store.upsert_interaction_policy(
                    tenant_id='acme',
                    scope_key=TENANT_DEFAULT_SCOPE_KEY,
                    policy={'preset': 'humanized'},
                    expected_version=0,
                    updated_by='principal:alice',
                    reason='demo-mode',
                )
                self.assertEqual(r1['version'], 1)
                self.assertFalse(r1['inherited'])
                self.assertEqual(r1['policy']['preset'], 'humanized')

                # App override -> inherit tombstone -> re-override keeps monotonic versions (1 -> 2 -> 3)
                app_scope, _ = scope_key_for_app('sales-desk')
                a1 = store.upsert_interaction_policy(
                    tenant_id='acme',
                    scope_key=app_scope,
                    policy={'preset': 'instant'},
                    expected_version=0,
                    updated_by='principal:alice',
                )
                self.assertEqual(a1['version'], 1)

                a2 = store.upsert_interaction_policy(
                    tenant_id='acme',
                    scope_key=app_scope,
                    policy=None,
                    expected_version=1,
                    inherited=True,
                    updated_by='principal:alice',
                    reason='revert-to-tenant',
                )
                self.assertEqual(a2['version'], 2)
                self.assertTrue(a2['inherited'])
                self.assertIsNone(a2['policy'])

                with self.assertRaises(SandboxStateConflictError):
                    store.upsert_interaction_policy(
                        tenant_id='acme',
                        scope_key=app_scope,
                        policy={'preset': 'balanced'},
                        expected_version=1,
                    )
                a3 = store.upsert_interaction_policy(
                    tenant_id='acme',
                    scope_key=app_scope,
                    policy={'preset': 'balanced'},
                    expected_version=2,
                )
                self.assertEqual(a3['version'], 3)
                self.assertFalse(a3['inherited'])
            finally:
                store.close()


class TestSandboxInteractionHttpAndRuntime(unittest.TestCase):
    def test_asgi_get_put_rbac_and_conflict_mapping(self) -> None:
        secret = 'sandbox-interaction-policy-hmac-secret-0123456789'
        policy = StaticTenantRbacPolicy({
            'acme': {
                'admin': ['tenant_admin'],
                'bob': ['agent_operator'],
            }
        })
        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(data_dir=Path(tmp), rbac_policy=policy)
            self.addCleanup(rt.close)
            app = MultiTenantAsgiAdapter(
                rt,
                signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)),
            )

            # 1. Initial GET returns system default balanced
            st0, body0 = asyncio.run(
                _asgi_req(app, secret, 'GET', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'admin'),
            )
            self.assertEqual(st0, 200)
            self.assertEqual(body0['source'], 'system_default')
            self.assertEqual(body0['scope_version'], 0)
            self.assertEqual(body0['effective']['preset'], 'balanced')

            # 2. Non-admin operator cannot PUT (403)
            st_deny, _ = asyncio.run(
                _asgi_req(
                    app, secret, 'PUT', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'bob',
                    {'expected_version': 0, 'preset': 'humanized'},
                ),
            )
            self.assertEqual(st_deny, 403)

            # 3. Admin PUT updates tenant default to humanized
            st1, body1 = asyncio.run(
                _asgi_req(
                    app, secret, 'PUT', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'admin',
                    {'expected_version': 0, 'preset': 'humanized', 'reason': 'enable-humanized-cursor'},
                ),
            )
            self.assertEqual(st1, 200)
            self.assertEqual(body1['source'], 'tenant_default')
            self.assertEqual(body1['scope_version'], 1)
            self.assertEqual(body1['effective']['cursor_motion'], 'bezier')
            self.assertEqual(body1['effective']['cursor_visibility'], 'desktop_preferred')
            self.assertEqual(body1['tenant_policy']['updated_by'], 'principal:admin')
            self.assertEqual(body1['tenant_policy']['reason'], 'enable-humanized-cursor')

            # 4. Operator GET receives effective policy but NOT admin audit fields
            st_op, body_op = asyncio.run(
                _asgi_req(app, secret, 'GET', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'bob'),
            )
            self.assertEqual(st_op, 200)
            self.assertFalse(body_op['can_manage'])
            self.assertEqual(body_op['effective']['preset'], 'humanized')
            self.assertNotIn('updated_by', body_op['tenant_policy'])
            self.assertNotIn('reason', body_op['tenant_policy'])

            # 5. Stale CAS PUT returns HTTP 409 Conflict
            st_stale, _ = asyncio.run(
                _asgi_req(
                    app, secret, 'PUT', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'admin',
                    {'expected_version': 0, 'preset': 'instant'},
                ),
            )
            self.assertEqual(st_stale, 409)

            # 6. Conflicting query/body app_id returns HTTP 400
            st_bad, _ = asyncio.run(
                _asgi_req(
                    app, secret, 'PUT', '/v1/tenants/acme/sandbox/interaction-policy?app_id=app-a', 'acme', 'admin',
                    {'app_id': 'app-b', 'preset': 'instant'},
                ),
            )
            self.assertEqual(st_bad, 400)

            # 7. Tenant default cannot set inherit=True (400)
            st_inh, _ = asyncio.run(
                _asgi_req(
                    app, secret, 'PUT', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'admin',
                    {'inherit': True, 'expected_version': 1},
                ),
            )
            self.assertEqual(st_inh, 400)

            # 8. Non-existent app_id returns HTTP 404
            st_404, _ = asyncio.run(
                _asgi_req(
                    app, secret, 'PUT', '/v1/tenants/acme/sandbox/interaction-policy', 'acme', 'admin',
                    {'app_id': 'missing-app', 'preset': 'instant'},
                ),
            )
            self.assertEqual(st_404, 404)

    def test_container_cdp_driver_compiles_cleanly(self) -> None:
        compile(_CONTAINER_CDP_DRIVER, '<container_cdp_driver>', 'exec')
        cmd = build_container_browser_command({
            'op': 'action',
            'tab_id': 'tab_1',
            'snapshot_id': 'snap_1',
            'action': {'kind': 'click', 'ref': 1},
            'interaction': SandboxInteractionPolicy.from_preset('humanized').to_driver_dict(),
        })
        self.assertIn('python3 -c', cmd)


if __name__ == '__main__':
    unittest.main()
