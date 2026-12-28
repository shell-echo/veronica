import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import {
  evaluateSaveCallback,
  shouldResetDraftOnDescriptorChange,
} from '../lib/preview/draftState.ts';
import { buildSafeCsvContent, neutralizeCsvValue } from '../lib/preview/csvExport.ts';
import { PageResourceCache } from '../lib/preview/pageResourceCache.ts';
import { verifyCollaboraPostMessageEvent } from '../lib/preview/collaboraPostMessage.ts';
import { buildStudioCspReportOnly } from '../lib/security/csp.ts';
import { parsePublicShareView } from '../lib/preview/shareContract.ts';
import { PreviewContractValidationError } from '../lib/preview/contract.ts';
import { apiJson, consumeSseStream } from '../lib/studioApi.ts';
import { FrameCaptureCoordinator } from '../lib/workspace/frameCaptureCoordinator.ts';
import {
  clearRevokedSessionsForTest,
  createSignedSessionToken,
  evaluateSessionPolicyEviction,
  getRevokedSessionCountForTest,
  isSessionRevoked,
  revokeSession,
  verifySameOrigin,
  verifySignedSessionToken,
} from '../server/auth/session.ts';
import {
  areCrossSiteHosts,
  matchesAllowedParentSite,
  parseHostAndPort,
  registrableSiteKey,
} from '../scripts/siteNormalization.ts';
import { previewServer } from '../scripts/preview-server.ts';

const TEST_SESSION_KEY = createHmac('sha256', Buffer.from('wave4-test-key', 'utf8'))
  .update('session-secret-0123456789')
  .digest();

test('P1-16: PreviewHost draft/save state protects in-flight edits and keeps save_as_copy baseline isolated', () => {
  const baseline = { sourceIdentity: 'file:A', versionToken: 'v1' };

  // 1. Clean in_place_overwrite with no concurrent edits exits edit mode and advances baseline
  const cleanSave = evaluateSaveCallback({
    currentFileGen: 1,
    capturedFileGen: 1,
    currentSaveSeq: 1,
    capturedSaveSeq: 1,
    currentSourceIdentity: 'file:A',
    capturedSourceIdentity: 'file:A',
    currentDraftRevision: 3,
    capturedDraftRevision: 3,
    saveMode: 'in_place_overwrite',
    currentBaseline: baseline,
    returnedVersionToken: 'v2',
  });
  assert.equal(cleanSave.stale, false);
  assert.equal(cleanSave.draftMovedDuringSave, false);
  assert.equal(cleanSave.shouldExitEditMode, true);
  assert.deepEqual(cleanSave.nextBaseline, { sourceIdentity: 'file:A', versionToken: 'v2' });

  // 2. User typed while save was in flight: preserve edit mode & draft, still advance baseline
  const editedDuringSave = evaluateSaveCallback({
    currentFileGen: 1,
    capturedFileGen: 1,
    currentSaveSeq: 2,
    capturedSaveSeq: 2,
    currentSourceIdentity: 'file:A',
    capturedSourceIdentity: 'file:A',
    currentDraftRevision: 5,
    capturedDraftRevision: 3,
    saveMode: 'in_place_overwrite',
    currentBaseline: baseline,
    returnedVersionToken: 'v2',
  });
  assert.equal(editedDuringSave.stale, false);
  assert.equal(editedDuringSave.draftMovedDuringSave, true);
  assert.equal(editedDuringSave.shouldExitEditMode, false);
  assert.deepEqual(editedDuringSave.nextBaseline, { sourceIdentity: 'file:A', versionToken: 'v2' });

  // 3. save_as_copy MUST NOT advance original file's confirmed version baseline
  const copySave = evaluateSaveCallback({
    currentFileGen: 1,
    capturedFileGen: 1,
    currentSaveSeq: 3,
    capturedSaveSeq: 3,
    currentSourceIdentity: 'file:A',
    capturedSourceIdentity: 'file:A',
    currentDraftRevision: 5,
    capturedDraftRevision: 5,
    saveMode: 'save_as_copy',
    currentBaseline: baseline,
    returnedVersionToken: 'copy_v99',
  });
  assert.equal(copySave.stale, false);
  assert.deepEqual(copySave.nextBaseline, baseline);

  // 4. Stale file generation or superseded save seq is discarded
  const staleFile = evaluateSaveCallback({
    currentFileGen: 2,
    capturedFileGen: 1,
    currentSaveSeq: 4,
    capturedSaveSeq: 4,
    currentSourceIdentity: 'file:B',
    capturedSourceIdentity: 'file:A',
    currentDraftRevision: 1,
    capturedDraftRevision: 1,
    saveMode: 'in_place_overwrite',
    currentBaseline: { sourceIdentity: 'file:B', versionToken: 'b1' },
    returnedVersionToken: 'a2',
  });
  assert.equal(staleFile.stale, true);
  assert.deepEqual(staleFile.nextBaseline, { sourceIdentity: 'file:B', versionToken: 'b1' });

  // 5. Descriptor reset effect protects unsaved edits or in-flight saves on same file, resets on switch
  assert.equal(
    shouldResetDraftOnDescriptorChange({
      sourceChanged: false,
      editing: true,
      hasSameSourceConflict: false,
      currentDraftRevision: 4,
      lastSyncedDraftRevision: 2,
      saveInFlight: false,
    }),
    false,
  );
  assert.equal(
    shouldResetDraftOnDescriptorChange({
      sourceChanged: false,
      editing: false,
      hasSameSourceConflict: false,
      currentDraftRevision: 2,
      lastSyncedDraftRevision: 2,
      saveInFlight: true,
    }),
    false,
  );
  assert.equal(
    shouldResetDraftOnDescriptorChange({
      sourceChanged: true,
      editing: true,
      hasSameSourceConflict: true,
      currentDraftRevision: 4,
      lastSyncedDraftRevision: 2,
      saveInFlight: true,
    }),
    true,
  );
});

test('P1-17: apiJson returns unified structured errors for network, abort, empty 204, and malformed JSON', async () => {
  const origFetch = globalThis.fetch;
  try {
    // 1. Pre-aborted signal returns structured abort
    const preAborted = new AbortController();
    preAborted.abort('cancelled');
    const abortedRes = await apiJson('/api/test', { signal: preAborted.signal });
    assert.equal(abortedRes.ok, false);
    assert.equal(abortedRes.error, 'aborted');
    assert.equal(abortedRes.errorKind, 'abort');

    // 2. Network throw does NOT reject promise; returns structured network error
    globalThis.fetch = (async () => {
      throw new TypeError('Failed to fetch');
    }) as typeof fetch;
    const netRes = await apiJson('/api/test');
    assert.equal(netRes.ok, false);
    assert.equal(netRes.status, 0);
    assert.equal(netRes.errorKind, 'network');
    assert.equal(netRes.error, 'Failed to fetch');

    // 3. Valid empty 204 response succeeds without error
    globalThis.fetch = (async () => new Response(null, { status: 204 })) as typeof fetch;
    const emptyRes = await apiJson('/api/test');
    assert.equal(emptyRes.ok, true);
    assert.equal(emptyRes.status, 204);
    assert.equal(emptyRes.error, undefined);

    // 4. Malformed JSON on HTTP 200 fails closed with errorKind='invalid-json'
    globalThis.fetch = (async () =>
      new Response('{not-valid-json', {
        status: 200,
        headers: { 'content-type': 'application/json' },
      })) as typeof fetch;
    const badJsonRes = await apiJson('/api/test');
    assert.equal(badJsonRes.ok, false);
    assert.equal(badJsonRes.status, 200);
    assert.equal(badJsonRes.error, 'invalid-json-response');
    assert.equal(badJsonRes.errorKind, 'invalid-json');

    // 5. HTTP 409 JSON error returns structured http error
    globalThis.fetch = (async () =>
      new Response(JSON.stringify({ error: 'version-conflict' }), {
        status: 409,
        headers: { 'content-type': 'application/json' },
      })) as typeof fetch;
    const httpErrRes = await apiJson('/api/test');
    assert.equal(httpErrRes.ok, false);
    assert.equal(httpErrRes.status, 409);
    assert.equal(httpErrRes.error, 'version-conflict');
    assert.equal(httpErrRes.errorKind, 'http');
  } finally {
    globalThis.fetch = origFetch;
  }
});

test('P1-17: consumeSseStream strictly awaits reader.cancel() before releaseLock(), bounds buffer, and flushes decoder tail', async () => {
  // 1. Verify cancel-before-releaseLock order + UTF-8 multi-byte split + trailing event without final \n\n
  const order: string[] = [];
  const emojiBytes = new TextEncoder().encode('event: delta\ndata: {"text":"你好🚀"}\n\nevent: done\ndata: {"ok":true}');
  // Split right inside a 4-byte UTF-8 sequence (🚀)
  const splitPoint = emojiBytes.length - 30;
  const chunks = [emojiBytes.slice(0, splitPoint), emojiBytes.slice(splitPoint)];
  let idx = 0;

  const fakeReader = {
    async read() {
      if (idx < chunks.length) {
        return { done: false, value: chunks[idx++] };
      }
      return { done: true, value: undefined };
    },
    async cancel() {
      await new Promise((r) => setTimeout(r, 5));
      order.push('cancel');
    },
    releaseLock() {
      order.push('releaseLock');
    },
  };
  const fakeResponse = {
    body: {
      getReader: () => fakeReader,
    },
  } as unknown as Response;

  const events: Array<{ event: string; json?: Record<string, unknown> }> = [];
  await consumeSseStream(fakeResponse, (ev) => events.push({ event: ev.event, json: ev.json }));
  assert.deepEqual(order, ['cancel', 'releaseLock']);
  assert.equal(events.length, 2);
  assert.deepEqual(events[0], { event: 'delta', json: { text: '你好🚀' } });
  assert.deepEqual(events[1], { event: 'done', json: { ok: true } });

  // 2. Oversized single event without delimiter triggers sse-event-buffer-exceeded AND still cancels before releaseLock
  const overflowOrder: string[] = [];
  let sentOverflow = false;
  const overflowReader = {
    async read() {
      if (!sentOverflow) {
        sentOverflow = true;
        return { done: false, value: new Uint8Array(2048).fill(97) };
      }
      return { done: true, value: undefined };
    },
    async cancel() {
      overflowOrder.push('cancel');
    },
    releaseLock() {
      overflowOrder.push('releaseLock');
    },
  };
  await assert.rejects(
    () =>
      consumeSseStream(
        { body: { getReader: () => overflowReader } } as unknown as Response,
        () => {},
        { maxEventBytes: 1024 },
      ),
    /sse-event-buffer-exceeded/,
  );
  assert.deepEqual(overflowOrder, ['cancel', 'releaseLock']);
});

test('P1-17: PageResourceCache deduplicates concurrent loads and revokes ObjectURLs on reset/dispose/eviction', async () => {
  const revoked: string[] = [];
  let urlCounter = 0;
  let loaderCalls = 0;

  const cache = new PageResourceCache({
    maxFullPages: 2,
    maxCompressedBytes: 1024 * 1024,
    maxDecodedPixels: 10_000_000,
    revokeUrl: (u) => revoked.push(u),
  });

  // 1. 5 concurrent requests for page 1 invoke loader ONLY once
  const pAll = await Promise.all(
    Array.from({ length: 5 }, () =>
      cache.loadSingleFlight(1, 1, async () => {
        loaderCalls += 1;
        await new Promise((r) => setTimeout(r, 15));
        return {
          content: { kind: 'image', url: `blob:page-${++urlCounter}`, naturalWidth: 100, naturalHeight: 100 },
          textLayer: null,
          compressedBytes: 100,
          decodedPixels: 10_000,
        };
      }),
    ),
  );
  assert.equal(loaderCalls, 1);
  assert.equal(urlCounter, 1);
  assert.ok(pAll.every((e) => e?.content.kind === 'image' && e.content.url === 'blob:page-1'));

  // 2. Post-dispose in-flight completion immediately revokes newly created ObjectURL (zero unmount leak)
  let releaseSlow!: () => void;
  const slowGate = new Promise<void>((resolve) => {
    releaseSlow = resolve;
  });
  const slowPromise = cache.loadSingleFlight(2, 2, async () => {
    await slowGate;
    return {
      content: { kind: 'image', url: `blob:page-${++urlCounter}`, naturalWidth: 100, naturalHeight: 100 },
      textLayer: null,
      compressedBytes: 100,
      decodedPixels: 10_000,
    };
  });

  cache.dispose();
  assert.deepEqual(revoked, ['blob:page-1']);
  releaseSlow();
  const lateResult = await slowPromise;
  assert.equal(lateResult, null);
  assert.deepEqual(revoked, ['blob:page-1', 'blob:page-2']);
  assert.equal(cache.size(), 0);
});

test('P1-17: FrameCaptureCoordinator binds (session, slot, surface, seq) with per-target concurrency cap', () => {
  const coord = new FrameCaptureCoordinator({ maxInflightPerTarget: 1, maxForceInflightPerTarget: 2 });
  const browserTarget = { session: 's1', slot: 'browser', surface: 'browser_page' as const };
  const desktopTarget = { session: 's1', slot: 'desktop', surface: 'desktop_display' as const };
  coord.setActiveTarget(browserTarget);

  // Normal concurrency cap=1 drops redundant concurrent poll
  const t1 = coord.tryBegin(browserTarget);
  assert.ok(t1);
  assert.equal(coord.tryBegin(browserTarget), null);

  // Forced capture allowed up to cap=2, 3rd dropped
  const t2 = coord.tryBegin(browserTarget, { force: true });
  assert.ok(t2);
  assert.equal(coord.tryBegin(browserTarget, { force: true }), null);

  // Out-of-order: if t2 commits first, older t1 cannot overwrite it
  assert.equal(coord.commit(t2), true);
  assert.equal(coord.commit(t1), false);
  coord.finish(t2);
  coord.finish(t1);
  assert.equal(coord.inflightCount(browserTarget), 0);

  // Switching surface invalidates in-flight ticket from previous surface
  const t3 = coord.tryBegin(browserTarget);
  assert.ok(t3);
  coord.setActiveTarget(desktopTarget);
  assert.equal(coord.isCurrent(t3), false);
  assert.equal(coord.commit(t3), false);
  coord.finish(t3);
});

test('P2-05: Collabora message verification checks source window, exact origin, and active session; CSP Report-Only is compatible', () => {
  const iframeWin = { id: 'wopi-iframe' };
  const otherWin = { id: 'other-iframe' };
  const payload = JSON.stringify({ MessageId: 'App_LoadingStatus', Values: { Status: 'Document_Loaded' } });

  // Valid event passes
  const ok = verifyCollaboraPostMessageEvent({
    event: { source: iframeWin, origin: 'https://collabora.example.com', data: payload },
    expectedSourceWindow: iframeWin,
    expectedOrigin: 'https://collabora.example.com',
    boundSessionId: 'voff_1',
    activeSessionId: 'voff_1',
  });
  assert.deepEqual(ok, { messageId: 'App_LoadingStatus', values: { Status: 'Document_Loaded' } });

  // Wrong source window rejected
  assert.equal(
    verifyCollaboraPostMessageEvent({
      event: { source: otherWin, origin: 'https://collabora.example.com', data: payload },
      expectedSourceWindow: iframeWin,
      expectedOrigin: 'https://collabora.example.com',
      boundSessionId: 'voff_1',
      activeSessionId: 'voff_1',
    }),
    null,
  );

  // Wrong origin or opaque 'null' origin rejected
  assert.equal(
    verifyCollaboraPostMessageEvent({
      event: { source: iframeWin, origin: 'https://evil.example.com', data: payload },
      expectedSourceWindow: iframeWin,
      expectedOrigin: 'https://collabora.example.com',
      boundSessionId: 'voff_1',
      activeSessionId: 'voff_1',
    }),
    null,
  );
  assert.equal(
    verifyCollaboraPostMessageEvent({
      event: { source: iframeWin, origin: 'null', data: payload },
      expectedSourceWindow: iframeWin,
      expectedOrigin: 'null',
      boundSessionId: 'voff_1',
      activeSessionId: 'voff_1',
    }),
    null,
  );

  // Stale session rejected
  assert.equal(
    verifyCollaboraPostMessageEvent({
      event: { source: iframeWin, origin: 'https://collabora.example.com', data: payload },
      expectedSourceWindow: iframeWin,
      expectedOrigin: 'https://collabora.example.com',
      boundSessionId: 'voff_1',
      activeSessionId: 'voff_2',
    }),
    null,
  );

  // CSP Report-Only directives
  const prodCsp = buildStudioCspReportOnly({ isDev: false });
  assert.ok(prodCsp.includes("script-src 'self' 'unsafe-inline' blob:"));
  assert.ok(!prodCsp.includes("'unsafe-eval'"));
  assert.ok(prodCsp.includes("form-action 'self' https: http:"));
  assert.ok(prodCsp.includes("frame-src 'self' https: http: blob: data:"));
  assert.ok(prodCsp.includes("object-src 'none'"));
  assert.ok(prodCsp.includes("frame-ancestors 'none'"));
});

test('P2-06: logout revocation keeps records until TTL without premature eviction, dual policyVersion eviction, and strict verifySameOrigin', () => {
  clearRevokedSessionsForTest();
  const now = 1_800_000_000;
  const { token, session } = createSignedSessionToken(
    {
      tenantId: 'acme',
      principalId: 'alice',
      displayName: 'Alice',
      email: 'alice@acme.local',
      provider: 'local-dev',
      policyVersion: 3,
      tenantPolicyVersion: 2,
      platformPolicyVersion: 1,
      ttlSeconds: 3600,
    },
    TEST_SESSION_KEY,
  );

  // Revoke target session + 2000 other sessions; target MUST NOT be prematurely LRU-evicted
  revokeSession(session.sessionId, now + 3600, now);
  for (let i = 0; i < 2000; i += 1) {
    revokeSession(`other_sid_${i}`, now + 3600, now);
  }
  assert.equal(getRevokedSessionCountForTest(), 2001);
  assert.equal(isSessionRevoked(session.sessionId, now + 100), true);
  assert.equal(
    verifySignedSessionToken(token, { secretOverride: TEST_SESSION_KEY, nowSeconds: now + 100 }),
    null,
  );
  // Once original TTL expires, record is cleanly purged
  assert.equal(isSessionRevoked(session.sessionId, now + 3601), false);
  clearRevokedSessionsForTest();

  // Dual tenant/platform policyVersion check
  const tenantRotatedRevoked = evaluateSessionPolicyEviction(
    session,
    { policy_version: 3, rbac_enabled: true, permissions: [] },
    { policy_version: 1, platform_rbac_configured: true, permissions: [] },
    { strictPolicyVersionLogout: false },
  );
  assert.equal(tenantRotatedRevoked.shouldEvict, true);
  assert.equal(tenantRotatedRevoked.reason, 'rbac-policy-rotated');

  const platformRotatedStrict = evaluateSessionPolicyEviction(
    session,
    { policy_version: 2, rbac_enabled: true, permissions: ['agent:run'] },
    { policy_version: 2, platform_rbac_configured: true, permissions: ['platform:read'] },
    { strictPolicyVersionLogout: true },
  );
  assert.equal(platformRotatedStrict.shouldEvict, true);

  const unchanged = evaluateSessionPolicyEviction(
    session,
    { policy_version: 2, rbac_enabled: true, permissions: ['agent:run'] },
    { policy_version: 1, platform_rbac_configured: true, permissions: ['platform:read'] },
    { strictPolicyVersionLogout: true },
  );
  assert.equal(unchanged.shouldEvict, false);

  // Strict verifySameOrigin: rejects missing Origin, null Origin, scheme mismatch, port mismatch
  assert.deepEqual(
    verifySameOrigin(new Request('https://studio.example.com/api/auth/logout', { method: 'POST' })),
    { ok: false, error: 'csrf-origin-missing' },
  );
  assert.deepEqual(
    verifySameOrigin(
      new Request('https://studio.example.com/api/auth/logout', {
        method: 'POST',
        headers: { origin: 'null', host: 'studio.example.com' },
      }),
    ),
    { ok: false, error: 'csrf-origin-null' },
  );
  assert.deepEqual(
    verifySameOrigin(
      new Request('https://studio.example.com/api/auth/logout', {
        method: 'POST',
        headers: { origin: 'http://studio.example.com', host: 'studio.example.com' },
      }),
    ),
    { ok: false, error: 'csrf-origin-mismatch' },
  );
  assert.deepEqual(
    verifySameOrigin(
      new Request('https://studio.example.com:8443/api/auth/logout', {
        method: 'POST',
        headers: { origin: 'https://studio.example.com:9443', host: 'studio.example.com:8443' },
      }),
    ),
    { ok: false, error: 'csrf-origin-mismatch' },
  );
  assert.deepEqual(
    verifySameOrigin(
      new Request('https://studio.example.com/api/auth/logout', {
        method: 'POST',
        headers: { origin: 'https://studio.example.com', host: 'studio.example.com:443' },
      }),
    ),
    { ok: true },
  );
});

test('P2-09 Web: shareContract requires strict booleans and CSV export neutralizes formulas/control chars while preserving negative numbers', () => {
  const baseShare = {
    schema_version: 1,
    share_id: 'shr_strict_1',
    title: 'Q1 Report',
    description: '',
    visibility: 'public_link',
    requires_passcode: false,
    unlocked: true,
    expires_at: 1999999999,
    allow_download: false,
    items: [
      {
        item_id: 'sitem_1',
        filename: 'a.csv',
        format: 'csv',
        byte_length: 10,
        allow_download: false,
        descriptor_url: '/api/share/vshr_tok/items/sitem_1/descriptor',
      },
    ],
    transcript: [{ index: 0, role: 'user', content: 'hi', truncated: false }],
  };

  assert.equal(parsePublicShareView(baseShare).allow_download, false);
  // String "false" MUST throw instead of coercing to true via Boolean("false")
  assert.throws(
    () => parsePublicShareView({ ...baseShare, allow_download: 'false' }),
    PreviewContractValidationError,
  );
  assert.throws(
    () => parsePublicShareView({ ...baseShare, requires_passcode: 0 }),
    PreviewContractValidationError,
  );
  assert.throws(
    () =>
      parsePublicShareView({
        ...baseShare,
        items: [{ ...baseShare.items[0], allow_download: 'false' }],
      }),
    PreviewContractValidationError,
  );
  assert.throws(
    () =>
      parsePublicShareView({
        ...baseShare,
        transcript: [{ index: 0, role: 'user', content: 'hi', truncated: 'false' }],
      }),
    PreviewContractValidationError,
  );

  // CSV formula & control-char neutralization (both headers and cells), preserving valid negative numbers
  assert.equal(neutralizeCsvValue('-42'), '-42');
  assert.equal(neutralizeCsvValue('-3.14159'), '-3.14159');
  assert.equal(neutralizeCsvValue('-0.5'), '-0.5');
  assert.equal(neutralizeCsvValue('=SUM(A1:A2)'), "'=SUM(A1:A2)");
  assert.equal(neutralizeCsvValue('+1+1'), "'+1+1");
  assert.equal(neutralizeCsvValue('-1+1'), "'-1+1");
  assert.equal(neutralizeCsvValue('@CMD'), "'@CMD");
  assert.equal(neutralizeCsvValue('\t=1+1'), "'\t=1+1");
  assert.equal(neutralizeCsvValue('\r-42'), "'\r-42");
  assert.equal(neutralizeCsvValue('  =HYPERLINK("http://x")'), "'  =HYPERLINK(\"http://x\")");

  const csv = buildSafeCsvContent(
    ['=Header', 'Delta', 'Notes'],
    [['+100', '-12.5', '\t=cmd']],
  );
  const lines = csv.split('\n');
  assert.equal(lines[0], "'=Header,Delta,Notes");
  assert.equal(lines[1], "'+100,-12.5,'\t=cmd");
});

test('P2-11: shared site normalization handles PSL, IDNA, IPv6, narrow-only allowedParentSite, and production expectedHost', () => {
  // Multi-label PSL: .co.uk, .com.cn, .github.io, .s3.amazonaws.com
  assert.equal(registrableSiteKey('studio.acme.co.uk'), 'acme.co.uk');
  assert.equal(registrableSiteKey('frame.usercontent.co.uk'), 'usercontent.co.uk');
  assert.equal(areCrossSiteHosts('studio.acme.co.uk', 'frame.usercontent.co.uk'), true);
  assert.equal(areCrossSiteHosts('studio.acme.co.uk', 'frame.acme.co.uk'), false);
  assert.equal(areCrossSiteHosts('a.company.com.cn', 'b.other.com.cn'), true);
  assert.equal(areCrossSiteHosts('org1.github.io', 'org2.github.io'), true);
  assert.equal(areCrossSiteHosts('bucket1.s3.amazonaws.com', 'bucket2.s3.amazonaws.com'), true);

  // IDNA / Punycode normalization
  assert.equal(areCrossSiteHosts('bücher.example.org', 'xn--bcher-kva.example.org'), false);
  assert.equal(areCrossSiteHosts('bücher.example.org', 'preview-other.example.net'), true);

  // IPv6 literal parsing without split(':') corruption
  const ipv6 = parseHostAndPort('[2001:0db8::1]:3101');
  assert.ok(ipv6);
  assert.equal(ipv6.hostname, '[2001:db8::1]');
  assert.equal(ipv6.port, '3101');
  assert.equal(ipv6.host, '[2001:db8::1]:3101');
  assert.equal(areCrossSiteHosts('[2001:db8::1]:3101', '[2001:db8::1]:3000'), false);
  assert.equal(areCrossSiteHosts('[2001:db8::1]:3101', '[2001:db8::2]:3000'), true);

  // Narrow-only PREVIEW_ALLOWED_PARENT_SITE
  assert.equal(matchesAllowedParentSite('studio.acme.co.uk', 'acme.co.uk'), true);
  assert.equal(matchesAllowedParentSite('studio.other.co.uk', 'acme.co.uk'), false);

  // previewServer enforces multi-label PSL, narrow-only allowedParentSite, and production expectedHost
  const prevNodeEnv = process.env.NODE_ENV;
  try {
    (process.env as Record<string, string | undefined>).NODE_ENV = 'production';
    assert.throws(
      () => previewServer('https://studio.acme.co.uk'),
      /preview-expected-host-required-in-production/,
    );

    // Narrow-only allowlist rejects unmatched parent site
    assert.throws(
      () =>
        previewServer('https://studio.other.co.uk', {
          expectedHost: 'frame.usercontent.co.uk:3101',
          allowedParentSite: 'acme.co.uk',
        }),
      /studio-origin-not-in-allowed-parent-site/,
    );

    // Same-site preview host is STILL rejected even with allowedParentSite
    assert.throws(
      () =>
        previewServer('https://studio.acme.co.uk', {
          expectedHost: 'frame.acme.co.uk:3101',
          allowedParentSite: 'acme.co.uk',
        }),
      /preview-host-must-be-cross-site-from-studio/,
    );

    // Distinct .co.uk cross-site succeeds cleanly
    const srv = previewServer('https://studio.acme.co.uk', {
      expectedHost: 'frame.usercontent.co.uk:3101',
      allowedParentSite: 'acme.co.uk',
    });
    srv.close();
  } finally {
    (process.env as Record<string, string | undefined>).NODE_ENV = prevNodeEnv;
  }
});

test('Wave 4 Part 1 review regressions: SSE single-chunk cap & abort unblock, FrameCapture hydration floor, CSP extraOrigins, legacy minPolicyVersion fail-closed, bare IPv6/PSL', async () => {
  // 1. Oversized single SSE event WITH terminating \n\n in one chunk MUST NOT bypass maxEventBytes
  const deliveredOversized: unknown[] = [];
  let sentSingleBig = false;
  const singleBigChunk = new TextEncoder().encode(`event: delta\ndata: {"x":"${'A'.repeat(2048)}"}\n\n`);
  const singleBigReader = {
    async read() {
      if (!sentSingleBig) {
        sentSingleBig = true;
        return { done: false, value: singleBigChunk };
      }
      return { done: true, value: undefined };
    },
    async cancel() {},
    releaseLock() {},
  };
  await assert.rejects(
    () =>
      consumeSseStream(
        { body: { getReader: () => singleBigReader } } as unknown as Response,
        (ev) => deliveredOversized.push(ev),
        { maxEventBytes: 1024 },
      ),
    /sse-event-buffer-exceeded/,
  );
  assert.equal(deliveredOversized.length, 0);

  // 2. External AbortSignal aborts a pending reader.read() immediately via reader.cancel()
  const ac = new AbortController();
  let resolvePendingRead!: (v: { done: true; value: undefined }) => void;
  let cancelCalled = 0;
  let released = false;
  const hangingReader = {
    read() {
      return new Promise<{ done: true; value: undefined }>((resolve) => {
        resolvePendingRead = resolve;
      });
    },
    async cancel() {
      cancelCalled += 1;
      resolvePendingRead?.({ done: true, value: undefined });
    },
    releaseLock() {
      released = true;
    },
  };
  const streamDone = consumeSseStream(
    { body: { getReader: () => hangingReader } } as unknown as Response,
    () => {},
    { signal: ac.signal },
  );
  setTimeout(() => ac.abort('switch-session'), 10);
  await streamDone;
  assert.ok(cancelCalled >= 1);
  assert.equal(released, true);

  // 3. FrameCaptureCoordinator: passive same-session slot/surface settle does NOT block initial hydration,
  //    while explicit user surface switch or committed live capture DOES block stale hydration
  const coord = new FrameCaptureCoordinator();
  coord.setActiveTarget({ session: 's1', slot: 'desktop', surface: 'desktop_display' });
  coord.invalidateAll();
  coord.setActiveTarget({ session: 's2', slot: '', surface: 'auto' });
  const seqBeforeLoad = coord.currentSeq();
  // Simulate stale render-sync effect firing before setScreenMode('timeline') flushes
  coord.setActiveTarget({ session: 's2', slot: 'desktop', surface: 'desktop_display' });
  coord.setActiveTarget({ session: 's2', slot: '', surface: 'auto' });
  assert.equal(coord.canApplyHydratedFrame('s2', seqBeforeLoad), true);
  // Explicit user switch to desktop blocks stale hydration
  coord.setActiveTarget({ session: 's2', slot: 'desktop', surface: 'desktop_display' }, { explicit: true });
  assert.equal(coord.canApplyHydratedFrame('s2', seqBeforeLoad), false);

  // 4. CSP Report-Only includes configured Office origin for ONLYOFFICE srcDoc inheritance and rejects injection
  const officeCsp = buildStudioCspReportOnly({
    isDev: false,
    extraOrigins: ['https://onlyoffice.example.com/path', 'javascript:alert(1)', 'https://bad;evil.com'],
  });
  assert.ok(officeCsp.includes("script-src 'self' 'unsafe-inline' blob: https://onlyoffice.example.com"));
  assert.ok(officeCsp.includes("style-src 'self' 'unsafe-inline' https://onlyoffice.example.com"));
  assert.ok(officeCsp.includes("img-src 'self' data: blob: https://onlyoffice.example.com"));
  assert.ok(!officeCsp.includes('javascript:'));
  assert.ok(!officeCsp.includes('evil.com'));

  // 5. Legacy session token without split tenantPolicyVersion/platformPolicyVersion fails closed under min checks
  const now = 1_800_000_000;
  const { token: legacyTok } = createSignedSessionToken(
    {
      tenantId: 'acme',
      principalId: 'bob',
      displayName: 'Bob',
      email: 'bob@acme.local',
      provider: 'local-dev',
      policyVersion: 1,
      ttlSeconds: 3600,
    },
    TEST_SESSION_KEY,
  );
  assert.equal(
    verifySignedSessionToken(legacyTok, {
      secretOverride: TEST_SESSION_KEY,
      nowSeconds: now + 10,
      minTenantPolicyVersion: 2,
    }),
    null,
  );
  assert.equal(
    verifySignedSessionToken(legacyTok, {
      secretOverride: TEST_SESSION_KEY,
      nowSeconds: now + 10,
      minPlatformPolicyVersion: 2,
    }),
    null,
  );

  // 6. Bare IPv6 literal & bare PSL hardening
  assert.equal(areCrossSiteHosts('preview.example.com', '::1'), true);
  assert.equal(areCrossSiteHosts('::1', '[::1]:3000'), false);
  assert.equal(matchesAllowedParentSite('evil.co.uk', 'co.uk'), false);
  assert.equal(matchesAllowedParentSite('evil.com', 'com'), false);
});
