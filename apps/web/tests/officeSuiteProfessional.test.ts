import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {
  resolveProfessionalOfficeEditAction,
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
