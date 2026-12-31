import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs, {
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  symlinkSync,
  utimesSync,
  writeFileSync,
} from 'node:fs';
import { createServer, request as httpRequest } from 'node:http';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import test, { mock } from 'node:test';

import {
  buildStudioCspReportOnly,
  resolveConfiguredIsolatedPreviewOrigin,
} from '../lib/security/csp.ts';
import {
  createSignedSessionToken,
  deriveCsrfToken,
  SESSION_COOKIE_NAME,
} from '../server/auth/session.ts';
import {
  buildStandaloneRuntimeConfig,
  CONNECTOR_ALLOW_HEADERS,
  CONNECTOR_PORT_REF,
  createStandaloneBffRouter,
  issueConnectorToken,
  loadUiCapabilityManifest,
  startStandaloneBffServer,
} from '../server/standalone/index.ts';
import {
  BFF_API_ROUTES,
  DEVELOPER_SDK_SURFACES,
  SSE_STREAM_EVENTS,
  filterOpenApiSchemaByScope,
  resolveBffApiRoutes,
  type DevOpenApiResponse,
} from '../server/standalone/bffApiCatalog.ts';
import { resolveDiagramLibraryBase64 } from '../server/standalone/router.ts';
import { resolveAutoUiCapabilitiesManifestPath } from '../server/standalone/server.ts';

function collectTsFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    const st = statSync(full);
    if (st.isDirectory()) {
      out.push(...collectTsFiles(full));
    } else if (entry.endsWith('.ts') || entry.endsWith('.tsx')) {
      out.push(full);
    }
  }
  return out;
}

function sendRawHttpGet(port: number, rawPath: string): Promise<{ status: number; body: string; headers: Record<string, string | string[] | undefined> }> {
  return new Promise((resolvePromise, rejectPromise) => {
    const req = httpRequest(
      {
        host: '127.0.0.1',
        port,
        method: 'GET',
        path: rawPath,
      },
      (res) => {
        const chunks: Buffer[] = [];
        res.on('data', (c: Buffer) => chunks.push(c));
        res.on('end', () => {
          resolvePromise({
            status: res.statusCode ?? 0,
            body: Buffer.concat(chunks).toString('utf8'),
            headers: res.headers,
          });
        });
      },
    );
    req.on('error', rejectPromise);
    req.end();
  });
}

test('Standalone BFF: /healthz, /api/config, /api/config/ui-capabilities, multi-SPA routing, /p/* headers, and traversal rejection', async () => {
  const workDir = mkdtempSync(join(tmpdir(), 'veronica-bff-test-'));
  const studioDir = join(workDir, 'studio');
  const controlPlaneDir = join(workDir, 'control-plane');
  const publicSurfacesDir = join(workDir, 'public-surfaces');
  const outsideFile = join(workDir, 'outside-secret.txt');
  const manifestFile = join(workDir, 'ui-capabilities.manifest.json');

  mkdirSync(join(studioDir, 'assets'), { recursive: true });
  mkdirSync(join(controlPlaneDir, 'assets'), { recursive: true });
  mkdirSync(join(publicSurfacesDir, 'assets'), { recursive: true });

  writeFileSync(join(studioDir, 'index.html'), '<!doctype html><title>studio-spa</title>');
  writeFileSync(join(studioDir, 'assets', 'app.js'), 'console.log("studio");');
  writeFileSync(join(controlPlaneDir, 'index.html'), '<!doctype html><title>control-plane-spa</title>');
  writeFileSync(join(controlPlaneDir, 'assets', 'cp.js'), 'console.log("cp");');
  writeFileSync(join(publicSurfacesDir, 'index.html'), '<!doctype html><title>public-surfaces-spa</title>');
  writeFileSync(outsideFile, 'TOP-SECRET-OUTSIDE-ROOT');
  symlinkSync(outsideFile, join(studioDir, 'escape-symlink.txt'));

  writeFileSync(
    manifestFile,
    JSON.stringify({
      version: 1,
      app_id: 'studio-main',
      ui_skills: [
        {
          id: 'skill.custom.brief',
          name: { en: 'Executive Brief', 'zh-CN': '高管简报' },
          category: 'document',
          slash_command: '/brief',
        },
      ],
      ui_extensions: [
        { id: 'plugin.custom-app', name: 'Custom App Extension', slug: 'custom-app' },
      ],
    }),
  );

  const testEnv: Record<string, string | undefined> = {
    NODE_ENV: 'production',
    VERONICA_ISOLATED_PREVIEW_ORIGIN: 'https://preview.isolated.example',
    NEXT_PUBLIC_ALLOW_SANDBOXED_HTML_INTERACTION: '1',
    CONTROL_PLANE_URL: 'https://admin.corp.internal',
    BFF_ENABLE_PLATFORM_API: '1',
    VERONICA_INTERSERVICE_SECRET: 'super-secret-interservice-token-must-never-leak',
    STUDIO_SESSION_SECRET: 'super-secret-session-token-must-never-leak',
    OIDC_CLIENT_SECRET: 'super-secret-oidc-token-must-never-leak',
    VERONICA_UI_CAPABILITIES_MANIFEST_PATH: manifestFile,
  };

  const bff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: testEnv,
    studioDir,
    controlPlaneDir,
    publicSurfacesDir,
  });

  try {
    // 1. GET /healthz & HEAD /healthz
    const healthRes = await fetch(`${bff.baseUrl}/healthz`);
    assert.equal(healthRes.status, 200);
    assert.equal(healthRes.headers.get('x-content-type-options'), 'nosniff');
    assert.equal(healthRes.headers.get('x-frame-options'), 'DENY');
    assert.equal(healthRes.headers.get('x-powered-by'), null);
    assert.ok(healthRes.headers.get('content-security-policy-report-only')?.includes("frame-ancestors 'none'"));
    const healthBody = (await healthRes.json()) as { ok: boolean; service: string; platformApiEnabled: boolean };
    assert.deepEqual(healthBody, { ok: true, service: 'veronica-bff', platformApiEnabled: true });

    const headHealth = await fetch(`${bff.baseUrl}/healthz`, { method: 'HEAD' });
    assert.equal(headHealth.status, 200);
    assert.equal(await headHealth.text(), '');

    // 2. GET /api/config (non-secret runtime config, zero secret leakage)
    const cfgRes = await fetch(`${bff.baseUrl}/api/config`);
    assert.equal(cfgRes.status, 200);
    assert.equal(cfgRes.headers.get('cache-control'), 'no-store, private');
    const cfgText = await cfgRes.text();
    assert.ok(!cfgText.includes('super-secret'));
    const cfg = JSON.parse(cfgText) as Record<string, unknown>;
    assert.deepEqual(cfg, {
      isolatedPreviewOrigin: 'https://preview.isolated.example',
      allowSandboxedHtmlInteraction: true,
      controlPlaneUrl: 'https://admin.corp.internal',
      platformApiEnabled: true,
    });

    // 3. GET /api/config/ui-capabilities (mounted JSON file)
    const capRes = await fetch(`${bff.baseUrl}/api/config/ui-capabilities`);
    assert.equal(capRes.status, 200);
    assert.equal(capRes.headers.get('cache-control'), 'no-store, private');
    const capJson = (await capRes.json()) as {
      version: number;
      app_id: string;
      ui_skills: Array<{ id: string }>;
      ui_extensions: Array<{ id: string }>;
    };
    assert.equal(capJson.version, 1);
    assert.equal(capJson.app_id, 'studio-main');
    assert.equal(capJson.ui_skills[0]?.id, 'skill.custom.brief');
    assert.equal(capJson.ui_extensions[0]?.id, 'plugin.custom-app');

    // 4. Multi-SPA static routing
    const adminRes = await fetch(`${bff.baseUrl}/admin/tenants`);
    assert.equal(adminRes.status, 200);
    assert.ok((await adminRes.text()).includes('control-plane-spa'));

    const adminAsset = await fetch(`${bff.baseUrl}/admin/assets/cp.js`);
    assert.equal(adminAsset.status, 200);
    assert.ok(adminAsset.headers.get('content-type')?.includes('text/javascript'));
    assert.equal(await adminAsset.text(), 'console.log("cp");');

    const shareRes = await fetch(`${bff.baseUrl}/share/abc`);
    assert.equal(shareRes.status, 200);
    assert.ok((await shareRes.text()).includes('public-surfaces-spa'));

    const studioRes = await fetch(`${bff.baseUrl}/chat/123`);
    assert.equal(studioRes.status, 200);
    assert.ok((await studioRes.text()).includes('studio-spa'));

    const missingAsset = await fetch(`${bff.baseUrl}/assets/does-not-exist.js`);
    assert.equal(missingAsset.status, 404);

    const unknownApi = await fetch(`${bff.baseUrl}/api/does-not-exist`);
    assert.equal(unknownApi.status, 404);
    assert.deepEqual(await unknownApi.json(), { error: 'api-route-not-found' });

    // 5. Strict /p/* security headers
    const handoffPageRes = await fetch(`${bff.baseUrl}/p/test-token`);
    assert.equal(handoffPageRes.status, 200);
    assert.ok((await handoffPageRes.text()).includes('public-surfaces-spa'));
    assert.equal(handoffPageRes.headers.get('referrer-policy'), 'no-referrer');
    assert.equal(handoffPageRes.headers.get('cache-control'), 'no-store, private');
    assert.equal(handoffPageRes.headers.get('x-robots-tag'), 'noindex, nofollow');
    assert.equal(handoffPageRes.headers.get('x-frame-options'), 'DENY');
    assert.equal(handoffPageRes.headers.get('x-content-type-options'), 'nosniff');
    assert.ok(handoffPageRes.headers.get('content-security-policy-report-only')?.includes('https://preview.isolated.example'));

    // 6. Path-traversal rejection (raw wire /../etc/passwd, encoded /%2e%2e, double-encoded, admin escape, symlink escape)
    const rawTraversal = await sendRawHttpGet(bff.port, '/../etc/passwd');
    assert.ok([400, 403, 404].includes(rawTraversal.status), `expected 400/403/404, got ${rawTraversal.status}`);
    assert.ok(!rawTraversal.body.includes('root:'));
    assert.ok(!rawTraversal.body.includes('studio-spa'));

    const adminTraversal = await sendRawHttpGet(bff.port, '/admin/../../etc/passwd');
    assert.ok([400, 403, 404].includes(adminTraversal.status));

    const encodedTraversal = await sendRawHttpGet(bff.port, '/%2e%2e/etc/passwd');
    assert.ok([400, 403, 404].includes(encodedTraversal.status), `expected 400/403/404, got ${encodedTraversal.status}`);

    const encodedSlashTraversal = await sendRawHttpGet(bff.port, '/admin/..%2f..%2fetc%2fpasswd');
    assert.ok([400, 403, 404].includes(encodedSlashTraversal.status));

    const doubleEncodedTraversal = await fetch(`${bff.baseUrl}/%252e%252e/etc/passwd`);
    assert.ok([400, 403, 404].includes(doubleEncodedTraversal.status));

    const symlinkEscape = await fetch(`${bff.baseUrl}/escape-symlink.txt`);
    assert.equal(symlinkEscape.status, 403);
    assert.ok(!(await symlinkEscape.text()).includes('TOP-SECRET'));
  } finally {
    await bff.close();
    rmSync(workDir, { recursive: true, force: true });
  }
});

test('Standalone BFF: BFF_ENABLE_PLATFORM_API=0 hard-blocks /api/platform/* and rejects double-slash & protocol-relative host overrides', async () => {
  let platformHandlerCalls = 0;
  const spyPlatformHandler = {
    GET: async () => {
      platformHandlerCalls += 1;
      return Response.json({ leaked: true }, { status: 200 });
    },
    POST: async () => {
      platformHandlerCalls += 1;
      return Response.json({ leaked: true }, { status: 200 });
    },
    DELETE: async () => {
      platformHandlerCalls += 1;
      return Response.json({ leaked: true }, { status: 200 });
    },
  };

  const bff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      BFF_ENABLE_PLATFORM_API: '0',
    },
    handlers: {
      platform: spyPlatformHandler,
    },
  });

  try {
    const cfgRes = await fetch(`${bff.baseUrl}/api/config`);
    assert.equal(cfgRes.status, 200);
    const cfg = (await cfgRes.json()) as { platformApiEnabled: boolean };
    assert.equal(cfg.platformApiEnabled, false);

    for (const [method, path] of [
      ['GET', '/api/platform/tenants'],
      ['POST', '/api/platform/tenants'],
      ['DELETE', '/api/platform/tenants/acme'],
      ['GET', '/api/platform/whoami'],
      ['GET', '/api/platform'],
    ] as const) {
      const res = await fetch(`${bff.baseUrl}${path}`, { method });
      assert.equal(res.status, 403, `${method} ${path} must be hard-blocked with 403`);
      assert.deepEqual(await res.json(), { error: 'platform-api-disabled' });
    }

    // Live HTTP regression: double-slash /api//platform/tenants MUST NOT bypass BFF_ENABLE_PLATFORM_API=0
    const doubleSlashLive = await sendRawHttpGet(bff.port, '/api//platform/tenants');
    assert.ok([400, 403].includes(doubleSlashLive.status), `expected 400/403, got ${doubleSlashLive.status}`);
    assert.ok(!doubleSlashLive.body.includes('leaked'));

    // Live HTTP regression: protocol-relative //evil.com/... MUST fail closed and never hijack origin or reach handlers
    const protoRelHealth = await sendRawHttpGet(bff.port, '//evil.com/healthz');
    assert.equal(protoRelHealth.status, 400);
    assert.ok(!protoRelHealth.body.includes('veronica-bff'));

    const protoRelPlatform = await sendRawHttpGet(bff.port, '//evil.com/api/platform/tenants');
    assert.equal(protoRelPlatform.status, 400);
    assert.ok(!protoRelPlatform.body.includes('leaked'));

    // Direct Web Fetch router regression (without HTTP adapter): /api//platform/tenants fails closed
    const directRouter = createStandaloneBffRouter({
      env: { BFF_ENABLE_PLATFORM_API: '0' },
      handlers: { platform: spyPlatformHandler },
    });
    const directDoubleSlash = await directRouter(new Request('http://127.0.0.1/api//platform/tenants'));
    assert.ok([400, 403].includes(directDoubleSlash.status));
    const directPlatform = await directRouter(new Request('http://127.0.0.1/api/platform/tenants'));
    assert.equal(directPlatform.status, 403);
    assert.deepEqual(await directPlatform.json(), { error: 'platform-api-disabled' });

    assert.equal(platformHandlerCalls, 0, 'platform handler must NEVER be invoked when BFF_ENABLE_PLATFORM_API=0');
  } finally {
    await bff.close();
  }
});

test('Standalone BFF: mounts real 12 handlers, preserves raw JSON bytes (CAP-03/14), and streams SSE with abort propagation', async () => {
  const prevEnv = {
    VERONICA_API_BASE_URL: process.env.VERONICA_API_BASE_URL,
    VERONICA_INTERSERVICE_SECRET: process.env.VERONICA_INTERSERVICE_SECRET,
    STUDIO_SESSION_SECRET: process.env.STUDIO_SESSION_SECRET,
  };

  let capturedRawDocBody = '';
  let capturedSigVersion = '';
  let upstreamSseAborted = false;
  let resolveUpstreamAbort!: () => void;
  const upstreamAbortedPromise = new Promise<void>((r) => {
    resolveUpstreamAbort = r;
  });

  const mockVeronica = createServer((req, res) => {
    const url = req.url || '/';
    if (url === '/health') {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: true }));
      return;
    }
    if (url === '/ready') {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ready: true }));
      return;
    }
    if (url === '/v1/tenants/acme/agent/sessions/s1/documents/doc1') {
      capturedSigVersion = String(req.headers['x-veronica-sig-version'] ?? '');
      const chunks: Buffer[] = [];
      req.on('data', (c: Buffer) => chunks.push(c));
      req.on('end', () => {
        capturedRawDocBody = Buffer.concat(chunks).toString('utf8');
        res.writeHead(200, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ received: capturedRawDocBody }));
      });
      return;
    }
    if (url === '/v1/tenants/acme/agent/sessions/s1/turns/stream') {
      res.writeHead(200, {
        'content-type': 'text/event-stream; charset=utf-8',
        'cache-control': 'no-cache',
      });
      res.write('event: text_delta\ndata: {"delta":"chunk-1"}\n\n');
      req.on('close', () => {
        if (!res.writableEnded) {
          upstreamSseAborted = true;
          resolveUpstreamAbort();
        }
      });
      return;
    }
    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ error: 'not-found' }));
  });

  await new Promise<void>((r) => mockVeronica.listen(0, '127.0.0.1', r));
  const mockAddr = mockVeronica.address() as { port: number };
  const secret = 'veronica-standalone-bff-live-secret-0123456789';
  process.env.VERONICA_API_BASE_URL = `http://127.0.0.1:${mockAddr.port}`;
  process.env.VERONICA_INTERSERVICE_SECRET = secret;
  process.env.STUDIO_SESSION_SECRET = secret;

  const bff = await startStandaloneBffServer({ host: '127.0.0.1', port: 0 });
  try {
    // 1. Real /api/auth/session handler works unauthenticated
    const sessRes = await fetch(`${bff.baseUrl}/api/auth/session`);
    assert.equal(sessRes.status, 200);
    const sessData = (await sessRes.json()) as { authenticated: boolean; health: { ok: boolean } };
    assert.equal(sessData.authenticated, false);
    assert.equal(sessData.health?.ok, true);

    // 2. Real /api/platform/* handler enforces auth when enabled
    const platUnauth = await fetch(`${bff.baseUrl}/api/platform/whoami`);
    assert.equal(platUnauth.status, 401);

    // 3. Real /api/share & /api/handoff handlers reject invalid tokens fail-closed
    const badShare = await fetch(`${bff.baseUrl}/api/share/invalid-token`);
    assert.equal(badShare.status, 404);
    assert.equal(badShare.headers.get('referrer-policy'), 'no-referrer');

    const badHandoff = await fetch(`${bff.baseUrl}/api/handoff/invalid-token`);
    assert.equal(badHandoff.status, 404);
    assert.equal(badHandoff.headers.get('x-robots-tag'), 'noindex, nofollow');

    const badHandoffMedia = await fetch(`${bff.baseUrl}/api/handoff/media/bad/file.png`);
    assert.equal(badHandoffMedia.status, 404);

    // 4. Raw JSON passthrough under Sig v2 (duplicate JSON keys MUST NOT be normalized!)
    const { token, session } = createSignedSessionToken({
      tenantId: 'acme',
      principalId: 'alice',
      displayName: 'Alice',
      email: 'alice@acme.local',
      provider: 'local-dev',
      policyVersion: 1,
    });
    const csrf = deriveCsrfToken(session);
    const rawDuplicateJson = '{"a":1,"a":2}';

    const docRes = await fetch(`${bff.baseUrl}/api/tenant/agent/sessions/s1/documents/doc1`, {
      method: 'PUT',
      headers: {
        'content-type': 'application/json',
        origin: bff.baseUrl,
        cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(token)}`,
        'x-studio-csrf-token': csrf,
      },
      body: rawDuplicateJson,
    });
    assert.equal(docRes.status, 200);
    assert.equal(capturedSigVersion, '2');
    assert.equal(capturedRawDocBody, rawDuplicateJson);

    // 5. Zero-buffer SSE streaming + client disconnect -> upstream abort propagation
    const clientAbort = new AbortController();
    const sseRes = await fetch(`${bff.baseUrl}/api/stream/agent/sessions/s1/turns/stream`, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        origin: bff.baseUrl,
        cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(token)}`,
        'x-studio-csrf-token': csrf,
      },
      body: JSON.stringify({ prompt: 'hello' }),
      signal: clientAbort.signal,
    });
    assert.equal(sseRes.status, 200);
    assert.ok(sseRes.headers.get('content-type')?.includes('text/event-stream'));
    assert.ok(sseRes.body);
    const reader = sseRes.body.getReader();
    const first = await reader.read();
    assert.equal(first.done, false);
    const firstChunk = new TextDecoder().decode(first.value);
    assert.ok(firstChunk.includes('chunk-1'), `expected streamed chunk-1 immediately, got: ${firstChunk}`);

    // Disconnect client before upstream ends -> upstream MUST receive close/abort
    await reader.cancel();
    clientAbort.abort();
    await Promise.race([
      upstreamAbortedPromise,
      new Promise<void>((_r, reject) => setTimeout(() => reject(new Error('upstream-sse-did-not-abort')), 2000)),
    ]);
    assert.equal(upstreamSseAborted, true);
  } finally {
    await bff.close();
    await new Promise<void>((r) => mockVeronica.close(() => r()));
    for (const [k, v] of Object.entries(prevEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test('Runtime config & CSP unify isolated preview origin env vars and reject invalid manifest sources fail-closed', () => {
  // 1. Precedence: VERONICA_ISOLATED_PREVIEW_ORIGIN > NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN > NEXT_PUBLIC_PREVIEW_ORIGIN
  assert.equal(
    resolveConfiguredIsolatedPreviewOrigin({
      VERONICA_ISOLATED_PREVIEW_ORIGIN: 'https://v.example.org',
      NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN: 'https://n.example.org',
      NEXT_PUBLIC_PREVIEW_ORIGIN: 'https://legacy.example.org',
    }),
    'https://v.example.org',
  );
  assert.equal(
    resolveConfiguredIsolatedPreviewOrigin({
      NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN: 'https://n.example.org',
      NEXT_PUBLIC_PREVIEW_ORIGIN: 'https://legacy.example.org',
    }),
    'https://n.example.org',
  );
  assert.equal(
    resolveConfiguredIsolatedPreviewOrigin({
      NEXT_PUBLIC_PREVIEW_ORIGIN: 'https://legacy.example.org',
    }),
    'https://legacy.example.org',
  );

  // CSP includes NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN and VERONICA_ISOLATED_PREVIEW_ORIGIN
  const prevIso = process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN;
  const prevVer = process.env.VERONICA_ISOLATED_PREVIEW_ORIGIN;
  try {
    process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN = 'https://iso-csp.example.org';
    process.env.VERONICA_ISOLATED_PREVIEW_ORIGIN = 'https://ver-csp.example.org';
    const csp = buildStudioCspReportOnly({ isDev: false });
    assert.ok(csp.includes('https://iso-csp.example.org'));
    assert.ok(csp.includes('https://ver-csp.example.org'));
  } finally {
    if (prevIso === undefined) delete process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN;
    else process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN = prevIso;
    if (prevVer === undefined) delete process.env.VERONICA_ISOLATED_PREVIEW_ORIGIN;
    else process.env.VERONICA_ISOLATED_PREVIEW_ORIGIN = prevVer;
  }

  // Unsafe controlPlaneUrl falls back safely to /admin
  const safeCfg = buildStandaloneRuntimeConfig({
    env: {
      CONTROL_PLANE_URL: 'javascript:alert(1)',
      NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN: 'https://iso.example.org/with-path-rejected',
    },
  });
  assert.equal(safeCfg.controlPlaneUrl, '/admin');
  assert.equal(safeCfg.isolatedPreviewOrigin, '');

  // Manifest fail-closed validation (bad JSON, secret field, missing file)
  const badJson = loadUiCapabilityManifest({ manifestJson: '{invalid' });
  assert.equal(badJson.ok, false);
  const secretField = loadUiCapabilityManifest({
    manifestJson: JSON.stringify({
      version: 1,
      app_id: 'demo',
      secret_key: 'sk-leak',
      ui_skills: [],
      ui_extensions: [],
    }),
  });
  assert.equal(secretField.ok, false);
  const missingFile = loadUiCapabilityManifest({ manifestPath: '/nonexistent/veronica/manifest.json' });
  assert.equal(missingFile.ok, false);
  const defaultEmpty = loadUiCapabilityManifest({ env: {} });
  assert.equal(defaultEmpty.ok, true);
  if (defaultEmpty.ok) {
    assert.equal(defaultEmpty.source, 'default');
    assert.deepEqual(defaultEmpty.manifest, {
      version: 1,
      app_id: 'default',
      ui_skills: [],
      ui_extensions: [],
    });
  }
  // Verify IsolatedPreview wires runtime /api/config origin override (via runtimeConfigClient or direct fetch) with build-time fallback
  const webRoot = resolve(import.meta.dirname, '..');
  const isoPreviewSrc = readFileSync(resolve(webRoot, 'components/workspace/IsolatedPreview.tsx'), 'utf8');
  const runtimeConfigClientSrc = readFileSync(resolve(webRoot, 'lib/runtimeConfigClient.ts'), 'utf8');
  assert.ok(runtimeConfigClientSrc.includes("fetchFn('/api/config'"));
  assert.ok(
    isoPreviewSrc.includes('fetchRuntimeConfig') || isoPreviewSrc.includes("fetchFn('/api/config'"),
    'IsolatedPreview must fetch runtime /api/config directly or via fetchRuntimeConfig',
  );
  assert.ok(isoPreviewSrc.includes('loadRuntimeIsolatedPreviewOrigin'));
  assert.ok(isoPreviewSrc.includes('NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN'));
  assert.ok(isoPreviewSrc.includes('NEXT_PUBLIC_PREVIEW_ORIGIN'));
  assert.ok(isoPreviewSrc.includes('areCrossSiteHosts'));
});

test('Standalone BFF: opt-in /api/connector/* is strictly default-OFF and origin-pinned without weakening Studio routes', async () => {
  const allowedExtId = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
  const unpinnedExtId = 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
  const allowedOrigin = `chrome-extension://${allowedExtId}`;
  const unpinnedOrigin = `chrome-extension://${unpinnedExtId}`;
  const secret = 'veronica-connector-router-live-secret-0123456789';

  // 1. Default-OFF server (no BFF_ENABLE_BROWSER_CONNECTOR / BFF_ALLOWED_EXTENSION_IDS)
  const defaultOffBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      NODE_ENV: 'production',
      STUDIO_SESSION_SECRET: secret,
    },
  });

  try {
    const disabledRes = await fetch(`${defaultOffBff.baseUrl}/api/connector/health`, {
      headers: { Origin: allowedOrigin },
    });
    assert.equal(disabledRes.status, 404);
    assert.deepEqual(await disabledRes.json(), { error: 'connector-disabled' });
    assert.equal(disabledRes.headers.get('x-frame-options'), 'DENY');
    assert.equal(disabledRes.headers.get('cache-control'), 'no-store');
    assert.equal(disabledRes.headers.get('x-content-type-options'), 'nosniff');
    assert.equal(disabledRes.headers.get('referrer-policy'), 'no-referrer');
    assert.equal(disabledRes.headers.get('access-control-allow-origin'), null);

    const disabledPreflight = await fetch(`${defaultOffBff.baseUrl}/api/connector/health`, {
      method: 'OPTIONS',
      headers: { Origin: allowedOrigin },
    });
    assert.equal(disabledPreflight.status, 404);
    assert.deepEqual(await disabledPreflight.json(), { error: 'connector-disabled' });
    assert.equal(disabledPreflight.headers.get('access-control-allow-origin'), null);

    const disabledRoot = await fetch(`${defaultOffBff.baseUrl}/api/connector`);
    assert.equal(disabledRoot.status, 404);
    assert.deepEqual(await disabledRoot.json(), { error: 'connector-disabled' });
  } finally {
    await defaultOffBff.close();
  }

  // 2. Opt-in server with pinned extension allowlist + local mock Veronica for /api/auth/session
  const prevEnv = {
    VERONICA_API_BASE_URL: process.env.VERONICA_API_BASE_URL,
    VERONICA_INTERSERVICE_SECRET: process.env.VERONICA_INTERSERVICE_SECRET,
    STUDIO_SESSION_SECRET: process.env.STUDIO_SESSION_SECRET,
  };
  const mockVeronica = createServer((req, res) => {
    if (req.url === '/health') {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: true }));
      return;
    }
    if (req.url === '/ready') {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ready: true }));
      return;
    }
    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ error: 'not-found' }));
  });
  await new Promise<void>((r) => mockVeronica.listen(0, '127.0.0.1', r));
  const mockAddr = mockVeronica.address() as { port: number };
  process.env.VERONICA_API_BASE_URL = `http://127.0.0.1:${mockAddr.port}`;
  process.env.VERONICA_INTERSERVICE_SECRET = secret;
  process.env.STUDIO_SESSION_SECRET = secret;

  const optInBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      NODE_ENV: 'production',
      BFF_ENABLE_BROWSER_CONNECTOR: '1',
      BFF_ALLOWED_EXTENSION_IDS: allowedExtId,
      STUDIO_SESSION_SECRET: secret,
    },
  });

  try {
    // 2a. OPTIONS /api/connector/health with pinned chrome-extension://<id> Origin succeeds with strict CORS
    const preflightRes = await fetch(`${optInBff.baseUrl}/api/connector/health`, {
      method: 'OPTIONS',
      headers: { Origin: allowedOrigin },
    });
    assert.equal(preflightRes.status, 204);
    assert.equal(await preflightRes.text(), '');
    assert.equal(preflightRes.headers.get('access-control-allow-origin'), allowedOrigin);
    assert.equal(preflightRes.headers.get('access-control-allow-credentials'), null);
    assert.equal(preflightRes.headers.get('access-control-allow-headers'), CONNECTOR_ALLOW_HEADERS);
    assert.ok(preflightRes.headers.get('access-control-allow-methods')?.includes('OPTIONS'));
    assert.equal(preflightRes.headers.get('vary'), 'Origin');
    assert.equal(preflightRes.headers.get('x-frame-options'), 'DENY');
    assert.equal(preflightRes.headers.get('cache-control'), 'no-store');

    // 2b. GET /api/connector/health with valid bearer token + pinned origin succeeds 200
    const issued = issueConnectorToken(
      {
        tenantId: 'acme',
        principalId: 'alice',
        extensionId: allowedExtId,
        policyVersion: 1,
        connectorEpoch: 1,
      },
      secret,
      300,
    );
    const healthRes = await fetch(`${optInBff.baseUrl}/api/connector/health`, {
      headers: {
        Origin: allowedOrigin,
        Authorization: `Bearer ${issued.token}`,
      },
    });
    assert.equal(healthRes.status, 200);
    assert.equal(healthRes.headers.get('access-control-allow-origin'), allowedOrigin);
    assert.equal(healthRes.headers.get('access-control-allow-credentials'), null);
    assert.equal(healthRes.headers.get('x-frame-options'), 'DENY');
    assert.equal(healthRes.headers.get('cache-control'), 'no-store');
    assert.deepEqual(await healthRes.json(), {
      ok: true,
      channel: 'browser-connector',
      status: 'ready',
      portRef: CONNECTOR_PORT_REF,
      classification: 'experimental',
      upstreamConfigured: false,
      extensionId: allowedExtId,
    });

    // 2c. GET & DELETE /api/connector/session exercise Bearer verification and live revocation persistence
    const unauthSessionRes = await fetch(`${optInBff.baseUrl}/api/connector/session`, {
      headers: { Origin: allowedOrigin },
    });
    assert.equal(unauthSessionRes.status, 401);
    assert.deepEqual(await unauthSessionRes.json(), { error: 'connector-token-missing' });

    const authSessionRes = await fetch(`${optInBff.baseUrl}/api/connector/session`, {
      headers: {
        Origin: allowedOrigin,
        Authorization: `Bearer ${issued.token}`,
      },
    });
    assert.equal(authSessionRes.status, 200);
    const authSessionBody = (await authSessionRes.json()) as {
      authenticated: boolean;
      claims: { tenantId: string; principalId: string; extensionId: string; jti: string };
    };
    assert.equal(authSessionBody.authenticated, true);
    assert.equal(authSessionBody.claims.extensionId, allowedExtId);
    assert.equal(authSessionBody.claims.jti, issued.claims.jti);

    const revokeRes = await fetch(`${optInBff.baseUrl}/api/connector/session`, {
      method: 'DELETE',
      headers: {
        Origin: allowedOrigin,
        Authorization: `Bearer ${issued.token}`,
      },
    });
    assert.equal(revokeRes.status, 200);
    assert.deepEqual(await revokeRes.json(), {
      revoked: true,
      scope: 'token',
      jti: issued.claims.jti,
    });

    const revokedSessionRes = await fetch(`${optInBff.baseUrl}/api/connector/session`, {
      headers: {
        Origin: allowedOrigin,
        Authorization: `Bearer ${issued.token}`,
      },
    });
    assert.equal(revokedSessionRes.status, 401);
    assert.deepEqual(await revokedSessionRes.json(), { error: 'connector-token-revoked' });

    // 2d. Unpinned extension or https://evil.com fails closed with 403 and zero CORS headers
    for (const forbiddenOrigin of [unpinnedOrigin, 'https://evil.com']) {
      for (const method of ['GET', 'OPTIONS'] as const) {
        const res = await fetch(`${optInBff.baseUrl}/api/connector/health`, {
          method,
          headers: {
            Origin: forbiddenOrigin,
            ...(method === 'GET' ? { Authorization: `Bearer ${issued.token}` } : {}),
          },
        });
        assert.equal(res.status, 403, `${method} from ${forbiddenOrigin} must fail closed 403`);
        assert.deepEqual(await res.json(), { error: 'connector-origin-forbidden' });
        assert.equal(res.headers.get('access-control-allow-origin'), null);
        assert.equal(res.headers.get('access-control-allow-credentials'), null);
        assert.equal(res.headers.get('x-frame-options'), 'DENY');
        assert.equal(res.headers.get('cache-control'), 'no-store');
      }
    }

    // 2e. Double-slash and protocol-relative path rejection remain enforced on connector routes
    const doubleSlashConnector = await sendRawHttpGet(optInBff.port, '/api//connector/health');
    assert.equal(doubleSlashConnector.status, 400);
    const protoRelConnector = await sendRawHttpGet(optInBff.port, '//evil.com/api/connector/health');
    assert.equal(protoRelConnector.status, 400);

    // 2f. Studio /api/auth/session and verifySameOrigin remain completely unaffected (no CORS wildcard or extension leakage)
    const studioSessionRes = await fetch(`${optInBff.baseUrl}/api/auth/session`, {
      headers: { Origin: allowedOrigin },
    });
    assert.equal(studioSessionRes.status, 200);
    assert.equal(studioSessionRes.headers.get('x-frame-options'), 'DENY');
    assert.equal(studioSessionRes.headers.get('access-control-allow-origin'), null);
    assert.equal(studioSessionRes.headers.get('access-control-allow-credentials'), null);
    const studioSessionBody = (await studioSessionRes.json()) as {
      authenticated: boolean;
      health: { ok: boolean };
    };
    assert.equal(studioSessionBody.authenticated, false);
    assert.equal(studioSessionBody.health?.ok, true);

    // Even with a valid Studio session cookie + CSRF token, chrome-extension:// Origin is rejected 403 by verifySameOrigin
    const { token: studioToken, session: studioSession } = createSignedSessionToken({
      tenantId: 'acme',
      principalId: 'alice',
      displayName: 'Alice',
      email: 'alice@acme.local',
      provider: 'local-dev',
      policyVersion: 1,
    });
    const studioCsrf = deriveCsrfToken(studioSession);
    const studioLogoutCrossOrigin = await fetch(`${optInBff.baseUrl}/api/auth/logout`, {
      method: 'POST',
      headers: {
        Origin: allowedOrigin,
        Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(studioToken)}`,
        'x-studio-csrf-token': studioCsrf,
      },
    });
    assert.equal(studioLogoutCrossOrigin.status, 403);
    assert.equal(studioLogoutCrossOrigin.headers.get('access-control-allow-origin'), null);
    assert.equal(studioLogoutCrossOrigin.headers.get('x-frame-options'), 'DENY');
  } finally {
    await optInBff.close();
    await new Promise<void>((r) => mockVeronica.close(() => r()));
    for (const [k, v] of Object.entries(prevEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test('Standalone BFF: GET /diagram-library caches validated payload per path and invalidates on stat changes', async () => {
  const workDir = mkdtempSync(join(tmpdir(), 'veronica-diagram-cache-'));
  const fileA = join(workDir, 'diagram-a');
  const fileB = join(workDir, 'diagram-b');
  const payloadA1 = Buffer.from('mermaid-v1').toString('base64');
  const payloadA2Longer = Buffer.from('mermaid-v2-longer-bundle').toString('base64');
  const payloadA3SameSize = Buffer.from('mermaid-v3-longer-bundle').toString('base64');
  const payloadB1 = Buffer.from('mermaid-alt-path').toString('base64');
  assert.equal(payloadA2Longer.length, payloadA3SameSize.length);

  writeFileSync(fileA, `${payloadA1}\n`, 'utf8');
  writeFileSync(fileB, payloadB1, 'utf8');

  const readSpy = mock.method(fs, 'readFileSync');
  const countReadsFor = (targetPath: string) =>
    readSpy.mock.calls.filter((call) => String(call.arguments[0]) === targetPath).length;

  const bff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    diagramLibraryPath: fileA,
    env: {},
  });

  try {
    // 1. First GET reads and caches; repeated GET & HEAD hit memory cache without re-reading disk
    const res1 = await fetch(`${bff.baseUrl}/diagram-library`);
    assert.equal(res1.status, 200);
    assert.equal(res1.headers.get('content-length'), String(Buffer.byteLength(payloadA1, 'utf8')));
    assert.equal(await res1.text(), payloadA1);
    assert.equal(countReadsFor(fileA), 1);

    const res2 = await fetch(`${bff.baseUrl}/diagram-library`);
    assert.equal(res2.status, 200);
    assert.equal(await res2.text(), payloadA1);
    assert.equal(countReadsFor(fileA), 1, 'second GET /diagram-library must hit cache');

    const headRes = await fetch(`${bff.baseUrl}/diagram-library`, { method: 'HEAD' });
    assert.equal(headRes.status, 200);
    assert.equal(headRes.headers.get('content-length'), String(Buffer.byteLength(payloadA1, 'utf8')));
    assert.equal(await headRes.text(), '');
    assert.equal(countReadsFor(fileA), 1, 'HEAD /diagram-library must hit cache');

    // 2. Size change invalidates cache cleanly
    writeFileSync(fileA, payloadA2Longer, 'utf8');
    const res3 = await fetch(`${bff.baseUrl}/diagram-library`);
    assert.equal(res3.status, 200);
    assert.equal(res3.headers.get('content-length'), String(Buffer.byteLength(payloadA2Longer, 'utf8')));
    assert.equal(await res3.text(), payloadA2Longer);
    assert.equal(countReadsFor(fileA), 2);

    const res4 = await fetch(`${bff.baseUrl}/diagram-library`);
    assert.equal(res4.status, 200);
    assert.equal(await res4.text(), payloadA2Longer);
    assert.equal(countReadsFor(fileA), 2, 'updated payload must stay cached');

    // 3. Same-size content update with newer mtimeMs invalidates cache cleanly
    const prevMtimeMs = statSync(fileA).mtimeMs;
    writeFileSync(fileA, payloadA3SameSize, 'utf8');
    const bumped = new Date(prevMtimeMs + 2000);
    utimesSync(fileA, bumped, bumped);

    const res5 = await fetch(`${bff.baseUrl}/diagram-library`);
    assert.equal(res5.status, 200);
    assert.equal(await res5.text(), payloadA3SameSize);
    assert.equal(countReadsFor(fileA), 3);

    // 4. Separate resolved paths cache independently
    const entryB1 = resolveDiagramLibraryBase64(fileB, {});
    assert.equal(entryB1?.data, payloadB1);
    assert.equal(countReadsFor(fileB), 1);

    const entryB2 = resolveDiagramLibraryBase64(fileB, {});
    assert.equal(entryB2?.data, payloadB1);
    assert.equal(countReadsFor(fileB), 1);
    assert.equal(countReadsFor(fileA), 3);
  } finally {
    readSpy.mock.restore();
    await bff.close();
    rmSync(workDir, { recursive: true, force: true });
  }
});

test('Standalone BFF: graceful close() aborts active SSE stream promptly and enforces forceTimeoutMs fallback', async () => {
  // 1. Active SSE stream listening on request.signal terminates cleanly without waiting for forceTimeoutMs
  let handlerAborted = false;
  let abortReason: unknown = null;
  let resolveStreamAborted!: () => void;
  const streamAbortedPromise = new Promise<void>((r) => {
    resolveStreamAborted = r;
  });

  const sseBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    onInternalError: false,
    handlers: {
      stream: {
        POST: async (request) => {
          const encoder = new TextEncoder();
          const stream = new ReadableStream<Uint8Array>({
            start(controller) {
              controller.enqueue(encoder.encode('event: ready\ndata: {"ok":true}\n\n'));
              request.signal.addEventListener(
                'abort',
                () => {
                  handlerAborted = true;
                  abortReason = request.signal.reason;
                  resolveStreamAborted();
                  try {
                    controller.close();
                  } catch {
                    // already closed/cancelled
                  }
                },
                { once: true },
              );
            },
          });
          return new Response(stream, {
            status: 200,
            headers: {
              'Content-Type': 'text/event-stream; charset=utf-8',
              'Cache-Control': 'no-cache, no-transform',
              Connection: 'keep-alive',
            },
          });
        },
      },
    },
  });

  try {
    const sseRes = await fetch(`${sseBff.baseUrl}/api/stream/agent/sessions/s1/turns/stream`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ prompt: 'hold open' }),
    });
    assert.equal(sseRes.status, 200);
    assert.ok(sseRes.body);
    const reader = sseRes.body.getReader();
    const first = await reader.read();
    assert.equal(first.done, false);
    assert.ok(new TextDecoder().decode(first.value).includes('event: ready'));

    const closeStart = Date.now();
    await sseBff.close({ forceTimeoutMs: 5000 });
    const closeElapsedMs = Date.now() - closeStart;

    await Promise.race([
      streamAbortedPromise,
      new Promise<void>((_r, reject) => setTimeout(() => reject(new Error('sse-abort-not-propagated')), 1000)),
    ]);
    assert.equal(handlerAborted, true);
    assert.equal(abortReason, 'server-shutdown');
    assert.ok(
      closeElapsedMs < 1500,
      `expected active SSE close() to finish promptly via abort propagation, took ${closeElapsedMs}ms`,
    );

    // Drain/cancel client reader so undici releases its stream cleanly
    await reader.cancel().catch(() => {
      // already ended by server shutdown
    });
  } finally {
    await sseBff.close({ forceTimeoutMs: 100 });
  }

  // 2. Unresponsive handler ignoring AbortSignal is forcibly terminated within forceTimeoutMs
  let resolveHandlerEntered!: () => void;
  const handlerEntered = new Promise<void>((r) => {
    resolveHandlerEntered = r;
  });

  const stuckBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    onInternalError: false,
    handlers: {
      authSession: {
        GET: async () => {
          resolveHandlerEntered();
          return await new Promise<Response>(() => {
            // intentionally never resolves to exercise forceTimeoutMs fallback
          });
        },
      },
    },
  });

  const rawReq = httpRequest({
    host: '127.0.0.1',
    port: stuckBff.port,
    method: 'GET',
    path: '/api/auth/session',
  });
  rawReq.on('error', () => {
    // expected socket reset when closeAllConnections() triggers
  });
  rawReq.end();

  try {
    await handlerEntered;
    const t0 = Date.now();
    await stuckBff.close({ forceTimeoutMs: 120 });
    const elapsedMs = Date.now() - t0;
    assert.ok(elapsedMs < 1500, `expected forceTimeoutMs fallback to close promptly, took ${elapsedMs}ms`);
  } finally {
    rawReq.destroy();
    await stuckBff.close({ forceTimeoutMs: 50 });
  }
});

test('Standalone BFF: unhandled 500 errors emit one sanitized log line without leaking query, cookies, or secrets', async () => {
  const loggedLines: string[] = [];
  const bff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    onInternalError: (line) => {
      loggedLines.push(line);
    },
    handlers: {
      authSession: {
        GET: async () => {
          throw new TypeError('unexpected failure\nBearer top-secret-bearer-token\r\nforged-log-line');
        },
      },
    },
  });

  try {
    const res = await fetch(`${bff.baseUrl}/api/auth/session?secret_param=do-not-log-qp&token=abc123`, {
      headers: {
        Cookie: `${SESSION_COOKIE_NAME}=super-secret-session-cookie`,
        Authorization: 'Bearer super-secret-header-token',
      },
    });
    assert.equal(res.status, 500);
    assert.deepEqual(await res.json(), { error: 'bff-internal-error' });
    assert.equal(loggedLines.length, 1);

    const line = loggedLines[0]!;
    assert.equal(line.includes('\n'), false, 'diagnostic line must be single-line');
    assert.equal(line.includes('\r'), false, 'diagnostic line must strip CR');
    assert.ok(line.includes('GET'));
    assert.ok(line.includes('/api/auth/session'));
    assert.ok(line.includes('TypeError'));
    assert.ok(line.includes('unexpected failure'));
    assert.ok(line.includes('Bearer [REDACTED]'));
    assert.equal(line.includes('secret_param'), false, 'must strip query string');
    assert.equal(line.includes('do-not-log-qp'), false, 'must strip query values');
    assert.equal(line.includes('super-secret-session-cookie'), false, 'must never log cookies');
    assert.equal(line.includes('super-secret-header-token'), false, 'must never log auth headers');
    assert.equal(line.includes('top-secret-bearer-token'), false, 'must redact bearer tokens');
  } finally {
    await bff.close();
  }
});

test('Standalone BFF: resolveAutoUiCapabilitiesManifestPath deduplicates discovery and rejects symlinks', () => {
  const workDir = mkdtempSync(join(tmpdir(), 'veronica-manifest-discover-'));
  const studioDir = join(workDir, 'studio');
  const fallbackDir = join(workDir, 'fallback');
  const symlinkDir = join(workDir, 'symlinked');
  const targetManifest = join(workDir, 'outside.json');

  mkdirSync(studioDir, { recursive: true });
  mkdirSync(fallbackDir, { recursive: true });
  mkdirSync(symlinkDir, { recursive: true });

  const studioManifest = join(studioDir, 'ui-capabilities.manifest.json');
  const fallbackManifest = join(fallbackDir, 'ui-capabilities.manifest.json');
  writeFileSync(studioManifest, '{"version":1,"app_id":"studio","ui_skills":[],"ui_extensions":[]}');
  writeFileSync(fallbackManifest, '{"version":1,"app_id":"fallback","ui_skills":[],"ui_extensions":[]}');
  writeFileSync(targetManifest, '{"version":1,"app_id":"outside","ui_skills":[],"ui_extensions":[]}');
  symlinkSync(targetManifest, join(symlinkDir, 'ui-capabilities.manifest.json'));

  try {
    // Explicit env or option suppresses auto-discovery
    assert.equal(
      resolveAutoUiCapabilitiesManifestPath({
        env: { VERONICA_UI_CAPABILITIES_MANIFEST_PATH: '/custom/manifest.json' },
        studioDir,
      }),
      undefined,
    );
    assert.equal(
      resolveAutoUiCapabilitiesManifestPath({
        env: {},
        manifestJson: '{}',
        studioDir,
      }),
      undefined,
    );

    // Prefers studioDir, falls back to fallbackStudioDir when studioDir is unset
    assert.equal(
      resolveAutoUiCapabilitiesManifestPath({ env: {}, studioDir, fallbackStudioDir: fallbackDir }),
      studioManifest,
    );
    assert.equal(
      resolveAutoUiCapabilitiesManifestPath({ env: {}, fallbackStudioDir: fallbackDir }),
      fallbackManifest,
    );

    // Symlinked manifest fails closed (ignored)
    assert.equal(
      resolveAutoUiCapabilitiesManifestPath({ env: {}, studioDir: symlinkDir }),
      undefined,
    );
  } finally {
    rmSync(workDir, { recursive: true, force: true });
  }
});

test('Standalone BFF: 4th isolated SPA tenant-console (/tenant, /tenant/*) works co-hosted with BFF_ENABLE_PLATFORM_API=0 and split-origin standalone', async () => {
  const workDir = mkdtempSync(join(tmpdir(), 'veronica-bff-tenant-console-'));
  const studioDir = join(workDir, 'studio');
  const controlPlaneDir = join(workDir, 'control-plane');
  const tenantConsoleDir = join(workDir, 'tenant-console');
  const publicSurfacesDir = join(workDir, 'public-surfaces');
  const outsideFile = join(workDir, 'outside-secret.txt');

  const PNG_BYTES = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

  mkdirSync(join(studioDir, 'assets'), { recursive: true });
  mkdirSync(join(controlPlaneDir, 'assets'), { recursive: true });
  mkdirSync(join(tenantConsoleDir, 'assets'), { recursive: true });
  mkdirSync(join(publicSurfacesDir, 'assets'), { recursive: true });

  writeFileSync(join(studioDir, 'index.html'), '<!doctype html><title>studio-spa</title>');
  writeFileSync(join(controlPlaneDir, 'index.html'), '<!doctype html><title>control-plane-spa</title>');
  writeFileSync(join(tenantConsoleDir, 'index.html'), '<!doctype html><title>tenant-console-spa</title>');
  writeFileSync(join(tenantConsoleDir, 'assets', 'tc-entry.js'), 'console.log("tenant-console");');
  writeFileSync(join(tenantConsoleDir, 'icon.png'), PNG_BYTES);
  writeFileSync(join(tenantConsoleDir, 'logo.png'), PNG_BYTES);
  writeFileSync(join(publicSurfacesDir, 'index.html'), '<!doctype html><title>public-surfaces-spa</title>');
  writeFileSync(outsideFile, 'TENANT-CONSOLE-OUTSIDE-SECRET');
  symlinkSync(outsideFile, join(tenantConsoleDir, 'escape-symlink.txt'));

  // 1. Co-hosted 4-SPA BFF with BFF_ENABLE_PLATFORM_API=0 (Customer Edge deployment)
  const coHostedBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      NODE_ENV: 'production',
      BFF_ENABLE_PLATFORM_API: '0',
    },
    studioDir,
    controlPlaneDir,
    tenantConsoleDir,
    publicSurfacesDir,
  });

  try {
    // /tenant and /tenant/preview remain accessible even when BFF_ENABLE_PLATFORM_API=0
    const tenantRoot = await fetch(`${coHostedBff.baseUrl}/tenant`);
    assert.equal(tenantRoot.status, 200);
    assert.equal(tenantRoot.headers.get('x-frame-options'), 'DENY');
    assert.equal(tenantRoot.headers.get('cache-control'), 'no-cache');
    assert.ok(tenantRoot.headers.get('content-security-policy-report-only')?.includes("frame-ancestors 'none'"));
    assert.ok((await tenantRoot.text()).includes('tenant-console-spa'));

    const tenantPreview = await fetch(`${coHostedBff.baseUrl}/tenant/preview`);
    assert.equal(tenantPreview.status, 200);
    assert.equal(tenantPreview.headers.get('x-frame-options'), 'DENY');
    assert.ok((await tenantPreview.text()).includes('tenant-console-spa'));

    // Base-relative static assets & brand icons under /tenant/*
    const tenantAsset = await fetch(`${coHostedBff.baseUrl}/tenant/assets/tc-entry.js`);
    assert.equal(tenantAsset.status, 200);
    assert.ok(tenantAsset.headers.get('content-type')?.includes('text/javascript'));
    assert.match(tenantAsset.headers.get('cache-control') ?? '', /immutable/i);
    assert.equal(await tenantAsset.text(), 'console.log("tenant-console");');

    for (const iconPath of ['/tenant/icon.png', '/tenant/logo.png'] as const) {
      const iconRes = await fetch(`${coHostedBff.baseUrl}${iconPath}`);
      assert.equal(iconRes.status, 200);
      assert.equal(iconRes.headers.get('content-type'), 'image/png');
      assert.ok(Buffer.from(await iconRes.arrayBuffer()).equals(PNG_BYTES));
    }

    const missingTenantAsset = await fetch(`${coHostedBff.baseUrl}/tenant/assets/missing.js`);
    assert.equal(missingTenantAsset.status, 404);
    assert.deepEqual(await missingTenantAsset.json(), { error: 'asset-not-found' });

    // Traversal and symlink escape guards on /tenant/*
    const tenantTraversal = await sendRawHttpGet(coHostedBff.port, '/tenant/../../etc/passwd');
    assert.ok([400, 403, 404].includes(tenantTraversal.status));
    assert.ok(!tenantTraversal.body.includes('tenant-console-spa'));

    const tenantEncodedTraversal = await sendRawHttpGet(coHostedBff.port, '/tenant/..%2f..%2fetc%2fpasswd');
    assert.ok([400, 403, 404].includes(tenantEncodedTraversal.status));

    const tenantSymlinkEscape = await fetch(`${coHostedBff.baseUrl}/tenant/escape-symlink.txt`);
    assert.equal(tenantSymlinkEscape.status, 403);
    assert.ok(!(await tenantSymlinkEscape.text()).includes('TENANT-CONSOLE-OUTSIDE-SECRET'));

    // /api/platform/* remains hard-blocked 403 while /tenant/* stays live
    const blockedPlat = await fetch(`${coHostedBff.baseUrl}/api/platform/tenants`);
    assert.equal(blockedPlat.status, 403);
    assert.deepEqual(await blockedPlat.json(), { error: 'platform-api-disabled' });
  } finally {
    await coHostedBff.close();
  }

  // 2. Split-origin Topology 2: ONLY tenantConsoleDir mounted via BFF_TENANT_CONSOLE_DIST_DIR
  const splitTenantBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      NODE_ENV: 'production',
      BFF_ENABLE_PLATFORM_API: '0',
      BFF_TENANT_CONSOLE_DIST_DIR: tenantConsoleDir,
    },
  });

  try {
    // `/` and SPA routes serve tenantConsoleDir cleanly without studioDir or controlPlaneDir
    for (const spaPath of ['/', '/preview', '/grants', '/tenant', '/tenant/preview'] as const) {
      const res = await fetch(`${splitTenantBff.baseUrl}${spaPath}`);
      assert.equal(res.status, 200, `split-origin tenant-console should serve ${spaPath}`);
      assert.equal(res.headers.get('x-frame-options'), 'DENY');
      assert.ok((await res.text()).includes('tenant-console-spa'));
    }

    for (const jsPath of ['/tenant/assets/tc-entry.js', '/assets/tc-entry.js'] as const) {
      const res = await fetch(`${splitTenantBff.baseUrl}${jsPath}`);
      assert.equal(res.status, 200);
      assert.equal(await res.text(), 'console.log("tenant-console");');
    }

    for (const iconPath of ['/tenant/icon.png', '/icon.png'] as const) {
      const res = await fetch(`${splitTenantBff.baseUrl}${iconPath}`);
      assert.equal(res.status, 200);
      assert.equal(res.headers.get('content-type'), 'image/png');
    }

    // API routes still never fall through to tenantConsoleDir
    const platBlocked = await fetch(`${splitTenantBff.baseUrl}/api/platform/tenants`);
    assert.equal(platBlocked.status, 403);
    assert.deepEqual(await platBlocked.json(), { error: 'platform-api-disabled' });

    const unknownApi = await fetch(`${splitTenantBff.baseUrl}/api/unknown-route`);
    assert.equal(unknownApi.status, 404);
    assert.deepEqual(await unknownApi.json(), { error: 'api-route-not-found' });

    // 3. cli.ts startup banner logs `tenant-console=<dir>` when mounted
    const cliPath = resolve(import.meta.dirname, '..', 'server', 'standalone', 'cli.ts');
    const banner = await new Promise<string>((resolveBanner, rejectBanner) => {
      const child = spawn(process.execPath, [cliPath], {
        env: {
          ...process.env,
          BFF_HOST: '127.0.0.1',
          BFF_PORT: '0',
          BFF_STUDIO_DIST_DIR: '',
          BFF_CONTROL_PLANE_DIST_DIR: '',
          BFF_PUBLIC_SURFACES_DIST_DIR: '',
          BFF_TENANT_CONSOLE_DIST_DIR: tenantConsoleDir,
          BFF_ENABLE_PLATFORM_API: '0',
        },
        stdio: ['ignore', 'pipe', 'pipe'],
      });
      let out = '';
      let err = '';
      let settled = false;
      const timer = setTimeout(() => {
        if (!settled) {
          settled = true;
          child.kill('SIGKILL');
          rejectBanner(new Error(`cli-banner-timeout: stdout=${out} stderr=${err}`));
        }
      }, 5000);
      child.stdout.on('data', (chunk: Buffer) => {
        out += chunk.toString('utf8');
        if (!settled && out.includes('Listening on http://')) {
          settled = true;
          clearTimeout(timer);
          child.once('exit', () => resolveBanner(out));
          child.kill('SIGTERM');
        }
      });
      child.stderr.on('data', (chunk: Buffer) => {
        err += chunk.toString('utf8');
      });
      child.on('error', (e) => {
        if (!settled) {
          settled = true;
          clearTimeout(timer);
          rejectBanner(e);
        }
      });
      child.on('exit', (code) => {
        if (!settled) {
          settled = true;
          clearTimeout(timer);
          rejectBanner(new Error(`cli-exited-early:${code}: stdout=${out} stderr=${err}`));
        }
      });
    });
    assert.ok(
      banner.includes(`tenant-console=${tenantConsoleDir}`),
      `expected cli.ts banner to include tenant-console=${tenantConsoleDir}, got: ${banner}`,
    );
  } finally {
    await splitTenantBff.close();
    rmSync(workDir, { recursive: true, force: true });
  }
});

test('BFF API catalog & filterOpenApiSchemaByScope strip /v1/platform/* paths, tags, and platform-only schemas without mutating input', () => {
  const sampleSchema = {
    openapi: '3.1.0',
    info: { title: 'Veronica API', version: '0.1.0' },
    tags: [
      { name: 'agent', description: 'Agent runtime' },
      { name: 'platform', description: 'Platform control plane' },
      { name: 'platform-internal-only', description: 'Internal platform tag' },
    ],
    components: {
      securitySchemes: {
        VeronicaEd25519: { type: 'apiKey', in: 'header', name: 'X-Veronica-Ed25519-Signature' },
        PlatformVeronicaEd25519: { type: 'apiKey', in: 'header', name: 'X-Veronica-Ed25519-Signature' },
      },
      parameters: {
        TenantHeader: { name: 'X-Veronica-Tenant-Id', in: 'header', required: true },
        PlatformPrincipalHeader: { name: 'X-Veronica-Principal-Id', in: 'header', required: true },
      },
      schemas: {
        EmptyObjectRequest: { type: 'object' },
        AgentTurnRequest: {
          type: 'object',
          properties: {
            messages: { type: 'array', items: { $ref: '#/components/schemas/LlmMessage' } },
          },
        },
        LlmMessage: {
          type: 'object',
          properties: {
            parent: { $ref: '#/components/schemas/LlmMessage' }, // cyclic $ref must terminate
          },
        },
        CreateTenantRequest: {
          type: 'object',
          properties: {
            quota: { $ref: '#/components/schemas/TenantQuota' },
          },
        },
        TenantQuota: { type: 'object', properties: { max_rpm: { type: 'integer' } } },
        OrphanPlatformSchema: { type: 'object' },
      },
    },
    paths: {
      '/health': {
        get: { summary: 'Health', tags: ['system'], responses: { '200': { description: 'OK' } } },
      },
      '/v1/tenants/{tenant_id}/agent/turns': {
        post: {
          summary: 'Run turn',
          tags: ['agent'],
          security: [{ VeronicaEd25519: [] }],
          parameters: [{ $ref: '#/components/parameters/TenantHeader' }],
          requestBody: {
            content: {
              'application/json': {
                schema: { $ref: '#/components/schemas/AgentTurnRequest' },
              },
            },
          },
          responses: { '200': { description: 'OK' } },
        },
      },
      '/v1/tenants/{tenant_id}/agent/grants/{grant_id}/revoke': {
        post: {
          summary: 'Revoke grant',
          tags: ['agent'],
          security: [{ VeronicaEd25519: [] }],
          requestBody: {
            content: {
              'application/json': {
                schema: { $ref: '#/components/schemas/EmptyObjectRequest' },
              },
            },
          },
          responses: { '200': { description: 'OK' } },
        },
      },
      '/v1/platform/tenants': {
        post: {
          summary: 'Create tenant',
          tags: ['platform', 'platform-internal-only'],
          security: [{ PlatformVeronicaEd25519: [] }],
          parameters: [{ $ref: '#/components/parameters/PlatformPrincipalHeader' }],
          requestBody: {
            content: {
              'application/json': {
                schema: { $ref: '#/components/schemas/CreateTenantRequest' },
              },
            },
          },
          responses: { '201': { description: 'Created' } },
        },
      },
    },
  };

  const originalSnapshot = JSON.stringify(sampleSchema);

  // Tenant scope strips platform paths, platform tags, and platform-only schemas/params/securitySchemes
  const tenantDoc = filterOpenApiSchemaByScope(sampleSchema, 'tenant');
  const tenantPaths = tenantDoc.paths as Record<string, unknown>;
  assert.equal(Object.keys(tenantPaths).some((p) => p.startsWith('/v1/platform')), false);
  assert.ok('/health' in tenantPaths);
  assert.ok('/v1/tenants/{tenant_id}/agent/turns' in tenantPaths);

  const tenantTags = (tenantDoc.tags as Array<{ name: string }>).map((t) => t.name);
  assert.deepEqual(tenantTags, ['agent']);

  const tenantComponents = tenantDoc.components as {
    schemas: Record<string, unknown>;
    parameters: Record<string, unknown>;
    securitySchemes: Record<string, unknown>;
  };
  assert.deepEqual(Object.keys(tenantComponents.schemas).sort(), [
    'AgentTurnRequest',
    'EmptyObjectRequest',
    'LlmMessage',
  ]);
  assert.deepEqual(Object.keys(tenantComponents.parameters), ['TenantHeader']);
  assert.deepEqual(Object.keys(tenantComponents.securitySchemes), ['VeronicaEd25519']);

  // Platform scope preserves full OpenAPI 3.1.0 schema
  const platformDoc = filterOpenApiSchemaByScope(sampleSchema, 'platform');
  assert.deepEqual(platformDoc, sampleSchema);
  assert.notEqual(platformDoc, sampleSchema);
  assert.equal(JSON.stringify(sampleSchema), originalSnapshot, 'input schema must not be mutated');

  // BFF route catalog dynamic enabled flags
  assert.ok(BFF_API_ROUTES.length >= 15);
  const disabledFlags = resolveBffApiRoutes({ platformApiEnabled: false, connectorChannelEnabled: false });
  assert.equal(disabledFlags.find((r) => r.path === '/api/platform/[...path]')?.enabled, false);
  assert.equal(disabledFlags.find((r) => r.path === '/api/connector/*')?.enabled, false);
  assert.equal(disabledFlags.find((r) => r.path === '/api/dev/openapi')?.enabled, true);

  const enabledFlags = resolveBffApiRoutes({ platformApiEnabled: true, connectorChannelEnabled: true });
  assert.equal(enabledFlags.find((r) => r.path === '/api/platform/[...path]')?.enabled, true);
  assert.equal(enabledFlags.find((r) => r.path === '/api/connector/*')?.enabled, true);

  // SSE event catalog & 4 developer SDK surfaces
  assert.ok(SSE_STREAM_EVENTS.some((e) => e.event === 'text_delta'));
  assert.ok(SSE_STREAM_EVENTS.some((e) => e.event === 'agent_end'));
  assert.ok(SSE_STREAM_EVENTS.some((e) => e.event === 'artifact_published'));
  assert.equal(DEVELOPER_SDK_SURFACES.length, 4);
});

test('Standalone BFF: GET /api/dev/openapi enforces auth, live platform RBAC, BFF_ENABLE_PLATFORM_API gate, zero upstream secrets, and 502 error handling', async () => {
  const secret = 'veronica-dev-openapi-test-secret-0123456789';
  const prevEnv = {
    VERONICA_API_BASE_URL: process.env.VERONICA_API_BASE_URL,
    VERONICA_INTERSERVICE_SECRET: process.env.VERONICA_INTERSERVICE_SECRET,
    STUDIO_SESSION_SECRET: process.env.STUDIO_SESSION_SECRET,
  };

  let failOpenApiUpstream = false;
  let platformWhoamiCalls = 0;
  let capturedOpenApiHeaders: Record<string, string | string[] | undefined> = {};

  const mockOpenApiSpec = {
    openapi: '3.1.0',
    info: { title: 'Veronica Mock API', version: '0.1.0' },
    components: {
      securitySchemes: {
        VeronicaHmacSha256: { type: 'apiKey', in: 'header', name: 'X-Veronica-Signature' },
        PlatformVeronicaHmacSha256: { type: 'apiKey', in: 'header', name: 'X-Veronica-Signature' },
      },
      parameters: {
        TenantHeader: { name: 'X-Veronica-Tenant-Id', in: 'header', required: true },
        PlatformPrincipalHeader: { name: 'X-Veronica-Principal-Id', in: 'header', required: true },
      },
      schemas: {
        CreateAgentSessionRequest: { type: 'object', properties: { grant_id: { type: 'string' } } },
        CreateTenantRequest: {
          type: 'object',
          properties: { quota: { $ref: '#/components/schemas/TenantQuota' } },
        },
        TenantQuota: { type: 'object', properties: { max_rpm: { type: 'integer' } } },
      },
    },
    paths: {
      '/health': {
        get: { summary: 'Health', tags: ['system'], responses: { '200': { description: 'OK' } } },
      },
      '/v1/tenants/{tenant_id}/agent/sessions': {
        post: {
          summary: 'Create session',
          tags: ['agent'],
          security: [{ VeronicaHmacSha256: [] }],
          parameters: [{ $ref: '#/components/parameters/TenantHeader' }],
          requestBody: {
            content: {
              'application/json': {
                schema: { $ref: '#/components/schemas/CreateAgentSessionRequest' },
              },
            },
          },
          responses: { '200': { description: 'OK' } },
        },
      },
      '/v1/platform/tenants': {
        post: {
          summary: 'Create tenant',
          tags: ['platform'],
          security: [{ PlatformVeronicaHmacSha256: [] }],
          parameters: [{ $ref: '#/components/parameters/PlatformPrincipalHeader' }],
          requestBody: {
            content: {
              'application/json': {
                schema: { $ref: '#/components/schemas/CreateTenantRequest' },
              },
            },
          },
          responses: { '201': { description: 'Created' } },
        },
      },
    },
  };

  const mockVeronica = createServer((req, res) => {
    const reqUrl = req.url || '/';
    if (reqUrl === '/openapi.json') {
      capturedOpenApiHeaders = { ...req.headers };
      if (failOpenApiUpstream) {
        res.writeHead(503, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ error: 'unavailable' }));
        return;
      }
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify(mockOpenApiSpec));
      return;
    }
    if (reqUrl === '/v1/platform/whoami') {
      platformWhoamiCalls += 1;
      const principal = String(req.headers['x-veronica-principal-id'] ?? '');
      const isAdmin = principal === 'plat-admin';
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(
        JSON.stringify({
          principal_id: principal,
          platform_rbac_configured: true,
          roles: isAdmin ? ['platform_admin'] : [],
          permissions: isAdmin ? ['platform:tenant:read', 'platform:health:read'] : [],
        }),
      );
      return;
    }
    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ error: 'not-found' }));
  });

  await new Promise<void>((r) => mockVeronica.listen(0, '127.0.0.1', r));
  const mockAddr = mockVeronica.address() as { port: number };
  const upstreamUrl = `http://127.0.0.1:${mockAddr.port}`;
  process.env.VERONICA_API_BASE_URL = upstreamUrl;
  process.env.VERONICA_INTERSERVICE_SECRET = secret;
  process.env.STUDIO_SESSION_SECRET = secret;

  const { token: tenantAdminToken } = createSignedSessionToken({
    tenantId: 'acme',
    principalId: 'alice',
    displayName: 'Alice',
    email: 'alice@acme.local',
    provider: 'local-dev',
    policyVersion: 1,
  });
  const { token: platformAdminToken } = createSignedSessionToken({
    tenantId: 'acme',
    principalId: 'plat-admin',
    displayName: 'Platform Admin',
    email: 'plat-admin@acme.local',
    provider: 'local-dev',
    policyVersion: 1,
  });

  const allowedExtId = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
  const enabledBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      VERONICA_API_BASE_URL: upstreamUrl,
      VERONICA_INTERSERVICE_SECRET: secret,
      STUDIO_SESSION_SECRET: secret,
      BFF_ENABLE_PLATFORM_API: '1',
      BFF_ENABLE_BROWSER_CONNECTOR: '1',
      BFF_ALLOWED_EXTENSION_IDS: allowedExtId,
    },
  });

  const disabledPlatBff = await startStandaloneBffServer({
    host: '127.0.0.1',
    port: 0,
    env: {
      VERONICA_API_BASE_URL: upstreamUrl,
      VERONICA_INTERSERVICE_SECRET: secret,
      STUDIO_SESSION_SECRET: secret,
      BFF_ENABLE_PLATFORM_API: '0',
    },
  });

  try {
    // 1. Unauthenticated callers rejected with 401 (GET and HEAD); POST rejected with 405
    const unauthGet = await fetch(`${enabledBff.baseUrl}/api/dev/openapi`);
    assert.equal(unauthGet.status, 401);
    assert.deepEqual(await unauthGet.json(), { error: 'studio-unauthenticated' });

    const unauthHead = await fetch(`${enabledBff.baseUrl}/api/dev/openapi`, { method: 'HEAD' });
    assert.equal(unauthHead.status, 401);

    const badMethod = await fetch(`${enabledBff.baseUrl}/api/dev/openapi`, {
      method: 'POST',
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(platformAdminToken)}` },
    });
    assert.equal(badMethod.status, 405);

    // 2. Non-platform-admin requesting ?scope=platform is forced fail-closed to 'tenant' (0 /v1/platform/* paths)
    const aliceRes = await fetch(`${enabledBff.baseUrl}/api/dev/openapi?scope=platform`, {
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(tenantAdminToken)}` },
    });
    assert.equal(aliceRes.status, 200);
    assert.ok(aliceRes.headers.get('cache-control')?.includes('no-store'));
    assert.equal(aliceRes.headers.get('x-frame-options'), 'DENY');
    const aliceBody = (await aliceRes.json()) as DevOpenApiResponse;
    assert.equal(aliceBody.effective_scope, 'tenant');
    assert.equal(aliceBody.platform_api_enabled, true);
    assert.equal(aliceBody.connector_channel_enabled, true);
    const alicePaths = Object.keys((aliceBody.backend_openapi.paths ?? {}) as Record<string, unknown>);
    assert.equal(alicePaths.some((p) => p.startsWith('/v1/platform/')), false);
    assert.ok(alicePaths.includes('/v1/tenants/{tenant_id}/agent/sessions'));
    const aliceSchemas = Object.keys(
      ((aliceBody.backend_openapi.components as { schemas?: Record<string, unknown> })?.schemas ?? {}),
    );
    assert.deepEqual(aliceSchemas, ['CreateAgentSessionRequest']);

    // Zero cookies / auth / interservice signature headers forwarded to public upstream /openapi.json
    assert.equal(capturedOpenApiHeaders.cookie, undefined);
    assert.equal(capturedOpenApiHeaders.authorization, undefined);
    assert.equal(capturedOpenApiHeaders['x-veronica-signature'], undefined);
    assert.equal(capturedOpenApiHeaders['x-veronica-ed25519-signature'], undefined);

    // 3. Platform admin with BFF_ENABLE_PLATFORM_API=1 gets full 'platform' scope by default and for ?scope=platform|all
    for (const query of ['', '?scope=platform', '?scope=all'] as const) {
      const adminRes = await fetch(`${enabledBff.baseUrl}/api/dev/openapi${query}`, {
        headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(platformAdminToken)}` },
      });
      assert.equal(adminRes.status, 200);
      assert.ok(adminRes.headers.get('cache-control')?.includes('no-store'));
      const adminBody = (await adminRes.json()) as DevOpenApiResponse;
      assert.equal(adminBody.effective_scope, 'platform');
      assert.equal(adminBody.platform_api_enabled, true);
      assert.equal(adminBody.connector_channel_enabled, true);
      const adminPaths = Object.keys((adminBody.backend_openapi.paths ?? {}) as Record<string, unknown>);
      assert.ok(adminPaths.includes('/v1/platform/tenants'));
      assert.ok(adminPaths.includes('/v1/tenants/{tenant_id}/agent/sessions'));
      const adminSchemas = Object.keys(
        ((adminBody.backend_openapi.components as { schemas?: Record<string, unknown> })?.schemas ?? {}),
      ).sort();
      assert.deepEqual(adminSchemas, ['CreateAgentSessionRequest', 'CreateTenantRequest', 'TenantQuota']);
      assert.equal(adminBody.bff_routes.find((r) => r.path === '/api/platform/[...path]')?.enabled, true);
      assert.equal(adminBody.bff_routes.find((r) => r.path === '/api/connector/*')?.enabled, true);
      assert.ok(adminBody.sse_events.length >= 15);
      assert.equal(adminBody.developer_surfaces.length, 4);
    }

    // 4. Platform admin explicitly requesting ?scope=tenant gets filtered tenant view without calling /v1/platform/whoami
    const whoamiBeforeTenantScope = platformWhoamiCalls;
    const adminTenantScopeRes = await fetch(`${enabledBff.baseUrl}/api/dev/openapi?scope=tenant`, {
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(platformAdminToken)}` },
    });
    assert.equal(adminTenantScopeRes.status, 200);
    const adminTenantScopeBody = (await adminTenantScopeRes.json()) as DevOpenApiResponse;
    assert.equal(adminTenantScopeBody.effective_scope, 'tenant');
    assert.equal(platformWhoamiCalls, whoamiBeforeTenantScope, 'scope=tenant should skip /v1/platform/whoami');
    assert.equal(
      Object.keys((adminTenantScopeBody.backend_openapi.paths ?? {}) as Record<string, unknown>).some((p) =>
        p.startsWith('/v1/platform/'),
      ),
      false,
    );

    // 4b. Duplicate ?scope= parameter pollution fails closed to 'tenant' even for platform admin
    const dupScopeRes = await fetch(`${enabledBff.baseUrl}/api/dev/openapi?scope=platform&scope=tenant`, {
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(platformAdminToken)}` },
    });
    assert.equal(dupScopeRes.status, 200);
    const dupScopeBody = (await dupScopeRes.json()) as DevOpenApiResponse;
    assert.equal(dupScopeBody.effective_scope, 'tenant');

    // Authenticated HEAD /api/dev/openapi succeeds with empty body and no-store
    const authHeadRes = await fetch(`${enabledBff.baseUrl}/api/dev/openapi`, {
      method: 'HEAD',
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(tenantAdminToken)}` },
    });
    assert.equal(authHeadRes.status, 200);
    assert.ok(authHeadRes.headers.get('cache-control')?.includes('no-store'));
    assert.equal(await authHeadRes.text(), '');

    // 5. BFF_ENABLE_PLATFORM_API=0 forces 'tenant' scope even for platform admin requesting ?scope=platform
    const whoamiBeforeDisabledGate = platformWhoamiCalls;
    const disabledGateRes = await fetch(`${disabledPlatBff.baseUrl}/api/dev/openapi?scope=platform`, {
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(platformAdminToken)}` },
    });
    assert.equal(disabledGateRes.status, 200);
    const disabledGateBody = (await disabledGateRes.json()) as DevOpenApiResponse;
    assert.equal(disabledGateBody.effective_scope, 'tenant');
    assert.equal(disabledGateBody.platform_api_enabled, false);
    assert.equal(disabledGateBody.connector_channel_enabled, false);
    assert.equal(
      platformWhoamiCalls,
      whoamiBeforeDisabledGate,
      'BFF_ENABLE_PLATFORM_API=0 must never call upstream /v1/platform/whoami',
    );
    assert.equal(
      Object.keys((disabledGateBody.backend_openapi.paths ?? {}) as Record<string, unknown>).some((p) =>
        p.startsWith('/v1/platform/'),
      ),
      false,
    );
    assert.equal(disabledGateBody.bff_routes.find((r) => r.path === '/api/platform/[...path]')?.enabled, false);
    assert.equal(disabledGateBody.bff_routes.find((r) => r.path === '/api/connector/*')?.enabled, false);

    // 6. Upstream /openapi.json unreachable returns clean 502 JSON error
    failOpenApiUpstream = true;
    const upstreamErrRes = await fetch(`${enabledBff.baseUrl}/api/dev/openapi`, {
      headers: { Cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(tenantAdminToken)}` },
    });
    assert.equal(upstreamErrRes.status, 502);
    assert.ok(upstreamErrRes.headers.get('cache-control')?.includes('no-store'));
    assert.deepEqual(await upstreamErrRes.json(), { error: 'veronica-openapi-upstream-unavailable' });
  } finally {
    await enabledBff.close();
    await disabledPlatBff.close();
    await new Promise<void>((r) => mockVeronica.close(() => r()));
    for (const [k, v] of Object.entries(prevEnv)) {
      if (v === undefined) delete process.env[k];
      else process.env[k] = v;
    }
  }
});

test('Zero next/* imports and zero dead force-dynamic shims in server/standalone/** and server/api/**', () => {
  const webRoot = resolve(import.meta.dirname, '..');
  const files = [
    ...collectTsFiles(resolve(webRoot, 'server/standalone')),
    ...collectTsFiles(resolve(webRoot, 'server/api')),
  ];
  assert.ok(files.length >= 14, 'expected standalone BFF and server/api route files');
  for (const file of files) {
    const src = readFileSync(file, 'utf8');
    assert.equal(
      /from\s+['"]next(?:\/[^'"]*)?['"]/.test(src),
      false,
      `Forbidden next/* import found in ${file}`,
    );
    assert.equal(
      /import\(\s*['"]next(?:\/[^'"]*)?['"]\s*\)/.test(src),
      false,
      `Forbidden dynamic next/* import found in ${file}`,
    );
    assert.equal(
      /export\s+const\s+dynamic\s*=\s*['"]force-dynamic['"]/.test(src),
      false,
      `Dead Next.js force-dynamic export found in ${file}`,
    );
  }
});
