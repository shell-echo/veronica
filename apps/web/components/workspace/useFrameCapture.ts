'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { apiJson } from '@/lib/studioApi';
import {
  FrameCaptureCoordinator,
  type FrameSurfaceTarget,
} from '@/lib/workspace/frameCaptureCoordinator';
import type { FrameSnapshotInfo, LiveConnectionGrant } from './ComputerLiveViewer';

export type { FrameSurfaceTarget };

export interface UseFrameCaptureOptions {
  sessionId: string | null;
  canExecute: boolean;
  isErased: boolean;
  isConnected: boolean;
  csrfToken: string;
  frameSlot: string | null;
  activeFrameSurface: FrameSurfaceTarget;
  activeConnection: LiveConnectionGrant | null;
  activeSurface: 'screen' | 'files';
  activeSessionRef: React.MutableRefObject<string | null>;
  setErrorMsg: React.Dispatch<React.SetStateAction<string | null>>;
  frameUnavailableHint: string;
}

/**
 * Manages live computer frame snapshots with Wave 4A `FrameCaptureCoordinator`
 * target-bound concurrency `(session, slot, surface, seq)` and 2s auto-refresh.
 */
export function useFrameCapture({
  sessionId,
  canExecute,
  isErased,
  isConnected,
  csrfToken,
  frameSlot,
  activeFrameSurface,
  activeConnection,
  activeSurface,
  activeSessionRef,
  setErrorMsg,
  frameUnavailableHint,
}: UseFrameCaptureOptions) {
  const [latestFrame, setLatestFrame] = useState<FrameSnapshotInfo | null>(null);
  const [autoRefreshFrame, setAutoRefreshFrame] = useState<boolean>(false);
  const [capturingFrame, setCapturingFrame] = useState<boolean>(false);
  const frameEtagRef = useRef<string>('');
  const [frameCoordinator] = useState(
    () => new FrameCaptureCoordinator({ maxInflightPerTarget: 1, maxForceInflightPerTarget: 2 }),
  );
  const frameCoordinatorRef = useRef<FrameCaptureCoordinator>(frameCoordinator);

  useEffect(() => {
    const changed = frameCoordinatorRef.current.setActiveTarget({
      session: sessionId ?? '',
      slot: frameSlot ?? '',
      surface: activeFrameSurface,
    });
    if (changed) {
      frameEtagRef.current = '';
      setCapturingFrame(false);
    }
  }, [sessionId, frameSlot, activeFrameSurface]);

  const resetFrameCaptureState = useCallback((nextSessionId: string | null) => {
    setLatestFrame(null);
    setAutoRefreshFrame(false);
    frameEtagRef.current = '';
    frameCoordinatorRef.current.invalidateAll();
    frameCoordinatorRef.current.setActiveTarget({
      session: nextSessionId ?? '',
      slot: '',
      surface: 'auto',
    });
    setCapturingFrame(false);
  }, []);

  const handleCaptureFrame = useCallback(
    async (opts?: { slot?: string; surface?: FrameSurfaceTarget; force?: boolean; isRetry?: boolean }) => {
      const targetSession = sessionId;
      if (!targetSession || !canExecute || isErased || !isConnected) return;
      const targetSlot = opts?.slot ?? frameSlot;
      const targetSurface: FrameSurfaceTarget = opts?.surface ?? activeFrameSurface;
      if (!targetSlot) return;

      const target = { session: targetSession, slot: targetSlot, surface: targetSurface };
      const coordinator = frameCoordinatorRef.current;
      if (opts?.slot || opts?.surface) {
        coordinator.setActiveTarget(target, { explicit: true });
      }
      const ticket = coordinator.tryBegin(target, { force: Boolean(opts?.force) });
      if (!ticket) return;

      if (opts?.force) {
        frameEtagRef.current = '';
      }
      setCapturingFrame(true);
      setErrorMsg(null);
      let shouldRetryRateLimit = false;
      try {
        const res = await apiJson<{
          captured?: boolean;
          not_modified?: boolean;
          paused_for_human_control?: boolean;
          etag?: string;
          asset?: FrameSnapshotInfo;
        }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/frame`, {
          method: 'POST',
          csrfToken,
          body: {
            slot: targetSlot,
            surface: targetSurface,
            max_width: 1280,
            format: 'webp',
            if_none_match: opts?.force ? undefined : frameEtagRef.current || undefined,
            allow_during_takeover: true,
            record: true,
          },
        });
        if (activeSessionRef.current !== targetSession || !coordinator.isCurrent(ticket)) return;
        if (!res.ok) {
          const rawErr = res.error ?? `frame-${res.status}`;
          if (res.status === 429 || rawErr.includes('sandbox-rate-limited')) {
            if (!opts?.isRetry) {
              shouldRetryRateLimit = true;
            }
            return;
          }
          if (
            res.status === 503 ||
            res.status === 502 ||
            res.status === 422 ||
            rawErr.includes('sandbox-surface-unavailable') ||
            rawErr.includes('sandbox-upstream-error') ||
            rawErr.includes('sandbox-slot-not-observable')
          ) {
            setAutoRefreshFrame(false);
            setErrorMsg(frameUnavailableHint);
          } else {
            setErrorMsg(rawErr);
          }
          return;
        }
        if (res.data.etag) {
          frameEtagRef.current = res.data.etag;
        }
        if (res.data.captured && res.data.asset && coordinator.commit(ticket)) {
          setLatestFrame(res.data.asset);
        }
      } finally {
        coordinator.finish(ticket);
        if (activeSessionRef.current === targetSession) {
          setCapturingFrame(coordinator.inflightCount(coordinator.getActiveTarget()) > 0);
        }
      }

      if (shouldRetryRateLimit) {
        await new Promise((r) => setTimeout(r, 600));
        if (activeSessionRef.current === targetSession && coordinator.isCurrent(ticket)) {
          await handleCaptureFrame({ ...opts, slot: targetSlot, surface: targetSurface, isRetry: true });
        }
      }
    },
    [
      sessionId,
      canExecute,
      isErased,
      isConnected,
      csrfToken,
      frameSlot,
      activeFrameSurface,
      activeSessionRef,
      setErrorMsg,
      frameUnavailableHint,
    ],
  );

  // Auto-refresh frame snapshot loop (2s interval, paused while live stream is active)
  useEffect(() => {
    if (!autoRefreshFrame || !frameSlot || activeConnection || activeSurface !== 'screen') return;
    const timer = setInterval(() => {
      void handleCaptureFrame();
    }, 2000);
    return () => clearInterval(timer);
  }, [autoRefreshFrame, frameSlot, activeConnection, activeSurface, handleCaptureFrame]);

  return {
    latestFrame,
    setLatestFrame,
    autoRefreshFrame,
    setAutoRefreshFrame,
    capturingFrame,
    frameEtagRef,
    frameCoordinatorRef,
    handleCaptureFrame,
    resetFrameCaptureState,
  };
}
