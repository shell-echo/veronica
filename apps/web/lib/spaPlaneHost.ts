/**
 * Zero-dependency, CSP-safe same-origin multi-SPA plane host.
 *
 * Keeps `spa/studio` (`/`), `spa/tenant-console` (`/tenant/*`), and `spa/control-plane` (`/admin/*`)
 * as 100% physically separate Vite 8 production builds (zero cross-plane source imports, safe for
 * split-origin deployments and `BFF_ENABLE_PLATFORM_API=0` edges), while eliminating full-document
 * reloads when switching planes on the same origin:
 *
 * 1. Hover/focus pre-warming (`prefetchSpaPlane`) caches the target plane's validated production
 *    Vite entry module and stylesheet URLs.
 * 2. Clicking a same-origin cross-plane link (`工作区` / `租户管理` / `平台运维` / `开发文档`)
 *    loads the target plane's CSS + ES module once, unmounts the outgoing React root cleanly,
 *    updates `history.pushState`, mounts the incoming React root into a pristine container inside
 *    `#root`, and toggles plane stylesheets with zero FOUC and zero browser reload spinner.
 * 3. Browser Back/Forward (`popstate`) across planes swaps seamlessly without reloading.
 * 4. Cross-origin deployments, Vite HMR dev mode (`/@vite/client`), public/API routes, modifier
 *    clicks (Cmd/Ctrl/Shift/middle-click), and any load failure automatically fall back to standard
 *    browser navigation.
 */

import type { SpaAppId } from './shellConfig';

export type HotSpaPlaneId = SpaAppId;

export interface SpaPlaneManifest {
  planeId: HotSpaPlaneId;
  entryScript: string;
  styles: string[];
  title?: string;
}

export interface SpaPlaneController {
  title: string;
  mount: (container: HTMLElement) => void;
  unmount: () => void;
}

export interface SpaPlaneHostState {
  activePlane: HotSpaPlaneId | null;
  pendingHotImport: HotSpaPlaneId | null;
  transitionSeq: number;
  planes: Partial<Record<HotSpaPlaneId, SpaPlaneController>>;
  manifests: Partial<Record<HotSpaPlaneId, SpaPlaneManifest>>;
  popstateInstalled: boolean;
}

export interface NavigateSpaPlaneOptions {
  replace?: boolean;
  skipHistoryPush?: boolean;
  fetchImpl?: typeof fetch;
  importImpl?: (url: string) => Promise<unknown>;
  doc?: Document;
  win?: Window;
}

const HOST_GLOBAL_KEY = '__VERONICA_SPA_HOST__';
const MAX_HTML_SCAN_CHARS = 64 * 1024;
const MAX_STYLE_LINKS = 8;
const STYLE_LOAD_TIMEOUT_MS = 2500;
const CONTROL_OR_SPACE_RE = /[\u0000-\u001f\u007f\s\\]/;

const SCRIPT_TAG_RE = /<script\b[^>]{1,512}>/gi;
const LINK_TAG_RE = /<link\b[^>]{1,512}>/gi;
const TITLE_TAG_RE = /<title>([^<]{1,160})<\/title>/i;
const TYPE_MODULE_RE = /\btype\s*=\s*(?:"module"|'module')/i;
const SRC_ATTR_RE = /\bsrc\s*=\s*(?:"([^"<>]{1,256})"|'([^'<>]{1,256})')/i;
const REL_ATTR_RE = /\brel\s*=\s*(?:"([^"<>]{1,64})"|'([^'<>]{1,64})')/i;
const HREF_ATTR_RE = /\bhref\s*=\s*(?:"([^"<>]{1,256})"|'([^'<>]{1,256})')/i;
const VITE_DEV_MARKER_RE = /\/@vite\/client|\/@react-refresh/;

// Strict same-origin Vite hashed production asset allowlist for the 3 authenticated SPAs.
const ALLOWED_SCRIPT_ASSET_RE = /^\/(?:(?:tenant|admin)\/)?assets\/[A-Za-z0-9._-]+\.(?:m?js)$/;
const ALLOWED_STYLE_ASSET_RE = /^\/(?:(?:tenant|admin)\/)?assets\/[A-Za-z0-9._-]+\.css$/;

const NON_HOT_PREFIXES = ['/share/', '/p/', '/api/', '/_public/'];

function getHostState(): SpaPlaneHostState {
  const g = globalThis as Record<string, unknown>;
  const existing = g[HOST_GLOBAL_KEY] as SpaPlaneHostState | undefined;
  if (existing && typeof existing === 'object' && 'planes' in existing) {
    return existing;
  }
  const fresh: SpaPlaneHostState = {
    activePlane: null,
    pendingHotImport: null,
    transitionSeq: 0,
    planes: {},
    manifests: {},
    popstateInstalled: false,
  };
  g[HOST_GLOBAL_KEY] = fresh;
  return fresh;
}

export function resetSpaPlaneHostForTests(): void {
  const g = globalThis as Record<string, unknown>;
  delete g[HOST_GLOBAL_KEY];
}

export function getActiveSpaPlaneId(): HotSpaPlaneId | null {
  return getHostState().activePlane;
}

/**
 * Determine which authenticated SPA plane owns a same-origin pathname.
 * Returns `null` for public surfaces (`/share/*`, `/p/*`, `/_public/*`), API routes (`/api/*`),
 * or malformed paths so they never attempt hot-mounting.
 */
export function resolveSpaPlaneIdForPathname(rawPathname: string): HotSpaPlaneId | null {
  if (typeof rawPathname !== 'string') return null;
  const trimmed = rawPathname.trim();
  if (!trimmed || !trimmed.startsWith('/') || trimmed.startsWith('//') || trimmed.includes('..')) {
    return null;
  }
  if (CONTROL_OR_SPACE_RE.test(trimmed)) return null;

  const lower = trimmed.toLowerCase();
  if (lower === '/share' || lower === '/p' || lower === '/api' || lower === '/_public') {
    return null;
  }
  for (const prefix of NON_HOT_PREFIXES) {
    if (lower.startsWith(prefix)) return null;
  }
  if (lower === '/tenant' || lower.startsWith('/tenant/')) {
    return 'tenant-console';
  }
  if (lower === '/admin' || lower.startsWith('/admin/')) {
    return 'control-plane';
  }
  return 'studio';
}

function isAllowedAssetUrl(rawUrl: string, kind: 'script' | 'style'): boolean {
  if (typeof rawUrl !== 'string') return false;
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('..') || CONTROL_OR_SPACE_RE.test(trimmed)) return false;
  if (!trimmed.startsWith('/') || trimmed.startsWith('//')) return false;
  return kind === 'script'
    ? ALLOWED_SCRIPT_ASSET_RE.test(trimmed)
    : ALLOWED_STYLE_ASSET_RE.test(trimmed);
}

/**
 * Extract the production Vite module entry, stylesheets, and document title from a fetched SPA HTML page.
 * Returns `null` for Vite dev HMR documents (`/@vite/client`) or documents without a valid
 * same-origin production entry script (forcing a safe standard navigation fallback).
 */
export function extractSpaPlaneManifest(
  html: string,
  planeId: HotSpaPlaneId,
): SpaPlaneManifest | null {
  if (typeof html !== 'string' || !html) return null;
  const bounded = html.length > MAX_HTML_SCAN_CHARS ? html.slice(0, MAX_HTML_SCAN_CHARS) : html;
  if (VITE_DEV_MARKER_RE.test(bounded)) {
    return null;
  }

  let entryScript = '';
  SCRIPT_TAG_RE.lastIndex = 0;
  let match: RegExpExecArray | null;
  while ((match = SCRIPT_TAG_RE.exec(bounded)) !== null) {
    const tag = match[0];
    if (!TYPE_MODULE_RE.test(tag)) continue;
    const srcMatch = SRC_ATTR_RE.exec(tag);
    const src = (srcMatch?.[1] ?? srcMatch?.[2] ?? '').trim();
    if (isAllowedAssetUrl(src, 'script')) {
      entryScript = src;
      break;
    }
  }

  if (!entryScript) return null;

  const styleSet = new Set<string>();
  LINK_TAG_RE.lastIndex = 0;
  while ((match = LINK_TAG_RE.exec(bounded)) !== null) {
    if (styleSet.size >= MAX_STYLE_LINKS) break;
    const tag = match[0];
    const relMatch = REL_ATTR_RE.exec(tag);
    const rel = (relMatch?.[1] ?? relMatch?.[2] ?? '').trim().toLowerCase();
    if (rel !== 'stylesheet') continue;
    const hrefMatch = HREF_ATTR_RE.exec(tag);
    const href = (hrefMatch?.[1] ?? hrefMatch?.[2] ?? '').trim();
    if (isAllowedAssetUrl(href, 'style')) {
      styleSet.add(href);
    }
  }

  const titleMatch = TITLE_TAG_RE.exec(bounded);
  const title = titleMatch?.[1]?.trim();

  return {
    planeId,
    entryScript,
    styles: Array.from(styleSet),
    ...(title ? { title } : {}),
  };
}

export function cacheSpaPlaneManifest(manifest: SpaPlaneManifest): void {
  const host = getHostState();
  host.manifests[manifest.planeId] = manifest;
}

function getHeadStylesheetLinks(doc: Document): HTMLLinkElement[] {
  const head = doc.head;
  if (!head) return [];
  const raw =
    typeof head.getElementsByTagName === 'function'
      ? head.getElementsByTagName('link')
      : typeof head.querySelectorAll === 'function'
        ? head.querySelectorAll('link')
        : [];
  const out: HTMLLinkElement[] = [];
  for (let i = 0; i < raw.length; i += 1) {
    const el = raw[i] as HTMLLinkElement;
    const rel = (el.getAttribute('rel') ?? '').trim().toLowerCase();
    if (rel === 'stylesheet') {
      out.push(el);
    }
  }
  return out;
}

function recordInitialPlaneStylesheets(doc: Document, planeId: HotSpaPlaneId): void {
  const host = getHostState();
  const styles: string[] = [];
  for (const link of getHeadStylesheetLinks(doc)) {
    const href = (link.getAttribute('href') ?? '').trim();
    if (isAllowedAssetUrl(href, 'style')) {
      styles.push(href);
      if (!link.getAttribute('data-veronica-plane-css')) {
        link.setAttribute('data-veronica-plane-css', planeId);
      }
    }
  }
  const existing = host.manifests[planeId];
  if (!existing && styles.length > 0) {
    host.manifests[planeId] = {
      planeId,
      entryScript: '',
      styles,
      title: typeof doc.title === 'string' && doc.title.trim() ? doc.title.trim() : undefined,
    };
  }
}

function ensureStylesheetLoaded(doc: Document, href: string, planeId: HotSpaPlaneId): Promise<void> {
  const head = doc.head;
  if (!head || typeof doc.createElement !== 'function') return Promise.resolve();

  for (const existing of getHeadStylesheetLinks(doc)) {
    const existingHref = (existing.getAttribute('href') ?? '').trim();
    if (existingHref === href) {
      existing.disabled = false;
      return Promise.resolve();
    }
  }

  return new Promise<void>((resolve) => {
    let settled = false;
    const done = () => {
      if (settled) return;
      settled = true;
      resolve();
    };
    const timer = setTimeout(done, STYLE_LOAD_TIMEOUT_MS);
    try {
      const link = doc.createElement('link');
      link.setAttribute('rel', 'stylesheet');
      link.setAttribute('href', href);
      link.setAttribute('crossorigin', '');
      link.setAttribute('data-veronica-plane-css', planeId);
      if (typeof link.addEventListener === 'function') {
        link.addEventListener('load', () => {
          clearTimeout(timer);
          done();
        }, { once: true });
        link.addEventListener('error', () => {
          clearTimeout(timer);
          done();
        }, { once: true });
      } else {
        clearTimeout(timer);
        done();
      }
      head.appendChild(link);
    } catch {
      clearTimeout(timer);
      done();
    }
  });
}

function syncActivePlaneStylesheets(doc: Document, activeStyles: readonly string[]): void {
  if (activeStyles.length === 0) return;
  const activeSet = new Set(activeStyles);
  for (const link of getHeadStylesheetLinks(doc)) {
    if (!link.getAttribute('data-veronica-plane-css')) continue;
    const href = (link.getAttribute('href') ?? '').trim();
    link.disabled = !activeSet.has(href);
  }
}

function createFreshPlaneContainer(doc: Document, planeId: HotSpaPlaneId): HTMLElement {
  const rootEl = doc.getElementById('root');
  if (!rootEl) {
    throw new Error(`veronica-${planeId}-root-missing`);
  }
  const mountEl = doc.createElement('div');
  mountEl.setAttribute('data-veronica-plane', planeId);
  mountEl.style.display = 'contents';
  if (typeof rootEl.replaceChildren === 'function') {
    rootEl.replaceChildren(mountEl);
  } else {
    rootEl.innerHTML = '';
    rootEl.appendChild(mountEl);
  }
  return mountEl;
}

function ensurePopStateListener(win: Window): void {
  const host = getHostState();
  if (host.popstateInstalled) return;
  if (typeof win.addEventListener !== 'function') return;
  host.popstateInstalled = true;
  win.addEventListener('popstate', () => {
    const pathname = win.location?.pathname ?? '/';
    const targetPlaneId = resolveSpaPlaneIdForPathname(pathname);
    if (!targetPlaneId || targetPlaneId === host.activePlane) return;
    const fullUrl = `${pathname}${win.location?.search ?? ''}${win.location?.hash ?? ''}`;
    void navigateSpaPlane(fullUrl, { skipHistoryPush: true, win });
  });
}

/**
 * Register a SPA plane's mount/unmount controller with the shared same-origin host.
 *
 * - On direct cold page load (`host.activePlane === null && host.pendingHotImport !== planeId`),
 *   mounts immediately into `#root` and installs the cross-plane `popstate` coordinator.
 * - On dynamic hot-import from another active plane (`host.pendingHotImport === planeId`),
 *   registers silently so `navigateSpaPlane` performs the atomic unmount -> URL update -> mount swap.
 */
export function registerSpaPlane(
  planeId: HotSpaPlaneId,
  controller: SpaPlaneController,
  options?: { doc?: Document; win?: Window },
): void {
  const host = getHostState();
  host.planes[planeId] = controller;

  if (host.activePlane === null && host.pendingHotImport !== planeId) {
    const doc = options?.doc ?? (typeof document !== 'undefined' ? document : undefined);
    const win = options?.win ?? (typeof window !== 'undefined' ? window : undefined);
    if (!doc) return;
    recordInitialPlaneStylesheets(doc, planeId);
    const mountEl = createFreshPlaneContainer(doc, planeId);
    host.activePlane = planeId;
    controller.mount(mountEl);
    if (win) {
      ensurePopStateListener(win);
    }
  }
}

function fallbackFullNavigation(win: Window, href: string, replace: boolean): void {
  try {
    if (replace) {
      win.location.replace(href);
    } else {
      win.location.assign(href);
    }
  } catch {
    // ignore in non-browser environments
  }
}

async function resolveTargetManifest(
  targetPlaneId: HotSpaPlaneId,
  fetchPath: string,
  fetchFn: typeof fetch,
): Promise<SpaPlaneManifest | null> {
  const host = getHostState();
  const cached = host.manifests[targetPlaneId];
  if (cached && (cached.entryScript || host.planes[targetPlaneId])) {
    return cached;
  }

  try {
    const res = await fetchFn(fetchPath, {
      method: 'GET',
      credentials: 'same-origin',
      headers: { Accept: 'text/html' },
    });
    if (!res.ok) return null;
    const contentType = res.headers?.get?.('content-type') ?? '';
    if (contentType && !contentType.toLowerCase().includes('text/html')) {
      return null;
    }
    const html = await res.text();
    const extracted = extractSpaPlaneManifest(html, targetPlaneId);
    if (!extracted) return null;
    host.manifests[targetPlaneId] = extracted;
    return extracted;
  } catch {
    return null;
  }
}

async function defaultDynamicImport(url: string): Promise<unknown> {
  // Strictly same-origin production asset URLs validated against `ALLOWED_SCRIPT_ASSET_RE`.
  return import(/* @vite-ignore */ url);
}

/**
 * Seamlessly navigate to a same-origin SPA plane URL without triggering a full browser reload.
 * Falls back cleanly to standard document navigation for split-origin URLs, Vite HMR dev mode,
 * public/API routes, or any fetch/module error.
 *
 * Returns `true` when handled in-place without a full page reload, or `false` when delegated to
 * standard browser navigation (or superseded by a newer click).
 */
export async function navigateSpaPlane(
  href: string,
  options?: NavigateSpaPlaneOptions,
): Promise<boolean> {
  const win = options?.win ?? (typeof window !== 'undefined' ? window : undefined);
  const doc = options?.doc ?? (typeof document !== 'undefined' ? document : undefined);
  const replace = options?.replace === true;
  if (!win || !doc) return false;

  let parsed: URL;
  try {
    parsed = new URL(href, win.location.origin);
  } catch {
    fallbackFullNavigation(win, href, replace);
    return false;
  }

  // Split-origin deployments (e.g. https://admin.internal.acme.com) always use native navigation.
  if (parsed.origin !== win.location.origin) {
    fallbackFullNavigation(win, href, replace);
    return false;
  }

  const targetPlaneId = resolveSpaPlaneIdForPathname(parsed.pathname);
  const host = getHostState();

  if (!targetPlaneId) {
    fallbackFullNavigation(win, href, replace);
    return false;
  }

  const fullRelativeUrl = `${parsed.pathname}${parsed.search}${parsed.hash}`;

  // Same-plane navigation: update URL via History API + notify React Router via synthetic popstate.
  if (host.activePlane === targetPlaneId) {
    if (!options?.skipHistoryPush) {
      if (replace) {
        win.history.replaceState(null, '', fullRelativeUrl);
      } else {
        win.history.pushState(null, '', fullRelativeUrl);
      }
      if (typeof PopStateEvent === 'function' && typeof win.dispatchEvent === 'function') {
        win.dispatchEvent(new PopStateEvent('popstate'));
      }
    }
    return true;
  }

  const fetchFn = options?.fetchImpl ?? globalThis.fetch;
  const importFn = options?.importImpl ?? defaultDynamicImport;
  if (typeof fetchFn !== 'function') {
    fallbackFullNavigation(win, href, replace);
    return false;
  }

  const seq = ++host.transitionSeq;
  const manifest = await resolveTargetManifest(targetPlaneId, parsed.pathname, fetchFn);
  if (seq !== host.transitionSeq) return false;

  if (!manifest) {
    fallbackFullNavigation(win, fullRelativeUrl, replace);
    return false;
  }

  const alreadyRegistered = Boolean(host.planes[targetPlaneId]);
  if (!alreadyRegistered && !isAllowedAssetUrl(manifest.entryScript, 'script')) {
    fallbackFullNavigation(win, fullRelativeUrl, replace);
    return false;
  }

  // Load target plane CSS and JS module in parallel (zero waterfall, zero FOUC).
  const stylePromises = manifest.styles.map((styleHref) =>
    ensureStylesheetLoaded(doc, styleHref, targetPlaneId),
  );

  let importPromise: Promise<unknown> = Promise.resolve();
  if (!alreadyRegistered) {
    host.pendingHotImport = targetPlaneId;
    importPromise = importFn(manifest.entryScript).finally(() => {
      if (host.pendingHotImport === targetPlaneId) {
        host.pendingHotImport = null;
      }
    });
  }

  try {
    await Promise.all([Promise.all(stylePromises), importPromise]);
  } catch {
    if (seq === host.transitionSeq) {
      fallbackFullNavigation(win, fullRelativeUrl, replace);
    }
    return false;
  }

  if (seq !== host.transitionSeq) return false;

  const incoming = host.planes[targetPlaneId];
  if (!incoming) {
    fallbackFullNavigation(win, fullRelativeUrl, replace);
    return false;
  }

  const outgoingId = host.activePlane;
  const outgoing = outgoingId ? host.planes[outgoingId] : undefined;

  // Atomic in-place plane swap:
  // 1. Unmount outgoing React tree cleanly (releases timers, keydown/popstate listeners, portals).
  // 2. Update browser URL before incoming BrowserRouter reads window.location.
  // 3. Mount incoming plane into a pristine DOM element inside #root.
  // 4. Disable CSS belonging exclusively to inactive planes.
  try {
    outgoing?.unmount();
  } catch {
    // Proceed cleanly even if an outgoing effect throws during teardown.
  }

  if (!options?.skipHistoryPush) {
    if (replace) {
      win.history.replaceState(null, '', fullRelativeUrl);
    } else {
      win.history.pushState(null, '', fullRelativeUrl);
    }
  }

  const nextTitle = manifest.title || incoming.title;
  if (nextTitle) {
    doc.title = nextTitle;
  }

  const mountEl = createFreshPlaneContainer(doc, targetPlaneId);
  host.activePlane = targetPlaneId;
  incoming.mount(mountEl);
  syncActivePlaneStylesheets(doc, manifest.styles);
  ensurePopStateListener(win);
  return true;
}

/**
 * Determine whether a click on an `<a href>` anchor is eligible for same-origin zero-reload
 * plane switching (plain primary left-click without modifier keys or custom `target`).
 */
export function isHotNavigableAnchorClick(
  event: Pick<
    MouseEvent,
    'button' | 'metaKey' | 'ctrlKey' | 'shiftKey' | 'altKey' | 'defaultPrevented'
  >,
  href: string,
  options?: { target?: string | null; origin?: string },
): boolean {
  if (event.defaultPrevented) return false;
  if (event.button !== 0) return false;
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return false;
  const anchorTarget = (options?.target ?? '').trim().toLowerCase();
  if (anchorTarget && anchorTarget !== '_self') return false;

  const baseOrigin =
    options?.origin ?? (typeof window !== 'undefined' ? window.location.origin : '');
  if (!baseOrigin) return false;
  try {
    const parsed = new URL(href, baseOrigin);
    if (parsed.origin !== baseOrigin) return false;
    const targetPlaneId = resolveSpaPlaneIdForPathname(parsed.pathname);
    return targetPlaneId !== null;
  } catch {
    return false;
  }
}

/**
 * React/DOM `onClick` handler for cross-SPA `<a href>` anchors (`工作区` / `租户管理` / `平台运维` / `开发文档`).
 * Preserves native `<a href>` accessibility and Cmd/Ctrl/middle-click "Open in New Tab", while
 * performing an instant zero-reload plane swap for normal same-origin clicks.
 */
export function handleSpaPlaneAnchorClick(
  event: {
    button: number;
    metaKey: boolean;
    ctrlKey: boolean;
    shiftKey: boolean;
    altKey: boolean;
    defaultPrevented: boolean;
    preventDefault: () => void;
    currentTarget?: { getAttribute?: (name: string) => string | null } | null;
  },
  href: string,
  options?: NavigateSpaPlaneOptions,
): void {
  const target = event.currentTarget?.getAttribute?.('target') ?? null;
  const win = options?.win ?? (typeof window !== 'undefined' ? window : undefined);
  if (!isHotNavigableAnchorClick(event, href, { target, origin: win?.location?.origin })) {
    return;
  }
  event.preventDefault();
  void navigateSpaPlane(href, options);
}
