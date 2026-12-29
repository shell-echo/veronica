import assert from 'node:assert/strict';
import test from 'node:test';
import {
  buildCanvasViewStorageKey,
  isPersistableInspectorTab,
  isSafePersistedSandboxPath,
  loadCanvasViewState,
  resolvePersistedArtifactId,
  resolvePersistedCanvasTab,
  resolvePersistedSandboxFile,
  updatePersistedArtifactId,
  updatePersistedCanvasTab,
  updatePersistedSandboxFile,
} from '../lib/workspace/canvasViewState.ts';

function createMemoryStorage(): Pick<Storage, 'getItem' | 'setItem'> {
  const map = new Map<string, string>();
  return {
    getItem: (k) => (map.has(k) ? map.get(k)! : null),
    setItem: (k, v) => {
      map.set(k, v);
    },
  };
}

test('canvasViewState persists right-panel tab per tenant/app/session and ignores ephemeral doc tabs', () => {
  const storage = createMemoryStorage();
  const key = buildCanvasViewStorageKey('acme:plat-admin', 'dev-copilot');

  updatePersistedCanvasTab(key, 'sess-1', 'files', storage);
  updatePersistedCanvasTab(key, 'sess-2', 'screen', storage);
  // Ephemeral doc tabs must not overwrite durable tab selection
  const ignored = updatePersistedCanvasTab(key, 'sess-1', 'doc:rev_123', storage);
  assert.equal(ignored, null);

  const loaded = loadCanvasViewState(key, storage);
  assert.deepEqual(resolvePersistedCanvasTab(loaded, 'sess-1'), {
    tab: 'files',
    hasExplicitSessionTab: true,
  });
  assert.deepEqual(resolvePersistedCanvasTab(loaded, 'sess-2'), {
    tab: 'screen',
    hasExplicitSessionTab: true,
  });
  assert.deepEqual(resolvePersistedCanvasTab(loaded, 'sess-new'), {
    tab: 'screen',
    hasExplicitSessionTab: false,
  });
});

test('canvasViewState persists and validates sandbox file paths and artifact ids safely', () => {
  const storage = createMemoryStorage();
  const key = buildCanvasViewStorageKey('acme:alice', '');

  assert.equal(isSafePersistedSandboxPath('/mnt/user-data/workspace/build_morph.py'), true);
  assert.equal(isSafePersistedSandboxPath('/mnt/user-data/../../etc/passwd'), false);
  assert.equal(isSafePersistedSandboxPath('/etc/passwd'), false);
  assert.equal(isPersistableInspectorTab('panel:custom.panel_1'), true);
  assert.equal(isPersistableInspectorTab('doc:abc'), false);

  updatePersistedSandboxFile(key, 'sess-1', '/mnt/user-data/workspace/build_morph.py', storage);
  updatePersistedArtifactId(key, 'sess-1', 'rev_001', storage);

  let loaded = loadCanvasViewState(key, storage);
  assert.equal(resolvePersistedSandboxFile(loaded, 'sess-1'), '/mnt/user-data/workspace/build_morph.py');
  assert.equal(resolvePersistedArtifactId(loaded, 'sess-1'), 'rev_001');

  // Closing file clears only that session's file entry
  updatePersistedSandboxFile(key, 'sess-1', null, storage);
  loaded = loadCanvasViewState(key, storage);
  assert.equal(resolvePersistedSandboxFile(loaded, 'sess-1'), null);
  assert.equal(resolvePersistedArtifactId(loaded, 'sess-1'), 'rev_001');
});

test('canvasViewState enforces bounded LRU retention across many sessions', () => {
  const storage = createMemoryStorage();
  const key = buildCanvasViewStorageKey('acme:bob', null);
  for (let i = 0; i < 60; i += 1) {
    updatePersistedCanvasTab(key, `sess-${i}`, i % 2 === 0 ? 'files' : 'artifacts', storage);
  }
  const loaded = loadCanvasViewState(key, storage);
  assert.equal(Object.keys(loaded.sessionTabs).length, 48);
  assert.equal(loaded.sessionTabs['sess-0'], undefined);
  assert.equal(loaded.sessionTabs['sess-59'], 'artifacts');
});
