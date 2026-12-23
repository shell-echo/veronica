import test from 'node:test';
import assert from 'node:assert/strict';
import {
  extractPersistedExecutionSteps,
  formatToolResultHuman,
  groupConversationMessages,
  type WorkspaceSessionMessage,
} from '../lib/workspace/toolPresentation.ts';

test('groupConversationMessages folds multi-step tool calls & raw JSON tool results into one assistant turn', () => {
  const messages: WorkspaceSessionMessage[] = [
    { role: 'user', content: 'Analyze agent trends in sandbox' },
    {
      role: 'assistant',
      content: 'Running Python analysis first.',
      tool_calls: [
        {
          call_id: 'call_1',
          name: 'sandbox_python',
          arguments_json: JSON.stringify({ code: 'print("rows=42")\nprint("done")' }),
        },
        {
          call_id: 'call_2',
          name: 'sandbox_write_file',
          arguments_json: JSON.stringify({ path: '/mnt/user-data/outputs/report.md', content: '# Report' }),
        },
      ],
    },
    {
      role: 'tool',
      tool_call_id: 'call_1',
      content: JSON.stringify({ ok: true, stdout: 'rows=42\ndone\n', stderr: '', result: '' }),
    },
    {
      role: 'tool',
      tool_call_id: 'call_2',
      content: JSON.stringify({ ok: true, path: '/mnt/user-data/outputs/report.md', size: 2048 }),
    },
    {
      role: 'assistant',
      content: 'Here is your final Markdown summary.',
      tool_calls: [],
    },
  ];

  const grouped = groupConversationMessages(messages, 'zh-CN');
  assert.equal(grouped.length, 2);
  assert.equal(grouped[0].kind, 'user');
  assert.equal(grouped[1].kind, 'assistant_turn');
  if (grouped[1].kind === 'assistant_turn') {
    assert.equal(grouped[1].steps.length, 2);
    assert.equal(grouped[1].steps[0].toolName, 'sandbox_python');
    assert.equal(grouped[1].steps[0].status, 'success');
    assert.equal(grouped[1].steps[0].narration, 'Running Python analysis first.');
    assert.match(grouped[1].steps[0].summary, /rows=42/);
    assert.equal(grouped[1].steps[1].toolName, 'sandbox_write_file');
    assert.equal(grouped[1].steps[1].argsPreview, '/mnt/user-data/outputs/report.md');
    assert.match(grouped[1].steps[1].summary, /2\.0 KB/);
    assert.equal(grouped[1].finalMessage?.content, 'Here is your final Markdown summary.');
  }

  const persisted = extractPersistedExecutionSteps(messages, 'en');
  assert.equal(persisted.length, 2);
});

test('formatToolResultHuman translates air-gapped DNS errors and never leaks raw JSON into summaries', () => {
  const res = formatToolResultHuman(
    'sandbox_exec',
    {
      capability: 'coding',
      exit_code: 6,
      ok: false,
      stderr: '',
      stdout: 'curl: (6) Could not resolve host: www.youtube.com (Could not contact DNS servers)\n',
      truncated: false,
    },
    'zh-CN',
  );
  assert.equal(res.status, 'error');
  assert.match(res.summary, /离线隔离/);
  assert.doesNotMatch(res.summary, /"exit_code"/);

  const cap = formatToolResultHuman(
    'sandbox_ensure_capability',
    {
      capability: 'browser',
      ok: true,
      ensured: { reused: false },
    },
    'zh-CN',
  );
  assert.equal(cap.status, 'success');
  assert.match(cap.summary, /浏览器/);
  assert.doesNotMatch(cap.summary, /"ensured"/);
});

test('groupConversationMessages binds each task plan independently to its own assistant turn', () => {
  const messages: WorkspaceSessionMessage[] = [
    { role: 'user', content: 'Task 1' },
    {
      role: 'assistant',
      content: '',
      tool_calls: [{ call_id: 'p1', name: 'update_plan', arguments_json: '{}' }],
    },
    {
      role: 'tool',
      tool_call_id: 'p1',
      content: JSON.stringify({
        ok: true,
        plan: { goal: 'Goal 1', steps: [{ id: 's1', title: 'Step 1', status: 'done' }] },
      }),
    },
    { role: 'assistant', content: 'Task 1 complete.' },
    { role: 'user', content: 'Task 2' },
    {
      role: 'assistant',
      content: '',
      tool_calls: [{ call_id: 'p2', name: 'update_plan', arguments_json: '{}' }],
    },
    {
      role: 'tool',
      tool_call_id: 'p2',
      content: JSON.stringify({
        ok: true,
        plan: {
          goal: 'Goal 2',
          steps: [
            { id: 's1', title: 'Step A', status: 'done' },
            { id: 's2', title: 'Step B', status: 'in_progress' },
          ],
        },
      }),
    },
    { role: 'assistant', content: 'Task 2 complete.' },
  ];

  const grouped = groupConversationMessages(messages, 'zh-CN');
  assert.equal(grouped.length, 4);
  assert.equal(grouped[1].kind, 'assistant_turn');
  assert.equal(grouped[3].kind, 'assistant_turn');
  if (grouped[1].kind === 'assistant_turn' && grouped[3].kind === 'assistant_turn') {
    assert.equal(grouped[1].plan?.goal, 'Goal 1');
    assert.equal(grouped[1].plan?.steps.length, 1);
    assert.equal(grouped[3].plan?.goal, 'Goal 2');
    assert.equal(grouped[3].plan?.steps.length, 2);
  }
});

test('extractPlanFromSteps preserves adaptive revision metadata and skipped steps', () => {
  const messages: WorkspaceSessionMessage[] = [
    { role: 'user', content: 'Analyze with pandas or fallback' },
    {
      role: 'assistant',
      content: '',
      tool_calls: [{ call_id: 'p-adapt', name: 'update_plan', arguments_json: '{}' }],
    },
    {
      role: 'tool',
      tool_call_id: 'p-adapt',
      content: JSON.stringify({
        ok: true,
        plan: {
          goal: 'Analyze CSV',
          revision: 2,
          revision_reason: 'pandas missing; switched to stdlib csv',
          revisions: [{ revision: 2, reason: 'pandas missing; switched to stdlib csv' }],
          steps: [
            { id: 's1', title: 'Import pandas', status: 'skipped' },
            { id: 's2', title: 'Use stdlib csv', status: 'done' },
          ],
        },
      }),
    },
    { role: 'assistant', content: 'Done using stdlib csv.' },
  ];
  const grouped = groupConversationMessages(messages, 'zh-CN');
  assert.equal(grouped[1].kind, 'assistant_turn');
  if (grouped[1].kind === 'assistant_turn') {
    assert.equal(grouped[1].plan?.revision, 2);
    assert.match(grouped[1].plan?.revision_reason ?? '', /stdlib csv/);
    assert.equal(grouped[1].plan?.steps[0].status, 'skipped');
    assert.match(grouped[1].steps[0].summary, /已动态调整计划 v2/);
  }
});

test('duplicate call ids across turns keep each expected output local', () => {
  const items = groupConversationMessages(['a.pdf', 'b.pdf'].flatMap(expected_deliverable => [
    { role: 'user', content: 'plan' },
    { role: 'assistant', content: '', tool_calls: [{ name: 'update_plan', call_id: 'repeat' }] },
    { role: 'tool', tool_call_id: 'repeat', content: JSON.stringify({plan: {steps: [{title: 'write', expected_deliverable}]}}) },
    { role: 'assistant', content: 'ok' },
  ]), 'en');
  assert.deepEqual(items.flatMap(item => item.kind === 'assistant_turn' ? [item.plan?.steps[0].expected_deliverable] : []),
    ['a.pdf','b.pdf']);
});
