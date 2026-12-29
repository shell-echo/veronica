import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  SessionStreamControllerRegistry,
  canClaimViewAfterAsyncCreate,
  clearSessionUnread,
  consumeSessionContinuationOnAccept,
  finishSessionRun,
  isViewingSessionTarget,
  markSessionUnread,
  patchSessionRun,
  resolveSessionContinuationOrder,
  startSessionRun,
  type PerSessionRunRecord,
  type SessionUnreadStatus,
} from '../lib/workspace/sessionRuns.ts';

type TestRun = PerSessionRunRecord<string, string, 'routing' | 'tools' | 'streaming' | 'done'>;

test('SessionStreamControllerRegistry isolates per-session controllers across concurrent sessions', () => {
  const reg = new SessionStreamControllerRegistry();
  const acA = reg.begin('sess-a');
  const acB = reg.begin('sess-b');

  assert.equal(acA.signal.aborted, false, 'starting sess-b must NOT abort sess-a');
  assert.equal(acB.signal.aborted, false);
  assert.equal(reg.isOwned('sess-a', acA), true);
  assert.equal(reg.isOwned('sess-b', acB), true);
  assert.deepEqual(reg.activeSessionIds().sort(), ['sess-a', 'sess-b']);

  // Stopping only sess-a leaves sess-b completely untouched
  const stoppedA = reg.abortSession('sess-a');
  assert.equal(stoppedA, acA);
  assert.equal(acA.signal.aborted, true);
  assert.equal(acB.signal.aborted, false);

  // Starting a fresh turn on sess-a supersedes only sess-a
  const acA2 = reg.begin('sess-a');
  assert.equal(reg.isOwned('sess-a', acA), false);
  assert.equal(reg.isOwned('sess-a', acA2), true);
  assert.equal(reg.release('sess-a', acA), false, 'stale controller must not release newer run');
  assert.equal(reg.isOwned('sess-a', acA2), true);

  // abortAll cleans up every running session (e.g. tenant switch / unmount)
  reg.abortAll();
  assert.equal(acA2.signal.aborted, true);
  assert.equal(acB.signal.aborted, true);
  assert.deepEqual(reg.activeSessionIds(), []);
});

test('per-session run transitions and unread badges stay strictly scoped by (sessionId, runId)', () => {
  let runs: Record<string, TestRun> = {};
  const runA: TestRun = {
    sessionId: 'sess-a',
    runId: 'run-a1',
    pendingUserMessage: 'build deck',
    streamingText: '',
    steps: [],
    stage: 'routing',
    routeSummary: 'deepseek-chat',
    toolCount: 0,
    loopWarning: false,
    plan: null,
    usage: null,
    compactedMessages: 0,
    liveHudAction: null,
    toolCards: [],
  };
  const runB: TestRun = { ...runA, sessionId: 'sess-b', runId: 'run-b1', pendingUserMessage: 'audit xlsx' };

  runs = startSessionRun(runs, runA);
  runs = startSessionRun(runs, runB);
  runs = patchSessionRun(runs, 'sess-a', 'run-a1', (cur) => ({
    ...cur,
    stage: 'streaming',
    streamingText: 'hello',
    toolCount: cur.toolCount + 1,
  }));
  // Mismatched runId patch is ignored (prevents stale SSE events from mutating a newer turn)
  runs = patchSessionRun(runs, 'sess-a', 'run-stale', (cur) => ({ ...cur, streamingText: 'corrupt' }));

  assert.equal(runs['sess-a']?.streamingText, 'hello');
  assert.equal(runs['sess-a']?.toolCount, 1);
  assert.equal(runs['sess-b']?.streamingText, '');

  // Finishing sess-a removes only sess-a while sess-b continues
  runs = finishSessionRun(runs, 'sess-a', 'run-a1');
  assert.equal(runs['sess-a'], undefined);
  assert.equal(runs['sess-b']?.runId, 'run-b1');

  let unread: Record<string, SessionUnreadStatus> = {};
  unread = markSessionUnread(unread, 'sess-a', 'done');
  assert.equal(unread['sess-a'], 'done');
  unread = clearSessionUnread(unread, 'sess-a');
  assert.equal(unread['sess-a'], undefined);
});

test('WorkspaceClient unlocks session switching and New Chat during active streaming while keeping per-session guards', () => {
  const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const src = fs.readFileSync(path.join(webRoot, 'components/workspace/WorkspaceClient.tsx'), 'utf8');

  // New Chat and sidebar session buttons must NOT be disabled by `streaming`
  assert.doesNotMatch(src, /<SidebarMenuButton[\s\S]{0,260}disabled=\{[^}]*streaming/);
  assert.doesNotMatch(src, /handleStartNewChat\(\);[\s\S]{0,200}streaming \|\| uploadingAttachments/);
  assert.match(src, /data-session-running=\{isRunning \? 'true' : undefined\}/);
  // Active composer still derives `streaming` for the visible session
  assert.match(src, /const streaming = Boolean\(activeSessionRun\);/);
  // SSE consumer must NOT drop events simply because user switched to another session
  assert.doesNotMatch(src, /if \(!ev\.json \|\| ac\.signal\.aborted \|\| \(visibleSession\.current && visibleSession\.current !== targetSessionId\)\) return;/);
  // Per-session continuation map isolates concurrent partial-length turns across sessions
  assert.match(src, /const continuationsRef = useRef<Record<string, string>>\(\{\}\);/);
  assert.doesNotMatch(src, /continuation\.current/);
  // Starting a New Chat clears justCreatedSessionIdRef, bumps viewNavEpochRef, and background submit/create never overwrites a new chat prompt
  assert.match(src, /handleStartNewChat[\s\S]{0,260}viewNavEpochRef\.current \+= 1;/);
  assert.match(src, /handleStartNewChat[\s\S]{0,260}visibleSession\.current = '';/);
  assert.match(src, /handleStartNewChat[\s\S]{0,260}justCreatedSessionIdRef\.current = null;/);
  assert.match(src, /canClaimViewAfterAsyncCreate\(viewNavEpochRef\.current,\s*startNavEpoch,\s*visibleSession\.current\)/);
  assert.match(src, /isViewingSessionTarget\(/);
  assert.match(src, /const switchWorkspaceView = useCallback\(\(nextView: WorkspaceModuleView\) => \{\s*viewNavEpochRef\.current \+= 1;\s*justCreatedSessionIdRef\.current = null;\s*justCreatedNavEpochRef\.current = -1;/);
  assert.match(src, /nextHistoryModeRef\.current = 'skip';\s*viewNavEpochRef\.current \+= 1;\s*justCreatedSessionIdRef\.current = null;\s*justCreatedNavEpochRef\.current = -1;/);
  assert.match(src, /resolveSessionContinuationOrder\(/);
  assert.match(src, /consumeSessionContinuationOnAccept\(/);
  assert.doesNotMatch(src, /\(!visibleSession\.current \|\| visibleSession\.current === targetSessionId\)/);
  assert.match(src, /else if \(!accepted && !ac\.signal\.aborted && stillViewing\)/);
});

test('canClaimViewAfterAsyncCreate and isViewingSessionTarget block popstate and New Chat races from clearing drafts', () => {
  // User starts submit A in blank New Chat at epoch 5 -> creates sess-a
  const startEpoch = 5;
  assert.equal(canClaimViewAfterAsyncCreate(5, startEpoch, ''), true);
  assert.equal(isViewingSessionTarget('', 'sess-a', 'sess-a', 5, 5), true);

  // User navigates via popstate back to blank /chat (epoch bumps to 6, visibleSession stays '')
  assert.equal(canClaimViewAfterAsyncCreate(6, startEpoch, ''), false);
  // Even if justCreatedSessionId were not cleared yet, epoch mismatch MUST return false!
  assert.equal(isViewingSessionTarget('', 'sess-a', 'sess-a', 5, 6), false);
  // And after clearing justCreatedSessionId to null, also false
  assert.equal(isViewingSessionTarget('', 'sess-a', null, -1, 6), false);

  // User switches to existing session sess-x before loadSidebar finishes (epoch bumps to 6, visibleSession='sess-x')
  assert.equal(canClaimViewAfterAsyncCreate(6, startEpoch, 'sess-x'), false);
  assert.equal(isViewingSessionTarget('sess-x', 'sess-a', null, -1, 6), false);

  // Viewing sess-a directly returns true regardless of justCreated state
  assert.equal(isViewingSessionTarget('sess-a', 'sess-a', null, -1, 6), true);

  // Even if epoch somehow matched, non-empty visibleSession blocks hijack
  assert.equal(canClaimViewAfterAsyncCreate(5, startEpoch, 'sess-x'), false);
});

test('continuation order survives pre-accept failures (429/500) and stays isolated across interleaved sessions', () => {
  const continuations: Record<string, string> = {
    'sess-a': 'wo-run-a-partial',
    'sess-b': 'wo-run-b-partial',
  };

  // Attempt 1 on sess-a: continuing=true resolves saved work order WITHOUT deleting prematurely
  const attempt1 = resolveSessionContinuationOrder(continuations, 'sess-a', true, 'wo-fresh-1');
  assert.equal(attempt1.order, 'wo-run-a-partial');
  assert.equal(attempt1.savedOrder, 'wo-run-a-partial');
  // Simulate HTTP 429 / 500 rejection before acceptance -> consume is NOT called -> mapping preserved!
  assert.equal(continuations['sess-a'], 'wo-run-a-partial');
  assert.equal(continuations['sess-b'], 'wo-run-b-partial');

  // Interleaved accepted continuation on sess-b consumes ONLY sess-b
  const attemptB = resolveSessionContinuationOrder(continuations, 'sess-b', true, 'wo-fresh-b');
  assert.equal(attemptB.order, 'wo-run-b-partial');
  consumeSessionContinuationOnAccept(continuations, 'sess-b', attemptB.savedOrder);
  assert.equal(continuations['sess-b'], undefined);
  assert.equal(continuations['sess-a'], 'wo-run-a-partial');

  // Retry on sess-a reuses the exact original work_order_id and consumes it only upon acceptance
  const attempt2 = resolveSessionContinuationOrder(continuations, 'sess-a', true, 'wo-fresh-2');
  assert.equal(attempt2.order, 'wo-run-a-partial');
  consumeSessionContinuationOnAccept(continuations, 'sess-a', attempt2.savedOrder);
  assert.equal(continuations['sess-a'], undefined);
});
