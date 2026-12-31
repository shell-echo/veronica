"""Wave 4 Part 2 backend remediation regression tests (P2-01, P2-02, P2-03)."""

from __future__ import annotations

import ast
import asyncio
import collections
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import HTTPServer
import http.client
from urllib import error as urlerror, request as urlrequest

import veronica.adapters.control_plane_boundary as cp_boundary
import veronica.adapters.control_plane_contract as cp_contract
import veronica.adapters.control_plane_postgres as cp_postgres
import veronica.adapters.control_plane_sqlite as cp_sqlite
import veronica.adapters.http_boundary as http_boundary
import veronica.adapters.llm_provider_boundary as llm_boundary
import veronica.adapters.office_engine_boundary as office_boundary
import veronica.adapters.storage_backends as storage_backends
import veronica.agent_stream_orchestrator as agent_stream
import veronica.agent_tool_loop as agent_tool
import veronica.agent_turn_fencing as agent_fencing
import veronica.computer_service as computer_service
import veronica.governed_agent_runner as agent_runner
import veronica.openapi_schema as openapi_schema
import veronica.platform_admin_service as platform_admin_service
import veronica.preview_erasure as preview_erasure
import veronica.preview_formats as preview_formats
import veronica.preview_ingest as preview_ingest
import veronica.preview_office_facade as preview_office_facade
import veronica.preview_service as preview_service
import veronica.preview_share_audit as preview_share_audit
import veronica.preview_share_service as preview_share_service
import veronica.runtime_composition as runtime_composition
import veronica.sandbox_service as sandbox_service
import veronica.tenant_authz as tenant_authz
import veronica.tenant_http_router as tenant_http_router
import veronica.tenant_runtime as tenant_runtime
from veronica.governed_registries import (
    FormatRuleDescriptor,
    FormatRuleRegistry,
    GovernanceWhitelistError,
    LlmProviderDescriptor,
    LlmProviderRegistry,
    OfficeEngineDescriptor,
    OfficeEngineRegistry,
    StorageProtocolDescriptor,
    StorageProtocolRegistry,
)
from veronica.preview_contract import PREVIEW_FORMATS


REPO_ROOT = Path(__file__).resolve().parents[2]


class Wave4Part2ArchitectureAndFacadeTests(unittest.TestCase):
    """P2-01: God-file decomposition preserves identity-compatible Façades, zero cycles, and adapter isolation."""

    def test_zero_circular_imports_and_optional_dep_isolation_across_src_veronica(self) -> None:
        src_root = REPO_ROOT / 'src/veronica'
        optional_deps = {'asyncpg', 'cryptography', 'uvicorn', 'PIL', 'pypdf', 'starlette'}

        def mod_name(path: Path) -> str:
            rel = path.relative_to(REPO_ROOT / 'src').with_suffix('')
            parts = list(rel.parts)
            if parts[-1] == '__init__':
                parts.pop()
            return '.'.join(parts)

        all_mods = {mod_name(p): p for p in sorted(src_root.rglob('*.py'))}
        graph: dict[str, set[str]] = collections.defaultdict(set)
        bad_optional: list[tuple[str, str]] = []

        for m, p in all_mods.items():
            tree = ast.parse(p.read_text(encoding='utf-8'), filename=str(p))
            is_adapter = 'adapters' in p.relative_to(src_root).parts
            is_pkg = p.name == '__init__.py'
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.split('.')[0] in optional_deps and not is_adapter:
                            bad_optional.append((str(p), alias.name))
                        if alias.name in all_mods and alias.name != m:
                            graph[m].add(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ''
                    if node.level > 0:
                        pkg_parts = m.split('.') if is_pkg else m.split('.')[:-1]
                        if node.level > 1:
                            pkg_parts = pkg_parts[:-(node.level - 1)]
                        mod = '.'.join(pkg_parts + ([mod] if mod else []))
                    if mod.split('.')[0] in optional_deps and not is_adapter:
                        bad_optional.append((str(p), mod))
                    if mod in all_mods and mod != m:
                        graph[m].add(mod)
                    for alias in node.names:
                        cand = f'{mod}.{alias.name}' if mod else alias.name
                        if cand in all_mods and cand != m:
                            graph[m].add(cand)

        visited: set[str] = set()
        on_stack: set[str] = set()
        stack: list[str] = []
        cycles: list[list[str]] = []

        def dfs(u: str) -> None:
            visited.add(u)
            on_stack.add(u)
            stack.append(u)
            for v in sorted(graph[u]):
                if v not in visited:
                    dfs(v)
                elif v in on_stack:
                    idx = stack.index(v)
                    cycles.append(stack[idx:] + [v])
            stack.pop()
            on_stack.remove(u)

        for m in sorted(all_mods):
            if m not in visited:
                dfs(m)

        self.assertEqual(bad_optional, [], f'Optional deps leaked outside adapters: {bad_optional}')
        self.assertEqual(cycles, [], f'Circular imports detected: {cycles}')

    def test_facade_reexports_preserve_exact_symbol_identity(self) -> None:
        # Control plane decomposition
        self.assertIs(cp_boundary.ControlPlaneStorePort, cp_contract.ControlPlaneStorePort)
        self.assertIs(cp_boundary.ControlPlaneConflictError, cp_contract.ControlPlaneConflictError)
        self.assertIs(cp_boundary.SqliteControlPlaneStore, cp_sqlite.SqliteControlPlaneStore)
        self.assertIs(cp_boundary.PostgresControlPlaneStore, cp_postgres.PostgresControlPlaneStore)

        # Agent runner decomposition
        self.assertTrue(issubclass(agent_runner.GovernedAgentLlmRunner, agent_fencing.AgentTurnFencingMixin))
        self.assertTrue(issubclass(agent_runner.GovernedAgentLlmRunner, agent_tool.AgentToolLoopMixin))
        self.assertTrue(issubclass(agent_runner.GovernedAgentLlmRunner, agent_stream.AgentStreamOrchestratorMixin))
        self.assertIs(agent_runner.GovernedAgentRunner, agent_runner.GovernedAgentLlmRunner)
        self.assertIs(agent_runner.compact_agent_history, agent_fencing.compact_agent_history)
        self.assertIs(agent_runner.verify_agent_audit_snapshot, agent_fencing.verify_agent_audit_snapshot)

        # Preview & share decomposition
        self.assertTrue(issubclass(preview_service.PreviewService, preview_erasure.PreviewErasureMixin))
        self.assertTrue(issubclass(preview_service.PreviewService, preview_ingest.PreviewIngestMixin))
        self.assertTrue(issubclass(preview_service.PreviewService, preview_office_facade.PreviewOfficeFacadeMixin))
        self.assertIs(preview_service.PreparedRangeStream, preview_ingest.PreparedRangeStream)
        self.assertIs(preview_service._PreviewWorkerHolderStore, preview_erasure._PreviewWorkerHolderStore)
        self.assertTrue(issubclass(preview_share_service.PreviewShareService, preview_share_audit.PreviewShareAuditMixin))
        self.assertIs(preview_share_service.ShareAuthRequiredError, preview_share_audit.ShareAuthRequiredError)

        # MultiTenantPlatformRuntime decomposition
        rt_cls = tenant_runtime.MultiTenantPlatformRuntime
        self.assertTrue(issubclass(rt_cls, tenant_authz.TenantAuthzMixin))
        self.assertTrue(issubclass(rt_cls, runtime_composition.RuntimeCompositionMixin))
        self.assertTrue(issubclass(rt_cls, sandbox_service.SandboxServiceMixin))
        self.assertTrue(issubclass(rt_cls, computer_service.ComputerServiceMixin))
        self.assertTrue(issubclass(rt_cls, platform_admin_service.PlatformAdminServiceMixin))
        self.assertIs(tenant_runtime.build_openapi_schema, openapi_schema.build_openapi_schema)
        self.assertIs(tenant_runtime.dispatch_platform_request, platform_admin_service.dispatch_platform_request)
        self.assertIs(tenant_runtime.build_default_llm_provider_from_env, runtime_composition.build_default_llm_provider_from_env)
        self.assertIs(tenant_runtime.is_v2_required_route, tenant_authz.is_v2_required_route)
        self.assertIs(tenant_runtime.DEFAULT_TENANT_HTTP_ROUTER, tenant_http_router.DEFAULT_TENANT_HTTP_ROUTER)


class Wave4Part2DeclarativeRouterAndOpenApiTests(unittest.TestCase):
    """P2-02: Shared declarative TenantHttpRouter drives stdlib HTTP, ASGI, and complete OpenAPI 3.1.0."""

    def test_openapi_covers_all_route_families_and_resolves_every_mutating_schema(self) -> None:
        oa = openapi_schema.build_openapi_schema()
        self.assertEqual(oa['openapi'], '3.1.0')
        self.assertFalse(oa['x-veronica-maturity']['formal_contract_gate_passed'])
        self.assertFalse(oa['x-veronica-maturity']['production_approved'])

        paths = oa['paths']
        schemas = oa['components']['schemas']
        self.assertGreaterEqual(len(paths), 150)

        for required_path in (
            '/v1/tenants/{tenant_id}/preview/resolve',
            '/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/edit',
            '/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/save-as',
            '/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/office-patch',
            '/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/annotations',
            '/v1/tenants/{tenant_id}/preview/shares',
            '/v1/public/shares/{token}',
            '/v1/office/wopi/files/{file_id}',
            '/v1/office/onlyoffice/callback/{file_id}',
            '/v1/tenants/{tenant_id}/projects',
            '/v1/tenants/{tenant_id}/storage/connections',
            '/v1/tenants/{tenant_id}/storage/connections/{connection_id}',
            '/v1/tenants/{tenant_id}/sandbox/connections',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/control',
            '/v1/platform/tenants',
        ):
            self.assertIn(required_path, paths, msg=f'missing route family path: {required_path}')

        # Verify exact verb accuracy against delegated routers (no phantom verbs, no missing verbs)
        methods_of = lambda p: {k for k in paths[p].keys() if k != 'parameters'}
        self.assertEqual(methods_of('/v1/tenants/{tenant_id}/projects/{project_id}/sessions'), {'post'})
        self.assertEqual(methods_of('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/edit'), {'put'})
        self.assertEqual(methods_of('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/save-as'), {'post'})
        self.assertEqual(
            methods_of('/v1/tenants/{tenant_id}/storage/connections/{connection_id}'),
            {'get', 'patch', 'delete'},
        )

        for path_k, item in paths.items():
            for method in ('post', 'delete'):
                if method in item:
                    rb = item[method].get('requestBody')
                    self.assertIsInstance(rb, dict, msg=f'missing requestBody on {method.upper()} {path_k}')
                    ref = rb['content']['application/json']['schema']['$ref']
                    self.assertIn(ref.split('/')[-1], schemas, msg=f'unresolved schema {ref} on {method.upper()} {path_k}')

    def test_router_matches_path_params_and_preserves_stdlib_asgi_parity(self) -> None:
        router = tenant_http_router.DEFAULT_TENANT_HTTP_ROUTER
        m_preview = router.match('POST', '/v1/tenants/acme/preview/descriptors/rep_123/office-patch')
        self.assertIsNotNone(m_preview)
        assert m_preview is not None
        self.assertEqual(m_preview.path_params, {'tenant_id': 'acme', 'representation_id': 'rep_123'})

        m_ctrl = router.match('POST', '/v1/tenants/acme/agent/sessions/s1/computer/control/lease_9/renew')
        self.assertIsNotNone(m_ctrl)
        assert m_ctrl is not None
        self.assertEqual(m_ctrl.path_params['lease_id'], 'lease_9')

        with tempfile.TemporaryDirectory() as tmp:
            rt = tenant_runtime.MultiTenantPlatformRuntime(Path(tmp))
            try:
                asgi_app = http_boundary.MultiTenantAsgiAdapter(rt)
                handler_cls = tenant_runtime._make_multitenant_handler(rt)
                server = HTTPServer(('127.0.0.1', 0), handler_cls)
                port = server.server_address[1]
                t = threading.Thread(target=server.serve_forever, daemon=True)
                t.start()
                try:
                    # 1. Both stdlib HTTP and ASGI serve identical /openapi.json digest
                    with urlrequest.urlopen(f'http://127.0.0.1:{port}/openapi.json', timeout=5) as resp:
                        http_oa = json.loads(resp.read().decode('utf-8'))
                    asgi_oa_resp = asgi_app.handle_request(http_boundary.HttpAdapterRequest('GET', '/openapi.json'))
                    asgi_oa = json.loads(asgi_oa_resp.body.decode('utf-8'))
                    self.assertEqual(http_oa, asgi_oa)

                    # 2. Both stdlib HTTP and ASGI return 404 (not 401) for unknown GET path without caller headers
                    with self.assertRaises(urlerror.HTTPError) as ctx:
                        urlrequest.urlopen(f'http://127.0.0.1:{port}/v1/tenants/acme/does-not-exist', timeout=5)
                    self.assertEqual(ctx.exception.code, 404)
                    asgi_404 = asgi_app.handle_request(
                        http_boundary.HttpAdapterRequest('GET', '/v1/tenants/acme/does-not-exist')
                    )
                    self.assertEqual(asgi_404.status_code, 404)

                    # 3. Both stdlib HTTP and ASGI return 200 on routed GET /workorders with caller headers
                    hdrs = {'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice'}
                    req = urlrequest.Request(f'http://127.0.0.1:{port}/v1/tenants/acme/workorders', headers=hdrs)
                    with urlrequest.urlopen(req, timeout=5) as resp:
                        http_wo = json.loads(resp.read().decode('utf-8'))
                    asgi_wo_resp = asgi_app.handle_request(
                        http_boundary.HttpAdapterRequest('GET', '/v1/tenants/acme/workorders', headers=tuple(hdrs.items()))
                    )
                    self.assertEqual(asgi_wo_resp.status_code, 200)
                    self.assertEqual(http_wo, json.loads(asgi_wo_resp.body.decode('utf-8')))

                    # 4. Both stdlib HTTP and ASGI return 405 for unsupported DELETE path
                    del_req = urlrequest.Request(
                        f'http://127.0.0.1:{port}/v1/tenants/acme/workorders',
                        method='DELETE',
                        headers=hdrs,
                    )
                    with self.assertRaises(urlerror.HTTPError) as del_ctx:
                        urlrequest.urlopen(del_req, timeout=5)
                    self.assertEqual(del_ctx.exception.code, 405)
                    asgi_405 = asgi_app.handle_request(
                        http_boundary.HttpAdapterRequest('DELETE', '/v1/tenants/acme/workorders', headers=tuple(hdrs.items()))
                    )
                    self.assertEqual(asgi_405.status_code, 405)

                    # 5. Edge-case parity across stdlib HTTP and ASGI (malformed queries, MCP 202, JSON/bool validation, upload guards)
                    edge_cases = [
                        ('GET', '/v1/tenants/acme/sandbox/interaction-policy?app_id=', b'', 400),
                        ('GET', '/v1/tenants/acme/routing/decisions?limit=abc', b'', 400),
                        ('GET', '/v1/tenants/acme/routing/analytics?window_hours=xyz', b'', 400),
                        ('GET', '/v1/tenants/acme/agent/sessions/s1/computer/timeline?after_seq=nan', b'', 400),
                        ('POST', '/v1/tenants/acme/mcp', json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}).encode(), 202),
                        ('PUT', '/v1/tenants/acme/sandbox/interaction-policy', b'not-json', 400),
                        ('PUT', '/v1/tenants/acme/sandbox/interaction-policy', b'[1,2,3]', 400),
                        ('POST', '/v1/tenants/acme/workorders/wo1/steps/s1', b'{"cross_tenant":"true"}', 400),
                        ('POST', '/v1/tenants/acme/agent/sessions/s1/uploads', b'{}', 401),
                        ('DELETE', '/v1/tenants/acme/agent/sessions/s1/uploads/u1', b'{}', 401),
                        ('POST', '/v1/tenants/acme/agent/sessions/s1/uploads', b'{"pad":"' + b'a' * 65530 + b'"}', 413),
                    ]
                    for method, path, body, expected_status in edge_cases:
                        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                        conn.request(method, path, body=body, headers=hdrs)
                        hresp = conn.getresponse()
                        hbody = hresp.read()
                        hstatus = hresp.status
                        hhdrs = {k.lower(): v for k, v in hresp.getheaders()}
                        conn.close()

                        aresp = asgi_app.handle_request(
                            http_boundary.HttpAdapterRequest(method, path, headers=tuple(hdrs.items()), body=body)
                        )
                        ahdrs = {k.lower(): v for k, v in aresp.headers}
                        self.assertEqual(hstatus, expected_status, f'HTTP {method} {path}')
                        self.assertEqual(aresp.status_code, expected_status, f'ASGI {method} {path}')
                        self.assertEqual(hbody, aresp.body, f'body parity mismatch for {method} {path}')
                        if expected_status == 202:
                            self.assertEqual(hbody, b'')
                            self.assertEqual(hhdrs.get('mcp-protocol-version'), ahdrs.get('mcp-protocol-version'))
                            self.assertTrue(bool(hhdrs.get('mcp-protocol-version')))
                finally:
                    server.shutdown()
                    server.server_close()
                    t.join(timeout=3)
            finally:
                rt.close()


class Wave4Part2GovernedRegistriesTests(unittest.TestCase):
    """P2-03: Whitelist-governed OfficeEngine, StorageProtocol, LlmProvider, and FormatRule registries."""

    def test_office_engine_registry_enforces_whitelist_and_honest_maturity(self) -> None:
        reg = office_boundary.get_office_engine_registry()
        self.assertIsNotNone(reg.resolve_adapter('collabora_wopi'))
        self.assertIsNotNone(reg.resolve_adapter('onlyoffice'))
        wps_desc = reg.require('wps_weboffice')
        self.assertEqual(wps_desc.honest_maturity, 'prototype_launch_only')
        self.assertFalse(wps_desc.supports_edit)
        self.assertFalse(wps_desc.production_approved)

        fresh = OfficeEngineRegistry()
        with self.assertRaises(GovernanceWhitelistError):
            fresh.register_descriptor(OfficeEngineDescriptor(provider='rogue_engine'))
        with self.assertRaises(GovernanceWhitelistError):
            fresh.register_descriptor(OfficeEngineDescriptor(provider='collabora_wopi', production_approved=True))

    def test_storage_protocol_registry_enforces_whitelist_and_oss_fail_closed(self) -> None:
        reg = storage_backends.get_storage_protocol_registry()
        oss = reg.require('oss')
        self.assertFalse(oss.supports_conditional_write_default)
        self.assertFalse(oss.supports_create_only_default)
        self.assertTrue(reg.require('s3').supports_conditional_write_default)
        self.assertEqual(reg.require('gcs').auth_scheme, 'gcs_bearer')
        self.assertEqual(reg.require('nfs').backend_kind, 'cloud_fs')

        fresh = StorageProtocolRegistry()
        with self.assertRaises(GovernanceWhitelistError):
            fresh.register_descriptor(
                StorageProtocolDescriptor(provider='ftp_untrusted', backend_kind='object_storage', auth_scheme='none')
            )
        with self.assertRaises(GovernanceWhitelistError):
            fresh.register_descriptor(
                StorageProtocolDescriptor(provider='s3', backend_kind='cloud_fs', auth_scheme='posix_fd')
            )

    def test_llm_provider_registry_enforces_whitelist_and_builds_adapter(self) -> None:
        reg = llm_boundary.get_llm_provider_registry()
        self.assertEqual(reg.list_keys(), ('openai_compat', 'stub'))
        self.assertTrue(reg.require('openai_compat').requires_safe_egress)
        stub = reg.build_adapter('stub', {'provider_id': 'reg-stub'})
        self.assertIsInstance(stub, llm_boundary.DeterministicStubLlmAdapter)

        fresh = LlmProviderRegistry()
        with self.assertRaises(GovernanceWhitelistError):
            fresh.register_descriptor(
                LlmProviderDescriptor(provider_kind='unapproved_sdk', adapter_factory=lambda _r: None)
            )

    def test_format_rule_registry_covers_all_20_governed_formats(self) -> None:
        from veronica.office_ooxml_patch import SUPPORTED_PATCH_OPERATIONS

        reg = preview_formats.get_format_rule_registry()
        self.assertEqual(set(reg.list_keys()), set(PREVIEW_FORMATS))
        self.assertEqual(len(reg), 20)
        self.assertTrue(reg.require('docx').writable_office)
        for fmt in ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'):
            self.assertTrue(reg.require(fmt).writable_office)
        for readonly_fmt in ('image', 'pdf', 'video', 'audio', 'binary'):
            self.assertFalse(reg.require(readonly_fmt).writable_office)
        self.assertEqual(reg.resolve_by_extension('.xlsx').format, 'xlsx')  # type: ignore[union-attr]
        self.assertEqual(reg.representation_profile('video')[0], 'range_stream')
        # Canonical structured patch operation names must match office_ooxml_patch.SUPPORTED_PATCH_OPERATIONS
        for fmt, expected_ops in SUPPORTED_PATCH_OPERATIONS.items():
            self.assertEqual(reg.require(fmt).structured_patch_operations, expected_ops)
        for odf in ('odt', 'odp', 'ods'):
            self.assertEqual(reg.require(odf).structured_patch_operations, ())

        fresh = FormatRuleRegistry()
        fresh.register_descriptor(
            FormatRuleDescriptor(
                format='text',
                default_mime='text/plain',
                extensions=('txt', 'log'),
                default_transport='inline',
                default_isolation_tier='trusted_ui',
                default_edit_mode='direct_text',
            )
        )
        self.assertIsNotNone(fresh.resolve_by_extension('.log'))
        # Replacing descriptor must prune stale extensions cleanly
        fresh.register_descriptor(
            FormatRuleDescriptor(
                format='text',
                default_mime='text/plain',
                extensions=('txt',),
                default_transport='inline',
                default_isolation_tier='trusted_ui',
                default_edit_mode='direct_text',
            ),
            replace=True,
        )
        self.assertIsNone(fresh.resolve_by_extension('.log'))
        self.assertIsNotNone(fresh.resolve_by_extension('.txt'))
        with self.assertRaises(GovernanceWhitelistError):
            fresh.register_descriptor(
                FormatRuleDescriptor(
                    format='exe_payload',
                    default_mime='application/octet-stream',
                    extensions=('exe',),
                    default_transport='derived_artifact',
                    default_isolation_tier='trusted_ui',
                    default_edit_mode='none',
                )
            )


if __name__ == '__main__':
    unittest.main()
