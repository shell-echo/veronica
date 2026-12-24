'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  Play,
  Pause,
  RefreshCw,
  SquareTerminal,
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
  Globe,
  WifiOff,
  SlidersHorizontal,
  SkipBack,
  SkipForward,
  ChevronDown,
  ChevronRight,
  Radio,
  Layers2,
} from 'lucide-react';
import { MAX_UPLOAD_BYTES, transferUpload } from '@/lib/workspace/uploads';
import { apiJson } from '@/lib/studioApi';
import { HITL_APPROVED_HEADER } from '@/studio.policy';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import {
  formatToolResultHuman,
  getToolDisplayName,
} from '@/lib/workspace/toolPresentation';
import {
  buildReplayTimeline,
  resolveReplayPosition,
  shouldAutoFollowVisualTool,
  type FollowPolicy,
  type LiveHudAction,
  type ReplaySpeed,
} from '@/lib/workspace/visualSession';
import type { WorkspaceSkill } from '@/plugins/registry';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty';
import { Input } from '@/components/ui/input';
import { NativeSelect } from '@/components/ui/select';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  ComputerLiveViewer,
  type FrameInputAction,
  type FrameSnapshotInfo,
  type LiveConnectionGrant,
} from '@/components/workspace/ComputerLiveViewer';
import { VideoReplayPlayer, type ComputerReplayManifest } from '@/components/workspace/VideoReplayPlayer';
import {
  canHotSwitchConnectionMode,
  selectBrowserLiveProtocol,
  selectDesktopLiveProtocol,
  supportsRfb,
  supportsWebRtcBrowser,
  supportsWebRtcDesktop,
  type LiveProtocolProfile,
} from '@/lib/workspace/liveControl';
import { FilePreviewPane } from '@/components/workspace/FilePreviewPane';
import { SandboxConnectionBar } from '@/components/workspace/SandboxConnectionBar';
import {
  MAX_BINARY_PREVIEW_BYTES,
  canDownloadPreview,
  shouldRequestLargePreview,
  utf8ByteLength,
  utf8ToBase64,
} from '@/lib/workspace/filePreview';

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
  frame_surfaces?: string[];
  terminal_stream?: boolean;
  webrtc?: boolean;
  rfb?: boolean;
  live_protocols?: string[];
  human_control?: boolean;
  recording?: boolean;
}

interface SandboxCapability {
  id: string;
  enabled?: boolean;
  description?: string;
  category?: string;
  web_accessible?: boolean;
  composite_provides?: string[];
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

interface SandboxNetworkPolicy {
  ref: string;
  mode?: 'allowlist' | 'public_web' | string;
  allowed_hosts?: string[];
  denied_hosts?: string[];
  allowed_ports?: number[];
  allow_redirects?: boolean;
}

interface SandboxWorkspace {
  id: string;
  generation?: number;
  state?: string;
  slots?: SandboxSlot[];
  etag?: string;
  network_policy_ref?: string;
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
  refreshTrigger?: number;
  activeSurface?: 'screen' | 'files';
  onRequestSurfaceChange?: (surface: 'screen' | 'files') => void;
  showEnvDrawer?: boolean;
  onToggleEnvDrawer?: (open: boolean) => void;
  focusStep?: { callId?: string; toolName?: string; seq: number } | null;
  liveAction?: LiveHudAction | null;
  agentStreaming?: boolean;
  onEnsureSession?: () => Promise<string | null>;
  onSandboxMutated?: () => void;
  onSandboxError?: (message: string) => void;
  onControlReleased?: () => void;
  onStatusSummary?: (summary: {
    attached: boolean;
    connected: boolean;
    humanControl: boolean;
    networkPolicyRef?: string;
    networkPolicyMode?: string;
  }) => void;
}

const DEFAULT_CAPABILITY_HINTS = ['coding', 'browser', 'desktop', 'vscode'];
const SANDBOX_ROOTS = [
  { id: 'workspace', path: '/mnt/user-data/workspace', label: '/workspace' },
  { id: 'uploads', path: '/mnt/user-data/uploads', label: '/uploads' },
  { id: 'outputs', path: '/mnt/user-data/outputs', label: '/outputs' },
];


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
  refreshTrigger = 0,
  activeSurface = 'screen',
  onRequestSurfaceChange,
  showEnvDrawer: controlledEnvDrawer,
  onToggleEnvDrawer,
  focusStep,
  liveAction = null,
  agentStreaming = false,
  onEnsureSession,
  onSandboxMutated,
  onSandboxError,
  onControlReleased,
  onStatusSummary,
}: SandboxPanelProps) {
  const { locale, t } = useI18n();
  const [viewMode, setViewMode] = useState<'live' | 'replay'>('live');
  const [internalEnvDrawer, setInternalEnvDrawer] = useState(false);
  const showEnvDrawer = controlledEnvDrawer ?? internalEnvDrawer;
  const setShowEnvDrawer = useCallback(
    (next: boolean | ((prev: boolean) => boolean)) => {
      const resolved = typeof next === 'function' ? next(showEnvDrawer) : next;
      if (onToggleEnvDrawer) {
        onToggleEnvDrawer(resolved);
      } else {
        setInternalEnvDrawer(resolved);
      }
    },
    [onToggleEnvDrawer, showEnvDrawer],
  );
  const [showTimelineList, setShowTimelineList] = useState(false);
  const envPopoverRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!showEnvDrawer) return;
    const onPointerDown = (ev: MouseEvent) => {
      const target = ev.target as HTMLElement | null;
      if (!target) return;
      if (target.closest('[data-sandbox-env-trigger="true"]')) return;
      if (envPopoverRef.current && !envPopoverRef.current.contains(target)) {
        setShowEnvDrawer(false);
      }
    };
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') setShowEnvDrawer(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [setShowEnvDrawer, showEnvDrawer]);
  const [loading, setLoading] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [health, setHealth] = useState<SandboxHealth | null>(null);
  const [capabilities, setCapabilities] = useState<SandboxCapability[]>([]);
  const [networkPolicies, setNetworkPolicies] = useState<SandboxNetworkPolicy[]>([]);
  const [selectedNetworkPolicy, setSelectedNetworkPolicy] = useState<string>('');
  const defaultNetworkPolicyAppliedRef = useRef<boolean>(false);
  const [obsBySlot, setObsBySlot] = useState<Record<string, ObservationFeatures>>({});
  const [attached, setAttached] = useState(false);
  const [workspaceId, setWorkspaceId] = useState<string>('');
  const [workspace, setWorkspace] = useState<SandboxWorkspace | null>(null);
  const [grants, setGrants] = useState<SandboxGrant[]>([]);
  const [embeddedGrantId, setEmbeddedGrantId] = useState<string | null>(null);
  const [grantAccessMode, setGrantAccessMode] = useState<'view' | 'control'>('view');
  const [execCmd, setExecCmd] = useState('');
  const [execOutput, setExecOutput] = useState<SandboxExecOutput | null>(null);
  const [uploadStatus, setUploadStatus] = useState<{ session: string; text: string } | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Live Observation & Human Takeover state
  const [screenMode, setScreenMode] = useState<'timeline' | 'terminal' | 'desktop' | 'browser'>('timeline');
  const [followPolicy, setFollowPolicy] = useState<FollowPolicy>('auto');
  const [browserUrlInput, setBrowserUrlInput] = useState<string>('https://example.com');
  const [navigatingBrowser, setNavigatingBrowser] = useState<boolean>(false);
  const [activeConnection, setActiveConnection] = useState<LiveConnectionGrant | null>(null);
  const [activeControlLease, setActiveControlLease] = useState<ActiveControlLease | null>(null);
  const [latestFrame, setLatestFrame] = useState<FrameSnapshotInfo | null>(null);
  const [autoRefreshFrame, setAutoRefreshFrame] = useState<boolean>(false);
  const [capturingFrame, setCapturingFrame] = useState<boolean>(false);

  // Read-Only Replay Scrubber state (real-time paced clock + continuous Seekable WebM manifest)
  const [timelineEvents, setTimelineEvents] = useState<ComputerTimelineEvent[]>([]);
  const [timelineLoading, setTimelineLoading] = useState<boolean>(false);
  const [replayManifest, setReplayManifest] = useState<ComputerReplayManifest | null>(null);
  const [replayQuery, setReplayQuery] = useState<string>('');
  const [replayIndex, setReplayIndex] = useState<number>(0);
  const [replayPlaying, setReplayPlaying] = useState<boolean>(false);
  const [replaySpeed, setReplaySpeed] = useState<ReplaySpeed>(1);
  const [, setReplayPositionMs] = useState<number>(0);
  const lastConsumedFocusSeqRef = useRef<number>(-1);
  const autoFollowConnectInFlightRef = useRef<boolean>(false);
  const autoFollowPollRef = useRef<{ actionId: string; attempts: number }>({ actionId: '', attempts: 0 });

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
        const capRes = await apiJson<{
          sandbox?: SandboxHealth;
          capabilities?: SandboxCapability[];
          network_policies?: SandboxNetworkPolicy[];
          default_network_policy_ref?: string | null;
        }>('/api/tenant/sandbox/capabilities');
        if (reqSeq !== loadSeqRef.current) return;
        if (capRes.ok) {
          setHealth(capRes.data.sandbox ?? null);
          setCapabilities(Array.isArray(capRes.data.capabilities) ? capRes.data.capabilities : []);
          const policies = Array.isArray(capRes.data.network_policies) ? capRes.data.network_policies : [];
          setNetworkPolicies(policies);
          if (!defaultNetworkPolicyAppliedRef.current && capRes.data.default_network_policy_ref) {
            defaultNetworkPolicyAppliedRef.current = true;
            setSelectedNetworkPolicy(capRes.data.default_network_policy_ref);
          }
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
        apiJson<{
          active_grant_ids?: string[];
          network_policies?: SandboxNetworkPolicy[];
          default_network_policy_ref?: string | null;
        }>(`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/sandbox`),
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
        if (Array.isArray(sbRes.data.network_policies)) {
          setNetworkPolicies(sbRes.data.network_policies);
        }
        if (!defaultNetworkPolicyAppliedRef.current && sbRes.data.default_network_policy_ref) {
          defaultNetworkPolicyAppliedRef.current = true;
          setSelectedNetworkPolicy(sbRes.data.default_network_policy_ref);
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
          if (evs.length === 0) {
            setReplayIndex(0);
          }
        }
      } finally {
        if (reqSeq === timelineSeqRef.current && activeSessionRef.current === targetSession) {
          setTimelineLoading(false);
        }
      }
    },
    [sessionId, isErased, replayQuery],
  );

  const manifestSeqRef = useRef(0);
  const activeConnCleanupRef = useRef<{ sessionId: string; connectionId: string; csrf: string } | null>(null);
  activeConnCleanupRef.current =
    activeConnection && sessionId && !isErased
      ? { sessionId, connectionId: activeConnection.connection_id, csrf: csrfToken }
      : null;

  const loadReplayManifest = useCallback(async () => {
    const targetSession = sessionId;
    const reqSeq = ++manifestSeqRef.current;
    if (!targetSession || isErased) {
      setReplayManifest(null);
      return;
    }
    const res = await apiJson<ComputerReplayManifest>(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/replay`,
    );
    if (reqSeq !== manifestSeqRef.current || activeSessionRef.current !== targetSession) return;
    if (res.ok && res.data && typeof res.data.mode === 'string') {
      setReplayManifest(res.data);
    }
  }, [sessionId, isErased]);

  // Gently poll replay manifest while a recording is finalizing in the background
  useEffect(() => {
    if (!replayManifest?.has_pending_recording || !sessionId || isErased) return;
    const tmr = window.setInterval(() => {
      void loadReplayManifest();
    }, 2000);
    return () => window.clearInterval(tmr);
  }, [replayManifest?.has_pending_recording, sessionId, isErased, loadReplayManifest]);

  useEffect(() => {
    if (refreshTrigger > 0) {
      void loadSandboxState();
      void loadTimeline();
      void loadReplayManifest();
    }
  }, [refreshTrigger, loadSandboxState, loadTimeline, loadReplayManifest]);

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

  // Reset session-scoped ephemeral viewer state on session change (and revoke leaked live connection on old session)
  useEffect(() => {
    manifestSeqRef.current += 1;
    setGrants([]);
    setEmbeddedGrantId(null);
    setActiveConnection(null);
    setActiveControlLease(null);
    setLatestFrame(null);
    setAutoRefreshFrame(false);
    setTimelineEvents([]);
    setReplayManifest(null);
    setReplayIndex(0);
    setReplayPlaying(false);
    setViewMode('live');
    setScreenMode('timeline');
    setShowEnvDrawer(false);
    setExecOutput(null);
    setFilePreview(null);
    frameEtagRef.current = '';
    void loadSandboxState();
    void loadReplayManifest();
    return () => {
      const prevConn = activeConnCleanupRef.current;
      if (prevConn && prevConn.connectionId) {
        void apiJson(
          `/api/tenant/agent/sessions/${encodeURIComponent(prevConn.sessionId)}/computer/connections/${encodeURIComponent(prevConn.connectionId)}`,
          { method: 'DELETE', csrfToken: prevConn.csrf },
        ).catch(() => {
          // best-effort connection teardown on session switch / unmount
        });
      }
    };
  }, [loadSandboxState, loadReplayManifest]);

  useEffect(() => {
    if (activeSurface === 'files') {
      void loadFiles(currentDir);
    }
  }, [activeSurface, currentDir, loadFiles]);

  useEffect(() => {
    if (sessionId && !isErased) {
      void loadTimeline();
    }
  }, [sessionId, isErased, loadTimeline]);

  // Report compact status up to the unified Computer window header
  useEffect(() => {
    if (!onStatusSummary) return;
    const matched = workspace?.network_policy_ref
      ? networkPolicies.find((p) => p.ref === workspace.network_policy_ref)
      : undefined;
    onStatusSummary({
      attached,
      connected: Boolean(health?.configured && health?.reachable),
      humanControl: Boolean(activeControlLease),
      networkPolicyRef: workspace?.network_policy_ref,
      networkPolicyMode: matched?.mode,
    });
  }, [attached, health?.configured, health?.reachable, activeControlLease, workspace?.network_policy_ref, networkPolicies, onStatusSummary]);

  // Deduplicated meaningful timeline steps for clean Manus-style scrubbing (skip bare tool.started when matching completion exists, and hide viewer connection noise)
  const displayTimelineEvents = useMemo(() => {
    const completedCallIds = new Set<string>();
    for (const ev of timelineEvents) {
      if (ev.kind === 'tool.completed' || ev.kind === 'tool.failed') {
        const cid = typeof ev.payload?.call_id === 'string' ? ev.payload.call_id : '';
        if (cid) completedCallIds.add(cid);
      }
    }
    const meaningful = timelineEvents.filter((ev) => {
      if (ev.kind === 'connection.opened' || ev.kind === 'connection.closed') return false;
      if (ev.kind === 'tool.started') {
        const cid = typeof ev.payload?.call_id === 'string' ? ev.payload.call_id : '';
        if (cid && completedCallIds.has(cid)) return false;
      }
      return true;
    });
    return meaningful.length > 0 ? meaningful : timelineEvents;
  }, [timelineEvents]);

  // Jump Computer screen to a specific step when clicked in the center chat trace (single-consumption by seq)
  useEffect(() => {
    if (!focusStep || displayTimelineEvents.length === 0) return;
    if (focusStep.seq === lastConsumedFocusSeqRef.current) return;
    let targetIdx = -1;
    if (focusStep.callId) {
      for (let i = displayTimelineEvents.length - 1; i >= 0; i -= 1) {
        if (displayTimelineEvents[i].payload?.call_id === focusStep.callId) {
          targetIdx = i;
          break;
        }
      }
    }
    if (targetIdx < 0 && focusStep.toolName) {
      for (let i = displayTimelineEvents.length - 1; i >= 0; i -= 1) {
        if (displayTimelineEvents[i].payload?.tool_name === focusStep.toolName) {
          targetIdx = i;
          break;
        }
      }
    }
    if (targetIdx >= 0) {
      lastConsumedFocusSeqRef.current = focusStep.seq;
      setFollowPolicy('pinned');
      setReplayPlaying(false);
      setReplayIndex(targetIdx);
      setViewMode('replay');
    }
  }, [focusStep, displayTimelineEvents]);

  // Real-time paced replay timeline (compact idle compression + chapters)
  const replayTimeline = useMemo(
    () =>
      buildReplayTimeline(
        displayTimelineEvents.map((ev) => ({
          event_id: ev.event_id,
          seq: ev.seq,
          kind: ev.kind,
          summary: ev.summary,
          created_at: ev.created_at,
          payload: ev.asset_id ? { ...(ev.payload ?? {}), asset_id: ev.asset_id } : ev.payload,
        })),
      ),
    [displayTimelineEvents],
  );

  // Pre-decode upcoming keyframe image during replay so crossfade transitions have zero flicker
  useEffect(() => {
    if (viewMode !== 'replay' || !sessionId || displayTimelineEvents.length === 0) return;
    const nextIds: string[] = [];
    for (let i = replayIndex + 1; i < Math.min(displayTimelineEvents.length, replayIndex + 4); i += 1) {
      const aid = displayTimelineEvents[i]?.asset_id;
      if (aid && !nextIds.includes(aid)) nextIds.push(aid);
    }
    for (const aid of nextIds) {
      const img = new Image();
      img.src = `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer/assets/${encodeURIComponent(aid)}`;
    }
  }, [viewMode, sessionId, replayIndex, displayTimelineEvents]);

  // Automatic 10s lease renewal while Human Control is active
  const activeControlLeaseIdRef = useRef<string | null>(null);
  activeControlLeaseIdRef.current = activeControlLease?.lease_id ?? null;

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
      ).then((res) => {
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
      }).catch(() => {
        if (activeSessionRef.current === targetSession && activeControlLeaseIdRef.current === leaseId) {
          setActiveControlLease(null);
          setGrantAccessMode('view');
          setActiveConnection((cur) => (cur && cur.access_mode === 'control' ? { ...cur, access_mode: 'view' } : cur));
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

  const compositeProviderMap = useMemo(() => {
    const map = new Map<string, string>();
    for (const cap of capabilities) {
      if (!attachedCapMap.has(cap.id)) continue;
      for (const provided of cap.composite_provides ?? []) {
        if (!attachedCapMap.has(provided)) {
          map.set(provided, cap.id);
        }
      }
    }
    return map;
  }, [capabilities, attachedCapMap]);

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

  // Determine best live-observable slots based on honest backend observation_features.
  // Always pick an ACTUALLY ATTACHED slot first (preferring composite `full` when attached
  // so terminal/desktop/browser share one ControlLease seamlessly), only falling back to
  // `coding` when no slots are attached yet.
  const terminalSlot = useMemo(() => {
    for (const slotName of ['full', 'coding', 'desktop', 'browser']) {
      if (obsBySlot[slotName]?.terminal_stream && attachedCapMap.has(slotName)) {
        return slotName;
      }
    }
    if (obsBySlot.coding?.terminal_stream && attachedCapMap.size === 0) {
      return 'coding';
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const desktopSlot = useMemo(() => {
    for (const slotName of ['full', 'desktop']) {
      const obs = obsBySlot[slotName];
      const hasDesktopSurface =
        !obs?.frame_surfaces ||
        obs.frame_surfaces.length === 0 ||
        obs.frame_surfaces.includes('desktop_display');
      if (
        attachedCapMap.has(slotName) &&
        (supportsRfb(obs) || supportsWebRtcDesktop(obs) || (obs?.frame_capture && hasDesktopSurface))
      ) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const browserSlot = useMemo(() => {
    for (const slotName of ['full', 'browser']) {
      const obs = obsBySlot[slotName];
      const hasBrowserSurface =
        !obs?.frame_surfaces ||
        obs.frame_surfaces.length === 0 ||
        obs.frame_surfaces.includes('browser_page');
      if (
        attachedCapMap.has(slotName) &&
        (supportsWebRtcBrowser(obs) || (obs?.frame_capture && hasBrowserSurface))
      ) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const liveVisualSlot = useMemo(() => {
    for (const slotName of ['full', 'desktop', 'browser']) {
      const obs = obsBySlot[slotName];
      if (attachedCapMap.has(slotName) && (supportsRfb(obs) || supportsWebRtcDesktop(obs) || supportsWebRtcBrowser(obs))) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap]);

  const frameSlot = useMemo(() => {
    if (screenMode === 'desktop' && desktopSlot) return desktopSlot;
    if (screenMode === 'browser' && browserSlot) return browserSlot;
    for (const slotName of ['full', 'desktop', 'browser']) {
      if (obsBySlot[slotName]?.frame_capture && attachedCapMap.has(slotName)) {
        return slotName;
      }
    }
    return null;
  }, [obsBySlot, attachedCapMap, screenMode, desktopSlot, browserSlot]);

  const activeFrameSurface: 'desktop_display' | 'browser_page' | 'auto' =
    screenMode === 'desktop' ? 'desktop_display' : screenMode === 'browser' ? 'browser_page' : 'auto';

  const handleCaptureFrame = useCallback(
    async (opts?: { slot?: string; surface?: 'desktop_display' | 'browser_page' | 'auto'; force?: boolean; isRetry?: boolean }) => {
      const targetSession = sessionId;
      if (!targetSession || !canExecute || isErased || !isConnected) return;
      const targetSlot = opts?.slot ?? frameSlot;
      const targetSurface = opts?.surface ?? activeFrameSurface;
      if (!targetSlot) return;
      if (opts?.force) {
        frameEtagRef.current = '';
      }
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
            slot: targetSlot,
            surface: targetSurface,
            max_width: 1280,
            format: 'webp',
            if_none_match: opts?.force ? undefined : frameEtagRef.current || undefined,
            allow_during_takeover: true,
            record: true,
          },
        });
        if (activeSessionRef.current !== targetSession) return;
        if (!res.ok) {
          const rawErr = res.error ?? `frame-${res.status}`;
          if (res.status === 429 || rawErr.includes('sandbox-rate-limited')) {
            if (!opts?.isRetry) {
              await new Promise((r) => setTimeout(r, 600));
              if (activeSessionRef.current === targetSession) {
                await handleCaptureFrame({ ...opts, isRetry: true });
              }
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
            setErrorMsg(t('workspace.computer.frameUnavailableHint'));
          } else {
            setErrorMsg(rawErr);
          }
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
    },
    [sessionId, canExecute, isErased, isConnected, csrfToken, frameSlot, activeFrameSurface, t],
  );

  // Auto-refresh frame snapshot loop (2s interval, paused while live stream is active)
  useEffect(() => {
    if (!autoRefreshFrame || !frameSlot || activeConnection || activeSurface !== 'screen') return;
    const timer = setInterval(() => {
      void handleCaptureFrame();
    }, 2000);
    return () => clearInterval(timer);
  }, [autoRefreshFrame, frameSlot, activeConnection, activeSurface, handleCaptureFrame]);

  // If the attached slot backing the active surface is detached, fall back cleanly
  useEffect(() => {
    if (screenMode === 'desktop' && !desktopSlot) {
      setScreenMode('timeline');
    } else if (screenMode === 'browser' && !browserSlot) {
      setScreenMode('timeline');
    }
  }, [screenMode, desktopSlot, browserSlot]);

  // Read-Only Real-Time Paced Replay Clock (replaces fixed 1s slideshow interval)
  useEffect(() => {
    if (!replayPlaying || replayTimeline.entries.length <= 1 || replayTimeline.totalDurationMs <= 0) return;
    const startOffset = replayTimeline.entries[Math.min(replayIndex, replayTimeline.entries.length - 1)]?.offsetMs ?? 0;
    const startedAt = performance.now();
    let rafId = 0;

    const tick = (now: number) => {
      const elapsed = (now - startedAt) * replaySpeed;
      const nextPos = startOffset + elapsed;
      if (nextPos >= replayTimeline.totalDurationMs) {
        setReplayPositionMs(replayTimeline.totalDurationMs);
        setReplayIndex(replayTimeline.entries.length - 1);
        setReplayPlaying(false);
        return;
      }
      setReplayPositionMs(nextPos);
      const entry = resolveReplayPosition(replayTimeline, nextPos);
      if (entry) {
        setReplayIndex((prev) => (prev === entry.index ? prev : entry.index));
      }
      rafId = window.requestAnimationFrame(tick);
    };

    rafId = window.requestAnimationFrame(tick);
    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, [replayPlaying, replaySpeed, replayTimeline]);

  // Auto-follow live visual screen (full -> product-rfb.v1) when agent runs visual/browser tools
  useEffect(() => {
    if (!sessionId || !canExecute || isErased || !liveAction) return;
    if (liveAction.sessionId && liveAction.sessionId !== sessionId) return;
    const shouldFollow = shouldAutoFollowVisualTool({
      followPolicy,
      activeSurface,
      viewMode,
      humanControlActive: Boolean(activeControlLease),
      toolName: liveAction.toolName,
      args: liveAction.capability ? { capability: liveAction.capability } : undefined,
    });
    if (!shouldFollow) return;
    if (liveAction.phase === 'running' && !desktopSlot && !browserSlot) {
      if (autoFollowPollRef.current.actionId !== liveAction.actionId) {
        autoFollowPollRef.current = { actionId: liveAction.actionId, attempts: 0 };
      }
      if (autoFollowPollRef.current.attempts >= 8) {
        return;
      }
      const delayMs = autoFollowPollRef.current.attempts === 0 ? 600 : 1500;
      const tmr = window.setTimeout(() => {
        if (autoFollowPollRef.current.actionId === liveAction.actionId && autoFollowPollRef.current.attempts < 8) {
          autoFollowPollRef.current.attempts += 1;
          void loadSandboxState();
        }
      }, delayMs);
      return () => {
        window.clearTimeout(tmr);
      };
    }
    const targetSlot = desktopSlot || browserSlot;
    if (!targetSlot) return;
    const targetProto = desktopSlot
      ? selectDesktopLiveProtocol(obsBySlot[desktopSlot])
      : selectBrowserLiveProtocol(obsBySlot[targetSlot]);
    if (!targetProto) return;

    const alreadyLiveOnTarget =
      activeConnection &&
      activeConnection.slot === targetSlot &&
      (activeConnection.protocol_profile === targetProto ||
        activeConnection.protocol_profile === 'product-rfb.v1');
    if (alreadyLiveOnTarget) {
      if (desktopSlot && screenMode !== 'desktop') setScreenMode('desktop');
      return;
    }
    if (autoFollowConnectInFlightRef.current || busyAction !== null) return;
    autoFollowConnectInFlightRef.current = true;
    const nextVisualMode = desktopSlot ? 'desktop' : 'browser';
    void (async () => {
      try {
        if (activeConnection) await handleDisconnectConnection();
        const ok = await handleOpenLiveConnection(targetSlot, targetProto, 'view');
        if (ok) {
          setScreenMode(nextVisualMode);
        }
      } finally {
        autoFollowConnectInFlightRef.current = false;
      }
    })();
  }, [
    sessionId,
    canExecute,
    isErased,
    liveAction,
    followPolicy,
    activeSurface,
    viewMode,
    activeControlLease,
    desktopSlot,
    browserSlot,
    obsBySlot,
    activeConnection,
    screenMode,
    busyAction,
    loadSandboxState,
  ]);

  const handleOpenLiveConnection = async (
    slot: string,
    protocolProfile: LiveProtocolProfile,
    modeOverride?: 'view' | 'control',
    leaseIdOverride?: string,
  ): Promise<boolean> => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return false;
    const sameSlotLease = activeControlLease && activeControlLease.slot === slot ? activeControlLease : null;
    const mode = modeOverride ?? (sameSlotLease ? 'control' : 'view');
    const effectiveLeaseId = leaseIdOverride ?? (mode === 'control' ? sameSlotLease?.lease_id : undefined);
    setBusyAction(`live:${protocolProfile}`);
    setErrorMsg(null);
    const res = await apiJson<{
      connection?: {
        connection_id?: string;
        protocol_profile?: LiveProtocolProfile;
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
        control_lease_id: mode === 'control' ? effectiveLeaseId : undefined,
        takeover: mode === 'control' && !effectiveLeaseId,
        auto_attach: true,
      },
    });
    if (activeSessionRef.current !== targetSession) {
      // P1-10: Revoke newly issued connection if user switched sessions while request was in flight
      const staleCid = res.ok ? res.data.connection?.connection_id : '';
      if (staleCid) {
        void apiJson(
          `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/connections/${encodeURIComponent(staleCid)}`,
          { method: 'DELETE', csrfToken },
        ).catch(() => {});
      }
      return false;
    }
    setBusyAction(null);
    if (!res.ok || !res.data.connection?.gateway_uri || !res.data.connection?.connection_ticket) {
      setErrorMsg(res.error ?? `live-connection-${res.status}`);
      return false;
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
      setGrantAccessMode('control');
    }
    return true;
  };

  const handleHotSwitchConnectionMode = async (
    conn: LiveConnectionGrant,
    nextMode: 'view' | 'control',
    opts?: { controlLeaseId?: string; takeover?: boolean; releaseLease?: boolean },
  ): Promise<boolean> => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased || !conn.connection_id) return false;
    setBusyAction(`mode:${nextMode}`);
    setErrorMsg(null);
    const res = await apiJson<{
      mode_status?: {
        connection_id?: string;
        slot?: string;
        access_mode?: 'view' | 'control';
        control_lease_id?: string;
        control_fence?: number;
      };
    }>(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/connections/${encodeURIComponent(conn.connection_id)}/mode`,
      {
        method: 'POST',
        csrfToken,
        body: {
          access_mode: nextMode,
          control_lease_id: opts?.controlLeaseId,
          control_lease_ttl_seconds: nextMode === 'control' ? 30 : undefined,
          takeover: Boolean(opts?.takeover),
          release_lease: Boolean(opts?.releaseLease),
        },
      },
    );
    if (activeSessionRef.current !== targetSession) return false;
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `live-mode-${res.status}`);
      return false;
    }
    const status = res.data.mode_status;
    const resolvedMode: 'view' | 'control' = status?.access_mode === 'control' ? 'control' : 'view';
    const resolvedSlot = status?.slot || conn.slot;
    setActiveConnection((prev) =>
      prev && prev.connection_id === conn.connection_id
        ? {
            ...prev,
            access_mode: resolvedMode,
            control_lease_id: resolvedMode === 'control' ? status?.control_lease_id : undefined,
            control_fence: status?.control_fence,
          }
        : prev,
    );
    if (resolvedMode === 'control' && status?.control_lease_id) {
      setActiveControlLease({
        lease_id: status.control_lease_id,
        slot: resolvedSlot,
        control_fence: status.control_fence,
      });
      setGrantAccessMode('control');
    } else if (resolvedMode === 'view' && opts?.releaseLease) {
      activeControlLeaseIdRef.current = null;
      setActiveControlLease(null);
      setGrantAccessMode('view');
      onControlReleased?.();
    }
    return true;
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
      // Zero-disconnect 0ms handback on active RFB stream for the same slot
      if (
        activeConnection &&
        canHotSwitchConnectionMode(activeConnection.protocol_profile) &&
        activeConnection.slot === activeControlLease.slot
      ) {
        const switched = await handleHotSwitchConnectionMode(activeConnection, 'view', {
          releaseLease: true,
        });
        if (switched) return;
      }

      setBusyAction('release-control');
      const lid = activeControlLease.lease_id;
      activeControlLeaseIdRef.current = null;
      setActiveControlLease(null);
      setGrantAccessMode('view');
      const res = await apiJson(
        `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control/${encodeURIComponent(lid)}`,
        { method: 'DELETE', csrfToken },
      );
      if (activeSessionRef.current !== targetSession) return;
      setBusyAction(null);
      if (!res.ok && res.status !== 404 && res.status !== 409) {
        setErrorMsg(res.error ?? `release-control-${res.status}`);
        return;
      }
      onControlReleased?.();
      if (activeConnection?.access_mode === 'control') {
        const prevSlot = activeConnection.slot;
        const prevProfile = activeConnection.protocol_profile;
        await handleDisconnectConnection();
        if (
          (screenMode === 'terminal' && prevProfile === 'product-terminal.v1') ||
          (screenMode === 'desktop' && (prevProfile === 'product-rfb.v1' || prevProfile === 'product-desktop.v1')) ||
          (screenMode === 'browser' && (prevProfile === 'product-browser-live.v1' || prevProfile === 'product-rfb.v1'))
        ) {
          void handleOpenLiveConnection(prevSlot, prevProfile, 'view');
        }
      }
      return;
    }

    // Zero-disconnect 0ms takeover on an already-connected RFB stream
    if (activeConnection && canHotSwitchConnectionMode(activeConnection.protocol_profile)) {
      const switched = await handleHotSwitchConnectionMode(activeConnection, 'control', {
        takeover: true,
      });
      if (switched) return;
    }

    const targetSlot =
      screenMode === 'desktop' && desktopSlot
        ? desktopSlot
        : screenMode === 'browser' && browserSlot
          ? browserSlot
          : activeConnection?.slot || terminalSlot || liveVisualSlot || 'coding';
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
    const newLeaseId = res.data.control_lease.control_lease_id;
    setActiveControlLease({
      lease_id: newLeaseId,
      slot: targetSlot,
      control_fence: res.data.control_lease.control_fence,
    });
    setGrantAccessMode('control');
    if (screenMode === 'terminal' && terminalSlot) {
      if (activeConnection) await handleDisconnectConnection();
      void handleOpenLiveConnection(terminalSlot, 'product-terminal.v1', 'control', newLeaseId);
    } else if (screenMode === 'desktop' && desktopSlot) {
      const desktopProto = selectDesktopLiveProtocol(obsBySlot[desktopSlot]);
      if (desktopProto) {
        if (activeConnection) await handleDisconnectConnection();
        void handleOpenLiveConnection(desktopSlot, desktopProto, 'control', newLeaseId);
      }
    } else if (screenMode === 'browser' && browserSlot) {
      const browserProto = selectBrowserLiveProtocol(obsBySlot[browserSlot]);
      if (browserProto) {
        if (activeConnection) await handleDisconnectConnection();
        void handleOpenLiveConnection(browserSlot, browserProto, 'control', newLeaseId);
      }
    } else if (activeConnection && activeConnection.access_mode !== 'control') {
      const prevSlot = activeConnection.slot;
      const prevProfile = activeConnection.protocol_profile;
      await handleDisconnectConnection();
      void handleOpenLiveConnection(prevSlot, prevProfile, 'control', newLeaseId);
    }
  };

  const transferControlLeaseToSlot = async (targetSlot: string): Promise<string | null> => {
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
  };

  const ensureInteractiveFullSlot = async (currentSlot: string): Promise<string | null> => {
    if (currentSlot === 'full') return 'full';
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return null;
    const res = await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/capabilities/full/ensure`,
      { method: 'POST', csrfToken, body: {} },
    );
    if (activeSessionRef.current !== targetSession) return null;
    if (!res.ok) {
      setErrorMsg(res.error ?? `ensure-full-failed-${res.status}`);
      return null;
    }
    await loadSandboxState();
    return 'full';
  };

  const handleFrameInput = async (action: FrameInputAction) => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased || !activeControlLease) return;
    if (screenMode === 'browser' && browserSlot) {
      const execSlot = await ensureInteractiveFullSlot(browserSlot);
      if (!execSlot) return;
      const payloadJson = JSON.stringify(action);
      const payloadB64 = btoa(unescape(encodeURIComponent(payloadJson)));
      const pyScript = [
        'import base64,json,os,socket,time,urllib.request',
        `act=json.loads(base64.b64decode(${JSON.stringify(payloadB64)}).decode("utf-8"))`,
        'opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))',
        'targets=json.loads(opener.open("http://127.0.0.1:9222/json/list",timeout=5).read())',
        'page=next(t for t in targets if t.get("type")=="page")',
        'path=page["webSocketDebuggerUrl"].split("127.0.0.1:9222",1)[1]',
        's=socket.create_connection(("127.0.0.1",9222),timeout=5)',
        'key=base64.b64encode(os.urandom(16)).decode()',
        's.sendall((f"GET {path} HTTP/1.1\\r\\nHost: 127.0.0.1:9222\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\nSec-WebSocket-Key: {key}\\r\\nSec-WebSocket-Version: 13\\r\\n\\r\\n").encode())',
        's.recv(4096)',
        'seq=1',
        'def send_cdp(method,params):',
        '    global seq',
        '    data=json.dumps({"id":seq,"method":method,"params":params}).encode()',
        '    seq+=1',
        '    mask=os.urandom(4)',
        '    n=len(data)',
        '    hdr=bytearray([0x81,0x80|n]) if n<126 else bytearray([0x81,0x80|126,(n>>8)&255,n&255])',
        '    hdr.extend(mask);hdr.extend(bytes(b^mask[i%4] for i,b in enumerate(data)))',
        '    s.sendall(hdr)',
        'k=act.get("kind")',
        'if k in ("click","contextmenu"):',
        '    x,y=int(act.get("x",0)),int(act.get("y",0))',
        '    btn="right" if k=="contextmenu" else "left"',
        '    send_cdp("Input.dispatchMouseEvent",{"type":"mouseMoved","x":x,"y":y})',
        '    send_cdp("Input.dispatchMouseEvent",{"type":"mousePressed","x":x,"y":y,"button":btn,"clickCount":1})',
        '    send_cdp("Input.dispatchMouseEvent",{"type":"mouseReleased","x":x,"y":y,"button":btn,"clickCount":1})',
        'elif k=="wheel":',
        '    send_cdp("Input.dispatchMouseEvent",{"type":"mouseWheel","x":int(act.get("x",0)),"y":int(act.get("y",0)),"deltaX":0,"deltaY":int(act.get("deltaY",120))})',
        'elif k=="key":',
        '    if act.get("text"):',
        '        send_cdp("Input.insertText",{"text":str(act["text"])})',
        '    elif act.get("key"):',
        '        kname=str(act["key"])',
        '        vk={"Enter":13,"Backspace":8,"Tab":9,"Escape":27,"ArrowLeft":37,"ArrowUp":38,"ArrowRight":39,"ArrowDown":40}.get(kname,0)',
        '        send_cdp("Input.dispatchKeyEvent",{"type":"keyDown","key":kname,"windowsVirtualKeyCode":vk})',
        '        send_cdp("Input.dispatchKeyEvent",{"type":"keyUp","key":kname,"windowsVirtualKeyCode":vk})',
        's.settimeout(1.5)',
        'try:',
        '    s.recv(4096)',
        'except Exception:',
        '    pass',
        's.close()',
        'time.sleep(0.55)',
      ].join('\n');
      const scriptB64 = btoa(pyScript);
      const cmd = `python3 -c "import base64;exec(base64.b64decode('${scriptB64}').decode())"`;
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/exec`, {
        method: 'POST',
        csrfToken,
        headers: { [HITL_APPROVED_HEADER]: '1' },
        body: { capability: execSlot, command: cmd, timeout_seconds: 15 },
      });
      if (activeSessionRef.current !== targetSession) return;
      if (!res.ok) {
        setErrorMsg(res.error ?? `browser-input-${res.status}`);
        return;
      }
      if (
        activeConnection?.protocol_profile !== 'product-browser-live.v1' &&
        activeConnection?.protocol_profile !== 'product-rfb.v1'
      ) {
        await handleCaptureFrame({ slot: execSlot, surface: 'browser_page', force: true });
      }
      return;
    }

    if (screenMode === 'desktop' && desktopSlot) {
      const execSlot = await ensureInteractiveFullSlot(desktopSlot);
      if (!execSlot) return;
      const payloadJson = JSON.stringify(action);
      const payloadB64 = btoa(unescape(encodeURIComponent(payloadJson)));
      const pyScript = [
        'import base64,json,os,subprocess,time',
        `act=json.loads(base64.b64decode(${JSON.stringify(payloadB64)}).decode("utf-8"))`,
        'env=dict(os.environ,DISPLAY=":99")',
        'k=act.get("kind")',
        'if k in ("click","contextmenu"):',
        '    btn="3" if k=="contextmenu" else "1"',
        '    subprocess.run(["/usr/bin/xdotool","mousemove","--sync",str(int(act.get("x",0))),str(int(act.get("y",0))),"click",btn],env=env,check=False)',
        'elif k=="wheel":',
        '    btn="5" if int(act.get("deltaY",120))>0 else "4"',
        '    subprocess.run(["/usr/bin/xdotool","mousemove","--sync",str(int(act.get("x",0))),str(int(act.get("y",0))),"click",btn],env=env,check=False)',
        'elif k=="key":',
        '    if act.get("text"):',
        '        subprocess.run(["/usr/bin/xdotool","type","--delay","12","--",str(act["text"])],env=env,check=False)',
        '    elif act.get("key"):',
        '        kmap={"Enter":"Return","Backspace":"BackSpace","Tab":"Tab","Escape":"Escape","ArrowLeft":"Left","ArrowUp":"Up","ArrowRight":"Right","ArrowDown":"Down"}',
        '        xk=kmap.get(str(act["key"]),str(act["key"]))',
        '        subprocess.run(["/usr/bin/xdotool","key",xk],env=env,check=False)',
        'time.sleep(0.45)',
      ].join('\n');
      const scriptB64 = btoa(pyScript);
      const cmd = `python3 -c "import base64;exec(base64.b64decode('${scriptB64}').decode())"`;
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/exec`, {
        method: 'POST',
        csrfToken,
        headers: { [HITL_APPROVED_HEADER]: '1' },
        body: { capability: execSlot, command: cmd, timeout_seconds: 15 },
      });
      if (activeSessionRef.current !== targetSession) return;
      if (!res.ok) {
        setErrorMsg(res.error ?? `desktop-input-${res.status}`);
        return;
      }
      await handleCaptureFrame({ slot: execSlot, surface: 'desktop_display', force: true });
    }
  };

  const handleSwitchScreenMode = async (
    nextMode: 'timeline' | 'terminal' | 'desktop' | 'browser',
    options?: { userInitiated?: boolean },
  ) => {
    if (options?.userInitiated !== false) {
      setFollowPolicy(nextMode === 'timeline' || nextMode === 'terminal' ? 'pinned' : 'auto');
    }
    setReplayPlaying(false);
    setViewMode('live');
    setErrorMsg(null);
    if (nextMode === 'timeline') {
      if (activeConnection) await handleDisconnectConnection();
      setScreenMode('timeline');
      return;
    }
    if (nextMode === 'terminal') {
      setScreenMode('terminal');
      if (terminalSlot) {
        let modeForTerm: 'view' | 'control' = 'view';
        let leaseForTerm: string | undefined;
        if (activeControlLease) {
          const transferred = await transferControlLeaseToSlot(terminalSlot);
          if (transferred) {
            modeForTerm = 'control';
            leaseForTerm = transferred;
          }
        }
        const needReconnect =
          activeConnection?.protocol_profile !== 'product-terminal.v1' ||
          activeConnection?.slot !== terminalSlot ||
          activeConnection?.access_mode !== modeForTerm;
        if (needReconnect) {
          if (activeConnection) await handleDisconnectConnection();
          await handleOpenLiveConnection(terminalSlot, 'product-terminal.v1', modeForTerm, leaseForTerm);
        }
      }
      return;
    }
    if (nextMode === 'desktop') {
      if (!desktopSlot) return;
      setScreenMode('desktop');
      let modeForDesktop: 'view' | 'control' = 'view';
      let leaseForDesktop: string | undefined;
      if (activeControlLease) {
        const transferred = await transferControlLeaseToSlot(desktopSlot);
        if (transferred) {
          modeForDesktop = 'control';
          leaseForDesktop = transferred;
        }
      }
      const desktopObs = obsBySlot[desktopSlot];
      const preferredProto = selectDesktopLiveProtocol(desktopObs);
      if (preferredProto) {
        const sameStream =
          activeConnection?.protocol_profile === preferredProto && activeConnection?.slot === desktopSlot;
        if (sameStream) {
          if (activeConnection.access_mode !== modeForDesktop && canHotSwitchConnectionMode(preferredProto)) {
            await handleHotSwitchConnectionMode(activeConnection, modeForDesktop, {
              controlLeaseId: modeForDesktop === 'control' ? leaseForDesktop : undefined,
              takeover: modeForDesktop === 'control' && !leaseForDesktop,
            });
          }
          return;
        }
        if (activeConnection) await handleDisconnectConnection();
        const ok = await handleOpenLiveConnection(desktopSlot, preferredProto, modeForDesktop, leaseForDesktop);
        if (ok) return;
        // Graceful fallback from RFB to WebRTC desktop if available
        if (preferredProto === 'product-rfb.v1' && supportsWebRtcDesktop(desktopObs)) {
          const fallbackOk = await handleOpenLiveConnection(
            desktopSlot,
            'product-desktop.v1',
            modeForDesktop,
            leaseForDesktop,
          );
          if (fallbackOk) return;
        }
      } else if (activeConnection) {
        await handleDisconnectConnection();
      }
      setLatestFrame(null);
      await handleCaptureFrame({ slot: desktopSlot, surface: 'desktop_display', force: true });
      return;
    }
    if (nextMode === 'browser') {
      if (!browserSlot) return;
      setScreenMode('browser');
      let modeForBrowser: 'view' | 'control' = 'view';
      let leaseForBrowser: string | undefined;
      if (activeControlLease) {
        const transferred = await transferControlLeaseToSlot(browserSlot);
        if (transferred) {
          modeForBrowser = 'control';
          leaseForBrowser = transferred;
        }
      }
      const browserObs = obsBySlot[browserSlot];
      const preferredProto = selectBrowserLiveProtocol(browserObs);
      if (preferredProto) {
        const sameStream =
          activeConnection?.protocol_profile === preferredProto && activeConnection?.slot === browserSlot;
        if (sameStream) {
          if (activeConnection.access_mode !== modeForBrowser && canHotSwitchConnectionMode(preferredProto)) {
            await handleHotSwitchConnectionMode(activeConnection, modeForBrowser, {
              controlLeaseId: modeForBrowser === 'control' ? leaseForBrowser : undefined,
              takeover: modeForBrowser === 'control' && !leaseForBrowser,
            });
          }
          return;
        }
        if (activeConnection) await handleDisconnectConnection();
        const ok = await handleOpenLiveConnection(
          browserSlot,
          preferredProto,
          modeForBrowser,
          leaseForBrowser,
        );
        if (ok) return;
      } else if (activeConnection) {
        await handleDisconnectConnection();
      }
      setLatestFrame(null);
      await handleCaptureFrame({ slot: browserSlot, surface: 'browser_page', force: true });
    }
  };

  const handleNavigateBrowser = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const targetSession = sessionId;
    if (!targetSession || !browserSlot || !canExecute || isErased) return;
    let normalized = browserUrlInput.trim();
    if (!normalized) return;
    if (!/^https?:\/\//i.test(normalized)) {
      normalized = `https://${normalized}`;
      setBrowserUrlInput(normalized);
    }
    try {
      const parsed = new URL(normalized);
      if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
        setErrorMsg(locale === 'zh-CN' ? '仅支持 http:// 或 https:// 网址' : 'Only http:// or https:// URLs are supported');
        return;
      }
      normalized = parsed.toString();
    } catch {
      setErrorMsg(locale === 'zh-CN' ? '请输入有效的网址' : 'Please enter a valid URL');
      return;
    }
    setNavigatingBrowser(true);
    setErrorMsg(null);
    try {
      const execSlot = await ensureInteractiveFullSlot(browserSlot);
      if (!execSlot) return;
      const urlB64 = btoa(unescape(encodeURIComponent(normalized)));
      const pyScript = [
        'import base64,json,os,socket,time,urllib.request',
        `url=base64.b64decode(${JSON.stringify(urlB64)}).decode("utf-8")`,
        'opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))',
        'targets=json.loads(opener.open("http://127.0.0.1:9222/json/list",timeout=5).read())',
        'page=next(t for t in targets if t.get("type")=="page")',
        'path=page["webSocketDebuggerUrl"].split("127.0.0.1:9222",1)[1]',
        's=socket.create_connection(("127.0.0.1",9222),timeout=5)',
        'key=base64.b64encode(os.urandom(16)).decode()',
        's.sendall((f"GET {path} HTTP/1.1\\r\\nHost: 127.0.0.1:9222\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\nSec-WebSocket-Key: {key}\\r\\nSec-WebSocket-Version: 13\\r\\n\\r\\n").encode())',
        's.recv(4096)',
        'def send_ws(sock, payload):',
        '    data=json.dumps(payload).encode()',
        '    mask=os.urandom(4)',
        '    n=len(data)',
        '    hdr=bytearray([0x81,0x80|n]) if n<126 else bytearray([0x81,0x80|126,(n>>8)&255,n&255])',
        '    hdr.extend(mask);hdr.extend(bytes(b^mask[i%4] for i,b in enumerate(data)))',
        '    sock.sendall(hdr)',
        'send_ws(s,{"id":1,"method":"Page.bringToFront"})',
        'send_ws(s,{"id":2,"method":"Page.navigate","params":{"url":url}})',
        's.settimeout(3)',
        'try:',
        '    s.recv(4096)',
        'except Exception:',
        '    pass',
        's.close()',
        'time.sleep(1.5)',
      ].join('\n');
      const scriptB64 = btoa(pyScript);
      const cmd = `python3 -c "import base64;exec(base64.b64decode('${scriptB64}').decode())"`;
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/exec`, {
        method: 'POST',
        csrfToken,
        headers: { [HITL_APPROVED_HEADER]: '1' },
        body: { capability: execSlot, command: cmd, timeout_seconds: 20 },
      });
      if (activeSessionRef.current !== targetSession) return;
      if (!res.ok) {
        setErrorMsg(res.error ?? `browser-nav-${res.status}`);
        return;
      }
      if (
        activeConnection?.protocol_profile !== 'product-browser-live.v1' &&
        activeConnection?.protocol_profile !== 'product-rfb.v1'
      ) {
        await handleCaptureFrame({ slot: execSlot, surface: 'browser_page', force: true });
      }
    } finally {
      if (activeSessionRef.current === targetSession) {
        setNavigatingBrowser(false);
      }
    }
  };

  const handleProvision = async () => {
    if (!canExecute || isErased) return;
    setBusyAction('provision');
    setErrorMsg(null);
    let targetSid = sessionId;
    try {
      if (!targetSid) {
        if (!onEnsureSession) {
          return;
        }
        const createdSid = await onEnsureSession();
        if (!createdSid) {
          return;
        }
        targetSid = createdSid;
      }
      const hasFullCap = capabilities.some((c) => c.id === 'full' && c.enabled !== false);
      const skillCaps = activeSkill?.requiredSandboxCapabilities ?? [];
      const skillCoveredByFull =
        hasFullCap &&
        (skillCaps.length === 0 || skillCaps.every((c) => c === 'coding' || c === 'browser' || c === 'desktop' || c === 'full'));
      const initialCaps = skillCoveredByFull
        ? ['full']
        : skillCaps.length > 0
          ? skillCaps
          : ['coding'];
      const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSid)}/sandbox`, {
        method: 'POST',
        csrfToken,
        body: {
          capabilities: initialCaps,
          ...(networkPolicies.length > 0 ? { network_policy_ref: selectedNetworkPolicy } : {}),
        },
      });
      if (!res.ok) {
        const rawErr = `${res.error ?? ''} ${String((res.data as Record<string, unknown> | undefined)?.detail ?? '')}`.trim();
        const friendlyErr =
          res.status === 429 || /rate-limited|instance limit|quota|memory/i.test(rawErr)
            ? locale === 'zh-CN'
              ? '当前活跃沙箱数量或内存配额已达上限，请先销毁闲置会话或沙箱后再试。'
              : 'Active sandbox capacity or memory limit reached. Destroy an idle sandbox or session and retry.'
            : res.error ?? (locale === 'zh-CN' ? `启动沙箱失败（${res.status}）` : `Failed to start sandbox (${res.status})`);
        if (activeSessionRef.current === targetSid) {
          setErrorMsg(friendlyErr);
        } else {
          onSandboxError?.(friendlyErr);
        }
        return;
      }
      onSandboxMutated?.();
      if (activeSessionRef.current === targetSid) {
        await loadSandboxState();
      }
    } catch (err) {
      const msg =
        err instanceof Error && err.message
          ? err.message
          : locale === 'zh-CN'
            ? '启动沙箱时网络请求失败，请重试。'
            : 'Network error while provisioning sandbox. Please retry.';
      if (!targetSid || activeSessionRef.current === targetSid) {
        setErrorMsg(msg);
      } else {
        onSandboxError?.(msg);
      }
    } finally {
      setBusyAction(null);
    }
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
      const detail =
        res.data && typeof (res.data as Record<string, unknown>).detail === 'string'
          ? String((res.data as Record<string, unknown>).detail)
          : '';
      setErrorMsg(detail ? `${res.error ?? `ensure-${capId}-failed-${res.status}`}: ${detail}` : (res.error ?? `ensure-${capId}-failed-${res.status}`));
      return;
    }
    await loadSandboxState();
    if (capId === 'desktop' || capId === 'full') {
      setShowEnvDrawer(false);
      if (activeConnection) {
        await handleDisconnectConnection();
      }
      setScreenMode('desktop');
      setLatestFrame(null);
      void handleCaptureFrame({ slot: capId, surface: 'desktop_display', force: true });
    } else if (capId === 'browser') {
      setShowEnvDrawer(false);
      if (activeConnection) {
        await handleDisconnectConnection();
      }
      setScreenMode('browser');
      setLatestFrame(null);
      void handleCaptureFrame({ slot: 'browser', surface: 'browser_page', force: true });
    }
  };

  const handleDetachCapability = async (capId: string) => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return;
    setBusyAction(`detach:${capId}`);
    setErrorMsg(null);
    const res = await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/capabilities/${encodeURIComponent(capId)}`,
      {
        method: 'DELETE',
        csrfToken,
      },
    );
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok) {
      setErrorMsg(res.error ?? `detach-${capId}-failed-${res.status}`);
      return;
    }
    if (activeConnection?.slot === capId) {
      setActiveConnection(null);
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
    setScreenMode('timeline');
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
    const maxBytesParam = shouldRequestLargePreview(entry.path) ? `&max_bytes=${MAX_BINARY_PREVIEW_BYTES}` : '';
    const res = await apiJson<{ file?: SandboxFilePreview }>(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files/content?path=${encodeURIComponent(entry.path)}${maxBytesParam}`,
    );
    if (activeSessionRef.current !== targetSession) return;
    setBusyAction(null);
    if (!res.ok || !res.data.file) {
      setErrorMsg(res.error ?? `read-file-${res.status}`);
      return;
    }
    setFilePreview(res.data.file);
  };

  const handleSaveFilePreview = async (
    filePath: string,
    nextContent: string,
  ): Promise<{ ok: boolean; error?: string }> => {
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) {
      return { ok: false, error: 'sandbox-session-readonly' };
    }
    const nextB64 = utf8ToBase64(nextContent);
    const res = await apiJson(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files`, {
      method: 'POST',
      csrfToken,
      headers: { [HITL_APPROVED_HEADER]: '1' },
      body: { path: filePath, content_base64: nextB64 },
    });
    if (activeSessionRef.current !== targetSession) {
      return { ok: false, error: 'session-changed' };
    }
    if (!res.ok) {
      const err = res.error ?? `save-file-${res.status}`;
      setErrorMsg(err);
      return { ok: false, error: err };
    }
    setErrorMsg(null);
    setFilePreview({
      path: filePath,
      size: utf8ByteLength(nextContent),
      truncated: false,
      is_text: true,
      content: nextContent,
      content_base64: nextB64,
    });
    await loadFiles(currentDir);
    return { ok: true };
  };

  const handleDownloadPreview = () => {
    if (!filePreview || !canDownloadPreview(filePreview)) return;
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
    setUploadStatus(null);
    setBusyAction('upload');
    setErrorMsg(null);
    try {
      const active = () => activeSessionRef.current === targetSession;
      const root = '/api/tenant/agent/sessions/' + encodeURIComponent(targetSession) + '/uploads';
      const send = async (suffix: string, body: object, method: 'POST' | 'DELETE' = 'POST') => {
        const res = await apiJson(root + suffix, {
          method, csrfToken, headers: { [HITL_APPROVED_HEADER]: '1' }, body,
        });
        if (res.status >= 500) throw new TypeError(res.error ?? 'upload-transport-error');
        if (!res.ok) throw new Error(res.error ?? 'upload-failed');
        return res.data;
      };
      let receipt = await transferUpload(file, send, active);
      if (!active()) return;
      const targetDir = '/mnt/user-data/uploads';
      setCurrentDir(targetDir);
      await loadFiles(targetDir);
      await loadSandboxState();
      for (let i = 0; i < 20 && active() && receipt.conversion === 'pending'; i++) {
        await new Promise(resolve => setTimeout(resolve, 1000));
        if (!active()) return;
        receipt = await send('/' + receipt.upload_id + '/complete', {});
      }
      if (active() && receipt.companion) await loadFiles(targetDir);
      if (active()) {
        const zh = locale === 'zh-CN';
        const labels: Record<string, string> = {
          success: zh ? '已生成 Markdown 伴生文件。' : 'Markdown companion ready.',
          partial: zh ? '已生成部分文本，请对照原件。' : 'Partial extraction. Check the original.',
          pending: zh ? '原件已上传，转换仍在进行。' : 'Uploaded. Conversion still pending.',
          unsupported: zh ? '原件已上传，当前不支持此格式的转换。' : 'Uploaded. Conversion unavailable for this format.',
          failed: t('workspace.sandbox.conversionFailed'),
        };
        setUploadStatus({ session: targetSession, text: labels[String(receipt.conversion)] ?? labels.failed });
      }
    } catch (error) {
      if (activeSessionRef.current === targetSession) setErrorMsg(error instanceof Error ? error.message : 'upload-failed');
    } finally {
      if (activeSessionRef.current === targetSession) {
        setBusyAction(null);
      }
    }
  };

  const canGoUp = SANDBOX_ROOTS.every((r) => r.path !== currentDir) && currentDir.startsWith('/mnt/user-data/');
  const canHumanControl = Boolean(
    isConnected &&
      sessionId &&
      !isErased &&
      canExecute &&
      Object.values(obsBySlot).some((f) => Boolean(f.human_control)),
  );

  const humanizeTimelineEvent = useCallback(
    (ev: ComputerTimelineEvent) => {
      const payload = ev.payload ?? {};
      const toolName = typeof payload.tool_name === 'string' ? payload.tool_name : '';
      const isZh = locale === 'zh-CN';
      if (toolName) {
        const displayName = getToolDisplayName(toolName, locale);
        if (ev.kind === 'tool.started') {
          return {
            title: isZh ? `开始：${displayName}` : `Started: ${displayName}`,
            summary: ev.summary || (isZh ? '正在执行…' : 'Running...'),
            detailText: undefined as string | undefined,
            isError: false,
          };
        }
        const outObj = payload.output ?? payload;
        const formatted = formatToolResultHuman(toolName, outObj, locale);
        return {
          title: displayName,
          summary: formatted.summary,
          detailText: formatted.detailText,
          isError: formatted.status === 'error' || ev.kind.includes('failed') || ev.kind.includes('blocked'),
        };
      }
      if (ev.kind === 'plan.updated') {
        const steps = Array.isArray(payload.steps) ? (payload.steps as Array<{ status?: string }>) : [];
        const rev = typeof payload.revision === 'number' ? payload.revision : undefined;
        const doneCount = steps.filter((s) => s.status === 'done' || s.status === 'skipped').length;
        const summary =
          steps.length > 0
            ? isZh
              ? `已更新执行计划${rev && rev > 1 ? `（动态调整 v${rev}）` : ''} · 已完成 ${doneCount}/${steps.length} 步`
              : `Updated execution plan${rev && rev > 1 ? ` (adapted v${rev})` : ''} · ${doneCount}/${steps.length} done`
            : isZh
              ? '已更新自主执行计划'
              : 'Updated execution plan';
        return {
          title: isZh ? '更新执行计划' : 'Updated Plan',
          summary,
          detailText: undefined as string | undefined,
          isError: false,
        };
      }
      const kindMap: Record<string, [string, string]> = {
        'plan.updated': ['更新执行计划', 'Updated Plan'],
        'frame.captured': ['捕获实时画面', 'Captured Screen'],
        'control.acquired': ['人工接管控制', 'Human Takeover'],
        'control.released': ['交还控制权给 AI', 'Released to AI'],
        'loop.warning': ['循环检测提醒', 'Loop Warning'],
        'loop.blocked': ['循环保护拦截', 'Loop Blocked'],
      };
      const mapped = kindMap[ev.kind];
      return {
        title: mapped ? (isZh ? mapped[0] : mapped[1]) : ev.summary || ev.kind,
        summary: mapped ? (isZh ? mapped[0] : mapped[1]) : ev.summary || ev.kind,
        detailText: undefined as string | undefined,
        isError: ev.kind.includes('failed') || ev.kind.includes('blocked'),
      };
    },
    [locale],
  );

  const openSandboxFileInExplorer = useCallback(
    async (filePath: string) => {
      if (!filePath || !filePath.startsWith('/mnt/user-data/')) return;
      const dir = filePath.split('/').slice(0, -1).join('/') || '/mnt/user-data/workspace';
      setCurrentDir(dir);
      onRequestSurfaceChange?.('files');
      await loadFiles(dir);
      await handleOpenFile({
        name: filePath.split('/').pop() || filePath,
        path: filePath,
        is_dir: false,
        size: 0,
      });
    },
    [loadFiles, onRequestSurfaceChange],
  );

  const effectiveIdx =
    displayTimelineEvents.length === 0
      ? 0
      : viewMode === 'live'
        ? displayTimelineEvents.length - 1
        : Math.min(replayIndex, displayTimelineEvents.length - 1);
  const displayedEvent = displayTimelineEvents[effectiveIdx] ?? null;
  const displayedKeyframeAssetId = useMemo(() => {
    for (let i = effectiveIdx; i >= 0; i -= 1) {
      const aid = displayTimelineEvents[i]?.asset_id;
      if (aid) return aid;
    }
    return null;
  }, [displayTimelineEvents, effectiveIdx]);

  const displayedFormatted = useMemo(
    () => (displayedEvent ? humanizeTimelineEvent(displayedEvent) : null),
    [displayedEvent, humanizeTimelineEvent],
  );

  const displayedArgs = useMemo(() => {
    const args = displayedEvent?.payload?.args;
    return args && typeof args === 'object' && !Array.isArray(args)
      ? (args as Record<string, unknown>)
      : null;
  }, [displayedEvent]);

  const displayedFilePath = useMemo(() => {
    const p =
      (typeof displayedArgs?.path === 'string' ? displayedArgs.path : '') ||
      (typeof displayedEvent?.payload?.output === 'object' &&
      displayedEvent?.payload?.output !== null &&
      typeof (displayedEvent.payload.output as Record<string, unknown>).path === 'string'
        ? String((displayedEvent.payload.output as Record<string, unknown>).path)
        : '');
    return p.startsWith('/mnt/user-data/') ? p : '';
  }, [displayedArgs, displayedEvent]);

  const displayedPlan = useMemo(() => {
    const p = displayedEvent?.payload;
    if (!p || typeof p !== 'object') return null;
    const rawPlan =
      Array.isArray(p.steps)
        ? p
        : typeof p.output === 'object' && p.output !== null && Array.isArray((p.output as Record<string, unknown>).steps)
          ? (p.output as Record<string, unknown>)
          : typeof p.output === 'object' &&
              p.output !== null &&
              typeof (p.output as Record<string, unknown>).plan === 'object' &&
              (p.output as Record<string, unknown>).plan !== null
            ? ((p.output as Record<string, unknown>).plan as Record<string, unknown>)
            : null;
    if (!rawPlan || !Array.isArray(rawPlan.steps) || rawPlan.steps.length === 0) return null;
    return {
      goal: typeof rawPlan.goal === 'string' ? rawPlan.goal : '',
      revision: typeof rawPlan.revision === 'number' ? rawPlan.revision : undefined,
      revisionReason: typeof rawPlan.revision_reason === 'string' ? rawPlan.revision_reason : '',
      steps: rawPlan.steps as Array<{ id?: string; title?: string; status?: string; notes?: string }>,
    };
  }, [displayedEvent]);

  return (
    <div className="relative flex h-full min-h-0 flex-col text-xs">
      <SandboxConnectionBar
        sessionId={sessionId}
        csrfToken={csrfToken}
        canExecute={canExecute}
        isErased={isErased}
        onBindingChanged={() => void loadSandboxState()}
      />
      {uploadStatus?.session === sessionId && uploadStatus && <p role="status" className="text-xs">{uploadStatus.text}</p>}
      {errorMsg && (
        <div className="shrink-0 border-b border-border/60 px-3 py-2">
          <Alert variant="destructive" className="relative py-1.5 pr-7">
            <AlertCircle className="size-3.5" />
            <AlertDescription>{errorMsg}</AlertDescription>
            <button
              type="button"
              onClick={() => setErrorMsg(null)}
              aria-label="Dismiss"
              className="absolute right-1.5 top-1.5 rounded p-0.5 text-destructive/80 hover:bg-destructive/15 hover:text-destructive"
            >
              <X className="size-3" />
            </button>
          </Alert>
        </div>
      )}

      {/* Human Control Active Banner */}
      {activeControlLease && (
        <div className="flex shrink-0 items-center justify-between gap-2 border-b border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-[11px] text-amber-900 dark:text-amber-200">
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

      {/* Floating Environment & Composable Capability Slots Popover (zero layout shift on sandbox viewport) */}
      {showEnvDrawer && isConnected && (
        <div
          ref={envPopoverRef}
          role="dialog"
          aria-label={t('workspace.sandbox.capabilitiesTitle')}
          className="absolute right-2.5 top-2 z-40 w-[min(320px,calc(100%-20px))] max-h-[calc(100%-16px)] space-y-2.5 overflow-y-auto rounded-xl border border-border/90 bg-popover/95 p-3 text-popover-foreground shadow-2xl backdrop-blur-md"
        >
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-1.5">
              <span className="truncate text-xs font-semibold text-foreground">
                {t('workspace.sandbox.capabilitiesTitle')}
              </span>
              {attached && (
                <span
                  className={cn(
                    'inline-flex shrink-0 items-center gap-1 rounded-full border px-1.5 py-0.5 text-[9.5px] font-medium',
                    workspace?.network_policy_ref
                      ? 'border-sky-500/35 bg-sky-500/10 text-sky-600 dark:text-sky-300'
                      : 'border-border bg-muted/60 text-muted-foreground',
                  )}
                >
                  {workspace?.network_policy_ref ? (
                    <>
                      <Globe className="size-2.5" />
                      {workspace.network_policy_ref}
                    </>
                  ) : (
                    <>
                      <WifiOff className="size-2.5" />
                      {t('workspace.sandbox.netModeOffline')}
                    </>
                  )}
                </span>
              )}
            </div>
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              className="size-6 shrink-0"
              onClick={() => setShowEnvDrawer(false)}
            >
              <X className="size-3.5" />
            </Button>
          </div>

          <div className="space-y-1.5">
            {displayCapabilities.map((cap) => {
              const slot = attachedCapMap.get(cap.id);
              const providedBy = !slot ? compositeProviderMap.get(cap.id) : undefined;
              const needed = requiredCaps.has(cap.id);
              const canDetachSlot = Boolean(slot && cap.id !== 'coding' && sessionId && !isErased && canExecute);
              const isBusyThis = busyAction === `cap:${cap.id}` || busyAction === `detach:${cap.id}`;
              const CapIcon =
                cap.id === 'coding'
                  ? SquareTerminal
                  : cap.id === 'browser'
                    ? Globe
                    : cap.id === 'desktop'
                      ? Monitor
                      : cap.id === 'full'
                        ? Layers2
                        : Box;
              return (
                <div
                  key={cap.id}
                  className={cn(
                    'flex items-center justify-between gap-2 rounded-lg border px-2.5 py-2 transition-colors',
                    slot || providedBy
                      ? 'border-emerald-500/30 bg-emerald-500/[0.06]'
                      : needed
                        ? 'border-primary/35 bg-primary/5'
                        : 'border-border/80 bg-background/60',
                  )}
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <span
                      className={cn(
                        'flex size-6 shrink-0 items-center justify-center rounded-md border',
                        slot || providedBy
                          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                          : 'border-border/70 bg-muted/60 text-muted-foreground',
                      )}
                    >
                      <CapIcon className="size-3.5" />
                    </span>
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className="truncate font-mono text-[11px] font-medium text-foreground">{cap.id}</span>
                        {(slot || providedBy) && (
                          <span
                            className={cn(
                              'size-1.5 shrink-0 rounded-full',
                              slot ? 'bg-emerald-500' : 'bg-emerald-500/60',
                            )}
                          />
                        )}
                      </div>
                      {cap.description && (
                        <div className="truncate text-[10px] text-muted-foreground">{cap.description}</div>
                      )}
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    {slot && cap.id === 'coding' && (
                      <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium text-emerald-700 dark:text-emerald-300">
                        {locale === 'zh-CN' ? '基础槽位' : 'Base'}
                      </span>
                    )}
                    {providedBy && (
                      <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-medium text-emerald-700 dark:text-emerald-300">
                        {t('workspace.sandbox.providedBy', { provider: providedBy })}
                      </span>
                    )}
                    {!slot && !providedBy && sessionId && !isErased && canExecute && (
                      <Button
                        type="button"
                        variant="outline"
                        size="xs"
                        className="h-6 px-2 text-[10px]"
                        disabled={busyAction !== null}
                        onClick={() => void handleEnsureCapability(cap.id)}
                      >
                        <Plug className={cn('size-2.5', isBusyThis && 'animate-spin')} />
                        {isBusyThis ? (locale === 'zh-CN' ? '挂载中…' : 'Attaching…') : t('workspace.sandbox.attach')}
                      </Button>
                    )}
                    {canDetachSlot && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        className="h-6 px-2 text-[10px] text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                        disabled={busyAction !== null}
                        onClick={() => void handleDetachCapability(cap.id)}
                      >
                        {isBusyThis ? (locale === 'zh-CN' ? '卸载中…' : 'Detaching…') : t('workspace.sandbox.detach')}
                      </Button>
                    )}
                    {cap.web_accessible && sessionId && !isErased && canExecute && (
                      <Button
                        type="button"
                        variant="secondary"
                        size="xs"
                        className="h-6 px-2 text-[10px]"
                        disabled={busyAction !== null}
                        onClick={() => void handleIssueGrant(cap.id)}
                      >
                        {t('workspace.sandbox.grant')}
                      </Button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {grants.length > 0 && (
            <div className="space-y-1 border-t pt-2">
              {grants.map((g) => {
                const safeUrl = isSafeExternalGrantUrl(g.redeem_url);
                return (
                  <div
                    key={g.grant_id}
                    className="flex items-center justify-between gap-2 rounded-md border bg-card px-2 py-1 font-mono text-[10px]"
                  >
                    <span className="truncate font-medium text-foreground">{g.capability}</span>
                    <div className="flex shrink-0 items-center gap-1">
                      {isSafeEmbeddableGrantUrl(g.redeem_url) && (
                        <Button
                          type="button"
                          variant="outline"
                          size="xs"
                          className="h-5 px-1.5 text-[9.5px]"
                          onClick={() => setEmbeddedGrantId(g.grant_id)}
                        >
                          {t('workspace.sandbox.embedView')}
                        </Button>
                      )}
                      {safeUrl && !isSafeEmbeddableGrantUrl(g.redeem_url) && (
                        <a
                          href={safeUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex h-5 items-center gap-1 rounded border bg-background px-1.5 text-[9.5px] text-foreground hover:bg-accent"
                        >
                          <ExternalLink className="size-2.5" />
                          {t('workspace.sandbox.openView')}
                        </a>
                      )}
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        className="h-5 px-1.5 text-[9.5px] text-destructive"
                        disabled={busyAction !== null}
                        onClick={() => void handleRevokeGrant(g.grant_id)}
                      >
                        {t('workspace.sandbox.revoke')}
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {attached && sessionId && !isErased && canExecute && (
            <div className="flex items-center justify-end border-t pt-2">
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-6 px-2.5 text-[10px] text-destructive hover:bg-destructive/10 hover:text-destructive"
                disabled={busyAction !== null}
                onClick={() => void handleDestroy()}
              >
                <Trash2 className="size-2.5" />
                {t('workspace.sandbox.destroy')}
              </Button>
            </div>
          )}
        </div>
      )}

      {/* FULL-HEIGHT SCREEN SURFACE (Auto-Following Active Step + Live Interactive Terminal/Video + Docked Scrubber) */}
      <div className={cn('flex min-h-0 flex-1 flex-col', activeSurface !== 'screen' && 'hidden')}>
        <div
          className={cn(
            'relative flex min-h-0 flex-1 flex-col overflow-hidden',
            !health?.configured || (!attached && displayTimelineEvents.length === 0)
              ? 'bg-background text-foreground'
              : 'bg-zinc-950 text-zinc-100',
          )}
        >
          {!health?.configured ? (
            <Empty className="p-6">
              <div className="flex w-full max-w-sm flex-col items-center gap-4 rounded-2xl border border-border/70 bg-card/85 p-6 shadow-xs">
                <EmptyHeader>
                  <EmptyMedia variant="icon" className="mb-1 rounded-xl border border-amber-500/25 bg-amber-500/10 text-amber-500">
                    <ShieldAlert className="size-5" />
                  </EmptyMedia>
                  <EmptyTitle className="text-sm font-semibold">{t('workspace.sandbox.unconfiguredTitle')}</EmptyTitle>
                  <EmptyDescription className="text-xs leading-relaxed">
                    {t('workspace.sandbox.unconfiguredDesc')}
                  </EmptyDescription>
                </EmptyHeader>
                <code className="w-full truncate rounded-lg border bg-muted/60 px-3 py-1.5 font-mono text-[10.5px] text-muted-foreground">
                  VERONICA_SANDBOX_BASE_URL=http://127.0.0.1:8081
                </code>
              </div>
            </Empty>
          ) : !attached && displayTimelineEvents.length === 0 ? (
            <Empty className="p-6">
              <div className="flex w-full max-w-sm flex-col items-center gap-5 rounded-2xl border border-border/70 bg-card/85 p-6 shadow-xs">
                <EmptyHeader className="gap-2">
                  <div className="relative mb-1">
                    <EmptyMedia variant="icon" className="mb-0 size-11 rounded-xl border border-border/70 bg-muted/70 text-foreground">
                      <Monitor className="size-5" />
                    </EmptyMedia>
                    <span
                      className={cn(
                        'absolute -right-0.5 -bottom-0.5 size-2.5 rounded-full ring-2 ring-card',
                        isConnected ? 'bg-emerald-500' : 'bg-amber-500',
                      )}
                    />
                  </div>
                  <EmptyTitle className="text-sm font-semibold">{t('workspace.sandbox.standbyTitle')}</EmptyTitle>
                  <EmptyDescription className="text-xs leading-relaxed text-balance">
                    {isConnected
                      ? t('workspace.sandbox.standbyDesc')
                      : locale === 'zh-CN'
                        ? '沙箱服务暂不可达，请确认本地沙箱进程正在运行。'
                        : 'Sandbox service is unreachable. Verify that the sandbox server is running.'}
                  </EmptyDescription>
                </EmptyHeader>

                {isConnected && (
                  <div className="flex flex-wrap items-center justify-center gap-1.5">
                    {capabilities.some((c) => c.id === 'full' && c.enabled !== false) ? (
                      <>
                        <Badge variant="secondary" className="h-5 gap-1 px-2 text-[10.5px] font-normal">
                          <Globe className="size-3 text-sky-500" />
                          {locale === 'zh-CN' ? '浏览器与桌面 (full)' : 'Browser & Desktop (full)'}
                        </Badge>
                        <Badge variant="secondary" className="h-5 gap-1 px-2 text-[10.5px] font-normal">
                          <SquareTerminal className="size-3 text-emerald-500" />
                          {locale === 'zh-CN' ? '代码与终端' : 'Code & Terminal'}
                        </Badge>
                      </>
                    ) : (
                      <Badge variant="secondary" className="h-5 gap-1 px-2 text-[10.5px] font-normal">
                        <SquareTerminal className="size-3 text-emerald-500" />
                        {locale === 'zh-CN' ? '隔离代码环境' : 'Isolated Coding'}
                      </Badge>
                    )}
                    {selectedNetworkPolicy ? (
                      <Badge variant="outline" className="h-5 gap-1 px-2 text-[10.5px] font-normal text-muted-foreground">
                        <ShieldCheck className="size-3 text-emerald-500" />
                        {selectedNetworkPolicy}
                      </Badge>
                    ) : (
                      <Badge variant="outline" className="h-5 gap-1 px-2 text-[10.5px] font-normal text-muted-foreground">
                        <WifiOff className="size-3" />
                        {t('workspace.sandbox.netModeOffline')}
                      </Badge>
                    )}
                  </div>
                )}

                {!isErased && canExecute && (sessionId || onEnsureSession) && (
                  <EmptyContent className="w-full gap-2.5">
                    {networkPolicies.length > 0 && (
                      <div className="flex w-full items-center gap-2 text-left">
                        <span className="shrink-0 text-[11px] text-muted-foreground">
                          {t('workspace.sandbox.networkPolicyLabel')}
                        </span>
                        <NativeSelect
                          value={selectedNetworkPolicy}
                          onChange={(e) => setSelectedNetworkPolicy(e.target.value)}
                          disabled={!isConnected || busyAction !== null}
                          className="h-7 min-w-0 flex-1 text-xs"
                        >
                          <option value="">{t('workspace.sandbox.netModeOffline')}</option>
                          {networkPolicies.map((p) => {
                            const modeText =
                              p.mode === 'public_web'
                                ? t('workspace.sandbox.netModePublicWeb')
                                : t('workspace.sandbox.netModeAllowlist');
                            return (
                              <option key={p.ref} value={p.ref}>
                                {modeText} ({p.ref})
                              </option>
                            );
                          })}
                        </NativeSelect>
                      </div>
                    )}
                    <Button
                      type="button"
                      size="sm"
                      className="h-8 w-full gap-1.5 text-xs"
                      disabled={!isConnected || busyAction !== null}
                      onClick={() => void handleProvision()}
                    >
                      {busyAction === 'provision' ? (
                        <RefreshCw className="size-3.5 animate-spin" />
                      ) : (
                        <Play className="size-3.5" />
                      )}
                      {busyAction === 'provision'
                        ? locale === 'zh-CN'
                          ? '正在启动沙箱…'
                          : 'Starting sandbox…'
                        : t('workspace.sandbox.provision')}
                    </Button>
                  </EmptyContent>
                )}
              </div>
            </Empty>
          ) : (
            <>
              {/* Unified Multi-Surface Switcher Bar (switch seamlessly between 执行流 / 终端 / 桌面 / 浏览器 + Takeover) */}
              {attached && (
                <div className="@container flex shrink-0 items-center justify-between gap-1.5 border-b border-zinc-800/90 bg-zinc-900/95 px-2 py-1.5">
                  <div className="flex min-w-0 items-center gap-0.5 overflow-x-auto">
                    {displayTimelineEvents.length > 0 && (
                      <button
                        type="button"
                        onClick={() => void handleSwitchScreenMode('timeline')}
                        className={cn(
                          'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-1.5 text-[10.5px] font-medium transition-colors',
                          screenMode === 'timeline' && !activeConnection
                            ? 'bg-zinc-100 text-zinc-950'
                            : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                        )}
                      >
                        <History className="size-3.5" />
                        <span>{locale === 'zh-CN' ? '执行流' : 'Activity'}</span>
                      </button>
                    )}
                    {terminalSlot && (
                      <button
                        type="button"
                        disabled={busyAction !== null}
                        onClick={() => void handleSwitchScreenMode('terminal')}
                        title={`${locale === 'zh-CN' ? '终端' : 'Terminal'} (${terminalSlot})`}
                        className={cn(
                          'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-1.5 text-[10.5px] font-medium transition-colors disabled:opacity-50',
                          screenMode === 'terminal' || activeConnection?.protocol_profile === 'product-terminal.v1'
                            ? 'bg-zinc-100 text-zinc-950'
                            : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                        )}
                      >
                        <SquareTerminal className="size-3.5" />
                        <span>{locale === 'zh-CN' ? '终端' : 'Terminal'}</span>
                      </button>
                    )}
                    {desktopSlot && (
                      <button
                        type="button"
                        disabled={busyAction !== null}
                        onClick={() => void handleSwitchScreenMode('desktop')}
                        title={`${locale === 'zh-CN' ? '桌面' : 'Desktop'} (${desktopSlot})`}
                        className={cn(
                          'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-1.5 text-[10.5px] font-medium transition-colors disabled:opacity-50',
                          screenMode === 'desktop'
                            ? 'bg-zinc-100 text-zinc-950'
                            : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                        )}
                      >
                        <Monitor className="size-3.5" />
                        <span>{locale === 'zh-CN' ? '桌面' : 'Desktop'}</span>
                        <span className="hidden font-mono text-[9px] opacity-65 @[520px]:inline">·{desktopSlot}</span>
                      </button>
                    )}
                    {browserSlot && (
                      <button
                        type="button"
                        disabled={busyAction !== null}
                        onClick={() => void handleSwitchScreenMode('browser')}
                        title={`${locale === 'zh-CN' ? '浏览器' : 'Browser'} (${browserSlot})`}
                        className={cn(
                          'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-1.5 text-[10.5px] font-medium transition-colors disabled:opacity-50',
                          screenMode === 'browser'
                            ? 'bg-zinc-100 text-zinc-950'
                            : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                        )}
                      >
                        <Globe className="size-3.5" />
                        <span>{locale === 'zh-CN' ? '浏览器' : 'Browser'}</span>
                        <span className="hidden font-mono text-[9px] opacity-65 @[520px]:inline">·{browserSlot}</span>
                      </button>
                    )}
                  </div>

                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => {
                        setFollowPolicy((p) => {
                          const next: FollowPolicy = p === 'auto' ? 'pinned' : 'auto';
                          if (next === 'auto') {
                            setReplayPlaying(false);
                            setViewMode('live');
                          }
                          return next;
                        });
                      }}
                      title={
                        followPolicy === 'auto'
                          ? t('workspace.computer.followAutoHint')
                          : t('workspace.computer.followPinnedHint')
                      }
                      data-testid="sandbox-follow-policy-toggle"
                      className={cn(
                        'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md border px-2 text-[10px] font-medium transition-colors',
                        followPolicy === 'auto'
                          ? 'border-sky-500/40 bg-sky-500/15 text-sky-300 hover:bg-sky-500/25'
                          : 'border-zinc-700 bg-zinc-900 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200',
                      )}
                    >
                      <span
                        className={cn(
                          'size-1.5 rounded-full',
                          followPolicy === 'auto'
                            ? agentStreaming
                              ? 'animate-pulse bg-sky-400'
                              : 'bg-sky-400'
                            : 'bg-zinc-500',
                        )}
                      />
                      <span>
                        {followPolicy === 'auto'
                          ? t('workspace.computer.followAuto')
                          : t('workspace.computer.followPinned')}
                      </span>
                    </button>

                  {canHumanControl && (
                    <Button
                      type="button"
                      size="xs"
                      variant={activeControlLease ? 'secondary' : 'outline'}
                      className={cn(
                        'h-6 shrink-0 gap-1 px-2 text-[10px]',
                        activeControlLease
                          ? 'border-amber-500/50 bg-amber-500/20 text-amber-200 hover:bg-amber-500/30'
                          : 'border-zinc-700 bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
                      )}
                      disabled={busyAction !== null}
                      onClick={() => {
                        setReplayPlaying(false);
                        setViewMode('live');
                        if (!activeControlLease && screenMode === 'timeline' && !activeConnection) {
                          if (desktopSlot) {
                            const proto = selectDesktopLiveProtocol(obsBySlot[desktopSlot]);
                            setScreenMode('desktop');
                            if (proto) {
                              void handleOpenLiveConnection(desktopSlot, proto, 'control');
                              return;
                            }
                          } else if (browserSlot) {
                            const proto = selectBrowserLiveProtocol(obsBySlot[browserSlot]);
                            setScreenMode('browser');
                            if (proto) {
                              void handleOpenLiveConnection(browserSlot, proto, 'control');
                              return;
                            }
                          } else if (terminalSlot) {
                            setScreenMode('terminal');
                            void handleOpenLiveConnection(terminalSlot, 'product-terminal.v1', 'control');
                            return;
                          }
                        }
                        void handleToggleTakeover();
                      }}
                    >
                      <Hand className="size-3" />
                      {activeControlLease ? t('workspace.computer.releaseControl') : t('workspace.computer.takeOver')}
                    </Button>
                  )}
                  </div>
                </div>
              )}

              {/* Interactive Browser URL Bar (shown when viewing browser surface) */}
              {attached && screenMode === 'browser' && browserSlot && viewMode === 'live' && (
                <form
                  onSubmit={(e) => void handleNavigateBrowser(e)}
                  className="flex shrink-0 items-center gap-1.5 border-b border-zinc-800/80 bg-zinc-900/60 px-2.5 py-1.5"
                >
                  <Globe className="size-3 shrink-0 text-sky-400" />
                  <input
                    type="text"
                    value={browserUrlInput}
                    onChange={(e) => setBrowserUrlInput(e.target.value)}
                    placeholder="https://example.com"
                    disabled={navigatingBrowser || !canExecute || isErased}
                    className="h-6 min-w-0 flex-1 rounded-md border border-zinc-700 bg-zinc-950 px-2 font-mono text-[11px] text-zinc-100 placeholder:text-zinc-500 focus:border-sky-500 focus:outline-none"
                  />
                  <Button
                    type="submit"
                    size="xs"
                    variant="secondary"
                    className="h-6 shrink-0 px-2.5 text-[10px]"
                    disabled={navigatingBrowser || !canExecute || isErased}
                  >
                    {navigatingBrowser ? (
                      <RefreshCw className="size-3 animate-spin" />
                    ) : locale === 'zh-CN' ? (
                      '前往'
                    ) : (
                      'Go'
                    )}
                  </Button>
                </form>
              )}

              {/* Keep interactive live stream / desktop / browser mounted via CSS hidden when scrubbed into replay */}
              {attached &&
                (activeConnection ||
                  screenMode === 'desktop' ||
                  screenMode === 'browser' ||
                  screenMode === 'terminal' ||
                  displayTimelineEvents.length === 0) && (
                  <div className={cn('flex min-h-0 flex-1 flex-col', viewMode !== 'live' && 'hidden')}>
                    <ComputerLiveViewer
                      sessionId={sessionId}
                      activeConnection={activeConnection}
                      latestFrame={latestFrame}
                      autoRefreshFrame={autoRefreshFrame}
                      humanControlActive={Boolean(activeControlLease)}
                      capturingFrame={capturingFrame || navigatingBrowser}
                      hasFrameSlot={Boolean(frameSlot)}
                      surfaceLabel={
                        screenMode === 'desktop' && desktopSlot
                          ? `${locale === 'zh-CN' ? '实时桌面' : 'Live Desktop'} (${desktopSlot})`
                          : screenMode === 'browser' && browserSlot
                            ? `${locale === 'zh-CN' ? '实时浏览器' : 'Live Browser'} (${browserSlot})`
                            : undefined
                      }
                      busy={busyAction !== null}
                      liveAction={liveAction && (!liveAction.sessionId || liveAction.sessionId === sessionId) ? liveAction : null}
                      onOpenFile={(filePath) => void openSandboxFileInExplorer(filePath)}
                      onOpenTerminal={
                        terminalSlot ? () => void handleSwitchScreenMode('terminal') : undefined
                      }
                      onOpenVideo={(() => {
                        if (screenMode === 'desktop' && desktopSlot) {
                          const p = selectDesktopLiveProtocol(obsBySlot[desktopSlot]);
                          if (p) return () => void handleOpenLiveConnection(desktopSlot, p);
                        }
                        if (screenMode === 'browser' && browserSlot) {
                          const p = selectBrowserLiveProtocol(obsBySlot[browserSlot]);
                          if (p) return () => void handleOpenLiveConnection(browserSlot, p);
                        }
                        if (liveVisualSlot) {
                          const p =
                            selectDesktopLiveProtocol(obsBySlot[liveVisualSlot]) ??
                            selectBrowserLiveProtocol(obsBySlot[liveVisualSlot]);
                          if (p) return () => void handleOpenLiveConnection(liveVisualSlot, p);
                        }
                        return undefined;
                      })()}
                      onCaptureFrame={() => void handleCaptureFrame({ force: true })}
                      onToggleAutoFrame={() => setAutoRefreshFrame((v) => !v)}
                      onDisconnectConnection={() => void handleDisconnectConnection()}
                      onConnectionStateChange={(st) => {
                        if (st === 'revoked') {
                          void loadSandboxState();
                          return;
                        }
                        if (
                          (st === 'failed' || st === 'disconnected') &&
                          activeConnection &&
                          activeConnection.protocol_profile !== 'product-terminal.v1' &&
                          (screenMode === 'desktop' || screenMode === 'browser')
                        ) {
                          const failedConn = activeConnection;
                          const slotObs = obsBySlot[failedConn.slot];
                          void handleDisconnectConnection().then(async () => {
                            if (
                              failedConn.protocol_profile === 'product-rfb.v1' &&
                              screenMode === 'desktop' &&
                              supportsWebRtcDesktop(slotObs)
                            ) {
                              const ok = await handleOpenLiveConnection(
                                failedConn.slot,
                                'product-desktop.v1',
                                failedConn.access_mode,
                              );
                              if (ok) return;
                            }
                            await handleCaptureFrame({ force: true });
                          });
                        }
                      }}
                      onFrameInput={
                        screenMode === 'browser' || screenMode === 'desktop'
                          ? (act) => void handleFrameInput(act)
                          : undefined
                      }
                    />
                  </div>
                )}

              {/* Continuous Seekable Video Replay Stage (Phase B: <video> master clock + chapter markers) */}
              {viewMode === 'replay' &&
                replayManifest?.mode === 'video' &&
                replayManifest.segments.length > 0 && (
                  <VideoReplayPlayer
                    manifest={replayManifest}
                    autoPlay={replayPlaying}
                    initialSpeed={replaySpeed}
                    onOpenFile={(filePath) => void openSandboxFileInExplorer(filePath)}
                    onReturnToLive={() => {
                      setReplayPlaying(false);
                      setFollowPolicy('auto');
                      setViewMode('live');
                    }}
                  />
                )}

              {/* Auto-Following Active Step / Event Replay Stage (fallback when no video recording exists) */}
              {((screenMode === 'timeline' && !activeConnection && viewMode === 'live') ||
                (viewMode === 'replay' &&
                  !(replayManifest?.mode === 'video' && replayManifest.segments.length > 0))) &&
                displayedEvent &&
                displayedFormatted && (
                <div className="flex min-h-0 flex-1 flex-col overflow-hidden bg-zinc-950 text-zinc-100">
                  <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-900/80 px-3 py-1.5">
                    <div className="flex min-w-0 items-center gap-1.5 text-[10.5px]">
                      {viewMode === 'replay' ? (
                        <Badge variant="warning" className="h-4 px-1.5 text-[9px]">
                          {replayTimeline.mode === 'event_timeline'
                            ? t('workspace.computer.replayModeTimeline')
                            : t('workspace.computer.replayModeStep')}
                        </Badge>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[10px] font-medium text-emerald-400">
                          <span className="size-1.5 rounded-full bg-emerald-400" />
                          {t('workspace.computer.liveFollowBadge')}
                        </span>
                      )}
                      {viewMode === 'replay' &&
                        (replayTimeline.entries[effectiveIdx]?.compressedIdleSeconds ?? 0) > 0 && (
                          <span className="shrink-0 rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[9.5px] text-amber-300">
                            {t('workspace.computer.replaySkippedWait', {
                              sec: replayTimeline.entries[effectiveIdx]?.compressedIdleSeconds ?? 0,
                            })}
                          </span>
                        )}
                      <span className="truncate font-medium text-zinc-100">{displayedFormatted.title}</span>
                      <span className="shrink-0 font-mono text-[10px] text-zinc-500">
                        {formatEventTime(displayedEvent.created_at)}
                      </span>
                    </div>

                    <div className="flex shrink-0 items-center gap-1">
                      {displayedFilePath && (
                        <Button
                          type="button"
                          size="xs"
                          variant="ghost"
                          className="h-6 gap-1 px-2 text-[10px] text-sky-300 hover:bg-zinc-800 hover:text-sky-200"
                          onClick={() => void openSandboxFileInExplorer(displayedFilePath)}
                        >
                          <FileText className="size-3" />
                          {t('workspace.computer.openFileAction')}
                        </Button>
                      )}
                    </div>
                  </div>

                  <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3.5">
                    {displayedKeyframeAssetId && sessionId && (
                      <div className="overflow-hidden rounded-lg border border-zinc-800 bg-black">
                        <img
                          key={displayedKeyframeAssetId}
                          src={`/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer/assets/${encodeURIComponent(displayedKeyframeAssetId)}`}
                          alt={`computer-frame-${displayedKeyframeAssetId}`}
                          className="max-h-[min(60dvh,640px)] w-full object-contain transition-opacity duration-150 motion-reduce:transition-none"
                        />
                      </div>
                    )}

                    {/* Command / Code Input Block (looks like a clean terminal / editor window) */}
                    {typeof displayedArgs?.command === 'string' && displayedArgs.command.trim() && (
                      <div className="rounded-lg border border-zinc-800 bg-zinc-900/75 px-3 py-2 font-mono text-[11px] leading-relaxed">
                        <span className="mr-1.5 select-none text-emerald-400">$</span>
                        <span className="whitespace-pre-wrap break-all text-zinc-100">
                          {displayedArgs.command.trim()}
                        </span>
                      </div>
                    )}
                    {typeof displayedArgs?.code === 'string' && displayedArgs.code.trim() && (
                      <div className="overflow-hidden rounded-lg border border-zinc-800 bg-zinc-900/75">
                        <div className="border-b border-zinc-800/80 px-3 py-1 font-mono text-[10px] text-zinc-400">
                          python3
                        </div>
                        <pre className="max-h-52 overflow-auto p-3 font-mono text-[11px] leading-relaxed text-sky-200/95 whitespace-pre-wrap break-words">
                          {displayedArgs.code.trim()}
                        </pre>
                      </div>
                    )}
                    {displayedFilePath && (
                      <div className="flex items-center justify-between gap-2 rounded-lg border border-zinc-800 bg-zinc-900/75 px-3 py-1.5 font-mono text-[11px] text-zinc-300">
                        <span className="truncate">{displayedFilePath}</span>
                      </div>
                    )}

                    {/* Structured Plan Checklist Snapshot inside AI Computer */}
                    {displayedPlan && (
                      <div className="space-y-2 rounded-xl border border-zinc-800 bg-zinc-900/70 p-3">
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <span className="text-[11.5px] font-medium text-zinc-100">
                            {displayedPlan.goal || t('workspace.plan.title')}
                          </span>
                          {displayedPlan.revision && displayedPlan.revision > 1 && (
                            <span className="rounded-full border border-sky-500/40 bg-sky-500/15 px-2 py-0.5 font-mono text-[10px] text-sky-300">
                              {t('workspace.plan.adaptedBadge', { rev: displayedPlan.revision })}
                            </span>
                          )}
                        </div>
                        {displayedPlan.revisionReason && (
                          <div className="rounded-lg border border-sky-500/25 bg-sky-500/10 px-2.5 py-1.5 text-[11px] leading-snug text-sky-200/90">
                            <span className="font-medium text-sky-300">{t('workspace.plan.adaptedReasonLabel')}</span>
                            {displayedPlan.revisionReason}
                          </div>
                        )}
                        <div className="space-y-1.5 pt-0.5">
                          {displayedPlan.steps.map((st, sIdx) => {
                            const status = st.status || 'pending';
                            return (
                              <div
                                key={st.id || `plan-step-${sIdx}`}
                                className="flex items-start gap-2 rounded-lg border border-zinc-800/80 bg-black/35 px-2.5 py-1.5 text-[11px]"
                              >
                                <span
                                  className={cn(
                                    'mt-0.5 inline-flex size-4 shrink-0 items-center justify-center rounded-full font-mono text-[10px] font-semibold',
                                    status === 'done'
                                      ? 'bg-emerald-500/20 text-emerald-400'
                                      : status === 'skipped'
                                        ? 'bg-zinc-700/60 text-zinc-400'
                                        : status === 'in_progress'
                                          ? 'bg-sky-500/20 text-sky-300'
                                          : status === 'blocked'
                                            ? 'bg-amber-500/20 text-amber-300'
                                            : 'bg-zinc-800 text-zinc-400',
                                  )}
                                >
                                  {status === 'done'
                                    ? '✓'
                                    : status === 'skipped'
                                      ? '–'
                                      : status === 'in_progress'
                                        ? '●'
                                        : status === 'blocked'
                                          ? '!'
                                          : sIdx + 1}
                                </span>
                                <div className="min-w-0 flex-1">
                                  <div
                                    className={cn(
                                      'leading-snug',
                                      status === 'skipped'
                                        ? 'text-zinc-500 line-through'
                                        : status === 'done'
                                          ? 'text-zinc-200'
                                          : 'text-zinc-100',
                                    )}
                                  >
                                    {st.title || st.id}
                                  </div>
                                  {st.notes && (
                                    <div className="mt-0.5 text-[10.5px] leading-snug text-zinc-400">{st.notes}</div>
                                  )}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    {/* Clean Human Output */}
                    {!displayedPlan && (
                      <div
                        className={cn(
                          'text-xs leading-relaxed',
                          displayedFormatted.isError ? 'text-amber-300' : 'text-zinc-300',
                        )}
                      >
                        {displayedFormatted.summary}
                      </div>
                    )}
                    {!displayedPlan && displayedFormatted.detailText && (
                      <pre className="overflow-x-auto rounded-lg border border-zinc-800/90 bg-black/55 p-3 font-mono text-[11px] leading-relaxed text-zinc-200 whitespace-pre-wrap break-words">
                        {displayedFormatted.detailText}
                      </pre>
                    )}

                    {displayedEvent.payload && Object.keys(displayedEvent.payload).length > 0 && (
                      <details className="pt-1">
                        <summary className="cursor-pointer select-none text-[10px] text-zinc-500 hover:text-zinc-300">
                          {t('workspace.computer.viewRawEvent')}
                        </summary>
                        <pre className="mt-1.5 max-h-40 overflow-auto rounded-lg border border-zinc-800 bg-black/70 p-2.5 font-mono text-[10px] text-zinc-400">
                          {JSON.stringify(displayedEvent.payload, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>
                </div>
              )}

              {/* Embedded One-Time Web Gateway View (e.g. VS Code / Jupyter) */}
              {embeddedGrant && embeddedSafeUrl && (
                <div className="absolute inset-0 z-20 flex flex-col bg-zinc-950">
                  <div className="flex shrink-0 items-center justify-between gap-2 border-b border-zinc-800 bg-zinc-900 px-3 py-1.5">
                    <div className="flex min-w-0 items-center gap-1.5 font-mono text-[10.5px]">
                      <span className="size-2 animate-pulse rounded-full bg-emerald-500" />
                      <span className="truncate font-semibold text-zinc-100">{embeddedGrant.capability}</span>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      <a
                        href={embeddedSafeUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex h-6 items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-1.5 text-[10px] text-zinc-200 hover:bg-zinc-800"
                      >
                        <ExternalLink className="size-2.5" />
                      </a>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="size-6 text-zinc-300 hover:bg-zinc-800"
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
                    className="min-h-0 flex-1 w-full bg-black"
                  />
                </div>
              )}
            </>
          )}
        </div>

        {/* Docked Bottom Manus-Style Media Scrubber Bar (hidden when full VideoReplayPlayer scrubber is active) */}
        {(displayTimelineEvents.length > 0 || (replayManifest?.mode === 'video' && replayManifest.segments.length > 0)) &&
          !(viewMode === 'replay' && replayManifest?.mode === 'video' && replayManifest.segments.length > 0) && (
          <div className="relative shrink-0 border-t border-border/80 bg-card/95 px-3 py-2">
            {showTimelineList && (
              <div className="absolute right-2 bottom-full left-2 z-30 mb-1.5 max-h-56 overflow-y-auto rounded-xl border bg-popover p-1.5 shadow-xl">
                <div className="mb-1 flex items-center justify-between px-2 py-1 text-[10.5px] font-medium text-muted-foreground">
                  <span>{t('workspace.computer.timelineHistory', { count: displayTimelineEvents.length })}</span>
                  <button
                    type="button"
                    onClick={() => setShowTimelineList(false)}
                    className="cursor-pointer rounded p-0.5 hover:bg-muted hover:text-foreground"
                  >
                    <X className="size-3" />
                  </button>
                </div>
                <div className="space-y-0.5">
                  {displayTimelineEvents.map((ev, idx) => {
                    const info = humanizeTimelineEvent(ev);
                    const active = idx === effectiveIdx;
                    return (
                      <button
                        key={ev.event_id}
                        type="button"
                        onClick={() => {
                          setReplayPlaying(false);
                          setReplayIndex(idx);
                          setViewMode(idx === displayTimelineEvents.length - 1 ? 'live' : 'replay');
                          setShowTimelineList(false);
                        }}
                        className={cn(
                          'flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-left text-[11px] transition-colors',
                          active
                            ? 'bg-primary/10 font-medium text-foreground'
                            : 'text-muted-foreground hover:bg-muted/70 hover:text-foreground',
                        )}
                      >
                        <span className="truncate">
                          <span className="mr-1.5 font-mono text-[10px] opacity-60">{idx + 1}.</span>
                          {info.title}
                        </span>
                        <span className="shrink-0 font-mono text-[9.5px] opacity-65">
                          {formatEventTime(ev.created_at)}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="flex items-center gap-1.5">
              <Button
                type="button"
                size="icon-sm"
                variant="ghost"
                className="size-6"
                disabled={effectiveIdx <= 0}
                onClick={() => {
                  setFollowPolicy('pinned');
                  setReplayPlaying(false);
                  setViewMode('replay');
                  setReplayIndex(Math.max(0, effectiveIdx - 1));
                }}
              >
                <SkipBack className="size-3" />
              </Button>
              <Button
                type="button"
                size="icon-sm"
                variant={replayPlaying ? 'secondary' : 'default'}
                className="size-6"
                onClick={() => {
                  if (!replayPlaying) {
                    setFollowPolicy('pinned');
                    setViewMode('replay');
                    if (viewMode === 'live' || effectiveIdx >= displayTimelineEvents.length - 1) {
                      setReplayIndex(0);
                      setReplayPositionMs(0);
                    }
                    setReplayPlaying(true);
                  } else {
                    setReplayPlaying(false);
                  }
                }}
              >
                {replayPlaying ? <Pause className="size-3" /> : <Play className="size-3" />}
              </Button>
              <Button
                type="button"
                size="icon-sm"
                variant="ghost"
                className="size-6"
                disabled={effectiveIdx >= displayTimelineEvents.length - 1}
                onClick={() => {
                  setFollowPolicy('pinned');
                  setReplayPlaying(false);
                  const next = Math.min(displayTimelineEvents.length - 1, effectiveIdx + 1);
                  setReplayIndex(next);
                  setViewMode('replay');
                }}
              >
                <SkipForward className="size-3" />
              </Button>

              <button
                type="button"
                onClick={() => {
                  const speeds: ReplaySpeed[] = [1, 1.5, 2, 4];
                  setReplaySpeed((cur) => speeds[(speeds.indexOf(cur) + 1) % speeds.length] ?? 1);
                }}
                className="inline-flex h-5 shrink-0 cursor-pointer items-center rounded px-1 font-mono text-[10px] text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                title={locale === 'zh-CN' ? '切换回放倍速' : 'Toggle replay speed'}
                data-testid="replay-speed-btn"
              >
                {replaySpeed}x
              </button>

              <input
                type="range"
                min={0}
                max={Math.max(0, displayTimelineEvents.length - 1)}
                value={effectiveIdx}
                onChange={(e) => {
                  const nextIdx = Number(e.target.value);
                  setFollowPolicy('pinned');
                  setReplayPlaying(false);
                  setReplayIndex(nextIdx);
                  setViewMode('replay');
                }}
                className="h-1.5 min-w-0 flex-1 cursor-pointer accent-primary"
              />

              <button
                type="button"
                onClick={() => setShowTimelineList((v) => !v)}
                className="inline-flex h-5 shrink-0 cursor-pointer items-center gap-0.5 rounded px-1.5 font-mono text-[10px] text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                title={t('workspace.computer.timelineHistory', { count: displayTimelineEvents.length })}
              >
                <span>
                  {effectiveIdx + 1}/{displayTimelineEvents.length}
                </span>
                <ChevronDown className={cn('size-2.5 transition-transform', showTimelineList && 'rotate-180')} />
              </button>

              <button
                type="button"
                onClick={() => {
                  setReplayPlaying(false);
                  setFollowPolicy('auto');
                  setViewMode('live');
                  setReplayIndex(displayTimelineEvents.length - 1);
                }}
                className={cn(
                  'inline-flex h-5 shrink-0 cursor-pointer items-center gap-1 rounded-full border px-2 text-[10px] font-medium transition-colors',
                  viewMode === 'live'
                    ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-600 dark:text-emerald-300'
                    : 'border-border bg-background text-muted-foreground hover:text-foreground',
                )}
              >
                <span className={cn('size-1.5 rounded-full', viewMode === 'live' ? 'bg-emerald-500' : 'bg-muted-foreground')} />
                {viewMode === 'replay' ? t('workspace.computer.returnToLive') : t('workspace.computer.jumpToLive')}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* FULL-HEIGHT FILES SURFACE */}
      {activeSurface === 'files' && (
        <div className="flex min-h-0 flex-1 flex-col gap-2.5 overflow-hidden p-3">
          <div className="flex shrink-0 flex-wrap items-center justify-between gap-1.5">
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
                    'cursor-pointer rounded-md border px-2 py-0.5 font-mono text-[10.5px] transition-colors',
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

          <div className="flex shrink-0 items-center gap-1.5 rounded-md border bg-muted/40 px-2.5 py-1 font-mono text-[10.5px] text-muted-foreground">
            {canGoUp && (
              <button
                type="button"
                onClick={() => {
                  const parent = currentDir.split('/').slice(0, -1).join('/') || '/mnt/user-data/workspace';
                  setCurrentDir(parent);
                }}
                className="cursor-pointer rounded p-0.5 hover:bg-accent hover:text-foreground"
              >
                <ArrowUp className="size-3" />
              </button>
            )}
            <span className="truncate">{currentDir}</span>
          </div>

          <div className="flex min-h-0 flex-1 flex-col gap-2.5 overflow-hidden">
            {!isConnected ? (
              <div className="rounded-xl border border-dashed p-5 text-center text-[11px] text-muted-foreground">
                {t('workspace.sandbox.filesNeedSandbox')}
              </div>
            ) : fileEntries.length === 0 ? (
              <div className="rounded-xl border border-dashed p-5 text-center text-[11px] text-muted-foreground">
                {t('workspace.sandbox.filesEmpty')}
              </div>
            ) : (
              <div className={cn('space-y-1 overflow-y-auto', filePreview ? 'max-h-36 shrink-0' : 'min-h-0 flex-1')}>
                {fileEntries.map((entry) => (
                  <button
                    key={entry.path}
                    type="button"
                    onClick={() => void handleOpenFile(entry)}
                    className={cn(
                      'flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 text-left transition-colors',
                      filePreview?.path === entry.path
                        ? 'border-primary/40 bg-primary/10'
                        : 'border-transparent bg-card/70 hover:border-border hover:bg-accent/50',
                    )}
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
              <FilePreviewPane
                file={filePreview}
                canEdit={Boolean(isConnected && sessionId && !isErased && canExecute)}
                onSaveContent={handleSaveFilePreview}
                onDownload={handleDownloadPreview}
                onClose={() => setFilePreview(null)}
                formatBytes={formatBytes}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}
