import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer, type Server } from 'node:http';
import type { Socket } from 'node:net';
import { generateKeyPairSync, sign as cryptoSign, type KeyObject } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { ShareRateLimiter } from '../server/share/rateLimiter.ts';
import {
  parseSafeShareContentQuery,
  parseSafeSharePageQuery,
  parseSafeShareTextWindowQuery,
  resolveShareUnlockSecret,
} from '../server/share/params.ts';
import { readBoundedRequestJson, readBoundedRequestText } from '../server/http/boundedBody.ts';
import {
  createJwksIdTokenVerifier,
  resetJwksCacheForTests,
  type JwksKeyEntry,
} from '../server/auth/jwksVerifier.ts';
import {
  createOidcAuthProvider,
  resetOidcDiscoveryCacheForTests,
} from '../server/auth/OidcAuthProvider.ts';
import {
  resetAuthProviderCacheForTests,
  resolveAuthProvider,
} from '../server/auth/resolveAuthProvider.ts';

function signEd25519Jwt(
  privateKey: KeyObject,
  header: Record<string, unknown>,
  payload: Record<string, unknown>,
): string {
  const h = Buffer.from(JSON.stringify(header), 'utf8').toString('base64url');
  const p = Buffer.from(JSON.stringify(payload), 'utf8').toString('base64url');
  const sig = cryptoSign(null, Buffer.from(`${h}.${p}`, 'utf8'), privateKey).toString('base64url');
  return `${h}.${p}.${sig}`;
}

test('P1-08: ShareRateLimiter splits visitor, token, unlock, and process caps with explicit LRU refresh', () => {
  let now = 1_700_000_000_000;
  const rl = new ShareRateLimiter({
    windowMs: 60_000,
    visitorMaxRequests: 2,
    tokenMaxRequests: 3,
    visitorMaxUnlocks: 1,
    tokenMaxUnlocks: 2,
    processMaxRequests: 5,
    processMaxUnlocks: 3,
    maxVisitorBuckets: 8,
    maxTokenBuckets: 8,
    nowFn: () => now,
  });

  // Visitor A consumes 2 general requests -> 3rd blocked by visitor cap
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vA', tokenKey: 't1', isUnlock: false }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vA', tokenKey: 't1', isUnlock: false }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vA', tokenKey: 't1', isUnlock: false }), {
    ok: false,
    scope: 'visitor',
  });

  // Visitor B on same token t1 gets 1 request (reaches tokenMaxRequests = 3), Visitor C blocked by token cap!
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vB', tokenKey: 't1', isUnlock: false }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vC', tokenKey: 't1', isUnlock: false }), {
    ok: false,
    scope: 'token',
  });

  // Unlock quota is isolated from general quota
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vA', tokenKey: 't1', isUnlock: true }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vA', tokenKey: 't1', isUnlock: true }), {
    ok: false,
    scope: 'visitor',
  });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vB', tokenKey: 't1', isUnlock: true }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vC', tokenKey: 't1', isUnlock: true }), {
    ok: false,
    scope: 'token',
  });

  // Process-wide hard cap stops random-token sprays
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vX', tokenKey: 't2', isUnlock: false }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vY', tokenKey: 't3', isUnlock: false }), { ok: true });
  assert.deepEqual(rl.checkAndConsume({ actorKey: 'vZ', tokenKey: 't4', isUnlock: false }), {
    ok: false,
    scope: 'process',
  });

  // Hard map-size cap + explicit LRU refresh preserves hot key
  now += 61_000;
  const lruRl = new ShareRateLimiter({
    windowMs: 60_000,
    visitorMaxRequests: 10,
    tokenMaxRequests: 100,
    processMaxRequests: 100,
    maxVisitorBuckets: 8,
    maxTokenBuckets: 8,
    nowFn: () => now,
  });
  for (let i = 0; i < 8; i += 1) {
    assert.equal(lruRl.checkAndConsume({ actorKey: `u${i}`, tokenKey: 'tok', isUnlock: false }).ok, true);
  }
  // Touch u0 so it becomes MRU, while u1 is now LRU
  assert.equal(lruRl.checkAndConsume({ actorKey: 'u0', tokenKey: 'tok', isUnlock: false }).ok, true);
  // Insert u8 -> evicts u1 (LRU), preserves u0 (MRU), and keeps bucket count <= 8
  assert.equal(lruRl.checkAndConsume({ actorKey: 'u8', tokenKey: 'tok', isUnlock: false }).ok, true);
  assert.equal(lruRl.stats().visitorGeneralBuckets, 8);
  assert.equal(lruRl.hasVisitorKey('u0', 'tok'), true);
  assert.equal(lruRl.hasVisitorKey('u1', 'tok'), false);
});

test('P1-09: Shared bounded streaming body reader enforces chunked limits without Content-Length and covers all BFF write routes', async () => {
  // Chunked stream WITHOUT Content-Length exceeding maxBytes must cancel stream and return 413
  let cancelled = false;
  let pulledChunks = 0;
  const oversizedStream = new ReadableStream<Uint8Array>({
    pull(controller) {
      pulledChunks += 1;
      controller.enqueue(new Uint8Array(6000).fill(97)); // 'a' * 6000 per chunk
    },
    cancel() {
      cancelled = true;
    },
  });
  const reqOver = new Request('http://localhost/api/auth/login', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: oversizedStream,
    // @ts-expect-error duplex required by undici Request for ReadableStream bodies
    duplex: 'half',
  });
  const resOver = await readBoundedRequestText(reqOver, 16 * 1024);
  assert.equal(resOver.ok, false);
  if (!resOver.ok) {
    assert.equal(resOver.status, 413);
    assert.equal(resOver.error, 'request-body-too-large');
  }
  assert.equal(cancelled, true);
  assert.ok(pulledChunks <= 4, `expected early abort, pulled ${pulledChunks} chunks`);

  // Exact limit succeeds, limit + 1 fails
  const exactPayload = JSON.stringify({ k: 'x'.repeat(100) });
  const exactLen = Buffer.byteLength(exactPayload, 'utf8');
  const reqOk = new Request('http://localhost/api/platform/tenants', {
    method: 'DELETE',
    body: exactPayload,
  });
  const okJson = await readBoundedRequestJson<{ k: string }>(reqOk, exactLen);
  assert.equal(okJson.ok, true);
  if (okJson.ok) {
    assert.equal(okJson.data?.k.length, 100);
  }
  const reqTooBig = new Request('http://localhost/api/platform/tenants', {
    method: 'DELETE',
    body: exactPayload + ' ',
  });
  const bigJson = await readBoundedRequestJson(reqTooBig, exactLen);
  assert.equal(bigJson.ok, false);
  if (!bigJson.ok) assert.equal(bigJson.status, 413);

  // Verify ALL BFF write routes import shared boundedBody reader and login caps at 16 KiB
  const webRoot = resolve(import.meta.dirname, '..');
  const loginSrc = readFileSync(resolve(webRoot, 'server/api/auth/login/route.ts'), 'utf8');
  assert.ok(loginSrc.includes("from '@/server/http/boundedBody'"));
  assert.ok(loginSrc.includes('16 * 1024'));
  assert.ok(!loginSrc.includes('request.json()'));

  for (const rel of [
    'server/api/platform/[...path]/route.ts',
    'server/api/stream/[...path]/route.ts',
    'server/api/tenant/[...path]/route.ts',
    'server/api/share/[token]/[[...path]]/route.ts',
  ]) {
    const src = readFileSync(resolve(webRoot, rel), 'utf8');
    assert.ok(src.includes("from '@/server/http/boundedBody'"), `${rel} must use shared boundedBody reader`);
    assert.ok(!src.includes('request.text()'), `${rel} must not use unbounded request.text()`);
  }
});

test('P1-13 BFF: share param allowlist rejects thumb+text ambiguity and missing signing secret fails closed with 500', () => {
  // 1. Reject thumb=1&format=text ambiguity fail-closed with 400
  assert.deepEqual(parseSafeSharePageQuery(new URLSearchParams('thumb=1&format=text')), {
    ok: false,
    status: 400,
    error: 'preview-page-variant-ambiguous',
  });
  // 2. Reject unknown format param with 400
  assert.deepEqual(parseSafeSharePageQuery(new URLSearchParams('format=xml')), {
    ok: false,
    status: 400,
    error: 'preview-page-format-invalid',
  });
  // 3. Allow safe format=text and strip extra unallowed params
  assert.deepEqual(parseSafeSharePageQuery(new URLSearchParams('format=text&injected=1')), {
    ok: true,
    queryString: '?format=text',
  });
  assert.deepEqual(parseSafeSharePageQuery(new URLSearchParams('thumb=1&extra=bad')), {
    ok: true,
    queryString: '?thumb=1',
  });
  assert.equal(parseSafeShareContentQuery(new URLSearchParams('download=1&evil=1')), '?download=1');
  assert.equal(parseSafeShareContentQuery(new URLSearchParams('download=2')), '');
  assert.deepEqual(parseSafeShareTextWindowQuery(new URLSearchParams('mode=bad&offset=-5&limit=abc')), {
    mode: 'window',
    offset: '0',
    limit: '65536',
  });
  // 4. Missing unlock signing secret returns null and route fails closed with 500
  assert.equal(resolveShareUnlockSecret({}), null);
  assert.equal(resolveShareUnlockSecret({ STUDIO_SESSION_SECRET: 'too-short' }), null);
  assert.ok(resolveShareUnlockSecret({ STUDIO_SESSION_SECRET: 'strong-secret-0123456789' }) instanceof Buffer);

  const webRoot = resolve(import.meta.dirname, '..');
  const shareRouteSrc = readFileSync(resolve(webRoot, 'server/api/share/[token]/[[...path]]/route.ts'), 'utf8');
  assert.ok(shareRouteSrc.includes("share-unlock-signing-secret-missing'), 500") || shareRouteSrc.includes("{ error: 'share-unlock-signing-secret-missing' }, 500"));
});

test('P1-15 frontend: DynamicWatermarkOverlay persists repairs in useRef(0) with per-record cap check', () => {
  const webRoot = resolve(import.meta.dirname, '..');
  const src = readFileSync(resolve(webRoot, 'components/preview/DynamicWatermarkOverlay.tsx'), 'utf8');
  assert.ok(src.includes('const repairsRef = useRef(0);'), 'repairs must live in component-level useRef(0)');
  assert.ok(!src.includes('let repairs = 0;'), 'local let repairs = 0 inside useEffect must be removed');
  assert.ok(src.includes('if (repairsRef.current >= MAX_REPAIRS)'), 'must enforce MAX_REPAIRS per record');
  assert.ok(src.includes('obs.disconnect()'), 'must disconnect MutationObserver once cap is reached');
});

test('P1-23: OIDC & JWKS process-level (issuer, jwksUri) singleton, single-flight, per-issuer cooldown, selective kid negative cache, timeouts, and callback budget', async () => {
  resetJwksCacheForTests();
  resetOidcDiscoveryCacheForTests();
  resetAuthProviderCacheForTests();

  const kp1 = generateKeyPairSync('ed25519');
  const kp2 = generateKeyPairSync('ed25519');
  const jwk1 = { ...(kp1.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'kid-1', use: 'sig', alg: 'EdDSA' };
  const jwk2 = { ...(kp2.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'kid-2', use: 'sig', alg: 'EdDSA' };

  const origFetch = globalThis.fetch;
  let nowMs = 1_700_000_000_000;
  let nowSec = Math.floor(nowMs / 1000);
  const fetchLog: Array<{ url: string; hasSignal: boolean }> = [];
  let jwksMode: 'ok1' | 'ok12' | 'error500' | 'hang' = 'ok1';

  globalThis.fetch = (async (input: string | URL | Request, init?: RequestInit): Promise<Response> => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
    fetchLog.push({ url, hasSignal: Boolean(init?.signal) });
    if (url.endsWith('/jwks') || url.endsWith('/jwks-b')) {
      if (jwksMode === 'hang') {
        return new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => {
            const e = new Error('aborted');
            e.name = 'TimeoutError';
            reject(e);
          });
        });
      }
      if (jwksMode === 'error500') {
        return new Response('boom', { status: 500 });
      }
      const keys = jwksMode === 'ok12' ? [jwk1, jwk2] : [jwk1];
      // Slight delay so concurrent callers hit single-flight
      await new Promise((r) => setTimeout(r, 15));
      return Response.json({ keys });
    }
    if (url.endsWith('/.well-known/openid-configuration')) {
      const base = url.replace('/.well-known/openid-configuration', '');
      return Response.json({
        issuer: base,
        authorization_endpoint: `${base}/authorize`,
        token_endpoint: `${base}/token`,
        userinfo_endpoint: `${base}/userinfo`,
        jwks_uri: `${base}/jwks`,
      });
    }
    if (url.endsWith('/token')) {
      await new Promise((r) => setTimeout(r, 40));
      const realNowSec = Math.floor(Date.now() / 1000);
      const idToken = signEd25519Jwt(
        kp1.privateKey,
        { alg: 'EdDSA', typ: 'JWT', kid: 'kid-1' },
        { iss: 'https://idp-budget.example', aud: 'cid', sub: 'alice', tenant_id: 't1', nonce: 'n-1', exp: realNowSec + 300 },
      );
      return Response.json({ access_token: 'at-1', id_token: idToken });
    }
    if (url.endsWith('/userinfo')) {
      return new Promise<Response>((resolve, reject) => {
        const timer = setTimeout(() => {
          resolve(Response.json({ sub: 'alice', tenant_id: 't1', name: 'Alice' }));
        }, 300);
        init?.signal?.addEventListener('abort', () => {
          clearTimeout(timer);
          const e = new Error('aborted');
          e.name = 'TimeoutError';
          reject(e);
        });
      });
    }
    return new Response('not found', { status: 404 });
  }) as typeof fetch;

  try {
    // 1. Single-flight + process-level (issuer, jwksUri) singleton cache across two verifier instances
    const vA1 = createJwksIdTokenVerifier('https://idp-a.example/jwks', 300_000, {
      issuer: 'https://idp-a.example',
      forceRefreshCooldownMs: 10_000,
      negativeKidTtlMs: 30_000,
      nowFn: () => nowMs,
    });
    const vA2 = createJwksIdTokenVerifier('https://idp-a.example/jwks', 300_000, {
      issuer: 'https://idp-a.example',
      forceRefreshCooldownMs: 10_000,
      negativeKidTtlMs: 30_000,
      nowFn: () => nowMs,
    });
    const tok1 = signEd25519Jwt(
      kp1.privateKey,
      { alg: 'EdDSA', typ: 'JWT', kid: 'kid-1' },
      { iss: 'https://idp-a.example', aud: 'cid', sub: 'u1', nonce: 'n1', exp: nowSec + 300 },
    );
    const ctxA = { issuer: 'https://idp-a.example', clientId: 'cid', expectedNonce: 'n1', nowSeconds: nowSec };
    await Promise.all([vA1(tok1, ctxA), vA2(tok1, ctxA), vA1(tok1, ctxA)]);
    assert.equal(fetchLog.length, 1, 'concurrent calls across instances must single-flight to 1 JWKS fetch');
    assert.equal(fetchLog[0].hasSignal, true, 'JWKS fetch must pass AbortSignal.timeout');

    // 2. Unknown kid on FAILED fetch (500) must NOT be negative-cached; once IdP recovers, kid-2 verifies!
    const tok2 = signEd25519Jwt(
      kp2.privateKey,
      { alg: 'EdDSA', typ: 'JWT', kid: 'kid-2' },
      { iss: 'https://idp-a.example', aud: 'cid', sub: 'u2', nonce: 'n2', exp: nowSec + 300 },
    );
    jwksMode = 'error500';
    await assert.rejects(() => vA1(tok2, { ...ctxA, expectedNonce: 'n2' }), /oidc-jwks-fetch-failed:500/);
    // IdP recovers with rotated kid-2 immediately -> MUST succeed because failed fetch did NOT negative-cache kid-2!
    jwksMode = 'ok12';
    const claims2 = await vA1(tok2, { ...ctxA, expectedNonce: 'n2' });
    assert.equal(claims2.sub, 'u2');

    // 3. Unknown kid on SUCCESSFUL fresh response IS negative-cached -> repeat skips network fetch!
    nowMs += 15_000; // past cooldown
    const tokUnknown = signEd25519Jwt(
      kp2.privateKey,
      { alg: 'EdDSA', typ: 'JWT', kid: 'kid-missing' },
      { iss: 'https://idp-a.example', aud: 'cid', sub: 'u3', nonce: 'n3', exp: nowSec + 300 },
    );
    const fetchesBeforeMissing = fetchLog.length;
    await assert.rejects(() => vA1(tokUnknown, { ...ctxA, expectedNonce: 'n3' }), /oidc-jwks-key-not-found/);
    assert.equal(fetchLog.length, fetchesBeforeMissing + 1);
    await assert.rejects(() => vA1(tokUnknown, { ...ctxA, expectedNonce: 'n3' }), /oidc-jwks-key-not-found/);
    assert.equal(fetchLog.length, fetchesBeforeMissing + 1, 'negative-cached kid must fail fast without refetch');

    // 4. Per-issuer cooldown isolation: Issuer A cooldown does NOT block Issuer B
    const vB = createJwksIdTokenVerifier('https://idp-b.example/jwks-b', 300_000, {
      issuer: 'https://idp-b.example',
      forceRefreshCooldownMs: 10_000,
      nowFn: () => nowMs,
    });
    const tokB = signEd25519Jwt(
      kp1.privateKey,
      { alg: 'EdDSA', typ: 'JWT', kid: 'kid-1' },
      { iss: 'https://idp-b.example', aud: 'cid', sub: 'ub', nonce: 'nb', exp: nowSec + 300 },
    );
    const claimsB = await vB(tokB, { issuer: 'https://idp-b.example', clientId: 'cid', expectedNonce: 'nb', nowSeconds: nowSec });
    assert.equal(claimsB.sub, 'ub');

    // 5. Hanging JWKS fetch aborts cleanly via AbortSignal.timeout
    resetJwksCacheForTests();
    jwksMode = 'hang';
    const vHang = createJwksIdTokenVerifier('https://idp-hang.example/jwks', 300_000, {
      issuer: 'https://idp-hang.example',
      fetchTimeoutMs: 60,
    });
    await assert.rejects(
      () => vHang(tok1, { issuer: 'https://idp-hang.example', clientId: 'cid', expectedNonce: 'n1', nowSeconds: nowSec }),
      /oidc-jwks-fetch-timeout/,
    );

    // 6. Callback total budget aborts slow multi-step callback cleanly with oidc-callback-timeout
    jwksMode = 'ok1';
    const budgetProvider = createOidcAuthProvider({
      issuerUrl: 'https://idp-budget.example',
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'https://app.example/cb',
      fetchTimeoutMs: 500,
      callbackBudgetMs: 90,
    });
    await assert.rejects(
      () => budgetProvider.handleOidcCallback!('code-1', 'n-1', 'verifier-1'),
      /oidc-callback-timeout/,
    );
    // All external fetches (discovery, token, jwks, userinfo) must have passed AbortSignal
    assert.ok(fetchLog.every((f) => f.hasSignal), 'every external OIDC fetch must attach an AbortSignal');

    // 7. resolveAuthProvider() caches process-level OIDC provider singleton for same config
    const prevEnv = {
      STUDIO_AUTH_MODE: process.env.STUDIO_AUTH_MODE,
      OIDC_ISSUER_URL: process.env.OIDC_ISSUER_URL,
      OIDC_CLIENT_ID: process.env.OIDC_CLIENT_ID,
      OIDC_CLIENT_SECRET: process.env.OIDC_CLIENT_SECRET,
      OIDC_REDIRECT_URI: process.env.OIDC_REDIRECT_URI,
    };
    process.env.STUDIO_AUTH_MODE = 'oidc';
    process.env.OIDC_ISSUER_URL = 'https://idp-singleton.example';
    process.env.OIDC_CLIENT_ID = 'cid-s';
    process.env.OIDC_CLIENT_SECRET = 'csec-s';
    process.env.OIDC_REDIRECT_URI = 'https://app.example/cb';
    try {
      const p1 = resolveAuthProvider();
      const p2 = resolveAuthProvider();
      assert.equal(p1, p2, 'resolveAuthProvider() must return process-level OIDC singleton');
    } finally {
      for (const [k, v] of Object.entries(prevEnv)) {
        if (v === undefined) delete process.env[k];
        else process.env[k] = v;
      }
      resetAuthProviderCacheForTests();
    }
  } finally {
    globalThis.fetch = origFetch;
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
  }
});

test('P1-23 regression: failed OIDC discovery and aborted JWKS caller produce zero unhandledRejection events', async () => {
  resetJwksCacheForTests();
  resetOidcDiscoveryCacheForTests();

  const unhandled: unknown[] = [];
  const onUnhandled = (reason: unknown) => {
    unhandled.push(reason);
  };
  process.on('unhandledRejection', onUnhandled);

  const origFetch = globalThis.fetch;
  let jwksFetches = 0;
  const kp = generateKeyPairSync('ed25519');
  const jwk = { ...(kp.publicKey.export({ format: 'jwk' }) as Record<string, unknown>), kid: 'k-sf', use: 'sig', alg: 'EdDSA' };

  globalThis.fetch = (async (input: string | URL | Request) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
    if (url.endsWith('/.well-known/openid-configuration')) {
      return new Response('unavailable', { status: 503 });
    }
    if (url.endsWith('/jwks-sf')) {
      jwksFetches += 1;
      await new Promise((r) => setTimeout(r, 60));
      return Response.json({ keys: [jwk] });
    }
    return new Response('not found', { status: 404 });
  }) as typeof fetch;

  try {
    // 1. Discovery failure (503) must reject caller cleanly with ZERO unhandledRejection events
    const failProvider = createOidcAuthProvider({
      issuerUrl: 'https://idp-down.example',
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'https://app.example/cb',
    });
    await assert.rejects(() => failProvider.getAuthorizationUrl!('s1', 'n1'), /oidc-discovery-failed:503/);
    await new Promise((r) => setTimeout(r, 30));
    assert.equal(unhandled.length, 0, 'failed discovery must never leak an unhandledRejection');

    // 2. Caller 1 aborting mid-flight must NOT clear single-flight for Caller 2
    const nowSec = Math.floor(Date.now() / 1000);
    const tok = signEd25519Jwt(
      kp.privateKey,
      { alg: 'EdDSA', typ: 'JWT', kid: 'k-sf' },
      { iss: 'https://idp-sf.example', aud: 'cid', sub: 'u-sf', nonce: 'n-sf', exp: nowSec + 300 },
    );
    const verify = createJwksIdTokenVerifier('https://idp-sf.example/jwks-sf', 60_000, {
      issuer: 'https://idp-sf.example',
      fetchTimeoutMs: 5_000,
    });
    const p1 = verify(tok, {
      issuer: 'https://idp-sf.example',
      clientId: 'cid',
      expectedNonce: 'n-sf',
      nowSeconds: nowSec,
      signal: AbortSignal.timeout(15),
    });
    const p2 = verify(tok, {
      issuer: 'https://idp-sf.example',
      clientId: 'cid',
      expectedNonce: 'n-sf',
      nowSeconds: nowSec,
    });
    await assert.rejects(() => p1);
    const claims = await p2;
    assert.equal(claims.sub, 'u-sf');
    assert.equal(jwksFetches, 1, 'single-flight JWKS fetch must remain shared even if first caller aborts');
    await new Promise((r) => setTimeout(r, 30));
    assert.equal(unhandled.length, 0, 'aborted JWKS caller must never leak an unhandledRejection');
  } finally {
    process.off('unhandledRejection', onUnhandled);
    globalThis.fetch = origFetch;
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
  }
});

test('P1-23 regression: callback budget vs per-step fetchTimeoutMs classification is deterministic across all OIDC steps', async () => {
  resetJwksCacheForTests();
  resetOidcDiscoveryCacheForTests();

  const unhandled: unknown[] = [];
  const onUnhandled = (reason: unknown) => {
    unhandled.push(reason);
  };
  process.on('unhandledRejection', onUnhandled);

  const kp = generateKeyPairSync('ed25519');
  const jwk = { ...(kp.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'k-race', use: 'sig', alg: 'EdDSA' };
  const origFetch = globalThis.fetch;

  type Step = 'discovery' | 'token' | 'jwks' | 'userinfo';
  let slowStep: Step | null = null;
  let tokenDelayMs = 0;

  const abortableDelay = (ms: number, signal?: AbortSignal): Promise<void> =>
    new Promise((resolve, reject) => {
      if (signal?.aborted) {
        const e = new Error('aborted');
        e.name = 'TimeoutError';
        reject(e);
        return;
      }
      const timer = setTimeout(() => {
        signal?.removeEventListener('abort', onAbort);
        resolve();
      }, ms);
      const onAbort = () => {
        clearTimeout(timer);
        const e = new Error('aborted');
        e.name = 'TimeoutError';
        reject(e);
      };
      signal?.addEventListener('abort', onAbort, { once: true });
    });

  globalThis.fetch = (async (input: string | URL | Request, init?: RequestInit): Promise<Response> => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
    const base = new URL(url).origin;
    if (url.endsWith('/.well-known/openid-configuration')) {
      if (slowStep === 'discovery') await abortableDelay(300, init?.signal ?? undefined);
      return Response.json({
        issuer: base,
        authorization_endpoint: `${base}/authorize`,
        token_endpoint: `${base}/token`,
        userinfo_endpoint: `${base}/userinfo`,
        jwks_uri: `${base}/jwks`,
      });
    }
    if (url.endsWith('/token')) {
      if (slowStep === 'token') {
        await abortableDelay(300, init?.signal ?? undefined);
      } else if (tokenDelayMs > 0) {
        await abortableDelay(tokenDelayMs, init?.signal ?? undefined);
      }
      const nowSec = Math.floor(Date.now() / 1000);
      const idToken = signEd25519Jwt(
        kp.privateKey,
        { alg: 'EdDSA', typ: 'JWT', kid: 'k-race' },
        { iss: base, aud: 'cid', sub: 'alice', tenant_id: 't1', nonce: 'n-race', exp: nowSec + 300 },
      );
      return Response.json({ access_token: 'at-race', id_token: idToken });
    }
    if (url.endsWith('/jwks')) {
      if (slowStep === 'jwks') await abortableDelay(300, init?.signal ?? undefined);
      return Response.json({ keys: [jwk] });
    }
    if (url.endsWith('/userinfo')) {
      if (slowStep === 'userinfo') await abortableDelay(300, init?.signal ?? undefined);
      return Response.json({ sub: 'alice', tenant_id: 't1', name: 'Alice' });
    }
    return new Response('not found', { status: 404 });
  }) as typeof fetch;

  let issuerSeq = 0;
  const nextProvider = (fetchTimeoutMs: number, callbackBudgetMs: number) => {
    issuerSeq += 1;
    return createOidcAuthProvider({
      issuerUrl: `https://idp-race-${issuerSeq}.example`,
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'https://app.example/cb',
      fetchTimeoutMs,
      callbackBudgetMs,
    });
  };

  try {
    // 1. Per-step fetchTimeoutMs expires well before callbackBudgetMs -> reports per-step error
    const perStepCases: Array<{ step: Step; expected: RegExp }> = [
      { step: 'discovery', expected: /^Error: oidc-discovery-timeout$/ },
      { step: 'token', expected: /^Error: oidc-token-exchange-timeout$/ },
      { step: 'jwks', expected: /^Error: oidc-jwks-fetch-timeout$/ },
      { step: 'userinfo', expected: /^Error: oidc-userinfo-timeout$/ },
    ];
    for (const c of perStepCases) {
      slowStep = c.step;
      tokenDelayMs = 0;
      const provider = nextProvider(55, 400);
      await assert.rejects(
        () => provider.handleOidcCallback!('code-1', 'n-race', 'ver-1'),
        (err: unknown) => {
          assert.match(String(err), c.expected);
          return true;
        },
      );
    }

    // 2. Total callbackBudgetMs expires before fetchTimeoutMs -> always reports oidc-callback-timeout
    for (const step of ['discovery', 'token', 'jwks', 'userinfo'] as Step[]) {
      slowStep = step;
      tokenDelayMs = 0;
      const provider = nextProvider(400, 60);
      await assert.rejects(
        () => provider.handleOidcCallback!('code-1', 'n-race', 'ver-1'),
        /^Error: oidc-callback-timeout$/,
      );
    }

    // 3. Multi-step partial consumption where fetchTimeoutMs < callbackBudgetMs overall,
    //    but remaining budget on userinfo is <= fetchTimeoutMs -> MUST report oidc-callback-timeout
    slowStep = 'userinfo';
    tokenDelayMs = 50;
    for (let i = 0; i < 5; i += 1) {
      const provider = nextProvider(80, 100);
      await assert.rejects(
        () => provider.handleOidcCallback!('code-1', 'n-race', 'ver-1'),
        /^Error: oidc-callback-timeout$/,
      );
    }

    // 4. Equal boundary (fetchTimeoutMs === callbackBudgetMs) after prior step consumes time -> oidc-callback-timeout
    slowStep = 'userinfo';
    tokenDelayMs = 20;
    const eqProvider = nextProvider(60, 60);
    await assert.rejects(
      () => eqProvider.handleOidcCallback!('code-1', 'n-race', 'ver-1'),
      /^Error: oidc-callback-timeout$/,
    );

    await new Promise((r) => setTimeout(r, 30));
    assert.equal(unhandled.length, 0, 'timed-out callbacks must never leak unhandledRejection');
  } finally {
    process.off('unhandledRejection', onUnhandled);
    globalThis.fetch = origFetch;
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
  }
});

test('P1-23 regression: real HTTP body-stall aborts, custom verifyIdToken, concurrent discovery, AbortSignal.any fallback, and non-finite timeouts', async () => {
  resetJwksCacheForTests();
  resetOidcDiscoveryCacheForTests();

  const unhandled: unknown[] = [];
  const onUnhandled = (reason: unknown) => {
    unhandled.push(reason);
  };
  process.on('unhandledRejection', onUnhandled);

  const kp = generateKeyPairSync('ed25519');
  const jwk = { ...(kp.publicKey.export({ format: 'jwk' }) as JwksKeyEntry), kid: 'k-http', use: 'sig', alg: 'EdDSA' };

  type Step = 'discovery' | 'token' | 'jwks' | 'userinfo';
  let stallStep: Step | null = null;
  let discoveryDelayMs = 0;
  const openSockets = new Set<Socket>();

  const server: Server = createServer((req, res) => {
    const addr = server.address();
    const port = typeof addr === 'object' && addr ? addr.port : 0;
    const base = `http://127.0.0.1:${port}`;
    const url = req.url || '/';

    if (url === '/.well-known/openid-configuration') {
      if (stallStep === 'discovery') {
        res.writeHead(200, { 'content-type': 'application/json' });
        res.write('{"issuer":');
        return;
      }
      const sendDiscovery = () => {
        if (res.writableEnded || res.destroyed) return;
        res.writeHead(200, { 'content-type': 'application/json' });
        res.end(
          JSON.stringify({
            issuer: base,
            authorization_endpoint: `${base}/authorize`,
            token_endpoint: `${base}/token`,
            userinfo_endpoint: `${base}/userinfo`,
            jwks_uri: `${base}/jwks`,
          }),
        );
      };
      if (discoveryDelayMs > 0) {
        const t = setTimeout(sendDiscovery, discoveryDelayMs);
        req.on('close', () => clearTimeout(t));
      } else {
        sendDiscovery();
      }
      return;
    }

    if (url === '/token') {
      if (stallStep === 'token') {
        res.writeHead(200, { 'content-type': 'application/json' });
        res.write('{"access_token":');
        return;
      }
      const nowSec = Math.floor(Date.now() / 1000);
      const idToken = signEd25519Jwt(
        kp.privateKey,
        { alg: 'EdDSA', typ: 'JWT', kid: 'k-http' },
        { iss: base, aud: 'cid', sub: 'alice', tenant_id: 't1', nonce: 'n-http', exp: nowSec + 300 },
      );
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ access_token: 'at-http', id_token: idToken }));
      return;
    }

    if (url === '/jwks') {
      if (stallStep === 'jwks') {
        res.writeHead(200, { 'content-type': 'application/json' });
        res.write('{"keys":[');
        return;
      }
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ keys: [jwk] }));
      return;
    }

    if (url === '/userinfo') {
      if (stallStep === 'userinfo') {
        res.writeHead(200, { 'content-type': 'application/json' });
        res.write('{"sub":');
        return;
      }
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ sub: 'alice', tenant_id: 't1', name: 'Alice' }));
      return;
    }

    res.writeHead(404);
    res.end();
  });

  server.on('connection', (socket) => {
    openSockets.add(socket);
    socket.on('close', () => openSockets.delete(socket));
  });

  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  const addr = server.address();
  const port = typeof addr === 'object' && addr ? addr.port : 0;
  const base = `http://127.0.0.1:${port}`;

  try {
    // 1. Real HTTP 200 OK + stalled JSON body across all 4 OIDC steps (per-step vs total budget)
    const cases: Array<{ step: Step; perStepError: RegExp }> = [
      { step: 'discovery', perStepError: /^Error: oidc-discovery-timeout$/ },
      { step: 'token', perStepError: /^Error: oidc-token-exchange-timeout$/ },
      { step: 'jwks', perStepError: /^Error: oidc-jwks-fetch-timeout$/ },
      { step: 'userinfo', perStepError: /^Error: oidc-userinfo-timeout$/ },
    ];

    for (const c of cases) {
      stallStep = c.step;
      resetJwksCacheForTests();
      resetOidcDiscoveryCacheForTests();
      const perStepProvider = createOidcAuthProvider({
        issuerUrl: base,
        clientId: 'cid',
        clientSecret: 'csec',
        redirectUri: 'http://127.0.0.1/cb',
        fetchTimeoutMs: 70,
        callbackBudgetMs: 400,
      });
      await assert.rejects(
        () => perStepProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1'),
        c.perStepError,
      );

      resetJwksCacheForTests();
      resetOidcDiscoveryCacheForTests();
      const budgetProvider = createOidcAuthProvider({
        issuerUrl: base,
        clientId: 'cid',
        clientSecret: 'csec',
        redirectUri: 'http://127.0.0.1/cb',
        fetchTimeoutMs: 400,
        callbackBudgetMs: 70,
      });
      await assert.rejects(
        () => budgetProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1'),
        /^Error: oidc-callback-timeout$/,
      );
    }

    // 2. Custom verifyIdToken callback ignoring ctx.signal still aborts cleanly with oidc-callback-timeout
    stallStep = null;
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
    const customVerifyProvider = createOidcAuthProvider({
      issuerUrl: base,
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'http://127.0.0.1/cb',
      fetchTimeoutMs: 400,
      callbackBudgetMs: 65,
      verifyIdToken: async () => {
        await new Promise((r) => setTimeout(r, 200));
        return { sub: 'alice', tenant_id: 't1', nonce: 'n-http' };
      },
    });
    await assert.rejects(
      () => customVerifyProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1'),
      /^Error: oidc-callback-timeout$/,
    );

    // 3. Concurrent callers sharing in-flight discover(): short-budget caller aborts, long-budget caller succeeds
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
    stallStep = null;
    discoveryDelayMs = 120;
    const shortBudgetProvider = createOidcAuthProvider({
      issuerUrl: base,
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'http://127.0.0.1/cb',
      fetchTimeoutMs: 400,
      callbackBudgetMs: 60,
    });
    const longBudgetProvider = createOidcAuthProvider({
      issuerUrl: base,
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'http://127.0.0.1/cb',
      fetchTimeoutMs: 400,
      callbackBudgetMs: 600,
    });
    const [shortRes, longRes] = await Promise.allSettled([
      shortBudgetProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1'),
      longBudgetProvider.handleOidcCallback!('code-2', 'n-http', 'ver-2'),
    ]);
    assert.equal(shortRes.status, 'rejected');
    if (shortRes.status === 'rejected') {
      assert.match(String(shortRes.reason), /^Error: oidc-callback-timeout$/);
    }
    assert.equal(longRes.status, 'fulfilled');
    if (longRes.status === 'fulfilled') {
      assert.equal(longRes.value.principalId, 'alice');
      assert.equal(longRes.value.tenantId, 't1');
    }
    discoveryDelayMs = 0;

    // 4. Non-AbortSignal.any fallback path preserves per-step vs callback-budget classification
    const origAny = AbortSignal.any;
    Object.defineProperty(AbortSignal, 'any', {
      value: undefined,
      configurable: true,
      writable: true,
    });
    try {
      stallStep = 'userinfo';
      const noAnyStepProvider = createOidcAuthProvider({
        issuerUrl: base,
        clientId: 'cid',
        clientSecret: 'csec',
        redirectUri: 'http://127.0.0.1/cb',
        fetchTimeoutMs: 70,
        callbackBudgetMs: 400,
      });
      await assert.rejects(
        () => noAnyStepProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1'),
        /^Error: oidc-userinfo-timeout$/,
      );

      const noAnyBudgetProvider = createOidcAuthProvider({
        issuerUrl: base,
        clientId: 'cid',
        clientSecret: 'csec',
        redirectUri: 'http://127.0.0.1/cb',
        fetchTimeoutMs: 400,
        callbackBudgetMs: 70,
      });
      await assert.rejects(
        () => noAnyBudgetProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1'),
        /^Error: oidc-callback-timeout$/,
      );
    } finally {
      Object.defineProperty(AbortSignal, 'any', {
        value: origAny,
        configurable: true,
        writable: true,
      });
    }

    // 5. Non-finite timeout options (NaN / Infinity) sanitize safely to defaults instead of throwing RangeError
    stallStep = null;
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
    const nanProvider = createOidcAuthProvider({
      issuerUrl: base,
      clientId: 'cid',
      clientSecret: 'csec',
      redirectUri: 'http://127.0.0.1/cb',
      fetchTimeoutMs: Number.NaN,
      callbackBudgetMs: Number.POSITIVE_INFINITY,
      discoveryTtlMs: Number.NaN,
    });
    const verified = await nanProvider.handleOidcCallback!('code-1', 'n-http', 'ver-1');
    assert.equal(verified.principalId, 'alice');
    assert.equal(verified.tenantId, 't1');

    await new Promise((r) => setTimeout(r, 220));
    assert.equal(unhandled.length, 0, 'real-HTTP and fallback timeout paths must never leak unhandledRejection');
  } finally {
    process.off('unhandledRejection', onUnhandled);
    for (const s of openSockets) s.destroy();
    await new Promise<void>((resolve) => server.close(() => resolve()));
    resetJwksCacheForTests();
    resetOidcDiscoveryCacheForTests();
  }
});
