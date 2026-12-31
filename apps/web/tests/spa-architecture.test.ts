import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, extname, relative, resolve } from 'node:path';
import test from 'node:test';

import {
  parseOfficialPluginPackSelection,
  resolveEnabledOfficialPluginPackIds,
} from '../plugins/packs/selection.ts';
import { startStandaloneBffServer } from '../server/standalone/server.ts';

const WEB_ROOT = resolve(import.meta.dirname, '..');

function collectSourceFiles(dir: string, acc: string[] = []): string[] {
  if (!existsSync(dir)) return acc;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (
      entry.name === 'node_modules' ||
      entry.name === 'dist' ||
      entry.name === '.next' ||
      entry.name === 'templates' ||
      entry.name === 'vendor'
    ) {
      continue;
    }
    const full = resolve(dir, entry.name);
    if (entry.isDirectory()) {
      collectSourceFiles(full, acc);
    } else if (/\.(ts|tsx|mts|mjs|js|jsx)$/.test(entry.name)) {
      acc.push(full);
    }
  }
  return acc;
}

const RUNTIME_IMPORT_SPECIFIER_RE =
  /(?:^|[\s;])(?:import|export)\s+(?!type\b)(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)/g;

const RESOLVE_SUFFIXES = ['', '.ts', '.tsx', '.mts', '.mjs', '.js', '.jsx', '/index.ts', '/index.tsx', '/index.js'];

function resolveLocalImport(fromFile: string, specifier: string): string | null {
  let base: string | null = null;
  if (specifier.startsWith('@/')) {
    base = resolve(WEB_ROOT, specifier.slice(2));
  } else if (specifier.startsWith('./') || specifier.startsWith('../')) {
    base = resolve(dirname(fromFile), specifier);
  }
  if (!base) return null;
  for (const suffix of RESOLVE_SUFFIXES) {
    const candidate = suffix ? `${base}${suffix}` : base;
    try {
      if (existsSync(candidate) && statSync(candidate).isFile()) {
        return candidate;
      }
    } catch {
      // continue
    }
  }
  return null;
}

function walkImportGraph(entryFile: string): {
  localFiles: Set<string>;
  externalSpecifiers: Set<string>;
} {
  const localFiles = new Set<string>();
  const externalSpecifiers = new Set<string>();
  const queue: string[] = [resolve(entryFile)];

  while (queue.length > 0) {
    const current = queue.pop()!;
    if (localFiles.has(current)) continue;
    localFiles.add(current);
    const src = readFileSync(current, 'utf8');
    // Strip block and single-line comments before matching runtime import specifiers
    const stripped = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    RUNTIME_IMPORT_SPECIFIER_RE.lastIndex = 0;
    let match: RegExpExecArray | null;
    while ((match = RUNTIME_IMPORT_SPECIFIER_RE.exec(stripped)) !== null) {
      const spec = match[1] ?? match[2];
      if (!spec) continue;
      // Ignore pure CSS side-effect imports when walking JS/TS graphs
      if (spec.endsWith('.css')) continue;
      if (spec.startsWith('.') || spec.startsWith('@/')) {
        const resolved = resolveLocalImport(current, spec);
        if (resolved && !localFiles.has(resolved)) {
          queue.push(resolved);
        }
      } else {
        externalSpecifiers.add(spec);
      }
    }
  }

  return { localFiles, externalSpecifiers };
}

test('Pure Vite 8 cutover: ZERO next/* imports, ZERO next dependency, and ZERO app/ or next.config remnants', () => {
  const pkg = JSON.parse(readFileSync(resolve(WEB_ROOT, 'package.json'), 'utf8')) as {
    dependencies?: Record<string, string>;
    devDependencies?: Record<string, string>;
    scripts?: Record<string, string>;
  };

  for (const depMap of [pkg.dependencies ?? {}, pkg.devDependencies ?? {}]) {
    assert.equal('next' in depMap, false, 'package.json must not depend on next');
    assert.equal('eslint-config-next' in depMap, false, 'package.json must not depend on eslint-config-next');
  }
  assert.ok(pkg.dependencies?.['react-router'], 'package.json must depend on react-router');
  assert.ok(pkg.devDependencies?.vite, 'package.json must depend on vite');
  assert.ok(pkg.devDependencies?.['@vitejs/plugin-react'], 'package.json must depend on @vitejs/plugin-react');
  assert.ok(pkg.devDependencies?.['@tailwindcss/vite'], 'package.json must depend on @tailwindcss/vite');
  assert.ok(pkg.scripts?.['build:tenant-console'], 'package.json must define build:tenant-console');
  assert.ok(
    pkg.scripts?.build?.includes('build:tenant-console'),
    'package.json build script must include build:tenant-console',
  );

  // Legacy Next.js directories/files must be completely removed
  assert.equal(existsSync(resolve(WEB_ROOT, 'app')), false, 'apps/web/app/ must be removed');
  assert.equal(existsSync(resolve(WEB_ROOT, 'next.config.ts')), false, 'apps/web/next.config.ts must be removed');
  assert.equal(existsSync(resolve(WEB_ROOT, 'next-env.d.ts')), false, 'apps/web/next-env.d.ts must be removed');
  assert.equal(existsSync(resolve(WEB_ROOT, 'AGENTS.md')), false, 'apps/web/AGENTS.md Next boilerplate must be removed');
  assert.equal(existsSync(resolve(WEB_ROOT, 'styles/globals.css')), true, 'apps/web/styles/globals.css must exist');
  assert.equal(existsSync(resolve(WEB_ROOT, 'server/api/auth/session/route.ts')), true, 'server/api routes must exist');

  // Zero next/* static or dynamic imports across ALL runtime source files in apps/web/
  const files = collectSourceFiles(WEB_ROOT).filter((f) => !relative(WEB_ROOT, f).startsWith('tests/'));
  assert.ok(files.length > 50, 'expected web source files');
  for (const file of files) {
    const src = readFileSync(file, 'utf8');
    const rel = relative(WEB_ROOT, file);
    assert.equal(
      /from\s+['"]next(?:\/[^'"]*)?['"]/.test(src),
      false,
      `Forbidden static next/* import found in ${rel}`,
    );
    assert.equal(
      /import\(\s*['"]next(?:\/[^'"]*)?['"]\s*\)/.test(src),
      false,
      `Forbidden dynamic next/* import found in ${rel}`,
    );
  }
});

test('Strict 4-SPA and pure-TS SDK import isolation across transitive dependency graphs', () => {
  // 1. Studio SPA must NEVER import components/admin/** or components/tenant/**
  const studioGraph = walkImportGraph(resolve(WEB_ROOT, 'spa/studio/main.tsx'));
  const studioRelFiles = Array.from(studioGraph.localFiles).map((f) => relative(WEB_ROOT, f));
  assert.ok(studioRelFiles.some((f) => f === 'components/workspace/WorkspaceClient.tsx'));
  for (const rel of studioRelFiles) {
    assert.equal(
      rel.startsWith('components/admin/'),
      false,
      `spa/studio must NEVER import components/admin/** (found ${rel})`,
    );
    assert.equal(
      rel.startsWith('components/tenant/'),
      false,
      `spa/studio must NEVER import components/tenant/** (found ${rel})`,
    );
  }

  // 2. Tenant Console SPA must host all tenant governance + API docs with ZERO platform ops, studio, or Monaco leaks
  const tenantGraph = walkImportGraph(resolve(WEB_ROOT, 'spa/tenant-console/main.tsx'));
  const tenantRelFiles = Array.from(tenantGraph.localFiles).map((f) => relative(WEB_ROOT, f));
  assert.ok(tenantRelFiles.some((f) => f === 'components/tenant/TenantConsoleClient.tsx'));
  assert.ok(
    tenantRelFiles.some((f) => f === 'components/capabilities/TenantCapabilityEditorDialog.tsx'),
    'spa/tenant-console must host TenantCapabilityEditorDialog',
  );
  assert.ok(
    tenantRelFiles.some((f) => f === 'components/shared/ApiReferencePanel.tsx'),
    'spa/tenant-console must host ApiReferencePanel',
  );
  for (const absFile of tenantGraph.localFiles) {
    const rel = relative(WEB_ROOT, absFile);
    assert.equal(rel.includes('WorkspaceClient'), false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel === 'studio.config.ts', false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/wechat/'), false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/xiaohongshu/'), false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel.includes('MonacoCodeView'), false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel.includes('AdminConsoleClient'), false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel.includes('CapabilityGovernancePanel'), false, `spa/tenant-console leaked ${rel}`);
    assert.equal(rel.includes('ModelOfferingsPanel'), false, `spa/tenant-console leaked ${rel}`);

    const src = readFileSync(absFile, 'utf8');
    // Zero runtime /api/platform/* calls anywhere in Tenant Console
    assert.equal(
      /(?:apiJson|fetch)\s*(?:<[^>]*>)?\s*\(\s*['"`]\/api\/platform\b/.test(src),
      false,
      `spa/tenant-console must NEVER call /api/platform/* (found in ${rel})`,
    );
    // Outside the shared doc snippet generator, zero /api/platform/ references at all
    if (rel !== 'components/shared/ApiReferencePanel.tsx') {
      assert.equal(
        src.includes('/api/platform/'),
        false,
        `spa/tenant-console must contain zero /api/platform/ references (found in ${rel})`,
      );
    }
  }
  assert.equal(
    tenantGraph.externalSpecifiers.has('monaco-editor'),
    false,
    'spa/tenant-console must not depend on monaco-editor',
  );

  // 3. Control Plane SPA must host purified Platform Ops + API docs with ZERO tenant console, studio, or Monaco leaks
  const controlPlaneGraph = walkImportGraph(resolve(WEB_ROOT, 'spa/control-plane/main.tsx'));
  const cpRelFiles = Array.from(controlPlaneGraph.localFiles).map((f) => relative(WEB_ROOT, f));
  assert.ok(cpRelFiles.some((f) => f === 'components/admin/AdminConsoleClient.tsx'));
  assert.ok(cpRelFiles.some((f) => f === 'components/admin/CapabilityGovernancePanel.tsx'));
  assert.ok(
    cpRelFiles.some((f) => f === 'components/shared/ApiReferencePanel.tsx'),
    'spa/control-plane must host ApiReferencePanel',
  );
  for (const rel of cpRelFiles) {
    assert.equal(rel.includes('WorkspaceClient'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel === 'studio.config.ts', false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/wechat/'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/xiaohongshu/'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('MonacoCodeView'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('TenantConsoleClient'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('PreviewPolicyCard'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('TenantCapabilitiesPanel'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('StorageConnectionsPanel'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('ExternalMcpServersPanel'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.includes('SandboxInteractionPolicyCard'), false, `spa/control-plane leaked ${rel}`);
    assert.equal(rel.startsWith('components/tenant/'), false, `spa/control-plane leaked ${rel}`);
  }
  assert.equal(
    controlPlaneGraph.externalSpecifiers.has('monaco-editor'),
    false,
    'spa/control-plane must not depend on monaco-editor',
  );

  // 4. Public Surfaces SPA must NEVER import WorkspaceClient, AdminConsoleClient, TenantConsoleClient, studio.config, or MonacoCodeView
  const publicGraph = walkImportGraph(resolve(WEB_ROOT, 'spa/public-surfaces/main.tsx'));
  const pubRelFiles = Array.from(publicGraph.localFiles).map((f) => relative(WEB_ROOT, f));
  assert.ok(pubRelFiles.some((f) => f === 'components/share/PublicShareViewer.tsx'));
  assert.ok(pubRelFiles.some((f) => f === 'components/handoff/PublicHandoffClient.tsx'));
  for (const rel of pubRelFiles) {
    assert.equal(rel.includes('WorkspaceClient'), false, `spa/public-surfaces leaked ${rel}`);
    assert.equal(rel.includes('AdminConsoleClient'), false, `spa/public-surfaces leaked ${rel}`);
    assert.equal(rel.includes('TenantConsoleClient'), false, `spa/public-surfaces leaked ${rel}`);
    assert.equal(rel === 'studio.config.ts', false, `spa/public-surfaces leaked ${rel}`);
    assert.equal(rel.includes('MonacoCodeView'), false, `spa/public-surfaces leaked ${rel}`);
  }
  assert.equal(
    publicGraph.externalSpecifiers.has('monaco-editor'),
    false,
    'spa/public-surfaces must not depend on monaco-editor',
  );

  // 5. sdk/index.ts must be 100% pure-TS: ZERO React, ZERO Next, ZERO studio.config, ZERO vertical packs
  const sdkGraph = walkImportGraph(resolve(WEB_ROOT, 'sdk/index.ts'));
  const sdkRelFiles = Array.from(sdkGraph.localFiles).map((f) => relative(WEB_ROOT, f));
  assert.ok(sdkRelFiles.length >= 12, 'sdk/index.ts should export CAP-01..06/11/14 & streaming/manifest modules');
  for (const ext of sdkGraph.externalSpecifiers) {
    assert.equal(ext === 'react' || ext.startsWith('react/'), false, `sdk/index.ts must not import ${ext}`);
    assert.equal(ext === 'react-dom' || ext.startsWith('react-dom/'), false, `sdk/index.ts must not import ${ext}`);
    assert.equal(ext === 'react-router', false, `sdk/index.ts must not import ${ext}`);
    assert.equal(ext === 'next' || ext.startsWith('next/'), false, `sdk/index.ts must not import ${ext}`);
  }
  for (const rel of sdkRelFiles) {
    assert.equal(rel === 'studio.config.ts', false, `sdk/index.ts must not import ${rel}`);
    assert.equal(rel.startsWith('plugins/wechat/'), false, `sdk/index.ts must not import ${rel}`);
    assert.equal(rel.startsWith('plugins/xiaohongshu/'), false, `sdk/index.ts must not import ${rel}`);
    assert.equal(extname(rel), '.ts', `sdk/index.ts must remain pure .ts without .tsx modules (found ${rel})`);
  }
});

test('Role-aware 3-plane navigation helpers, legacy /admin redirects, and graceful handoff contracts', async () => {
  const cpAppSrc = readFileSync(resolve(WEB_ROOT, 'spa/control-plane/App.tsx'), 'utf8');
  for (const [legacyRoute, targetSubpath] of [
    ['/grants', '/grants'],
    ['/modules', '/modules'],
    ['/tenant-capabilities', '/capabilities'],
    ['/sandboxes', '/sandboxes'],
    ['/preview', '/preview'],
    ['/applications', '/applications'],
    ['/snapshots', '/snapshots'],
  ] as const) {
    assert.ok(
      cpAppSrc.includes(`path="${legacyRoute}"`) && cpAppSrc.includes(`subpath="${targetSubpath}"`),
      `spa/control-plane/App.tsx must redirect legacy ${legacyRoute} -> /tenant${targetSubpath}`,
    );
  }
  assert.ok(cpAppSrc.includes('window.location.replace('), 'LegacyTenantRedirect must call window.location.replace');
  assert.ok(cpAppSrc.includes("path=\"/api-docs\""), 'spa/control-plane/App.tsx must expose /api-docs');

  const adminSrc = readFileSync(resolve(WEB_ROOT, 'components/admin/AdminConsoleClient.tsx'), 'utf8');
  assert.ok(adminSrc.includes('data-testid="admin-tenant-handoff"'), 'AdminConsoleClient must render graceful tenant handoff card');
  assert.ok(adminSrc.includes('if (!canUsePlatform) return;'), 'AdminConsoleClient must skip /api/platform/* fetches without platform access');

  const [{ createServer }, reactPluginMod, React, { renderToStaticMarkup }, reactRouterMod] = await Promise.all([
    import('vite'),
    import('@vitejs/plugin-react'),
    import('react'),
    import('react-dom/server'),
    import('react-router'),
  ]);
  const server = await createServer({
    root: WEB_ROOT,
    configFile: false,
    logLevel: 'silent',
    plugins: [reactPluginMod.default()],
    resolve: { alias: { '@': WEB_ROOT } },
    server: { middlewareMode: true, hmr: false },
    appType: 'custom',
  });
  try {
    const [shellMod, headerMod, i18nMod, adminMod] = await Promise.all([
      server.ssrLoadModule('/lib/shellConfig.tsx') as Promise<typeof import('../lib/shellConfig.tsx')>,
      server.ssrLoadModule('/components/navigation/SidebarBrandHeader.tsx') as Promise<
        typeof import('../components/navigation/SidebarBrandHeader.tsx')
      >,
      server.ssrLoadModule('/lib/i18n/I18nProvider.tsx') as Promise<typeof import('../lib/i18n/I18nProvider.tsx')>,
      server.ssrLoadModule('/components/admin/AdminConsoleClient.tsx') as Promise<
        typeof import('../components/admin/AdminConsoleClient.tsx')
      >,
    ]);

    // End-user (agent-operator): sees ONLY Workspace (neither /tenant nor /admin)
    const endUserSession = {
      authenticated: true,
      rbacEnabled: true,
      session: { tenantId: 'acme', principalId: 'bob', displayName: 'Bob', provider: 'local-dev' },
      tenantPermissions: ['agent:turn:execute', 'agent:grant:read', 'sandbox:use', 'capability:read', 'application:read'],
      platformPermissions: [],
    } as unknown as import('../lib/studioApi.ts').SessionInfoResponse;
    assert.equal(shellMod.canAccessTenantConsole(endUserSession), false);
    assert.equal(shellMod.canAccessPlatformConsole(endUserSession, true), false);

    // Tenant Admin: sees /tenant, never /admin
    const tenantAdminSession = {
      authenticated: true,
      rbacEnabled: true,
      session: { tenantId: 'acme', principalId: 'alice', displayName: 'Alice', provider: 'local-dev' },
      tenantPermissions: ['agent:grant:read', 'agent:grant:write', 'module:read', 'module:manage', 'capability:manage'],
      platformPermissions: [],
    } as unknown as import('../lib/studioApi.ts').SessionInfoResponse;
    assert.equal(shellMod.canAccessTenantConsole(tenantAdminSession), true);
    assert.equal(shellMod.canAccessPlatformConsole(tenantAdminSession, true), false);

    // Platform Admin: sees /tenant + /admin ONLY when platformApiEnabled=true
    const platformAdminSession = {
      authenticated: true,
      rbacEnabled: true,
      session: { tenantId: 'acme', principalId: 'plat-admin', displayName: 'Plat Admin', provider: 'local-dev' },
      tenantPermissions: ['agent:grant:write'],
      platformPermissions: ['platform:tenant:read', 'platform:provider:read'],
    } as unknown as import('../lib/studioApi.ts').SessionInfoResponse;
    assert.equal(shellMod.canAccessTenantConsole(platformAdminSession), true);
    assert.equal(shellMod.canAccessPlatformConsole(platformAdminSession, true), true);
    assert.equal(shellMod.canAccessPlatformConsole(platformAdminSession, false), false);

    // Cross-SPA href classification across all 3 app mounts
    assert.equal(shellMod.isCrossSpaHref('/tenant', 'studio'), true);
    assert.equal(shellMod.isCrossSpaHref('/tenant/grants', 'studio'), true);
    assert.equal(shellMod.isCrossSpaHref('/admin', 'studio'), true);
    assert.equal(shellMod.isCrossSpaHref('/chat', 'studio'), false);
    assert.equal(shellMod.isCrossSpaHref('/tenant/grants', 'tenant-console'), false);
    assert.equal(shellMod.isCrossSpaHref('/chat', 'tenant-console'), true);
    assert.equal(shellMod.isCrossSpaHref('/admin', 'tenant-console'), true);
    assert.equal(shellMod.isCrossSpaHref('/admin/tenants', 'control-plane'), false);
    assert.equal(shellMod.isCrossSpaHref('/tenant', 'control-plane'), true);
    assert.equal(shellMod.isCrossSpaHref('/chat', 'control-plane'), true);

    // SSR verification of role-aware SidebarBrandHeader switcher
    const renderHeader = (
      scope: 'workspace' | 'tenant' | 'admin',
      sessionInfo: import('../lib/studioApi.ts').SessionInfoResponse,
    ) =>
      renderToStaticMarkup(
        React.createElement(i18nMod.I18nProvider, {
          defaultLocale: 'zh-CN',
          children: React.createElement(shellMod.ShellConfigProvider, {
            currentApp: scope === 'admin' ? 'control-plane' : scope === 'tenant' ? 'tenant-console' : 'studio',
            children: React.createElement(headerMod.SidebarBrandHeader, { scope, sessionInfo }),
          }),
        }),
      );

    // End User on Workspace -> ZERO /tenant, ZERO /admin links
    const endUserHeaderHtml = renderHeader('workspace', endUserSession);
    assert.equal(endUserHeaderHtml.includes('href="/tenant"'), false);
    assert.equal(endUserHeaderHtml.includes('href="/admin"'), false);

    // Tenant Admin on Workspace -> /tenant link present, ZERO /admin link
    const tenantAdminWsHeaderHtml = renderHeader('workspace', tenantAdminSession);
    assert.equal(tenantAdminWsHeaderHtml.includes('href="/tenant"'), true);
    assert.equal(tenantAdminWsHeaderHtml.includes('href="/admin"'), false);

    // Tenant Admin on Tenant Console -> /chat link present, ZERO /admin link
    const tenantAdminTcHeaderHtml = renderHeader('tenant', tenantAdminSession);
    assert.equal(tenantAdminTcHeaderHtml.includes('href="/chat"'), true);
    assert.equal(tenantAdminTcHeaderHtml.includes('href="/admin"'), false);

    // Platform Admin on Tenant Console -> /chat AND /admin links present
    const platAdminTcHeaderHtml = renderHeader('tenant', platformAdminSession);
    assert.equal(platAdminTcHeaderHtml.includes('href="/chat"'), true);
    assert.equal(platAdminTcHeaderHtml.includes('href="/admin"'), true);

    // SSR verification of AdminConsoleClient graceful handoff card for pure Tenant Admin (zero 403 dead-end)
    const handoffHtml = renderToStaticMarkup(
      React.createElement(reactRouterMod.MemoryRouter, {
        initialEntries: ['/tenants'],
        children: React.createElement(i18nMod.I18nProvider, {
          defaultLocale: 'zh-CN',
          children: React.createElement(shellMod.ShellConfigProvider, {
            branding: shellMod.CONTROL_PLANE_BRANDING,
            currentApp: 'control-plane',
            children: React.createElement(adminMod.AdminConsoleClient, {
              sessionInfo: tenantAdminSession,
              refreshSession: async () => {},
            }),
          }),
        }),
      }),
    );
    assert.ok(handoffHtml.includes('data-testid="admin-tenant-handoff"'));
    assert.ok(handoffHtml.includes('href="/tenant/"'));
    assert.ok(handoffHtml.includes('前往租户管理台'));
  } finally {
    await server.close();
  }
});

test('sdk/index.ts loads directly under pure Node 26 without React or DOM', async () => {
  const sdk = await import('../sdk/index.ts');
  assert.equal(typeof sdk.parseOfficialPluginPackSelection, 'function');
  assert.equal(typeof sdk.resolveEnabledOfficialPluginPackIds, 'function');
  assert.equal(typeof sdk.resolveAuthorizedStudioCapabilities, 'function');
  assert.equal(typeof sdk.StructuredStreamParser, 'function');
  assert.equal(typeof sdk.encodeQrMatrix, 'function');
  assert.equal(typeof sdk.buildUiCapabilityManifestFromCatalog, 'function');
  assert.equal(typeof sdk.apiJson, 'function');
  assert.equal(typeof sdk.fetchRuntimeConfig, 'function');
});

test('Plugin pack selection supports VITE_VERONICA_PLUGIN_PACKS with legacy NEXT_PUBLIC fallback and strict fail-closed', () => {
  const prevVite = process.env.VITE_VERONICA_PLUGIN_PACKS;
  const prevNext = process.env.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS;
  try {
    // 1. Default-off when both unset
    delete process.env.VITE_VERONICA_PLUGIN_PACKS;
    delete process.env.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS;
    assert.deepEqual(resolveEnabledOfficialPluginPackIds(), []);

    // 2. Legacy NEXT_PUBLIC fallback still works when VITE_ is unset
    process.env.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS = 'wechat-article';
    assert.deepEqual(resolveEnabledOfficialPluginPackIds(), ['wechat-article']);

    // 3. VITE_ takes precedence when defined (even empty string disables legacy!)
    process.env.VITE_VERONICA_PLUGIN_PACKS = '';
    assert.deepEqual(resolveEnabledOfficialPluginPackIds(), []);

    process.env.VITE_VERONICA_PLUGIN_PACKS = 'wechat-article,xiaohongshu-note';
    assert.deepEqual(resolveEnabledOfficialPluginPackIds(), ['wechat-article', 'xiaohongshu-note']);

    // 4. Unknown tokens fail closed
    process.env.VITE_VERONICA_PLUGIN_PACKS = 'wechat-article,evil-pack';
    assert.throws(() => resolveEnabledOfficialPluginPackIds(), /studio-plugin-pack-unknown:evil-pack/);
    assert.deepEqual(parseOfficialPluginPackSelection('../bad').invalidTokens, ['../bad']);
  } finally {
    if (prevVite === undefined) delete process.env.VITE_VERONICA_PLUGIN_PACKS;
    else process.env.VITE_VERONICA_PLUGIN_PACKS = prevVite;
    if (prevNext === undefined) delete process.env.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS;
    else process.env.NEXT_PUBLIC_VERONICA_PLUGIN_PACKS = prevNext;
  }
});

test('Live HTTP standalone BFF serves built dist/{studio,tenant-console,control-plane,public-surfaces}, /diagram-library, /api/config, and manifest', async () => {
  const studioDir = resolve(WEB_ROOT, 'dist/studio');
  const tenantConsoleDir = resolve(WEB_ROOT, 'dist/tenant-console');
  const controlPlaneDir = resolve(WEB_ROOT, 'dist/control-plane');
  const publicSurfacesDir = resolve(WEB_ROOT, 'dist/public-surfaces');
  const hasRealDist =
    existsSync(resolve(studioDir, 'index.html')) &&
    existsSync(resolve(tenantConsoleDir, 'index.html')) &&
    existsSync(resolve(controlPlaneDir, 'index.html')) &&
    existsSync(resolve(publicSurfacesDir, 'index.html'));

  const handle = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    ...(hasRealDist
      ? { studioDir, tenantConsoleDir, controlPlaneDir, publicSurfacesDir }
      : {}),
    env: {
      ...process.env,
      VERONICA_ISOLATED_PREVIEW_ORIGIN: 'https://preview.example.org',
      CONTROL_PLANE_URL: '/admin',
    },
  });

  try {
    // 1. /diagram-library serves valid base64 Mermaid bundle with immutable cache
    const diagRes = await fetch(`${handle.baseUrl}/diagram-library`);
    assert.equal(diagRes.status, 200);
    assert.match(diagRes.headers.get('content-type') ?? '', /^text\/plain/i);
    assert.match(diagRes.headers.get('cache-control') ?? '', /immutable/i);
    const diagBody = await diagRes.text();
    assert.ok(diagBody.length > 100_000, 'expected non-trivial base64 mermaid payload');
    assert.match(diagBody, /^[A-Za-z0-9+/]+=*$/);

    // 2. /api/config returns valid non-secret JSON
    const cfgRes = await fetch(`${handle.baseUrl}/api/config`);
    assert.equal(cfgRes.status, 200);
    const cfg = (await cfgRes.json()) as Record<string, unknown>;
    assert.equal(cfg.isolatedPreviewOrigin, 'https://preview.example.org');
    assert.equal(cfg.controlPlaneUrl, '/admin');
    assert.equal(cfg.platformApiEnabled, true);

    // 3. /api/config/ui-capabilities returns schema-valid UiCapabilityManifestV1 JSON
    const manifestRes = await fetch(`${handle.baseUrl}/api/config/ui-capabilities`);
    assert.equal(manifestRes.status, 200);
    const manifest = (await manifestRes.json()) as {
      version: number;
      app_id: string;
      ui_skills: unknown[];
      ui_extensions: unknown[];
    };
    assert.equal(manifest.version, 1);
    assert.equal(typeof manifest.app_id, 'string');
    assert.ok(Array.isArray(manifest.ui_skills));
    assert.ok(Array.isArray(manifest.ui_extensions));

    if (hasRealDist) {
      // Manifest auto-loaded from dist/studio/ui-capabilities.manifest.json contains studio capabilities
      assert.ok(manifest.ui_extensions.length >= 1, 'built studio manifest must include core extensions');

      // 4. /chat -> Studio SPA HTML + hashed JS asset
      const chatRes = await fetch(`${handle.baseUrl}/chat`);
      assert.equal(chatRes.status, 200);
      assert.equal(chatRes.headers.get('x-frame-options'), 'DENY');
      const chatHtml = await chatRes.text();
      assert.ok(chatHtml.includes('<title>Veronica Studio</title>'), 'expected studio HTML');
      const studioAssetMatch = chatHtml.match(/src="(\/assets\/[^"]+\.js)"/);
      assert.ok(studioAssetMatch, 'expected Vite hashed JS entry in studio index.html');
      const studioAssetRes = await fetch(`${handle.baseUrl}${studioAssetMatch[1]}`);
      assert.equal(studioAssetRes.status, 200);
      assert.match(studioAssetRes.headers.get('cache-control') ?? '', /immutable/i);
      const studioJs = await studioAssetRes.text();
      assert.ok(studioJs.length > 10_000);

      // 5. /tenant/grants & /tenant/api-docs -> Tenant Console SPA HTML + hashed /tenant/assets/*.js
      for (const tenantRoute of ['/tenant/grants', '/tenant/api-docs'] as const) {
        const tenantRes = await fetch(`${handle.baseUrl}${tenantRoute}`);
        assert.equal(tenantRes.status, 200);
        assert.equal(tenantRes.headers.get('x-frame-options'), 'DENY');
        const tenantHtml = await tenantRes.text();
        assert.ok(tenantHtml.includes('<title>Veronica Tenant Console</title>'), `expected tenant-console HTML on ${tenantRoute}`);
        const tenantAssetMatch = tenantHtml.match(/src="(\/tenant\/assets\/[^"]+\.js)"/);
        assert.ok(tenantAssetMatch, 'expected Vite hashed JS entry under /tenant/assets/ in tenant-console index.html');
        const tenantAssetRes = await fetch(`${handle.baseUrl}${tenantAssetMatch[1]}`);
        assert.equal(tenantAssetRes.status, 200);
        assert.match(tenantAssetRes.headers.get('cache-control') ?? '', /immutable/i);
        const tenantJs = await tenantAssetRes.text();
        assert.ok(tenantJs.length > 10_000);
        assert.equal(tenantJs.includes('monaco-editor'), false, 'tenant-console bundle must not include monaco-editor');
      }

      // 6. /admin/tenants & /admin/api-docs -> Control Plane SPA HTML + hashed /admin/assets/*.js
      for (const adminRoute of ['/admin/tenants', '/admin/api-docs'] as const) {
        const adminRes = await fetch(`${handle.baseUrl}${adminRoute}`);
        assert.equal(adminRes.status, 200);
        const adminHtml = await adminRes.text();
        assert.ok(adminHtml.includes('<title>Veronica Control Plane</title>'), `expected control-plane HTML on ${adminRoute}`);
        const adminAssetMatch = adminHtml.match(/src="(\/admin\/assets\/[^"]+\.js)"/);
        assert.ok(adminAssetMatch, 'expected Vite hashed JS entry under /admin/assets/ in control-plane index.html');
        const adminAssetRes = await fetch(`${handle.baseUrl}${adminAssetMatch[1]}`);
        assert.equal(adminAssetRes.status, 200);
        assert.match(adminAssetRes.headers.get('cache-control') ?? '', /immutable/i);
        const adminJs = await adminAssetRes.text();
        assert.ok(adminJs.length > 10_000);
        assert.equal(adminJs.includes('monaco-editor'), false, 'control-plane bundle must not include monaco-editor');
      }

      // 7. /share/abc -> Public Surfaces SPA HTML + hashed /_public/assets/*.js
      const shareRes = await fetch(`${handle.baseUrl}/share/abc`);
      assert.equal(shareRes.status, 200);
      const shareHtml = await shareRes.text();
      assert.ok(shareHtml.includes('<title>Veronica Public Surface</title>'), 'expected public-surfaces HTML');
      const pubAssetMatch = shareHtml.match(/src="(\/_public\/assets\/[^"]+\.js)"/);
      assert.ok(pubAssetMatch, 'expected Vite hashed JS entry under /_public/assets/ in public-surfaces index.html');
      const pubAssetRes = await fetch(`${handle.baseUrl}${pubAssetMatch[1]}`);
      assert.equal(pubAssetRes.status, 200);
      assert.match(pubAssetRes.headers.get('cache-control') ?? '', /immutable/i);
      const pubJs = await pubAssetRes.text();
      assert.ok(pubJs.length > 10_000);
      assert.equal(pubJs.includes('monaco-editor'), false, 'public-surfaces bundle must not include monaco-editor');

      // 8. /p/abc -> Public Surfaces SPA HTML WITH strict /p/* isolation headers
      const handoffRes = await fetch(`${handle.baseUrl}/p/abc`);
      assert.equal(handoffRes.status, 200);
      assert.equal(handoffRes.headers.get('referrer-policy'), 'no-referrer');
      assert.equal(handoffRes.headers.get('cache-control'), 'no-store, private');
      assert.equal(handoffRes.headers.get('x-robots-tag'), 'noindex, nofollow');
      assert.equal(handoffRes.headers.get('x-frame-options'), 'DENY');
      const handoffHtml = await handoffRes.text();
      assert.ok(handoffHtml.includes('<title>Veronica Public Surface</title>'));

      // 9. Built CSS for all 3 authenticated SPAs retains native @view-transition for smooth cross-SPA switching
      for (const [label, dir] of [
        ['studio', studioDir],
        ['tenant-console', tenantConsoleDir],
        ['control-plane', controlPlaneDir],
      ] as const) {
        const cssFiles = readdirSync(resolve(dir, 'assets')).filter((f) => f.endsWith('.css'));
        assert.ok(cssFiles.length >= 1, `dist/${label}/assets must emit CSS`);
        const combinedCss = cssFiles.map((f) => readFileSync(resolve(dir, 'assets', f), 'utf8')).join('\n');
        assert.ok(
          combinedCss.includes('@view-transition'),
          `dist/${label}/assets/*.css must preserve @view-transition`,
        );
      }
    }
  } finally {
    await handle.close();
  }
});

test('Split-origin dist/{tenant-console,control-plane,public-surfaces} serve icon.png & logo.png without studioDir and exclude diagram-library', async () => {
  const studioDir = resolve(WEB_ROOT, 'dist/studio');
  const tenantConsoleDir = resolve(WEB_ROOT, 'dist/tenant-console');
  const controlPlaneDir = resolve(WEB_ROOT, 'dist/control-plane');
  const publicSurfacesDir = resolve(WEB_ROOT, 'dist/public-surfaces');
  const hasRealDist =
    existsSync(resolve(studioDir, 'index.html')) &&
    existsSync(resolve(tenantConsoleDir, 'index.html')) &&
    existsSync(resolve(controlPlaneDir, 'index.html')) &&
    existsSync(resolve(publicSurfacesDir, 'index.html'));
  if (!hasRealDist) {
    return;
  }

  const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

  // 1. Verify disk artifacts: tiny brand icons present in all 4 SPAs; 3 MB diagram-library ONLY in studio
  assert.equal(existsSync(resolve(studioDir, 'diagram-library')), true, 'dist/studio must include diagram-library');
  for (const [label, dir] of [
    ['dist/tenant-console', tenantConsoleDir],
    ['dist/control-plane', controlPlaneDir],
    ['dist/public-surfaces', publicSurfacesDir],
  ] as const) {
    assert.equal(
      existsSync(resolve(dir, 'diagram-library')),
      false,
      `${label} must NOT duplicate the 3 MB diagram-library asset`,
    );
    for (const iconName of ['icon.png', 'logo.png'] as const) {
      const absIcon = resolve(dir, iconName);
      assert.equal(existsSync(absIcon), true, `${label}/${iconName} must exist for split-origin deployments`);
      assert.ok(readFileSync(absIcon).subarray(0, 8).equals(PNG_MAGIC), `${label}/${iconName} must be valid PNG`);
    }
  }

  // 2. Split-origin Tenant Console BFF (NO studioDir, NO controlPlaneDir, BFF_ENABLE_PLATFORM_API=0)
  const tcBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    tenantConsoleDir,
    env: { ...process.env, BFF_ENABLE_PLATFORM_API: '0' },
  });
  try {
    const tcHtmlRes = await fetch(`${tcBff.baseUrl}/tenant/grants`);
    assert.equal(tcHtmlRes.status, 200);
    const tcHtml = await tcHtmlRes.text();
    const tcIconMatch = tcHtml.match(/<link\s+rel="icon"\s+href="([^"]+)"/i);
    assert.ok(tcIconMatch, 'tenant-console HTML must declare an icon link');
    assert.equal(tcIconMatch[1], '/tenant/icon.png', 'tenant-console favicon must use its /tenant/ base');

    const tcIconRes = await fetch(`${tcBff.baseUrl}${tcIconMatch[1]}`);
    assert.equal(tcIconRes.status, 200);
    assert.equal(tcIconRes.headers.get('content-type'), 'image/png');
    assert.ok(Buffer.from(await tcIconRes.arrayBuffer()).subarray(0, 8).equals(PNG_MAGIC));

    const tcLogoRes = await fetch(`${tcBff.baseUrl}/tenant/logo.png`);
    assert.equal(tcLogoRes.status, 200);
    assert.equal(tcLogoRes.headers.get('content-type'), 'image/png');
    assert.ok(Buffer.from(await tcLogoRes.arrayBuffer()).subarray(0, 8).equals(PNG_MAGIC));

    // Verify compiled Tenant Console bundle resolves brand logo under /tenant/ (never hardcoded root /logo.png)
    const tcAssetMatch = tcHtml.match(/src="(\/tenant\/assets\/[^"]+\.js)"/);
    assert.ok(tcAssetMatch, 'expected Vite hashed JS entry in tenant-console index.html');
    const tcBundleJs = await (await fetch(`${tcBff.baseUrl}${tcAssetMatch[1]}`)).text();
    assert.equal(
      /logoImageUrl:\s*['"`]\/logo\.png['"`]/.test(tcBundleJs),
      false,
      'tenant-console bundle must not hardcode root /logo.png',
    );
    assert.ok(
      tcBundleJs.includes('/tenant/') && tcBundleJs.includes('logo.png'),
      'tenant-console bundle must resolve logo.png against the /tenant/ base URL',
    );

    // Platform API stays fail-closed (403 platform-api-disabled) on customer-facing Tenant Console edge
    const platBlockedRes = await fetch(`${tcBff.baseUrl}/api/platform/tenants`);
    assert.equal(platBlockedRes.status, 403);
    const platBlockedJson = (await platBlockedRes.json()) as { error?: string };
    assert.equal(platBlockedJson.error, 'platform-api-disabled');
  } finally {
    await tcBff.close();
  }

  // 3. Split-origin Control Plane BFF (NO studioDir mounted)
  const cpBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    controlPlaneDir,
    env: { ...process.env },
  });
  try {
    const cpHtmlRes = await fetch(`${cpBff.baseUrl}/admin/tenants`);
    assert.equal(cpHtmlRes.status, 200);
    const cpHtml = await cpHtmlRes.text();
    const cpIconMatch = cpHtml.match(/<link\s+rel="icon"\s+href="([^"]+)"/i);
    assert.ok(cpIconMatch, 'control-plane HTML must declare an icon link');
    assert.equal(cpIconMatch[1], '/admin/icon.png', 'control-plane favicon must use its /admin/ base');

    const cpIconRes = await fetch(`${cpBff.baseUrl}${cpIconMatch[1]}`);
    assert.equal(cpIconRes.status, 200);
    assert.equal(cpIconRes.headers.get('content-type'), 'image/png');
    assert.ok(Buffer.from(await cpIconRes.arrayBuffer()).subarray(0, 8).equals(PNG_MAGIC));

    const cpLogoRes = await fetch(`${cpBff.baseUrl}/admin/logo.png`);
    assert.equal(cpLogoRes.status, 200);
    assert.equal(cpLogoRes.headers.get('content-type'), 'image/png');
    assert.ok(Buffer.from(await cpLogoRes.arrayBuffer()).subarray(0, 8).equals(PNG_MAGIC));

    // Verify compiled Control Plane bundle resolves brand logo under /admin/ (never hardcoded root /logo.png)
    const cpAssetMatch = cpHtml.match(/src="(\/admin\/assets\/[^"]+\.js)"/);
    assert.ok(cpAssetMatch, 'expected Vite hashed JS entry in control-plane index.html');
    const cpBundleJs = await (await fetch(`${cpBff.baseUrl}${cpAssetMatch[1]}`)).text();
    assert.equal(
      /logoImageUrl:\s*['"`]\/logo\.png['"`]/.test(cpBundleJs),
      false,
      'control-plane bundle must not hardcode root /logo.png',
    );
    assert.ok(
      cpBundleJs.includes('/admin/') && cpBundleJs.includes('logo.png'),
      'control-plane bundle must resolve logo.png against the /admin/ base URL',
    );
  } finally {
    await cpBff.close();
  }

  // 4. Split-origin Public Surfaces BFF (NO studioDir mounted)
  const pubBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    publicSurfacesDir,
    env: { ...process.env },
  });
  try {
    for (const routePath of ['/share/abc', '/p/abc'] as const) {
      const pubHtmlRes = await fetch(`${pubBff.baseUrl}${routePath}`);
      assert.equal(pubHtmlRes.status, 200);
      const pubHtml = await pubHtmlRes.text();
      const pubIconMatch = pubHtml.match(/<link\s+rel="icon"\s+href="([^"]+)"/i);
      assert.ok(pubIconMatch, `public-surfaces HTML on ${routePath} must declare an icon link`);
      assert.equal(pubIconMatch[1], '/_public/icon.png', 'public-surfaces favicon must use its /_public/ base');
    }

    const pubIconRes = await fetch(`${pubBff.baseUrl}/_public/icon.png`);
    assert.equal(pubIconRes.status, 200);
    assert.equal(pubIconRes.headers.get('content-type'), 'image/png');
    assert.ok(Buffer.from(await pubIconRes.arrayBuffer()).subarray(0, 8).equals(PNG_MAGIC));

    const pubLogoRes = await fetch(`${pubBff.baseUrl}/_public/logo.png`);
    assert.equal(pubLogoRes.status, 200);
    assert.equal(pubLogoRes.headers.get('content-type'), 'image/png');
    assert.ok(Buffer.from(await pubLogoRes.arrayBuffer()).subarray(0, 8).equals(PNG_MAGIC));
  } finally {
    await pubBff.close();
  }
});
