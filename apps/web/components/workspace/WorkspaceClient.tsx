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
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  Sparkles,
  Blocks,
  MessageSquare,
  Box,
  X,
  Cpu,
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { BUILTIN_PLANNER_TOOL_NAMES, BUILTIN_SANDBOX_TOOL_NAMES } from '@/studio.policy';
import {
  buildSkillTurnPrompt,
  detectIntentSkills,
  matchSkillBySlashCommand,
  resolveLocalizedText,
  resolveToolResultRenderer,
  type WorkspaceSkill,
} from '@/plugins/registry';
import { extractFollowUpsFromContent } from '@/lib/workspace/followups';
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
import { Textarea } from '@/components/ui/textarea';
import {
  MarkdownMessage,
  extractArtifactsFromMessages,
  type WorkspaceArtifact,
} from './MarkdownMessage';
import { ArtifactsPanel } from './ArtifactsPanel';
import { BranchTreeGraph, type BranchTreeEntry } from './BranchTreeGraph';
import { PlanProgressCard, type SessionPlanState } from './PlanProgressCard';
import { SandboxPanel } from './SandboxPanel';
import { SkillHubSidebar, SkillLaunchpad } from './SkillHubPanel';
import {
  ExecutionTimelineBar,
  FollowUpBar,
  IntentDetectionBar,
  SkillIntakeBar,
  SlashCommandPalette,
} from './SkillComposerWidgets';

interface GrantItem {
  grant_id: string;
  principal_id: string;
  allowed_models: string[];
  budget_token_limit: number;
  max_tokens_per_call?: number;
  used_tokens?: number;
  reserved_tokens?: number;
  remaining_tokens?: number;
  revoked?: boolean;
  budget_frozen?: boolean;
}

interface SessionSummary {
  session_id: string;
  grant_id?: string;
  state?: string;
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

type LeftRailTab = 'sessions' | 'skills';
type ExecutionStage = 'idle' | 'routing' | 'tools' | 'streaming' | 'done';

interface WorkspaceClientProps {
  sessionInfo: SessionInfoResponse;
}

export function WorkspaceClient({ sessionInfo }: WorkspaceClientProps) {
  const { t, locale } = useI18n();
  const csrf = sessionInfo.csrfToken ?? '';
  const perms = useMemo(() => new Set(sessionInfo.tenantPermissions ?? []), [sessionInfo.tenantPermissions]);
  const platformPerms = useMemo(() => new Set(sessionInfo.platformPermissions ?? []), [sessionInfo.platformPermissions]);
  const canExecute = !sessionInfo.rbacEnabled || perms.has('agent:turn:execute');

  // Shell layout state (collapsible rails)
  const [leftRailOpen, setLeftRailOpen] = useState(true);
  const [rightCanvasOpen, setRightCanvasOpen] = useState(true);
  const [leftRailTab, setLeftRailTab] = useState<LeftRailTab>('sessions');

  // Core data state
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
  const [autonomousMode, setAutonomousMode] = useState(false);
  const sandboxAutoEnabledRef = useRef(false);
  const [approvalPolicy, setApprovalPolicy] = useState<'readonly' | 'policy' | 'always'>('policy');
  const [pendingHitl, setPendingHitl] = useState<PendingHitlRequest | null>(null);
  const [sessionPlan, setSessionPlan] = useState<SessionPlanState | null>(null);
  const [compactedMessages, setCompactedMessages] = useState(0);

  // Plugin Skill & Intake & Slash Command state
  const [activeSkillId, setActiveSkillId] = useState<string | null>(null);
  const [intakeAnswers, setIntakeAnswers] = useState<Record<string, string[]>>({});
  const [dismissedIntentForPrompt, setDismissedIntentForPrompt] = useState('');
  const [slashSelectedIdx, setSlashSelectedIdx] = useState(0);
  const preserveSkillForSessionRef = useRef<string | null>(null);

  // Right Canvas state
  const [inspectorTab, setInspectorTab] = useState<string>('artifacts');
  const [pinnedArtifacts, setPinnedArtifacts] = useState<WorkspaceArtifact[]>([]);
  const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(null);
  const prevArtifactCountRef = useRef(0);

  // Composer & Streaming state
  const [prompt, setPrompt] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [executionStage, setExecutionStage] = useState<ExecutionStage>('idle');
  const [lastRouteSummary, setLastRouteSummary] = useState<string | null>(null);
  const [turnToolCount, setTurnToolCount] = useState(0);
  const [toolCards, setToolCards] = useState<ToolEventCard[]>([]);
  const toolCardSeqRef = useRef(0);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerInfo, setBannerInfo] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const submittingRef = useRef(false);
  const composerRef = useRef<HTMLTextAreaElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const activeGrants = useMemo(() => grants.filter((g) => !g.revoked), [grants]);
  const admittedModules = useMemo(() => modules.filter((m) => m.state === 'active'), [modules]);
  const hitlToolSet = useMemo(
    () => new Set([...studioConfig.hitlApprovalTools, ...(sessionInfo.hitlApprovalTools ?? [])]),
    [sessionInfo.hitlApprovalTools],
  );

  const authorizedPluginPanels = useMemo(
    () =>
      studioConfig.workspacePanels.filter(
        (panel) => !sessionInfo.rbacEnabled || perms.has(panel.permission) || platformPerms.has(panel.permission),
      ),
    [sessionInfo.rbacEnabled, perms, platformPerms],
  );

  const activeSkill = useMemo<WorkspaceSkill | null>(
    () => (activeSkillId ? studioConfig.skills.find((s) => s.id === activeSkillId) ?? null : null),
    [activeSkillId],
  );

  const allArtifacts = useMemo(() => {
    const extracted = extractArtifactsFromMessages(sessionDetail?.messages ?? []);
    const seen = new Set(extracted.map((a) => a.content));
    const extras = pinnedArtifacts.filter((a) => !seen.has(a.content));
    return [...extracted, ...extras];
  }, [sessionDetail?.messages, pinnedArtifacts]);

  // Auto-open Artifacts tab whenever a new artifact arrives from an assistant reply
  useEffect(() => {
    if (allArtifacts.length > prevArtifactCountRef.current && allArtifacts.length > 0) {
      setSelectedArtifactId(allArtifacts[allArtifacts.length - 1].id);
      setInspectorTab('artifacts');
      setRightCanvasOpen(true);
    }
    prevArtifactCountRef.current = allArtifacts.length;
  }, [allArtifacts]);

  const loadSidebar = useCallback(async () => {
    const [gRes, sRes, mRes, cRes, sbRes] = await Promise.all([
      apiJson<{ grants?: GrantItem[] }>('/api/tenant/agent/grants'),
      apiJson<{ sessions?: SessionSummary[] }>('/api/tenant/agent/sessions'),
      apiJson<{ modules?: ModuleItem[] }>('/api/tenant/modules'),
      apiJson<{ task_tags?: string[] }>('/api/tenant/routing/catalog'),
      apiJson<{ sandbox?: { configured?: boolean; reachable?: boolean } }>('/api/tenant/sandbox/capabilities'),
    ]);
    if (
      !sandboxAutoEnabledRef.current &&
      sbRes.ok &&
      sbRes.data.sandbox?.configured &&
      sbRes.data.sandbox?.reachable
    ) {
      sandboxAutoEnabledRef.current = true;
      setAutonomousMode(true);
    }
    if (gRes.ok && Array.isArray(gRes.data.grants)) {
      setGrants(gRes.data.grants);
      const activeList = gRes.data.grants.filter((g) => !g.revoked);
      activeList.sort(
        (a, b) => (b.budget_token_limit - (b.used_tokens ?? 0)) - (a.budget_token_limit - (a.used_tokens ?? 0)),
      );
      const firstActive = activeList[0];
      if (firstActive) {
        setNewSessionGrant((prev) => prev || firstActive.grant_id);
        setSelectedModel((prev) => prev || firstActive.allowed_models[0] || '');
      }
    }
    if (sRes.ok && Array.isArray(sRes.data.sessions)) {
      setSessions(sRes.data.sessions);
      setSelectedSessionId((prev) => {
        if (prev && sRes.data.sessions?.some((s) => s.session_id === prev)) return prev;
        return (
          sRes.data.sessions?.find(
            (s) => s.state !== 'deleted' && s.status !== 'erased' && !s.tombstone_digest,
          )?.session_id ??
          sRes.data.sessions?.[0]?.session_id ??
          ''
        );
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
    const [detRes, treeRes, planRes] = await Promise.all([
      apiJson<Record<string, unknown>>(`/api/tenant/agent/sessions/${encodeURIComponent(sid)}`),
      apiJson<Record<string, unknown>>(`/api/tenant/agent/sessions/${encodeURIComponent(sid)}/tree`),
      apiJson<{ plan?: SessionPlanState | null }>(`/api/tenant/agent/sessions/${encodeURIComponent(sid)}/plan`),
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
    if (planRes.ok && planRes.data?.plan && Array.isArray(planRes.data.plan.steps)) {
      setSessionPlan(planRes.data.plan);
    } else {
      setSessionPlan(null);
    }
  }, []);

  useEffect(() => {
    void loadSidebar();
  }, [loadSidebar]);

  useEffect(() => {
    setPendingHitl(null);
    setPinnedArtifacts([]);
    setSelectedArtifactId(null);
    setExecutionStage('idle');
    setLastRouteSummary(null);
    setTurnToolCount(0);
    setSessionPlan(null);
    setCompactedMessages(0);
    if (selectedSessionId && preserveSkillForSessionRef.current === selectedSessionId) {
      preserveSkillForSessionRef.current = null;
    } else if (selectedSessionId) {
      setActiveSkillId(null);
      setIntakeAnswers({});
    }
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

  // Skill activation logic: wires routing hint + admitted recommended tools cleanly
  const activateSkill = useCallback(
    (skill: WorkspaceSkill) => {
      setActiveSkillId(skill.id);
      setIntakeAnswers({});
      if (skill.routingHint?.preferAutoRoute) {
        setSelectedModel(AUTO_ROUTE_MODEL);
      }
      if (skill.routingHint?.taskTag && catalogTaskTags.includes(skill.routingHint.taskTag)) {
        setSelectedTaskTag(skill.routingHint.taskTag);
      }
      if (skill.recommendedTools && skill.recommendedTools.length > 0) {
        const admittedKeys = new Set(admittedModules.map((m) => m.module_dir || m.module_id));
        const matchingTools = skill.recommendedTools.filter((tk) => admittedKeys.has(tk));
        if (matchingTools.length > 0) {
          setEnabledTools((prev) => Array.from(new Set([...prev, ...matchingTools])));
        }
      }
      setTimeout(() => composerRef.current?.focus(), 0);
    },
    [catalogTaskTags, admittedModules],
  );

  const clearSkill = useCallback(() => {
    setActiveSkillId(null);
    setIntakeAnswers({});
  }, []);

  const toggleIntakeAnswer = useCallback((questionId: string, optionValue: string, multiSelect?: boolean) => {
    setIntakeAnswers((prev) => {
      const current = prev[questionId] ?? [];
      if (multiSelect) {
        const next = current.includes(optionValue)
          ? current.filter((v) => v !== optionValue)
          : [...current, optionValue];
        return { ...prev, [questionId]: next };
      }
      const next = current.includes(optionValue) ? [] : [optionValue];
      return { ...prev, [questionId]: next };
    });
  }, []);

  // Slash command palette candidates when prompt starts with `/` and has no whitespace yet
  const slashQuery = useMemo(() => {
    const trimmed = prompt.trimStart();
    if (!trimmed.startsWith('/') || /\s/.test(trimmed)) return null;
    return trimmed.toLowerCase();
  }, [prompt]);

  const slashCandidates = useMemo(() => {
    if (slashQuery === null) return [];
    return studioConfig.skills.filter(
      (s) =>
        s.slashCommand.startsWith(slashQuery) ||
        resolveLocalizedText(s.name, locale).toLowerCase().includes(slashQuery.slice(1)),
    );
  }, [slashQuery, locale]);

  useEffect(() => {
    setSlashSelectedIdx(0);
  }, [slashQuery]);

  // Intent detection when no skill is active and prompt is not a slash command
  const detectedIntentSkills = useMemo(() => {
    if (activeSkill || slashQuery !== null) return [];
    const trimmed = prompt.trim();
    if (trimmed.length < 2 || dismissedIntentForPrompt === trimmed) return [];
    return detectIntentSkills(studioConfig, trimmed, 2);
  }, [activeSkill, slashQuery, prompt, dismissedIntentForPrompt]);

  const handleOpenArtifact = (artifact: WorkspaceArtifact) => {
    setPinnedArtifacts((prev) => [artifact, ...prev.filter((x) => x.content !== artifact.content)].slice(0, 12));
    setSelectedArtifactId(artifact.id);
    setInspectorTab('artifacts');
    setRightCanvasOpen(true);
  };

  const createSessionOnDemand = useCallback(
    async (customId?: string): Promise<string | null> => {
      const grantId = newSessionGrant || activeGrants[0]?.grant_id || '';
      if (!grantId) {
        setBannerError(t('workspace.errNoGrant'));
        return null;
      }
      const sid = (customId ?? '').trim() || `sess-${Date.now().toString(36)}`;
      const res = await apiJson('/api/tenant/agent/sessions', {
        method: 'POST',
        csrfToken: csrf,
        body: {
          session_id: sid,
          grant_id: grantId,
          system_prompt:
            'You are a versatile enterprise workspace agent governed by Veronica. When sandbox or planner tools (such as update_plan, sandbox_exec, sandbox_python, sandbox_list_files, sandbox_read_file, sandbox_write_file, sandbox_ensure_capability) are provided, proactively use them to plan, run code, inspect files, and verify results rather than refusing execution. Follow active plugin skill instructions and output structured fenced artifacts when requested.',
        },
      });
      if (!res.ok) {
        setBannerError(`Create session failed (${res.status}): ${res.error}`);
        return null;
      }
      setNewSessionId('');
      setBannerInfo(t('workspace.infoCreatedSession', { sessionId: sid }));
      preserveSkillForSessionRef.current = sid;
      await loadSidebar();
      setSelectedSessionId(sid);
      return sid;
    },
    [newSessionGrant, activeGrants, csrf, loadSidebar, t],
  );

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setBannerInfo(null);
    await createSessionOnDemand(newSessionId);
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
    if (sid === selectedSessionId) {
      await loadSelectedSession(sid);
    }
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

  const executeStreamingTurn = useCallback(
    async (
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
      setExecutionStage('routing');
      setLastRouteSummary(model === AUTO_ROUTE_MODEL ? `auto${taskTag ? `(${taskTag})` : ''}` : model);
      setTurnToolCount(0);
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

      const effectiveMaxTokens = Math.max(
        1,
        Math.min(1024, currentGrant?.max_tokens_per_call ?? 512),
      );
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
              max_tokens: effectiveMaxTokens,
              run_id: runId,
              ...(autonomousMode && approvalPolicy !== 'readonly'
                ? { enable_sandbox_tools: true, enable_planner: true, max_steps: 20 }
                : {}),
              ...(toolDefs.length > 0 && approvalPolicy !== 'readonly'
                ? {
                    tools: toolDefs,
                    allowed_tools: autonomousMode
                      ? [...toolsList, ...BUILTIN_SANDBOX_TOOL_NAMES, ...BUILTIN_PLANNER_TOOL_NAMES]
                      : toolsList,
                  }
                : {}),
            }),
            signal: ac.signal,
          },
        );

        if (!res.ok) {
          const errBody = await res.json().catch(() => ({ error: `http-${res.status}` }));
          setBannerError(`Turn rejected (${res.status}): ${errBody.error ?? 'unknown-error'}`);
          setExecutionStage('idle');
          return;
        }

        setPrompt('');
        await consumeSseStream(res, (ev) => {
          if (!ev.json) return;
          const payload = (ev.json.payload as Record<string, unknown> | undefined) ?? {};
          if (ev.event === 'text_delta' || ev.json.event_type === 'text_delta') {
            setExecutionStage('streaming');
            const delta =
              typeof payload.delta === 'string'
                ? payload.delta
                : typeof payload.text === 'string'
                  ? payload.text
                  : '';
            if (delta) setStreamingText((prev) => prev + delta);
          } else if (ev.event === 'tool_call_start' || ev.json.event_type === 'tool_call_start') {
            setExecutionStage('tools');
            setTurnToolCount((n) => n + 1);
            const name = String(payload.tool_name ?? payload.name ?? 'tool');
            const seq = ++toolCardSeqRef.current;
            setToolCards((prev) => [
              { id: `tc-${seq}-call-${name}`, toolName: name, status: 'calling', payload },
              ...prev.slice(0, 15),
            ]);
          } else if (
            ev.event === 'tool_call_end' ||
            ev.json.event_type === 'tool_call_end' ||
            ev.event === 'tool_result' ||
            ev.json.event_type === 'tool_result'
          ) {
            const name = String(payload.tool_name ?? payload.name ?? 'tool');
            const seq = ++toolCardSeqRef.current;
            setToolCards((prev) => [
              { id: `tc-${seq}-done-${name}`, toolName: name, status: 'done', payload: payload.output ?? payload },
              ...prev.slice(0, 15),
            ]);
          } else if (ev.event === 'plan_update' || ev.json.event_type === 'plan_update') {
            if (Array.isArray(payload.steps)) {
              setSessionPlan({
                goal: typeof payload.goal === 'string' ? payload.goal : undefined,
                steps: payload.steps as SessionPlanState['steps'],
                updated_at: typeof payload.updated_at === 'number' ? payload.updated_at : undefined,
              });
            }
          } else if (ev.event === 'context_compacted' || ev.json.event_type === 'context_compacted') {
            const count = typeof payload.compacted_messages === 'number' ? payload.compacted_messages : 0;
            if (count > 0) setCompactedMessages((prev) => prev + count);
          } else if (ev.event === 'loop_warning' || ev.json.event_type === 'loop_warning') {
            const guidance = typeof payload.guidance === 'string' ? payload.guidance : '';
            if (guidance) setBannerInfo(guidance);
          } else if (ev.event === 'loop_blocked' || ev.json.event_type === 'loop_blocked') {
            const guidance = typeof payload.guidance === 'string' ? payload.guidance : 'Repeated tool failure loop blocked.';
            setBannerError(guidance);
            setExecutionStage('idle');
          } else if (ev.event === 'agent_end' || ev.json.event_type === 'agent_end') {
            setExecutionStage('done');
            const mr = payload.model_resolution as Record<string, unknown> | undefined;
            if (mr && typeof mr === 'object') {
              const ruleName = String(mr.matched_rule_id ?? mr.model_role ?? 'auto');
              const roleName = String(mr.model_role ?? '');
              const execModel = String(mr.executed_model_id ?? mr.model_id ?? '');
              const execProv = String(mr.executed_provider_id ?? mr.provider_id ?? '');
              const failoverUsed = mr.failover_used === true;
              if (execModel) {
                setLastRouteSummary(`${execModel}${execProv ? ` @ ${execProv}` : ''}`);
              }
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
            setExecutionStage('idle');
          } else if (ev.event === 'cancelled' || ev.json.event_type === 'cancelled') {
            setBannerInfo(t('workspace.infoCancelled'));
            setExecutionStage('idle');
          }
        });
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setBannerError(err instanceof Error ? err.message : 'Streaming failed');
          setExecutionStage('idle');
        }
      } finally {
        abortRef.current = null;
        setStreaming(false);
        setStreamingText('');
        setActiveRunId(null);
        await Promise.all([loadSidebar(), loadSelectedSession(targetSessionId)]);
        setTimeout(() => messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }), 60);
      }
    },
    [approvalPolicy, autonomousMode, csrf, currentGrant?.max_tokens_per_call, loadSelectedSession, loadSidebar, streaming, t],
  );

  const dispatchTurn = useCallback(
    async (rawText: string, overrideSkill?: WorkspaceSkill | null) => {
      const trimmed = rawText.trim();
      if (!trimmed || streaming || submittingRef.current || pendingHitl || !canExecute) return;
      submittingRef.current = true;
      try {
        // Resolve slash command inline if user typed `/brief ...` directly
        let resolvedSkill = overrideSkill !== undefined ? overrideSkill : activeSkill;
        let effectiveIntake = intakeAnswers;
        let userBody = trimmed;
        const slashMatch = matchSkillBySlashCommand(studioConfig, trimmed);
        if (slashMatch) {
          if (slashMatch.skill.id !== activeSkill?.id) {
            effectiveIntake = {};
          }
          resolvedSkill = slashMatch.skill;
          activateSkill(slashMatch.skill);
          userBody =
            slashMatch.remainder || resolveLocalizedText(slashMatch.skill.starterPrompts?.[0], locale) || trimmed;
        }

        // Ensure an active non-erased session exists (auto-create seamlessly if needed)
        let targetSessionId = selectedSessionId;
        if (!targetSessionId || sessionDetail?.tombstone_digest) {
          const created = await createSessionOnDemand();
          if (!created) return;
          targetSessionId = created;
        }

        const finalPrompt = resolvedSkill
          ? buildSkillTurnPrompt(resolvedSkill, userBody, effectiveIntake, locale)
          : userBody;

        const model =
          (resolvedSkill?.routingHint?.preferAutoRoute ? AUTO_ROUTE_MODEL : selectedModel) ||
          currentGrant?.allowed_models[0] ||
          'gpt-4o-mini';
        const taskTag =
          (resolvedSkill?.routingHint?.taskTag && catalogTaskTags.includes(resolvedSkill.routingHint.taskTag)
            ? resolvedSkill.routingHint.taskTag
            : selectedTaskTag) || '';

        const effectiveTools = approvalPolicy === 'readonly' ? [] : enabledTools;
        const effectiveAutonomous = approvalPolicy !== 'readonly' && autonomousMode;
        const candidateTools = [
          ...effectiveTools,
          ...(effectiveAutonomous ? [...BUILTIN_SANDBOX_TOOL_NAMES, ...BUILTIN_PLANNER_TOOL_NAMES] : []),
        ];
        const gatedTools =
          approvalPolicy === 'always'
            ? candidateTools
            : candidateTools.filter((toolName) => hitlToolSet.has(toolName));

        if (gatedTools.length > 0) {
          setPendingHitl({
            sessionId: targetSessionId,
            prompt: finalPrompt,
            model,
            taskTag,
            tools: [...effectiveTools],
            gatedTools,
            grantId: currentGrant?.grant_id ?? '--',
          });
          return;
        }

        await executeStreamingTurn(targetSessionId, finalPrompt, model, effectiveTools, false, taskTag);
      } finally {
        submittingRef.current = false;
      }
    },
    [
      streaming,
      pendingHitl,
      canExecute,
      activeSkill,
      activateSkill,
      locale,
      selectedSessionId,
      sessionDetail?.tombstone_digest,
      createSessionOnDemand,
      intakeAnswers,
      selectedModel,
      currentGrant?.allowed_models,
      currentGrant?.grant_id,
      catalogTaskTags,
      selectedTaskTag,
      approvalPolicy,
      autonomousMode,
      enabledTools,
      hitlToolSet,
      executeStreamingTurn,
    ],
  );

  const handleSendTurn = async (e: React.FormEvent) => {
    e.preventDefault();
    await dispatchTurn(prompt);
  };

  const handleRunStarterPrompt = (skill: WorkspaceSkill, starterPrompt: string) => {
    activateSkill(skill);
    setPrompt(starterPrompt);
    composerRef.current?.focus();
  };

  const handleSelectFollowUp = (followUpText: string) => {
    if (streaming || !canExecute) return;
    void dispatchTurn(followUpText);
  };

  const handleComposerKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (slashCandidates.length > 0) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSlashSelectedIdx((i) => (i + 1) % slashCandidates.length);
        return;
      }
      if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSlashSelectedIdx((i) => (i - 1 + slashCandidates.length) % slashCandidates.length);
        return;
      }
      if (e.key === 'Tab' || (e.key === 'Enter' && !e.shiftKey)) {
        e.preventDefault();
        const picked = slashCandidates[slashSelectedIdx] ?? slashCandidates[0];
        if (picked) {
          activateSkill(picked);
          setPrompt('');
        }
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        setPrompt('');
        return;
      }
    }

    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void dispatchTurn(prompt);
    }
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
        id: `hitl-ok-${++toolCardSeqRef.current}`,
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
        id: `hitl-no-${++toolCardSeqRef.current}`,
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

  const messages = sessionDetail?.messages ?? [];
  const lastAssistantIdx = useMemo(() => {
    for (let i = messages.length - 1; i >= 0; i -= 1) {
      if (messages[i].role === 'assistant') return i;
    }
    return -1;
  }, [messages]);

  const canSendNow =
    canExecute &&
    !streaming &&
    Boolean(prompt.trim()) &&
    (Boolean(selectedSessionId && !sessionDetail?.tombstone_digest) || activeGrants.length > 0);

  return (
    <div className="mx-auto flex w-full max-w-[1760px] flex-1 flex-col lg:h-full lg:min-h-0 lg:flex-row lg:overflow-hidden">
      {/* Collapsible Left Rail: Sessions + Plugin Skills Hub */}
      {leftRailOpen && (
        <aside className="flex w-full shrink-0 flex-col gap-2.5 border-b bg-sidebar p-3 lg:h-full lg:min-h-0 lg:w-[256px] lg:overflow-hidden lg:border-r lg:border-b-0 xl:w-[276px]">
          <div className="flex items-center justify-between gap-2">
            <div className="grid flex-1 grid-cols-2 rounded-lg border bg-muted/60 p-0.5">
              <button
                type="button"
                onClick={() => setLeftRailTab('sessions')}
                className={cn(
                  'inline-flex items-center justify-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors',
                  leftRailTab === 'sessions'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <MessageSquare className="size-3" />
                {t('workspace.sessions')}
              </button>
              <button
                type="button"
                onClick={() => setLeftRailTab('skills')}
                className={cn(
                  'inline-flex items-center justify-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors',
                  leftRailTab === 'skills'
                    ? 'bg-background text-foreground shadow-2xs'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <Blocks className="size-3" />
                {t('workspace.skillsHubTab', { count: studioConfig.skills.length })}
              </button>
            </div>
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

          {leftRailTab === 'sessions' ? (
            <>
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
                <form onSubmit={handleCreateSession} className="space-y-2 rounded-lg border bg-card p-2.5 shadow-2xs">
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
                      {activeGrants.map((g) => {
                        const rem = g.remaining_tokens ?? g.budget_token_limit;
                        const compactRem = rem >= 1000 ? `${Math.round(rem / 1000)}k` : String(rem);
                        return (
                          <option key={g.grant_id} value={g.grant_id}>
                            {g.grant_id} ({compactRem})
                          </option>
                        );
                      })}
                    </NativeSelect>
                    <Button type="submit" size="sm" className="h-8 px-2.5">
                      <Plus className="size-3.5" />
                      {t('workspace.newButton')}
                    </Button>
                  </div>
                </form>
              )}

              <Separator />

              <div className="min-h-0 flex-1 space-y-1.5 overflow-y-auto pr-0.5">
                {filteredSessions.length === 0 ? (
                  <div className="rounded-lg border border-dashed p-5 text-center text-xs text-muted-foreground">
                    {t('workspace.noSessions')}
                  </div>
                ) : (
                  filteredSessions.map((s) => {
                    const selected = s.session_id === selectedSessionId;
                    const erased = s.state === 'deleted' || s.status === 'erased' || Boolean(s.tombstone_digest);
                    return (
                      <div
                        key={s.session_id}
                        onClick={() => setSelectedSessionId(s.session_id)}
                        className={cn(
                          'group cursor-pointer rounded-lg border px-3 py-2 transition-colors',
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
            </>
          ) : (
            <div className="min-h-0 flex-1 overflow-y-auto pr-0.5">
              <SkillHubSidebar
                skills={studioConfig.skills}
                activeSkillId={activeSkillId}
                locale={locale}
                onSelectSkill={activateSkill}
                onClearSkill={clearSkill}
              />
            </div>
          )}
        </aside>
      )}

      {/* Center Pane: Extensible Editorial Workspace Surface */}
      <section className="flex min-w-0 flex-1 flex-col bg-background lg:h-full lg:min-h-0 lg:overflow-hidden">
        {/* Top Workspace Bar */}
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b px-4 py-2 lg:px-5">
          <div className="flex min-w-0 items-center gap-2">
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              onClick={() => setLeftRailOpen((v) => !v)}
              title={t('workspace.toggleLeftRail')}
              aria-label={t('workspace.toggleLeftRail')}
            >
              {leftRailOpen ? <PanelLeftClose className="size-4" /> : <PanelLeftOpen className="size-4" />}
            </Button>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="truncate text-sm font-semibold tracking-tight">
                  {selectedSessionId ? selectedSessionId : t('workspace.titleFallback')}
                </h1>
                {activeSkill && (
                  <Badge variant="default" className="gap-1 font-mono text-[10px]">
                    <Sparkles className="size-2.5" />
                    {resolveLocalizedText(activeSkill.name, locale)} ({activeSkill.slashCommand})
                  </Badge>
                )}
              </div>
              <p className="mt-0.5 truncate font-mono text-[11px] text-muted-foreground">
                tenant={sessionInfo.session?.tenantId} · state={sessionInfo.tenantState} · Sig v2 SSE
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <NativeSelect
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="h-8 w-auto min-w-[175px] font-mono text-xs"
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
                className="h-8 w-auto min-w-[140px] font-mono text-xs"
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
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              onClick={() => setRightCanvasOpen((v) => !v)}
              title={t('workspace.toggleRightCanvas')}
              aria-label={t('workspace.toggleRightCanvas')}
            >
              {rightCanvasOpen ? <PanelRightClose className="size-4" /> : <PanelRightOpen className="size-4" />}
            </Button>
          </div>

          {routePreview && (
            <div className="flex w-full flex-wrap items-center gap-1.5 pt-0.5 text-[11px]">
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

        {/* Live Turn Execution Timeline & Autonomous Plan Progress */}
        <ExecutionTimelineBar
          stage={executionStage}
          routeSummary={lastRouteSummary}
          toolCallCount={turnToolCount}
        />
        <PlanProgressCard plan={sessionPlan} compactedMessages={compactedMessages} />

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

        {/* Messages Stream / Plugin Skill Launchpad */}
        <div className="@container min-h-0 flex-1 overflow-y-auto px-4 py-3 lg:px-5">
          <div className="mx-auto max-w-3xl space-y-4">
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
                {messages.map((m, idx) => {
                  const isAssistant = m.role === 'assistant';
                  const parsedAssistant = isAssistant
                    ? extractFollowUpsFromContent(m.content)
                    : { cleanedContent: m.content, followUps: [] };
                  const showFollowUps = isAssistant && idx === lastAssistantIdx && !streaming;

                  return (
                    <div key={idx} className="space-y-2">
                      <div className={cn('flex gap-3', m.role === 'user' ? 'justify-end' : 'justify-start')}>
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
                              : isAssistant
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
                          {isAssistant ? (
                            parsedAssistant.cleanedContent || parsedAssistant.followUps.length === 0 ? (
                              <MarkdownMessage
                                content={parsedAssistant.cleanedContent || m.content}
                                onOpenArtifact={handleOpenArtifact}
                              />
                            ) : null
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

                      {showFollowUps && (
                        <FollowUpBar
                          parsedFollowUps={parsedAssistant.followUps}
                          activeSkill={activeSkill}
                          locale={locale}
                          disabled={!canExecute || streaming}
                          onSelectFollowUp={handleSelectFollowUp}
                        />
                      )}
                    </div>
                  );
                })}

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

                {messages.length === 0 && !streaming && (
                  <SkillLaunchpad
                    skills={studioConfig.skills}
                    pluginCount={studioConfig.plugins.length}
                    activeSkillId={activeSkillId}
                    hasSession={Boolean(selectedSessionId)}
                    canExecute={canExecute}
                    locale={locale}
                    onSelectSkill={activateSkill}
                    onRunStarterPrompt={handleRunStarterPrompt}
                  />
                )}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>
        </div>

        {/* Bottom Rich Composer with Skill Intake, Intent Detection & Slash Command Palette */}
        <div className="shrink-0 border-t bg-muted/20 px-4 py-2.5 lg:px-5">
          <div className="mx-auto max-w-3xl space-y-2">
            {detectedIntentSkills.length > 0 && (
              <IntentDetectionBar
                skills={detectedIntentSkills}
                locale={locale}
                onActivateSkill={activateSkill}
                onDismiss={() => setDismissedIntentForPrompt(prompt.trim())}
              />
            )}

            {activeSkill && (
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge variant="default" className="gap-1 px-2 py-0.5 text-[11px]">
                      <Sparkles className="size-3" />
                      {resolveLocalizedText(activeSkill.name, locale)}
                      <span className="font-mono opacity-80">{activeSkill.slashCommand}</span>
                    </Badge>
                    {activeSkill.requiredSandboxCapabilities?.map((cap) => (
                      <Badge key={cap} variant="outline" className="gap-1 font-mono text-[10px]">
                        <Box className="size-2.5" />
                        sandbox:{cap}
                      </Badge>
                    ))}
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="xs"
                    className="h-6 gap-1 px-1.5 text-[11px] text-muted-foreground"
                    onClick={clearSkill}
                  >
                    <X className="size-3" />
                    {t('workspace.clearSkill')}
                  </Button>
                </div>

                <SkillIntakeBar
                  skill={activeSkill}
                  answers={intakeAnswers}
                  locale={locale}
                  onToggleAnswer={toggleIntakeAnswer}
                  onClearAnswers={() => setIntakeAnswers({})}
                />
              </div>
            )}

            {canExecute && (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <button
                    type="button"
                    role="switch"
                    aria-checked={autonomousMode && approvalPolicy !== 'readonly'}
                    disabled={approvalPolicy === 'readonly'}
                    onClick={() => setAutonomousMode((v) => !v)}
                    className={cn(
                      'inline-flex cursor-pointer items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50',
                      autonomousMode && approvalPolicy !== 'readonly'
                        ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                        : 'border-border bg-background text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                    )}
                    title={t('workspace.autonomousModeHint')}
                  >
                    <span
                      className={cn(
                        'relative inline-flex h-3.5 w-6 shrink-0 items-center rounded-full transition-colors',
                        autonomousMode && approvalPolicy !== 'readonly' ? 'bg-emerald-500' : 'bg-muted-foreground/30',
                      )}
                    >
                      <span
                        className={cn(
                          'inline-block size-2.5 rounded-full bg-white shadow-xs transition-transform',
                          autonomousMode && approvalPolicy !== 'readonly' ? 'translate-x-3' : 'translate-x-0.5',
                        )}
                      />
                    </span>
                    <Cpu className="size-3" />
                    {t('workspace.autonomousModeLabel')}
                  </button>
                  {admittedModules.length > 0 && approvalPolicy !== 'readonly' && (
                    <span className="inline-flex items-center gap-1 pl-1 text-[11px] font-medium text-muted-foreground">
                      <Wrench className="size-3" /> {t('workspace.b08Tools')}
                    </span>
                  )}
                  {approvalPolicy !== 'readonly' &&
                    admittedModules.map((mod) => {
                      const toolKey = mod.module_dir || mod.module_id;
                      const checked = enabledTools.includes(toolKey);
                      const isHitlGated = approvalPolicy === 'always' || hitlToolSet.has(toolKey);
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
                                checked
                                  ? 'bg-primary-foreground/20 text-primary-foreground'
                                  : 'bg-amber-500/15 text-amber-700 dark:text-amber-300',
                              )}
                            >
                              HITL
                            </span>
                          )}
                        </label>
                      );
                    })}
                </div>
                <div
                  role="radiogroup"
                  aria-label={t('workspace.approvalPolicyLabel')}
                  className="inline-flex items-center rounded-full border bg-muted/50 p-0.5 text-[11px]"
                >
                  {(
                    [
                      {
                        id: 'readonly',
                        label: t('workspace.approvalPolicy.readonly'),
                        hint: t('workspace.approvalPolicy.readonlyHint'),
                      },
                      {
                        id: 'policy',
                        label: t('workspace.approvalPolicy.policy'),
                        hint: t('workspace.approvalPolicy.policyHint'),
                      },
                      {
                        id: 'always',
                        label: t('workspace.approvalPolicy.always'),
                        hint: t('workspace.approvalPolicy.alwaysHint'),
                      },
                    ] as const
                  ).map((opt) => {
                    const active = approvalPolicy === opt.id;
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        title={opt.hint}
                        onClick={() => setApprovalPolicy(opt.id)}
                        className={cn(
                          'cursor-pointer rounded-full px-2.5 py-0.5 font-medium transition-colors',
                          active
                            ? opt.id === 'always'
                              ? 'bg-amber-500/20 text-amber-700 shadow-2xs dark:text-amber-300'
                              : 'bg-background text-foreground shadow-2xs'
                            : 'text-muted-foreground hover:text-foreground',
                        )}
                      >
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            <form onSubmit={handleSendTurn} className="relative">
              <SlashCommandPalette
                skills={slashCandidates}
                selectedIndex={slashSelectedIdx}
                locale={locale}
                onSelectSkill={(skill) => {
                  activateSkill(skill);
                  setPrompt('');
                }}
              />
              <div className="flex items-end gap-2 rounded-xl border bg-background p-2 shadow-xs focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/30">
                <Textarea
                  ref={composerRef}
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  onKeyDown={handleComposerKeyDown}
                  disabled={!canExecute || streaming || Boolean(sessionDetail?.tombstone_digest)}
                  rows={1}
                  placeholder={
                    !canExecute
                      ? t('workspace.placeholderReadOnly')
                      : activeSkill
                        ? t('workspace.placeholderSkillActive', {
                            skill: resolveLocalizedText(activeSkill.name, locale),
                          })
                        : t('workspace.placeholderSlash')
                  }
                  className="max-h-36 min-h-[38px] flex-1 resize-none border-0 bg-transparent px-2 py-1.5 text-sm shadow-none focus-visible:ring-0"
                />
                {streaming ? (
                  <Button type="button" variant="destructive" className="h-9 shrink-0" onClick={() => void handleStopStream()}>
                    <Square className="size-3.5" />
                    {t('workspace.stop')}
                  </Button>
                ) : (
                  <Button type="submit" className="h-9 shrink-0" disabled={!canSendNow}>
                    <Send className="size-3.5" />
                    {t('workspace.send')}
                  </Button>
                )}
              </div>
            </form>
          </div>
        </div>
      </section>

      {/* Collapsible Right Workspace Canvas: Budget + Artifacts / Tools / Branch Tree / Plugin Panels */}
      {rightCanvasOpen && (
        <aside className="flex w-full shrink-0 flex-col gap-2.5 border-t bg-sidebar p-3 lg:h-full lg:min-h-0 lg:w-[332px] lg:overflow-hidden lg:border-t-0 lg:border-l xl:w-[384px]">
          <Card className="shrink-0">
            <CardHeader className="px-3 pt-2.5 pb-1.5">
              <div className="flex items-center justify-between">
                <CardTitle className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                  <Gauge className="size-3.5 text-foreground" />
                  {t('workspace.budgetMeter')}
                </CardTitle>
                {currentGrant?.budget_frozen && <Badge variant="destructive">{t('common.frozen')}</Badge>}
              </div>
            </CardHeader>
            <CardContent className="space-y-1.5 px-3 pb-2.5">
              {currentGrant ? (
                <>
                  <div className="flex items-baseline justify-between font-mono text-[11px]">
                    <span className="truncate font-medium text-foreground">{currentGrant.grant_id}</span>
                    <span className="text-muted-foreground">{usedPct}%</span>
                  </div>
                  <Progress
                    value={usedPct}
                    indicatorClassName={
                      usedPct >= 90 ? 'bg-destructive' : usedPct >= 70 ? 'bg-amber-500' : 'bg-emerald-600'
                    }
                  />
                  <div className="flex justify-between font-mono text-[10px] text-muted-foreground">
                    <span>{t('workspace.budgetUsed', { used: currentGrant.used_tokens ?? 0 })}</span>
                    <span>{t('workspace.budgetLimit', { limit: currentGrant.budget_token_limit })}</span>
                  </div>
                </>
              ) : (
                <div className="text-xs text-muted-foreground">{t('workspace.noGrant')}</div>
              )}
            </CardContent>
          </Card>

          <Card className="flex min-h-0 flex-1 flex-col overflow-hidden">
            <CardContent className="flex min-h-0 flex-1 flex-col overflow-hidden p-3">
              <Tabs value={inspectorTab} onValueChange={setInspectorTab} className="flex min-h-0 flex-1 flex-col overflow-hidden">
                <TabsList
                  className={cn(
                    'w-full shrink-0 gap-0.5',
                    authorizedPluginPanels.length === 0 ? 'grid grid-cols-4' : 'flex flex-wrap',
                  )}
                >
                  <TabsTrigger value="artifacts" className="min-w-0 px-1.5 text-[11px]">
                    <FileCode2 className="size-3 shrink-0" />
                    <span className="truncate">{t('workspace.tab.artifacts', { count: allArtifacts.length })}</span>
                  </TabsTrigger>
                  <TabsTrigger value="sandbox" className="min-w-0 px-1.5 text-[11px]">
                    <Box className="size-3 shrink-0" />
                    <span className="truncate">{t('workspace.tab.sandbox')}</span>
                  </TabsTrigger>
                  <TabsTrigger value="tools" className="min-w-0 px-1.5 text-[11px]">
                    <Wrench className="size-3 shrink-0" />
                    <span className="truncate">{t('workspace.tab.tools', { count: toolCards.length })}</span>
                  </TabsTrigger>
                  <TabsTrigger value="tree" className="min-w-0 px-1.5 text-[11px]">
                    <GitBranch className="size-3 shrink-0" />
                    <span className="truncate">{t('workspace.tab.tree')}</span>
                  </TabsTrigger>
                  {authorizedPluginPanels.map((panel) => (
                    <TabsTrigger key={panel.id} value={`panel:${panel.id}`} className="min-w-0 flex-1 px-1.5 text-[11px]">
                      <span className="truncate">{resolveLocalizedText(panel.label, locale)}</span>
                    </TabsTrigger>
                  ))}
                </TabsList>

                <TabsContent value="artifacts" className="mt-2.5 min-h-0 flex-1 overflow-y-auto pr-0.5">
                  <ArtifactsPanel
                    artifacts={allArtifacts}
                    selectedId={selectedArtifactId}
                    onSelect={setSelectedArtifactId}
                  />
                </TabsContent>

                <TabsContent value="sandbox" className="mt-2.5 min-h-0 flex-1 overflow-y-auto pr-0.5">
                  <SandboxPanel
                    key={selectedSessionId ?? 'no-session'}
                    sessionId={selectedSessionId}
                    csrfToken={csrf}
                    canExecute={canExecute}
                    isErased={Boolean(sessionDetail?.tombstone_digest)}
                    activeSkill={activeSkill}
                  />
                </TabsContent>

                <TabsContent value="tools" className="mt-2.5 min-h-0 flex-1 overflow-y-auto pr-0.5">
                  <div className="space-y-2">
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

                <TabsContent value="tree" className="mt-2.5 min-h-0 flex-1 space-y-2.5 overflow-y-auto pr-0.5">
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

                {authorizedPluginPanels.map((panel) => (
                  <TabsContent key={panel.id} value={`panel:${panel.id}`} className="mt-2.5 min-h-0 flex-1 overflow-y-auto pr-0.5">
                    {panel.render({
                      sessionId: selectedSessionId,
                      activeSkill,
                      locale,
                    })}
                  </TabsContent>
                ))}
              </Tabs>
            </CardContent>
          </Card>
        </aside>
      )}

      {/* Radix Dialog for HITL Tool Approval Gate */}
      <Dialog open={pendingHitl !== null} onOpenChange={(open) => !open && rejectHitl()}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShieldCheck className="size-5 text-amber-600" />
              {t('workspace.hitlTitle')}
            </DialogTitle>
            <DialogDescription>{t('workspace.hitlDesc')}</DialogDescription>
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
              <div className="max-h-48 overflow-y-auto rounded-lg border bg-muted/50 p-3 font-mono text-xs text-foreground whitespace-pre-wrap">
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
