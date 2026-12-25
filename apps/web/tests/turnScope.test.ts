import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildSessionTaskMarkers,
  extractSessionTurnMetas,
  groupDeliveriesByTurn,
  isComputerToolName,
  resolveSingleStepSeekTarget,
  resolveTurnReplayScope,
} from '../lib/workspace/turnScope.ts';
import type { Delivery } from '../lib/workspace/artifacts.ts';
import type { GroupedConversationItem, WorkspaceSessionMessage } from '../lib/workspace/toolPresentation.ts';

function makeDelivery(id: string, entryId: string, filename: string): Delivery {
  return {
    delivery_id: id,
    artifact_id: `art-${id}`,
    revision_id: `rev-${id}`,
    sha256: 'abc',
    entry_id: entryId,
    filename,
    media_type: 'text/markdown',
    byte_length: 120,
    representation: 'utf8-text',
    acceptance: 'passed',
    status: 'available',
    expires: 0,
  };
}

test('isComputerToolName recognizes sandbox, browser, and desktop tools only', () => {
  assert.equal(isComputerToolName('sandbox_exec'), true);
  assert.equal(isComputerToolName('browser_open'), true);
  assert.equal(isComputerToolName('desktop_click'), true);
  assert.equal(isComputerToolName('web_search'), false);
  assert.equal(isComputerToolName('update_plan'), false);
  assert.equal(isComputerToolName(undefined), false);
});

test('resolveTurnReplayScope computes exact per-turn video & timeline boundaries and ignores other turns', () => {
  const chapters = [
    { event_id: 'e1', call_id: 'call-t1-a', offset_ms: 1000, end_offset_ms: 4000, tool_name: 'browser_open' },
    { event_id: 'e2', call_id: 'call-t1-b', offset_ms: 5000, end_offset_ms: 9000, tool_name: 'sandbox_exec' },
    { event_id: 'e3', call_id: 'call-t2-a', offset_ms: 20000, end_offset_ms: 25000, tool_name: 'sandbox_exec' },
  ];
  const events = [
    { event_id: 'e1', payload: { call_id: 'call-t1-a', tool_name: 'browser_open' } },
    { event_id: 'e2', payload: { call_id: 'call-t1-b', tool_name: 'sandbox_exec' } },
    { event_id: 'e3', payload: { call_id: 'call-t2-a', tool_name: 'sandbox_exec' } },
  ];

  const turn1 = resolveTurnReplayScope({
    turnLabel: '任务 1 · 收集行情',
    callIds: ['call-t1-a', 'call-t1-b'],
    chapters,
    timelineEvents: events,
    videoDurationMs: 30000,
  });
  assert.deepEqual(turn1, {
    turnLabel: '任务 1 · 收集行情',
    rangeStartMs: 1000,
    rangeEndMs: 9000,
    startEventIndex: 0,
    endEventIndex: 1,
    matchedChapterCount: 2,
    matchedEventCount: 2,
  });

  const missing = resolveTurnReplayScope({
    turnLabel: '任务 3 · 未知',
    callIds: ['call-does-not-exist'],
    chapters,
    timelineEvents: events,
    videoDurationMs: 30000,
  });
  assert.equal(missing, null);
});

test('resolveSingleStepSeekTarget matches exact call_id and never falls back to another turn with same toolName', () => {
  const chapters = [
    { event_id: 'e1', call_id: 'call-1', offset_ms: 1500, tool_name: 'sandbox_exec' },
    { event_id: 'e2', call_id: 'call-2', offset_ms: 12000, tool_name: 'sandbox_exec' },
  ];
  const events = [
    { event_id: 'e1', payload: { call_id: 'call-1', tool_name: 'sandbox_exec' } },
    { event_id: 'e2', payload: { call_id: 'call-2', tool_name: 'sandbox_exec' } },
  ];

  assert.deepEqual(
    resolveSingleStepSeekTarget({
      callId: 'call-1',
      toolName: 'sandbox_exec',
      chapters,
      timelineEvents: events,
    }),
    { offsetMs: 1500, eventIndex: 0 },
  );

  // Explicit callId not present -> must return null instead of jumping to call-2 just because toolName matches!
  assert.deepEqual(
    resolveSingleStepSeekTarget({
      callId: 'call-missing',
      toolName: 'sandbox_exec',
      chapters,
      timelineEvents: events,
    }),
    { offsetMs: null, eventIndex: null },
  );
});

test('groupDeliveriesByTurn attributes deliveries to their originating turns cleanly', () => {
  const messages: WorkspaceSessionMessage[] = [
    { role: 'user', content: '收集大A行情', entry_id: 'u1' },
    { role: 'assistant', content: '行情报告已生成', entry_id: 'a1' },
    { role: 'user', content: '再生成PPT大纲', entry_id: 'u2' },
    { role: 'assistant', content: '大纲已生成', entry_id: 'a2' },
  ];
  const grouped: GroupedConversationItem[] = [
    { kind: 'user', idx: 0, message: messages[0] },
    { kind: 'assistant_turn', idx: 1, lastIdx: 1, steps: [], plan: null, finalMessage: messages[1] },
    { kind: 'user', idx: 2, message: messages[2] },
    { kind: 'assistant_turn', idx: 3, lastIdx: 3, steps: [], plan: null, finalMessage: messages[3] },
  ];
  const deliveries = [
    makeDelivery('d1', 'a1', 'market.md'),
    makeDelivery('d2', 'a2', 'slides.pptx'),
    makeDelivery('d3', 'orphan', 'extra.csv'),
  ];

  const groups = groupDeliveriesByTurn(deliveries, grouped, messages, 'zh-CN');
  assert.equal(groups.length, 3);
  assert.equal(groups[0].turnNumber, 1);
  assert.equal(groups[0].anchorKey, 'assistant-turn-1');
  assert.equal(groups[0].promptPreview, '收集大A行情');
  assert.match(groups[0].label, /任务 1 · 收集大A行情/);
  assert.deepEqual(groups[0].files.map((f) => f.filename), ['market.md']);
  assert.equal(groups[1].turnNumber, 2);
  assert.equal(groups[1].anchorKey, 'assistant-turn-3');
  assert.equal(groups[1].promptPreview, '再生成PPT大纲');
  assert.match(groups[1].label, /任务 2 · 再生成PPT大纲/);
  assert.deepEqual(groups[1].files.map((f) => f.filename), ['slides.pptx']);
  assert.deepEqual(groups[2].files.map((f) => f.filename), ['extra.csv']);
});

test('extractSessionTurnMetas and buildSessionTaskMarkers produce ordered task divider markers', () => {
  const messages: WorkspaceSessionMessage[] = [
    { role: 'user', content: '查行情', entry_id: 'u1' },
    { role: 'assistant', content: 'done 1', entry_id: 'a1' },
    { role: 'user', content: '跑脚本', entry_id: 'u2' },
    { role: 'assistant', content: 'done 2', entry_id: 'a2' },
  ];
  const grouped: GroupedConversationItem[] = [
    { kind: 'user', idx: 0, message: messages[0] },
    {
      kind: 'assistant_turn',
      idx: 1,
      lastIdx: 1,
      steps: [{ id: 's1', callId: 'c1', toolName: 'browser_open', status: 'success', summary: 'ok', argsPreview: '' }],
      plan: null,
      finalMessage: messages[1],
    },
    { kind: 'user', idx: 2, message: messages[2] },
    {
      kind: 'assistant_turn',
      idx: 3,
      lastIdx: 3,
      steps: [{ id: 's2', callId: 'c2', toolName: 'sandbox_exec', status: 'success', summary: 'ok', argsPreview: '' }],
      plan: null,
      finalMessage: messages[3],
    },
  ];
  const metas = extractSessionTurnMetas(grouped, 'zh-CN');
  assert.equal(metas.length, 2);
  assert.equal(metas[0].shortLabel, '任务 1');
  assert.equal(metas[1].shortLabel, '任务 2');

  const markers = buildSessionTaskMarkers({
    turnMetas: metas,
    chapters: [
      { event_id: 'e1', call_id: 'c1', offset_ms: 1000, end_offset_ms: 5000, tool_name: 'browser_open' },
      { event_id: 'e2', call_id: 'c2', offset_ms: 12000, end_offset_ms: 18000, tool_name: 'sandbox_exec' },
    ],
    timelineEvents: [
      { event_id: 'e1', payload: { call_id: 'c1', tool_name: 'browser_open' } },
      { event_id: 'e2', payload: { call_id: 'c2', tool_name: 'sandbox_exec' } },
    ],
    videoDurationMs: 20000,
  });
  assert.equal(markers.length, 2);
  assert.equal(markers[0].startMs, 1000);
  assert.equal(markers[1].startMs, 12000);
  assert.equal(markers[1].startEventIndex, 1);
});
