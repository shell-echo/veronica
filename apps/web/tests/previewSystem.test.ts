import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import {
  parseOfficeSessionResponse,
  parseOptionalDynamicWatermark,
  parsePresentationScene,
  parsePreviewDescriptor,
  parseWatermarkPolicyConfig,
  resolveEffectiveIsolationTier,
  PreviewContractValidationError,
} from '../lib/preview/contract.ts';
import { parsePublicShareView } from '../lib/preview/shareContract.ts';
import { resolvePreviewRenderer } from '../lib/preview/registry.ts';
import { resolveWatermarkMediaContainment } from '../lib/preview/watermarkContainment.ts';
import { previewServer } from '../scripts/preview-server.ts';
import { closedDocument } from '../lib/workspace/closedPreview.ts';
import { signVeronicaV2Headers } from '../server/veronica/signer.ts';
import { buildPublicShareBoundHeaders } from '../server/veronica/client.ts';
import { resolveShareClientIp, resolveShareItemRoute } from '../server/share/params.ts';

function validDescriptor(overrides: Record<string, unknown> = {}) {
  return {
    schema_version: 1,
    descriptor_id: 'pdesc_1234567890',
    filename: 'report.html',
    source: { kind: 'sandbox_file', session_id: 'sess-1', path: '/mnt/user-data/workspace/report.html' },
    representation: {
      representation_id: 'prep_abc12345',
      role: 'source',
      format: 'html',
      mime_type: 'text/html; charset=utf-8',
      transport_kind: 'inline',
      isolation_tier: 'isolated_origin_iframe',
      byte_length: 120,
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
    inline_text: '<html><body>ok</body></html>',
    content_url: '/api/tenant/preview/descriptors/pdesc_1234567890/content',
    download_url: '/api/tenant/preview/descriptors/pdesc_1234567890/content?download=1',
    policy_version: 1,
    session_generation: 1,
    capability_mode: 'minimal_local',
    ...overrides,
  };
}

test('contract parser fails closed on unknown schema_version, weak ETag, external URL, and immutable overwrite', () => {
  const ok = parsePreviewDescriptor(validDescriptor());
  assert.equal(ok.representation.format, 'html');

  // Higher schema version rejected
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ schema_version: 2 })),
    PreviewContractValidationError,
  );

  // Weak ETag rejected
  assert.throws(
    () =>
      parsePreviewDescriptor(
        validDescriptor({
          representation: { ...(validDescriptor().representation as object), etag: 'W/"weak"' },
        }),
      ),
    PreviewContractValidationError,
  );

  // Direct S3/external URL rejected (only /api/tenant/ relative paths permitted)
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ content_url: 'https://s3.amazonaws.com/bucket/key' })),
    PreviewContractValidationError,
  );

  // Immutable delivery_revision cannot advertise in_place_overwrite
  assert.throws(
    () =>
      parsePreviewDescriptor(
        validDescriptor({
          source: { kind: 'delivery_revision', session_id: 'sess-1', revision_id: 'rev_1' },
        }),
      ),
    PreviewContractValidationError,
  );

  // Missing required discriminated-union source fields fail closed (P2-05)
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ source: { kind: 'sandbox_file', session_id: 'sess-1' } })),
    PreviewContractValidationError,
  );
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ source: { kind: 'object_storage', tenant_id: 't1', connection_id: 'c1' } })),
    PreviewContractValidationError,
  );
});

test('effective isolation tier and renderer registry strictly narrow privileges', () => {
  const desc = parsePreviewDescriptor(validDescriptor());

  // With dedicated cross-site HTTPS origin + credentialless -> interactive allowed
  const intTier = resolveEffectiveIsolationTier(desc, {
    hasDedicatedCrossSiteOrigin: true,
    supportsCredentiallessIframe: true,
  });
  assert.equal(intTier, 'isolated_origin_iframe');

  // Without dedicated origin -> automatically downgrades to static_sandbox_iframe
  const downgraded = resolveEffectiveIsolationTier(desc, {
    hasDedicatedCrossSiteOrigin: false,
    supportsCredentiallessIframe: true,
  });
  assert.equal(downgraded, 'static_sandbox_iframe');

  // SVG renderer enforces max static_sandbox_iframe even if server requested more
  const svgDesc = parsePreviewDescriptor(
    validDescriptor({
      filename: 'icon.svg',
      representation: {
        ...(validDescriptor().representation as object),
        format: 'svg',
        isolation_tier: 'isolated_origin_iframe',
      },
    }),
  );
  const sel = resolvePreviewRenderer(svgDesc, {
    hasDedicatedCrossSiteOrigin: true,
    supportsCredentiallessIframe: true,
  });
  assert.equal(sel.effectiveIsolationTier, 'static_sandbox_iframe');
});

test('dedicated cookieless frame server enforces cross-site registrable domain, Host match, /healthz, protocol v2 only, and zero cookies', async () => {
  // Rejects same-hostname AND same-registrable-site configurations (P1-04)
  assert.throws(() =>
    previewServer('https://studio.veronica.test', { expectedHost: 'studio.veronica.test:3101' }),
  );
  assert.throws(() =>
    previewServer('https://studio.veronica.test', { expectedHost: 'preview.veronica.test:3101' }),
  );

  const server = previewServer('https://studio.veronica.test', {
    expectedHost: 'preview-frame.veronica-usercontent.test:3101',
  });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  try {
    const port = (server.address() as { port: number }).port;
    const base = `http://127.0.0.1:${port}`;

    // Healthz succeeds regardless of Host for Kubernetes readiness probes (P1-19)
    const hz = await fetch(`${base}/healthz`);
    assert.equal(hz.status, 200);

    // Mismatched Host header on /frame -> 421
    const badHost = await fetch(`${base}/frame`);
    assert.equal(badHost.status, 421);

    const srvOpen = previewServer('https://studio.veronica.test');
    await new Promise<void>((resolve) => srvOpen.listen(0, '127.0.0.1', resolve));
    try {
      const p2 = (srvOpen.address() as { port: number }).port;
      const frame = await fetch(`http://127.0.0.1:${p2}/frame`);
      assert.equal(frame.status, 200);
      assert.equal(frame.headers.get('cross-origin-resource-policy'), 'cross-origin');
      assert.equal(frame.headers.get('referrer-policy'), 'no-referrer');
      const html = await frame.text();
      assert.ok(html.includes('veronica-preview-ready'));
      assert.ok(html.includes('veronica-preview-mounted'));
      assert.ok(html.includes('EXPECTED_CHALLENGE'));
      // Legacy raw-string payload branch must be removed (P1-05)
      assert.ok(!html.includes("typeof data === 'string'"));

      // Arbitrary proxy path rejected with 403
      assert.equal((await fetch(`http://127.0.0.1:${p2}/proxy?url=http://example.com`)).status, 403);
      assert.equal((await fetch(`http://127.0.0.1:${p2}/frame`, { method: 'POST' })).status, 403);
    } finally {
      srvOpen.close();
    }
  } finally {
    server.close();
  }
});

test('React 19 renders boolean credentialless attribute onto isolated iframe (P1-03)', async () => {
  const React = await import('react');
  const { renderToStaticMarkup } = await import('react-dom/server');
  const html = renderToStaticMarkup(
    React.createElement('iframe', {
      title: 'isolated',
      sandbox: 'allow-scripts',
      ...({ credentialless: true } as Record<string, unknown>),
    }),
  );
  assert.ok(html.includes('credentialless=""'), `expected credentialless attribute in ${html}`);
});

test('Sig v2 binds Range, If-Range, and If-Match inside X-Veronica-Signed-Headers', () => {
  const hdrs = signVeronicaV2Headers(
    { mode: 'hmac', secret: 'test-secret-at-least-16-chars' },
    {
      method: 'GET',
      path: '/v1/tenants/acme/preview/descriptors/pdesc_1/content',
      body: Buffer.alloc(0),
      boundHeaders: {
        'X-Veronica-Tenant-Id': 'acme',
        'X-Veronica-Principal-Id': 'alice',
        Range: 'bytes=0-1023',
        'If-Range': '"etag123"',
        'If-Match': '"etag123"',
      },
      nowSeconds: 1700000000,
      nonce: '0123456789abcdef0123456789abcdef',
    },
  );
  const signedList = (hdrs['X-Veronica-Signed-Headers'] || '').split(',');
  assert.ok(signedList.includes('range'));
  assert.ok(signedList.includes('if-range'));
  assert.ok(signedList.includes('if-match'));
  assert.ok(signedList.includes('x-veronica-tenant-id'));
});

test('closedDocument enforces asset count and raw byte budgets', async () => {
  const ctrl = new AbortController();
  const baseDelivery = {
    delivery_id: 'del_1',
    artifact_id: 'art_1',
    revision_id: 'rev_1',
    sha256: 'a'.repeat(64),
    entry_id: 'e1',
    filename: 'index.html',
    byte_length: 20,
    media_type: 'text/html',
    representation: 'utf8-html',
    expires: Math.floor(Date.now() / 1000) + 3600,
    status: 'available' as const,
    acceptance: 'passed' as const,
  };

  // Exceeding asset count budget fails closed before fetching
  const manyAssets = Array.from({ length: 5 }, (_, i) => ({
    asset_id: `a${i}`,
    relative: `f${i}.css`,
    media_type: 'text/css',
    sha256: 'b'.repeat(64),
    byte_length: 10,
  }));
  await assert.rejects(
    () => closedDocument('sess1', { ...baseDelivery, assets: manyAssets }, '<html></html>', ctrl.signal, { maxAssets: 3 }),
    /closed-preview-asset-count-exceeded/,
  );

  // Exceeding total raw byte budget fails closed
  await assert.rejects(
    () => closedDocument('sess1', { ...baseDelivery, assets: manyAssets }, '<html></html>', ctrl.signal, { maxRawBytes: 25 }),
    /closed-preview-raw-byte-budget-exceeded/,
  );
});

test('share_snapshot descriptor accepts /api/share/ relative URLs and rejects external URLs', () => {
  const tok = 'vshr_' + 'A'.repeat(43);
  const sharedDesc = parsePreviewDescriptor(
    validDescriptor({
      descriptor_id: 'sitem_abc123',
      filename: 'report.md',
      source: { kind: 'share_snapshot', share_id: 'shr_1', item_id: 'sitem_abc123' },
      representation: {
        representation_id: 'rep_share_1',
        role: 'source',
        format: 'markdown',
        mime_type: 'text/markdown',
        transport_kind: 'inline',
        isolation_tier: 'trusted_ui',
        byte_length: 20,
        version_token: 'v1',
        etag: '"opaque-share-etag"',
        content_digest: 'sha256:scoped',
        truncated: false,
        max_preview_bytes: 1024,
        sheet_names: [],
        outline: [],
        media_metadata: {},
        capabilities: [],
      },
      allowed_actions: {
        read: true,
        probe: false,
        convert: false,
        render: true,
        edit_in_place: false,
        save_as_new_revision: false,
        save_as_copy: false,
        download: false,
        interactive_html: false,
      },
      edit_capability: {
        edit_mode: 'none',
        save_modes: [],
        max_edit_bytes: 0,
        requires_baseline_version: true,
        supports_conditional_overwrite: false,
        readonly_reason: 'shared-snapshot-readonly',
      },
      content_url: `/api/share/${tok}/items/sitem_abc123/content`,
      inline_text: '# Hello Share',
    }),
  );
  assert.equal(sharedDesc.source.kind, 'share_snapshot');
  assert.equal(sharedDesc.edit_capability.edit_mode, 'none');

  assert.throws(
    () =>
      parsePreviewDescriptor({
        ...sharedDesc,
        content_url: 'https://s3.amazonaws.com/bucket/leaked-presigned-url',
      }),
    PreviewContractValidationError,
  );
});

test('parsePublicShareView validates fail-closed schema, visibility, and transcript roles', () => {
  const tok = 'vshr_' + 'A'.repeat(43);
  const valid = parsePublicShareView({
    schema_version: 1,
    share_id: 'shr_1',
    title: 'Q4 Deliverable',
    description: 'Read-only snapshot',
    visibility: 'public_link',
    requires_passcode: false,
    unlocked: true,
    expires_at: 1900000000,
    allow_download: false,
    items: [
      {
        item_id: 'sitem_1',
        filename: 'report.md',
        format: 'markdown',
        byte_length: 42,
        allow_download: false,
        descriptor_url: `/api/share/${tok}/items/sitem_1/descriptor`,
      },
    ],
    transcript: [
      { index: 0, role: 'user', content: 'Summarize Q4', truncated: false },
      { index: 1, role: 'assistant', content: 'Done.', truncated: false },
    ],
  });
  assert.equal(valid.items.length, 1);
  assert.equal(valid.transcript?.length, 2);

  // External descriptor_url rejected fail-closed
  assert.throws(
    () =>
      parsePublicShareView({
        ...valid,
        items: [{ ...valid.items[0], descriptor_url: 'https://evil.example/item' }],
      }),
    PreviewContractValidationError,
  );

  // Unknown schema_version rejected
  assert.throws(
    () => parsePublicShareView({ ...valid, schema_version: 2 }),
    PreviewContractValidationError,
  );

  // Unknown visibility rejected
  assert.throws(
    () => parsePublicShareView({ ...valid, visibility: 'everyone_write' }),
    PreviewContractValidationError,
  );

  // Disallowed transcript role (system/tool) rejected fail-closed
  assert.throws(
    () =>
      parsePublicShareView({
        ...valid,
        transcript: [{ index: 0, role: 'system', content: 'leaked prompt', truncated: false }],
      }),
    PreviewContractValidationError,
  );
});

test('Office engine contract, isolation tier, present action, and origin fail-closed checks', () => {
  const pptxDesc = parsePreviewDescriptor(
    validDescriptor({
      filename: 'quarterly-review.pptx',
      representation: {
        ...(validDescriptor().representation as object),
        format: 'pptx',
        mime_type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        transport_kind: 'derived_artifact',
        isolation_tier: 'office_engine_frame',
        page_count: 3,
      },
      allowed_actions: {
        ...(validDescriptor().allowed_actions as object),
        interactive_html: false,
        present: true,
      },
      edit_capability: {
        edit_mode: 'office_session',
        save_modes: ['in_place_overwrite', 'save_as_copy'],
        max_edit_bytes: 50 * 1024 * 1024,
        requires_cas: true,
        version_token: 'sbx:1234567890abcdef',
        readonly_reason: null,
      },
      inline_text: null,
      office_engine_provider: 'collabora_wopi',
      office_session_url: '/api/tenant/preview/descriptors/pdesc_1234567890/office-session',
      office_session: {
        engine_provider: 'collabora_wopi',
        session_id: 'osess_1',
        mode: 'view',
        launch_url: 'https://office.example.com/browser/dist/cool.html?WOPISrc=test',
        frame_origin: 'https://office.example.com',
        expires_at: 1900000000,
        readonly: true,
        supports_present: true,
        supports_edit: true,
      },
    }),
  );
  assert.equal(pptxDesc.representation.isolation_tier, 'office_engine_frame');
  assert.equal(pptxDesc.allowed_actions.present, true);
  assert.equal(pptxDesc.edit_capability.edit_mode, 'office_session');

  const sel = resolvePreviewRenderer(pptxDesc, {
    hasDedicatedCrossSiteOrigin: false,
    supportsCredentiallessIframe: false,
  });
  assert.equal(sel.effectiveIsolationTier, 'office_engine_frame');

  // Office session launch_url origin mismatch MUST fail closed
  assert.throws(
    () =>
      parsePreviewDescriptor(
        validDescriptor({
          filename: 'quarterly-review.pptx',
          representation: {
            ...(validDescriptor().representation as object),
            format: 'pptx',
            isolation_tier: 'office_engine_frame',
          },
          office_session: {
            engine_provider: 'collabora_wopi',
            session_id: 'osess_2',
            mode: 'view',
            launch_url: 'https://evil.example.net/cool.html',
            frame_origin: 'https://office.example.com',
            expires_at: 1900000000,
            readonly: true,
            supports_present: true,
            supports_edit: false,
          },
        }),
      ),
    PreviewContractValidationError,
  );

  // Share sub-resource template URLs under /api/share/ are accepted cleanly
  const tok = 'vshr_' + 'a'.repeat(32);
  const sharedPdf = parsePreviewDescriptor(
    validDescriptor({
      filename: 'deck.pdf',
      source: { kind: 'share_snapshot', share_id: 'shr_1', item_id: 'sitem_1' },
      representation: {
        ...(validDescriptor().representation as object),
        format: 'pdf',
        mime_type: 'application/pdf',
        isolation_tier: 'trusted_ui',
        page_count: 2,
      },
      allowed_actions: {
        read: true,
        probe: true,
        convert: true,
        render: true,
        edit_in_place: false,
        save_as_new_revision: false,
        save_as_copy: false,
        download: false,
        interactive_html: false,
        present: false,
      },
      edit_capability: {
        edit_mode: 'none',
        save_modes: [],
        max_edit_bytes: 0,
        requires_cas: true,
        version_token: 'shr:v1',
        readonly_reason: 'shared-snapshot-readonly',
      },
      inline_text: null,
      content_url: `/api/share/${tok}/items/sitem_1/content`,
      download_url: `/api/share/${tok}/items/sitem_1/content?download=1`,
      pages_url_template: `/api/share/${tok}/items/sitem_1/pages/{page}`,
    }),
  );
  assert.equal(sharedPdf.pages_url_template, `/api/share/${tok}/items/sitem_1/pages/{page}`);

  // P0-05: Runtime parseOfficeSessionResponse validates live POST /office-session payloads fail-closed
  const parsedSess = parseOfficeSessionResponse({
    engine_provider: 'collabora_wopi',
    session_id: 'osess_live_1',
    mode: 'view',
    launch_url: 'https://office.example.com/browser/dist/cool.html?WOPISrc=abc',
    frame_origin: 'https://office.example.com',
    access_token: 'voff_abc',
    access_token_ttl: 1900000000000,
    expires_at: 1900000000,
    readonly: true,
    supports_present: true,
    supports_edit: false,
  });
  assert.equal(parsedSess.session_id, 'osess_live_1');
  assert.equal(parsedSess.access_token, 'voff_abc');
  assert.throws(
    () =>
      parseOfficeSessionResponse({
        engine_provider: 'onlyoffice',
        session_id: 'osess_evil',
        mode: 'view',
        launch_url: 'https://attacker.example/api.js',
        frame_origin: 'https://onlyoffice.example.com',
      }),
    PreviewContractValidationError,
  );
});

test('large-file optional descriptor fields parse validly and reject invalid values fail-closed', () => {
  const desc = parsePreviewDescriptor(
    validDescriptor({
      filename: 'huge.log',
      representation: {
        ...(validDescriptor().representation as object),
        format: 'text',
        mime_type: 'text/plain; charset=utf-8',
        isolation_tier: 'trusted_ui',
        byte_length: 120 * 1024 * 1024,
        truncated: true,
        page_count: 120,
      },
      allowed_actions: {
        read: true,
        probe: true,
        convert: false,
        render: true,
        edit_in_place: false,
        save_as_new_revision: false,
        save_as_copy: false,
        download: true,
        interactive_html: false,
      },
      edit_capability: {
        edit_mode: 'none',
        save_modes: [],
        max_edit_bytes: 0,
        requires_cas: true,
        version_token: 'sbx:1234567890abcdef',
        readonly_reason: 'truncated-preview-readonly',
      },
      text_window_url: '/api/tenant/preview/descriptors/pdesc_1234567890/text-window',
      search_url: '/api/tenant/preview/descriptors/pdesc_1234567890/search',
      edit_source_url: null,
      storage_backing: 'chunked_store',
      render_mode: 'windowed',
      digest_kind: 'scoped_content_digest',
      supports_page_thumbnails: true,
      page_sizes: [
        { page: 1, width_pt: 612, height_pt: 792 },
        { page: 2, width_pt: 792, height_pt: 612 },
      ],
      edit_limits: {
        max_source_bytes: 4 * 1024 * 1024,
        max_output_bytes: 4 * 1024 * 1024,
        max_uncompressed_bytes: 64 * 1024 * 1024,
        max_patch_bytes: 2 * 1024 * 1024,
        save_mode_limits: { in_place_overwrite: 4 * 1024 * 1024 },
      },
      structure_validated: false,
    }),
  );
  assert.equal(desc.storage_backing, 'chunked_store');
  assert.equal(desc.render_mode, 'windowed');
  assert.equal(desc.digest_kind, 'scoped_content_digest');
  assert.equal(desc.supports_page_thumbnails, true);
  assert.equal(desc.page_sizes?.length, 2);
  assert.equal(desc.structure_validated, false);

  // Non-JSON descriptors emitting structure_validated: null are accepted (P0-01)
  const nullSv = parsePreviewDescriptor(validDescriptor({ structure_validated: null }));
  assert.equal(nullSv.structure_validated, undefined);

  // External text_window_url and protocol-relative // URLs rejected fail-closed
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ text_window_url: 'https://evil.example/win' })),
    PreviewContractValidationError,
  );
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ text_window_url: '//evil.example/win' })),
    PreviewContractValidationError,
  );
  // Non-string array storage_backing rejected (P2-03)
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ storage_backing: ['chunked_store'] })),
    PreviewContractValidationError,
  );
  // Unknown storage_backing rejected
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ storage_backing: 'raw_disk' })),
    PreviewContractValidationError,
  );
  // Unknown render_mode rejected
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ render_mode: 'magic' })),
    PreviewContractValidationError,
  );
  // Missing or invalid page number in page_sizes rejected (P2-03)
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ page_sizes: [{ page: 0, width_pt: 612, height_pt: 792 }] })),
    PreviewContractValidationError,
  );
  assert.throws(
    () => parsePreviewDescriptor(validDescriptor({ page_sizes: [{ width_pt: 612, height_pt: 792 }] })),
    PreviewContractValidationError,
  );
});

test('presentation_scene_url, parsePresentationScene, share P0-01 isolation, and share proxy allowlist', async () => {
  const tok = 'vshr_' + 'b'.repeat(43);

  // 1. Workspace descriptor accepts /api/tenant/.../presentation-scene
  const wsPptx = parsePreviewDescriptor(
    validDescriptor({
      filename: 'deck.pptx',
      representation: {
        ...(validDescriptor().representation as object),
        format: 'pptx',
        mime_type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        transport_kind: 'derived_artifact',
        isolation_tier: 'trusted_ui',
        page_count: 3,
      },
      allowed_actions: {
        ...(validDescriptor().allowed_actions as object),
        interactive_html: false,
        present: true,
      },
      edit_capability: {
        edit_mode: 'none',
        save_modes: [],
        max_edit_bytes: 0,
        requires_cas: true,
        version_token: 'sbx:1234567890abcdef',
        readonly_reason: null,
      },
      inline_text: null,
      presentation_scene_url: '/api/tenant/preview/descriptors/pdesc_1234567890/presentation-scene',
    }),
  );
  assert.equal(
    wsPptx.presentation_scene_url,
    '/api/tenant/preview/descriptors/pdesc_1234567890/presentation-scene',
  );

  // Rejects external URL or wrong suffix for presentation_scene_url
  assert.throws(
    () =>
      parsePreviewDescriptor(
        validDescriptor({ presentation_scene_url: 'https://evil.example/presentation-scene' }),
      ),
    PreviewContractValidationError,
  );
  assert.throws(
    () =>
      parsePreviewDescriptor(
        validDescriptor({ presentation_scene_url: '/api/tenant/preview/descriptors/pdesc_1/wrong' }),
      ),
    PreviewContractValidationError,
  );

  // 2. Shared descriptor accepts /api/share/.../presentation-scene and rejects office_session_url (P0-01)
  const sharePptx = parsePreviewDescriptor(
    validDescriptor({
      filename: 'shared-deck.pptx',
      source: { kind: 'share_snapshot', share_id: 'shr_2', item_id: 'sitem_2' },
      representation: {
        ...(validDescriptor().representation as object),
        format: 'pptx',
        mime_type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        transport_kind: 'derived_artifact',
        isolation_tier: 'trusted_ui',
        page_count: 2,
      },
      allowed_actions: {
        read: true,
        probe: true,
        convert: false,
        render: true,
        edit_in_place: false,
        save_as_new_revision: false,
        save_as_copy: false,
        download: false,
        interactive_html: false,
        present: false,
      },
      edit_capability: {
        edit_mode: 'none',
        save_modes: [],
        max_edit_bytes: 0,
        requires_cas: true,
        version_token: 'sv1:1234567890abcdef',
        readonly_reason: 'shared-snapshot-readonly',
      },
      inline_text: null,
      content_url: `/api/share/${tok}/items/sitem_2/content`,
      download_url: `/api/share/${tok}/items/sitem_2/content?download=1`,
      presentation_scene_url: `/api/share/${tok}/items/sitem_2/presentation-scene`,
    }),
  );
  assert.equal(sharePptx.presentation_scene_url, `/api/share/${tok}/items/sitem_2/presentation-scene`);
  assert.equal(sharePptx.office_session_url, null);

  assert.throws(
    () =>
      parsePreviewDescriptor({
        ...sharePptx,
        office_session_url: '/api/tenant/preview/descriptors/pdesc_1/office-session',
      }),
    PreviewContractValidationError,
  );

  // 3. parsePresentationScene validates transitions, steps, hotspots, and public projection
  const parsedScene = parsePresentationScene({
    schema_version: 1,
    slide_width_emu: 12192000,
    slide_height_emu: 6858000,
    aspect_ratio: 1.7778,
    slide_count: 2,
    total_visible_slides: 2,
    truncated: false,
    public_projection: true,
    unsupported_features: ['3d_model'],
    slides: [
      {
        page: 1,
        title: 'Intro',
        notes: 'should-be-stripped-on-public',
        transition: { kind: 'morph', duration_ms: 850, direction: '' },
        steps: [
          {
            step_index: 1,
            trigger: 'on_click',
            effects: [
              {
                spid: '11',
                label: 'KPI',
                preset_class: 'entrance',
                kind: 'fade',
                preset_id: 10,
                preset_subtype: 0,
                duration_ms: 500,
                delay_ms: 0,
                trigger: 'on_click',
                box_pct: { x: 10, y: 20, w: 40, h: 15 },
              },
            ],
          },
        ],
        hotspots: [
          {
            kind: 'slide_jump',
            target_page: 2,
            box_pct: { x: 10, y: 80, w: 20, h: 10 },
            label: 'Go to slide 2',
          },
        ],
        unsupported_features: ['3d_model'],
      },
    ],
  });
  assert.equal(parsedScene.slides[0].notes, '');
  assert.equal(parsedScene.slides[0].transition.kind, 'morph');
  assert.equal(parsedScene.slides[0].hotspots[0].target_page, 2);

  // Rejects unknown transition enum or out-of-bounds hotspot target
  assert.throws(
    () =>
      parsePresentationScene({
        ...parsedScene,
        slides: [{ ...parsedScene.slides[0], transition: { kind: 'teleport', duration_ms: 500, direction: '' } }],
      }),
    PreviewContractValidationError,
  );
  assert.throws(
    () =>
      parsePresentationScene({
        ...parsedScene,
        slides: [
          {
            ...parsedScene.slides[0],
            hotspots: [{ kind: 'slide_jump', target_page: 99, box_pct: { x: 0, y: 0, w: 10, h: 10 }, label: 'Bad' }],
          },
        ],
      }),
    PreviewContractValidationError,
  );

  // 4. Behavioral allowlist verification on public share item subrouter (P2-10)
  assert.deepEqual(resolveShareItemRoute(['items', 'sitem_42', 'presentation-scene']), {
    kind: 'presentation-scene',
    itemId: 'sitem_42',
  });
  assert.deepEqual(resolveShareItemRoute(['items', 'sitem_42', 'pages', '3']), {
    kind: 'pages',
    itemId: 'sitem_42',
    pageNum: '3',
  });
  assert.equal(resolveShareItemRoute(['items', 'sitem_42', 'office-session']), null);
  assert.equal(resolveShareItemRoute(['items', '../escape', 'presentation-scene']), null);
  assert.equal(resolveShareItemRoute(['items', 'sitem_42', 'pages', 'abc']), null);
});

test('Wave 2B: watermark policy/descriptor parsing, share manifest watermark, and signed visitor IP route contract', async () => {
  // 1. Watermark policy defaults & clamping
  const defaultWm = parseWatermarkPolicyConfig(undefined);
  assert.equal(defaultWm.enabled, false);
  assert.equal(defaultWm.apply_to_workspace, false);
  assert.equal(defaultWm.apply_to_share, true);
  assert.equal(defaultWm.opacity, 0.14);
  assert.equal(defaultWm.angle_deg, -28);

  const clampedWm = parseWatermarkPolicyConfig({
    enabled: true,
    apply_to_workspace: true,
    enforced: true,
    opacity: 0.9,
    angle_deg: -120,
    text_template: '<img src=x>{tenant_id} · {viewer}\n',
  });
  assert.equal(clampedWm.opacity, 0.35);
  assert.equal(clampedWm.angle_deg, -60);
  assert.ok(!clampedWm.text_template.includes('<'));
  assert.ok(!clampedWm.text_template.includes('\n'));

  assert.throws(
    () => parseWatermarkPolicyConfig({ opacity: Number.NaN }),
    PreviewContractValidationError,
  );

  // 2. Dynamic watermark on PreviewDescriptor & PublicShareView
  const wmPayload = {
    enabled: true,
    enforced: true,
    primary_text: 'tenant-a · alice · 2026-12-26 13:00 UTC',
    secondary_text: 'Share shr_123456',
    opacity: 0.16,
    angle_deg: -28,
    issued_at: '2026-12-26T13:00:00Z',
  };
  const descWithWm = parsePreviewDescriptor(validDescriptor({ watermark: wmPayload }));
  assert.equal(descWithWm.watermark?.enabled, true);
  assert.equal(descWithWm.watermark?.enforced, true);
  assert.equal(descWithWm.watermark?.primary_text, wmPayload.primary_text);

  const shareViewWithWm = parsePublicShareView({
    schema_version: 1,
    share_id: 'shr_1234567890',
    title: 'Q4 Deck',
    description: '',
    visibility: 'public_link',
    requires_passcode: false,
    unlocked: true,
    expires_at: 1999999999,
    allow_download: false,
    items: [],
    transcript: null,
    watermark: wmPayload,
  });
  assert.equal(shareViewWithWm.watermark?.enforced, true);

  // Reject out-of-range watermark opacity or empty text fail-closed
  assert.throws(
    () => parseOptionalDynamicWatermark({ ...wmPayload, opacity: 0.95 }),
    PreviewContractValidationError,
  );
  assert.throws(
    () => parseOptionalDynamicWatermark({ ...wmPayload, angle_deg: 90 }),
    PreviewContractValidationError,
  );
  assert.throws(
    () => parseOptionalDynamicWatermark({ ...wmPayload, primary_text: '   ' }),
    PreviewContractValidationError,
  );

  // 3. Behavioral tests for visitor IP proxy trust, HMAC visitor signature binding, and enforced watermark containment (P2-10)
  const spoofedReq = new Request('https://studio.example.com/api/share/vshr_test', {
    headers: { 'x-forwarded-for': '203.0.113.55, 10.0.0.1', 'x-real-ip': '198.51.100.7' },
  });
  assert.equal(resolveShareClientIp(spoofedReq, {}), 'unverified');
  assert.equal(resolveShareClientIp(spoofedReq, { VERONICA_TRUST_PROXY_HEADERS: '0' }), 'unverified');
  assert.equal(resolveShareClientIp(spoofedReq, { VERONICA_TRUST_PROXY_HEADERS: '1' }), '203.0.113.55');
  const realIpReq = new Request('https://studio.example.com/api/share/vshr_test', {
    headers: { 'x-real-ip': '198.51.100.7' },
  });
  assert.equal(resolveShareClientIp(realIpReq, { VERONICA_TRUST_PROXY_HEADERS: '1' }), '198.51.100.7');

  const prevSecret = process.env.VERONICA_INTERSERVICE_SECRET;
  try {
    const testSecret = 'wave4-visitor-hmac-secret-0123456789';
    process.env.VERONICA_INTERSERVICE_SECRET = testSecret;
    const bound = buildPublicShareBoundHeaders({
      visitorTenantId: 'acme',
      visitorPrincipalId: 'alice',
      visitorSessionId: 'acme:alice:st_1',
      clientIp: '203.0.113.55',
      passcodeVerified: true,
    });
    assert.equal(bound['X-Veronica-Visitor-Client-Ip'], '203.0.113.55');
    assert.equal(bound['X-Veronica-Share-Passcode-Verified'], '1');
    const expectedSig = createHmac('sha256', Buffer.from(testSecret, 'utf8'))
      .update(Buffer.from('v1|acme|alice|acme:alice:st_1|203.0.113.55', 'utf8'))
      .digest('hex');
    assert.equal(bound['X-Veronica-Share-Visitor-Sig'], expectedSig);
  } finally {
    if (prevSecret === undefined) delete process.env.VERONICA_INTERSERVICE_SECRET;
    else process.env.VERONICA_INTERSERVICE_SECRET = prevSecret;
  }

  const enforced = resolveWatermarkMediaContainment(true);
  assert.equal(enforced.videoControls, false);
  assert.equal(enforced.videoControlsList, 'nodownload nofullscreen');
  assert.equal(enforced.disablePictureInPicture, true);
  assert.equal(enforced.showControlledVideoBar, true);
  assert.equal(enforced.officeClipboardIframeAllow, "fullscreen 'none'; clipboard-read; clipboard-write");
  assert.equal(enforced.officePlainIframeAllow, "fullscreen 'none'");
  assert.equal(enforced.isolatedIframeAllow, "fullscreen 'none'");

  const normal = resolveWatermarkMediaContainment(false);
  assert.equal(normal.videoControls, true);
  assert.equal(normal.videoControlsList, undefined);
  assert.equal(normal.disablePictureInPicture, undefined);
  assert.equal(normal.showControlledVideoBar, false);
  assert.equal(normal.isolatedIframeAllow, undefined);
});
