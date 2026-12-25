'use client';

import React, { useEffect, useRef, useState } from 'react';
import {
  Ban,
  Camera,
  Keyboard,
  Maximize2,
  Minimize2,
  Monitor,
  Radio,
  RefreshCw,
  Terminal as TerminalIcon,
  Video,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { LiveActionHUD } from './LiveActionHUD';
import {
  ActivityStageOverlay,
  type ActivityOverlayData,
  type ActivityTerminalLogEntry,
} from './ActivityStageOverlay';
import { isOverlaySurface, type LiveHudAction } from '@/lib/workspace/visualSession';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  mapClientPointToVideoCoords,
  type LiveProtocolProfile,
} from '@/lib/workspace/liveControl';
import type {
  SandboxMetricsDetail,
  SandboxRevokedDetail,
  SandboxStateDetail,
  SandboxViewerElement,
} from '@/vendor/sandbox-viewer/index.js';

export interface LiveConnectionGrant {
  connection_id: string;
  slot: string;
  protocol_profile: LiveProtocolProfile;
  access_mode: 'view' | 'control';
  gateway_uri: string;
  connection_ticket: string;
  expires_at?: string;
  control_lease_id?: string;
  control_fence?: number;
}

export interface FrameSnapshotInfo {
  asset_id: string;
  slot: string;
  width?: number;
  height?: number;
  surface?: string;
  created_at?: number;
}

export interface FrameInputAction {
  kind: 'click' | 'contextmenu' | 'wheel' | 'key';
  x?: number;
  y?: number;
  deltaY?: number;
  key?: string;
  text?: string;
}

export type ViewerConnectionState = 'idle' | 'connecting' | 'connected' | 'disconnected' | 'revoked' | 'failed';

export interface ComputerLiveViewerProps {
  sessionId: string;
  activeConnection: LiveConnectionGrant | null;
  latestFrame: FrameSnapshotInfo | null;
  autoRefreshFrame: boolean;
  humanControlActive: boolean;
  capturingFrame: boolean;
  hasFrameSlot?: boolean;
  surfaceLabel?: string;
  hideHeader?: boolean;
  busy?: boolean;
  liveAction?: LiveHudAction | null;
  liveLogEntries?: ActivityTerminalLogEntry[];
  onOpenFile?: (path: string) => void;
  onOpenTerminal?: () => void;
  onOpenVideo?: () => void;
  onCaptureFrame: () => void;
  onToggleAutoFrame: () => void;
  onDisconnectConnection: () => void;
  onFrameInput?: (action: FrameInputAction) => void;
  onConnectionStateChange?: (state: ViewerConnectionState, detail?: string) => void;
}

const PROTOCOL_RFB = 'product-rfb.v1';
const PROTOCOL_TERMINAL = 'product-terminal.v1';

function isLoopbackHostname(hostname: string): boolean {
  const h = hostname.toLowerCase();
  return h === 'localhost' || h === '127.0.0.1' || h === '[::1]' || h === '::1';
}

function isSafeLiveGatewayUri(rawUri: string, protocol: LiveProtocolProfile): boolean {
  try {
    const parsed = new URL(rawUri);
    if (parsed.username || parsed.password || parsed.search || parsed.hash) return false;
    if (protocol === PROTOCOL_TERMINAL || protocol === PROTOCOL_RFB) {
      if (parsed.protocol === 'wss:') return true;
      return parsed.protocol === 'ws:' && isLoopbackHostname(parsed.hostname);
    }
    if (parsed.protocol === 'https:') return true;
    return parsed.protocol === 'http:' && isLoopbackHostname(parsed.hostname);
  } catch {
    return false;
  }
}

export function ComputerLiveViewer({
  sessionId,
  activeConnection,
  latestFrame,
  autoRefreshFrame,
  humanControlActive,
  capturingFrame,
  hasFrameSlot = false,
  surfaceLabel,
  hideHeader = false,
  busy = false,
  liveAction = null,
  liveLogEntries = [],
  onOpenFile,
  onOpenTerminal,
  onOpenVideo,
  onCaptureFrame,
  onToggleAutoFrame,
  onDisconnectConnection,
  onFrameInput,
  onConnectionStateChange,
}: ComputerLiveViewerProps) {
  const { t, locale } = useI18n();
  const [connState, setConnState] = useState<ViewerConnectionState>('idle');
  const [connDetail, setConnDetail] = useState<string>('');
  const [resolution, setResolution] = useState<{ width: number; height: number } | null>(null);
  const [rttMs, setRttMs] = useState<number | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showTextBar, setShowTextBar] = useState(false);
  const [quickTextInput, setQuickTextInput] = useState('');
  const [clickRipple, setClickRipple] = useState<{ left: number; top: number; seq: number } | null>(null);

  const stageWrapperRef = useRef<HTMLDivElement | null>(null);
  const viewerMountRef = useRef<HTMLDivElement | null>(null);
  const viewerElRef = useRef<SandboxViewerElement | null>(null);
  const frameImgRef = useRef<HTMLImageElement | null>(null);
  const lastWheelAtRef = useRef<number>(0);
  const onStateRef = useRef(onConnectionStateChange);
  onStateRef.current = onConnectionStateChange;

  // Keep latest activeConnection ref so connection effect only reconnects when
  // connection identity changes, NEVER when access_mode hot-switches on RFB!
  const activeConnRef = useRef(activeConnection);
  activeConnRef.current = activeConnection;

  const connKey = activeConnection
    ? `${activeConnection.connection_id}|${activeConnection.protocol_profile}|${activeConnection.gateway_uri}`
    : '';
  const connAccessMode = activeConnection?.access_mode ?? 'view';

  // Mount and connect the zero-CDN `<sandbox-viewer>` Web Component when a live connection is active.
  useEffect(() => {
    const updateState = (next: ViewerConnectionState, detail = '') => {
      setConnState(next);
      setConnDetail(detail);
      onStateRef.current?.(next, detail);
    };

    const conn = activeConnRef.current;
    if (!connKey || !conn) {
      setResolution(null);
      setRttMs(null);
      updateState('idle');
      return;
    }

    if (!isSafeLiveGatewayUri(conn.gateway_uri, conn.protocol_profile)) {
      updateState('failed', 'unsafe-gateway-uri');
      return;
    }

    let cancelled = false;
    let connectTimer: number | null = null;
    let mountedEl: SandboxViewerElement | null = null;

    setResolution(null);
    setRttMs(null);
    updateState('connecting');

    const onViewerState = (evt: Event) => {
      if (cancelled) return;
      const detail = (evt as CustomEvent<SandboxStateDetail>).detail;
      if (!detail?.state) return;
      updateState(detail.state, detail.detail ?? '');
    };

    const onViewerRevoked = (evt: Event) => {
      if (cancelled) return;
      const detail = (evt as CustomEvent<SandboxRevokedDetail>).detail;
      updateState('revoked', detail?.reason || 'session-revoked');
    };

    const onViewerMetrics = (evt: Event) => {
      if (cancelled) return;
      const detail = (evt as CustomEvent<SandboxMetricsDetail>).detail;
      if (!detail) return;
      if (detail.resolution && detail.resolution.width > 0 && detail.resolution.height > 0) {
        setResolution(detail.resolution);
      }
      if (typeof detail.rttMs === 'number' && Number.isFinite(detail.rttMs)) {
        setRttMs(detail.rttMs);
      }
    };

    void (async () => {
      try {
        const mod = await import('@/vendor/sandbox-viewer/index.js');
        if (cancelled || !viewerMountRef.current) return;
        mod.defineSandboxViewer('sandbox-viewer');

        const host = viewerMountRef.current;
        while (host.firstChild) {
          host.removeChild(host.firstChild);
        }

        const el = document.createElement('sandbox-viewer') as SandboxViewerElement;
        el.theme = 'dark';
        el.requireTLS = false;
        el.clipboardSync = false;
        el.readOnly = (activeConnRef.current?.access_mode ?? conn.access_mode) !== 'control';
        el.style.width = '100%';
        el.style.height = '100%';
        el.style.display = 'block';

        el.addEventListener('sandbox-state', onViewerState);
        el.addEventListener('sandbox-revoked', onViewerRevoked);
        el.addEventListener('sandbox-metrics', onViewerMetrics);

        host.appendChild(el);
        mountedEl = el;
        viewerElRef.current = el;

        // Defer grant assignment by one macrotask so React 19 StrictMode's synchronous
        // dev mount->unmount->remount cycle never double-consumes the single-use ticket.
        connectTimer = window.setTimeout(() => {
          if (cancelled || viewerElRef.current !== el) return;
          const latest = activeConnRef.current;
          if (!latest || latest.connection_id !== conn.connection_id) return;
          el.readOnly = latest.access_mode !== 'control';
          el.grant = {
            connection_id: latest.connection_id,
            protocol_profile: latest.protocol_profile,
            access_mode: latest.access_mode,
            gateway_uri: latest.gateway_uri,
            connection_ticket: latest.connection_ticket,
            expires_at: latest.expires_at,
          };
        }, 0);
      } catch (err) {
        if (!cancelled) {
          updateState('failed', err instanceof Error ? err.message : 'viewer-init-failed');
        }
      }
    })();

    return () => {
      cancelled = true;
      if (connectTimer !== null) {
        window.clearTimeout(connectTimer);
        connectTimer = null;
      }
      if (mountedEl) {
        mountedEl.removeEventListener('sandbox-state', onViewerState);
        mountedEl.removeEventListener('sandbox-revoked', onViewerRevoked);
        mountedEl.removeEventListener('sandbox-metrics', onViewerMetrics);
        try {
          mountedEl.disconnect();
        } catch {
          // ignore disconnect errors on teardown
        }
        if (mountedEl.parentNode) {
          mountedEl.parentNode.removeChild(mountedEl);
        }
        if (viewerElRef.current === mountedEl) {
          viewerElRef.current = null;
        }
        mountedEl = null;
      }
    };
  }, [connKey]);

  // 0ms hot-switch readOnly & input focus on an active RFB / live viewer without reconnecting!
  useEffect(() => {
    const el = viewerElRef.current;
    if (!el || !connKey) return;
    const nextReadOnly = connAccessMode !== 'control';
    el.readOnly = nextReadOnly;
    if (!nextReadOnly) {
      try {
        el.focusInput();
      } catch {
        // ignore focus errors if canvas not yet ready
      }
    } else {
      setShowTextBar(false);
    }
  }, [connKey, connAccessMode]);

  // Track browser fullscreen state for the remote desktop/browser stage
  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(stageWrapperRef.current && document.fullscreenElement === stageWrapperRef.current));
    };
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  const handleToggleFullscreen = () => {
    const el = stageWrapperRef.current;
    if (!el) return;
    if (document.fullscreenElement === el) {
      void document.exitFullscreen().catch(() => {});
    } else {
      void el.requestFullscreen?.().catch(() => {});
    }
  };

  const liveOverlayData: ActivityOverlayData | null =
    liveAction &&
    liveAction.phase !== 'human_required' &&
    isOverlaySurface(liveAction.surface)
      ? {
          id: liveAction.actionId,
          surface: liveAction.surface,
          title: liveAction.label,
          status: liveAction.phase,
          command: liveAction.command,
          code: liveAction.code,
          path: liveAction.path,
          stdout: liveAction.stdout,
          stderr: liveAction.stderr,
          exitCode: liveAction.exitCode,
        }
      : null;

  // Render active live stream via official zero-CDN `<sandbox-viewer>`
  if (activeConnection) {
    const proto = activeConnection.protocol_profile;
    const isTerminal = proto === PROTOCOL_TERMINAL;
    const isRfb = proto === PROTOCOL_RFB;
    const isControl = activeConnection.access_mode === 'control';
    const connStateLabel =
      connState === 'connected'
        ? t('workspace.computer.stateConnected')
        : connState === 'connecting'
          ? t('workspace.computer.stateConnecting')
          : connState === 'revoked'
            ? t('workspace.computer.stateRevoked')
            : connState === 'failed'
              ? t('workspace.computer.stateFailed')
              : t('workspace.computer.stateDisconnected');

    const protocolBadgeLabel = isRfb
      ? 'RFB'
      : isTerminal
        ? 'PTY'
        : proto === 'product-browser-live.v1'
          ? 'Browser WebRTC'
          : 'Desktop WebRTC';

    return (
      <div
        ref={stageWrapperRef}
        data-testid="sandbox-live-viewer"
        data-live-protocol={proto}
        data-live-state={connState}
        data-live-mode={activeConnection.access_mode}
        className="flex h-full min-h-0 flex-col overflow-hidden bg-zinc-950 text-zinc-100"
      >
        {!hideHeader && (
        <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-900/85 px-3 py-1.5">
          <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10.5px]">
            {isTerminal ? (
              <TerminalIcon className="size-3 text-emerald-400" />
            ) : isRfb ? (
              <Monitor className="size-3 text-emerald-400" />
            ) : (
              <Video className="size-3 text-emerald-400" />
            )}
            <span className="truncate font-semibold text-zinc-100">
              {surfaceLabel || activeConnection.slot}
            </span>
            <Badge
              variant={
                connState === 'connected'
                  ? 'success'
                  : connState === 'revoked' || connState === 'failed'
                    ? 'destructive'
                    : 'secondary'
              }
              className="h-4 px-1.5 text-[9.5px]"
            >
              {connStateLabel}
            </Badge>
            <Badge variant={isControl ? 'warning' : 'outline'} className="h-4 px-1.5 text-[9.5px]">
              {isControl ? t('workspace.sandbox.modeControl') : t('workspace.sandbox.modeView')}
            </Badge>
            {resolution && (
              <span className="hidden text-[9.5px] text-zinc-400 sm:inline">
                {`${resolution.width}×${resolution.height}`}
              </span>
            )}
            {rttMs !== null && (
              <span className="hidden text-[9.5px] text-emerald-400/90 md:inline">
                {rttMs}ms
              </span>
            )}
          </div>
          <div className="flex shrink-0 items-center gap-1">
            {!isTerminal && isControl && connState === 'connected' && (
              <>
                <Button
                  type="button"
                  variant={showTextBar ? 'secondary' : 'ghost'}
                  size="xs"
                  className="h-6 px-1.5 text-[10px] text-zinc-300 hover:bg-zinc-800 hover:text-white"
                  title={locale === 'zh-CN' ? '快捷中文/UTF-8 输入栏' : 'Quick UTF-8 text input bar'}
                  onClick={() => setShowTextBar((v) => !v)}
                >
                  <Keyboard className="size-3" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-6 px-1.5 text-[10px] text-zinc-300 hover:bg-zinc-800 hover:text-white"
                  title={locale === 'zh-CN' ? '重同步画面尺寸' : 'Resync display viewport'}
                  onClick={() => viewerElRef.current?.requestResync()}
                >
                  <RefreshCw className="size-2.5" />
                </Button>
              </>
            )}
            {!isTerminal && connState === 'connected' && (
              <Button
                type="button"
                variant="ghost"
                size="xs"
                className="h-6 px-1.5 text-[10px] text-zinc-300 hover:bg-zinc-800 hover:text-white"
                title={
                  locale === 'zh-CN'
                    ? isFullscreen
                      ? '退出全屏'
                      : '全屏远程控制'
                    : isFullscreen
                      ? 'Exit fullscreen'
                      : 'Fullscreen remote control'
                }
                onClick={handleToggleFullscreen}
              >
                {isFullscreen ? <Minimize2 className="size-3" /> : <Maximize2 className="size-3" />}
              </Button>
            )}
            <Button
              type="button"
              variant="ghost"
              size="xs"
              className="h-6 px-2 text-[10px] text-zinc-300 hover:bg-zinc-800 hover:text-white"
              onClick={onDisconnectConnection}
            >
              <Ban className="size-2.5" />
              {t('workspace.computer.disconnect')}
            </Button>
          </div>
        </div>
        )}

        <div className="relative flex min-h-0 flex-1 flex-col bg-zinc-950">
          <div className={cn('relative min-h-0 flex-1 w-full', !isFullscreen && 'p-2')}>
            <div
              className={cn(
                'relative h-full w-full overflow-hidden bg-black',
                !isFullscreen && 'rounded-xl border border-zinc-800/80 shadow-xs',
              )}
            >
              <div
                ref={viewerMountRef}
                onClick={() => {
                  if (isControl) {
                    viewerElRef.current?.focusInput();
                  }
                }}
                className="relative h-full w-full overflow-hidden"
              />

              {!isTerminal && (
                <LiveActionHUD action={liveAction} humanControlActive={humanControlActive} />
              )}

              {connState === 'failed' && !isTerminal && hasFrameSlot && (
                <div className="pointer-events-auto absolute bottom-3 left-1/2 z-20 -translate-x-1/2">
                  <Button
                    type="button"
                    size="xs"
                    variant="secondary"
                    className="h-7 gap-1.5 px-3 text-[10.5px] shadow-lg"
                    onClick={() => {
                      onDisconnectConnection();
                      onCaptureFrame();
                    }}
                  >
                    <Camera className="size-3" />
                    {t('workspace.computer.captureFrame')}
                  </Button>
                </div>
              )}
            </div>
          </div>

          {!isTerminal && (
            <ActivityStageOverlay
              activity={liveOverlayData}
              alwaysVisible={!humanControlActive}
              logEntries={liveLogEntries}
              suppressed={humanControlActive}
              mode="live"
              onOpenFile={onOpenFile}
            />
          )}

          {!isTerminal && isControl && showTextBar && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!quickTextInput) return;
                viewerElRef.current?.sendText(quickTextInput);
                setQuickTextInput('');
                viewerElRef.current?.focusInput();
              }}
              className="flex shrink-0 items-center gap-1.5 border-t border-zinc-800/80 bg-zinc-900/95 px-2.5 py-1.5"
            >
              <input
                type="text"
                value={quickTextInput}
                onChange={(e) => setQuickTextInput(e.target.value)}
                placeholder={
                  locale === 'zh-CN'
                    ? '输入中文或粘贴 UTF-8 文本后按 Enter 发送到远程窗口…'
                    : 'Type UTF-8 text or paste and press Enter to send to remote window...'
                }
                className="h-6 min-w-0 flex-1 rounded border border-zinc-700 bg-zinc-950 px-2 text-[11px] text-zinc-100 placeholder:text-zinc-500 focus:border-amber-400 focus:outline-none"
              />
              <Button type="submit" size="xs" variant="secondary" className="h-6 px-2.5 text-[10px]">
                {locale === 'zh-CN' ? '发送' : 'Send'}
              </Button>
            </form>
          )}

          {(isControl || isTerminal) && (
          <div className="flex shrink-0 items-center justify-between gap-2 border-t border-zinc-800/80 bg-zinc-900/85 px-3 py-1.5 text-[10px]">
            <span className={cn('truncate', isControl ? 'text-amber-300' : 'text-zinc-400')}>
              {isTerminal
                ? isControl
                  ? t('workspace.computer.terminalInteractiveHint')
                  : t('workspace.computer.terminalReadOnlyHint')
                : isControl
                  ? isRfb
                    ? locale === 'zh-CN'
                      ? '原生 RFB 实时接管中 · 像素级清晰画面，支持拖拽/右键/滚轮、快捷键、中文输入与 0ms 无黑屏交还'
                      : 'Native RFB live control · Pixel-crisp 60fps desktop, drag, right-click, wheel, shortcuts & 0ms handback'
                    : locale === 'zh-CN'
                      ? '实时视频接管中 · 支持鼠标、滚轮与键盘输入'
                      : 'Live WebRTC control · Mouse, wheel & keyboard active'
                  : isRfb
                    ? locale === 'zh-CN'
                      ? '原生 RFB 只读观看中 · 点击上方「接管控制」即可 0ms 不断流接管'
                      : 'Native RFB view-only · Click Take Over above for 0ms seamless control'
                    : locale === 'zh-CN'
                      ? '实时视频观看中 · 点击上方「接管控制」即可操作'
                      : 'Live WebRTC view · Click Take Over above for control'}
              {connDetail && connState !== 'connected' ? ` (${connDetail})` : ''}
            </span>
            <span className="shrink-0 font-mono text-[9.5px] text-emerald-400/90">
              {protocolBadgeLabel}
            </span>
          </div>
          )}
        </div>
      </div>
    );
  }

  // Otherwise render Keyframe Live Snapshot Stage (if a frame exists or graphical capture is available)
  const frameUrl =
    latestFrame && sessionId
      ? `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer/assets/${encodeURIComponent(latestFrame.asset_id)}`
      : null;

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden bg-zinc-950 text-zinc-100">
      {!hideHeader && (
      <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-900/85 px-3 py-1.5">
        <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10.5px]">
          <Radio className={cn('size-3', autoRefreshFrame && !humanControlActive ? 'animate-pulse text-emerald-400' : 'text-emerald-500/80')} />
          <span className="truncate font-semibold text-zinc-100">
            {surfaceLabel || t('workspace.computer.liveScreenTitle')}
          </span>
          {latestFrame?.width && latestFrame?.height ? (
            <span className="font-mono text-[9.5px] text-zinc-400">
              {latestFrame.width}×{latestFrame.height}
            </span>
          ) : null}
        </div>
        {hasFrameSlot && (
          <div className="flex shrink-0 items-center gap-1">
            <Button
              type="button"
              variant={autoRefreshFrame ? 'secondary' : 'outline'}
              size="xs"
              className="h-6 border-zinc-700 bg-zinc-900 px-1.5 text-[10px] text-zinc-200 hover:bg-zinc-800"
              onClick={onToggleAutoFrame}
            >
              {autoRefreshFrame ? t('workspace.computer.autoFrameOn') : t('workspace.computer.autoFrameOff')}
            </Button>
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 border-zinc-700 bg-zinc-900 px-1.5 text-[10px] text-zinc-200 hover:bg-zinc-800"
              disabled={capturingFrame}
              onClick={onCaptureFrame}
            >
              {capturingFrame ? <RefreshCw className="size-2.5 animate-spin" /> : <Camera className="size-2.5" />}
              {t('workspace.computer.captureFrame')}
            </Button>
          </div>
        )}
      </div>
      )}

      {frameUrl ? (
        <div
          tabIndex={humanControlActive && onFrameInput ? 0 : -1}
          onKeyDown={(e) => {
            if (!humanControlActive || !onFrameInput) return;
            if (e.metaKey || e.ctrlKey) return;
            if (e.key === 'Enter' || e.key === 'Backspace' || e.key === 'Tab' || e.key === 'Escape' || e.key.startsWith('Arrow')) {
              e.preventDefault();
              onFrameInput({ kind: 'key', key: e.key });
            } else if (e.key.length === 1) {
              e.preventDefault();
              onFrameInput({ kind: 'key', text: e.key });
            }
          }}
          className="relative flex min-h-0 flex-1 flex-col bg-zinc-950 focus:outline-none"
        >
          <div className="relative flex min-h-0 flex-1 flex-col p-2">
            <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden rounded-xl border border-zinc-800/80 bg-black">
            <img
              ref={frameImgRef}
              src={frameUrl}
              alt={`frame-${latestFrame?.slot ?? 'computer'}`}
              draggable={false}
              onClick={(e) => {
                if (!humanControlActive || !onFrameInput) return;
                const el = frameImgRef.current;
                if (!el) return;
                const rect = el.getBoundingClientRect();
                const natW = latestFrame?.width || el.naturalWidth || rect.width;
                const natH = latestFrame?.height || el.naturalHeight || rect.height;
                const pt = mapClientPointToVideoCoords(e.clientX, e.clientY, rect, natW, natH);
                if (!pt) return;
                setClickRipple({ left: e.clientX - rect.left, top: e.clientY - rect.top, seq: Date.now() });
                onFrameInput({ kind: 'click', x: pt.x, y: pt.y });
              }}
              onContextMenu={(e) => {
                if (!humanControlActive || !onFrameInput) return;
                e.preventDefault();
                const el = frameImgRef.current;
                if (!el) return;
                const rect = el.getBoundingClientRect();
                const natW = latestFrame?.width || el.naturalWidth || rect.width;
                const natH = latestFrame?.height || el.naturalHeight || rect.height;
                const pt = mapClientPointToVideoCoords(e.clientX, e.clientY, rect, natW, natH);
                if (!pt) return;
                setClickRipple({ left: e.clientX - rect.left, top: e.clientY - rect.top, seq: Date.now() });
                onFrameInput({ kind: 'contextmenu', x: pt.x, y: pt.y });
              }}
              onWheel={(e) => {
                if (!humanControlActive || !onFrameInput) return;
                const now = Date.now();
                if (now - lastWheelAtRef.current < 260) return;
                lastWheelAtRef.current = now;
                const el = frameImgRef.current;
                if (!el) return;
                const rect = el.getBoundingClientRect();
                const natW = latestFrame?.width || el.naturalWidth || rect.width;
                const natH = latestFrame?.height || el.naturalHeight || rect.height;
                const pt = mapClientPointToVideoCoords(e.clientX, e.clientY, rect, natW, natH);
                if (!pt) return;
                onFrameInput({ kind: 'wheel', x: pt.x, y: pt.y, deltaY: Math.round(e.deltaY) });
              }}
              className={cn(
                'h-full w-full select-none rounded-xl object-contain',
                humanControlActive && onFrameInput && 'cursor-default',
              )}
            />
            {clickRipple && (
              <span
                key={clickRipple.seq}
                style={{ left: `${clickRipple.left}px`, top: `${clickRipple.top}px` }}
                className="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 size-5 animate-ping rounded-full border-2 border-amber-400/90"
              />
            )}
            </div>
          </div>
          <ActivityStageOverlay
            activity={liveOverlayData}
            alwaysVisible={!humanControlActive}
            logEntries={liveLogEntries}
            suppressed={humanControlActive}
            mode="live"
            onOpenFile={onOpenFile}
          />
          {humanControlActive && (
          <div className="flex shrink-0 items-center justify-between gap-2 border-t border-zinc-800/80 bg-zinc-900/85 px-3 py-1.5 text-[10px]">
            <span className={cn('truncate', humanControlActive && onFrameInput ? 'text-amber-300' : 'text-zinc-400')}>
              {humanControlActive && onFrameInput
                ? locale === 'zh-CN'
                  ? '人工接管中 · 可直接点击、右键、滚轮或键盘操作画面'
                  : 'Human control active · Click, right-click, scroll, or type directly on screen'
                : locale === 'zh-CN'
                  ? '只读画面 · 点击上方「接管控制」即可直接用鼠标和键盘操作'
                  : 'Read-only view · Click Take Over above for mouse & keyboard control'}
            </span>
            <div className="flex shrink-0 items-center gap-1.5">
              {onOpenVideo && (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-6 border-zinc-700 bg-zinc-900 px-2 text-[10px] text-zinc-200 hover:bg-zinc-800"
                  disabled={busy}
                  onClick={onOpenVideo}
                >
                  <Video className="size-3" />
                  {t('workspace.computer.liveVideo')}
                </Button>
              )}
            </div>
          </div>
          )}
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden bg-zinc-950">
          <div className="flex min-h-0 flex-1 flex-col p-2">
            <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 rounded-xl border border-zinc-800/80 bg-black px-6 text-center">
              <div className="flex size-11 items-center justify-center rounded-xl border border-zinc-800 bg-zinc-900/90 text-zinc-400">
                <Monitor className="size-5" />
              </div>
              <div className="space-y-1">
                <div className="text-xs font-medium text-zinc-200">{t('workspace.computer.readyTitle')}</div>
                <p className="max-w-[260px] text-[11px] leading-relaxed text-zinc-400">{t('workspace.computer.noFrameYet')}</p>
              </div>
              {(onOpenTerminal || onOpenVideo) && (
                <div className="flex flex-wrap items-center justify-center gap-2 pt-0.5">
                  {onOpenTerminal && (
                    <Button
                      type="button"
                      size="xs"
                      variant="secondary"
                      className="h-7 gap-1.5 px-3 text-[11px]"
                      disabled={busy}
                      onClick={onOpenTerminal}
                    >
                      <TerminalIcon className="size-3.5" />
                      {t('workspace.computer.liveTerminal')}
                    </Button>
                  )}
                  {onOpenVideo && (
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      className="h-7 gap-1.5 border-zinc-700 bg-zinc-900 px-3 text-[11px] text-zinc-200 hover:bg-zinc-800"
                      disabled={busy}
                      onClick={onOpenVideo}
                    >
                      <Video className="size-3.5" />
                      {t('workspace.computer.liveVideo')}
                    </Button>
                  )}
                </div>
              )}
            </div>
          </div>
          <ActivityStageOverlay
            activity={liveOverlayData}
            alwaysVisible={!humanControlActive}
            logEntries={liveLogEntries}
            suppressed={humanControlActive}
            mode="live"
            onOpenFile={onOpenFile}
          />
        </div>
      )}
    </div>
  );
}
