import assert from 'node:assert/strict';
import { createHash, createHmac, generateKeyPairSync, verify as cryptoVerify } from 'node:crypto';
import test from 'node:test';

import {
  CSRF_HEADER_NAME,
  buildClearSessionCookieHeader,
  buildSessionCookieHeader,
  createSignedSessionToken,
  deriveCsrfToken,
  parseCookieHeader,
  verifyCsrfRequest,
  verifySignedSessionToken,
} from '../server/auth/session.ts';
import { bindTenantIdentityFromSession, sanitizeUpstreamSegments } from '../server/veronica/identityBinding.ts';
import { signVeronicaV2Headers } from '../server/veronica/signer.ts';
import { defineStudioConfig, resolveToolResultRenderer } from '../plugins/registry.ts';

const TEST_HMAC_SECRET = 'veronica-web-studio-test-secret-0123456789';
const SESSION_KEY = Buffer.from('0123456789abcdef0123456789abcdef', 'utf8');

test('HMAC Sig v2 headers match Python canonical v2 contract byte-for-byte', () => {
  const body = JSON.stringify({ tenant_id: 'acme', display_name: 'Acme' });
  const headers = signVeronicaV2Headers(
    { mode: 'hmac', secret: TEST_HMAC_SECRET },
    {
      method: 'POST',
      path: '/v1/platform/tenants',
      body,
      boundHeaders: {
        'X-Veronica-Principal-Id': 'plat-admin',
      },
      nowSeconds: 1700000000,
      nonce: 'fixed-nonce-1234',
    },
  );

  assert.equal(headers['X-Veronica-Sig-Version'], '2');
  assert.equal(headers['X-Veronica-Signed-Headers'], 'x-veronica-principal-id');
  assert.equal(headers['X-Veronica-Timestamp'], '1700000000');
  assert.equal(headers['X-Veronica-Nonce'], 'fixed-nonce-1234');

  const expectedBodySha = createHash('sha256').update(Buffer.from(body, 'utf8')).digest('hex');
  const canonical = [
    'veronica-hmac-req-v2',
    'POST',
    '/v1/platform/tenants',
    '1700000000',
    'fixed-nonce-1234',
    expectedBodySha,
    'x-veronica-principal-id:plat-admin',
    'x-veronica-sig-version:2',
    'x-veronica-signed-headers:x-veronica-principal-id',
  ].join('\n');
  const expectedSig = createHmac('sha256', Buffer.from(TEST_HMAC_SECRET, 'utf8'))
    .update(Buffer.from(canonical, 'utf8'))
    .digest('hex');

  assert.equal(headers['X-Veronica-Signature'], `sha256:${expectedSig}`);
});

test('Ed25519 Sig v2 headers verify cleanly with corresponding public key', () => {
  const { publicKey, privateKey } = generateKeyPairSync('ed25519');
  const pkcs8Pem = privateKey.export({ type: 'pkcs8', format: 'pem' }).toString();
  const body = '{"hello":"world"}';
  const headers = signVeronicaV2Headers(
    { mode: 'ed25519', keyId: 'k1', privateKey: pkcs8Pem },
    {
      method: 'POST',
      path: '/v1/tenants/acme/agent/sessions/s1/turns/stream',
      body,
      boundHeaders: {
        'X-Veronica-Tenant-Id': 'acme',
        'X-Veronica-Principal-Id': 'bob',
      },
      nowSeconds: 1700000100,
      nonce: 'ed-nonce-9999',
    },
  );

  assert.equal(headers['X-Veronica-Key-Id'], 'k1');
  assert.equal(headers['X-Veronica-Signed-Headers'], 'x-veronica-principal-id,x-veronica-tenant-id');
  const sigBuf = Buffer.from(headers['X-Veronica-Ed25519-Signature'], 'hex');
  assert.equal(sigBuf.length, 64);

  const canonical = [
    'veronica-ed25519-req-v2',
    'k1',
    'POST',
    '/v1/tenants/acme/agent/sessions/s1/turns/stream',
    '1700000100',
    'ed-nonce-9999',
    '93a23971a914e5eacbf0a8d25154cda309c3c1c72fbb9914d47c60f3cb681588',
    'x-veronica-principal-id:bob',
    'x-veronica-sig-version:2',
    'x-veronica-signed-headers:x-veronica-principal-id,x-veronica-tenant-id',
    'x-veronica-tenant-id:acme',
  ].join('\n');

  assert.equal(cryptoVerify(null, Buffer.from(canonical, 'utf8'), publicKey, sigBuf), true);
});

test('Session cookie rejects tampering, expiry, and stale policyVersion', () => {
  const { token, session } = createSignedSessionToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      displayName: 'Alice',
      email: 'alice@acme.local',
      provider: 'local-dev',
      policyVersion: 2,
      ttlSeconds: 600,
    },
    SESSION_KEY,
  );

  const verified = verifySignedSessionToken(token, { secretOverride: SESSION_KEY });
  assert.ok(verified);
  assert.equal(verified.tenantId, 'acme');
  assert.equal(verified.principalId, 'alice');

  // Tampered signature rejected
  const tampered = `${token.slice(0, -4)}AAAA`;
  assert.equal(verifySignedSessionToken(tampered, { secretOverride: SESSION_KEY }), null);

  // Expired session rejected
  assert.equal(
    verifySignedSessionToken(token, { secretOverride: SESSION_KEY, nowSeconds: session.expiresAt + 1 }),
    null,
  );

  // Policy version invalidation rejected
  assert.equal(
    verifySignedSessionToken(token, { secretOverride: SESSION_KEY, minPolicyVersion: 3 }),
    null,
  );
});

test('CSRF guard enforces Origin match and session-bound token', () => {
  const { session } = createSignedSessionToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      displayName: 'Alice',
      email: 'alice@acme.local',
      provider: 'local-dev',
      policyVersion: 1,
    },
    SESSION_KEY,
  );
  const csrf = deriveCsrfToken(session, SESSION_KEY);

  const goodReq = new Request('http://localhost:3000/api/tenant/agent/grants', {
    method: 'POST',
    headers: {
      host: 'localhost:3000',
      origin: 'http://localhost:3000',
      [CSRF_HEADER_NAME]: csrf,
    },
  });
  assert.deepEqual(verifyCsrfRequest(goodReq, session, SESSION_KEY), { ok: true });

  const badOriginReq = new Request('http://localhost:3000/api/tenant/agent/grants', {
    method: 'POST',
    headers: {
      host: 'localhost:3000',
      origin: 'https://evil.example',
      [CSRF_HEADER_NAME]: csrf,
    },
  });
  assert.equal(verifyCsrfRequest(badOriginReq, session, SESSION_KEY).ok, false);

  const badTokenReq = new Request('http://localhost:3000/api/tenant/agent/grants', {
    method: 'POST',
    headers: {
      host: 'localhost:3000',
      origin: 'http://localhost:3000',
      [CSRF_HEADER_NAME]: 'wrong-token',
    },
  });
  assert.equal(verifyCsrfRequest(badTokenReq, session, SESSION_KEY).ok, false);
});

test('Identity binding rejects cross-tenant spoofing and path traversal', () => {
  const { session } = createSignedSessionToken(
    {
      tenantId: 'acme',
      principalId: 'bob',
      displayName: 'Bob',
      email: 'bob@acme.local',
      provider: 'local-dev',
      policyVersion: 1,
    },
    SESSION_KEY,
  );

  assert.deepEqual(bindTenantIdentityFromSession(session, 'acme'), {
    tenantId: 'acme',
    principalId: 'bob',
  });
  assert.throws(() => bindTenantIdentityFromSession(session, 'other-tenant'), /cross-tenant/);
  assert.throws(() => sanitizeUpstreamSegments(['agent', '..', 'platform']), /invalid-path-segment/);
  assert.deepEqual(sanitizeUpstreamSegments(['agent', 'grants']), ['agent', 'grants']);
});

test('Plugin registry requires permission metadata on plugin nav and validates renderer schemas', () => {
  assert.throws(
    () =>
      defineStudioConfig({
        branding: {
          productName: 'Test',
          tagline: 'Test',
          logoText: 'T',
          accentColor: '#10b981',
          accentMuted: '#000',
        },
        navigation: [],
        plugins: [
          {
            id: 'bad-plugin',
            name: 'Missing Permission Nav',
            nav: [{ id: 'custom', href: '/custom', label: 'Custom' }],
          },
        ],
      }),
    /requires-permission/,
  );

  const cfg = defineStudioConfig({
    branding: {
      productName: 'Test',
      tagline: 'Test',
      logoText: 'T',
      accentColor: '#10b981',
      accentMuted: '#000',
    },
    navigation: [],
    plugins: [
      {
        id: 'chart-plugin',
        name: 'Chart Plugin',
        toolResultRenderers: {
          'custom.chart': {
            id: 'custom.chart',
            validate: (p) => typeof p === 'object' && p !== null && 'series' in p,
            render: () => null,
          },
        },
      },
    ],
  });

  assert.ok(resolveToolResultRenderer(cfg, 'custom.chart', { series: [1, 2, 3] }));
  assert.equal(resolveToolResultRenderer(cfg, 'custom.chart', { bad: true }), null);
});

test('Cookie parser ignores malformed percent-encoding and production cookies enforce Secure', () => {
  const parsed = parseCookieHeader('bad=%E0%A4%A; good=hello%20world');
  assert.equal(parsed.bad, undefined);
  assert.equal(parsed.good, 'hello world');

  const prevEnv = process.env.NODE_ENV;
  const prevAllow = process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE;
  try {
    (process.env as Record<string, string | undefined>).NODE_ENV = 'production';
    delete process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE;
    assert.ok(buildSessionCookieHeader('tok').includes('; Secure'));
    assert.ok(buildClearSessionCookieHeader().includes('; Secure'));
  } finally {
    (process.env as Record<string, string | undefined>).NODE_ENV = prevEnv;
    if (prevAllow === undefined) delete process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE;
    else process.env.STUDIO_ALLOW_INSECURE_HTTP_COOKIE = prevAllow;
  }
});
