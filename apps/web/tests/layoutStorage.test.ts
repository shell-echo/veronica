import assert from 'node:assert/strict';
import test from 'node:test';
import {
  DEFAULT_LEFT_RAIL_WIDTH,
  DEFAULT_RIGHT_CANVAS_WIDTH,
  MAX_LEFT_RAIL_WIDTH,
  MIN_CENTER_PANE_WIDTH,
  MIN_LEFT_RAIL_WIDTH,
  MIN_RIGHT_CANVAS_WIDTH,
  clampWorkspacePaneWidths,
  computeResponsiveWorkspaceWidths,
  loadWorkspaceLayoutPrefs,
  parseWorkspaceLayoutPrefs,
  saveWorkspaceLayoutPrefs,
} from '../lib/workspace/layoutStorage.ts';

function createMemoryStorage(initial: Record<string, string> = {}) {
  const store = new Map<string, string>(Object.entries(initial));
  return {
    getItem: (key: string) => store.get(key) ?? null,
    setItem: (key: string, val: string) => {
      store.set(key, val);
    },
    removeItem: (key: string) => {
      store.delete(key);
    },
  };
}

test('parseWorkspaceLayoutPrefs clamps out-of-range widths and infers custom flags', () => {
  assert.equal(parseWorkspaceLayoutPrefs(null), null);
  assert.equal(parseWorkspaceLayoutPrefs('not-json'), null);
  assert.equal(parseWorkspaceLayoutPrefs('[]'), null);

  const parsed = parseWorkspaceLayoutPrefs(
    JSON.stringify({
      left: 999,
      right: 120,
      leftOpen: false,
      rightOpen: true,
      rightExpanded: true,
    }),
  );
  assert.deepEqual(parsed, {
    left: MAX_LEFT_RAIL_WIDTH,
    right: MIN_RIGHT_CANVAS_WIDTH,
    leftOpen: false,
    rightOpen: true,
    rightExpanded: true,
    leftCustom: true,
    rightCustom: true,
  });

  const legacyDefaults = parseWorkspaceLayoutPrefs(
    JSON.stringify({ left: DEFAULT_LEFT_RAIL_WIDTH, right: DEFAULT_RIGHT_CANVAS_WIDTH }),
  );
  assert.deepEqual(legacyDefaults, {
    left: DEFAULT_LEFT_RAIL_WIDTH,
    right: DEFAULT_RIGHT_CANVAS_WIDTH,
    leftOpen: true,
    rightOpen: true,
    rightExpanded: false,
    leftCustom: false,
    rightCustom: false,
  });

  const partial = parseWorkspaceLayoutPrefs(JSON.stringify({ left: 320 }));
  assert.deepEqual(partial, {
    left: 320,
    right: DEFAULT_RIGHT_CANVAS_WIDTH,
    leftOpen: true,
    rightOpen: true,
    rightExpanded: false,
    leftCustom: true,
    rightCustom: false,
  });
});

test('computeResponsiveWorkspaceWidths scales cleanly from 1024px laptop to 2560px+ ultrawide', () => {
  const compact = computeResponsiveWorkspaceWidths(1024);
  assert.ok(compact.left >= 236 && compact.right >= 380);
  assert.ok(1024 - compact.left - compact.right >= MIN_CENTER_PANE_WIDTH);

  const fhd = computeResponsiveWorkspaceWidths(1920);
  assert.ok(fhd.right > 750 && fhd.right < 900);
  assert.ok(1920 - fhd.left - fhd.right >= 750);

  const ultrawide = computeResponsiveWorkspaceWidths(2560);
  assert.ok(ultrawide.right >= 1050 && ultrawide.right <= 1300);
  assert.ok(2560 - ultrawide.left - ultrawide.right >= 1000);
});

test('clampWorkspacePaneWidths preserves center min width on narrow viewports and adapts non-custom widths on ultrawide', () => {
  const adaptiveUltrawide = clampWorkspacePaneWidths({
    left: DEFAULT_LEFT_RAIL_WIDTH,
    right: DEFAULT_RIGHT_CANVAS_WIDTH,
    leftOpen: true,
    rightOpen: true,
    rightExpanded: false,
    containerWidth: 2560,
    leftCustom: false,
    rightCustom: false,
  });
  assert.ok(adaptiveUltrawide.right >= 1050, 'non-custom right pane should scale up on 2560px monitors');

  const wide = clampWorkspacePaneWidths({
    left: 360,
    right: 620,
    leftOpen: true,
    rightOpen: true,
    rightExpanded: false,
    containerWidth: 1600,
    leftCustom: true,
    rightCustom: true,
  });
  assert.deepEqual(wide, { left: 360, right: 620 });

  const narrow = clampWorkspacePaneWidths({
    left: 360,
    right: 620,
    leftOpen: true,
    rightOpen: true,
    rightExpanded: false,
    containerWidth: 1080,
    leftCustom: true,
    rightCustom: true,
  });
  assert.ok(narrow.left >= MIN_LEFT_RAIL_WIDTH);
  assert.ok(narrow.right >= MIN_RIGHT_CANVAS_WIDTH);
  assert.ok(1080 - narrow.left - narrow.right >= MIN_CENTER_PANE_WIDTH);
});

test('loadWorkspaceLayoutPrefs prefers localStorage and migrates legacy sessionStorage on save', () => {
  const key = 'veronica_ws_layout:acme:bob';
  const local = createMemoryStorage();
  const legacy = createMemoryStorage({
    [key]: JSON.stringify({ left: 312, right: 540 }),
  });

  const migrated = loadWorkspaceLayoutPrefs(key, local, legacy);
  assert.deepEqual(migrated, {
    left: 312,
    right: 540,
    leftOpen: true,
    rightOpen: true,
    rightExpanded: false,
    leftCustom: true,
    rightCustom: true,
  });

  saveWorkspaceLayoutPrefs(key, migrated!, local, legacy);
  assert.equal(legacy.getItem(key), null);
  assert.deepEqual(loadWorkspaceLayoutPrefs(key, local, legacy), migrated);

  // Subsequent load reads localStorage directly even after clearing legacy
  const updated = { ...migrated!, left: DEFAULT_LEFT_RAIL_WIDTH + 40, leftOpen: false };
  saveWorkspaceLayoutPrefs(key, updated, local, legacy);
  assert.deepEqual(loadWorkspaceLayoutPrefs(key, local, legacy), updated);
});
