'use client';

import { useCallback, useEffect, useRef } from 'react';
import { SessionStreamControllerRegistry } from '@/lib/workspace/sessionRuns';

export interface UseTurnStreamOptions {
  selectedSessionId: string;
  visibleSessionRef: React.MutableRefObject<string>;
  identityKey?: string;
  onAbortAllForIdentityChange?: () => void;
}

/**
 * Owns per-session SSE turn stream `AbortController` lifecycles so tasks continue running
 * in the background while the user switches sessions or opens a new chat:
 * - Switching `selectedSessionId` updates `visibleSessionRef` without aborting active streams.
 * - `beginOwnedStream(sessionId)` aborts only a superseded controller on the same `sessionId`.
 * - `abortSessionStream(sessionId)` aborts only the specified session's stream.
 * - Unmount or `identityKey` (tenant/principal) change aborts all active streams cleanly.
 */
export function useTurnStream({
  selectedSessionId,
  visibleSessionRef,
  identityKey = '',
  onAbortAllForIdentityChange,
}: UseTurnStreamOptions) {
  const isMountedRef = useRef(true);
  const registryRef = useRef<SessionStreamControllerRegistry>(new SessionStreamControllerRegistry());
  const prevIdentityRef = useRef<string>(identityKey);
  const onAbortAllRef = useRef(onAbortAllForIdentityChange);
  onAbortAllRef.current = onAbortAllForIdentityChange;

  useEffect(() => {
    isMountedRef.current = true;
    const reg = registryRef.current;
    return () => {
      isMountedRef.current = false;
      reg.abortAll();
    };
  }, []);

  useEffect(() => {
    visibleSessionRef.current = selectedSessionId;
  }, [selectedSessionId, visibleSessionRef]);

  useEffect(() => {
    if (prevIdentityRef.current !== identityKey) {
      prevIdentityRef.current = identityKey;
      registryRef.current.abortAll();
      onAbortAllRef.current?.();
    }
  }, [identityKey]);

  const beginOwnedStream = useCallback((targetSessionId: string): AbortController => {
    return registryRef.current.begin(targetSessionId);
  }, []);

  const isOwnedController = useCallback((targetSessionId: string, controller: AbortController): boolean => {
    return registryRef.current.isOwned(targetSessionId, controller);
  }, []);

  const releaseOwnedStream = useCallback((targetSessionId: string, controller: AbortController): boolean => {
    return registryRef.current.release(targetSessionId, controller);
  }, []);

  const abortSessionStream = useCallback((targetSessionId: string): AbortController | null => {
    return registryRef.current.abortSession(targetSessionId);
  }, []);

  const getSessionController = useCallback((targetSessionId: string): AbortController | null => {
    return registryRef.current.get(targetSessionId);
  }, []);

  const abortAllStreams = useCallback((): void => {
    registryRef.current.abortAll();
  }, []);

  return {
    isMountedRef,
    beginOwnedStream,
    isOwnedController,
    releaseOwnedStream,
    abortSessionStream,
    getSessionController,
    abortAllStreams,
  };
}
