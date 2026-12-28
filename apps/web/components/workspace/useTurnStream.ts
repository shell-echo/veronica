'use client';

import { useCallback, useEffect, useRef } from 'react';
import { safeAbort } from '@/lib/studioApi';

export interface UseTurnStreamOptions {
  selectedSessionId: string;
  visibleSessionRef: React.MutableRefObject<string>;
  onAbortForSessionSwitch: () => void;
}

/**
 * Owns SSE turn stream `AbortController` lifecycle and Wave 4A ownership invariants:
 * - Unmount aborts any active stream and clears controller refs.
 * - Switching `selectedSessionId` aborts any stream owned by a different session.
 * - `beginOwnedStream` aborts superseded controllers and binds `(controller, sessionId)`.
 * - `isOwnedController` prevents stale `finally` blocks from resetting newer turns.
 */
export function useTurnStream({
  selectedSessionId,
  visibleSessionRef,
  onAbortForSessionSwitch,
}: UseTurnStreamOptions) {
  const isMountedRef = useRef(true);
  const abortRef = useRef<AbortController | null>(null);
  const abortOwnerRef = useRef<{ controller: AbortController; sessionId: string } | null>(null);
  const onAbortRef = useRef(onAbortForSessionSwitch);
  onAbortRef.current = onAbortForSessionSwitch;

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      safeAbort(abortRef.current);
      abortRef.current = null;
      abortOwnerRef.current = null;
    };
  }, []);

  useEffect(() => {
    visibleSessionRef.current = selectedSessionId;
    if (abortOwnerRef.current && abortOwnerRef.current.sessionId !== selectedSessionId) {
      safeAbort(abortOwnerRef.current.controller);
      abortRef.current = null;
      abortOwnerRef.current = null;
      onAbortRef.current();
    }
  }, [selectedSessionId, visibleSessionRef]);

  const beginOwnedStream = useCallback((targetSessionId: string): AbortController => {
    const ac = new AbortController();
    if (abortRef.current && abortRef.current !== ac) {
      safeAbort(abortRef.current);
    }
    abortRef.current = ac;
    abortOwnerRef.current = { controller: ac, sessionId: targetSessionId };
    return ac;
  }, []);

  const isOwnedController = useCallback((controller: AbortController): boolean => {
    return abortRef.current === controller;
  }, []);

  const releaseOwnedStream = useCallback((controller: AbortController): boolean => {
    if (abortRef.current !== controller) return false;
    abortRef.current = null;
    if (abortOwnerRef.current?.controller === controller) {
      abortOwnerRef.current = null;
    }
    return true;
  }, []);

  return {
    isMountedRef,
    abortRef,
    abortOwnerRef,
    beginOwnedStream,
    isOwnedController,
    releaseOwnedStream,
  };
}
