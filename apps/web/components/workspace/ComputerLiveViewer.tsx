'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Ban, Camera, Radio, RefreshCw, Send, Terminal as TerminalIcon, Video } from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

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

export interface ComputerLiveViewerProps {
  sessionId: string;
  activeConnection: LiveConnectionGrant | null;
  latestFrame: FrameSnapshotInfo | null;
  autoRefreshFrame: boolean;
  humanControlActive: boolean;
  capturingFrame: boolean;
  onCaptureFrame: () => void;
  onToggleAutoFrame: () => void;
  onDisconnectConnection: () => void;
  onConnectionStateChange?: (state: 'idle' | 'connecting' | 'connected' | 'disconnected' | 'revoked' | 'failed', detail?: string) => void;
}

const PROTOCOL_TERMINAL = 'product-terminal.v1';
const TERMINAL_TICKET_PREFIX = 'product-ticket.';
const DESKTOP_CONTROL_CHANNEL = 'product-desktop-control.v1';
const BROWSER_CONTROL_CHANNEL = 'product-browser-control.v1';
const MAX_TERMINAL_CHARS = 48_000;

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
  onCaptureFrame,
  onToggleAutoFrame,
  onDisconnectConnection,
  onConnectionStateChange,
}: ComputerLiveViewerProps) {
  const { t } = useI18n();
  const [connState, setConnState] = useState<'idle' | 'connecting' | 'connected' | 'disconnected' | 'revoked' | 'failed'>('idle');
  const [connDetail, setConnDetail] = useState<string>('');
  const [terminalText, setTerminalText] = useState<string>('');
  const [terminalInput, setTerminalInput] = useState<string>('');

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const terminalPreRef = useRef<HTMLPreElement | null>(null);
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
      setTerminalText('');
      const decoder = new TextDecoder('utf-8', { fatal: false });
      let ws: WebSocket;
      try {
        ws = new WebSocket(activeConnection.gateway_uri, [
          PROTOCOL_TERMINAL,
          `${TERMINAL_TICKET_PREFIX}${activeConnection.connection_ticket}`,
        ]);
        ws.binaryType = 'arraybuffer';
        wsRef.current = ws;
      } catch (err) {
        updateState('failed', err instanceof Error ? err.message : 'ws-init-failed');
        return;
      }

      ws.onopen = () => {
        if (cancelled) {
          try {
            ws.close(1000, 'unmounted');
          } catch {
            // ignore
          }
          return;
        }
        updateState('connected');
      };

      ws.onmessage = (event) => {
        if (cancelled) return;
        let chunk = '';
        if (event.data instanceof ArrayBuffer) {
          chunk = decoder.decode(new Uint8Array(event.data), { stream: true });
        } else {
          chunk = String(event.data ?? '');
        }
        setTerminalText((prev) => {
          const merged = prev + chunk;
          return merged.length > MAX_TERMINAL_CHARS ? merged.slice(-MAX_TERMINAL_CHARS) : merged;
        });
      };

      ws.onclose = (ev) => {
        if (cancelled) return;
        wsRef.current = null;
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

      return () => {
        cancelled = true;
        abort.abort();
        try {
          ws.close(1000, 'cleanup');
        } catch {
          // ignore
        }
        if (wsRef.current === ws) wsRef.current = null;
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

  useEffect(() => {
    if (terminalPreRef.current) {
      terminalPreRef.current.scrollTop = terminalPreRef.current.scrollHeight;
    }
  }, [terminalText]);

  const handleSendTerminal = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeConnection || activeConnection.access_mode !== 'control') return;
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    const line = terminalInput + '\n';
    ws.send(new TextEncoder().encode(line));
    setTerminalInput('');
  };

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
    return (
      <div className="overflow-hidden rounded-lg border bg-card shadow-xs">
        <div className="flex items-center justify-between gap-2 border-b bg-muted/50 px-2.5 py-1.5">
          <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10px]">
            {isTerminal ? <TerminalIcon className="size-3 text-emerald-500" /> : <Video className="size-3 text-emerald-500" />}
            <span className="truncate font-semibold text-foreground">{activeConnection.slot}</span>
            <Badge
              variant={connState === 'connected' ? 'success' : connState === 'revoked' || connState === 'failed' ? 'destructive' : 'secondary'}
              className="h-4 px-1 text-[9px]"
            >
              {connState}
            </Badge>
            <Badge variant={isControl ? 'warning' : 'outline'} className="h-4 px-1 text-[9px]">
              {isControl ? t('workspace.sandbox.modeControl') : t('workspace.sandbox.modeView')}
            </Badge>
          </div>
          <Button
            type="button"
            variant="destructive"
            size="xs"
            className="h-6 px-1.5 text-[10px]"
            onClick={onDisconnectConnection}
          >
            <Ban className="size-2.5" />
            {t('workspace.computer.disconnect')}
          </Button>
        </div>

        {isTerminal ? (
          <div className="bg-zinc-950 text-zinc-100">
            <pre
              ref={terminalPreRef}
              className="h-56 overflow-auto whitespace-pre-wrap break-all p-2.5 font-mono text-[10px] leading-relaxed"
            >
              {terminalText || (connState === 'connecting' ? t('workspace.computer.connecting') : t('workspace.computer.terminalReady'))}
            </pre>
            {isControl && (
              <form onSubmit={handleSendTerminal} className="flex gap-1 border-t border-zinc-800 bg-zinc-900 p-1.5">
                <Input
                  value={terminalInput}
                  onChange={(e) => setTerminalInput(e.target.value)}
                  placeholder={t('workspace.computer.terminalInputPlaceholder')}
                  className="h-6 flex-1 border-zinc-700 bg-zinc-950 font-mono text-[10px] text-zinc-100"
                  disabled={connState !== 'connected'}
                />
                <Button type="submit" size="xs" className="h-6 px-2 text-[10px]" disabled={connState !== 'connected'}>
                  <Send className="size-2.5" />
                </Button>
              </form>
            )}
          </div>
        ) : (
          <div className="relative bg-black">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              onClick={handleVideoClick}
              className={cn('h-56 w-full object-contain', isControl && 'cursor-crosshair')}
            />
            {connState !== 'connected' && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/60 font-mono text-[11px] text-zinc-200">
                {connState === 'connecting' ? t('workspace.computer.connecting') : `${connState}${connDetail ? `: ${connDetail}` : ''}`}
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
    <div className="overflow-hidden rounded-lg border bg-card">
      <div className="flex items-center justify-between gap-2 border-b bg-muted/40 px-2.5 py-1.5">
        <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10px]">
          <Radio className={cn('size-3', autoRefreshFrame && !humanControlActive ? 'animate-pulse text-emerald-500' : 'text-muted-foreground')} />
          <span className="truncate font-medium text-foreground">{t('workspace.computer.frameStageTitle')}</span>
          {latestFrame?.width && latestFrame?.height ? (
            <span className="text-muted-foreground">
              {latestFrame.width}×{latestFrame.height}
            </span>
          ) : null}
        </div>
        <div className="flex shrink-0 items-center gap-1">
          <Button
            type="button"
            variant={autoRefreshFrame ? 'secondary' : 'outline'}
            size="xs"
            className="h-6 px-1.5 text-[10px]"
            onClick={onToggleAutoFrame}
          >
            {autoRefreshFrame ? t('workspace.computer.autoFrameOn') : t('workspace.computer.autoFrameOff')}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="xs"
            className="h-6 px-1.5 text-[10px]"
            disabled={capturingFrame}
            onClick={onCaptureFrame}
          >
            {capturingFrame ? <RefreshCw className="size-2.5 animate-spin" /> : <Camera className="size-2.5" />}
            {t('workspace.computer.captureFrame')}
          </Button>
        </div>
      </div>

      {frameUrl ? (
        <div className="bg-black">
          <img
            src={frameUrl}
            alt={`frame-${latestFrame?.slot ?? 'computer'}`}
            className="max-h-56 w-full object-contain"
          />
        </div>
      ) : (
        <div className="flex h-36 flex-col items-center justify-center gap-1.5 px-4 text-center text-[11px] text-muted-foreground">
          <Camera className="size-5 opacity-40" />
          <span>{t('workspace.computer.noFrameYet')}</span>
        </div>
      )}
    </div>
  );
}
