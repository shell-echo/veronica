import assert from 'node:assert/strict';
import test from 'node:test';
import {
  buildReplayTimeline,
  classifyActivitySurface,
  formatLiveHudLabel,
  formatReplayChapterTitle,
  isOverlaySurface,
  isVisualToolName,
  mapRealGapToCompactMs,
  resolveReplayPosition,
  shouldAutoFollowVisualTool,
} from '../lib/workspace/visualSession.ts';

test('isVisualToolName classifies browser tools and visual capabilities accurately', () => {
  assert.equal(isVisualToolName('sandbox_browser_open'), true);
  assert.equal(isVisualToolName('sandbox_browser_snapshot'), true);
  assert.equal(isVisualToolName('sandbox_browser_action'), true);
  assert.equal(isVisualToolName('sandbox_ensure_capability', { capability: 'full' }), true);
  assert.equal(isVisualToolName('sandbox_ensure_capability', { capability: 'coding' }), false);
  assert.equal(isVisualToolName('sandbox_python'), false);
});

test('shouldAutoFollowVisualTool respects user pin, replay mode, files surface, and human control', () => {
  assert.equal(
    shouldAutoFollowVisualTool({
      followPolicy: 'auto',
      activeSurface: 'screen',
      viewMode: 'live',
      humanControlActive: false,
      toolName: 'sandbox_browser_open',
    }),
    true,
  );
  assert.equal(
    shouldAutoFollowVisualTool({
      followPolicy: 'pinned',
      activeSurface: 'screen',
      viewMode: 'live',
      humanControlActive: false,
      toolName: 'sandbox_browser_open',
    }),
    false,
  );
  assert.equal(
    shouldAutoFollowVisualTool({
      followPolicy: 'auto',
      activeSurface: 'screen',
      viewMode: 'replay',
      humanControlActive: false,
      toolName: 'sandbox_browser_action',
    }),
    false,
  );
  assert.equal(
    shouldAutoFollowVisualTool({
      followPolicy: 'auto',
      activeSurface: 'files',
      viewMode: 'live',
      humanControlActive: false,
      toolName: 'sandbox_browser_open',
    }),
    false,
  );
  assert.equal(
    shouldAutoFollowVisualTool({
      followPolicy: 'auto',
      activeSurface: 'screen',
      viewMode: 'live',
      humanControlActive: true,
      toolName: 'sandbox_browser_action',
    }),
    false,
  );
});

test('formatLiveHudLabel redacts typed browser text and flags CAPTCHA takeover clearly', () => {
  const typeLabel = formatLiveHudLabel(
    'sandbox_browser_action',
    { kind: 'type', ref: 1, text: 'super-secret-password-123' },
    'running',
    'zh-CN',
  );
  assert.equal(typeLabel.includes('super-secret'), false);
  assert.match(typeLabel, /键入内容/);

  const captchaLabel = formatLiveHudLabel('sandbox_browser_action', undefined, 'human_required', 'en');
  assert.match(captchaLabel, /Take Over/i);
});

test('buildReplayTimeline preserves real rhythm, compresses long waits, and binary-searches chapters', () => {
  const events = [
    {
      event_id: 'e1',
      seq: 1,
      kind: 'tool.started',
      summary: 'Open baidu',
      created_at: '2026-12-22T08:00:00.000Z',
      payload: { frame_asset_id: 'f1' },
    },
    {
      event_id: 'e2',
      seq: 2,
      kind: 'tool.completed',
      summary: 'Loaded baidu',
      created_at: '2026-12-22T08:00:00.800Z',
      payload: {},
    },
    {
      event_id: 'e3',
      seq: 3,
      kind: 'tool.started',
      summary: 'Type query',
      created_at: '2026-12-22T08:00:32.800Z', // 32s idle pause -> compressed
      payload: { frame_asset_id: 'f2' },
    },
  ];
  const tl = buildReplayTimeline(events);
  assert.equal(tl.mode, 'event_timeline');
  assert.equal(tl.entries.length, 3);
  assert.equal(tl.entries[0].offsetMs, 0);
  assert.equal(tl.entries[1].offsetMs, 800);
  assert.equal(tl.entries[1].activeFrameAssetId, 'f1'); // holds last valid frame
  assert.equal(tl.entries[2].compressedIdleSeconds, 32);
  assert.equal(tl.entries[2].offsetMs, 800 + mapRealGapToCompactMs(32000).compactMs);
  assert.equal(resolveReplayPosition(tl, 500)?.eventId, 'e1');
  assert.equal(resolveReplayPosition(tl, 900)?.eventId, 'e2');
  assert.equal(resolveReplayPosition(tl, 4000)?.eventId, 'e3');
});

test('buildReplayTimeline handles numeric Unix-second timestamps from Veronica backend', () => {
  const tl = buildReplayTimeline([
    { event_id: 'e1', seq: 1, kind: 'tool.started', summary: 'Open', created_at: 1797928200.0 },
    { event_id: 'e2', seq: 2, kind: 'tool.completed', summary: 'Done', created_at: 1797928201.2 },
  ]);
  assert.equal(tl.mode, 'event_timeline');
  assert.equal(tl.entries[1].offsetMs, 1200);
});

test('buildReplayTimeline falls back to step_only when timestamps are absent', () => {
  const tl = buildReplayTimeline([
    { event_id: 'e1', seq: 1, kind: 'tool.started', summary: 'Step 1' },
    { event_id: 'e2', seq: 2, kind: 'tool.completed', summary: 'Step 2' },
  ]);
  assert.equal(tl.mode, 'step_only');
});

test('classifyActivitySurface and formatReplayChapterTitle distinguish browser vs shell/code/file cleanly', () => {
  assert.equal(classifyActivitySurface('sandbox_browser_open'), 'browser');
  assert.equal(classifyActivitySurface('sandbox_exec'), 'shell');
  assert.equal(classifyActivitySurface('sandbox_python'), 'code');
  assert.equal(classifyActivitySurface('sandbox_write_file'), 'file');
  assert.equal(isOverlaySurface('shell'), true);
  assert.equal(isOverlaySurface('code'), true);
  assert.equal(isOverlaySurface('file'), true);
  assert.equal(isOverlaySurface('browser'), false);

  assert.match(
    formatReplayChapterTitle({ tool_name: 'sandbox_browser_open', url: 'https://cn.bing.com/search?q=a' }, 'zh-CN'),
    /打开网页 · cn\.bing\.com/,
  );
  assert.match(
    formatReplayChapterTitle({ tool_name: 'sandbox_exec', command: 'ls -la /mnt/user-data' }, 'zh-CN'),
    /执行 Shell · ls -la/,
  );
  assert.match(
    formatReplayChapterTitle({ tool_name: 'sandbox_write_file', path: '/mnt/user-data/outputs/a.md' }, 'zh-CN'),
    /写入文件 · a\.md/,
  );
});
