"""Unit tests for admin-configurable model/provider icons across Control Plane & Routing Catalog."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import threading
import unittest

from veronica.adapters import HmacSignatureAdapter, MultiTenantAsgiAdapter
from veronica.adapters.control_plane_boundary import (
    BUILTIN_MODEL_ICON_KEYS,
    SqliteControlPlaneStore,
    validate_model_icon,
)
from veronica.adapters.control_plane_postgres import PostgresControlPlaneStore
from veronica.adapters.control_plane_sqlite import CONTROL_PLANE_DB_DIRNAME, CONTROL_PLANE_DB_FILENAME
from veronica.adapters.rbac_boundary import StaticPlatformAdminPolicy, StaticTenantRbacPolicy
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class ModelIconValidationTests(unittest.TestCase):
    def test_accepts_empty_and_curated_presets(self) -> None:
        self.assertEqual(validate_model_icon(None), '')
        self.assertEqual(validate_model_icon(''), '')
        self.assertEqual(validate_model_icon('   '), '')
        for key in BUILTIN_MODEL_ICON_KEYS:
            self.assertEqual(validate_model_icon(key), key)
            self.assertEqual(validate_model_icon(key.upper()), key)
        self.assertEqual(validate_model_icon('  DeepSeek-Reasoner  '), 'deepseek-reasoner')

    def test_accepts_safe_https_and_same_origin_raster_urls(self) -> None:
        valid_urls = [
            'https://cdn.example.com/icons/deepseek.png',
            'https://assets.example.org/models/gpt.webp?v=2',
            'https://example.com/a/b/logo.JPG',
            'https://example.com/icon.avif',
            'https://example.com/favicon.ico',
            'https://example.com/anim.gif',
            'https://example.com/photo.jpeg',
            '/icons/deepseek.png',
            '/assets/models/custom.webp?cache=1',
            'https://[fe8::1]/icon.png',
            'https://[::ffff:8.8.8.8]/icon.png',
        ]
        for url in valid_urls:
            self.assertEqual(validate_model_icon(url), url, msg=f'expected valid: {url}')

    def test_rejects_unsafe_schemes_svg_traversal_and_malformed_inputs(self) -> None:
        invalid_cases = [
            123,
            True,
            False,
            ['deepseek'],
            {'icon': 'deepseek'},
            'unknown-brand-xyz',
            'javascript:alert(1)',
            'javascript://example.com/a.png',
            'data:image/png;base64,iVBORw0KGgo=',
            'vbscript:msgbox(1)',
            'http://example.com/icon.png',
            'http://127.0.0.1:8080/icon.png',
            'https:example.com/icon.png',
            'file:///etc/passwd.png',
            'blob:https://example.com/abc.png',
            '//evil.example.com/icon.png',
            'https://example.com/icon.svg',
            'https://example.com/icon.svgz',
            '/icons/vector.svg',
            'https://example.com/icon',
            'https://example.com/page.html',
            '/../etc/passwd.png',
            '/icons/./a.png',
            '/icons/%2e%2e/a.png',
            '/icons/%2e/a.png',
            '/icons/%2f/a.png',
            '/icons/%zz/a.png',
            'https://example.com/icons/../secret.png',
            'https://example.com/icons/./a.png',
            'https://example.com/icons/%2e%2e/secret.png',
            'https://example.com/%zz/a.png',
            'https://user:pass@example.com/a.png',
            'https://@example.com/a.png',
            'https://:@example.com/a.png',
            'https://example.com/a.png#frag',
            'https://example.com/a.png#',
            '/icons/a.png#frag',
            '/icons/a.png#',
            'https://example.com/a\nb.png',
            'https://example.com/a b.png',
            'deepseek\x00',
            '/icons\\a.png',
            'https://example.com/\\a.png',
            'https://169.254.169.254/latest/meta.png',
            'https://2852039166/icon.png',
            'https://0xa9.0xfe.0xa9.0xfe/icon.png',
            'https://0251.0376.0251.0376/icon.png',
            'https://169.254.43518/icon.png',
            'https://0.0.0.0/a.png',
            'https://0.1.2.3/a.png',
            'https://224.0.0.1/a.png',
            'https://[fe80::1]/icon.png',
            'https://[ff02::1]/icon.png',
            'https://[::]/icon.png',
            'https://[::ffff:169.254.169.254]/icon.png',
            'https://[::ffff:0.0.0.0]/icon.png',
            'https://[::ffff:0.1.2.3]/icon.png',
            'https://[::ffff:224.0.0.1]/icon.png',
            'https://example.com/' + ('a' * 505) + '.png',
        ]
        for bad in invalid_cases:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_model_icon(bad)


class ModelIconSqliteMigrationAndCrudTests(unittest.TestCase):
    def test_auto_migrates_legacy_sqlite_schema_without_icon_columns(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cp_dir = Path(td) / CONTROL_PLANE_DB_DIRNAME
            cp_dir.mkdir(parents=True, exist_ok=True)
            db_path = cp_dir / CONTROL_PLANE_DB_FILENAME

            # Seed legacy schema lacking the `icon` column on both tables
            conn = sqlite3.connect(str(db_path))
            conn.executescript(
                """
                CREATE TABLE model_providers (
                    provider_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    provider_kind TEXT NOT NULL,
                    base_url TEXT NOT NULL DEFAULT '',
                    api_key_env_var TEXT NOT NULL DEFAULT '',
                    models_json TEXT NOT NULL,
                    tenant_scope TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    timeout_seconds REAL NOT NULL DEFAULT 30.0,
                    version INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                INSERT INTO model_providers VALUES (
                    'legacy-prov', 'Legacy Stub', 'stub', '', '', '["gpt-4o-mini"]',
                    '', 1, 30.0, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z'
                );
                CREATE TABLE model_offerings (
                    offering_id TEXT PRIMARY KEY,
                    provider_id TEXT NOT NULL,
                    model_id TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    model_role TEXT NOT NULL,
                    input_modalities_json TEXT NOT NULL,
                    output_modalities_json TEXT NOT NULL,
                    completion_mode TEXT NOT NULL,
                    usage_dimension TEXT NOT NULL,
                    context_window INTEGER NOT NULL DEFAULT 128000,
                    priority INTEGER NOT NULL DEFAULT 100,
                    allow_tool_calls INTEGER NOT NULL DEFAULT 1,
                    tenant_scope TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    version INTEGER NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    tier TEXT NOT NULL DEFAULT 'balanced',
                    cost_per_1k_tokens REAL NOT NULL DEFAULT 0.0,
                    latency_ms_p50 INTEGER NOT NULL DEFAULT 0
                );
                INSERT INTO model_offerings VALUES (
                    'legacy-off', 'legacy-prov', 'gpt-4o-mini', 'Legacy Mini', 'text_chat',
                    '["text"]', '["text"]', 'sync', 'tokens', 128000, 10, 1, '', 1, 1,
                    '{}', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z', 'balanced', 0.0, 0
                );
                """
            )
            conn.commit()
            conn.close()

            store = SqliteControlPlaneStore(Path(td))
            try:
                prov = store.get_model_provider('legacy-prov')
                self.assertIsNotNone(prov)
                assert prov is not None
                self.assertIsNone(prov['icon'])

                off = store.get_model_offering('legacy-off')
                self.assertIsNotNone(off)
                assert off is not None
                self.assertIsNone(off['icon'])

                # Update icon on migrated rows, verify omission preserves it, and explicit None clears it
                upd_prov = store.update_model_provider(
                    provider_id='legacy-prov',
                    expected_version=1,
                    icon='openai',
                    actor='plat-admin',
                    request_digest='sha256:test1',
                )
                self.assertEqual(upd_prov['icon'], 'openai')

                upd_prov2 = store.update_model_provider(
                    provider_id='legacy-prov',
                    expected_version=2,
                    display_name='Legacy Stub Renamed',
                    actor='plat-admin',
                    request_digest='sha256:test2',
                )
                self.assertEqual(upd_prov2['icon'], 'openai')

                upd_prov3 = store.update_model_provider(
                    provider_id='legacy-prov',
                    expected_version=3,
                    icon=None,
                    actor='plat-admin',
                    request_digest='sha256:test3',
                )
                self.assertIsNone(upd_prov3['icon'])

                upd_off = store.update_model_offering(
                    offering_id='legacy-off',
                    expected_version=1,
                    icon='https://cdn.example.com/gpt.png',
                    actor='plat-admin',
                    request_digest='sha256:test4',
                )
                self.assertEqual(upd_off['icon'], 'https://cdn.example.com/gpt.png')

                upd_off2 = store.update_model_offering(
                    offering_id='legacy-off',
                    expected_version=2,
                    priority=5,
                    actor='plat-admin',
                    request_digest='sha256:test5',
                )
                self.assertEqual(upd_off2['icon'], 'https://cdn.example.com/gpt.png')

                upd_off3 = store.update_model_offering(
                    offering_id='legacy-off',
                    expected_version=3,
                    icon='',
                    actor='plat-admin',
                    request_digest='sha256:test6',
                )
                self.assertIsNone(upd_off3['icon'])
            finally:
                store.close()


class ModelIconRoutingCatalogIntegrationTests(unittest.TestCase):
    def test_catalog_resolves_offering_over_provider_icon_and_stays_zero_secret(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                rbac_policy=StaticTenantRbacPolicy(
                    {'acme': {'alice': ['tenant_admin']}, 'beta': {'bob': ['tenant_admin']}}
                ),
                platform_admin_policy=StaticPlatformAdminPolicy({'plat-admin': ['platform_admin']}),
            )
            try:
                rt.platform_create_tenant('plat-admin', {'tenant_id': 'acme', 'display_name': 'Acme'})
                rt.platform_create_tenant('plat-admin', {'tenant_id': 'beta', 'display_name': 'Beta'})

                # Global DeepSeek provider with provider-level icon
                p1 = rt.platform_create_provider(
                    'plat-admin',
                    {
                        'provider_id': 'prov-deepseek',
                        'display_name': 'DeepSeek Gateway',
                        'provider_kind': 'openai_compat',
                        'base_url': 'https://api.deepseek.com/v1',
                        'api_key_env_var': 'DEEPSEEK_API_KEY',
                        'models': ['deepseek-chat', 'deepseek-reasoner', 'deepseek-legacy'],
                        'icon': 'deepseek',
                    },
                )['provider']
                self.assertEqual(p1['icon'], 'deepseek')

                # Tenant-beta private provider must NOT leak into acme catalog
                rt.platform_create_provider(
                    'plat-admin',
                    {
                        'provider_id': 'prov-beta-secret',
                        'display_name': 'Beta Private',
                        'provider_kind': 'stub',
                        'models': ['beta-model'],
                        'tenant_scope': 'beta',
                        'icon': 'claude',
                    },
                )

                # Invalid icon rejected fail-closed at platform admin boundary
                with self.assertRaises(ValueError):
                    rt.platform_create_provider(
                        'plat-admin',
                        {
                            'provider_id': 'prov-bad',
                            'display_name': 'Bad',
                            'provider_kind': 'stub',
                            'models': ['m1'],
                            'icon': 'javascript:alert(1)',
                        },
                    )

                # Offering 1: omits icon -> inherits provider icon ('deepseek')
                rt.platform_create_model_offering(
                    'plat-admin',
                    {
                        'offering_id': 'off-ds-chat',
                        'provider_id': 'prov-deepseek',
                        'model_id': 'deepseek-chat',
                        'display_name': 'DeepSeek Chat',
                        'model_role': 'text_chat',
                        'priority': 1,
                    },
                )

                # Offering 2: overrides provider icon with custom HTTPS raster URL
                rt.platform_create_model_offering(
                    'plat-admin',
                    {
                        'offering_id': 'off-ds-r1',
                        'provider_id': 'prov-deepseek',
                        'model_id': 'deepseek-reasoner',
                        'display_name': 'DeepSeek R1',
                        'model_role': 'text_chat',
                        'priority': 2,
                        'icon': 'https://cdn.example.com/icons/r1.webp',
                    },
                )

                # Update offering 2 with invalid SVG icon -> fail closed
                with self.assertRaises(ValueError):
                    rt.platform_update_model_offering(
                        'plat-admin',
                        'off-ds-r1',
                        {'expected_version': 1, 'icon': 'https://cdn.example.com/evil.svg'},
                    )

                cat = rt.get_tenant_routing_catalog('acme', 'alice', 'acme')
                by_id = {o['offering_id']: o for o in cat['offerings']}

                self.assertEqual(by_id['off-ds-chat']['provider_id'], 'prov-deepseek')
                self.assertEqual(by_id['off-ds-chat']['provider_icon'], 'deepseek')
                self.assertIsNone(by_id['off-ds-chat']['offering_icon'])
                self.assertEqual(by_id['off-ds-chat']['icon'], 'deepseek')

                self.assertEqual(by_id['off-ds-r1']['provider_id'], 'prov-deepseek')
                self.assertEqual(by_id['off-ds-r1']['provider_icon'], 'deepseek')
                self.assertEqual(by_id['off-ds-r1']['offering_icon'], 'https://cdn.example.com/icons/r1.webp')
                self.assertEqual(by_id['off-ds-r1']['icon'], 'https://cdn.example.com/icons/r1.webp')

                # Zero provider secrets & strict tenant isolation
                for o in cat['offerings']:
                    self.assertNotIn('base_url', o)
                    self.assertNotIn('api_key_env_var', o)
                    self.assertNotIn('provider_kind', o)
                prov_ids = {p['provider_id'] for p in cat['providers']}
                self.assertIn('prov-deepseek', prov_ids)
                self.assertNotIn('prov-beta-secret', prov_ids)
                for p in cat['providers']:
                    self.assertNotIn('base_url', p)
                    self.assertNotIn('api_key_env_var', p)
                    self.assertNotIn('provider_kind', p)
            finally:
                rt.close()

    def test_postgres_adapter_maps_icon_column_and_migrations(self) -> None:
        pg_src = Path(__file__).resolve().parents[2] / 'src/veronica/adapters/control_plane_postgres.py'
        text = pg_src.read_text(encoding='utf-8')
        self.assertIn("ALTER TABLE veronica_cp_model_providers ADD COLUMN IF NOT EXISTS icon TEXT NOT NULL DEFAULT ''", text)
        self.assertIn("ALTER TABLE veronica_cp_model_offerings ADD COLUMN IF NOT EXISTS icon TEXT NOT NULL DEFAULT ''", text)

        prov_dict = PostgresControlPlaneStore._provider_row_to_dict({
            'provider_id': 'p1',
            'display_name': 'P1',
            'provider_kind': 'stub',
            'base_url': '',
            'api_key_env_var': '',
            'models_json': '["m1"]',
            'tenant_scope': '',
            'enabled': True,
            'timeout_seconds': 30.0,
            'version': 1,
            'created_at': '2026-01-01T00:00:00Z',
            'updated_at': '2026-01-01T00:00:00Z',
            'icon': 'gemini',
        })
        self.assertEqual(prov_dict['icon'], 'gemini')

        off_dict = PostgresControlPlaneStore._model_offering_row_to_dict({
            'offering_id': 'o1',
            'provider_id': 'p1',
            'model_id': 'm1',
            'display_name': 'M1',
            'model_role': 'text_chat',
            'input_modalities_json': '["text"]',
            'output_modalities_json': '["text"]',
            'completion_mode': 'sync',
            'usage_dimension': 'tokens',
            'context_window': 128000,
            'priority': 10,
            'allow_tool_calls': True,
            'tenant_scope': '',
            'enabled': True,
            'version': 1,
            'metadata_json': '{}',
            'created_at': '2026-01-01T00:00:00Z',
            'updated_at': '2026-01-01T00:00:00Z',
            'tier': 'balanced',
            'cost_per_1k_tokens': 0.0,
            'latency_ms_p50': 0,
            'icon': '',
        })
        self.assertIsNone(off_dict['icon'])

    def test_asgi_http_icon_crud_catalog_and_400_validation(self) -> None:
        secret = 'test-icon-asgi-secret-0123456789'

        async def asgi_json(
            app: MultiTenantAsgiAdapter,
            method: str,
            path: str,
            payload: dict | None = None,
            *,
            tenant_id: str | None = None,
            principal_id: str = 'plat-admin',
        ) -> tuple[int, dict]:
            body = json.dumps(payload).encode('utf-8') if payload is not None else b''
            extra_headers = {'X-Veronica-Principal-Id': principal_id}
            if tenant_id is not None:
                extra_headers['X-Veronica-Tenant-Id'] = tenant_id
            headers = dict(extra_headers)
            headers.update(
                sign_interservice_headers(
                    secret,
                    method,
                    path,
                    body,
                    extra_headers=extra_headers,
                    sig_version=2,
                    signed_headers=tuple(extra_headers.keys()),
                )
            )
            if body:
                headers['Content-Type'] = 'application/json'
            raw_headers = [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in headers.items()]
            sent_req = False

            async def receive():
                nonlocal sent_req
                if not sent_req:
                    sent_req = True
                    return {'type': 'http.request', 'body': body, 'more_body': False}
                return {'type': 'http.request', 'body': b'', 'more_body': False}

            events: list[dict] = []

            async def send(ev: dict):
                events.append(ev)

            await app(
                {
                    'type': 'http',
                    'asgi': {'version': '3.0'},
                    'http_version': '1.1',
                    'method': method,
                    'path': path,
                    'query_string': b'',
                    'headers': raw_headers,
                },
                receive,
                send,
            )
            start = next(e for e in events if e['type'] == 'http.response.start')
            resp_body = b''.join(e.get('body', b'') for e in events if e['type'] == 'http.response.body')
            return start['status'], json.loads(resp_body.decode('utf-8'))

        async def run_flow() -> None:
            with tempfile.TemporaryDirectory() as td:
                rt = MultiTenantPlatformRuntime(
                    Path(td),
                    rbac_policy=StaticTenantRbacPolicy({'acme': {'alice': ['tenant_admin']}}),
                    platform_admin_policy=StaticPlatformAdminPolicy({'plat-admin': ['platform_admin']}),
                )
                try:
                    rt.platform_create_tenant('plat-admin', {'tenant_id': 'acme', 'display_name': 'Acme'})
                    verifier = InterserviceAuthVerifier(secret)
                    app = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(verifier))

                    # 1. Invalid icon via HTTP returns 400 (never 500)
                    st, err = await asgi_json(
                        app,
                        'POST',
                        '/v1/platform/providers',
                        {
                            'provider_id': 'prov-bad',
                            'display_name': 'Bad Icon Provider',
                            'provider_kind': 'stub',
                            'models': ['m1'],
                            'icon': 'https://2852039166/evil.png',
                        },
                    )
                    self.assertEqual(st, 400, msg=f'expected 400, got {st}: {err}')

                    # 2. Valid provider + offering creation & catalog resolution
                    st, prov_resp = await asgi_json(
                        app,
                        'POST',
                        '/v1/platform/providers',
                        {
                            'provider_id': 'prov-http',
                            'display_name': 'HTTP Provider',
                            'provider_kind': 'stub',
                            'models': ['custom-m1'],
                            'icon': 'qwen',
                        },
                    )
                    self.assertEqual(st, 201, msg=str(prov_resp))
                    self.assertEqual(prov_resp['provider']['icon'], 'qwen')

                    st, off_resp = await asgi_json(
                        app,
                        'POST',
                        '/v1/platform/model-offerings',
                        {
                            'offering_id': 'off-http',
                            'provider_id': 'prov-http',
                            'model_id': 'custom-m1',
                            'display_name': 'Custom M1',
                            'model_role': 'text_chat',
                        },
                    )
                    self.assertEqual(st, 201, msg=str(off_resp))
                    self.assertIsNone(off_resp['offering']['icon'])

                    st, cat = await asgi_json(
                        app,
                        'GET',
                        '/v1/tenants/acme/routing/catalog',
                        tenant_id='acme',
                        principal_id='alice',
                    )
                    self.assertEqual(st, 200, msg=str(cat))
                    off_item = next(o for o in cat['offerings'] if o['offering_id'] == 'off-http')
                    self.assertEqual(off_item['icon'], 'qwen')
                    self.assertEqual(off_item['provider_icon'], 'qwen')
                    self.assertIsNone(off_item['offering_icon'])

                    # 3. PATCH offering with valid icon, then reject invalid icon with 400, then clear with null
                    st, upd = await asgi_json(
                        app,
                        'PATCH',
                        '/v1/platform/model-offerings/off-http',
                        {'expected_version': 1, 'icon': '/icons/custom.webp', 'reason': 'set-icon'},
                    )
                    self.assertEqual(st, 200, msg=str(upd))
                    self.assertEqual(upd['offering']['icon'], '/icons/custom.webp')

                    st, bad_upd = await asgi_json(
                        app,
                        'PATCH',
                        '/v1/platform/model-offerings/off-http',
                        {'expected_version': 2, 'icon': 'https://@example.com/a.png', 'reason': 'bad-icon'},
                    )
                    self.assertEqual(st, 400, msg=str(bad_upd))

                    st, clr = await asgi_json(
                        app,
                        'PATCH',
                        '/v1/platform/model-offerings/off-http',
                        {'expected_version': 2, 'icon': None, 'reason': 'clear-icon'},
                    )
                    self.assertEqual(st, 200, msg=str(clr))
                    self.assertIsNone(clr['offering']['icon'])

                    # 4. Delete offering and provider cleanly (exercises pre-delete SELECT with icon)
                    st, del_off = await asgi_json(
                        app,
                        'DELETE',
                        '/v1/platform/model-offerings/off-http',
                        {'expected_version': 3, 'reason': 'cleanup'},
                    )
                    self.assertEqual(st, 200, msg=str(del_off))
                    st, del_prov = await asgi_json(
                        app,
                        'DELETE',
                        '/v1/platform/providers/prov-http',
                        {'expected_version': 1, 'reason': 'cleanup'},
                    )
                    self.assertEqual(st, 200, msg=str(del_prov))
                finally:
                    rt.close()

        asyncio.run(run_flow())

    def test_postgres_sql_placeholders_and_icon_args_verified_via_mock_pool(self) -> None:
        """Exercise PostgresControlPlaneStore provider/offering SQL queries against a strict placeholder-checking mock."""

        class _FakeTx:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

        class _FakeConn:
            def __init__(self) -> None:
                self.providers: dict[str, dict] = {}
                self.offerings: dict[str, dict] = {}
                self.queries: list[tuple[str, tuple]] = []

            def transaction(self) -> _FakeTx:
                return _FakeTx()

            def _check_placeholders(self, sql: str, args: tuple) -> None:
                nums = [int(m) for m in re.findall(r'\$(\d+)', sql)]
                max_p = max(nums) if nums else 0
                if max_p != len(args):
                    raise AssertionError(f'SQL placeholder mismatch: max=${max_p}, args={len(args)} in {sql!r}')
                if nums and set(nums) != set(range(1, max_p + 1)):
                    raise AssertionError(f'SQL placeholder gap: {sorted(set(nums))} in {sql!r}')

            async def execute(self, sql: str, *args):
                self._check_placeholders(sql, args)
                self.queries.append((sql, args))
                if 'DELETE FROM veronica_cp_model_offerings' in sql:
                    self.offerings.pop(args[0], None)
                elif 'DELETE FROM veronica_cp_model_providers' in sql:
                    self.providers.pop(args[0], None)
                return 'OK'

            async def fetchrow(self, sql: str, *args):
                self._check_placeholders(sql, args)
                self.queries.append((sql, args))
                if 'SELECT provider_id FROM veronica_cp_model_providers WHERE provider_id' in sql:
                    return {'provider_id': args[0]} if args[0] in self.providers else None
                if 'INSERT INTO veronica_cp_model_providers' in sql:
                    row = {
                        'provider_id': args[0], 'display_name': args[1], 'provider_kind': args[2],
                        'base_url': args[3], 'api_key_env_var': args[4], 'models_json': args[5],
                        'tenant_scope': args[6], 'enabled': args[7], 'timeout_seconds': args[8],
                        'version': 1, 'created_at': args[9], 'updated_at': args[9], 'icon': args[10],
                    }
                    self.providers[args[0]] = row
                    return row
                if 'UPDATE veronica_cp_model_providers' in sql:
                    p = dict(self.providers[args[9]])
                    p.update({
                        'display_name': args[0], 'base_url': args[1], 'api_key_env_var': args[2],
                        'models_json': args[3], 'enabled': args[4], 'timeout_seconds': args[5],
                        'version': args[6], 'updated_at': args[7], 'icon': args[8],
                    })
                    self.providers[args[9]] = p
                    return p
                if 'FROM veronica_cp_model_providers WHERE provider_id' in sql:
                    return self.providers.get(args[0])
                if 'SELECT offering_id FROM veronica_cp_model_offerings WHERE offering_id' in sql:
                    return {'offering_id': args[0]} if args[0] in self.offerings else None
                if 'FROM veronica_cp_model_roles WHERE role_id' in sql:
                    return {
                        'role_id': 'text_chat', 'display_name': 'Text Chat', 'description': '',
                        'default_input_modalities_json': '["text"]',
                        'default_output_modalities_json': '["text"]',
                        'allowed_completion_modes_json': '["sync"]',
                        'default_usage_dimension': 'tokens', 'default_allow_tool_calls': True,
                        'require_structured_output': False, 'builtin': True, 'enabled': True,
                        'version': 1, 'metadata_json': '{}',
                        'created_at': '2026-01-01T00:00:00Z', 'updated_at': '2026-01-01T00:00:00Z',
                    }
                if 'INSERT INTO veronica_cp_model_offerings' in sql:
                    row = {
                        'offering_id': args[0], 'provider_id': args[1], 'model_id': args[2],
                        'display_name': args[3], 'model_role': args[4], 'input_modalities_json': args[5],
                        'output_modalities_json': args[6], 'completion_mode': args[7], 'usage_dimension': args[8],
                        'context_window': args[9], 'priority': args[10], 'allow_tool_calls': args[11],
                        'tenant_scope': args[12], 'enabled': args[13], 'version': 1, 'metadata_json': args[14],
                        'created_at': args[15], 'updated_at': args[15], 'tier': args[16],
                        'cost_per_1k_tokens': args[17], 'latency_ms_p50': args[18], 'icon': args[19],
                    }
                    self.offerings[args[0]] = row
                    return row
                if 'UPDATE veronica_cp_model_offerings' in sql:
                    o = dict(self.offerings[args[19]])
                    o.update({
                        'provider_id': args[0], 'model_id': args[1], 'display_name': args[2],
                        'model_role': args[3], 'input_modalities_json': args[4], 'output_modalities_json': args[5],
                        'completion_mode': args[6], 'usage_dimension': args[7], 'context_window': args[8],
                        'priority': args[9], 'allow_tool_calls': args[10], 'enabled': args[11],
                        'version': args[12], 'metadata_json': args[13], 'updated_at': args[14],
                        'tier': args[15], 'cost_per_1k_tokens': args[16], 'latency_ms_p50': args[17],
                        'icon': args[18],
                    })
                    self.offerings[args[19]] = o
                    return o
                if 'FROM veronica_cp_model_offerings WHERE offering_id' in sql:
                    return self.offerings.get(args[0])
                if 'SELECT COUNT(*) AS cnt FROM veronica_cp_model_offerings' in sql:
                    return {'cnt': sum(1 for o in self.offerings.values() if o['provider_id'] == args[0])}
                if 'INSERT INTO veronica_cp_audit' in sql:
                    return {
                        'seq': 1, 'event_id': args[0], 'tenant_id': args[1],
                        'actor_principal_id': args[2], 'action': args[3], 'request_digest': args[4],
                        'payload_json': args[5], 'previous_digest': args[6], 'event_digest': args[7],
                        'created_at': args[8],
                    }
                if 'SELECT seq, chain_hash FROM veronica_cp_audit' in sql or 'FROM veronica_cp_audit' in sql:
                    return None
                return None

        class _FakeAcquire:
            def __init__(self, conn: _FakeConn) -> None:
                self._conn = conn

            async def __aenter__(self):
                return self._conn

            async def __aexit__(self, exc_type, exc, tb):
                return False

        class _FakePool:
            def __init__(self, conn: _FakeConn) -> None:
                self._conn = conn

            def acquire(self) -> _FakeAcquire:
                return _FakeAcquire(self._conn)

        conn = _FakeConn()
        store = PostgresControlPlaneStore.__new__(PostgresControlPlaneStore)
        store._closed = False
        store._pool = _FakePool(conn)
        store._lock = threading.RLock()
        store._tx_auth_local = threading.local()
        store._run = lambda coro: asyncio.run(coro)  # type: ignore[method-assign]

        async def _noop_authz(*_a, **_kw):
            return None

        store._lock_and_verify_platform_actor_in_tx = _noop_authz  # type: ignore[method-assign]

        p = store.create_model_provider(
            provider_id='pg-prov',
            display_name='PG Prov',
            provider_kind='stub',
            base_url='',
            api_key_env_var='',
            models=['m1'],
            icon='deepseek',
            actor='plat-admin',
            request_digest='sha256:pg1',
        )
        self.assertEqual(p['icon'], 'deepseek')

        p2 = store.update_model_provider(
            provider_id='pg-prov',
            expected_version=1,
            icon='https://cdn.example.com/pg.png',
            actor='plat-admin',
            request_digest='sha256:pg2',
        )
        self.assertEqual(p2['icon'], 'https://cdn.example.com/pg.png')

        o = store.create_model_offering(
            offering_id='pg-off',
            provider_id='pg-prov',
            model_id='m1',
            display_name='PG Off',
            model_role='text_chat',
            icon='claude',
            actor='plat-admin',
            request_digest='sha256:pg3',
        )
        self.assertEqual(o['icon'], 'claude')

        o2 = store.update_model_offering(
            offering_id='pg-off',
            expected_version=1,
            icon=None,
            actor='plat-admin',
            request_digest='sha256:pg4',
        )
        self.assertIsNone(o2['icon'])

        store.delete_model_offering(
            offering_id='pg-off',
            expected_version=2,
            actor='plat-admin',
            reason='cleanup',
            request_digest='sha256:pg5',
        )
        store.delete_model_provider(
            provider_id='pg-prov',
            expected_version=2,
            actor='plat-admin',
            reason='cleanup',
            request_digest='sha256:pg6',
        )


if __name__ == '__main__':
    unittest.main()
