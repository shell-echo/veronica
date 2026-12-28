'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  ChevronLeft,
  Eye,
  Loader2,
  Maximize2,
  Pencil,
  Presentation,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { verifyCollaboraPostMessageEvent } from '@/lib/preview/collaboraPostMessage';
import { resolveWatermarkMediaContainment } from '@/lib/preview/watermarkContainment';
import { createOfficeSession } from '@/lib/preview/api';
import type {
  OfficeSessionInfo,
  OfficeSessionMode,
  PreviewDescriptor,
} from '@/lib/preview/contract';

function formatDuration(sec: unknown): string | null {
  const n = typeof sec === 'number' ? sec : Number(sec);
  if (!Number.isFinite(n) || n <= 0) return null;
  const total = Math.round(n);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
    : `${m}:${String(s).padStart(2, '0')}`;
}

function formatBytesCompact(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

// ── 1. Boundary-4 Office Engine Frame (WOPI Collabora / ONLYOFFICE / WPS) ────

function buildIsolatedOnlyOfficeSrcDoc(launchUrl: string, frameOrigin: string, config: Record<string, unknown>): string {
  // P0-05: Never load ONLYOFFICE remote script into Studio's main document.head!
  // Isolate DocsAPI inside an opaque-origin sandboxed iframe with strict origin-bound CSP.
  const safeOrigin = new URL(frameOrigin).origin;
  const safeScript = new URL(launchUrl).toString();
  const safeConfigJson = JSON.stringify(config).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');
  return [
    '<!doctype html><html><head><meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${safeOrigin} 'unsafe-inline'; frame-src ${safeOrigin}; connect-src ${safeOrigin}; style-src 'unsafe-inline' ${safeOrigin}; img-src ${safeOrigin} data: blob:;">`,
    '<style>html,body,#oo-root{margin:0;padding:0;width:100%;height:100%;overflow:hidden;background:#fff;}</style>',
    '</head><body><div id="oo-root"></div>',
    `<script src="${safeScript.replace(/"/g, '&quot;')}"></script>`,
    `<script>(function(){try{if(window.DocsAPI&&window.DocsAPI.DocEditor){new window.DocsAPI.DocEditor('oo-root',${safeConfigJson});}}catch(e){document.body.textContent='ONLYOFFICE initialization failed';}})();</script>`,
    '</body></html>',
  ].join('');
}

export function OfficeEngineFrame({
  descriptor,
  csrfToken,
  zh,
  initialMode = 'view',
  fullscreenTargetRef,
  onFallbackToPages,
}: {
  descriptor: PreviewDescriptor;
  csrfToken?: string;
  zh: boolean;
  initialMode?: OfficeSessionMode;
  fullscreenTargetRef?: React.RefObject<HTMLElement | null>;
  onFallbackToPages?: () => void;
}) {
  const sessionUrl = descriptor.office_session_url;
  const actions = descriptor.allowed_actions;
  const enforcedWatermark = Boolean(descriptor.watermark?.enforced);
  const canEdit = Boolean(actions.edit_in_place && descriptor.edit_capability.edit_mode === 'office_session');
  const canPresent = Boolean(actions.present);

  const safeInitialMode: OfficeSessionMode =
    initialMode === 'present' && canPresent
      ? 'present'
      : initialMode === 'edit' && canEdit
        ? 'edit'
        : 'view';

  const [mode, setMode] = useState<OfficeSessionMode>(safeInitialMode);
  const [session, setSession] = useState<OfficeSessionInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [frameKey, setFrameKey] = useState(0);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const wopiFormRef = useRef<HTMLFormElement | null>(null);
  const wopiIframeRef = useRef<HTMLIFrameElement | null>(null);
  const presentTriggeredRef = useRef(false);
  const reqSeqRef = useRef(0);
  const activeDescIdRef = useRef(descriptor.descriptor_id);
  activeDescIdRef.current = descriptor.descriptor_id;
  const activeSessionIdRef = useRef<string | null>(null);
  activeSessionIdRef.current = session?.session_id ?? null;

  const iframeName = useMemo(
    () => `veronica-wopi-${descriptor.descriptor_id.replace(/[^a-zA-Z0-9_-]/g, '')}-${frameKey}`,
    [descriptor.descriptor_id, frameKey],
  );

  // Reset mode safely whenever descriptor or requested initialMode changes (P1-06)
  useEffect(() => {
    setMode(safeInitialMode);
    setSession(null);
    setError(null);
    presentTriggeredRef.current = false;
  }, [descriptor.descriptor_id, safeInitialMode]);

  const sendCollaboraPresentAction = useCallback(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || mode !== 'present' || !session.frame_origin) {
      return;
    }
    const win = wopiIframeRef.current?.contentWindow;
    if (!win) return;
    let targetOrigin: string;
    try {
      targetOrigin = new URL(session.frame_origin).origin;
    } catch {
      return;
    }
    try {
      win.postMessage(JSON.stringify({ MessageId: 'Host_PostmessageReady' }), targetOrigin);
      win.postMessage(JSON.stringify({ MessageId: 'Action_Presentation' }), targetOrigin);
      presentTriggeredRef.current = true;
    } catch {
      // ignore cross-origin postMessage startup race; will retry on App_LoadingStatus
    }
  }, [session, mode]);

  // Collabora WOPI PostMessage handshake for 1-click Pro Slideshow presentation mode (P2-05 hardened)
  useEffect(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || mode !== 'present' || !session.frame_origin) {
      return;
    }
    let expectedOrigin: string;
    try {
      expectedOrigin = new URL(session.frame_origin).origin;
    } catch {
      return;
    }
    const boundSessionId = session.session_id ?? '';
    if (!boundSessionId) return;
    const onMessage = (event: MessageEvent) => {
      const verified = verifyCollaboraPostMessageEvent({
        event,
        expectedSourceWindow: wopiIframeRef.current?.contentWindow ?? null,
        expectedOrigin,
        boundSessionId,
        activeSessionId: activeSessionIdRef.current,
      });
      if (!verified) return;
      const status = String(verified.values.Status ?? '');
      if (verified.messageId === 'App_LoadingStatus' && status === 'Document_Loaded' && !presentTriggeredRef.current) {
        sendCollaboraPresentAction();
      }
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [session, mode, sendCollaboraPresentAction]);

  // Clean fullscreen exit back to native viewer when in present mode
  useEffect(() => {
    if (mode !== 'present' || !onFallbackToPages) return;
    let wasFullscreen = Boolean(document.fullscreenElement);
    const onFsChange = () => {
      const nowFs = Boolean(document.fullscreenElement);
      if (wasFullscreen && !nowFs) {
        onFallbackToPages();
      }
      wasFullscreen = nowFs;
    };
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, [mode, onFallbackToPages]);

  const launchSession = useCallback(
    async (targetMode: OfficeSessionMode) => {
      if (!sessionUrl) return;
      const mySeq = ++reqSeqRef.current;
      const targetDescId = descriptor.descriptor_id;
      setLoading(true);
      setError(null);
      setSession(null);
      const activeTheme: 'dark' | 'light' =
        typeof document !== 'undefined' && document.documentElement.classList.contains('dark') ? 'dark' : 'light';
      const res = await createOfficeSession(sessionUrl, targetMode, {
        csrfToken,
        theme: activeTheme,
        uiMode: 'compact',
      });
      // Discard stale async responses if file or mode changed in-flight (P1-06)
      if (reqSeqRef.current !== mySeq || activeDescIdRef.current !== targetDescId) {
        return;
      }
      setLoading(false);
      if (!res.ok) {
        setError(res.error || `office-session-${res.status}`);
        return;
      }
      if (res.data.degraded) {
        setError(res.data.degraded_reason || 'office-engine-degraded');
        return;
      }
      setSession(res.data);
      setFrameKey((k) => k + 1);
    },
    [sessionUrl, csrfToken, descriptor.descriptor_id],
  );

  useEffect(() => {
    void launchSession(mode);
    return () => {
      reqSeqRef.current += 1;
    };
  }, [descriptor.descriptor_id, mode, launchSession]);

  // Submit MS-WOPI POST form into the sandboxed iframe once rendered
  useEffect(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || !session.launch_url) return;
    const form = wopiFormRef.current;
    if (form) {
      form.submit();
    }
  }, [session, frameKey]);

  const onlyOfficeSrcDoc = useMemo(() => {
    if (!session || session.engine_provider !== 'onlyoffice' || !session.launch_url || !session.frame_origin || !session.config) {
      return null;
    }
    try {
      return buildIsolatedOnlyOfficeSrcDoc(session.launch_url, session.frame_origin, session.config);
    } catch {
      return null;
    }
  }, [session]);

  const handleFullscreen = () => {
    const el = (enforcedWatermark && fullscreenTargetRef?.current) || containerRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  };

  const providerLabel =
    descriptor.office_engine_provider === 'collabora_wopi'
      ? 'Collabora'
      : descriptor.office_engine_provider === 'onlyoffice'
        ? 'ONLYOFFICE'
        : descriptor.office_engine_provider === 'wps_weboffice'
          ? 'WPS'
          : 'Office';

  return (
    <div ref={containerRef} data-testid="office-engine-frame" className="flex min-h-0 flex-1 flex-col bg-background">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-border/60 bg-muted/25 px-2.5 py-1.5 text-[11px]">
        <div className="flex items-center gap-1.5">
          <Badge variant="secondary" className="h-5 gap-1 px-1.5 text-[9.5px] font-medium">
            {mode === 'edit' ? <Pencil className="size-2.5" /> : <Eye className="size-2.5" />}
            {providerLabel}
          </Badge>
          <div className="inline-flex items-center rounded-md border border-border/70 bg-background p-0.5 shadow-xs">
            <button
              type="button"
              onClick={() => setMode('view')}
              className={cn(
                'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                mode === 'view' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <Eye className="size-2.5" />
              {zh ? '预览' : 'Preview'}
            </button>
            {canEdit && (
              <button
                type="button"
                onClick={() => setMode('edit')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                  mode === 'edit' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Pencil className="size-2.5" />
                {zh ? '编辑' : 'Edit'}
              </button>
            )}
            {canPresent && (
              <button
                type="button"
                onClick={() => setMode('present')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                  mode === 'present' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Presentation className="size-2.5" />
                {zh ? '放映' : 'Present'}
              </button>
            )}
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <Button type="button" variant="outline" size="xs" className="h-6 gap-1 text-[10px]" onClick={handleFullscreen}>
            <Maximize2 className="size-2.5" />
            {zh ? '全屏' : 'Fullscreen'}
          </Button>
          {onFallbackToPages && (
            <Button type="button" variant="ghost" size="xs" className="h-6 gap-1 text-[10px]" onClick={onFallbackToPages}>
              <ChevronLeft className="size-2.5" />
              {mode === 'edit' ? (zh ? '退出编辑' : 'Exit Edit') : zh ? '返回预览' : 'Back to Preview'}
            </Button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex flex-1 items-center justify-center gap-2 text-xs text-muted-foreground">
          <Loader2 className="size-4 animate-spin" />
          {zh ? '正在加载文档编辑器…' : 'Loading Office workspace…'}
        </div>
      ) : error ? (
        <div className="flex flex-1 flex-col items-center justify-center gap-2.5 p-6 text-center">
          <AlertTriangle className="size-7 text-amber-500" />
          <div className="text-xs font-medium">
            {zh ? 'Office 编辑服务暂不可用' : 'Office service temporarily unavailable'}
          </div>
          <div className="font-mono text-[10.5px] text-muted-foreground">{error}</div>
          <div className="flex items-center gap-2">
            <Button type="button" variant="outline" size="xs" onClick={() => void launchSession(mode)}>
              {zh ? '重试连接' : 'Retry'}
            </Button>
            {onFallbackToPages && (
              <Button type="button" size="xs" onClick={onFallbackToPages}>
                {zh ? '返回预览' : 'Back to Preview'}
              </Button>
            )}
          </div>
        </div>
      ) : session?.engine_provider === 'collabora_wopi' && session.launch_url ? (
        <div className="relative min-h-0 flex-1">
          <form
            ref={wopiFormRef}
            action={session.launch_url}
            method="POST"
            target={iframeName}
            className="hidden"
          >
            <input type="hidden" name="access_token" value={session.access_token || ''} />
            <input type="hidden" name="access_token_ttl" value={String(session.access_token_ttl || 0)} />
            {session.form_fields &&
              Object.entries(session.form_fields).map(([fieldName, fieldValue]) => (
                <input key={fieldName} type="hidden" name={fieldName} value={fieldValue} />
              ))}
          </form>
          <iframe
            ref={wopiIframeRef}
            key={iframeName}
            name={iframeName}
            title={descriptor.filename}
            onLoad={() => {
              if (mode === 'present') {
                sendCollaboraPresentAction();
              }
            }}
            sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-downloads"
            referrerPolicy="no-referrer"
            allow={resolveWatermarkMediaContainment(enforcedWatermark).officeClipboardIframeAllow}
            className="h-full w-full border-0 bg-background"
          />
        </div>
      ) : session?.engine_provider === 'onlyoffice' && onlyOfficeSrcDoc ? (
        <div className="relative min-h-0 flex-1 bg-white">
          <iframe
            key={`oo-${session.session_id}-${frameKey}`}
            title={descriptor.filename}
            srcDoc={onlyOfficeSrcDoc}
            sandbox="allow-scripts allow-forms allow-popups allow-downloads"
            referrerPolicy="no-referrer"
            allow={resolveWatermarkMediaContainment(enforcedWatermark).officePlainIframeAllow}
            className="h-full w-full border-0 bg-white"
          />
        </div>
      ) : session?.launch_url ? (
        <iframe
          key={`${session.session_id}-${frameKey}`}
          src={session.launch_url}
          title={descriptor.filename}
          sandbox="allow-scripts allow-same-origin allow-forms"
          referrerPolicy="no-referrer"
          allow={resolveWatermarkMediaContainment(enforcedWatermark).officePlainIframeAllow}
          className="h-full w-full border-0 bg-white"
        />
      ) : null}
    </div>
  );
}

