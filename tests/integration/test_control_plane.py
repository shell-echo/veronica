"""Integration and security tests for Veronica Enterprise Control Plane (Tenant Registry, Dynamic RBAC, Budget Recovery, Audit)."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import tempfile
import unittest

from veronica.adapters.control_plane_boundary import (
    CONTROL_PLANE_DB_DIRNAME,
    CONTROL_PLANE_DB_FILENAME,
    ControlPlaneConflictError,
    PostgresControlPlaneStore,
    SqliteControlPlaneStore,
    canonical_digest,
    verify_control_plane_audit_chain,
)
from veronica.adapters.http_boundary import (
    HttpAdapterRequest,
    MultiTenantAsgiAdapter,
)
from veronica.adapters.rbac_boundary import (
    StaticPlatformAdminPolicy,
    StaticTenantRbacPolicy,
    load_platform_admin_policy_file,
)
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.multi_process_topology import (
    InterserviceAuthVerifier,
    sign_interservice_headers,
)
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    build_openapi_schema,
)


_TEST_SECRET = 'veronica-control-plane-test-secret-0123456789'


def _sign_v2(
    method: str,
    path: str,
    body: bytes,
    *,
    principal_id: str,
    tenant_id: str | None = None,
    sig_version: int = 2,
) -> tuple[tuple[str, str], ...]:
    extra: dict[str, str] = {'X-Veronica-Principal-Id': principal_id}
    if tenant_id is not None:
        extra['X-Veronica-Tenant-Id'] = tenant_id
    hdrs = sign_interservice_headers(
        _TEST_SECRET,
        method,
        path,
        body,
        extra_headers=extra,
        sig_version=sig_version,
        signed_headers=tuple(extra.keys()) if sig_version == 2 else None,
    )
    return tuple(hdrs.items())


def _json_req(
    adapter: MultiTenantAsgiAdapter,
    method: str,
    path: str,
    *,
    principal_id: str,
    tenant_id: str | None = None,
    payload: dict | None = None,
    sig_version: int = 2,
    unsigned: bool = False,
) -> tuple[int, dict]:
    raw = json.dumps(payload, sort_keys=True).encode('utf-8') if payload is not None else b''
    if unsigned:
        hdrs: list[tuple[str, str]] = [('X-Veronica-Principal-Id', principal_id)]
        if tenant_id is not None:
            hdrs.append(('X-Veronica-Tenant-Id', tenant_id))
        headers = tuple(hdrs)
    else:
        headers = _sign_v2(
            method,
            path,
            raw,
            principal_id=principal_id,
            tenant_id=tenant_id,
            sig_version=sig_version,
        )
    resp = adapter.handle_request(HttpAdapterRequest(method=method, path=path, headers=headers, body=raw))
    return resp.status_code, json.loads(resp.body.decode('utf-8'))


class TestEnterpriseControlPlane(unittest.TestCase):
    def _make_stack(
        self,
        data_dir: Path,
        *,
        with_platform_policy: bool = True,
        with_tenant_rbac: bool = False,
        with_hmac: bool = True,
        require_registered_tenant: bool = False,
    ) -> tuple[MultiTenantPlatformRuntime, MultiTenantAsgiAdapter]:
        platform_policy = (
            StaticPlatformAdminPolicy({
                'plat-admin': ['platform_admin'],
                'plat-auditor': ['platform_auditor'],
                'plat-budget': ['budget_recovery_operator'],
                'plat-lifecycle': ['tenant_lifecycle_operator'],
            })
            if with_platform_policy
            else None
        )
        tenant_rbac = (
            StaticTenantRbacPolicy({
                'acme': {
                    'alice': ['tenant_admin'],
                    'bob': ['agent_operator'],
                    'carol': ['auditor'],
                },
            })
            if with_tenant_rbac
            else None
        )
        runtime = MultiTenantPlatformRuntime(
            data_dir,
            rbac_policy=tenant_rbac,
            platform_admin_policy=platform_policy,
            require_registered_tenant=require_registered_tenant,
        )
        verifier = HmacSignatureAdapter(InterserviceAuthVerifier(_TEST_SECRET)) if with_hmac else None
        adapter = MultiTenantAsgiAdapter(runtime, signature_verifier=verifier)
        return runtime, adapter

    def test_platform_auth_fail_closed_and_sig_v2_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # 1. Without signature verifier, /v1/platform/* fails closed with 401
            rt_no_sig, app_no_sig = self._make_stack(Path(td) / 'no_sig', with_hmac=False)
            try:
                status, body = _json_req(
                    app_no_sig, 'GET', '/v1/platform/tenants', principal_id='plat-admin', unsigned=True
                )
                self.assertEqual(status, 401)
                self.assertEqual(body['error'], 'platform-signature-required')
            finally:
                rt_no_sig.close()

            # 2. Without platform admin policy, /v1/platform/* fails closed with 403 even with valid Sig v2
            rt_no_pol, app_no_pol = self._make_stack(Path(td) / 'no_pol', with_platform_policy=False)
            try:
                status, body = _json_req(app_no_pol, 'GET', '/v1/platform/tenants', principal_id='plat-admin')
                self.assertEqual(status, 403)
                self.assertEqual(body['error'], 'platform-admin-policy-unconfigured')

                # whoami succeeds with valid Sig v2 and honestly reports configured=False
                w_status, w_body = _json_req(app_no_pol, 'GET', '/v1/platform/whoami', principal_id='plat-admin')
                self.assertEqual(w_status, 200)
                self.assertFalse(w_body['platform_rbac_configured'])
                self.assertEqual(w_body['permissions'], [])
            finally:
                rt_no_pol.close()

            # 3. Sig v1 downgrade rejected on /v1/platform/*
            rt, app = self._make_stack(Path(td) / 'sig_v2')
            try:
                status, body = _json_req(
                    app, 'GET', '/v1/platform/tenants', principal_id='plat-admin', sig_version=1
                )
                self.assertEqual(status, 401)
                self.assertIn('v2', body['error'])

                # Role separation checks
                s_aud_read, _ = _json_req(app, 'GET', '/v1/platform/tenants', principal_id='plat-auditor')
                self.assertEqual(s_aud_read, 200)
                s_aud_write, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants',
                    principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'display_name': 'Acme Corp'},
                )
                self.assertEqual(s_aud_write, 403)

                s_bud_write, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants',
                    principal_id='plat-budget',
                    payload={'tenant_id': 'acme', 'display_name': 'Acme Corp'},
                )
                self.assertEqual(s_bud_write, 403)
            finally:
                rt.close()

    def test_tenant_lifecycle_enforcement_and_cold_restart(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            rt, app = self._make_stack(data_dir, with_tenant_rbac=False)
            try:
                # Create tenant
                st, created = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants',
                    principal_id='plat-admin',
                    payload={
                        'tenant_id': 'acme',
                        'display_name': 'Acme Enterprise',
                        'metadata': {'region': 'us-east', 'plan': 'enterprise', 'labels': {'tier': 'gold'}},
                        'quota': {'max_active_streams': 4},
                    },
                )
                self.assertEqual(st, 201)
                self.assertEqual(created['tenant']['state'], 'active')
                self.assertEqual(created['tenant']['version'], 1)
                self.assertFalse(created['maturity']['formal_contract_gate_passed'])
                self.assertFalse(created['maturity']['production_approved'])

                # Verify control plane uses .db (zero extra .sqlite files)
                cp_db = data_dir / CONTROL_PLANE_DB_DIRNAME / CONTROL_PLANE_DB_FILENAME
                self.assertTrue(cp_db.is_file())
                self.assertEqual(list(data_dir.rglob('*.sqlite')), [])

                # Active tenant can issue grant and create session
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/grants',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'grant_id': 'g1', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 2000},
                )
                self.assertEqual(st, 200)
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/sessions',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'session_id': 's1', 'grant_id': 'g1'},
                )
                self.assertEqual(st, 200)

                # Patch tenant with CAS conflict check
                st, _ = _json_req(
                    app,
                    'PATCH',
                    '/v1/platform/tenants/acme',
                    principal_id='plat-admin',
                    payload={'expected_version': 99, 'display_name': 'Stale'},
                )
                self.assertEqual(st, 409)

                st, patched = _json_req(
                    app,
                    'PATCH',
                    '/v1/platform/tenants/acme',
                    principal_id='plat-admin',
                    payload={'expected_version': 1, 'display_name': 'Acme Corp Updated', 'reason': 'rename'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(patched['tenant']['version'], 2)

                # Suspend tenant
                st, susp = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/suspend',
                    principal_id='plat-lifecycle',
                    payload={'expected_version': 2, 'reason': 'billing-hold'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(susp['tenant']['state'], 'suspended')
                self.assertEqual(susp['tenant']['version'], 3)

                # Suspended tenant blocks writes with 423, allows read/audit
                st, err = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/grants',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'grant_id': 'g2', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 1000},
                )
                self.assertEqual(st, 423)
                self.assertIn('tenant-suspended', err['error'])

                st, _ = _json_req(
                    app, 'GET', '/v1/tenants/acme/agent/grants', principal_id='alice', tenant_id='acme'
                )
                self.assertEqual(st, 200)
                st, _ = _json_req(
                    app, 'GET', '/v1/tenants/acme/agent/audit', principal_id='alice', tenant_id='acme'
                )
                self.assertEqual(st, 200)

                # Resume tenant -> writes work again
                st, resumed = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/resume',
                    principal_id='plat-admin',
                    payload={'expected_version': 3, 'reason': 'payment-cleared'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(resumed['tenant']['state'], 'active')
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/grants',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'grant_id': 'g2', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 1000},
                )
                self.assertEqual(st, 200)

                # Archive tenant (terminal)
                st, arch = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/archive',
                    principal_id='plat-admin',
                    payload={'expected_version': 4, 'reason': 'contract-ended'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(arch['tenant']['state'], 'archived')
                self.assertIsNotNone(arch['tenant']['archived_at'])

                # Archived tenant blocks tenant reads & writes with 410
                st, _ = _json_req(
                    app, 'GET', '/v1/tenants/acme/agent/grants', principal_id='alice', tenant_id='acme'
                )
                self.assertEqual(st, 410)

                # Cannot resume or re-create archived tenant
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/resume',
                    principal_id='plat-admin',
                    payload={'expected_version': 5, 'reason': 'reopen'},
                )
                self.assertEqual(st, 409)
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants',
                    principal_id='plat-admin',
                    payload={'tenant_id': 'acme', 'display_name': 'Acme Recreated'},
                )
                self.assertEqual(st, 409)

                # Platform compliance erasure STILL works on archived tenant!
                st, erased = _json_req(
                    app,
                    'DELETE',
                    '/v1/platform/tenants/acme/sessions/s1',
                    principal_id='plat-admin',
                    payload={'reason': 'gdpr-post-archive-erasure'},
                )
                self.assertEqual(st, 200)
                self.assertIn('tombstone_digest', erased)
                self.assertIn('audit_event_id', erased)

                # Audit chain integrity check
                st, audit = _json_req(app, 'GET', '/v1/platform/audit', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertGreaterEqual(len(audit['items']), 6)
                ok, reason = verify_control_plane_audit_chain(audit['items'])
                self.assertTrue(ok, reason)
            finally:
                rt.close()

            # Cold restart: archived tenant remains archived!
            rt2, app2 = self._make_stack(data_dir, with_tenant_rbac=False)
            try:
                st, got = _json_req(app2, 'GET', '/v1/platform/tenants/acme', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(got['tenant']['state'], 'archived')
                st, _ = _json_req(
                    app2, 'GET', '/v1/tenants/acme/agent/grants', principal_id='alice', tenant_id='acme'
                )
                self.assertEqual(st, 410)
            finally:
                rt2.close()

    def test_dynamic_rbac_cas_anti_lockout_and_revocation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt, app = self._make_stack(Path(td), with_tenant_rbac=True)
            try:
                # Register active tenant
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants',
                    principal_id='plat-admin',
                    payload={'tenant_id': 'acme', 'display_name': 'Acme'},
                )
                self.assertEqual(st, 201)

                # Bob initially has agent_operator from static policy
                st, who = _json_req(app, 'GET', '/v1/tenants/acme/rbac/whoami', principal_id='bob', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertIn('agent:turn:execute', who['permissions'])

                # Anti-lockout: cannot remove last tenant_admin on active tenant
                st, err = _json_req(
                    app,
                    'PUT',
                    '/v1/platform/tenants/acme/rbac/policy',
                    principal_id='plat-admin',
                    payload={'expected_version': 0, 'bindings': {'bob': ['agent_operator']}, 'reason': 'drop-admin'},
                )
                self.assertEqual(st, 409)
                self.assertIn('anti-lockout', err['error'])

                # Replace tenant RBAC policy: keep alice as tenant_admin, revoke bob completely
                st, updated = _json_req(
                    app,
                    'PUT',
                    '/v1/platform/tenants/acme/rbac/policy',
                    principal_id='plat-admin',
                    payload={'expected_version': 0, 'bindings': {'alice': ['tenant_admin']}, 'reason': 'revoke-bob'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(updated['version'], 1)

                # Bob is immediately revoked (no fallback to static!)
                st, who_bob = _json_req(app, 'GET', '/v1/tenants/acme/rbac/whoami', principal_id='bob', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertEqual(who_bob['permissions'], [])
                st, _ = _json_req(app, 'GET', '/v1/tenants/acme/agent/grants', principal_id='bob', tenant_id='acme')
                self.assertEqual(st, 403)

                # Version CAS conflict rejected
                st, _ = _json_req(
                    app,
                    'PUT',
                    '/v1/platform/tenants/acme/rbac/policy',
                    principal_id='plat-admin',
                    payload={'expected_version': 0, 'bindings': {'alice': ['tenant_admin']}, 'reason': 'stale'},
                )
                self.assertEqual(st, 409)

                # Platform scope anti-lockout: cannot remove last platform_admin
                st, err = _json_req(
                    app,
                    'PUT',
                    '/v1/platform/rbac/policy',
                    principal_id='plat-admin',
                    payload={'expected_version': 0, 'bindings': {'plat-auditor': ['platform_auditor']}, 'reason': 'oops'},
                )
                self.assertEqual(st, 409)
                self.assertIn('last-platform-admin', err['error'])

                # Adding a second platform admin works
                st, plat_pol = _json_req(
                    app,
                    'PUT',
                    '/v1/platform/rbac/policy',
                    principal_id='plat-admin',
                    payload={
                        'expected_version': 0,
                        'bindings': {
                            'plat-admin': ['platform_admin'],
                            'plat-admin-2': ['platform_admin'],
                        },
                        'reason': 'add-backup-admin',
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(plat_pol['version'], 1)

                # New admin can immediately read platform health
                st, health = _json_req(app, 'GET', '/v1/platform/health', principal_id='plat-admin-2')
                self.assertEqual(st, 200)
                self.assertEqual(health['registered_tenants']['active'], 1)
            finally:
                rt.close()

    def test_budget_recovery_freeze_and_unresolved_reconcile(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt, app = self._make_stack(Path(td))
            try:
                # Issue grant & create an unresolved budget reservation
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/grants',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'grant_id': 'g-rec', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 500},
                )
                self.assertEqual(st, 200)

                with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                    runner._store.reserve_budget_tokens(
                        turn_id='turn-stuck-1',
                        grant_id='g-rec',
                        tenant_id='acme',
                        execution_id='exec-stuck-1',
                        reserved_tokens=200,
                        budget_limit=500,
                        owner_epoch=3,
                    )
                    runner._store.transition_reservation_state(
                        turn_id='turn-stuck-1',
                        grant_id='g-rec',
                        tenant_id='acme',
                        target_state='unresolved',
                        execution_id='exec-stuck-1',
                        reason='eof-before-done',
                    )
                    runner._store.set_grant_budget_frozen(grant_id='g-rec', tenant_id='acme', frozen=True)

                # Budget operator lists unresolved reservations
                st, listed = _json_req(
                    app,
                    'GET',
                    '/v1/platform/tenants/acme/budget/reservations?state=unresolved&grant_id=g-rec',
                    principal_id='plat-budget',
                )
                self.assertEqual(st, 200)
                self.assertEqual(len(listed['items']), 1)
                self.assertEqual(listed['items'][0]['turn_id'], 'turn-stuck-1')

                # Wrong owner_epoch rejected with 409
                base_reconcile = {
                    'grant_id': 'g-rec',
                    'work_order_id': 'wo-1',
                    'provider_id': 'veronica-stub-llm',
                    'model': 'gpt-4o-mini',
                    'prompt_tokens': 40,
                    'completion_tokens': 20,
                    'total_tokens': 60,
                    'response_digest': 'sha256:' + 'a' * 64,
                    'entry_digest': 'sha256:' + 'b' * 64,
                    'execution_id': 'exec-stuck-1',
                    'owner_epoch': 99,
                    'reason': 'provider-receipt-verified',
                }
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/budget/reservations/turn-stuck-1/reconcile',
                    principal_id='plat-budget',
                    payload=base_reconcile,
                )
                self.assertEqual(st, 409)

                # Valid reconcile succeeds & is idempotent on repeat
                valid_reconcile = {**base_reconcile, 'owner_epoch': 3}
                st, settled = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/budget/reservations/turn-stuck-1/reconcile',
                    principal_id='plat-budget',
                    payload=valid_reconcile,
                )
                self.assertEqual(st, 200)
                self.assertEqual(settled['turn_id'], 'turn-stuck-1')

                st_idem, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/budget/reservations/turn-stuck-1/reconcile',
                    principal_id='plat-budget',
                    payload=valid_reconcile,
                )
                self.assertEqual(st_idem, 200)

                # Unfreeze grant
                st, unfrozen = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants/acme/budget/grants/g-rec/freeze',
                    principal_id='plat-budget',
                    payload={'frozen': False, 'reason': 'reconciled-all-unresolved'},
                )
                self.assertEqual(st, 200)
                self.assertFalse(unfrozen['budget_frozen'])

                # Verify zero unresolved reservations remain
                st, listed_after = _json_req(
                    app,
                    'GET',
                    '/v1/platform/tenants/acme/budget/reservations?state=unresolved',
                    principal_id='plat-budget',
                )
                self.assertEqual(st, 200)
                self.assertEqual(listed_after['items'], [])
            finally:
                rt.close()

    def test_symlink_rejected_and_openapi_honesty_flags(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            real_target = root / 'outside.db'
            real_target.write_bytes(b'')
            cp_dir = root / CONTROL_PLANE_DB_DIRNAME
            cp_dir.mkdir()
            (cp_dir / CONTROL_PLANE_DB_FILENAME).symlink_to(real_target)
            with self.assertRaises(ValueError):
                SqliteControlPlaneStore(root)

            # Symlink platform admin policy file rejected
            real_pol = root / 'real_plat.json'
            real_pol.write_text(
                json.dumps({'format': 'veronica-platform-admin-policy-v1', 'principals': {'p1': ['platform_admin']}}),
                encoding='utf-8',
            )
            link_pol = root / 'link_plat.json'
            link_pol.symlink_to(real_pol)
            with self.assertRaises(ValueError):
                load_platform_admin_policy_file(link_pol)

        schema = build_openapi_schema()
        self.assertIn('/v1/platform/tenants', schema['paths'])
        self.assertIn('/v1/platform/rbac/policy', schema['paths'])
        self.assertIn('/v1/platform/tenants/{tenant_id}/budget/reservations/{turn_id}/reconcile', schema['paths'])
        self.assertFalse(schema['x-veronica-maturity']['formal_contract_gate_passed'])
        self.assertFalse(schema['x-veronica-maturity']['production_approved'])
        self.assertEqual(schema['x-veronica-maturity']['r36_49_formal_status'], 'not_executed')

    def test_require_registered_tenant_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt, app = self._make_stack(Path(td), require_registered_tenant=True)
            try:
                st, err = _json_req(
                    app, 'GET', '/v1/tenants/ghost/agent/grants', principal_id='alice', tenant_id='ghost'
                )
                self.assertEqual(st, 404)
                self.assertIn('tenant-not-registered', err['error'])

                st_create, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/tenants',
                    principal_id='plat-admin',
                    payload={'tenant_id': 'ghost', 'display_name': 'Ghost Tenant'},
                )
                self.assertEqual(st_create, 201)

                st_ok, _ = _json_req(
                    app, 'GET', '/v1/tenants/ghost/agent/grants', principal_id='alice', tenant_id='ghost'
                )
                self.assertEqual(st_ok, 200)
            finally:
                rt.close()

    def test_asgi_call_patch_put_self_demotion_dangling_symlink_and_ws_suspend(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 1. Dangling symlink rejected (target file does NOT exist yet)
            dang_root = root / 'dangling'
            (dang_root / CONTROL_PLANE_DB_DIRNAME).mkdir(parents=True)
            (dang_root / CONTROL_PLANE_DB_DIRNAME / CONTROL_PLANE_DB_FILENAME).symlink_to(
                root / 'nonexistent_outside.db'
            )
            with self.assertRaises(ValueError):
                SqliteControlPlaneStore(dang_root)

            # 2. Real async ASGI __call__ reads PATCH and PUT request bodies cleanly
            rt, app = self._make_stack(root / 'asgi_live', with_tenant_rbac=False)
            try:
                async def _asgi_req(method: str, path: str, payload: dict | None, *, principal_id: str, tenant_id: str | None = None):
                    raw = json.dumps(payload, sort_keys=True).encode('utf-8') if payload is not None else b''
                    hdrs = _sign_v2(method, path, raw, principal_id=principal_id, tenant_id=tenant_id)
                    scope = {
                        'type': 'http',
                        'method': method,
                        'path': path,
                        'query_string': b'',
                        'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in hdrs],
                    }
                    sent_body = False
                    out_status = 0
                    chunks: list[bytes] = []

                    async def _recv():
                        nonlocal sent_body
                        if not sent_body:
                            sent_body = True
                            return {'type': 'http.request', 'body': raw, 'more_body': False}
                        return {'type': 'http.disconnect'}

                    async def _send(ev):
                        nonlocal out_status
                        if ev['type'] == 'http.response.start':
                            out_status = int(ev['status'])
                        elif ev['type'] == 'http.response.body':
                            chunks.append(ev.get('body', b''))

                    await app(scope, _recv, _send)
                    return out_status, json.loads(b''.join(chunks).decode('utf-8'))

                st, _ = asyncio.run(
                    _asgi_req('POST', '/v1/platform/tenants', {'tenant_id': 'acme', 'display_name': 'Acme'}, principal_id='plat-admin')
                )
                self.assertEqual(st, 201)

                # Real ASGI PATCH with body
                st, patched = asyncio.run(
                    _asgi_req(
                        'PATCH',
                        '/v1/platform/tenants/acme',
                        {'expected_version': 1, 'display_name': 'Acme ASGI Patched', 'reason': 'asgi-patch'},
                        principal_id='plat-admin',
                    )
                )
                self.assertEqual(st, 200)
                self.assertEqual(patched['tenant']['version'], 2)

                # Sole platform_admin self-demotion to brand-new unverified admin is blocked (409)
                st, err = asyncio.run(
                    _asgi_req(
                        'PUT',
                        '/v1/platform/rbac/policy',
                        {'expected_version': 0, 'bindings': {'typo-new-admin': ['platform_admin']}, 'reason': 'typo'},
                        principal_id='plat-admin',
                    )
                )
                self.assertEqual(st, 409)
                self.assertIn('self-demotion', err['error'])

                # Real ASGI PUT adding a second platform admin succeeds
                st, put_doc = asyncio.run(
                    _asgi_req(
                        'PUT',
                        '/v1/platform/rbac/policy',
                        {
                            'expected_version': 0,
                            'bindings': {'plat-admin': ['platform_admin'], 'plat-admin-2': ['platform_admin']},
                            'reason': 'asgi-put',
                        },
                        principal_id='plat-admin',
                    )
                )
                self.assertEqual(st, 200)
                self.assertEqual(put_doc['version'], 1)

                # Suspend tenant -> tenant DELETE session blocked (423) AND WebSocket upgrade rejected (1008)
                st, _ = asyncio.run(
                    _asgi_req(
                        'POST',
                        '/v1/platform/tenants/acme/suspend',
                        {'expected_version': 2, 'reason': 'freeze'},
                        principal_id='plat-admin',
                    )
                )
                self.assertEqual(st, 200)

                st, _ = asyncio.run(
                    _asgi_req(
                        'DELETE',
                        '/v1/tenants/acme/agent/sessions/s1',
                        {'reason': 'self-erase-while-suspended'},
                        principal_id='alice',
                        tenant_id='acme',
                    )
                )
                self.assertEqual(st, 423)

                async def _try_ws_upgrade() -> list[dict]:
                    ws_path = '/v1/tenants/acme/agent/ws'
                    hdrs = _sign_v2('GET', ws_path, b'', principal_id='alice', tenant_id='acme')
                    scope = {
                        'type': 'websocket',
                        'path': ws_path,
                        'query_string': b'',
                        'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in hdrs],
                    }
                    events: list[dict] = []

                    async def _recv():
                        return {'type': 'websocket.connect'}

                    async def _send(ev):
                        events.append(ev)

                    await app(scope, _recv, _send)
                    return events

                ws_events = asyncio.run(_try_ws_upgrade())
                self.assertEqual(ws_events[0]['type'], 'websocket.close')
                self.assertEqual(ws_events[0]['code'], 1008)
                self.assertIn('tenant-suspended', ws_events[0]['reason'])
            finally:
                rt.close()

    def test_postgres_control_plane_store_live_parity(self) -> None:
        dsn = os.environ.get('VERONICA_TEST_POSTGRES_DSN', '').strip()
        if not dsn:
            self.skipTest('VERONICA_TEST_POSTGRES_DSN not configured')
        store = PostgresControlPlaneStore(dsn)
        tid = f'pg-cp-{os.getpid()}'
        try:
            created = store.create_tenant(
                tenant_id=tid,
                display_name='PG Parity Tenant',
                actor='plat-admin',
                request_digest=canonical_digest({'tid': tid}),
            )
            self.assertEqual(created['state'], 'active')
            with self.assertRaises(ControlPlaneConflictError):
                store.create_tenant(
                    tenant_id=tid,
                    display_name='Duplicate',
                    actor='plat-admin',
                    request_digest=canonical_digest({'tid': tid}),
                )
            susp = store.transition_tenant(
                tenant_id=tid,
                expected_version=1,
                target_state='suspended',
                actor='plat-admin',
                reason='pg-parity-test',
                request_digest=canonical_digest({'s': 'suspended'}),
            )
            self.assertEqual(susp['state'], 'suspended')
            pol = store.put_rbac_policy(
                scope='tenant',
                tenant_id=tid,
                expected_version=0,
                bindings={'alice': ['tenant_admin']},
                actor='plat-admin',
                reason='pg-rbac',
                request_digest=canonical_digest({'rbac': 1}),
            )
            self.assertEqual(pol['version'], 1)
            audit = store.list_audit_events(tenant_id=tid, limit=50)
            self.assertGreaterEqual(len(audit['items']), 3)
        finally:
            store.close()

    def test_model_provider_registry_routing_probe_and_policy_version(self) -> None:
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import threading

        seen_auth: list[str] = []

        class _MockOpenAi(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                if self.path.endswith('/models'):
                    seen_auth.append(self.headers.get('Authorization', ''))
                    body = json.dumps({'object': 'list', 'data': [{'id': 'deepseek-chat'}, {'id': 'deepseek-reasoner'}]}).encode('utf-8')
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.end_headers()

            def do_POST(self):
                if self.path.endswith('/chat/completions'):
                    length = int(self.headers.get('Content-Length', '0'))
                    req_doc = json.loads(self.rfile.read(length).decode('utf-8'))
                    seen_auth.append(self.headers.get('Authorization', ''))
                    resp_doc = {
                        'id': 'chatcmpl-mock-1',
                        'object': 'chat.completion',
                        'model': req_doc.get('model', 'deepseek-chat'),
                        'choices': [{
                            'index': 0,
                            'message': {'role': 'assistant', 'content': 'Routed via dynamic provider!'},
                            'finish_reason': 'stop',
                        }],
                        'usage': {'prompt_tokens': 12, 'completion_tokens': 6, 'total_tokens': 18},
                    }
                    body = json.dumps(resp_doc).encode('utf-8')
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.end_headers()

        srv = HTTPServer(('127.0.0.1', 0), _MockOpenAi)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        env_key = 'VERONICA_LLM_KEY_MOCK_ROUTING'
        os.environ.pop(env_key, None)

        with tempfile.TemporaryDirectory() as td:
            rt, app = self._make_stack(Path(td), with_tenant_rbac=True)
            try:
                # Cleartext non-loopback rejected (400)
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'bad-http',
                        'display_name': 'Bad HTTP',
                        'provider_kind': 'openai_compat',
                        'base_url': 'http://api.example.com/v1',
                        'models': ['gpt-4o'],
                    },
                )
                self.assertEqual(st, 400)

                # IMDS link-local IP rejected (400)
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'bad-imds',
                        'display_name': 'Bad IMDS',
                        'provider_kind': 'openai_compat',
                        'base_url': 'https://169.254.169.254/v1',
                        'models': ['gpt-4o'],
                    },
                )
                self.assertEqual(st, 400)

                # Plaintext secret rejected as api_key_env_var (400)
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'bad-key',
                        'display_name': 'Bad Key',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{port}/v1',
                        'api_key_env_var': 'sk-live-secret-plaintext',
                        'models': ['deepseek-*'],
                    },
                )
                self.assertEqual(st, 400)

                # Internal/cloud secret env vars blocked from exfiltration (400)
                for forbidden_var in ('VERONICA_INTERSERVICE_SECRET', 'AWS_SECRET_ACCESS_KEY'):
                    st, _ = _json_req(
                        app,
                        'POST',
                        '/v1/platform/providers',
                        principal_id='plat-admin',
                        payload={
                            'provider_id': 'bad-exfil',
                            'display_name': 'Bad Exfil',
                            'provider_kind': 'openai_compat',
                            'base_url': f'http://127.0.0.1:{port}/v1',
                            'api_key_env_var': forbidden_var,
                            'models': ['deepseek-*'],
                        },
                    )
                    self.assertEqual(st, 400)

                # Unknown plaintext api_key field rejected fail-closed (400)
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'bad-raw-field',
                        'display_name': 'Bad Raw Field',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{port}/v1',
                        'api_key': 'sk-must-never-be-accepted',
                        'models': ['deepseek-*'],
                    },
                )
                self.assertEqual(st, 400)

                # Keyless local Ollama/vLLM provider (empty api_key_env_var) works for probe & live turn
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'ollama-local',
                        'display_name': 'Ollama Local',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{port}/v1',
                        'api_key_env_var': '',
                        'models': ['llama3-*'],
                    },
                )
                self.assertEqual(st, 201)
                st, pr_keyless = _json_req(
                    app, 'POST', '/v1/platform/providers/ollama-local/health', principal_id='plat-auditor', payload={}
                )
                self.assertEqual(st, 200)
                self.assertTrue(pr_keyless['probe']['reachable'])
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/grants',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'grant_id': 'g-ollama', 'allowed_models': ['llama3-8b'], 'budget_token_limit': 500},
                )
                self.assertEqual(st, 200)
                st, turn_keyless = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/turns',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={
                        'grant_id': 'g-ollama',
                        'work_order_id': 'wo-ollama',
                        'model': 'llama3-8b',
                        'messages': [{'role': 'user', 'content': 'ping local'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(turn_keyless['response']['provider_id'], 'ollama-local')
                self.assertIn('', seen_auth)

                # Register valid global provider pointing to local loopback mock OpenAI
                st, created = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'deepseek-mock',
                        'display_name': 'DeepSeek Mock',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{port}/v1',
                        'api_key_env_var': env_key,
                        'models': ['deepseek-*'],
                    },
                )
                self.assertEqual(st, 201)
                self.assertFalse(created['provider']['api_key_configured'])

                # Probe fails cleanly while env var is unset
                st, pr_miss = _json_req(
                    app, 'POST', '/v1/platform/providers/deepseek-mock/health', principal_id='plat-auditor', payload={}
                )
                self.assertEqual(st, 200)
                self.assertFalse(pr_miss['probe']['reachable'])
                self.assertEqual(pr_miss['probe']['error'], 'api-key-env-missing')

                # Set env var -> probe succeeds + live turn routes through provider!
                os.environ[env_key] = 'test-bearer-secret-999'
                st, pr_ok = _json_req(
                    app, 'POST', '/v1/platform/providers/deepseek-mock/health', principal_id='plat-auditor', payload={}
                )
                self.assertEqual(st, 200)
                self.assertTrue(pr_ok['probe']['reachable'])
                self.assertEqual(pr_ok['probe']['model_count'], 2)

                # Issue grant & execute turn -> dynamically routed to deepseek-mock
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/grants',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={'grant_id': 'g-route', 'allowed_models': ['deepseek-chat'], 'budget_token_limit': 500},
                )
                self.assertEqual(st, 200)

                st, turn = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/turns',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={
                        'grant_id': 'g-route',
                        'work_order_id': 'wo-route',
                        'model': 'deepseek-chat',
                        'messages': [{'role': 'user', 'content': 'ping'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(turn['response']['provider_id'], 'deepseek-mock')
                self.assertIn('Routed via dynamic provider!', turn['response']['content'])
                self.assertIn('Bearer test-bearer-secret-999', seen_auth)

                # Tenant-scoped override provider wins over global
                st, _ = _json_req(
                    app,
                    'POST',
                    '/v1/platform/providers',
                    principal_id='plat-admin',
                    payload={
                        'provider_id': 'acme-stub-override',
                        'display_name': 'Acme Override',
                        'provider_kind': 'stub',
                        'models': ['deepseek-chat'],
                        'tenant_scope': 'acme',
                    },
                )
                self.assertEqual(st, 201)

                st, turn2 = _json_req(
                    app,
                    'POST',
                    '/v1/tenants/acme/agent/turns',
                    principal_id='alice',
                    tenant_id='acme',
                    payload={
                        'grant_id': 'g-route',
                        'work_order_id': 'wo-route-2',
                        'model': 'deepseek-chat',
                        'messages': [{'role': 'user', 'content': 'ping2'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(turn2['response']['provider_id'], 'acme-stub-override')

                # PATCH CAS + DELETE provider
                st, _ = _json_req(
                    app,
                    'PATCH',
                    '/v1/platform/providers/deepseek-mock',
                    principal_id='plat-admin',
                    payload={'expected_version': 99, 'enabled': False},
                )
                self.assertEqual(st, 409)

                st, upd = _json_req(
                    app,
                    'PATCH',
                    '/v1/platform/providers/deepseek-mock',
                    principal_id='plat-admin',
                    payload={'expected_version': 1, 'enabled': False, 'reason': 'maintenance'},
                )
                self.assertEqual(st, 200)
                self.assertFalse(upd['provider']['enabled'])

                st, deleted = _json_req(
                    app,
                    'DELETE',
                    '/v1/platform/providers/deepseek-mock',
                    principal_id='plat-admin',
                    payload={'expected_version': 2, 'reason': 'decommission'},
                )
                self.assertEqual(st, 200)
                self.assertTrue(deleted['deleted'])

                # RBAC whoami exposes policy_version and increments on PUT
                st, w0 = _json_req(app, 'GET', '/v1/tenants/acme/rbac/whoami', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertEqual(w0['policy_version'], 0)
                st, _ = _json_req(
                    app,
                    'PUT',
                    '/v1/platform/tenants/acme/rbac/policy',
                    principal_id='plat-admin',
                    payload={'expected_version': 0, 'bindings': {'alice': ['tenant_admin']}, 'reason': 'ver-bump'},
                )
                self.assertEqual(st, 200)
                st, w1 = _json_req(app, 'GET', '/v1/tenants/acme/rbac/whoami', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertEqual(w1['policy_version'], 1)
            finally:
                os.environ.pop(env_key, None)
                rt.close()
                srv.shutdown()
                srv.server_close()

    def test_extensible_model_roles_offerings_deterministic_routing_and_guardrails(self) -> None:
        from veronica.adapters.control_plane_boundary import (
            ControlPlaneStorePort,
            PostgresControlPlaneStore,
            SqliteControlPlaneStore,
            verify_control_plane_audit_chain,
        )

        # Verify both SQLite and PostgreSQL adapters expose full ControlPlaneStorePort methods.
        for meth in (
            'create_model_role', 'get_model_role', 'list_model_roles', 'update_model_role', 'delete_model_role',
            'create_model_offering', 'get_model_offering', 'list_model_offerings', 'update_model_offering',
            'delete_model_offering', 'resolve_model_offering',
        ):
            self.assertTrue(hasattr(SqliteControlPlaneStore, meth), msg=f'Sqlite missing {meth}')
            self.assertTrue(hasattr(PostgresControlPlaneStore, meth), msg=f'Postgres missing {meth}')

        with tempfile.TemporaryDirectory() as tmp:
            rt, app = self._make_stack(Path(tmp), with_tenant_rbac=True)
            try:

                # 1. GET /v1/platform/model-roles returns the 6 built-in roles even before any writes.
                st, roles_doc = _json_req(app, 'GET', '/v1/platform/model-roles', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                builtin_ids = {r['role_id'] for r in roles_doc['items']}
                self.assertEqual(
                    builtin_ids,
                    {
                        'text_chat', 'vision_understand', 'image_generation',
                        'judge_arbiter', 'video_generation', 'realtime_interactive',
                    },
                )

                # 2. Auditor cannot mutate model roles (403); admin can register custom extensible role.
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/model-roles', principal_id='plat-auditor',
                    payload={
                        'role_id': 'spatial_3d_gen',
                        'display_name': '3D Mesh Generation',
                        'default_input_modalities': ['text', 'image'],
                        'default_output_modalities': ['artifact:3d_mesh'],
                        'allowed_completion_modes': ['async_job'],
                        'default_usage_dimension': 'mesh_units',
                        'default_allow_tool_calls': False,
                    },
                )
                self.assertEqual(st, 403)

                st, custom_role = _json_req(
                    app, 'POST', '/v1/platform/model-roles', principal_id='plat-admin',
                    payload={
                        'role_id': 'spatial_3d_gen',
                        'display_name': '3D Mesh Generation',
                        'description': 'Extensible custom role for 3D scene/mesh synthesis.',
                        'default_input_modalities': ['text', 'image'],
                        'default_output_modalities': ['artifact:3d_mesh'],
                        'allowed_completion_modes': ['async_job', 'sync'],
                        'default_usage_dimension': 'mesh_units',
                        'default_allow_tool_calls': False,
                        'require_structured_output': False,
                    },
                )
                self.assertEqual(st, 201)
                self.assertFalse(custom_role['role']['builtin'])
                self.assertEqual(custom_role['role']['default_usage_dimension'], 'mesh_units')

                # Built-in role cannot be deleted (409).
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/model-roles/judge_arbiter', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'try-delete-builtin'},
                )
                self.assertEqual(st, 409)

                # 3. Register two stub providers (global + tenant-scoped) and offerings.
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/providers', principal_id='plat-admin',
                    payload={
                        'provider_id': 'stub-global',
                        'display_name': 'Global Stub Provider',
                        'provider_kind': 'stub',
                        'models': ['gpt-4o-mini', 'deepseek-chat', 'jev-arbiter-v1', 'mesh-pro-v1'],
                    },
                )
                self.assertEqual(st, 201)

                st, _ = _json_req(
                    app, 'POST', '/v1/platform/providers', principal_id='plat-admin',
                    payload={
                        'provider_id': 'stub-acme',
                        'display_name': 'Acme Dedicated Stub',
                        'provider_kind': 'stub',
                        'models': ['acme-chat-v1'],
                        'tenant_scope': 'acme',
                    },
                )
                self.assertEqual(st, 201)

                # Offering referencing unknown role fails closed (404).
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin',
                    payload={
                        'offering_id': 'off-bad-role',
                        'provider_id': 'stub-global',
                        'model_id': 'm-bad',
                        'display_name': 'Bad Role Model',
                        'model_role': 'nonexistent_role',
                    },
                )
                self.assertEqual(st, 404)

                # Create offerings across roles, priorities, and tenant scopes.
                for off_payload in (
                    {
                        'offering_id': 'off-chat-primary',
                        'provider_id': 'stub-global',
                        'model_id': 'gpt-4o-mini',
                        'display_name': 'GPT-4o Mini Primary',
                        'model_role': 'text_chat',
                        'priority': 10,
                    },
                    {
                        'offering_id': 'off-chat-fallback',
                        'provider_id': 'stub-global',
                        'model_id': 'deepseek-chat',
                        'display_name': 'DeepSeek Fallback',
                        'model_role': 'text_chat',
                        'priority': 20,
                    },
                    {
                        'offering_id': 'off-chat-acme',
                        'provider_id': 'stub-acme',
                        'model_id': 'acme-chat-v1',
                        'display_name': 'Acme Private Chat',
                        'model_role': 'text_chat',
                        'tenant_scope': 'acme',
                        'priority': 50,
                    },
                    {
                        'offering_id': 'off-jev-arbiter',
                        'provider_id': 'stub-global',
                        'model_id': 'jev-arbiter-v1',
                        'display_name': 'JEV Arbiter',
                        'model_role': 'judge_arbiter',
                        'priority': 10,
                    },
                    {
                        'offering_id': 'off-spatial-3d',
                        'provider_id': 'stub-global',
                        'model_id': 'mesh-pro-v1',
                        'display_name': 'Mesh Pro 3D',
                        'model_role': 'spatial_3d_gen',
                        'completion_mode': 'async_job',
                        'priority': 15,
                    },
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off_payload)
                    self.assertEqual(st, 201, msg=f'failed creating {off_payload["offering_id"]}')

                # 4. Deterministic resolve: tenant-scoped beats global even with higher priority integer; fallbacks ordered.
                st, r_acme = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'text_chat'},
                )
                self.assertEqual(st, 200)
                self.assertTrue(r_acme['resolution']['matched'])
                self.assertEqual(r_acme['resolution']['selected']['offering_id'], 'off-chat-acme')
                self.assertEqual(
                    [fb['offering']['offering_id'] for fb in r_acme['resolution']['fallbacks']],
                    ['off-chat-primary', 'off-chat-fallback'],
                )

                # Other tenant sees global priority ordering (10 before 20) and never sees acme-scoped offering.
                st, r_beta = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'beta', 'model_role': 'text_chat'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(r_beta['resolution']['selected']['offering_id'], 'off-chat-primary')
                self.assertEqual(
                    [fb['offering']['offering_id'] for fb in r_beta['resolution']['fallbacks']],
                    ['off-chat-fallback'],
                )

                # Custom extensible role resolves cleanly!
                st, r_3d = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={
                        'tenant_id': 'acme',
                        'model_role': 'spatial_3d_gen',
                        'required_output_modalities': ['artifact:3d_mesh'],
                    },
                )
                self.assertEqual(st, 200)
                self.assertTrue(r_3d['resolution']['matched'])
                self.assertEqual(r_3d['resolution']['selected']['model_id'], 'mesh-pro-v1')
                self.assertFalse(r_3d['resolution']['effective_guardrails']['allow_tool_calls'])

                # Explicit cross-role mismatch fails closed!
                st, r_mismatch = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={
                        'tenant_id': 'acme',
                        'model_role': 'vision_understand',
                        'explicit_model': 'gpt-4o-mini',
                    },
                )
                self.assertEqual(st, 200)
                self.assertFalse(r_mismatch['resolution']['matched'])
                self.assertIn('model-role-mismatch', r_mismatch['resolution']['reason'])

                # 5. Runtime integration: issue BP03 grant restricting allowed_models to ['deepseek-chat', 'jev-arbiter-v1'].
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/grants',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-role-test',
                        'allowed_models': ['deepseek-chat', 'jev-arbiter-v1'],
                        'budget_token_limit': 5000,
                        'max_tokens_per_call': 256,
                    },
                )
                self.assertEqual(st, 200)

                # Role-based Agent turn skips disallowed acme-chat-v1 & gpt-4o-mini and selects grant-permitted deepseek-chat!
                st, turn_role = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-role-test',
                        'work_order_id': 'wo-role-1',
                        'model_role': 'text_chat',
                        'messages': [{'role': 'user', 'content': 'hello by role'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(turn_role['response']['model'], 'deepseek-chat')
                self.assertEqual(turn_role['model_resolution']['offering_id'], 'off-chat-fallback')

                # Cross-role explicit model fails closed at runtime!
                st, err_cross = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-role-test',
                        'work_order_id': 'wo-role-2',
                        'model': 'deepseek-chat',
                        'model_role': 'judge_arbiter',
                        'messages': [{'role': 'user', 'content': 'wrong role'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-role-mismatch', err_cross['error'])

                # judge_arbiter rejects tool calls BOTH when invoked via model_role AND when invoked via explicit model!
                st, err_j1 = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/tool-turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-role-test',
                        'work_order_id': 'wo-role-3',
                        'model_role': 'judge_arbiter',
                        'messages': [{'role': 'user', 'content': 'judge with tools'}],
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-role-forbids-tool-calls', err_j1['error'])

                st, err_j2 = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/tool-turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-role-test',
                        'work_order_id': 'wo-role-4',
                        'model': 'jev-arbiter-v1',
                        'messages': [{'role': 'user', 'content': 'judge explicit model with tools'}],
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-role-forbids-tool-calls', err_j2['error'])

                # OpenAI Chat Completions supports model_role resolution.
                st, oai_doc = _json_req(
                    app, 'POST', '/v1/tenants/acme/openai/v1/chat/completions',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-role-test',
                        'model_role': 'judge_arbiter',
                        'messages': [{'role': 'user', 'content': 'score compliance'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(oai_doc['model'], 'jev-arbiter-v1')

                # 6. Referential integrity: cannot delete provider or custom role while referenced by offering (409).
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/model-roles/spatial_3d_gen', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'still-referenced'},
                )
                self.assertEqual(st, 409)

                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/providers/stub-acme', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'still-referenced'},
                )
                self.assertEqual(st, 409)

                # Delete offering -> now custom role delete succeeds.
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/model-offerings/off-spatial-3d', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'retire-3d'},
                )
                self.assertEqual(st, 200)
                st, del_role = _json_req(
                    app, 'DELETE', '/v1/platform/model-roles/spatial_3d_gen', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'retire-custom-role'},
                )
                self.assertEqual(st, 200)
                self.assertTrue(del_role['deleted'])

                # 7. Audit chain integrity holds across all role/offering mutations.
                st, audit_doc = _json_req(app, 'GET', '/v1/platform/audit?limit=100', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                ok_chain, err_chain = verify_control_plane_audit_chain(audit_doc['items'])
                self.assertTrue(ok_chain, msg=f'audit chain broken: {err_chain}')
                actions = {ev['action'] for ev in audit_doc['items']}
                self.assertTrue({'model_role.create', 'model_role.delete', 'model_offering.create', 'model_offering.delete'}.issubset(actions))
            finally:
                rt.close()

    def test_pinned_route_fail_closed_surface_responses_fallback_and_storage_invariants(self) -> None:
        """Adversarial regressions for P0-1..P0-4, P1-5..P1-6, P2-8..P2-9, and active fallback failover."""
        import socket

        # Grab a guaranteed-closed ephemeral loopback port for unreachable primary failover test.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            closed_port = s.getsockname()[1]

        with tempfile.TemporaryDirectory() as tmp:
            rt, app = self._make_stack(Path(tmp), with_tenant_rbac=True)
            try:
                # 1. Providers: two stubs serving the SAME model_id + one tenant-scoped + one unreachable primary.
                for prov in (
                    {
                        'provider_id': 'stub-prov-a',
                        'display_name': 'Stub Provider A',
                        'provider_kind': 'stub',
                        'models': ['shared-model', 'locked-judge', 'vid-1', 'img-1'],
                    },
                    {
                        'provider_id': 'stub-prov-b',
                        'display_name': 'Stub Provider B',
                        'provider_kind': 'stub',
                        'models': ['shared-model', 'failover-model'],
                    },
                    {
                        'provider_id': 'tenant-b-only',
                        'display_name': 'Tenant B Private Provider',
                        'provider_kind': 'stub',
                        'models': ['private-b'],
                        'tenant_scope': 'beta',
                    },
                    {
                        'provider_id': 'http-down-primary',
                        'display_name': 'Unreachable Primary HTTP',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{closed_port}/v1',
                        'models': ['failover-model'],
                        'timeout_seconds': 1.0,
                    },
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/providers', principal_id='plat-admin', payload=prov)
                    self.assertEqual(st, 201, msg=f'create provider failed: {prov["provider_id"]}')

                # 2. Cross-tenant provider/offering binding must fail closed (400).
                st, err_scope = _json_req(
                    app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin',
                    payload={
                        'offering_id': 'off-cross-tenant',
                        'provider_id': 'tenant-b-only',
                        'model_id': 'private-b',
                        'display_name': 'Illegal Global on Beta Provider',
                        'model_role': 'text_chat',
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('tenant-scope-mismatch', err_scope['error'])

                # 3. Register offerings: same model_id across two providers/roles, media offerings, disabled offering, failover pair.
                for off in (
                    {
                        'offering_id': 'off-shared-judge-a',
                        'provider_id': 'stub-prov-a',
                        'model_id': 'shared-model',
                        'display_name': 'Shared Judge on A',
                        'model_role': 'judge_arbiter',
                        'priority': 5,
                    },
                    {
                        'offering_id': 'off-shared-chat-b',
                        'provider_id': 'stub-prov-b',
                        'model_id': 'shared-model',
                        'display_name': 'Shared Chat on B',
                        'model_role': 'text_chat',
                        'priority': 20,
                    },
                    {
                        'offering_id': 'off-locked-judge',
                        'provider_id': 'stub-prov-a',
                        'model_id': 'locked-judge',
                        'display_name': 'Disabled Judge',
                        'model_role': 'judge_arbiter',
                        'enabled': False,
                        'priority': 10,
                    },
                    {
                        'offering_id': 'off-video-gen',
                        'provider_id': 'stub-prov-a',
                        'model_id': 'vid-1',
                        'display_name': 'Video Gen Async',
                        'model_role': 'video_generation',
                        'priority': 10,
                    },
                    {
                        'offering_id': 'off-image-gen',
                        'provider_id': 'stub-prov-a',
                        'model_id': 'img-1',
                        'display_name': 'Image Gen Sync',
                        'model_role': 'image_generation',
                        'completion_mode': 'sync',
                        'priority': 10,
                    },
                    {
                        'offering_id': 'off-failover-primary',
                        'provider_id': 'http-down-primary',
                        'model_id': 'failover-model',
                        'display_name': 'Down Primary',
                        'model_role': 'text_chat',
                        'priority': 0,
                    },
                    {
                        'offering_id': 'off-failover-backup',
                        'provider_id': 'stub-prov-b',
                        'model_id': 'failover-model',
                        'display_name': 'Healthy Fallback',
                        'model_role': 'text_chat',
                        'priority': 10,
                    },
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off)
                    self.assertEqual(st, 201, msg=f'create offering failed: {off["offering_id"]}')

                # 4. Updating role to remove an in-use completion_mode must fail closed (409).
                st, err_mode = _json_req(
                    app, 'PATCH', '/v1/platform/model-roles/image_generation', principal_id='plat-admin',
                    payload={'expected_version': 1, 'allowed_completion_modes': ['async_job'], 'reason': 'drop-sync'},
                )
                self.assertEqual(st, 409)
                self.assertIn('completion-mode-in-use', err_mode['error'])

                # Unknown fields on DELETE rejected (400).
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/model-offerings/off-video-gen', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'x', 'unexpected': True},
                )
                self.assertEqual(st, 400)

                # Grant capability entitlement for echo_governed_module before tenant admission (strict default-deny).
                st, _ = _json_req(
                    app, 'PUT', '/v1/platform/tenants/acme/capabilities/entitlements',
                    principal_id='plat-admin',
                    payload={
                        'expected_version': 0,
                        'allowed_module_ids': ['echo_governed_module'],
                        'reason': 'enable echo module for routing test',
                    },
                )
                self.assertEqual(st, 200)

                # Admit echo module and issue BP03 grant for acme/alice.
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/modules/echo_governed_module/admit',
                    principal_id='alice', tenant_id='acme', payload={},
                )
                self.assertEqual(st, 200)
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/grants',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'allowed_models': ['shared-model', 'locked-judge', 'vid-1', 'img-1', 'failover-model'],
                        'budget_token_limit': 10000,
                        'max_tokens_per_call': 256,
                    },
                )
                self.assertEqual(st, 200)

                # 5. P0-1: Same model_id across two providers/roles routes to exact pinned provider (ZERO split-brain & ZERO frozen budget!).
                st, tool_res = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/tool-turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-1',
                        'model_role': 'text_chat',
                        'explicit_model': None,
                        'model': 'shared-model',
                        'messages': [{'role': 'user', 'content': 'run tool via prov B'}],
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 200, msg=f'expected 200 got {st}: {tool_res}')
                self.assertEqual(tool_res['model_resolution']['provider_id'], 'stub-prov-b')
                self.assertEqual(tool_res['final_response']['provider_id'], 'stub-prov-b')

                # Judge role on same model_id routes to stub-prov-a AND enforces structured JSON object output!
                st, judge_res = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-2',
                        'model_role': 'judge_arbiter',
                        'model': 'shared-model',
                        'messages': [{'role': 'user', 'content': 'evaluate policy'}],
                    },
                )
                self.assertEqual(st, 200, msg=f'judge turn failed: {judge_res}')
                self.assertEqual(judge_res['response']['provider_id'], 'stub-prov-a')
                parsed_verdict = json.loads(judge_res['response']['content'])
                self.assertIsInstance(parsed_verdict, dict)
                self.assertEqual(parsed_verdict['provider_id'], 'stub-prov-a')

                # 6. P0-2: /openai/v1/responses sync & SSE enforce model_role, tool guardrails, streaming guard, with ZERO unresolved reservations.
                st, resp_ok = _json_req(
                    app, 'POST', '/v1/tenants/acme/openai/v1/responses',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'model_role': 'judge_arbiter',
                        'input': 'score this response',
                    },
                )
                self.assertEqual(st, 200, msg=f'responses judge failed: {resp_ok}')
                self.assertEqual(resp_ok['x_veronica']['model_resolution']['offering_id'], 'off-shared-judge-a')

                st, resp_block = _json_req(
                    app, 'POST', '/v1/tenants/acme/openai/v1/responses',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'model_role': 'judge_arbiter',
                        'input': 'try tools on judge',
                        'tools': [{'type': 'function', 'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-role-forbids-tool-calls', resp_block['error'])

                st, resp_sse_block = _json_req(
                    app, 'POST', '/v1/tenants/acme/openai/v1/responses',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'model_role': 'judge_arbiter',
                        'input': 'try streaming judge',
                        'stream': True,
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-role-forbids-streaming', resp_sse_block['error'])

                # 7. P0-3: Non-chat completion_mode (async_job) & media-artifact-only offerings fail closed on chat endpoints.
                st, err_vid = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-vid',
                        'model_role': 'video_generation',
                        'messages': [{'role': 'user', 'content': 'make video'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-completion-mode-unsupported-on-surface', err_vid['error'])

                st, err_img = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-img',
                        'model_role': 'image_generation',
                        'messages': [{'role': 'user', 'content': 'draw cat'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-output-modality-unsupported-on-surface', err_img['error'])

                # 8. P0-4: Disabled offering & ambiguous multi-role explicit model fail closed (no fail-open legacy fallback).
                st, err_disabled = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/tool-turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-dis',
                        'model': 'locked-judge',
                        'messages': [{'role': 'user', 'content': 'bypass disabled offering'}],
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-offering-unavailable', err_disabled['error'])

                st, err_ambig = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/tool-turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-amb',
                        'model': 'shared-model',
                        'messages': [{'role': 'user', 'content': 'ambiguous explicit model'}],
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('explicit-model-ambiguous-roles', err_ambig['error'])

                # 9. Active pre-output Fallback failover: unreachable prio-0 primary fails over to healthy stub-prov-b!
                st, fo_res = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-adv',
                        'work_order_id': 'wo-adv-fo',
                        'model_role': 'text_chat',
                        'model': 'failover-model',
                        'messages': [{'role': 'user', 'content': 'failover test'}],
                    },
                )
                self.assertEqual(st, 200, msg=f'active failover failed: {fo_res}')
                self.assertEqual(fo_res['response']['provider_id'], 'stub-prov-b')

                # 10. Verify ZERO unresolved budget reservations across all rejected calls (no grant freeze!).
                st, resv_doc = _json_req(
                    app, 'GET', '/v1/platform/tenants/acme/budget/reservations?state=unresolved',
                    principal_id='plat-auditor',
                )
                self.assertEqual(st, 200)
                self.assertEqual(len(resv_doc['items']), 0)
            finally:
                rt.close()

    def test_ct42_policies_circuit_breaker_and_governed_auto_routing(self) -> None:
        """Phase 2 end-to-end tests: CT42 strategies, passive circuit breaker, and governed routing_rules."""
        from veronica.adapters.control_plane_boundary import PostgresControlPlaneStore
        from veronica.adapters.llm_provider_boundary import ProviderCircuitBreaker

        # 0. Verify PostgresControlPlaneStore parity for Phase 2 routing_rules methods.
        for meth in (
            'create_routing_rule',
            'get_routing_rule',
            'list_routing_rules',
            'update_routing_rule',
            'delete_routing_rule',
            'evaluate_routing_rules',
        ):
            self.assertTrue(callable(getattr(PostgresControlPlaneStore, meth, None)), f'missing PG method {meth}')

        # 0b. Deterministic unit check for ProviderCircuitBreaker half-open & recovery lifecycle.
        now_box = [100.0]
        cb = ProviderCircuitBreaker(failure_threshold=3, cooldown_seconds=30.0, clock_fn=lambda: now_box[0])
        self.assertEqual(cb.snapshot('p-x')['circuit_state'], 'closed')
        cb.record_failure('p-x', 'timeout-1')
        cb.record_failure('p-x', 'timeout-2')
        self.assertFalse(cb.is_open('p-x'))
        cb.record_failure('p-x', 'timeout-3')
        self.assertTrue(cb.is_open('p-x'))
        self.assertEqual(cb.snapshot('p-x')['circuit_state'], 'open')
        self.assertIn('p-x', cb.open_provider_ids())
        now_box[0] = 131.0
        self.assertFalse(cb.is_open('p-x'))
        self.assertEqual(cb.snapshot('p-x')['circuit_state'], 'half_open')
        # Single-probe half-open gate: first probe admitted, concurrent second blocked until outcome.
        self.assertTrue(cb.try_admit('p-x'))
        self.assertFalse(cb.try_admit('p-x'))
        cb.record_success('p-x')
        self.assertEqual(cb.snapshot('p-x')['circuit_state'], 'closed')
        self.assertEqual(cb.snapshot('p-x')['consecutive_failures'], 0)

        import socket

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            closed_port = s.getsockname()[1]

        with tempfile.TemporaryDirectory(prefix='veronica-phase2-') as td:
            rt, app = self._make_stack(Path(td), with_tenant_rbac=True)
            try:
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/tenants', principal_id='plat-admin',
                    payload={'tenant_id': 'acme', 'display_name': 'Acme Corp'},
                )
                self.assertEqual(st, 201)

                # Register healthy stub providers and an unreachable primary for circuit breaker failover.
                for prov in (
                    {
                        'provider_id': 'prov-main',
                        'display_name': 'Main Stub Provider',
                        'provider_kind': 'stub',
                        'models': ['eco-m', 'fast-m', 'big-m', 'judge-m'],
                    },
                    {
                        'provider_id': 'prov-dead-cb',
                        'display_name': 'Dead Upstream for CB',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{closed_port}/v1',
                        'models': ['cb-model'],
                        'timeout_seconds': 1.0,
                    },
                    {
                        'provider_id': 'prov-healthy-cb',
                        'display_name': 'Healthy Fallback for CB',
                        'provider_kind': 'stub',
                        'models': ['cb-model'],
                    },
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/providers', principal_id='plat-admin', payload=prov)
                    self.assertEqual(st, 201)

                # Register offerings with distinct CT42 dimensions (tier, cost, latency, context_window).
                for off in (
                    {
                        'offering_id': 'off-eco',
                        'provider_id': 'prov-main',
                        'model_id': 'eco-m',
                        'display_name': 'Economy Chat',
                        'model_role': 'text_chat',
                        'priority': 30,
                        'tier': 'economy',
                        'cost_per_1k_tokens': 0.0003,
                        'latency_ms_p50': 250,
                        'context_window': 32000,
                    },
                    {
                        'offering_id': 'off-fast',
                        'provider_id': 'prov-main',
                        'model_id': 'fast-m',
                        'display_name': 'Fast Balanced Chat',
                        'model_role': 'text_chat',
                        'priority': 20,
                        'tier': 'balanced',
                        'cost_per_1k_tokens': 0.002,
                        'latency_ms_p50': 120,
                        'context_window': 64000,
                    },
                    {
                        'offering_id': 'off-big',
                        'provider_id': 'prov-main',
                        'model_id': 'big-m',
                        'display_name': 'Frontier Long Context',
                        'model_role': 'text_chat',
                        'priority': 10,
                        'tier': 'frontier',
                        'cost_per_1k_tokens': 0.01,
                        'latency_ms_p50': 800,
                        'context_window': 256000,
                    },
                    {
                        'offering_id': 'off-judge',
                        'provider_id': 'prov-main',
                        'model_id': 'judge-m',
                        'display_name': 'Compliance Judge',
                        'model_role': 'judge_arbiter',
                        'priority': 10,
                        'tier': 'frontier',
                        'cost_per_1k_tokens': 0.005,
                        'latency_ms_p50': 500,
                        'allow_tool_calls': False,
                    },
                ):
                    st, body = _json_req(app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off)
                    self.assertEqual(st, 201, msg=f'create offering {off["offering_id"]} failed: {body}')

                # 1. Verify CT42 selection strategies and hard constraint filtering.
                for strat, expected_off in (
                    ('priority', 'off-big'),
                    ('lowest_cost', 'off-eco'),
                    ('lowest_latency', 'off-fast'),
                    ('highest_capacity', 'off-big'),
                ):
                    st, r = _json_req(
                        app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                        payload={'tenant_id': 'acme', 'model_role': 'text_chat', 'selection_strategy': strat},
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(r['resolution']['matched'])
                    self.assertEqual(r['resolution']['selected']['offering_id'], expected_off)

                st, r_tier = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'text_chat', 'required_tier': 'balanced'},
                )
                self.assertEqual(st, 200)
                self.assertEqual(r_tier['resolution']['selected']['offering_id'], 'off-fast')

                st, r_cost_lat = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={
                        'tenant_id': 'acme',
                        'model_role': 'text_chat',
                        'max_cost_per_1k_tokens': 0.005,
                        'max_latency_ms': 200,
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(r_cost_lat['resolution']['selected']['offering_id'], 'off-fast')

                st, r_none = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'text_chat', 'max_cost_per_1k_tokens': 0.0001},
                )
                self.assertEqual(st, 200)
                self.assertFalse(r_none['resolution']['matched'])
                self.assertTrue(
                    any(rc['reason'].startswith('cost-above-max:') for rc in r_none['resolution']['rejected_candidates'])
                )

                # 2. Create custom role + routing rules + verify referential integrity & CAS.
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/model-roles', principal_id='plat-admin',
                    payload={
                        'role_id': 'cb_custom_role',
                        'display_name': 'CB Test Custom Role',
                        'default_input_modalities': ['text'],
                        'default_output_modalities': ['text'],
                        'allowed_completion_modes': ['sync'],
                        'default_usage_dimension': 'tokens',
                    },
                )
                self.assertEqual(st, 201)
                for off in (
                    {
                        'offering_id': 'off-cb-dead',
                        'provider_id': 'prov-dead-cb',
                        'model_id': 'cb-model',
                        'display_name': 'Dead CB Primary',
                        'model_role': 'cb_custom_role',
                        'priority': 1,
                    },
                    {
                        'offering_id': 'off-cb-healthy',
                        'provider_id': 'prov-healthy-cb',
                        'model_id': 'cb-model',
                        'display_name': 'Healthy CB Fallback',
                        'model_role': 'cb_custom_role',
                        'priority': 10,
                    },
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off)
                    self.assertEqual(st, 201)

                for rule in (
                    {
                        'rule_id': 'rule-judge-tag',
                        'display_name': 'Compliance Eval -> Judge',
                        'priority': 10,
                        'match': {'task_tag': 'compliance_eval'},
                        'target_model_role': 'judge_arbiter',
                        'selection_strategy': 'priority',
                    },
                    {
                        'rule_id': 'rule-cb-test',
                        'display_name': 'CB Test -> Custom Role',
                        'priority': 15,
                        'match': {'task_tag': 'cb_test'},
                        'target_model_role': 'cb_custom_role',
                        'selection_strategy': 'priority',
                    },
                    {
                        'rule_id': 'rule-long-prompt',
                        'display_name': 'Long Prompt -> Highest Capacity',
                        'priority': 20,
                        'match': {'min_prompt_chars': 500},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'highest_capacity',
                        'min_context_window': 100000,
                    },
                    {
                        'rule_id': 'rule-fast-tools',
                        'display_name': 'Tool Requests -> Lowest Latency',
                        'priority': 30,
                        'match': {'has_tools': True},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'lowest_latency',
                    },
                    {
                        'rule_id': 'rule-default-eco',
                        'display_name': 'Default Catch-All -> Lowest Cost',
                        'priority': 1000,
                        'match': {},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'lowest_cost',
                    },
                ):
                    st, body = _json_req(app, 'POST', '/v1/platform/routing-rules', principal_id='plat-admin', payload=rule)
                    self.assertEqual(st, 201, msg=f'create rule {rule["rule_id"]} failed: {body}')

                st, rules_list = _json_req(app, 'GET', '/v1/platform/routing-rules', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(
                    [r['rule_id'] for r in rules_list['items']],
                    ['rule-judge-tag', 'rule-cb-test', 'rule-long-prompt', 'rule-fast-tools', 'rule-default-eco'],
                )

                # Deleting custom role while referenced ONLY by a routing rule must fail closed (409).
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/model-roles', principal_id='plat-admin',
                    payload={
                        'role_id': 'rule_only_role',
                        'display_name': 'Rule Only Role',
                        'default_input_modalities': ['text'],
                        'default_output_modalities': ['text'],
                        'allowed_completion_modes': ['sync'],
                        'default_usage_dimension': 'tokens',
                    },
                )
                self.assertEqual(st, 201)
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/routing-rules', principal_id='plat-admin',
                    payload={
                        'rule_id': 'rule-ref-guard',
                        'display_name': 'Temporary Rule Guard',
                        'priority': 9999,
                        'match': {'task_tag': 'unused_guard_tag'},
                        'target_model_role': 'rule_only_role',
                    },
                )
                self.assertEqual(st, 201)
                st, err_del_role = _json_req(
                    app, 'DELETE', '/v1/platform/model-roles/rule_only_role', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'try-delete-in-use'},
                )
                self.assertEqual(st, 409)
                self.assertIn('model-role-referenced-by-routing-rules', err_del_role['error'])
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/routing-rules/rule-ref-guard', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'cleanup-guard-rule'},
                )
                self.assertEqual(st, 200)
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/model-roles/rule_only_role', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'cleanup-guard-role'},
                )
                self.assertEqual(st, 200)

                # CAS conflict on PATCH & unknown field rejection on DELETE.
                st, _ = _json_req(
                    app, 'PATCH', '/v1/platform/routing-rules/rule-default-eco', principal_id='plat-admin',
                    payload={'expected_version': 99, 'priority': 999, 'reason': 'stale'},
                )
                self.assertEqual(st, 409)
                st, _ = _json_req(
                    app, 'DELETE', '/v1/platform/routing-rules/rule-default-eco', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'bad', 'extra': 1},
                )
                self.assertEqual(st, 400)

                # Dry-run rule evaluator endpoint.
                st, ev_long = _json_req(
                    app, 'POST', '/v1/platform/routing-rules/evaluate', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'prompt_chars': 600},
                )
                self.assertEqual(st, 200)
                self.assertTrue(ev_long['evaluation']['matched'])
                self.assertEqual(ev_long['evaluation']['matched_rule']['rule_id'], 'rule-long-prompt')
                self.assertEqual(ev_long['evaluation']['resolution']['selected']['offering_id'], 'off-big')

                # 3. End-to-end auto_route across /agent/turns, /openai/v1/chat/completions, and /agent/sessions/{id}/turns.
                st, _ = _json_req(
                    app, 'PUT', '/v1/platform/tenants/acme/capabilities/entitlements',
                    principal_id='plat-admin',
                    payload={
                        'expected_version': 0,
                        'allowed_module_ids': ['echo_governed_module'],
                        'reason': 'enable echo module for auto-routing test',
                    },
                )
                self.assertEqual(st, 200)
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/modules/echo_governed_module/admit',
                    principal_id='alice', tenant_id='acme', payload={},
                )
                self.assertEqual(st, 200)
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/grants',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'allowed_models': ['eco-m', 'fast-m', 'big-m', 'judge-m', 'cb-model'],
                        'budget_token_limit': 20000,
                        'max_tokens_per_call': 256,
                    },
                )
                self.assertEqual(st, 200)

                # Short auto_route -> rule-default-eco -> eco-m
                st, t_eco = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-eco',
                        'auto_route': True,
                        'messages': [{'role': 'user', 'content': 'hello'}],
                    },
                )
                self.assertEqual(st, 200, msg=f'auto_route eco failed: {t_eco}')
                self.assertEqual(t_eco['model_resolution']['matched_rule_id'], 'rule-default-eco')
                self.assertEqual(t_eco['model_resolution']['model_id'], 'eco-m')
                self.assertEqual(t_eco['model_resolution']['executed_provider_id'], 'prov-main')
                self.assertFalse(t_eco['model_resolution']['failover_used'])

                # Long prompt auto_route -> rule-long-prompt -> big-m
                st, t_big = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-big',
                        'auto_route': True,
                        'messages': [{'role': 'user', 'content': 'A' * 650}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(t_big['model_resolution']['matched_rule_id'], 'rule-long-prompt')
                self.assertEqual(t_big['model_resolution']['model_id'], 'big-m')

                # Task tag compliance_eval -> judge_arbiter + structured JSON verdict
                st, t_judge = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-judge',
                        'auto_route': True,
                        'task_tag': 'compliance_eval',
                        'messages': [{'role': 'user', 'content': 'check compliance'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(t_judge['model_resolution']['matched_rule_id'], 'rule-judge-tag')
                self.assertEqual(t_judge['model_resolution']['model_role'], 'judge_arbiter')
                self.assertIsInstance(json.loads(t_judge['response']['content']), dict)

                # OpenAI chat completions with auto_route=True and NO model field
                st, oai_auto = _json_req(
                    app, 'POST', '/v1/tenants/acme/openai/v1/chat/completions',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'auto_route': True,
                        'messages': [{'role': 'user', 'content': 'openai auto route'}],
                    },
                )
                self.assertEqual(st, 200, msg=f'openai auto_route failed: {oai_auto}')
                self.assertEqual(oai_auto['x_veronica']['model_resolution']['matched_rule_id'], 'rule-default-eco')
                self.assertEqual(oai_auto['model'], 'eco-m')

                # Session turn with tools -> rule-fast-tools -> fast-m
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/sessions',
                    principal_id='alice', tenant_id='acme',
                    payload={'session_id': 'sess-p2', 'grant_id': 'g-p2'},
                )
                self.assertEqual(st, 200)
                st, s_tools = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/sessions/sess-p2/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'work_order_id': 'wo-p2-sess',
                        'auto_route': True,
                        'message': 'use tool',
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 200, msg=f'session auto_route failed: {s_tools}')
                self.assertEqual(s_tools['model_resolution']['matched_rule_id'], 'rule-fast-tools')
                self.assertEqual(s_tools['model_resolution']['model_id'], 'fast-m')

                # Fail-closed validation checks
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-bad1',
                        'auto_route': 'yes',
                        'messages': [{'role': 'user', 'content': 'bad bool'}],
                    },
                )
                self.assertEqual(st, 400)

                st, err_conf = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-bad2',
                        'auto_route': True,
                        'model': 'eco-m',
                        'messages': [{'role': 'user', 'content': 'conflict'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('auto-route-conflicts-with-explicit-target', err_conf['error'])

                st, err_judge_tools = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/tool-turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-bad3',
                        'auto_route': True,
                        'task_tag': 'compliance_eval',
                        'messages': [{'role': 'user', 'content': 'judge cannot use tools'}],
                        'tools': [{'name': 'echo_governed_module', 'description': 'Echo'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-role-forbids-tool-calls', err_judge_tools['error'])

                # 4. Passive Circuit Breaker: 3 dead primary failures trip circuit -> subsequent calls skip dead primary!
                for idx in range(3):
                    st, fo = _json_req(
                        app, 'POST', '/v1/tenants/acme/agent/turns',
                        principal_id='alice', tenant_id='acme',
                        payload={
                            'grant_id': 'g-p2',
                            'work_order_id': f'wo-cb-{idx}',
                            'auto_route': True,
                            'task_tag': 'cb_test',
                            'messages': [{'role': 'user', 'content': f'cb trip {idx}'}],
                        },
                    )
                    self.assertEqual(st, 200, msg=f'cb failover {idx} failed: {fo}')
                    self.assertEqual(fo['model_resolution']['provider_id'], 'prov-dead-cb')
                    self.assertEqual(fo['model_resolution']['executed_provider_id'], 'prov-healthy-cb')
                    self.assertTrue(fo['model_resolution']['failover_used'])

                # Inspect provider circuit state & platform health
                st, prov_doc = _json_req(app, 'GET', '/v1/platform/providers/prov-dead-cb', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(prov_doc['provider']['circuit']['circuit_state'], 'open')
                self.assertGreaterEqual(prov_doc['provider']['circuit']['consecutive_failures'], 3)

                st, health_doc = _json_req(app, 'GET', '/v1/platform/health', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(health_doc['circuit_breakers']['prov-dead-cb']['circuit_state'], 'open')

                # Resolver with use_circuit_breaker=True excludes open primary immediately
                st, res_cb = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'cb_custom_role', 'use_circuit_breaker': True},
                )
                self.assertEqual(st, 200)
                self.assertEqual(res_cb['resolution']['selected']['offering_id'], 'off-cb-healthy')
                self.assertTrue(
                    any(rc['reason'] == 'provider-circuit-open' for rc in res_cb['resolution']['rejected_candidates'])
                )

                # 4th live call bypasses open primary directly (no failover needed!)
                st, direct_res = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-cb-3',
                        'auto_route': True,
                        'task_tag': 'cb_test',
                        'messages': [{'role': 'user', 'content': 'direct after circuit open'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(direct_res['model_resolution']['provider_id'], 'prov-healthy-cb')
                self.assertEqual(direct_res['model_resolution']['executed_provider_id'], 'prov-healthy-cb')
                self.assertFalse(direct_res['model_resolution']['failover_used'])

                # 5. Adversarial regressions (P0-1..P0-3, P1-4..P1-9)
                # P0-2: auto_route=True must NOT silently drop caller required_input_modalities or accept conflicting overrides.
                st, err_mod = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-mod-fail',
                        'auto_route': True,
                        'required_input_modalities': ['image'],
                        'messages': [{'role': 'user', 'content': 'need image'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('routing-rule-evaluation-failed', err_mod['error'])

                st, err_ov = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-p2-ov-fail',
                        'auto_route': True,
                        'selection_strategy': 'lowest_latency',
                        'messages': [{'role': 'user', 'content': 'conflicting override'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('auto-route-conflicts-with-policy-overrides', err_ov['error'])

                # P0-3: PATCH routing rule preserves existing metadata keys when updating description & clears nullable CT42 fields on null.
                st, created_r = _json_req(
                    app, 'POST', '/v1/platform/routing-rules', principal_id='plat-admin',
                    payload={
                        'rule_id': 'rule-patch-test',
                        'display_name': 'Patch Meta & Null Test',
                        'description': 'initial desc',
                        'priority': 500,
                        'match': {'task_tag': 'patch_only_tag'},
                        'target_model_role': 'text_chat',
                        'required_tier': 'balanced',
                        'min_context_window': 32000,
                        'max_cost_per_1k_tokens': 0.01,
                        'max_latency_ms': 400,
                        'metadata': {'owner': 'sre-team'},
                    },
                )
                self.assertEqual(st, 201)
                self.assertEqual(created_r['rule']['description'], 'initial desc')
                self.assertEqual(created_r['rule']['metadata']['owner'], 'sre-team')

                st, patched_r = _json_req(
                    app, 'PATCH', '/v1/platform/routing-rules/rule-patch-test', principal_id='plat-admin',
                    payload={
                        'expected_version': 1,
                        'description': 'updated desc',
                        'required_tier': None,
                        'min_context_window': None,
                        'max_cost_per_1k_tokens': None,
                        'max_latency_ms': None,
                        'reason': 'clear-constraints',
                    },
                )
                self.assertEqual(st, 200, msg=f'patch rule failed: {patched_r}')
                self.assertEqual(patched_r['rule']['description'], 'updated desc')
                self.assertEqual(patched_r['rule']['metadata']['owner'], 'sre-team')
                self.assertIsNone(patched_r['rule']['required_tier'])
                self.assertIsNone(patched_r['rule']['min_context_window'])
                self.assertIsNone(patched_r['rule']['max_cost_per_1k_tokens'])
                self.assertIsNone(patched_r['rule']['max_latency_ms'])

                # P1-4, P1-5, P1-6: unmeasured latency fails closed on max_latency_ms; allowlist checked before CT42; bool rejected as int.
                st, r_unmeas = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'cb_custom_role', 'max_latency_ms': 500},
                )
                self.assertEqual(st, 200)
                self.assertFalse(r_unmeas['resolution']['matched'])
                self.assertTrue(any(rc['reason'] == 'latency-unmeasured' for rc in r_unmeas['resolution']['rejected_candidates']))

                st, r_oracle = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={
                        'tenant_id': 'acme',
                        'model_role': 'text_chat',
                        'explicit_model': 'big-m',
                        'allowed_models': ['eco-m'],
                        'required_tier': 'nonexistent_tier',
                    },
                )
                self.assertEqual(st, 200)
                self.assertFalse(r_oracle['resolution']['matched'])
                self.assertIn('model-not-in-grant-allowlist', r_oracle['resolution']['reason'])

                st, _ = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'text_chat', 'min_context_window': False},
                )
                self.assertEqual(st, 400)
                st, _ = _json_req(
                    app, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'text_chat', 'max_latency_ms': False},
                )
                self.assertEqual(st, 400)

                # P1-9: dry-run rule evaluator aligns with live streaming & tool guardrails.
                st, ev_sse_judge = _json_req(
                    app, 'POST', '/v1/platform/routing-rules/evaluate', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'task_tag': 'compliance_eval', 'execution_surface': 'sse'},
                )
                self.assertEqual(st, 200)
                self.assertFalse(ev_sse_judge['evaluation']['matched'])
                self.assertIn('model-role-forbids-streaming', ev_sse_judge['evaluation']['reason'])

                st, ev_tool_judge = _json_req(
                    app, 'POST', '/v1/platform/routing-rules/evaluate', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'task_tag': 'compliance_eval', 'has_tools': True},
                )
                self.assertEqual(st, 200)
                self.assertFalse(ev_tool_judge['evaluation']['matched'])
                self.assertIn('model-role-forbids-tool-calls', ev_tool_judge['evaluation']['reason'])

                # P0-1: Explicit model whose ONLY offering is on an open-circuit provider fails closed BEFORE budget reservation!
                st, _ = _json_req(
                    app, 'PATCH', '/v1/platform/model-offerings/off-cb-healthy', principal_id='plat-admin',
                    payload={'expected_version': 1, 'enabled': False, 'reason': 'disable-healthy-cb'},
                )
                self.assertEqual(st, 200)
                st, err_cb_exp = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p2',
                        'work_order_id': 'wo-cb-explicit-open',
                        'model': 'cb-model',
                        'messages': [{'role': 'user', 'content': 'explicit open circuit'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('provider-circuit-open', err_cb_exp['error'])

                # P1-WS: sync-only role must also be rejected when execution_surface='ws'.
                with self.assertRaisesRegex(ValueError, 'model-role-forbids-streaming:judge_arbiter'):
                    rt.open_openai_responses_stream(
                        'acme',
                        'alice',
                        'acme',
                        {'grant_id': 'g-p2', 'model_role': 'judge_arbiter', 'input': 'ws judge blocked'},
                        execution_surface='ws',
                    )

                # Zero unresolved budget reservations across all Phase 2 tests!
                st, resv_doc = _json_req(
                    app, 'GET', '/v1/platform/tenants/acme/budget/reservations?state=unresolved',
                    principal_id='plat-auditor',
                )
                self.assertEqual(st, 200)
                self.assertEqual(len(resv_doc['items']), 0)
            finally:
                rt.close()

    def test_phase3_shared_circuit_reset_live_telemetry_and_openai_headers(self) -> None:
        """Phase 3 end-to-end tests: multi-replica circuit store, audited reset, live P50 feedback, OpenAI headers & /metrics."""
        import socket
        from veronica.adapters.control_plane_boundary import PostgresControlPlaneStore, SqliteControlPlaneStore

        # 0. Verify PostgresControlPlaneStore parity for Phase 3 circuit store methods.
        for meth in (
            'record_provider_circuit_failure',
            'record_provider_circuit_success',
            'reset_provider_circuit',
            'list_provider_circuit_states',
        ):
            self.assertTrue(callable(getattr(PostgresControlPlaneStore, meth, None)), f'missing PG method {meth}')

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            closed_port = s.getsockname()[1]

        with tempfile.TemporaryDirectory(prefix='veronica-phase3-') as td:
            root = Path(td)
            shared_cp = SqliteControlPlaneStore(root / 'shared_cp')
            plat_pol = StaticPlatformAdminPolicy({
                'plat-admin': ('platform_admin',),
                'plat-auditor': ('platform_auditor',),
            })
            rt_a = MultiTenantPlatformRuntime(
                root / 'replica_a',
                platform_admin_policy=plat_pol,
                control_plane_store=shared_cp,
            )
            rt_b = MultiTenantPlatformRuntime(
                root / 'replica_b',
                platform_admin_policy=plat_pol,
                control_plane_store=shared_cp,
            )
            try:
                verifier_a = HmacSignatureAdapter(InterserviceAuthVerifier(_TEST_SECRET))
                verifier_b = HmacSignatureAdapter(InterserviceAuthVerifier(_TEST_SECRET))
                app_a = MultiTenantAsgiAdapter(rt_a, signature_verifier=verifier_a)
                app_b = MultiTenantAsgiAdapter(rt_b, signature_verifier=verifier_b)

                st, _ = _json_req(
                    app_a, 'POST', '/v1/platform/tenants', principal_id='plat-admin',
                    payload={'tenant_id': 'acme', 'display_name': 'Acme Phase 3'},
                )
                self.assertEqual(st, 201)

                for prov in (
                    {
                        'provider_id': 'prov-dead-shared',
                        'display_name': 'Dead Upstream Shared',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{closed_port}/v1',
                        'models': ['shared-cb-m'],
                        'timeout_seconds': 1.0,
                    },
                    {
                        'provider_id': 'prov-live-a',
                        'display_name': 'Stub Provider A',
                        'provider_kind': 'stub',
                        'models': ['shared-cb-m', 'decl-fast-m', 'decl-slow-m'],
                    },
                ):
                    st, _ = _json_req(app_a, 'POST', '/v1/platform/providers', principal_id='plat-admin', payload=prov)
                    self.assertEqual(st, 201)

                for off in (
                    {
                        'offering_id': 'off-dead-shared',
                        'provider_id': 'prov-dead-shared',
                        'model_id': 'shared-cb-m',
                        'display_name': 'Dead Primary',
                        'model_role': 'text_chat',
                        'priority': 1,
                        'latency_ms_p50': 50,
                    },
                    {
                        'offering_id': 'off-decl-fast',
                        'provider_id': 'prov-live-a',
                        'model_id': 'decl-fast-m',
                        'display_name': 'Declared Fast (Slow In Reality)',
                        'model_role': 'text_chat',
                        'priority': 10,
                        'latency_ms_p50': 100,
                    },
                    {
                        'offering_id': 'off-decl-slow',
                        'provider_id': 'prov-live-a',
                        'model_id': 'decl-slow-m',
                        'display_name': 'Declared Slow (Fast In Reality)',
                        'model_role': 'text_chat',
                        'priority': 20,
                        'latency_ms_p50': 900,
                    },
                ):
                    st, body = _json_req(app_a, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off)
                    self.assertEqual(st, 201, msg=f'offering create failed: {body}')

                st, _ = _json_req(
                    app_a, 'POST', '/v1/platform/routing-rules', principal_id='plat-admin',
                    payload={
                        'rule_id': 'rule-fast-triage',
                        'display_name': 'Fast Triage Lowest Latency',
                        'priority': 10,
                        'match': {'task_tag': 'fast_triage'},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'lowest_latency',
                    },
                )
                self.assertEqual(st, 201)

                st, _ = _json_req(
                    app_a, 'POST', '/v1/tenants/acme/agent/grants',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p3',
                        'allowed_models': ['shared-cb-m', 'decl-fast-m', 'decl-slow-m'],
                        'budget_token_limit': 20000,
                        'max_tokens_per_call': 256,
                    },
                )
                self.assertEqual(st, 200)

                # 1. Trip circuit 3 times on Replica A -> Replica B MUST observe open circuit via shared store!
                for idx in range(3):
                    st, fo = _json_req(
                        app_a, 'POST', '/v1/tenants/acme/agent/turns',
                        principal_id='alice', tenant_id='acme',
                        payload={
                            'grant_id': 'g-p3',
                            'work_order_id': f'wo-p3-cb-{idx}',
                            'model_role': 'text_chat',
                            'messages': [{'role': 'user', 'content': f'trip shared cb {idx}'}],
                        },
                    )
                    self.assertEqual(st, 200)
                    self.assertTrue(fo['model_resolution']['failover_used'])
                    self.assertGreaterEqual(int(fo['model_resolution'].get('executed_latency_ms', 0)), 1)

                st, prov_b = _json_req(app_b, 'GET', '/v1/platform/providers/prov-dead-shared', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(prov_b['provider']['circuit']['circuit_state'], 'open')

                # 2. Operator Circuit Reset API: RBAC, validation, 404, success + audit trail + cross-replica close.
                st, _ = _json_req(
                    app_b, 'POST', '/v1/platform/providers/prov-dead-shared/circuit/reset',
                    principal_id='plat-auditor', payload={'reason': 'auditor-forbidden'},
                )
                self.assertEqual(st, 403)
                st, _ = _json_req(
                    app_b, 'POST', '/v1/platform/providers/prov-dead-shared/circuit/reset',
                    principal_id='plat-admin', payload={},
                )
                self.assertEqual(st, 400)
                st, _ = _json_req(
                    app_b, 'POST', '/v1/platform/providers/prov-dead-shared/circuit/reset',
                    principal_id='plat-admin', payload={'reason': 'ok', 'unexpected': 1},
                )
                self.assertEqual(st, 400)
                st, _ = _json_req(
                    app_b, 'POST', '/v1/platform/providers/no-such-prov/circuit/reset',
                    principal_id='plat-admin', payload={'reason': 'missing-provider'},
                )
                self.assertEqual(st, 404)

                st, reset_doc = _json_req(
                    app_b, 'POST', '/v1/platform/providers/prov-dead-shared/circuit/reset',
                    principal_id='plat-admin', payload={'reason': 'upstream-restored'},
                )
                self.assertEqual(st, 200)
                self.assertTrue(reset_doc['reset'])
                self.assertEqual(reset_doc['circuit']['circuit_state'], 'closed')
                self.assertTrue(reset_doc['audit_event_id'])

                # Replica A immediately observes closed circuit via list & get (force_sync, no stale 1s cache!).
                st, list_a = _json_req(app_a, 'GET', '/v1/platform/providers', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                prov_a_map = {p['provider_id']: p for p in list_a['items']}
                self.assertEqual(prov_a_map['prov-dead-shared']['circuit']['circuit_state'], 'closed')
                st, get_a = _json_req(app_a, 'GET', '/v1/platform/providers/prov-dead-shared', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(get_a['provider']['circuit']['circuit_state'], 'closed')

                # Disable dead offering now so telemetry tests cleanly compare off-decl-fast vs off-decl-slow.
                st, _ = _json_req(
                    app_a, 'PATCH', '/v1/platform/model-offerings/off-dead-shared', principal_id='plat-admin',
                    payload={'expected_version': 1, 'enabled': False, 'reason': 'isolate-telemetry-test'},
                )
                self.assertEqual(st, 200)

                # 3. Live P50 telemetry closed-loop overrides stale static latency_ms_p50!
                for _ in range(4):
                    rt_a._routing_telemetry.record_attempt(
                        offering_id='off-decl-fast',
                        provider_id='prov-live-a',
                        model_id='decl-fast-m',
                        latency_ms=1200,
                        success=True,
                    )
                    rt_a._routing_telemetry.record_attempt(
                        offering_id='off-decl-slow',
                        provider_id='prov-live-a',
                        model_id='decl-slow-m',
                        latency_ms=45,
                        success=True,
                    )

                st, off_list = _json_req(app_a, 'GET', '/v1/platform/model-offerings', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                by_id = {o['offering_id']: o for o in off_list['items']}
                self.assertEqual(by_id['off-decl-slow']['live_telemetry']['observed_latency_ms_p50'], 45)
                self.assertEqual(by_id['off-decl-fast']['live_telemetry']['observed_latency_ms_p50'], 1200)

                # Static resolve picks off-decl-fast (100ms), live-telemetry resolve picks off-decl-slow (45ms)!
                st, r_static = _json_req(
                    app_a, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={'tenant_id': 'acme', 'model_role': 'text_chat', 'selection_strategy': 'lowest_latency', 'use_live_telemetry': False},
                )
                self.assertEqual(st, 200)
                self.assertEqual(r_static['resolution']['selected']['offering_id'], 'off-decl-fast')

                st, r_live = _json_req(
                    app_a, 'POST', '/v1/platform/model-offerings/resolve', principal_id='plat-auditor',
                    payload={
                        'tenant_id': 'acme',
                        'model_role': 'text_chat',
                        'selection_strategy': 'lowest_latency',
                        'max_latency_ms': 500,
                        'use_live_telemetry': True,
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(r_live['resolution']['selected']['offering_id'], 'off-decl-slow')
                self.assertTrue(
                    any(rc['offering_id'] == 'off-decl-fast' and rc['reason'].startswith('latency-above-max:1200>500') for rc in r_live['resolution']['rejected_candidates'])
                )

                # 4. OpenAI SDK zero-code model="auto" + X-Veronica-Task-Tag header + conflict fail-closed!
                oai_hdrs = {
                    'X-Veronica-Grant-Id': 'g-p3',
                    'X-Veronica-Task-Tag': 'fast_triage',
                }
                oai_res = rt_a.execute_openai_chat_completions(
                    'acme', 'alice', 'acme',
                    payload={'model': 'auto', 'messages': [{'role': 'user', 'content': 'sdk auto header'}]},
                    headers=oai_hdrs,
                )
                self.assertEqual(oai_res['model'], 'decl-slow-m')
                self.assertEqual(oai_res['x_veronica']['model_resolution']['matched_rule_id'], 'rule-fast-triage')
                self.assertEqual(oai_res['x_veronica']['model_resolution']['offering_id'], 'off-decl-slow')

                resp_res = rt_a.execute_openai_responses(
                    'acme', 'alice', 'acme',
                    payload={'input': 'responses auto header'},
                    headers={'X-Veronica-Grant-Id': 'g-p3', 'X-Veronica-Auto-Route': 'true', 'X-Veronica-Task-Tag': 'fast_triage'},
                )
                self.assertEqual(resp_res['x_veronica']['model_resolution']['matched_rule_id'], 'rule-fast-triage')

                # Conflict checks fail closed!
                with self.assertRaisesRegex(ValueError, 'openai-gateway-conflicting-task-tag'):
                    rt_a.execute_openai_chat_completions(
                        'acme', 'alice', 'acme',
                        payload={'model': 'auto', 'task_tag': 'other_tag', 'messages': [{'role': 'user', 'content': 'x'}]},
                        headers={'X-Veronica-Task-Tag': 'fast_triage'},
                    )
                with self.assertRaisesRegex(ValueError, 'openai-gateway-conflicting-auto-route'):
                    rt_a.execute_openai_chat_completions(
                        'acme', 'alice', 'acme',
                        payload={'model': 'auto', 'messages': [{'role': 'user', 'content': 'x'}]},
                        headers={'X-Veronica-Auto-Route': 'false'},
                    )
                with self.assertRaisesRegex(ValueError, 'openai-gateway-conflicting-model-role'):
                    rt_a.execute_openai_chat_completions(
                        'acme', 'alice', 'acme',
                        payload={'model': 'auto', 'messages': [{'role': 'user', 'content': 'x'}]},
                        headers={'X-Veronica-Model-Role': 'text_chat'},
                    )
                # Whitespace-padded model=" auto " is normalized as the auto-route alias.
                oai_ws = rt_a.execute_openai_chat_completions(
                    'acme', 'alice', 'acme',
                    payload={'model': ' auto ', 'messages': [{'role': 'user', 'content': 'ws alias'}]},
                    headers={'X-Veronica-Grant-Id': 'g-p3', 'X-Veronica-Task-Tag': 'fast_triage'},
                )
                self.assertEqual(oai_ws['x_veronica']['model_resolution']['matched_rule_id'], 'rule-fast-triage')

                # Path C explicit model + max_latency_ms honors live P50 telemetry (same as Paths A & B).
                st, err_path_c = _json_req(
                    app_a, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p3',
                        'work_order_id': 'wo-p3-pathc-reject',
                        'model': 'decl-fast-m',
                        'max_latency_ms': 500,
                        'messages': [{'role': 'user', 'content': 'live p50 is 1200ms'}],
                    },
                )
                self.assertEqual(st, 400)
                self.assertIn('model-offering-requirements-unmet:decl-fast-m', err_path_c['error'])

                st, ok_path_c = _json_req(
                    app_a, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p3',
                        'work_order_id': 'wo-p3-pathc-ok',
                        'model': 'decl-slow-m',
                        'max_latency_ms': 500,
                        'messages': [{'role': 'user', 'content': 'live p50 is 45ms'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(ok_path_c['response']['model'], 'decl-slow-m')

                # 5. Platform health & zero-PII Prometheus metrics expose routing telemetry counters.
                st, h_doc = _json_req(app_a, 'GET', '/v1/platform/health', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertGreaterEqual(h_doc['routing_telemetry']['failovers_total'], 3)
                self.assertGreaterEqual(h_doc['routing_telemetry']['auto_routed_total'], 3)

                from veronica.tenant_runtime import _MultiTenantMetrics, render_prometheus_metrics
                m_snap = _MultiTenantMetrics().snapshot(rt_a, hmac_required=True)
                self.assertGreaterEqual(m_snap['routing_failovers_total'], 3)
                self.assertGreaterEqual(m_snap['routing_auto_routed_total'], 3)
                prom_txt = render_prometheus_metrics(m_snap)
                self.assertIn('veronica_provider_circuits_open', prom_txt)
                self.assertIn('veronica_routing_failovers_total', prom_txt)
                self.assertIn('veronica_routing_auto_routed_total', prom_txt)
                self.assertIn('veronica_routing_rule_rejections_total', prom_txt)

                # 6. Deleting provider clears in-memory circuit state and never leaves orphan circuit rows on recreate.
                st, _ = _json_req(
                    app_a, 'DELETE', '/v1/platform/model-offerings/off-dead-shared', principal_id='plat-admin',
                    payload={'expected_version': 2, 'reason': 'retire-before-provider-delete'},
                )
                self.assertEqual(st, 200)
                rt_a._provider_circuit_breaker.record_failure('prov-dead-shared', 'pre-delete-err')
                st, _ = _json_req(
                    app_a, 'DELETE', '/v1/platform/providers/prov-dead-shared', principal_id='plat-admin',
                    payload={'expected_version': 1, 'reason': 'retire-provider'},
                )
                self.assertEqual(st, 200)
                # Recording failure for a deleted provider must NOT insert an orphan DB row!
                orphan_snap = shared_cp.record_provider_circuit_failure('prov-dead-shared', error='late-in-flight')
                self.assertEqual(orphan_snap['circuit_state'], 'closed')
                self.assertNotIn('prov-dead-shared', shared_cp.list_provider_circuit_states())
                st, _ = _json_req(
                    app_a, 'POST', '/v1/platform/providers', principal_id='plat-admin',
                    payload={
                        'provider_id': 'prov-dead-shared',
                        'display_name': 'Recreated Healthy Provider',
                        'provider_kind': 'stub',
                        'models': ['shared-cb-m'],
                    },
                )
                self.assertEqual(st, 201)
                st, recreated = _json_req(app_a, 'GET', '/v1/platform/providers/prov-dead-shared', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(recreated['provider']['circuit']['circuit_state'], 'closed')
                self.assertEqual(recreated['provider']['circuit']['consecutive_failures'], 0)

                # 7. Offering update (model_id change) & delete forget stale telemetry; LRU cap & generation guard work.
                st, _ = _json_req(
                    app_a, 'PATCH', '/v1/platform/model-offerings/off-decl-fast', principal_id='plat-admin',
                    payload={'expected_version': 1, 'model_id': 'decl-slow-m', 'reason': 'rebind-model'},
                )
                self.assertEqual(st, 200)
                self.assertIsNone(rt_a._routing_telemetry.offering_snapshot('off-decl-fast'))

                from veronica.adapters.llm_provider_boundary import ModelRoutingTelemetry, ProviderCircuitBreaker
                bounded_tel = ModelRoutingTelemetry(window_size=8, min_samples_for_routing=2, max_offerings=2)
                bounded_tel.record_attempt(offering_id='o1', provider_id='p1', model_id='m1', latency_ms=10, success=True)
                bounded_tel.record_attempt(offering_id='o2', provider_id='p1', model_id='m2', latency_ms=20, success=True)
                bounded_tel.record_attempt(offering_id='o3', provider_id='p1', model_id='m3', latency_ms=30, success=True)
                self.assertEqual(bounded_tel.counters()['tracked_offerings'], 2)
                self.assertIsNone(bounded_tel.offering_snapshot('o1'))
                with self.assertRaises(ValueError):
                    bounded_tel.record_attempt(offering_id='o2', provider_id='p1', model_id='m2', latency_ms=True, success=True)  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    bounded_tel.observed_p50_by_offering(min_samples=True)  # type: ignore[arg-type]

                # Concurrent stale _sync_from_store() must not clobber a newer local mutation (_mutation_gen guard).
                class _RacyStore:
                    def __init__(self) -> None:
                        self.breaker: Optional[ProviderCircuitBreaker] = None
                        self.list_calls = 0
                        self.persisted: Dict[str, dict] = {
                            'p-racy': {
                                'consecutive_failures': 0,
                                'total_failures': 0,
                                'total_successes': 0,
                                'opened_until_epoch': 0.0,
                                'last_error': '',
                            }
                        }

                    def list_provider_circuit_states(self, *, failure_threshold: int = 3, now_unix: Optional[float] = None) -> dict:
                        self.list_calls += 1
                        snapshot_before = {k: dict(v) for k, v in self.persisted.items()}
                        if self.list_calls == 1 and self.breaker is not None:
                            # Simulate concurrent local mutation committing while the SELECT snapshot was in flight.
                            self.breaker.record_failure('p-racy', 'trip-during-sync')
                        return snapshot_before

                    def record_provider_circuit_failure(self, provider_id: str, **kwargs: Any) -> dict:
                        snap = {
                            'consecutive_failures': 1,
                            'total_failures': 1,
                            'total_successes': 0,
                            'opened_until_epoch': 9999999999.0,
                            'last_error': 'trip-during-sync',
                        }
                        self.persisted[provider_id] = snap
                        return snap

                racy_store = _RacyStore()
                racy_cb = ProviderCircuitBreaker(failure_threshold=1, cooldown_seconds=30.0, store_getter=lambda: racy_store, sync_ttl_seconds=10.0)
                racy_store.breaker = racy_cb
                racy_cb._sync_from_store(force=True)
                self.assertEqual(racy_cb._states['p-racy']['consecutive_failures'], 1)
                self.assertTrue(racy_cb.is_open('p-racy'))

                # Startup/outage store_getter exceptions must back off for sync_ttl_seconds instead of stalling every call.
                getter_calls = 0

                def _failing_getter() -> Any:
                    nonlocal getter_calls
                    getter_calls += 1
                    raise RuntimeError('pg-connect-timeout')

                outage_cb = ProviderCircuitBreaker(store_getter=_failing_getter, sync_ttl_seconds=60.0)
                self.assertEqual(outage_cb.open_provider_ids(), [])
                self.assertEqual(outage_cb.open_provider_ids(), [])
                self.assertEqual(getter_calls, 1)
            finally:
                rt_a.close()
                rt_b.close()
                shared_cp.close()

    def test_phase4_tenant_routing_catalog_explain_and_zero_pii_decision_trail(self) -> None:
        """Phase 4 end-to-end: tenant routing catalog, pre-flight explain, zero-PII decision ledger & ring retention."""
        import socket
        from veronica.adapters.control_plane_boundary import PostgresControlPlaneStore

        # 0. Verify PostgresControlPlaneStore parity for Phase 4 decision trail methods.
        for meth in ('record_routing_decision', 'list_routing_decisions'):
            self.assertTrue(callable(getattr(PostgresControlPlaneStore, meth, None)), f'missing PG method {meth}')

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            closed_port = s.getsockname()[1]

        with tempfile.TemporaryDirectory(prefix='veronica-phase4-') as td:
            rt, app = self._make_stack(Path(td), with_tenant_rbac=True)
            try:
                for t_doc in (
                    {'tenant_id': 'acme', 'display_name': 'Acme P4'},
                    {'tenant_id': 'beta', 'display_name': 'Beta P4'},
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/tenants', principal_id='plat-admin', payload=t_doc)
                    self.assertEqual(st, 201)

                for prov in (
                    {
                        'provider_id': 'prov-p4-down',
                        'display_name': 'Down Primary P4',
                        'provider_kind': 'openai_compat',
                        'base_url': f'http://127.0.0.1:{closed_port}/v1',
                        'models': ['m-failover'],
                        'timeout_seconds': 1.0,
                    },
                    {
                        'provider_id': 'prov-p4-stub',
                        'display_name': 'Global Stub P4',
                        'provider_kind': 'stub',
                        'models': ['m-failover', 'm-fast', 'm-restricted'],
                    },
                    {
                        'provider_id': 'prov-beta-secret',
                        'display_name': 'Beta Private Provider',
                        'provider_kind': 'stub',
                        'models': ['m-beta-only'],
                        'tenant_scope': 'beta',
                    },
                ):
                    st, _ = _json_req(app, 'POST', '/v1/platform/providers', principal_id='plat-admin', payload=prov)
                    self.assertEqual(st, 201)

                for off in (
                    {
                        'offering_id': 'off-p4-down',
                        'provider_id': 'prov-p4-down',
                        'model_id': 'm-failover',
                        'display_name': 'Down Primary',
                        'model_role': 'text_chat',
                        'priority': 1,
                        'tier': 'balanced',
                        'latency_ms_p50': 80,
                    },
                    {
                        'offering_id': 'off-p4-backup',
                        'provider_id': 'prov-p4-stub',
                        'model_id': 'm-failover',
                        'display_name': 'Healthy Backup',
                        'model_role': 'text_chat',
                        'priority': 10,
                        'tier': 'balanced',
                        'latency_ms_p50': 120,
                    },
                    {
                        'offering_id': 'off-p4-fast',
                        'provider_id': 'prov-p4-stub',
                        'model_id': 'm-fast',
                        'display_name': 'Fast Economy',
                        'model_role': 'text_chat',
                        'priority': 20,
                        'tier': 'economy',
                        'cost_per_1k_tokens': 0.0002,
                        'latency_ms_p50': 40,
                    },
                    {
                        'offering_id': 'off-p4-restricted',
                        'provider_id': 'prov-p4-stub',
                        'model_id': 'm-restricted',
                        'display_name': 'Restricted Frontier',
                        'model_role': 'text_chat',
                        'priority': 5,
                        'tier': 'frontier',
                        'latency_ms_p50': 500,
                    },
                    {
                        'offering_id': 'off-beta-private',
                        'provider_id': 'prov-beta-secret',
                        'model_id': 'm-beta-only',
                        'display_name': 'Beta Only',
                        'model_role': 'text_chat',
                        'tenant_scope': 'beta',
                        'priority': 1,
                    },
                ):
                    st, body = _json_req(app, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off)
                    self.assertEqual(st, 201, msg=f'offering create failed: {body}')

                for rule in (
                    {
                        'rule_id': 'rule-p4-sql-audit',
                        'display_name': 'SQL Audit Fast Route',
                        'priority': 10,
                        'match': {'task_tag': 'sql_audit'},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'lowest_cost',
                        'required_tier': 'economy',
                    },
                    {
                        'rule_id': 'rule-p4-failover',
                        'display_name': 'Failover Route',
                        'priority': 20,
                        'match': {'task_tag': 'resilient_chat'},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'priority',
                    },
                    {
                        'rule_id': 'rule-beta-only',
                        'display_name': 'Beta Private Rule',
                        'priority': 5,
                        'tenant_scope': 'beta',
                        'match': {'task_tag': 'beta_secret_tag'},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'priority',
                    },
                ):
                    st, body = _json_req(app, 'POST', '/v1/platform/routing-rules', principal_id='plat-admin', payload=rule)
                    self.assertEqual(st, 201, msg=f'rule create failed: {body}')

                # 1. Tenant routing catalog: dynamic task_tags, strict tenant isolation, zero provider secrets!
                st, cat = _json_req(app, 'GET', '/v1/tenants/acme/routing/catalog', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertEqual(cat['tenant_id'], 'acme')
                self.assertEqual(cat['task_tags'], ['resilient_chat', 'sql_audit'])
                self.assertNotIn('beta_secret_tag', cat['task_tags'])
                off_ids = {o['offering_id'] for o in cat['offerings']}
                self.assertNotIn('off-beta-private', off_ids)
                self.assertIn('off-p4-fast', off_ids)
                for o in cat['offerings']:
                    self.assertNotIn('base_url', o)
                    self.assertNotIn('api_key_env_var', o)
                    self.assertNotIn('provider_kind', o)

                # Sig v1 must be rejected on new /v1/tenants/{tid}/routing/* routes (401).
                from veronica.adapters.http_boundary import HttpAdapterRequest
                v1_hdrs = sign_interservice_headers(
                    _TEST_SECRET, 'GET', '/v1/tenants/acme/routing/catalog', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice'},
                    sig_version=1,
                )
                v1_resp = app.handle_request(HttpAdapterRequest('GET', '/v1/tenants/acme/routing/catalog', tuple(v1_hdrs.items()), b''))
                self.assertEqual(v1_resp.status_code, 401)

                # Issue grant for alice (excluding m-restricted!) and verify pre-flight explain.
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/grants',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p4-alice',
                        'allowed_models': ['m-failover', 'm-fast'],
                        'budget_token_limit': 10000,
                        'max_tokens_per_call': 256,
                    },
                )
                self.assertEqual(st, 200)

                # 2. Pre-flight explain matches dynamic rule, honors grant allowlist, and does NOT pollute decision logs!
                st, exp_ok = _json_req(
                    app, 'POST', '/v1/tenants/acme/routing/explain',
                    principal_id='alice', tenant_id='acme',
                    payload={'grant_id': 'g-p4-alice', 'auto_route': True, 'task_tag': 'sql_audit', 'execution_surface': 'sse'},
                )
                self.assertEqual(st, 200)
                self.assertTrue(exp_ok['matched'])
                self.assertEqual(exp_ok['matched_rule_id'], 'rule-p4-sql-audit')
                self.assertEqual(exp_ok['resolved_model'], 'm-fast')
                self.assertEqual(exp_ok['tier'], 'economy')
                self.assertNotIn('base_url', exp_ok)

                # Explicit model outside grant allowlist -> matched=False (grant-model-not-allowed).
                st, exp_denied = _json_req(
                    app, 'POST', '/v1/tenants/acme/routing/explain',
                    principal_id='alice', tenant_id='acme',
                    payload={'grant_id': 'g-p4-alice', 'model': 'm-restricted'},
                )
                self.assertEqual(st, 200)
                self.assertFalse(exp_denied['matched'])
                self.assertIn('grant-model-not-allowed:m-restricted', exp_denied['reason'])

                # Dry-run explain must NOT write to routing_decision_logs or bump auto_routed_total.
                st, dec_empty = _json_req(app, 'GET', '/v1/platform/routing-decisions', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(dec_empty['count'], 0)
                self.assertEqual(rt._routing_telemetry.counters()['auto_routed_total'], 0)

                # 3. Execute live routed turns (normal + failover + rejected) and verify zero-PII decision ledger!
                secret_prompt = 'TOP_SECRET_CUSTOMER_PII_SSN_999_00_1234'
                st, t_ok = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p4-alice',
                        'work_order_id': 'wo-p4-1',
                        'auto_route': True,
                        'task_tag': 'sql_audit',
                        'messages': [{'role': 'user', 'content': secret_prompt}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(t_ok['response']['model'], 'm-fast')

                # Trigger active failover (off-p4-down -> off-p4-backup)
                st, t_fo = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p4-alice',
                        'work_order_id': 'wo-p4-2',
                        'auto_route': True,
                        'task_tag': 'resilient_chat',
                        'messages': [{'role': 'user', 'content': secret_prompt}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertTrue(t_fo['model_resolution']['failover_used'])

                # Trigger routing rejection (unmatched task_tag)
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p4-alice',
                        'work_order_id': 'wo-p4-3',
                        'auto_route': True,
                        'task_tag': 'nonexistent_tag',
                        'messages': [{'role': 'user', 'content': secret_prompt}],
                    },
                )
                self.assertEqual(st, 400)

                # Inspect platform & tenant decision trails (zero PII!).
                st, plat_decs = _json_req(app, 'GET', '/v1/platform/routing-decisions?tenant_id=acme&limit=20', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(plat_decs['count'], 3)
                raw_json = json.dumps(plat_decs)
                self.assertNotIn(secret_prompt, raw_json)
                self.assertNotIn('999_00_1234', raw_json)
                # Newest first (seq DESC): rejected, failover succeeded, sql_audit succeeded
                self.assertEqual(plat_decs['items'][0]['outcome'], 'rejected')
                self.assertEqual(plat_decs['items'][0]['task_tag'], 'nonexistent_tag')
                self.assertEqual(plat_decs['items'][1]['outcome'], 'succeeded')
                self.assertTrue(plat_decs['items'][1]['failover_used'])
                self.assertEqual(plat_decs['items'][1]['executed_offering_id'], 'off-p4-backup')
                self.assertGreaterEqual(plat_decs['items'][1]['executed_latency_ms'], 1)
                self.assertEqual(plat_decs['items'][2]['matched_rule_id'], 'rule-p4-sql-audit')
                self.assertEqual(plat_decs['items'][2]['executed_model_id'], 'm-fast')

                # Tenant audit endpoint returns only acme decisions with outcome filter.
                st, ten_decs = _json_req(app, 'GET', '/v1/tenants/acme/routing/decisions?outcome=succeeded', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertEqual(ten_decs['count'], 2)
                self.assertTrue(all(d['tenant_id'] == 'acme' and d['outcome'] == 'succeeded' for d in ten_decs['items']))

                # 4. Bounded ring retention: max_rows=3 keeps exact newest 3 rows.
                cp = rt._get_control_plane_store(create=False)
                assert cp is not None
                for idx in range(5):
                    cp.record_routing_decision(
                        tenant_id='beta',
                        principal_id='bob',
                        execution_surface='sync',
                        requested_mode='explicit_model',
                        executed_model_id=f'm-ring-{idx}',
                        outcome='succeeded',
                        max_rows=3,
                    )
                ring_items = cp.list_routing_decisions(limit=50)
                self.assertEqual(len(ring_items), 3)
                self.assertEqual([r['executed_model_id'] for r in ring_items], ['m-ring-4', 'm-ring-3', 'm-ring-2'])

                # 5. Zero-PII error_code sanitization: URLs/secrets/free-form text are NEVER persisted verbatim!
                for leaky in (
                    'Bearer sk-secret-999 https://internal.corp/leak?user=secret_prompt',
                    'sk-secret-999 failed to authenticate',
                    'TOP_SECRET_CUSTOMER_PII_SSN_999_00_1234 invalid',
                    'alice.smith@company.com not allowed',
                ):
                    san_rec = cp.record_routing_decision(
                        tenant_id='acme',
                        principal_id='alice',
                        execution_surface='sync',
                        requested_mode='explicit_model',
                        outcome='failed',
                        error_code=leaky,
                    )
                    self.assertEqual(san_rec['error_code'], 'execution-error', msg=f'leaked: {san_rec["error_code"]}')
                cat_rec = cp.record_routing_decision(
                    tenant_id='acme',
                    principal_id='alice',
                    execution_surface='sync',
                    requested_mode='explicit_model',
                    outcome='failed',
                    error_code='llm-provider-invalid-tool-calls: raw detail with secret_prompt',
                )
                self.assertEqual(cat_rec['error_code'], 'llm-provider-invalid-tool-calls')
                ok_code = cp.record_routing_decision(
                    tenant_id='acme',
                    principal_id='alice',
                    execution_surface='sync',
                    requested_mode='explicit_model',
                    outcome='rejected',
                    error_code='model-role-forbids-tool-calls:judge_arbiter',
                )
                self.assertEqual(ok_code['error_code'], 'model-role-forbids-tool-calls:judge_arbiter')

                # 6. Path C explicit-model rejection logs outcome='rejected' with empty executed_* fields.
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p4-alice',
                        'work_order_id': 'wo-p4-pathc-rej',
                        'model': 'm-fast',
                        'max_latency_ms': 5,
                        'messages': [{'role': 'user', 'content': 'too strict latency'}],
                    },
                )
                self.assertEqual(st, 400)
                st, rej_list = _json_req(app, 'GET', '/v1/tenants/acme/routing/decisions?outcome=rejected&limit=5', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertEqual(rej_list['items'][0]['requested_mode'], 'explicit_model')
                self.assertEqual(rej_list['items'][0]['executed_offering_id'], '')
                self.assertEqual(rej_list['items'][0]['executed_model_id'], '')

                # 7. Early SSE client disconnect (GeneratorExit) records outcome='failed' (not 'rejected').
                st, _ = _json_req(
                    app, 'POST', '/v1/tenants/acme/agent/sessions',
                    principal_id='alice', tenant_id='acme',
                    payload={'session_id': 'sess-p4-abort', 'grant_id': 'g-p4-alice'},
                )
                self.assertEqual(st, 200)
                _, rest_iter = rt.open_agent_session_turn_stream(
                    'acme', 'alice', 'acme', 'sess-p4-abort',
                    {'work_order_id': 'wo-p4-sse-abort', 'auto_route': True, 'task_tag': 'sql_audit', 'message': 'disconnect early'},
                )
                rest_iter.close()
                st, abort_decs = _json_req(app, 'GET', '/v1/tenants/acme/routing/decisions?outcome=failed&limit=5', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 200)
                self.assertTrue(any(d['execution_surface'] == 'sse' and d['error_code'] == 'stream-aborted' for d in abort_decs['items']))

                # 8. Invalid decision query params fail closed (400) even on a fresh runtime with cp=None!
                fresh_rt = MultiTenantPlatformRuntime(Path(td) / 'fresh_no_cp')
                try:
                    with self.assertRaisesRegex(ValueError, 'control-plane-routing-decision-invalid-limit'):
                        fresh_rt.list_tenant_routing_decisions('acme', 'alice', 'acme', limit=99999)
                    with self.assertRaisesRegex(ValueError, 'control-plane-routing-decision-invalid-outcome'):
                        fresh_rt.list_tenant_routing_decisions('acme', 'alice', 'acme', outcome='bogus')
                finally:
                    fresh_rt.close()
            finally:
                rt.close()

    def test_phase5_shared_telemetry_convergence_and_routing_analytics(self) -> None:
        """Phase 5 end-to-end: multi-replica shared offering telemetry convergence, cleanup, and zero-PII routing analytics."""
        from veronica.adapters.control_plane_boundary import PostgresControlPlaneStore, SqliteControlPlaneStore
        from veronica.adapters.http_boundary import HttpAdapterRequest
        from veronica.adapters.llm_provider_boundary import ModelRoutingTelemetry

        # 0. Verify PostgresControlPlaneStore parity for Phase 5 methods.
        for meth in (
            'record_offering_telemetry_sample',
            'list_offering_telemetry_snapshots',
            'summarize_routing_decisions',
        ):
            self.assertTrue(callable(getattr(PostgresControlPlaneStore, meth, None)), f'missing PG method {meth}')

        with tempfile.TemporaryDirectory(prefix='veronica-phase5-') as td:
            root = Path(td)
            shared_cp = SqliteControlPlaneStore(root / 'shared_cp')
            plat_pol = StaticPlatformAdminPolicy({
                'plat-admin': ('platform_admin',),
                'plat-auditor': ('platform_auditor',),
            })
            rt_a = MultiTenantPlatformRuntime(
                root / 'replica_a',
                platform_admin_policy=plat_pol,
                control_plane_store=shared_cp,
            )
            rt_b = MultiTenantPlatformRuntime(
                root / 'replica_b',
                platform_admin_policy=plat_pol,
                control_plane_store=shared_cp,
            )
            try:
                app_a = MultiTenantAsgiAdapter(rt_a, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(_TEST_SECRET)))
                app_b = MultiTenantAsgiAdapter(rt_b, signature_verifier=HmacSignatureAdapter(InterserviceAuthVerifier(_TEST_SECRET)))

                for t_doc in (
                    {'tenant_id': 'acme', 'display_name': 'Acme P5'},
                    {'tenant_id': 'beta', 'display_name': 'Beta P5'},
                ):
                    st, _ = _json_req(app_a, 'POST', '/v1/platform/tenants', principal_id='plat-admin', payload=t_doc)
                    self.assertEqual(st, 201)

                st, _ = _json_req(
                    app_a, 'POST', '/v1/platform/providers', principal_id='plat-admin',
                    payload={
                        'provider_id': 'prov-p5-stub',
                        'display_name': 'Shared Stub P5',
                        'provider_kind': 'stub',
                        'models': ['m-decl-fast', 'm-decl-slow'],
                    },
                )
                self.assertEqual(st, 201)

                for off in (
                    {
                        'offering_id': 'off-p5-fast',
                        'provider_id': 'prov-p5-stub',
                        'model_id': 'm-decl-fast',
                        'display_name': 'Declared Fast (Actually Slow)',
                        'model_role': 'text_chat',
                        'priority': 10,
                        'latency_ms_p50': 80,
                    },
                    {
                        'offering_id': 'off-p5-slow',
                        'provider_id': 'prov-p5-stub',
                        'model_id': 'm-decl-slow',
                        'display_name': 'Declared Slow (Actually Fast)',
                        'model_role': 'text_chat',
                        'priority': 20,
                        'latency_ms_p50': 900,
                    },
                ):
                    st, _ = _json_req(app_a, 'POST', '/v1/platform/model-offerings', principal_id='plat-admin', payload=off)
                    self.assertEqual(st, 201)

                st, _ = _json_req(
                    app_a, 'POST', '/v1/platform/routing-rules', principal_id='plat-admin',
                    payload={
                        'rule_id': 'rule-p5-low-lat',
                        'display_name': 'Lowest Latency Rule',
                        'priority': 10,
                        'match': {'task_tag': 'low_lat'},
                        'target_model_role': 'text_chat',
                        'selection_strategy': 'lowest_latency',
                    },
                )
                self.assertEqual(st, 201)

                # 1. Replica A writes 4 latency samples -> Replica B (cold!) immediately converges on live P50!
                for _ in range(4):
                    rt_a._routing_telemetry.record_attempt(
                        offering_id='off-p5-fast',
                        provider_id='prov-p5-stub',
                        model_id='m-decl-fast',
                        latency_ms=1400,
                        success=True,
                    )
                    rt_a._routing_telemetry.record_attempt(
                        offering_id='off-p5-slow',
                        provider_id='prov-p5-stub',
                        model_id='m-decl-slow',
                        latency_ms=35,
                        success=True,
                    )

                st, off_list_b = _json_req(app_b, 'GET', '/v1/platform/model-offerings', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                by_id_b = {o['offering_id']: o for o in off_list_b['items']}
                self.assertEqual(by_id_b['off-p5-fast']['live_telemetry']['observed_latency_ms_p50'], 1400)
                self.assertEqual(by_id_b['off-p5-slow']['live_telemetry']['observed_latency_ms_p50'], 35)

                # Replica B routes lowest_latency directly to off-p5-slow using Replica A's shared telemetry!
                st, _ = _json_req(
                    app_b, 'POST', '/v1/tenants/acme/agent/grants',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p5-b',
                        'allowed_models': ['m-decl-fast', 'm-decl-slow'],
                        'budget_token_limit': 10000,
                        'max_tokens_per_call': 256,
                    },
                )
                self.assertEqual(st, 200)
                st, turn_b = _json_req(
                    app_b, 'POST', '/v1/tenants/acme/agent/turns',
                    principal_id='alice', tenant_id='acme',
                    payload={
                        'grant_id': 'g-p5-b',
                        'work_order_id': 'wo-p5-1',
                        'auto_route': True,
                        'task_tag': 'low_lat',
                        'messages': [{'role': 'user', 'content': 'converged telemetry route'}],
                    },
                )
                self.assertEqual(st, 200)
                self.assertEqual(turn_b['response']['model'], 'm-decl-slow')
                self.assertEqual(turn_b['model_resolution']['offering_id'], 'off-p5-slow')

                # 2. Rebinding offering model_id on Replica A clears shared DB telemetry -> Replica B sees None & anti-orphan holds!
                st, _ = _json_req(
                    app_a, 'PATCH', '/v1/platform/model-offerings/off-p5-fast', principal_id='plat-admin',
                    payload={'expected_version': 1, 'model_id': 'm-decl-slow', 'reason': 'rebind-model'},
                )
                self.assertEqual(st, 200)
                st, off_b_rebound = _json_req(app_b, 'GET', '/v1/platform/model-offerings/off-p5-fast', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertIsNone(off_b_rebound['offering']['live_telemetry'])
                # Late in-flight sample with old model_id must NOT insert orphan snapshot!
                orphan_tel = shared_cp.record_offering_telemetry_sample(
                    'off-p5-fast',
                    provider_id='prov-p5-stub',
                    model_id='m-decl-fast',
                    latency_ms=500,
                    success=True,
                )
                self.assertIsNone(orphan_tel)

                # 3. Zero-PII Routing Analytics (Platform & Tenant isolation, Sig v2, window_hours validation).
                shared_cp.record_routing_decision(
                    tenant_id='acme',
                    principal_id='alice',
                    execution_surface='sse',
                    requested_mode='auto_route',
                    matched_rule_id='rule-p5-low-lat',
                    executed_model_id='m-decl-slow',
                    failover_used=True,
                    executed_latency_ms=80,
                    outcome='succeeded',
                )
                shared_cp.record_routing_decision(
                    tenant_id='acme',
                    principal_id='alice',
                    execution_surface='sync',
                    requested_mode='auto_route',
                    outcome='rejected',
                    error_code='routing-rule-evaluation-failed:no-rule-matched',
                )
                shared_cp.record_routing_decision(
                    tenant_id='beta',
                    principal_id='bob',
                    execution_surface='sync',
                    requested_mode='explicit_model',
                    executed_model_id='m-beta-only',
                    executed_latency_ms=250,
                    outcome='succeeded',
                )

                st, ana_acme = _json_req(
                    app_b, 'GET', '/v1/tenants/acme/routing/analytics?window_hours=24',
                    principal_id='alice', tenant_id='acme',
                )
                self.assertEqual(st, 200)
                a_doc = ana_acme['analytics']
                self.assertEqual(a_doc['tenant_id'], 'acme')
                self.assertEqual(a_doc['window_hours'], 24)
                self.assertEqual(a_doc['total_decisions'], 3)
                self.assertEqual(a_doc['succeeded_count'], 2)
                self.assertEqual(a_doc['rejected_count'], 1)
                self.assertEqual(a_doc['failover_count'], 1)
                self.assertEqual(a_doc['by_rule'][0]['rule_id'], 'rule-p5-low-lat')
                self.assertEqual(a_doc['by_rule'][0]['count'], 2)
                self.assertFalse(any(m['model_id'] == 'm-beta-only' for m in a_doc['by_model']))

                st, ana_plat = _json_req(app_a, 'GET', '/v1/platform/routing-analytics?window_hours=24', principal_id='plat-auditor')
                self.assertEqual(st, 200)
                self.assertEqual(ana_plat['analytics']['total_decisions'], 4)
                self.assertTrue(any(m['model_id'] == 'm-beta-only' for m in ana_plat['analytics']['by_model']))

                # Sig v1 rejected on /routing/analytics (401); invalid window_hours fails closed (400) even when cp=None.
                v1_hdrs = sign_interservice_headers(
                    _TEST_SECRET, 'GET', '/v1/tenants/acme/routing/analytics', b'',
                    extra_headers={'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice'},
                    sig_version=1,
                )
                v1_resp = app_a.handle_request(HttpAdapterRequest('GET', '/v1/tenants/acme/routing/analytics', tuple(v1_hdrs.items()), b''))
                self.assertEqual(v1_resp.status_code, 401)
                st, _ = _json_req(app_a, 'GET', '/v1/platform/routing-analytics?window_hours=9999', principal_id='plat-auditor')
                self.assertEqual(st, 400)
                st, _ = _json_req(app_a, 'GET', '/v1/tenants/acme/routing/analytics?window_hours=0', principal_id='alice', tenant_id='acme')
                self.assertEqual(st, 400)

                fresh_rt = MultiTenantPlatformRuntime(root / 'fresh_p5_no_cp')
                try:
                    with self.assertRaisesRegex(ValueError, 'control-plane-analytics-invalid-window-hours'):
                        fresh_rt.get_tenant_routing_analytics('acme', 'alice', 'acme', window_hours=9999)
                finally:
                    fresh_rt.close()

                # 4. ModelRoutingTelemetry outage backoff & _mutation_gen race guard.
                getter_hits = 0

                def _broken_tel_store() -> Any:
                    nonlocal getter_hits
                    getter_hits += 1
                    raise RuntimeError('pg-telemetry-outage')

                outage_tel = ModelRoutingTelemetry(store_getter=_broken_tel_store, sync_ttl_seconds=60.0)
                self.assertEqual(outage_tel.observed_p50_by_offering(), {})
                self.assertEqual(outage_tel.observed_p50_by_offering(), {})
                self.assertEqual(getter_hits, 1)

                # 5. P1-1: Anti-orphan None from DB must NOT resurrect deleted/rebound offering in local RAM!
                rt_b._routing_telemetry.record_attempt(
                    offering_id='off-p5-fast',
                    provider_id='prov-p5-stub',
                    model_id='m-decl-fast',  # stale model_id after rebind to m-decl-slow
                    latency_ms=999,
                    success=True,
                )
                self.assertIsNone(rt_b._routing_telemetry.offering_snapshot('off-p5-fast'))

                # 6. P1-2: Concurrent forget_offering & out-of-order remote_snap regression guards.
                class _RacyTelStore:
                    def __init__(self) -> None:
                        self.tel: Optional[ModelRoutingTelemetry] = None
                        self.calls = 0

                    def list_offering_telemetry_snapshots(self) -> dict:
                        return {}

                    def record_offering_telemetry_sample(self, oid: str, **kwargs: Any) -> Optional[dict]:
                        self.calls += 1
                        if self.calls == 1 and self.tel is not None:
                            # Forget offering while DB write is in flight.
                            self.tel.forget_offering(oid)
                            return {'provider_id': 'p', 'model_id': 'm', 'samples': [50], 'success_count': 1, 'failure_count': 0, 'failover_in_count': 0}
                        if self.calls == 2:
                            return {'provider_id': 'p', 'model_id': 'm', 'samples': [10, 20], 'success_count': 2, 'failure_count': 0, 'failover_in_count': 0}
                        # Out-of-order older snapshot (total=1 < local total=2) must NOT regress local cache!
                        return {'provider_id': 'p', 'model_id': 'm', 'samples': [999], 'success_count': 1, 'failure_count': 0, 'failover_in_count': 0}

                rtel_store = _RacyTelStore()
                rtel = ModelRoutingTelemetry(store_getter=lambda: rtel_store, sync_ttl_seconds=60.0)
                rtel_store.tel = rtel
                rtel.record_attempt(offering_id='o-race', provider_id='p', model_id='m', latency_ms=50, success=True)
                self.assertIsNone(rtel.offering_snapshot('o-race'))
                rtel.record_attempt(offering_id='o-race', provider_id='p', model_id='m', latency_ms=20, success=True)
                rtel.record_attempt(offering_id='o-race', provider_id='p', model_id='m', latency_ms=999, success=True)
                snap_race = rtel.offering_snapshot('o-race')
                self.assertIsNotNone(snap_race)
                assert snap_race is not None
                self.assertEqual(snap_race['success_count'], 2)

                # 7. P1-3: failover_rate stays in [0.0, 1.0] even when failover attempts fail!
                from veronica.adapters.control_plane_boundary import _aggregate_routing_decision_rows
                agg_fail_fo = _aggregate_routing_decision_rows(
                    [
                        ('sync', 'auto_route', 'r1', 'text_chat', 'm1', True, 40, 'failed'),
                        ('sync', 'auto_route', 'r1', 'text_chat', 'm1', True, 50, 'failed'),
                    ],
                    tenant_id='acme',
                    window_hours=24,
                )
                self.assertEqual(agg_fail_fo['failover_count'], 2)
                self.assertEqual(agg_fail_fo['failover_rate'], 1.0)
                agg_mixed_fo = _aggregate_routing_decision_rows(
                    [
                        ('sync', 'auto_route', 'r1', 'text_chat', 'm1', True, 40, 'succeeded'),
                        ('sync', 'auto_route', 'r1', 'text_chat', 'm1', True, 50, 'failed'),
                    ],
                    tenant_id='acme',
                    window_hours=24,
                )
                self.assertLessEqual(agg_mixed_fo['failover_rate'], 1.0)
                self.assertEqual(agg_mixed_fo['failover_rate'], 1.0)
            finally:
                rt_a.close()
                rt_b.close()
                shared_cp.close()


if __name__ == '__main__':
    unittest.main()
