import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Lock,
  Maximize2,
  MoreHorizontal,
  PencilLine,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;

/**
 * Domain-neutral studio preview chrome primitives:
 * - `computeAutoFitScale`: pure deterministic scale calculator for bounded/width-only viewports
 * - `AutoFitDeviceViewport`: ResizeObserver-backed auto-scaling stage with 1:1 inspection toggle
 * - `PreviewDotGridStage`: crisp architectural dotted-grid preview stage
 * - `PhoneDeviceFrame`: realistic Dynamic Island mobile hardware frame with pinned header/footer
 * - `DesktopBrowserFrame`: crisp macOS-style desktop browser window mockup with neutral traffic dots
 * - `PreviewLightboxModal`: full-screen zoomable slide/artifact lightbox with keyboard navigation
 *
 * Strictly domain-neutral with zero external image URLs and explicit CSS transition properties only.
 */

export interface AutoFitScaleOptions {
  availableWidth: number;
  availableHeight: number;
  naturalWidth: number;
  naturalHeight: number;
  minScale?: number;
  maxScale?: number;
  paddingX?: number;
  paddingY?: number;
  fitAxis?: 'both' | 'width';
}

export interface AutoFitScaleResult {
  scale: number;
  scaledWidth: number;
  scaledHeight: number;
  isScaledDown: boolean;
  percent: number;
}

export function computeAutoFitScale({
  availableWidth,
  availableHeight,
  naturalWidth,
  naturalHeight,
  minScale = 0.42,
  maxScale = 1,
  paddingX = 0,
  paddingY = 0,
  fitAxis = 'both',
}: AutoFitScaleOptions): AutoFitScaleResult {
  const natW = Math.max(1, naturalWidth);
  const natH = Math.max(1, naturalHeight);
  const safeMax = Math.max(0.1, maxScale);
  const safeMin = Math.max(0.1, Math.min(safeMax, minScale));
  const padX = Math.max(0, paddingX);
  const padY = Math.max(0, paddingY);

  const hasValidW = Number.isFinite(availableWidth) && availableWidth > 0;
  const hasValidH = Number.isFinite(availableHeight) && availableHeight > 0;

  if (!hasValidW || (fitAxis === 'both' && !hasValidH)) {
    const fallbackScale = Math.round(Math.min(1, safeMax) * 1000) / 1000;
    return {
      scale: fallbackScale,
      scaledWidth: Math.round(natW * fallbackScale),
      scaledHeight: Math.round(natH * fallbackScale),
      isScaledDown: fallbackScale < 0.995,
      percent: Math.round(fallbackScale * 100),
    };
  }

  const innerW = Math.max(1, availableWidth - padX);
  const innerH = fitAxis === 'both' ? Math.max(1, availableHeight - padY) : Number.POSITIVE_INFINITY;
  const rawScale = Math.min(safeMax, innerW / natW, innerH / natH);
  const clamped = Math.max(safeMin, Math.min(safeMax, rawScale));
  const scale = Math.round(clamped * 1000) / 1000;

  return {
    scale,
    scaledWidth: Math.round(natW * scale),
    scaledHeight: Math.round(natH * scale),
    isScaledDown: scale < 0.995,
    percent: Math.round(scale * 100),
  };
}

export interface AutoFitDeviceViewportProps {
  naturalWidth: number;
  naturalHeight: number;
  minScale?: number;
  maxScale?: number;
  paddingX?: number;
  paddingY?: number;
  fitAxis?: 'both' | 'width';
  locale?: 'zh-CN' | 'en';
  darkMode?: boolean;
  showZoomControl?: boolean;
  dataTestId?: string;
  className?: string;
  children: React.ReactNode;
}

/**
 * Observes the outer flex-bounded stage container (never the scaled inner surface) to avoid
 * ResizeObserver feedback loops, scales the natural device frame cleanly via CSS transform,
 * and exposes a subtle monochrome pill to toggle between Auto-Fit and 100% (1:1) inspection.
 */
export function AutoFitDeviceViewport({
  naturalWidth,
  naturalHeight,
  minScale = 0.42,
  maxScale = 1,
  paddingX = 16,
  paddingY = 16,
  fitAxis = 'both',
  locale = 'zh-CN',
  darkMode = false,
  showZoomControl = true,
  dataTestId,
  className,
  children,
}: AutoFitDeviceViewportProps) {
  const zh = locale === 'zh-CN';
  const measureRef = useRef<HTMLDivElement | null>(null);
  const [measured, setMeasured] = useState<{ width: number; height: number } | null>(null);
  const [zoomMode, setZoomMode] = useState<'fit' | 'actual'>('fit');

  // Reset to auto-fit whenever the natural target device geometry changes (e.g. Phone <-> PC)
  useEffect(() => {
    setZoomMode('fit');
  }, [naturalWidth, naturalHeight]);

  useIsomorphicLayoutEffect(() => {
    const node = measureRef.current;
    if (!node) return;

    const commitSize = (rawW: number, rawH: number) => {
      const nextW = Math.floor(rawW);
      const nextH = Math.floor(rawH);
      // Ignore zero/collapsed measurements (e.g. keepAlive inspector panel hidden via display:none)
      if (nextW < 16 || (fitAxis === 'both' && nextH < 16)) return;
      setMeasured((prev) => {
        if (prev && prev.width === nextW && prev.height === nextH) return prev;
        return { width: nextW, height: nextH };
      });
    };

    const rect = node.getBoundingClientRect();
    commitSize(rect.width, rect.height);

    if (typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry) return;
      const box = entry.contentRect;
      commitSize(box.width, box.height);
    });
    observer.observe(node);
    return () => observer.disconnect();
  }, [fitAxis]);

  const fit = useMemo(
    () =>
      computeAutoFitScale({
        availableWidth: measured?.width ?? 0,
        availableHeight: measured?.height ?? 0,
        naturalWidth,
        naturalHeight,
        minScale,
        maxScale,
        paddingX,
        paddingY,
        fitAxis,
      }),
    [measured, naturalWidth, naturalHeight, minScale, maxScale, paddingX, paddingY, fitAxis],
  );

  const activeScale = zoomMode === 'actual' ? 1 : fit.scale;
  const boxWidth = zoomMode === 'actual' ? Math.round(naturalWidth) : fit.scaledWidth;
  const boxHeight = zoomMode === 'actual' ? Math.round(naturalHeight) : fit.scaledHeight;

  const needsScroll =
    zoomMode === 'actual' ||
    (measured !== null &&
      (boxWidth > Math.max(1, measured.width - paddingX + 1) ||
        (fitAxis === 'both' && boxHeight > Math.max(1, measured.height - paddingY + 1))));

  const zoomToggleLabel =
    zoomMode === 'actual'
      ? zh
        ? '切换回自动适配缩放'
        : 'Switch back to auto-fit scale'
      : zh
        ? '切换到 100% 原始尺寸查看'
        : 'Inspect at 100% actual size';

  const zoomPill = showZoomControl ? (
    <button
      type="button"
      data-testid="device-viewport-zoom-toggle"
      aria-pressed={zoomMode === 'actual'}
      aria-label={zoomToggleLabel}
      title={zoomToggleLabel}
      onClick={() => setZoomMode((m) => (m === 'fit' ? 'actual' : 'fit'))}
      className={cn(
        'absolute top-1.5 right-1.5 z-20 inline-flex h-6 cursor-pointer items-center gap-1 rounded-full border px-2 font-mono text-[10px] font-medium tabular-nums shadow-2xs backdrop-blur-xs transition-colors',
        darkMode
          ? 'border-zinc-700/80 bg-zinc-900/90 text-zinc-300 hover:bg-zinc-800 hover:text-zinc-100'
          : 'border-zinc-200/90 bg-white/90 text-zinc-600 hover:bg-zinc-50 hover:text-zinc-900',
      )}
    >
      <span>{zoomMode === 'actual' ? '100%' : zh ? `适配 ${fit.percent}%` : `Fit ${fit.percent}%`}</span>
    </button>
  ) : null;

  const scaledDeviceBox = (
    <div
      data-testid="auto-fit-device-box"
      style={{
        width: `${boxWidth}px`,
        height: `${boxHeight}px`,
      }}
      className="relative m-auto shrink-0"
    >
      <div
        data-testid="auto-fit-device-surface"
        style={{
          width: `${naturalWidth}px`,
          height: `${naturalHeight}px`,
          transform: activeScale === 1 ? undefined : `scale(${activeScale})`,
          transformOrigin: 'top left',
        }}
      >
        {children}
      </div>
    </div>
  );

  if (fitAxis === 'width') {
    return (
      <div
        ref={measureRef}
        data-testid={dataTestId ?? 'auto-fit-device-viewport'}
        data-fit-scale={String(activeScale)}
        data-zoom-mode={zoomMode}
        className={cn(
          'relative flex w-full min-w-0 py-1',
          needsScroll ? 'overflow-x-auto' : 'overflow-hidden',
          className,
        )}
      >
        {zoomPill}
        {scaledDeviceBox}
      </div>
    );
  }

  return (
    <div
      ref={measureRef}
      data-testid={dataTestId ?? 'auto-fit-device-viewport'}
      data-fit-scale={String(activeScale)}
      data-zoom-mode={zoomMode}
      className={cn('relative flex min-h-0 min-w-0 w-full flex-1 overflow-hidden', className)}
    >
      {zoomPill}
      <div
        className={cn(
          'absolute inset-0 flex p-2',
          needsScroll ? 'overflow-auto' : 'overflow-hidden',
        )}
      >
        {scaledDeviceBox}
      </div>
    </div>
  );
}

export function PreviewDotGridStage({
  darkMode = false,
  fillViewport = false,
  topSlot,
  bottomSlot,
  className,
  children,
}: {
  darkMode?: boolean;
  fillViewport?: boolean;
  topSlot?: React.ReactNode;
  bottomSlot?: React.ReactNode;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      data-testid="preview-dot-grid-stage"
      style={{
        backgroundColor: darkMode ? '#111114' : '#f7f7f5',
        backgroundImage: darkMode
          ? 'radial-gradient(rgba(255,255,255,0.09) 1px, transparent 1px)'
          : 'radial-gradient(rgba(0,0,0,0.11) 1px, transparent 1px)',
        backgroundSize: '18px 18px',
      }}
      className={cn(
        'flex w-full min-w-0 flex-col items-center rounded-xl transition-colors duration-200',
        fillViewport
          ? 'h-full min-h-0 flex-1 gap-2 overflow-hidden px-2.5 py-2.5 sm:px-3.5 sm:py-3'
          : 'gap-3 px-3 py-4 sm:px-5 sm:py-5',
        className,
      )}
    >
      {topSlot && <div className="flex w-full shrink-0 min-w-0 justify-center">{topSlot}</div>}
      <div
        className={cn(
          'flex w-full min-w-0 justify-center',
          fillViewport && 'min-h-0 flex-1 flex-col items-center',
        )}
      >
        {children}
      </div>
      {bottomSlot && <div className="flex w-full shrink-0 min-w-0 justify-center">{bottomSlot}</div>}
    </div>
  );
}

/** Crisp inline SVG iOS Dynamic Island status bar (zero external assets). */
function DynamicIslandStatusBar({
  fgColor,
  bgColor,
}: {
  fgColor: string;
  bgColor: string;
}) {
  return (
    <div
      style={{ color: fgColor, backgroundColor: bgColor }}
      className="relative flex h-[42px] shrink-0 items-center justify-between px-6 pt-1 text-[12px] font-semibold tracking-tight select-none"
      aria-hidden="true"
    >
      <span className="tabular-nums">9:41</span>
      {/* Dynamic Island pill with subtle lens reflection */}
      <div className="pointer-events-none absolute top-[9px] left-1/2 flex h-[24px] w-[88px] -translate-x-1/2 items-center justify-end rounded-full bg-[#09090b] pr-2.5 shadow-[inset_0_0_0_0.5px_rgba(255,255,255,0.08)]">
        <span className="size-[8px] rounded-full bg-[#151a2e] ring-1 ring-white/10" />
      </div>
      <div className="flex items-center gap-1.5">
        <svg width="15" height="10" viewBox="0 0 16 11" fill="currentColor" className="block">
          <rect x="0" y="7" width="2.4" height="4" rx="0.7" />
          <rect x="4.2" y="5" width="2.4" height="6" rx="0.7" />
          <rect x="8.4" y="2.8" width="2.4" height="8.2" rx="0.7" />
          <rect x="12.6" y="0.5" width="2.4" height="10.5" rx="0.7" />
        </svg>
        <svg
          width="13"
          height="10"
          viewBox="0 0 16 12"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          className="block"
        >
          <path d="M1.5 4.2C4.9 1.1 11.1 1.1 14.5 4.2" />
          <path d="M4.1 7.1C6.2 5.2 9.8 5.2 11.9 7.1" />
          <circle cx="8" cy="10.1" r="1.1" fill="currentColor" stroke="none" />
        </svg>
        <svg width="21" height="10" viewBox="0 0 24 12" fill="none" className="block">
          <rect
            x="0.75"
            y="1"
            width="19.5"
            height="10"
            rx="2.4"
            stroke="currentColor"
            strokeWidth="1.2"
            opacity="0.65"
          />
          <rect x="2.4" y="2.6" width="15.2" height="6.8" rx="1.2" fill="currentColor" />
          <path d="M21.5 4.2v3.6a1.4 1.4 0 0 0 0-3.6Z" fill="currentColor" opacity="0.65" />
        </svg>
      </div>
    </div>
  );
}

export function PhoneDeviceFrame({
  darkMode = false,
  screenBg,
  statusBarFg,
  screenWidthPx = 368,
  screenHeightCss = 'min(74vh, 690px)',
  autoHeight = false,
  fillContainer = false,
  scrollableBody = true,
  scrollRef,
  contentRef,
  topBar,
  bottomBar,
  dataTestId,
  dataAttributes,
  fontFamily,
  children,
}: {
  darkMode?: boolean;
  screenBg?: string;
  statusBarFg?: string;
  screenWidthPx?: number;
  screenHeightCss?: string;
  autoHeight?: boolean;
  fillContainer?: boolean;
  scrollableBody?: boolean;
  scrollRef?: React.Ref<HTMLDivElement>;
  contentRef?: React.Ref<HTMLDivElement>;
  topBar?: React.ReactNode;
  bottomBar?: React.ReactNode;
  dataTestId?: string;
  dataAttributes?: Record<string, string>;
  fontFamily?: string;
  children: React.ReactNode;
}) {
  const resolvedBg = screenBg ?? (darkMode ? '#141416' : '#ffffff');
  const resolvedFg = statusBarFg ?? (darkMode ? '#f4f4f5' : '#18181b');

  return (
    <div
      style={fillContainer ? undefined : { width: `min(100%, ${screenWidthPx + 18}px)` }}
      className={cn(
        'relative mx-auto shrink-0 px-[2px] py-1 select-none',
        fillContainer && 'flex h-full w-full flex-col',
      )}
    >
      {/* Left hardware buttons silhouette (action + volume up/down) */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute top-[96px] -left-[1px] h-[22px] w-[3px] rounded-l-sm bg-[#2a2a2f] dark:bg-[#3f3f46]"
      />
      <span
        aria-hidden="true"
        className="pointer-events-none absolute top-[134px] -left-[1px] h-[42px] w-[3px] rounded-l-sm bg-[#2a2a2f] dark:bg-[#3f3f46]"
      />
      <span
        aria-hidden="true"
        className="pointer-events-none absolute top-[186px] -left-[1px] h-[42px] w-[3px] rounded-l-sm bg-[#2a2a2f] dark:bg-[#3f3f46]"
      />
      {/* Right hardware power button silhouette */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute top-[154px] -right-[1px] h-[60px] w-[3px] rounded-r-sm bg-[#2a2a2f] dark:bg-[#3f3f46]"
      />

      {/* Matte outer metallic shell + glass bezel */}
      <div
        className={cn(
          'rounded-[44px] p-[8px] transition-colors duration-200',
          fillContainer && 'flex min-h-0 flex-1 flex-col',
          darkMode
            ? 'bg-[#202024] shadow-[0_22px_54px_-14px_rgba(0,0,0,0.65),inset_0_0_0_1px_rgba(255,255,255,0.12)]'
            : 'bg-[#1b1b1e] shadow-[0_22px_50px_-14px_rgba(0,0,0,0.32),inset_0_0_0_1px_rgba(255,255,255,0.16)]',
        )}
      >
        <div
          data-testid={dataTestId ?? 'phone-device-screen'}
          {...dataAttributes}
          style={{
            backgroundColor: resolvedBg,
            color: resolvedFg,
            fontFamily,
            ...(fillContainer || autoHeight ? {} : { height: screenHeightCss }),
          }}
          className={cn(
            'flex min-w-0 flex-col overflow-hidden rounded-[36px] ring-1 ring-black/15 select-text',
            fillContainer && 'min-h-0 flex-1',
          )}
        >
          <DynamicIslandStatusBar fgColor={resolvedFg} bgColor={resolvedBg} />
          {topBar && <div className="shrink-0">{topBar}</div>}
          <div
            ref={scrollRef}
            className={cn(
              'min-h-0 min-w-0 flex-1',
              !scrollableBody
                ? 'flex flex-col overflow-hidden'
                : autoHeight
                  ? ''
                  : 'overflow-y-auto overscroll-contain [scrollbar-width:thin]',
            )}
          >
            <div
              ref={contentRef}
              className={cn('min-w-0', !scrollableBody && 'flex min-h-0 flex-1 flex-col')}
            >
              {children}
            </div>
          </div>
          {bottomBar && <div className="shrink-0">{bottomBar}</div>}
          {/* Authentic iOS Home Indicator */}
          <div
            style={{ backgroundColor: resolvedBg }}
            className="flex shrink-0 justify-center pt-1.5 pb-2"
            aria-hidden="true"
          >
            <div
              style={{ backgroundColor: resolvedFg }}
              className="h-[4px] w-[118px] rounded-full opacity-25"
            />
          </div>
        </div>
      </div>
    </div>
  );
}

export function DesktopBrowserFrame({
  urlLabel,
  darkMode = false,
  maxWidthPx = 1040,
  fillContainer = false,
  scrollableBody = false,
  scrollRef,
  contentRef,
  rightExtra,
  dataTestId,
  dataAttributes,
  bodyClassName,
  children,
}: {
  urlLabel: string;
  darkMode?: boolean;
  maxWidthPx?: number;
  fillContainer?: boolean;
  scrollableBody?: boolean;
  scrollRef?: React.Ref<HTMLDivElement>;
  contentRef?: React.Ref<HTMLDivElement>;
  rightExtra?: React.ReactNode;
  dataTestId?: string;
  dataAttributes?: Record<string, string>;
  bodyClassName?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      data-testid={dataTestId ?? 'desktop-browser-frame'}
      {...dataAttributes}
      style={fillContainer ? undefined : { maxWidth: `${maxWidthPx}px` }}
      className={cn(
        'w-full min-w-0 overflow-hidden rounded-[14px] border transition-colors duration-200',
        fillContainer && 'flex h-full flex-col',
        darkMode
          ? 'border-zinc-800 bg-[#18181b] shadow-[0_14px_40px_-12px_rgba(0,0,0,0.55)]'
          : 'border-zinc-200/90 bg-white shadow-[0_12px_36px_-12px_rgba(0,0,0,0.12)]',
      )}
    >
      {/* Clean neutral macOS browser chrome bar */}
      <div
        className={cn(
          'flex h-[42px] shrink-0 items-center justify-between gap-3 border-b px-4 select-none',
          darkMode ? 'border-zinc-800 bg-[#1c1c20]' : 'border-zinc-200/80 bg-[#fbfbfa]',
        )}
      >
        {/* 3 calm neutral monochrome window buttons */}
        <div className="flex w-[56px] shrink-0 items-center gap-1.5" aria-hidden="true">
          <span
            className={cn(
              'size-2.5 rounded-full',
              darkMode ? 'bg-zinc-700' : 'bg-zinc-300',
            )}
          />
          <span
            className={cn(
              'size-2.5 rounded-full',
              darkMode ? 'bg-zinc-700' : 'bg-zinc-300',
            )}
          />
          <span
            className={cn(
              'size-2.5 rounded-full',
              darkMode ? 'bg-zinc-700' : 'bg-zinc-300',
            )}
          />
        </div>

        {/* Centered rounded URL address pill */}
        <div
          className={cn(
            'flex h-[28px] min-w-0 max-w-[360px] flex-1 items-center justify-center gap-1.5 rounded-full border px-3 text-[11.5px]',
            darkMode
              ? 'border-zinc-700/80 bg-[#141417] text-zinc-400'
              : 'border-zinc-200/90 bg-white text-zinc-500',
          )}
        >
          <Lock className="size-3 shrink-0 opacity-65" />
          <span className="truncate font-mono text-[11px]">{urlLabel}</span>
        </div>

        {/* Right slot or subtle overflow dots */}
        <div className="flex w-[56px] shrink-0 items-center justify-end gap-1.5">
          {rightExtra ?? (
            <MoreHorizontal
              className={cn('size-4', darkMode ? 'text-zinc-500' : 'text-zinc-400')}
              aria-hidden="true"
            />
          )}
        </div>
      </div>

      {/* Browser viewport body */}
      <div
        ref={scrollRef}
        className={cn(
          'min-w-0',
          fillContainer && 'min-h-0 flex-1',
          fillContainer &&
            (scrollableBody
              ? 'overflow-y-auto overscroll-contain [scrollbar-width:thin]'
              : 'flex flex-col overflow-hidden'),
          bodyClassName,
        )}
      >
        <div
          ref={contentRef}
          className={cn(
            'min-w-0',
            fillContainer && !scrollableBody && 'flex min-h-0 flex-1 flex-col',
          )}
        >
          {children}
        </div>
      </div>
    </div>
  );
}

export function PreviewLightboxModal({
  open,
  title,
  currentIndex,
  totalCount,
  darkMode = false,
  editLabel,
  restoreFocusRef,
  onEditCurrent,
  onClose,
  onSelectIndex,
  renderCurrent,
  renderThumbnail,
}: {
  open: boolean;
  title: string;
  currentIndex: number;
  totalCount: number;
  darkMode?: boolean;
  editLabel?: string;
  restoreFocusRef?: React.RefObject<HTMLElement | null>;
  onEditCurrent?: () => void;
  onClose: () => void;
  onSelectIndex: (nextIndex: number) => void;
  renderCurrent: () => React.ReactNode;
  renderThumbnail?: (index: number, active: boolean) => React.ReactNode;
}) {
  const [zoomPct, setZoomPct] = useState(100);
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);
  const restoreFocusTargetRef = useRef<React.RefObject<HTMLElement | null> | undefined>(restoreFocusRef);
  restoreFocusTargetRef.current = restoreFocusRef;

  useEffect(() => {
    if (!open) return;
    setZoomPct(100);
  }, [open, currentIndex]);

  // Manage modal focus entry, Tab focus trapping, and clean focus restoration on close
  useEffect(() => {
    if (!open) return;
    previousFocusRef.current =
      typeof document !== 'undefined' && document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    closeBtnRef.current?.focus();
    return () => {
      const prev = previousFocusRef.current;
      previousFocusRef.current = null;
      if (prev && prev.isConnected) {
        prev.focus();
      } else {
        const fallback = restoreFocusTargetRef.current?.current ?? null;
        if (fallback && fallback.isConnected) {
          fallback.focus();
        }
      }
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      // Never hijack OS/browser zoom or navigation shortcuts (Cmd/Ctrl/Alt modifiers)
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Tab' && dialogRef.current) {
        const focusables = Array.from(
          dialogRef.current.querySelectorAll<HTMLElement>(
            'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
          ),
        );
        if (focusables.length > 0) {
          const first = focusables[0];
          const last = focusables[focusables.length - 1];
          const activeEl = typeof document !== 'undefined' ? document.activeElement : null;
          if (!activeEl || !dialogRef.current.contains(activeEl)) {
            e.preventDefault();
            (e.shiftKey ? last : first).focus();
          } else if (e.shiftKey && activeEl === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && activeEl === last) {
            e.preventDefault();
            first.focus();
          }
        }
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      } else if (e.key === 'ArrowLeft' && currentIndex > 0) {
        e.preventDefault();
        onSelectIndex(currentIndex - 1);
      } else if (e.key === 'ArrowRight' && currentIndex < totalCount - 1) {
        e.preventDefault();
        onSelectIndex(currentIndex + 1);
      } else if (e.key === '+' || e.key === '=') {
        e.preventDefault();
        setZoomPct((z) => Math.min(200, z + 20));
      } else if (e.key === '-') {
        e.preventDefault();
        setZoomPct((z) => Math.max(60, z - 20));
      } else if (e.key === '0') {
        e.preventDefault();
        setZoomPct(100);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, currentIndex, totalCount, onClose, onSelectIndex]);

  if (!open || totalCount <= 0) return null;

  return (
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-label={title}
      tabIndex={-1}
      data-testid="preview-lightbox-modal"
      style={{
        backgroundColor: darkMode ? '#111114' : '#f7f7f5',
        backgroundImage: darkMode
          ? 'radial-gradient(rgba(255,255,255,0.09) 1px, transparent 1px)'
          : 'radial-gradient(rgba(0,0,0,0.11) 1px, transparent 1px)',
        backgroundSize: '18px 18px',
      }}
      className="fixed inset-0 z-50 flex flex-col"
    >
      {/* Top Lightbox Controls Bar */}
      <div
        className={cn(
          'flex h-[52px] shrink-0 items-center justify-between gap-3 border-b px-4',
          darkMode
            ? 'border-zinc-800 bg-[#18181b]/95 text-zinc-100'
            : 'border-zinc-200/80 bg-white/95 text-zinc-900',
        )}
      >
        <div className="min-w-0 flex-1 truncate text-xs font-medium">{title}</div>

        {/* Center Zoom Pill */}
        <div
          className={cn(
            'inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-1 text-xs tabular-nums',
            darkMode ? 'border-zinc-700 bg-zinc-900' : 'border-zinc-200 bg-white shadow-2xs',
          )}
        >
          <button
            type="button"
            aria-label="Zoom out"
            onClick={() => setZoomPct((z) => Math.max(60, z - 20))}
            className="cursor-pointer rounded-full p-1 hover:bg-muted"
          >
            <ZoomOut className="size-3.5" />
          </button>
          <span className="w-11 text-center font-mono text-[11px]">{zoomPct}%</span>
          <button
            type="button"
            aria-label="Zoom in"
            onClick={() => setZoomPct((z) => Math.min(200, z + 20))}
            className="cursor-pointer rounded-full p-1 hover:bg-muted"
          >
            <ZoomIn className="size-3.5" />
          </button>
          <button
            type="button"
            aria-label="Reset zoom"
            onClick={() => setZoomPct(100)}
            className="cursor-pointer rounded-full p-1 hover:bg-muted"
          >
            <Maximize2 className="size-3" />
          </button>
        </div>

        {/* Right Edit / Counter / Close */}
        <div className="flex flex-1 items-center justify-end gap-2">
          {onEditCurrent && editLabel && (
            <button
              type="button"
              onClick={() => {
                onClose();
                onEditCurrent();
              }}
              className={cn(
                'inline-flex h-7 cursor-pointer items-center gap-1 rounded-full border px-3 text-xs font-medium transition-colors',
                darkMode
                  ? 'border-zinc-700 bg-zinc-800 text-zinc-100 hover:bg-zinc-700'
                  : 'border-zinc-200 bg-white text-zinc-800 hover:bg-zinc-50',
              )}
            >
              <PencilLine className="size-3" />
              <span>{editLabel}</span>
            </button>
          )}
          <span className="font-mono text-xs tabular-nums text-muted-foreground">
            {currentIndex + 1} / {totalCount}
          </span>
          <button
            ref={closeBtnRef}
            type="button"
            aria-label="Close preview lightbox"
            onClick={onClose}
            className="inline-flex size-8 cursor-pointer items-center justify-center rounded-full border border-border bg-background text-foreground hover:bg-muted"
          >
            <X className="size-4" />
          </button>
        </div>
      </div>

      {/* Center Zoomable Stage + Prev/Next Arrows (m-auto preserves top/left reachability when zoomed) */}
      <div className="relative flex min-h-0 flex-1 overflow-auto p-6">
        {totalCount > 1 && (
          <button
            type="button"
            aria-label="Previous item"
            disabled={currentIndex <= 0}
            onClick={() => onSelectIndex(currentIndex - 1)}
            className="fixed top-1/2 left-5 z-10 flex size-10 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border border-border bg-background/95 text-foreground shadow-md transition-opacity hover:bg-muted disabled:pointer-events-none disabled:opacity-25"
          >
            <ChevronLeft className="size-5" />
          </button>
        )}

        <div
          style={{
            width: `calc(min(82vw, 460px) * ${zoomPct / 100})`,
          }}
          className="m-auto shrink-0 overflow-hidden rounded-xl shadow-[0_24px_60px_-14px_rgba(0,0,0,0.28)] transition-[width] duration-150"
        >
          {renderCurrent()}
        </div>

        {totalCount > 1 && (
          <button
            type="button"
            aria-label="Next item"
            disabled={currentIndex >= totalCount - 1}
            onClick={() => onSelectIndex(currentIndex + 1)}
            className="fixed top-1/2 right-5 z-10 flex size-10 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border border-border bg-background/95 text-foreground shadow-md transition-opacity hover:bg-muted disabled:pointer-events-none disabled:opacity-25"
          >
            <ChevronRight className="size-5" />
          </button>
        )}
      </div>

      {/* Optional Bottom Centered Thumbnail Strip */}
      {renderThumbnail && totalCount > 1 && (
        <div
          className={cn(
            'flex shrink-0 items-center justify-center border-t px-4 py-2.5',
            darkMode ? 'border-zinc-800 bg-[#18181b]/95' : 'border-zinc-200/80 bg-white/95',
          )}
        >
          <div className="flex max-w-full gap-2 overflow-x-auto py-0.5">
            {Array.from({ length: totalCount }, (_, idx) => {
              const active = idx === currentIndex;
              return (
                <button
                  key={idx}
                  type="button"
                  onClick={() => onSelectIndex(idx)}
                  className={cn(
                    'w-[48px] shrink-0 cursor-pointer overflow-hidden rounded-md border transition-opacity',
                    active
                      ? 'border-foreground opacity-100 ring-2 ring-foreground/30'
                      : 'border-border/80 opacity-65 hover:opacity-100',
                  )}
                >
                  {renderThumbnail(idx, active)}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
