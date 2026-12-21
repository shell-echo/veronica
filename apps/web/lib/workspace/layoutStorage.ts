export const DEFAULT_LEFT_RAIL_WIDTH = 264;
export const MIN_LEFT_RAIL_WIDTH = 210;
export const MAX_LEFT_RAIL_WIDTH = 400;
export const DEFAULT_RIGHT_CANVAS_WIDTH = 468;
export const MIN_RIGHT_CANVAS_WIDTH = 340;
export const MIN_CENTER_PANE_WIDTH = 380;
export const WORKSPACE_LAYOUT_CSS_CACHE_KEY = 'veronica_ws_layout_css';

export interface WorkspaceLayoutPrefs {
  left: number;
  right: number;
  leftOpen: boolean;
  rightOpen: boolean;
  rightExpanded: boolean;
}

export const DEFAULT_WORKSPACE_LAYOUT_PREFS: WorkspaceLayoutPrefs = {
  left: DEFAULT_LEFT_RAIL_WIDTH,
  right: DEFAULT_RIGHT_CANVAS_WIDTH,
  leftOpen: true,
  rightOpen: true,
  rightExpanded: false,
};

export function clampLeftPreference(value: number): number {
  if (!Number.isFinite(value)) return DEFAULT_LEFT_RAIL_WIDTH;
  return Math.round(Math.max(MIN_LEFT_RAIL_WIDTH, Math.min(MAX_LEFT_RAIL_WIDTH, value)));
}

export function clampRightPreference(value: number): number {
  if (!Number.isFinite(value)) return DEFAULT_RIGHT_CANVAS_WIDTH;
  return Math.round(Math.max(MIN_RIGHT_CANVAS_WIDTH, value));
}

export function parseWorkspaceLayoutPrefs(raw: string | null): WorkspaceLayoutPrefs | null {
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return null;
    }
    return {
      left:
        typeof parsed.left === 'number' && Number.isFinite(parsed.left)
          ? clampLeftPreference(parsed.left)
          : DEFAULT_LEFT_RAIL_WIDTH,
      right:
        typeof parsed.right === 'number' && Number.isFinite(parsed.right)
          ? clampRightPreference(parsed.right)
          : DEFAULT_RIGHT_CANVAS_WIDTH,
      leftOpen: typeof parsed.leftOpen === 'boolean' ? parsed.leftOpen : true,
      rightOpen: typeof parsed.rightOpen === 'boolean' ? parsed.rightOpen : true,
      rightExpanded: typeof parsed.rightExpanded === 'boolean' ? parsed.rightExpanded : false,
    };
  } catch {
    return null;
  }
}

export function clampWorkspacePaneWidths(params: {
  left: number;
  right: number;
  leftOpen: boolean;
  rightOpen: boolean;
  rightExpanded: boolean;
  containerWidth: number;
}): { left: number; right: number } {
  let left = clampLeftPreference(params.left);
  let right = clampRightPreference(params.right);
  const { leftOpen, rightOpen, rightExpanded, containerWidth } = params;

  if (!Number.isFinite(containerWidth) || containerWidth <= 0) {
    return { left, right };
  }

  const maxRightRatio = Math.max(MIN_RIGHT_CANVAS_WIDTH, Math.round(containerWidth * 0.72));
  right = Math.min(right, maxRightRatio);

  if (rightOpen && !rightExpanded) {
    const reservedLeft = leftOpen ? left : 0;
    const maxRightForCenter = Math.max(
      MIN_RIGHT_CANVAS_WIDTH,
      Math.floor(containerWidth - reservedLeft - MIN_CENTER_PANE_WIDTH),
    );
    if (right > maxRightForCenter) {
      right = maxRightForCenter;
    }
  }

  if (leftOpen) {
    const reservedRight = rightOpen
      ? rightExpanded
        ? Math.round(containerWidth * 0.54)
        : right
      : 0;
    const maxLeftForCenter = Math.min(
      MAX_LEFT_RAIL_WIDTH,
      Math.max(MIN_LEFT_RAIL_WIDTH, Math.floor(containerWidth - reservedRight - MIN_CENTER_PANE_WIDTH)),
    );
    if (left > maxLeftForCenter) {
      left = maxLeftForCenter;
    }
  }

  return { left: Math.round(left), right: Math.round(right) };
}

export function loadWorkspaceLayoutPrefs(
  key: string,
  storage?: Pick<Storage, 'getItem'>,
  legacyStorage?: Pick<Storage, 'getItem'>,
): WorkspaceLayoutPrefs | null {
  try {
    const primary = storage ?? (typeof window !== 'undefined' ? window.localStorage : undefined);
    const fromPrimary = primary ? parseWorkspaceLayoutPrefs(primary.getItem(key)) : null;
    if (fromPrimary) return fromPrimary;
    const fallback = legacyStorage ?? (typeof window !== 'undefined' ? window.sessionStorage : undefined);
    return fallback ? parseWorkspaceLayoutPrefs(fallback.getItem(key)) : null;
  } catch {
    return null;
  }
}

export function saveWorkspaceLayoutPrefs(
  key: string,
  prefs: WorkspaceLayoutPrefs,
  storage?: Pick<Storage, 'setItem'>,
  legacyStorage?: Pick<Storage, 'removeItem'>,
): void {
  try {
    const target = storage ?? (typeof window !== 'undefined' ? window.localStorage : undefined);
    if (!target) return;
    const clampedLeft = clampLeftPreference(prefs.left);
    const clampedRight = clampRightPreference(prefs.right);
    target.setItem(
      key,
      JSON.stringify({
        left: clampedLeft,
        right: clampedRight,
        leftOpen: Boolean(prefs.leftOpen),
        rightOpen: Boolean(prefs.rightOpen),
        rightExpanded: Boolean(prefs.rightExpanded),
      }),
    );
    target.setItem(
      WORKSPACE_LAYOUT_CSS_CACHE_KEY,
      JSON.stringify({ left: clampedLeft, right: clampedRight }),
    );
    if (typeof document !== 'undefined') {
      document.documentElement.style.setProperty('--ws-left-w', `${clampedLeft}px`);
      document.documentElement.style.setProperty('--ws-right-w', `${clampedRight}px`);
    }
    const legacy = legacyStorage ?? (typeof window !== 'undefined' ? window.sessionStorage : undefined);
    legacy?.removeItem(key);
  } catch {
    // ignore storage quota or privacy mode errors
  }
}
