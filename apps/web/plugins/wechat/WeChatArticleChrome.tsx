import React, { useEffect, useMemo, useState } from 'react';
import {
  Bookmark,
  ChevronLeft,
  Heart,
  Loader2,
  MoreHorizontal,
  Share2,
  Sparkles,
  ThumbsUp,
} from 'lucide-react';
import { LiveCodeStreamPane } from '@/components/workspace/LiveCodeStreamPane';
import {
  AutoFitDeviceViewport,
  DesktopBrowserFrame,
  PhoneDeviceFrame,
  PreviewDotGridStage,
} from '@/components/workspace/PreviewDeviceFrames';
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
  fillViewport?: boolean;
  stickyScrollEnabled?: boolean;
  topSlot?: React.ReactNode;
  bottomSlot?: React.ReactNode;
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

/**
 * Interactive preview-only WeChat footer bar (like / share / save / wow).
 */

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
 * Pixel-faithful WeChat Official Account Mobile article chrome (`375px` iOS in-app reader)
 * mounted on Veronica's shared `PreviewDotGridStage` + Dynamic Island `PhoneDeviceFrame` (`CAP-05`).
 */
export function WeChatMobileArticleFrame({
  locale,
  darkMode,
  title,
  author,
  issueLabel,
  fillViewport = true,
  stickyScrollEnabled = false,
  topSlot,
  bottomSlot,
  children,
}: WeChatArticleFrameProps) {
  const zh = locale === 'zh-CN';
  const chrome = useMemo(() => resolveWeChatChromePalette(darkMode), [darkMode]);
  const meta = useMemo(() => formatWeChatPublishMeta(locale), [locale]);
  const displayTitle = title.trim() || (zh ? '未命名公众号推文' : 'Untitled WeChat Article');
  const displayAccount = author.trim() || meta.defaultAccountName;
  const innerScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: stickyScrollEnabled,
    initialPinned: true,
    bottomThresholdPx: 32,
  });

  return (
    <PreviewDotGridStage
      darkMode={darkMode}
      fillViewport={fillViewport}
      topSlot={topSlot}
      bottomSlot={bottomSlot}
    >
      <AutoFitDeviceViewport
        naturalWidth={395}
        naturalHeight={760}
        minScale={0.42}
        fitAxis={fillViewport ? 'both' : 'width'}
        locale={locale}
        darkMode={darkMode}
        dataTestId="wechat-mobile-autofit"
      >
        <PhoneDeviceFrame
          darkMode={darkMode}
          screenBg={chrome.sheetBg}
          statusBarFg={chrome.statusBarFg}
          screenWidthPx={375}
          fillContainer
          scrollRef={stickyScrollEnabled ? innerScroll.scrollRef : undefined}
          contentRef={stickyScrollEnabled ? innerScroll.contentRef : undefined}
          fontFamily={WECHAT_AUTHENTIC_FONT_STACK}
          dataTestId="wechat-mobile-frame"
          dataAttributes={{
            'data-wechat-viewport': 'mobile',
            'data-wechat-theme-mode': chrome.mode,
          }}
          topBar={
            <div
              style={{
                borderColor: chrome.hairline,
                color: chrome.statusBarFg,
                backgroundColor: chrome.sheetBg,
              }}
              className="flex h-[42px] items-center justify-between border-b px-3.5 select-none"
            >
              <div className="flex w-8 items-center opacity-85">
                <ChevronLeft className="size-5 stroke-[2]" />
              </div>
              <div
                style={{ color: chrome.titleColor }}
                className="max-w-[200px] truncate text-[14.5px] font-semibold tracking-tight"
              >
                {zh ? '公众号文章' : displayAccount}
              </div>
              <div className="flex w-8 items-center justify-end opacity-85">
                <MoreHorizontal className="size-5 stroke-[2]" />
              </div>
            </div>
          }
        >
          {/* Authentic WeChat Article Meta Header */}
          <header className="px-4 pt-4 pb-2">
            <h1
              style={{ color: chrome.titleColor }}
              className="text-[21px] font-bold leading-[1.38] tracking-[0.01em] break-words"
            >
              {displayTitle}
            </h1>
            <div className="mt-2.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[13.5px] leading-[1.4]">
              <span
                style={{
                  backgroundColor: chrome.originalBadgeBg,
                  color: chrome.originalBadgeText,
                }}
                className="inline-flex items-center rounded-[4px] px-1.5 py-[1px] text-[11px] font-normal"
              >
                {meta.originalBadge}
              </span>
              <span
                style={{ color: chrome.accountLinkColor }}
                className="font-medium"
              >
                {displayAccount}
              </span>
              <span style={{ color: chrome.mutedColor }} className="text-[13px]">
                {meta.publishDateIp}
              </span>
              {issueLabel && (
                <span style={{ color: chrome.subtleColor }} className="text-[11.5px]">
                  · {issueLabel}
                </span>
              )}
            </div>
          </header>

          {/* Authentic WeChat Body Surface (16px horizontal padding, 16px typography) */}
          <article
            style={{ color: chrome.bodyColor }}
            className="px-4 pt-2.5 pb-4 text-[15.5px] leading-[1.75]"
          >
            {children}
          </article>

          {/* Authentic WeChat Mobile Article Footer & Interaction Bar */}
          <footer className="px-4 pt-2 pb-4">
            <div style={{ color: chrome.subtleColor }} className="mb-3 text-[12px]">
              {meta.modifiedLabel}
            </div>
            <div
              style={{ borderColor: chrome.hairline }}
              className="flex items-center justify-between border-b pb-2.5 text-[13px]"
            >
              <span style={{ color: chrome.mutedColor }} className="tabular-nums">
                {meta.readCountLabel}
              </span>
              <span style={{ color: chrome.subtleColor }} className="text-[10.5px]">
                {meta.previewChromeTag}
              </span>
            </div>
            <WeChatPreviewInteractionBar chrome={chrome} locale={locale} variant="mobile" />
          </footer>
        </PhoneDeviceFrame>
      </AutoFitDeviceViewport>
    </PreviewDotGridStage>
  );
}

/**
 * Pixel-faithful `mp.weixin.qq.com` / WeChat PC Official Account article layout
 * mounted on Veronica's shared `PreviewDotGridStage` + `AutoFitDeviceViewport` + `DesktopBrowserFrame`:
 * - Clean macOS browser window (`mp.weixin.qq.com` rounded URL pill + neutral traffic dots)
 * - Centered `640px–677px` WeChat reading column with generous editorial breathing room
 * - Optional floating right-side "微信扫一扫关注该公众号" pure-local SVG QR widget when wide
 */
export function WeChatPcArticleFrame({
  locale,
  darkMode,
  title,
  author,
  issueLabel,
  fillViewport = true,
  stickyScrollEnabled = false,
  topSlot,
  bottomSlot,
  children,
}: WeChatArticleFrameProps) {
  const zh = locale === 'zh-CN';
  const chrome = useMemo(() => resolveWeChatChromePalette(darkMode), [darkMode]);
  const meta = useMemo(() => formatWeChatPublishMeta(locale), [locale]);
  const displayTitle = title.trim() || (zh ? '未命名公众号推文' : 'Untitled WeChat Article');
  const displayAccount = author.trim() || meta.defaultAccountName;
  const qrPayload = useMemo(() => buildWeChatPreviewQrPayload(displayAccount), [displayAccount]);
  const innerScroll = useStickyScroll<HTMLDivElement, HTMLDivElement>({
    enabled: stickyScrollEnabled,
    initialPinned: true,
    bottomThresholdPx: 32,
  });

  return (
    <PreviewDotGridStage
      darkMode={darkMode}
      fillViewport={fillViewport}
      topSlot={topSlot}
      bottomSlot={bottomSlot}
    >
      <AutoFitDeviceViewport
        naturalWidth={980}
        naturalHeight={660}
        minScale={0.38}
        fitAxis={fillViewport ? 'both' : 'width'}
        locale={locale}
        darkMode={darkMode}
        dataTestId="wechat-pc-autofit"
      >
        <DesktopBrowserFrame
          urlLabel="mp.weixin.qq.com"
          darkMode={darkMode}
          fillContainer
          scrollableBody
          scrollRef={stickyScrollEnabled ? innerScroll.scrollRef : undefined}
          contentRef={stickyScrollEnabled ? innerScroll.contentRef : undefined}
          dataTestId="wechat-pc-frame"
          dataAttributes={{
            'data-wechat-viewport': 'pc',
            'data-wechat-theme-mode': chrome.mode,
          }}
          bodyClassName="@container"
        >
          <div
            style={{
              backgroundColor: chrome.sheetBg,
              color: chrome.bodyColor,
              fontFamily: WECHAT_AUTHENTIC_FONT_STACK,
            }}
            className="flex min-h-full min-w-0 items-start justify-center gap-6 px-5 py-7 transition-colors duration-200 @[640px]:px-10 @[640px]:py-10"
          >
            <div
              data-testid="wechat-pc-sheet"
              style={{ width: 'min(100%, 677px)' }}
              className="min-w-0 shrink-0"
            >
              {/* Authentic mp.weixin.qq.com Title & Meta Header */}
              <header className="mb-6">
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
                backgroundColor: chrome.pcCanvasBg,
                borderColor: chrome.sheetBorder,
              }}
              className="sticky top-6 hidden w-[144px] shrink-0 flex-col items-center rounded-lg border px-3 py-3.5 text-center @[880px]:flex"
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
        </DesktopBrowserFrame>
      </AutoFitDeviceViewport>
    </PreviewDotGridStage>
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
 * Subtle one-shot entrance wrapper for newly streamed blocks (no vertical jump or remount flicker).
 */
export const WeChatBlockEnterMotion = React.memo(function WeChatBlockEnterMotion({
  animateOnMount,
  children,
}: {
  animateOnMount: boolean;
  children: React.ReactNode;
}) {
  const [entered, setEntered] = useState(!animateOnMount);

  useEffect(() => {
    if (!animateOnMount) {
      setEntered(true);
      return;
    }
    if (entered) return;
    const raf = requestAnimationFrame(() => setEntered(true));
    return () => cancelAnimationFrame(raf);
  }, [animateOnMount, entered]);

  return (
    <div
      className={cn(
        'transition-opacity duration-200 ease-out',
        entered || !animateOnMount ? 'opacity-100' : 'opacity-0',
      )}
    >
      {children}
    </div>
  );
});

/**
 * Live streaming code pane delegating to Veronica's shared `LiveCodeStreamPane` (CAP-05)
 * with the WeChat real-time `0 / 20,000` budget meter mounted in `headerExtra`.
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
  return (
    <LiveCodeStreamPane
      dataTestId="wechat-live-code-pane"
      jsonlSource={jsonlSource}
      locale={locale}
      isStreaming={isStreaming}
      activeTab={sourceKind === 'html' ? 'secondary' : 'jsonl'}
      onTabChange={(tab) => onSourceKindChange(tab === 'secondary' ? 'html' : 'jsonl')}
      secondarySource={compiledHtml}
      secondaryTabLabel={zh ? '编译 HTML' : 'Compiled HTML'}
      secondaryStatusLabel={`${budget.label} chars`}
      emptyJsonlMessage={zh ? '等待 wechat-article JSONL 流输出…' : 'Waiting for wechat-article JSONL stream…'}
      headerExtra={
        <WeChatLiveBudgetStrip
          budget={budget}
          blockCount={blockCount}
          maxDomDepth={maxDomDepth}
          isStreaming={isStreaming}
          locale={locale}
          compact
        />
      }
    />
  );
}
