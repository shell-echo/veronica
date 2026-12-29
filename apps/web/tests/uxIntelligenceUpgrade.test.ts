import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

import {
  formatTerminalStdout,
  getSemanticStepTitle,
  getToolDisplayName,
  resolveTraceSummaryState,
} from '../lib/workspace/toolPresentation.ts';
import { shouldUseAdaptiveFullHeightTerminal } from '../lib/workspace/visualSession.ts';
import { buildContextualPostDeliverySuggestions } from '../lib/workspace/followups.ts';
import { distillSemanticSessionTitle } from '../lib/workspace/sessionTitle.ts';
import { isSamePreviewContent, type PreviewDescriptor } from '../lib/preview/contract.ts';
import {
  DEFAULT_HITL_APPROVAL_TOOLS,
  STRICT_SANDBOX_HITL_TOOLS,
  findGatedToolsForTenantRoute,
  findGatedToolsInPayload,
  resolveHitlApprovalTools,
} from '../studio.policy.ts';

test('P1-1: semantic step titles distinguish shell/python/file/browser intents in zh-CN and en', () => {
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_exec', argsPreview: 'curl -s https://api.github.com/repos/langchain-ai/langgraph', summary: '' },
      'zh-CN',
    ),
    '拉取 api.github.com 数据',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_exec', argsPreview: 'pip install openpyxl pandas matplotlib', summary: '' },
      'zh-CN',
    ),
    '安装 Python 依赖（openpyxl, pandas, matplotlib）',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_exec', argsPreview: 'pip install -q openpyxl pandas', summary: '' },
      'zh-CN',
    ),
    '安装 Python 依赖（openpyxl, pandas）',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_exec', argsPreview: 'pip install --no-cache-dir openpyxl', summary: '' },
      'zh-CN',
    ),
    '安装 Python 依赖（openpyxl）',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_exec', argsPreview: 'pip install -q openpyxl && python3 make_chart.py', summary: '' },
      'zh-CN',
    ),
    '安装 Python 依赖（openpyxl）',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_exec', argsPreview: 'node --check /mnt/user-data/workspace/app.js', summary: '' },
      'en',
    ),
    'Verify code syntax',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_python', argsPreview: 'import openpyxl\nwb = openpyxl.Workbook()', summary: '' },
      'zh-CN',
    ),
    '生成 Excel 工作簿',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_python', argsPreview: 'import matplotlib.pyplot as plt\nplt.savefig("chart.png")', summary: '' },
      'en',
    ),
    'Render data chart',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_write_file', argsPreview: '/mnt/user-data/outputs/2026_report.html', summary: '' },
      'zh-CN',
    ),
    '写入 2026_report.html',
  );
  assert.equal(
    getSemanticStepTitle(
      { toolName: 'sandbox_browser_open', argsPreview: 'https://www.example.org/docs', summary: '' },
      'zh-CN',
    ),
    '浏览器打开 example.org',
  );
  assert.equal(
    getSemanticStepTitle(
      {
        toolName: 'present_files',
        argsPreview: '',
        summary: '',
        rawPayload: { files: [{ filename: 'summary.xlsx', status: 'available' }] },
      },
      'zh-CN',
    ),
    '发布交付物 summary.xlsx',
  );
});

test('P1-1: formatTerminalStdout pretty-prints dense JSON and folds oversized payloads cleanly', () => {
  const small = formatTerminalStdout('{"ok":true,"count":3}', 'zh-CN');
  assert.equal(small.isJson, true);
  assert.ok(small.display.includes('\n  "ok": true'));
  assert.match(small.compactSummary ?? '', /JSON 对象 · 2 个字段/);

  const hugeArr = JSON.stringify(Array.from({ length: 200 }, (_, i) => ({ id: i, title: `item-${i}` })));
  const big = formatTerminalStdout(hugeArr, 'en', 500);
  assert.equal(big.isJson, true);
  assert.ok(big.display.length < hugeArr.length);
  assert.match(big.compactSummary ?? '', /JSON array · 200 items/);

  const plain = formatTerminalStdout('plain stdout line 1\nline 2', 'zh-CN');
  assert.equal(plain.isJson, false);
  assert.equal(plain.display, 'plain stdout line 1\nline 2');

  const prefixedJson = formatTerminalStdout('命令执行成功（退出码 0）\n{"ok":true,"rows":[1,2,3]}', 'zh-CN');
  assert.equal(prefixedJson.isJson, true);
  assert.equal(prefixedJson.prefixLine, '命令执行成功（退出码 0）');
  assert.ok(prefixedJson.display.includes('\n  "ok": true'));
});

test('P1-2: adaptive terminal canvas activates for non-visual shell/python/file steps without frames', () => {
  assert.equal(
    shouldUseAdaptiveFullHeightTerminal({
      hasVisualFrame: false,
      hasLiveVisualConnection: false,
      screenMode: 'timeline',
      surface: 'shell',
    }),
    true,
  );
  assert.equal(
    shouldUseAdaptiveFullHeightTerminal({
      hasVisualFrame: false,
      hasLiveVisualConnection: false,
      screenMode: 'timeline',
      surface: 'code',
    }),
    true,
  );
  // Real browser/desktop visual frame keeps split view
  assert.equal(
    shouldUseAdaptiveFullHeightTerminal({
      hasVisualFrame: true,
      hasLiveVisualConnection: false,
      screenMode: 'timeline',
      surface: 'shell',
    }),
    false,
  );
  // Live desktop/browser selection never collapses into terminal-only mode
  assert.equal(
    shouldUseAdaptiveFullHeightTerminal({
      hasVisualFrame: false,
      hasLiveVisualConnection: false,
      screenMode: 'desktop',
      surface: 'shell',
    }),
    false,
  );
  assert.equal(
    shouldUseAdaptiveFullHeightTerminal({
      hasVisualFrame: false,
      hasLiveVisualConnection: false,
      screenMode: 'timeline',
      surface: 'browser',
    }),
    false,
  );
  // In replay mode, shell/code steps without frames still switch to full-height terminal even if live screenMode was browser/desktop
  assert.equal(
    shouldUseAdaptiveFullHeightTerminal({
      hasVisualFrame: false,
      hasLiveVisualConnection: false,
      screenMode: 'browser',
      surface: 'shell',
      viewMode: 'replay',
    }),
    true,
  );
});

test('P1-2: isSamePreviewContent avoids remounting cached iframes when only descriptor_id rotates', () => {
  const base = {
    descriptor_id: 'desc-1',
    policy_version: 'v1',
    session_generation: 1,
    allowed_actions: { read: true, render: true, edit_in_place: true, interactive_html: false },
    inline_text: '<html>ok</html>',
    job: null,
    representation: {
      version_token: 'vt-1',
      etag: 'etag-1',
      byte_length: 15,
    },
  } as unknown as PreviewDescriptor;
  const rotatedId = { ...base, descriptor_id: 'desc-2' } as unknown as PreviewDescriptor;
  const changedContent = {
    ...base,
    descriptor_id: 'desc-3',
    representation: { ...base.representation, version_token: 'vt-2', etag: 'etag-2', byte_length: 18 },
  } as unknown as PreviewDescriptor;

  assert.equal(isSamePreviewContent(base, rotatedId), true);
  assert.equal(isSamePreviewContent(base, changedContent), false);
});

test('P1-2: contextual post-delivery suggestions tailor next steps by artifact format', () => {
  const xlsxHints = buildContextualPostDeliverySuggestions([{ filename: 'q4_diagnosis.xlsx' }], '', 'zh-CN');
  assert.ok(xlsxHints.length >= 2);
  assert.ok(xlsxHints.some((h) => h.includes('公式')));

  const htmlHints = buildContextualPostDeliverySuggestions([{ filename: 'okr_board.html' }], '', 'en');
  assert.ok(htmlHints.length >= 2);
  assert.ok(htmlHints.some((h) => /layout|sandbox/i.test(h)));

  const docHints = buildContextualPostDeliverySuggestions([{ filename: 'agent_report.md' }], '', 'zh-CN');
  assert.ok(docHints.some((h) => h.includes('引用')));

  const emptyHints = buildContextualPostDeliverySuggestions([], 'short reply', 'zh-CN');
  assert.deepEqual(emptyHints, []);
});

test('P0-2: semantic session title distiller handles interrupted/partial prompts cleanly', () => {
  assert.equal(
    distillSemanticSessionTitle('请帮我生成一份 2026 SaaS 公司 Q1-Q4 经营诊断分析报告，保存为 /mnt/user-data/outputs/report.xlsx'),
    '2026 SaaS 公司 Q1-Q4 经营诊断分',
  );
  assert.equal(
    distillSemanticSessionTitle('/mnt/user-data/uploads/raw.csv', '# 2026 季度营收分析\n详情如下'),
    '2026 季度营收分析',
  );
});

test('P1-3: tiered HITL policy allows routine sandbox work by default, gates takeover & governed modules, and supports strict mode', () => {
  assert.deepEqual(findGatedToolsInPayload({ enable_sandbox_tools: true }, DEFAULT_HITL_APPROVAL_TOOLS), []);
  assert.deepEqual(
    findGatedToolsForTenantRoute('POST', ['agent', 'sessions', 's1', 'computer', 'control'], {}, DEFAULT_HITL_APPROVAL_TOOLS),
    ['sandbox_takeover'],
  );
  assert.deepEqual(
    findGatedToolsForTenantRoute('POST', ['modules', 'workspace_search_module', 'invoke'], {}, DEFAULT_HITL_APPROVAL_TOOLS),
    ['workspace_search_module'],
  );

  const strict = resolveHitlApprovalTools('strict');
  for (const t of [...DEFAULT_HITL_APPROVAL_TOOLS, ...STRICT_SANDBOX_HITL_TOOLS]) {
    assert.ok(strict.includes(t), `strict mode missing ${t}`);
  }
  assert.ok(!strict.includes('strict'));

  // Localized labels exist for HITL-gated tools
  assert.equal(getToolDisplayName('sandbox_takeover', 'zh-CN'), '人工接管远程控制');
  assert.equal(getToolDisplayName('sandbox_takeover', 'en'), 'Human Remote Takeover');
  assert.equal(getToolDisplayName('json_policy_eval_module', 'zh-CN'), '策略规则求值');
  assert.equal(getToolDisplayName('workspace_search_module', 'en'), 'Governed Workspace Search');
});

test('Trace summary header shows amber interrupted/failed state instead of green Completed on interrupted turns', () => {
  const threeOkSteps = [{ status: 'success' as const }, { status: 'success' as const }, { status: 'success' as const }];

  // Interrupted turn with 3 completed steps before stream failure MUST show 已中断 / Interrupted (not 已完成)
  const interruptedZh = resolveTraceSummaryState({
    steps: threeOkSteps,
    interrupted: true,
    locale: 'zh-CN',
  });
  assert.equal(interruptedZh.tone, 'interrupted');
  assert.equal(interruptedZh.label, '已中断');
  assert.equal(interruptedZh.stepCountLabel, '3 步');
  assert.equal(interruptedZh.failedLabel, null);

  const interruptedEn = resolveTraceSummaryState({
    steps: threeOkSteps,
    interrupted: true,
    locale: 'en',
  });
  assert.equal(interruptedEn.tone, 'interrupted');
  assert.equal(interruptedEn.label, 'Interrupted');
  assert.equal(interruptedEn.stepCountLabel, '3 steps');

  // Interrupted turn that also had a failed step includes failure count
  const interruptedWithFailure = resolveTraceSummaryState({
    steps: [{ status: 'success' }, { status: 'error' }, { status: 'success' }],
    interrupted: true,
    locale: 'zh-CN',
  });
  assert.equal(interruptedWithFailure.tone, 'interrupted');
  assert.equal(interruptedWithFailure.label, '已中断');
  assert.equal(interruptedWithFailure.failedLabel, '1 项未成功');

  // Non-interrupted turn where all steps failed shows failed state
  const allFailedZh = resolveTraceSummaryState({
    steps: [{ status: 'error' }, { status: 'error' }],
    locale: 'zh-CN',
  });
  assert.equal(allFailedZh.tone, 'interrupted');
  assert.equal(allFailedZh.label, '执行失败');
  assert.equal(allFailedZh.failedLabel, '2 项未成功');

  const allFailedEn = resolveTraceSummaryState({
    steps: [{ status: 'error' }],
    locale: 'en',
  });
  assert.equal(allFailedEn.tone, 'interrupted');
  assert.equal(allFailedEn.label, 'Failed');
  assert.equal(allFailedEn.stepCountLabel, '1 step');

  // Clean completed turn keeps green completed badge
  const cleanZh = resolveTraceSummaryState({
    steps: threeOkSteps,
    locale: 'zh-CN',
  });
  assert.equal(cleanZh.tone, 'completed');
  assert.equal(cleanZh.label, '已完成');

  // Completed turn with recovered error uses warning tone instead of green checkmark
  const partialWarn = resolveTraceSummaryState({
    steps: [{ status: 'error' }, { status: 'success' }],
    locale: 'en',
  });
  assert.equal(partialWarn.tone, 'warning');
  assert.equal(partialWarn.label, 'Completed');
  assert.equal(partialWarn.failedLabel, '1 failed');

  // Non-live trace with a lingering running step MUST render interrupted (never green Completed)
  const staleRunningZh = resolveTraceSummaryState({
    steps: [{ status: 'success' }, { status: 'running' }],
    live: false,
    locale: 'zh-CN',
  });
  assert.equal(staleRunningZh.tone, 'interrupted');
  assert.equal(staleRunningZh.label, '已中断');
  assert.equal(staleRunningZh.stepCountLabel, '2 步');

  // Live running turn
  const liveZh = resolveTraceSummaryState({
    steps: [{ status: 'running' }],
    live: true,
    locale: 'zh-CN',
  });
  assert.equal(liveZh.tone, 'running');
  assert.equal(liveZh.label, '执行过程');

  // Verify JSX wiring in ToolExecutionTrace.tsx & WorkspaceClient.tsx
  const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const traceSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/ToolExecutionTrace.tsx'), 'utf8');
  const workspaceSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/WorkspaceClient.tsx'), 'utf8');
  assert.match(traceSrc, /summaryState\.tone === 'completed' && \(\s*<CheckCircle2/);
  assert.match(traceSrc, /summaryState\.tone === 'interrupted' && \(\s*<AlertTriangle/);
  assert.match(traceSrc, /step\.status === 'error' \|\| \(!live && step\.status === 'running'\)/);
  assert.match(workspaceSrc, /<ToolExecutionTrace steps=\{item\.steps\} interrupted /);
});

test('Regression: bootstrap.mjs omits TMPDIR/TEMP/TMP/XDG_CACHE_HOME from capability container envs', () => {
  const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const bootstrapSrc = fs.readFileSync(path.join(webRoot, 'scripts/bootstrap.mjs'), 'utf8');

  const codingIdx = bootstrapSrc.indexOf("'[capabilities.coding]'");
  const browserIdx = bootstrapSrc.indexOf("'[capabilities.browser]'");
  const fullIdx = bootstrapSrc.indexOf("'[capabilities.full]'");
  assert.ok(codingIdx > 0 && browserIdx > codingIdx && fullIdx > browserIdx);

  const codingSection = bootstrapSrc.slice(codingIdx, browserIdx);
  const fullSection = bootstrapSrc.slice(fullIdx, fullIdx + 500);

  for (const forbidden of ['TMPDIR', 'TEMP', 'TMP =', 'XDG_CACHE_HOME']) {
    assert.ok(!codingSection.includes(forbidden), `[capabilities.coding] must not set ${forbidden}`);
    assert.ok(!fullSection.includes(forbidden), `[capabilities.full] must not set ${forbidden}`);
  }
});

test('Regression: WorkspaceClient sets session_id optimistically, tracks workspaceView in composer height effect, clears __new__ on new chat, and gates instant title on res.ok', () => {
  const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const workspaceSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/WorkspaceClient.tsx'), 'utf8');

  // 1) sessionDetail requires session_id: string and optimistic setSessionDetail in createSessionOnDemand includes session_id: sid
  assert.match(workspaceSrc, /useState<\{\s*session_id:\s*string;/);
  assert.match(
    workspaceSrc,
    /setSessionDetail\(\{\s*session_id:\s*sid,\s*status:\s*'active',\s*grant_id:\s*grantId,\s*version:\s*1,\s*messages:\s*\[\]\s*\}\)/,
  );

  // 2) Optimistic setSessionDetail in executeStreamingTurn includes session_id: targetSessionId and marks pendingMessage optimistic: true
  const execStart = workspaceSrc.indexOf('const executeStreamingTurn = useCallback(');
  const execEnd = workspaceSrc.indexOf('const dispatchTurn = useCallback(', execStart);
  assert.ok(execStart > 0 && execEnd > execStart);
  const execBody = workspaceSrc.slice(execStart, execEnd);

  const fetchPos = execBody.indexOf('const res = await fetch(');
  const acceptedPos = execBody.indexOf('accepted = true;');
  assert.ok(fetchPos > 0 && acceptedPos > fetchPos);

  const beforeFetch = execBody.slice(0, fetchPos);
  const afterAccepted = execBody.slice(acceptedPos, execBody.indexOf('await consumeSseStream(', acceptedPos));

  assert.match(beforeFetch, /pendingMessage:\s*SessionMessage\s*=\s*\{\s*role:\s*'user',\s*content:\s*userPrompt,\s*optimistic:\s*true\s*\}/);
  assert.match(beforeFetch, /session_id:\s*targetSessionId/);
  assert.match(beforeFetch, /setPrompt\(''\)/);
  assert.match(beforeFetch, /clearDraftKeys\(\[targetSessionId,\s*'__new__'\]\)/);

  // 3) rememberSessionTitle MUST NOT be called before fetch resolves with res.ok (neither inline nor via auto-title useEffect on optimistic messages)
  assert.ok(
    !beforeFetch.includes('rememberSessionTitle('),
    'rememberSessionTitle must not run before fetch resolves with res.ok',
  );
  assert.match(afterAccepted, /rememberSessionTitle\(targetSessionId,\s*instantTitle\)/);
  assert.match(
    workspaceSrc,
    /const firstUser = messages\.find\(\(m\) => m\.role === 'user' && !m\.optimistic && m\.content\?\.trim\(\)\);/,
  );

  // 4) Pre-accept failure restores prompt only when still viewing targetSessionId (including newly created session before visibleSession ref flushes, gated by nav epoch so New Chat/popstate is never clobbered)
  assert.match(
    execBody,
    /const isViewingTarget = \(\) =>\s*isViewingSessionTarget\(\s*visibleSession\.current,\s*targetSessionId,\s*justCreatedSessionIdRef\.current,\s*justCreatedNavEpochRef\.current,\s*viewNavEpochRef\.current,\s*\);/,
  );
  assert.match(execBody, /const stillViewing = isViewingTarget\(\);/);
  assert.match(execBody, /!accepted && !ac\.signal\.aborted && stillViewing/);

  // 5) --composer-height layout effect depends on both showLaunchpad and workspaceView
  assert.match(
    workspaceSrc,
    /stream\.style\.setProperty\('--composer-height',[\s\S]*?\}, \[showLaunchpad, workspaceView\]\);/,
  );

  // 6) handleStartNewChat clears __new__ draft and resets prompt to '' instead of restoring savedDrafts.__new__
  const newChatStart = workspaceSrc.indexOf('const handleStartNewChat = useCallback(');
  const newChatEnd = workspaceSrc.indexOf('const handleEraseSession =', newChatStart);
  assert.ok(newChatStart > 0 && newChatEnd > newChatStart);
  const newChatBody = workspaceSrc.slice(newChatStart, newChatEnd);
  assert.match(newChatBody, /clearDraftKeys\(\['__new__'\]\)/);
  assert.match(newChatBody, /setPrompt\(''\)/);
  assert.ok(!newChatBody.includes('savedDrafts.__new__'), 'handleStartNewChat must not resurrect savedDrafts.__new__');
});
