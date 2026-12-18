'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  Play,
  RefreshCw,
  Terminal,
  Trash2,
  ExternalLink,
  ShieldAlert,
  CheckCircle2,
  Plug,
  Ban,
  AlertCircle,
} from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import type { WorkspaceSkill } from '@/plugins/registry';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription } from '@/components/ui/alert';

interface SandboxHealth {
  provider?: string;
  configured?: boolean;
  reachable?: boolean;
  base_url?: string;
  capability_count?: number;
  hint?: string;
  error?: string;
}

interface SandboxCapability {
  id: string;
  description?: string;
  category?: string;
  web_accessible?: boolean;
}

interface SandboxSlot {
  capability: string;
  slot_id: string;
  state: string;
  web_accessible?: boolean;
  access_mode?: string;
}

interface SandboxWorkspace {
  id: string;
  generation?: number;
  state?: string;
  slots?: SandboxSlot[];
  etag?: string;
}

interface SandboxGrant {
  grant_id: string;
  capability: string;
  redeem_url?: string;
  expires_at?: string;
  access_mode?: string;
}

interface SandboxExecOutput {
  command: string;
  capability: string;
  exitCode: number;
  stdout: string;
  stderr: string;
}

export interface SandboxPanelProps {
  sessionId: string;
  csrfToken: string;
  canExecute: boolean;
  isErased: boolean;
  activeSkill: WorkspaceSkill | null;
}

const DEFAULT_CAPABILITY_HINTS = ['coding', 'browser', 'desktop', 'vscode'];

function isSafeExternalGrantUrl(raw: string | undefined): string | null {
  if (!raw || typeof raw !== 'string') return null;
  try {
    const parsed = new URL(raw);
    if (parsed.username || parsed.password) return null;
    if (parsed.protocol === 'https:') return parsed.toString();
    if (
      parsed.protocol === 'http:' &&
      (parsed.hostname === '127.0.0.1' || parsed.hostname === 'localhost' || parsed.hostname === '[::1]')
    ) {
      return parsed.toString();
    }
    return null;
  } catch {
    return null;
  }
}

export function SandboxPanel({
  sessionId,
  csrfToken,
  canExecute,
  isErased,
  activeSkill,
}: SandboxPanelProps) {
  const { t } = useI18n();
  const [loading, setLoading] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [health, setHealth] = useState<SandboxHealth | null>(null);
  const [capabilities, setCapabilities] = useState<SandboxCapability[]>([]);
  const [attached, setAttached] = useState(false);
  const [workspaceId, setWorkspaceId] = useState<string>('');
  const [workspace, setWorkspace] = useState<SandboxWorkspace | null>(null);
  const [grants, setGrants] = useState<SandboxGrant[]>([]);
  const [execCmd, setExecCmd] = useState('');
  const [execOutput, setExecOutput] = useState<SandboxExecOutput | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const loadSeqRef = useRef(0);

  const loadSandboxState = useCallback(async () => {
    const reqSeq = ++loadSeqRef.current;
    setLoading(true);
    setErrorMsg(null);
    try {
      const capRes = await apiJson<{ sandbox?: SandboxHealth; capabilities?: SandboxCapability[] }>(
        '/api/tenant/sandbox/capabilities',
      );
      if (reqSeq !== loadSeqRef.current) return;
      if (capRes.ok) {
        setHealth(capRes.data.sandbox ?? null);
        setCapabilities(Array.isArray(capRes.data.capabilities) ? capRes.data.capabilities : []);
      }

      if (!sessionId || isErased) {
        setAttached(false);
        setWorkspace(null);
        setWorkspaceId('');
        setGrants([]);
        return;
      }

      const sbRes = await apiJson<{
        workspace_id?: string;
        attached?: boolean;
        workspace?: SandboxWorkspace | null;
        active_grant_ids?: string[];
        sandbox?: SandboxHealth;
      }>(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox`);

      if (reqSeq !== loadSeqRef.current) return;
      if (sbRes.ok) {
        setWorkspaceId(sbRes.data.workspace_id ?? '');
        setAttached(Boolean(sbRes.data.attached));
        setWorkspace(sbRes.data.workspace ?? null);
        if (sbRes.data.sandbox) {
          setHealth(sbRes.data.sandbox);
        }
        const serverGrantIds = Array.isArray(sbRes.data.active_grant_ids) ? sbRes.data.active_grant_ids : [];
        setGrants((prev) => {
          const byId = new Map(prev.map((g) => [g.grant_id, g]));
          return serverGrantIds.map(
            (gid) =>
              byId.get(gid) ?? {
                grant_id: gid,
                capability: 'slot',
              },
          );
        });
      } else if (sbRes.status !== 404) {
        setErrorMsg(sbRes.error ?? `http-${sbRes.status}`);
      }
    } finally {
      if (reqSeq === loadSeqRef.current) {
        setLoading(false);
      }
    }
  }, [sessionId, isErased]);

  useEffect(() => {
    setGrants([]);
    setExecOutput(null);
    void loadSandboxState();
  }, [loadSandboxState]);

  const attachedCapMap = useMemo(() => {
    const map = new Map<string, SandboxSlot>();
    for (const slot of workspace?.slots ?? []) {
      map.set(slot.capability, slot);
    }
    return map;
  }, [workspace?.slots]);

  const requiredCaps = useMemo(
    () => new Set(activeSkill?.requiredSandboxCapabilities ?? []),
    [activeSkill?.requiredSandboxCapabilities],
  );

  const displayCapabilities = useMemo<SandboxCapability[]>(() => {
    if (capabilities.length > 0) return capabilities;
    return DEFAULT_CAPABILITY_HINTS.map((id) => ({
      id,
      web_accessible: id !== 'coding',
    }));
  }, [capabilities]);

  const isConnected = Boolean(health?.configured && health?.reachable);

  const handleProvision = async () => {
    if (!sessionId || !canExecute || isErased) return;
    setBusyAction('provision');
    setErrorMsg(null);
    const initialCaps =
      activeSkill?.requiredSandboxCapabilities && activeSkill.requiredSandboxCapabilities.length > 0
        ? activeSkill.requiredSandboxCapabilities
        : ['coding'];
    const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox`, {
      method: 'POST',
      csrfToken,
      body: { capabilities: initialCaps },
    });
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `provision-failed-${res.status}`);
      return;
    }
    await loadSandboxState();
  };

  const handleEnsureCapability = async (capId: string) => {
    if (!sessionId || !canExecute || isErased) return;
    setBusyAction(`cap:${capId}`);
    setErrorMsg(null);
    const res = await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox/capabilities/${encodeURIComponent(capId)}/ensure`,
      {
        method: 'POST',
        csrfToken,
        body: {},
      },
    );
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `ensure-${capId}-failed-${res.status}`);
      return;
    }
    await loadSandboxState();
  };

  const handleIssueGrant = async (capId: string) => {
    if (!sessionId || !canExecute || isErased) return;
    setBusyAction(`grant:${capId}`);
    setErrorMsg(null);
    const res = await apiJson<{ grant?: { grant_id?: string; redeem_url?: string; expires_at?: string; access_mode?: string } }>(
      `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox/grants`,
      {
        method: 'POST',
        csrfToken,
        body: { capability: capId, access_mode: 'view', auto_attach: true },
      },
    );
    setBusyAction(null);
    if (!res.ok || !res.data.grant?.grant_id) {
      setErrorMsg(res.error ?? `grant-${capId}-failed-${res.status}`);
      return;
    }
    const g = res.data.grant;
    setGrants((prev) => [
      {
        grant_id: g.grant_id!,
        capability: capId,
        redeem_url: g.redeem_url,
        expires_at: g.expires_at,
        access_mode: g.access_mode,
      },
      ...prev.filter((item) => item.grant_id !== g.grant_id),
    ]);
    await loadSandboxState();
  };

  const handleRevokeGrant = async (grantId: string) => {
    if (!sessionId || !canExecute) return;
    setBusyAction(`revoke:${grantId}`);
    setErrorMsg(null);
    const res = await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox/grants/${encodeURIComponent(grantId)}`,
      {
        method: 'DELETE',
        csrfToken,
      },
    );
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `revoke-failed-${res.status}`);
      return;
    }
    setGrants((prev) => prev.filter((item) => item.grant_id !== grantId));
  };

  const handleDestroy = async () => {
    if (!sessionId || !canExecute) return;
    setBusyAction('destroy');
    setErrorMsg(null);
    const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox`, {
      method: 'DELETE',
      csrfToken,
    });
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `destroy-failed-${res.status}`);
      return;
    }
    setGrants([]);
    setExecOutput(null);
    await loadSandboxState();
  };

  const handleExec = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sessionId || !canExecute || !execCmd.trim() || isErased) return;
    setBusyAction('exec');
    setErrorMsg(null);
    const cmd = execCmd.trim();
    const res = await apiJson<{
      exec?: {
        capability?: string;
        result?: { stdout?: string; stderr?: string; exit_code?: number };
      };
    }>(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox/exec`, {
      method: 'POST',
      csrfToken,
      body: { command: cmd, capability: 'coding', timeout_seconds: 30 },
    });
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `exec-failed-${res.status}`);
      return;
    }
    const r = res.data.exec?.result;
    setExecOutput({
      command: cmd,
      capability: res.data.exec?.capability ?? 'coding',
      exitCode: r?.exit_code ?? 0,
      stdout: r?.stdout ?? '',
      stderr: r?.stderr ?? '',
    });
    setExecCmd('');
    await loadSandboxState();
  };

  return (
    <div className="space-y-3 text-xs">
      {/* Sandbox Provider Status Header */}
      <div className="rounded-lg border bg-muted/40 p-2.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-1.5">
            <Box className="size-3.5 shrink-0 text-foreground" />
            <span className="truncate font-mono text-[11px] font-semibold">
              {health?.provider ?? 'shell-echo/sandbox'}
            </span>
          </div>
          <div className="flex items-center gap-1">
            <Badge
              variant={isConnected ? 'success' : health?.configured ? 'warning' : 'secondary'}
              className="font-mono text-[10px]"
            >
              {isConnected
                ? t('workspace.sandbox.statusConnected')
                : health?.configured
                  ? t('workspace.sandbox.statusOffline')
                  : t('workspace.sandbox.statusUnconfigured')}
            </Badge>
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6"
              disabled={loading}
              onClick={() => void loadSandboxState()}
              title={t('workspace.sandbox.refresh')}
            >
              <RefreshCw className={cn('size-3', loading && 'animate-spin')} />
            </Button>
          </div>
        </div>

        {!health?.configured ? (
          <div className="mt-2 rounded-md border border-dashed bg-background/70 p-2 font-mono text-[10px] leading-relaxed text-muted-foreground">
            <div className="flex items-center gap-1 font-sans text-[11px] font-medium text-foreground">
              <ShieldAlert className="size-3.5 text-amber-500" />
              {t('workspace.sandbox.unconfiguredTitle')}
            </div>
            <p className="mt-1 font-sans text-[11px]">{t('workspace.sandbox.unconfiguredDesc')}</p>
            <code className="mt-1.5 block break-all rounded bg-muted px-2 py-1 text-[10px] text-foreground">
              VERONICA_SANDBOX_BASE_URL=http://127.0.0.1:8081
            </code>
          </div>
        ) : (
          <div className="mt-2 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-1 font-mono text-[10px] text-muted-foreground">
              <span className="truncate">{workspaceId || '--'}</span>
              <span>
                {attached
                  ? `gen=${workspace?.generation ?? 1} · ${workspace?.state ?? 'ready'}`
                  : t('workspace.sandbox.notAttached')}
              </span>
            </div>
            {sessionId && !isErased && canExecute && (
              <div className="flex gap-1.5">
                {!attached ? (
                  <Button
                    type="button"
                    size="xs"
                    className="h-7 flex-1 text-[11px]"
                    disabled={!isConnected || busyAction !== null}
                    onClick={() => void handleProvision()}
                  >
                    <Play className="size-3" />
                    {t('workspace.sandbox.provision')}
                  </Button>
                ) : (
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-7 flex-1 text-[11px] text-destructive hover:text-destructive"
                    disabled={busyAction !== null}
                    onClick={() => void handleDestroy()}
                  >
                    <Trash2 className="size-3" />
                    {t('workspace.sandbox.destroy')}
                  </Button>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {errorMsg && (
        <Alert variant="destructive" className="py-2">
          <AlertCircle className="size-3.5" />
          <AlertDescription className="font-mono text-[11px]">{errorMsg}</AlertDescription>
        </Alert>
      )}

      {/* Composable Capability Slots */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            {t('workspace.sandbox.capabilitiesTitle')}
          </span>
          {activeSkill?.requiredSandboxCapabilities && activeSkill.requiredSandboxCapabilities.length > 0 && (
            <span className="font-mono text-[10px] text-muted-foreground">
              skill: {activeSkill.requiredSandboxCapabilities.join(', ')}
            </span>
          )}
        </div>
        <div className="space-y-1.5">
          {displayCapabilities.map((cap) => {
            const slot = attachedCapMap.get(cap.id);
            const needed = requiredCaps.has(cap.id);
            return (
              <div
                key={cap.id}
                className={cn(
                  'flex items-center justify-between gap-2 rounded-lg border px-2.5 py-2',
                  slot
                    ? 'border-emerald-500/30 bg-emerald-500/5'
                    : needed
                      ? 'border-primary/35 bg-primary/5'
                      : 'border-border/80 bg-card/60',
                )}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-[11px] font-medium text-foreground">{cap.id}</span>
                    {needed && (
                      <Badge variant="outline" className="h-4 px-1 font-mono text-[9px]">
                        {t('workspace.sandbox.skillRequired')}
                      </Badge>
                    )}
                    {slot && (
                      <Badge variant="success" className="h-4 gap-0.5 px-1 font-mono text-[9px]">
                        <CheckCircle2 className="size-2.5" />
                        {slot.state}
                      </Badge>
                    )}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  {!slot && isConnected && sessionId && !isErased && canExecute && (
                    <Button
                      type="button"
                      variant="outline"
                      size="xs"
                      className="h-6 px-2 text-[10px]"
                      disabled={busyAction !== null}
                      onClick={() => void handleEnsureCapability(cap.id)}
                    >
                      <Plug className="size-2.5" />
                      {t('workspace.sandbox.attach')}
                    </Button>
                  )}
                  {cap.web_accessible && isConnected && sessionId && !isErased && canExecute && (
                    <Button
                      type="button"
                      variant="secondary"
                      size="xs"
                      className="h-6 px-2 text-[10px]"
                      disabled={busyAction !== null}
                      onClick={() => void handleIssueGrant(cap.id)}
                    >
                      <ExternalLink className="size-2.5" />
                      {t('workspace.sandbox.grant')}
                    </Button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Active One-Time Web Gateway Grants */}
      {grants.length > 0 && (
        <div className="space-y-1.5">
          <div className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            {t('workspace.sandbox.activeGrantsTitle')}
          </div>
          {grants.map((g) => (
            <div key={g.grant_id} className="flex items-center justify-between gap-2 rounded-lg border bg-card px-2.5 py-1.5 font-mono text-[10px]">
              <div className="min-w-0 truncate">
                <span className="font-semibold text-foreground">{g.capability}</span> · {g.grant_id}
              </div>
              <div className="flex shrink-0 items-center gap-1">
                {(() => {
                  const safeUrl = isSafeExternalGrantUrl(g.redeem_url);
                  return safeUrl ? (
                    <a
                      href={safeUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex h-6 items-center gap-1 rounded border bg-background px-2 text-[10px] text-foreground hover:bg-accent"
                    >
                      <ExternalLink className="size-2.5" />
                      {t('workspace.sandbox.openView')}
                    </a>
                  ) : null;
                })()}
                <Button
                  type="button"
                  variant="ghost"
                  size="xs"
                  className="h-6 px-1.5 text-[10px] text-destructive"
                  disabled={busyAction !== null}
                  onClick={() => void handleRevokeGrant(g.grant_id)}
                >
                  <Ban className="size-2.5" />
                  {t('workspace.sandbox.revoke')}
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Bounded Container Exec Console */}
      {isConnected && sessionId && !isErased && canExecute && (
        <div className="space-y-2 border-t pt-2.5">
          <div className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            <Terminal className="size-3" />
            {t('workspace.sandbox.execTitle')}
          </div>
          <form onSubmit={handleExec} className="flex gap-1.5">
            <Input
              value={execCmd}
              onChange={(e) => setExecCmd(e.target.value)}
              placeholder={t('workspace.sandbox.execPlaceholder')}
              className="h-7 flex-1 font-mono text-[11px]"
              disabled={busyAction !== null}
            />
            <Button type="submit" size="xs" className="h-7 px-2.5 text-[11px]" disabled={!execCmd.trim() || busyAction !== null}>
              {t('workspace.sandbox.execRun')}
            </Button>
          </form>
          {execOutput && (
            <div className="rounded-lg border bg-muted/60 p-2 font-mono text-[10px]">
              <div className="mb-1 flex items-center justify-between text-muted-foreground">
                <span className="truncate">$ {execOutput.command}</span>
                <Badge variant={execOutput.exitCode === 0 ? 'success' : 'destructive'} className="h-4 px-1 text-[9px]">
                  exit={execOutput.exitCode}
                </Badge>
              </div>
              {execOutput.stdout && (
                <pre className="max-h-32 overflow-auto whitespace-pre-wrap text-foreground">{execOutput.stdout}</pre>
              )}
              {execOutput.stderr && (
                <pre className="mt-1 max-h-24 overflow-auto whitespace-pre-wrap text-destructive">{execOutput.stderr}</pre>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
