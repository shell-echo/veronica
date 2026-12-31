import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {
  OFFICIAL_PLUGIN_PACK_IDS,
  parseOfficialPluginPackSelection,
  resolveEnabledOfficialPluginPackIds,
} from '../plugins/packs/selection.ts';
import {
  applyStudioExtension,
  defineStudioExtension,
  type StudioPlugin,
} from '../plugins/registry.ts';
import {
  isValidCapabilityUiPolicy,
  resolveAuthorizedStudioCapabilities,
} from '../lib/workspace/pluginAuthorization.ts';
import {
  arbitrateRightPaneTransition,
  createRightPaneArbitrationState,
} from '../lib/workspace/inspectorArbitration.ts';
import {
  applyArtifactStatusChanged,
  beginLiveDeliveryRun,
  evictLiveDeliveriesBySession,
  evictLiveDeliveriesOutsideIdentity,
  extractCommittedLeafFromAgentEnd,
  isBranchDescendant,
  isCatalogAuthoritativeForReconcile,
  markLiveDeliveryRunSettling,
  partitionEligibleBackgroundRebinds,
  rebindSettlingLiveDeliveryBranch,
  reconcileLiveDeliveriesWithCatalog,
  recordPublishedPendingDelivery,
  selectScopedPendingDeliveries,
  type LiveDeliveryScopeIdentity,
} from '../lib/workspace/liveDeliveries.ts';
import {
  beginLiveArtifactRun,
  collectScopedLiveArtifactLanguages,
  evictLiveArtifactsBySession,
  evictLiveArtifactsOutsideIdentity,
  markLiveArtifactRunSettling,
  rebindSettlingLiveArtifactBranch,
  selectScopedLiveArtifacts,
  toLiveArtifactSnapshot,
  upsertLiveArtifactRunSnapshots,
  type LiveArtifactScopeIdentity,
} from '../lib/workspace/liveArtifacts.ts';
import {
  StructuredStreamParser,
  formatCrossSegmentCopyText,
  parseStructuredStreamText,
  projectLiveTurnTail,
  projectReadableProseForCopy,
  projectTurnStructuredMessages,
} from '../lib/workspace/structuredStream.ts';
import {
  reduceStructuredDocumentSnapshots,
  type StructuredDocumentAdapter,
} from '../lib/workspace/structuredDocumentReducer.ts';
import {
  CONSERVATIVE_SCRIPTLESS_POLICY,
  createCompiledScriptlessFragment,
  verifyCompiledFragmentInBrowserDom,
  verifyCompiledScriptlessHtml,
  type CompilerOutputPolicy,
} from '../lib/workspace/compilerOutputGuard.ts';
import {
  buildSafeDownloadableHtmlDocument,
  sanitizeDownloadSlug,
  utf8ByteLength,
} from '../lib/workspace/htmlCompileUtils.ts';
import {
  buildPluginPanelRenderInput,
  projectSessionSummaryForExtensionPage,
} from '../lib/workspace/studioPluginHost.ts';
import {
  reconcileKeepAlivePanels,
  type CapabilityUiPolicy,
} from '../lib/workspace/inspectorPanels.ts';
import { groupConversationMessages } from '../lib/workspace/toolPresentation.ts';
import type { Delivery } from '../lib/workspace/artifacts.ts';

const TEST_BRANDING = {
  productName: 'Veronica Test',
  tagline: 'Test',
  logoText: 'VT',
  accentColor: '#111111',
  accentMuted: '#333333',
};

// Domain-neutral synthetic Track 2 policy fixture exercising SVG + SMIL allowlists and the
// monotonic `validateElement` extension hook without coupling tests to any vertical plugin.
const DEMO_SMIL_TRACK2_POLICY: CompilerOutputPolicy = {
  maxLengthBytes: 32_768,
  maxDomDepth: 24,
  allowedTags: new Set([
    'section', 'div', 'p', 'span', 'strong', 'em', 'br', 'hr',
    'h1', 'h2', 'h3', 'h4', 'blockquote', 'ul', 'ol', 'li',
    'svg', 'g', 'rect', 'circle', 'path', 'line', 'text', 'tspan',
    'animate', 'set',
  ]),
  allowedAttributes: new Set([
    'style', 'role', 'aria-label', 'aria-hidden', 'xmlns', 'viewbox',
    'width', 'height', 'x', 'y', 'rx', 'ry', 'cx', 'cy', 'r',
    'x1', 'y1', 'x2', 'y2', 'd', 'fill', 'stroke', 'stroke-width',
    'opacity', 'font-size', 'font-weight', 'text-anchor',
    'attributename', 'from', 'to', 'begin', 'dur', 'fill',
    'data-ignore-width', 'data-role', 'data-mode',
  ]),
  allowedSmilAttributeNames: new Set(['opacity', 'visibility', 'width', 'height']),
  validateElement: ({ tagName, attrs, addReason }) => {
    if (tagName === 'animate' || tagName === 'set') {
      const begin = attrs.get('begin') ?? '';
      if (begin.includes('touchstart') && !begin.includes('click')) {
        addReason('domain-smil-touchstart-without-click');
      }
    }
  },
};

const DEMO_STATIC_TRACK2_POLICY: CompilerOutputPolicy = {
  ...DEMO_SMIL_TRACK2_POLICY,
  allowedTags: new Set(
    Array.from(DEMO_SMIL_TRACK2_POLICY.allowedTags).filter((t) => t !== 'animate' && t !== 'set'),
  ),
  allowedSmilAttributeNames: new Set(),
};

// Independent frozen golden compiler HTML+SVG sample verifying compatibility with
// width/opacity/visibility SMIL animations and structured data attributes.
const FROZEN_GOLDEN_SMIL_HTML = [
  '<section style="max-width:677px;margin:0 auto;padding:16px;">',
  '<h1 style="font-size:22px;color:#111111;">Frozen Golden Interactive Layout</h1>',
  '<section data-ignore-width="1" style="overflow-x:auto;"><p style="font-size:15px;">Card body text</p></section>',
  '<section data-role="absolute-layout" data-mode="svg" style="margin:12px 0;">',
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 64" width="100%" role="img" aria-label="Golden Chart">',
  '<rect x="12" y="16" width="180" height="24" rx="6" fill="#4f46e5">',
  '<animate attributeName="width" from="0" to="180" begin="0.1s" dur="0.6s" fill="freeze"/>',
  '</rect>',
  '<g opacity="1">',
  '<rect x="200" y="16" width="96" height="24" rx="6" fill="#10b981"/>',
  '<animate attributeName="opacity" from="1" to="0" begin="touchstart; click" dur="0.3s" fill="freeze"/>',
  '<set attributeName="visibility" to="hidden" begin="touchstart; click" dur="0.3s" fill="freeze"/>',
  '</g>',
  '</svg>',
  '</section>',
  '</section>',
].join('');

function makeUiPolicy(overrides: Partial<CapabilityUiPolicy> = {}): CapabilityUiPolicy {
  return {
    enforced: false,
    entitlement_version: 1,
    sandbox_enabled: false,
    allowed_sandbox_profiles: [],
    max_sandbox_connections: 0,
    allow_tenant_custom_modules: false,
    allowed_ui_skills: [],
    allowed_ui_extensions: [],
    default_ui_skill_id: null,
    default_sandbox_connection_id: null,
    application: null,
    ...overrides,
  };
}

function makeFixtureBase() {
  // Uses real starterTemplates.tsx IDs (`skill.template.deck`, `skill.template.brief`)
  const starterPlugin: StudioPlugin = {
    id: 'plugin.starter-templates',
    name: 'Starter Workspace Templates',
    skills: [
      {
        id: 'skill.template.deck',
        name: { en: 'Presentation Outline', 'zh-CN': '演示大纲与页卡' },
        description: { en: 'Slides', 'zh-CN': '幻灯片' },
        category: 'document',
        slashCommand: '/deck',
        intentKeywords: ['ppt', 'deck'],
      },
      {
        id: 'skill.template.brief',
        name: { en: 'Structured Document', 'zh-CN': '结构化方案与文档' },
        description: { en: 'Brief', 'zh-CN': '方案' },
        category: 'document',
        slashCommand: '/brief',
        intentKeywords: ['brief'],
      },
    ],
  };

  const creativePlugin: StudioPlugin = {
    id: 'plugin.creative-canvas',
    name: 'Creative Canvas',
    structuredStreamLanguages: ['creative-doc'],
    skills: [
      {
        id: 'skill.creative.canvas',
        name: { en: 'Creative Canvas', 'zh-CN': '创意画布' },
        description: { en: 'Structured live canvas', 'zh-CN': '结构化实时画布' },
        category: 'document',
        slashCommand: '/canvas',
        intentKeywords: ['canvas'],
      },
    ],
    workspacePanels: [
      {
        id: 'panel.creative-canvas',
        label: { en: 'Canvas', 'zh-CN': '画布' },
        permission: 'agent:turn:execute',
        subscribedArtifactLanguages: ['creative-doc'],
        keepAlive: true,
        render: () => null,
      },
    ],
    artifactRenderers: [
      {
        id: 'renderer.creative-doc',
        languages: ['creative-doc'],
        label: { en: 'Creative Preview', 'zh-CN': '创意预览' },
        validate: () => true,
        render: () => null,
      },
    ],
  };

  return {
    branding: TEST_BRANDING,
    navigation: [],
    corePlugins: [],
    starterPlugin,
    optionalPluginPacks: [creativePlugin],
    hitlApprovalTools: [],
  };
}

function makeFixtureConfig() {
  return applyStudioExtension(makeFixtureBase(), defineStudioExtension({}));
}

describe('CAP-01: Official Optional Plugin Packs & Centralized Studio Authorization', () => {
  it('defaults to zero optional packs, allows whitelisted packs, and fails closed on unknown tokens', () => {
    assert.deepEqual(OFFICIAL_PLUGIN_PACK_IDS, ['wechat-article', 'xiaohongshu-note']);
    assert.deepEqual(resolveEnabledOfficialPluginPackIds(''), []);
    assert.deepEqual(resolveEnabledOfficialPluginPackIds(null), []);
    assert.deepEqual(
      resolveEnabledOfficialPluginPackIds('  wechat-article , WECHAT-ARTICLE '),
      ['wechat-article'],
    );
    assert.throws(
      () => resolveEnabledOfficialPluginPackIds('unknown-pack'),
      /studio-plugin-pack-unknown:unknown-pack/,
    );

    const badOfficial = parseOfficialPluginPackSelection('wechat-article,unknown-pack,../evil');
    assert.deepEqual(badOfficial.enabledPackIds, ['wechat-article']);
    assert.deepEqual(badOfficial.invalidTokens, ['unknown-pack', '../evil']);
    assert.throws(
      () => resolveEnabledOfficialPluginPackIds('wechat-article,unknown-pack'),
      /studio-plugin-pack-unknown:unknown-pack/,
    );

    const demoAllowlist = new Set(['demo-pack'] as const);
    assert.deepEqual(
      resolveEnabledOfficialPluginPackIds('  demo-pack , DEMO-PACK ', demoAllowlist),
      ['demo-pack'],
    );

    const bad = parseOfficialPluginPackSelection('demo-pack,unknown-pack,../evil', demoAllowlist);
    assert.deepEqual(bad.enabledPackIds, ['demo-pack']);
    assert.deepEqual(bad.invalidTokens, ['unknown-pack', '../evil']);
    assert.throws(
      () => resolveEnabledOfficialPluginPackIds('demo-pack,unknown-pack', demoAllowlist),
      /studio-plugin-pack-unknown:unknown-pack/,
    );
  });

  it('disables real /deck starter ID (`skill.template.deck`) independently without affecting other starters', () => {
    const starterSource = fs.readFileSync(new URL('../plugins/starterTemplates.tsx', import.meta.url), 'utf8');
    assert.ok(starterSource.includes("id: 'skill.template.deck'"), 'starterTemplates.tsx must define skill.template.deck');

    const baseInput = makeFixtureBase();
    const base = applyStudioExtension(baseInput, defineStudioExtension({}));
    assert.equal(base.skills.some((s) => s.id === 'skill.template.deck'), true);
    assert.equal(base.skills.some((s) => s.id === 'skill.template.brief'), true);

    const ext = defineStudioExtension({ disabledStarterSkillIds: ['skill.template.deck'] });
    const merged = applyStudioExtension(baseInput, ext);
    assert.equal(merged.skills.some((s) => s.id === 'skill.template.deck'), false);
    assert.equal(merged.skills.some((s) => s.id === 'skill.template.brief'), true);
    assert.equal(merged.skills.some((s) => s.id === 'skill.creative.canvas'), true);
  });

  it('enforces the 6-case fail-closed authorization truth table and appId keepAlive isolation (P0-03)', () => {
    const config = makeFixtureConfig();
    const execPerms = new Set(['agent:turn:execute']);
    const emptyPerms = new Set<string>();

    // 1. loading -> fail-closed
    const loading = resolveAuthorizedStudioCapabilities({
      config,
      policyStatus: 'loading',
      uiPolicy: null,
      rbacEnabled: true,
      tenantPermissions: execPerms,
      platformPermissions: emptyPerms,
    });
    assert.equal(loading.ready, false);
    assert.equal(loading.skills.length, 0);
    assert.equal(loading.workspacePanels.length, 0);
    assert.equal(loading.artifactRenderers.length, 0);
    assert.equal(loading.structuredStreamLanguages.length, 0);

    // 2. error -> fail-closed
    const errored = resolveAuthorizedStudioCapabilities({
      config,
      policyStatus: 'error',
      uiPolicy: null,
      rbacEnabled: false,
      tenantPermissions: execPerms,
      platformPermissions: emptyPerms,
    });
    assert.equal(errored.ready, false);
    assert.equal(errored.skills.length, 0);
    assert.equal(errored.structuredStreamLanguages.length, 0);

    // 3. ready + enforced=false -> visible subject to panel RBAC
    const unenforcedNoRbac = resolveAuthorizedStudioCapabilities({
      config,
      policyStatus: 'ready',
      uiPolicy: makeUiPolicy({ enforced: false }),
      rbacEnabled: true,
      tenantPermissions: emptyPerms,
      platformPermissions: emptyPerms,
    });
    assert.equal(unenforcedNoRbac.ready, true);
    assert.equal(unenforcedNoRbac.skills.length, 3);
    assert.equal(unenforcedNoRbac.workspacePanels.length, 0);
    assert.deepEqual(unenforcedNoRbac.structuredStreamLanguages, ['creative-doc']);

    // 4. ready + enforced=true + skill allowed BUT owning plugin UI extension NOT allowed -> withheld!
    const skillWithoutExt = resolveAuthorizedStudioCapabilities({
      config,
      policyStatus: 'ready',
      uiPolicy: makeUiPolicy({
        enforced: true,
        allowed_ui_skills: ['skill.template.brief', 'skill.creative.canvas'],
        allowed_ui_extensions: [],
      }),
      rbacEnabled: true,
      tenantPermissions: execPerms,
      platformPermissions: emptyPerms,
    });
    assert.deepEqual(skillWithoutExt.skills.map((s) => s.id), ['skill.template.brief']);
    assert.equal(skillWithoutExt.workspacePanels.length, 0);
    assert.equal(skillWithoutExt.artifactRenderers.length, 0);
    assert.equal(skillWithoutExt.structuredStreamLanguages.length, 0);

    // 5. ready + enforced=true + both skill & extension allowed + RBAC -> authorized!
    const fullAuth = resolveAuthorizedStudioCapabilities({
      config,
      policyStatus: 'ready',
      uiPolicy: makeUiPolicy({
        enforced: true,
        allowed_ui_skills: ['skill.creative.canvas'],
        allowed_ui_extensions: ['plugin.creative-canvas'],
      }),
      rbacEnabled: true,
      tenantPermissions: execPerms,
      platformPermissions: emptyPerms,
    });
    assert.deepEqual(fullAuth.skills.map((s) => s.id), ['skill.creative.canvas']);
    assert.deepEqual(fullAuth.workspacePanels.map((p) => p.id), ['panel.creative-canvas']);
    assert.deepEqual(fullAuth.artifactRenderers.map((r) => r.id), ['renderer.creative-doc']);

    // 6. P1-01 regression: malformed uiPolicy payloads (missing/non-boolean enforced or non-string arrays) MUST fail closed
    const malformedPolicies: unknown[] = [
      {},
      { enforced: 'false', allowed_ui_skills: [], allowed_ui_extensions: [] },
      { enforced: 0, allowed_ui_skills: [], allowed_ui_extensions: [] },
      { enforced: true, allowed_ui_skills: null, allowed_ui_extensions: [] },
      { enforced: true, allowed_ui_skills: [123], allowed_ui_extensions: [] },
      { enforced: false, allowed_ui_skills: [], allowed_ui_extensions: 'plugin.creative-canvas' },
      [],
    ];
    for (const badPolicy of malformedPolicies) {
      assert.equal(isValidCapabilityUiPolicy(badPolicy), false);
      const res = resolveAuthorizedStudioCapabilities({
        config,
        policyStatus: 'ready',
        uiPolicy: badPolicy as CapabilityUiPolicy,
        rbacEnabled: false,
        tenantPermissions: execPerms,
        platformPermissions: emptyPerms,
      });
      assert.equal(res.ready, false);
      assert.equal(res.enforced, true);
      assert.equal(res.skills.length, 0);
      assert.equal(res.workspacePanels.length, 0);
      assert.equal(res.artifactRenderers.length, 0);
      assert.equal(res.structuredStreamLanguages.length, 0);
    }

    // 7. P1-02 regression: WorkspaceClient catalog/URL skill activation MUST validate ui_policy and use
    //    `resolveAuthorizedStudioCapabilities` rather than filtering only by `pol.allowed_ui_skills`
    const wcSrc = fs.readFileSync(
      new URL('../components/workspace/WorkspaceClient.tsx', import.meta.url),
      'utf8',
    );
    assert.ok(wcSrc.includes('isValidCapabilityUiPolicy(res.data.ui_policy)'));
    assert.equal(
      wcSrc.includes('studioConfig.skills.filter((s) => pol.allowed_ui_skills.includes(s.id))'),
      false,
      'WorkspaceClient must not bypass centralized pluginAuthorization for URL/default skill activation',
    );
    assert.ok(wcSrc.includes('!entitledSkills.some((s) => s.id === pending.id)'));
    assert.deepEqual(fullAuth.structuredStreamLanguages, ['creative-doc']);

    // 6. ready + enforced=true + extension allowed BUT RBAC missing panel permission -> panel denied
    const extNoRbac = resolveAuthorizedStudioCapabilities({
      config,
      policyStatus: 'ready',
      uiPolicy: makeUiPolicy({
        enforced: true,
        allowed_ui_skills: ['skill.creative.canvas'],
        allowed_ui_extensions: ['plugin.creative-canvas'],
      }),
      rbacEnabled: true,
      tenantPermissions: emptyPerms,
      platformPermissions: emptyPerms,
    });
    assert.equal(extNoRbac.workspacePanels.length, 0);

    // P0-03: keepAlive panels MUST evict immediately when switching appId (`app-a` -> `app-b`)
    const mountedA = reconcileKeepAlivePanels([], {
      scope: { tenantId: 't1', principalId: 'p1', appId: 'app-a', sessionId: 's1', bindingRev: 1, authGen: 1 },
      authorizedPanels: fullAuth.workspacePanels,
      activePanelId: 'panel.creative-canvas',
    });
    assert.equal(mountedA.mounted.length, 1);
    const switchedToAppB = reconcileKeepAlivePanels(mountedA.mounted, {
      scope: { tenantId: 't1', principalId: 'p1', appId: 'app-b', sessionId: 's1', bindingRev: 1, authGen: 1 },
      authorizedPanels: fullAuth.workspacePanels,
      activePanelId: null,
    });
    assert.equal(switchedToAppB.mounted.length, 0);
    assert.deepEqual(switchedToAppB.evictedPanelIds, ['panel.creative-canvas']);
  });
});

describe('CAP-02 & CAP-04: Right-Pane Arbitration, Scoped Live Artifacts, Tool Boundaries & Host SDK', () => {
  it('enforces manual close persistence, manual reopen recovery, and live-stream priority over background sandbox', () => {
    let st = createRightPaneArbitrationState();

    const d1 = arbitrateRightPaneTransition(st, {
      kind: 'live_structured_stream',
      sessionId: 's1',
      targetTab: 'panel.creative-canvas',
      isDesktopLayout: true,
      sessionErased: false,
      rightPaneCurrentlyOpen: false,
      hasActiveLiveStructuredStream: true,
      runKey: 'run-1',
    });
    assert.equal(d1.action, 'open');
    assert.equal(d1.nextTab, 'panel.creative-canvas');
    st = d1.nextState;

    const d2 = arbitrateRightPaneTransition(st, {
      kind: 'background_sandbox_discovery',
      sessionId: 's1',
      targetTab: 'files',
      isDesktopLayout: true,
      sessionErased: false,
      rightPaneCurrentlyOpen: false,
      hasActiveLiveStructuredStream: true,
    });
    assert.equal(d2.action, 'noop');

    const d3 = arbitrateRightPaneTransition(st, {
      kind: 'manual_close',
      sessionId: 's1',
      targetTab: 'panel.creative-canvas',
      isDesktopLayout: true,
      sessionErased: false,
      rightPaneCurrentlyOpen: true,
      hasActiveLiveStructuredStream: true,
    });
    assert.equal(d3.action, 'close');
    st = d3.nextState;

    const d4 = arbitrateRightPaneTransition(st, {
      kind: 'live_structured_stream',
      sessionId: 's1',
      targetTab: 'panel.creative-canvas',
      isDesktopLayout: true,
      sessionErased: false,
      rightPaneCurrentlyOpen: false,
      hasActiveLiveStructuredStream: true,
      runKey: 'run-2',
    });
    assert.equal(d4.action, 'noop');

    const d5 = arbitrateRightPaneTransition(st, {
      kind: 'manual_open',
      sessionId: 's1',
      targetTab: 'artifacts',
      isDesktopLayout: true,
      sessionErased: false,
      rightPaneCurrentlyOpen: false,
      hasActiveLiveStructuredStream: false,
    });
    assert.equal(d5.action, 'open');
    st = d5.nextState;

    const d6 = arbitrateRightPaneTransition(st, {
      kind: 'live_structured_stream',
      sessionId: 's1',
      targetTab: 'panel.creative-canvas',
      isDesktopLayout: true,
      sessionErased: false,
      rightPaneCurrentlyOpen: false,
      hasActiveLiveStructuredStream: true,
      runKey: 'run-3',
    });
    assert.equal(d6.action, 'open');
  });

  it('prevents stale-run resurrection after erasure and refuses overwriting another active run during branch rebind (P0-02)', () => {
    const scopeA: LiveArtifactScopeIdentity = {
      tenantId: 't1',
      principalId: 'p1',
      sessionId: 's1',
      appId: 'app-alpha',
      branchLeafId: 'leaf-1',
      bindingRev: 2,
      authGen: 1,
    };
    const scopeLeaf2: LiveArtifactScopeIdentity = { ...scopeA, branchLeafId: 'leaf-2' };
    const scopeAppB: LiveArtifactScopeIdentity = { ...scopeA, appId: 'app-beta' };
    const scopeAuth2: LiveArtifactScopeIdentity = { ...scopeA, authGen: 2 };
    const langs = new Set(['creative-doc']);
    const parsed = parseStructuredStreamText('```creative-doc\n{"op":"begin","docId":"d1"}\n```', langs, {
      isStreaming: false,
    });

    let store = beginLiveArtifactRun({}, scopeA, 'run-1');
    store = upsertLiveArtifactRunSnapshots(store, scopeA, 'run-1', parsed, 'settling');

    assert.equal(selectScopedLiveArtifacts(store, scopeA, langs).length, 1);
    assert.equal(selectScopedLiveArtifacts(store, scopeAppB, langs).length, 0);
    assert.equal(selectScopedLiveArtifacts(store, scopeAuth2, langs).length, 0);
    assert.deepEqual(Array.from(collectScopedLiveArtifactLanguages(store, scopeA, langs)), ['creative-doc']);
    assert.deepEqual(Array.from(collectScopedLiveArtifactLanguages(store, scopeAuth2, langs)), []);

    // P0-02: Evict session, then late snapshot from run-1 MUST NOT recreate bucket
    const evicted = evictLiveArtifactsBySession(store, 's1');
    const afterLate = upsertLiveArtifactRunSnapshots(evicted, scopeA, 'run-1', parsed, 'live_stream');
    assert.equal(Object.keys(afterLate).length, 0);

    // P0-02: Rebind while still in `running` phase MUST fail closed until run enters `settling`
    let runningStore = beginLiveArtifactRun({}, scopeA, 'run-live');
    runningStore = upsertLiveArtifactRunSnapshots(runningStore, scopeA, 'run-live', parsed, 'live_stream');
    const blockedRunningRebind = rebindSettlingLiveArtifactBranch(runningStore, scopeA, 'leaf-2', 'run-live');
    assert.equal(selectScopedLiveArtifacts(blockedRunningRebind, scopeLeaf2, langs).length, 0);
    assert.equal(selectScopedLiveArtifacts(blockedRunningRebind, scopeA, langs).length, 1);

    // P0-02: Rebind from leaf-1 -> leaf-2 MUST NOT overwrite leaf-2 if leaf-2 is owned by run-2
    let conflictStore = beginLiveArtifactRun(store, scopeLeaf2, 'run-2');
    conflictStore = upsertLiveArtifactRunSnapshots(conflictStore, scopeLeaf2, 'run-2', parsed, 'live_stream');
    const afterRebindConflict = rebindSettlingLiveArtifactBranch(conflictStore, scopeA, 'leaf-2', 'run-1');
    assert.equal(selectScopedLiveArtifacts(afterRebindConflict, scopeLeaf2, langs)[0].runId, 'run-2');

    // Clean rebind into unoccupied leaf-2 succeeds once settling
    const reboundStore = rebindSettlingLiveArtifactBranch(store, scopeA, 'leaf-2', 'run-1');
    assert.equal(selectScopedLiveArtifacts(reboundStore, scopeA, langs).length, 0);
    const rebound = selectScopedLiveArtifacts(reboundStore, scopeLeaf2, langs);
    assert.equal(rebound.length, 1);
    assert.equal(rebound[0].branchLeafId, 'leaf-2');
  });

  it('reconstructs structured fences split across multiple tool-calling assistant messages identically to live streaming (P1-04)', () => {
    const langs = new Set(['creative-doc']);
    const seg1 = '开始分析并生成\n```creative-doc\n{"op":"begin","docId":"d_cross","baseRevision":0}\n{"op":"insert","id":"b1","text":"part1"}';
    const seg2 = '{"op":"insert","id":"b2","text":"part2"}\n{"op":"commit","expectedBlocks":2}\n```\n调用检查工具';

    const projected = projectTurnStructuredMessages([seg1, seg2], langs, { idPrefix: 'cross' });
    assert.equal(projected.artifacts.length, 1);
    assert.equal(projected.artifacts[0].state, 'closed');
    assert.equal(projected.artifacts[0].hasCommit, true);
    assert.equal(projected.artifacts[0].records.length, 4);
    assert.equal(projected.proseBySegment[0], '开始分析并生成');
    assert.equal(projected.proseBySegment[1], '调用检查工具');

    const grouped = groupConversationMessages(
      [
        { role: 'user', content: '跨工具生成' },
        {
          role: 'assistant',
          content: seg1,
          tool_calls: [{ call_id: 'c1', name: 'echo_governed_module', arguments_json: '{"message":"1"}' }],
        },
        { role: 'tool', tool_call_id: 'c1', tool_name: 'echo_governed_module', content: '{"ok":true}' },
        {
          role: 'assistant',
          content: seg2,
          tool_calls: [{ call_id: 'c2', name: 'echo_governed_module', arguments_json: '{"message":"2"}' }],
        },
        { role: 'tool', tool_call_id: 'c2', tool_name: 'echo_governed_module', content: '{"ok":true}' },
        { role: 'assistant', content: '全部完成。' },
      ],
      'zh-CN',
      { structuredStreamLanguages: langs },
    );
    const turn = grouped.find((g) => g.kind === 'assistant_turn');
    assert.ok(turn && turn.kind === 'assistant_turn');
    assert.equal(turn.steps.length, 2);
    assert.equal(turn.steps[0].narration, '开始分析并生成');
    assert.equal(turn.steps[1].narration, '调用检查工具');
    assert.equal(turn.steps[1].narration?.includes('"op":"insert"'), false);
    assert.equal(turn.steps[1].narration?.includes('```'), false);
    assert.equal(turn.hasCrossSegmentStructuredFence, true);
    assert.equal(turn.projectedFinalProse, '全部完成。');
    assert.equal(turn.projectedTurnArtifacts?.length, 1);
    assert.equal(turn.projectedTurnArtifacts?.[0].state, 'closed');

    // Fence spanning across tool call AND closing inside the final assistant answer
    const groupedFinalClose = groupConversationMessages(
      [
        { role: 'user', content: '跨工具到最终回复' },
        {
          role: 'assistant',
          content: '步骤说明\n```creative-doc\n{"op":"begin","docId":"d2"}\n',
          tool_calls: [{ call_id: 'c3', name: 'echo_governed_module', arguments_json: '{}' }],
        },
        { role: 'tool', tool_call_id: 'c3', tool_name: 'echo_governed_module', content: '{"ok":true}' },
        {
          role: 'assistant',
          content: '{"op":"insert","id":"b2","text":"world"}\n{"op":"commit","expectedBlocks":1}\n```\n全部排版完成。',
        },
      ],
      'zh-CN',
      { structuredStreamLanguages: langs },
    );
    const turn2 = groupedFinalClose.find((g) => g.kind === 'assistant_turn');
    assert.ok(turn2 && turn2.kind === 'assistant_turn');
    assert.equal(turn2.hasCrossSegmentStructuredFence, true);
    assert.equal(turn2.steps[0].narration, '步骤说明');
    assert.equal(turn2.projectedFinalProse, '全部排版完成。');
    assert.equal(turn2.projectedFinalProse?.includes('"op":"insert"'), false);
    assert.equal(turn2.projectedFinalProse?.includes('```'), false);
    assert.equal(turn2.projectedTurnArtifacts?.length, 1);
    assert.equal(turn2.projectedTurnArtifacts?.[0].records.length, 3);
    const copyText = formatCrossSegmentCopyText(
      turn2.projectedFinalProse ?? '',
      turn2.projectedTurnArtifacts ?? [],
    );
    assert.equal(copyText, '全部排版完成。\n\n[creative-doc · 3 ops]');
    assert.equal(copyText.includes('"op":"insert"'), false);
  });

  it('closes fence without trailing newline across markSegmentBoundary() and projects historical tool narration consistently (P1-03 & P1-04)', () => {
    const langs = new Set(['creative-doc']);
    const noTrailingNl = '前置说明\n```creative-doc\n{"op":"begin","docId":"d1"}\n{"op":"insert","id":"b1","text":"hi"}\n{"op":"commit","expectedBlocks":1}\n```';
    const parser = new StructuredStreamParser(langs, { idPrefix: 'seg' });
    parser.push(noTrailingNl);
    parser.markSegmentBoundary();
    parser.push('\n后续工具完成后正文。');
    parser.finalize('closed');
    const arts = parser.getArtifacts();
    assert.equal(arts.length, 1);
    assert.equal(arts[0].state, 'closed');
    assert.equal(arts[0].hasCommit, true);
    assert.equal(arts[0].diagnostics.length, 0);

    // CRLF variant without trailing newline before tool boundary
    const parserCrlf = new StructuredStreamParser(langs, { idPrefix: 'crlf' });
    parserCrlf.push(noTrailingNl.replace(/\n/g, '\r\n'));
    parserCrlf.markSegmentBoundary();
    parserCrlf.finalize('closed');
    assert.equal(parserCrlf.getArtifacts()[0].state, 'closed');
    assert.equal(parserCrlf.getArtifacts()[0].diagnostics.length, 0);

    // P1-04: Historical tool-call assistant message containing structured fence MUST project narration identically
    const grouped = groupConversationMessages(
      [
        { role: 'user', content: '生成并检查' },
        {
          role: 'assistant',
          content: noTrailingNl,
          tool_calls: [{ call_id: 'tc-1', name: 'echo_governed_module', arguments_json: '{"message":"ok"}' }],
        },
        { role: 'tool', tool_call_id: 'tc-1', tool_name: 'echo_governed_module', content: '{"ok":true}' },
        { role: 'assistant', content: '完成。' },
      ],
      'zh-CN',
      { structuredStreamLanguages: langs },
    );
    const turn = grouped.find((g) => g.kind === 'assistant_turn');
    assert.ok(turn && turn.kind === 'assistant_turn');
    assert.equal(
      turn.steps[0].narration,
      projectTurnStructuredMessages([noTrailingNl], langs).proseBySegment[0].trim(),
    );
    assert.equal(turn.steps[0].narration, '前置说明');
    assert.equal(turn.steps[0].narration?.includes('"op":"insert"'), false);
    assert.equal(projectReadableProseForCopy(noTrailingNl, langs).includes('"op":"insert"'), false);
  });

  it('strips csrfToken from extension page sessionSummary and projects real /api/auth/session fields (P2-01)', () => {
    // Matches the exact JSON shape returned by `apps/web/server/api/auth/session/route.ts`
    const summary = projectSessionSummaryForExtensionPage(
      {
        authenticated: true,
        csrfToken: 'SUPER-SECRET-CSRF-TOKEN',
        tenantRoles: ['tenant_operator', 'shared_role'],
        platformRoles: ['platform_auditor', 'shared_role'],
        tenantPermissions: ['agent:turn:execute'],
        platformPermissions: ['platform:read'],
        rbacEnabled: true,
        session: { principalId: 'alice', tenantId: 'tenant-secret' },
      },
      { appId: 'app-1' },
    );
    assert.equal(summary.authenticated, true);
    assert.equal(summary.principalId, 'alice');
    assert.deepEqual(summary.roles, ['tenant_operator', 'shared_role', 'platform_auditor']);
    assert.deepEqual(summary.tenantPermissions, ['agent:turn:execute']);
    assert.deepEqual(summary.platformPermissions, ['platform:read']);
    assert.equal(summary.appId, 'app-1');
    assert.equal('csrfToken' in summary, false);
    assert.equal(JSON.stringify(summary).includes('SUPER-SECRET-CSRF-TOKEN'), false);
    assert.equal(JSON.stringify(summary).includes('tenant-secret'), false);

    // Backwards compatibility when a caller supplies legacy `roles` / `activeAppId`
    const legacy = projectSessionSummaryForExtensionPage({
      authenticated: true,
      roles: ['operator'],
      activeAppId: 'legacy-app',
      session: { principalId: 'bob' },
    });
    assert.deepEqual(legacy.roles, ['operator']);
    assert.equal(legacy.appId, 'legacy-app');

    const panel = makeFixtureConfig().workspacePanels[0];
    const snap = toLiveArtifactSnapshot(
      parseStructuredStreamText('```creative-doc\n{"op":"begin"}\n```', new Set(['creative-doc']), {
        isStreaming: false,
      })[0],
      { source: 'live_stream', runId: 'r1', branchLeafId: 'leaf-1' },
    );
    const otherSnap = toLiveArtifactSnapshot(
      parseStructuredStreamText('```other-doc\n{"op":"begin"}\n```', new Set(['other-doc']), {
        isStreaming: false,
      })[0],
      { source: 'live_stream', runId: 'r1', branchLeafId: 'leaf-1' },
    );

    const input1 = buildPluginPanelRenderInput({
      panel,
      sessionId: 's1',
      activeSkill: null,
      locale: 'zh-CN',
      liveArtifacts: [snap, otherSnap],
    });
    assert.equal(input1.liveArtifacts?.length, 1);
    assert.equal(input1.liveArtifacts?.[0].language, 'creative-doc');
  });
});

describe('CAP-06: Provisional Live Delivery State Machine, Branch Isolation & Reconciliation (P0-02 & P1-05)', () => {
  it('enforces branch isolation, blocks post-erasure resurrection, settles background runs, and reconciles authoritative empty catalogs', () => {
    const scopeLeaf1: LiveDeliveryScopeIdentity = {
      tenantId: 't1',
      principalId: 'p1',
      sessionId: 's1',
      appId: 'app-1',
      branchLeafId: 'leaf-1',
      bindingRev: 1,
      authGen: 1,
    };
    const scopeLeaf2: LiveDeliveryScopeIdentity = { ...scopeLeaf1, branchLeafId: 'leaf-2' };

    let store = beginLiveDeliveryRun({}, scopeLeaf1, 'run-1');
    store = recordPublishedPendingDelivery(store, scopeLeaf1, 'run-1', {
      revision_id: 'rev-1',
      delivery_id: 'del-1',
      filename: 'report.pptx',
      title: 'Quarterly Deck',
      media_type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
      byte_length: 4096,
      status: 'pending',
    });
    store = recordPublishedPendingDelivery(store, scopeLeaf1, 'run-1', {
      revision_id: 'rev-2',
      delivery_id: 'del-2',
      filename: 'notes.md',
      status: 'rejected',
    });
    // Branch isolation: leaf-2 sees zero deliveries from leaf-1
    assert.equal(selectScopedPendingDeliveries(store, scopeLeaf2).length, 0);

    // P0-02: Evict session, then late delivery event MUST NOT recreate bucket
    const evicted = evictLiveDeliveriesBySession(store, 's1');
    const afterLate = recordPublishedPendingDelivery(evicted, scopeLeaf1, 'run-1', {
      revision_id: 'rev-zombie',
      filename: 'zombie.pdf',
      status: 'pending',
    });
    assert.equal(Object.keys(afterLate).length, 0);

    // P0-02: Cancelled run enters terminated phase -> late published event MUST NOT revert unavailable -> published_pending
    let cancelStore = beginLiveDeliveryRun({}, scopeLeaf1, 'run-cancel');
    cancelStore = recordPublishedPendingDelivery(cancelStore, scopeLeaf1, 'run-cancel', {
      revision_id: 'rev-c1',
      filename: 'draft.pdf',
      status: 'pending',
    });
    cancelStore = markLiveDeliveryRunSettling(cancelStore, scopeLeaf1, 'run-cancel', 'cancelled');
    assert.equal(selectScopedPendingDeliveries(cancelStore, scopeLeaf1)[0].state, 'unavailable');
    cancelStore = recordPublishedPendingDelivery(cancelStore, scopeLeaf1, 'run-cancel', {
      revision_id: 'rev-c1',
      filename: 'draft.pdf',
      status: 'pending',
    });
    assert.equal(selectScopedPendingDeliveries(cancelStore, scopeLeaf1)[0].state, 'unavailable');

    // P0-02: Rebind while still `running` (not yet settling) MUST fail closed
    const blockedRunningDelRebind = rebindSettlingLiveDeliveryBranch(store, scopeLeaf1, 'leaf-2', 'run-1');
    assert.equal(selectScopedPendingDeliveries(blockedRunningDelRebind, scopeLeaf2).length, 0);
    assert.equal(selectScopedPendingDeliveries(blockedRunningDelRebind, scopeLeaf1).length, 2);

    // Status transition + safe branch rebind (refusing conflict if leaf-2 owned by run-2)
    store = applyArtifactStatusChanged(store, scopeLeaf1, 'run-1', { revision_id: 'rev-1', status: 'available' });
    assert.equal(selectScopedPendingDeliveries(store, scopeLeaf1)[0].state, 'awaiting_catalog');
    store = markLiveDeliveryRunSettling(store, scopeLeaf1, 'run-1', 'completed');

    const conflictRebindStore = beginLiveDeliveryRun(store, scopeLeaf2, 'run-2');
    const blockedRebind = rebindSettlingLiveDeliveryBranch(conflictRebindStore, scopeLeaf1, 'leaf-2', 'run-1');
    assert.equal(selectScopedPendingDeliveries(blockedRebind, scopeLeaf2).length, 0);

    store = rebindSettlingLiveDeliveryBranch(store, scopeLeaf1, 'leaf-2', 'run-1');
    assert.equal(selectScopedPendingDeliveries(store, scopeLeaf1).length, 0);
    assert.equal(selectScopedPendingDeliveries(store, scopeLeaf2).length, 2);

    // P1-05: Authoritative empty catalog transitions missing `awaiting_catalog` items to `unavailable`
    const afterEmptyAuth = reconcileLiveDeliveriesWithCatalog(store, scopeLeaf2, [], {
      authoritativeCatalog: true,
    });
    assert.equal(
      selectScopedPendingDeliveries(afterEmptyAuth, scopeLeaf2).every((i) => i.state === 'unavailable'),
      true,
    );

    // Confirmed catalog removes confirmed revisions cleanly
    const confirmed: Delivery[] = [
      {
        artifact_id: 'art-1',
        delivery_id: 'del-1',
        revision_id: 'rev-1',
        path: '/mnt/user-data/outputs/report.pptx',
        filename: 'report.pptx',
        title: 'Quarterly Deck',
        media_type: 'application/octet-stream',
        representation: 'binary-pptx',
        byte_length: 4096,
        sha256: 'abc',
        status: 'available',
        entry_id: 'e1',
        acceptance: 'passed',
        visual_passed: true,
        expires: 0,
      },
    ];
    const afterConfirm = reconcileLiveDeliveriesWithCatalog(store, scopeLeaf2, confirmed, {
      authoritativeCatalog: true,
    });
    assert.equal(
      selectScopedPendingDeliveries(afterConfirm, scopeLeaf2).some((i) => i.revisionId === 'rev-1'),
      false,
    );

    assert.equal(
      selectScopedPendingDeliveries(
        evictLiveDeliveriesOutsideIdentity(store, {
          tenantId: 't1',
          principalId: 'p1',
          appId: 'app-1',
          bindingRev: 1,
          authGen: 2,
        }),
        scopeLeaf2,
      ).length,
      0,
    );
  });
});

describe('CAP-04: Generic CoW Structured Document Reducer Strict Commit Contracts (P0-01)', () => {
  interface SimpleMeta {
    title: string;
  }
  interface SimpleEntity {
    id: string;
    text: string;
  }
  const simpleAdapter: StructuredDocumentAdapter<SimpleMeta, SimpleEntity> = {
    language: 'test-doc',
    maxEntities: 20,
    requireCommitOp: true,
    resolveDocumentId: (rec, fallback) => (typeof rec.docId === 'string' && rec.docId.trim() ? rec.docId.trim() : fallback),
    createInitialMeta: () => ({ title: 'Untitled' }),
    cloneMeta: (m) => ({ ...m }),
    applyMetaRecord: (m, rec) => ({ title: typeof rec.title === 'string' ? rec.title : m.title }),
    parseEntity: (rec, fallbackId) =>
      typeof rec.text === 'string' ? { id: typeof rec.id === 'string' ? rec.id : fallbackId, text: rec.text } : null,
    appendTextToEntity: (e, delta) => ({ ...e, text: e.text + delta }),
  };
  const TEST_LANGS = new Set(['test-doc']);

  function snapFrom(text: string, id: string, stateOverride?: 'streaming' | 'closed' | 'interrupted') {
    const isStreaming = stateOverride === 'streaming';
    const raw = parseStructuredStreamText(text, TEST_LANGS, { isStreaming, idPrefix: id })[0];
    const patched = stateOverride ? { ...raw, state: stateOverride, fenceClosed: stateOverride === 'closed' } : raw;
    return toLiveArtifactSnapshot(patched, { source: 'history', runId: null, branchLeafId: 'leaf-1' });
  }

  it('rejects all 5 illegal commit streams and preserves last valid committed revision intact', () => {
    // 1. String expectedBlocks ("2") on 1 entity MUST fail closed
    const badExpectedType = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-bad1","baseRevision":0}\n{"op":"insert","id":"b1","text":"one"}\n{"op":"commit","expectedBlocks":"2"}\n```',
      'bad1',
    );
    const stBadType = reduceStructuredDocumentSnapshots([badExpectedType], simpleAdapter);
    assert.equal(stBadType.committed, null);
    assert.equal(stBadType.status, 'invalid');
    assert.equal(stBadType.diagnostics.some((d) => d.code === 'invalid_expected_count'), true);

    // 2. Post-commit mutation MUST fail closed and NOT apply mutation
    const postCommitMut = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-bad2","baseRevision":0}\n{"op":"meta","title":"Before"}\n{"op":"insert","id":"b1","text":"one"}\n{"op":"commit","expectedBlocks":1}\n{"op":"meta","title":"TamperedAfterCommit"}\n```',
      'bad2',
    );
    const stPostMut = reduceStructuredDocumentSnapshots([postCommitMut], simpleAdapter);
    assert.equal(stPostMut.committed, null);
    assert.equal(stPostMut.status, 'invalid');
    assert.equal(stPostMut.working?.meta.title, 'Before');
    assert.equal(stPostMut.diagnostics.some((d) => d.code === 'post_commit_mutation'), true);

    // 3. New document declaring baseRevision: 7 MUST reject as conflict
    const badNewBaseRev = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-bad3","baseRevision":7}\n{"op":"insert","id":"b1","text":"one"}\n{"op":"commit","expectedBlocks":1}\n```',
      'bad3',
    );
    const stNewRev = reduceStructuredDocumentSnapshots([badNewBaseRev], simpleAdapter);
    assert.equal(stNewRev.committed, null);
    assert.equal(stNewRev.status, 'conflict');
    assert.equal(stNewRev.hasConflict, true);

    // 4. Non-object JSON record `[1,2,3]` inside stream MUST fail closed
    const nonObjStream = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-bad4","baseRevision":0}\n[1,2,3]\n{"op":"insert","id":"b1","text":"one"}\n{"op":"commit","expectedBlocks":1}\n```',
      'bad4',
    );
    const stNonObj = reduceStructuredDocumentSnapshots([nonObjStream], simpleAdapter);
    assert.equal(stNonObj.committed, null);
    assert.equal(stNonObj.status, 'invalid');

    // 5. Duplicate commit op MUST fail closed
    const dupCommit = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-bad5","baseRevision":0}\n{"op":"insert","id":"b1","text":"one"}\n{"op":"commit","expectedBlocks":1}\n{"op":"commit","expectedBlocks":1}\n```',
      'bad5',
    );
    const stDupCommit = reduceStructuredDocumentSnapshots([dupCommit], simpleAdapter);
    assert.equal(stDupCommit.committed, null);
    assert.equal(stDupCommit.status, 'invalid');
    assert.equal(stDupCommit.diagnostics.some((d) => d.code === 'duplicate_commit_op'), true);

    // 5b. P0-01 Dual count fields: EVERY declared count field is strictly validated and must agree
    for (const badDualCommit of [
      '{"op":"commit","expectedBlocks":1,"expectedEntities":"2"}',
      '{"op":"commit","expectedBlocks":1,"expectedEntities":-1}',
      '{"op":"commit","expectedBlocks":1,"expectedEntities":1.5}',
      '{"op":"commit","expectedBlocks":1,"expectedEntities":2}',
      '{"op":"commit","expectedBlocks":1,"expectedEntities":null}',
    ]) {
      const dualSnap = snapFrom(
        `\`\`\`test-doc\n{"op":"begin","docId":"doc-dual","baseRevision":0}\n{"op":"insert","id":"b1","text":"one"}\n${badDualCommit}\n\`\`\``,
        `dual-${badDualCommit}`,
      );
      const stDual = reduceStructuredDocumentSnapshots([dualSnap], simpleAdapter);
      assert.equal(stDual.committed, null, `Dual commit should be rejected: ${badDualCommit}`);
      assert.equal(stDual.status, 'invalid', `Dual commit should be invalid: ${badDualCommit}`);
    }

    // Existing committed v1 MUST NOT promote to v2 on invalid dual commit
    const dualV1 = snapFrom(
      '```test-doc\n{"op":"begin","docId":"dual-a","baseRevision":0}\n{"op":"meta","title":"V1"}\n{"op":"insert","id":"p1","text":"ok"}\n{"op":"commit","expectedBlocks":1}\n```',
      'dv1',
    );
    const dualBadV2 = snapFrom(
      '```test-doc\n{"op":"begin","docId":"dual-a","baseRevision":1}\n{"op":"meta","title":"V2"}\n{"op":"commit","expectedBlocks":1,"expectedEntities":"bad"}\n```',
      'dv2',
    );
    const dualV2State = reduceStructuredDocumentSnapshots([dualV1, dualBadV2], simpleAdapter);
    assert.equal(dualV2State.status, 'invalid');
    assert.equal(dualV2State.committed?.revision, 1);
    assert.equal(dualV2State.committed?.meta.title, 'V1');

    // 6. Existing committed v1 is preserved across subsequent bad commit, mismatch, conflict, interruption, and replays
    const good1 = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-a","baseRevision":0}\n{"op":"meta","title":"V1"}\n{"op":"insert","id":"b1","text":"one"}\n{"op":"commit","expectedBlocks":1}\n```',
      'g1',
    );
    const noCommit = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-a","baseRevision":1}\n{"op":"insert","id":"b2","text":"two"}\n```',
      'nc1',
    );
    const badPostOnV1 = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-a","baseRevision":1}\n{"op":"insert","id":"b2","text":"two"}\n{"op":"commit","expectedBlocks":2}\n{"op":"meta","title":"Bad"}\n```',
      'bp1',
    );
    const stAfterFailures = reduceStructuredDocumentSnapshots([good1, good1, noCommit, badPostOnV1], simpleAdapter);
    assert.equal(stAfterFailures.committed?.revision, 1);
    assert.equal(stAfterFailures.committed?.meta.title, 'V1');
    assert.equal(stAfterFailures.committed?.entities.length, 1);

    // 7. Multi-document isolation
    const docB = snapFrom(
      '```test-doc\n{"op":"begin","docId":"doc-b","baseRevision":0}\n{"op":"meta","title":"Doc B"}\n{"op":"insert","id":"x1","text":"beta"}\n{"op":"commit","expectedBlocks":1}\n```',
      'db1',
    );
    const stMulti = reduceStructuredDocumentSnapshots([good1, docB], simpleAdapter);
    assert.equal(stMulti.committedByDocumentId['doc-a']?.revision, 1);
    assert.equal(stMulti.committedByDocumentId['doc-b']?.revision, 1);
  });
});

describe('CAP-05: Track 2 Guard Rigor, Domain-Neutrality, Golden Compatibility & Export Gates (P1-01, P1-02, P1-07)', () => {
  it('enforces UTF-8 byte caps, tag balance, max depth, explicit attribute allowlists, and domain-neutral defaults', () => {
    // UTF-8 byte length check: "<p>中文</p>" is 9 UTF-16 code units but 13 UTF-8 bytes!
    const multiByte = '<p>中文</p>';
    assert.equal(utf8ByteLength(multiByte), 13);
    assert.equal(
      verifyCompiledScriptlessHtml(multiByte, { ...CONSERVATIVE_SCRIPTLESS_POLICY, maxLengthBytes: 10 }).safe,
      false,
    );
    assert.equal(
      verifyCompiledScriptlessHtml(multiByte, { ...CONSERVATIVE_SCRIPTLESS_POLICY, maxLengthBytes: 13 }).safe,
      true,
    );

    // P1-01: Unpaired lone high surrogate MUST NOT skip next char when counting UTF-8 bytes
    const loneSurrogateHtml = '<p>\uD800中</p>';
    assert.equal(utf8ByteLength(loneSurrogateHtml), 13);
    assert.equal(
      verifyCompiledScriptlessHtml(loneSurrogateHtml, { ...CONSERVATIVE_SCRIPTLESS_POLICY, maxLengthBytes: 11 }).safe,
      false,
    );

    // P1-01: Leaf void/self-closing depth, valueless attrs, HTML non-void self-closing, and SVG-outside-SVG fail closed
    assert.equal(verifyCompiledScriptlessHtml('<p><br></p>', { ...CONSERVATIVE_SCRIPTLESS_POLICY, maxDomDepth: 1 }).safe, false);
    assert.equal(verifyCompiledScriptlessHtml('<p><span/></p>', { ...CONSERVATIVE_SCRIPTLESS_POLICY, maxDomDepth: 1 }).safe, false);
    assert.equal(verifyCompiledScriptlessHtml('<p><span/></p>', CONSERVATIVE_SCRIPTLESS_POLICY).safe, false);
    assert.equal(verifyCompiledScriptlessHtml('<p style>ok</p>', CONSERVATIVE_SCRIPTLESS_POLICY).safe, false);
    assert.equal(verifyCompiledScriptlessHtml('<section><rect/></section>', DEMO_SMIL_TRACK2_POLICY).safe, false);

    // Unbalanced tags & max depth fail closed
    assert.equal(verifyCompiledScriptlessHtml('<section><p>unclosed</section>', CONSERVATIVE_SCRIPTLESS_POLICY).safe, false);
    assert.equal(
      verifyCompiledScriptlessHtml('<div><div><div><p>deep</p></div></div></div>', {
        ...CONSERVATIVE_SCRIPTLESS_POLICY,
        maxDomDepth: 3,
      }).safe,
      false,
    );

    // Unlisted attribute fails closed under explicit allowlist
    assert.equal(
      verifyCompiledScriptlessHtml('<p data-arbitrary-inject="1">hi</p>', CONSERVATIVE_SCRIPTLESS_POLICY).safe,
      false,
    );

    // Domain-neutral conservative default rejects SVG/SMIL unless domain policy opts in
    assert.equal(verifyCompiledScriptlessHtml(FROZEN_GOLDEN_SMIL_HTML, CONSERVATIVE_SCRIPTLESS_POLICY).safe, false);

    // Frozen independent golden HTML+SVG passes explicit opt-in SMIL policy
    const goldenRes = verifyCompiledScriptlessHtml(
      createCompiledScriptlessFragment({
        compilerId: 'golden-smil-baseline',
        compilerVersion: '1.0.0',
        html: FROZEN_GOLDEN_SMIL_HTML,
      }),
      DEMO_SMIL_TRACK2_POLICY,
    );
    assert.equal(goldenRes.safe, true, `Golden SMIL fixture rejected: ${goldenRes.reasons.join(', ')}`);
  });

  it('validates static copy, interactive HTML copy, and download HTML independently and rejects malicious payloads', () => {
    const cleanStaticHtml = '<section style="max-width:677px;margin:0 auto;"><p style="font-size:15px;">Safe static body</p></section>';
    assert.equal(verifyCompiledScriptlessHtml(cleanStaticHtml, DEMO_STATIC_TRACK2_POLICY).safe, true);
    assert.equal(verifyCompiledScriptlessHtml(FROZEN_GOLDEN_SMIL_HTML, DEMO_SMIL_TRACK2_POLICY).safe, true);

    // Static policy MUST reject SMIL <animate> leaked into static output
    assert.equal(verifyCompiledScriptlessHtml(FROZEN_GOLDEN_SMIL_HTML, DEMO_STATIC_TRACK2_POLICY).safe, false);

    // Depth-25 leaf overflow and SVG-in-HTML namespace violations MUST fail closed (P1-02)
    const depth25Html = `${'<section>'.repeat(24)}<br>${'</section>'.repeat(24)}`;
    assert.equal(verifyCompiledScriptlessHtml(depth25Html, DEMO_STATIC_TRACK2_POLICY).safe, false);
    assert.equal(verifyCompiledScriptlessHtml(depth25Html, DEMO_SMIL_TRACK2_POLICY).safe, false);

    const wrongNsHtml = '<section><rect/></section>';
    assert.equal(verifyCompiledScriptlessHtml(wrongNsHtml, DEMO_STATIC_TRACK2_POLICY).safe, false);
    assert.equal(verifyCompiledScriptlessHtml(wrongNsHtml, DEMO_SMIL_TRACK2_POLICY).safe, false);

    // Negative security matrix (including domain `validateElement` monotonic hook)
    const maliciousPayloads = [
      '<section><script>alert(1)</script></section>',
      '<svg><foreignObject><div onclick="alert(1)">x</div></foreignObject></svg>',
      '<section><!-- comment smuggling --><p>hi</p></section>',
      '<section><![CDATA[cdata]]></section>',
      '<!DOCTYPE html><section><p>hi</p></section>',
      '<section style=color:red><p>unquoted</p></section>',
      '<section style="color:red" style="color:blue"><p>dup</p></section>',
      '<section style="background:url(https://evil.example/x.png)"></section>',
      '<section style="width:expression(alert(1))"></section>',
      '<svg><rect width="10" height="10"><animate attributeName="href" from="a" to="b" begin="click" dur="0.3s"/></rect></svg>',
      '<svg><rect width="10" height="10"><animate attributeName="opacity" from="1" to="0" begin="touchstart" dur="0.3s"/></rect></svg>',
    ];
    for (const badHtml of maliciousPayloads) {
      const res = verifyCompiledScriptlessHtml(badHtml, DEMO_SMIL_TRACK2_POLICY);
      assert.equal(res.safe, false, `Expected Track 2 guard to reject: ${badHtml}`);
    }

    const doc = buildSafeDownloadableHtmlDocument({
      title: 'Test </title><script>alert(1)</script>',
      bodyHtml: '<section><p>safe</p></section>',
    });
    assert.equal(doc.includes('<script>'), false);
    assert.equal(doc.includes('&lt;/title&gt;&lt;script&gt;alert(1)&lt;/script&gt;'), true);
    assert.equal(sanitizeDownloadSlug('  企业级 / 排版: Demo!  ', 'fallback'), '企业级-排版-Demo');
    assert.equal(utf8ByteLength('你好🚀'), 10);

    // P2-04: Exercise `verifyCompiledFragmentInBrowserDom` directly with a spec-faithful DOMParser
    interface MockEl {
      tagName: string;
      namespaceURI: string;
      attributes: Array<{ name: string; value: string }>;
      children: MockEl[];
    }
    const HTML_NS = 'http://www.w3.org/1999/xhtml';
    const SVG_NS = 'http://www.w3.org/2000/svg';
    const makeEl = (
      tagName: string,
      namespaceURI: string,
      attrs: Record<string, string> = {},
      children: MockEl[] = [],
    ): MockEl => ({
      tagName,
      namespaceURI,
      attributes: Object.entries(attrs).map(([name, value]) => ({ name, value })),
      children,
    });
    const prevDomParser = (globalThis as Record<string, unknown>).DOMParser;
    let nextTree: MockEl = makeEl('div', HTML_NS, {}, []);
    try {
      (globalThis as Record<string, unknown>).DOMParser = class MockDOMParser {
        parseFromString() {
          return { body: { firstElementChild: nextTree } };
        }
      };

      // Valid HTML + SVG namespaces pass
      nextTree = makeEl('div', HTML_NS, {}, [
        makeEl('section', HTML_NS, { style: 'padding:8px;' }, [
          makeEl('svg', SVG_NS, { viewbox: '0 0 100 40' }, [
            makeEl('rect', SVG_NS, { width: '80', height: '20' }, [
              makeEl('animate', SVG_NS, {
                attributename: 'width',
                from: '0',
                to: '80',
                begin: 'touchstart; click',
                dur: '0.3s',
              }),
            ]),
          ]),
        ]),
      ]);
      const validDom = verifyCompiledFragmentInBrowserDom(
        '<section style="padding:8px;"><svg viewBox="0 0 100 40"><rect width="80" height="20"><animate attributeName="width" from="0" to="80" begin="touchstart; click" dur="0.3s"/></rect></svg></section>',
        DEMO_SMIL_TRACK2_POLICY,
      );
      assert.equal(validDom.safe, true, `Unexpected DOMParser failure: ${validDom.reasons.join(', ')}`);

      // Namespace mismatch (SVG tag parsed in HTML namespace) fails closed
      nextTree = makeEl('div', HTML_NS, {}, [
        makeEl('section', HTML_NS, {}, [makeEl('rect', HTML_NS, { width: '10', height: '10' })]),
      ]);
      const badNsDom = verifyCompiledFragmentInBrowserDom(
        '<section><p>placeholder</p></section>',
        DEMO_SMIL_TRACK2_POLICY,
      );
      assert.equal(badNsDom.safe, false);
      assert.ok(badNsDom.reasons.some((r) => r.startsWith('dom-namespace-mismatch:rect')));

      // DOM depth overflow fails closed
      nextTree = makeEl('div', HTML_NS, {}, [
        makeEl('section', HTML_NS, {}, [makeEl('p', HTML_NS, {}, [makeEl('span', HTML_NS)])]),
      ]);
      const deepDom = verifyCompiledFragmentInBrowserDom('<section><p>ok</p></section>', {
        ...CONSERVATIVE_SCRIPTLESS_POLICY,
        maxDomDepth: 2,
      });
      assert.equal(deepDom.safe, false);
      assert.ok(deepDom.reasons.includes('dom-max-depth-exceeded:2'));

      // DOM-normalized forbidden tag / event handler / domain validateElement fails closed
      nextTree = makeEl('div', HTML_NS, {}, [
        makeEl('section', HTML_NS, {}, [makeEl('script', HTML_NS)]),
      ]);
      assert.equal(
        verifyCompiledFragmentInBrowserDom('<section><p>ok</p></section>', CONSERVATIVE_SCRIPTLESS_POLICY).safe,
        false,
      );

      nextTree = makeEl('div', HTML_NS, {}, [
        makeEl('svg', SVG_NS, {}, [
          makeEl('animate', SVG_NS, { attributename: 'opacity', begin: 'touchstart', dur: '0.3s' }),
        ]),
      ]);
      const hookDom = verifyCompiledFragmentInBrowserDom(
        '<section><p>ok</p></section>',
        DEMO_SMIL_TRACK2_POLICY,
      );
      assert.equal(hookDom.safe, false);
      assert.ok(hookDom.reasons.includes('domain-smil-touchstart-without-click'));
    } finally {
      if (prevDomParser === undefined) {
        delete (globalThis as Record<string, unknown>).DOMParser;
      } else {
        (globalThis as Record<string, unknown>).DOMParser = prevDomParser;
      }
    }
  });

  it('closes Round-3 adversarial regressions: exotic reducer objects, empty-run sealing, 6-exit live/settling/interrupted tail projection, and safe background eviction/rebind', () => {
    interface ExoticMeta { title: string }
    interface ExoticEntity { id: string; text: string }
    const exoticAdapter: StructuredDocumentAdapter<ExoticMeta, ExoticEntity> = {
      language: 'exotic-doc',
      maxEntities: 20,
      requireCommitOp: true,
      resolveDocumentId: (rec, fallback) =>
        typeof rec.articleId === 'string' && rec.articleId.trim() ? rec.articleId.trim() : fallback,
      createInitialMeta: () => ({ title: 'Untitled' }),
      cloneMeta: (m) => ({ ...m }),
      applyMetaRecord: (m, rec) => ({ title: typeof rec.title === 'string' ? rec.title : m.title }),
      parseEntity: (rec, fallbackId) =>
        typeof rec.type === 'string' && typeof rec.text === 'string'
          ? { id: typeof rec.id === 'string' ? rec.id : fallbackId, text: rec.text }
          : null,
      appendTextToEntity: (e, delta) => ({ ...e, text: e.text + delta }),
    };
    const exoticLangs = new Set(['exotic-doc']);

    // 1. Exotic objects ({toString: 0} & null-prototype) MUST NEVER throw TypeError inside reducer diagnostics
    const exoticSamples = [
      '```exotic-doc\n{"op":"begin","articleId":"ex1","baseRevision":0}\n{"op":"insert","id":"b1","type":"paragraph","text":"ok"}\n{"op":"commit","expectedBlocks":1,"expectedEntities":{"toString":0}}\n```',
      '```exotic-doc\n{"op":"begin","articleId":"ex2","baseRevision":0}\n{"op":"insert","id":"b1","type":"paragraph","text":"ok"}\n{"op":"commit","expectedBlocks":{"toString":0}}\n```',
      '```exotic-doc\n{"op":"begin","articleId":"ex3","baseRevision":{"toString":0}}\n{"op":"insert","id":"b1","type":"paragraph","text":"ok"}\n{"op":"commit","expectedBlocks":1}\n```',
      '```exotic-doc\n{"op":"begin","articleId":"ex4","baseRevision":0}\n{"op":"insert","id":"b1","type":{"toString":0},"text":"ok"}\n{"op":"commit","expectedBlocks":1}\n```',
    ];
    for (const raw of exoticSamples) {
      const parsed = parseStructuredStreamText(raw, exoticLangs, { isStreaming: false });
      const snap = toLiveArtifactSnapshot(parsed[0], { source: 'history', runId: null, branchLeafId: 'leaf-1' });
      const reduced = reduceStructuredDocumentSnapshots([snap], exoticAdapter);
      assert.equal(reduced.committed, null);
      assert.ok(reduced.diagnostics.length > 0);
    }
    // Existing v1 + exotic v2 commit MUST NOT throw or promote v2
    const v1Raw = '```exotic-doc\n{"op":"begin","articleId":"exv","baseRevision":0}\n{"op":"meta","title":"V1"}\n{"op":"insert","id":"b1","type":"paragraph","text":"ok"}\n{"op":"commit","expectedBlocks":1}\n```';
    const v2ExoticRaw = '```exotic-doc\n{"op":"begin","articleId":"exv","baseRevision":1}\n{"op":"meta","title":"V2"}\n{"op":"commit","expectedBlocks":1,"expectedEntities":{"toString":0}}\n```';
    const v1Snap = toLiveArtifactSnapshot(
      parseStructuredStreamText(v1Raw, exoticLangs, { isStreaming: false })[0],
      { source: 'history', runId: null, branchLeafId: 'leaf-1' },
    );
    const v2Snap = toLiveArtifactSnapshot(
      parseStructuredStreamText(v2ExoticRaw, exoticLangs, { isStreaming: false })[0],
      { source: 'history', runId: null, branchLeafId: 'leaf-2' },
    );
    const reducedExoticV2 = reduceStructuredDocumentSnapshots([v1Snap, v2Snap], exoticAdapter);
    assert.equal(reducedExoticV2.committed?.revision, 1);
    assert.equal(reducedExoticV2.committed?.meta.title, 'V1');
    assert.equal(reducedExoticV2.status, 'invalid');

    // 2. Empty structured run terminal sealing (P0-02): cancelled/error transitions empty bucket to `terminated`
    const artScope: LiveArtifactScopeIdentity = {
      tenantId: 't1',
      principalId: 'u1',
      sessionId: 's1',
      appId: 'app-a',
      branchLeafId: 'leaf-0',
      bindingRev: 7,
      authGen: 1,
    };
    let artStore = beginLiveArtifactRun({}, artScope, 'run-empty');
    artStore = markLiveArtifactRunSettling(artStore, artScope, 'run-empty', 'cancelled');
    const emptyBucket = Object.values(artStore)[0];
    assert.equal(emptyBucket.phase, 'terminated');
    // Late snapshot after empty-run cancel MUST be dropped
    const lateParsed = parseStructuredStreamText('```creative-doc\n{"op":"begin"}\n```', new Set(['creative-doc']), { isStreaming: false });
    const afterLate = upsertLiveArtifactRunSnapshots(artStore, artScope, 'run-empty', lateParsed, 'live_stream');
    assert.equal(selectScopedLiveArtifacts(afterLate, artScope).length, 0);
    // Terminated empty bucket MUST refuse branch migration
    const afterRebind = rebindSettlingLiveArtifactBranch(afterLate, artScope, 'leaf-1', 'run-empty');
    assert.equal(Object.values(afterRebind)[0].branchLeafId, 'leaf-0');

    // 3. 6-exit cross-tool-call tail projection across LF, CRLF, and no-trailing-newline (P1-04)
    const langs = new Set(['creative-doc']);
    const prior1 = '步骤一\n```creative-doc\n{"op":"begin","docId":"d9"}';
    const prior2 = '{"op":"insert","id":"b1","text":"hi"}';
    for (const eol of ['\n', '\r\n']) {
      const segs = [prior1.replace(/\n/g, eol), prior2];
      // Mid-stream still inside fence (no closing backticks yet)
      const mid = projectLiveTurnTail(segs, '{"op":"insert","id":"b2","text":"streaming"}', langs, { isStreaming: true });
      assert.equal(mid.hasCrossSegmentFence, true);
      assert.equal(mid.displayText, '');
      assert.equal(mid.displayText.includes('"op":"insert"'), false);
      assert.equal(mid.preParsedArtifacts.length, 1);
      assert.equal(mid.preParsedArtifacts[0].state, 'streaming');

      // Settling / live final after closing fence without trailing newline
      const closingTail = `{"op":"commit","expectedBlocks":1}${eol}\`\`\`${eol}收尾说明`;
      const settled = projectLiveTurnTail(segs, closingTail, langs, { isStreaming: false, finalizeMode: 'closed' });
      assert.equal(settled.hasCrossSegmentFence, true);
      assert.equal(settled.displayText, '收尾说明');
      assert.equal(settled.displayText.includes('"op":"commit"'), false);
      assert.equal(settled.copyText, '收尾说明\n\n[creative-doc · 3 ops]');
      assert.equal(settled.copyText.includes('"op":"commit"'), false);
      assert.equal(settled.preParsedArtifacts[0].state, 'closed');

      // Interrupted mid-fence before closing backticks
      const interrupted = projectLiveTurnTail(segs, '{"op":"insert","id":"b2","text":"cut"}', langs, {
        isStreaming: false,
        finalizeMode: 'interrupted',
      });
      assert.equal(interrupted.hasCrossSegmentFence, true);
      assert.equal(interrupted.displayText, '');
      assert.equal(interrupted.copyText.includes('"op":"insert"'), false);
      assert.equal(interrupted.preParsedArtifacts[0].state, 'interrupted');
    }

    // 4. Transient auth-wait (`bindingRev: null`) & sibling-app switch MUST NOT evict Session A's background run (P1-05)
    const artScopeA: LiveArtifactScopeIdentity = {
      tenantId: 't1',
      principalId: 'u1',
      sessionId: 'sess-a',
      appId: 'app-a',
      branchLeafId: 'leaf-a1',
      bindingRev: 7,
      authGen: 1,
    };
    const delScopeA: LiveDeliveryScopeIdentity = { ...artScopeA, appId: 'app-a' };
    let bgArtStore = beginLiveArtifactRun({}, artScopeA, 'run-a');
    bgArtStore = upsertLiveArtifactRunSnapshots(bgArtStore, artScopeA, 'run-a', lateParsed, 'live_stream');
    let bgDelStore = beginLiveDeliveryRun({}, delScopeA, 'run-a');
    bgDelStore = recordPublishedPendingDelivery(bgDelStore, delScopeA, 'run-a', {
      revision_id: 'rev-a1',
      filename: 'out.pdf',
      status: 'available',
    });

    // Switch to Session B while binding is still loading (`bindingRev: null`) -> Session A buckets preserved!
    bgArtStore = evictLiveArtifactsOutsideIdentity(bgArtStore, {
      tenantId: 't1',
      principalId: 'u1',
      appId: 'app-a',
      bindingRev: null,
      authGen: 1,
      scopeAppOnly: true,
    });
    bgDelStore = evictLiveDeliveriesOutsideIdentity(bgDelStore, {
      tenantId: 't1',
      principalId: 'u1',
      appId: 'app-a',
      bindingRev: null,
      authGen: 1,
      scopeAppOnly: true,
    });
    assert.equal(Object.keys(bgArtStore).length, 1);
    assert.equal(Object.keys(bgDelStore).length, 1);

    // Session B resolves on sibling `app-b` rev 12 (`scopeAppOnly: true`) -> Session A (`app-a` rev 7) still preserved!
    bgArtStore = evictLiveArtifactsOutsideIdentity(bgArtStore, {
      tenantId: 't1',
      principalId: 'u1',
      appId: 'app-b',
      bindingRev: 12,
      authGen: 1,
      scopeAppOnly: true,
    });
    bgDelStore = evictLiveDeliveriesOutsideIdentity(bgDelStore, {
      tenantId: 't1',
      principalId: 'u1',
      appId: 'app-b',
      bindingRev: 12,
      authGen: 1,
      scopeAppOnly: true,
    });
    assert.equal(Object.keys(bgArtStore).length, 1);
    assert.equal(Object.keys(bgDelStore).length, 1);

    // Real entitlement bump on `app-a` (rev 7 -> rev 8) DOES evict stale `app-a` rev 7 buckets!
    const evictedOnAppRevBump = evictLiveDeliveriesOutsideIdentity(bgDelStore, {
      tenantId: 't1',
      principalId: 'u1',
      appId: 'app-a',
      bindingRev: 8,
      authGen: 1,
      scopeAppOnly: true,
    });
    assert.equal(Object.keys(evictedOnAppRevBump).length, 0);

    // 5. Server `agent_end` leaf extraction (`payload.session.active_leaf_id`), strict target-branch rebind,
    //    and strict authoritative catalog + sessionDetail reconciliation gate (P1-05)
    assert.equal(
      extractCommittedLeafFromAgentEnd({
        run_id: 'r1',
        session: { session_id: 'sess-a', version: 2, active_leaf_id: 'leaf-X', message_count: 2 },
        status: 'completed',
      }),
      'leaf-X',
    );
    assert.equal(extractCommittedLeafFromAgentEnd({ run_id: 'r1', status: 'completed' }), null);

    // Sibling branches P -> X and P -> Y share ancestor P; MUST NEVER migrate X's run onto Y
    const treeEntries = [
      { entry_id: 'root', parent_entry_id: null },
      { entry_id: 'leaf-P', parent_entry_id: 'root' },
      { entry_id: 'leaf-X', parent_entry_id: 'leaf-P' },
      { entry_id: 'leaf-Y', parent_entry_id: 'leaf-P' },
    ];
    assert.equal(isBranchDescendant(treeEntries, 'leaf-X', 'leaf-P'), true);
    assert.equal(isBranchDescendant(treeEntries, 'leaf-Y', 'leaf-P'), true);

    const queueWithTarget = [
      { runId: 'run-x', artScope: { ...artScopeA, branchLeafId: 'leaf-P' }, delScope: { ...delScopeA, branchLeafId: 'leaf-P' }, targetLeafId: 'leaf-X' },
    ];
    const queueWithoutTarget = [
      { runId: 'run-unknown', artScope: { ...artScopeA, branchLeafId: 'leaf-P' }, delScope: { ...delScopeA, branchLeafId: 'leaf-P' }, targetLeafId: null },
    ];

    // Catalog failed (403) -> nothing applied, entry stays queued
    const onCatalogFail = partitionEligibleBackgroundRebinds(queueWithTarget, {
      catalogAuthoritative: false,
      loadedLeafId: 'leaf-X',
      treeEntries,
    });
    assert.equal(onCatalogFail.eligible.length, 0);
    assert.equal(onCatalogFail.remaining.length, 1);

    // Authoritative catalog on sibling branch Y (same parent P!) -> MUST NOT migrate onto Y
    const onSiblingY = partitionEligibleBackgroundRebinds(queueWithTarget, {
      catalogAuthoritative: true,
      loadedLeafId: 'leaf-Y',
      treeEntries,
    });
    assert.equal(onSiblingY.eligible.length, 0);
    assert.equal(onSiblingY.remaining.length, 1);

    // Missing verified targetLeafId -> MUST NOT infer ownership from common ancestor P
    const onMissingTarget = partitionEligibleBackgroundRebinds(queueWithoutTarget, {
      catalogAuthoritative: true,
      loadedLeafId: 'leaf-Y',
      treeEntries,
    });
    assert.equal(onMissingTarget.eligible.length, 0);
    assert.equal(onMissingTarget.remaining.length, 1);

    // Authoritative catalog on exact committed target leaf X -> cleanly eligible for migration
    const onExactTargetX = partitionEligibleBackgroundRebinds(queueWithTarget, {
      catalogAuthoritative: true,
      loadedLeafId: 'leaf-X',
      treeEntries,
    });
    assert.equal(onExactTargetX.eligible.length, 1);
    assert.equal(onExactTargetX.remaining.length, 0);

    // Strict authoritative catalog reconciliation gate rejects null / foreign / version-mismatched sessionDetail
    const authCatalog = { session: 'sess-a', leafId: 'leaf-X', version: 2, authoritative: true };
    assert.equal(
      isCatalogAuthoritativeForReconcile({
        selectedSessionId: 'sess-a',
        activeLeafId: 'leaf-X',
        treeVersion: 2,
        sessionDetail: null,
        catalog: authCatalog,
      }),
      false,
    );
    assert.equal(
      isCatalogAuthoritativeForReconcile({
        selectedSessionId: 'sess-a',
        activeLeafId: 'leaf-X',
        treeVersion: 2,
        sessionDetail: { session_id: 'sess-other', version: 2 },
        catalog: authCatalog,
      }),
      false,
    );
    assert.equal(
      isCatalogAuthoritativeForReconcile({
        selectedSessionId: 'sess-a',
        activeLeafId: 'leaf-X',
        treeVersion: 2,
        sessionDetail: { session_id: 'sess-a', version: 1 },
        catalog: authCatalog,
      }),
      false,
    );
    assert.equal(
      isCatalogAuthoritativeForReconcile({
        selectedSessionId: 'sess-a',
        activeLeafId: 'leaf-X',
        treeVersion: 2,
        sessionDetail: { session_id: 'sess-a', version: 2 },
        catalog: authCatalog,
      }),
      true,
    );
  });
});
