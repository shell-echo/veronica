import assert from 'node:assert/strict';
import {
  createHash,
  createHmac,
  generateKeyPairSync,
  sign as cryptoSign,
  verify as cryptoVerify,
  type KeyObject,
} from 'node:crypto';
import test from 'node:test';

import { verifyJwtWithJwk, type JwksKeyEntry } from '../server/auth/jwksVerifier.ts';
import { createOidcTransaction, verifyOidcTransactionFromRequest } from '../server/auth/oidcTransaction.ts';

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
import {
  DEFAULT_HITL_APPROVAL_TOOLS,
  STRICT_SANDBOX_HITL_TOOLS,
  findGatedToolsInPayload,
  resolveHitlApprovalTools,
} from '../studio.policy.ts';
import { MESSAGE_CATALOGS, SUPPORTED_LOCALES, normalizeLocale, translate, type MessageKey } from '../lib/i18n/index.ts';
import { nextThemeMode, normalizeThemeMode, resolveThemeMode } from '../lib/theme/mode.ts';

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

test('Native JWKS verifier validates RS256/ES256/EdDSA ID tokens and rejects alg confusion/expiry/nonce mismatch', () => {
  const now = 1700001000;
  const basePayload = {
    iss: 'https://idp.example.com',
    aud: 'veronica-studio-client',
    sub: 'alice',
    tenant_id: 'acme',
    nonce: 'nonce-xyz-123',
    exp: now + 300,
    iat: now - 10,
  };

  function makeSignedJwt(
    alg: 'RS256' | 'ES256' | 'EdDSA',
    keyPair: { publicKey: KeyObject; privateKey: KeyObject },
    overrides?: Record<string, unknown>,
  ) {
    const h = Buffer.from(JSON.stringify({ alg, typ: 'JWT', kid: `k-${alg}` })).toString('base64url');
    const p = Buffer.from(JSON.stringify({ ...basePayload, ...(overrides ?? {}) })).toString('base64url');
    const input = Buffer.from(`${h}.${p}`, 'utf8');
    let sig: Buffer;
    if (alg === 'RS256') {
      sig = cryptoSign('sha256', input, keyPair.privateKey);
    } else if (alg === 'ES256') {
      sig = cryptoSign('sha256', input, { key: keyPair.privateKey, dsaEncoding: 'ieee-p1363' });
    } else {
      sig = cryptoSign(null, input, keyPair.privateKey);
    }
    return `${h}.${p}.${sig.toString('base64url')}`;
  }

  // RS256
  const rsa = generateKeyPairSync('rsa', { modulusLength: 2048 });
  const rsaJwk = { ...(rsa.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'k-RS256', use: 'sig' };
  const rsaJwt = makeSignedJwt('RS256', rsa);
  const rsaClaims = verifyJwtWithJwk(rsaJwt, rsaJwk, {
    issuer: 'https://idp.example.com',
    clientId: 'veronica-studio-client',
    expectedNonce: 'nonce-xyz-123',
    nowSeconds: now,
  });
  assert.equal(rsaClaims.sub, 'alice');

  // ES256
  const ec = generateKeyPairSync('ec', { namedCurve: 'prime256v1' });
  const ecJwk = { ...(ec.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'k-ES256', use: 'sig' };
  const ecJwt = makeSignedJwt('ES256', ec);
  assert.equal(
    verifyJwtWithJwk(ecJwt, ecJwk, {
      issuer: 'https://idp.example.com',
      clientId: 'veronica-studio-client',
      expectedNonce: 'nonce-xyz-123',
      nowSeconds: now,
    }).tenant_id,
    'acme',
  );

  // EdDSA
  const ed = generateKeyPairSync('ed25519');
  const edJwk = { ...(ed.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'k-EdDSA', use: 'sig' };
  const edJwt = makeSignedJwt('EdDSA', ed);
  assert.equal(
    verifyJwtWithJwk(edJwt, edJwk, {
      issuer: 'https://idp.example.com',
      clientId: 'veronica-studio-client',
      expectedNonce: 'nonce-xyz-123',
      nowSeconds: now,
    }).sub,
    'alice',
  );

  // Reject nonce mismatch, expired token, and alg=none
  assert.throws(
    () =>
      verifyJwtWithJwk(edJwt, edJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'wrong-nonce',
        nowSeconds: now,
      }),
    /nonce-mismatch/,
  );
  const expJwt = makeSignedJwt('EdDSA', ed, { exp: now - 120 });
  assert.throws(
    () =>
      verifyJwtWithJwk(expJwt, edJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /expired/,
  );
  const noneJwt = `${Buffer.from('{"alg":"none"}').toString('base64url')}.${Buffer.from(JSON.stringify(basePayload)).toString('base64url')}.sig`;
  assert.throws(
    () =>
      verifyJwtWithJwk(noneJwt, edJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /unsupported-alg/,
  );

  // Reject cross-family key confusion: RS256 with EC JWK, ES256 with RSA JWK, ES256 with P-384 JWK, and jwk.alg mismatch
  assert.throws(
    () =>
      verifyJwtWithJwk(rsaJwt, ecJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /key-type-mismatch/,
  );
  assert.throws(
    () =>
      verifyJwtWithJwk(ecJwt, rsaJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /key-type-mismatch/,
  );
  const ec384 = generateKeyPairSync('ec', { namedCurve: 'secp384r1' });
  const ec384Jwk = { ...(ec384.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'k-384', use: 'sig' };
  assert.throws(
    () =>
      verifyJwtWithJwk(ecJwt, ec384Jwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /key-type-mismatch/,
  );
  assert.throws(
    () =>
      verifyJwtWithJwk(rsaJwt, { ...rsaJwk, alg: 'RS512' }, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /jwk-alg-mismatch/,
  );

  // OIDC Core §3.1.3.7: multi-audience ID token must carry matching azp; empty expectedNonce rejected
  const multiAudNoAzp = makeSignedJwt('EdDSA', ed, { aud: ['veronica-studio-client', 'other-client'] });
  assert.throws(
    () =>
      verifyJwtWithJwk(multiAudNoAzp, edJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: 'nonce-xyz-123',
        nowSeconds: now,
      }),
    /azp-mismatch/,
  );
  const multiAudGoodAzp = makeSignedJwt('EdDSA', ed, {
    aud: ['veronica-studio-client', 'other-client'],
    azp: 'veronica-studio-client',
  });
  assert.equal(
    verifyJwtWithJwk(multiAudGoodAzp, edJwk, {
      issuer: 'https://idp.example.com',
      clientId: 'veronica-studio-client',
      expectedNonce: 'nonce-xyz-123',
      nowSeconds: now,
    }).sub,
    'alice',
  );
  assert.throws(
    () =>
      verifyJwtWithJwk(edJwt, edJwk, {
        issuer: 'https://idp.example.com',
        clientId: 'veronica-studio-client',
        expectedNonce: '   ',
        nowSeconds: now,
      }),
    /expected-nonce-required/,
  );
});

test('Server-side HITL tool gate detects gated tools across allowed_tools, operation IDs, and OpenAI/Veronica tool schemas', () => {
  assert.deepEqual(
    findGatedToolsInPayload({ allowed_tools: ['safe_tool', 'workspace_search_module'] }, DEFAULT_HITL_APPROVAL_TOOLS),
    ['workspace_search_module'],
  );
  assert.deepEqual(
    findGatedToolsInPayload(
      { tools: [{ type: 'function', function: { name: 'json_policy_eval_module' } }] },
      DEFAULT_HITL_APPROVAL_TOOLS,
    ),
    ['json_policy_eval_module'],
  );
  // Default tiered HITL gates takeover & interactive preview without blocking routine in-sandbox operations
  assert.deepEqual(
    findGatedToolsInPayload(
      {
        allowed_operations: ['sandbox.exec', 'sandbox.files.write', 'sandbox.takeover', 'sandbox.web_preview.interact'],
        tools: [{ type: 'function', function: { name: 'custom_runner', operation_id: 'sandbox.code.execute' } }],
      },
      DEFAULT_HITL_APPROVAL_TOOLS,
    ),
    ['sandbox_takeover', 'sandbox_web_preview_interact'],
  );
  // Strict enterprise tier (`STUDIO_HITL_APPROVAL_TOOLS=strict`) maps all operation IDs including in-sandbox exec/code/write
  const strictTierTools = resolveHitlApprovalTools('strict');
  assert.ok(STRICT_SANDBOX_HITL_TOOLS.every((t) => strictTierTools.includes(t)));
  assert.deepEqual(
    findGatedToolsInPayload(
      {
        allowed_operations: ['sandbox.exec', 'sandbox.files.write', 'sandbox.takeover', 'sandbox.web_preview.interact'],
        tools: [{ type: 'function', function: { name: 'custom_runner', operation_id: 'sandbox.code.execute' } }],
      },
      strictTierTools,
    ),
    ['sandbox_exec', 'sandbox_write_file', 'sandbox_takeover', 'sandbox_web_preview_interact', 'sandbox_python'],
  );
  assert.deepEqual(
    findGatedToolsInPayload({ tools: [{ name: 'safe_read_only' }] }, DEFAULT_HITL_APPROVAL_TOOLS),
    [],
  );
});

test('OIDC PKCE transaction cookie seals state/nonce/codeVerifier and rejects tampering', () => {
  const { tx, codeChallenge, cookieHeader } = createOidcTransaction(SESSION_KEY);
  const expectedChallenge = createHash('sha256').update(tx.codeVerifier, 'ascii').digest('base64url');
  assert.equal(codeChallenge, expectedChallenge);

  const cookiePair = cookieHeader.split(';')[0];
  const req = new Request('http://localhost:3000/api/auth/oidc/callback', {
    headers: { cookie: cookiePair },
  });
  const parsed = verifyOidcTransactionFromRequest(req, SESSION_KEY);
  assert.ok(parsed);
  assert.equal(parsed.state, tx.state);
  assert.equal(parsed.nonce, tx.nonce);
  assert.equal(parsed.codeVerifier, tx.codeVerifier);

  const badReq = new Request('http://localhost:3000/api/auth/oidc/callback', {
    headers: { cookie: `${cookiePair}tampered` },
  });
  assert.equal(verifyOidcTransactionFromRequest(badReq, SESSION_KEY), null);
});

test('i18n catalogs maintain 100% key and placeholder parity across supported locales', () => {
  const enKeys = Object.keys(MESSAGE_CATALOGS.en).sort() as MessageKey[];
  assert.ok(enKeys.length > 100, 'Expected full Studio message catalog');

  const extractPlaceholders = (msg: string) => [...msg.matchAll(/\{([a-zA-Z0-9_]+)\}/g)].map((m) => m[1]).sort();

  for (const localeMeta of SUPPORTED_LOCALES) {
    const catalog = MESSAGE_CATALOGS[localeMeta.code];
    const keys = Object.keys(catalog).sort();
    assert.deepEqual(keys, enKeys, `Locale ${localeMeta.code} keys must match en`);

    for (const key of enKeys) {
      const value = catalog[key];
      assert.equal(typeof value, 'string');
      assert.ok(value.trim().length > 0, `Empty translation for ${localeMeta.code}:${key}`);
      assert.deepEqual(
        extractPlaceholders(value),
        extractPlaceholders(MESSAGE_CATALOGS.en[key]),
        `Placeholder mismatch for ${localeMeta.code}:${key}`,
      );
    }
  }

  assert.equal(normalizeLocale('zh-CN'), 'zh-CN');
  assert.equal(normalizeLocale('zh-Hans-CN'), 'zh-CN');
  assert.equal(normalizeLocale('zh_TW'), 'zh-CN');
  assert.equal(normalizeLocale('en-US'), 'en');
  assert.equal(normalizeLocale(undefined), 'en');

  assert.equal(translate('zh-CN', 'workspace.budgetUsed', { used: 120 }), '已用：120');
  assert.equal(translate('en', 'workspace.budgetUsed', { used: 120 }), 'used: 120');
  assert.equal(
    translate('en', 'shell.nav.workspace', undefined, { en: { 'shell.nav.workspace': 'Custom Lab' } }),
    'Custom Lab',
  );
});

test('Theme mode defaults to system, resolves OS preference, and cycles cleanly', () => {
  assert.equal(normalizeThemeMode(null), 'system');
  assert.equal(normalizeThemeMode(undefined), 'system');
  assert.equal(normalizeThemeMode('invalid'), 'system');
  assert.equal(normalizeThemeMode('light'), 'light');
  assert.equal(normalizeThemeMode('dark'), 'dark');
  assert.equal(normalizeThemeMode('system'), 'system');

  assert.equal(resolveThemeMode('system', false), 'light');
  assert.equal(resolveThemeMode('system', true), 'dark');
  assert.equal(resolveThemeMode('light', true), 'light');
  assert.equal(resolveThemeMode('dark', false), 'dark');

  assert.equal(nextThemeMode('system'), 'light');
  assert.equal(nextThemeMode('light'), 'dark');
  assert.equal(nextThemeMode('dark'), 'system');
});
