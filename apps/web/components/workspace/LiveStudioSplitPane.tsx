import React, { useEffect, useRef, useState } from 'react';
import { ArrowDown } from 'lucide-react';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';
import type { StudioLocale } from '@/plugins/registry';

export interface LiveStudioSplitPaneProps {
  /** Left slot (typically `LiveCodeStreamPane` with its own internal scroll viewport). */
  left: React.ReactNode;
  /** Right slot (live rendered preview content). */
  right: React.ReactNode;
  locale: StudioLocale;
  /**
   * Enable sticky bottom auto-follow and "N new items below" pill on the right preview pane.
   * Keep false for carousel/single-slide previews where the user navigates slides explicitly.
   */
  stickyRightScroll?: boolean;
  /** Monotonic item counter used when `stickyRightScroll` is enabled. */
  itemCount?: number;
  /** Optional custom label formatter for unseen items pill. */
  formatUnseenLabel?: (count: number, locale: StudioLocale) => string;
  dataTestId?: string;
}

/**
 * Domain-neutral `@container`-responsive split workspace (`CAP-05`).
 *
 * Stacks left/right panes vertically in narrow sidebars and switches to a balanced
 * two-column split at `@[720px]`. Designed to be mounted inside `LiveCanvasShell` with
 * `useStageScrollWrapper={false}` so only one scroll owner exists per pane.
 */
export function LiveStudioSplitPane({
  left,
  right,
  locale,
  stickyRightScroll = false,
  itemCount = 0,
  formatUnseenLabel,
  dataTestId = 'live-studio-split-pane',
}: LiveStudioSplitPaneProps) {
  const zh = locale === 'zh-CN';
  const rightScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: stickyRightScroll,
    initialPinned: true,
    bottomThresholdPx: 32,
  });

  const prevCountRef = useRef(itemCount);
  const [unseenCount, setUnseenCount] = useState(0);

  useEffect(() => {
    if (!stickyRightScroll) {
      setUnseenCount(0);
      prevCountRef.current = itemCount;
      return;
    }
    if (itemCount > prevCountRef.current) {
      if (rightScroll.pinned) {
        setUnseenCount(0);
      } else {
        setUnseenCount((n) => n + (itemCount - prevCountRef.current));
      }
    } else if (itemCount === 0) {
      setUnseenCount(0);
    }
    prevCountRef.current = itemCount;
  }, [itemCount, rightScroll.pinned, stickyRightScroll]);

  useEffect(() => {
    if (rightScroll.pinned && unseenCount > 0) {
      setUnseenCount(0);
    }
  }, [rightScroll.pinned, unseenCount]);

  const unseenText = formatUnseenLabel
    ? formatUnseenLabel(unseenCount, locale)
    : zh
      ? `下方新增 ${unseenCount} 个模块`
      : `${unseenCount} new item(s) below`;

  return (
    <div
      data-testid={dataTestId}
      className="@container grid min-h-0 min-w-0 flex-1 grid-cols-1 grid-rows-[minmax(180px,0.42fr)_minmax(0,0.58fr)] gap-2.5 p-2.5 @[720px]:grid-cols-[minmax(280px,0.44fr)_minmax(0,0.56fr)] @[720px]:grid-rows-1"
    >
      {left}
      <div className="relative flex h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-border/80 bg-muted/25">
        <div
          ref={stickyRightScroll ? rightScroll.scrollRef : undefined}
          className="min-h-0 flex-1 overflow-y-auto p-2.5 [scrollbar-gutter:stable]"
        >
          <div
            ref={stickyRightScroll ? rightScroll.contentRef : undefined}
            className="flex min-w-0 flex-col items-center"
          >
            {right}
          </div>
        </div>
        {stickyRightScroll && !rightScroll.pinned && unseenCount > 0 && (
          <button
            type="button"
            onClick={() => {
              rightScroll.pin(true);
              setUnseenCount(0);
            }}
            className="absolute right-3 bottom-3 inline-flex cursor-pointer items-center gap-1 rounded-full border border-emerald-500/40 bg-background/95 px-2.5 py-1 text-[10.5px] font-medium text-emerald-600 tabular-nums shadow-md backdrop-blur dark:text-emerald-400"
          >
            <ArrowDown className="size-3" />
            <span>{unseenText}</span>
          </button>
        )}
      </div>
    </div>
  );
}
