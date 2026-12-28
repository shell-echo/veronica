import { describe, it } from 'node:test';
import assert from 'node:assert/strict';

import {
  applyXlsxCellDraft,
  buildNonCollidingCopyFilename,
  buildXlsxPatchOperation,
  cancelXlsxCellEditSession,
  createEmptyXlsxEditHistory,
  exceedsExcelNumericPrecision,
  isValidXlsxNumberString,
  isXlsxCellDraftDirty,
  resolveInitialXlsxCellType,
  resolveOfficePatchSaveMode,
  revertXlsxCellEdit,
  undoXlsxEditHistory,
} from '../lib/preview/xlsxEditHelpers.ts';
import {
  classifyDocxParagraphVariant,
  estimateParagraphRows,
  isOfficeEditSaveAsOnly,
  moveSpreadsheetSelection,
  resolveUnifiedOfficeEditBackend,
} from '../lib/preview/officeEditPolicy.ts';
import { findGatedToolsForTenantRoute } from '../studio.policy.ts';

describe('Wave 1 P0-09 XLSX edit helpers', () => {
  it('inherits original cell type and defaults empty cells to string without regex coercion', () => {
    assert.equal(resolveInitialXlsxCellType(undefined), 'string');
    assert.equal(resolveInitialXlsxCellType({ raw_type: 'empty' }), 'string');
    assert.equal(resolveInitialXlsxCellType({ raw_type: 'string' }), 'string');
    assert.equal(resolveInitialXlsxCellType({ raw_type: 'number' }), 'number');
    assert.equal(resolveInitialXlsxCellType({ raw_type: 'boolean' }), 'boolean');

    // Leading-zero IDs, 64-bit IDs, "true", and whitespace-only strings stay string verbatim
    for (const rawInput of ['001234', '9007199254740993', 'true', '   ']) {
      const built = buildXlsxPatchOperation({
        sheet_r_id: 'rId1',
        cell_ref: 'A1',
        rawInput,
        valueType: 'string',
        expected_sha256: 'sha',
      });
      assert.equal(built.ok, true);
      if (built.ok) {
        assert.equal(built.op.value_type, 'string');
        assert.equal(built.op.value, rawInput);
      }
    }
  });

  it('validates numeric literals strictly, submits decimal strings, and flags >15-digit Excel precision', () => {
    assert.equal(isValidXlsxNumberString('42'), true);
    assert.equal(isValidXlsxNumberString('-0.5'), true);
    assert.equal(isValidXlsxNumberString('9007199254740993'), true);
    assert.equal(isValidXlsxNumberString('1_000'), false);
    assert.equal(isValidXlsxNumberString('+100'), false);
    assert.equal(isValidXlsxNumberString('001234'), false);
    assert.equal(isValidXlsxNumberString('NaN'), false);
    assert.equal(isValidXlsxNumberString('Infinity'), false);
    assert.equal(isValidXlsxNumberString('1e400'), false);

    assert.equal(exceedsExcelNumericPrecision('12345.67'), false);
    assert.equal(exceedsExcelNumericPrecision('9007199254740993'), true);

    const builtNum = buildXlsxPatchOperation({
      sheet_r_id: 'rId1',
      cell_ref: 'B1',
      rawInput: '9007199254740993',
      valueType: 'number',
      expected_sha256: 'sha',
    });
    assert.equal(builtNum.ok, true);
    if (builtNum.ok) {
      assert.equal(builtNum.op.value_type, 'number');
      assert.equal(typeof builtNum.op.value, 'string');
      assert.equal(builtNum.op.value, '9007199254740993');
    }

    const badNum = buildXlsxPatchOperation({
      sheet_r_id: 'rId1',
      cell_ref: 'B1',
      rawInput: '1_000',
      valueType: 'number',
      expected_sha256: 'sha',
    });
    assert.equal(badNum.ok, false);
  });

  it('tracks dirty state across both value and type and preserves whitespace-only strings', () => {
    assert.equal(
      isXlsxCellDraftDirty({ rawInput: '   ', valueType: 'string' }, undefined),
      true,
    );
    assert.equal(
      isXlsxCellDraftDirty({ rawInput: '', valueType: 'string' }, undefined),
      false,
    );
    assert.equal(
      isXlsxCellDraftDirty({ rawInput: '42', valueType: 'number' }, { raw_type: 'string', display: '42' }),
      true,
    );
    assert.equal(
      isXlsxCellDraftDirty({ rawInput: '42', valueType: 'string' }, { raw_type: 'string', display: '42' }),
      false,
    );
  });

  it('generates non-colliding copy filenames and respects explicit save modes', () => {
    const fixedDate = new Date('2026-12-26T23:15:00Z');
    assert.equal(
      buildNonCollidingCopyFilename('budget.xlsx', fixedDate, 'ab12'),
      'budget.copy-20261226-231500-ab12.xlsx',
    );
    assert.equal(
      resolveOfficePatchSaveMode(['in_place_overwrite', 'save_as_copy'], 'save_as_copy'),
      'save_as_copy',
    );
    assert.equal(
      resolveOfficePatchSaveMode(['save_as_copy'], 'in_place_overwrite'),
      'save_as_copy',
    );
  });
});

describe('Wave 1 P0-10 Phase B HITL route gating', () => {
  const gated = ['sandbox.takeover', 'sandbox.files.write', 'sandbox.exec'];

  it('gates computer connection mode switch to control or takeover=true (POST & PATCH)', () => {
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's1', 'computer', 'connections', 'c1', 'mode'],
        { access_mode: 'control' },
        gated,
      ),
      ['sandbox.takeover'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'PATCH',
        ['agent', 'sessions', 's1', 'computer', 'connections', 'c1', 'mode'],
        { access_mode: 'control' },
        gated,
      ),
      ['sandbox.takeover'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's1', 'computer', 'connections', 'c1', 'mode'],
        { access_mode: 'view', takeover: true },
        gated,
      ),
      ['sandbox.takeover'],
    );
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's1', 'computer', 'connections', 'c1', 'mode'],
        { access_mode: 'view', release_lease: true },
        gated,
      ),
      [],
    );
  });

  it('gates POST computer/control acquisition while leaving 30s renewal and uploads intact', () => {
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's1', 'computer', 'control'],
        { slot: 'coding', ttl_seconds: 30, force: true },
        gated,
      ),
      ['sandbox.takeover'],
    );
    // 30s control lease renewal MUST NOT be gated
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's1', 'computer', 'control', 'cl-1', 'renew'],
        { ttl_seconds: 30 },
        gated,
      ),
      [],
    );
    // Chunked uploads remain gated by sandbox.files.write
    assert.deepEqual(
      findGatedToolsForTenantRoute(
        'POST',
        ['agent', 'sessions', 's1', 'uploads'],
        { filename: 'a.txt' },
        gated,
      ),
      ['sandbox.files.write'],
    );
  });
});

describe('Unified Office editing policy & interaction helpers (no Quick Edit split)', () => {
  const baseOfficeDesc = (overrides: Record<string, unknown> = {}) => ({
    source: { kind: 'sandbox_file' as const, session_id: 's1', path: '/mnt/user-data/workspace/report.docx' },
    representation: { format: 'docx' as const },
    allowed_actions: { edit_in_place: true },
    edit_capability: { edit_mode: 'office_session' as const },
    office_session_url: '/api/tenant/preview/descriptors/d1/office-session',
    office_patch: {
      model_url: '/api/tenant/preview/descriptors/d1/office-edit-model',
      patch_url: '/api/tenant/preview/descriptors/d1/office-patch',
      operations: ['docx_set_paragraph'],
      save_modes: ['in_place_overwrite', 'save_as_copy'] as ('in_place_overwrite' | 'save_as_copy')[],
      max_source_bytes: 1024 * 1024,
      max_patch_bytes: 256 * 1024,
      max_operations: 50,
    },
    ...overrides,
  });

  it('selects a single unified edit backend (office_engine when enabled, native_ooxml otherwise, none for share/readonly)', () => {
    // Both engine & native patch available -> ONE entry routing to office_engine
    assert.equal(
      resolveUnifiedOfficeEditBackend(baseOfficeDesc() as never),
      'office_engine',
    );
    // Zero-external-dependency deployment (no office_session_url) -> native_ooxml
    assert.equal(
      resolveUnifiedOfficeEditBackend(
        baseOfficeDesc({ office_session_url: null, edit_capability: { edit_mode: 'none' } }) as never,
      ),
      'native_ooxml',
    );
    // Immutable delivery revision (edit_in_place: false, save_as_new_revision only) -> native_ooxml save-as-only
    const deliveryDesc = baseOfficeDesc({
      allowed_actions: { edit_in_place: false },
      office_patch: {
        ...baseOfficeDesc().office_patch,
        save_modes: ['save_as_new_revision'],
      },
    });
    const deliveryBackend = resolveUnifiedOfficeEditBackend(deliveryDesc as never);
    assert.equal(deliveryBackend, 'native_ooxml');
    assert.equal(isOfficeEditSaveAsOnly(deliveryDesc as never, deliveryBackend), true);
    assert.equal(isOfficeEditSaveAsOnly(baseOfficeDesc() as never, 'office_engine'), false);

    // Share snapshots and non-office formats never expose Office edit
    assert.equal(
      resolveUnifiedOfficeEditBackend(
        baseOfficeDesc({ source: { kind: 'share_snapshot', share_id: 'sh1', item_id: 'i1' } }) as never,
      ),
      'none',
    );
    assert.equal(
      resolveUnifiedOfficeEditBackend(
        baseOfficeDesc({ representation: { format: 'pdf' } }) as never,
      ),
      'none',
    );
    // Read-only Office file without engine edit or patch -> none
    assert.equal(
      resolveUnifiedOfficeEditBackend(
        baseOfficeDesc({
          allowed_actions: { edit_in_place: false },
          office_patch: null,
        }) as never,
      ),
      'none',
    );
  });

  it('supports keyboard spreadsheet navigation with row/col wrapping and clamping', () => {
    const bounds = { maxRow: 3, maxCol: 2 };
    assert.deepEqual(moveSpreadsheetSelection(null, 'down', bounds), { row: 1, col: 1 });
    assert.deepEqual(moveSpreadsheetSelection({ row: 1, col: 1 }, 'up', bounds), { row: 1, col: 1 });
    assert.deepEqual(moveSpreadsheetSelection({ row: 1, col: 1 }, 'down', bounds), { row: 2, col: 1 });
    assert.deepEqual(moveSpreadsheetSelection({ row: 1, col: 2 }, 'tab', bounds), { row: 2, col: 1 });
    assert.deepEqual(moveSpreadsheetSelection({ row: 2, col: 1 }, 'shift-tab', bounds), { row: 1, col: 2 });
    assert.deepEqual(moveSpreadsheetSelection({ row: 3, col: 2 }, 'tab', bounds), { row: 3, col: 2 });
    assert.deepEqual(moveSpreadsheetSelection({ row: 2, col: 2 }, 'enter', bounds), { row: 3, col: 2 });
  });

  it('classifies DOCX paragraph styles cleanly and estimates readable canvas rows', () => {
    assert.equal(classifyDocxParagraphVariant('Title'), 'title');
    assert.equal(classifyDocxParagraphVariant('Heading1'), 'h1');
    assert.equal(classifyDocxParagraphVariant('Heading 2'), 'h2');
    assert.equal(classifyDocxParagraphVariant('Heading3'), 'h3');
    assert.equal(classifyDocxParagraphVariant('ListParagraph'), 'list');
    assert.equal(classifyDocxParagraphVariant('Quote'), 'quote');
    assert.equal(classifyDocxParagraphVariant('Normal'), 'body');
    assert.ok(estimateParagraphRows('Short title', 'title') >= 1);
    assert.ok(estimateParagraphRows('a'.repeat(240), 'body') >= 4);
  });

  it('removes separate Quick Edit and dual Pro Engine buttons from Office preview components', async () => {
    const fs = await import('node:fs');
    const path = await import('node:path');
    const dir = path.dirname(new URL(import.meta.url).pathname);
    const hostSrc = fs.readFileSync(path.resolve(dir, '../components/preview/PreviewHost.tsx'), 'utf8');
    const viewersSrc = fs.readFileSync(path.resolve(dir, '../components/preview/ProViewers.tsx'), 'utf8');
    const pagedSrc = fs.readFileSync(path.resolve(dir, '../components/preview/PagedDocumentViewer.tsx'), 'utf8');
    const officeFrameSrc = fs.readFileSync(path.resolve(dir, '../components/preview/OfficeEngineFrame.tsx'), 'utf8');
    const mediaSrc = fs.readFileSync(path.resolve(dir, '../components/preview/MediaViewer.tsx'), 'utf8');
    const allViewersSrc = [viewersSrc, pagedSrc, officeFrameSrc, mediaSrc].join('\n');

    for (const forbidden of ['快速编辑', '快捷编辑', 'Quick Edit', '专业排版编辑', 'Pro Layout Editor', '专业表格引擎', 'Pro Engine', 'native-office-quick-editor']) {
      assert.equal(hostSrc.includes(forbidden), false, `PreviewHost.tsx must not contain ${forbidden}`);
      assert.equal(allViewersSrc.includes(forbidden), false, `Preview viewer components must not contain ${forbidden}`);
    }
    assert.ok(hostSrc.includes('preview-office-edit-btn'));
    assert.ok(pagedSrc.includes('office-document-editor'));
    assert.ok(hostSrc.includes('e.nativeEvent.isComposing'), 'PreviewHost.tsx must guard XLSX keyboard handlers against IME composition');
    assert.equal(hostSrc.includes('setXlsxUndoStack'), false, 'PreviewHost.tsx must use atomic XlsxEditHistoryState without nested setState');
  });

  it('recovers writable cell type after clearing (Delete -> type) and maintains pure atomic undo/cancel history', () => {
    const origCell = { raw_type: 'number' as const, display: '42', expected_sha256: 'sha-orig' };
    let h = createEmptyXlsxEditHistory();

    // 1. Press Delete -> sets valueType to empty and records 1 undo snapshot
    h = applyXlsxCellDraft(h, {
      sheetRId: 'rId1',
      cellRef: 'B2',
      rawInput: '',
      originalCell: origCell,
      emptyCellSha256: 'sha-empty',
      explicitType: 'empty',
      pushUndo: true,
    });
    assert.equal(h.present['rId1:B2']?.valueType, 'empty');
    assert.equal(h.present['rId1:B2']?.rawInput, '');
    assert.equal(h.past.length, 1);

    // 2. Type '9' directly into the previously cleared cell -> MUST recover writable type ('number') and accept '9'
    const snapPresent = { ...h.present };
    const snapPastLen = h.past.length;
    h = applyXlsxCellDraft(h, {
      sheetRId: 'rId1',
      cellRef: 'B2',
      rawInput: '9',
      originalCell: origCell,
      emptyCellSha256: 'sha-empty',
      pushUndo: true,
    });
    assert.equal(h.present['rId1:B2']?.valueType, 'number');
    assert.equal(h.present['rId1:B2']?.rawInput, '9');
    assert.equal(h.past.length, 2);

    // 3. Escape cancels the inline session and pops its undo entry cleanly
    h = cancelXlsxCellEditSession(h, snapPresent, snapPastLen);
    assert.equal(h.present['rId1:B2']?.valueType, 'empty');
    assert.equal(h.past.length, 1);

    // 4. Typing into a cleared originally-empty cell recovers 'string' type verbatim (preserving leading zeros)
    let h2 = createEmptyXlsxEditHistory();
    h2 = applyXlsxCellDraft(h2, {
      sheetRId: 'rId1',
      cellRef: 'C3',
      rawInput: '00123',
      originalCell: undefined,
      emptyCellSha256: 'sha-empty',
      pushUndo: true,
    });
    assert.equal(h2.present['rId1:C3']?.valueType, 'string');
    assert.equal(h2.present['rId1:C3']?.rawInput, '00123');

    // Revert cell pushes 1 undo step, and undo restores it cleanly
    h2 = revertXlsxCellEdit(h2, 'rId1:C3');
    assert.equal(h2.present['rId1:C3'], undefined);
    assert.equal(h2.past.length, 2);

    h2 = undoXlsxEditHistory(h2);
    assert.equal(h2.present['rId1:C3']?.rawInput, '00123');
    assert.equal(h2.past.length, 1);

    h2 = undoXlsxEditHistory(h2);
    assert.equal(h2.present['rId1:C3'], undefined);
    assert.equal(h2.past.length, 0);
  });
});
