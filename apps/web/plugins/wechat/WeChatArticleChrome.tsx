'use client';

import React, { useEffect, useMemo, useState } from 'react';
import {
  Bookmark,
  ChevronLeft,
  Code2,
  FileJson2,
  Heart,
  Loader2,
  Lock,
  MoreHorizontal,
  Share2,
  Sparkles,
  ThumbsUp,
} from 'lucide-react';
import { encodeQrMatrix } from '@/lib/workspace/qrSvg';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';
import { cn } from '@/lib/utils';
import type { StudioLocale } from '@/plugins/registry';
import {
  WECHAT_AUTHENTIC_FONT_STACK,
  WECHAT_PREVIEW_INTERACTION_COUNTS,
  buildWeChatPreviewQrPayload,
  formatWeChatPublishMeta,
  resolveWeChatChromePalette,
  type WeChatBudgetMeter,
  type WeChatChromePalette,
  type WeChatLiveJsonlSource,
  type WeChatSourceViewKind,
} from './previewChromeModel';

interface WeChatArticleFrameProps {
  locale: StudioLocale;
  darkMode: boolean;
  title: string;
  author: string;
  issueLabel?: string;
  children: React.ReactNode;
}

/**
 * Pure local SVG QR code rendered via Veronica's `CAP-05` ISO/IEC 18004 encoder (`qrSvg.ts`).
 * Emits zero external URLs and renders pure React SVG elements directly.
 */
function WeChatLocalQrIcon({
  payload,
  fgColor,
  bgColor,
  sizePx = 104,
}: {
  payload: string;
  fgColor: string;
  bgColor: string;
  sizePx?: number;
}) {
  const qr = useMemo(() => {
    const matrix = encodeQrMatrix(payload);
    const quietZone = 2;
    const total = matrix.size + quietZone * 2;
    const cmds: string[] = [];
    for (let r = 0; r < matrix.size; r += 1) {
      const row = matrix.modules[r];
      let c = 0;
      while (c < matrix.size) {
        if (!row[c]) {
          c += 1;
          continue;
        }
        const start = c;
        while (c < matrix.size && row[c]) c += 1;
        cmds.push(`M${start + quietZone} ${r + quietZone}h${c - start}v1h-${c - start}z`);
      }
    }
    return { total, pathData: cmds.join('') };
  }, [payload]);

  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox={`0 0 ${qr.total} ${qr.total}`}
      width={sizePx}
      height={sizePx}
      role="img"
      aria-label="WeChat Official Account QR preview"
      shapeRendering="crispEdges"
      className="block rounded-[3px]"
    >
      <rect x={0} y={0} width={qr.total} height={qr.total} fill={bgColor} />
      <path d={qr.pathData} fill={fgColor} />
    </svg>
  );
}

/** Authentic iOS status bar icons rendered as pure inline SVG (zero external assets). */
function MobileStatusBar({ color }: { color: string }) {
  return (
    <div
      style={{ color }}
      className="flex h-[32px] items-center justify-between px-5 text-[12px] font-semibold tracking-tight select-none"
      aria-hidden="true"
    >
      <span className="tabular-nums">9:41</span>
      <div className="flex items-center gap-1.5">
        {/* Cellular 4-bar signal */}
        <svg width="16" height="11" viewBox="0 0 16 11" fill="currentColor" className="block">
          <rect x="0" y="7" width="2.5" height="4" rx="0.7" />
          <rect x="4.2" y="5" width="2.5" height="6" rx="0.7" />
          <rect x="8.4" y="2.8" width="2.5" height="8.2" rx="0.7" />
          <rect x="12.6" y="0.5" width="2.5" height="10.5" rx="0.7" />
        </svg>
        {/* Wi-Fi arcs */}
        <svg width="14" height="11" viewBox="0 0 16 12" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" className="block">
          <path d="M1.5 4.2C4.9 1.1 11.1 1.1 14.5 4.2" />
          <path d="M4.1 7.1C6.2 5.2 9.8 5.2 11.9 7.1" />
          <circle cx="8" cy="10.1" r="1.1" fill="currentColor" stroke="none" />
        </svg>
        {/* Battery */}
        <svg width="22" height="11" viewBox="0 0 24 12" fill="none" className="block">
          <rect x="0.75" y="1" width="19.5" height="10" rx="2.4" stroke="currentColor" strokeWidth="1.2" opacity="0.65" />
          <rect x="2.4" y="2.6" width="15.2" height="6.8" rx="1.2" fill="currentColor" />
          <path d="M21.5 4.2v3.6a1.4 1.4 0 0 0 0-3.6Z" fill="currentColor" opacity="0.65" />
        </svg>
      </div>
    </div>
  );
}

type InteractionKey = 'like' | 'share' | 'collect' | 'wow';

function formatCompactPreviewCount(base: number, active: boolean): string {
  return (base + (active ? 1 : 0)).toLocaleString('en-US');
}

function WeChatPreviewInteractionBar({
  chrome,
  locale,
  variant,
}: {
  chrome: WeChatChromePalette;
  locale: StudioLocale;
  variant: 'mobile' | 'pc';
}) {
  const zh = locale === 'zh-CN';
  const [activeMap, setActiveMap] = useState<Record<InteractionKey, boolean>>({
    like: false,
    share: false,
    collect: false,
    wow: false,
  });

  const toggle = (key: InteractionKey) => {
    setActiveMap((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const items: Array<{
    key: InteractionKey;
    label: string;
    count: number;
    icon: React.ReactNode;
  }> = [
    {
      key: 'like',
      label: zh ? '赞' : 'Like',
      count: WECHAT_PREVIEW_INTERACTION_COUNTS.like,
      icon: <ThumbsUp className="size-3.5" />,
    },
    {
      key: 'share',
      label: zh ? '分享' : 'Share',
      count: WECHAT_PREVIEW_INTERACTION_COUNTS.share,
      icon: <Share2 className="size-3.5" />,
    },
    {
      key: 'collect',
      label: zh ? '收藏' : 'Save',
      count: WECHAT_PREVIEW_INTERACTION_COUNTS.collect,
      icon: <Bookmark className="size-3.5" />,
    },
    {
      key: 'wow',
      label: zh ? '在看' : 'Wow',
      count: WECHAT_PREVIEW_INTERACTION_COUNTS.wow,
      icon: variant === 'mobile' ? <Sparkles className="size-3.5" /> : <Heart className="size-3.5" />,
    },
  ];

  if (variant === 'mobile') {
    return (
      <div
        data-testid="wechat-mobile-interaction-bar"
        className="grid grid-cols-4 items-center gap-1 pt-2.5 pb-1 select-none"
      >
        {items.map((item) => {
          const isOn = activeMap[item.key];
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => toggle(item.key)}
              style={{ color: isOn ? '#fa9d3b' : chrome.footerIconColor }}
              className="flex cursor-pointer flex-col items-center gap-0.5 rounded-lg py-1 text-[11px] transition-colors hover:opacity-85"
              title={zh ? `${item.label}（仅本地预览示意）` : `${item.label} (preview chrome only)`}
            >
              {item.icon}
              <span className="leading-none tabular-nums">
                {item.label} {formatCompactPreviewCount(item.count, isOn)}
              </span>
            </button>
          );
        })}
      </div>
    );
  }

  return (
    <div
      data-testid="wechat-pc-interaction-bar"
      className="flex flex-wrap items-center gap-3.5 select-none"
    >
      {items.map((item) => {
        const isOn = activeMap[item.key];
        return (
          <button
            key={item.key}
            type="button"
            onClick={() => toggle(item.key)}
            style={{ color: isOn ? '#fa9d3b' : chrome.footerIconColor }}
            className="inline-flex cursor-pointer items-center gap-1 text-[13px] transition-colors hover:opacity-85"
            title={zh ? `${item.label}（仅本地预览示意）` : `${item.label} (preview chrome only)`}
          >
            {item.icon}
            <span>{item.label}</span>
            <span className="text-[12px] tabular-nums opacity-85">
              {formatCompactPreviewCount(item.count, isOn)}
            </span>
          </button>
        );
      })}
    </div>
  );
}

/**
 * Pixel-faithful WeChat Official Account Mobile article chrome (`375px` iOS/Android in-app browser).
 */
export function WeChatMobileArticleFrame({
  locale,
  darkMode,
  title,
  author,
  issueLabel,
  children,
}: WeChatArticleFrameProps) {
  const zh = locale === 'zh-CN';
  const chrome = useMemo(() => resolveWeChatChromePalette(darkMode), [darkMode]);
  const meta = useMemo(() => formatWeChatPublishMeta(locale), [locale]);
  const displayTitle = title.trim() || (zh ? '未命名公众号推文' : 'Untitled WeChat Article');
  const displayAccount = author.trim() || meta.defaultAccountName;

  return (
    <div
      style={{ backgroundColor: chrome.mobileStageBg }}
      className="flex w-full min-w-0 justify-center rounded-xl px-2 py-3 transition-colors duration-200"
    >
      <div
        data-testid="wechat-mobile-frame"
        data-wechat-viewport="mobile"
        data-wechat-theme-mode={chrome.mode}
        style={{
          width: 'min(100%, 375px)',
          backgroundColor: chrome.sheetBg,
          color: chrome.bodyColor,
          borderColor: chrome.sheetBorder,
          fontFamily: WECHAT_AUTHENTIC_FONT_STACK,
        }}
        className="min-w-0 shrink-0 overflow-hidden rounded-[26px] border shadow-[0_8px_28px_rgba(0,0,0,0.12)] transition-colors duration-200"
      >
        {/* iOS Status Bar */}
        <MobileStatusBar color={chrome.statusBarFg} />

        {/* WeChat In-App Article Header Bar */}
        <div
          style={{ borderColor: chrome.hairline, color: chrome.statusBarFg }}
          className="flex h-[40px] items-center justify-between border-b px-3 select-none"
        >
          <div className="flex items-center gap-1 opacity-85">
            <ChevronLeft className="size-5 stroke-[2]" />
          </div>
          <div
            style={{ color: chrome.mutedColor }}
            className="max-w-[200px] truncate text-[13px] font-medium"
          >
            {displayAccount}
          </div>
          <div className="flex items-center opacity-85">
            <MoreHorizontal className="size-5 stroke-[2]" />
          </div>
        </div>

        {/* Authentic WeChat Article Meta Header */}
        <header className="px-4 pt-4 pb-2">
          <h1
            style={{ color: chrome.titleColor }}
            className="text-[22px] font-bold leading-[1.4] tracking-[0.01em] break-words"
          >
            {displayTitle}
          </h1>
          <div className="mt-2.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[14px] leading-[1.4]">
            <span
              style={{
                backgroundColor: chrome.originalBadgeBg,
                color: chrome.originalBadgeText,
              }}
              className="inline-flex items-center rounded-[4px] px-1.5 py-[1px] text-[11.5px] font-normal"
            >
              {meta.originalBadge}
            </span>
            <span
              style={{ color: chrome.accountLinkColor }}
              className="font-medium"
            >
              {displayAccount}
            </span>
            <span style={{ color: chrome.mutedColor }} className="text-[13.5px]">
              {meta.publishDateIp}
            </span>
            {issueLabel && (
              <span style={{ color: chrome.subtleColor }} className="text-[12px]">
                · {issueLabel}
              </span>
            )}
          </div>
        </header>

        {/* Authentic WeChat Body Surface (16px horizontal padding, 16px/17px typography) */}
        <article className="px-4 pt-2.5 pb-4 text-[16px] leading-[1.75]">
          {children}
        </article>

        {/* Authentic WeChat Mobile Article Footer & Interaction Bar */}
        <footer className="px-4 pt-2 pb-2">
          <div style={{ color: chrome.subtleColor }} className="mb-3 text-[12.5px]">
            {meta.modifiedLabel}
          </div>
          <div
            style={{ borderColor: chrome.hairline }}
            className="flex items-center justify-between border-b pb-2.5 text-[13.5px]"
          >
            <span style={{ color: chrome.mutedColor }} className="tabular-nums">
            {meta.readCountLabel}
          </span>
            <span style={{ color: chrome.subtleColor }} className="text-[10.5px]">
              {meta.previewChromeTag}
            </span>
          </div>
          <WeChatPreviewInteractionBar chrome={chrome} locale={locale} variant="mobile" />
          {/* iOS Home Indicator */}
          <div className="flex justify-center pt-2 pb-1.5" aria-hidden="true">
            <div
              style={{ backgroundColor: chrome.subtleColor }}
              className="h-[4px] w-[124px] rounded-full opacity-55"
            />
          </div>
        </footer>
      </div>
    </div>
  );
}

/**
 * Pixel-faithful `mp.weixin.qq.com` / WeChat PC Official Account article layout:
 * - Authentic `#f5f5f5` (light) / `#111111` (dark) outer page canvas
 * - Centered `677px` white (`#ffffff` / `#191919`) sheet with `32px 40px` padding & hairline border
 * - Authentic `mp.weixin.qq.com` title/meta header (`原创` + `#576b95` account link + date/IP)
 * - Right-side floating "微信扫一扫关注该公众号" pure-local SVG QR widget when width permits
 * - Authentic PC bottom read/like bar
 */
export function WeChatPcArticleFrame({
  locale,
  darkMode,
  title,
  author,
  issueLabel,
  children,
}: WeChatArticleFrameProps) {
  const zh = locale === 'zh-CN';
  const chrome = useMemo(() => resolveWeChatChromePalette(darkMode), [darkMode]);
  const meta = useMemo(() => formatWeChatPublishMeta(locale), [locale]);
  const displayTitle = title.trim() || (zh ? '未命名公众号推文' : 'Untitled WeChat Article');
  const displayAccount = author.trim() || meta.defaultAccountName;
  const qrPayload = useMemo(() => buildWeChatPreviewQrPayload(displayAccount), [displayAccount]);

  return (
    <div
      data-testid="wechat-pc-frame"
      data-wechat-viewport="pc"
      data-wechat-theme-mode={chrome.mode}
      style={{
        backgroundColor: chrome.pcCanvasBg,
        fontFamily: WECHAT_AUTHENTIC_FONT_STACK,
      }}
      className="@container w-full min-w-0 rounded-xl px-2.5 pt-2.5 pb-6 transition-colors duration-200 sm:px-4 sm:pt-3"
    >
      {/* Subtle mp.weixin.qq.com Browser Address Chrome */}
      <div className="mx-auto mb-3 flex max-w-[839px] min-w-0 items-center justify-between gap-2 px-1">
        <div
          style={{
            backgroundColor: chrome.pcTopBarBg,
            borderColor: chrome.sheetBorder,
            color: chrome.pcTopBarText,
          }}
          className="inline-flex min-w-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px]"
        >
          <Lock className="size-2.5 shrink-0 opacity-75" />
          <span className="truncate font-mono text-[10.5px]">mp.weixin.qq.com</span>
        </div>
        <span style={{ color: chrome.subtleColor }} className="shrink-0 text-[10.5px]">
          {zh ? 'PC 端 677px 仿真布局' : 'PC 677px mp.weixin.qq.com layout'}
        </span>
      </div>

      {/* Centered 677px Sheet + Optional Right Floating QR Card */}
      <div className="mx-auto flex min-w-0 items-start justify-center gap-5">
        <div
          data-testid="wechat-pc-sheet"
          style={{
            width: 'min(100%, 677px)',
            backgroundColor: chrome.sheetBg,
            color: chrome.bodyColor,
            borderColor: chrome.sheetBorder,
          }}
          className="min-w-0 shrink-0 rounded-[4px] border px-5 py-6 shadow-[0_1px_4px_rgba(0,0,0,0.04)] transition-colors duration-200 @[540px]:px-[40px] @[540px]:py-[32px]"
        >
          {/* Authentic mp.weixin.qq.com Title & Meta Header */}
          <header className="mb-5">
            <h1
              style={{ color: chrome.titleColor }}
              className="text-[22px] font-bold leading-[1.4] tracking-[0.01em] break-words"
            >
              {displayTitle}
            </h1>
            <div className="mt-3 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[14.5px] leading-[1.4]">
              <span
                style={{
                  backgroundColor: chrome.originalBadgeBg,
                  color: chrome.originalBadgeText,
                }}
                className="inline-flex items-center rounded-[4px] px-1.5 py-[1px] text-[12px] font-normal"
              >
                {meta.originalBadge}
              </span>
              <span
                style={{ color: chrome.accountLinkColor }}
                className="font-medium"
              >
                {displayAccount}
              </span>
              <span style={{ color: chrome.mutedColor }} className="text-[14px]">
                {meta.publishDateIp}
              </span>
              {issueLabel && (
                <span style={{ color: chrome.subtleColor }} className="text-[12.5px]">
                  · {issueLabel}
                </span>
              )}
            </div>
          </header>

          {/* Article Body */}
          <article className="text-[16px] leading-[1.8]">
            {children}
          </article>

          {/* Authentic PC Bottom Read / Like Bar */}
          <footer
            style={{ borderColor: chrome.hairline }}
            className="mt-8 border-t pt-4"
          >
            <div style={{ color: chrome.subtleColor }} className="mb-3 text-[12.5px]">
              {meta.modifiedLabel}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-2.5">
                <span style={{ color: chrome.mutedColor }} className="text-[14px] tabular-nums">
                  {meta.readCountLabel}
                </span>
                <span style={{ color: chrome.subtleColor }} className="text-[11px]">
                  · {meta.previewChromeTag}
                </span>
              </div>
              <WeChatPreviewInteractionBar chrome={chrome} locale={locale} variant="pc" />
            </div>
          </footer>
        </div>

        {/* Optional Floating Right-Side "微信扫一扫关注该公众号" Widget (100% Pure Local SVG) */}
        <aside
          data-testid="wechat-pc-qr-widget"
          style={{
            backgroundColor: chrome.sheetBg,
            borderColor: chrome.sheetBorder,
          }}
          className="sticky top-4 hidden w-[142px] shrink-0 flex-col items-center rounded-[4px] border px-3 py-3.5 text-center shadow-[0_1px_4px_rgba(0,0,0,0.04)] @[880px]:flex"
        >
          <div className="rounded-[4px] bg-white p-1.5 shadow-[0_0_0_1px_rgba(0,0,0,0.05)]">
            <WeChatLocalQrIcon
              payload={qrPayload}
              fgColor={chrome.qrFg}
              bgColor={chrome.qrBg}
              sizePx={104}
            />
          </div>
          <div
            style={{ color: chrome.titleColor }}
            className="mt-2.5 text-[12px] font-medium leading-snug"
          >
            {meta.pcQrHeading}
          </div>
          <div
            style={{ color: chrome.mutedColor }}
            className="mt-0.5 text-[11.5px] leading-snug"
          >
            {meta.pcQrSubheading}
          </div>
          <div
            style={{ color: chrome.accountLinkColor }}
            className="mt-1.5 max-w-full truncate text-[11px] font-medium"
          >
            {displayAccount}
          </div>
          <div
            style={{ color: chrome.subtleColor }}
            className="mt-1 text-[9.5px]"
          >
            {meta.pcQrNote}
          </div>
        </aside>
      </div>
    </div>
  );
}

/**
 * Compact live character budget & block progress banner displayed while streaming
 * or in Split Construction mode so users see the `0 / 20,000` WeChat budget climb live.
 */
export function WeChatLiveBudgetStrip({
  budget,
  blockCount,
  maxDomDepth,
  isStreaming,
  locale,
  compact = false,
}: {
  budget: WeChatBudgetMeter;
  blockCount: number;
  maxDomDepth: number;
  isStreaming: boolean;
  locale: StudioLocale;
  compact?: boolean;
}) {
  const zh = locale === 'zh-CN';
  const barColorClass =
    budget.tone === 'danger'
      ? 'bg-destructive'
      : budget.tone === 'warning'
        ? 'bg-amber-500'
        : 'bg-emerald-500';

  return (
    <div
      data-testid="wechat-live-budget-strip"
      className={cn(
        'rounded-lg border border-border/70 bg-card/90',
        compact ? 'px-2.5 py-1.5' : 'px-3 py-2',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <div className="flex min-w-0 items-center gap-1.5 font-medium text-foreground tabular-nums">
          {isStreaming ? (
            <Loader2 className="size-3 shrink-0 animate-spin text-emerald-500" />
          ) : (
            <span className="size-2 shrink-0 rounded-full bg-emerald-500" />
          )}
          <span className="truncate">
            {isStreaming
              ? zh
                ? `实时施工中 · 已编排 ${blockCount} 个模块`
                : `Streaming · ${blockCount} block(s)`
              : zh
                ? `共 ${blockCount} 个模块`
                : `${blockCount} block(s)`}
          </span>
        </div>
        <div className="flex shrink-0 items-center gap-2 font-mono text-[10.5px] text-muted-foreground tabular-nums">
          <span>
            {zh ? `字符预算 ${budget.label}` : `Chars ${budget.label}`} ({budget.ratioPercent}%)
          </span>
          <span className="hidden sm:inline">·</span>
          <span className="hidden sm:inline">
            {zh ? `嵌套 ${maxDomDepth}/10` : `Depth ${maxDomDepth}/10`}
          </span>
        </div>
      </div>
      <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-muted">
        <div
          style={{ width: `${budget.ratioPercent}%` }}
          className={cn('h-full rounded-full transition-[width] duration-300', barColorClass)}
        />
      </div>
    </div>
  );
}

/**
 * Smooth entrance wrapper for newly streamed blocks (no jank on already-committed history).
 */
export function WeChatBlockEnterMotion({
  animateOnMount,
  children,
}: {
  animateOnMount: boolean;
  children: React.ReactNode;
}) {
  const [entered, setEntered] = useState(!animateOnMount);

  useEffect(() => {
    if (!animateOnMount || entered) return;
    const raf = requestAnimationFrame(() => setEntered(true));
    return () => cancelAnimationFrame(raf);
  }, [animateOnMount, entered]);

  return (
    <div
      className={cn(
        'transition-[opacity,transform] duration-300 ease-out',
        entered ? 'translate-y-0 opacity-100' : 'translate-y-2 opacity-0',
      )}
    >
      {children}
    </div>
  );
}

/**
 * Live streaming code pane showing either structured JSONL operations or compiled WeChat HTML
 * alongside the real-time `0 / 20,000` budget meter and sticky auto-follow.
 */
export function WeChatLiveCodePane({
  jsonlSource,
  compiledHtml,
  budget,
  blockCount,
  maxDomDepth,
  isStreaming,
  locale,
  sourceKind,
  onSourceKindChange,
}: {
  jsonlSource: WeChatLiveJsonlSource;
  compiledHtml: string;
  budget: WeChatBudgetMeter;
  blockCount: number;
  maxDomDepth: number;
  isStreaming: boolean;
  locale: StudioLocale;
  sourceKind: WeChatSourceViewKind;
  onSourceKindChange: (next: WeChatSourceViewKind) => void;
}) {
  const zh = locale === 'zh-CN';
  const codeScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: true,
    initialPinned: true,
    bottomThresholdPx: 28,
  });

  const opTone = (op: string | null) => {
    switch (op) {
      case 'begin':
      case 'meta':
        return 'bg-sky-500/15 text-sky-600 dark:text-sky-400';
      case 'commit':
        return 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400';
      case 'replace':
      case 'move':
      case 'remove':
        return 'bg-amber-500/15 text-amber-600 dark:text-amber-400';
      default:
        return 'bg-violet-500/15 text-violet-600 dark:text-violet-400';
    }
  };

  return (
    <div
      data-testid="wechat-live-code-pane"
      className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-xl border border-border/80 bg-background/95"
    >
      {/* Code Pane Toolbar + Live Budget Progress */}
      <div className="shrink-0 space-y-2 border-b border-border/70 bg-card/80 px-2.5 py-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="inline-flex min-w-0 rounded-lg border border-border/70 bg-muted/40 p-0.5 text-[10.5px]">
            <button
              type="button"
              onClick={() => onSourceKindChange('jsonl')}
              className={cn(
                'inline-flex cursor-pointer items-center gap-1 rounded-md px-2 py-0.5 font-medium transition-colors',
                sourceKind === 'jsonl'
                  ? 'bg-background text-foreground shadow-2xs'
                  : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <FileJson2 className="size-3" />
              <span>{zh ? 'JSONL 实时流' : 'JSONL Stream'}</span>
            </button>
            <button
              type="button"
              onClick={() => onSourceKindChange('html')}
              className={cn(
                'inline-flex cursor-pointer items-center gap-1 rounded-md px-2 py-0.5 font-medium transition-colors',
                sourceKind === 'html'
                  ? 'bg-background text-foreground shadow-2xs'
                  : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <Code2 className="size-3" />
              <span>{zh ? '编译 HTML' : 'Compiled HTML'}</span>
            </button>
          </div>

          <span className="shrink-0 font-mono text-[10px] text-muted-foreground tabular-nums">
            {sourceKind === 'jsonl'
              ? zh
                ? `${jsonlSource.totalLines} 行操作`
                : `${jsonlSource.totalLines} op line(s)`
              : `${budget.label} chars`}
          </span>
        </div>

        <WeChatLiveBudgetStrip
          budget={budget}
          blockCount={blockCount}
          maxDomDepth={maxDomDepth}
          isStreaming={isStreaming}
          locale={locale}
          compact
        />
      </div>

      {/* Live Sticky-Scroll Code Body */}
      <div
        ref={codeScroll.scrollRef}
        className="min-h-0 flex-1 overflow-auto p-2.5 font-mono text-[11px] leading-[1.6] text-foreground [scrollbar-gutter:stable]"
      >
        <div ref={codeScroll.contentRef} className="min-w-0">
          {sourceKind === 'jsonl' ? (
            jsonlSource.lines.length === 0 ? (
              <div className="py-6 text-center text-[11px] text-muted-foreground">
                {zh ? '等待 wechat-article JSONL 流输出…' : 'Waiting for wechat-article JSONL stream…'}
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
                            opTone(entry.op),
                          )}
                        >
                          {entry.op}
                          {entry.blockType ? `:${entry.blockType}` : ''}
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
              {compiledHtml}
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
