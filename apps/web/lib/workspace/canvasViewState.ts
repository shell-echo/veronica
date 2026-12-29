export interface PersistedCanvasViewState {
  lastTab: string;
  sessionTabs: Record<string, string>;
  sessionFiles: Record<string, string>;
  sessionArtifacts: Record<string, string>;
}

const DEFAULT_CANVAS_TAB = 'artifacts';
const MAX_PERSISTED_SESSIONS = 48;
const STATIC_INSPECTOR_TABS = new Set(['screen', 'files', 'artifacts', 'tools', 'tree']);
const PLUGIN_PANEL_TAB_RE = /^panel:[A-Za-z0-9._:-]{1,96}$/;
const SAFE_ARTIFACT_ID_RE = /^[A-Za-z0-9._:/-]{1,160}$/;

export function buildCanvasViewStorageKey(
  storageIdentity: string,
  activeAppId?: string | null,
): string {
  const safeIdentity = (storageIdentity || 'anon:anon').trim() || 'anon:anon';
  const safeApp = (activeAppId || '').trim() || '__default__';
  return `veronica_ws_canvas_view:${safeIdentity}:${safeApp}`;
}

export function isPersistableInspectorTab(tab: string | null | undefined): tab is string {
  if (typeof tab !== 'string') return false;
  const trimmed = tab.trim();
  return STATIC_INSPECTOR_TABS.has(trimmed) || PLUGIN_PANEL_TAB_RE.test(trimmed);
}

export function isSafePersistedSandboxPath(filePath: string | null | undefined): filePath is string {
  if (typeof filePath !== 'string') return false;
  const trimmed = filePath.trim();
  if (!trimmed.startsWith('/mnt/user-data/') || trimmed.length > 512 || trimmed.includes('\0')) {
    return false;
  }
  const segments = trimmed.split('/');
  if (segments.some((seg) => seg === '..' || seg === '.')) {
    return false;
  }
  return trimmed.length > '/mnt/user-data/'.length;
}

function isSafeArtifactId(id: string | null | undefined): id is string {
  return typeof id === 'string' && SAFE_ARTIFACT_ID_RE.test(id.trim());
}

function trimBoundedRecord(
  record: Record<string, string>,
  maxEntries: number = MAX_PERSISTED_SESSIONS,
): Record<string, string> {
  const entries = Object.entries(record);
  if (entries.length <= maxEntries) return record;
  return Object.fromEntries(entries.slice(entries.length - maxEntries));
}

function createEmptyCanvasViewState(): PersistedCanvasViewState {
  return {
    lastTab: DEFAULT_CANVAS_TAB,
    sessionTabs: {},
    sessionFiles: {},
    sessionArtifacts: {},
  };
}

export function parseCanvasViewState(raw: string | null): PersistedCanvasViewState {
  const empty = createEmptyCanvasViewState();
  if (!raw) return empty;
  try {
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return empty;
    }
    const lastTab = isPersistableInspectorTab(parsed.lastTab as string | undefined)
      ? String(parsed.lastTab).trim()
      : DEFAULT_CANVAS_TAB;

    const sessionTabs: Record<string, string> = {};
    if (parsed.sessionTabs && typeof parsed.sessionTabs === 'object' && !Array.isArray(parsed.sessionTabs)) {
      for (const [sid, tab] of Object.entries(parsed.sessionTabs as Record<string, unknown>)) {
        if (sid && typeof tab === 'string' && isPersistableInspectorTab(tab)) {
          sessionTabs[sid] = tab.trim();
        }
      }
    }

    const sessionFiles: Record<string, string> = {};
    if (parsed.sessionFiles && typeof parsed.sessionFiles === 'object' && !Array.isArray(parsed.sessionFiles)) {
      for (const [sid, path] of Object.entries(parsed.sessionFiles as Record<string, unknown>)) {
        if (sid && typeof path === 'string' && isSafePersistedSandboxPath(path)) {
          sessionFiles[sid] = path.trim();
        }
      }
    }

    const sessionArtifacts: Record<string, string> = {};
    if (
      parsed.sessionArtifacts &&
      typeof parsed.sessionArtifacts === 'object' &&
      !Array.isArray(parsed.sessionArtifacts)
    ) {
      for (const [sid, aid] of Object.entries(parsed.sessionArtifacts as Record<string, unknown>)) {
        if (sid && typeof aid === 'string' && isSafeArtifactId(aid)) {
          sessionArtifacts[sid] = aid.trim();
        }
      }
    }

    return {
      lastTab,
      sessionTabs: trimBoundedRecord(sessionTabs),
      sessionFiles: trimBoundedRecord(sessionFiles),
      sessionArtifacts: trimBoundedRecord(sessionArtifacts),
    };
  } catch {
    return empty;
  }
}

export function loadCanvasViewState(
  key: string,
  storage?: Pick<Storage, 'getItem'>,
): PersistedCanvasViewState {
  try {
    const target = storage ?? (typeof window !== 'undefined' ? window.localStorage : undefined);
    return target ? parseCanvasViewState(target.getItem(key)) : createEmptyCanvasViewState();
  } catch {
    return createEmptyCanvasViewState();
  }
}

export function saveCanvasViewState(
  key: string,
  state: PersistedCanvasViewState,
  storage?: Pick<Storage, 'setItem'>,
): void {
  try {
    const target = storage ?? (typeof window !== 'undefined' ? window.localStorage : undefined);
    if (!target) return;
    target.setItem(
      key,
      JSON.stringify({
        lastTab: isPersistableInspectorTab(state.lastTab) ? state.lastTab : DEFAULT_CANVAS_TAB,
        sessionTabs: trimBoundedRecord(state.sessionTabs),
        sessionFiles: trimBoundedRecord(state.sessionFiles),
        sessionArtifacts: trimBoundedRecord(state.sessionArtifacts),
      }),
    );
  } catch {
    // ignore storage quota or privacy mode errors
  }
}

export function resolvePersistedCanvasTab(
  state: PersistedCanvasViewState,
  sessionId: string | null | undefined,
): { tab: string; hasExplicitSessionTab: boolean } {
  const sid = (sessionId || '').trim();
  if (sid && state.sessionTabs[sid] && isPersistableInspectorTab(state.sessionTabs[sid])) {
    return { tab: state.sessionTabs[sid], hasExplicitSessionTab: true };
  }
  const fallback = isPersistableInspectorTab(state.lastTab) ? state.lastTab : DEFAULT_CANVAS_TAB;
  return { tab: fallback, hasExplicitSessionTab: false };
}

export function updatePersistedCanvasTab(
  key: string,
  sessionId: string | null | undefined,
  tab: string,
  storage?: Pick<Storage, 'getItem' | 'setItem'>,
): PersistedCanvasViewState | null {
  if (!isPersistableInspectorTab(tab)) return null;
  const trimmedTab = tab.trim();
  const state = loadCanvasViewState(key, storage);
  const nextSessionTabs = { ...state.sessionTabs };
  const sid = (sessionId || '').trim();
  if (sid) {
    delete nextSessionTabs[sid];
    nextSessionTabs[sid] = trimmedTab;
  }
  const next: PersistedCanvasViewState = {
    ...state,
    lastTab: trimmedTab,
    sessionTabs: trimBoundedRecord(nextSessionTabs),
  };
  saveCanvasViewState(key, next, storage);
  return next;
}

export function resolvePersistedSandboxFile(
  state: PersistedCanvasViewState,
  sessionId: string | null | undefined,
): string | null {
  const sid = (sessionId || '').trim();
  if (!sid) return null;
  const candidate = state.sessionFiles[sid];
  return isSafePersistedSandboxPath(candidate) ? candidate : null;
}

export function updatePersistedSandboxFile(
  key: string,
  sessionId: string | null | undefined,
  filePath: string | null,
  storage?: Pick<Storage, 'getItem' | 'setItem'>,
): PersistedCanvasViewState | null {
  const sid = (sessionId || '').trim();
  if (!sid) return null;
  const state = loadCanvasViewState(key, storage);
  const nextSessionFiles = { ...state.sessionFiles };
  delete nextSessionFiles[sid];
  if (filePath && isSafePersistedSandboxPath(filePath)) {
    nextSessionFiles[sid] = filePath.trim();
  }
  const next: PersistedCanvasViewState = {
    ...state,
    sessionFiles: trimBoundedRecord(nextSessionFiles),
  };
  saveCanvasViewState(key, next, storage);
  return next;
}

export function resolvePersistedArtifactId(
  state: PersistedCanvasViewState,
  sessionId: string | null | undefined,
): string | null {
  const sid = (sessionId || '').trim();
  if (!sid) return null;
  const candidate = state.sessionArtifacts[sid];
  return isSafeArtifactId(candidate) ? candidate : null;
}

export function updatePersistedArtifactId(
  key: string,
  sessionId: string | null | undefined,
  artifactId: string | null,
  storage?: Pick<Storage, 'getItem' | 'setItem'>,
): PersistedCanvasViewState | null {
  const sid = (sessionId || '').trim();
  if (!sid) return null;
  const state = loadCanvasViewState(key, storage);
  const nextSessionArtifacts = { ...state.sessionArtifacts };
  delete nextSessionArtifacts[sid];
  if (artifactId && isSafeArtifactId(artifactId)) {
    nextSessionArtifacts[sid] = artifactId.trim();
  }
  const next: PersistedCanvasViewState = {
    ...state,
    sessionArtifacts: trimBoundedRecord(nextSessionArtifacts),
  };
  saveCanvasViewState(key, next, storage);
  return next;
}
