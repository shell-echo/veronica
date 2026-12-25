import test from 'node:test';
import assert from 'node:assert/strict';
import type { WorkspaceInspectorPanel } from '../plugins/registry.ts';
import {
  SANDBOX_FILES_PROFILE_REF,
  SANDBOX_OBSERVATION_PROFILE_REF,
  buildMinimalInspectorMatchContext,
  buildSandboxMountKey,
  reconcileKeepAlivePanels,
  resolveSafeInspectorTab,
  resolveWorkspaceInspectorLayout,
  selectIntentMatchedPanel,
  type CapabilityUiPolicy,
  type MountedKeepAlivePanel,
} from '../lib/workspace/inspectorPanels.ts';

function makePanel(
  id: string,
  opts: Partial<WorkspaceInspectorPanel> = {},
): WorkspaceInspectorPanel {
  return {
    id,
    label: id,
    permission: 'sandbox:observe',
    render: () => null,
    ...opts,
  };
}

test('Workspace Inspector intent matching picks highest positive score and isolates throwing matchers', () => {
  const ctx = buildMinimalInspectorMatchContext({
    activeSkillCategory: 'engineering',
    enabledCapabilityProfiles: ['veronica.sandbox.exec@1.0.0/exec-v1'],
    activeToolKinds: ['sandbox_exec'],
    artifactMediaTypes: ['html'],
    hasActiveLiveSession: true,
  });

  const broken = makePanel('broken', {
    match: () => {
      throw new Error('boom');
    },
  });
  const low = makePanel('low', { match: () => 10 });
  const high = makePanel('preview', {
    match: (m) => (m.artifactMediaTypes.includes('html') ? 90 : 0),
  });

  const picked = selectIntentMatchedPanel([broken, low, high], ctx);
  assert.equal(picked?.id, 'preview');
});

test('Keep-alive panel survives tab switch within same session and immediately evicts on session switch, auth revocation, or erasure', () => {
  const preview = makePanel('live-preview', { keepAlive: true });
  const ephemeral = makePanel('ephemeral', { keepAlive: false });
  const scopeA = {
    tenantId: 'acme',
    principalId: 'alice',
    sessionId: 'sess-A',
    bindingRev: 1,
    authGen: 1,
  };

  // 1. Activate live-preview in Session A -> mounted
  let state: MountedKeepAlivePanel[] = [];
  let res = reconcileKeepAlivePanels(state, {
    scope: scopeA,
    authorizedPanels: [preview, ephemeral],
    activePanelId: 'live-preview',
  });
  state = res.mounted;
  assert.equal(state.length, 1);
  assert.equal(res.evictedPanelIds.length, 0);

  // 2. Switch to another tab (activePanelId = null) inside SAME Session A -> stays mounted!
  res = reconcileKeepAlivePanels(state, {
    scope: scopeA,
    authorizedPanels: [preview, ephemeral],
    activePanelId: null,
  });
  state = res.mounted;
  assert.equal(state.length, 1);
  assert.equal(res.evictedPanelIds.length, 0);

  // 3. Switch to Session B -> Session A panel IMMEDIATELY evicted!
  res = reconcileKeepAlivePanels(state, {
    scope: { ...scopeA, sessionId: 'sess-B' },
    authorizedPanels: [preview, ephemeral],
    activePanelId: null,
  });
  assert.equal(res.mounted.length, 0);
  assert.deepEqual(res.evictedPanelIds, ['live-preview']);

  // 4. Re-mount in Session A, then revoke permission (removed from authorizedPanels) -> IMMEDIATELY evicted!
  res = reconcileKeepAlivePanels([], {
    scope: scopeA,
    authorizedPanels: [preview],
    activePanelId: 'live-preview',
  });
  state = res.mounted;
  res = reconcileKeepAlivePanels(state, {
    scope: scopeA,
    authorizedPanels: [],
    activePanelId: 'live-preview',
  });
  assert.equal(res.mounted.length, 0);
  assert.deepEqual(res.evictedPanelIds, ['live-preview']);

  // 5. Re-mount in Session A, then trigger BP03R2 erasure -> IMMEDIATELY evicted!
  res = reconcileKeepAlivePanels([], {
    scope: scopeA,
    authorizedPanels: [preview],
    activePanelId: 'live-preview',
  });
  res = reconcileKeepAlivePanels(res.mounted, {
    scope: { ...scopeA, erased: true },
    authorizedPanels: [preview],
    activePanelId: 'live-preview',
  });
  assert.equal(res.mounted.length, 0);
  assert.deepEqual(res.evictedPanelIds, ['live-preview']);
});

function makePolicy(overrides: Partial<CapabilityUiPolicy> = {}): CapabilityUiPolicy {
  return {
    enforced: true,
    entitlement_version: 1,
    sandbox_enabled: false,
    allowed_sandbox_profiles: [],
    max_sandbox_connections: 0,
    allow_tenant_custom_modules: false,
    allowed_ui_skills: [],
    default_ui_skill_id: null,
    allowed_ui_extensions: [],
    default_sandbox_connection_id: null,
    application: null,
    ...overrides,
  };
}

test('Workspace Canvas layout fails closed while loading/error and omits Sandbox tabs for zero-sandbox apps', () => {
  const flutterPanel = makePanel('flutter-preview', { placement: 'primary' });

  // Loading / error -> fail closed, never mount Sandbox
  const loadingLayout = resolveWorkspaceInspectorLayout({
    policyStatus: 'loading',
    uiPolicy: makePolicy({ sandbox_enabled: true, allowed_sandbox_profiles: [SANDBOX_OBSERVATION_PROFILE_REF] }),
    authorizedPluginPanels: [],
  });
  assert.equal(loadingLayout.canMountSandbox, false);
  assert.deepEqual(loadingLayout.primaryTabs, ['artifacts', 'tools', 'tree']);
  assert.equal(loadingLayout.defaultTab, 'artifacts');
  assert.equal(resolveSafeInspectorTab('screen', loadingLayout), 'artifacts');

  // Zero-sandbox app (readonly-analyst) with an authorized primary plugin panel
  const zeroSbxLayout = resolveWorkspaceInspectorLayout({
    policyStatus: 'ready',
    uiPolicy: makePolicy({ sandbox_enabled: false }),
    authorizedPluginPanels: [flutterPanel],
  });
  assert.equal(zeroSbxLayout.canMountSandbox, false);
  assert.equal(zeroSbxLayout.canMountScreen, false);
  assert.equal(zeroSbxLayout.canMountFiles, false);
  assert.deepEqual(zeroSbxLayout.primaryTabs, ['artifacts', 'tools', 'tree', 'panel:flutter-preview']);
  assert.equal(resolveSafeInspectorTab('files', zeroSbxLayout), 'artifacts');
  assert.equal(resolveSafeInspectorTab('panel:flutter-preview', zeroSbxLayout), 'panel:flutter-preview');
});

test('Workspace Canvas layout separates files-only vs full sandbox profiles and derives isolated mount keys', () => {
  // Files-only sandbox -> mounts Files, never mounts Screen
  const filesOnly = resolveWorkspaceInspectorLayout({
    policyStatus: 'ready',
    uiPolicy: makePolicy({
      sandbox_enabled: true,
      allowed_sandbox_profiles: [SANDBOX_FILES_PROFILE_REF],
    }),
    authorizedPluginPanels: [],
  });
  assert.equal(filesOnly.canMountSandbox, true);
  assert.equal(filesOnly.canMountScreen, false);
  assert.equal(filesOnly.canMountFiles, true);
  assert.deepEqual(filesOnly.primaryTabs, ['files', 'artifacts', 'tools']);
  assert.equal(filesOnly.defaultTab, 'files');
  assert.equal(resolveSafeInspectorTab('screen', filesOnly), 'files');

  // Full sandbox (observation + files) -> Screen, Files, Artifacts
  const fullSbx = resolveWorkspaceInspectorLayout({
    policyStatus: 'ready',
    uiPolicy: makePolicy({
      sandbox_enabled: true,
      allowed_sandbox_profiles: [SANDBOX_OBSERVATION_PROFILE_REF, SANDBOX_FILES_PROFILE_REF],
    }),
    authorizedPluginPanels: [],
  });
  assert.equal(fullSbx.canMountScreen, true);
  assert.equal(fullSbx.canMountFiles, true);
  assert.deepEqual(fullSbx.primaryTabs, ['screen', 'files', 'artifacts']);
  assert.equal(fullSbx.defaultTab, 'screen');

  // On-demand hiding: entitled full sandbox with NO current demand stays hidden until needed!
  const idleSbx = resolveWorkspaceInspectorLayout({
    policyStatus: 'ready',
    uiPolicy: makePolicy({
      sandbox_enabled: true,
      allowed_sandbox_profiles: [SANDBOX_OBSERVATION_PROFILE_REF, SANDBOX_FILES_PROFILE_REF],
    }),
    authorizedPluginPanels: [makePanel('legal-checklist', { placement: 'primary' })],
    sandboxDemanded: false,
  });
  assert.equal(idleSbx.sandboxCapable, true);
  assert.equal(idleSbx.canMountSandbox, false);
  assert.equal(idleSbx.canMountScreen, false);
  assert.equal(idleSbx.canMountFiles, false);
  assert.deepEqual(idleSbx.primaryTabs, ['artifacts', 'tools', 'tree', 'panel:legal-checklist']);
  assert.equal(idleSbx.defaultTab, 'artifacts');

  // Mount key changes on app or entitlement version change
  const k1 = buildSandboxMountKey({
    tenantId: 'acme',
    principalId: 'alice',
    sessionId: 's1',
    appId: 'dev-copilot',
    entitlementVersion: 1,
    authGen: 1,
  });
  const k2 = buildSandboxMountKey({
    tenantId: 'acme',
    principalId: 'alice',
    sessionId: 's1',
    appId: 'readonly-analyst',
    entitlementVersion: 1,
    authGen: 1,
  });
  assert.notEqual(k1, k2);
});

test('Intent-scoped primary plugin panels stay in overflow when unmatched and promote to primary when matched', () => {
  const legalPanel = makePanel('legal-review', {
    placement: 'primary',
    match: (ctx) => (ctx.activeSkillCategory === 'governance' ? 100 : 0),
  });
  const policy = makePolicy({
    sandbox_enabled: true,
    allowed_sandbox_profiles: [SANDBOX_OBSERVATION_PROFILE_REF, SANDBOX_FILES_PROFILE_REF],
  });

  // Unrelated conversation (e.g. stock lookup with no governance skill) -> tucked in overflowTabs
  const unmatched = resolveWorkspaceInspectorLayout({
    policyStatus: 'ready',
    uiPolicy: policy,
    authorizedPluginPanels: [legalPanel],
    sandboxDemanded: true,
    matchContext: buildMinimalInspectorMatchContext({ activeSkillCategory: null }),
  });
  assert.deepEqual(unmatched.primaryTabs, ['screen', 'files', 'artifacts']);
  assert.ok(unmatched.overflowTabs.includes('panel:legal-review'));

  // Matching governance conversation -> promoted directly into primaryTabs
  const matched = resolveWorkspaceInspectorLayout({
    policyStatus: 'ready',
    uiPolicy: policy,
    authorizedPluginPanels: [legalPanel],
    sandboxDemanded: true,
    matchContext: buildMinimalInspectorMatchContext({ activeSkillCategory: 'governance' }),
  });
  assert.deepEqual(matched.primaryTabs, ['screen', 'files', 'artifacts', 'panel:legal-review']);
  assert.ok(!matched.overflowTabs.includes('panel:legal-review'));
});
