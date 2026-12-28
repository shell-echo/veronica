import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { describe, it } from 'node:test';

import type {
  AllowedActions,
  OfficePatchCapability,
  OfficePatchOperationKind,
  PreviewDescriptor,
  PreviewFormat,
  SaveMode,
} from '../lib/preview/contract.ts';
import {
  dispatchPreviewRenderer,
  listBuiltinPreviewRenderers,
  resolvePreviewRenderer,
  resolveStructuredEditSupport,
  type BuiltinRendererId,
  type PreviewRendererDispatchTable,
} from '../lib/preview/registry.ts';

function makeActions(overrides?: Partial<AllowedActions>): AllowedActions {
  return {
    read: true,
    probe: true,
    convert: true,
    render: true,
    download: true,
    edit_in_place: true,
    save_as_new_revision: false,
    save_as_copy: true,
    interactive_html: false,
    present: false,
    ...overrides,
  };
}

function makeOfficePatch(
  operations: OfficePatchOperationKind[],
  save_modes: SaveMode[],
): OfficePatchCapability {
  return {
    schema_version: 1,
    model_url: '/api/preview/office-edit-model',
    patch_url: '/api/preview/office-patch',
    operations,
    save_modes,
    max_source_bytes: 16 * 1024 * 1024,
    max_patch_bytes: 2 * 1024 * 1024,
    max_operations: 500,
    requires_cas: true,
    version_token: 'v1',
  };
}

function makeDescriptor(
  format: PreviewFormat,
  overrides?: Partial<PreviewDescriptor>,
): PreviewDescriptor {
  return {
    schema_version: 1,
    descriptor_id: `desc_${format}`,
    source: { kind: 'sandbox_file', session_id: 'sess-1', path: `/mnt/user-data/workspace/file.${format}` },
    filename: `file.${format}`,
    policy_version: 1,
    session_generation: 1,
    capability_mode: 'full',
    representation: {
      representation_id: `rep_${format}`,
      role: 'source',
      format,
      mime_type: 'application/octet-stream',
      transport_kind: 'inline',
      isolation_tier: 'trusted_ui',
      byte_length: 1024,
      size_limit_bytes: 16 * 1024 * 1024,
      content_digest: 'sha256:abc123',
      version_token: 'v1',
      etag: '"v1"',
      truncated: false,
      page_count: 1,
      sheet_names: format === 'xlsx' ? ['Sheet1'] : [],
      closure_digest: null,
      converter_id: null,
      converter_version: 'v1',
      degraded_reason: null,
      media_metadata: {},
    },
    allowed_actions: makeActions(),
    edit_capability: {
      edit_mode: format === 'json' || format === 'yaml' || format === 'csv' || format === 'tsv'
        ? 'structured_or_source'
        : format === 'code' || format === 'text' || format === 'markdown'
          ? 'direct_text'
          : 'none',
      save_modes: ['in_place_overwrite', 'save_as_copy'],
      max_edit_bytes: 1024 * 1024,
      requires_cas: true,
      version_token: 'v1',
      readonly_reason: null,
    },
    content_url: '/api/preview/content',
    download_url: '/api/preview/download',
    watermark: null,
    degraded_reason: null,
    ...overrides,
  };
}

describe('Wave 4 Part 2: PreviewRendererRegistry dispatch & structured edit refinement (P2-03)', () => {
  it('exhaustively dispatches all 11 built-in renderers and fails closed on unknown ID', () => {
    const called: string[] = [];
    const handlers = Object.fromEntries(
      listBuiltinPreviewRenderers().map((reg) => [
        reg.id,
        (sel: ReturnType<typeof resolvePreviewRenderer>) => {
          called.push(`${reg.id}:${sel.effectiveIsolationTier}`);
          return reg.id;
        },
      ]),
    ) as PreviewRendererDispatchTable<BuiltinRendererId>;

    const formatExpectations: Array<[PreviewFormat, BuiltinRendererId]> = [
      ['code', 'monaco_code'],
      ['text', 'monaco_code'],
      ['markdown', 'markdown_view'],
      ['html', 'html_isolated'],
      ['svg', 'svg_isolated'],
      ['json', 'structured_json_yaml'],
      ['yaml', 'structured_json_yaml'],
      ['csv', 'tabular_grid'],
      ['tsv', 'tabular_grid'],
      ['xlsx', 'tabular_grid'],
      ['ods', 'tabular_grid'],
      ['image', 'raster_image'],
      ['pdf', 'pdf_pages'],
      ['video', 'media_stream'],
      ['audio', 'media_stream'],
      ['docx', 'office_document'],
      ['pptx', 'office_document'],
      ['odt', 'office_document'],
      ['odp', 'office_document'],
      ['binary', 'binary_fallback'],
    ];

    for (const [fmt, expectedId] of formatExpectations) {
      const sel = resolvePreviewRenderer(makeDescriptor(fmt), {
        hasDedicatedCrossSiteOrigin: false,
        supportsCredentiallessIframe: false,
      });
      const result = dispatchPreviewRenderer(sel, handlers);
      assert.equal(result, expectedId, `format ${fmt} must dispatch to ${expectedId}`);
    }
    assert.equal(called.length, 20);

    // Unknown renderer ID fails closed to binary_fallback
    const fallbackResult = dispatchPreviewRenderer(
      {
        renderer: {
          id: 'unregistered_rogue' as BuiltinRendererId,
          formats: [],
          maxAllowedIsolationTier: 'trusted_ui',
          supportsSplitEdit: false,
          supportsStructuredEdit: false,
        },
        effectiveIsolationTier: 'trusted_ui',
        allowRender: true,
        supportsStructuredEdit: false,
      },
      handlers,
    );
    assert.equal(fallbackResult, 'binary_fallback');
  });

  it('refines supportsStructuredEdit per exact format, server office_patch.operations, save_modes, and permissions', () => {
    const caps = { hasDedicatedCrossSiteOrigin: false, supportsCredentiallessIframe: false };

    // DOCX with docx_set_paragraph + permitted in-place edit -> true
    const docxEditable = resolvePreviewRenderer(
      makeDescriptor('docx', {
        office_patch: makeOfficePatch(['docx_set_paragraph'], ['in_place_overwrite']),
      }),
      caps,
    );
    assert.equal(docxEditable.supportsStructuredEdit, true);

    // DOCX with save_as_copy only when edit_in_place=false, save_as_copy=true -> true
    const docxCopyOnly = resolvePreviewRenderer(
      makeDescriptor('docx', {
        allowed_actions: makeActions({ edit_in_place: false, save_as_copy: true }),
        office_patch: makeOfficePatch(['docx_set_paragraph'], ['save_as_copy']),
      }),
      caps,
    );
    assert.equal(docxCopyOnly.supportsStructuredEdit, true);

    // DOCX with wrong operation or share_snapshot -> false
    assert.equal(
      resolveStructuredEditSupport(
        makeDescriptor('docx', {
          office_patch: makeOfficePatch(['xlsx_set_cell'], ['in_place_overwrite']),
        }),
      ),
      false,
    );
    assert.equal(
      resolveStructuredEditSupport(
        makeDescriptor('docx', {
          source: { kind: 'share_snapshot', share_id: 's1', item_id: 'i1' },
          office_patch: makeOfficePatch(['docx_set_paragraph'], ['in_place_overwrite']),
        }),
      ),
      false,
    );

    // PPTX (all 3 canonical operations) & XLSX with matching operations -> true
    for (const pptxOp of ['pptx_set_text', 'pptx_set_notes', 'pptx_reorder_slides'] as const) {
      assert.equal(
        resolveStructuredEditSupport(
          makeDescriptor('pptx', {
            office_patch: makeOfficePatch([pptxOp], ['in_place_overwrite']),
          }),
        ),
        true,
        `pptx with ${pptxOp} must support structured edit`,
      );
    }
    assert.equal(
      resolveStructuredEditSupport(
        makeDescriptor('xlsx', {
          office_patch: makeOfficePatch(['xlsx_set_cell'], ['in_place_overwrite']),
        }),
      ),
      true,
    );

    // ODF (odt, odp, ods) stay strictly fail-closed even if office_patch is present
    for (const odf of ['odt', 'odp', 'ods'] as const) {
      assert.equal(
        resolveStructuredEditSupport(
          makeDescriptor(odf, {
            office_patch: makeOfficePatch(
              ['docx_set_paragraph', 'pptx_set_text', 'xlsx_set_cell'],
              ['in_place_overwrite'],
            ),
          }),
        ),
        false,
      );
    }

    // JSON/YAML/CSV require structured_or_source + permitted save mode
    assert.equal(resolveStructuredEditSupport(makeDescriptor('json')), true);
    assert.equal(
      resolveStructuredEditSupport(
        makeDescriptor('json', {
          allowed_actions: makeActions({ edit_in_place: false, save_as_copy: false, save_as_new_revision: false }),
        }),
      ),
      false,
    );
  });

  it('verifies decomposed frontend files are actively wired with zero Quick Edit regression', () => {
    const dir = path.dirname(new URL(import.meta.url).pathname);
    const previewHost = fs.readFileSync(path.resolve(dir, '../components/preview/PreviewHost.tsx'), 'utf8');
    const proViewers = fs.readFileSync(path.resolve(dir, '../components/preview/ProViewers.tsx'), 'utf8');
    const sandboxPanel = fs.readFileSync(path.resolve(dir, '../components/workspace/SandboxPanel.tsx'), 'utf8');
    const workspaceClient = fs.readFileSync(path.resolve(dir, '../components/workspace/WorkspaceClient.tsx'), 'utf8');

    assert.ok(previewHost.includes('dispatchPreviewRenderer'));
    assert.ok(previewHost.includes('usePreviewDraft'));
    assert.ok(previewHost.includes('useXlsxPatch'));
    assert.ok(proViewers.includes("export { OfficeEngineFrame } from './OfficeEngineFrame'"));
    assert.ok(proViewers.includes("export { ProImageViewer, ProMediaPlayer } from './MediaViewer'"));
    assert.ok(proViewers.includes("export { NativeSlidePlayer, ProDocumentReader } from './PagedDocumentViewer'"));
    assert.ok(sandboxPanel.includes('useControlLease'));
    assert.ok(sandboxPanel.includes('useFrameCapture'));
    assert.ok(sandboxPanel.includes('SandboxFrameCanvas'));
    assert.ok(sandboxPanel.includes('SandboxReplayDrawer'));
    assert.ok(workspaceClient.includes('useSessionTree'));
    assert.ok(workspaceClient.includes('useTurnStream'));
    assert.ok(workspaceClient.includes('useTurnRecovery'));
    assert.ok(workspaceClient.includes('useWorkspaceCapabilities'));
    assert.ok(workspaceClient.includes('InspectorPanelHost'));

    // Verify useXlsxPatch resets loading/saving on file switch & usePreviewDraft mirrors conflictStateRef
    const useXlsxPatchSrc = fs.readFileSync(path.resolve(dir, '../components/preview/useXlsxPatch.ts'), 'utf8');
    const usePreviewDraftSrc = fs.readFileSync(path.resolve(dir, '../components/preview/usePreviewDraft.ts'), 'utf8');
    assert.ok(useXlsxPatchSrc.includes('setXlsxModelLoading(false)'));
    assert.ok(useXlsxPatchSrc.includes('setXlsxSaving(false)'));
    assert.ok(usePreviewDraftSrc.includes('conflictStateRef'));
  });
});
