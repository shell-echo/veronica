export const DEFAULT_LEFT_RAIL_WIDTH = 264;
export const MIN_LEFT_RAIL_WIDTH = 210;
export const MAX_LEFT_RAIL_WIDTH = 420;
export const DEFAULT_RIGHT_CANVAS_WIDTH = 468;
export const MIN_RIGHT_CANVAS_WIDTH = 340;
export const MAX_RIGHT_CANVAS_WIDTH = 2400;
export const MIN_CENTER_PANE_WIDTH = 380;
export const WORKSPACE_LAYOUT_CSS_CACHE_KEY = 'veronica_ws_layout_css';

export interface WorkspaceLayoutPrefs {
  left: number;
  right: number;
  leftOpen: boolean;
  rightOpen: boolean;
  rightExpanded: boolean;
  /** True only when the user manually dragged the left splitter away from responsive defaults. */
  leftCustom?: boolean;
  /** True only when the user manually dragged the right splitter away from responsive defaults. */
  rightCustom?: boolean;
}

export const DEFAULT_WORKSPACE_LAYOUT_PREFS: WorkspaceLayoutPrefs = {
  left: DEFAULT_LEFT_RAIL_WIDTH,
  right: DEFAULT_RIGHT_CANVAS_WIDTH,
  leftOpen: true,
  rightOpen: false,
  rightExpanded: false,
  leftCustom: false,
  rightCustom: false,
};

export function clampLeftPreference(value: number): number {
  if (!Number.isFinite(value)) return DEFAULT_LEFT_RAIL_WIDTH;
  return Math.round(Math.max(MIN_LEFT_RAIL_WIDTH, Math.min(MAX_LEFT_RAIL_WIDTH, value)));
}

export function clampRightPreference(value: number): number {
  if (!Number.isFinite(value)) return DEFAULT_RIGHT_CANVAS_WIDTH;
  return Math.round(Math.max(MIN_RIGHT_CANVAS_WIDTH, Math.min(MAX_RIGHT_CANVAS_WIDTH, value)));
}

/**
 * Computes balanced proportional left/right default widths for any desktop viewport
 * (from 1024px compact laptops through 1920px, 2560px, and 3440px+ ultrawide screens).
 */
export function computeResponsiveWorkspaceWidths(containerWidth: number): { left: number; right: number } {
  if (!Number.isFinite(containerWidth) || containerWidth <= 0) {
    return { left: DEFAULT_LEFT_RAIL_WIDTH, right: DEFAULT_RIGHT_CANVAS_WIDTH };
  }
  const left = Math.round(Math.max(236, Math.min(312, containerWidth * 0.145)));
  const rightRatio =
    containerWidth >= 2200 ? 0.44 : containerWidth >= 1600 ? 0.42 : containerWidth >= 1360 ? 0.39 : 0.375;
  const right = Math.round(Math.max(380, Math.min(1520, containerWidth * rightRatio)));
  return { left, right };
}

/**
 * Resolves the exact desktop left-sidebar width shared across Workspace and Control Plane
 * so switching planes produces zero horizontal layout shift.
 */
export function resolveSyncedLeftRailWidth(params: {
  storageKey: string;
  containerWidth: number;
}): number {
  const saved = loadWorkspaceLayoutPrefs(params.storageKey);
  if (saved?.leftCustom) {
    return clampLeftPreference(saved.left);
  }
  return computeResponsiveWorkspaceWidths(params.containerWidth).left;
}

export function parseWorkspaceLayoutPrefs(raw: string | null): WorkspaceLayoutPrefs | null {
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return null;
    }
    const left =
      typeof parsed.left === 'number' && Number.isFinite(parsed.left)
        ? clampLeftPreference(parsed.left)
        : DEFAULT_LEFT_RAIL_WIDTH;
    const right =
      typeof parsed.right === 'number' && Number.isFinite(parsed.right)
        ? clampRightPreference(parsed.right)
        : DEFAULT_RIGHT_CANVAS_WIDTH;
    const leftCustom =
      typeof parsed.leftCustom === 'boolean' ? parsed.leftCustom : left !== DEFAULT_LEFT_RAIL_WIDTH;
    const rightCustom =
      typeof parsed.rightCustom === 'boolean' ? parsed.rightCustom : right !== DEFAULT_RIGHT_CANVAS_WIDTH;
    return {
      left,
      right,
      leftOpen: typeof parsed.leftOpen === 'boolean' ? parsed.leftOpen : true,
      rightOpen: typeof parsed.rightOpen === 'boolean' ? parsed.rightOpen : true,
      rightExpanded: typeof parsed.rightExpanded === 'boolean' ? parsed.rightExpanded : false,
      leftCustom,
      rightCustom,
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
  leftCustom?: boolean;
  rightCustom?: boolean;
}): { left: number; right: number } {
  const { leftOpen, rightOpen, rightExpanded, containerWidth } = params;
  const responsiveDefaults = computeResponsiveWorkspaceWidths(containerWidth);
  const useResponsiveLeft = params.leftCustom === false && Number.isFinite(containerWidth) && containerWidth > 0;
  const useResponsiveRight = params.rightCustom === false && Number.isFinite(containerWidth) && containerWidth > 0;
  let left = clampLeftPreference(useResponsiveLeft ? responsiveDefaults.left : params.left);
  let right = clampRightPreference(useResponsiveRight ? responsiveDefaults.right : params.right);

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
    const leftCustom = Boolean(prefs.leftCustom);
    const rightCustom = Boolean(prefs.rightCustom);
    target.setItem(
      key,
      JSON.stringify({
        left: clampedLeft,
        right: clampedRight,
        leftOpen: Boolean(prefs.leftOpen),
        rightOpen: Boolean(prefs.rightOpen),
        rightExpanded: Boolean(prefs.rightExpanded),
        leftCustom,
        rightCustom,
      }),
    );
    target.setItem(
      WORKSPACE_LAYOUT_CSS_CACHE_KEY,
      JSON.stringify({
        left: leftCustom ? clampedLeft : null,
        right: rightCustom ? clampedRight : null,
      }),
    );
    if (typeof document !== 'undefined') {
      const responsive =
        typeof window !== 'undefined' && window.innerWidth >= 1024
          ? computeResponsiveWorkspaceWidths(window.innerWidth)
          : null;
      if (leftCustom) {
        document.documentElement.style.setProperty('--ws-left-w', `${clampedLeft}px`);
      } else if (responsive) {
        document.documentElement.style.setProperty('--ws-left-w', `${responsive.left}px`);
      } else {
        document.documentElement.style.removeProperty('--ws-left-w');
      }
      if (rightCustom) {
        document.documentElement.style.setProperty('--ws-right-w', `${clampedRight}px`);
      } else if (responsive) {
        document.documentElement.style.setProperty('--ws-right-w', `${responsive.right}px`);
      } else {
        document.documentElement.style.removeProperty('--ws-right-w');
      }
    }
    const legacy = legacyStorage ?? (typeof window !== 'undefined' ? window.sessionStorage : undefined);
    legacy?.removeItem(key);
  } catch {
    // ignore storage quota or privacy mode errors
  }
}
