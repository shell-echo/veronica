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
  RefreshCw,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { verifyCollaboraPostMessageEvent } from '@/lib/preview/collaboraPostMessage';
import {
  createInitialOfficeSaveState,
  reduceDocModifiedStatus,
  reduceSaveDispatched,
  reduceSaveDispatchFailed,
  reduceSaveResponse,
  reduceSaveTimedOut,
  reduceSessionClosed,
  type OfficeSaveMachineState,
} from '@/lib/preview/officeSessionState';
import { resolveWatermarkMediaContainment } from '@/lib/preview/watermarkContainment';
import { createOfficeSession } from '@/lib/preview/api';
import type {
  OfficeSessionInfo,
  OfficeSessionMode,
  PreviewDescriptor,
} from '@/lib/preview/contract';

export type OfficeEngineConnectionState =
  | 'creating_session'
  | 'connecting'
  | 'ready'
  | 'error'
  | 'disconnected';

export type OfficeEngineSaveState = 'idle' | 'dirty' | 'saving' | 'saved';

export interface OfficeEngineStatusSnapshot {
  connectionState: OfficeEngineConnectionState;
  saveState: OfficeEngineSaveState;
  error: string | null;
}

function buildIsolatedOnlyOfficeSrcDoc(
  launchUrl: string,
  frameOrigin: string,
  config: Record<string, unknown>,
  theme: 'dark' | 'light',
): string {
  // P0-05: Never load ONLYOFFICE remote script into Studio's main document.head!
  // Isolate DocsAPI inside an opaque-origin sandboxed iframe with strict origin-bound CSP.
  const safeOrigin = new URL(frameOrigin).origin;
  const safeScript = new URL(launchUrl).toString();
  const safeConfigJson = JSON.stringify(config)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/&/g, '\\u0026');
  const bg = theme === 'dark' ? '#09090b' : '#ffffff';
  return [
    '<!doctype html><html><head><meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${safeOrigin} 'unsafe-inline'; frame-src ${safeOrigin}; connect-src ${safeOrigin}; style-src 'unsafe-inline' ${safeOrigin}; img-src ${safeOrigin} data: blob:;">`,
    `<style>html,body,#oo-root{margin:0;padding:0;width:100%;height:100%;overflow:hidden;background:${bg};}</style>`,
    '</head><body><div id="oo-root"></div>',
    `<script src="${safeScript.replace(/"/g, '&quot;')}"></script>`,
    `<script>(function(){try{if(window.DocsAPI&&window.DocsAPI.DocEditor){new window.DocsAPI.DocEditor('oo-root',${safeConfigJson});}}catch(e){document.body.textContent='Office editor initialization failed';}})();</script>`,
    '</body></html>',
  ].join('');
}

function detectDocumentTheme(): 'dark' | 'light' {
  return typeof document !== 'undefined' && document.documentElement.classList.contains('dark')
    ? 'dark'
    : 'light';
}

export function OfficeEngineFrame({
  descriptor,
  csrfToken,
  zh,
  initialMode = 'view',
  mode: controlledMode,
  onModeChange,
  hideChromeHeader = false,
  saveTriggerSeq = 0,
  fullscreenTargetRef,
  onStatusChange,
  onFallbackToPages,
}: {
  descriptor: PreviewDescriptor;
  csrfToken?: string;
  zh: boolean;
  initialMode?: OfficeSessionMode;
  mode?: OfficeSessionMode;
  onModeChange?: (nextMode: OfficeSessionMode) => void;
  hideChromeHeader?: boolean;
  saveTriggerSeq?: number;
  fullscreenTargetRef?: React.RefObject<HTMLElement | null>;
  onStatusChange?: (status: OfficeEngineStatusSnapshot) => void;
  onFallbackToPages?: () => void;
}) {
  const sessionUrl = descriptor.office_session_url;
  const actions = descriptor.allowed_actions;
  const enforcedWatermark = Boolean(descriptor.watermark?.enforced);
  const canEdit = Boolean(actions.edit_in_place && descriptor.edit_capability.edit_mode === 'office_session');
  const canPresent = Boolean(actions.present);

  const sanitizeMode = useCallback(
    (candidate: OfficeSessionMode): OfficeSessionMode =>
      candidate === 'present' && canPresent
        ? 'present'
        : candidate === 'edit' && canEdit
          ? 'edit'
          : 'view',
    [canEdit, canPresent],
  );

  const safeInitialMode = sanitizeMode(controlledMode ?? initialMode);
  const [uncontrolledMode, setUncontrolledMode] = useState<OfficeSessionMode>(safeInitialMode);
  const mode = controlledMode !== undefined ? sanitizeMode(controlledMode) : uncontrolledMode;

  const updateMode = useCallback(
    (next: OfficeSessionMode) => {
      const safe = sanitizeMode(next);
      if (controlledMode === undefined) {
        setUncontrolledMode(safe);
      }
      onModeChange?.(safe);
    },
    [controlledMode, onModeChange, sanitizeMode],
  );

  const [session, setSession] = useState<OfficeSessionInfo | null>(null);
  const [connectionState, setConnectionState] = useState<OfficeEngineConnectionState>('creating_session');
  const [saveMachine, setSaveMachine] = useState<OfficeSaveMachineState>(() => createInitialOfficeSaveState());
  const saveState = saveMachine.saveState;
  const saveError = saveMachine.saveError;
  const [error, setError] = useState<string | null>(null);
  const [frameKey, setFrameKey] = useState(0);
  const [curtainDismissed, setCurtainDismissed] = useState(false);
  const [confirmingReconnect, setConfirmingReconnect] = useState(false);
  const [reconnecting, setReconnecting] = useState(false);
  const [onlyOfficeReloadSeq, setOnlyOfficeReloadSeq] = useState(0);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const wopiFormRef = useRef<HTMLFormElement | null>(null);
  const wopiIframeRef = useRef<HTMLIFrameElement | null>(null);
  const presentTriggeredRef = useRef(false);
  const readySettleTimerRef = useRef<number | null>(null);
  const saveTimeoutRef = useRef<number | null>(null);
  const documentLoadedRef = useRef(false);
  const csrfTokenRef = useRef(csrfToken);
  csrfTokenRef.current = csrfToken;
  const zhRef = useRef(zh);
  zhRef.current = zh;
  const sanitizeModeRef = useRef(sanitizeMode);
  sanitizeModeRef.current = sanitizeMode;
  const initialModeRef = useRef(initialMode);
  initialModeRef.current = initialMode;
  const controlledModeRef = useRef(controlledMode);
  controlledModeRef.current = controlledMode;
  const modeRef = useRef<OfficeSessionMode>(mode);
  modeRef.current = mode;
  const saveStateRef = useRef<OfficeEngineSaveState>(saveState);
  saveStateRef.current = saveState;
  const reqSeqRef = useRef(0);
  const activeDescIdRef = useRef(descriptor.descriptor_id);
  activeDescIdRef.current = descriptor.descriptor_id;
  const activeSessionIdRef = useRef<string | null>(null);
  activeSessionIdRef.current = session?.session_id ?? null;
  const sessionProviderRef = useRef<OfficeSessionInfo['engine_provider'] | null>(null);
  sessionProviderRef.current = session?.engine_provider ?? null;
  const sessionThemeRef = useRef<'dark' | 'light' | null>(null);
  sessionThemeRef.current =
    session?.theme === 'dark' || session?.theme === 'light' ? session.theme : null;
  const postCollaboraMessageRef = useRef<(messageId: string, values?: Record<string, unknown>) => boolean>(() => false);

  const iframeName = useMemo(
    () => `veronica-wopi-${descriptor.descriptor_id.replace(/[^a-zA-Z0-9_-]/g, '')}-${frameKey}`,
    [descriptor.descriptor_id, frameKey],
  );

  // Sync live Veronica theme changes cleanly:
  // - For Collabora (BOTH Preview & Edit), NEVER tear down or reload the iframe; instead
  //   dispatch an instant in-place `Veronica_SetTheme` PostMessage so unsaved edits, active
  //   worksheet tabs, scroll offsets, cursor, and undo history stay 100% intact.
  // - During active edit/dirty/saving on any engine, never reload the iframe.
  // - For ONLYOFFICE in view/present mode, bump `onlyOfficeReloadSeq` to reload cleanly.
  useEffect(() => {
    if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') return;
    const root = document.documentElement;
    const sync = () => {
      const nextTheme = detectDocumentTheme();
      if (
        sessionProviderRef.current === 'collabora_wopi' ||
        modeRef.current === 'edit' ||
        saveStateRef.current === 'dirty' ||
        saveStateRef.current === 'saving'
      ) {
        postCollaboraMessageRef.current('Veronica_SetTheme', { Theme: nextTheme });
        return;
      }
      if (sessionProviderRef.current === 'onlyoffice' && sessionThemeRef.current !== nextTheme) {
        setOnlyOfficeReloadSeq((n) => n + 1);
      }
    };
    sync();
    const obs = new MutationObserver(sync);
    obs.observe(root, { attributes: true, attributeFilter: ['class', 'data-theme'] });
    return () => obs.disconnect();
  }, []);

  // Reconcile ONLYOFFICE theme once session is ready or when returning from an active/dirty edit session
  // (catches theme switches that occurred while an ONLYOFFICE create-session request was still in flight).
  useEffect(() => {
    if (session?.engine_provider !== 'onlyoffice') return;
    if (mode === 'edit' || saveState === 'dirty' || saveState === 'saving') return;
    const nextTheme = detectDocumentTheme();
    if (session.theme && session.theme !== nextTheme) {
      setOnlyOfficeReloadSeq((n) => n + 1);
    }
  }, [session?.engine_provider, session?.theme, mode, saveState]);

  useEffect(() => {
    onStatusChange?.({ connectionState, saveState, error: error || saveError });
  }, [connectionState, saveState, error, saveError, onStatusChange]);

  // Reset uncontrolled state ONLY when the active document identity changes
  useEffect(() => {
    if (controlledModeRef.current === undefined) {
      setUncontrolledMode(sanitizeModeRef.current(initialModeRef.current));
    }
    setConfirmingReconnect(false);
    setReconnecting(false);
    setSession(null);
    setError(null);
    setSaveMachine(createInitialOfficeSaveState());
    setConnectionState('creating_session');
    presentTriggeredRef.current = false;
    documentLoadedRef.current = false;
    if (saveTimeoutRef.current !== null) {
      window.clearTimeout(saveTimeoutRef.current);
      saveTimeoutRef.current = null;
    }
  }, [descriptor.descriptor_id]);

  const postCollaboraMessage = useCallback(
    (messageId: string, values?: Record<string, unknown>): boolean => {
      if (!session || session.engine_provider !== 'collabora_wopi' || !session.frame_origin) return false;
      const win = wopiIframeRef.current?.contentWindow;
      if (!win) return false;
      let targetOrigin: string;
      try {
        targetOrigin = new URL(session.frame_origin).origin;
      } catch {
        return false;
      }
      try {
        win.postMessage(
          JSON.stringify(values ? { MessageId: messageId, Values: values } : { MessageId: messageId }),
          targetOrigin,
        );
        return true;
      } catch {
        return false;
      }
    },
    [session],
  );
  postCollaboraMessageRef.current = postCollaboraMessage;

  const sendCollaboraHandshake = useCallback(
    (isDocumentLoaded = false) => {
      postCollaboraMessage('Host_PostmessageReady');
      if (!isDocumentLoaded) return;
      // Reconcile live host theme in-place in case Studio theme toggled while iframe was loading
      postCollaboraMessage('Veronica_SetTheme', { Theme: detectDocumentTheme() });
      // Remove legacy desktop chrome owned by Veronica's host toolbar (avoid Hide_Button which
      // throws inside Collabora 24.04 tabbed notebookbar when classic toolbar is absent).
      postCollaboraMessage('Hide_Ruler');
      postCollaboraMessage('Hide_Sidebar');
      if (mode === 'view') {
        postCollaboraMessage('Hide_Menubar');
      }
      if (mode === 'present' && !presentTriggeredRef.current) {
        postCollaboraMessage('Hide_Menubar');
        postCollaboraMessage('Hide_Sidebar');
        postCollaboraMessage('Action_Presentation');
        presentTriggeredRef.current = true;
      }
    },
    [mode, postCollaboraMessage],
  );

  // Verified Collabora WOPI PostMessage lifecycle listener across ALL modes (view/edit/present)
  useEffect(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || !session.frame_origin) {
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

      if (verified.messageId === 'App_LoadingStatus') {
        const status = String(verified.values.Status ?? '');
        if (status === 'Frame_Ready') {
          sendCollaboraHandshake(false);
        } else if (status === 'Document_Loaded') {
          if (readySettleTimerRef.current !== null) {
            window.clearTimeout(readySettleTimerRef.current);
            readySettleTimerRef.current = null;
          }
          documentLoadedRef.current = true;
          setCurtainDismissed(true);
          setConnectionState('ready');
          sendCollaboraHandshake(true);
        } else if (status === 'Failed') {
          documentLoadedRef.current = false;
          setCurtainDismissed(true);
          setConnectionState('error');
          setError(zhRef.current ? '文档加载失败，请重试' : 'Document failed to load in Office editor');
        }
        return;
      }

      if (verified.messageId === 'Doc_ModifiedStatus') {
        setSaveMachine((prev) => reduceDocModifiedStatus(prev, verified.values.Modified));
        return;
      }

      if (verified.messageId === 'Action_Save_Resp') {
        const failMsg = zhRef.current ? '文档保存未确认，请重试保存' : 'Document save was not confirmed; please retry';
        const ambiguousMsg = zhRef.current
          ? '当前编辑会话曾发生保存超时，无法唯一确认响应归属；请点击「重新连接校验」刷新确认已持久化内容'
          : 'A prior save timed out in this editor session; click Reconnect & Verify to confirm persisted content cleanly';
        setSaveMachine((prev) => {
          const next = reduceSaveResponse(prev, verified.values.success, failMsg, ambiguousMsg);
          if (next.inFlightSaveSeq === null && saveTimeoutRef.current !== null) {
            window.clearTimeout(saveTimeoutRef.current);
            saveTimeoutRef.current = null;
          }
          return next;
        });
        return;
      }

      if (verified.messageId === 'Session_Closed') {
        if (saveTimeoutRef.current !== null) {
          window.clearTimeout(saveTimeoutRef.current);
          saveTimeoutRef.current = null;
        }
        documentLoadedRef.current = false;
        setSaveMachine((prev) => reduceSessionClosed(prev));
        setConnectionState('disconnected');
        return;
      }

      if (verified.messageId === 'UI_Close') {
        if (mode === 'edit') {
          updateMode('view');
        } else {
          onFallbackToPages?.();
        }
      }
    };

    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [session, mode, sendCollaboraHandshake, updateMode, onFallbackToPages]);

  const triggerSave = useCallback(() => {
    if (
      session?.engine_provider === 'collabora_wopi' &&
      mode === 'edit' &&
      connectionState === 'ready' &&
      documentLoadedRef.current
    ) {
      const dispatched = postCollaboraMessage('Action_Save', {
        DontTerminateEdit: true,
        DontSaveIfUnmodified: false,
      });
      if (!dispatched) {
        setSaveMachine((prev) =>
          reduceSaveDispatchFailed(
            prev,
            zhRef.current ? '无法向编辑器发送保存指令，请重试' : 'Failed to dispatch save command to editor; please retry',
          ),
        );
        return;
      }
      setSaveMachine((prev) => reduceSaveDispatched(prev));
      if (saveTimeoutRef.current !== null) {
        window.clearTimeout(saveTimeoutRef.current);
      }
      saveTimeoutRef.current = window.setTimeout(() => {
        saveTimeoutRef.current = null;
        setSaveMachine((prev) =>
          reduceSaveTimedOut(
            prev,
            zhRef.current ? '保存超时未收到确认，请重试保存' : 'Save timed out without confirmation; please retry',
          ),
        );
      }, 15000);
    }
  }, [session, mode, connectionState, postCollaboraMessage]);

  // Allow host toolbar Save button to trigger Collabora save cleanly
  const lastSaveSeqRef = useRef(saveTriggerSeq);
  useEffect(() => {
    if (saveTriggerSeq <= 0 || saveTriggerSeq === lastSaveSeqRef.current) return;
    lastSaveSeqRef.current = saveTriggerSeq;
    triggerSave();
  }, [saveTriggerSeq, triggerSave]);

  // Clean fullscreen exit back to preview when in present mode
  useEffect(() => {
    if (mode !== 'present') return;
    let wasFullscreen = Boolean(document.fullscreenElement);
    const onFsChange = () => {
      const nowFs = Boolean(document.fullscreenElement);
      if (wasFullscreen && !nowFs) {
        updateMode('view');
      }
      wasFullscreen = nowFs;
    };
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, [mode, updateMode]);

  const launchSession = useCallback(
    async (
      targetMode: OfficeSessionMode,
      targetTheme: 'dark' | 'light',
      options?: { preserveActiveOnFailure?: boolean },
    ) => {
      if (!sessionUrl) return;
      const preserveActive = Boolean(options?.preserveActiveOnFailure);
      const mySeq = ++reqSeqRef.current;
      const targetDescId = descriptor.descriptor_id;
      if (preserveActive) {
        setReconnecting(true);
      } else {
        if (readySettleTimerRef.current !== null) {
          window.clearTimeout(readySettleTimerRef.current);
          readySettleTimerRef.current = null;
        }
        if (saveTimeoutRef.current !== null) {
          window.clearTimeout(saveTimeoutRef.current);
          saveTimeoutRef.current = null;
        }
        setConfirmingReconnect(false);
        setReconnecting(false);
        setConnectionState('creating_session');
        setSaveMachine(createInitialOfficeSaveState());
        setError(null);
        setSession(null);
        setCurtainDismissed(false);
        presentTriggeredRef.current = false;
        documentLoadedRef.current = false;
      }

      const res = await createOfficeSession(sessionUrl, targetMode, {
        csrfToken: csrfTokenRef.current,
        theme: targetTheme,
        uiMode: targetMode === 'edit' ? 'tabbed' : 'compact',
      });
      // Discard stale async responses if file or mode changed in-flight (P1-06)
      if (reqSeqRef.current !== mySeq || activeDescIdRef.current !== targetDescId) {
        return;
      }
      if (!res.ok) {
        if (preserveActive) {
          setReconnecting(false);
          setSaveMachine((prev) => ({
            ...prev,
            saveError: zhRef.current
              ? `重新连接失败 (${res.error || res.status})，已保留当前编辑会话与未保存保护`
              : `Reconnect failed (${res.error || res.status}); active editor and unsaved guard preserved`,
          }));
          return;
        }
        setConnectionState('error');
        setError(res.error || `office-session-${res.status}`);
        return;
      }
      if (res.data.degraded) {
        if (preserveActive) {
          setReconnecting(false);
          setSaveMachine((prev) => ({
            ...prev,
            saveError: zhRef.current
              ? `重新连接失败 (${res.data.degraded_reason || 'office-engine-degraded'})，已保留当前编辑会话`
              : `Reconnect failed (${res.data.degraded_reason || 'office-engine-degraded'}); active editor preserved`,
          }));
          return;
        }
        setConnectionState('error');
        setError(res.data.degraded_reason || 'office-engine-degraded');
        return;
      }
      if (preserveActive) {
        if (readySettleTimerRef.current !== null) {
          window.clearTimeout(readySettleTimerRef.current);
          readySettleTimerRef.current = null;
        }
        if (saveTimeoutRef.current !== null) {
          window.clearTimeout(saveTimeoutRef.current);
          saveTimeoutRef.current = null;
        }
        setConfirmingReconnect(false);
        setReconnecting(false);
        setSaveMachine(createInitialOfficeSaveState());
        setError(null);
        setCurtainDismissed(false);
        presentTriggeredRef.current = false;
        documentLoadedRef.current = false;
      }
      setSession(res.data);
      setConnectionState('connecting');
      setFrameKey((k) => k + 1);
    },
    [sessionUrl, descriptor.descriptor_id],
  );

  useEffect(() => {
    void launchSession(mode, detectDocumentTheme());
    return () => {
      reqSeqRef.current += 1;
      if (readySettleTimerRef.current !== null) {
        window.clearTimeout(readySettleTimerRef.current);
        readySettleTimerRef.current = null;
      }
      if (saveTimeoutRef.current !== null) {
        window.clearTimeout(saveTimeoutRef.current);
        saveTimeoutRef.current = null;
      }
    };
  }, [descriptor.descriptor_id, mode, onlyOfficeReloadSeq, launchSession]);

  // Submit MS-WOPI POST form into the sandboxed iframe once rendered
  useEffect(() => {
    if (!session || session.engine_provider !== 'collabora_wopi' || !session.launch_url) return;
    const form = wopiFormRef.current;
    if (form) {
      form.submit();
    }
  }, [session, frameKey]);

  const onlyOfficeSrcDoc = useMemo(() => {
    if (
      !session ||
      session.engine_provider !== 'onlyoffice' ||
      !session.launch_url ||
      !session.frame_origin ||
      !session.config
    ) {
      return null;
    }
    try {
      const ooTheme: 'dark' | 'light' = session.theme === 'light' ? 'light' : 'dark';
      return buildIsolatedOnlyOfficeSrcDoc(
        session.launch_url,
        session.frame_origin,
        session.config,
        ooTheme,
      );
    } catch {
      return null;
    }
  }, [session]);

  const handleIframeLoad = useCallback(() => {
    if (session?.engine_provider === 'collabora_wopi') {
      sendCollaboraHandshake();
      // Only lift the visual loading curtain after initial paint; true `ready` state (enabling host Save)
      // MUST come from Collabora's verified `App_LoadingStatus: Document_Loaded` PostMessage (P1-02).
      if (readySettleTimerRef.current !== null) {
        window.clearTimeout(readySettleTimerRef.current);
      }
      readySettleTimerRef.current = window.setTimeout(() => {
        setCurtainDismissed(true);
      }, 1800);
      return;
    }
    if (readySettleTimerRef.current !== null) {
      window.clearTimeout(readySettleTimerRef.current);
    }
    readySettleTimerRef.current = window.setTimeout(() => {
      setCurtainDismissed(true);
      setConnectionState((cur) => (cur === 'connecting' ? 'ready' : cur));
    }, 600);
  }, [session?.engine_provider, sendCollaboraHandshake]);

  const handleFullscreen = () => {
    const el = (enforcedWatermark && fullscreenTargetRef?.current) || containerRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen().catch(() => undefined);
    } else {
      void el.requestFullscreen?.().catch(() => undefined);
    }
  };

  const sandboxTokens = actions.download
    ? 'allow-scripts allow-same-origin allow-forms allow-popups allow-downloads'
    : 'allow-scripts allow-same-origin allow-forms';
  const onlyOfficeSandboxTokens = actions.download
    ? 'allow-scripts allow-forms allow-popups allow-downloads'
    : 'allow-scripts allow-forms';

  const showLoadingCurtain =
    (connectionState === 'creating_session' || connectionState === 'connecting') && !curtainDismissed;

  return (
    <div
      ref={containerRef}
      data-testid="office-engine-frame"
      data-office-mode={mode}
      data-office-state={connectionState}
      className="relative flex min-h-0 flex-1 flex-col bg-background text-foreground"
    >
      {!hideChromeHeader && (
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-border/60 bg-muted/25 px-2.5 py-1.5 text-[11px]">
          <div className="inline-flex items-center rounded-md border border-border/70 bg-background p-0.5 shadow-xs">
            <button
              type="button"
              onClick={() => updateMode('view')}
              className={cn(
                'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                mode === 'view'
                  ? 'bg-primary text-primary-foreground'
                  : 'text-muted-foreground hover:text-foreground',
              )}
            >
              <Eye className="size-2.5" />
              {zh ? '预览' : 'Preview'}
            </button>
            {canEdit && (
              <button
                type="button"
                onClick={() => updateMode('edit')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                  mode === 'edit'
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Pencil className="size-2.5" />
                {zh ? '编辑' : 'Edit'}
              </button>
            )}
            {canPresent && (
              <button
                type="button"
                onClick={() => updateMode('present')}
                className={cn(
                  'inline-flex h-5 cursor-pointer items-center gap-1 rounded px-2 text-[10px] font-medium transition-colors',
                  mode === 'present'
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Presentation className="size-2.5" />
                {zh ? '放映' : 'Present'}
              </button>
            )}
          </div>
          <div className="flex items-center gap-1.5">
            <Button
              type="button"
              variant="outline"
              size="xs"
              className="h-6 gap-1 text-[10px]"
              onClick={handleFullscreen}
            >
              <Maximize2 className="size-2.5" />
              {zh ? '全屏' : 'Fullscreen'}
            </Button>
            {onFallbackToPages && (
              <Button
                type="button"
                variant="ghost"
                size="xs"
                className="h-6 gap-1 text-[10px]"
                onClick={onFallbackToPages}
              >
                <ChevronLeft className="size-2.5" />
                {mode === 'edit' ? (zh ? '退出编辑' : 'Exit Edit') : zh ? '返回预览' : 'Back'}
              </Button>
            )}
          </div>
        </div>
      )}

      {saveError && connectionState !== 'error' && connectionState !== 'disconnected' && (
        <div
          role="alert"
          data-testid="office-save-error-banner"
          className="flex shrink-0 items-center justify-between gap-2 border-b border-amber-500/30 bg-amber-500/12 px-3 py-1.5 text-[11px] text-amber-700 dark:text-amber-300"
        >
          <div className="flex min-w-0 items-center gap-1.5">
            <AlertTriangle className="size-3.5 shrink-0" />
            <span className="truncate">{saveError}</span>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            {mode === 'edit' && connectionState === 'ready' && !saveMachine.sessionSaveCorrelated && (
              confirmingReconnect ? (
                <>
                  <span className="text-[10px] font-medium">
                    {zh ? '重连将丢弃未落盘修改，确认？' : 'Reconnect discards unsaved edits?'}
                  </span>
                  <Button
                    type="button"
                    variant="destructive"
                    size="xs"
                    className="h-5 gap-1 px-2 text-[10px]"
                    disabled={reconnecting || saveState === 'saving'}
                    onClick={() => void launchSession(mode, detectDocumentTheme(), { preserveActiveOnFailure: true })}
                  >
                    <RefreshCw className={cn('size-2.5', reconnecting && 'animate-spin')} />
                    {reconnecting ? (zh ? '重连中…' : 'Reconnecting…') : zh ? '确认重连' : 'Confirm Reconnect'}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="xs"
                    className="h-5 px-1.5 text-[10px]"
                    disabled={reconnecting}
                    onClick={() => setConfirmingReconnect(false)}
                  >
                    {zh ? '取消' : 'Cancel'}
                  </Button>
                </>
              ) : (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-5 gap-1 px-2 text-[10px]"
                  disabled={reconnecting || saveState === 'saving'}
                  onClick={() => setConfirmingReconnect(true)}
                >
                  <RefreshCw className="size-2.5" />
                  {zh ? '重新连接校验' : 'Reconnect & Verify'}
                </Button>
              )
            )}
            {mode === 'edit' && connectionState === 'ready' && !confirmingReconnect && (
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-5 px-2 text-[10px]"
                disabled={reconnecting}
                onClick={triggerSave}
              >
                {zh ? '重试保存' : 'Retry Save'}
              </Button>
            )}
            {!confirmingReconnect && (
              <Button
                type="button"
                variant="ghost"
                size="xs"
                className="h-5 px-1.5 text-[10px]"
                disabled={reconnecting}
                onClick={() => setSaveMachine((prev) => ({ ...prev, saveError: null }))}
              >
                {zh ? '忽略' : 'Dismiss'}
              </Button>
            )}
          </div>
        </div>
      )}

      {connectionState === 'error' || connectionState === 'disconnected' ? (() => {
        const needsReconnectConfirm =
          saveState === 'dirty' || saveMachine.saveOutcomeUncertain || !saveMachine.sessionSaveCorrelated;
        return (
          <div className="flex flex-1 flex-col items-center justify-center gap-3 p-6 text-center">
            <div className="flex size-10 items-center justify-center rounded-xl border border-border/70 bg-muted/40">
              <AlertTriangle className="size-5 text-amber-500" />
            </div>
            <div className="space-y-1">
              <div className="text-xs font-medium text-foreground">
                {connectionState === 'disconnected'
                  ? zh
                    ? '文档编辑连接已断开'
                    : 'Office editor session disconnected'
                  : zh
                    ? 'Office 文档服务暂不可用'
                    : 'Office document service temporarily unavailable'}
              </div>
              {error && (
                <div className="max-w-md break-words font-mono text-[10.5px] text-muted-foreground">
                  {error}
                </div>
              )}
              {saveError && (
                <div className="max-w-md break-words text-[11px] text-amber-700 dark:text-amber-300">
                  {saveError}
                </div>
              )}
            </div>
            <div className="flex flex-wrap items-center justify-center gap-2">
              {needsReconnectConfirm ? (
                confirmingReconnect ? (
                  <>
                    <span className="text-[11px] font-medium text-amber-700 dark:text-amber-300">
                      {zh ? '重连将清除未确认修改状态，确认？' : 'Reconnect clears unconfirmed edits state?'}
                    </span>
                    <Button
                      type="button"
                      variant="destructive"
                      size="xs"
                      className="h-7 gap-1 px-2.5 text-[11px]"
                      disabled={reconnecting}
                      onClick={() => void launchSession(mode, detectDocumentTheme(), { preserveActiveOnFailure: true })}
                    >
                      <RefreshCw className={cn('size-3', reconnecting && 'animate-spin')} />
                      {reconnecting ? (zh ? '重连中…' : 'Reconnecting…') : zh ? '确认重连' : 'Confirm Reconnect'}
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="xs"
                      className="h-7 px-2.5 text-[11px]"
                      disabled={reconnecting}
                      onClick={() => setConfirmingReconnect(false)}
                    >
                      {zh ? '取消' : 'Cancel'}
                    </Button>
                  </>
                ) : (
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-7 gap-1 px-2.5 text-[11px]"
                    disabled={reconnecting}
                    onClick={() => setConfirmingReconnect(true)}
                  >
                    <RefreshCw className="size-3" />
                    {zh ? '重新连接' : 'Reconnect'}
                  </Button>
                )
              ) : (
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-7 gap-1 px-2.5 text-[11px]"
                  disabled={reconnecting}
                  onClick={() => void launchSession(mode, detectDocumentTheme())}
                >
                  <RefreshCw className="size-3" />
                  {zh ? '重新连接' : 'Reconnect'}
                </Button>
              )}
              {onFallbackToPages && !confirmingReconnect && (
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-7 px-2.5 text-[11px]"
                  onClick={onFallbackToPages}
                >
                  {zh ? '切换基础预览' : 'Fallback Preview'}
                </Button>
              )}
            </div>
          </div>
        );
      })() : (
        <div className="relative flex min-h-0 flex-1 flex-col bg-background">
          {session?.engine_provider === 'collabora_wopi' && session.launch_url ? (
            <>
              <form
                ref={wopiFormRef}
                action={session.launch_url}
                method="POST"
                target={iframeName}
                className="hidden"
              >
                <input type="hidden" name="access_token" value={session.access_token || ''} />
                <input
                  type="hidden"
                  name="access_token_ttl"
                  value={String(session.access_token_ttl || 0)}
                />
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
                onLoad={handleIframeLoad}
                sandbox={sandboxTokens}
                referrerPolicy="no-referrer"
                allow={resolveWatermarkMediaContainment(enforcedWatermark).officeClipboardIframeAllow}
                className="h-full w-full flex-1 border-0 bg-background"
              />
            </>
          ) : session?.engine_provider === 'onlyoffice' && onlyOfficeSrcDoc ? (
            <iframe
              key={`oo-${session.session_id}-${frameKey}`}
              title={descriptor.filename}
              srcDoc={onlyOfficeSrcDoc}
              onLoad={handleIframeLoad}
              sandbox={onlyOfficeSandboxTokens}
              referrerPolicy="no-referrer"
              allow={resolveWatermarkMediaContainment(enforcedWatermark).officePlainIframeAllow}
              className="h-full w-full flex-1 border-0 bg-background"
            />
          ) : session?.launch_url ? (
            <iframe
              key={`${session.session_id}-${frameKey}`}
              src={session.launch_url}
              title={descriptor.filename}
              onLoad={handleIframeLoad}
              sandbox="allow-scripts allow-same-origin allow-forms"
              referrerPolicy="no-referrer"
              allow={resolveWatermarkMediaContainment(enforcedWatermark).officePlainIframeAllow}
              className="h-full w-full flex-1 border-0 bg-background"
            />
          ) : null}

          {/* Opaque Veronica-themed loading curtain eliminates white flash in dark mode */}
          {showLoadingCurtain && (
            <div
              data-testid="office-engine-loading-curtain"
              className="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2.5 bg-background text-xs text-muted-foreground"
            >
              <Loader2 className="size-5 animate-spin text-foreground/70" />
              <span>
                {mode === 'edit'
                  ? zh
                    ? '正在打开文档编辑器…'
                    : 'Opening document editor…'
                  : mode === 'present'
                    ? zh
                      ? '正在准备演示放映…'
                      : 'Preparing presentation…'
                    : zh
                      ? '正在渲染文档预览…'
                      : 'Rendering document preview…'}
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
