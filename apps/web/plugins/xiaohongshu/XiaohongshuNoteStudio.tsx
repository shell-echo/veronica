'use client';

/**
 * Authentic Xiaohongshu Interactive Note Live Studio (`XiaohongshuNoteStudio`).
 *
 * Reuses Veronica platform primitives:
 *  - CAP-04: `reduceStructuredDocumentSnapshots` via `./reducer`
 *  - CAP-05: `LiveCanvasShell`, `LiveCanvasEmptyState`, `LocalQrHandoffModal`, `qrSvg.ts`,
 *            `htmlCompileUtils.ts` (`copyPlainTextToClipboard`, `triggerTextFileDownload`,
 *            `sanitizeDownloadSlug`, `buildSafeDownloadableHtmlDocument`)
 *  - CAP-14: Governed session ZIP bundle fallback (`POST /api/tenant/agent/sessions/{sid}/artifacts/bundle.zip`)
 *            with honest offline fallback when confirmed server binary deliveries are not present.
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  Download,
  Heart,
  Loader2,
  MessageCircle,
  Package,
  PencilLine,
  QrCode,
  Share2,
  Star,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  LiveCanvasEmptyState,
  LiveCanvasShell,
} from '@/components/workspace/LiveCanvasShell';
import {
  LocalQrHandoffModal,
  type HandoffLifecycleState,
} from '@/components/workspace/LocalQrHandoffModal';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import {
  copyPlainTextToClipboard,
  sanitizeDownloadSlug,
  triggerTextFileDownload,
  utf8ByteLength,
} from '@/lib/workspace/htmlCompileUtils';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import { isPrivateOrLocalHandoffHost } from '@/lib/workspace/qrSvg';
import type { StudioPluginHost } from '@/lib/workspace/studioPluginHost';
import { useStickyScroll } from '@/lib/workspace/useStickyScroll';
import type { StudioLocale } from '@/plugins/registry';
import {
  XiaohongshuCardLiveView,
  renderAllXiaohongshuSlideSvgs,
} from './cardRenderer';
import {
  XIAOHONGSHU_NOTE_LANGUAGE,
  XIAOHONGSHU_THEMES,
  XIAOHONGSHU_THEME_IDS,
  describeXiaohongshuCardLabel,
  formatXiaohongshuPlainText,
  type XiaohongshuCard,
  type XiaohongshuNoteAst,
  type XiaohongshuThemeId,
} from './noteSchema';
import {
  computeXiaohongshuNoteScopeKey,
  reduceXiaohongshuSnapshots,
} from './reducer';
import {
  validateXiaohongshuExport,
  validateXiaohongshuNote,
  validateXiaohongshuSingleSlideExport,
} from './validator';

export { computeXiaohongshuNoteScopeKey };

type StudioViewMode = 'preview' | 'split' | 'source';
type DeviceLayout = 'mobile' | 'pc';
type SourceSubTab = 'jsonl' | 'svg';

export interface XiaohongshuNoteStudioProps {
  snapshots: readonly LiveArtifactSnapshot[];
  locale: StudioLocale;
  host?: StudioPluginHost;
  /** Optional externally resolved server handoff URL (e.g. `/p/<token>` on current origin). */
  sessionHandoffUrl?: string;
}

function resolveAuthorInitial(author: string): string {
  const clean = author.trim();
  if (!clean) return '红';
  return Array.from(clean)[0] || '红';
}

function resolveMetaDateLocation(ast: XiaohongshuNoteAst, zh: boolean): string {
  const datePart = ast.meta.publishDate?.trim() || (zh ? '编辑于 2026-12-30' : 'Edited 2026-12-30');
  const locPart = ast.meta.location?.trim() || (zh ? '上海' : 'Shanghai');
  const prefixedDate =
    zh && !datePart.startsWith('编辑于') && !datePart.startsWith('发布于')
      ? `编辑于 ${datePart}`
      : datePart;
  return `${prefixedDate} · ${locPart}`;
}

function buildHandoffSessionUrl(sessionId: string | undefined, explicitUrl?: string): string {
  if (explicitUrl && explicitUrl.trim()) {
    return explicitUrl.trim();
  }
  if (typeof window === 'undefined') {
    return '';
  }
  const origin = window.location.origin;
  if (sessionId && sessionId.trim()) {
    const candidate = `${origin}/workspace?session=${encodeURIComponent(sessionId.trim())}`;
    // Stay safely within ISO/IEC 18004 V10 local QR UTF-8 byte capacity (213 bytes)
    if (utf8ByteLength(candidate) <= 200) return candidate;
  }
  return origin;
}

export function XiaohongshuNoteStudio({
  snapshots,
  locale,
  host,
  sessionHandoffUrl,
}: XiaohongshuNoteStudioProps) {
  const zh = locale === 'zh-CN';
  const state = useMemo(() => reduceXiaohongshuSnapshots(snapshots), [snapshots]);
  const baseAst = state.activeAst;

  const noteScopeKey = useMemo(
    () => computeXiaohongshuNoteScopeKey(host?.view, baseAst?.noteId, snapshots),
    [host?.view?.sessionId, baseAst?.noteId, snapshots],
  );

  const [mode, setMode] = useState<StudioViewMode>('preview');
  const [device, setDevice] = useState<DeviceLayout>('mobile');
  const [darkMode, setDarkMode] = useState(false);
  const [sourceTab, setSourceTab] = useState<SourceSubTab>('jsonl');
  const [themeOverride, setThemeOverride] = useState<XiaohongshuThemeId | null>(null);
  const [activeSlideIndex, setActiveSlideIndex] = useState(0);
  const [userPinnedSlide, setUserPinnedSlide] = useState(false);

  // Interactive preview-only social counters (authentic Xiaohongshu feel)
  const [followed, setFollowed] = useState(false);
  const [liked, setLiked] = useState(false);
  const [collected, setCollected] = useState(false);
  const [copiedCopy, setCopiedCopy] = useState(false);

  // Local QR & CAP-14 handoff modal state
  const [handoffOpen, setHandoffOpen] = useState(false);
  const [handoffBusy, setHandoffBusy] = useState(false);
  const [handoffUrl, setHandoffUrl] = useState('');
  const [handoffExpiresAt, setHandoffExpiresAt] = useState(() => Math.floor(Date.now() / 1000) + 900);
  const [handoffStatus, setHandoffStatus] = useState<HandoffLifecycleState>('ready');

  const touchStartXRef = useRef<number | null>(null);
  const copiedTimerRef = useRef<number | null>(null);
  const scopeRef = useRef(noteScopeKey);
  scopeRef.current = noteScopeKey;

  useEffect(() => {
    if (copiedTimerRef.current !== null) {
      window.clearTimeout(copiedTimerRef.current);
      copiedTimerRef.current = null;
    }
    setThemeOverride(null);
    setActiveSlideIndex(0);
    setUserPinnedSlide(false);
    setFollowed(false);
    setLiked(false);
    setCollected(false);
    setCopiedCopy(false);
    setHandoffOpen(false);
    setHandoffStatus('ready');
  }, [noteScopeKey]);

  useEffect(() => {
    return () => {
      if (copiedTimerRef.current !== null) {
        window.clearTimeout(copiedTimerRef.current);
        copiedTimerRef.current = null;
      }
    };
  }, []);

  const effectiveAst: XiaohongshuNoteAst | null = useMemo(() => {
    if (!baseAst) return null;
    if (!themeOverride) return baseAst;
    return { ...baseAst, theme: themeOverride };
  }, [baseAst, themeOverride]);

  const isStreaming = state.status === 'streaming' || state.status === 'commit_received';
  const canExportCommitted =
    state.status === 'committed' && !state.hasConflict && state.committed !== null;

  // Follow newly arriving cards automatically during streaming unless user manually navigated
  useEffect(() => {
    if (!effectiveAst || effectiveAst.cards.length === 0) {
      setActiveSlideIndex(0);
      return;
    }
    const maxIdx = effectiveAst.cards.length - 1;
    if (isStreaming && !userPinnedSlide) {
      setActiveSlideIndex(maxIdx);
    } else if (activeSlideIndex > maxIdx) {
      setActiveSlideIndex(maxIdx);
    }
  }, [effectiveAst?.cards.length, isStreaming, userPinnedSlide, activeSlideIndex]);

  const slideSvgs = useMemo(
    () => (effectiveAst ? renderAllXiaohongshuSlideSvgs(effectiveAst) : []),
    [effectiveAst],
  );

  const report = useMemo(
    () =>
      effectiveAst
        ? validateXiaohongshuNote(effectiveAst, {
            slideSvgs,
            requireTitle: !isStreaming,
          })
        : null,
    [effectiveAst, slideSvgs, isStreaming],
  );

  const exportGate = useMemo(
    () => (effectiveAst && canExportCommitted ? validateXiaohongshuExport(effectiveAst, slideSvgs) : null),
    [effectiveAst, slideSvgs, canExportCommitted],
  );

  const latestRawJsonl = useMemo(() => {
    const matching = snapshots.filter((s) => s.language === XIAOHONGSHU_NOTE_LANGUAGE);
    if (matching.length === 0) return '';
    return matching[matching.length - 1].rawContent;
  }, [snapshots]);

  const jsonlStreamScroll = useStickyScroll<HTMLDivElement, HTMLPreElement>({
    enabled: mode === 'split' || (mode === 'source' && sourceTab === 'jsonl'),
    initialPinned: true,
    bottomThresholdPx: 32,
  });

  const safeSlideIdx =
    effectiveAst && effectiveAst.cards.length > 0
      ? Math.max(0, Math.min(activeSlideIndex, effectiveAst.cards.length - 1))
      : 0;
  const activeCard = effectiveAst?.cards[safeSlideIdx] ?? null;
  const hasForbiddenMarkup = Boolean(
    report?.issues.some((i) => i.ruleId === 'xhs.safety.no_raw_html_or_script'),
  );
  const singleSlideExportGate = useMemo(
    () =>
      effectiveAst && canExportCommitted && slideSvgs[safeSlideIdx]
        ? validateXiaohongshuSingleSlideExport(effectiveAst, slideSvgs[safeSlideIdx])
        : null,
    [effectiveAst, canExportCommitted, slideSvgs, safeSlideIdx],
  );

  const selectSlide = useCallback((idx: number, total: number) => {
    const bounded = Math.max(0, Math.min(idx, Math.max(0, total - 1)));
    setActiveSlideIndex(bounded);
    setUserPinnedSlide(true);
  }, []);

  const stepSlide = useCallback(
    (delta: number) => {
      if (!effectiveAst || effectiveAst.cards.length === 0) return;
      const next = Math.max(0, Math.min(effectiveAst.cards.length - 1, safeSlideIdx + delta));
      setActiveSlideIndex(next);
      setUserPinnedSlide(true);
    },
    [effectiveAst, safeSlideIdx],
  );

  const handleCopyCaptionAndTags = async () => {
    if (!effectiveAst) return;
    if (report && report.issues.some((i) => i.ruleId === 'xhs.safety.no_raw_html_or_script')) {
      toast.error(zh ? '检测到禁用脚本或裸 HTML，已阻止复制。' : 'Blocked copy due to forbidden markup.');
      return;
    }
    const text = formatXiaohongshuPlainText(effectiveAst);
    const startScope = scopeRef.current;
    const ok = await copyPlainTextToClipboard(text);
    if (scopeRef.current !== startScope) return;
    if (ok) {
      if (copiedTimerRef.current !== null) {
        window.clearTimeout(copiedTimerRef.current);
      }
      setCopiedCopy(true);
      copiedTimerRef.current = window.setTimeout(() => {
        setCopiedCopy(false);
        copiedTimerRef.current = null;
      }, 2000);
      toast.success(zh ? '已复制小红书标题、正文与话题标签' : 'Copied Xiaohongshu title, caption & hashtags');
    } else {
      toast.error(zh ? '无法访问剪贴板，请改用导出按钮' : 'Clipboard unavailable');
    }
  };

  const handleDownloadActiveSvg = () => {
    if (!effectiveAst || !activeCard) return;
    if (!canExportCommitted) {
      toast.error(zh ? '请待笔记完成有效提交后再下载卡片 SVG。' : 'Wait for commit before downloading.');
      return;
    }
    if (hasForbiddenMarkup || (exportGate !== null && !exportGate.safe)) {
      toast.error(
        zh
          ? '笔记包含禁用脚本/裸 HTML 或未通过小红书合规门禁，已阻止导出。'
          : 'Export blocked: note failed compliance or safety gate.',
      );
      return;
    }
    const svg = slideSvgs[safeSlideIdx] ?? '';
    const gate = validateXiaohongshuSingleSlideExport(effectiveAst, svg);
    if (!gate.safe) {
      toast.error(
        zh
          ? `卡片 SVG 安全校验未通过：${gate.reasons.join(', ')}`
          : `Slide SVG blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }
    const slug = sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note');
    const num = String(safeSlideIdx + 1).padStart(2, '0');
    triggerTextFileDownload(`${slug}-slide-${num}.svg`, svg, 'image/svg+xml;charset=utf-8');
    toast.success(zh ? `已下载第 ${safeSlideIdx + 1} 张 3:4 卡片 SVG` : `Downloaded slide ${safeSlideIdx + 1} SVG`);
  };

  const handleDownloadFullBundle = useCallback(() => {
    if (!effectiveAst || !canExportCommitted) {
      toast.error(zh ? '请待笔记完成有效提交后再下载全套卡片与文案。' : 'Wait for commit before exporting.');
      return;
    }
    const gate = validateXiaohongshuExport(effectiveAst, slideSvgs);
    if (!gate.safe || !gate.bundleHtml) {
      toast.error(
        zh
          ? `合规或安全校验未通过：${gate.reasons.join(', ')}`
          : `Export blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }
    const slug = sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note');
    triggerTextFileDownload(`${slug}-xiaohongshu-pack.html`, gate.bundleHtml, 'text/html;charset=utf-8');
    toast.success(
      zh
        ? `已下载全套 ${effectiveAst.cards.length} 张 3:4 卡片 + 文案离线包`
        : `Downloaded all ${effectiveAst.cards.length} cards + caption bundle`,
    );
  }, [effectiveAst, canExportCommitted, slideSvgs, zh]);

  const handleOpenMobileHandoff = async () => {
    if (!effectiveAst) return;
    const sessionId = host?.view.sessionId;
    const resolvedUrl = buildHandoffSessionUrl(sessionId, sessionHandoffUrl);
    setHandoffUrl(resolvedUrl);
    setHandoffExpiresAt(Math.floor(Date.now() / 1000) + 900);
    setHandoffStatus(resolvedUrl ? 'handoff_issued' : 'ready');
    setHandoffOpen(true);

    // Check real session handoff metadata (read-only GET) if a live session is attached
    if (sessionId && !sessionHandoffUrl) {
      try {
        const res = await fetch(
          `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/handoffs`,
          { method: 'GET', credentials: 'same-origin', cache: 'no-store' },
        );
        if (res.ok && scopeRef.current === noteScopeKey) {
          const data = (await res.json().catch(() => ({}))) as {
            handoffs?: Array<{ status?: string; expires_at?: number }>;
          };
          const active = Array.isArray(data.handoffs)
            ? data.handoffs.find((h) => h.status === 'active' || h.status === 'handoff_issued')
            : null;
          if (active && typeof active.expires_at === 'number' && active.expires_at > Date.now() / 1000) {
            setHandoffExpiresAt(active.expires_at);
            setHandoffStatus('handoff_issued');
          }
        }
      } catch {
        // Keep real local Studio URL without fabricating external links
      }
    }
  };

  const handleCap14ZipFallback = async () => {
    if (!effectiveAst) return;
    const sessionId = host?.view.sessionId;
    const availableRevisionIds = (host?.view.deliveries ?? [])
      .filter((d) => d.status === 'available' && d.acceptance === 'passed' && d.revisionId)
      .map((d) => d.revisionId)
      .slice(0, 18);

    // Attempt governed CAP-14 server ZIP bundle when available server ArtifactDeliveries exist
    if (sessionId && availableRevisionIds.length > 0) {
      setHandoffBusy(true);
      try {
        const res = await fetch(
          `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/artifacts/bundle.zip`,
          {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json; charset=utf-8' },
            body: JSON.stringify({
              revision_ids: availableRevisionIds,
              bundle_name: sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note'),
              companion_text: formatXiaohongshuPlainText(effectiveAst),
              companion_filename: 'caption.txt',
              include_manifest: true,
            }),
          },
        );
        const ct = (res.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
        if (res.ok && ct === 'application/zip') {
          const blob = await res.blob();
          const url = URL.createObjectURL(blob);
          try {
            const a = document.createElement('a');
            a.href = url;
            a.download = `${sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note')}.zip`;
            a.click();
          } finally {
            URL.revokeObjectURL(url);
          }
          toast.success(zh ? '已下载受治理 ZIP 交付包' : 'Downloaded governed ZIP bundle');
          setHandoffBusy(false);
          return;
        }
      } catch {
        // Fall through cleanly to offline validated HTML+SVG+caption export
      } finally {
        setHandoffBusy(false);
      }
    }

    // Honest local fallback when no server binary deliveries exist or BFF requires elevated session
    handleDownloadFullBundle();
  };

  const handlePrefillCardEdit = (card: XiaohongshuCard, idx: number) => {
    if (!host || !canExportCommitted || !effectiveAst) return;
    const prompt = zh
      ? `请基于 noteId="${effectiveAst.noteId}"（当前 baseRevision=${effectiveAst.revision}），仅使用 replace 局部修改第 ${idx + 1} 张卡片 "${card.id}"（${card.type}），保持其余卡片不变并输出完整替换字段与 commit：\n修改要求：`
      : `Update only slide ${idx + 1} ("${card.id}", ${card.type}) of noteId="${effectiveAst.noteId}" (baseRevision=${effectiveAst.revision}) via replace and commit:\nRequested change: `;
    host.actions.prefillComposer(prompt);
    toast.info(
      zh
        ? `已将第 ${idx + 1} 张卡片（${card.id}）的定点改稿提示填入输入框`
        : `Prefilled targeted edit prompt for slide ${idx + 1} (${card.id})`,
    );
  };

  if (!effectiveAst || !report) {
    return (
      <LiveCanvasEmptyState
        title={zh ? '小红书互动图文画布已就绪' : 'Xiaohongshu Live Studio Ready'}
        description={
          zh
            ? '在左侧输入 /xhs 及种草或干货主题，生成过程中将在这里实时渲染 3:4 轮播卡片、手机/PC 双端小红书真实界面与规范体检。'
            : 'Run /xhs in chat to stream 3:4 slide cards live with authentic Mobile/PC Xiaohongshu previews and compliance checks.'
        }
      />
    );
  }

  const authorName = effectiveAst.meta.author || (zh ? '小红书灵感笔记' : 'RED Creator');
  const authorInitial = resolveAuthorInitial(authorName);
  const dateLocationLine = resolveMetaDateLocation(effectiveAst, zh);
  const likesText = effectiveAst.meta.likesLabel || (liked ? '1281' : '1280');
  const collectsText = effectiveAst.meta.collectsLabel || (collected ? '865' : '864');
  const commentsText = effectiveAst.meta.commentsLabel || '328';

  const bodyRatio = Math.min(
    100,
    Math.round((report.metrics.bodyChars / report.metrics.maxBodyChars) * 100),
  );
  const alertMessage = state.hasConflict
    ? state.conflictDetail
    : state.diagnostics.length > 0
      ? zh
        ? `流式解析记录到 ${state.diagnostics.length} 条诊断，已保留所有合法卡片。`
        : `${state.diagnostics.length} stream diagnostic(s); valid cards preserved.`
      : null;

  const isLocalHost =
    typeof window !== 'undefined' ? isPrivateOrLocalHandoffHost(window.location.origin) : false;

  const renderCarouselStage = (variant: 'mobile' | 'pc') => {
    const total = effectiveAst.cards.length;
    return (
      <div
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'ArrowLeft') {
            e.preventDefault();
            stepSlide(-1);
          } else if (e.key === 'ArrowRight') {
            e.preventDefault();
            stepSlide(1);
          }
        }}
        className={cn(
          'group/stage relative w-full overflow-hidden focus:outline-none',
          variant === 'pc'
            ? darkMode
              ? 'flex h-full flex-col justify-center bg-[#0d0d0f]'
              : 'flex h-full flex-col justify-center bg-[#f3f3f5]'
            : darkMode
              ? 'bg-[#0d0d0f]'
              : 'bg-[#f6f6f7]',
        )}
        onTouchStart={(e) => {
          touchStartXRef.current = e.touches[0]?.clientX ?? null;
        }}
        onTouchEnd={(e) => {
          const startX = touchStartXRef.current;
          touchStartXRef.current = null;
          if (startX === null) return;
          const endX = e.changedTouches[0]?.clientX ?? startX;
          const dx = endX - startX;
          if (Math.abs(dx) >= 36) {
            stepSlide(dx < 0 ? 1 : -1);
          }
        }}
      >
        {/* Full-bleed 3:4 slide */}
        <div className="relative w-full">
          {activeCard ? (
            <div key={`${noteScopeKey}::${activeCard.id}::${safeSlideIdx}`} className="transition-opacity duration-200">
              <XiaohongshuCardLiveView
                card={activeCard}
                themeId={effectiveAst.theme}
                slideIndex={safeSlideIdx}
                totalSlides={total}
                meta={effectiveAst.meta}
                isHighlighted={isStreaming && activeCard.id === state.lastUpdatedCardId}
              />
            </div>
          ) : (
            <div className="flex aspect-[3/4] w-full flex-col items-center justify-center gap-2 p-6 text-center text-xs text-muted-foreground">
              <Loader2 className="size-5 animate-spin text-[#ff2442]" />
              <span>{zh ? '正在绘制首张 3:4 封面卡片…' : 'Composing first 3:4 slide card…'}</span>
            </div>
          )}

          {/* Top-right Xiaohongshu counter badge (e.g. 1/6) */}
          {total > 0 && (
            <div
              data-testid="xhs-slide-counter"
              className="pointer-events-none absolute top-3 right-3 z-20 rounded-full bg-black/55 px-2.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-white backdrop-blur-xs"
            >
              {safeSlideIdx + 1}/{total}
            </div>
          )}

          {/* Live streaming indicator pill */}
          {isStreaming && (
            <div className="pointer-events-none absolute top-3 left-3 z-20 inline-flex items-center gap-1 rounded-full bg-[#ff2442]/90 px-2 py-0.5 text-[10px] font-semibold tabular-nums text-white shadow-xs">
              <Loader2 className="size-2.5 animate-spin" />
              <span>{zh ? `生成中 · ${total}张` : `LIVE · ${total}`}</span>
            </div>
          )}

          {/* Left / Right tap zones & navigation buttons */}
          {total > 1 && (
            <>
              <button
                type="button"
                aria-label={zh ? '上一张卡片' : 'Previous slide'}
                disabled={safeSlideIdx <= 0}
                onClick={() => stepSlide(-1)}
                className={cn(
                  'absolute top-1/2 left-2 z-20 flex size-8 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white backdrop-blur-xs transition-opacity disabled:pointer-events-none disabled:opacity-0',
                  variant === 'pc' ? 'opacity-0 group-hover/stage:opacity-100 focus:opacity-100' : 'opacity-80 hover:opacity-100',
                )}
              >
                <ChevronLeft className="size-4" />
              </button>
              <button
                type="button"
                aria-label={zh ? '下一张卡片' : 'Next slide'}
                disabled={safeSlideIdx >= total - 1}
                onClick={() => stepSlide(1)}
                className={cn(
                  'absolute top-1/2 right-2 z-20 flex size-8 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white backdrop-blur-xs transition-opacity disabled:pointer-events-none disabled:opacity-0',
                  variant === 'pc' ? 'opacity-0 group-hover/stage:opacity-100 focus:opacity-100' : 'opacity-80 hover:opacity-100',
                )}
              >
                <ChevronRight className="size-4" />
              </button>
            </>
          )}
        </div>

        {/* Pagination dots (PC overlay bottom / Mobile underneath) */}
        {total > 1 && variant === 'pc' && (
          <div className="flex items-center justify-center gap-1.5 py-2.5">
            {effectiveAst.cards.map((card, idx) => (
              <button
                key={card.id}
                type="button"
                aria-label={`${zh ? '跳转到第' : 'Slide'} ${idx + 1}`}
                onClick={() => selectSlide(idx, total)}
                className={cn(
                  'cursor-pointer rounded-full transition-colors',
                  idx === safeSlideIdx
                    ? 'h-1.5 w-4 bg-[#ff2442]'
                    : darkMode
                      ? 'size-1.5 bg-zinc-600 hover:bg-zinc-400'
                      : 'size-1.5 bg-zinc-300 hover:bg-zinc-400',
                )}
              />
            ))}
          </div>
        )}
      </div>
    );
  };

  const renderHashtags = () => {
    if (effectiveAst.meta.hashtags.length === 0) return null;
    return (
      <div className="mt-2.5 flex flex-wrap gap-x-2 gap-y-1">
        {effectiveAst.meta.hashtags.map((tag, idx) => (
          <button
            key={`${tag}-${idx}`}
            type="button"
            onClick={() => {
              void copyPlainTextToClipboard(`#${tag}`);
              toast.info(zh ? `已复制话题 #${tag}` : `Copied #${tag}`);
            }}
            style={{ color: darkMode ? '#7ea8ec' : '#13386c' }}
            className="cursor-pointer text-[14px] font-medium hover:underline"
          >
            #{tag}
          </button>
        ))}
      </div>
    );
  };

  const renderMobileNotePreview = () => (
    <div
      data-testid="xhs-mobile-preview"
      style={{ width: 'min(100%, 375px)' }}
      className={cn(
        'mx-auto flex shrink-0 flex-col overflow-hidden rounded-[26px] border shadow-lg transition-colors',
        darkMode
          ? 'border-zinc-800 bg-[#121212] text-[#f2f2f2]'
          : 'border-zinc-200/90 bg-white text-[#222222]',
      )}
    >
      {/* Authentic Xiaohongshu Mobile App Top Bar */}
      <div
        className={cn(
          'flex items-center justify-between gap-2 border-b px-3 py-2.5',
          darkMode ? 'border-zinc-800/90 bg-[#121212]' : 'border-zinc-100 bg-white',
        )}
      >
        <div className="flex min-w-0 items-center gap-2">
          <ChevronLeft className={cn('size-5 shrink-0', darkMode ? 'text-zinc-200' : 'text-zinc-700')} />
          <div className="flex size-7 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#ff2442] to-[#ff6b81] text-[12px] font-bold text-white shadow-2xs">
            {authorInitial}
          </div>
          <span className="truncate text-[13.5px] font-semibold">{authorName}</span>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={() => setFollowed((v) => !v)}
            className={cn(
              'cursor-pointer rounded-full px-3 py-1 text-[11.5px] font-semibold transition-colors',
              followed
                ? darkMode
                  ? 'border border-zinc-700 bg-zinc-800 text-zinc-300'
                  : 'border border-zinc-200 bg-zinc-100 text-zinc-600'
                : 'bg-[#ff2442] text-white hover:bg-[#e61e3a]',
            )}
          >
            {followed ? (zh ? '已关注' : 'Following') : zh ? '关注' : 'Follow'}
          </button>
          <Share2 className={cn('size-4', darkMode ? 'text-zinc-300' : 'text-zinc-600')} />
        </div>
      </div>

      {/* Authentic 3:4 Full-Bleed Swipeable Carousel */}
      {renderCarouselStage('mobile')}

      {/* Red Active Pagination Dots Underneath */}
      {effectiveAst.cards.length > 1 && (
        <div className="flex items-center justify-center gap-1.5 pt-2.5 pb-1">
          {effectiveAst.cards.map((card, idx) => (
            <button
              key={card.id}
              type="button"
              aria-label={`${zh ? '第' : 'Slide'} ${idx + 1}`}
              onClick={() => selectSlide(idx, effectiveAst.cards.length)}
              className={cn(
                'cursor-pointer rounded-full transition-colors',
                idx === safeSlideIdx
                  ? 'h-1.5 w-3.5 bg-[#ff2442]'
                  : darkMode
                    ? 'size-1.5 bg-zinc-700'
                    : 'size-1.5 bg-zinc-300',
              )}
            />
          ))}
        </div>
      )}

      {/* Authentic Mobile Note Text Region */}
      <div className="px-3.5 pt-2.5 pb-4">
        <h1 className="text-[17px] font-bold leading-[1.42] tracking-tight">
          {effectiveAst.meta.title || (zh ? '未命名小红书笔记' : 'Untitled Note')}
        </h1>
        {effectiveAst.meta.body && (
          <p
            className={cn(
              'mt-2 whitespace-pre-wrap break-words text-[15px] leading-[1.65]',
              darkMode ? 'text-[#e2e2e6]' : 'text-[#333333]',
            )}
          >
            {effectiveAst.meta.body}
          </p>
        )}
        {renderHashtags()}
        <div
          className={cn(
            'mt-3 text-[12px]',
            darkMode ? 'text-zinc-500' : 'text-[#999999]',
          )}
        >
          {dateLocationLine}
        </div>
      </div>

      {/* Authentic Mobile Bottom Sticky Bar */}
      <div
        className={cn(
          'flex items-center gap-2.5 border-t px-3 py-2.5',
          darkMode ? 'border-zinc-800 bg-[#161618]' : 'border-zinc-100 bg-white',
        )}
      >
        <div
          className={cn(
            'flex min-w-0 flex-1 items-center rounded-full px-3 py-1.5 text-[12px]',
            darkMode ? 'bg-[#252529] text-zinc-400' : 'bg-[#f4f4f6] text-[#999999]',
          )}
        >
          <span className="truncate">{zh ? '说点什么...' : 'Say something...'}</span>
        </div>
        <button
          type="button"
          onClick={() => setLiked((v) => !v)}
          className="flex shrink-0 cursor-pointer items-center gap-1 text-[11.5px] tabular-nums"
        >
          <Heart
            className={cn(
              'size-4.5 transition-colors',
              liked ? 'fill-[#ff2442] text-[#ff2442]' : darkMode ? 'text-zinc-300' : 'text-zinc-700',
            )}
          />
          <span className={darkMode ? 'text-zinc-300' : 'text-zinc-700'}>{likesText}</span>
        </button>
        <button
          type="button"
          onClick={() => setCollected((v) => !v)}
          className="flex shrink-0 cursor-pointer items-center gap-1 text-[11.5px] tabular-nums"
        >
          <Star
            className={cn(
              'size-4.5 transition-colors',
              collected ? 'fill-[#ffb800] text-[#ffb800]' : darkMode ? 'text-zinc-300' : 'text-zinc-700',
            )}
          />
          <span className={darkMode ? 'text-zinc-300' : 'text-zinc-700'}>{collectsText}</span>
        </button>
        <div className="flex shrink-0 items-center gap-1 text-[11.5px] tabular-nums">
          <MessageCircle className={cn('size-4.5', darkMode ? 'text-zinc-300' : 'text-zinc-700')} />
          <span className={darkMode ? 'text-zinc-300' : 'text-zinc-700'}>{commentsText}</span>
        </div>
      </div>
    </div>
  );

  const renderPcWebNotePreview = () => (
    <div
      data-testid="xhs-pc-preview"
      className={cn(
        'w-full shrink-0 overflow-x-auto rounded-2xl p-3 [scrollbar-gutter:stable] sm:p-4',
        darkMode ? 'bg-[#121212]' : 'bg-[#f7f7f7]',
      )}
    >
      <div
        className={cn(
          'mx-auto grid min-w-[660px] max-w-[900px] grid-cols-[55%_45%] overflow-hidden rounded-2xl border shadow-md',
          darkMode
            ? 'border-zinc-800 bg-[#18181b] text-[#f2f2f2]'
            : 'border-zinc-200/80 bg-white text-[#222222]',
        )}
      >
        {/* Left Column (~55%): 3:4 Visual Slide Stage */}
        <div className={cn('min-w-0 border-r', darkMode ? 'border-zinc-800' : 'border-zinc-100')}>
          {renderCarouselStage('pc')}
        </div>

        {/* Right Column (~45%): Sticky Author Bar + Scrollable Note & Comments + Sticky Engagement Bar */}
        <div className="flex max-h-[580px] min-h-0 min-w-0 flex-col">
          {/* Sticky Top Author Bar */}
          <div
            className={cn(
              'flex shrink-0 items-center justify-between gap-2 border-b px-4 py-3',
              darkMode ? 'border-zinc-800 bg-[#18181b]' : 'border-zinc-100 bg-white',
            )}
          >
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex size-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#ff2442] to-[#ff6b81] text-[13px] font-bold text-white">
                {authorInitial}
              </div>
              <span className="truncate text-[14px] font-semibold">{authorName}</span>
            </div>
            <button
              type="button"
              onClick={() => setFollowed((v) => !v)}
              className={cn(
                'shrink-0 cursor-pointer rounded-full px-3.5 py-1 text-[12px] font-semibold transition-colors',
                followed
                  ? darkMode
                    ? 'border border-zinc-700 bg-zinc-800 text-zinc-300'
                    : 'border border-zinc-200 bg-zinc-100 text-zinc-600'
                  : 'bg-[#ff2442] text-white hover:bg-[#e61e3a]',
              )}
            >
              {followed ? (zh ? '已关注' : 'Following') : zh ? '关注' : 'Follow'}
            </button>
          </div>

          {/* Independently Scrollable Middle Area */}
          <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3.5 [scrollbar-gutter:stable]">
            <h1 className="text-[18px] font-bold leading-[1.42] tracking-tight">
              {effectiveAst.meta.title || (zh ? '未命名小红书笔记' : 'Untitled Note')}
            </h1>
            {effectiveAst.meta.body && (
              <p
                className={cn(
                  'mt-2.5 whitespace-pre-wrap break-words text-[14.5px] leading-[1.68]',
                  darkMode ? 'text-[#e2e2e6]' : 'text-[#333333]',
                )}
              >
                {effectiveAst.meta.body}
              </p>
            )}
            {renderHashtags()}
            <div className={cn('mt-3 text-[12px]', darkMode ? 'text-zinc-500' : 'text-[#999999]')}>
              {dateLocationLine}
            </div>

            {/* Subtle Divider + Comment Preview Section */}
            <div className={cn('mt-4 border-t pt-3.5', darkMode ? 'border-zinc-800' : 'border-zinc-100')}>
              <div className={cn('mb-3 text-[12px] font-medium', darkMode ? 'text-zinc-400' : 'text-zinc-500')}>
                {zh ? `共 ${commentsText} 条评论` : `${commentsText} comments`}
              </div>
              <div className="space-y-3 text-[12.5px]">
                <div className="flex items-start gap-2">
                  <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-rose-500/15 text-[10px] font-bold text-[#ff2442]">
                    小
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className={cn('text-[11.5px]', darkMode ? 'text-zinc-400' : 'text-zinc-500')}>
                      {zh ? '灵感收藏家' : 'Reader'}
                    </div>
                    <p className={cn('mt-0.5 leading-snug', darkMode ? 'text-zinc-200' : 'text-zinc-700')}>
                      {zh ? '排版太清晰了，马住慢慢看！' : 'Super crisp slides, bookmarked!'}
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-2">
                  <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-amber-500/15 text-[10px] font-bold text-amber-600 dark:text-amber-400">
                    薯
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className={cn('text-[11.5px]', darkMode ? 'text-zinc-400' : 'text-zinc-500')}>
                      {zh ? '笔记搭子' : 'Creator'}
                    </div>
                    <p className={cn('mt-0.5 leading-snug', darkMode ? 'text-zinc-200' : 'text-zinc-700')}>
                      {zh ? '求更新下一期干货卡片～' : 'Looking forward to the next carousel!'}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Sticky Bottom Engagement Bar */}
          <div
            className={cn(
              'shrink-0 space-y-2.5 border-t px-4 py-3',
              darkMode ? 'border-zinc-800 bg-[#18181b]' : 'border-zinc-100 bg-white',
            )}
          >
            <div className="flex items-center justify-between text-[12px] tabular-nums">
              <div className="flex items-center gap-4">
                <button
                  type="button"
                  onClick={() => setLiked((v) => !v)}
                  className="flex cursor-pointer items-center gap-1"
                >
                  <Heart
                    className={cn(
                      'size-4.5',
                      liked ? 'fill-[#ff2442] text-[#ff2442]' : darkMode ? 'text-zinc-300' : 'text-zinc-700',
                    )}
                  />
                  <span>{likesText}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setCollected((v) => !v)}
                  className="flex cursor-pointer items-center gap-1"
                >
                  <Star
                    className={cn(
                      'size-4.5',
                      collected ? 'fill-[#ffb800] text-[#ffb800]' : darkMode ? 'text-zinc-300' : 'text-zinc-700',
                    )}
                  />
                  <span>{collectsText}</span>
                </button>
                <span className="flex items-center gap-1">
                  <MessageCircle className={cn('size-4.5', darkMode ? 'text-zinc-300' : 'text-zinc-700')} />
                  <span>{commentsText}</span>
                </span>
              </div>
              <Share2 className={cn('size-4', darkMode ? 'text-zinc-400' : 'text-zinc-500')} />
            </div>
            <div
              className={cn(
                'rounded-full px-3.5 py-1.5 text-[12px]',
                darkMode ? 'bg-[#252529] text-zinc-400' : 'bg-[#f4f4f6] text-[#999999]',
              )}
            >
              {zh ? '说点什么...' : 'Add a comment...'}
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderThumbnailStrip = () => {
    if (effectiveAst.cards.length === 0) return null;
    return (
      <div className="mt-3 w-full max-w-[900px] min-w-0">
        <div className="mb-1.5 flex items-center justify-between gap-2 text-[11px] tabular-nums text-muted-foreground">
          <span>
            {zh
              ? `卡片缩略图（${safeSlideIdx + 1}/${effectiveAst.cards.length} · 3:4 竖版）`
              : `Slides (${safeSlideIdx + 1}/${effectiveAst.cards.length} · 3:4)`}
          </span>
          {host && canExportCommitted && activeCard && (
            <button
              type="button"
              onClick={() => handlePrefillCardEdit(activeCard, safeSlideIdx)}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-border bg-background px-2 py-0.5 text-[10.5px] text-muted-foreground hover:text-foreground"
            >
              <PencilLine className="size-2.5" />
              <span>{zh ? `定点微调第 ${safeSlideIdx + 1} 张` : `Edit slide ${safeSlideIdx + 1}`}</span>
            </button>
          )}
        </div>
        <div className="flex gap-2 overflow-x-auto pb-1">
          {effectiveAst.cards.map((card, idx) => {
            const active = idx === safeSlideIdx;
            const streamingThis = isStreaming && card.id === state.lastUpdatedCardId;
            return (
              <button
                key={card.id}
                type="button"
                onClick={() => selectSlide(idx, effectiveAst.cards.length)}
                className={cn(
                  'group relative w-[68px] shrink-0 cursor-pointer overflow-hidden rounded-lg border text-left transition-opacity',
                  active
                    ? 'border-[#ff2442] ring-2 ring-[#ff2442]/35'
                    : 'border-border/80 opacity-80 hover:opacity-100',
                )}
              >
                <XiaohongshuCardLiveView
                  card={card}
                  themeId={effectiveAst.theme}
                  slideIndex={idx}
                  totalSlides={effectiveAst.cards.length}
                  meta={effectiveAst.meta}
                  compact
                  isHighlighted={streamingThis}
                />
                <div className="truncate bg-background/95 px-1 py-0.5 text-center text-[9px] font-medium text-muted-foreground">
                  {String(idx + 1).padStart(2, '0')} · {describeXiaohongshuCardLabel(card, locale)}
                </div>
              </button>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <>
      <LiveCanvasShell<StudioViewMode>
        locale={locale}
        status={state.status}
        revisionLabel={zh ? `已提交 v${effectiveAst.revision}` : `v${effectiveAst.revision}`}
        itemCount={effectiveAst.cards.length}
        stickyScrollEnabled={false}
        useStageScrollWrapper={mode === 'preview'}
        toolbarLeftExtra={
          <div className="flex min-w-0 items-center gap-1.5">
            <select
              aria-label={zh ? '切换卡片主题' : 'Card Theme'}
              value={effectiveAst.theme}
              onChange={(e) => setThemeOverride(e.target.value as XiaohongshuThemeId)}
              className="h-6 rounded-md border border-border bg-background px-1.5 text-[11px] text-foreground outline-none"
            >
              {XIAOHONGSHU_THEME_IDS.map((tid) => (
                <option key={tid} value={tid}>
                  {XIAOHONGSHU_THEMES[tid].name[locale]}
                </option>
              ))}
            </select>
            <div className="inline-flex rounded-md border border-border/70 bg-muted/40 p-0.5 text-[10px]">
              <button
                type="button"
                onClick={() => setDevice('mobile')}
                className={cn(
                  'cursor-pointer rounded px-1.5 py-0.5 font-medium transition-colors',
                  device === 'mobile'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {zh ? '手机预览' : 'Mobile'}
              </button>
              <button
                type="button"
                onClick={() => setDevice('pc')}
                className={cn(
                  'cursor-pointer rounded px-1.5 py-0.5 font-medium transition-colors',
                  device === 'pc'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {zh ? 'PC预览' : 'PC Web'}
              </button>
            </div>
          </div>
        }
        modes={[
          { id: 'preview', label: zh ? '实时预览' : 'Preview' },
          { id: 'split', label: zh ? '分屏施工' : 'Split' },
          { id: 'source', label: zh ? '实时源码' : 'Source' },
        ]}
        activeMode={mode}
        onModeChange={setMode}
        isCompactViewport={device === 'mobile'}
        onToggleViewport={() => setDevice((d) => (d === 'mobile' ? 'pc' : 'mobile'))}
        viewportToggleTitle={
          device === 'mobile'
            ? zh
              ? '切换小红书 PC 网页双栏布局'
              : 'Switch to PC Web two-column layout'
            : zh
              ? '切换 375px 小红书手机 App 布局'
              : 'Switch to 375px Mobile App layout'
        }
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode((d) => !d)}
        darkModeToggleTitle={
          darkMode
            ? zh
              ? '切换小红书浅色外观'
              : 'Light preview'
            : zh
              ? '切换小红书暗黑外观'
              : 'Dark preview'
        }
        alertMessage={alertMessage}
        compliance={{
          status: report.status,
          statusLabel: zh
            ? report.status === 'failed'
              ? '小红书规范阻断'
              : report.status === 'warnings'
                ? '小红书规范提示'
                : '小红书规范通过'
            : `Compliance ${report.status}`,
          budgetLabel: `${zh ? '正文' : 'Body'} ${report.metrics.bodyChars}/${report.metrics.maxBodyChars}`,
          budgetRatio: bodyRatio,
          extraBadges: [
            `${zh ? '标题' : 'Title'} ${report.metrics.titleChars}/${report.metrics.maxTitleChars}`,
            `${zh ? '卡片' : 'Cards'} ${report.metrics.cardCount}/${report.metrics.maxCards}`,
            `${zh ? '话题' : 'Tags'} ${report.metrics.hashtagCount}/${report.metrics.maxHashtags}`,
          ],
          metaLabel: `v${report.rulepack.version}`,
          emptyPassMessage: zh
            ? '标题、正文、3:4 卡片数量、话题标签与无脚本 SVG 校验全部通过。'
            : 'Title, body, 3:4 slide count, hashtags, and scriptless SVG checks all passed.',
          issues: report.issues.map((issue) => ({
            ruleId: issue.ruleId,
            severity: issue.severity,
            message: zh ? issue.messageZh : issue.message,
          })),
        }}
        footerActions={
          <div className="flex flex-wrap items-center gap-1.5">
            <Button
              type="button"
              variant="default"
              size="xs"
              disabled={hasForbiddenMarkup}
              className="h-7 gap-1 bg-[#ff2442] px-2.5 text-[11px] text-white hover:bg-[#e51e39]"
              onClick={() => void handleCopyCaptionAndTags()}
            >
              {copiedCopy ? <Check className="size-3" /> : <Copy className="size-3" />}
              <span>{zh ? '复制文案与标签' : 'Copy Caption & Tags'}</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="xs"
              disabled={
                !canExportCommitted ||
                !activeCard ||
                hasForbiddenMarkup ||
                (singleSlideExportGate !== null && !singleSlideExportGate.safe) ||
                (exportGate !== null && !exportGate.safe)
              }
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={handleDownloadActiveSvg}
            >
              <Download className="size-3" />
              <span>{zh ? '下载单页 SVG' : 'Slide SVG'}</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="xs"
              disabled={!canExportCommitted || (exportGate !== null && !exportGate.safe)}
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={handleDownloadFullBundle}
            >
              <Package className="size-3" />
              <span>{zh ? '下载全套卡片 + 文案' : 'Full Pack'}</span>
            </Button>
            <Button
              type="button"
              variant="secondary"
              size="xs"
              disabled={!canExportCommitted}
              title={
                isLocalHost
                  ? zh
                    ? '打开本地离线二维码交接（自动检测本地地址并支持 ZIP 降级下载）'
                    : 'Open local offline QR handoff with ZIP fallback'
                  : zh
                    ? '打开手机扫码交接'
                    : 'Open mobile QR handoff'
              }
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={() => void handleOpenMobileHandoff()}
            >
              <QrCode className="size-3" />
              <span>{zh ? '手机扫码交接' : 'Mobile QR Handoff'}</span>
            </Button>
          </div>
        }
      >
        {mode === 'source' ? (
          <div className="flex min-h-0 min-w-0 flex-1 flex-col">
            <div className="flex shrink-0 items-center justify-between border-b border-border/70 bg-muted/40 px-3 py-1.5 text-[11px]">
              <div className="inline-flex rounded-md border border-border/70 bg-background p-0.5">
                <button
                  type="button"
                  onClick={() => setSourceTab('jsonl')}
                  className={cn(
                    'cursor-pointer rounded px-2 py-0.5 font-medium',
                    sourceTab === 'jsonl'
                      ? 'bg-primary/10 text-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  {zh ? '实时 JSONL 源码' : 'Live JSONL'}
                </button>
                <button
                  type="button"
                  onClick={() => setSourceTab('svg')}
                  className={cn(
                    'cursor-pointer rounded px-2 py-0.5 font-medium',
                    sourceTab === 'svg'
                      ? 'bg-primary/10 text-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  {zh
                    ? `第 ${safeSlideIdx + 1} 张独立 SVG`
                    : `Slide ${safeSlideIdx + 1} SVG`}
                </button>
              </div>
              <span className="font-mono text-[10px] tabular-nums text-muted-foreground">
                {sourceTab === 'jsonl'
                  ? `${latestRawJsonl.split('\n').length} lines`
                  : '900×1200 · scriptless'}
              </span>
            </div>
            {sourceTab === 'jsonl' ? (
              <div
                ref={jsonlStreamScroll.scrollRef}
                className="min-h-0 min-w-0 flex-1 overflow-auto p-3 [scrollbar-gutter:stable]"
              >
                <pre
                  ref={jsonlStreamScroll.contentRef}
                  className="font-mono text-[10.5px] leading-relaxed text-foreground"
                >
                  {latestRawJsonl || (zh ? '// 等待结构化流输出…' : '// Waiting for structured stream…')}
                </pre>
              </div>
            ) : (
              <pre className="min-h-0 min-w-0 flex-1 overflow-auto p-3 font-mono text-[10.5px] leading-relaxed [scrollbar-gutter:stable] text-foreground">
                {slideSvgs[safeSlideIdx] || ''}
              </pre>
            )}
          </div>
        ) : mode === 'split' ? (
          <div className="@container flex min-h-0 min-w-0 flex-1 flex-col">
            <div className="grid min-h-0 min-w-0 flex-1 grid-cols-1 grid-rows-[minmax(160px,0.38fr)_minmax(0,0.62fr)] divide-y divide-border/70 @[760px]:grid-cols-2 @[760px]:grid-rows-1 @[760px]:divide-x @[760px]:divide-y-0">
              <div className="flex min-h-0 min-w-0 flex-col bg-background/60">
                <div className="flex shrink-0 items-center justify-between border-b border-border/70 px-3 py-1.5 text-[10.5px] font-medium text-muted-foreground">
                  <span>{zh ? '实时流式施工（JSONL）' : 'Live Stream (JSONL)'}</span>
                  <span className="font-mono tabular-nums">
                    {effectiveAst.cards.length} {zh ? '张卡片' : 'cards'}
                  </span>
                </div>
                <div
                  ref={jsonlStreamScroll.scrollRef}
                  className="min-h-0 min-w-0 flex-1 overflow-auto p-3 [scrollbar-gutter:stable]"
                >
                  <pre
                    ref={jsonlStreamScroll.contentRef}
                    className="font-mono text-[10.5px] leading-relaxed text-foreground"
                  >
                    {latestRawJsonl}
                  </pre>
                </div>
              </div>
              <div className="min-h-0 min-w-0 overflow-y-auto p-3 [scrollbar-gutter:stable]">
                <div className="flex min-w-0 flex-col items-center">
                  {device === 'mobile' ? renderMobileNotePreview() : renderPcWebNotePreview()}
                  {renderThumbnailStrip()}
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="flex w-full min-w-0 flex-col items-center">
            {device === 'mobile' ? renderMobileNotePreview() : renderPcWebNotePreview()}
            {renderThumbnailStrip()}
          </div>
        )}
      </LiveCanvasShell>

      <LocalQrHandoffModal
        open={handoffOpen}
        title={zh ? '小红书图文手机扫码交接' : 'Xiaohongshu Mobile Handoff'}
        handoffUrl={handoffUrl}
        expiresAtUnixSec={handoffExpiresAt}
        status={handoffStatus}
        locale={zh ? 'zh' : 'en'}
        busy={handoffBusy}
        onClose={() => setHandoffOpen(false)}
        onRevoke={() => {
          setHandoffStatus('revoked');
          toast.info(zh ? '已撤销本次交接凭证' : 'Handoff revoked');
        }}
        onConfirm={() => {
          setHandoffStatus('user_confirmed');
          toast.success(zh ? '已记录用户自述完成交接' : 'Marked handoff self-confirmed');
        }}
        onDownloadZipFallback={() => void handleCap14ZipFallback()}
      />
    </>
  );
}
