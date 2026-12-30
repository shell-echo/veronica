import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  encodeQrMatrix,
  isPrivateOrLocalHandoffHost,
  renderQrSvgString,
  type QrMatrix,
} from '../lib/workspace/qrSvg.ts';
import {
  createScopedStudioMutationClients,
  projectActionForPlugin,
  projectDocumentForPlugin,
} from '../lib/workspace/studioPluginHost.ts';
import {
  HANDOFF_MEDIA_CAP_RE,
  HANDOFF_MEDIA_FILENAME_RE,
  HANDOFF_TOKEN_RE,
} from '../server/handoff/rateLimiter.ts';
import { veronicaTenantRequest } from '../server/veronica/client.ts';
import nextConfig from '../next.config.ts';

// ── Independent ISO/IEC 18004 Reference Tables & GF(256) RS Syndrome Verifier ─
// Zero imports of internal qrSvg helpers to prevent circular verification.

// ISO/IEC 18004 Annex C Table C.1 — Exact published 15-bit format strings for ECC Level M (00) + Masks 0..7
const ISO_PUBLISHED_FORMAT_STRINGS_M: readonly number[] = [
  0x5412, // mask 0
  0x5125, // mask 1
  0x5e7c, // mask 2
  0x5b4b, // mask 3
  0x45f9, // mask 4
  0x40ce, // mask 5
  0x4f97, // mask 6
  0x4aa0, // mask 7
];

// ISO/IEC 18004 Annex D Table D.1 — Exact published 18-bit BCH(18,6) version strings for V7..V10
const ISO_PUBLISHED_VERSION_STRINGS: Record<number, number> = {
  7: 0x07c94,
  8: 0x085bc,
  9: 0x09a99,
  10: 0x0a4d3,
};

const DEC_GF_EXP = new Uint8Array(512);
const DEC_GF_LOG = new Uint8Array(256);
(() => {
  let v = 1;
  for (let i = 0; i < 255; i++) {
    DEC_GF_EXP[i] = v;
    DEC_GF_LOG[v] = i;
    v = (v << 1) ^ (v & 0x80 ? 0x11d : 0);
  }
  for (let i = 255; i < 512; i++) DEC_GF_EXP[i] = DEC_GF_EXP[i - 255];
})();

function evalPolyGf(coeffs: Uint8Array, alphaPower: number): number {
  let acc = 0;
  for (let i = 0; i < coeffs.length; i++) {
    if (acc !== 0) {
      acc = DEC_GF_EXP[(DEC_GF_LOG[acc] + alphaPower) % 255];
    }
    acc ^= coeffs[i];
  }
  return acc;
}

const ISO_M_TABLE: Record<
  number,
  { totalCodewords: number; dataCodewords: number; ecPerBlock: number; g1: number; d1: number; g2: number; d2: number; align: number[] }
> = {
  1: { totalCodewords: 26, dataCodewords: 16, ecPerBlock: 10, g1: 1, d1: 16, g2: 0, d2: 0, align: [] },
  2: { totalCodewords: 44, dataCodewords: 28, ecPerBlock: 16, g1: 1, d1: 28, g2: 0, d2: 0, align: [6, 18] },
  3: { totalCodewords: 70, dataCodewords: 44, ecPerBlock: 26, g1: 1, d1: 44, g2: 0, d2: 0, align: [6, 22] },
  4: { totalCodewords: 100, dataCodewords: 64, ecPerBlock: 18, g1: 2, d1: 32, g2: 0, d2: 0, align: [6, 26] },
  5: { totalCodewords: 134, dataCodewords: 86, ecPerBlock: 24, g1: 2, d1: 43, g2: 0, d2: 0, align: [6, 30] },
  6: { totalCodewords: 172, dataCodewords: 108, ecPerBlock: 16, g1: 4, d1: 27, g2: 0, d2: 0, align: [6, 34] },
  7: { totalCodewords: 196, dataCodewords: 124, ecPerBlock: 18, g1: 4, d1: 31, g2: 0, d2: 0, align: [6, 22, 38] },
  8: { totalCodewords: 242, dataCodewords: 154, ecPerBlock: 22, g1: 2, d1: 38, g2: 2, d2: 39, align: [6, 24, 42] },
  9: { totalCodewords: 292, dataCodewords: 182, ecPerBlock: 22, g1: 3, d1: 36, g2: 2, d2: 37, align: [6, 26, 46] },
  10: { totalCodewords: 346, dataCodewords: 216, ecPerBlock: 26, g1: 4, d1: 43, g2: 1, d2: 44, align: [6, 28, 50] },
};

function independentlyVerifyAndDecodeQrM(qr: QrMatrix, expectedVersion: number): string {
  const n = qr.size;
  const version = (n - 17) / 4;
  assert.equal(version, expectedVersion, `Expected QR version ${expectedVersion}, got ${version}`);
  assert.equal(version, qr.version);
  const spec = ISO_M_TABLE[version];
  assert.ok(spec, `Unsupported QR version ${version}`);

  // 1. Verify dark module & timing patterns
  assert.equal(qr.modules[n - 8][8], true);
  for (let i = 8; i < n - 8; i++) {
    assert.equal(qr.modules[6][i], i % 2 === 0);
    assert.equal(qr.modules[i][6], i % 2 === 0);
  }

  // 2. Read BOTH copies of format info and match against ISO/IEC 18004 Annex C Table C.1
  const coords1: [number, number][] = [
    [8, 0], [8, 1], [8, 2], [8, 3], [8, 4], [8, 5], [8, 7], [8, 8],
    [7, 8], [5, 8], [4, 8], [3, 8], [2, 8], [1, 8], [0, 8],
  ];
  let fmt1 = 0;
  for (const [r, c] of coords1) fmt1 = (fmt1 << 1) | (qr.modules[r][c] ? 1 : 0);
  let fmt2 = 0;
  for (let i = 0; i < 7; i++) fmt2 = (fmt2 << 1) | (qr.modules[n - 1 - i][8] ? 1 : 0);
  for (let i = 0; i < 8; i++) fmt2 = (fmt2 << 1) | (qr.modules[8][n - 8 + i] ? 1 : 0);
  assert.equal(fmt1, fmt2);
  const mask = ISO_PUBLISHED_FORMAT_STRINGS_M.indexOf(fmt1);
  assert.notEqual(mask, -1, `Format bits 0x${fmt1.toString(16)} not in ISO Annex C Level-M table`);
  assert.equal(mask, qr.mask);

  // 3. For V7..V10, independently read BOTH 18-bit version info blocks and verify against Annex D Table D.1
  if (version >= 7) {
    let vTopRight = 0;
    let vBottomLeft = 0;
    for (let i = 17; i >= 0; i--) {
      const r = Math.floor(i / 3);
      const c = n - 11 + (i % 3);
      vTopRight = (vTopRight << 1) | (qr.modules[r][c] ? 1 : 0);
      vBottomLeft = (vBottomLeft << 1) | (qr.modules[c][r] ? 1 : 0);
    }
    assert.equal(vTopRight, ISO_PUBLISHED_VERSION_STRINGS[version]);
    assert.equal(vBottomLeft, ISO_PUBLISHED_VERSION_STRINGS[version]);
  }

  // 4. Reconstruct function-module mask independently from ISO geometry
  const isFunc = Array.from({ length: n }, () => Array<boolean>(n).fill(false));
  const markRect = (r0: number, c0: number, r1: number, c1: number) => {
    for (let r = Math.max(0, r0); r <= Math.min(n - 1, r1); r++) {
      for (let c = Math.max(0, c0); c <= Math.min(n - 1, c1); c++) isFunc[r][c] = true;
    }
  };
  markRect(0, 0, 8, 8);
  markRect(0, n - 8, 8, n - 1);
  markRect(n - 8, 0, n - 1, 8);
  for (let i = 0; i < n; i++) {
    isFunc[6][i] = true;
    isFunc[i][6] = true;
  }
  for (let i = 0; i < spec.align.length; i++) {
    for (let j = 0; j < spec.align.length; j++) {
      if ((i === 0 && j === 0) || (i === 0 && j === spec.align.length - 1) || (i === spec.align.length - 1 && j === 0)) continue;
      markRect(spec.align[i] - 2, spec.align[j] - 2, spec.align[i] + 2, spec.align[j] + 2);
    }
  }
  if (version >= 7) {
    markRect(0, n - 11, 5, n - 9);
    markRect(n - 11, 0, n - 9, 5);
  }

  const maskBit = (r: number, c: number): boolean => {
    switch (mask) {
      case 0: return (r + c) % 2 === 0;
      case 1: return r % 2 === 0;
      case 2: return c % 3 === 0;
      case 3: return (r + c) % 3 === 0;
      case 4: return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0;
      case 5: return ((r * c) % 2) + ((r * c) % 3) === 0;
      case 6: return (((r * c) % 2) + ((r * c) % 3)) % 2 === 0;
      case 7: return (((r + c) % 2) + ((r * c) % 3)) % 2 === 0;
      default: return false;
    }
  };

  const bits: number[] = [];
  let up = true;
  for (let col = n - 1; col >= 1; col -= 2) {
    if (col === 6) col = 5;
    for (let s = 0; s < n; s++) {
      const r = up ? n - 1 - s : s;
      for (let dc = 0; dc < 2; dc++) {
        const c = col - dc;
        if (isFunc[r][c]) continue;
        const raw = qr.modules[r][c];
        bits.push((maskBit(r, c) ? !raw : raw) ? 1 : 0);
      }
    }
    up = !up;
  }

  const codewords = new Uint8Array(spec.totalCodewords);
  for (let i = 0; i < spec.totalCodewords; i++) {
    let b = 0;
    for (let k = 0; k < 8; k++) b = (b << 1) | bits[i * 8 + k];
    codewords[i] = b;
  }

  // 5. De-interleave blocks & verify EVERY Reed-Solomon syndrome equals 0
  const totalBlocks = spec.g1 + spec.g2;
  const dataBlocks: Uint8Array[] = [];
  const ecBlocks: Uint8Array[] = [];
  for (let i = 0; i < spec.g1; i++) dataBlocks.push(new Uint8Array(spec.d1));
  for (let i = 0; i < spec.g2; i++) dataBlocks.push(new Uint8Array(spec.d2));
  for (let i = 0; i < totalBlocks; i++) ecBlocks.push(new Uint8Array(spec.ecPerBlock));

  let pos = 0;
  const maxD = Math.max(spec.d1, spec.d2);
  for (let col = 0; col < maxD; col++) {
    for (let b = 0; b < totalBlocks; b++) {
      if (col < dataBlocks[b].length) dataBlocks[b][col] = codewords[pos++];
    }
  }
  for (let col = 0; col < spec.ecPerBlock; col++) {
    for (let b = 0; b < totalBlocks; b++) {
      ecBlocks[b][col] = codewords[pos++];
    }
  }

  for (let b = 0; b < totalBlocks; b++) {
    const fullBlock = new Uint8Array(dataBlocks[b].length + ecBlocks[b].length);
    fullBlock.set(dataBlocks[b], 0);
    fullBlock.set(ecBlocks[b], dataBlocks[b].length);
    for (let root = 0; root < spec.ecPerBlock; root++) {
      assert.equal(evalPolyGf(fullBlock, root), 0, `RS syndrome failed for block ${b} root ${root}`);
    }
  }

  // 6. Parse ISO Byte-mode stream
  const dataStream = new Uint8Array(spec.dataCodewords);
  let off = 0;
  for (const blk of dataBlocks) {
    dataStream.set(blk, off);
    off += blk.length;
  }
  let bitCursor = 0;
  const readBits = (len: number) => {
    let val = 0;
    for (let i = 0; i < len; i++) {
      const byteVal = dataStream[bitCursor >>> 3];
      val = (val << 1) | ((byteVal >>> (7 - (bitCursor & 7))) & 1);
      bitCursor++;
    }
    return val;
  };
  assert.equal(readBits(4), 0b0100); // Byte mode
  const byteLen = readBits(version >= 10 ? 16 : 8);
  const payloadBytes = new Uint8Array(byteLen);
  for (let i = 0; i < byteLen; i++) payloadBytes[i] = readBits(8);
  return new TextDecoder('utf-8', { fatal: true }).decode(payloadBytes);
}

describe('Wave 2 QR Code SVG Generator (Independent ISO/IEC 18004 Verification)', () => {
  it('encodes exact Versions 1, 2, 4, 7, and 10 matching ISO Annex C/D tables with zero RS syndromes', () => {
    const cases: readonly [number, string][] = [
      [1, 'https://a.io'], // 12 bytes -> V1 (<= 14)
      [2, 'https://a.io/p/vhnd_1234'], // 24 bytes -> V2 (15..26)
      [4, 'https://studio.example.com/p/vhnd_1234567890abcdef123456'], // 56 bytes -> V4 (43..62)
      [7, `https://studio.example.com/p/vhnd_${'A'.repeat(80)}`], // 114 bytes -> V7 (107..122, Annex D version BCH!)
      [10, `https://studio.example.com/p/vhnd_${'B'.repeat(165)}`], // 199 bytes -> V10 (181..213, 16-bit byte count!)
    ];
    for (const [expectedVer, url] of cases) {
      const qr = encodeQrMatrix(url);
      const decoded = independentlyVerifyAndDecodeQrM(qr, expectedVer);
      assert.equal(decoded, url);
    }
  });

  it('renders pure offline crisp SVG with no external links or script tags', () => {
    const svg = renderQrSvgString('https://studio.example.com/p/vhnd_test1234567890');
    assert.equal(svg.startsWith('<svg '), true);
    assert.equal(svg.endsWith('</svg>'), true);
    assert.doesNotMatch(svg, /<script|href=|src=|url\(|javascript:|studio\.example\.com/i);
  });

  it('detects local/private/IPv4-mapped-IPv6/trailing-dot hosts without false-positiving public domains', () => {
    // True private/local
    assert.equal(isPrivateOrLocalHandoffHost('http://localhost:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://localhost.:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://127.0.0.1:13895/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://192.168.1.42:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://10.0.0.9/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://172.16.4.1/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://[::1]:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://[::ffff:127.0.0.1]:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://[::ffff:10.0.0.1]:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://[::ffff:7f00:1]:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://[febf::1]:3000/p/vhnd_1'), true);
    assert.equal(isPrivateOrLocalHandoffHost('http://mybox.local/p/vhnd_1'), true);

    // True public/routable (must NOT false-positive on numeric domain prefixes or public IPv6!)
    assert.equal(isPrivateOrLocalHandoffHost('https://10.example.org/p/vhnd_1'), false);
    assert.equal(isPrivateOrLocalHandoffHost('https://127.example.com/p/vhnd_1'), false);
    assert.equal(isPrivateOrLocalHandoffHost('https://studio.example.com/p/vhnd_1'), false);
    assert.equal(isPrivateOrLocalHandoffHost('https://172.32.0.1/p/vhnd_1'), false);
    assert.equal(isPrivateOrLocalHandoffHost('https://[::ffff:8.8.8.8]/p/vhnd_1'), false);
    assert.equal(isPrivateOrLocalHandoffHost('https://[2001:4860:4860::8888]/p/vhnd_1'), false);
  });
});

describe('Wave 2 StudioPluginHost Scoped Mutation Clients (CAP-02 / CAP-03)', () => {
  it('enforces sanitized DTO projection, no approve/consume exposure, and A->B->A keepAlive ABA protection', async () => {
    let activeSession = 'sess-A';
    let scopeEpoch = 1;
    const calls: { path: string; method: string; headers?: Record<string, string> }[] = [];

    const clients = createScopedStudioMutationClients({
      boundSessionId: 'sess-A',
      getCurrentSessionId: () => activeSession,
      boundScopeEpoch: 1,
      getCurrentScopeEpoch: () => scopeEpoch,
      request: async (path, init) => {
        calls.push({ path, method: init.method, headers: init.headers });
        if (init.method === 'PUT') {
          return {
            ok: true,
            status: 200,
            data: {
              doc_id: 'outline',
              document_type: 'deck',
              revision: 1,
              etag: '"1"',
              payload: { title: 'Hello' },
              payload_digest: 'sha256:abc',
              updated_at: 1700000000,
              tenant_id: 'secret-tenant',
              csrfToken: 'must-never-leak',
            },
          };
        }
        return {
          ok: true,
          status: 201,
          data: {
            action_id: 'act_' + 'a'.repeat(32),
            action_type: 'publish.deck',
            status: 'awaiting_approval',
            requires_approval: true,
            enforce_sod: false,
            payload_digest: 'sha256:def',
            approval_token: 'vact_must_never_leak',
            expires_at: 1700000900,
            created_at: 1700000000,
            updated_at: 1700000000,
          },
        };
      },
    });

    assert.equal('approveAction' in clients, false);
    assert.equal('consumeAction' in clients, false);

    const saveRes = await clients.workspace.saveDocument('outline', {
      documentType: 'deck',
      expectedRevision: 0,
      idempotencyKey: 'idem-save-0001',
      ifMatch: '"0"',
      payload: { title: 'Hello' },
    });
    assert.equal(saveRes.ok, true);
    if (saveRes.ok) {
      assert.equal(saveRes.document.docId, 'outline');
      assert.equal('tenant_id' in (saveRes.document as unknown as Record<string, unknown>), false);
      assert.equal('csrfToken' in (saveRes.document as unknown as Record<string, unknown>), false);
    }
    assert.equal(calls[0].headers?.['X-Veronica-Idempotency-Key'], 'idem-save-0001');
    assert.equal(calls[0].headers?.['If-Match'], '"0"');

    // A -> B -> A mid-flight ABA race: session returns to sess-A but scopeEpoch advanced (1 -> 2 -> 3)!
    let releaseRequest!: () => void;
    const delayedClient = createScopedStudioMutationClients({
      boundSessionId: 'sess-A',
      getCurrentSessionId: () => activeSession,
      boundScopeEpoch: scopeEpoch,
      getCurrentScopeEpoch: () => scopeEpoch,
      request: async () => {
        await new Promise<void>((resolve) => {
          releaseRequest = resolve;
        });
        return {
          ok: true,
          status: 200,
          data: {
            doc_id: 'outline',
            document_type: 'deck',
            revision: 2,
            etag: '"2"',
            payload: { title: 'Stale ABA' },
            payload_digest: 'sha256:stale',
            updated_at: 1700000001,
          },
        };
      },
    });

    const inflight = delayedClient.workspace.saveDocument('outline', {
      documentType: 'deck',
      expectedRevision: 1,
      idempotencyKey: 'idem-aba-0001',
      payload: { title: 'Stale ABA' },
    });
    // Switch A -> B -> A while request is in flight!
    activeSession = 'sess-B';
    scopeEpoch += 1;
    activeSession = 'sess-A';
    scopeEpoch += 1;
    releaseRequest();
    const abaRes = await inflight;
    assert.equal(abaRes.ok, false);
    if (!abaRes.ok) {
      assert.equal(abaRes.status, 409);
      assert.equal(abaRes.error, 'session-switched-mid-flight');
    }

    assert.equal(projectDocumentForPlugin({ bad: true }), null);
    assert.equal(projectActionForPlugin({ bad: true }), null);
  });
});

describe('Wave 2 Public Handoff BFF Pattern & Next.js Header Guards', () => {
  it('strictly validates handoff tokens, media caps, and PNG/JPEG slot filenames', () => {
    assert.equal(HANDOFF_TOKEN_RE.test('vhnd_' + 'a'.repeat(43)), true);
    assert.equal(HANDOFF_TOKEN_RE.test('vshr_' + 'a'.repeat(43)), false);
    assert.equal(HANDOFF_MEDIA_CAP_RE.test('vmcp_' + 'b'.repeat(43)), true);
    assert.equal(HANDOFF_MEDIA_FILENAME_RE.test('01.png'), true);
    assert.equal(HANDOFF_MEDIA_FILENAME_RE.test('18.jpg'), true);
    assert.equal(HANDOFF_MEDIA_FILENAME_RE.test('01.svg'), false);
    assert.equal(HANDOFF_MEDIA_FILENAME_RE.test('01.html'), false);
    assert.equal(HANDOFF_MEDIA_FILENAME_RE.test('../01.png'), false);
  });

  it('enforces disjoint /p/:path* no-referrer/no-store/noindex headers in next.config.ts without global override (P1-06)', async () => {
    assert.ok(typeof nextConfig.headers === 'function');
    const rules = await nextConfig.headers();
    const handoffRule = rules.find((r) => r.source === '/p/:path*');
    const globalRule = rules.find((r) => r.source !== '/p/:path*');
    assert.ok(handoffRule, 'Missing /p/:path* header rule');
    assert.ok(globalRule, 'Missing global header rule');
    // Global rule must NOT overwrite /p/<token>
    const globalRegex = new RegExp(`^${globalRule.source}$`);
    assert.equal(globalRegex.test('/p/vhnd_testtoken'), false);
    assert.equal(globalRegex.test('/workspace'), true);
    const hdrMap = Object.fromEntries(handoffRule.headers.map((h) => [h.key, h.value]));
    assert.equal(hdrMap['Referrer-Policy'], 'no-referrer');
    assert.equal(hdrMap['Cache-Control'], 'no-store, private');
    assert.equal(hdrMap['X-Robots-Tag'], 'noindex, nofollow');
  });

  it('forwards exact bounded raw JSON bytes (including duplicate keys) under Sig v2 without normalization (P1-03)', async () => {
    const prevSecret = process.env.VERONICA_INTERSERVICE_SECRET;
    const prevUrl = process.env.VERONICA_API_BASE_URL;
    const origFetch = globalThis.fetch;
    process.env.VERONICA_INTERSERVICE_SECRET = 'wave2-bff-strict-json-test-secret-32b!';
    process.env.VERONICA_API_BASE_URL = 'http://127.0.0.1:19999';
    let capturedBody: string | undefined;
    let capturedSigVersion: string | undefined;
    globalThis.fetch = (async (_input: unknown, init?: RequestInit) => {
      capturedBody = typeof init?.body === 'string' ? init.body : undefined;
      const hdrs = init?.headers as Record<string, string> | undefined;
      capturedSigVersion = hdrs?.['X-Veronica-Sig-Version'];
      return new Response(JSON.stringify({ error: 'json-duplicate-key-rejected' }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' },
      });
    }) as typeof fetch;
    try {
      const duplicateRaw = '{"expected_revision":0,"expected_revision":1,"payload":{}}';
      const res = await veronicaTenantRequest(
        { tenantId: 'tenant-t', principalId: 'alice' },
        'PUT',
        '/agent/sessions/sess-1/documents/doc-1',
        undefined,
        { rawBodyText: duplicateRaw },
      );
      assert.equal(capturedBody, duplicateRaw);
      assert.equal(capturedSigVersion, '2');
      assert.equal(res.status, 400);
    } finally {
      globalThis.fetch = origFetch;
      if (prevSecret === undefined) delete process.env.VERONICA_INTERSERVICE_SECRET;
      else process.env.VERONICA_INTERSERVICE_SECRET = prevSecret;
      if (prevUrl === undefined) delete process.env.VERONICA_API_BASE_URL;
      else process.env.VERONICA_API_BASE_URL = prevUrl;
    }
  });
});
