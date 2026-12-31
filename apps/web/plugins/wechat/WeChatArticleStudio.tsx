import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Check,
  ChevronDown,
  ChevronUp,
  Code2,
  Copy,
  Download,
  Eye,
  FileCode2,
  Loader2,
  Monitor,
  PencilLine,
  RefreshCw,
  Smartphone,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  LiveCanvasEmptyState,
  LiveCanvasShell,
} from '@/components/workspace/LiveCanvasShell';
import { LiveStudioSplitPane } from '@/components/workspace/LiveStudioSplitPane';
import {
  useScopedResetState,
  useScopedTransientFeedback,
} from '@/components/workspace/useStudioTransientState';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import {
  copyDualMimeHtmlToClipboard,
  copyPlainTextToClipboard,
  sanitizeDownloadSlug,
  triggerTextFileDownload,
} from '@/lib/workspace/htmlCompileUtils';
import type { StudioPluginHost } from '@/lib/workspace/studioPluginHost';
import type { StudioLocale } from '@/plugins/registry';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import {
  WECHAT_THEMES,
  WECHAT_THEME_IDS,
  computeChartBarMetrics,
  type ExpandDrawerBlock,
  type FlipCardBlock,
  type QuizCardBlock,
  type SvgChartBlock,
  type WeChatArticleAst,
  type WeChatBlock,
  type WeChatThemeId,
  type WeChatThemePalette,
} from './articleSchema';
import {
  compileWeChatArticle,
  resolveStaticFlipBadge,
  resolveStaticPreservedHint,
} from './compiler';
import {
  WECHAT_VIEWPORT_WIDTHS,
  buildWeChatBudgetMeter,
  extractActiveWeChatJsonlSource,
  resolveWeChatArticleDisplayPalette,
  type WeChatPreviewTabMode,
  type WeChatSourceViewKind,
  type WeChatViewportMode,
} from './previewChromeModel';
import {
  buildWeChatReconcileCommitPromptResult,
  computeWeChatArticleScopeKey,
  reduceWeChatSnapshots,
} from './reducer';
export { computeWeChatArticleScopeKey };
import { validateWeChatCompilation, validateWeChatExportPayload } from './validator';
import {
  WeChatBlockEnterMotion,
  WeChatLiveCodePane,
  WeChatMobileArticleFrame,
  WeChatPcArticleFrame,
} from './WeChatArticleChrome';
import { WeChatSmilPreview } from './WeChatSmilPreview';

type PreviewTabMode = WeChatPreviewTabMode;

function FlipCardReactView({
  block,
  palette,
  resetTrigger = '',
}: {
  block: FlipCardBlock;
  palette: WeChatThemePalette;
  resetTrigger?: string;
}) {
  // Matches WeChat SMIL one-way reveal semantics; explicit sibling reset lets authors re-inspect cover
  const [revealed, setRevealed] = useState(false);
  const prevResetRef = useRef(resetTrigger);
  useEffect(() => {
    if (resetTrigger && prevResetRef.current && prevResetRef.current !== resetTrigger) {
      setRevealed(false);
    }
    prevResetRef.current = resetTrigger;
  }, [resetTrigger]);
  return (
    <div className="my-4">
      {!revealed ? (
        <button
          type="button"
          onClick={() => setRevealed(true)}
          style={{ backgroundColor: palette.heroBg, borderColor: palette.accent }}
          className="group relative block w-full cursor-pointer overflow-hidden rounded-2xl border p-5 text-center transition-colors duration-200"
        >
          <div className="space-y-2.5">
            <span
              style={{ backgroundColor: palette.accent, color: '#ffffff' }}
              className="inline-block rounded-full px-3 py-0.5 text-[11px] font-semibold"
            >
              {block.frontBadge || '点击翻卡'}
            </span>
            <div style={{ color: palette.heroInk }} className="text-lg font-bold leading-snug">
              {block.frontTitle}
            </div>
            <div style={{ color: palette.heroMuted }} className="text-xs">
              {block.frontHint || '轻触卡片揭晓答案 →'}
            </div>
          </div>
        </button>
      ) : (
        <div
          style={{ backgroundColor: palette.surfaceAltBg, borderColor: palette.border }}
          className="space-y-2 overflow-hidden rounded-2xl border p-5 text-left"
        >
          <div className="flex items-center justify-between gap-2">
            <span
              style={{ backgroundColor: palette.accent, color: '#ffffff' }}
              className="inline-block rounded-full px-2.5 py-0.5 text-[10.5px] font-semibold"
            >
              {block.backBadge || '揭晓'}
            </span>
            <button
              type="button"
              onClick={() => setRevealed(false)}
              style={{ color: palette.inkMuted }}
              className="cursor-pointer text-[10.5px] underline-offset-2 hover:underline"
            >
              重置封面（仅预览）
            </button>
          </div>
          <div style={{ color: palette.inkPrimary }} className="text-base font-bold leading-snug">
            {block.backTitle}
          </div>
          <p style={{ color: palette.inkSecondary }} className="whitespace-pre-wrap text-[13.5px] leading-relaxed">
            {block.backBody}
          </p>
        </div>
      )}
    </div>
  );
}

function ExpandDrawerReactView({
  block,
  palette,
  resetTrigger = '',
}: {
  block: ExpandDrawerBlock;
  palette: WeChatThemePalette;
  resetTrigger?: string;
}) {
  // Matches WeChat SMIL one-way curtain reveal; explicit reset link lets authors re-test folded cover
  const [revealed, setRevealed] = useState(false);
  const prevResetRef = useRef(resetTrigger);
  useEffect(() => {
    if (resetTrigger && prevResetRef.current && prevResetRef.current !== resetTrigger) {
      setRevealed(false);
    }
    prevResetRef.current = resetTrigger;
  }, [resetTrigger]);
  return (
    <div
      style={{
        backgroundColor: palette.surfaceBg,
        borderColor: revealed ? palette.border : palette.accent,
      }}
      className="my-4 overflow-hidden rounded-2xl border transition-colors"
    >
      {!revealed ? (
        <button
          type="button"
          onClick={() => setRevealed(true)}
          style={{ backgroundColor: palette.surfaceAltBg }}
          className="flex w-full cursor-pointer items-center justify-between gap-3 px-4 py-5 text-left"
        >
          <div className="min-w-0">
            <div style={{ color: palette.inkPrimary }} className="text-sm font-bold leading-snug">
              {block.prompt}
            </div>
            <div style={{ color: palette.accent }} className="mt-1 text-[11px] font-medium">
              {block.hint || '点击展开深度解析 ↓'}
            </div>
          </div>
          <ChevronDown style={{ color: palette.accent }} className="size-4 shrink-0" />
        </button>
      ) : (
        <div className="space-y-2 px-4 py-4">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <div style={{ color: palette.inkPrimary }} className="text-sm font-bold leading-snug">
                {block.expandedTitle || block.prompt}
              </div>
              <div style={{ color: palette.accent }} className="mt-0.5 text-[11px] font-semibold">
                已展开详情
              </div>
            </div>
            <button
              type="button"
              onClick={() => setRevealed(false)}
              style={{ color: palette.inkMuted }}
              className="inline-flex shrink-0 cursor-pointer items-center gap-0.5 text-[10.5px] underline-offset-2 hover:underline"
            >
              <ChevronUp className="size-3" />
              <span>重置预览</span>
            </button>
          </div>
          <p style={{ color: palette.inkSecondary }} className="whitespace-pre-wrap text-[13.5px] leading-relaxed">
            {block.expandedBody}
          </p>
        </div>
      )}
    </div>
  );
}

function QuizCardReactView({
  block,
  palette,
  resetTrigger = '',
}: {
  block: QuizCardBlock;
  palette: WeChatThemePalette;
  resetTrigger?: string;
}) {
  // Matches WeChat SMIL independent per-option reveal semantics + immediate explicit explanation
  const [revealedSet, setRevealedSet] = useState<ReadonlySet<number>>(() => new Set());
  const prevResetRef = useRef(resetTrigger);
  useEffect(() => {
    if (resetTrigger && prevResetRef.current && prevResetRef.current !== resetTrigger) {
      setRevealedSet(new Set());
    }
    prevResetRef.current = resetTrigger;
  }, [resetTrigger]);
  const revealOption = (idx: number) => {
    setRevealedSet((prev) => {
      if (prev.has(idx)) return prev;
      const next = new Set(prev);
      next.add(idx);
      return next;
    });
  };
  return (
    <div
      style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
      className="my-4 space-y-2.5 rounded-2xl border p-4"
    >
      <div className="flex items-start justify-between gap-2">
        <div style={{ color: palette.inkPrimary }} className="text-[14.5px] font-bold leading-snug">
          互动小测 · {block.question}
        </div>
        {revealedSet.size > 0 && (
          <button
            type="button"
            onClick={() => setRevealedSet(new Set())}
            style={{ color: palette.inkMuted }}
            className="shrink-0 cursor-pointer text-[10.5px] underline-offset-2 hover:underline"
          >
            重置预览
          </button>
        )}
      </div>
      <div className="space-y-2">
        {block.options.map((opt, idx) => {
          const prefix = String.fromCharCode(65 + idx);
          const isRevealed = revealedSet.has(idx);
          return (
            <div key={idx}>
              {!isRevealed ? (
                <button
                  type="button"
                  onClick={() => revealOption(idx)}
                  style={{ backgroundColor: palette.pageBg, borderColor: palette.border }}
                  className="flex w-full cursor-pointer items-center justify-between gap-2 rounded-xl border px-3 py-2.5 text-left transition-colors"
                >
                  <span style={{ color: palette.inkPrimary }} className="text-[13.5px] font-semibold">
                    {prefix}. {opt.label}
                  </span>
                  <span style={{ color: palette.inkMuted }} className="shrink-0 text-[11px]">
                    点选
                  </span>
                </button>
              ) : (
                <div
                  style={{
                    backgroundColor: opt.isCorrect ? palette.accentSoft : 'rgba(217, 119, 6, 0.14)',
                    borderColor: opt.isCorrect ? palette.accent : '#d97706',
                  }}
                  className="rounded-xl border px-3 py-2.5 text-left"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      style={{ color: opt.isCorrect ? palette.accentInk : '#92400e' }}
                      className="text-[13.5px] font-bold"
                    >
                      {prefix}. {opt.label}
                      {opt.isCorrect ? ' · 正确' : ''}
                    </span>
                  </div>
                  <p style={{ color: palette.inkSecondary }} className="mt-1 text-xs leading-relaxed">
                    {opt.feedback}
                  </p>
                </div>
              )}
            </div>
          );
        })}
      </div>
      {block.explanation && (
        <div
          style={{ borderColor: palette.border, color: palette.inkSecondary }}
          className="border-t border-dashed pt-2.5 text-xs leading-relaxed"
        >
          <span style={{ color: palette.accent }} className="font-semibold">
            总解析：
          </span>
          {block.explanation}
        </div>
      )}
    </div>
  );
}

function SvgChartReactView({
  block,
  palette,
}: {
  block: SvgChartBlock;
  palette: WeChatThemePalette;
}) {
  const metrics = computeChartBarMetrics(block);
  return (
    <div
      style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
      className="my-4 space-y-3 rounded-2xl border p-4"
    >
      {block.title && (
        <div style={{ color: palette.inkPrimary }} className="text-sm font-bold">
          {block.title}
        </div>
      )}
      <div className="space-y-2.5">
        {metrics.map((item, idx) => {
          const barColor = item.highlight ? palette.accent : palette.accentAlt;
          return (
            <div key={idx} className="space-y-1">
              <div className="flex items-center justify-between gap-2 text-xs">
                <span style={{ color: palette.inkPrimary }} className="min-w-0 font-medium">
                  {item.label}
                </span>
                <span style={{ color: palette.inkPrimary }} className="shrink-0 font-mono font-bold tabular-nums">
                  {item.formattedValue}
                </span>
              </div>
              <div
                style={{ backgroundColor: palette.border }}
                className="h-2.5 w-full overflow-hidden rounded-full"
              >
                {item.ratio > 0 && (
                  <div
                    style={{ width: `${item.displayPercent}%`, backgroundColor: barColor }}
                    className="h-full rounded-full transition-[width] duration-500"
                  />
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

const WeChatReactBlock = React.memo(function WeChatReactBlock({
  block,
  palette,
  forceStatic,
  resetTrigger = '',
}: {
  block: WeChatBlock;
  palette: WeChatThemePalette;
  forceStatic: boolean;
  resetTrigger?: string;
}) {
  const wrapClass = '';

  switch (block.type) {
    case 'hero':
      return (
        <div
          style={{ backgroundColor: palette.heroBg }}
          className={cn('mb-5 overflow-hidden rounded-2xl', wrapClass)}
        >
          <div className="flex items-center justify-between px-5 pt-4 pb-1">
            <span
              style={{ backgroundColor: palette.heroAccent }}
              className="h-1 w-24 rounded-full"
            />
            <span className="flex items-center gap-1.5">
              <span style={{ backgroundColor: palette.heroMuted }} className="size-1.5 rounded-full opacity-50" />
              <span style={{ backgroundColor: palette.heroAccent }} className="size-2.5 rounded-full" />
            </span>
          </div>
          <div className="space-y-2.5 px-5 pt-2 pb-5">
            {(block.kicker || block.badge) && (
              <div className="flex flex-wrap items-center gap-2 text-[11px] tracking-wider">
                {block.kicker && <span style={{ color: palette.heroMuted }}>{block.kicker}</span>}
                {block.badge && (
                  <span
                    style={{ backgroundColor: palette.accent, color: '#ffffff' }}
                    className="rounded-full px-2 py-0.5 text-[10px] font-semibold"
                  >
                    {block.badge}
                  </span>
                )}
              </div>
            )}
            <h1 style={{ color: palette.heroInk }} className="text-[22px] font-bold leading-snug">
              {block.headline}
            </h1>
            {block.subtitle && (
              <p style={{ color: palette.heroMuted }} className="text-[13.5px] leading-relaxed">
                {block.subtitle}
              </p>
            )}
          </div>
          <div style={{ backgroundImage: palette.accentBarGradient }} className="h-1 w-full" />
        </div>
      );

    case 'heading':
      return block.level === 2 ? (
        <div
          style={{ borderColor: palette.accent }}
          className={cn('mt-5 mb-2.5 border-l-[3px] pl-2.5', wrapClass)}
        >
          <h3 style={{ color: palette.inkPrimary }} className="text-base font-bold leading-snug">
            {block.number ? `${block.number} ` : ''}
            {block.text}
          </h3>
          {block.subtitle && (
            <p style={{ color: palette.inkMuted }} className="mt-0.5 text-xs">
              {block.subtitle}
            </p>
          )}
        </div>
      ) : (
        <div className={cn('mt-7 mb-3', wrapClass)}>
          {block.number && (
            <div style={{ color: palette.accent }} className="mb-1 text-[11px] font-bold tracking-widest">
              {block.number}
            </div>
          )}
          <h2 style={{ color: palette.inkPrimary }} className="text-[19px] font-bold leading-snug">
            {block.text}
          </h2>
          {block.subtitle && (
            <p style={{ color: palette.inkMuted }} className="mt-1 text-xs leading-relaxed">
              {block.subtitle}
            </p>
          )}
          <div style={{ backgroundColor: palette.accent }} className="mt-2 h-[3px] w-10 rounded-full" />
        </div>
      );

    case 'paragraph':
      return (
        <p
          style={{
            color: block.lead ? palette.inkPrimary : palette.inkSecondary,
            textAlign: block.align ?? 'left',
          }}
          className={cn(
            'mb-4 whitespace-pre-wrap leading-[1.78] tracking-[0.015em]',
            block.lead ? 'text-[17px] font-medium' : 'text-[16px]',
            wrapClass,
          )}
        >
          {block.text}
        </p>
      );

    case 'callout': {
      const borderColor =
        block.tone === 'warning' ? '#d97706' : block.tone === 'tip' ? palette.accentAlt : palette.accent;
      return (
        <div
          style={{
            borderColor,
            backgroundColor: block.tone === 'quote' ? palette.surfaceBg : palette.surfaceAltBg,
          }}
          className={cn('my-4 rounded-xl border-l-4 px-4 py-3.5', wrapClass)}
        >
          {block.title && (
            <div style={{ color: palette.inkPrimary }} className="mb-1 text-[13.5px] font-bold">
              {block.title}
            </div>
          )}
          <p style={{ color: palette.inkSecondary }} className="whitespace-pre-wrap text-[13.5px] leading-relaxed">
            {block.body}
          </p>
        </div>
      );
    }

    case 'stat_grid':
      return (
        <div
          className={cn(
            'my-4 grid gap-2.5',
            block.items.length === 1 ? 'grid-cols-1' : block.items.length === 2 ? 'grid-cols-2' : 'grid-cols-3',
            wrapClass,
          )}
        >
          {block.items.map((it, idx) => (
            <div
              key={idx}
              style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
              className="rounded-xl border p-3"
            >
              <div style={{ color: palette.accent }} className="text-xl font-bold leading-tight">
                {it.value}
              </div>
              <div style={{ color: palette.inkPrimary }} className="mt-1 text-xs font-semibold">
                {it.label}
              </div>
              {it.note && (
                <div style={{ color: palette.inkMuted }} className="mt-0.5 text-[10.5px]">
                  {it.note}
                </div>
              )}
            </div>
          ))}
        </div>
      );

    case 'svg_chart':
      return (
        <div className={wrapClass}>
          <SvgChartReactView block={block} palette={palette} />
        </div>
      );

    case 'flip_card':
      if (forceStatic) {
        const preservedHint = resolveStaticPreservedHint(block.frontHint);
        return (
          <div
            style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
            className={cn('my-4 overflow-hidden rounded-2xl border', wrapClass)}
          >
            <div style={{ backgroundColor: palette.heroBg }} className="px-4 py-3">
              <div style={{ color: palette.heroMuted }} className="text-[11px]">
                {resolveStaticFlipBadge(block.frontBadge)}
              </div>
              <div style={{ color: palette.heroInk }} className="mt-1 text-sm font-bold">
                {block.frontTitle}
              </div>
              {preservedHint && (
                <div style={{ color: palette.heroMuted }} className="mt-1 whitespace-pre-wrap text-[11.5px] leading-snug">
                  {preservedHint}
                </div>
              )}
            </div>
            <div className="px-4 py-3">
              <div style={{ color: palette.accent }} className="text-xs font-bold">
                {block.backBadge || '揭晓答案'} · {block.backTitle}
              </div>
              <p style={{ color: palette.inkSecondary }} className="mt-1 whitespace-pre-wrap text-[13.5px] leading-relaxed">
                {block.backBody}
              </p>
            </div>
          </div>
        );
      }
      return (
        <div className={wrapClass}>
          <FlipCardReactView block={block} palette={palette} resetTrigger={resetTrigger} />
        </div>
      );

    case 'expand_drawer':
      if (forceStatic) {
        const hasDistinctTitle = Boolean(
          block.expandedTitle && block.expandedTitle.trim() && block.expandedTitle.trim() !== block.prompt.trim(),
        );
        const preservedHint = resolveStaticPreservedHint(block.hint);
        return (
          <div
            style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
            className={cn('my-4 rounded-2xl border p-4', wrapClass)}
          >
            <div style={{ color: palette.accent }} className="text-sm font-bold">
              {block.prompt}
            </div>
            {preservedHint && (
              <div style={{ color: palette.inkMuted }} className="mt-1 whitespace-pre-wrap text-xs leading-snug">
                {preservedHint}
              </div>
            )}
            {hasDistinctTitle && (
              <div style={{ color: palette.inkPrimary }} className="mt-1 text-[13.5px] font-bold">
                {block.expandedTitle}
              </div>
            )}
            <p style={{ color: palette.inkSecondary }} className="mt-1.5 whitespace-pre-wrap text-[13.5px] leading-relaxed">
              {block.expandedBody}
            </p>
          </div>
        );
      }
      return (
        <div className={wrapClass}>
          <ExpandDrawerReactView block={block} palette={palette} resetTrigger={resetTrigger} />
        </div>
      );

    case 'quiz_card':
      if (forceStatic) {
        return (
          <div
            style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
            className={cn('my-4 space-y-2 rounded-2xl border p-4', wrapClass)}
          >
            <div style={{ color: palette.inkPrimary }} className="text-sm font-bold">
              互动小测 · {block.question}
            </div>
            {block.options.map((opt, idx) => (
              <div
                key={idx}
                style={{
                  backgroundColor: opt.isCorrect ? palette.accentSoft : palette.pageBg,
                  borderColor: opt.isCorrect ? palette.accent : palette.border,
                }}
                className="rounded-xl border px-3 py-2"
              >
                <div style={{ color: palette.inkPrimary }} className="text-xs font-semibold">
                  {String.fromCharCode(65 + idx)}. {opt.label}
                  {opt.isCorrect ? ' ✓' : ''}
                </div>
                <div style={{ color: palette.inkMuted }} className="mt-0.5 text-[11px]">
                  {opt.feedback}
                </div>
              </div>
            ))}
            {block.explanation && (
              <div style={{ color: palette.inkSecondary }} className="pt-1 text-xs">
                解析：{block.explanation}
              </div>
            )}
          </div>
        );
      }
      return (
        <div className={wrapClass}>
          <QuizCardReactView block={block} palette={palette} resetTrigger={resetTrigger} />
        </div>
      );

    case 'swipe_deck':
      return (
        <div className={cn('my-4', wrapClass)}>
          <div style={{ color: palette.inkMuted }} className="mb-2 text-[11.5px]">
            {block.hint || '← 左右滑动查看全部卡片 →'}
          </div>
          <div className="flex gap-3 overflow-x-auto pb-2">
            {block.cards.map((card, idx) => (
              <div
                key={idx}
                style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
                className="w-[244px] shrink-0 rounded-2xl border p-4"
              >
                <div style={{ color: palette.accent }} className="text-[11px] font-bold">
                  {card.tag || `CARD 0${idx + 1}`}
                </div>
                <div style={{ color: palette.inkPrimary }} className="mt-1.5 text-[15px] font-bold leading-snug">
                  {card.title}
                </div>
                <p style={{ color: palette.inkSecondary }} className="mt-1.5 whitespace-pre-wrap text-xs leading-relaxed">
                  {card.body}
                </p>
                {card.footer && (
                  <div style={{ color: palette.inkMuted }} className="mt-2.5 text-[10.5px]">
                    {card.footer}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      );

    case 'timeline':
      return (
        <div
          style={{ backgroundColor: palette.surfaceBg, borderColor: palette.border }}
          className={cn('my-4 space-y-3 rounded-2xl border p-4', wrapClass)}
        >
          {block.title && (
            <div style={{ color: palette.inkPrimary }} className="text-sm font-bold">
              {block.title}
            </div>
          )}
          <div className="space-y-3">
            {block.items.map((item, idx) => (
              <div key={idx} style={{ borderColor: palette.accent }} className="border-l-2 pl-3">
                <div style={{ color: palette.accent }} className="text-[11px] font-bold">
                  {item.time}
                </div>
                <div style={{ color: palette.inkPrimary }} className="mt-0.5 text-sm font-bold">
                  {item.title}
                </div>
                {item.detail && (
                  <p style={{ color: palette.inkSecondary }} className="mt-0.5 text-xs leading-relaxed">
                    {item.detail}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      );

    case 'divider':
      return block.label ? (
        <div className={cn('my-5 text-center', wrapClass)}>
          <span
            style={{
              borderColor: palette.border,
              backgroundColor: palette.surfaceBg,
              color: palette.inkMuted,
            }}
            className="inline-block rounded-full border px-3 py-0.5 text-[11px] tracking-wider"
          >
            {block.label}
          </span>
        </div>
      ) : (
        <div
          style={{ backgroundImage: palette.accentBarGradient }}
          className={cn('mx-auto my-5 h-[3px] w-16 rounded-full', wrapClass)}
        />
      );

    case 'cta':
      return (
        <div
          style={{ backgroundColor: palette.surfaceAltBg, borderColor: palette.border }}
          className={cn('mt-6 mb-2 rounded-2xl border p-4 text-center', wrapClass)}
        >
          <div style={{ color: palette.inkPrimary }} className="text-[15px] font-bold">
            {block.headline}
          </div>
          {block.body && (
            <p style={{ color: palette.inkSecondary }} className="mt-1.5 whitespace-pre-wrap text-xs leading-relaxed">
              {block.body}
            </p>
          )}
          {block.actionLabel && (
            <div className="mt-3">
              <span
                style={{ backgroundColor: palette.accent, color: '#ffffff' }}
                className="inline-block rounded-full px-4 py-1 text-xs font-semibold"
              >
                {block.actionLabel}
              </span>
            </div>
          )}
        </div>
      );
  }
});

const WeChatArticleBlockItem = React.memo(function WeChatArticleBlockItem({
  block,
  palette,
  animateOnMount,
  showEditControls,
  isDegraded,
  forceStatic,
  resetTrigger,
  zh,
  onPrefillBlockEdit,
}: {
  block: WeChatBlock;
  palette: WeChatThemePalette;
  animateOnMount: boolean;
  showEditControls: boolean;
  isDegraded: boolean;
  forceStatic: boolean;
  resetTrigger: string;
  zh: boolean;
  onPrefillBlockEdit: (block: WeChatBlock) => void;
}) {
  return (
    <WeChatBlockEnterMotion animateOnMount={animateOnMount}>
      <div className="group/block">
        {showEditControls && (
          <div className="mb-1 flex items-center justify-end gap-1.5 opacity-65 transition-opacity group-hover/block:opacity-100 focus-within:opacity-100">
            {isDegraded && (
              <span style={{ color: palette.inkMuted }} className="text-[10px]">
                {zh ? '超长已自动无损展开' : 'Auto-expanded (overflow)'}
              </span>
            )}
            <button
              type="button"
              onClick={() => onPrefillBlockEdit(block)}
              title={
                zh
                  ? `将块 ${block.id} 的定点改稿提示填入输入框（会替换当前未发送草稿）`
                  : `Prefill targeted edit prompt for ${block.id} (replaces current composer draft)`
              }
              style={{ color: palette.inkMuted, borderColor: palette.border }}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md border px-1.5 py-0.5 text-[10px] hover:text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            >
              <PencilLine className="size-2.5" />
              <span>{zh ? `填入改稿提示 · ${block.id}` : `Edit ${block.id}`}</span>
            </button>
          </div>
        )}
        <WeChatReactBlock
          block={block}
          palette={palette}
          forceStatic={forceStatic}
          resetTrigger={resetTrigger}
        />
      </div>
    </WeChatBlockEnterMotion>
  );
});

/**
 * Derive an honest, capability-accurate copy confirmation message from the compiled output's
 * actual SMIL/swipe flags so we never falsely claim click SMIL or deny decorative/chart SMIL.
 */
export function buildInteractiveRichCopyToast(
  compiled: Pick<
    import('./compiler').WeChatCompilationResult,
    'hasClickSmil' | 'hasSmilAnimation' | 'hasSwipeInteraction' | 'degradedInteractiveBlockIds'
  >,
  zh: boolean,
): string {
  if (compiled.hasClickSmil) {
    return zh
      ? '已复制互动富文本（含 SVG SMIL 点击动画），可直接粘贴到新版公众号后台'
      : 'Copied interactive rich text (with click-triggered SVG SMIL) for WeChat MP Editor paste';
  }
  if (compiled.hasSmilAnimation && compiled.hasSwipeInteraction) {
    return zh
      ? '已复制公众号富文本（含横滑卡片与 SVG 动效，无点击翻卡动画），可直接粘贴到新版公众号后台'
      : 'Copied rich text (swipe deck + SVG animation, no click-triggered SMIL)';
  }
  if (compiled.hasSmilAnimation) {
    return zh
      ? '已复制公众号富文本（含 SVG 装饰/图表动效，无点击翻卡动画），可直接粘贴到新版公众号后台'
      : 'Copied rich text (SVG decorative/chart animation, no click-triggered SMIL)';
  }
  if (compiled.hasSwipeInteraction) {
    return zh
      ? '已复制公众号富文本（含横滑卡片，无 SVG SMIL 动画），可直接粘贴到新版公众号后台'
      : 'Copied rich text (horizontal swipe deck, no SVG SMIL animations)';
  }
  if (compiled.degradedInteractiveBlockIds.length > 0) {
    return zh
      ? '已复制公众号富文本（超长互动模块已自动无损展开为静态卡片，无活跃 SMIL 动画）'
      : 'Copied rich text (oversized interactive blocks auto-expanded losslessly, no active SMIL)';
  }
  return zh
    ? '已复制公众号富文本（纯静态排版），可直接粘贴到新版公众号后台'
    : 'Copied rich text (static layout) for WeChat MP Editor paste';
}

function supportsDualMimeClipboard(): boolean {
  return (
    typeof ClipboardItem !== 'undefined' &&
    typeof navigator !== 'undefined' &&
    typeof navigator.clipboard?.write === 'function'
  );
}

function buildBlockInteractionSignature(block: WeChatBlock): string {
  switch (block.type) {
    case 'flip_card':
      return `${block.frontTitle}::${block.backTitle}::${block.backBody}`;
    case 'expand_drawer':
      return `${block.prompt}::${block.expandedBody}`;
    case 'quiz_card':
      return `${block.question}::${block.options.map((o) => `${o.label}:${o.isCorrect ? 1 : 0}:${o.feedback}`).join('|')}`;
    default:
      return block.type;
  }
}

export function WeChatArticleStudio({
  snapshots,
  locale,
  host,
}: {
  snapshots: readonly LiveArtifactSnapshot[];
  locale: StudioLocale;
  host?: StudioPluginHost;
}) {
  const zh = locale === 'zh-CN';
  const state = useMemo(() => reduceWeChatSnapshots(snapshots), [snapshots]);

  const [mode, setMode] = useState<PreviewTabMode>('live_react');
  const [viewportMode, setViewportMode] = useState<WeChatViewportMode>('mobile');
  const [darkMode, setDarkMode] = useState(false);
  const [fullSourceKind, setFullSourceKind] = useState<WeChatSourceViewKind>('html');
  const [splitSourceKind, setSplitSourceKind] = useState<WeChatSourceViewKind>('jsonl');

  const viewportWidth = WECHAT_VIEWPORT_WIDTHS[viewportMode];
  const isStreaming = state.status === 'streaming' || state.status === 'commit_received';
  // Strict committed-only export eligibility: never export unverified drafts
  const canExportCommitted = state.canExportCommitted;

  const articleScopeKey = useMemo(
    () => computeWeChatArticleScopeKey(host?.view, state.activeAst?.articleId, snapshots),
    [host?.view, state.activeAst?.articleId, snapshots],
  );

  const [themeOverride, setThemeOverride] = useScopedResetState<WeChatThemeId | null>(
    articleScopeKey,
    null,
  );
  const copiedFeedback = useScopedTransientFeedback<'interactive_rich' | 'static' | 'html'>(
    articleScopeKey,
  );
  const copiedMode = copiedFeedback.active;

  // Switch back to smooth React AST view automatically while a new stream is running
  useEffect(() => {
    if (isStreaming && mode === 'smil_iframe') {
      setMode('live_react');
    }
  }, [isStreaming, mode]);

  const effectiveAst = useMemo<WeChatArticleAst | null>(() => {
    if (!state.activeAst) return null;
    if (!themeOverride) return state.activeAst;
    return { ...state.activeAst, theme: themeOverride };
  }, [state.activeAst, themeOverride]);

  // Gate heavy HTML/SVG compilation and validation during live preview streaming to avoid
  // per-token main-thread jank and flickering diagnostic banners; compile immediately once
  // streaming settles or whenever the user inspects Source / Split / SVG Check views.
  const needsCompiledNow =
    !isStreaming || mode === 'smil_iframe' || mode === 'source' || mode === 'split_live';

  const compiled = useMemo(
    () => (effectiveAst && needsCompiledNow ? compileWeChatArticle(effectiveAst) : null),
    [effectiveAst, needsCompiledNow],
  );
  const report = useMemo(
    () => (effectiveAst && compiled && !isStreaming ? validateWeChatCompilation(effectiveAst, compiled) : null),
    [effectiveAst, compiled, isStreaming],
  );

  const interactiveRichExportCheck = useMemo(
    () =>
      canExportCommitted && compiled && effectiveAst
        ? validateWeChatExportPayload('interactive_rich_copy', compiled, effectiveAst.meta.title)
        : null,
    [canExportCommitted, compiled, effectiveAst],
  );
  const staticExportCheck = useMemo(
    () =>
      canExportCommitted && compiled && effectiveAst
        ? validateWeChatExportPayload('static_copy', compiled, effectiveAst.meta.title)
        : null,
    [canExportCommitted, compiled, effectiveAst],
  );
  const interactiveExportCheck = useMemo(
    () =>
      canExportCommitted && compiled && effectiveAst
        ? validateWeChatExportPayload('interactive_copy', compiled, effectiveAst.meta.title)
        : null,
    [canExportCommitted, compiled, effectiveAst],
  );
  const downloadExportCheck = useMemo(
    () =>
      canExportCommitted && compiled && effectiveAst
        ? validateWeChatExportPayload('download_html', compiled, effectiveAst.meta.title)
        : null,
    [canExportCommitted, compiled, effectiveAst],
  );
  const jsonlSource = useMemo(
    () => extractActiveWeChatJsonlSource(snapshots, state.partialLinePreview),
    [snapshots, state.partialLinePreview],
  );

  const basePalette = useMemo(() => {
    if (!effectiveAst) return WECHAT_THEMES['editorial-indigo'];
    return Object.prototype.hasOwnProperty.call(WECHAT_THEMES, effectiveAst.theme)
      ? WECHAT_THEMES[effectiveAst.theme]
      : WECHAT_THEMES['editorial-indigo'];
  }, [effectiveAst?.theme]);

  const palette = useMemo(
    () => resolveWeChatArticleDisplayPalette(basePalette, darkMode),
    [basePalette, darkMode],
  );

  const degradedBlockIdSet = useMemo(
    () => new Set(compiled?.degradedInteractiveBlockIds ?? []),
    [compiled?.degradedInteractiveBlockIds],
  );

  const interactiveBlockCount = useMemo(() => {
    if (report) return report.metrics.interactiveBlockCount;
    if (!effectiveAst) return 0;
    let count = 0;
    for (const b of effectiveAst.blocks) {
      if (
        b.type === 'flip_card' ||
        b.type === 'expand_drawer' ||
        b.type === 'quiz_card' ||
        b.type === 'swipe_deck'
      ) {
        count += 1;
      }
    }
    return count;
  }, [report, effectiveAst]);

  const handlePrefillBlockEdit = useCallback(
    (block: WeChatBlock) => {
      if (!host || !canExportCommitted || !effectiveAst) return;
      const prompt = zh
        ? `请基于 articleId="${effectiveAst.articleId}"（当前 baseRevision=${effectiveAst.revision}），仅使用 replace 局部修改块 "${block.id}"（${block.type}），保持其余模块不变并输出完整替换字段与 commit：\n修改要求：`
        : `Update only block "${block.id}" (${block.type}) of articleId="${effectiveAst.articleId}" (baseRevision=${effectiveAst.revision}) via replace with full block fields and commit:\nRequested change: `;
      host.actions.prefillComposer(prompt);
      toast.info(
        zh
          ? `已将块 ${block.id} 的定点改稿提示填入输入框（已替换原草稿），补充修改要求即可发送`
          : `Prefilled targeted edit prompt for ${block.id} (replaced composer draft)`,
      );
    },
    [host, canExportCommitted, effectiveAst, zh],
  );

  const handleCopyInteractiveRichText = async () => {
    if (!canExportCommitted || !compiled || !effectiveAst) {
      toast.error(
        zh
          ? '当前内容尚未完成有效提交（或存在版本冲突），请待提交成功后再复制。'
          : 'Only cleanly committed articles may be exported.',
      );
      return;
    }
    if (!supportsDualMimeClipboard()) {
      toast.error(
        zh
          ? '当前浏览器环境不支持富文本剪贴板（ClipboardItem），请改用「复制源码」或「下载 HTML」。'
          : 'Rich-text ClipboardItem is unavailable in this browser; use Copy HTML or Download.',
      );
      return;
    }
    const gate = validateWeChatExportPayload('interactive_rich_copy', compiled, effectiveAst.meta.title);
    if (!gate.safe) {
      toast.error(
        zh
          ? `互动富文本安全校验未通过：${gate.reasons.join(', ')}`
          : `Interactive rich-text export blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }
    const startScope = articleScopeKey;
    const ok = await copyDualMimeHtmlToClipboard(compiled.html, compiled.plainText);
    if (!copiedFeedback.isScopeCurrent(startScope)) return;
    if (ok) {
      copiedFeedback.flash('interactive_rich', 2200);
      toast.success(buildInteractiveRichCopyToast(compiled, zh));
    } else {
      toast.error(zh ? '无法访问剪贴板，请改用下载 HTML' : 'Clipboard unavailable; download HTML instead');
    }
  };

  const handleCopyRichText = async () => {
    if (!canExportCommitted || !compiled || !effectiveAst) {
      toast.error(
        zh
          ? '当前内容尚未完成有效提交（或存在版本冲突），请待提交成功后再复制。'
          : 'Only cleanly committed articles may be exported.',
      );
      return;
    }
    if (!supportsDualMimeClipboard()) {
      toast.error(
        zh
          ? '当前浏览器环境不支持富文本剪贴板（ClipboardItem），请改用「复制源码」或「下载 HTML」。'
          : 'Rich-text ClipboardItem is unavailable in this browser; use Copy HTML or Download.',
      );
      return;
    }
    const gate = validateWeChatExportPayload('static_copy', compiled, effectiveAst.meta.title);
    if (!gate.safe) {
      toast.error(
        zh
          ? `静态导出校验未通过：${gate.reasons.join(', ')}`
          : `Static export blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }
    const startScope = articleScopeKey;
    const ok = await copyDualMimeHtmlToClipboard(compiled.staticHtml, compiled.plainText);
    if (!copiedFeedback.isScopeCurrent(startScope)) return;
    if (ok) {
      copiedFeedback.flash('static', 2200);
      toast.success(
        zh
          ? '已复制静态富文本（可直接粘贴公众号后台；不含点击动画，如需保留点击交互请使用「复制互动富文本」）'
          : 'Copied static rich text for direct MP Editor paste (no SMIL click animation)',
      );
    } else {
      toast.error(zh ? '无法访问剪贴板，请改用下载 HTML' : 'Clipboard unavailable; download HTML instead');
    }
  };

  const handleCopyInteractiveHtml = async () => {
    if (!canExportCommitted || !compiled || !effectiveAst) {
      toast.error(
        zh
          ? '当前内容尚未完成有效提交（或存在版本冲突），请待提交成功后再复制。'
          : 'Only cleanly committed articles may be exported.',
      );
      return;
    }
    const gate = validateWeChatExportPayload('interactive_copy', compiled, effectiveAst.meta.title);
    if (!gate.safe) {
      toast.error(
        zh
          ? `互动 HTML 安全校验未通过：${gate.reasons.join(', ')}`
          : `Interactive HTML export blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }
    const startScope = articleScopeKey;
    const ok = await copyPlainTextToClipboard(compiled.html);
    if (!copiedFeedback.isScopeCurrent(startScope)) return;
    if (ok) {
      copiedFeedback.flash('html', 3200);
      toast.success(
        zh
          ? '已复制互动 HTML 源码（适用于草稿箱 API、排版助手或 F12 Edit as HTML）'
          : 'Copied interactive SMIL HTML source',
      );
    } else {
      toast.error(zh ? '无法访问剪贴板' : 'Clipboard unavailable');
    }
  };

  const handleDownloadHtml = () => {
    if (!canExportCommitted || !effectiveAst || !compiled) {
      toast.error(
        zh
          ? '当前内容尚未完成有效提交（或存在版本冲突），请待提交成功后再下载。'
          : 'Only cleanly committed articles may be exported.',
      );
      return;
    }
    const gate = validateWeChatExportPayload('download_html', compiled, effectiveAst.meta.title);
    if (!gate.safe || !gate.documentHtml) {
      toast.error(
        zh
          ? `HTML 下载安全校验未通过：${gate.reasons.join(', ')}`
          : `HTML download blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }
    const slug = sanitizeDownloadSlug(
      effectiveAst.meta.title || effectiveAst.articleId,
      'wechat-article',
    );
    triggerTextFileDownload(`${slug}-interactive.html`, gate.documentHtml);
  };

  const handlePrefillReconcileCommit = () => {
    if (!host) return;
    const result = buildWeChatReconcileCommitPromptResult(state, locale);
    if (!result.ok) {
      toast.error(
        result.reason === 'exceeds_limit'
          ? zh
            ? '待校准草稿体积超出单次提示承载上限，请切换到「实时源码」核对并分步修改。'
            : 'Pending draft exceeds single-prompt replay capacity; inspect Source view to edit incrementally.'
          : zh
            ? '当前没有可重放的待校准草稿，请先切换到「实时源码」核对状态或重新生成。'
            : 'No replayable pending draft is currently available; inspect Source view or regenerate.',
      );
      return;
    }
    host.actions.prefillComposer(result.prompt);
    toast.info(
      zh
        ? '已将完整校准重放请求填入输入框，确认发送后即可完成规范提交'
        : 'Prefilled full-replay reconciliation prompt in composer',
    );
  };

  if (!effectiveAst) {
    return (
      <LiveCanvasEmptyState
        title={zh ? '公众号实时创作画布已就绪' : 'WeChat Live Studio Ready'}
        description={
          zh
            ? '在左侧输入 /wechat 及主题，生成过程中将在这里逐块实时呈现排版、互动卡片与微信合规体检。'
            : 'Run /wechat in chat to stream blocks live here with WeChat compliance checks.'
        }
      />
    );
  }

  const budgetMeter = report
    ? buildWeChatBudgetMeter(report.metrics.charCount, report.metrics.maxChars)
    : buildWeChatBudgetMeter(compiled?.charCount ?? 0);

  // Suppress transient non-conflict diagnostics/mismatch banners mid-stream to prevent layout-shift flicker
  const alertMessage = state.hasConflict
    ? state.conflictDetail
    : isStreaming
      ? null
      : state.hasPendingReconcileDraft && state.pendingReconcileDraft
        ? zh
          ? `待校准草稿声明了 ${state.commitExpectedCount} 个模块，实际解析出 ${state.pendingReconcileDraft.blocks.length} 个合法模块；为确保交付完整暂未提交，请发送校准请求重新提交。`
          : `Pending draft declared ${state.commitExpectedCount} blocks but parsed ${state.pendingReconcileDraft.blocks.length} valid blocks; export stays locked until reconciled.`
        : state.diagnostics.length > 0
          ? zh
            ? `流式解析记录到 ${state.diagnostics.length} 条诊断，已安全保留所有合法模块。`
            : `${state.diagnostics.length} stream diagnostic(s); valid blocks preserved.`
          : null;
  const alertAction =
    !isStreaming && state.hasPendingReconcileDraft && state.pendingReconcileDraft && host ? (
      <Button
        type="button"
        variant="outline"
        size="xs"
        className="h-6 gap-1 border-amber-500/40 bg-background/90 px-2 text-[10.5px] text-foreground hover:bg-background"
        onClick={handlePrefillReconcileCommit}
      >
        <RefreshCw className="size-3" />
        <span>{zh ? '生成校准请求' : 'Draft reconcile prompt'}</span>
      </Button>
    ) : null;

  const isInteractiveVisualMode = mode === 'live_react' || mode === 'split_live';
  const showBlockEditControls = Boolean(host && canExportCommitted && isInteractiveVisualMode);

  const stageFooterNote =
    !isStreaming && isInteractiveVisualMode && (interactiveBlockCount > 0 || degradedBlockIdSet.size > 0) ? (
      <p
        data-testid="wechat-stage-interactive-note"
        className="max-w-[560px] text-center text-[10.5px] leading-snug text-muted-foreground"
      >
        {zh
          ? degradedBlockIdSet.size > 0
            ? `预览与交付一致（${degradedBlockIdSet.size} 个超长互动块已无损静态展开）；原生动效以「SVG互动核验」为准`
            : '互动模块支持点击预览与重置；最终原生动效以「SVG互动核验」为准'
          : 'Interactive blocks support click preview & reset; verify native SVG animation in SVG Check.'}
      </p>
    ) : undefined;

  const renderAuthenticArticlePreview = (fillViewport: boolean) => {
    const bodyContent = (
      <>
        {effectiveAst.blocks.map((block) => (
          <WeChatArticleBlockItem
            key={block.id}
            block={block}
            palette={palette}
            animateOnMount={isStreaming}
            showEditControls={showBlockEditControls}
            isDegraded={degradedBlockIdSet.has(block.id)}
            forceStatic={mode === 'static_copy' || degradedBlockIdSet.has(block.id)}
            resetTrigger={isStreaming ? '' : `${articleScopeKey}::${buildBlockInteractionSignature(block)}`}
            zh={zh}
            onPrefillBlockEdit={handlePrefillBlockEdit}
          />
        ))}

        {/* Calm, non-flashing streaming indicator while composing next block */}
        {isStreaming && (
          <div
            style={{ color: palette.inkMuted }}
            className="mt-3 flex items-center gap-2 py-2 text-[11.5px] font-medium tabular-nums"
          >
            <Loader2 className="size-3 shrink-0 animate-spin text-emerald-600 dark:text-emerald-400" />
            <span>
              {effectiveAst.blocks.length === 0
                ? zh
                  ? '正在编排首个公众号模块…'
                  : 'Composing first WeChat block…'
                : zh
                  ? `正在继续编排第 ${effectiveAst.blocks.length + 1} 个模块…`
                  : `Composing block ${effectiveAst.blocks.length + 1}…`}
            </span>
          </div>
        )}
      </>
    );

    if (viewportMode === 'pc') {
      return (
        <WeChatPcArticleFrame
          locale={locale}
          darkMode={darkMode}
          title={effectiveAst.meta.title}
          author={effectiveAst.meta.author}
          issueLabel={effectiveAst.meta.issueLabel}
          fillViewport={fillViewport}
          stickyScrollEnabled={fillViewport && isStreaming}
          bottomSlot={stageFooterNote}
        >
          {bodyContent}
        </WeChatPcArticleFrame>
      );
    }

    return (
      <WeChatMobileArticleFrame
        locale={locale}
        darkMode={darkMode}
        title={effectiveAst.meta.title}
        author={effectiveAst.meta.author}
        issueLabel={effectiveAst.meta.issueLabel}
        fillViewport={fillViewport}
        stickyScrollEnabled={fillViewport && isStreaming}
        bottomSlot={stageFooterNote}
      >
        {bodyContent}
      </WeChatMobileArticleFrame>
    );
  };

  return (
    <LiveCanvasShell<PreviewTabMode>
      locale={locale}
      status={state.status}
      revisionLabel={
        zh
          ? effectiveAst.revision > 1
            ? `已同步 · 第 ${effectiveAst.revision} 稿`
            : '已同步'
          : effectiveAst.revision > 1
            ? `Synced · Draft ${effectiveAst.revision}`
            : 'Synced'
      }
      itemCount={effectiveAst.blocks.length}
      stickyScrollEnabled={false}
      useStageScrollWrapper={false}
      toolbarLeftExtra={
        <div className="flex min-w-0 flex-wrap items-center gap-1.5">
          <select
            aria-label={zh ? '切换主题' : 'Theme'}
            value={effectiveAst.theme}
            onChange={(e) => setThemeOverride(e.target.value as WeChatThemeId)}
            className="h-6 rounded-md border border-border bg-background px-1.5 text-[11px] text-foreground outline-none"
          >
            {WECHAT_THEME_IDS.map((tid) => (
              <option key={tid} value={tid}>
                {WECHAT_THEMES[tid].name[locale]}
              </option>
            ))}
          </select>
          <div
            role="group"
            aria-label={zh ? '切换公众号视口' : 'WeChat viewport'}
            className="inline-flex rounded-lg border border-border/70 bg-muted/40 p-0.5 text-[10.5px]"
          >
            <button
              type="button"
              data-testid="wechat-viewport-mobile"
              aria-pressed={viewportMode === 'mobile'}
              onClick={() => setViewportMode('mobile')}
              className={cn(
                'inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 font-medium transition-colors',
                viewportMode === 'mobile'
                  ? 'bg-background text-foreground shadow-2xs'
                  : 'text-muted-foreground hover:text-foreground',
              )}
              title={zh ? '375px 手机微信预览' : '375px Mobile WeChat preview'}
            >
              <Smartphone className="size-3" />
              <span>{zh ? '手机' : 'Mobile'}</span>
            </button>
            <button
              type="button"
              data-testid="wechat-viewport-pc"
              aria-pressed={viewportMode === 'pc'}
              onClick={() => setViewportMode('pc')}
              className={cn(
                'inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 font-medium transition-colors',
                viewportMode === 'pc'
                  ? 'bg-background text-foreground shadow-2xs'
                  : 'text-muted-foreground hover:text-foreground',
              )}
              title={zh ? '677px PC 公众号网页预览' : '677px PC mp.weixin.qq.com preview'}
            >
              <Monitor className="size-3" />
              <span>PC</span>
            </button>
          </div>
        </div>
      }
      modes={[
        { id: 'live_react', label: zh ? '实时互动' : 'Live' },
        { id: 'smil_iframe', label: zh ? 'SVG互动核验' : 'SVG Check', disabled: isStreaming },
        { id: 'static_copy', label: zh ? '静态粘贴版' : 'Static' },
        { id: 'source', label: zh ? '实时源码' : 'Source' },
        { id: 'split_live', label: zh ? '分屏施工' : 'Split' },
      ]}
      activeMode={mode}
      onModeChange={setMode}
      viewportWidth={viewportWidth}
      darkMode={darkMode}
      onToggleDarkMode={() => setDarkMode((d) => !d)}
      darkModeToggleTitle={
        darkMode
          ? zh
            ? '切换浅色模式'
            : 'Light mode'
          : zh
            ? '模拟微信暗黑模式'
            : 'Simulate WeChat Dark Mode'
      }
      alertMessage={alertMessage}
      alertAction={alertAction}
      compliance={
        isStreaming || !report
          ? {
              status: 'passed',
              statusLabel: zh
                ? `实时渲染中 · ${effectiveAst.blocks.length} 模块`
                : `Rendering live · ${effectiveAst.blocks.length} blocks`,
              budgetLabel: zh
                ? `${interactiveBlockCount} 互动`
                : `${interactiveBlockCount} interactive`,
              metaLabel: zh ? '流式完成后自动核验' : 'Checks run on completion',
              issues: [],
            }
          : {
              status: report.tier1Status,
              statusLabel: zh
                ? report.tier1Status === 'failed'
                  ? '微信规范阻断'
                  : report.tier1Status === 'warnings'
                    ? '微信规范提示'
                    : '微信规范通过'
                : report.tier1Status === 'failed'
                  ? 'Checks failed'
                  : report.tier1Status === 'warnings'
                    ? 'Checks warnings'
                    : 'Checks passed',
              budgetLabel: budgetMeter.label,
              budgetRatio: budgetMeter.ratioPercent,
              extraBadges: [
                zh ? `嵌套 ${report.metrics.maxDomDepth}/10` : `Depth ${report.metrics.maxDomDepth}/10`,
              ],
              metaLabel: zh ? '微信排版核查' : 'WeChat checks',
              emptyPassMessage: zh
                ? '全部微信排版、暗黑模式与安全规则已通过。'
                : 'All WeChat layout, dark mode, and safety checks passed.',
              issues: report.issues.map((issue) => ({
                ruleId: issue.ruleId,
                severity: issue.severity,
                message: zh ? issue.messageZh : issue.message,
              })),
            }
      }
      footerActions={
        <div className="flex flex-wrap items-center gap-1.5">
          <Button
            type="button"
            variant="default"
            size="xs"
            disabled={!canExportCommitted || !interactiveRichExportCheck?.safe}
            className="h-7 gap-1 px-2.5 text-[11px]"
            onClick={() => void handleCopyInteractiveRichText()}
          >
            {copiedMode === 'interactive_rich' ? <Check className="size-3" /> : <Copy className="size-3" />}
            <span>{zh ? '复制互动富文本' : 'Copy Interactive'}</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="xs"
            disabled={!canExportCommitted || !staticExportCheck?.safe}
            className="h-7 gap-1 px-2 text-[11px]"
            onClick={() => void handleCopyRichText()}
          >
            {copiedMode === 'static' ? <Check className="size-3" /> : <Copy className="size-3" />}
            <span>{zh ? '复制静态版' : 'Copy Static'}</span>
          </Button>
          <Button
            type="button"
            variant="outline"
            size="xs"
            disabled={!canExportCommitted || !interactiveExportCheck?.safe}
            className="h-7 gap-1 px-2 text-[11px]"
            onClick={() => void handleCopyInteractiveHtml()}
          >
            {copiedMode === 'html' ? <Check className="size-3" /> : <FileCode2 className="size-3" />}
            <span>{zh ? '复制源码' : 'Copy HTML'}</span>
          </Button>
          <Button
            type="button"
            variant="secondary"
            size="xs"
            disabled={!canExportCommitted || !downloadExportCheck?.safe}
            className="h-7 gap-1 px-2 text-[11px]"
            onClick={handleDownloadHtml}
          >
            <Download className="size-3" />
            <span>{zh ? '下载 HTML' : 'Download'}</span>
          </Button>
          <span className="ml-auto hidden items-center gap-1 text-[10px] text-muted-foreground tabular-nums sm:inline-flex">
            {mode === 'live_react' || mode === 'split_live' ? <Eye className="size-3" /> : <Code2 className="size-3" />}
            <span>
              {zh
                ? `${effectiveAst.blocks.length} 模块 · ${interactiveBlockCount} 互动`
                : `${effectiveAst.blocks.length} blocks · ${interactiveBlockCount} interactive`}
            </span>
          </span>
        </div>
      }
    >
      {mode === 'source' ? (
        <div className="flex min-h-0 min-w-0 flex-1 flex-col p-2.5 [scrollbar-gutter:stable]">
          <WeChatLiveCodePane
            jsonlSource={jsonlSource}
            compiledHtml={compiled?.html ?? ''}
            budget={budgetMeter}
            blockCount={effectiveAst.blocks.length}
            maxDomDepth={compiled?.maxDomDepth ?? 0}
            isStreaming={isStreaming}
            locale={locale}
            sourceKind={fullSourceKind}
            onSourceKindChange={setFullSourceKind}
          />
        </div>
      ) : mode === 'split_live' ? (
        <LiveStudioSplitPane
          dataTestId="wechat-split-live-stage"
          locale={locale}
          stickyRightScroll={isStreaming}
          itemCount={effectiveAst.blocks.length}
          left={
            <WeChatLiveCodePane
              jsonlSource={jsonlSource}
              compiledHtml={compiled?.html ?? ''}
              budget={budgetMeter}
              blockCount={effectiveAst.blocks.length}
              maxDomDepth={compiled?.maxDomDepth ?? 0}
              isStreaming={isStreaming}
              locale={locale}
              sourceKind={splitSourceKind}
              onSourceKindChange={setSplitSourceKind}
            />
          }
          right={renderAuthenticArticlePreview(false)}
        />
      ) : mode === 'smil_iframe' && compiled ? (
        <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden p-2">
          <WeChatSmilPreview
            compiledHtml={compiled.html}
            darkMode={darkMode}
            viewportWidth={viewportWidth}
            title={effectiveAst.meta.title || effectiveAst.articleId}
            zh={zh}
            fillViewport
          />
        </div>
      ) : (
        renderAuthenticArticlePreview(true)
      )}
    </LiveCanvasShell>
  );
}
