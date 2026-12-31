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
  FileCode2,
  Heart,
  ImageDown,
  Loader2,
  Maximize2,
  Menu,
  MessageCircle,
  Monitor,
  Package,
  PencilLine,
  Plus,
  QrCode,
  RefreshCw,
  Search,
  Share2,
  Smartphone,
  Star,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  LiveCanvasEmptyState,
  LiveCanvasShell,
} from '@/components/workspace/LiveCanvasShell';
import {
  LiveCodeStreamPane,
  type LiveCodeViewTab,
} from '@/components/workspace/LiveCodeStreamPane';
import { LiveStudioSplitPane } from '@/components/workspace/LiveStudioSplitPane';
import {
  LocalQrHandoffModal,
  type HandoffLifecycleState,
} from '@/components/workspace/LocalQrHandoffModal';
import {
  AutoFitDeviceViewport,
  DesktopBrowserFrame,
  PhoneDeviceFrame,
  PreviewDotGridStage,
  PreviewLightboxModal,
} from '@/components/workspace/PreviewDeviceFrames';
import {
  useAsyncExportGuard,
  useScopedResetState,
  useScopedTransientFeedback,
} from '@/components/workspace/useStudioTransientState';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import {
  copyPlainTextToClipboard,
  sanitizeDownloadSlug,
  triggerBinaryFileDownload,
  triggerTextFileDownload,
  utf8ByteLength,
} from '@/lib/workspace/htmlCompileUtils';
import type { LiveArtifactSnapshot } from '@/lib/workspace/liveArtifacts';
import { projectActiveJsonlSource } from '@/lib/workspace/liveJsonlView';
import { isPrivateOrLocalHandoffHost } from '@/lib/workspace/qrSvg';
import { buildStoreZipBytes } from '@/lib/workspace/storeZip';
import {
  rasterizeScriptlessSvgBatchToPngs,
  rasterizeScriptlessSvgToPngBlob,
} from '@/lib/workspace/svgRasterize.browser';
import { computeDocumentContentDigest } from '@/lib/workspace/structuredDocumentReducer';
import type { StudioPluginHost } from '@/lib/workspace/studioPluginHost';
import type { StudioLocale } from '@/plugins/registry';
import {
  XiaohongshuCardLiveView,
  renderAllXiaohongshuSlideSvgs,
} from './cardRenderer';
import {
  XIAOHONGSHU_LIMITS,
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
  buildXiaohongshuReconcileCommitPromptResult,
  computeXiaohongshuNoteScopeKey,
  reduceXiaohongshuSnapshots,
  resolveExplicitBoundDeliveryRevisionIds,
} from './reducer';
import {
  XIAOHONGSHU_PNG_EXPORT_SIZE,
  buildXiaohongshuSlideFilename,
} from './svgCardExporter';
import {
  XIAOHONGSHU_SVG_POLICY,
  validateXiaohongshuExport,
  validateXiaohongshuNote,
  validateXiaohongshuSingleSlideExport,
} from './validator';

export { computeXiaohongshuNoteScopeKey, resolveExplicitBoundDeliveryRevisionIds };

const MemoXiaohongshuCardLiveView = React.memo(XiaohongshuCardLiveView);

type StudioViewMode = 'preview' | 'split' | 'source';
type DeviceLayout = 'mobile' | 'pc';
type MobilePreviewSubMode = 'note' | 'feed';

interface MockPeerFeedNote {
  id: string;
  tag: string;
  titleZh: string;
  titleEn: string;
  authorZh: string;
  authorEn: string;
  likes: string;
  bg: string;
  ink: string;
  accent: string;
  tall?: boolean;
}

/** Pure local typographic peer cards (zero external URLs) for realistic Discovery Feed cover testing. */
const XHS_FEED_PEER_CARDS: readonly MockPeerFeedNote[] = [
  {
    id: 'peer-1',
    tag: '效率笔记',
    titleZh: '周末复盘模板：把一周杂事理成 3 件事',
    titleEn: 'Weekly review template: distilling tasks into 3 priorities',
    authorZh: '职场观察室',
    authorEn: 'WorkLab',
    likes: '679',
    bg: '#eef2f6',
    ink: '#1e293b',
    accent: '#475569',
  },
  {
    id: 'peer-2',
    tag: '生活方式',
    titleZh: '极简桌面改造记录，效率翻倍的小细节',
    titleEn: 'Minimal desk setup details that doubled daily focus',
    authorZh: '桌搭日记',
    authorEn: 'DeskDaily',
    likes: '1.2k',
    bg: '#f5efe6',
    ink: '#3a2d21',
    accent: '#9a6b3f',
    tall: true,
  },
  {
    id: 'peer-3',
    tag: '设计灵感',
    titleZh: '高级感杂志排版的 4 个留白黄金比例',
    titleEn: '4 editorial whitespace ratios for crisp layouts',
    authorZh: '视觉手账',
    authorEn: 'TypeCraft',
    likes: '842',
    bg: '#f3f1f7',
    ink: '#2d2640',
    accent: '#6d5c9e',
  },
  {
    id: 'peer-4',
    tag: '城市漫步',
    titleZh: '适合周末独自放空的 5 家安静咖啡馆',
    titleEn: '5 quiet neighborhood cafes for weekend reading',
    authorZh: '早安咖啡馆',
    authorEn: 'CafeNotes',
    likes: '493',
    bg: '#edf4f0',
    ink: '#1e352b',
    accent: '#41765f',
  },
];

export interface XiaohongshuNoteStudioProps {
  snapshots: readonly LiveArtifactSnapshot[];
  locale: StudioLocale;
  host?: StudioPluginHost;
  /** Optional externally resolved server handoff URL (e.g. `/p/<token>` on current origin). */
  sessionHandoffUrl?: string;
  /**
   * Optional explicit server `ArtifactDelivery` revision IDs bound strictly to this note.
   * Never inferred via filename substrings; when omitted, ZIP handoff uses local validated PNG ZIP.
   */
  boundDeliveryRevisionIds?: readonly string[];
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
  boundDeliveryRevisionIds,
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
  const [mobileSubMode, setMobileSubMode] = useState<MobilePreviewSubMode>('note');
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const carouselLightboxTriggerRef = useRef<HTMLDivElement | null>(null);
  const [sourceTab, setSourceTab] = useState<LiveCodeViewTab>('jsonl');
  const [splitSourceTab, setSplitSourceTab] = useState<LiveCodeViewTab>('jsonl');
  const [themeOverride, setThemeOverride] = useScopedResetState<XiaohongshuThemeId | null>(
    noteScopeKey,
    null,
  );
  const [activeSlideIndex, setActiveSlideIndex] = useState(0);
  const [userPinnedSlide, setUserPinnedSlide] = useState(false);

  // Interactive preview-only social counters (authentic Xiaohongshu feel)
  const [followed, setFollowed] = useState(false);
  const [liked, setLiked] = useState(false);
  const [collected, setCollected] = useState(false);
  const copiedFeedback = useScopedTransientFeedback<'caption'>(noteScopeKey);
  const copiedCopy = copiedFeedback.active === 'caption';

  // Local QR & handoff modal state
  const [handoffOpen, setHandoffOpen] = useState(false);
  const [handoffUrl, setHandoffUrl] = useState('');
  const [handoffExpiresAt, setHandoffExpiresAt] = useState(() => Math.floor(Date.now() / 1000) + 900);
  const [handoffStatus, setHandoffStatus] = useState<HandoffLifecycleState>('ready');

  const touchStartXRef = useRef<number | null>(null);
  const scopeRef = useRef(noteScopeKey);
  scopeRef.current = noteScopeKey;

  useEffect(() => {
    setActiveSlideIndex(0);
    setUserPinnedSlide(false);
    setFollowed(false);
    setLiked(false);
    setCollected(false);
    setMobileSubMode('note');
    setLightboxOpen(false);
    setHandoffOpen(false);
    setHandoffStatus('ready');
  }, [noteScopeKey]);

  const effectiveAst: XiaohongshuNoteAst | null = useMemo(() => {
    if (!baseAst) return null;
    if (!themeOverride) return baseAst;
    return { ...baseAst, theme: themeOverride };
  }, [baseAst, themeOverride]);

  const isStreaming = state.status === 'streaming' || state.status === 'commit_received';
  // Strict committed-only export eligibility
  const canExportCommitted = state.canExportCommitted;

  // Export generation guard strictly separated from genesis scopeKey yet bound to noteScopeKey,
  // activeBranchLeafId, and canonical committed content digest so sibling branches, distinct
  // lineages, revisions, themes, or eligibility changes always abort stale async exports.
  const effectiveContentDigest = useMemo(
    () =>
      effectiveAst
        ? computeDocumentContentDigest({
            documentId: effectiveAst.noteId,
            meta: effectiveAst.meta,
            entities: effectiveAst.cards,
          })
        : '',
    [effectiveAst],
  );
  const exportFingerprint = [
    noteScopeKey,
    host?.view.sessionId ?? '',
    host?.view.activeBranchLeafId ?? '',
    effectiveAst?.noteId ?? '',
    String(effectiveAst?.revision ?? 0),
    effectiveContentDigest,
    effectiveAst?.theme ?? '',
    String(effectiveAst?.cards.length ?? 0),
    canExportCommitted ? '1' : '0',
  ].join('::');
  const exportGuard = useAsyncExportGuard(exportFingerprint);
  const exportBusy = exportGuard.busy;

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

  // Gate heavy SVG serialization and compliance validation during live preview streaming
  // to eliminate per-token main-thread jank and transient diagnostic banner flicker.
  const needsSlideSvgs = !isStreaming || mode === 'source' || mode === 'split';

  const slideSvgs = useMemo(
    () => (effectiveAst && needsSlideSvgs ? renderAllXiaohongshuSlideSvgs(effectiveAst) : []),
    [effectiveAst, needsSlideSvgs],
  );

  const report = useMemo(
    () =>
      effectiveAst && !isStreaming
        ? validateXiaohongshuNote(effectiveAst, {
            slideSvgs,
            requireTitle: true,
          })
        : null,
    [effectiveAst, slideSvgs, isStreaming],
  );

  const cardMeta = useMemo(
    () => ({
      author: effectiveAst?.meta.author ?? '',
      title: effectiveAst?.meta.title ?? '',
    }),
    [effectiveAst?.meta.author, effectiveAst?.meta.title],
  );

  const exportGate = useMemo(
    () => (effectiveAst && canExportCommitted ? validateXiaohongshuExport(effectiveAst, slideSvgs) : null),
    [effectiveAst, slideSvgs, canExportCommitted],
  );

  const jsonlSource = useMemo(
    () => projectActiveJsonlSource(snapshots, XIAOHONGSHU_NOTE_LANGUAGE, state.partialLinePreview),
    [snapshots, state.partialLinePreview],
  );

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
    if (!effectiveAst || isStreaming) return;
    const activeReport = report ?? validateXiaohongshuNote(effectiveAst, { requireTitle: false });
    if (activeReport.issues.some((i) => i.ruleId === 'xhs.safety.no_raw_html_or_script')) {
      toast.error(zh ? '检测到禁用脚本或裸 HTML，已阻止复制。' : 'Blocked copy due to forbidden markup.');
      return;
    }
    const text = formatXiaohongshuPlainText(effectiveAst);
    const startScope = noteScopeKey;
    const ok = await copyPlainTextToClipboard(text);
    if (!copiedFeedback.isScopeCurrent(startScope)) return;
    if (ok) {
      copiedFeedback.flash('caption', 2000);
      toast.success(zh ? '已复制小红书标题、正文与话题标签' : 'Copied Xiaohongshu title, caption & hashtags');
    } else {
      toast.error(zh ? '无法访问剪贴板，请改用导出按钮' : 'Clipboard unavailable');
    }
  };

  const handleDownloadActivePng = async () => {
    if (!effectiveAst || !activeCard) return;
    if (!canExportCommitted) {
      toast.error(zh ? '请待笔记完成有效提交后再下载高清 PNG。' : 'Wait for commit before exporting PNG.');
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
          ? `卡片安全校验未通过：${gate.reasons.join(', ')}`
          : `Slide safety gate blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }

    const task = exportGuard.begin();
    try {
      const pngBlob = await rasterizeScriptlessSvgToPngBlob(svg, {
        width: XIAOHONGSHU_PNG_EXPORT_SIZE.width,
        height: XIAOHONGSHU_PNG_EXPORT_SIZE.height,
        narrowPolicy: XIAOHONGSHU_SVG_POLICY,
        signal: task.signal,
      });
      if (!task.isCurrent()) return;
      const slug = sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note');
      const slideFile = buildXiaohongshuSlideFilename(safeSlideIdx, activeCard.type, 'png');
      triggerBinaryFileDownload(`${slug}-${slideFile}`, pngBlob, 'image/png');
      toast.success(
        zh
          ? `已导出第 ${safeSlideIdx + 1} 张 1080×1440 高清 PNG`
          : `Exported slide ${safeSlideIdx + 1} PNG (1080×1440)`,
      );
    } catch (err) {
      if (!task.isCurrent() || (err instanceof Error && err.message === 'svg-rasterize-aborted')) {
        return;
      }
      toast.error(
        zh
          ? '本页 PNG 栅格化失败，可改用单页 SVG 导出。'
          : 'PNG rasterization failed; try Slide SVG export instead.',
      );
    } finally {
      exportGuard.finish(task.generation);
    }
  };

  const handleDownloadLocalPngZip = useCallback(async () => {
    if (!effectiveAst || !canExportCommitted) {
      toast.error(zh ? '请待笔记完成有效提交后再导出 PNG 压缩包。' : 'Wait for commit before exporting ZIP.');
      return;
    }
    const gate = validateXiaohongshuExport(effectiveAst, slideSvgs);
    if (!gate.safe) {
      toast.error(
        zh
          ? `合规或安全校验未通过：${gate.reasons.join(', ')}`
          : `Export blocked: ${gate.reasons.join(', ')}`,
      );
      return;
    }

    const task = exportGuard.begin();
    try {
      const items = effectiveAst.cards.map((card, idx) => ({
        filename: buildXiaohongshuSlideFilename(idx, card.type, 'png'),
        svg: slideSvgs[idx] ?? '',
        width: XIAOHONGSHU_PNG_EXPORT_SIZE.width,
        height: XIAOHONGSHU_PNG_EXPORT_SIZE.height,
      }));
      const pngs = await rasterizeScriptlessSvgBatchToPngs(items, {
        narrowPolicy: XIAOHONGSHU_SVG_POLICY,
        signal: task.signal,
      });
      if (!task.isCurrent()) return;

      const zip = buildStoreZipBytes([
        ...pngs.map((p) => ({ filename: p.filename, data: p.bytes })),
        { filename: 'caption.txt', data: formatXiaohongshuPlainText(effectiveAst) },
      ]);
      if (!task.isCurrent()) return;

      const slug = sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note');
      triggerBinaryFileDownload(`${slug}-xiaohongshu-png-pack.zip`, zip.bytes, 'application/zip');
      toast.success(
        zh
          ? `已打包下载全套 ${pngs.length} 张 1080×1440 PNG 与文案（本地校验 ZIP）`
          : `Downloaded ${pngs.length} 1080×1440 PNG slides + caption (local validated ZIP)`,
      );
    } catch (err) {
      if (!task.isCurrent() || (err instanceof Error && err.message === 'svg-rasterize-aborted')) {
        return;
      }
      toast.error(
        zh
          ? '全套 PNG 打包失败，未输出残缺压缩包；可改用离线网页包或单页导出。'
          : 'PNG ZIP export failed (no partial archive written); try HTML pack or single slide.',
      );
    } finally {
      exportGuard.finish(task.generation);
    }
  }, [effectiveAst, canExportCommitted, slideSvgs, exportGuard, zh]);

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
    const slideFile = buildXiaohongshuSlideFilename(safeSlideIdx, activeCard.type, 'svg');
    triggerTextFileDownload(`${slug}-${slideFile}`, svg, 'image/svg+xml;charset=utf-8');
    toast.success(zh ? `已下载第 ${safeSlideIdx + 1} 张 3:4 卡片 SVG` : `Downloaded slide ${safeSlideIdx + 1} SVG`);
  };

  const handleDownloadFullBundle = useCallback(() => {
    if (!effectiveAst || !canExportCommitted) {
      toast.error(zh ? '请待笔记完成有效提交后再下载离线网页包。' : 'Wait for commit before exporting.');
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
        ? `已下载全套 ${effectiveAst.cards.length} 张 3:4 卡片离线网页包`
        : `Downloaded all ${effectiveAst.cards.length} cards offline HTML pack`,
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

  /**
   * Strict separation between governed server ZIP bundles and local validated PNG ZIP exports:
   * - Only attempts a governed server ZIP when explicit `boundDeliveryRevisionIds` match verified
   *   available deliveries in this session (zero filename substring inference).
   * - Runs through the SAME monotonic `exportGuard` (`AbortSignal` + generation check) as local
   *   PNG and ZIP exports so revision/theme/lineage switches, A->B->A toggles, or unmounts abort cleanly.
   * - Never silently falls back to local export if a governed server request is rejected by auth,
   *   RBAC, approval, or outbound policy.
   * - When no explicit server delivery bindings are supplied, generates the local validated
   *   1080×1440 PNG + caption ZIP directly.
   */
  const handleHandoffZipDownload = async () => {
    if (!effectiveAst || !canExportCommitted) {
      toast.error(zh ? '请待笔记完成有效提交后再下载压缩包。' : 'Wait for commit before exporting.');
      return;
    }
    const sessionId = host?.view.sessionId;
    const explicitRevisionIds = resolveExplicitBoundDeliveryRevisionIds(
      boundDeliveryRevisionIds,
      host?.view.deliveries,
    );

    if (sessionId && explicitRevisionIds.length > 0) {
      const task = exportGuard.begin();
      try {
        const res = await fetch(
          `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/artifacts/bundle.zip`,
          {
            method: 'POST',
            credentials: 'same-origin',
            signal: task.signal,
            headers: { 'Content-Type': 'application/json; charset=utf-8' },
            body: JSON.stringify({
              revision_ids: explicitRevisionIds,
              bundle_name: sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note'),
              companion_text: formatXiaohongshuPlainText(effectiveAst),
              companion_filename: 'caption.txt',
              include_manifest: true,
            }),
          },
        );
        if (!task.isCurrent()) return;
        const ct = (res.headers.get('content-type') ?? '').split(';', 1)[0].trim().toLowerCase();
        if (res.ok && ct === 'application/zip') {
          const blob = await res.blob();
          if (!task.isCurrent()) return;
          triggerBinaryFileDownload(
            `${sanitizeDownloadSlug(effectiveAst.meta.title || effectiveAst.noteId, 'xhs-note')}-governed.zip`,
            blob,
            'application/zip',
          );
          toast.success(zh ? '已下载受治理服务端 ZIP 交付包' : 'Downloaded governed server ZIP bundle');
          return;
        }
        // Fail closed on governed server denials — NEVER silently bypass into a local download
        const errPayload = (await res.json().catch(() => ({}))) as { error?: string; detail?: string };
        if (!task.isCurrent()) return;
        const reason = errPayload.error || errPayload.detail || `HTTP ${res.status}`;
        toast.error(
          zh
            ? `受治理服务端 ZIP 导出被拒绝或不可用（${reason}），未自动切换本地下载。`
            : `Governed server ZIP export denied or unavailable (${reason}); did not silently fall back.`,
        );
        return;
      } catch (err) {
        if (!task.isCurrent() || (err instanceof Error && err.name === 'AbortError')) {
          return;
        }
        toast.error(
          zh
            ? '无法连接受治理服务端 ZIP 接口，请确认网络或直接使用主工具栏「全套 PNG (ZIP)」本地导出。'
            : 'Unable to reach governed ZIP endpoint; use the local PNG ZIP button in the toolbar instead.',
        );
        return;
      } finally {
        exportGuard.finish(task.generation);
      }
    }

    // No explicit server delivery bindings exist: generate local validated 1080×1440 PNG + caption ZIP
    await handleDownloadLocalPngZip();
  };

  const handlePrefillReconcileCommit = () => {
    if (!host) return;
    const result = buildXiaohongshuReconcileCommitPromptResult(state, locale);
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

  if (!effectiveAst) {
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

  const bodyRatio = report
    ? Math.min(100, Math.round((report.metrics.bodyChars / report.metrics.maxBodyChars) * 100))
    : 0;
  // Suppress transient non-conflict diagnostics/mismatch banners mid-stream to prevent layout-shift flicker
  const alertMessage = state.hasConflict
    ? state.conflictDetail
    : isStreaming
      ? null
      : state.hasPendingReconcileDraft && state.pendingReconcileDraft
        ? zh
          ? `待校准草稿声明了 ${state.commitExpectedCount} 张卡片，实际解析出 ${state.pendingReconcileDraft.cards.length} 张合法卡片；为确保交付完整暂未提交，请发送校准请求重新提交。`
          : `Pending draft declared ${state.commitExpectedCount} cards but parsed ${state.pendingReconcileDraft.cards.length} valid cards; export stays locked until reconciled.`
        : state.diagnostics.length > 0
          ? zh
            ? `流式解析记录到 ${state.diagnostics.length} 条诊断，已保留所有合法卡片。`
            : `${state.diagnostics.length} stream diagnostic(s); valid cards preserved.`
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
        {/* Full-bleed 3:4 slide (click opens zoomable lightbox; keep focus target mounted across slide changes) */}
        <div className="relative w-full">
          {activeCard ? (
            <div
              ref={carouselLightboxTriggerRef}
              onClick={() => setLightboxOpen(true)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  setLightboxOpen(true);
                }
              }}
              aria-label={zh ? `放大查看第 ${safeSlideIdx + 1} 张卡片` : `Zoom slide ${safeSlideIdx + 1}`}
              className="cursor-zoom-in"
            >
              <MemoXiaohongshuCardLiveView
                key="active-slide"
                card={activeCard}
                themeId={effectiveAst.theme}
                slideIndex={safeSlideIdx}
                totalSlides={total}
                meta={cardMeta}
                isHighlighted={false}
              />
            </div>
          ) : (
            <div className="flex aspect-[3/4] w-full flex-col items-center justify-center gap-2 p-6 text-center text-xs text-muted-foreground">
              <Loader2 className="size-5 animate-spin text-[#ff2442]" />
              <span>{zh ? '正在绘制首张 3:4 封面卡片…' : 'Composing first 3:4 slide card…'}</span>
            </div>
          )}

          {/* Top-left floating quick-edit (`改这张`) & zoom overlay (Prezto-style inline iteration) */}
          {!isStreaming && activeCard && (
            <div className="absolute top-2.5 left-2.5 z-20 flex items-center gap-1.5">
              {host && canExportCommitted && (
                <button
                  type="button"
                  data-testid="xhs-inline-edit-slide-btn"
                  onClick={(e) => {
                    e.stopPropagation();
                    handlePrefillCardEdit(activeCard, safeSlideIdx);
                  }}
                  className="inline-flex cursor-pointer items-center gap-1 rounded-full bg-black/60 px-2.5 py-1 text-[10px] font-medium text-white backdrop-blur-xs transition-opacity hover:bg-black/75"
                >
                  <PencilLine className="size-2.5" />
                  <span>{zh ? '改这张' : 'Edit'}</span>
                </button>
              )}
              <button
                type="button"
                aria-label={zh ? '全屏查看大图' : 'Open lightbox'}
                onClick={(e) => {
                  e.stopPropagation();
                  setLightboxOpen(true);
                }}
                className="inline-flex size-6 cursor-pointer items-center justify-center rounded-full bg-black/50 text-white opacity-0 backdrop-blur-xs transition-opacity group-hover/stage:opacity-100 focus:opacity-100 hover:bg-black/70"
              >
                <Maximize2 className="size-3" />
              </button>
            </div>
          )}

          {/* Top-right Xiaohongshu counter badge (e.g. 1/6) */}
          {total > 0 && (
            <div
              data-testid="xhs-slide-counter"
              className="pointer-events-none absolute top-2.5 right-2.5 z-20 rounded-full bg-black/55 px-2 py-0.5 font-mono text-[10.5px] font-semibold tabular-nums text-white backdrop-blur-xs"
            >
              {safeSlideIdx + 1}/{total}
            </div>
          )}

          {/* Live streaming indicator pill */}
          {isStreaming && (
            <div className="pointer-events-none absolute top-2.5 left-2.5 z-20 inline-flex items-center gap-1 rounded-full bg-[#ff2442]/90 px-2 py-0.5 text-[10px] font-semibold tabular-nums text-white shadow-xs">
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
                onClick={(e) => {
                  e.stopPropagation();
                  stepSlide(-1);
                }}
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
                onClick={(e) => {
                  e.stopPropagation();
                  stepSlide(1);
                }}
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

        {/* Pagination dots (PC stage bottom) */}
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
            className="cursor-pointer text-[13.5px] font-medium hover:underline"
          >
            #{tag}
          </button>
        ))}
      </div>
    );
  };

  const renderMobileSubModeSwitcher = () => (
    <div
      role="tablist"
      aria-label={zh ? '手机端预览模式' : 'Mobile preview mode'}
      className={cn(
        'inline-flex items-center rounded-lg border p-0.5 text-[11.5px] shadow-2xs',
        darkMode
          ? 'border-zinc-800 bg-[#1a1a1e]'
          : 'border-zinc-200/90 bg-white/95',
      )}
    >
      <button
        type="button"
        role="tab"
        data-testid="xhs-mobile-note-tab"
        aria-selected={mobileSubMode === 'note'}
        onClick={() => setMobileSubMode('note')}
        className={cn(
          'cursor-pointer rounded-md px-3 py-1 font-medium transition-colors',
          mobileSubMode === 'note'
            ? darkMode
              ? 'bg-zinc-800 text-zinc-100'
              : 'bg-zinc-900 text-white'
            : 'text-muted-foreground hover:text-foreground',
        )}
      >
        {zh ? '笔记预览' : 'Note View'}
      </button>
      <button
        type="button"
        role="tab"
        data-testid="xhs-mobile-feed-tab"
        aria-selected={mobileSubMode === 'feed'}
        onClick={() => setMobileSubMode('feed')}
        className={cn(
          'cursor-pointer rounded-md px-3 py-1 font-medium transition-colors',
          mobileSubMode === 'feed'
            ? darkMode
              ? 'bg-zinc-800 text-zinc-100'
              : 'bg-zinc-900 text-white'
            : 'text-muted-foreground hover:text-foreground',
        )}
      >
        {zh ? '封面预览' : 'Feed Cover'}
      </button>
    </div>
  );

  const renderThumbnailStrip = () => {
    if (effectiveAst.cards.length === 0) return null;
    return (
      <div
        data-testid="xhs-thumbnail-rail"
        className={cn(
          'w-full max-w-[900px] min-w-0 rounded-xl border px-3 py-2.5 shadow-2xs',
          darkMode
            ? 'border-zinc-800 bg-[#18181c]/95'
            : 'border-zinc-200/80 bg-white/95',
        )}
      >
        <div className="flex items-center gap-2 overflow-x-auto pb-0.5">
          {effectiveAst.cards.map((card, idx) => {
            const active = idx === safeSlideIdx;
            return (
              <div
                key={card.id}
                className={cn(
                  'group relative w-[58px] shrink-0 overflow-hidden rounded-lg border transition-opacity',
                  active
                    ? 'border-foreground ring-2 ring-foreground/25'
                    : 'border-border/80 opacity-80 hover:opacity-100',
                )}
              >
                <button
                  type="button"
                  onClick={() => {
                    selectSlide(idx, effectiveAst.cards.length);
                    if (device === 'mobile' && mobileSubMode === 'feed') {
                      setMobileSubMode('note');
                    }
                  }}
                  className="block w-full cursor-pointer text-left"
                >
                  <div className="relative">
                    <MemoXiaohongshuCardLiveView
                      card={card}
                      themeId={effectiveAst.theme}
                      slideIndex={idx}
                      totalSlides={effectiveAst.cards.length}
                      meta={cardMeta}
                      compact
                      isHighlighted={false}
                    />
                    <span className="pointer-events-none absolute top-1 left-1 rounded bg-black/65 px-1 py-0 font-mono text-[8.5px] font-semibold text-white">
                      {idx + 1}
                    </span>
                  </div>
                  <div className="truncate bg-background px-1 py-1 text-center text-[9.5px] font-medium text-muted-foreground">
                    {idx === 0
                      ? zh
                        ? '封面'
                        : 'Cover'
                      : zh
                        ? `配图 ${idx + 1}`
                        : `Slide ${idx + 1}`}
                  </div>
                </button>
                {host && canExportCommitted && (
                  <button
                    type="button"
                    aria-label={zh ? `微调第 ${idx + 1} 张` : `Edit slide ${idx + 1}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      handlePrefillCardEdit(card, idx);
                    }}
                    className="absolute top-1 right-1 flex size-4.5 cursor-pointer items-center justify-center rounded-full bg-black/70 text-white opacity-0 transition-opacity group-hover:opacity-100 focus:opacity-100"
                  >
                    <PencilLine className="size-2.5" />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  const renderMobileDiscoveryFeed = () => {
    const coverCard = effectiveAst.cards[0] ?? null;
    const categories = zh
      ? ['推荐', '穿搭', '美食', '职场', '科技', '好物']
      : ['For You', 'Style', 'Food', 'Work', 'Tech', 'Picks'];
    return (
      <PhoneDeviceFrame
        darkMode={darkMode}
        screenBg={darkMode ? '#121214' : '#f7f7f7'}
        statusBarFg={darkMode ? '#f2f2f2' : '#222222'}
        screenWidthPx={368}
        fillContainer
        dataTestId="xhs-mobile-feed-preview"
        topBar={
          <div className={darkMode ? 'bg-[#121214] text-[#f2f2f2]' : 'bg-white text-[#222222]'}>
            {/* Authentic Xiaohongshu Explore Top Tabs */}
            <div className="flex h-[38px] items-center justify-between px-3.5 select-none">
              <Menu className="size-4 opacity-70" />
              <div className="flex items-center gap-5 text-[13px]">
                <span className="opacity-55">{zh ? '关注' : 'Follow'}</span>
                <span className="relative pb-0.5 font-bold">
                  {zh ? '推荐' : 'Explore'}
                  <span className="absolute -bottom-0.5 left-1/2 h-[2px] w-4 -translate-x-1/2 rounded-full bg-[#ff2442]" />
                </span>
                <span className="opacity-55">{zh ? '附近' : 'Nearby'}</span>
              </div>
              <Search className="size-4 opacity-70" />
            </div>
            {/* Category Strip */}
            <div
              className={cn(
                'flex items-center gap-3.5 overflow-x-auto border-b px-3.5 py-1.5 text-[10.5px] select-none',
                darkMode ? 'border-zinc-800/80' : 'border-zinc-100',
              )}
            >
              {categories.map((cat, idx) => (
                <span
                  key={cat}
                  className={cn(
                    'shrink-0',
                    idx === 0 ? 'font-semibold text-foreground' : 'text-muted-foreground',
                  )}
                >
                  {cat}
                </span>
              ))}
            </div>
          </div>
        }
        bottomBar={
          <div
            className={cn(
              'grid grid-cols-5 items-center border-t px-2 py-2 text-center text-[11px] select-none',
              darkMode
                ? 'border-zinc-800 bg-[#141416] text-zinc-400'
                : 'border-zinc-100 bg-white text-zinc-500',
            )}
          >
            <span className={cn('font-semibold', darkMode ? 'text-white' : 'text-zinc-900')}>
              {zh ? '首页' : 'Home'}
            </span>
            <span>{zh ? '购物' : 'Shop'}</span>
            <span className="mx-auto flex h-6 w-9 items-center justify-center rounded-lg bg-[#ff2442] text-white">
              <Plus className="size-4 stroke-[2.5]" />
            </span>
            <span>{zh ? '消息' : 'Inbox'}</span>
            <span>{zh ? '我' : 'Me'}</span>
          </div>
        }
      >
        {/* 2-Column Masonry Waterfall (User Cover Featured #1 Beside Peer Cards) */}
        <div className="grid grid-cols-2 items-start gap-1.5 p-1.5">
          {/* Featured User Note Card */}
          <button
            type="button"
            data-testid="xhs-feed-featured-card"
            onClick={() => setMobileSubMode('note')}
            className={cn(
              'group col-span-1 cursor-pointer overflow-hidden rounded-[8px] border text-left transition-shadow hover:shadow-sm',
              darkMode
                ? 'border-zinc-800 bg-[#1a1a1f]'
                : 'border-zinc-200/70 bg-white',
            )}
          >
            <div className="relative">
              {coverCard ? (
                <MemoXiaohongshuCardLiveView
                  card={coverCard}
                  themeId={effectiveAst.theme}
                  slideIndex={0}
                  totalSlides={effectiveAst.cards.length}
                  meta={cardMeta}
                  compact
                />
              ) : (
                <div className="aspect-[3/4] w-full bg-muted" />
              )}
              <span className="absolute top-1.5 left-1.5 rounded-full bg-[#ff2442] px-1.5 py-0.5 text-[8.5px] font-semibold text-white shadow-2xs">
                {zh ? '当前封面' : 'Your Cover'}
              </span>
            </div>
            <div className="p-2">
              <div className="line-clamp-2 text-[11px] font-semibold leading-[1.35]">
                {effectiveAst.meta.title || (zh ? '未命名小红书笔记' : 'Untitled Note')}
              </div>
              <div className="mt-1.5 flex items-center justify-between gap-1 text-[9.5px] text-muted-foreground">
                <span className="flex min-w-0 items-center gap-1">
                  <span className="flex size-3.5 shrink-0 items-center justify-center rounded-full bg-[#ff2442] text-[7.5px] font-bold text-white">
                    {authorInitial}
                  </span>
                  <span className="truncate">{authorName}</span>
                </span>
                <span className="inline-flex shrink-0 items-center gap-0.5 tabular-nums">
                  <Heart className="size-2.5" />
                  {zh ? '刚刚' : 'Now'}
                </span>
              </div>
            </div>
          </button>

          {/* Realistic Pure-Local Peer Context Cards */}
          {XHS_FEED_PEER_CARDS.map((peer) => (
            <div
              key={peer.id}
              className={cn(
                'overflow-hidden rounded-[8px] border',
                darkMode
                  ? 'border-zinc-800/80 bg-[#1a1a1f]'
                  : 'border-zinc-200/60 bg-white',
              )}
            >
              <div
                style={{
                  backgroundColor: darkMode ? '#222228' : peer.bg,
                  color: darkMode ? '#e4e4e7' : peer.ink,
                }}
                className={cn(
                  'flex flex-col justify-between p-3 select-none',
                  peer.tall ? 'aspect-[3/4]' : 'aspect-[4/5]',
                )}
              >
                <span
                  style={{ color: darkMode ? '#a1a1aa' : peer.accent }}
                  className="text-[8.5px] font-semibold tracking-wider uppercase"
                >
                  {peer.tag}
                </span>
                <div className="text-[12.5px] font-bold leading-[1.35]">
                  {zh ? peer.titleZh : peer.titleEn}
                </div>
                <div className="h-[2px] w-6 rounded-full opacity-35" style={{ backgroundColor: peer.accent }} />
              </div>
              <div className="p-2">
                <div className="line-clamp-2 text-[10.5px] font-medium leading-[1.35] opacity-85">
                  {zh ? peer.titleZh : peer.titleEn}
                </div>
                <div className="mt-1.5 flex items-center justify-between text-[9px] text-muted-foreground">
                  <span className="truncate">{zh ? peer.authorZh : peer.authorEn}</span>
                  <span className="inline-flex shrink-0 items-center gap-0.5 tabular-nums">
                    <Heart className="size-2.5" />
                    {peer.likes}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </PhoneDeviceFrame>
    );
  };

  const renderMobileNotePreview = (fillViewport: boolean) => (
    <PreviewDotGridStage
      darkMode={darkMode}
      fillViewport={fillViewport}
      topSlot={renderMobileSubModeSwitcher()}
      bottomSlot={renderThumbnailStrip()}
    >
      <AutoFitDeviceViewport
        naturalWidth={388}
        naturalHeight={748}
        minScale={0.42}
        fitAxis={fillViewport ? 'both' : 'width'}
        locale={locale}
        darkMode={darkMode}
        dataTestId="xhs-mobile-autofit"
      >
        {mobileSubMode === 'feed' ? (
          renderMobileDiscoveryFeed()
        ) : (
          <PhoneDeviceFrame
            darkMode={darkMode}
            screenBg={darkMode ? '#121212' : '#ffffff'}
            statusBarFg={darkMode ? '#f2f2f2' : '#222222'}
            screenWidthPx={368}
            fillContainer
            dataTestId="xhs-mobile-preview"
          topBar={
            <div
              className={cn(
                'flex h-[42px] items-center justify-between gap-2 border-b px-3 select-none',
                darkMode ? 'border-zinc-800/90 bg-[#121212]' : 'border-zinc-100 bg-white',
              )}
            >
              <div className="flex min-w-0 items-center gap-2">
                <ChevronLeft className={cn('size-5 shrink-0', darkMode ? 'text-zinc-200' : 'text-zinc-700')} />
                <div className="flex size-6.5 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#ff2442] to-[#ff6b81] text-[11px] font-bold text-white shadow-2xs">
                  {authorInitial}
                </div>
                <span className="truncate text-[13px] font-semibold">{authorName}</span>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  onClick={() => setFollowed((v) => !v)}
                  className={cn(
                    'cursor-pointer rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition-colors',
                    followed
                      ? darkMode
                        ? 'border border-zinc-700 bg-zinc-800 text-zinc-300'
                        : 'border border-zinc-200 bg-zinc-100 text-zinc-600'
                      : 'border border-[#ff2442] text-[#ff2442] hover:bg-[#ff2442]/10',
                  )}
                >
                  {followed ? (zh ? '已关注' : 'Following') : zh ? '关注' : 'Follow'}
                </button>
                <Share2 className={cn('size-4', darkMode ? 'text-zinc-300' : 'text-zinc-600')} />
              </div>
            </div>
          }
          bottomBar={
            <div
              className={cn(
                'flex items-center gap-2.5 border-t px-3 py-2',
                darkMode ? 'border-zinc-800 bg-[#161618]' : 'border-zinc-100 bg-white',
              )}
            >
              <div
                className={cn(
                  'flex min-w-0 flex-1 items-center rounded-full px-3 py-1.5 text-[11.5px]',
                  darkMode ? 'bg-[#252529] text-zinc-400' : 'bg-[#f4f4f6] text-[#999999]',
                )}
              >
                <span className="truncate">{zh ? '说点什么...' : 'Say something...'}</span>
              </div>
              <button
                type="button"
                onClick={() => setLiked((v) => !v)}
                className="flex shrink-0 cursor-pointer items-center gap-1 text-[11px] tabular-nums"
              >
                <Heart
                  className={cn(
                    'size-4 transition-colors',
                    liked ? 'fill-[#ff2442] text-[#ff2442]' : darkMode ? 'text-zinc-300' : 'text-zinc-700',
                  )}
                />
                <span className={darkMode ? 'text-zinc-300' : 'text-zinc-700'}>{likesText}</span>
              </button>
              <button
                type="button"
                onClick={() => setCollected((v) => !v)}
                className="flex shrink-0 cursor-pointer items-center gap-1 text-[11px] tabular-nums"
              >
                <Star
                  className={cn(
                    'size-4 transition-colors',
                    collected ? 'fill-[#ffb800] text-[#ffb800]' : darkMode ? 'text-zinc-300' : 'text-zinc-700',
                  )}
                />
                <span className={darkMode ? 'text-zinc-300' : 'text-zinc-700'}>{collectsText}</span>
              </button>
              <div className="flex shrink-0 items-center gap-1 text-[11px] tabular-nums">
                <MessageCircle className={cn('size-4', darkMode ? 'text-zinc-300' : 'text-zinc-700')} />
                <span className={darkMode ? 'text-zinc-300' : 'text-zinc-700'}>{commentsText}</span>
              </div>
            </div>
          }
        >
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
          <div className="px-3.5 pt-2.5 pb-5">
            <h1 className="text-[16.5px] font-bold leading-[1.42] tracking-tight">
              {effectiveAst.meta.title || (zh ? '未命名小红书笔记' : 'Untitled Note')}
            </h1>
            {effectiveAst.meta.body && (
              <p
                className={cn(
                  'mt-2 whitespace-pre-wrap break-words text-[14px] leading-[1.68]',
                  darkMode ? 'text-[#e2e2e6]' : 'text-[#333333]',
                )}
              >
                {effectiveAst.meta.body}
              </p>
            )}
            {renderHashtags()}
            <div
              className={cn(
                'mt-3 text-[11.5px]',
                darkMode ? 'text-zinc-500' : 'text-[#999999]',
              )}
            >
              {dateLocationLine}
            </div>
          </div>
        </PhoneDeviceFrame>
        )}
      </AutoFitDeviceViewport>
    </PreviewDotGridStage>
  );

  /**
   * Authentic Real Xiaohongshu PC Web (`xiaohongshu.com/explore`) Desktop Modal Preview:
   * - Mounted on `PreviewDotGridStage` + `AutoFitDeviceViewport` + `DesktopBrowserFrame` (`xiaohongshu.com/explore`)
   * - Real Xiaohongshu PC top nav bar (red wordmark pill, rounded search input, Discover/Publish/Inbox)
   * - Subtle dimmed Explore feed backdrop behind the iconic floating `rounded-[20px]` 2-column detail modal
   * - Left (~50%): crisp full-height 3:4 carousel stage with hover arrows, `改这张`, zoom lightbox & dots
   * - Right (~50%): sticky author + solid `#ff2442` follow bar, scrollable title/body/hashtags/comments,
   *   and real desktop single-row bottom comment input + heart/star/comment/share counters
   */
  const renderPcWebNotePreview = (fillViewport: boolean) => (
    <PreviewDotGridStage
      darkMode={darkMode}
      fillViewport={fillViewport}
      bottomSlot={renderThumbnailStrip()}
    >
      <AutoFitDeviceViewport
        naturalWidth={980}
        naturalHeight={700}
        minScale={0.38}
        fitAxis={fillViewport ? 'both' : 'width'}
        locale={locale}
        darkMode={darkMode}
        dataTestId="xhs-pc-autofit"
      >
        <DesktopBrowserFrame
          urlLabel="xiaohongshu.com/explore"
          darkMode={darkMode}
          fillContainer
          dataTestId="xhs-pc-preview"
        >
          {/* Real Xiaohongshu PC Web Header Bar */}
          <div
            className={cn(
              'flex h-[48px] shrink-0 items-center justify-between gap-4 border-b px-5 select-none',
              darkMode
                ? 'border-zinc-800 bg-[#141417] text-zinc-200'
                : 'border-zinc-100 bg-white text-zinc-800',
            )}
          >
            <span className="inline-flex shrink-0 items-center rounded-full bg-[#ff2442] px-3 py-1 text-[13px] font-black tracking-tight text-white">
              {zh ? '小红书' : 'RED'}
            </span>
            <div
              className={cn(
                'flex h-[32px] max-w-[340px] flex-1 items-center justify-between rounded-full px-3.5 text-[12px]',
                darkMode ? 'bg-[#222228] text-zinc-400' : 'bg-[#f5f5f5] text-zinc-400',
              )}
            >
              <span className="truncate">{zh ? '搜索小红书' : 'Search Xiaohongshu'}</span>
              <Search className="size-3.5 shrink-0 opacity-75" />
            </div>
            <div className="flex shrink-0 items-center gap-4 text-[12.5px]">
              <span className="font-semibold">{zh ? '发现' : 'Explore'}</span>
              <span className="opacity-60">{zh ? '发布' : 'Publish'}</span>
              <span className="opacity-60">{zh ? '通知' : 'Alerts'}</span>
            </div>
          </div>

          {/* Dimmed Explore Feed Backdrop + Centered Authentic 2-Column Note Detail Modal */}
          <div
            className={cn(
              'relative flex min-h-0 flex-1 items-center justify-center overflow-hidden px-6 py-3',
              darkMode ? 'bg-[#0e0e11]' : 'bg-[#f3f3f4]',
            )}
          >
            <div
              data-testid="xhs-pc-detail-modal"
              className={cn(
                'mx-auto grid h-full max-h-[582px] w-full max-w-[820px] grid-cols-[49%_51%] overflow-hidden rounded-[20px] border shadow-[0_20px_50px_-14px_rgba(0,0,0,0.2)]',
                darkMode
                  ? 'border-zinc-800 bg-[#18181c] text-[#f2f2f2]'
                  : 'border-zinc-200/80 bg-white text-[#222222]',
              )}
            >
              {/* Left Column (49%): Crisp 3:4 Media Gallery Stage */}
              <div className={cn('min-h-0 min-w-0 border-r', darkMode ? 'border-zinc-800' : 'border-zinc-100')}>
                {renderCarouselStage('pc')}
              </div>

              {/* Right Column (51%): Sticky Author Bar + Scrollable Note & Comments + Sticky Engagement Bar */}
              <div className="flex h-full min-h-0 min-w-0 flex-col">
              {/* Sticky Top Author Bar (Real Xiaohongshu Desktop Style) */}
              <div
                className={cn(
                  'flex h-[62px] shrink-0 items-center justify-between gap-2 border-b px-5',
                  darkMode ? 'border-zinc-800 bg-[#18181c]' : 'border-zinc-100 bg-white',
                )}
              >
                <div className="flex min-w-0 items-center gap-2.5">
                  <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#ff2442] to-[#ff6b81] text-[13.5px] font-bold text-white shadow-2xs">
                    {authorInitial}
                  </div>
                  <span className="truncate text-[14.5px] font-semibold">{authorName}</span>
                </div>
                <button
                  type="button"
                  onClick={() => setFollowed((v) => !v)}
                  className={cn(
                    'shrink-0 cursor-pointer rounded-full px-5 py-1.5 text-[12.5px] font-semibold transition-colors',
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

              {/* Independently Scrollable Middle Content + Comments Area */}
              <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4 [scrollbar-gutter:stable]">
                <h1 className="text-[18px] font-bold leading-[1.42] tracking-tight">
                  {effectiveAst.meta.title || (zh ? '未命名小红书笔记' : 'Untitled Note')}
                </h1>
                {effectiveAst.meta.body && (
                  <p
                    className={cn(
                      'mt-2.5 whitespace-pre-wrap break-words text-[14.5px] leading-[1.72]',
                      darkMode ? 'text-[#e2e2e6]' : 'text-[#333333]',
                    )}
                  >
                    {effectiveAst.meta.body}
                  </p>
                )}
                {renderHashtags()}
                <div className={cn('mt-3.5 text-[12px]', darkMode ? 'text-zinc-500' : 'text-[#999999]')}>
                  {dateLocationLine}
                </div>

                {/* Hairline Divider + Authentic Xiaohongshu PC Comments Thread */}
                <div className={cn('mt-4 border-t pt-4', darkMode ? 'border-zinc-800' : 'border-zinc-100')}>
                  <div className={cn('mb-3.5 text-[12.5px] font-medium', darkMode ? 'text-zinc-400' : 'text-zinc-500')}>
                    {zh ? `共 ${commentsText} 条评论` : `${commentsText} comments`}
                  </div>
                  <div className="space-y-3.5 text-[13px]">
                    <div className="flex items-start gap-2.5">
                      <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-rose-500/15 text-[11px] font-bold text-[#ff2442]">
                        小
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className={cn('text-[12px]', darkMode ? 'text-zinc-400' : 'text-zinc-500')}>
                          {zh ? '灵感收藏家' : 'Reader'}
                        </div>
                        <p className={cn('mt-0.5 leading-snug', darkMode ? 'text-zinc-200' : 'text-zinc-800')}>
                          {zh ? '排版太清晰了，马住慢慢看！' : 'Super crisp slides, bookmarked!'}
                        </p>
                        <div className="mt-1 flex items-center gap-3 text-[11px] text-muted-foreground">
                          <span>{zh ? '2 小时前 · 上海' : '2h ago'}</span>
                          <span>{zh ? '回复' : 'Reply'}</span>
                        </div>
                      </div>
                      <div className="flex shrink-0 flex-col items-center gap-0.5 text-[10px] text-muted-foreground tabular-nums">
                        <Heart className="size-3.5" />
                        <span>26</span>
                      </div>
                    </div>
                    <div className="flex items-start gap-2.5">
                      <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-amber-500/15 text-[11px] font-bold text-amber-600 dark:text-amber-400">
                        薯
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className={cn('text-[12px]', darkMode ? 'text-zinc-400' : 'text-zinc-500')}>
                          {zh ? '笔记搭子' : 'Creator'}
                        </div>
                        <p className={cn('mt-0.5 leading-snug', darkMode ? 'text-zinc-200' : 'text-zinc-800')}>
                          {zh ? '求更新下一期干货卡片～' : 'Looking forward to the next carousel!'}
                        </p>
                        <div className="mt-1 flex items-center gap-3 text-[11px] text-muted-foreground">
                          <span>{zh ? '刚刚 · 北京' : 'Just now'}</span>
                          <span>{zh ? '回复' : 'Reply'}</span>
                        </div>
                      </div>
                      <div className="flex shrink-0 flex-col items-center gap-0.5 text-[10px] text-muted-foreground tabular-nums">
                        <Heart className="size-3.5" />
                        <span>12</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Authentic Real Xiaohongshu PC Sticky Bottom Bar */}
              <div
                className={cn(
                  'shrink-0 border-t px-4 py-3',
                  darkMode ? 'border-zinc-800 bg-[#18181c]' : 'border-zinc-100 bg-white',
                )}
              >
                <div className="flex items-center gap-3">
                  <div
                    className={cn(
                      'min-w-0 flex-1 truncate rounded-full px-3.5 py-2 text-[12px]',
                      darkMode ? 'bg-[#252529] text-zinc-400' : 'bg-[#f5f5f5] text-[#999999]',
                    )}
                  >
                    {zh ? '说点什么...' : 'Add a comment...'}
                  </div>
                  <div className="flex shrink-0 items-center gap-3 text-[12px] tabular-nums">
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
                    <Share2 className={cn('size-4', darkMode ? 'text-zinc-400' : 'text-zinc-500')} />
                  </div>
                </div>
              </div>
              </div>
            </div>
          </div>
        </DesktopBrowserFrame>
      </AutoFitDeviceViewport>
    </PreviewDotGridStage>
  );

  return (
    <>
      <LiveCanvasShell<StudioViewMode>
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
        itemCount={effectiveAst.cards.length}
        stickyScrollEnabled={false}
        useStageScrollWrapper={false}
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
            <div
              role="group"
              aria-label={zh ? '切换小红书预览视口' : 'Xiaohongshu viewport'}
              className="inline-flex rounded-lg border border-border/70 bg-muted/40 p-0.5 text-[10.5px]"
            >
              <button
                type="button"
                data-testid="xhs-viewport-mobile"
                aria-pressed={device === 'mobile'}
                onClick={() => setDevice('mobile')}
                className={cn(
                  'inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 font-medium transition-colors',
                  device === 'mobile'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Smartphone className="size-3" />
                <span>{zh ? '手机' : 'Mobile'}</span>
              </button>
              <button
                type="button"
                data-testid="xhs-viewport-pc"
                aria-pressed={device === 'pc'}
                onClick={() => setDevice('pc')}
                className={cn(
                  'inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 font-medium transition-colors',
                  device === 'pc'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Monitor className="size-3" />
                <span>PC</span>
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
        alertAction={alertAction}
        compliance={
          isStreaming || !report
            ? {
                status: 'passed',
                statusLabel: zh
                  ? `实时渲染中 · ${effectiveAst.cards.length} 张卡片`
                  : `Rendering live · ${effectiveAst.cards.length} slides`,
                budgetLabel: `${zh ? '卡片' : 'Cards'} ${effectiveAst.cards.length}/${XIAOHONGSHU_LIMITS.maxCards}`,
                metaLabel: zh ? '流式完成后自动核验' : 'Checks run on completion',
                issues: [],
              }
            : {
                status: report.status,
                statusLabel: zh
                  ? report.status === 'failed'
                    ? '小红书规范阻断'
                    : report.status === 'warnings'
                      ? '小红书规范提示'
                      : '小红书规范通过'
                  : report.status === 'failed'
                    ? 'Checks failed'
                    : report.status === 'warnings'
                      ? 'Checks warnings'
                      : 'Checks passed',
                budgetLabel: `${zh ? '正文' : 'Body'} ${report.metrics.bodyChars}/${report.metrics.maxBodyChars}`,
                budgetRatio: bodyRatio,
                extraBadges: [
                  `${zh ? '标题' : 'Title'} ${report.metrics.titleChars}/${report.metrics.maxTitleChars}`,
                  `${zh ? '卡片' : 'Cards'} ${report.metrics.cardCount}/${report.metrics.maxCards}`,
                  `${zh ? '话题' : 'Tags'} ${report.metrics.hashtagCount}/${report.metrics.maxHashtags}`,
                ],
                metaLabel: zh ? '3:4 图文核查' : '3:4 Note Checks',
                emptyPassMessage: zh
                  ? '标题、正文、3:4 卡片数量、话题标签与无脚本 SVG 校验全部通过。'
                  : 'Title, body, 3:4 slide count, hashtags, and scriptless SVG checks all passed.',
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
              disabled={isStreaming || hasForbiddenMarkup}
              className="h-7 gap-1 px-2.5 text-[11px]"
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
                exportBusy ||
                !canExportCommitted ||
                !activeCard ||
                hasForbiddenMarkup ||
                (singleSlideExportGate !== null && !singleSlideExportGate.safe) ||
                (exportGate !== null && !exportGate.safe)
              }
              title={zh ? '导出当前卡片为 1080×1440 高清 PNG（可直接上传小红书）' : 'Export active slide as 1080×1440 PNG'}
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={() => void handleDownloadActivePng()}
            >
              {exportBusy ? <Loader2 className="size-3 animate-spin" /> : <ImageDown className="size-3" />}
              <span>{zh ? '本页 PNG' : 'Slide PNG'}</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              size="xs"
              disabled={exportBusy || !canExportCommitted || (exportGate !== null && !exportGate.safe)}
              title={zh ? '本地打包全套 1080×1440 高清 PNG 与文案文本（ZIP）' : 'Download all 1080×1440 PNG slides + caption (local ZIP)'}
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={() => void handleDownloadLocalPngZip()}
            >
              <Package className="size-3" />
              <span>{zh ? '全套 PNG (ZIP)' : 'All PNG (ZIP)'}</span>
            </Button>
            <Button
              type="button"
              variant="ghost"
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
              <span>{zh ? '单页 SVG' : 'Slide SVG'}</span>
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="xs"
              disabled={!canExportCommitted || (exportGate !== null && !exportGate.safe)}
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={handleDownloadFullBundle}
            >
              <FileCode2 className="size-3" />
              <span>{zh ? '离线网页包' : 'HTML Pack'}</span>
            </Button>
            <Button
              type="button"
              variant="secondary"
              size="xs"
              disabled={!canExportCommitted}
              title={
                isLocalHost
                  ? zh
                    ? '打开本地离线二维码交接（自动检测本地地址并支持 ZIP 下载）'
                    : 'Open local offline QR handoff with ZIP download'
                  : zh
                    ? '打开手机扫码交接'
                    : 'Open mobile QR handoff'
              }
              className="h-7 gap-1 px-2 text-[11px]"
              onClick={() => void handleOpenMobileHandoff()}
            >
              <QrCode className="size-3" />
              <span>{zh ? '手机扫码交接' : 'Mobile QR'}</span>
            </Button>
          </div>
        }
      >
        {mode === 'source' ? (
          <div className="flex min-h-0 min-w-0 flex-1 flex-col p-2.5">
            <LiveCodeStreamPane
              dataTestId="xhs-live-code-pane"
              jsonlSource={jsonlSource}
              locale={locale}
              isStreaming={isStreaming}
              activeTab={sourceTab}
              onTabChange={setSourceTab}
              secondarySource={slideSvgs[safeSlideIdx] || ''}
              jsonlTabLabel={zh ? '实时 JSONL 源码' : 'Live JSONL'}
              secondaryTabLabel={zh ? `第 ${safeSlideIdx + 1} 张独立 SVG` : `Slide ${safeSlideIdx + 1} SVG`}
              secondaryStatusLabel="900×1200 · SVG"
              emptyJsonlMessage={zh ? '等待 xiaohongshu-note 结构化流输出…' : 'Waiting for xiaohongshu-note JSONL stream…'}
            />
          </div>
        ) : mode === 'split' ? (
          <LiveStudioSplitPane
            dataTestId="xhs-split-live-stage"
            locale={locale}
            stickyRightScroll={false}
            left={
              <LiveCodeStreamPane
                dataTestId="xhs-split-code-pane"
                jsonlSource={jsonlSource}
                locale={locale}
                isStreaming={isStreaming}
                activeTab={splitSourceTab}
                onTabChange={setSplitSourceTab}
                secondarySource={slideSvgs[safeSlideIdx] || ''}
                jsonlTabLabel={zh ? 'JSONL 实时流' : 'JSONL Stream'}
                secondaryTabLabel={zh ? `第 ${safeSlideIdx + 1} 张 SVG` : `Slide ${safeSlideIdx + 1} SVG`}
                jsonlStatusLabel={`${effectiveAst.cards.length} ${zh ? '张卡片' : 'cards'}`}
                secondaryStatusLabel="900×1200 · SVG"
                emptyJsonlMessage={zh ? '等待 xiaohongshu-note 结构化流输出…' : 'Waiting for xiaohongshu-note JSONL stream…'}
              />
            }
            right={
              device === 'mobile' ? renderMobileNotePreview(false) : renderPcWebNotePreview(false)
            }
          />
        ) : (
          device === 'mobile' ? renderMobileNotePreview(true) : renderPcWebNotePreview(true)
        )}
      </LiveCanvasShell>

      <PreviewLightboxModal
        open={lightboxOpen}
        title={
          activeCard
            ? `${buildXiaohongshuSlideFilename(safeSlideIdx, activeCard.type, 'png')} · ${describeXiaohongshuCardLabel(activeCard, locale)}`
            : effectiveAst.meta.title || effectiveAst.noteId
        }
        currentIndex={safeSlideIdx}
        totalCount={effectiveAst.cards.length}
        darkMode={darkMode}
        restoreFocusRef={carouselLightboxTriggerRef}
        editLabel={host && canExportCommitted && activeCard ? (zh ? '改这张' : 'Edit slide') : undefined}
        onEditCurrent={
          host && canExportCommitted && activeCard
            ? () => handlePrefillCardEdit(activeCard, safeSlideIdx)
            : undefined
        }
        onClose={() => setLightboxOpen(false)}
        onSelectIndex={(idx) => selectSlide(idx, effectiveAst.cards.length)}
        renderCurrent={() =>
          activeCard ? (
            <MemoXiaohongshuCardLiveView
              card={activeCard}
              themeId={effectiveAst.theme}
              slideIndex={safeSlideIdx}
              totalSlides={effectiveAst.cards.length}
              meta={cardMeta}
            />
          ) : null
        }
        renderThumbnail={(idx) => {
          const card = effectiveAst.cards[idx];
          if (!card) return null;
          return (
            <MemoXiaohongshuCardLiveView
              card={card}
              themeId={effectiveAst.theme}
              slideIndex={idx}
              totalSlides={effectiveAst.cards.length}
              meta={cardMeta}
              compact
            />
          );
        }}
      />

      <LocalQrHandoffModal
        open={handoffOpen}
        title={zh ? '小红书图文手机扫码交接' : 'Xiaohongshu Mobile Handoff'}
        handoffUrl={handoffUrl}
        expiresAtUnixSec={handoffExpiresAt}
        status={handoffStatus}
        locale={zh ? 'zh' : 'en'}
        busy={exportBusy}
        onClose={() => setHandoffOpen(false)}
        onRevoke={() => {
          setHandoffStatus('revoked');
          toast.info(zh ? '已撤销本次交接凭证' : 'Handoff revoked');
        }}
        onConfirm={() => {
          setHandoffStatus('user_confirmed');
          toast.success(zh ? '已记录用户自述完成交接' : 'Marked handoff self-confirmed');
        }}
        onDownloadZipFallback={() => void handleHandoffZipDownload()}
      />
    </>
  );
}
