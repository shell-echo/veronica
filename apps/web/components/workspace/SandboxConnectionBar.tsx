'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AlertTriangle, Cpu, RefreshCw, RotateCcw, ShieldCheck } from 'lucide-react';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { NativeSelect } from '@/components/ui/select';

interface SandboxConnectionSummary {
  connection_id: string;
  adapter_kind: string;
  state: string;
  health_status: string;
  guarantee_tier: string;
  endpoint_fencing_proven: boolean;
}

interface SessionBindingSummary {
  binding_id: string;
  connection_id: string;
  allocation_gen: number;
  fencing_token: number;
  state: string;
  remote_workspace_id: string;
}

interface SessionOperationSummary {
  operation_id: string;
  operation_kind: string;
  status: string;
  error_code: string;
}

export interface SandboxConnectionBarProps {
  sessionId: string | null;
  csrfToken?: string;
  canExecute: boolean;
  isErased: boolean;
  onBindingChanged?: () => void;
}

/**
 * Compact session-level Sandbox provider selector + workspace_lost reset / outcome_unknown reconciliation bar.
 * Automatically stays hidden when no governed neutral connections or anomalies exist.
 */
export function SandboxConnectionBar({
  sessionId,
  csrfToken,
  canExecute,
  isErased,
  onBindingChanged,
}: SandboxConnectionBarProps) {
  const { t } = useI18n();
  const [connections, setConnections] = useState<SandboxConnectionSummary[]>([]);
  const [selectedConnId, setSelectedConnId] = useState('');
  const [binding, setBinding] = useState<SessionBindingSummary | null>(null);
  const [frozenOps, setFrozenOps] = useState<SessionOperationSummary[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const loadState = useCallback(async () => {
    safeAbort(abortRef.current);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    try {
      const connRes = await apiJson<{ connections: SandboxConnectionSummary[] }>('/api/tenant/sandbox/connections', {
        signal: ctrl.signal,
      });
      if (ctrl.signal.aborted) return;
      const activeConns = connRes.ok ? (connRes.data.connections ?? []).filter((c) => c.state === 'active') : [];
      setConnections(activeConns);

      if (!sessionId || isErased) {
        setBinding(null);
        setFrozenOps([]);
        return;
      }
      const opRes = await apiJson<{
        binding: SessionBindingSummary | null;
        operations: SessionOperationSummary[];
      }>(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox/operations`, { signal: ctrl.signal });
      if (ctrl.signal.aborted) return;
      if (opRes.ok) {
        setBinding(opRes.data.binding ?? null);
        // Surface ALL unresolved/freezing statuses (pending, accepted, running, outcome_unknown) so users can reconcile!
        setFrozenOps(
          (opRes.data.operations ?? []).filter((o) =>
            ['pending', 'accepted', 'running', 'outcome_unknown'].includes(o.status),
          ),
        );
        if (opRes.data.binding?.connection_id) {
          setSelectedConnId(opRes.data.binding.connection_id);
        } else if (activeConns.length > 0) {
          setSelectedConnId((prev) => prev || activeConns[0].connection_id);
        }
      } else {
        setBinding(null);
        setFrozenOps([]);
      }
    } catch {
      if (!ctrl.signal.aborted) {
        setBinding(null);
        setFrozenOps([]);
      }
    }
  }, [sessionId, isErased]);

  useEffect(() => {
    // P1-9: Synchronously clear previous session binding & frozen ops on session switch!
    setBinding(null);
    setFrozenOps([]);
    setFeedback(null);
    void loadState();
    return () => safeAbort(abortRef.current);
  }, [loadState]);

  const handleAttachOrSwitch = async (reset = false) => {
    if (!sessionId || !csrfToken || !canExecute || isErased) return;
    setBusy(reset ? 'reset' : 'attach');
    setFeedback(null);
    try {
      const payload: Record<string, unknown> = {};
      if (selectedConnId) payload.connection_id = selectedConnId;
      if (reset) payload.reset = true;
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox`, {
        method: 'POST',
        csrfToken,
        body: payload,
      });
      if (!res.ok) {
        setFeedback(res.error || 'sandbox-bind-failed');
      } else {
        await loadState();
        onBindingChanged?.();
      }
    } finally {
      setBusy(null);
    }
  };

  const handleReconcile = async (opId: string) => {
    if (!sessionId || !csrfToken || !canExecute) return;
    setBusy(opId);
    setFeedback(null);
    try {
      const res = await apiJson(
        `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox/operations/${encodeURIComponent(opId)}/reconcile`,
        {
          method: 'POST',
          csrfToken,
          body: { probe_remote: true },
        },
      );
      if (!res.ok) {
        setFeedback(res.error || 'sandbox-reconcile-failed');
      } else {
        await loadState();
        onBindingChanged?.();
      }
    } finally {
      setBusy(null);
    }
  };

  const workspaceLost = binding?.state === 'workspace_lost';
  if (connections.length === 0 && !workspaceLost && frozenOps.length === 0) {
    return null;
  }

  return (
    <div className="shrink-0 space-y-1.5 border-b border-border/60 bg-muted/20 px-3 py-2 text-[11px]">
      {connections.length > 0 && sessionId && !isErased && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-1.5">
            <Cpu className="size-3.5 shrink-0 text-primary" />
            <span className="font-medium text-foreground">{t('capabilities.workspace.providerLabel')}</span>
            {binding && (
              <Badge variant="outline" className="font-mono text-[10px]">
                gen {binding.allocation_gen} · fence {binding.fencing_token}
              </Badge>
            )}
          </div>
          <div className="flex items-center gap-1.5">
            <NativeSelect
              value={selectedConnId}
              onChange={(e) => setSelectedConnId(e.target.value)}
              disabled={!canExecute || busy !== null}
              className="h-6 max-w-[160px] text-[11px]"
              aria-label={t('capabilities.workspace.providerLabel')}
            >
              {connections.map((c) => (
                <option key={c.connection_id} value={c.connection_id}>
                  {c.connection_id} ({c.adapter_kind})
                </option>
              ))}
            </NativeSelect>
            <Button
              type="button"
              size="xs"
              variant="outline"
              className="h-6 px-2 text-[10px]"
              disabled={!canExecute || !selectedConnId || busy !== null}
              onClick={() => void handleAttachOrSwitch(false)}
            >
              {busy === 'attach' ? (
                <RefreshCw className="size-3 animate-spin" />
              ) : (
                t('capabilities.workspace.bindProvider')
              )}
            </Button>
          </div>
        </div>
      )}

      {workspaceLost && (
        <div className="flex items-center justify-between gap-2 rounded-md border border-amber-500/35 bg-amber-500/10 px-2.5 py-1.5 text-amber-900 dark:text-amber-200">
          <div className="flex min-w-0 items-center gap-1.5">
            <AlertTriangle className="size-3.5 shrink-0 text-amber-500" />
            <span className="truncate">{t('capabilities.workspace.workspaceLostBanner')}</span>
          </div>
          <Button
            type="button"
            size="xs"
            variant="outline"
            className="h-6 shrink-0 gap-1 border-amber-500/50 px-2 text-[10px]"
            disabled={!canExecute || busy !== null}
            onClick={() => void handleAttachOrSwitch(true)}
          >
            <RotateCcw className="size-3" />
            <span>{t('capabilities.workspace.resetWorkspace')}</span>
          </Button>
        </div>
      )}

      {frozenOps.map((op) => (
        <div
          key={op.operation_id}
          className="flex items-center justify-between gap-2 rounded-md border border-rose-500/35 bg-rose-500/10 px-2.5 py-1.5 text-rose-900 dark:text-rose-200"
        >
          <div className="flex min-w-0 items-center gap-1.5">
            <ShieldCheck className="size-3.5 shrink-0 text-rose-500" />
            <span className="truncate">
              {t('capabilities.workspace.frozenOpBanner', { opId: op.operation_id })}
            </span>
          </div>
          <Button
            type="button"
            size="xs"
            variant="outline"
            className="h-6 shrink-0 border-rose-500/50 px-2 text-[10px]"
            disabled={!canExecute || busy !== null}
            onClick={() => void handleReconcile(op.operation_id)}
          >
            {busy === op.operation_id ? (
              <RefreshCw className="size-3 animate-spin" />
            ) : (
              t('capabilities.workspace.reconcileOp')
            )}
          </Button>
        </div>
      ))}

      {feedback && <div className="text-[11px] text-destructive">{feedback}</div>}
    </div>
  );
}
