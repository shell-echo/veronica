import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

import {
  COMPOSER_CLEARANCE_PX,
  STREAM_TOP_INSET_PX,
  computeActiveTurnMinHeightPx,
  computeCenteredScrollTop,
  computeNearestScrollTop,
  computeStepsScrollSignature,
  createStickyScrollState,
  findActiveDockStepIndex,
  getDistanceFromBottom,
  hasScrollOverflow,
  hasScrollableDescendantConsumingScroll,
  isDownwardScrollKey,
  isEditableElementLike,
  isNearBottom,
  isScrollbarPointerHit,
  isUpwardScrollKey,
  normalizeStickyScrollConfig,
  partitionConversationTurnGroups,
  reduceStickyScrollOnKeyDown,
  reduceStickyScrollOnPointerRelease,
  reduceStickyScrollOnResize,
  reduceStickyScrollOnScroll,
  reduceStickyScrollOnScrollbarPointerDown,
  reduceStickyScrollOnTouchMove,
  reduceStickyScrollOnWheel,
  reduceStickyScrollPin,
  reduceStickyScrollSessionBoundary,
  reduceStickyScrollUnpin,
  resolveTerminalScrollAction,
  type ScrollMetrics,
} from '../lib/workspace/stickyScroll.ts';

const defaultConfig = normalizeStickyScrollConfig({
  bottomThresholdPx: 28,
  overflowThresholdPx: 8,
  jumpButtonThresholdPx: 64,
});

const compactConfig = normalizeStickyScrollConfig({
  bottomThresholdPx: 24,
  overflowThresholdPx: 8,
});

test('stickyScroll: stays pinned and snaps directly to latest bottom as content grows during streaming', () => {
  let state = createStickyScrollState({ initialPinned: true });
  assert.equal(state.pinned, true);
  assert.equal(state.showJumpToLatest, false);

  // Initial content does not overflow yet
  let res = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 400, clientHeight: 600 },
    defaultConfig,
  );
  state = res.state;
  assert.equal(state.pinned, true);
  assert.equal(res.shouldSnap, false);

  // First streaming burst overflows container -> snaps directly to scrollHeight - clientHeight
  res = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 1100, clientHeight: 600 },
    defaultConfig,
  );
  state = res.state;
  assert.equal(state.pinned, true);
  assert.equal(res.shouldSnap, true);
  assert.equal(res.targetScrollTop, 500);
  assert.equal(state.lastScrollTop, 500);
  assert.equal(state.showJumpToLatest, false);

  // Rapid streaming grows scrollHeight BEFORE the previous async scroll event fires:
  // scrollTop is still 500 while scrollHeight is already 1350 (distFromBottom = 250 > 28).
  // onScroll MUST NOT falsely unpin because scrollTop did not move upward.
  const asyncScrollRes = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 500, scrollHeight: 1350, clientHeight: 600 },
    defaultConfig,
  );
  state = asyncScrollRes.state;
  assert.equal(state.pinned, true);
  assert.equal(asyncScrollRes.userUnpinned, false);
  assert.equal(state.showJumpToLatest, false);

  // Next ResizeObserver pass snaps cleanly to new bottom (750)
  res = reduceStickyScrollOnResize(
    state,
    { scrollTop: 500, scrollHeight: 1350, clientHeight: 600 },
    defaultConfig,
  );
  state = res.state;
  assert.equal(state.pinned, true);
  assert.equal(res.shouldSnap, true);
  assert.equal(res.targetScrollTop, 750);
  assert.equal(state.lastScrollTop, 750);
});

test('stickyScroll: content shrinking (e.g. collapsed trace or composer shrink) clamps scrollTop without falsely unpinning', () => {
  let state = createStickyScrollState({ initialPinned: true });
  state = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(state.lastScrollTop, 1000);

  // Trace collapses -> scrollHeight drops to 1100, browser clamps scrollTop to 500 and fires scroll
  const shrunk = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 500, scrollHeight: 1100, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(shrunk.state.pinned, true);
  assert.equal(shrunk.userUnpinned, false);
  assert.equal(shrunk.state.showJumpToLatest, false);
  assert.equal(shrunk.state.lastScrollTop, 500);
});

test('stickyScroll: gentle upward wheel immediately unpins and subsequent near-bottom scroll event does NOT prematurely re-pin', () => {
  let state = createStickyScrollState({ initialPinned: true });
  state = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;

  // User starts gentle upward trackpad wheel (-6px) from bottom
  const wheelRes = reduceStickyScrollOnWheel(
    state,
    { scrollTop: 1000, scrollHeight: 1600, clientHeight: 600 },
    -6,
    false,
    defaultConfig,
  );
  state = wheelRes.state;
  assert.equal(state.pinned, false);
  assert.equal(wheelRes.userUnpinned, true);

  // 2ms later browser applies -6px scroll -> scrollTop = 994 (distFromBottom = 6 <= 28!)
  // Because scrollTop moved UP (not down), onScroll MUST keep pinned = false!
  const scrollAfterWheel = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 994, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  );
  state = scrollAfterWheel.state;
  assert.equal(state.pinned, false);

  // Streaming adds 200px while user is locked at 994 -> ResizeObserver MUST NOT snap, and jump button appears!
  const resizeDuringRead = reduceStickyScrollOnResize(
    state,
    { scrollTop: 994, scrollHeight: 1800, clientHeight: 600 },
    defaultConfig,
  );
  state = resizeDuringRead.state;
  assert.equal(state.pinned, false);
  assert.equal(resizeDuringRead.shouldSnap, false);
  assert.equal(state.showJumpToLatest, true);

  // User scrolls downward back within bottomThresholdPx (dist = 20 <= 28) -> re-pins immediately!
  const scrollBackDown = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 1180, scrollHeight: 1800, clientHeight: 600 },
    defaultConfig,
  );
  state = scrollBackDown.state;
  assert.equal(state.pinned, true);
  assert.equal(state.showJumpToLatest, false);

  // Next streaming delta follows automatically again
  const followAgain = reduceStickyScrollOnResize(
    state,
    { scrollTop: 1180, scrollHeight: 2000, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(followAgain.shouldSnap, true);
  assert.equal(followAgain.targetScrollTop, 1400);
});

test('stickyScroll: upward wheel with no overflow does NOT unpin; downward wheel while near bottom re-pins', () => {
  const shortMetrics: ScrollMetrics = { scrollTop: 0, scrollHeight: 350, clientHeight: 600 };
  const start = createStickyScrollState({ initialPinned: true });
  const noOverflowWheel = reduceStickyScrollOnWheel(start, shortMetrics, -40, false, defaultConfig);
  assert.equal(noOverflowWheel.state.pinned, true);
  assert.equal(noOverflowWheel.userUnpinned, false);

  // Unpinned near bottom (10px away) -> user wheels downward (+20) -> re-pins & snaps
  let unpinned = reduceStickyScrollUnpin(
    start,
    { scrollTop: 990, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(unpinned.pinned, false);

  const downWheel = reduceStickyScrollOnWheel(
    unpinned,
    { scrollTop: 990, scrollHeight: 1600, clientHeight: 600 },
    20,
    false,
    defaultConfig,
  );
  unpinned = downWheel.state;
  assert.equal(unpinned.pinned, true);
  assert.equal(downWheel.shouldSnap, true);
  assert.equal(downWheel.targetScrollTop, 1000);
});

test('stickyScroll: nested scrollable descendants consume wheel/touch without falsely unpinning outer container', () => {
  // Inner CodeBlockContent (max-h-48) scrolled halfway down (scrollTop = 80)
  assert.equal(
    hasScrollableDescendantConsumingScroll(
      [
        {
          scrollTop: 80,
          scrollHeight: 500,
          clientHeight: 192,
          overflowY: 'auto',
          overscrollBehaviorY: 'auto',
        },
      ],
      'up',
    ),
    true,
  );

  // Once inner CodeBlockContent hits top (scrollTop = 0) with overscroll-behavior: auto,
  // upward wheel chains to outer container -> returns false so outer unpins cleanly.
  assert.equal(
    hasScrollableDescendantConsumingScroll(
      [
        {
          scrollTop: 0,
          scrollHeight: 500,
          clientHeight: 192,
          overflowY: 'auto',
          overscrollBehaviorY: 'auto',
        },
      ],
      'up',
    ),
    false,
  );

  // Overflowing ToolExecutionTrace with overscroll-contain traps wheel even at scrollTop = 0
  // so outer messageStream is never falsely unpinned.
  assert.equal(
    hasScrollableDescendantConsumingScroll(
      [
        {
          scrollTop: 0,
          scrollHeight: 600,
          clientHeight: 340,
          overflowY: 'auto',
          overscrollBehaviorY: 'contain',
        },
      ],
      'up',
    ),
    true,
  );

  // Non-overflowing inner box (even with overscroll-contain) does NOT consume scroll
  assert.equal(
    hasScrollableDescendantConsumingScroll(
      [
        {
          scrollTop: 0,
          scrollHeight: 120,
          clientHeight: 120,
          overflowY: 'auto',
          overscrollBehaviorY: 'contain',
        },
      ],
      'up',
    ),
    false,
  );

  // Reducer honors consumedByInner = true by preserving pinned = true
  const pinnedState = reduceStickyScrollOnResize(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    compactConfig,
  ).state;
  const innerWheelRes = reduceStickyScrollOnWheel(
    pinnedState,
    { scrollTop: 1000, scrollHeight: 1600, clientHeight: 600 },
    -35,
    true,
    compactConfig,
  );
  assert.equal(innerWheelRes.state.pinned, true);
  assert.equal(innerWheelRes.userUnpinned, false);
});

test('stickyScroll: touch drag, scrollbar thumb pointerdown (classic & macOS overlay), and keyboard navigation unpin reliably', () => {
  const metrics: ScrollMetrics = { scrollTop: 1000, scrollHeight: 1600, clientHeight: 600 };
  const basePinned = reduceStickyScrollOnResize(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    compactConfig,
  ).state;

  // 1. Upward touch drag (finger moves down -> deltaFingerY > 2) immediately unpins
  const touchUp = reduceStickyScrollOnTouchMove(basePinned, metrics, 14, false, compactConfig);
  assert.equal(touchUp.state.pinned, false);
  assert.equal(touchUp.userUnpinned, true);

  // Touch drag inside nested scrollable does NOT unpin outer
  const touchInner = reduceStickyScrollOnTouchMove(basePinned, metrics, 14, true, compactConfig);
  assert.equal(touchInner.state.pinned, true);

  // 2. Scrollbar thumb pointerdown detection: classic gutter AND macOS overlay scrollbar
  assert.equal(
    isScrollbarPointerHit({
      clientX: 495,
      clientY: 300,
      rectLeft: 0,
      rectRight: 500,
      rectTop: 0,
      rectBottom: 600,
      clientWidth: 485,
      offsetWidth: 500,
      clientHeight: 600,
      offsetHeight: 600,
      targetIsContainer: true,
      hasOverflow: true,
    }),
    true,
  );
  assert.equal(
    isScrollbarPointerHit({
      clientX: 490,
      clientY: 300,
      rectLeft: 0,
      rectRight: 500,
      rectTop: 0,
      rectBottom: 600,
      clientWidth: 500,
      offsetWidth: 500,
      clientHeight: 600,
      offsetHeight: 600,
      targetIsContainer: true,
      hasOverflow: true,
    }),
    true,
  );
  // Clicking normal content far from scrollbar gutter is NOT a scrollbar hit
  assert.equal(
    isScrollbarPointerHit({
      clientX: 250,
      clientY: 300,
      rectLeft: 0,
      rectRight: 500,
      rectTop: 0,
      rectBottom: 600,
      clientWidth: 500,
      offsetWidth: 500,
      clientHeight: 600,
      offsetHeight: 600,
      targetIsContainer: false,
      hasOverflow: true,
    }),
    false,
  );

  // Scrollbar drag pauses ResizeObserver snaps, unpins if held stationary while content grows, and stays unpinned on release
  let dragState = reduceStickyScrollOnScrollbarPointerDown(basePinned, true);
  assert.equal(dragState.scrollbarDragActive, true);
  const pausedResize = reduceStickyScrollOnResize(
    dragState,
    { scrollTop: 1000, scrollHeight: 1900, clientHeight: 600 },
    compactConfig,
  );
  assert.equal(pausedResize.shouldSnap, false);
  const releaseAway = reduceStickyScrollOnPointerRelease(
    pausedResize.state,
    { scrollTop: 1000, scrollHeight: 1900, clientHeight: 600 },
    compactConfig,
  );
  assert.equal(releaseAway.state.scrollbarDragActive, false);
  assert.equal(releaseAway.state.pinned, false);
  assert.equal(releaseAway.state.showJumpToLatest, true);
  assert.equal(releaseAway.userUnpinned, true);

  // 3. Keyboard navigation: ArrowUp, PageUp, Home, Shift+Space unpin; editable targets ignored
  for (const [key, shift] of [
    ['ArrowUp', false],
    ['PageUp', false],
    ['Home', false],
    [' ', true],
  ] as const) {
    const keyRes = reduceStickyScrollOnKeyDown(basePinned, metrics, key, shift, false, false, compactConfig);
    assert.equal(keyRes.state.pinned, false, `Expected ${key} (shift=${shift}) to unpin`);
    assert.equal(keyRes.userUnpinned, true);
  }
  assert.equal(isEditableElementLike({ tagName: 'TEXTAREA' }), true);
  assert.equal(isEditableElementLike({ tagName: 'INPUT' }), true);
  assert.equal(isEditableElementLike({ tagName: 'DIV', isContentEditable: true }), true);
  assert.equal(isEditableElementLike({ tagName: 'DIV', isContentEditable: false }), false);

  const editableKeyRes = reduceStickyScrollOnKeyDown(basePinned, metrics, 'ArrowUp', false, true, false, compactConfig);
  assert.equal(editableKeyRes.state.pinned, true);
});

test('stickyScroll: transient height dip to non-overflow (e.g. live -> committed reload gap) never erases manual unpin lock', () => {
  // User was scrolled up reading earlier output during streaming (scrollHeight = 2100, scrollTop = 400)
  let state = reduceStickyScrollUnpin(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 400, scrollHeight: 2100, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(state.pinned, false);
  assert.equal(state.showJumpToLatest, true);

  // Live streaming block clears briefly before committed history loads -> scrollHeight dips to 450 (< 600)
  // Browser clamps scrollTop -> 0 and fires scroll + ResizeObserver
  const clampedScroll = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 0, scrollHeight: 450, clientHeight: 600 },
    defaultConfig,
  );
  state = clampedScroll.state;
  assert.equal(state.pinned, false);
  assert.equal(state.showJumpToLatest, false);

  const dipResize = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 450, clientHeight: 600 },
    defaultConfig,
  );
  state = dipResize.state;
  assert.equal(state.pinned, false);
  assert.equal(dipResize.shouldSnap, false);

  // 100ms later committed history renders (scrollHeight = 2100) -> MUST NOT yank user to bottom!
  const restoredResize = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 2100, clientHeight: 600 },
    defaultConfig,
  );
  state = restoredResize.state;
  assert.equal(state.pinned, false);
  assert.equal(restoredResize.shouldSnap, false);
  assert.equal(state.showJumpToLatest, true);
});

test('stickyScroll: hidden container (clientHeight = 0) never corrupts unpinned reading state', () => {
  const unpinned = reduceStickyScrollUnpin(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 200, scrollHeight: 2000, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(unpinned.pinned, false);

  // Tab hidden via display:none reports 0x0
  const hiddenResize = reduceStickyScrollOnResize(
    unpinned,
    { scrollTop: 0, scrollHeight: 0, clientHeight: 0 },
    defaultConfig,
  );
  assert.equal(hiddenResize.state.pinned, false);
  assert.equal(hiddenResize.shouldSnap, false);
});

test('stickyScroll: session boundary policy re-pins on submit/session_switch/jump_to_bottom and NEVER force-pins on background focus refresh', () => {
  const scrolledUpMetrics: ScrollMetrics = { scrollTop: 320, scrollHeight: 2400, clientHeight: 600 };
  const unpinned = reduceStickyScrollUnpin(
    createStickyScrollState({ initialPinned: true }),
    scrolledUpMetrics,
    defaultConfig,
  ).state;
  assert.equal(unpinned.pinned, false);
  assert.equal(unpinned.showJumpToLatest, true);

  // Background window focus reload MUST preserve unpinned position
  const focusReload = reduceStickyScrollSessionBoundary(
    unpinned,
    'background_refresh',
    scrolledUpMetrics,
    defaultConfig,
  );
  assert.equal(focusReload.state.pinned, false);
  assert.equal(focusReload.shouldSnap, false);
  assert.equal(focusReload.state.showJumpToLatest, true);

  // Explicit user submit immediately re-engages sticky-bottom and snaps
  const onSubmit = reduceStickyScrollSessionBoundary(
    unpinned,
    'user_submit',
    scrolledUpMetrics,
    defaultConfig,
  );
  assert.equal(onSubmit.state.pinned, true);
  assert.equal(onSubmit.shouldSnap, true);
  assert.equal(onSubmit.targetScrollTop, 1800);
  assert.equal(onSubmit.state.showJumpToLatest, false);

  // Switching to another session pins and snaps to latest
  const onSessionSwitch = reduceStickyScrollSessionBoundary(
    unpinned,
    'session_switch',
    { scrollTop: 0, scrollHeight: 3000, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(onSessionSwitch.state.pinned, true);
  assert.equal(onSessionSwitch.shouldSnap, true);
  assert.equal(onSessionSwitch.targetScrollTop, 2400);

  // Clicking Jump to bottom re-engages sticky-bottom
  const onJump = reduceStickyScrollSessionBoundary(
    unpinned,
    'jump_to_bottom',
    scrolledUpMetrics,
    defaultConfig,
  );
  assert.equal(onJump.state.pinned, true);
  assert.equal(onJump.shouldSnap, true);
  assert.equal(onJump.targetScrollTop, 1800);

  // Locating an earlier turn explicitly unpins
  const pinnedState = reduceStickyScrollPin(unpinned, scrolledUpMetrics, true).state;
  const onLocate = reduceStickyScrollSessionBoundary(
    pinnedState,
    'locate_message',
    { scrollTop: 1800, scrollHeight: 2400, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(onLocate.state.pinned, false);
});

test('stickyScroll: computeStepsScrollSignature detects concurrent updates to earlier parallel steps', () => {
  const before = computeStepsScrollSignature([
    { id: 'call-1', status: 'running', summary: 'fetching', detailText: '' },
    { id: 'call-2', status: 'running', summary: 'parsing', detailText: '' },
  ]);
  const earlierUpdated = computeStepsScrollSignature([
    { id: 'call-1', status: 'success', summary: 'fetched 12 rows', detailText: '{"rows":12}' },
    { id: 'call-2', status: 'running', summary: 'parsing', detailText: '' },
  ]);
  const planUpdated = computeStepsScrollSignature([
    {
      id: 'call-1',
      status: 'success',
      summary: 'fetched 12 rows',
      detailText: '{"rows":12}',
      plan: { revision: 2, steps: [{ status: 'done' }, { status: 'in_progress' }] },
    },
    { id: 'call-2', status: 'running', summary: 'parsing', detailText: '' },
  ]);
  assert.notEqual(before, earlierUpdated);
  assert.notEqual(earlierUpdated, planUpdated);
  assert.equal(computeStepsScrollSignature([]), '0');
});

test('stickyScroll: resolveTerminalScrollAction distinguishes live sticky vs replay activity top-reset vs replay active log', () => {
  // Live mode follows latest via sticky-scroll
  assert.deepEqual(
    resolveTerminalScrollAction({
      mode: 'live',
      isCollapsed: false,
      suppressed: false,
      activityId: 'act-1',
      prevReplayActivityId: null,
      activeLogId: null,
      replayLogManualLock: false,
    }),
    { kind: 'sticky_follow' },
  );

  // Replay mode: switching to a different historical activity.id resets to top ($ command header)
  assert.deepEqual(
    resolveTerminalScrollAction({
      mode: 'replay',
      isCollapsed: false,
      suppressed: false,
      activityId: 'act-2',
      prevReplayActivityId: 'act-1',
      activeLogId: null,
      replayLogManualLock: false,
    }),
    { kind: 'scroll_top' },
  );

  // Replay mode: staying on the same activity.id (e.g. expanding extraBody) does NOT jump
  assert.deepEqual(
    resolveTerminalScrollAction({
      mode: 'replay',
      isCollapsed: false,
      suppressed: false,
      activityId: 'act-2',
      prevReplayActivityId: 'act-2',
      activeLogId: null,
      replayLogManualLock: false,
    }),
    { kind: 'none' },
  );

  // Replay mode logEntries (no shell activity): scrolls active log row into view when not manually locked
  assert.deepEqual(
    resolveTerminalScrollAction({
      mode: 'replay',
      isCollapsed: false,
      suppressed: false,
      activityId: null,
      prevReplayActivityId: null,
      activeLogId: 'log-7',
      replayLogManualLock: false,
    }),
    { kind: 'scroll_active_log', activeLogId: 'log-7' },
  );

  // Replay mode logEntries with manual lock respects user scroll position
  assert.deepEqual(
    resolveTerminalScrollAction({
      mode: 'replay',
      isCollapsed: false,
      suppressed: false,
      activityId: null,
      prevReplayActivityId: null,
      activeLogId: 'log-8',
      replayLogManualLock: true,
    }),
    { kind: 'none' },
  );

  // Collapsed or suppressed performs no scroll
  assert.deepEqual(
    resolveTerminalScrollAction({
      mode: 'live',
      isCollapsed: true,
      suppressed: false,
      activityId: 'act-1',
      prevReplayActivityId: null,
      activeLogId: null,
      replayLogManualLock: false,
    }),
    { kind: 'none' },
  );
});

test('stickyScroll: computeNearestScrollTop, computeCenteredScrollTop, and findActiveDockStepIndex handle all bounds cleanly', () => {
  // Already visible -> null
  assert.equal(
    computeNearestScrollTop({
      containerScrollTop: 100,
      containerClientHeight: 200,
      containerScrollHeight: 800,
      itemOffsetTop: 140,
      itemHeight: 32,
      paddingPx: 6,
    }),
    null,
  );
  // Above viewport -> scrolls up just enough to reveal top + padding
  assert.equal(
    computeNearestScrollTop({
      containerScrollTop: 200,
      containerClientHeight: 200,
      containerScrollHeight: 800,
      itemOffsetTop: 80,
      itemHeight: 32,
      paddingPx: 6,
    }),
    74,
  );
  // Below viewport -> scrolls down just enough to reveal bottom + padding
  assert.equal(
    computeNearestScrollTop({
      containerScrollTop: 0,
      containerClientHeight: 200,
      containerScrollHeight: 800,
      itemOffsetTop: 320,
      itemHeight: 32,
      paddingPx: 6,
    }),
    158,
  );
  // Centered scroll clamps cleanly within [0, maxScrollTop]
  assert.equal(
    computeCenteredScrollTop({
      containerScrollTop: 500,
      containerClientHeight: 400,
      containerScrollHeight: 2000,
      itemOffsetTop: 900,
      itemHeight: 100,
    }),
    750,
  );
  assert.equal(
    computeCenteredScrollTop({
      containerScrollTop: 500,
      containerClientHeight: 400,
      containerScrollHeight: 2000,
      itemOffsetTop: 20,
      itemHeight: 60,
    }),
    0,
  );

  // Active dock step prefers running, else latest finished/error, else last
  assert.equal(findActiveDockStepIndex([]), -1);
  assert.equal(
    findActiveDockStepIndex([
      { status: 'done' },
      { status: 'running' },
      { status: 'pending' },
    ]),
    1,
  );
  assert.equal(
    findActiveDockStepIndex([
      { status: 'done' },
      { status: 'error' },
      { status: 'pending' },
    ]),
    1,
  );
  assert.equal(
    findActiveDockStepIndex([{ status: 'pending' }, { status: 'pending' }]),
    1,
  );

  // Sanity-check geometry helpers
  assert.equal(getDistanceFromBottom({ scrollTop: 980, scrollHeight: 1600, clientHeight: 600 }), 20);
  assert.equal(isNearBottom({ scrollTop: 980, scrollHeight: 1600, clientHeight: 600 }, 28), true);
  assert.equal(hasScrollOverflow({ scrollTop: 0, scrollHeight: 605, clientHeight: 600 }, 8), false);
});

test('stickyScroll regression: shrink-then-grow clamp race stays pinned while untracked scroll with unchanged layout unpins', () => {
  let state = createStickyScrollState({ initialPinned: true });
  state = reduceStickyScrollOnResize(
    state,
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(state.lastScrollTop, 1000);
  assert.equal(state.lastMaxScrollTop, 1000);

  // Layout shrinks (FollowUpBar unmounts / composer shrinks / trace-collapse animation), clamping scrollTop -> 850,
  // and new streaming content grows scrollHeight -> 1720 BEFORE the queued async scroll event fires.
  const shrinkGrowRace = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 850, scrollHeight: 1720, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(shrinkGrowRace.state.pinned, true);
  assert.equal(shrinkGrowRace.userUnpinned, false);
  assert.equal(shrinkGrowRace.shouldSnap, true);
  assert.equal(shrinkGrowRace.targetScrollTop, 1120);
  assert.equal(shrinkGrowRace.state.lastScrollTop, 1120);
  assert.equal(shrinkGrowRace.state.lastMaxScrollTop, 1120);

  // Untracked upward scroll (e.g. browser Find-in-Page Cmd+F) while layout geometry is unchanged DOES unpin
  const findInPageScroll = reduceStickyScrollOnScroll(
    shrinkGrowRace.state,
    { scrollTop: 420, scrollHeight: 1720, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(findInPageScroll.state.pinned, false);
  assert.equal(findInPageScroll.userUnpinned, true);
  assert.equal(findInPageScroll.shouldSnap, false);
});

test('stickyScroll regression: subpixel bounce after gentle upward scroll never prematurely re-pins, while reaching bottom does', () => {
  let state = reduceStickyScrollOnResize(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;

  // User gently scrolls up -12px (within 28px threshold)
  state = reduceStickyScrollOnWheel(
    state,
    { scrollTop: 1000, scrollHeight: 1600, clientHeight: 600 },
    -12,
    false,
    defaultConfig,
  ).state;
  state = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 988, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(state.pinned, false);

  // HiDPI subpixel bounce (+0.8px) stays unpinned
  const subpixelBounce = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 988.8, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  );
  state = subpixelBounce.state;
  assert.equal(state.pinned, false);

  // Clear downward scroll (+5px) within bottom threshold re-pins
  const clearDown = reduceStickyScrollOnScroll(
    state,
    { scrollTop: 994, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(clearDown.state.pinned, true);

  // Even a 1px scroll right onto the very bottom edge (999 -> 1000) re-pins
  const unpinnedAt999 = reduceStickyScrollUnpin(
    state,
    { scrollTop: 999, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  ).state;
  const hitBottomEdge = reduceStickyScrollOnScroll(
    unpinnedAt999,
    { scrollTop: 1000, scrollHeight: 1600, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(hitBottomEdge.state.pinned, true);
});

test('stickyScroll regression: programmatic locate scroll near bottom never falsely re-pins until user gesture', () => {
  let state = reduceStickyScrollUnpin(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 100, scrollHeight: 2000, clientHeight: 600 },
    defaultConfig,
  ).state;

  // Locate Turn 4 (near bottom: nextTop = 1380, distFromBottom = 20 <= 28)
  state = reduceStickyScrollSessionBoundary(
    state,
    'locate_message',
    { scrollTop: 100, scrollHeight: 2000, clientHeight: 600 },
    defaultConfig,
  ).state;
  assert.equal(state.pinned, false);
  assert.equal(state.programmaticLocateActive, true);

  // Smooth scroll animates downward into near-bottom zone -> MUST remain unpinned!
  for (const pos of [600, 1100, 1375, 1380]) {
    state = reduceStickyScrollOnScroll(
      state,
      { scrollTop: pos, scrollHeight: 2000, clientHeight: 600 },
      defaultConfig,
    ).state;
    assert.equal(state.pinned, false, `Locate smooth scroll at ${pos} must not re-pin`);
  }

  // Next streaming delta grows scrollHeight while locked on located turn -> MUST NOT snap!
  const duringStream = reduceStickyScrollOnResize(
    state,
    { scrollTop: 1380, scrollHeight: 2400, clientHeight: 600 },
    defaultConfig,
  );
  assert.equal(duringStream.state.pinned, false);
  assert.equal(duringStream.shouldSnap, false);

  // Once the user manually wheels downward near bottom, programmaticLocateActive clears and re-pins
  const userWheelDown = reduceStickyScrollOnWheel(
    duringStream.state,
    { scrollTop: 1790, scrollHeight: 2400, clientHeight: 600 },
    24,
    false,
    defaultConfig,
  );
  assert.equal(userWheelDown.state.programmaticLocateActive, false);
  assert.equal(userWheelDown.state.pinned, true);
});

test('stickyScroll regression: macOS Cmd+ArrowUp/ArrowDown keys and bordered scrollbar hit geometry', () => {
  assert.equal(isUpwardScrollKey('ArrowUp', false, true), true);
  assert.equal(isDownwardScrollKey('ArrowDown', false, true), true);
  assert.equal(isUpwardScrollKey('c', false, true), false);
  assert.equal(isDownwardScrollKey('v', false, true), false);

  const metrics: ScrollMetrics = { scrollTop: 1000, scrollHeight: 1600, clientHeight: 600 };
  const pinned = reduceStickyScrollOnResize(
    createStickyScrollState({ initialPinned: true }),
    { scrollTop: 0, scrollHeight: 1600, clientHeight: 600 },
    compactConfig,
  ).state;

  const cmdUp = reduceStickyScrollOnKeyDown(pinned, metrics, 'ArrowUp', false, false, false, compactConfig, true);
  assert.equal(cmdUp.state.pinned, false);
  assert.equal(cmdUp.userUnpinned, true);

  const cmdDownNearBottom = reduceStickyScrollOnKeyDown(
    cmdUp.state,
    { scrollTop: 990, scrollHeight: 1600, clientHeight: 600 },
    'ArrowDown',
    false,
    false,
    false,
    compactConfig,
    true,
  );
  assert.equal(cmdDownNearBottom.state.pinned, true);
  assert.equal(cmdDownNearBottom.shouldSnap, true);

  // Bordered container with ZERO layout scrollbar (2px left + 2px right border -> offsetWidth - clientWidth = 4)
  assert.equal(
    isScrollbarPointerHit({
      clientX: 499,
      clientY: 200,
      rectLeft: 0,
      rectRight: 504,
      rectTop: 0,
      rectBottom: 604,
      clientLeft: 2,
      clientTop: 2,
      borderLeft: 2,
      borderRight: 2,
      borderTop: 2,
      borderBottom: 2,
      clientWidth: 500,
      offsetWidth: 504,
      clientHeight: 600,
      offsetHeight: 604,
      targetIsContainer: false,
      hasOverflow: true,
    }),
    false,
  );

  // Bordered container WITH 6px layout scrollbar (offsetWidth = 510 = 500 + 4 border + 6 scrollbar)
  assert.equal(
    isScrollbarPointerHit({
      clientX: 501,
      clientY: 200,
      rectLeft: 0,
      rectRight: 510,
      rectTop: 0,
      rectBottom: 604,
      clientLeft: 2,
      clientTop: 2,
      borderLeft: 2,
      borderRight: 2,
      borderTop: 2,
      borderBottom: 2,
      clientWidth: 500,
      offsetWidth: 510,
      clientHeight: 600,
      offsetHeight: 604,
      targetIsContainer: false,
      hasOverflow: true,
    }),
    false,
  );
  assert.equal(
    isScrollbarPointerHit({
      clientX: 505,
      clientY: 200,
      rectLeft: 0,
      rectRight: 510,
      rectTop: 0,
      rectBottom: 604,
      clientLeft: 2,
      clientTop: 2,
      borderLeft: 2,
      borderRight: 2,
      borderTop: 2,
      borderBottom: 2,
      clientWidth: 500,
      offsetWidth: 510,
      clientHeight: 600,
      offsetHeight: 604,
      targetIsContainer: true,
      hasOverflow: true,
    }),
    true,
  );
});

test('stickyScroll multi-turn submit UX: active turn viewport pushes previous turn above fold with zero composer-resize feedback loop', () => {
  const clientHeight = 700;
  // Invariant: activeTurnMinHeight + (composerHeight + COMPOSER_CLEARANCE_PX) === clientHeight - STREAM_TOP_INSET_PX
  for (const composerH of [100, 140, 215, 290]) {
    const minH = computeActiveTurnMinHeightPx(clientHeight, composerH);
    const pb = composerH + COMPOSER_CLEARANCE_PX;
    assert.equal(minH + pb, clientHeight - STREAM_TOP_INSET_PX);
  }
  assert.equal(computeActiveTurnMinHeightPx(0, 140), 0);
  assert.equal(computeActiveTurnMinHeightPx(120, 200), 0);

  // Multi-turn geometry verification: Turn 1..3 height = 2500, Turn 4 submitted (user bubble 56px + thinking 44px)
  const prevTurnsTotalTop = 2540;
  const composerH = 140;
  const pb = composerH + COMPOSER_CLEARANCE_PX;
  const minH = computeActiveTurnMinHeightPx(clientHeight, composerH);
  assert.equal(minH, 512);

  // Frame 1 (Turn 4 natural height = 100 < 512 -> box takes minH = 512)
  const scrollHeightFrame1 = prevTurnsTotalTop + Math.max(100, minH) + pb;
  const snapFrame1 = reduceStickyScrollPin(
    createStickyScrollState({ initialPinned: false }),
    { scrollTop: 200, scrollHeight: scrollHeightFrame1, clientHeight },
    true,
  );
  assert.equal(snapFrame1.state.pinned, true);
  assert.equal(snapFrame1.shouldSnap, true);
  // Turn 4's top edge in viewport = prevTurnsTotalTop - targetScrollTop = exactly STREAM_TOP_INSET_PX (24px)!
  assert.equal(prevTurnsTotalTop - snapFrame1.targetScrollTop, STREAM_TOP_INSET_PX);

  // Once Turn 4 streams past minH (natural height = 840 > 512), sticky-bottom follows latest output line-by-line
  const scrollHeightOverflow = prevTurnsTotalTop + Math.max(840, minH) + pb;
  const snapOverflow = reduceStickyScrollOnResize(
    snapFrame1.state,
    { scrollTop: snapFrame1.targetScrollTop, scrollHeight: scrollHeightOverflow, clientHeight },
    defaultConfig,
  );
  assert.equal(snapOverflow.shouldSnap, true);
  assert.equal(snapOverflow.targetScrollTop, scrollHeightOverflow - clientHeight);

  // Turn grouping preserves stable turn keys across optimistic submit -> committed reply -> next turn
  const beforeCommit = partitionConversationTurnGroups([
    { kind: 'user', idx: 0 },
    { kind: 'assistant_turn', idx: 1 },
    { kind: 'user', idx: 2 },
  ]);
  const afterCommit = partitionConversationTurnGroups([
    { kind: 'user', idx: 0 },
    { kind: 'assistant_turn', idx: 1 },
    { kind: 'user', idx: 2 },
    { kind: 'assistant_turn', idx: 3 },
  ]);
  const afterNextTurn = partitionConversationTurnGroups([
    { kind: 'user', idx: 0 },
    { kind: 'assistant_turn', idx: 1 },
    { kind: 'user', idx: 2 },
    { kind: 'assistant_turn', idx: 3 },
    { kind: 'user', idx: 4 },
  ]);
  assert.deepEqual(beforeCommit.map((g) => g.key), ['turn-u-0', 'turn-u-2']);
  assert.deepEqual(afterCommit.map((g) => g.key), ['turn-u-0', 'turn-u-2']);
  assert.deepEqual(afterNextTurn.map((g) => g.key), ['turn-u-0', 'turn-u-2', 'turn-u-4']);
});

test('stickyScroll wiring: WorkspaceClient, ToolExecutionTrace, ActivityStageOverlay, and secondary lists satisfy invariants', () => {
  const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const workspaceSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/WorkspaceClient.tsx'), 'utf8');
  const traceSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/ToolExecutionTrace.tsx'), 'utf8');
  const planSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/PlanProgressCard.tsx'), 'utf8');
  const overlaySrc = fs.readFileSync(path.join(webRoot, 'components/workspace/ActivityStageOverlay.tsx'), 'utf8');
  const sandboxSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/SandboxPanel.tsx'), 'utf8');
  const dockSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/ComposerCanvasDock.tsx'), 'utf8');
  const replaySrc = fs.readFileSync(path.join(webRoot, 'components/workspace/VideoReplayPlayer.tsx'), 'utf8');
  const hookSrc = fs.readFileSync(path.join(webRoot, 'lib/workspace/useStickyScroll.ts'), 'utf8');

  // 1. WorkspaceClient: uses useStickyScroll, [overflow-anchor:none], tabIndex={-1}, removes unconditional post-turn scrollIntoView yank,
  // re-pins immediately on submit + uses active-turn viewport min-height + zero-flicker settlingTurn handoff,
  // uses scrollToPosition on locate, keeps floating scroll-to-bottom button out of floatingComposer flow height,
  // and preserves live trace expansion across live -> committed handoff.
  assert.match(workspaceSrc, /useStickyScroll<HTMLDivElement, HTMLDivElement>/);
  assert.match(workspaceSrc, /ref=\{chatScroll\.scrollRef\}/);
  assert.match(workspaceSrc, /ref=\{chatScroll\.contentRef\}/);
  assert.match(workspaceSrc, /\[overflow-anchor:none\]/);
  assert.match(workspaceSrc, /tabIndex=\{-1\}[\s\S]*data-testid="chat-message-stream"/);
  assert.ok(
    !workspaceSrc.includes("messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })"),
    'Unconditional post-turn scrollIntoView yank must be removed',
  );
  assert.match(workspaceSrc, /chatScrollRef\.current\?\.scrollToBottom\(\)/);
  assert.match(workspaceSrc, /chatScrollRef\.current\?\.scrollToPosition\(/);
  assert.match(workspaceSrc, /prevStickySessionIdRef\.current !== selectedSessionId/);
  assert.match(workspaceSrc, /prevStickyViewRef\.current !== 'chat' && workspaceView === 'chat'/);
  assert.match(workspaceSrc, /computeActiveTurnMinHeightPx\(/);
  assert.match(workspaceSrc, /partitionConversationTurnGroups\(/);
  assert.match(workspaceSrc, /data-testid=\{keepLatestTurnViewport \? 'active-turn-viewport' : undefined\}/);
  assert.match(workspaceSrc, /setSettlingTurn\(/);
  assert.match(workspaceSrc, /data-testid="chat-scroll-to-bottom-btn"/);
  assert.match(workspaceSrc, /absolute inset-x-0 bottom-\[calc\(100%-0\.75rem\)\]/);
  assert.match(workspaceSrc, /preservedExpandedTurnKeys/);

  // 2. ToolExecutionTrace & PlanProgressCard: uses useStickyScroll & computeStepsScrollSignature, removes stuck smoothToBottomRef/programmaticTargetRef,
  // adds [overflow-anchor:none] + tabIndex={-1}, unpins when expanding earlier steps or earlier inline PlanProgressCard, and propagates manual live interaction.
  assert.match(traceSrc, /useStickyScroll<HTMLDivElement, HTMLOListElement>/);
  assert.match(traceSrc, /computeStepsScrollSignature\(steps\)/);
  assert.match(traceSrc, /\[overflow-anchor:none\]/);
  assert.match(traceSrc, /tabIndex=\{-1\}[\s\S]*data-testid="tool-trace-scroll"/);
  assert.ok(!traceSrc.includes('smoothToBottomRef'), 'smoothToBottomRef deadlock state must be removed');
  assert.ok(!traceSrc.includes('programmaticTargetRef'), 'programmaticTargetRef deadlock state must be removed');
  assert.match(traceSrc, /if \(index < steps\.length - 1\)\s*\{\s*traceScroll\.unpin\(\)/);
  assert.match(traceSrc, /onUserUnpin:\s*handleUserScrollUnpin/);
  assert.match(planSrc, /onOpenChange\?: \(open: boolean\) => void/);

  // 3. ActivityStageOverlay: uses useStickyScroll + resolveTerminalScrollAction + Latest jump pill + replay active-log follow + tabIndex={-1}
  assert.match(overlaySrc, /useStickyScroll<HTMLDivElement, HTMLDivElement>/);
  assert.match(overlaySrc, /resolveTerminalScrollAction\(/);
  assert.match(overlaySrc, /scrollChildIntoContainerNearest\(/);
  assert.match(overlaySrc, /tabIndex=\{-1\}[\s\S]*data-testid="activity-terminal-scroll"/);
  assert.match(overlaySrc, /data-testid="activity-terminal-jump-latest"/);
  assert.match(overlaySrc, /data-testid="activity-terminal-follow-active"/);
  assert.ok(
    !overlaySrc.includes('el.scrollTop = el.scrollHeight;'),
    'Unconditional el.scrollTop = el.scrollHeight must be removed',
  );

  // 4. Secondary lists & hook: callback ref in useActiveItemAutoScroll, scrollend + mousemove scrollbar release, accumulated touch delta
  assert.match(hookSrc, /scrollEl\.addEventListener\('scrollend'/);
  assert.match(hookSrc, /window\.addEventListener\('mousemove'/);
  assert.match(hookSrc, /const \[containerEl, setContainerEl\] = useState<TContainer \| null>\(null\)/);
  assert.match(sandboxSrc, /useActiveItemAutoScroll<HTMLDivElement>/);
  assert.match(sandboxSrc, /setFollowPolicy\(isLatest \? 'auto' : 'pinned'\)/);
  assert.match(dockSrc, /useActiveItemAutoScroll<HTMLDivElement>/);
  assert.match(dockSrc, /findActiveDockStepIndex\(steps\)/);
  assert.match(replaySrc, /useActiveItemAutoScroll<HTMLDivElement>/);
  assert.match(replaySrc, /data-active-chapter=\{isActive \? 'true' : undefined\}/);
});
