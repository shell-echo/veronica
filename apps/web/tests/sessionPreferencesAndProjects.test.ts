import assert from 'node:assert/strict';
import test from 'node:test';
import {
  assignSessionToProject,
  buildSessionPrefsScope,
  clearProjectFromAllSessions,
  loadSessionPreferences,
  partitionSessionsByPreference,
  sanitizeSessionTitle,
  setSessionCustomTitle,
  toggleSessionPinned,
  type SessionPreferenceMap,
} from '../lib/workspace/sessionPreferences.ts';
import { buildProjectPromptContext, buildProjectsScope, createProject, deleteProject, listProjects, loadLocalProjects, normalizeProjectRecord, PROJECTS_CHANGED_EVENT, updateProject, writeLocalProjectsCache, type ProjectRecord } from '../lib/projects/store.ts';
import {
  distillSemanticSessionTitle,
  extractCoreUserPrompt,
  generateSessionTitleWithLlm,
  sanitizeGeneratedTitle,
} from '../lib/workspace/sessionTitle.ts';

function installMockBrowserEnv(fetchHandler: (url: string, init?: RequestInit) => Promise<Response>) {
  const storage = new Map<string, string>();
  const listeners = new Map<string, Set<(ev: Event) => void>>();
  const prevWindow = (globalThis as { window?: unknown }).window;
  const prevFetch = globalThis.fetch;

  const mockWindow = {
    localStorage: {
      getItem: (k: string) => storage.get(k) ?? null,
      setItem: (k: string, v: string) => {
        storage.set(k, v);
      },
      removeItem: (k: string) => {
        storage.delete(k);
      },
    },
    addEventListener: (type: string, fn: (ev: Event) => void) => {
      if (!listeners.has(type)) listeners.set(type, new Set());
      listeners.get(type)!.add(fn);
    },
    removeEventListener: (type: string, fn: (ev: Event) => void) => {
      listeners.get(type)?.delete(fn);
    },
    dispatchEvent: (ev: Event) => {
      for (const fn of listeners.get(ev.type) ?? []) fn(ev);
      return true;
    },
  };

  (globalThis as { window?: unknown }).window = mockWindow;
  globalThis.fetch = fetchHandler as typeof globalThis.fetch;

  return {
    storage,
    mockWindow,
    restore: () => {
      (globalThis as { window?: unknown }).window = prevWindow;
      globalThis.fetch = prevFetch;
    },
  };
}

function jsonResp(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

test('session preference scope isolates tenant and principal cleanly', () => {
  assert.equal(buildSessionPrefsScope('', 'alice'), '');
  assert.equal(buildSessionPrefsScope('acme', ''), '');
  assert.notEqual(buildSessionPrefsScope('acme', 'alice'), buildSessionPrefsScope('acme', 'bob'));
  assert.notEqual(buildSessionPrefsScope('acme', 'alice'), buildSessionPrefsScope('other', 'alice'));
});

test('sanitizeSessionTitle trims control whitespace and bounds length', () => {
  assert.equal(sanitizeSessionTitle('  Q4\n\tFinancial   Review  '), 'Q4 Financial Review');
  assert.equal(sanitizeSessionTitle('a'.repeat(200)).length, 120);
});

test('partitionSessionsByPreference separates pinned, active, and archived in deterministic order', () => {
  const sessions = [{ session_id: 's1' }, { session_id: 's2' }, { session_id: 's3' }, { session_id: 's4' }];
  const prefs: SessionPreferenceMap = {
    s1: { archived: true, archivedAt: 100 },
    s2: { pinned: true, pinnedAt: 10 },
    s4: { pinned: true, pinnedAt: 20 },
  };
  const { pinned, active, archived } = partitionSessionsByPreference(sessions, prefs);
  assert.deepEqual(pinned.map((s) => s.session_id), ['s4', 's2']);
  assert.deepEqual(active.map((s) => s.session_id), ['s3']);
  assert.deepEqual(archived.map((s) => s.session_id), ['s1']);
});

test('clearProjectFromAllSessions removes deleted projectId while preserving title and pin (P1-03)', () => {
  const env = installMockBrowserEnv(async () => jsonResp(404, { error: 'not-found' }));
  try {
    const scope = buildSessionPrefsScope('acme', 'alice');
    setSessionCustomTitle(scope, 's1', 'My Pinned Chat');
    toggleSessionPinned(scope, 's1');
    assignSessionToProject(scope, 's1', 'proj_a');
    assignSessionToProject(scope, 's2', 'proj_b');

    clearProjectFromAllSessions(scope, 'proj_a');
    const after = loadSessionPreferences(scope);
    assert.equal(after.s1?.title, 'My Pinned Chat');
    assert.equal(after.s1?.pinned, true);
    assert.equal(after.s1?.projectId, undefined);
    assert.equal(after.s2?.projectId, 'proj_b');
  } finally {
    env.restore();
  }
});

test('P0-01: successful listProjects GET never triggers PROJECTS_CHANGED_EVENT feedback loop', async () => {
  let getCount = 0;
  let eventCount = 0;
  const sample: ProjectRecord = {
    project_id: 'proj_1',
    tenant_id: 'acme',
    owner_principal_id: 'alice',
    name: 'Alpha',
    description: '',
    accent: 'blue',
    state: 'active',
    instructions: '',
    capability_ids: [],
    knowledge_notes: [],
    session_ids: [],
    version: 1,
    created_at: 1,
    updated_at: 1,
  };
  const env = installMockBrowserEnv(async () => {
    getCount += 1;
    return jsonResp(200, { items: [sample] });
  });
  try {
    env.mockWindow.addEventListener(PROJECTS_CHANGED_EVENT, () => {
      eventCount += 1;
    });
    const res = await listProjects({ tenantId: 'acme', principalId: 'alice', includeArchived: true });
    assert.equal(res.ok, true);
    assert.equal(getCount, 1);
    assert.equal(eventCount, 0);
  } finally {
    env.restore();
  }
});

test('P1-01 & P2-08: cross-tenant API records and malformed cache entries are strictly rejected', async () => {
  const env = installMockBrowserEnv(async () =>
    jsonResp(200, {
      items: [
        {
          project_id: 'proj_foreign',
          tenant_id: 'other_tenant',
          owner_principal_id: 'alice',
          name: 'Leaked',
        },
        { project_id: 'proj_broken_only_id' },
      ],
    }),
  );
  try {
    const res = await listProjects({ tenantId: 'acme', principalId: 'alice', includeArchived: true });
    assert.equal(res.ok, true);
    if (res.ok) assert.deepEqual(res.data, []);

    const scope = buildProjectsScope('acme', 'alice');
    env.storage.set(scope, JSON.stringify([{ project_id: 'proj_corrupt' }, null, 'bad']));
    assert.deepEqual(loadLocalProjects(scope, 'acme', 'alice'), []);
    assert.equal(normalizeProjectRecord({ project_id: 'p1', tenant_id: 'other', owner_principal_id: 'alice', name: 'X' }, 'acme', 'alice'), null);
  } finally {
    env.restore();
  }
});

test('P1-02 & P2-06: 403/409/500 fail honestly without fake local success and deleted projects never resurrect', async () => {
  let nextStatus = 403;
  const env = installMockBrowserEnv(async () => jsonResp(nextStatus, { error: `http-${nextStatus}` }));
  try {
    const createDenied = await createProject({ tenantId: 'acme', principalId: 'alice', name: 'Secret' });
    assert.equal(createDenied.ok, false);
    if (!createDenied.ok) assert.equal(createDenied.status, 403);
    assert.deepEqual(loadLocalProjects(buildProjectsScope('acme', 'alice'), 'acme', 'alice'), []);

    // Switch to 404 (unmounted local mode) to create a local project, then test 409 & delete/no-resurrection
    nextStatus = 404;
    const created = await createProject({ tenantId: 'acme', principalId: 'alice', name: 'Local Proj' });
    assert.equal(created.ok, true);
    assert.ok(created.ok);

    // Remote 409 conflict on PATCH must NOT mutate local cache
    nextStatus = 409;
    const conflictPatch = await updateProject({
      tenantId: 'acme',
      principalId: 'alice',
      project: created.data,
      patch: { name: 'Should Not Save' },
    });
    assert.equal(conflictPatch.ok, false);
    if (!conflictPatch.ok) assert.equal(conflictPatch.conflict, true);

    // Remote 409 on DELETE must NOT erase local cache
    const conflictDel = await deleteProject({
      tenantId: 'acme',
      principalId: 'alice',
      projectId: created.data.project_id,
      expectedVersion: 1,
    });
    assert.equal(conflictDel.ok, false);
    assert.equal(loadLocalProjects(buildProjectsScope('acme', 'alice'), 'acme', 'alice').length, 1);

    // Local DELETE followed by stale PATCH must return 404 (never resurrect!)
    nextStatus = 404;
    const delOk = await deleteProject({
      tenantId: 'acme',
      principalId: 'alice',
      projectId: created.data.project_id,
      expectedVersion: 1,
    });
    assert.equal(delOk.ok, true);
    const resurrectAttempt = await updateProject({
      tenantId: 'acme',
      principalId: 'alice',
      project: created.data,
      patch: { name: 'Zombie' },
    });
    assert.equal(resurrectAttempt.ok, false);
    if (!resurrectAttempt.ok) assert.equal(resurrectAttempt.status, 404);
    assert.equal(loadLocalProjects(buildProjectsScope('acme', 'alice'), 'acme', 'alice').length, 0);
  } finally {
    env.restore();
  }
});

test('buildProjectPromptContext formats project instructions and knowledge notes cleanly', () => {
  assert.notEqual(buildProjectsScope('acme', 'alice'), buildProjectsScope('beta', 'alice'));
  const proj: ProjectRecord = {
    project_id: 'proj_123',
    tenant_id: 'acme',
    owner_principal_id: 'alice',
    name: 'Board Deck',
    description: 'Executive summary',
    accent: 'emerald',
    state: 'active',
    instructions: 'Cite all financial numbers.',
    capability_ids: ['slide-deck'],
    knowledge_notes: [{ note_id: 'n1', title: 'Currency', content: 'Report in USD millions.', updated_at: 1 }],
    session_ids: ['s1'],
    version: 1,
    created_at: 1,
    updated_at: 1,
  };
  const ctx = buildProjectPromptContext(proj);
  assert.match(ctx, /Board Deck/);
  assert.match(ctx, /Cite all financial numbers/);
  assert.match(ctx, /Currency：Report in USD millions/);
});

test('distillSemanticSessionTitle cleans project preambles, sandbox paths, filler, and delivery tails', () => {
  const pptPrompt =
    '请为我制作一份 5 页的企业级智能体平台架构介绍 PPT，保存为 /mnt/user-data/outputs/enterprise_agent_platform.pptx 并通过 present_files 交付。要求每页结构清晰';
  assert.equal(distillSemanticSessionTitle(pptPrompt), '企业级智能体平台架构介绍 PPT');

  const mdPrompt = '在 /mnt/user-data/outputs/ 生成一个测试 markdown 文档并交付';
  assert.equal(distillSemanticSessionTitle(mdPrompt), '测试 markdown 文档');

  const projPrompt = '[项目上下文：Q4 财务]\n\n项目指令：\n所有数据核对单位。\n\n分析华东区 Q4 营收增长原因';
  assert.equal(extractCoreUserPrompt(projPrompt), '分析华东区 Q4 营收增长原因');
  assert.equal(distillSemanticSessionTitle(projPrompt), '分析华东区 Q4 营收增长原因');

  assert.equal(sanitizeGeneratedTitle('标题：「企业级智能体平台架构」'), '企业级智能体平台架构');
  assert.equal(sanitizeGeneratedTitle('{"error":"bad"}'), '');
});

test('generateSessionTitleWithLlm uses governed /api/tenant/agent/turns and falls back cleanly on error', async () => {
  let calledUrl = '';
  const envOk = installMockBrowserEnv(async (url) => {
    calledUrl = url;
    return jsonResp(200, { response: { content: '「企业级智能体架构介绍 PPT」' } });
  });
  try {
    const res = await generateSessionTitleWithLlm({
      grantId: 'grant-1',
      model: 'deepseek-chat',
      locale: 'zh-CN',
      userPrompt: '请为我制作一份 5 页的企业级智能体平台架构介绍 PPT',
    });
    assert.equal(calledUrl, '/api/tenant/agent/turns');
    assert.equal(res.source, 'ai');
    assert.equal(res.title, '企业级智能体架构介绍 PPT');
  } finally {
    envOk.restore();
  }

  const envFail = installMockBrowserEnv(async () => jsonResp(503, { error: 'provider-unavailable' }));
  try {
    const fallbackRes = await generateSessionTitleWithLlm({
      grantId: 'grant-1',
      locale: 'zh-CN',
      userPrompt: '请帮我分析本季度华东区营收同比变化，保存为 /mnt/user-data/outputs/report.md',
    });
    assert.equal(fallbackRes.source, 'heuristic');
    assert.equal(fallbackRes.title, '分析本季度华东区营收同比变化');
  } finally {
    envFail.restore();
  }
});
