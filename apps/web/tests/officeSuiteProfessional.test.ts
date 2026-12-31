import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {
  CURRENT_PREVIEW_SCHEMA_VERSION,
  DEFAULT_EDIT_MODE_BY_FORMAT,
  DIGEST_KINDS,
  EDITABLE_TEXT_FORMATS,
  EDIT_MODES,
  ISOLATION_TIERS,
  OFFICE_ENGINE_PROVIDERS,
  OFFICE_FALLBACK_POLICIES,
  OFFICE_FORMATS,
  OFFICE_SESSION_MODES,
  PREVIEW_FORMATS,
  PREVIEW_JOB_STATES,
  PREVIEW_REFRESH_STATES,
  PREVIEW_SOURCE_KINDS,
  READONLY_PREVIEW_FORMATS,
  RENDER_MODES,
  SAVE_MODES,
  STORAGE_ALLOWED_OPERATIONS,
  STORAGE_BACKEND_KINDS,
  STORAGE_BACKINGS,
  STORAGE_CONNECTION_STATES,
  TRANSPORT_KINDS,
  WRITABLE_OFFICE_FORMATS,
} from '../lib/preview/contract.ts';
import {
  resolveProfessionalOfficeEditAction,
  resolveUnifiedOfficeEditBackend,
  shouldAutoOpenOfficeEngine,
} from '../lib/preview/officeEditPolicy.ts';
import {
  canAcceptWorkingCopyResult,
  createInitialOfficeSaveState,
  evaluateOfficeExitGuard,
  parseStrictCollaboraBool,
  reduceDocModifiedStatus,
  reduceSaveDispatched,
  reduceSaveDispatchFailed,
  reduceSaveResponse,
  reduceSaveTimedOut,
  reduceSessionClosed,
} from '../lib/preview/officeSessionState.ts';

type OfficeDescInput = Parameters<typeof resolveProfessionalOfficeEditAction>[0];

function makeOfficeDesc(overrides: Record<string, unknown> = {}): OfficeDescInput {
  return {
    source: { kind: 'sandbox_file' as const, session_id: 's1', path: '/mnt/user-data/workspace/demo.pptx' },
    representation: { format: 'pptx' as const },
    allowed_actions: {
      render: true,
      download: true,
      edit_in_place: true,
      save_as_new_revision: false,
      save_as_copy: true,
      present: true,
      convert: false,
    },
    edit_capability: {
      edit_mode: 'office_session' as const,
      save_modes: ['in_place_overwrite' as const],
      max_edit_bytes: 50_000_000,
    },
    office_engine_provider: 'collabora_wopi' as const,
    office_session_url: '/api/tenant/preview/descriptors/pdesc_1/office-session',
    office_patch: {
      schema_version: 1,
      model_url: '/m',
      patch_url: '/p',
      operations: ['pptx_set_text'],
      save_modes: ['in_place_overwrite' as const],
      max_source_bytes: 20_000_000,
      max_patch_bytes: 1_000_000,
      max_operations: 50,
      requires_cas: true,
      version_token: 'v1',
    },
    ...overrides,
  } as unknown as OfficeDescInput;
}

test('resolveProfessionalOfficeEditAction prioritizes WYSIWYG engine and never drops to textarea quick-edit', () => {
  // 1. Mutable sandbox file + configured Collabora engine -> direct WYSIWYG editing
  assert.equal(resolveProfessionalOfficeEditAction(makeOfficeDesc(), { hasSessionId: true }), 'office_engine');
  assert.equal(shouldAutoOpenOfficeEngine(makeOfficeDesc()), true);

  // 2. Immutable delivery_revision + configured Office engine + session -> copy to mutable workspace & edit
  const immutableDelivery = makeOfficeDesc({
    source: { kind: 'delivery_revision', session_id: 's1', revision_id: 'rev_1' },
    allowed_actions: {
      render: true,
      download: true,
      edit_in_place: false,
      save_as_new_revision: true,
      save_as_copy: false,
      present: true,
      convert: false,
    },
    edit_capability: {
      edit_mode: 'none',
      save_modes: ['save_as_new_revision'],
      max_edit_bytes: 50_000_000,
    },
  });
  assert.equal(
    resolveProfessionalOfficeEditAction(immutableDelivery, { hasSessionId: true }),
    'copy_to_workspace_and_edit',
  );
  assert.equal(resolveProfessionalOfficeEditAction(immutableDelivery, { hasSessionId: false }), 'readonly');

  // 3. No Office engine running (only legacy office_patch) -> engine_unavailable, NEVER textarea fallback
  const noEngine = makeOfficeDesc({
    office_session_url: null,
    office_engine_provider: 'minimal_local',
    edit_capability: { edit_mode: 'none', save_modes: [], max_edit_bytes: 0 },
  });
  assert.equal(resolveProfessionalOfficeEditAction(noEngine, { hasSessionId: true }), 'engine_unavailable');
  assert.equal(shouldAutoOpenOfficeEngine(noEngine), false);

  // 4. Shared snapshot -> always readonly, never auto-opens office engine
  const shared = makeOfficeDesc({
    source: { kind: 'share_snapshot', share_id: 'shr_1', item_id: 'it_1' },
  });
  assert.equal(resolveProfessionalOfficeEditAction(shared, { hasSessionId: true }), 'readonly');
  assert.equal(shouldAutoOpenOfficeEngine(shared), false);
});

test('OfficeEngineFrame removes third-party brand chrome and includes opaque loading curtain', () => {
  const frameSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/preview/OfficeEngineFrame.tsx'),
    'utf8',
  );
  assert.match(frameSrc, /hideChromeHeader/);
  assert.match(frameSrc, /office-engine-loading-curtain/);
  assert.match(frameSrc, /Document_Loaded/);
  assert.match(frameSrc, /Doc_ModifiedStatus/);
  assert.match(frameSrc, /uiMode:\s*targetMode === 'edit' \? 'tabbed' : 'compact'/);
  assert.match(frameSrc, /Hide_Menubar/);
  assert.match(frameSrc, /Hide_Ruler/);
  assert.match(frameSrc, /Hide_Sidebar/);
  assert.doesNotMatch(frameSrc, /postCollaboraMessage\(['"]Hide_Button['"]/);
  assert.doesNotMatch(frameSrc, /providerLabel/);
  assert.doesNotMatch(frameSrc, /bg-white/);

  // Veronica minimalist Collabora theme stylesheet overrides legacy orange/green headers & readonly menubar
  const themeCss = fs.readFileSync(
    path.resolve(process.cwd(), '../../deploy/office/veronica-collabora-theme.css'),
    'utf8',
  );
  assert.match(themeCss, /--doc-type:\s*24,\s*24,\s*27/);
  assert.match(themeCss, /--orange1-txt-primary-color/);
  assert.match(themeCss, /--green0-txt-primary-color/);
  assert.match(themeCss, /\.main-nav\.readonly/);
  assert.match(themeCss, /html\[data-veronica-readonly="true"\] \.blinking-cursor/);
  assert.match(themeCss, /html\[data-theme="dark"\]/);
  assert.match(themeCss, /--color-calc-grid:\s*#8c929d/);

  // P1-01 & P1-02 invariants: active edit theme freeze, Collabora in-place live theme sync,
  // separated curtain vs Document_Loaded ready, strict boolean confirmation, and 15s save timeout guard
  assert.match(frameSrc, /sessionProviderRef\.current === 'collabora_wopi'/);
  assert.match(frameSrc, /modeRef\.current === 'edit' \|\|\s*saveStateRef\.current === 'dirty'/);
  assert.match(frameSrc, /Veronica_SetTheme/);
  assert.match(frameSrc, /curtainDismissed/);
  assert.match(frameSrc, /reduceSaveResponse/);
  assert.match(frameSrc, /office-save-error-banner/);
  assert.match(frameSrc, /15000/);

  // Doc-type-aware dark background & deterministic live theme sync:
  // spreadsheets enable dark canvas in Dark Mode while Word/PPT preserve WYSIWYG paper/slide rendering
  const brandingJs = fs.readFileSync(
    path.resolve(process.cwd(), '../../deploy/office/veronica-collabora-branding.js'),
    'utf8',
  );
  assert.match(brandingJs, /isSpreadsheetDoc/);
  assert.match(brandingJs, /darkBackgroundForTheme\.dark\s*=\s*darkVal/);
  assert.match(brandingJs, /darkBackgroundForTheme\.light\s*=\s*'false'/);
  assert.match(brandingJs, /Veronica_SetTheme/);
  assert.match(brandingJs, /setDarkBackground/);
  assert.match(brandingJs, /pageRectangleList/);
  assert.doesNotMatch(brandingJs, /uiMgr\.toggleDarkMode\(/);

  // Unified checkerboard grid backdrop across Image/SVG, Video/Audio, and PDF/Paged viewers
  const mediaViewerSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/preview/MediaViewer.tsx'),
    'utf8',
  );
  const pagedViewerSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/preview/PagedDocumentViewer.tsx'),
    'utf8',
  );
  assert.match(mediaViewerSrc, /export const VERONICA_CHECKERBOARD_STYLE/);
  assert.match(mediaViewerSrc, /data-testid="media-checkerboard-stage"/);
  assert.match(pagedViewerSrc, /VERONICA_CHECKERBOARD_STYLE/);

  // Guard Discard/Cancel and executeOfficeExit while a toolbar save is in flight
  const previewHostSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/preview/PreviewHost.tsx'),
    'utf8',
  );
  assert.match(
    previewHostSrc,
    /disabled=\{pendingOfficeExit\.saveFirst \|\| officeEngineStatus\.saveState === 'saving'\}[\s\S]{0,140}executeOfficeExit\(pendingOfficeExit\.kind\)/,
  );
  assert.match(
    previewHostSrc,
    /executeOfficeExit[\s\S]{0,220}officeEngineStatus\.saveState === 'saving'/,
  );

  // ONLYOFFICE theme reconciles when create-session completes after an in-flight theme toggle
  assert.match(frameSrc, /onlyOfficeReloadSeq/);
  assert.match(frameSrc, /\[session\?\.engine_provider, session\?\.theme, mode, saveState\]/);
});

test('officeSessionState isolates late responses after save timeout and rejects malformed Modified flags (NEW-P1-01, NEW-P2-02)', () => {
  // 1. Strict boolean parsing rejects missing/unknown values
  assert.equal(parseStrictCollaboraBool(true), true);
  assert.equal(parseStrictCollaboraBool('true'), true);
  assert.equal(parseStrictCollaboraBool(false), false);
  assert.equal(parseStrictCollaboraBool('false'), false);
  assert.equal(parseStrictCollaboraBool(undefined), null);
  assert.equal(parseStrictCollaboraBool(''), null);
  assert.equal(parseStrictCollaboraBool('invalid'), null);
  assert.equal(parseStrictCollaboraBool({}), null);

  // 2. Unknown Modified payload must NEVER flip dirty -> saved
  let st = createInitialOfficeSaveState();
  st = reduceDocModifiedStatus(st, true);
  assert.equal(st.saveState, 'dirty');
  st = reduceDocModifiedStatus(st, undefined);
  assert.equal(st.saveState, 'dirty');
  st = reduceDocModifiedStatus(st, 'unknown');
  assert.equal(st.saveState, 'dirty');

  // 3. Save timeout -> user makes newer edit -> late Action_Save_Resp(success=true) MUST NOT mark saved!
  st = reduceSaveDispatched(st);
  assert.equal(st.saveState, 'saving');
  // Modified=false while saving must NOT prematurely flip saving -> saved
  st = reduceDocModifiedStatus(st, false);
  assert.equal(st.saveState, 'saving');
  st = reduceSaveTimedOut(st, 'Save timed out');
  assert.equal(st.saveState, 'dirty');
  assert.equal(st.saveError, 'Save timed out');
  assert.equal(st.sessionSaveCorrelated, false);
  // Newer edit occurs after timeout
  st = reduceDocModifiedStatus(st, true);
  assert.equal(st.saveState, 'dirty');
  // Late confirmation from timed-out save arrives while no save is in flight: MUST stay dirty!
  st = reduceSaveResponse(st, true, 'Save failed');
  assert.equal(st.saveState, 'dirty');

  // 4. Out-of-order save response after timeout: Save A times out -> Edit -> Save B fails -> Save A late succeeds -> MUST stay dirty!
  let stOutOfOrder = createInitialOfficeSaveState();
  stOutOfOrder = reduceDocModifiedStatus(stOutOfOrder, true);
  stOutOfOrder = reduceSaveDispatched(stOutOfOrder);
  stOutOfOrder = reduceSaveTimedOut(stOutOfOrder, 'Save timed out');
  stOutOfOrder = reduceDocModifiedStatus(stOutOfOrder, true);
  stOutOfOrder = reduceSaveDispatched(stOutOfOrder);
  // Save B fails first -> immediately surfaces dirty + error (NEVER swallowed!)
  stOutOfOrder = reduceSaveResponse(stOutOfOrder, false, 'Save B failed');
  assert.equal(stOutOfOrder.saveState, 'dirty');
  assert.equal(stOutOfOrder.saveError, 'Save B failed');
  // Save A late success arrives -> MUST stay dirty with Save B failure preserved!
  stOutOfOrder = reduceSaveResponse(stOutOfOrder, true, 'Save failed');
  assert.equal(stOutOfOrder.saveState, 'dirty');
  assert.equal(stOutOfOrder.saveError, 'Save B failed');

  // 5. Extended 3-save out-of-order case: A times out -> Edit -> B succeeds -> Edit -> C dispatched ->
  //    A's stale success arrives during C -> MUST NOT flip to saved (requires clean reconnect)!
  let st3 = createInitialOfficeSaveState();
  st3 = reduceDocModifiedStatus(st3, true);
  st3 = reduceSaveDispatched(st3);
  st3 = reduceSaveTimedOut(st3, 'Save A timed out');
  st3 = reduceDocModifiedStatus(st3, true);
  st3 = reduceSaveDispatched(st3);
  st3 = reduceSaveResponse(st3, true, 'Save failed', 'Reconnect to verify');
  assert.equal(st3.saveState, 'dirty');
  assert.equal(st3.saveError, 'Reconnect to verify');
  assert.equal(st3.sessionSaveCorrelated, false);
  // User edits again and dispatches Save C; stale A success arrives -> STILL dirty (never false saved!)
  st3 = reduceDocModifiedStatus(st3, true);
  st3 = reduceSaveDispatched(st3);
  st3 = reduceSaveResponse(st3, true, 'Save failed', 'Reconnect to verify');
  assert.equal(st3.saveState, 'dirty');
  assert.equal(st3.saveError, 'Reconnect to verify');
  assert.equal(st3.sessionSaveCorrelated, false);
  // Fresh session after Reconnect & Verify starts correlated and confirms save cleanly
  let stFresh = createInitialOfficeSaveState();
  stFresh = reduceDocModifiedStatus(stFresh, true);
  stFresh = reduceSaveDispatched(stFresh);
  stFresh = reduceSaveResponse(stFresh, true, 'Save failed');
  assert.equal(stFresh.saveState, 'saved');
  assert.equal(stFresh.saveError, null);

  // 6. Modified=false after save failure MUST NOT grant saved!
  let stFailMod = createInitialOfficeSaveState();
  stFailMod = reduceDocModifiedStatus(stFailMod, true);
  stFailMod = reduceSaveDispatched(stFailMod);
  stFailMod = reduceSaveResponse(stFailMod, false, 'Save rejected');
  assert.equal(stFailMod.saveState, 'dirty');
  stFailMod = reduceDocModifiedStatus(stFailMod, false);
  assert.equal(stFailMod.saveState, 'dirty');
  assert.equal(stFailMod.saveError, 'Save rejected');

  // 7. Failed dispatch & session close during save revert to dirty with error preserved
  st = reduceDocModifiedStatus(st, true);
  st = reduceSaveDispatchFailed(st, 'dispatch failed');
  assert.equal(st.saveState, 'dirty');
  assert.equal(st.saveError, 'dispatch failed');
  st = reduceSaveDispatched(st);
  st = reduceSessionClosed(st);
  assert.equal(st.saveState, 'dirty');
});

test('officeSessionState gates all edit exits and stale working-copy completions (NEW-P1-02, NEW-P1-03)', () => {
  assert.equal(evaluateOfficeExitGuard({ inEditMode: false, saveState: 'dirty' }), 'allow');
  assert.equal(evaluateOfficeExitGuard({ inEditMode: true, saveState: 'idle' }), 'allow');
  assert.equal(evaluateOfficeExitGuard({ inEditMode: true, saveState: 'saved' }), 'allow');
  assert.equal(evaluateOfficeExitGuard({ inEditMode: true, saveState: 'dirty' }), 'confirm_dirty');
  assert.equal(evaluateOfficeExitGuard({ inEditMode: true, saveState: 'saving' }), 'block_saving');

  assert.equal(
    canAcceptWorkingCopyResult({
      requestSeq: 2,
      currentSeq: 2,
      originDescriptorId: 'desc_A',
      currentDescriptorId: 'desc_A',
      originSessionId: 'sess_1',
      currentSessionId: 'sess_1',
    }),
    true,
  );
  // Switched to document B while copy for A was in flight -> rejected
  assert.equal(
    canAcceptWorkingCopyResult({
      requestSeq: 2,
      currentSeq: 3,
      originDescriptorId: 'desc_A',
      currentDescriptorId: 'desc_B',
      originSessionId: 'sess_1',
      currentSessionId: 'sess_1',
    }),
    false,
  );
  // Switched session -> rejected
  assert.equal(
    canAcceptWorkingCopyResult({
      requestSeq: 2,
      currentSeq: 2,
      originDescriptorId: 'desc_A',
      currentDescriptorId: 'desc_A',
      originSessionId: 'sess_1',
      currentSessionId: 'sess_2',
    }),
    false,
  );
});

test('WRITABLE_OFFICE_FORMATS includes all 6 Office formats (OOXML + ODF) and officeEditPolicy enables ODF office_session editing', () => {
  assert.deepEqual([...WRITABLE_OFFICE_FORMATS], ['docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods']);
  assert.deepEqual([...WRITABLE_OFFICE_FORMATS], [...OFFICE_FORMATS]);

  // Single source of truth: officeEditPolicy imports WRITABLE_OFFICE_FORMATS from contract.ts
  const policySrc = fs.readFileSync(
    path.resolve(process.cwd(), 'lib/preview/officeEditPolicy.ts'),
    'utf8',
  );
  assert.match(policySrc, /WRITABLE_OFFICE_FORMATS[\s\S]{0,80}from\s+['"]\.\/contract\.ts['"]/);
  assert.doesNotMatch(policySrc, /new Set\(\['docx',\s*'pptx',\s*'xlsx'\]\)/);

  for (const odf of ['odt', 'odp', 'ods'] as const) {
    // 1. Mutable sandbox ODF + configured Collabora/ONLYOFFICE -> direct office_engine editing
    const mutableOdf = makeOfficeDesc({
      source: { kind: 'sandbox_file', session_id: 's1', path: `/mnt/user-data/workspace/demo.${odf}` },
      representation: { format: odf },
      office_patch: null,
    });
    assert.equal(
      resolveProfessionalOfficeEditAction(mutableOdf, { hasSessionId: true }),
      'office_engine',
      `${odf} mutable sandbox file with office_session must resolve to office_engine`,
    );
    assert.equal(
      resolveUnifiedOfficeEditBackend(mutableOdf),
      'office_engine',
      `${odf} unified edit backend must resolve to office_engine when office_session is permitted`,
    );
    assert.equal(shouldAutoOpenOfficeEngine(mutableOdf), true);

    // 2. Immutable delivery_revision ODF + Office engine + active session -> copy to workspace & edit
    const deliveryOdf = makeOfficeDesc({
      source: { kind: 'delivery_revision', session_id: 's1', revision_id: 'rev_1' },
      representation: { format: odf },
      allowed_actions: {
        render: true,
        download: true,
        edit_in_place: false,
        save_as_new_revision: true,
        save_as_copy: false,
        present: odf === 'odp',
        convert: false,
      },
      edit_capability: {
        edit_mode: 'none',
        save_modes: ['save_as_new_revision'],
        max_edit_bytes: 50_000_000,
      },
      office_patch: null,
    });
    assert.equal(
      resolveProfessionalOfficeEditAction(deliveryOdf, { hasSessionId: true }),
      'copy_to_workspace_and_edit',
    );
    assert.equal(
      resolveProfessionalOfficeEditAction(deliveryOdf, { hasSessionId: false }),
      'readonly',
    );

    // 3. ODF with write intent but no Office engine running -> engine_unavailable (and native_ooxml stays disabled)
    const noEngineOdf = makeOfficeDesc({
      source: { kind: 'sandbox_file', session_id: 's1', path: `/mnt/user-data/workspace/demo.${odf}` },
      representation: { format: odf },
      office_session_url: null,
      office_engine_provider: 'minimal_local',
      edit_capability: { edit_mode: 'none', save_modes: [], max_edit_bytes: 0 },
    });
    assert.equal(
      resolveProfessionalOfficeEditAction(noEngineOdf, { hasSessionId: true }),
      'engine_unavailable',
    );
    assert.equal(
      resolveUnifiedOfficeEditBackend(noEngineOdf),
      'none',
      `${odf} must NOT fall back to native_ooxml structured patch`,
    );

    // 4. Shared snapshot ODF -> strictly readonly
    const sharedOdf = makeOfficeDesc({
      source: { kind: 'share_snapshot', share_id: 'shr_1', item_id: 'it_1' },
      representation: { format: odf },
      office_patch: null,
    });
    assert.equal(resolveProfessionalOfficeEditAction(sharedOdf, { hasSessionId: true }), 'readonly');
    assert.equal(resolveUnifiedOfficeEditBackend(sharedOdf), 'none');
    assert.equal(shouldAutoOpenOfficeEngine(sharedOdf), false);
  }
});

test('PreviewPolicyCard consumes canonical contract format partitions and renders CircleHelp Radix Tooltip with bilingual reasons for all 5 read-only formats', () => {
  const cardSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/admin/PreviewPolicyCard.tsx'),
    'utf8',
  );

  // Single source of truth: PreviewPolicyCard consumes EDITABLE_TEXT_FORMATS & ReadonlyPreviewFormat from contract.ts
  assert.match(cardSrc, /\bEDITABLE_TEXT_FORMATS\b[\s\S]{0,400}from\s+['"]@\/lib\/preview\/contract['"]/);
  assert.match(cardSrc, /\bReadonlyPreviewFormat\b[\s\S]{0,200}from\s+['"]@\/lib\/preview\/contract['"]/);
  assert.doesNotMatch(cardSrc, /\bconst\s+EDITABLE_FORMATS\s*=/);
  assert.doesNotMatch(cardSrc, /\btype\s+ReadonlyPreviewFormat\s*=/);

  // Verify exact partition: 9 editable text + 6 writable Office + 5 read-only = 20 total PREVIEW_FORMATS
  const editableTextSet = new Set<string>(EDITABLE_TEXT_FORMATS);
  const writableOfficeSet = new Set<string>(WRITABLE_OFFICE_FORMATS);
  const readonlyFormats = PREVIEW_FORMATS.filter(
    (fmt) => !editableTextSet.has(fmt) && !writableOfficeSet.has(fmt),
  );
  assert.deepEqual(readonlyFormats, [...READONLY_PREVIEW_FORMATS]);
  assert.equal(PREVIEW_FORMATS.length - readonlyFormats.length, 15);
  const expectedReadonlyFormats = READONLY_PREVIEW_FORMATS;

  // Radix Tooltip + CircleHelp wiring (Portal-rendered, single TooltipProvider around format table)
  assert.match(cardSrc, /import[\s\S]{0,160}\bCircleHelp\b[\s\S]{0,160}from\s+['"]lucide-react['"]/);
  assert.match(
    cardSrc,
    /import[\s\S]{0,160}\bTooltip\b[\s\S]{0,160}\bTooltipContent\b[\s\S]{0,160}\bTooltipProvider\b[\s\S]{0,160}\bTooltipTrigger\b[\s\S]{0,160}from\s+['"]@\/components\/ui\/tooltip['"]/,
  );
  assert.match(cardSrc, /<TooltipProvider\s+delayDuration=\{150\}>/);
  assert.match(cardSrc, /data-testid=\{`readonly-reason-\$\{fmt\}`\}/);
  assert.match(cardSrc, /aria-label=\{/);
  assert.match(cardSrc, /<CircleHelp\s+className="size-3\.5"/);
  assert.match(cardSrc, /<TooltipContent[^>]*max-w-xs text-left leading-relaxed/);
  const tooltipSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/ui/tooltip.tsx'),
    'utf8',
  );
  assert.match(tooltipSrc, /TooltipPrimitive\.Portal/);

  // Hint copy reflects 6 Office formats for Collabora/ONLYOFFICE and OOXML for native local editing
  assert.match(cardSrc, /DOCX\/PPTX\/XLSX\/ODT\/ODP\/ODS/);
  assert.match(cardSrc, /DOCX\/PPTX\/XLSX/);

  // Dedicated bilingual explanations for all 5 genuinely non-editable formats
  const expectedSnippets: Record<(typeof expectedReadonlyFormats)[number], { zh: string; en: string }> = {
    image: {
      zh: '位图图片暂未内置像素级编辑器；支持高清缩放预览、加密批注与受控下载。',
      en: 'Raster images have no built-in pixel editor; supports zoom preview, encrypted annotations, and governed download.',
    },
    pdf: {
      zh: 'PDF 为固定版式文档，暂不支持直接改写原 PDF 文件流；支持隔离分页预览、加密批注与受控下载。',
      en: 'PDF is a fixed-layout format and cannot be rewritten in place; supports isolated page preview, encrypted annotations, and governed download.',
    },
    video: {
      zh: '视频文件暂未内置在线剪辑器；支持分段流式播放与受控下载。',
      en: 'Video files have no built-in online editor; supports range streaming playback and governed download.',
    },
    audio: {
      zh: '音频文件暂未内置在线剪辑器；支持分段流式播放与受控下载。',
      en: 'Audio files have no built-in online editor; supports range streaming playback and governed download.',
    },
    binary: {
      zh: '通用二进制文件结构不透明，无法安全进行在线文本或文档编辑；支持受控下载。',
      en: 'Opaque binary files have no editable text or document structure; governed download only.',
    },
  };
  for (const fmt of expectedReadonlyFormats) {
    assert.ok(
      cardSrc.includes(expectedSnippets[fmt].zh),
      `PreviewPolicyCard must include zh read-only explanation for ${fmt}`,
    );
    assert.ok(
      cardSrc.includes(expectedSnippets[fmt].en),
      `PreviewPolicyCard must include en read-only explanation for ${fmt}`,
    );
  }

  // Zero broad transition-all and zero internal blueprint/boundary jargon in PreviewPolicyCard
  assert.equal(cardSrc.includes('transition-all'), false, 'PreviewPolicyCard must not use transition-all');
  const strippedCard = cardSrc
    .replace(/\{\/\*[\s\S]*?\*\/\}/g, '')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/^\s*\/\/.*$/gm, '');
  assert.doesNotMatch(
    strippedCard,
    /\b(?:BP0[1-9](?:R\d+)?|B0[78]|Boundary-4|CT\d{2,3}|CAP-\d{2})\b/i,
    'PreviewPolicyCard user-visible copy must contain zero internal jargon',
  );
});

test('Python <-> TypeScript preview contract parity: all shared enum tuples, schema version, DEFAULT_EDIT_MODE_BY_FORMAT, and disjoint format partition stay locked in sync', () => {
  const repoRoot = path.resolve(import.meta.dirname, '..', '..', '..');
  const pySrc = fs.readFileSync(path.join(repoRoot, 'src/veronica/preview_contract.py'), 'utf8');

  const parsePythonTuple = (name: string): string[] => {
    const re = new RegExp(`^${name}:\\s*Tuple\\[str,\\s*\\.\\.\\.\\]\\s*=\\s*\\(([\\s\\S]*?)\\)`, 'm');
    const match = re.exec(pySrc);
    assert.ok(match, `Expected Python tuple ${name} in src/veronica/preview_contract.py`);
    return Array.from(match[1].matchAll(/'([^']+)'/g), (m) => m[1]);
  };

  const parsePythonStringMapping = (name: string): Record<string, string> => {
    const re = new RegExp(`^${name}:\\s*Mapping\\[str,\\s*str\\]\\s*=\\s*\\{([\\s\\S]*?)\\}`, 'm');
    const match = re.exec(pySrc);
    assert.ok(match, `Expected Python mapping ${name} in src/veronica/preview_contract.py`);
    return Object.fromEntries(
      Array.from(match[1].matchAll(/'([^']+)'\s*:\s*'([^']+)'/g), (m) => [m[1], m[2]] as const),
    );
  };

  // Schema version lock
  const schemaVersionMatch = /^CURRENT_PREVIEW_SCHEMA_VERSION\s*=\s*(\d+)/m.exec(pySrc);
  assert.ok(schemaVersionMatch, 'Expected CURRENT_PREVIEW_SCHEMA_VERSION in src/veronica/preview_contract.py');
  assert.equal(CURRENT_PREVIEW_SCHEMA_VERSION, Number(schemaVersionMatch[1]));

  // All 19 shared enum tuples between src/veronica/preview_contract.py and apps/web/lib/preview/contract.ts
  const sharedTuples: ReadonlyArray<readonly [string, readonly string[]]> = [
    ['PREVIEW_SOURCE_KINDS', PREVIEW_SOURCE_KINDS],
    ['PREVIEW_FORMATS', PREVIEW_FORMATS],
    ['TRANSPORT_KINDS', TRANSPORT_KINDS],
    ['ISOLATION_TIERS', ISOLATION_TIERS],
    ['EDIT_MODES', EDIT_MODES],
    ['OFFICE_FORMATS', OFFICE_FORMATS],
    ['WRITABLE_OFFICE_FORMATS', WRITABLE_OFFICE_FORMATS],
    ['OFFICE_ENGINE_PROVIDERS', OFFICE_ENGINE_PROVIDERS],
    ['OFFICE_FALLBACK_POLICIES', OFFICE_FALLBACK_POLICIES],
    ['OFFICE_SESSION_MODES', OFFICE_SESSION_MODES],
    ['SAVE_MODES', SAVE_MODES],
    ['PREVIEW_JOB_STATES', PREVIEW_JOB_STATES],
    ['PREVIEW_REFRESH_STATES', PREVIEW_REFRESH_STATES],
    ['STORAGE_BACKEND_KINDS', STORAGE_BACKEND_KINDS],
    ['STORAGE_CONNECTION_STATES', STORAGE_CONNECTION_STATES],
    ['STORAGE_ALLOWED_OPERATIONS', STORAGE_ALLOWED_OPERATIONS],
    ['STORAGE_BACKINGS', STORAGE_BACKINGS],
    ['RENDER_MODES', RENDER_MODES],
    ['DIGEST_KINDS', DIGEST_KINDS],
  ];
  for (const [name, tsTuple] of sharedTuples) {
    assert.deepEqual([...tsTuple], parsePythonTuple(name), `Python <-> TS enum drift detected for ${name}`);
  }

  // Exact DEFAULT_EDIT_MODE_BY_FORMAT parity
  const pyDefaultEditModes = parsePythonStringMapping('DEFAULT_EDIT_MODE_BY_FORMAT');
  assert.deepEqual({ ...DEFAULT_EDIT_MODE_BY_FORMAT }, pyDefaultEditModes);

  // Canonical disjoint partition invariant: EDITABLE_TEXT_FORMATS ⊔ WRITABLE_OFFICE_FORMATS ⊔ READONLY_PREVIEW_FORMATS === PREVIEW_FORMATS
  const editableTextSet = new Set<string>(EDITABLE_TEXT_FORMATS);
  const writableOfficeSet = new Set<string>(WRITABLE_OFFICE_FORMATS);
  const readonlySet = new Set<string>(READONLY_PREVIEW_FORMATS);
  for (const fmt of editableTextSet) {
    assert.equal(writableOfficeSet.has(fmt), false, `${fmt} overlaps EDITABLE_TEXT_FORMATS and WRITABLE_OFFICE_FORMATS`);
    assert.equal(readonlySet.has(fmt), false, `${fmt} overlaps EDITABLE_TEXT_FORMATS and READONLY_PREVIEW_FORMATS`);
  }
  for (const fmt of writableOfficeSet) {
    assert.equal(readonlySet.has(fmt), false, `${fmt} overlaps WRITABLE_OFFICE_FORMATS and READONLY_PREVIEW_FORMATS`);
  }
  const combined = [...EDITABLE_TEXT_FORMATS, ...WRITABLE_OFFICE_FORMATS, ...READONLY_PREVIEW_FORMATS];
  assert.equal(combined.length, PREVIEW_FORMATS.length);
  assert.deepEqual(new Set(combined), new Set<string>(PREVIEW_FORMATS));

  // EDITABLE_TEXT_FORMATS aligns 1:1 with non-'none' entries in Python DEFAULT_EDIT_MODE_BY_FORMAT
  const pyEditableTextFormats = PREVIEW_FORMATS.filter((fmt) => pyDefaultEditModes[fmt] !== 'none');
  assert.deepEqual([...EDITABLE_TEXT_FORMATS], pyEditableTextFormats);
});

test('FileTypeIcon parity: workspace preview surfaces and policy table all use monochrome FileTypeIcon with zero drifting colored file icons', () => {
  const canonicalIconSurfaces = [
    'components/admin/PreviewPolicyCard.tsx',
    'components/workspace/FilePreviewPane.tsx',
    'components/preview/PreviewHost.tsx',
    'components/preview/MediaViewer.tsx',
    'components/preview/PagedDocumentViewer.tsx',
    'components/workspace/ArtifactsPanel.tsx',
    'components/workspace/SandboxFilesExplorer.tsx',
    'components/workspace/WorkspaceClient.tsx',
  ] as const;

  const driftingColoredIconPatterns: ReadonlyArray<readonly [string, RegExp]> = [
    ['FileArchive with amber tint', /FileArchive[^\n]*text-amber/],
    ['Film with violet tint', /Film[^\n]*text-violet/],
    ['FileAudio with fuchsia tint', /FileAudio[^\n]*text-fuchsia/],
    ['FileText with rose tint', /FileText[^\n]*text-rose/],
  ];

  for (const relPath of canonicalIconSurfaces) {
    const src = fs.readFileSync(path.resolve(process.cwd(), relPath), 'utf8');
    assert.match(
      src,
      /import\s*\{[^}]*\bFileTypeIcon\b[^}]*\}\s*from\s+['"]@\/components\/preview\/FileTypeIcon['"]/,
      `${relPath} must import FileTypeIcon from @/components/preview/FileTypeIcon`,
    );
    assert.match(
      src,
      /<FileTypeIcon\b/,
      `${relPath} must render <FileTypeIcon>`,
    );
    for (const [label, pattern] of driftingColoredIconPatterns) {
      assert.doesNotMatch(
        src,
        pattern,
        `${relPath} must not contain drifting colored icon (${label})`,
      );
    }
  }

  // Also sweep every preview viewer under components/preview/ for zero drifting colored file icons
  const previewDir = path.resolve(process.cwd(), 'components/preview');
  for (const entry of fs.readdirSync(previewDir)) {
    if (!entry.endsWith('.tsx')) continue;
    const src = fs.readFileSync(path.join(previewDir, entry), 'utf8');
    for (const [label, pattern] of driftingColoredIconPatterns) {
      assert.doesNotMatch(
        src,
        pattern,
        `components/preview/${entry} must not contain drifting colored icon (${label})`,
      );
    }
  }

  // Open document tabs in WorkspaceClient render <FileTypeIcon> matching sidebar preview icons
  const workspaceSrc = fs.readFileSync(
    path.resolve(process.cwd(), 'components/workspace/WorkspaceClient.tsx'),
    'utf8',
  );
  assert.match(
    workspaceSrc,
    /openDocTabs\.map\(\(docTab\)\s*=>[\s\S]{0,1500}<FileTypeIcon\s+filename=\{docTab\.title\}/,
    'WorkspaceClient openDocTabs must render <FileTypeIcon filename={docTab.title}> inside open document tab buttons',
  );
});
