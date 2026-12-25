"""Unit tests for multi-tenant Veronica Projects domain, SQLite store, CAS, tombstones, and HTTP router."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from veronica.adapters.project_store import (
    ProjectConflictError,
    SqliteProjectStore,
)
from veronica.project_http_router import handle_project_route
from veronica.projects import render_project_system_context


class ProjectsBackendTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / 'projects.sqlite'
        self.store = SqliteProjectStore(self.db_path)

    def tearDown(self) -> None:
        self.store.close()
        self._tmp.cleanup()

    def test_crud_cas_and_tenant_principal_isolation(self) -> None:
        p = self.store.create_project(
            tenant_id='acme',
            owner_principal_id='alice',
            name='Q4 Financial Review',
            description='Board reporting and spreadsheet models',
            accent='emerald',
            instructions='Always verify numbers against source tables and cite units.',
            capability_ids=['data-analysis', 'slide-deck'],
            knowledge_notes=[{'note_id': 'n1', 'title': 'FY26 Calendar', 'content': 'Fiscal year ends Dec 31.'}],
        )
        self.assertEqual(p.version, 1)
        self.assertEqual(p.capability_ids, ('data-analysis', 'slide-deck'))
        self.assertEqual(len(p.knowledge_notes), 1)

        # Cross-tenant and cross-principal isolation
        self.assertIsNone(self.store.get_project(tenant_id='other', owner_principal_id='alice', project_id=p.project_id))
        self.assertIsNone(self.store.get_project(tenant_id='acme', owner_principal_id='bob', project_id=p.project_id))
        self.assertEqual(self.store.list_projects(tenant_id='acme', owner_principal_id='bob'), [])

        # CAS update succeeds on version=1 and fails on stale version=1
        updated = self.store.update_project(
            tenant_id='acme',
            owner_principal_id='alice',
            project_id=p.project_id,
            expected_version=1,
            instructions='Updated instruction set',
        )
        self.assertEqual(updated.version, 2)
        with self.assertRaises(ProjectConflictError):
            self.store.update_project(
                tenant_id='acme',
                owner_principal_id='alice',
                project_id=p.project_id,
                expected_version=1,
                name='Stale overwrite',
            )

        # Context rendering respects every max_chars budget including small values (P3-01)
        for budget in (0, 1, 10, 15, 16, 17, 64, 6000):
            rendered = render_project_system_context(updated, max_chars=budget)
            self.assertLessEqual(len(rendered), budget)

    def test_duplicate_create_rolls_back_write_lock_for_second_connection(self) -> None:
        # P1-02: Failed duplicate create must roll back immediately so a second connection can write!
        self.store.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_dup', name='First')
        with self.assertRaises(ProjectConflictError):
            self.store.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_dup', name='Dup')
        self.assertFalse(self.store._conn.in_transaction)

        store2 = SqliteProjectStore(self.db_path)
        try:
            other = store2.create_project(tenant_id='acme', owner_principal_id='alice', project_id='proj_second', name='Second')
            self.assertEqual(other.project_id, 'proj_second')
        finally:
            store2.close()

    def test_delete_cas_and_tombstone_prevent_aba_recreation(self) -> None:
        # P1-03: DELETE respects expected_version and tombstones project_id so ABA recreation is rejected.
        st, p = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects',
            body={'project_id': 'proj_aba', 'name': 'Original'},
        )
        self.assertEqual(st, 201)
        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='PATCH', subpath='/projects/proj_aba',
            body={'expected_version': 1, 'name': 'Renamed'},
        )
        self.assertEqual(st, 200)

        # Stale DELETE fails with 409
        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='DELETE', subpath='/projects/proj_aba',
            query_params={'expected_version': '1'},
        )
        self.assertEqual(st, 409)

        # Matching DELETE succeeds
        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='DELETE', subpath='/projects/proj_aba',
            query_params={'expected_version': '2'},
        )
        self.assertEqual(st, 200)

        # Recreating the same project_id is blocked (prevents version=1 ABA overwrite!)
        st, err = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects',
            body={'project_id': 'proj_aba', 'name': 'Recreated'},
        )
        self.assertEqual(st, 409)
        self.assertEqual(err['error'], 'project-id-tombstoned')

    def test_malformed_double_slash_path_cannot_delete_project_named_sessions(self) -> None:
        # P1-04: DELETE /projects//sessions must return 400 and NEVER delete project `sessions`!
        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects',
            body={'project_id': 'sessions', 'name': 'Sessions Project'},
        )
        self.assertEqual(st, 201)
        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='DELETE', subpath='/projects//sessions',
        )
        self.assertEqual(st, 400)
        still_there = self.store.get_project(tenant_id='acme', owner_principal_id='alice', project_id='sessions')
        self.assertIsNotNone(still_there)

    def test_strict_json_types_and_session_verifier(self) -> None:
        # P2-08: Reject non-list capability_ids ("abc" or int) and bad note timestamps cleanly with 400
        for bad_caps in ('abc', 123, {'a': 1}):
            st, _ = handle_project_route(
                store=self.store, tenant_id='acme', principal_id='alice',
                method='POST', subpath='/projects',
                body={'name': 'Bad Caps', 'capability_ids': bad_caps},
            )
            self.assertEqual(st, 400)

        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects',
            body={'name': 'Bad Note', 'knowledge_notes': [{'title': 'T', 'updated_at': True}]},
        )
        self.assertEqual(st, 400)

        # P2-07: session_verifier blocks binding non-existent/unauthorized sessions
        st, p = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects', body={'name': 'Verified'},
        )
        self.assertEqual(st, 201)
        st, _ = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath=f"/projects/{p['project_id']}/sessions",
            body={'session_id': 'sess-foreign'},
            session_verifier=lambda tid, pid, sid: sid == 'sess-owned',
        )
        self.assertEqual(st, 404)

    def test_session_rebind_increments_versions_on_both_projects_and_router_dispatch(self) -> None:
        _, p1 = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects', body={'name': 'Alpha', 'accent': 'blue'},
        )
        _, p2 = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath='/projects', body={'name': 'Beta', 'accent': 'violet'},
        )

        st, b1 = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath=f"/projects/{p1['project_id']}/sessions",
            body={'session_id': 'sess-001'},
        )
        self.assertEqual(st, 200)
        self.assertEqual(b1['version'], 2)
        self.assertEqual(b1['session_ids'], ['sess-001'])

        # Rebind from Alpha -> Beta increments both Alpha (2 -> 3) and Beta (1 -> 2)
        st, b2 = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='POST', subpath=f"/projects/{p2['project_id']}/sessions",
            body={'session_id': 'sess-001'},
        )
        self.assertEqual(st, 200)
        self.assertEqual(b2['version'], 2)
        self.assertEqual(b2['session_ids'], ['sess-001'])

        st, p1_after = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='GET', subpath=f"/projects/{p1['project_id']}",
        )
        self.assertEqual(st, 200)
        self.assertEqual(p1_after['session_ids'], [])
        self.assertEqual(p1_after['version'], 3)

        # Unbind increments Beta (2 -> 3)
        st, b2_after = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='DELETE', subpath=f"/projects/{p2['project_id']}/sessions/sess-001",
        )
        self.assertEqual(st, 200)
        self.assertEqual(b2_after['session_ids'], [])
        self.assertEqual(b2_after['version'], 3)

        # Archive Beta using current version=3
        st, arch = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='PATCH', subpath=f"/projects/{p2['project_id']}",
            body={'expected_version': 3, 'state': 'archived'},
        )
        self.assertEqual(st, 200)
        self.assertEqual(arch['state'], 'archived')

        st, active_list = handle_project_route(
            store=self.store, tenant_id='acme', principal_id='alice',
            method='GET', subpath='/projects',
        )
        self.assertEqual(st, 200)
        self.assertEqual([x['project_id'] for x in active_list['items']], [p1['project_id']])


class TestProjectsRuntimeAndHttpTransports(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_projects_end_to_end_over_native_http_and_asgi(self) -> None:
        import json
        import threading
        from urllib import error as urlerror, request as urlrequest

        from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
        from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
        from veronica.http_server import _VeronicaThreadingHTTPServer
        from veronica.multi_process_topology import InterserviceAuthVerifier
        from veronica.preview_worker_service import sign_worker_dispatch_headers
        from veronica.tenant_runtime import MultiTenantPlatformRuntime, _make_multitenant_handler

        secret = 'test-projects-hmac-secret-32-bytes'
        rt = MultiTenantPlatformRuntime(self.root / 'rt')
        verifier_http = InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
        srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), _make_multitenant_handler(rt, hmac_verifier=verifier_http))
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        verifier_asgi = HmacSignatureAdapter(InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore()))
        asgi = MultiTenantAsgiAdapter(rt, signature_verifier=verifier_asgi)

        def _http(method: str, path: str, body: dict | None = None, *, tenant: str = 'acme', principal: str = 'alice'):
            raw = json.dumps(body).encode('utf-8') if body is not None else b''
            bound = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
            hdrs = sign_worker_dispatch_headers(secret=secret, method=method, path=path, body=raw, bound_headers=bound)
            if raw:
                hdrs['Content-Type'] = 'application/json'
            req = urlrequest.Request(f'http://127.0.0.1:{port}{path}', data=raw if raw else None, headers=hdrs, method=method)
            try:
                with urlrequest.urlopen(req, timeout=10) as resp:
                    payload = resp.read()
                    return resp.status, (json.loads(payload.decode('utf-8')) if payload else None)
            except urlerror.HTTPError as e:
                try:
                    payload = e.read()
                    return e.code, (json.loads(payload.decode('utf-8')) if payload else None)
                finally:
                    e.close()

        def _asgi(method: str, path: str, body: dict | None = None, *, tenant: str = 'acme', principal: str = 'alice'):
            raw = json.dumps(body).encode('utf-8') if body is not None else b''
            bound = {'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal}
            hdrs = sign_worker_dispatch_headers(secret=secret, method=method, path=path, body=raw, bound_headers=bound)
            if raw:
                hdrs['Content-Type'] = 'application/json'
            resp = asgi.handle_request(
                HttpAdapterRequest(
                    method=method,
                    path=path,
                    headers=tuple(hdrs.items()),
                    body=raw,
                )
            )
            return resp.status_code, (json.loads(resp.body.decode('utf-8')) if resp.body else None)

        try:
            # 1) Create via native HTTP
            st, created = _http('POST', '/v1/tenants/acme/projects', {
                'name': 'Q2 Launch',
                'description': 'Launch readiness',
                'accent': 'emerald',
                'instructions': 'Cite every metric.',
            })
            self.assertEqual(st, 201)
            pid = created['project_id']
            self.assertEqual(created['version'], 1)

            # 2) List via ASGI sees the same SQLite-backed project
            st, listed = _asgi('GET', '/v1/tenants/acme/projects')
            self.assertEqual(st, 200)
            self.assertEqual([item['project_id'] for item in listed['items']], [pid])

            # 3) Cross-tenant access fails closed with 403 on BOTH transports
            st_http_403, _ = _http('GET', '/v1/tenants/acme/projects', tenant='other', principal='alice')
            st_asgi_403, _ = _asgi('GET', '/v1/tenants/acme/projects', tenant='other', principal='alice')
            self.assertEqual(st_http_403, 403)
            self.assertEqual(st_asgi_403, 403)

            # 4) PATCH over native HTTP (stale version -> 409, valid version -> 200)
            st_409, _ = _http('PATCH', f'/v1/tenants/acme/projects/{pid}', {'expected_version': 99, 'name': 'Stale'})
            self.assertEqual(st_409, 409)
            st_patch, updated = _http('PATCH', f'/v1/tenants/acme/projects/{pid}', {'expected_version': 1, 'name': 'Q2 Launch Updated'})
            self.assertEqual(st_patch, 200)
            self.assertEqual(updated['name'], 'Q2 Launch Updated')
            self.assertEqual(updated['version'], 2)

            # 5) Bind nonexistent session rejected with 404 by real session_verifier
            st_missing_sess, _ = _http('POST', f'/v1/tenants/acme/projects/{pid}/sessions', {'session_id': 'sess-does-not-exist'})
            self.assertEqual(st_missing_sess, 404)

            # 6) Create a real owned session and bind/unbind it over native HTTP + ASGI
            rt.issue_agent_grant(
                'acme', 'alice', 'acme',
                {'grant_id': 'g-proj-test', 'principal_id': 'alice', 'allowed_models': ['m'], 'budget_token_limit': 10000},
            )
            sess = rt.create_agent_session(
                'acme', 'alice', 'acme',
                {'session_id': 'sess-launch-001', 'grant_id': 'g-proj-test'},
            )
            sid = sess['session_id']
            st_bind, bound_proj = _http('POST', f'/v1/tenants/acme/projects/{pid}/sessions', {'session_id': sid})
            self.assertEqual(st_bind, 200)
            self.assertEqual(bound_proj['session_ids'], [sid])
            self.assertEqual(bound_proj['version'], 3)

            # Another principal cannot bind alice's session into bob's project
            st_bob, bob_proj = _asgi('POST', '/v1/tenants/acme/projects', {'name': 'Bob Space'}, principal='bob')
            self.assertEqual(st_bob, 201)
            st_steal, _ = _asgi(
                'POST',
                f"/v1/tenants/acme/projects/{bob_proj['project_id']}/sessions",
                {'session_id': sid},
                principal='bob',
            )
            self.assertEqual(st_steal, 404)

            # Unbind via native HTTP DELETE
            st_unbind, unbound = _http('DELETE', f'/v1/tenants/acme/projects/{pid}/sessions/{sid}')
            self.assertEqual(st_unbind, 200)
            self.assertEqual(unbound['session_ids'], [])
            self.assertEqual(unbound['version'], 4)

            # 7) Malformed double-slash path rejected fail-closed with 400 on BOTH transports
            st_bad_http, _ = _http('DELETE', '/v1/tenants/acme/projects//sessions')
            st_bad_asgi, _ = _asgi('DELETE', '/v1/tenants/acme/projects//sessions')
            self.assertEqual(st_bad_http, 400)
            self.assertEqual(st_bad_asgi, 400)

            # 8) HEAD returns 405 with empty body on BOTH transports
            st_head_http, body_head_http = _http('HEAD', '/v1/tenants/acme/projects')
            st_head_asgi, body_head_asgi = _asgi('HEAD', '/v1/tenants/acme/projects')
            self.assertEqual(st_head_http, 405)
            self.assertIsNone(body_head_http)
            self.assertEqual(st_head_asgi, 405)
            self.assertIsNone(body_head_asgi)

            # 9) Delete via native HTTP DELETE with CAS
            st_del_409, _ = _http('DELETE', f'/v1/tenants/acme/projects/{pid}?expected_version=1')
            self.assertEqual(st_del_409, 409)
            st_del, del_res = _http('DELETE', f'/v1/tenants/acme/projects/{pid}?expected_version=4')
            self.assertEqual(st_del, 200)
            self.assertTrue(del_res['ok'])
            self.assertEqual(del_res['project_id'], pid)

            # 10) Pagination integer overflow returns 400 instead of SQLite OverflowError
            st_ovf, ovf_body = _asgi('GET', '/v1/tenants/acme/projects?offset=9223372036854775808')
            self.assertEqual(st_ovf, 400)
            self.assertEqual(ovf_body['error'], 'project-invalid-offset')

            # 11) >64 KiB valid payload (within 256 KiB project limit) accepted over native HTTP
            large_notes = [
                {'note_id': f'note-{i:02d}', 'title': f'Note {i}', 'content': 'x' * 3900}
                for i in range(18)
            ]
            st_large, large_proj = _http('POST', '/v1/tenants/acme/projects', {
                'name': 'Large Knowledge Base',
                'knowledge_notes': large_notes,
            })
            self.assertEqual(st_large, 201)
            self.assertEqual(len(large_proj['knowledge_notes']), 18)
        finally:
            srv.shutdown()
            srv.server_close()
            rt.close()

    def test_asgi_entrypoint_percent3f_large_body_lifecycle_and_closed_runtime(self) -> None:
        import asyncio
        import json

        from veronica.adapters.http_boundary import MultiTenantAsgiAdapter
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        rt = MultiTenantPlatformRuntime(self.root / 'rt_asgi_sec', require_registered_tenant=True)
        cp = rt._get_control_plane_store(create=True)
        assert cp is not None
        cp.create_tenant(
            tenant_id='acme',
            display_name='Acme',
            actor='plat-admin',
            request_digest='a' * 64,
        )
        asgi = MultiTenantAsgiAdapter(rt)

        async def _call_asgi(
            method: str,
            path: str,
            *,
            raw_path: bytes | None = None,
            query_string: bytes = b'',
            body: bytes = b'',
            tenant: str = 'acme',
            principal: str = 'alice',
        ) -> tuple[int, dict | None]:
            sent = False

            async def _receive():
                nonlocal sent
                if not sent:
                    sent = True
                    return {'type': 'http.request', 'body': body, 'more_body': False}
                return {'type': 'http.request', 'body': b'', 'more_body': False}

            status_holder: list[int] = []
            chunks: list[bytes] = []

            async def _send(msg):
                if msg['type'] == 'http.response.start':
                    status_holder.append(int(msg['status']))
                elif msg['type'] == 'http.response.body':
                    chunks.append(msg.get('body', b''))

            scope = {
                'type': 'http',
                'method': method,
                'path': path,
                'query_string': query_string,
                'headers': [
                    (b'x-veronica-tenant-id', tenant.encode('ascii')),
                    (b'x-veronica-principal-id', principal.encode('ascii')),
                    (b'content-type', b'application/json'),
                ],
            }
            if raw_path is not None:
                scope['raw_path'] = raw_path
            await asgi(scope, _receive, _send)
            raw_resp = b''.join(chunks)
            return status_holder[0], (json.loads(raw_resp.decode('utf-8')) if raw_resp else None)

        try:
            # Create project 'sample' with >64 KiB body via real ASGI entrypoint
            large_body = json.dumps({
                'project_id': 'sample',
                'name': 'Sample Space',
                'knowledge_notes': [
                    {'note_id': f'n-{i:02d}', 'title': f'N {i}', 'content': 'y' * 3900}
                    for i in range(18)
                ],
            }).encode('utf-8')
            self.assertGreater(len(large_body), 65536)
            st_c, _ = asyncio.run(_call_asgi('POST', '/v1/tenants/acme/projects', body=large_body))
            self.assertEqual(st_c, 201)

            # Percent-encoded %3F in path MUST NOT split as query and delete 'sample'
            st_p3f, _ = asyncio.run(_call_asgi(
                'DELETE',
                '/v1/tenants/acme/projects/sample?other',
                raw_path=b'/v1/tenants/acme/projects/sample%3Fother',
            ))
            self.assertIn(st_p3f, (400, 404))
            st_p3f_no_raw, _ = asyncio.run(_call_asgi('DELETE', '/v1/tenants/acme/projects/sample?other'))
            self.assertIn(st_p3f_no_raw, (400, 404))

            # Verify 'sample' still exists
            st_g, got = asyncio.run(_call_asgi('GET', '/v1/tenants/acme/projects/sample'))
            self.assertEqual(st_g, 200)
            self.assertEqual(got['project_id'], 'sample')

            # Unregistered tenant returns 404 (not unhandled ControlPlaneNotFoundError)
            st_unreg, _ = asyncio.run(_call_asgi('GET', '/v1/tenants/ghost/projects', tenant='ghost'))
            self.assertEqual(st_unreg, 404)

            # Suspended tenant returns 423 (preserving TenantSuspendedError HTTP status)
            cp.transition_tenant(
                tenant_id='acme',
                expected_version=1,
                target_state='suspended',
                actor='plat-admin',
                reason='maintenance',
                request_digest='b' * 64,
            )
            st_susp, _ = asyncio.run(_call_asgi('POST', '/v1/tenants/acme/projects', body=b'{"name":"X"}'))
            self.assertEqual(st_susp, 423)

            # Archived tenant returns 410 (preserving TenantArchivedError HTTP status)
            cp.transition_tenant(
                tenant_id='acme',
                expected_version=2,
                target_state='archived',
                actor='plat-admin',
                reason='retired',
                request_digest='c' * 64,
            )
            st_arch, _ = asyncio.run(_call_asgi('GET', '/v1/tenants/acme/projects'))
            self.assertEqual(st_arch, 410)
        finally:
            rt.close()

        # After runtime.close(), project requests fail closed and never reopen project_store
        st_closed, _ = asyncio.run(_call_asgi('GET', '/v1/tenants/acme/projects'))
        self.assertGreaterEqual(st_closed, 500)
        self.assertIsNone(rt._project_store)


if __name__ == '__main__':
    unittest.main()
