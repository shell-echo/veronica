'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { apiJson } from '@/lib/studioApi';
import { HITL_APPROVED_HEADER } from '@/studio.policy';
import type { LiveConnectionGrant } from './ComputerLiveViewer';

export interface ActiveControlLease {
  lease_id: string;
  slot: string;
  control_fence?: number;
  expires_at?: number;
}

export interface UseControlLeaseOptions {
  sessionId: string | null;
  canExecute: boolean;
  isErased: boolean;
  csrfToken: string;
  activeSessionRef: React.MutableRefObject<string | null>;
  activeConnCleanupRef: React.MutableRefObject<{ sessionId: string; connectionId: string; csrf: string } | null>;
  setActiveConnection: React.Dispatch<React.SetStateAction<LiveConnectionGrant | null>>;
  setGrantAccessMode: React.Dispatch<React.SetStateAction<'view' | 'control'>>;
  setErrorMsg: React.Dispatch<React.SetStateAction<string | null>>;
}

/**
 * Manages human control lease state, 10s automatic renewal (30s TTL),
 * lease acquisition/release/transfer, and fail-safe downgrade on renewal failure.
 */
export function useControlLease({
  sessionId,
  canExecute,
  isErased,
  csrfToken,
  activeSessionRef,
  activeConnCleanupRef,
  setActiveConnection,
  setGrantAccessMode,
  setErrorMsg,
}: UseControlLeaseOptions) {
  const [activeControlLease, setActiveControlLease] = useState<ActiveControlLease | null>(null);
  const activeControlLeaseIdRef = useRef<string | null>(null);
  activeControlLeaseIdRef.current = activeControlLease?.lease_id ?? null;

  // Automatic 10s lease renewal while Human Control is active (preserves 30s TTL without HITL re-prompt)
  useEffect(() => {
    if (!activeControlLease || !sessionId || isErased) return;
    const leaseId = activeControlLease.lease_id;
    const targetSession = sessionId;
    const timer = setInterval(() => {
      if (activeControlLeaseIdRef.current !== leaseId) return;
      void apiJson(
        `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control/${encodeURIComponent(leaseId)}/renew`,
        {
          method: 'POST',
          csrfToken,
          body: { ttl_seconds: 30 },
        },
      )
        .then((res) => {
          if (!res.ok && activeSessionRef.current === targetSession && activeControlLeaseIdRef.current === leaseId) {
            setActiveControlLease(null);
            setGrantAccessMode('view');
            const curConn = activeConnCleanupRef.current;
            setActiveConnection((cur) => (cur && cur.access_mode === 'control' ? { ...cur, access_mode: 'view' } : cur));
            if (curConn && curConn.connectionId) {
              void apiJson(
                `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/connections/${encodeURIComponent(curConn.connectionId)}/mode`,
                { method: 'POST', csrfToken, body: { access_mode: 'view', release_lease: true } },
              ).catch(() => {
                // best-effort server downgrade sync
              });
            }
          }
        })
        .catch(() => {
          if (activeSessionRef.current === targetSession && activeControlLeaseIdRef.current === leaseId) {
            setActiveControlLease(null);
            setGrantAccessMode('view');
            setActiveConnection((cur) => (cur && cur.access_mode === 'control' ? { ...cur, access_mode: 'view' } : cur));
          }
        });
    }, 10_000);
    return () => clearInterval(timer);
  }, [
    activeControlLease,
    sessionId,
    isErased,
    csrfToken,
    activeSessionRef,
    activeConnCleanupRef,
    setActiveConnection,
    setGrantAccessMode,
  ]);

  const transferControlLeaseToSlot = useCallback(
    async (targetSlot: string): Promise<string | null> => {
      const targetSession = sessionId;
      if (!targetSession || !canExecute || isErased) return null;
      if (activeControlLease && activeControlLease.slot === targetSlot) {
        return activeControlLease.lease_id;
      }
      if (activeControlLease) {
        const oldLid = activeControlLease.lease_id;
        activeControlLeaseIdRef.current = null;
        setActiveControlLease(null);
        await apiJson(
          `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control/${encodeURIComponent(oldLid)}`,
          { method: 'DELETE', csrfToken },
        );
      }
      const res = await apiJson<{
        control_lease?: { control_lease_id?: string; control_fence?: number };
      }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control`, {
        method: 'POST',
        csrfToken,
        headers: { [HITL_APPROVED_HEADER]: '1' },
        body: { slot: targetSlot, ttl_seconds: 30, force: true },
      });
      if (activeSessionRef.current !== targetSession) return null;
      if (!res.ok || !res.data.control_lease?.control_lease_id) {
        setErrorMsg(res.error ?? `acquire-control-${res.status}`);
        return null;
      }
      const newLid = res.data.control_lease.control_lease_id;
      setActiveControlLease({
        lease_id: newLid,
        slot: targetSlot,
        control_fence: res.data.control_lease.control_fence,
      });
      setGrantAccessMode('control');
      return newLid;
    },
    [
      sessionId,
      canExecute,
      isErased,
      activeControlLease,
      csrfToken,
      activeSessionRef,
      setErrorMsg,
      setGrantAccessMode,
    ],
  );

  return {
    activeControlLease,
    setActiveControlLease,
    activeControlLeaseIdRef,
    transferControlLeaseToSlot,
  };
}
