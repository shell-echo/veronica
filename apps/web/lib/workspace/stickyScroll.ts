export const DEFAULT_BOTTOM_THRESHOLD_PX = 28;
export const DEFAULT_OVERFLOW_THRESHOLD_PX = 8;
export const OVERLAY_SCROLLBAR_GUTTER_PX = 18;
export const SCROLL_UP_EPSILON_PX = 1;
export const SCROLL_DOWN_EPSILON_PX = 2;
export const TOUCH_MOVE_THRESHOLD_PX = 2;
export const COMPOSER_CLEARANCE_PX = 24;
export const STREAM_TOP_INSET_PX = 24;

export interface ScrollMetrics {
  scrollTop: number;
  scrollHeight: number;
  clientHeight: number;
}

export interface StickyScrollConfig {
  bottomThresholdPx: number;
  overflowThresholdPx: number;
  jumpButtonThresholdPx: number;
}

export interface StickyScrollOptions {
  /** Distance from bottom (px) considered "at bottom / pinned". Default: 28. */
  bottomThresholdPx?: number;
  /** Minimum overflow (px) before container is considered scrollable. Default: 8. */
  overflowThresholdPx?: number;
  /** Minimum distance from bottom (px) before showing jump-to-latest pill while unpinned. Defaults to bottomThresholdPx. */
  jumpButtonThresholdPx?: number;
  /** Initial pinned state. Default: true. */
  initialPinned?: boolean;
}

export interface StickyScrollState {
  pinned: boolean;
  showJumpToLatest: boolean;
  lastScrollTop: number;
  lastMaxScrollTop: number;
  scrollbarDragActive: boolean;
  programmaticLocateActive: boolean;
}

export interface StickyScrollTransitionResult {
  state: StickyScrollState;
  /** True when caller should synchronously assign `el.scrollTop = targetScrollTop`. */
  shouldSnap: boolean;
  /** Target scrollTop when `shouldSnap` is true. */
  targetScrollTop: number;
  /** True when this transition explicitly moved `pinned` from true -> false due to user action. */
  userUnpinned: boolean;
}

export interface ScrollableNodeMetrics {
  scrollTop: number;
  scrollHeight: number;
  clientHeight: number;
  overflowY: string;
  overscrollBehaviorY?: string;
}

export interface ScrollbarHitGeometry {
  clientX: number;
  clientY: number;
  rectLeft: number;
  rectRight: number;
  rectTop: number;
  rectBottom: number;
  clientLeft?: number;
  clientTop?: number;
  borderLeft?: number;
  borderRight?: number;
  borderTop?: number;
  borderBottom?: number;
  clientWidth: number;
  offsetWidth: number;
  clientHeight: number;
  offsetHeight: number;
  targetIsContainer: boolean;
  hasOverflow: boolean;
  rtl?: boolean;
}

export type SessionScrollBoundaryEvent =
  | 'session_switch'
  | 'user_submit'
  | 'jump_to_bottom'
  | 'branch_switch'
  | 'background_refresh'
  | 'locate_message';

export type TerminalScrollAction =
  | { kind: 'sticky_follow' }
  | { kind: 'scroll_top' }
  | { kind: 'scroll_active_log'; activeLogId: string }
  | { kind: 'none' };

export function normalizeStickyScrollConfig(options?: StickyScrollOptions): StickyScrollConfig {
  const bottomThresholdPx = Math.max(0, options?.bottomThresholdPx ?? DEFAULT_BOTTOM_THRESHOLD_PX);
  const overflowThresholdPx = Math.max(0, options?.overflowThresholdPx ?? DEFAULT_OVERFLOW_THRESHOLD_PX);
  const jumpButtonThresholdPx = Math.max(0, options?.jumpButtonThresholdPx ?? bottomThresholdPx);
  return {
    bottomThresholdPx,
    overflowThresholdPx,
    jumpButtonThresholdPx,
  };
}

export function createStickyScrollState(options?: StickyScrollOptions): StickyScrollState {
  return {
    pinned: options?.initialPinned ?? true,
    showJumpToLatest: false,
    lastScrollTop: 0,
    lastMaxScrollTop: 0,
    scrollbarDragActive: false,
    programmaticLocateActive: false,
  };
}

export function getMaxScrollTop(metrics: ScrollMetrics): number {
  return Math.max(0, metrics.scrollHeight - metrics.clientHeight);
}

export function getDistanceFromBottom(metrics: ScrollMetrics): number {
  return Math.max(0, metrics.scrollHeight - metrics.scrollTop - metrics.clientHeight);
}

export function isNearBottom(
  metrics: ScrollMetrics,
  bottomThresholdPx = DEFAULT_BOTTOM_THRESHOLD_PX,
): boolean {
  return getDistanceFromBottom(metrics) <= bottomThresholdPx;
}

export function hasScrollOverflow(
  metrics: ScrollMetrics,
  overflowThresholdPx = DEFAULT_OVERFLOW_THRESHOLD_PX,
): boolean {
  return getMaxScrollTop(metrics) > overflowThresholdPx;
}

export function shouldShowJumpToLatest(
  pinned: boolean,
  metrics: ScrollMetrics,
  config: StickyScrollConfig,
): boolean {
  if (pinned) return false;
  if (!hasScrollOverflow(metrics, config.overflowThresholdPx)) return false;
  return getDistanceFromBottom(metrics) > config.jumpButtonThresholdPx;
}

export function isUpwardScrollKey(key: string, shiftKey = false, metaKey = false): boolean {
  if (metaKey) return key === 'ArrowUp';
  return key === 'ArrowUp' || key === 'PageUp' || key === 'Home' || (key === ' ' && shiftKey);
}

export function isDownwardScrollKey(key: string, shiftKey = false, metaKey = false): boolean {
  if (metaKey) return key === 'ArrowDown';
  return key === 'ArrowDown' || key === 'PageDown' || key === 'End' || (key === ' ' && !shiftKey);
}

export function isEditableElementLike(
  node: { tagName?: string; isContentEditable?: boolean } | null | undefined,
): boolean {
  if (!node) return false;
  if (node.isContentEditable) return true;
  const tag = (node.tagName ?? '').toUpperCase();
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
}

function isScrollableOverflowValue(overflowY: string): boolean {
  return overflowY === 'auto' || overflowY === 'scroll' || overflowY === 'overlay';
}

/**
 * Pure check determining whether a wheel/touch/key scroll gesture originating inside a
 * descendant element will be consumed (or overscroll-trapped) by an inner scrollable container
 * before reaching the outer sticky-scroll container.
 */
export function hasScrollableDescendantConsumingScroll(
  ancestorChain: readonly ScrollableNodeMetrics[],
  direction: 'up' | 'down',
): boolean {
  for (const node of ancestorChain) {
    if (!isScrollableOverflowValue(node.overflowY)) continue;
    const maxScrollTop = Math.max(0, node.scrollHeight - node.clientHeight);
    if (maxScrollTop <= 1) continue;

    if (direction === 'up' && node.scrollTop > 1) {
      return true;
    }
    if (direction === 'down' && node.scrollTop + node.clientHeight < node.scrollHeight - 1) {
      return true;
    }
    const overscroll = node.overscrollBehaviorY ?? 'auto';
    if (overscroll === 'contain' || overscroll === 'none') {
      return true;
    }
  }
  return false;
}

/**
 * DOM adapter for `hasScrollableDescendantConsumingScroll`.
 * Walks from `target` up to (excluding) `container`.
 */
export function doesInnerScrollableConsume(
  target: EventTarget | null,
  container: HTMLElement,
  direction: 'up' | 'down',
): boolean {
  if (typeof window === 'undefined' || !target || !(target instanceof Node)) return false;
  let cur: HTMLElement | null = target instanceof HTMLElement ? target : target.parentElement;
  const chain: ScrollableNodeMetrics[] = [];
  while (cur && cur !== container) {
    const style = window.getComputedStyle(cur);
    chain.push({
      scrollTop: cur.scrollTop,
      scrollHeight: cur.scrollHeight,
      clientHeight: cur.clientHeight,
      overflowY: style.overflowY,
      overscrollBehaviorY: style.overscrollBehaviorY,
    });
    cur = cur.parentElement;
  }
  return hasScrollableDescendantConsumingScroll(chain, direction);
}

/**
 * Detects whether a pointerdown landed on a vertical/horizontal scrollbar track or thumb,
 * supporting both classic layout scrollbars and macOS overlay scrollbars.
 */
export function isScrollbarPointerHit(geom: ScrollbarHitGeometry): boolean {
  if (!geom.hasOverflow) return false;

  const clientLeft = geom.clientLeft ?? 0;
  const clientTop = geom.clientTop ?? 0;
  const borderLeft = geom.borderLeft ?? 0;
  const borderRight = geom.borderRight ?? 0;
  const borderTop = geom.borderTop ?? 0;
  const borderBottom = geom.borderBottom ?? 0;

  const verticalBarWidth = Math.max(
    0,
    geom.offsetWidth - geom.clientWidth - borderLeft - borderRight,
  );
  if (verticalBarWidth > 0) {
    if (geom.rtl) {
      const rtlBarRight =
        clientLeft > borderLeft ? geom.rectLeft + clientLeft : geom.rectLeft + borderLeft + verticalBarWidth;
      if (geom.clientX >= geom.rectLeft + borderLeft && geom.clientX <= rtlBarRight) return true;
    } else if (
      geom.clientX >= geom.rectLeft + clientLeft + geom.clientWidth &&
      geom.clientX <= geom.rectRight - borderRight
    ) {
      return true;
    }
  }

  const horizontalBarHeight = Math.max(
    0,
    geom.offsetHeight - geom.clientHeight - borderTop - borderBottom,
  );
  if (
    horizontalBarHeight > 0 &&
    geom.clientY >= geom.rectTop + clientTop + geom.clientHeight &&
    geom.clientY <= geom.rectBottom - borderBottom
  ) {
    return true;
  }

  // macOS / mobile overlay scrollbars have zero layout gutter width, but pointerdown on the
  // scrollbar thumb targets the scroll container directly along the trailing edge.
  if (geom.targetIsContainer) {
    if (geom.rtl) {
      if (geom.clientX <= geom.rectLeft + borderLeft + OVERLAY_SCROLLBAR_GUTTER_PX) return true;
    } else if (geom.clientX >= geom.rectRight - borderRight - OVERLAY_SCROLLBAR_GUTTER_PX) {
      return true;
    }
  }

  return false;
}

export function isScrollbarPointerEvent(
  el: HTMLElement,
  event: Pick<PointerEvent, 'clientX' | 'clientY' | 'target'>,
  overflowThresholdPx = DEFAULT_OVERFLOW_THRESHOLD_PX,
): boolean {
  const rect = el.getBoundingClientRect();
  const metrics = readElementScrollMetrics(el);
  const style = typeof window !== 'undefined' ? window.getComputedStyle(el) : null;
  const rtl = style?.direction === 'rtl';
  const borderLeft = style ? parseFloat(style.borderLeftWidth) || 0 : el.clientLeft;
  const borderRight = style ? parseFloat(style.borderRightWidth) || 0 : 0;
  const borderTop = style ? parseFloat(style.borderTopWidth) || 0 : el.clientTop;
  const borderBottom = style ? parseFloat(style.borderBottomWidth) || 0 : 0;
  return isScrollbarPointerHit({
    clientX: event.clientX,
    clientY: event.clientY,
    rectLeft: rect.left,
    rectRight: rect.right,
    rectTop: rect.top,
    rectBottom: rect.bottom,
    clientLeft: el.clientLeft,
    clientTop: el.clientTop,
    borderLeft,
    borderRight,
    borderTop,
    borderBottom,
    clientWidth: el.clientWidth,
    offsetWidth: el.offsetWidth,
    clientHeight: el.clientHeight,
    offsetHeight: el.offsetHeight,
    targetIsContainer: event.target === el,
    hasOverflow: hasScrollOverflow(metrics, overflowThresholdPx),
    rtl,
  });
}

export function readElementScrollMetrics(el: HTMLElement): ScrollMetrics {
  return {
    scrollTop: el.scrollTop,
    scrollHeight: el.scrollHeight,
    clientHeight: el.clientHeight,
  };
}

export function reduceStickyScrollOnScroll(
  state: StickyScrollState,
  metrics: ScrollMetrics,
  config: StickyScrollConfig,
): StickyScrollTransitionResult {
  if (metrics.clientHeight <= 0) {
    return {
      state,
      shouldSnap: false,
      targetScrollTop: state.lastScrollTop,
      userUnpinned: false,
    };
  }
  const maxTop = getMaxScrollTop(metrics);
  const nearBottom = isNearBottom(metrics, config.bottomThresholdPx);
  const overflow = hasScrollOverflow(metrics, config.overflowThresholdPx);
  const movedUp = metrics.scrollTop < state.lastScrollTop - SCROLL_UP_EPSILON_PX;
  const movedDownClearly =
    metrics.scrollTop > state.lastScrollTop + SCROLL_DOWN_EPSILON_PX ||
    (metrics.scrollTop >= maxTop - 1 && metrics.scrollTop > state.lastScrollTop + 0.5);

  let nextPinned = state.pinned;
  let userUnpinned = false;
  let shouldSnap = false;
  let targetScrollTop = metrics.scrollTop;

  if (state.pinned) {
    if (state.scrollbarDragActive) {
      if (!nearBottom) {
        nextPinned = false;
        userUnpinned = true;
      }
    } else if (movedUp && !nearBottom) {
      // Distinguish genuine untracked upward scroll (e.g. browser Find-in-Page while layout
      // geometry is unchanged) from browser scrollTop clamping during layout shrink / shrink-then-grow
      // races (e.g. composer shrink, FollowUpBar unmount, or trace collapse animation).
      const layoutGeometryUnchanged = Math.abs(maxTop - state.lastMaxScrollTop) <= 1;
      if (layoutGeometryUnchanged) {
        nextPinned = false;
        userUnpinned = true;
      } else {
        shouldSnap = Math.abs(metrics.scrollTop - maxTop) > 0.5;
        targetScrollTop = maxTop;
      }
    }
  } else if (!state.programmaticLocateActive && overflow && movedDownClearly && nearBottom) {
    nextPinned = true;
  }

  const finalScrollTop = shouldSnap ? targetScrollTop : metrics.scrollTop;
  const nextState: StickyScrollState = {
    ...state,
    pinned: nextPinned,
    lastScrollTop: finalScrollTop,
    lastMaxScrollTop: maxTop,
    showJumpToLatest: shouldShowJumpToLatest(nextPinned, metrics, config),
  };

  return {
    state: nextState,
    shouldSnap,
    targetScrollTop,
    userUnpinned,
  };
}

export function reduceStickyScrollOnWheel(
  state: StickyScrollState,
  metrics: ScrollMetrics,
  deltaY: number,
  consumedByInner: boolean,
  config: StickyScrollConfig,
): StickyScrollTransitionResult {
  const maxTop = getMaxScrollTop(metrics);
  const clearedTransientState =
    state.scrollbarDragActive || state.programmaticLocateActive
      ? { ...state, scrollbarDragActive: false, programmaticLocateActive: false }
      : state;

  if (consumedByInner || deltaY === 0) {
    return {
      state: clearedTransientState,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: false,
    };
  }

  const overflow = hasScrollOverflow(metrics, config.overflowThresholdPx);
  const nearBottom = isNearBottom(metrics, config.bottomThresholdPx);

  if (deltaY < 0) {
    if (!overflow) {
      return {
        state: clearedTransientState,
        shouldSnap: false,
        targetScrollTop: metrics.scrollTop,
        userUnpinned: false,
      };
    }
    const wasPinned = clearedTransientState.pinned;
    const nextState: StickyScrollState = {
      ...clearedTransientState,
      pinned: false,
      lastScrollTop: metrics.scrollTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: shouldShowJumpToLatest(false, metrics, config),
    };
    return {
      state: nextState,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: wasPinned,
    };
  }

  // Downward wheel while already near bottom re-engages sticky-follow even if
  // the container cannot scroll any further down.
  if (!clearedTransientState.pinned && nearBottom) {
    const nextState: StickyScrollState = {
      ...clearedTransientState,
      pinned: true,
      lastScrollTop: maxTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: false,
    };
    return {
      state: nextState,
      shouldSnap: Math.abs(metrics.scrollTop - maxTop) > 0.5,
      targetScrollTop: maxTop,
      userUnpinned: false,
    };
  }

  return {
    state: clearedTransientState,
    shouldSnap: false,
    targetScrollTop: metrics.scrollTop,
    userUnpinned: false,
  };
}

/**
 * `deltaFingerY = currentTouchClientY - previousTouchClientY`.
 * Positive `deltaFingerY` means the finger moved downward -> scrolling viewport UP toward history.
 * Negative `deltaFingerY` means the finger moved upward -> scrolling viewport DOWN toward latest.
 */
export function reduceStickyScrollOnTouchMove(
  state: StickyScrollState,
  metrics: ScrollMetrics,
  deltaFingerY: number,
  consumedByInner: boolean,
  config: StickyScrollConfig,
): StickyScrollTransitionResult {
  const maxTop = getMaxScrollTop(metrics);
  const clearedTransientState =
    state.scrollbarDragActive || state.programmaticLocateActive
      ? { ...state, scrollbarDragActive: false, programmaticLocateActive: false }
      : state;

  if (consumedByInner || Math.abs(deltaFingerY) <= TOUCH_MOVE_THRESHOLD_PX) {
    return {
      state: clearedTransientState,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: false,
    };
  }

  const overflow = hasScrollOverflow(metrics, config.overflowThresholdPx);
  const nearBottom = isNearBottom(metrics, config.bottomThresholdPx);

  if (deltaFingerY > TOUCH_MOVE_THRESHOLD_PX) {
    if (!overflow) {
      return {
        state: clearedTransientState,
        shouldSnap: false,
        targetScrollTop: metrics.scrollTop,
        userUnpinned: false,
      };
    }
    const wasPinned = clearedTransientState.pinned;
    const nextState: StickyScrollState = {
      ...clearedTransientState,
      pinned: false,
      lastScrollTop: metrics.scrollTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: shouldShowJumpToLatest(false, metrics, config),
    };
    return {
      state: nextState,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: wasPinned,
    };
  }

  if (!clearedTransientState.pinned && nearBottom) {
    const nextState: StickyScrollState = {
      ...clearedTransientState,
      pinned: true,
      lastScrollTop: maxTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: false,
    };
    return {
      state: nextState,
      shouldSnap: Math.abs(metrics.scrollTop - maxTop) > 0.5,
      targetScrollTop: maxTop,
      userUnpinned: false,
    };
  }

  return {
    state: clearedTransientState,
    shouldSnap: false,
    targetScrollTop: metrics.scrollTop,
    userUnpinned: false,
  };
}

export function reduceStickyScrollOnKeyDown(
  state: StickyScrollState,
  metrics: ScrollMetrics,
  key: string,
  shiftKey: boolean,
  isEditable: boolean,
  consumedByInner: boolean,
  config: StickyScrollConfig,
  metaKey = false,
): StickyScrollTransitionResult {
  if (isEditable || consumedByInner) {
    return {
      state,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: false,
    };
  }

  const maxTop = getMaxScrollTop(metrics);
  const isUp = isUpwardScrollKey(key, shiftKey, metaKey);
  const isDown = isDownwardScrollKey(key, shiftKey, metaKey);
  if (!isUp && !isDown) {
    return {
      state,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: false,
    };
  }

  const clearedTransientState =
    state.scrollbarDragActive || state.programmaticLocateActive
      ? { ...state, scrollbarDragActive: false, programmaticLocateActive: false }
      : state;

  if (isUp) {
    if (!hasScrollOverflow(metrics, config.overflowThresholdPx)) {
      return {
        state: clearedTransientState,
        shouldSnap: false,
        targetScrollTop: metrics.scrollTop,
        userUnpinned: false,
      };
    }
    const wasPinned = clearedTransientState.pinned;
    const nextState: StickyScrollState = {
      ...clearedTransientState,
      pinned: false,
      lastScrollTop: metrics.scrollTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: shouldShowJumpToLatest(false, metrics, config),
    };
    return {
      state: nextState,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: wasPinned,
    };
  }

  if (isDown && !clearedTransientState.pinned && isNearBottom(metrics, config.bottomThresholdPx)) {
    const nextState: StickyScrollState = {
      ...clearedTransientState,
      pinned: true,
      lastScrollTop: maxTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: false,
    };
    return {
      state: nextState,
      shouldSnap: Math.abs(metrics.scrollTop - maxTop) > 0.5,
      targetScrollTop: maxTop,
      userUnpinned: false,
    };
  }

  return {
    state: clearedTransientState,
    shouldSnap: false,
    targetScrollTop: metrics.scrollTop,
    userUnpinned: false,
  };
}

export function reduceStickyScrollOnScrollbarPointerDown(
  state: StickyScrollState,
  isScrollbarHit: boolean,
): StickyScrollState {
  if (!isScrollbarHit) return state;
  if (state.scrollbarDragActive && !state.programmaticLocateActive) return state;
  return {
    ...state,
    scrollbarDragActive: true,
    programmaticLocateActive: false,
  };
}

export function reduceStickyScrollOnPointerRelease(
  state: StickyScrollState,
  metrics: ScrollMetrics,
  config: StickyScrollConfig,
): StickyScrollTransitionResult {
  if (!state.scrollbarDragActive) {
    return {
      state,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: false,
    };
  }
  if (metrics.clientHeight <= 0) {
    return {
      state: { ...state, scrollbarDragActive: false },
      shouldSnap: false,
      targetScrollTop: state.lastScrollTop,
      userUnpinned: false,
    };
  }

  const maxTop = getMaxScrollTop(metrics);
  const nearBottom = isNearBottom(metrics, config.bottomThresholdPx);
  const overflow = hasScrollOverflow(metrics, config.overflowThresholdPx);

  // If the user held the scrollbar thumb stationary while content grew below them,
  // releasing away from bottom locks them at their reading position rather than yanking.
  if (overflow && !nearBottom) {
    const wasPinned = state.pinned;
    const nextState: StickyScrollState = {
      pinned: false,
      scrollbarDragActive: false,
      programmaticLocateActive: false,
      lastScrollTop: metrics.scrollTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: shouldShowJumpToLatest(false, metrics, config),
    };
    return {
      state: nextState,
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: wasPinned,
    };
  }

  const nextPinned = state.pinned;
  const shouldSnap = nextPinned && overflow && Math.abs(metrics.scrollTop - maxTop) > 0.5;
  const nextState: StickyScrollState = {
    pinned: nextPinned,
    scrollbarDragActive: false,
    programmaticLocateActive: false,
    lastScrollTop: shouldSnap ? maxTop : metrics.scrollTop,
    lastMaxScrollTop: maxTop,
    showJumpToLatest: shouldShowJumpToLatest(nextPinned, metrics, config),
  };
  return {
    state: nextState,
    shouldSnap,
    targetScrollTop: maxTop,
    userUnpinned: false,
  };
}

export function reduceStickyScrollOnResize(
  state: StickyScrollState,
  metrics: ScrollMetrics,
  config: StickyScrollConfig,
): StickyScrollTransitionResult {
  if (metrics.clientHeight <= 0) {
    return {
      state,
      shouldSnap: false,
      targetScrollTop: state.lastScrollTop,
      userUnpinned: false,
    };
  }
  const maxTop = getMaxScrollTop(metrics);
  if (state.scrollbarDragActive) {
    return {
      state: {
        ...state,
        lastMaxScrollTop: maxTop,
        showJumpToLatest: shouldShowJumpToLatest(state.pinned, metrics, config),
      },
      shouldSnap: false,
      targetScrollTop: metrics.scrollTop,
      userUnpinned: false,
    };
  }

  if (state.pinned) {
    const shouldSnap = Math.abs(metrics.scrollTop - maxTop) > 0.5;
    return {
      state: {
        ...state,
        showJumpToLatest: false,
        lastScrollTop: shouldSnap ? maxTop : metrics.scrollTop,
        lastMaxScrollTop: maxTop,
      },
      shouldSnap,
      targetScrollTop: maxTop,
      userUnpinned: false,
    };
  }

  return {
    state: {
      ...state,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: shouldShowJumpToLatest(false, metrics, config),
    },
    shouldSnap: false,
    targetScrollTop: metrics.scrollTop,
    userUnpinned: false,
  };
}

export function reduceStickyScrollPin(
  state: StickyScrollState,
  metrics: ScrollMetrics | null,
  snapNow = true,
): StickyScrollTransitionResult {
  const maxTop = metrics ? getMaxScrollTop(metrics) : 0;
  const shouldSnap = Boolean(snapNow && metrics && Math.abs(metrics.scrollTop - maxTop) > 0.5);
  return {
    state: {
      pinned: true,
      scrollbarDragActive: false,
      programmaticLocateActive: false,
      showJumpToLatest: false,
      lastScrollTop: metrics ? (shouldSnap ? maxTop : metrics.scrollTop) : 0,
      lastMaxScrollTop: maxTop,
    },
    shouldSnap,
    targetScrollTop: maxTop,
    userUnpinned: false,
  };
}

export function reduceStickyScrollUnpin(
  state: StickyScrollState,
  metrics: ScrollMetrics | null,
  config: StickyScrollConfig,
  programmaticLocateActive = false,
): StickyScrollTransitionResult {
  const nextMetrics = metrics ?? { scrollTop: state.lastScrollTop, scrollHeight: 0, clientHeight: 0 };
  const maxTop = metrics ? getMaxScrollTop(metrics) : state.lastMaxScrollTop;
  return {
    state: {
      pinned: false,
      scrollbarDragActive: false,
      programmaticLocateActive,
      lastScrollTop: nextMetrics.scrollTop,
      lastMaxScrollTop: maxTop,
      showJumpToLatest: metrics ? shouldShowJumpToLatest(false, nextMetrics, config) : false,
    },
    shouldSnap: false,
    targetScrollTop: nextMetrics.scrollTop,
    userUnpinned: false,
  };
}

/**
 * Pure policy deciding how session lifecycle events affect sticky-scroll pin state:
 * - Explicit navigation/send/jump actions re-engage sticky-bottom.
 * - Background refreshes (e.g. window focus / online reconnect) NEVER force-pin.
 * - Locating an earlier turn explicitly unpins so live streaming never yanks away.
 */
export function reduceStickyScrollSessionBoundary(
  state: StickyScrollState,
  event: SessionScrollBoundaryEvent,
  metrics: ScrollMetrics | null,
  config: StickyScrollConfig,
): StickyScrollTransitionResult {
  switch (event) {
    case 'session_switch':
    case 'branch_switch':
      return reduceStickyScrollPin(state, metrics, true);
    case 'user_submit':
    case 'jump_to_bottom':
      return reduceStickyScrollPin(state, metrics, true);
    case 'locate_message':
      return reduceStickyScrollUnpin(state, metrics, config, true);
    case 'background_refresh':
      if (!metrics) {
        return {
          state,
          shouldSnap: false,
          targetScrollTop: state.lastScrollTop,
          userUnpinned: false,
        };
      }
      return reduceStickyScrollOnResize(state, metrics, config);
  }
}

/**
 * Computes a change signature across ALL execution steps (not just the last step),
 * ensuring concurrent parallel tool calls updating earlier indices trigger scroll reconciliation.
 */
export function computeStepsScrollSignature(
  steps: ReadonlyArray<{
    id?: string;
    status?: string;
    summary?: string;
    detailText?: string;
    narration?: string;
    sources?: ReadonlyArray<unknown>;
    plan?: { revision?: number; steps?: ReadonlyArray<{ status?: string }> } | null;
  }>,
): string {
  if (!steps.length) return '0';
  const parts: string[] = [String(steps.length)];
  for (let i = 0; i < steps.length; i += 1) {
    const s = steps[i];
    const planSig = s.plan
      ? `${s.plan.revision ?? 0}:${(s.plan.steps ?? []).map((ps) => ps.status ?? '').join(',')}`
      : '';
    parts.push(
      `${s.id ?? i}:${s.status ?? ''}:${s.summary?.length ?? 0}:${s.detailText?.length ?? 0}:${s.narration?.length ?? 0}:${s.sources?.length ?? 0}:${planSig}`,
    );
  }
  return parts.join('|');
}

/**
 * Resolves scroll action for `ActivityStageOverlay` across live vs replay modes.
 */
export function resolveTerminalScrollAction(params: {
  mode: 'live' | 'replay';
  isCollapsed: boolean;
  suppressed: boolean;
  activityId: string | null;
  prevReplayActivityId: string | null;
  activeLogId: string | null;
  replayLogManualLock: boolean;
}): TerminalScrollAction {
  if (params.isCollapsed || params.suppressed) {
    return { kind: 'none' };
  }
  if (params.mode === 'live') {
    return { kind: 'sticky_follow' };
  }
  if (params.activityId) {
    if (params.activityId !== params.prevReplayActivityId) {
      return { kind: 'scroll_top' };
    }
    return { kind: 'none' };
  }
  if (params.activeLogId && !params.replayLogManualLock) {
    return { kind: 'scroll_active_log', activeLogId: params.activeLogId };
  }
  return { kind: 'none' };
}

/**
 * Pure `block: 'nearest'` vertical scroll computation scoped strictly to a single scroll container
 * (never scrolls outer ancestor containers the way `Element.scrollIntoView` can).
 * Returns `null` when the target item is already fully visible inside the container viewport.
 */
export function computeNearestScrollTop(params: {
  containerScrollTop: number;
  containerClientHeight: number;
  containerScrollHeight: number;
  itemOffsetTop: number;
  itemHeight: number;
  paddingPx?: number;
}): number | null {
  const {
    containerScrollTop,
    containerClientHeight,
    containerScrollHeight,
    itemOffsetTop,
    itemHeight,
  } = params;
  const maxScrollTop = Math.max(0, containerScrollHeight - containerClientHeight);
  if (maxScrollTop <= 0 || containerClientHeight <= 0) return null;

  const paddingPx = Math.max(0, params.paddingPx ?? 6);
  const itemTop = itemOffsetTop;
  const itemBottom = itemOffsetTop + itemHeight;
  const viewTop = containerScrollTop;
  const viewBottom = containerScrollTop + containerClientHeight;

  if (itemTop < viewTop + paddingPx) {
    return Math.max(0, Math.min(maxScrollTop, itemTop - paddingPx));
  }
  if (itemBottom > viewBottom - paddingPx) {
    return Math.max(0, Math.min(maxScrollTop, itemBottom - containerClientHeight + paddingPx));
  }
  return null;
}

/**
 * Scrolls `child` into view inside `container` using `computeNearestScrollTop`
 * without ever mutating ancestor container scroll positions.
 */
export function scrollChildIntoContainerNearest(
  container: HTMLElement,
  child: HTMLElement,
  paddingPx = 6,
): boolean {
  const containerRect = container.getBoundingClientRect();
  const childRect = child.getBoundingClientRect();
  const itemOffsetTop = container.scrollTop + (childRect.top - containerRect.top);
  const nextTop = computeNearestScrollTop({
    containerScrollTop: container.scrollTop,
    containerClientHeight: container.clientHeight,
    containerScrollHeight: container.scrollHeight,
    itemOffsetTop,
    itemHeight: childRect.height,
    paddingPx,
  });
  if (nextTop === null || Math.abs(nextTop - container.scrollTop) <= 0.5) {
    return false;
  }
  container.scrollTop = nextTop;
  return true;
}

/**
 * Computes scroll target to center a descendant turn anchor inside `container`
 * without calling `scrollIntoView` (preventing ancestor container scrolling).
 */
export function computeCenteredScrollTop(params: {
  containerScrollTop: number;
  containerClientHeight: number;
  containerScrollHeight: number;
  itemOffsetTop: number;
  itemHeight: number;
}): number {
  const maxScrollTop = Math.max(0, params.containerScrollHeight - params.containerClientHeight);
  if (maxScrollTop <= 0) return 0;
  const centered =
    params.itemOffsetTop - Math.max(0, (params.containerClientHeight - params.itemHeight) / 2);
  return Math.max(0, Math.min(maxScrollTop, centered));
}

/**
 * Resolves which step in `ComposerCanvasDock` should be scrolled into view:
 * prefers the latest running step, then the latest non-pending step, else the last step.
 */
export function findActiveDockStepIndex(
  steps: ReadonlyArray<{ status?: string }>,
): number {
  if (!steps.length) return -1;
  for (let i = steps.length - 1; i >= 0; i -= 1) {
    if (steps[i]?.status === 'running') return i;
  }
  for (let i = steps.length - 1; i >= 0; i -= 1) {
    const st = steps[i]?.status;
    if (st === 'done' || st === 'error' || st === 'skipped') return i;
  }
  return steps.length - 1;
}

/**
 * Computes the minimum viewport height reserved for a newly submitted multi-turn exchange so
 * the user's new prompt lands cleanly near the top of the reading area (anchoring the latest
 * turn above the fold) while keeping
 * `minHeight + composerHeight + clearance === streamClientHeight - topInset` constant
 * (zero feedback loop when the composer resizes).
 */
export function computeActiveTurnMinHeightPx(
  streamClientHeight: number,
  composerHeight: number,
  composerClearancePx = COMPOSER_CLEARANCE_PX,
  topInsetPx = STREAM_TOP_INSET_PX,
): number {
  if (!Number.isFinite(streamClientHeight) || streamClientHeight <= 0) return 0;
  const safeComposer = Number.isFinite(composerHeight) && composerHeight > 0 ? composerHeight : 0;
  return Math.max(0, Math.round(streamClientHeight - safeComposer - composerClearancePx - topInsetPx));
}

export interface ConversationTurnGroup<T> {
  key: string;
  entries: Array<{ item: T; gIdx: number }>;
}

/**
 * Partitions grouped conversation items into stable per-turn groups (`[user, ...assistant_turn]`,
 * standalone `interrupted`, or orphan `assistant_turn`) so wrapping the latest submitted turn
 * with a viewport min-height never remounts earlier turns when a newer turn is sent.
 */
export function partitionConversationTurnGroups<
  T extends { kind: string; idx?: number; id?: string },
>(items: readonly T[]): ConversationTurnGroup<T>[] {
  const groups: ConversationTurnGroup<T>[] = [];
  for (let gIdx = 0; gIdx < items.length; gIdx += 1) {
    const item = items[gIdx];
    if (item.kind === 'user') {
      groups.push({
        key: `turn-u-${item.idx ?? gIdx}`,
        entries: [{ item, gIdx }],
      });
    } else if (item.kind === 'interrupted') {
      groups.push({
        key: `turn-i-${item.id ?? gIdx}`,
        entries: [{ item, gIdx }],
      });
    } else {
      const prev = groups[groups.length - 1];
      if (prev && prev.entries[0]?.item.kind === 'user') {
        prev.entries.push({ item, gIdx });
      } else {
        groups.push({
          key: `turn-a-${item.idx ?? gIdx}`,
          entries: [{ item, gIdx }],
        });
      }
    }
  }
  return groups;
}
