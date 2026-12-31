import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { previewServer } from '../scripts/preview-server.ts';
import { parsePreviewDescriptor } from '../lib/preview/contract.ts';
import { resolvePreviewRenderer } from '../lib/preview/registry.ts';

const webRoot = path.resolve(import.meta.dirname, '..');

function makeInteractiveHtmlDescriptor() {
  return parsePreviewDescriptor({
    schema_version: 1,
    descriptor_id: 'pdesc_iso_runtime_1',
    filename: 'chart.html',
    source: { kind: 'sandbox_file', session_id: 'sess-1', path: '/mnt/user-data/workspace/chart.html' },
    representation: {
      representation_id: 'prep_iso_1',
      role: 'source',
      format: 'html',
      mime_type: 'text/html; charset=utf-8',
      transport_kind: 'inline',
      isolation_tier: 'isolated_origin_iframe',
      byte_length: 64,
      version_token: 'sbx:1234567890abcdef',
      etag: '"opaque1234567890"',
      content_digest: 'a'.repeat(64),
      truncated: false,
      size_limit_bytes: 1024 * 1024,
      page_count: null,
      sheet_names: [],
      media_metadata: {},
      closure_digest: 'b'.repeat(64),
      converter_id: null,
      converter_version: null,
      degraded_reason: null,
    },
    allowed_actions: {
      read: true,
      probe: true,
      convert: false,
      render: true,
      edit_in_place: true,
      save_as_new_revision: false,
      save_as_copy: true,
      download: true,
      interactive_html: true,
    },
    edit_capability: {
      edit_mode: 'source_only',
      save_modes: ['in_place_overwrite', 'save_as_copy'],
      max_edit_bytes: 1024 * 1024,
      requires_cas: true,
      version_token: 'sbx:1234567890abcdef',
      readonly_reason: null,
    },
    inline_text: '<!doctype html><html><body><h1>Chart</h1></body></html>',
    content_url: '/api/tenant/preview/descriptors/pdesc_iso_runtime_1/content',
    download_url: '/api/tenant/preview/descriptors/pdesc_iso_runtime_1/content?download=1',
    policy_version: 1,
    session_generation: 1,
    capability_mode: 'minimal_local',
  });
}

async function withViteSsr<T>(fn: (ssrLoadModule: (url: string) => Promise<Record<string, unknown>>) => Promise<T>): Promise<T> {
  const [{ createServer }, reactPluginMod] = await Promise.all([
    import('vite'),
    import('@vitejs/plugin-react'),
  ]);
  const reactPlugin = reactPluginMod.default;
  const server = await createServer({
    root: webRoot,
    configFile: false,
    logLevel: 'silent',
    plugins: [reactPlugin()],
    resolve: { alias: { '@': webRoot } },
    server: { middlewareMode: true, hmr: false },
    appType: 'custom',
  });
  try {
    return await fn((url) => server.ssrLoadModule(url));
  } finally {
    await server.close();
  }
}

test('isolated origin rejects credentials and sends restrictive response policy', async () => {
  const server = previewServer('https://studio.example.org');
  await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    const url = 'http://127.0.0.1:' + (server.address() as { port: number }).port + '/frame';
    const frame = await fetch(url);
    assert.equal(frame.status, 200);
    const policy = frame.headers.get('content-security-policy') ?? '';
    for (const directive of ["default-src 'none'", "connect-src 'none'", "frame-src 'none'", "object-src 'none'",
      'sandbox allow-scripts', 'frame-ancestors https://studio.example.org']) assert.ok(policy.includes(directive));
    assert.ok(!policy.includes('allow-same-origin'));
    assert.equal((await fetch(url, { headers: { Cookie: 'test=1' } })).status, 403);
    assert.equal((await fetch(url, { headers: { Authorization: 'test' } })).status, 403);
  } finally { server.close(); }
});

test('runtime /api/config syncs isolatedPreviewOrigin with IsolatedPreview via single unified cache and upgrades PreviewHost capabilities reactively', async () => {
  const prevWindow = globalThis.window;
  const prevNextIso = process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN;
  const prevNextLegacy = process.env.NEXT_PUBLIC_PREVIEW_ORIGIN;

  try {
    delete process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN;
    delete process.env.NEXT_PUBLIC_PREVIEW_ORIGIN;
    Object.defineProperty(globalThis, 'window', {
      value: { location: { hostname: 'studio.example.org' } },
      configurable: true,
      writable: true,
    });

    await withViteSsr(async (ssrLoadModule) => {
      const runtimeCfgMod = (await ssrLoadModule('/lib/runtimeConfigClient.ts')) as {
        DEFAULT_CLIENT_RUNTIME_CONFIG: { isolatedPreviewOrigin: string };
        fetchRuntimeConfig: (opts?: { force?: boolean; fetchImpl?: typeof fetch }) => Promise<{
          isolatedPreviewOrigin: string;
          allowSandboxedHtmlInteraction: boolean;
          controlPlaneUrl: string;
          platformApiEnabled: boolean;
        }>;
        getCachedRuntimeConfig: () => { isolatedPreviewOrigin: string };
        hasCachedRuntimeConfig: () => boolean;
        resetRuntimeConfigCacheForTests: () => void;
      };
      const isoMod = (await ssrLoadModule('/components/workspace/IsolatedPreview.tsx')) as {
        getDedicatedPreviewOrigin: (overrideOrigin?: string) => string;
        loadRuntimeIsolatedPreviewOrigin: (opts?: { force?: boolean; fetchImpl?: typeof fetch }) => Promise<string>;
        setRuntimeIsolatedPreviewOrigin: (origin: string | null) => void;
      };

      runtimeCfgMod.resetRuntimeConfigCacheForTests();
      assert.equal(runtimeCfgMod.hasCachedRuntimeConfig(), false);
      assert.equal(isoMod.getDedicatedPreviewOrigin(), '');

      // Before /api/config resolves (zero build-time env vars): PreviewHost downgrades to static_sandbox_iframe
      const descriptor = makeInteractiveHtmlDescriptor();
      const beforeCaps = {
        hasDedicatedCrossSiteOrigin: Boolean(
          isoMod.getDedicatedPreviewOrigin(runtimeCfgMod.DEFAULT_CLIENT_RUNTIME_CONFIG.isolatedPreviewOrigin),
        ),
        supportsCredentiallessIframe: true,
      };
      assert.equal(beforeCaps.hasDedicatedCrossSiteOrigin, false);
      assert.equal(
        resolvePreviewRenderer(descriptor, beforeCaps).effectiveIsolationTier,
        'static_sandbox_iframe',
      );

      // Simulate ShellConfigProvider fetching /api/config with runtime-only VERONICA_ISOLATED_PREVIEW_ORIGIN
      let fetchCalls = 0;
      const mockFetch = (async (input: string | URL | Request) => {
        assert.equal(String(input), '/api/config');
        fetchCalls += 1;
        return new Response(
          JSON.stringify({
            isolatedPreviewOrigin: 'https://preview.other-site.test',
            allowSandboxedHtmlInteraction: true,
            controlPlaneUrl: '/admin',
            platformApiEnabled: true,
          }),
          { status: 200, headers: { 'content-type': 'application/json' } },
        );
      }) as unknown as typeof fetch;

      const resolvedCfg = await runtimeCfgMod.fetchRuntimeConfig({ fetchImpl: mockFetch });
      assert.equal(fetchCalls, 1);
      assert.equal(resolvedCfg.isolatedPreviewOrigin, 'https://preview.other-site.test');
      assert.equal(runtimeCfgMod.hasCachedRuntimeConfig(), true);

      // Zero dual-cache drift: IsolatedPreview immediately sees the runtime origin cached by runtimeConfigClient
      assert.equal(isoMod.getDedicatedPreviewOrigin(), 'https://preview.other-site.test');
      assert.equal(
        await isoMod.loadRuntimeIsolatedPreviewOrigin({ fetchImpl: mockFetch }),
        'https://preview.other-site.test',
      );
      assert.equal(fetchCalls, 1, 'loadRuntimeIsolatedPreviewOrigin must reuse unified single-flight cache');

      // Reactive PreviewHost browserCaps upgrade to isolated_origin_iframe once runtimeConfig arrives
      const afterCaps = {
        hasDedicatedCrossSiteOrigin: Boolean(
          isoMod.getDedicatedPreviewOrigin(resolvedCfg.isolatedPreviewOrigin),
        ),
        supportsCredentiallessIframe: true,
      };
      assert.equal(afterCaps.hasDedicatedCrossSiteOrigin, true);
      assert.equal(
        resolvePreviewRenderer(descriptor, afterCaps).effectiveIsolationTier,
        'isolated_origin_iframe',
      );

      // Same-site origin fails closed even when passed via runtime config
      isoMod.setRuntimeIsolatedPreviewOrigin('https://preview.example.org');
      assert.equal(runtimeCfgMod.getCachedRuntimeConfig().isolatedPreviewOrigin, 'https://preview.example.org');
      assert.equal(isoMod.getDedicatedPreviewOrigin(), '');

      // Explicit reset clears the unified cache so concurrent calls share one single-flight /api/config request
      isoMod.setRuntimeIsolatedPreviewOrigin(null);
      assert.equal(runtimeCfgMod.hasCachedRuntimeConfig(), false);
      const [cfgA, originB] = await Promise.all([
        runtimeCfgMod.fetchRuntimeConfig({ fetchImpl: mockFetch }),
        isoMod.loadRuntimeIsolatedPreviewOrigin({ fetchImpl: mockFetch }),
      ]);
      assert.equal(fetchCalls, 2);
      assert.equal(cfgA.isolatedPreviewOrigin, 'https://preview.other-site.test');
      assert.equal(originB, 'https://preview.other-site.test');

      runtimeCfgMod.resetRuntimeConfigCacheForTests();
    });
  } finally {
    if (prevWindow === undefined) {
      Reflect.deleteProperty(globalThis, 'window');
    } else {
      Object.defineProperty(globalThis, 'window', {
        value: prevWindow,
        configurable: true,
        writable: true,
      });
    }
    if (prevNextIso === undefined) delete process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN;
    else process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN = prevNextIso;
    if (prevNextLegacy === undefined) delete process.env.NEXT_PUBLIC_PREVIEW_ORIGIN;
    else process.env.NEXT_PUBLIC_PREVIEW_ORIGIN = prevNextLegacy;
  }

  // Structural guard on PreviewHost.tsx: useShellConfig() precedes browserCaps and browserCaps reacts to runtimeConfig.isolatedPreviewOrigin
  const previewHostSrc = fs.readFileSync(path.join(webRoot, 'components/preview/PreviewHost.tsx'), 'utf8');
  const shellConfigCalls = previewHostSrc.match(/\buseShellConfig\(\)/g) ?? [];
  assert.equal(shellConfigCalls.length, 1, 'PreviewHost must call useShellConfig() once without duplicates');
  const shellIdx = previewHostSrc.indexOf('useShellConfig()');
  const browserCapsIdx = previewHostSrc.indexOf('const browserCaps = useMemo(');
  assert.ok(shellIdx > 0 && browserCapsIdx > shellIdx, 'PreviewHost must call useShellConfig() BEFORE computing browserCaps');
  assert.match(
    previewHostSrc,
    /const browserCaps = useMemo\(\s*\(\)\s*=>\s*\(\{\s*hasDedicatedCrossSiteOrigin:\s*Boolean\(\s*getDedicatedPreviewOrigin\(runtimeConfig\.isolatedPreviewOrigin\),?\s*\),\s*supportsCredentiallessIframe:\s*supportsCredentiallessIframe\(\),\s*\}\),\s*\[runtimeConfig\.isolatedPreviewOrigin\],?\s*\)/,
  );
});

test('PublicSurfacesApp mounts ShellConfigProvider so /share/:token loads runtime /api/config', async () => {
  const appSrc = fs.readFileSync(path.join(webRoot, 'spa/public-surfaces/App.tsx'), 'utf8');
  assert.match(appSrc, /import\s+\{\s*ShellConfigProvider\s*\}\s+from\s+['"]@\/lib\/shellConfig['"]/);
  assert.match(
    appSrc,
    /<ShellConfigProvider>[\s\S]*?<Routes>[\s\S]*?path="\/share\/:token"[\s\S]*?<\/Routes>[\s\S]*?<\/ShellConfigProvider>/,
  );

  // Verify PublicSurfacesApp renders cleanly through React SSR with ShellConfigProvider mounted
  const [React, { renderToStaticMarkup }, { MemoryRouter }] = await Promise.all([
    import('react'),
    import('react-dom/server'),
    import('react-router'),
  ]);

  await withViteSsr(async (ssrLoadModule) => {
    const { PublicSurfacesApp } = (await ssrLoadModule('/spa/public-surfaces/App.tsx')) as {
      PublicSurfacesApp: React.ComponentType;
    };
    const { ShellConfigProvider, useShellConfig } = (await ssrLoadModule('/lib/shellConfig.tsx')) as {
      ShellConfigProvider: React.ComponentType<{ children: React.ReactNode }>;
      useShellConfig: () => { runtimeConfig: { isolatedPreviewOrigin: string; allowSandboxedHtmlInteraction: boolean } };
    };
    const runtimeCfgMod = (await ssrLoadModule('/lib/runtimeConfigClient.ts')) as {
      fetchRuntimeConfig: (opts?: { force?: boolean; fetchImpl?: typeof fetch }) => Promise<unknown>;
      resetRuntimeConfigCacheForTests: () => void;
    };

    runtimeCfgMod.resetRuntimeConfigCacheForTests();
    await runtimeCfgMod.fetchRuntimeConfig({
      fetchImpl: (async () =>
        new Response(
          JSON.stringify({
            isolatedPreviewOrigin: 'https://share-iso.other-site.test',
            allowSandboxedHtmlInteraction: true,
            controlPlaneUrl: '/admin',
            platformApiEnabled: true,
          }),
          { status: 200, headers: { 'content-type': 'application/json' } },
        )) as unknown as typeof fetch,
    });

    const shareHtml = renderToStaticMarkup(
      React.createElement(
        MemoryRouter,
        { initialEntries: ['/share/tok_regression_1'] },
        React.createElement(PublicSurfacesApp),
      ),
    );
    assert.ok(shareHtml.length > 0, 'PublicSurfacesApp should render /share/:token cleanly inside ShellConfigProvider');

    function ProbeConsumer() {
      const { runtimeConfig } = useShellConfig();
      return React.createElement(
        'div',
        {
          'data-origin': runtimeConfig.isolatedPreviewOrigin,
          'data-interactive': String(runtimeConfig.allowSandboxedHtmlInteraction),
        },
        null,
      );
    }
    const probeHtml = renderToStaticMarkup(
      React.createElement(ShellConfigProvider, null, React.createElement(ProbeConsumer)),
    );
    assert.ok(probeHtml.includes('data-origin="https://share-iso.other-site.test"'));
    assert.ok(probeHtml.includes('data-interactive="true"'));

    runtimeCfgMod.resetRuntimeConfigCacheForTests();
  });
});
