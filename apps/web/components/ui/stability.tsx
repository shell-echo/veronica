import React from 'react';
import { cn } from '@/lib/utils';

export interface ScrollViewportProps extends React.HTMLAttributes<HTMLDivElement> {
  /**
   * Use `scrollbar-gutter: stable both-edges` so centered content (such as a chat stream aligned
   * with a floating composer) never shifts horizontally when vertical overflow toggles.
   */
  symmetric?: boolean;
}

/**
 * Structural scroll host primitive that reserves scrollbar gutter space and blocks accidental
 * horizontal scrollbars (`min-h-0 flex-1 overflow-y-auto overflow-x-hidden`).
 */
export const ScrollViewport = React.forwardRef<HTMLDivElement, ScrollViewportProps>(
  function ScrollViewport({ symmetric = false, className, ...props }, ref) {
    return (
      <div
        ref={ref}
        className={cn(
          symmetric ? 'app-scroll-viewport-symmetric' : 'app-scroll-viewport',
          'min-h-0 flex-1 overflow-y-auto overflow-x-hidden',
          className,
        )}
        {...props}
      />
    );
  },
);

/**
 * Unified inner page canvas rail (`max-w-6xl`, consistent responsive padding and `min-w-0`
 * flex containment) preventing cross-view horizontal and vertical header jumps.
 */
export function PageCanvas({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        'mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6',
        className,
      )}
      {...props}
    />
  );
}

export interface CardGridProps extends React.HTMLAttributes<HTMLDivElement> {
  /** Maximum desktop column count using explicit `minmax(0,1fr)` tracks so long tokens never blow out cards. */
  cols?: 2 | 3;
}

/**
 * Responsive card grid enforcing `minmax(0,1fr)` tracks at every breakpoint so monospace IDs,
 * badges, and long strings truncate cleanly inside cards without horizontal overflow.
 */
export function CardGrid({ cols = 2, className, ...props }: CardGridProps) {
  return (
    <div
      className={cn(
        'grid grid-cols-[minmax(0,1fr)] gap-3',
        cols === 3
          ? 'sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]'
          : 'md:grid-cols-[repeat(2,minmax(0,1fr))]',
        className,
      )}
      {...props}
    />
  );
}

/**
 * Tabular-numerals inline wrapper for dynamic counters, countdown timers, token meters, and KPIs
 * so digit updates never cause horizontal text jitter.
 */
export function MetricValue({
  className,
  ...props
}: React.HTMLAttributes<HTMLSpanElement>) {
  return <span className={cn('tabular-nums', className)} {...props} />;
}
