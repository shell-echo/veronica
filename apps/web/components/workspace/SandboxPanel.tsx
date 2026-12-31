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
import {
  loadCanvasViewState,
  resolvePersistedSandboxFile,
  updatePersistedSandboxFile,
} from '@/lib/workspace/canvasViewState';
import { type FrameSurfaceTarget } from '@/lib/workspace/frameCaptureCoordinator';
import { useControlLease, type ActiveControlLease } from '@/components/workspace/useControlLease';
import { useFrameCapture } from '@/components/workspace/useFrameCapture';
import { SandboxFrameCanvas } from '@/components/workspace/SandboxFrameCanvas';
import { SandboxReplayDrawer } from '@/components/workspace/SandboxReplayDrawer';
import { apiJson } from '@/lib/studioApi';
import { toast } from '@/lib/toast';
import { HITL_APPROVED_HEADER } from '@/studio.policy';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import {
  formatToolResultHuman,
  getSemanticStepTitle,
  getToolDisplayName,
} from '@/lib/workspace/toolPresentation';
import {
  buildReplayTimeline,
  classifyActivitySurface,
  resolveReplayPosition,
  shouldAutoFollowVisualTool,
  shouldUseAdaptiveFullHeightTerminal,
  type ActivitySurface,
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
import {
  ComputerLiveViewer,
  type FrameInputAction,
  type FrameSnapshotInfo,
  type LiveConnectionGrant,
} from '@/components/workspace/ComputerLiveViewer';
import {
  ActivityStageOverlay,
  type ActivityOverlayData,
  type ActivityTerminalLogEntry,
} from '@/components/workspace/ActivityStageOverlay';
import {
  VideoReplayPlayer,
  type ComputerReplayManifest,
  type VideoReplayHeaderMeta,
  type VideoReplayRange,
  type VideoReplaySeekRequest,
} from '@/components/workspace/VideoReplayPlayer';
import {
  ReplayScrubberBar,
  ReplaySpeedMenu,
  type ScrubberHoverPreview,
  type ScrubberTaskNotch,
} from '@/components/workspace/ReplayScrubberBar';
import { SandboxFilesExplorer } from '@/components/workspace/SandboxFilesExplorer';
import {
  buildSessionTaskMarkers,
  resolveSingleStepSeekTarget,
  resolveTurnReplayScope,
  type SessionTurnMeta,
  type TurnReplayScope,
} from '@/lib/workspace/turnScope';
import { useActiveItemAutoScroll } from '@/lib/workspace/useStickyScroll';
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

export interface ComputerFocusRequest {
  sessionId: string;
  mode: 'step' | 'turn';
  callId?: string;
  callIds?: string[];
  toolName?: string;
  turnLabel?: string;
  autoPlay?: boolean;
  seq: number;
}

export interface SandboxPanelProps {
  sessionId: string;
  tenantId?: string;
  csrfToken: string;
  canExecute: boolean;
  isErased: boolean;
  activeSkill: WorkspaceSkill | null;
  refreshTrigger?: number;
  canvasViewStorageKey?: string;
  activeSurface?: 'screen' | 'files';
  onRequestSurfaceChange?: (surface: 'screen' | 'files') => void;
  showEnvDrawer?: boolean;
  onToggleEnvDrawer?: (open: boolean) => void;
  focusStep?: ComputerFocusRequest | null;
  onFocusStepConsumed?: (seq: number) => void;
  turnMetas?: readonly SessionTurnMeta[];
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
    latestFrameAssetId?: string | null;
    networkPolicyRef?: string;
    networkPolicyMode?: string;
  }) => void;
}

const DEFAULT_CAPABILITY_HINTS = ['coding'];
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

function describeComputerActivity(
  surface: ActivitySurface | 'desktop',
  isZh: boolean,
  mode: 'streaming' | 'replay' | 'idle',
): string {
  if (mode === 'replay') {
    switch (surface) {
      case 'browser':
        return isZh ? '回放 · 浏览器' : 'Replay · Browser';
      case 'shell':
        return isZh ? '回放 · 终端' : 'Replay · Terminal';
      case 'code':
        return isZh ? '回放 · 代码' : 'Replay · Code';
      case 'file':
        return isZh ? '回放 · 文件' : 'Replay · Files';
      default:
        return isZh ? '回放 · 电脑' : 'Replay · Computer';
    }
  }
  if (mode === 'streaming') {
    switch (surface) {
      case 'browser':
        return isZh ? 'Veronica 正在使用浏览器' : 'Veronica is using Browser';
      case 'shell':
        return isZh ? 'Veronica 正在使用终端' : 'Veronica is using Terminal';
      case 'code':
        return isZh ? 'Veronica 正在运行代码' : 'Veronica is running Code';
      case 'file':
        return isZh ? 'Veronica 正在编辑文件' : 'Veronica is editing Files';
      default:
        return isZh ? 'Veronica 正在使用电脑' : 'Veronica is using Computer';
    }
  }
  switch (surface) {
    case 'browser':
      return isZh ? '使用浏览器' : 'Used Browser';
    case 'shell':
      return isZh ? '使用终端' : 'Used Terminal';
    case 'code':
      return isZh ? '运行代码' : 'Ran Code';
    case 'file':
      return isZh ? '编辑文件' : 'Edited Files';
    default:
      return isZh ? '电脑活动' : 'Computer';
  }
}

export function SandboxPanel({
  sessionId,
  tenantId,
  csrfToken,
  canExecute,
  isErased,
  activeSkill,
  refreshTrigger = 0,
  canvasViewStorageKey,
  activeSurface = 'screen',
  onRequestSurfaceChange,
  showEnvDrawer: controlledEnvDrawer,
  onToggleEnvDrawer,
  focusStep,
  onFocusStepConsumed,
  turnMetas = [],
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
  const [videoReplayMeta, setVideoReplayMeta] = useState<VideoReplayHeaderMeta | null>(null);
  const [replayManifestState, setReplayManifestState] = useState<'idle' | 'loading' | 'ready' | 'error'>('idle');
  const [timelineLoaded, setTimelineLoaded] = useState(false);
  const [activeTurnScope, setActiveTurnScope] = useState<TurnReplayScope | null>(null);
  const [videoSeekReq, setVideoSeekReq] = useState<VideoReplaySeekRequest | null>(null);
  const videoSeekSeqRef = useRef(0);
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
  const setErrorMsg: React.Dispatch<React.SetStateAction<string | null>> = useCallback((action) => {
    const msg = typeof action === 'function' ? action(null) : action;
    if (msg) {
      toast.error(msg, { id: 'sandbox-panel-error' });
    }
  }, []);
  const [filesSurfaceMountedForSession, setFilesSurfaceMountedForSession] = useState<string | null>(
    activeSurface === 'files' ? (sessionId ?? '__none__') : null,
  );
  const restoredFileScopeRef = useRef<string>('');

  // Live Observation & Human Takeover state
  const [screenMode, setScreenMode] = useState<'timeline' | 'terminal' | 'desktop' | 'browser'>('timeline');
  const [followPolicy, setFollowPolicy] = useState<FollowPolicy>('auto');
  const [browserUrlInput, setBrowserUrlInput] = useState<string>('https://example.com');
  const [navigatingBrowser, setNavigatingBrowser] = useState<boolean>(false);
  const [activeConnection, setActiveConnection] = useState<LiveConnectionGrant | null>(null);
  const activeSessionRef = useRef<string | null>(sessionId);
  activeSessionRef.current = sessionId;
  const activeConnCleanupRef = useRef<{ sessionId: string; connectionId: string; csrf: string } | null>(null);
  const {
    activeControlLease,
    setActiveControlLease,
    activeControlLeaseIdRef,
    transferControlLeaseToSlot,
  } = useControlLease({
    sessionId,
    canExecute,
    isErased,
    csrfToken,
    activeSessionRef,
    activeConnCleanupRef,
    setActiveConnection,
    setGrantAccessMode,
    setErrorMsg,
  });

  // Read-Only Replay Scrubber state (real-time paced clock + continuous Seekable WebM manifest)
  const [timelineEvents, setTimelineEvents] = useState<ComputerTimelineEvent[]>([]);
  const [timelineLoading, setTimelineLoading] = useState<boolean>(false);
  const [replayManifest, setReplayManifest] = useState<ComputerReplayManifest | null>(null);
  const [replayQuery, setReplayQuery] = useState<string>('');
  const [replayIndex, setReplayIndex] = useState<number>(0);
  const [replayPlaying, setReplayPlaying] = useState<boolean>(false);
  const [replaySpeed, setReplaySpeed] = useState<ReplaySpeed>(1);
  const [replayPositionMs, setReplayPositionMs] = useState<number>(0);
  const replayPositionMsRef = useRef<number>(0);
  replayPositionMsRef.current = replayPositionMs;
  const [filesRefreshVersion, setFilesRefreshVersion] = useState<number>(0);
  const [revealFilePath, setRevealFilePath] = useState<string | null>(null);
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
  const attachedCapMap = useMemo(() => {
    const map = new Map<string, SandboxSlot>();
    for (const slot of workspace?.slots ?? []) {
      if (slot.state !== 'ready') continue;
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
    if (capabilities.length > 0) {
      return capabilities.filter((c) => c.enabled !== false);
    }
    return DEFAULT_CAPABILITY_HINTS.map((id) => ({
      id,
      web_accessible: false,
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

  const activeFrameSurface: FrameSurfaceTarget =
    screenMode === 'desktop' ? 'desktop_display' : screenMode === 'browser' ? 'browser_page' : 'auto';

  const {
    latestFrame,
    setLatestFrame,
    autoRefreshFrame,
    setAutoRefreshFrame,
    capturingFrame,
    frameEtagRef,
    frameCoordinatorRef,
    handleCaptureFrame,
    resetFrameCaptureState,
  } = useFrameCapture({
    sessionId,
    canExecute,
    isErased,
    isConnected,
    csrfToken,
    frameSlot,
    activeFrameSurface,
    activeConnection,
    activeSurface,
    activeSessionRef,
    setErrorMsg,
    frameUnavailableHint: t('workspace.computer.frameUnavailableHint'),
  });

  useEffect(() => {
    activeSessionRef.current = sessionId;
    setBusyAction(null);
    return () => {
      activeSessionRef.current = null;
      frameCoordinatorRef.current.invalidateAll();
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
        } else {
          setCapabilities([]);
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

      const frameSeqBeforeLoad = frameCoordinatorRef.current.currentSeq();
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
        setCapabilities(Array.isArray(compRes.data.capabilities) ? compRes.data.capabilities : []);
        setObsBySlot(compRes.data.observation_features_by_slot ?? {});
        if (compRes.data.sandbox) {
          setHealth(compRes.data.sandbox);
        }
        if (frameCoordinatorRef.current.canApplyHydratedFrame(sessionId, frameSeqBeforeLoad)) {
          setLatestFrame(compRes.data.computer?.latest_frame ?? null);
        }
        setActiveControlLease(compRes.data.computer?.active_control_lease ?? null);
      } else {
        setCapabilities([]);
        if (compRes.status !== 404) {
          setErrorMsg(compRes.error ?? `http-${compRes.status}`);
        }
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
        setTimelineLoaded(true);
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
        setTimelineLoaded(true);
      } finally {
        if (reqSeq === timelineSeqRef.current && activeSessionRef.current === targetSession) {
          setTimelineLoading(false);
        }
      }
    },
    [sessionId, isErased, replayQuery],
  );

  const manifestSeqRef = useRef(0);
  activeConnCleanupRef.current =
    activeConnection && sessionId && !isErased
      ? { sessionId, connectionId: activeConnection.connection_id, csrf: csrfToken }
      : null;

  const loadReplayManifest = useCallback(async () => {
    const targetSession = sessionId;
    const reqSeq = ++manifestSeqRef.current;
    if (!targetSession || isErased) {
      setReplayManifest(null);
      setReplayManifestState('ready');
      return;
    }
    setReplayManifestState((prev) => (prev === 'ready' ? 'ready' : 'loading'));
    const res = await apiJson<ComputerReplayManifest>(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/replay`,
    );
    if (reqSeq !== manifestSeqRef.current || activeSessionRef.current !== targetSession) return;
    if (res.ok && res.data && typeof res.data.mode === 'string') {
      setReplayManifest(res.data);
      setReplayManifestState('ready');
    } else {
      setReplayManifestState('error');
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

  // Reset session-scoped ephemeral viewer state on session change (and revoke leaked live connection on old session).
  // Keeps static tenant capabilities, health, and UI layout intact so task switching never flashes.
  useEffect(() => {
    manifestSeqRef.current += 1;
    setAttached(false);
    setWorkspaceId('');
    setWorkspace(null);
    setObsBySlot({});
    setGrants([]);
    setEmbeddedGrantId(null);
    setActiveConnection(null);
    setActiveControlLease(null);
    resetFrameCaptureState(sessionId);
    setTimelineEvents([]);
    setTimelineLoaded(false);
    setReplayManifest(null);
    setReplayManifestState('idle');
    setActiveTurnScope(null);
    setVideoSeekReq(null);
    setReplayIndex(0);
    setReplayPositionMs(0);
    setReplayPlaying(false);
    setViewMode('live');
    setScreenMode('timeline');
    setShowEnvDrawer(false);
    setExecOutput(null);
    setFileEntries([]);
    setFilePreview(null);
    setRevealFilePath(null);
    setErrorMsg(null);
    setUploadStatus(null);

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
      setFilesSurfaceMountedForSession(sessionId ?? '__none__');
      void loadFiles(currentDir);
    }
  }, [activeSurface, currentDir, loadFiles, sessionId]);

  // Restore last opened sandbox file in this session once the Files surface connects after reload
  useEffect(() => {
    if (activeSurface !== 'files' || !sessionId || !canvasViewStorageKey || isErased) return;
    const isConnectedNow = Boolean(health?.configured && health?.reachable);
    if (!isConnectedNow) return;
    const scopeKey = `${canvasViewStorageKey}::${sessionId}`;
    if (restoredFileScopeRef.current === scopeKey) return;
    restoredFileScopeRef.current = scopeKey;
    if (filePreview !== null) return;
    const savedPath = resolvePersistedSandboxFile(loadCanvasViewState(canvasViewStorageKey), sessionId);
    if (!savedPath) return;
    const targetSession = sessionId;
    const parentDir = savedPath.split('/').slice(0, -1).join('/') || '/mnt/user-data/workspace';
    setCurrentDir(parentDir);
    setRevealFilePath(savedPath);
    const maxBytesParam = shouldRequestLargePreview(savedPath) ? `&max_bytes=${MAX_BINARY_PREVIEW_BYTES}` : '';
    void apiJson<{ file?: SandboxFilePreview }>(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/files/content?path=${encodeURIComponent(savedPath)}${maxBytesParam}`,
    ).then((res) => {
      if (activeSessionRef.current !== targetSession) return;
      if (res.ok && res.data.file) {
        setFilePreview((cur) => cur ?? res.data.file ?? null);
      } else if (res.status === 404 || res.status === 400) {
        updatePersistedSandboxFile(canvasViewStorageKey, targetSession, null);
      }
    });
  }, [activeSurface, canvasViewStorageKey, filePreview, health?.configured, health?.reachable, isErased, sessionId]);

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
      latestFrameAssetId: latestFrame?.asset_id ?? null,
      networkPolicyRef: workspace?.network_policy_ref,
      networkPolicyMode: matched?.mode,
    });
  }, [attached, health?.configured, health?.reachable, activeControlLease, latestFrame?.asset_id, workspace?.network_policy_ref, networkPolicies, onStatusSummary]);

  // Deduplicated meaningful timeline steps for clean computer replay scrubbing (skip bare tool.started when matching completion exists, and hide viewer connection noise)
  const displayTimelineEvents = useMemo(() => {
    const completedCallIds = new Set<string>();
    for (const ev of timelineEvents) {
      if (ev.kind === 'tool.completed' || ev.kind === 'tool.failed') {
        const cid = typeof ev.payload?.call_id === 'string' ? ev.payload.call_id : '';
        if (cid) completedCallIds.add(cid);
      }
    }
    const meaningful = timelineEvents.filter((ev) => {
      if (ev.kind.startsWith('connection.')) return false;
      if (ev.kind === 'tool.started') {
        const cid = typeof ev.payload?.call_id === 'string' ? ev.payload.call_id : '';
        if (cid && completedCallIds.has(cid)) return false;
      }
      return true;
    });
    return meaningful.length > 0 ? meaningful : timelineEvents;
  }, [timelineEvents]);

  // Jump Computer screen to a specific step or bounded turn replay when clicked in center chat.
  // Parent owns pending request & clears it via onFocusStepConsumed(seq) so re-mounting never replays stale requests.
  useEffect(() => {
    if (!focusStep || focusStep.sessionId !== sessionId) return;
    if (focusStep.seq === lastConsumedFocusSeqRef.current) return;

    const hasVideoManifest = Boolean(replayManifest?.mode === 'video' && replayManifest.segments.length > 0);
    const manifestSettled = replayManifestState === 'ready' || replayManifestState === 'error';
    const chapters = hasVideoManifest ? replayManifest?.chapters ?? [] : [];

    if (focusStep.mode === 'turn') {
      const scope = resolveTurnReplayScope({
        turnLabel: focusStep.turnLabel || (locale === 'zh-CN' ? '当前任务' : 'Selected task'),
        callIds: focusStep.callIds ?? [],
        chapters,
        timelineEvents: displayTimelineEvents,
        videoDurationMs: replayManifest?.duration_ms,
      });

      // If video manifest matched directly, seek immediately; otherwise wait until both manifest & timeline settle.
      if (scope && hasVideoManifest && scope.rangeStartMs !== null && scope.rangeEndMs !== null) {
        lastConsumedFocusSeqRef.current = focusStep.seq;
        onFocusStepConsumed?.(focusStep.seq);
        setActiveTurnScope(scope);
        setFollowPolicy('pinned');
        setViewMode('replay');
        setReplayPlaying(Boolean(focusStep.autoPlay));
        setVideoSeekReq({
          offsetMs: scope.rangeStartMs,
          autoPlay: Boolean(focusStep.autoPlay),
          seq: ++videoSeekSeqRef.current,
        });
        if (scope.startEventIndex !== null) {
          setReplayIndex(scope.startEventIndex);
        }
        return;
      }

      if (!manifestSettled || !timelineLoaded) return;

      lastConsumedFocusSeqRef.current = focusStep.seq;
      onFocusStepConsumed?.(focusStep.seq);
      if (scope && scope.startEventIndex !== null) {
        setActiveTurnScope(scope);
        setFollowPolicy('pinned');
        setReplayIndex(scope.startEventIndex);
        setViewMode('replay');
        setReplayPlaying(Boolean(focusStep.autoPlay));
      }
      return;
    }

    // Single-step jump (never substitutes another turn's call with same toolName when callId is specified)
    const target = resolveSingleStepSeekTarget({
      callId: focusStep.callId,
      toolName: focusStep.toolName,
      chapters,
      timelineEvents: displayTimelineEvents,
    });

    if (hasVideoManifest && target.offsetMs !== null) {
      lastConsumedFocusSeqRef.current = focusStep.seq;
      onFocusStepConsumed?.(focusStep.seq);
      setActiveTurnScope(null);
      setFollowPolicy('pinned');
      setReplayPlaying(false);
      setViewMode('replay');
      setVideoSeekReq({
        offsetMs: target.offsetMs,
        autoPlay: false,
        seq: ++videoSeekSeqRef.current,
      });
      if (target.eventIndex !== null) {
        setReplayIndex(target.eventIndex);
      }
      return;
    }

    if (!manifestSettled || !timelineLoaded) return;

    lastConsumedFocusSeqRef.current = focusStep.seq;
    onFocusStepConsumed?.(focusStep.seq);
    if (target.eventIndex !== null) {
      setActiveTurnScope(null);
      setFollowPolicy('pinned');
      setReplayPlaying(false);
      setReplayIndex(target.eventIndex);
      setViewMode('replay');
    }
  }, [
    focusStep,
    sessionId,
    locale,
    replayManifest,
    replayManifestState,
    timelineLoaded,
    displayTimelineEvents,
    onFocusStepConsumed,
  ]);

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


  // If the attached slot backing the active surface is detached, fall back cleanly
  useEffect(() => {
    if (screenMode === 'desktop' && !desktopSlot) {
      setScreenMode('timeline');
    } else if (screenMode === 'browser' && !browserSlot) {
      setScreenMode('timeline');
    }
  }, [screenMode, desktopSlot, browserSlot]);

  // Read-Only Real-Time Paced Replay Clock (enforces bounded turn range when activeTurnScope is set)
  useEffect(() => {
    if (!replayPlaying || replayTimeline.entries.length <= 1 || replayTimeline.totalDurationMs <= 0) return;
    const boundedStartIdx =
      activeTurnScope && activeTurnScope.startEventIndex !== null
        ? Math.max(0, Math.min(activeTurnScope.startEventIndex, replayTimeline.entries.length - 1))
        : 0;
    const boundedEndIdx =
      activeTurnScope && activeTurnScope.endEventIndex !== null
        ? Math.min(activeTurnScope.endEventIndex, replayTimeline.entries.length - 1)
        : replayTimeline.entries.length - 1;
    const boundedStartMs = replayTimeline.entries[boundedStartIdx]?.offsetMs ?? 0;
    const boundedEndMs =
      replayTimeline.entries[boundedEndIdx]?.offsetMs ?? replayTimeline.totalDurationMs;
    const curPos = replayPositionMsRef.current;
    const clampedIdx = Math.max(boundedStartIdx, Math.min(replayIndex, boundedEndIdx));
    const idxOffset = replayTimeline.entries[clampedIdx]?.offsetMs ?? boundedStartMs;
    const startOffset =
      curPos >= boundedStartMs && curPos < boundedEndMs - 10 ? curPos : idxOffset;
    const startedAt = performance.now();
    let rafId = 0;

    const tick = (now: number) => {
      const elapsed = (now - startedAt) * replaySpeed;
      const nextPos = startOffset + elapsed;
      if (nextPos >= boundedEndMs) {
        setReplayPositionMs(boundedEndMs);
        setReplayIndex(boundedEndIdx);
        setReplayPlaying(false);
        return;
      }
      setReplayPositionMs(nextPos);
      const entry = resolveReplayPosition(replayTimeline, nextPos);
      if (entry) {
        const nextIdx = Math.min(entry.index, boundedEndIdx);
        setReplayIndex((prev) => (prev === nextIdx ? prev : nextIdx));
      }
      rafId = window.requestAnimationFrame(tick);
    };

    rafId = window.requestAnimationFrame(tick);
    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, [replayPlaying, replaySpeed, replayTimeline, activeTurnScope]);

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
      headers: mode === 'control' ? { [HITL_APPROVED_HEADER]: '1' } : undefined,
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
    if (nextMode === 'view' && opts?.releaseLease) {
      activeControlLeaseIdRef.current = null;
    }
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
        headers: nextMode === 'control' ? { [HITL_APPROVED_HEADER]: '1' } : undefined,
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
      const returnToActivityStream = async (keepLiveRfbView: boolean) => {
        setFollowPolicy('auto');
        setReplayPlaying(false);
        setViewMode('live');
        if (keepLiveRfbView) {
          return;
        }
        if (activeConnection) {
          await handleDisconnectConnection();
        }
        if (displayTimelineEvents.length > 0) {
          setScreenMode('timeline');
        }
      };

      // Zero-disconnect 0ms handback on active RFB stream for the same slot
      if (
        activeConnection &&
        canHotSwitchConnectionMode(activeConnection.protocol_profile) &&
        activeConnection.slot === activeControlLease.slot
      ) {
        const switched = await handleHotSwitchConnectionMode(activeConnection, 'view', {
          releaseLease: true,
        });
        if (switched) {
          // Keep seamless 0ms view-only RFB stream while agent is actively streaming;
          // otherwise return cleanly to the unified Activity Stream.
          await returnToActivityStream(Boolean(agentStreaming || displayTimelineEvents.length === 0));
          return;
        }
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
      await returnToActivityStream(false);
      return;
    }

    // Zero-disconnect 0ms takeover on an already-connected RFB stream
    if (activeConnection && canHotSwitchConnectionMode(activeConnection.protocol_profile)) {
      if (screenMode === 'timeline') {
        setScreenMode(desktopSlot ? 'desktop' : browserSlot ? 'browser' : 'desktop');
      }
      const switched = await handleHotSwitchConnectionMode(activeConnection, 'control', {
        takeover: true,
      });
      if (switched) return;
    }

    const preferredTakeoverMode: 'desktop' | 'browser' | 'terminal' =
      screenMode === 'desktop' && desktopSlot
        ? 'desktop'
        : screenMode === 'browser' && browserSlot
          ? 'browser'
          : screenMode === 'terminal' && terminalSlot
            ? 'terminal'
            : desktopSlot
              ? 'desktop'
              : browserSlot
                ? 'browser'
                : 'terminal';
    setScreenMode(preferredTakeoverMode);

    const targetSlot =
      preferredTakeoverMode === 'terminal' && terminalSlot
        ? terminalSlot
        : preferredTakeoverMode === 'desktop' && desktopSlot
          ? desktopSlot
          : preferredTakeoverMode === 'browser' && browserSlot
            ? browserSlot
            : activeConnection?.slot || terminalSlot || liveVisualSlot || 'coding';
    setBusyAction('acquire-control');
    const res = await apiJson<{
      control_lease?: { control_lease_id?: string; control_fence?: number };
    }>(`/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/computer/control`, {
      method: 'POST',
      csrfToken,
      headers: { [HITL_APPROVED_HEADER]: '1' },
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
    if (preferredTakeoverMode === 'terminal' && terminalSlot) {
      if (activeConnection) await handleDisconnectConnection();
      void handleOpenLiveConnection(terminalSlot, 'product-terminal.v1', 'control', newLeaseId);
    } else if (preferredTakeoverMode === 'desktop' && desktopSlot) {
      const desktopProto = selectDesktopLiveProtocol(obsBySlot[desktopSlot]);
      if (desktopProto) {
        if (activeConnection) await handleDisconnectConnection();
        void handleOpenLiveConnection(desktopSlot, desktopProto, 'control', newLeaseId);
      }
    } else if (preferredTakeoverMode === 'browser' && browserSlot) {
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
      frameCoordinatorRef.current.setActiveTarget(
        {
          session: sessionId ?? '',
          slot: desktopSlot,
          surface: 'desktop_display',
        },
        { explicit: true },
      );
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
      frameCoordinatorRef.current.setActiveTarget(
        {
          session: sessionId ?? '',
          slot: browserSlot,
          surface: 'browser_page',
        },
        { explicit: true },
      );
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
      // Start minimal with lightweight `coding` plus any enabled skill-required slots so
      // startup is instant and base file/exec operations remain available; heavier slots attach on demand.
      const enabledCapIds = new Set(
        capabilities.filter((c) => c.enabled !== false).map((c) => c.id),
      );
      const rawSkillCaps = activeSkill?.requiredSandboxCapabilities ?? [];
      const validSkillCaps = rawSkillCaps.filter((capId) =>
        enabledCapIds.size > 0 ? enabledCapIds.has(capId) : capId === 'coding',
      );
      const initialCaps = validSkillCaps.includes('full')
        ? Array.from(new Set(validSkillCaps))
        : Array.from(new Set(['coding', ...validSkillCaps]));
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
    const targetSession = sessionId;
    if (!targetSession || !canExecute || isErased) return;
    setBusyAction(`cap:${capId}`);
    setErrorMsg(null);
    const res = await apiJson(
      `/api/tenant/agent/sessions/${encodeURIComponent(targetSession)}/sandbox/capabilities/${encodeURIComponent(capId)}/ensure`,
      {
        method: 'POST',
        csrfToken,
        body: {},
      },
    );
    if (activeSessionRef.current !== targetSession) return;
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
    if (activeSessionRef.current !== targetSession) return;
    if (capId === 'desktop' || capId === 'full') {
      setShowEnvDrawer(false);
      if (activeConnection) {
        await handleDisconnectConnection();
        if (activeSessionRef.current !== targetSession) return;
      }
      setScreenMode('desktop');
      frameCoordinatorRef.current.setActiveTarget(
        {
          session: targetSession,
          slot: capId,
          surface: 'desktop_display',
        },
        { explicit: true },
      );
      setLatestFrame(null);
      void handleCaptureFrame({ slot: capId, surface: 'desktop_display', force: true });
    } else if (capId === 'browser') {
      setShowEnvDrawer(false);
      if (activeConnection) {
        await handleDisconnectConnection();
        if (activeSessionRef.current !== targetSession) return;
      }
      setScreenMode('browser');
      frameCoordinatorRef.current.setActiveTarget(
        {
          session: targetSession,
          slot: 'browser',
          surface: 'browser_page',
        },
        { explicit: true },
      );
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
    if (canvasViewStorageKey) {
      updatePersistedSandboxFile(canvasViewStorageKey, targetSession, res.data.file.path);
    }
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
    setFilesRefreshVersion((v) => v + 1);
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
      setRevealFilePath(targetDir);
      setFilesRefreshVersion((v) => v + 1);
      await loadFiles(targetDir);
      await loadSandboxState();
      for (let i = 0; i < 20 && active() && receipt.conversion === 'pending'; i++) {
        await new Promise(resolve => setTimeout(resolve, 1000));
        if (!active()) return;
        receipt = await send('/' + receipt.upload_id + '/complete', {});
      }
      if (active() && receipt.companion) {
        setFilesRefreshVersion((v) => v + 1);
        await loadFiles(targetDir);
      }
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
        const rawArgs =
          payload.args && typeof payload.args === 'object' && !Array.isArray(payload.args)
            ? (payload.args as Record<string, unknown>)
            : null;
        const argsHint =
          (typeof rawArgs?.command === 'string' && rawArgs.command.trim()) ||
          (typeof rawArgs?.code === 'string' && rawArgs.code.trim()) ||
          (typeof rawArgs?.path === 'string' && rawArgs.path.trim()) ||
          (typeof rawArgs?.url === 'string' && rawArgs.url.trim()) ||
          (typeof rawArgs?.query === 'string' && rawArgs.query.trim()) ||
          '';
        const outObj = payload.output ?? payload;
        const semanticName = getSemanticStepTitle(
          {
            toolName,
            argsPreview: argsHint,
            summary: ev.summary || '',
            rawPayload: outObj && typeof outObj === 'object' ? (outObj as Record<string, unknown>) : rawArgs,
          },
          locale,
        );
        const displayName = semanticName || getToolDisplayName(toolName, locale);
        if (ev.kind === 'tool.started') {
          return {
            title: isZh ? `正在执行：${displayName}` : `Running: ${displayName}`,
            summary: ev.summary || (isZh ? '正在执行…' : 'Running...'),
            detailText: undefined as string | undefined,
            isError: false,
          };
        }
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
      setRevealFilePath(filePath);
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
  const timelineListRef = useActiveItemAutoScroll<HTMLDivElement>({
    open: showTimelineList,
    activeKey:
      displayedEvent?.event_id ??
      (displayTimelineEvents.length > 0 ? String(effectiveIdx) : null),
    activeSelector: '[data-active-timeline-item="true"]',
  });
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

  const displayedOverlayActivity = useMemo<ActivityOverlayData | null>(() => {
    if (!displayedEvent || !displayedFormatted) return null;
    const payload = displayedEvent.payload ?? {};
    const toolName = typeof payload.tool_name === 'string' ? payload.tool_name : undefined;
    const surface = classifyActivitySurface(toolName, displayedEvent.kind);
    const outObj =
      typeof payload.output === 'object' && payload.output !== null
        ? (payload.output as Record<string, unknown>)
        : null;
    const exitCode =
      typeof outObj?.exit_code === 'number'
        ? outObj.exit_code
        : typeof payload.exit_code === 'number'
          ? payload.exit_code
          : null;
    const rawDetail = displayedFormatted.detailText?.trim() ?? '';
    const rawSummary = displayedFormatted.summary?.trim() ?? '';
    const rawSummaryPrefix = rawSummary.replace(/(?:\.\.\.|…)$/, '').trim();
    const summaryIsTruncatedPrefix =
      Boolean(rawSummaryPrefix) && rawDetail.startsWith(rawSummaryPrefix);
    const combinedOutput = displayedPlan
      ? undefined
      : rawDetail && (rawDetail === rawSummary || summaryIsTruncatedPrefix)
        ? rawDetail
        : rawDetail
          ? [rawSummary, rawDetail].filter(Boolean).join('\n')
          : rawSummary || undefined;
    return {
      id: displayedEvent.event_id,
      surface,
      title: displayedFormatted.title,
      status:
        displayedEvent.kind === 'tool.started' && (agentStreaming || viewMode === 'replay')
          ? 'running'
          : displayedFormatted.isError
            ? 'failed'
            : 'completed',
      command:
        typeof displayedArgs?.command === 'string' && displayedArgs.command.trim()
          ? displayedArgs.command.trim()
          : undefined,
      code:
        typeof displayedArgs?.code === 'string' && displayedArgs.code.trim()
          ? displayedArgs.code.trim()
          : undefined,
      path: displayedFilePath || undefined,
      stdout: displayedFormatted.isError ? undefined : combinedOutput,
      stderr: displayedFormatted.isError ? combinedOutput : undefined,
      exitCode,
      timeLabel: formatEventTime(displayedEvent.created_at),
    };
  }, [displayedEvent, displayedFormatted, displayedArgs, displayedFilePath, displayedPlan, agentStreaming, viewMode]);

  const sessionTaskMarkers = useMemo(
    () =>
      buildSessionTaskMarkers({
        turnMetas,
        chapters: replayManifest?.mode === 'video' ? replayManifest.chapters : [],
        timelineEvents: displayTimelineEvents,
        videoDurationMs: replayManifest?.duration_ms,
      }),
    [turnMetas, replayManifest, displayTimelineEvents],
  );

  const snapshotAssetByEventId = useMemo(() => {
    const map: Record<string, string> = {};
    let lastAsset = '';
    for (const ev of timelineEvents) {
      if (ev.asset_id) lastAsset = ev.asset_id;
      if (ev.event_id && lastAsset) {
        map[ev.event_id] = lastAsset;
      }
    }
    return map;
  }, [timelineEvents]);

  const useContinuousFallbackScrubber = replayTimeline.totalDurationMs > 0;

  const fallbackTaskNotches = useMemo<ScrubberTaskNotch[]>(() => {
    const notches: ScrubberTaskNotch[] = [];
    for (const m of sessionTaskMarkers) {
      if (m.startEventIndex === null) continue;
      const pos = useContinuousFallbackScrubber
        ? (replayTimeline.entries[m.startEventIndex]?.offsetMs ?? 0)
        : m.startEventIndex;
      notches.push({
        id: `ev-task-notch-${m.turnNumber}-${m.startEventIndex}`,
        position: pos,
        label: m.label,
        shortLabel: m.shortLabel,
      });
    }
    return notches;
  }, [sessionTaskMarkers, useContinuousFallbackScrubber, replayTimeline.entries]);

  const resolveFallbackHoverPreview = useCallback(
    (hoverVal: number): ScrubberHoverPreview | null => {
      const idx = useContinuousFallbackScrubber
        ? (resolveReplayPosition(replayTimeline, hoverVal)?.index ?? 0)
        : Math.max(0, Math.min(displayTimelineEvents.length - 1, Math.round(hoverVal)));
      const ev = displayTimelineEvents[idx];
      if (!ev) return null;
      const info = humanizeTimelineEvent(ev);
      const matchedTask = sessionTaskMarkers.find(
        (m) =>
          m.startEventIndex !== null &&
          m.endEventIndex !== null &&
          idx >= m.startEventIndex &&
          idx <= m.endEventIndex,
      );
      let assetId = ev.asset_id || (ev.event_id ? snapshotAssetByEventId[ev.event_id] : '') || '';
      if (!assetId) {
        for (let i = idx; i >= 0; i -= 1) {
          if (displayTimelineEvents[i]?.asset_id) {
            assetId = displayTimelineEvents[i].asset_id!;
            break;
          }
        }
      }
      const args =
        ev.payload?.args && typeof ev.payload.args === 'object' && !Array.isArray(ev.payload.args)
          ? (ev.payload.args as Record<string, unknown>)
          : null;
      const cmd = typeof args?.command === 'string' && args.command.trim() ? args.command.trim() : null;
      return {
        timeLabel: formatEventTime(ev.created_at) || `#${idx + 1}`,
        title: info.title,
        taskLabel: matchedTask?.shortLabel,
        snapshotUrl:
          assetId && sessionId
            ? `/api/tenant/agent/sessions/${encodeURIComponent(sessionId)}/computer/assets/${encodeURIComponent(assetId)}`
            : null,
        commandSnippet: cmd,
      };
    },
    [
      useContinuousFallbackScrubber,
      replayTimeline,
      displayTimelineEvents,
      humanizeTimelineEvent,
      sessionTaskMarkers,
      snapshotAssetByEventId,
      sessionId,
    ],
  );

  const liveTerminalLogEntries = useMemo<ActivityTerminalLogEntry[]>(() => {
    return displayTimelineEvents.slice(-24).map((ev, idx, arr) => {
      const info = humanizeTimelineEvent(ev);
      const payload = ev.payload ?? {};
      const toolName = typeof payload.tool_name === 'string' ? payload.tool_name : undefined;
      const surface = classifyActivitySurface(toolName, ev.kind);
      const args =
        payload.args && typeof payload.args === 'object' && !Array.isArray(payload.args)
          ? (payload.args as Record<string, unknown>)
          : null;
      const cmd = typeof args?.command === 'string' && args.command.trim() ? args.command.trim() : '';
      return {
        id: `${ev.event_id}-${ev.seq}`,
        timeLabel: formatEventTime(ev.created_at) || `#${ev.seq}`,
        tag: surface,
        text: cmd ? `$ ${cmd}` : info.title,
        isActive: idx === arr.length - 1,
        isError: info.isError,
      };
    });
  }, [displayTimelineEvents, humanizeTimelineEvent]);

  const activeLiveAction =
    liveAction && (!liveAction.sessionId || liveAction.sessionId === sessionId) ? liveAction : null;
  const isVideoReplayActive = Boolean(
    viewMode === 'replay' && replayManifest?.mode === 'video' && replayManifest.segments.length > 0,
  );
  const stageHeaderStatus = useMemo(() => {
    const isZh = locale === 'zh-CN';
    if (isVideoReplayActive) {
      return {
        primary: describeComputerActivity(videoReplayMeta?.surface ?? 'browser', isZh, 'replay'),
        detail: videoReplayMeta?.title ?? '',
        clock: videoReplayMeta?.clockText ?? '',
        isReplay: true,
      };
    }
    if (viewMode === 'live' && activeLiveAction) {
      return {
        primary: describeComputerActivity(activeLiveAction.surface, isZh, agentStreaming ? 'streaming' : 'idle'),
        detail: activeLiveAction.command || activeLiveAction.label || '',
        clock: '',
        isReplay: false,
      };
    }
    if (displayedOverlayActivity && displayedEvent) {
      const detail =
        displayedOverlayActivity.command ||
        displayedOverlayActivity.path ||
        displayedOverlayActivity.title ||
        '';
      const statusMode = viewMode === 'replay' ? 'replay' : agentStreaming ? 'streaming' : 'idle';
      return {
        primary: describeComputerActivity(displayedOverlayActivity.surface, isZh, statusMode),
        detail,
        clock: formatEventTime(displayedEvent.created_at),
        isReplay: viewMode === 'replay',
      };
    }
    return {
      primary: isZh ? '电脑已就绪' : 'Computer ready',
      detail: isZh ? '等待任务执行' : 'Waiting for task activity',
      clock: '',
      isReplay: false,
    };
  }, [locale, isVideoReplayActive, videoReplayMeta, viewMode, activeLiveAction, agentStreaming, displayedOverlayActivity, displayedEvent]);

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
                  : cap.id === 'office'
                    ? FileText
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
                    {!slot && !providedBy && capabilities.length > 0 && cap.enabled !== false && sessionId && !isErased && canExecute && (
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
            !health?.configured || (!attached && displayTimelineEvents.length === 0 && !loading && timelineLoaded)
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
          ) : !attached && displayTimelineEvents.length === 0 && (loading || !timelineLoaded) && Boolean(sessionId && !isErased) ? (
            <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-2 bg-zinc-950 text-zinc-400">
              <RefreshCw className="size-4 animate-spin text-zinc-500" />
              <span className="text-[11px]">
                {locale === 'zh-CN' ? '正在同步当前任务电脑状态…' : 'Syncing task computer state…'}
              </span>
            </div>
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
                          <Globe className="size-3 text-muted-foreground" />
                          {locale === 'zh-CN' ? '浏览器与桌面 (full)' : 'Browser & Desktop (full)'}
                        </Badge>
                        <Badge variant="secondary" className="h-5 gap-1 px-2 text-[10.5px] font-normal">
                          <SquareTerminal className="size-3 text-muted-foreground" />
                          {locale === 'zh-CN' ? '代码与终端' : 'Code & Terminal'}
                        </Badge>
                      </>
                    ) : (
                      <Badge variant="secondary" className="h-5 gap-1 px-2 text-[10.5px] font-normal">
                        <SquareTerminal className="size-3 text-muted-foreground" />
                        {locale === 'zh-CN' ? '隔离代码环境' : 'Isolated Coding'}
                      </Badge>
                    )}
                    {selectedNetworkPolicy ? (
                      <Badge variant="outline" className="h-5 gap-1 px-2 text-[10.5px] font-normal text-muted-foreground">
                        <ShieldCheck className="size-3 text-muted-foreground" />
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
              {/* Single Unified Stage Bar (Row 2): Dynamic natural-language status in normal mode; Desktop / Browser / Terminal only during active Human Takeover */}
              {attached && (
                <div className="@container flex h-9 shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-950/95 px-3">
                  <div className="flex min-w-0 flex-1 items-center gap-2 overflow-hidden">
                    {!activeControlLease ? (
                      <div className="flex min-w-0 items-center gap-2 text-[11.5px]">
                        <span
                          className={cn(
                            'size-1.5 shrink-0 rounded-full',
                            stageHeaderStatus.isReplay
                              ? 'bg-amber-400'
                              : agentStreaming
                                ? 'animate-pulse bg-emerald-400'
                                : 'bg-emerald-500/80',
                          )}
                        />
                        <span className="shrink-0 whitespace-nowrap font-medium text-zinc-200">
                          {stageHeaderStatus.primary}
                        </span>
                        {stageHeaderStatus.detail && (
                          <span className="truncate text-[11px] text-zinc-400" title={stageHeaderStatus.detail}>
                            {stageHeaderStatus.detail}
                          </span>
                        )}
                      </div>
                    ) : (
                      <div className="flex min-w-0 items-center gap-0.5 overflow-x-auto">
                        {desktopSlot && (
                          <button
                            type="button"
                            disabled={busyAction !== null}
                            onClick={() => void handleSwitchScreenMode('desktop')}
                            className={cn(
                              'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-2 text-[10.5px] font-medium transition-colors disabled:opacity-50',
                              screenMode === 'desktop'
                                ? 'bg-zinc-100 text-zinc-950'
                                : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                            )}
                          >
                            <Monitor className="size-3.5" />
                            <span>{locale === 'zh-CN' ? '桌面' : 'Desktop'}</span>
                          </button>
                        )}
                        {browserSlot && (
                          <button
                            type="button"
                            disabled={busyAction !== null}
                            onClick={() => void handleSwitchScreenMode('browser')}
                            className={cn(
                              'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-2 text-[10.5px] font-medium transition-colors disabled:opacity-50',
                              screenMode === 'browser'
                                ? 'bg-zinc-100 text-zinc-950'
                                : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                            )}
                          >
                            <Globe className="size-3.5" />
                            <span>{locale === 'zh-CN' ? '浏览器' : 'Browser'}</span>
                          </button>
                        )}
                        {terminalSlot && (
                          <button
                            type="button"
                            disabled={busyAction !== null}
                            onClick={() => void handleSwitchScreenMode('terminal')}
                            className={cn(
                              'inline-flex h-6 shrink-0 cursor-pointer items-center gap-1 rounded-md px-2 text-[10.5px] font-medium transition-colors disabled:opacity-50',
                              screenMode === 'terminal' || activeConnection?.protocol_profile === 'product-terminal.v1'
                                ? 'bg-zinc-100 text-zinc-950'
                                : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
                            )}
                          >
                            <SquareTerminal className="size-3.5" />
                            <span>{locale === 'zh-CN' ? '终端' : 'Terminal'}</span>
                          </button>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex shrink-0 items-center gap-1.5">
                    {!activeControlLease && viewMode === 'replay' && activeTurnScope && (
                      <button
                        type="button"
                        onClick={() => setActiveTurnScope(null)}
                        title={locale === 'zh-CN' ? '退出单任务范围，查看完整会话回放' : 'Exit task scope and view full session'}
                        className="inline-flex h-5 max-w-[140px] shrink-0 cursor-pointer items-center gap-1 rounded-full border border-sky-500/35 bg-sky-500/10 px-2 text-[10px] font-medium text-sky-300 transition-colors hover:bg-sky-500/20"
                      >
                        <span className="truncate">{activeTurnScope.turnLabel}</span>
                        <X className="size-2.5 shrink-0" />
                      </button>
                    )}
                    {!activeControlLease && stageHeaderStatus.clock && (
                      <span className="hidden shrink-0 font-mono text-[10px] text-zinc-500 @[420px]:inline">
                        {stageHeaderStatus.clock}
                      </span>
                    )}
                    {!activeControlLease && !isVideoReplayActive && displayedFilePath && (
                      <Button
                        type="button"
                        size="xs"
                        variant="ghost"
                        className="h-6 gap-1 px-1.5 text-[10px] text-zinc-300 hover:bg-zinc-800 hover:text-white"
                        onClick={() => void openSandboxFileInExplorer(displayedFilePath)}
                        title={t('workspace.computer.openFileAction')}
                      >
                        <FileText className="size-3" />
                      </Button>
                    )}

                    {canHumanControl && (
                      <Button
                        type="button"
                        size="xs"
                        variant={activeControlLease ? 'secondary' : 'outline'}
                        className={cn(
                          'h-6 shrink-0 gap-1 px-2 text-[10px]',
                          activeControlLease
                            ? 'border-amber-500/50 bg-amber-500/20 text-amber-200 hover:bg-amber-500/30'
                            : 'border-zinc-800 bg-zinc-900/90 text-zinc-200 hover:bg-zinc-800',
                        )}
                        disabled={busyAction !== null}
                        onClick={() => {
                          setReplayPlaying(false);
                          setViewMode('live');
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

              {/* Interactive Browser URL Bar (shown only during active human takeover on browser surface) */}
              {attached && activeControlLease && screenMode === 'browser' && browserSlot && viewMode === 'live' && (
                <form
                  onSubmit={(e) => void handleNavigateBrowser(e)}
                  className="flex shrink-0 items-center gap-1.5 border-b border-zinc-800/80 bg-zinc-900/60 px-2.5 py-1.5"
                >
                  <Globe className="size-3 shrink-0 text-zinc-400" />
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
                  <SandboxFrameCanvas
                      visible={viewMode === 'live'}
                      sessionId={sessionId}
                      activeConnection={activeConnection}
                      latestFrame={latestFrame}
                      autoRefreshFrame={autoRefreshFrame}
                      humanControlActive={Boolean(activeControlLease)}
                      capturingFrame={capturingFrame || navigatingBrowser}
                      hasFrameSlot={Boolean(frameSlot)}
                      surfaceLabel={
                        screenMode === 'terminal' || activeConnection?.protocol_profile === 'product-terminal.v1'
                          ? `${locale === 'zh-CN' ? '实时终端' : 'Live Terminal'} (${activeConnection?.slot || terminalSlot || 'coding'})`
                          : screenMode === 'desktop' && desktopSlot
                            ? `${locale === 'zh-CN' ? '实时桌面' : 'Live Desktop'} (${desktopSlot})`
                            : screenMode === 'browser' && browserSlot
                              ? `${locale === 'zh-CN' ? '实时浏览器' : 'Live Browser'} (${browserSlot})`
                              : undefined
                      }
                      busy={busyAction !== null}
                      liveAction={liveAction && (!liveAction.sessionId || liveAction.sessionId === sessionId) ? liveAction : null}
                      liveLogEntries={liveTerminalLogEntries}
                      onOpenFile={(filePath) => void openSandboxFileInExplorer(filePath)}
                      onOpenTerminal={
                        activeControlLease && terminalSlot
                          ? () => void handleSwitchScreenMode('terminal')
                          : undefined
                      }
                      onOpenVideo={(() => {
                        if (!activeControlLease) return undefined;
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
                )}

              {/* Continuous Seekable Video Replay Stage (Phase B: <video> master clock + chapter markers) */}
              {isVideoReplayActive && replayManifest && (
                  <SandboxReplayDrawer
                    manifest={replayManifest}
                    autoPlay={replayPlaying}
                    initialSpeed={replaySpeed}
                    onHeaderMetaChange={setVideoReplayMeta}
                    seekRequest={videoSeekReq}
                    playbackRange={
                      activeTurnScope &&
                      activeTurnScope.rangeStartMs !== null &&
                      activeTurnScope.rangeEndMs !== null
                        ? ({
                            startMs: activeTurnScope.rangeStartMs,
                            endMs: activeTurnScope.rangeEndMs,
                            label: activeTurnScope.turnLabel,
                          } satisfies VideoReplayRange)
                        : null
                    }
                    onClearPlaybackRange={() => setActiveTurnScope(null)}
                    taskMarkers={sessionTaskMarkers}
                    snapshotAssetByEventId={snapshotAssetByEventId}
                    onOpenFile={(filePath) => void openSandboxFileInExplorer(filePath)}
                    onReturnToLive={() => {
                      setActiveTurnScope(null);
                      setReplayPlaying(false);
                      setFollowPolicy('auto');
                      setViewMode('live');
                    }}
                  />
                )}

              {/* Auto-Following Active Step / Event Replay Stage (fallback when no video recording exists) */}
              {((screenMode === 'timeline' && !activeConnection && viewMode === 'live') ||
                (viewMode === 'replay' && !isVideoReplayActive)) &&
                displayedEvent &&
                displayedFormatted && (() => {
                  const hasVisualFrame = Boolean(displayedKeyframeAssetId && sessionId);
                  const useFullHeightTerminal = shouldUseAdaptiveFullHeightTerminal({
                    hasVisualFrame,
                    hasLiveVisualConnection: Boolean(activeConnection),
                    screenMode,
                    surface: displayedOverlayActivity?.surface,
                    viewMode,
                  });
                  return (
                <div className="flex min-h-0 flex-1 flex-col overflow-hidden bg-zinc-950 text-zinc-100">
                  {/* Adaptive Stage: Full-height Terminal for shell/Python/file steps; 2-Pane Split when visual frame exists */}
                  <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
                    {!useFullHeightTerminal && (
                      <div className="relative flex min-h-0 flex-1 flex-col bg-zinc-950 p-2">
                        <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden rounded-xl border border-zinc-800/80 bg-black">
                          {hasVisualFrame ? (
                            <img
                              key={displayedKeyframeAssetId}
                              src={`/api/tenant/agent/sessions/${encodeURIComponent(sessionId!)}/computer/assets/${encodeURIComponent(displayedKeyframeAssetId!)}`}
                              alt={`computer-frame-${displayedKeyframeAssetId}`}
                              className="h-full w-full rounded-xl object-contain transition-opacity duration-150 motion-reduce:transition-none"
                            />
                          ) : (
                            <div className="flex flex-col items-center gap-1.5 text-center text-xs text-zinc-500">
                              <Monitor className="size-5 opacity-60" />
                              <span>{locale === 'zh-CN' ? '当前步骤暂无画面帧' : 'No visual frame for this step yet'}</span>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Unified Terminal Panel (full-height when no visual frame, docked drawer when visual frame exists) */}
                    <ActivityStageOverlay
                      activity={displayedOverlayActivity}
                      alwaysVisible
                      fullHeight={useFullHeightTerminal}
                      mode={viewMode}
                      onOpenFile={(filePath) => void openSandboxFileInExplorer(filePath)}
                      extraBody={
                        <>
                          {displayedPlan && (
                            <div className="space-y-1.5 font-sans">
                              <div className="flex flex-wrap items-center justify-between gap-1.5 text-[11.5px] font-medium text-zinc-100">
                                <span>{displayedPlan.goal || t('workspace.plan.title')}</span>
                                {displayedPlan.revision && displayedPlan.revision > 1 && (
                                  <span className="rounded border border-zinc-700 bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-300">
                                    {t('workspace.plan.adaptedBadge', { rev: displayedPlan.revision })}
                                  </span>
                                )}
                              </div>
                              {displayedPlan.revisionReason && (
                                <div className="text-[11px] text-zinc-400">
                                  {t('workspace.plan.adaptedReasonLabel')}
                                  {displayedPlan.revisionReason}
                                </div>
                              )}
                              <div className="space-y-1">
                                {displayedPlan.steps.map((st, sIdx) => {
                                  const status = st.status || 'pending';
                                  return (
                                    <div
                                      key={st.id || `plan-step-${sIdx}`}
                                      className="flex items-start gap-2 text-[11px]"
                                    >
                                      <span
                                        className={cn(
                                          'mt-0.5 shrink-0 font-mono text-[10.5px]',
                                          status === 'done'
                                            ? 'text-emerald-400'
                                            : status === 'skipped'
                                              ? 'text-zinc-500'
                                              : status === 'in_progress'
                                                ? 'text-zinc-100'
                                                : status === 'blocked'
                                                  ? 'text-amber-400'
                                                  : 'text-zinc-500',
                                        )}
                                      >
                                        {status === 'done'
                                          ? '[✓]'
                                          : status === 'skipped'
                                            ? '[-]'
                                            : status === 'in_progress'
                                              ? '[●]'
                                              : status === 'blocked'
                                                ? '[!]'
                                                : `[${sIdx + 1}]`}
                                      </span>
                                      <span
                                        className={cn(
                                          'min-w-0 flex-1 leading-snug',
                                          status === 'skipped'
                                            ? 'text-zinc-500 line-through'
                                            : status === 'done'
                                              ? 'text-zinc-300'
                                              : 'text-zinc-100',
                                        )}
                                      >
                                        {st.title || st.id}
                                        {st.notes ? ` — ${st.notes}` : ''}
                                      </span>
                                    </div>
                                  );
                                })}
                              </div>
                            </div>
                          )}

                          {displayedEvent.payload && Object.keys(displayedEvent.payload).length > 0 && (
                            <details className="pt-0.5">
                              <summary className="cursor-pointer select-none text-[10px] text-zinc-500 hover:text-zinc-300">
                                {t('workspace.computer.viewRawEvent')}
                              </summary>
                              <pre className="mt-1 whitespace-pre-wrap wrap-anywhere border-l border-zinc-800 pl-2.5 text-[10px] leading-relaxed text-zinc-400">
                                {JSON.stringify(displayedEvent.payload, null, 2)}
                              </pre>
                            </details>
                          )}
                        </>
                      }
                    />
                  </div>
                </div>
                  );
                })()}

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

        {/* Docked Bottom Media Scrubber Bar (unified dark chrome matching VideoReplayPlayer) */}
        {(displayTimelineEvents.length > 0 || (replayManifest?.mode === 'video' && replayManifest.segments.length > 0)) &&
          !(viewMode === 'replay' && replayManifest?.mode === 'video' && replayManifest.segments.length > 0) && (
          <div className="relative shrink-0 border-t border-zinc-800 bg-zinc-900/95 px-2.5 py-2 text-zinc-300">
            {showTimelineList && (
              <div
                ref={timelineListRef}
                tabIndex={-1}
                data-testid="sandbox-timeline-list"
                className="absolute right-2 bottom-full left-2 z-30 mb-1.5 max-h-56 overflow-y-auto overscroll-contain rounded-xl border border-zinc-800 bg-zinc-900/95 p-1.5 text-zinc-200 shadow-xl outline-none"
              >
                <div className="mb-1 flex items-center justify-between px-2 py-1 text-[10.5px] font-medium text-zinc-400">
                  <span>{t('workspace.computer.timelineHistory', { count: displayTimelineEvents.length })}</span>
                  <button
                    type="button"
                    onClick={() => setShowTimelineList(false)}
                    className="cursor-pointer rounded p-0.5 hover:bg-zinc-800 hover:text-zinc-100"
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
                        data-active-timeline-item={active ? 'true' : undefined}
                        onClick={() => {
                          const isLatest = idx === displayTimelineEvents.length - 1;
                          if (
                            activeTurnScope &&
                            ((activeTurnScope.startEventIndex !== null && idx < activeTurnScope.startEventIndex) ||
                              (activeTurnScope.endEventIndex !== null && idx > activeTurnScope.endEventIndex))
                          ) {
                            setActiveTurnScope(null);
                          }
                          setReplayPlaying(false);
                          setReplayIndex(idx);
                          setReplayPositionMs(replayTimeline.entries[idx]?.offsetMs ?? 0);
                          setFollowPolicy(isLatest ? 'auto' : 'pinned');
                          setViewMode(isLatest ? 'live' : 'replay');
                          setShowTimelineList(false);
                        }}
                        className={cn(
                          'flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-left text-[11px] transition-colors',
                          active
                            ? 'bg-sky-500/15 font-medium text-sky-200'
                            : 'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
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
                className="size-6 text-zinc-300 hover:bg-zinc-800 hover:text-white"
                disabled={effectiveIdx <= 0}
                onClick={() => {
                  const prev = Math.max(0, effectiveIdx - 1);
                  setFollowPolicy('pinned');
                  setReplayPlaying(false);
                  setViewMode('replay');
                  setReplayIndex(prev);
                  setReplayPositionMs(replayTimeline.entries[prev]?.offsetMs ?? 0);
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
                    const rangeStart = activeTurnScope?.startEventIndex ?? 0;
                    const rangeEnd =
                      activeTurnScope?.endEventIndex ?? Math.max(0, displayTimelineEvents.length - 1);
                    if (viewMode === 'live' || effectiveIdx >= rangeEnd || effectiveIdx < rangeStart) {
                      setReplayIndex(rangeStart);
                      setReplayPositionMs(replayTimeline.entries[rangeStart]?.offsetMs ?? 0);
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
                className="size-6 text-zinc-300 hover:bg-zinc-800 hover:text-white"
                disabled={effectiveIdx >= displayTimelineEvents.length - 1}
                onClick={() => {
                  setFollowPolicy('pinned');
                  setReplayPlaying(false);
                  const next = Math.min(displayTimelineEvents.length - 1, effectiveIdx + 1);
                  setReplayIndex(next);
                  setReplayPositionMs(replayTimeline.entries[next]?.offsetMs ?? 0);
                  setViewMode('replay');
                }}
              >
                <SkipForward className="size-3" />
              </Button>

              <ReplaySpeedMenu
                speed={replaySpeed}
                onChange={setReplaySpeed}
                locale={locale}
                testId="replay-speed-btn"
              />

              <ReplayScrubberBar
                min={0}
                max={
                  useContinuousFallbackScrubber
                    ? replayTimeline.totalDurationMs
                    : Math.max(0, displayTimelineEvents.length - 1)
                }
                value={
                  useContinuousFallbackScrubber
                    ? viewMode === 'live'
                      ? replayTimeline.totalDurationMs
                      : Math.min(replayPositionMs, replayTimeline.totalDurationMs)
                    : effectiveIdx
                }
                activeRange={
                  activeTurnScope &&
                  activeTurnScope.startEventIndex !== null &&
                  activeTurnScope.endEventIndex !== null
                    ? useContinuousFallbackScrubber
                      ? {
                          start: replayTimeline.entries[activeTurnScope.startEventIndex]?.offsetMs ?? 0,
                          end:
                            replayTimeline.entries[activeTurnScope.endEventIndex]?.offsetMs ??
                            replayTimeline.totalDurationMs,
                        }
                      : { start: activeTurnScope.startEventIndex, end: activeTurnScope.endEventIndex }
                    : null
                }
                taskNotches={fallbackTaskNotches}
                resolveHoverPreview={resolveFallbackHoverPreview}
                ariaLabel={locale === 'zh-CN' ? '回放时间轴' : 'Replay timeline'}
                onChange={(nextVal) => {
                  const nextIdx = useContinuousFallbackScrubber
                    ? (resolveReplayPosition(replayTimeline, nextVal)?.index ?? 0)
                    : nextVal;
                  if (
                    activeTurnScope &&
                    ((activeTurnScope.startEventIndex !== null && nextIdx < activeTurnScope.startEventIndex) ||
                      (activeTurnScope.endEventIndex !== null && nextIdx > activeTurnScope.endEventIndex))
                  ) {
                    setActiveTurnScope(null);
                  }
                  setFollowPolicy('pinned');
                  setReplayPlaying(false);
                  setReplayIndex(nextIdx);
                  setReplayPositionMs(
                    useContinuousFallbackScrubber
                      ? nextVal
                      : (replayTimeline.entries[nextIdx]?.offsetMs ?? 0),
                  );
                  setViewMode('replay');
                }}
              />

              <button
                type="button"
                onClick={() => setShowTimelineList((v) => !v)}
                className="inline-flex h-5 shrink-0 cursor-pointer items-center gap-0.5 rounded px-1.5 font-mono text-[10px] text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-100"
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
                  setActiveTurnScope(null);
                  setReplayPlaying(false);
                  setFollowPolicy('auto');
                  setViewMode('live');
                  setReplayIndex(displayTimelineEvents.length - 1);
                  setReplayPositionMs(replayTimeline.totalDurationMs);
                }}
                className={cn(
                  'inline-flex h-5 shrink-0 cursor-pointer items-center gap-1 rounded-full border px-2 text-[10px] font-medium transition-colors',
                  viewMode === 'live'
                    ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                    : 'border-zinc-700 bg-zinc-900 text-zinc-200 hover:bg-zinc-800',
                )}
              >
                <span className={cn('size-1.5 rounded-full', viewMode === 'live' ? 'bg-emerald-500' : 'bg-zinc-500')} />
                {viewMode === 'replay' ? t('workspace.computer.returnToLive') : t('workspace.computer.jumpToLive')}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* FULL-HEIGHT FILES SURFACE (kept mounted via CSS `hidden` once visited so tab switches preserve preview & tree state) */}
      {(activeSurface === 'files' ||
        filePreview !== null ||
        filesSurfaceMountedForSession === (sessionId ?? '__none__')) && (
        <div
          className={cn(
            'flex min-h-0 flex-1 flex-col overflow-hidden',
            activeSurface !== 'files' && 'hidden',
          )}
        >
          <SandboxFilesExplorer
            key={`files-explorer-${sessionId || 'none'}`}
            sessionId={sessionId}
            tenantId={tenantId}
            csrfToken={csrfToken}
            roots={SANDBOX_ROOTS}
            isConnected={isConnected}
            canEdit={canExecute}
            isErased={isErased}
            busyAction={busyAction}
            filePreview={filePreview}
            uploadInputRef={uploadInputRef}
            onUploadFile={(e) => void handleUploadFile(e)}
            onOpenFile={handleOpenFile}
            onSaveFile={handleSaveFilePreview}
            onDownloadFile={handleDownloadPreview}
            onClosePreview={() => {
              setFilePreview(null);
              if (canvasViewStorageKey && sessionId) {
                updatePersistedSandboxFile(canvasViewStorageKey, sessionId, null);
              }
            }}
            onError={setErrorMsg}
            refreshVersion={filesRefreshVersion + refreshTrigger}
            revealPath={revealFilePath}
            formatBytes={formatBytes}
          />
        </div>
      )}
    </div>
  );
}
