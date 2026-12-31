import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import test from 'node:test';

import {
  clearShellSessionSnapshot,
  readShellSessionSnapshot,
  SHELL_SESSION_SNAPSHOT_KEY,
  SHELL_SESSION_SNAPSHOT_TTL_MS,
  writeShellSessionSnapshot,
} from '../lib/shellNavSnapshot.ts';
import {
  extractSpaPreloadAssets,
  normalizeSameOriginSpaHref,
  prefetchSpaPlane,
  resetSpaPlanePrefetchCacheForTests,
} from '../lib/prefetchSpaPlane.ts';
import {
  DEFAULT_CLIENT_RUNTIME_CONFIG,
  fetchRuntimeConfig,
  getCachedRuntimeConfig,
  hasCachedRuntimeConfig,
  readRuntimeConfigSnapshot,
  resetRuntimeConfigCacheForTests,
  RUNTIME_CONFIG_SNAPSHOT_KEY,
  RUNTIME_CONFIG_SNAPSHOT_TTL_MS,
} from '../lib/runtimeConfigClient.ts';
import {
  extractSpaPlaneManifest,
  getActiveSpaPlaneId,
  handleSpaPlaneAnchorClick,
  isHotNavigableAnchorClick,
  navigateSpaPlane,
  registerSpaPlane,
  resetSpaPlaneHostForTests,
  resolveSpaPlaneIdForPathname,
} from '../lib/spaPlaneHost.ts';
import { buildStudioCspReportOnly } from '../lib/security/csp.ts';
import type { SessionInfoResponse } from '../lib/studioApi.ts';

const WEB_ROOT = resolve(import.meta.dirname, '..');

class MemoryStorage implements Storage {
  private readonly store = new Map<string, string>();
  get length(): number {
    return this.store.size;
  }
  clear(): void {
    this.store.clear();
  }
  getItem(key: string): string | null {
    return this.store.has(key) ? (this.store.get(key) ?? null) : null;
  }
  key(index: number): string | null {
    return Array.from(this.store.keys())[index] ?? null;
  }
  removeItem(key: string): void {
    this.store.delete(key);
  }
  setItem(key: string, value: string): void {
    this.store.set(key, String(value));
  }
}

interface MockElement {
  tagName: string;
  attrs: Map<string, string>;
  setAttribute(name: string, value: string): void;
  getAttribute(name: string): string | null;
}

function createMockDocument(initialLinks: Array<{ rel: string; href: string }> = []) {
  const appended: MockElement[] = [];
  const makeEl = (tagName: string): MockElement => {
    const attrs = new Map<string, string>();
    return {
      tagName,
      attrs,
      setAttribute(name: string, value: string) {
        attrs.set(name.toLowerCase(), value);
      },
      getAttribute(name: string) {
        return attrs.get(name.toLowerCase()) ?? null;
      },
    };
  };

  for (const init of initialLinks) {
    const el = makeEl('link');
    el.setAttribute('rel', init.rel);
    el.setAttribute('href', init.href);
    appended.push(el);
  }

  const head = {
    getElementsByTagName(tag: string) {
      return appended.filter((el) => el.tagName.toLowerCase() === tag.toLowerCase());
    },
    querySelectorAll(selector: string) {
      return appended.filter((el) => el.tagName.toLowerCase() === selector.toLowerCase());
    },
    appendChild(el: MockElement) {
      appended.push(el);
      return el;
    },
  };

  const doc = {
    head,
    createElement(tag: string) {
      return makeEl(tag);
    },
  } as unknown as Document;

  return { doc, links: appended };
}

function makeAuthenticatedSession(nowMs: number): SessionInfoResponse {
  return {
    authenticated: true,
    session: {
      tenantId: 'acme',
      principalId: 'alice-admin',
      displayName: 'Alice Admin',
      email: 'alice@acme.example',
      provider: 'local-dev',
      expiresAt: Math.floor(nowMs / 1000) + 3600,
    },
    csrfToken: 'super-secret-csrf-token-must-never-be-stored',
    tenantPermissions: ['agent:turn:execute', 'agent:grant:write', 'module:manage'],
    tenantRoles: ['tenant-admin'],
    tenantState: 'active',
    rbacEnabled: true,
    platformPermissions: ['platform:tenant:read'],
    platformRoles: ['platform-operator'],
    platformRbacConfigured: true,
    hitlApprovalTools: ['shell_exec'],
    authProvider: {
      id: 'local-dev',
      displayName: 'Local Dev',
      isDevelopmentMode: true,
      personas: [
        {
          id: 'p1',
          label: 'Alice',
          description: 'Admin',
          tenantId: 'acme',
          principalId: 'alice-admin',
          badge: 'Admin',
        },
      ],
    },
    health: { status: 'ok', maturity: { production_approved: false } },
    ready: { status: 'ready' },
  };
}

test('shellNavSnapshot: strips csrfToken unconditionally, clears on unauthenticated, enforces TTL and fails closed', () => {
  const storage = new MemoryStorage();
  const now = 1_750_000_000_000;
  const liveSession = makeAuthenticatedSession(now);

  // 1. Write authenticated session -> raw sessionStorage MUST contain ZERO csrfToken
  writeShellSessionSnapshot(liveSession, { storage, now });
  const rawStored = storage.getItem(SHELL_SESSION_SNAPSHOT_KEY);
  assert.ok(rawStored, 'expected authenticated snapshot to be persisted');
  assert.equal(rawStored.includes('csrfToken'), false, 'sessionStorage payload must NEVER mention csrfToken');
  assert.equal(
    rawStored.includes('super-secret-csrf-token-must-never-be-stored'),
    false,
    'sessionStorage payload must NEVER contain csrfToken secret value',
  );

  // 2. Read back within TTL -> non-secret UI fields preserved and `'csrfToken' in parsed === false`
  const parsed = readShellSessionSnapshot({ storage, now: now + 10_000 });
  assert.ok(parsed, 'expected valid snapshot within TTL');
  assert.equal('csrfToken' in parsed, false, 'readShellSessionSnapshot must omit csrfToken property completely');
  assert.equal(parsed.csrfToken, undefined);
  assert.equal(parsed.authenticated, true);
  assert.equal(parsed.session?.tenantId, 'acme');
  assert.equal(parsed.session?.principalId, 'alice-admin');
  assert.deepEqual(parsed.tenantPermissions, ['agent:turn:execute', 'agent:grant:write', 'module:manage']);
  assert.deepEqual(parsed.platformPermissions, ['platform:tenant:read']);
  assert.equal(parsed.rbacEnabled, true);

  // 3. Even if storage is manually tampered to inject csrfToken, readShellSessionSnapshot strips it
  const tamperedEnvelope = JSON.parse(rawStored) as { v: 1; savedAt: number; data: Record<string, unknown> };
  tamperedEnvelope.data.csrfToken = 'tampered-injected-csrf';
  storage.setItem(SHELL_SESSION_SNAPSHOT_KEY, JSON.stringify(tamperedEnvelope));
  const afterTamper = readShellSessionSnapshot({ storage, now: now + 10_000 });
  assert.ok(afterTamper);
  assert.equal('csrfToken' in afterTamper, false, 'tampered csrfToken in sessionStorage must be stripped on read');
  assert.equal(afterTamper.csrfToken, undefined);

  // 4. Expired TTL clears snapshot and returns null
  const expired = readShellSessionSnapshot({
    storage,
    now: now + SHELL_SESSION_SNAPSHOT_TTL_MS + 1,
  });
  assert.equal(expired, null);
  assert.equal(storage.getItem(SHELL_SESSION_SNAPSHOT_KEY), null, 'expired snapshot must be removed');

  // 5. Far-future tampered savedAt fails closed
  writeShellSessionSnapshot(liveSession, { storage, now: now + 120_000 });
  assert.equal(readShellSessionSnapshot({ storage, now }), null);
  assert.equal(storage.getItem(SHELL_SESSION_SNAPSHOT_KEY), null);

  // 6. Expired session.expiresAt fails closed
  writeShellSessionSnapshot(liveSession, { storage, now });
  const afterSessionExpiry = now + 3601 * 1000;
  // Write a snapshot saved just before expiry so envelope TTL is fresh but session.expiresAt has passed
  const freshEnvExpiredSession = {
    v: 1,
    savedAt: afterSessionExpiry - 1000,
    data: { ...makeAuthenticatedSession(now), csrfToken: undefined },
  };
  storage.setItem(SHELL_SESSION_SNAPSHOT_KEY, JSON.stringify(freshEnvExpiredSession));
  assert.equal(readShellSessionSnapshot({ storage, now: afterSessionExpiry }), null);

  // 7. Unauthenticated session clears existing snapshot and refuses to store
  writeShellSessionSnapshot(liveSession, { storage, now });
  assert.ok(storage.getItem(SHELL_SESSION_SNAPSHOT_KEY));
  writeShellSessionSnapshot(
    {
      authenticated: false,
      authProvider: liveSession.authProvider,
      health: null,
      ready: null,
    },
    { storage, now },
  );
  assert.equal(
    storage.getItem(SHELL_SESSION_SNAPSHOT_KEY),
    null,
    'unauthenticated response must clear existing snapshot',
  );

  // 8. Malformed JSON and invalid schema fail closed to null
  storage.setItem(SHELL_SESSION_SNAPSHOT_KEY, '{not-valid-json');
  assert.equal(readShellSessionSnapshot({ storage, now }), null);
  assert.equal(storage.getItem(SHELL_SESSION_SNAPSHOT_KEY), null);

  storage.setItem(SHELL_SESSION_SNAPSHOT_KEY, JSON.stringify({ v: 2, savedAt: now, data: liveSession }));
  assert.equal(readShellSessionSnapshot({ storage, now }), null);

  // 9. Explicit clear + restricted throwing storage fail closed without throwing
  writeShellSessionSnapshot(liveSession, { storage, now });
  clearShellSessionSnapshot({ storage });
  assert.equal(storage.getItem(SHELL_SESSION_SNAPSHOT_KEY), null);

  const throwingStorage = {
    getItem() {
      throw new Error('SecurityError');
    },
    setItem() {
      throw new Error('QuotaExceededError');
    },
    removeItem() {
      throw new Error('SecurityError');
    },
  };
  assert.doesNotThrow(() => writeShellSessionSnapshot(liveSession, { storage: throwingStorage, now }));
  assert.equal(readShellSessionSnapshot({ storage: throwingStorage, now }), null);
  assert.doesNotThrow(() => clearShellSessionSnapshot({ storage: throwingStorage }));
});

test('runtimeConfigClient: persists non-secret sessionStorage snapshot, boots Frame 0 synchronously, revalidates live, and resets cleanly', async () => {
  const prevWindow = globalThis.window;
  const mockSessionStorage = new MemoryStorage();

  Object.defineProperty(globalThis, 'window', {
    value: {
      location: { hostname: 'studio.example.org' },
      sessionStorage: mockSessionStorage,
    },
    configurable: true,
    writable: true,
  });

  try {
    resetRuntimeConfigCacheForTests();
    assert.equal(hasCachedRuntimeConfig(), false);
    assert.deepEqual(getCachedRuntimeConfig(), DEFAULT_CLIENT_RUNTIME_CONFIG);

    // 1. Live fetch populates in-memory cache AND non-secret sessionStorage snapshot
    let fetchCount = 0;
    const mockFetch = (async () => {
      fetchCount += 1;
      return new Response(
        JSON.stringify({
          isolatedPreviewOrigin: 'https://preview.other-site.test',
          allowSandboxedHtmlInteraction: true,
          controlPlaneUrl: '/admin',
          platformApiEnabled: false,
        }),
        { status: 200, headers: { 'content-type': 'application/json' } },
      );
    }) as unknown as typeof fetch;

    const cfg = await fetchRuntimeConfig({ fetchImpl: mockFetch });
    assert.equal(fetchCount, 1);
    assert.equal(cfg.platformApiEnabled, false);
    assert.equal(cfg.isolatedPreviewOrigin, 'https://preview.other-site.test');
    assert.equal(hasCachedRuntimeConfig(), true);

    const savedSnapshotRaw = mockSessionStorage.getItem(RUNTIME_CONFIG_SNAPSHOT_KEY);
    assert.ok(savedSnapshotRaw, 'expected runtime config snapshot in sessionStorage');
    const snapshot = readRuntimeConfigSnapshot({ storage: mockSessionStorage });
    assert.deepEqual(snapshot, {
      isolatedPreviewOrigin: 'https://preview.other-site.test',
      allowSandboxedHtmlInteraction: true,
      controlPlaneUrl: '/admin',
      platformApiEnabled: false,
    });

    // 2. Simulate cross-SPA reload: reset in-memory cache while preserving sessionStorage snapshot
    resetRuntimeConfigCacheForTests();
    assert.equal(mockSessionStorage.getItem(RUNTIME_CONFIG_SNAPSHOT_KEY), null, 'resetRuntimeConfigCacheForTests must clear sessionStorage snapshot');
    mockSessionStorage.setItem(RUNTIME_CONFIG_SNAPSHOT_KEY, savedSnapshotRaw);

    assert.equal(hasCachedRuntimeConfig(), false, 'in-memory cache starts empty on new SPA load');
    assert.equal(
      getCachedRuntimeConfig().platformApiEnabled,
      false,
      'getCachedRuntimeConfig must synchronously return sessionStorage snapshot on Frame 0',
    );
    assert.equal(
      getCachedRuntimeConfig().isolatedPreviewOrigin,
      'https://preview.other-site.test',
    );

    // Background fetchRuntimeConfig still revalidates live `/api/config` because in-memory cache is empty!
    const revalidated = await fetchRuntimeConfig({
      fetchImpl: (async () => {
        fetchCount += 1;
        return new Response(
          JSON.stringify({
            isolatedPreviewOrigin: 'https://preview.other-site.test',
            allowSandboxedHtmlInteraction: false,
            controlPlaneUrl: '/admin',
            platformApiEnabled: true,
          }),
          { status: 200, headers: { 'content-type': 'application/json' } },
        );
      }) as unknown as typeof fetch,
    });
    assert.equal(fetchCount, 2, 'fetchRuntimeConfig must still revalidate live /api/config on fresh SPA mount');
    assert.equal(revalidated.platformApiEnabled, true);
    assert.equal(getCachedRuntimeConfig().platformApiEnabled, true);

    // 3. Expired snapshot fails closed to null
    const now = Date.now();
    assert.equal(
      readRuntimeConfigSnapshot({
        storage: mockSessionStorage,
        now: now + RUNTIME_CONFIG_SNAPSHOT_TTL_MS + 1000,
      }),
      null,
    );

    // 4. Malformed snapshot fails closed to DEFAULT_CLIENT_RUNTIME_CONFIG
    resetRuntimeConfigCacheForTests();
    mockSessionStorage.setItem(RUNTIME_CONFIG_SNAPSHOT_KEY, '{broken');
    assert.deepEqual(getCachedRuntimeConfig(), DEFAULT_CLIENT_RUNTIME_CONFIG);
  } finally {
    resetRuntimeConfigCacheForTests();
    if (prevWindow === undefined) {
      Reflect.deleteProperty(globalThis, 'window');
    } else {
      Object.defineProperty(globalThis, 'window', {
        value: prevWindow,
        configurable: true,
        writable: true,
      });
    }
  }
});

test('prefetchSpaPlane: extracts only safe same-origin assets, rejects cross-origin/protocol-relative URLs, and deduplicates <link> tags', async () => {
  resetSpaPlanePrefetchCacheForTests();

  // 1. Path normalization & rejection
  assert.equal(normalizeSameOriginSpaHref('/chat'), '/chat');
  assert.equal(normalizeSameOriginSpaHref('/tenant/'), '/tenant');
  assert.equal(normalizeSameOriginSpaHref('/admin/tenants?tab=x#top'), '/admin/tenants');
  assert.equal(normalizeSameOriginSpaHref('https://evil.example/admin'), null);
  assert.equal(normalizeSameOriginSpaHref('http://evil.example/tenant'), null);
  assert.equal(normalizeSameOriginSpaHref('//evil.example/admin'), null);
  assert.equal(normalizeSameOriginSpaHref('javascript:alert(1)'), null);
  assert.equal(normalizeSameOriginSpaHref('/tenant/../etc/passwd'), null);
  assert.equal(normalizeSameOriginSpaHref(''), null);

  // 2. HTML extraction allowlist & rejection
  const sampleHtml = `<!doctype html>
<html>
  <head>
    <link rel="icon" href="/tenant/icon.png" />
    <script type="module" crossorigin src="/tenant/assets/index-AbC123.js"></script>
    <link rel="modulepreload" crossorigin href="/tenant/assets/vendor_chunk-Xy9.js" />
    <link href='/tenant/assets/index-Def456.css' rel='stylesheet' crossorigin />
    <!-- Malicious / non-module / cross-origin / traversal tags that MUST be rejected -->
    <script type="module" src="https://evil.example/tenant/assets/pwn.js"></script>
    <script type="module" src="//evil.example/assets/pwn.js"></script>
    <script type="module" src="/tenant/assets/../secret.js"></script>
    <script type="module" src="/assets/ok.js?token=1"></script>
    <script src="/tenant/assets/non-module.js"></script>
    <link rel="stylesheet" href="https://evil.example/assets/pwn.css" />
    <link rel="stylesheet" href="//evil.example/assets/pwn.css" />
    <link rel="stylesheet" href="/evil.css" />
  </head>
</html>`;

  const extracted = extractSpaPreloadAssets(sampleHtml);
  assert.deepEqual(extracted.scripts, [
    '/tenant/assets/index-AbC123.js',
    '/tenant/assets/vendor_chunk-Xy9.js',
  ]);
  assert.deepEqual(extracted.styles, ['/tenant/assets/index-Def456.css']);

  // 3. End-to-end prefetchSpaPlane deduplication & CSP-safe head injection
  const { doc, links } = createMockDocument([
    // Already present in head -> must NOT be duplicated
    { rel: 'modulepreload', href: '/tenant/assets/vendor_chunk-Xy9.js' },
  ]);
  const fetchCalls: Array<{ url: string; init: RequestInit | undefined }> = [];
  const mockFetch = (async (input: string | URL | Request, init?: RequestInit) => {
    fetchCalls.push({ url: String(input), init });
    return new Response(sampleHtml, {
      status: 200,
      headers: { 'content-type': 'text/html; charset=utf-8' },
    });
  }) as unknown as typeof fetch;

  // Cross-origin & protocol-relative URLs never trigger fetch
  await prefetchSpaPlane('https://evil.example/admin', { fetchImpl: mockFetch, doc });
  await prefetchSpaPlane('//evil.example/tenant', { fetchImpl: mockFetch, doc });
  assert.equal(fetchCalls.length, 0);

  // First hover on /tenant fetches once and appends only missing links
  await prefetchSpaPlane('/tenant', { fetchImpl: mockFetch, doc });
  assert.equal(fetchCalls.length, 1);
  assert.equal(fetchCalls[0]?.url, '/tenant');
  assert.equal(fetchCalls[0]?.init?.credentials, 'same-origin');
  assert.equal((fetchCalls[0]?.init as Record<string, unknown> | undefined)?.priority, 'low');

  // Repeated hover/focus with trailing slash or query string deduplicates cleanly
  await prefetchSpaPlane('/tenant/', { fetchImpl: mockFetch, doc });
  await prefetchSpaPlane('/tenant?foo=bar', { fetchImpl: mockFetch, doc });
  assert.equal(fetchCalls.length, 1, 'repeated calls for same normalized plane path must be deduplicated');

  const relHrefPairs = links.map((el) => ({
    rel: el.getAttribute('rel'),
    as: el.getAttribute('as'),
    href: el.getAttribute('href'),
    crossorigin: el.getAttribute('crossorigin'),
  }));
  assert.deepEqual(relHrefPairs, [
    { rel: 'modulepreload', as: null, href: '/tenant/assets/vendor_chunk-Xy9.js', crossorigin: null },
    { rel: 'modulepreload', as: null, href: '/tenant/assets/index-AbC123.js', crossorigin: '' },
    { rel: 'prefetch', as: 'style', href: '/tenant/assets/index-Def456.css', crossorigin: '' },
  ]);

  // Network error fails silently without throwing
  await assert.doesNotReject(() =>
    prefetchSpaPlane('/admin', {
      fetchImpl: (async () => {
        throw new Error('network-offline');
      }) as unknown as typeof fetch,
      doc,
    }),
  );

  resetSpaPlanePrefetchCacheForTests();
});

test('All 3 authenticated SPAs include pre-CSS dark/light inline <style>, CSP allows it, and View Transitions CSS is preserved in source & dist', () => {
  const expectedSurfaceCss =
    'html,body{background-color:#f5f5f5;color:#171717}html.dark,html.dark body{background-color:#171717;color:#fafafa}';

  for (const app of ['studio', 'tenant-console', 'control-plane'] as const) {
    const html = readFileSync(resolve(WEB_ROOT, `spa/${app}/index.html`), 'utf8');
    const styleIdx = html.indexOf('<style>');
    const scriptIdx = html.indexOf('<script>');
    assert.ok(styleIdx > 0, `spa/${app}/index.html must include inline <style>`);
    assert.ok(scriptIdx > styleIdx, `spa/${app}/index.html inline <style> must precede pre-paint <script>`);
    assert.ok(
      html.includes(expectedSurfaceCss),
      `spa/${app}/index.html inline <style> must paint exact light/dark --sidebar surface colors`,
    );
  }

  // CSP verification: style-src allows 'unsafe-inline' in both dev and prod
  for (const isDev of [true, false] as const) {
    const csp = buildStudioCspReportOnly({ isDev, extraOrigins: [] });
    assert.match(csp, /style-src[^;]*'unsafe-inline'/, `CSP (isDev=${isDev}) must allow inline pre-paint <style>`);
  }

  // Source globals.css verification
  const globalsCss = readFileSync(resolve(WEB_ROOT, 'styles/globals.css'), 'utf8');
  assert.match(globalsCss, /@view-transition\s*\{[^}]*navigation:\s*auto\s*;/);
  assert.match(globalsCss, /\.veronica-vt-sidebar:not\(\[data-open="false"\]\)\s*\{[^}]*view-transition-name:\s*veronica-shell-sidebar\s*;/);
  assert.match(globalsCss, /cubic-bezier\(0\.22,\s*1,\s*0\.36,\s*1\)/);
  assert.match(
    globalsCss,
    /@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{[\s\S]*animation-duration:\s*0\.01ms\s*!important\s*;/,
  );

  // Wiring verification in StudioShell, SidebarBrandHeader, and all 3 plane shells
  const shellSrc = readFileSync(resolve(WEB_ROOT, 'components/navigation/StudioShell.tsx'), 'utf8');
  assert.ok(shellSrc.includes('readShellSessionSnapshot'));
  assert.ok(shellSrc.includes('writeShellSessionSnapshot'));
  assert.ok(shellSrc.includes('clearShellSessionSnapshot'));
  assert.ok(shellSrc.includes('initialSnapshot === null'));

  const headerSrc = readFileSync(resolve(WEB_ROOT, 'components/navigation/SidebarBrandHeader.tsx'), 'utf8');
  assert.ok(headerSrc.includes('prefetchSpaPlane'));
  assert.ok(headerSrc.includes('handleSpaPlaneAnchorClick'));
  assert.ok(headerSrc.includes('onPointerEnter'));
  assert.ok(headerSrc.includes('onFocus'));

  const shellConfigSrc = readFileSync(resolve(WEB_ROOT, 'lib/shellConfig.tsx'), 'utf8');
  assert.ok(
    shellConfigSrc.includes("productName: 'Veronica Platform'"),
    'CONTROL_PLANE_BRANDING.productName must stay concise (Veronica Platform) to avoid sidebar truncation',
  );

  for (const relPath of [
    'components/navigation/StudioShell.tsx',
    'components/workspace/WorkspaceClient.tsx',
    'components/tenant/TenantConsoleClient.tsx',
    'components/admin/AdminConsoleClient.tsx',
  ] as const) {
    const src = readFileSync(resolve(WEB_ROOT, relPath), 'utf8');
    const occurrences = src.match(/veronica-vt-sidebar/g) ?? [];
    assert.equal(
      occurrences.length,
      1,
      `${relPath} must apply veronica-vt-sidebar to exactly one desktop sidebar container (found ${occurrences.length})`,
    );
  }

  // Compiled dist CSS & HTML verification (when dist/* has been built)
  const distApps = ['studio', 'tenant-console', 'control-plane'] as const;
  const allBuilt = distApps.every((app) => existsSync(resolve(WEB_ROOT, `dist/${app}/index.html`)));
  if (allBuilt) {
    for (const app of distApps) {
      const builtHtml = readFileSync(resolve(WEB_ROOT, `dist/${app}/index.html`), 'utf8');
      const builtStyleMatch = builtHtml.match(/<style>([\s\S]*?)<\/style>/);
      assert.ok(builtStyleMatch, `dist/${app}/index.html must preserve inline pre-paint <style>`);
      const builtStyleText = builtStyleMatch[1] ?? '';
      assert.ok(
        builtHtml.indexOf('<style>') < builtHtml.indexOf('<script>'),
        `dist/${app}/index.html inline <style> must precede pre-paint <script>`,
      );
      assert.ok(
        builtStyleText.includes('background-color:#f5f5f5') &&
          builtStyleText.includes('color:#171717') &&
          builtStyleText.includes('html.dark,html.dark body') &&
          builtStyleText.includes('background-color:#171717') &&
          builtStyleText.includes('color:#fafafa'),
        `dist/${app}/index.html must preserve pre-CSS dark/light surface <style>`,
      );

      // Verify hover pre-warmer extracts real Vite 8 hashed JS + CSS bundles from built HTML
      const extractedBuilt = extractSpaPreloadAssets(builtHtml);
      assert.ok(
        extractedBuilt.scripts.length >= 1,
        `extractSpaPreloadAssets must extract at least 1 hashed JS module from dist/${app}/index.html`,
      );
      assert.ok(
        extractedBuilt.styles.length >= 1,
        `extractSpaPreloadAssets must extract at least 1 hashed CSS stylesheet from dist/${app}/index.html`,
      );

      const assetsDir = resolve(WEB_ROOT, `dist/${app}/assets`);
      const cssFiles = readdirSync(assetsDir).filter((f) => f.endsWith('.css'));
      assert.ok(cssFiles.length >= 1, `dist/${app}/assets must contain compiled CSS`);
      const combinedCss = cssFiles.map((f) => readFileSync(resolve(assetsDir, f), 'utf8')).join('\n');
      assert.ok(
        combinedCss.includes('@view-transition'),
        `dist/${app}/assets/*.css must preserve @view-transition after Tailwind v4 / Vite minification`,
      );
      assert.match(
        combinedCss,
        /@view-transition\{navigation:auto\}|@view-transition\s*\{\s*navigation:\s*auto\s*;?\s*\}/,
        `dist/${app}/assets/*.css must retain @view-transition { navigation: auto }`,
      );
      assert.ok(
        combinedCss.includes('veronica-shell-sidebar'),
        `dist/${app}/assets/*.css must retain veronica-shell-sidebar view-transition-name`,
      );
    }
  }
});

test('spaPlaneHost: same-origin zero-reload plane swap, back/forward popstate, CSS handoff, and safe fallbacks', async () => {
  resetSpaPlaneHostForTests();
  resetSpaPlanePrefetchCacheForTests();

  // 1. Pathname -> plane routing invariants (excludes public & API paths)
  assert.equal(resolveSpaPlaneIdForPathname('/'), 'studio');
  assert.equal(resolveSpaPlaneIdForPathname('/chat'), 'studio');
  assert.equal(resolveSpaPlaneIdForPathname('/capabilities'), 'studio');
  assert.equal(resolveSpaPlaneIdForPathname('/tenant'), 'tenant-console');
  assert.equal(resolveSpaPlaneIdForPathname('/tenant/api-docs'), 'tenant-console');
  assert.equal(resolveSpaPlaneIdForPathname('/admin'), 'control-plane');
  assert.equal(resolveSpaPlaneIdForPathname('/admin/capabilities'), 'control-plane');
  assert.equal(resolveSpaPlaneIdForPathname('/share/tok123'), null);
  assert.equal(resolveSpaPlaneIdForPathname('/p/tok123'), null);
  assert.equal(resolveSpaPlaneIdForPathname('/api/auth/session'), null);
  assert.equal(resolveSpaPlaneIdForPathname('/_public/index.html'), null);
  assert.equal(resolveSpaPlaneIdForPathname('//evil.example/tenant'), null);
  assert.equal(resolveSpaPlaneIdForPathname('/tenant/../admin'), null);

  // 2. Production manifest extraction rejects Vite dev HMR and untrusted origins
  const devHtml = `<!doctype html><html><head><script type="module" src="/@vite/client"></script><script type="module" src="/spa/tenant-console/main.tsx"></script></head></html>`;
  assert.equal(extractSpaPlaneManifest(devHtml, 'tenant-console'), null);

  const prodTenantHtml = `<!doctype html><html><head><title>Veronica Tenant Console</title><script type="module" crossorigin src="/tenant/assets/index-AAA111.js"></script><link rel="stylesheet" crossorigin href="/tenant/assets/index-BBB222.css"><script type="module" src="https://evil.example/x.js"></script></head><body><div id="root"></div></body></html>`;
  const extracted = extractSpaPlaneManifest(prodTenantHtml, 'tenant-console');
  assert.deepEqual(extracted, {
    planeId: 'tenant-console',
    entryScript: '/tenant/assets/index-AAA111.js',
    styles: ['/tenant/assets/index-BBB222.css'],
    title: 'Veronica Tenant Console',
  });

  // 3. Anchor click eligibility preserves Ctrl/Cmd/Shift/middle-click & rejects cross-origin/public links
  const baseEvt = {
    button: 0,
    metaKey: false,
    ctrlKey: false,
    shiftKey: false,
    altKey: false,
    defaultPrevented: false,
  };
  assert.equal(isHotNavigableAnchorClick(baseEvt, '/tenant', { origin: 'http://127.0.0.1:13921' }), true);
  assert.equal(isHotNavigableAnchorClick({ ...baseEvt, metaKey: true }, '/tenant', { origin: 'http://127.0.0.1:13921' }), false);
  assert.equal(isHotNavigableAnchorClick({ ...baseEvt, ctrlKey: true }, '/tenant', { origin: 'http://127.0.0.1:13921' }), false);
  assert.equal(isHotNavigableAnchorClick({ ...baseEvt, button: 1 }, '/tenant', { origin: 'http://127.0.0.1:13921' }), false);
  assert.equal(isHotNavigableAnchorClick(baseEvt, '/tenant', { origin: 'http://127.0.0.1:13921', target: '_blank' }), false);
  assert.equal(isHotNavigableAnchorClick(baseEvt, 'https://admin.internal.acme.com/admin', { origin: 'http://127.0.0.1:13921' }), false);
  assert.equal(isHotNavigableAnchorClick(baseEvt, '/share/abc', { origin: 'http://127.0.0.1:13921' }), false);

  // 4. Full lifecycle mock: studio -> tenant-console -> studio + popstate + cross-origin fallback
  type FakeLink = {
    attrs: Record<string, string>;
    disabled: boolean;
    listeners: Record<string, Array<() => void>>;
    getAttribute(name: string): string | null;
    setAttribute(name: string, val: string): void;
    addEventListener(type: string, fn: () => void): void;
  };
  const makeLink = (initialAttrs: Record<string, string> = {}): FakeLink => {
    const link: FakeLink = {
      attrs: { ...initialAttrs },
      disabled: false,
      listeners: {},
      getAttribute(name) {
        return name in this.attrs ? this.attrs[name] : null;
      },
      setAttribute(name, val) {
        this.attrs[name] = val;
      },
      addEventListener(type, fn) {
        (this.listeners[type] ??= []).push(fn);
      },
    };
    return link;
  };

  const studioCss = makeLink({ rel: 'stylesheet', href: '/assets/index-STUDIO.css' });
  const headLinks: FakeLink[] = [studioCss];
  const rootChildren: Array<{ attrs: Record<string, string>; style: Record<string, string> }> = [];
  const fakeRoot = {
    replaceChildren(...els: Array<{ attrs: Record<string, string>; style: Record<string, string> }>) {
      rootChildren.splice(0, rootChildren.length, ...els);
    },
  };
  const fakeDoc = {
    title: 'Veronica Studio',
    head: {
      getElementsByTagName(tag: string) {
        return tag === 'link' ? headLinks : [];
      },
      appendChild(el: FakeLink) {
        headLinks.push(el);
        for (const fn of el.listeners.load ?? []) fn();
        return el;
      },
    },
    getElementById(id: string) {
      return id === 'root' ? fakeRoot : null;
    },
    createElement(tag: string) {
      if (tag === 'link') return makeLink();
      return {
        attrs: {} as Record<string, string>,
        style: {} as Record<string, string>,
        setAttribute(k: string, v: string) {
          this.attrs[k] = v;
        },
        getAttribute(k: string) {
          return this.attrs[k] ?? null;
        },
      };
    },
  } as unknown as Document;

  const events: string[] = [];
  const historyCalls: Array<{ kind: 'push' | 'replace'; url: string }> = [];
  const navFallbacks: Array<{ kind: 'assign' | 'replace'; url: string }> = [];
  const popstateHandlers: Array<() => void> = [];
  const fakeWin = {
    location: {
      origin: 'http://127.0.0.1:13921',
      pathname: '/chat',
      search: '',
      hash: '',
      assign(url: string) {
        navFallbacks.push({ kind: 'assign', url });
      },
      replace(url: string) {
        navFallbacks.push({ kind: 'replace', url });
      },
    },
    history: {
      pushState(_s: unknown, _t: string, url: string) {
        historyCalls.push({ kind: 'push', url });
        const u = new URL(url, 'http://127.0.0.1:13921');
        fakeWin.location.pathname = u.pathname;
        fakeWin.location.search = u.search;
        fakeWin.location.hash = u.hash;
      },
      replaceState(_s: unknown, _t: string, url: string) {
        historyCalls.push({ kind: 'replace', url });
        const u = new URL(url, 'http://127.0.0.1:13921');
        fakeWin.location.pathname = u.pathname;
        fakeWin.location.search = u.search;
        fakeWin.location.hash = u.hash;
      },
    },
    addEventListener(type: string, fn: () => void) {
      if (type === 'popstate') popstateHandlers.push(fn);
    },
  } as unknown as Window;

  // Cold-boot Studio plane
  registerSpaPlane(
    'studio',
    {
      title: 'Veronica Studio',
      mount() {
        events.push(`mount:studio@${fakeWin.location.pathname}`);
      },
      unmount() {
        events.push('unmount:studio');
      },
    },
    { doc: fakeDoc, win: fakeWin },
  );
  assert.equal(getActiveSpaPlaneId(), 'studio');
  assert.deepEqual(events, ['mount:studio@/chat']);
  assert.equal(studioCss.getAttribute('data-veronica-plane-css'), 'studio');
  assert.equal(popstateHandlers.length, 1);

  const importedUrls: string[] = [];
  const mockFetch = (async () => ({
    ok: true,
    headers: new Headers({ 'content-type': 'text/html; charset=utf-8' }),
    text: async () => prodTenantHtml,
  })) as unknown as typeof fetch;

  const mockImport = async (url: string) => {
    importedUrls.push(url);
    // Simulates executing tenant-console/main.tsx during hot-import (must NOT double-mount!)
    registerSpaPlane(
      'tenant-console',
      {
        title: 'Veronica Tenant Console',
        mount() {
          events.push(`mount:tenant-console@${fakeWin.location.pathname}${fakeWin.location.search}`);
        },
        unmount() {
          events.push('unmount:tenant-console');
        },
      },
      { doc: fakeDoc, win: fakeWin },
    );
  };

  // Switch studio -> tenant-console via zero-reload hot-swap
  const swapped = await navigateSpaPlane('/tenant/api-docs?view=guide', {
    fetchImpl: mockFetch,
    importImpl: mockImport,
    doc: fakeDoc,
    win: fakeWin,
  });
  assert.equal(swapped, true);
  assert.equal(getActiveSpaPlaneId(), 'tenant-console');
  assert.deepEqual(importedUrls, ['/tenant/assets/index-AAA111.js']);
  assert.deepEqual(events, [
    'mount:studio@/chat',
    'unmount:studio',
    'mount:tenant-console@/tenant/api-docs?view=guide',
  ]);
  assert.equal(fakeDoc.title, 'Veronica Tenant Console');
  assert.equal(navFallbacks.length, 0, 'same-origin production swap must NOT trigger full browser reload');
  assert.equal(studioCss.disabled, true, 'inactive studio CSS should be disabled after swap');
  assert.equal(headLinks[1].disabled, false, 'active tenant CSS should remain enabled');

  // Switch back tenant-console -> studio (already registered in memory -> 0 imports, 0 fetches!)
  const swappedBack = await navigateSpaPlane('/chat', {
    fetchImpl: (() => {
      throw new Error('should not re-fetch already-cached studio manifest');
    }) as unknown as typeof fetch,
    importImpl: () => {
      throw new Error('should not re-import already-registered studio plane');
    },
    doc: fakeDoc,
    win: fakeWin,
  });
  assert.equal(swappedBack, true);
  assert.equal(getActiveSpaPlaneId(), 'studio');
  assert.equal(studioCss.disabled, false, 'studio CSS should be re-enabled on return');
  assert.equal(headLinks[1].disabled, true, 'tenant CSS should be disabled on return');

  // Cross-origin split deployment falls back cleanly to window.location.assign
  const crossOriginSwapped = await navigateSpaPlane('https://admin.internal.acme.com/admin', {
    doc: fakeDoc,
    win: fakeWin,
  });
  assert.equal(crossOriginSwapped, false);
  assert.deepEqual(navFallbacks, [{ kind: 'assign', url: 'https://admin.internal.acme.com/admin' }]);

  // handleSpaPlaneAnchorClick prevents default on normal same-origin click
  let prevented = false;
  handleSpaPlaneAnchorClick(
    {
      ...baseEvt,
      preventDefault() {
        prevented = true;
      },
    },
    '/tenant',
    { doc: fakeDoc, win: fakeWin, fetchImpl: mockFetch, importImpl: mockImport },
  );
  assert.equal(prevented, true);

  resetSpaPlaneHostForTests();
  resetSpaPlanePrefetchCacheForTests();
});
