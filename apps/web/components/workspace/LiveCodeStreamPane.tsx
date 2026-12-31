import React from 'react';
import { Code2, FileJson2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { LiveJsonlSourceView } from '@/lib/workspace/liveJsonlView';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';
import type { StudioLocale } from '@/plugins/registry';

export type LiveCodeViewTab = 'jsonl' | 'secondary';

export interface LiveCodeStreamPaneProps {
  jsonlSource: LiveJsonlSourceView;
  locale: StudioLocale;
  isStreaming: boolean;
  /** Currently active view tab (`jsonl` or optional `secondary` compiled output). */
  activeTab: LiveCodeViewTab;
  onTabChange: (next: LiveCodeViewTab) => void;
  /** Optional secondary compiled source text (e.g. compiled HTML or standalone SVG). */
  secondarySource?: string;
  secondaryTabLabel?: string;
  jsonlTabLabel?: string;
  /** Right-side monospace status indicator (e.g. line count, byte count, or dimensions). */
  jsonlStatusLabel?: string;
  secondaryStatusLabel?: string;
  emptyJsonlMessage?: string;
  emptySecondaryMessage?: string;
  /** Optional compact status/budget strip rendered inside the toolbar header. */
  headerExtra?: React.ReactNode;
  dataTestId?: string;
}

function resolveOpBadgeTone(op: string | null): string {
  switch (op) {
    case 'begin':
    case 'meta':
      return 'bg-muted text-foreground/85';
    case 'commit':
      return 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-400';
    case 'replace':
    case 'move':
    case 'remove':
      return 'bg-amber-500/12 text-amber-700 dark:text-amber-400';
    default:
      return 'bg-muted/80 text-muted-foreground';
  }
}

/**
 * Domain-neutral sticky-scroll live stream code pane (`CAP-05`).
 *
 * Displays structured JSONL operation lines (with line numbers, op/type tags, and live
 * partial-line streaming indicator) alongside an optional secondary compiled source tab.
 * Owns its own scroll viewport so it never collides with `LiveCanvasShell` stage scroll.
 */
export function LiveCodeStreamPane({
  jsonlSource,
  locale,
  isStreaming,
  activeTab,
  onTabChange,
  secondarySource,
  secondaryTabLabel,
  jsonlTabLabel,
  jsonlStatusLabel,
  secondaryStatusLabel,
  emptyJsonlMessage,
  emptySecondaryMessage,
  headerExtra,
  dataTestId = 'live-code-stream-pane',
}: LiveCodeStreamPaneProps) {
  const zh = locale === 'zh-CN';
  const hasSecondary = secondarySource !== undefined;
  const effectiveTab: LiveCodeViewTab = hasSecondary ? activeTab : 'jsonl';

  const codeScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: true,
    initialPinned: true,
    bottomThresholdPx: 28,
  });

  const resolvedJsonlLabel = jsonlTabLabel || (zh ? 'JSONL 实时流' : 'JSONL Stream');
  const resolvedSecondaryLabel = secondaryTabLabel || (zh ? '编译源码' : 'Compiled');
  const resolvedStatus =
    effectiveTab === 'jsonl'
      ? jsonlStatusLabel ??
        (zh ? `${jsonlSource.totalLines} 行操作` : `${jsonlSource.totalLines} op line(s)`)
      : secondaryStatusLabel ?? '';

  return (
    <div
      data-testid={dataTestId}
      className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-border/80 bg-background/95"
    >
      <div className="shrink-0 space-y-2 border-b border-border/70 bg-card/80 px-2.5 py-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          {hasSecondary ? (
            <div className="inline-flex min-w-0 rounded-lg border border-border/70 bg-muted/40 p-0.5 text-[10.5px]">
              <button
                type="button"
                onClick={() => onTabChange('jsonl')}
                className={cn(
                  'inline-flex cursor-pointer items-center gap-1 rounded-md px-2 py-0.5 font-medium transition-colors',
                  effectiveTab === 'jsonl'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <FileJson2 className="size-3" />
                <span>{resolvedJsonlLabel}</span>
              </button>
              <button
                type="button"
                onClick={() => onTabChange('secondary')}
                className={cn(
                  'inline-flex cursor-pointer items-center gap-1 rounded-md px-2 py-0.5 font-medium transition-colors',
                  effectiveTab === 'secondary'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Code2 className="size-3" />
                <span>{resolvedSecondaryLabel}</span>
              </button>
            </div>
          ) : (
            <div className="inline-flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground">
              <FileJson2 className="size-3.5" />
              <span>{resolvedJsonlLabel}</span>
            </div>
          )}

          {resolvedStatus && (
            <span className="shrink-0 font-mono text-[10px] text-muted-foreground tabular-nums">
              {resolvedStatus}
            </span>
          )}
        </div>

        {headerExtra}
      </div>

      <div
        ref={codeScroll.scrollRef}
        className="min-h-0 flex-1 overflow-auto p-2.5 font-mono text-[11px] leading-[1.6] text-foreground [scrollbar-gutter:stable]"
      >
        <div ref={codeScroll.contentRef} className="min-w-0">
          {effectiveTab === 'jsonl' ? (
            jsonlSource.lines.length === 0 ? (
              <div className="py-6 text-center text-[11px] text-muted-foreground">
                {emptyJsonlMessage || (zh ? '等待结构化 JSONL 流输出…' : 'Waiting for structured JSONL stream…')}
              </div>
            ) : (
              <div className="space-y-1">
                {jsonlSource.lines.map((entry) => (
                  <div
                    key={`${entry.lineNumber}-${entry.isPartial ? 'partial' : 'done'}`}
                    className={cn(
                      'flex min-w-0 items-start gap-2 rounded-md px-1.5 py-0.5',
                      entry.isPartial && 'bg-emerald-500/8 ring-1 ring-emerald-500/25',
                    )}
                  >
                    <span className="w-6 shrink-0 text-right text-[10px] text-muted-foreground/65 tabular-nums select-none">
                      {entry.lineNumber}
                    </span>
                    <div className="min-w-0 flex-1 break-all">
                      {entry.op && (
                        <span
                          className={cn(
                            'mr-1.5 inline-block rounded px-1 py-[0.5px] text-[9.5px] font-semibold',
                            resolveOpBadgeTone(entry.op),
                          )}
                        >
                          {entry.op}
                          {entry.entityType ? `:${entry.entityType}` : ''}
                        </span>
                      )}
                      <span className="text-[10.5px] text-foreground/90">{entry.text}</span>
                      {entry.isPartial && isStreaming && (
                        <span className="ml-0.5 inline-block h-3 w-1.5 animate-pulse bg-emerald-500 align-middle" />
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )
          ) : (
            <pre className="whitespace-pre-wrap break-all text-[10.5px] leading-relaxed text-foreground/90">
              {secondarySource ||
                emptySecondaryMessage ||
                (zh ? '// 暂无编译输出' : '// No compiled output yet')}
              {isStreaming && (
                <span className="ml-0.5 inline-block h-3 w-1.5 animate-pulse bg-emerald-500 align-middle" />
              )}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
