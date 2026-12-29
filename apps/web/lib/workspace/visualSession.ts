import type { Locale } from '../i18n/index.ts';

export type FollowPolicy = 'auto' | 'pinned';
export type ReplayMode = 'video' | 'event_timeline' | 'step_only';
export type ReplaySpeed = 0.5 | 1 | 1.5 | 2 | 4;
export const REPLAY_SPEEDS: readonly ReplaySpeed[] = [0.5, 1, 1.5, 2, 4];
export type ActivitySurface = 'browser' | 'shell' | 'code' | 'file' | 'system';

export type LiveHudPhase = 'running' | 'completed' | 'failed' | 'human_required';

export interface LiveHudAction {
  actionId: string;
  sessionId?: string;
  toolName: string;
  capability?: string;
  phase: LiveHudPhase;
  label: string;
  isVisual: boolean;
  surface: ActivitySurface;
  command?: string;
  code?: string;
  path?: string;
  stdout?: string;
  stderr?: string;
  exitCode?: number | null;
  updatedAt: number;
}

export interface ReplayTimelineEventInput {
  event_id: string;
  seq: number;
  kind: string;
  summary: string;
  created_at?: string | number;
  payload?: Record<string, unknown>;
}

export interface ReplayTimelineEntry {
  index: number;
  eventId: string;
  seq: number;
  kind: string;
  label: string;
  /** Compact logical playback offset in milliseconds (0..totalDurationMs) */
  offsetMs: number;
  /** Duration until next event in compact playback timeline */
  segmentDurationMs: number;
  /** Original real-world gap before this event (ms) */
  realGapMs: number;
  /** Non-zero when a long idle gap (>10s) was compressed */
  compressedIdleSeconds: number;
  /** Most recent known frame_asset_id at or before this event */
  activeFrameAssetId: string | null;
  /** True when this event itself introduces a new visual frame or milestone */
  isChapter: boolean;
}

export interface ReplayTimeline {
  mode: ReplayMode;
  entries: ReplayTimelineEntry[];
  chapters: ReplayTimelineEntry[];
  totalDurationMs: number;
}

const VISUAL_TOOL_NAMES = new Set([
  'sandbox_browser_open',
  'sandbox_browser_snapshot',
  'sandbox_browser_action',
]);

export function isVisualToolName(toolName: string | undefined | null, args?: Record<string, unknown>): boolean {
  if (!toolName) return false;
  if (VISUAL_TOOL_NAMES.has(toolName)) return true;
  if (toolName === 'sandbox_ensure_capability') {
    const cap = String(args?.capability ?? '').toLowerCase();
    return cap === 'full' || cap === 'desktop' || cap === 'browser';
  }
  return false;
}

export function classifyActivitySurface(
  toolName: string | undefined | null,
  kind?: string | null,
): ActivitySurface {
  const tn = (toolName ?? '').trim().toLowerCase();
  if (VISUAL_TOOL_NAMES.has(tn) || kind === 'frame.captured') return 'browser';
  if (tn === 'sandbox_exec') return 'shell';
  if (tn === 'sandbox_python') return 'code';
  if (
    tn === 'sandbox_write_file' ||
    tn === 'sandbox_read_file' ||
    tn === 'sandbox_list_files' ||
    kind === 'file.changed'
  ) {
    return 'file';
  }
  return 'system';
}

export function isOverlaySurface(surface: ActivitySurface | undefined | null): boolean {
  return surface === 'shell' || surface === 'code' || surface === 'file';
}

/**
 * Decide whether the Computer panel stage should switch cleanly into a full-height styled
 * Terminal / Code Output view instead of showing an empty "no visual frame" placeholder box.
 */
export function shouldUseAdaptiveFullHeightTerminal(params: {
  hasVisualFrame: boolean;
  hasLiveVisualConnection: boolean;
  screenMode: 'timeline' | 'browser' | 'desktop' | 'terminal';
  surface?: ActivitySurface | null;
  viewMode?: 'live' | 'replay';
}): boolean {
  if (params.hasVisualFrame || params.hasLiveVisualConnection) return false;
  if (params.viewMode !== 'replay' && (params.screenMode === 'browser' || params.screenMode === 'desktop')) {
    return false;
  }
  return params.surface !== 'browser';
}

/**
 * Format a clean localized chapter title for both VideoReplayPlayer and timeline cards.
 */
export function formatReplayChapterTitle(
  ch: {
    tool_name?: string;
    surface?: ActivitySurface | string;
    label?: string;
    command?: string;
    path?: string;
    url?: string;
    kind?: string;
  },
  locale: Locale,
): string {
  const isZh = locale === 'zh-CN';
  const tn = (ch.tool_name ?? '').trim();
  if (tn === 'sandbox_browser_open') {
    let host = ch.url || '';
    if (host) {
      try {
        host = new URL(host.startsWith('http') ? host : `https://${host}`).hostname;
      } catch {
        host = host.slice(0, 32);
      }
    }
    return isZh ? `打开网页${host ? ` · ${host}` : ''}` : `Open page${host ? ` · ${host}` : ''}`;
  }
  if (tn === 'sandbox_browser_snapshot') {
    return isZh ? '观察浏览器页面' : 'Inspect browser page';
  }
  if (tn === 'sandbox_browser_action') {
    const raw = (ch.label ?? '').toLowerCase();
    if (raw.includes('type')) return isZh ? '页面输入内容' : 'Type into page';
    if (raw.includes('click')) return isZh ? '点击页面元素' : 'Click page element';
    if (raw.includes('scroll')) return isZh ? '滚动浏览页面' : 'Scroll page';
    if (raw.includes('extract')) return isZh ? '提取页面内容' : 'Extract page content';
    if (raw.includes('press')) return isZh ? '浏览器按键操作' : 'Press key in browser';
    return isZh ? '操作浏览器' : 'Browser action';
  }
  if (tn === 'sandbox_exec') {
    const cmd = (ch.command ?? '').trim().split('\n')[0]?.slice(0, 48) ?? '';
    return isZh ? `执行 Shell${cmd ? ` · ${cmd}` : ''}` : `Run Shell${cmd ? ` · ${cmd}` : ''}`;
  }
  if (tn === 'sandbox_python') {
    return isZh ? '运行 Python 脚本' : 'Run Python script';
  }
  if (tn === 'sandbox_write_file' || ch.kind === 'file.changed') {
    const name = ch.path ? ch.path.split('/').pop() : '';
    return isZh ? `写入文件${name ? ` · ${name}` : ''}` : `Write file${name ? ` · ${name}` : ''}`;
  }
  if (tn === 'sandbox_read_file') {
    const name = ch.path ? ch.path.split('/').pop() : '';
    return isZh ? `读取文件${name ? ` · ${name}` : ''}` : `Read file${name ? ` · ${name}` : ''}`;
  }
  if (tn === 'sandbox_list_files') {
    return isZh ? '浏览工作区文件' : 'List workspace files';
  }
  if (ch.kind === 'control.acquired') {
    return isZh ? '人工接管控制' : 'Human control takeover';
  }
  if (ch.kind === 'plan.updated') {
    return isZh ? '更新执行计划' : 'Updated execution plan';
  }
  return ch.label || tn || (isZh ? '沙箱步骤' : 'Sandbox step');
}

/**
 * Pure state-machine guard deciding whether an incoming live visual tool event
 * should automatically transition the sandbox viewer to live RFB streaming.
 */
export function shouldAutoFollowVisualTool(input: {
  followPolicy: FollowPolicy;
  activeSurface: 'screen' | 'files';
  viewMode: 'live' | 'replay';
  humanControlActive: boolean;
  toolName: string;
  args?: Record<string, unknown>;
}): boolean {
  if (input.followPolicy !== 'auto') return false;
  if (input.activeSurface !== 'screen') return false;
  if (input.viewMode !== 'live') return false;
  if (input.humanControlActive) return false;
  return isVisualToolName(input.toolName, input.args);
}

/**
 * Format a concise, privacy-safe Live Action HUD label (never displays raw typed text).
 */
export function formatLiveHudLabel(
  toolName: string,
  args: Record<string, unknown> | undefined,
  phase: LiveHudPhase,
  locale: Locale,
): string {
  const isZh = locale === 'zh-CN';
  if (phase === 'human_required') {
    return isZh ? '检测到验证或登录限制，请点击「接管控制」人工完成' : 'Verification/login detected — click Take Over to continue';
  }
  if (toolName === 'sandbox_browser_open') {
    const rawUrl = typeof args?.url === 'string' ? args.url.trim() : '';
    let host = rawUrl;
    try {
      host = new URL(rawUrl.startsWith('http') ? rawUrl : `https://${rawUrl}`).hostname;
    } catch {
      host = rawUrl.slice(0, 32);
    }
    if (phase === 'completed') return isZh ? `已打开 ${host || '网页'}` : `Opened ${host || 'page'}`;
    if (phase === 'failed') return isZh ? `打开 ${host || '网页'} 失败` : `Failed to open ${host || 'page'}`;
    return isZh ? `正在打开 ${host || '网页'}…` : `Opening ${host || 'page'}…`;
  }
  if (toolName === 'sandbox_browser_snapshot') {
    if (phase === 'completed') return isZh ? '已读取页面结构' : 'Page snapshot captured';
    return isZh ? '正在观察当前页面…' : 'Inspecting current page…';
  }
  if (toolName === 'sandbox_browser_action') {
    const act = args?.action && typeof args.action === 'object' ? (args.action as Record<string, unknown>) : args;
    const kind = String(act?.kind ?? '').toLowerCase();
    if (kind === 'type') {
      return phase === 'completed'
        ? isZh
          ? '已完成内容输入'
          : 'Finished typing'
        : isZh
          ? '正在输入框中键入内容…'
          : 'Typing into page input…';
    }
    if (kind === 'click') {
      const ref = typeof act?.ref === 'number' ? ` #${act.ref}` : '';
      return phase === 'completed'
        ? isZh
          ? `已点击页面元素${ref}`
          : `Clicked element${ref}`
        : isZh
          ? `正在点击页面元素${ref}…`
          : `Clicking element${ref}…`;
    }
    if (kind === 'scroll') {
      const dir = act?.direction === 'up' ? (isZh ? '向上' : 'up') : isZh ? '向下' : 'down';
      return phase === 'completed'
        ? isZh
          ? `已${dir}滚动页面`
          : `Scrolled ${dir}`
        : isZh
          ? `正在${dir}滚动浏览页面…`
          : `Scrolling ${dir}…`;
    }
    if (kind === 'extract') {
      return phase === 'completed'
        ? isZh
          ? '已提取当前页面内容'
          : 'Extracted visible content'
        : isZh
          ? '正在提取页面关键信息…'
          : 'Extracting page content…';
    }
    if (kind === 'press') {
      const key = String(act?.key ?? '');
      return isZh ? `按下按键 ${key}` : `Pressing ${key}`;
    }
    if (kind === 'back') return isZh ? '正在返回上一页…' : 'Navigating back…';
    if (kind === 'switch_tab') return isZh ? '正在切换浏览器标签…' : 'Switching browser tab…';
    return isZh ? '正在操作浏览器…' : 'Interacting with browser…';
  }
  if (toolName === 'sandbox_python') {
    return phase === 'completed'
      ? isZh
        ? 'Python 脚本执行完成'
        : 'Python script finished'
      : isZh
        ? '正在运行 Python 整理数据…'
        : 'Running Python script…';
  }
  if (toolName === 'sandbox_exec') {
    return phase === 'completed'
      ? isZh
        ? '沙箱命令执行完成'
        : 'Sandbox command finished'
      : isZh
        ? '正在执行沙箱命令…'
        : 'Running sandbox command…';
  }
  if (toolName === 'sandbox_write_file') {
    const p = typeof args?.path === 'string' ? args.path.split('/').pop() : '';
    return isZh ? `正在写入文件 ${p || ''}…`.trim() : `Writing ${p || 'file'}…`;
  }
  if (toolName === 'sandbox_ensure_capability') {
    return isZh ? '正在就绪可视化沙箱环境…' : 'Preparing visual sandbox environment…';
  }
  return isZh ? `正在执行 ${toolName}…` : `Running ${toolName}…`;
}

/**
 * Compress real-world inter-event intervals so short actions preserve authentic
 * rhythm while long idle/thinking pauses (10s..5m) are compactly bridged with
 * an explicit wait indicator.
 */
export function mapRealGapToCompactMs(realGapMs: number): { compactMs: number; compressedIdleSeconds: number } {
  if (!Number.isFinite(realGapMs) || realGapMs <= 0) {
    return { compactMs: 320, compressedIdleSeconds: 0 };
  }
  if (realGapMs < 240) {
    return { compactMs: Math.max(180, Math.round(realGapMs)), compressedIdleSeconds: 0 };
  }
  if (realGapMs <= 1600) {
    return { compactMs: Math.round(realGapMs), compressedIdleSeconds: 0 };
  }
  if (realGapMs <= 10000) {
    // Gently compress 1.6s..10s -> 1.6s..2.6s
    const extra = ((realGapMs - 1600) / 8400) * 1000;
    return { compactMs: Math.round(1600 + extra), compressedIdleSeconds: 0 };
  }
  // Long wait (>10s) compressed to ~2.8s with honest skipped-wait disclosure
  return {
    compactMs: 2800,
    compressedIdleSeconds: Math.round(realGapMs / 1000),
  };
}

function extractFrameAssetId(ev: ReplayTimelineEventInput): string | null {
  const payload = ev.payload;
  if (!payload || typeof payload !== 'object') return null;
  if (typeof payload.frame_asset_id === 'string' && payload.frame_asset_id) return payload.frame_asset_id;
  if (typeof payload.asset_id === 'string' && payload.asset_id) return payload.asset_id;
  const asset = payload.asset;
  if (asset && typeof asset === 'object' && typeof (asset as Record<string, unknown>).asset_id === 'string') {
    return String((asset as Record<string, unknown>).asset_id);
  }
  return null;
}

function parseTimestampMs(raw: string | number | undefined): number | null {
  if (typeof raw === 'number') {
    if (!Number.isFinite(raw) || raw <= 0) return null;
    // Veronica backend stores Unix timestamps in seconds (float/int < 1e12); convert to ms
    return raw < 1e12 ? Math.round(raw * 1000) : Math.round(raw);
  }
  if (!raw || typeof raw !== 'string') return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  if (/^\d+(\.\d+)?$/.test(trimmed)) {
    const n = Number(trimmed);
    if (Number.isFinite(n) && n > 0) return n < 1e12 ? Math.round(n * 1000) : Math.round(n);
  }
  const ms = Date.parse(trimmed);
  return Number.isFinite(ms) ? ms : null;
}

export function buildReplayTimeline(events: readonly ReplayTimelineEventInput[]): ReplayTimeline {
  if (events.length === 0) {
    return { mode: 'step_only', entries: [], chapters: [], totalDurationMs: 0 };
  }

  const timestamps = events.map((ev) => parseTimestampMs(ev.created_at));
  let validTsCount = 0;
  let monotonicOk = true;
  let prevValidTs: number | null = null;
  for (const ts of timestamps) {
    if (ts !== null) {
      validTsCount += 1;
      if (prevValidTs !== null && ts < prevValidTs - 2000) {
        monotonicOk = false;
      }
      prevValidTs = ts;
    }
  }
  const useRealTiming = events.length >= 2 && validTsCount >= Math.ceil(events.length * 0.7) && monotonicOk;

  const entries: ReplayTimelineEntry[] = [];
  let cursorMs = 0;
  let lastFrameId: string | null = null;

  for (let i = 0; i < events.length; i += 1) {
    const ev = events[i];
    const ownFrame = extractFrameAssetId(ev);
    if (ownFrame) lastFrameId = ownFrame;

    let realGapMs = 0;
    let compressedIdleSeconds = 0;
    if (i > 0) {
      const prevTs = timestamps[i - 1];
      const curTs = timestamps[i];
      if (useRealTiming && prevTs !== null && curTs !== null) {
        realGapMs = Math.max(0, curTs - prevTs);
        const mapped = mapRealGapToCompactMs(realGapMs);
        cursorMs += mapped.compactMs;
        compressedIdleSeconds = mapped.compressedIdleSeconds;
      } else {
        cursorMs += 650;
      }
    }

    const isChapter =
      i === 0 ||
      i === events.length - 1 ||
      Boolean(ownFrame) ||
      ev.kind === 'tool.started' ||
      ev.kind === 'file.changed' ||
      ev.kind === 'plan.updated';

    entries.push({
      index: i,
      eventId: ev.event_id,
      seq: ev.seq,
      kind: ev.kind,
      label: ev.summary || ev.kind,
      offsetMs: cursorMs,
      segmentDurationMs: 650,
      realGapMs,
      compressedIdleSeconds,
      activeFrameAssetId: lastFrameId,
      isChapter,
    });
  }

  // Fill segmentDurationMs per entry + brief tail hold on last entry
  for (let i = 0; i < entries.length; i += 1) {
    if (i < entries.length - 1) {
      entries[i].segmentDurationMs = Math.max(120, entries[i + 1].offsetMs - entries[i].offsetMs);
    } else {
      entries[i].segmentDurationMs = 900;
    }
  }

  const totalDurationMs =
    entries.length > 0 ? entries[entries.length - 1].offsetMs + entries[entries.length - 1].segmentDurationMs : 0;

  const mode: ReplayMode = events.length <= 1 || !useRealTiming ? 'step_only' : 'event_timeline';
  const chapters = entries.filter((e) => e.isChapter);

  return { mode, entries, chapters, totalDurationMs };
}

/**
 * Binary-search the active timeline entry for a given playback clock position (ms).
 */
export function resolveReplayPosition(timeline: ReplayTimeline, positionMs: number): ReplayTimelineEntry | null {
  const { entries } = timeline;
  if (entries.length === 0) return null;
  if (positionMs <= 0) return entries[0];
  let lo = 0;
  let hi = entries.length - 1;
  let ans = 0;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (entries[mid].offsetMs <= positionMs) {
      ans = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return entries[ans];
}
