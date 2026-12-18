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


if __name__ == '__main__':
    unittest.main()
