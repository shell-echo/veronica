"""Stage 2B tests: read-only Capability Hub catalog API, per-section RBAC, zero sync Sandbox probes."""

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
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class _PoisonedSyncProbeSandboxProvider:
    """Raises AssertionError if GET /capabilities/catalog ever triggers a synchronous remote probe."""

    def provider_name(self) -> str:
        return 'poisoned-probe-sandbox'

    def is_configured(self) -> bool:
        return True

    def health(self) -> dict:
        raise AssertionError('GET /capabilities/catalog MUST NOT call sandbox_provider.health() synchronously')

    def list_capabilities(self) -> list[dict]:
        raise AssertionError('GET /capabilities/catalog MUST NOT call sandbox_provider.list_capabilities() synchronously')

    def list_network_policies(self) -> list[dict]:
        raise AssertionError('GET /capabilities/catalog MUST NOT call sandbox_provider.list_network_policies() synchronously')

    def create_workspace(self, *a, **kw):
        raise AssertionError('unexpected call')

    def inspect_workspace(self, *a, **kw):
        raise AssertionError('unexpected call')

    def ensure_capability(self, *a, **kw):
        raise AssertionError('unexpected call')

    def detach_capability(self, *a, **kw):
        raise AssertionError('unexpected call')

    def exec_in_workspace(self, *a, **kw):
        raise AssertionError('unexpected call')

    def execute_workspace_python(self, *a, **kw):
        raise AssertionError('unexpected call')

    def list_workspace_files(self, *a, **kw):
        raise AssertionError('unexpected call')

    def read_workspace_file(self, *a, **kw):
        raise AssertionError('unexpected call')

    def write_workspace_file(self, *a, **kw):
        raise AssertionError('unexpected call')

    def issue_slot_grant(self, *a, **kw):
        raise AssertionError('unexpected call')

    def revoke_grant(self, *a, **kw):
        raise AssertionError('unexpected call')

    def destroy_workspace(self, *a, **kw):
        raise AssertionError('unexpected call')


async def _asgi_get(app: MultiTenantAsgiAdapter, secret: str, path: str, tenant: str, principal: str) -> tuple[int, dict]:
    hdrs = sign_interservice_headers(
        secret,
        'GET',
        path,
        b'',
        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
        sig_version=2,
    )
    scope = {
        'type': 'http',
        'asgi': {'version': '3.0'},
        'http_version': '1.1',
        'method': 'GET',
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
            return {'type': 'http.request', 'body': b'', 'more_body': False}
        return {'type': 'http.disconnect'}

    async def send(msg):
        nonlocal status_code
        if msg['type'] == 'http.response.start':
            status_code = msg['status']
        elif msg['type'] == 'http.response.body':
            chunks.append(msg.get('body', b''))

    await app(scope, receive, send)
    return status_code, json.loads(b''.join(chunks).decode('utf-8'))


class TestCapabilityHubCatalogApi(unittest.TestCase):
    def test_zero_sync_probes_per_section_rbac_and_catalog_states(self) -> None:
        secret = 'stage2b-capability-hub-hmac-secret-0123456789'
        policy = StaticTenantRbacPolicy({
            'acme': {
                'admin': ['tenant_admin'],
                'auditor': ['auditor'],
                'modop': ['module_operator'],
                'agentop': ['agent_operator'],
                'woop': ['workorder_operator'],
            }
        })
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                data_dir=Path(td),
                sandbox_provider=_PoisonedSyncProbeSandboxProvider(),
                rbac_policy=policy,
            )
            self.addCleanup(rt.close)

            # Register three sandbox connections representing different catalog states
            sbx_store = rt._get_sandbox_state_store(create=True)
            assert sbx_store is not None
            c_ok = sbx_store.upsert_connection(
                tenant_id='acme',
                connection_id='conn-healthy',
                adapter_kind='shell_echo_provider',
                endpoint_url='https://sbx1.acme.internal',
                service_identity='https://sbx1.acme.internal',
                logical_secret_id='acme-sbx-1',
                egress_scope='corp',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True,
                approved_profiles=['workspace', 'exec', 'files'],
            )
            sbx_store.transition_connection_state(
                tenant_id='acme', connection_id='conn-healthy', new_state='active',
                expected_version=c_ok['version'], formal_admitted=True,
            )
            sbx_store.record_connection_health_snapshot(
                tenant_id='acme', connection_id='conn-healthy', health_status='healthy',
            )

            c_down = sbx_store.upsert_connection(
                tenant_id='acme',
                connection_id='conn-down',
                adapter_kind='neutral_http',
                endpoint_url='https://sbx2.acme.internal',
                service_identity='https://sbx2.acme.internal',
                logical_secret_id='acme-sbx-2',
                egress_scope='corp',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True,
                approved_profiles=['workspace', 'exec'],
            )
            sbx_store.transition_connection_state(
                tenant_id='acme', connection_id='conn-down', new_state='active',
                expected_version=c_down['version'], formal_admitted=True,
            )
            sbx_store.record_connection_health_snapshot(
                tenant_id='acme', connection_id='conn-down', health_status='unhealthy', health_error='conn-refused',
            )

            sbx_store.upsert_connection(
                tenant_id='acme',
                connection_id='conn-draft',
                adapter_kind='neutral_http',
                endpoint_url='https://sbx3.acme.internal',
                service_identity='https://sbx3.acme.internal',
                logical_secret_id='acme-sbx-3',
                egress_scope='corp',
                guarantee_tier='single_dispatch_attempt',
                endpoint_fencing_proven=False,
                approved_profiles=['workspace'],
            )

            app = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(secret)))

            # 1. Admin gets full read-only catalog with ZERO synchronous sandbox HTTP probes
            st, body = asyncio.run(_asgi_get(app, secret, '/v1/tenants/acme/capabilities/catalog', 'acme', 'admin'))
            self.assertEqual(st, 200)
            self.assertTrue(body['read_only'])
            self.assertFalse(body['synchronous_remote_probes'])

            sbx = body['sections']['sandboxes']
            self.assertTrue(sbx['authorized'])
            by_id = {c['connection_id']: c for c in sbx['connections']}
            self.assertEqual(by_id['conn-healthy']['catalog_state'], 'dependencies_satisfied')
            self.assertEqual(by_id['conn-down']['catalog_state'], 'temporarily_unavailable')
            self.assertEqual(by_id['conn-draft']['catalog_state'], 'requires_config_or_approval')

            # Profiles reflect active healthy capabilities + experimental web_preview requires approval
            prof_by_alias = {p['alias']: p for p in sbx['profiles']}
            self.assertEqual(prof_by_alias['exec']['catalog_state'], 'dependencies_satisfied')
            self.assertEqual(prof_by_alias['web_preview']['catalog_state'], 'requires_config_or_approval')

            # Backend skills are strictly marked backend_skill_package_revision
            skills_sec = body['sections']['skills']
            self.assertTrue(skills_sec['authorized'])
            self.assertEqual(skills_sec['separation_policy'], 'strict_backend_package_only')

            # 2. auditor & agent_operator see ONLY active connections (draft hidden from non-admins; P1-09)
            for non_admin in ('auditor', 'agentop'):
                st_na, na_body = asyncio.run(_asgi_get(app, secret, '/v1/tenants/acme/capabilities/catalog', 'acme', non_admin))
                self.assertEqual(st_na, 200)
                self.assertTrue(na_body['sections']['sandboxes']['authorized'])
                na_conn_ids = {c['connection_id'] for c in na_body['sections']['sandboxes']['connections']}
                self.assertIn('conn-healthy', na_conn_ids)
                self.assertNotIn('conn-draft', na_conn_ids, f'{non_admin} must not see draft connections')

            # 3. Stale health snapshot (>300s) drops from healthy -> stale/discoverable (P2-02)
            c_stale = sbx_store.upsert_connection(
                tenant_id='acme',
                connection_id='conn-stale',
                adapter_kind='neutral_http',
                endpoint_url='https://sbx4.acme.internal',
                service_identity='https://sbx4.acme.internal',
                logical_secret_id='acme-sbx-4',
                egress_scope='corp',
                guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True,
                approved_profiles=['workspace'],
            )
            sbx_store.transition_connection_state(
                tenant_id='acme', connection_id='conn-stale', new_state='active',
                expected_version=c_stale['version'], formal_admitted=True,
            )
            sbx_store.record_connection_health_snapshot(
                tenant_id='acme', connection_id='conn-stale', health_status='healthy', checked_at=1.0,
            )
            st_ttl, ttl_body = asyncio.run(_asgi_get(app, secret, '/v1/tenants/acme/capabilities/catalog', 'acme', 'admin'))
            self.assertEqual(st_ttl, 200)
            stale_entry = next(c for c in ttl_body['sections']['sandboxes']['connections'] if c['connection_id'] == 'conn-stale')
            self.assertEqual(stale_entry['health_status'], 'stale')
            self.assertEqual(stale_entry['catalog_state'], 'discoverable')

            # 4. module_operator sees tools_and_integrations ONLY; sandboxes & skills leak ZERO names/counts
            st_mod, mod_body = asyncio.run(_asgi_get(app, secret, '/v1/tenants/acme/capabilities/catalog', 'acme', 'modop'))
            self.assertEqual(st_mod, 200)
            self.assertTrue(mod_body['sections']['tools_and_integrations']['authorized'])
            self.assertFalse(mod_body['sections']['sandboxes']['authorized'])
            self.assertEqual(mod_body['sections']['sandboxes']['connections'], [])
            self.assertEqual(mod_body['sections']['sandboxes']['profiles'], [])
            self.assertFalse(mod_body['sections']['skills']['authorized'])
            self.assertEqual(mod_body['sections']['skills']['governed_packages'], [])

            # 5. workorder_operator lacks all catalog permissions -> 403 fail-closed
            st_wo, _ = asyncio.run(_asgi_get(app, secret, '/v1/tenants/acme/capabilities/catalog', 'acme', 'woop'))
            self.assertEqual(st_wo, 403)

            # 6. Cross-tenant caller -> 403 fail-closed
            st_cross, _ = asyncio.run(_asgi_get(app, secret, '/v1/tenants/acme/capabilities/catalog', 'beta', 'admin'))
            self.assertEqual(st_cross, 403)


if __name__ == '__main__':
    unittest.main()
