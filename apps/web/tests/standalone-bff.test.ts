import assert from 'node:assert/strict';
import {
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  symlinkSync,
  writeFileSync,
} from 'node:fs';
import { createServer, request as httpRequest } from 'node:http';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import test from 'node:test';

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
  // Verify IsolatedPreview wires runtime /api/config origin override with build-time fallback
  const webRoot = resolve(import.meta.dirname, '..');
  const isoPreviewSrc = readFileSync(resolve(webRoot, 'components/workspace/IsolatedPreview.tsx'), 'utf8');
  assert.ok(isoPreviewSrc.includes("fetchFn('/api/config'"));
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

test('Zero next/* imports in server/standalone/** and server/api/**', () => {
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
  }
});
