import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import test from 'node:test';

import {
  createSignedSessionToken,
  SESSION_COOKIE_NAME,
  verifySameOrigin,
} from '../server/auth/session.ts';
import {
  CONNECTOR_ALLOW_HEADERS,
  CONNECTOR_PORT_REF,
  ConnectorRevocationStore,
  createConnectorChannelHandler,
  createConnectorRevocationStore,
  issueConnectorToken,
  isValidExtensionId,
  MAX_CONNECTOR_TOKEN_TTL_SECONDS,
  parseAllowedExtensionIds,
  parseExtensionOrigin,
  resolveConnectorChannelConfig,
  verifyConnectorToken,
} from '../server/standalone/connectorChannel.ts';

const EXT_A = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
const EXT_B = 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
const EXT_UNPINNED = 'cccccccccccccccccccccccccccccccc';
const TEST_SECRET = 'veronica-connector-test-secret-0123456789';

function makeRequest(
  path: string,
  init?: {
    method?: string;
    origin?: string | null;
    authorization?: string;
    cookie?: string;
    epoch?: string;
    body?: string;
  },
): Request {
  const headers = new Headers();
  if (init?.origin !== undefined && init.origin !== null) {
    headers.set('Origin', init.origin);
  }
  if (init?.authorization !== undefined) {
    headers.set('Authorization', init.authorization);
  }
  if (init?.cookie !== undefined) {
    headers.set('Cookie', init.cookie);
  }
  if (init?.epoch !== undefined) {
    headers.set('X-Veronica-Connector-Epoch', init.epoch);
  }
  if (init?.body !== undefined) {
    headers.set('Content-Type', 'application/json');
  }
  return new Request(`https://studio.example.com${path}`, {
    method: init?.method ?? 'GET',
    headers,
    body: init?.body,
  });
}

test('Connector channel is strictly default-OFF and fails closed on missing flag or invalid extension IDs', async () => {
  // 1. Default empty env -> 404 connector-disabled (zero CORS headers)
  const defaultHandler = createConnectorChannelHandler({ env: {} });
  for (const [method, path] of [
    ['GET', '/api/connector/health'],
    ['OPTIONS', '/api/connector/session'],
    ['GET', '/api/connector/session'],
    ['POST', '/api/connector/events'],
  ] as const) {
    const res = await defaultHandler(
      makeRequest(path, { method, origin: `chrome-extension://${EXT_A}` }),
    );
    assert.equal(res.status, 404, `${method} ${path} must fail closed when default-OFF`);
    assert.deepEqual(await res.json(), { error: 'connector-disabled' });
    assert.equal(res.headers.get('access-control-allow-origin'), null);
    assert.equal(res.headers.get('cache-control'), 'no-store');
    assert.equal(res.headers.get('x-frame-options'), 'DENY');
    assert.equal(res.headers.get('x-content-type-options'), 'nosniff');
  }

  // 2. Flag enabled but empty allowlist -> fails closed
  const noAllowlist = createConnectorChannelHandler({
    env: {
      BFF_ENABLE_BROWSER_CONNECTOR: '1',
      BFF_ALLOWED_EXTENSION_IDS: '   ',
    },
  });
  const noAllowlistRes = await noAllowlist(
    makeRequest('/api/connector/health', { origin: `chrome-extension://${EXT_A}` }),
  );
  assert.equal(noAllowlistRes.status, 404);
  assert.deepEqual(await noAllowlistRes.json(), { error: 'connector-disabled' });

  // 3. Valid allowlist but flag not explicitly '1' or 'true' -> fails closed
  for (const rawFlag of ['0', 'false', 'yes', 'on', 'enabled', '']) {
    const disabledByFlag = createConnectorChannelHandler({
      env: {
        BFF_ENABLE_BROWSER_CONNECTOR: rawFlag,
        BFF_ALLOWED_EXTENSION_IDS: EXT_A,
      },
    });
    const res = await disabledByFlag(
      makeRequest('/api/connector/health', { origin: `chrome-extension://${EXT_A}` }),
    );
    assert.equal(res.status, 404, `flag=${JSON.stringify(rawFlag)} must keep connector disabled`);
  }

  // 4. Invalid extension IDs rejected fail-closed (uppercase, wrong length, chars > 'p', wildcard, mixed valid+invalid)
  assert.equal(isValidExtensionId(EXT_A), true);
  assert.equal(isValidExtensionId('abcdefghijklmnopabcdefghijklmnop'), true);
  assert.equal(isValidExtensionId('AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'), false); // uppercase
  assert.equal(isValidExtensionId('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), false); // 31 chars
  assert.equal(isValidExtensionId('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), false); // 33 chars
  assert.equal(isValidExtensionId('qaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), false); // 'q' outside [a-p]
  assert.equal(isValidExtensionId('1aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), false); // digit
  assert.equal(isValidExtensionId('*'), false);

  for (const badAllowlist of [
    '*',
    'not-a-valid-extension-id',
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA',
    'qaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
    `chrome-extension://${EXT_A}`,
    `${EXT_A},*`,
    `${EXT_A},invalid-second-id`,
  ]) {
    const parsed = parseAllowedExtensionIds(badAllowlist);
    assert.ok(parsed.invalidTokens.length > 0, `expected invalidTokens for ${badAllowlist}`);

    const cfg = resolveConnectorChannelConfig({
      env: {
        BFF_ENABLE_BROWSER_CONNECTOR: 'true',
        BFF_ALLOWED_EXTENSION_IDS: badAllowlist,
      },
    });
    assert.equal(cfg.enabled, false, `allowlist ${badAllowlist} must fail closed`);

    const handler = createConnectorChannelHandler({
      env: {
        BFF_ENABLE_BROWSER_CONNECTOR: 'true',
        BFF_ALLOWED_EXTENSION_IDS: badAllowlist,
      },
    });
    const res = await handler(
      makeRequest('/api/connector/health', { origin: `chrome-extension://${EXT_A}` }),
    );
    assert.equal(res.status, 404);
    assert.deepEqual(await res.json(), { error: 'connector-disabled' });
  }
});

test('Strict extension-origin isolation, CORS preflight, and zero weakening of Studio verifySameOrigin', async () => {
  const handler = createConnectorChannelHandler({
    env: {
      BFF_ENABLE_BROWSER_CONNECTOR: 'true',
      BFF_ALLOWED_EXTENSION_IDS: `${EXT_A}, ${EXT_B}`,
      BFF_CONNECTOR_TOKEN_SECRET: TEST_SECRET,
    },
  });

  // 1. Non-allowlisted / missing / web / malformed origins rejected with 403 and ZERO CORS headers
  const forbiddenOrigins: Array<string | null> = [
    null,
    '',
    'null',
    '*',
    'https://evil.com',
    'http://localhost:3000',
    'https://studio.example.com',
    `chrome-extension://${EXT_UNPINNED}`,
    `chrome-extension://${EXT_A}/`,
    `chrome-extension://${EXT_A}/sidepanel.html`,
    `chrome-extension://${EXT_A.toUpperCase()}`,
    `moz-extension://${EXT_A}`,
  ];
  for (const badOrigin of forbiddenOrigins) {
    assert.equal(
      badOrigin === `chrome-extension://${EXT_UNPINNED}` ? parseExtensionOrigin(badOrigin) : parseExtensionOrigin(badOrigin),
      badOrigin === `chrome-extension://${EXT_UNPINNED}` ? EXT_UNPINNED : null,
    );

    for (const method of ['GET', 'OPTIONS'] as const) {
      const res = await handler(
        makeRequest('/api/connector/health', { method, origin: badOrigin }),
      );
      assert.equal(
        res.status,
        403,
        `${method} with origin=${String(badOrigin)} must fail closed with 403`,
      );
      assert.deepEqual(await res.json(), { error: 'connector-origin-forbidden' });
      assert.equal(res.headers.get('access-control-allow-origin'), null);
      assert.equal(res.headers.get('access-control-allow-credentials'), null);
      assert.equal(res.headers.get('vary'), 'Origin');
      assert.equal(res.headers.get('cache-control'), 'no-store');
      assert.equal(res.headers.get('x-frame-options'), 'DENY');
    }
  }

  // 2. Valid CORS OPTIONS preflight for allowlisted extension origin
  const preflight = await handler(
    makeRequest('/api/connector/session', {
      method: 'OPTIONS',
      origin: `chrome-extension://${EXT_A}`,
    }),
  );
  assert.equal(preflight.status, 204);
  assert.equal(await preflight.text(), '');
  assert.equal(preflight.headers.get('access-control-allow-origin'), `chrome-extension://${EXT_A}`);
  assert.equal(preflight.headers.get('access-control-allow-credentials'), null);
  assert.equal(preflight.headers.get('access-control-allow-headers'), CONNECTOR_ALLOW_HEADERS);
  assert.ok(preflight.headers.get('access-control-allow-methods')?.includes('DELETE'));
  assert.equal(preflight.headers.get('vary'), 'Origin');
  assert.equal(preflight.headers.get('cache-control'), 'no-store');
  assert.equal(preflight.headers.get('x-frame-options'), 'DENY');
  assert.equal(preflight.headers.get('x-content-type-options'), 'nosniff');

  // 3. Health endpoint returns exact pinned origin + experimental port classification
  const health = await handler(
    makeRequest('/api/connector/health', {
      method: 'GET',
      origin: `chrome-extension://${EXT_B}`,
    }),
  );
  assert.equal(health.status, 200);
  assert.equal(health.headers.get('access-control-allow-origin'), `chrome-extension://${EXT_B}`);
  assert.equal(health.headers.get('vary'), 'Origin');
  assert.equal(health.headers.get('cache-control'), 'no-store');
  assert.equal(health.headers.get('x-frame-options'), 'DENY');
  assert.deepEqual(await health.json(), {
    ok: true,
    channel: 'browser-connector',
    status: 'ready',
    portRef: CONNECTOR_PORT_REF,
    classification: 'experimental',
    upstreamConfigured: false,
    extensionId: EXT_B,
  });

  // 4. Verify Studio's own verifySameOrigin STILL strictly rejects chrome-extension:// origins
  const studioReq = new Request('https://studio.example.com/api/tenant/agent/sessions', {
    method: 'POST',
    headers: { Origin: `chrome-extension://${EXT_A}` },
  });
  const studioOriginCheck = verifySameOrigin(studioReq);
  assert.equal(studioOriginCheck.ok, false);
});

test('HMAC-signed connector token issuance, tamper rejection, expiry, extension binding, and cross-domain cookie rejection', async () => {
  let now = 1_750_000_000;
  const store = createConnectorRevocationStore();

  const { token, claims } = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      extensionId: EXT_A,
      policyVersion: 3,
      connectorEpoch: 7,
      nowSeconds: now,
    },
    TEST_SECRET,
    300,
  );
  assert.equal(claims.tenantId, 'acme');
  assert.equal(claims.principalId, 'alice');
  assert.equal(claims.extensionId, EXT_A);
  assert.equal(claims.policyVersion, 3);
  assert.equal(claims.connectorEpoch, 7);
  assert.equal(claims.iat, now);
  assert.equal(claims.exp, now + 300);
  assert.ok(claims.jti.startsWith('ct_'));

  // 1. Valid verification
  const okRes = verifyConnectorToken(`Bearer ${token}`, TEST_SECRET, EXT_A, store, { nowSeconds: now + 10 });
  assert.equal(okRes.ok, true);
  if (okRes.ok) {
    assert.deepEqual(okRes.claims, claims);
  }

  // 2. Missing / malformed auth header
  assert.deepEqual(verifyConnectorToken(null, TEST_SECRET, EXT_A, store, { nowSeconds: now }), {
    ok: false,
    status: 401,
    error: 'connector-token-missing',
  });
  assert.deepEqual(verifyConnectorToken(`Basic ${token}`, TEST_SECRET, EXT_A, store, { nowSeconds: now }), {
    ok: false,
    status: 401,
    error: 'connector-token-malformed',
  });
  assert.deepEqual(verifyConnectorToken('Bearer bad.token', TEST_SECRET, EXT_A, store, { nowSeconds: now }), {
    ok: false,
    status: 401,
    error: 'connector-token-malformed',
  });

  // 3. HMAC signature tamper & payload tamper & wrong secret rejection
  const [ver, payloadB64, sig] = token.split('.');
  const flippedSig = `${sig.slice(0, -1)}${sig.endsWith('A') ? 'B' : 'A'}`;
  const sigTamper = verifyConnectorToken(
    `Bearer ${ver}.${payloadB64}.${flippedSig}`,
    TEST_SECRET,
    EXT_A,
    store,
    { nowSeconds: now },
  );
  assert.equal(sigTamper.ok, false);
  if (!sigTamper.ok) {
    assert.equal(sigTamper.status, 401);
    assert.equal(sigTamper.error, 'connector-token-invalid');
  }

  const tamperedPayload = Buffer.from(
    JSON.stringify({ ...claims, principalId: 'plat-admin' }),
    'utf8',
  ).toString('base64url');
  const payloadTamper = verifyConnectorToken(
    `Bearer ${ver}.${tamperedPayload}.${sig}`,
    TEST_SECRET,
    EXT_A,
    store,
    { nowSeconds: now },
  );
  assert.equal(payloadTamper.ok, false);
  if (!payloadTamper.ok) {
    assert.equal(payloadTamper.status, 401);
    assert.equal(payloadTamper.error, 'connector-token-invalid');
  }

  const wrongSecret = verifyConnectorToken(
    `Bearer ${token}`,
    'different-secret-that-must-not-verify-token',
    EXT_A,
    store,
    { nowSeconds: now },
  );
  assert.equal(wrongSecret.ok, false);

  // 4. Studio session cookie token cannot be replayed as connector token (domain separation + format)
  const { token: studioCookieToken } = createSignedSessionToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      displayName: 'Alice',
      email: 'alice@acme.local',
      provider: 'local-dev',
      policyVersion: 3,
    },
    Buffer.from(TEST_SECRET, 'utf8'),
  );
  const crossDomain = verifyConnectorToken(
    `Bearer ${studioCookieToken}`,
    TEST_SECRET,
    EXT_A,
    store,
    { nowSeconds: now },
  );
  assert.equal(crossDomain.ok, false);

  // 5. Expiry boundary (exp <= now rejected)
  const atExpiry = verifyConnectorToken(`Bearer ${token}`, TEST_SECRET, EXT_A, store, {
    nowSeconds: claims.exp,
  });
  assert.deepEqual(atExpiry, { ok: false, status: 401, error: 'connector-token-expired' });

  // 6. Extension-ID binding mismatch rejected with 403
  const extMismatch = verifyConnectorToken(`Bearer ${token}`, TEST_SECRET, EXT_B, store, {
    nowSeconds: now + 5,
  });
  assert.deepEqual(extMismatch, { ok: false, status: 403, error: 'connector-extension-mismatch' });

  // 7. Excessive TTL rejected on issuance
  assert.throws(
    () =>
      issueConnectorToken(
        {
          tenantId: 'acme',
          principalId: 'alice',
          extensionId: EXT_A,
          policyVersion: 1,
          connectorEpoch: 1,
        },
        TEST_SECRET,
        MAX_CONNECTOR_TOKEN_TTL_SECONDS + 1,
      ),
    /connector-invalid-ttl/,
  );

  // 8. Handler ignores ambient cookies completely (zero cookie auth surface)
  const handler = createConnectorChannelHandler({
    enabled: true,
    allowedExtensionIds: [EXT_A],
    tokenSecret: TEST_SECRET,
    revocationStore: store,
    nowSeconds: () => now,
  });
  const cookieOnly = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      cookie: `${SESSION_COOKIE_NAME}=${encodeURIComponent(studioCookieToken)}`,
    }),
  );
  assert.equal(cookieOnly.status, 401);
  assert.deepEqual(await cookieOnly.json(), { error: 'connector-token-missing' });
});

test('Revocation registry & handler endpoints: session GET/DELETE, revoke-all, policyVersion eviction, extension kill-switch, and 501 upstream placeholders', async () => {
  let now = 1_750_010_000;
  const store = new ConnectorRevocationStore();
  const handler = createConnectorChannelHandler({
    enabled: true,
    allowedExtensionIds: [EXT_A, EXT_B],
    tokenSecret: TEST_SECRET,
    revocationStore: store,
    nowSeconds: () => now,
  });

  const aliceT1 = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      extensionId: EXT_A,
      policyVersion: 2,
      connectorEpoch: 4,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );
  const aliceT2 = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      extensionId: EXT_A,
      policyVersion: 2,
      connectorEpoch: 5,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );
  const bobT1 = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'bob',
      extensionId: EXT_A,
      policyVersion: 2,
      connectorEpoch: 1,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );

  // 1. GET /api/connector/session returns verified claims; validates optional X-Veronica-Connector-Epoch
  const getSess = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${aliceT1.token}`,
      epoch: '4',
    }),
  );
  assert.equal(getSess.status, 200);
  assert.deepEqual(await getSess.json(), {
    authenticated: true,
    claims: aliceT1.claims,
  });

  const wrongEpoch = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${aliceT1.token}`,
      epoch: '999',
    }),
  );
  assert.equal(wrongEpoch.status, 403);
  assert.deepEqual(await wrongEpoch.json(), { error: 'connector-epoch-mismatch' });

  // 2. Fail-closed 501 placeholders for /events & /actions (authenticated only; unauthenticated -> 401)
  const unauthEvents = await handler(
    makeRequest('/api/connector/events', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
    }),
  );
  assert.equal(unauthEvents.status, 401);

  for (const [method, path] of [
    ['GET', '/api/connector/events'],
    ['POST', '/api/connector/events'],
    ['POST', '/api/connector/actions'],
  ] as const) {
    const res = await handler(
      makeRequest(path, {
        method,
        origin: `chrome-extension://${EXT_A}`,
        authorization: `Bearer ${aliceT1.token}`,
      }),
    );
    assert.equal(res.status, 501, `${method} ${path} must return 501 placeholder`);
    const data = (await res.json()) as { error: string; portRef: string; classification: string };
    assert.equal(data.error, 'connector-upstream-not-configured');
    assert.equal(data.portRef, CONNECTOR_PORT_REF);
    assert.equal(data.classification, 'experimental');
  }

  // 3. DELETE /api/connector/session revokes ONLY aliceT1 (single token jti), leaving aliceT2 intact
  const delRes = await handler(
    makeRequest('/api/connector/session', {
      method: 'DELETE',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${aliceT1.token}`,
    }),
  );
  assert.equal(delRes.status, 200);
  assert.deepEqual(await delRes.json(), {
    revoked: true,
    scope: 'token',
    jti: aliceT1.claims.jti,
  });

  const t1AfterDelete = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${aliceT1.token}`,
    }),
  );
  assert.equal(t1AfterDelete.status, 401);
  assert.deepEqual(await t1AfterDelete.json(), { error: 'connector-token-revoked' });

  const t2StillValid = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${aliceT2.token}`,
    }),
  );
  assert.equal(t2StillValid.status, 200);

  // 4. POST /api/connector/revoke-all revokes all of Alice's tokens (including another token issued at same second)
  //    without evicting Bob who shares the same published extension ID
  const aliceT3 = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      extensionId: EXT_A,
      policyVersion: 2,
      connectorEpoch: 6,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );
  const revokeAllRes = await handler(
    makeRequest('/api/connector/revoke-all', {
      method: 'POST',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${aliceT2.token}`,
    }),
  );
  assert.equal(revokeAllRes.status, 200);
  assert.deepEqual(await revokeAllRes.json(), {
    revoked: true,
    scope: 'principal',
    tenantId: 'acme',
    principalId: 'alice',
    extensionId: EXT_A,
    revokedAt: now,
  });

  for (const revokedToken of [aliceT2.token, aliceT3.token]) {
    const check = await handler(
      makeRequest('/api/connector/session', {
        method: 'GET',
        origin: `chrome-extension://${EXT_A}`,
        authorization: `Bearer ${revokedToken}`,
      }),
    );
    assert.equal(check.status, 401);
  }

  // Bob's token on the same extension ID stays active
  const bobStillValid = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${bobT1.token}`,
    }),
  );
  assert.equal(bobStillValid.status, 200);

  // 5. policyVersion bump evicts Bob's token immediately; token minted at new policyVersion succeeds
  store.bumpPolicyVersion('acme', 3);
  const bobAfterBump = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${bobT1.token}`,
    }),
  );
  assert.equal(bobAfterBump.status, 401);
  assert.deepEqual(await bobAfterBump.json(), { error: 'connector-policy-version-mismatch' });

  now += 5;
  const bobNewPolicy = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'bob',
      extensionId: EXT_A,
      policyVersion: 3,
      connectorEpoch: 2,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );
  const bobNewOk = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${bobNewPolicy.token}`,
    }),
  );
  assert.equal(bobNewOk.status, 200);

  // 6. Operator extension kill-switch revokes all tokens bound to EXT_A immediately
  store.revokeExtension(EXT_A, now);
  const bobAfterExtKill = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${bobNewPolicy.token}`,
    }),
  );
  assert.equal(bobAfterExtKill.status, 403);
  assert.deepEqual(await bobAfterExtKill.json(), { error: 'connector-extension-revoked' });

  // 7. Tokens bound to EXT_A rejected if sent from allowlisted EXT_B origin (extension binding check)
  now += 5;
  const extBToken = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'carol',
      extensionId: EXT_B,
      policyVersion: 3,
      connectorEpoch: 1,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );
  const crossExtOrigin = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_A}`,
      authorization: `Bearer ${extBToken.token}`,
    }),
  );
  assert.equal(crossExtOrigin.status, 403);
  assert.deepEqual(await crossExtOrigin.json(), { error: 'connector-extension-mismatch' });

  // 8. Principal-scoped policyVersion bump isolates other principals in the same tenant
  const daveToken = issueConnectorToken(
    {
      tenantId: 'acme',
      principalId: 'dave',
      extensionId: EXT_B,
      policyVersion: 3,
      connectorEpoch: 1,
      nowSeconds: now,
    },
    TEST_SECRET,
    600,
  );
  store.bumpPolicyVersion('acme', 4, 'carol');
  const carolEvicted = verifyConnectorToken(`Bearer ${extBToken.token}`, TEST_SECRET, EXT_B, store, {
    nowSeconds: now,
  });
  assert.deepEqual(carolEvicted, {
    ok: false,
    status: 401,
    error: 'connector-policy-version-mismatch',
  });
  const daveUnaffected = verifyConnectorToken(`Bearer ${daveToken.token}`, TEST_SECRET, EXT_B, store, {
    nowSeconds: now,
  });
  assert.equal(daveUnaffected.ok, true);

  // 9. Malformed epoch header, disallowed HTTP method, and unsafe/encoded path traversal fail closed
  const badEpoch = await handler(
    makeRequest('/api/connector/session', {
      method: 'GET',
      origin: `chrome-extension://${EXT_B}`,
      authorization: `Bearer ${daveToken.token}`,
      epoch: 'not-a-number',
    }),
  );
  assert.equal(badEpoch.status, 400);
  assert.deepEqual(await badEpoch.json(), { error: 'connector-epoch-invalid' });

  const badMethod = await handler(
    makeRequest('/api/connector/actions', {
      method: 'GET',
      origin: `chrome-extension://${EXT_B}`,
      authorization: `Bearer ${daveToken.token}`,
    }),
  );
  assert.equal(badMethod.status, 405);
  assert.equal(badMethod.headers.get('allow'), 'POST, OPTIONS');

  for (const badPath of [
    '/api/connector//health',
    '/api/connector/%2fhealth',
    '/api/connector/%252e%252e/health',
  ]) {
    const res = await handler(
      makeRequest(badPath, { method: 'GET', origin: `chrome-extension://${EXT_B}` }),
    );
    assert.equal(res.status, 400, `${badPath} must fail closed with 400`);
    assert.deepEqual(await res.json(), { error: 'invalid-path' });
  }
  const normalizedTraversal = await handler(
    makeRequest('/api/connector/%2e%2e/health', {
      method: 'GET',
      origin: `chrome-extension://${EXT_B}`,
    }),
  );
  assert.ok(
    [400, 404].includes(normalizedTraversal.status),
    `traversal path must fail closed (got ${normalizedTraversal.status})`,
  );

  // 10. Direct policyVersion options, future iat clock-skew guard, and weak secret rejection
  assert.deepEqual(
    verifyConnectorToken(`Bearer ${daveToken.token}`, TEST_SECRET, EXT_B, undefined, {
      nowSeconds: now,
      expectedPolicyVersion: 5,
    }),
    { ok: false, status: 401, error: 'connector-policy-version-mismatch' },
  );
  assert.deepEqual(
    verifyConnectorToken(`Bearer ${daveToken.token}`, TEST_SECRET, EXT_B, undefined, {
      nowSeconds: now - 120,
    }),
    { ok: false, status: 401, error: 'connector-token-not-yet-valid' },
  );
  assert.deepEqual(
    verifyConnectorToken(`Bearer ${daveToken.token}`, 'short', EXT_B, undefined, { nowSeconds: now }),
    { ok: false, status: 401, error: 'connector-secret-unconfigured' },
  );
});

test('Zero next/* imports and zero third-party runtime imports in connectorChannel.ts', () => {
  const filePath = resolve(import.meta.dirname, '..', 'server/standalone/connectorChannel.ts');
  const src = readFileSync(filePath, 'utf8');

  assert.equal(
    /from\s+['"]next(?:\/[^'"]*)?['"]/.test(src),
    false,
    'connectorChannel.ts must have zero next/* imports',
  );
  assert.equal(
    /import\(\s*['"]next(?:\/[^'"]*)?['"]\s*\)/.test(src),
    false,
    'connectorChannel.ts must have zero dynamic next/* imports',
  );

  // Every import specifier in connectorChannel.ts must be a node:* stdlib module (or relative path)
  const importSpecifiers = Array.from(src.matchAll(/(?:from|import)\s+['"]([^'"]+)['"]/g)).map(
    (m) => m[1],
  );
  assert.ok(importSpecifiers.length >= 1, 'expected at least one node:* import');
  for (const spec of importSpecifiers) {
    assert.ok(
      spec.startsWith('node:') || spec.startsWith('./') || spec.startsWith('../'),
      `Forbidden third-party runtime import in connectorChannel.ts: ${spec}`,
    );
  }
});
