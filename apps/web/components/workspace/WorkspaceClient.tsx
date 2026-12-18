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
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveToolResultRenderer } from '@/plugins/registry';
import { apiJson, consumeSseStream, type SessionInfoResponse } from '@/lib/studioApi';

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

interface TreeEntry {
  entry_id: string;
  parent_entry_id: string | null;
  role: string;
  content?: string;
  tool_name?: string;
  created_at?: string;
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
  status: 'calling' | 'done' | 'error';
  payload: unknown;
}

interface WorkspaceClientProps {
  sessionInfo: SessionInfoResponse;
}

export function WorkspaceClient({ sessionInfo }: WorkspaceClientProps) {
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
  const [treeEntries, setTreeEntries] = useState<TreeEntry[]>([]);
  const [activeLeafId, setActiveLeafId] = useState<string | null>(null);
  const [treeVersion, setTreeVersion] = useState<number>(1);

  const [searchQuery, setSearchQuery] = useState('');
  const [newSessionId, setNewSessionId] = useState('');
  const [newSessionGrant, setNewSessionGrant] = useState('');
  const [selectedModel, setSelectedModel] = useState('');
  const [enabledTools, setEnabledTools] = useState<string[]>([]);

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

  const loadSidebar = useCallback(async () => {
    const [gRes, sRes, mRes] = await Promise.all([
      apiJson<{ grants?: GrantItem[] }>('/api/tenant/agent/grants'),
      apiJson<{ sessions?: SessionSummary[] }>('/api/tenant/agent/sessions'),
      apiJson<{ modules?: ModuleItem[] }>('/api/tenant/modules'),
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
      setTreeEntries(Array.isArray(treeRes.data.entries) ? (treeRes.data.entries as TreeEntry[]) : []);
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
    if (selectedSessionId) {
      void loadSelectedSession(selectedSessionId);
    }
  }, [selectedSessionId, loadSelectedSession]);

  const currentGrant = useMemo(() => {
    const gid = sessionDetail?.grant_id || newSessionGrant;
    return grants.find((g) => g.grant_id === gid) ?? activeGrants[0] ?? null;
  }, [grants, activeGrants, sessionDetail?.grant_id, newSessionGrant]);

  useEffect(() => {
    if (currentGrant && currentGrant.allowed_models.length > 0 && !currentGrant.allowed_models.includes(selectedModel)) {
      setSelectedModel(currentGrant.allowed_models[0]);
    }
  }, [currentGrant, selectedModel]);

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setBannerInfo(null);
    const sid = newSessionId.trim() || `sess-${Date.now().toString(36)}`;
    if (!newSessionGrant) {
      setBannerError('Issue or select an active BP03 grant first (see Control Plane -> Tenant Grants).');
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
    setBannerInfo(`Created session ${sid}`);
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
    setBannerInfo(`Session ${sid} cryptographically erased (BP03R2 tombstone written).`);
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
    setBannerInfo(`Active branch switched to ${entryId ?? 'root'}.`);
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

  const handleSendTurn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSessionId || !prompt.trim() || streaming) return;
    setBannerError(null);
    setBannerInfo(null);
    setStreaming(true);
    setStreamingText('');
    setActiveRunId(null);

    const runId = `run_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
    setActiveRunId(runId);
    const ac = new AbortController();
    abortRef.current = ac;

    const toolDefs = enabledTools.map((name) => ({
      name,
      description: `Governed B08 module ${name}`,
      parameters: { type: 'object', additionalProperties: true },
    }));

    try {
      const res = await fetch(
        `/api/stream/agent/sessions/${encodeURIComponent(selectedSessionId)}/turns/stream`,
        {
          method: 'POST',
          credentials: 'same-origin',
          headers: {
            'Content-Type': 'application/json; charset=utf-8',
            'X-Studio-Csrf-Token': csrf,
          },
          body: JSON.stringify({
            model: selectedModel || currentGrant?.allowed_models[0] || 'gpt-4o-mini',
            message: prompt.trim(),
            work_order_id: `wo-${selectedSessionId}`,
            max_tokens: 256,
            run_id: runId,
            ...(toolDefs.length > 0 ? { tools: toolDefs, allowed_tools: enabledTools } : {}),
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
          const delta = typeof payload.delta === 'string' ? payload.delta : typeof payload.text === 'string' ? payload.text : '';
          if (delta) setStreamingText((prev) => prev + delta);
        } else if (ev.event === 'tool_call_start' || ev.json.event_type === 'tool_call_start') {
          const name = String(payload.tool_name ?? payload.name ?? 'tool');
          setToolCards((prev) => [
            { id: `${Date.now()}-${name}`, toolName: name, status: 'calling', payload },
            ...prev.slice(0, 11),
          ]);
        } else if (ev.event === 'tool_call_end' || ev.json.event_type === 'tool_call_end') {
          const name = String(payload.tool_name ?? payload.name ?? 'tool');
          setToolCards((prev) => [
            { id: `${Date.now()}-${name}`, toolName: name, status: 'done', payload: payload.output ?? payload },
            ...prev.slice(0, 11),
          ]);
        } else if (ev.event === 'error' || ev.json.event_type === 'error') {
          setBannerError(`Stream error: ${String(payload.error ?? 'unknown-stream-error')}`);
        } else if (ev.event === 'cancelled' || ev.json.event_type === 'cancelled') {
          setBannerInfo('Stream cooperatively cancelled.');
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
      await Promise.all([loadSidebar(), loadSelectedSession(selectedSessionId)]);
    }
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
    <div className="mx-auto grid max-w-[1600px] grid-cols-1 gap-4 p-4 lg:grid-cols-12">
      {/* Left Pane: Sessions */}
      <aside className="flex flex-col gap-3 rounded-xl border border-slate-800 bg-slate-900/85 p-3.5 lg:col-span-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Sessions</h2>
          <button
            type="button"
            onClick={() => void loadSidebar()}
            className="rounded-md border border-slate-800 p-1 text-slate-400 hover:text-white"
            title="Refresh sessions"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-500" />
          <input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter sessions..."
            className="w-full rounded-lg border border-slate-800 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-slate-200 focus:border-emerald-500 focus:outline-none"
          />
        </div>

        {canExecute && (
          <form onSubmit={handleCreateSession} className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
            <input
              value={newSessionId}
              onChange={(e) => setNewSessionId(e.target.value)}
              placeholder="New session ID (auto if blank)"
              className="w-full rounded border border-slate-800 bg-slate-900 px-2.5 py-1.5 font-mono text-xs text-white focus:border-emerald-500 focus:outline-none"
            />
            <div className="flex gap-1.5">
              <select
                value={newSessionGrant}
                onChange={(e) => setNewSessionGrant(e.target.value)}
                className="min-w-0 flex-1 rounded border border-slate-800 bg-slate-900 px-2 py-1.5 font-mono text-[11px] text-slate-200"
              >
                <option value="">Select Grant...</option>
                {activeGrants.map((g) => (
                  <option key={g.grant_id} value={g.grant_id}>
                    {g.grant_id} ({g.remaining_tokens ?? g.budget_token_limit} tok)
                  </option>
                ))}
              </select>
              <button
                type="submit"
                className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-emerald-500"
              >
                <Plus className="h-3.5 w-3.5" />
                New
              </button>
            </div>
          </form>
        )}

        <div className="max-h-[540px] flex-1 space-y-1.5 overflow-y-auto pr-0.5">
          {filteredSessions.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-800 p-4 text-center text-xs text-slate-500">
              No sessions yet. Create a session above to begin.
            </div>
          ) : (
            filteredSessions.map((s) => {
              const selected = s.session_id === selectedSessionId;
              const erased = s.status === 'erased' || Boolean(s.tombstone_digest);
              return (
                <div
                  key={s.session_id}
                  onClick={() => setSelectedSessionId(s.session_id)}
                  className={`cursor-pointer rounded-lg border p-2.5 transition ${
                    selected
                      ? 'border-emerald-500/60 bg-emerald-500/10'
                      : 'border-slate-800/80 bg-slate-950/60 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-mono text-xs font-semibold text-white">{s.session_id}</span>
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                        erased
                          ? 'bg-rose-500/15 text-rose-300'
                          : 'bg-emerald-500/15 text-emerald-300'
                      }`}
                    >
                      {erased ? 'erased' : `v${s.version ?? 1}`}
                    </span>
                  </div>
                  <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-slate-400">
                    <span className="truncate">grant={s.grant_id ?? '--'}</span>
                    {!erased && canExecute && (
                      <button
                        type="button"
                        onClick={(ev) => {
                          ev.stopPropagation();
                          void handleEraseSession(s.session_id);
                        }}
                        title="BP03R2 Cryptographic Session Erasure"
                        className="rounded p-1 text-slate-500 hover:bg-rose-500/15 hover:text-rose-300"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </aside>

      {/* Center Pane: Live SSE Chat */}
      <section className="flex min-h-[680px] flex-col rounded-xl border border-slate-800 bg-slate-900/85 p-4 lg:col-span-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <h1 className="text-sm font-semibold text-white">
              {selectedSessionId ? `Session: ${selectedSessionId}` : 'Agent Workspace'}
            </h1>
            <p className="font-mono text-[11px] text-slate-400">
              tenant={sessionInfo.session?.tenantId} · state={sessionInfo.tenantState} · Sig v2 SSE
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-200"
            >
              {(currentGrant?.allowed_models ?? ['gpt-4o-mini']).map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        </div>

        {bannerError && (
          <div className="mt-3 flex items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 font-mono text-xs text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{bannerError}</span>
          </div>
        )}
        {bannerInfo && (
          <div className="mt-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 font-mono text-xs text-emerald-200">
            {bannerInfo}
          </div>
        )}

        {/* Messages */}
        <div className="my-3 flex-1 space-y-3 overflow-y-auto rounded-lg border border-slate-800/80 bg-slate-950/70 p-3.5">
          {sessionDetail?.tombstone_digest ? (
            <div className="rounded-lg border border-rose-500/30 bg-rose-950/20 p-4 font-mono text-xs text-rose-200">
              <div className="font-semibold text-rose-300">BP03R2 Erasure Tombstone (Immutable)</div>
              <div className="mt-1 break-all text-slate-300">digest: {sessionDetail.tombstone_digest}</div>
              <div className="mt-1 text-slate-400">reason: {sessionDetail.deleted_reason ?? 'erased'}</div>
            </div>
          ) : (
            <>
              {(sessionDetail?.messages ?? []).map((m, idx) => (
                <div
                  key={idx}
                  className={`rounded-xl border px-3.5 py-2.5 text-sm leading-relaxed ${
                    m.role === 'user'
                      ? 'ml-8 border-sky-500/30 bg-sky-500/10 text-slate-100'
                      : m.role === 'assistant'
                        ? 'mr-8 border-emerald-500/30 bg-emerald-500/8 text-slate-100'
                        : 'border-amber-500/30 bg-amber-500/8 font-mono text-xs text-amber-100'
                  }`}
                >
                  <div className="mb-1 font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    {m.role}
                    {m.tool_name ? ` · ${m.tool_name}` : ''}
                  </div>
                  <div className="whitespace-pre-wrap break-words">{m.content}</div>
                </div>
              ))}
              {streaming && (
                <div className="mr-8 rounded-xl border border-emerald-400/50 bg-emerald-500/10 px-3.5 py-2.5 text-sm text-emerald-50">
                  <div className="mb-1 flex items-center gap-2 font-mono text-[10px] uppercase text-emerald-300">
                    <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
                    assistant · streaming (run={activeRunId})
                  </div>
                  <div className="whitespace-pre-wrap break-words">{streamingText || '...'}</div>
                </div>
              )}
              {(sessionDetail?.messages?.length ?? 0) === 0 && !streaming && (
                <div className="py-12 text-center text-xs text-slate-500">
                  {selectedSessionId
                    ? 'Send a prompt below to run a BP03/B08 governed streaming turn.'
                    : 'Select or create a session on the left to start.'}
                </div>
              )}
            </>
          )}
        </div>

        {/* Admitted B08 Tool Toggles */}
        {admittedModules.length > 0 && canExecute && (
          <div className="mb-2.5 flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1 font-mono text-[11px] text-slate-400">
              <Wrench className="h-3 w-3" /> B08 Tools:
            </span>
            {admittedModules.map((mod) => {
              const toolKey = mod.module_dir || mod.module_id;
              const checked = enabledTools.includes(toolKey);
              return (
                <label
                  key={toolKey}
                  className={`cursor-pointer rounded-md border px-2 py-0.5 font-mono text-[11px] transition ${
                    checked
                      ? 'border-emerald-500/50 bg-emerald-500/15 text-emerald-200'
                      : 'border-slate-800 bg-slate-950 text-slate-400 hover:border-slate-700'
                  }`}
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
                </label>
              );
            })}
          </div>
        )}

        {/* Composer */}
        <form onSubmit={handleSendTurn} className="flex gap-2">
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            disabled={!selectedSessionId || !canExecute || streaming || Boolean(sessionDetail?.tombstone_digest)}
            placeholder={
              !canExecute
                ? 'Read-only role (agent:turn:execute not granted)'
                : selectedSessionId
                  ? 'Ask Veronica (streams via Sig v2 SSE with BP03 budget reservation)...'
                  : 'Create or select a session first...'
            }
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-emerald-500 focus:outline-none disabled:opacity-50"
          />
          {streaming ? (
            <button
              type="button"
              onClick={() => void handleStopStream()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-rose-500"
            >
              <Square className="h-3.5 w-3.5" />
              Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={!selectedSessionId || !canExecute || !prompt.trim() || Boolean(sessionDetail?.tombstone_digest)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-40"
            >
              <Send className="h-3.5 w-3.5" />
              Send
            </button>
          )}
        </form>
      </section>

      {/* Right Pane: Branching Tree + Budget Meter + Tool Renderers */}
      <aside className="flex flex-col gap-4 lg:col-span-3">
        {/* Live BP03 Grant Budget Meter */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/85 p-3.5">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300">
              <Gauge className="h-3.5 w-3.5 text-emerald-400" />
              BP03 Budget Meter
            </h3>
            {currentGrant?.budget_frozen && (
              <span className="rounded bg-rose-500/20 px-1.5 py-0.5 font-mono text-[10px] text-rose-300">
                FROZEN
              </span>
            )}
          </div>
          {currentGrant ? (
            <div className="space-y-2">
              <div className="flex justify-between font-mono text-xs">
                <span className="text-slate-300">{currentGrant.grant_id}</span>
                <span className="text-emerald-300">{usedPct}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full transition-all ${
                    usedPct >= 90 ? 'bg-rose-500' : usedPct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
                  }`}
                  style={{ width: `${usedPct}%` }}
                />
              </div>
              <div className="flex justify-between font-mono text-[11px] text-slate-400">
                <span>used: {currentGrant.used_tokens ?? 0}</span>
                <span>limit: {currentGrant.budget_token_limit}</span>
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-500">No active BP03 grant found for this principal.</div>
          )}
        </div>

        {/* Branching Session Tree */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/85 p-3.5">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300">
              <GitBranch className="h-3.5 w-3.5 text-sky-400" />
              Branch Tree (v{treeVersion})
            </h3>
            {canExecute && selectedSessionId && treeEntries.length > 0 && (
              <button
                type="button"
                onClick={() => void handleSwitchBranch(null)}
                className="rounded border border-slate-700 px-1.5 py-0.5 font-mono text-[10px] text-slate-300 hover:border-sky-400"
              >
                Reset Root
              </button>
            )}
          </div>
          <div className="max-h-56 space-y-1.5 overflow-y-auto">
            {treeEntries.length === 0 ? (
              <div className="text-xs text-slate-500">No tree entries yet.</div>
            ) : (
              treeEntries.map((entry) => {
                const isActive = entry.entry_id === activeLeafId;
                return (
                  <div
                    key={entry.entry_id}
                    className={`rounded-lg border p-2 text-xs ${
                      isActive
                        ? 'border-sky-400/60 bg-sky-500/12'
                        : 'border-slate-800 bg-slate-950/70'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1 font-mono text-[10px]">
                      <span className="truncate text-slate-200">
                        {entry.role} · {entry.entry_id.slice(0, 12)}
                      </span>
                      {isActive ? (
                        <span className="rounded bg-sky-500/20 px-1 text-sky-300">ACTIVE LEAF</span>
                      ) : (
                        canExecute && (
                          <button
                            type="button"
                            onClick={() => void handleSwitchBranch(entry.entry_id)}
                            className="rounded border border-slate-700 px-1.5 py-0.5 text-slate-300 hover:border-sky-400 hover:text-sky-200"
                          >
                            Switch
                          </button>
                        )
                      )}
                    </div>
                    {entry.content && (
                      <div className="mt-1 truncate text-[11px] text-slate-400">{entry.content}</div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Plugin-Extensible Tool Result Inspector */}
        <div className="flex-1 rounded-xl border border-slate-800 bg-slate-900/85 p-3.5">
          <h3 className="mb-2 inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300">
            <Wrench className="h-3.5 w-3.5 text-amber-400" />
            Tool Inspector ({studioConfig.plugins.length} plugins)
          </h3>
          <div className="max-h-60 space-y-2 overflow-y-auto">
            {toolCards.length === 0 ? (
              <div className="text-xs text-slate-500">
                Tool call inputs and custom plugin renderers appear here during governed tool turns.
              </div>
            ) : (
              toolCards.map((card) => {
                const customRenderer = resolveToolResultRenderer(studioConfig, card.toolName, card.payload);
                return (
                  <div key={card.id}>
                    {customRenderer ? (
                      customRenderer.render({ toolName: card.toolName, payload: card.payload })
                    ) : (
                      <div className="rounded-lg border border-slate-800 bg-slate-950 p-2.5 font-mono text-[11px]">
                        <div className="mb-1 flex justify-between text-amber-300">
                          <span>{card.toolName}</span>
                          <span>{card.status}</span>
                        </div>
                        <pre className="max-h-28 overflow-auto text-[10px] text-slate-300">
                          {JSON.stringify(card.payload, null, 2)}
                        </pre>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </aside>
    </div>
  );
}
