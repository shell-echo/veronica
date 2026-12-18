'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  GitBranch,
  Plus,
  Send,
  Square,
  Trash2,
  Wrench,
  Gauge,
  RefreshCw,
  AlertCircle,
  Search,
  FileCode2,
  ShieldCheck,
  XCircle,
  CheckCircle2,
  Bot,
  User,
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveToolResultRenderer } from '@/plugins/registry';
import { apiJson, consumeSseStream, type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Progress } from '@/components/ui/progress';
import { NativeSelect } from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  MarkdownMessage,
  extractArtifactsFromMessages,
  type WorkspaceArtifact,
} from './MarkdownMessage';
import { ArtifactsPanel } from './ArtifactsPanel';
import { BranchTreeGraph, type BranchTreeEntry } from './BranchTreeGraph';

interface GrantItem {
  grant_id: string;
  principal_id: string;
  allowed_models: string[];
  budget_token_limit: number;
  used_tokens?: number;
  reserved_tokens?: number;
  remaining_tokens?: number;
  revoked?: boolean;
  budget_frozen?: boolean;
}

interface SessionSummary {
  session_id: string;
  grant_id?: string;
  status?: string;
  message_count?: number;
  version?: number;
  tombstone_digest?: string;
}

interface SessionMessage {
  role: string;
  content: string;
  tool_call_id?: string;
  tool_name?: string;
}

interface ModuleItem {
  module_dir: string;
  module_id: string;
  state: string;
  version?: string;
}

interface ToolEventCard {
  id: string;
  toolName: string;
  status: 'calling' | 'done' | 'error' | 'approved' | 'rejected';
  payload: unknown;
}

interface PendingHitlRequest {
  sessionId: string;
  prompt: string;
  model: string;
  taskTag: string;
  tools: string[];
  gatedTools: string[];
  grantId: string;
}

interface TenantRoutingExplain {
  matched: boolean;
  reason: string;
  resolved_model?: string;
  offering_id?: string | null;
  display_name?: string;
  model_role?: string | null;
  matched_rule_id?: string | null;
  selection_strategy?: string;
  tier?: string | null;
  cost_per_1k_tokens?: number | null;
  static_latency_ms_p50?: number | null;
  observed_latency_ms_p50?: number | null;
  fallback_count?: number;
}

const AUTO_ROUTE_MODEL = '__auto__';

type InspectorTab = 'tree' | 'artifacts' | 'tools';

interface WorkspaceClientProps {
  sessionInfo: SessionInfoResponse;
}

export function WorkspaceClient({ sessionInfo }: WorkspaceClientProps) {
  const { t } = useI18n();
  const csrf = sessionInfo.csrfToken ?? '';
  const perms = useMemo(() => new Set(sessionInfo.tenantPermissions ?? []), [sessionInfo.tenantPermissions]);
  const canExecute = !sessionInfo.rbacEnabled || perms.has('agent:turn:execute');

  const [grants, setGrants] = useState<GrantItem[]>([]);
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [modules, setModules] = useState<ModuleItem[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string>('');
  const [sessionDetail, setSessionDetail] = useState<{
    status?: string;
    grant_id?: string;
    version?: number;
    messages?: SessionMessage[];
    tombstone_digest?: string;
    deleted_reason?: string;
  } | null>(null);
  const [treeEntries, setTreeEntries] = useState<BranchTreeEntry[]>([]);
  const [activeLeafId, setActiveLeafId] = useState<string | null>(null);
  const [treeVersion, setTreeVersion] = useState<number>(1);

  const [searchQuery, setSearchQuery] = useState('');
  const [newSessionId, setNewSessionId] = useState('');
  const [newSessionGrant, setNewSessionGrant] = useState('');
  const [selectedModel, setSelectedModel] = useState('');
  const [selectedTaskTag, setSelectedTaskTag] = useState('');
  const [catalogTaskTags, setCatalogTaskTags] = useState<string[]>([]);
  const [routePreview, setRoutePreview] = useState<TenantRoutingExplain | null>(null);
  const [enabledTools, setEnabledTools] = useState<string[]>([]);
  const [requireHitlAllTools, setRequireHitlAllTools] = useState(false);
  const [pendingHitl, setPendingHitl] = useState<PendingHitlRequest | null>(null);

  const [inspectorTab, setInspectorTab] = useState<InspectorTab>('tree');
  const [pinnedArtifacts, setPinnedArtifacts] = useState<WorkspaceArtifact[]>([]);
  const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(null);

  const [prompt, setPrompt] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [toolCards, setToolCards] = useState<ToolEventCard[]>([]);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerInfo, setBannerInfo] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const activeGrants = useMemo(() => grants.filter((g) => !g.revoked), [grants]);
  const admittedModules = useMemo(() => modules.filter((m) => m.state === 'active'), [modules]);
  const hitlToolSet = useMemo(() => new Set(studioConfig.hitlApprovalTools), []);

  const allArtifacts = useMemo(() => {
    const extracted = extractArtifactsFromMessages(sessionDetail?.messages ?? []);
    const seen = new Set(extracted.map((a) => a.content));
    const extras = pinnedArtifacts.filter((a) => !seen.has(a.content));
    return [...extracted, ...extras];
  }, [sessionDetail?.messages, pinnedArtifacts]);

  const loadSidebar = useCallback(async () => {
    const [gRes, sRes, mRes, cRes] = await Promise.all([
      apiJson<{ grants?: GrantItem[] }>('/api/tenant/agent/grants'),
      apiJson<{ sessions?: SessionSummary[] }>('/api/tenant/agent/sessions'),
      apiJson<{ modules?: ModuleItem[] }>('/api/tenant/modules'),
      apiJson<{ task_tags?: string[] }>('/api/tenant/routing/catalog'),
    ]);
    if (gRes.ok && Array.isArray(gRes.data.grants)) {
      setGrants(gRes.data.grants);
      const firstActive = gRes.data.grants.find((g) => !g.revoked);
      if (firstActive) {
        setNewSessionGrant((prev) => prev || firstActive.grant_id);
        setSelectedModel((prev) => prev || firstActive.allowed_models[0] || '');
      }
    }
    if (sRes.ok && Array.isArray(sRes.data.sessions)) {
      setSessions(sRes.data.sessions);
      setSelectedSessionId((prev) => {
        if (prev && sRes.data.sessions?.some((s) => s.session_id === prev)) return prev;
        return sRes.data.sessions?.find((s) => s.status !== 'erased')?.session_id ?? sRes.data.sessions?.[0]?.session_id ?? '';
      });
    }
    if (mRes.ok && Array.isArray(mRes.data.modules)) {
      setModules(mRes.data.modules);
    }
    if (cRes.ok && Array.isArray(cRes.data.task_tags)) {
      const nextTags = cRes.data.task_tags;
      setCatalogTaskTags(nextTags);
      setSelectedTaskTag((cur) => (cur && !nextTags.includes(cur) ? '' : cur));
    }
  }, []);

  const loadSelectedSession = useCallback(async (sid: string) => {
    if (!sid) {
      setSessionDetail(null);
      setTreeEntries([]);
      setActiveLeafId(null);
      return;
    }
    const [detRes, treeRes] = await Promise.all([
      apiJson<Record<string, unknown>>(`/api/tenant/agent/sessions/${encodeURIComponent(sid)}`),
      apiJson<Record<string, unknown>>(`/api/tenant/agent/sessions/${encodeURIComponent(sid)}/tree`),
    ]);
    if (detRes.ok) {
      setSessionDetail({
        status: typeof detRes.data.status === 'string' ? detRes.data.status : 'active',
        grant_id: typeof detRes.data.grant_id === 'string' ? detRes.data.grant_id : undefined,
        version: typeof detRes.data.version === 'number' ? detRes.data.version : 1,
        messages: Array.isArray(detRes.data.messages) ? (detRes.data.messages as SessionMessage[]) : [],
        tombstone_digest:
          typeof detRes.data.tombstone_digest === 'string' ? detRes.data.tombstone_digest : undefined,
        deleted_reason: typeof detRes.data.deleted_reason === 'string' ? detRes.data.deleted_reason : undefined,
      });
    } else {
      setBannerError(detRes.error ?? 'Failed to load session');
    }
    if (treeRes.ok) {
      setTreeEntries(Array.isArray(treeRes.data.entries) ? (treeRes.data.entries as BranchTreeEntry[]) : []);
      setActiveLeafId(typeof treeRes.data.active_leaf_id === 'string' ? treeRes.data.active_leaf_id : null);
      setTreeVersion(typeof treeRes.data.version === 'number' ? treeRes.data.version : 1);
    } else {
      setTreeEntries([]);
      setActiveLeafId(null);
    }
  }, []);

  useEffect(() => {
    void loadSidebar();
  }, [loadSidebar]);

  useEffect(() => {
    setPendingHitl(null);
    setPinnedArtifacts([]);
    setSelectedArtifactId(null);
    if (selectedSessionId) {
      void loadSelectedSession(selectedSessionId);
    }
  }, [selectedSessionId, loadSelectedSession]);

  const currentGrant = useMemo(() => {
    const gid = sessionDetail?.grant_id || newSessionGrant;
    return grants.find((g) => g.grant_id === gid) ?? activeGrants[0] ?? null;
  }, [grants, activeGrants, sessionDetail?.grant_id, newSessionGrant]);

  useEffect(() => {
    if (
      selectedModel !== AUTO_ROUTE_MODEL &&
      currentGrant &&
      currentGrant.allowed_models.length > 0 &&
      !currentGrant.allowed_models.includes(selectedModel)
    ) {
      setSelectedModel(currentGrant.allowed_models[0]);
    }
  }, [currentGrant, selectedModel]);

  useEffect(() => {
    if (!selectedModel || !csrf) {
      setRoutePreview(null);
      return;
    }
    let cancelled = false;
    const body: Record<string, unknown> = {
      execution_surface: 'sse',
      has_tools: enabledTools.length > 0,
    };
    if (currentGrant?.grant_id) {
      body.grant_id = currentGrant.grant_id;
    }
    if (selectedModel === AUTO_ROUTE_MODEL) {
      body.auto_route = true;
      if (selectedTaskTag.trim()) {
        body.task_tag = selectedTaskTag.trim();
      }
    } else {
      body.model = selectedModel;
    }
    void apiJson<TenantRoutingExplain>('/api/tenant/routing/explain', {
      method: 'POST',
      csrfToken: csrf,
      body,
    }).then((res) => {
      if (cancelled) return;
      if (res.ok && res.data && typeof res.data.matched === 'boolean') {
        setRoutePreview(res.data);
      } else {
        setRoutePreview(null);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [selectedModel, selectedTaskTag, currentGrant?.grant_id, enabledTools.length, csrf]);

  const handleOpenArtifact = (artifact: WorkspaceArtifact) => {
    setPinnedArtifacts((prev) => [artifact, ...prev.filter((x) => x.content !== artifact.content)].slice(0, 12));
    setSelectedArtifactId(artifact.id);
    setInspectorTab('artifacts');
  };

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setBannerInfo(null);
    const sid = newSessionId.trim() || `sess-${Date.now().toString(36)}`;
    if (!newSessionGrant) {
      setBannerError(t('workspace.errNoGrant'));
      return;
    }
    const res = await apiJson('/api/tenant/agent/sessions', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        session_id: sid,
        grant_id: newSessionGrant,
        system_prompt: 'You are a helpful enterprise assistant governed by Veronica.',
      },
    });
    if (!res.ok) {
      setBannerError(`Create session failed (${res.status}): ${res.error}`);
      return;
    }
    setNewSessionId('');
    setBannerInfo(t('workspace.infoCreatedSession', { sessionId: sid }));
    await loadSidebar();
    setSelectedSessionId(sid);
  };

  const handleEraseSession = async (sid: string) => {
    setBannerError(null);
    const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(sid)}`, {
      method: 'DELETE',
      csrfToken: csrf,
      body: { reason: 'studio-user-erasure' },
    });
    if (!res.ok) {
      setBannerError(`BP03R2 erasure failed (${res.status}): ${res.error}`);
      return;
    }
    setBannerInfo(t('workspace.infoErasedSession', { sessionId: sid }));
    await loadSidebar();
    await loadSelectedSession(sid);
  };

  const handleSwitchBranch = async (entryId: string | null) => {
    if (!selectedSessionId) return;
    setBannerError(null);
    const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(selectedSessionId)}/branch`, {
      method: 'POST',
      csrfToken: csrf,
      body: {
        target_entry_id: entryId,
        expected_version: treeVersion,
      },
    });
    if (!res.ok) {
      setBannerError(`Branch switch failed (${res.status}): ${res.error}`);
      return;
    }
    setBannerInfo(t('workspace.infoSwitchedBranch', { target: entryId ?? 'root' }));
    await loadSelectedSession(selectedSessionId);
  };

  const handleStopStream = async () => {
    if (activeRunId) {
      await apiJson(`/api/tenant/agent/runs/${encodeURIComponent(activeRunId)}/cancel`, {
        method: 'POST',
        csrfToken: csrf,
        body: { reason: 'studio-user-stop' },
      });
    }
    abortRef.current?.abort();
  };

  const executeStreamingTurn = async (
    targetSessionId: string,
    userPrompt: string,
    model: string,
    toolsList: string[],
    hitlApproved = false,
    taskTag = '',
  ) => {
    if (!targetSessionId || streaming) return;
    setBannerError(null);
    setBannerInfo(null);
    setStreaming(true);
    setStreamingText('');
    setActiveRunId(null);

    const runId = `run_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
    setActiveRunId(runId);
    const ac = new AbortController();
    abortRef.current = ac;

    const toolDefs = toolsList.map((name) => ({
      name,
      description: `Governed B08 module ${name}`,
      parameters: { type: 'object', additionalProperties: true },
    }));

    try {
      const headers: Record<string, string> = {
        'Content-Type': 'application/json; charset=utf-8',
        'X-Studio-Csrf-Token': csrf,
      };
      if (hitlApproved) {
        headers['X-Studio-Hitl-Approved'] = '1';
      }
      const res = await fetch(
        `/api/stream/agent/sessions/${encodeURIComponent(targetSessionId)}/turns/stream`,
        {
          method: 'POST',
          credentials: 'same-origin',
          headers,
          body: JSON.stringify({
            ...(model === AUTO_ROUTE_MODEL
              ? { auto_route: true, ...(taskTag ? { task_tag: taskTag } : {}) }
              : { model }),
            message: userPrompt,
            work_order_id: `wo-${targetSessionId}`,
            max_tokens: 512,
            run_id: runId,
            ...(toolDefs.length > 0 ? { tools: toolDefs, allowed_tools: toolsList } : {}),
          }),
          signal: ac.signal,
        },
      );

      if (!res.ok) {
        const errBody = await res.json().catch(() => ({ error: `http-${res.status}` }));
        setBannerError(`Turn rejected (${res.status}): ${errBody.error ?? 'unknown-error'}`);
        return;
      }

      setPrompt('');
      await consumeSseStream(res, (ev) => {
        if (!ev.json) return;
        const payload = (ev.json.payload as Record<string, unknown> | undefined) ?? {};
        if (ev.event === 'text_delta' || ev.json.event_type === 'text_delta') {
          const delta =
            typeof payload.delta === 'string'
              ? payload.delta
              : typeof payload.text === 'string'
                ? payload.text
                : '';
          if (delta) setStreamingText((prev) => prev + delta);
        } else if (ev.event === 'tool_call_start' || ev.json.event_type === 'tool_call_start') {
          const name = String(payload.tool_name ?? payload.name ?? 'tool');
          setToolCards((prev) => [
            { id: `${Date.now()}-${name}`, toolName: name, status: 'calling', payload },
            ...prev.slice(0, 15),
          ]);
        } else if (ev.event === 'tool_call_end' || ev.json.event_type === 'tool_call_end') {
          const name = String(payload.tool_name ?? payload.name ?? 'tool');
          setToolCards((prev) => [
            { id: `${Date.now()}-${name}`, toolName: name, status: 'done', payload: payload.output ?? payload },
            ...prev.slice(0, 15),
          ]);
        } else if (ev.event === 'agent_end' || ev.json.event_type === 'agent_end') {
          const mr = payload.model_resolution as Record<string, unknown> | undefined;
          if (mr && typeof mr === 'object') {
            const ruleName = String(mr.matched_rule_id ?? mr.model_role ?? 'auto');
            const roleName = String(mr.model_role ?? '');
            const execModel = String(mr.executed_model_id ?? mr.model_id ?? '');
            const execProv = String(mr.executed_provider_id ?? mr.provider_id ?? '');
            const failoverUsed = mr.failover_used === true;
            if (execModel && execProv) {
              setBannerInfo(
                t(failoverUsed ? 'workspace.infoAutoRoutedFailover' : 'workspace.infoAutoRouted', {
                  rule: ruleName,
                  role: roleName,
                  model: execModel,
                  provider: execProv,
                }),
              );
            }
          }
        } else if (ev.event === 'error' || ev.json.event_type === 'error') {
          setBannerError(`Stream error: ${String(payload.error ?? 'unknown-stream-error')}`);
        } else if (ev.event === 'cancelled' || ev.json.event_type === 'cancelled') {
          setBannerInfo(t('workspace.infoCancelled'));
        }
      });
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        setBannerError(err instanceof Error ? err.message : 'Streaming failed');
      }
    } finally {
      abortRef.current = null;
      setStreaming(false);
      setStreamingText('');
      setActiveRunId(null);
      await Promise.all([loadSidebar(), loadSelectedSession(targetSessionId)]);
    }
  };

  const handleSendTurn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSessionId || !prompt.trim() || streaming || pendingHitl) return;
    const model = selectedModel || currentGrant?.allowed_models[0] || 'gpt-4o-mini';
    const gatedTools = requireHitlAllTools
      ? enabledTools
      : enabledTools.filter((toolName) => hitlToolSet.has(toolName));

    if (gatedTools.length > 0) {
      setPendingHitl({
        sessionId: selectedSessionId,
        prompt: prompt.trim(),
        model,
        taskTag: selectedTaskTag,
        tools: [...enabledTools],
        gatedTools,
        grantId: currentGrant?.grant_id ?? '--',
      });
      return;
    }
    await executeStreamingTurn(selectedSessionId, prompt.trim(), model, enabledTools, false, selectedTaskTag);
  };

  const approveHitl = async () => {
    if (!pendingHitl) return;
    const req = pendingHitl;
    setPendingHitl(null);
    if (req.sessionId !== selectedSessionId) {
      setBannerError(t('workspace.errHitlSessionChanged'));
      return;
    }
    setToolCards((prev) => [
      {
        id: `hitl-ok-${Date.now()}`,
        toolName: req.gatedTools.join(', '),
        status: 'approved',
        payload: { decision: 'approved', session_id: req.sessionId, model: req.model, grant_id: req.grantId },
      },
      ...prev.slice(0, 15),
    ]);
    await executeStreamingTurn(req.sessionId, req.prompt, req.model, req.tools, true, req.taskTag);
  };

  const rejectHitl = () => {
    if (!pendingHitl) return;
    const req = pendingHitl;
    setPendingHitl(null);
    setToolCards((prev) => [
      {
        id: `hitl-no-${Date.now()}`,
        toolName: req.gatedTools.join(', '),
        status: 'rejected',
        payload: { decision: 'rejected', model: req.model, grant_id: req.grantId },
      },
      ...prev.slice(0, 15),
    ]);
    setBannerInfo(t('workspace.infoHitlRejected', { tools: req.gatedTools.join(', ') }));
  };

  const filteredSessions = useMemo(
    () =>
      sessions.filter((s) =>
        searchQuery.trim() ? s.session_id.toLowerCase().includes(searchQuery.trim().toLowerCase()) : true,
      ),
    [sessions, searchQuery],
  );

  const usedPct = currentGrant
    ? Math.min(100, Math.round(((currentGrant.used_tokens ?? 0) / Math.max(1, currentGrant.budget_token_limit)) * 100))
    : 0;

  return (
    <div className="mx-auto grid min-h-[calc(100vh-5.75rem)] max-w-[1600px] grid-cols-1 lg:grid-cols-12">
      {/* Left Sidebar: Sessions */}
      <aside className="flex flex-col gap-3 border-b bg-sidebar p-4 lg:col-span-3 lg:border-r lg:border-b-0">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            {t('workspace.sessions')}
          </h2>
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={() => void loadSidebar()}
            title={t('workspace.refreshSessions')}
          >
            <RefreshCw className="size-3.5" />
          </Button>
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute top-2.5 left-2.5 size-3.5 text-muted-foreground" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={t('workspace.filterSessions')}
            className="h-8 pl-8 text-xs"
          />
        </div>

        {canExecute && (
          <form onSubmit={handleCreateSession} className="space-y-2 rounded-lg border bg-card p-3 shadow-2xs">
            <Input
              value={newSessionId}
              onChange={(e) => setNewSessionId(e.target.value)}
              placeholder={t('workspace.newSessionPlaceholder')}
              className="h-8 font-mono text-xs"
            />
            <div className="flex gap-1.5">
              <NativeSelect
                value={newSessionGrant}
                onChange={(e) => setNewSessionGrant(e.target.value)}
                className="h-8 min-w-0 flex-1 font-mono text-[11px]"
              >
                <option value="">{t('workspace.selectGrant')}</option>
                {activeGrants.map((g) => (
                  <option key={g.grant_id} value={g.grant_id}>
                    {g.grant_id} ({g.remaining_tokens ?? g.budget_token_limit} tok)
                  </option>
                ))}
              </NativeSelect>
              <Button type="submit" size="sm" className="h-8 px-2.5">
                <Plus className="size-3.5" />
                {t('workspace.newButton')}
              </Button>
            </div>
          </form>
        )}

        <Separator />

        <div className="max-h-[560px] flex-1 space-y-1.5 overflow-y-auto pr-0.5">
          {filteredSessions.length === 0 ? (
            <div className="rounded-lg border border-dashed p-5 text-center text-xs text-muted-foreground">
              {t('workspace.noSessions')}
            </div>
          ) : (
            filteredSessions.map((s) => {
              const selected = s.session_id === selectedSessionId;
              const erased = s.status === 'erased' || Boolean(s.tombstone_digest);
              return (
                <div
                  key={s.session_id}
                  onClick={() => setSelectedSessionId(s.session_id)}
                  className={cn(
                    'group cursor-pointer rounded-lg border px-3 py-2.5 transition-colors',
                    selected
                      ? 'border-foreground/25 bg-card shadow-2xs'
                      : 'border-transparent hover:border-border hover:bg-accent/50',
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-mono text-xs font-medium text-foreground">{s.session_id}</span>
                    <Badge variant={erased ? 'destructive' : 'secondary'} className="font-mono text-[10px]">
                      {erased ? t('common.erased') : `v${s.version ?? 1}`}
                    </Badge>
                  </div>
                  <div className="mt-1 flex items-center justify-between font-mono text-[11px] text-muted-foreground">
                    <span className="truncate">{s.grant_id ?? '--'}</span>
                    {!erased && canExecute && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="size-6 opacity-60 hover:text-destructive hover:opacity-100"
                        onClick={(ev) => {
                          ev.stopPropagation();
                          void handleEraseSession(s.session_id);
                        }}
                        title={t('workspace.eraseTooltip')}
                      >
                        <Trash2 className="size-3" />
                      </Button>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </aside>

      {/* Center Pane: Editorial Chat Surface */}
      <section className="flex flex-col bg-background lg:col-span-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b px-6 py-3.5">
          <div>
            <h1 className="text-sm font-semibold tracking-tight">
              {selectedSessionId ? selectedSessionId : t('workspace.titleFallback')}
            </h1>
            <p className="mt-0.5 font-mono text-[11px] text-muted-foreground">
              tenant={sessionInfo.session?.tenantId} · state={sessionInfo.tenantState} · Sig v2 SSE
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <NativeSelect
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="h-8 w-auto min-w-[180px] font-mono text-xs"
            >
              <option value={AUTO_ROUTE_MODEL}>{t('workspace.autoRouteOption')}</option>
              {(currentGrant?.allowed_models ?? ['gpt-4o-mini']).map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </NativeSelect>
            {selectedModel === AUTO_ROUTE_MODEL && (
              <NativeSelect
                value={selectedTaskTag}
                onChange={(e) => setSelectedTaskTag(e.target.value)}
                className="h-8 w-auto min-w-[150px] font-mono text-xs"
              >
                <option value="">{t('workspace.taskTagDefault')}</option>
                {catalogTaskTags.map((tag) => {
                  const label =
                    tag === 'deep_analysis'
                      ? t('workspace.taskTagDeepAnalysis')
                      : tag === 'fast_triage'
                        ? t('workspace.taskTagFastTriage')
                        : `task_tag=${tag}`;
                  return (
                    <option key={tag} value={tag}>
                      {label}
                    </option>
                  );
                })}
              </NativeSelect>
            )}
          </div>
          {routePreview && (
            <div className="flex w-full flex-wrap items-center gap-1.5 pt-1 text-[11px]">
              <span className="font-mono text-muted-foreground">{t('workspace.routePreviewLabel')}</span>
              {routePreview.matched ? (
                <>
                  {routePreview.matched_rule_id && (
                    <Badge variant="default" className="font-mono text-[10px]">
                      {routePreview.matched_rule_id}
                    </Badge>
                  )}
                  <Badge variant="secondary" className="font-mono text-[10px]">
                    {routePreview.resolved_model}
                    {routePreview.model_role ? ` · ${routePreview.model_role}` : ''}
                  </Badge>
                  {routePreview.tier && (
                    <Badge variant="outline" className="font-mono text-[10px]">
                      tier={routePreview.tier}
                    </Badge>
                  )}
                  {(routePreview.observed_latency_ms_p50 != null || (routePreview.static_latency_ms_p50 ?? 0) > 0) && (
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {routePreview.observed_latency_ms_p50 != null
                        ? t('workspace.routePreviewLiveP50', { ms: routePreview.observed_latency_ms_p50 })
                        : t('workspace.routePreviewStaticP50', { ms: routePreview.static_latency_ms_p50 ?? 0 })}
                    </Badge>
                  )}
                  {(routePreview.fallback_count ?? 0) > 0 && (
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {t('workspace.routePreviewFallbacks', { count: routePreview.fallback_count ?? 0 })}
                    </Badge>
                  )}
                </>
              ) : (
                <Badge variant="destructive" className="font-mono text-[10px]">
                  {t('workspace.routePreviewBlocked', { reason: routePreview.reason })}
                </Badge>
              )}
            </div>
          )}
        </div>

        {(bannerError || bannerInfo) && (
          <div className="space-y-2 px-6 pt-3">
            {bannerError && (
              <Alert variant="destructive">
                <AlertCircle className="size-4" />
                <AlertTitle>{t('workspace.actionBlocked')}</AlertTitle>
                <AlertDescription className="font-mono">{bannerError}</AlertDescription>
              </Alert>
            )}
            {bannerInfo && (
              <Alert variant="success">
                <CheckCircle2 className="size-4" />
                <AlertDescription className="font-mono">{bannerInfo}</AlertDescription>
              </Alert>
            )}
          </div>
        )}

        {/* Messages Stream */}
        <div className="flex-1 overflow-y-auto px-6 py-5">
          <div className="mx-auto max-w-3xl space-y-5">
            {sessionDetail?.tombstone_digest ? (
              <Alert variant="destructive">
                <ShieldCheck className="size-4" />
                <AlertTitle>{t('workspace.tombstoneTitle')}</AlertTitle>
                <AlertDescription className="mt-1 space-y-1 font-mono">
                  <div className="break-all">digest: {sessionDetail.tombstone_digest}</div>
                  <div>reason: {sessionDetail.deleted_reason ?? 'erased'}</div>
                </AlertDescription>
              </Alert>
            ) : (
              <>
                {(sessionDetail?.messages ?? []).map((m, idx) => (
                  <div key={idx} className={cn('flex gap-3', m.role === 'user' ? 'justify-end' : 'justify-start')}>
                    {m.role !== 'user' && (
                      <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-md border bg-muted">
                        <Bot className="size-3.5 text-foreground" />
                      </div>
                    )}
                    <div
                      className={cn(
                        'min-w-0 max-w-[90%] rounded-xl px-4 py-3 text-sm leading-relaxed',
                        m.role === 'user'
                          ? 'bg-primary text-primary-foreground shadow-2xs'
                          : m.role === 'assistant'
                            ? 'w-full border bg-card text-card-foreground shadow-2xs'
                            : 'w-full border bg-muted/50 font-mono text-xs',
                      )}
                    >
                      <div
                        className={cn(
                          'mb-1.5 flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider',
                          m.role === 'user' ? 'text-primary-foreground/75' : 'text-muted-foreground',
                        )}
                      >
                        {m.role}
                        {m.tool_name ? ` · ${m.tool_name}` : ''}
                      </div>
                      {m.role === 'assistant' ? (
                        <MarkdownMessage content={m.content} onOpenArtifact={handleOpenArtifact} />
                      ) : (
                        <div className="whitespace-pre-wrap break-words">{m.content}</div>
                      )}
                    </div>
                    {m.role === 'user' && (
                      <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-md border bg-secondary">
                        <User className="size-3.5 text-foreground" />
                      </div>
                    )}
                  </div>
                ))}

                {streaming && (
                  <div className="flex gap-3">
                    <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-md border bg-muted">
                      <Bot className="size-3.5 text-foreground" />
                    </div>
                    <div className="w-full rounded-xl border bg-card px-4 py-3 shadow-2xs">
                      <div className="mb-1.5 flex items-center gap-2 font-mono text-[10px] uppercase text-muted-foreground">
                        <span className="size-2 animate-pulse rounded-full bg-emerald-500" />
                        {t('workspace.streamingLabel', { runId: activeRunId ?? '' })}
                      </div>
                      <MarkdownMessage content={streamingText || '...'} onOpenArtifact={handleOpenArtifact} />
                    </div>
                  </div>
                )}

                {(sessionDetail?.messages?.length ?? 0) === 0 && !streaming && (
                  <div className="rounded-xl border border-dashed py-16 text-center text-sm text-muted-foreground">
                    {selectedSessionId
                      ? t('workspace.emptyMessagesSelected')
                      : t('workspace.emptyMessagesNone')}
                  </div>
                )}
              </>
            )}
          </div>
        </div>

        {/* Bottom Composer */}
        <div className="border-t bg-muted/20 px-6 py-4">
          <div className="mx-auto max-w-3xl space-y-2.5">
            {admittedModules.length > 0 && canExecute && (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="inline-flex items-center gap-1 text-[11px] font-medium text-muted-foreground">
                    <Wrench className="size-3" /> {t('workspace.b08Tools')}
                  </span>
                  {admittedModules.map((mod) => {
                    const toolKey = mod.module_dir || mod.module_id;
                    const checked = enabledTools.includes(toolKey);
                    const isHitlGated = requireHitlAllTools || hitlToolSet.has(toolKey);
                    return (
                      <label
                        key={toolKey}
                        className={cn(
                          'inline-flex cursor-pointer items-center gap-1 rounded-md border px-2 py-0.5 font-mono text-[11px] transition-colors',
                          checked
                            ? 'border-foreground/40 bg-primary text-primary-foreground'
                            : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                        )}
                      >
                        <input
                          type="checkbox"
                          className="sr-only"
                          checked={checked}
                          onChange={() =>
                            setEnabledTools((prev) =>
                              checked ? prev.filter((x) => x !== toolKey) : [...prev, toolKey],
                            )
                          }
                        />
                        {toolKey}
                        {isHitlGated && (
                          <span
                            className={cn(
                              'rounded px-1 text-[9px] font-semibold',
                              checked ? 'bg-primary-foreground/20 text-primary-foreground' : 'bg-amber-500/15 text-amber-700 dark:text-amber-300',
                            )}
                          >
                            HITL
                          </span>
                        )}
                      </label>
                    );
                  })}
                </div>
                <label className="inline-flex cursor-pointer items-center gap-1.5 text-[11px] text-muted-foreground">
                  <input
                    type="checkbox"
                    checked={requireHitlAllTools}
                    onChange={(e) => setRequireHitlAllTools(e.target.checked)}
                    className="rounded border-input accent-primary"
                  />
                  {t('workspace.approveAllTools')}
                </label>
              </div>
            )}

            <form onSubmit={handleSendTurn} className="flex items-center gap-2">
              <Input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                disabled={!selectedSessionId || !canExecute || streaming || Boolean(sessionDetail?.tombstone_digest)}
                placeholder={
                  !canExecute
                    ? t('workspace.placeholderReadOnly')
                    : selectedSessionId
                      ? t('workspace.placeholderActive')
                      : t('workspace.placeholderNoSession')
                }
                className="h-10 flex-1 bg-background"
              />
              {streaming ? (
                <Button type="button" variant="destructive" className="h-10" onClick={() => void handleStopStream()}>
                  <Square className="size-3.5" />
                  {t('workspace.stop')}
                </Button>
              ) : (
                <Button
                  type="submit"
                  className="h-10"
                  disabled={!selectedSessionId || !canExecute || !prompt.trim() || Boolean(sessionDetail?.tombstone_digest)}
                >
                  <Send className="size-3.5" />
                  {t('workspace.send')}
                </Button>
              )}
            </form>
          </div>
        </div>
      </section>

      {/* Right Inspector */}
      <aside className="flex flex-col gap-4 border-t bg-sidebar p-4 lg:col-span-3 lg:border-t-0 lg:border-l">
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <CardTitle className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                <Gauge className="size-3.5 text-foreground" />
                {t('workspace.budgetMeter')}
              </CardTitle>
              {currentGrant?.budget_frozen && <Badge variant="destructive">{t('common.frozen')}</Badge>}
            </div>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {currentGrant ? (
              <>
                <div className="flex items-baseline justify-between font-mono text-xs">
                  <span className="font-medium text-foreground">{currentGrant.grant_id}</span>
                  <span className="text-muted-foreground">{usedPct}%</span>
                </div>
                <Progress
                  value={usedPct}
                  indicatorClassName={
                    usedPct >= 90 ? 'bg-destructive' : usedPct >= 70 ? 'bg-amber-500' : 'bg-emerald-600'
                  }
                />
                <div className="flex justify-between font-mono text-[11px] text-muted-foreground">
                  <span>{t('workspace.budgetUsed', { used: currentGrant.used_tokens ?? 0 })}</span>
                  <span>{t('workspace.budgetLimit', { limit: currentGrant.budget_token_limit })}</span>
                </div>
              </>
            ) : (
              <div className="text-xs text-muted-foreground">{t('workspace.noGrant')}</div>
            )}
          </CardContent>
        </Card>

        <Card className="flex-1">
          <CardContent className="pt-4">
            <Tabs value={inspectorTab} onValueChange={(v) => setInspectorTab(v as InspectorTab)}>
              <TabsList className="grid w-full grid-cols-3">
                <TabsTrigger value="tree">
                  <GitBranch className="size-3" />
                  {t('workspace.tab.tree')}
                </TabsTrigger>
                <TabsTrigger value="artifacts">
                  <FileCode2 className="size-3" />
                  {t('workspace.tab.artifacts', { count: allArtifacts.length })}
                </TabsTrigger>
                <TabsTrigger value="tools">
                  <Wrench className="size-3" />
                  {t('workspace.tab.tools', { count: toolCards.length })}
                </TabsTrigger>
              </TabsList>

              <TabsContent value="tree" className="mt-3 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] text-muted-foreground">
                    {t('workspace.treeMeta', { version: treeVersion, count: treeEntries.length })}
                  </span>
                  {canExecute && selectedSessionId && treeEntries.length > 0 && (
                    <Button
                      type="button"
                      variant="outline"
                      size="xs"
                      className="h-6 text-[10px]"
                      onClick={() => void handleSwitchBranch(null)}
                    >
                      {t('workspace.resetRoot')}
                    </Button>
                  )}
                </div>
                <BranchTreeGraph
                  entries={treeEntries}
                  activeLeafId={activeLeafId}
                  canSwitch={canExecute}
                  onSwitchBranch={(id) => void handleSwitchBranch(id)}
                />
              </TabsContent>

              <TabsContent value="artifacts" className="mt-3">
                <ArtifactsPanel
                  artifacts={allArtifacts}
                  selectedId={selectedArtifactId}
                  onSelect={setSelectedArtifactId}
                />
              </TabsContent>

              <TabsContent value="tools" className="mt-3">
                <div className="max-h-80 space-y-2 overflow-y-auto">
                  {toolCards.length === 0 ? (
                    <div className="rounded-lg border border-dashed p-5 text-center text-xs text-muted-foreground">
                      {t('workspace.noTools')}
                    </div>
                  ) : (
                    toolCards.map((card) => {
                      const customRenderer = resolveToolResultRenderer(studioConfig, card.toolName, card.payload);
                      return (
                        <div key={card.id}>
                          {customRenderer ? (
                            customRenderer.render({ toolName: card.toolName, payload: card.payload })
                          ) : (
                            <div className="rounded-lg border bg-muted/40 p-2.5 font-mono text-[11px]">
                              <div className="mb-1 flex items-center justify-between">
                                <span className="font-medium text-foreground">{card.toolName}</span>
                                <Badge variant={card.status === 'rejected' ? 'destructive' : 'secondary'}>
                                  {card.status}
                                </Badge>
                              </div>
                              <pre className="max-h-28 overflow-auto text-[10px] text-muted-foreground">
                                {JSON.stringify(card.payload, null, 2)}
                              </pre>
                            </div>
                          )}
                        </div>
                      );
                    })
                  )}
                </div>
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>
      </aside>

      {/* Radix Dialog for HITL Tool Approval Gate */}
      <Dialog open={pendingHitl !== null} onOpenChange={(open) => !open && rejectHitl()}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShieldCheck className="size-5 text-amber-600" />
              {t('workspace.hitlTitle')}
            </DialogTitle>
            <DialogDescription>
              {t('workspace.hitlDesc')}
            </DialogDescription>
          </DialogHeader>
          {pendingHitl && (
            <div className="space-y-3 text-xs">
              <div className="flex flex-wrap gap-1.5">
                {pendingHitl.gatedTools.map((toolName) => (
                  <Badge key={toolName} variant="warning" className="font-mono">
                    {toolName}
                  </Badge>
                ))}
                <Badge variant="outline" className="font-mono">
                  model={pendingHitl.model}
                </Badge>
                <Badge variant="outline" className="font-mono">
                  grant={pendingHitl.grantId}
                </Badge>
              </div>
              <div className="rounded-lg border bg-muted/50 p-3 font-mono text-xs text-foreground">
                {pendingHitl.prompt}
              </div>
            </div>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={rejectHitl}>
              <XCircle className="size-4" />
              {t('workspace.hitlReject')}
            </Button>
            <Button type="button" onClick={() => void approveHitl()}>
              <CheckCircle2 className="size-4" />
              {t('workspace.hitlApprove')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
