import test from 'node:test';
import assert from 'node:assert/strict';
import type { WorkspaceInspectorPanel } from '../plugins/registry.ts';
import {
  buildMinimalInspectorMatchContext,
  reconcileKeepAlivePanels,
  selectIntentMatchedPanel,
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
