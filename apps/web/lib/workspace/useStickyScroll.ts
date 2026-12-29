'use client';

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import {
  TOUCH_MOVE_THRESHOLD_PX,
  createStickyScrollState,
  doesInnerScrollableConsume,
  getMaxScrollTop,
  hasScrollOverflow,
  isDownwardScrollKey,
  isEditableElementLike,
  isScrollbarPointerEvent,
  isUpwardScrollKey,
  normalizeStickyScrollConfig,
  readElementScrollMetrics,
  reduceStickyScrollOnKeyDown,
  reduceStickyScrollOnPointerRelease,
  reduceStickyScrollOnResize,
  reduceStickyScrollOnScroll,
  reduceStickyScrollOnScrollbarPointerDown,
  reduceStickyScrollOnTouchMove,
  reduceStickyScrollOnWheel,
  reduceStickyScrollPin,
  reduceStickyScrollUnpin,
  scrollChildIntoContainerNearest,
  type StickyScrollOptions,
  type StickyScrollState,
  type StickyScrollTransitionResult,
} from './stickyScroll';

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;

export interface UseStickyScrollOptions extends StickyScrollOptions {
  /** Enable sticky auto-follow & ResizeObserver snapping. Default: true. */
  enabled?: boolean;
  /** Optional callback invoked whenever user scroll intent unpins from bottom. */
  onUserUnpin?: () => void;
}

export interface UseStickyScrollResult<
  TScroll extends HTMLElement = HTMLDivElement,
  TContent extends HTMLElement = HTMLElement,
> {
  /** Callback ref to attach to the overflow scroll container. */
  scrollRef: (node: TScroll | null) => void;
  /** Callback ref to attach to the inner content wrapper observed by ResizeObserver. */
  contentRef: (node: TContent | null) => void;
  /** Stable ref mirror of the scroll container element for imperative reads (e.g. CSS custom properties). */
  scrollElRef: React.RefObject<TScroll | null>;
  /** Whether sticky-bottom follow is currently active. */
  pinned: boolean;
  /** Whether a floating jump-to-latest / scroll-to-bottom control should be shown. */
  showJumpToLatest: boolean;
  /** Synchronous read of current pinned state (safe inside layout effects & callbacks). */
  isPinned: () => boolean;
  /** Re-engage sticky-bottom and immediately snap scrollTop to the latest bottom. */
  scrollToBottom: () => void;
  /** Re-engage sticky-bottom (optionally snapping immediately if mounted). */
  pin: (snapNow?: boolean) => void;
  /** Immediately lock at the user's current reading position (disables auto-follow). */
  unpin: () => void;
  /** Unpin and programmatically scroll only this container to a specific offset (e.g. locate turn) without falsely re-pinning near bottom. */
  scrollToPosition: (top: number, behavior?: ScrollBehavior) => void;
  /** Re-evaluate current scroll geometry: snaps to bottom if pinned, updates jump pill if unpinned. */
  reconcile: () => void;
}

export function useStickyScroll<
  TScroll extends HTMLElement = HTMLDivElement,
  TContent extends HTMLElement = HTMLElement,
>(options: UseStickyScrollOptions = {}): UseStickyScrollResult<TScroll, TContent> {
  const {
    enabled = true,
    bottomThresholdPx,
    overflowThresholdPx,
    jumpButtonThresholdPx,
    initialPinned = true,
    onUserUnpin,
  } = options;

  const config = useMemo(
    () =>
      normalizeStickyScrollConfig({
        bottomThresholdPx,
        overflowThresholdPx,
        jumpButtonThresholdPx,
        initialPinned,
      }),
    [bottomThresholdPx, overflowThresholdPx, jumpButtonThresholdPx, initialPinned],
  );
  const configRef = useRef(config);
  configRef.current = config;

  const enabledRef = useRef(enabled);
  enabledRef.current = enabled;

  const onUserUnpinRef = useRef(onUserUnpin);
  onUserUnpinRef.current = onUserUnpin;

  const scrollElRef = useRef<TScroll | null>(null);
  const contentElRef = useRef<TContent | null>(null);
  const [scrollEl, setScrollEl] = useState<TScroll | null>(null);
  const [contentEl, setContentEl] = useState<TContent | null>(null);

  const stateRef = useRef<StickyScrollState>(createStickyScrollState({ initialPinned }));
  const [pinned, setPinned] = useState<boolean>(initialPinned);
  const [showJumpToLatest, setShowJumpToLatest] = useState<boolean>(false);

  const dragReleaseCleanupRef = useRef<(() => void) | null>(null);
  const touchStateRef = useRef<{ lastY: number; target: EventTarget | null } | null>(null);

  const detachDragReleaseListeners = useCallback(() => {
    if (dragReleaseCleanupRef.current) {
      dragReleaseCleanupRef.current();
      dragReleaseCleanupRef.current = null;
    }
  }, []);

  const commitTransition = useCallback(
    (result: StickyScrollTransitionResult, el: HTMLElement | null) => {
      let finalState = result.state;
      if (result.shouldSnap && el && enabledRef.current) {
        el.scrollTop = result.targetScrollTop;
        // Read back actual clamped / subpixel scrollTop & maxScrollTop so async scroll events stay aligned.
        const afterMetrics = readElementScrollMetrics(el);
        finalState = {
          ...finalState,
          lastScrollTop: afterMetrics.scrollTop,
          lastMaxScrollTop: getMaxScrollTop(afterMetrics),
        };
      }
      stateRef.current = finalState;
      setPinned((prev) => (prev === finalState.pinned ? prev : finalState.pinned));
      setShowJumpToLatest((prev) =>
        prev === finalState.showJumpToLatest ? prev : finalState.showJumpToLatest,
      );
      if (result.userUnpinned) {
        onUserUnpinRef.current?.();
      }
    },
    [],
  );

  const reconcile = useCallback(() => {
    const el = scrollElRef.current;
    if (!el || !enabledRef.current) return;
    const metrics = readElementScrollMetrics(el);
    const result = reduceStickyScrollOnResize(stateRef.current, metrics, configRef.current);
    commitTransition(result, el);
  }, [commitTransition]);

  const pin = useCallback(
    (snapNow = true) => {
      detachDragReleaseListeners();
      const el = scrollElRef.current;
      const metrics = el ? readElementScrollMetrics(el) : null;
      const result = reduceStickyScrollPin(stateRef.current, metrics, snapNow);
      commitTransition(result, el);
    },
    [commitTransition, detachDragReleaseListeners],
  );

  const scrollToBottom = useCallback(() => {
    pin(true);
  }, [pin]);

  const unpin = useCallback(() => {
    detachDragReleaseListeners();
    const el = scrollElRef.current;
    const metrics = el ? readElementScrollMetrics(el) : null;
    const result = reduceStickyScrollUnpin(stateRef.current, metrics, configRef.current, false);
    commitTransition(result, el);
  }, [commitTransition, detachDragReleaseListeners]);

  const scrollToPosition = useCallback(
    (top: number, behavior: ScrollBehavior = 'smooth') => {
      detachDragReleaseListeners();
      const el = scrollElRef.current;
      const metrics = el ? readElementScrollMetrics(el) : null;
      const result = reduceStickyScrollUnpin(stateRef.current, metrics, configRef.current, true);
      commitTransition(result, el);
      if (!el) return;
      const maxTop = getMaxScrollTop(readElementScrollMetrics(el));
      const clampedTop = Math.max(0, Math.min(maxTop, top));
      if (behavior === 'smooth' && typeof el.scrollTo === 'function') {
        el.scrollTo({ top: clampedTop, behavior: 'smooth' });
      } else {
        el.scrollTop = clampedTop;
        const after = readElementScrollMetrics(el);
        stateRef.current = {
          ...stateRef.current,
          lastScrollTop: after.scrollTop,
          lastMaxScrollTop: getMaxScrollTop(after),
        };
      }
    },
    [commitTransition, detachDragReleaseListeners],
  );

  const isPinned = useCallback(() => stateRef.current.pinned, []);

  const prevScrollElRef = useRef<TScroll | null>(null);
  const scrollRef = useCallback((node: TScroll | null) => {
    const prevNode = prevScrollElRef.current;
    prevScrollElRef.current = node;
    scrollElRef.current = node;
    if (node && node !== prevNode) {
      const metrics = readElementScrollMetrics(node);
      stateRef.current = {
        ...stateRef.current,
        lastScrollTop: metrics.scrollTop,
        lastMaxScrollTop: getMaxScrollTop(metrics),
        scrollbarDragActive: false,
        programmaticLocateActive: false,
      };
    }
    setScrollEl((prev) => (prev === node ? prev : node));
  }, []);

  const contentRef = useCallback((node: TContent | null) => {
    contentElRef.current = node;
    setContentEl((prev) => (prev === node ? prev : node));
  }, []);

  // Reconcile synchronously before paint when enabled or DOM nodes mount/remount
  useIsomorphicLayoutEffect(() => {
    if (!enabled) {
      detachDragReleaseListeners();
      if (stateRef.current.scrollbarDragActive) {
        stateRef.current = { ...stateRef.current, scrollbarDragActive: false };
      }
      setShowJumpToLatest(false);
      return;
    }
    if (!scrollEl) return;
    reconcile();
  }, [enabled, scrollEl, contentEl, reconcile, detachDragReleaseListeners]);

  // Attach passive scroll/gesture listeners and ResizeObserver on both scrollEl and contentEl
  useEffect(() => {
    if (!enabled || !scrollEl) return;

    const releaseScrollbarDrag = () => {
      detachDragReleaseListeners();
      if (!stateRef.current.scrollbarDragActive) return;
      const metrics = readElementScrollMetrics(scrollEl);
      const result = reduceStickyScrollOnPointerRelease(
        stateRef.current,
        metrics,
        configRef.current,
      );
      commitTransition(result, scrollEl);
    };

    const armScrollbarDragRelease = () => {
      if (dragReleaseCleanupRef.current) return;
      const onPointerMove = (ev: PointerEvent) => {
        if (ev.buttons === 0) {
          releaseScrollbarDrag();
        }
      };
      const onMouseMove = (ev: MouseEvent) => {
        if (ev.buttons === 0) {
          releaseScrollbarDrag();
        }
      };
      const onRelease = () => releaseScrollbarDrag();
      window.addEventListener('pointerup', onRelease, { passive: true });
      window.addEventListener('mouseup', onRelease, { passive: true });
      window.addEventListener('pointercancel', onRelease, { passive: true });
      window.addEventListener('blur', onRelease, { passive: true });
      window.addEventListener('pointermove', onPointerMove, { passive: true });
      window.addEventListener('mousemove', onMouseMove, { passive: true });
      scrollEl.addEventListener('scrollend', onRelease, { passive: true });
      dragReleaseCleanupRef.current = () => {
        window.removeEventListener('pointerup', onRelease);
        window.removeEventListener('mouseup', onRelease);
        window.removeEventListener('pointercancel', onRelease);
        window.removeEventListener('blur', onRelease);
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('mousemove', onMouseMove);
        scrollEl.removeEventListener('scrollend', onRelease);
      };
    };

    const onScroll = () => {
      const metrics = readElementScrollMetrics(scrollEl);
      const result = reduceStickyScrollOnScroll(stateRef.current, metrics, configRef.current);
      commitTransition(result, scrollEl);
    };

    const onWheel = (ev: WheelEvent) => {
      if (ev.deltaY === 0) return;
      detachDragReleaseListeners();
      const direction = ev.deltaY < 0 ? 'up' : 'down';
      const consumedByInner = doesInnerScrollableConsume(ev.target, scrollEl, direction);
      const metrics = readElementScrollMetrics(scrollEl);
      const result = reduceStickyScrollOnWheel(
        stateRef.current,
        metrics,
        ev.deltaY,
        consumedByInner,
        configRef.current,
      );
      commitTransition(result, scrollEl);
    };

    const onTouchStart = (ev: TouchEvent) => {
      detachDragReleaseListeners();
      const touch = ev.touches[0];
      if (!touch) return;
      touchStateRef.current = { lastY: touch.clientY, target: ev.target };
    };

    const onTouchMove = (ev: TouchEvent) => {
      const touch = ev.touches[0];
      const prev = touchStateRef.current;
      if (!touch || !prev) return;
      const deltaFingerY = touch.clientY - prev.lastY;
      // Do NOT advance lastY until accumulated finger displacement exceeds threshold,
      // otherwise slow continuous drags on 120Hz screens get silently dropped.
      if (Math.abs(deltaFingerY) <= TOUCH_MOVE_THRESHOLD_PX) return;
      touchStateRef.current = { lastY: touch.clientY, target: prev.target };
      const direction = deltaFingerY > 0 ? 'up' : 'down';
      const consumedByInner = doesInnerScrollableConsume(
        prev.target ?? ev.target,
        scrollEl,
        direction,
      );
      const metrics = readElementScrollMetrics(scrollEl);
      const result = reduceStickyScrollOnTouchMove(
        stateRef.current,
        metrics,
        deltaFingerY,
        consumedByInner,
        configRef.current,
      );
      commitTransition(result, scrollEl);
    };

    const onTouchEnd = () => {
      touchStateRef.current = null;
    };

    const onPointerDown = (ev: PointerEvent) => {
      if (ev.button === 1) {
        // Middle-click autoscroll
        const metrics = readElementScrollMetrics(scrollEl);
        if (!hasScrollOverflow(metrics, configRef.current.overflowThresholdPx)) return;
        stateRef.current = reduceStickyScrollOnScrollbarPointerDown(stateRef.current, true);
        armScrollbarDragRelease();
        return;
      }
      if (ev.button !== 0) return;
      const hit = isScrollbarPointerEvent(scrollEl, ev, configRef.current.overflowThresholdPx);
      if (!hit) return;
      stateRef.current = reduceStickyScrollOnScrollbarPointerDown(stateRef.current, true);
      armScrollbarDragRelease();
    };

    const handleScrollKeyEvent = (ev: KeyboardEvent, checkInner: boolean) => {
      if (ev.ctrlKey || ev.altKey) return;
      const isUp = isUpwardScrollKey(ev.key, ev.shiftKey, ev.metaKey);
      const isDown = isDownwardScrollKey(ev.key, ev.shiftKey, ev.metaKey);
      if (!isUp && !isDown) return;
      const targetEl = ev.target instanceof HTMLElement ? ev.target : null;
      const editable = isEditableElementLike(targetEl);
      if (editable) return;
      const direction = isUp ? 'up' : 'down';
      const consumedByInner = checkInner
        ? doesInnerScrollableConsume(ev.target, scrollEl, direction)
        : false;
      const metrics = readElementScrollMetrics(scrollEl);
      const result = reduceStickyScrollOnKeyDown(
        stateRef.current,
        metrics,
        ev.key,
        ev.shiftKey,
        editable,
        consumedByInner,
        configRef.current,
        ev.metaKey,
      );
      if (result.state !== stateRef.current) {
        detachDragReleaseListeners();
      }
      commitTransition(result, scrollEl);
    };

    const onKeyDown = (ev: KeyboardEvent) => {
      handleScrollKeyEvent(ev, true);
    };

    // Fallback when focus sits on document.body (e.g. user hovered chat without clicking)
    // and pressed PageUp / ArrowUp / Home / Cmd+ArrowUp.
    const onWindowKeyDown = (ev: KeyboardEvent) => {
      if (ev.target !== document.body && ev.target !== document.documentElement) return;
      if (typeof scrollEl.matches === 'function' && !scrollEl.matches(':hover')) return;
      handleScrollKeyEvent(ev, false);
    };

    scrollEl.addEventListener('scroll', onScroll, { passive: true });
    scrollEl.addEventListener('wheel', onWheel, { passive: true });
    scrollEl.addEventListener('touchstart', onTouchStart, { passive: true });
    scrollEl.addEventListener('touchmove', onTouchMove, { passive: true });
    scrollEl.addEventListener('touchend', onTouchEnd, { passive: true });
    scrollEl.addEventListener('touchcancel', onTouchEnd, { passive: true });
    scrollEl.addEventListener('pointerdown', onPointerDown, { passive: true });
    scrollEl.addEventListener('keydown', onKeyDown);
    window.addEventListener('keydown', onWindowKeyDown);

    const rafId = window.requestAnimationFrame(() => reconcile());

    let observer: ResizeObserver | null = null;
    if (typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(() => reconcile());
      observer.observe(scrollEl);
      if (contentEl) {
        observer.observe(contentEl);
      }
    }

    return () => {
      window.cancelAnimationFrame(rafId);
      observer?.disconnect();
      detachDragReleaseListeners();
      touchStateRef.current = null;
      scrollEl.removeEventListener('scroll', onScroll);
      scrollEl.removeEventListener('wheel', onWheel);
      scrollEl.removeEventListener('touchstart', onTouchStart);
      scrollEl.removeEventListener('touchmove', onTouchMove);
      scrollEl.removeEventListener('touchend', onTouchEnd);
      scrollEl.removeEventListener('touchcancel', onTouchEnd);
      scrollEl.removeEventListener('pointerdown', onPointerDown);
      scrollEl.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keydown', onWindowKeyDown);
    };
  }, [enabled, scrollEl, contentEl, commitTransition, reconcile, detachDragReleaseListeners]);

  return {
    scrollRef,
    contentRef,
    scrollElRef,
    pinned,
    showJumpToLatest,
    isPinned,
    scrollToBottom,
    pin,
    unpin,
    scrollToPosition,
    reconcile,
  };
}

/**
 * Reusable active-item auto-scroll hook for secondary scrollable lists (timeline drawer,
 * composer steps drawer, replay chapters). Uses a callback ref so conditionally mounted lists
 * always attach manual-scroll listeners and scroll the active item into view on mount.
 */
export function useActiveItemAutoScroll<TContainer extends HTMLElement = HTMLDivElement>(options: {
  open: boolean;
  activeKey: string | null;
  activeSelector: string;
  paddingPx?: number;
}) {
  const { open, activeKey, activeSelector, paddingPx = 6 } = options;
  const [containerEl, setContainerEl] = useState<TContainer | null>(null);
  const manualLockedRef = useRef(false);
  const prevOpenRef = useRef(false);
  const touchStartYRef = useRef<number | null>(null);

  const containerRef = useCallback((node: TContainer | null) => {
    setContainerEl((prev) => (prev === node ? prev : node));
  }, []);

  // Attach manual-scroll intent listeners whenever open AND container is mounted
  useEffect(() => {
    if (!open || !containerEl) return;

    const lockIfOverflow = () => {
      if (!hasScrollOverflow(readElementScrollMetrics(containerEl))) return;
      manualLockedRef.current = true;
    };
    const onTouchStart = (ev: TouchEvent) => {
      const touch = ev.touches[0];
      touchStartYRef.current = touch ? touch.clientY : null;
    };
    const onTouchMove = (ev: TouchEvent) => {
      const touch = ev.touches[0];
      if (!touch || touchStartYRef.current === null) return;
      if (Math.abs(touch.clientY - touchStartYRef.current) <= TOUCH_MOVE_THRESHOLD_PX) return;
      touchStartYRef.current = touch.clientY;
      lockIfOverflow();
    };
    const onTouchEnd = () => {
      touchStartYRef.current = null;
    };
    const onPointerDown = (ev: PointerEvent) => {
      if (ev.button === 1 || (ev.button === 0 && isScrollbarPointerEvent(containerEl, ev))) {
        lockIfOverflow();
      }
    };
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.ctrlKey || ev.altKey) return;
      const targetEl = ev.target instanceof HTMLElement ? ev.target : null;
      if (isEditableElementLike(targetEl)) return;
      if (
        isUpwardScrollKey(ev.key, ev.shiftKey, ev.metaKey) ||
        isDownwardScrollKey(ev.key, ev.shiftKey, ev.metaKey)
      ) {
        lockIfOverflow();
      }
    };

    containerEl.addEventListener('wheel', lockIfOverflow, { passive: true });
    containerEl.addEventListener('touchstart', onTouchStart, { passive: true });
    containerEl.addEventListener('touchmove', onTouchMove, { passive: true });
    containerEl.addEventListener('touchend', onTouchEnd, { passive: true });
    containerEl.addEventListener('touchcancel', onTouchEnd, { passive: true });
    containerEl.addEventListener('pointerdown', onPointerDown, { passive: true });
    containerEl.addEventListener('keydown', onKeyDown);

    return () => {
      touchStartYRef.current = null;
      containerEl.removeEventListener('wheel', lockIfOverflow);
      containerEl.removeEventListener('touchstart', onTouchStart);
      containerEl.removeEventListener('touchmove', onTouchMove);
      containerEl.removeEventListener('touchend', onTouchEnd);
      containerEl.removeEventListener('touchcancel', onTouchEnd);
      containerEl.removeEventListener('pointerdown', onPointerDown);
      containerEl.removeEventListener('keydown', onKeyDown);
    };
  }, [open, containerEl]);

  // Reset manual lock synchronously on open and scroll active item into view unless user manually scrolled
  useIsomorphicLayoutEffect(() => {
    if (open && !prevOpenRef.current) {
      manualLockedRef.current = false;
    }
    prevOpenRef.current = open;
    if (!open || !containerEl || !activeKey || manualLockedRef.current) return;
    const activeEl = containerEl.querySelector<HTMLElement>(activeSelector);
    if (!activeEl) return;
    scrollChildIntoContainerNearest(containerEl, activeEl, paddingPx);
  }, [open, containerEl, activeKey, activeSelector, paddingPx]);

  return containerRef;
}
