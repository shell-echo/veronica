'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  Play,
  Pause,
  RefreshCw,
  Terminal,
  Trash2,
  ExternalLink,
  ShieldAlert,
  CheckCircle2,
  Plug,
  Ban,
  AlertCircle,
  Monitor,
  FolderOpen,
  FileText,
  Folder,
  Upload,
  Download,
  ArrowUp,
  Eye,
  Hand,
  X,
  History,
  Video,
  Search,
  ShieldCheck,
} from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { HITL_APPROVED_HEADER } from '@/studio.policy';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import type { WorkspaceSkill } from '@/plugins/registry';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  ComputerLiveViewer,
  type FrameSnapshotInfo,
  type LiveConnectionGrant,
} from '@/components/workspace/ComputerLiveViewer';

interface SandboxHealth {
  provider?: string;
  configured?: boolean;
  reachable?: boolean;
  capability_count?: number;
  hint?: string;
  error?: string;
}

interface ObservationFeatures {
  frame_capture?: boolean;
  terminal_stream?: boolean;
  webrtc?: boolean;
  human_control?: boolean;
  recording?: boolean;
}

interface SandboxCapability {
  id: string;
  description?: string;
  category?: string;
  web_accessible?: boolean;
  observation_features?: ObservationFeatures;
}

interface SandboxSlot {
  capability: string;
  slot_id: string;
  state: string;
  web_accessible?: boolean;
  access_mode?: string;
  slot_generation?: number;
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

interface ActiveControlLease {
  lease_id: string;
  slot: string;
  control_fence?: number;
  expires_at?: number;
}

interface ComputerTimelineEvent {
  event_id: string;
  seq: number;
  kind: string;
  actor: string;
  summary: string;
  payload: Record<string, unknown>;
  asset_id?: string | null;
  created_at: number;
}

interface SandboxExecOutput {
  command: string;
  capability: string;
  exitCode: number;
  stdout: string;
  stderr: string;
}

interface SandboxFileEntry {
  name: string;
  path: string;
  is_dir: boolean;
  size: number;
}

interface SandboxFilePreview {
  path: string;
  size: number;
  truncated: boolean;
  is_text: boolean;
  content: string | null;
  content_base64: string;
}

export interface SandboxPanelProps {
  sessionId: string;
  csrfToken: string;
  canExecute: boolean;
  isErased: boolean;
  activeSkill: WorkspaceSkill | null;
}

const DEFAULT_CAPABILITY_HINTS = ['coding', 'browser', 'desktop', 'vscode'];
const SANDBOX_ROOTS = [
  { id: 'workspace', path: '/mnt/user-data/workspace', label: '/workspace' },
  { id: 'uploads', path: '/mnt/user-data/uploads', label: '/uploads' },
  { id: 'outputs', path: '/mnt/user-data/outputs', label: '/outputs' },
];
const MAX_UPLOAD_BYTES = 44 * 1024;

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

/**
 * Only permit embedding inside `<iframe sandbox="allow-scripts allow-same-origin ...">`
 * when the gateway origin is strictly cross-origin from Veronica Studio so untrusted
 * sandbox content can never access parent Studio cookies/DOM.
 */
function isSafeEmbeddableGrantUrl(raw: string | undefined): string | null {
  const safe = isSafeExternalGrantUrl(raw);
  if (!safe) return null;
  try {
    const parsed = new URL(safe);
    if (typeof window === 'undefined' || parsed.origin === window.location.origin) {
      return null;
    }
    return safe;
  } catch {
    return null;
  }
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatEventTime(ts: number): string {
  if (!ts || !Number.isFinite(ts)) return '';
  try {
    return new Date(ts * 1000).toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch {
    return '';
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
  const [subTab, setSubTab] = useState<'computer' | 'replay' | 'files'>('computer');
  const [loading, setLoading] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [health, setHealth] = useState<SandboxHealth | null>(null);
  const [capabilities, setCapabilities] = useState<SandboxCapability[]>([]);
  const [obsBySlot, setObsBySlot] = useState<Record<string, ObservationFeatures>>({});
  const [attached, setAttached] = useState(false);
  const [workspaceId, setWorkspaceId] = useState<string>('');
  const [workspace, setWorkspace] = useState<SandboxWorkspace | null>(null);
  const [grants, setGrants] = useState<SandboxGrant[]>([]);
  const [embeddedGrantId, setEmbeddedGrantId] = useState<string | null>(null);
  const [grantAccessMode, setGrantAccessMode] = useState<'view' | 'control'>('view');
  const [execCmd, setExecCmd] = useState('');
  const [execOutput, setExecOutput] = useState<SandboxExecOutput | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Live Observation & Human Takeover state
  const [activeConnection, setActiveConnection] = useState<LiveConnectionGrant | null>(null);
  const [activeControlLease, setActiveControlLease] = useState<ActiveControlLease | null>(null);
  const [latestFrame, setLatestFrame] = useState<FrameSnapshotInfo | null>(null);
  const [autoRefreshFrame, setAutoRefreshFrame] = useState<boolean>(false);
  const [capturingFrame, setCapturingFrame] = useState<boolean>(false);

  // Read-Only Replay Scrubber state
  const [timelineEvents, setTimelineEvents] = useState<ComputerTimelineEvent[]>([]);
  const [timelineLoading, setTimelineLoading] = useState<boolean>(false);
  const [replayQuery, setReplayQuery] = useState<string>('');
  const [replayIndex, setReplayIndex] = useState<number>(0);
  const [replayPlaying, setReplayPlaying] = useState<boolean>(false);
  const [replaySpeed, setReplaySpeed] = useState<1 | 2>(1);

  // Sandbox file explorer state
  const [currentDir, setCurrentDir] = useState('/mnt/user-data/workspace');
  const [fileEntries, setFileEntries] = useState<SandboxFileEntry[]>([]);
  const [filesLoading, setFilesLoading] = useState(false);
  const [filePreview, setFilePreview] = useState<SandboxFilePreview | null>(null);
  const uploadInputRef = useRef<HTMLInputElement | null>(null);

  const loadSeqRef = useRef(0);
  const filesSeqRef = useRef(0);
  const timelineSeqRef = useRef(0);
  const frameEtagRef = useRef<string>('');
  const activeSessionRef = useRef<string | null>(sessionId);
  activeSessionRef.current = sessionId;

  useEffect(() => {
    activeSessionRef.current = sessionId;
    return () => {
      activeSessionRef.current = null;
    };
  }, [sessionId]);

  const loadSandboxState = useCallback(async () => {
    const reqSeq = ++loadSeqRef.current;
    setLoading(true);
    setErrorMsg(null);
    try {
      if (!sessionId || isErased) {
        const capRes = await apiJson<{ sandbox?: SandboxHealth; capabilities?: SandboxCapability[] }>(
          '/api/tenant/sandbox/capabilities',
        );
        if (reqSeq !== loadSeqRef.current) return;
        if (capRes.ok) {
          setHealth(capRes.data.sandbox ?? null);
          setCapabilities(Array.isArray(capRes.data.capabilities) ? capRes.data.capabilities : []);
        }
        setAttached(false);
        setWorkspace(null);
        setWorkspaceId('');
        setGrants([]);
        setEmbeddedGrantId(null);
        setActiveControlLease(null);
        setLatestFrame(null);
        setObsBySlot({});
        return;
      }

      const [compRes, sbRes] = await Promise.all([
        apiJson<{
          workspace_id?: string;
          attached?: boolean;
          workspace?: SandboxWorkspace | null;
          capabilities?: SandboxCapability[];
          observation_features_by_slot?: Record<string, ObservationFeatures>;
          computer?: {
            event_count?: number;
            latest_frame?: FrameSnapshotInfo | null;
            active_control_lease?: ActiveControlLease | null;
          };
          sandbox?: SandboxHealth;
        }>(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer`),
        apiJson<{ active_grant_ids?: string[] }>(
          `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox`,
        ),
      ]);

      if (reqSeq !== loadSeqRef.current) return;
      if (compRes.ok) {
        setWorkspaceId(compRes.data.workspace_id ?? '');
        setAttached(Boolean(compRes.data.attached));
        setWorkspace(compRes.data.workspace ?? null);
        if (Array.isArray(compRes.data.capabilities)) {
          setCapabilities(compRes.data.capabilities);
        }
        setObsBySlot(compRes.data.observation_features_by_slot ?? {});
        if (compRes.data.sandbox) {
          setHealth(compRes.data.sandbox);
        }
        setLatestFrame(compRes.data.computer?.latest_frame ?? null);
        setActiveControlLease(compRes.data.computer?.active_control_lease ?? null);
      } else if (compRes.status !== 404) {
        setErrorMsg(compRes.error ?? `http-${compRes.status}`);
      }

      if (sbRes.ok) {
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
      }
    } finally {
      if (reqSeq === loadSeqRef.current) {
        setLoading(false);
      }
    }
  }, [sessionId, isErased]);

  const loadTimeline = useCallback(
    async (queryOverride?: string) => {
      const targetSession = sessionId;
      const reqSeq = ++timelineSeqRef.current;
      if (!targetSession || isErased) {
        setTimelineEvents([]);
        setReplayIndex(0);
        return;
      }
      setTimelineLoading(true);
      try {
        const qVal = (queryOverride ?? replayQuery).trim();
        const qs = new URLSearchParams({ limit: '500' });
        if (qVal) qs.set('q', qVal);
        const res = await apiJson<{ events?: ComputerTimelineEvent[] }>(
          `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/timeline?${qs.toString()}`,
        );
        if (reqSeq !== timelineSeqRef.current || activeSessionRef.current !== targetSession) return;
        if (res.ok) {
          const evs = Array.isArray(res.data.events) ? res.data.events : [];
          setTimelineEvents(evs);
          setReplayIndex((prev) => (evs.length === 0 ? 0 : Math.min(prev, evs.length - 1)));
        }
      } finally {
        if (reqSeq === timelineSeqRef.current && activeSessionRef.current === targetSession) {
          setTimelineLoading(false);
        }
      }
    },
    [sessionId, isErased, replayQuery],
  );

  const loadFiles = useCallback(
    async (targetDir: string) => {
      const targetSession = sessionId;
      const reqSeq = ++filesSeqRef.current;
      if (!targetSession || isErased) {
        setFileEntries([]);
        return;
      }
      setFilesLoading(true);
      setErrorMsg(null);
      try {
        const res = await apiJson<{
          attached?: boolean;
          listing?: { path?: string; entries?: SandboxFileEntry[] };
        }>(
          `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files?path=${encodeURIComponent(targetDir)}`,
        );
        if (reqSeq !== filesSeqRef.current || activeSessionRef.current !== targetSession) return;
        if (res.ok) {
          setFileEntries(Array.isArray(res.data.listing?.entries) ? res.data.listing.entries : []);
        } else {
          setErrorMsg(res.error ?? `list-files-${res.status}`);
        }
      } finally {
        if (reqSeq === filesSeqRef.current && activeSessionRef.current === targetSession) {
          setFilesLoading(false);
        }
      }
    },
    [sessionId, isErased],
  );

  // Reset session-scoped ephemeral viewer state on session change
  useEffect(() => {
    setGrants([]);
    setEmbeddedGrantId(null);
    setActiveConnection(null);
    setActiveControlLease(null);
    setLatestFrame(null);
    setAutoRefreshFrame(false);
    setTimelineEvents([]);
    setReplayIndex(0);
    setReplayPlaying(false);
    setExecOutput(null);
    setFilePreview(null);
    frameEtagRef.current = '';
    void loadSandboxState();
  }, [loadSandboxState]);

  useEffect(() => {
    if (subTab === 'files') {
      void loadFiles(currentDir);
    } else if (subTab === 'replay') {
      void loadTimeline();
    }
  }, [subTab, currentDir, loadFiles, loadTimeline]);

  // Automatic 10s lease renewal while Human Control is active
  useEffect(() => {
    if (!activeControlLease || !sessionId || isErased) return;
    const leaseId = activeControlLease.lease_id;
    const targetSession = sessionId;
    const timer = setInterval(() => {
      void apiJson(
        `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control/${encodeURIComponent(leaseId)}/renew`,
        {
          method: 'POST',
          csrfToken,
          body: { ttl_seconds: 30 },
        },
      ).then((res) => {
        if (!res.ok && activeSessionRef.current === targetSession) {
          setActiveControlLease(null);
        }
      });
    }, 10_000);
    return () => clearInterval(timer);
  }, [activeControlLease, sessionId, isErased, csrfToken]);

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
  const embeddedGrant = useMemo(
    () => grants.find((g) => g.grant_id === embeddedGrantId) ?? null,
    [grants, embeddedGrantId],
  );
  const embeddedSafeUrl = isSafeEmbeddableGrantUrl(embeddedGrant?.redeem_url);

  // Determine best live-observable slots based on honest backend observation_features
  const terminalSlot = useMemo(() => {
    for (const slotName of ['coding', 'desktop', 'browser', 'full']) {
      if (obsBySlot[slotName]?.terminal_stream && (attachedCapMap.has(slotName) || slotName === 'coding')) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const webrtcSlot = useMemo(() => {
    for (const slotName of ['desktop', 'full', 'browser']) {
      if (obsBySlot[slotName]?.webrtc && attachedCapMap.has(slotName)) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const frameSlot = useMemo(() => {
    for (const slotName of ['browser', 'desktop', 'full']) {
      if (obsBySlot[slotName]?.frame_capture && attachedCapMap.has(slotName)) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const handleCaptureFrame = useCallback(async () => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased || !isConnected) return;
    setCapturingFrame(true);
    setErrorMsg(null);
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
          slot: frameSlot || undefined,
          max_width: 1280,
          format: 'png',
          if_none_match: frameEtagRef.current || undefined,
          record: true,
        },
      });
      if (activeSessionRef.current !== targetSession) return;
      if (!res.ok) {
        setErrorMsg(res.error ?? `frame-${res.status}`);
        return;
      }
      if (res.data.etag) {
        frameEtagRef.current = res.data.etag;
      }
      if (res.data.captured && res.data.asset) {
        setLatestFrame(res.data.asset);
      }
    } finally {
      if (activeSessionRef.current === targetSession) {
        setCapturingFrame(false);
      }
    }
  }, [sessionId, canExecute, isErased, isConnected, csrfToken, frameSlot]);

  // Auto-refresh frame snapshot loop (2s interval, automatically paused during human takeover or active live stream)
  useEffect(() => {
    if (!autoRefreshFrame || !frameSlot || activeConnection || activeControlLease || subTab !== 'computer') return;
    const timer = setInterval(() => {
      void handleCaptureFrame();
    }, 2000);
    return () => clearInterval(timer);
  }, [autoRefreshFrame, frameSlot, activeConnection, activeControlLease, subTab, handleCaptureFrame]);

  // Read-Only Replay playback interval
  useEffect(() => {
    if (!replayPlaying || timelineEvents.length <= 1) return;
    const timer = setInterval(() => {
      setReplayIndex((prev) => {
        if (prev >= timelineEvents.length - 1) {
          setReplayPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, replaySpeed === 2 ? 450 : 900);
    return () => clearInterval(timer);
  }, [replayPlaying, replaySpeed, timelineEvents.length]);

  const handleOpenLiveConnection = async (
    slot: string,
    protocolProfile: 'product-terminal.v1' | 'product-desktop.v1' | 'product-browser-live.v1',
    modeOverride?: 'view' | 'control',
  ) => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return;
    const mode = modeOverride ?? (activeControlLease ? 'control' : grantAccessMode);
    setBusyAction(`live:${protocolProfile}`);
    setErrorMsg(null);
    const res = await apiJson<{
      connection?: {
        connection_id?: string;
        protocol_profile?: 'product-terminal.v1' | 'product-desktop.v1' | 'product-browser-live.v1';
        access_mode?: 'view' | 'control';
        gateway_uri?: string;
        connection_ticket?: string;
        expires_at?: string;
        control_lease_id?: string;
        control_fence?: number;
      };
    }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/connections`, {
      method: 'POST',
      csrfToken,
      body: {
        slot,
        protocol_profile: protocolProfile,
        access_mode: mode,
        control_lease_id: mode === 'control' ? activeControlLease?.lease_id : undefined,
        takeover: mode === 'control' && !activeControlLease,
        auto_attach: true,
      },
    });
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok || !res.data.connection?.gateway_uri || !res.data.connection?.connection_ticket) {
      setErrorMsg(res.error ?? `live-connection-${res.status}`);
      return;
    }
    const c = res.data.connection;
    setActiveConnection({
      connection_id: c.connection_id || '',
      slot,
      protocol_profile: c.protocol_profile || protocolProfile,
      access_mode: c.access_mode === 'control' ? 'control' : 'view',
      gateway_uri: c.gateway_uri!,
      connection_ticket: c.connection_ticket!,
      expires_at: c.expires_at,
      control_lease_id: c.control_lease_id,
      control_fence: c.control_fence,
    });
    if (c.control_lease_id && mode === 'control') {
      setActiveControlLease({
        lease_id: c.control_lease_id,
        slot,
        control_fence: c.control_fence,
      });
    }
  };

  const handleDisconnectConnection = async () => {
    const targetSession = sessionId;
    const conn = activeConnection;
    setActiveConnection(null);
    if (!targetSession || !conn?.connection_id) return;
    await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/connections/${encodeURIComponent(conn.connection_id)}`,
      { method: 'DELETE', csrfToken },
    );
  };

  const handleToggleTakeover = async () => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return;
    setErrorMsg(null);
    if (activeControlLease) {
      setBusyAction('release-control');
      const lid = activeControlLease.lease_id;
      const res = await apiJson(
        `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control/${encodeURIComponent(lid)}`,
        { method: 'DELETE', csrfToken },
      );
      if (activeSessionRef.current !== targetSession) return;
      setBusyAction(null);
      if (!res.ok) {
        setErrorMsg(res.error ?? `release-control-${res.status}`);
        return;
      }
      setActiveControlLease(null);
      if (activeConnection?.access_mode === 'control') {
        setActiveConnection(null);
      }
      return;
    }

    const targetSlot = activeConnection?.slot || webrtcSlot || terminalSlot || 'coding';
    setBusyAction('acquire-control');
    const res = await apiJson<{
      control_lease?: { control_lease_id?: string; control_fence?: number };
    }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control`, {
      method: 'POST',
      csrfToken,
      body: { slot: targetSlot, ttl_seconds: 30, force: true },
    });
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok || !res.data.control_lease?.control_lease_id) {
      setErrorMsg(res.error ?? `acquire-control-${res.status}`);
      return;
    }
    setActiveControlLease({
      lease_id: res.data.control_lease.control_lease_id,
      slot: targetSlot,
      control_fence: res.data.control_lease.control_fence,
    });
    setGrantAccessMode('control');
  };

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

  const handleIssueGrant = async (capId: string, modeOverride?: 'view' | 'control') => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return;
    const mode = modeOverride ?? grantAccessMode;
    setBusyAction(`grant:${capId}`);
    setErrorMsg(null);
    const res = await apiJson<{
      grant?: { grant_id?: string; redeem_url?: string; expires_at?: string; access_mode?: string };
    }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/grants`, {
      method: 'POST',
      csrfToken,
      body: { capability: capId, access_mode: mode, auto_attach: true },
    });
    if (activeSessionRef.current !== targetSession) return;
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
        access_mode: g.access_mode ?? mode,
      },
      ...prev.filter((item) => item.grant_id !== g.grant_id),
    ]);
    setEmbeddedGrantId(g.grant_id!);
    await loadSandboxState();
  };

  const handleRevokeGrant = async (grantId: string) => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute) return;
    setBusyAction(`revoke:${grantId}`);
    setErrorMsg(null);
    const res = await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/grants/${encodeURIComponent(grantId)}`,
      {
        method: 'DELETE',
        csrfToken,
      },
    );
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `revoke-failed-${res.status}`);
      return;
    }
    if (embeddedGrantId === grantId) setEmbeddedGrantId(null);
    setGrants((prev) => prev.filter((item) => item.grant_id !== grantId));
  };

  const handleDestroy = async () => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute) return;
    setBusyAction('destroy');
    setErrorMsg(null);
    const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox`, {
      method: 'DELETE',
      csrfToken,
    });
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `destroy-failed-${res.status}`);
      return;
    }
    setGrants([]);
    setEmbeddedGrantId(null);
    setActiveConnection(null);
    setActiveControlLease(null);
    setExecOutput(null);
    setFilePreview(null);
    setFileEntries([]);
    await loadSandboxState();
  };

  const handleExec = async (e: React.FormEvent) => {
    e.preventDefault();
    const targetSession = sessionId;
    if (!targetSession || !canExecute || !execCmd.trim() || isErased) return;
    setBusyAction('exec');
    setErrorMsg(null);
    const cmd = execCmd.trim();
    const res = await apiJson<{
      exec?: {
        capability?: string;
        result?: { stdout?: string; stderr?: string; exit_code?: number };
      };
    }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/exec`, {
      method: 'POST',
      csrfToken,
      headers: { [HITL_APPROVED_HEADER]: '1' },
      body: { command: cmd, capability: 'coding', timeout_seconds: 30 },
    });
    if (activeSessionRef.current !== targetSession) return;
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

  const handleOpenFile = async (entry: SandboxFileEntry) => {
    if (entry.is_dir) {
      setCurrentDir(entry.path);
      setFilePreview(null);
      return;
    }
    const targetSession = sessionId;
    if (!targetSession) return;
    setBusyAction(`read:${entry.path}`);
    setErrorMsg(null);
    const res = await apiJson<{ file?: SandboxFilePreview }>(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files/content?path=${encodeURIComponent(entry.path)}`,
    );
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok || !res.data.file) {
      setErrorMsg(res.error ?? `read-file-${res.status}`);
      return;
    }
    setFilePreview(res.data.file);
  };

  const handleDownloadPreview = () => {
    if (!filePreview) return;
    try {
      const raw = atob(filePreview.content_base64 || '');
      const bytes = new Uint8Array(raw.length);
      for (let i = 0; i < raw.length; i += 1) bytes[i] = raw.charCodeAt(i);
      const blob = new Blob([bytes], { type: 'application/octet-stream' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filePreview.path.split('/').pop() || 'sandbox-file';
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setErrorMsg('sandbox-download-invalid-base64');
    }
  };

  const handleUploadFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    const targetSession = sessionId;
    if (!file || !targetSession || !canExecute || isErased) return;
    if (file.size > MAX_UPLOAD_BYTES) {
      setErrorMsg(t('workspace.sandbox.uploadTooLarge'));
      return;
    }
    setBusyAction('upload');
    setErrorMsg(null);
    try {
      const buf = await file.arrayBuffer();
      if (activeSessionRef.current !== targetSession) return;
      const bytes = new Uint8Array(buf);
      let bin = '';
      for (let i = 0; i < bytes.length; i += 1) bin += String.fromCharCode(bytes[i]);
      const safeName = file.name.replace(/[^A-Za-z0-9._-]/g, '_') || 'upload.bin';
      const targetDir = currentDir.startsWith('/mnt/user-data/') ? currentDir : '/mnt/user-data/uploads';
      const targetPath = `${targetDir.replace(/\/+$/, '')}/${safeName}`;
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files`, {
        method: 'POST',
        csrfToken,
        headers: { [HITL_APPROVED_HEADER]: '1' },
        body: { path: targetPath, content_base64: btoa(bin) },
      });
      if (activeSessionRef.current !== targetSession) return;
      if (!res.ok) {
        setErrorMsg(res.error ?? `upload-failed-${res.status}`);
        return;
      }
      await loadFiles(targetDir);
      await loadSandboxState();
    } finally {
      if (activeSessionRef.current === targetSession) {
        setBusyAction(null);
      }
    }
  };

  // Current scrubbed event & closest visual keyframe at or before replayIndex
  const currentReplayEvent = timelineEvents[replayIndex] ?? null;
  const replayKeyframeAssetId = useMemo(() => {
    for (let i = Math.min(replayIndex, timelineEvents.length - 1); i >= 0; i -= 1) {
      const aid = timelineEvents[i]?.asset_id;
      if (aid) return aid;
    }
    return null;
  }, [timelineEvents, replayIndex]);

  const canGoUp = SANDBOX_ROOTS.every((r) => r.path !== currentDir) && currentDir.startsWith('/mnt/user-data/');
  const canHumanControl = Boolean(
    isConnected &&
      sessionId &&
      !isErased &&
      canExecute &&
      Object.values(obsBySlot).some((f) => Boolean(f.human_control)),
  );

  return (
    <div className="space-y-3 text-xs">
      {/* 3-Tab Switcher: Live | Replay | Files */}
      <div className="grid grid-cols-3 rounded-lg border bg-muted/50 p-0.5">
        <button
          type="button"
          onClick={() => setSubTab('computer')}
          className={cn(
            'inline-flex items-center justify-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors',
            subTab === 'computer'
              ? 'bg-background text-foreground shadow-2xs'
              : 'text-muted-foreground hover:text-foreground',
          )}
        >
          <Monitor className="size-3" />
          {t('workspace.sandbox.subtabComputer')}
        </button>
        <button
          type="button"
          onClick={() => setSubTab('replay')}
          className={cn(
            'inline-flex items-center justify-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors',
            subTab === 'replay'
              ? 'bg-background text-foreground shadow-2xs'
              : 'text-muted-foreground hover:text-foreground',
          )}
        >
          <History className="size-3" />
          {t('workspace.sandbox.subtabReplay')}
        </button>
        <button
          type="button"
          onClick={() => setSubTab('files')}
          className={cn(
            'inline-flex items-center justify-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition-colors',
            subTab === 'files'
              ? 'bg-background text-foreground shadow-2xs'
              : 'text-muted-foreground hover:text-foreground',
          )}
        >
          <FolderOpen className="size-3" />
          {t('workspace.sandbox.subtabFiles')}
        </button>
      </div>

      {errorMsg && (
        <Alert variant="destructive" className="py-2">
          <AlertCircle className="size-3.5" />
          <AlertDescription className="font-mono text-[11px]">{errorMsg}</AlertDescription>
        </Alert>
      )}

      {/* Human Control Active Banner (visible across tabs) */}
      {activeControlLease && (
        <div className="flex items-center justify-between gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-2.5 py-2 text-[11px] text-amber-900 dark:text-amber-200">
          <div className="flex min-w-0 items-center gap-1.5">
            <Hand className="size-3.5 shrink-0 text-amber-500" />
            <span className="truncate">{t('workspace.computer.humanControlBanner')}</span>
          </div>
          <Button
            type="button"
            size="xs"
            variant="outline"
            className="h-6 shrink-0 border-amber-500/50 px-2 text-[10px]"
            disabled={busyAction !== null}
            onClick={() => void handleToggleTakeover()}
          >
            {t('workspace.computer.releaseControl')}
          </Button>
        </div>
      )}

      {/* LIVE TAB (kept mounted via CSS hidden so live WS/WebRTC/iframes never drop on tab switch) */}
      <div className={cn('space-y-3', subTab !== 'computer' && 'hidden')}>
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
                <div className="flex flex-wrap gap-1.5">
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
                    <>
                      {terminalSlot && (
                        <Button
                          type="button"
                          variant="secondary"
                          size="xs"
                          className="h-7 px-2 text-[10px]"
                          disabled={busyAction !== null}
                          onClick={() => void handleOpenLiveConnection(terminalSlot, 'product-terminal.v1')}
                        >
                          <Terminal className="size-3" />
                          {t('workspace.computer.liveTerminal')}
                        </Button>
                      )}
                      {webrtcSlot && (
                        <Button
                          type="button"
                          variant="secondary"
                          size="xs"
                          className="h-7 px-2 text-[10px]"
                          disabled={busyAction !== null}
                          onClick={() => void handleOpenLiveConnection(webrtcSlot, 'product-desktop.v1')}
                        >
                          <Video className="size-3" />
                          {t('workspace.computer.liveVideo')}
                        </Button>
                      )}
                      {canHumanControl && (
                        <Button
                          type="button"
                          variant={activeControlLease ? 'default' : 'outline'}
                          size="xs"
                          className="h-7 px-2 text-[10px]"
                          disabled={busyAction !== null}
                          onClick={() => void handleToggleTakeover()}
                        >
                          <Hand className="size-3" />
                          {activeControlLease
                            ? t('workspace.computer.releaseControl')
                            : t('workspace.computer.takeOver')}
                        </Button>
                      )}
                      <Button
                        type="button"
                        variant="outline"
                        size="xs"
                        className="ml-auto h-7 px-2 text-[10px] text-destructive hover:text-destructive"
                        disabled={busyAction !== null}
                        onClick={() => void handleDestroy()}
                      >
                        <Trash2 className="size-3" />
                        {t('workspace.sandbox.destroy')}
                      </Button>
                    </>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Unified Live Stream / Keyframe Observation Stage */}
        {isConnected && attached && (
          <ComputerLiveViewer
            sessionId={sessionId}
            activeConnection={activeConnection}
            latestFrame={latestFrame}
            autoRefreshFrame={autoRefreshFrame}
            humanControlActive={Boolean(activeControlLease)}
            capturingFrame={capturingFrame}
            onCaptureFrame={() => void handleCaptureFrame()}
            onToggleAutoFrame={() => setAutoRefreshFrame((v) => !v)}
            onDisconnectConnection={() => void handleDisconnectConnection()}
          />
        )}

        {/* Embedded One-Time Web Gateway View (e.g. VS Code / Jupyter) */}
        {embeddedGrant && embeddedSafeUrl && (
          <div className="overflow-hidden rounded-lg border bg-card shadow-xs">
            <div className="flex items-center justify-between gap-2 border-b bg-muted/50 px-2.5 py-1.5">
              <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10px]">
                <span className="size-2 animate-pulse rounded-full bg-emerald-500" />
                <span className="truncate font-semibold text-foreground">{embeddedGrant.capability}</span>
                <Badge variant="outline" className="h-4 px-1 text-[9px]">
                  {embeddedGrant.access_mode === 'control'
                    ? t('workspace.sandbox.modeControl')
                    : t('workspace.sandbox.modeView')}
                </Badge>
              </div>
              <div className="flex shrink-0 items-center gap-1">
                <a
                  href={embeddedSafeUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex h-6 items-center gap-1 rounded border bg-background px-1.5 text-[10px] text-foreground hover:bg-accent"
                >
                  <ExternalLink className="size-2.5" />
                </a>
                <Button
                  type="button"
                  variant="destructive"
                  size="xs"
                  className="h-6 px-1.5 text-[10px]"
                  disabled={busyAction !== null}
                  onClick={() => void handleRevokeGrant(embeddedGrant.grant_id)}
                >
                  <Ban className="size-2.5" />
                  {t('workspace.sandbox.revoke')}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  className="size-6"
                  onClick={() => setEmbeddedGrantId(null)}
                >
                  <X className="size-3" />
                </Button>
              </div>
            </div>
            <iframe
              title={`sandbox-${embeddedGrant.capability}`}
              src={embeddedSafeUrl}
              sandbox="allow-scripts allow-same-origin allow-forms"
              referrerPolicy="no-referrer"
              className="h-64 w-full bg-black"
            />
          </div>
        )}

        {/* Composable Capability Slots */}
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-1">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              {t('workspace.sandbox.capabilitiesTitle')}
            </span>
            {isConnected && (
              <div className="inline-flex rounded border bg-muted/40 p-0.5 text-[10px]">
                <button
                  type="button"
                  onClick={() => setGrantAccessMode('view')}
                  className={cn(
                    'inline-flex items-center gap-0.5 rounded px-1.5 py-0.5',
                    grantAccessMode === 'view' ? 'bg-background font-medium text-foreground' : 'text-muted-foreground',
                  )}
                >
                  <Eye className="size-2.5" />
                  {t('workspace.sandbox.modeView')}
                </button>
                <button
                  type="button"
                  onClick={() => setGrantAccessMode('control')}
                  className={cn(
                    'inline-flex items-center gap-0.5 rounded px-1.5 py-0.5',
                    grantAccessMode === 'control' ? 'bg-background font-medium text-foreground' : 'text-muted-foreground',
                  )}
                >
                  <Hand className="size-2.5" />
                  {t('workspace.sandbox.modeControl')}
                </button>
              </div>
            )}
          </div>
          <div className="space-y-1.5">
            {displayCapabilities.map((cap) => {
              const slot = attachedCapMap.get(cap.id);
              const needed = requiredCaps.has(cap.id);
              const feats = obsBySlot[cap.id] ?? cap.observation_features;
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
                    <div className="flex flex-wrap items-center gap-1.5">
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
                      {feats?.frame_capture && (
                        <Badge variant="outline" className="h-4 px-1 font-mono text-[9px]">
                          frame
                        </Badge>
                      )}
                      {feats?.webrtc && (
                        <Badge variant="outline" className="h-4 px-1 font-mono text-[9px]">
                          webrtc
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
                        <Monitor className="size-2.5" />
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
            {grants.map((g) => {
              const safeUrl = isSafeExternalGrantUrl(g.redeem_url);
              return (
                <div
                  key={g.grant_id}
                  className="flex items-center justify-between gap-2 rounded-lg border bg-card px-2.5 py-1.5 font-mono text-[10px]"
                >
                  <div className="min-w-0 truncate">
                    <span className="font-semibold text-foreground">{g.capability}</span> · {g.grant_id}
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    {isSafeEmbeddableGrantUrl(g.redeem_url) && (
                      <Button
                        type="button"
                        variant="outline"
                        size="xs"
                        className="h-6 px-1.5 text-[10px]"
                        onClick={() => setEmbeddedGrantId(g.grant_id)}
                      >
                        <Monitor className="size-2.5" />
                        {t('workspace.sandbox.embedView')}
                      </Button>
                    )}
                    {safeUrl && !isSafeEmbeddableGrantUrl(g.redeem_url) && (
                      <a
                        href={safeUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex h-6 items-center gap-1 rounded border bg-background px-1.5 text-[10px] text-foreground hover:bg-accent"
                      >
                        <ExternalLink className="size-2.5" />
                        {t('workspace.sandbox.openView')}
                      </a>
                    )}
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
              );
            })}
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

      {/* REPLAY TAB (Read-Only Timeline Scrubber + Visual Keyframes) */}
      {subTab === 'replay' && (
        <div className="space-y-2.5">
          <div className="flex items-center gap-1.5 rounded-md border bg-muted/40 px-2.5 py-1.5 text-[10px] text-muted-foreground">
            <ShieldCheck className="size-3.5 shrink-0 text-emerald-500" />
            <span>{t('workspace.computer.replayReadOnly')}</span>
          </div>

          <div className="flex items-center gap-1.5">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-2 top-1.5 size-3 text-muted-foreground" />
              <Input
                value={replayQuery}
                onChange={(e) => setReplayQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') void loadTimeline(replayQuery);
                }}
                placeholder={t('workspace.computer.replaySearchPlaceholder')}
                className="h-7 pl-6 text-[11px]"
              />
            </div>
            <Button
              type="button"
              variant="outline"
              size="icon-sm"
              className="size-7"
              disabled={timelineLoading}
              onClick={() => void loadTimeline()}
            >
              <RefreshCw className={cn('size-3', timelineLoading && 'animate-spin')} />
            </Button>
          </div>

          {timelineEvents.length === 0 ? (
            <div className="rounded-lg border border-dashed p-5 text-center text-[11px] text-muted-foreground">
              {t('workspace.computer.replayEmpty')}
            </div>
          ) : (
            <>
              {/* Scrubber Controls */}
              <div className="space-y-2 rounded-lg border bg-card p-2.5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1">
                    <Button
                      type="button"
                      size="xs"
                      variant={replayPlaying ? 'secondary' : 'default'}
                      className="h-6 px-2 text-[10px]"
                      onClick={() => {
                        if (replayIndex >= timelineEvents.length - 1) setReplayIndex(0);
                        setReplayPlaying((p) => !p);
                      }}
                    >
                      {replayPlaying ? <Pause className="size-2.5" /> : <Play className="size-2.5" />}
                      {replayPlaying ? t('workspace.computer.replayPause') : t('workspace.computer.replayPlay')}
                    </Button>
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      className="h-6 px-1.5 font-mono text-[10px]"
                      onClick={() => setReplaySpeed((s) => (s === 1 ? 2 : 1))}
                    >
                      {replaySpeed}x
                    </Button>
                  </div>
                  <span className="font-mono text-[10px] text-muted-foreground">
                    {t('workspace.computer.replayStep', {
                      current: replayIndex + 1,
                      total: timelineEvents.length,
                    })}
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={Math.max(0, timelineEvents.length - 1)}
                  value={Math.min(replayIndex, timelineEvents.length - 1)}
                  onChange={(e) => {
                    setReplayPlaying(false);
                    setReplayIndex(Number(e.target.value));
                  }}
                  className="h-1.5 w-full cursor-pointer accent-primary"
                />
              </div>

              {/* Keyframe Visual Stage at Scrubbed Step */}
              {replayKeyframeAssetId && sessionId && (
                <div className="overflow-hidden rounded-lg border bg-black">
                  <img
                    src={`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer/assets/${encodeURIComponent(replayKeyframeAssetId)}`}
                    alt={`replay-frame-${replayKeyframeAssetId}`}
                    className="max-h-48 w-full object-contain"
                  />
                </div>
              )}

              {/* Current Scrubbed Event Inspector */}
              {currentReplayEvent && (
                <div className="space-y-1.5 rounded-lg border bg-muted/40 p-2.5">
                  <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                    <div className="flex items-center gap-1.5">
                      <Badge variant="outline" className="h-4 px-1 text-[9px]">
                        #{currentReplayEvent.seq}
                      </Badge>
                      <Badge
                        variant={
                          currentReplayEvent.kind.includes('failed') || currentReplayEvent.kind.includes('blocked')
                            ? 'destructive'
                            : currentReplayEvent.kind.includes('warning')
                              ? 'warning'
                              : 'secondary'
                        }
                        className="h-4 px-1 text-[9px]"
                      >
                        {currentReplayEvent.kind}
                      </Badge>
                      <span className="text-muted-foreground">{currentReplayEvent.actor}</span>
                    </div>
                    <span className="text-muted-foreground">{formatEventTime(currentReplayEvent.created_at)}</span>
                  </div>
                  <div className="text-[11px] font-medium text-foreground">{currentReplayEvent.summary}</div>
                  {currentReplayEvent.payload && Object.keys(currentReplayEvent.payload).length > 0 && (
                    <pre className="max-h-36 overflow-auto rounded bg-background/80 p-2 font-mono text-[10px] leading-relaxed text-muted-foreground">
                      {JSON.stringify(currentReplayEvent.payload, null, 2)}
                    </pre>
                  )}
                </div>
              )}

              {/* Clickable Timeline Step List */}
              <div className="max-h-48 space-y-1 overflow-y-auto">
                {timelineEvents.map((ev, idx) => (
                  <button
                    key={ev.event_id}
                    type="button"
                    onClick={() => {
                      setReplayPlaying(false);
                      setReplayIndex(idx);
                    }}
                    className={cn(
                      'flex w-full items-center justify-between gap-2 rounded-md border px-2 py-1.5 text-left text-[10px] transition-colors',
                      idx === replayIndex
                        ? 'border-primary bg-primary/10 text-foreground'
                        : 'border-transparent bg-card/60 text-muted-foreground hover:border-border hover:text-foreground',
                    )}
                  >
                    <span className="truncate font-mono">
                      #{ev.seq} · {ev.summary}
                    </span>
                    <span className="shrink-0 font-mono text-[9px] opacity-70">{ev.kind}</span>
                  </button>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {/* FILES TAB */}
      {subTab === 'files' && (
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-1.5">
            <div className="flex flex-wrap gap-1">
              {SANDBOX_ROOTS.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => {
                    setCurrentDir(r.path);
                    setFilePreview(null);
                  }}
                  className={cn(
                    'rounded border px-2 py-0.5 font-mono text-[10px] transition-colors',
                    currentDir.startsWith(r.path)
                      ? 'border-foreground/40 bg-primary text-primary-foreground'
                      : 'border-border bg-background text-muted-foreground hover:bg-accent',
                  )}
                >
                  {r.label}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-1">
              {isConnected && sessionId && !isErased && canExecute && (
                <>
                  <input
                    ref={uploadInputRef}
                    type="file"
                    className="hidden"
                    onChange={(e) => void handleUploadFile(e)}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    className="h-6 gap-1 px-2 text-[10px]"
                    disabled={busyAction !== null}
                    onClick={() => uploadInputRef.current?.click()}
                  >
                    <Upload className="size-2.5" />
                    {t('workspace.sandbox.uploadFile')}
                  </Button>
                </>
              )}
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="size-6"
                disabled={filesLoading}
                onClick={() => void loadFiles(currentDir)}
              >
                <RefreshCw className={cn('size-3', filesLoading && 'animate-spin')} />
              </Button>
            </div>
          </div>

          <div className="flex items-center gap-1.5 rounded-md border bg-muted/40 px-2 py-1 font-mono text-[10px] text-muted-foreground">
            {canGoUp && (
              <button
                type="button"
                onClick={() => {
                  const parent = currentDir.split('/').slice(0, -1).join('/') || '/mnt/user-data/workspace';
                  setCurrentDir(parent);
                }}
                className="rounded p-0.5 hover:bg-accent hover:text-foreground"
              >
                <ArrowUp className="size-3" />
              </button>
            )}
            <span className="truncate">{currentDir}</span>
          </div>

          {!isConnected ? (
            <div className="rounded-lg border border-dashed p-4 text-center text-[11px] text-muted-foreground">
              {t('workspace.sandbox.filesNeedSandbox')}
            </div>
          ) : fileEntries.length === 0 ? (
            <div className="rounded-lg border border-dashed p-4 text-center text-[11px] text-muted-foreground">
              {t('workspace.sandbox.filesEmpty')}
            </div>
          ) : (
            <div className="max-h-56 space-y-1 overflow-y-auto">
              {fileEntries.map((entry) => (
                <button
                  key={entry.path}
                  type="button"
                  onClick={() => void handleOpenFile(entry)}
                  className="flex w-full items-center justify-between gap-2 rounded-md border border-transparent bg-card/70 px-2.5 py-1.5 text-left hover:border-border hover:bg-accent/50"
                >
                  <div className="flex min-w-0 items-center gap-1.5">
                    {entry.is_dir ? (
                      <Folder className="size-3.5 shrink-0 text-amber-500" />
                    ) : (
                      <FileText className="size-3.5 shrink-0 text-muted-foreground" />
                    )}
                    <span className="truncate font-mono text-[11px] text-foreground">{entry.name}</span>
                  </div>
                  {!entry.is_dir && (
                    <span className="shrink-0 font-mono text-[10px] text-muted-foreground">
                      {formatBytes(entry.size)}
                    </span>
                  )}
                </button>
              ))}
            </div>
          )}

          {filePreview && (
            <div className="overflow-hidden rounded-lg border bg-card">
              <div className="flex items-center justify-between gap-2 border-b bg-muted/50 px-2.5 py-1.5 font-mono text-[10px]">
                <span className="truncate font-medium text-foreground">
                  {filePreview.path.split('/').pop()} ({formatBytes(filePreview.size)})
                </span>
                <div className="flex shrink-0 items-center gap-1">
                  <Button type="button" variant="outline" size="xs" className="h-6 px-1.5 text-[10px]" onClick={handleDownloadPreview}>
                    <Download className="size-2.5" />
                    {t('common.save')}
                  </Button>
                  <Button type="button" variant="ghost" size="icon-sm" className="size-6" onClick={() => setFilePreview(null)}>
                    <X className="size-3" />
                  </Button>
                </div>
              </div>
              {filePreview.is_text && filePreview.content !== null ? (
                <pre className="max-h-56 overflow-auto p-2.5 font-mono text-[10px] leading-relaxed text-foreground">
                  {filePreview.content}
                </pre>
              ) : (
                <div className="p-3 text-center text-[11px] text-muted-foreground">
                  {t('workspace.sandbox.binaryPreviewHint')}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
