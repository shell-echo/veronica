import test from 'node:test';
import assert from 'node:assert/strict';
import {
  extractPersistedExecutionSteps,
  formatToolResultHuman,
  groupConversationMessages,
  runningStepIndex,
  summarizeToolArgsFromJson,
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

test('web steps show only matched, validated sources, with bounded text', () => {
  const row = {source_id: 'src_' + 'a'.repeat(20), content_digest: 'b'.repeat(64),
    url: 'https://example.org/page', title: 'Article', snippet: 'x'.repeat(500)};
  const sources = [null, {...row, url: 'javascript:void(0)'}, {...row, url: 'https://user:pass@example.org'}, row];
  const result = {ok: true, trust: 'untrusted_external_data', sources};
  const tool = {role: 'tool', tool_call_id: 'c', tool_name: 'web_search', content: JSON.stringify(result)};
  const steps = extractPersistedExecutionSteps([
    {role:'assistant', content:'', tool_calls:[{name:'web_search',call_id:'c'}]}, tool,
  ], 'zh-CN');
  assert.deepEqual(steps[0].sources, [{...row, retrieved_at:'', snippet:'x'.repeat(350)}]);
  assert.equal(extractPersistedExecutionSteps([tool], 'zh-CN')[0].sources, undefined);
  for (const url of ['javascript:void(0)', 'https://user:pass@example.org', 'data:text/plain,bad', 'broken']) {
    assert.deepEqual(formatToolResultHuman('web_fetch', {...result, sources:[{...row, url}]}, 'en').sources, []);
  }
  assert.deepEqual(formatToolResultHuman('web_search', {...result, trust:'other'}, 'en').sources, []);
  assert.equal(formatToolResultHuman('web_search', {...result, ok:false}, 'en').status, 'error');
});

test('missing tool result is not a success and file edits only preview the path', () => {
  const [edit] = extractPersistedExecutionSteps([{role:'assistant', content:'', tool_calls:[{
    call_id:'edit', name:'sandbox_str_replace', arguments_json:JSON.stringify({path:'note.md',old_str:'private',new_str:'new'}),
  }]}], 'zh-CN');
  assert.equal(edit.argsPreview, 'note.md');
  assert.equal(edit.status, 'error');
  assert.match(edit.summary, /未收到/);
});

test('web search preview only includes a redacted query', () => {
  const args = JSON.stringify({query:'news token=private Bearer abcdefghijkl', extra:'hidden'});
  assert.equal(summarizeToolArgsFromJson('web_search',args,'en'), 'news [REDACTED] [REDACTED]');
  assert.equal(summarizeToolArgsFromJson('web_fetch',args,'en'), '');
});

test('reused call IDs settle only the active call of the same tool', () => {
  const base = {id:'1', callId:'same', toolName:'web_search', summary:'', argsPreview:''};
  const steps = [{...base, status:'error' as const}, {...base, id:'2', status:'running' as const}];
  assert.equal(runningStepIndex(steps,'web_search','same'), 1);
  assert.equal(runningStepIndex(steps,'web_fetch','same'), -1);
  assert.equal(runningStepIndex(steps,'web_search','other'), -1);
  assert.equal(runningStepIndex(steps,'web_search',''), 1);
});

test('subagent review exposes only the review and valid usage in live and replay views', () => {
  const result = { ok: true, review: '检查通过', usage: { total_tokens: 256 }, child_grant: 'internal' };
  for (const payload of [result, JSON.stringify(result)]) {
    assert.deepEqual(formatToolResultHuman('spawn_subagent', payload, 'zh-CN'), {
      status: 'success', summary: '审查完成 · 256 tokens', detailText: '检查通过',
    });
  }
  const task = JSON.stringify({ task: 'Check API_KEY=confidential', acceptance_criteria: 'private' });
  assert.equal(summarizeToolArgsFromJson('spawn_subagent', task, 'en'), 'Check [REDACTED]');
  assert.equal(formatToolResultHuman('spawn_subagent', { ...result, usage: { total_tokens: -1 } }, 'en').summary, 'Review complete');
});

test('invalid, failed and truncated subagent results never fall back to raw payloads', () => {
  for (const payload of ['internal', { ok: false, error: 'internal' }, { ok: true, review: {} }]) {
    const result = formatToolResultHuman('spawn_subagent', payload, 'en');
    assert.equal(result.status, 'error');
    assert.equal(result.detailText, undefined);
    assert.ok(!result.summary.includes('internal'));
  }
  assert.deepEqual(formatToolResultHuman('spawn_subagent', { truncated: true, preview: 'internal', ok: true }, 'en'),
    { status: 'success', summary: 'Result truncated' });
});

test('command verification requests data without promising a live browser', () => {
  for (const name of ['sandbox_exec', 'sandbox_python']) {
    const result = formatToolResultHuman(name, { ok: false, error: 'SOURCE_VERIFICATION_REQUIRED' }, 'zh-CN');
    assert.equal(result.status, 'error');
    assert.match(result.summary, /验证.*更换来源/);
    assert.doesNotMatch(result.summary, /接管/);
  }
});
