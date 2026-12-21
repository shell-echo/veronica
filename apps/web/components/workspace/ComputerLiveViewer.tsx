'use client';

import React, { useEffect, useRef, useState } from 'react';
import '@xterm/xterm/css/xterm.css';
import { Ban, Camera, Radio, RefreshCw, Terminal as TerminalIcon, Video } from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';

export interface LiveConnectionGrant {
  connection_id: string;
  slot: string;
  protocol_profile: 'product-terminal.v1' | 'product-desktop.v1' | 'product-browser-live.v1';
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

export interface ComputerLiveViewerProps {
  sessionId: string;
  activeConnection: LiveConnectionGrant | null;
  latestFrame: FrameSnapshotInfo | null;
  autoRefreshFrame: boolean;
  humanControlActive: boolean;
  capturingFrame: boolean;
  hasFrameSlot?: boolean;
  surfaceLabel?: string;
  busy?: boolean;
  onOpenTerminal?: () => void;
  onOpenVideo?: () => void;
  onCaptureFrame: () => void;
  onToggleAutoFrame: () => void;
  onDisconnectConnection: () => void;
  onFrameInput?: (action: FrameInputAction) => void;
  onConnectionStateChange?: (state: 'idle' | 'connecting' | 'connected' | 'disconnected' | 'revoked' | 'failed', detail?: string) => void;
}

const PROTOCOL_TERMINAL = 'product-terminal.v1';
const TERMINAL_TICKET_PREFIX = 'product-ticket.';
const DESKTOP_CONTROL_CHANNEL = 'product-desktop-control.v1';
const BROWSER_CONTROL_CHANNEL = 'product-browser-control.v1';

function isLoopbackHostname(hostname: string): boolean {
  const h = hostname.toLowerCase();
  return h === 'localhost' || h === '127.0.0.1' || h === '[::1]' || h === '::1';
}

function isSafeLiveGatewayUri(rawUri: string, isTerminal: boolean): boolean {
  try {
    const parsed = new URL(rawUri);
    if (parsed.username || parsed.password || parsed.search || parsed.hash) return false;
    if (isTerminal) {
      if (parsed.protocol === 'wss:') return true;
      return parsed.protocol === 'ws:' && isLoopbackHostname(parsed.hostname);
    }
    if (parsed.protocol === 'https:') return true;
    return parsed.protocol === 'http:' && isLoopbackHostname(parsed.hostname);
  } catch {
    return false;
  }
}

function waitForIceGathering(pc: RTCPeerConnection, signal: AbortSignal, timeoutMs = 5000): Promise<void> {
  if (pc.iceGatheringState === 'complete' || signal.aborted) {
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      signal.removeEventListener('abort', finish);
      resolve();
    };
    const timer = setTimeout(finish, timeoutMs);
    signal.addEventListener('abort', finish, { once: true });
    pc.addEventListener('icegatheringstatechange', () => {
      if (pc.iceGatheringState === 'complete') finish();
    });
  });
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
  busy = false,
  onOpenTerminal,
  onOpenVideo,
  onCaptureFrame,
  onToggleAutoFrame,
  onDisconnectConnection,
  onFrameInput,
  onConnectionStateChange,
}: ComputerLiveViewerProps) {
  const { t, locale } = useI18n();
  const [connState, setConnState] = useState<'idle' | 'connecting' | 'connected' | 'disconnected' | 'revoked' | 'failed'>('idle');
  const [connDetail, setConnDetail] = useState<string>('');
  const [clickRipple, setClickRipple] = useState<{ left: number; top: number; seq: number } | null>(null);
  const frameImgRef = useRef<HTMLImageElement | null>(null);
  const lastWheelAtRef = useRef<number>(0);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const terminalHostRef = useRef<HTMLDivElement | null>(null);
  const xtermFocusRef = useRef<(() => void) | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const pcRef = useRef<RTCPeerConnection | null>(null);
  const dcRef = useRef<RTCDataChannel | null>(null);
  const seqRef = useRef<number>(0);

  const updateState = (next: 'idle' | 'connecting' | 'connected' | 'disconnected' | 'revoked' | 'failed', detail = '') => {
    setConnState(next);
    setConnDetail(detail);
    onConnectionStateChange?.(next, detail);
  };

  useEffect(() => {
    if (!activeConnection) {
      updateState('idle');
      return;
    }

    let cancelled = false;
    const abort = new AbortController();
    const proto = activeConnection.protocol_profile;
    const isTerminal = proto === PROTOCOL_TERMINAL;
    const isControl = activeConnection.access_mode === 'control';
    if (!isSafeLiveGatewayUri(activeConnection.gateway_uri, isTerminal)) {
      updateState('failed', 'unsafe-gateway-uri');
      return;
    }
    updateState('connecting');

    if (isTerminal) {
      let ws: WebSocket | null = null;
      let disposeTerminal: (() => void) | null = null;
      let resizeObserver: ResizeObserver | null = null;
      const encoder = new TextEncoder();

      (async () => {
        try {
          const [{ Terminal }, { FitAddon }] = await Promise.all([
            import('@xterm/xterm'),
            import('@xterm/addon-fit'),
          ]);
          if (cancelled || !terminalHostRef.current) return;

          const term = new Terminal({
            cursorBlink: isControl,
            cursorStyle: isControl ? 'bar' : 'underline',
            disableStdin: !isControl,
            convertEol: false,
            scrollback: 3000,
            fontSize: 12,
            lineHeight: 1.32,
            fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace',
            theme: {
              background: '#09090b',
              foreground: '#e4e4e7',
              cursor: '#34d399',
              cursorAccent: '#09090b',
              selectionBackground: 'rgba(52, 211, 153, 0.28)',
              black: '#27272a',
              red: '#f87171',
              green: '#4ade80',
              yellow: '#facc15',
              blue: '#60a5fa',
              magenta: '#c084fc',
              cyan: '#22d3ee',
              white: '#e4e4e7',
              brightBlack: '#71717a',
              brightRed: '#fca5a5',
              brightGreen: '#86efac',
              brightYellow: '#fde047',
              brightBlue: '#93c5fd',
              brightMagenta: '#d8b4fe',
              brightCyan: '#67e8f9',
              brightWhite: '#fafafa',
            },
          });
          const fitAddon = new FitAddon();
          term.loadAddon(fitAddon);
          term.open(terminalHostRef.current);
          try {
            fitAddon.fit();
          } catch {
            // ignore initial layout measurement errors
          }

          xtermFocusRef.current = () => term.focus();

          const sendResize = () => {
            if (!isControl || !ws || ws.readyState !== WebSocket.OPEN) return;
            const cols = Math.max(20, term.cols || 80);
            const rows = Math.max(6, term.rows || 24);
            try {
              ws.send(JSON.stringify({ type: 'resize', cols, rows }));
            } catch {
              // ignore transient send errors
            }
          };

          const dataSub = term.onData((data) => {
            if (!isControl || !ws || ws.readyState !== WebSocket.OPEN) return;
            try {
              ws.send(encoder.encode(data));
            } catch {
              // ignore transient send errors
            }
          });

          const resizeSub = term.onResize(() => {
            sendResize();
          });

          if (typeof ResizeObserver !== 'undefined' && terminalHostRef.current) {
            resizeObserver = new ResizeObserver(() => {
              if (cancelled) return;
              try {
                fitAddon.fit();
              } catch {
                // ignore resize errors during hidden tab
              }
            });
            resizeObserver.observe(terminalHostRef.current);
          }

          disposeTerminal = () => {
            xtermFocusRef.current = null;
            dataSub.dispose();
            resizeSub.dispose();
            resizeObserver?.disconnect();
            resizeObserver = null;
            term.dispose();
          };

          ws = new WebSocket(activeConnection.gateway_uri, [
            PROTOCOL_TERMINAL,
            `${TERMINAL_TICKET_PREFIX}${activeConnection.connection_ticket}`,
          ]);
          ws.binaryType = 'arraybuffer';
          wsRef.current = ws;

          ws.onopen = () => {
            if (cancelled) {
              try {
                ws?.close(1000, 'unmounted');
              } catch {
                // ignore
              }
              return;
            }
            updateState('connected');
            try {
              fitAddon.fit();
            } catch {
              // ignore
            }
            sendResize();
            if (isControl) {
              term.focus();
            }
          };

          ws.onmessage = (event) => {
            if (cancelled) return;
            if (event.data instanceof ArrayBuffer) {
              term.write(new Uint8Array(event.data));
            } else if (typeof event.data === 'string') {
              term.write(event.data);
            }
          };

          ws.onclose = (ev) => {
            if (cancelled) return;
            if (wsRef.current === ws) wsRef.current = null;
            const code = ev?.code ?? 1000;
            const isRevoked = code === 1008 || code === 4401 || code === 4403;
            if (isRevoked) {
              updateState('revoked', ev?.reason || `ws-${code}`);
            } else {
              updateState('disconnected', ev?.reason || `ws-${code}`);
            }
          };

          ws.onerror = () => {
            if (cancelled) return;
            updateState('failed', 'terminal-websocket-error');
          };
        } catch (err) {
          if (!cancelled) {
            updateState('failed', err instanceof Error ? err.message : 'ws-init-failed');
          }
        }
      })();

      return () => {
        cancelled = true;
        abort.abort();
        try {
          ws?.close(1000, 'cleanup');
        } catch {
          // ignore
        }
        if (ws && wsRef.current === ws) wsRef.current = null;
        disposeTerminal?.();
        disposeTerminal = null;
      };
    }

    // WebRTC Desktop / Browser Live Stream (`product-desktop.v1` / `product-browser-live.v1`)
    const pc = new RTCPeerConnection({});
    pcRef.current = pc;
    pc.addTransceiver('video', { direction: 'recvonly' });

    if (isControl) {
      const label = proto === 'product-desktop.v1' ? DESKTOP_CONTROL_CHANNEL : BROWSER_CONTROL_CHANNEL;
      dcRef.current = pc.createDataChannel(label, { ordered: true });
    }

    pc.ontrack = (event) => {
      if (cancelled || !videoRef.current) return;
      const stream = event.streams?.[0] ?? (event.track ? new MediaStream([event.track]) : null);
      if (stream) {
        videoRef.current.srcObject = stream;
        videoRef.current.autoplay = true;
        videoRef.current.playsInline = true;
        videoRef.current.muted = true;
        void videoRef.current.play().catch(() => {});
      }
    };

    pc.onconnectionstatechange = () => {
      if (cancelled) return;
      const cs = pc.connectionState;
      if (cs === 'connected') updateState('connected');
      else if (cs === 'failed') updateState('failed', 'webrtc-peer-failed');
      else if (cs === 'closed' || cs === 'disconnected') updateState('disconnected', cs);
    };

    (async () => {
      try {
        const offer = await pc.createOffer();
        if (cancelled) return;
        await pc.setLocalDescription(offer);
        await waitForIceGathering(pc, abort.signal);
        if (cancelled) return;

        const localOffer = pc.localDescription ?? offer;
        const body =
          proto === 'product-browser-live.v1'
            ? {
                offer: { type: localOffer.type, sdp: localOffer.sdp },
                video: { codec: 'video/VP8', width: 1280, height: 720, max_fps: 30, max_bitrate_kbps: 1800 },
                control_data_channel: isControl,
              }
            : {
                offer: { type: localOffer.type, sdp: localOffer.sdp },
                media: {
                  video_codec: 'video/VP8',
                  width: 1280,
                  height: 720,
                  max_fps: 30,
                  max_video_bitrate_kbps: 1800,
                },
                control_data_channel: isControl,
              };

        const resp = await fetch(activeConnection.gateway_uri, {
          method: 'POST',
          credentials: 'omit',
          redirect: 'error',
          signal: abort.signal,
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
            Authorization: `Ticket ${activeConnection.connection_ticket}`,
          },
          body: JSON.stringify(body),
        });
        if (cancelled) return;
        if (!resp.ok) {
          if (resp.status === 401 || resp.status === 403) {
            updateState('revoked', `http-${resp.status}`);
          } else {
            updateState('failed', `http-${resp.status}`);
          }
          return;
        }
        const doc = (await resp.json()) as { answer?: { type?: RTCSdpType; sdp?: string } };
        if (!doc?.answer?.type || typeof doc.answer.sdp !== 'string') {
          updateState('failed', 'invalid-sdp-answer');
          return;
        }
        await pc.setRemoteDescription({ type: doc.answer.type, sdp: doc.answer.sdp });
      } catch (err) {
        if (!cancelled) {
          updateState('failed', err instanceof Error ? err.message : 'webrtc-signaling-failed');
        }
      }
    })();

    return () => {
      cancelled = true;
      abort.abort();
      try {
        dcRef.current?.close();
      } catch {
        // ignore
      }
      dcRef.current = null;
      try {
        pc.close();
      } catch {
        // ignore
      }
      if (pcRef.current === pc) pcRef.current = null;
      if (videoRef.current) videoRef.current.srcObject = null;
    };
  }, [activeConnection]);

  const handleVideoClick = (e: React.MouseEvent<HTMLVideoElement>) => {
    if (!activeConnection || activeConnection.access_mode !== 'control') return;
    const dc = dcRef.current;
    if (!dc || dc.readyState !== 'open') return;
    const rect = e.currentTarget.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const x = Math.round(((e.clientX - rect.left) / rect.width) * 1280);
    const y = Math.round(((e.clientY - rect.top) / rect.height) * 720);
    seqRef.current += 1;
    dc.send(
      JSON.stringify({
        type: 'input',
        sequence: seqRef.current,
        action: { kind: 'mouse.click', x, y, button: 'left' },
      }),
    );
  };

  // Render active live stream (PTY Terminal or WebRTC Video)
  if (activeConnection) {
    const isTerminal = activeConnection.protocol_profile === PROTOCOL_TERMINAL;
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
    return (
      <div className="flex h-full min-h-0 flex-col overflow-hidden bg-zinc-950 text-zinc-100">
        <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-900/80 px-3 py-1.5">
          <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10.5px]">
            {isTerminal ? <TerminalIcon className="size-3 text-emerald-400" /> : <Video className="size-3 text-emerald-400" />}
            <span className="truncate font-semibold text-zinc-100">{activeConnection.slot}</span>
            <Badge
              variant={connState === 'connected' ? 'success' : connState === 'revoked' || connState === 'failed' ? 'destructive' : 'secondary'}
              className="h-4 px-1.5 text-[9.5px]"
            >
              {connStateLabel}
            </Badge>
            <Badge variant={isControl ? 'warning' : 'outline'} className="h-4 px-1.5 text-[9.5px]">
              {isControl ? t('workspace.sandbox.modeControl') : t('workspace.sandbox.modeView')}
            </Badge>
          </div>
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

        {isTerminal ? (
          <div
            className={cn('relative flex min-h-0 flex-1 flex-col bg-zinc-950 text-zinc-100', isControl && 'cursor-text')}
            onMouseDown={() => {
              if (isControl) {
                requestAnimationFrame(() => xtermFocusRef.current?.());
              }
            }}
            onClick={() => {
              if (isControl) xtermFocusRef.current?.();
            }}
          >
            <div ref={terminalHostRef} className="min-h-0 flex-1 w-full px-2.5 py-2" />
            {connState !== 'connected' && (
              <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-zinc-950/75 font-mono text-[11px] text-zinc-300">
                {connState === 'connecting'
                  ? t('workspace.computer.connecting')
                  : `${connStateLabel}${connDetail ? ` (${connDetail})` : ''}`}
              </div>
            )}
            <div className="flex shrink-0 items-center justify-between border-t border-zinc-800/80 bg-zinc-900/70 px-3 py-1 text-[10px] text-zinc-400">
              <span>
                {isControl
                  ? t('workspace.computer.terminalInteractiveHint')
                  : t('workspace.computer.terminalReadOnlyHint')}
              </span>
            </div>
          </div>
        ) : (
          <div className="relative flex min-h-0 flex-1 items-center justify-center bg-black">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              onClick={handleVideoClick}
              className={cn('h-full w-full object-contain', isControl && 'cursor-pointer')}
            />
            {connState !== 'connected' && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-2.5 bg-black/70 px-4 text-center font-mono text-[11px] text-zinc-200">
                <span>
                  {connState === 'connecting'
                    ? t('workspace.computer.connecting')
                    : `${connStateLabel}${connDetail ? `: ${connDetail}` : ''}`}
                </span>
                {hasFrameSlot && (
                  <Button
                    type="button"
                    size="xs"
                    variant="secondary"
                    className="h-6 px-2.5 text-[10px]"
                    onClick={() => {
                      onDisconnectConnection();
                      onCaptureFrame();
                    }}
                  >
                    <Camera className="size-3" />
                    {t('workspace.computer.captureFrame')}
                  </Button>
                )}
              </div>
            )}
          </div>
        )}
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
      <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/80 bg-zinc-900/70 px-3 py-1.5">
        <div className="flex min-w-0 items-center gap-1.5 text-[10.5px]">
          <Radio className={cn('size-3', autoRefreshFrame && !humanControlActive ? 'animate-pulse text-emerald-400' : 'text-emerald-500/80')} />
          <span className="truncate font-medium text-zinc-200">
            {surfaceLabel || t('workspace.computer.liveScreenTitle')}
          </span>
          {latestFrame?.width && latestFrame?.height ? (
            <span className="font-mono text-[10px] text-zinc-400">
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
          className="relative flex min-h-0 flex-1 flex-col bg-black focus:outline-none"
        >
          <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden">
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
                if (!natW || !natH || !rect.width || !rect.height) return;
                const scale = Math.min(rect.width / natW, rect.height / natH);
                const renderedW = natW * scale;
                const renderedH = natH * scale;
                const offsetX = (rect.width - renderedW) / 2;
                const offsetY = (rect.height - renderedH) / 2;
                const relX = e.clientX - rect.left - offsetX;
                const relY = e.clientY - rect.top - offsetY;
                if (relX < 0 || relY < 0 || relX > renderedW || relY > renderedH) return;
                const x = Math.max(0, Math.min(Math.round(natW) - 1, Math.round(relX / scale)));
                const y = Math.max(0, Math.min(Math.round(natH) - 1, Math.round(relY / scale)));
                setClickRipple({ left: e.clientX - rect.left, top: e.clientY - rect.top, seq: Date.now() });
                onFrameInput({ kind: 'click', x, y });
              }}
              onContextMenu={(e) => {
                if (!humanControlActive || !onFrameInput) return;
                e.preventDefault();
                const el = frameImgRef.current;
                if (!el) return;
                const rect = el.getBoundingClientRect();
                const natW = latestFrame?.width || el.naturalWidth || rect.width;
                const natH = latestFrame?.height || el.naturalHeight || rect.height;
                if (!natW || !natH || !rect.width || !rect.height) return;
                const scale = Math.min(rect.width / natW, rect.height / natH);
                const renderedW = natW * scale;
                const renderedH = natH * scale;
                const offsetX = (rect.width - renderedW) / 2;
                const offsetY = (rect.height - renderedH) / 2;
                const relX = e.clientX - rect.left - offsetX;
                const relY = e.clientY - rect.top - offsetY;
                if (relX < 0 || relY < 0 || relX > renderedW || relY > renderedH) return;
                const x = Math.max(0, Math.min(Math.round(natW) - 1, Math.round(relX / scale)));
                const y = Math.max(0, Math.min(Math.round(natH) - 1, Math.round(relY / scale)));
                setClickRipple({ left: e.clientX - rect.left, top: e.clientY - rect.top, seq: Date.now() });
                onFrameInput({ kind: 'contextmenu', x, y });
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
                const scale = Math.min(rect.width / natW, rect.height / natH);
                const offsetX = (rect.width - natW * scale) / 2;
                const offsetY = (rect.height - natH * scale) / 2;
                const x = Math.max(0, Math.min(Math.round(natW) - 1, Math.round((e.clientX - rect.left - offsetX) / scale)));
                const y = Math.max(0, Math.min(Math.round(natH) - 1, Math.round((e.clientY - rect.top - offsetY) / scale)));
                onFrameInput({ kind: 'wheel', x, y, deltaY: Math.round(e.deltaY) });
              }}
              className={cn(
                'h-full w-full select-none object-contain',
                humanControlActive && onFrameInput && 'cursor-pointer',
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
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 px-6 text-center">
          <div className="flex size-11 items-center justify-center rounded-xl border border-zinc-800 bg-zinc-900/90 text-zinc-400">
            <TerminalIcon className="size-5" />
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
      )}
    </div>
  );
}
